"""A job: long work the app runs while it keeps answering."""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any, Generic, TypeVar

from ._json import as_map
from .errors import JobTimeoutError, RefusedError, remedy_of

if TYPE_CHECKING:
    from .app import BaseApp

__all__ = ["Job", "Progress"]

T = TypeVar("T")

Progress = Callable[[int, int, str], None]
"""Called while a job runs with the steps done, the steps in all and a line of text."""

Refused = Callable[[RefusedError], "Job[T]"]
"""What a job does when it fails: given the refusal, the job that gets the
result another way, or the refusal raised."""

# How long one poll asks the app to hold it; the app answers sooner when the job ends.
POLL_SECS = 60
# The least time between two polls of one job, in seconds.
MIN_POLL_GAP = 0.25


class Job(Generic[T]):
    """A job the app accepted. A call that runs as a job (`app.economics.run(..)`)
    waits for it and returns its result; the same call with `.start` returns
    this instead, for a script that wants to do something else meanwhile.

        job = app.economics.run.start(wells={"set": "shown"})
        ...
        table = job.wait()              # what app.economics.run(..) returns

    `app.start("economics", action="run", ..)` does the same for any verb by
    name, with the result as the app answered it.

    `id` is None when the call answered at once and there was no job to wait for.
    """

    def __init__(
        self,
        app: BaseApp,
        job_id: str | None,
        finish: Callable[[Any], T],
        result: Any = None,
        refused: Refused[T] | None = None,
    ) -> None:
        self._app = app
        self._finish = finish
        self._result = result
        self._refused = refused
        # The job that gets this one's result another way, once it was needed
        # (a table through a file): started once, waited again by every `wait`.
        self._instead: Job[T] | None = None
        self.id: str | None = job_id

    def __repr__(self) -> str:
        return f"Job({self.id!r})"

    def status(self, wait: int = 0) -> Mapping[str, Any]:
        """Where the job is: `{"status": "running", "done_count", "total_count", "message"}`,
        or its last reply as the app answered it (`status` `done` with `result`,
        or `failed` with `reason` and `remedy`). `wait` asks the app to hold the
        answer up to that many seconds, until the job ends."""
        if self.id is None:
            return {"status": "done", "ok": True, "result": self._result}
        if self._instead is not None:
            return self._instead.status(wait)
        return self._app._job_status(self.id, wait)

    def wait(self, timeout: float | None = None, progress: Progress | None = None) -> T:
        """The result, once the job is done: what the call that started it
        returns when it waits itself (a `Table` where the result is rows).
        Raises what a refused call raises when the job fails or is canceled,
        and `JobTimeoutError` (a `TimeoutError`) when `timeout` seconds pass
        first (the job keeps running; `cancel()` stops it)."""
        if self.id is None:
            return self._finish(self._result)
        if self._instead is not None:
            return self._wait_instead(self._instead, timeout, timeout, progress)
        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            hold = (
                POLL_SECS
                if deadline is None
                else max(0, min(POLL_SECS, int(deadline - time.monotonic())))
            )
            asked = time.monotonic()
            body = self._app._job_status(self.id, hold)
            status = body.get("status")
            if status == "done":
                return self._finish(body.get("result"))
            if status == "rejected" and remedy_of(body, self._app._REASONS) == "wait":
                # The poll itself was turned away (every connection busy): the
                # job is as it was. Ask again, never in a spin.
                if deadline is not None and timeout is not None and time.monotonic() >= deadline:
                    raise JobTimeoutError(self.id, timeout)
                time.sleep(MIN_POLL_GAP)
                continue
            if status != "running":
                error = self._app._refusal(body)
                if self._refused is None:
                    raise error
                # A table with more rows than the app answers inline: the
                # client fetches it through a file (`BaseApp._spilled`). That
                # job is started once: a script that waits in slices waits for
                # the same one again, and one file is written.
                self._instead = self._refused(error)
                left = None if deadline is None else max(0.0, deadline - time.monotonic())
                return self._wait_instead(self._instead, left, timeout, progress)
            if time.monotonic() - asked < MIN_POLL_GAP:
                # The app answered at once instead of holding the poll (it
                # could not hold it, or it was the last second before `timeout`):
                # do not ask again in the same instant, nor sleep past the deadline.
                left = MIN_POLL_GAP if deadline is None else deadline - time.monotonic()
                time.sleep(max(0.0, min(MIN_POLL_GAP, left)))
            if progress is not None:
                progress(
                    int(body.get("done_count") or 0),
                    int(body.get("total_count") or 0),
                    str(body.get("message") or ""),
                )
            if deadline is not None and timeout is not None and time.monotonic() >= deadline:
                raise JobTimeoutError(self.id, timeout, str(body.get("message") or ""))

    @staticmethod
    def _wait_instead(
        instead: Job[T], left: float | None, timeout: float | None, progress: Progress | None
    ) -> T:
        """`instead`'s result within the `left` seconds of this wait's `timeout`;
        a `JobTimeoutError` names the seconds the script set."""
        try:
            return instead.wait(left, progress)
        except JobTimeoutError as late:
            if timeout is None:
                raise
            raise JobTimeoutError(late.job_id, timeout, late.progress) from None

    def cancel(self) -> bool:
        """Ask the app to stop the job; True when it was still there to stop. A
        canceled job ends as `failed` with reason `canceled`. A saving
        `forecast run` ends only once the forecasts it had queued are written
        (`wait()` then raises `canceled` with `detail["saved"]`, or
        `write_failed` when the file refused them), and one that has fit every
        well cannot be stopped: False, and it runs to its result."""
        if self.id is None:
            return False
        if self._instead is not None:
            return self._instead.cancel()
        return bool(as_map(self._app.call("cancel", job=self.id)).get("canceled"))
