"""Two-pass build: render, find each chapter's page, re-render with TOC page numbers, merge cover + body."""
import json, re, subprocess, sys
from pathlib import Path
from pypdf import PdfReader, PdfWriter

HERE = Path(__file__).parent
B = HERE / "build"
OUT = HERE / "Home-AI-Data-Center-Blueprint.pdf"

def run(*a):
    subprocess.run(a, check=True, cwd=HERE)

def find_pages(pdf):
    texts = [p.extract_text().lower() for p in PdfReader(pdf).pages]
    keys = [f"{i:02d}" for i in range(17)] + list("ABCD")
    pages = {}
    for k in keys:
        if k.isdigit():  # chapter opener = "Chapter NN" followed by its level badge
            rx = rf"chapter {k}\s*(beginner|intermediate|advanced)"
        else:
            rx = rf"appendix {k.lower()}\s*" + {"A": "checklists", "B": "command", "C": "troubleshooting", "D": "glossary"}[k]
        hit = next((i + 1 for i, t in enumerate(texts) if re.search(rx, t)), None)
        if hit is None:
            sys.exit(f"could not locate {needle}")
        pages[k] = hit
    return pages

run(sys.executable, "build.py")
run("node", "render.js", "build/book.html", "build/body.pdf", "body")
pages = find_pages(B / "body.pdf")
(B / "pages.json").write_text(json.dumps(pages))
run(sys.executable, "build.py", "build/pages.json")
run("node", "render.js", "build/book.html", "build/body.pdf", "body")
run("node", "render.js", "build/book.html", "build/cover.pdf", "cover")
assert find_pages(B / "body.pdf") == pages, "pagination changed between passes"
w = PdfWriter()
for f in ("cover.pdf", "body.pdf"):
    for pg in PdfReader(B / f).pages:
        w.add_page(pg)
w.add_metadata({"/Title": "The Home AI Data Center Blueprint", "/Subject": "Building a private open-source AI data center for a small business"})
w.write(OUT)
print(pages, "->", OUT, len(w.pages), "pages")
