import json
import os
import subprocess
import sys

import pytest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _env():
    env = os.environ.copy()
    env["DBT_EVAL_MOCK"] = "1"
    # Make sure the in-tree package wins.
    env["PYTHONPATH"] = os.path.join(REPO_ROOT, "src") + os.pathsep + env.get(
        "PYTHONPATH", ""
    )
    return env


def _run(args):
    return subprocess.run(
        [sys.executable, "-m", "dbt_eval.cli", *args],
        cwd=REPO_ROOT,
        env=_env(),
        capture_output=True,
        text=True,
    )


def test_version_flag():
    proc = _run(["--version"])
    assert proc.returncode == 0
    assert "dbt-eval" in proc.stdout


def test_run_example_suite_exits_one():
    proc = _run(["run", "examples/"])
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "refund_request" in proc.stdout
    assert "bug_report" in proc.stdout
    assert "feature_request" in proc.stdout
    # Summary line present.
    assert "passed" in proc.stdout
    assert "failed" in proc.stdout


def test_run_example_suite_text_summary_counts():
    proc = _run(["run", "examples/"])
    assert proc.returncode == 1
    # 3 cases, 9 assertions, 8 passed, 1 failed.
    assert "3 cases" in proc.stdout
    assert "9 assertions" in proc.stdout
    assert "8 passed" in proc.stdout
    assert "1 failed" in proc.stdout


def test_run_json_format():
    proc = _run(["run", "examples/", "--format=json"])
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["passed"] is False
    assert len(payload["suites"]) == 1
    suite = payload["suites"][0]
    assert suite["name"] == "support_classifier"
    assert suite["totals"]["cases"] == 3
    assert suite["totals"]["assertions"] == 9
    assert suite["totals"]["failed_assertions"] == 1


def test_run_single_suite_path():
    proc = _run(["run", "examples/evals/support_classifier.yml"])
    assert proc.returncode == 1
    assert "support_classifier" in proc.stdout


def test_run_missing_target_exits_two():
    proc = _run(["run", "examples-does-not-exist/"])
    assert proc.returncode == 2
    assert "dbt-eval" in proc.stderr


def test_no_subcommand_shows_help():
    proc = _run([])
    assert proc.returncode == 2
