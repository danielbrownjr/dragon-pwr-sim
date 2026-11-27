# DragonPWR Simulator - repository guidance

## Scope and authority

- Repository: `danielbrownjr/dragon-pwr-sim`, GitHub ID `1474769048`.
- Standalone deterministic native HTTP API simulator. Bespok3D and other integrations are consumers, not governing projects. MVP is DPS-001 through DPS-008 only, targeting 0.1.0 on Python 3.11 with no runtime dependencies.
- Follow current General Standing Orders (Mem `d76eb745-6d8c-559c-ac68-07f6dce860a9`) and applicable General/Engineering Sara guidance. If unavailable, disclose the gap and follow the explicit task and this repository's rules. Do not import Bespok3D-specific governance.
- Inspect live state before editing; verify exact repository identity and private visibility for writes. Clone using `git@github.com:danielbrownjr/dragon-pwr-sim.git`. Preserve existing work and recovery paths. Scoped feature branches, commits, pushes and draft PRs follow the GSO. No merge, tag, release, public distribution, protected setting change, destructive operation or host configuration change without separate authority.
- The owner approved MIT for the original simulator code after ownership and notice inspection. LICENSE records the adopted terms. Third-party material needs its own verified provenance and compatible permission. R1 passed independent qualification and was accepted in DPS-002. No upstream plugin imports or changes to consumer or firmware repositories.
- The owner authorized initial main creation for DPS-003 only after DPS-001 and DPS-002 acceptance. That bootstrap exception does not extend to subsequent work: use normal GSO feature branches, independent review, exact-head CI where applicable, and separate merge authorization.

## Product invariants

- Only bind HTTP to IPv4 loopback `127.0.0.1`. Never connect to, discover, control or otherwise interact with actual printers or power controllers. No outbound device clients, network-accessible scenario administration or real device credentials. Use synthetic data and tokens only.
- Model native API behavior against firmware source at `f87ee2bc5e20eca00be717658f8131fc6b2a5784` (`docs/API.md`, `components/dp_portal/dp_portal.c`, `components/dp_portal/dp_meter_json.c`). Source and qualified observations override contradictory documentation. Label source-derived expectations separately from physical observations.
- Preserve capability distinctions, nullable quantities, signed active power, freshness and availability, and auth header precedence. Compatibility zeros are not measured data; output state is controller-reported. Refuse all mains, experimental and maintenance mutations even where real firmware allows them; document deliberate differences. Keep fault injection deterministic and request audit sanitized and bounded.

## Engineering and verification

- Use meaningful names, focused functions and clear state/HTTP/fixture separation. Rule Zero: no em or en dashes in authored text. No unsolicited AI attribution, session identifiers, or invented provenance.
- Establish the repository-owned quality gate during DPS-007: Python 3.11, Ruff, mypy, pytest, unittest, Shellcheck and Rule Zero. Pin development/build tools and CI actions; require the applicable checks and inspect exact-head CI logs, annotations and runtime warnings. Never treat a skipped check as passed.
- Test observable HTTP behavior with independent assertions, including auth selection, USB refusal, fault recovery, bounded audit and loopback safety. Independent review is read-only/report-only; one initial review and at most one focused re-review unless material blockers justify more. Record artifact hash or commit, actual commands, environment and limitations.
- The preserved scripts/check.sh uses the historical shared gate only to reproduce qualification. It is temporary qualification infrastructure, not the intended permanent dependency. Standalone gate and CI acceptance remain DPS-007; do not implement them during M0 adoption.
- Host simulator tests are not firmware, downstream integration, hardware or electrical acceptance. Stop after authorized work and evidence; keep post-MVP scope deferred. No automatic promotion.
