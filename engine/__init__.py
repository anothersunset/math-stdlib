"""engine: the composable rule stdlib engine for the math-modeling agent.

Modules
-------
schema   — parse / validate / render .mdc rule files (Cursor-style)
index    — build & query rules/_index.json; the lookup layer for composition
pipe     — Unix-pipe-like composition: chain stages, thread context, emit guidance
learn    — self-improvement loop: turn correct judgments / mistakes into rules
gate     — output quality gate + stdlib self-audit (the feedback loop)
"""
from .schema import Rule, parse_rule, render_context, validate  # noqa: F401
from . import index  # noqa: F401
from . import pipe  # noqa: F401
from . import learn  # noqa: F401
from . import gate  # noqa: F401
