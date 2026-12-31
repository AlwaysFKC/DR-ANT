"""DR-ANT real-time dashboard (PySide6 + pyqtgraph). Version v0.2, 2.4 GHz: not yet adapted to spec/design.md v1.0.

    .venv\\Scripts\\python.exe dashboard\\app.py                 # simulated room (model data)
    .venv\\Scripts\\python.exe dashboard\\app.py --smoke         # headless: draw 12 ticks, save a PNG

Panels: mode and antenna state, calibrated polar pattern, SIR and frame loss, angular activity map,
rotor spectrum with the harmonic comb, and the communication/sensing Pareto front with the current
operating point. The real receiver will plug in through the same `tick()` dictionary.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pyqtgraph as pg  # noqa: E402
from PySide6 import QtCore, QtGui, QtWidgets  # noqa: E402

from dashboard.backend import SimBackend  # noqa: E402
from dr_ant.antenna import index_to_state  # noqa: E402
from dr_ant.supervisor import Mode  # noqa: E402

pg.setConfigOptions(antialias=True, background='w', foreground='k')

R_MIN, R_MAX = -25.0, 10.0


def polar_xy(angles_deg, values_db):
    r = (np.clip(values_db, R_MIN, R_MAX) - R_MIN) / (R_MAX - R_MIN)
    th = np.deg2rad(angles_deg)
    th = np.r_[th, th[0]]
    r = np.r_[r, r[0]]
    return r * np.cos(th), r * np.sin(th)


class Window(QtWidgets.QMainWindow):
    def __init__(self, backend: SimBackend):
        super().__init__()
        self.be = backend
        self.setWindowTitle('DR-ANT dashboard (simulated room: model data)')
        self.resize(1400, 820)
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        lay = QtWidgets.QVBoxLayout(central)

        # ---- control bar
        bar = QtWidgets.QHBoxLayout()
        self.btns = {}
        for text, mode in (('Communication', Mode.COMM), ('Sensing', Mode.SENSE), ('ISAC', Mode.ISAC)):
            b = QtWidgets.QPushButton(text)
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, m=mode: self.on_mode(m))
            bar.addWidget(b)
            self.btns[mode] = b
        self.auto = QtWidgets.QCheckBox('Auto')
        self.auto.setChecked(True)
        self.auto.toggled.connect(lambda v: setattr(self.be, 'auto', v))
        bar.addWidget(self.auto)
        bar.addWidget(QtWidgets.QLabel('  more sensing'))
        self.slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.slider.setRange(0, 100)
        self.slider.setValue(100)
        self.slider.setFixedWidth(220)
        self.slider.valueChanged.connect(lambda v: setattr(self.be, 'alpha', v / 100.0))
        bar.addWidget(self.slider)
        bar.addWidget(QtWidgets.QLabel('more communication  '))
        self.person = QtWidgets.QCheckBox('Person walking')
        self.person.toggled.connect(lambda v: setattr(self.be, 'person_on', v))
        self.rotor = QtWidgets.QCheckBox('Rotor on')
        self.rotor.toggled.connect(lambda v: setattr(self.be, 'rotor_on', v))
        bar.addWidget(self.person)
        bar.addWidget(self.rotor)
        bar.addStretch(1)
        self.status = QtWidgets.QLabel('')
        self.status.setStyleSheet('font-size: 14px; font-weight: bold;')
        bar.addWidget(self.status)
        lay.addLayout(bar)

        # ---- plots
        glw = pg.GraphicsLayoutWidget()
        lay.addWidget(glw, 1)
        self.p_pat = glw.addPlot(title='Antenna pattern (dBi, horizon cut)')
        self.p_pat.setAspectLocked(True)
        self.p_pat.hideAxis('bottom')
        self.p_pat.hideAxis('left')
        self.p_pat.setRange(xRange=(-1.15, 1.15), yRange=(-1.15, 1.15))
        for r_db in (-20, -10, 0, 10):
            rr = (r_db - R_MIN) / (R_MAX - R_MIN)
            t = np.linspace(0, 2 * np.pi, 120)
            self.p_pat.plot(rr * np.cos(t), rr * np.sin(t), pen=pg.mkPen('#bbb', width=1))
            ti = pg.TextItem(f'{r_db}', color='#888', anchor=(0, 1))
            ti.setPos(rr * 0.71, rr * 0.71)
            self.p_pat.addItem(ti)
        self.c_pat = self.p_pat.plot(pen=pg.mkPen('#d62728', width=3))
        self.c_omni = self.p_pat.plot(pen=pg.mkPen('#888', width=1, style=QtCore.Qt.DashLine))
        self.mk = self.p_pat.plot(symbol='o', symbolBrush='b', pen=None)
        self.mk_b = self.p_pat.plot(symbol='s', symbolBrush='m', pen=None)
        self.p_j = glw.addPlot(title='SIR: wanted router over interferer (dB)')
        self.c_j = self.p_j.plot(pen=pg.mkPen('#1f77b4', width=2))
        self.p_j.setLabel('bottom', 'ticks')
        self.p_j.showGrid(x=True, y=True, alpha=0.3)
        self.p_act = glw.addPlot(title='Activity by beam (dB over empty room)')
        self.bars = pg.BarGraphItem(x=np.arange(6), height=np.zeros(6), width=0.6, brush='#2ca02c')
        self.p_act.addItem(self.bars)
        self.p_act.setYRange(0, 20)
        self.p_act.getAxis('bottom').setTicks([[(i, f'{d}\u00b0') for i, d in enumerate(self.be.beam_deg)]])
        glw.nextRow()
        self.p_spec = glw.addPlot(title='Rotor spectrum (dB over median)')
        self.c_spec = self.p_spec.plot(pen=pg.mkPen('k', width=1))
        self.comb_lines = []
        self.p_spec.setXRange(0, 400)
        self.p_spec.setLabel('bottom', 'Hz')
        self.p_spec.showGrid(x=True, y=True, alpha=0.3)
        self.p_par = glw.addPlot(title='Communication vs sensing trade-off')
        self.p_par.setLabel('bottom', 'SIR (dB)')
        self.p_par.setLabel('left', 'echo / direct (dB re 1 m\u00b2)')
        self.s_all = pg.ScatterPlotItem(size=3, pen=None, brush=pg.mkBrush('#ccc'))
        self.p_par.addItem(self.s_all)
        self.c_front = self.p_par.plot(pen=pg.mkPen('b', width=2))
        self.s_now = self.p_par.plot(symbol='o', symbolSize=14, symbolBrush='r', pen=None)
        self.p_par.showGrid(x=True, y=True, alpha=0.3)
        self.txt = glw.addLabel('', colspan=1)
        self._first = True
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.step)

    def on_mode(self, mode: Mode) -> None:
        self.be.set_mode(mode)
        self.auto.setChecked(False)

    def step(self) -> None:
        d = self.be.tick()
        self.draw(d)

    def draw(self, d: dict) -> None:
        x, y = polar_xy(d['angles'], d['pattern_db'])
        self.c_pat.setData(x, y)
        ox, oy = polar_xy(d['angles'], self.be.sim.pattern_db(self.be.omni))
        self.c_omni.setData(ox, oy)
        for a, m in zip(d['doa'], (self.mk, self.mk_b)):
            th = np.deg2rad(a)
            m.setData([1.05 * np.cos(th)], [1.05 * np.sin(th)])
        self.c_j.setData(np.arange(len(d['j_hist'])), d['j_hist'])
        self.bars.setOpts(height=[max(d['activity'][b], 0) for b in self.be.beam_deg])
        self.c_spec.setData(d['spec_f'], d['spec_db'])
        for l in self.comb_lines:
            self.p_spec.removeItem(l)
        self.comb_lines = []
        if d['comb_detected']:
            for h in range(1, 5):
                l = pg.InfiniteLine(pos=h * d['comb_f0'], angle=90, pen=pg.mkPen('r', width=1, style=QtCore.Qt.DotLine))
                self.p_spec.addItem(l)
                self.comb_lines.append(l)
        sir_all, sens_all = d['pareto_all']
        if self._first:
            self.s_all.setData(sir_all[::4], sens_all[::4])
            self._first = False
        self.c_front.setData(d['pareto_sir'], d['pareto_sens'])
        self.s_now.setData([d['pareto_now'][0]], [d['pareto_now'][1]])
        for m, b in self.btns.items():
            b.setChecked(m == d['mode'])
        for box, val in ((self.person, self.be.person_on), (self.rotor, self.be.rotor_on), (self.auto, self.be.auto)):
            box.blockSignals(True)
            box.setChecked(val)
            box.blockSignals(False)
        st = ' '.join(str(c) for c in index_to_state(d['state']))
        self.status.setText(f"mode {d['mode'].value.upper()}   state [{st}]   SIR {d['j_db']:.1f} dB   "
                            f"loss {d['loss_pct']:.1f}%   comb {d['comb_db']:.1f} dB"
                            f"{' DETECTED at %.0f Hz' % d['comb_f0'] if d['comb_detected'] else ''}")
        self.txt.setText('Simulated room.\nModel data,\nnot measurements.', color='#a00')

    def start(self, ms: int = 300) -> None:
        self.timer.start(ms)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--smoke', action='store_true', help='headless run that saves dashboard/out/smoke.png')
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--model', choices=['nec', 'ems', 'ems_15'], default='nec', help='antenna model of the simulated room: nec, ems (openEMS 2 mm) or ems_15 (openEMS 1.5 mm)')
    a = ap.parse_args()
    if a.smoke:
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        os.environ.setdefault('QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts'))
    app = QtWidgets.QApplication(sys.argv)
    be = SimBackend(seed=a.seed, model=a.model)
    w = Window(be)
    if a.smoke:
        be.person_on = True
        be.rotor_on = True
        for i in range(14):
            w.step()
            app.processEvents()
        out = ROOT / 'dashboard' / 'out'
        out.mkdir(exist_ok=True)
        w.show()
        app.processEvents()
        w.grab().save(str(out / 'smoke.png'))
        print('saved', out / 'smoke.png', '| mode', be.mode.value, flush=True)
        os._exit(0)  # Qt's offscreen teardown can crash on exit; the work is done and saved
    w.show()
    w.start()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
