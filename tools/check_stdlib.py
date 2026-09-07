"""CLI for the stdlib self-audit — a SonarQube-style gate for the rules themselves.

Validates every .mdc rule (parse, required fields, id uniqueness, valid stage /
priority / status) and confirms rules/_index.json is fresh. Exit code 0 = clean,
1 = problems found. Run this in CI to keep the stdlib well-formed.

Usage
-----
    python tools/check_stdlib.py            # audit, human-readable (non-zero on problems)
    python tools/check_stdlib.py --fix      # rebuild rules/_index.json first
    python tools/check_stdlib.py --json     # raw JSON
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import gate, index  # noqa: E402


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Audit the stdlib rules and index.")
    p.add_argument("--fix", action="store_true", help="rebuild rules/_index.json before auditing")
    p.add_argument("--json", action="store_true", help="emit raw JSON")
    args = p.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    if args.fix:
        gate.rebuild_index_if_needed()

    res = gate.audit()
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        st = res["stats"]
        print(f"[check-stdlib] {st['total']} rules "
              f"(active {st['active']}, draft {st['draft']}, deprecated {st['deprecated']})")
        if res["ok"]:
            print("[check-stdlib] OK — all rules well-formed, index fresh")
        else:
            print(f"[check-stdlib] FAIL — {st['errors']} problem(s):")
            for e in res["errors"]:
                print("  - " + e)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
