"""The page "Case study": a one-page summary of the work for readers arriving from outside (DECISIONS D31).

Written by models/build_site.py after the other pages, because it reuses the island drawing of the page "Other options".
Every figure it quotes must appear in the report or on the page "Other options" as built; the build stops otherwise.
It links only to pages of the site: no account names, no hosting addresses.
"""
import re
from pathlib import Path

FILE = "case-study.html"
TITLE = "Case study: enhanced rock weathering on Azorean Andosols"

# Each quoted figure, as it must appear in the report (R) or on the built page "Other options" (O).
QUOTED = {"42%": "R", "3.8%": "R", "-0.83": "R", "660": "R", "from year 14": "R", "0.827": "R", "25 priors": "R",
          "0.39 to 0.64": "O", "3.2 to 22": "O"}

FIRST_FIVE = [
    "A monitoring logistics log (first year: trips, distances, sample shipping)",
    "Topsoil CEC, base saturation and pH (24 composite samples)",
    "Rock dissolution: a batch reactor series",
    "Rock in soil columns (rate and pH feedback)",
    "Subsoil 20 to 60 cm CEC and bases (8 profiles, 2 depths)",
]

CSS = """
:root { --ink:#111; --mid:#555; --soft:#e6e6e6; }
* { box-sizing:border-box; }
body { margin:0; color:var(--ink); background:#fff; font-family:-apple-system, "Helvetica Neue", Helvetica, Arial, sans-serif; }
img, svg { max-width:100%; height:auto; display:block; }
.bar { border-bottom:1px solid var(--soft); padding:12px 28px; font-size:14px; display:flex; justify-content:space-between; gap:12px; }
.bar a { color:var(--ink); }
main { max-width:880px; margin:0 auto; padding:48px 28px 80px; line-height:1.55; font-size:17px; }
.kicker { text-transform:uppercase; letter-spacing:.12em; font-size:12px; color:var(--mid); margin:0 0 14px; }
h1 { font-size:40px; line-height:1.12; margin:0 0 16px; letter-spacing:-.01em; }
.lede { font-size:20px; color:#333; margin:0 0 10px; }
.links { display:flex; gap:12px; flex-wrap:wrap; margin:24px 0 8px; }
.links a { border:1.5px solid var(--ink); padding:9px 16px; text-decoration:none; color:var(--ink); font-weight:600; font-size:15px; }
.links a.solid { background:var(--ink); color:#fff; }
.note { border-left:4px solid var(--ink); background:#f6f6f6; padding:14px 18px; font-size:15px; margin:28px 0; }
h2 { font-size:25px; margin:52px 0 12px; padding-top:22px; border-top:1px solid var(--soft); }
.stats { display:grid; grid-template-columns:repeat(4,1fr); gap:1px; background:var(--soft); border:1px solid var(--soft); margin:28px 0; }
.stats div { background:#fff; padding:16px 14px; }
.stats b { display:block; font-size:28px; }
.stats span { font-size:13px; color:var(--mid); line-height:1.35; display:block; }
.models { display:grid; grid-template-columns:1fr 1fr; gap:14px; margin:18px 0; }
.models div { border:1px solid #ccc; padding:14px 16px; font-size:15px; }
.models b { display:block; margin-bottom:4px; }
figure { margin:22px 0 8px; }
figcaption { font-size:13.5px; color:var(--mid); margin-top:8px; }
.big { font-size:21px; font-weight:600; line-height:1.4; margin:18px 0; }
.skills { display:flex; flex-wrap:wrap; gap:8px; margin:14px 0; padding:0; list-style:none; }
.skills li { border:1px solid #bbb; padding:5px 11px; font-size:14px; }
footer { margin-top:60px; font-size:13px; color:var(--mid); border-top:1px solid var(--soft); padding-top:16px; }
@media (max-width:640px) { h1 { font-size:30px; } .stats { grid-template-columns:1fr 1fr; } .models { grid-template-columns:1fr; } main { font-size:16px; } }
"""


def island(other_options_html: str) -> str:
    m = re.search(r"<svg class=\"cdr-svg\".*?</svg>", other_options_html, re.S)
    if not m:
        raise SystemExit("case_study_page: the island drawing was not found on the page Other options")
    return m.group(0).replace(' tabindex="0"', "").replace(' role="button"', "")


def checked(report_md: str, other_text: str) -> None:
    missing = [q for q, where in QUOTED.items() if q not in (report_md if where == "R" else other_text)]
    if missing:
        raise SystemExit("case_study_page: these quoted figures are no longer in their source: " + ", ".join(missing))


def render(report_md: str, other_options_html: str, robots: str, feedstock: str, client: str = "Ilha Carbon") -> str:
    other_text = re.sub(r"<[^>]+>", " ", other_options_html)
    checked(report_md, other_text)
    five = "".join(f"<li>{x}</li>" for x in FIRST_FIVE)
    body = f"""
<div class="bar"><span>Enhanced weathering on Azorean Andosols: planning model (not a carbon claim)</span><a href="index.html">The full site →</a></div>
<main>
<p class="kicker">Case study · Carbon removal MRV · Geochemical modelling</p>
<h1>Can crushed basalt on Azorean pasture remove CO2? A model built before the first tonne is spread.</h1>
<p class="lede">An open, reproducible planning model of enhanced rock weathering on volcanic Andosols under grazed pasture on São Miguel, built against the Isometric protocol "Enhanced Weathering in Agriculture" v1.3 for {client}.</p>
<div class="links"><a class="solid" href="index.html">Explore the site</a><a href="report.html">Read the full report</a><a href="explorer.html">Try the explorer</a></div>

<div class="note"><b>A planning model, not a carbon claim.</b> No rock has been spread and no field data exist yet. Nothing here is measured or creditable removal. Its job is to decide what to measure first, how many samples to take and what the first results are likely to mean.</div>

<div class="stats">
<div><b>4</b><span>linked models, from soil column to ocean</span></div>
<div><b>660</b><span>PHREEQC column runs behind the emulator</span></div>
<div><b>25</b><span>uncertain inputs in the Monte Carlo</span></div>
<div><b>8</b><span>other removal options screened for the Azores</span></div>
</div>

<h2>The problem</h2>
<p>Enhanced weathering spreads crushed silicate rock on farmland. As the rock dissolves, CO2 from soil air becomes bicarbonate, which has to leave the soil and reach the sea to count as removal. Azorean soils are unusual: young volcanic Andosols with a large, pH-dependent capacity to hold cations, under heavy rain and grazed pasture. Before a field trial, the question was whether the protocol's arithmetic could show a net removal on these soils at all, and what to measure first.</p>

<h2>What was built</h2>
<div class="models">
<div><b>Model 1: detectability</b>Soil mass balance with immobile tracers: what dissolution a field sampling plan could actually see, and with how many samples.</div>
<div><b>Model 2: cation fate</b>A 1D PHREEQC column of the top 60 cm with pH-dependent exchangers, dissolution that slows as pH rises, nitrate acidity and sea salt.</div>
<div><b>Model 3: river and ocean</b>Losses after the soil with PyCO2SYS, following the protocol's river and ocean module.</div>
<div><b>Model 4: net removal</b>Monte Carlo over the uncertain inputs, Sobol sensitivity and the value of information of candidate measurements.</div>
</div>
<p>Around them: a lab simulator and test plan, trial statistics (t-tests, ANOVA, MANOVA, mixed models, power), a field-data updater tested on synthetic data, an independent review, an automated test suite and this website. Every number in the <a href="report.html">report</a> is tagged to the file and key in the code that produced it, or to a source.</p>

<h2>Finding 1: the rock dissolves, but the soil keeps the charge</h2>
<p class="big">At 40 t/ha, 42% of the rock has dissolved by year 30 (planning median), yet only 3.8% of the released charge has passed 20 cm, the depth at which the protocol counts removal.</p>
<figure><img src="figures/fig_m2_cation_fate.png" alt="Share of rock-derived cations held on exchange sites, in pore water and exported below 60 cm over 30 years"><figcaption>Model 2 (PHREEQC): nearly all rock-derived cations stay on the Andosol's exchange sites over 30 years, at every application rate.</figcaption></figure>

<h2>Finding 2: the honest headline is negative</h2>
<p class="big">At 40 t/ha net removal stays negative at the planning median for 30 years: -0.83 t CO2e/ha at year 30. Emissions exceed what leaves the soil.</p>
<figure><img src="figures/fig_m4_fan.png" alt="Planning fan of cumulative net removal over 30 years"><figcaption>Model 4: cumulative net removal, planning P10 to P90 band, P50 and P30. Only at 100 t/ha does the upper tail turn positive, from year 14.</figcaption></figure>
<p>Losses after the soil are small and well constrained (the river and ocean steps keep about 0.83 of the alkalinity), so the uncertainty that matters sits in the soil. The protocol's soil test is also unlikely to see the weathering here: on basaltic soils the rock and soil hold similar titanium, so the tracer contrast is weak.</p>

<h2>So: what to measure first</h2>
<p>Ranked by value of information across the model's targets, the five measurements that most change the planning numbers:</p>
<ol>{five}</ol>
<figure><img src="figures/fig_m4_voi.png" alt="Value of information of ten candidate measurements"><figcaption>Model 4: expected gain from each candidate measurement on two of its targets; dark bars clear the noise floor. The ranked list above combines all targets, so its order differs.</figcaption></figure>

<h2>Beyond rock weathering: other options for Azorean land</h2>
<p>A desk screening of eight other carbon removal options, with enhanced weathering as the reference, with ranges from published sources, a case study of a restoration on São Miguel and an interactive area tool. Biochar from invasive wood came out as a fit (0.39 to 0.64 t CO2 stored per tonne of dry wood after 100 years); peat rewetting fits as an avoided emission, not a removal (3.2 to 22 t CO2e/ha/yr with default factors). <a href="other-options.html">See the screening</a>.</p>
<figure>{island(other_options_html)}<figcaption>Where each option sits on the island: a schematic cross-section from the <a href="other-options.html">interactive page</a>.</figcaption></figure>

<h2>Methods and tools</h2>
<ul class="skills">
<li>PHREEQC</li><li>Python</li><li>PyCO2SYS</li><li>Monte Carlo</li><li>Sobol sensitivity (SALib)</li><li>Value of information</li><li>Updating with field data</li><li>ANOVA, MANOVA, mixed models</li><li>Power and sampling design</li><li>Isometric protocol reading</li><li>MRV design</li><li>Reproducible pipelines and tests</li><li>Data visualisation</li><li>Static sites</li>
</ul>
<p>Conservative assumptions, logged with a reason. Ranges, not single values. Every number traced to code or a source. Confidential data kept out of the public repository by an automated scan on every commit.</p>
<div class="links"><a class="solid" href="index.html">Explore the site</a><a href="methods.html">Methods</a><a href="validation.html">Validation</a><a href="limitations.html">Limits</a></div>

<footer>Figures and numbers are from the project report, where each is traced to the code or to a published source. Feedstock: {feedstock}. A planning model: nothing here is measured or creditable removal. These pages ask search engines not to index them.</footer>
</main>"""
    return (f"<!DOCTYPE html>\n<html lang=\"en-GB\">\n<head>\n<meta charset=\"utf-8\">\n<meta name=\"robots\" content=\"{robots}\">\n"
            f"<meta name=\"referrer\" content=\"no-referrer\">\n<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            f"<title>{TITLE}</title>\n<style>{CSS}</style>\n</head>\n<body>{body}\n</body>\n</html>\n")


def write(site: Path, report_md: str, robots: str, feedstock: str) -> None:
    other = (site / "other-options.html").read_text(encoding="utf-8")
    (site / FILE).write_text(render(report_md, other, robots, feedstock), encoding="utf-8")
