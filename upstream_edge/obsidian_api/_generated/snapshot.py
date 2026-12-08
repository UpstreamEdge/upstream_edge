"""`snapshot`: Save an archive snapshot of the open database, as Database mode's Archive button does: a
consistent copy in the versions folder, made the database's Parent; the window shows its "Saving
snapshot..." popup. The version is named by its time; there is no label. One snapshot at a time: a
second while one is written (the window's or the API's) is busy.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

from typing import Unpack

from ..app import BaseApp
from ..jobs import Job
from ..types import Common, SnapshotResult

__all__ = ["Snapshot"]


class Snapshot:
    """`snapshot`: Save an archive snapshot of the open database, as Database mode's Archive button
    does: a consistent copy in the versions folder, made the database's Parent; the window shows its
    "Saving snapshot..." popup. The version is named by its time; there is no label. One snapshot at
    a time: a second while one is written (the window's or the API's) is busy.

    Writes to the database. Runs as a job: this call waits for it (app.job_timeout,
    app.on_progress); `app.snapshot.start(..)` returns the `Job` instead.

    Returns:
        version: The version's name (<database>_YYYYMMDD_HHMM, with a letter after it when that
            minute's name is taken), now the open database's Parent.
        path: The snapshot file.

    Example:
        # Save an archive snapshot of the open database first, as a restore point. A job.
        app.snapshot()
    """

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def __call__(
        self,
        **common: Unpack[Common],
    ) -> SnapshotResult:
        """`snapshot`: Save an archive snapshot of the open database, as Database mode's Archive
        button does: a consistent copy in the versions folder, made the database's Parent; the
        window shows its "Saving snapshot..." popup. The version is named by its time; there is no
        label. One snapshot at a time: a second while one is written (the window's or the API's) is
        busy.

        Writes to the database. Runs as a job: this call waits for it (app.job_timeout,
        app.on_progress); `app.snapshot.start(..)` returns the `Job` instead.

        Returns:
            version: The version's name (<database>_YYYYMMDD_HHMM, with a letter after it when that
                minute's name is taken), now the open database's Parent.
            path: The snapshot file.

        Example:
            # Save an archive snapshot of the open database first, as a restore point. A job.
            app.snapshot()
        """
        return self.start(**common).wait(self._app.job_timeout, self._app.on_progress)

    def start(
        self,
        **common: Unpack[Common],
    ) -> Job[SnapshotResult]:
        """`snapshot`, started and not waited for: the same call as `app.snapshot(..)`, returned as
        a `Job` at once. `job.wait()` returns what that call returns; `job.status()` and
        `job.cancel()` ask about it and stop it.
        """
        return self._app._start("snapshot", {**common}, action=None)
