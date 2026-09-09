/**
 * Typed static (L1) gate for the rule stdlib.
 *
 * Re-implements the L1 heuristic classification from `engine/gate.py` in typed
 * TS so a control-plane consumer can run the gate with full compile-time checks
 * on the rule/verdict/result shapes.
 */
import type {
  Action,
  AuditSummary,
  CheckAction,
  CheckStatus,
  CheckVerdict,
  Rule,
  RuleVerdict,
  RuleVerdicts,
  StageAudit,
} from "./types.js";

function classifyCheck(check: CheckAction, text: string): CheckVerdict {
  const fail = (check.fail_pattern ?? "").trim();
  if (fail) {
    // A malformed pattern must not silently pass; treat an exception as "missing".
    try {
      if (new RegExp(fail).test(text)) {
        return { status: "violation", pass_pattern: check.pass_pattern ?? "", fail_pattern: fail, message: check.message ?? "" };
      }
    } catch {
      return { status: "missing", pass_pattern: check.pass_pattern ?? "", fail_pattern: fail, message: check.message ?? "" };
    }
  }
  const pass = (check.pass_pattern ?? "").trim();
  if (pass) {
    try {
      if (!new RegExp(pass).test(text)) {
        return { status: "missing", pass_pattern: pass, fail_pattern: fail, message: check.message ?? "" };
      }
    } catch {
      return { status: "missing", pass_pattern: pass, fail_pattern: fail, message: check.message ?? "" };
    }
  }
  return { status: "pass", pass_pattern: pass, fail_pattern: fail, message: check.message ?? "" };
}

export function ruleVerdict(rule: Rule, text: string): RuleVerdicts {
  const checks: CheckAction[] = rule.actions.filter((a: Action): a is CheckAction => a.type === "check");
  const verdicts = checks.map((c) => classifyCheck(c, text));
  const status: RuleVerdict = verdicts.some((v) => v.status === "violation")
    ? "violation"
    : verdicts.some((v) => v.status === "missing")
      ? "missing"
      : "pass";
  return { rule_id: rule.name, stage: rule.stage, status, checks: verdicts };
}

export function summarize(verdicts: RuleVerdicts[]): AuditSummary {
  const summary: AuditSummary = { total: verdicts.length, pass: 0, missing: 0, violation: 0 };
  for (const v of verdicts) summary[v.status] += 1;
  return summary;
}

export function stageAudit(rule: Rule, text: string): StageAudit {
  const v = ruleVerdict(rule, text);
  return { stage: rule.stage, items: [v], summary: summarize([v]) };
}
