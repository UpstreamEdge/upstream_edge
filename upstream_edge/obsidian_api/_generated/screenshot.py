"""`screenshot`: Save a PNG of a window as it is on screen, the interface included, and answer a sample
of it so a client can tell a blank frame without reading the file. A minimized window has nothing to
capture and fails the job.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

from typing import Literal, Unpack

from ..app import BaseApp
from ..jobs import Job
from ..types import Common, ScreenshotResult

__all__ = ["Screenshot"]


class Screenshot:
    """`screenshot`: Save a PNG of a window as it is on screen, the interface included, and answer a
    sample of it so a client can tell a blank frame without reading the file. A minimized window has
    nothing to capture and fails the job.

    Reads: changes nothing in the open database or on screen. Runs as a job: this call waits for it
    (app.job_timeout, app.on_progress); `app.screenshot.start(..)` returns the `Job` instead.

    Arguments:
        path: Where the PNG goes: absolute, ending in .png, in a folder that exists, never inside
            Obsidian's own folders. A path on another computer is taken as a mapped drive letter, or
            as \\\\server\\share on the server the open database is on; any other server is
            bad_args.
        window (optional): The window to capture; the main window when left out. A secondary window
            must be open (needs_step with first `window open`).
        overwrite (optional): Replace a file already at path; refused without it.

    Returns:
        path: The PNG written.
        window: The window captured.
        width_px: The image's width in pixels.
        height_px: The image's height in pixels.
        distinct_color_count: Distinct colors in a 64 x 64 sample of the image: a blank or one-color
            frame has very few.
        top_color_pct: The share of the sample (0 to 100) taken by its most common color.

    Example:
        # Save the main window as a PNG. A job; its result samples the image.
        app.screenshot(path="C:/out/main.png")
        # Save the open Forecast Insights window, replacing the file.
        app.screenshot(overwrite=True, path="C:/out/insights.png", window="forecast_insights")
    """

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def __call__(
        self,
        *,
        path: str,
        window: Literal["main", "forecast_insights", "spatial_forecasting"] | None = None,
        overwrite: bool | None = None,
        **common: Unpack[Common],
    ) -> ScreenshotResult:
        """`screenshot`: Save a PNG of a window as it is on screen, the interface included, and
        answer a sample of it so a client can tell a blank frame without reading the file. A
        minimized window has nothing to capture and fails the job.

        Reads: changes nothing in the open database or on screen. Runs as a job: this call waits for
        it (app.job_timeout, app.on_progress); `app.screenshot.start(..)` returns the `Job` instead.

        Arguments:
            path: Where the PNG goes: absolute, ending in .png, in a folder that exists, never
                inside Obsidian's own folders. A path on another computer is taken as a mapped drive
                letter, or as \\\\server\\share on the server the open database is on; any other
                server is bad_args.
            window (optional): The window to capture; the main window when left out. A secondary
                window must be open (needs_step with first `window open`).
            overwrite (optional): Replace a file already at path; refused without it.

        Returns:
            path: The PNG written.
            window: The window captured.
            width_px: The image's width in pixels.
            height_px: The image's height in pixels.
            distinct_color_count: Distinct colors in a 64 x 64 sample of the image: a blank or
                one-color frame has very few.
            top_color_pct: The share of the sample (0 to 100) taken by its most common color.

        Example:
            # Save the main window as a PNG. A job; its result samples the image.
            app.screenshot(path="C:/out/main.png")
            # Save the open Forecast Insights window, replacing the file.
            app.screenshot(overwrite=True, path="C:/out/insights.png", window="forecast_insights")
        """
        return self.start(
            path=path,
            window=window,
            overwrite=overwrite,
            **common,
        ).wait(self._app.job_timeout, self._app.on_progress)

    def start(
        self,
        *,
        path: str,
        window: Literal["main", "forecast_insights", "spatial_forecasting"] | None = None,
        overwrite: bool | None = None,
        **common: Unpack[Common],
    ) -> Job[ScreenshotResult]:
        """`screenshot`, started and not waited for: the same call as `app.screenshot(..)`, returned
        as a `Job` at once. `job.wait()` returns what that call returns; `job.status()` and
        `job.cancel()` ask about it and stop it.

        Arguments:
            path: Where the PNG goes: absolute, ending in .png, in a folder that exists, never
                inside Obsidian's own folders. A path on another computer is taken as a mapped drive
                letter, or as \\\\server\\share on the server the open database is on; any other
                server is bad_args.
            window (optional): The window to capture; the main window when left out. A secondary
                window must be open (needs_step with first `window open`).
            overwrite (optional): Replace a file already at path; refused without it.
        """
        return self._app._start("screenshot", {"path": path, "window": window, "overwrite": overwrite, **common}, action=None)
