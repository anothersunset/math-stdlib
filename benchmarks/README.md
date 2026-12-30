# Paper-level benchmark

The north-star is **a higher-quality CUMCM paper with less human labor** — not
"how many rules exist". So the acceptance measure is a judge-style comparison of
the agent's **paper output** with vs without this stdlib, on a **held-out**
historical CUMCM problem.

## How to run the A/B

1. Pick one held-out CUMCM problem (problem statement + data + a sample of the
   problem's real sub-parts). Commit it under `benchmarks/cases/<problem>_HOLD.md`.
2. Run the agent **without** the stdlib on it → save `benchmarks/results/<problem>_no_stdlib.json`.
3. Run the agent **with** the stdlib (9-stage loop, rules applied + checked) →
   save `benchmarks/results/<problem>_with_stdlib.json`.
4. Score both against `rubric.json` (0-4 per dimension, weighted 0-100).
5. Record both scores + the delta in `baseline.json` (replace the nulls).

## Rubric

See `rubric.json`. Dimensions: abstract, model_choice, solution_rigor,
verification, expression. Weights favor **verification** and **solution_rigor**.

## Current state (baseline)

`baseline.json` holds real corpus coverage per stage (52 rules) and explicitly
marks the agent A/B score as **pending** — we do not fabricate quality scores
before an actual run.

## Complementary metrics (measured alongside, not a substitute)

- Labor-hours saved from problem → submittable paper.
- Number of **real errors caught** by L3 executable checks (constraint violated,
  non-converged, residual not white noise, unit mismatch) — 0 false positives.
- Stage coverage: does the agent hit all 9 stages with rule-grounded evidence.
- Real-source coverage: P0 rules point at `extracted_cumcm/` (previous winning
  papers), not just generic textbooks.

---

## MCM/ICM Judging Standard (`mcm_rubric.json`)

For MCM/ICM (Tracks **C / D / E**), use [`mcm_rubric.json`](mcm_rubric.json) together with `engine/judge.py`, `tools/score_mcm.py`, and MCP tools `get_judge_rubric` / `score_mcm_report`:

- **7 Weighted Dimensions (0–4 each, normalized to 0–100)**:
  `summary_sheet` (20%) · `framing_and_architecture` (15%) · `modeling_evolution` (20%) · `rigor_and_accuracy` (15%) · `verification_and_uplift` (15%) · `writing_visuals_memo` (10%) · `reflection_and_compliance` (5%).
- **5 Falsifiable Accuracy Criteria**: physical units/magnitude, limiting cases, independent cross-check, out-of-sample calibration, historical backtest.
- **Dual-Track Scoring + Hard-Veto Cap**: outputs both `raw_score_0_100` and `effective_score_0_100`. Any Layer-1 hard gate failure (failed CP3/L3 check, >25 pages, anonymity leak, fabricated numbers) caps `effective_score_0_100` at **54.0 (S-tier)** and lists `veto_reasons`.
- **Actionable Loop**: automatically ranks a **Top-3 Fix Plan** by recoverable points and generates `learn_lesson` draft suggestions for any dimension scoring $\le 2$.

```bash
python tools/score_mcm.py --prompt --track C --mode single
python tools/score_mcm.py --prompt --track E --mode ab_blind --require-memo
python tools/score_mcm.py --score judge_output.json --out benchmarks/results/scorecard.json
```

