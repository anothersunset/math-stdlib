"""Registry, applicability, and dispatcher for L3 executable checkers."""
from __future__ import annotations

from typing import Any, Callable

from checks.basic import CHECKERS_BASIC

# name -> callable(payload: dict) -> dict
CHECKERS: dict[str, Callable[[dict], dict[str, Any]]] = {}
CHECKERS.update(CHECKERS_BASIC)

# Q5: applicability is explicit rather than an agent guessing from a checker
# name. Each checker needs one structured numerical series of this field.
CHECKER_SPECS: dict[str, dict[str, str]] = {
    "weights_sum": {
        "input_field": "weights",
        "applicable_when": "A weight vector is available (e.g. AHP, entropy weighting, TOPSIS).",
    },
    "probabilities_sum": {
        "input_field": "probabilities",
        "applicable_when": "A discrete probability distribution is available.",
    },
    "scores_range": {
        "input_field": "values",
        "applicable_when": "A bounded score/efficiency/normalised index is available.",
    },
    "residual_whiteness": {
        "input_field": "residuals",
        "applicable_when": "At least three ordered model residuals are available.",
    },
}


def applicability(name: str, payload: dict) -> dict[str, Any]:
    """Decide whether a checker can be applied to ``payload`` (Q5)."""
    spec = CHECKER_SPECS.get(name)
    if spec is None:
        raise KeyError(f"unknown executable checker: {name!r} (available: {sorted(CHECKERS)})")
    field = spec["input_field"]
    values = payload.get(field) if isinstance(payload, dict) else None
    applicable = isinstance(values, (list, tuple)) and bool(values)
    if applicable:
        try:
            [float(v) for v in values]
        except (TypeError, ValueError):
            applicable = False
    if name == "residual_whiteness" and applicable and len(values) < 3:
        applicable = False
    minimum = " with at least 3 numeric values" if name == "residual_whiteness" else " of numeric values"
    return {
        "applicable": applicable,
        "required_field": field,
        "reason": spec["applicable_when"] if applicable else f"requires non-empty '{field}'" + minimum,
    }


def run(name: str, payload: dict, *, rule_id: str = "") -> dict[str, Any]:
    """Execute the named checker, returning an evidence-bearing result dict.

    The result always records its Q5 applicability decision. Inputs to which a
    checker does not apply become a schema-compatible ``error`` result rather
    than a misleading pass/fail. If ``rule_id`` is provided it is stamped onto
    the result. Unknown checker names raise KeyError.
    """
    fn = CHECKERS.get(name)
    if fn is None:
        raise KeyError(f"unknown executable checker: {name!r} (available: {sorted(CHECKERS)})")
    app = applicability(name, payload)
    if not app["applicable"]:
        result: dict[str, Any] = {
            "kind": "executable", "status": "error", "severity": "error",
            "message": f"checker not applicable: {app['reason']}",
            "evidence": {"applicability": app},
            "executed_by": f"python:checks.registry:{name}",
        }
    else:
        result = fn(payload)
        result["evidence"] = {**result.get("evidence", {}), "applicability": app}
    if rule_id:
        result = {"rule_id": rule_id, **result}
    return result


__all__ = ["CHECKERS", "CHECKER_SPECS", "applicability", "run"]
