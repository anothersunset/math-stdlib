"""Unix-pipe-like composition over the rule stdlib.

A pipeline is an ordered list of stages, e.g.

    read_prob | model | solve | verify | optimality | write | typeset | submit

Each stage pulls the rule set for that stage out of the index and appends the
rendered guidance to a running *context*. The context is threaded so downstream
stages see the accumulated instructions — exactly like data flowing through a
Unix pipeline.

Two usage modes give genuine stdin/stdout semantics:

1. Single process, chained in argv:
       python -m engine.pipe read_prob model solve --domain cumcm

2. OS-level pipeline (each stage is its own process, context flows via stdin):
       python -m engine.pipe read_prob < task.txt \
         | python -m engine.pipe model \
         | python -m engine.pipe solve \
         | python -m engine.pipe submit

In mode 2 the stdin is appended to the emitted context so the chain builds up.
"""
from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from . import index, schema


def render_stage(stage: str, ctx: str = "", *, domain: str = "cumcm",
                 priority: Optional[str] = None, tag: Optional[str] = None,
                 include_drafts: bool = False) -> str:
    """Render the guidance for one stage, appending incoming `ctx`."""
    kwargs: dict = {"stage": stage, "domain": domain, "include_drafts": include_drafts}
    if priority:
        kwargs["priority"] = priority
    if tag:
        kwargs["tags"] = [tag]
    # The index is a lightweight lookup; load each rule's full body (actions,
    # context, examples) from its file so rendered guidance carries the content.
    rules = [schema.load(index.resolve_path(r["path"])) for r in index.query(**kwargs) if r.get("path")]
    rules = [r for r in rules if r is not None]
    labels = dict(zip(index.STAGES, [
        "读题/问题解析", "建模", "求解", "独立校验", "最优性论证/分级表述",
        "写作/摘要", "排版/LaTeX", "提交/合规", "元规则/自省自学习",
    ]))
    label = labels.get(stage, stage)
    block = schema.render_context(rules, stage_label=label)
    header = f"\n\n=== STAGE: {stage} ({label}) ==="
    if not block.strip():
        block = f"{header}\n(此阶段暂无规则，仅保留上下文)\n"
    # Prepend incoming context so the chain accumulates upstream guidance.
    body = f"{header}\n{block}"
    if ctx:
        body = ctx + "\n" + body
    return body


def chain(stages: List[str], *, domain: str = "cumcm", priority: Optional[str] = None,
          tag: Optional[str] = None, stdin_text: str = "",
          include_drafts: bool = False) -> str:
    ctx = stdin_text.strip()
    for s in stages:
        ctx = render_stage(s, ctx, domain=domain, priority=priority, tag=tag,
                           include_drafts=include_drafts)
    return ctx


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Compose the rule stdlib like a Unix pipeline.")
    p.add_argument("stages", nargs="*", help="pipeline stage names, in order")
    p.add_argument("--domain", default="cumcm")
    p.add_argument("--priority", default=None, help="only rules at or above this priority (P0..P3)")
    p.add_argument("--tag", default=None, help="only rules carrying this tag")
    p.add_argument("--include-drafts", action="store_true", help="include draft rules in output")
    p.add_argument("--stdin", action="store_true", help="read prepended context from stdin")
    p.add_argument("--stages-only", action="store_true", help="print available stage names and exit")
    args = p.parse_args(argv)

    if args.stages_only:
        for s in index.STAGES:
            print(s)
        return 0

    stages = [s for s in args.stages if s != "|"]
    if not stages:
        p.print_help()
        return 1

    # Emit UTF-8 even when stdout is a pipe/file (Windows defaults to the ANSI
    # codepage otherwise, which garbles CJK rule text).
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    # Only read stdin when explicitly requested (--stdin). Auto-reading in a
    # non-interactive shell blocks forever on an open stdin, which turns a simple
    # `python -m engine.pipe read_prob model` into a hang.
    stdin_text = ""
    if args.stdin:
        stdin_text = sys.stdin.read()

    out = chain(stages, domain=args.domain, priority=args.priority,
                tag=args.tag, stdin_text=stdin_text,
                include_drafts=args.include_drafts)
    sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
