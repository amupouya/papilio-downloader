#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
python_bin=${PYTHON:-.venv/bin/python}
"$python_bin" -m ruff check src tests migrations
"$python_bin" -m ruff format --check src tests migrations
"$python_bin" -m pyright
"$python_bin" -m pytest -q tests/unit
