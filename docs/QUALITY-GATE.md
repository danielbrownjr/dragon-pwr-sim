# Standalone quality gate

DPS-007 replaces the historical gate on the active branch. The exact R1 gate
is preserved in root commit 59b08b26581e3967d619514933924b6774c68e75.
The independent R1 PASS remains historical evidence, not standalone CI evidence.

The gate requires Python 3.11, Git, Bash and a dedicated tooling environment.
Its runtime checks use only synthetic loopback fixtures. Ruff and mypy retain
the previously exercised rule families and strictness; the only lint exception
is magic numbers in test assertions. Pytest loads only its timeout plugin,
avoiding ambient plugin warnings; warnings are errors and the timeout is 60 s.

## Lock qualification

The first supported development lock target is CPython 3.11 on Linux x86_64.
Other platforms are not claimed. The exact candidate direct and transitive
versions in requirements-dev.in are inputs, not a verified lock. Most come
from the R1 receipt; build, wheel and pyproject-hooks are new build-tool
choices. No runtime package dependencies are introduced.

The initial draft workflow resolves binary wheels only, records their hashes,
installs with --require-hashes and --no-index, checks dependency closure and
runs the local gate. Its emitted lock is a candidate, not a committed lock.
Once verified, replace that temporary workflow with the normal locked CI
workflow and commit requirements-dev.lock. A fresh environment must then
install from the committed lock and execute the same gate.

For the final local path, activate a Python 3.11 venv with locked tools on PATH,
then run:

```sh
python -m pip install --require-hashes --only-binary=:all: -r requirements-dev.lock
python -m pip check
PYTHON="$(command -v python)" bash scripts/check.sh
```

No full gate or CI acceptance is asserted until the exact candidate has passed.
