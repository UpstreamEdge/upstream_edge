"""The hand-written core against a stand-in Obsidian: connecting, what goes on
the wire, tables, jobs, the errors and the remedies the client follows itself."""

from __future__ import annotations

import codecs
import dataclasses
import datetime
import enum
import os
import sys
import tempfile
import time
import warnings
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fake_obsidian import (
    FakeObsidian,
    accepted,
    done,
    failed,
    hold_open,
    rejected,
    running_job,
)

from upstream_edge.obsidian_api import (
    AcknowledgeError,
    ApiVersionError,
    App,
    AskUserError,
    FixRequestError,
    Job,
    JobTimeoutError,
    NotRunningError,
    ObsidianApiError,
    ObsidianApiWarning,
    PrepareError,
    RediscoverError,
    RefusedError,
    RetrySameRequestError,
    RetryThenAskUserError,
    RunningObsidian,
    SeveralRunningError,
    StopError,
    SwitchModeError,
    Table,
    WaitError,
)
from upstream_edge.obsidian_api._contract import row_digest, row_shape, shape, still_fits
from upstream_edge.obsidian_api._transport import running
from upstream_edge.obsidian_api.app import to_wire

# The stand-in Obsidian's fixtures, and no real waiting between the client's tries.
pytest_plugins = ["fake_obsidian_fixtures"]
pytestmark = pytest.mark.usefixtures("no_sleep")

Launch = Callable[..., FakeObsidian]


def connect(folder: Path, **options: Any) -> App:
    return App.connect(folder=str(folder), caller="test.py", **options)


# ── connecting ───────────────────────────────────────────────────────────────


def test_connect_finds_the_one_running_obsidian(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    assert app.pid == fake.pid
    assert app.last_state is not None and app.last_state["database"] == "field.obsdb"
    assert fake.requests == [{"verb": "status", "caller": "test.py"}], (
        "one call, and it names the caller"
    )
    assert "token" not in repr(app) and fake.token not in repr(app._transport.discovered)


def test_connect_with_nothing_running_says_where_it_looked(folder: Path) -> None:
    with pytest.raises(NotRunningError, match="Local API is off") as raised:
        connect(folder)
    assert str(folder) in str(raised.value)


def test_a_file_a_crash_left_is_not_a_running_obsidian(fake: FakeObsidian, folder: Path) -> None:
    (folder / "app_api.77.json").write_text(
        '{"api_version": 1, "port": 9, "token": "t", "pid": 77}', encoding="utf-8"
    )
    (folder / "app_api.78.json").write_text("{half", encoding="utf-8")
    if os.name == "nt":  # elsewhere every file counts as live
        assert [info.pid for info in running(str(folder))] == [fake.pid]
        assert connect(folder).pid == fake.pid, "one running, not two to pick from"


def test_two_running_and_none_named_is_refused_by_name(launch: Launch, folder: Path) -> None:
    launch(pid=10)
    launch(pid=11)
    with pytest.raises(SeveralRunningError, match="2 Obsidians are running") as raised:
        connect(folder)
    assert "pid 10" in str(raised.value) and "pid 11" in str(raised.value)
    assert raised.value.running == [
        RunningObsidian(10, "2026.12.1", "2026-11-24T15:04:05Z"),
        RunningObsidian(11, "2026.12.1", "2026-11-24T15:04:05Z"),
    ]
    pid, version, started = raised.value.running[1]
    assert (pid, version, started) == (11, "2026.12.1", "2026-11-24T15:04:05Z")
    assert "token" not in repr(raised.value.running), "a record never carries the token"
    assert not isinstance(raised.value, NotRunningError), "several running is not none running"
    assert connect(folder, pid=11).pid == 11
    with pytest.raises(NotRunningError, match="for pid 12"):
        connect(folder, pid=12)


def test_database_picks_among_several(launch: Launch, folder: Path) -> None:
    launch(
        pid=10,
        state={
            "database": "north.obsdb",
            "database_path": "C:\\data\\north.obsdb",
            "database_id": "loc-north",
        },
    )
    launch(
        pid=11,
        state={
            "database": "south.obsdb",
            "database_path": "C:\\data\\south.obsdb",
            "database_id": "loc-south",
        },
    )
    app = connect(folder, database="C:/data/SOUTH.obsdb")
    assert (app.pid, app.database_id) == (11, "loc-south")
    assert connect(folder, database="north.obsdb").pid == 10, "a bare file name matches the name"
    with pytest.raises(SeveralRunningError, match="none of the 2 running") as raised:
        connect(folder, database="C:/data/west.obsdb")
    assert [record.pid for record in raised.value.running] == [10, 11]


def _silent_obsidian(folder: Path, pid: int) -> Callable[[], None]:
    """A discovery file held as a running Obsidian holds its own, on a port
    nothing listens on: an Obsidian that is listed and does not answer."""
    import socket

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    text = (
        f'{{"api_version": 1, "port": {port}, "token": "t", "pid": {pid}, '
        '"obsidian_version": "2026.12.1", "started": "2026-11-24T15:04:05Z"}'
    )
    return hold_open(folder / f"app_api.{pid}.json", text)


def test_an_obsidian_that_does_not_answer_does_not_hide_the_one_with_the_database(
    launch: Launch, folder: Path
) -> None:
    launch(pid=10, state={"database": "north.obsdb", "database_path": "C:\\data\\north.obsdb"})
    release = _silent_obsidian(folder, 11)
    try:
        if os.name == "nt":  # elsewhere the held file is not what makes one live
            assert [info.pid for info in running(str(folder))] == [10, 11]
        assert connect(folder, database="north.obsdb").pid == 10
        with pytest.raises(SeveralRunningError) as raised:
            connect(folder, database="west.obsdb")
        message = str(raised.value)
        assert "pid 11 did not answer" in message, message
        assert "north.obsdb" in message, "the one that answered is named with its database"
    finally:
        release()


def test_several_running_are_listed_with_the_database_each_has_open(
    launch: Launch, folder: Path
) -> None:
    launch(pid=10, state={"database": "north.obsdb", "database_path": "C:\\data\\north.obsdb"})
    launch(pid=11, state={"database": None, "database_path": None})
    with pytest.raises(SeveralRunningError) as raised:
        connect(folder, database="west.obsdb")
    message = str(raised.value)
    assert "pid 10: Obsidian 2026.12.1" in message and "C:\\data\\north.obsdb" in message, message
    assert "no database open" in message, message


def test_one_database_open_in_two_obsidians_needs_a_pid(launch: Launch, folder: Path) -> None:
    launch(pid=10)
    launch(pid=11)
    with pytest.raises(
        SeveralRunningError, match="2 running Obsidians have field.obsdb open"
    ) as raised:
        connect(folder, database="field.obsdb")
    assert [record.pid for record in raised.value.running] == [10, 11]
    assert connect(folder, database="field.obsdb", pid=10).pid == 10


def test_another_database_open_is_for_the_user(launch: Launch, folder: Path) -> None:
    launch(state={"database": "north.obsdb", "database_path": "C:\\data\\north.obsdb"})
    with pytest.raises(AskUserError) as raised:
        connect(folder, database="C:/data/south.obsdb")
    assert raised.value.reason == "wrong_database" and "north.obsdb" in raised.value.message
    assert (
        raised.value.remedy == "ask_user"
        and raised.value.detail["expected"] == "C:/data/south.obsdb"
    )


def test_no_database_open_is_for_the_user(launch: Launch, folder: Path) -> None:
    launch(state={"database": None, "database_path": None, "database_id": None})
    with pytest.raises(AskUserError) as raised:
        connect(folder, database="C:/data/south.obsdb")
    assert raised.value.reason == "no_database"
    assert connect(folder).database_id is None, "nothing open, nothing pinned"


OPENING = {"database": None, "database_path": None, "database_id": None, "reloading": True}
OPENED = {
    "database": "south.obsdb",
    "database_path": "C:\\data\\south.obsdb",
    "database_id": "loc-00000000000000000000000000000002",
    "reloading": False,
}


def opens_after(
    fake: FakeObsidian, pauses: int, monkeypatch: pytest.MonkeyPatch, clock: Any
) -> list[float]:
    """The fake's database, still opening, is open after `pauses` of the client's pauses."""
    slept: list[float] = []

    def sleep(seconds: float) -> None:
        slept.append(seconds)
        if len(slept) == pauses:
            fake.state.update(OPENED)

    monkeypatch.setattr(clock, "sleep", sleep)
    return slept


def test_connect_waits_for_a_database_that_is_still_opening(
    launch: Launch, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A script started the moment Obsidian is: the state says no database and
    # `reloading`, for as long as the file takes to load.
    from upstream_edge.obsidian_api import app as client

    fake = launch(state=OPENING)
    slept = opens_after(fake, 2, monkeypatch, client.time)
    named = connect(folder, database="C:/data/south.obsdb")
    assert named.database_id == OPENED["database_id"] and len(slept) == 2

    fake.state.update(OPENING)
    slept = opens_after(fake, 3, monkeypatch, client.time)
    unnamed = connect(folder)
    assert unnamed.database_id == OPENED["database_id"], "pinned to the database that opened"
    assert len(slept) == 3

    # No wait asked for: answered as it is, at once.
    fake.state.update(OPENING)
    slept = opens_after(fake, 99, monkeypatch, client.time)
    with pytest.raises(AskUserError) as raised:
        connect(folder, database="C:/data/south.obsdb", wait_ready=0)
    assert raised.value.reason == "no_database" and slept == []


def test_a_call_waits_for_a_database_that_is_still_opening(
    fake: FakeObsidian, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from upstream_edge.obsidian_api import app as client

    app = connect(folder, pin_database=False)
    fake.state.update(OPENING)
    slept = opens_after(fake, 2, monkeypatch, client.time)
    fake.handler = lambda request: (
        rejected("no_database", "open a database first", remedy="ask_user")
        if fake.state["reloading"]
        else done({"ok": 1})
    )
    assert app.call("selection") == {"ok": 1}
    assert len(slept) == 2 and len(fake.sent("selection")) == 3

    # With no database opening, `no_database` is the user's at once.
    fake.state.update({**OPENING, "reloading": False})
    fake.handler = lambda request: rejected("no_database", "open a database first")
    with pytest.raises(AskUserError):
        app.call("selection")
    assert len(fake.sent("selection")) == 4


def test_another_api_version_is_named(launch: Launch, folder: Path) -> None:
    launch(api_version=2)
    with pytest.raises(ApiVersionError, match="API version 2") as raised:
        connect(folder)
    assert (raised.value.client_version, raised.value.app_versions) == (1, [2])
    assert not isinstance(raised.value, NotRunningError)


def test_an_obsidian_of_this_api_version_is_chosen_over_one_of_another(
    launch: Launch, folder: Path
) -> None:
    launch(pid=10, api_version=2)
    launch(pid=11)
    assert connect(folder).pid == 11


# ── what goes on the wire ────────────────────────────────────────────────────


def test_a_call_carries_the_caller_the_database_and_a_wait(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = lambda request: done({"selected": []})
    assert app.call("selection") == {"selected": []}
    assert fake.requests[-1] == {
        "verb": "selection",
        "caller": "test.py",
        "database_id": fake.state["database_id"],
        "wait_ready": 120,
    }


def test_status_and_describe_never_carry_a_database_or_a_wait(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    app.status()
    app.describe(verbs=["wells"])
    assert fake.requests[-2] == {"verb": "status", "caller": "test.py"}
    assert fake.requests[-1] == {"verb": "describe", "caller": "test.py", "verbs": ["wells"]}


def test_unpinned_follows_whatever_is_open(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder, pin_database=False)
    app.call("selection")
    assert "database_id" not in fake.requests[-1]
    app.database_id = "loc-mine"
    app.call("selection")
    assert fake.requests[-1]["database_id"] == "loc-mine"


def test_a_database_the_script_opens_is_the_one_its_calls_are_for(
    fake: FakeObsidian, folder: Path
) -> None:
    """A pinned client that opens another database itself goes on with that one;
    an unpinned client stays unpinned."""
    opened = {
        "database": "Other.obsdb",
        "database_id": "loc-other",
        "database_path": "C:/deal/Other.obsdb",
        "well_count": 44,
    }
    app = connect(folder)
    assert app.database_id == fake.state["database_id"]
    fake.handler = lambda request: accepted("n-9")
    fake.jobs["n-9"] = [done(opened)]
    assert app.database.open(path="C:/deal/Other.obsdb") == opened
    assert app.database_id == "loc-other"
    fake.handler = lambda request: done({"selected": []})
    app.call("selection")
    assert fake.requests[-1]["database_id"] == "loc-other"
    # A job started and waited for later follows when its result is read.
    fake.handler = lambda request: accepted("n-10")
    fake.jobs["n-10"] = [done({**opened, "database_id": "loc-third"})]
    job = app.database.open.start(path="C:/deal/Third.obsdb")
    assert app.database_id == "loc-other"
    job.wait()
    assert app.database_id == "loc-third"
    # Another verb's result that carries a database_id moves nothing.
    fake.handler = lambda request: done({"database_id": "loc-elsewhere"})
    app.call("selection")
    assert app.database_id == "loc-third"

    loose = connect(folder, pin_database=False)
    fake.handler = lambda request: accepted("n-11")
    fake.jobs["n-11"] = [done(opened)]
    loose.database.open(path="C:/deal/Other.obsdb")
    assert loose.database_id is None


def test_a_database_opened_from_the_start_page_is_the_one_the_calls_are_for(
    launch: Launch, folder: Path
) -> None:
    """A script that connects while no database is open (it converts and opens
    its own) is for the one it opens, as a script that connected to an open
    one is; a script that asked not to be pinned still is not."""
    fake = launch(state={"database": None, "database_path": None, "database_id": None})
    opened = {
        "database": "Deal.obsdb",
        "database_id": "loc-deal",
        "database_path": "C:/deal/Deal.obsdb",
        "well_count": 44,
    }
    app = connect(folder)
    assert app.database_id is None, "nothing open, nothing pinned yet"
    fake.handler = lambda request: accepted("n-1")
    fake.jobs["n-1"] = [done(opened)]
    app.database.open(path="C:/deal/Deal.obsdb")
    assert app.database_id == "loc-deal"
    fake.handler = lambda request: done({"selected": []})
    app.call("selection")
    assert fake.requests[-1]["database_id"] == "loc-deal"

    loose = connect(folder, pin_database=False)
    fake.handler = lambda request: accepted("n-2")
    fake.jobs["n-2"] = [done(opened)]
    loose.database.open(path="C:/deal/Deal.obsdb")
    assert loose.database_id is None


def test_an_argument_that_is_none_is_not_sent(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    app.wells.list(wells={"set": "shown"}, columns=None)
    sent = fake.requests[-1]
    assert sent["wells"] == {"set": "shown"} and "columns" not in sent and "path" not in sent


def test_only_calls_that_change_something_or_start_a_job_carry_a_request_id(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    app.wells.list()
    assert "request_id" not in fake.requests[-1], "a read is safe to repeat"
    app.mode(mode="modeling.forecast")
    assert len(fake.requests[-1]["request_id"]) == 32, (
        "a screen move is not: a filter added twice is two chips"
    )
    app.forecast.copy(model="MAIN", to_model="COPY")
    first = fake.requests[-1]["request_id"]
    app.scenarios.delete(name="OLD")
    second = fake.requests[-1]["request_id"]
    assert len(first) == 32 and first != second
    app.forecast.copy(model="MAIN", to_model="COPY", request_id="mine")
    assert fake.requests[-1]["request_id"] == "mine"
    fake.handler = lambda request: accepted("j-1")
    fake.jobs["j-1"] = [done({"version": "v1", "path": "p"})]
    app.snapshot()
    assert len(fake.requests[-1]["request_id"]) == 32


def test_common_arguments_given_on_a_call_win(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    app.wells.clear(
        caller="other.py", wait_ready=7, acknowledge=["a"], database_id="loc-x", request_id="mine"
    )
    assert fake.requests[-1] == {
        "verb": "wells",
        "action": "clear",
        "caller": "other.py",
        "wait_ready": 7,
        "acknowledge": ["a"],
        "database_id": "loc-x",
        "request_id": "mine",
    }


def test_the_months_go_out_under_the_names_of_the_contract(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = lambda request: done(
        {
            "from_month": "2024-01",
            "to_month": "2024-03",
            "fields": ["prop_id", "month", "gross_oil_bbl"],
            "count": 1,
            "rows": [["A", "2024-01", 10.0]],
            "missing": [],
        }
    )
    table = app.wells.production(wells=["A"], from_month="2024-01", to_month="2024-03")
    sent = fake.requests[-1]
    assert (sent["from_month"], sent["to_month"]) == ("2024-01", "2024-03")
    assert table.result["from_month"] == "2024-01"


class Kind(enum.Enum):
    SIMPLE = "SIMPLE"


@dataclasses.dataclass(frozen=True)
class Segment:
    start_date: datetime.date
    oil: float
    kind: Kind
    gas: float | None = None


def test_dataclasses_dates_enums_and_paths_become_json() -> None:
    wire = to_wire(
        {
            "segments": [Segment(datetime.date(2026, 1, 1), 90.0, Kind.SIMPLE)],
            "path": Path("C:/out/a.csv"),
            "at": datetime.datetime(2026, 2, 3, 4, 5),
            "pair": (1, None),
        }
    )
    assert wire == {
        "segments": [{"start_date": "2026-01-01", "oil": 90.0, "kind": "SIMPLE"}],
        "path": str(Path("C:/out/a.csv")),
        "at": "2026-02-03",
        "pair": [1, None],
    }


def test_a_dataclass_goes_where_the_api_takes_its_shape(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    app.models.set_price(
        name="HIGH", segments=[Segment(datetime.date(2026, 1, 1), 90.0, Kind.SIMPLE, gas=4.0)]
    )
    assert fake.requests[-1]["segments"] == [
        {"start_date": "2026-01-01", "oil": 90.0, "kind": "SIMPLE", "gas": 4.0}
    ]


def test_a_run_takes_a_price_deck_of_its_own(fake: FakeObsidian, folder: Path) -> None:
    """`prices` on a run is the deck `models.set_price` takes, a dict or a
    dataclass per segment, sent with the call and with no `price_model`."""
    app = connect(folder)
    fake.handler = lambda request: accepted("r-7")
    flat = {"start_date": "2000-01-01", "oil": 65.0, "gas": 3.5, "ngl": 22.0}
    app.economics.run.start(wells={"set": "all"}, prices=[flat])
    sent = fake.requests[-1]
    assert sent["prices"] == [flat] and "price_model" not in sent
    app.economics.run_cashflow.start(
        wells=["A"],
        period="monthly",
        prices=[{"start_date": datetime.date(2000, 1, 1), "oil": 65.0, "gas": 3.5, "ngl": 22.0}],
    )
    assert fake.requests[-1]["prices"] == [flat]
    app.economics.run_compare.start(wells=["A"], b={"prices": [flat]})
    assert fake.requests[-1]["b"] == {"prices": [flat]}


def test_a_schedule_moves_by_an_amount_or_to_dates(fake: FakeObsidian, folder: Path) -> None:
    """`schedule.shift` sends the one amount asked and nothing for the other;
    `schedule.set` sends a row per well, a date as text whether it was given
    as text or as a date; both answer what the database now holds."""
    app = connect(folder)
    row = {
        "prop_id": "P1",
        "spud_date": "2027-09-15",
        "completion_date": "2027-11-20",
        "first_production_date": "2028-01-01",
    }
    written = {"written": ["P1"], "rows": [row], "skipped": [], "missing": []}
    fake.handler = lambda request: done({**written, "months": 6, "recalculated_count": 1})
    moved = app.schedule.shift(wells=["P1"], months=6)
    sent = fake.requests[-1]
    assert (sent["verb"], sent["action"], sent["wells"], sent["months"]) == (
        "schedule",
        "shift",
        ["P1"],
        6,
    )
    assert "days" not in sent, "an amount not asked is not sent"
    assert moved["rows"][0]["first_production_date"] == "2028-01-01" and moved["months"] == 6

    fake.handler = lambda request: done({**written, "recalculated_count": 1})
    app.schedule.set(
        values=[
            {"prop_id": "P1", "first_production_date": "2028-01-01"},
            {"prop_id": "P2", "spud_date": datetime.date(2027, 9, 15)},
        ]
    )
    assert fake.requests[-1]["values"] == [
        {"prop_id": "P1", "first_production_date": "2028-01-01"},
        {"prop_id": "P2", "spud_date": "2027-09-15"},
    ]

    fake.handler = lambda request: done({"rows": [row], "missing": ["NOPE"]})
    read = app.schedule.get(wells=["P1", "NOPE"])
    assert read["rows"] == [row] and read["missing"] == ["NOPE"]


def test_a_forecast_run_sends_its_own_cutoff(fake: FakeObsidian, folder: Path) -> None:
    """`cutoff` is the call's: sent as `YYYY-MM-DD` when given, as text or a
    date, and not sent at all when it is not (the whole history)."""
    app = connect(folder)
    fake.handler = lambda request: accepted("r-9")
    fit: Any = {"model": "MAIN", "replace_existing": True, "secondary": "coupled"}
    app.forecast.run.start(wells=["A"], **fit)
    assert "cutoff" not in fake.requests[-1]
    app.forecast.run.start(wells=["A"], **fit, cutoff=datetime.date(2025, 7, 1))
    assert fake.requests[-1]["cutoff"] == "2025-07-01"
    app.forecast.run.start(wells=["A"], **fit, cutoff="2025-07-01", cohort_guidance=False)
    assert fake.requests[-1]["cutoff"] == "2025-07-01"
    assert fake.requests[-1]["cohort_guidance"] is False


def test_every_error_has_a_message() -> None:
    """A script that catches `ObsidianApiError` and shows `error.message` does not
    fail on an error that is not a refusal."""
    from upstream_edge.obsidian_api.errors import (
        ApiVersionError,
        ConnectionLostError,
        JobTimeoutError,
        NotRunningError,
        ProtocolError,
        RefusedError,
        SeveralRunningError,
    )

    assert NotRunningError("Obsidian is not running").message == "Obsidian is not running"
    assert SeveralRunningError("two are running", []).message == "two are running"
    assert ConnectionLostError("no reply", verb="status").message == "no reply"
    assert ProtocolError("not JSON").message == "not JSON"
    assert "version 2" in ApiVersionError(1, [2]).message
    # An error with a message of its own keeps it.
    assert RefusedError({"reason": "bad_args", "message": "no such well"}).message == "no such well"
    # A timeout's message is the sentence too, never the job's progress line
    # alone (which is empty when the job gave none): that is `progress`.
    quiet, busy = JobTimeoutError("r-1", 5.0), JobTimeoutError("r-1", 5.0, "42 of 100")
    assert quiet.message == str(quiet) == "job r-1 is still running after 5 s"
    assert busy.message == str(busy) == "job r-1 is still running after 5 s: 42 of 100"
    assert (quiet.progress, busy.progress) == ("", "42 of 100")


def test_every_error_comes_back_from_another_process() -> None:
    """A script that fans its calls out over a process pool gets a worker's error
    back through pickle: the same class, text, message and fields. An error that
    cannot be rebuilt ends the whole pool instead (`BrokenProcessPool`)."""
    import pickle

    from upstream_edge.obsidian_api.errors import (
        REMEDY_ERRORS,
        ApiVersionError,
        ConnectionLostError,
        JobTimeoutError,
        NotRunningError,
        ProtocolError,
        RefusedError,
        RunningObsidian,
        SeveralRunningError,
    )

    reply = {
        "status": "rejected",
        "reason": "bad_args",
        "message": "`wells`: no such well",
        "detail": {"field": "wells", "choices": ["A", "B"]},
        "state": {"mode": "modeling.overview"},
    }
    errors: list[ObsidianApiError] = [
        NotRunningError("Obsidian is not running"),
        SeveralRunningError("two are running", [RunningObsidian(7, "2026.12.1", "09:00")]),
        ApiVersionError(1, [2, 3]),
        ConnectionLostError("no reply", verb="forecast copy", request_id="mine"),
        ProtocolError("not JSON"),
        JobTimeoutError("r-1", 5.0),
        JobTimeoutError("r-1", 5.0, "42 of 100"),
        RefusedError(reply, "a_remedy_of_a_newer_obsidian"),
        *(kind(reply, remedy) for remedy, kind in REMEDY_ERRORS.items()),
    ]
    for error in errors:
        back = pickle.loads(pickle.dumps(error))
        assert type(back) is type(error), type(error).__name__
        assert (str(back), back.message) == (str(error), error.message), type(error).__name__
        assert vars(back) == vars(error), type(error).__name__
    lost = pickle.loads(pickle.dumps(errors[3]))
    assert (lost.verb, lost.request_id, lost.may_have_run) == ("forecast copy", "mine", True)
    refused = pickle.loads(pickle.dumps(errors[-1]))
    assert refused.detail["choices"] == ["A", "B"] and refused.reason == "bad_args"


# ── tables ───────────────────────────────────────────────────────────────────


def test_rows_come_back_as_a_table(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    fake.handler = lambda request: done(
        {
            "set": "shown",
            "fields": ["prop_id", "name", "api"],
            "rows": [["A", "ONE 1H", None], ["B", "TWO 2H", "42"]],
            "count": 2,
        }
    )
    table = app.wells.list(wells={"set": "shown"})
    assert isinstance(table, Table)
    assert (table.fields, len(table), list(table)) == (
        ["prop_id", "name", "api"],
        2,
        [["A", "ONE 1H", None], ["B", "TWO 2H", "42"]],
    )
    assert table.records()[1] == {"prop_id": "B", "name": "TWO 2H", "api": "42"}
    assert table.column("prop_id") == ["A", "B"]
    assert table.result["set"] == "shown" and table.path is None
    with pytest.raises(KeyError, match="no column 'npv'"):
        table.column("npv")
    assert "2 rows" in repr(table)


def test_rows_written_to_a_file_are_read_from_it(fake: FakeObsidian, folder: Path) -> None:
    out = folder / "wells.csv"
    out.write_text("prop_id,name\nA,ONE 1H\nB,TWO 2H\n", encoding="utf-8")
    app = connect(folder)
    fake.handler = lambda request: done(
        {"fields": ["prop_id", "name"], "count": 2, "path": str(out), "missing": []}
    )
    table = app.wells.list(path=str(out))
    assert (len(table), table.rows, table.path) == (2, [], str(out)), (
        "the count is the app's; no row came inline"
    )
    assert table.records() == [
        {"prop_id": "A", "name": "ONE 1H"},
        {"prop_id": "B", "name": "TWO 2H"},
    ]
    assert table.column("name") == ["ONE 1H", "TWO 2H"]


def test_a_table_as_a_dataframe(fake: FakeObsidian, folder: Path) -> None:
    pandas = pytest.importorskip("pandas")
    app = connect(folder)
    fake.handler = lambda request: done(
        {
            "fields": ["prop_id", "npv10_usd"],
            "rows": [["A", 1.5], ["B", 2.5]],
            "scenario": "MAIN",
            "run_settings": "MAIN",
            "effective_date": "2026-01",
            "skipped": [],
        }
    )
    frame = app.call("economics", action="get") and Table(fake.handler({})["result"]).to_df()
    assert (
        isinstance(frame, pandas.DataFrame)
        and list(frame.columns) == ["prop_id", "npv10_usd"]
        and frame["npv10_usd"].sum() == 4.0
    )


# ── jobs ─────────────────────────────────────────────────────────────────────


def test_a_typed_method_waits_for_its_job(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    seen: list[tuple[int, int, str]] = []
    app.on_progress = lambda steps, total, message: seen.append((steps, total, message))
    fake.handler = lambda request: accepted("n-7")
    fake.jobs["n-7"] = [
        running_job(1, 3, "wells"),
        running_job(2, 3, "wells"),
        done({"fields": ["prop_id"], "rows": [["A"]], "scenario": "MAIN", "skipped": []}),
    ]
    table = app.economics.run(wells={"set": "shown"})
    assert isinstance(table, Table) and table.rows == [["A"]]
    assert seen == [(1, 3, "wells"), (2, 3, "wells")]
    assert fake.gets == ["/v1/jobs/n-7?wait=60"] * 3, "a long poll, no sleeping"


def test_a_poll_that_is_turned_away_is_asked_again(
    fake: FakeObsidian, folder: Path, no_sleep: list[float]
) -> None:
    """Every connection busy is the poll's trouble, not the job's: the job is
    as it was, so the wait goes on, with a pause and never in a spin."""
    app = connect(folder)
    fake.handler = lambda request: accepted("n-9")
    fake.jobs["n-9"] = [
        rejected("too_many_connections", "every connection is busy"),
        running_job(1, 2, "wells"),
        done({"fields": ["prop_id"], "rows": [["A"]], "scenario": "MAIN", "skipped": []}),
    ]
    table = app.economics.run(wells={"set": "shown"})
    assert table.rows == [["A"]]
    assert len(fake.gets) == 3
    # One pause after the refusal, one after a poll the app answered at once.
    assert no_sleep == [0.25, 0.25]


def test_a_failed_job_raises_what_a_refused_call_raises(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    fake.handler = lambda request: accepted("n-8")
    fake.jobs["n-8"] = [failed("canceled", "the job was canceled")]
    with pytest.raises(StopError) as raised:
        app.snapshot()
    assert (raised.value.reason, raised.value.remedy) == ("canceled", "stop")


def test_start_answers_a_job_to_wait_for_or_cancel(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    fake.handler = lambda request: (
        accepted("n-9")
        if request["verb"] == "export"
        else done({"job": request["job"], "canceled": True})
    )
    fake.jobs["n-9"] = [running_job(0, 1, "writing")]
    job = app.start("export", output="oneline", path="C:/out/a.xlsx")
    assert isinstance(job, Job) and job.id == "n-9"
    assert job.status()["status"] == "running"
    with pytest.raises(TimeoutError, match="still running") as raised:
        job.wait(timeout=0)
    timed_out = raised.value
    assert isinstance(timed_out, JobTimeoutError) and isinstance(timed_out, ObsidianApiError)
    assert (timed_out.job_id, timed_out.timeout, timed_out.progress) == ("n-9", 0, "writing")
    assert str(timed_out) == timed_out.message == "job n-9 is still running after 0 s: writing"
    assert job.cancel() is True and fake.requests[-1]["job"] == "n-9"
    fake.jobs["n-9"] = [done({"path": "C:/out/a.xlsx"})]
    assert job.wait() == {"path": "C:/out/a.xlsx"}


def test_start_on_a_call_that_answers_at_once_is_a_finished_job(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = lambda request: done({"selected": ["A"]})
    job = app.start("selection")
    assert job.id is None and job.wait() == {"selected": ["A"]} and job.cancel() is False
    assert job.status()["status"] == "done"


def test_the_job_timeout_of_the_app_is_honored(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    app.job_timeout = 0
    fake.handler = lambda request: accepted("n-10")
    fake.jobs["n-10"] = [running_job(0, 0, "running")]
    with pytest.raises(JobTimeoutError) as raised:
        app.snapshot()
    assert (raised.value.job_id, raised.value.timeout) == ("n-10", 0)


# ── errors ───────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("reason", "error"),
    [
        ("bad_args", FixRequestError),
        ("unknown_verb", FixRequestError),
        ("not_signed_in", AskUserError),
        ("no_database", AskUserError),
        ("wrong_database", AskUserError),
        ("read_only", AskUserError),
        ("needs_acknowledge", AcknowledgeError),
        ("needs_step", PrepareError),
        ("job_not_found", StopError),
        ("internal", StopError),
        ("shutting_down", RediscoverError),
        ("write_failed", RetryThenAskUserError),
    ],
)
def test_every_reason_raises_the_class_of_its_remedy(
    fake: FakeObsidian, folder: Path, reason: str, error: type[RefusedError]
) -> None:
    app = connect(folder)
    fake.handler = lambda request: rejected(reason, "why", {"field": "wells", "choices": ["a"]})
    with pytest.raises(error) as raised:
        app.call("selection")
    refused = raised.value
    assert type(refused) is error
    assert (refused.reason, refused.message, refused.detail["field"]) == (reason, "why", "wells")
    assert refused.remedy == App._REASONS[reason] and str(refused) == f"{reason}: why"
    assert refused.state is not None and refused.state["mode"] == "modeling.overview"
    assert refused.reply["status"] == "rejected"


def test_action_is_never_an_argument_of_a_typed_call(fake: FakeObsidian, folder: Path) -> None:
    """An `action` keyword among a typed call's common arguments replaced the
    call (`app.wells.list(action="clear")` ran `wells clear`): refused before
    anything is sent. `call` and `start` take it, as the way to name one."""
    app = connect(folder)
    sent = len(fake.requests)
    calls = [
        ("wells list", lambda: app.wells.list(action="clear")),  # type: ignore[call-arg]
        ("selection", lambda: app.selection(action="clear")),  # type: ignore[call-arg]
        ("economics run", lambda: app.economics.run.start(wells={"set": "all"}, action="set")),  # type: ignore[call-arg]
    ]
    for name, call in calls:
        with pytest.raises(FixRequestError) as raised:
            call()
        refused = raised.value
        assert (refused.reason, refused.detail["field"]) == ("bad_args", "action"), name
        assert refused.detail["expected"] == f"not an argument of `{name}`"
    assert len(fake.requests) == sent, "nothing was sent"
    app.call("wells", action="clear")
    assert (fake.requests[-1]["verb"], fake.requests[-1]["action"]) == ("wells", "clear")


def test_what_pandas_and_numpy_hand_a_script_is_sent_as_json(
    fake: FakeObsidian, folder: Path
) -> None:
    """A Series, an array, a numpy number, a set, a generator, a range and a
    Decimal are sent as the list or number they hold; a value JSON has no form
    for is `FixRequestError` naming its argument, with nothing sent."""
    import decimal

    numpy = pytest.importorskip("numpy")
    pandas = pytest.importorskip("pandas")

    app = connect(folder)
    ids = ["W1", "W2", "W3"]
    for given in (
        pandas.Series(ids),
        numpy.array(ids),
        set(ids),
        (i for i in ids),
        pandas.Index(ids),
    ):
        app.wells.list(wells=given)  # type: ignore[arg-type]
        assert fake.requests[-1]["wells"] == ids
    app.call(
        "wells",
        action="add_filter",
        column="lateral_length_ft",
        op="greater_than",
        value=numpy.float64(7500.5),
    )
    assert fake.requests[-1]["value"] == 7500.5 and type(fake.requests[-1]["value"]) is float
    app.call(
        "wells",
        action="add_filter",
        column="lateral_length_ft",
        op="greater_than",
        value=decimal.Decimal("7500.5"),
    )
    assert fake.requests[-1]["value"] == 7500.5
    app.call("wells", action="remove_filter", id=numpy.int64(3))
    assert fake.requests[-1]["id"] == 3 and type(fake.requests[-1]["id"]) is int
    app.call("wells", action="list", wells={"ids": range(2)})
    assert fake.requests[-1]["wells"] == {"ids": [0, 1]}

    sent = len(fake.requests)
    for value in (object(), float("nan"), {"ids": [object()]}):
        with pytest.raises(FixRequestError) as raised:
            app.call("wells", action="list", wells=value)
        assert (raised.value.reason, raised.value.detail["field"]) == ("bad_args", "wells")
    assert len(fake.requests) == sent, "nothing was sent"


def test_a_wait_does_not_spin_in_its_last_second(
    fake: FakeObsidian, folder: Path, no_sleep: list[float]
) -> None:
    """In the last second before `timeout` the poll is asked not to hold; the
    client then paused nowhere and asked hundreds of times. It pauses after
    each answer, never past the deadline. (The pauses are recorded here, not
    slept.)"""
    app = connect(folder)
    fake.handler = lambda request: accepted("j-9")
    fake.jobs["j-9"] = [running_job(0, 1, "working")]
    job = app.start("snapshot")
    polls = len(fake.gets)
    started = time.monotonic()
    with pytest.raises(TimeoutError):
        job.wait(timeout=0.6)
    assert time.monotonic() - started < 2.0
    asked = len(fake.gets) - polls
    assert asked >= 2 and fake.gets[-1] == "/v1/jobs/j-9", "asked without holding"
    assert len(no_sleep) >= asked - 1, f"{asked} polls, {len(no_sleep)} pauses"
    assert no_sleep[0] == 0.25 and all(0 <= pause <= 0.25 for pause in no_sleep)


def test_verb_is_never_an_argument(fake: FakeObsidian, folder: Path) -> None:
    """A `verb` keyword would replace the call (`app.status(verb="selection")`
    ran `selection`): it is refused before anything is sent, as the app refuses
    any other unknown argument."""
    app = connect(folder)
    sent = len(fake.requests)
    calls = [
        ("status", lambda: app.status(verb="selection")),  # type: ignore[call-arg]
        ("describe", lambda: app.describe(verb="export")),  # type: ignore[call-arg]
        ("wells list", lambda: app.wells.list(verb="cancel")),  # type: ignore[call-arg]
        ("status", lambda: app._invoke("status", {"verb": "selection"})),
    ]
    for name, call in calls:
        with pytest.raises(FixRequestError) as raised:
            call()
        refused = raised.value
        assert (refused.reason, refused.remedy, refused.detail["field"]) == (
            "bad_args",
            "fix_request",
            "verb",
        )
        assert refused.message == f"`verb`: not an argument of `{name}`"
    assert len(fake.requests) == sent, "nothing was sent"
    # `call` names the verb itself, so Python refuses a second one.
    with pytest.raises(TypeError):
        app.call("status", verb="selection")  # type: ignore[misc]


def test_a_reason_the_client_does_not_know_is_still_a_refusal(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = lambda request: rejected("from_the_future", "new")
    with pytest.raises(RefusedError) as raised:
        app.call("selection")
    assert (
        type(raised.value) is RefusedError
        and raised.value.remedy is None
        and raised.value.detail == {}
    )


def test_every_remedy_of_the_contract_has_a_class() -> None:
    from upstream_edge.obsidian_api.errors import REMEDY_ERRORS

    assert set(App._REASONS.values()) <= set(REMEDY_ERRORS), (
        "a remedy without a class would be raised as the base"
    )


# ── the remedies the client follows itself ───────────────────────────────────


def answers(*replies: dict[str, Any]) -> Callable[[dict[str, Any]], dict[str, Any]]:
    queue = list(replies)
    return lambda request: queue.pop(0) if len(queue) > 1 else queue[0]


def test_busy_is_waited_out_within_the_wait(
    fake: FakeObsidian, folder: Path, no_sleep: list[float]
) -> None:
    app = connect(folder)
    fake.handler = answers(
        rejected("busy"),
        rejected("not_ready", detail={"waiting_for": "scene", "retry_after_ms": 400}),
        done({"ok": 1}),
    )
    assert app.call("selection") == {"ok": 1}
    assert len(fake.sent("selection")) == 3 and no_sleep == [0.25, 0.4]
    assert all(1 <= request["wait_ready"] <= 120 for request in fake.sent("selection")), (
        "the app holds the call"
    )


def test_busy_past_the_wait_is_raised(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder, wait_ready=0)
    fake.handler = lambda request: rejected("busy", "a recalculation is running")
    with pytest.raises(WaitError):
        app.call("selection")
    assert len(fake.sent("selection")) == 1 and "wait_ready" not in fake.requests[-1]


def test_wrong_mode_switches_and_asks_again(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)

    def handler(request: dict[str, Any]) -> dict[str, Any]:
        if request["verb"] == "mode":
            fake.state["mode"] = request["mode"]
            return done({"mode": request["mode"], "previous": "modeling.overview", "changed": True})
        if fake.state["mode"] != "reservoir":
            return rejected(
                "wrong_mode", detail={"current": fake.state["mode"], "switch_to": "reservoir"}
            )
        return done({"ok": 1})

    fake.handler = handler
    assert app.call("wells", action="clear") == {"ok": 1}
    assert [request["verb"] for request in fake.requests[1:]] == ["wells", "mode", "wells"]
    assert app.switches == [{"verb": "wells clear", "from": "modeling.overview", "to": "reservoir"}]
    assert app.last_state is not None and app.last_state["mode"] == "reservoir"


def test_wrong_mode_is_raised_when_told_not_to_switch(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder, switch_mode=False)
    fake.handler = lambda request: rejected("wrong_mode", detail={"switch_to": "reservoir"})
    with pytest.raises(SwitchModeError) as raised:
        app.call("wells", action="clear")
    assert (
        raised.value.detail["switch_to"] == "reservoir"
        and fake.sent("mode") == []
        and app.switches == []
    )


def test_a_switch_that_does_not_help_is_raised_not_repeated(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = lambda request: (
        done({"previous": "database"})
        if request["verb"] == "mode"
        else rejected("wrong_mode", detail={"switch_to": "reservoir"})
    )
    with pytest.raises(SwitchModeError):
        app.call("wells", action="clear")
    assert len(fake.sent("mode")) == 1


def test_a_rolled_back_write_is_sent_once_more(
    fake: FakeObsidian, folder: Path, no_sleep: list[float]
) -> None:
    app = connect(folder)
    fake.handler = answers(
        rejected("write_failed", detail={"rolled_back": True, "error": "disk I/O error"}),
        done({"model": "MAIN"}),
    )
    assert app.forecast.copy(model="MAIN", to_model="COPY") == {"model": "MAIN"}
    first, second = fake.sent("forecast")
    assert first["request_id"] == second["request_id"], "the same call, so it can never run twice"
    assert no_sleep == [1.0]


def test_a_write_that_fails_twice_or_lands_in_part_is_for_the_user(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = lambda request: rejected("write_failed", detail={"rolled_back": True})
    with pytest.raises(RetryThenAskUserError):
        app.forecast.copy(model="MAIN", to_model="COPY")
    assert len(fake.sent("forecast")) == 2
    fake.handler = lambda request: rejected(
        "write_failed", detail={"rolled_back": False, "written": ["TaxModel"]}
    )
    with pytest.raises(RetryThenAskUserError) as raised:
        app.forecast.copy(model="MAIN", to_model="COPY")
    assert len(fake.sent("forecast")) == 3 and raised.value.detail["written"] == ["TaxModel"]


def test_a_timeout_is_asked_again_under_the_same_request_id(
    fake: FakeObsidian, folder: Path
) -> None:
    app = connect(folder)
    fake.handler = answers(
        rejected("timeout", detail={"may_have_run": True}), done({"model": "MAIN"})
    )
    app.forecast.copy(model="MAIN", to_model="COPY")
    first, second = fake.sent("forecast")
    assert first["request_id"] == second["request_id"]
    fake.handler = lambda request: rejected("timeout")
    with pytest.raises(RetrySameRequestError):
        app.forecast.copy(model="MAIN", to_model="COPY")
    assert len(fake.sent("forecast")) == 4, "once more, then raised"


def test_a_new_token_is_read_from_the_discovery_file(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    fake.new_token("token-after-restart")
    fake.handler = lambda request: done({"selected": []})
    assert app.call("selection") == {"selected": []}, (
        "401, the file read again, the call sent once more"
    )


def test_shutting_down_with_nothing_new_to_read_is_raised(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    fake.handler = lambda request: rejected("shutting_down")
    with pytest.raises(RediscoverError):
        app.call("selection")
    assert len(fake.sent("selection")) == 1


def test_an_obsidian_that_closed_is_not_running(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    fake.stop()
    with pytest.raises(NotRunningError):
        app.call("selection")


def test_a_listener_that_stopped_is_not_said_to_be_a_closed_obsidian(
    fake: FakeObsidian, folder: Path
) -> None:
    # The client sees the same thing when the engineer unticks the Settings
    # switch as when Obsidian closes (the discovery file goes, the port
    # refuses), so the message names both and where the switch is.
    app = connect(folder)
    fake.stop()
    with pytest.raises(NotRunningError) as caught:
        app.call("selection")
    message = str(caught.value)
    if os.name == "nt":  # elsewhere a held file does not say the listener stopped
        assert "has closed or its Local API was switched off" in message
    assert "Settings > Local API" in message


# ── notices and the contract ─────────────────────────────────────────────────


def test_a_notice_on_a_reply_is_a_python_warning(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    fake.handler = lambda request: {
        **done({}),
        "warnings": [{"code": "deprecated", "message": "use to_month"}],
    }
    with pytest.warns(ObsidianApiWarning, match="deprecated: use to_month"):
        app.call("selection")


def test_the_same_contract_is_never_described(fake: FakeObsidian, folder: Path) -> None:
    app = connect(folder)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        app.wells.list()
    assert fake.sent("describe") == []


def test_a_describe_that_fails_never_fails_the_call(launch: Launch, folder: Path) -> None:
    fake = launch(contract="ffffffffffffffff")
    fake.describe = lambda request: rejected("internal")
    app = connect(folder)
    fake.handler = lambda request: done({"selected": []})
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert app.selection() == {"selected": []}


def test_the_digest_reads_shape_and_not_words() -> None:
    row = {
        "answers": "result",
        "help": "a",
        "args_schema": {
            "type": "object",
            "description": "x",
            "properties": {"description": {"type": "string", "description": "y"}},
        },
        "result_schema": {"type": "object"},
    }
    reworded = {
        **row,
        "help": "b",
        "args_schema": {
            "type": "object",
            "description": "other",
            "properties": {"description": {"type": "string", "description": "words"}},
        },
    }
    assert row_digest(row) == row_digest(reworded)
    assert shape(row["args_schema"]) == {
        "type": "object",
        "properties": {"description": {"type": "string"}},
    }, "an argument named description is kept"
    assert row_digest(row) != row_digest({**row, "answers": "job"})
    assert row_digest(row) != row_digest(
        {**row, "result_schema": {"type": "object", "required": ["a"]}}
    )


def _row(**changes: Any) -> dict[str, Any]:
    """An action: one required argument that is one of two choices, one optional
    argument, and a result of one field that is always answered."""
    row: dict[str, Any] = {
        "answers": "result",
        "args_schema": {
            "type": "object",
            "title": "OpenCall",
            "additionalProperties": False,
            "required": ["window"],
            "properties": {
                "window": {
                    "oneOf": [{"const": "a", "type": "string"}, {"const": "b", "type": "string"}]
                },
                "count": {"type": "integer", "minimum": 1, "maximum": 10},
                "kind": {"type": "string", "enum": ["x", "y"]},
            },
        },
        "result_schema": {
            "type": "object",
            "required": ["open"],
            "properties": {"open": {"type": "array", "items": {"type": "string"}}},
        },
    }
    for path, value in changes.items():
        *folders, last = path.split("__")
        node = row
        for folder in folders:
            node = node[folder]
        if value is None:
            del node[last]
        else:
            node[last] = value
    return row


@pytest.mark.parametrize(
    "theirs",
    [
        pytest.param(
            _row(
                args_schema__properties__window={
                    "oneOf": [
                        {"const": "a", "type": "string"},
                        {"const": "b", "type": "string"},
                        {"const": "c", "type": "string"},
                    ]
                }
            ),
            id="another choice",
        ),
        pytest.param(
            _row(args_schema__properties__kind={"type": "string", "enum": ["x", "y", "z"]}),
            id="another enum value",
        ),
        pytest.param(
            _row(args_schema__properties__path={"type": "string"}), id="an optional argument"
        ),
        pytest.param(
            _row(args_schema__properties__count={"type": "integer", "minimum": 0, "maximum": 10}),
            id="a wider range",
        ),
        pytest.param(_row(args_schema__properties__count={"type": "integer"}), id="no range"),
        pytest.param(_row(args_schema__required=[]), id="an argument no longer required"),
        pytest.param(_row(args_schema__title="WindowCall"), id="a type renamed"),
        pytest.param(
            _row(result_schema__properties__closed={"type": "array"}), id="a field of the result"
        ),
        pytest.param(
            _row(
                result_schema__required=["open", "closed"],
                result_schema__properties__closed={"type": "array"},
            ),
            id="a field always answered",
        ),
        pytest.param(
            _row(
                args_schema__properties__count={
                    "type": ["integer", "null"],
                    "minimum": 1,
                    "maximum": 10,
                }
            ),
            id="an argument that also takes null",
        ),
        pytest.param(
            _row(args_schema__properties__count={"type": "number", "minimum": 1, "maximum": 10}),
            id="a whole number argument that takes any number",
        ),
        pytest.param(
            _row(
                args_schema__properties__count={
                    "oneOf": [{"type": "integer", "minimum": 1, "maximum": 10}, {"type": "string"}]
                }
            ),
            id="an argument that takes another form too",
        ),
        pytest.param(
            _row(args_schema__properties__kind={"type": "string"}),
            id="an argument that takes any text where it took choices",
        ),
        pytest.param(
            _row(
                result_schema__properties__open={
                    "type": "array",
                    "items": {
                        "oneOf": [
                            {"const": "a", "type": "string"},
                            {"const": "b", "type": "string"},
                        ]
                    },
                }
            ),
            id="a field of the result now one of named values",
        ),
        pytest.param(
            _row(
                result_schema__properties__open={
                    "type": "array",
                    "items": {"type": "string", "enum": ["a", "b"]},
                }
            ),
            id="a field of the result now an enum",
        ),
    ],
)
def test_what_an_obsidian_adds_still_fits(theirs: dict[str, Any]) -> None:
    assert row_digest(theirs) != row_digest(_row()), "another shape"
    assert still_fits(row_shape(_row()), row_shape(theirs))


@pytest.mark.parametrize(
    "theirs",
    [
        pytest.param(_row(answers="job"), id="answers a job"),
        pytest.param(
            _row(args_schema__properties__window={"oneOf": [{"const": "a", "type": "string"}]}),
            id="a choice gone",
        ),
        pytest.param(
            _row(args_schema__properties__kind={"type": "string", "enum": ["x"]}),
            id="an enum value gone",
        ),
        pytest.param(
            _row(
                args_schema__properties__kind={"type": "string"},
                args_schema__properties__window={"type": "string", "enum": ["a"]},
            ),
            id="choices where there were forms",
        ),
        pytest.param(_row(args_schema__properties__count=None), id="an argument gone"),
        pytest.param(
            _row(args_schema__properties__count={"type": "string"}),
            id="an argument of another type",
        ),
        pytest.param(
            _row(args_schema__properties__count={"type": "integer", "minimum": 2, "maximum": 10}),
            id="a narrower range",
        ),
        pytest.param(
            _row(args_schema__properties__count={"type": "integer", "minimum": 1, "maximum": 5}),
            id="a lower ceiling",
        ),
        pytest.param(
            _row(args_schema__required=["window", "count"]), id="an argument now required"
        ),
        pytest.param(
            _row(
                args_schema__required=["window", "path"],
                args_schema__properties__path={"type": "string"},
            ),
            id="a new required argument",
        ),
        pytest.param(_row(result_schema__required=[]), id="a field no longer always answered"),
        pytest.param(
            _row(result_schema__properties__open=None, result_schema__required=[]),
            id="a field of the result gone",
        ),
        pytest.param(
            _row(result_schema__properties__open={"type": "array", "items": {"type": "integer"}}),
            id="a field of another type",
        ),
        pytest.param(_row(result_schema={"type": "array"}), id="a result of another type"),
        pytest.param(
            _row(
                args_schema__properties__count={
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "multipleOf": 2,
                }
            ),
            id="a rule this does not know",
        ),
        pytest.param(
            _row(
                result_schema__properties__open={
                    "type": ["array", "null"],
                    "items": {"type": "string"},
                }
            ),
            id="a field of the result that can now be null",
        ),
        pytest.param(
            _row(
                result_schema__properties__open={
                    "oneOf": [{"type": "array", "items": {"type": "string"}}, {"type": "string"}]
                }
            ),
            id="a field of the result in another form too",
        ),
        pytest.param(
            _row(
                result_schema__properties__open={"type": "array", "items": {"type": "number"}},
                args_schema__properties__count={"type": "integer", "minimum": 1, "maximum": 10},
            ),
            id="a field of the result of a wider type",
        ),
        pytest.param(
            _row(args_schema__properties__count={"oneOf": [{"const": 1, "type": "integer"}]}),
            id="an argument now one named value",
        ),
        pytest.param(
            _row(
                args_schema__properties__count={"oneOf": [{"type": "string"}, {"type": "boolean"}]}
            ),
            id="an argument whose forms leave ours out",
        ),
    ],
)
def test_what_a_call_can_meet_does_not_fit(theirs: dict[str, Any]) -> None:
    assert not still_fits(row_shape(_row()), row_shape(theirs))


def test_a_shape_fits_itself_and_the_check_reads_one_way() -> None:
    ours, more = _row(), _row(args_schema__properties__path={"type": "string"})
    assert still_fits(row_shape(ours), row_shape(ours))
    assert still_fits(row_shape(ours), row_shape(more)), "an Obsidian with more"
    assert not still_fits(row_shape(more), row_shape(ours)), "an Obsidian with less"


def test_a_strings_form_is_a_difference_only_where_theirs_takes_less() -> None:
    day = {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"}
    dated = _row(
        args_schema__properties__when=day,
        result_schema__properties__at=day,
    )
    plain = _row(
        args_schema__properties__when={"type": "string"},
        result_schema__properties__at={"type": "string"},
    )
    # An Obsidian that names no form takes every day ours sends, and a result's
    # form is never read: a client with the day pattern fits one without it.
    assert still_fits(row_shape(dated), row_shape(plain))
    # An argument whose form theirs narrows is a difference.
    assert not still_fits(row_shape(plain), row_shape(dated))
    month = _row(args_schema__properties__when={"type": "string", "pattern": r"^\d{4}-\d{2}$"})
    assert not still_fits(row_shape(dated), row_shape(month))


BOM = codecs.BOM_UTF8  # what every file the app writes starts with


# ── a table written to a file ────────────────────────────────────────────────


def test_a_file_is_read_with_the_cells_the_inline_rows_have(tmp_path: Path) -> None:
    """The app's file: UTF-8 with a byte-order mark, a header line, a number as
    JSON writes it, true or false, an empty field for null. Each cell is read by
    its column's type, so text made of digits stays text."""
    fields = ["prop_id", "api", "lease", "month", "npv10_usd", "month_count", "projected"]
    field_types = ["string", "string", "string", "month", "number", "number", "boolean"]
    inline = [
        ["0000123", "4200100001", "Été, 1H", "2027-01", 1250000.5, 12, True],
        ["0000124", None, "SMITH", "2027-02", None, 3, False],
    ]
    path = tmp_path / "rows.csv"
    lines = [
        "prop_id,api,lease,month,npv10_usd,month_count,projected",
        '0000123,4200100001,"Été, 1H",2027-01,1250000.5,12,true',
        "0000124,,SMITH,2027-02,,3,false",
    ]
    path.write_bytes(BOM + "\r\n".join(lines).encode() + b"\r\n")
    written = Table({"fields": fields, "field_types": field_types, "count": 2, "path": str(path)})
    answered = Table({"fields": fields, "field_types": field_types, "rows": inline, "count": 2})

    assert written.rows == [] and len(written) == 2
    assert list(written) == inline, "the same cells, with their types"
    assert written.records() == answered.records()
    assert written.column("prop_id") == ["0000123", "0000124"], "text made of digits stays text"
    assert written.column("month_count") == [12, 3] and written.column("projected") == [True, False]
    assert written.column("npv10_usd") == [1250000.5, None]
    assert all(isinstance(count, int) for count in written.column("month_count"))


def test_a_tables_totals_are_keyed_by_column(tmp_path: Path) -> None:
    result = {
        "fields": ["prop_id", "npv10_usd", "irr"],
        "field_types": ["string", "number", "number"],
        "rows": [["A", 1.5, 0.2], ["B", 2.5, None]],
        "totals": [None, 4.0, None],
        "count": 2,
    }
    assert Table(result).totals() == {"prop_id": None, "npv10_usd": 4.0, "irr": None}
    # The rows in a file: the totals came with the result.
    written = {**result, "path": str(tmp_path / "rows.csv")}
    del written["rows"]
    assert Table(written).totals() == {"prop_id": None, "npv10_usd": 4.0, "irr": None}
    # A call that answers no totals row.
    assert Table({"fields": ["prop_id"], "rows": [["A"]], "count": 1}).totals() is None


def test_a_file_from_an_app_that_sent_no_types_reads_as_text(tmp_path: Path) -> None:
    path = tmp_path / "rows.csv"
    path.write_bytes(BOM + b"prop_id,npv10_usd\r\nA,1.5\r\n")
    table = Table({"fields": ["prop_id", "npv10_usd"], "count": 1, "path": str(path)})
    assert table.records() == [{"prop_id": "A", "npv10_usd": "1.5"}]


def test_a_files_text_that_reads_like_a_missing_value_stays_text(tmp_path: Path) -> None:
    pandas = pytest.importorskip("pandas")
    path = tmp_path / "rows.csv"
    names = ["NA", "N/A", "null", "None", "nan", ""]
    lines = "".join(f"{name},{'' if name == 'nan' else 1.5}\r\n" for name in names)
    path.write_bytes(BOM + b"lease,npv10_usd\r\n" + lines.encode())
    table = Table(
        {
            "fields": ["lease", "npv10_usd"],
            "field_types": ["string", "number"],
            "count": 6,
            "path": str(path),
        }
    )
    frame = table.to_df()
    assert list(frame["lease"][:5]) == names[:5], "a lease can be named any of these"
    assert pandas.isna(frame["lease"][5]), "an empty field is null"
    assert pandas.isna(frame["npv10_usd"][4]) and frame["npv10_usd"][0] == 1.5, (
        "an empty number is still NaN"
    )


def test_a_files_text_columns_stay_text_in_a_dataframe(tmp_path: Path) -> None:
    pandas = pytest.importorskip("pandas")
    path = tmp_path / "rows.csv"
    path.write_bytes(BOM + b"prop_id,month,npv10_usd\r\n0000123,2027-01,1.5\r\n")
    table = Table(
        {
            "fields": ["prop_id", "month", "npv10_usd"],
            "field_types": ["string", "month", "number"],
            "count": 1,
            "path": str(path),
        }
    )
    frame = table.to_df()
    assert isinstance(frame, pandas.DataFrame)
    assert list(frame.columns) == ["prop_id", "month", "npv10_usd"], "no byte-order mark in a name"
    assert frame["prop_id"][0] == "0000123" and frame["month"][0] == pandas.Timestamp("2027-01-01")
    assert frame["npv10_usd"][0] == 1.5


_TYPED_FIELDS = ["prop_id", "first", "month", "at", "npv10_usd", "irr", "segment_count", "shut_in"]
_TYPED_KINDS = ["string", "date", "month", "datetime", "number", "number", "number", "boolean"]
_TYPED_ROWS: list[list[Any]] = [
    ["0000123", "2026-03-01", "2026-03", "2026-12-07T14:03:05Z", 1.5, None, 3, True],
    ["A", None, "2026-04", None, None, None, 4, None],
    ["B", "1987-11-30", None, "2026-12-07T08:03:05.25-06:00", -2.0, None, 5, False],
]
_TYPED_CSV = (
    b"prop_id,first,month,at,npv10_usd,irr,segment_count,shut_in\r\n"
    b"0000123,2026-03-01,2026-03,2026-12-07T14:03:05Z,1.5,,3,true\r\n"
    b"A,,2026-04,,,,4,\r\n"
    b"B,1987-11-30,,2026-12-07T08:03:05.25-06:00,-2.0,,5,false\r\n"
)


def _typed_table(rows: list[list[Any]] | None, path: Path | None = None) -> Table[Any]:
    result: dict[str, Any] = {"fields": _TYPED_FIELDS, "field_types": _TYPED_KINDS}
    if path is None:
        result["rows"] = rows
    else:
        result |= {"count": 3, "path": str(path)}
    return Table(result)


def test_a_text_column_is_the_same_inline_and_from_a_file(tmp_path: Path) -> None:
    """Text is `object` with None for an empty cell from both sources, on every
    pandas (pandas 3 read inline text as `str` with NaN; a file gave `object`)."""
    pandas = pytest.importorskip("pandas")
    fields, kinds = ["prop_id", "operator"], ["string", "string"]
    path = tmp_path / "rows.csv"
    path.write_bytes(BOM + b"prop_id,operator\r\n0000123,ACME\r\nA,\r\nB,NA\r\n")
    inline = Table(
        {
            "fields": fields,
            "field_types": kinds,
            "rows": [["0000123", "ACME"], ["A", None], ["B", "NA"]],
        }
    ).to_df()
    filed = Table({"fields": fields, "field_types": kinds, "count": 3, "path": str(path)}).to_df()
    for frame in (inline, filed):
        assert str(frame["operator"].dtype) == "object", frame.dtypes
        assert frame["operator"][1] is None and frame["operator"][2] == "NA"
    pandas.testing.assert_frame_equal(inline, filed)


def test_a_dataframes_columns_are_typed_by_field_types(tmp_path: Path) -> None:
    """`to_df()` types each column by its `field_types` entry, the same whatever
    the values and whether the rows came inline or went to a file: a number is
    float64 (a column with no value was `object`), a date, a month and a
    datetime are dates (they were text), a boolean is nullable, text is text."""
    pandas = pytest.importorskip("pandas")
    path = tmp_path / "rows.csv"
    path.write_bytes(BOM + _TYPED_CSV)
    inline, filed = _typed_table(_TYPED_ROWS).to_df(), _typed_table(None, path).to_df()
    for frame in (inline, filed):
        kinds = {name: str(frame[name].dtype) for name in _TYPED_FIELDS}
        assert kinds["prop_id"] == "object" and frame["prop_id"][0] == "0000123"
        assert (kinds["npv10_usd"], kinds["irr"], kinds["segment_count"]) == ("float64",) * 3, kinds
        assert kinds["shut_in"] == "boolean", kinds
        for name in ("first", "month", "at"):
            assert pandas.api.types.is_datetime64_any_dtype(frame[name]), kinds
        assert frame["first"][0] == pandas.Timestamp("2026-03-01") and pandas.isna(
            frame["first"][1]
        )
        assert frame["month"][1] == pandas.Timestamp("2026-04-01") and pandas.isna(
            frame["month"][2]
        )
        assert frame["at"][0] == pandas.Timestamp("2026-12-07T14:03:05Z")
        assert frame["at"][2] == pandas.Timestamp("2026-12-07T14:03:05.25Z"), "one clock: UTC"
        assert pandas.isna(frame["at"][1]) and pandas.isna(frame["irr"]).all()
        assert list(frame["segment_count"]) == [3.0, 4.0, 5.0]
        assert frame["shut_in"][0] is True or frame["shut_in"][0] == True  # noqa: E712
        assert pandas.isna(frame["shut_in"][1]) and not frame["shut_in"][2]
    pandas.testing.assert_frame_equal(inline, filed)

    # No rows: the columns are typed all the same.
    empty = _typed_table([]).to_df()
    assert len(empty) == 0 and list(empty.columns) == _TYPED_FIELDS
    assert str(empty["npv10_usd"].dtype) == "float64" and str(empty["shut_in"].dtype) == "boolean"
    assert pandas.api.types.is_datetime64_any_dtype(empty["month"])


def test_a_column_pandas_cannot_type_keeps_every_value() -> None:
    """A date pandas cannot hold as a date, or a cell that is not what its column's
    type says, leaves that one column as the app answered it. No value becomes
    null, and the other columns are typed."""
    pandas = pytest.importorskip("pandas")
    table = Table(
        {
            "fields": ["prop_id", "first", "month", "npv10_usd", "roi"],
            "field_types": ["string", "date", "month", "number", "number"],
            "rows": [
                ["A", "9999-12-31", "2026-03", 1.5, "n/a"],
                ["B", "2026-03-01", "soon", 2.5, 3.0],
            ],
        }
    )
    frame = table.to_df()
    assert [str(cell)[:10] for cell in frame["first"]] == ["9999-12-31", "2026-03-01"]
    assert list(frame["month"]) == ["2026-03", "soon"]
    assert list(frame["roi"]) == ["n/a", 3.0]
    assert str(frame["npv10_usd"].dtype) == "float64" and not pandas.isna(frame).any().any()


# ── a table past the inline cap ──────────────────────────────────────────────


def _over_cap(rows: int = 250_000) -> dict[str, Any]:
    """The app's refusal of more cells than it answers inline, to a call that named no path."""
    expected = f"{rows} rows of 5 columns is over the 1000000 cells answered inline: name an absolute .csv file in path to have them written there"
    return rejected(
        "bad_args", f"`path`: {expected}", {"field": "path", "expected": expected}, "fix_request"
    )


def _write_rows(path: str, lines: list[str]) -> None:
    """What the app writes at `path`: a byte-order mark, the header, CRLF line ends."""
    Path(path).write_bytes(BOM + "\r\n".join(lines).encode() + b"\r\n")


VOLUMES = {
    "fields": ["prop_id", "month", "gross_oil_bbl"],
    "field_types": ["string", "month", "number"],
}


def test_a_table_past_the_inline_cap_comes_through_a_file(fake: FakeObsidian, folder: Path) -> None:
    """With no path, the app refuses more rows than its cap. The client sends the
    call again with a file of its own in the temp folder, reads the rows back by
    their types and deletes the file: the table the app would have answered inline."""
    app = connect(folder)

    def handler(request: dict[str, Any]) -> dict[str, Any]:
        if "path" not in request:
            return _over_cap()
        _write_rows(
            request["path"],
            ["prop_id,month,gross_oil_bbl", "0000123,2027-01,1500.5", "0000123,2027-02,"],
        )
        return done(
            {
                "model": "MAIN",
                **VOLUMES,
                "count": 2,
                "path": request["path"],
                "missing": [],
                "without_forecast": [],
            }
        )

    fake.handler = handler
    table = app.forecast.volumes(model="MAIN", wells=["0000123"])
    first, again = fake.sent("forecast")
    assert "path" not in first and again["path"].endswith(".csv")
    assert os.path.dirname(again["path"]) == tempfile.gettempdir()
    assert {key: value for key, value in again.items() if key != "path"} == first, (
        "the same call otherwise"
    )
    assert table.rows == [["0000123", "2027-01", 1500.5], ["0000123", "2027-02", None]], (
        "typed, digits kept text"
    )
    assert (table.path, len(table), table.result["model"]) == (None, 2, "MAIN")
    assert "path" not in table.result
    assert not os.path.exists(again["path"]), "the client's file is deleted"


def test_a_job_that_finds_its_rows_past_the_cap_runs_again_into_a_file(
    fake: FakeObsidian, folder: Path
) -> None:
    """`economics run_cashflow` counts its rows once it has them: the job fails
    with the same refusal, and the client runs it again into a file of its own."""
    app = connect(folder)
    fields = {
        "fields": ["prop_id", "period", "net_cash_flow_usd"],
        "field_types": ["string", "string", "number"],
    }

    def handler(request: dict[str, Any]) -> dict[str, Any]:
        if "path" not in request:
            return accepted("c-1")
        _write_rows(
            request["path"], ["prop_id,period,net_cash_flow_usd", "A,2027-01,10.5", "A,2027-02,-2"]
        )
        fake.jobs["c-2"] = [
            done({**fields, "count": 2, "path": request["path"], "scenario": "MAIN"})
        ]
        return accepted("c-2")

    fake.handler = handler
    fake.jobs["c-1"] = [{**_over_cap(), "status": "failed"}]
    table = app.economics.run_cashflow(wells={"set": "all"}, period="monthly")
    assert table.rows == [["A", "2027-01", 10.5], ["A", "2027-02", -2]]
    assert table.path is None and table.result["scenario"] == "MAIN"
    assert fake.gets == ["/v1/jobs/c-1?wait=60", "/v1/jobs/c-2?wait=60"]
    first, again = fake.sent("economics")
    assert first["request_id"] != again["request_id"], "another call, under its own id"
    assert not os.path.exists(again["path"])

    # A `request_id` of the script's own: the app never takes one id for two
    # different calls, so the call that names the file goes under an id made
    # from it, the same one every time the script sends the call again.
    fake.jobs["c-1"] = [{**_over_cap(), "status": "failed"}]
    app.economics.run_cashflow(wells={"set": "all"}, period="monthly", request_id="mine")
    first, again = fake.sent("economics")[-2:]
    assert first["request_id"] == "mine" and again["request_id"] not in ("mine", "")
    fake.jobs["c-1"] = [{**_over_cap(), "status": "failed"}]
    app.economics.run_cashflow(wells={"set": "all"}, period="monthly", request_id="mine")
    assert fake.sent("economics")[-1]["request_id"] == again["request_id"]
    assert len(again["request_id"]) == 32, "an id the app takes, however long the script's is"


def test_a_started_job_refused_inline_is_started_into_a_file(
    fake: FakeObsidian, folder: Path
) -> None:
    """`.start` too: the Job returned is the one that writes the file, and its
    `wait()` answers the rows and the totals as the inline table would."""
    app = connect(folder)
    fields = {"fields": ["prop_id", "npv10_usd"], "field_types": ["string", "number"]}

    def handler(request: dict[str, Any]) -> dict[str, Any]:
        if "path" not in request:
            return _over_cap()
        _write_rows(request["path"], ["prop_id,npv10_usd", "A,1.5", "B,2.5"])
        fake.jobs["r-2"] = [
            done(
                {
                    **fields,
                    "count": 2,
                    "path": request["path"],
                    "totals": [None, 4.0],
                    "skipped": [],
                }
            )
        ]
        return accepted("r-2")

    fake.handler = handler
    job = app.economics.run.start(wells={"set": "all"})
    assert job.id == "r-2"
    table = job.wait()
    assert table.rows == [["A", 1.5], ["B", 2.5]] and table.totals() == {
        "prop_id": None,
        "npv10_usd": 4.0,
    }
    assert not os.path.exists(fake.sent("economics")[-1]["path"])


def test_a_connect_that_finds_every_connection_busy_asks_again(
    fake: FakeObsidian, folder: Path, no_sleep: list[float]
) -> None:
    """The listener takes four connections and turns a fifth away before its
    request is read, whatever it asks. `status` and `describe` are asked again
    for the client's `wait_ready`, as every other call is, so a script started
    while other programs hold the connections still connects."""
    fake.crowded = 3
    app = connect(folder)
    assert fake.statuses[:4] == [503, 503, 503, 200] and len(no_sleep) == 3
    fake.crowded = 2
    assert app.status()["contract"] == fake.contract
    # Not for longer than the script said it would wait.
    app.wait_ready = 0
    fake.crowded = 1
    with pytest.raises(WaitError, match="4 connections are already open"):
        app.status()


def _cashflow_past_the_cap(fake: FakeObsidian, then: list[Any]) -> None:
    """`economics run_cashflow` whose first job fails over the cap; the job that
    writes the file answers `then` in turn."""
    fields = {
        "fields": ["prop_id", "period", "net_cash_flow_usd"],
        "field_types": ["string", "string", "number"],
    }

    def handler(request: dict[str, Any]) -> dict[str, Any]:
        if request["verb"] == "cancel":
            return done({"job": request["job"], "canceled": True})
        if "path" not in request:
            return accepted("c-1")
        _write_rows(request["path"], ["prop_id,period,net_cash_flow_usd", "A,2027-01,10.5"])
        result = done({**fields, "count": 1, "path": request["path"], "scenario": "MAIN"})
        fake.jobs["c-2"] = [*then, result]
        return accepted("c-2")

    fake.handler = handler
    fake.jobs["c-1"] = [{**_over_cap(), "status": "failed"}]


def test_a_table_through_a_file_waited_in_slices_is_one_job_and_one_file(
    fake: FakeObsidian, folder: Path
) -> None:
    """A script that waits in slices (`job.wait(timeout=..)` in a loop, to show
    its own progress) waits on one job and one file of the client's own: the
    job that writes the file is started once and waited again, and a timeout
    names the seconds the script set."""
    app = connect(folder)
    _cashflow_past_the_cap(fake, [running_job(1, 3, "wells")] * 20_000)
    job = app.economics.run_cashflow.start(wells={"set": "all"}, period="monthly")
    for _ in range(2):
        with pytest.raises(JobTimeoutError) as raised:
            job.wait(timeout=0.05)
        assert raised.value.timeout == 0.05, "the seconds the script set, not what was left of them"
    fake.jobs["c-2"] = fake.jobs["c-2"][-1:]
    table = job.wait()
    assert table.rows == [["A", "2027-01", 10.5]]
    sent = fake.sent("economics")
    assert len(sent) == 2, "the call, and one call into a file"
    assert not os.path.exists(sent[-1]["path"])


def test_a_file_nobody_read_is_canceled_and_removed_when_the_script_ends(
    fake: FakeObsidian, folder: Path
) -> None:
    """A file of the client's own has one reader, this script: when the script
    ends without reading it (a timeout, Ctrl+C), its job is canceled and the
    file removed."""
    from upstream_edge.obsidian_api import app as client

    app = connect(folder)
    _cashflow_past_the_cap(fake, [running_job(1, 3, "wells")] * 50)
    app.job_timeout = 0
    with pytest.raises(JobTimeoutError):
        app.economics.run_cashflow(wells={"set": "all"}, period="monthly")
    path = fake.sent("economics")[-1]["path"]
    assert os.path.exists(path), "still being written: the job keeps running after a timeout"
    client._abandon_spills()
    assert not os.path.exists(path)
    assert [request["job"] for request in fake.sent("cancel")] == ["c-2"]
    client._abandon_spills()
    assert len(fake.sent("cancel")) == 1, "once"


def test_a_file_that_was_read_is_not_canceled_when_the_script_ends(
    fake: FakeObsidian, folder: Path
) -> None:
    from upstream_edge.obsidian_api import app as client

    app = connect(folder)
    _cashflow_past_the_cap(fake, [])
    assert len(app.economics.run_cashflow(wells={"set": "all"}, period="monthly")) == 1
    client._abandon_spills()
    assert fake.sent("cancel") == []


def test_files_a_killed_script_left_are_swept_at_the_next_connect(
    fake: FakeObsidian, folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A script killed while its table came through a file can remove
    nothing. The next script to connect removes the client's own files that are
    more than a day old, and only those."""
    temp = tmp_path / "temp"
    temp.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(temp))
    two_days = time.time() - 2 * 86_400
    old = temp / f"obsidian_api_{'a' * 32}.csv"
    old_partial = temp / f"obsidian_api_{'b' * 32}.partial.csv"
    fresh = temp / f"obsidian_api_{'c' * 32}.csv"
    not_ours = [temp / "obsidian_api_notes.csv", temp / f"report_{'a' * 32}.csv"]
    for file in [old, old_partial, fresh, *not_ours]:
        file.write_text("x", encoding="utf-8")
    for file in [old, old_partial, *not_ours]:
        os.utime(file, (two_days, two_days))
    connect(folder)
    assert not old.exists() and not old_partial.exists()
    assert fresh.exists(), "another script may be reading it now"
    assert all(file.exists() for file in not_ours)


def test_a_traceback_printed_with_its_locals_does_not_hold_the_key(
    fake: FakeObsidian, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`pytest -l`, Jupyter's verbose tracebacks and rich print every local of
    every frame. A script interrupted while it waits for an answer (Ctrl+C on a
    long call) has the transport's frame in its traceback, so no local of it
    holds the `Authorization` header."""
    import http.client

    app = connect(folder)

    def interrupted(self: http.client.HTTPConnection) -> http.client.HTTPResponse:
        raise KeyboardInterrupt

    monkeypatch.setattr(http.client.HTTPConnection, "getresponse", interrupted)
    with pytest.raises(KeyboardInterrupt) as raised:
        app.wells.list()
    traceback = raised.value.__traceback__
    seen: list[str] = []
    while traceback is not None:
        seen.append(traceback.tb_frame.f_code.co_name)
        for name, value in traceback.tb_frame.f_locals.items():
            assert fake.token not in repr(value), f"the key is in the local `{name}`"
        traceback = traceback.tb_next
    assert "request" in seen, f"the transport's frame was walked: {seen}"


def test_every_request_says_which_client_sent_it(fake: FakeObsidian, folder: Path) -> None:
    """Every request names this client in its User-Agent, calls and job polls
    alike."""
    app = connect(folder)
    app.wells.list()
    app.status()
    expected = f"obsidian_api (Python {sys.version_info.major}.{sys.version_info.minor})"
    assert fake.user_agents, "the fake saw no request"
    assert set(fake.user_agents) == {expected}


def test_what_is_not_fetched_through_a_file(fake: FakeObsidian, folder: Path) -> None:
    """Only a typed call that answers a table and named no path: a path the
    script named, another argument refused, and `app.call` answer the refusal."""
    app = connect(folder)
    fake.handler = lambda request: _over_cap()
    with pytest.raises(FixRequestError):
        app.call("wells", action="list", wells={"set": "all"})
    assert len(fake.sent("wells")) == 1
    fake.handler = lambda request: rejected(
        "bad_args", "a file is already there", {"field": "path", "expected": "..."}, "fix_request"
    )
    with pytest.raises(FixRequestError, match="already there"):
        app.wells.list(wells={"set": "all"}, path="C:/out/wells.csv")
    assert len(fake.sent("wells")) == 2
    fake.handler = lambda request: rejected(
        "bad_args",
        "201 wells is over the 200",
        {"field": "wells", "expected": "..."},
        "fix_request",
    )
    with pytest.raises(FixRequestError, match="over the 200"):
        app.forecast.volumes(model="MAIN", wells={"set": "all"})
    assert len(fake.sent("forecast")) == 1


def test_when_the_app_will_not_write_the_clients_file_the_first_refusal_is_raised(
    fake: FakeObsidian, folder: Path
) -> None:
    """The temp folder inside the open database's folder, say: the script sees
    the refusal its call had, with the reason the file did not help as its cause."""
    app = connect(folder)
    fake.handler = lambda request: (
        rejected(
            "bad_args",
            "is in the open database's folder",
            {"field": "path", "expected": "..."},
            "fix_request",
        )
        if "path" in request
        else _over_cap()
    )
    with pytest.raises(FixRequestError, match="answered inline") as raised:
        app.wells.list(wells={"set": "all"})
    assert "database's folder" in str(raised.value.__cause__)
    assert len(fake.sent("wells")) == 2


def test_a_model_read_goes_back_through_its_set(fake: FakeObsidian, folder: Path) -> None:
    """`models get` answers the model under the keys its `set_*` takes: `name` and `segments`
    (or a shrink / yield model's two numbers), with `kind` saying which model it is."""
    app = connect(folder)
    deck = [{"start_date": "2027-01-01", "oil": 70.0, "gas": 3.25, "ngl": 25.0}]
    models = {
        "price": {"name": "STRIP", "kind": "price", "segments": deck, "field_refs": []},
        "shrink_yield": {
            "name": "PLANT",
            "kind": "shrink_yield",
            "gas_shrink_frac": 0.92,
            "ngl_yield_bbl_mmscf": 110.0,
            "field_refs": [],
        },
    }
    fake.handler = lambda request: done(
        models[request["kind"]]
        if request["action"] == "get"
        else {**models[request["action"].removeprefix("set_")], "created": False}
    )
    price = app.models.get(kind="price", name="STRIP")
    assert price["kind"] == "price" and price["segments"][0]["oil"] == 70.0
    written = app.models.set_price(name=price["name"], segments=price["segments"])
    assert fake.requests[-1]["segments"] == deck and fake.requests[-1]["name"] == "STRIP"
    assert written["segments"] == price["segments"] and written["created"] is False

    plant = app.models.get(kind="shrink_yield", name="PLANT")
    app.models.set_shrink_yield(
        name=plant["name"],
        gas_shrink_frac=plant["gas_shrink_frac"],
        ngl_yield_bbl_mmscf=plant["ngl_yield_bbl_mmscf"],
    )
    sent = fake.requests[-1]
    assert (sent["gas_shrink_frac"], sent["ngl_yield_bbl_mmscf"]) == (0.92, 110.0)


def test_a_reply_with_a_field_the_client_does_not_know_is_read(
    fake: FakeObsidian, folder: Path
) -> None:
    """A later Obsidian may add a field to any result: the client hands it over with the rest."""
    app = connect(folder)
    fake.handler = lambda request: done(
        {
            "name": "STRIP",
            "kind": "price",
            "segments": [
                {"start_date": "2027-01-01", "oil": 70.0, "gas": 3.25, "ngl": 25.0, "added": 1}
            ],
            "field_refs": [],
            "added_later": True,
        }
    )
    price = app.models.get(kind="price", name="STRIP")
    assert price["name"] == "STRIP" and dict(price)["added_later"] is True
    assert dict(price["segments"][0])["added"] == 1
