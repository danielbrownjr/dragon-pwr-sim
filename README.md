# DragonPWR loopback simulator

Standalone deterministic fixture for testing the native DragonPWR HTTP API.
Integration authors can use the CLI or import the fixture into their own tests.
Bespok3D Panda PWR is one prospective consumer. This project owns its architecture
and MVP scope independently. It is not a plugin package, firmware emulator or
deployable power controller. Python 3.11 is the supported baseline, with no
third-party runtime packages.

## Install locally

The package metadata identifies the MVP acceptance candidate as `0.1.0`;
this is not a published release. Python 3.11 is the qualified baseline.
Build from a checkout using the locked development environment described in
[docs/QUALITY-GATE.md](docs/QUALITY-GATE.md):

```sh
python -m build --no-isolation
```

In a separate fresh Python 3.11 environment, install the resulting local wheel
from its actual absolute path, without resolving dependencies:

```sh
runtime_dir="$(mktemp -d)"
python3.11 -m venv "$runtime_dir/venv"
source "$runtime_dir/venv/bin/activate"
python -m pip install --no-index --no-deps /path/to/dist/dragonpwr_sim-0.1.0-py3-none-any.whl
cd "$runtime_dir"
python -I -m dragonpwr_sim --port 0
```

Run outside the source checkout; isolated mode also prevents source-path
shadowing of the installed package. Use the actual checkout path in the install
command. The CLI prints its assigned IPv4 loopback address; Ctrl-C releases
the listener. Do not substitute a real device address. The package has no runtime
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

Save the following example as quickstart.py outside the source checkout and
run it in the installed runtime environment with `python -I quickstart.py`.
It uses only the standard library and the simulator, obtains a real ephemeral
loopback port, issues exactly two synthetic USB commands, and verifies state
and audit evidence without replay. Run with assertions enabled (no -O).

<!-- quickstart:begin -->
```python
import json
from contextlib import closing
from http.client import HTTPConnection, RemoteDisconnected

from dragonpwr_sim.device import Device
from dragonpwr_sim.server import running_server

fixture = Device(require_token=True, meter_mode="zero")


def request(port, method, path, payload=None):
    headers = {
        "Content-Type": "application/json",
        "X-Dragon-Auth": "fixture-token-not-a-secret",
    }
    body = None if payload is None else json.dumps(payload).encode()
    with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as conn:
        conn.request(method, path, body=body, headers=headers)
        response = conn.getresponse()
        assert response.status == 200, response.status
        return json.loads(response.read())


with running_server(fixture) as server:
    port = server.server_port
    info = request(port, "GET", "/api/v2/info")
    assert info["product"] == "dragonpwr"
    initial = request(port, "GET", "/api/v2/state")
    assert initial["outputs"]["usb1"] is False
    assert initial["meter"]["status"] == "fresh"
    assert initial["meter"]["power"] == 0

    command = "/api/v2/command"
    reply = request(port, "POST", command, {"output": "usb1", "on": True})
    assert reply["outputs"]["usb1"] is True
    assert request(port, "GET", "/api/v2/state")["outputs"]["usb1"] is True

    # Simulate an applied command whose response is lost.
    with fixture.lock:
        fixture.command_mode = "disconnect"
    try:
        request(port, "POST", command, {"output": "usb1", "on": False})
    except RemoteDisconnected:
        pass
    else:
        raise AssertionError("Expected synthetic response loss")

    # Read back independently; never replay the ambiguous command.
    assert request(port, "GET", "/api/v2/state")["outputs"]["usb1"] is False

    with fixture.lock:
        assert fixture.dropped_events == 0
        posts = [
            (e.route, e.output, e.on, e.authorized, e.outcome)
            for e in fixture.events if e.method == "POST"
        ]
        assert posts == [
            (command, "usb1", True, True, "accepted"),
            (command, "usb1", False, True, "response lost"),
        ]

print("Consumer quickstart passed")
```
<!-- quickstart:end -->

Expected output: `Consumer quickstart passed`. No physical device, firmware
checkout or private downstream plugin source is required.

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
[AGENTS.md](AGENTS.md). M0 and DPS-004 through DPS-007 establish the accepted MVP foundation.
The DPS-008 acceptance decision and verification evidence are recorded in
[issue #8](https://github.com/danielbrownjr/dragon-pwr-sim/issues/8).
No release or downstream plugin compatibility is claimed. See the
[MVP acceptance record](docs/MVP-ACCEPTANCE.md) for the prerequisite evidence,
remaining approval gates and known limitations.

The standalone gate is documented in [docs/QUALITY-GATE.md](docs/QUALITY-GATE.md).
The historical gate remains available in the exact R1 import commit for
reproducing the original qualification only. The active gate uses a repository
owned dependency lock and does not require external shared tooling.
Future consumer integrations are separate authorized work.
