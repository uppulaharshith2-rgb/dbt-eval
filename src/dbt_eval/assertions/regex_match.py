"""regex_match: assert a string field matches a regex pattern."""

from __future__ import annotations

import re
from typing import Any

from ..types import AssertionResult


def regex_match(output: dict, _input: Any, config: dict) -> AssertionResult:
    """Check that ``output[field]`` matches ``pattern`` via re.fullmatch.

    Config:
        field: dotted path into the output record (e.g., "category")
        pattern: a valid Python regex
        flags: optional list of re flag names (e.g., ["IGNORECASE"])
    """
    field = config.get("field")
    pattern = config.get("pattern")
    if not field or pattern is None:
        return AssertionResult(
            name="regex_match",
            passed=False,
            detail="config requires 'field' and 'pattern'",
        )

    value = _lookup(output, field)
    if value is None:
        return AssertionResult(
            name="regex_match",
            passed=False,
            detail=f"field {field!r} missing from output",
        )
    if not isinstance(value, str):
        return AssertionResult(
            name="regex_match",
            passed=False,
            detail=f"field {field!r} is {type(value).__name__}, expected str",
        )

    flags = 0
    for flag_name in config.get("flags", []) or []:
        flag = getattr(re, flag_name, None)
        if not isinstance(flag, int):
            return AssertionResult(
                name="regex_match",
                passed=False,
                detail=f"unknown regex flag {flag_name!r}",
            )
        flags |= flag

    try:
        compiled = re.compile(pattern, flags)
    except re.error as e:
        return AssertionResult(
            name="regex_match",
            passed=False,
            detail=f"invalid pattern: {e}",
        )

    if compiled.fullmatch(value):
        return AssertionResult(name="regex_match", passed=True, detail=value)
    return AssertionResult(
        name="regex_match",
        passed=False,
        detail=f"{value!r} did not match /{pattern}/",
    )


def _lookup(obj: dict, path: str) -> Any:
    """Walk a dotted path through a nested mapping. Returns None on miss."""
    cur: Any = obj
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur
