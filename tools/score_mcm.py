"""CLI for MCM/ICM blind-judge prompt generation and dual-track report scoring.

Usage:
    # 1. Generate a ready-to-paste blind COMAP judge prompt for Track C/D/E
    python tools/score_mcm.py --prompt --track C --mode single
    python tools/score_mcm.py --prompt --track E --mode ab_blind --require-memo

    # 2. Score a judge JSON report (single or ab_blind) with optional L3/CP3 vetoes
    python tools/score_mcm.py --score judge_output.json --out scorecard.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import judge  # noqa: E402


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prompt", action="store_true", help="Print a blind-judge prompt for a fresh context")
    p.add_argument("--track", default="C", help="Competition track (C|D|E|A|B|F)")
    p.add_argument("--mode", choices=["single", "ab_blind"], default="single")
    p.add_argument("--problem", default="", help="Optional 1-3 line problem summary")
    p.add_argument("--require-memo", action="store_true", help="Require non-technical Policy Memo in rubric")
    p.add_argument("--score", default="", help="Path to judge JSON report to score")
    p.add_argument("--cp3", default="", help="Optional path to CP3 evaluation JSON (triggers veto if blocked)")
    p.add_argument("--out", default="", help="Optional path to save computed scorecard JSON")
    p.add_argument("--json", action="store_true", help="Emit structured JSON output")
    args = p.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    if args.prompt:
        bundle = judge.build_judge_prompt(
            track=args.track,
            mode=args.mode,
            problem_summary=args.problem,
            require_memo=args.require_memo,
        )
        if args.json:
            print(json.dumps(bundle, ensure_ascii=False, indent=2))
        else:
            print(bundle["blind_judge_prompt"])
        return 0

    if args.score:
        with open(args.score, encoding="utf-8") as fh:
            data = json.load(fh)
        cp3_res = None
        if args.cp3:
            with open(args.cp3, encoding="utf-8") as fh:
                cp3_res = json.load(fh)
        if "paper_a" in data and "paper_b" in data:
            scored = judge.score_ab_comparison(
                data["paper_a"],
                data["paper_b"],
                label_a=data.get("label_a", "paper_a"),
                label_b=data.get("label_b", "paper_b"),
                save_path=args.out or None,
            )
        else:
            scored = judge.score_report(data, cp3_result=cp3_res, save_path=args.out or None)
        if args.json or not args.out:
            print(json.dumps(scored, ensure_ascii=False, indent=2))
        else:
            if scored.get("mode") == "ab_blind":
                print(f"[score-mcm] ab_blind winner={scored['winner']} "
                      f"| raw_delta={scored['raw_delta_a_minus_b']:+.2f} "
                      f"| effective_delta={scored['effective_delta_a_minus_b']:+.2f} -> {args.out}")
            else:
                print(f"[score-mcm] raw={scored['raw_score_0_100']} ({scored['raw_award_tier']['id']}) "
                      f"| effective={scored['effective_score_0_100']} ({scored['effective_award_tier']['id']}) "
                      f"| veto={scored['veto_triggered']} -> {args.out}")
        return 0

    p.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
