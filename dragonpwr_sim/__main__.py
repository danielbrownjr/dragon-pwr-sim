"""Run a synthetic device on IPv4 loopback only."""

import argparse
from threading import Event
from typing import cast

from dragonpwr_sim.device import Device
from dragonpwr_sim.fixtures import MODES, MeterMode, Profile
from dragonpwr_sim.server import running_server


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', choices=('v1', 'v2', 'v2-lab'), default='v1')
    parser.add_argument('--meter', choices=MODES, default='partial')
    parser.add_argument('--require-token', action='store_true')
    parser.add_argument('--port', type=int, default=0)
    args = parser.parse_args()
    device = Device(profile=cast(Profile, args.profile), meter_mode=cast(MeterMode, args.meter),
                    require_token=args.require_token)
    with running_server(device, args.port) as server:
        print(f'Synthetic DragonPWR listening at http://127.0.0.1:{server.server_port}', flush=True)
        try:
            Event().wait()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
