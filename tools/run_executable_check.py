"""Run a single L3 executable checker against a structured payload.

This is the entry point (and later an MCP tool) that turns the rule's
``kind: executable`` checks into deterministic, evidence-bearing validation —
unlike the heuristic (regex) gate, this actually verifies the math.

    python tools/run_executable_check.py --checker weights_sum \
        --input '{"weights":[0.4,0.35,0.25]}' --rule-id cumcm.model.0052 --json

Exit code: 0 = pass, 1 = fail, 2 = usage/error.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from checks import CHECKERS, run  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checker", required=True, help="checker name (see checks.basic)")
    p.add_argument("--input", required=True, help="JSON payload object for the checker")
    p.add_argument("--rule-id", default="", help="optional rule_id to stamp onto the result")
    p.add_argument("--json", action="store_true", help="emit raw JSON")
    args = p.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    try:
        payload = json.loads(args.input)
    except ValueError as e:
        print(f"--input is not valid JSON: {e}", file=sys.stderr)
        return 2
    if not isinstance(payload, dict):
        print("--input must be a JSON object", file=sys.stderr)
        return 2

    try:
        result = run(args.checker, payload, rule_id=args.rule_id)
    except KeyError as e:
        print(str(e), file=sys.stderr)
        print("available:", ", ".join(sorted(CHECKERS)), file=sys.stderr)
        return 2
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"{result.get('status')}: {result.get('message')}")

    return 0 if result.get("status") == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
