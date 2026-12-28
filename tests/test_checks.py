"""Tests for L3 executable checkers (pure stdlib, deterministic)."""
from __future__ import annotations

import json
import os
import unittest

from checks import run
from tests._schema_validator import make_validator

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestEvidenceSchemaConformance(unittest.TestCase):
    """Every executable result must validate against specs/contracts/evidence.schema.json."""

    @classmethod
    def setUpClass(cls) -> None:
        with open(os.path.join(ROOT, "specs", "contracts", "evidence.schema.json"), encoding="utf-8") as fh:
            cls.v = make_validator(json.load(fh))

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

    def test_missing_weights_not_applicable(self) -> None:
        r = run("weights_sum", {})
        self.assertEqual(r["status"], "error")
        self.assertFalse(r["evidence"]["applicability"]["applicable"])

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


class TestQ3ExampleMatrix(unittest.TestCase):
    """Q3 acceptance: each L3 checker has >=3 real positive and negative cases."""

    CASES = {
        "weights_sum": {
            "pass": [{"weights": [1.0]}, {"weights": [0.5, 0.5]}, {"weights": [0.2, 0.3, 0.5]}],
            "fail": [{"weights": [0.9, 0.2]}, {"weights": [0.4, 0.4]}, {"weights": [-0.1, 0.5]}],
        },
        "probabilities_sum": {
            "pass": [{"probabilities": [1.0]}, {"probabilities": [0.1, 0.9]}, {"probabilities": [0.25, 0.25, 0.5]}],
            "fail": [{"probabilities": [0.3, 0.3]}, {"probabilities": [0.5, 0.6]}, {"probabilities": [-0.2, 0.7]}],
        },
        "scores_range": {
            "pass": [{"values": [0.0]}, {"values": [0.2, 0.8]}, {"values": [0.0, 0.5, 1.0]}],
            "fail": [{"values": [-0.01, 0.5]}, {"values": [0.2, 1.01]}, {"values": [2.0], "lo": -1.0, "hi": 1.0}],
        },
        "residual_whiteness": {
            "pass": [
                {"residuals": [1, -1, 2, -2, -1, 1, 2, -2, 1, -1, -2, 2]},
                {"residuals": [-0.731272, 0.694867, 0.527549, -0.489862, -0.00913, -0.101018, 0.303186, 0.577447, -0.812281, -0.943305, 0.67153, -0.134466]},
                {"residuals": [0.3, -1.2, 0.8, 1.7, -0.5, -1.8, 1.1, 0.2, -0.9, 1.5, -0.3, -1.0]},
            ],
            "fail": [
                {"residuals": list(range(1, 19))},
                {"residuals": [0.0] * 8},
                {"residuals": [1, 2, 3, 4, 5, 6, 7, 8, 9]},
            ],
        },
    }

    def test_each_checker_has_three_pass_and_three_fail_examples(self) -> None:
        for checker, expected in self.CASES.items():
            with self.subTest(checker=checker):
                self.assertGreaterEqual(len(expected["pass"]), 3)
                self.assertGreaterEqual(len(expected["fail"]), 3)
                self.assertTrue(all(run(checker, payload)["status"] == "pass" for payload in expected["pass"]))
                self.assertTrue(all(run(checker, payload)["status"] == "fail" for payload in expected["fail"]))


class TestQ5Applicability(unittest.TestCase):
    """Q5: applicability is explicit, correct, and retained in the evidence."""

    def test_each_checker_applicable_to_its_required_payload(self) -> None:
        payloads = {
            "weights_sum": {"weights": [0.5, 0.5]},
            "probabilities_sum": {"probabilities": [0.5, 0.5]},
            "scores_range": {"values": [0.5]},
            "residual_whiteness": {"residuals": [1.0, -1.0, 0.5]},
        }
        for checker, payload in payloads.items():
            with self.subTest(checker=checker):
                result = run(checker, payload)
                app = result["evidence"]["applicability"]
                self.assertTrue(app["applicable"])
                self.assertIn(app["required_field"], payload)

    def test_non_applicable_payload_returns_evidence_bearing_error(self) -> None:
        cases = (("weights_sum", {}), ("probabilities_sum", {"weights": [1.0]}),
                 ("scores_range", {"values": []}), ("residual_whiteness", {"residuals": [1.0, 2.0]}))
        for checker, payload in cases:
            with self.subTest(checker=checker):
                result = run(checker, payload, rule_id="cumcm.verify.0033")
                self.assertEqual(result["status"], "error")
                self.assertFalse(result["evidence"]["applicability"]["applicable"])
                self.assertEqual(result["rule_id"], "cumcm.verify.0033")


if __name__ == "__main__":
    unittest.main()
