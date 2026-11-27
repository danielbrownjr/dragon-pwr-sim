"""Synthetic wire fixtures derived from the reviewed DragonPWR API."""

from __future__ import annotations

from typing import Literal

Profile = Literal['v1', 'v2', 'v2-lab']
MeterMode = Literal['partial', 'full', 'zero', 'negative', 'stale', 'invalid', 'unavailable']
MODES: tuple[MeterMode, ...] = (
    'partial', 'full', 'zero', 'negative', 'stale', 'invalid', 'unavailable',
)
QUANTITIES = ('voltage', 'current', 'power', 'frequency')


def meter_fixture(mode: MeterMode) -> dict[str, object]:
    """All samples are synthetic; energy is never implemented in this revision."""
    values: dict[str, object] = dict(voltage=118.0, current=0.15, power=12.0, frequency=60.0)
    reasons = {'energy': 'not_implemented'}
    status = 'fresh'
    if mode == 'partial':
        values.update(power=None, frequency=None)
        reasons.update(power='parun_disabled', frequency='frequency_disabled')
    if mode == 'zero':
        values.update(current=0.0, power=0.0)
    if mode == 'negative':
        values['power'] = -12.0
    if mode in ('stale', 'invalid', 'unavailable'):
        status = mode
        values = dict.fromkeys(QUANTITIES)
        reasons.update(dict.fromkeys(QUANTITIES, mode))
    values.update(status=status, energy=None, reasons=reasons)
    if status == 'fresh':
        # Shape only; not calibrated or correlated to the synthetic engineering values.
        values['raw'] = dict.fromkeys((
            'syscon', 'emucon', 'hfconst', 'emucon2', 'voltage', 'current',
            'power', 'voltage_coef', 'current_coef', 'power_coef', 'frequency',
        ), 1)
    return values


def capabilities(profile: Profile) -> list[str]:
    if profile == 'v1':
        return ['power_switch', 'usb_switch', 'polling']
    if profile == 'v2-lab':
        return ['experimental_power', 'polling']
    return ['polling']
