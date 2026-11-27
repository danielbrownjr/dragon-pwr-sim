"""USB-only authorization, refusal and sanitized request evidence."""

from dragonpwr_sim.device import SYNTHETIC_TOKEN, RequestEvent
from tests.http_fixture import HttpFixture


class UsbTests(HttpFixture):
    def test_usb_independent_of_meter(self) -> None:
        self.device.meter_mode = 'unavailable'
        for desired in (True, True, False, False):
            status, snapshot = self.command(desired)
            self.assertEqual(status, 200)
            self.assertIs(snapshot['outputs']['usb1'], desired)
            self.assertIs(snapshot['outputs']['mains'], True)
            self.assertIsNone(snapshot['meter']['voltage'])

    def test_presence_and_token_tiers(self) -> None:
        for token in (None, '', 'x' * 65):
            self.assertEqual(self.command(True, token)[0], 403)
        self.assertEqual(self.command(True, 'web')[0], 200)
        self.device.require_token = True
        for token in (None, 'web', 'wrong'):
            self.assertEqual(self.command(False, token)[0], 403)
            self.assertTrue(self.device.usb_on)
        self.assertEqual(self.command(False, SYNTHETIC_TOKEN)[0], 200)
        self.assertFalse(self.device.usb_on)

    def test_alias_header(self) -> None:
        self.device.require_token = True
        status, _ = self.request('POST', '/api/v2/command', b'{"output":"usb1","on":true}',
                                 {'X-DragonBreath-Auth': SYNTHETIC_TOKEN})
        self.assertEqual(status, 200)
        self.assertTrue(self.device.usb_on)

    def test_malformed_requests(self) -> None:
        for payload in (b'', b'[]', b'null', b'{', b'{"output":"usb1","on":1}',
                        b'{"output":"usb1","on":"true"}', b'{"output":[],"on":true}',
                        b'{"output":"usb1"}', b'x' * 128):
            with self.subTest(payload=payload):
                status, _ = self.request('POST', '/api/v2/command', payload,
                                         {'X-Dragon-Auth': 'web'})
                self.assertEqual(status, 400)
                self.assertFalse(self.device.usb_on)

    def test_mains_and_other_mutations_never_apply(self) -> None:
        self.assertEqual(self.command(False, output='mains')[0], 403)
        self.assertEqual(self.command(True, output='usb2')[0], 400)
        for route in ('/set', '/api/v2/token', '/api/v2/restart', '/api/v2/boot-inactive',
                      '/api/v2/factory-reset', '/api/v2/experimental/power', '/other'):
            self.assertEqual(self.request('POST', route, b'{}', {'X-Dragon-Auth': 'web'})[0], 404)
        self.assertTrue(self.state()['outputs']['mains'])
        self.assertFalse(self.device.usb_on)
        self.assertTrue(any(event.output == 'mains' for event in self.device.events))
        self.assertTrue(any(event.route == '/set' for event in self.device.events))

    def test_request_log_is_sanitized(self) -> None:
        self.device.require_token = True
        self.command(True, 'do-not-record-this')
        self.request('POST', '/unknown-secret?secret=hidden', b'{"token":"also-hidden"}',
                     {'X-Dragon-Auth': 'web'})
        self.request('GET', '/api/v2/info?token=not-recorded')
        logged = repr(self.device.events)
        for secret in ('do-not-record-this', 'unknown-secret', 'also-hidden', 'not-recorded'):
            self.assertNotIn(secret, logged)
        self.assertFalse(self.device.events[0].authorized)
        self.assertEqual(self.device.events[1].route, 'other')
        self.assertEqual(self.device.events[2].route, '/api/v2/info')

    def test_request_log_overflow_is_explicit(self) -> None:
        with self.device.lock:
            for _ in range(1025):
                self.device.record(RequestEvent('GET', '/api/v2/state'))
        self.assertEqual(len(self.device.events), 1024)
        self.assertEqual(self.device.dropped_events, 1)
