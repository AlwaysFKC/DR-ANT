import struct

import numpy as np
import pytest
from hypothesis import given, settings, strategies as st

from dr_ant import frames as fr


# ---- CRC and COBS against independent, known values
def test_crc16_check_value():
    assert fr.crc16(b'123456789') == 0x29B1  # CRC-16/CCITT-FALSE check value


@pytest.mark.parametrize('raw, enc', [
    (b'\x00', b'\x01\x01'),
    (b'\x00\x00', b'\x01\x01\x01'),
    (b'\x00\x11\x00', b'\x01\x02\x11\x01'),
    (b'\x11\x22\x00\x33', b'\x03\x11\x22\x02\x33'),
    (b'\x11\x22\x33\x44', b'\x05\x11\x22\x33\x44'),
    (b'\x11\x00\x00\x00', b'\x02\x11\x01\x01\x01'),
    # data that end exactly on a 254-byte block: the reference algorithm (Cheshire & Baker) closes
    # with an empty block 0x01, which the decoder ignores; protocol.c does the same
    (bytes(range(1, 255)), b'\xff' + bytes(range(1, 255)) + b'\x01'),
    (bytes(range(0, 255)), b'\x01\xff' + bytes(range(1, 255)) + b'\x01'),
    (bytes(range(1, 256)), b'\xff' + bytes(range(1, 255)) + b'\x02\xff'),
])
def test_cobs_known_vectors(raw, enc):
    assert fr.cobs_encode(raw) == enc
    assert fr.cobs_decode(enc) == raw


@given(st.binary(max_size=700))
def test_cobs_roundtrip(data):
    enc = fr.cobs_encode(data)
    assert 0 not in enc
    assert fr.cobs_decode(enc) == data


# ---- frame round trips
def _iq(n=64, seed=1):
    rng = np.random.default_rng(seed)
    return rng.integers(-100, 100, size=(n, 2), dtype=np.int8)


def test_csi_roundtrip_iq():
    iq = _iq()
    b = fr.pack_csi(123456, 'aa:bb:cc:dd:ee:ff', (1234 << 4), fr.F_RETRY | fr.F_GUARD, -47, -95, 6,
                    38, -3, 2730, iq)
    frames, dec = fr.decode_bytes(b)
    assert dec.n_ok == 1 and dec.n_bad == 0
    f = frames[0]
    assert (f.t_us, f.mac, f.seq, f.retry, f.guard, f.rssi, f.noise_floor, f.channel) == \
           (123456, 'aa:bb:cc:dd:ee:ff', 1234, True, True, -47, -95, 6)
    assert (f.agc_gain, f.fft_gain, f.ant, f.nsc) == (38, -3, 2730, 64)
    assert f.data.dtype == np.complex64
    np.testing.assert_allclose(f.data.real, iq[:, 1])   # chip order is (imag, real)
    np.testing.assert_allclose(f.data.imag, iq[:, 0])


def test_csi_roundtrip_amp():
    amp = np.arange(64, dtype=np.uint8) * 3
    b = fr.pack_csi(1, '00:00:00:00:00:01', 0, fr.F_AMP, -60, -92, 1, 0, 0, 0, amp)
    f = fr.decode_bytes(b)[0][0]
    assert f.amp_only and f.nsc == 64
    np.testing.assert_allclose(f.amplitude(), amp)


def test_stats_and_text():
    out, dec = fr.decode_bytes(fr.pack_stats(9, 10, 20, 30, 40) + fr.pack_text(5, 'pong'))
    assert dec.n_ok == 2
    assert (out[0].n_csi, out[0].n_filtered, out[0].drop_queue, out[0].drop_serial) == (10, 20, 30, 40)
    assert out[1].text == 'pong'


def test_frame_sizes_match_documentation():
    # 23 header + 128 data + 2 CRC = 153 raw bytes; COBS adds one byte per 254, plus the delimiter
    b = fr.pack_csi(0, '00:00:00:00:00:01', 0, 0, 0, 0, 0, 0, 0, 0, np.ones((64, 2), np.int8))
    assert len(b) in (155, 156)


# ---- stream decoding: truncated, corrupt and merged frames
def test_decoder_survives_garbage_and_cut_frames():
    good = [fr.pack_csi(i, 'aa:bb:cc:dd:ee:ff', i << 4, fr.F_AMP, -50, -95, 6, 0, 0, 0,
                        np.full(64, i, np.uint8)) for i in range(5)]
    # A frame cut before its delimiter merges with the next one, so both are lost (inherent to any
    # delimiter protocol). Everything after the next delimiter must come through intact.
    stream = good[0] + good[1][:20] + good[2] + good[3] + b'\x00' + bytes([7, 7, 7]) + b'\x00' + good[4]
    out, dec = fr.decode_bytes(stream)
    assert [f.t_us for f in out] == [0, 3, 4]
    assert dec.n_bad >= 2


def test_decoder_detects_bit_flips():
    b = bytearray(fr.pack_csi(7, 'aa:bb:cc:dd:ee:ff', 0, 0, -50, -95, 6, 0, 0, 0, _iq()))
    b[30] ^= 0x10
    out, dec = fr.decode_bytes(bytes(b))
    assert out == [] and dec.n_bad_crc + dec.n_bad_cobs + dec.n_bad_content == 1


@given(st.lists(st.integers(1, 40), min_size=1, max_size=6))
@settings(max_examples=40, deadline=None)
def test_decoder_chunking_does_not_matter(chunks):
    data = b''.join(fr.pack_csi(i, 'aa:bb:cc:dd:ee:ff', i << 4, fr.F_AMP, -50, -95, 6, 0, 0, 0,
                                np.full(64, i, np.uint8)) for i in range(8))
    dec = fr.StreamDecoder()
    got, pos, k = [], 0, 0
    while pos < len(data):
        n = chunks[k % len(chunks)]
        got += dec.feed(data[pos:pos + n])
        pos += n
        k += 1
    assert [f.t_us for f in got] == list(range(8))


@given(st.binary(max_size=400))
def test_decoder_never_raises_on_random_bytes(blob):
    fr.StreamDecoder().feed(blob)


# ---- time
def test_unwrap_us_across_the_uint32_wrap():
    t = np.array([2 ** 32 - 3000, 2 ** 32 - 1000, 500, 2500, 4500], dtype=np.int64)
    u = fr.unwrap_us(t)
    assert np.all(np.diff(u) == [2000, 1500, 2000, 2000])
    assert fr.rate_hz(u) == pytest.approx(4 / ((u[-1] - u[0]) * 1e-6))


def test_rate_from_device_clock():
    t = np.arange(0, 1_000_000, 1000)  # 1000 frames/s
    assert fr.rate_hz(fr.unwrap_us(t)) == pytest.approx(1000.0, rel=1e-3)


def test_lltf_usable_excludes_dc_and_edges():
    ks = fr.LLTF_SUBCARRIER[fr.LLTF_USABLE]
    assert 0 not in ks and 1 not in ks and -1 not in ks
    assert ks.min() == -26 and ks.max() == 26 and len(ks) == 50
