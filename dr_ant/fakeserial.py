"""A fake of the ESP32 probe on a serial port, to test the PC side without hardware.

It understands the same text commands as firmware/csi-probe/main/cmd.c and emits real protocol
frames (frames.pack_csi) at a fixed rate, tagged with the commanded antenna state.
"""
from __future__ import annotations

import time
from typing import Dict, List, Optional

import numpy as np

from . import frames as fr
from .antenna import state_to_index


class FakeSerial:
    def __init__(self, macs: Optional[Dict[str, float]] = None, rate_hz: float = 600.0, seed: int = 0,
                 rssi_by_state=None):
        self.macs = macs or {'aa:00:00:00:00:0a': -45.0, 'bb:00:00:00:00:0b': -50.0}
        self.rate = rate_hz
        self.rng = np.random.default_rng(seed)
        self.rssi_by_state = rssi_by_state or (lambda mac, ant: self.macs[mac])
        self.ant = state_to_index((3,) * 6)
        self._guard = False
        self._seq: Dict[str, int] = {m: 0 for m in self.macs}
        self._t0 = time.monotonic()
        self._last = self._t0
        self._buf = bytearray()
        self._rx = bytearray()
        self.commands: List[str] = []
        self.filter: List[str] = []
        self.amp = True
        self.closed = False

    # ---- pyserial-like API
    def write(self, data: bytes) -> int:
        self._rx += data
        while b'\n' in self._rx:
            line, _, rest = bytes(self._rx).partition(b'\n')
            self._rx = bytearray(rest)
            self._command(line.decode('ascii').strip())
        return len(data)

    @property
    def in_waiting(self) -> int:
        self._generate()
        return len(self._buf)

    def read(self, n: int = 1) -> bytes:
        self._generate()
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def close(self) -> None:
        self.closed = True

    # ---- fake firmware
    def _command(self, line: str) -> None:
        self.commands.append(line)
        t_us = int((time.monotonic() - self._t0) * 1e6)
        p = line.split()
        reply = 'ok'
        if p and p[0] == 'ping':
            reply = 'pong'
        elif p and p[0] == 'state' and len(p) == 7:
            self.ant = state_to_index([int(x) for x in p[1:]])
            self._guard = True
        elif p[:2] == ['mac', 'add']:
            self.filter.append(p[2].lower())
        elif p[:2] == ['mac', 'clear']:
            self.filter = []
        elif p and p[0] == 'mode':
            self.amp = p[1] == 'amp'
        self._buf += fr.pack_text(t_us, reply)

    def _generate(self) -> None:
        now = time.monotonic()
        n = int((now - self._last) * self.rate)
        if n <= 0:
            return
        self._last += n / self.rate
        for i in range(n):
            mac = list(self.macs)[int(self.rng.integers(0, len(self.macs)))]
            if self.filter and mac not in self.filter:
                continue
            t_us = int((self._last - self._t0) * 1e6) + i
            self._seq[mac] = (self._seq[mac] + 1) % 4096
            rssi = int(round(self.rssi_by_state(mac, self.ant) + self.rng.normal(0, 1.0)))
            flags = (fr.F_AMP if self.amp else 0) | (fr.F_GUARD if self._guard else 0)
            self._guard = False
            data = (np.full(64, 20, np.uint8) if self.amp else np.zeros((64, 2), np.int8))
            self._buf += fr.pack_csi(t_us, mac, self._seq[mac] << 4, flags, rssi, -95, 6, 30, 0, self.ant, data)
