"""`economics`: The Economics ribbon's scenario, run settings and effective date (get / set), the
Oneline as data for a set of wells (run), their cash flow by period as data (run_cashflow) and two
cases of their Oneline compared (run_compare), with the ribbon's picks or beside them. The econ
models themselves (prices, expenses, scenarios, the per-well assignments, capex, interests) are
written by the models, scenario, well_models, capex and interest verbs, or by the upstream-edge
library writing the file, which Obsidian takes in place (state.reloading) before it answers another
verb.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import datetime
from collections.abc import Sequence
from typing import Literal, Unpack

from ..app import BaseApp, Dataclass
from ..jobs import Job
from ..tables import Table, TotalsTable
from ..types import CasePicks, CashflowResult, Common, EconomicsCompareResult, EconomicsResult, EconomicsRunResult, EconomicsSetResult, PriceSegment, PriceSegmentInput, WellPickIds, WellPickSet

__all__ = ["Economics", "EconomicsRun", "EconomicsRunCashflow", "EconomicsRunCompare"]


class EconomicsRun:
    """`economics run`: The Oneline for the wells, as data: a job whose result holds the workbook's
    columns (fields), one row of cells per well and their totals. With none of scenario,
    forecast_model, price_model, prices, expense_model, tax_model, diff_model, shrink_yield_model,
    run_settings and effective_date it runs with the ribbon's picks, and a well whose economics are
    still recalculating is run from its inputs, so the rows never wait on the rest of the field.
    With any of them it runs beside the ribbon: every well from its inputs under those picks, the
    ribbon, the screen and the econ cache untouched, so cases compare without a scenario per case.
    An expense, tax, differential or shrink / yield model named is run by every well in place of the
    one the scenario assigns it, so a cost or a tax rate is tried without saving a model to the
    wells; the result names each one picked. prices is a price deck sent with the call: a price case
    is run without saving a price model at all. Always in the ribbon's NET / GROSS mode, which
    calc_mode names. The tabular rule, the same for every action that answers rows: up to 1,000,000
    cells, the rows times the columns, are answered inline (fields, rows, count); past that the call
    must name path, an absolute .csv file, and the rows are written there instead (the result then
    has fields, count and path, and no rows). Past the cap with no path the call is bad_args on path
    and nothing is cut short. describe answers the cap as inline_cells_max. export oneline writes
    the workbook (.xlsx) instead.

    Reads: changes nothing in the open database or on screen. In this client, a table past the
    inline cap (describe's inline_cells_max, rows times columns) with no path is not refused: the
    client has the app write it to a file in the temp folder, reads it back as rows and deletes the
    file. Name a path to keep the file. Runs as a job: this call waits for it (app.job_timeout,
    app.on_progress); `app.economics.run.start(..)` returns the `Job` instead.

    Arguments:
        wells: The wells, as export takes them: {"set": "all" | "shown" | "selected"}, {"ids": [..]}
            or a bare list of PropID strings. One row per well: inline up to 1,000,000 cells,
            counted as the wells times the columns (the same on every run); more need path.
        scenario (optional): Run beside the ribbon: the scenario whose per-well models (expense,
            capex, diff, tax, shrink-yield, interest) the wells run with. The ribbon's when absent.
        forecast_model (optional): Run beside the ribbon: this forecast model in place of the
            scenario's (a type curve case, a Spatial Forecasting save).
        price_model (optional): Run beside the ribbon: this price model in place of the scenario's.
        prices (optional): Run beside the ribbon: a price deck of the call's own in place of the
            scenario's price model, {start_date (YYYY-MM-DD; one per month), oil ($/bbl, -500 to
            500), gas ($/Mcf, -50 to 50), ngl ($/bbl, -500 to 500)} per segment, as models set_price
            takes them, 1 to 1,200. It prices this call only: no price model is saved and nothing in
            the database changes, so any number of price cases leave no model behind. A deck pays $0
            before its first start_date, so start the first segment at or before the effective date.
            Not with price_model (bad_args).
        expense_model (optional): Run beside the ribbon: this expense model for every well of the
            run, in place of the one the scenario assigns each well (a well's own model too).
            Nothing is saved and no well is reassigned. A name that is no expense model is bad_args
            with the models in detail.choices.
        tax_model (optional): Run beside the ribbon: this tax model for every well of the run, as
            expense_model.
        diff_model (optional): Run beside the ribbon: this differential model for every well of the
            run, as expense_model.
        shrink_yield_model (optional): Run beside the ribbon: this shrink / yield model for every
            well of the run, as expense_model.
        run_settings (optional): Run beside the ribbon: these run settings (discount rates, timing);
            the ribbon's when absent.
        effective_date (optional): Run beside the ribbon: this effective date, YYYY-MM; the ribbon's
            when absent. A month from 2000-01 to 2040-12, the years the Economics ribbon offers; one
            outside them is refused bad_args. A `datetime.date` is sent as its month.
        path (optional): Write the rows to this CSV file instead of answering them: absolute, ending
            in .csv, outside the database's folder. A path on another computer is taken as a mapped
            drive letter, or as \\\\server\\share on the server the open database is on; any other
            server is bad_args. Required past 1,000,000 cells, the wells times the Oneline's widest
            column count (bad_args on path without it, before anything runs); allowed for any
            number. The file has the result's fields as its header and one line per well, each cell
            as the inline row would hold it.
        overwrite (optional): Replace a file already at path; without it an existing file is
            bad_args.

    Returns a Table; its result holds:
        scenario: The scenario the rows were run with: the call's, else the ribbon's when the job
            started.
        run_settings: The run settings the rows were run with.
        effective_date: The effective date the rows were run with, YYYY-MM.
        forecast_model: The forecast model the rows were run with: the call's, else the scenario's.
        price_model: The price model the rows were run with: the call's, else the scenario's. Null
            when the call sent prices.
        prices: The call's own price deck as the run read it (by start, each start_date the first of
            its month): only when it sent one.
        expense_model: The expense model every well was run with, when the call named one; absent
            otherwise (each well ran with the one the scenario assigns it).
        tax_model: The tax model every well was run with, when the call named one; absent otherwise.
        diff_model: The differential model every well was run with, when the call named one; absent
            otherwise.
        shrink_yield_model: The shrink / yield model every well was run with, when the call named
            one; absent otherwise.
        beside_ribbon: Whether the call ran beside the ribbon (any pick of its own).
        calc_mode: The calculation mode the rows were computed in, net or gross: always the ribbon's
            NET / GROSS switch when the job started, beside the ribbon too (the call has no pick of
            its own for it). In gross the net volumes and money are grossed up (WI 100%, NRI the
            well's NRI/WI capped at 100%; a zero-WI interest left as it is).
        fields: The column names, stable keys with the unit as a suffix (dollars, bbl, Mcf; never
            thousands): scenario, prop_id, api, rsv_cat, lease, well_number, wi_pct, nri_pct (0 to
            100, in the effective month), life_years, irr (a fraction), roi, discounted_roi (at
            10%), payout_months, discounted_payout_months (at 10%), npv10_usd, npv15_usd, npv20_usd,
            npv30_usd, npv40_usd, pvi0, pvi10, pvi15, pvi20, pvi30, pvi40,
            gross_cum_at_effective_oil_bbl, gross_cum_at_effective_gas_mcf,
            gross_cum_at_effective_water_bbl (stored production before the effective date; wells
            list's gross_cum_* are all stored production, so the two differ when the effective date
            is before the last stored month), gross_oil_bbl, gross_gas_mcf, gross_water_bbl (what
            the run books from the effective date to the end of life: stored production for the
            months that have it, the forecast after them), eur_oil_bbl, eur_gas_mcf, eur_water_bbl
            (the cumulative at the effective date plus what is booked to the economic limit; an
            effective date after the last stored month leaves the months between in neither, with no
            warning; wells list's forecast_eur_* run the whole forecast), net_oil_bbl, net_gas_mcf
            (sales), net_ngl_bbl, net_condensate_bbl (0 for a well with none), net_water_bbl,
            revenue_usd, severance_tax_usd, ad_valorem_tax_usd, expenses_usd, capital_usd,
            abandonment_usd, bfit_cash_flow_usd (the cash flow before federal income tax),
            federal_tax_usd (0 in a before-tax run), net_cash_flow_usd (undiscounted;
            bfit_cash_flow_usd less federal_tax_usd, so the same number as bfit_cash_flow_usd in a
            before-tax run). The columns are the same on every run, whatever the wells hold and
            whatever the run settings. A money or volume field is the sum of run_cashflow's column
            of the same name over the well's life. A metric with no value is null, never a
            placeholder number: roi, discounted_roi and the pvi columns for a well with no capital;
            payout_months and discounted_payout_months for a well with no capital or one that never
            pays out (a well that earns before its capital is spent answers 0, also when the capital
            is never paid back); irr for a well with no capital or one whose undiscounted cash flow
            never returns it. An irr of 1.0 is 100% or more.
        field_types: What each column's cells hold, one per field in the fields' order: string,
            number, boolean, date (a string, YYYY-MM-DD), month (a string, YYYY-MM) or datetime (a
            string, RFC 3339). Any cell may be null. A CSV file written for a path (where the call
            takes one) carries no types: each cell there is the text of the inline cell (a number as
            JSON writes it, true or false, an empty field for null), so read the file's columns by
            these types, and keep a string column text (a prop_id or an api made of digits is not a
            number).
        labels: The Oneline workbook's header for each field, index for index (NPV-10% ($M), EUR_OIL
            (MBBL)): a label to show beside a value, never a key to read by. A column the run's own
            workbook leaves out (condensate when no well has any, the two tax columns before tax)
            carries the header it has when the workbook shows it. The workbook shows thousands; the
            fields here are dollars, bbl and Mcf.
        rows: One row per well, each an array of cells aligned with fields (a number, a string, or
            null where the metric has no value), in the workbook's order: reserve category, lease,
            well number. Absent when the rows were written to path.
        totals: The totals over the rows, an array aligned with fields: a money or volume field (a
            name ending in _usd, _bbl or _mcf) summed, life_years the longest, and null for every
            other field: the identifying columns, wi_pct and nri_pct, and the ratios irr, roi,
            discounted_roi, the pvi columns and the payouts, which are not the sum of their wells'.
            Answered when the rows were written to path too. run_compare's total for a case is this
            row for the same picks.
        count: How many rows (wells): answered in rows, or written to path.
        path: The CSV file the rows were written to, when the call named one; absent otherwise.
        skipped: [{prop_id, reason, message}] for wells asked for and left out, in the order asked:
            reason is a code (not_in_database, economics_failed, expired_build), message the
            sentence.

    Example:
        # The selected wells' Oneline as rows under another price model, beside the ribbon,
        # calc_mode naming the ribbon's NET / GROSS switch it ran in; held up to 120 s while the app
        # is busy. A job.
        app.economics.run(price_model="STRIP HIGH", wait_ready=120, wells={"set": "selected"})
        # The shown wells' Oneline with every well on one expense model and one tax model for this
        # run, in place of the ones the scenario assigns each well; nothing is saved or reassigned.
        # A job.
        app.economics.run(expense_model="LOW LOE", tax_model="TX", wells={"set": "shown"})
    """

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def __call__(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        scenario: str | None = None,
        forecast_model: str | None = None,
        price_model: str | None = None,
        prices: Sequence[PriceSegmentInput | PriceSegment | Dataclass] | None = None,
        expense_model: str | None = None,
        tax_model: str | None = None,
        diff_model: str | None = None,
        shrink_yield_model: str | None = None,
        run_settings: str | None = None,
        effective_date: str | datetime.date | None = None,
        path: str | None = None,
        overwrite: bool | None = None,
        **common: Unpack[Common],
    ) -> TotalsTable[EconomicsRunResult]:
        """`economics run`: The Oneline for the wells, as data: a job whose result holds the
        workbook's columns (fields), one row of cells per well and their totals. With none of
        scenario, forecast_model, price_model, prices, expense_model, tax_model, diff_model,
        shrink_yield_model, run_settings and effective_date it runs with the ribbon's picks, and a
        well whose economics are still recalculating is run from its inputs, so the rows never wait
        on the rest of the field. With any of them it runs beside the ribbon: every well from its
        inputs under those picks, the ribbon, the screen and the econ cache untouched, so cases
        compare without a scenario per case. An expense, tax, differential or shrink / yield model
        named is run by every well in place of the one the scenario assigns it, so a cost or a tax
        rate is tried without saving a model to the wells; the result names each one picked. prices
        is a price deck sent with the call: a price case is run without saving a price model at all.
        Always in the ribbon's NET / GROSS mode, which calc_mode names. The tabular rule, the same
        for every action that answers rows: up to 1,000,000 cells, the rows times the columns, are
        answered inline (fields, rows, count); past that the call must name path, an absolute .csv
        file, and the rows are written there instead (the result then has fields, count and path,
        and no rows). Past the cap with no path the call is bad_args on path and nothing is cut
        short. describe answers the cap as inline_cells_max. export oneline writes the workbook
        (.xlsx) instead.

        Reads: changes nothing in the open database or on screen. In this client, a table past the
        inline cap (describe's inline_cells_max, rows times columns) with no path is not refused:
        the client has the app write it to a file in the temp folder, reads it back as rows and
        deletes the file. Name a path to keep the file. Runs as a job: this call waits for it
        (app.job_timeout, app.on_progress); `app.economics.run.start(..)` returns the `Job` instead.

        Arguments:
            wells: The wells, as export takes them: {"set": "all" | "shown" | "selected"}, {"ids":
                [..]} or a bare list of PropID strings. One row per well: inline up to 1,000,000
                cells, counted as the wells times the columns (the same on every run); more need
                path.
            scenario (optional): Run beside the ribbon: the scenario whose per-well models (expense,
                capex, diff, tax, shrink-yield, interest) the wells run with. The ribbon's when
                absent.
            forecast_model (optional): Run beside the ribbon: this forecast model in place of the
                scenario's (a type curve case, a Spatial Forecasting save).
            price_model (optional): Run beside the ribbon: this price model in place of the
                scenario's.
            prices (optional): Run beside the ribbon: a price deck of the call's own in place of the
                scenario's price model, {start_date (YYYY-MM-DD; one per month), oil ($/bbl, -500 to
                500), gas ($/Mcf, -50 to 50), ngl ($/bbl, -500 to 500)} per segment, as models
                set_price takes them, 1 to 1,200. It prices this call only: no price model is saved
                and nothing in the database changes, so any number of price cases leave no model
                behind. A deck pays $0 before its first start_date, so start the first segment at or
                before the effective date. Not with price_model (bad_args).
            expense_model (optional): Run beside the ribbon: this expense model for every well of
                the run, in place of the one the scenario assigns each well (a well's own model
                too). Nothing is saved and no well is reassigned. A name that is no expense model is
                bad_args with the models in detail.choices.
            tax_model (optional): Run beside the ribbon: this tax model for every well of the run,
                as expense_model.
            diff_model (optional): Run beside the ribbon: this differential model for every well of
                the run, as expense_model.
            shrink_yield_model (optional): Run beside the ribbon: this shrink / yield model for
                every well of the run, as expense_model.
            run_settings (optional): Run beside the ribbon: these run settings (discount rates,
                timing); the ribbon's when absent.
            effective_date (optional): Run beside the ribbon: this effective date, YYYY-MM; the
                ribbon's when absent. A month from 2000-01 to 2040-12, the years the Economics
                ribbon offers; one outside them is refused bad_args. A `datetime.date` is sent as
                its month.
            path (optional): Write the rows to this CSV file instead of answering them: absolute,
                ending in .csv, outside the database's folder. A path on another computer is taken
                as a mapped drive letter, or as \\\\server\\share on the server the open database is
                on; any other server is bad_args. Required past 1,000,000 cells, the wells times the
                Oneline's widest column count (bad_args on path without it, before anything runs);
                allowed for any number. The file has the result's fields as its header and one line
                per well, each cell as the inline row would hold it.
            overwrite (optional): Replace a file already at path; without it an existing file is
                bad_args.

        Returns a Table; its result holds:
            scenario: The scenario the rows were run with: the call's, else the ribbon's when the
                job started.
            run_settings: The run settings the rows were run with.
            effective_date: The effective date the rows were run with, YYYY-MM.
            forecast_model: The forecast model the rows were run with: the call's, else the
                scenario's.
            price_model: The price model the rows were run with: the call's, else the scenario's.
                Null when the call sent prices.
            prices: The call's own price deck as the run read it (by start, each start_date the
                first of its month): only when it sent one.
            expense_model: The expense model every well was run with, when the call named one;
                absent otherwise (each well ran with the one the scenario assigns it).
            tax_model: The tax model every well was run with, when the call named one; absent
                otherwise.
            diff_model: The differential model every well was run with, when the call named one;
                absent otherwise.
            shrink_yield_model: The shrink / yield model every well was run with, when the call
                named one; absent otherwise.
            beside_ribbon: Whether the call ran beside the ribbon (any pick of its own).
            calc_mode: The calculation mode the rows were computed in, net or gross: always the
                ribbon's NET / GROSS switch when the job started, beside the ribbon too (the call
                has no pick of its own for it). In gross the net volumes and money are grossed up
                (WI 100%, NRI the well's NRI/WI capped at 100%; a zero-WI interest left as it is).
            fields: The column names, stable keys with the unit as a suffix (dollars, bbl, Mcf;
                never thousands): scenario, prop_id, api, rsv_cat, lease, well_number, wi_pct,
                nri_pct (0 to 100, in the effective month), life_years, irr (a fraction), roi,
                discounted_roi (at 10%), payout_months, discounted_payout_months (at 10%),
                npv10_usd, npv15_usd, npv20_usd, npv30_usd, npv40_usd, pvi0, pvi10, pvi15, pvi20,
                pvi30, pvi40, gross_cum_at_effective_oil_bbl, gross_cum_at_effective_gas_mcf,
                gross_cum_at_effective_water_bbl (stored production before the effective date; wells
                list's gross_cum_* are all stored production, so the two differ when the effective
                date is before the last stored month), gross_oil_bbl, gross_gas_mcf, gross_water_bbl
                (what the run books from the effective date to the end of life: stored production
                for the months that have it, the forecast after them), eur_oil_bbl, eur_gas_mcf,
                eur_water_bbl (the cumulative at the effective date plus what is booked to the
                economic limit; an effective date after the last stored month leaves the months
                between in neither, with no warning; wells list's forecast_eur_* run the whole
                forecast), net_oil_bbl, net_gas_mcf (sales), net_ngl_bbl, net_condensate_bbl (0 for
                a well with none), net_water_bbl, revenue_usd, severance_tax_usd,
                ad_valorem_tax_usd, expenses_usd, capital_usd, abandonment_usd, bfit_cash_flow_usd
                (the cash flow before federal income tax), federal_tax_usd (0 in a before-tax run),
                net_cash_flow_usd (undiscounted; bfit_cash_flow_usd less federal_tax_usd, so the
                same number as bfit_cash_flow_usd in a before-tax run). The columns are the same on
                every run, whatever the wells hold and whatever the run settings. A money or volume
                field is the sum of run_cashflow's column of the same name over the well's life. A
                metric with no value is null, never a placeholder number: roi, discounted_roi and
                the pvi columns for a well with no capital; payout_months and
                discounted_payout_months for a well with no capital or one that never pays out (a
                well that earns before its capital is spent answers 0, also when the capital is
                never paid back); irr for a well with no capital or one whose undiscounted cash flow
                never returns it. An irr of 1.0 is 100% or more.
            field_types: What each column's cells hold, one per field in the fields' order: string,
                number, boolean, date (a string, YYYY-MM-DD), month (a string, YYYY-MM) or datetime
                (a string, RFC 3339). Any cell may be null. A CSV file written for a path (where the
                call takes one) carries no types: each cell there is the text of the inline cell (a
                number as JSON writes it, true or false, an empty field for null), so read the
                file's columns by these types, and keep a string column text (a prop_id or an api
                made of digits is not a number).
            labels: The Oneline workbook's header for each field, index for index (NPV-10% ($M),
                EUR_OIL (MBBL)): a label to show beside a value, never a key to read by. A column
                the run's own workbook leaves out (condensate when no well has any, the two tax
                columns before tax) carries the header it has when the workbook shows it. The
                workbook shows thousands; the fields here are dollars, bbl and Mcf.
            rows: One row per well, each an array of cells aligned with fields (a number, a string,
                or null where the metric has no value), in the workbook's order: reserve category,
                lease, well number. Absent when the rows were written to path.
            totals: The totals over the rows, an array aligned with fields: a money or volume field
                (a name ending in _usd, _bbl or _mcf) summed, life_years the longest, and null for
                every other field: the identifying columns, wi_pct and nri_pct, and the ratios irr,
                roi, discounted_roi, the pvi columns and the payouts, which are not the sum of their
                wells'. Answered when the rows were written to path too. run_compare's total for a
                case is this row for the same picks.
            count: How many rows (wells): answered in rows, or written to path.
            path: The CSV file the rows were written to, when the call named one; absent otherwise.
            skipped: [{prop_id, reason, message}] for wells asked for and left out, in the order
                asked: reason is a code (not_in_database, economics_failed, expired_build), message
                the sentence.

        Example:
            # The selected wells' Oneline as rows under another price model, beside the ribbon,
            # calc_mode naming the ribbon's NET / GROSS switch it ran in; held up to 120 s while the
            # app is busy. A job.
            app.economics.run(price_model="STRIP HIGH", wait_ready=120, wells={"set": "selected"})
            # The shown wells' Oneline with every well on one expense model and one tax model for
            # this run, in place of the ones the scenario assigns each well; nothing is saved or
            # reassigned. A job.
            app.economics.run(expense_model="LOW LOE", tax_model="TX", wells={"set": "shown"})
        """
        return self.start(
            wells=wells,
            scenario=scenario,
            forecast_model=forecast_model,
            price_model=price_model,
            prices=prices,
            expense_model=expense_model,
            tax_model=tax_model,
            diff_model=diff_model,
            shrink_yield_model=shrink_yield_model,
            run_settings=run_settings,
            effective_date=effective_date,
            path=path,
            overwrite=overwrite,
            **common,
        ).wait(self._app.job_timeout, self._app.on_progress)

    def start(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        scenario: str | None = None,
        forecast_model: str | None = None,
        price_model: str | None = None,
        prices: Sequence[PriceSegmentInput | PriceSegment | Dataclass] | None = None,
        expense_model: str | None = None,
        tax_model: str | None = None,
        diff_model: str | None = None,
        shrink_yield_model: str | None = None,
        run_settings: str | None = None,
        effective_date: str | datetime.date | None = None,
        path: str | None = None,
        overwrite: bool | None = None,
        **common: Unpack[Common],
    ) -> Job[TotalsTable[EconomicsRunResult]]:
        """`economics run`, started and not waited for: the same call as `app.economics.run(..)`,
        returned as a `Job` at once. `job.wait()` returns what that call returns; `job.status()` and
        `job.cancel()` ask about it and stop it.

        Arguments:
            wells: The wells, as export takes them: {"set": "all" | "shown" | "selected"}, {"ids":
                [..]} or a bare list of PropID strings. One row per well: inline up to 1,000,000
                cells, counted as the wells times the columns (the same on every run); more need
                path.
            scenario (optional): Run beside the ribbon: the scenario whose per-well models (expense,
                capex, diff, tax, shrink-yield, interest) the wells run with. The ribbon's when
                absent.
            forecast_model (optional): Run beside the ribbon: this forecast model in place of the
                scenario's (a type curve case, a Spatial Forecasting save).
            price_model (optional): Run beside the ribbon: this price model in place of the
                scenario's.
            prices (optional): Run beside the ribbon: a price deck of the call's own in place of the
                scenario's price model, {start_date (YYYY-MM-DD; one per month), oil ($/bbl, -500 to
                500), gas ($/Mcf, -50 to 50), ngl ($/bbl, -500 to 500)} per segment, as models
                set_price takes them, 1 to 1,200. It prices this call only: no price model is saved
                and nothing in the database changes, so any number of price cases leave no model
                behind. A deck pays $0 before its first start_date, so start the first segment at or
                before the effective date. Not with price_model (bad_args).
            expense_model (optional): Run beside the ribbon: this expense model for every well of
                the run, in place of the one the scenario assigns each well (a well's own model
                too). Nothing is saved and no well is reassigned. A name that is no expense model is
                bad_args with the models in detail.choices.
            tax_model (optional): Run beside the ribbon: this tax model for every well of the run,
                as expense_model.
            diff_model (optional): Run beside the ribbon: this differential model for every well of
                the run, as expense_model.
            shrink_yield_model (optional): Run beside the ribbon: this shrink / yield model for
                every well of the run, as expense_model.
            run_settings (optional): Run beside the ribbon: these run settings (discount rates,
                timing); the ribbon's when absent.
            effective_date (optional): Run beside the ribbon: this effective date, YYYY-MM; the
                ribbon's when absent. A month from 2000-01 to 2040-12, the years the Economics
                ribbon offers; one outside them is refused bad_args. A `datetime.date` is sent as
                its month.
            path (optional): Write the rows to this CSV file instead of answering them: absolute,
                ending in .csv, outside the database's folder. A path on another computer is taken
                as a mapped drive letter, or as \\\\server\\share on the server the open database is
                on; any other server is bad_args. Required past 1,000,000 cells, the wells times the
                Oneline's widest column count (bad_args on path without it, before anything runs);
                allowed for any number. The file has the result's fields as its header and one line
                per well, each cell as the inline row would hold it.
            overwrite (optional): Replace a file already at path; without it an existing file is
                bad_args.
        """
        return self._app._start(
            "economics",
            {
                "action": "run",
                "wells": wells,
                "scenario": scenario,
                "forecast_model": forecast_model,
                "price_model": price_model,
                "prices": prices,
                "expense_model": expense_model,
                "tax_model": tax_model,
                "diff_model": diff_model,
                "shrink_yield_model": shrink_yield_model,
                "run_settings": run_settings,
                "effective_date": effective_date,
                "path": path,
                "overwrite": overwrite,
                **common,
            },
            TotalsTable,
            action="run",
            spill=True,
        )


class EconomicsRunCashflow:
    """`economics run_cashflow`: The cash flow for the wells, as data by period (monthly or yearly):
    a job whose result holds one row per well and period, every period to the end of each well's
    life with no lumped remainder, each row carrying the well's reserve category so a client
    subtotals by it. The columns are the Cashflow Report's: gross and net volumes per product,
    revenue per product, severance, ad valorem, expenses, capital, P&A, the run's net cash flow
    (after federal income tax in an after-tax run, which adds the before-tax cash flow and the tax)
    and its discounted cash flow, summed by the body the Report uses; then the expense by part
    (fixed, oil, gas, water), net and gross, and on monthly rows the deck's prices, WI, NRI and
    whether the month is projected. to_month cuts each well's rows at a month; database_id refuses
    the call wrong_database when another database is open. Picks beside the ribbon as run takes them
    (the four models every well runs with among them); the same numbers as run's Oneline for the
    same picks: a well's rows add up to its Oneline value to within a dollar or two in several
    million. The tabular rule, the same for every action that answers rows: up to 1,000,000 cells,
    the rows times the columns, are answered inline (fields, rows, count); past that the call must
    name path, an absolute .csv file, and the rows are written there instead (the result then has
    fields, count and path, and no rows). Past the cap with no path the call is bad_args on path and
    nothing is cut short. describe answers the cap as inline_cells_max.

    Reads: changes nothing in the open database or on screen. In this client, a table past the
    inline cap (describe's inline_cells_max, rows times columns) with no path is not refused: the
    client has the app write it to a file in the temp folder, reads it back as rows and deletes the
    file. Name a path to keep the file. Runs as a job: this call waits for it (app.job_timeout,
    app.on_progress); `app.economics.run_cashflow.start(..)` returns the `Job` instead.

    Arguments:
        wells: The wells, as export takes them: {"set": "all" | "shown" | "selected"}, {"ids": [..]}
            or a bare list of PropID strings; any number with path, and inline as many as give at
            most 1,000,000 cells (rows times columns).
        period: One row per well per month, per calendar year (yearly_calendar; the first from the
            effective date to December), or per twelve months from the effective date
            (yearly_12_month): the Cashflow Report's Monthly, Yearly (Calendar) and Yearly
            (12-Month).
        discount_rate (optional): The discounted column's annual rate as a fraction, 0 to 1 (0.1 is
            10%), discounted as the engine's NPV is (monthly at rate/12, the first month
            undiscounted); 0.1 when absent.
        scenario (optional): Run beside the ribbon: the scenario whose per-well models (expense,
            capex, diff, tax, shrink-yield, interest) the wells run with. The ribbon's when absent.
        forecast_model (optional): Run beside the ribbon: this forecast model in place of the
            scenario's.
        price_model (optional): Run beside the ribbon: this price model in place of the scenario's.
        prices (optional): Run beside the ribbon: a price deck of the call's own in place of the
            scenario's price model, {start_date (YYYY-MM-DD; one per month), oil ($/bbl, -500 to
            500), gas ($/Mcf, -50 to 50), ngl ($/bbl, -500 to 500)} per segment, as models set_price
            takes them, 1 to 1,200. It prices this call only: no price model is saved and nothing in
            the database changes, so any number of price cases leave no model behind. A deck pays $0
            before its first start_date, so start the first segment at or before the effective date.
            Not with price_model (bad_args).
        expense_model (optional): Run beside the ribbon: this expense model for every well of the
            run, in place of the one the scenario assigns each well (a well's own model too).
            Nothing is saved and no well is reassigned. A name that is no expense model is bad_args
            with the models in detail.choices.
        tax_model (optional): Run beside the ribbon: this tax model for every well of the run, as
            expense_model.
        diff_model (optional): Run beside the ribbon: this differential model for every well of the
            run, as expense_model.
        shrink_yield_model (optional): Run beside the ribbon: this shrink / yield model for every
            well of the run, as expense_model.
        run_settings (optional): Run beside the ribbon: these run settings; the ribbon's when
            absent.
        effective_date (optional): Run beside the ribbon: this effective date, YYYY-MM; the ribbon's
            when absent. A month from 2000-01 to 2040-12, the years the Economics ribbon offers; one
            outside them is refused bad_args. A `datetime.date` is sent as its month.
        path (optional): Write the rows to this CSV file instead of answering them: absolute, ending
            in .csv, outside the database's folder. A path on another computer is taken as a mapped
            drive letter, or as \\\\server\\share on the server the open database is on; any other
            server is bad_args. Required past 1,000,000 cells, the rows times the columns (a monthly
            cash flow of many long-lived wells): wells enough to pass it at one row each is bad_args
            on path before anything runs, and a run whose rows come to more ends failed, bad_args on
            path, with the count in the message.
        overwrite (optional): Replace a file already at path; without it an existing file is
            bad_args.
        to_month (optional): The last period answered, YYYY-MM: each well's rows of periods starting
            after it are left out (a yearly period holding it is kept whole); before the first
            period, no rows (not an error). Every period to the end of life when absent. The inline
            cap counts the rows kept. A `datetime.date` is sent as its month.

    Returns a Table; its result holds:
        scenario: The scenario the rows were run with: the call's, else the ribbon's when the job
            started.
        run_settings: The run settings the rows were run with.
        effective_date: The effective date the rows were run with, YYYY-MM: the first period starts
            there.
        forecast_model: The forecast model the rows were run with: the call's, else the scenario's.
        price_model: The price model the rows were run with: the call's, else the scenario's. Null
            when the call sent prices.
        prices: The call's own price deck as the run read it (by start, each start_date the first of
            its month): only when it sent one.
        expense_model: The expense model every well was run with, when the call named one; absent
            otherwise (each well ran with the one the scenario assigns it).
        tax_model: The tax model every well was run with, when the call named one; absent otherwise.
        diff_model: The differential model every well was run with, when the call named one; absent
            otherwise.
        shrink_yield_model: The shrink / yield model every well was run with, when the call named
            one; absent otherwise.
        beside_ribbon: Whether the call ran beside the ribbon (any pick of its own).
        calc_mode: The calculation mode the rows were computed in, net or gross: always the ribbon's
            NET / GROSS switch when the job started, beside the ribbon too (the call has no pick of
            its own for it). In gross the money is grossed up and wi_pct, nri_pct read the
            grossed-up interests (wi_pct 100, nri_pct the well's NRI/WI capped at 100; a month whose
            WI is 0 keeps its NRI).
        period: The periods of the rows: monthly, yearly_calendar or yearly_12_month.
        discount_rate: The discounted column's annual rate, a fraction (0.1 is 10%).
        fields: The column names: prop_id, rsv_cat, lease, well_number, period (YYYY-MM, or YYYY for
            a calendar year), start_month, end_month (YYYY-MM), month_count, day_count (how many
            months and days the period covers, whole numbers); then gross_oil_bbl, gross_gas_mcf
            (wellhead), gross_water_bbl, net_oil_bbl, net_gas_mcf (sales, after shrink),
            net_ngl_bbl, net_condensate_bbl, net_water_bbl, revenue_oil_usd, revenue_gas_usd,
            revenue_ngl_usd, revenue_condensate_usd, revenue_usd, severance_tax_usd,
            ad_valorem_tax_usd, expenses_usd, capital_usd, abandonment_usd (plugging and
            abandonment), net_cash_flow_usd, discounted_cash_flow_usd. net_cash_flow_usd is the
            run's net cash flow as its NPV and the Oneline count it: revenue less severance, ad
            valorem, expenses, capital and P&A, and in an after-tax (AFIT) run less federal income
            tax too; discounted_cash_flow_usd is it discounted (its sum is the NPV at
            discount_rate). Then bfit_cash_flow_usd (the cash flow before federal income tax, P&A
            included) and federal_tax_usd (0 in a before-tax run), on every run: net_cash_flow_usd =
            bfit_cash_flow_usd - federal_tax_usd on every row. Money is net of the run's interests
            (grossed up in a Gross run: calc_mode says which); gross volumes are 8/8. Then, on every
            run, the expense in its parts: expenses_fixed_usd, expenses_oil_usd, expenses_gas_usd,
            expenses_water_usd (net, as booked: they sum to expenses_usd to about seven significant
            digits), gross_expenses_fixed_usd, gross_expenses_oil_usd, gross_expenses_gas_usd,
            gross_expenses_water_usd (the same parts gross, 8/8, before the working interest), each
            summed over the period; then the month's facts, monthly periods only (null in a yearly
            period, empty in the CSV): oil_price_usd_per_bbl, gas_price_usd_per_mcf,
            ngl_price_usd_per_bbl (the deck's prices before differentials), wi_pct, nri_pct
            (percents, 75 is 75%, as wells interests answers them; 0 in a month with no interests;
            the interests the run used, so the grossed-up ones when calc_mode is gross) and
            projected (true from the month the engine charges expenses from, false before it: the
            effective date for a producing well that has stored production, the saved forecast's
            first month for an undeveloped or PDNP well and for a well with no production. It is not
            whether a month's volumes are forecast: a producing well's stored months from the
            effective date on are projected true).
        field_types: What each column's cells hold, one per field in the fields' order: string,
            number, boolean, date (a string, YYYY-MM-DD), month (a string, YYYY-MM) or datetime (a
            string, RFC 3339). Any cell may be null. A CSV file written for a path (where the call
            takes one) carries no types: each cell there is the text of the inline cell (a number as
            JSON writes it, true or false, an empty field for null), so read the file's columns by
            these types, and keep a string column text (a prop_id or an api made of digits is not a
            number).
        rows: One row per well and period, each an array of cells aligned with fields; wells in the
            Oneline's order (reserve category, lease, well number), every period from the effective
            date to the well's last month (abandonment included), no lumped remainder. The last
            period is cut at that month: its month_count, day_count and end_month are the span it
            covers. Absent when written to path.
        count: How many rows: answered, or written to path.
        path: The CSV file written, when the call named one.
        skipped: [{prop_id, reason, message}] for wells asked for and left out, in the order asked:
            reason is a code (not_in_database, economics_failed, no_cash_flow, expired_build),
            message the sentence.

    Example:
        # Every well's cash flow by calendar year to the end of its life, at its own effective date
        # beside the ribbon, the discounted column at 10%. A job.
        app.economics.run_cashflow(effective_date="2027-01", period="yearly_calendar", wells={"set": "all"})
        # The selected wells' monthly cash flow written to a CSV file, discounted at 15%. A job.
        app.economics.run_cashflow(
            discount_rate=0.15,
            overwrite=True,
            path="C:/out/cashflow.csv",
            period="monthly",
            wells={"set": "selected"},
        )
    """

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def __call__(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        period: Literal["monthly", "yearly_calendar", "yearly_12_month"],
        discount_rate: float | None = None,
        scenario: str | None = None,
        forecast_model: str | None = None,
        price_model: str | None = None,
        prices: Sequence[PriceSegmentInput | PriceSegment | Dataclass] | None = None,
        expense_model: str | None = None,
        tax_model: str | None = None,
        diff_model: str | None = None,
        shrink_yield_model: str | None = None,
        run_settings: str | None = None,
        effective_date: str | datetime.date | None = None,
        path: str | None = None,
        overwrite: bool | None = None,
        to_month: str | datetime.date | None = None,
        **common: Unpack[Common],
    ) -> Table[CashflowResult]:
        """`economics run_cashflow`: The cash flow for the wells, as data by period (monthly or
        yearly): a job whose result holds one row per well and period, every period to the end of
        each well's life with no lumped remainder, each row carrying the well's reserve category so
        a client subtotals by it. The columns are the Cashflow Report's: gross and net volumes per
        product, revenue per product, severance, ad valorem, expenses, capital, P&A, the run's net
        cash flow (after federal income tax in an after-tax run, which adds the before-tax cash flow
        and the tax) and its discounted cash flow, summed by the body the Report uses; then the
        expense by part (fixed, oil, gas, water), net and gross, and on monthly rows the deck's
        prices, WI, NRI and whether the month is projected. to_month cuts each well's rows at a
        month; database_id refuses the call wrong_database when another database is open. Picks
        beside the ribbon as run takes them (the four models every well runs with among them); the
        same numbers as run's Oneline for the same picks: a well's rows add up to its Oneline value
        to within a dollar or two in several million. The tabular rule, the same for every action
        that answers rows: up to 1,000,000 cells, the rows times the columns, are answered inline
        (fields, rows, count); past that the call must name path, an absolute .csv file, and the
        rows are written there instead (the result then has fields, count and path, and no rows).
        Past the cap with no path the call is bad_args on path and nothing is cut short. describe
        answers the cap as inline_cells_max.

        Reads: changes nothing in the open database or on screen. In this client, a table past the
        inline cap (describe's inline_cells_max, rows times columns) with no path is not refused:
        the client has the app write it to a file in the temp folder, reads it back as rows and
        deletes the file. Name a path to keep the file. Runs as a job: this call waits for it
        (app.job_timeout, app.on_progress); `app.economics.run_cashflow.start(..)` returns the `Job`
        instead.

        Arguments:
            wells: The wells, as export takes them: {"set": "all" | "shown" | "selected"}, {"ids":
                [..]} or a bare list of PropID strings; any number with path, and inline as many as
                give at most 1,000,000 cells (rows times columns).
            period: One row per well per month, per calendar year (yearly_calendar; the first from
                the effective date to December), or per twelve months from the effective date
                (yearly_12_month): the Cashflow Report's Monthly, Yearly (Calendar) and Yearly
                (12-Month).
            discount_rate (optional): The discounted column's annual rate as a fraction, 0 to 1 (0.1
                is 10%), discounted as the engine's NPV is (monthly at rate/12, the first month
                undiscounted); 0.1 when absent.
            scenario (optional): Run beside the ribbon: the scenario whose per-well models (expense,
                capex, diff, tax, shrink-yield, interest) the wells run with. The ribbon's when
                absent.
            forecast_model (optional): Run beside the ribbon: this forecast model in place of the
                scenario's.
            price_model (optional): Run beside the ribbon: this price model in place of the
                scenario's.
            prices (optional): Run beside the ribbon: a price deck of the call's own in place of the
                scenario's price model, {start_date (YYYY-MM-DD; one per month), oil ($/bbl, -500 to
                500), gas ($/Mcf, -50 to 50), ngl ($/bbl, -500 to 500)} per segment, as models
                set_price takes them, 1 to 1,200. It prices this call only: no price model is saved
                and nothing in the database changes, so any number of price cases leave no model
                behind. A deck pays $0 before its first start_date, so start the first segment at or
                before the effective date. Not with price_model (bad_args).
            expense_model (optional): Run beside the ribbon: this expense model for every well of
                the run, in place of the one the scenario assigns each well (a well's own model
                too). Nothing is saved and no well is reassigned. A name that is no expense model is
                bad_args with the models in detail.choices.
            tax_model (optional): Run beside the ribbon: this tax model for every well of the run,
                as expense_model.
            diff_model (optional): Run beside the ribbon: this differential model for every well of
                the run, as expense_model.
            shrink_yield_model (optional): Run beside the ribbon: this shrink / yield model for
                every well of the run, as expense_model.
            run_settings (optional): Run beside the ribbon: these run settings; the ribbon's when
                absent.
            effective_date (optional): Run beside the ribbon: this effective date, YYYY-MM; the
                ribbon's when absent. A month from 2000-01 to 2040-12, the years the Economics
                ribbon offers; one outside them is refused bad_args. A `datetime.date` is sent as
                its month.
            path (optional): Write the rows to this CSV file instead of answering them: absolute,
                ending in .csv, outside the database's folder. A path on another computer is taken
                as a mapped drive letter, or as \\\\server\\share on the server the open database is
                on; any other server is bad_args. Required past 1,000,000 cells, the rows times the
                columns (a monthly cash flow of many long-lived wells): wells enough to pass it at
                one row each is bad_args on path before anything runs, and a run whose rows come to
                more ends failed, bad_args on path, with the count in the message.
            overwrite (optional): Replace a file already at path; without it an existing file is
                bad_args.
            to_month (optional): The last period answered, YYYY-MM: each well's rows of periods
                starting after it are left out (a yearly period holding it is kept whole); before
                the first period, no rows (not an error). Every period to the end of life when
                absent. The inline cap counts the rows kept. A `datetime.date` is sent as its month.

        Returns a Table; its result holds:
            scenario: The scenario the rows were run with: the call's, else the ribbon's when the
                job started.
            run_settings: The run settings the rows were run with.
            effective_date: The effective date the rows were run with, YYYY-MM: the first period
                starts there.
            forecast_model: The forecast model the rows were run with: the call's, else the
                scenario's.
            price_model: The price model the rows were run with: the call's, else the scenario's.
                Null when the call sent prices.
            prices: The call's own price deck as the run read it (by start, each start_date the
                first of its month): only when it sent one.
            expense_model: The expense model every well was run with, when the call named one;
                absent otherwise (each well ran with the one the scenario assigns it).
            tax_model: The tax model every well was run with, when the call named one; absent
                otherwise.
            diff_model: The differential model every well was run with, when the call named one;
                absent otherwise.
            shrink_yield_model: The shrink / yield model every well was run with, when the call
                named one; absent otherwise.
            beside_ribbon: Whether the call ran beside the ribbon (any pick of its own).
            calc_mode: The calculation mode the rows were computed in, net or gross: always the
                ribbon's NET / GROSS switch when the job started, beside the ribbon too (the call
                has no pick of its own for it). In gross the money is grossed up and wi_pct, nri_pct
                read the grossed-up interests (wi_pct 100, nri_pct the well's NRI/WI capped at 100;
                a month whose WI is 0 keeps its NRI).
            period: The periods of the rows: monthly, yearly_calendar or yearly_12_month.
            discount_rate: The discounted column's annual rate, a fraction (0.1 is 10%).
            fields: The column names: prop_id, rsv_cat, lease, well_number, period (YYYY-MM, or YYYY
                for a calendar year), start_month, end_month (YYYY-MM), month_count, day_count (how
                many months and days the period covers, whole numbers); then gross_oil_bbl,
                gross_gas_mcf (wellhead), gross_water_bbl, net_oil_bbl, net_gas_mcf (sales, after
                shrink), net_ngl_bbl, net_condensate_bbl, net_water_bbl, revenue_oil_usd,
                revenue_gas_usd, revenue_ngl_usd, revenue_condensate_usd, revenue_usd,
                severance_tax_usd, ad_valorem_tax_usd, expenses_usd, capital_usd, abandonment_usd
                (plugging and abandonment), net_cash_flow_usd, discounted_cash_flow_usd.
                net_cash_flow_usd is the run's net cash flow as its NPV and the Oneline count it:
                revenue less severance, ad valorem, expenses, capital and P&A, and in an after-tax
                (AFIT) run less federal income tax too; discounted_cash_flow_usd is it discounted
                (its sum is the NPV at discount_rate). Then bfit_cash_flow_usd (the cash flow before
                federal income tax, P&A included) and federal_tax_usd (0 in a before-tax run), on
                every run: net_cash_flow_usd = bfit_cash_flow_usd - federal_tax_usd on every row.
                Money is net of the run's interests (grossed up in a Gross run: calc_mode says
                which); gross volumes are 8/8. Then, on every run, the expense in its parts:
                expenses_fixed_usd, expenses_oil_usd, expenses_gas_usd, expenses_water_usd (net, as
                booked: they sum to expenses_usd to about seven significant digits),
                gross_expenses_fixed_usd, gross_expenses_oil_usd, gross_expenses_gas_usd,
                gross_expenses_water_usd (the same parts gross, 8/8, before the working interest),
                each summed over the period; then the month's facts, monthly periods only (null in a
                yearly period, empty in the CSV): oil_price_usd_per_bbl, gas_price_usd_per_mcf,
                ngl_price_usd_per_bbl (the deck's prices before differentials), wi_pct, nri_pct
                (percents, 75 is 75%, as wells interests answers them; 0 in a month with no
                interests; the interests the run used, so the grossed-up ones when calc_mode is
                gross) and projected (true from the month the engine charges expenses from, false
                before it: the effective date for a producing well that has stored production, the
                saved forecast's first month for an undeveloped or PDNP well and for a well with no
                production. It is not whether a month's volumes are forecast: a producing well's
                stored months from the effective date on are projected true).
            field_types: What each column's cells hold, one per field in the fields' order: string,
                number, boolean, date (a string, YYYY-MM-DD), month (a string, YYYY-MM) or datetime
                (a string, RFC 3339). Any cell may be null. A CSV file written for a path (where the
                call takes one) carries no types: each cell there is the text of the inline cell (a
                number as JSON writes it, true or false, an empty field for null), so read the
                file's columns by these types, and keep a string column text (a prop_id or an api
                made of digits is not a number).
            rows: One row per well and period, each an array of cells aligned with fields; wells in
                the Oneline's order (reserve category, lease, well number), every period from the
                effective date to the well's last month (abandonment included), no lumped remainder.
                The last period is cut at that month: its month_count, day_count and end_month are
                the span it covers. Absent when written to path.
            count: How many rows: answered, or written to path.
            path: The CSV file written, when the call named one.
            skipped: [{prop_id, reason, message}] for wells asked for and left out, in the order
                asked: reason is a code (not_in_database, economics_failed, no_cash_flow,
                expired_build), message the sentence.

        Example:
            # Every well's cash flow by calendar year to the end of its life, at its own effective
            # date beside the ribbon, the discounted column at 10%. A job.
            app.economics.run_cashflow(
                effective_date="2027-01",
                period="yearly_calendar",
                wells={"set": "all"},
            )
            # The selected wells' monthly cash flow written to a CSV file, discounted at 15%. A job.
            app.economics.run_cashflow(
                discount_rate=0.15,
                overwrite=True,
                path="C:/out/cashflow.csv",
                period="monthly",
                wells={"set": "selected"},
            )
        """
        return self.start(
            wells=wells,
            period=period,
            discount_rate=discount_rate,
            scenario=scenario,
            forecast_model=forecast_model,
            price_model=price_model,
            prices=prices,
            expense_model=expense_model,
            tax_model=tax_model,
            diff_model=diff_model,
            shrink_yield_model=shrink_yield_model,
            run_settings=run_settings,
            effective_date=effective_date,
            path=path,
            overwrite=overwrite,
            to_month=to_month,
            **common,
        ).wait(self._app.job_timeout, self._app.on_progress)

    def start(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        period: Literal["monthly", "yearly_calendar", "yearly_12_month"],
        discount_rate: float | None = None,
        scenario: str | None = None,
        forecast_model: str | None = None,
        price_model: str | None = None,
        prices: Sequence[PriceSegmentInput | PriceSegment | Dataclass] | None = None,
        expense_model: str | None = None,
        tax_model: str | None = None,
        diff_model: str | None = None,
        shrink_yield_model: str | None = None,
        run_settings: str | None = None,
        effective_date: str | datetime.date | None = None,
        path: str | None = None,
        overwrite: bool | None = None,
        to_month: str | datetime.date | None = None,
        **common: Unpack[Common],
    ) -> Job[Table[CashflowResult]]:
        """`economics run_cashflow`, started and not waited for: the same call as
        `app.economics.run_cashflow(..)`, returned as a `Job` at once. `job.wait()` returns what
        that call returns; `job.status()` and `job.cancel()` ask about it and stop it.

        Arguments:
            wells: The wells, as export takes them: {"set": "all" | "shown" | "selected"}, {"ids":
                [..]} or a bare list of PropID strings; any number with path, and inline as many as
                give at most 1,000,000 cells (rows times columns).
            period: One row per well per month, per calendar year (yearly_calendar; the first from
                the effective date to December), or per twelve months from the effective date
                (yearly_12_month): the Cashflow Report's Monthly, Yearly (Calendar) and Yearly
                (12-Month).
            discount_rate (optional): The discounted column's annual rate as a fraction, 0 to 1 (0.1
                is 10%), discounted as the engine's NPV is (monthly at rate/12, the first month
                undiscounted); 0.1 when absent.
            scenario (optional): Run beside the ribbon: the scenario whose per-well models (expense,
                capex, diff, tax, shrink-yield, interest) the wells run with. The ribbon's when
                absent.
            forecast_model (optional): Run beside the ribbon: this forecast model in place of the
                scenario's.
            price_model (optional): Run beside the ribbon: this price model in place of the
                scenario's.
            prices (optional): Run beside the ribbon: a price deck of the call's own in place of the
                scenario's price model, {start_date (YYYY-MM-DD; one per month), oil ($/bbl, -500 to
                500), gas ($/Mcf, -50 to 50), ngl ($/bbl, -500 to 500)} per segment, as models
                set_price takes them, 1 to 1,200. It prices this call only: no price model is saved
                and nothing in the database changes, so any number of price cases leave no model
                behind. A deck pays $0 before its first start_date, so start the first segment at or
                before the effective date. Not with price_model (bad_args).
            expense_model (optional): Run beside the ribbon: this expense model for every well of
                the run, in place of the one the scenario assigns each well (a well's own model
                too). Nothing is saved and no well is reassigned. A name that is no expense model is
                bad_args with the models in detail.choices.
            tax_model (optional): Run beside the ribbon: this tax model for every well of the run,
                as expense_model.
            diff_model (optional): Run beside the ribbon: this differential model for every well of
                the run, as expense_model.
            shrink_yield_model (optional): Run beside the ribbon: this shrink / yield model for
                every well of the run, as expense_model.
            run_settings (optional): Run beside the ribbon: these run settings; the ribbon's when
                absent.
            effective_date (optional): Run beside the ribbon: this effective date, YYYY-MM; the
                ribbon's when absent. A month from 2000-01 to 2040-12, the years the Economics
                ribbon offers; one outside them is refused bad_args. A `datetime.date` is sent as
                its month.
            path (optional): Write the rows to this CSV file instead of answering them: absolute,
                ending in .csv, outside the database's folder. A path on another computer is taken
                as a mapped drive letter, or as \\\\server\\share on the server the open database is
                on; any other server is bad_args. Required past 1,000,000 cells, the rows times the
                columns (a monthly cash flow of many long-lived wells): wells enough to pass it at
                one row each is bad_args on path before anything runs, and a run whose rows come to
                more ends failed, bad_args on path, with the count in the message.
            overwrite (optional): Replace a file already at path; without it an existing file is
                bad_args.
            to_month (optional): The last period answered, YYYY-MM: each well's rows of periods
                starting after it are left out (a yearly period holding it is kept whole); before
                the first period, no rows (not an error). Every period to the end of life when
                absent. The inline cap counts the rows kept. A `datetime.date` is sent as its month.
        """
        return self._app._start(
            "economics",
            {
                "action": "run_cashflow",
                "wells": wells,
                "period": period,
                "discount_rate": discount_rate,
                "scenario": scenario,
                "forecast_model": forecast_model,
                "price_model": price_model,
                "prices": prices,
                "expense_model": expense_model,
                "tax_model": tax_model,
                "diff_model": diff_model,
                "shrink_yield_model": shrink_yield_model,
                "run_settings": run_settings,
                "effective_date": effective_date,
                "path": path,
                "overwrite": overwrite,
                "to_month": to_month,
                **common,
            },
            Table,
            action="run_cashflow",
            spill=True,
        )


class EconomicsRunCompare:
    """`economics run_compare`: Two cases of the same wells compared, as data: a job that runs run's
    Oneline for case a and for case b (each beside the ribbon when it has picks of its own, the
    ribbon, the screen and the econ cache untouched) and answers per well both values, b - a and the
    percent change for life, net volumes, EURs, revenue, taxes, expenses, capital, P&A, the
    undiscounted net cash flow and the present worths, with each case's totals. A well with
    economics in one case only has nulls for the other and a reason, and it still counts in the
    totals: each case's total is over the wells that case has economics for (a.well_count and
    b.well_count say how many), because a well can have value in one case and none in the other. So
    when the two counts differ, a total's difference and percent include the whole value of every
    well only one case has. To compare only the wells both cases have, sum the rows whose reason is
    null. Both cases run in the ribbon's NET / GROSS mode, which calc_mode names once. At most
    10,000 wells (describe's inline_rows_max); this one takes no path, so more is bad_args on wells
    (run each case with economics run and a path instead).

    Reads: changes nothing in the open database or on screen. Runs as a job: this call waits for it
    (app.job_timeout, app.on_progress); `app.economics.run_compare.start(..)` returns the `Job`
    instead.

    Arguments:
        wells: The wells, as export takes them: {"set": "all" | "shown" | "selected"}, {"ids": [..]}
            or a bare list of PropID strings; at most 10,000 (one row per well, answered inline;
            this action writes no file).
        a (optional): Case a, the base: {scenario?, forecast_model?, price_model?, prices?,
            expense_model?, tax_model?, diff_model?, shrink_yield_model?, run_settings?,
            effective_date? (YYYY-MM)}, each as run takes it: the ribbon's when absent, the
            scenario's for the forecast and price model, each well's own for the other four models.
            Left out or {}, the ribbon's picks.
        b (optional): Case b, compared with a (differences are b - a), as a. It must differ from a
            in at least one pick, after the ribbon's fill in what each leaves out (bad_args on b
            otherwise).

    Returns a Table; its result holds:
        a: What case a was run with: {scenario, run_settings, effective_date (YYYY-MM),
            forecast_model, price_model (null when the case sent prices, which prices then answers),
            beside_ribbon, well_count}, its own picks, else the ribbon's (and the scenario's models)
            when the job started; well_count is how many had economics. And expense_model,
            tax_model, diff_model, shrink_yield_model, each only when the case named one for every
            well.
        b: What case b was run with, as a.
        differs: The picks that differ between the two runs: of scenario, forecast_model,
            price_model, prices, expense_model, tax_model, diff_model, shrink_yield_model,
            run_settings and effective_date.
        calc_mode: The calculation mode both cases were computed in, net or gross (one for both):
            always the ribbon's NET / GROSS switch when the job started (a case has no pick of its
            own for it, so it is never in differs). In gross the net volumes and money are grossed
            up (WI 100%, NRI the well's NRI/WI capped at 100%; a zero-WI interest left as it is).
        metrics: [{key, unit, total}] for each metric compared: its key (economics run's field of
            the same name, read from each case's run), its unit as the key's suffix writes it (bbl,
            mcf, usd, years) and whether its total is a sum or the max (life).
        fields: The column names: prop_id, api, lease, well_number, rsv_cat; then for each metric
            <key>_a, <key>_b, <key>_delta (b - a) and <key>_delta_pct (the change as a percent of
            |a|, null when a is zero or missing); then reason and message, both null for a well with
            economics in both cases: reason is the code of why the case without it left the well out
            (economics_failed, expired_build), message the sentence, which names the case. The
            metrics, each economics run's field of the same name (dollars, bbl, Mcf): life_years;
            net_oil_bbl, net_gas_mcf, net_ngl_bbl, net_condensate_bbl; eur_oil_bbl, eur_gas_mcf;
            revenue_usd, severance_tax_usd, ad_valorem_tax_usd, federal_tax_usd (an after-tax run's;
            0 before tax), expenses_usd, capital_usd, abandonment_usd, net_cash_flow_usd (the run's,
            undiscounted: after federal income tax in an after-tax run); npv10_usd, npv15_usd,
            npv20_usd, npv30_usd, npv40_usd. Volumes and money are net of each run's interests, as
            the Oneline's (grossed up in a Gross run: calc_mode says which).
        field_types: What each column's cells hold, one per field in the fields' order: string,
            number, boolean, date (a string, YYYY-MM-DD), month (a string, YYYY-MM) or datetime (a
            string, RFC 3339). Any cell may be null. A CSV file written for a path (where the call
            takes one) carries no types: each cell there is the text of the inline cell (a number as
            JSON writes it, true or false, an empty field for null), so read the file's columns by
            these types, and keep a string column text (a prop_id or an api made of digits is not a
            number).
        rows: One row per well with economics in either case, each an array of cells aligned with
            fields, in case a's Oneline order (reserve category, lease, well number), then the wells
            only case b ran. A well in one case only has nulls for the other case, its differences
            and percents; its reason is the code of why that case left it out and its message the
            sentence ("no economics in case b: ..."). Both are null otherwise.
        totals: The totals, an array aligned with fields: each case's total from its own per-well
            values (summed, life the longest), so a case's total is its Oneline's; then b - a and
            the percent of those totals, never a sum of percents. Identifying cells, reason and
            message are null.
        skipped: [{prop_id, reason, message}] for wells asked for with economics in neither case, in
            the order asked: reason is a code (not_in_database, or case a's: economics_failed,
            expired_build), message the sentence, with each case's.

    Example:
        # The shown wells under two scenarios (the second with its own forecast model): per well
        # both cases' values, b - a and the percent change, with totals, both cases in the one
        # calc_mode the reply names (the ribbon's NET / GROSS switch). A job.
        app.economics.run_compare(
            a={"scenario": "SELLER CASE"},
            b={"forecast_model": "BUYER FCST", "scenario": "BUYER CASE"},
            wells={"set": "shown"},
        )
    """

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def __call__(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        a: CasePicks | Dataclass | None = None,
        b: CasePicks | Dataclass | None = None,
        **common: Unpack[Common],
    ) -> TotalsTable[EconomicsCompareResult]:
        """`economics run_compare`: Two cases of the same wells compared, as data: a job that runs
        run's Oneline for case a and for case b (each beside the ribbon when it has picks of its
        own, the ribbon, the screen and the econ cache untouched) and answers per well both values,
        b - a and the percent change for life, net volumes, EURs, revenue, taxes, expenses, capital,
        P&A, the undiscounted net cash flow and the present worths, with each case's totals. A well
        with economics in one case only has nulls for the other and a reason, and it still counts in
        the totals: each case's total is over the wells that case has economics for (a.well_count
        and b.well_count say how many), because a well can have value in one case and none in the
        other. So when the two counts differ, a total's difference and percent include the whole
        value of every well only one case has. To compare only the wells both cases have, sum the
        rows whose reason is null. Both cases run in the ribbon's NET / GROSS mode, which calc_mode
        names once. At most 10,000 wells (describe's inline_rows_max); this one takes no path, so
        more is bad_args on wells (run each case with economics run and a path instead).

        Reads: changes nothing in the open database or on screen. Runs as a job: this call waits for
        it (app.job_timeout, app.on_progress); `app.economics.run_compare.start(..)` returns the
        `Job` instead.

        Arguments:
            wells: The wells, as export takes them: {"set": "all" | "shown" | "selected"}, {"ids":
                [..]} or a bare list of PropID strings; at most 10,000 (one row per well, answered
                inline; this action writes no file).
            a (optional): Case a, the base: {scenario?, forecast_model?, price_model?, prices?,
                expense_model?, tax_model?, diff_model?, shrink_yield_model?, run_settings?,
                effective_date? (YYYY-MM)}, each as run takes it: the ribbon's when absent, the
                scenario's for the forecast and price model, each well's own for the other four
                models. Left out or {}, the ribbon's picks.
            b (optional): Case b, compared with a (differences are b - a), as a. It must differ from
                a in at least one pick, after the ribbon's fill in what each leaves out (bad_args on
                b otherwise).

        Returns a Table; its result holds:
            a: What case a was run with: {scenario, run_settings, effective_date (YYYY-MM),
                forecast_model, price_model (null when the case sent prices, which prices then
                answers), beside_ribbon, well_count}, its own picks, else the ribbon's (and the
                scenario's models) when the job started; well_count is how many had economics. And
                expense_model, tax_model, diff_model, shrink_yield_model, each only when the case
                named one for every well.
            b: What case b was run with, as a.
            differs: The picks that differ between the two runs: of scenario, forecast_model,
                price_model, prices, expense_model, tax_model, diff_model, shrink_yield_model,
                run_settings and effective_date.
            calc_mode: The calculation mode both cases were computed in, net or gross (one for
                both): always the ribbon's NET / GROSS switch when the job started (a case has no
                pick of its own for it, so it is never in differs). In gross the net volumes and
                money are grossed up (WI 100%, NRI the well's NRI/WI capped at 100%; a zero-WI
                interest left as it is).
            metrics: [{key, unit, total}] for each metric compared: its key (economics run's field
                of the same name, read from each case's run), its unit as the key's suffix writes it
                (bbl, mcf, usd, years) and whether its total is a sum or the max (life).
            fields: The column names: prop_id, api, lease, well_number, rsv_cat; then for each
                metric <key>_a, <key>_b, <key>_delta (b - a) and <key>_delta_pct (the change as a
                percent of |a|, null when a is zero or missing); then reason and message, both null
                for a well with economics in both cases: reason is the code of why the case without
                it left the well out (economics_failed, expired_build), message the sentence, which
                names the case. The metrics, each economics run's field of the same name (dollars,
                bbl, Mcf): life_years; net_oil_bbl, net_gas_mcf, net_ngl_bbl, net_condensate_bbl;
                eur_oil_bbl, eur_gas_mcf; revenue_usd, severance_tax_usd, ad_valorem_tax_usd,
                federal_tax_usd (an after-tax run's; 0 before tax), expenses_usd, capital_usd,
                abandonment_usd, net_cash_flow_usd (the run's, undiscounted: after federal income
                tax in an after-tax run); npv10_usd, npv15_usd, npv20_usd, npv30_usd, npv40_usd.
                Volumes and money are net of each run's interests, as the Oneline's (grossed up in a
                Gross run: calc_mode says which).
            field_types: What each column's cells hold, one per field in the fields' order: string,
                number, boolean, date (a string, YYYY-MM-DD), month (a string, YYYY-MM) or datetime
                (a string, RFC 3339). Any cell may be null. A CSV file written for a path (where the
                call takes one) carries no types: each cell there is the text of the inline cell (a
                number as JSON writes it, true or false, an empty field for null), so read the
                file's columns by these types, and keep a string column text (a prop_id or an api
                made of digits is not a number).
            rows: One row per well with economics in either case, each an array of cells aligned
                with fields, in case a's Oneline order (reserve category, lease, well number), then
                the wells only case b ran. A well in one case only has nulls for the other case, its
                differences and percents; its reason is the code of why that case left it out and
                its message the sentence ("no economics in case b: ..."). Both are null otherwise.
            totals: The totals, an array aligned with fields: each case's total from its own
                per-well values (summed, life the longest), so a case's total is its Oneline's; then
                b - a and the percent of those totals, never a sum of percents. Identifying cells,
                reason and message are null.
            skipped: [{prop_id, reason, message}] for wells asked for with economics in neither
                case, in the order asked: reason is a code (not_in_database, or case a's:
                economics_failed, expired_build), message the sentence, with each case's.

        Example:
            # The shown wells under two scenarios (the second with its own forecast model): per well
            # both cases' values, b - a and the percent change, with totals, both cases in the one
            # calc_mode the reply names (the ribbon's NET / GROSS switch). A job.
            app.economics.run_compare(
                a={"scenario": "SELLER CASE"},
                b={"forecast_model": "BUYER FCST", "scenario": "BUYER CASE"},
                wells={"set": "shown"},
            )
        """
        return self.start(
            wells=wells,
            a=a,
            b=b,
            **common,
        ).wait(self._app.job_timeout, self._app.on_progress)

    def start(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        a: CasePicks | Dataclass | None = None,
        b: CasePicks | Dataclass | None = None,
        **common: Unpack[Common],
    ) -> Job[TotalsTable[EconomicsCompareResult]]:
        """`economics run_compare`, started and not waited for: the same call as
        `app.economics.run_compare(..)`, returned as a `Job` at once. `job.wait()` returns what that
        call returns; `job.status()` and `job.cancel()` ask about it and stop it.

        Arguments:
            wells: The wells, as export takes them: {"set": "all" | "shown" | "selected"}, {"ids":
                [..]} or a bare list of PropID strings; at most 10,000 (one row per well, answered
                inline; this action writes no file).
            a (optional): Case a, the base: {scenario?, forecast_model?, price_model?, prices?,
                expense_model?, tax_model?, diff_model?, shrink_yield_model?, run_settings?,
                effective_date? (YYYY-MM)}, each as run takes it: the ribbon's when absent, the
                scenario's for the forecast and price model, each well's own for the other four
                models. Left out or {}, the ribbon's picks.
            b (optional): Case b, compared with a (differences are b - a), as a. It must differ from
                a in at least one pick, after the ribbon's fill in what each leaves out (bad_args on
                b otherwise).
        """
        return self._app._start(
            "economics",
            {
                "action": "run_compare",
                "wells": wells,
                "a": a,
                "b": b,
                **common,
            },
            TotalsTable,
            action="run_compare",
        )


class Economics:
    """`app.economics`: The Economics ribbon's scenario, run settings and effective date (get /
    set), the Oneline as data for a set of wells (run), their cash flow by period as data
    (run_cashflow) and two cases of their Oneline compared (run_compare), with the ribbon's picks or
    beside them. The econ models themselves (prices, expenses, scenarios, the per-well assignments,
    capex, interests) are written by the models, scenario, well_models, capex and interest verbs, or
    by the upstream-edge library writing the file, which Obsidian takes in place (state.reloading)
    before it answers another verb."""

    def __init__(self, app: BaseApp) -> None:
        self._app = app
        self.run = EconomicsRun(app)
        self.run_cashflow = EconomicsRunCashflow(app)
        self.run_compare = EconomicsRunCompare(app)

    def get(
        self,
        **common: Unpack[Common],
    ) -> EconomicsResult:
        """`economics get`: The ribbon's scenario, run settings, effective date and NET / GROSS
        calc_mode, with the lists it offers.

        Reads: changes nothing in the open database or on screen.

        Returns:
            scenario: The scenario the ribbon points at.
            effective_date: The effective date, YYYY-MM.
            run_settings: The run settings the ribbon points at.
            scenario_options: What scenario takes: every scenario of the open database by name, in
                the dropdown's order.
            run_settings_options: What run_settings takes: every run settings of the open database
                by name, in the dropdown's order.
            calc_mode: The ribbon's NET / GROSS switch: net (each well's WI and NRI as specified) or
                gross (WI 100% and NRI at the same NRI/WI ratio, capped at 100%; a zero-WI interest
                left as it is).

        Example:
            # The ribbon's scenario, run settings, effective date and NET / GROSS calc_mode, with
            # the lists it offers.
            app.economics.get()
        """
        result = self._app._invoke("economics", {"action": "get", **common}, action="get")
        return result

    def set(
        self,
        *,
        scenario: str | None = None,
        effective_date: str | datetime.date | None = None,
        run_settings: str | None = None,
        **common: Unpack[Common],
    ) -> EconomicsSetResult:
        """`economics set`: Pick a scenario, run settings and/or effective date (at least one) as
        the ribbon does. Each that differs is set at once and every well's economics recalculate.
        One thing is written to the file: the effective date, on the run settings the ribbon is left
        on, so a reopen shows it (the file's change history gets its row, and the stored totals
        follow the recalc). It is written first, and a file that refuses it (locked by another
        program) is write_failed with nothing set; on a read-only file the pick holds for the
        session and nothing is written. A name the dropdown does not offer is bad_args with the
        list.

        Writes to the database.

        Arguments:
            scenario (optional): The scenario, one of `scenario_options` (bad_args names the list
                otherwise).
            effective_date (optional): The effective date as YYYY-MM; economics run from the first
                of that month. A month from 2000-01 to 2040-12, the years the Economics ribbon
                offers; one outside them is refused bad_args. A `datetime.date` is sent as its
                month.
            run_settings (optional): The run settings, one of `run_settings_options`.

        Returns:
            scenario: The scenario the ribbon points at after the call.
            effective_date: The effective date after the call, YYYY-MM.
            run_settings: The run settings the ribbon points at after the call.
            scenario_options: What scenario takes: every scenario of the open database by name, in
                the dropdown's order.
            run_settings_options: What run_settings takes: every run settings of the open database
                by name, in the dropdown's order.
            changed: Whether anything differed and the recalc of every well started; false for a set
                to where the ribbon already was.
            calc_mode: The ribbon's NET / GROSS switch: net (each well's WI and NRI as specified) or
                gross (WI 100% and NRI at the same NRI/WI ratio, capped at 100%; a zero-WI interest
                left as it is).

        Example:
            # Pick a scenario and an effective date as the ribbon does; every well is recalculated.
            app.economics.set(effective_date="2027-01", scenario="MAIN")
        """
        result = self._app._invoke(
            "economics",
            {
                "action": "set",
                "scenario": scenario,
                "effective_date": effective_date,
                "run_settings": run_settings,
                **common,
            },
            action="set",
        )
        return result
