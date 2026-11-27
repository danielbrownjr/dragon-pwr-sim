# DragonPWR simulator remediation R1, 2026-11-27

Disposition: PARTIAL. F01-F03 source corrections implemented; full Python 3.11
shared gate and independent HTTP requalification remain pending. This is a
standalone synthetic fixture, not a plugin package or a firmware release.

## Provenance and scope

- Original archive: dragonpwr-simulator.zip, 14,073 bytes, SHA-256
  d2e7da091ef418454be928398c5cb2838dd362951bc847003a29bfc301a01047.
- [Original artifact](https://drive.google.com/file/d/1H9GDNwt00z9CYnlHv00oq5Tnj-3Hvg-f/view).
- [Original Codex qualification report](https://docs.google.com/document/d/1W3j5REEdMuwXpUCnBrNX7fTdk1JCENaD/edit).
- DragonPWR API and portal source reference: f87ee2bc5e20eca00be717658f8131fc6b2a5784.
- Shared library snapshot: 5e3396caf698f165ad15228c49561a32280a20a0,
  SHA-256 39acdeda59620178976f5121bba8fa8a1a0629884178cf17b97d70cc34ed5ab0.

The original ZIP and its extracted source were preserved. All edits took place
in a separate extraction. No third-party plugin source was imported, no Git
or repository writes, no live device access, no firmware changes, no shared
library modifications and no publication occurred.

## Remediation

- F01: Separate authorization/body validation, USB target eligibility and
  synthetic command application into small helpers. Replace the raw status
  comparison with HTTPStatus.OK. Use an optional header mapping and a
  keyword-only timeout in the test client. Wrap long lines.
- F02: Type profile cases as tuple[tuple[Profile, list[str]], ...] and MODES
  as tuple[MeterMode, ...]. Preserve closed Literal types.
- F03: Select the first nonempty header fitting the 64-byte limit, primary
  first, then check the configured token. Wrong primary credentials of valid
  length remain authoritative. Add five independent HTTP header regressions.
  The new oversized-primary/valid-alternate test failed on the original
  source (403 instead of 200); the other four passed. All five pass on R1.
- F04: Deferred. No shared tool pinning or pytest configuration changes.

## Executed verification

| Check | Result |
| --- | --- |
| Python 3.13.5 unittest | 21/21 passed |
| Python 3.13.5 pytest | 21/21 passed; 18 subtests passed |
| New HTTP authorization regressions | 5/5 passed; original negative control reproduced |
| Exact original source vs revised command result/state | 576/576 combinations passed |
| Python source line length inspection | No lines over 100 characters |
| Shared Rule Zero | Passed |
| Shared gate | Blocked, exit 2 |
| Python 3.11 | Not present; bounded isolated uv provisioning retry failed DNS |
| Ruff, mypy, shared pytest | Not executed; Python 3.11 unavailable |
| Shellcheck | Skipped, not installed |
| Manifest origin, workflow pinning, release trigger | Not applicable |

Commands executed: python -m unittest discover -s tests -v; python -m pytest
-p no:cacheprovider -q tests; bash scripts/check.sh with B3D_TOOLING pointing
at a separate extraction of the approved library and isolated offline uv
cache; one bounded uv python install 3.11 retry in that same workspace.
The 576 comparisons loaded the original device.py after verifying its bytes
against the original ZIP and compared return tuples and USB state across all
three profiles, four command modes, four output labels, three on values, both
auth states and both initial USB states. These are host tests, not hardware.

The original Codex campaign's Python 3.11.18 results and 1,120 independent HTTP
requests apply only to the original hash, not R1. Run the full gate and repeat
that campaign against this revised artifact before claiming qualification.
No independent source review, plugin integration or physical validation is
claimed. The fixture still intentionally refuses all mains and experimental
mutations, and does not implement production firmware or electrical behavior.
