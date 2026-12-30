"""End-to-end MCM/ICM verification demo over the real MCP stdio server.

Proves the complete v2 workflow for Tracks C, D, and E:
1. All 9 pipeline stages compile crisp, regex-free English guidance (`domain="mcm"`).
2. CP1, CP2, and CP3 hard-blocking checkpoints reject incomplete/hallucinated
   submissions (`status="blocked"`) and pass valid evidence-backed submissions
   (including reconciling the real `templates/mcm/main.tex` + `numbers.tex`).
3. Track C/D/E + Paper L3 interception matrix catches 8/8 real modeling &
   submission defects with 0 false positives on corrected twins.

Usage:
    python tools/run_mcm_demo.py
    python tools/run_mcm_demo.py --out demo/mcm_e2e
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(REPO, "tools", "mcp_server.py")
PROTOCOL_VERSION = "2025-06-18"
STAGES = ["read_prob", "model", "solve", "verify", "optimality",
          "write", "typeset", "submit", "meta"]


class McpClient:
    """Minimal NDJSON JSON-RPC 2.0 client over stdio."""

    def __init__(self) -> None:
        self.proc = subprocess.Popen(
            [sys.executable, "-X", "utf8", SERVER],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding="utf-8", bufsize=1,
        )
        self._nid = 1

    def call(self, method: str, params: dict | None = None) -> dict:
        req = {"jsonrpc": "2.0", "id": self._nid, "method": method}
        if params is not None:
            req["params"] = params
        self._nid += 1
        assert self.proc.stdin is not None and self.proc.stdout is not None
        self.proc.stdin.write(json.dumps(req, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()
        while True:
            line = self.proc.stdout.readline()
            if line:
                return json.loads(line)

    def tool_text(self, name: str, arguments: dict) -> str:
        res = self.call("tools/call", {"name": name, "arguments": arguments})
        if "error" in res:
            raise RuntimeError(f"MCP error on {name}: {res['error']}")
        payload = res["result"]
        if payload.get("isError"):
            raise RuntimeError(f"Tool {name} returned error: {payload['content'][0]['text']}")
        return payload["content"][0]["text"]

    def tool_json(self, name: str, arguments: dict) -> dict:
        return json.loads(self.tool_text(name, arguments))

    def close(self) -> None:
        try:
            self.call("shutdown")
        except Exception:
            pass
        if self.proc.stdin:
            self.proc.stdin.close()
        self.proc.wait(timeout=5)


def run_demo(out_dir: str = "") -> dict:
    with open(os.path.join(REPO, "templates", "mcm", "main.tex"), encoding="utf-8") as fh:
        starter_tex = fh.read()
    with open(os.path.join(REPO, "templates", "mcm", "numbers.tex"), encoding="utf-8") as fh:
        starter_numbers = fh.read()

    starter_metrics = {
        "baseline_rmse": 2.41,
        "enhanced_rmse": 1.82,
        "rel_gain": 0.245,
        "coverage": 0.912,
        "sensitivity_rho": 0.96,
        "threshold": 0.28,
    }
    macro_map = {
        "MetricBaselineRMSE": "baseline_rmse",
        "MetricEnhancedRMSE": "enhanced_rmse",
        "MetricRelGain": "rel_gain",
        "MetricCoverage": "coverage",
        "MetricSensitivityRho": "sensitivity_rho",
        "MetricThreshold": "threshold",
    }

    client = McpClient()
    try:
        client.call("initialize", {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": "mcm-e2e-demo", "version": "1.0"},
        })

        # 1. Stage coverage & regex-free compilation across all 9 stages (Track C)
        stage_reports = {}
        for st in STAGES:
            methods = ["xgboost", "shap", "conformal"] if st == "model" else None
            txt = client.tool_text("get_stage_guidance", {
                "stage": st, "domain": "mcm", "track": "C",
                **({"methods": methods} if methods else {}),
            })
            has_raw_regex = ("pass_pattern" in txt) or ("fail_pattern" in txt)
            stage_reports[st] = {"chars": len(txt), "regex_free": not has_raw_regex, "non_empty": bool(txt.strip())}

        # 2. CP1 / CP2 / CP3 hard-blocking verification (blocked + pass pairs)
        cp1_bad = client.tool_json("evaluate_checkpoint", {
            "checkpoint": "CP1",
            "submission": {"track": "C", "problem_restatement": "Forecast demand.", "assumptions": [{"assumption": "Linear", "justification": ""}]},
        })
        cp1_good = client.tool_json("evaluate_checkpoint", {
            "checkpoint": "CP1",
            "submission": {
                "track": "C",
                "problem_restatement": "Forecast medal trajectories and evaluate coach-transfer impact with calibrated uncertainty.",
                "candidate_models": [{"name": "Ridge", "pros": "linear interpretable", "cons": "no interactions"},
                                     {"name": "LightGBM+Conformal", "pros": "nonlinear + calibrated PI", "cons": "needs tuning"}],
                "selection_reason": "Temporal CV shows LightGBM+Conformal cuts RMSE by 24.5% over Ridge with 91.2% coverage.",
                "model_evolution": {"baseline": "Ridge GLM", "enhanced": "Temporal-CV LightGBM + SHAP + Split Conformal"},
                "assumptions": [{"assumption": "Historical cycles inform future baseline", "justification": "Strong lag-1 correlation r=0.89"},
                                {"assumption": "Host effect persists", "justification": "Positive shift across 1996-2024"}],
                "variables_and_constraints": "Non-negative integer medal counts; chronological train/test split.",
                "planned_l3_checks": ["cv_leakage_and_metrics", "sensitivity_completeness"],
            },
        })

        cp2_bad = client.tool_json("evaluate_checkpoint", {
            "checkpoint": "CP2",
            "submission": {"metrics": starter_metrics, "code_run_log": "", "baseline_comparison": "Better"},
        })
        cp2_good = client.tool_json("evaluate_checkpoint", {
            "checkpoint": "CP2",
            "submission": {
                "metrics": starter_metrics,
                "code_run_log": "python src/run_all.py -> exit 0, wrote artifacts/metrics.json (RMSE 2.41 -> 1.82)",
                "baseline_comparison": "Enhanced reduces holdout RMSE by 24.5% (2.41 -> 1.82).",
                "l3_inputs": {
                    "cv_leakage_and_metrics": {
                        "y_true": [10.0, 20.0, 30.0, 40.0],
                        "y_pred": [11.5, 18.2, 31.9, 38.1],
                        "train_ids": [2008, 2012, 2016],
                        "test_ids": [2020, 2024],
                        "temporal": True,
                        "baseline_rmse": 2.41,
                    }
                },
                "sensitivity_experiments": [
                    {"param": "lambda", "levels": [0.3, 0.5, 0.7], "outputs": [1.91, 1.82, 1.88]},
                    {"param": "shock_pct", "levels": [-0.2, 0.0, 0.2], "outputs": [1.74, 1.82, 1.96]},
                ],
            },
        })

        bad_plot_script = (
            "import matplotlib.pyplot as plt\n"
            "fig, ax = plt.subplots(figsize=(12, 8))\n"
            "ax.imshow([[1, 2], [3, 4]], cmap='jet')\n"
            "ax.set_title('Figure 2: Results')\n"
            "fig.savefig('figures/out.png')\n"
        )
        good_plot_script = (
            "from plot_style import apply_mcm_style, save_vector_pdf\n"
            "import matplotlib.pyplot as plt\n"
            "apply_mcm_style()\n"
            "fig, ax = plt.subplots(figsize=(6.4, 3.6))\n"
            "ax.plot([2020, 2024], [2.41, 1.82])\n"
            "ax.set_xlabel('Olympic Cycle (year)')\n"
            "ax.set_ylabel('Holdout RMSE (medals)')\n"
            "save_vector_pdf(fig, 'figures/fig2_forecast.pdf')\n"
        )

        cp3_bad = client.tool_json("evaluate_checkpoint", {
            "checkpoint": "CP3",
            "submission": {
                "number_provenance": {"metrics": starter_metrics, "paper_text": "RMSE = 0.01.", "claims": [{"key": "enhanced_rmse", "paper_value": 0.01}]},
                "tex_compliance": {"tex_text": starter_tex.replace("Team \\#\\TeamControlNumber", "Alice, MIT University")},
                "figure_quality": {"script_text": bad_plot_script},
                "pdf_limits": {"page_count": 26, "size_mb": 4.2},
                "visual_qa_checked": False,
                "summary_sheet_checked": True,
                "ai_report_checked": True,
            },
        })
        cp3_good = client.tool_json("evaluate_checkpoint", {
            "checkpoint": "CP3",
            "submission": {
                "number_provenance": {
                    "metrics": starter_metrics,
                    "numbers_tex": starter_numbers,
                    "macro_map": macro_map,
                    "paper_text": starter_tex,
                },
                "tex_compliance": {"tex_text": starter_tex, "require_toc": True, "require_ai_report": True, "require_memo": True},
                "figure_quality": {"script_text": good_plot_script},
                "pdf_limits": {"page_count": 24, "size_mb": 3.8},
                "visual_qa_checked": True,
                "summary_sheet_checked": True,
                "ai_report_checked": True,
            },
        })

        # 3. C/D/E + Paper + Figure L3 Interception Matrix (9 checkers: bad MUST fail, good MUST pass)
        matrix_cases = [
            ("cv_leakage_and_metrics", "Track C temporal leakage",
             {"y_true": [1, 2], "y_pred": [1, 2], "train_ids": [2020, 2024], "test_ids": [2022], "temporal": True},
             {"y_true": [1, 2, 3], "y_pred": [1.1, 1.9, 3.0], "train_ids": [2016, 2020], "test_ids": [2024], "temporal": True}),
            ("optimization_feasibility", "Track D capacity violation",
             {"solution": {"x": 8, "y": 5}, "constraints": [{"name": "cap", "coeffs": {"x": 1, "y": 1}, "op": "<=", "rhs": 10}]},
             {"solution": {"x": 5, "y": 5}, "constraints": [{"name": "cap", "coeffs": {"x": 1, "y": 1}, "op": "<=", "rhs": 10}]}),
            ("network_metrics", "Track D non-monotone attack curve",
             {"nodes": ["A", "B", "C"], "edges": [["A", "B"], ["B", "C"]], "robustness_curve": [{"removed_frac": 0.1, "giant_component_ratio": 0.3}, {"removed_frac": 0.5, "giant_component_ratio": 0.8}]},
             {"nodes": ["A", "B", "C"], "edges": [["A", "B"], ["B", "C"]], "robustness_curve": [{"removed_frac": 0.0, "giant_component_ratio": 1.0}, {"removed_frac": 0.5, "giant_component_ratio": 0.5}]}),
            ("ahp_consistency", "Track E inconsistent AHP matrix (CR >= 0.1)",
             {"matrix": [[1, 9, 1/9], [1/9, 1, 9], [9, 1/9, 1]]},
             {"matrix": [[1, 2, 4], [0.5, 1, 2], [0.25, 0.5, 1]]}),
            ("sensitivity_completeness", "C/D/E fake constant sensitivity",
             {"experiments": [{"param": "a", "levels": [1, 2, 3], "outputs": [5, 5, 5]}, {"param": "b", "levels": [1, 2, 3], "outputs": [5, 5, 5]}]},
             {"experiments": [{"param": "a", "levels": [1, 2, 3], "outputs": [4.5, 5.0, 5.7]}, {"param": "b", "levels": [1, 2, 3], "outputs": [4.8, 5.0, 5.3]}]}),
            ("verify_paper_numbers", "Fabricated RMSE mismatch vs metrics.json",
             {"metrics": {"rmse": 1.82}, "paper_text": "RMSE = 0.42.", "claims": [{"key": "rmse", "paper_value": 0.42}]},
             {"metrics": {"rmse": 1.82}, "paper_text": "RMSE = 1.82.", "claims": [{"key": "rmse", "paper_value": 1.82}]}),
            ("mcm_tex_compliance", "Raster PNG + anonymity leak in LaTeX",
             {"tex_text": starter_tex.replace("fig1_framework.pdf", "chart.png")},
             {"tex_text": starter_tex, "require_memo": True}),
            ("figure_quality", "Oversized figsize + jet cmap + bitmap savefig + inner title",
             {"script_text": bad_plot_script},
             {"script_text": good_plot_script}),
            ("pdf_limits", "26-page PDF exceeds strict 25-page cap",
             {"page_count": 26, "size_mb": 4.0},
             {"page_count": 25, "size_mb": 4.0}),
        ]

        interceptions = []
        caught = 0
        false_positives = 0
        for checker, desc, bad_in, good_in in matrix_cases:
            r_bad = client.tool_json("run_executable_check", {"checker": checker, "input": bad_in})
            r_good = client.tool_json("run_executable_check", {"checker": checker, "input": good_in})
            if r_bad["status"] == "fail":
                caught += 1
            if r_good["status"] != "pass":
                false_positives += 1
            interceptions.append({
                "checker": checker, "scenario": desc,
                "bad_status": r_bad["status"], "good_status": r_good["status"],
            })

        # 4. Blind-Judge Rubric & Dual-Track Hard-Veto Scoring over MCP
        rubric_bundle = client.tool_json("get_judge_rubric", {"track": "C", "mode": "single"})
        sample_dims = {
            d["id"]: {"score": 3.5, "evidence": f"Verified manuscript evidence for {d['id']}."}
            for d in rubric_bundle["dimensions"]
        }
        judge_clean = client.tool_json("score_mcm_report", {
            "report": {"track": "C", "dimensions": sample_dims},
            "cp3_result": cp3_good,
        })
        judge_vetoed = client.tool_json("score_mcm_report", {
            "report": {"track": "C", "dimensions": sample_dims},
            "cp3_result": cp3_bad,
        })

        summary = {
            "date": datetime.date.today().isoformat(),
            "stages_covered": sum(1 for v in stage_reports.values() if v["non_empty"] and v["regex_free"]),
            "stages_total": len(STAGES),
            "stage_reports": stage_reports,
            "checkpoints": {
                "CP1": {"bad": cp1_bad["status"], "good": cp1_good["status"]},
                "CP2": {"bad": cp2_bad["status"], "good": cp2_good["status"]},
                "CP3": {"bad": cp3_bad["status"], "good": cp3_good["status"]},
            },
            "interception": {
                "total": len(matrix_cases),
                "caught": caught,
                "false_positives": false_positives,
                "cases": interceptions,
            },
            "judge": {
                "clean_effective_score": judge_clean["effective_score_0_100"],
                "clean_tier": judge_clean["effective_award_tier"]["id"],
                "vetoed_raw_score": judge_vetoed["raw_score_0_100"],
                "vetoed_effective_score": judge_vetoed["effective_score_0_100"],
                "vetoed_tier": judge_vetoed["effective_award_tier"]["id"],
            },
        }
        summary["ok"] = (
            summary["stages_covered"] == len(STAGES)
            and all(v == {"bad": "blocked", "good": "pass"} for v in summary["checkpoints"].values())
            and caught == len(matrix_cases)
            and false_positives == 0
            and judge_clean["effective_score_0_100"] >= 85.0
            and not judge_clean["veto_triggered"]
            and judge_vetoed["veto_triggered"]
            and judge_vetoed["effective_score_0_100"] == 54.0
        )

        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
            with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8", newline="\n") as fh:
                json.dump(summary, fh, ensure_ascii=False, indent=2)
                fh.write("\n")

        return summary
    finally:
        client.close()


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", default="", help="Optional output directory for summary.json")
    args = p.parse_args(argv)
    res = run_demo(out_dir=args.out)
    print(f"[mcm-demo] stages={res['stages_covered']}/{res['stages_total']} "
          f"| checkpoints={res['checkpoints']} "
          f"| L3_caught={res['interception']['caught']}/{res['interception']['total']} "
          f"(FP={res['interception']['false_positives']}) "
          f"| judge=clean:{res['judge']['clean_effective_score']}({res['judge']['clean_tier']}),"
          f"veto:{res['judge']['vetoed_effective_score']}({res['judge']['vetoed_tier']}) "
          f"| ok={res['ok']}")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
