"""Unit tests for the MCM/ICM 7-dimension judging rubric, blind prompt compiler,
dual-track hard-veto scoring engine, Top-3 fix plan, and A/B comparison.
"""
from __future__ import annotations

import json
import os
import tempfile
import unittest

from engine import index, judge


def _make_report(scores: dict[str, float], *, track: str = "C", hard_gates_failed=None) -> dict:
    return {
        "track": track,
        "top_3_fatal_deductions": ["Summary could tighten hook", "Sensitivity could add 4th parameter", "Minor caption typo"],
        "accuracy_checks": {
            "units_and_magnitude": {"status": "pass", "evidence": "All outputs match physical units."},
            "limiting_cases": {"status": "pass", "evidence": "Zero-demand limit yields zero cost."},
            "independent_cross_check": {"status": "pass", "evidence": "Ridge and LightGBM agree on top-3 drivers."},
            "oos_and_calibration": {"status": "pass", "evidence": "90% conformal PI achieved 91.2% holdout coverage."},
            "historical_backtest": {"status": "pass", "evidence": "2020-2024 holdout reproduces trend."},
        },
        "hard_gates_failed": hard_gates_failed or [],
        "dimensions": {
            k: {"score": v, "evidence": f"Quoted manuscript evidence for {k} (score={v})."}
            for k, v in scores.items()
        },
        "overall_verdict": "Strong technical rigor and clear narrative.",
    }


ALL_3_5 = {
    "summary_sheet": 3.5,
    "framing_and_architecture": 3.5,
    "modeling_evolution": 3.5,
    "rigor_and_accuracy": 4.0,
    "verification_and_uplift": 3.5,
    "writing_visuals_memo": 3.5,
    "reflection_and_compliance": 4.0,
}


class TestMcmRubricAndJudge(unittest.TestCase):
    def test_rubric_weights_sum_to_one_and_linked_rules_exist(self) -> None:
        rb = judge.load_rubric()
        total_w = sum(float(d["weight"]) for d in rb["dimensions"])
        self.assertAlmostEqual(total_w, 1.0, places=6)
        self.assertEqual(len(rb["dimensions"]), 7)
        self.assertEqual(len(rb["accuracy_criteria"]), 5)
        self.assertEqual(rb["hard_veto_cap"], 54.0)

        all_ids = {r["id"] for r in index.query(include_drafts=False)}
        for d in rb["dimensions"]:
            for rid in d["linked_rules"]:
                self.assertIn(rid, all_ids, f"rubric dimension {d['id']} links unknown rule {rid}")

    def test_build_judge_prompt_single_and_ab_blind_for_tracks(self) -> None:
        for track in ("C", "D", "E"):
            single = judge.build_judge_prompt(track=track, mode="single", require_memo=(track == "E"))
            self.assertIn("3 Most Fatal Deductions FIRST", single["blind_judge_prompt"])
            self.assertIn("hard_gates_failed", single["blind_judge_prompt"])
            self.assertEqual(single["track"], track)
            if track == "E":
                self.assertIn("EXPLICITLY REQUIRES a Non-Technical Policy Memo", single["blind_judge_prompt"])

        ab = judge.build_judge_prompt(track="D", mode="ab_blind", problem_summary="Resilient transit network")
        self.assertIn("Double-Blind", ab["blind_judge_prompt"])
        self.assertIn("Paper A", ab["blind_judge_prompt"])
        self.assertIn("paper_a", ab["expected_output_schema"])
        self.assertIn("paper_b", ab["expected_output_schema"])

    def test_clean_score_maps_to_finalist_without_veto(self) -> None:
        rep = _make_report(ALL_3_5, track="C")
        scored = judge.score_report(rep, cp3_result={"status": "pass", "blocking_issues": []})
        self.assertFalse(scored["veto_triggered"])
        self.assertAlmostEqual(scored["raw_score_0_100"], 90.0, places=2)
        self.assertEqual(scored["effective_score_0_100"], scored["raw_score_0_100"])
        self.assertEqual(scored["effective_award_tier"]["id"], "F")

    def test_hard_veto_caps_high_raw_score_at_54_s_tier(self) -> None:
        rep = _make_report(ALL_3_5, track="C")
        scored = judge.score_report(
            rep,
            cp3_result={"status": "blocked", "blocking_issues": ["pdf_limits failed: total pages 26 exceeds strict limit 25"]},
            l3_results={"cv_leakage_and_metrics": {"status": "fail", "message": "temporal leakage"}},
        )
        self.assertTrue(scored["veto_triggered"])
        self.assertAlmostEqual(scored["raw_score_0_100"], 90.0, places=2)
        self.assertEqual(scored["raw_award_tier"]["id"], "F")
        self.assertEqual(scored["effective_score_0_100"], 54.0)
        self.assertEqual(scored["effective_award_tier"]["id"], "S")
        self.assertEqual(len(scored["veto_reasons"]), 2)
        # Priority 0 fix must be HARD_VETO_BLOCKER
        self.assertEqual(scored["top_fixes"][0]["priority"], 0)
        self.assertEqual(scored["top_fixes"][0]["dimension"], "HARD_VETO_BLOCKER")

    def test_top_fixes_sorted_by_recoverable_points_and_learn_suggestions(self) -> None:
        mixed = {
            "summary_sheet": 1.0,              # weight 0.20 -> recoverable 15.0 pts (#1)
            "framing_and_architecture": 3.0,   # weight 0.15 -> recoverable 3.75 pts
            "modeling_evolution": 2.0,         # weight 0.20 -> recoverable 10.0 pts (#2)
            "rigor_and_accuracy": 4.0,         # recoverable 0
            "verification_and_uplift": 2.0,    # weight 0.15 -> recoverable 7.5 pts (#3)
            "writing_visuals_memo": 3.0,       # recoverable 2.5 pts
            "reflection_and_compliance": 1.0,  # weight 0.05 -> recoverable 3.75 pts
        }
        scored = judge.score_report(_make_report(mixed, track="E"))
        fix_ids = [f["dimension"] for f in scored["top_fixes"]]
        self.assertEqual(fix_ids, ["summary_sheet", "modeling_evolution", "verification_and_uplift"])
        # All dimensions with score <= 2 should emit learn_lesson suggestions
        learn_stages = {s["arguments"]["stage"] for s in scored["learn_suggestions"]}
        self.assertTrue({"write", "model", "verify", "submit"}.issubset(learn_stages))

    def test_missing_evidence_rejected_anti_rubber_stamp(self) -> None:
        bad = _make_report(ALL_3_5)
        bad["dimensions"]["summary_sheet"]["evidence"] = "   "
        with self.assertRaises(ValueError):
            judge.score_report(bad, require_evidence=True)

    def test_ab_blind_comparison_and_save_path(self) -> None:
        # Paper A has higher raw score (90) but fails a hard veto -> capped at 54;
        # Paper B is clean H/M (75) -> Paper B wins on effective score!
        paper_a = _make_report(ALL_3_5, track="D", hard_gates_failed=["26 pages > 25 limit"])
        scores_b = {k: 3.0 for k in ALL_3_5}  # 75.0 clean M-tier
        paper_b = _make_report(scores_b, track="D")
        with tempfile.TemporaryDirectory() as td:
            out_path = os.path.join(td, "ab.json")
            ab = judge.score_ab_comparison(
                paper_a, paper_b, label_a="draft_v1", label_b="o_award_ref", save_path=out_path,
            )
            self.assertEqual(ab["raw_delta_a_minus_b"], 15.0)
            self.assertEqual(ab["effective_delta_a_minus_b"], -21.0)
            self.assertEqual(ab["winner"], "o_award_ref")
            self.assertTrue(os.path.isfile(out_path))
            with open(out_path, encoding="utf-8") as fh:
                loaded = json.load(fh)
            self.assertEqual(loaded["winner"], "o_award_ref")


if __name__ == "__main__":
    unittest.main()
