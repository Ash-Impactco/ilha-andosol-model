"""Tests for the soil column model."""
import pytest

from rockcheck.column import ColumnInputs, build_column_input, grid, run_column
from rockcheck.minerals import feedstock_phases


def test_derived_quantities_by_hand():
    inp = ColumnInputs(phases=[], years=2.0)
    # rock: 20 t/ha = 2 kg/m2 in 0.10 m of soil at water content 0.5 = 50 kg water/m2, so 40 g per kg water
    assert inp.rock_g_per_kgw == pytest.approx(40.0)
    # exchanger: 15 cmol/kg = 0.15 mol/kg soil, times 0.8 kg soil per L, over 0.5 L water per L = 0.24 mol per kg water
    assert inp.exchanger_mol_per_kgw == pytest.approx(0.24)
    # cells of 2.5 cm hold 0.5 * 25 mm = 12.5 mm of water; 2 years of 1500 mm is 3000 mm = 240 pulses
    assert inp.pore_water_mm_per_cell == pytest.approx(12.5)
    assert inp.shifts == 240
    assert inp.rock_cells == 4
    assert inp.water_kg_per_ha_per_cell == pytest.approx(125000.0)


def test_input_has_transport_exchange_and_kinetics():
    inp = ColumnInputs(phases=feedstock_phases("wollastonite_h2020"), years=0.5)
    text = build_column_input(inp, 5.08)
    for word in ("TRANSPORT", "EXCHANGE 1-20", "KINETICS 1-4", "Gibbsite 0 0", "-equilibrate 0"):
        assert word in text


@pytest.fixture(scope="module")
def wollastonite_run():
    return run_column(ColumnInputs(phases=feedstock_phases("wollastonite_h2020"), years=0.5))


def test_budget_closes(wollastonite_run):
    b = wollastonite_run.budget
    assert b["released_eq_ha"] > 0
    assert abs(b["unaccounted_eq_ha"]) < 0.02 * b["released_eq_ha"]


def test_control_column_stays_put(wollastonite_run):
    c = wollastonite_run.control
    end = c[c["pulse"] == c["pulse"].max()]
    assert end["pH"].between(5.49, 5.51).all()
    assert (c["rock_charge_released_meq_kgw"] == 0).all()


def test_rock_raises_ph_in_the_rock_layer(wollastonite_run):
    s = wollastonite_run.summary
    assert s["top_pH_end"] > s["control_top_pH_end"] + 0.5


def test_acid_soil_holds_basalt_cations_on_the_exchanger():
    r = run_column(ColumnInputs(phases=feedstock_phases("basalt_bhvo2"), years=0.5, soil_ph=4.6))
    assert r.summary["pct_released_held_on_exchanger"] > 90
    assert r.summary["pct_released_drained"] < 5


def test_grid_shape(wollastonite_run):
    days, depth, z = grid(wollastonite_run.treated, "pH")
    assert z.shape == (len(depth), len(days)) == (20, wollastonite_run.inputs.shifts)


@pytest.mark.parametrize("kw", [{"soil_ph": 2.0}, {"water_content": 0.01}, {"n_cells": 2}, {"mixing_depth_cm": 80.0}])
def test_bad_inputs_rejected(kw):
    with pytest.raises(ValueError):
        ColumnInputs(phases=[], **kw).validate()
