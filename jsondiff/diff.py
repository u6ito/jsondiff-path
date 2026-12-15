"""Structural comparison of decoded JSON documents.

The differ walks both values in parallel and reports every path whose
shape or scalar content differs. Object key order never matters.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

MISSING = object()

ADDED = "added"
REMOVED = "removed"
CHANGED = "changed"


@dataclass(frozen=True)
class Change:
    """One structural difference rooted at a dotted path."""

    path: str
    kind: str
    old: Any = None
    new: Any = None

    def render(self) -> str:
        if self.kind == ADDED:
            return f"+ {self.path} = {render_value(self.new)}"
        if self.kind == REMOVED:
            return f"- {self.path} = {render_value(self.old)}"
        return f"~ {self.path}: {render_value(self.old)} -> {render_value(self.new)}"

    def as_dict(self) -> dict[str, Any]:
        return {"path": self.path, "kind": self.kind, "old": self.old, "new": self.new}


def render_value(value: Any) -> str:
    """Compact, deterministic rendering used by the text output."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    if isinstance(value, str):
        return value if value and " " not in value else repr(value)
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, (list, dict)):
        return f"<{type(value).__name__} len={len(value)}>"
    return repr(value)


def join_path(prefix: str, token: str) -> str:
    return f"{prefix}.{token}" if prefix else token


def index_path(prefix: str, index: int) -> str:
    return f"{prefix}[{index}]"


def diff_values(
    left: Any,
    right: Any,
    prefix: str = "",
    ignore: frozenset[str] = frozenset(),
) -> list[Change]:
    """Return every change between two decoded JSON values."""
    changes: list[Change] = []
    if isinstance(left, dict) and isinstance(right, dict):
        for key in sorted(set(left) | set(right)):
            if key in ignore:
                continue
            path = join_path(prefix, key)
            left_value = left.get(key, MISSING)
            right_value = right.get(key, MISSING)
            if left_value is MISSING:
                changes.append(Change(path, ADDED, new=right_value))
            elif right_value is MISSING:
                changes.append(Change(path, REMOVED, old=left_value))
            else:
                changes.extend(diff_values(left_value, right_value, path, ignore))
        return changes
    if isinstance(left, list) and isinstance(right, list):
        shared = min(len(left), len(right))
        for index in range(shared):
            changes.extend(
                diff_values(left[index], right[index], index_path(prefix, index), ignore)
            )
        for index in range(shared, len(left)):
            changes.append(Change(index_path(prefix, index), REMOVED, old=left[index]))
        for index in range(shared, len(right)):
            changes.append(Change(index_path(prefix, index), ADDED, new=right[index]))
        return changes
    if left != right or type(left) is not type(right):
        changes.append(Change(prefix or "$", CHANGED, old=left, new=right))
    return changes
