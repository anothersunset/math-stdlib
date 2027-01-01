"""Contract tests: specs/contracts/*.schema.json validate real shapes.

Backed by jsonschema; evidence.schema.json is validated directly, and
result.schema.json resolves its $ref to the local evidence schema via a
RefResolver store (keeps the test offline).
"""
from __future__ import annotations

import json
import os
import unittest

from tests._schema_validator import make_validator

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTRACTS = os.path.join(ROOT, "specs", "contracts")

EVIDENCE_URL = "https://raw.githubusercontent.com/anothersunset/math-stdlib/main/specs/contracts/evidence.schema.json"


def _load(name: str) -> dict:
    with open(os.path.join(CONTRACTS, name), encoding="utf-8") as fh:
        return json.load(fh)


VALID_EVIDENCE = {
    "schema_version": 1,
    "rule_id": "cumcm.verify.0033",
    "stage": "verify",
    "kind": "executable",
    "status": "fail",
    "severity": "error",
    "message": "residual not white noise",
    "confidence": 0.9,
    "executed_by": "python:scipy.stats.ljung_box",
    "evidence": {"p_value": 0.03, "lag": 12},
}


class TestEvidenceContract(unittest.TestCase):
    def setUp(self) -> None:
        self.v = make_validator(_load("evidence.schema.json"))

    def test_valid_evidence_passes(self) -> None:
        self.v.validate(VALID_EVIDENCE)

    def test_multi_domain_rule_ids_pass(self) -> None:
        for rid in ("core.verify.0001", "mcm.submit.0001", "cumcm.verify.0033"):
            self.v.validate(dict(VALID_EVIDENCE, rule_id=rid))

    def test_minimal_valid_passes(self) -> None:
        self.v.validate(
            {"rule_id": "cumcm.verify.0033", "kind": "heuristic", "status": "missing", "message": "x"}
        )

    def test_bad_stage_rejected(self) -> None:
        bad = dict(VALID_EVIDENCE, stage="nope")
        with self.assertRaises(Exception):
            self.v.validate(bad)

    def test_bad_kind_rejected(self) -> None:
        bad = dict(VALID_EVIDENCE, kind="regex")
        with self.assertRaises(Exception):
            self.v.validate(bad)

    def test_bad_status_rejected(self) -> None:
        bad = dict(VALID_EVIDENCE, status="verified_pass")
        with self.assertRaises(Exception):
            self.v.validate(bad)

    def test_bad_rule_id_rejected(self) -> None:
        bad = dict(VALID_EVIDENCE, rule_id="cumcm.verify.33")
        with self.assertRaises(Exception):
            self.v.validate(bad)


class TestResultContract(unittest.TestCase):
    def setUp(self) -> None:
        ev = _load("evidence.schema.json")
        self.schema = _load("result.schema.json")
        self.v = make_validator(self.schema, store={EVIDENCE_URL: ev})

    def test_valid_result_passes(self) -> None:
        sample = {
            "schema_version": 1,
            "summary": {"total": 1, "pass": 0, "missing": 0, "violation": 1},
            "overall": "violation",
            "checks": [{"rule_id": "cumcm.verify.0033", "kind": "executable", "status": "fail", "message": "x"}],
            "input": {"stage": "verify", "domain": "cumcm"},
        }
        self.v.validate(sample)

    def test_missing_summary_rejected(self) -> None:
        sample = {"schema_version": 1, "checks": [], "input": {}}
        with self.assertRaises(Exception):
            self.v.validate(sample)

    def test_bad_check_status_rejected(self) -> None:
        sample = {
            "schema_version": 1,
            "summary": {"total": 1, "pass": 0, "missing": 0, "violation": 0},
            "overall": "pass",
            "checks": [{"rule_id": "cumcm.verify.0033", "kind": "heuristic", "status": "not-a-status", "message": "x"}],
            "input": {"stage": "verify"},
        }
        with self.assertRaises(Exception):
            self.v.validate(sample)


if __name__ == "__main__":
    unittest.main()
