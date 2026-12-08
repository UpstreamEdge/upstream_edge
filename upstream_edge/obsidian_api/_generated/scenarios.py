"""`scenarios`: The scenarios (a forecast model and a price model for every well, plus each well's own
expense, capex, diff, tax, shrink-yield and interest models): list, create, set, delete.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

from typing import Unpack

from ..app import BaseApp
from ..types import Common, ScenarioResult

__all__ = ["Scenarios"]


class Scenarios:
    """`app.scenarios`: The scenarios (a forecast model and a price model for every well, plus each
    well's own expense, capex, diff, tax, shrink-yield and interest models): list, create, set,
    delete."""

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def list(
        self,
        **common: Unpack[Common],
    ) -> ScenarioResult:
        """`scenarios list`: Every scenario with its forecast and price model.

        Reads: changes nothing in the open database or on screen.

        Returns:
            scenarios: {name, forecast_model, price_model} per scenario, in the dropdown's order.

        Example:
            # Every scenario with its forecast and price model.
            app.scenarios.list()
        """
        result = self._app._invoke("scenarios", {"action": "list", **common}, action="list")
        return result

    def create(
        self,
        *,
        name: str,
        copy_from: str | None = None,
        **common: Unpack[Common],
    ) -> ScenarioResult:
        """`scenarios create`: Create a scenario as the New Scenario window does. The ribbon stays
        on its scenario (economics set picks the new one; economics run can run it beside the
        ribbon).

        Writes to the database.

        Arguments:
            name: The new scenario (not blank, no `<>`); bad_args when it exists. A new name is one
                line of at most 128 characters (no tab, line break or other control character).
            copy_from (optional): The scenario whose forecast model, price model and per-well
                assignments the new one copies; MAIN when absent.

        Returns:
            name: The scenario the call created, set or deleted.
            scenarios: {name, forecast_model, price_model} per scenario after the call, in the
                dropdown's order.

        Example:
            # A scenario copied from MAIN; the ribbon stays where it is.
            app.scenarios.create(copy_from="MAIN", name="STRIP HIGH")
        """
        result = self._app._invoke("scenarios", {"action": "create", "name": name, "copy_from": copy_from, **common}, action="create")
        return result

    def set(
        self,
        *,
        name: str,
        forecast_model: str | None = None,
        price_model: str | None = None,
        **common: Unpack[Common],
    ) -> ScenarioResult:
        """`scenarios set`: Set the scenario's forecast model and/or price model (at least one) as
        the scenario settings do; the econ recalc follows when it is the ribbon's.

        Writes to the database.

        Arguments:
            name: The scenario.
            forecast_model (optional): The scenario's forecast model. The one name that is accepted
                when it matches nothing: a scenario may be set up before its forecasts are run, so a
                model with no forecasts yet is taken with a warning that names it (its wells run
                without a forecast until it has some). Every other name that matches nothing is
                bad_args with the names under detail.choices.
            price_model (optional): The scenario's price model; it must exist.

        Returns:
            name: The scenario the call created, set or deleted.
            scenarios: {name, forecast_model, price_model} per scenario after the call, in the
                dropdown's order.

        Example:
            # Point a scenario at a price model.
            app.scenarios.set(name="STRIP HIGH", price_model="STRIP HIGH")
        """
        result = self._app._invoke(
            "scenarios",
            {
                "action": "set",
                "name": name,
                "forecast_model": forecast_model,
                "price_model": price_model,
                **common,
            },
            action="set",
        )
        return result

    def delete(
        self,
        *,
        name: str,
        **common: Unpack[Common],
    ) -> ScenarioResult:
        """`scenarios delete`: Delete the scenario and its per-well assignments as the Delete
        Scenario window does; MAIN cannot be deleted. Rejected first as needs_acknowledge
        `delete_scenario`. When the ribbon is on the scenario, the ribbon moves to MAIN.

        Deletes from the database; only a snapshot brings it back.

        Arguments:
            name: The scenario.

        Returns:
            name: The scenario the call created, set or deleted.
            scenarios: {name, forecast_model, price_model} per scenario after the call, in the
                dropdown's order.

        Example:
            # Delete a scenario with the warning accepted.
            app.scenarios.delete(acknowledge=["delete_scenario"], name="STRIP HIGH")
        """
        result = self._app._invoke("scenarios", {"action": "delete", "name": name, **common}, action="delete")
        return result
