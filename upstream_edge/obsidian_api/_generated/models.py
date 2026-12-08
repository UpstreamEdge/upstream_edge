"""`models`: The econ models (price, expense, tax, differential, shrink / yield; capex and interest by
name): list, get, set (the library's set_*_model shapes), delete, through the Econ Models editors'
own writers, so the change is in place and recalculated with no reload.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

from collections.abc import Sequence
from typing import Literal, Unpack, overload

from ..app import BaseApp, Dataclass
from ..types import Common, DiffModel, DiffModelSetResult, DiffSegment, DiffSegmentInput, ExpenseModel, ExpenseModelSetResult, ExpenseSegment, ExpenseSegmentInput, FieldRef, ModelsDeleteResult, ModelsListResult, PriceModel, PriceModelSetResult, PriceSegment, PriceSegmentInput, ShrinkYieldModel, ShrinkYieldModelSetResult, TaxModel, TaxModelSetResult, TaxSegment, TaxSegmentInput

__all__ = ["Models"]


class Models:
    """`app.models`: The econ models (price, expense, tax, differential, shrink / yield; capex and
    interest by name): list, get, set (the library's set_*_model shapes), delete, through the Econ
    Models editors' own writers, so the change is in place and recalculated with no reload."""

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def list(
        self,
        *,
        kind: Literal["price", "expense", "tax", "diff", "shrink_yield", "capex", "interest"] | None = None,
        **common: Unpack[Common],
    ) -> ModelsListResult:
        """`models list`: The econ models of the open database by kind: price, expense, tax, diff,
        shrink_yield, capex, interest.

        Reads: changes nothing in the open database or on screen.

        Arguments:
            kind (optional): One kind's names; every kind's when absent.

        Returns:
            models: {kind, names} per kind, MAIN first.

        Example:
            # The price model names, MAIN first.
            app.models.list(kind="price")
        """
        result = self._app._invoke("models", {"action": "list", "kind": kind, **common}, action="list")
        return result

    @overload
    def get(
        self,
        *,
        kind: Literal["price"],
        name: str,
        **common: Unpack[Common],
    ) -> PriceModel: ...

    @overload
    def get(
        self,
        *,
        kind: Literal["expense"],
        name: str,
        **common: Unpack[Common],
    ) -> ExpenseModel: ...

    @overload
    def get(
        self,
        *,
        kind: Literal["tax"],
        name: str,
        **common: Unpack[Common],
    ) -> TaxModel: ...

    @overload
    def get(
        self,
        *,
        kind: Literal["diff"],
        name: str,
        **common: Unpack[Common],
    ) -> DiffModel: ...

    @overload
    def get(
        self,
        *,
        kind: Literal["shrink_yield"],
        name: str,
        **common: Unpack[Common],
    ) -> ShrinkYieldModel: ...

    def get(
        self,
        *,
        kind: Literal["price", "expense", "tax", "diff", "shrink_yield"],
        name: str,
        **common: Unpack[Common],
    ) -> PriceModel | ExpenseModel | TaxModel | DiffModel | ShrinkYieldModel:
        """`models get`: One model as the database holds it, one shape per kind (kind says which):
        name with segments, or with a shrink_yield model's two numbers, each under the key its set_*
        takes it by, so the name, the values and field_refs go back through set_* as they are.
        field_refs names each field that is per-well (read from a well attribute column), whose
        number in the model is only the stored fallback.

        Reads: changes nothing in the open database or on screen.

        Arguments:
            kind: A shared model's kind (capex and interest are per well: capex get, interest get).
            name: The model's name (not blank, no `<>`, which Obsidian reserves for a well's own
                models). A new name is one line of at most 128 characters (no tab, line break or
                other control character). No new model is named `Individual`, the word a read
                answers for a well's own model.

        Returns:
            kind: The model's kind. In a result that carries a model it says which shape the result
                is: segments for price, expense, tax and diff, the two numbers for shrink_yield.
            name: The model's name.
            segments: price, expense, tax and diff: the model's segments as the database holds them,
                each shaped as the kind's set_* takes it. A shrink_yield model has none.
            gas_shrink_frac: shrink_yield: the fraction of gas sold after shrink, 0 to 1.
            ngl_yield_bbl_mmscf: shrink_yield: bbl of NGL per MMcf of wellhead gas (before shrink).
            field_refs: [{segment, field, column}] for each field of the model that is per-well:
                every well is charged its own value from that well attribute column (a shared "own
                values" model, as an ARIES import makes one), and the field's number in the model is
                only the stored fallback, no well's value. segment is the index in segments (0 for
                shrink_yield); condensate_diff and condensate_yield_bbl_mmscf, which the result does
                not carry, are named too; a tax rate's column holds percents (4.5 is 4.5%). Empty
                when every field is a literal.

        Example:
            # MAIN's price segments.
            app.models.get(kind="price", name="MAIN")
        """
        result = self._app._invoke("models", {"action": "get", "kind": kind, "name": name, **common}, action="get")
        return result

    def set_price(
        self,
        *,
        name: str,
        segments: Sequence[PriceSegmentInput | PriceSegment | Dataclass],
        **common: Unpack[Common],
    ) -> PriceModelSetResult:
        """`models set_price`: Replace the model with these segments (or create it), through the
        Econ Models editor's own save: the ChangeLog, the econ recalc of every well. done means
        written; the result is the model read back from the database, in the shape get answers for
        its kind. The ribbon and the screen stay where they are.

        Writes to the database.

        Arguments:
            name: The model's name (not blank, no `<>`, which Obsidian reserves for a well's own
                models). A new name is one line of at most 128 characters (no tab, line break or
                other control character). No new model is named `Individual`, the word a read
                answers for a well's own model.
            segments: {start_date (YYYY-MM-DD; one per month), oil ($/bbl, -500 to 500), gas ($/Mcf,
                -50 to 50), ngl ($/bbl, -500 to 500)} per segment, 1 to 1,200. A deck pays $0 before
                its first start_date (the other models hold their first segment back to the start; a
                price deck does not), so start the first segment at or before the effective date of
                the runs that use it; the reply warns `price_starts_late` when it starts after the
                ribbon's effective date.

        Returns:
            kind: The model's kind. In a result that carries a model it says which shape the result
                is: segments for price, expense, tax and diff, the two numbers for shrink_yield.
            name: The model's name.
            created: The call started the model; false when it replaced one.
            segments: price, expense, tax and diff: the model's segments as the database holds them,
                each shaped as the kind's set_* takes it. A shrink_yield model has none.
            field_refs: [{segment, field, column}] for each field of the model that is per-well:
                every well is charged its own value from that well attribute column (a shared "own
                values" model, as an ARIES import makes one), and the field's number in the model is
                only the stored fallback, no well's value. segment is the index in segments (0 for
                shrink_yield); condensate_diff and condensate_yield_bbl_mmscf, which the result does
                not carry, are named too; a tax rate's column holds percents (4.5 is 4.5%). Empty
                when every field is a literal.

        Example:
            # Write a flat deck: $90/bbl oil, $4/Mcf gas, $30/bbl NGL. It starts in 2000 because a
            # deck pays $0 before its first start_date.
            app.models.set_price(
                name="STRIP HIGH",
                segments=[{"gas": 4.0, "ngl": 30.0, "oil": 90.0, "start_date": "2000-01-01"}],
            )
        """
        result = self._app._invoke("models", {"action": "set_price", "name": name, "segments": segments, **common}, action="set_price")
        return result

    def set_expense(
        self,
        *,
        name: str,
        segments: Sequence[ExpenseSegmentInput | ExpenseSegment | Dataclass],
        field_refs: Sequence[FieldRef | Dataclass] | None = None,
        **common: Unpack[Common],
    ) -> ExpenseModelSetResult:
        """`models set_expense`: Replace the model with these segments (or create it), through the
        Econ Models editor's own save: the ChangeLog, the econ recalc of every well. field_refs
        makes fields per-well (each well's value from a well attribute column), so one shared model
        carries a value per well. done means written; the result is the model read back from the
        database, in the shape get answers for its kind. The ribbon and the screen stay where they
        are.

        Writes to the database.

        Arguments:
            name: The model's name (not blank, no `<>`, which Obsidian reserves for a well's own
                models). A new name is one line of at most 128 characters (no tab, line break or
                other control character). No new model is named `Individual`, the word a read
                answers for a well's own model.
            segments: {kind, fixed_monthly ($/well/month), variable_oil ($/bbl), variable_gas
                ($/Mcf), variable_water ($/bbl), age_months?, start_date?} per segment, 1 to 1,200.
                kind is SIMPLE (no age_months, no start_date), AGEBASED (age_months) or DATEBASED
                (start_date, YYYY-MM-DD), as the library's ExpenseModelKind. The amounts are gross
                (8/8ths): a run charges the fixed amount and the variable rates times the well's
                working interest, the variable rates on wellhead volumes (gas before shrink). A
                model of one segment is saved as SIMPLE whatever kind it was sent as, and holds for
                every month.
            field_refs (optional): Make fields of the model per-well: [{segment, field, column}],
                the shape get answers. Every well that runs the model is charged its own value from
                column, a numeric well attribute column (the Well Attributes section's Add Column
                makes one in the window; the upstream-edge library's add_well_attribute_column and
                set_well_attribute make and fill one in the file), and the field's number in
                segments is kept only as the fallback. segment is the index in this call's segments.
                The list is the model's whole set of references: [] makes every field a literal
                again; absent keeps the references the model has (refused when the call changes the
                number of segments). A column that is not a numeric attribute column of the open
                database is bad_args with the numeric columns in detail.choices. A change to a
                column's values recalculates the wells that run the model, as an edit in the window
                does. Fields: fixed_monthly, variable_oil, variable_gas, variable_water, each in its
                field's own unit ($/well/month, $/bbl, $/Mcf, $/bbl).

        Returns:
            kind: The model's kind. In a result that carries a model it says which shape the result
                is: segments for price, expense, tax and diff, the two numbers for shrink_yield.
            name: The model's name.
            created: The call started the model; false when it replaced one.
            segments: price, expense, tax and diff: the model's segments as the database holds them,
                each shaped as the kind's set_* takes it. A shrink_yield model has none.
            field_refs: [{segment, field, column}] for each field of the model that is per-well:
                every well is charged its own value from that well attribute column (a shared "own
                values" model, as an ARIES import makes one), and the field's number in the model is
                only the stored fallback, no well's value. segment is the index in segments (0 for
                shrink_yield); condensate_diff and condensate_yield_bbl_mmscf, which the result does
                not carry, are named too; a tax rate's column holds percents (4.5 is 4.5%). Empty
                when every field is a literal.

        Example:
            # An expense model: $8,000 per well-month, $2.50/bbl oil, $0.30/Mcf gas, $1.00/bbl
            # water.
            app.models.set_expense(
                name="PUD LOE",
                segments=[{"fixed_monthly": 8000, "kind": "SIMPLE", "variable_gas": 0.3, "variable_oil": 2.5, "variable_water": 1.0}],
            )
            # One shared expense model with each well's own fixed cost, read from the numeric well
            # attribute column LOE Fixed; assign it to every well with one well_models set.
            app.models.set_expense(
                field_refs=[{"column": "LOE Fixed", "field": "fixed_monthly", "segment": 0}],
                name="BUYER LOE",
                segments=[{"fixed_monthly": 0, "kind": "SIMPLE", "variable_gas": 0.3, "variable_oil": 2.5, "variable_water": 1.0}],
            )
        """
        result = self._app._invoke(
            "models",
            {
                "action": "set_expense",
                "name": name,
                "segments": segments,
                "field_refs": field_refs,
                **common,
            },
            action="set_expense",
        )
        return result

    def set_tax(
        self,
        *,
        name: str,
        segments: Sequence[TaxSegmentInput | TaxSegment | Dataclass],
        field_refs: Sequence[FieldRef | Dataclass] | None = None,
        **common: Unpack[Common],
    ) -> TaxModelSetResult:
        """`models set_tax`: Replace the model with these segments (or create it), through the Econ
        Models editor's own save: the ChangeLog, the econ recalc of every well. field_refs makes
        fields per-well (each well's value from a well attribute column), so one shared model
        carries a value per well. done means written; the result is the model read back from the
        database, in the shape get answers for its kind. The ribbon and the screen stay where they
        are.

        Writes to the database.

        Arguments:
            name: The model's name (not blank, no `<>`, which Obsidian reserves for a well's own
                models). A new name is one line of at most 128 characters (no tab, line break or
                other control character). No new model is named `Individual`, the word a read
                answers for a well's own model.
            segments: {kind, sev_tax_oil, sev_tax_gas, sev_tax_ngl, ad_valorem_tax (fractions, 0 to
                0.5: 0.046 is 4.6%), age_months?, start_date?} per segment, 1 to 1,200. kind is
                SIMPLE (no age_months, no start_date), AGEBASED (age_months) or DATEBASED
                (start_date, YYYY-MM-DD), each (kind, age or date) once. A severance rate is on its
                own phase's revenue; ad valorem is on all revenue, before severance is taken off. A
                model of one segment is saved as SIMPLE whatever kind it was sent as, and holds for
                every month.
            field_refs (optional): Make fields of the model per-well: [{segment, field, column}],
                the shape get answers. Every well that runs the model is charged its own value from
                column, a numeric well attribute column (the Well Attributes section's Add Column
                makes one in the window; the upstream-edge library's add_well_attribute_column and
                set_well_attribute make and fill one in the file), and the field's number in
                segments is kept only as the fallback. segment is the index in this call's segments.
                The list is the model's whole set of references: [] makes every field a literal
                again; absent keeps the references the model has (refused when the call changes the
                number of segments). A column that is not a numeric attribute column of the open
                database is bad_args with the numeric columns in detail.choices. A change to a
                column's values recalculates the wells that run the model, as an edit in the window
                does. Fields: sev_tax_oil, sev_tax_gas, sev_tax_ngl, ad_valorem_tax. The column
                holds PERCENTS (4.6 is 4.6%), where segments hold fractions.

        Returns:
            kind: The model's kind. In a result that carries a model it says which shape the result
                is: segments for price, expense, tax and diff, the two numbers for shrink_yield.
            name: The model's name.
            created: The call started the model; false when it replaced one.
            segments: price, expense, tax and diff: the model's segments as the database holds them,
                each shaped as the kind's set_* takes it. A shrink_yield model has none.
            field_refs: [{segment, field, column}] for each field of the model that is per-well:
                every well is charged its own value from that well attribute column (a shared "own
                values" model, as an ARIES import makes one), and the field's number in the model is
                only the stored fallback, no well's value. segment is the index in segments (0 for
                shrink_yield); condensate_diff and condensate_yield_bbl_mmscf, which the result does
                not carry, are named too; a tax rate's column holds percents (4.5 is 4.5%). Empty
                when every field is a literal.

        Example:
            # A tax model, rates as fractions: 4.6% oil and NGL severance, 7.5% gas, 2% ad valorem.
            app.models.set_tax(
                name="STATE",
                segments=[{"ad_valorem_tax": 0.02, "kind": "SIMPLE", "sev_tax_gas": 0.075, "sev_tax_ngl": 0.046, "sev_tax_oil": 0.046}],
            )
        """
        result = self._app._invoke(
            "models",
            {
                "action": "set_tax",
                "name": name,
                "segments": segments,
                "field_refs": field_refs,
                **common,
            },
            action="set_tax",
        )
        return result

    def set_diff(
        self,
        *,
        name: str,
        segments: Sequence[DiffSegmentInput | DiffSegment | Dataclass],
        field_refs: Sequence[FieldRef | Dataclass] | None = None,
        **common: Unpack[Common],
    ) -> DiffModelSetResult:
        """`models set_diff`: Replace the model with these segments (or create it), through the Econ
        Models editor's own save: the ChangeLog, the econ recalc of every well. field_refs makes
        fields per-well (each well's value from a well attribute column), so one shared model
        carries a value per well. done means written; the result is the model read back from the
        database, in the shape get answers for its kind. The ribbon and the screen stay where they
        are.

        Writes to the database.

        Arguments:
            name: The model's name (not blank, no `<>`, which Obsidian reserves for a well's own
                models). A new name is one line of at most 128 characters (no tab, line break or
                other control character). No new model is named `Individual`, the word a read
                answers for a well's own model.
            segments: {start_date (YYYY-MM-DD; one per month), oil_method, oil_diff, gas_method,
                gas_diff, ngl_method, ngl_diff} per segment, 1 to 1,200; a method is DOLLAR (added
                to the price, negative to deduct) or FRACTION (a multiplier on it, from 0: 0.9 is
                90% of the price, never 90; a deduction is a FRACTION below 1 or a negative DOLLAR,
                never a negative FRACTION). Warns `diff_percents` when a FRACTION is above 2: the
                model is saved as sent (90 is ninety times the price), and the warning says so in
                case a percent was meant. The condensate differential is kept per start date as
                Obsidian set it (a new date gets FRACTION 1.0, the editor's).
            field_refs (optional): Make fields of the model per-well: [{segment, field, column}],
                the shape get answers. Every well that runs the model is charged its own value from
                column, a numeric well attribute column (the Well Attributes section's Add Column
                makes one in the window; the upstream-edge library's add_well_attribute_column and
                set_well_attribute make and fill one in the file), and the field's number in
                segments is kept only as the fallback. segment is the index in this call's segments.
                The list is the model's whole set of references: [] makes every field a literal
                again; absent keeps the references the model has (refused when the call changes the
                number of segments). A column that is not a numeric attribute column of the open
                database is bad_args with the numeric columns in detail.choices. A change to a
                column's values recalculates the wells that run the model, as an edit in the window
                does. Fields: oil_diff, gas_diff, ngl_diff, condensate_diff, each in the segment's
                method (dollars for DOLLAR, a multiplier for FRACTION).

        Returns:
            kind: The model's kind. In a result that carries a model it says which shape the result
                is: segments for price, expense, tax and diff, the two numbers for shrink_yield.
            name: The model's name.
            created: The call started the model; false when it replaced one.
            segments: price, expense, tax and diff: the model's segments as the database holds them,
                each shaped as the kind's set_* takes it. A shrink_yield model has none.
            field_refs: [{segment, field, column}] for each field of the model that is per-well:
                every well is charged its own value from that well attribute column (a shared "own
                values" model, as an ARIES import makes one), and the field's number in the model is
                only the stored fallback, no well's value. segment is the index in segments (0 for
                shrink_yield); condensate_diff and condensate_yield_bbl_mmscf, which the result does
                not carry, are named too; a tax rate's column holds percents (4.5 is 4.5%). Empty
                when every field is a literal.

        Example:
            # Differentials: oil $3/bbl under the deck, gas at 90% and NGL at 30% of it.
            app.models.set_diff(
                name="BASIN",
                segments=[{"gas_diff": 0.9, "gas_method": "FRACTION", "ngl_diff": 0.3, "ngl_method": "FRACTION", "oil_diff": -3.0, "oil_method": "DOLLAR", "start_date": "2027-01-01"}],
            )
        """
        result = self._app._invoke(
            "models",
            {
                "action": "set_diff",
                "name": name,
                "segments": segments,
                "field_refs": field_refs,
                **common,
            },
            action="set_diff",
        )
        return result

    def set_shrink_yield(
        self,
        *,
        name: str,
        gas_shrink_frac: float,
        ngl_yield_bbl_mmscf: float,
        field_refs: Sequence[FieldRef | Dataclass] | None = None,
        **common: Unpack[Common],
    ) -> ShrinkYieldModelSetResult:
        """`models set_shrink_yield`: Replace the model's two numbers (or create it), through the
        Econ Models editor's own save: the ChangeLog, the econ recalc of every well. done means
        written; the result is the model read back from the database, in the shape get answers for
        its kind. The ribbon and the screen stay where they are.

        Writes to the database.

        Arguments:
            name: The model's name (not blank, no `<>`, which Obsidian reserves for a well's own
                models). A new name is one line of at most 128 characters (no tab, line break or
                other control character). No new model is named `Individual`, the word a read
                answers for a well's own model.
            gas_shrink_frac: The fraction of gas sold after shrink, 0 to 1.
            ngl_yield_bbl_mmscf: bbl of NGL per MMcf of wellhead gas (before shrink), from 0 to 500.
                The condensate yield is kept as Obsidian set it.
            field_refs (optional): Make fields of the model per-well: [{segment, field, column}],
                the shape get answers. Every well that runs the model is charged its own value from
                column, a numeric well attribute column (the Well Attributes section's Add Column
                makes one in the window; the upstream-edge library's add_well_attribute_column and
                set_well_attribute make and fill one in the file), and the field's number sent in
                this call is kept only as the fallback. segment is always 0. The list is the model's
                whole set of references: [] makes every field a literal again; absent keeps the
                references the model has. A column that is not a numeric attribute column of the
                open database is bad_args with the numeric columns in detail.choices. A change to a
                column's values recalculates the wells that run the model, as an edit in the window
                does. Fields: gas_shrink_frac (a fraction), ngl_yield_bbl_mmscf,
                condensate_yield_bbl_mmscf (bbl/MMcf).

        Returns:
            kind: The model's kind. In a result that carries a model it says which shape the result
                is: segments for price, expense, tax and diff, the two numbers for shrink_yield.
            name: The model's name.
            created: The call started the model; false when it replaced one.
            gas_shrink_frac: shrink_yield: the fraction of gas sold after shrink, 0 to 1.
            ngl_yield_bbl_mmscf: shrink_yield: bbl of NGL per MMcf of wellhead gas (before shrink).
            field_refs: [{segment, field, column}] for each field of the model that is per-well:
                every well is charged its own value from that well attribute column (a shared "own
                values" model, as an ARIES import makes one), and the field's number in the model is
                only the stored fallback, no well's value. segment is the index in segments (0 for
                shrink_yield); condensate_diff and condensate_yield_bbl_mmscf, which the result does
                not carry, are named too; a tax rate's column holds percents (4.5 is 4.5%). Empty
                when every field is a literal.

        Example:
            # 92% of the gas sold after shrink, 110 bbl of NGL per MMcf.
            app.models.set_shrink_yield(gas_shrink_frac=0.92, name="PLANT", ngl_yield_bbl_mmscf=110)
        """
        result = self._app._invoke(
            "models",
            {
                "action": "set_shrink_yield",
                "name": name,
                "gas_shrink_frac": gas_shrink_frac,
                "ngl_yield_bbl_mmscf": ngl_yield_bbl_mmscf,
                "field_refs": field_refs,
                **common,
            },
            action="set_shrink_yield",
        )
        return result

    def delete(
        self,
        *,
        kind: Literal["price", "expense", "tax", "diff", "shrink_yield", "capex", "interest"],
        name: str,
        **common: Unpack[Common],
    ) -> ModelsDeleteResult:
        """`models delete`: Delete the model as the Econ Models editor's Delete Model does (a capex
        or interest model from every well); MAIN cannot be deleted. Rejected first as
        needs_acknowledge `delete_model`, which says what the delete moves (detail.scenarios,
        detail.well_count): the scenarios that price with a price model move to the MAIN price
        model, and the wells assigned a model of another kind move to that kind's MAIN, in every
        scenario.

        Deletes from the database; only a snapshot brings it back.

        Arguments:
            kind: The model's kind.
            name: The model's name (not blank, no `<>`, which Obsidian reserves for a well's own
                models). A new name is one line of at most 128 characters (no tab, line break or
                other control character). No new model is named `Individual`, the word a read
                answers for a well's own model.

        Returns:
            kind: The model's kind. In a result that carries a model it says which shape the result
                is: segments for price, expense, tax and diff, the two numbers for shrink_yield.
            name: The model's name.
            deleted: The model is gone.

        Example:
            # Delete a price model with the warning accepted.
            app.models.delete(acknowledge=["delete_model"], kind="price", name="STRIP HIGH")
        """
        result = self._app._invoke("models", {"action": "delete", "kind": kind, "name": name, **common}, action="delete")
        return result
