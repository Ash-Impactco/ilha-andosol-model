import math

import pytest

from rockcheck import reactivity
from rockcheck.data import get_feedstock
from rockcheck.minerals import dissolution_rate, feedstock_phases, plagioclase_rate_key, reference_density
from rockcheck.norm import cipw_norm


def test_rate_at_reference_matches_hand_calculation():
    """Forsterite at 25 C and pH 5.5 (Palandri and Kharaka 2004, Table 23).

    acid:    10^(-6.85) * (10^-5.5)^0.470 = 10^(-6.85 - 2.585) = 10^-9.435 = 3.673e-10
    neutral: 10^-10.64 = 2.291e-11
    sum = 3.902e-10 mol/m2/s
    """
    assert dissolution_rate("forsterite", 5.5, 25.0) == pytest.approx(3.902e-10, rel=2e-3)


def test_rate_temperature_correction():
    """Wollastonite, both mechanisms have Ea = 54.7 kJ/mol, so the 15 C rate is the 25 C
    rate times exp(-54.7 / 0.0083145 * (1/288.15 - 1/298.15)) = exp(-0.7658) = 0.4650."""
    ratio = dissolution_rate("wollastonite", 5.5, 15.0) / dissolution_rate("wollastonite", 5.5, 25.0)
    assert ratio == pytest.approx(0.4650, rel=2e-3)


def test_unknown_or_empty_rate_entries_return_none():
    assert dissolution_rate("basaltic_glass", 5.5) is None
    assert dissolution_rate("unobtainium", 5.5) is None


def test_density_from_molar_volume():
    # forsterite: 140.691 g/mol / 43.65 cm3/mol = 3.223 g/cm3
    assert reference_density("forsterite") == pytest.approx(3.223, abs=0.002)


def test_plagioclase_classes():
    assert plagioclase_rate_key(0.05) == "albite"
    assert plagioclase_rate_key(0.56) == "labradorite"
    assert plagioclase_rate_key(0.95) == "anorthite"


def test_norm_of_dunite_is_mostly_olivine_and_conserves_mass():
    f = get_feedstock("dunite_dts1")
    n = cipw_norm(f["oxides"])
    assert n.minerals_wt["olivine"] > 90
    oxide_total = sum(v for k, v in f["oxides"].items() if k not in ("FeO",))
    # Fe2O3T is partly recast as FeO, which weighs less, so the norm sums a little below the oxide total
    assert n.total == pytest.approx(oxide_total, abs=1.2)


def test_norm_of_basalt_has_plagioclase_and_pyroxene():
    n = cipw_norm(get_feedstock("basalt_bhvo2")["oxides"])
    assert n.minerals_wt["anorthite"] + n.minerals_wt["albite"] > 35
    assert n.minerals_wt["diopside"] > 15
    assert 0.5 < n.plagioclase_an < 0.7
    assert not n.warnings


def test_pure_wollastonite_composition_norms_to_wollastonite():
    n = cipw_norm({"CaO": 48.28, "SiO2": 51.72})
    assert n.minerals_wt["wollastonite"] == pytest.approx(100.0, abs=0.1)


def test_measured_mineralogy_is_preferred_over_norm():
    names = [p.name for p in feedstock_phases("wollastonite_h2020")]
    assert names[:2] == ["wollastonite", "diopside"]
    assert any(p.basis.startswith("normative") for p in feedstock_phases("basalt_bhvo2"))


def test_size_term_and_sauter():
    assert reactivity.size_term(10.0) == 1.0
    assert reactivity.size_term(1000.0) == 0.0
    assert reactivity.size_term(100.0) == pytest.approx(0.5)
    # one narrow fraction between 90 and 110 um: Sauter diameter is their geometric mean
    assert reactivity.sauter_from_psd([90, 110], [0, 100]) == pytest.approx(math.sqrt(90 * 110))
    # a spread lowers the surface-weighted diameter below d50
    assert reactivity.sauter_from_d50_d90(100, 300) < 100
    assert reactivity.sauter_from_d50_d90(100, 100) == pytest.approx(100)


def test_score_is_bounded_and_ordered():
    woll = reactivity.reactivity_score(feedstock_phases("wollastonite_h2020"), d50_um=50)
    bas = reactivity.reactivity_score(feedstock_phases("basalt_bcr2"), d50_um=50)
    assert 0 <= bas.score < woll.score <= 100
    fine = reactivity.reactivity_score(feedstock_phases("basalt_bcr2"), d50_um=10)
    assert fine.score > bas.score
    assert "score = 100" in woll.formula
    assert woll.score == pytest.approx(100 * (0.6 * (woll.mineral_term + woll.glass_term) + 0.4 * woll.size_term), abs=0.06)


def test_glass_adds_to_score_through_the_glass_term():
    phases = feedstock_phases("basalt_bcr2")
    no_glass = reactivity.reactivity_score(phases, d50_um=50)
    glassy = reactivity.reactivity_score(phases, glass_wt_pct=40, d50_um=50)
    assert glassy.glass_term == pytest.approx(0.4 * reactivity.F_GLASS)
    assert glassy.mineral_term == pytest.approx(0.6 * no_glass.mineral_term)


def test_score_needs_a_particle_size():
    with pytest.raises(ValueError):
        reactivity.reactivity_score(feedstock_phases("basalt_bcr2"))
