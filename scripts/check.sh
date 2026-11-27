#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
python_bin="$(command -v "${PYTHON:-python3.11}")"
"$python_bin" -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3, 11) else "Python 3.11 required")'
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
export PYTHONDONTWRITEBYTECODE=1
printf '%s\n' 'Dependency closure'
"$python_bin" -m pip check
printf '%s\n' 'Rule Zero'
"$python_bin" scripts/check_rule_zero.py
printf '%s\n' 'Shellcheck'
shellcheck_bin="$(dirname -- "$python_bin")/shellcheck"
"$shellcheck_bin" scripts/*.sh
printf '%s\n' 'Ruff'
"$python_bin" -m ruff check dragonpwr_sim tests scripts
printf '%s\n' 'Mypy'
"$python_bin" -m mypy dragonpwr_sim tests scripts
printf '%s\n' 'Unittest'
"$python_bin" -m unittest discover -s tests -v
printf '%s\n' 'Pytest'
"$python_bin" -m pytest -p pytest_timeout -W error -ra tests
