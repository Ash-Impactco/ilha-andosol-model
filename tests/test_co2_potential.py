import pytest

from rockcheck.co2_potential import both_pathways, co2_potential
from rockcheck.data import get_feedstock


def test_hand_checked_bhvo2_bicarbonate():
    """Hand calculation for USGS BHVO-2 (CaO 11.40, MgO 7.257, Na2O 2.219, K2O 0.5130 wt%).

    Molar masses from IUPAC abridged atomic weights:
      CaO 56.077, MgO 40.304, Na2O 61.979, K2O 94.195, CO2 44.009 g/mol
    Moles per 100 g rock:
      CaO  11.40  / 56.077 = 0.203292
      MgO   7.257 / 40.304 = 0.180057
      Na2O  2.219 / 61.979 = 0.035802
      K2O   0.5130 / 94.195 = 0.005446
      sum                  = 0.424597
    Bicarbonate pathway, eta = 2: 44.009 / 100 * 0.424597 * 2 = 0.37372 t CO2 per t rock
    Carbonate pathway: 44.009 / 100 * (0.203292 + 0.180057) = 0.16871 t CO2 per t rock
    """
    oxides = {"CaO": 11.40, "MgO": 7.257, "Na2O": 2.219, "K2O": 0.5130}
    assert co2_potential(oxides, "bicarbonate").t_co2_per_t_rock == pytest.approx(0.37372, abs=2e-5)
    assert co2_potential(oxides, "carbonate").t_co2_per_t_rock == pytest.approx(0.16871, abs=2e-5)


def test_pure_cao_is_stoichiometric():
    # 100 wt% CaO: 2 mol CO2 per mol CaO on the bicarbonate pathway, 1 on the carbonate pathway
    bic = co2_potential({"CaO": 100.0}, "bicarbonate").t_co2_per_t_rock
    carb = co2_potential({"CaO": 100.0}, "carbonate").t_co2_per_t_rock
    assert bic == pytest.approx(2 * 44.009 / 56.077, rel=1e-4)
    assert bic == pytest.approx(2 * carb)


def test_sodium_and_potassium_only_count_for_bicarbonate():
    res = both_pathways({"Na2O": 5.0, "K2O": 5.0})
    assert res["carbonate"].t_co2_per_t_rock == 0.0
    assert res["bicarbonate"].t_co2_per_t_rock > 0.0


def test_eta_scales_result_and_is_bounded():
    oxides = {"CaO": 25.0}
    full = co2_potential(oxides, eta=2.0).t_co2_per_t_rock
    assert co2_potential(oxides, eta=1.5).t_co2_per_t_rock == pytest.approx(0.75 * full)
    with pytest.raises(ValueError):
        co2_potential(oxides, eta=2.5)


def test_inorganic_carbon_is_subtracted():
    f = get_feedstock("wollastonite_h2020")
    raw = co2_potential(f["oxides"], "carbonate")
    net = co2_potential(f["oxides"], "carbonate", subtract_inorganic_carbon=True)
    # 1.67 wt% CO2 already in the rock = 0.0167 t CO2 per t on the carbonate pathway
    assert raw.t_co2_per_t_rock - net.t_co2_per_t_rock == pytest.approx(0.0167, abs=1e-4)
    assert net.inorganic_carbon_correction == pytest.approx(0.0167, abs=1e-4)


def test_sulfur_and_phosphorus_reduce_potential():
    base = co2_potential({"CaO": 30.0, "SO3": 1.3, "P2O5": 0.74})
    cut = co2_potential({"CaO": 30.0, "SO3": 1.3, "P2O5": 0.74}, include_sulfur_phosphorus=True)
    assert cut.t_co2_per_t_rock < base.t_co2_per_t_rock


def test_result_carries_upper_bound_note_and_assumptions():
    res = co2_potential({"CaO": 25.0, "MgO": 20.0})
    assert "Upper bound" in res.note
    assert len(res.assumptions) >= 3
    assert res.kg_co2_per_t_rock == pytest.approx(1000 * res.t_co2_per_t_rock)


def test_bad_input_rejected():
    with pytest.raises(ValueError):
        co2_potential({"CaO": -1.0})
    with pytest.raises(ValueError):
        co2_potential({"CaO": 1.0}, pathway="magic")
