"""Lazy pandas adapter for Database *_df reader siblings."""

from __future__ import annotations

import types
from collections.abc import Mapping, Sequence
from dataclasses import fields, is_dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Any, TypeVar, Union, cast, get_args, get_origin, get_type_hints

from .exceptions import MissingDependencyError

if TYPE_CHECKING:
    import pandas

RowT = TypeVar("RowT")


def from_dataclass_rows(
    rows: list[RowT], row_type: type[RowT], *, float_columns: tuple[str, ...] = ()
) -> pandas.DataFrame:
    """Build a pandas DataFrame from dataclass rows.

    ``float_columns`` are made numeric whatever they hold: pandas gives a
    column that is all None (or has no rows) the object dtype otherwise. A
    text field's column is ``object`` with None for a missing value.
    """
    pd = _pandas()
    columns = [field.name for field in fields(cast(Any, row_type))]
    data = [_row_dict(row, columns) for row in rows]
    frame = pd.DataFrame(data, columns=columns)
    if float_columns:
        frame = frame.astype({name: "float64" for name in float_columns})
    return _text_as_object(frame, _text_fields(row_type))


def from_mapping_rows(rows: Mapping[str, Mapping[str, object]]) -> pandas.DataFrame:
    """Build a pandas DataFrame from PropID-keyed mapping rows."""
    pd = _pandas()
    flattened = [{"prop_id": prop_id, **values} for prop_id, values in rows.items()]
    columns: list[str] = ["prop_id"]
    for values in rows.values():
        for key in values:
            if key not in columns:
                columns.append(key)
    frame = pd.DataFrame(flattened, columns=columns)
    return _text_as_object(frame, _text_keys(flattened, columns))


def from_single_mapping(row: Mapping[str, object]) -> pandas.DataFrame:
    """Build a one-row pandas DataFrame from a mapping."""
    pd = _pandas()
    columns = list(row)
    frame = pd.DataFrame([row], columns=columns)
    return _text_as_object(frame, _text_keys([row], columns))


def _pandas() -> Any:
    try:
        import pandas as pd
    except ImportError as exc:
        raise MissingDependencyError(
            "Database *_df readers need pandas: pip install upstream-edge[pandas]"
        ) from exc
    return pd


def _text_as_object(frame: Any, names: list[str]) -> pandas.DataFrame:
    """A text column is ``object`` and a missing value None on every pandas,
    as ``obsidian_api``'s ``Table.to_df()`` has them: pandas 3 would otherwise
    build its ``str`` type with NaN."""
    for name in names:
        frame[name] = frame[name].astype(object).where(frame[name].notna(), None)
    return cast("pandas.DataFrame", frame)


def _text_fields(row_type: type[Any]) -> list[str]:
    """The fields typed as text: ``str``, a ``StrEnum``, either or None."""
    hints = get_type_hints(row_type)
    return [field.name for field in fields(row_type) if _is_text(hints[field.name])]


def _is_text(hint: object) -> bool:
    if get_origin(hint) in (Union, types.UnionType):
        options = [arg for arg in get_args(hint) if arg is not type(None)]
        return bool(options) and all(_is_text(arg) for arg in options)
    return hint is str or (isinstance(hint, type) and issubclass(hint, StrEnum))


def _text_keys(rows: Sequence[Mapping[str, object]], columns: list[str]) -> list[str]:
    """The columns of untyped rows that hold text and nothing else but None."""
    text: list[str] = []
    for name in columns:
        values = [row[name] for row in rows if row.get(name) is not None]
        if values and all(isinstance(value, str) for value in values):
            text.append(name)
    return text


def _row_dict(row: object, columns: list[str]) -> dict[str, object]:
    if not is_dataclass(row):
        raise TypeError("row must be a dataclass instance")
    result: dict[str, object] = {}
    for column in columns:
        value = getattr(row, column)
        result[column] = value.value if isinstance(value, StrEnum) else value
    return result
