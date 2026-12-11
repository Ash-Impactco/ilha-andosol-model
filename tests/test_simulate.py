import numpy as np
import pytest

from rockcheck import simulate as sim
from rockcheck.constants import M_CO2
from rockcheck.minerals import Phase, dissolution_rate, feedstock_phases, reference_density, reference_molar_mass


def forsterite():
    return Phase("forsterite", 100.0, "forsterite", reference_molar_mass("forsterite"), reference_density("forsterite"), {"MgO": 2.0, "SiO2": 1.0})


@pytest.fixture(scope="module")
def fo_run():
    return sim.run_simulation(sim.SimulationInputs([forsterite()], soil_ph=5.5, pco2_uatm=4000, temp_c=15, water_rock_ratio=500, duration_days=365))


def test_geometric_surface_area():
    # 6 / (3.0 g/cm3 * 100 um) = 6 / (3.0e6 g/m3 * 1e-4 m) = 0.02 m2/g
    assert sim.geometric_surface_area(100.0, 3.0) == pytest.approx(0.02)
    assert sim.geometric_surface_area(100.0, 3.0, roughness=5) == pytest.approx(0.1)


def test_water_rock_ratio_from_drainage():
    # 1000 mm on one hectare is 10,000 t of water; over 20 t of rock that is 500
    assert sim.water_rock_ratio_from_drainage(1000, 20) == pytest.approx(500)


def test_forsterite_stoichiometry_and_mass_balance(fo_run):
    ts = fo_run.timeseries
    last = ts.iloc[-1]
    assert last["Mg_mmol_kgw"] / last["Si_mmol_kgw"] == pytest.approx(2.0, rel=1e-3)
    # dissolved moles from the remaining mass equal the Si that appeared in solution
    m0 = 2.0 / reference_molar_mass("forsterite")  # mol in 2 g rock per kg water
    assert last["dissolved_pct: forsterite"] / 100.0 * m0 * 1000 == pytest.approx(last["Si_mmol_kgw"], rel=1e-3)
    # all alkalinity comes from Mg: charge balance
    assert last["cation_charge_released_meq_kgw"] == pytest.approx(2 * last["Mg_mmol_kgw"], rel=1e-6)
    assert last["alkalinity_meq_kgw"] - ts.iloc[0]["alkalinity_meq_kgw"] == pytest.approx(last["cation_charge_released_meq_kgw"], rel=2e-3)


def test_initial_rate_matches_hand_calculation():
    """Over a very short run the pH stays at its start value, so the dissolved amount is
    rate * area * time with the Palandri and Kharaka rate at the starting pH and 15 C."""
    seconds = 3600.0
    inp = sim.SimulationInputs([forsterite()], soil_ph=5.5, pco2_uatm=4000, temp_c=15, water_rock_ratio=500, duration_days=seconds / 86400.0, n_steps=2)
    res = sim.run_simulation(inp)
    area = sim.geometric_surface_area(50.0, reference_density("forsterite")) * 2.0  # m2 in 2 g of rock
    expected_mol = dissolution_rate("forsterite", 5.5, 15.0) * area * seconds
    got_mol = res.timeseries.iloc[-1]["Si_mmol_kgw"] / 1000.0
    assert got_mol == pytest.approx(expected_mol, rel=0.03)


def test_ph_and_dic_rise_and_uptake_is_consistent(fo_run):
    ts = fo_run.timeseries
    assert ts["pH"].iloc[0] == pytest.approx(5.5, abs=0.01)
    assert np.all(np.diff(ts["pH"]) > -1e-6)
    assert np.all(np.diff(ts["DIC_mmol_kgw"]) > -1e-9)
    last = ts.iloc[-1]
    d_dic = (last["DIC_mmol_kgw"] - ts["DIC_mmol_kgw"].iloc[0]) / 1000.0
    assert last["CO2_uptake_kg_per_t_rock"] == pytest.approx(d_dic * M_CO2 * 500, rel=1e-9)
    assert last["CO2_uptake_t_per_ha"] == pytest.approx(last["CO2_uptake_kg_per_t_rock"] / 1000 * 20, rel=1e-9)
    # never more than 1 mol CO2 per equivalent of cation charge
    assert fo_run.summary["mol_CO2_per_eq_cation"] <= 1.0 + 1e-6


def test_strong_acid_start_lowers_carbon_efficiency():
    ph_eq = sim.co2_water_ph(1000, 15)
    assert 5.0 < ph_eq < 5.6
    acid = sim.run_simulation(sim.SimulationInputs(feedstock_phases("basalt_bhvo2"), soil_ph=4.5, pco2_uatm=1000, water_rock_ratio=1000))
    mild = sim.run_simulation(sim.SimulationInputs(feedstock_phases("basalt_bhvo2"), soil_ph=5.8, pco2_uatm=1000, water_rock_ratio=1000))
    assert acid.summary["initial_alkalinity_meq_kgw"] < 0 < mild.summary["initial_alkalinity_meq_kgw"]
    assert acid.summary["mol_CO2_per_eq_cation"] < mild.summary["mol_CO2_per_eq_cation"]


def test_feedstock_order_and_milestones():
    out = {}
    for fid in ("basalt_bhvo2", "dunite_dts1", "wollastonite_h2020"):
        out[fid] = sim.run_simulation(sim.SimulationInputs(feedstock_phases(fid)))
    assert out["basalt_bhvo2"].summary["CO2_uptake_kg_per_t_rock"] < out["dunite_dts1"].summary["CO2_uptake_kg_per_t_rock"] < out["wollastonite_h2020"].summary["CO2_uptake_kg_per_t_rock"]
    assert list(out["dunite_dts1"].milestones["month"]) == [1, 6, 12]
    assert out["wollastonite_h2020"].summary["max_SI_calcite"] > 0  # flagged in assumptions
    assert any("supersaturated" in a for a in out["wollastonite_h2020"].assumptions)


def test_result_lists_what_is_not_modelled():
    res = sim.run_simulation(sim.SimulationInputs([forsterite()], duration_days=30, n_steps=5))
    text = " ".join(res.not_modelled).lower()
    for word in ("sorption", "secondary minerals", "plant uptake", "leaching", "ocean"):
        assert word in text
    assert "MIN3P" in res.next_steps and "SCEPTER" in res.next_steps and "licence" in res.next_steps
    assert "KINETICS" in res.phreeqc_input


def test_input_validation():
    with pytest.raises(ValueError):
        sim.run_simulation(sim.SimulationInputs([forsterite()], soil_ph=1.0))
    with pytest.raises(ValueError):
        sim.run_simulation(sim.SimulationInputs([Phase("quartz", 100.0)]))
