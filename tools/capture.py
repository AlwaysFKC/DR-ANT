"""Record a session from the ESP32 probe to an .npz file and print the link statistics.

    .venv\\Scripts\\python.exe tools\\capture.py --port COM5 --seconds 60 --out data\\f0\\base.npz ^
        --channel 6 --mac aa:bb:cc:dd:ee:ff --mode amp

One process per serial port (a thread per port loses frames to the GIL). Rates are computed from
the DEVICE clock, never from the host clock.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dr_ant.frames import CsiFrame, rate_hz, unwrap_us  # noqa: E402
from dr_ant.seq import loss_from_sequence  # noqa: E402
from dr_ant.serialrx import SerialReceiver  # noqa: E402


def frames_to_arrays(frames):
    macs = sorted({f.mac for f in frames})
    midx = {m: i for i, m in enumerate(macs)}
    n = len(frames)
    nsc = max((f.nsc for f in frames), default=0)
    amp = np.full((n, nsc), np.nan, np.float32)
    iq = None
    if frames and not frames[0].amp_only:
        iq = np.full((n, nsc), np.nan + 0j, np.complex64)
    for i, f in enumerate(frames):
        amp[i, :f.nsc] = f.amplitude()
        if iq is not None:
            iq[i, :f.nsc] = f.data
    out = dict(
        t_us=unwrap_us([f.t_us for f in frames]),
        mac_idx=np.array([midx[f.mac] for f in frames], np.int16),
        macs=np.array(macs),
        seq=np.array([f.seq for f in frames], np.int16),
        retry=np.array([f.retry for f in frames]),
        guard=np.array([f.guard for f in frames]),
        rssi=np.array([f.rssi for f in frames], np.int8),
        noise=np.array([f.noise_floor for f in frames], np.int8),
        agc=np.array([f.agc_gain for f in frames], np.uint8),
        fft=np.array([f.fft_gain for f in frames], np.int8),
        ant=np.array([f.ant for f in frames], np.uint16),
        channel=np.array([f.channel for f in frames], np.uint8),
        amp=amp,
    )
    if iq is not None:
        out['iq'] = iq
    return out


def report(frames, rx: SerialReceiver) -> None:
    if not frames:
        print('no CSI frames received')
        return
    a = frames_to_arrays(frames)
    print(f'frames: {len(frames)}; decoder ok {rx.dec.n_ok}, bad {rx.dec.n_bad} '
          f'(crc {rx.dec.n_bad_crc}, cobs {rx.dec.n_bad_cobs}, content {rx.dec.n_bad_content})')
    for i, m in enumerate(a['macs']):
        sel = a['mac_idx'] == i
        t = a['t_us'][sel]
        ls = loss_from_sequence(a['seq'][sel].tolist(), a['retry'][sel].tolist())
        d = np.diff(t) * 1e-3
        print(f'  {m}: {sel.sum()} frames, {rate_hz(t):7.1f} Hz (device clock), '
              f'gap p50 {np.median(d):.2f} ms p99 {np.percentile(d, 99):.2f} ms, '
              f'seq loss {ls.loss_rate * 100:.1f}% (retries {ls.retries}), '
              f'RSSI {a["rssi"][sel].mean():.1f} dBm, agc {np.unique(a["agc"][sel])[:4]}')
    if rx.last_stats:
        s = rx.last_stats
        print(f'  device counters: csi {s.n_csi}, filtered {s.n_filtered}, '
              f'drop_queue {s.drop_queue}, drop_serial {s.drop_serial}')


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--port', required=True)
    ap.add_argument('--baud', type=int, default=2_000_000)
    ap.add_argument('--seconds', type=float, default=60.0)
    ap.add_argument('--out', type=Path)
    ap.add_argument('--channel', type=int, default=6)
    ap.add_argument('--mac', action='append', default=[], help='source MAC to keep (repeatable)')
    ap.add_argument('--mode', choices=['amp', 'iq'], default='amp')
    ap.add_argument('--gain', choices=['auto', 'force'], default='auto')
    ap.add_argument('--state', default=None, help='antenna state, e.g. "3 3 3 3 3 3" (default: leave as is)')
    args = ap.parse_args()

    rx = SerialReceiver(args.port, args.baud)
    rx.configure(args.channel, [m.lower() for m in args.mac], args.mode, args.gain)
    if args.state:
        rx.send('state ' + args.state)
    frames: list[CsiFrame] = []
    t0 = time.monotonic()
    try:
        while time.monotonic() - t0 < args.seconds:
            frames += rx.pump(1.0)
            print(f'\r{len(frames)} frames, {time.monotonic() - t0:5.0f} s', end='', flush=True)
    except KeyboardInterrupt:
        pass
    print()
    report(frames, rx)
    if args.out and frames:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(args.out, **frames_to_arrays(frames))
        print('saved', args.out)


if __name__ == '__main__':
    main()
