"""Render suite results as plain-text terminal output or JSON."""

from __future__ import annotations

import json
from io import StringIO
from typing import Iterable

from .types import AssertionResult, CaseResult, SuiteResult

PASS = "PASS"
FAIL = "FAIL"


def render_text(suites: Iterable[SuiteResult]) -> str:
    """Human-readable report. ASCII-only, copy-pasteable into a PR."""
    suites = list(suites)
    buf = StringIO()
    total_cases = 0
    total_assertions = 0
    passed_assertions = 0
    failed_assertions = 0

    for suite in suites:
        buf.write(f"dbt-eval: {suite.suite_path}\n\n")
        for case in suite.case_results:
            marker = "[PASS]" if case.passed else "[FAIL]"
            buf.write(f"  {marker} {case.case_id:<24} {_format_assertions(case)}\n")
            for ar in case.assertion_results:
                if not ar.passed:
                    buf.write(f"         -> {ar.name}: {ar.detail}\n")
        total_cases += len(suite.case_results)
        total_assertions += suite.total_assertions
        passed_assertions += suite.passed_assertions
        failed_assertions += suite.failed_assertions
        buf.write("\n")

    buf.write(
        f"{total_cases} cases  {total_assertions} assertions  "
        f"{passed_assertions} passed  {failed_assertions} failed\n"
    )
    overall = all(s.passed for s in suites)
    buf.write(f"exit {0 if overall else 1}\n")
    return buf.getvalue()


def render_json(suites: Iterable[SuiteResult]) -> str:
    """Machine-readable report. Stable shape — safe to consume from CI."""
    suites = list(suites)
    payload = {
        "suites": [
            {
                "name": s.suite_name,
                "path": s.suite_path,
                "passed": s.passed,
                "totals": {
                    "cases": len(s.case_results),
                    "assertions": s.total_assertions,
                    "passed_assertions": s.passed_assertions,
                    "failed_assertions": s.failed_assertions,
                },
                "cases": [_case_to_dict(c) for c in s.case_results],
            }
            for s in suites
        ],
        "passed": all(s.passed for s in suites),
    }
    return json.dumps(payload, indent=2)


def _format_assertions(case: CaseResult) -> str:
    """Compact one-line list of assertion outcomes for a case."""
    parts = []
    for ar in case.assertion_results:
        if ar.name == "faithful" and ar.score is not None:
            label = f"faithful({ar.score:.2f})"
        else:
            label = ar.name
        if ar.passed:
            parts.append(label)
        else:
            parts.append(f"{label} {FAIL}")
    return " | ".join(parts)


def _case_to_dict(case: CaseResult) -> dict:
    return {
        "id": case.case_id,
        "passed": case.passed,
        "assertions": [_assertion_to_dict(a) for a in case.assertion_results],
    }


def _assertion_to_dict(ar: AssertionResult) -> dict:
    out = {"name": ar.name, "passed": ar.passed, "detail": ar.detail}
    if ar.score is not None:
        out["score"] = ar.score
    return out
