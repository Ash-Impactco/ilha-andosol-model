"""The site tab "Other options": page text, island cross-section and area tool (DECISIONS D30).

models/build_site.py calls render() with data/derived/cdr_options.json, as models/cdr_options.py wrote it, and puts the
result into the page shell. Rules kept here and checked by tests/test_cdr_options.py:
  * no figure is typed into the text of this module: every number on the page is formatted from the derived file
    (figures read in the sources, or arithmetic done on them by models/cdr_options.py) or quoted from the report;
  * an avoided emission is never called a removal, and rows that differ in kind or in durability are not added up;
  * the script of the page only passes the sliders' values through the multiplications of cdr_options.tool_rows and
    writes numbers with the rounding of sig2() and whole() below, so the page and the code agree.

A desk screening, not part of the enhanced weathering model: nothing on the page is measured or creditable removal.
"""
from __future__ import annotations

import html
import json
import re
from decimal import ROUND_HALF_UP, Decimal

FILE = "other-options.html"
TITLE = "Other carbon removal options on Azorean land: a screening"
KIND = {"removal": "Removal", "avoided emission": "Avoided emission, not a removal", "both": "Part removal, part avoided emission"}
VERDICT = {"fits": "Fits", "conditional": "Fits under conditions", "poor fit": "Poor fit", "open": "Open question"}
COUNT = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")
ROW_NOTE = {"peat": "default factors; see the cautions under the table", "forest": "only on former pasture",
            "trees": "wood and roots only", "soc": "on the part of the block left as open pasture",
            "biochar": "gross, from the yearly growth of Pittosporum undulatum on São Miguel",
            "geo": "from the lowest share turned to mineral at field sites to all that is injected"}
NOT_PROSE = ("island_svg", "SCRIPT", "STYLE", "sig2", "whole", "one", "asread", "percent", "_group")     # the test for typed figures skips these

STYLE = """.opts{display:none;flex-wrap:wrap;gap:6px;margin:10px 0}
.js .opts{display:flex}
.opts button,.tool button{font:inherit;font-size:14px;color:#000;background:#fff;border:1px solid #000;padding:5px 10px;cursor:pointer}
.opts button[aria-pressed="true"]{color:#fff;background:#000}
.opt{border:1px solid #000;padding:2px 14px 8px;margin:12px 0;max-width:88ch}
.js .opt.off{display:none}
.island{overflow-x:auto;margin:10px 0 4px;border:1px solid #777;max-width:1000px}
.island svg{display:block;width:100%;min-width:700px;height:auto}
.zl{list-style:none;padding:0}
.zl li{padding:3px 8px;border-left:3px solid transparent}
.zl li.on{border-left-color:#000;background:#eee}
.sliders{display:none;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:12px 26px;margin:12px 0;max-width:88ch}
.js .sliders{display:grid}
.sliders label{display:block;font-size:14px}
.sliders input{width:100%;accent-color:#000}
.sliders output{font-weight:700}
.jsonly{display:none}
.js .jsonly{display:block}
#cdr-say{min-height:3em;border-left:3px solid #000;padding:2px 10px}
@media print{.js .opt.off{display:block}.opts,.sliders,.jsonly{display:none!important}}
"""

# The script only shows and hides what is already in the page, and repeats the multiplications of cdr_options.tool_rows.
SCRIPT = r"""(function () {
  "use strict";
  var holder = document.getElementById("cdr-data"), root = document.getElementById("cdr");
  if (!holder || !root) { return; }
  var D = JSON.parse(holder.textContent), T = D.tool;
  function all(sel) { return Array.prototype.slice.call(root.querySelectorAll(sel)); }
  function byId(id) { return document.getElementById(id); }
  root.className += " js";

  // numbers, written as models/other_options_page.py writes them
  function group(s) { return s.replace(/\B(?=(\d{3})+(?!\d))/g, ","); }
  function sig2(x) {
    if (x === 0) { return "0"; }
    var p = String(Number(Math.abs(x).toPrecision(2))).split(".");
    return (x < 0 ? "-" : "") + group(p[0]) + (p.length > 1 ? "." + p[1] : "");
  }
  function whole(x) { return group(x.toFixed(0)); }
  function one(x) { var p = String(Number(x.toFixed(1))).split("."); return group(p[0]) + (p.length > 1 ? "." + p[1] : ""); }
  function span(a, b) { var s = sig2(a), t = sig2(b); return s === t ? s : s + " to " + t; }
  function r6(x) { return Number(x.toPrecision(6)); }

  // options and zones
  var options = {}, say = byId("cdr-say");
  D.options.forEach(function (o) { options[o.id] = o; });
  function mark(zones) {
    all(".zone").forEach(function (g) { g.classList.toggle("on", zones.indexOf(g.getAttribute("data-zone")) >= 0); });
    all("[data-zone-item]").forEach(function (li) { li.classList.toggle("on", zones.indexOf(li.getAttribute("data-zone-item")) >= 0); });
  }
  function press(id) {
    all(".opts button[data-opt]").forEach(function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-opt") === id ? "true" : "false"); });
    byId("cdr-all").setAttribute("aria-pressed", id === "" ? "true" : "false");
  }
  function showOption(id) {
    var o = options[id];
    if (!o) { return; }
    all(".opt").forEach(function (s) { s.classList.toggle("off", s.getAttribute("data-opt") !== id); });
    press(id);
    mark(o.zones);
    say.textContent = o.name + ". " + D.words.sits + " " + o.zones.map(function (z) { return D.zones[z].name; }).join("; ") + ".";
  }
  function showAll() {
    all(".opt").forEach(function (s) { s.classList.remove("off"); });
    press("");
    mark([]);
    say.textContent = D.words.all;
  }
  function showZone(z) {
    var here = D.options.filter(function (o) { return o.zones.indexOf(z) >= 0; }).map(function (o) { return o.short; });
    mark([z]);
    say.textContent = D.zones[z].name + ". " + D.zones[z].what + " " + D.words.here + " " + here.join("; ") + ".";
  }
  all(".opts button[data-opt]").forEach(function (b) {
    b.addEventListener("click", function () { showOption(b.getAttribute("data-opt")); });
  });
  byId("cdr-all").addEventListener("click", showAll);
  all(".zone").forEach(function (g) {
    function go() { showZone(g.getAttribute("data-zone")); }
    g.addEventListener("click", go);
    g.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } });
  });
  all("a[data-pick]").forEach(function (a) {
    a.addEventListener("click", function () { showOption(a.getAttribute("data-pick")); });
  });
  var asked = (window.location.hash || "").replace("#opt-", "");
  showOption(options[asked] ? asked : D.options[0].id);
  if (options[asked]) { byId("opt-" + asked).scrollIntoView(); }

  // the area tool
  var inputs = {}, outs = {}, msg = byId("cdr-msg");
  T.inputs.forEach(function (i) { inputs[i.id] = byId("cdr-in-" + i.id); outs[i.id] = byId("cdr-out-" + i.id); });
  function val(id) { return Number(inputs[id].value); }
  function render() {
    var s = {};
    T.inputs.forEach(function (i) {
      s[i.id] = val(i.id);
      outs[i.id].textContent = whole(s[i.id]) + (i.unit === "%" ? "%" : " " + i.unit);
    });
    s.forest_ha = s.block_ha * s.forest_pct / 100;
    s.trees_ha = s.block_ha * s.trees_pct / 100;
    s.open_ha = s.block_ha - s.forest_ha - s.trees_ha;
    T.rows.forEach(function (r) {
      var q = s[r.quantity] * r.scale;
      byId("cdr-q-" + r.id).textContent = (r.unit === "ha" ? one(r6(q)) : whole(r6(q))) + " " + r.unit;
      byId("cdr-r-" + r.id).textContent = span(r6(q * r.low), r6(q * r.high));
      byId("cdr-p-" + r.id).textContent = span(r6(100 * q * r.low / T.yardstick_t), r6(100 * q * r.high / T.yardstick_t)) + "%";
    });
  }
  function keepWithinBlock(moved) {
    var other = moved === "forest_pct" ? "trees_pct" : "forest_pct";
    if (val("forest_pct") + val("trees_pct") > 100) {
      inputs[other].value = String(100 - val(moved));
      msg.textContent = D.words.clamp;
    } else {
      msg.textContent = "";
    }
  }
  T.inputs.forEach(function (i) {
    inputs[i.id].addEventListener("input", function () {
      if (i.id === "forest_pct" || i.id === "trees_pct") { keepWithinBlock(i.id); }
      render();
    });
  });
  byId("cdr-reset").addEventListener("click", function () {
    T.inputs.forEach(function (i) { inputs[i.id].value = String(i["default"]); });
    msg.textContent = "";
    render();
  });
  render();
}());
"""


# ------------------------------------------------------------------------------------------- numbers and small helpers
def esc(s) -> str:
    return html.escape(str(s), quote=False)


def attr(s) -> str:
    return html.escape(str(s), quote=True)


def text(s) -> str:
    """Words of the data file, escaped; the degree sign is written out."""
    return esc(s).replace(" degC", " °C")


def _group(s) -> str:
    sign = "-" if s.startswith("-") else ""
    units, _, frac = s.lstrip("-").partition(".")
    return sign + f"{int(units):,}" + ("." + frac if frac else "")


def sig2(x) -> str:
    """A number at two significant figures with thousands separators, exactly as the page's script writes it:
    a tie rounds away from zero and trailing zeros are dropped."""
    d = Decimal(float(x))
    if d == 0:
        return "0"
    r = d.quantize(Decimal(1).scaleb(d.adjusted() - 1), rounding=ROUND_HALF_UP)
    return _group(f"{r.normalize():f}")


def whole(x) -> str:
    """A whole number with thousands separators; a half rounds up, as in the page's script."""
    return _group(f"{Decimal(float(x)).quantize(Decimal(1), rounding=ROUND_HALF_UP):f}")


def one(x) -> str:
    """A number with at most one decimal, for areas; a half rounds up, as in the page's script."""
    return _group(f"{Decimal(float(x)).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP).normalize():f}")


def amount(x, unit) -> str:
    """The amount of a row of the area tool: areas with at most one decimal, tonnages whole."""
    return (one(x) if unit == "ha" else whole(x)) + " " + esc(unit)


def asread(x) -> str:
    """A figure as it stands in the data file, with thousands separators and no rounding."""
    return f"{x:,}"


def percent(x) -> str:
    """A fraction of the data file as a percentage, without rounding beyond the digits it was read with."""
    return f"{float(x) * 100.0:.10g}%"


def year(x) -> str:
    return str(int(x))


def span(low, high, fmt=sig2) -> str:
    a, b = fmt(low), fmt(high)
    return a if a == b else f"{a} to {b}"


def count(n) -> str:
    return COUNT[n] if n < len(COUNT) else str(n)


def ref(key, keys) -> str:
    return f'<a href="references.html#{key}">{esc(key)}</a>' if key in keys else esc(key)


def refs(listed, keys) -> str:
    return ", ".join(ref(k, keys) for k in listed)


def shown(e) -> str:
    """The figure of an evidence entry as it was read, with its unit."""
    unit = e["unit"]
    num = percent if unit == "fraction" else asread
    if e.get("value") is not None:
        s = ("more than " if e.get("bound") == "lower" else "") + num(e["value"])
        if "low" in e and "high" in e:
            s += f" ({num(e['low'])} to {num(e['high'])})"
    elif "low" in e and "high" in e:
        s = f"{num(e['low'])} to {num(e['high'])}"
    else:
        return "a statement, no figure"
    if "sd" in e:
        s += f", standard deviation {num(e['sd'])}"
    return s if unit == "fraction" else f"{s} {text(unit)}"


def split_label(name) -> list:
    """A zone name on one line, or on two when it is long (broken at the space nearest the middle)."""
    if len(name) <= 24 or " " not in name:
        return [name]
    cut = min((i for i, ch in enumerate(name) if ch == " "), key=lambda i: abs(i - len(name) / 2.0))
    return [name[:cut], name[cut + 1:]]


# ------------------------------------------------------------------------------------------- the island cross-section
def island_svg(zones) -> str:
    """Schematic cross-section of an island: the zones of data/cdr_options.yaml as bands along the surface, with the
    rock below. Not to scale and not a map. Black and white: a selected zone turns solid, the rock turns hatched."""
    surf = [(90, 300), (190, 268), (330, 190), (400, 150), (455, 118), (565, 112), (620, 146), (690, 186), (800, 262), (880, 300)]
    use = ["lowland", "pasture", "woodland", "upland_forest", "peat", "upland_forest", "woodland", "pasture", "lowland"]
    depth = 15
    parts = {z: [] for z in zones}

    def along(i, t):
        (x1, y1), (x2, y2) = surf[i], surf[i + 1]
        return x1 + (x2 - x1) * t, y1 + (y2 - y1) * t

    def conifer(x, y):
        return f'<path class="ico" d="M{x - 5:.0f} {y:.0f} L{x:.0f} {y - 18:.0f} L{x + 5:.0f} {y:.0f} Z"/>'

    def broadleaf(x, y):
        return f'<path class="lead" d="M{x:.0f} {y:.0f} V{y - 6:.0f}"/><circle class="ico" cx="{x:.0f}" cy="{y - 11:.0f}" r="6"/>'

    def laurel(x, y):
        return (f'<path class="lead" d="M{x:.0f} {y:.0f} V{y - 5:.0f}"/><circle class="ico" cx="{x - 3:.0f}" cy="{y - 9:.0f}" r="5"/>'
                f'<circle class="ico" cx="{x + 3:.0f}" cy="{y - 10:.0f}" r="5"/>')

    def tuft(x, y):
        return f'<path class="lead" d="M{x - 3:.0f} {y - 5:.0f} L{x:.0f} {y:.0f} L{x + 3:.0f} {y - 5:.0f}"/>'

    def blade(x, y):
        return f'<path class="lead" d="M{x:.0f} {y:.0f} v-5"/>'

    def house(x, y):
        return f'<path class="ico" d="M{x - 6:.0f} {y:.0f} V{y - 7:.0f} L{x:.0f} {y - 12:.0f} L{x + 6:.0f} {y - 7:.0f} V{y:.0f} Z"/>'

    for i, z in enumerate(use):
        (x1, y1), (x2, y2) = surf[i], surf[i + 1]
        parts[z].append(f'<polygon class="band" points="{x1},{y1} {x2},{y2} {x2},{y2 + depth} {x1},{y1 + depth}"/>')
        if z == "woodland":
            parts[z] += [(conifer if n % 2 == 0 else broadleaf)(*along(i, t)) for n, t in enumerate((0.14, 0.38, 0.62, 0.86))]
        elif z == "upland_forest":
            parts[z] += [laurel(*along(i, t)) for t in (0.2, 0.5, 0.8)]
        elif z == "pasture":
            parts[z] += [blade(*along(i, t / 12.0)) for t in range(1, 12)]
        elif z == "peat":
            parts[z] += [tuft(*along(i, t)) for t in (0.12, 0.31, 0.5, 0.69, 0.88)]
            parts[z].append('<path class="wet" d="M463 126 q6 -4 12 0 t12 0 t12 0 t12 0 t12 0 t12 0 t12 0 t12 0"/>')
        elif z == "lowland" and i == 0:
            parts[z] += [house(*along(i, t)) for t in (0.4, 0.7)]
        elif z == "lowland":
            parts[z].append('<rect class="ico" x="828" y="268" width="20" height="12"/>'
                            '<path class="lead" d="M834 266 q-5 -7 1 -13 q6 -6 0 -13"/><path class="lead" d="M842 266 q-5 -7 1 -13 q6 -6 0 -13"/>'
                            '<path class="lead" d="M838 244 V236"/><text x="838" y="228" text-anchor="middle">Geothermal plants</text>')

    body = " ".join(f"{x},{y}" for x, y in [(20, 420)] + [(x, y + depth) for x, y in surf] + [(940, 420)])
    parts["underground"] = [f'<polygon class="body" points="{body}"/>', '<path class="lead" d="M838 290 L795 370"/>',
                            '<ellipse class="res" cx="745" cy="380" rx="75" ry="16"/>',
                            '<text x="745" y="385" text-anchor="middle">Hot reservoir</text>']

    # labels: on the left flank, each with a line to its band; the rock is labelled inside
    place = {"lowland": (0, 128, 236, "end"), "pasture": (1, 238, 176, "end"), "woodland": (2, 342, 112, "end"),
             "upland_forest": (3, 418, 62, "end"), "peat": (4, 510, 44, "middle")}
    for z, (i, tx, ty, anchor) in place.items():
        lines = split_label(zones[z]["name"])
        px, py = along(i, 0.5)
        last = ty + 16 * (len(lines) - 1)
        spans = "".join(f'<tspan x="{tx}" y="{ty + 16 * n}">{esc(ln)}</tspan>' for n, ln in enumerate(lines))
        sx = tx if anchor == "middle" else tx - 6
        parts[z].append(f'<text text-anchor="{anchor}">{spans}</text><path class="lead" d="M{sx} {last + 6} L{px:.0f} {py - 3:.0f}"/>')
    lines = split_label(zones["underground"]["name"])
    parts["underground"].append('<text class="halo" text-anchor="middle">' + "".join(
        f'<tspan x="470" y="{352 + 16 * n}">{esc(ln)}</tspan>' for n, ln in enumerate(lines)) + "</text>")

    order = ["underground"] + [z for z in zones if z != "underground"]
    groups = "".join(f'<g class="zone" data-zone="{z}" tabindex="0" role="button" aria-label="{attr(zones[z]["name"])}">{"".join(parts[z])}</g>'
                     for z in order)
    sea = ('<path class="sea" d="M0 300 q8 -5 15 0 t15 0 t15 0 t15 0 t15 0 t15 0"/><path class="sea" d="M880 300 q8 -5 15 0 t15 0 t15 0 t15 0 t15 0 t15 0"/>'
           '<text x="40" y="324" text-anchor="middle">Sea</text><text x="922" y="324" text-anchor="middle">Sea</text>')
    style = ('.cdr-svg text{font:13px system-ui,-apple-system,"Segoe UI",Helvetica,Arial,sans-serif;fill:#000}'
             ".cdr-svg .zone{cursor:pointer}.cdr-svg .zone:focus{outline:none}"
             ".cdr-svg .band,.cdr-svg .body,.cdr-svg .ico{fill:#fff;stroke:#000;stroke-width:1.2}"
             ".cdr-svg .lead,.cdr-svg .sea,.cdr-svg .wet{fill:none;stroke:#000;stroke-width:1}"
             ".cdr-svg .res{fill:#fff;stroke:#000;stroke-width:1.2;stroke-dasharray:4 3}"
             ".cdr-svg .halo{paint-order:stroke;stroke:#fff;stroke-width:5px}"
             ".cdr-svg .zone:hover .band,.cdr-svg .zone:focus .band,.cdr-svg .zone:hover .body,.cdr-svg .zone:focus .body{stroke-width:3}"
             ".cdr-svg .zone.on .band{fill:#000}.cdr-svg .zone.on .wet{stroke:#fff}.cdr-svg .zone.on .body{fill:url(#cdr-hatch)}"
             ".cdr-svg .zone.on .res{stroke-width:2.5;stroke-dasharray:none}.cdr-svg .zone.on .lead{stroke-width:2.2}"
             ".cdr-svg .zone.on text{font-weight:700}")
    return ('<svg class="cdr-svg" viewBox="0 0 960 430" role="group" aria-label="Schematic cross-section of an island; not to scale">'
            f"<style>{style}</style>"
            '<defs><pattern id="cdr-hatch" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            '<rect width="9" height="9" fill="#fff"/><line x1="0" y1="0" x2="0" y2="9" stroke="#000" stroke-width="1.4"/></pattern></defs>'
            f"{sea}{groups}</svg>")


# ------------------------------------------------------------------------------------------- figures as sentences
def checked(d) -> None:
    """Stop if the words below would no longer match the numbers they are wrapped around."""
    f = d["factors"]
    ok = (f["peat_worst"] < 0 < f["peat"][0] and f["trees_soil"][0] < 0 < f["trees_soil"][1]
          and f["cryptomeria"][1] > f["peat"][1] > max(f["forest_upper"], f["trees"][1], f["pasture_soc"][1])
          and f["peat"][0] < min(f["cryptomeria"][0], f["forest_plan"], f["trees"][0])
          and f["biochar_left"][0] > 0.5 and f["forest_plan"] < f["forest_upper"] and f["horizon_yr"] == 100)
    if not ok:
        raise SystemExit("other_options_page: the figures no longer fit the wording of the page; revise the text of figures()")


def figures(d, leads) -> dict:
    """The screening figures of each option as sentences. Every number is formatted from the derived file."""
    f, ev, c = d["factors"], d["evidence"], d["case"]
    hundred = [100.0 * x for x in f["biochar_share_of_wood_c"]]
    left = [100.0 * x for x in f["biochar_left"]]
    mineral = [100.0 * x for x in f["geo_mineral"]]
    wood, nf, ew, pf = ev["smg_pittosporum_agb_t_yr"], ev["nf_tree_c"], ev["ew_tree_c"], ev["pf_tree_c"]
    horizon = whole(f["horizon_yr"])
    return {
        "erw": [f"The model's {count(len(leads))} headline findings begin: " + " ".join(esc(x) for x in leads)],
        "biochar": [
            f"{span(*f['biochar_per_t'])} t CO2 are still held after {horizon} years in the biochar made from one tonne of dry wood, for kilns "
            f"at {span(*f['kiln_c'], whole)} °C and soil at {span(*f['soil_c'], whole)} °C. The figure is gross: nothing is subtracted for "
            "harvest, transport or the kiln.",
            f"That is {span(*hundred)}% of the carbon in the wood. Of the carbon that ends up in the biochar, {span(*left)}% is still there "
            f"after {horizon} years in the persistence model used.",
            f"The two readings of the yield equation give {span(*f['biochar_per_t_kelvin'])} and {span(*f['biochar_per_t_celsius'])} t CO2 per "
            "tonne of dry wood; the range above covers both.",
            f"If all the yearly growth of Pittosporum undulatum on São Miguel were used ({asread(wood['value'])} t of dry matter, on a rotation of "
            f"{year(wood['rotation_yr'])} years), that would be {span(*c['biochar_smg_t'])} t CO2 a year; with Terceira and Graciosa, "
            f"{span(*c['biochar_three_islands_t'])}.",
        ],
        "native_forest": [
            f"{sig2(f['forest_plan'])} t CO2 per hectare a year in the trees where native forest takes the place of pasture. This planning "
            f"figure comes from El Hierro in the Canary Islands; {sig2(f['forest_upper'])} is an upper bound from stands there that include "
            "non-native broadleaves.",
            f"At the planning figure it would take {span(*f['forest_years'], whole)} years to reach the tree carbon measured in natural forest "
            f"on the islands ({span(nf['low'], nf['high'], whole)} t of carbon per hectare).",
            f"Where it takes the place of other woodland no gain in tree carbon is counted: the same plots hold {span(ew['low'], ew['high'], whole)} "
            f"t of carbon per hectare in the trees of exotic woodland and {span(pf['low'], pf['high'], whole)} in production forest.",
        ],
        "cryptomeria": [
            f"{span(*f['cryptomeria'])} t CO2 per hectare a year while a stand grows: the mean of the quoted study ({sig2(f['cryptomeria_mean'])}) "
            "less and plus its standard deviation.",
            f"The shortest rotation is {year(ev['az_cryptomeria_rotation_yr']['value'])} years, so the carbon on a given hectare rises and falls.",
            f"The land-use sector of the regional inventory was a net sink of {whole(f['land_sink_t'])} t CO2 in {year(ev['az_ghg_2024_mt']['year'])}; "
            "the inventory entry among the figures below says how it has changed.",
        ],
        "peat": [
            f"{span(*f['peat'])} t CO2e per hectare a year avoided. The low end is the average fall in CO2 after rewetting found by a "
            "meta-analysis, less the default methane emission of rewetted peat. The high end is a worked example with the default factors for "
            "drained and for rewetted nutrient-poor peat under grassland.",
            f"With the highest methane factor of the default range in place of the default one, the low end becomes a net warming of "
            f"{sig2(abs(f['peat_worst']))} t CO2e per hectare a year.",
            "The factors come from the temperate zone. No greenhouse gas flux measured on Azorean peat was found.",
        ],
        "pasture_soc": [
            f"{span(*f['pasture_soc'])} t CO2 per hectare a year across the practices of a global synthesis; grazing management alone gave "
            f"{sig2(f['pasture_soc_grazing'])}.",
            f"The Andosols in this model's soil table hold {span(*f['andosol_org_c_pct'], whole)}% organic carbon (typical value "
            f"{whole(f['andosol_org_c_typical_pct'])}%), so a yearly gain of this size is hard to measure against what is already there.",
        ],
        "trees_pasture": [
            f"{span(*f['trees'])} t CO2 per hectare a year in wood and roots, for grazed land with about "
            f"{asread(ev['silvopasture_biomass_c']['trees_per_ha'])} trees per hectare.",
            f"Soil under the trees: from a loss of {sig2(abs(f['trees_soil'][0]))} to a gain of {sig2(f['trees_soil'][1])} t CO2 per hectare a "
            "year. It is shown apart and not added.",
            f"Hedgerows: {span(*f['hedgerow_km'])} t CO2 per kilometre of hedgerow a year in wood and roots.",
        ],
        "geo_co2": [
            f"The two plants on São Miguel release about {sig2(f['geo_released_t'])} t CO2 a year with the geothermal fluid "
            f"({asread(ev['smg_geothermal_co2_t_day']['value'])} t a day).",
            f"At the share captured at the plant in Iceland ({percent(ev['hellisheidi_injection']['share_of_plant'])}), about "
            f"{sig2(f['geo_at_icelandic_share_t'])} t a year would be injected.",
            f"At field sites {span(*mineral)}% of the injected CO2 was fixed as carbonate minerals within the periods that were monitored.",
        ],
        "dac": ["No figure is given: none would rest on Azorean evidence."],
    }


def short_figures(d, net) -> dict:
    """One line per option for the table of the short answer."""
    f = d["factors"]
    return {
        "erw": f"From the model: {esc(net)} See the <a href=\"index.html\">headline findings</a>.",
        "biochar": f"{span(*f['biochar_per_t'])} t CO2 per tonne of dry wood, still held after {whole(f['horizon_yr'])} years (gross)",
        "native_forest": f"{sig2(f['forest_plan'])} t CO2 per hectare a year on former pasture (upper bound {sig2(f['forest_upper'])}); none "
                         "counted where it replaces other woodland",
        "cryptomeria": f"{span(*f['cryptomeria'])} t CO2 per hectare a year while the stand grows",
        "peat": f"{span(*f['peat'])} t CO2e per hectare a year avoided; a net warming of {sig2(abs(f['peat_worst']))} with the highest methane "
                "factor",
        "pasture_soc": f"{span(*f['pasture_soc'])} t CO2 per hectare a year while the practice lasts",
        "trees_pasture": f"{span(*f['trees'])} t CO2 per hectare a year in wood and roots",
        "geo_co2": f"{span(f['geo_at_icelandic_share_t'], f['geo_released_t'])} t CO2 a year on São Miguel, from the share captured in Iceland "
                   "to all of it",
        "dac": "Not sized",
    }


def case_rows(d) -> list:
    """Rows of the case-study table: (what, amount, kind, range, share of the yardstick, reading)."""
    c, f, ev = d["case"], d["factors"], d["evidence"]
    p = c["pct_of_yardstick"]
    peat, laurel, wood = ev["smg_peat_restored_ha"], ev["smg_laurel_restored_ha"], ev["smg_pittosporum_agb_t_yr"]
    mineral = [100.0 * x for x in f["geo_mineral"]]
    return [
        ("Peat rewetted on the Graminhais plateau", f"{span(peat['low'], peat['high'], whole)} ha", "avoided emission",
         f"{span(*c['peat_restored_t'])} t CO2e", f"{span(*p['peat_restored_t'])}%",
         "Holds only if the peat was drained in the sense of the default factors, which is not established. With the highest methane factor "
         f"it is a net warming of {sig2(abs(c['peat_restored_worst_t']))} t CO2e a year."),
        ("Laurel forest restored, as it was done", f"{span(laurel['low'], laurel['high'], whole)} ha", "removal", "none counted", "none",
         "The work replaced invasive woodland and cryptomeria, which hold more carbon in their trees on the measured plots than natural "
         "forest does."),
        ("The same area, had it been pasture", f"{span(laurel['low'], laurel['high'], whole)} ha", "removal",
         f"{span(*c['forest_if_pasture_plan_t'])} t CO2", f"{span(*p['forest_if_pasture_plan_t'])}%",
         f"A scenario, not what happened. With the upper bound for growth: {sig2(c['forest_if_pasture_upper_t'])} t CO2 a year."),
        ("All the yearly growth of Pittosporum undulatum on São Miguel made into biochar", f"{asread(wood['value'])} t of dry wood", "removal",
         f"{span(*c['biochar_smg_t'])} t CO2", f"{span(*p['biochar_smg_t'])}%",
         "A scenario. Gross, and the change in the carbon standing in the woodland is not counted."),
        ("The geothermal plants' CO2 injected into basalt", "from the share captured in Iceland to all of it", "avoided emission",
         f"{span(*c['geo_t'])} t CO2 injected", f"{span(*p['geo_t'])}%",
         f"No storage study exists for the Azores. At field sites {span(*mineral)}% of the injected CO2 turned to mineral within the periods "
         "that were monitored."),
        ("For comparison: all the degraded peat mapped on Terceira, rewetted", f"{whole(ev['ter_peat_degraded_ha']['value'])} ha",
         "avoided emission", f"{span(*c['peat_terceira_t'])} t CO2e", f"{span(*p['peat_terceira_t'])}%",
         "Same factors and the same doubt. With the highest methane factor it is a net warming of "
         f"{sig2(abs(c['peat_terceira_worst_t']))} t CO2e a year."),
    ]


def largest_share(d) -> float:
    """The largest share of the region's emissions among the rows of the case study, in per cent."""
    return max(v[1] for v in d["case"]["pct_of_yardstick"].values() if isinstance(v, list))


# ------------------------------------------------------------------------------------------- parts of the page
def evidence_item(key, ev, keys) -> str:
    e = ev[key]
    return (f"<li>{text(e['what']).rstrip('.')}. <span class=\"note\">Figure: {shown(e)}. Source: {ref(e['ref'], keys)}, "
            f"{text(e['read'])}.</span></li>")


def option_panel(o, d, figs, keys) -> str:
    zones, ev = d["zones"], d["evidence"]
    where = "; ".join(esc(zones[z]["name"]) for z in o["zones"])
    read = "".join(evidence_item(k, ev, keys) for k in o["evidence"])
    details = (f"<details><summary>Figures read in the sources for this option ({len(o['evidence'])})</summary><ul>{read}</ul></details>"
               if o["evidence"] else "")
    return (f'<section class="opt" id="opt-{o["id"]}" data-opt="{o["id"]}"><h3>{esc(o["name"])}</h3>'
            f"<p><strong>What it is.</strong> {text(o['what'])}</p>"
            f"<p><strong>Kind.</strong> {esc(KIND[o['kind']])}.</p>"
            f"<p><strong>This study's judgement: {esc(VERDICT[o['verdict']].lower())}.</strong> {text(o['why'])}</p>"
            f"<p><strong>How long it lasts (this study's reading).</strong> {text(o['lasts'])}</p>"
            f"<p><strong>Screening figures.</strong></p><ul>{''.join(f'<li>{x}</li>' for x in figs[o['id']])}</ul>"
            f"<p><strong>Cautions.</strong></p><ul>{''.join(f'<li>{text(x)}</li>' for x in o['caveats'])}</ul>"
            f"<p><strong>Where it sits.</strong> {where}. <strong>Evidence base.</strong> {text(o['base'])}</p>"
            f"{details}<p class=\"note\">Sources: {refs(o['refs'], keys)}.</p></section>")


def tool_html(d) -> str:
    t, f, ev = d["tool"], d["factors"], d["evidence"]
    names = {o["id"]: o for o in d["options"]}
    sliders = "".join(
        f'<div><label for="cdr-in-{i["id"]}">{esc(i["label"])}</label>'
        f'<input type="range" id="cdr-in-{i["id"]}" min="{i["min"]}" max="{i["max"]}" step="{i["step"]}" value="{i["default"]}" autocomplete="off"> '
        f'<output id="cdr-out-{i["id"]}" for="cdr-in-{i["id"]}">{whole(i["default"])}{"%" if i["unit"] == "%" else " " + esc(i["unit"])}</output></div>'
        for i in t["inputs"])
    rows = "".join(
        f'<tr><td>{esc(names[r["option"]]["name"])}<br><span class="note">{esc(ROW_NOTE[r["id"]])}</span></td>'
        f'<td id="cdr-q-{r["id"]}">{amount(r["quantity"], r["unit"])}</td><td>{esc(names[r["option"]]["kind"])}</td>'
        f'<td id="cdr-r-{r["id"]}">{span(r["low"], r["high"])}</td><td id="cdr-p-{r["id"]}">{span(r["pct_low"], r["pct_high"])}%</td></tr>'
        for r in d["default_rows"])
    inventory = year(ev["az_ghg_2024_mt"]["year"])
    avoided = sum(1 for r in d["default_rows"] if names[r["option"]]["kind"] == "avoided emission")
    return (
        '<h2 id="tool">Try the areas</h2>'
        "<p>The table multiplies an area or a tonnage by the low and the high figure of each option, row by row. The starting values are "
        "those of the case study: the peat restored on the plateau, a block of pasture as a planning unit, part of the yearly "
        "Pittosporum growth, and the share of geothermal CO2 that the plant in Iceland captures. One hectare of the block goes to one use "
        "only: what is not turned into forest or planted with trees stays open pasture.</p>"
        '<p class="jsonly">Move the sliders to change the amounts.</p>'
        f'<div class="sliders">{sliders}</div>'
        '<p class="jsonly tool"><button type="button" id="cdr-reset">Back to the starting values</button> '
        '<span id="cdr-msg" role="status" aria-live="polite"></span></p>'
        '<div class="tw"><table><thead><tr><th>Option</th><th>Amount</th><th>Kind</th><th>Tonnes of CO2 a year (CO2e for peat)</th>'
        f"<th>Share of the Azores' emissions in {inventory}</th></tr></thead><tbody>{rows}</tbody></table></div>"
        f"<p><strong>The rows are not added up.</strong> {count(avoided).capitalize()} of them are avoided emissions, the others are "
        "removals that last for very different lengths of time, and each rests on evidence of a different strength.</p>"
        '<ul class="note">'
        f"<li>Peat: with the highest methane factor of the default range the row would be a net warming of {sig2(abs(f['peat_worst']))} t CO2e "
        "per hectare a year. The slider stops at the area given for the Graminhais plateau.</li>"
        "<li>Native forest: the low end is the planning figure, the high end the upper bound. It applies only where forest takes the place "
        "of pasture.</li>"
        "<li>Soil carbon in pasture lasts only while the practice continues, and fewer than half of the grazing studies found a gain.</li>"
        f"<li>Biochar: the whole yearly growth on São Miguel is {asread(ev['smg_pittosporum_agb_t_yr']['value'])} t of dry matter. The figure "
        "is gross.</li>"
        "<li>Geothermal CO2: an avoided emission. Whether the rock under São Miguel suits injection has not been studied.</li>"
        "<li>The block of pasture is a planning unit, not an island figure: no pasture area for São Miguel alone was read.</li></ul>")


def case_html(d, keys) -> str:
    ev, cs, f = d["evidence"], d["case_study"], d["factors"]
    site = [k for k in cs["evidence"] if not k.startswith(("ter_", "filipe"))]
    other = [k for k in cs["evidence"] if k not in site]
    rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(k)}</td><td>{esc(r)}</td><td>{esc(s)}</td><td>{esc(n)}</td></tr>"
                   for a, b, k, r, s, n in case_rows(d))
    inv = ev["az_ghg_2024_mt"]
    return (
        f'<h2 id="case">Case study: {esc(cs["site"])}, {esc(cs["island"])}</h2>'
        f"<p>The east of {esc(cs['island'])} holds a well documented restoration of native habitats. Projects under the European Union's LIFE "
        f"programme have restored laurel forest there since {year(ev['smg_laurel_restored_ha']['since'])} and have rewetted peat on the "
        f"Graminhais plateau, inside a protected site of {asread(ev['smg_sci_ha']['value'])} ha. It was chosen as the case because its areas "
        "are published. These were nature conservation projects: no carbon was measured, and none is claimed here.</p>"
        f"<h3>What was done, as the sources report it</h3><ul>{''.join(evidence_item(k, ev, keys) for k in site)}</ul>"
        f"<h3>What the screening figures say about it</h3>"
        "<p>Each row applies the ranges of this page to an area or a tonnage of the case. They are scenarios worked out afterwards, not "
        "results of the projects.</p>"
        '<div class="tw"><table><thead><tr><th>Scenario</th><th>Amount</th><th>Kind</th><th>Range, a year</th>'
        f"<th>Share of the Azores' emissions in {year(inv['year'])}</th><th>How to read it</th></tr></thead><tbody>{rows}</tbody></table></div>"
        "<p><strong>The rows are not added up</strong>: they differ in kind and in how long the carbon stays put. The yardstick for the "
        f"share is the {asread(inv['value'])} million t CO2e that the Azores emitted in {year(inv['year'])} without land use "
        f"({ref(inv['ref'], keys)}).</p>"
        f"<h3>The comparison: peat on {esc(cs['comparison'])}</h3>"
        f"<p>{esc(cs['comparison'])} has the only island-wide map of peat found in this search, which is why it stands beside the case.</p>"
        f"<ul>{''.join(evidence_item(k, ev, keys) for k in other)}</ul>"
        "<h3>What the case shows (this study's judgement)</h3><ul>"
        "<li>The carbon case for the restoration rests on the peat, and that is an avoided emission whose size is unknown until fluxes are "
        "measured on Azorean peat.</li>"
        "<li>Replacing invasive woodland with native forest is done for nature and for water. On the plots measured in the islands it does "
        "not add carbon in the trees.</li>"
        "<li>The wood that is cleared is the link to removal: made into biochar, part of its carbon stays in the soil, and the pastures "
        "where it would go are the ones this model studies for rock.</li>"
        f"<li>Every row is small against the region's emissions: none is above {sig2(largest_share(d))}%.</li></ul>"
        f'<p class="note">Sources for the case: {refs(cs["refs"], keys)}.</p>')


def render(d, findings, keys, cites) -> tuple:
    """(title, body, table of contents) of the page. `findings` are the report's headline findings as build_report gives
    them; `keys` are the keys of the References page; `cites` maps each key to its citation."""
    checked(d)
    f, ev, opts, zones = d["factors"], d["evidence"], d["options"], d["zones"]
    leads = [re.search(r"\*\*(.+?)\*\*", x).group(1) for x in findings]
    net = [x for x in leads if x.startswith("Net removal")]
    if len(net) != 1:
        raise SystemExit("other_options_page: the headline finding on net removal was not found in the report")
    figs, short = figures(d, leads), short_figures(d, net[0])
    inv = ev["az_ghg_2024_mt"]
    used = sorted({e["ref"] for e in ev.values()} | {r for o in opts for r in o["refs"]} | set(d["case_study"]["refs"]))
    abstracts = [k for k in used if "[abstract" in cites.get(k, "")]
    via = [k for k in used if "[cited-via" in cites.get(k, "")]

    b = ['<div id="cdr">',
         '<div class="notice"><strong>Read this first.</strong> This page is a desk screening, written from published sources that were '
         f"read on {esc(d['meta']['written'])}. It is not part of the enhanced weathering model and, like the rest of this site, it is not a "
         "carbon claim. Nothing on this page is measured, and nothing on it is creditable removal: the figures are published ranges per "
         "hectare or per tonne, multiplied by areas and tonnages. Where an option stops an emission instead of taking carbon out of the "
         "air, it is called an avoided emission and kept apart. Each verdict is this study's judgement, with its reason beside it.</div>",
         f"<p>The question behind this page: what else could remove carbon on Azorean land, beside rock on pasture or in its place? "
         f"{count(len(opts)).capitalize()} options were screened, enhanced weathering among them as the reference. Every figure links to the "
         "source it was read in.</p>"]

    # ---- the short answer
    rows = "".join(
        f'<tr><td><a href="#opt-{o["id"]}" data-pick="{o["id"]}">{esc(o["name"])}</a></td><td>{esc(KIND[o["kind"]])}</td>'
        f'<td><strong>{esc(VERDICT[o["verdict"]])}</strong></td><td>{short[o["id"]]}</td><td>{text(o["lasts"])}</td><td>{text(o["base"])}</td></tr>'
        for o in opts)
    b.append(
        '<h2 id="answer">The short answer</h2><ul>'
        "<li><strong>Biochar from invasive wood fits best beside rock on pasture.</strong> The wood is there, cutting it is already wanted, "
        "and the char can go on the same fields. The supply sets the size: "
        f"{span(*d['case']['biochar_smg_t'])} t CO2 a year on São Miguel if all the yearly growth of Pittosporum undulatum were used, gross.</li>"
        f"<li><strong>Rewetting degraded upland peat avoids an emission; it does not remove carbon.</strong> By default factors it saves "
        f"{span(*f['peat'])} t CO2e per hectare a year, and nothing has been measured on Azorean peat.</li>"
        "<li><strong>Native forest gains carbon only where it takes the place of pasture</strong>, about "
        f"{sig2(f['forest_plan'])} t CO2 per hectare a year at the planning figure. Where it replaces invasive woodland, as on São Miguel, "
        "no gain in tree carbon is counted.</li>"
        "<li><strong>The islands' basalt could store the geothermal plants' own CO2</strong>, up to about "
        f"{sig2(f['geo_released_t'])} t a year on São Miguel, but that too is an avoided emission and no storage study exists for the "
        "Azores. Direct air capture is a poor fit for now.</li>"
        f"<li><strong>All of it is small against what the region emits.</strong> The Azores emitted {asread(inv['value'])} million t CO2e in "
        f"{year(inv['year'])} without land use; no scenario of the case study below is above {sig2(largest_share(d))}% of that.</li></ul>"
        '<div class="tw"><table><thead><tr><th>Option</th><th>Kind</th><th>This study\'s judgement</th><th>Screening figure</th>'
        "<th>How long it lasts (this study's reading)</th><th>Evidence base</th></tr></thead>"
        f"<tbody>{rows}</tbody></table></div>"
        '<p class="note">The figures are ranges read in the sources or worked out from them by <code>models/cdr_options.py</code>; the '
        'arithmetic is set out in the <a href="assumptions.html">assumptions log</a> (A39 to A45) and the <a href="decisions.html">decisions '
        "log</a> (D30). A range says what the sources span, not how likely a value is.</p>")

    # ---- where each option sits
    buttons = "".join(f'<button type="button" data-opt="{o["id"]}" aria-pressed="false">{esc(o["short"])}</button>' for o in opts)
    legend = "".join(
        f'<li data-zone-item="{z}"><strong>{esc(v["name"])}.</strong> {text(v["what"])} <span class="note">Options here: '
        + ", ".join(f'<a href="#opt-{o["id"]}" data-pick="{o["id"]}">{esc(o["short"])}</a>' for o in opts if z in o["zones"]) + ".</span></li>"
        for z, v in zones.items())
    b.append(
        '<h2 id="where">Where each option sits</h2>'
        '<p class="jsonly">Choose an option to see where on the island it sits and what the sources say about it. Select a part of the '
        "drawing to see what lies there.</p>"
        '<noscript><p class="note">Without scripts the drawing does not respond; the options are described one after another below.</p></noscript>'
        f'<div class="opts" role="group" aria-label="Options">{buttons}<button type="button" id="cdr-all" aria-pressed="false">All options</button></div>'
        f'<figure><div class="island">{island_svg(zones)}</div><figcaption>Schematic cross-section of an island of the Azores, from the coast '
        "up to the wet uplands and down to the coast again. It is not to scale and not a map.</figcaption></figure>"
        '<p id="cdr-say" class="jsonly" role="status" aria-live="polite"></p>'
        f'<ul class="zl">{legend}</ul>'
        + "".join(option_panel(o, d, figs, keys) for o in opts))

    b.append(case_html(d, keys))
    b.append(tool_html(d))

    # ---- beside enhanced weathering
    b.append(
        '<h2 id="together">Beside enhanced weathering (this study\'s judgement)</h2><ul>'
        "<li><strong>On the same pasture: biochar and trees.</strong> Biochar can go on the fields that would receive the rock; the proton "
        'budget, biochar and rock-char part of this model studies that pair (see its figures on the <a href="results.html">results page</a>). '
        "Trees and hedgerows keep the land grazed.</li>"
        "<li><strong>On the same pasture, as a side effect: soil carbon.</strong> Better grazing needs no extra land, but its gain can be "
        "lost again and is hard to measure on these soils.</li>"
        "<li><strong>On other land: peat and native forest.</strong> Peat lies on the wet uplands, and native forest takes pasture out of "
        "grazing where it replaces it. Neither can share a hectare with rock, which is why the area tool gives each hectare one use.</li>"
        "<li><strong>Under the ground: the geothermal CO2.</strong> It uses the same kind of rock in another way, by turning CO2 into "
        "carbonate minerals at depth, and takes no farmland.</li>"
        "<li><strong>None of them answers the question this model asks of the rock.</strong> They are options to study beside it, not "
        "replacements that have been shown to work here.</li></ul>")

    # ---- what was not found or not read
    thin = []
    if via:
        thin.append(f"<li>Quoted through another source, not read in the original: {refs(via, keys)}.</li>")
    if abstracts:
        thin.append(f"<li>Read as an abstract only: {refs(abstracts, keys)}.</li>")
    b.append(
        '<h2 id="gaps">What was not found, and what was not read</h2>'
        "<h3>Not found in the search</h3><ul>"
        "<li>No greenhouse gas flux measured on Azorean peat. The peat figures use default factors from the temperate zone (A41).</li>"
        "<li>No growth rate for Azorean native forest; the authors of the Azorean forest carbon study ask for one. A figure from the Canary "
        "Islands stands in (A42).</li>"
        "<li>No study of storing CO2 in Azorean basalt (A44).</li>"
        "<li>No pasture area for São Miguel alone, which is why the area tool works with a block of pasture and not with an island figure "
        "(A45).</li>"
        "<li>One further study of hedgerows could not be fetched, so it is not used.</li></ul>"
        f"<h3>Not screened or not read</h3><ul>{''.join(f'<li>{text(x)}</li>' for x in d['not_screened'])}</ul>"
        "<h3>What rests on thin ground</h3><ul>"
        + "".join(thin) +
        "<li>The figures for peat, forest growth, trees in pasture, pasture soil carbon and mineral storage come from outside the Azores "
        "(A41 to A44).</li>"
        "<li>The biochar yield equation can be read in two ways; the range covers both (A40).</li>"
        "<li>Areas of forest and of Pittosporum undulatum differ between the sources; each entry below names the source it comes from.</li></ul>")

    # ---- the figures and their sources
    basis = lambda e: '<br><span class="note">' + text(e["basis"]) + "</span>" if e.get("basis") else ""      # noqa: E731
    table = "".join(f"<tr><td>{text(e['what'])}</td><td>{shown(e)}{basis(e)}</td><td>{ref(e['ref'], keys)}</td><td>{text(e['read'])}</td></tr>"
                    for e in ev.values())
    b.append(
        '<h2 id="evidence">The figures and their sources</h2>'
        f"<p>{len(ev)} figures and statements were read in {len(used)} sources. Each was read in fetched text on "
        f"{esc(d['meta']['written'])}: in the source itself or, where the list above says so, in another source that quotes it. None is "
        "from memory. The full citations are on the <a href=\"references.html\">references page</a>. "
        'The data behind this page: <a href="data/cdr_options.yaml">cdr_options.yaml</a> (what was read) and '
        '<a href="data/cdr_options.json">cdr_options.json</a> (what the code worked out from it).</p>'
        f"<details><summary>All {len(ev)} entries</summary>"
        '<div class="tw"><table><thead><tr><th>What was read</th><th>Figure</th><th>Source</th><th>Where in the source</th></tr></thead>'
        f"<tbody>{table}</tbody></table></div></details>")

    data = {"tool": d["tool"], "default_rows": d["default_rows"], "zones": zones,
            "options": [{k: o[k] for k in ("id", "name", "short", "zones", "kind")} for o in opts],
            "words": {"sits": "Where it sits:", "here": "Options here:", "all": "All options are shown below.",
                      "clamp": "The two shares cannot be more than the whole block, so the other share was reduced."}}
    blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    b.append(f'<script type="application/json" id="cdr-data">{blob}</script>\n<script>\n{SCRIPT}</script>\n</div>')

    toc = [(2, "answer", "The short answer"), (2, "where", "Where each option sits"), (2, "case", "Case study"), (2, "tool", "Try the areas"),
           (2, "together", "Beside enhanced weathering"), (2, "gaps", "What was not found, and what was not read"),
           (2, "evidence", "The figures and their sources")]
    return TITLE, "\n".join(b), toc
