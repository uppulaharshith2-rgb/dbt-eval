from dbt_eval.assertions.regex_match import regex_match


def test_simple_match_passes():
    result = regex_match(
        {"category": "refund"}, None, {"field": "category", "pattern": "^refund$"}
    )
    assert result.passed
    assert result.name == "regex_match"


def test_mismatch_fails():
    result = regex_match(
        {"category": "spam"},
        None,
        {"field": "category", "pattern": "^(refund|bug|feature)$"},
    )
    assert not result.passed
    assert "did not match" in result.detail


def test_missing_field_fails():
    result = regex_match({"other": "x"}, None, {"field": "category", "pattern": ".*"})
    assert not result.passed
    assert "missing" in result.detail


def test_non_string_field_fails():
    result = regex_match({"category": 42}, None, {"field": "category", "pattern": ".*"})
    assert not result.passed
    assert "expected str" in result.detail


def test_dotted_field_lookup():
    result = regex_match(
        {"outer": {"inner": "hello"}},
        None,
        {"field": "outer.inner", "pattern": "^hello$"},
    )
    assert result.passed


def test_invalid_regex_fails_cleanly():
    result = regex_match(
        {"x": "y"}, None, {"field": "x", "pattern": "[unterminated"}
    )
    assert not result.passed
    assert "invalid pattern" in result.detail


def test_flags_supported():
    result = regex_match(
        {"x": "HELLO"},
        None,
        {"field": "x", "pattern": "^hello$", "flags": ["IGNORECASE"]},
    )
    assert result.passed


def test_missing_config_fails():
    result = regex_match({"x": "y"}, None, {})
    assert not result.passed
    assert "requires" in result.detail
