# M0 source adoption and qualification provenance

Date: 2026-11-27. Repository: danielbrownjr/dragon-pwr-sim, private ID 1474769048.
This is source foundation establishment, not MVP v0.1.0 acceptance or a release.

## Exact imported baseline

The root commit [59b08b26581e3967d619514933924b6774c68e75](https://github.com/danielbrownjr/dragon-pwr-sim/commit/59b08b26581e3967d619514933924b6774c68e75)
imports all 14 files from dragonpwr-simulator-r1.zip without content changes,
with the archive's dragonpwr-simulator/ directory mapped to the repository root.
[R1-SHA256SUMS](../R1-SHA256SUMS) records the SHA-256 of every imported file.
The manifest describes that exact import commit. The later README reconciliation
is intentional; its original bytes remain available in the root commit.
At M0 completion, all runtime modules, original tests, scripts/check.sh and
VERIFICATION.md retained their qualified R1 contents. DPS-007 subsequently
replaced the active gate; the original script remains in the exact root commit.

- [Accepted R1 archive](https://drive.google.com/file/d/1HF4PlElwvtJjMfQuPG-56LK06KNNmIuz/view):
  16,188 bytes; SHA-256 b778cbac7d1d1b65e8419ce32970a60a75757630e53161490180a84882b57ae3.
- [Original qualification FAIL](https://docs.google.com/document/d/1W3j5REEdMuwXpUCnBrNX7fTdk1JCENaD/edit)
  applies to original archive SHA-256 d2e7da091ef418454be928398c5cb2838dd362951bc847003a29bfc301a01047.
- [Independent R1 PASS report](https://docs.google.com/document/d/1C0GitwHt-qs-LMmM6JRjHRuLVa-tq0wQ/edit)
  is the accepted qualification evidence for R1. Its report SHA-256 is
  a4fc145237c463563c6fe650af93103271c857370924457b3cb26a6d71516e3f.
- [DPS-001 approval](https://github.com/danielbrownjr/dragon-pwr-sim/issues/1)
  and [DPS-002 acceptance](https://github.com/danielbrownjr/dragon-pwr-sim/issues/2)
  preceded [DPS-003 adoption](https://github.com/danielbrownjr/dragon-pwr-sim/issues/3).

The independent qualification used CPython 3.11.18, Ruff 0.17.6, mypy 2.4.1,
pytest 9.2.0, pytest-asyncio 1.5.0, pytest-timeout 2.4.0, Hypothesis 6.170.22,
Shellcheck 0.11.0 and Node 22.23.4. It established 21 passing unittest tests,
21 pytest tests and 18 subtests, historical gate 5/5, 4,477 independent HTTP
requests and 576 differential command/state comparisons. F01-F03 were closed.
These are the linked qualification campaign's results, not a claim that the
repository adoption task repeated that campaign or established standalone CI.

## Governance, ownership and documentation changes

[Foundation R2](https://drive.google.com/file/d/1xBDvDkKwTnaczXerPp6d6cPFtHbK6wH3/view)
SHA-256: b3f741ca344a1a8b7dbe3ca975f609f18f411fe9a25771429c2248f8fbc74d69.
The approved original AGENTS.md SHA-256 is
b0088b8de0caad4a9812b66c45fba8f796a85d16a63d8af5727203bbc0c4b7be.

After the exact import, a separate commit adds [AGENTS.md](../AGENTS.md),
[LICENSE](../LICENSE), [.gitignore](../.gitignore), the imported-file manifest
and this provenance record. AGENTS.md changes are limited to removing the
proposed title, recording owner MIT approval and R1 acceptance, bounding the
one-time initial-main authorization, and making DPS-007's future gate status
explicit. Normal subsequent feature-branch, review, exact-head CI and separate
merge-authorization requirements remain in effect.

Source and notice inspection found original fixture implementation with no
conflicting copyright/license notices or embedded third-party implementation.
Python imports are standard-library or project-owned modules. The owner approved
MIT for the original simulator, and LICENSE names the repository owner as
copyright holder. No third-party notices were removed, and no upstream plugin,
firmware implementation or shared AGPL tooling was imported. The firmware
contract is a behavioral reference, not an imported implementation dependency.

A subsequent documentation-only commit reconciles README's downstream-specific
purpose, interpreter wording, embedding example and next-step assumptions.
Bespok3D is a prospective consumer, not the governing project or MVP prerequisite.
At M0 completion README identified acceptance and the temporary historical gate.
DPS-007 subsequently updated README to describe the standalone gate.
These documentation changes do not alter the qualified runtime or tests.
VERIFICATION.md remains the original historical R1 PARTIAL receipt; the linked
later independent PASS report supplies the completed requalification evidence.

## Firmware contract and deliberate limits

Reference revision: f87ee2bc5e20eca00be717658f8131fc6b2a5784.
[API documentation](https://github.com/danielbrownjr/DragonPWR/blob/f87ee2bc5e20eca00be717658f8131fc6b2a5784/docs/API.md),
[portal implementation](https://github.com/danielbrownjr/DragonPWR/blob/f87ee2bc5e20eca00be717658f8131fc6b2a5784/components/dp_portal/dp_portal.c)
and [meter JSON](https://github.com/danielbrownjr/DragonPWR/blob/f87ee2bc5e20eca00be717658f8131fc6b2a5784/components/dp_portal/dp_meter_json.c)
are pinned; implementation governs when documentation differs.

Only IPv4 loopback is supported. There are no outbound device clients or real
credentials. Identity, heap and raw registers are synthetic; raw registers do
not encode measured engineering quantities. Energy remains null, compatibility
zeros are not native measurements, and output state is simulated controller
state rather than physical feedback. Mains, experimental, maintenance and
configuration mutations are deliberately refused. Faults model HTTP behavior,
not physical outages; freshness is selected rather than clock-derived. Presence-only
header protection is not meaningful LAN authentication or a host security boundary.
No firmware, downstream integration, electrical accuracy or hardware acceptance
follows from fixture qualification.

## Historical tooling and remaining work

The [historical scripts/check.sh](https://github.com/danielbrownjr/dragon-pwr-sim/blob/59b08b26581e3967d619514933924b6774c68e75/scripts/check.sh)
is preserved byte-for-byte in the exact R1 import. It uses B3D_TOOLING only to
reproduce the historical qualification. DPS-007 replaces the active script
with a repository-owned gate; see [QUALITY-GATE.md](QUALITY-GATE.md).
The shared tooling was not vendored or changed by repository adoption.

Historical [shared gate archive](https://drive.google.com/file/d/1vrj9mEUUIOKS6HFGrSFln0mW-4jgMwpk/view):
89,794 bytes; snapshot 5e3396caf698f165ad15228c49561a32280a20a0;
SHA-256 39acdeda59620178976f5121bba8fa8a1a0629884178cf17b97d70cc34ed5ab0.
At M0 completion F04 remained deferred: the lower-bound tooling dependencies
and pytest-asyncio warning persisted in the historical receipt. DPS-007 addresses
both in the active standalone environment without changing that receipt.

[DPS-007](https://github.com/danielbrownjr/dragon-pwr-sim/issues/7) owns the
repository-owned gate, reviewed lock and standalone CI. The original manifest
checks the exact root import, not the later README or gate replacements. No workflows, packaging,
publishing or runtime features are added by M0 adoption. Subsequent work requires
its own authorized scope. M0 completion is not permission to begin M1.
