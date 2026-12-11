import pytest

from rockcheck import pte
from rockcheck.data import get_feedstock


def by_element(screen):
    return {r.element: r for r in screen.results}


def test_nickel_fail_warn_pass_against_soil_improver_limit():
    assert by_element(pte.screen({"Ni": 119.8}))["Ni"].status == "fail"  # limit 100
    assert by_element(pte.screen({"Ni": 80.0}))["Ni"].status == "warn"  # 75 to 100
    assert by_element(pte.screen({"Ni": 12.57}))["Ni"].status == "pass"


def test_liming_material_has_tighter_nickel_limit():
    assert by_element(pte.screen({"Ni": 95.0}, framework="EU_FPR_PFC3B"))["Ni"].status == "warn"
    assert by_element(pte.screen({"Ni": 95.0}, framework="EU_FPR_PFC2"))["Ni"].status == "fail"


def test_total_chromium_is_never_failed_against_the_cr6_limit():
    r = by_element(pte.screen({"Cr": 3990.0}))["Cr"]
    assert r.status == "needs speciation"
    assert "200 mg/kg" in r.message  # labelling rule mentioned
    assert by_element(pte.screen({"Cr": 1.5}))["Cr"].status == "pass"
    assert by_element(pte.screen({"Cr": 300.0}, cr_vi=3.0))["Cr"].status == "fail"
    assert by_element(pte.screen({"Cr": 50.0}, cr_vi=0.5))["Cr"].status == "pass"


def test_missing_values_are_not_reported_not_pass():
    s = pte.screen({})
    statuses = {r.element: r.status for r in s.results}
    assert statuses["Hg"] == "not reported"
    assert statuses["Co"] == "no limit"
    assert s.overall == "not reported"


def test_example_feedstocks():
    dunite = get_feedstock("dunite_dts1")
    s = pte.screen(dunite["traces"])
    assert s.overall == "fail"
    assert by_element(s)["Ni"].status == "fail"
    flags = pte.chemistry_flags(dunite["oxides"], dunite["traces"], {"olivine": 95.0})
    assert any("asbestiform" in f for f in flags)

    basalt = get_feedstock("basalt_bcr2")
    assert not any("asbestiform" in f for f in pte.chemistry_flags(basalt["oxides"], basalt["traces"], {"quartz": 6.3}))


def test_silica_warning_needs_mineralogy():
    oxides, traces = {"SiO2": 54.0, "MgO": 3.6}, {}
    assert any("0.1 mg/m3" in f for f in pte.chemistry_flags(oxides, traces, {"quartz": 6.3}))
    assert any("unknown" in f for f in pte.chemistry_flags(oxides, traces, None))
    assert pte.chemistry_flags(oxides, traces, {"plagioclase": 50.0}) == []


def test_unknown_framework_and_negative_values():
    with pytest.raises(KeyError):
        pte.screen({"Ni": 1.0}, framework="nope")
    with pytest.raises(ValueError):
        pte.screen({"Ni": -1.0})


def test_frame_has_all_nine_elements():
    df = pte.screen({"Ni": 10}).to_frame()
    assert list(df["element"]) == ["Ni", "Cr", "Co", "As", "Cd", "Pb", "Cu", "Zn", "Hg"]
