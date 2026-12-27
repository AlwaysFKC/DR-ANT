"""Real receiver: the ESP32 probe over a serial port. Same `dwell()` interface as SimScene."""
from __future__ import annotations

import time
from typing import List, Optional

from .antenna import index_to_state
from .frames import CsiFrame, StatsFrame, StreamDecoder, TextFrame
from .simsrc import Obs


class SerialReceiver:
    """`ser` is a pyserial object (or anything with write/read/in_waiting). Pass `port` to open one."""

    def __init__(self, port: Optional[str] = None, baud: int = 2_000_000, ser=None):
        if ser is None:
            import serial
            ser = serial.Serial(port, baud, timeout=0.0)
        self.ser = ser
        self.dec = StreamDecoder()
        self.elapsed = 0.0
        self.last_stats: Optional[StatsFrame] = None
        self.texts: List[str] = []

    def send(self, cmd: str) -> None:
        self.ser.write((cmd.strip() + '\n').encode('ascii'))

    def pump(self, seconds: float) -> List[CsiFrame]:
        """Read for `seconds` of wall-clock time; return the CSI frames, keep stats and text."""
        out: List[CsiFrame] = []
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            n = getattr(self.ser, 'in_waiting', 0)
            data = self.ser.read(n if n else 1) if n else b''
            if data:
                for f in self.dec.feed(data):
                    if isinstance(f, CsiFrame):
                        out.append(f)
                    elif isinstance(f, StatsFrame):
                        self.last_stats = f
                    elif isinstance(f, TextFrame):
                        self.texts.append(f.text)
            else:
                time.sleep(0.002)
        return out

    def configure(self, channel: int, macs: List[str], mode: str = 'amp', gain: str = 'auto') -> None:
        self.send(f'ch {channel}')
        self.send('mac clear')
        for m in macs:
            self.send(f'mac add {m}')
        self.send(f'mode {mode}')
        self.send(f'gain {gain}')
        self.pump(0.2)

    def dwell(self, state_idx: int, seconds: float) -> List[Obs]:
        """Set the antenna state, listen for `seconds`, return frames tagged with that state.
        Frames heard before the command took effect carry another tag and are dropped, and so is
        the guard frame right after a change."""
        self.send('state ' + ' '.join(str(c) for c in index_to_state(state_idx)))
        frames = self.pump(seconds)
        self.elapsed += seconds
        return [Obs(f.t_us * 1e-6, f.mac, f.rssi) for f in frames if f.ant == state_idx and not f.guard]
