"""Other carbon removal options on Azorean land (site tab "Other options", DECISIONS D30): the screening keeps its own rules.

The tab is a desk screening from published sources, not part of the enhanced weathering model. These tests check that every
figure names a source, that the words carry no figures, that an avoided emission is never booked as a removal, that one
hectare is not given to two uses, and that the page shows exactly what models/cdr_options.py computed.
"""
import ast
import copy
import html
import json
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))

import cdr_options as C  # noqa: E402
import other_options_page as P  # noqa: E402
from references import REF  # noqa: E402
from rockchar import C_TO_CO2  # noqa: E402

PAGE = ROOT / "site" / "other-options.html"
needs_page = pytest.mark.skipif(not PAGE.exists(), reason="site/other-options.html not built")


@pytest.fixture(scope="module")
def built():
    return C.build()


def test_every_figure_names_a_source_in_the_reference_list(built):
    ev = built["evidence"]
    assert len(ev) > 60
    for k, e in ev.items():
        assert e["ref"] in REF, k
        assert e["what"] and e["unit"] and e["read"], k
    for o in built["options"]:
        assert set(o["evidence"]) <= set(ev) and set(o["refs"]) <= set(REF), o["id"]
        assert o["kind"] in C.KINDS and o["verdict"] in C.VERDICTS, o["id"]


def test_a_figure_typed_into_the_words_is_refused():
    d = C.load()
    C.check(d)
    d["options"][1]["why"] += " About 5 tonnes a hectare."
    with pytest.raises(SystemExit):
        C.check(d)


def test_an_unknown_source_is_refused():
    d = C.load()
    d["evidence"]["wood_c_daf"]["ref"] = "nobody2026"
    with pytest.raises(SystemExit):
        C.check(d)


def test_ranges_are_ordered_and_the_derived_file_is_current(built):
    for k, v in built["factors"].items():
        if isinstance(v, list):
            assert v[0] <= v[1], k
    for r in built["default_rows"]:
        assert r["low"] <= r["high"], r["id"]
    on_disk = json.loads((ROOT / "data" / "derived" / "cdr_options.json").read_text(encoding="utf-8"))
    assert on_disk == json.loads(json.dumps(built)), "data/derived/cdr_options.json is stale: run models/cdr_options.py"


def test_peat_is_an_avoided_emission_and_its_worst_case_is_shown(built):
    f, ev = built["factors"], built["evidence"]
    kinds = {o["id"]: o["kind"] for o in built["options"]}
    assert kinds["peat"] == "avoided emission" and kinds["geo_co2"] == "avoided emission"
    fall = ev["peat_rewet_meta_c"]["value"] * C_TO_CO2
    assert f["peat"][0] == pytest.approx(fall - ev["peat_rewetted_co2e"]["ch4"], rel=1e-5)
    assert f["peat"][1] == pytest.approx(ev["peat_drained_grass_poor_co2e"]["value"] - ev["peat_rewetted_co2e"]["value"], rel=1e-5)
    assert f["peat_worst"] < 0 < f["peat"][0] < f["peat"][1]              # with the highest methane factor rewetting warms at first


def test_nothing_is_added_up_across_kinds(built):
    text = json.dumps({k: built[k] for k in ("factors", "case", "tool", "default_rows")}).lower()
    assert "total" not in text and "sum" not in text
    assert {r["option"] for r in built["tool"]["rows"]} <= {o["id"] for o in built["options"]}


def test_the_forest_growth_rate_is_applied_only_to_former_pasture(built):
    forest = [k for k in built["case"] if "forest" in k]
    assert forest and all(k.startswith("forest_if_pasture") for k in forest)
    assert built["factors"]["forest_plan"] < built["factors"]["forest_upper"]
    ev = built["evidence"]
    assert ev["nf_tree_c"]["high"] < ev["ew_tree_c"]["low"]              # the plots: natural forest holds less tree carbon than exotic woodland


def test_both_readings_of_the_yield_equation_are_carried(built):
    f, yc = built["factors"], built["yield_check"]
    assert yc["rice residues"]["celsius_mean_gap"] < yc["rice residues"]["kelvin_mean_gap"]      # a high-ash feedstock tells the readings apart
    assert max(yc["wood"]["celsius_mean_gap"], yc["wood"]["kelvin_mean_gap"]) < 0.03              # wood does not
    assert f["biochar_per_t"] == [f["biochar_per_t_kelvin"][0], f["biochar_per_t_celsius"][1]]    # kelvin sets the low end
    assert 0.1 < f["biochar_share_of_wood_c"][0] < f["biochar_share_of_wood_c"][1] < 0.5


def test_one_hectare_of_the_block_goes_to_one_use(built):
    t = built["tool"]
    rows = {r["id"]: r for r in C.tool_rows(t, {"block_ha": 1000, "forest_pct": 30, "trees_pct": 70})}
    assert rows["forest"]["quantity"] + rows["trees"]["quantity"] + rows["soc"]["quantity"] == pytest.approx(1000)
    assert rows["soc"]["quantity"] == 0 and rows["soc"]["high"] == 0
    with pytest.raises(ValueError):
        C.tool_rows(t, {"forest_pct": 60, "trees_pct": 50})


def test_no_working_notes_are_left_in_tracked_files():
    marks = ("WORKING" + " NOTES", "STILL TO" + " CHECK")
    names = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT, capture_output=True, text=True).stdout.split("\0")
    hits = []
    for n in names:
        p = ROOT / n
        if p.suffix.lower() in {".py", ".md", ".yaml", ".yml", ".csv", ".json", ".html", ".txt", ".sh"} and p.is_file():
            t = p.read_text(encoding="utf-8", errors="ignore")
            hits += [f"{n}: {m}" for m in marks if m in t]
    assert not hits, hits


# ------------------------------------------------------------------------------------------- the text of the page
def test_no_figure_is_typed_into_the_text_of_the_page():
    """Every number on the page comes from the derived file or from the report: the text of the page module holds no
    digits (assumption and decision numbers, CO2 and heading tags apart)."""
    tree = ast.parse((ROOT / "models" / "other_options_page.py").read_text(encoding="utf-8"))
    hits = []
    for node in tree.body:
        name = node.name if isinstance(node, ast.FunctionDef) else \
            node.targets[0].id if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) else None
        if name in P.NOT_PROSE:
            continue
        docs = {id(n.body[0].value) for n in ast.walk(node)
                if isinstance(n, (ast.FunctionDef, ast.Module)) and n.body and isinstance(n.body[0], ast.Expr)
                and isinstance(n.body[0].value, ast.Constant)}
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            docs.add(id(node.value))                                       # the description at the head of the module
        for n in ast.walk(node):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and " " in n.value and id(n) not in docs:
                words = re.sub(r"</?h[1-6]|CO2|\b[AD]\d+\b", "", n.value)
                if re.search(r"\d", words):
                    hits.append(f"{name}: {n.value[:70]!r}")
    assert not hits, hits


def test_the_wording_is_checked_against_the_figures_it_is_wrapped_around(built):
    P.checked(built)
    for key, value in (("peat_worst", 1.0), ("trees_soil", [0.5, 2.0]), ("cryptomeria", [1.0, 2.0]), ("biochar_left", [0.4, 0.9]),
                       ("forest_plan", 1.0), ("trees", [1.0, 14.0]), ("horizon_yr", 50.0)):
        changed = copy.deepcopy(built)
        changed["factors"][key] = value
        with pytest.raises(SystemExit):
            P.checked(changed)


def test_the_reference_option_is_left_open(built):
    erw = built["options"][0]
    assert erw["id"] == "erw" and erw["verdict"] == "open" and P.VERDICT["open"] == "Open question"
    assert all(o["verdict"] != "open" for o in built["options"][1:])


def test_numbers_are_rounded_as_the_script_of_the_page_rounds_them():
    """Two significant figures, a tie away from zero, no trailing zeros; areas with at most one decimal."""
    assert [P.sig2(x) for x in (0, 1250, 0.5, 99.6, 240.067, 0.0114864, 125404)] == ["0", "1,300", "0.5", "100", "240", "0.011", "130,000"]
    assert [P.whole(x) for x in (0, 2.5, 2975.75, 11169)] == ["0", "3", "2,976", "11,169"]
    assert [P.one(x) for x in (0, 2.5, 52.5, 2975.75, 0.05, 100.0)] == ["0", "2.5", "52.5", "2,975.8", "0.1", "100"]
    assert P.span(3.2, 3.2) == "3.2" and P.span(240.067, 1612.5) == "240 to 1,600"


# ------------------------------------------------------------------------------------------- the page
HARNESS = """
const fs = require("fs");
const [scriptFile, dataFile, casesFile] = process.argv.slice(2);
const data = fs.readFileSync(dataFile, "utf8"), cases = JSON.parse(fs.readFileSync(casesFile, "utf8")), els = {};
function el(id) {
  if (!els[id]) {
    els[id] = {id: id, textContent: "", value: "", className: "", heard: {}, classList: {toggle() {}, remove() {}, add() {}},
               setAttribute() {}, getAttribute() { return null; }, addEventListener(type, fn) { this.heard[type] = fn; },
               scrollIntoView() {}, querySelectorAll() { return []; }};
  }
  return els[id];
}
el("cdr-data").textContent = data;
global.document = {getElementById: el};
global.window = {location: {hash: ""}};
(0, eval)(fs.readFileSync(scriptFile, "utf8"));
const D = JSON.parse(data);
process.stdout.write(JSON.stringify(cases.map(function (state) {
  D.tool.inputs.forEach(function (i) { el("cdr-in-" + i.id).value = String(state[i.id]); });
  el("cdr-in-peat_ha").heard.input();
  const cells = {};
  D.tool.rows.forEach(function (r) { ["q", "r", "p"].forEach(function (k) { cells["cdr-" + k + "-" + r.id] = el("cdr-" + k + "-" + r.id).textContent; }); });
  D.tool.inputs.forEach(function (i) { cells["cdr-out-" + i.id] = el("cdr-out-" + i.id).textContent; });
  return cells;
})));
"""


def expected_cells(tool, state) -> dict:
    """What the area tool must show for one setting of the sliders, from the code that the page says it follows."""
    cells = {}
    for r in C.tool_rows(tool, state):
        cells["cdr-q-" + r["id"]] = html.unescape(P.amount(r["quantity"], r["unit"]))
        cells["cdr-r-" + r["id"]] = P.span(r["low"], r["high"])
        cells["cdr-p-" + r["id"]] = P.span(r["pct_low"], r["pct_high"]) + "%"
    for i in tool["inputs"]:
        cells["cdr-out-" + i["id"]] = P.whole(state[i["id"]]) + ("%" if i["unit"] == "%" else " " + i["unit"])
    return cells


@needs_page
@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_script_of_the_page_shows_what_the_code_computes(built, tmp_path):
    """The script of the built page is run outside a browser for several hundred settings of the sliders; every cell
    of the area tool must read exactly as models/cdr_options.py and the page module would write it."""
    m = re.search(r'<script type="application/json" id="cdr-data">(.*?)</script>\s*<script>(.*?)</script>', PAGE.read_text(encoding="utf-8"), flags=re.S)
    assert m, "the page carries no data and script"
    tool = built["tool"]
    rng = random.Random(20261205)
    span = {i["id"]: (i["min"], i["max"], i["step"]) for i in tool["inputs"]}
    states = [{k: v[0] for k, v in span.items()}, {i["id"]: i["default"] for i in tool["inputs"]},
              dict({k: v[1] for k, v in span.items()}, trees_pct=0), dict({k: v[1] for k, v in span.items()}, forest_pct=0)]
    while len(states) < 400:
        s = {k: rng.randrange(v[0], v[1] + 1, v[2]) for k, v in span.items()}
        if s["forest_pct"] + s["trees_pct"] <= 100:
            states.append(s)
    for name, content in (("harness.js", HARNESS), ("script.js", m.group(2)), ("data.json", m.group(1)), ("cases.json", json.dumps(states))):
        (tmp_path / name).write_text(content, encoding="utf-8")
    r = subprocess.run(["node", "harness.js", "script.js", "data.json", "cases.json"], cwd=tmp_path, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-800:]
    shown = json.loads(r.stdout)
    assert len(shown) == len(states)
    wrong = [(s, k, want, got[k]) for s, got in zip(states, shown) for k, want in expected_cells(tool, s).items() if got[k] != want]
    assert not wrong, wrong[:5]


@needs_page
def test_the_page_embeds_exactly_the_derived_data(built):
    t = PAGE.read_text(encoding="utf-8")
    m = re.search(r'<script type="application/json" id="cdr-data">(.*?)</script>', t, flags=re.S)
    assert m, "the page carries no embedded data"
    assert "</" not in m.group(1)
    data = json.loads(m.group(1))
    assert data["tool"] == json.loads(json.dumps(built["tool"]))
    assert data["default_rows"] == json.loads(json.dumps(built["default_rows"]))
    assert {o["id"] for o in data["options"]} == {o["id"] for o in built["options"]}


@needs_page
def test_the_page_says_what_it_is_and_adds_nothing_up():
    t = html.unescape(re.sub(r"<script.*?</script>", " ", PAGE.read_text(encoding="utf-8"), flags=re.S))
    plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t))
    for phrase in ("not a carbon claim", "desk screening", "Nothing on this page is measured", "avoided emission", "not added up",
                   "This study's judgement"):
        assert phrase.lower() in plain.lower(), phrase
    assert not re.search(r"\btotal removal\b|\bgrand total\b", plain, flags=re.I)
    assert not re.search("[" + chr(8211) + chr(8212) + "]", plain), "an en or em dash is on the page"


@needs_page
def test_every_source_link_on_the_page_exists_on_the_references_page():
    keys = set(re.findall(r'href="references\.html#([^"]+)"', PAGE.read_text(encoding="utf-8")))
    ids = set(re.findall(r'<tr id="([^"]+)"', (ROOT / "site" / "references.html").read_text(encoding="utf-8")))
    assert len(keys) > 25 and keys <= ids, sorted(keys - ids)
