"""In-memory scenario state; no hardware, outbound transport or credential capture."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from threading import RLock
from typing import Literal

from dragonpwr_sim.fixtures import MeterMode, Profile, capabilities, meter_fixture

CommandMode = Literal['normal', 'disagree', 'disconnect', 'timeout']
VERSION = '0.0.1-synthetic'
SYNTHETIC_TOKEN = 'fixture-token-not-a-secret'


@dataclass(frozen=True)
class RequestEvent:
    method: str
    route: str
    output: str = 'none'
    on: bool | None = None
    authorized: bool | None = None
    outcome: str = 'observed'


@dataclass
class Device:
    profile: Profile = 'v1'
    meter_mode: MeterMode = 'partial'
    require_token: bool = False
    online: bool = True
    usb_on: bool = False
    command_mode: CommandMode = 'normal'
    boot_number: int = 1
    identity_override: dict[str, object] | None = None
    state_override: dict[str, object] | None = None
    lock: RLock = field(default_factory=RLock, repr=False)
    dropped_events: int = 0
    events: deque[RequestEvent] = field(default_factory=lambda: deque(maxlen=1024), repr=False)

    def record(self, event: RequestEvent) -> None:
        if len(self.events) == self.events.maxlen:
            self.dropped_events += 1
        self.events.append(event)

    def reboot(self, *, usb_on: bool = False) -> None:
        """Explicit synthetic boot transition, not an emulation of restore policy."""
        with self.lock:
            self.boot_number += 1
            self.usb_on = usb_on

    def identity(self) -> dict[str, object]:
        return {'device_id': 'fixture-device-001', 'boot_id': f'fixture-boot-{self.boot_number}',
                'firmware': VERSION}

    def info(self) -> dict[str, object]:
        if self.identity_override is not None:
            return self.identity_override
        return {**self.identity(), 'product': 'dragonpwr', 'display_name': 'DragonPWR',
                'version': VERSION, 'capabilities': capabilities(self.profile),
                'ui': {'schema': 1, 'product': 'dragonpwr', 'display_name': 'DragonPWR'}}

    def state(self) -> dict[str, object]:
        if self.state_override is not None:
            return self.state_override
        is_v1 = self.profile == 'v1'
        snapshot = {**self.identity(), 'outputs': {
            'mains': True if is_v1 else None, 'usb1': self.usb_on if is_v1 else None},
            'restore': 'off' if is_v1 else None,
            'meter': meter_fixture(self.meter_mode) if is_v1 else None,
            'printer': None, 'heap': {'free': 70000, 'min_free': 60000, 'largest_block': 50000}}
        if not is_v1:
            snapshot['pwr_control'] = {'enabled': False, 'requested_state': 'off',
                                       'lab_gpio7_active': False, 'physical_ac_state': None}
        return snapshot

    def legacy(self) -> dict[str, object]:
        """Compatibility trap: these zeros are not meter observations."""
        is_v1 = self.profile == 'v1'
        return {'countdown_state': 0, 'auto_poweroff': '0', 'countdown': '0',
                'voltage': 0, 'current': 0, 'power': 0, 'ele': 0,
                'power_state': 1 if is_v1 else None,
                'usb_state': int(self.usb_on) if is_v1 else None}

    def command_result(self, output: str, on: bool | None, authorized: bool) -> tuple[int, str]:
        if not authorized:
            return 403, 'authorization required'
        if on is None or output not in ('usb1', 'mains'):
            return 400, 'output and boolean on required'
        return self.usb_command_result(output, on)

    def usb_command_result(self, output: str, on: bool) -> tuple[int, str]:
        if output == 'mains':
            return 403, 'simulator forbids mains'
        if self.profile != 'v1':
            return 500, 'unsupported simulated output'
        return self.apply_usb_command(on)

    def apply_usb_command(self, on: bool) -> tuple[int, str]:
        if self.command_mode == 'disagree':
            return 200, 'state disagreement'
        # For response-loss modes the command applies before the reply is interrupted.
        self.usb_on = on
        if self.command_mode == 'disconnect':
            return 0, 'response lost'
        if self.command_mode == 'timeout':
            return -1, 'response stalled'
        return 200, 'accepted'
