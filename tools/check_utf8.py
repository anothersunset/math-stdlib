"""Validate that repo text files are UTF-8 and contain no replacement characters.

This is the CI-forward guard for the encoding convention (see .editorconfig /
.gitattributes). Rules, docs, and code are CJK-heavy, so a stray mis-encoded
file silently corrupts content on Windows; this tool makes that a hard error.

Exit code 0 if all scanned files are valid UTF-8 with no U+FFFD; 1 otherwise.
"""
from __future__ import annotations

import argparse
import os
import sys

# Text-bearing extensions to scan. Anything else is assumed binary.
TEXT_EXTS = {".md", ".mdc", ".py", ".json", ".yml", ".yaml", ".ps1", ".txt", ".cfg", ".ini", ".toml", ".ts", ".mts"}
# Paths to skip entirely (vcs, caches, venvs, vendored binaries, large dumps).
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".mypy_cache", ".pytest_cache", ".tox"}
DEFAULT_PATHS = [".", ]


def _skip_dir(name: str) -> bool:
    return name in SKIP_DIRS or name.startswith(".git")


def _iter_text_files(root: str):
    """Yield (path, relpath) for text-bearing files under root, in stable order."""
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not _skip_dir(d)]
        for fn in sorted(filenames):
            ext = os.path.splitext(fn)[1].lower()
            if ext in TEXT_EXTS:
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, root)
                yield full, rel


def check(root: str) -> tuple[list[str], int]:
    """Return (problems, count_of_files). Problem strings start with 'OK' or 'ERR'."""
    problems: list[str] = []
    count = 0
    for full, rel in _iter_text_files(root):
        count += 1
        try:
            with open(full, "rb") as fh:
                raw = fh.read()
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            problems.append(f"ERR {rel}: not valid UTF-8 at byte {exc.start}: {exc.reason}")
            continue
        if "\ufffd" in text:
            problems.append(f"ERR {rel}: contains U+FFFD replacement character")
            continue
        # LF-only enforcement (no stray CR) only for non-ps1; CI on Windows may
        # need to tolerate CR in ps1 files, but gitattributes normalizes anyway.
        if "\r" in text:
            problems.append(f"WARN {rel}: contains CR (line endings not LF)")
    return problems, count


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--path", nargs="+", default=DEFAULT_PATHS, help="root dirs to scan (default: .)")
    p.add_argument("--quiet", action="store_true", help="only print problems")
    args = p.parse_args(argv)

    all_problems: list[str] = []
    total_files = 0
    for root in args.path:
        problems, count = check(root)
        total_files += count
        all_problems.extend(problems)

    if not args.quiet:
        print(f"[check-utf8] scanned {total_files} text file(s)")
    for msg in all_problems:
        print(msg)

    errs = [m for m in all_problems if m.startswith("ERR")]
    if errs:
        print(f"[check-utf8] FAIL: {len(errs)} file(s) are not clean UTF-8")
        return 1
    if not args.quiet:
        print("[check-utf8] OK — all scanned text is UTF-8 (no replacement chars); CR w/ins reported as WARN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
