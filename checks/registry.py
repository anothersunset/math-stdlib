"""Registry + dispatcher for L3 executable checkers."""
from __future__ import annotations

from typing import Any, Callable

from checks.basic import CHECKERS_BASIC

# name -> callable(payload: dict) -> dict
CHECKERS: dict[str, Callable[[dict], dict[str, Any]]] = {}
CHECKERS.update(CHECKERS_BASIC)


def run(name: str, payload: dict, *, rule_id: str = "") -> dict[str, Any]:
    """Execute the named checker, returning an evidence-bearing result dict.

    If ``rule_id`` is provided it is stamped onto the result (so it nests in a
    rule's checks as a single evidence object). Unknown checkers raise KeyError.
    """
    fn = CHECKERS.get(name)
    if fn is None:
        raise KeyError(f"unknown executable checker: {name!r} (available: {sorted(CHECKERS)})")
    result = fn(payload)
    if rule_id:
        result = {"rule_id": rule_id, **result}
    return result


__all__ = ["CHECKERS", "run"]
