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
