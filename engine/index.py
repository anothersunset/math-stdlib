"""Build and query the stdlib rule index with multi-domain inheritance and routing.

`build()` walks `rules/**/*.mdc`, parses each with `schema.parse_rule`, and writes
`rules/_index.json`.

Domain composition:
- `domain="mcm"` inherits `core + mcm` by default; rules in `mcm` can supersede
  or disable `core` rules via `overrides: [...]` and `disables: [...]`.
- `domain="cumcm"` stays standalone by default to preserve 100% compatibility
  with legacy CUMCM rules/tests (pass `include_core=True` to opt in).

Context routing (`select_for_stage`):
- Always selects `scope="always"` rules applicable to the requested `track`.
- Loads `scope="on_demand"` method modules when requested via `methods=[...]`,
  and returns remaining track-compatible on-demand modules as a discoverable menu.
"""
from __future__ import annotations

import json
import os
from typing import Dict, List, Optional, Tuple

from . import schema

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES_DIR = os.path.join(ROOT, "rules")
INDEX_PATH = os.path.join(RULES_DIR, "_index.json")

# Canonical stage ordering used by the pipeline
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

# Child domains that automatically inherit from `core`
DOMAIN_INHERITANCE: Dict[str, List[str]] = {
    "mcm": ["core", "mcm"],
}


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


def resolve_domains(domain: Optional[str], include_core: Optional[bool] = None) -> Optional[List[str]]:
    """Resolve the ordered list of domains to query (parent -> child)."""
    if not domain:
        return None
    if domain == "core":
        return ["core"]
    if include_core is True:
        return ["core", domain]
    if include_core is False:
        return [domain]
    return list(DOMAIN_INHERITANCE.get(domain, [domain]))


def build(*, include_drafts: bool = True) -> List[dict]:
    rules = []
    for path in _discover_files(RULES_DIR):
        rule = schema.load(path)
        if rule is None:
            continue
        if rule.status == "draft" and not include_drafts:
            continue
        entry = rule.to_json()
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


def _apply_inheritance(rules: List[dict], domains: Optional[List[str]]) -> List[dict]:
    """Filter by resolved domains and drop `core` rules overridden/disabled by child domain."""
    if domains is None:
        return rules
    allowed = set(domains)
    scoped = [r for r in rules if r.get("domain") in allowed]
    if len(domains) <= 1 or "core" not in allowed:
        return scoped
    child_domains = allowed - {"core"}
    suppressed: set[str] = set()
    for r in scoped:
        if r.get("domain") in child_domains and r.get("status", "active") != "deprecated":
            suppressed.update(r.get("overrides", []) or [])
            suppressed.update(r.get("disables", []) or [])
    if not suppressed:
        return scoped
    return [r for r in scoped if not (r.get("domain") == "core" and r.get("id") in suppressed)]


def _matches_track(rule_meta: dict, track: Optional[str]) -> bool:
    if not track:
        return True
    rule_tracks = [t.upper() for t in (rule_meta.get("tracks") or [])]
    if not rule_tracks:
        return True
    return track.upper() in rule_tracks


def _sort_rules(rules: List[dict], child_domain: Optional[str] = None) -> List[dict]:
    """Stable sort: stage order, priority, child-domain-first, version desc, id asc."""
    return sorted(
        rules,
        key=lambda r: (
            STAGES.index(r.get("stage")) if r.get("stage") in STAGES else 99,
            PRIORITY_ORDER.get(r.get("priority", "P2"), 9),
            0 if (child_domain and r.get("domain") == child_domain) else 1,
            -int(r.get("version", 1)),
            str(r.get("id", "")),
        ),
    )


def query(
    *,
    stage: Optional[str] = None,
    domain: Optional[str] = None,
    priority: Optional[str] = None,
    status: Optional[str] = None,
    tags: Optional[List[str]] = None,
    text: Optional[str] = None,
    track: Optional[str] = None,
    scope: Optional[str] = None,
    checkpoint: Optional[str] = None,
    include_drafts: bool = True,
    include_core: Optional[bool] = None,
) -> List[dict]:
    """Filter the index with optional domain inheritance, track, scope, and tag filters."""
    all_rules = _load_index()
    domains = resolve_domains(domain, include_core=include_core)
    # Apply status/draft filter before override resolution so draft child rules don't suppress active core rules
    pool = []
    for r in all_rules:
        if not include_drafts and r.get("status") == "draft":
            continue
        if status and r.get("status") != status:
            continue
        pool.append(r)

    scoped = _apply_inheritance(pool, domains)
    out = []
    norm_tags = {t.lower() for t in (tags or []) if t}
    for r in scoped:
        if stage and r.get("stage") != stage:
            continue
        if priority and PRIORITY_ORDER.get(r.get("priority", "P2"), 9) > PRIORITY_ORDER.get(priority.upper(), 0):
            continue
        if track and not _matches_track(r, track):
            continue
        if scope and (r.get("scope") or "always").lower() != scope.lower():
            continue
        if checkpoint and (r.get("checkpoint") or "").upper() != checkpoint.upper():
            continue
        if norm_tags:
            rt = {t.lower() for t in (r.get("tags") or [])}
            if not (rt & norm_tags):
                continue
        if text:
            hay = " ".join([
                str(r.get("id", "")), str(r.get("title", "")),
                str(r.get("summary", "")), str(r.get("description", "")),
            ])
            if text.lower() not in hay.lower():
                continue
        out.append(r)
    return _sort_rules(out, child_domain=domain)


def select_for_stage(
    stage: str,
    *,
    domain: str = "cumcm",
    priority: Optional[str] = None,
    tag: Optional[str] = None,
    track: Optional[str] = None,
    methods: Optional[List[str]] = None,
    include_drafts: bool = False,
    include_core: Optional[bool] = None,
) -> Tuple[List[dict], List[dict]]:
    """Route rules for a pipeline stage into `(selected, available_on_demand)`.

    - `scope="always"` rules matching `track` are always selected.
    - `scope="on_demand"` rules are selected when they match `methods` (or `tag`),
      otherwise surfaced in `available_on_demand` as a lightweight menu so the
      agent stays within context budget without losing discoverability.
    """
    candidates = query(
        stage=stage,
        domain=domain,
        priority=priority,
        tags=[tag] if tag else None,
        track=track,
        include_drafts=include_drafts,
        include_core=include_core,
    )
    norm_methods = {m.strip().lower() for m in (methods or []) if m and m.strip()}

    selected: List[dict] = []
    available_on_demand: List[dict] = []

    for meta in candidates:
        sc = (meta.get("scope") or "always").lower()
        if sc == "always" or tag:
            selected.append(meta)
            continue
        # on_demand rule
        if norm_methods:
            rt = {t.lower() for t in (meta.get("tags") or [])}
            hay = f"{meta.get('id', '')} {meta.get('title', '')}".lower()
            if (rt & norm_methods) or any(m in hay for m in norm_methods):
                selected.append(meta)
            else:
                available_on_demand.append(meta)
        else:
            available_on_demand.append(meta)

    return selected, available_on_demand


def stats() -> dict:
    rules = _load_index()
    by_stage: Dict[str, int] = {}
    by_status: Dict[str, int] = {}
    by_domain: Dict[str, int] = {}
    for r in rules:
        by_stage[r.get("stage", "general")] = by_stage.get(r.get("stage", "general"), 0) + 1
        by_status[r.get("status", "active")] = by_status.get(r.get("status", "active"), 0) + 1
        by_domain[r.get("domain", "uncategorized")] = by_domain.get(r.get("domain", "uncategorized"), 0) + 1
    return {"total": len(rules), "by_domain": by_domain, "by_stage": by_stage, "by_status": by_status}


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
