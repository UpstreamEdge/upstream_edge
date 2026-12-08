"""`capex`: Each well's capex lines and abandonment on a capex model (the library's set_capex /
set_abandonment / delete_capex): get, set, delete.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

from collections.abc import Sequence
from typing import Unpack

from ..app import BaseApp, Dataclass
from ..types import CapexDeleteResult, CapexItem, CapexItemInput, CapexResult, CapexSetResult, Common, WellPickIds, WellPickSet

__all__ = ["Capex"]


class Capex:
    """`app.capex`: Each well's capex lines and abandonment on a capex model (the library's
    set_capex / set_abandonment / delete_capex): get, set, delete."""

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def get(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        model: str,
        **common: Unpack[Common],
    ) -> CapexResult:
        """`capex get`: The wells' capex lines and abandonment on the model.

        Reads: changes nothing in the open database or on screen.

        Arguments:
            wells: {"ids": [..]}, {"set": "all" | "shown" | "selected"} or a bare list of PropID
                strings.
            model: The model name (not blank, no `<>`). A new name is one line of at most 128
                characters (no tab, line break or other control character). No new model is named
                `Individual`, the word a read answers for a well's own model.

        Returns:
            model: The capex model.
            wells: {prop_id, items [{date, job_type, cost_gross, description?}], abandonment} per
                well after the call, in the order named.
            missing: Ids not in the open database.

        Example:
            # A well's capex lines and abandonment on MAIN.
            app.capex.get(model="MAIN", wells=["A1B2C3D4E5F6G7H8"])
        """
        result = self._app._invoke("capex", {"action": "get", "wells": wells, "model": model, **common}, action="get")
        return result

    def set(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        model: str,
        items: Sequence[CapexItemInput | CapexItem | Dataclass] | None = None,
        abandonment: float | None = None,
        **common: Unpack[Common],
    ) -> CapexSetResult:
        """`capex set`: Write the wells' capex on the model through the Capex editor's save: items
        replaces each well's lines, abandonment sets each well's abandonment cost, and the one not
        sent is kept as each well has it (at least one of the two is sent). Each well's econ recalc
        follows. The lines' dates move with the well's dates when schedule shift or schedule set
        moves the well (a Drilling line with the spud, a Completions line with completion, any other
        with first production); a date written to the file moves no line. items is never empty:
        delete removes a well's lines.

        Writes to the database.

        Arguments:
            wells: {"ids": [..]}, {"set": "all" | "shown" | "selected"} or a bare list of PropID
                strings.
            model: The model name (not blank, no `<>`). A new name is one line of at most 128
                characters (no tab, line break or other control character). No new model is named
                `Individual`, the word a read answers for a well's own model.
            items (optional): {date (YYYY-MM-DD), job_type (Drilling, Completions, Facilities,
                Surface Work, Pump Repair, Tubing Repair, Rod Repair, Casing Repair, Other),
                cost_gross (dollars, 8/8ths), description?} per line, 1 to 1,200; every well named
                gets these lines in place of its own. Each well's own lines are kept when absent. A
                run charges a line in the month of its date, from the run's effective date on: a
                line dated in a month before the effective date's is outside the run and is not
                charged.
            abandonment (optional): Gross dollars at abandonment for every well named; each well's
                own is kept when absent (0 for a well with none). 0 clears it.

        Returns:
            model: The capex model.
            created: The call started the model (no well had a line or an abandonment cost on it);
                false when it wrote to one that existed.
            wells: {prop_id, items [{date, job_type, cost_gross, description?}], abandonment} per
                well after the call, in the order named.
            missing: Ids not in the open database.

        Example:
            # Replace the selected wells' capex: $3.2 million drilling and $4.1 million completions,
            # gross, and $150,000 abandonment.
            app.capex.set(
                abandonment=150000,
                items=[{"cost_gross": 3200000, "date": "2027-01-01", "job_type": "Drilling"}, {"cost_gross": 4100000, "date": "2027-03-01", "job_type": "Completions"}],
                model="MAIN",
                wells={"set": "selected"},
            )
            # Set a well's abandonment cost on MAIN; its capex lines stay as they are.
            app.capex.set(abandonment=150000, model="MAIN", wells=["A1B2C3D4E5F6G7H8"])
        """
        result = self._app._invoke(
            "capex",
            {
                "action": "set",
                "wells": wells,
                "model": model,
                "items": items,
                "abandonment": abandonment,
                **common,
            },
            action="set",
        )
        return result

    def delete(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        model: str,
        **common: Unpack[Common],
    ) -> CapexDeleteResult:
        """`capex delete`: Delete the wells' capex lines on the model, as the Capex editor's save
        with every line removed (MAIN included); each well keeps its abandonment cost and its
        assignment, and its econ recalc follows. Rejected first as needs_acknowledge `delete_capex`,
        which says how many wells have lines on the model and how many lines go (detail.well_count,
        detail.line_count). A model no well has anything on is bad_args.

        Deletes from the database; only a snapshot brings it back.

        Arguments:
            wells: {"ids": [..]}, {"set": "all" | "shown" | "selected"} or a bare list of PropID
                strings.
            model: The model name (not blank, no `<>`). A new name is one line of at most 128
                characters (no tab, line break or other control character). No new model is named
                `Individual`, the word a read answers for a well's own model.

        Returns:
            model: The capex model.
            line_count: The capex lines deleted, over every well named.
            wells: {prop_id, items (empty), abandonment (kept)} per well after the delete, in the
                order named.
            missing: Ids not in the open database.

        Example:
            # Delete a well's capex lines on MAIN with the warning accepted; its abandonment cost
            # stays.
            app.capex.delete(acknowledge=["delete_capex"], model="MAIN", wells=["A1B2C3D4E5F6G7H8"])
        """
        result = self._app._invoke("capex", {"action": "delete", "wells": wells, "model": model, **common}, action="delete")
        return result
