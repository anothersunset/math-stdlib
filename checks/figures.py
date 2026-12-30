"""L3 executable figure-quality checker (AST script audit + vector PDF audit + LaTeX link check).

Pure Python standard library — zero external dependencies.
Catches publication-breaking plotting defects that filename-only checks miss:
1. Plotting script audit (`script_text` / `script_path`):
   - Bitmap exports (`savefig('*.png|*.jpg')` outside preview dirs)
   - Missing TrueType editable vector font (`pdf.fonttype = 42` or `apply_mcm_style()`)
   - Duplicate in-plot titles (`set_title`/`plt.title`/`suptitle`, allowing `(a)`/`(b)` multi-panel labels)
   - Banned rainbow/jet colormaps (`jet`, `rainbow`, `hsv`, `gist_rainbow`)
   - Missing axis labels (`set_xlabel`/`set_ylabel`)
   - Oversized `figsize` width (> 8.5 in) or distorted aspect ratios that crush LaTeX font legibility
2. Vector PDF asset audit (`pdf_paths` / `figures_dir`):
   - Valid non-empty `%PDF` files
   - Exact `/MediaBox` physical width/height check (1:1 print width discipline <= 8.5 in)
   - Pseudo-vector detection (PDF wrapping a raster `/Subtype /Image` with no vector font/path content)
3. LaTeX cross-check (`tex_text` / `tex_path` paired with `pdf_paths` / `figures_dir`):
   - Missing referenced figure files & optional orphan figure detection.
"""
from __future__ import annotations

import ast
import os
import re
import shutil
import subprocess
import zlib
from typing import Any, List, Optional, Tuple

BANNED_CMAPS = {"jet", "rainbow", "hsv", "gist_rainbow", "nipy_spectral", "brg"}
MAX_WIDTH_IN = 8.5
MIN_WIDTH_IN = 1.5
MAX_ASPECT = 4.5
MIN_ASPECT = 0.35


def _load_text(payload: dict, text_key: str, path_key: str) -> str:
    if payload.get(text_key):
        return str(payload[text_key])
    p = payload.get(path_key)
    if p:
        with open(str(p), encoding="utf-8") as fh:
            return fh.read()
    return ""


def _line_has_tag(lines: List[str], lineno: int, tags: Tuple[str, ...]) -> bool:
    if 1 <= lineno <= len(lines):
        low = lines[lineno - 1].lower()
        return any(t in low for t in tags)
    return False


def _const_str(node: ast.AST) -> Optional[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _const_num(node: ast.AST) -> Optional[float]:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    return None


def _is_panel_sublabel(title: str) -> bool:
    """Allow short multi-panel labels like '(a) Baseline' or 'a) Forecast'."""
    t = title.strip()
    return bool(re.match(r"^\(?[a-hA-H]\)\s*\S", t)) and len(t) <= 65


MCM_CHART_BUILDERS = (
    "plot_forecast_with_intervals",
    "plot_ablation_and_shap",
    "plot_pareto_frontier",
    "plot_network_resilience",
    "plot_policy_scenarios",
    "plot_tornado_sensitivity",
    "plot_regime_stacked_strategy",
    "plot_decision_heatmap",
    "plot_dual_axis_with_inset",
    "plot_schedule_and_response",
    "plot_three_panel_dashboard",
    "plot_radar_and_design_surface",
)

MCM_STYLE_HELPERS = ("apply_mcm_style", "make_figure") + MCM_CHART_BUILDERS


def _audit_script(script_text: str) -> Tuple[List[dict], dict]:
    violations: List[dict] = []
    lines = script_text.splitlines()
    try:
        tree = ast.parse(script_text)
    except SyntaxError as exc:
        violations.append({"code": "SCRIPT_SYNTAX_ERROR", "detail": f"line {exc.lineno}: {exc.msg}"})
        return violations, {"parsed": False}

    has_fonttype42 = (
        bool(re.search(r"pdf\.fonttype['\"]\s*[\]\s:=,]+42\b", script_text))
        or bool(re.search(r"\bfonttype\s*=\s*42\b", script_text))
        or any(h in script_text for h in MCM_STYLE_HELPERS)
    )
    has_xlabel = False
    has_ylabel = False
    has_plot_calls = False
    figsizes: List[Tuple[float, float]] = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        lineno = getattr(node, "lineno", 0)
        func_name = ""
        if isinstance(node.func, ast.Attribute):
            func_name = node.func.attr
        elif isinstance(node.func, ast.Name):
            func_name = node.func.id

        if func_name in ("plot", "bar", "barh", "scatter", "hist", "imshow", "contour", "contourf", "plot_surface", "boxplot", "violinplot"):
            has_plot_calls = True
        if func_name in ("set_xlabel", "xlabel"):
            has_xlabel = True
        if func_name in ("set_ylabel", "ylabel"):
            has_ylabel = True
        if func_name == "set":
            for kw in node.keywords:
                if kw.arg == "xlabel":
                    has_xlabel = True
                if kw.arg == "ylabel":
                    has_ylabel = True

        # 1. savefig bitmap export check (positional or fname=/path= kwarg; allow preview folders or explicit tags)
        if func_name in ("savefig", "save_vector_pdf"):
            arg0: Optional[str] = None
            if node.args:
                arg0 = _const_str(node.args[0]) or (
                    _const_str(node.args[1]) if func_name == "save_vector_pdf" and len(node.args) >= 2 else None
                )
            if arg0 is None:
                for kw in node.keywords:
                    if kw.arg in ("fname", "path"):
                        arg0 = _const_str(kw.value)
                        if arg0 is not None:
                            break
            if arg0 and re.search(r"\.(png|jpg|jpeg|bmp)$", arg0, flags=re.I):
                low_arg = arg0.lower()
                if "preview" not in low_arg and not _line_has_tag(lines, lineno, ("preview-only", "raster-ok")):
                    violations.append({
                        "code": "BITMAP_SAVEFIG",
                        "line": lineno,
                        "detail": f"savefig exports raster image {arg0!r}; export editable vector .pdf instead",
                    })

        # 2. Duplicate inner title check
        if func_name in ("set_title", "title", "suptitle") and node.args:
            if not _line_has_tag(lines, lineno, ("panel-label", "schematic-ok", "title-ok")):
                title_val = _const_str(node.args[0])
                if func_name == "suptitle" or title_val is None or not _is_panel_sublabel(title_val):
                    violations.append({
                        "code": "DUPLICATE_INNER_TITLE",
                        "line": lineno,
                        "detail": f"in-plot {func_name}() duplicates LaTeX \\caption (only '(a) ...' multi-panel labels allowed)",
                    })

        # 3. Banned rainbow / jet colormaps (string literal or plt.cm.jet / cm.rainbow attribute)
        if func_name in BANNED_CMAPS:
            violations.append({"code": "BANNED_RAINBOW_CMAP", "line": lineno, "detail": f"avoid perceptually misleading colormap '{func_name}'"})
        for kw in node.keywords:
            if kw.arg == "cmap":
                cmap_val = _const_str(kw.value)
                if cmap_val is None and isinstance(kw.value, ast.Attribute):
                    cmap_val = kw.value.attr
                elif cmap_val is None and isinstance(kw.value, ast.Name):
                    cmap_val = kw.value.id
                if cmap_val and cmap_val.lower() in BANNED_CMAPS:
                    violations.append({
                        "code": "BANNED_RAINBOW_CMAP",
                        "line": lineno,
                        "detail": f"banned rainbow/jet colormap cmap={cmap_val!r}; use colorblind-safe viridis/cividis/Okabe-Ito",
                    })
            # 4. 1:1 physical figsize check
            if kw.arg == "figsize" and isinstance(kw.value, (ast.Tuple, ast.List)) and len(kw.value.elts) == 2:
                w = _const_num(kw.value.elts[0])
                h = _const_num(kw.value.elts[1])
                if w is not None and h is not None and h > 0:
                    figsizes.append((w, h))
                    aspect = w / h
                    if w > MAX_WIDTH_IN and not _line_has_tag(lines, lineno, ("wide-ok",)):
                        violations.append({
                            "code": "OVERSIZED_FIGSIZE",
                            "line": lineno,
                            "detail": f"figsize=({w}, {h}) width {w}in > {MAX_WIDTH_IN}in shrinks fonts when placed in LaTeX; lock to <= 6.5in (1:1 print scale)",
                        })
                    elif (aspect > MAX_ASPECT or aspect < MIN_ASPECT) and not _line_has_tag(lines, lineno, ("aspect-ok",)):
                        violations.append({
                            "code": "DISTORTED_ASPECT",
                            "line": lineno,
                            "detail": f"figsize=({w}, {h}) aspect ratio {aspect:.2f} outside [{MIN_ASPECT}, {MAX_ASPECT}]",
                        })

    if not has_fonttype42:
        violations.append({
            "code": "MISSING_FONTTYPE_42",
            "detail": "script neither sets rcParams['pdf.fonttype']=42 nor calls apply_mcm_style() (TrueType vector text required)",
        })

    skip_axes = any(tag in script_text.lower() for tag in ("# schematic-ok", "# network-ok") + MCM_CHART_BUILDERS)
    if has_plot_calls and not skip_axes and not (has_xlabel and has_ylabel):
        violations.append({
            "code": "MISSING_AXIS_LABELS",
            "detail": "plotting script must set both x and y axis labels with physical units (set_xlabel & set_ylabel)",
        })

    return violations, {
        "parsed": True,
        "has_fonttype42": has_fonttype42,
        "has_xlabel": has_xlabel,
        "has_ylabel": has_ylabel,
        "figsizes": figsizes,
    }


def _expand_pdf_streams(raw: bytes) -> bytes:
    """Decompress FlateDecode object streams (e.g., pdflatex PDF 1.5 ObjStm) using pure stdlib zlib."""
    chunks = [raw]
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, flags=re.S):
        blob = m.group(1)
        if len(blob) > 2_000_000:
            continue
        try:
            chunks.append(zlib.decompress(blob))
        except Exception:
            continue
    return b"\n".join(chunks)


def _pdfinfo_size_in(pdf_path: str) -> Tuple[Optional[float], Optional[float]]:
    if not shutil.which("pdfinfo"):
        return None, None
    try:
        proc = subprocess.run(["pdfinfo", pdf_path], capture_output=True, text=True, check=False, timeout=5)
    except Exception:
        return None, None
    if proc.returncode != 0:
        return None, None
    m = re.search(r"Page size:\s*([0-9.]+)\s*x\s*([0-9.]+)\s*pts", proc.stdout)
    if not m:
        return None, None
    return round(float(m.group(1)) / 72.0, 3), round(float(m.group(2)) / 72.0, 3)


def _inspect_pdf_asset(pdf_path: str, *, allow_raster: bool = False) -> Tuple[List[dict], dict]:
    violations: List[dict] = []
    if not os.path.isfile(pdf_path):
        return [{"code": "MISSING_PDF", "file": pdf_path, "detail": f"figure PDF not found: {pdf_path}"}], {"exists": False}

    size_bytes = os.path.getsize(pdf_path)
    if size_bytes < 100:
        return [{"code": "EMPTY_PDF", "file": pdf_path, "detail": f"figure PDF too small ({size_bytes} bytes)"}], {"exists": True, "bytes": size_bytes}

    with open(pdf_path, "rb") as fh:
        raw = fh.read()
    if not raw.startswith(b"%PDF"):
        return [{"code": "INVALID_PDF", "file": pdf_path, "detail": "missing %PDF header"}], {"exists": True, "valid_pdf": False}

    # Inspect raw bytes first; decompress PDF 1.5 object streams if MediaBox or Font markers are compressed
    searchable = raw
    m = re.search(rb"/MediaBox\s*\[\s*([-0-9.]+)\s+([-0-9.]+)\s+([-0-9.]+)\s+([-0-9.]+)\s*\]", searchable)
    has_font = bool(re.search(rb"/Type\s*/Font\b", searchable))
    if (m is None or not has_font) and b"FlateDecode" in raw:
        searchable = _expand_pdf_streams(raw)
        if m is None:
            m = re.search(rb"/MediaBox\s*\[\s*([-0-9.]+)\s+([-0-9.]+)\s+([-0-9.]+)\s+([-0-9.]+)\s*\]", searchable)
        if not has_font:
            has_font = bool(re.search(rb"/Type\s*/Font\b|/BaseFont\b", searchable))

    # Parse physical dimensions in inches (72 pt = 1 inch), with optional pdfinfo fallback
    width_in: Optional[float] = None
    height_in: Optional[float] = None
    if m:
        x0, y0, x1, y1 = (float(m.group(i)) for i in range(1, 5))
        width_in = round(abs(x1 - x0) / 72.0, 3)
        height_in = round(abs(y1 - y0) / 72.0, 3)
    else:
        width_in, height_in = _pdfinfo_size_in(pdf_path)

    if width_in is not None:
        if width_in > MAX_WIDTH_IN:
            violations.append({
                "code": "OVERSIZED_PDF_WIDTH",
                "file": os.path.basename(pdf_path),
                "detail": f"PDF MediaBox width {width_in:.2f}in > {MAX_WIDTH_IN}in (will shrink text unreadably in LaTeX; target <= 6.5in)",
            })
        elif width_in < MIN_WIDTH_IN:
            violations.append({
                "code": "TINY_PDF_WIDTH",
                "file": os.path.basename(pdf_path),
                "detail": f"PDF MediaBox width {width_in:.2f}in < {MIN_WIDTH_IN}in",
            })
        if height_in and height_in > 0:
            aspect = width_in / height_in
            if aspect > MAX_ASPECT or aspect < MIN_ASPECT:
                violations.append({
                    "code": "DISTORTED_PDF_ASPECT",
                    "file": os.path.basename(pdf_path),
                    "detail": f"PDF aspect ratio {aspect:.2f} ({width_in:.2f}x{height_in:.2f}in) outside [{MIN_ASPECT}, {MAX_ASPECT}]",
                })

    # Pseudo-vector check: PDF contains /Subtype /Image but zero vector fonts
    has_raster = bool(re.search(rb"/Subtype\s*/Image\b", searchable))
    if has_raster and not has_font and not allow_raster:
        violations.append({
            "code": "PSEUDO_VECTOR_PDF",
            "file": os.path.basename(pdf_path),
            "detail": "PDF appears to wrap a raster image with no vector fonts (/Type /Font absent); regenerate as true vector PDF",
        })

    return violations, {
        "file": os.path.basename(pdf_path),
        "bytes": size_bytes,
        "width_in": width_in,
        "height_in": height_in,
        "has_raster_image": has_raster,
        "has_vector_font": has_font,
    }


def figure_quality(payload: dict) -> dict[str, Any]:
    """Audit plotting script quality, vector PDF physical specs, and LaTeX figure references."""
    script_entries: List[Tuple[str, str]] = []
    single_text = _load_text(payload, "script_text", "script_path")
    if single_text:
        label = os.path.basename(str(payload["script_path"])) if payload.get("script_path") else "<script>"
        script_entries.append((label, single_text))
    for sp in (payload.get("script_paths") or []):
        with open(str(sp), encoding="utf-8") as fh:
            script_entries.append((os.path.basename(str(sp)), fh.read()))

    tex_text = _load_text(payload, "tex_text", "tex_path")
    pdf_paths: List[str] = list(payload.get("pdf_paths") or [])
    figures_dir = payload.get("figures_dir")
    if figures_dir and os.path.isdir(str(figures_dir)):
        for fn in sorted(os.listdir(str(figures_dir))):
            if fn.lower().endswith(".pdf"):
                p = os.path.join(str(figures_dir), fn)
                if p not in pdf_paths:
                    pdf_paths.append(p)

    if not script_entries and not pdf_paths:
        raise ValueError("figure_quality requires 'script_text'/'script_path'/'script_paths' and/or 'pdf_paths'/'figures_dir'")

    allow_raster = set(payload.get("allow_raster_pdfs") or [])
    violations: List[dict] = []
    evidence: dict[str, Any] = {}

    if script_entries:
        script_infos = []
        for s_label, s_text in script_entries:
            s_viols, s_info = _audit_script(s_text)
            if len(script_entries) > 1 or s_label != "<script>":
                for v in s_viols:
                    v.setdefault("file", s_label)
                s_info["file"] = s_label
            violations.extend(s_viols)
            script_infos.append(s_info)
        evidence["script"] = script_infos[0] if len(script_infos) == 1 else script_infos

    if pdf_paths:
        pdf_infos = []
        for p in pdf_paths:
            p_viols, p_info = _inspect_pdf_asset(p, allow_raster=(os.path.basename(p) in allow_raster))
            violations.extend(p_viols)
            pdf_infos.append(p_info)
        evidence["pdfs"] = pdf_infos

    if tex_text and pdf_paths:
        available_basenames = {os.path.basename(p) for p in pdf_paths}
        available_stems = {os.path.splitext(os.path.basename(p))[0] for p in pdf_paths}
        referenced = re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", tex_text)
        missing_refs = []
        used_basenames = set()
        for ref in referenced:
            base = os.path.basename(ref.strip())
            stem = os.path.splitext(base)[0]
            if base in available_basenames or stem in available_stems:
                used_basenames.add(base if base in available_basenames else f"{stem}.pdf")
            else:
                missing_refs.append(ref.strip())
        if missing_refs:
            violations.append({
                "code": "MISSING_REFERENCED_FIGURE",
                "detail": f"\\includegraphics targets missing from pdf_paths/figures_dir: {missing_refs[:5]}",
            })
        if payload.get("check_orphans", False):
            orphans = sorted(available_basenames - used_basenames)
            if orphans:
                violations.append({
                    "code": "ORPHAN_FIGURE_PDF",
                    "detail": f"unreferenced figure PDFs in figures_dir: {orphans[:5]}",
                })
        evidence["tex_figure_refs"] = len(referenced)

    ok = len(violations) == 0
    msg = (
        f"Figure quality check passed ({len(pdf_paths)} PDF(s)"
        + (f", {len(script_entries)} script(s) audited" if script_entries else "")
        + ", 0 violations)"
        if ok else
        f"Figure quality check FAILED with {len(violations)} violation(s): "
        + ", ".join(sorted({v["code"] for v in violations}))
    )
    evidence["violation_count"] = len(violations)
    evidence["violations"] = violations

    return {
        "kind": "executable",
        "status": "pass" if ok else "fail",
        "severity": "info" if ok else "error",
        "message": msg,
        "evidence": evidence,
        "executed_by": "python:checks.figures:figure_quality",
    }


CHECKERS_FIGURES = {
    "figure_quality": figure_quality,
}
