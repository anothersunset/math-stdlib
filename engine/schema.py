"""Rule schema: parse, validate and render .mdc rule files for the math-modeling stdlib.

A rule file is a Cursor-style .mdc:

    ---
    description: <one-line summary>
    globs: *.py,*.md,*.tex
    ---
    # <Short Title>
    <2-3 sentence context: why / when to apply>

    <rule>
    name: cumcm.stage.<id>
    description: <expanded summary>
    status: active            # active | draft | deprecated
    domain: cumcm
    stage: read_prob          # pipeline stage this rule belongs to
    priority: P1              # P0 critical | P1 high | P2 normal | P3 nice
    version: 1
    source: CUMCM总纲_3.1
    filters:
      - type: event
        pattern: <regex or literal trigger>
      - type: context
        pattern: <regex appearing in task text>
    actions:
      - type: instruct
        bullet: |
          ...
      - type: check
        pass_pattern: <regex/condition that must hold>
        fail_pattern: <regex/condition indicating violation>
        message: <what to do when it fails>
    examples:
      - input: <before>
        output: <after>
    tags: [cumcm, read_prob, ...]
    </rule>

The engine only needs access to: id, stage, domain, priority, tags, title,
description, status, version, source, the raw filters and raw actions. Actions
are returned as a list of dicts {type, ...text fields} so pipe.py can render
either guidance (instruct) or validation gates (check).
"""
from __future__ import annotations

import re
import os
from dataclasses import dataclass, field
from typing import List, Optional


# --- YAML-lite frontmatter --------------------------------------------------
def parse_frontmatter(text: str) -> dict:
    """Return {description, globs} from the leading `---` fenced block."""
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    fm: dict = {}
    if not m:
        return fm
    body = m.group(1)
    for line in body.splitlines():
        if ":" not in line:
            continue
        key, _, val = line.partition(":")
        key = key.strip().lower()
        val = val.strip()
        if key in ("description", "globs"):
            fm[key] = val
    return fm


# --- <rule> block -----------------------------------------------------------
_RULE_RE = re.compile(r"<rule>\s*\n(.*?)\n\s*</rule>", re.S)


def _block_items(text: str) -> dict:
    """Parse the flat key: value / nested-list body of a <rule> block.

    Handles scalars (name, description, status, ...), list-of-maps (filters,
    actions, examples) and the inline `tags: [a, b]`. Returns values as raw
    strings / lists / dicts. Nested list items are split on `  - type:` style
    dashes, keeping each item's lines as a dict of key->value(s).
    """
    result: dict = {}
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        # blank lines / top-level comments
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        # tags: [a, b]
        m = re.match(r"^(\w+):\s*\[(.*)\]\s*$", line.strip())
        if m:
            result[m.group(1)] = [t.strip() for t in m.group(2).split(",") if t.strip()]
            i += 1
            continue
        # scalar: key: value
        m = re.match(r"^(\w+):\s*(.*)$", line)
        if m and not line.startswith("-") and not line.strip().startswith("  -"):
            key = m.group(1)
            val = m.group(2).strip()
            # a list of maps: filters/actions/examples begin with `filter:` etc.
            if key in ("filters", "actions", "examples"):
                items = _parse_list_map(lines, i + 1)
                result[key] = items
                # advance index past consumed lines: find where next top-level key starts
                i = items.get("_end_index", i + 1)
                continue
            result[key] = val
            i += 1
            continue
        i += 1
    return result


def _clean_scalar(val: str) -> str:
    """Drop YAML block-scalar indicator tokens (|, >, |-...) from a value."""
    val = val.strip()
    if val in ("|", ">", "|-", ">-", "|+", ">+", "|−", ">-"):
        return ""
    return val


def _parse_list_map(lines: List[str], start: int) -> dict:
    """Parse a `filters:`, `actions:`, `examples:` list-of-maps where each item
    begins with `  - type: X` (filters/actions) or `  - input:` (examples).

    Returns a dict with keys `items` (list of dicts) and `_end_index`.
    """
    items: List[dict] = []
    cur: Optional[dict] = None
    cur_key: Optional[str] = None
    i = start
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        # a new top-level key (no leading dash, column 0) -> stop
        if re.match(r"^[a-zA-Z_]+:", line) and not line.startswith(" "):
            break
        # new list item: "  - type: X" or "  - key: val"
        m = re.match(r"^\s*-\s*([a-zA-Z_]+):\s*(.*)$", line)
        if m:
            if cur is not None:
                items.append(cur)
            cur = {}
            cur_key = m.group(1)
            cur[cur_key] = _clean_scalar(m.group(2))
            i += 1
            continue
        # continuation lines under the current item: "    key: val" or bullet text
        m = re.match(r"^\s+([a-zA-Z_]+):\s*(.*)$", line)
        if m and cur is not None:
            key = m.group(1)
            val = _clean_scalar(m.group(2))
            if key in cur and cur_key == key:
                cur[key] += "\n" + val
            else:
                cur_key = key
                cur[key] = val
            i += 1
            continue
        # otherwise it's prose / bullet continuation of a multi-line field
        if cur is not None and cur_key is not None:
            cur[cur_key] += ("\n" + stripped)
        i += 1
    if cur is not None:
        items.append(cur)
    return {"items": items, "_end_index": i}


# --- Rule object ------------------------------------------------------------
@dataclass
class Rule:
    path: str
    title: str = ""
    summary: str = ""            # frontmatter description
    name: str = ""
    description: str = ""
    status: str = "active"
    domain: str = "uncategorized"
    stage: str = "general"
    priority: str = "P2"
    version: int = 1
    source: str = ""
    tags: List[str] = field(default_factory=list)
    filters: List[dict] = field(default_factory=list)
    actions: List[dict] = field(default_factory=list)
    examples: List[dict] = field(default_factory=list)
    context: str = ""            # markdown body between title and <rule>

    @property
    def id(self) -> str:
        return self.name or self.title

    def to_json(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "summary": self.summary,
            "description": self.description,
            "status": self.status,
            "domain": self.domain,
            "stage": self.stage,
            "priority": self.priority,
            "version": self.version,
            "source": self.source,
            "tags": self.tags,
            "path": self.path,
        }


def parse_rule(text: str, path: str = "") -> Optional[Rule]:
    fm = parse_frontmatter(text)
    m = _RULE_RE.search(text)
    if not m:
        return None
    body = _block_items(m.group(1))
    title_node = re.search(r"^#\s+(.+)$", text, re.M)
    # context = prose between the title line and <rule>
    ctx = ""
    ctx_match = re.search(r"^#\s+.+?\n([\s\S]*?)\n<rule>", text, re.M)
    if ctx_match:
        ctx = ctx_match.group(1).strip()

    try:
        version = int(body.get("version", 1))
    except (TypeError, ValueError):
        version = 1
    return Rule(
        path=path,
        title=title_node.group(1).strip() if title_node else "",
        summary=fm.get("description", ""),
        name=body.get("name", ""),
        description=body.get("description", fm.get("description", "")),
        status=body.get("status", "active"),
        domain=body.get("domain", "uncategorized"),
        stage=body.get("stage", "general"),
        priority=(body.get("priority") or "P2").upper(),
        version=version,
        source=body.get("source", ""),
        tags=body.get("tags", []),
        filters=body.get("filters", {}).get("items", []),
        actions=body.get("actions", {}).get("items", []),
        examples=body.get("examples", {}).get("items", []),
        context=ctx,
    )


def validate(rule: Rule) -> List[str]:
    errors: List[str] = []
    if not rule.name:
        errors.append("missing <rule> name")
    if not rule.stage:
        errors.append("missing stage")
    if not rule.priority:
        errors.append("missing priority")
    if not rule.actions:
        errors.append("no actions defined")
    return errors


# --- Rendering ----------------------------------------------------------------
def _field(obj, key: str, default=""):
    """Access key from either a Rule (attribute) or a dict."""
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def render_context(rules, *, stage_label: str = "", limits: Optional[int] = None) -> str:
    """Render rules into a markdown instruction block for the agent.

    Accepts a list of Rule objects or dicts (as produced by index.query()).
    `instruct` actions become guidance; `check` actions become validation gates
    that spell out the must-hold condition and the failure response.
    """
    if limits:
        rules = rules[:limits]
    if not rules:
        return ""
    lines: List[str] = []
    lines.append("# RULES STDLIB —— 可执行指令上下文")
    if stage_label:
        lines.append(f"## 阶段: {stage_label}")
    lines.append("")
    for r in rules:
        lines.append(f"## [{_field(r, 'priority', 'P2')}] {_field(r, 'title')}")
        if _field(r, "description"):
            lines.append(_field(r, "description"))
        if _field(r, "context"):
            lines.append(_field(r, "context"))
        lines.append("")
        lines.append("### 应执行 (instruct)")
        for a in (r.actions if not isinstance(r, dict) else r.get("actions", [])):
            if a.get("type") == "instruct":
                bullet = a.get("bullet") or a.get("message") or ""
                for b in bullet.splitlines():
                    b = b.strip()
                    if b:
                        lines.append(f"- {b}")
        checks = [a for a in (r.actions if not isinstance(r, dict) else r.get("actions", []))
                  if a.get("type") == "check"]
        if checks:
            lines.append("### 校验门 (check —— 不满足则改)")
            for a in checks:
                lines.append("- 通过条件: " + (a.get("pass_pattern") or "").strip())
                if a.get("fail_pattern"):
                    lines.append("  违规模式: " + a.get("fail_pattern").strip())
                if a.get("message"):
                    lines.append("  若失败: " + a.get("message").strip())
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def load(path: str) -> Optional[Rule]:
    try:
        with open(path, encoding="utf-8") as fh:
            return parse_rule(fh.read(), path=path)
    except OSError:
        return None
