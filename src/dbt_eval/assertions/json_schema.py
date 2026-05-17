"""json_schema: validate the output record against a JSON Schema."""

from __future__ import annotations

from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

from ..types import AssertionResult


def json_schema(output: dict, _input: Any, config: dict) -> AssertionResult:
    """Validate ``output`` (or ``output[field]``) against ``config['schema']``.

    Config:
        schema: a JSON Schema dict
        field: optional dotted path; if omitted, validates the whole output
    """
    schema = config.get("schema")
    if not isinstance(schema, dict):
        return AssertionResult(
            name="json_schema",
            passed=False,
            detail="config requires 'schema' (mapping)",
        )

    target: Any = output
    field = config.get("field")
    if field:
        target = _lookup(output, field)
        if target is None:
            return AssertionResult(
                name="json_schema",
                passed=False,
                detail=f"field {field!r} missing from output",
            )

    try:
        validator = Draft202012Validator(schema)
    except SchemaError as e:
        return AssertionResult(
            name="json_schema",
            passed=False,
            detail=f"invalid schema: {e.message}",
        )

    errors = sorted(validator.iter_errors(target), key=lambda e: list(e.absolute_path))
    if not errors:
        return AssertionResult(name="json_schema", passed=True)

    # Compact, useful detail: first error with path.
    first = errors[0]
    path = ".".join(str(p) for p in first.absolute_path) or "<root>"
    extra = f" (+{len(errors) - 1} more)" if len(errors) > 1 else ""
    return AssertionResult(
        name="json_schema",
        passed=False,
        detail=f"{path}: {first.message}{extra}",
    )


def _lookup(obj: dict, path: str) -> Any:
    cur: Any = obj
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur
