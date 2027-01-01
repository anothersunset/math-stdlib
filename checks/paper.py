"""L3 executable paper provenance & MCM/ICM hard-compliance checkers.

Pure-stdlib implementations (with optional pypdf / pdfinfo enhancement):
- verify_paper_numbers: Single-Source-of-Truth reconciliation between metrics.json,
  optional numbers.tex macros, and paper prose/claims (dual-mode).
- mcm_tex_compliance: Objective MCM/ICM LaTeX compliance (anonymity, broken refs,
  TODO/placeholders, raster PNG detection, structural anchors, no raw code dumps).
- pdf_limits: Strict <= 25 total PDF pages (including AI Use Report) & <= 20MB cap.
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
from typing import Any, Optional


def _get_dotted(data: dict, key: str) -> tuple[bool, Any]:
    """Lookup either a literal key or nested dot-separated path in a dict."""
    if key in data:
        return True, data[key]
    cur: Any = data
    for part in key.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return False, None
    return True, cur


def _extract_numeric_tokens(text: str) -> list[float]:
    """Extract numeric literals (handling commas, signs, scientific notation, percentages)."""
    cleaned = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)
    tokens: list[float] = []
    for m in re.finditer(r"(?<![A-Za-z_])[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", cleaned):
        try:
            tokens.append(float(m.group(0)))
        except ValueError:
            continue
    return tokens


def _value_in_text(target: float, text_numbers: list[float], tol: float) -> bool:
    """Check whether `target` (or target*100 for percentage display) appears in text within tol."""
    for num in text_numbers:
        if abs(num - target) <= tol:
            return True
        # Allow percentage representation (e.g. 0.152 in metrics.json written as 15.2% in paper)
        if 0.0 < abs(target) <= 1.0 and abs(num - target * 100.0) <= max(tol * 100.0, 0.05):
            return True
    return False


def _parse_latex_macros(numbers_tex: str) -> dict[str, str]:
    """Parse \\newcommand{\\Foo}{1.23} and \\def\\Foo{1.23} definitions."""
    macros: dict[str, str] = {}
    for m in re.finditer(r"\\(?:re)?newcommand\*?\{\\([A-Za-z@]+)\}(?:\[\d+\])?\{([^{}]*)\}", numbers_tex):
        macros[m.group(1)] = m.group(2).strip()
    for m in re.finditer(r"\\def\\([A-Za-z@]+)\{([^{}]*)\}", numbers_tex):
        macros[m.group(1)] = m.group(2).strip()
    return macros


def _load_text_or_path(payload: dict, text_key: str, path_key: str) -> str:
    if payload.get(text_key):
        return str(payload[text_key])
    p = payload.get(path_key)
    if p:
        with open(str(p), encoding="utf-8") as fh:
            return fh.read()
    return ""


def verify_paper_numbers(payload: dict) -> dict[str, Any]:
    """Dual-mode Single-Source-of-Truth reconciliation between metrics.json and paper."""
    metrics = payload.get("metrics")
    if metrics is None and payload.get("metrics_path"):
        with open(str(payload["metrics_path"]), encoding="utf-8") as fh:
            metrics = json.load(fh)
    if not isinstance(metrics, dict) or not metrics:
        raise ValueError("payload requires non-empty 'metrics' dict or readable 'metrics_path'")

    paper_text = _load_text_or_path(payload, "paper_text", "paper_path")
    numbers_tex = _load_text_or_path(payload, "numbers_tex", "numbers_tex_path")
    claims = payload.get("claims") or []
    required_keys = payload.get("required_keys") or []
    macro_map = payload.get("macro_map") or {}
    default_tol = float(payload.get("tolerance", 1e-2))

    if not paper_text and not numbers_tex and not claims:
        raise ValueError("provide 'paper_text'/'paper_path', 'numbers_tex'/'numbers_tex_path', or 'claims'")

    text_numbers = _extract_numeric_tokens(paper_text) if paper_text else []
    mismatches: list[dict[str, Any]] = []
    missing_in_paper: list[dict[str, Any]] = []
    verified: list[dict[str, Any]] = []

    # Mode 1: numbers.tex macros vs metrics.json (+ usage in paper_text)
    if numbers_tex:
        macros = _parse_latex_macros(numbers_tex)
        norm_metrics = {}

        def _flatten(d: dict, prefix: str = "") -> None:
            for k, v in d.items():
                full = f"{prefix}.{k}" if prefix else k
                if isinstance(v, dict):
                    _flatten(v, full)
                elif isinstance(v, (int, float)) and not isinstance(v, bool):
                    norm_metrics[re.sub(r"[^a-z0-9]", "", full.lower())] = (full, float(v))
                    norm_metrics[re.sub(r"[^a-z0-9]", "", k.lower())] = (full, float(v))

        _flatten(metrics)

        for macro_name, raw_val in macros.items():
            key = macro_map.get(macro_name)
            found = False
            expected_val: Optional[float] = None
            resolved_key = key or ""
            if key:
                found, val = _get_dotted(metrics, key)
                if found:
                    expected_val = float(val)
            else:
                norm_m = re.sub(r"[^a-z0-9]", "", macro_name.lower())
                if norm_m in norm_metrics:
                    resolved_key, expected_val = norm_metrics[norm_m]
                    found = True
            if not found or expected_val is None:
                mismatches.append({"mode": "macro", "macro": macro_name, "reason": "no matching key in metrics"})
                continue
            cleaned_macro = raw_val.replace(",", "").replace("\\%", "").replace("%", "").strip()
            try:
                macro_num = float(cleaned_macro)
            except ValueError:
                mismatches.append({"mode": "macro", "macro": macro_name, "raw": raw_val, "reason": "non-numeric macro value"})
                continue
            is_pct = "%" in raw_val
            cmp_expected = expected_val * 100.0 if (is_pct and 0.0 < abs(expected_val) <= 1.0) else expected_val
            tol = default_tol * (100.0 if is_pct else 1.0)
            if abs(macro_num - cmp_expected) > tol:
                mismatches.append({
                    "mode": "macro", "macro": macro_name, "key": resolved_key,
                    "macro_value": macro_num, "metrics_value": cmp_expected,
                    "diff": round(abs(macro_num - cmp_expected), 6),
                })
                continue
            if paper_text and (f"\\{macro_name}" not in paper_text):
                missing_in_paper.append({"mode": "macro", "macro": macro_name, "key": resolved_key, "reason": "macro defined but not referenced in paper"})
                continue
            verified.append({"mode": "macro", "macro": macro_name, "key": resolved_key, "value": macro_num})

    # Mode 2: explicit paper claims reconciliation
    for idx, claim in enumerate(claims):
        key = str(claim.get("key", ""))
        tol = float(claim.get("tol", default_tol))
        found, expected = _get_dotted(metrics, key)
        if not found:
            mismatches.append({"mode": "claim", "index": idx, "key": key, "reason": "key missing from metrics.json"})
            continue
        expected_f = float(expected)
        paper_val = float(claim["paper_value"])
        if abs(paper_val - expected_f) > tol:
            mismatches.append({
                "mode": "claim", "key": key, "label": claim.get("label", key),
                "paper_value": paper_val, "metrics_value": expected_f,
                "diff": round(abs(paper_val - expected_f), 6), "tol": tol,
            })
            continue
        if paper_text and not _value_in_text(paper_val, text_numbers, max(tol, 1e-6)):
            missing_in_paper.append({
                "mode": "claim", "key": key, "paper_value": paper_val,
                "reason": "claimed value not found in paper_text",
            })
            continue
        verified.append({"mode": "claim", "key": key, "value": paper_val})

    # Mode 3: required_keys presence in paper_text (when not already satisfied by macros)
    macro_keys_ok = {v["key"] for v in verified if v.get("mode") == "macro"}
    for key in required_keys:
        if key in macro_keys_ok:
            continue
        found, expected = _get_dotted(metrics, key)
        if not found:
            mismatches.append({"mode": "required_key", "key": key, "reason": "key missing from metrics.json"})
            continue
        expected_f = float(expected)
        if paper_text and not _value_in_text(expected_f, text_numbers, default_tol):
            missing_in_paper.append({
                "mode": "required_key", "key": key, "metrics_value": expected_f,
                "reason": "metric value not found in paper_text within tolerance",
            })
        else:
            verified.append({"mode": "required_key", "key": key, "value": expected_f})

    ok = (not mismatches) and (not missing_in_paper) and (len(verified) > 0)
    if ok:
        msg = f"Number provenance passed: {len(verified)} metric(s) reconciled with metrics.json"
    elif not verified and not mismatches and not missing_in_paper:
        msg = "Number provenance FAILED: no macros, claims, or required_keys were verified"
    else:
        msg = (f"Number provenance FAILED: {len(mismatches)} value mismatch(es), "
               f"{len(missing_in_paper)} missing/unreferenced in paper")

    return {
        "kind": "executable",
        "status": "pass" if ok else "fail",
        "severity": "info" if ok else "error",
        "message": msg,
        "evidence": {
            "verified_count": len(verified),
            "verified": verified,
            "mismatches": mismatches,
            "missing_in_paper": missing_in_paper,
        },
        "executed_by": "python:checks.paper:verify_paper_numbers",
    }


def mcm_tex_compliance(payload: dict) -> dict[str, Any]:
    """Objective hard-compliance scan for MCM/ICM LaTeX (or Markdown draft) manuscripts."""
    tex = _load_text_or_path(payload, "tex_text", "tex_path")
    if not tex.strip():
        raise ValueError("payload requires non-empty 'tex_text' or readable 'tex_path'")

    require_toc = bool(payload.get("require_toc", True))
    require_summary = bool(payload.get("require_summary", True))
    require_ai_report = bool(payload.get("require_ai_report", True))
    require_memo = bool(payload.get("require_memo", False))
    forbidden_terms = [str(t) for t in (payload.get("forbidden_identity_terms") or []) if str(t).strip()]
    max_code_lines = int(payload.get("max_inline_code_lines", 120))

    # Strip LaTeX comments (preserving escaped \%) for structural checks
    uncommented_lines = []
    for line in tex.splitlines():
        uncommented_lines.append(re.sub(r"(?<!\\)%.*$", "", line))
    clean = "\n".join(uncommented_lines)

    violations: list[dict[str, Any]] = []

    # 1. Anonymity redline (emails, university/school mentions, explicit forbidden terms)
    emails = re.findall(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", clean)
    if emails:
        violations.append({"code": "ANONYMITY_EMAIL", "detail": f"email address found: {emails[:3]}"})

    author_blocks = re.findall(r"\\author\{([^}]*)\}", clean)
    for ab in author_blocks:
        stripped_ab = re.sub(
            r"(Team\s*(?:Control\s*Number\s*)?(?:\\?#)?\s*(?:\d+|\\[A-Za-z@]+)|Control\s*Number\s*(?:\\?#)?\s*(?:\d+|\\[A-Za-z@]+)|\s+)",
            "",
            ab,
            flags=re.I,
        )
        if stripped_ab:
            violations.append({"code": "ANONYMITY_AUTHOR", "detail": f"non-anonymous \\author block: {ab[:60]}"})

    id_hits = []
    for kw in ("University", "College", "Institute of Technology", "School of", "大学", "学院"):
        for m in re.finditer(re.escape(kw), clean, flags=re.I):
            # Allow university names inside bibliography/references section
            ref_pos = min(
                [p for p in (
                    clean.lower().find("\\begin{thebibliography}"),
                    clean.lower().find("\\section{references}"),
                    clean.lower().find("\\section*{references}"),
                    clean.lower().find("# references"),
                    clean.lower().find("## references"),
                ) if p != -1] or [len(clean)]
            )
            if m.start() < ref_pos:
                id_hits.append(clean[max(0, m.start() - 15):m.end() + 15].strip())
    for term in forbidden_terms:
        if re.search(re.escape(term), clean, flags=re.I):
            id_hits.append(f"forbidden:{term}")
    if id_hits:
        violations.append({"code": "ANONYMITY_IDENTITY", "detail": f"possible identity leak before References: {id_hits[:3]}"})

    # 2. Unresolved placeholders / TODOs / broken refs
    placeholders = re.findall(r"\b(?:TODO|TBD|FIXME|XXX|Lorem ipsum|INSERT FIGURE|citation needed)\b|\?\?", clean)
    if placeholders:
        violations.append({"code": "UNRESOLVED_PLACEHOLDER", "detail": f"placeholders found: {placeholders[:5]}"})

    builtin_labels = {"LastPage", "VeryLastPage"}
    labels = set(re.findall(r"\\label\{([^}]+)\}", clean)) | builtin_labels
    refs = re.findall(r"\\(?:eq|page|auto|c)?ref\{([^}]+)\}", clean)
    broken_refs = sorted({r for r in refs if r not in labels})
    if broken_refs:
        violations.append({"code": "BROKEN_REF", "detail": f"unresolved \\ref/\\eqref targets: {broken_refs[:5]}"})

    # 3. Raster PNG/JPG images inside \includegraphics (unless line has % raster-ok)
    raster_hits = []
    for line in tex.splitlines():
        if "raster-ok" in line:
            continue
        for m in re.finditer(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+\.(?:png|jpg|jpeg|bmp))\}", line, flags=re.I):
            raster_hits.append(m.group(1))
    if raster_hits:
        violations.append({"code": "RASTER_IMAGE", "detail": f"bitmap images in \\includegraphics (use vector .pdf/.eps): {raster_hits[:5]}"})

    # 4. Structural anchors (Summary Sheet, TOC, References, AI Use Report, optional Memo)
    if require_summary:
        has_summary = bool(re.search(
            r"\\begin\{abstract\}|\\section\*?\{[^}]*Summary[^}]*\}|^#{1,3}\s+.*Summary",
            clean, flags=re.I | re.M,
        ))
        if not has_summary:
            violations.append({"code": "MISSING_SUMMARY", "detail": "Summary Sheet / abstract section not found"})

    if require_toc:
        has_toc = bool(re.search(r"\\tableofcontents|^#{1,3}\s+Contents\b", clean, flags=re.I | re.M))
        if not has_toc:
            violations.append({"code": "MISSING_TOC", "detail": "Table of Contents (\\tableofcontents) not found"})

    has_refs = bool(re.search(
        r"\\begin\{thebibliography\}|\\bibliography\{|\\printbibliography|\\section\*?\{[^}]*Reference|^#{1,3}\s+References",
        clean, flags=re.I | re.M,
    ))
    if not has_refs:
        violations.append({"code": "MISSING_REFERENCES", "detail": "References section/bibliography not found"})

    if require_ai_report:
        has_ai = bool(re.search(r"Report on Use of AI|AI Use Report|Use of AI", clean, flags=re.I))
        if not has_ai:
            violations.append({"code": "MISSING_AI_REPORT", "detail": "COMAP 'Report on Use of AI' section not found"})

    if require_memo:
        has_memo = bool(re.search(r"\\section\*?\{[^}]*(?:Memo|Memorandum|Letter)|^#{1,3}\s+.*(?:Memo|Memorandum|Letter)", clean, flags=re.I | re.M))
        if not has_memo:
            violations.append({"code": "MISSING_MEMO", "detail": "Required non-technical Memo/Letter section not found"})

    # 5. Guard against dumping raw source code into the 25-page MCM PDF
    code_lines = 0
    for m in re.finditer(r"\\begin\{(lstlisting|verbatim|minted)\}([\s\S]*?)\\end\{\1\}", clean):
        code_lines += len(m.group(2).splitlines())
    if re.search(r"\\lstinputlisting", clean):
        violations.append({"code": "RAW_CODE_DUMP", "detail": "\\lstinputlisting embeds raw source file into 25-page MCM PDF; use concise pseudocode instead"})
    elif code_lines > max_code_lines:
        violations.append({"code": "RAW_CODE_DUMP", "detail": f"{code_lines} lines of raw code in listings/verbatim exceeds {max_code_lines}-line MCM budget"})

    ok = len(violations) == 0
    msg = (
        f"MCM LaTeX compliance passed ({len(labels)} labels, {len(refs)} refs, 0 violations)"
        if ok else
        f"MCM LaTeX compliance FAILED with {len(violations)} violation(s): "
        + ", ".join(v["code"] for v in violations)
    )
    return {
        "kind": "executable",
        "status": "pass" if ok else "fail",
        "severity": "info" if ok else "error",
        "message": msg,
        "evidence": {
            "violation_count": len(violations),
            "violations": violations,
            "labels_count": len(labels),
            "refs_count": len(refs),
            "inline_code_lines": code_lines,
        },
        "executed_by": "python:checks.paper:mcm_tex_compliance",
    }


def _count_pdf_pages(pdf_path: str) -> tuple[int, str]:
    """Count PDF pages using pypdf, pdfinfo, or pure-stdlib PDF object scan."""
    # 1. Optional pypdf / PyPDF2
    for mod_name in ("pypdf", "PyPDF2"):
        try:
            mod = __import__(mod_name)
            reader = mod.PdfReader(pdf_path)
            return len(reader.pages), mod_name
        except Exception:
            pass
    # 2. Optional system pdfinfo
    if shutil.which("pdfinfo"):
        try:
            out = subprocess.check_output(["pdfinfo", pdf_path], stderr=subprocess.DEVNULL, text=True)
            m = re.search(r"^Pages:\s*(\d+)", out, re.M)
            if m:
                return int(m.group(1)), "pdfinfo"
        except Exception:
            pass
    # 3. Pure-stdlib fallback: parse /Type /Page (not /Pages) or /Count in root Pages dict
    with open(pdf_path, "rb") as fh:
        raw = fh.read()
    if not raw.startswith(b"%PDF"):
        raise ValueError(f"{pdf_path} is not a valid PDF file")
    leaf_pages = len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", raw))
    if leaf_pages > 0:
        return leaf_pages, "stdlib_pdf_scan"
    counts = [int(m.group(1)) for m in re.finditer(rb"/Count\s+(\d+)", raw)]
    if counts:
        return max(counts), "stdlib_pdf_count"
    return 0, "stdlib_pdf_scan"


def pdf_limits(payload: dict) -> dict[str, Any]:
    """Strict total PDF page-limit (<= 25 pages including AI Use Report) & file-size check."""
    max_pages = int(payload.get("max_pages", 25))
    max_mb = float(payload.get("max_mb", 20.0))

    pdf_path = payload.get("pdf_path")
    size_mb: Optional[float] = None
    method = "direct_count"
    if pdf_path:
        p = str(pdf_path)
        if not os.path.isfile(p):
            raise ValueError(f"PDF file not found: {p}")
        size_mb = os.path.getsize(p) / (1024.0 * 1024.0)
        page_count, method = _count_pdf_pages(p)
    elif "page_count" in payload:
        page_count = int(payload["page_count"])
        if "size_mb" in payload:
            size_mb = float(payload["size_mb"])
    else:
        raise ValueError("payload requires 'pdf_path' or 'page_count'")

    issues: list[str] = []
    if page_count <= 0:
        issues.append(f"invalid page_count={page_count}")
    if page_count > max_pages:
        issues.append(f"total pages {page_count} exceeds strict limit {max_pages} (all pages including AI report)")
    if size_mb is not None and size_mb > max_mb:
        issues.append(f"PDF size {size_mb:.2f} MB exceeds limit {max_mb:.1f} MB")

    ok = len(issues) == 0
    msg = (
        f"PDF limits passed: {page_count}/{max_pages} pages"
        + (f", {size_mb:.2f} MB" if size_mb is not None else "")
        if ok else
        "PDF limits FAILED: " + "; ".join(issues)
    )
    return {
        "kind": "executable",
        "status": "pass" if ok else "fail",
        "severity": "info" if ok else "error",
        "message": msg,
        "evidence": {
            "page_count": page_count,
            "max_pages": max_pages,
            "size_mb": round(size_mb, 3) if size_mb is not None else None,
            "max_mb": max_mb,
            "method": method,
            "issues": issues,
        },
        "executed_by": "python:checks.paper:pdf_limits",
    }


CHECKERS_PAPER = {
    "verify_paper_numbers": verify_paper_numbers,
    "mcm_tex_compliance": mcm_tex_compliance,
    "pdf_limits": pdf_limits,
}
