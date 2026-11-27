"""Native identities and meter states over loopback."""

from dragonpwr_sim.fixtures import MODES, Profile
from tests.http_fixture import HttpFixture


class ContractTests(HttpFixture):
    def test_identity_v1(self) -> None:
        status, info = self.request('GET', '/api/v2/info')
        self.assertEqual(status, 200)
        self.assertEqual(info['product'], 'dragonpwr')
        self.assertEqual(info['version'], info['firmware'])
        self.assertEqual(info['capabilities'], ['power_switch', 'usb_switch', 'polling'])
        self.assertEqual(info['ui']['schema'], 1)
        self.assertEqual(info['boot_id'], self.state()['boot_id'])

    def test_v2_and_lab_profiles(self) -> None:
        profiles: tuple[tuple[Profile, list[str]], ...] = (
            ('v2', ['polling']), ('v2-lab', ['experimental_power', 'polling']),
        )
        for profile, expected in profiles:
            with self.subTest(profile=profile), self.device.lock:
                self.device.profile = profile
            _, info = self.request('GET', '/api/v2/info')
            self.assertEqual(info['capabilities'], expected)
            snapshot = self.state()
            self.assertIsNone(snapshot['meter'])
            self.assertEqual(snapshot['outputs'], {'mains': None, 'usb1': None})
            self.assertIsNone(snapshot['pwr_control']['physical_ac_state'])
            self.assertEqual(self.command(True)[0], 500)
            self.assertFalse(self.device.usb_on)

    def test_partial_and_legacy_trap(self) -> None:
        meter = self.state()['meter']
        self.assertEqual(meter['voltage'], 118.0)
        self.assertEqual(meter['current'], 0.15)
        self.assertIsNone(meter['power'])
        self.assertIsNone(meter['frequency'])
        self.assertEqual(meter['reasons']['power'], 'parun_disabled')
        self.assertEqual(self.request('GET', '/update_ele_data')[1]['voltage'], 0)
        self.assertEqual(self.request('GET', '/device-info')[0], 404)

    def test_all_meter_scenarios(self) -> None:
        for mode in MODES:
            with self.subTest(mode=mode):
                self.device.meter_mode = mode
                meter = self.state()['meter']
                self.assertIsNone(meter['energy'])
                self.assertEqual(meter['reasons']['energy'], 'not_implemented')
                if mode in ('stale', 'invalid', 'unavailable'):
                    self.assertEqual(meter['status'], mode)
                    self.assertNotIn('raw', meter)
                    for field in ('voltage', 'current', 'power', 'frequency'):
                        self.assertIsNone(meter[field])
                        self.assertEqual(meter['reasons'][field], mode)
                else:
                    self.assertEqual(meter['status'], 'fresh')
                    self.assertIn('raw', meter)
                if mode == 'zero':
                    self.assertEqual(meter['current'], 0)
                    self.assertEqual(meter['power'], 0)
                if mode == 'negative':
                    self.assertLess(meter['power'], 0)

    def test_malformed_identity_and_measurement_injection(self) -> None:
        self.device.identity_override = {'product': 'unrelated', 'capabilities': None}
        self.assertEqual(self.request('GET', '/api/v2/info')[1]['product'], 'unrelated')
        self.device.state_override = {'meter': {'status': 'future-status', 'voltage': 'oops'}}
        self.assertEqual(self.state()['meter']['voltage'], 'oops')

    def test_loopback_binding(self) -> None:
        self.assertEqual(self.server.server_address[0], '127.0.0.1')
        self.assertGreater(self.server.server_port, 0)
