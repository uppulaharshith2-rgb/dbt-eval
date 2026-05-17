#!/usr/bin/env bash
# dbt-eval installer. Idempotent.
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/uppulaharshith2-rgb/dbt-eval/main/install.sh | bash
#   curl -fsSL https://raw.githubusercontent.com/uppulaharshith2-rgb/dbt-eval/main/install.sh | DBT_EVAL_REF=main bash
set -euo pipefail

REPO="uppulaharshith2-rgb/dbt-eval"
REF="${DBT_EVAL_REF:-main}"

need() { command -v "$1" >/dev/null 2>&1 || { echo "missing: $1" >&2; exit 1; }; }
need python3
need pip3 || need pip

echo "Installing dbt-eval from $REPO@$REF ..."
python3 -m pip install --upgrade "git+https://github.com/${REPO}.git@${REF}#egg=dbt-eval"

echo ""
echo "Installed. Try:"
echo "  DBT_EVAL_MOCK=1 dbt-eval run examples/   # if you cloned the repo"
echo "  dbt-eval --version"
