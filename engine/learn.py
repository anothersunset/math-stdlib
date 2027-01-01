"""Self-improvement loop for the stdlib.

This is the "learning" half of the design: after the agent makes a judgment and
the human confirms it was right, or corrects it because it was wrong, we turn the
lesson into a rule so the next run does better.

    # Positive lesson (human said "good, keep doing that")
    python -m engine.learn --type success --stage verify \
        --name "独立校验-多算法路径" --evidence "用解析式复核数值射线扫描，偏差<1e-10" \
        --domain cumcm

    # Negative lesson (human corrected us)
    python -m engine.learn --type failure --stage optimality \
        --name "下界必给" --evidence "把'预算内最优'写成了'全局最优'，缺少下界" \
        --domain cumcm

Safety model
------------
Nothing is written live by default. New/updated rules land in rules/_drafts/ with
status=draft and a journal entry in logs/learn/<date>.md. Promote to the live
stage folder only with `--apply` (or by an explicit human/agent review step). This
prevents an accidental bad lesson from silently weakening the stdlib.
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from typing import List, Optional

from . import index, schema

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRAFTS_DIR = os.path.join(ROOT, "rules", "_drafts")
LOG_DIR = os.path.join(ROOT, "logs", "learn")

# Live rule folders keyed by stage
STAGE_DIR = os.path.join(ROOT, "rules", "cumcm")


def _slug(text: str) -> str:
    """ASCII-only slug for filenames/ids; fall back to a digest for CJK names."""
    import hashlib
    import re
    s = re.sub(r"[^a-z0-9-]", "-", text.strip().lower())
    s = re.sub(r"-+", "-", s.strip("-"))
    if s:
        return s
    return "r" + hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]


def render_mdc(*, name: str, title: str, summary: str, stage: str, domain: str,
               priority: str, version: int, source: str, tags: List[str],
               context: str, instruct: List[str], checks: List[dict],
               examples: Optional[List[dict]] = None, status: str = "draft") -> str:
    """Render a compliant .mdc rule file."""
    parts: List[str] = []
    parts.append("---")
    parts.append(f"description: {summary}")
    parts.append(f"globs: *.py,*.tex,*.md")
    parts.append("---")
    parts.append("")
    parts.append(f"# {title}")
    parts.append("")
    parts.append(context)
    parts.append("")
    parts.append("<rule>")
    parts.append(f"name: {name}")
    parts.append(f"description: {summary}")
    parts.append(f"status: {status}")
    parts.append(f"domain: {domain}")
    parts.append(f"stage: {stage}")
    parts.append(f"priority: {priority}")
    parts.append(f"version: {version}")
    if source:
        parts.append(f"source: {source}")
    parts.append("filters:")
    parts.append("  - type: context")
    parts.append(f"    pattern: {stage}")
    parts.append("actions:")
    first = True
    for b in instruct:
        if first:
            parts.append("  - type: instruct")
            parts.append(f"    bullet: |")
            for line in b.splitlines():
                parts.append(f"      {line}")
            first = False
        else:
            parts.append("  - type: instruct")
            parts.append(f"    bullet: |")
            for line in b.splitlines():
                parts.append(f"      {line}")
    for c in checks:
        parts.append("  - type: check")
        if c.get("pass_pattern"):
            parts.append(f"    pass_pattern: {c['pass_pattern']}")
        if c.get("fail_pattern"):
            parts.append(f"    fail_pattern: {c['fail_pattern']}")
        if c.get("message"):
            parts.append(f"    message: {c['message']}")
    if examples:
        parts.append("examples:")
        for ex in examples:
            parts.append("  - input: |")
            for line in ex.get("input", "").splitlines():
                parts.append(f"      {line}")
            parts.append("    output: |")
            for line in ex.get("output", "").splitlines():
                parts.append(f"      {line}")
    parts.append("tags: [" + ", ".join(tags) + "]")
    parts.append("</rule>")
    parts.append("")
    return "\n".join(parts)


def _find_existing(stage: str, name: str, domain: str) -> Optional[dict]:
    """Look for a live rule that plausibly covers this lesson."""
    for r in index.query(stage=stage, domain=domain, include_drafts=True):
        hay = " ".join([str(r.get("id", "")), str(r.get("title", "")), str(r.get("summary", ""))])
        if name and (name in hay or name == r.get("id")):
            return r
    return None


def _journal(entry: str) -> None:
    os.makedirs(LOG_DIR, exist_ok=True)
    f = os.path.join(LOG_DIR, date.today().isoformat() + ".md")
    with open(f, "a", encoding="utf-8") as fh:
        fh.write(entry)


def _upgrade_priority(cur: str) -> str:
    """Strengthen priority on a failure lesson without ever downgrading P0."""
    order = ["P0", "P1", "P2", "P3"]
    cur = (cur or "P2").upper()
    if cur not in order:
        return "P1"
    idx = order.index(cur)
    # P0 stays P0; P1 stays P1 (or stays high); P2/P3 rise one notch toward P1.
    return order[max(0, min(idx, 1) if idx <= 1 else idx - 1)]


def _validate_regex(pattern: Optional[str], field_name: str) -> str:
    import re
    pat = (pattern or "").strip()
    if not pat:
        return ""
    try:
        re.compile(pat)
    except re.error as exc:
        raise ValueError(f"invalid regex for {field_name}: {exc}") from exc
    return pat


def learn(*, kind: str, stage: str, name: str, evidence: str, domain: str = "cumcm",
          priority: Optional[str] = None, update_id: Optional[str] = None,
          apply: bool = False, pass_pattern: Optional[str] = None,
          fail_pattern: Optional[str] = None) -> dict:
    if stage not in index.STAGES:
        raise ValueError(f"unknown stage: {stage!r} (valid: {index.STAGES})")
    validated_pass = _validate_regex(pass_pattern, "pass_pattern")
    validated_fail = _validate_regex(fail_pattern, "fail_pattern")

    os.makedirs(DRAFTS_DIR, exist_ok=True)
    existing = _find_existing(stage, name, domain)
    base_id = update_id or (existing.get("id") if existing else f"{domain}.{stage}.{_slug(name)}")
    base_priority = (priority or (existing.get("priority") if existing else "P2")).upper()
    if kind == "failure":
        base_priority = _upgrade_priority(base_priority)

    version = (existing.get("version", 1) + 1) if existing else 1
    status = "active" if apply else "draft"

    # Never emit a draft with the exact same rule_id as an existing active rule,
    # otherwise rebuilding _index.json immediately fails gate.audit() on duplicate IDs.
    if existing and not apply:
        rule_id = f"{base_id}.draft.v{version}"
    else:
        rule_id = base_id

    live_stage_dir = os.path.join(ROOT, "rules", domain, stage)
    target_dir = live_stage_dir if apply else DRAFTS_DIR
    os.makedirs(target_dir, exist_ok=True)

    # If a live rule exists, seed guidance from it so we extend, not replace.
    instruct: List[str] = []
    checks: List[dict] = []
    if existing:
        live = schema.load(index.resolve_path(existing.get("path", "")))
        if live:
            instruct = [a.get("bullet") or a.get("message") or "" for a in live.actions if a.get("type") == "instruct"]
            checks = [dict(a) for a in live.actions if a.get("type") == "check"]

    if kind == "success":
        instruct.append(f"[learned] {evidence}")
        if validated_pass or validated_fail:
            chk: dict = {"message": evidence}
            if validated_pass:
                chk["pass_pattern"] = validated_pass
            if validated_fail:
                chk["fail_pattern"] = validated_fail
            checks.append(chk)
    else:  # failure
        if validated_fail or validated_pass:
            chk = {"message": f"违反: {evidence}"}
            if validated_pass:
                chk["pass_pattern"] = validated_pass
            if validated_fail:
                chk["fail_pattern"] = validated_fail
            checks.append(chk)
        else:
            # Avoid injecting raw unescaped prose as a brittle regex; record as an
            # explicit human-readable reminder until a vetted pattern/L3 check is added.
            checks.append({"message": f"违反: {evidence}"})
        if instruct:
            instruct[0] += "\n[强化] " + evidence
        else:
            instruct.append(f"[强化] {evidence}")

    # File name collisions: a generated lesson could clash with an existing draft.
    if apply and existing and existing.get("path"):
        target = index.resolve_path(existing["path"])
    else:
        target = os.path.join(target_dir, f"{rule_id}.mdc")
        i = 1
        while os.path.exists(target) and not apply:
            rule_id = f"{base_id}.draft.v{version}.{i}"
            target = os.path.join(target_dir, f"{rule_id}.mdc")
            i += 1

    source = f"learned:{kind}:supersedes:{base_id}" if (existing and not apply) else f"learned:{kind}"
    summary = f"[{kind}] {name}: {evidence}" if kind == "failure" else f"{name}: {evidence}"
    mdc = render_mdc(
        name=rule_id, title=name, summary=summary,
        stage=stage, domain=domain,
        priority=base_priority if base_priority in ("P0", "P1", "P2", "P3") else "P2",
        version=version, source=source, tags=[domain, stage, "learned"],
        context="本规则由自学习循环生成；请人工/代理复核后决定是否 promote 到正式区。"
        if not apply else "本规则已通过复核并应用到正式区。",
        instruct=instruct, checks=checks, status=status,
    )
    with open(target, "w", encoding="utf-8") as fh:
        fh.write(mdc)

    entry = (
        f"\n## {date.today().isoformat()} — {kind}\n"
        f"- stage: {stage}  domain: {domain}\n"
        f"- name: {name}\n"
        f"- evidence: {evidence}\n"
        f"- status: {status}  priority: {base_priority}\n"
        f"- action: {'update(linked=' + (existing.get('id') if existing else '-') + ')' if existing else 'new'}\n"
        f"- wrote: {os.path.relpath(target, ROOT)}\n"
    )
    _journal(entry)

    return {"kind": kind, "rule_id": rule_id, "path": target, "version": version,
            "status": status, "priority": base_priority,
            "existing": existing.get("id") if existing else None, "applied": apply}


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Learn a lesson into the rule stdlib.")
    p.add_argument("--type", choices=["success", "failure"], required=True)
    p.add_argument("--stage", required=True, help="pipeline stage (read_prob|model|solve|verify|optimality|write|typeset|submit|meta)")
    p.add_argument("--name", required=True, help="short rule title / id")
    p.add_argument("--evidence", required=True, help="what was learned (the correction or the confirmed practice)")
    p.add_argument("--domain", default="cumcm")
    p.add_argument("--priority", default=None, choices=["P0", "P1", "P2", "P3"])
    p.add_argument("--update", default=None, help="existing rule id to extend")
    p.add_argument("--pass-pattern", default=None, help="optional validated regex for pass_pattern")
    p.add_argument("--fail-pattern", default=None, help="optional validated regex for fail_pattern")
    p.add_argument("--apply", action="store_true", help="write to live stage folder with status=active (default: drafts)")
    args = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    r = learn(kind=args.type, stage=args.stage, name=args.name, evidence=args.evidence,
              domain=args.domain, priority=args.priority, update_id=args.update,
              apply=args.apply, pass_pattern=args.pass_pattern, fail_pattern=args.fail_pattern)
    print(f"[learn] wrote {r['path']} (v{r['version']}, status={r['status']}, priority={r['priority']}, applied={r['applied']})")
    if r["existing"]:
        print(f"[learn] linked to existing rule {r['existing']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
