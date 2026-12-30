"""MCM/ICM Blind-Judge Rubric Compiler & Dual-Track Scoring Engine.

Implements:
1. `build_judge_prompt(track, mode)`: compiles a ruthless, evidence-citing COMAP
   blind-review prompt for either `single` manuscript critique or `ab_blind`
   head-to-head comparison (e.g., against an O-award benchmark or no-stdlib run).
2. `score_report(report, ...)`: validates a 7-dimension judge JSON scorecard,
   computes `raw_score_0_100` AND hard-veto-capped `effective_score_0_100`
   (capped at 54.0 / S-tier whenever any Layer-1 L3 or CP3 gate fails), maps to
   COMAP award tiers (S/H/M/F/O), generates a leverage-sorted Top-3 Fix Plan,
   and emits ready-to-run `learn_lesson` suggestions for low-scoring dimensions.
3. `score_ab_comparison(paper_a, paper_b, ...)`: computes blinded A/B deltas and
   per-dimension gaps.

Pure Python standard library; zero external dependencies.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from engine import checkpoints

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUBRIC_PATH = os.path.join(ROOT, "benchmarks", "mcm_rubric.json")


def load_rubric(path: str = RUBRIC_PATH) -> Dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def map_award_tier(score: float, rubric: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    rb = rubric or load_rubric()
    for tier in rb["award_tiers"]:
        if score >= float(tier["min_score"]):
            return {"id": tier["id"], "label": tier["label"], "min_score": tier["min_score"]}
    last = rb["award_tiers"][-1]
    return {"id": last["id"], "label": last["label"], "min_score": last["min_score"]}


def build_judge_prompt(
    *,
    track: str = "C",
    mode: str = "single",
    problem_summary: str = "",
    require_memo: bool = False,
) -> Dict[str, Any]:
    """Compile a ready-to-paste blind COMAP judge prompt + strict JSON schema."""
    tr = (track or "C").strip().upper()
    if tr not in ("C", "D", "E", "A", "B", "F"):
        raise ValueError(f"unsupported track {track!r} (expected C, D, E, or A/B/F)")
    if mode not in ("single", "ab_blind"):
        raise ValueError(f"unsupported mode {mode!r} (expected 'single' or 'ab_blind')")

    rb = load_rubric()
    track_info = rb["track_uplift_criteria"].get(tr, {
        "label": f"MCM/ICM Track {tr}",
        "required_l3": ["sensitivity_completeness"],
        "optional_l3": [],
        "uplift_checklist": ["Quantified sensitivity with tipping points and clear model evolution."],
    })

    dim_lines = []
    for d in rb["dimensions"]:
        w_pct = int(round(d["weight"] * 100))
        dim_lines.append(
            f"- `{d['id']}` ({w_pct}% — {d['name']}): {d['description']}\n"
            f"  Anchors: 0={d['anchors']['0']} | 2={d['anchors']['2']} | 4={d['anchors']['4']}"
        )

    acc_lines = [f"- `{a['id']}` ({a['name']}): {a['description']}" for a in rb["accuracy_criteria"]]
    uplift_lines = [f"- {item}" for item in track_info["uplift_checklist"]]

    memo_note = (
        "This problem EXPLICITLY REQUIRES a Non-Technical Policy Memo / Letter — penalize `writing_visuals_memo` if absent or full of raw math jargon."
        if require_memo else
        "If the prompt requests a Memo/Letter, grade its executive clarity under `writing_visuals_memo`."
    )

    single_schema = {
        "track": tr,
        "top_3_fatal_deductions": [
            "Specific critical flaw #1 quoting exact page/section/number",
            "Specific critical flaw #2",
            "Specific critical flaw #3",
        ],
        "accuracy_checks": {a["id"]: {"status": "pass|weak|fail", "evidence": "quote/number"} for a in rb["accuracy_criteria"]},
        "hard_gates_failed": ["Leave empty [] if no hard violation; otherwise list exact breaches e.g. '26 pages > 25 limit', 'fabricated RMSE mismatch'"],
        "dimensions": {
            d["id"]: {"score": 0, "evidence": "Mandatory quoted excerpt + quantitative justification"}
            for d in rb["dimensions"]
        },
        "overall_verdict": "Concise 2-sentence COMAP panel verdict.",
    }

    if mode == "single":
        prompt = f"""# ROLE: Strict Independent COMAP MCM/ICM Judge ({track_info['label']})

You are an independent, skeptical COMAP Triage & Final Panel judge evaluating ONE manuscript in a fresh context.
Do NOT flatter the authors. Never award credit for prose claims ("we verified convergence", "error < 1e-6") unless backed by `metrics.json`, `checks_report.json`, or concrete reproducible evidence.

{('## Problem Context' + chr(10) + problem_summary.strip() + chr(10)) if problem_summary.strip() else ''}
## Mandatory Judging Protocol (Anti-Sycophancy Order)
1. **Find the 3 Most Fatal Deductions FIRST** before assigning any numeric score.
2. **Audit the 5 Falsifiable Accuracy Criteria** against the supplied `metrics.json` and `checks_report.json`:
{chr(10).join(acc_lines)}
3. **Check Layer-1 Hard Vetoes** (any failure caps the final effective score at 54 / S-tier):
   - Unreconciled / fabricated numbers vs `metrics.json`
   - Total PDF pages > 25 (strict cap including AI Use Report)
   - Anonymity leak (names, school, email before References)
   - Failed L3 math gate (data leakage, constraint violation, AHP CR >= 0.10, constant fake sensitivity)
   - Missing COMAP Report on Use of AI or blatant AI-slop filler
4. **Evaluate Track {tr} O-Award Uplift Criteria**:
{chr(10).join(uplift_lines)}
   {memo_note}
5. **Score All 7 Dimensions Strictly on 0–4 Scale** (0=absent/broken, 1=weak, 2=H-acceptable, 3=M-strong, 4=F/O-excellent). Every dimension MUST cite verbatim manuscript evidence:
{chr(10).join(dim_lines)}

## Required Output Format (Strict JSON — directly consumable by MCP `score_mcm_report`)
Return ONLY valid JSON matching this schema:
```json
{json.dumps(single_schema, ensure_ascii=False, indent=2)}
```
"""
        expected_schema = single_schema
    else:
        ab_schema = {
            "track": tr,
            "paper_a": single_schema,
            "paper_b": single_schema,
            "head_to_head_winner": "paper_a | paper_b | tie",
            "key_differentiators": [
                "Concrete dimension/evidence explaining why the winner beats the runner-up"
            ],
        }
        prompt = f"""# ROLE: Double-Blind COMAP MCM/ICM Comparative Judge ({track_info['label']})

You are comparing TWO anonymized manuscripts (**Paper A** and **Paper B**) for the SAME MCM/ICM problem (e.g., your draft vs an anonymized Outstanding benchmark paper, or with-stdlib vs without-stdlib).
You do NOT know which label corresponds to which pipeline. Judge strictly by quoted manuscript evidence and executed verification logs.

{('## Problem Context' + chr(10) + problem_summary.strip() + chr(10)) if problem_summary.strip() else ''}
## Mandatory Double-Blind Protocol
1. For EACH paper independently, list its **3 Most Fatal Deductions FIRST** before scoring.
2. Audit all **5 Falsifiable Accuracy Criteria** for both Paper A and Paper B:
{chr(10).join(acc_lines)}
3. Flag any **Layer-1 Hard Veto** (fabricated numbers, >25 pages, anonymity leak, data leakage, constraint/AHP failure).
4. Evaluate **Track {tr} O-Award Uplift**:
{chr(10).join(uplift_lines)}
   {memo_note}
5. Score all **7 Dimensions (0–4)** for Paper A and Paper B independently with mandatory verbatim quotes:
{chr(10).join(dim_lines)}
6. Name the overall `head_to_head_winner` and list concrete `key_differentiators`.

## Required Output Format (Strict JSON — pass `paper_a` & `paper_b` to MCP `score_mcm_report`)
Return ONLY valid JSON matching this schema:
```json
{json.dumps(ab_schema, ensure_ascii=False, indent=2)}
```
"""
        expected_schema = ab_schema

    return {
        "mode": mode,
        "track": tr,
        "track_label": track_info["label"],
        "hard_veto_cap": rb["hard_veto_cap"],
        "dimensions": rb["dimensions"],
        "accuracy_criteria": rb["accuracy_criteria"],
        "track_uplift_criteria": track_info,
        "blind_judge_prompt": prompt,
        "expected_output_schema": expected_schema,
    }


def _collect_veto_reasons(
    report: Dict[str, Any],
    *,
    cp3_result: Optional[Dict[str, Any]] = None,
    l3_results: Optional[Dict[str, Any]] = None,
    cp3_submission: Optional[Dict[str, Any]] = None,
) -> tuple[List[str], Optional[Dict[str, Any]]]:
    reasons: List[str] = []
    executed_cp3: Optional[Dict[str, Any]] = cp3_result

    if cp3_submission is not None:
        executed_cp3 = checkpoints.evaluate_checkpoint("CP3", cp3_submission)

    if isinstance(executed_cp3, dict) and executed_cp3.get("status") != "pass":
        issues = executed_cp3.get("blocking_issues") or [f"CP3 status={executed_cp3.get('status')}"]
        for iss in issues:
            reasons.append(f"CP3 veto: {iss}")

    if isinstance(l3_results, dict):
        for name, res in l3_results.items():
            if isinstance(res, dict) and res.get("status") != "pass":
                reasons.append(f"L3 veto ({name}): {res.get('message', res.get('status'))}")

    for flag in report.get("hard_gates_failed") or []:
        s = str(flag).strip()
        if s:
            reasons.append(f"Judge hard veto: {s}")

    # Also treat explicit fail on accuracy criteria (e.g. units/magnitude or leakage) as a warning/veto flag if compliance score == 0
    dims = report.get("dimensions") or {}
    comp = dims.get("reflection_and_compliance")
    if isinstance(comp, dict) and float(comp.get("score", 0)) == 0.0:
        reasons.append("Compliance veto: reflection_and_compliance scored 0/4 (hard format/page/anonymity breach)")

    # Deduplicate preserving order
    deduped: List[str] = []
    for r in reasons:
        if r not in deduped:
            deduped.append(r)
    return deduped, executed_cp3


def score_report(
    report: Dict[str, Any],
    *,
    cp3_result: Optional[Dict[str, Any]] = None,
    l3_results: Optional[Dict[str, Any]] = None,
    cp3_submission: Optional[Dict[str, Any]] = None,
    require_evidence: bool = True,
    save_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Validate and score one 7-dimension MCM judge report with hard-veto cap,
    leverage-sorted Top-3 Fix Plan, and learn_lesson suggestions.
    """
    if not isinstance(report, dict):
        raise ValueError("'report' must be a JSON object")
    dims_in = report.get("dimensions")
    if not isinstance(dims_in, dict):
        raise ValueError("'report.dimensions' must be a dict keyed by the 7 rubric dimension IDs")

    rb = load_rubric()
    cap = float(rb["hard_veto_cap"])
    track = str(report.get("track") or "C").strip().upper()

    dim_breakdown: List[Dict[str, Any]] = []
    raw_total = 0.0
    for dim_spec in rb["dimensions"]:
        did = dim_spec["id"]
        if did not in dims_in:
            raise ValueError(f"missing required rubric dimension: {did!r}")
        entry = dims_in[did]
        if isinstance(entry, (int, float)):
            score = float(entry)
            evidence = ""
        elif isinstance(entry, dict):
            if "score" not in entry:
                raise ValueError(f"dimension {did!r} missing 'score'")
            score = float(entry["score"])
            evidence = str(entry.get("evidence") or "").strip()
        else:
            raise ValueError(f"dimension {did!r} must be a dict {{score, evidence}}")

        if not (0.0 <= score <= 4.0):
            raise ValueError(f"dimension {did!r} score {score} out of range [0, 4]")
        if require_evidence and not evidence:
            raise ValueError(f"dimension {did!r} requires non-empty quoted 'evidence' (anti-rubber-stamp rule)")

        weight = float(dim_spec["weight"])
        exact_pts = weight * (score / 4.0) * 100.0
        weighted_pts = round(exact_pts, 2)
        recoverable_pts = round(weight * ((4.0 - score) / 4.0) * 100.0, 2)
        raw_total += exact_pts
        dim_breakdown.append({
            "id": did,
            "name": dim_spec["name"],
            "stage": dim_spec["stage"],
            "weight": weight,
            "score": score,
            "weighted_points": weighted_pts,
            "recoverable_points": recoverable_pts,
            "linked_rules": dim_spec["linked_rules"],
            "evidence": evidence,
        })

    raw_score = round(raw_total, 2)
    veto_reasons, executed_cp3 = _collect_veto_reasons(
        report, cp3_result=cp3_result, l3_results=l3_results, cp3_submission=cp3_submission,
    )
    veto_triggered = len(veto_reasons) > 0
    effective_score = min(raw_score, cap) if veto_triggered else raw_score

    raw_tier = map_award_tier(raw_score, rb)
    effective_tier = map_award_tier(effective_score, rb)

    # Top-3 high-leverage revision plan (hard vetoes first as Priority 0, then sorted by recoverable_points)
    top_fixes: List[Dict[str, Any]] = []
    if veto_triggered:
        top_fixes.append({
            "priority": 0,
            "dimension": "HARD_VETO_BLOCKER",
            "recoverable_points": round(max(0.0, raw_score - effective_score), 2),
            "action": "Resolve Layer-1 hard gate veto(s) immediately to unlock full score ceiling.",
            "reasons": veto_reasons,
            "linked_rules": ["core.verify.0001", "core.verify.0002", "mcm.submit.0001"],
        })

    ranked_dims = sorted(
        [d for d in dim_breakdown if d["recoverable_points"] > 0],
        key=lambda d: (-d["recoverable_points"], d["score"], d["id"]),
    )
    for idx, d in enumerate(ranked_dims[:3], start=1):
        top_fixes.append({
            "priority": idx,
            "dimension": d["id"],
            "name": d["name"],
            "current_score": d["score"],
            "recoverable_points": d["recoverable_points"],
            "stage": d["stage"],
            "linked_rules": d["linked_rules"],
            "judge_evidence": d["evidence"],
            "action": f"Re-run MCP `get_stage_guidance(stage='{d['stage']}', domain='mcm', track='{track}')` and address judge deductions in `{d['id']}`.",
        })

    # Self-learning loop suggestions for low-scoring dimensions (score <= 2)
    learn_suggestions: List[Dict[str, Any]] = []
    for d in ranked_dims:
        if d["score"] <= 2.0:
            learn_suggestions.append({
                "tool": "learn_lesson",
                "arguments": {
                    "kind": "failure",
                    "domain": "mcm",
                    "stage": d["stage"],
                    "name": f"Track {track} {d['id']} gap",
                    "evidence": (d["evidence"] or f"Scored {d['score']}/4 on {d['id']}")[:180],
                    "apply": False,
                },
            })

    # Accuracy criteria summary
    acc_in = report.get("accuracy_checks") or {}
    acc_summary = {
        a["id"]: acc_in.get(a["id"], {"status": "unchecked", "evidence": ""})
        for a in rb["accuracy_criteria"]
    }

    result: Dict[str, Any] = {
        "schema_version": 1,
        "mode": "single",
        "track": track,
        "raw_score_0_100": raw_score,
        "effective_score_0_100": effective_score,
        "raw_award_tier": raw_tier,
        "effective_award_tier": effective_tier,
        "veto_triggered": veto_triggered,
        "hard_veto_cap": cap,
        "veto_reasons": veto_reasons,
        "top_3_fatal_deductions": report.get("top_3_fatal_deductions") or [],
        "accuracy_checks": acc_summary,
        "dimensions": dim_breakdown,
        "top_fixes": top_fixes,
        "learn_suggestions": learn_suggestions,
        "overall_verdict": report.get("overall_verdict", ""),
    }
    if executed_cp3 is not None:
        result["cp3_status"] = executed_cp3.get("status")

    if save_path:
        parent = os.path.dirname(os.path.abspath(save_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(save_path, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
            fh.write("\n")

    return result


def score_ab_comparison(
    paper_a: Dict[str, Any],
    paper_b: Dict[str, Any],
    *,
    label_a: str = "paper_a",
    label_b: str = "paper_b",
    cp3_a: Optional[Dict[str, Any]] = None,
    cp3_b: Optional[Dict[str, Any]] = None,
    l3_a: Optional[Dict[str, Any]] = None,
    l3_b: Optional[Dict[str, Any]] = None,
    require_evidence: bool = True,
    save_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Score two blinded manuscripts and compute per-dimension + overall A minus B deltas."""
    res_a = score_report(paper_a, cp3_result=cp3_a, l3_results=l3_a, require_evidence=require_evidence)
    res_b = score_report(paper_b, cp3_result=cp3_b, l3_results=l3_b, require_evidence=require_evidence)

    dims_a = {d["id"]: d for d in res_a["dimensions"]}
    dims_b = {d["id"]: d for d in res_b["dimensions"]}
    dim_deltas = []
    for did, da in dims_a.items():
        db = dims_b[did]
        delta_pts = round(da["weighted_points"] - db["weighted_points"], 2)
        dim_deltas.append({
            "id": did,
            "name": da["name"],
            f"{label_a}_score": da["score"],
            f"{label_b}_score": db["score"],
            "delta_points": delta_pts,
            "winner": label_a if delta_pts > 0 else (label_b if delta_pts < 0 else "tie"),
        })

    raw_delta = round(res_a["raw_score_0_100"] - res_b["raw_score_0_100"], 2)
    eff_delta = round(res_a["effective_score_0_100"] - res_b["effective_score_0_100"], 2)
    winner = label_a if eff_delta > 0 else (label_b if eff_delta < 0 else "tie")

    out = {
        "schema_version": 1,
        "mode": "ab_blind",
        "track": res_a["track"],
        "labels": {"a": label_a, "b": label_b},
        "winner": winner,
        "raw_delta_a_minus_b": raw_delta,
        "effective_delta_a_minus_b": eff_delta,
        "dimension_deltas": dim_deltas,
        label_a: res_a,
        label_b: res_b,
    }
    if save_path:
        parent = os.path.dirname(os.path.abspath(save_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(save_path, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
    return out
