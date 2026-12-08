"""`describe`: What this build accepts; it and status are the only calls answered before sign-in. By
default the index: every verb and action with a line of help. full adds every verb's arguments,
needs, flags, what it answers and a request to copy, with the tables; verbs names the ones to
describe in full; schemas adds their JSON Schemas.

Generated from Obsidian's API contract. Not edited by hand.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

from collections.abc import Sequence
from typing import Unpack

from ..app import BaseApp
from ..types import Common, DescribeResult

__all__ = ["Describe"]


class Describe:
    """`describe`: What this build accepts; it and status are the only calls answered before
    sign-in. By default the index: every verb and action with a line of help. full adds every verb's
    arguments, needs, flags, what it answers and a request to copy, with the tables; verbs names the
    ones to describe in full; schemas adds their JSON Schemas.

    Reads: changes nothing in the open database or on screen.

    Arguments:
        verbs (optional): Describe these verbs in full (by name, as the index lists them):
            arguments, needs, results, what each action answers, examples, flags.
        full (optional): Every verb in full, with the mode, window, export and reasons tables (about
            110 KB). Without full, verbs or schemas, describe answers the index only: every verb and
            action with one line of help (about 13 KB).
        schemas (optional): Add each action's args_schema and result_schema (JSON Schema 2020-12,
            every subschema inline) and the envelope's schemas. Large for every verb at once: name a
            verb, or read the contract file a client is generated from.

    Returns:
        api_version: The protocol version.
        obsidian_version: The build.
        index: Every verb and action with one line of help: {verb, help, actions: [{action, help}]}.
            Always answered.
        verbs: With full, verbs or schemas: every verb (or the ones named) with kind, headless,
            screen, needs, args, result fields, what it answers, examples, actions; with schemas,
            each action's argument and result schemas. Absent in the index.
        common: The fields every verb accepts. Absent in the index.
        modes: The mode names. Absent in the index.
        windows: The windows `window` can open, each with what opening it needs. Absent in the
            index.
        exports: The outputs `export` writes, each with its formats and needs. Absent in the index.
        reasons: Every rejection reason: {reason, http_status, retry, held, remedy, detail, help}.
            Absent in the index.
        remedies: What each remedy means: {remedy, help}. Absent in the index.
        inline_rows_max: The most ids selection answers in its selected and shown lists (a longer
            list is left out, ids_omitted true), and the most wells economics run_compare answers. A
            table's cap is inline_cells_max.
        inline_cells_max: The tabular rule's cap: the most cells, rows times columns, a table
            answers inline (wells list, wells production, forecast get, forecast volumes, economics
            run, economics run_cashflow); each writes more to a CSV file at path.
        request_bytes_max: The largest request body the listener reads, in bytes. A bigger request
            is refused bad_request (HTTP 413) before it is read: send a large write in several calls
            (forecast set replaces only the wells a call names, so batches of wells are safe).
        forecast_segments_max: The most forecast segments one call writes: forecast set's segments,
            and type_curves apply's wells times its phases. A larger write is refused bad_args and
            goes in several calls, each (well, phase) whole in one of them.
        contract: The contract's fingerprint (16 hex digits), the same for builds that accept the
            same requests and answer the same shapes.

    Example:
        # The index: every verb and action with a line of help.
        app.describe()
        # Every verb in full (arguments, needs, flags, examples) with the tables, without schemas.
        app.describe(full=True)
    """

    def __init__(self, app: BaseApp) -> None:
        self._app = app

    def __call__(
        self,
        *,
        verbs: Sequence[str] | None = None,
        full: bool | None = None,
        schemas: bool | None = None,
        **common: Unpack[Common],
    ) -> DescribeResult:
        """`describe`: What this build accepts; it and status are the only calls answered before
        sign-in. By default the index: every verb and action with a line of help. full adds every
        verb's arguments, needs, flags, what it answers and a request to copy, with the tables;
        verbs names the ones to describe in full; schemas adds their JSON Schemas.

        Reads: changes nothing in the open database or on screen.

        Arguments:
            verbs (optional): Describe these verbs in full (by name, as the index lists them):
                arguments, needs, results, what each action answers, examples, flags.
            full (optional): Every verb in full, with the mode, window, export and reasons tables
                (about 110 KB). Without full, verbs or schemas, describe answers the index only:
                every verb and action with one line of help (about 13 KB).
            schemas (optional): Add each action's args_schema and result_schema (JSON Schema
                2020-12, every subschema inline) and the envelope's schemas. Large for every verb at
                once: name a verb, or read the contract file a client is generated from.

        Returns:
            api_version: The protocol version.
            obsidian_version: The build.
            index: Every verb and action with one line of help: {verb, help, actions: [{action,
                help}]}. Always answered.
            verbs: With full, verbs or schemas: every verb (or the ones named) with kind, headless,
                screen, needs, args, result fields, what it answers, examples, actions; with
                schemas, each action's argument and result schemas. Absent in the index.
            common: The fields every verb accepts. Absent in the index.
            modes: The mode names. Absent in the index.
            windows: The windows `window` can open, each with what opening it needs. Absent in the
                index.
            exports: The outputs `export` writes, each with its formats and needs. Absent in the
                index.
            reasons: Every rejection reason: {reason, http_status, retry, held, remedy, detail,
                help}. Absent in the index.
            remedies: What each remedy means: {remedy, help}. Absent in the index.
            inline_rows_max: The most ids selection answers in its selected and shown lists (a
                longer list is left out, ids_omitted true), and the most wells economics run_compare
                answers. A table's cap is inline_cells_max.
            inline_cells_max: The tabular rule's cap: the most cells, rows times columns, a table
                answers inline (wells list, wells production, forecast get, forecast volumes,
                economics run, economics run_cashflow); each writes more to a CSV file at path.
            request_bytes_max: The largest request body the listener reads, in bytes. A bigger
                request is refused bad_request (HTTP 413) before it is read: send a large write in
                several calls (forecast set replaces only the wells a call names, so batches of
                wells are safe).
            forecast_segments_max: The most forecast segments one call writes: forecast set's
                segments, and type_curves apply's wells times its phases. A larger write is refused
                bad_args and goes in several calls, each (well, phase) whole in one of them.
            contract: The contract's fingerprint (16 hex digits), the same for builds that accept
                the same requests and answer the same shapes.

        Example:
            # The index: every verb and action with a line of help.
            app.describe()
            # Every verb in full (arguments, needs, flags, examples) with the tables, without
            # schemas.
            app.describe(full=True)
        """
        result = self._app._invoke("describe", {"verbs": verbs, "full": full, "schemas": schemas, **common}, action=None)
        return result
