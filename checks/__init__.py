"""L3 executable checkers: real, deterministic, evidence-bearing validation.

Each checker consumes a structured payload and returns a result conforming to
``specs/contracts/evidence.schema.json`` (kind=executable). These are the
"constraints that catch a ruined paper" — weight/probability normalization,
TOPSIS/DEA ranges, and residual white-noise — implemented with only the Python
stdlib so they run anywhere (including CI) with no extra dependencies.
"""
from checks.registry import CHECKERS, CHECKER_SPECS, applicability, run

__all__ = ["CHECKERS", "CHECKER_SPECS", "applicability", "run"]
