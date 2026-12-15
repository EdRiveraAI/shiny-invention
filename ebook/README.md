# The Home AI Data Center Blueprint (ebook)

Beginner-friendly reference for building a private, open-source AI data center for a small business.

- The finished PDF is not stored in the repository; run `python3 make.py` to produce it locally
- `book.html` — manuscript (placeholders like `{{T_PRO}}` are filled at build time)
- `build.py` — parts lists, cost, power and TCO math; fills placeholders
- `charts.py` — SVG charts and diagrams, drawn from the same data
- `render.js` / `make.py` — two-pass PDF render (real page numbers in the table of contents)

Rebuild: `pip install pypdf && python3 make.py` (needs Node + Playwright + Chromium).
Prices are December 2026 estimates; edit `BOMS` in `build.py` and rebuild to update every table and chart.
