import os

from dbt_eval.assertions.faithful import _mock_score, faithful


def setup_module(_module):
    os.environ["DBT_EVAL_MOCK"] = "1"


def test_aligned_claim_passes():
    output = {
        "rationale": "User wants money back for the subscription bought yesterday."
    }
    result = faithful(
        output,
        "I want my money back for the subscription I bought yesterday.",
        {"to": "input", "claim_field": "rationale", "threshold": 0.5},
    )
    assert result.passed
    assert result.score is not None
    assert result.score >= 0.5


def test_unrelated_claim_fails():
    output = {"rationale": "Customer wants premium analytics dashboard access."}
    result = faithful(
        output,
        "Login page throws 500 error when I click submit.",
        {"to": "input", "claim_field": "rationale", "threshold": 0.5},
    )
    assert not result.passed
    assert result.score is not None
    assert result.score < 0.5


def test_missing_claim_field_fails():
    result = faithful(
        {},
        "anything",
        {"to": "input", "claim_field": "rationale", "threshold": 0.5},
    )
    assert not result.passed
    assert "missing" in result.detail


def test_missing_claim_field_config_fails():
    result = faithful({}, "anything", {"to": "input", "threshold": 0.5})
    assert not result.passed
    assert "claim_field" in result.detail


def test_to_field_inside_output():
    output = {
        "source_text": "The cat sat on the mat",
        "summary": "cat on mat",
    }
    result = faithful(
        output,
        None,
        {"to": "source_text", "claim_field": "summary", "threshold": 0.3},
    )
    assert result.passed


def test_mock_score_deterministic():
    a = _mock_score("hello world foo", "hello world")
    b = _mock_score("hello world foo", "hello world")
    assert a == b
    assert 0.0 <= a <= 1.0


def test_mock_score_empty_claim():
    assert _mock_score("hello world", "") == 0.0


def test_mock_used_when_no_api_key(monkeypatch):
    """Without an API key, faithful must not attempt a network call."""
    monkeypatch.delenv("DBT_EVAL_MOCK", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    result = faithful(
        {"rationale": "hello"},
        "hello",
        {"to": "input", "claim_field": "rationale", "threshold": 0.1},
    )
    # No exception, no network: degrades to mock.
    assert result.score is not None
    # Restore for any later tests.
    os.environ["DBT_EVAL_MOCK"] = "1"
