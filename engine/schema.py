"""Rule schema: parse, validate and compile .mdc rule files for the math-modeling stdlib.

Supports Cursor-style `.mdc` files with backward-compatible v2 metadata:
- `scope`: always | on_demand
- `tracks`: [A, B, C, D, E, F] (optional competition track targeting)
- `overrides`: [core.stage.0001] (supersede parent-domain rule IDs)
- `disables`: [core.stage.0002] (disable parent-domain rule IDs in child domain)
- `checkpoint`: CP1 | CP2 | CP3 (optional human-in-the-loop gate)
- `evidence_required`: [metrics.json, checks_report.json] (L2 evidence contract)
- `executable_checks`: [verify_paper_numbers, ...] (L3 executable checker bindings)

The prompt compiler (`render_context`) intentionally hides raw regex patterns
(`pass_pattern` / `fail_pattern`) from LLM guidance so agents cannot game
keyword gates; instead it renders actionable instructions, human-readable check
criteria, required evidence, L3 checker names, and Good/Bad examples within an
optional character budget (`max_chars`).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Sequence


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

_LIST_ITEM_KEYS = {
    "type", "pattern", "bullet", "message", "pass_pattern", "fail_pattern",
    "checker", "required_evidence", "severity", "level",
    "input", "output", "good", "bad",
}

_LIST_FIELDS = {
    "tags", "tracks", "overrides", "disables",
    "evidence_required", "executable_checks",
}


def _parse_inline_list(raw: str) -> List[str]:
    out: List[str] = []
    for item in raw.split(","):
        cleaned = item.strip().strip("'\"")
        if cleaned:
            out.append(cleaned)
    return out


def _block_items(text: str) -> dict:
    """Parse the flat key: value / nested-list body of a <rule> block."""
    result: dict = {}
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        # Inline list: tags: [a, b], tracks: [C, D, E], overrides: [...]
        m = re.match(r"^(\w+):\s*\[(.*)\]\s*$", line.strip())
        if m and not line.startswith(" "):
            result[m.group(1)] = _parse_inline_list(m.group(2))
            i += 1
            continue
        # Scalar or list-of-maps header at column 0
        m = re.match(r"^(\w+):\s*(.*)$", line)
        if m and not line.startswith("-") and not line.startswith(" "):
            key = m.group(1)
            val = m.group(2).strip()
            if key in ("filters", "actions", "examples"):
                items = _parse_list_map(lines, i + 1)
                result[key] = items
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
    if val in ("|", ">", "|-", ">-", "|+", ">+", "|−"):
        return ""
    return val


def _parse_list_map(lines: List[str], start: int) -> dict:
    """Parse a `filters:`, `actions:`, `examples:` list-of-maps block."""
    items: List[dict] = []
    cur: Optional[dict] = None
    cur_key: Optional[str] = None
    item_key_indent: Optional[int] = None
    i = start
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        # New top-level key at column 0 -> stop
        if re.match(r"^[a-zA-Z_]+:", line) and not line.startswith(" "):
            break
        # New list item: "  - type: X" or "  - input: |"
        m = re.match(r"^(\s*)-\s+([a-zA-Z_]+):\s*(.*)$", line)
        if m and m.group(2) in _LIST_ITEM_KEYS:
            if cur is not None:
                items.append(cur)
            cur = {}
            cur_key = m.group(2)
            # Key inside the same item aligns with dash_indent + 2
            item_key_indent = len(m.group(1)) + 2
            cur[cur_key] = _clean_scalar(m.group(3))
            i += 1
            continue
        # Sibling key under the current item: "    key: val"
        m = re.match(r"^(\s+)([a-zA-Z_]+):\s*(.*)$", line)
        if m and cur is not None:
            indent = len(m.group(1))
            key = m.group(2)
            if key in _LIST_ITEM_KEYS and (item_key_indent is None or indent <= item_key_indent):
                val = _clean_scalar(m.group(3))
                if key in cur and cur_key == key:
                    cur[key] = (cur[key] + "\n" + val).strip()
                else:
                    cur_key = key
                    cur[key] = val
                i += 1
                continue
        # Multi-line prose continuation of current scalar field
        if cur is not None and cur_key is not None:
            if cur[cur_key]:
                cur[cur_key] += "\n" + stripped
            else:
                cur[cur_key] = stripped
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
    scope: str = "always"        # always | on_demand
    tracks: List[str] = field(default_factory=list)
    overrides: List[str] = field(default_factory=list)
    disables: List[str] = field(default_factory=list)
    checkpoint: str = ""         # "", CP1, CP2, CP3
    evidence_required: List[str] = field(default_factory=list)
    executable_checks: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    filters: List[dict] = field(default_factory=list)
    actions: List[dict] = field(default_factory=list)
    examples: List[dict] = field(default_factory=list)
    context: str = ""            # markdown body between title and <rule>

    @property
    def id(self) -> str:
        return self.name or self.title

    def all_executable_checks(self) -> List[str]:
        """Return deduplicated L3 checker names bound to this rule."""
        seen: List[str] = []
        for name in self.executable_checks:
            if name and name not in seen:
                seen.append(name)
        for act in self.actions:
            if act.get("type") == "executable":
                chk = (act.get("checker") or "").strip()
                if chk and chk not in seen:
                    seen.append(chk)
        return seen

    def to_json(self) -> dict:
        data = {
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
            "scope": self.scope,
            "tracks": self.tracks,
            "overrides": self.overrides,
            "disables": self.disables,
            "checkpoint": self.checkpoint,
            "evidence_required": self.evidence_required,
            "executable_checks": self.all_executable_checks(),
            "tags": self.tags,
            "path": self.path,
        }
        return data


def _as_list(val) -> List[str]:
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    if isinstance(val, str) and val.strip():
        return _parse_inline_list(val.strip("[]"))
    return []


def parse_rule(text: str, path: str = "") -> Optional[Rule]:
    fm = parse_frontmatter(text)
    m = _RULE_RE.search(text)
    if not m:
        return None
    body = _block_items(m.group(1))
    title_node = re.search(r"^#\s+(.+)$", text, re.M)
    ctx = ""
    ctx_match = re.search(r"^#\s+.+?\n([\s\S]*?)\n<rule>", text, re.M)
    if ctx_match:
        ctx = ctx_match.group(1).strip()

    try:
        version = int(body.get("version", 1))
    except (TypeError, ValueError):
        version = 1

    scope = (body.get("scope") or "always").strip().lower()
    tracks = [t.upper() for t in _as_list(body.get("tracks", []))]
    checkpoint = (body.get("checkpoint") or "").strip().upper()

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
        scope=scope,
        tracks=tracks,
        overrides=_as_list(body.get("overrides", [])),
        disables=_as_list(body.get("disables", [])),
        checkpoint=checkpoint,
        evidence_required=_as_list(body.get("evidence_required", [])),
        executable_checks=_as_list(body.get("executable_checks", [])),
        tags=_as_list(body.get("tags", [])),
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
    if rule.scope not in ("always", "on_demand"):
        errors.append(f"invalid scope '{rule.scope}' (expected always | on_demand)")
    valid_tracks = {"A", "B", "C", "D", "E", "F"}
    bad_tracks = [t for t in rule.tracks if t not in valid_tracks]
    if bad_tracks:
        errors.append(f"invalid tracks {bad_tracks}")
    if rule.checkpoint and rule.checkpoint not in ("CP1", "CP2", "CP3"):
        errors.append(f"invalid checkpoint '{rule.checkpoint}' (expected CP1 | CP2 | CP3)")
    return errors


# --- Rendering (Prompt Compiler) --------------------------------------------
def _field(obj, key: str, default=""):
    """Access key from either a Rule (attribute) or a dict."""
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _render_single_rule(r, *, include_examples: bool = True, lang: str = "zh") -> str:
    """Compile one rule into high-signal agent instructions without leaking raw regexes."""
    is_en = lang == "en"
    rid = _field(r, "id", "") or _field(r, "name", "")
    priority = _field(r, "priority", "P2")
    title = _field(r, "title", "")
    badges: List[str] = []
    cp = _field(r, "checkpoint", "")
    if cp:
        badges.append(cp)
    tracks = _field(r, "tracks", []) or []
    if tracks:
        badges.append("tracks:" + "/".join(tracks))
    badge_str = f" ({', '.join(badges)})" if badges else ""

    lines: List[str] = [f"## [{priority}] `{rid}` {title}{badge_str}".strip()]
    desc = (_field(r, "description", "") or "").strip()
    ctx = (_field(r, "context", "") or "").strip()
    if desc:
        lines.append(desc)
    if ctx and ctx != desc:
        lines.append(ctx)

    actions = r.actions if not isinstance(r, dict) else r.get("actions", [])
    instructs = [a for a in actions if a.get("type") == "instruct"]
    if instructs:
        lines.append("### Must Do (instruct)" if is_en else "### 应执行 (instruct)")
        for a in instructs:
            bullet = a.get("bullet") or a.get("message") or ""
            for b in bullet.splitlines():
                b = b.strip()
                if b:
                    lines.append(f"- {b}")

    checks = [a for a in actions if a.get("type") == "check"]
    exec_actions = [a for a in actions if a.get("type") == "executable"]
    ev_req = list(_field(r, "evidence_required", []) or [])
    exec_names = (
        r.all_executable_checks()
        if hasattr(r, "all_executable_checks")
        else list(_field(r, "executable_checks", []) or [])
    )

    if checks or exec_actions or ev_req or exec_names:
        lines.append(
            "### Verification Gate (check — evidence & L3, no prose-only claims)"
            if is_en else
            "### 校验门 (check —— 必须达标并附实跑证据)"
        )
        for c in checks:
            msg = (c.get("message") or "").strip()
            if msg:
                prefix = "- Gate: " if is_en else "- 门禁要求: "
                lines.append(prefix + msg)
        for ea in exec_actions:
            msg = (ea.get("message") or "").strip()
            chk = (ea.get("checker") or "").strip()
            if msg or chk:
                label = f"`{chk}`" if chk else ""
                lines.append(f"- L3 {label}: {msg}".strip())
        if ev_req:
            label = "- Required Evidence: " if is_en else "- 必须交付证据: "
            lines.append(label + ", ".join(f"`{e}`" for e in ev_req))
        if exec_names:
            label = "- Run MCP L3 Checkers: " if is_en else "- 调用 L3 校验器: "
            lines.append(label + ", ".join(f"`{n}`" for n in exec_names))

    examples = _field(r, "examples", []) or []
    if include_examples and examples:
        ex = examples[0]
        bad_txt = (ex.get("bad") or ex.get("input") or "").strip()
        good_txt = (ex.get("good") or ex.get("output") or "").strip()
        if bad_txt or good_txt:
            lines.append("### Example (Bad -> Good)" if is_en else "### 正反例 (Bad -> Good)")
            if bad_txt:
                lines.append(("- Avoid: " if is_en else "- 反例: ") + " ".join(bad_txt.splitlines()))
            if good_txt:
                lines.append(("- Prefer: " if is_en else "- 正例: ") + " ".join(good_txt.splitlines()))

    lines.append("")
    return "\n".join(lines)


def render_context(
    rules: Sequence,
    *,
    stage_label: str = "",
    limits: Optional[int] = None,
    max_chars: Optional[int] = None,
    include_examples: bool = True,
    lang: str = "zh",
    available_on_demand: Optional[Sequence[dict]] = None,
) -> str:
    """Compile rules into a high-signal markdown instruction block for an agent.

    Raw `pass_pattern` / `fail_pattern` regexes are intentionally omitted to
    prevent agents from gaming static gates. When `max_chars` is set, P0 rules
    are always emitted in full; lower-priority rules that exceed the budget are
    folded into a compact index pointing to `query_rules`.
    """
    rule_list = list(rules)
    if limits:
        rule_list = rule_list[:limits]
    if not rule_list and not available_on_demand:
        return ""

    is_en = lang == "en"
    header_lines: List[str] = [
        "# MATH-STDLIB — Executable Stage Guidance"
        if is_en else
        "# RULES STDLIB —— 可执行指令上下文"
    ]
    if stage_label:
        header_lines.append(f"## Stage: {stage_label}" if is_en else f"## 阶段: {stage_label}")
    header_lines.append("")
    out_parts: List[str] = ["\n".join(header_lines)]
    used_chars = len(out_parts[0])
    folded: List = []

    for r in rule_list:
        block = _render_single_rule(r, include_examples=include_examples, lang=lang)
        prio = (_field(r, "priority", "P2") or "P2").upper()
        if max_chars is not None and prio != "P0" and used_chars + len(block) > max_chars:
            folded.append(r)
            continue
        out_parts.append(block)
        used_chars += len(block)

    if folded:
        fold_lines = [
            "## Folded Rules (budget cap reached — fetch via `query_rules` if needed)"
            if is_en else
            "## 折叠规则索引（已达字符预算，按需用 `query_rules` 调取）"
        ]
        for r in folded:
            rid = _field(r, "id", "") or _field(r, "name", "")
            prio = _field(r, "priority", "P2")
            desc = _field(r, "description", "") or _field(r, "title", "")
            fold_lines.append(f"- [{prio}] `{rid}`: {desc}")
        fold_lines.append("")
        out_parts.append("\n".join(fold_lines))

    if available_on_demand:
        od_lines = [
            "## Available On-Demand Method Modules (pass `methods=[...]` to load)"
            if is_en else
            "## 可按需加载的方法模块（传 `methods=[...]` 载入）"
        ]
        for meta in available_on_demand:
            rid = meta.get("id", "")
            title = meta.get("title", "") or meta.get("description", "")
            tags = [t for t in meta.get("tags", []) if t not in ("core", "mcm", "cumcm", meta.get("stage", ""))]
            tag_str = ", ".join(tags[:5])
            od_lines.append(f"- `{rid}` ({title}) — tags: `{tag_str}`")
        od_lines.append("")
        out_parts.append("\n".join(od_lines))

    return "\n".join(out_parts).rstrip() + "\n"


def load(path: str) -> Optional[Rule]:
    try:
        with open(path, encoding="utf-8") as fh:
            return parse_rule(fh.read(), path=path)
    except OSError:
        return None
