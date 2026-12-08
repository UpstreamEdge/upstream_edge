"""`window`: Open or close one of the app's secondary windows; describe's `windows` lists them.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

from typing import Literal, Unpack

from ..app import BaseApp
from ..types import Common, WindowResult

__all__ = ["Window"]


class Window:
    """`app.window`: Open or close one of the app's secondary windows; describe's `windows` lists
    them."""

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def open(
        self,
        *,
        window: Literal["forecast_insights", "spatial_forecasting"],
        **common: Unpack[Common],
    ) -> WindowResult:
        """`window open`: Show the window, or bring it to the front when it is already open; what it
        needs is the window's row in describe's `windows`.

        Changes at most what the window shows; nothing in the open database.

        Arguments:
            window: The window; describe's `windows` lists each with what opening it needs.

        Returns:
            window: The window named.
            open: Whether the window is open (or about to show) after the call.
            changed: false for open on a window already open (it was raised) and for close on one
                that was not.

        Example:
            # Open Forecast Insights, or bring it to the front.
            app.window.open(window="forecast_insights")
        """
        result = self._app._invoke("window", {"action": "open", "window": window, **common}, action="open")
        return result

    def close(
        self,
        *,
        window: Literal["forecast_insights", "spatial_forecasting"],
        **common: Unpack[Common],
    ) -> WindowResult:
        """`window close`: Close the window as its OS close button does; done with changed false
        when it was not open.

        Changes at most what the window shows; nothing in the open database.

        Arguments:
            window: The window; describe's `windows` lists each with what opening it needs.

        Returns:
            window: The window named.
            open: Whether the window is open (or about to show) after the call.
            changed: false for open on a window already open (it was raised) and for close on one
                that was not.

        Example:
            # Close Forecast Insights.
            app.window.close(window="forecast_insights")
        """
        result = self._app._invoke("window", {"action": "close", "window": window, **common}, action="close")
        return result
