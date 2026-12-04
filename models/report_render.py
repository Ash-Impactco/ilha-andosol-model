"""Shared pieces of the report builder: the number accessor, the block list and its two renderers.

The report is built once as a list of blocks (heading, paragraph, list, table, figure, note) and that one
list is written twice, as Markdown and as PDF, so the two files cannot drift apart.

Every number in the text comes through `Numbers`, which reads it from a file in data/derived, formats it and
logs where it came from. The log becomes Appendix A of the report and the input of the spot-check test.
"""
from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path

import pandas as pd

from common import OUT, RESULTS

ROOT = Path(__file__).resolve().parent.parent
FIGS = ROOT / "figures"


def fnum(v, nd=2):
    """Format one number with nd decimals, a comma for thousands and a plain hyphen for minus."""
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return "none"
    s = f"{float(v):,.{nd}f}"
    if float(s.replace(",", "")) == 0:
        s = s.lstrip("-")
    return s


def fsig(v, sig=2):
    """Format a number to `sig` significant figures (for small quantities such as a gain of 0.00028)."""
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return "none"
    v = float(v)
    if abs(v) < 1e-6:
        return "0"
    nd = min(max(sig - 1 - int(math.floor(math.log10(abs(v)))), 0), 5)      # at most five decimals
    return fnum(round(v, nd), nd)


def pct(v, nd=0):
    return "none" if v is None else f"{fnum(100.0 * float(v), nd)}%"


class Numbers:
    """One accessor for every number in the report. Each call returns 'text [mN]' and logs its source."""

    def __init__(self):
        self.rows = []
        self.res = json.loads(RESULTS.read_text())
        self._csv = {}

    # -- raw access (no logging); used for conditions and for building tables whose source is one file --
    def raw(self, *keys):
        v = self.res
        for k in keys:
            v = v[k] if isinstance(v, list) else v[str(k)]
        return v

    def csv(self, name):
        if name not in self._csv:
            self._csv[name] = pd.read_csv(OUT / name)
        return self._csv[name]

    def cell_raw(self, name, col, **filters):
        d = self.csv(name)
        for k, v in filters.items():
            d = d[d[k] == v]
        if len(d) != 1:
            raise KeyError(f"{name}: {filters} matched {len(d)} rows")
        v = d.iloc[0][col]
        return None if pd.isna(v) else (v.item() if hasattr(v, "item") else v)

    # -- logged access --
    def _log(self, file, selector, value, shown):
        tag = f"m{len(self.rows) + 1}"
        self.rows.append(dict(tag=tag, file=file, selector=json.dumps(selector, ensure_ascii=False),
                              value=json.dumps(value, ensure_ascii=False), shown=shown))
        return tag

    @staticmethod
    def _show(v, nd, as_pct, sep):
        one = (lambda x: pct(x, nd)) if as_pct else (lambda x: fnum(x, nd))
        return sep.join(one(x) for x in v) if isinstance(v, (list, tuple)) else one(v)

    def r(self, *keys, nd=2, as_pct=False, sep=" to "):
        """A value (or list of values) from results.json."""
        v = self.raw(*keys)
        shown = self._show(v, nd, as_pct, sep)
        return f"{shown} [{self._log('data/derived/results.json', {'keys': [str(k) for k in keys]}, v, shown)}]"

    def c(self, name, col, nd=2, as_pct=False, **filters):
        """One cell of a CSV in data/derived."""
        v = self.cell_raw(name, col, **filters)
        shown = self._show(v, nd, as_pct, "")
        return f"{shown} [{self._log('data/derived/' + name, {'filters': filters, 'cols': [col]}, v, shown)}]"

    def cr(self, name, cols, nd=2, as_pct=False, sep=" to ", **filters):
        """Several cells of one CSV row, joined (for example P30 to P90)."""
        v = [self.cell_raw(name, col, **filters) for col in cols]
        shown = self._show(v, nd, as_pct, sep)
        return f"{shown} [{self._log('data/derived/' + name, {'filters': filters, 'cols': list(cols)}, v, shown)}]"

    def table(self, name, note):
        """Register a whole table drawn from one file; returns the tag to put in its caption."""
        return self._log("data/derived/" + name, {"table": note}, None, "table")

    def frame(self):
        return pd.DataFrame(self.rows)


def recheck(row):
    """Re-derive a logged number from its source file (used by the spot-check test)."""
    sel = json.loads(row["selector"])
    if "table" in sel:
        return None
    if row["file"].endswith("results.json"):
        v = json.loads(RESULTS.read_text())
        for k in sel["keys"]:
            v = v[int(k)] if isinstance(v, list) else v[k]
        return v
    d = pd.read_csv(ROOT / row["file"])
    for k, val in sel["filters"].items():
        d = d[d[k] == val]
    assert len(d) == 1
    out = [None if pd.isna(d.iloc[0][c]) else (d.iloc[0][c].item() if hasattr(d.iloc[0][c], "item") else d.iloc[0][c])
           for c in sel["cols"]]
    return out[0] if len(out) == 1 else out


# ---------------------------------------------------------------------------------------
# blocks
# ---------------------------------------------------------------------------------------
class Doc:
    def __init__(self):
        self.blocks = []
        self.n_tab = 0
        self.n_fig = 0

    def h1(self, t): self.blocks.append(("h1", t))
    def h2(self, t): self.blocks.append(("h2", t))
    def h3(self, t): self.blocks.append(("h3", t))
    def p(self, t): self.blocks.append(("p", " ".join(t.split())))
    def note(self, t): self.blocks.append(("note", " ".join(t.split())))
    def ul(self, items): self.blocks.append(("ul", [" ".join(i.split()) for i in items]))
    def ol(self, items): self.blocks.append(("ol", [" ".join(i.split()) for i in items]))
    def pagebreak(self): self.blocks.append(("pagebreak", None))

    def table(self, header, rows, caption, widths=None):
        self.n_tab += 1
        self.blocks.append(("table", dict(header=header, rows=[[str(c) for c in r] for r in rows],
                                          caption=f"Table {self.n_tab}. {' '.join(caption.split())}", widths=widths)))

    def fig(self, filename, caption):
        if not (FIGS / filename).exists():
            raise FileNotFoundError(FIGS / filename)
        self.n_fig += 1
        self.blocks.append(("fig", dict(file=filename, caption=f"Figure {self.n_fig}. {' '.join(caption.split())}")))


# ---------------------------------------------------------------------------------------
# Markdown
# ---------------------------------------------------------------------------------------
def to_markdown(doc: Doc, fig_prefix="../figures/") -> str:
    out = []
    for kind, b in doc.blocks:
        if kind in ("h1", "h2", "h3"):
            out.append("#" * int(kind[1]) + " " + b)
        elif kind == "p":
            out.append(b)
        elif kind == "note":
            out.append("> " + b)
        elif kind == "ul":
            out.append("\n".join("- " + i for i in b))
        elif kind == "ol":
            out.append("\n".join(f"{j}. {i}" for j, i in enumerate(b, 1)))
        elif kind == "table":
            esc = lambda c: c.replace("|", "\\|")
            lines = ["| " + " | ".join(esc(c) for c in b["header"]) + " |", "|" + "---|" * len(b["header"])]
            lines += ["| " + " | ".join(esc(c) for c in r) + " |" for r in b["rows"]]
            out.append(b["caption"] + "\n\n" + "\n".join(lines))
        elif kind == "fig":
            out.append(f"![{b['caption']}]({fig_prefix}{b['file']})\n\n{b['caption']}")
        elif kind == "pagebreak":
            continue
    return "\n\n".join(out) + "\n"


# ---------------------------------------------------------------------------------------
# PDF (reportlab, DejaVu fonts shipped with matplotlib so that Greek letters and accents print)
# ---------------------------------------------------------------------------------------
def _inline(t):
    """Our light markup to reportlab markup: **bold**, `code`, [mN] source tags."""
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`(.+?)`", r'<font name="DejaVuMono" size="-1">\1</font>', t)
    t = re.sub(r"\[(m\d+)\]", r'<font size="-2">[\1]</font>', t)
    return t


def to_pdf(doc: Doc, path: Path, title: str, footer: str):
    import matplotlib
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, PageBreak, Paragraph,
                                    SimpleDocTemplate, Spacer, Table, TableStyle)

    fd = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
    for name, file in [("DejaVu", "DejaVuSans.ttf"), ("DejaVu-Bold", "DejaVuSans-Bold.ttf"),
                       ("DejaVu-Oblique", "DejaVuSans-Oblique.ttf"), ("DejaVu-BoldOblique", "DejaVuSans-BoldOblique.ttf"),
                       ("DejaVuMono", "DejaVuSansMono.ttf")]:
        pdfmetrics.registerFont(TTFont(name, os.path.join(fd, file)))
    pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold", italic="DejaVu-Oblique",
                                  boldItalic="DejaVu-BoldOblique")
    base = ParagraphStyle("base", fontName="DejaVu", fontSize=9, leading=12.5, alignment=TA_LEFT, spaceAfter=5)
    st = dict(
        p=base,
        h1=ParagraphStyle("h1", parent=base, fontName="DejaVu-Bold", fontSize=16, leading=20, spaceAfter=8),
        h2=ParagraphStyle("h2", parent=base, fontName="DejaVu-Bold", fontSize=12.5, leading=16, spaceBefore=10, spaceAfter=5),
        h3=ParagraphStyle("h3", parent=base, fontName="DejaVu-Bold", fontSize=10, leading=13, spaceBefore=6, spaceAfter=3),
        note=ParagraphStyle("note", parent=base, fontName="DejaVu-Bold", borderColor=colors.black, borderWidth=0.8,
                            borderPadding=5, spaceBefore=6, spaceAfter=10),
        cap=ParagraphStyle("cap", parent=base, fontName="DejaVu-Oblique", fontSize=8, leading=10.5, spaceAfter=3),
        cell=ParagraphStyle("cell", parent=base, fontSize=7.3, leading=9.2, spaceAfter=0),
        head=ParagraphStyle("head", parent=base, fontName="DejaVu-Bold", fontSize=7.3, leading=9.2, spaceAfter=0),
    )
    margin = 18 * mm
    width = A4[0] - 2 * margin
    flow = []
    for kind, b in doc.blocks:
        if kind in ("h1", "h2", "h3", "p", "note"):
            flow.append(Paragraph(_inline(b), st[kind]))
        elif kind in ("ul", "ol"):
            items = [ListItem(Paragraph(_inline(i), st["p"]), leftIndent=14) for i in b]
            flow.append(ListFlowable(items, bulletType="bullet" if kind == "ul" else "1", bulletFontName="DejaVu",
                                     bulletFontSize=8, leftIndent=14, start="•" if kind == "ul" else None))
            flow.append(Spacer(1, 4))
        elif kind == "table":
            ncol = len(b["header"])
            if b["widths"]:
                w = [width * x / sum(b["widths"]) for x in b["widths"]]
            else:
                longest = [max([len(b["header"][j])] + [len(r[j]) for r in b["rows"]]) for j in range(ncol)]
                share = [min(max(x, 6), 42) for x in longest]
                w = [width * x / sum(share) for x in share]
            data = [[Paragraph(_inline(c), st["head"]) for c in b["header"]]]
            data += [[Paragraph(_inline(c), st["cell"]) for c in r] for r in b["rows"]]
            t = Table(data, colWidths=w, repeatRows=1)
            t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.black), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                   ("LINEBELOW", (0, 0), (-1, 0), 1.0, colors.black),
                                   ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                                   ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
            flow.append(Paragraph(_inline(b["caption"]), st["cap"]))
            flow.append(t)
            flow.append(Spacer(1, 8))
        elif kind == "fig":
            img = ImageReader(str(FIGS / b["file"]))
            iw, ih = img.getSize()
            wpt = min(width, 0.92 * width)
            hpt = wpt * ih / iw
            max_h = 105 * mm
            if hpt > max_h:
                wpt, hpt = wpt * max_h / hpt, max_h
            flow.append(KeepTogether([Image(str(FIGS / b["file"]), width=wpt, height=hpt),
                                      Paragraph(_inline(b["caption"]), st["cap"]), Spacer(1, 6)]))
        elif kind == "pagebreak":
            flow.append(PageBreak())

    def on_page(canvas, d):
        canvas.saveState()
        canvas.setFont("DejaVu", 7)
        canvas.drawString(margin, 10 * mm, footer)
        canvas.drawRightString(A4[0] - margin, 10 * mm, f"Page {d.page}")
        canvas.restoreState()

    SimpleDocTemplate(str(path), pagesize=A4, leftMargin=margin, rightMargin=margin, topMargin=16 * mm,
                      bottomMargin=18 * mm, title=title, author="Ilha Carbon planning model").build(
        flow, onFirstPage=on_page, onLaterPages=on_page)


def pdf_text(path: Path) -> str:
    import pdfplumber
    with pdfplumber.open(str(path)) as pdf:
        return "\n".join((pg.extract_text() or "") for pg in pdf.pages)
