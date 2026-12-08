"""What a call can raise.

Every error of this package is an `ObsidianApiError`. Which class means what:

    NotRunningError        no Obsidian to talk to: none is running, its Local API is
                           off, or the one this client was connected to has closed
    SeveralRunningError    several are running and neither `pid` nor `database`
                           picks one; `running` lists them
    ApiVersionError        the running Obsidian speaks another API version
    RefusedError           the app answered and refused the call, or a job it started
                           failed: one subclass per remedy (below)
    ConnectionLostError    a call was sent, or may have been, and no reply was read;
                           `request_id` is the id to send it again under
    ProtocolError          Obsidian answered something that is not a reply
    JobTimeoutError        `Job.wait(timeout=..)` ran out; the job keeps running.
                           Also a built-in `TimeoutError`

The app refuses a call with a `reason` (what happened) and a `remedy` (what to
do next). There is one subclass of `RefusedError` per remedy, so the class a
script catches says what to do and `reason` says why.

    WaitError              wait                  ask again later, unchanged
    SwitchModeError        switch_mode           the call needs another screen
    AcknowledgeError       acknowledge           a warning has to be accepted first
    FixRequestError        fix_request           an argument is wrong
    PrepareError           prepare               another call must come first
    RetrySameRequestError  retry_same_request    send it again under the same request_id
    RediscoverError        rediscover            connect again
    AskUserError           ask_user              only the engineer at the screen can fix it
    RetryThenAskUserError  retry_then_ask_user   the database refused a write
    StopError              stop                  nothing to retry

    try:
        app.forecast.copy(model="MAIN", to_model="MAIN before script")
    except FixRequestError as error:      # an argument is wrong
        print(error.reason, error.message, error.detail.get("choices"))
    except AskUserError as error:         # only the engineer at the screen can fix it
        print(error.message)

The remedy is the one the reply names. A reply that names none (an older
Obsidian's) is read by the reasons table of the contract this client was
generated from. The client follows the remedies it can follow by itself before
it raises (it waits, switches the mode when allowed, sends a safe call once
more), so an exception means the script or the engineer has to decide.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, NamedTuple

__all__ = [
    "AcknowledgeError",
    "ApiVersionError",
    "AskUserError",
    "ConnectionLostError",
    "ContractChangedWarning",
    "FixRequestError",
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
    "WaitError",
]


class ObsidianApiError(Exception):
    """Every error this package raises.

    `message`  the error in a sentence, for a person. Every error has one, so
               `except ObsidianApiError as error` can always show `error.message`.
    """

    message: str

    def __init__(self, *args: object) -> None:
        super().__init__(*args)
        # A subclass that has a message of its own set it before it got here.
        if not hasattr(self, "message"):
            self.message = str(self)

    def _rebuilt_from(self) -> tuple[object, ...]:
        """The arguments that rebuild this error when it is unpickled (as a
        process-pool worker hands its error to the parent). The default, the
        message alone, does not fit a class whose constructor takes others."""
        return self.args

    def __reduce__(self) -> tuple[Any, ...]:
        return (type(self), self._rebuilt_from(), dict(vars(self)))


class NotRunningError(ObsidianApiError):
    """No Obsidian to talk to: none is running, its Local API is off (Settings >
    Local API for scripts and AI agents), or the one this client was connected
    to has closed."""


class RunningObsidian(NamedTuple):
    """One running Obsidian, as `SeveralRunningError.running` lists it."""

    pid: int
    obsidian_version: str
    started: str


class SeveralRunningError(ObsidianApiError):
    """Several Obsidians are running and nothing picks one: neither `pid` nor
    `database` was given, or the database named is open in none of them, or in
    more than one. Connect again with `pid=`.

    `running`  the Obsidians that are running, each `(pid, obsidian_version, started)`.
    """

    def __init__(self, message: str, running: Sequence[RunningObsidian]) -> None:
        self.running: list[RunningObsidian] = list(running)
        super().__init__(message)

    def _rebuilt_from(self) -> tuple[object, ...]:
        return (self.message, self.running)


class ApiVersionError(ObsidianApiError):
    """The running Obsidian speaks another version of the API than this client.
    Upgrade the older of the two.

    `client_version`  the API version this client speaks.
    `app_versions`    the API versions of the Obsidians that are running.
    """

    def __init__(self, client_version: int, app_versions: Sequence[int]) -> None:
        self.client_version: int = client_version
        self.app_versions: list[int] = sorted(set(app_versions))
        listed = ", ".join(str(version) for version in self.app_versions)
        super().__init__(
            f"the running Obsidian speaks API version {listed} and this client version "
            f"{client_version}: upgrade the older of the two"
        )

    def _rebuilt_from(self) -> tuple[object, ...]:
        return (self.client_version, self.app_versions)


class ConnectionLostError(ObsidianApiError):
    """A request was sent, or may have been, and no reply was read: the
    connection broke, or no answer came within the client's timeout. Obsidian
    still runs (when it has closed, `NotRunningError` is raised instead).

    `verb`          the call, as `verb` or `verb action`; None for a question about a job.
    `request_id`    the id the call was sent under; None when it carried none (a call
                    that changes no data carries none).
    `may_have_run`  False only when it is certain that nothing was sent.

    Send the same call again with `request_id=error.request_id`: within ten
    minutes and the next 100 writes, while the same Obsidian is still open, it
    does not run one id twice and answers what the first one answered. Later than that, or after
    Obsidian was restarted, read back what the call would have changed first.
    """

    def __init__(
        self,
        message: str,
        *,
        verb: str | None = None,
        request_id: str | None = None,
        may_have_run: bool = True,
    ) -> None:
        self.verb: str | None = verb
        self.request_id: str | None = request_id
        self.may_have_run: bool = may_have_run
        super().__init__(message)


class ProtocolError(ObsidianApiError):
    """Obsidian answered something that is not JSON, or not a reply of the API
    (another program on the port, or a fault in Obsidian)."""


class JobTimeoutError(ObsidianApiError, TimeoutError):
    """`Job.wait(timeout=..)` ran out, or `app.job_timeout` did for a call that
    waits for its job. The job keeps running: `wait()` again, or `cancel()` it.
    Also a built-in `TimeoutError`.

    `job_id`    the job.
    `timeout`   the seconds that were waited.
    `progress`  the job's last line of progress; empty when it gave none.
    """

    def __init__(self, job_id: str, timeout: float, progress: str = "") -> None:
        self.job_id: str = job_id
        self.timeout: float = timeout
        self.progress: str = progress
        text = f"job {job_id} is still running after {timeout:.0f} s"
        self.message: str = f"{text}: {progress}" if progress else text
        super().__init__(self.message)

    def _rebuilt_from(self) -> tuple[object, ...]:
        return (self.job_id, self.timeout, self.progress)


class RefusedError(ObsidianApiError):
    """The app refused a call, or a job it started failed. A refusal is raised as
    one of the subclasses, one per remedy; this class itself only when the
    remedy is one this client does not know (a newer Obsidian's), or the reply
    names none and the reason is unknown too.

    `reason`   what happened, a short stable word (`bad_args`, `wrong_mode`, ..).
    `message`  the same in a sentence, for a person.
    `detail`   the fields that come with the reason (`field`, `expected`, `choices`, ..); empty when none.
    `remedy`   what to do next, as the reply names it; None when nothing says.
    `state`    where the app was when it refused (the state block of the reply), when it said.
    `reply`    the whole reply.
    """

    def __init__(self, reply: Mapping[str, Any], remedy: str | None = None) -> None:
        self.reply: Mapping[str, Any] = reply
        self.reason: str = str(reply.get("reason") or "unknown")
        said = str(reply.get("message") or "")
        # A reply with no sentence still gives every error a message: its reason.
        self.message: str = said or self.reason
        detail = reply.get("detail")
        self.detail: Mapping[str, Any] = detail if isinstance(detail, Mapping) else {}
        state = reply.get("state")
        self.state: Mapping[str, Any] | None = state if isinstance(state, Mapping) else None
        self.remedy: str | None = remedy
        super().__init__(f"{self.reason}: {said}" if said else self.reason)

    def _rebuilt_from(self) -> tuple[object, ...]:
        return (self.reply, self.remedy)


class WaitError(RefusedError):
    """Remedy `wait`: the app is busy or not ready (a recalculation, a reload, a
    screen loading, a popup open). The client already waited as long as
    `wait_ready` allows; ask again later, unchanged."""


class SwitchModeError(RefusedError):
    """Remedy `switch_mode`: the call needs another screen, and
    `detail["switch_to"]` names it. Raised only when the client was told not to
    switch (`switch_mode=False`) or the switch itself did not help."""


class AcknowledgeError(RefusedError):
    """Remedy `acknowledge`: the app wants a warning accepted first. Show the user
    the message; once they accept, send the call again with
    `acknowledge=error.detail["acknowledge"]`."""


class FixRequestError(RefusedError):
    """Remedy `fix_request`: the request is wrong. `detail["field"]` names the
    argument, `detail["expected"]` what it must be, `detail["choices"]` the values
    that would have been accepted."""


class PrepareError(RefusedError):
    """Remedy `prepare`: another call must come first; `detail["first"]` names it."""


class RetrySameRequestError(RefusedError):
    """Remedy `retry_same_request`: the app did not answer in time. The client
    already sent the call once more under the same `request_id` (it never runs
    twice); send it again the same way, or check what it did."""


class RediscoverError(RefusedError):
    """Remedy `rediscover`: this Obsidian is closing or has restarted. Connect again."""


class AskUserError(RefusedError):
    """Remedy `ask_user`: only the engineer at the screen can fix it (not signed
    in, no database open, another database open, a read-only database, a
    license, a screen or a step the app cannot name). Tell them the message."""


class RetryThenAskUserError(RefusedError):
    """Remedy `retry_then_ask_user`: the database refused a write. The client
    already sent it once more when nothing had been written
    (`detail["rolled_back"]`). Stop and tell the engineer the message;
    `detail["written"]` lists what did land when part of it did."""


class StopError(RefusedError):
    """Remedy `stop`: nothing to retry (a canceled job, an unknown job, an
    internal error). Report the message."""


REMEDY_ERRORS: Mapping[str, type[RefusedError]] = {
    "wait": WaitError,
    "switch_mode": SwitchModeError,
    "acknowledge": AcknowledgeError,
    "fix_request": FixRequestError,
    "prepare": PrepareError,
    "retry_same_request": RetrySameRequestError,
    "rediscover": RediscoverError,
    "ask_user": AskUserError,
    "retry_then_ask_user": RetryThenAskUserError,
    "stop": StopError,
}


def remedy_of(reply: Mapping[str, Any], reasons: Mapping[str, str]) -> str | None:
    """What a rejected reply or a failed job says to do next: the remedy the
    reply names, which can differ from the usual one of its reason (a
    `wrong_mode` with no screen to switch to says `ask_user`). A reply that
    names none is read by `reasons`, the contract's reason -> remedy table;
    None when that does not know the reason either."""
    named = reply.get("remedy")
    if isinstance(named, str) and named:
        return named
    return reasons.get(str(reply.get("reason")))


def refusal(reply: Mapping[str, Any], reasons: Mapping[str, str]) -> RefusedError:
    """The exception for a rejected reply or a failed job, by its remedy. A
    remedy this client has no class for is a plain `RefusedError` that carries
    the word."""
    remedy = remedy_of(reply, reasons)
    return REMEDY_ERRORS.get(remedy or "", RefusedError)(reply, remedy)


class ObsidianApiWarning(UserWarning):
    """A notice the app put on a reply (a deprecation, a value it clamped)."""


class ContractChangedWarning(ObsidianApiWarning):
    """The running Obsidian describes an action differently from the contract this
    client was generated from, in a way a call written for this client can meet:
    an argument is gone or reads differently, a new one is required, or a field
    of the result is no longer answered. What a newer Obsidian only adds (an
    optional argument, another choice, a field of the result) never warns.
    Upgrade whichever is older, this package or Obsidian."""
