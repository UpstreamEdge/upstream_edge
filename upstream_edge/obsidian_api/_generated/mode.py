"""`mode`: Switch the app's mode as the ribbon's buttons and the Modeling tabs do: Database, a Modeling
tab, Reservoir. done means the mode is set, and its screen draws right after; a target that needs a
database is no_database without one.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

from typing import Literal, Unpack

from ..app import BaseApp
from ..types import Common, ModeResult

__all__ = ["Mode"]


class Mode:
    """`mode`: Switch the app's mode as the ribbon's buttons and the Modeling tabs do: Database, a
    Modeling tab, Reservoir. done means the mode is set, and its screen draws right after; a target
    that needs a database is no_database without one.

    Changes at most what the window shows; nothing in the open database.

    Arguments:
        mode: The mode to switch to, one of the values listed. A modeling.* name sets the primary
            mode and the Modeling tab together.

    Returns:
        mode: Where the app is after the call: the target, as the reply's state.mode says too.
        previous: Where the app was; always a target, so a script switches back with it.
        changed: false when the app was already there; nothing changed.

    Example:
        # Show the Forecast screen; the result's previous switches back.
        app.mode(mode="modeling.forecast")
    """

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def __call__(
        self,
        *,
        mode: Literal["database", "modeling.overview", "modeling.forecast", "modeling.timeline", "modeling.econ_models", "modeling.economics", "modeling.sensitivities", "reservoir"],
        **common: Unpack[Common],
    ) -> ModeResult:
        """`mode`: Switch the app's mode as the ribbon's buttons and the Modeling tabs do: Database,
        a Modeling tab, Reservoir. done means the mode is set, and its screen draws right after; a
        target that needs a database is no_database without one.

        Changes at most what the window shows; nothing in the open database.

        Arguments:
            mode: The mode to switch to, one of the values listed. A modeling.* name sets the
                primary mode and the Modeling tab together.

        Returns:
            mode: Where the app is after the call: the target, as the reply's state.mode says too.
            previous: Where the app was; always a target, so a script switches back with it.
            changed: false when the app was already there; nothing changed.

        Example:
            # Show the Forecast screen; the result's previous switches back.
            app.mode(mode="modeling.forecast")
        """
        result = self._app._invoke("mode", {"mode": mode, **common}, action=None)
        return result
