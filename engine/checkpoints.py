"""Human-in-the-loop hard-blocking checkpoints (CP1, CP2, CP3) for MCM/ICM workflows.

Enforces three mandatory human review gates:
- CP1 (after read_prob -> model): Problem & Modeling Architecture Decision Card
- CP2 (after solve -> verify -> optimality): Numerical Results & L3 Verification Gate
- CP3 (after write -> typeset -> submit): Final Paper Provenance & Strict <=25-Page Gate

Unlike prose checklists, `evaluate_checkpoint` directly executes bound L3 checkers
(sensitivity_completeness, verify_paper_numbers, mcm_tex_compliance, pdf_limits,
and track-specific mathematical checks) and returns `status="blocked"` whenever
hard criteria or execution evidence are missing or failing.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from checks import CHECKERS, run as run_check

TRACK_RECOMMENDED_L3: Dict[str, List[str]] = {
    "C": ["cv_leakage_and_metrics", "residual_whiteness", "sensitivity_completeness"],
    "D": ["optimization_feasibility", "network_metrics", "sensitivity_completeness"],
    "E": ["ahp_consistency", "weights_sum", "scores_range", "sensitivity_completeness"],
    "A": ["residual_whiteness", "sensitivity_completeness"],
    "B": ["optimization_feasibility", "sensitivity_completeness"],
    "F": ["weights_sum", "scores_range", "sensitivity_completeness"],
}

TRACK_CP1_PROMPTS: Dict[str, List[str]] = {
    "C": [
        "Is the train/validation/test split strictly leak-free (temporal split if time-indexed, group split if entity-grouped)?",
        "Does our Enhanced Model add genuine explanatory/causal/uncertainty insight over the Baseline (not just stacking black-box models)?",
        "Are all data anomalies, missingness patterns, and feature definitions grounded directly in the supplied dataset?",
    ],
    "D": [
        "Are network nodes, edge weights, and hard operational constraints faithful to the prompt without silently relaxing bottlenecks?",
        "Do we have both an exact/analytical baseline (or lower bound) and a scalable Enhanced Model + robustness/cascading-failure experiment?",
    ],
    "E": [
        "Is the sustainability indicator hierarchy non-overlapping, quantifiable, and direction-aligned (cost vs benefit)?",
        "Does our model go beyond static scoring to dynamic scenario/policy simulation with explicit multi-stakeholder trade-offs and a clear Policy Memo angle?",
    ],
}

CHECKPOINT_CARDS: Dict[str, Dict[str, Any]] = {
    "CP1": {
        "checkpoint": "CP1",
        "name": "Problem Formulation & Modeling Architecture Decision Card",
        "trigger_after_stages": ["read_prob", "model"],
        "purpose": "Prevent committing 40+ hours to a mediocre or misaligned model before coding.",
        "hard_exit_criteria": [
            "Explicit track identification (C / D / E) and concise problem restatement faithful to prompt",
            "At least 2 candidate model families compared with pros/cons and clear selection justification",
            "Explicit Model Evolution roadmap: Baseline Model -> Enhanced/Coupled Model",
            "At least 2 core assumptions, EACH paired with an explicit defensible justification",
            "Clear decision variables, objectives, and hard vs soft constraints",
            "At least 1 planned registered L3 executable checker for CP2",
        ],
        "submission_template": {
            "track": "C | D | E",
            "problem_restatement": "1-paragraph faithful translation of inputs, goals, constraints, deliverables",
            "candidate_models": [
                {"name": "Model A", "pros": "...", "cons": "..."},
                {"name": "Model B", "pros": "...", "cons": "..."},
            ],
            "selected_model": "Model B",
            "selection_reason": "Why Model B fits problem physics/data structure better",
            "model_evolution": {"baseline": "...", "enhanced": "..."},
            "assumptions": [
                {"assumption": "...", "justification": "..."},
                {"assumption": "...", "justification": "..."},
            ],
            "variables_and_constraints": "Symbols, units, objective, hard/soft constraints",
            "planned_l3_checks": ["cv_leakage_and_metrics", "sensitivity_completeness"],
        },
    },
    "CP2": {
        "checkpoint": "CP2",
        "name": "Numerical Results & L3 Verification Gate",
        "trigger_after_stages": ["solve", "verify", "optimality"],
        "purpose": "Eliminate Verification Theater: no prose writing begins until code actually runs, metrics.json exists, and L3 math checks pass.",
        "hard_exit_criteria": [
            "Non-empty machine-readable metrics dict (from artifacts/metrics.json) produced by solver code",
            "Real code execution log / command stdout evidence attached (blocks unexecuted prose claims)",
            "Quantitative Baseline vs Enhanced model comparison recorded",
            "At least 1 domain L3 executable checker executed and passed with 0 failed/error checks",
            "sensitivity_completeness L3 check executed and passed (>= 2 parameters x >= 3 levels, non-constant)",
        ],
        "submission_template": {
            "metrics": {"baseline_rmse": 2.41, "enhanced_rmse": 1.82},
            "code_run_log": "python src/run_all.py -> exit 0, wrote artifacts/metrics.json",
            "baseline_comparison": "Enhanced reduces RMSE by 24.5% vs Baseline (2.41 -> 1.82)",
            "l3_inputs": {
                "cv_leakage_and_metrics": {"y_true": [1, 2, 3], "y_pred": [1.1, 1.9, 3.0], "train_ids": [1, 2], "test_ids": [3, 4]},
            },
            "sensitivity_experiments": [
                {"param": "lambda", "levels": [0.8, 1.0, 1.2], "outputs": [1.91, 1.82, 1.88]},
                {"param": "horizon", "levels": [5, 10, 15], "outputs": [1.70, 1.82, 1.98]},
            ],
        },
    },
    "CP3": {
        "checkpoint": "CP3",
        "name": "Final Paper Provenance, Visual QA & Strict 25-Page Submission Gate",
        "trigger_after_stages": ["write", "typeset", "submit"],
        "purpose": "Guarantee zero fabricated numbers, zero anonymity leaks, 1:1 vector graphics passing L3 figure_quality + Visual QA, AI Use Report presence, and strict <= 25 total PDF pages.",
        "hard_exit_criteria": [
            "verify_paper_numbers L3 check passed (metrics.json / numbers.tex reconciled with paper)",
            "mcm_tex_compliance L3 check passed (anonymous, no TODO/??/broken refs, vector figures, Summary/TOC/References/AI Report present, no raw code dump)",
            "figure_quality L3 check passed (1:1 print width, pdf.fonttype=42, no jet/rainbow, no bitmap savefig, true vector PDFs, all referenced figures exist)",
            "pdf_limits L3 check passed (strict <= 25 total PDF pages including AI Use Report, <= 20 MB)",
            "visual_qa_checked confirmed after inspecting every rendered PNG in artifacts/fig_previews/ against the 6-point Visual QA checklist",
            "Summary Sheet verified to fit cleanly on Page 1 with hook, methods, quantitative results, and sensitivity",
            "COMAP Report on Use of AI reviewed and verified accurate",
        ],
        "submission_template": {
            "number_provenance": {"metrics": {}, "paper_text": "...", "claims": []},
            "tex_compliance": {"tex_text": "...", "require_toc": True, "require_ai_report": True, "require_memo": False},
            "figure_quality": {"script_paths": ["src/make_figures.py"], "figures_dir": "figures", "tex_path": "paper/main.tex"},
            "pdf_limits": {"pdf_path": "paper/main.pdf", "max_pages": 25, "max_mb": 20.0},
            "visual_qa_checked": True,
            "summary_sheet_checked": True,
            "ai_report_checked": True,
        },
    },
}


def get_checkpoint_card(checkpoint: str, *, domain: str = "mcm", track: Optional[str] = None) -> Dict[str, Any]:
    """Return the structured Human-in-the-Loop card for CP1, CP2, or CP3."""
    cp = (checkpoint or "").strip().upper()
    if cp not in CHECKPOINT_CARDS:
        raise ValueError(f"unknown checkpoint {checkpoint!r} (expected CP1, CP2, or CP3)")
    card = dict(CHECKPOINT_CARDS[cp])
    card["domain"] = domain
    tr = (track or "").strip().upper()
    if tr:
        card["track"] = tr
        if cp == "CP3":
            card["recommended_l3_checks"] = ["verify_paper_numbers", "mcm_tex_compliance", "figure_quality", "pdf_limits"]
        else:
            card["recommended_l3_checks"] = TRACK_RECOMMENDED_L3.get(tr, ["sensitivity_completeness"])
        if cp == "CP1" and tr in TRACK_CP1_PROMPTS:
            card["human_review_prompts"] = TRACK_CP1_PROMPTS[tr]
    else:
        card["recommended_l3_checks"] = ["sensitivity_completeness", "verify_paper_numbers", "mcm_tex_compliance", "figure_quality", "pdf_limits"]
    return card


def evaluate_checkpoint(checkpoint: str, submission: dict, *, track: Optional[str] = None) -> Dict[str, Any]:
    """Run hard-blocking evaluation for CP1, CP2, or CP3.

    Returns `{checkpoint, status: 'pass'|'blocked', passed_criteria, blocking_issues, l3_results}`.
    """
    cp = (checkpoint or "").strip().upper()
    if cp not in CHECKPOINT_CARDS:
        raise ValueError(f"unknown checkpoint {checkpoint!r} (expected CP1, CP2, or CP3)")
    if not isinstance(submission, dict):
        raise ValueError("'submission' must be a JSON object")

    passed: List[str] = []
    blocking: List[str] = []
    l3_results: Dict[str, Any] = {}

    if cp == "CP1":
        tr = (submission.get("track") or track or "").strip().upper()
        if tr in ("A", "B", "C", "D", "E", "F"):
            passed.append(f"track identified: {tr}")
        else:
            blocking.append("missing or invalid 'track' (expected A..F, primary C/D/E)")

        if str(submission.get("problem_restatement") or "").strip():
            passed.append("problem_restatement provided")
        else:
            blocking.append("missing 'problem_restatement'")

        cands = submission.get("candidate_models")
        if isinstance(cands, list) and len(cands) >= 2 and str(submission.get("selection_reason") or "").strip():
            passed.append(f"{len(cands)} candidate models compared with selection_reason")
        else:
            blocking.append("require >= 2 'candidate_models' plus non-empty 'selection_reason'")

        evo = submission.get("model_evolution")
        if isinstance(evo, dict) and str(evo.get("baseline") or "").strip() and str(evo.get("enhanced") or "").strip():
            passed.append("model_evolution (baseline -> enhanced) defined")
        else:
            blocking.append("missing 'model_evolution' with both 'baseline' and 'enhanced'")

        assumps = submission.get("assumptions")
        if (
            isinstance(assumps, list)
            and len(assumps) >= 2
            and all(isinstance(a, dict) and str(a.get("assumption") or "").strip() and str(a.get("justification") or "").strip() for a in assumps)
        ):
            passed.append(f"{len(assumps)} justified assumptions listed")
        else:
            blocking.append("require >= 2 'assumptions', each with both 'assumption' and 'justification'")

        if str(submission.get("variables_and_constraints") or "").strip():
            passed.append("variables_and_constraints specified")
        else:
            blocking.append("missing 'variables_and_constraints'")

        planned = submission.get("planned_l3_checks") or []
        valid_planned = [c for c in planned if c in CHECKERS]
        if valid_planned:
            passed.append(f"planned_l3_checks registered: {valid_planned}")
        else:
            blocking.append(f"require >= 1 registered checker in 'planned_l3_checks' (available: {sorted(CHECKERS)})")

    elif cp == "CP2":
        metrics = submission.get("metrics")
        has_metrics = (isinstance(metrics, dict) and bool(metrics)) or bool(submission.get("metrics_path"))
        if has_metrics:
            passed.append("metrics source provided")
        else:
            blocking.append("missing solver-generated 'metrics' or 'metrics_path'")

        if str(submission.get("code_run_log") or "").strip():
            passed.append("code_run_log execution evidence provided")
        else:
            blocking.append("missing 'code_run_log' (no execution log -> prose-only verification blocked)")

        if str(submission.get("baseline_comparison") or "").strip():
            passed.append("baseline_comparison recorded")
        else:
            blocking.append("missing quantitative 'baseline_comparison'")

        l3_inputs = submission.get("l3_inputs") or {}
        domain_passed = 0
        if isinstance(l3_inputs, dict) and l3_inputs:
            for cname, cpayload in l3_inputs.items():
                if cname not in CHECKERS:
                    blocking.append(f"unknown L3 checker in l3_inputs: {cname}")
                    continue
                res = run_check(cname, cpayload if isinstance(cpayload, dict) else {})
                l3_results[cname] = res
                if res["status"] == "pass":
                    domain_passed += 1
                else:
                    blocking.append(f"L3 checker '{cname}' failed ({res['status']}): {res['message']}")
        if domain_passed >= 1:
            passed.append(f"{domain_passed} domain L3 checker(s) executed and passed")
        else:
            blocking.append("require >= 1 executed and passing domain L3 checker in 'l3_inputs'")

        # Execute sensitivity_completeness directly
        sens_exps = submission.get("sensitivity_experiments")
        if sens_exps is not None:
            sens_payload = sens_exps if isinstance(sens_exps, dict) else {"experiments": sens_exps}
            sres = run_check("sensitivity_completeness", sens_payload)
            l3_results["sensitivity_completeness"] = sres
            if sres["status"] == "pass":
                passed.append("sensitivity_completeness executed and passed")
            else:
                blocking.append(f"sensitivity_completeness failed: {sres['message']}")
        elif "sensitivity_completeness" in l3_results and l3_results["sensitivity_completeness"]["status"] == "pass":
            passed.append("sensitivity_completeness passed via l3_inputs")
        else:
            blocking.append("missing 'sensitivity_experiments' (real multi-parameter sensitivity sweep required)")

    elif cp == "CP3":
        # 1. Single-Source-of-Truth number provenance
        np_payload = submission.get("number_provenance")
        if isinstance(np_payload, dict):
            nres = run_check("verify_paper_numbers", np_payload)
            l3_results["verify_paper_numbers"] = nres
            if nres["status"] == "pass":
                passed.append("verify_paper_numbers passed")
            else:
                blocking.append(f"verify_paper_numbers failed: {nres['message']}")
        else:
            blocking.append("missing 'number_provenance' payload for verify_paper_numbers")

        # 2. Objective LaTeX compliance
        tex_payload = submission.get("tex_compliance")
        if isinstance(tex_payload, dict):
            tres = run_check("mcm_tex_compliance", tex_payload)
            l3_results["mcm_tex_compliance"] = tres
            if tres["status"] == "pass":
                passed.append("mcm_tex_compliance passed")
            else:
                blocking.append(f"mcm_tex_compliance failed: {tres['message']}")
        else:
            blocking.append("missing 'tex_compliance' payload for mcm_tex_compliance")

        # 3. Publication figure quality (script AST + vector PDF MediaBox + LaTeX link check)
        fq_payload = submission.get("figure_quality")
        if isinstance(fq_payload, dict):
            fres = run_check("figure_quality", fq_payload)
            l3_results["figure_quality"] = fres
            if fres["status"] == "pass":
                passed.append("figure_quality passed")
            else:
                blocking.append(f"figure_quality failed: {fres['message']}")
        else:
            blocking.append("missing 'figure_quality' payload for L3 plotting script & vector PDF audit")

        # 4. Strict <= 25 total pages PDF check (enforced max_pages <= 25)
        pdf_payload = submission.get("pdf_limits")
        if isinstance(pdf_payload, dict):
            enforced_pdf = dict(pdf_payload)
            enforced_pdf["max_pages"] = min(int(enforced_pdf.get("max_pages", 25)), 25)
            pres = run_check("pdf_limits", enforced_pdf)
            l3_results["pdf_limits"] = pres
            if pres["status"] == "pass":
                passed.append(f"pdf_limits passed ({pres['evidence'].get('page_count')}/25 pages)")
            else:
                blocking.append(f"pdf_limits failed: {pres['message']}")
        else:
            blocking.append("missing 'pdf_limits' payload (strict <= 25 total PDF pages required)")

        if submission.get("visual_qa_checked") is True:
            passed.append("visual_qa_checked confirmed")
        else:
            blocking.append(
                "visual_qa_checked must be true after inspecting rendered PNGs in artifacts/fig_previews/ "
                "against the 6-point Visual QA checklist (render_fig_previews.py)"
            )

        if submission.get("summary_sheet_checked") is True:
            passed.append("summary_sheet_checked confirmed")
        else:
            blocking.append("summary_sheet_checked must be true after verifying Page 1 layout")

        if submission.get("ai_report_checked") is True:
            passed.append("ai_report_checked confirmed")
        else:
            blocking.append("ai_report_checked must be true after verifying COMAP AI Use Report")

    status = "pass" if not blocking else "blocked"
    return {
        "checkpoint": cp,
        "status": status,
        "passed_criteria": passed,
        "blocking_issues": blocking,
        "l3_results": l3_results,
    }
