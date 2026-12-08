"""`schedule`: An undeveloped well's schedule: its spud, completion and first production dates and
everything dated from them. That is every forecast model's segments and stored monthly volumes and
every capex model's lines. shift moves wells by months or days, set puts dates on them, get reads
the dates. An undeveloped well's forecasts always start on its first production date, so these calls
are how a forecast's start moves.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

from collections.abc import Sequence
from typing import Unpack

from ..app import BaseApp, Dataclass
from ..types import Common, ScheduleGetResult, ScheduleRow, ScheduleSetResult, ScheduleSetRow, ScheduleShiftResult, WellPickIds, WellPickSet

__all__ = ["Schedule"]


class Schedule:
    """`app.schedule`: An undeveloped well's schedule: its spud, completion and first production
    dates and everything dated from them. That is every forecast model's segments and stored monthly
    volumes and every capex model's lines. shift moves wells by months or days, set puts dates on
    them, get reads the dates. An undeveloped well's forecasts always start on its first production
    date, so these calls are how a forecast's start moves."""

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def shift(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        months: int | None = None,
        days: int | None = None,
        **common: Unpack[Common],
    ) -> ScheduleShiftResult:
        """`schedule shift`: Move the wells' schedules by months or days. A drilling program that
        slips six months is months 6, and months -6 moves it back: exactly, unless a date is on the
        29th to the 31st (July 31 moved two months is September 30, and moved back is July 30). What
        moves, in one transaction for the whole call: the three dates; every segment of every
        forecast model and phase, and any stored monthly volumes, with first production; every line
        of every capex model of the well, a Drilling line with the spud, a Completions line with
        completion and every other line with first production. A segment or a line moves with its
        date: by the same whole months when the date kept its day of the month (first production
        from 2027-10-01 to 2028-04-01 moves a line on 2027-09-15 to 2028-03-15), otherwise by the
        same days. So a move in days keeps every lead to the day, and a move in months keeps each
        row's day of the month, which can change a lead counted in days by up to three days. Only
        when the well had no such date before is a line put on the new date. Interests, econ model
        segments and the abandonment cost are not dated from the well and do not move. Only
        undeveloped wells (reserve category DUC, PUD, PROB, POSS or LOC) are written; a developed
        well is answered in skipped. The ChangeLog records the dates, the forecast models and the
        capex models; each well's econ recalc follows. A warning (before_effective_date) says when a
        well's first production or a capex line is now before the run's effective date, where
        economics leave that capital out. done means written; a refusal means nothing was, for any
        well. A well with none of the three dates is answered in skipped (no_dates). Refused with
        nothing written: months and days together, neither, or 0; no undeveloped well among those
        named (bad_args on wells); a date that would leave 1950 to 2060; two segments of one
        forecast that a move in months would put on one date (the 30th and the 31st into February),
        naming the well: send days for those.

        Writes to the database.

        Arguments:
            wells: The wells: {"ids": [..]}, {"set": ..} or a bare list. The undeveloped ones are
                moved.
            months (optional): Whole months to move by, -600 to 600 and not 0; negative is earlier.
                The day of the month is kept (the 31st becomes a shorter month's last day). One of
                months and days is sent, never both.
            days (optional): Days to move by, -18300 to 18300 and not 0; negative is earlier. One of
                months and days is sent, never both.

        Returns:
            months: The months moved by, as sent; absent when the call sent days.
            days: The days moved by, as sent; absent when the call sent months.
            written: The wells written, in the order asked.
            rows: {prop_id, spud_date, completion_date, first_production_date} (YYYY-MM-DD, null
                when the well has none) per well written, as the database now holds them, in
                written's order.
            skipped: {prop_id, reason, message} per well named and not written: reason is a code
                (reserve_category for a developed well, no_dates for a well with no date to move,
                unchanged for a well that already has the dates), message the sentence.
            missing: Ids not in the open database; nothing was written for them.
            recalculated_count: Wells whose economics recalculate: every well written.

        Example:
            # Move the selected undeveloped wells six months later: their dates, forecasts and capex
            # lines together.
            app.schedule.shift(months=6, wells={"set": "selected"})
        """
        result = self._app._invoke(
            "schedule",
            {
                "action": "shift",
                "wells": wells,
                "months": months,
                "days": days,
                **common,
            },
            action="shift",
        )
        return result

    def set(
        self,
        *,
        values: Sequence[ScheduleSetRow | ScheduleRow | Dataclass],
        **common: Unpack[Common],
    ) -> ScheduleSetResult:
        """`schedule set`: Put dates on wells, a row per well. Use it for first production in a
        given month, or for a new gap between two dates. What moves, in one transaction for the
        whole call: the three dates; every segment of every forecast model and phase, and any stored
        monthly volumes, with first production; every line of every capex model of the well, a
        Drilling line with the spud, a Completions line with completion and every other line with
        first production. A segment or a line moves with its date: by the same whole months when the
        date kept its day of the month (first production from 2027-10-01 to 2028-04-01 moves a line
        on 2027-09-15 to 2028-03-15), otherwise by the same days. So a move in days keeps every lead
        to the day, and a move in months keeps each row's day of the month, which can change a lead
        counted in days by up to three days. Only when the well had no such date before is a line
        put on the new date. Interests, econ model segments and the abandonment cost are not dated
        from the well and do not move. Only undeveloped wells (reserve category DUC, PUD, PROB, POSS
        or LOC) are written; a developed well is answered in skipped. The ChangeLog records the
        dates, the forecast models and the capex models; each well's econ recalc follows. A warning
        (before_effective_date) says when a well's first production or a capex line is now before
        the run's effective date, where economics leave that capital out. done means written; a
        refusal means nothing was, for any well. A well that already has the dates is answered in
        skipped (unchanged). Refused with nothing written: a row with no date or a well sent twice;
        no undeveloped well among those sent (bad_args on values); a well whose dates would be out
        of order (completion before the spud, first production before completion) or outside 1950 to
        2060, naming the well; two segments of one forecast that a move in months would put on one
        date, naming the well.

        Writes to the database.

        Arguments:
            values: One object per well, at most 50,000: prop_id and any of spud_date,
                completion_date, first_production_date (YYYY-MM-DD, 1950 to 2060). A date sent is
                set. A date not sent moves with the latest-stage date that was sent (first
                production, else completion, else the spud), by the same whole months when that date
                kept its day of the month and otherwise by the same days, so first_production_date
                alone moves the whole well; sending two or three dates sets the gap between them. To
                put wells back, read their dates with get first and send its rows back as they are:
                a date that is null there is a date not sent.

        Returns:
            written: The wells written, in the order asked.
            rows: {prop_id, spud_date, completion_date, first_production_date} (YYYY-MM-DD, null
                when the well has none) per well written, as the database now holds them, in
                written's order.
            skipped: {prop_id, reason, message} per well named and not written: reason is a code
                (reserve_category for a developed well, no_dates for a well with no date to move,
                unchanged for a well that already has the dates), message the sentence.
            missing: Ids not in the open database; nothing was written for them.
            recalculated_count: Wells whose economics recalculate: every well written.

        Example:
            # Put a well's first production on 2028-01-01; its spud and completion keep their lead,
            # and its forecasts and capex lines move with them.
            app.schedule.set(values=[{"first_production_date": "2028-01-01", "prop_id": "P0000001"}])
        """
        result = self._app._invoke("schedule", {"action": "set", "values": values, **common}, action="set")
        return result

    def get(
        self,
        *,
        wells: Sequence[str] | WellPickIds | WellPickSet | Dataclass,
        **common: Unpack[Common],
    ) -> ScheduleGetResult:
        """`schedule get`: The wells' spud, completion and first production dates (wells list
        answers the same three as columns).

        Reads: changes nothing in the open database or on screen.

        Arguments:
            wells: The wells: {"ids": [..]}, {"set": ..} or a bare list; developed wells too.

        Returns:
            rows: {prop_id, spud_date, completion_date, first_production_date} (YYYY-MM-DD, null
                when the well has none) per well, in the order asked.
            missing: Ids not in the open database.

        Example:
            # The selected wells' spud, completion and first production dates.
            app.schedule.get(wells={"set": "selected"})
        """
        result = self._app._invoke("schedule", {"action": "get", "wells": wells, **common}, action="get")
        return result
