"""Other carbon removal options on Azorean land (site tab "Other options", DECISIONS D30): the screening keeps its own rules.

The tab is a desk screening from published sources, not part of the enhanced weathering model. These tests check that every
figure names a source, that the words carry no figures, that an avoided emission is never booked as a removal, that one
hectare is not given to two uses, and that the page shows exactly what models/cdr_options.py computed.
"""
import html
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))

import cdr_options as C  # noqa: E402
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


# ------------------------------------------------------------------------------------------- the page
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
