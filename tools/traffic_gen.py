"""Constant-rate UDP traffic, so that the router has frames to transmit that the probe can hear.

    .venv\\Scripts\\python.exe tools\\traffic_gen.py --target 192.168.1.50 --pps 500 --seconds 60

IMPORTANT, so that the frames the probe hears really come from the ROUTER:
  * connect this laptop to the router by ETHERNET, and
  * point --target at ANOTHER Wi-Fi client of that router (a phone or a second laptop).
Then every packet is relayed by the router over the air to that client, and the probe sees
the router as transmitter. If this laptop were on Wi-Fi, the probe would also hear the laptop's
own uplink frames; filter by the router MAC (--mac in capture.py) in that case.

This runs on a COTS laptop. The DR-ANT probe itself never transmits.
"""
from __future__ import annotations

import argparse
import socket
import time


def run(target: str, port: int, pps: float, seconds: float, size: int) -> tuple[int, float]:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    payload = bytearray(size)
    period = 1.0 / pps
    t0 = time.perf_counter()
    nxt = t0
    sent = 0
    while True:
        now = time.perf_counter()
        if now - t0 >= seconds:
            break
        if now >= nxt:
            payload[0:4] = sent.to_bytes(4, 'little')
            sock.sendto(payload, (target, port))
            sent += 1
            nxt += period
            if now - nxt > 0.05:  # we fell behind (OS jitter): do not burst to catch up
                nxt = now + period
        else:
            time.sleep(max(0.0, min(nxt - now - 0.0005, 0.001)))
    elapsed = time.perf_counter() - t0
    return sent, elapsed


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--target', required=True, help='IP of another client of the router')
    ap.add_argument('--port', type=int, default=9, help='UDP port (default 9, discard)')
    ap.add_argument('--pps', type=float, default=500.0)
    ap.add_argument('--seconds', type=float, default=60.0)
    ap.add_argument('--size', type=int, default=100, help='UDP payload bytes')
    a = ap.parse_args()
    sent, elapsed = run(a.target, a.port, a.pps, a.seconds, a.size)
    print(f'sent {sent} packets in {elapsed:.1f} s = {sent / elapsed:.0f} pps (asked {a.pps:.0f})')


if __name__ == '__main__':
    main()
