"""`wells`: Move the main window's well table (filter to a set or by a column, select, clear), list its
wells, read wells' interests and production by id, or delete wells.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import datetime
from collections.abc import Sequence
from typing import Literal, Unpack

from ..app import BaseApp, Dataclass
from ..tables import Table
from ..types import Common, WellIds, WellInterestsResult, WellListResult, WellPickIds, WellPickSet, WellProductionResult, WellsDeleteResult, WellsFilterResult, WellsResult

__all__ = ["Wells"]


class Wells:
    """`app.wells`: Move the main window's well table (filter to a set or by a column, select,
    clear), list its wells, read wells' interests and production by id, or delete wells."""

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def show_only(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        **common: Unpack[Common],
    ) -> WellsResult:
        """`wells show_only`: Filter the well table to the wells (a Show Only chip named after the
        caller) and select the ones it shows.

        Changes at most what the window shows; nothing in the open database.

        Arguments:
            wells: Which wells: {"set": "all" | "shown" | "selected"} (the well table's, read when
                the call runs), {"ids": [..]} or a bare list of PropID strings.

        Returns:
            shown_count: Wells of the set the table shows after the call.
            missing: Ids not in the open database.

        Example:
            # Filter the well table to two wells (a Show Only chip named review.py) and select them.
            app.wells.show_only(wells=["A1B2C3D4E5F6G7H8", "B2C3D4E5F6G7H8I9"])
        """
        result = self._app._invoke("wells", {"action": "show_only", "wells": wells, **common}, action="show_only")
        return result

    def select(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        **common: Unpack[Common],
    ) -> WellsResult:
        """`wells select`: Select the wells among the ones the table shows; the filters stay. An id
        named twice is one well. Wells the filters hide are left out and the reply warns
        `partly_hidden`; when every well named is hidden the call is bad_args (detail.hidden) and
        the selection is as it was.

        Changes at most what the window shows; nothing in the open database.

        Arguments:
            wells: Which wells: {"set": "all" | "shown" | "selected"} (the well table's, read when
                the call runs), {"ids": [..]} or a bare list of PropID strings.

        Returns:
            shown_count: Wells of the set the table shows after the call.
            missing: Ids not in the open database.

        Example:
            # Select a well among the shown ones; the filters stay.
            app.wells.select(wells=["A1B2C3D4E5F6G7H8"])
        """
        result = self._app._invoke("wells", {"action": "select", "wells": wells, **common}, action="select")
        return result

    def clear(
        self,
        **common: Unpack[Common],
    ) -> WellsResult:
        """`wells clear`: Take the Show Only chip off and clear the selection (the toolbar's X then
        Deselect); to keep the engineer's selection, read `selection` first and `select` it again
        after.

        Changes at most what the window shows; nothing in the open database.

        Returns:
            shown_count: Wells of the set the table shows after the call.

        Example:
            # Take the Show Only chip off and clear the selection.
            app.wells.clear()
        """
        result = self._app._invoke("wells", {"action": "clear", **common}, action="clear")
        return result

    def add_filter(
        self,
        *,
        column: str,
        op: Literal["equals", "does_not_equal", "contains", "is_one_of", "greater_than", "less_than"],
        value: str | float | Sequence[str],
        **common: Unpack[Common],
    ) -> WellsFilterResult:
        """`wells add_filter`: Add one column filter to the well table (a chip), as the filter
        popup's Add Filter does: the table then shows the wells that pass every chip. The other
        chips stay, so two calls narrow twice, and a column filter stays on when another database is
        opened (database open answers shown_count; wells clear_filters removes them). A selected
        well the filter hides is deselected, as in the window. Answers the new chip's id, every chip
        and how many wells show; wells list with set shown reads them, and an Economics call with
        wells {"set": "shown"} runs them. The engineer sees the chip and can edit or remove it.

        Changes at most what the window shows; nothing in the open database.

        Arguments:
            column: The column, by wells list's key. Text: lease, well_number, category, group,
                state, county, operator, field, reservoir, type_curve and a text attr:<name>.
                Numbers: lateral_length_ft, frac_proppant_lb_per_ft, frac_fluid_bbl_per_ft and a
                numeric attr:<name>. Dates: spud_date, completion_date, first_production_date and a
                date attr:<name>. Also api and rsv_cat. Any other column is bad_args with these keys
                in detail.choices: for a computed column (an EUR, npv10_usd, a spacing column,
                review_score) read it with wells list, pick the ids in the script and send them to
                show_only.
            op: The operator. Text: equals, does_not_equal (both without regard to case), contains,
                is_one_of. A number or a date: equals, does_not_equal, greater_than, less_than. api:
                equals, does_not_equal, is_one_of. rsv_cat: equals, does_not_equal, is_one_of. One
                the column does not take is bad_args with the column's operators in detail.choices.
            value: What the column is held against: a string for text ("MIDLAND"), a number or a
                string for a number (7500), a YYYY-MM-DD string for a date, a 10-digit API number as
                a string for api, a reserves category for rsv_cat (bad_args lists them in
                detail.choices); for is_one_of a list of them (["PDP", "PDNP"]). A value the column
                cannot hold is bad_args on value and no filter is added.

        Returns:
            id: the new chip's id, for remove_filter.
            filters: The well table's filter chips after the call, in their order: {id, column, op,
                label} each, as selection answers them.
            shown_count: How many wells the table shows under them.

        Example:
            # Show only the producing wells: a chip on the well table, beside any already there.
            app.wells.add_filter(column="rsv_cat", op="is_one_of", value=["PDP", "PDNP"])
            # Narrow the shown wells to laterals longer than 7,500 ft.
            app.wells.add_filter(column="lateral_length_ft", op="greater_than", value=7500)
        """
        result = self._app._invoke(
            "wells",
            {
                "action": "add_filter",
                "column": column,
                "op": op,
                "value": value,
                **common,
            },
            action="add_filter",
        )
        return result

    def remove_filter(
        self,
        *,
        id: int,
        **common: Unpack[Common],
    ) -> WellsFilterResult:
        """`wells remove_filter`: Take one filter chip off, as its X does (any chip: a column
        filter, the Show Only chip, a Well List). Answers the chips left and how many wells show.

        Changes at most what the window shows; nothing in the open database.

        Arguments:
            id: The chip's id, as add_filter and selection's filters answer it. An id no chip has is
                bad_args with the ids there are in detail.choices.

        Returns:
            filters: The well table's filter chips after the call, in their order: {id, column, op,
                label} each, as selection answers them.
            shown_count: How many wells the table shows under them.

        Example:
            # Take the chip with id 3 off; the others stay.
            app.wells.remove_filter(id=3)
        """
        result = self._app._invoke("wells", {"action": "remove_filter", "id": id, **common}, action="remove_filter")
        return result

    def clear_filters(
        self,
        **common: Unpack[Common],
    ) -> WellsFilterResult:
        """`wells clear_filters`: Take every filter chip off, the Show Only chip too, as the panel's
        Clear filters does, so the table shows every well. The selection is left as it is (clear is
        the action that takes the Show Only chip off and clears the selection). A Show Only chip can
        be put back afterwards from wells show_only with the ids shown (read selection first). A
        column filter cannot be rebuilt from its chip, which answers no value: a caller that will
        add it again keeps what it sent.

        Changes at most what the window shows; nothing in the open database.

        Returns:
            filters: The well table's filter chips after the call, in their order: {id, column, op,
                label} each, as selection answers them.
            shown_count: How many wells the table shows under them.

        Example:
            # Take every filter chip off, so the table shows every well; the selection stays.
            app.wells.clear_filters()
        """
        result = self._app._invoke("wells", {"action": "clear_filters", **common}, action="clear_filters")
        return result

    def list(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass | None = None,
        columns: Sequence[str] | None = None,
        path: str | None = None,
        overwrite: bool | None = None,
        **common: Unpack[Common],
    ) -> Table[WellListResult]:
        """`wells list`: The wells picked as rows aligned with fields (prop_id, name, api, then the
        columns asked), so a script can pick ids without opening the database file. Inline up to
        1,000,000 cells (rows times columns); path writes them to a CSV file at any size.

        Reads: changes nothing in the open database or on screen. In this client, a table past the
        inline cap (describe's inline_cells_max, rows times columns) with no path is not refused:
        the client has the app write it to a file in the temp folder, reads it back as rows and
        deletes the file. Name a path to keep the file.

        Arguments:
            wells (optional): Which wells, as every call takes them: {"set": "all" | "shown" |
                "selected"} (the well table's, read when the call runs), {"ids": [..]} or a bare
                list of PropID strings. Every well of the database when absent.
            columns (optional): The columns to answer after prop_id, name and api, by key, each
                named in the result's fields: prop_id, api, rsv_cat, lease, well_number, state,
                county, operator, field, category, group, reservoir, spud_date, completion_date,
                first_production_date (YYYY-MM-DD), lateral_length_ft, frac_proppant_lb_per_ft,
                frac_fluid_bbl_per_ft, bopd, mcfd, bwpd, boepd (gross rates in the ribbon's
                effective month), forecast_eur_oil_bbl, forecast_eur_gas_mcf,
                forecast_eur_water_bbl, forecast_eur_boe (gross, with no economic limit: the stored
                production before the split month plus the whole forecast from it, where the split
                is the later of the last stored month and the forecast's first month, so a forecast
                that began by the last stored month supplies that month. The well table's EUR
                columns, and the sum of wells production and forecast volumes split that way to
                within a few tenths of a percent; economics run's eur_* stop at the limit),
                type_curve, npv10_usd, irr (a fraction), forecast_oil_delta_bbl,
                forecast_oil_delta_pct, forecast_gas_delta_mcf, forecast_gas_delta_pct,
                forecast_water_delta_bbl, forecast_water_delta_pct (the forecast against the well's
                last 12 stored months of production: each month's miss taken without its sign and
                summed, so never negative, and that sum as a percent of the 12 months' production; a
                month before the forecast starts is compared with its first segment run backward),
                expense_model, capex_model, diff_model, shrink_yield_model, tax_model,
                spacing_nearest_offset_ft, spacing_bounding (bounded, half_bounded or unbounded),
                spacing_wells_per_section, spacing_parent_child (parent, co_developed, child or
                standalone), forecast_changed_at (RFC 3339), forecast_changed_by, review_score,
                spatial_match_error_pct (how far the Spatial Forecasting run is from the well's
                history, as a percent of its cumulative: lower is a closer match),
                spatial_eur_delta_pct, and attr:<name> for a WellAttributes column; and keys the
                table has no column for: surface_latitude, surface_longitude, bottom_hole_latitude,
                bottom_hole_longitude (decimal degrees), gross_cum_oil_bbl, gross_cum_gas_mcf,
                gross_cum_water_bbl (all stored production; economics run's gross_cum_at_effective_*
                stop at the effective date), last_production_date. npv10_usd and irr are the
                ribbon's scenario's economics, so on that scenario's forecast model; the EURs,
                type_curve and the forecast delta columns are on the forecast model the Forecast
                screen shows (selection's forecast_model, which forecast show changes), and the two
                models can differ. Values are in the unit the key names (dollars, bbl, Mcf, ft; a
                _pct is 0 to 100). A column the table computes in the background (rates, npv10_usd,
                irr, the EURs, the forecast diffs; the spacing columns) is never answered
                half-filled: the call is not_ready (detail.waiting_for names what it waits for)
                until every row asked has it, so send wait_ready. Where waiting would never fill it
                the answer says what to do: wrong_mode with switch_to for the spacing columns
                outside Reservoir mode (the sweep runs there) and for rates, npv10_usd and irr of
                wells still queued in a mode where economics do not recalculate; needs_step (first:
                window open) for review_score while the Forecast Insights window is closed and its
                review has not graded the ribbon's forecast model. A null is a genuine blank: no
                value, no grade (review_score), no offset well in reach (the spacing columns; a well
                without a survey is still classed, as unbounded and standalone), no live Spatial
                Forecasting run (spatial_match_error_pct, spatial_eur_delta_pct).
            path (optional): Write the rows to this CSV file instead of answering them: absolute,
                ending in .csv, outside the install folder, the open database's folder and the
                version folders; the same columns the inline rows carry, one header line. A path on
                another computer is taken as a mapped drive letter, or as \\\\server\\share on the
                server the open database is on; any other server is bad_args. Answered inline up to
                1,000,000 cells, the rows times the columns (describe's inline_cells_max); past that
                the call is bad_args on path until it names one. Never a cut list.
            overwrite (optional): Replace a file already at path; without it an existing file is
                bad_args.

        Returns a Table; its result holds:
            fields: The column names: prop_id, name, api, then the columns asked, in the order asked
                (one already among the first three is not repeated).
            field_types: What each column's cells hold, one per field in the fields' order: string,
                number, boolean, date (a string, YYYY-MM-DD), month (a string, YYYY-MM) or datetime
                (a string, RFC 3339). Any cell may be null. A CSV file written for a path (where the
                call takes one) carries no types: each cell there is the text of the inline cell (a
                number as JSON writes it, true or false, an empty field for null), so read the
                file's columns by these types, and keep a string column text (a prop_id or an api
                made of digits is not a number).
            rows: One row per well, each an array of cells aligned with fields, in the well table's
                order; name (lease and well number) and api are null when the well has none. Names
                are the database's text verbatim (spacing included): match on prop_id, use name as a
                label. Absent when the rows were written to path.
            count: How many wells the pick holds: the rows answered, or written to path.
            path: The CSV file written, when the call named one.
            missing: Ids asked for that are not in the open database; empty for a set.

        Example:
            # The shown wells, each with four of the well table's columns.
            app.wells.list(
                columns=["lease", "reservoir", "lateral_length_ft", "forecast_eur_oil_bbl"],
                wells={"set": "shown"},
            )
        """
        result = self._app._invoke(
            "wells",
            {
                "action": "list",
                "wells": wells,
                "columns": columns,
                "path": path,
                "overwrite": overwrite,
                **common,
            },
            action="list",
            spill=True,
        )
        return Table(result)

    def delete(
        self,
        *,
        wells: Sequence[str] | WellIds | Dataclass,
        **common: Unpack[Common],
    ) -> WellsDeleteResult:
        """`wells delete`: Delete the wells as the well table's Delete Well does: each well and
        every row that hangs off it (production, forecasts, its own econ models, interests, capex,
        surveys, attributes, its change history), then the well table and economics follow, and the
        wells still in the table stay selected. An id named twice is one well. Rejected first as
        needs_acknowledge `delete_wells` with well_count, and the ids that are no well of the
        database in missing; repeat with acknowledge: ["delete_wells"]. It cannot be undone: take a
        snapshot first, which Database mode lists as a version. While another program is writing the
        database the call is busy and deletes nothing; with wait_ready it waits for the write to
        end, then deletes.

        Deletes from the database; only a snapshot brings it back.

        Arguments:
            wells: The ids of the wells to delete, as a list or {"ids": [..]} (never a set: name
                each one).

        Returns:
            deleted: The wells deleted, in the order first named, each once.
            missing: Ids not in the open database (nothing to delete).

        Example:
            # Delete a well with the warning accepted; without acknowledge the reply is
            # needs_acknowledge naming delete_wells.
            app.wells.delete(acknowledge=["delete_wells"], wells=["A1B2C3D4E5F6G7H8"])
        """
        result = self._app._invoke("wells", {"action": "delete", "wells": wells, **common}, action="delete")
        return result

    def interests(
        self,
        *,
        wells: Sequence[str] | WellIds | Dataclass,
        scenario: str | None = None,
        **common: Unpack[Common],
    ) -> WellInterestsResult:
        """`wells interests`: Each well's working and net revenue interest as the economics read
        them: its interest model in the scenario, at the ribbon's effective month, and whether they
        change over the well's life. Answered in any mode.

        Reads: changes nothing in the open database or on screen.

        Arguments:
            wells: Well ids (PropID strings), 1 to 2,000, as a list or {"ids": [..]} (never a set);
                ids not in the database are answered in missing.
            scenario (optional): The scenario whose interest models are read; the ribbon's when
                absent.

        Returns:
            scenario: The scenario read.
            effective_date: The ribbon's effective date the values are read in, YYYY-MM (as
                economics names it).
            wells: {prop_id, interest_model, wi_pct, nri_pct, varies, segments?} per well found, in
                the order named: the well's interest model in the scenario at the effective date, in
                percent (75.0 is 75%); a well with no interest rows reads 0, as the economics do.
                varies is true when the schedule has more than one distinct WI / NRI pair; segments
                ([{start, wi_pct, nri_pct}], interest get's rows) lists every one then.
            missing: Ids not in the open database.
            unassigned: Wells with no models in the scenario.

        Example:
            # Two wells' WI and NRI in MAIN at the ribbon's effective month, and whether they change
            # over each well's life.
            app.wells.interests(scenario="MAIN", wells=["A1B2C3D4E5F6G7H8", "B2C3D4E5F6G7H8I9"])
        """
        result = self._app._invoke("wells", {"action": "interests", "wells": wells, "scenario": scenario, **common}, action="interests")
        return result

    def production(
        self,
        *,
        wells: Sequence[str] | WellIds | Dataclass,
        from_month: str | datetime.date,
        to_month: str | datetime.date,
        path: str | None = None,
        overwrite: bool | None = None,
        **common: Unpack[Common],
    ) -> Table[WellProductionResult]:
        """`wells production`: Each well's monthly production between two months as stored (gross
        oil bbl, gas Mcf, water bbl), as rows aligned with fields, one per well and month with a
        stored row. Inline up to 1,000,000 cells (rows times columns); path writes them to a CSV
        file at any size. Answered in any mode.

        Reads: changes nothing in the open database or on screen. In this client, a table past the
        inline cap (describe's inline_cells_max, rows times columns) with no path is not refused:
        the client has the app write it to a file in the temp folder, reads it back as rows and
        deletes the file. Name a path to keep the file.

        Arguments:
            wells: Well ids (PropID strings), 1 to 2,000, as a list or {"ids": [..]} (never a set);
                ids not in the database are answered in missing.
            from_month: The first month, YYYY-MM, inclusive. A `datetime.date` is sent as its month.
            to_month: The last month, YYYY-MM, inclusive; not before from_month. A `datetime.date`
                is sent as its month.
            path (optional): Write the rows to this CSV file instead of answering them: absolute,
                ending in .csv, outside the install folder, the open database's folder and the
                version folders; the same columns the inline rows carry, one header line. A path on
                another computer is taken as a mapped drive letter, or as \\\\server\\share on the
                server the open database is on; any other server is bad_args. Answered inline up to
                1,000,000 cells, the rows times the columns (describe's inline_cells_max); past that
                the call is bad_args on path until it names one. Never a cut list.
            overwrite (optional): Replace a file already at path; without it an existing file is
                bad_args.

        Returns a Table; its result holds:
            from_month: The first month, YYYY-MM.
            to_month: The last month, YYYY-MM.
            fields: The column names: prop_id, month (YYYY-MM), gross_oil_bbl, gross_gas_mcf,
                gross_water_bbl (forecast volumes' and economics run_cashflow's names for the same
                volumes).
            field_types: What each column's cells hold, one per field in the fields' order: string,
                number, boolean, date (a string, YYYY-MM-DD), month (a string, YYYY-MM) or datetime
                (a string, RFC 3339). Any cell may be null. A CSV file written for a path (where the
                call takes one) carries no types: each cell there is the text of the inline cell (a
                number as JSON writes it, true or false, an empty field for null), so read the
                file's columns by these types, and keep a string column text (a prop_id or an api
                made of digits is not a number).
            count: Rows answered, or written to path.
            rows: One row per well and month with a stored row, each an array of cells aligned with
                fields: wells in the order named and months ascending, gross volumes as stored (null
                where the row has none); a month without a row is absent, never zero. Absent when
                written to path.
            path: The CSV file written, when the call named one.
            missing: Ids not in the open database.

        Example:
            # A well's stored monthly oil, gas and water for 2024.
            app.wells.production(from_month="2024-01", to_month="2024-12", wells=["A1B2C3D4E5F6G7H8"])
        """
        result = self._app._invoke(
            "wells",
            {
                "action": "production",
                "wells": wells,
                "from_month": from_month,
                "to_month": to_month,
                "path": path,
                "overwrite": overwrite,
                **common,
            },
            action="production",
            spill=True,
        )
        return Table(result)
