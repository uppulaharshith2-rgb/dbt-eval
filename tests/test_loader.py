import json
import os

import pytest

from dbt_eval.loader import LoaderError, discover_suites, load_fixtures, load_suite


def _write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def test_load_fixtures(tmp_path):
    p = tmp_path / "f.jsonl"
    p.write_text(
        json.dumps({"id": "a", "x": 1}) + "\n" + json.dumps({"id": "b", "x": 2}) + "\n"
    )
    fixtures = load_fixtures(str(p))
    assert fixtures["a"]["x"] == 1
    assert fixtures["b"]["x"] == 2


def test_load_fixtures_missing_returns_empty(tmp_path):
    assert load_fixtures(str(tmp_path / "missing.jsonl")) == {}


def test_load_fixtures_rejects_row_without_id(tmp_path):
    p = tmp_path / "f.jsonl"
    p.write_text(json.dumps({"x": 1}) + "\n")
    with pytest.raises(LoaderError):
        load_fixtures(str(p))


def test_load_suite_basic(tmp_path):
    suite_path = tmp_path / "suite.yml"
    suite_path.write_text(
        """
name: demo
description: demo suite
cases:
  - id: c1
    input: "hello"
    category: refund
    assertions:
      - regex_match:
          field: category
          pattern: "^refund$"
"""
    )
    suite = load_suite(str(suite_path))
    assert suite.name == "demo"
    assert len(suite.cases) == 1
    case = suite.cases[0]
    assert case.id == "c1"
    assert case.input == "hello"
    assert case.expected == {"category": "refund"}
    assert case.assertions[0].name == "regex_match"
    assert case.assertions[0].config["pattern"] == "^refund$"


def test_load_suite_with_fixtures(tmp_path):
    fix_path = tmp_path / "fixtures.jsonl"
    fix_path.write_text(json.dumps({"id": "c1", "channel": "email"}) + "\n")
    suite_path = tmp_path / "suite.yml"
    suite_path.write_text(
        f"""
name: demo
fixtures: {fix_path.name}
cases:
  - id: c1
    input: "x"
    category: refund
    assertions: []
"""
    )
    suite = load_suite(str(suite_path))
    assert suite.cases[0].expected["channel"] == "email"
    assert suite.cases[0].expected["category"] == "refund"


def test_missing_name_fails(tmp_path):
    p = tmp_path / "bad.yml"
    p.write_text("cases: []\n")
    with pytest.raises(LoaderError):
        load_suite(str(p))


def test_missing_cases_fails(tmp_path):
    p = tmp_path / "bad.yml"
    p.write_text("name: x\n")
    with pytest.raises(LoaderError):
        load_suite(str(p))


def test_bad_assertion_shape_fails(tmp_path):
    p = tmp_path / "bad.yml"
    p.write_text(
        """
name: demo
cases:
  - id: c1
    assertions:
      - "not a mapping"
"""
    )
    with pytest.raises(LoaderError):
        load_suite(str(p))


def test_discover_suites_file_target(tmp_path):
    p = tmp_path / "a.yml"
    p.write_text("name: x\ncases:\n  - id: c\n    assertions: []\n")
    assert discover_suites(str(p)) == [str(p)]


def test_discover_suites_dir_with_evals_subdir(tmp_path):
    _write(str(tmp_path / "evals" / "a.yml"), "name: a\ncases:\n  - id: c\n    assertions: []\n")
    _write(str(tmp_path / "evals" / "b.yml"), "name: b\ncases:\n  - id: c\n    assertions: []\n")
    found = discover_suites(str(tmp_path))
    assert len(found) == 2
    assert all(p.endswith(".yml") for p in found)


def test_discover_suites_missing_target(tmp_path):
    with pytest.raises(LoaderError):
        discover_suites(str(tmp_path / "nope"))
