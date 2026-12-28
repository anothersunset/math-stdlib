"""Tests for Step 2: schema v2, regex-free prompt compiler, three-layer inheritance,
overrides/disables, and track/method context routing.
"""
from __future__ import annotations

import os
import tempfile
import unittest

from engine import gate, index, pipe, schema

CORE_ALWAYS = """---
description: Core universal anti-hallucination rule
globs: *.py,*.tex
---

# Anti-Verification Theater

Never claim a model is verified without executable logs.

<rule>
name: core.verify.0001
description: Require executed logs and numeric provenance
status: active
domain: core
stage: verify
priority: P0
version: 1
scope: always
checkpoint: CP2
evidence_required: [metrics.json, checks_report.json]
executable_checks: [weights_sum]
source: mcm_practice
filters:
  - type: event
    pattern: verify
actions:
  - type: instruct
    bullet: |
      Note: Every verification claim must point to real stdout/JSON evidence.
      Never fabricate p-values or relative errors in prose.
  - type: check
    pass_pattern: SECRET_REGEX_DO_NOT_LEAK_PASS
    fail_pattern: SECRET_REGEX_DO_NOT_LEAK_FAIL
    message: Verification claims must cite metrics.json and executed check outputs.
examples:
  - bad: |
      Our model converged with max relative error < 1e-6.
    good: |
      See artifacts/checks_report.json (max_rel_err=3.2e-5 across 10 seeds).
tags: [core, verify, provenance]
</rule>
"""

CORE_TO_OVERRIDE = """---
description: Generic typesetting rule
globs: *.tex
---

# Generic Layout

Default layout rule in core.

<rule>
name: core.typeset.0001
description: Generic layout baseline
status: active
domain: core
stage: typeset
priority: P1
version: 1
scope: always
source: core_base
actions:
  - type: instruct
    bullet: |
      Use standard academic structure.
tags: [core, typeset]
</rule>
"""

CORE_TO_DISABLE = """---
description: Generic rule disabled by mcm
globs: *.tex
---

# Legacy TOC Ban

Disabled in MCM.

<rule>
name: core.typeset.0002
description: Legacy rule to disable
status: active
domain: core
stage: typeset
priority: P1
version: 1
scope: always
source: core_base
actions:
  - type: instruct
    bullet: |
      Do not include table of contents.
tags: [core, typeset]
</rule>
"""

MCM_OVERRIDE = """---
description: MCM 25-page layout with TOC
globs: *.tex
---

# MCM 25-Page Layout

MCM requires Summary Sheet on page 1 and recommends TOC on page 2.

<rule>
name: mcm.typeset.0001
description: MCM 25-page total limit with Summary Sheet and TOC
status: active
domain: mcm
stage: typeset
priority: P0
version: 1
scope: always
overrides: [core.typeset.0001]
disables: [core.typeset.0002]
checkpoint: CP3
evidence_required: [paper.pdf]
source: comap_official
actions:
  - type: instruct
    bullet: |
      Keep total pages <= 25 including Summary, TOC, main body, references, and appendices.
tags: [mcm, typeset, layout]
</rule>
"""

CORE_TRACK_C_ML = """---
description: Track C ML anti-leakage playbook
globs: *.py
---

# Track C ML Modeling

Prevent data leakage in tabular and temporal ML.

<rule>
name: core.model.0001
description: ML cross-validation and feature importance
status: active
domain: core
stage: model
priority: P1
version: 1
scope: on_demand
tracks: [C]
source: mcm_c
actions:
  - type: instruct
    bullet: |
      Fit all scalers and encoders strictly inside training folds.
tags: [core, model, ml, prediction]
</rule>
"""

CORE_TRACK_D_NET = """---
description: Track D network optimization playbook
globs: *.py
---

# Track D Network Science

Graph metrics and robustness simulation.

<rule>
name: core.model.0002
description: Complex network centrality and cascading failure
status: active
domain: core
stage: model
priority: P2
version: 1
scope: on_demand
tracks: [D]
source: icm_d
actions:
  - type: instruct
    bullet: |
      Compare targeted vs random node removal curves.
tags: [core, model, network, graph]
</rule>
"""


class TestSchemaV2AndCompiler(unittest.TestCase):
    def test_parse_v2_fields_and_colon_inside_bullet(self) -> None:
        r = schema.parse_rule(CORE_ALWAYS, path="core.verify.0001.mdc")
        self.assertIsNotNone(r)
        self.assertEqual(r.scope, "always")
        self.assertEqual(r.checkpoint, "CP2")
        self.assertEqual(r.evidence_required, ["metrics.json", "checks_report.json"])
        self.assertEqual(r.executable_checks, ["weights_sum"])
        self.assertEqual(r.all_executable_checks(), ["weights_sum"])
        # Ensure "Note: ..." inside multiline bullet did not hijack dict keys
        instructs = [a for a in r.actions if a.get("type") == "instruct"]
        self.assertIn("Note: Every verification claim", instructs[0]["bullet"])
        self.assertEqual(schema.validate(r), [])

    def test_render_context_hides_raw_regex_and_renders_examples_and_l3(self) -> None:
        r = schema.parse_rule(CORE_ALWAYS, path="core.verify.0001.mdc")
        out = schema.render_context([r], stage_label="Verification", lang="en")
        self.assertIn("core.verify.0001", out)
        self.assertIn("CP2", out)
        self.assertIn("metrics.json", out)
        self.assertIn("weights_sum", out)
        self.assertIn("Avoid:", out)
        self.assertIn("Prefer:", out)
        # Raw regexes MUST NEVER leak into agent guidance
        self.assertNotIn("SECRET_REGEX_DO_NOT_LEAK_PASS", out)
        self.assertNotIn("SECRET_REGEX_DO_NOT_LEAK_FAIL", out)

    def test_render_context_budget_preserves_p0_and_folds_lower_priority(self) -> None:
        r_p0 = schema.parse_rule(CORE_ALWAYS, path="p0.mdc")
        r_p2 = schema.parse_rule(CORE_TRACK_D_NET, path="p2.mdc")
        out = schema.render_context([r_p0, r_p2], max_chars=200, lang="en")
        self.assertIn("core.verify.0001", out)
        self.assertIn("Note: Every verification claim", out)  # P0 always emitted in full
        self.assertIn("Folded Rules", out)
        self.assertIn("core.model.0002", out)  # P2 folded into compact index
        self.assertNotIn("Compare targeted vs random node removal curves", out)


class TestThreeLayerInheritanceAndRouting(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.old_root = index.ROOT
        self.old_rules = index.RULES_DIR
        self.old_index = index.INDEX_PATH
        index.ROOT = self.tmp.name
        index.RULES_DIR = os.path.join(self.tmp.name, "rules")
        index.INDEX_PATH = os.path.join(index.RULES_DIR, "_index.json")

        files = {
            "rules/core/verify/core.verify.0001.mdc": CORE_ALWAYS,
            "rules/core/typeset/core.typeset.0001.mdc": CORE_TO_OVERRIDE,
            "rules/core/typeset/core.typeset.0002.mdc": CORE_TO_DISABLE,
            "rules/core/model/core.model.0001.mdc": CORE_TRACK_C_ML,
            "rules/core/model/core.model.0002.mdc": CORE_TRACK_D_NET,
            "rules/mcm/typeset/mcm.typeset.0001.mdc": MCM_OVERRIDE,
        }
        for rel, content in files.items():
            full = os.path.join(self.tmp.name, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as fh:
                fh.write(content)
        index.build()

    def tearDown(self) -> None:
        index.ROOT = self.old_root
        index.RULES_DIR = self.old_rules
        index.INDEX_PATH = self.old_index
        self.tmp.cleanup()

    def test_mcm_inherits_core_and_applies_overrides_and_disables(self) -> None:
        typeset_rules = index.query(domain="mcm", stage="typeset")
        ids = [r["id"] for r in typeset_rules]
        self.assertEqual(ids, ["mcm.typeset.0001"])
        # core.verify.0001 is inherited untouched
        verify_rules = index.query(domain="mcm", stage="verify")
        self.assertEqual([r["id"] for r in verify_rules], ["core.verify.0001"])

    def test_track_and_method_routing(self) -> None:
        # Without methods, Track C on_demand rule is advertised in menu, Track D is excluded
        sel, avail = index.select_for_stage("model", domain="mcm", track="C")
        self.assertEqual(sel, [])
        self.assertEqual([r["id"] for r in avail], ["core.model.0001"])

        # With methods=["ml"], Track C ML rule is loaded into selected
        sel2, avail2 = index.select_for_stage("model", domain="mcm", track="C", methods=["ml"])
        self.assertEqual([r["id"] for r in sel2], ["core.model.0001"])
        self.assertEqual(avail2, [])

        # Track D does NOT get Track C rules
        sel3, avail3 = index.select_for_stage("model", domain="mcm", track="D", methods=["network"])
        self.assertEqual([r["id"] for r in sel3], ["core.model.0002"])
        self.assertEqual(avail3, [])

    def test_pipe_renders_english_chrome_and_on_demand_menu(self) -> None:
        out = pipe.render_stage("model", domain="mcm", track="C")
        self.assertIn("Available On-Demand Method Modules", out)
        self.assertIn("core.model.0001", out)
        self.assertNotIn("core.model.0002", out)

    def test_audit_catches_unknown_override_target(self) -> None:
        bad_rule = MCM_OVERRIDE.replace("core.typeset.0001", "core.typeset.9999")
        p = os.path.join(self.tmp.name, "rules/mcm/typeset/mcm.typeset.0001.mdc")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(bad_rule)
        index.build()
        res = gate.audit()
        self.assertFalse(res["ok"])
        self.assertTrue(any("overrides unknown rule id 'core.typeset.9999'" in e for e in res["errors"]))


if __name__ == "__main__":
    unittest.main()
