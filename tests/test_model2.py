"""Model 2 (PHREEQC column) and the shared Method B helpers.

Checks: published Method B numbers (Dietzen et al. 2026), lab/in-situ pH round trip, exchanger
calibration, PHREEQC conservation of base cations, a no-rock column that stays near its start, and
the treated-minus-control ledger adding up. Runs needing the private feedstock overlay are skipped
when it is absent.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))

from carbonate import insitu_ph_from_lab, lab_ph_from_insitu, method_b_average, method_b_factor  # noqa: E402
from common import PRIVATE_FEEDSTOCK, load_config  # noqa: E402

HAVE_PRIVATE = PRIVATE_FEEDSTOCK.exists()


def test_method_b_published_end_points():
    # Dietzen et al. (2026): factor 0.45 at in-situ pH 4.60 with 40,000 ppm; 0.69 at pH 5.62 with 1,000 ppm
    assert method_b_factor(4.60, 40000) == pytest.approx(0.45, abs=0.02)
    assert method_b_factor(5.62, 1000) == pytest.approx(0.69, abs=0.02)


def test_insitu_ph_from_lab_matches_published_pair():
    # Dietzen et al. (2026) report lab pH 5.79 and in-situ pH 4.60 at 40,000 ppm
    assert float(insitu_ph_from_lab(5.79, 40000)) == pytest.approx(4.60, abs=0.05)


def test_lab_insitu_round_trip():
    for ph in [5.0, 5.5, 6.0, 6.5]:
        for pc in [4000, 10000, 30000]:
            back = float(lab_ph_from_insitu(insitu_ph_from_lab(ph, pc), pc))
            assert back == pytest.approx(ph, abs=1e-6)


def test_method_b_averages_factors_not_ph():
    phs = [4.8, 6.2]
    avg_of_factors = method_b_average(phs, 4000)
    factor_of_avg = float(method_b_factor(np.mean(phs), 4000))
    assert avg_of_factors == pytest.approx(np.mean([method_b_factor(p, 4000) for p in phs]))
    assert abs(avg_of_factors - factor_of_avg) > 0.01


def _short(p, years=5):
    q = dict(p)
    q["years"] = years
    q["top"], q["sub"] = dict(p["top"]), dict(p["sub"])
    return q


def test_exchanger_calibration_hits_target_ph():
    import model2_cation_fate as m
    p = m.central_params(load_config())
    comp, _, _ = m._layer_exchange(p["top"], "top", p["theta"])
    target = float(insitu_ph_from_lab(p["top"]["ph_lab"], 4000))
    lk = m.fit_logk_h(comp, "X", target, 4000, 1.7, 13.5)
    assert 0 < lk < 6
    assert m.equilibrium_ph(comp, "X", lk, 4000, 1.7, 13.5) == pytest.approx(target, abs=0.01)
    # a more acid soil at the same base saturation needs a weaker hold on H+
    lk_acid = m.fit_logk_h(comp, "X", target - 0.2, 4000, 1.7, 13.5)
    assert lk_acid < lk


@pytest.mark.skipif(not HAVE_PRIVATE, reason="private feedstock overlay not present")
def test_phreeqc_conserves_base_cations():
    import model2_cation_fate as m
    m._CONTROL_CACHE.clear()
    p = _short(m.central_params(load_config()), years=6)
    d = m.paired_run(p)
    assert np.nanmax(np.abs(d.mass_balance_rel)) < 0.01


@pytest.mark.skipif(not HAVE_PRIVATE, reason="private feedstock overlay not present")
def test_treated_minus_control_ledger_adds_up():
    import model2_cation_fate as m
    m._CONTROL_CACHE.clear()
    p = _short(m.central_params(load_config()), years=6)
    p["rate_t_ha"] = 100.0
    d = m.paired_run(p)
    total = d.net_sorption + d.d_solution + d.base_export
    rel = np.maximum(d.release, 1.0)
    assert np.max(np.abs(total - d.release) / rel) < 0.01


def test_no_rock_no_nitrogen_column_is_near_steady():
    import model2_cation_fate as m
    p = _short(m.central_params(load_config()), years=5)
    p["n_kg_ha"] = 0.0
    df, meta = m.run_column(p, rock_on=False)
    a = m.annual_summary(df, meta, p)
    assert abs(a.ph_top.iloc[-1] - meta["ph_top0"]) < 0.1
    assert abs(a.bs_top.iloc[-1] - p["top"]["bs"]) < 0.03


def test_emulator_reproduces_training_runs():
    path = ROOT / "data" / "derived" / "model2_lhs_runs.csv"
    if not path.exists():
        pytest.skip("Model 2 hypercube not run yet")
    import pandas as pd
    import model2_cation_fate as m
    lhs = pd.read_csv(path)
    if lhs.run.nunique() < 40:
        pytest.skip("hypercube too small (quick run)")
    e = m.Emulator(lhs, smoothing=1e-4)
    runs = lhs.groupby("run").first().sort_index()
    pred = e.predict({k: runs[k].values for k in m.EMU_INPUTS})
    truth = lhs.pivot(index="run", columns="year", values="export_share").sort_index().values
    assert np.sqrt(np.mean((pred["export_share"] - np.clip(truth, 0, 1)) ** 2)) < 0.05
