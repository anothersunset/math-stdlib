"""CLI for the output quality gate: static-analyze an artifact against the rules.

This is the feedback-loop entry point that lets you (or your CI) check a
produced answer / section / file against every rule's `check` gate, without
running the model. Exit code is 0 when there are no violations, 1 otherwise.

Usage
-----
    python tools/quality_gate.py --file result.txt --stage verify
    python tools/quality_gate.py --text "已知：...；约束：..." --stage read_prob
    python tools/quality_gate.py --file paper.md --min-priority P0
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import gate  # noqa: E402


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Run the stdlib rule checks against an artifact.")
    p.add_argument("--file", help="path to the artifact/text to analyze (UTF-8)")
    p.add_argument("--text", help="inline text to analyze (alternative to --file)")
    p.add_argument("--stage", help="only rules for this pipeline stage")
    p.add_argument("--domain", default="cumcm")
    p.add_argument("--min-priority", help="only rules at or above this priority")
    p.add_argument("--include-drafts", action="store_true")
    p.add_argument("--json", action="store_true", help="emit raw JSON")
    args = p.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    if args.file:
        try:
            with open(args.file, encoding="utf-8") as fh:
                text = fh.read()
        except OSError as e:
            print(f"error reading {args.file}: {e}", file=sys.stderr)
            return 2
    elif args.text:
        text = args.text
    else:
        print("provide --file or --text", file=sys.stderr)
        return 2

    res = gate.quality_gate(text, stage=args.stage, domain=args.domain,
                            include_drafts=args.include_drafts,
                            min_priority=args.min_priority)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        s = res["summary"]
        print(f"[quality-gate] rules {s['total']} | pass {s['pass']} | "
              f"missing {s['missing']} | violation {s['violation']}")
        for r in res["rules"]:
            mark = {"pass": "ok ", "missing": "warn", "violation": "FAIL"}[r["status"]]
            print(f"  [{mark}] {r['id']} ({r['priority']}) {r['title']}")
            for c in r["checks"]:
                if c["status"] != "pass":
                    print(f"       - {c['status']}: {c['message'] or c['fail_pattern']}")
    return 1 if s["violation"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
