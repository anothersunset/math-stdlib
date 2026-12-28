"""Quality gate + self-audit for the rule stdlib.

This is the "feedback loop" half of the design. Two jobs:

quality_gate(text)
    Run every active rule's ``check`` action against a produced artifact / text
    (an answer, a model, a line of code, a section of the paper). Each check has
    a ``pass_pattern`` (evidence that must be present) and a ``fail_pattern``
    (a known violation). We classify each check as:

        pass        evidence present, no violation
        missing     required evidence absent (pass_pattern didn't match)
        violation   fail_pattern matched

    This is a *static analysis of the agent's output*: it never runs the model,
    it just inspects the text against the rules you own, so you stay in control
    of output quality rather than trusting the model's self-report.

audit()
    Validate the rule corpus itself (the stdlib's own "SonarQube gate"): every
    .mdc must parse, carry a name/stage/priority/actions, use a valid stage and
    priority, have a unique id, and the generated rules/_index.json must be
    fresh relative to the files on disk.

Both functions depend only on the standard library and the rest of engine/.
"""
from __future__ import annotations

import os
import re
from typing import Dict, List, Optional

from . import index, schema

VALID_PRIORITIES = {"P0", "P1", "P2", "P3"}
VALID_STATUS = {"active", "draft", "deprecated"}


def _rule_status(check: dict, text: str) -> str:
    """Classify one check action against ``text``."""
    fail = (check.get("fail_pattern") or "").strip()
    if fail:
        try:
            if re.search(fail, text):
                return "violation"
        except re.error:
            pass
    passp = (check.get("pass_pattern") or "").strip()
    if passp:
        try:
            if not re.search(passp, text):
                return "missing"
        except re.error:
            pass
    return "pass"


def quality_gate(text: str, *, stage: Optional[str] = None, domain: str = "cumcm",
                 include_drafts: bool = False,
                 min_priority: Optional[str] = None,
                 track: Optional[str] = None,
                 include_core: Optional[bool] = None) -> Dict:
    """Run the rule ``check`` gates against ``text``.

    Returns a dict with per-rule results and an aggregate summary, e.g.::

        {
          "rules": [{"id", "title", "stage", "priority", "status", "checks": [...]}],
          "summary": {"total", "pass", "missing", "violation", "skipped"}
        }
    """
    if not text:
        raise ValueError("quality_gate needs non-empty text to analyze")
    rules = index.query(stage=stage, domain=domain, track=track,
                        include_drafts=include_drafts, include_core=include_core)
    if min_priority:
        order = index.PRIORITY_ORDER
        rules = [r for r in rules
                 if order.get(r.get("priority", "P2"), 9) <= order.get(min_priority, 9)]

    results: List[Dict] = []
    summary = {"total": 0, "pass": 0, "missing": 0, "violation": 0, "skipped": 0}
    for meta in rules:
        path = meta.get("path")
        rule = schema.load(index.resolve_path(path)) if path else None
        if rule is None:
            continue
        checks = [a for a in rule.actions if a.get("type") == "check"]
        if not checks:
            continue
        # L1 applicability: a `type: text` filter must match for the rule to
        # gate this artifact (e.g. the TOPSIS rule should not audit a paper
        # section that never mentions TOPSIS). Rules without text filters,
        # and filters with broken regexes, keep the old always-apply behavior.
        applicable = True
        for flt in rule.filters:
            if flt.get("type") != "text":
                continue
            pat = (flt.get("pattern") or "").strip()
            if not pat:
                continue
            try:
                if not re.search(pat, text):
                    applicable = False
                    break
            except re.error:
                continue
        if not applicable:
            summary["skipped"] += 1
            continue
        per_check = []
        statuses = []
        for c in checks:
            st = _rule_status(c, text)
            per_check.append({
                "pass_pattern": c.get("pass_pattern", ""),
                "fail_pattern": c.get("fail_pattern", ""),
                "message": c.get("message", ""),
                "status": st,
            })
            statuses.append(st)
        if "violation" in statuses:
            overall = "violation"
        elif "missing" in statuses:
            overall = "missing"
        else:
            overall = "pass"
        summary["total"] += 1
        summary[overall] += 1
        results.append({
            "id": rule.id, "title": rule.title, "stage": rule.stage,
            "priority": rule.priority, "status": overall, "checks": per_check,
        })
    # order: violations first, then missing, then pass; by priority then id
    k = {"violation": 0, "missing": 1, "pass": 2}
    results.sort(key=lambda r: (k.get(r["status"], 3), r["id"]))
    return {"rules": results, "summary": summary}


def audit() -> Dict:
    """Validate the whole rule corpus (the stdlib's own quality gate)."""
    errors: List[str] = []
    seen: Dict[str, str] = {}
    parsed_rules: List[tuple[str, schema.Rule]] = []
    stats = {"total": 0, "active": 0, "draft": 0, "deprecated": 0, "errors": 0}

    for path in index._discover_files(index.RULES_DIR):
        rule = schema.load(path)
        if rule is None:
            errors.append(f"failed to parse: {path}")
            continue
        rel_path = os.path.relpath(path, index.ROOT)
        parsed_rules.append((rel_path, rule))
        stats["total"] += 1
        stats[rule.status] = stats.get(rule.status, 0) + 1
        for e in schema.validate(rule):
            errors.append(f"{rel_path}: {e}")
        if rule.stage not in index.STAGES:
            errors.append(f"{rel_path}: unknown stage '{rule.stage}'")
        if rule.priority not in VALID_PRIORITIES:
            errors.append(f"{rel_path}: invalid priority '{rule.priority}'")
        if rule.status not in VALID_STATUS:
            errors.append(f"{rel_path}: invalid status '{rule.status}'")
        if rule.id in seen:
            errors.append(f"duplicate rule id '{rule.id}' ({seen[rule.id]} & {path})")
        else:
            seen[rule.id] = path
        for flt in rule.filters:
            if flt.get("type") == "text":
                pat = (flt.get("pattern") or "").strip()
                if pat:
                    try:
                        re.compile(pat)
                    except re.error as exc:
                        errors.append(f"{rel_path}: invalid text filter regex: {exc}")
        for act in rule.actions:
            if act.get("type") == "check":
                for key in ("pass_pattern", "fail_pattern"):
                    pat = (act.get(key) or "").strip()
                    if pat:
                        try:
                            re.compile(pat)
                        except re.error as exc:
                            errors.append(f"{rel_path}: invalid {key} regex: {exc}")

    # Cross-rule reference audit: overrides / disables must point to real rule IDs,
    # and executable_checks must reference registered L3 checkers.
    try:
        from checks import CHECKERS as _REGISTERED_CHECKERS
    except Exception:
        _REGISTERED_CHECKERS = {}
    for rel_path, rule in parsed_rules:
        for ref in rule.overrides:
            if ref not in seen:
                errors.append(f"{rel_path}: overrides unknown rule id '{ref}'")
        for ref in rule.disables:
            if ref not in seen:
                errors.append(f"{rel_path}: disables unknown rule id '{ref}'")
        if _REGISTERED_CHECKERS:
            for chk_name in rule.all_executable_checks():
                if chk_name not in _REGISTERED_CHECKERS:
                    errors.append(f"{rel_path}: unknown executable checker '{chk_name}'")

    # index freshness: does _index.json cover exactly the on-disk .mdc files?
    on_disk = {p: True for p in index._discover_files(index.RULES_DIR)}
    if os.path.exists(index.INDEX_PATH):
        import json
        with open(index.INDEX_PATH, encoding="utf-8") as fh:
            indexed = json.load(fh)
        indexed_paths = {r.get("path") for r in indexed}
        indexed_ids = {r.get("id") for r in indexed}
        # compare portable repo-relative forms so the committed index works
        # on any machine (Windows dev + Linux CI), not just the builder.
        on_disk_rel = {index.to_rel(p) for p in on_disk}
        indexed_rel = {index.to_rel(p) for p in indexed_paths}
        if on_disk_rel != indexed_rel:
            missing = on_disk_rel - indexed_rel
            extra = indexed_rel - on_disk_rel
            errors.append(f"rules/_index.json is stale or out of sync "
                          f"(missing {len(missing)}, extra {len(extra)})")
        if seen and set(seen) != indexed_ids:
            errors.append("rules/_index.json ids do not match the rule files; run `python -m engine.gate` build")
    else:
        errors.append("rules/_index.json missing; run `python -m engine.index`")

    stats["errors"] = len(errors)
    return {"stats": stats, "errors": errors, "ok": len(errors) == 0}


def rebuild_index_if_needed() -> None:
    """Rebuild rules/_index.json when it is stale; used by audit consumers."""
    import json
    on_disk = set(index._discover_files(index.RULES_DIR))
    if not os.path.exists(index.INDEX_PATH):
        index.build()
        return
    with open(index.INDEX_PATH, encoding="utf-8") as fh:
        try:
            indexed = json.load(fh)
        except ValueError:
            index.build()
            return
    if {index.to_rel(p) for p in on_disk} != {index.to_rel(r.get("path")) for r in indexed}:
        index.build()


if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    res = audit()
    print(f"audited {res['stats']['total']} rules; ok={res['ok']}; errors={res['stats']['errors']}")
    for e in res["errors"]:
        print("  - " + e)
