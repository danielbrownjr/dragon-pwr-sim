# Standalone quality gate

DPS-007 replaces the historical gate on the active branch. The exact R1 gate
is preserved in root commit 59b08b26581e3967d619514933924b6774c68e75.
The independent R1 PASS remains historical evidence, not standalone CI evidence.

## Local use

The supported development lock target is CPython 3.11 on Linux x86_64.
Other platforms are not claimed. Git and Bash must already be installed.

From the repository root in a disposable workspace:

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --require-hashes --only-binary=:all: --force-reinstall -r requirements-dev.lock
PYTHON="$(command -v python)" bash scripts/check.sh
```

The gate checks dependency closure, Rule Zero, Shellcheck, Ruff, mypy,
unittest and pytest. It runs the same commands in CI and locally, fails
immediately on a failed command, and refuses other Python minor versions.
The shellcheck executable must come from the activated locked environment.
The runtime fixtures use synthetic loopback targets only.

Ruff and mypy retain the previously exercised rule families and strictness.
The only lint exception is magic numbers in test assertions. Pytest disables
automatic third-party plugin loading, explicitly loads the locked timeout
plugin, treats warnings as errors and has a 60-second per-test timeout.
The unused historical asyncio plugin is not installed, so its obsolete
configuration warning is not suppressed or carried into this environment.

## Development and build lock

The committed requirements-dev.lock was produced from 18 exact candidate
versions and actual downloaded binary wheels in [qualification run
46055375817](https://github.com/danielbrownjr/dragon-pwr-sim/actions/runs/46055375817).
That run successfully installed the generated hashes and passed dependency
closure. Its full gate failed on two newly introduced Ruff diagnostics; those
are corrected in the locked candidate. The committed lock must still pass a
fresh full CI install, including forced reinstall of venv-seeded setuptools.

The lock includes Ruff 0.17.6, mypy 2.4.1, pytest 9.2.0,
pytest-timeout 2.4.0 and shellcheck-py 0.11.0.1 (Shellcheck 0.11.0).
Build tooling is build 1.3.0, setuptools 79.0.1, wheel 0.45.1 and
their pinned dependencies. The other entries are pinned transitive wheels.
The interpreter and venv bootstrap pip are supplied by the host; CI logs both
versions. Runtime remains standard-library-only. DPS-004 owns package metadata.

To deliberately update the lock, use a clean Linux x86_64 Python 3.11 workspace,
review exact changes to requirements-dev.in, download binary wheels and inspect
the candidate lock before adopting it:

```sh
mkdir candidate-wheels
python -m pip download --only-binary=:all: --no-deps -r requirements-dev.in -d candidate-wheels
python scripts/lock_dev.py candidate-wheels > candidate.lock
python -m pip install --require-hashes --only-binary=:all: --force-reinstall -r candidate.lock
python -m pip check
```

Commit the reviewed lock, not the wheelhouse or temporary candidate files.
Do not use unpinned installation as the normal development or CI path.

CI runs on PRs targeting main and on pushes to main. Both actions are pinned
to verified Node 24 commits. Permissions are read-only, checkout credentials
are not persisted, and superseded runs are canceled. No release or deployment.
Exact-head CI and independent review remain required before merge.
