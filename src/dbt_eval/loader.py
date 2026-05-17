"""Load eval suites from YAML and optional JSONL fixtures."""

from __future__ import annotations

import json
import os
from typing import Any

import yaml

from .types import Assertion, EvalCase, EvalSuite


class LoaderError(Exception):
    """Raised when a YAML suite or fixture file is malformed."""


def _parse_assertions(raw: list[Any], case_id: str) -> list[Assertion]:
    """Convert YAML assertion blocks into Assertion objects.

    Each YAML entry is a single-key mapping: ``{name: {config...}}``.
    """
    out: list[Assertion] = []
    if not isinstance(raw, list):
        raise LoaderError(
            f"case {case_id!r}: 'assertions' must be a list, got {type(raw).__name__}"
        )
    for entry in raw:
        if not isinstance(entry, dict) or len(entry) != 1:
            raise LoaderError(
                f"case {case_id!r}: each assertion must be a single-key mapping"
            )
        (name, config), = entry.items()
        if config is None:
            config = {}
        if not isinstance(config, dict):
            raise LoaderError(
                f"case {case_id!r}: assertion {name!r} config must be a mapping"
            )
        out.append(Assertion(name=name, config=config))
    return out


def load_fixtures(path: str) -> dict[str, dict[str, Any]]:
    """Load a JSONL fixture file keyed by 'id'.

    Missing files return an empty dict — fixtures are optional in v0.
    """
    if not os.path.exists(path):
        return {}
    out: dict[str, dict[str, Any]] = {}
    with open(path, "r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as e:
                raise LoaderError(f"{path}:{lineno}: invalid JSON: {e}") from e
            if "id" not in row:
                raise LoaderError(f"{path}:{lineno}: fixture row missing 'id'")
            out[row["id"]] = row
    return out


def load_suite(path: str) -> EvalSuite:
    """Parse a single YAML eval suite into an EvalSuite."""
    if not os.path.exists(path):
        raise LoaderError(f"suite not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        try:
            data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise LoaderError(f"{path}: invalid YAML: {e}") from e
    if not isinstance(data, dict):
        raise LoaderError(f"{path}: top-level YAML must be a mapping")

    name = data.get("name")
    if not name:
        raise LoaderError(f"{path}: missing required 'name'")
    description = data.get("description", "")

    fixtures_path = data.get("fixtures")
    fixtures: dict[str, dict[str, Any]] = {}
    if fixtures_path:
        # Resolve fixtures relative to suite file if not absolute.
        fix_path = fixtures_path
        if not os.path.isabs(fix_path):
            fix_path = os.path.join(os.path.dirname(path) or ".", fixtures_path)
            # Fall back to cwd-relative if suite-relative miss.
            if not os.path.exists(fix_path):
                fix_path = fixtures_path
        fixtures = load_fixtures(fix_path)

    raw_cases = data.get("cases", [])
    if not isinstance(raw_cases, list) or not raw_cases:
        raise LoaderError(f"{path}: 'cases' must be a non-empty list")

    cases: list[EvalCase] = []
    for raw_case in raw_cases:
        if not isinstance(raw_case, dict):
            raise LoaderError(f"{path}: each case must be a mapping")
        case_id = raw_case.get("id")
        if not case_id:
            raise LoaderError(f"{path}: case missing 'id'")

        # Merge fixture row into case (case fields win on conflict).
        merged: dict[str, Any] = {}
        if case_id in fixtures:
            merged.update(fixtures[case_id])
        merged.update(raw_case)

        assertions_raw = merged.pop("assertions", [])
        case_input = merged.pop("input", None)
        # Drop suite-only keys; everything else is the "expected" output record.
        merged.pop("id", None)
        merged.pop("description", None)
        expected = merged

        cases.append(
            EvalCase(
                id=case_id,
                input=case_input,
                expected=expected,
                assertions=_parse_assertions(assertions_raw, case_id),
                suite_name=name,
            )
        )

    return EvalSuite(name=name, description=description, path=path, cases=cases)


def discover_suites(target: str) -> list[str]:
    """Return a list of suite YAML paths from a file or directory target."""
    if os.path.isfile(target):
        return [target]
    if not os.path.isdir(target):
        raise LoaderError(f"target not found: {target}")

    # Common layouts: <dir>/, <dir>/evals/, <dir>/**/*.yml
    search_roots = [target]
    candidate = os.path.join(target, "evals")
    if os.path.isdir(candidate):
        search_roots = [candidate]

    found: list[str] = []
    for root in search_roots:
        for dirpath, _dirnames, filenames in os.walk(root):
            for fn in filenames:
                if fn.endswith((".yml", ".yaml")):
                    found.append(os.path.join(dirpath, fn))
    found.sort()
    if not found:
        raise LoaderError(f"no eval suites found under: {target}")
    return found
