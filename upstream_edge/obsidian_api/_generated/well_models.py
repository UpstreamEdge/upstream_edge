"""`well_models`: Each well's own models in a scenario (expense_model, capex_model, diff_model,
tax_model, shrink_yield_model, interest_model; the forecast and price models are the scenario's,
scenarios set): get, set.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

from collections.abc import Sequence
from typing import Unpack

from ..app import BaseApp, Dataclass
from ..types import Common, WellModelsResult, WellPickIds, WellPickSet

__all__ = ["WellModels"]


class WellModels:
    """`app.well_models`: Each well's own models in a scenario (expense_model, capex_model,
    diff_model, tax_model, shrink_yield_model, interest_model; the forecast and price models are the
    scenario's, scenarios set): get, set."""

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def get(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        scenario: str,
        **common: Unpack[Common],
    ) -> WellModelsResult:
        """`well_models get`: The wells' per-well model names in the scenario.

        Reads: changes nothing in the open database or on screen.

        Arguments:
            wells: {"ids": [..]}, {"set": "all" | "shown" | "selected"} or a bare list of PropID
                strings.
            scenario: The scenario.

        Returns:
            scenario: The scenario.
            wells: {prop_id, expense_model, capex_model, diff_model, tax_model, shrink_yield_model,
                interest_model} per well after the call, in the order named.
            missing: Ids not in the open database.
            unassigned: Wells with no assignments in the scenario; nothing is written for them.

        Example:
            # A well's own models in MAIN.
            app.well_models.get(scenario="MAIN", wells=["A1B2C3D4E5F6G7H8"])
        """
        result = self._app._invoke("well_models", {"action": "get", "wells": wells, "scenario": scenario, **common}, action="get")
        return result

    def set(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        scenario: str,
        expense_model: str | None = None,
        capex_model: str | None = None,
        diff_model: str | None = None,
        tax_model: str | None = None,
        shrink_yield_model: str | None = None,
        interest_model: str | None = None,
        **common: Unpack[Common],
    ) -> WellModelsResult:
        """`well_models set`: Assign the models named (at least one) to the wells in the scenario as
        the Econ Models well assignments do; the others stay. The econ recalc of each well follows
        when the scenario is the ribbon's.

        Writes to the database.

        Arguments:
            wells: {"ids": [..]}, {"set": "all" | "shown" | "selected"} or a bare list of PropID
                strings.
            scenario: The scenario.
            expense_model (optional): An expense model; it must exist.
            capex_model (optional): A capex model name (warns when no well has lines on it yet).
            diff_model (optional): A differential model; it must exist.
            tax_model (optional): A tax model; it must exist.
            shrink_yield_model (optional): A shrink / yield model; it must exist.
            interest_model (optional): An interest model name. Warns `model_empty` when no well has
                rows on it yet, and `wells_without_interest` naming those of the wells that have no
                interest on it (no row, or 0% working and net revenue interest): their economics are
                zero until interest set gives them one.

        Returns:
            scenario: The scenario.
            wells: {prop_id, expense_model, capex_model, diff_model, tax_model, shrink_yield_model,
                interest_model} per well after the call, in the order named.
            missing: Ids not in the open database.
            unassigned: Wells with no assignments in the scenario; nothing is written for them.

        Example:
            # Give the selected wells an expense model in MAIN; their other models stay.
            app.well_models.set(expense_model="PUD LOE", scenario="MAIN", wells={"set": "selected"})
        """
        result = self._app._invoke(
            "well_models",
            {
                "action": "set",
                "wells": wells,
                "scenario": scenario,
                "expense_model": expense_model,
                "capex_model": capex_model,
                "diff_model": diff_model,
                "tax_model": tax_model,
                "shrink_yield_model": shrink_yield_model,
                "interest_model": interest_model,
                **common,
            },
            action="set",
        )
        return result
