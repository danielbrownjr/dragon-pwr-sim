# MVP acceptance candidate

Status: candidate 0.1.0, pending independent review and explicit owner
acceptance. No release, tag or package publication is authorized here.
DPS-008 closes the MVP scope; M2-M4 are separate work.

## Prerequisites

The following issues were verified closed as completed before preparing this
candidate. Their ledgers preserve exact commit, review and verification evidence.

| Issue | Accepted scope | Evidence |
| --- | --- | --- |
| [DPS-001](https://github.com/danielbrownjr/dragon-pwr-sim/issues/1) | Standalone governance and MIT | Owner decision and source adoption |
| [DPS-002](https://github.com/danielbrownjr/dragon-pwr-sim/issues/2) | Historical R1 qualification | 21 tests, 18 subtests, 4477 HTTP requests, 576 differential comparisons |
| [DPS-003](https://github.com/danielbrownjr/dragon-pwr-sim/issues/3) | Exact R1 import and private main bootstrap | 04c57b06ae4ab5648ce33ad5676b0a0eedb6ed61 |
| [DPS-007](https://github.com/danielbrownjr/dragon-pwr-sim/issues/7) | Standalone locked gate | 17d8361929cb9610d62e6eca8710d126f1e6c8e4 |
| [DPS-004](https://github.com/danielbrownjr/dragon-pwr-sim/issues/4) | Local installation | 5c50fd5e89c90e97e61095abad5b0cd244b1ae80 |
| [DPS-005](https://github.com/danielbrownjr/dragon-pwr-sim/issues/5) | Native API and deliberate safety refusals | cc42b01f3dcb84d4732321412edce2d6dea748a7 |
| [DPS-006](https://github.com/danielbrownjr/dragon-pwr-sim/issues/6) | Fault and lifecycle behavior | d7aa902b3b417f52b9e0a238565903dab82a7fc9 |

Prior main at d7aa902b passed [post-merge CI](https://github.com/danielbrownjr/dragon-pwr-sim/actions/runs/46065132058)
with 48 unittest and 48 pytest tests, the full standalone gate and package
verification. This is baseline evidence, not a substitute for new candidate
CI. No unresolved material blocker was recorded in accepted prerequisite issues.

## Historical tooling disposition

[ADOPTION.md](ADOPTION.md) and [VERIFICATION.md](../VERIFICATION.md) preserve the
original R1 import and historical qualification evidence. F01-F03 were resolved
in R1. F04 was the historical shared gate's lower-bound tool dependencies and
pytest-asyncio warning. The original receipt and warning are preserved as
historical evidence. DPS-007 replaced that active gate with an 18-wheel hashed
development lock and repository-owned Ruff, mypy, unittest, pytest, Shellcheck,
Rule Zero and dependency checks. Unused pytest-asyncio is not installed, rather
than suppressing its warning. The standalone environment is qualified on Linux
x86_64 CPython 3.11 only; see [QUALITY-GATE.md](QUALITY-GATE.md).

## Candidate verification

The package version is 0.1.0; the synthetic firmware identity is independent.
Only build metadata, verification tooling and documentation change from
DPS-006. The runtime implementation, dependency lock and existing test suite
are unchanged. Use the locked environment and run:

```sh
PYTHON="$(command -v python)" bash scripts/check.sh
python scripts/check_package.py
```

Package verification builds and inspects the source distribution and wheel,
installs the local wheel in a fresh environment without index resolution,
checks imports and CLI from outside the checkout, and executes the exact
README embedded quickstart with isolated Python. This demonstrates synthetic
USB switching, loss of a response after applying a command, independent
readback, no replay and complete POST audit. The temporary package hashes and
exact candidate SHA, CI logs, annotations and independent review are recorded
in [DPS-008](https://github.com/danielbrownjr/dragon-pwr-sim/issues/8) and its
PR ledger. This document deliberately does not predict those results.

## Known limitations and deferred observations

- The firmware contract is pinned to f87ee2bc5e20eca00be717658f8131fc6b2a5784.
  Later firmware changes are not automatically supported. See API-CONTRACT.md.
- Synthetic V1 USB1 is the only mutation. Mains, experimental, maintenance
  and stock mutation are refused even where firmware permits them.
- No electrical accuracy, physical feedback, real device access, full parser
  parity, physical fault simulation, discovery or downstream compatibility.
- Values, raw registers and freshness are synthetic; compatibility zeros
  are not measurements. Missing/unsupported data is not a measured zero.
- Loopback is not a host security or authentication boundary. Use an isolated
  workspace, synthetic tokens, and no actual power controller.
- Audit is bounded, in-memory and covers parsed GET/POST dispatch, not all
  malformed HTTP. Overflow invalidates complete-history assertions.
- Context exit must be reached and the device lock released. Holding that
  lock while a worker needs it can deadlock. Arbitrary injected Python,
  forced process termination and abandoned contexts are outside the guarantee.
  Pre-existing connection-error traceback noise under stress is deferred.
- No cross-platform gate qualification, byte-reproducible builds, PyPI release
  or retained distribution artifact is claimed.
- Previously accepted nonblocking tooling, packaging, API-documentation and
  lifecycle observations remain deferred in DPS-004 through DPS-007 and their
  review reports. They are not new MVP feature work.

## Acceptance decision

Independent review must reproduce the consumer quickstart without private
consumer source, runtime dependencies or physical hardware, inspect exact-head
CI and verify the documented limitations and version. One initial review and at
most one focused re-review after substantive correction unless a new major
blocker appears. Owner MVP acceptance is explicit and separate from merge,
tagging, release publication and future consumer work.
