# DragonPWR loopback simulator

Standalone deterministic fixture for testing the native DragonPWR HTTP API.
Integration authors can use the CLI or import the fixture into their own tests.
Bespok3D Panda PWR is one prospective consumer. This project owns its architecture
and MVP scope independently. It is not a plugin package, firmware emulator or
deployable power controller. Python 3.11 is the supported baseline, with no
third-party runtime packages.

## Install locally

The package metadata identifies the development candidate as `0.1.0.dev0`;
this is not a published release. Python 3.11 is the qualified baseline.
Build from a checkout using the locked development environment described in
[docs/QUALITY-GATE.md](docs/QUALITY-GATE.md):

```sh
python -m build --no-isolation
```

In a separate fresh Python 3.11 environment, install the resulting local wheel
from its actual absolute path, without resolving dependencies:

```sh
python3.11 -m venv /tmp/dragonpwr-runtime
source /tmp/dragonpwr-runtime/bin/activate
python -m pip install --no-index --no-deps /path/to/dist/dragonpwr_sim-0.1.0.dev0-py3-none-any.whl
cd /tmp/dragonpwr-runtime
python -I -m dragonpwr_sim --port 0
```

Run outside the source checkout; isolated mode also prevents source-path
shadowing of the installed package. Use the actual checkout path in the install command. The CLI prints its assigned
IPv4 loopback address; Ctrl-C releases the listener. The package has no runtime
dependencies. Package version and synthetic firmware version are independent.
See [docs/PACKAGING.md](docs/PACKAGING.md) for build and verification details.

## Run locally

From this directory, with Python 3.11 installed:

```sh
python3.11 -m dragonpwr_sim --profile v1 --meter partial --port 18098
```

The server only binds to `127.0.0.1`; Ctrl-C stops it. Use port 0 (the default)
for an ephemeral port. For a synthetic configured-token scenario add
`--require-token`; the only accepted token is the deliberately fake
`fixture-token-not-a-secret`. Never use a real device token with this fixture.

```sh
python3.11 -m unittest discover -s tests -v
```

## Scenarios

| Setting | Synthetic behavior |
| --- | --- |
| `v1` | Advertises power_switch, usb_switch, polling; only simulated USB1 commands allowed |
| `v2` | Polling only, null meter and outputs, ordinary switching rejected |
| `v2-lab` | Experimental capability present; no experimental control route permitted |
| `partial` | Fresh voltage/current, null power/frequency/energy and explicit reasons |
| `full` | Fresh voltage/current/power/frequency, energy still null |
| `zero` | Fresh zero current and power, not null |
| `negative` | Fresh signed negative power |
| `stale`, `invalid`, `unavailable` | Null meter quantities and reasons, USB state independent |

`GET /api/v2/info` and `GET /api/v2/state` do not require authentication.
`POST /api/v2/command` requires a nonempty authorization header when no token
is configured, or an exact match to the fake token when configured. The
firmware's alternate `X-DragonBreath-Auth` header is also accepted. Header
selection prefers the first nonempty value that fits the 64-byte token
limit, primary first. An oversized primary falls back to the alternate; a
valid-length but incorrect primary does not. The command accepts a JSON boolean `on`, never a numeric or string substitute.
The simulator deliberately refuses all mains commands and other mutation
routes, recording attempts instead of modeling their effects. It models V2
ordinary USB rejection as HTTP 500, consistent with the portal error path.
`GET /update_ele_data` returns compatibility zeros as a negative control.
`auto_poweroff` and `countdown` are JSON strings `"0"`; meter placeholders
are numeric zeros, not native measurements.

## Embed in a test

```python
from dragonpwr_sim.device import Device
from dragonpwr_sim.server import running_server

fixture = Device(require_token=True)
with running_server(fixture) as server:
    address = f"127.0.0.1:{server.server_port}"
    # Point the client under test at address, never a real device.
    with fixture.lock:
        fixture.meter_mode = "negative"
        fixture.command_mode = "disagree"
    # Exercise the client, then inspect sanitized request events.
    with fixture.lock:
        assert fixture.dropped_events == 0
        assert not any(event.output == "mains" for event in fixture.events)
        assert not any(event.method == "POST" and event.route != "/api/v2/command"
                       for event in fixture.events)
```

The context manager uses an ephemeral loopback port by default and shuts down
the listener when the block exits, including on exceptions. The fixture can be
changed directly by the test process under `fixture.lock`.
There is no remote scenario administration endpoint. `online=False` closes
requests without returning a response; restore `online=True` for recovery.
`reboot(usb_on=False)` advances the boot identifier while retaining device
identity; the caller selects the synthetic post-reboot USB state.
`command_mode='disagree'` leaves the existing state unchanged despite HTTP 200;
`disconnect` applies the simulated command and then loses the response;
`timeout` applies it and stalls the response for up to 1.5 seconds. Use a
shorter client timeout to exercise this case. The independent state route
remains readable. `identity_override` and `state_override` permit deliberately
malformed or unrelated JSON objects. All requests on GET/POST are recorded
using allowlisted route labels, output classification and authorization outcome,
not raw URLs, arbitrary output strings, bodies, or tokens. The bounded log
holds 1024 events; a nonzero `dropped_events` invalidates a complete-request
negative assertion. Inspect it only after the relevant request sequence ends.
Do not automatically replay an ambiguous command. See [fault and lifecycle
contract](docs/LIFECYCLE.md) for readback, audit and teardown guarantees and
limitations. Release the fixture lock before making HTTP requests or exiting
the context. Teardown waits for request workers; holding the lock while a
worker needs it can deadlock indefinitely.

## Source and fidelity boundaries

See [the MVP API contract and fidelity matrix](docs/API-CONTRACT.md) for
pinned source references, supported wire behavior and deliberate refusals.

Reference: [DragonPWR API at f87ee2bc](https://github.com/danielbrownjr/DragonPWR/blob/f87ee2bc5e20eca00be717658f8131fc6b2a5784/docs/API.md),
with `components/dp_portal/dp_portal.c` and `dp_meter_json.c` at the same revision.
Payload values, identities, raw registers and heap statistics are synthetic,
not measured or calibrated. Raw values are shape fixtures, not correlated
meter samples. The optional inactive-slot object is omitted. Staleness is
selected explicitly, not derived from elapsed time. Transport interruption is
simulated at HTTP connection level, not a physical outage. Status codes and
validation are modeled for integration, not byte-for-byte firmware parity.
The fixture intentionally does not implement maintenance, configuration,
stock mutation or actual mains/experimental switching. It has no outbound
HTTP client or device interface. It is not a security boundary against other
processes running on the same host; run in an isolated test workspace.

## Qualification and project status

The exact R1 archive passed independent CPython 3.11 qualification and was
accepted in [DPS-002](https://github.com/danielbrownjr/dragon-pwr-sim/issues/2).
[Source adoption and qualification provenance](docs/ADOPTION.md) records the
exact import commit, archive/member hashes, independent PASS report, original
FAIL report, pinned firmware contract and deliberate fidelity limits.
[VERIFICATION.md](VERIFICATION.md) is the preserved historical R1 remediation
receipt; its PARTIAL status predates the later independent PASS report.

The original code is licensed under [MIT](LICENSE). Repository guidance is in
[AGENTS.md](AGENTS.md). M0 establishes the source foundation; MVP v0.1.0
acceptance still requires the M1 work tracked by DPS-004 through DPS-008.
No release or downstream plugin compatibility is claimed.

The standalone gate is documented in [docs/QUALITY-GATE.md](docs/QUALITY-GATE.md).
The historical gate remains available in the exact R1 import commit for
reproducing the original qualification only. The active gate uses a repository
owned dependency lock and does not require external shared tooling.
Future consumer integrations are separate authorized work.
