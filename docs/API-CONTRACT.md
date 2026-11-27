# MVP native API and safety boundary

## Reference

The authoritative firmware revision is
[f87ee2bc5e20eca00be717658f8131fc6b2a5784](https://github.com/danielbrownjr/DragonPWR/tree/f87ee2bc5e20eca00be717658f8131fc6b2a5784).
DPS-005 inspected these pinned sources:

| Source | Git blob |
| --- | --- |
| [API.md](https://github.com/danielbrownjr/DragonPWR/blob/f87ee2bc5e20eca00be717658f8131fc6b2a5784/docs/API.md) | 7188e9a9bbe03fdcb73de091a46abcc980e5feff |
| [dp_portal.c](https://github.com/danielbrownjr/DragonPWR/blob/f87ee2bc5e20eca00be717658f8131fc6b2a5784/components/dp_portal/dp_portal.c) | 24d4d5df08bdb04d298fce313e24393783bb9a44 |
| [dp_meter_json.c](https://github.com/danielbrownjr/DragonPWR/blob/f87ee2bc5e20eca00be717658f8131fc6b2a5784/components/dp_portal/dp_meter_json.c) | 3fc4b03ff6f54eae54af5d4f3c0bcb415fae4d94 |

Source governs when documentation differs. These are behavioral references,
not imported dependencies. See [ADOPTION.md](ADOPTION.md) for prior evidence.
No new hardware observations or physical measurements are claimed.

## Fidelity matrix

| Surface | Source-derived expectation | Simulator boundary |
| --- | --- | --- |
| GET /api/v2/info | Public identity, capability array and UI descriptor | Matching shape; synthetic identity/version; optional inactive_slot omitted |
| GET /api/v2/state | Public identity, outputs, restore, meter, printer, heap | Matching shape; synthetic identity, heap and restore |
| V1 | power_switch, usb_switch, polling; boolean controller outputs | Advertises capabilities but only USB1 changes; mains always true |
| V2 | polling; null outputs, restore and meter | Matching nulls; fixed disabled/off software snapshot |
| V2-lab | experimental_power, polling | Advertises lab capability, never performs lab mutation |
| Meter | Nullable fields, signed power, reasons, raw only when fresh | Seven explicit synthetic modes; no calibration or sampling |
| POST /api/v2/command | Auth; string output and boolean on; state on success | V1 USB1 only; V2 USB1 returns 500; all valid mains commands 403 |
| GET /update_ele_data | Numeric compatibility zeros except auto_poweroff and countdown, which are strings; numeric V1 states, null V2 states | Read-only negative control; zeros are not measurements |
| POST /set | Stock mutation | Deliberately refused, 404 |
| Token, restart, inactive boot, factory reset | Authenticated maintenance | Deliberately refused, 404 |
| Experimental power and GPIO7 | Lab-only firmware commands | Deliberately refused, 404 |
| Logs, diagnostics, events, power page, shared provisioning/OTA | Other firmware surfaces | Unsupported |
| Unknown routes and wrong GET/POST method | Outside supported contract | JSON 404 for ordinary parsed paths; no mutation |

Only four method/path combinations are supported. Query strings do not
change the supported path. Other GET/POST paths return 404 when online.
Other methods use the standard HTTP server's unsupported-method behavior.
Malformed HTTP, transport errors, raw parser quirks and exact firmware
error wording are outside the native contract. Error responses have an
error string. No byte-for-byte protocol parity is promised.

## Auth and command rules

The source auth_header and authorize functions select the first retrieved
nonempty value fitting the 64-byte token limit, primary X-Dragon-Auth before
X-DragonBreath-Auth. Missing, empty or oversized primary permits fallback.
A qualifying incorrect primary does not. Presence-only accepts any qualifying
value, configured-token mode requires the synthetic fixture-token-not-a-secret.
Presence-only is not LAN authentication. No real token storage is modeled.

Normal online commands: missing or wrong auth returns 403; authorized invalid
body, unknown output or nonboolean on returns 400; valid mains returns 403
in all profiles; valid USB1 returns 200 with state for V1 and 500 for V2
and V2-lab. Body limit is 127 bytes. Firmware parser edge cases, token-store
failures and authentication timing are not emulated. Fault behavior is
qualified separately in DPS-006.

## Identity and telemetry

Info fields: product, display_name, version, firmware, device_id, boot_id,
capabilities, ui (schema, product, display_name). State fields: firmware,
device_id, boot_id, outputs (mains, usb1), restore, meter, printer, heap
(free, min_free, largest_block), plus pwr_control only for V2 profiles.
Identity agrees across both routes, printer is null, and reboot is an
explicit fixture operation, not an HTTP route. The firmware identity is
synthetic, independent of the package version.

| V1 mode | Status | Voltage | Current | Power | Frequency |
| --- | --- | --- | --- | --- | --- |
| partial | fresh | 118 | 0.15 | null | null |
| full | fresh | 118 | 0.15 | 12 | 60 |
| zero | fresh | 118 | 0 | 0 | 60 |
| negative | fresh | 118 | 0.15 | -12 | 60 |
| stale | stale | null | null | null | null |
| invalid | invalid | null | null | null | null |
| unavailable | unavailable | null | null | null | null |

Every V1 mode has energy null and reason not_implemented. Partial reasons
are power: parun_disabled and frequency: frequency_disabled. Nonfresh
modes have the matching status as reason for all four other quantities.
Fresh raw fields match the register names in dp_meter_json.c, but their
values are arbitrary integers, not correlated measurements. Freshness
is selected, not clock-derived. Zero differs from null and negative
active power is preserved. V2 meter is null, not a zero-filled object.
V2 pwr_control has enabled false, requested_state off, lab_gpio7_active
false and physical_ac_state null. Other firmware software model states
are not implemented by normal profiles. Explicit fixture overrides are
intentional malformed-payload injection outside these shape guarantees.

## Audit and safety

The listener binds only IPv4 loopback 127.0.0.1, ephemeral port by default.
No outbound device client, discovery, hardware interface, HTTP scenario
administration or credential persistence exists. Never use real tokens.

Parsed requests reaching GET/POST handlers are recorded with method,
allowlisted route or other, classified output, boolean/nullable on,
nullable authorization and fixed outcome. GET records observed even
when offline; POST can record offline, forbidden-route or command outcome.
Raw headers, queries, paths, bodies and arbitrary output strings are not
stored in the audit. Other methods and malformed HTTP before dispatch
are outside audit coverage. Arbitrary fixture overrides are not sanitized
by the audit mechanism. The deque holds 1024 events, incrementing
dropped_events on eviction. Inspect under the fixture lock after requests
finish; a nonzero dropped count invalidates complete-history assertions.

No controller state constitutes physical feedback. No electrical accuracy,
hardware acceptance, complete protocol parity, stock compatibility or
production switching is claimed. This is not a host security boundary.

## Verification

Existing tests remain intact. tests/test_mvp_contract.py adds literal
HTTP shape, telemetry, authorization, refusal and actual HTTP audit
eviction assertions, including representative refused mutations across both auth
tiers and header aliases. DPS005-01 corrects two legacy response literals to
match the pinned source. The original R1 import remains preserved in Git;
no other runtime behavior or firmware source changes.
