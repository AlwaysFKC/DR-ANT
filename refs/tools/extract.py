"""Extract plain text from downloaded references (HTML or PDF) for reading.

Usage: python refs/tools/extract.py <input> <output.txt>
"""
import re
import sys
from pathlib import Path


def from_html(p: Path) -> str:
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(p.read_text(encoding="utf-8", errors="ignore"), "html.parser")
    for tag in soup(["script", "style", "nav", "footer"]):
        tag.decompose()
    return soup.get_text("\n")


def from_pdf(p: Path) -> str:
    from pypdf import PdfReader
    r = PdfReader(str(p))
    return "\n".join((pg.extract_text() or "") for pg in r.pages)


def main():
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    raw = src.read_bytes()[:5]
    text = from_pdf(src) if raw.startswith(b"%PDF") else from_html(src)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    dst.write_text(text, encoding="utf-8")
    print(f"{dst.name}: {len(text)} chars, {text.count(chr(10))} lines")


if __name__ == "__main__":
    main()
