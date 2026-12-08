"""`export`: Write one of the app's files, as the window's own buttons do: an Economics output for the
wells, or a whole table as Database mode's export buttons write it (read from the file as last
saved). An Economics output runs a well whose economics are still recalculating from its inputs, so
a file never mixes old and new numbers and never waits for the rest of the field. With a pick of its
own (a scenario, a model, a price deck, run settings, an effective date) it is computed beside the
ribbon, as economics run is: the file holds what economics run with the same arguments answers, and
the ribbon, the screen and the econ cache are untouched.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import datetime
from collections.abc import Sequence
from typing import Literal, Unpack

from ..app import BaseApp, Dataclass
from ..jobs import Job
from ..types import Common, ExportResult, PriceSegment, PriceSegmentInput, WellPickIds, WellPickSet

__all__ = ["Export"]


class Export:
    """`export`: Write one of the app's files, as the window's own buttons do: an Economics output
    for the wells, or a whole table as Database mode's export buttons write it (read from the file
    as last saved). An Economics output runs a well whose economics are still recalculating from its
    inputs, so a file never mixes old and new numbers and never waits for the rest of the field.
    With a pick of its own (a scenario, a model, a price deck, run settings, an effective date) it
    is computed beside the ribbon, as economics run is: the file holds what economics run with the
    same arguments answers, and the ribbon, the screen and the econ cache are untouched.

    Reads: changes nothing in the open database or on screen. Runs as a job: this call waits for it
    (app.job_timeout, app.on_progress); `app.export.start(..)` returns the `Job` instead.

    Arguments:
        output: What to write: oneline, cashflow, detail or financial_model (the Economics outputs,
            for a set of wells), or a table written whole. describe's `exports` lists each one's
            formats and needs.
        wells (optional): An Economics output (oneline, cashflow, detail, financial_model),
            required; a table is written whole and refuses it. Which wells: {"set": "all" | "shown"
            | "selected"} (the well table's, read when the call runs), {"ids": [..]} or a bare list
            of PropID strings.
        path: Where to write: absolute, outside the install folder, the open database's folder and
            the version folders. A path on another computer is taken as a mapped drive letter, or as
            \\\\server\\share on the server the open database is on; any other server is bad_args.
            Its extension is one of the output's formats and picks the format: .xlsx for oneline,
            financial_model and forecast, .pdf for cashflow, .csv for detail and spacing, .xlsx or
            .csv for every other table. A wrong one is bad_args with the output's extensions in
            detail.choices.
        overwrite (optional): Replace a file already at path; without it an existing file is
            bad_args.
        scenario (optional): An Economics output: compute the file beside the ribbon, as economics
            run does: the scenario whose per-well models (expense, capex, diff, tax, shrink-yield,
            interest) the wells run with. The ribbon's when absent. With any pick of its own
            (scenario, forecast_model, price_model, prices, expense_model, tax_model, diff_model,
            shrink_yield_model, run_settings, effective_date) the ribbon, the screen and the econ
            cache are untouched; a table takes none of them (bad_args).
        forecast_model (optional): An Economics output: this forecast model in place of the
            scenario's.
        price_model (optional): An Economics output: this price model in place of the scenario's.
        prices (optional): An Economics output: a price deck of the call's own in place of the
            scenario's price model, {start_date (YYYY-MM-DD; one per month), oil ($/bbl, -500 to
            500), gas ($/Mcf, -50 to 50), ngl ($/bbl, -500 to 500)} per segment, as models set_price
            takes them, 1 to 1,200. It prices this call only: no price model is saved and nothing in
            the database changes, so any number of price cases leave no model behind. A deck pays $0
            before its first start_date, so start the first segment at or before the effective date.
            Not with price_model (bad_args).
        expense_model (optional): An Economics output: this expense model for every well, in place
            of the one the scenario assigns each well (a well's own model too). Nothing is saved and
            no well is reassigned. A name that is no expense model is bad_args with the models in
            detail.choices.
        tax_model (optional): An Economics output: this tax model for every well, as expense_model.
        diff_model (optional): An Economics output: this differential model for every well, as
            expense_model.
        shrink_yield_model (optional): An Economics output: this shrink / yield model for every
            well, as expense_model.
        run_settings (optional): An Economics output: these run settings (discount rates, timing);
            the ribbon's when absent.
        effective_date (optional): An Economics output: this effective date, YYYY-MM; the ribbon's
            when absent. A month from 2000-01 to 2040-12, the years the Economics ribbon offers; one
            outside them is refused bad_args. A `datetime.date` is sent as its month.

    Returns:
        output: The output written.
        path: The file written.
        well_count: An Economics output: wells written; absent for a table.
        skipped: {prop_id, reason, message} per well asked for and left out (reason a code, message
            the sentence); empty for a table.
        scenario: An Economics output: the scenario the file was computed with: the call's, else the
            ribbon's when the job started. Always answered for an Economics output and absent for a
            table, as are run_settings, effective_date, forecast_model and calc_mode; price_model
            too unless the call sent prices.
        run_settings: An Economics output: the run settings the file was computed with: the call's,
            else the ribbon's.
        effective_date: An Economics output: the effective date the file was computed with, YYYY-MM:
            the call's, else the ribbon's.
        forecast_model: An Economics output: the forecast model the file was computed with: the
            call's, else the scenario's.
        price_model: An Economics output: the price model the file was computed with: the call's,
            else the scenario's. Absent when the call sent prices.
        prices: An Economics output priced by the call's own deck: the deck as the run read it (by
            start, each start_date the first of its month).
        calc_mode: An Economics output: the calculation mode the file was computed in, net or gross:
            the ribbon's NET / GROSS switch when the job started (a call has no pick of its own for
            it). In gross the net volumes and money are grossed up (WI 100%, NRI the well's NRI/WI
            capped at 100%; a zero-WI interest left as it is).
        expense_model: The expense model every well was run with, when the call named one; absent
            otherwise (each well ran with the one the scenario assigns it).
        tax_model: The tax model every well was run with, when the call named one.
        diff_model: The differential model every well was run with, when the call named one.
        shrink_yield_model: The shrink / yield model every well was run with, when the call named
            one.
        beside_ribbon: An Economics output: whether the file was computed beside the ribbon (the
            call named a pick of its own); absent for a table.

    Example:
        # The Oneline workbook for the shown wells, replacing the file; the result names the
        # scenario, run settings, effective date, models and calc_mode it was computed with. A job.
        app.export(output="oneline", overwrite=True, path="C:/out/oneline.xlsx", wells={"set": "shown"})
        # The Monthly table written whole as CSV. A job.
        app.export(output="monthly", path="C:/out/monthly.csv")
    """

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def __call__(
        self,
        *,
        output: Literal["header", "survey", "monthly", "daily", "interest", "reservoir", "completion", "casing", "perfs", "well_attributes", "oneline", "cashflow", "detail", "financial_model", "forecast", "spacing"],
        path: str,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass | None = None,
        overwrite: bool | None = None,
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
        **common: Unpack[Common],
    ) -> ExportResult:
        """`export`: Write one of the app's files, as the window's own buttons do: an Economics
        output for the wells, or a whole table as Database mode's export buttons write it (read from
        the file as last saved). An Economics output runs a well whose economics are still
        recalculating from its inputs, so a file never mixes old and new numbers and never waits for
        the rest of the field. With a pick of its own (a scenario, a model, a price deck, run
        settings, an effective date) it is computed beside the ribbon, as economics run is: the file
        holds what economics run with the same arguments answers, and the ribbon, the screen and the
        econ cache are untouched.

        Reads: changes nothing in the open database or on screen. Runs as a job: this call waits for
        it (app.job_timeout, app.on_progress); `app.export.start(..)` returns the `Job` instead.

        Arguments:
            output: What to write: oneline, cashflow, detail or financial_model (the Economics
                outputs, for a set of wells), or a table written whole. describe's `exports` lists
                each one's formats and needs.
            wells (optional): An Economics output (oneline, cashflow, detail, financial_model),
                required; a table is written whole and refuses it. Which wells: {"set": "all" |
                "shown" | "selected"} (the well table's, read when the call runs), {"ids": [..]} or
                a bare list of PropID strings.
            path: Where to write: absolute, outside the install folder, the open database's folder
                and the version folders. A path on another computer is taken as a mapped drive
                letter, or as \\\\server\\share on the server the open database is on; any other
                server is bad_args. Its extension is one of the output's formats and picks the
                format: .xlsx for oneline, financial_model and forecast, .pdf for cashflow, .csv for
                detail and spacing, .xlsx or .csv for every other table. A wrong one is bad_args
                with the output's extensions in detail.choices.
            overwrite (optional): Replace a file already at path; without it an existing file is
                bad_args.
            scenario (optional): An Economics output: compute the file beside the ribbon, as
                economics run does: the scenario whose per-well models (expense, capex, diff, tax,
                shrink-yield, interest) the wells run with. The ribbon's when absent. With any pick
                of its own (scenario, forecast_model, price_model, prices, expense_model, tax_model,
                diff_model, shrink_yield_model, run_settings, effective_date) the ribbon, the screen
                and the econ cache are untouched; a table takes none of them (bad_args).
            forecast_model (optional): An Economics output: this forecast model in place of the
                scenario's.
            price_model (optional): An Economics output: this price model in place of the
                scenario's.
            prices (optional): An Economics output: a price deck of the call's own in place of the
                scenario's price model, {start_date (YYYY-MM-DD; one per month), oil ($/bbl, -500 to
                500), gas ($/Mcf, -50 to 50), ngl ($/bbl, -500 to 500)} per segment, as models
                set_price takes them, 1 to 1,200. It prices this call only: no price model is saved
                and nothing in the database changes, so any number of price cases leave no model
                behind. A deck pays $0 before its first start_date, so start the first segment at or
                before the effective date. Not with price_model (bad_args).
            expense_model (optional): An Economics output: this expense model for every well, in
                place of the one the scenario assigns each well (a well's own model too). Nothing is
                saved and no well is reassigned. A name that is no expense model is bad_args with
                the models in detail.choices.
            tax_model (optional): An Economics output: this tax model for every well, as
                expense_model.
            diff_model (optional): An Economics output: this differential model for every well, as
                expense_model.
            shrink_yield_model (optional): An Economics output: this shrink / yield model for every
                well, as expense_model.
            run_settings (optional): An Economics output: these run settings (discount rates,
                timing); the ribbon's when absent.
            effective_date (optional): An Economics output: this effective date, YYYY-MM; the
                ribbon's when absent. A month from 2000-01 to 2040-12, the years the Economics
                ribbon offers; one outside them is refused bad_args. A `datetime.date` is sent as
                its month.

        Returns:
            output: The output written.
            path: The file written.
            well_count: An Economics output: wells written; absent for a table.
            skipped: {prop_id, reason, message} per well asked for and left out (reason a code,
                message the sentence); empty for a table.
            scenario: An Economics output: the scenario the file was computed with: the call's, else
                the ribbon's when the job started. Always answered for an Economics output and
                absent for a table, as are run_settings, effective_date, forecast_model and
                calc_mode; price_model too unless the call sent prices.
            run_settings: An Economics output: the run settings the file was computed with: the
                call's, else the ribbon's.
            effective_date: An Economics output: the effective date the file was computed with,
                YYYY-MM: the call's, else the ribbon's.
            forecast_model: An Economics output: the forecast model the file was computed with: the
                call's, else the scenario's.
            price_model: An Economics output: the price model the file was computed with: the
                call's, else the scenario's. Absent when the call sent prices.
            prices: An Economics output priced by the call's own deck: the deck as the run read it
                (by start, each start_date the first of its month).
            calc_mode: An Economics output: the calculation mode the file was computed in, net or
                gross: the ribbon's NET / GROSS switch when the job started (a call has no pick of
                its own for it). In gross the net volumes and money are grossed up (WI 100%, NRI the
                well's NRI/WI capped at 100%; a zero-WI interest left as it is).
            expense_model: The expense model every well was run with, when the call named one;
                absent otherwise (each well ran with the one the scenario assigns it).
            tax_model: The tax model every well was run with, when the call named one.
            diff_model: The differential model every well was run with, when the call named one.
            shrink_yield_model: The shrink / yield model every well was run with, when the call
                named one.
            beside_ribbon: An Economics output: whether the file was computed beside the ribbon (the
                call named a pick of its own); absent for a table.

        Example:
            # The Oneline workbook for the shown wells, replacing the file; the result names the
            # scenario, run settings, effective date, models and calc_mode it was computed with. A
            # job.
            app.export(output="oneline", overwrite=True, path="C:/out/oneline.xlsx", wells={"set": "shown"})
            # The Monthly table written whole as CSV. A job.
            app.export(output="monthly", path="C:/out/monthly.csv")
        """
        return self.start(
            output=output,
            wells=wells,
            path=path,
            overwrite=overwrite,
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
            **common,
        ).wait(self._app.job_timeout, self._app.on_progress)

    def start(
        self,
        *,
        output: Literal["header", "survey", "monthly", "daily", "interest", "reservoir", "completion", "casing", "perfs", "well_attributes", "oneline", "cashflow", "detail", "financial_model", "forecast", "spacing"],
        path: str,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass | None = None,
        overwrite: bool | None = None,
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
        **common: Unpack[Common],
    ) -> Job[ExportResult]:
        """`export`, started and not waited for: the same call as `app.export(..)`, returned as a
        `Job` at once. `job.wait()` returns what that call returns; `job.status()` and
        `job.cancel()` ask about it and stop it.

        Arguments:
            output: What to write: oneline, cashflow, detail or financial_model (the Economics
                outputs, for a set of wells), or a table written whole. describe's `exports` lists
                each one's formats and needs.
            wells (optional): An Economics output (oneline, cashflow, detail, financial_model),
                required; a table is written whole and refuses it. Which wells: {"set": "all" |
                "shown" | "selected"} (the well table's, read when the call runs), {"ids": [..]} or
                a bare list of PropID strings.
            path: Where to write: absolute, outside the install folder, the open database's folder
                and the version folders. A path on another computer is taken as a mapped drive
                letter, or as \\\\server\\share on the server the open database is on; any other
                server is bad_args. Its extension is one of the output's formats and picks the
                format: .xlsx for oneline, financial_model and forecast, .pdf for cashflow, .csv for
                detail and spacing, .xlsx or .csv for every other table. A wrong one is bad_args
                with the output's extensions in detail.choices.
            overwrite (optional): Replace a file already at path; without it an existing file is
                bad_args.
            scenario (optional): An Economics output: compute the file beside the ribbon, as
                economics run does: the scenario whose per-well models (expense, capex, diff, tax,
                shrink-yield, interest) the wells run with. The ribbon's when absent. With any pick
                of its own (scenario, forecast_model, price_model, prices, expense_model, tax_model,
                diff_model, shrink_yield_model, run_settings, effective_date) the ribbon, the screen
                and the econ cache are untouched; a table takes none of them (bad_args).
            forecast_model (optional): An Economics output: this forecast model in place of the
                scenario's.
            price_model (optional): An Economics output: this price model in place of the
                scenario's.
            prices (optional): An Economics output: a price deck of the call's own in place of the
                scenario's price model, {start_date (YYYY-MM-DD; one per month), oil ($/bbl, -500 to
                500), gas ($/Mcf, -50 to 50), ngl ($/bbl, -500 to 500)} per segment, as models
                set_price takes them, 1 to 1,200. It prices this call only: no price model is saved
                and nothing in the database changes, so any number of price cases leave no model
                behind. A deck pays $0 before its first start_date, so start the first segment at or
                before the effective date. Not with price_model (bad_args).
            expense_model (optional): An Economics output: this expense model for every well, in
                place of the one the scenario assigns each well (a well's own model too). Nothing is
                saved and no well is reassigned. A name that is no expense model is bad_args with
                the models in detail.choices.
            tax_model (optional): An Economics output: this tax model for every well, as
                expense_model.
            diff_model (optional): An Economics output: this differential model for every well, as
                expense_model.
            shrink_yield_model (optional): An Economics output: this shrink / yield model for every
                well, as expense_model.
            run_settings (optional): An Economics output: these run settings (discount rates,
                timing); the ribbon's when absent.
            effective_date (optional): An Economics output: this effective date, YYYY-MM; the
                ribbon's when absent. A month from 2000-01 to 2040-12, the years the Economics
                ribbon offers; one outside them is refused bad_args. A `datetime.date` is sent as
                its month.
        """
        return self._app._start(
            "export",
            {
                "output": output,
                "wells": wells,
                "path": path,
                "overwrite": overwrite,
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
                **common,
            },
            action=None,
        )
