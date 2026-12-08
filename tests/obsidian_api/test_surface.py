"""The parts of the public surface that are meant never to change: the remedy
read from the reply, `.start` on every call that runs as a job, the verbs
without actions as callable namespaces, a date where a month is wanted, and one
exception class per situation."""

from __future__ import annotations

import dataclasses
import datetime
import http.client
import inspect
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fake_obsidian import DROP, FakeObsidian, accepted, done, failed, rejected, running_job

from upstream_edge import obsidian_api
from upstream_edge.obsidian_api import (
    App,
    AskUserError,
    ConnectionLostError,
    FixRequestError,
    Job,
    JobTimeoutError,
    NotRunningError,
    ObsidianApiError,
    PrepareError,
    ProtocolError,
    RefusedError,
    RetryThenAskUserError,
    StopError,
    SwitchModeError,
    Table,
    WaitError,
    errors,
)
from upstream_edge.obsidian_api.app import to_wire
from upstream_edge.obsidian_api.errors import refusal, remedy_of

# The stand-in Obsidian's fixtures, and no real waiting between the client's tries.
pytest_plugins = ["fake_obsidian_fixtures"]
pytestmark = pytest.mark.usefixtures("no_sleep")

ONELINE = {"fields": ["prop_id"], "rows": [["A"]], "scenario": "MAIN", "skipped": []}


def connect(folder: Path, **options: Any) -> App:
    return App.connect(folder=str(folder), caller="test.py", **options)


def answers(*replies: Any) -> Callable[[dict[str, Any]], Any]:
    queue = list(replies)
    return lambda request: queue.pop(0) if len(queue) > 1 else queue[0]


# ── the remedy is the reply's ────────────────────────────────────────────────


def test_the_remedy_of_the_reply_picks_the_class_not_the_table(
    fake: FakeObsidian, folder: Path
) -> None:
    """`wrong_mode` is `switch_mode` in the table; with no screen to switch to
    the reply says `ask_user`, and that is what the client goes by."""
    app = connect(folder)
    assert App._REASONS["wrong_mode"] == "switch_mode"
    fake.handler = lambda request: rejected(
        "wrong_mode", "sign in first", {"current": "login"}, remedy="ask_user"
    )
    with pytest.raises(AskUserError) as raised:
        app.wells.clear()
    assert type(raised.value) is AskUserError
    assert (raised.value.reason, raised.value.remedy) == ("wrong_mode", "ask_user")
    assert fake.sent("mode") == [] and app.switches == [], "nothing to switch to, so no switch"

    assert App._REASONS["needs_step"] == "prepare"
    fake.handler = lambda request: rejected("needs_step", "import wells first", remedy="ask_user")
    with pytest.raises(AskUserError) as raised:
        app.wells.clear()
    assert not isinstance(raised.value, PrepareError)


def test_a_reply_without_a_remedy_is_read_by_the_table(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder, switch_mode=False)
    fake.handler = lambda request: rejected("wrong_mode", detail={"switch_to": "reservoir"})
    with pytest.raises(SwitchModeError) as raised:
        app.wells.clear()
    assert raised.value.remedy == "switch_mode" and "remedy" not in raised.value.reply


def test_a_reason_the_client_does_not_know_is_raised_by_its_remedy(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = lambda request: rejected("from_the_future", "new", remedy="fix_request")
    with pytest.raises(FixRequestError) as raised:
        app.call("selection")
    assert (raised.value.reason, raised.value.remedy) == ("from_the_future", "fix_request")


def test_the_client_acts_on_the_remedy_of_the_reply(
    fake: FakeObsidian, folder: Path, no_sleep: list[float]
) -> None:
    """A reason newer than the client that says `wait` is waited out like `busy`."""
    app = connect(folder)
    fake.handler = answers(
        rejected("from_the_future", detail={"retry_after_ms": 300}, remedy="wait"),
        done({"ok": 1}),
    )
    assert app.call("selection") == {"ok": 1}
    assert len(fake.sent("selection")) == 2 and no_sleep == [0.3]
    # And one whose reply says to stop is not waited out, whatever the table says.
    assert App._REASONS["busy"] == "wait"
    fake.handler = lambda request: rejected("busy", "for good", remedy="stop")
    with pytest.raises(StopError):
        app.call("selection")
    assert len(fake.sent("selection")) == 3, "sent once, not again"


def test_a_remedy_the_client_does_not_know_is_a_plain_refusal_that_carries_it(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = lambda request: rejected("bad_args", "new advice", remedy="phone_home")
    with pytest.raises(RefusedError) as raised:
        app.call("selection")
    assert type(raised.value) is RefusedError, "not the class of the reason's usual remedy"
    assert (raised.value.remedy, raised.value.reason) == ("phone_home", "bad_args")
    assert len(fake.sent("selection")) == 1


def test_remedy_of_reads_the_reply_first() -> None:
    table = {"busy": "wait"}
    assert remedy_of({"reason": "busy", "remedy": "stop"}, table) == "stop"
    assert remedy_of({"reason": "busy"}, table) == "wait"
    assert remedy_of({"reason": "busy", "remedy": ""}, table) == "wait"
    assert remedy_of({"reason": "busy", "remedy": None}, table) == "wait"
    assert remedy_of({"reason": "new"}, table) is None
    assert type(refusal({"reason": "new"}, table)) is RefusedError
    assert type(refusal({"reason": "new", "remedy": "wait"}, table)) is WaitError


# ── a job's poll ─────────────────────────────────────────────────────────────


def test_a_failed_job_is_read_from_a_poll_answered_200(fake: FakeObsidian, folder: Path) -> None:
    """The poll of a job that was found is HTTP 200 whatever became of the job:
    the body's `status` says it failed, and its `remedy` what to do."""
    app = connect(folder)
    fake.handler = lambda request: accepted("n-1")
    fake.jobs["n-1"] = [
        running_job(1, 2, "saving"),
        failed("write_failed", "disk I/O error", remedy="retry_then_ask_user"),
    ]
    with pytest.raises(RetryThenAskUserError) as raised:
        app.snapshot()
    assert fake.statuses[-2:] == [200, 200]
    assert (raised.value.reason, raised.value.remedy) == ("write_failed", "retry_then_ask_user")
    assert raised.value.reply["status"] == "failed" and raised.value.state is not None

    # The remedy of the body wins over the table here too, and an unknown one is carried.
    fake.jobs["n-1"] = [failed("canceled", "closed by the engineer", remedy="ask_user")]
    with pytest.raises(AskUserError):
        app.snapshot()
    fake.jobs["n-1"] = [failed("canceled", remedy="phone_home")]
    with pytest.raises(RefusedError) as raised:
        app.snapshot()
    assert type(raised.value) is RefusedError and raised.value.remedy == "phone_home"


def test_a_job_that_is_not_found_is_read_whatever_the_http_status(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = lambda request: accepted("gone")
    with pytest.raises(StopError) as raised:
        app.snapshot()
    assert fake.statuses[-1] == 404 and raised.value.reason == "job_not_found"


def test_a_poll_turned_away_by_its_remedy_is_asked_again(
    fake: FakeObsidian, folder: Path, no_sleep: list[float]
) -> None:
    app = connect(folder)
    fake.handler = lambda request: accepted("n-2")
    fake.jobs["n-2"] = [
        rejected("from_the_future", "no room for the poll", remedy="wait"),
        done({"version": "v", "path": "p"}),
    ]
    assert app.snapshot() == {"version": "v", "path": "p"}
    assert len(fake.gets) == 2 and no_sleep == [0.25]


# ── .start ───────────────────────────────────────────────────────────────────


def test_start_on_an_action_returns_the_job_of_the_same_call(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = lambda request: accepted("n-3")
    fake.jobs["n-3"] = [running_job(0, 1, "wells"), done(ONELINE)]
    job = app.economics.run.start(wells={"set": "shown"}, scenario="MAIN", caller="other.py")
    assert isinstance(job, Job) and job.id == "n-3"
    assert fake.gets == [], "started, not waited for"
    started = dict(fake.requests[-1])
    assert len(started.pop("request_id")) == 32
    assert started == {
        "verb": "economics",
        "action": "run",
        "wells": {"set": "shown"},
        "scenario": "MAIN",
        "caller": "other.py",
        "database_id": fake.state["database_id"],
        "wait_ready": 120,
    }
    assert job.status()["status"] == "running"
    table = job.wait()
    assert isinstance(table, Table) and table.rows == [["A"]] and table.result["scenario"] == "MAIN"

    # The waiting call sends the same request and returns the same thing.
    fake.jobs["n-3"] = [done(ONELINE)]
    waited = app.economics.run(wells={"set": "shown"}, scenario="MAIN", caller="other.py")
    again = dict(fake.requests[-1])
    again.pop("request_id")
    assert again == started and isinstance(waited, Table) and waited.rows == table.rows


def test_start_on_a_verb_without_actions_returns_its_job(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    fake.handler = lambda request: accepted("n-4")
    fake.jobs["n-4"] = [done({"version": "field_20261130_0900", "path": "C:/v/a.obsdb"})]
    job = app.snapshot.start()
    assert isinstance(job, Job) and job.id == "n-4" and fake.gets == []
    assert fake.requests[-1]["verb"] == "snapshot" and "action" not in fake.requests[-1]
    assert job.wait() == {"version": "field_20261130_0900", "path": "C:/v/a.obsdb"}

    fake.jobs["n-4"] = [done({"path": "C:/out/a.xlsx"})]
    exported = app.export.start(output="oneline", path="C:/out/a.xlsx")
    assert exported.wait() == {"path": "C:/out/a.xlsx"}
    assert (fake.requests[-1]["verb"], fake.requests[-1]["output"]) == ("export", "oneline")


def test_a_started_job_can_be_canceled_and_can_fail(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    fake.handler = lambda request: (
        done({"job": request["job"], "canceled": True})
        if request["verb"] == "cancel"
        else accepted("n-5")
    )
    fake.jobs["n-5"] = [running_job(0, 3, "wells")]
    job = app.economics.run_cashflow.start(wells=["A"], period="yearly_calendar")
    with pytest.raises(JobTimeoutError):
        job.wait(timeout=0)
    assert job.cancel() is True and fake.requests[-1] == {
        "verb": "cancel",
        "job": "n-5",
        "caller": "test.py",
        "database_id": fake.state["database_id"],
        "wait_ready": 120,
    }
    fake.jobs["n-5"] = [failed("canceled", "the job was canceled", remedy="stop")]
    with pytest.raises(StopError):
        job.wait()


def test_start_on_a_call_the_app_answered_at_once_is_a_finished_job(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = lambda request: done(ONELINE)
    job = app.economics.run.start(wells=["A"])
    assert job.id is None and fake.gets == []
    table = job.wait()
    assert isinstance(table, Table) and table.rows == [["A"]]


def test_only_the_calls_that_run_as_jobs_have_start(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    with_start = sorted(key for key in App._ROWS if hasattr(_spelled(app, key), "start"))
    assert with_start == sorted(key for key, row in App._ROWS.items() if row[0] == "job")
    assert with_start == [
        "database convert",
        "database inspect",
        "database open",
        "economics run",
        "economics run_cashflow",
        "economics run_compare",
        "export",
        "forecast run",
        "screenshot",
        "snapshot",
        "type_curves run",
    ]


def _spelled(app: App, key: str) -> Any:
    verb, _, action = key.partition(" ")
    return getattr(getattr(app, verb), action) if action else getattr(app, verb)


def test_start_takes_the_arguments_of_the_call_and_help_shows_the_action(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    for key, (answered, _effect, _digest) in App._ROWS.items():
        if answered != "job":
            continue
        call = _spelled(app, key)
        waits, starts = inspect.signature(call), inspect.signature(call.start)
        assert list(waits.parameters.values()) == list(starts.parameters.values()), key
        assert starts.return_annotation == f"Job[{waits.return_annotation}]", key
        for documented in (call, type(call), type(call).__call__):
            assert (inspect.getdoc(documented) or "").startswith(f"`{key}`: "), key
        started = inspect.getdoc(call.start) or ""
        assert started.startswith(f"`{key}`, started and not waited for"), key
        assert ("Arguments:" in started) == (len(waits.parameters) > 1), key
        assert "Returns" not in started and "Example:" not in started, key
    assert "start(" in (inspect.getdoc(type(app.economics.run).__call__) or "")


# ── the verbs without actions are called as before ───────────────────────────


def test_the_verbs_without_actions_are_called_as_they_were(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = lambda request: (
        accepted("n-6") if request["verb"] in ("snapshot", "export", "screenshot") else done({})
    )
    fake.jobs["n-6"] = [done({})]
    calls: list[tuple[str, Callable[[], Any], dict[str, Any]]] = [
        ("status", lambda: app.status(), {}),
        ("describe", lambda: app.describe(verbs=["wells"]), {"verbs": ["wells"]}),
        ("selection", lambda: app.selection(), {}),
        ("mode", lambda: app.mode(mode="reservoir"), {"mode": "reservoir"}),
        ("cancel", lambda: app.cancel(job="n-6"), {"job": "n-6"}),
        ("snapshot", lambda: app.snapshot(), {}),
        (
            "export",
            lambda: app.export(output="oneline", path="C:/out/a.xlsx"),
            {"output": "oneline", "path": "C:/out/a.xlsx"},
        ),
        ("screenshot", lambda: app.screenshot(path="C:/out/a.png"), {"path": "C:/out/a.png"}),
    ]
    for verb, call, arguments in calls:
        assert isinstance(call(), dict), verb
        sent = {
            name: value
            for name, value in fake.requests[-1].items()
            if name not in ("caller", "database_id", "wait_ready", "request_id")
        }
        assert sent == {"verb": verb, **arguments}, verb
    no_actions = sorted(key for key in App._ROWS if " " not in key)
    assert no_actions == sorted(verb for verb, _call, _arguments in calls)


def test_every_verb_is_a_namespace_of_the_app(fake: FakeObsidian, folder: Path) -> None:
    """A verb is an attribute that holds an object, never a method of `App`, so
    one without actions can gain an action without changing how it is called."""
    app = connect(folder)
    verbs = {key.partition(" ")[0] for key in App._ROWS}
    for verb in verbs:
        namespace = getattr(app, verb)
        assert not inspect.ismethod(namespace) and not hasattr(App, verb), verb
        assert type(namespace).__name__ == verb.title().replace("_", ""), verb
        lead = f"`app.{verb}`: " if callable(namespace) is False else f"`{verb}`: "
        assert (inspect.getdoc(namespace) or "").startswith(lead), verb
    assert callable(app.snapshot) and not callable(app.wells)
    assert app.state()["database"] == "field.obsdb", "the core's own methods are untouched"


# ── a date where a month is wanted ───────────────────────────────────────────


@dataclasses.dataclass(frozen=True)
class Case:
    effective_date: datetime.date | str | None = None
    scenario: str | None = None


def test_a_date_goes_out_as_a_month_where_the_contract_takes_a_month(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    app.wells.production(
        wells=["A"],
        from_month=datetime.date(2024, 1, 15),
        to_month=datetime.datetime(2024, 3, 1, 5, 30),
    )
    sent = fake.requests[-1]
    assert (sent["from_month"], sent["to_month"]) == ("2024-01", "2024-03")
    app.economics.set(effective_date=datetime.date(2026, 7, 31))
    assert fake.requests[-1]["effective_date"] == "2026-07"


def test_text_where_a_month_is_wanted_is_sent_as_given(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    app.wells.production(wells=["A"], from_month="2024-01", to_month="2024-03-31")
    sent = fake.requests[-1]
    assert (sent["from_month"], sent["to_month"]) == ("2024-01", "2024-03-31"), (
        "the app says what is wrong with it; the client does not rewrite text"
    )


def test_a_month_inside_an_object_argument_is_converted_too(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = lambda request: done({"fields": [], "rows": []})
    app.economics.run_compare(
        wells=["A"],
        a={"effective_date": datetime.date(2026, 1, 1), "scenario": "MAIN"},
        b=Case(effective_date=datetime.date(2026, 7, 15)),
    )
    sent = fake.requests[-1]
    assert sent["a"] == {"effective_date": "2026-01", "scenario": "MAIN"}
    assert sent["b"] == {"effective_date": "2026-07"}
    app.economics.run_compare(wells=["A"], a={"effective_date": "2026-01"}, b=Case("2026-02"))
    assert (fake.requests[-1]["a"], fake.requests[-1]["b"]) == (
        {"effective_date": "2026-01"},
        {"effective_date": "2026-02"},
    )


def test_a_date_anywhere_else_stays_a_day(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    app.capex.set(
        wells=["A"],
        model="MAIN",
        items=[{"date": datetime.date(2027, 1, 1), "job_type": "Drilling", "cost_gross": 1.0}],
    )
    assert fake.requests[-1]["items"][0]["date"] == "2027-01-01"
    # A month's name on another call means nothing: the schema decides, not the name.
    app.call("selection", from_month=datetime.date(2024, 1, 15))
    assert fake.requests[-1]["from_month"] == "2024-01-15"


def test_call_and_start_convert_months_as_the_typed_calls_do(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    app.call("wells", action="production", wells=["A"], from_month=datetime.date(2024, 1, 15))
    assert fake.requests[-1]["from_month"] == "2024-01"
    fake.handler = lambda request: done(ONELINE)
    app.economics.run.start(wells=["A"], effective_date=datetime.date(2026, 1, 31))
    assert fake.requests[-1]["effective_date"] == "2026-01"
    app.start("economics", action="run", wells=["A"], effective_date=datetime.date(2026, 2, 1))
    assert fake.requests[-1]["effective_date"] == "2026-02"


def test_to_wire_follows_the_places_named() -> None:
    day = datetime.date(2026, 5, 17)
    months = frozenset({"rows[].month", "case.effective_date", "to_month"})
    assert to_wire(day, months, "to_month") == "2026-05"
    assert to_wire(day, months, "from_day") == "2026-05-17"
    assert to_wire([{"month": day, "day": day}], months, "rows") == [
        {"month": "2026-05", "day": "2026-05-17"}
    ]
    assert to_wire(Case(day), months, "case") == {"effective_date": "2026-05"}
    assert to_wire({"case": {"effective_date": day}}, months, "other") == {
        "case": {"effective_date": "2026-05-17"}
    }
    assert to_wire(day) == "2026-05-17"


# ── one exception per situation ──────────────────────────────────────────────


def test_a_connection_that_breaks_names_the_call_and_its_request_id(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = lambda request: DROP
    with pytest.raises(ConnectionLostError) as raised:
        app.forecast.copy(model="MAIN", to_model="COPY")
    lost = raised.value
    sent = fake.requests[-1]
    assert (lost.verb, lost.request_id, lost.may_have_run) == (
        "forecast copy",
        sent["request_id"],
        True,
    )
    assert "the connection to Obsidian broke" in str(lost)
    assert f"request_id={lost.request_id!r}" in str(lost) and "read the result back" in str(lost)
    assert len(fake.sent("forecast")) == 1, "a write is never sent again by the client itself"
    assert not isinstance(lost, (NotRunningError, RefusedError))

    # What the message says to do: the same call under the same id.
    fake.handler = lambda request: done({"model": "MAIN"})
    assert lost.request_id is not None
    app.forecast.copy(model="MAIN", to_model="COPY", request_id=lost.request_id)
    assert fake.requests[-1]["request_id"] == sent["request_id"]


def test_a_read_that_lost_its_connection_carried_no_request_id(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = lambda request: DROP
    with pytest.raises(ConnectionLostError) as raised:
        app.wells.list()
    assert (raised.value.verb, raised.value.request_id, raised.value.may_have_run) == (
        "wells list",
        None,
        True,
    )
    with pytest.raises(ConnectionLostError) as raised:
        app.selection()
    assert raised.value.verb == "selection"


def test_no_answer_within_the_timeout_is_a_lost_connection(
    fake: FakeObsidian, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = connect(folder, wait_ready=0)
    release = threading.Event()

    def never(request: dict[str, Any]) -> Any:
        release.wait(5)
        return done()

    fake.handler = never
    monkeypatch.setattr(obsidian_api.app, "ANSWER_SLACK", 0.2)
    try:
        with pytest.raises(ConnectionLostError, match="did not answer within") as raised:
            app.scenarios.delete(name="OLD")
    finally:
        release.set()
    assert (raised.value.verb, raised.value.may_have_run) == ("scenarios delete", True)
    assert raised.value.request_id == fake.requests[-1]["request_id"]
    assert not isinstance(raised.value, TimeoutError), "that is for a job's wait only"


def test_a_connection_that_never_opened_sent_nothing(
    fake: FakeObsidian, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = connect(folder)

    def no_route(self: http.client.HTTPConnection) -> None:
        raise TimeoutError("timed out")

    monkeypatch.setattr(http.client.HTTPConnection, "connect", no_route)
    with pytest.raises(ConnectionLostError) as raised:
        app.forecast.copy(model="MAIN", to_model="COPY")
    assert raised.value.may_have_run is False and raised.value.verb == "forecast copy"
    assert "nothing was sent" in str(raised.value) and len(fake.sent("forecast")) == 0
    assert raised.value.request_id is not None, "the id it would have gone under"


def test_a_connection_this_computer_blocks_is_an_api_error_that_says_so(
    fake: FakeObsidian, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A security product that blocks loopback fails `connect` with an
    `OSError` that is neither a refusal nor a timeout (Windows: WSAEACCES, a
    `PermissionError`). It reaches the script as an error of this package that
    names the likely cause."""
    app = connect(folder)

    def blocked(self: http.client.HTTPConnection) -> None:
        raise PermissionError(
            10013,
            "An attempt was made to access a socket in a way forbidden by its access permissions",
        )

    monkeypatch.setattr(http.client.HTTPConnection, "connect", blocked)
    with pytest.raises(ConnectionLostError) as raised:
        app.wells.list()
    text = str(raised.value)
    assert raised.value.may_have_run is False and "nothing was sent" in text
    assert f"127.0.0.1:{fake.port}" in text and "security" in text and "10013" in text
    assert len(fake.sent("wells")) == 0
    # The connect itself says the same: its first call is the one that fails.
    with pytest.raises(ConnectionLostError, match="security"):
        connect(folder)

    # No route, no buffers, an address that is not this computer's: any other
    # OSError at the connect is the same error, never a bare one.
    def unreachable(self: http.client.HTTPConnection) -> None:
        raise OSError(10051, "A socket operation was attempted to an unreachable network")

    monkeypatch.setattr(http.client.HTTPConnection, "connect", unreachable)
    with pytest.raises(ConnectionLostError, match="10051") as raised:
        app.forecast.copy(model="MAIN", to_model="COPY")
    assert raised.value.may_have_run is False and raised.value.request_id is not None


def test_a_connect_that_times_out_says_the_connection_never_opened(
    fake: FakeObsidian, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A connection to this computer's own address opens at once, also while
    Obsidian's window is busy. One that does not open is being filtered, and
    "Obsidian did not answer" sent the reader to the wrong program."""
    app = connect(folder)

    def filtered(self: http.client.HTTPConnection) -> None:
        raise TimeoutError("timed out")

    monkeypatch.setattr(http.client.HTTPConnection, "connect", filtered)
    with pytest.raises(ConnectionLostError) as raised:
        app.wells.list()
    text = str(raised.value)
    assert "did not open" in text and f"127.0.0.1:{fake.port}" in text and "security" in text
    assert "did not answer" not in text and raised.value.may_have_run is False


def test_a_script_with_no_local_app_data_is_told_so(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With no `LOCALAPPDATA` (a service account, WSL, a stripped environment)
    the client says there is no folder to look in, rather than looking in a
    relative folder under the working directory and saying Obsidian is not
    running."""
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.delenv("OBSIDIAN_APP_API_CONFIG_DIR", raising=False)
    with pytest.raises(NotRunningError) as raised:
        App.connect(caller="test.py")
    text = str(raised.value)
    assert "LOCALAPPDATA" in text and "same Windows user" in text
    assert "looked in UpstreamEdge" not in text
    # A folder named outright still works without the variable.
    with pytest.raises(NotRunningError, match="Local API is off") as raised:
        connect(folder)
    assert str(folder) in str(raised.value)


def test_a_poll_that_lost_its_connection_leaves_the_job_to_ask_again(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = lambda request: accepted("n-7")
    fake.jobs["n-7"] = [DROP, done({"version": "v", "path": "p"})]
    job = app.snapshot.start()
    with pytest.raises(ConnectionLostError, match="asking about job n-7") as raised:
        job.wait()
    assert (raised.value.verb, raised.value.request_id) == (None, None)
    assert job.wait() == {"version": "v", "path": "p"}


def test_an_answer_that_is_not_a_reply_is_a_protocol_error(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = lambda request: b"<html>another program</html>"
    with pytest.raises(ProtocolError, match="not JSON"):
        app.selection()
    fake.handler = lambda request: b"[1, 2]"
    with pytest.raises(ProtocolError, match="not a reply"):
        app.selection()
    fake.handler = lambda request: b'{"result": {}}'
    with pytest.raises(ProtocolError, match="not a reply"):
        app.selection()


def test_every_error_is_exported_and_is_an_obsidian_api_error() -> None:
    classes = {
        name: value
        for name, value in vars(errors).items()
        if isinstance(value, type) and issubclass(value, Exception) and not name.startswith("_")
    }
    assert set(classes) <= set(errors.__all__) and set(classes) <= set(obsidian_api.__all__)
    for name, value in classes.items():
        assert getattr(obsidian_api, name) is value
        assert issubclass(value, (ObsidianApiError, obsidian_api.ObsidianApiWarning)), name
    assert errors.__all__ == sorted(errors.__all__)
    assert set(errors.__all__) <= set(obsidian_api.__all__)
    # One situation, one class: none of the new ones is caught as another.
    apart = [
        obsidian_api.NotRunningError,
        obsidian_api.SeveralRunningError,
        obsidian_api.ApiVersionError,
        obsidian_api.ConnectionLostError,
        obsidian_api.ProtocolError,
        obsidian_api.JobTimeoutError,
        obsidian_api.RefusedError,
    ]
    for one in apart:
        assert [other for other in apart if issubclass(one, other)] == [one], one.__name__
    assert issubclass(JobTimeoutError, TimeoutError)


def test_the_package_exports_what_it_documents() -> None:
    assert sorted(obsidian_api.__all__) == [
        "AcknowledgeError",
        "ApiVersionError",
        "App",
        "AskUserError",
        "CONTRACT",
        "ConnectionLostError",
        "ContractChangedWarning",
        "FixRequestError",
        "Job",
        "JobTimeoutError",
        "NotRunningError",
        "ObsidianApiError",
        "ObsidianApiWarning",
        "PrepareError",
        "ProtocolError",
        "RediscoverError",
        "RefusedError",
        "RetrySameRequestError",
        "RetryThenAskUserError",
        "RunningObsidian",
        "SeveralRunningError",
        "StopError",
        "SwitchModeError",
        "Table",
        "TotalsTable",
        "WaitError",
        "errors",
        "types",
    ]
    for name in obsidian_api.__all__:
        assert hasattr(obsidian_api, name), name
    assert "TypedDicts in `types`" in (obsidian_api.__doc__ or "")
