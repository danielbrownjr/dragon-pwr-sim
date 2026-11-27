"""Header selection regressions derived from the pinned firmware implementation."""

from http.client import HTTPConnection

from dragonpwr_sim.device import SYNTHETIC_TOKEN
from tests.http_fixture import HttpFixture


class AuthFidelityTests(HttpFixture):
    def assert_header_case(self, headers: dict[str, str], expected: int) -> None:
        self.device.require_token = True
        connection = HTTPConnection('127.0.0.1', self.server.server_port, timeout=1)
        try:
            connection.request('POST', '/api/v2/command',
                               body=b'{"output":"usb1","on":true}', headers=headers)
            response = connection.getresponse()
            response.read()
            self.assertEqual(response.status, expected)
            self.assertIs(self.state()['outputs']['usb1'], expected == 200)
        finally:
            connection.close()

    def test_oversized_primary_valid_alternate(self) -> None:
        self.assert_header_case({'X-Dragon-Auth': 'x' * 65,
                                 'X-DragonBreath-Auth': SYNTHETIC_TOKEN}, 200)

    def test_oversized_primary_missing_alternate(self) -> None:
        self.assert_header_case({'X-Dragon-Auth': 'x' * 65}, 403)

    def test_wrong_primary_correct_alternate(self) -> None:
        self.assert_header_case({'X-Dragon-Auth': 'wrong',
                                 'X-DragonBreath-Auth': SYNTHETIC_TOKEN}, 403)

    def test_empty_primary_correct_alternate(self) -> None:
        self.assert_header_case({'X-Dragon-Auth': '',
                                 'X-DragonBreath-Auth': SYNTHETIC_TOKEN}, 200)

    def test_alternate_only(self) -> None:
        self.assert_header_case({'X-DragonBreath-Auth': SYNTHETIC_TOKEN}, 200)
