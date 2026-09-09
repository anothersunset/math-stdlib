/**
 * Contract types for the CUMCM rule stdlib control plane.
 *
 * These mirror `specs/contracts/evidence.schema.json` / `result.schema.json`
 * and the `.mdc` rule block, but as TypeScript types so a control-plane
 * consumer gets compile-time safety instead of runtime JSON surprises.
 */

export type Stage =
  | "read_prob"
  | "model"
  | "solve"
  | "verify"
  | "write"
  | "typeset"
  | "submit"
  | "meta"
  | "optimality";

export type Priority = "P0" | "P1" | "P2" | "P3" | "P4" | "P5";
export type RuleStatus = "active" | "draft" | "deprecated";
export type CheckStatus = "pass" | "missing" | "violation";
export type Severity = "info" | "warning" | "error";
export type CheckKind = "heuristic" | "structural" | "executable";
export type RuleVerdict = CheckStatus;
export type OverallStatus = "pass" | "missing" | "violation" | "error";

export type Filter = { type: string; pattern: string };
export type Example = { input: string; output: string };

export type CheckAction = {
  type: "check";
  pass_pattern?: string;
  fail_pattern?: string;
  message?: string;
};

export type InstructAction = { type: "instruct"; bullet: string };

export type Action = CheckAction | InstructAction;

export type Rule = {
  name: string;
  description: string;
  status: RuleStatus;
  domain: string;
  stage: Stage;
  priority: Priority;
  version: number;
  source?: string;
  filters?: Filter[];
  actions: Action[];
  examples?: Example[];
  tags?: string[];
};

/** An L3 executable-checker result (see checks/basic.py). */
export type CheckerResult = {
  rule_id?: string;
  kind: "executable";
  status: OverallStatus;
  severity: Severity;
  message: string;
  evidence?: Record<string, unknown>;
  executed_by?: string;
};

/** A per-check verdict produced by the typed static (L1) gate. */
export type CheckVerdict = {
  status: CheckStatus;
  pass_pattern: string;
  fail_pattern: string;
  message: string;
};

export type RuleVerdicts = {
  rule_id: string;
  stage: Stage;
  status: RuleVerdict;
  checks: CheckVerdict[];
};

export type AuditSummary = {
  total: number;
  pass: number;
  missing: number;
  violation: number;
};

export type StageAudit = {
  stage: Stage;
  items: RuleVerdicts[];
  summary: AuditSummary;
};
