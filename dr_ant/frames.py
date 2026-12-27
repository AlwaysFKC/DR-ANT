"""Decoder/encoder of the DR-ANT serial protocol v1 (see firmware/PROTOCOL.md).

The encoder exists to test the decoder and to build simulated streams. It mirrors
firmware/csi-probe/main/protocol.c byte for byte (checked by tests/test_frames.py with the
golden vectors that the C host test also uses).
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field
from typing import Iterable, Optional

import numpy as np

VERSION = 1
T_CSI, T_STATS, T_TEXT = 1, 2, 3
F_RETRY, F_FWI, F_AMP, F_GUARD = 0x01, 0x02, 0x04, 0x08
HDR_LEN = 6
CSI_HDR_LEN = 23
_CSI_FMT = struct.Struct('<BBI6sHBbbBBbHB')  # 23 bytes
assert _CSI_FMT.size == CSI_HDR_LEN
_STATS_FMT = struct.Struct('<BBI4I')

# LLTF layout at 20 MHz: indices 0..31 are subcarriers 0..31, indices 32..63 are -32..-1.
LLTF_SUBCARRIER = np.r_[np.arange(0, 32), np.arange(-32, 0)]
# Usable subcarriers: drop DC and the band edges (|k| in 2..26), see docs/fundamentos.md section 5.3.
LLTF_USABLE = np.where((np.abs(LLTF_SUBCARRIER) >= 2) & (np.abs(LLTF_SUBCARRIER) <= 26))[0]


# ----------------------------------------------------------------------------- CRC and COBS
def crc16(data: bytes, init: int = 0xFFFF) -> int:
    """CRC-16/CCITT-FALSE."""
    crc = init
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def cobs_encode(data: bytes) -> bytes:
    out = bytearray([0])
    code_idx, code = 0, 1
    for b in data:
        if b == 0:
            out[code_idx] = code
            code_idx = len(out)
            out.append(0)
            code = 1
        else:
            out.append(b)
            code += 1
            if code == 0xFF:
                out[code_idx] = code
                code_idx = len(out)
                out.append(0)
                code = 1
    out[code_idx] = code
    return bytes(out)


def cobs_decode(data: bytes) -> bytes:
    out = bytearray()
    i, n = 0, len(data)
    while i < n:
        code = data[i]
        if code == 0:
            raise ValueError('zero byte inside a COBS block')
        i += 1
        end = i + code - 1
        if end > n:
            raise ValueError('COBS block runs past the end')
        out += data[i:end]
        i = end
        if code < 0xFF and i < n:
            out.append(0)
    return bytes(out)


def finish(raw: bytes) -> bytes:
    """Append CRC, COBS-encode and add the 0x00 delimiter (what drant_frame_finish does)."""
    body = raw + struct.pack('<H', crc16(raw))
    return cobs_encode(body) + b'\x00'


# ----------------------------------------------------------------------------- frames
@dataclass
class CsiFrame:
    t_us: int
    mac: str
    seqctl: int
    flags: int
    rssi: int
    noise_floor: int
    channel: int
    agc_gain: int
    fft_gain: int
    ant: int
    nsc: int
    data: np.ndarray  # complex64 if I/Q, float32 if amplitude only

    @property
    def seq(self) -> int:
        return self.seqctl >> 4

    @property
    def retry(self) -> bool:
        return bool(self.flags & F_RETRY)

    @property
    def guard(self) -> bool:
        return bool(self.flags & F_GUARD)

    @property
    def amp_only(self) -> bool:
        return bool(self.flags & F_AMP)

    def amplitude(self) -> np.ndarray:
        return self.data if self.amp_only else np.abs(self.data)


@dataclass
class StatsFrame:
    t_us: int
    n_csi: int
    n_filtered: int
    drop_queue: int
    drop_serial: int


@dataclass
class TextFrame:
    t_us: int
    text: str


def mac_to_bytes(mac: str) -> bytes:
    return bytes(int(x, 16) for x in mac.split(':'))


def mac_to_str(b: bytes) -> str:
    return ':'.join(f'{x:02x}' for x in b)


def pack_csi(t_us: int, mac: str, seqctl: int, flags: int, rssi: int, noise_floor: int, channel: int,
             agc_gain: int, fft_gain: int, ant: int, data: np.ndarray) -> bytes:
    """Build the framed bytes of a CSI frame. `data` is int8 pairs (imag, real) as an (n, 2) array
    or a flat array of length 2n, or uint8 amplitudes when flags has F_AMP."""
    data = np.asarray(data)
    if flags & F_AMP:
        payload = data.astype(np.uint8).tobytes()
        nsc = len(payload)
    else:
        payload = data.astype(np.int8).reshape(-1).tobytes()
        nsc = len(payload) // 2
    raw = _CSI_FMT.pack(VERSION, T_CSI, t_us & 0xFFFFFFFF, mac_to_bytes(mac), seqctl, flags, rssi,
                        noise_floor, channel, agc_gain, fft_gain, ant, nsc) + payload
    return finish(raw)


def pack_stats(t_us: int, n_csi: int, n_filtered: int, drop_queue: int, drop_serial: int) -> bytes:
    return finish(_STATS_FMT.pack(VERSION, T_STATS, t_us & 0xFFFFFFFF, n_csi, n_filtered, drop_queue,
                                  drop_serial))


def pack_text(t_us: int, text: str) -> bytes:
    return finish(struct.pack('<BBI', VERSION, T_TEXT, t_us & 0xFFFFFFFF) + text.encode('ascii')[:96])


def parse_raw(raw: bytes):
    """Parse a decoded body without its CRC. Raises ValueError on malformed content."""
    if len(raw) < HDR_LEN:
        raise ValueError('short frame')
    ver, typ, t_us = struct.unpack_from('<BBI', raw)
    if ver != VERSION:
        raise ValueError(f'unsupported version {ver}')
    if typ == T_CSI:
        if len(raw) < CSI_HDR_LEN:
            raise ValueError('short CSI header')
        (_, _, t_us, mac, seqctl, flags, rssi, nf, ch, agc, fft, ant, nsc) = _CSI_FMT.unpack_from(raw)
        body = raw[CSI_HDR_LEN:]
        if flags & F_AMP:
            if len(body) != nsc:
                raise ValueError('amplitude length does not match nsc')
            data = np.frombuffer(body, dtype=np.uint8).astype(np.float32)
        else:
            if len(body) != 2 * nsc:
                raise ValueError('I/Q length does not match nsc')
            iq = np.frombuffer(body, dtype=np.int8).reshape(-1, 2).astype(np.float32)
            data = (iq[:, 1] + 1j * iq[:, 0]).astype(np.complex64)  # chip order: imag, real
        return CsiFrame(t_us, mac_to_str(mac), seqctl, flags, rssi, nf, ch, agc, fft, ant, nsc, data)
    if typ == T_STATS:
        if len(raw) != _STATS_FMT.size:
            raise ValueError('bad stats length')
        _, _, t_us, a, b, c, d = _STATS_FMT.unpack(raw)
        return StatsFrame(t_us, a, b, c, d)
    if typ == T_TEXT:
        return TextFrame(t_us, raw[HDR_LEN:].decode('ascii', errors='replace'))
    raise ValueError(f'unknown type {typ}')


@dataclass
class StreamDecoder:
    """Accumulates bytes and yields frames. Corrupt frames are counted, never yielded."""
    n_ok: int = 0
    n_bad_crc: int = 0
    n_bad_cobs: int = 0
    n_bad_content: int = 0
    n_bytes: int = 0
    _buf: bytearray = field(default_factory=bytearray)

    def feed(self, chunk: bytes) -> list:
        self.n_bytes += len(chunk)
        out = []
        for b in chunk:
            if b != 0:
                self._buf.append(b)
                if len(self._buf) > 1024:  # runaway garbage: resynchronize on the next delimiter
                    self._buf.clear()
                    self.n_bad_cobs += 1
                continue
            if not self._buf:
                continue
            enc = bytes(self._buf)
            self._buf.clear()
            try:
                body = cobs_decode(enc)
            except ValueError:
                self.n_bad_cobs += 1
                continue
            if len(body) < HDR_LEN + 2:
                self.n_bad_cobs += 1
                continue
            raw, rx_crc = body[:-2], struct.unpack('<H', body[-2:])[0]
            if crc16(raw) != rx_crc:
                self.n_bad_crc += 1
                continue
            try:
                out.append(parse_raw(raw))
            except ValueError:
                self.n_bad_content += 1
                continue
            self.n_ok += 1
        return out

    @property
    def n_bad(self) -> int:
        return self.n_bad_crc + self.n_bad_cobs + self.n_bad_content


def decode_bytes(data: bytes) -> tuple[list, StreamDecoder]:
    dec = StreamDecoder()
    return dec.feed(data), dec


# ----------------------------------------------------------------------------- time
def unwrap_us(t: Iterable[int]) -> np.ndarray:
    """Unwrap the uint32 microsecond counter (wraps every 71.6 minutes) into a monotone int64."""
    t = np.asarray(list(t) if not isinstance(t, np.ndarray) else t, dtype=np.int64)
    if t.size == 0:
        return t
    d = np.diff(t)
    wraps = np.cumsum(np.r_[0, (d < -(2 ** 31)).astype(np.int64)])
    return t + wraps * (2 ** 32)


def rate_hz(t_us_unwrapped: np.ndarray) -> float:
    """Frame rate from the DEVICE clock (the host clock reads high because of FIFO backlog)."""
    if len(t_us_unwrapped) < 2:
        return 0.0
    span = (t_us_unwrapped[-1] - t_us_unwrapped[0]) * 1e-6
    return (len(t_us_unwrapped) - 1) / span if span > 0 else 0.0
