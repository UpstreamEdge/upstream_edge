"""`forecast`: The forecast family: run runs the window's batch auto-forecast with explicit arguments,
get reads saved segments, set writes segments (replacing each well-phase named), copy copies a whole
model to a new name, show points the Forecast screen at a model with others drawn behind it, volumes
answers the monthly volumes the forecasts book.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import datetime
from collections.abc import Sequence
from typing import Literal, Unpack, overload

from ..app import BaseApp, Dataclass
from ..jobs import Job
from ..tables import Table
from ..types import Common, FitWindowInfo, ForecastCopyResult, ForecastGetInlineResult, ForecastGetResult, ForecastRunResult, ForecastSetResult, ForecastShowResult, ForecastVolumesResult, SegmentInput, SegmentRow, WellPickIds, WellPickSet

__all__ = ["Forecast", "ForecastRun"]


class ForecastRun:
    """`forecast run`: Run the batch auto-forecast for the wells on the model with the stated
    window, replace_existing and secondary mode. b_factor_min, b_factor_max and decline_min bound
    the fit as the Auto-Forecast menu's b-Factor and Min Decline do, for all three phases, data
    reads the monthly production alone or with the daily, and cohort_guidance and
    ignore_trailing_zeros are the menu's two switches of those names (both on when absent); a run
    saved with other bounds on another model is a variation to compare: new_model starts that model
    with the wells the run fits, and forecast copy starts one that holds every well's forecast
    first. Undeveloped reserve categories are skipped as the window's batch skips them. A save with
    replace_existing and a cutoff is needs_acknowledge `replace_existing_under_cutoff` first: it
    replaces the model's forecasts with ones fit through that date. A saved run warns
    `monthly_volumes` as set does, naming the wells whose stored monthly volumes run past the start
    of a segment it wrote.

    Reads: changes nothing in the open database or on screen. With save=True: writes to the
    database. Runs as a job: this call waits for it (app.job_timeout, app.on_progress);
    `app.forecast.run.start(..)` returns the `Job` instead.

    Arguments:
        model: The forecast model, by name: one the ribbon's dropdown offers (MAIN always, then
            every model with forecasts); selection's `forecast_model` is the one it shows. run and
            set with new_model name a new model; copy copies from this one; show puts this one on
            the Forecast screen. A new model's name is one line of at most 128 characters (no tab,
            line break or other control character).
        wells: Which wells: {"set": "all" | "shown" | "selected"} (the well table's, read when the
            call runs), {"ids": [..]} or a bare list of PropID strings.
        fit_window (optional): {side: before | from, month: YYYY-MM}; before fits the months before
            the line, from fits the months from it. A well whose production ends before a from month
            is left out (skipped, no_production), never fit on its full history; when that leaves no
            well fit, the run fails with bad_args on fit_window. Absent is the full history, never
            the session's window.
        cutoff (optional): The first day of a month, YYYY-MM-01: fit each well on its production
            before this date (a look-back fit, as the Forecast screen's backtest does). A fit reads
            whole production months, so any other day is bad_args on cutoff. Absent fits the whole
            history: the screen's backtest cutoff plays no part. With cohort guidance on, a fit
            through a cutoff reads the guidance the Forecast screen builds for its backtest cutoff,
            so the screen's cutoff must be this date: any other date is bad_args on cutoff, with the
            screen's date as detail.choices when it has one on the first day of a month. With
            cohort_guidance false any date runs. A `datetime.date` is sent as YYYY-MM-DD.
        replace_existing: true replaces phases that already have a forecast on the model; false fits
            only phases that have none.
        secondary: coupled derives gas and water through fitted ratios; independent fits each phase
            to its own history.
        phases (optional): The phases fit; all three when absent.
        save (optional): Write the forecasts, as the window's save does; economics recalculate.
            false (the default) is a preview: nothing is written and the fitted segments come back
            in the result.
        new_model (optional): model is a new model, started by this run's save and holding only the
            wells it fits; bad_args when it exists, and without save (a preview starts no model).
            Without it, run writes only to a model the dropdown offers.
        b_factor_min (optional): The lowest b-factor a fit may have, 0 to 1.8; the production
            configuration's (0) when absent.
        b_factor_max (optional): The highest b-factor a fit may have, 0 to 1.8 (the auto-forecast's
            ceiling; a type curve's fit goes to 5): b_factor_min itself, which fixes the b-factor,
            or at least 0.1 above it. The production configuration's (1.8) when absent.
        decline_min (optional): The terminal decline of every segment fit, an effective annual
            fraction from 0, below 1 (0.06 is 6%); the production configuration's (0.06) when
            absent. The Auto-Forecast menu offers 0 to 0.20.
        data (optional): The production the fits read, the Auto-Forecast menu's Monthly & Daily and
            Monthlies Only: monthly_and_daily (the production configuration, when absent) weights
            the two evenly where they overlap; monthly reads the monthly production alone, and a
            well with none is skipped with the reason. Daily production alone is not offered: the
            fit would forecast only the gas phase.
        cohort_guidance (optional): The Auto-Forecast menu's Analog Cohort Guidance: true (the
            production configuration, when absent) guides each fit by the well's analog cohort, and
            the run waits until the cohorts are ready (busy while they build; wrong_mode outside
            Modeling while that is queued). false fits each well from its own history alone and
            waits for nothing.
        ignore_trailing_zeros (optional): The Auto-Forecast menu's Ignore Trailing Zeros: true (the
            production configuration, when absent) leaves the months and days of no production at
            the end of a well's history out of the fit; false fits them with the rest.

    Returns:
        model: The model fit.
        saved: True when the run wrote at least one well's forecast to the model. False for a
            preview, and for a save that fit no well (every well is in skipped).
        fit_window: The fit window used; absent for the full history.
        cutoff: As asked (YYYY-MM-DD): every fit read only the production months that start before
            it. Absent when the call named none.
        created: The run started the model (new_model, and saved is true).
        replace_existing: As asked.
        secondary: As asked.
        phases: The phases fit.
        settings: {b_factor_min, b_factor_max, decline_min, cohort_guidance, ignore_trailing_zeros,
            data}: the other settings the fit ran with, each under its argument's name: the call's
            where it sent one and the production configuration's otherwise (send the six back to
            repeat the run). Never the session's menu.
        fitted: Wells with at least one phase fit (and written, on a save).
        skipped: {prop_id, reason, message} per well left out: reason is a code (not_in_database,
            reserve_category, already_forecast, no_production, fit_failed), message the sentence.
        segments: A preview's fitted segments (empty on a save), shaped as forecast get's rows; each
            is of kind decline.

    Example:
        # A preview fit from June 2024 on, nothing written; save: true writes it. A job.
        app.forecast.run(
            fit_window={"month": "2024-06", "side": "from"},
            model="MAIN",
            replace_existing=True,
            secondary="coupled",
            wells=["A1B2C3D4E5F6G7H8"],
        )
    """

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def __call__(
        self,
        *,
        model: str,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        replace_existing: bool,
        secondary: Literal["coupled", "independent"],
        fit_window: FitWindowInfo | Dataclass | None = None,
        cutoff: str | datetime.date | None = None,
        phases: Sequence[Literal["oil", "gas", "water"]] | None = None,
        save: bool | None = None,
        new_model: bool | None = None,
        b_factor_min: float | None = None,
        b_factor_max: float | None = None,
        decline_min: float | None = None,
        data: Literal["monthly_and_daily", "monthly"] | None = None,
        cohort_guidance: bool | None = None,
        ignore_trailing_zeros: bool | None = None,
        **common: Unpack[Common],
    ) -> ForecastRunResult:
        """`forecast run`: Run the batch auto-forecast for the wells on the model with the stated
        window, replace_existing and secondary mode. b_factor_min, b_factor_max and decline_min
        bound the fit as the Auto-Forecast menu's b-Factor and Min Decline do, for all three phases,
        data reads the monthly production alone or with the daily, and cohort_guidance and
        ignore_trailing_zeros are the menu's two switches of those names (both on when absent); a
        run saved with other bounds on another model is a variation to compare: new_model starts
        that model with the wells the run fits, and forecast copy starts one that holds every well's
        forecast first. Undeveloped reserve categories are skipped as the window's batch skips them.
        A save with replace_existing and a cutoff is needs_acknowledge
        `replace_existing_under_cutoff` first: it replaces the model's forecasts with ones fit
        through that date. A saved run warns `monthly_volumes` as set does, naming the wells whose
        stored monthly volumes run past the start of a segment it wrote.

        Reads: changes nothing in the open database or on screen. With save=True: writes to the
        database. Runs as a job: this call waits for it (app.job_timeout, app.on_progress);
        `app.forecast.run.start(..)` returns the `Job` instead.

        Arguments:
            model: The forecast model, by name: one the ribbon's dropdown offers (MAIN always, then
                every model with forecasts); selection's `forecast_model` is the one it shows. run
                and set with new_model name a new model; copy copies from this one; show puts this
                one on the Forecast screen. A new model's name is one line of at most 128 characters
                (no tab, line break or other control character).
            wells: Which wells: {"set": "all" | "shown" | "selected"} (the well table's, read when
                the call runs), {"ids": [..]} or a bare list of PropID strings.
            fit_window (optional): {side: before | from, month: YYYY-MM}; before fits the months
                before the line, from fits the months from it. A well whose production ends before a
                from month is left out (skipped, no_production), never fit on its full history; when
                that leaves no well fit, the run fails with bad_args on fit_window. Absent is the
                full history, never the session's window.
            cutoff (optional): The first day of a month, YYYY-MM-01: fit each well on its production
                before this date (a look-back fit, as the Forecast screen's backtest does). A fit
                reads whole production months, so any other day is bad_args on cutoff. Absent fits
                the whole history: the screen's backtest cutoff plays no part. With cohort guidance
                on, a fit through a cutoff reads the guidance the Forecast screen builds for its
                backtest cutoff, so the screen's cutoff must be this date: any other date is
                bad_args on cutoff, with the screen's date as detail.choices when it has one on the
                first day of a month. With cohort_guidance false any date runs. A `datetime.date` is
                sent as YYYY-MM-DD.
            replace_existing: true replaces phases that already have a forecast on the model; false
                fits only phases that have none.
            secondary: coupled derives gas and water through fitted ratios; independent fits each
                phase to its own history.
            phases (optional): The phases fit; all three when absent.
            save (optional): Write the forecasts, as the window's save does; economics recalculate.
                false (the default) is a preview: nothing is written and the fitted segments come
                back in the result.
            new_model (optional): model is a new model, started by this run's save and holding only
                the wells it fits; bad_args when it exists, and without save (a preview starts no
                model). Without it, run writes only to a model the dropdown offers.
            b_factor_min (optional): The lowest b-factor a fit may have, 0 to 1.8; the production
                configuration's (0) when absent.
            b_factor_max (optional): The highest b-factor a fit may have, 0 to 1.8 (the
                auto-forecast's ceiling; a type curve's fit goes to 5): b_factor_min itself, which
                fixes the b-factor, or at least 0.1 above it. The production configuration's (1.8)
                when absent.
            decline_min (optional): The terminal decline of every segment fit, an effective annual
                fraction from 0, below 1 (0.06 is 6%); the production configuration's (0.06) when
                absent. The Auto-Forecast menu offers 0 to 0.20.
            data (optional): The production the fits read, the Auto-Forecast menu's Monthly & Daily
                and Monthlies Only: monthly_and_daily (the production configuration, when absent)
                weights the two evenly where they overlap; monthly reads the monthly production
                alone, and a well with none is skipped with the reason. Daily production alone is
                not offered: the fit would forecast only the gas phase.
            cohort_guidance (optional): The Auto-Forecast menu's Analog Cohort Guidance: true (the
                production configuration, when absent) guides each fit by the well's analog cohort,
                and the run waits until the cohorts are ready (busy while they build; wrong_mode
                outside Modeling while that is queued). false fits each well from its own history
                alone and waits for nothing.
            ignore_trailing_zeros (optional): The Auto-Forecast menu's Ignore Trailing Zeros: true
                (the production configuration, when absent) leaves the months and days of no
                production at the end of a well's history out of the fit; false fits them with the
                rest.

        Returns:
            model: The model fit.
            saved: True when the run wrote at least one well's forecast to the model. False for a
                preview, and for a save that fit no well (every well is in skipped).
            fit_window: The fit window used; absent for the full history.
            cutoff: As asked (YYYY-MM-DD): every fit read only the production months that start
                before it. Absent when the call named none.
            created: The run started the model (new_model, and saved is true).
            replace_existing: As asked.
            secondary: As asked.
            phases: The phases fit.
            settings: {b_factor_min, b_factor_max, decline_min, cohort_guidance,
                ignore_trailing_zeros, data}: the other settings the fit ran with, each under its
                argument's name: the call's where it sent one and the production configuration's
                otherwise (send the six back to repeat the run). Never the session's menu.
            fitted: Wells with at least one phase fit (and written, on a save).
            skipped: {prop_id, reason, message} per well left out: reason is a code
                (not_in_database, reserve_category, already_forecast, no_production, fit_failed),
                message the sentence.
            segments: A preview's fitted segments (empty on a save), shaped as forecast get's rows;
                each is of kind decline.

        Example:
            # A preview fit from June 2024 on, nothing written; save: true writes it. A job.
            app.forecast.run(
                fit_window={"month": "2024-06", "side": "from"},
                model="MAIN",
                replace_existing=True,
                secondary="coupled",
                wells=["A1B2C3D4E5F6G7H8"],
            )
        """
        return self.start(
            model=model,
            wells=wells,
            fit_window=fit_window,
            cutoff=cutoff,
            replace_existing=replace_existing,
            secondary=secondary,
            phases=phases,
            save=save,
            new_model=new_model,
            b_factor_min=b_factor_min,
            b_factor_max=b_factor_max,
            decline_min=decline_min,
            data=data,
            cohort_guidance=cohort_guidance,
            ignore_trailing_zeros=ignore_trailing_zeros,
            **common,
        ).wait(self._app.job_timeout, self._app.on_progress)

    def start(
        self,
        *,
        model: str,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        replace_existing: bool,
        secondary: Literal["coupled", "independent"],
        fit_window: FitWindowInfo | Dataclass | None = None,
        cutoff: str | datetime.date | None = None,
        phases: Sequence[Literal["oil", "gas", "water"]] | None = None,
        save: bool | None = None,
        new_model: bool | None = None,
        b_factor_min: float | None = None,
        b_factor_max: float | None = None,
        decline_min: float | None = None,
        data: Literal["monthly_and_daily", "monthly"] | None = None,
        cohort_guidance: bool | None = None,
        ignore_trailing_zeros: bool | None = None,
        **common: Unpack[Common],
    ) -> Job[ForecastRunResult]:
        """`forecast run`, started and not waited for: the same call as `app.forecast.run(..)`,
        returned as a `Job` at once. `job.wait()` returns what that call returns; `job.status()` and
        `job.cancel()` ask about it and stop it.

        Arguments:
            model: The forecast model, by name: one the ribbon's dropdown offers (MAIN always, then
                every model with forecasts); selection's `forecast_model` is the one it shows. run
                and set with new_model name a new model; copy copies from this one; show puts this
                one on the Forecast screen. A new model's name is one line of at most 128 characters
                (no tab, line break or other control character).
            wells: Which wells: {"set": "all" | "shown" | "selected"} (the well table's, read when
                the call runs), {"ids": [..]} or a bare list of PropID strings.
            fit_window (optional): {side: before | from, month: YYYY-MM}; before fits the months
                before the line, from fits the months from it. A well whose production ends before a
                from month is left out (skipped, no_production), never fit on its full history; when
                that leaves no well fit, the run fails with bad_args on fit_window. Absent is the
                full history, never the session's window.
            cutoff (optional): The first day of a month, YYYY-MM-01: fit each well on its production
                before this date (a look-back fit, as the Forecast screen's backtest does). A fit
                reads whole production months, so any other day is bad_args on cutoff. Absent fits
                the whole history: the screen's backtest cutoff plays no part. With cohort guidance
                on, a fit through a cutoff reads the guidance the Forecast screen builds for its
                backtest cutoff, so the screen's cutoff must be this date: any other date is
                bad_args on cutoff, with the screen's date as detail.choices when it has one on the
                first day of a month. With cohort_guidance false any date runs. A `datetime.date` is
                sent as YYYY-MM-DD.
            replace_existing: true replaces phases that already have a forecast on the model; false
                fits only phases that have none.
            secondary: coupled derives gas and water through fitted ratios; independent fits each
                phase to its own history.
            phases (optional): The phases fit; all three when absent.
            save (optional): Write the forecasts, as the window's save does; economics recalculate.
                false (the default) is a preview: nothing is written and the fitted segments come
                back in the result.
            new_model (optional): model is a new model, started by this run's save and holding only
                the wells it fits; bad_args when it exists, and without save (a preview starts no
                model). Without it, run writes only to a model the dropdown offers.
            b_factor_min (optional): The lowest b-factor a fit may have, 0 to 1.8; the production
                configuration's (0) when absent.
            b_factor_max (optional): The highest b-factor a fit may have, 0 to 1.8 (the
                auto-forecast's ceiling; a type curve's fit goes to 5): b_factor_min itself, which
                fixes the b-factor, or at least 0.1 above it. The production configuration's (1.8)
                when absent.
            decline_min (optional): The terminal decline of every segment fit, an effective annual
                fraction from 0, below 1 (0.06 is 6%); the production configuration's (0.06) when
                absent. The Auto-Forecast menu offers 0 to 0.20.
            data (optional): The production the fits read, the Auto-Forecast menu's Monthly & Daily
                and Monthlies Only: monthly_and_daily (the production configuration, when absent)
                weights the two evenly where they overlap; monthly reads the monthly production
                alone, and a well with none is skipped with the reason. Daily production alone is
                not offered: the fit would forecast only the gas phase.
            cohort_guidance (optional): The Auto-Forecast menu's Analog Cohort Guidance: true (the
                production configuration, when absent) guides each fit by the well's analog cohort,
                and the run waits until the cohorts are ready (busy while they build; wrong_mode
                outside Modeling while that is queued). false fits each well from its own history
                alone and waits for nothing.
            ignore_trailing_zeros (optional): The Auto-Forecast menu's Ignore Trailing Zeros: true
                (the production configuration, when absent) leaves the months and days of no
                production at the end of a well's history out of the fit; false fits them with the
                rest.
        """
        return self._app._start(
            "forecast",
            {
                "action": "run",
                "model": model,
                "wells": wells,
                "fit_window": fit_window,
                "cutoff": cutoff,
                "replace_existing": replace_existing,
                "secondary": secondary,
                "phases": phases,
                "save": save,
                "new_model": new_model,
                "b_factor_min": b_factor_min,
                "b_factor_max": b_factor_max,
                "decline_min": decline_min,
                "data": data,
                "cohort_guidance": cohort_guidance,
                "ignore_trailing_zeros": ignore_trailing_zeros,
                **common,
            },
            action="run",
        )


class Forecast:
    """`app.forecast`: The forecast family: run runs the window's batch auto-forecast with explicit
    arguments, get reads saved segments, set writes segments (replacing each well-phase named), copy
    copies a whole model to a new name, show points the Forecast screen at a model with others drawn
    behind it, volumes answers the monthly volumes the forecasts book."""

    def __init__(self, app: BaseApp) -> None:
        self._app = app
        self.run = ForecastRun(app)

    @overload
    def get(
        self,
        *,
        model: str,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        phases: Sequence[Literal["oil", "gas", "water"]] | None = None,
        path: None = None,
        overwrite: bool | None = None,
        **common: Unpack[Common],
    ) -> ForecastGetInlineResult: ...

    @overload
    def get(
        self,
        *,
        model: str,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        phases: Sequence[Literal["oil", "gas", "water"]] | None = None,
        path: str,
        overwrite: bool | None = None,
        **common: Unpack[Common],
    ) -> ForecastGetResult: ...

    def get(
        self,
        *,
        model: str,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        phases: Sequence[Literal["oil", "gas", "water"]] | None = None,
        path: str | None = None,
        overwrite: bool | None = None,
        **common: Unpack[Common],
    ) -> ForecastGetInlineResult | ForecastGetResult:
        """`forecast get`: The wells' saved forecasts on the model as one list of rows, every phase
        asked, never assuming one row per phase: the segments, and the stored monthly volumes a
        forecast starts with (kind says which). Inline up to 1,000,000 cells (rows times the file's
        ten columns); path writes the rows to a CSV file at any size.

        Reads: changes nothing in the open database or on screen.

        Arguments:
            model: The forecast model, by name: one the ribbon's dropdown offers (MAIN always, then
                every model with forecasts); selection's `forecast_model` is the one it shows. run
                and set with new_model name a new model; copy copies from this one; show puts this
                one on the Forecast screen. A new model's name is one line of at most 128 characters
                (no tab, line break or other control character).
            wells: Which wells: {"set": "all" | "shown" | "selected"} (the well table's, read when
                the call runs), {"ids": [..]} or a bare list of PropID strings.
            phases (optional): The phases read; all three when absent.
            path (optional): Write the rows to this CSV file instead of answering them: absolute,
                ending in .csv, outside the install folder, the open database's folder and the
                version folders; the same columns the inline rows carry, one header line. A path on
                another computer is taken as a mapped drive letter, or as \\\\server\\share on the
                server the open database is on; any other server is bad_args. Answered inline up to
                1,000,000 cells, the rows times the columns (describe's inline_cells_max); past that
                the call is bad_args on path until it names one. Never a cut list.
            overwrite (optional): Replace a file already at path; without it an existing file is
                bad_args.

        Returns:
            model: The model read.
            segments: The forecasts' rows: {prop_id, phase, start (YYYY-MM-DD), kind, rate_init (per
                day), decline_init, b_factor, decline_min (effective annual fractions), type_curve,
                monthly_volumes}, by well, phase and start; a phase may have several. kind says what
                a row is. decline: the four Arps numbers. type_curve: type_curve names the curve and
                the four numbers are null. monthly_volumes: stored monthly volumes (a saved Spatial
                Forecasting run writes them), one volume per calendar month from start in
                monthly_volumes (bbl, or Mcf for gas), the other fields null; they are used as they
                are for the months they cover and the segments carry on after them; set never writes
                or clears them. Absent when they were written to path.
            count: How many rows: answered, or written to path.
            path: The CSV file written, when the call named one; monthly_volumes is a JSON array in
                its cell.
            fields: The file's column names in its order, answered when the call named a path:
                prop_id, phase, start, kind, rate_init, decline_init, b_factor, decline_min,
                type_curve, monthly_volumes (a segment's keys). Absent inline, where each row is an
                object.
            field_types: What each of the file's columns holds, one per field, answered with fields:
                string, number or date (a string, YYYY-MM-DD), any cell empty for null.
                monthly_volumes is a string holding a JSON array. Read the file's columns by these
                types, and keep a string column text (a prop_id made of digits is not a number).
            missing: Ids not in the open database.
            without_forecast: Wells with no row on the model for the phases asked.

        Example:
            # A well's saved oil segments on MAIN.
            app.forecast.get(model="MAIN", phases=["oil"], wells=["A1B2C3D4E5F6G7H8"])
        """
        result = self._app._invoke(
            "forecast",
            {
                "action": "get",
                "model": model,
                "wells": wells,
                "phases": phases,
                "path": path,
                "overwrite": overwrite,
                **common,
            },
            action="get",
        )
        return result

    def set(
        self,
        *,
        model: str,
        segments: Sequence[SegmentInput | SegmentRow | Dataclass],
        new_model: bool | None = None,
        **common: Unpack[Common],
    ) -> ForecastSetResult:
        """`forecast set`: Write the segments to the model, replacing every (well, phase) they name
        (delete, then write; nothing merged), as the window's save does: the change history records
        it and economics recalculate. done means written. Values are stored at the database's
        precision (rates and b to 0.01). Stored monthly volumes on the model stay as they are
        (forecast get lists them as rows of kind monthly_volumes) and are used for the months they
        cover: a segment that starts after them carries the forecast on, and one that starts before
        they end has no effect until they do, for which the reply warns `monthly_volumes` naming the
        wells. An undeveloped well's forecasts start on its first production date, every model and
        phase, and Obsidian keeps the two together: this write moves the well's first production
        date to the earliest segment start the well now has on any model, as the window's save does,
        and the next time the database is opened every model and phase of the well is moved to start
        on that date. So a phase cannot be left to start later than the well's first production, and
        a new start on one model moves the well. To move a well's dates, forecasts and capex
        together, send schedule shift or schedule set instead. One call carries at most 10,000
        segments (describe's forecast_segments_max; more is bad_args on segments); a larger write
        goes in several calls, each naming whole wells, since a call replaces only the (well, phase)
        pairs it names.

        Writes to the database.

        Arguments:
            model: The forecast model, by name: one the ribbon's dropdown offers (MAIN always, then
                every model with forecasts); selection's `forecast_model` is the one it shows. run
                and set with new_model name a new model; copy copies from this one; show puts this
                one on the Forecast screen. A new model's name is one line of at most 128 characters
                (no tab, line break or other control character).
            segments: {prop_id, phase, start (YYYY-MM-DD), rate_init (per day, 0 to 10,000,000),
                decline_init, b_factor (0 to 5), decline_min (effective annual fractions below 1;
                both negative and equal with b_factor 0 for an incline, down to -100, the Forecast
                editor's -10,000%), type_curve (null or absent)} per segment, as forecast get
                answers a decline row (kind may be sent as decline; a type_curve or monthly_volumes
                row is refused, so leave those out). Every (well, phase) named is REPLACED: its
                segments on the model are deleted and these written. Phases not named are untouched;
                nothing is merged, so a caller who wants to keep segments sends them too.
            new_model (optional): model is a new model, started empty as the Forecast Models
                window's Create Model does without Copy; bad_args when it exists. Without it, set
                writes only to a model the dropdown offers.

        Returns:
            model: The model written.
            created: The call started the model (new_model).
            written: The wells written (PropID strings), in the order first named.
            well_phase_count: The (well, phase) pairs replaced.
            segment_count: The segments written.

        Example:
            # Replace a well's oil forecast on MAIN with one segment: 412.5 bbl/d, 65% initial and
            # 6% terminal effective annual decline.
            app.forecast.set(
                model="MAIN",
                segments=[{"b_factor": 1.1, "decline_init": 0.65, "decline_min": 0.06, "phase": "oil", "prop_id": "A1B2C3D4E5F6G7H8", "rate_init": 412.5, "start": "2026-01-01"}],
            )
        """
        result = self._app._invoke(
            "forecast",
            {
                "action": "set",
                "model": model,
                "segments": segments,
                "new_model": new_model,
                **common,
            },
            action="set",
        )
        return result

    def copy(
        self,
        *,
        model: str,
        to_model: str,
        **common: Unpack[Common],
    ) -> ForecastCopyResult:
        """`forecast copy`: Copy every segment and the stored monthly volumes of the model to a new
        model, as the Forecast Models window's Create Model with Copy does; the ribbon stays on the
        model it shows. done means written.

        Writes to the database.

        Arguments:
            model: The forecast model, by name: one the ribbon's dropdown offers (MAIN always, then
                every model with forecasts); selection's `forecast_model` is the one it shows. run
                and set with new_model name a new model; copy copies from this one; show puts this
                one on the Forecast screen. A new model's name is one line of at most 128 characters
                (no tab, line break or other control character).
            to_model: The new model's name; bad_args when a model of that name exists. copy never
                writes into an existing model. A new name is one line of at most 128 characters (no
                tab, line break or other control character).

        Returns:
            model: The model copied from.
            to_model: The new model.
            segment_count: Segments copied; stored monthly volumes come along and are not counted.

        Example:
            # Copy MAIN to a new model before writing to it.
            app.forecast.copy(model="MAIN", to_model="MAIN before script")
        """
        result = self._app._invoke("forecast", {"action": "copy", "model": model, "to_model": to_model, **common}, action="copy")
        return result

    def volumes(
        self,
        *,
        model: str,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        phases: Sequence[Literal["oil", "gas", "water"]] | None = None,
        from_month: str | datetime.date | None = None,
        to_month: str | datetime.date | None = None,
        path: str | None = None,
        overwrite: bool | None = None,
        **common: Unpack[Common],
    ) -> Table[ForecastVolumesResult]:
        """`forecast volumes`: The wells' forecast on the model as monthly volumes: gross (8/8),
        calendar months, gas unshrunk, by the engine's daily curve exactly as the economics run
        books it (segments stitched on their exact days, build-up ramps, type curves scaled by
        lateral length, stored monthly volumes as booked), with no effective date, history or
        economic limit. A run books stored production, not the forecast, for a month on or after its
        effective date that has it, and this answers 0 before the forecast starts. Not the Forecast
        plot's monthly rate series. At most 200 wells per call (computed in the call, not a job;
        bad_args on wells past it, so narrow the call); inline up to 1,000,000 cells (rows times
        columns), path writes them to a CSV file.

        Reads: changes nothing in the open database or on screen. In this client, a table past the
        inline cap (describe's inline_cells_max, rows times columns) with no path is not refused:
        the client has the app write it to a file in the temp folder, reads it back as rows and
        deletes the file. Name a path to keep the file.

        Arguments:
            model: The forecast model, by name: one the ribbon's dropdown offers (MAIN always, then
                every model with forecasts); selection's `forecast_model` is the one it shows. run
                and set with new_model name a new model; copy copies from this one; show puts this
                one on the Forecast screen. A new model's name is one line of at most 128 characters
                (no tab, line break or other control character).
            wells: Which wells: {"set": "all" | "shown" | "selected"} (the well table's, read when
                the call runs), {"ids": [..]} or a bare list of PropID strings.
            phases (optional): The phases answered, a column each; all three when absent.
            from_month (optional): The first month answered, YYYY-MM; each well's first forecast
                month when absent (a well's rows never start before it). A `datetime.date` is sent
                as its month.
            to_month (optional): The last month answered, YYYY-MM, on or after from_month; each
                well's last forecast month (the curve's 50 years, at most 601 calendar months) when
                absent. A `datetime.date` is sent as its month.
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
            model: The model read.
            fields: The column names: prop_id, month (YYYY-MM), then one per phase asked:
                gross_oil_bbl, gross_gas_mcf, gross_water_bbl (run_cashflow's names). Gross (8/8)
                calendar-month volumes, gas at the wellhead (unshrunk), the first month partial when
                the forecast starts inside it, stored monthly volumes as booked. These are the
                volumes the economics run books before its economic limit (the engine's daily curve
                summed by calendar month), not the Forecast plot's monthly rate series.
            field_types: What each column's cells hold, one per field in the fields' order: string,
                number, boolean, date (a string, YYYY-MM-DD), month (a string, YYYY-MM) or datetime
                (a string, RFC 3339). Any cell may be null. A CSV file written for a path (where the
                call takes one) carries no types: each cell there is the text of the inline cell (a
                number as JSON writes it, true or false, an empty field for null), so read the
                file's columns by these types, and keep a string column text (a prop_id or an api
                made of digits is not a number).
            rows: One row per well and month, each an array aligned with fields: wells in the order
                asked, months from the well's first forecast month (or from_month) to its last (the
                50-year curve's end, or to_month). A cell is null where the well has no forecast for
                the phase on the model, 0 in a month outside the phase's curve. Absent when written
                to path.
            count: How many rows: answered, or written to path.
            path: The CSV file written, when the call named one.
            missing: Ids not in the open database.
            without_forecast: Wells with no forecast on the model (neither a segment nor stored
                monthly volumes) for any phase asked; they have no rows.

        Example:
            # A well's monthly oil and gas volumes on MAIN for 2027 through 2031: gross, calendar
            # months, gas unshrunk, as the economics run books them before its economic limit.
            app.forecast.volumes(
                from_month="2027-01",
                model="MAIN",
                phases=["oil", "gas"],
                to_month="2031-12",
                wells=["A1B2C3D4E5F6G7H8"],
            )
        """
        result = self._app._invoke(
            "forecast",
            {
                "action": "volumes",
                "model": model,
                "wells": wells,
                "phases": phases,
                "from_month": from_month,
                "to_month": to_month,
                "path": path,
                "overwrite": overwrite,
                **common,
            },
            action="volumes",
            spill=True,
        )
        return Table(result)

    def show(
        self,
        *,
        model: str,
        background_models: Sequence[str] | None = None,
        **common: Unpack[Common],
    ) -> ForecastShowResult:
        """`forecast show`: Point the Forecast screen at the model, as picking it in the ribbon's
        Model dropdown does, and set the models drawn muted behind it, as the Forecast Models
        window's Background list does: the plot, the forecast inputs and the well table's forecast
        columns follow for the wells selected. To compare forecast variations on screen, select a
        well (wells select), then show one model with the others in background_models: with one well
        selected each background model is a muted line per phase labeled with its name, with several
        selected it is their summed line. Writes nothing. done means the screen's model and list are
        set; the plot redraws on the next frames, so a screenshot taken after it shows them.

        Changes at most what the window shows; nothing in the open database.

        Arguments:
            model: The forecast model, by name: one the ribbon's dropdown offers (MAIN always, then
                every model with forecasts); selection's `forecast_model` is the one it shows. run
                and set with new_model name a new model; copy copies from this one; show puts this
                one on the Forecast screen. A new model's name is one line of at most 128 characters
                (no tab, line break or other control character).
            background_models (optional): The forecast models drawn muted behind model, in this
                order: the Forecast Models window's Background list. Absent leaves the list as it
                is; [] clears it. Each is a model the ribbon's dropdown offers, named once; model
                itself may be among them (it draws as the current model). The list is the session's
                and is not saved with the database.

        Returns:
            model: The model the Forecast screen shows after the call: selection's forecast_model.
            background_models: The models drawn muted behind it after the call, in order; empty when
                there are none.
            changed: Whether the call moved the model or the list; false when the screen already
                showed both.

        Example:
            # The Forecast screen on LOW B, with MAIN and HIGH B drawn muted behind it for the wells
            # selected.
            app.forecast.show(background_models=["MAIN", "HIGH B"], model="LOW B")
        """
        result = self._app._invoke(
            "forecast",
            {
                "action": "show",
                "model": model,
                "background_models": background_models,
                **common,
            },
            action="show",
        )
        return result
