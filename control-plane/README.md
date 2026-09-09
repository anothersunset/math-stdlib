# control-plane

Typed control-plane for the CUMCM rule stdlib (the "spec-first, compiler-checked"
layer). It provides **compile-time safety** over the rule / evidence / result
contract that the Python engine enforces at runtime.

## What's here

- `src/types.ts` — TypeScript mirror of `specs/contracts/evidence.schema.json`,
  `result.schema.json`, and the `.mdc` rule block (`Stage`, `Priority`,
  `CheckStatus`, `Rule`, `CheckerResult`, `AuditSummary`, …).
- `src/gate.ts` — the **typed L1 static gate**: `classifyCheck`, `ruleVerdict`,
  `stageAudit`, `summarize` (mirrors `engine/gate.py`, but type-checked).
- `src/type-tests.ts` — compile-time assertions (`@ts-expect-error`) proving the
  compiler *rejects* invalid stage/status/kind values and accepts valid ones.

## Why

The ROADMAP's three-layer check system uses the compiler as its first line:
L1 static (here + `engine/gate.py`), L2 structural (schema/`engine/schema.py`),
L3 executable (`checks/`). This package makes the interface to the L1 gate
**typed**, so a TS control-plane consumer cannot pass a bad `status` or a
non-existent stage without the build failing.

## Run

```bash
cd control-plane
npm ci            # install typescript (per-commit lockfile)
npm run typecheck # tsc --noEmit  — all @ts-expect-error assertions enforced
```

CI (`.github/workflows/ci.yml`, `control-plane` job) runs `npm ci` + `npm run
typecheck` on every push/PR.
