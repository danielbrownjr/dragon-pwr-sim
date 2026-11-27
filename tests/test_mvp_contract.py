"""Literal HTTP contract assertions independent of fixture generators."""

from dragonpwr_sim.fixtures import MeterMode, Profile
from tests.http_fixture import HttpFixture

PROFILES: tuple[Profile, ...] = ("v1", "v2", "v2-lab")
TOKEN = "fixture-token-not-a-secret"
INFO_KEYS = {
    "product", "display_name", "version", "firmware", "device_id", "boot_id",
    "capabilities", "ui",
}
STATE_KEYS = {
    "firmware", "device_id", "boot_id", "outputs", "restore", "meter", "printer", "heap",
}
RAW_KEYS = {
    "syscon", "emucon", "hfconst", "emucon2", "voltage", "current", "power",
    "voltage_coef", "current_coef", "power_coef", "frequency",
}
LEGACY_KEYS = {
    "countdown_state", "auto_poweroff", "countdown", "voltage", "current", "power",
    "ele", "power_state", "usb_state",
}
DENIED = (
    "/set", "/api/v2/token", "/api/v2/restart", "/api/v2/boot-inactive",
    "/api/v2/factory-reset?confirm=factory-reset", "/api/v2/experimental/power",
    "/api/v2/experimental/gpio7", "/api/v2/settings", "/api/v2/ota",
    "/api/v2/logs", "/api/v2/diag/http", "/api/v2/events", "/power",
    "/device-info", "/get_state", "/unknown",
)


class MvpContractTests(HttpFixture):
    def test_identity_shapes(self) -> None:
        capabilities = {
            "v1": ["power_switch", "usb_switch", "polling"],
            "v2": ["polling"], "v2-lab": ["experimental_power", "polling"],
        }
        for profile in PROFILES:
            with self.subTest(profile=profile):
                self.device.profile = profile
                self.device.require_token = True
                status, info = self.request("GET", "/api/v2/info")
                state = self.state()
                self.assertEqual(status, 200)
                self.assertEqual(set(info), INFO_KEYS)
                keys = STATE_KEYS if profile == "v1" else STATE_KEYS | {"pwr_control"}
                self.assertEqual(set(state), keys)
                self.assertEqual(info["capabilities"], capabilities[profile])
                self.assertEqual(info["ui"], {
                    "schema": 1, "product": "dragonpwr", "display_name": "DragonPWR",
                })
                self.assert_identity(info, state)

    def assert_identity(self, info: dict, state: dict) -> None:
        for field in ("firmware", "device_id", "boot_id"):
            self.assertEqual(info[field], state[field])
            self.assertIsInstance(info[field], str)
        self.assertEqual(info["version"], info["firmware"])
        self.assertEqual(info["product"], "dragonpwr")
        self.assertEqual(info["display_name"], "DragonPWR")
        self.assertIsNone(state["printer"])
        self.assertEqual(set(state["heap"]), {"free", "min_free", "largest_block"})

    def test_output_shapes(self) -> None:
        for profile in PROFILES:
            with self.subTest(profile=profile):
                self.device.profile = profile
                state = self.state()
                if profile == "v1":
                    self.assertEqual(state["outputs"], {"mains": True, "usb1": False})
                    self.assertEqual(state["restore"], "off")
                    self.assertIsInstance(state["meter"], dict)
                else:
                    self.assertEqual(state["outputs"], {"mains": None, "usb1": None})
                    self.assertIsNone(state["restore"])
                    self.assertIsNone(state["meter"])
                    self.assertEqual(state["pwr_control"], {
                        "enabled": False, "requested_state": "off",
                        "lab_gpio7_active": False, "physical_ac_state": None,
                    })

    def assert_meter(self, mode: MeterMode, status: str, values: tuple[float | None, ...],
                     reasons: dict[str, str]) -> None:
        self.device.meter_mode = mode
        meter = self.state()["meter"]
        expected: dict[str, object] = dict(
            zip(("voltage", "current", "power", "frequency"), values, strict=True)
        )
        expected.update(status=status, energy=None)
        expected["reasons"] = {**reasons, "energy": "not_implemented"}
        if status == "fresh":
            raw = meter.pop("raw")
            self.assertEqual(set(raw), RAW_KEYS)
            for value in raw.values():
                self.assertIs(type(value), int)
                self.assertGreaterEqual(value, 0)
        self.assertEqual(meter, expected)

    def test_fresh_meter_matrix(self) -> None:
        self.assert_meter("partial", "fresh", (118, 0.15, None, None),
                          {"power": "parun_disabled", "frequency": "frequency_disabled"})
        self.assert_meter("full", "fresh", (118, 0.15, 12, 60), {})
        self.assert_meter("zero", "fresh", (118, 0, 0, 60), {})
        self.assert_meter("negative", "fresh", (118, 0.15, -12, 60), {})

    def test_nonfresh_meter_matrix(self) -> None:
        modes: tuple[MeterMode, ...] = ("stale", "invalid", "unavailable")
        for mode in modes:
            with self.subTest(mode=mode):
                reasons: dict[str, str] = dict.fromkeys(
                    ("voltage", "current", "power", "frequency"), mode
                )
                self.assert_meter(mode, mode, (None, None, None, None), reasons)

    def test_legacy_zero_trap(self) -> None:
        for profile in PROFILES:
            with self.subTest(profile=profile):
                self.device.profile = profile
                self.device.meter_mode = "negative"
                self.device.usb_on = True
                status, legacy = self.request("GET", "/update_ele_data")
                self.assertEqual(status, 200)
                self.assertEqual(set(legacy), LEGACY_KEYS)
                for field in ("countdown_state", "voltage", "current", "power", "ele"):
                    self.assertIs(type(legacy[field]), int)
                    self.assertEqual(legacy[field], 0)
                for field in ("auto_poweroff", "countdown"):
                    self.assertIs(type(legacy[field]), str)
                    self.assertEqual(legacy[field], "0")
                expected = 1 if profile == "v1" else None
                self.assertEqual(legacy["power_state"], expected)
                self.assertEqual(legacy["usb_state"], expected)

    def test_header_priority_matrix(self) -> None:
        cases: tuple[tuple[dict[str, str], int], ...] = (
            ({"X-Dragon-Auth": "x" * 64, "X-DragonBreath-Auth": TOKEN}, 403),
            ({"X-Dragon-Auth": "x" * 65, "X-DragonBreath-Auth": TOKEN}, 200),
            ({"X-Dragon-Auth": TOKEN, "X-DragonBreath-Auth": "wrong"}, 200),
            ({"X-Dragon-Auth": "", "X-DragonBreath-Auth": TOKEN}, 200),
            ({"X-DragonBreath-Auth": "x" * 65}, 403),
            ({}, 403),
        )
        self.device.require_token = True
        for headers, expected in cases:
            with self.subTest(headers=headers):
                self.device.usb_on = False
                status, _ = self.request("POST", "/api/v2/command",
                                         b'{"output":"usb1","on":true}', headers)
                self.assertEqual(status, expected)
                self.assertIs(self.state()["outputs"]["usb1"], expected == 200)

    def test_presence_header_boundary(self) -> None:
        for length, expected in ((0, 403), (1, 200), (64, 200), (65, 403)):
            with self.subTest(length=length):
                self.device.usb_on = False
                self.assertEqual(self.command(True, "x" * length)[0], expected)
                self.assertIs(self.state()["outputs"]["usb1"], expected == 200)

    def test_usb_success_and_mains_refusal(self) -> None:
        for profile in PROFILES:
            with self.subTest(profile=profile):
                self.device.profile = profile
                self.device.usb_on = False
                before = self.state()
                for on in (False, True):
                    self.assertEqual(self.command(on, output="mains")[0], 403)
                    self.assertEqual(self.state(), before)
                status, response = self.command(True)
                self.assertEqual(status, 200 if profile == "v1" else 500)
                if profile == "v1":
                    self.assertEqual(response, self.state())
                    self.assertIs(response["outputs"]["usb1"], True)
                    self.assertIs(response["outputs"]["mains"], True)
                else:
                    self.assertEqual(self.state(), before)

    def assert_refused_routes(self, profile: Profile) -> None:
        self.device.profile = profile
        before = self.state()
        headers = {"X-Dragon-Auth": TOKEN, "X-Dragon-Lab-Confirm": "synthetic"}
        for route in DENIED + ("/api/v2/info", "/api/v2/state", "/update_ele_data"):
            with self.subTest(profile=profile, route=route, method="POST"):
                self.assertEqual(self.request("POST", route, b'{"on":true}', headers)[0], 404)
                self.assertEqual(self.state(), before)
        for route in DENIED + ("/api/v2/command",):
            with self.subTest(profile=profile, route=route, method="GET"):
                self.assertEqual(self.request("GET", route)[0], 404)
                self.assertEqual(self.state(), before)

    def test_forbidden_routes_and_wrong_methods(self) -> None:
        self.device.require_token = True
        for profile in PROFILES:
            self.assert_refused_routes(profile)

    def assert_representative_refusals(self, headers: dict[str, str]) -> None:
        requests = (
            ("/set", b"power=0&usb=1"),
            ("/api/v2/token", b'{"token":"synthetic-new-token"}'),
            ("/api/v2/restart", b'{}'),
            ("/api/v2/boot-inactive", b'{}'),
            ("/api/v2/factory-reset?confirm=factory-reset", b'{}'),
            ("/api/v2/experimental/power", b'{"on":true,"duration_ms":1000}'),
            ("/api/v2/experimental/gpio7", b'{"level":1,"duration_ms":250}'),
        )
        before = self.state()
        for route, body in requests:
            with self.subTest(profile=self.device.profile, route=route, headers=headers):
                content_type = (
                    "application/x-www-form-urlencoded" if route == "/set" else "application/json"
                )
                request_headers = {**headers, "Content-Type": content_type}
                request_headers["X-Dragon-Lab-Confirm"] = "GPIO7-HUMAN-MONITORED"
                status, _ = self.request("POST", route, body, request_headers)
                self.assertEqual(status, 404)
                self.assertEqual(self.state(), before)
                self.assertFalse(self.device.usb_on)

    def test_representative_mutation_refusals(self) -> None:
        for profile in PROFILES:
            self.device.profile = profile
            for require_token in (False, True):
                self.device.require_token = require_token
                token = TOKEN if require_token else "web"
                for header in ("X-Dragon-Auth", "X-DragonBreath-Auth"):
                    self.assert_representative_refusals({header: token})

    def test_http_audit_sanitization(self) -> None:
        self.device.require_token = True
        self.request("POST", "/api/v2/command?synthetic-query", b'{"output":"synthetic-output"}',
                     {"X-Dragon-Auth": "synthetic-auth"})
        self.request("POST", "/synthetic-path", b'{"token":"synthetic-body"}')
        self.request("GET", "/api/v2/info?synthetic-query")
        events = list(self.device.events)
        self.assertEqual([event.route for event in events],
                         ["/api/v2/command", "other", "/api/v2/info"])
        self.assertEqual(events[0].output, "unknown")
        self.assertIs(events[0].authorized, False)
        for value in ("synthetic-query", "synthetic-output", "synthetic-auth",
                      "synthetic-path", "synthetic-body"):
            self.assertNotIn(value, repr(events))

    def test_http_audit_eviction(self) -> None:
        self.request("GET", "/api/v2/info")
        self.request("GET", "/unknown")
        for _ in range(1023):
            self.request("GET", "/api/v2/state")
        self.assertEqual(len(self.device.events), 1024)
        self.assertEqual(self.device.dropped_events, 1)
        self.assertEqual(self.device.events[0].route, "other")
