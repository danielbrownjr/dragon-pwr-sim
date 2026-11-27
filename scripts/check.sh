#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
python_bin=${PYTHON:-python3.11}
"$python_bin" -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3, 11) else "Python 3.11 required")'
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
export PYTHONDONTWRITEBYTECODE=1
"$python_bin" scripts/check_rule_zero.py
shellcheck scripts/*.sh
"$python_bin" -m ruff check dragonpwr_sim tests scripts
"$python_bin" -m mypy dragonpwr_sim tests scripts
"$python_bin" -m unittest discover -s tests -v
"$python_bin" -m pytest -p pytest_timeout -W error -ra tests
