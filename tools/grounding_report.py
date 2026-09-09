"""Ground the rule stdlib in real reference material.

Scans ``extracted_cumcm/`` (the extracted CUMCM corpus: method overview, official
template/style guides, a real 2023B pipeline, a validated paper.tex) and ranks,
for each rule, which real corpus file(s) best support it. This is the K1
"real-source grounding" harness: the output gives a candidate *source* per rule
so rules can point at proven material instead of generic textbooks.

    python tools/grounding_report.py --json > reports/grounding.json
    python tools/grounding_report.py --top 3

Uses only the standard library. Matching is a CJK-bigram-overlap heuristic; treat
it as a candidate / scaffold, not as proof of provenance.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS_ROOT = os.path.join(ROOT, "extracted_cumcm")
INDEX_PATH = os.path.join(ROOT, "rules", "_index.json")

TEXT_EXT = {".md", ".py", ".tex", ".txt"}
CJK_RE = re.compile(r"[\u4e00-\u9fff]+")


def _cjk_bigrams(s: str) -> set[str]:
    """Emit overlapping CJK bigrams (a standard cheap CJK tokenizer)."""
    toks: set[str] = set()
    for run in CJK_RE.findall(s):
        for i in range(len(run) - 1):
            toks.add(run[i:i + 2])
    return toks


def _iter_corpus_files():
    for dirpath, dirnames, filenames in os.walk(CORPUS_ROOT):
        for fn in sorted(filenames):
            ext = os.path.splitext(fn)[1].lower()
            if ext in TEXT_EXT:
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, CORPUS_ROOT).replace("\\", "/")
                yield full, rel


def collect_corpus() -> list[dict]:
    out = []
    for full, rel in _iter_corpus_files():
        try:
            with open(full, encoding="utf-8") as fh:
                text = fh.read()
        except (OSError, UnicodeDecodeError):
            continue
        out.append({
            "path": rel,
            "kind": os.path.splitext(rel)[1].lstrip("."),
            "bytes": os.path.getsize(full),
            "text": text.lower(),
        })
    return out


def ground_rule(rule: dict, corpus: list[dict], top: int) -> dict:
    rule_toks = _cjk_bigrams(f"{rule.get('title','')} {rule.get('summary','')} {rule.get('description','')}")
    scored = []
    for item in corpus:
        if not rule_toks:
            break
        matches = sum(1 for t in rule_toks if t in item["text"])
        score = matches / len(rule_toks) if rule_toks else 0.0
        if matches >= 2:  # require a non-trivial overlap
            scored.append({"path": item["path"], "kind": item["kind"], "matches": matches, "score": round(score, 3)})
    scored.sort(key=lambda x: (-x["matches"], x["path"]))
    return {
        "id": rule.get("id"),
        "stage": rule.get("stage"),
        "priority": rule.get("priority"),
        "current_source": rule.get("source"),
        "candidates": scored[:top],
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--top", type=int, default=3, help="candidates per rule")
    p.add_argument("--json", action="store_true", help="emit JSON to stdout")
    p.add_argument("--out", default="", help="write JSON report to this path (UTF-8)")
    args = p.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    with open(INDEX_PATH, encoding="utf-8") as fh:
        rules = json.load(fh)

    corpus = collect_corpus()
    grounded = [ground_rule(r, corpus, args.top) for r in rules]
    report = {
        "schema_version": 1,
        "corpus_root": "extracted_cumcm",
        "corpus_files": len(corpus),
        "rules_total": len(rules),
        "rules_grounded": sum(1 for g in grounded if g["candidates"]),
        "grounded": grounded,
    }

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=2)
        print(f"wrote {args.out}")

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        # human-friendly summary
        print(f"corpus files: {report['corpus_files']} | rules: {report['rules_total']} "
              f"| grounded: {report['rules_grounded']}")
        for g in grounded:
            best = g["candidates"][0] if g["candidates"] else None
            print(f"  {g['id']:<32} -> "
                  + (f"{best['path']} (score {best['score']})" if best else "no candidate"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
