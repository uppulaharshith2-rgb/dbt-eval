from dbt_eval.assertions.json_schema import json_schema

SCHEMA = {
    "type": "object",
    "required": ["category", "confidence"],
    "properties": {
        "category": {"type": "string", "enum": ["refund", "bug", "feature"]},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    },
}


def test_valid_passes():
    result = json_schema(
        {"category": "refund", "confidence": 0.9}, None, {"schema": SCHEMA}
    )
    assert result.passed


def test_missing_required_fails():
    result = json_schema({"category": "refund"}, None, {"schema": SCHEMA})
    assert not result.passed
    assert "confidence" in result.detail


def test_enum_violation_fails():
    result = json_schema(
        {"category": "spam", "confidence": 0.5}, None, {"schema": SCHEMA}
    )
    assert not result.passed


def test_range_violation_fails():
    result = json_schema(
        {"category": "refund", "confidence": 1.5}, None, {"schema": SCHEMA}
    )
    assert not result.passed
    assert "confidence" in result.detail


def test_field_subselection():
    schema = {"type": "string", "minLength": 1}
    result = json_schema(
        {"output": {"category": "refund"}},
        None,
        {"schema": schema, "field": "output.category"},
    )
    assert result.passed


def test_missing_schema_fails():
    result = json_schema({}, None, {})
    assert not result.passed
    assert "schema" in result.detail


def test_invalid_schema_fails_cleanly():
    # min_items must be an array constraint; applying to wrong type with bogus
    # config triggers SchemaError when the validator is constructed.
    bad_schema = {"type": "object", "required": "not-a-list"}
    result = json_schema({}, None, {"schema": bad_schema})
    assert not result.passed
