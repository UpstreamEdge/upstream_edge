"""`interest`: Each well's WI / NRI schedule on an interest model (the library's set_interest): get,
set.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

from collections.abc import Sequence
from typing import Unpack

from ..app import BaseApp, Dataclass
from ..types import Common, InterestResult, InterestSegment, InterestSegmentInput, InterestSetResult, WellPickIds, WellPickSet

__all__ = ["Interest"]


class Interest:
    """`app.interest`: Each well's WI / NRI schedule on an interest model (the library's
    set_interest): get, set."""

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def get(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        model: str,
        **common: Unpack[Common],
    ) -> InterestResult:
        """`interest get`: The wells' WI / NRI schedules on the model, in percent.

        Reads: changes nothing in the open database or on screen.

        Arguments:
            wells: {"ids": [..]}, {"set": "all" | "shown" | "selected"} or a bare list of PropID
                strings.
            model: The model name (not blank, no `<>`). A new name is one line of at most 128
                characters (no tab, line break or other control character). No new model is named
                `Individual`, the word a read answers for a well's own model.

        Returns:
            model: The interest model.
            wells: {prop_id, segments [{start, wi_pct, nri_pct}]} per well, in the order named.
            missing: Ids not in the open database.

        Example:
            # A well's WI and NRI schedule on MAIN, in percent.
            app.interest.get(model="MAIN", wells=["A1B2C3D4E5F6G7H8"])
        """
        result = self._app._invoke("interest", {"action": "get", "wells": wells, "model": model, **common}, action="get")
        return result

    def set(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        model: str,
        segments: Sequence[InterestSegmentInput | InterestSegment | Dataclass],
        **common: Unpack[Common],
    ) -> InterestSetResult:
        """`interest set`: Replace the wells' interest schedule on the model through the Interest
        editor's save; a new model is first created for every well at zero, as the editor's New
        Model does. Each well's econ recalc follows.

        Writes to the database.

        Arguments:
            wells: {"ids": [..]}, {"set": "all" | "shown" | "selected"} or a bare list of PropID
                strings.
            model: The model name (not blank, no `<>`). A new name is one line of at most 128
                characters (no tab, line break or other control character). No new model is named
                `Individual`, the word a read answers for a well's own model.
            segments: {start (YYYY-MM-DD; one per month), wi_pct, nri_pct (0 to 100: 75.0 is 75%)}
                per segment, 1 to 1,200; every well named gets this schedule. The first segment's
                interests also hold for every month before its start (the price deck is the one
                model that does not hold its first segment back). Warns `interest_fractions` when
                every value sent is 1 or less and one is above 0: the schedule is saved as sent (1.0
                is one percent), and the warning says so in case fractions were meant as percents.

        Returns:
            model: The interest model.
            created: The call started the model (every other well at zero, as the editor's New Model
                does); false when it wrote to one that existed.
            wells: {prop_id, segments [{start, wi_pct, nri_pct}]} per well after the call, in the
                order named.
            missing: Ids not in the open database.

        Example:
            # 100% working interest and 75% net revenue interest from January 2027.
            app.interest.set(
                model="MAIN",
                segments=[{"nri_pct": 75, "start": "2027-01-01", "wi_pct": 100}],
                wells={"set": "selected"},
            )
        """
        result = self._app._invoke(
            "interest",
            {
                "action": "set",
                "wells": wells,
                "model": model,
                "segments": segments,
                **common,
            },
            action="set",
        )
        return result
