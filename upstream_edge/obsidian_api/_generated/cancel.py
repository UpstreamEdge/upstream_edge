"""`cancel`: Stop a running job: an export still gathering is dropped; an auto-forecast stops fitting,
and forecasts it already queued for save are still written. The job ends failed with reason
canceled. A saving forecast run ends only once the forecasts it had queued are written: until then
the job is still running (message saving), then canceled with detail.saved true, or write_failed if
the file refused them; keep reading the job after the cancel. An export whose file is being written,
a snapshot whose copy has started and a saving forecast run that has fit every well cannot be
stopped: canceled false, and the job runs to its result.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

from typing import Unpack

from ..app import BaseApp
from ..types import CancelResult, Common

__all__ = ["Cancel"]


class Cancel:
    """`cancel`: Stop a running job: an export still gathering is dropped; an auto-forecast stops
    fitting, and forecasts it already queued for save are still written. The job ends failed with
    reason canceled. A saving forecast run ends only once the forecasts it had queued are written:
    until then the job is still running (message saving), then canceled with detail.saved true, or
    write_failed if the file refused them; keep reading the job after the cancel. An export whose
    file is being written, a snapshot whose copy has started and a saving forecast run that has fit
    every well cannot be stopped: canceled false, and the job runs to its result.

    Reads: changes nothing in the open database or on screen.

    Arguments:
        job: The job id an accepted reply named.

    Returns:
        job: The job.
        canceled: false when the job had already ended (its result stands) or cannot be stopped (it
            runs to its result).

    Example:
        # Stop a running job; it ends failed with reason canceled.
        app.cancel(job="a3f1-7")
    """

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def __call__(
        self,
        *,
        job: str,
        **common: Unpack[Common],
    ) -> CancelResult:
        """`cancel`: Stop a running job: an export still gathering is dropped; an auto-forecast
        stops fitting, and forecasts it already queued for save are still written. The job ends
        failed with reason canceled. A saving forecast run ends only once the forecasts it had
        queued are written: until then the job is still running (message saving), then canceled with
        detail.saved true, or write_failed if the file refused them; keep reading the job after the
        cancel. An export whose file is being written, a snapshot whose copy has started and a
        saving forecast run that has fit every well cannot be stopped: canceled false, and the job
        runs to its result.

        Reads: changes nothing in the open database or on screen.

        Arguments:
            job: The job id an accepted reply named.

        Returns:
            job: The job.
            canceled: false when the job had already ended (its result stands) or cannot be stopped
                (it runs to its result).

        Example:
            # Stop a running job; it ends failed with reason canceled.
            app.cancel(job="a3f1-7")
        """
        result = self._app._invoke("cancel", {"job": job, **common}, action=None)
        return result
