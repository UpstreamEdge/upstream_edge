"""The shape of one contract row, and whether a script written for one shape
still works against another.

The generator stores each action's shape in the generated client. The client
reads the same shape from what a running Obsidian's `describe` answers, and
warns when an action it is about to call no longer fits: an argument the client
sends is gone or reads differently, a new argument is required, or a field of
the result is no longer answered. What a later Obsidian adds (an optional
argument, another choice of a value, a field of the result) is not a
difference, and neither is help text.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from ._json import as_list, as_map


def shape(node: Any, in_properties: bool = False) -> Any:
    """A JSON Schema without its descriptions. Inside `properties` the keys are
    argument names, so one named `description` is kept."""
    if isinstance(node, Mapping):
        return {
            key: shape(value, in_properties=(key == "properties" and not in_properties))
            for key, value in as_map(node).items()
            if in_properties or key != "description"
        }
    if isinstance(node, list):
        return [shape(item) for item in as_list(node)]
    return node


def row_shape(row: Mapping[str, Any]) -> dict[str, Any]:
    """What a caller of the row depends on: whether it answers a result or a
    job, and the schemas of its arguments and its result."""
    return {
        "answers": row.get("answers"),
        "args": shape(row.get("args_schema")),
        "result": shape(row.get("result_schema")),
    }


def shape_text(row: Mapping[str, Any]) -> str:
    """The row's shape as the generated client holds it: one line of JSON."""
    return json.dumps(row_shape(row), sort_keys=True, separators=(",", ":"))


def row_digest(row: Mapping[str, Any]) -> str:
    """Sixteen hex digits of the row's shape: equal digests are equal shapes."""
    return hashlib.sha256(shape_text(row).encode("utf-8")).hexdigest()[:16]


def still_fits(ours: Mapping[str, Any], theirs: Mapping[str, Any]) -> bool:
    """Whether a script written for the shape `ours` works against `theirs`,
    both as `row_shape` gives them."""
    return (
        ours.get("answers") == theirs.get("answers")
        and _fits(ours.get("args"), theirs.get("args"), sent=True)
        and _fits(ours.get("result"), theirs.get("result"), sent=False)
    )


def _fits(ours: Any, theirs: Any, *, sent: bool) -> bool:
    """One schema against another. `sent` is an argument's schema: theirs has to
    take every value ours allows. Otherwise it is a result's: theirs has to
    answer every field ours says is always there. Anything this does not know
    to be harmless is a difference."""
    if ours == theirs:
        return True
    if not isinstance(ours, Mapping) or not isinstance(theirs, Mapping):
        return False
    mine, yours = as_map(ours), as_map(theirs)
    forms = _only_forms(yours)
    if forms is not None and not _FORMS & mine.keys():
        # Theirs is several forms where ours is one. An argument fits when one of
        # them takes ours; a result when ours covers whichever is answered.
        return (any if sent else all)(_fits(mine, form, sent=sent) for form in forms)
    for key in mine.keys() | yours.keys():
        a, b = mine.get(key), yours.get(key)
        if a == b or key == "title":
            continue
        if key == "properties":
            # Every name of ours, fitting; a name only theirs has is an argument
            # never sent (`required` says whether it must be) or a field never read.
            a, b = as_map(a), as_map(b)
            if any(
                name not in b or not _fits(schema, b[name], sent=sent) for name, schema in a.items()
            ):
                return False
        elif key == "required":
            a, b = set(as_list(a)), set(as_list(b))
            if not (b <= a if sent else a <= b):
                return False
        elif key == "type":
            # An argument: theirs takes every type ours sends. A result: theirs
            # answers no type ours does not name (null where there was none is one).
            a, b = _types(a), _types(b)
            if not a or not b or not (a <= b if sent else b <= a):
                return False
        elif key == "enum":
            # No list is any value of the type: more taken for an argument, and a
            # result ours never listed the values of now lists them.
            if (b if sent else a) is None:
                continue
            if a is None or b is None or not all(value in as_list(b) for value in as_list(a)):
                return False
        elif key == "const" and not sent and a is None:
            continue  # a result that says which value it is
        elif key in ("oneOf", "anyOf"):
            # Each form of ours has a form of theirs it fits; theirs may have more.
            if a is None or b is None:
                return False
            if not all(
                any(_fits(form, other, sent=sent) for other in as_list(b)) for form in as_list(a)
            ):
                return False
        elif key == "items":
            if not _fits(a, b, sent=sent):
                return False
        elif key in ("minimum", "maximum") and sent:
            # A wider range, or none, takes every value ours allows.
            if b is not None and (a is None or (b > a if key == "minimum" else b < a)):
                return False
        elif key == "additionalProperties" and b is True:
            continue  # theirs takes, or answers, more than ours lists
        elif key == "pattern":
            # The form a string takes (a month, a day). An argument fits where
            # theirs names no form, which takes every string ours sends; a
            # result's form is never read, only its type.
            if sent and b is not None:
                return False
        else:
            return False
    return True


_FORMS = frozenset(("oneOf", "anyOf"))


def _only_forms(schema: Mapping[str, Any]) -> list[Any] | None:
    """The forms of a schema that is nothing but a choice of forms."""
    keys = schema.keys() - {"title"}
    if len(keys) != 1 or not keys <= _FORMS:
        return None
    return as_list(schema[next(iter(keys))])


def _types(named: Any) -> set[str]:
    """A schema's `type` as a set: one name or a list, and a number takes a
    whole number."""
    names = {str(name) for name in (as_list(named) or [named]) if name}
    return names | {"integer"} if "number" in names else names


def rows_of(verbs: Any) -> dict[str, Mapping[str, Any]]:
    """Every row of a `describe` verbs list, keyed `verb` or `verb action`."""
    rows: dict[str, Mapping[str, Any]] = {}
    for item in as_list(verbs):
        verb = as_map(item)
        if "verb" not in verb:
            continue
        name = str(verb["verb"])
        actions = [as_map(action) for action in as_list(verb.get("actions"))]
        if actions:
            for action in actions:
                if "action" in action:
                    rows[f"{name} {action['action']}"] = action
        else:
            rows[name] = verb
    return rows
