"""
Builds a local proofreading page: each PDF page next to the rows transcribed from it.

    python scripts/make_review.py            # renders missing pages, writes source/review.html
    python scripts/make_review.py --dpi 300  # render resolution (default 300)

Page images go to source/pages/pNN.png and the page to source/review.html. Both stay
local (git-ignored) like the PDF itself. Needs PyMuPDF (`pip install pymupdf`) and
web/node_modules (for the Amiri font files). If source/flags.json exists (written by the
Arabic checks, Phase 3 of docs/arabic-review-plan.md) its flags are shown on the rows,
keyed by "file.txt:line".
"""
import argparse
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_vocab import ROOT, VERB_FORM_LABELS, parse  # noqa: E402

PDF = os.path.join(ROOT, "source", "80_percent.pdf")
PAGES_DIR = os.path.join(ROOT, "source", "pages")
OUT = os.path.join(ROOT, "source", "review.html")
FLAGS = os.path.join(ROOT, "source", "flags.json")
CONJ = os.path.join(ROOT, "data", "pdf", "conjugation.json")
FONT_DIR = "../web/node_modules/@fontsource/amiri/files"  # relative to source/review.html
CONJ_PAGES = (42, 45)


def render_pages(pages, dpi):
    import pymupdf

    os.makedirs(PAGES_DIR, exist_ok=True)
    doc = pymupdf.open(PDF)
    made = 0
    for page in pages:
        out = os.path.join(PAGES_DIR, f"p{page:02d}.png")
        if os.path.exists(out):
            continue
        doc[page - 1].get_pixmap(dpi=dpi).save(out)  # PDF page N is index N-1
        made += 1
    print(f"rendered {made} page(s) at {dpi} dpi -> {PAGES_DIR}")


def ar(text, cls="ar"):
    return f'<span class="{cls}" lang="ar" dir="rtl">{html.escape(text)}</span>'


def word_rows(entries, flags):
    rows = []
    for e in entries:
        flag = flags.get(e["src"], [])
        forms = e.get("forms")
        arabic = (
            "".join(f'<div class="form"><small>{k.replace("_", " ")}</small>{ar(forms[k])}</div>'
                    for k in VERB_FORM_LABELS)
            if forms else ar(e["arabic"])
        )
        flag_html = "".join(f'<li>{html.escape(f)}</li>' for f in flag)
        rows.append(
            f'<tr class="{"flagged" if flag else ""}">'
            f'<td class="src">{html.escape(e["src"])}</td>'
            f'<td class="arcell">{arabic}</td>'
            f'<td>{html.escape(e["english"])}'
            + (f'<ul class="flags">{flag_html}</ul>' if flag else "")
            + "</td>"
            f'<td>{html.escape(e["note"] or "")}</td>'
            f'<td>{e["frequency"] if e["frequency"] is not None else ""}</td>'
            "</tr>"
        )
    return "\n".join(rows)


def conj_rows():
    data = json.load(open(CONJ, encoding="utf-8"))
    rows = []
    for gender in ("masculine", "feminine"):
        for voice, items in data[gender].items():
            if not isinstance(items, list):
                continue
            for r in items:
                cells = "".join(
                    f"<td>{ar(v) if not k.endswith('En') else html.escape(v)}</td>"
                    for k, v in r.items() if isinstance(v, str)
                )
                rows.append(f'<tr><td class="src">{gender} {voice}</td>{cells}</tr>')
    return "\n".join(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dpi", type=int, default=300)
    args = p.parse_args()

    entries = parse()
    vocab_pages = sorted({e["page"] for e in entries})
    pages = vocab_pages + list(range(CONJ_PAGES[0], CONJ_PAGES[1] + 1))
    render_pages(pages, args.dpi)
    flags = json.load(open(FLAGS, encoding="utf-8")) if os.path.exists(FLAGS) else {}

    sections = []
    for page in vocab_pages:
        rows = [e for e in entries if e["page"] == page]
        titles = list(dict.fromkeys(e["section"] for e in rows))
        n_flag = sum(1 for e in rows if flags.get(e["src"]))
        sections.append((page, " · ".join(titles), len(rows), n_flag,
                         '<table><tr><th>source</th><th>arabic</th><th>english</th><th>note</th><th>freq</th></tr>'
                         + word_rows(rows, flags) + "</table>"))
    conj = '<table>' + conj_rows() + '</table>'
    for page in range(CONJ_PAGES[0], CONJ_PAGES[1] + 1):
        sections.append((page, "Verb table (data/pdf/conjugation.json)", 0, 0,
                         conj if page == CONJ_PAGES[0] else "<p>(rows shown on page 42)</p>"))

    nav = "".join(
        f'<a href="#p{pg}" class="{"has-flags" if nf else ""}">{pg}{f" ({nf})" if nf else ""}</a>'
        for pg, _, _, nf, _ in sections
    )
    body = "\n".join(
        f'<section id="p{pg}"><div class="img"><a href="pages/p{pg:02d}.png" target="_blank">'
        f'<img src="pages/p{pg:02d}.png" loading="lazy" alt="PDF page {pg}"></a></div>'
        f'<div class="rows"><h2>Page {pg} <small>{html.escape(title)}'
        f'{f" · {n} rows" if n else ""}{f" · {nf} flagged" if nf else ""}</small></h2>{table}</div></section>'
        for pg, title, n, nf, table in sections
    )
    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Arabic review: PDF vs transcription</title>
<style>
@font-face {{ font-family: Amiri; src: url({FONT_DIR}/amiri-arabic-400-normal.woff2);
  unicode-range: U+0600-06FF, U+0750-077F, U+08A0-08FF, U+FB50-FDFF, U+FE70-FEFF; }}
@font-face {{ font-family: Amiri; src: url({FONT_DIR}/amiri-latin-400-normal.woff2); unicode-range: U+0000-00FF, U+2000-206F; }}
body {{ font: 14px system-ui, sans-serif; margin: 0; color: #1d1d1d; background: #f6f4ef; }}
nav {{ position: sticky; top: 0; z-index: 2; background: #fff; padding: 8px 12px; border-bottom: 1px solid #ddd;
  display: flex; flex-wrap: wrap; gap: 6px; }}
nav a {{ text-decoration: none; padding: 2px 7px; border-radius: 4px; background: #eee; color: #333; }}
nav a.has-flags {{ background: #ffe1b3; }}
section {{ display: grid; grid-template-columns: minmax(0, 46%) minmax(0, 54%); gap: 16px; padding: 16px;
  border-bottom: 3px solid #ccc; }}
.img {{ position: sticky; top: 48px; align-self: start; }}
.img img {{ width: 100%; border: 1px solid #ccc; background: #fff; }}
h2 {{ margin: 0 0 8px; font-size: 18px; }} h2 small {{ font-weight: 400; color: #666; }}
table {{ border-collapse: collapse; width: 100%; background: #fff; }}
td, th {{ border: 1px solid #ddd; padding: 4px 6px; vertical-align: middle; text-align: left; }}
.src {{ font: 11px ui-monospace, monospace; color: #777; white-space: nowrap; }}
.ar {{ font-family: Amiri, serif; font-size: 28px; line-height: 1.8; }}
.arcell {{ text-align: right; }}
.form {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; }}
.form small {{ color: #999; font-size: 11px; }} .form .ar {{ font-size: 24px; }}
tr.flagged {{ background: #fff4e0; }}
.flags {{ margin: 4px 0 0; padding-left: 16px; color: #a04b00; font-size: 12px; }}
</style></head><body>
<nav>{nav}</nav>
{body}
</body></html>
"""
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(doc)
    print(f"wrote {OUT} ({len(entries)} rows, {len(sections)} pages)")


if __name__ == "__main__":
    main()
