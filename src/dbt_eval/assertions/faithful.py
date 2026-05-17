"""faithful: semantic faithfulness via Claude Haiku, with offline mock.

Scores whether ``output[claim_field]`` is faithful to ``output[to]`` (or
``case_input`` when ``to == 'input'``). Returns a score in [0, 1] and passes
if ``score >= threshold``.

Set ``DBT_EVAL_MOCK=1`` to skip the API entirely. The mock is deterministic:
its score is the Jaccard similarity of word sets, which is good enough to
demonstrate pass/fail behavior in the example suite without a network call.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

from ..types import AssertionResult

CLAUDE_MODEL = "claude-haiku-4-5-20251001"

_JUDGE_PROMPT = """You are a strict faithfulness judge.

SOURCE:
{source}

CLAIM:
{claim}

Score how well the CLAIM is supported by the SOURCE on a scale from 0.0 to 1.0:
- 1.0 = fully supported, every fact appears or is directly implied by the source
- 0.5 = partially supported, mixes supported and unsupported content
- 0.0 = unsupported or contradicted by the source

Reply with ONLY a JSON object: {{"score": <float>, "reason": "<one short sentence>"}}
"""


def faithful(output: dict, case_input: Any, config: dict) -> AssertionResult:
    """Judge faithfulness of one field to a source field."""
    claim_field = config.get("claim_field")
    to = config.get("to", "input")
    threshold = float(config.get("threshold", 0.7))

    if not claim_field:
        return AssertionResult(
            name="faithful",
            passed=False,
            detail="config requires 'claim_field'",
        )

    claim = _lookup(output, claim_field)
    if claim is None:
        return AssertionResult(
            name="faithful",
            passed=False,
            detail=f"claim_field {claim_field!r} missing from output",
        )

    if to == "input":
        source: Any = case_input
    else:
        source = _lookup(output, to)
    if source is None:
        return AssertionResult(
            name="faithful",
            passed=False,
            detail=f"source {to!r} missing",
        )

    source_str = source if isinstance(source, str) else json.dumps(source)
    claim_str = claim if isinstance(claim, str) else json.dumps(claim)

    if _use_mock():
        score = _mock_score(source_str, claim_str)
        reason = "mock (jaccard)"
    else:
        try:
            score, reason = _call_claude(source_str, claim_str)
        except Exception as e:  # noqa: BLE001 — degrade gracefully on any client error
            return AssertionResult(
                name="faithful",
                passed=False,
                detail=f"judge error: {e}",
                score=None,
            )

    passed = score >= threshold
    detail = f"score={score:.2f} threshold={threshold:.2f} {reason}"
    return AssertionResult(name="faithful", passed=passed, detail=detail, score=score)


def _use_mock() -> bool:
    if os.getenv("DBT_EVAL_MOCK") == "1":
        return True
    if not os.getenv("ANTHROPIC_API_KEY"):
        return True
    return False


_WORD_RE = re.compile(r"[a-z0-9]+")


def _mock_score(source: str, claim: str) -> float:
    """Deterministic offline scorer: Jaccard similarity of word sets."""
    src_words = set(_WORD_RE.findall(source.lower()))
    claim_words = set(_WORD_RE.findall(claim.lower()))
    if not claim_words:
        return 0.0
    if not src_words:
        return 0.0
    intersection = src_words & claim_words
    union = src_words | claim_words
    if not union:
        return 0.0
    # Weight overlap by claim coverage so a claim made entirely of source
    # words scores high even when the source is much larger.
    coverage = len(intersection) / len(claim_words)
    jaccard = len(intersection) / len(union)
    return round(0.5 * coverage + 0.5 * jaccard, 4)


def _call_claude(source: str, claim: str) -> tuple[float, str]:
    """Call Claude Haiku and parse a {score, reason} JSON response."""
    # Lazy import so the package works without the anthropic SDK installed.
    from anthropic import Anthropic  # type: ignore

    client = Anthropic()
    msg = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=200,
        messages=[
            {
                "role": "user",
                "content": _JUDGE_PROMPT.format(source=source, claim=claim),
            }
        ],
    )
    text = "".join(
        block.text for block in msg.content if getattr(block, "type", None) == "text"
    ).strip()
    payload = _extract_json(text)
    score = float(payload.get("score", 0.0))
    reason = str(payload.get("reason", "no reason"))
    score = max(0.0, min(1.0, score))
    return score, reason


def _extract_json(text: str) -> dict:
    """Best-effort: find the first {...} block and json.loads it."""
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError(f"no JSON object in judge response: {text[:200]!r}")
    return json.loads(text[start : end + 1])


def _lookup(obj: dict, path: str) -> Any:
    cur: Any = obj
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur
