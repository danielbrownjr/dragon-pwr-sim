"""Synthetic outages, reboots and ambiguous command outcomes."""

from http.client import RemoteDisconnected

from tests.http_fixture import HttpFixture


class RecoveryTests(HttpFixture):
    def test_outage_and_reboot(self) -> None:
        before = self.state()
        self.device.online = False
        with self.assertRaises(RemoteDisconnected):
            self.state()
        with self.assertRaises(RemoteDisconnected):
            self.command(True)
        self.assertFalse(self.device.usb_on)
        self.device.reboot(usb_on=True)
        self.device.online = True
        after = self.state()
        self.assertEqual(before['device_id'], after['device_id'])
        self.assertNotEqual(before['boot_id'], after['boot_id'])
        self.assertTrue(after['outputs']['usb1'])

    def test_disagreement_and_response_loss(self) -> None:
        self.device.command_mode = 'disagree'
        status, snapshot = self.command(True)
        self.assertEqual(status, 200)
        self.assertFalse(snapshot['outputs']['usb1'])
        self.device.command_mode = 'disconnect'
        with self.assertRaises(RemoteDisconnected):
            self.command(True)
        self.assertTrue(self.state()['outputs']['usb1'])

    def test_timeout_can_follow_applied_command(self) -> None:
        self.device.command_mode = 'timeout'
        with self.assertRaises(TimeoutError):
            self.request('POST', '/api/v2/command', b'{"output":"usb1","on":true}',
                         {'X-Dragon-Auth': 'web'}, timeout=0.1)
        self.assertTrue(self.state()['outputs']['usb1'])
        self.assertEqual(self.device.events[0].outcome, 'response stalled')
