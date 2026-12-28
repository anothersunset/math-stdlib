"""MCP stdio server exposing the rule stdlib as tools for other agents.

This is what lets Claude Code / Codex / any Model Context Protocol client *call*
your stdlib. It speaks MCP over stdio using only the standard library (newline-
delimited JSON-RPC 2.0), so there is no third-party dependency to install and no
network port to open — the host agent spawns this process and talks to it over
stdin/stdout.

Configure it:
  * Claude Code:  repo-root `.mcp.json` (see the file in this repo) or
                  `claude mcp add stdlib -- python tools/mcp_server.py`
  * Codex:        `~/.codex/config.toml`
                      [mcp_servers.stdlib]
                      command = "python"
                      args = ["tools/mcp_server.py"]

Exposed tools
-------------
get_stage_guidance   Render a pipeline stage (or several) into an instruction block.
query_rules          Look up rules by stage/priority/tags/text.
run_quality_gate     Validate an artifact/text against the rules' `check` gates.
learn_lesson         Record a success/failure lesson as a draft rule.
stdlib_stats         Rule counts + self-audit status.
check_applicability  Decide whether an L3 checker applies to a structured payload.
run_executable_check Run one L3 checker and return evidence-bearing JSON.
run_stage_audit      Run L1 stage audit plus optional L3 checkers.

Run directly:   python tools/mcp_server.py     (reads JSON-RPC from stdin)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Callable, Dict, List

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import pipe, index, learn, gate, schema  # noqa: E402
from checks import run as run_check, CHECKERS, CHECKER_SPECS, applicability  # noqa: E402

PROTOCOL_VERSION = "2025-06-18"
SERVER_INFO = {"name": "math-stdlib", "version": "1.0.0"}


# --- tool handlers ----------------------------------------------------------
def _text(content: str) -> List[dict]:
    return [{"type": "text", "text": content}]


def _json_result(obj: dict) -> dict:
    return {"content": _text(json.dumps(obj, ensure_ascii=False, indent=2)), "isError": False}


def hand_get_stage_guidance(args: dict) -> dict:
    stage = args.get("stage")
    stages = args.get("stages") or ([stage] if stage else [])
    domain = args.get("domain", "cumcm")
    priority = args.get("priority")
    tag = args.get("tag")
    track = args.get("track")
    methods = args.get("methods")
    max_chars = args.get("max_chars")
    if max_chars is None and domain == "mcm":
        max_chars = 3500
    include_examples = args.get("include_examples", True)
    include_drafts = args.get("include_drafts", False)
    include_core = args.get("include_core")
    stdin_text = args.get("context", "")
    if not stages:
        raise ValueError("provide either 'stage' or a non-empty 'stages' list")
    out = pipe.chain(
        stages,
        domain=domain,
        priority=priority,
        tag=tag,
        track=track,
        methods=methods,
        max_chars=max_chars,
        include_examples=include_examples,
        stdin_text=stdin_text,
        include_drafts=include_drafts,
        include_core=include_core,
        lang=args.get("lang"),
    )
    return {"content": _text(out), "isError": False}


def hand_query_rules(args: dict) -> dict:
    rules = index.query(
        stage=args.get("stage"),
        domain=args.get("domain", "cumcm"),
        priority=args.get("priority"),
        status=args.get("status"),
        tags=args.get("tags"),
        text=args.get("text"),
        track=args.get("track"),
        scope=args.get("scope"),
        checkpoint=args.get("checkpoint"),
        include_drafts=args.get("include_drafts", False),
        include_core=args.get("include_core"),
    )
    return _json_result({"count": len(rules), "rules": rules})


def hand_run_quality_gate(args: dict) -> dict:
    text = args.get("text", "")
    if not text:
        raise ValueError("'text' is required (the artifact/output to analyze)")
    res = gate.quality_gate(
        text,
        stage=args.get("stage"),
        domain=args.get("domain", "cumcm"),
        include_drafts=args.get("include_drafts", False),
        min_priority=args.get("min_priority"),
        track=args.get("track"),
        include_core=args.get("include_core"),
    )
    return _json_result(res)


def hand_learn_lesson(args: dict) -> dict:
    kind = args.get("kind", "success")
    if kind not in ("success", "failure"):
        raise ValueError("kind must be 'success' or 'failure'")
    r = learn.learn(
        kind=kind,
        stage=args.get("stage", "meta"),
        name=args.get("name", "lesson"),
        evidence=args.get("evidence", ""),
        domain=args.get("domain", "cumcm"),
        priority=args.get("priority"),
        update_id=args.get("update"),
        apply=args.get("apply", False),
        pass_pattern=args.get("pass_pattern"),
        fail_pattern=args.get("fail_pattern"),
    )
    return _json_result({"wrote": os.path.relpath(index.resolve_path(r["path"]), index.ROOT),
                         "rule_id": r["rule_id"], "version": r["version"],
                         "status": r["status"], "priority": r["priority"],
                         "applied": r["applied"]})


def hand_stdlib_stats(args: dict) -> dict:
    stats = index.stats()
    audit = gate.audit()
    return _json_result({"stats": stats, "audit_ok": audit["ok"],
                         "audit_errors": audit["errors"][:20]})


def hand_run_executable_check(args: dict) -> dict:
    """Run one L3 executable checker, returning evidence-bearing JSON."""
    name = args.get("checker")
    if not name:
        raise ValueError("'checker' is required")
    payload = args.get("input")
    if not isinstance(payload, dict):
        raise ValueError("'input' must be a JSON object")
    try:
        result = run_check(name, payload, rule_id=args.get("rule_id", ""))
    except (KeyError, ValueError) as exc:
        result = {"kind": "executable", "status": "error",
                  "severity": "error", "message": str(exc), "evidence": {}}
        if args.get("rule_id"):
            result = {"rule_id": args["rule_id"], **result}
    return _json_result(result)




def hand_check_applicability(args: dict) -> dict:
    """Return Q5 applicability for one checker or all registered checkers."""
    payload = args.get("input", {})
    if not isinstance(payload, dict):
        raise ValueError("'input' must be a JSON object when provided")
    name = args.get("checker")
    names = [name] if name else sorted(CHECKERS)
    decisions = {}
    for checker in names:
        try:
            decisions[checker] = {**CHECKER_SPECS[checker], **applicability(checker, payload)}
        except KeyError as exc:
            decisions[checker] = {"applicable": False, "reason": str(exc)}
    return _json_result({"decisions": decisions})

def _compact_evidence(statuses: list) -> list:
    """Trim per-check evidence for the audit snippet (drop empty patterns)."""
    return [{"pass_pattern": c.get("pass_pattern", ""), "fail_pattern": c.get("fail_pattern", ""),
             "message": c.get("message", ""), "status": c.get("status")}
            for c in statuses]


def _append_learn_log(stage: str, summary: dict) -> None:
    import datetime
    fmt = datetime.datetime.now().isoformat(timespec="seconds")
    log_dir = os.path.join(index.ROOT, "logs", "learn")
    os.makedirs(log_dir, exist_ok=True)
    path = os.path.join(log_dir, f"{datetime.date.today().isoformat()}.md")
    line = (f"- audit {stage} @ {fmt}: total={summary['total']} "
            f"pass={summary['pass']} missing={summary['missing']} "
            f"violation={summary['violation']}\n")
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(line)


def hand_run_stage_audit(args: dict) -> dict:
    """Stage-level audit: L1 static gate + optional L3 executable checks.

    Returns the per-rule ``rule_id -> status/evidence`` audit snippet and an
    aggregate summary, which is exactly what an agent emits at each of the
    9 pipeline stages. If ``learn`` is true, a one-line record is appended to
    logs/learn/ (self-improvement loop).
    """
    stage = args.get("stage")
    text = args.get("text", "")
    if not stage:
        raise ValueError("'stage' is required")
    if not text:
        raise ValueError("'text' is required (the section/artifact to audit)")
    domain = args.get("domain", "cumcm")
    checks = args.get("checks") or []

    gate_res = gate.quality_gate(text, stage=stage, domain=domain,
                                 include_drafts=args.get("include_drafts", False),
                                 min_priority=args.get("min_priority"),
                                 track=args.get("track"),
                                 include_core=args.get("include_core"))

    items = []
    for r in gate_res["rules"]:
        status = r["status"]
        items.append({
            "rule_id": r["id"],
            "level": "L1",
            "status": status,
            "message": "static gate" if status == "pass" else f"static gate: {status}",
            "checks": _compact_evidence(r["checks"]) if status != "pass" else [],
        })

    # L3 executable checkers, validated against a structured payload
    payload = args.get("payload") or {}
    if isinstance(payload, dict):
        for name in checks:
            try:
                res = run_check(name, payload, rule_id=f"{stage}:exec:{name}")
            except (KeyError, ValueError) as exc:
                items.append({"rule_id": f"{stage}:exec:{name}", "level": "L3",
                              "status": "error", "message": str(exc), "checks": []})
                continue
            items.append({"rule_id": res.get("rule_id", f"{stage}:exec:{name}"),
                          "level": "L3", "status": res.get("status"),
                          "message": res.get("message"),
                          "checks": res.get("evidence", {})})

    summary = gate_res["summary"]
    if args.get("learn"):
        _append_learn_log(stage, summary)

    return _json_result({"stage": stage, "domain": domain,
                         "items": items, "summary": summary})


TOOLS: Dict[str, dict] = {
    "get_stage_guidance": {
        "description": (
            "Compile one or more pipeline stages into a budgeted, regex-free instruction block. "
            "Supports domain inheritance (domain='mcm' inherits core+mcm), track routing (C/D/E), "
            "and on-demand method loading (methods=['ml','timeseries',...])."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "stage": {"type": "string", "description": "A single stage, e.g. 'read_prob'."},
                "stages": {"type": "array", "items": {"type": "string"},
                           "description": "Alternative: an ordered list of stages to chain."},
                "domain": {"type": "string", "default": "cumcm", "description": "cumcm | mcm | core"},
                "track": {"type": "string", "description": "Optional track filter (A|B|C|D|E|F)."},
                "methods": {"type": "array", "items": {"type": "string"},
                            "description": "On-demand method tags to load, e.g. ['ml', 'timeseries', 'network']."},
                "priority": {"type": "string", "description": "Only rules at/above this priority (P0..P3)."},
                "tag": {"type": "string"},
                "max_chars": {"type": "integer", "description": "Soft per-stage character budget (defaults to 3500 for mcm)."},
                "include_examples": {"type": "boolean", "default": True},
                "include_core": {"type": "boolean", "description": "Override default core inheritance."},
                "include_drafts": {"type": "boolean", "default": False},
                "lang": {"type": "string", "enum": ["zh", "en"]},
                "context": {"type": "string", "description": "Incoming context to prepend (upstream output)."},
            },
            "required": [],
        },
    },
    "query_rules": {
        "description": "Look up rules by domain (with core inheritance), stage, track, scope, checkpoint, priority, tags, or text.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "stage": {"type": "string"},
                "domain": {"type": "string", "default": "cumcm"},
                "track": {"type": "string"},
                "scope": {"type": "string", "enum": ["always", "on_demand"]},
                "checkpoint": {"type": "string", "enum": ["CP1", "CP2", "CP3"]},
                "priority": {"type": "string"},
                "status": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
                "text": {"type": "string", "description": "Full-text search over id/title/summary/description."},
                "include_core": {"type": "boolean"},
                "include_drafts": {"type": "boolean", "default": False},
            },
            "required": [],
        },
    },
    "run_quality_gate": {
        "description": ("Static-analyze an artifact/text against the rules' check gates."
                        " Returns pass/missing/violation per rule."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "The candidate output/artifact to analyze."},
                "stage": {"type": "string"},
                "domain": {"type": "string", "default": "cumcm"},
                "track": {"type": "string"},
                "min_priority": {"type": "string"},
                "include_core": {"type": "boolean"},
                "include_drafts": {"type": "boolean", "default": False},
            },
            "required": ["text"],
        },
    },
    "learn_lesson": {
        "description": ("Record a success/failure lesson as a draft rule (self-improvement loop)."
                        " New rules land in rules/_drafts/ unless 'apply' is true."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "kind": {"type": "string", "enum": ["success", "failure"]},
                "stage": {"type": "string", "default": "meta"},
                "name": {"type": "string"},
                "evidence": {"type": "string"},
                "domain": {"type": "string", "default": "cumcm"},
                "priority": {"type": "string"},
                "update": {"type": "string", "description": "Existing rule id to extend."},
                "apply": {"type": "boolean", "default": False},
            },
            "required": ["stage", "evidence"],
        },
    },
    "stdlib_stats": {
        "description": "Return rule counts by stage/status plus the result of the stdlib self-audit.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    "check_applicability": {
        "description": ("Determine whether one or all L3 checkers apply to a structured"
                        " payload. Returns the required input field and applicability reason (Q5)."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "checker": {"type": "string", "description": "Optional checker; omit to inspect all checkers."},
                "input": {"type": "object", "description": "Candidate structured payload."},
            },
            "required": [],
        },
    },
    "run_executable_check": {
        "description": ("Run one L3 executable checker (weights_sum, probabilities_sum,"
                        " scores_range, residual_whiteness) against a structured payload"
                        " and return evidence-bearing JSON, including applicability (Q5)."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "checker": {"type": "string",
                            "description": "One of: weights_sum, probabilities_sum, scores_range, residual_whiteness."},
                "input": {"type": "object", "description": "Payload for the checker, e.g. {'weights': [...]}."},
                "rule_id": {"type": "string", "description": "Optional rule_id to stamp on the evidence."},
            },
            "required": ["checker", "input"],
        },
    },
    "run_stage_audit": {
        "description": ("Stage-level audit: static (L1) gate over a section/text plus optional"
                        " executable (L3) checks, returning the per-rule rule_id->status/evidence"
                        " audit snippet. Set 'learn' to persist a one-line record to logs/learn/."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "stage": {"type": "string", "description": "Pipeline stage to audit, e.g. 'verify'."},
                "text": {"type": "string", "description": "The section/artifact the agent produced."},
                "checks": {"type": "array", "items": {"type": "string"},
                           "description": "Executable checker names to also run against 'payload'."},
                "payload": {"type": "object", "description": "Structured input for the executable checks."},
                "domain": {"type": "string", "default": "cumcm"},
                "track": {"type": "string", "description": "Optional competition track (A|B|C|D|E|F)."},
                "min_priority": {"type": "string"},
                "include_core": {"type": "boolean"},
                "include_drafts": {"type": "boolean", "default": False},
                "learn": {"type": "boolean", "default": False,
                          "description": "Append a one-line audit record to logs/learn/."},
            },
            "required": ["stage", "text"],
        },
    },
}

_HANDLERS: Dict[str, Callable] = {
    "get_stage_guidance": hand_get_stage_guidance,
    "query_rules": hand_query_rules,
    "run_quality_gate": hand_run_quality_gate,
    "learn_lesson": hand_learn_lesson,
    "stdlib_stats": hand_stdlib_stats,
    "check_applicability": hand_check_applicability,
    "run_executable_check": hand_run_executable_check,
    "run_stage_audit": hand_run_stage_audit,
}


# --- JSON-RPC plumbing ------------------------------------------------------
def _log(msg: str) -> None:
    """Diagnostics to stderr only; stdout is reserved for protocol messages."""
    sys.stderr.write(msg + "\n")
    sys.stderr.flush()


def _send(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _tools_list() -> List[dict]:
    return [{"name": n, "description": t["description"], "inputSchema": t["inputSchema"]}
            for n, t in TOOLS.items()]


def _handle_call(params: dict) -> dict:
    name = params.get("name")
    arguments = params.get("arguments") or {}
    if name not in _HANDLERS:
        return {"content": _text(f"unknown tool: {name}"), "isError": True}
    try:
        return _HANDLERS[name](arguments)
    except Exception as exc:  # noqa: BLE001 — surface failures to the client
        return {"content": _text(f"{type(exc).__name__}: {exc}"), "isError": True}


def serve() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            _log(f"skip non-JSON line: {line[:80]}")
            continue
        method = msg.get("method")
        req_id = msg.get("id")
        if method == "initialize":
            _send({"jsonrpc": "2.0", "id": req_id, "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": SERVER_INFO,
            }})
        elif method == "notifications/initialized":
            continue  # notification: no reply
        elif method == "ping":
            _send({"jsonrpc": "2.0", "id": req_id, "result": {}})
        elif method == "tools/list":
            _send({"jsonrpc": "2.0", "id": req_id, "result": {"tools": _tools_list()}})
        elif method == "tools/call":
            _send({"jsonrpc": "2.0", "id": req_id, "result": _handle_call(msg.get("params", {}))})
        elif method == "shutdown":
            _send({"jsonrpc": "2.0", "id": req_id, "result": {}})
            return 0
        elif method is not None:
            _send({"jsonrpc": "2.0", "id": req_id,
                   "error": {"code": -32601, "message": f"method not found: {method}"}})
        else:
            _send({"jsonrpc": "2.0", "id": req_id,
                   "error": {"code": -32600, "message": "invalid request"}})
    return 0


def main(argv: List[str] = None) -> int:
    p = argparse.ArgumentParser(description="MCP stdio server for the rule stdlib.")
    p.add_argument("--list-tools", action="store_true", help="print the tool list as JSON and exit")
    p.add_argument("--check", action="store_true", help="run the stdlib self-audit and exit")
    args = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    if args.list_tools:
        print(json.dumps(_tools_list(), ensure_ascii=False, indent=2))
        return 0
    if args.check:
        res = gate.audit()
        print(json.dumps({"ok": res["ok"], "errors": res["errors"][:30]}, ensure_ascii=False, indent=2))
        return 0 if res["ok"] else 1
    return serve()


if __name__ == "__main__":
    raise SystemExit(main())
