"""Orchestrate suite loading, assertion execution, and result collection."""

from __future__ import annotations

from . import assertions as assertions_registry
from .loader import discover_suites, load_suite
from .types import AssertionResult, CaseResult, EvalSuite, SuiteResult


def run_target(target: str) -> list[SuiteResult]:
    """Discover and run every eval suite under ``target``."""
    suite_paths = discover_suites(target)
    return [run_suite(load_suite(p)) for p in suite_paths]


def run_suite(suite: EvalSuite) -> SuiteResult:
    """Run every case in a suite and collect results."""
    result = SuiteResult(suite_name=suite.name, suite_path=suite.path)
    for case in suite.cases:
        case_result = CaseResult(case_id=case.id)
        output = case.output()
        for assertion in case.assertions:
            try:
                fn = assertions_registry.get(assertion.name)
            except KeyError as e:
                case_result.assertion_results.append(
                    AssertionResult(name=assertion.name, passed=False, detail=str(e))
                )
                continue
            try:
                ar = fn(output, case.input, assertion.config)
            except Exception as e:  # noqa: BLE001 — assertion errors must not crash the run
                ar = AssertionResult(
                    name=assertion.name,
                    passed=False,
                    detail=f"assertion crashed: {type(e).__name__}: {e}",
                )
            case_result.assertion_results.append(ar)
        result.case_results.append(case_result)
    return result
