"""Batch-convert a markdown corpus into draft rules for the stdlib.

This is the "seed toward thousands" mechanism: it walks every .md file under a
corpus directory, splits each file into sections by markdown heading, and emits
one *draft* .mdc rule per meaningful section into ``rules/_drafts/``.

Drafts are written with ``status: draft`` so they cannot silently weaken the live
stdlib. After a human/agent reviews a draft, they promote it (move it into
``rules/cumcm/<stage>/`` and bump ``status: active``) — or delete it.

Usage
-----
    python tools/ingest_docs.py                       # _docs/*.md -> rules/_drafts/
    python tools/ingest_docs.py --source _docs --limit 20
    python tools/ingest_docs.py --stage verify --domain cumcm
    python tools/ingest_docs.py --dry-run             # report, write nothing
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from typing import List, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import learn  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DEFAULT_SOURCE = os.path.join(ROOT, "_docs")
DEFAULT_OUT = os.path.join(ROOT, "rules", "_drafts")

# A section needs this much real content to be worth a rule.
DEFAULT_MIN_CHARS = 40

_HEADING_RE = re.compile(r"^(#{1,4})\s+(.+?)\s*$")
_BULLET_RE = re.compile(r"^\s*[-*]\s+")


def _slug(text: str) -> str:
    """ASCII slug; fall back to a short hash for CJK-only headings."""
    import hashlib
    s = re.sub(r"[^a-z0-9-]+", "-", text.strip().lower()).strip("-")
    s = re.sub(r"-+", "-", s)
    if s:
        return s
    return "r" + hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]


def split_sections(text: str) -> List[dict]:
    """Return [{'heading','level','body'}] for each heading-delimited block."""
    sections: List[dict] = []
    cur: Optional[dict] = None
    for raw in text.splitlines():
        m = _HEADING_RE.match(raw)
        if m:
            if cur is not None:
                sections.append(cur)
            cur = {"level": len(m.group(1)), "heading": m.group(2).strip(), "body": []}
        else:
            if cur is None:
                continue
            cur["body"].append(raw)
    if cur is not None:
        sections.append(cur)
    out = []
    for s in sections:
        s["body"] = "\n".join(s["body"]).strip()
        if s["body"]:
            out.append(s)
    return out


def _first_sentence(text: str) -> str:
    # Cut at the first sentence boundary (。 / . / newline), keep it short.
    for sep in ("。", ". ", "\n"):
        idx = text.find(sep)
        if 0 < idx < 80:
            return text[: idx + len(sep)].strip()
    return text[:80].strip()


def _split_instruct(body: str) -> List[str]:
    """Turn a body into instruct bullets: keep bullet lines, collapse prose."""
    bullets = [l.strip()[2:].strip() for l in body.splitlines() if _BULLET_RE.match(l)]
    if bullets:
        return bullets
    # No bullets: use the first paragraph as one admonition.
    para = next((p.strip() for p in body.split("\n\n") if p.strip()), body.strip())
    return [para[:400]]


def section_to_rule(section: dict, *, source: str, stage: str, domain: str,
                    index: int, min_chars: int) -> Optional[str]:
    body = section["body"]
    if len(body) < min_chars:
        return None
    # Skip pure header/toc lists (e.g. a heading followed only by links/nothing).
    text_only = re.sub(r"\[[^\]]*\]\([^)]*\)", "", body).strip()
    if len(text_only) < min_chars:
        return None

    heading = section["heading"]
    name = f"{stage}.{_slug(heading)}"
    summary = _first_sentence(body)
    instruct = _split_instruct(body)
    priority = "P2"
    ver = 1
    tags = [domain, stage, "ingested"]
    context = body
    # First 200 chars are the summary/description; the whole body is context.
    return learn.render_mdc(
        name=name,
        title=heading,
        summary=summary,
        stage=stage,
        domain=domain,
        priority=priority,
        version=ver,
        source=source,
        tags=tags,
        context=context,
        instruct=instruct,
        checks=[],
        examples=None,
        status="draft",
    )


def ingest(*, source: str, out: str, stage: str, domain: str, limit: int,
           min_chars: int, dry_run: bool) -> List[str]:
    if not os.path.isdir(source):
        raise SystemExit(f"source dir not found: {source}")
    os.makedirs(out, exist_ok=True)

    md_files = sorted(
        os.path.join(dp, f)
        for dp, _dn, fn in os.walk(source)
        for f in fn if f.lower().endswith(".md")
    )
    written: List[str] = []
    count = 0
    for md_path in md_files:
        rel = os.path.relpath(md_path, source)
        with open(md_path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        for section in split_sections(text):
            if count >= limit:
                break
            doc = section_to_rule(section, source=rel, stage=stage, domain=domain,
                                  index=count, min_chars=min_chars)
            if doc is None:
                continue
            # rule_id comes from the <rule> name block so filename matches it.
            rule_id = f"{stage}.{_slug(section['heading'])}"
            target = os.path.join(out, f"{rule_id}.mdc")
            i = 1
            while os.path.exists(target):
                target = os.path.join(out, f"{rule_id}.{i}.mdc")
                i += 1
            if dry_run:
                print(f"[dry-run] {os.path.relpath(target, ROOT)}")
            else:
                with open(target, "w", encoding="utf-8") as fh:
                    fh.write(doc)
                written.append(os.path.relpath(target, ROOT))
                print(f"[ingest] {os.path.relpath(target, ROOT)}")
            count += 1
    print(f"done: {count} section(s) -> {os.path.relpath(out, ROOT)}" +
          (" (dry run, nothing written)" if dry_run else f" ({len(written)} file(s))"))
    return written


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Batch-convert docs into draft stdlib rules.")
    p.add_argument("--source", default=DEFAULT_SOURCE, help="corpus dir of .md files")
    p.add_argument("--out", default=DEFAULT_OUT, help="target dir for draft .mdc rules")
    p.add_argument("--stage", default="meta", help="stage tag for all generated drafts")
    p.add_argument("--domain", default="cumcm")
    p.add_argument("--limit", type=int, default=1000, help="max sections to convert")
    p.add_argument("--min-chars", type=int, default=DEFAULT_MIN_CHARS,
                   help="minimum body length to emit a rule")
    p.add_argument("--dry-run", action="store_true", help="only report what would be written")
    args = p.parse_args(argv)
    ingest(source=args.source, out=args.out, stage=args.stage, domain=args.domain,
           limit=args.limit, min_chars=args.min_chars, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
