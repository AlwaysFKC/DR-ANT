import socket
import time

import numpy as np

from dr_ant.antenna import index_to_state, state_to_index
from dr_ant.fakeserial import FakeSerial
from dr_ant.serialrx import SerialReceiver
from tools import capture, traffic_gen


def test_dwell_returns_only_frames_tagged_with_the_requested_state():
    fake = FakeSerial(rate_hz=800)
    rx = SerialReceiver(ser=fake)
    rx.dwell(state_to_index((3,) * 6), 0.05)
    obs = rx.dwell(state_to_index((0, 1, 2, 3, 0, 1)), 0.15)
    assert fake.commands[-1] == 'state 0 1 2 3 0 1'
    assert len(obs) > 40
    assert {o.mac for o in obs} == {'aa:00:00:00:00:0a', 'bb:00:00:00:00:0b'}
    assert rx.dec.n_bad == 0


def test_dwell_reflects_rssi_per_state():
    a, b = state_to_index((0,) * 6), state_to_index((1,) * 6)
    fake = FakeSerial(rate_hz=800, rssi_by_state=lambda mac, ant: -40.0 if ant == a else -70.0)
    rx = SerialReceiver(ser=fake)
    ra = np.mean([o.rssi for o in rx.dwell(a, 0.15)])
    rb = np.mean([o.rssi for o in rx.dwell(b, 0.15)])
    assert ra - rb > 25


def test_mac_filter_and_stats_report():
    fake = FakeSerial(rate_hz=1000)
    rx = SerialReceiver(ser=fake)
    rx.configure(6, ['aa:00:00:00:00:0a'], 'amp', 'auto')
    frames = rx.pump(0.3)
    assert frames and {f.mac for f in frames} == {'aa:00:00:00:00:0a'}
    arrays = capture.frames_to_arrays(frames)
    assert arrays['amp'].shape[1] == 64 and arrays['macs'].tolist() == ['aa:00:00:00:00:0a']
    capture.report(frames, rx)  # must not raise


def test_traffic_generator_hits_its_rate():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(('127.0.0.1', 0))
    sent, elapsed = traffic_gen.run('127.0.0.1', s.getsockname()[1], pps=400, seconds=0.5, size=100)
    s.close()
    assert abs(sent / elapsed - 400) < 60
