/**
 * Compile-time assertions for the control-plane contract.
 *
 * Each `@ts-expect-error` line would fail to compile if the type contract were
 * not actually enforced — so `tsc --noEmit` passing proves the compiler is
 * catching invalid values (the "typed, compiler-checked" requirement).
 */
import type { CheckerResult, CheckStatus, OverallStatus, Priority, Rule, Severity } from "./types.js";
import { ruleVerdict } from "./gate.js";

// --- valid values compile ---------------------------------------------------
export const okStatus: CheckStatus = "pass";
export const okOverall: OverallStatus = "violation";
export const okPriority: Priority = "P2";
export const okSeverity: Severity = "warning";

// --- invalid values are rejected --------------------------------------------
// @ts-expect-error invalid CheckStatus
export const badStatus: CheckStatus = "verified_pass";
// @ts-expect-error invalid Priority
export const badPriority: Priority = "P9";
// @ts-expect-error invalid OverallStatus
export const badOverall: OverallStatus = "nope";
// @ts-expect-error invalid Severity
export const badSeverity: Severity = "critical";

// --- a well-formed rule compiles -------------------------------------------
export const rule: Rule = {
  name: "cumcm.verify.0033",
  description: "residual white-noise check",
  status: "active",
  domain: "cumcm",
  stage: "verify",
  priority: "P0",
  version: 1,
  actions: [{ type: "check", pass_pattern: "white", message: "x" }],
};
// @ts-expect-error unknown stage
export const badStage: Rule = { ...rule, name: "x", stage: "nope" };
// @ts-expect-error required `actions` missing
export const noActions: Rule = {
  name: "z",
  description: "d",
  status: "active",
  domain: "cumcm",
  stage: "meta",
  priority: "P1",
  version: 1,
};

// --- typed gate + checker result -------------------------------------------
export const verdict = ruleVerdict(rule, "the residual is white noise");
export const res: CheckerResult = { kind: "executable", status: "pass", severity: "info", message: "ok", evidence: { p: 0.04 } };
// @ts-expect-error CheckerResult kind is literal 'executable', not 'regex'
export const badRes: CheckerResult = { kind: "regex", status: "pass", severity: "info", message: "x" };
