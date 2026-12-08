"""Internal SQLite helpers."""

import math
import sqlite3
import struct
from datetime import date

from .exceptions import DataIntegrityError

_NO_SUCH_TABLE = "no such table: "


def quote_identifier(identifier: str) -> str:
    """Return a safely quoted SQLite identifier."""
    return '"' + identifier.replace('"', '""') + '"'


# Longer than any real forecast (100 years); guards against a corrupt blob.
_MONTHS_MAX = 1200


def decode_monthly_volumes(value: object, *, field: str) -> tuple[float, ...]:
    """Decode one phase of stored monthly forecast volumes: one number
    per month, as Obsidian stores them."""
    if value is None:
        return ()
    if not isinstance(value, bytes):
        raise DataIntegrityError(f"{field} must be stored as a blob; got {type(value).__name__}")
    count, rest = divmod(len(value), 4)
    if rest or count > _MONTHS_MAX:
        raise DataIntegrityError(f"{field} is not a series of monthly volumes ({len(value)} bytes)")
    return struct.unpack(f"<{count}f", value)


def parse_date(value: object) -> date | None:
    """A stored date, read as Obsidian reads one: ``YYYY-MM-DD``, or that
    followed by a time, which some importers write. None for anything else."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    try:
        return date.fromisoformat(text)
    except ValueError:
        pass
    if len(text) > 10 and text[10] in " T":
        try:
            return date.fromisoformat(text[:10])
        except ValueError:
            return None
    return None


Series = tuple[float, ...]


def stored_monthly_volumes(
    oil: object, gas: object, water: object
) -> tuple[Series, Series, Series]:
    """Decode the three phases of one ForecastVolumes row.

    Raises DataIntegrityError for a row Obsidian itself does not use: it skips,
    at load, a row with no months, with phases of different lengths, or with a
    volume that is negative or not a number.
    """
    series = (
        decode_monthly_volumes(oil, field="ForecastVolumes.oil_bbl"),
        decode_monthly_volumes(gas, field="ForecastVolumes.gas_mscf"),
        decode_monthly_volumes(water, field="ForecastVolumes.water_bbl"),
    )
    lengths = [len(volumes) for volumes in series]
    if lengths[0] == 0:
        raise DataIntegrityError("the row holds no months")
    if len(set(lengths)) != 1:
        raise DataIntegrityError(
            f"the phases hold different numbers of months ({', '.join(map(str, lengths))})"
        )
    if any(not math.isfinite(volume) or volume < 0.0 for volumes in series for volume in volumes):
        raise DataIntegrityError("a volume is negative or not a number")
    return series


def tax_ad_valorem_column(conn: sqlite3.Connection) -> str:
    """The name of TaxModel's ad valorem column in this file.

    A file spells it ``ad_valorum_tax`` or ``ad_valorem_tax``. The file is read
    and written under whichever it has, and ``ad_valorum_tax`` wins in a file
    with both, as it does in Obsidian.
    """
    names = {str(row[1]) for row in conn.execute("PRAGMA table_info(TaxModel)").fetchall()}
    if "ad_valorem_tax" in names and "ad_valorum_tax" not in names:
        return "ad_valorem_tax"
    return "ad_valorum_tax"


# Where each kind of name is stored, as (table, column) pairs. An abandonment
# cost is kept under its well's capex model, and stored monthly forecast
# volumes under their forecast model.
NameSources = tuple[tuple[str, str], ...]

PRICE_MODEL_NAMES: NameSources = (("PriceModel", "price_model_name"),)
EXPENSE_MODEL_NAMES: NameSources = (("ExpenseModel", "exp_model_name"),)
TAX_MODEL_NAMES: NameSources = (("TaxModel", "tax_model_name"),)
DIFF_MODEL_NAMES: NameSources = (("DiffModel", "diff_model_name"),)
SHRINK_YIELD_MODEL_NAMES: NameSources = (("ShrinkYieldModel", "shrink_yield_model_name"),)
FORECAST_MODEL_NAMES: NameSources = (("Forecast", "model"), ("ForecastVolumes", "model"))
CAPEX_MODEL_NAMES: NameSources = (("Capex", "model"), ("Abandonment", "model"))
INTEREST_MODEL_NAMES: NameSources = (("Interest", "model"),)
SCENARIO_NAMES: NameSources = (("Scenario", "scenario"),)
RUN_SETTINGS_NAMES: NameSources = (("RunSettings", "settings_name"),)


def resolve_name(conn: sqlite3.Connection, name: str, sources: NameSources) -> str:
    """The stored spelling of a name as it was typed.

    Names ignore letter case and outer spaces: a name that differs from a
    stored one only by those is that stored name. In order:

    1. The typed name loses its outer spaces.
    2. A stored name spelled exactly that way is the answer. A file written
       before this rule can hold both ``main`` and ``MAIN``; each stays
       reachable by its exact spelling.
    3. Otherwise the first stored name, in name order, that matches when both
       are lowercased and the stored one loses its outer spaces.
    4. Otherwise the name is new, and is the typed name without outer spaces.

    A well's own model name (it contains ``<>``) is generated, never typed,
    and is returned as given. A table the file does not have holds no names.
    Only reads the file.
    """
    if not isinstance(name, str) or "<>" in name:  # pyright: ignore[reportUnnecessaryIsInstance]
        return name
    typed = name.strip()
    for table, column in sources:
        found = _name_rows(
            conn,
            f"SELECT 1 FROM {quote_identifier(table)} WHERE {quote_identifier(column)} = ? LIMIT 1",
            (typed,),
        )
        if found:
            return typed
    # Lowercased here, not with SQL's NOCASE, which folds only A to Z.
    lowered = typed.lower()
    matches: set[str] = set()
    for table, column in sources:
        rows = _name_rows(
            conn, f"SELECT DISTINCT {quote_identifier(column)} FROM {quote_identifier(table)}", ()
        )
        for row in rows:
            stored = row[0]
            if isinstance(stored, str) and stored.strip().lower() == lowered:
                matches.add(stored)
    # The smallest is the first that ORDER BY on the name column returns.
    return min(matches) if matches else typed


def _name_rows(
    conn: sqlite3.Connection, query: str, params: tuple[object, ...]
) -> list[sqlite3.Row]:
    """The rows of a query over one table; none when the file lacks the table."""
    try:
        return list(conn.execute(query, params).fetchall())
    except sqlite3.OperationalError as exc:
        if missing_table_name(exc) is None:
            raise
        return []


def missing_table_name(exc: sqlite3.OperationalError) -> str | None:
    """Return the table a SQLite "no such table" error names, or None for any other error.

    SQLite reports every such error with one fixed, unlocalized message and a
    generic error code, so the message is the only way to tell. A statement
    names its table unqualified; a trigger's statement is reported with the
    ``main.`` schema, which is dropped.
    """
    message = str(exc)
    if not message.startswith(_NO_SUCH_TABLE):
        return None
    return message.removeprefix(_NO_SUCH_TABLE).removeprefix("main.")
