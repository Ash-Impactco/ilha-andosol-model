"""Build site/: a static technical site made only from files that git can see (review step 5).

Pages: a landing page with the five headline findings; the guide and the explorer, copied unchanged; the full report
as a web page with the PDF; methods (what each model does as its code documents it, the PHREEQC input of the central
case with the feedstock composition withheld, the statistical approach, and where each part meets the protocol);
parameters and priors; every figure with the tables behind it; validation; assumptions, decisions, limits and the
review; the lab plan and the field templates; a screening of other carbon removal options on Azorean land (the
text, drawing and area tool are in models/other_options_page.py); the protocol checklist; the references with their DOIs.

Rules the builder enforces and fails on:
  * sources come only from `git ls-files --cached --others --exclude-standard`, so nothing ignored (data/raw,
    data/derived/private) can be copied;
  * every page carries a robots noindex tag; robots.txt disallows everything; vercel.json adds an X-Robots-Tag header;
  * every local link resolves; no page loads anything from another host; no page holds a local folder path;
  * the finished folder passes the name and raw-value scan of tests/test_nda.py.

site/ is tracked in git since DECISIONS D25 (it is still rebuilt from the repository, never edited by hand).
Since D28 the repository is public, so these pages are too; since D29 the hosted copy is open to anyone as well.
site/.vercel, the link to a hosting project, is not tracked and survives a rebuild. Deployment is a separate,
explicit step that the owner takes; nothing here touches the network.

Planning model, not a carbon claim: nothing on the site is measured or creditable removal.
"""
from __future__ import annotations

import ast
import html
import importlib.util
import inspect
import json
import re
import shutil
import struct
import subprocess
from datetime import date
from pathlib import Path

import pandas as pd

import case_study_page
import other_options_page
from build_report import NAME, headline_findings
from common import FEEDSTOCK_LABEL, OUT, ROOT, load_config, load_results

SITE = ROOT / "site"
ROBOTS = "noindex, nofollow, noarchive"
TAG = re.compile(r" \[[a-z]\d+\]")              # source tags of the report, such as [m12]
KEEP = {".vercel"}
VISIBLE: set = set()
PAGES: list = []

NAV = [("index.html", "Home"), (case_study_page.FILE, "Case study"), ("guide.html", "Guide"), ("explorer.html", "Explorer"), ("report.html", "Report"),
       ("methods.html", "Methods"), ("parameters.html", "Parameters"), ("results.html", "Results"),
       ("validation.html", "Validation"), ("assumptions.html", "Assumptions"), ("decisions.html", "Decisions"),
       ("limitations.html", "Limits"), ("review.html", "Review"), ("lab-and-field.html", "Lab and field"),
       (other_options_page.FILE, "Other options"), ("requirements.html", "Protocol checklist"), ("references.html", "References")]

DESCRIBE = [
    (case_study_page.FILE, "Case study", "The work on one page, for readers new to it: the problem, the four models, the two main "
     "findings with their figures, what to measure first and the other options for Azorean land, with links into this site."),
    ("guide.html", "Guide", "For readers who are not specialists: the five findings with the evidence behind each, the story of one tonne "
     "of basalt, the protocol checklist with a status for every requirement, two scenarios side by side, what to measure first, "
     "and the planned lab tests with a place to enter measured results. One offline file."),
    ("explorer.html", "Explorer", "The slider model: detectability, cation fate, downstream losses, net removal under both readings of "
     "where removal is counted and eight readings of the acid correction, value of information, lab predictions. One offline file."),
    ("report.html", "Report", "The full assessment as a web page; every number carries a tag that Appendix A traces to the file and code "
     "that produced it. The same report as a PDF is linked at the top of that page."),
    ("summary.html", "One-page summary", "The short summary that is written with the report."),
    ("methods.html", "Methods", "What each model does, the PHREEQC set-up with its input file, the statistical approach (power analysis, "
     "Monte Carlo, Sobol indices, value of information) and where each part meets the protocol."),
    ("parameters.html", "Parameters and priors", "Every prior with its distribution, range, units and source, and the soil and feedstock "
     "parameter tables."),
    ("results.html", "Results", "Every figure at full resolution with its caption, and the derived tables behind the figures as CSV files."),
    ("validation.html", "Validation", "Test results, mass-balance checks and the comparison against published studies."),
    ("assumptions.html", "Assumptions", "The assumptions log (A1 onwards), each with its reason."),
    ("decisions.html", "Decisions", "The decisions log (D1 onwards), including conflicts between local data and the literature."),
    ("limitations.html", "Limits", "The three assumptions that matter most and the other limits of the model."),
    ("review.html", "Review", "The independent review: what was checked, what was wrong, and the log of every fix."),
    ("lab-and-field.html", "Lab plan and field templates", "The lab test plan, and the templates in which lab and field results are "
     "entered so that the model can be updated."),
    (other_options_page.FILE, "Other options", "A desk screening, kept apart from the model: what else could remove carbon on Azorean "
     "land, or avoid an emission, beside rock on pasture. A drawing of the island shows where each option sits, a case study from São "
     "Miguel applies the published ranges, and an area tool lets the reader change the areas. Every figure links to its source."),
    ("requirements.html", "Protocol checklist", "Requirement by requirement: what the protocol asks and how the plan meets it."),
    ("references.html", "References", "Every source used, with its DOI where one exists."),
    ("readme.html", "Repository guide", "How the repository is laid out and how to rerun everything."),
]

FALLBACK_CAPTIONS = {
    "fig_m1_power_vs_rate.png": "Model 1: chance of detecting dissolution with titanium as the tracer against application rate, by soil "
                                "parent material (30 samples, CV 15%, 0-10 cm; one-tailed test, alpha 0.05).",
    "fig_m1_prior_power.png": "Model 1: power depends on the unknown tracer level of the soil. Smallest detectable dissolved fraction "
                              "(80% power) and power to detect a dissolved fraction of 0.25 at 40 t/ha with 35 samples, as cumulative "
                              "shares of the prior soils.",
    "fig_m2_emulator_cv.png": "Model 2: the emulator against held-out PHREEQC column runs, five-fold cross-validation, years 1, 10 and 30.",
    "fig_m2_fill_then_spill.png": "Model 2, hypercube runs: share exported below 60 cm against cations released relative to the acid "
                                  "capacity of 0-60 cm (the exchange sites fill before charge passes to depth).",
    "fig_m2_method_b.png": "Model 2: Method B efficiency factor on rock plots by reporting year, 40 t/ha, pasture.",
    "fig_stats_allocation.png": "Trial statistics: power (share of simulated trials significant) for different allocations of samples.",
}

STEP_OF = [("fig_m1_", "model1_", "Model 1: detectability"), ("fig_stats_", "stats_", "Trial statistics"),
           ("fig_m2_", "model2_", "Model 2: cation fate (PHREEQC column and emulator)"), ("fig_m3_", "model3_", "Model 3: river and ocean"),
           ("fig_m4_", "model4_", "Model 4: net removal, sensitivity and value of information"), ("fig_lab_", "lab_", "Lab simulator"),
           ("fig_update_", "update_", "Field-data updater (self-test on synthetic data)"),
           ("fig_rc_", "rockchar_", "Proton budget, biochar and rock-char")]

MODULES = ["model1_detectability", "trial_statistics", "model2_cation_fate", "carbonate", "model3_downstream", "model4_net_removal",
           "first_measurements", "rockchar", "ledger_check", "lab_simulator", "update_with_field_data"]

PROTOCOL_MAP = [
    ("Where removal is counted", "Section 8.3 (near-field zone) and its guidance G-3HE8-0",
     "Two readings, each labelled wherever a number appears: base-cation charge that has crossed 20 cm, the near-field zone of an "
     "untilled pasture sampled to 20 cm, and alkalinity leaving the 60 cm model column (decision D20)."),
    ("Net CO2e stored", "Equation 4",
     "Model 4 works through the terms of the equation for every Monte Carlo draw. Section 2 of the report and the protocol checklist "
     "say how each term is treated and which are assumptions."),
    ("Which percentile is reported", "Section 8.3.1.2",
     "Every quantity is given at planning P30, P50 and P90. The soil-balance variant subtracts 0.5244 standard errors, the 30th "
     "percentile of a normal estimate, and is floored at zero."),
    ("Transport below the sampling depth", "Section 10.4.5.4",
     "The model reports how much of the charge that crossed 20 cm has also left 60 cm in each year. That delay is reported for "
     "information and does not change what is counted at 20 cm."),
    ("Weathering by acids other than carbonic acid", "Section 10.4.5.7 (slurry pH screen at 5.2; Methods A, B and C; Equation 29; "
     "default pCO2 of 4,000 µatm unsaturated and 50,000 µatm saturated)",
     "Eight readings of the correction are run. The headline is Method B at in-situ pH applied to the flux that leaves; a stricter "
     "variant counts only the bicarbonate the column itself carries. Avoided acid export is reported and not counted (decisions "
     "D20 and D22)."),
    ("Number of samples", "Appendix 3", "Model 1 and the trial statistics give the sample numbers and the power of the planned layout."),
    ("River and ocean losses", "River and Ocean Losses Module v1.0", "Model 3 gives the river and ocean efficiency with its distribution."),
    ("Feedstock", "Rock and Mineral Feedstock Characterization Module v1.2",
     "The feedstock parameter table holds derived planning values only; the analysis itself is under a non-disclosure agreement."),
]

CSS = """*{box-sizing:border-box}
body{font:16px/1.55 system-ui,-apple-system,"Segoe UI",Helvetica,Arial,sans-serif;color:#000;background:#fff;margin:0}
header,main,footer{max-width:1060px;margin:0 auto;padding:0 20px}
header{padding-top:14px;border-bottom:2px solid #000}
header .t{font-weight:700}
nav{display:flex;flex-wrap:wrap;gap:4px 14px;padding:8px 0 10px;font-size:14px}
a{color:#000}
nav a{text-decoration:none;border-bottom:1px solid transparent}
nav a:hover,nav a.on{border-bottom-color:#000}
nav a.on{font-weight:700}
h1{font-size:26px;line-height:1.25;margin:26px 0 10px}
h2{font-size:21px;margin:30px 0 8px;border-bottom:1px solid #000;padding-bottom:3px}
h3{font-size:17px;margin:22px 0 6px}
h4,h5,h6{font-size:15px;margin:16px 0 4px}
p,li,blockquote{max-width:84ch}
blockquote{margin:12px 0;padding:2px 14px;border-left:3px solid #000}
.notice{border:2px solid #000;padding:10px 14px;margin:16px 0;max-width:88ch}
.note{font-size:14px;color:#333}
.tw{overflow-x:auto;margin:12px 0}
table{border-collapse:collapse;font-size:13.5px}
th,td{border:1px solid #777;padding:4px 7px;text-align:left;vertical-align:top}
th{background:#eee}
pre{border:1px solid #777;padding:10px;overflow-x:auto;font:13px/1.45 ui-monospace,Menlo,Consolas,monospace;white-space:pre-wrap;max-width:100%}
code{font:13px ui-monospace,Menlo,Consolas,monospace;background:#f2f2f2;padding:0 3px}
figure{margin:22px 0}
figure img{max-width:100%;height:auto;border:1px solid #777}
figcaption{font-size:14px;margin-top:4px;max-width:88ch}
.toc{font-size:14px;border:1px solid #777;padding:8px 14px;max-width:72ch}
.toc ul{margin:4px 0;padding-left:18px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:12px;margin:12px 0}
.card{border:1px solid #000;padding:10px 14px}
.card h3{margin:0 0 4px}
.card p{margin:4px 0}
footer{border-top:1px solid #000;margin-top:40px;padding-top:10px;padding-bottom:30px;font-size:13px;color:#333}
@media print{nav{display:none}}
"""


# --------------------------------------------------------------------------------------- sources
def visible_files() -> set:
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT, capture_output=True,
                         text=True, check=True).stdout
    return {f for f in out.split("\n") if f}


def src(rel) -> Path:
    """A source file, but only if git can see it (tracked, or untracked and not ignored)."""
    rel = str(rel)
    if rel not in VISIBLE or rel.startswith(("data/raw/", "data/derived/private/", "site/")) or not (ROOT / rel).is_file():
        raise SystemExit(f"build_site: {rel} is not a file git can see (ignored or missing); it is not published")
    return ROOT / rel


def read(rel) -> str:
    return src(rel).read_text(encoding="utf-8")


def copy(rel, dest) -> None:
    (SITE / dest).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src(rel), SITE / dest)


# --------------------------------------------------------------------------------------- small Markdown subset -> HTML
def esc(s) -> str:
    return html.escape(str(s), quote=False)


LINKS = {"ASSUMPTIONS.md": "assumptions.html", "DECISIONS.md": "decisions.html", "REVIEW.md": "review.html", "README.md": "readme.html",
         "lab_test_plan.md": "lab-and-field.html", "protocol_requirements.md": "requirements.html", "summary.md": "summary.html",
         "explorer.html": "explorer.html", "guide.html": "guide.html", NAME + ".pdf": NAME + ".pdf", NAME + ".md": "report.html"}
CODE = re.compile(r"`([^`]+)`")
MDLINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
BOLD = re.compile(r"\*\*(.+?)\*\*")
DOI = re.compile(r"(?:\bdoi:\s?|https?://(?:dx\.)?doi\.org/)?\b(10\.\d{4,9}/[^\s<>\"]+)")
URL = re.compile(r"\bhttps?://[^\s<>\"]+")
SKIP = re.compile(r"(<a\b.*?</a>|<code>.*?</code>|<[^>]+>|\x00\d+\x00)", re.S)


def local_target(url):
    """Where a relative link of a source document lands on the site; None if that file is not published."""
    name = url.split("#")[0].split("/")[-1]
    if "figures/" in url and name.endswith(".png"):
        return "figures/" + name
    if name in LINKS:
        return LINKS[name]
    if name.endswith((".csv", ".json")) and f"data/derived/{name}" in VISIBLE:
        return "data/" + name
    return None


def _trim(s):
    """Split trailing punctuation off a DOI or URL; a closing bracket stays when its opening bracket is inside."""
    tail = ""
    while s and s[-1] in ".,;:)]" and not (s[-1] == ")" and s.count("(") >= s.count(")")):
        tail, s = s[-1] + tail, s[:-1]
    return s, tail


def _outside(htm, fn):
    return "".join(p if i % 2 else fn(p) for i, p in enumerate(SKIP.split(htm)))


def autolink(htm) -> str:
    def doi(m):
        d, tail = _trim(m.group(1))
        shown = m.group(0)[:len(m.group(0)) - len(tail)]
        return f'<a href="https://doi.org/{d}" rel="noreferrer">{shown}</a>{tail}'

    def url(m):
        u, tail = _trim(m.group(0))
        return f'<a href="{u}" rel="noreferrer">{u}</a>{tail}'

    return _outside(_outside(htm, lambda s: DOI.sub(doi, s)), lambda s: URL.sub(url, s))


def plain(s) -> str:
    """Escaped text with DOIs and web addresses made into links (for table cells that are not Markdown)."""
    return autolink(esc(s))


def inline(text, strip_tags=False) -> str:
    if strip_tags:
        text = TAG.sub("", text)
    codes = []

    def stash(m):
        codes.append("<code>" + esc(m.group(1)) + "</code>")
        return f"\x00{len(codes) - 1}\x00"

    def link(m):
        label, url = m.group(1), m.group(2)
        if re.match(r"https?://", url):
            return f'<a href="{url}" rel="noreferrer">{label}</a>'
        tgt = local_target(url)
        return f'<a href="{tgt}">{label}</a>' if tgt else label

    t = esc(CODE.sub(stash, text))
    t = BOLD.sub(r"<strong>\1</strong>", MDLINK.sub(link, t))
    t = autolink(t)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], t)


def slug(text, used) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", re.sub(r"<[^>]+>", "", text).lower()).strip("-")[:60] or "s"
    base, n = s, 2
    while s in used:
        s, n = f"{base}-{n}", n + 1
    used.add(s)
    return s


ITEM = re.compile(r"^(\s*)([-*]|\d+\.)\s+(.*)")


def md_html(text, shift=0, strip_tags=False):
    """The Markdown subset this project's documents use -> (html, [(level, id, title)])."""
    L = text.replace("\r\n", "\n").split("\n")
    out, toc, used, para = [], [], set(), []
    il = lambda s: inline(s, strip_tags)                                                    # noqa: E731
    cells = lambda row: [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", row.strip().strip("|"))]   # noqa: E731

    def flush():
        if para:
            out.append("<p>" + il(" ".join(para)) + "</p>")
            para.clear()

    i = 0
    while i < len(L):
        ln, s = L[i], L[i].strip()
        if not s:
            flush()
            i += 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)", ln)
        if m:
            flush()
            lvl, title = min(len(m.group(1)) + shift, 6), il(m.group(2).strip())
            hid = slug(title, used)
            toc.append((lvl, hid, re.sub(r"<[^>]+>", "", title)))
            out.append(f'<h{lvl} id="{hid}">{title}</h{lvl}>')
            i += 1
            continue
        if s.startswith("|") and i + 1 < len(L) and re.match(r"^\s*\|?\s*:?-{2,}", L[i + 1]):
            flush()
            head, rows, i = cells(ln), [], i + 2
            while i < len(L) and L[i].strip().startswith("|"):
                rows.append(cells(L[i]))
                i += 1
            h = "".join(f"<th>{il(c)}</th>" for c in head)
            b = "".join("<tr>" + "".join(f"<td>{il(c)}</td>" for c in r) + "</tr>" for r in rows)
            out.append(f'<div class="tw"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>')
            continue
        mm = re.match(r"^!\[(.*)\]\(([^)]+)\)\s*$", s)
        if mm:
            flush()
            tgt = local_target(mm.group(2))
            if tgt is None:
                raise SystemExit(f"build_site: image {mm.group(2)} is not published")
            alt = html.escape(TAG.sub("", mm.group(1)), quote=True)
            out.append(f'<figure><a href="{tgt}"><img src="{tgt}" alt="{alt}" loading="lazy"></a><figcaption>{il(mm.group(1))}</figcaption></figure>')
            i += 1
            continue
        if ITEM.match(ln):
            flush()
            items = []
            while i < len(L):
                mi = ITEM.match(L[i])
                if mi:
                    items.append([len(mi.group(1)) // 2, mi.group(2), mi.group(3)])
                elif L[i].startswith("  ") and L[i].strip() and items:
                    items[-1][2] += " " + L[i].strip()
                elif not L[i].strip() and i + 1 < len(L) and ITEM.match(L[i + 1]):
                    pass
                else:
                    break
                i += 1
            stack = []
            for lvl, mark, txt in items:
                while stack and stack[-1][0] > lvl:
                    out.append(f"</li></{stack.pop()[1]}>")
                if stack and stack[-1][0] == lvl:
                    out.append("</li>")
                else:
                    tag = "ol" if mark[0].isdigit() else "ul"
                    start = f' start="{int(mark[:-1])}"' if tag == "ol" and int(mark[:-1]) != 1 else ""
                    out.append(f"<{tag}{start}>")
                    stack.append((lvl, tag))
                out.append("<li>" + il(txt))
            while stack:
                out.append(f"</li></{stack.pop()[1]}>")
            continue
        if ln.startswith("    "):
            flush()
            code = []
            while i < len(L) and (L[i].startswith("    ") or (not L[i].strip() and i + 1 < len(L) and L[i + 1].startswith("    "))):
                code.append(L[i][4:])
                i += 1
            out.append("<pre>" + esc("\n".join(code)) + "</pre>")
            continue
        if s.startswith(">"):
            flush()
            q = []
            while i < len(L) and L[i].strip().startswith(">"):
                q.append(L[i].strip().lstrip(">").strip())
                i += 1
            out.append("<blockquote><p>" + il(" ".join(q)) + "</p></blockquote>")
            continue
        if re.match(r"^-{3,}\s*$", s):
            flush()
            out.append("<hr>")
            i += 1
            continue
        para.append(s)
        i += 1
    flush()
    return "\n".join(out), toc


def section(md, start) -> str:
    """Body of the level-2 section of the report whose heading starts with `start`."""
    L = md.split("\n")
    a = next(i for i, l in enumerate(L) if l.startswith(start))
    b = next((i for i in range(a + 1, len(L)) if L[i].startswith("## ")), len(L))
    return "\n".join(L[a + 1:b])


def split_title(md):
    first, _, rest = md.partition("\n")
    if not first.startswith("# "):
        raise SystemExit("build_site: a source document does not start with a level-1 heading")
    return first[2:].strip(), rest


# --------------------------------------------------------------------------------------- page shell and tables
def page(fname, title, body, toc=None) -> None:
    nav = "".join('<a href="%s"%s>%s</a>' % (h, ' class="on"' if h == fname else "", esc(t)) for h, t in NAV)
    toc_html = ""
    if toc:
        lis = "".join(f'<li><a href="#{i}">{esc(t)}</a></li>' for lv, i, t in toc if lv == 2)
        toc_html = f'<div class="toc"><strong>On this page</strong><ul>{lis}</ul></div>' if lis else ""
    foot = ("Planning and decision model, not a carbon claim. No rock has been spread and no field data exist yet; nothing on this site "
            f"is measured or creditable removal. Feedstock: {esc(FEEDSTOCK_LABEL)}. Built on {date.today().strftime('%-d %B %Y')} by "
            "run_all.py from the same files as the report. These pages are public by the owner's decision. "
            "They ask search engines not to index them.")
    doc = f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="robots" content="{ROBOTS}">
<meta name="referrer" content="no-referrer">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} | Andosol planning model</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<header><div class="t">Enhanced weathering on Azorean Andosols: planning model (not a carbon claim)</div><nav>{nav}</nav></header>
<main>
<h1>{esc(title)}</h1>
{toc_html}
{body}
</main>
<footer>{foot}</footer>
</body>
</html>
"""
    (SITE / fname).write_text(doc, encoding="utf-8")
    PAGES.append(fname)


def ref_links(text, keys) -> str:
    parts = []
    for k in str(text).split(";"):
        k = k.strip()
        parts.append(f'<a href="references.html#{k}">{esc(k)}</a>' if k in keys else esc(k))
    return "; ".join(parts)


def df_table(df, keys=()) -> str:
    def cell(col, v):
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return ""
        if isinstance(v, float):
            v = f"{v:.6g}"
        return ref_links(v, keys) if col == "source" and keys else plain(v)

    head = "".join(f"<th>{esc(c)}</th>" for c in df.columns)
    body = "".join("<tr>" + "".join(f"<td>{cell(c, v)}</td>" for c, v in zip(df.columns, row)) + "</tr>"
                   for row in df.itertuples(index=False, name=None))
    return f'<div class="tw"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def md_page(fname, rel, strip_tags=False) -> None:
    title, rest = split_title(read(rel))
    body, toc = md_html(rest, strip_tags=strip_tags)
    page(fname, title, body, toc)


# --------------------------------------------------------------------------------------- pages
def home(md) -> None:
    title, _ = split_title(md)
    items = "".join("<li>" + inline(re.sub(r"^\d+\.\s+", "", x)) + "</li>" for x in headline_findings(md))
    cards = "".join(f'<div class="card"><h3><a href="{h}">{esc(t)}</a></h3><p>{esc(d)}</p></div>' for h, t, d in DESCRIBE[:3])
    rest = "".join(f'<li><a href="{h}">{esc(t)}</a>: {esc(d)}</li>' for h, t, d in DESCRIBE[3:])
    body = f"""<div class="notice"><strong>Read this first.</strong> This is a planning and decision model, not a carbon claim. No rock has
been spread and no field data exist yet. Every figure here is a model projection with a range; none is measured or creditable
removal. The feedstock is called {esc(FEEDSTOCK_LABEL)}; its analysis is under a non-disclosure agreement and is not on this site.</div>
<h2>Start here</h2>
<div class="cards">{cards}</div>
<p><a href="{NAME}.pdf">Download the report as a PDF</a>.</p>
<h2>Five headline findings</h2>
<ol>{items}</ol>
<p class="note">Planning P30, P50 and P90 are the 30th, 50th and 90th percentiles of the model's Monte Carlo draws. The findings are
taken word for word from section 1 of the report, where every number carries a tag that Appendix A traces to the file and the code
that produced it.</p>
<h2>Everything else on this site</h2>
<ul>{rest}</ul>"""
    page("index.html", title, body)


def report_page(md) -> None:
    title, rest = split_title(md)
    body, toc = md_html(rest)
    page("report.html", title, f'<p><a href="{NAME}.pdf">Download this report as a PDF</a>. Tags such as <code>[m12]</code> after a '
         f'number point to Appendix A, which names the file and the code that produced it.</p>\n{body}', toc)


def phreeqc_input():
    """Input of the central case exactly as the column model writes it, with the two lines that would disclose the
    feedstock analysis withheld (composition of the kinetic reactant and its initial amount)."""
    import model2_cation_fate as m2
    text, _ = m2.build_input(m2.central_params(load_config()))
    out, hidden, in_kin = [], 0, False
    for ln in text.split("\n"):
        st = ln.strip()
        if re.match(r"^[A-Z_]{4,}", st):
            in_kin = st.startswith("KINETICS")
        if in_kin and st.startswith(("-formula", "-m0", "-m ")):
            out.append(ln[:len(ln) - len(ln.lstrip())] + st.split()[0] + "   [withheld: feedstock analysis under non-disclosure agreement]")
            hidden += 1
        else:
            out.append(ln)
    if hidden < 2 or "-formula" not in text:
        raise SystemExit("build_site: the feedstock lines of the PHREEQC input were not found; refusing to publish the input")
    return "\n".join(out), len(text.split("\n"))


def methods(md, res) -> None:
    b = ['<p>This page says how the numbers are produced. It is built from the code and the report: the model descriptions are the '
         'documentation strings of the modules, the PHREEQC input is generated by the column model, and section 1 is section 2 of '
         'the report. The <a href="parameters.html">parameters page</a> holds every prior; the <a href="validation.html">validation '
         'page</a> holds the checks.</p>']
    h, _ = md_html(section(md, "## 2. "), shift=1)
    b.append('<h2 id="scope">1. Scope, method and inputs (section 2 of the report)</h2>' + h)

    b.append('<h2 id="models">2. The models and their equations, as documented in the code</h2><p>Each block below is the description at '
             'the head of the module that does the work, including the equations it applies.</p>')
    for mod in MODULES:
        doc = ast.get_docstring(ast.parse(read(f"models/{mod}.py"))) or ""
        b.append(f'<h3 id="{mod}"><code>models/{mod}.py</code></h3><pre>{esc(doc)}</pre>')

    text, n_lines = phreeqc_input()
    from phreeqpython import PhreeqPython
    dflt = inspect.signature(PhreeqPython.__init__).parameters.get("database")
    db = f" The database is phreeqpython's default ({esc(dflt.default)})." if dflt is not None and isinstance(dflt.default, str) else \
        " The database is phreeqpython's default."
    ver = next((ln.strip() for ln in read("requirements.txt").split("\n") if ln.lower().startswith("phreeqpython")), "phreeqpython")
    b.append(f'<h2 id="phreeqc">3. PHREEQC set-up</h2><p>The column model runs PHREEQC through the Python package <code>{esc(ver)}</code>.'
             f'{db} Below is the complete input ({n_lines} lines) for the central case (modes of the priors, 40 t/ha, pasture, 50 kg N/ha), '
             'rock plot, exactly as <code>models/model2_cation_fate.py</code> writes it, except for two lines that are withheld because '
             'they would disclose the feedstock analysis: the composition of the kinetic reactant and its initial amount. Every '
             'hypercube and design-rate run uses the same input with other parameter values, and a control column without rock is '
             'run beside each one; results are always rock minus control. The rate law is the three lines of the <code>RATES</code> '
             f'block: rate = k x M x 10^(-n x (pH - pH_ref)).</p><pre>{esc(text)}</pre>')

    m4, m2r = res.get("model4", {}), res.get("model2", {})
    b.append('<h2 id="statistics">4. Statistical approach</h2><ul>'
             '<li><strong>Power analysis.</strong> Model 1 asks what dissolved fraction a soil mass balance with an immobile tracer '
             'could detect for a given number of samples, and gives the sample numbers of Appendix 3 of the protocol. The trial '
             'statistics simulate the planned plot layout and test the contrasts with a mixed model. See <a href="#model1_detectability">'
             'Model 1</a> and <a href="#trial_statistics">trial statistics</a> above.</li>'
             f'<li><strong>Monte Carlo.</strong> Model 4 draws {int(m4.get("n_mc", 0)):,} parameter sets from the priors with fixed seeds. '
             f'The column behaviour comes from an emulator trained on {int(m2r.get("training_runs", 0))} PHREEQC column runs; its '
             'cross-validation and a direct check against PHREEQC at the design rates are on the validation page. Results are given '
             'as planning P30, P50 and P90.</li>'
             '<li><strong>Sobol indices.</strong> First-order and total variance-based indices of the same forward model, computed '
             'with SALib, beside one-at-a-time tornado ranges (tables <code>model4_sobol_*.csv</code> and <code>model4_tornado_*.csv</code> '
             'on the results page).</li>'
             '<li><strong>Value of information.</strong> For each candidate measurement, the expected gain in the P30 of a target if '
             'the inputs it measures were known: E[P30(Y | inputs)] - P30(Y). A gain counts only if it clears a noise floor set by 20 '
             'dummy inputs and is at least 1% of the largest gain any measurement could give on that target (decision D18). '
             '<code>models/first_measurements.py</code> merges the targets into one ranked list.</li></ul>')

    rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(r)}</td><td>{esc(w)}</td></tr>" for a, r, w in PROTOCOL_MAP)
    b.append('<h2 id="protocol">5. Where each part meets the protocol</h2><p>References are to Isometric, Enhanced Weathering in '
             'Agriculture v1.3, and its modules. The requirement-by-requirement list is on the <a href="requirements.html">protocol '
             'checklist</a> page; the protocol text is paraphrased there, not reproduced.</p>'
             f'<div class="tw"><table><thead><tr><th>Part of the model</th><th>Protocol reference</th><th>What the model does</th></tr></thead>'
             f'<tbody>{rows}</tbody></table></div>')
    page("methods.html", "Methods", "\n".join(b),
         [(2, "scope", "Scope, method and inputs"), (2, "models", "The models and their equations"), (2, "phreeqc", "PHREEQC set-up"),
          (2, "statistics", "Statistical approach"), (2, "protocol", "Where each part meets the protocol")])


def parameters(keys) -> None:
    cfg = load_config()
    num = lambda v: "" if v is None else (f"{v:g}" if isinstance(v, (int, float)) else str(v))     # noqa: E731
    rows = [dict(parameter=name, distribution=sp.get("dist", ""), low=num(sp.get("low")), mode=num(sp.get("mode")),
                 mean=num(sp.get("mean")), sd=num(sp.get("sd")), value=num(sp.get("value")), high=num(sp.get("high")),
                 units=sp.get("units", ""), source=sp.get("source", ""), note=sp.get("note", ""))
            for name, sp in cfg["priors"].items()]
    over = cfg.get("_field_overrides") or []
    b = [f'<p>{len(rows)} priors drive the Monte Carlo runs. They are defined in <a href="data/config.yaml"><code>config.yaml</code></a>; '
         'those marked as coming from a table take their range from the soil or feedstock parameter table below. Where local data and '
         'the literature disagreed, the local data were used and the conflict is recorded in the <a href="decisions.html">decisions '
         'log</a>. Source keys link to the <a href="references.html">reference list</a>.</p>']
    if over:
        b.append("<p><strong>Field-data overrides are active</strong> for: " + esc(", ".join(over)) + ".</p>")
    else:
        b.append('<p class="note">No field-data overrides are active: no field or lab data have been entered.</p>')
    b.append('<h2 id="priors">Priors</h2>' + df_table(pd.DataFrame(rows), keys))
    for hid, title, rel, lead in [("soil", "Soil parameter table", "data/andosol_parameters.csv", "Andosol parameters with their ranges and sources."),
                                  ("feedstock", "Feedstock parameter table", "data/feedstock_parameters.csv",
                                   f"Derived planning values for {FEEDSTOCK_LABEL}. The analysis itself is under a non-disclosure "
                                   "agreement and is not published.")]:
        name = rel.split("/")[-1]
        b.append(f'<h2 id="{hid}">{esc(title)}</h2><p>{esc(lead)} <a href="data/{name}">Download as CSV</a>.</p>'
                 + df_table(pd.read_csv(src(rel), dtype=str, keep_default_na=False), keys))
    page("parameters.html", "Parameters and priors", "\n".join(b),
         [(2, "priors", "Priors"), (2, "soil", "Soil parameter table"), (2, "feedstock", "Feedstock parameter table")])


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def results(md, tables) -> None:
    caps = {f: (int(n), c) for n, c, f in re.findall(r"!\[Figure (\d+)\.\s*([^\]]*)\]\(\.\./figures/([^)]+)\)", md)}
    figs = sorted(f.split("/")[-1] for f in VISIBLE if f.startswith("figures/") and f.endswith(".png"))
    order = sorted(figs, key=lambda f: (0, caps[f][0]) if f in caps else (1, f))
    b = ['<p>Every figure the models write, at full resolution (select a figure to open the image file). Figures 1 to '
         f'{len(caps)} are those of the report, with the report\'s captions; the others are supporting figures. All are model '
         'projections; none shows a measurement. Under each figure are the derived tables written by the same model step, which '
         'hold the numbers behind it. Only derived values are published.</p>']
    for f in order:
        w, h = png_size(src(f"figures/{f}"))
        if f in caps:
            cap = f"<strong>Figure {caps[f][0]}.</strong> " + inline(caps[f][1], strip_tags=True)
        elif f in FALLBACK_CAPTIONS:
            cap = "<strong>Supporting figure (not in the report).</strong> " + esc(FALLBACK_CAPTIONS[f])
        else:
            raise SystemExit(f"build_site: figure {f} has no caption; add one to FALLBACK_CAPTIONS")
        pre = next((p for fp, p, _ in STEP_OF if f.startswith(fp)), None)
        behind = [t for t in tables if pre and t.startswith(pre)]
        links = ", ".join(f'<a href="data/{t}">{t}</a>' for t in behind) or "none"
        b.append(f'<figure id="{f[:-4]}"><a href="figures/{f}"><img src="figures/{f}" alt="{html.escape(f[:-4], quote=True)}" loading="lazy"></a>'
                 f'<figcaption>{cap}<br><span class="note">Image file: <a href="figures/{f}">{f}</a> ({w} x {h} pixels). '
                 f'Tables of the same step: {links}.</span></figcaption></figure>')
    b.append('<h2 id="tables">All derived tables</h2><p>Comma-separated files written by <code>run_all.py</code>. '
             '<a href="data/results.json">results.json</a> holds the scalar results that the report and the pages read.</p>')
    seen = set()
    for _, pre, title in STEP_OF + [("", "", "Other tables")]:
        grp = [t for t in tables if t.endswith(".csv") and t not in seen and t.startswith(pre)]
        seen.update(grp)
        if not grp:
            continue
        rows = []
        for t in grp:
            p = src(f"data/derived/{t}")
            with open(p, encoding="utf-8", errors="ignore") as fh:
                ncol = len(fh.readline().split(","))
                nrow = sum(1 for _ in fh)
            rows.append(f'<tr><td><a href="data/{t}">{t}</a></td><td>{nrow:,}</td><td>{ncol}</td><td>{p.stat().st_size / 1024:,.0f}</td></tr>')
        b.append(f"<h3>{esc(title)}</h3>" + '<div class="tw"><table><thead><tr><th>File</th><th>Rows</th><th>Columns</th><th>Size (kB)</th></tr></thead><tbody>'
                 + "".join(rows) + "</tbody></table></div>")
    page("results.html", "Results: figures and the tables behind them", "\n".join(b))


def validation(md) -> None:
    ps = json.loads(read("data/derived/pytest_summary.json"))
    b = [f'<h2 id="tests">Test results</h2><p>Last full run of the test suite by <code>run_all.py</code>: <strong>{int(ps.get("passed", 0))} '
         f'passed, {int(ps.get("failed", 0))} failed, {int(ps.get("skipped", 0))} skipped</strong> ({esc(ps.get("when", ""))}). The tests '
         'are listed below with what each one checks.</p>']
    rows = []
    for rel in sorted(f for f in VISIBLE if re.fullmatch(r"tests/test_[a-z0-9_]+\.py", f)):
        for n in ast.parse(read(rel)).body:
            if isinstance(n, ast.FunctionDef) and n.name.startswith("test_"):
                doc = " ".join((ast.get_docstring(n) or "").split("\n\n")[0].split())
                rows.append(f"<tr><td>{esc(rel.split('/')[-1])}</td><td><code>{esc(n.name)}</code></td><td>{esc(doc)}</td></tr>")
    b.append('<div class="tw"><table><thead><tr><th>File</th><th>Test</th><th>What it checks</th></tr></thead><tbody>' + "".join(rows)
             + "</tbody></table></div>")
    h, _ = md_html(section(md, "## 11. "), shift=1)
    b.append('<h2 id="verification">Verification table of the report (section 11)</h2><p>Mass-balance checks, the comparison against '
             'published studies and the other checks, as the report states them.</p>' + h)
    checks = [("model2_emulator_cv.csv", "emulator against held-out PHREEQC runs (cross-validation)"),
              ("model4_emulator_check.csv", "emulator against direct PHREEQC runs at the design rates"),
              ("rockchar_ledger_vs_phreeqc.csv", "proton-budget ledger against PHREEQC"),
              ("stats_mixed_model_check.csv", "mixed-model check of the trial statistics"),
              ("update_selftest_outputs.csv", "updater self-test on synthetic data"),
              ("lab_recalibration_selftest.csv", "lab recalibration self-test"),
              ("doi_check.csv", "check of every DOI in the reference list"),
              ("report_numbers.csv", "source of every tagged number in the report")]
    lis = "".join(f'<li><a href="data/{t}">{t}</a>: {esc(d)}</li>' for t, d in checks if f"data/derived/{t}" in VISIBLE)
    b.append(f'<h2 id="files">Check files</h2><ul>{lis}</ul><p>The <a href="review.html">review</a> lists what an independent audit found '
             'and how each issue was fixed, and what was not checked independently.</p>')
    page("validation.html", "Model validation", "\n".join(b),
         [(2, "tests", "Test results"), (2, "verification", "Verification table of the report"), (2, "files", "Check files")])


def limitations(md) -> None:
    h, _ = md_html(section(md, "## 10. "), shift=1)
    page("limitations.html", "Limits of the model",
         '<p>Section 10 of the report: the three assumptions that matter most, and the other limits. The full lists are the '
         '<a href="assumptions.html">assumptions log</a> and the <a href="decisions.html">decisions log</a>; the '
         '<a href="review.html">review</a> says what was not checked independently. Nothing here has been tested against field '
         'data: none exist yet.</p>' + h)


def lab_and_field() -> None:
    t1, r1 = split_title(read("report/lab_test_plan.md"))
    h1, _ = md_html(r1, shift=1)
    t2, r2 = split_title(read("data/field/README.md"))
    h2, _ = md_html(r2, shift=1)
    tpl = sorted(f for f in VISIBLE if f.startswith("data/field/templates/") and f.endswith(".csv"))
    lis = []
    for rel in tpl:
        name = rel.split("/")[-1]
        copy(rel, f"templates/{name}")
        cols = read(rel).split("\n", 1)[0]
        lis.append(f'<li><a href="templates/{name}">{name}</a><br><span class="note">Columns: {esc(cols.replace(",", ", "))}</span></li>')
    page("lab-and-field.html", "Lab test plan and field data templates",
         f'<h2 id="lab">{esc(t1)}</h2>{h1}<h2 id="field">{esc(t2)}</h2>{h2}<h2 id="templates">Templates</h2>'
         '<p>Empty templates; no lab or field data exist yet. The interactive <a href="guide.html">guide</a> lists each planned test '
         f'with its predicted result.</p><ul>{"".join(lis)}</ul>',
         [(2, "lab", t1), (2, "field", t2), (2, "templates", "Templates")])


def other_options(keys, md) -> None:
    """The tab "Other options": a desk screening built from data/derived/cdr_options.json (DECISIONS D30)."""
    d = json.loads(read("data/derived/cdr_options.json"))
    df = pd.read_csv(src("data/references_used.csv"), dtype=str, keep_default_na=False)
    title, body, toc = other_options_page.render(d, headline_findings(md), keys, dict(zip(df.key, df.citation)))
    page(other_options_page.FILE, title, body, toc)


def references() -> dict:
    df = pd.read_csv(src("data/references_used.csv"), dtype=str, keep_default_na=False)
    keys = set(df.key)
    rows = "".join(f'<tr id="{esc(k)}"><td><code>{esc(k)}</code></td><td>{plain(c)}</td></tr>' for k, c in zip(df.key, df.citation))
    n_doi = int(df.citation.str.contains(r"10\.\d{4,9}/").sum())
    page("references.html", "References",
         f'<p>{len(df)} sources are cited by the models, the tables, the report and the screening of <a href="{other_options_page.FILE}">'
         f'other options</a>; {n_doi} carry a DOI, which links to the publisher. '
         'The marks in square brackets say how each source was used, as recorded in the reference list of the repository. '
         '<a href="data/references_used.csv">Download as CSV</a>; the DOI check is in <a href="data/doi_check.csv">doi_check.csv</a>.</p>'
         f'<div class="tw"><table><thead><tr><th>Key</th><th>Citation</th></tr></thead><tbody>{rows}</tbody></table></div>')
    return keys


# --------------------------------------------------------------------------------------- checks
def check_site() -> dict:
    pages = sorted(p for p in SITE.glob("*.html"))
    bad = []
    for p in pages:
        t = p.read_text(encoding="utf-8", errors="ignore")
        if not re.search(r'<meta name="robots" content="noindex', t):
            bad.append(f"{p.name}: no robots noindex tag")
        if p.name in PAGES:
            for attr, url in re.findall(r'\b(href|src)="([^"]+)"', t):
                if url.startswith(("#", "mailto:", "data:")):
                    continue
                if re.match(r"https?://", url):
                    if attr == "src" or re.search(r'<link[^>]+href="' + re.escape(url), t):
                        bad.append(f"{p.name}: loads {url.split('/')[2]} from another host")
                    continue
                if not (SITE / url.split("#")[0]).is_file():
                    bad.append(f"{p.name}: broken link {url}")
    for f in SITE.glob(".env*"):                   # `vercel link` can drop a token file here; it must never be hosted or kept
        f.unlink()
    home_dir = str(Path.home())
    for f in SITE.rglob("*"):
        if f.is_file() and ".vercel" not in f.parts and f.suffix.lower() in {".html", ".csv", ".json", ".md", ".txt", ".yaml", ".css"}:
            if home_dir in f.read_text(encoding="utf-8", errors="ignore"):
                bad.append(f"{f.relative_to(SITE)}: holds a local folder path")
    if bad:
        raise SystemExit("build_site: checks failed:\n  " + "\n  ".join(bad[:40]))
    return dict(pages=len(pages))


def nda_scan():
    """The name and raw-value scan of tests/test_nda.py on the finished folder. None if the private list is absent."""
    spec = importlib.util.spec_from_file_location("nda_scan", ROOT / "tests" / "test_nda.py")
    nda = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(nda)
    if not nda.FORBIDDEN.exists():
        return None
    texts = [(str(f.relative_to(ROOT)), f.read_text(encoding="utf-8", errors="ignore")) for f in sorted(SITE.rglob("*"))
             if f.is_file() and ".vercel" not in f.parts and f.suffix.lower() in nda.TEXT_SUFFIXES]
    import pdfplumber
    for p in sorted(SITE.rglob("*.pdf")):
        with pdfplumber.open(p) as pdf:
            texts.append((str(p.relative_to(ROOT)), "\n".join((pg.extract_text() or "") for pg in pdf.pages)))
    return nda._scan(texts, nda._all_patterns())


# --------------------------------------------------------------------------------------- main
def main() -> None:
    VISIBLE.clear()
    VISIBLE.update(visible_files())
    PAGES.clear()
    SITE.mkdir(exist_ok=True)
    for p in SITE.iterdir():
        if p.name in KEEP:
            continue
        shutil.rmtree(p) if p.is_dir() else p.unlink()

    md = read(f"report/{NAME}.md")
    res = load_results()
    (SITE / "style.css").write_text(CSS + other_options_page.STYLE, encoding="utf-8")
    copy("report/interactive/guide.html", "guide.html")
    copy("report/interactive/explorer.html", "explorer.html")
    copy(f"report/{NAME}.pdf", f"{NAME}.pdf")
    for f in sorted(f for f in VISIBLE if f.startswith("figures/") and f.endswith(".png")):
        copy(f, f)
    tables = sorted(f.split("/")[-1] for f in VISIBLE if re.fullmatch(r"data/derived/[^/]+\.(csv|json)", f))
    for t in tables:
        copy(f"data/derived/{t}", f"data/{t}")
    for rel in ("data/andosol_parameters.csv", "data/feedstock_parameters.csv", "data/references_used.csv", "data/cdr_options.yaml",
                "config.yaml"):
        copy(rel, "data/" + rel.split("/")[-1])

    keys = references()
    home(md)
    report_page(md)
    md_page("summary.html", "report/summary.md")
    methods(md, res)
    parameters(keys)
    results(md, tables)
    validation(md)
    md_page("assumptions.html", "ASSUMPTIONS.md")
    md_page("decisions.html", "DECISIONS.md")
    limitations(md)
    md_page("review.html", "REVIEW.md")
    lab_and_field()
    other_options(keys, md)
    case_study_page.write(SITE, md, ROBOTS, FEEDSTOCK_LABEL)    # after Other options: it reuses that page's drawing
    PAGES.append(case_study_page.FILE)
    md_page("requirements.html", "report/protocol_requirements.md")
    md_page("readme.html", "README.md")

    (SITE / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    (SITE / ".vercelignore").write_text(".env*\n.gitignore\n", encoding="utf-8")      # never upload what the CLI's link step may leave here
    (SITE / "vercel.json").write_text(json.dumps({
        "$schema": "https://openapi.vercel.sh/vercel.json", "cleanUrls": False, "trailingSlash": False,
        "headers": [{"source": "/(.*)", "headers": [{"key": "X-Robots-Tag", "value": ROBOTS},
                                                    {"key": "Referrer-Policy", "value": "no-referrer"},
                                                    {"key": "X-Content-Type-Options", "value": "nosniff"}]}]}, indent=2) + "\n",
        encoding="utf-8")

    info = check_site()
    hits = nda_scan()
    if hits:
        raise SystemExit("build_site: the NDA scan found matches in site/ (kinds only, never the text):\n  " + "\n  ".join(hits[:40]))
    files = [f for f in SITE.rglob("*") if f.is_file() and ".vercel" not in f.parts]
    info.update(files=len(files), size_mb=round(sum(f.stat().st_size for f in files) / 1e6, 1), figures=len(list((SITE / "figures").glob("*.png"))),
                tables=len(tables), nda_scan="passed" if hits is not None else "skipped: private list not present")
    print(f"Site written: site/ {info}")


if __name__ == "__main__":
    main()
