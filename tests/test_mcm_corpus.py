"""Integration tests for the Step 4 57-rule core + MCM/ICM C/D/E corpus."""
from __future__ import annotations

import unittest

from checks import CHECKERS
from engine import gate, index, pipe, schema


class TestMcmCorpusCoverageAndIsolation(unittest.TestCase):
    def test_all_nine_stages_covered_for_mcm(self) -> None:
        for stage in index.STAGES:
            sel, _ = index.select_for_stage(stage, domain="mcm", track="C")
            self.assertGreaterEqual(len(sel), 1, f"stage {stage} has no always rules for mcm")

    def test_corpus_scale_and_quality_invariants(self) -> None:
        core_rules = index.query(domain="core", include_drafts=False)
        mcm_only = index.query(domain="mcm", include_core=False, include_drafts=False)
        self.assertGreaterEqual(len(core_rules), 35)
        self.assertGreaterEqual(len(mcm_only), 16)

        for meta in core_rules + mcm_only:
            r = schema.load(index.resolve_path(meta["path"]))
            self.assertIsNotNone(r)
            instructs = [a for a in r.actions if a.get("type") == "instruct"]
            self.assertGreaterEqual(len(instructs), 1, f"{r.id} missing instruct")
            self.assertGreaterEqual(len(r.examples), 1, f"{r.id} missing Bad->Good example")
            for chk in r.all_executable_checks():
                self.assertIn(chk, CHECKERS, f"{r.id} binds unknown L3 checker {chk}")

    def test_track_c_d_e_method_isolation_and_loading(self) -> None:
        # Track C loads xgboost on demand, never leaks Track D cascading failure or Track E AHP
        _, od_c = index.select_for_stage("model", domain="mcm", track="C")
        od_c_ids = {r["id"] for r in od_c}
        self.assertIn("core.model.0004", od_c_ids)  # XGBoost/LightGBM
        self.assertIn("core.model.0008", od_c_ids)  # SHAP/Ablation
        self.assertNotIn("core.model.0016", od_c_ids)  # Track D cascading failure
        self.assertNotIn("core.model.0020", od_c_ids)  # Track E AHP

        sel_c, _ = index.select_for_stage("model", domain="mcm", track="C", methods=["xgboost", "shap"])
        sel_c_ids = {r["id"] for r in sel_c}
        self.assertIn("core.model.0004", sel_c_ids)
        self.assertIn("core.model.0008", sel_c_ids)

        # Track D loads MILP / Network / Resilience on demand
        sel_d, _ = index.select_for_stage("model", domain="mcm", track="D", methods=["milp", "resilience"])
        sel_d_ids = {r["id"] for r in sel_d}
        self.assertIn("core.model.0012", sel_d_ids)  # MILP
        self.assertIn("core.model.0016", sel_d_ids)  # Resilience
        self.assertNotIn("core.model.0004", sel_d_ids)

        # Track E loads AHP / TOPSIS / System Dynamics Policy Simulation on demand
        sel_e, _ = index.select_for_stage("model", domain="mcm", track="E", methods=["ahp", "policy"])
        sel_e_ids = {r["id"] for r in sel_e}
        self.assertIn("core.model.0020", sel_e_ids)  # AHP
        self.assertIn("core.model.0022", sel_e_ids)  # Policy simulation
        self.assertNotIn("core.model.0016", sel_e_ids)

    def test_anti_ai_slop_gate(self) -> None:
        bad = "It is of paramount importance to delve into this multifaceted problem via a comprehensive framework."
        good = "Hub failure spikes once load exceeds 85% capacity; adding 4 backup links cuts loss by 34.2%."
        res_bad = gate.quality_gate(bad, stage="write", domain="mcm")
        res_good = gate.quality_gate(good, stage="write", domain="mcm")
        self.assertGreaterEqual(res_bad["summary"]["violation"], 1)
        self.assertEqual(res_good["summary"]["violation"], 0)

    def test_mcm_prompt_contains_no_raw_regex_and_has_english_chrome(self) -> None:
        out = pipe.render_stage("write", domain="mcm", track="E", methods=["memo"])
        self.assertIn("MATH-STDLIB", out)
        self.assertIn("mcm.write.0001", out)
        self.assertIn("mcm.write.0005", out)
        self.assertNotIn("pass_pattern", out)
        self.assertNotIn("fail_pattern", out)
        self.assertNotIn("delve into|rich tapestry", out)


if __name__ == "__main__":
    unittest.main()
