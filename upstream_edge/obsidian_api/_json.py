"""JSON values read without trusting their shape."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, cast

EMPTY: Mapping[str, Any] = {}


def as_map(value: Any) -> Mapping[str, Any]:
    """The value when it is a JSON object, else an empty one."""
    return cast("Mapping[str, Any]", value) if isinstance(value, Mapping) else EMPTY


def as_list(value: Any) -> list[Any]:
    """The value when it is a JSON array (or a tuple), else an empty list."""
    return list(cast("list[Any]", value)) if isinstance(value, (list, tuple)) else []
