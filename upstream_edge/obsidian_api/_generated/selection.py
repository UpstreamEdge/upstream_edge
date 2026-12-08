"""`selection`: What the well table shows and has selected, its filters, the fit window, the current
forecast model and its background models; moves nothing. The id lists are answered up to 10,000 ids
each; a longer one is left out whole (ids_omitted true, the counts still right) and wells list with
set and a path writes it to a file.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

from typing import Unpack

from ..app import BaseApp
from ..types import Common, SelectionResult

__all__ = ["Selection"]


class Selection:
    """`selection`: What the well table shows and has selected, its filters, the fit window, the
    current forecast model and its background models; moves nothing. The id lists are answered up to
    10,000 ids each; a longer one is left out whole (ids_omitted true, the counts still right) and
    wells list with set and a path writes it to a file.

    Reads: changes nothing in the open database or on screen.

    Returns:
        selected: The selected wells among the shown ones, in the table's order (never the order a
            call sent them). Absent past 10,000 ids, never cut short; ids_omitted is then true, and
            wells list with set selected and a path writes them.
        shown: The wells the table shows under its filters, in the table's order. Absent past 10,000
            ids, as selected.
        selected_count: How many wells are selected.
        shown_count: How many wells the table shows.
        ids_omitted: true when selected, shown or both were left out because the list is past 10,000
            ids (the counts still answer); wells list with set selected or shown and a path writes
            the ids to a CSV file. false when both lists are here.
        filters: The well table's filter chips: {id, column, op, label}, in their order. op is one
            of equals, does_not_equal, contains, is_one_of, greater_than, less_than; label is the
            chip's text as the window shows it, to show and never to read by.
        fit_window: {side: before | from, month: YYYY-MM} when the Forecast plot's fit window is on;
            absent otherwise.
        forecast_model: The forecast model the ribbon points at.
        background_models: The forecast models the Forecast screen draws muted behind
            forecast_model, in the Forecast Models window's order; empty when there are none. The
            list is the session's, not saved with the database, so it may name a model the open
            database does not have (nothing is drawn for it). forecast show sets both.

    Example:
        # The selected and shown wells, the filters, the fit window and the ribbon's forecast model.
        app.selection()
    """

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def __call__(
        self,
        **common: Unpack[Common],
    ) -> SelectionResult:
        """`selection`: What the well table shows and has selected, its filters, the fit window, the
        current forecast model and its background models; moves nothing. The id lists are answered
        up to 10,000 ids each; a longer one is left out whole (ids_omitted true, the counts still
        right) and wells list with set and a path writes it to a file.

        Reads: changes nothing in the open database or on screen.

        Returns:
            selected: The selected wells among the shown ones, in the table's order (never the order
                a call sent them). Absent past 10,000 ids, never cut short; ids_omitted is then
                true, and wells list with set selected and a path writes them.
            shown: The wells the table shows under its filters, in the table's order. Absent past
                10,000 ids, as selected.
            selected_count: How many wells are selected.
            shown_count: How many wells the table shows.
            ids_omitted: true when selected, shown or both were left out because the list is past
                10,000 ids (the counts still answer); wells list with set selected or shown and a
                path writes the ids to a CSV file. false when both lists are here.
            filters: The well table's filter chips: {id, column, op, label}, in their order. op is
                one of equals, does_not_equal, contains, is_one_of, greater_than, less_than; label
                is the chip's text as the window shows it, to show and never to read by.
            fit_window: {side: before | from, month: YYYY-MM} when the Forecast plot's fit window is
                on; absent otherwise.
            forecast_model: The forecast model the ribbon points at.
            background_models: The forecast models the Forecast screen draws muted behind
                forecast_model, in the Forecast Models window's order; empty when there are none.
                The list is the session's, not saved with the database, so it may name a model the
                open database does not have (nothing is drawn for it). forecast show sets both.

        Example:
            # The selected and shown wells, the filters, the fit window and the ribbon's forecast
            # model.
            app.selection()
        """
        result = self._app._invoke("selection", {**common}, action=None)
        return result
