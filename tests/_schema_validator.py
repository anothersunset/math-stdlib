"""Schema validation helper for tests: uses jsonschema when installed,
otherwise falls back to a strict pure-stdlib validator for our contract schemas.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Optional

try:
    from jsonschema import Draft202012Validator, RefResolver  # type: ignore
    HAS_JSONSCHEMA = True
except ImportError:
    Draft202012Validator = None  # type: ignore
    RefResolver = None  # type: ignore
    HAS_JSONSCHEMA = False


class _StdlibValidator:
    """Minimal subset of Draft 2020-12 needed by specs/contracts/*.schema.json."""

    def __init__(self, schema: dict, store: Optional[Dict[str, dict]] = None) -> None:
        self.root = schema
        self.store = store or {}

    def _resolve(self, ref: str, current_root: dict) -> tuple[dict, dict]:
        if ref.startswith("#/"):
            node: Any = current_root
            for part in ref[2:].split("/"):
                node = node[part]
            return node, current_root
        if ref in self.store:
            target = self.store[ref]
            return target, target
        raise ValueError(f"unresolvable $ref: {ref}")

    def _check_type(self, value: Any, expected: str, path: str) -> None:
        ok = False
        if expected == "object":
            ok = isinstance(value, dict)
        elif expected == "array":
            ok = isinstance(value, list)
        elif expected == "string":
            ok = isinstance(value, str)
        elif expected == "integer":
            ok = isinstance(value, int) and not isinstance(value, bool)
        elif expected == "number":
            ok = isinstance(value, (int, float)) and not isinstance(value, bool)
        elif expected == "boolean":
            ok = isinstance(value, bool)
        if not ok:
            raise ValueError(f"{path}: expected type {expected}, got {type(value).__name__}")

    def _validate(self, value: Any, schema: dict, current_root: dict, path: str = "$") -> None:
        if "$ref" in schema:
            sub, new_root = self._resolve(schema["$ref"], current_root)
            self._validate(value, sub, new_root, path)
            return
        if "const" in schema and value != schema["const"]:
            raise ValueError(f"{path}: expected const {schema['const']!r}, got {value!r}")
        if "enum" in schema and value not in schema["enum"]:
            raise ValueError(f"{path}: value {value!r} not in enum {schema['enum']}")
        if "type" in schema:
            self._check_type(value, schema["type"], path)
        if isinstance(value, str) and "pattern" in schema:
            if not re.search(schema["pattern"], value):
                raise ValueError(f"{path}: {value!r} does not match pattern {schema['pattern']!r}")
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if "minimum" in schema and value < schema["minimum"]:
                raise ValueError(f"{path}: {value} < minimum {schema['minimum']}")
            if "maximum" in schema and value > schema["maximum"]:
                raise ValueError(f"{path}: {value} > maximum {schema['maximum']}")
        if isinstance(value, dict):
            for req in schema.get("required", []):
                if req not in value:
                    raise ValueError(f"{path}: missing required key {req!r}")
            props = schema.get("properties", {})
            addl = schema.get("additionalProperties", True)
            for k, v in value.items():
                if k in props:
                    self._validate(v, props[k], current_root, f"{path}.{k}")
                elif addl is False:
                    raise ValueError(f"{path}: unexpected additional property {k!r}")
                elif isinstance(addl, dict):
                    self._validate(v, addl, current_root, f"{path}.{k}")
        if isinstance(value, list) and "items" in schema:
            for idx, item in enumerate(value):
                self._validate(item, schema["items"], current_root, f"{path}[{idx}]")

    def validate(self, instance: Any) -> None:
        self._validate(instance, self.root, self.root)


def make_validator(schema: dict, store: Optional[Dict[str, dict]] = None):
    if HAS_JSONSCHEMA:
        if store:
            resolver = RefResolver(base_uri="", referrer=schema, store=store)
            return Draft202012Validator(schema, resolver=resolver)
        return Draft202012Validator(schema)
    return _StdlibValidator(schema, store=store)
