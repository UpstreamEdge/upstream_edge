"""The connection to a running Obsidian, and the one way every call is sent.

The typed calls (`app.wells.list(..)`, `app.forecast.run(..)`) are generated
from the API contract and all go through `BaseApp._start`, as `app.call(..)` and
`app.start(..)` do.
"""

from __future__ import annotations

import atexit
import contextlib
import dataclasses
import datetime
import enum
import json
import ntpath
import os
import re
import sys
import tempfile
import time
import uuid
import warnings
from collections.abc import Callable, Collection, Iterable, Mapping
from decimal import Decimal
from pathlib import PurePath
from types import TracebackType
from typing import Any, ClassVar, Protocol, TypeVar, cast

from ._contract import row_digest, row_shape, rows_of, still_fits
from ._json import as_list, as_map
from ._transport import (
    API_VERSION,
    NO_FOLDER,
    NOT_RUNNING,
    Discovered,
    Transport,
    default_folder,
    running,
)
from .errors import (
    ApiVersionError,
    AskUserError,
    ConnectionLostError,
    ContractChangedWarning,
    FixRequestError,
    NotRunningError,
    ObsidianApiWarning,
    ProtocolError,
    RefusedError,
    RetrySameRequestError,
    RunningObsidian,
    SeveralRunningError,
    refusal,
    remedy_of,
)
from .jobs import Job, Progress
from .tables import read_rows

__all__ = ["BaseApp", "Dataclass"]

SelfApp = TypeVar("SelfApp", bound="BaseApp")


class Dataclass(Protocol):
    """Any dataclass instance. Where an argument is an object, a dataclass with
    the same field names is taken too (those of `upstream_edge.obsidian_db`
    among them); its fields that are None are left out."""

    __dataclass_fields__: ClassVar[dict[str, Any]]


# The longest wait the app grants in one call, and what a call waits for the
# screen the client switched to.
MAX_WAIT_READY = 600
SWITCH_WAIT_READY = 60
# Added to the HTTP timeout: Obsidian answers a held call at most 40 s past its wait.
ANSWER_SLACK = 45
# Verbs that are answered before sign-in and never check a database.
UNCHECKED = ("status", "describe")
CALLER_MAX = 64
# No typed call fixed `action`: it came from `call` or `start`, where `action` is
# an ordinary argument. A typed call passes its action (None for a verb with none).
_UNTYPED: Any = object()


def to_wire(value: Any, months: Collection[str] = (), at: str = "") -> Any:
    """A Python value as the JSON the API takes: a dataclass as an object of its
    fields that are not None, a date as `YYYY-MM-DD`, an enum as its value, a
    path as text. So the dataclasses of `upstream_edge.obsidian_db` can be
    passed where the API takes the same shape. What a script has in hand from
    pandas or numpy goes the same way: a Series or an array as a list, a numpy
    number as the number, a `Decimal` as a float, a set (sorted), a range or a
    generator as a list.

    `months` names the places that take a month, as the contract's schemas mark
    them (`to_month`, `a.effective_date`, `rows[].month`), and `at` is the place
    of `value`: a date there is sent as `YYYY-MM`. Text is sent as given."""
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {
            field.name: to_wire(getattr(value, field.name), months, f"{at}.{field.name}")
            for field in dataclasses.fields(value)
            if getattr(value, field.name) is not None
        }
    if isinstance(value, Mapping):
        return {
            str(key): to_wire(item, months, f"{at}.{key}") for key, item in as_map(value).items()
        }
    if isinstance(value, (list, tuple)):
        return [to_wire(item, months, f"{at}[]") for item in as_list(value)]
    if isinstance(value, enum.Enum):
        return value.value
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()[: 7 if at in months else 10]
    if isinstance(value, PurePath):
        return str(value)
    if isinstance(value, (str, bytes, bytearray, bool, int, float)) or value is None:
        return value
    if isinstance(value, Decimal):
        return float(value)
    # numpy's arrays and numbers and a pandas Series or Index, without
    # importing either: each answers its plain Python value from `tolist`.
    plain = getattr(value, "tolist", None)
    if callable(plain):
        return to_wire(plain(), months, at)
    if isinstance(value, (set, frozenset)):
        members: list[Any] = list(cast("Iterable[Any]", value))
        try:
            ordered = sorted(members)
        except TypeError:
            ordered = sorted(members, key=str)
        return [to_wire(item, months, f"{at}[]") for item in ordered]
    if isinstance(value, Iterable):
        return [to_wire(item, months, f"{at}[]") for item in cast("Iterable[Any]", value)]
    return value


def _as_is(result: Any) -> Any:
    return result


def _over_inline(error: RefusedError) -> bool:
    """Whether a call that named no `path` was refused for the rows it has:
    `bad_args` on `path` can then mean nothing else."""
    return error.reason == "bad_args" and error.detail.get("field") == "path"


def _inline(result: Any, path: str) -> Any:
    """A result whose rows went to the file at `path`, as the app answers it
    inline: the rows read back by `field_types`, and no `path`."""
    inline = dict(as_map(result))
    inline.pop("path", None)
    inline["rows"] = list(
        read_rows(path, [str(kind) for kind in as_list(inline.get("field_types"))])
    )
    return inline


def _remove(path: str) -> None:
    """Delete a file of the client's own; one already gone is fine."""
    with contextlib.suppress(FileNotFoundError):
        os.remove(path)


# The client's own files in the temp folder (`BaseApp._spilled`) that nobody has
# read yet, each with the job that writes it.
_SPILLS: dict[str, Job[Any]] = {}
# The names those files have, the app's name for one it is still writing included.
_SPILL_NAME = re.compile(r"obsidian_api_[0-9a-f]{32}(\.partial)?\.csv")
# How old one must be before another script removes it.
_SPILL_KEPT_SECS = 86_400


def _abandon_spills() -> None:
    """When the script ends: a file of the client's own has one reader, this
    script, so one it never read (the script timed out, was interrupted or
    failed first) is removed and the job writing it is canceled."""
    while _SPILLS:
        path, job = _SPILLS.popitem()
        with contextlib.suppress(Exception):
            job.cancel()
        for left in (path, f"{path[: -len('.csv')]}.partial.csv"):
            with contextlib.suppress(OSError):
                os.remove(left)


atexit.register(_abandon_spills)


def _sweep_spills() -> None:
    """Remove the client's own temp files that are more than a day old: what a
    script that was killed, and so could remove nothing, left behind. A newer
    one may be another script's, being written or read now."""
    cutoff = time.time() - _SPILL_KEPT_SECS
    with contextlib.suppress(OSError), os.scandir(tempfile.gettempdir()) as entries:
        for entry in entries:
            if _SPILL_NAME.fullmatch(entry.name):
                with contextlib.suppress(OSError):
                    if entry.stat().st_mtime < cutoff:
                        os.remove(entry.path)


def _same_database(wanted: str, state: Mapping[str, Any]) -> bool:
    """Whether `wanted` (a path, or a bare file name) is the database `state` has open.
    Compared as Windows paths, since Obsidian's are: letter case, and a slash
    or a backslash, make no difference on any computer the script runs on."""
    name, path = state.get("database"), state.get("database_path")
    if not ntpath.dirname(wanted):
        return isinstance(name, str) and name.casefold() == wanted.casefold()
    if not isinstance(path, str):
        return False
    try:
        if os.path.samefile(wanted, path):
            return True
    except OSError:
        pass
    return ntpath.normcase(ntpath.abspath(wanted)) == ntpath.normcase(ntpath.abspath(path))


class BaseApp:
    """A running Obsidian. Use `App.connect(..)`.

    Attributes a script may read or set:

    `caller`        the label every call carries (the app shows the last caller in Settings).
    `database_id`   the database every call is for. A call is refused `wrong_database`
                    (an `AskUserError`) when the engineer has opened another one since,
                    and nothing is done. None: no check.
    `wait_ready`    seconds a call may wait while the app is busy or not ready (1 to 600).
    `switch_mode`   whether a call that needs another screen switches to it (the screen
                    the engineer sees changes). Every switch is kept in `switches`.
    `job_timeout`   seconds a call waits for its job (`JobTimeoutError` after them);
                    None waits until it ends.
    `on_progress`   called while a call waits for its job: `(done, total, message)`.
    `last_state`    the state block of the newest reply: mode, database, well counts.
    `pid`           the process id of this Obsidian.
    """

    # Filled by the generated subclass from the contract file.
    CONTRACT: ClassVar[str] = ""
    """The fingerprint of the contract this client was generated from."""
    _REASONS: ClassVar[Mapping[str, str]] = {}
    _ROWS: ClassVar[Mapping[str, tuple[str, str, str]]] = {}
    _SHAPES: ClassVar[Mapping[str, str]] = {}
    _MONTHS: ClassVar[Mapping[str, frozenset[str]]] = {}

    def __init__(
        self,
        transport: Transport,
        *,
        caller: str | None = None,
        wait_ready: int = 120,
        switch_mode: bool = True,
    ) -> None:
        self._transport = transport
        self.caller: str = (caller or os.path.basename(sys.argv[0] or "") or "python")[:CALLER_MAX]
        self.database_id: str | None = None
        self.wait_ready: int = wait_ready
        self.switch_mode: bool = switch_mode
        self.switches: list[dict[str, str]] = []
        self.job_timeout: float | None = None
        self.on_progress: Progress | None = None
        self.last_state: Mapping[str, Any] | None = None
        # Whether the calls are for one database (`connect(pin_database=True)`), also
        # while none is open: `database_id` alone cannot say, it is None then.
        self._pins_database = False
        self._contract_differs = False
        self._described: dict[str, dict[str, Mapping[str, Any]] | None] = {}
        self._warned: set[str] = set()

    # ── connecting ───────────────────────────────────────────────────────────

    @classmethod
    def connect(
        cls: type[SelfApp],
        *,
        caller: str | None = None,
        database: str | os.PathLike[str] | None = None,
        pid: int | None = None,
        wait_ready: int = 120,
        switch_mode: bool = True,
        pin_database: bool = True,
        folder: str | None = None,
    ) -> SelfApp:
        """Connect to the running Obsidian.

        `caller`        a label for this script, shown in Obsidian; the name of the script by default.
        `database`      the database the script is for: a path, or a file name. With several
                        Obsidians running, the one that has it open is chosen. When the one
                        Obsidian has another database open (or none), `AskUserError`.
        `pid`           the Obsidian to talk to when several are running.
        `wait_ready`    seconds a call may wait while the app is busy or not ready.
        `switch_mode`   False: a call that needs another screen raises `SwitchModeError`
                        instead of switching to it.
        `pin_database`  False: follow whatever database the engineer opens. By default the
                        calls are for the database open now, and are refused once another is.
                        A database this script opens itself (`app.database.open`) becomes
                        the one its calls are for, also when none was open at the connect.
        `folder`        the discovery folder, when it is not the usual one.

        Raises `NotRunningError` when there is none to connect to,
        `SeveralRunningError` when there are several and neither `pid` nor
        `database` picks one, and `ApiVersionError` when the one running speaks
        another version of the API.
        """
        _sweep_spills()
        where = folder or default_folder()
        if not where:
            raise NotRunningError(NO_FOLDER)
        found = [info for info in running(where) if pid is None or info.pid == pid]
        current = [info for info in found if info.api_version == API_VERSION]
        if not current:
            if found:
                raise ApiVersionError(API_VERSION, [info.api_version for info in found])
            raise NotRunningError(
                f"{NOT_RUNNING}; looked in {where}" + (f" for pid {pid}" if pid is not None else "")
            )
        wanted = None if database is None else os.fspath(database)
        apps = [
            cls(Transport(info), caller=caller, wait_ready=wait_ready, switch_mode=switch_mode)
            for info in current
        ]
        if wanted is not None:
            # Each is asked what it has open. One that does not answer (frozen,
            # or its listener gone) must not hide the one that has the database.
            states: list[tuple[SelfApp, Mapping[str, Any]]] = []
            silent: list[int] = []
            for info, candidate in zip(current, apps, strict=True):
                try:
                    states.append((candidate, candidate._settled(wanted)))
                except (NotRunningError, ConnectionLostError, ProtocolError, RetrySameRequestError):
                    if len(apps) == 1:
                        raise
                    silent.append(info.pid)
            matching = [app for app, state in states if _same_database(wanted, state)]
            has_open = {app.pid: _open_in(state) for app, state in states}
            has_open.update(dict.fromkeys(silent, "did not answer"))
            unanswered = "".join(
                f"; pid {pid} did not answer, so whether it has {wanted} open is not known"
                for pid in silent
            )
            if len(matching) == 1:
                app = matching[0]
            elif not matching and len(apps) == 1:
                raise states[0][0]._wrong_database(wanted, states[0][1])
            elif not matching:
                raise SeveralRunningError(
                    f"none of the {len(states)} running Obsidians that answered has {wanted} open "
                    f"({_listed(current, has_open)}){unanswered}"
                    if silent
                    else f"none of the {len(states)} running Obsidians has {wanted} open "
                    f"({_listed(current, has_open)})",
                    _records(current),
                )
            else:
                raise SeveralRunningError(
                    f"{len(matching)} running Obsidians have {wanted} open "
                    f"({_listed(current, has_open)}); pick one with pid=",
                    _records(current),
                )
        elif len(apps) > 1:
            raise SeveralRunningError(
                f"{len(apps)} Obsidians are running ({_listed(current)}); pick one with pid= or database=",
                _records(current),
            )
        else:
            app = apps[0]
            app._settled(None)
        app._pins_database = pin_database
        if pin_database and app.last_state is not None:
            pinned = app.last_state.get("database_id")
            app.database_id = pinned if isinstance(pinned, str) else None
        return app

    def _hello(self) -> Mapping[str, Any]:
        """The first call: the state, and whether this Obsidian's contract is the client's."""
        # Every connection busy (the listener's answer to a fifth at once) is
        # asked again for `wait_ready`, as `_converse` does for every call.
        until = time.monotonic() + max(0, min(self.wait_ready, MAX_WAIT_READY))
        while True:
            reply = self._send({"verb": "status", "caller": self.caller}, 0)
            if reply.get("reason") != "too_many_connections" or time.monotonic() >= until:
                break
            time.sleep(0.25)
        if reply.get("status") != "done":
            raise self._refusal(reply)
        contract = as_map(reply.get("result")).get("contract")
        self._contract_differs = bool(self.CONTRACT) and contract != self.CONTRACT
        return self.last_state or {}

    def _settled(self, wanted: str | None) -> Mapping[str, Any]:
        """The state at the connect, once a database that is still opening has
        opened. An Obsidian started on a file says no database, `reloading`,
        until the file is loaded (seconds on a large one), and a script started
        with it would be told there is none. Asked again for up to `wait_ready`
        seconds, while the state says `reloading` and the database is not there
        yet (`wanted`, or any when none is named)."""
        state = self._hello()
        deadline = time.monotonic() + max(0, min(self.wait_ready, MAX_WAIT_READY))

        def opening() -> bool:
            there = state.get("database") if wanted is None else _same_database(wanted, state)
            return bool(state.get("reloading")) and not there

        while opening() and time.monotonic() < deadline:
            time.sleep(0.25)
            state = self._hello()
        return state

    def _wrong_database(self, wanted: str, state: Mapping[str, Any]) -> RefusedError:
        opened = state.get("database_path") or state.get("database")
        reason = "wrong_database" if opened else "no_database"
        message = (
            f"Obsidian has {opened} open, not {wanted}"
            if opened
            else f"Obsidian has no database open; open {wanted} first"
        )
        return AskUserError(
            {
                "status": "rejected",
                "ok": False,
                "reason": reason,
                "remedy": "ask_user",
                "message": message,
                "detail": {"expected": wanted},
                "state": dict(state),
            },
            "ask_user",
        )

    def close(self) -> None:
        """Nothing is held open between calls; this is here for `with`."""

    def __enter__(self: SelfApp) -> SelfApp:
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        self.close()

    def __repr__(self) -> str:
        state = self.last_state or {}
        return f"{type(self).__name__}(pid={self.pid}, obsidian_version={state.get('obsidian_version')!r}, database={state.get('database')!r}, mode={state.get('mode')!r})"

    @property
    def pid(self) -> int:
        return self._transport.pid

    # ── calling ──────────────────────────────────────────────────────────────

    def call(self, verb: str, **args: Any) -> Any:
        """Any verb by name, with its arguments as the contract spells them: the
        way to a verb or an argument newer than this client. Returns the result
        as the app answered it (a job is waited for). An argument that is None
        is not sent.

            app.call("wells", action="list", wells={"set": "shown"}, columns=["operator"])
        """
        return self._invoke(verb, args)

    def start(self, verb: str, **args: Any) -> Job[Any]:
        """`call`, without waiting for a job: returns the `Job` to `wait()` for,
        ask the `status()` of or `cancel()`. A call that answers at once returns
        a job that is already done. The typed calls that run as jobs have the
        same as `.start` (`app.economics.run.start(..)`)."""
        return self._start(verb, args)

    def state(self) -> Mapping[str, Any]:
        """Where the app is now: `mode`, `database`, `database_id`, `well_count`,
        `selected_count`, `shown_count`, `signed_in`, `read_only`, `reloading`,
        `job`, `modal`. One `status` call."""
        self._invoke("status", {})
        return self.last_state or {}

    def _start(
        self,
        verb: str,
        args: Mapping[str, Any],
        finish: Callable[[Any], Any] = _as_is,
        action: Any = _UNTYPED,
        spill: bool = False,
    ) -> Job[Any]:
        """One call to its `Job`: what every typed call, `call` and `start` run.
        `finish` makes the job's result what the call returns (rows as a `Table`).
        A typed call names its `action` (None when the verb has none): an
        `action` keyword given to it would replace the call
        (`app.wells.list(action="delete")` would run `wells delete`), so it is refused
        before anything is sent, as `verb` is.

        `spill`: the call answers a table and takes a `path`. When it names
        none and the app refuses the rows inline (more than its cap), they are
        fetched through a file instead (`_spilled`)."""
        if action is not _UNTYPED and args.get("action") != action:
            raise self._not_an_argument("action", f"{verb} {action}" if action else verb)
        if verb == "database" and args.get("action") == "open":
            finish = self._following(finish)
        spills = spill and args.get("path") is None
        try:
            reply = self._converse(verb, args)
        except FixRequestError as error:
            if spills and _over_inline(error):
                return self._spilled(verb, args, finish, action, error)
            raise
        if reply.get("status") == "accepted":
            # A job that counts its rows only once it has them (`economics
            # run_cashflow`) fails with the same refusal.
            def refused(error: RefusedError) -> Job[Any]:
                if not _over_inline(error):
                    raise error
                return self._spilled(verb, args, finish, action, error)

            return Job(self, str(reply.get("job")), finish, refused=refused if spills else None)
        return Job(self, None, finish, reply.get("result"))

    def _spilled(
        self,
        verb: str,
        args: Mapping[str, Any],
        finish: Callable[[Any], Any],
        action: Any,
        refused: RefusedError,
    ) -> Job[Any]:
        """The call again with a temp file of the client's own as its `path`, for
        a table Obsidian `refused` inline (over `inline_cells_max`): the rows are
        read back by `field_types` into the inline result and the file deleted.
        If the file is refused too, the original refusal is raised. A file never
        read is cleaned up by `_abandon_spills` and `_sweep_spills`."""
        path = os.path.join(tempfile.gettempdir(), f"obsidian_api_{uuid.uuid4().hex}.csv")

        def read_back(result: Any) -> Any:
            try:
                return finish(_inline(result, path))
            finally:
                _SPILLS.pop(path, None)
                _remove(path)

        again = {**args, "path": path}
        named = args.get("request_id")
        if isinstance(named, str):
            # A `request_id` of the script's own: the app takes one id for one
            # call, and this is another (it names a file). It goes under an id
            # made from the script's, the same one whenever the call is repeated.
            again["request_id"] = uuid.uuid5(uuid.NAMESPACE_OID, f"{named} into a file").hex
        try:
            job = self._start(verb, again, read_back, action)
        except FixRequestError as error:
            if error.detail.get("field") == "path":
                raise refused from error
            raise
        _SPILLS[path] = job
        return job

    def _following(self, finish: Callable[[Any], Any]) -> Callable[[Any], Any]:
        """`finish` for a `database open`: a client whose calls are for one
        database (`database_id`) and that opens another itself goes on with
        the one it opened. So does a client that connected while no database
        was open: the one it opens is the first its calls are for. Applied when
        the result is read (`wait`, or the typed call). An unpinned client stays
        unpinned."""

        def followed(result: Any) -> Any:
            pinned = self._pins_database or self.database_id is not None
            if pinned and isinstance(result, Mapping):
                opened = as_map(result).get("database_id")
                self.database_id = opened if isinstance(opened, str) else None
            return finish(result)

        return followed

    def _invoke(
        self, verb: str, args: Mapping[str, Any], action: Any = _UNTYPED, spill: bool = False
    ) -> Any:
        """One call to its result; a job is waited for."""
        return self._start(verb, args, action=action, spill=spill).wait(
            self.job_timeout, self.on_progress
        )

    def _not_an_argument(self, field: str, key: str) -> RefusedError:
        """The refusal of a keyword that is the call itself, in the words the
        app refuses any other unknown argument."""
        expected = f"not an argument of `{key}`"
        return self._refusal(
            {
                "status": "rejected",
                "ok": False,
                "reason": "bad_args",
                "remedy": "fix_request",
                "message": f"`{field}`: {expected}",
                "detail": {"field": field, "expected": expected},
            }
        )

    def _converse(self, verb: str, args: Mapping[str, Any]) -> Mapping[str, Any]:
        """Send one call and follow the remedies the client can follow by itself,
        until the app answers `done` or `accepted`; anything else is raised."""
        action = args.get("action")
        key = f"{verb} {action}" if isinstance(action, str) else verb
        # `verb` is the call itself, never one of its arguments: sent as one it
        # would replace the call (`app.status(verb="selection")` would run `selection`).
        # Refused here in the words the app refuses any other unknown argument.
        if "verb" in args:
            raise self._not_an_argument("verb", key)
        months = self._MONTHS.get(key, ())
        body: dict[str, Any] = {"verb": verb}
        body.update(
            {
                name: to_wire(value, months, name)
                for name, value in args.items()
                if value is not None
            }
        )
        # A value JSON has no form for (an object of the caller's own, a NaN)
        # is the request's to fix, named by its argument: not a bare TypeError
        # from the encoder with the call half made.
        for name, value in body.items():
            try:
                json.dumps(value, allow_nan=False)
            except (TypeError, ValueError) as error:
                expected = f"a value that can be sent as JSON ({error})"
                raise self._refusal(
                    {
                        "status": "rejected",
                        "ok": False,
                        "reason": "bad_args",
                        "remedy": "fix_request",
                        "message": f"`{name}`: {expected}",
                        "detail": {"field": name, "expected": expected},
                    }
                ) from None
        answers, effect, _digest = self._ROWS.get(key, ("", "", ""))
        body.setdefault("caller", self.caller)
        if verb not in UNCHECKED:
            if self.database_id is not None:
                body.setdefault("database_id", self.database_id)
            # A call that changes something (the database or the screen), or
            # starts a job, carries an id so that sending it again can never
            # run it twice: a second `wells.add_filter` would add a second chip.
            if answers == "job" or effect in ("screen", "write", "destructive"):
                body.setdefault("request_id", uuid.uuid4().hex)
        self._check_contract(verb, key)

        budget = 0 if verb in UNCHECKED else int(body.pop("wait_ready", self.wait_ready) or 0)
        deadline = time.monotonic() + max(0, min(budget, MAX_WAIT_READY))
        # Every connection busy is the listener's answer, given before the
        # request is read: `status` and `describe` meet it like any call, and
        # are asked again for the client's own `wait_ready`.
        crowded_until = (
            time.monotonic() + max(0, min(self.wait_ready, MAX_WAIT_READY))
            if verb in UNCHECKED
            else deadline
        )
        switched = resent_write = resent_timeout = rediscovered = False
        while True:
            # Rounded: the first send is the whole wait, however fine the clock.
            left = deadline - time.monotonic()
            reply = self._send(body, round(left) if left >= 1 else 0)
            if reply.get("status") in ("done", "accepted"):
                return reply
            # The remedy the reply names says what to do, whatever the reason.
            remedy = remedy_of(reply, self._REASONS)
            detail = as_map(reply.get("detail"))
            until = crowded_until if reply.get("reason") == "too_many_connections" else deadline
            if remedy == "wait" and time.monotonic() < until:
                # busy and not_ready were held by the app for the wait it was
                # given; the others (a popup, too many connections) are asked again.
                pause = float(detail.get("retry_after_ms") or 250) / 1000
                time.sleep(max(0.05, min(pause, 2.0, until - time.monotonic())))
                continue
            if (
                reply.get("reason") == "no_database"
                and as_map(reply.get("state")).get("reloading")
                and time.monotonic() < deadline
            ):
                # A database is opening where none was open (Obsidian just
                # started on a file): the app says there is none until it is
                # loaded. Waited out like `busy`.
                time.sleep(max(0.05, min(0.25, deadline - time.monotonic())))
                continue
            target = detail.get("switch_to")
            if (
                remedy == "switch_mode"
                and self.switch_mode
                and not switched
                and verb != "mode"
                and isinstance(target, str)
            ):
                # Nothing ran: the readiness check refuses before the verb.
                moved = self._send({"verb": "mode", "mode": target, "caller": body["caller"]}, 25)
                if moved.get("status") != "done":
                    raise self._refusal(moved)
                previous = as_map(moved.get("result")).get("previous")
                self.switches.append({"verb": key, "from": str(previous), "to": target})
                switched = True
                deadline = max(deadline, time.monotonic() + SWITCH_WAIT_READY)
                continue
            if remedy == "retry_then_ask_user" and detail.get("rolled_back") and not resent_write:
                resent_write = True
                time.sleep(1.0)  # nothing was written; let a file-sync program's lock clear
                continue
            if (
                remedy == "retry_same_request"
                and not resent_timeout
                and ("request_id" in body or effect in ("read", "screen"))
            ):
                resent_timeout = True
                continue
            if remedy == "rediscover" and not rediscovered:
                rediscovered = True
                if self._transport.reread():
                    continue
            raise self._refusal(reply)

    def _send(self, body: Mapping[str, Any], wait_ready: int) -> dict[str, Any]:
        """One POST. Keeps the reply's state and passes its notices on as warnings.
        A reply that never came is raised with the call and its `request_id`."""
        sent = dict(body)
        if wait_ready >= 1:
            sent["wait_ready"] = wait_ready
        try:
            reply = self._transport.request("POST", "/v1", sent, wait_ready + ANSWER_SLACK)
        except ConnectionLostError as lost:
            raise _lost_call(lost, sent) from None
        self._note(reply)
        return reply

    def _job_status(self, job: str, wait: int) -> dict[str, Any]:
        """One poll of a job. The app answers 200 for a job it found, whether it
        runs, is done or failed: the body's `status` says which."""
        path = f"/v1/jobs/{job}" + (f"?wait={wait}" if wait else "")
        try:
            body = self._transport.request("GET", path, None, wait + ANSWER_SLACK)
        except ConnectionLostError as lost:
            raise ConnectionLostError(
                f"{lost} while asking about job {job}: the job is as it was; ask again",
                may_have_run=lost.may_have_run,
            ) from None
        if body.get("status") != "running":
            self._note(body)
        return body

    def _note(self, reply: Mapping[str, Any]) -> None:
        if isinstance(reply.get("state"), Mapping):
            self.last_state = as_map(reply.get("state"))
        for item in as_list(reply.get("warnings")):
            notice = as_map(item)
            if notice:
                warnings.warn(
                    f"{notice.get('code')}: {notice.get('message')}",
                    ObsidianApiWarning,
                    stacklevel=6,
                )

    def _refusal(self, reply: Mapping[str, Any]) -> RefusedError:
        return refusal(reply, self._REASONS)

    # ── the contract ─────────────────────────────────────────────────────────

    def _check_contract(self, verb: str, key: str) -> None:
        """When this Obsidian's contract is not the one the client was generated
        from, ask it once how it describes the verb and warn, once per action,
        when the action about to be called no longer fits the one the client
        was generated for. What this Obsidian has more of (an optional argument,
        another choice, a field of the result) is not said: a script written
        for the client's contract runs as written."""
        if (
            not self._contract_differs
            or key not in self._ROWS
            or key in self._warned
            or verb in UNCHECKED
        ):
            return
        if verb not in self._described:
            rows: dict[str, Mapping[str, Any]] | None = None
            try:
                reply = self._send(
                    {"verb": "describe", "caller": self.caller, "verbs": [verb], "schemas": True}, 0
                )
                result = as_map(reply.get("result"))
                if reply.get("status") == "done":
                    rows = rows_of(result.get("verbs"))
            except Exception:  # noqa: BLE001  a check never fails the call it precedes
                rows = None
            self._described[verb] = rows
        described = self._described[verb]
        if described is None:
            return  # it could not be asked: nothing is known, so nothing is said
        theirs = described.get(key)
        if theirs is None:
            # It described the verb and this action is not there: the client is
            # the newer of the two, and the refusal that follows will not say so.
            if described:
                self._warned.add(key)
                version = (self.last_state or {}).get("obsidian_version")
                warnings.warn(
                    f"`{key}`: Obsidian {version} does not have this action, which this client knows: "
                    "Obsidian is the older of the two. The call was still sent and will be refused; "
                    "update Obsidian.",
                    ContractChangedWarning,
                    stacklevel=6,  # the line of the script that made the call
                )
            return
        if row_digest(theirs) == self._ROWS[key][2]:
            return
        try:
            fits = still_fits(as_map(json.loads(self._SHAPES[key])), row_shape(theirs))
        except (KeyError, ValueError):
            fits = False  # no shape to compare with: another digest is a difference
        if not fits:
            self._warned.add(key)
            version = (self.last_state or {}).get("obsidian_version")
            warnings.warn(
                f"`{key}`: Obsidian {version} describes this action differently from the contract this client was "
                "generated from: an argument or a field of the result this client knows has changed or is not "
                "there. The call was still sent. Upgrade the older of the two: this client with "
                "`pip install --upgrade upstream-edge`, or Obsidian.",
                ContractChangedWarning,
                stacklevel=6,  # the line of the script that made the call
            )


def _lost_call(lost: ConnectionLostError, sent: Mapping[str, Any]) -> ConnectionLostError:
    """A reply that never came, with the call it was for and what to do about it."""
    action = sent.get("action")
    verb = f"{sent.get('verb')} {action}" if isinstance(action, str) else str(sent.get("verb"))
    request_id = sent.get("request_id")
    request_id = request_id if isinstance(request_id, str) else None
    if not lost.may_have_run:
        advice = f"nothing was sent, so `{verb}` did not run; send it again"
    elif request_id is not None:
        advice = (
            f"`{verb}` may have run. Send the same call again with request_id={request_id!r} "
            "(within ten minutes and the next 100 writes, Obsidian does not run one id twice), "
            "or read the result back"
        )
    else:
        advice = (
            f"`{verb}` may have run. It carried no request_id: send it again when it only "
            "reads, or read the result back first"
        )
    return ConnectionLostError(
        f"{lost}: {advice}", verb=verb, request_id=request_id, may_have_run=lost.may_have_run
    )


def _listed(found: list[Discovered], has_open: Mapping[int, str] | None = None) -> str:
    """The running Obsidians by pid, each with what it has open when that was asked."""
    return "; ".join(
        f"pid {info.pid}: Obsidian {info.obsidian_version}, started {info.started}"
        + (f", {has_open[info.pid]}" if has_open and info.pid in has_open else "")
        for info in found
    )


def _open_in(state: Mapping[str, Any]) -> str:
    """What one Obsidian has open, for a message: the path, else the name."""
    path, name = state.get("database_path"), state.get("database")
    if isinstance(path, str) and path:
        return f"has {path} open"
    if isinstance(name, str) and name:
        return f"has {name} open"
    return "no database open"


def _records(found: list[Discovered]) -> list[RunningObsidian]:
    return [RunningObsidian(info.pid, info.obsidian_version, info.started) for info in found]
