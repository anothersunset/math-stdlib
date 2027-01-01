"""Unix-pipe-like composition and context-budgeted prompt compiler over the rule stdlib.

Supports multi-domain inheritance (`core + mcm`), track routing (`C`/`D`/`E`),
on-demand method module loading (`methods=[...]`), and character-budget folding
(`max_chars`) to keep stage prompts crisp and prevent attention dilution.
"""
from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from . import index, schema

STAGE_LABELS_ZH = dict(zip(index.STAGES, [
    "读题/问题解析", "建模", "求解", "独立校验", "最优性论证/分级表述",
    "写作/摘要", "排版/LaTeX", "提交/合规", "元规则/自省自学习",
]))

STAGE_LABELS_EN = dict(zip(index.STAGES, [
    "Problem Formulation & EDA",
    "Modeling & Architecture",
    "Solving & Implementation",
    "Independent Verification",
    "Optimality & Sensitivity",
    "Academic Writing & Storytelling",
    "LaTeX Typesetting & Figures",
    "Submission & 25-Page Compliance",
    "Meta & Self-Learning",
]))


def render_stage(
    stage: str,
    ctx: str = "",
    *,
    domain: str = "cumcm",
    priority: Optional[str] = None,
    tag: Optional[str] = None,
    track: Optional[str] = None,
    methods: Optional[List[str]] = None,
    max_chars: Optional[int] = None,
    include_examples: bool = True,
    include_drafts: bool = False,
    include_core: Optional[bool] = None,
    lang: Optional[str] = None,
) -> str:
    """Compile the guidance for one stage, prepending incoming `ctx`."""
    resolved_lang = lang or ("en" if domain == "mcm" else "zh")
    selected_meta, available_od = index.select_for_stage(
        stage,
        domain=domain,
        priority=priority,
        tag=tag,
        track=track,
        methods=methods,
        include_drafts=include_drafts,
        include_core=include_core,
    )
    rules = [schema.load(index.resolve_path(r["path"])) for r in selected_meta if r.get("path")]
    rules = [r for r in rules if r is not None]

    labels = STAGE_LABELS_EN if resolved_lang == "en" else STAGE_LABELS_ZH
    label = labels.get(stage, stage)
    stage_banner = label
    if track:
        stage_banner += f" [Track {track.upper()}]"
    if methods:
        stage_banner += f" [Methods: {', '.join(methods)}]"

    block = schema.render_context(
        rules,
        stage_label=stage_banner,
        max_chars=max_chars,
        include_examples=include_examples,
        lang=resolved_lang,
        available_on_demand=available_od if available_od else None,
    )
    header = f"\n\n=== STAGE: {stage} ({label}) ==="
    if not block.strip():
        empty_note = "(No rules matched this stage; preserving upstream context)" if resolved_lang == "en" else "(此阶段暂无规则，仅保留上下文)"
        block = f"{empty_note}\n"
    body = f"{header}\n{block}"
    if ctx:
        body = ctx + "\n" + body
    return body


def chain(
    stages: List[str],
    *,
    domain: str = "cumcm",
    priority: Optional[str] = None,
    tag: Optional[str] = None,
    track: Optional[str] = None,
    methods: Optional[List[str]] = None,
    max_chars: Optional[int] = None,
    include_examples: bool = True,
    stdin_text: str = "",
    include_drafts: bool = False,
    include_core: Optional[bool] = None,
    lang: Optional[str] = None,
) -> str:
    ctx = stdin_text.strip()
    for s in stages:
        ctx = render_stage(
            s,
            ctx,
            domain=domain,
            priority=priority,
            tag=tag,
            track=track,
            methods=methods,
            max_chars=max_chars,
            include_examples=include_examples,
            include_drafts=include_drafts,
            include_core=include_core,
            lang=lang,
        )
    return ctx


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Compose the rule stdlib like a Unix pipeline.")
    p.add_argument("stages", nargs="*", help="pipeline stage names, in order")
    p.add_argument("--domain", default="cumcm", help="rule domain (cumcm | mcm | core)")
    p.add_argument("--track", default=None, help="competition track (A|B|C|D|E|F)")
    p.add_argument("--methods", default=None, help="comma-separated on-demand method tags (e.g. ml,timeseries)")
    p.add_argument("--priority", default=None, help="only rules at or above this priority (P0..P3)")
    p.add_argument("--tag", default=None, help="only rules carrying this tag")
    p.add_argument("--max-chars", type=int, default=None, help="soft per-stage character budget (folds lower-priority rules)")
    p.add_argument("--no-examples", action="store_true", help="omit Good/Bad examples from output")
    p.add_argument("--include-core", action="store_true", default=None, help="force inheriting core rules")
    p.add_argument("--include-drafts", action="store_true", help="include draft rules in output")
    p.add_argument("--lang", choices=["zh", "en"], default=None, help="override output chrome language")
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

    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    stdin_text = ""
    if args.stdin:
        stdin_text = sys.stdin.read()

    methods_list = [m.strip() for m in args.methods.split(",") if m.strip()] if args.methods else None

    out = chain(
        stages,
        domain=args.domain,
        priority=args.priority,
        tag=args.tag,
        track=args.track,
        methods=methods_list,
        max_chars=args.max_chars,
        include_examples=not args.no_examples,
        stdin_text=stdin_text,
        include_drafts=args.include_drafts,
        include_core=args.include_core,
        lang=args.lang,
    )
    sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
