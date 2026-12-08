"""`type_curves`: The type curve family: run fits a curve from analog wells at a percentile (the Type
Curve screen's PXX and auto-fit) and, with save, writes it (the screen's Save); apply writes a saved
curve onto wells as their forecast on a model (the Load Type Curve popup); get reads saved curves.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import datetime
from collections.abc import Sequence
from typing import Literal, Unpack

from ..app import BaseApp, Dataclass
from ..jobs import Job
from ..types import Common, NormalizeLateralLengthFt, TypeCurveApplyResult, TypeCurveGetResult, TypeCurveRunResult, WellPickIds, WellPickSet

__all__ = ["TypeCurves", "TypeCurvesRun"]


class TypeCurvesRun:
    """`type_curves run`: Fit a type curve per phase from the analogs, as the Type Curve screen
    does: each analog's monthly rates from its first producing month (normalized, cut at cutoff,
    extended by forecasts_from), the percentile month by month, and the auto-fit's search over
    bridge, initial decline and b. It runs as a job; done answers the curves, saved or not. With
    save each phase is written with its stamp (fit auto at pxx, saved by the signed-in user), all
    phases or none; a database that refuses the write fails the job write_failed. A phase needs
    three analogs that produced it. Fewer than three analogs is bad_args at the call, and a run that
    can fit none of the phases asked fails the job bad_args with phases_skipped.

    Reads: changes nothing in the open database or on screen. With save=True: writes to the
    database. Runs as a job: this call waits for it (app.job_timeout, app.on_progress);
    `app.type_curves.run.start(..)` returns the `Job` instead.

    Arguments:
        name: The curve's name (no spaces at either end): the name it is saved under with save. A
            name that differs from a saved curve's only by letter case is that curve. A new name is
            one line of at most 128 characters (no tab, line break or other control character).
        wells: The analog wells, at most 10,000: {"set": "all" | "shown" | "selected"}, {"ids":
            [..]} or a bare list of PropID strings.
        phases (optional): The phases fit; all three when absent (a phase fewer than three analogs
            produced is skipped).
        normalization: "none", or {"lateral_length_ft": 10000} to scale each analog's rates to that
            lateral length, 100 to 100,000 ft (an analog without a lateral length is skipped, as the
            screen deselects it).
        pxx: The percentile of the analogs' rates the curve is fit to, a whole number 0 to 100 (50
            is P50; a higher number is a lower curve, the screen's PXX slider).
        forecasts_from (optional): A forecast model whose forecasts extend each analog past its
            history (the screen's Show Forecasts); history only when absent. An analog with no
            history of a phase reads its whole forecast from month 0, so an undeveloped well named
            is an analog by its forecast. The forecasts are not cut at cutoff.
        cutoff (optional): YYYY-MM-DD: read each analog's production months that start before this
            date (a look-back curve; a day inside a month keeps that month). The whole history when
            absent; the session's backtest cutoff plays no part. A `datetime.date` is sent as
            YYYY-MM-DD.
        b_factor_min (optional): The lowest b-factor the fit tries, 0 to 5; the production
            configuration's (0) when absent.
        b_factor_max (optional): The highest b-factor the fit tries, 0 to 5, not below b_factor_min;
            the production configuration's (1.8) when absent.
        decline_min (optional): The terminal decline, an effective annual fraction from 0, below 1
            (0.06 is 6%); the production configuration's (0.06) when absent.
        save (optional): true saves each phase fit, as the screen's Save does (wells that already
            use a curve of the name read the new one). false (the default) is a preview: nothing is
            written.
        replace_existing (optional): With save: true replaces the saved phases of a curve of the
            same name; without it a name already saved for a phase asked is bad_args on name. A
            saved phase the run does not fit is kept either way (phases_kept), so the phases of one
            name can hold different normalizations and percentiles; each row of curves says its own.

    Returns:
        name: The curve's name.
        saved: Whether a phase was written: false for a preview, and for a save that fit no phase.
        pxx: As asked.
        normalization: As asked: "none" or {lateral_length_ft}.
        forecasts_from: As asked; absent for history only.
        cutoff: As asked (YYYY-MM-DD): the production months that start before it were read. Absent
            when the call named none.
        settings: {b_factor_min, b_factor_max, decline_min}: the call's bounds over the production
            configuration, never the session's menu.
        analogs: The analog wells used (PropID strings), in the order named: the wells with a rate
            of a phase fit.
        skipped: {prop_id, reason, message} per well named and left out: reason is a code
            (not_in_database, no_lateral_length, no_production), message the sentence.
        curves: {name, phase, normalization, rate_start, build_up_months, rate_init, bridge_months,
            decline_bridge, decline_init, b_factor, decline_min, analog_apis, fit {pxx, kind: auto |
            custom, forecasts_from?} or null, saved_by, saved_at}; rates per day at the
            normalization's lateral length, declines effective annual fractions (a forecast
            segment's names). normalization is "none" or {lateral_length_ft}. rate_start and
            decline_bridge are the stored numbers and play no part when build_up_months or
            bridge_months is 0. analog_apis leaves out an analog without an API number. saved_by and
            saved_at are null in a preview and where the file does not record them.
        fits: {phase, month_count, first_month_analog_count, fit_error} per phase fit: the months in
            the percentile series, the analogs with a rate in its first month, the fit's weighted
            miss (compares fits of one series only).
        phases_skipped: {phase, reason, message} per phase asked and not fit: reason is a code
            (too_few_analogs: fewer than three analogs produced it; history_too_short: their history
            is too short to fit; fit_failed: the fit found no curve), message the sentence.
        phases_kept: Phases a curve of this name already had saved that the run did not fit: a save
            leaves them as they were.
        refreshed: On a save: wells whose forecasts already used a curve of this name and now read
            the new one.

    Example:
        # Fit a P50 type curve from three analogs normalized to 10,000 ft, their MAIN forecasts
        # extending their history, and save it (without save: a preview). A job.
        app.type_curves.run(
            forecasts_from="MAIN",
            name="ACREAGE P50",
            normalization={"lateral_length_ft": 10000},
            pxx=50,
            save=True,
            wells=["A1B2C3D4E5F6G7H8", "B2C3D4E5F6G7H8I9", "C3D4E5F6G7H8I9J0"],
        )
    """

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def __call__(
        self,
        *,
        name: str,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        normalization: Literal["none"] | NormalizeLateralLengthFt | Dataclass,
        pxx: int,
        phases: Sequence[Literal["oil", "gas", "water"]] | None = None,
        forecasts_from: str | None = None,
        cutoff: str | datetime.date | None = None,
        b_factor_min: float | None = None,
        b_factor_max: float | None = None,
        decline_min: float | None = None,
        save: bool | None = None,
        replace_existing: bool | None = None,
        **common: Unpack[Common],
    ) -> TypeCurveRunResult:
        """`type_curves run`: Fit a type curve per phase from the analogs, as the Type Curve screen
        does: each analog's monthly rates from its first producing month (normalized, cut at cutoff,
        extended by forecasts_from), the percentile month by month, and the auto-fit's search over
        bridge, initial decline and b. It runs as a job; done answers the curves, saved or not. With
        save each phase is written with its stamp (fit auto at pxx, saved by the signed-in user),
        all phases or none; a database that refuses the write fails the job write_failed. A phase
        needs three analogs that produced it. Fewer than three analogs is bad_args at the call, and
        a run that can fit none of the phases asked fails the job bad_args with phases_skipped.

        Reads: changes nothing in the open database or on screen. With save=True: writes to the
        database. Runs as a job: this call waits for it (app.job_timeout, app.on_progress);
        `app.type_curves.run.start(..)` returns the `Job` instead.

        Arguments:
            name: The curve's name (no spaces at either end): the name it is saved under with save.
                A name that differs from a saved curve's only by letter case is that curve. A new
                name is one line of at most 128 characters (no tab, line break or other control
                character).
            wells: The analog wells, at most 10,000: {"set": "all" | "shown" | "selected"}, {"ids":
                [..]} or a bare list of PropID strings.
            phases (optional): The phases fit; all three when absent (a phase fewer than three
                analogs produced is skipped).
            normalization: "none", or {"lateral_length_ft": 10000} to scale each analog's rates to
                that lateral length, 100 to 100,000 ft (an analog without a lateral length is
                skipped, as the screen deselects it).
            pxx: The percentile of the analogs' rates the curve is fit to, a whole number 0 to 100
                (50 is P50; a higher number is a lower curve, the screen's PXX slider).
            forecasts_from (optional): A forecast model whose forecasts extend each analog past its
                history (the screen's Show Forecasts); history only when absent. An analog with no
                history of a phase reads its whole forecast from month 0, so an undeveloped well
                named is an analog by its forecast. The forecasts are not cut at cutoff.
            cutoff (optional): YYYY-MM-DD: read each analog's production months that start before
                this date (a look-back curve; a day inside a month keeps that month). The whole
                history when absent; the session's backtest cutoff plays no part. A `datetime.date`
                is sent as YYYY-MM-DD.
            b_factor_min (optional): The lowest b-factor the fit tries, 0 to 5; the production
                configuration's (0) when absent.
            b_factor_max (optional): The highest b-factor the fit tries, 0 to 5, not below
                b_factor_min; the production configuration's (1.8) when absent.
            decline_min (optional): The terminal decline, an effective annual fraction from 0, below
                1 (0.06 is 6%); the production configuration's (0.06) when absent.
            save (optional): true saves each phase fit, as the screen's Save does (wells that
                already use a curve of the name read the new one). false (the default) is a preview:
                nothing is written.
            replace_existing (optional): With save: true replaces the saved phases of a curve of the
                same name; without it a name already saved for a phase asked is bad_args on name. A
                saved phase the run does not fit is kept either way (phases_kept), so the phases of
                one name can hold different normalizations and percentiles; each row of curves says
                its own.

        Returns:
            name: The curve's name.
            saved: Whether a phase was written: false for a preview, and for a save that fit no
                phase.
            pxx: As asked.
            normalization: As asked: "none" or {lateral_length_ft}.
            forecasts_from: As asked; absent for history only.
            cutoff: As asked (YYYY-MM-DD): the production months that start before it were read.
                Absent when the call named none.
            settings: {b_factor_min, b_factor_max, decline_min}: the call's bounds over the
                production configuration, never the session's menu.
            analogs: The analog wells used (PropID strings), in the order named: the wells with a
                rate of a phase fit.
            skipped: {prop_id, reason, message} per well named and left out: reason is a code
                (not_in_database, no_lateral_length, no_production), message the sentence.
            curves: {name, phase, normalization, rate_start, build_up_months, rate_init,
                bridge_months, decline_bridge, decline_init, b_factor, decline_min, analog_apis, fit
                {pxx, kind: auto | custom, forecasts_from?} or null, saved_by, saved_at}; rates per
                day at the normalization's lateral length, declines effective annual fractions (a
                forecast segment's names). normalization is "none" or {lateral_length_ft}.
                rate_start and decline_bridge are the stored numbers and play no part when
                build_up_months or bridge_months is 0. analog_apis leaves out an analog without an
                API number. saved_by and saved_at are null in a preview and where the file does not
                record them.
            fits: {phase, month_count, first_month_analog_count, fit_error} per phase fit: the
                months in the percentile series, the analogs with a rate in its first month, the
                fit's weighted miss (compares fits of one series only).
            phases_skipped: {phase, reason, message} per phase asked and not fit: reason is a code
                (too_few_analogs: fewer than three analogs produced it; history_too_short: their
                history is too short to fit; fit_failed: the fit found no curve), message the
                sentence.
            phases_kept: Phases a curve of this name already had saved that the run did not fit: a
                save leaves them as they were.
            refreshed: On a save: wells whose forecasts already used a curve of this name and now
                read the new one.

        Example:
            # Fit a P50 type curve from three analogs normalized to 10,000 ft, their MAIN forecasts
            # extending their history, and save it (without save: a preview). A job.
            app.type_curves.run(
                forecasts_from="MAIN",
                name="ACREAGE P50",
                normalization={"lateral_length_ft": 10000},
                pxx=50,
                save=True,
                wells=["A1B2C3D4E5F6G7H8", "B2C3D4E5F6G7H8I9", "C3D4E5F6G7H8I9J0"],
            )
        """
        return self.start(
            name=name,
            wells=wells,
            phases=phases,
            normalization=normalization,
            pxx=pxx,
            forecasts_from=forecasts_from,
            cutoff=cutoff,
            b_factor_min=b_factor_min,
            b_factor_max=b_factor_max,
            decline_min=decline_min,
            save=save,
            replace_existing=replace_existing,
            **common,
        ).wait(self._app.job_timeout, self._app.on_progress)

    def start(
        self,
        *,
        name: str,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        normalization: Literal["none"] | NormalizeLateralLengthFt | Dataclass,
        pxx: int,
        phases: Sequence[Literal["oil", "gas", "water"]] | None = None,
        forecasts_from: str | None = None,
        cutoff: str | datetime.date | None = None,
        b_factor_min: float | None = None,
        b_factor_max: float | None = None,
        decline_min: float | None = None,
        save: bool | None = None,
        replace_existing: bool | None = None,
        **common: Unpack[Common],
    ) -> Job[TypeCurveRunResult]:
        """`type_curves run`, started and not waited for: the same call as
        `app.type_curves.run(..)`, returned as a `Job` at once. `job.wait()` returns what that call
        returns; `job.status()` and `job.cancel()` ask about it and stop it.

        Arguments:
            name: The curve's name (no spaces at either end): the name it is saved under with save.
                A name that differs from a saved curve's only by letter case is that curve. A new
                name is one line of at most 128 characters (no tab, line break or other control
                character).
            wells: The analog wells, at most 10,000: {"set": "all" | "shown" | "selected"}, {"ids":
                [..]} or a bare list of PropID strings.
            phases (optional): The phases fit; all three when absent (a phase fewer than three
                analogs produced is skipped).
            normalization: "none", or {"lateral_length_ft": 10000} to scale each analog's rates to
                that lateral length, 100 to 100,000 ft (an analog without a lateral length is
                skipped, as the screen deselects it).
            pxx: The percentile of the analogs' rates the curve is fit to, a whole number 0 to 100
                (50 is P50; a higher number is a lower curve, the screen's PXX slider).
            forecasts_from (optional): A forecast model whose forecasts extend each analog past its
                history (the screen's Show Forecasts); history only when absent. An analog with no
                history of a phase reads its whole forecast from month 0, so an undeveloped well
                named is an analog by its forecast. The forecasts are not cut at cutoff.
            cutoff (optional): YYYY-MM-DD: read each analog's production months that start before
                this date (a look-back curve; a day inside a month keeps that month). The whole
                history when absent; the session's backtest cutoff plays no part. A `datetime.date`
                is sent as YYYY-MM-DD.
            b_factor_min (optional): The lowest b-factor the fit tries, 0 to 5; the production
                configuration's (0) when absent.
            b_factor_max (optional): The highest b-factor the fit tries, 0 to 5, not below
                b_factor_min; the production configuration's (1.8) when absent.
            decline_min (optional): The terminal decline, an effective annual fraction from 0, below
                1 (0.06 is 6%); the production configuration's (0.06) when absent.
            save (optional): true saves each phase fit, as the screen's Save does (wells that
                already use a curve of the name read the new one). false (the default) is a preview:
                nothing is written.
            replace_existing (optional): With save: true replaces the saved phases of a curve of the
                same name; without it a name already saved for a phase asked is bad_args on name. A
                saved phase the run does not fit is kept either way (phases_kept), so the phases of
                one name can hold different normalizations and percentiles; each row of curves says
                its own.
        """
        return self._app._start(
            "type_curves",
            {
                "action": "run",
                "name": name,
                "wells": wells,
                "phases": phases,
                "normalization": normalization,
                "pxx": pxx,
                "forecasts_from": forecasts_from,
                "cutoff": cutoff,
                "b_factor_min": b_factor_min,
                "b_factor_max": b_factor_max,
                "decline_min": decline_min,
                "save": save,
                "replace_existing": replace_existing,
                **common,
            },
            action="run",
        )


class TypeCurves:
    """`app.type_curves`: The type curve family: run fits a curve from analog wells at a percentile
    (the Type Curve screen's PXX and auto-fit) and, with save, writes it (the screen's Save); apply
    writes a saved curve onto wells as their forecast on a model (the Load Type Curve popup); get
    reads saved curves."""

    def __init__(self, app: BaseApp) -> None:
        self._app = app
        self.run = TypeCurvesRun(app)

    def apply(
        self,
        *,
        name: str,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        forecast_model: str,
        phases: Sequence[Literal["oil", "gas", "water"]] | None = None,
        new_model: bool | None = None,
        **common: Unpack[Common],
    ) -> TypeCurveApplyResult:
        """`type_curves apply`: Write a saved curve onto the wells as their forecast on the model,
        per phase, as the Load Type Curve popup does: each (well, phase) is replaced by one segment
        naming the curve (every fitted segment the phase had is replaced), starting at the well's
        first production date (else the phase's existing start on the model, else another phase's
        earliest start on it, else completion + 30 days, spud + 90 days or today). For an
        undeveloped well the load also sets its first production date to that start and moves its
        other forecasts' starts with it, every phase and model, as the popup does: an undeveloped
        well's forecasts all start on its first production date. To move that date afterward, with
        the well's spud, completion and capex, send schedule shift or schedule set. Stored monthly
        volumes the well has on the model stay in front of the curve (forecast get's rows of kind
        monthly_volumes; the reply warns monthly_volumes and names the wells). Economics
        recalculate. done means written; a write the database refuses part way is write_failed with
        detail.written and detail.phases, the wells and phases whose rows are on the file.

        Writes to the database.

        Arguments:
            name: The saved curve to write, by its saved name, letter case and spaces around it
                aside (type_curves get lists them).
            wells: {"set": "all" | "shown" | "selected"}, {"ids": [..]} or a bare list of PropID
                strings. The wells times the phases applied are at most 10,000 a call (describe's
                forecast_segments_max; more is bad_args on wells): apply to a larger field in
                several calls.
            phases (optional): The phases applied; every phase the curve has when absent (a phase
                listed that the curve lacks is bad_args).
            forecast_model: The forecast model written, one the ribbon's dropdown offers, or a new
                one with new_model.
            new_model (optional): forecast_model is a new model, started by this write; bad_args
                when it exists.

        Returns:
            name: The curve written.
            forecast_model: The forecast model written.
            created: The call started the forecast model (new_model).
            phases: The phases written.
            written: The wells written (PropID strings), in the order named: each has every phase of
                phases.
            unscaled: Wells a normalized curve was written onto at its base rates, for lack of a
                lateral length; they scale once one is entered.
            missing: Ids not in the open database.

        Example:
            # Write the saved curve onto a well as its forecast on a new model.
            app.type_curves.apply(
                forecast_model="TC P50",
                name="ACREAGE P50",
                new_model=True,
                wells=["C3D4E5F6G7H8I9J0"],
            )
        """
        result = self._app._invoke(
            "type_curves",
            {
                "action": "apply",
                "name": name,
                "wells": wells,
                "phases": phases,
                "forecast_model": forecast_model,
                "new_model": new_model,
                **common,
            },
            action="apply",
        )
        return result

    def get(
        self,
        *,
        name: str | None = None,
        phases: Sequence[Literal["oil", "gas", "water"]] | None = None,
        **common: Unpack[Common],
    ) -> TypeCurveGetResult:
        """`type_curves get`: The saved curves: every curve, or the one named, each phase asked.

        Reads: changes nothing in the open database or on screen.

        Arguments:
            name (optional): Only this curve, by its saved name (letter case and spaces around it
                aside); every curve when absent.
            phases (optional): The phases read; all three when absent.

        Returns:
            curves: {name, phase, normalization, rate_start, build_up_months, rate_init,
                bridge_months, decline_bridge, decline_init, b_factor, decline_min, analog_apis, fit
                {pxx, kind: auto | custom, forecasts_from?} or null, saved_by, saved_at}; rates per
                day at the normalization's lateral length, declines effective annual fractions (a
                forecast segment's names). normalization is "none" or {lateral_length_ft}.
                rate_start and decline_bridge are the stored numbers and play no part when
                build_up_months or bridge_months is 0. analog_apis leaves out an analog without an
                API number. saved_by and saved_at are null in a preview and where the file does not
                record them.

        Example:
            # A saved type curve's parameters per phase.
            app.type_curves.get(name="ACREAGE P50")
        """
        result = self._app._invoke("type_curves", {"action": "get", "name": name, "phases": phases, **common}, action="get")
        return result
