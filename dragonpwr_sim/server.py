"""Bounded loopback HTTP simulator. No outbound network calls."""

from __future__ import annotations

import json
import socket
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Event, Lock, Thread
from urllib.parse import urlsplit

from dragonpwr_sim.device import SYNTHETIC_TOKEN, Device, RequestEvent

MAX_BODY = 127
MAX_TOKEN = 64
STALL_SECONDS = 1.5
ROUTES = frozenset(('/api/v2/info', '/api/v2/state', '/api/v2/command', '/update_ele_data',
                    '/set', '/api/v2/token', '/api/v2/restart', '/api/v2/boot-inactive',
                    '/api/v2/factory-reset', '/api/v2/experimental/power',
                    '/api/v2/experimental/gpio7', '/device-info', '/get_state'))


class SimulatorServer(ThreadingHTTPServer):
    daemon_threads = False
    block_on_close = True

    def __init__(self, device: Device, port: int = 0) -> None:
        self.device = device
        self.stop = Event()
        self._requests: set[socket.socket] = set()
        self._requests_lock = Lock()
        super().__init__(('127.0.0.1', port), Handler)

    def get_request(self) -> tuple[socket.socket, tuple[str, int]]:
        connection, address = super().get_request()
        with self._requests_lock:
            self._requests.add(connection)
        return connection, address

    def shutdown_request(self, request: socket.socket | tuple[bytes, socket.socket]) -> None:
        if not isinstance(request, socket.socket):
            raise TypeError("TCP simulator requires a socket")
        with self._requests_lock:
            self._requests.discard(request)
        super().shutdown_request(request)

    def interrupt_requests(self) -> None:
        """Wake active socket reads/writes after the accept loop stops."""
        with self._requests_lock:
            for connection in self._requests:
                with suppress(OSError):
                    connection.shutdown(socket.SHUT_RDWR)


class Handler(BaseHTTPRequestHandler):
    def setup(self) -> None:
        super().setup()
        self.connection.settimeout(2)

    def log_message(self, format: str, *args: object) -> None:
        # Never log raw paths, bodies, headers or exception details.
        return

    @property
    def device(self) -> Device:
        if not isinstance(self.server, SimulatorServer):
            raise RuntimeError("invalid simulator server")
        return self.server.device

    def route(self) -> str:
        path = urlsplit(self.path).path
        return path if path in ROUTES else 'other'

    def reply(self, status: int, payload: dict[str, object]) -> None:
        body = json.dumps(payload, allow_nan=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def error(self, status: int, reason: str) -> None:
        self.reply(status, {'error': reason})

    def do_GET(self) -> None:
        route = self.route()
        with self.device.lock:
            self.device.record(RequestEvent('GET', route))
            if not self.device.online:
                return
            if route == '/api/v2/info':
                self.reply(200, self.device.info())
            elif route == '/api/v2/state':
                self.reply(200, self.device.state())
            elif route == '/update_ele_data':
                self.reply(200, self.device.legacy())
            else:
                self.error(404, 'not found')

    def authorized(self) -> bool:
        for header in ('X-Dragon-Auth', 'X-DragonBreath-Auth'):
            token = self.headers.get(header)
            if token and len(token) <= MAX_TOKEN:
                return not self.device.require_token or token == SYNTHETIC_TOKEN
        return False

    def command_body(self) -> tuple[str, bool | None]:
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= MAX_BODY:
                return 'invalid', None
            payload = json.loads(self.rfile.read(length))
        except (ValueError, OSError, UnicodeError):
            return 'invalid', None
        if not isinstance(payload, dict):
            return 'invalid', None
        output = payload.get('output')
        label = output if isinstance(output, str) and output in ('usb1', 'mains') else 'unknown'
        on = payload.get('on')
        return label, on if isinstance(on, bool) else None

    def do_POST(self) -> None:
        route = self.route()
        with self.device.lock:
            if not self.device.online:
                self.device.record(RequestEvent('POST', route, outcome='offline'))
                return
            if route != '/api/v2/command':
                self.device.record(RequestEvent('POST', route, outcome='forbidden-route'))
                self.error(404, 'not found')
                return
            output, on = self.command_body()
            authorized = self.authorized()
            status, reason = self.device.command_result(output, on, authorized)
            self.device.record(RequestEvent('POST', route, output, on, authorized, reason))
            if status == HTTPStatus.OK:
                self.reply(status, self.device.state())
            elif status > 0:
                self.error(status, reason)
        if status == -1 and isinstance(self.server, SimulatorServer):
            # Bounded stall outside the device lock, so readback remains possible.
            self.server.stop.wait(STALL_SECONDS)



@contextmanager
def running_server(device: Device, port: int = 0) -> Iterator[SimulatorServer]:
    """Tests get an ephemeral port and deterministic shutdown."""
    server = SimulatorServer(device, port)
    worker = Thread(target=server.serve_forever, kwargs={'poll_interval': 0.02})
    worker.start()
    try:
        yield server
    finally:
        server.stop.set()
        server.shutdown()
        worker.join()
        server.interrupt_requests()
        server.server_close()
