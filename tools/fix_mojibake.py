"""Repair UTF-8 text that was decoded as cp1252 and saved again as UTF-8 ("formulaciÃ³n").

    .venv\\Scripts\\python.exe tools\\fix_mojibake.py            # report only
    .venv\\Scripts\\python.exe tools\\fix_mojibake.py --write    # repair in place

Only lines that contain the telltale 'Ã' or 'Â' are touched, and only if the round trip
(cp1252 -> utf-8) succeeds; anything else is left alone and reported.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP = {'.git', '.venv', '.venv-ems', 'refs', 'node_modules', '__pycache__', '.pytest_cache', '.hypothesis'}
EXT = {'.md', '.py', '.json', '.txt', '.ps1', '.yml', '.c', '.h'}


def fix_line(line: str) -> str | None:
    if 'Ã' not in line and 'Â' not in line:
        return None
    try:
        out = line.encode('cp1252').decode('utf-8')
        return out if out != line else None
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    # mixed line: correct text first, damaged text appended. Repair from the first damaged character on.
    i = min(k for k in (line.find('Ã'), line.find('Â')) if k >= 0)
    try:
        return line[:i] + line[i:].encode('cp1252').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        return None


def main() -> None:
    write = '--write' in sys.argv
    n_files = n_lines = 0
    for p in ROOT.rglob('*'):
        if not p.is_file() or p.suffix not in EXT or any(part in SKIP for part in p.parts):
            continue
        if p.name == 'fix_mojibake.py':
            continue
        try:
            text = p.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            continue
        lines = text.split('\n')
        changed = False
        for i, ln in enumerate(lines):
            new = fix_line(ln)
            if new is not None:
                lines[i] = new
                n_lines += 1
                changed = True
            elif 'Ã' in ln or 'Â' in ln:
                print(f'cannot repair {p.relative_to(ROOT)}:{i + 1}: {ln[:80]}')
        if changed:
            n_files += 1
            print(('fixed  ' if write else 'would fix  ') + str(p.relative_to(ROOT)))
            if write:
                p.write_text('\n'.join(lines), encoding='utf-8', newline='')
    print(f'{n_lines} lines in {n_files} files')


if __name__ == '__main__':
    main()
