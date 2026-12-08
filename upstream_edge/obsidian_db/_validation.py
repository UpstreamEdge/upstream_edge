"""Runtime validation helpers for public API methods."""

import math
import numbers
from datetime import date

from .exceptions import ValidationError

MIN_DATE = date(1900, 1, 1)
# The largest number Obsidian can store.
STORED_MAX = 3.4028234663852886e38


def require_non_empty(value: str, *, field: str, method: str) -> None:
    """Reject an empty name or one that is only spaces; Obsidian treats both as blank."""
    if not isinstance(value, str) or not value.strip():  # pyright: ignore[reportUnnecessaryIsInstance]
        raise ValidationError(f"{method}: {field} must be a non-empty string; got {value!r}")


def reject_reserved_name(value: str, *, field: str, method: str) -> None:
    require_non_empty(value, field=field, method=method)
    if "<>" in value:
        raise ValidationError(
            f"{method}: {field} {value!r} contains a disallowed character sequence"
        )


def validate_new_prop_id(prop_id: object, *, field: str, method: str) -> None:
    """An id Obsidian can load. It keeps a PropID in 16 bytes and skips, at
    load, a well whose id is longer, so such a well would exist in the file
    and never appear; ``<>`` is how it names a well's own models."""
    if not isinstance(prop_id, str) or not prop_id.strip():
        raise ValidationError(f"{method}: {field} must be a non-empty string; got {prop_id!r}")
    if prop_id != prop_id.strip() or any(ord(character) < 32 for character in prop_id):
        raise ValidationError(
            f"{method}: {field} {prop_id!r} has leading or trailing spaces or a control character"
        )
    if "<>" in prop_id:
        raise ValidationError(f"{method}: {field} {prop_id!r} contains '<>', which is reserved")
    if len(prop_id.encode("utf-8")) > 16:
        raise ValidationError(
            f"{method}: {field} {prop_id!r} is longer than the 16 bytes Obsidian keeps a "
            "PropID in; Obsidian would not load the well"
        )


def validate_api10(api_10: str | None, *, method: str) -> None:
    if api_10 is not None and (len(api_10) != 10 or not (api_10.isascii() and api_10.isdigit())):
        raise ValidationError(f"{method}: api_10 must be exactly ten digits; got {api_10!r}")


def validate_date(value: date, *, field: str, method: str) -> None:
    if value < MIN_DATE:
        raise ValidationError(
            f"{method}: {field} must be on or after {MIN_DATE.isoformat()}; got {value.isoformat()}"
        )


def validate_month(value: date, *, field: str, method: str) -> None:
    validate_date(value, field=field, method=method)
    if value.day != 1:
        raise ValidationError(
            f"{method}: {field} must be the first day of the month; got {value.isoformat()}"
        )


def _is_number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def storable(value: object) -> bool:
    """Whether the value is a finite number small enough for Obsidian to hold."""
    if not _is_number(value):
        return False
    try:
        number = float(value)  # pyright: ignore[reportArgumentType]
    except OverflowError:
        return False
    return math.isfinite(number) and abs(number) <= STORED_MAX


def got(value: object) -> str:
    """The value as an error message shows it, with its type when that is the problem."""
    kind = type(value)
    if kind in (int, float, str, bool, type(None)):
        return repr(value)
    return f"{value!r} ({kind.__module__}.{kind.__qualname__}; pass a Python int or float)"


def production_volume(value: object, *, what: str, method: str) -> float | None:
    """A production volume or rate as the file holds it. Any real number is a
    Python float, whatever its type: a volume out of pandas is a numpy number,
    and SQLite stored a numpy integer as its raw bytes, which Obsidian reads as
    nothing. None and NaN (pandas' missing value) are an empty cell. Anything
    else (text, a boolean, a number too large for a float) is refused, with
    ``what`` naming the field, the well and the month or day."""
    if value is None:
        return None
    # A bool is a Real to Python (True would be stored as 1.0), so it is refused first.
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise ValidationError(f"{method}: {what} must be a number or None; got {got(value)}")
    try:
        number = float(value)
    except OverflowError:
        raise ValidationError(f"{method}: {what} is too large a number to store") from None
    return None if math.isnan(number) else number


def require_number(value: object, *, field: str, method: str) -> None:
    """Require a finite number Obsidian can hold. NaN, an infinity or None
    would be stored as an empty cell, which reads back as zero in Obsidian."""
    if not storable(value):
        raise ValidationError(f"{method}: {field} must be a number; got {got(value)}")


def validate_percentage(value: float, *, field: str, method: str) -> None:
    if not _is_number(value) or not (0.0 <= value <= 1.0):
        raise ValidationError(
            f"{method}: {field} must be a fraction between 0 and 1 "
            f"(e.g. 0.75 for 75%); got {value!r}"
        )


def validate_tax_rate(value: float, *, field: str, method: str) -> None:
    """Require a tax rate from 0 to 0.5. Obsidian assumes a stored rate above
    0.5 is a mistyped percent and treats it as 5%."""
    if not _is_number(value) or not (0.0 <= value <= 0.5):
        raise ValidationError(
            f"{method}: {field} must be a fraction between 0 and 0.5 (e.g. 0.046 for 4.6%); "
            f"got {value!r}"
        )


def validate_at_least_zero(
    value: float, *, field: str, method: str, at_most: float | None = None
) -> None:
    if not storable(value) or value < 0.0 or (at_most is not None and value > at_most):
        allowed = "0 or more" if at_most is None else f"from 0 to {at_most:g}"
        raise ValidationError(f"{method}: {field} must be a number, {allowed}; got {got(value)}")


def validate_percent_0_100(value: float, *, field: str, method: str) -> None:
    if not _is_number(value) or not (0.0 <= value <= 100.0):
        raise ValidationError(
            f"{method}: {field} must be a percentage between 0 and 100 "
            f"(e.g. 75.0 for 75%); got {value!r}"
        )
