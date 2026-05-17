"""Shared dataclasses for eval cases, assertions, and results."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Assertion:
    """A single assertion attached to a case."""

    name: str
    config: dict[str, Any]


@dataclass
class EvalCase:
    """A single eval case from a YAML suite."""

    id: str
    input: Any
    expected: dict[str, Any]
    assertions: list[Assertion]
    suite_name: str = ""

    def output(self) -> dict[str, Any]:
        """Synthesize the output record for assertion evaluation.

        v0 does not call an LLM during the example suite. The 'expected'
        block stands in for the LLM's output so assertions exercise the full
        plumbing (regex, schema, faithfulness) against a deterministic record.
        Future versions will swap in a real model call here.
        """
        return dict(self.expected)


@dataclass
class EvalSuite:
    """A loaded suite of cases plus suite-level metadata."""

    name: str
    description: str
    path: str
    cases: list[EvalCase]


@dataclass
class AssertionResult:
    """Outcome of a single assertion run."""

    name: str
    passed: bool
    detail: str = ""
    score: float | None = None


@dataclass
class CaseResult:
    """Outcome of all assertions for a single case."""

    case_id: str
    assertion_results: list[AssertionResult] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(a.passed for a in self.assertion_results)


@dataclass
class SuiteResult:
    """Outcome of running all cases in a suite."""

    suite_name: str
    suite_path: str
    case_results: list[CaseResult] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(c.passed for c in self.case_results)

    @property
    def total_assertions(self) -> int:
        return sum(len(c.assertion_results) for c in self.case_results)

    @property
    def passed_assertions(self) -> int:
        return sum(
            1
            for c in self.case_results
            for a in c.assertion_results
            if a.passed
        )

    @property
    def failed_assertions(self) -> int:
        return self.total_assertions - self.passed_assertions
