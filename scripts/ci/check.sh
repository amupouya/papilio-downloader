#!/usr/bin/env bash
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"
python_bin=${PYTHON:-.venv/bin/python}
"$python_bin" -m ruff check src tests migrations
"$python_bin" -m ruff format --check src tests migrations
"$python_bin" -m pyright
"$python_bin" -m pytest -q tests/unit
