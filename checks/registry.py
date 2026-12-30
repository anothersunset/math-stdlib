"""Registry, Q5 applicability, and dispatcher for all L3 executable checkers."""
from __future__ import annotations

from typing import Any, Callable

from checks.basic import CHECKERS_BASIC
from checks.modeling import CHECKERS_MODELING
from checks.paper import CHECKERS_PAPER
from checks.figures import CHECKERS_FIGURES

# name -> callable(payload: dict) -> dict
CHECKERS: dict[str, Callable[[dict], dict[str, Any]]] = {}
CHECKERS.update(CHECKERS_BASIC)
CHECKERS.update(CHECKERS_MODELING)
CHECKERS.update(CHECKERS_PAPER)
CHECKERS.update(CHECKERS_FIGURES)

# Q5: explicit applicability specs so agents never guess from a checker name.
CHECKER_SPECS: dict[str, dict[str, str]] = {
    "weights_sum": {
        "input_field": "weights",
        "applicable_when": "A non-negative weight vector is available (AHP, entropy, TOPSIS, combined weighting).",
    },
    "probabilities_sum": {
        "input_field": "probabilities",
        "applicable_when": "A discrete probability distribution is available (Markov, scenario weights).",
    },
    "scores_range": {
        "input_field": "values",
        "applicable_when": "A bounded score/efficiency/normalised index series is available.",
    },
    "residual_whiteness": {
        "input_field": "residuals",
        "applicable_when": "At least three ordered model residuals are available (Ljung-Box whiteness test).",
    },
    "ahp_consistency": {
        "input_field": "matrix",
        "applicable_when": "A square n x n (n >= 2) positive pairwise judgment matrix is available (Track E).",
    },
    "optimization_feasibility": {
        "input_field": "constraints",
        "applicable_when": "Candidate optimization solution and constraint list are available (Track D).",
    },
    "cv_leakage_and_metrics": {
        "input_field": "y_true",
        "applicable_when": "Holdout/CV ground truth y_true and predictions y_pred (>= 2 points) are available (Track C).",
    },
    "network_metrics": {
        "input_field": "nodes",
        "applicable_when": "A graph defined by 'nodes' and 'edges' lists is available (Track D).",
    },
    "sensitivity_completeness": {
        "input_field": "experiments",
        "applicable_when": "Parameter perturbation sweep records ('experiments') are available (Tracks C/D/E).",
    },
    "verify_paper_numbers": {
        "input_field": "metrics",
        "applicable_when": "Solver 'metrics' (or 'metrics_path') plus paper text / numbers_tex / claims are available (Single Source of Truth).",
    },
    "mcm_tex_compliance": {
        "input_field": "tex_text",
        "applicable_when": "An MCM/ICM LaTeX or Markdown manuscript ('tex_text' or 'tex_path') is available.",
    },
    "pdf_limits": {
        "input_field": "pdf_path",
        "applicable_when": "A compiled PDF ('pdf_path') or integer 'page_count' is available (strict <= 25 total pages).",
    },
    "figure_quality": {
        "input_field": "script_text",
        "applicable_when": "A plotting script ('script_text'/'script_path') and/or vector figure PDFs ('pdf_paths'/'figures_dir') are available.",
    },
}


def _is_num_list(vals: Any, min_len: int = 1) -> bool:
    if not isinstance(vals, (list, tuple)) or len(vals) < min_len:
        return False
    try:
        [float(v) for v in vals]
        return True
    except (TypeError, ValueError):
        return False


def applicability(name: str, payload: dict) -> dict[str, Any]:
    """Decide whether a checker can be applied to ``payload`` (Q5)."""
    spec = CHECKER_SPECS.get(name)
    if spec is None:
        raise KeyError(f"unknown executable checker: {name!r} (available: {sorted(CHECKERS)})")
    field = spec["input_field"]
    is_dict = isinstance(payload, dict)
    applicable = False
    reason_missing = f"requires valid '{field}'"

    if not is_dict:
        return {"applicable": False, "required_field": field, "reason": "payload must be a JSON object"}

    if name in ("weights_sum", "probabilities_sum", "scores_range"):
        applicable = _is_num_list(payload.get(field), min_len=1)
        reason_missing = f"requires non-empty '{field}' of numeric values"
    elif name == "residual_whiteness":
        applicable = _is_num_list(payload.get(field), min_len=3)
        reason_missing = "requires non-empty 'residuals' with at least 3 numeric values"
    elif name == "ahp_consistency":
        mat = payload.get("matrix")
        applicable = (
            isinstance(mat, (list, tuple))
            and len(mat) >= 2
            and all(isinstance(r, (list, tuple)) and len(r) == len(mat) for r in mat)
        )
        reason_missing = "requires square n x n 'matrix' (n >= 2)"
    elif name == "optimization_feasibility":
        cons = payload.get("constraints")
        applicable = isinstance(cons, (list, tuple)) and len(cons) >= 1
        reason_missing = "requires non-empty 'constraints' list"
    elif name == "cv_leakage_and_metrics":
        yt, yp = payload.get("y_true"), payload.get("y_pred")
        applicable = _is_num_list(yt, min_len=2) and _is_num_list(yp, min_len=2) and len(yt) == len(yp)
        reason_missing = "requires equal-length numeric lists 'y_true' and 'y_pred' (len >= 2)"
    elif name == "network_metrics":
        nodes, edges = payload.get("nodes"), payload.get("edges")
        applicable = isinstance(nodes, (list, tuple)) and len(nodes) >= 1 and isinstance(edges, (list, tuple))
        reason_missing = "requires non-empty 'nodes' list and 'edges' list"
    elif name == "sensitivity_completeness":
        exps = payload.get("experiments")
        applicable = isinstance(exps, (list, tuple)) and len(exps) >= 1
        reason_missing = "requires non-empty 'experiments' list of parameter sweeps"
    elif name == "verify_paper_numbers":
        has_metrics = (isinstance(payload.get("metrics"), dict) and bool(payload.get("metrics"))) or bool(payload.get("metrics_path"))
        has_target = any(payload.get(k) for k in ("paper_text", "paper_path", "numbers_tex", "numbers_tex_path", "claims"))
        applicable = has_metrics and has_target
        reason_missing = "requires 'metrics'/'metrics_path' and at least one of 'paper_text', 'numbers_tex', or 'claims'"
    elif name == "mcm_tex_compliance":
        applicable = bool(payload.get("tex_text")) or bool(payload.get("tex_path"))
        reason_missing = "requires non-empty 'tex_text' or 'tex_path'"
    elif name == "pdf_limits":
        applicable = bool(payload.get("pdf_path")) or ("page_count" in payload and isinstance(payload.get("page_count"), int))
        reason_missing = "requires 'pdf_path' or integer 'page_count'"
    elif name == "figure_quality":
        applicable = (
            bool(payload.get("script_text"))
            or bool(payload.get("script_path"))
            or bool(payload.get("script_paths"))
            or bool(payload.get("pdf_paths"))
            or bool(payload.get("figures_dir"))
        )
        reason_missing = "requires 'script_text'/'script_path'/'script_paths' and/or 'pdf_paths'/'figures_dir'"

    return {
        "applicable": applicable,
        "required_field": field,
        "reason": spec["applicable_when"] if applicable else reason_missing,
    }


def run(name: str, payload: dict, *, rule_id: str = "") -> dict[str, Any]:
    """Execute the named checker, returning an evidence-bearing result dict."""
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
        try:
            result = fn(payload)
        except Exception as exc:
            result = {
                "kind": "executable", "status": "error", "severity": "error",
                "message": f"checker execution error: {exc}",
                "evidence": {},
                "executed_by": f"python:checks.registry:{name}",
            }
        result["evidence"] = {**result.get("evidence", {}), "applicability": app}
    if rule_id:
        result = {"rule_id": rule_id, **result}
    return result


__all__ = ["CHECKERS", "CHECKER_SPECS", "applicability", "run"]
