"""A tabular result: column names, their types and rows, as the app answered them."""

from __future__ import annotations

import csv
import json
from collections.abc import Hashable, Iterator, Mapping
from typing import TYPE_CHECKING, Any, Generic, TypeVar

from ._json import as_list

if TYPE_CHECKING:
    import pandas

__all__ = ["Table", "TotalsTable"]

R = TypeVar("R", bound=Mapping[str, Any])

# The field types whose cells are text on the wire, and so in a file.
_TEXT_TYPES = frozenset({"string", "date", "month", "datetime"})


def _file_cell(text: str, kind: str) -> Any:
    """One CSV field as the inline cell it was written from: an empty field is
    None, a number or a boolean is read as JSON wrote it, anything else is text."""
    if text == "":
        return None
    if kind in ("number", "boolean"):
        try:
            return json.loads(text)
        except ValueError:
            return text
    return text


def read_rows(path: str, field_types: list[str]) -> Iterator[list[Any]]:
    """The rows of a CSV file the app wrote, each cell typed by its column's
    entry in `field_types` (text when there is none). The file is UTF-8 with a
    byte-order mark and a header line."""
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file)
        next(reader, None)
        for line in reader:
            yield [
                _file_cell(text, field_types[index] if index < len(field_types) else "string")
                for index, text in enumerate(line)
            ]


class Table(Generic[R]):
    """What an action that answers rows returns (`wells list`, `economics run`,
    `forecast volumes`, ..): always this one type, whatever the row count.

    `fields`       the column names; a unit is the suffix of the name (`npv10_usd`, `gross_oil_bbl`).
    `field_types`  what each column's cells hold, one per field: `string`, `number`,
                   `boolean`, `date` (text, YYYY-MM-DD), `month` (text, YYYY-MM) or
                   `datetime` (text, RFC 3339). Any cell may be None.
    `rows`         one list of cells per row, aligned with `fields`.
    `path`         the CSV file the app wrote when the call named a `path`; `rows` is then empty.
    `result`       the whole result: what came with the rows (`scenario`, `skipped`, `missing`, ..).
    `totals()`     the totals row by column name, from a call that answers one (`economics.run`).

    `len(table)` is the row count as the app counted it, so it is right when the
    rows went to a file. Iterating, `records()`, `column()` and `to_df()` give the
    same typed cells whether the rows came inline or went to a file: a file's cells
    are read by `field_types`, so a `prop_id` made of digits stays text and a number
    is a number. (One difference: an empty text cell reads None from a file.)

    `to_df()` goes one step further and types each column by `field_types`, so a
    column's dtype never depends on its values: a `number` is float64, a `date`, a
    `month` (its first day) and a `datetime` (UTC) are pandas dates, a `boolean` is
    pandas' nullable `boolean`, a `string` is text.
    """

    def __init__(self, result: R) -> None:
        self.result: R = result
        self.fields: list[str] = [str(name) for name in as_list(result.get("fields"))]
        self.field_types: list[str] = [str(kind) for kind in as_list(result.get("field_types"))]
        self.rows: list[list[Any]] = as_list(result.get("rows"))
        path = result.get("path")
        self.path: str | None = path if isinstance(path, str) else None

    def __len__(self) -> int:
        count = self.result.get("count")
        return count if isinstance(count, int) else len(self.rows)

    def __iter__(self) -> Iterator[list[Any]]:
        if self.path and not self.rows:
            return read_rows(self.path, self.field_types)
        return iter(self.rows)

    def __repr__(self) -> str:
        where = f", path={self.path!r}" if self.path else ""
        return f"Table({len(self)} rows, fields={self.fields!r}{where})"

    def _kind(self, index: int) -> str:
        """The type of column `index`; text when the app sent none for it."""
        return self.field_types[index] if index < len(self.field_types) else "string"

    def records(self) -> list[dict[str, Any]]:
        """Each row as a dict keyed by column name. Rows the app wrote to a file
        are read back from it, each cell typed by its column's `field_types` entry."""
        return [dict(zip(self.fields, row, strict=False)) for row in self]

    def column(self, name: str) -> list[Any]:
        """The cells of one column, in row order. KeyError when there is no such column."""
        if name not in self.fields:
            raise KeyError(f"no column {name!r}; the columns are {self.fields}")
        index = self.fields.index(name)
        return [row[index] if index < len(row) else None for row in self]

    def totals(self) -> dict[str, Any] | None:
        """The totals row keyed by column name, from a call that answers one
        (`economics.run`: money and volumes summed, `life_years` the longest, None
        where a column has no total, such as `irr`). None when the call answers no
        totals. They come with the result, so they are there when the rows went to
        a file. `result["totals"]` is the same row as a list aligned with `fields`;
        this dict is the one to read (`table.totals()["npv10_usd"]`)."""
        totals = self.result.get("totals")
        if not isinstance(totals, list):
            return None
        cells: list[Any] = as_list(totals)
        return dict(zip(self.fields, cells, strict=False))

    def to_df(self) -> pandas.DataFrame:
        """The table as a pandas DataFrame, each column typed by its `field_types`
        entry whatever its values, and the same whether the rows came inline or
        went to a file:

        `number`    float64, None as NaN (a whole number too: `3` is `3.0`)
        `date`      a pandas date (datetime64), None as NaT
        `month`     a pandas date, the month's first day
        `datetime`  a pandas date with its time, in UTC
        `boolean`   pandas' nullable `boolean`, None as `pandas.NA`
        `string`    text (a `prop_id` made of digits is not a number), None as None

        A column pandas cannot hold that way (on pandas 2 a date before 1678 or
        after 2261, a cell that is not what its type says) is left as the app
        answered it, text included, so no value is ever lost. pandas is optional
        (`pip install upstream-edge[pandas]`)."""
        try:
            import pandas
        except ImportError as error:
            raise ImportError(
                "Table.to_df() needs pandas: pip install upstream-edge[pandas]"
            ) from error
        # Keyed by Hashable: pandas types read_csv's `dtype` as a Mapping with
        # Hashable keys, and a dict's key type must match it exactly.
        text: dict[Hashable, type[str]]
        if self.path and not self.rows:
            text = {
                name: str
                for index, name in enumerate(self.fields)
                if self._kind(index) in _TEXT_TYPES
            }
            # Only an empty field is null (the app writes null that way): pandas'
            # own list would turn the texts NA, N/A, null, None and nan into NaN,
            # and a lease, operator or scenario can be named any of them.
            frame = pandas.read_csv(  # pyright: ignore[reportUnknownMemberType]
                self.path, dtype=text, encoding="utf-8-sig", keep_default_na=False, na_values=[""]
            )
        else:
            frame = pandas.DataFrame(self.rows, columns=list(self.fields))
            text = {
                name: str
                for index, name in enumerate(self.fields)
                if self._kind(index) in _TEXT_TYPES and self.fields.count(name) == 1
            }
        # A text column is `object` and an empty cell None on every pandas and
        # from either source: read_csv says NaN, and pandas 3 reads inline text
        # as its `str` type with NaN.
        columns: Any = frame
        for name in text:
            if name in frame.columns:
                columns[name] = columns[name].astype(object).where(columns[name].notna(), None)
        return self._typed(frame)

    def _typed(self, frame: pandas.DataFrame) -> pandas.DataFrame:
        """`frame` with each column as its `field_types` entry says. A column that
        cannot be held that way is left as it is: every value survives."""
        import pandas

        # Typed as Any: pandas' stubs do not cover these calls.
        pd: Any = pandas
        columns: Any = frame
        for index, name in enumerate(self.fields):
            kind = self._kind(index)
            if kind == "string" or self.fields.count(name) != 1 or name not in frame.columns:
                continue
            column: Any = columns[name]
            try:
                if kind == "number":
                    typed = pd.to_numeric(column).astype("float64")
                elif kind == "boolean":
                    typed = column.astype("boolean")
                elif kind == "date":
                    typed = pd.to_datetime(column, format="%Y-%m-%d")
                elif kind == "month":
                    typed = pd.to_datetime(column, format="%Y-%m")
                elif kind == "datetime":
                    typed = pd.to_datetime(column, format="ISO8601", utc=True)
                else:
                    continue
            except (ValueError, TypeError, OverflowError):
                # Out of pandas' date range, or not what the type says.
                continue
            columns[name] = typed
        return frame


class TotalsTable(Table[R]):
    """The `Table` of a call that always answers a totals row (`economics.run`,
    `economics.run_compare`): `totals()` is the row, never None."""

    def totals(self) -> dict[str, Any]:
        return super().totals() or {}
