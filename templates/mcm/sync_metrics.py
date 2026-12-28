"""Sync solver `artifacts/metrics.json` -> `paper/numbers.tex` (Single Source of Truth).

Pure standard library. Converts nested numeric keys into clean LaTeX macros so
paper prose, tables, Summary Sheet, and Policy Memo never drift out of sync.

Usage:
    python templates/mcm/sync_metrics.py \
        --metrics artifacts/metrics.json \
        --out paper/numbers.tex
"""
from __future__ import annotations

import argparse
import json
import re
from typing import Dict, Tuple


def _to_macro_name(dotted_key: str) -> str:
    parts = [p for p in re.split(r"[^A-Za-z0-9]+", dotted_key) if p]
    camel = "".join(p[0].upper() + p[1:] for p in parts)
    # LaTeX macro names may only contain letters
    letters_only = re.sub(r"[^A-Za-z]", "", camel)
    return "Metric" + (letters_only or "Value")


def flatten_metrics(data: dict, prefix: str = "") -> Dict[str, Tuple[str, str]]:
    """Return {macro_name: (dotted_key, formatted_latex_value)}."""
    out: Dict[str, Tuple[str, str]] = {}
    for k, v in data.items():
        full = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            out.update(flatten_metrics(v, full))
        elif isinstance(v, bool):
            continue
        elif isinstance(v, int):
            out[_to_macro_name(full)] = (full, f"{v:,}")
        elif isinstance(v, float):
            out[_to_macro_name(full)] = (full, f"{v:.4g}")
    return out


def render_numbers_tex(metrics: dict) -> str:
    flat = flatten_metrics(metrics)
    lines = [
        "% Auto-generated from metrics.json by sync_metrics.py — DO NOT EDIT BY HAND.",
    ]
    for macro, (key, val) in sorted(flat.items()):
        lines.append(f"\\newcommand{{\\{macro}}}{{{val}}} % source: {key}")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--metrics", required=True, help="Path to solver metrics.json")
    p.add_argument("--out", required=True, help="Output path for numbers.tex")
    args = p.parse_args(argv)
    with open(args.metrics, encoding="utf-8") as fh:
        metrics = json.load(fh)
    tex = render_numbers_tex(metrics)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(tex)
    print(f"[sync_metrics] wrote {args.out} ({len(tex.splitlines()) - 1} macros)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
