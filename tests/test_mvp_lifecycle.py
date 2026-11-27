"""Consumer-facing fault recovery and owned server teardown over real HTTP."""

import json
import socket
import threading
import time
import unittest
from http.client import HTTPConnection, RemoteDisconnected

from dragonpwr_sim.device import Device
from dragonpwr_sim.server import running_server
from tests.http_fixture import HttpFixture

COMMAND = "/api/v2/command"
STATE = "/api/v2/state"
INFO = "/api/v2/info"
LOOPBACK = "127.0.0.1"


class FaultTests(HttpFixture):
    def assert_posts(self, expected: list[tuple[str, str, bool | None, bool | None, str]]) -> None:
        with self.device.lock:
            self.assertEqual(self.device.dropped_events, 0)
            posts = [
                (event.route, event.output, event.on, event.authorized, event.outcome)
                for event in self.device.events if event.method == "POST"
            ]
        self.assertEqual(posts, expected)

    def test_disconnect_after_apply_without_replay(self) -> None:
        self.assertIs(self.state()["outputs"]["usb1"], False)
        with self.device.lock:
            self.device.command_mode = "disconnect"
        with self.assertRaises(RemoteDisconnected):
            self.command(True)
        self.assertIs(self.state()["outputs"]["usb1"], True)
        self.assert_posts([(COMMAND, "usb1", True, True, "response lost")])

    def test_timeout_after_apply_without_replay(self) -> None:
        with self.device.lock:
            self.device.command_mode = "timeout"
        started = time.monotonic()
        with self.assertRaises(TimeoutError):
            self.request("POST", COMMAND, b'{"output":"usb1","on":true}',
                         {"X-Dragon-Auth": "web"}, timeout=0.15)
        status, state = self.request("GET", STATE, timeout=0.75)
        self.assertLess(time.monotonic() - started, 1.0, "Readback exceeded stall window")
        self.assertEqual(status, 200)
        self.assertIs(state["outputs"]["usb1"], True)
        self.assert_posts([(COMMAND, "usb1", True, True, "response stalled")])

    def test_disagreement_readback_without_replay(self) -> None:
        with self.device.lock:
            self.device.command_mode = "disagree"
        status, reply = self.command(True)
        self.assertEqual(status, 200)
        self.assertIs(reply["outputs"]["usb1"], False)
        self.assertEqual(self.state(), reply)
        self.assert_posts([(COMMAND, "usb1", True, True, "state disagreement")])

    def test_offline_reboot_and_recovery(self) -> None:
        _, before = self.request("GET", INFO)
        with self.device.lock:
            self.device.online = False
        with self.assertRaises(RemoteDisconnected):
            self.request("GET", STATE)
        with self.assertRaises(RemoteDisconnected):
            self.command(True)
        with self.device.lock:
            self.assertFalse(self.device.usb_on)
            self.device.reboot(usb_on=False)
            self.device.online = True
        _, after = self.request("GET", INFO)
        self.assertEqual(after["device_id"], before["device_id"])
        self.assertNotEqual(after["boot_id"], before["boot_id"])
        state = self.state()
        self.assertEqual(state["boot_id"], after["boot_id"])
        self.assertIs(state["outputs"]["usb1"], False)
        self.assert_posts([(COMMAND, "none", None, None, "offline")])

    def test_recovery_requires_explicit_new_command(self) -> None:
        with self.device.lock:
            self.device.command_mode = "disconnect"
        with self.assertRaises(RemoteDisconnected):
            self.command(True)
        self.assertIs(self.state()["outputs"]["usb1"], True)
        with self.device.lock:
            self.device.command_mode = "normal"
        self.assertEqual(self.command(False)[0], 200)
        self.assertIs(self.state()["outputs"]["usb1"], False)
        self.assert_posts([
            (COMMAND, "usb1", True, True, "response lost"),
            (COMMAND, "usb1", False, True, "accepted"),
        ])

    def test_malformed_identity_and_state_are_not_zero(self) -> None:
        with self.device.lock:
            self.device.meter_mode = "zero"
        valid = self.state()["meter"]
        self.assertEqual(valid["status"], "fresh")
        self.assertEqual(valid["power"], 0)
        with self.device.lock:
            self.device.identity_override = {"product": "unrelated", "capabilities": None}
            self.device.state_override = {"meter": {"status": "future", "power": "invalid"}}
        self.assertEqual(self.request("GET", INFO), (
            200, {"product": "unrelated", "capabilities": None},
        ))
        self.assertEqual(self.state(), {"meter": {"status": "future", "power": "invalid"}})
        self.assert_posts([])

    def test_clear_overrides_and_unsupported_meter(self) -> None:
        with self.device.lock:
            self.device.profile = "v2"
            self.device.identity_override = {}
            self.device.state_override = {}
        self.assertEqual(self.request("GET", INFO), (200, {}))
        self.assertEqual(self.state(), {})
        with self.device.lock:
            self.device.identity_override = None
            self.device.state_override = None
        self.assertEqual(self.request("GET", INFO)[1]["capabilities"], ["polling"])
        self.assertIsNone(self.state()["meter"])
        self.assertEqual(self.state()["outputs"], {"mains": None, "usb1": None})
        self.assert_posts([])

    def test_eviction_invalidates_complete_history(self) -> None:
        self.assertEqual(self.command(True)[0], 200)
        for _ in range(1024):
            self.state()
        with self.device.lock:
            self.assertEqual(self.device.dropped_events, 1)
            self.assertEqual(len(self.device.events), 1024)
            self.assertFalse(any(event.method == "POST" for event in self.device.events))
        with self.assertRaises(AssertionError):
            self.assert_posts([])


class ServerLifecycleTests(unittest.TestCase):
    def assert_closed(self, port: int) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.settimeout(1)
            self.assertNotEqual(probe.connect_ex((LOOPBACK, port)), 0)

    def assert_no_workers(self, before: set[threading.Thread]) -> None:
        self.assertFalse(set(threading.enumerate()) - before)

    def read_state(self, port: int) -> dict:
        connection = HTTPConnection(LOOPBACK, port, timeout=1)
        try:
            connection.request("GET", STATE)
            response = connection.getresponse()
            self.assertEqual(response.status, 200)
            payload = json.loads(response.read())
            if not isinstance(payload, dict):
                raise AssertionError("Expected state object")
            return payload
        finally:
            connection.close()

    def test_repeated_and_concurrent_ephemeral_listeners(self) -> None:
        before = set(threading.enumerate())
        for _ in range(3):
            with running_server(Device()) as first, running_server(Device()) as second:
                self.assertEqual(first.server_address[0], LOOPBACK)
                self.assertEqual(second.server_address[0], LOOPBACK)
                ports = (first.server_port, second.server_port)
                self.assertNotEqual(*ports)
                for port in ports:
                    self.assertGreater(port, 0)
                    self.assertIs(self.read_state(port)["outputs"]["usb1"], False)
            for port in ports:
                self.assert_closed(port)
            self.assert_no_workers(before)

    def test_exception_exit_reaps_listener_and_workers(self) -> None:
        before = set(threading.enumerate())
        with self.assertRaisesRegex(RuntimeError, "intentional"):
            with running_server(Device()) as server:
                port = server.server_port
                self.read_state(port)
                raise RuntimeError("intentional")
        self.assert_closed(port)
        self.assert_no_workers(before)

    def wait_for_worker(self, before: set[threading.Thread]) -> None:
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            if set(threading.enumerate()) - before:
                return
            time.sleep(0.01)
        self.fail("Idle connection was not accepted")

    def test_shutdown_interrupts_idle_socket(self) -> None:
        before = set(threading.enumerate())
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as idle:
            idle.settimeout(1)
            with running_server(Device()) as server:
                port = server.server_port
                serving = set(threading.enumerate())
                idle.connect((LOOPBACK, port))
                self.wait_for_worker(serving)
                started = time.monotonic()
            self.assertLess(time.monotonic() - started, 1.0, "Idle teardown was not prompt")
            self.assertEqual(idle.recv(1), b"")
        self.assert_closed(port)
        self.assert_no_workers(before)

    def test_shutdown_reaps_stalled_command(self) -> None:
        before = set(threading.enumerate())
        with running_server(Device(command_mode="timeout")) as server:
            port = server.server_port
            connection = HTTPConnection(LOOPBACK, port, timeout=0.15)
            try:
                connection.request("POST", COMMAND, b'{"output":"usb1","on":true}',
                                   {"X-Dragon-Auth": "web"})
                with self.assertRaises(TimeoutError):
                    connection.getresponse()
                self.assertIs(self.read_state(port)["outputs"]["usb1"], True)
            finally:
                connection.close()
            started = time.monotonic()
        self.assertLess(time.monotonic() - started, 1.0, "Stall teardown was not prompt")
        self.assert_closed(port)
        self.assert_no_workers(before)
