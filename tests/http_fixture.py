"""HTTP-level tests; no printer or actual power controller is contacted."""

from __future__ import annotations

import json
import unittest
from http.client import HTTPConnection

from dragonpwr_sim.device import Device
from dragonpwr_sim.server import running_server


class HttpFixture(unittest.TestCase):
    def setUp(self) -> None:
        self.device = Device()
        context = running_server(self.device)
        self.server = context.__enter__()
        self.addCleanup(context.__exit__, None, None, None)

    def request(self, method: str, route: str, body: bytes | None = None,
                headers: dict[str, str] | None = None, *, timeout: float = 1) -> tuple[int, dict]:
        connection = HTTPConnection('127.0.0.1', self.server.server_port, timeout=timeout)
        request_headers = {'Content-Type': 'application/json', **(headers or {})}
        try:
            connection.request(method, route, body=body, headers=request_headers)
            response = connection.getresponse()
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    def command(self, on: bool, token: str | None = 'web',
                output: str = 'usb1') -> tuple[int, dict]:
        headers = {} if token is None else {'X-Dragon-Auth': token}
        return self.request('POST', '/api/v2/command',
                            json.dumps({'output': output, 'on': on}).encode(), headers)

    def state(self) -> dict:
        status, snapshot = self.request('GET', '/api/v2/state')
        self.assertEqual(status, 200)
        return snapshot
