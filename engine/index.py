"""Build and query the stdlib rule index.

`build()` walks rules/**/*.mdc, parses each with schema.parse_rule, drops drafts
that are not yet promoted (status=draft is kept but flagged), and writes a single
rules/_index.json. `query()` filters the loaded index by domain/stage/priority/
tags/status and text search.

The index is the lookup layer that makes the rules "combinable like Unix pipes":
pipe.py asks the index for the rules belonging to each pipeline stage.
"""
from __future__ import annotations

import json
import os
import re
from typing import Dict, List, Optional

from . import schema

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES_DIR = os.path.join(ROOT, "rules")
INDEX_PATH = os.path.join(RULES_DIR, "_index.json")

# canonical stage ordering used by the pipeline
STAGES = [
    "read_prob",
    "model",
    "solve",
    "verify",
    "optimality",
    "write",
    "typeset",
    "submit",
    "meta",
]

PRIORITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}


def _discover_files(base: str) -> List[str]:
    files: List[str] = []
    for dirpath, _dirnames, filenames in os.walk(base):
        for f in filenames:
            if f.endswith(".mdc"):
                files.append(os.path.join(dirpath, f))
    return sorted(files)


def resolve_path(p: str) -> str:
    """Turn a possibly repo-relative path into an absolute filesystem path."""
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def to_rel(p: str) -> str:
    """Normalize any path (absolute or repo-relative) to a portable repo-relative string."""
    return os.path.normpath(os.path.relpath(resolve_path(p), ROOT)).replace("\\", "/")


def build(*, include_drafts: bool = True) -> List[dict]:
    rules = []
    for path in _discover_files(RULES_DIR):
        rule = schema.load(path)
        if rule is None:
            continue
        if rule.status == "draft" and not include_drafts:
            continue
        entry = rule.to_json()
        # store a portable, repo-relative path so the committed index works on
        # any machine (Windows dev + Linux CI), not just the box that built it.
        entry["path"] = to_rel(path)
        rules.append(entry)
    os.makedirs(RULES_DIR, exist_ok=True)
    with open(INDEX_PATH, "w", encoding="utf-8") as fh:
        json.dump(rules, fh, ensure_ascii=False, indent=2)
    return rules


def _load_index() -> List[dict]:
    if os.path.exists(INDEX_PATH):
        with open(INDEX_PATH, encoding="utf-8") as fh:
            return json.load(fh)
    return build()


def query(
    *,
    stage: Optional[str] = None,
    domain: Optional[str] = None,
    priority: Optional[str] = None,
    status: Optional[str] = None,
    tags: Optional[List[str]] = None,
    text: Optional[str] = None,
    include_drafts: bool = True,
) -> List[dict]:
    """Filter the index. Multiple tags are OR-ed; priority means 'at least this'. """
    rules = _load_index()
    out = []
    for r in rules:
        if not include_drafts and r.get("status") == "draft":
            continue
        if stage and r.get("stage") != stage:
            continue
        if domain and r.get("domain") != domain:
            continue
        if priority and PRIORITY_ORDER.get(r.get("priority", "P2"), 9) > PRIORITY_ORDER.get(priority, 0):
            continue
        if status and r.get("status") != status:
            continue
        if tags:
            rt = set(r.get("tags", []))
            if not any(t in rt for t in tags):
                continue
        if text:
            hay = " ".join([
                str(r.get("id", "")), str(r.get("title", "")),
                str(r.get("summary", "")), str(r.get("description", ""))
            ])
            if text.lower() not in hay.lower():
                continue
        out.append(r)
    # stable ordering: stage order, then priority, then version desc
    out.sort(key=lambda r: (
        STAGES.index(r.get("stage")) if r.get("stage") in STAGES else 99,
        PRIORITY_ORDER.get(r.get("priority", "P2"), 9),
        -r.get("version", 1),
    ))
    return out


def stats() -> dict:
    rules = _load_index()
    by_stage: Dict[str, int] = {}
    by_status: Dict[str, int] = {}
    for r in rules:
        by_stage[r.get("stage", "general")] = by_stage.get(r.get("stage", "general"), 0) + 1
        by_status[r.get("status", "active")] = by_status.get(r.get("status", "active"), 0) + 1
    return {"total": len(rules), "by_stage": by_stage, "by_status": by_status}


if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    rs = build()
    print(f"indexed {len(rs)} rules -> {INDEX_PATH}")
    print(json.dumps(stats(), ensure_ascii=False, indent=2))
