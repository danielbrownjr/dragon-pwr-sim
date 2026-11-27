#!/usr/bin/env bash
# Standalone fixture gate; no plugin manifest or release workflows exist here.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ -z "${B3D_TOOLING:-}" ] || [ ! -f "$B3D_TOOLING/gate-lib.sh" ]; then
    echo "Set B3D_TOOLING to an approved lib_bespok3d/tooling directory." >&2
    exit 2
fi
# shellcheck source=/dev/null
. "$B3D_TOOLING/gate-lib.sh"
cd "$ROOT" || exit 1
em_dash_check "$ROOT/dragonpwr_sim" "$ROOT/tests" "$ROOT/scripts" "$ROOT/README.md" "$ROOT/VERIFICATION.md"
shellcheck_repo "$ROOT/scripts"
skip_check "manifest origin, workflow pinning, release trigger" "standalone fixture; no manifest or workflows"
b3d_python_tools
run_check "ruff" ruff_in_dir "$ROOT" dragonpwr_sim tests
run_check "mypy" mypy_in_dir "$ROOT" dragonpwr_sim tests
run_check "pytest" pytest_in_dir "$ROOT" tests
gate_summary || exit 1
