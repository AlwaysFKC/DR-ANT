"""Build the DR-ANT proposal from content.md + team.json and check the contest rules.

    .venv\\Scripts\\python.exe proposal\\build.py            # draft: placeholders only warn
    .venv\\Scripts\\python.exe proposal\\build.py --final    # submission: placeholders are errors

Outputs (proposal/out/): DR-ANT_proposal.docx, DR-ANT_proposal.pdf, preview/page-N.png (git-ignored).
The PDF is produced by MS Word through COM, so this script runs on Windows with Word installed.

Checks (contest rules, 2027 IEEE AP-S SDC):
  - at most 4 pages
  - every text span in Times New Roman, 12 pt (sub/superscripts of up to 4 characters excepted)
  - bill of materials: items add up to the stated total, and the total is below US$1,500
  - no unfilled [placeholder] in team.json (error with --final, warning otherwise)
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'
DOCX = OUT / 'DR-ANT_proposal.docx'
PDF = OUT / 'DR-ANT_proposal.pdf'
FONT = 'Times New Roman'
SIZE = 12
MAX_PAGES = 4
BUDGET = 1500
TEXT_WIDTH_IN = 7.1

INLINE = re.compile(r'(\*\*[^*]+\*\*|~[^~]+~|\^[^^]+\^|\*[^*]+\*)')


# ----------------------------------------------------------------------------- docx helpers
def new_document():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.left_margin = sec.right_margin = Inches(0.7)
    sec.top_margin = sec.bottom_margin = Inches(0.6)
    st = doc.styles['Normal']
    st.font.name = FONT
    st.font.size = Pt(SIZE)
    st.element.rPr.rFonts.set(qn('w:eastAsia'), FONT)
    pf = st.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing = 1.0
    return doc


def add_runs(p, text):
    for tok in INLINE.split(text):
        if not tok:
            continue
        if tok.startswith('**') and tok.endswith('**') and len(tok) > 4:
            p.add_run(tok[2:-2]).bold = True
        elif tok.startswith('~') and tok.endswith('~') and len(tok) > 2:
            p.add_run(tok[1:-1]).font.subscript = True
        elif tok.startswith('^') and tok.endswith('^') and len(tok) > 2:
            p.add_run(tok[1:-1]).font.superscript = True
        elif tok.startswith('*') and tok.endswith('*') and len(tok) > 2:
            p.add_run(tok[1:-1]).italic = True
        else:
            p.add_run(tok)


def paragraph(doc, text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=2, keep_next=False):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.keep_with_next = keep_next
    add_runs(p, text)
    return p


def heading(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.keep_with_next = True
    p.add_run(text).bold = True


def figure(doc, path, caption):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Inches(TEXT_WIDTH_IN - 0.05))
    paragraph(doc, caption, after=3)


def table(doc, caption, widths, rows):
    paragraph(doc, caption, align=WD_ALIGN_PARAGRAPH.CENTER, after=1, keep_next=True)
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    mar = OxmlElement('w:tblCellMar')
    for side, w in (('top', 0), ('bottom', 0), ('left', 50), ('right', 50)):
        e = OxmlElement(f'w:{side}')
        e.set(qn('w:w'), str(w))
        e.set(qn('w:type'), 'dxa')
        mar.append(e)
    t._tbl.tblPr.append(mar)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = t.cell(i, j)
            cell.width = Inches(widths[j])
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            if i == 0:
                p.add_run(val).bold = True
            else:
                add_runs(p, val)
    doc.add_paragraph()


# ----------------------------------------------------------------------------- content.md
def load_content(team):
    raw = (HERE / 'content.md').read_text(encoding='utf-8')
    raw = re.sub(r'<!--.*?-->', '', raw, flags=re.S)
    raw = re.sub(r'\{(\w+)\}', lambda m: team.get(m.group(1), m.group(0)), raw)
    return raw.splitlines()


def parse(lines):
    """Yield blocks: (kind, payload)."""
    blocks, buf, i, section = [], [], 0, ''

    def flush():
        if buf:
            blocks.append(('ref' if section == 'References' else 'para', ' '.join(buf)))
            buf.clear()

    while i < len(lines):
        s = lines[i].strip()
        if not s:
            flush()
        elif s.startswith('# '):
            flush()
            blocks.append(('title', s[2:]))
        elif s.startswith('## '):
            flush()
            section = s[3:]
            blocks.append(('heading', section))
        elif s.startswith('@byline '):
            flush()
            blocks.append(('byline', s[8:]))
        elif s.startswith('!['):
            flush()
            m = re.match(r'!\[(.*)\]\((.*)\)', s)
            blocks.append(('figure', (m.group(1), HERE / m.group(2))))
        elif s.startswith('Table:'):
            flush()
            cap, widths = s[6:].split('|')
            rows = []
            while i + 1 < len(lines) and lines[i + 1].strip().startswith('|'):
                i += 1
                rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')])
            blocks.append(('table', (cap.strip(), [float(w) for w in widths.split(',')], rows)))
        elif section == 'References':
            flush()
            buf.append(s)
            flush()
        else:
            buf.append(s)
        i += 1
    flush()
    return blocks


def render(blocks):
    doc = new_document()
    bom = None
    for kind, val in blocks:
        if kind == 'title':
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run(val).bold = True
        elif kind == 'byline':
            paragraph(doc, val, align=WD_ALIGN_PARAGRAPH.CENTER, after=4)
        elif kind == 'heading':
            heading(doc, val)
        elif kind == 'para':
            paragraph(doc, val)
        elif kind == 'ref':
            paragraph(doc, val, align=WD_ALIGN_PARAGRAPH.LEFT, after=0)
        elif kind == 'figure':
            cap, path = val
            if not path.exists():
                raise SystemExit(f'missing figure {path} (run sim/proposal_figs.py)')
            figure(doc, path, cap)
        elif kind == 'table':
            cap, widths, rows = val
            table(doc, cap, widths, rows)
            if 'Bill of materials' in cap:
                bom = rows
    OUT.mkdir(exist_ok=True)
    doc.save(DOCX)
    return bom


# ----------------------------------------------------------------------------- PDF + checks
def to_pdf():
    ps = (f"$w = New-Object -ComObject Word.Application; $w.Visible = $false; "
          f"$d = $w.Documents.Open('{DOCX}'); $d.SaveAs([ref]'{PDF}', [ref]17); "
          f"$d.Close([ref]0); $w.Quit()")
    res = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True, timeout=240)
    if not PDF.exists() or res.returncode != 0:
        raise SystemExit(f'Word export failed: {res.stderr.strip()[:400]}')


def check_pdf():
    import pymupdf
    errors = []
    doc = pymupdf.open(PDF)
    pages = doc.page_count
    if pages > MAX_PAGES:
        errors.append(f'{pages} pages (limit {MAX_PAGES})')
    bad_font, bad_size, small = set(), [], 0
    for pg in doc:
        for b in pg.get_text('dict')['blocks']:
            for ln in b.get('lines', []):
                for sp in ln['spans']:
                    txt = sp['text'].strip()
                    if not txt:
                        continue
                    if 'TimesNewRoman' not in sp['font'].replace(' ', ''):
                        bad_font.add(sp['font'])
                    if abs(sp['size'] - SIZE) > 0.1:
                        if len(txt) <= 4:
                            small += 1
                        else:
                            bad_size.append((pg.number + 1, round(sp['size'], 1), txt[:40]))
    if bad_font:
        errors.append(f'fonts other than Times New Roman: {sorted(bad_font)}')
    if bad_size:
        errors.append(f'text not at {SIZE} pt: {bad_size[:5]}')
    prev = OUT / 'preview'
    prev.mkdir(exist_ok=True)
    for old in prev.glob('page-*.png'):
        old.unlink()
    for pg in doc:
        pg.get_pixmap(dpi=80).save(prev / f'page-{pg.number + 1}.png')
    last = doc[-1]
    used = max((b['bbox'][3] for b in last.get_text('dict')['blocks']), default=0) / last.rect.height
    return pages, small, used, errors


def check_bom(rows):
    if not rows:
        return ['bill of materials table not found']
    items = rows[1:-1]
    total_row = rows[-1]
    if total_row[0].lower() != 'total':
        return ["last BOM row must be 'Total'"]
    s = sum(float(r[1].replace(',', '')) for r in items)
    total = float(total_row[1].replace(',', ''))
    errs = []
    if abs(s - total) > 0.5:
        errs.append(f'BOM items add up to {s:.0f}, table says {total:.0f}')
    if total >= BUDGET:
        errs.append(f'BOM total {total:.0f} is not below US${BUDGET}')
    return errs


def main():
    final = '--final' in sys.argv
    team = json.loads((HERE / 'team.json').read_text(encoding='utf-8'))
    missing = [k for k, v in team.items() if v.strip().startswith('[')]
    bom = render(parse(load_content(team)))
    to_pdf()
    pages, small, used, errors = check_pdf()
    errors += check_bom(bom)
    print(f'PDF: {PDF}')
    print(f'pages: {pages} of {MAX_PAGES} (last page {used:.0%} used); sub/superscript spans: {small}')
    if missing:
        msg = f"unfilled team.json fields: {', '.join(missing)}"
        (errors.append(msg) if final else print('WARNING:', msg, '(draft only)'))
    for e in errors:
        print('ERROR:', e)
    print('READY FOR SUBMISSION' if final and not errors else ('OK (draft)' if not errors else 'NOT OK'))
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
