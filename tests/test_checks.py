"""Tests for L3 executable checkers (pure stdlib, deterministic)."""
from __future__ import annotations

import json
import os
import unittest

from jsonschema import Draft202012Validator

from checks import run

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestEvidenceSchemaConformance(unittest.TestCase):
    """Every executable result must validate against specs/contracts/evidence.schema.json."""

    @classmethod
    def setUpClass(cls) -> None:
        with open(os.path.join(ROOT, "specs", "contracts", "evidence.schema.json"), encoding="utf-8") as fh:
            cls.v = Draft202012Validator(json.load(fh))

    def test_weights_sum_conforms(self) -> None:
        self.v.validate(run("weights_sum", {"weights": [0.4, 0.35, 0.25]}, rule_id="cumcm.model.0046"))

    def test_residual_whiteness_conforms(self) -> None:
        self.v.validate(run("residual_whiteness", {"residuals": [1.0, 1.0, 0.0, 0.0] * 4},
                            rule_id="cumcm.verify.0033"))

    def test_error_result_conforms(self) -> None:
        self.v.validate(run("residual_whiteness", {"residuals": [0.1, -0.1]}, rule_id="cumcm.verify.0033"))


class TestWeightsSum(unittest.TestCase):
    def test_pass(self) -> None:
        r = run("weights_sum", {"weights": [0.4, 0.35, 0.25]})
        self.assertEqual(r["status"], "pass")
        self.assertAlmostEqual(r["evidence"]["sum"], 1.0)
        self.assertEqual(r["kind"], "executable")

    def test_fail(self) -> None:
        r = run("weights_sum", {"weights": [0.7, 0.5, 0.3]})
        self.assertEqual(r["status"], "fail")
        self.assertGreater(r["evidence"]["diff"], 1e-6)

    def test_missing_weights_error(self) -> None:
        with self.assertRaises(ValueError):
            run("weights_sum", {})

    def test_rule_id_stamped(self) -> None:
        r = run("weights_sum", {"weights": [0.5, 0.5]}, rule_id="cumcm.model.0046")
        self.assertEqual(r["rule_id"], "cumcm.model.0046")


class TestProbabilitiesSum(unittest.TestCase):
    def test_pass(self) -> None:
        r = run("probabilities_sum", {"probabilities": [0.2, 0.3, 0.5]})
        self.assertEqual(r["status"], "pass")

    def test_fail(self) -> None:
        r = run("probabilities_sum", {"probabilities": [0.3, 0.3, 0.3]})
        self.assertEqual(r["status"], "fail")


class TestScoresRange(unittest.TestCase):
    def test_pass(self) -> None:
        r = run("scores_range", {"values": [0.2, 0.75, 0.9]})
        self.assertEqual(r["status"], "pass")

    def test_fail_out_of_bounds(self) -> None:
        r = run("scores_range", {"values": [0.2, 1.3]})
        self.assertEqual(r["status"], "fail")

    def test_dea_efficiency_bounds(self) -> None:
        r = run("scores_range", {"values": [0.8, 1.0], "lo": 0.0, "hi": 1.0})
        self.assertEqual(r["status"], "pass")


class TestResidualWhiteness(unittest.TestCase):
    def test_fail_autocorrelated(self) -> None:
        # Strong lag-1 autocorrelation -> not white noise.
        residuals = [1.0, 1.0, 1.0, 0.0, 0.0, 0.0] * 6
        r = run("residual_whiteness", {"residuals": residuals})
        self.assertEqual(r["status"], "fail")
        self.assertGreater(r["evidence"]["max_abs_acf"], r["evidence"]["threshold"])

    def test_small_sample_error(self) -> None:
        r = run("residual_whiteness", {"residuals": [0.1, -0.1]})
        self.assertEqual(r["status"], "error")

    def test_constant_residual_fail(self) -> None:
        r = run("residual_whiteness", {"residuals": [0.0, 0.0, 0.0, 0.0]})
        self.assertEqual(r["status"], "fail")


if __name__ == "__main__":
    unittest.main()
