# Fault and lifecycle contract

This is a synthetic loopback fixture, not a client recovery library or a
physical power controller. Set scenarios via the documented Python Device
interface while holding its lock. Do not hold that lock across a request
or while exiting running_server.

| Scenario | Wire observation | Independent readback |
| --- | --- | --- |
| offline | GET and POST close without a response | Once online, state can be read; offline POST did not apply |
| reboot | explicit fixture reboot while retaining device identity | boot_id changes; USB state is selected by caller |
| disagree | HTTP 200 with unchanged state | requested USB state is not established |
| disconnect | response lost after applying USB | new GET sees applied state |
| timeout | response stalls after applying USB | new GET remains available before stall completes |
| identity/state overrides | deliberately unrelated or malformed JSON objects | clear override explicitly; never interpret missing/malformed data as zero |
| V2 meter | JSON null | distinct from a fresh V1 numeric zero |

Do not automatically replay an ambiguous command. A new read of the native
state route can show the synthetic current state, not physical feedback or
a guarantee that no external actor changed it. A subsequent intended command
is a separate action. The tests demonstrate the fixture's behavior using
a small independent stdlib HTTP client, not actual downstream compatibility.

Inspect the request audit under the lock after the relevant sequence. Compare
the complete POST list with expected route, output, intent, authorization
and outcome. Offline attempts are recorded without parsing command intent.
Require dropped_events == 0 before claiming no unexpected POST. An actual
HTTP eviction test demonstrates that a previously recorded POST can vanish
from the bounded history. The audit is not durable or a security log.

## Teardown

running_server owns its accept loop, request sockets and request workers.
On exit it releases stalled responses, stops accepting, joins the serving
thread, interrupts active socket reads/writes and closes the listener while
joining the non-daemon request workers. Tests exercise repeated and concurrent
ephemeral listeners, exception exit, idle connections and a stalled command.
Regression tests require idle and stalled-command teardown within one second,
below the normal socket timeout and stall duration; this is a test threshold,
not a real-time service guarantee. Readback during a stall is also timed.
Ports need not be unique across sequential runs, only simultaneously live
listeners. Clients must close their own sockets. The fixture does not
guarantee cleanup after a process kill or arbitrary injected Python behavior.
If a request worker is waiting for the device lock, teardown blocks until
that lock is released. Exiting while the same caller holds the lock can
therefore deadlock indefinitely. Always release it before context exit.

The only listener address is IPv4 loopback 127.0.0.1. No outbound device client,
network fault simulation, physical outage, remote administration or real
credential storage is provided. Loopback is not an authentication or security
boundary against other host processes. Use an isolated workspace; never target
real devices or use real credentials. See [API-CONTRACT.md](API-CONTRACT.md)
for the native contract and [QUALITY-GATE.md](QUALITY-GATE.md) for test commands.
