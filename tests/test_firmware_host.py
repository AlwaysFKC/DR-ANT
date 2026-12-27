"""Builds and runs the firmware's host tests with zig cc (pip package `ziglang`) when available.

They check that protocol.c reproduces the Python reference frames byte for byte, that
ant_ctrl.c control words match dr_ant/antenna.py, and that cmd.c parses every command.
"""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / 'firmware' / 'csi-probe' / 'host_test'
MAIN = ROOT / 'firmware' / 'csi-probe' / 'main'

zig = pytest.importorskip('ziglang', reason='pip install ziglang to build the C host tests')


def _build_and_run(tmp_path, name, sources, extra=()):
    exe = tmp_path / f'{name}.exe'
    cmd = [sys.executable, '-m', 'ziglang', 'cc', '-Wall', '-Wextra', '-Werror', f'-I{MAIN}', *extra,
           str(HOST / f'{name}.c'), *[str(MAIN / s) for s in sources], '-o', str(exe)]
    b = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    assert b.returncode == 0, b.stderr
    r = subprocess.run([str(exe)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


def test_protocol_c_matches_python_reference(tmp_path):
    assert 'all protocol checks passed' in _build_and_run(tmp_path, 'test_protocol', ['protocol.c'])


def test_vectors_header_is_current(tmp_path):
    before = (HOST / 'vectors.h').read_text()
    r = subprocess.run([sys.executable, str(ROOT / 'tools' / 'gen_vectors.py')], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (HOST / 'vectors.h').read_text() == before, 'vectors.h changed: re-run tools/gen_vectors.py and commit'


def test_antenna_control_and_commands(tmp_path):
    out = _build_and_run(tmp_path, 'test_cmd', ['cmd.c', 'ant_ctrl.c'], extra=[f'-I{HOST / "stubs"}'])
    assert 'all ant_ctrl/cmd checks passed' in out
