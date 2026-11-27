"""Exercise the installed CLI and import interface outside the source checkout."""

import contextlib
import importlib.metadata
import json
import selectors
import signal
import socket
import subprocess
import sys
from http import HTTPStatus
from http.client import HTTPConnection
from pathlib import Path
from urllib.parse import urlsplit

import dragonpwr_sim
from dragonpwr_sim.device import Device
from dragonpwr_sim.server import running_server

LOOPBACK = "127.0.0.1"
VERSION = "0.1.0.dev0"


def require(condition: bool, message: str) -> None:
    """Fail explicitly on an incorrect installed-package observation."""
    if not condition:
        raise RuntimeError(message)


def check_info(port: int) -> None:
    """Use an independent client to check a synthetic native response."""
    with contextlib.closing(HTTPConnection(LOOPBACK, port, timeout=3)) as connection:
        connection.request("GET", "/api/v2/info")
        response = connection.getresponse()
        require(response.status == HTTPStatus.OK, "Unexpected info status")
        payload = json.loads(response.read())
        require(isinstance(payload, dict) and payload.get("product") == "dragonpwr",
                "Unexpected product identity")


def check_closed(port: int) -> None:
    """Check the fixture-owned listener no longer accepts connections."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(1)
        require(probe.connect_ex((LOOPBACK, port)) != 0, "Listener remains open")


def cli_port(process: subprocess.Popen[str]) -> int:
    """Read the bounded CLI startup line and accept only IPv4 loopback."""
    if process.stdout is None:
        raise RuntimeError("CLI stdout unavailable")
    with selectors.DefaultSelector() as selector:
        selector.register(process.stdout, selectors.EVENT_READ)
        require(bool(selector.select(timeout=5)), "CLI startup timed out")
        line = process.stdout.readline().strip()
    prefix = "Synthetic DragonPWR listening at "
    require(line.startswith(prefix), f"Unexpected CLI startup: {line}")
    address = urlsplit(line.removeprefix(prefix))
    port = address.port
    if address.scheme != "http" or address.hostname != LOOPBACK or port is None or port <= 0:
        raise RuntimeError(f"Unexpected CLI address: {address.geturl()}")
    return port


def stop_cli(process: subprocess.Popen[str]) -> None:
    """Stop and reap only the subprocess owned by this smoke test."""
    if process.poll() is None:
        process.send_signal(signal.SIGINT)
    try:
        _, errors = process.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.communicate(timeout=5)
        raise
    require(process.returncode == 0, f"CLI exit {process.returncode}: {errors}")


def smoke_cli() -> None:
    """Exercise the public module command and graceful shutdown."""
    with subprocess.Popen(
        [sys.executable, "-I", "-m", "dragonpwr_sim", "--port", "0"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    ) as process:
        try:
            port = cli_port(process)
            check_info(port)
        finally:
            stop_cli(process)
    check_closed(port)
    print("Installed CLI loopback and cleanup passed", flush=True)


def main() -> None:
    """Verify that imports come from the new runtime environment."""
    origin = dragonpwr_sim.__file__
    require(
        origin is not None and Path(origin).resolve().is_relative_to(Path(sys.prefix).resolve()),
        "Package was not imported from the installed runtime environment",
    )
    distribution = importlib.metadata.distribution("dragonpwr-sim")
    require(distribution.version == VERSION, "Unexpected installed version")
    require(not distribution.requires, "Unexpected installed runtime dependencies")
    with running_server(Device()) as server:
        require(server.server_address[0] == LOOPBACK, "Unexpected fixture bind address")
        port = server.server_port
        check_info(port)
    check_closed(port)
    print("Installed imports, fixture loopback and cleanup passed", flush=True)
    smoke_cli()


if __name__ == "__main__":
    main()
