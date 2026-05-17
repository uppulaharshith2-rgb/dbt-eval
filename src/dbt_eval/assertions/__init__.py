"""Registry of assertion callables.

Each assertion is a callable:
    fn(case_output: dict, case_input: Any, config: dict) -> AssertionResult

Adding a new assertion is two lines: import it, register it.
"""

from __future__ import annotations

from typing import Any, Callable

from ..types import AssertionResult
from .faithful import faithful
from .json_schema import json_schema
from .regex_match import regex_match

AssertionFn = Callable[[dict, Any, dict], AssertionResult]

REGISTRY: dict[str, AssertionFn] = {
    "regex_match": regex_match,
    "json_schema": json_schema,
    "faithful": faithful,
}


def get(name: str) -> AssertionFn:
    """Return the registered assertion function or raise KeyError."""
    if name not in REGISTRY:
        known = ", ".join(sorted(REGISTRY))
        raise KeyError(f"unknown assertion {name!r}. known: {known}")
    return REGISTRY[name]


__all__ = ["REGISTRY", "get", "AssertionFn"]
