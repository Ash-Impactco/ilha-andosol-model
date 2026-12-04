"""Tests for the field-data updater and the lab simulator (synthetic data only)."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "models"))
from common import OUT, load_config, prior_ppf  # noqa: E402

needs_emulator = pytest.mark.skipif(not (OUT / "model2_lhs_runs.csv").exists(), reason="Model 2 hypercube not run yet")
needs_private = pytest.mark.skipif(
    not os.path.exists(os.path.join(os.path.dirname(__file__), "..", "data", "raw", "private", "feedstock_private.json")),
    reason="private feedstock overlay missing")


def test_stage1_grid_posterior_matches_conjugate():
    """A uniform prior with one precise Gaussian observation: the grid posterior mean and SD match the
    analytical truncated-normal answer."""
    import update_with_field_data as U
    cfg = load_config(with_overrides=False)
    obs = pd.DataFrame([dict(observation="base_saturation", value=0.45, sd=0.02, n=1, year=np.nan, rate_t_ha=np.nan,
                             extra_sd=0.0, unit="", source="test", note="")])
    U_, informed = U.stage1_u(cfg, obs, 40000, np.random.default_rng(1))
    import model4_net_removal as m4
    x = prior_ppf(cfg["priors"]["base_saturation"], U_[:, m4.INPUTS.index("base_saturation")])
    assert informed == ["base_saturation"]
    assert abs(x.mean() - 0.45) < 0.003
    assert abs(x.std() - 0.02) < 0.002


def test_lysimeter_flux_units():
    """100 mm of drainage at 1 meq/L of Ca is 1,000 eq/ha; control at zero gives a 1,000 eq/ha difference."""
    import update_with_field_data as U
    rows = []
    for lid, rate, ca in [("a", 40, 20.039), ("b", 40, 20.039), ("c", 0, 0.0), ("d", 0, 0.0)]:
        rows.append(dict(lysimeter_id=lid, treatment="x", rate_t_ha=rate, year_since_spreading=1, drainage_mm_since_last=100.0,
                         ca_mg_l=ca, mg_mg_l=0.0, na_mg_l=0.0, k_mg_l=0.0))
    out = U.observations_from_lysimeters(pd.DataFrame(rows))
    flux = [r for r in out if r["observation"] == "export_flux_eq_ha_yr"][0]
    assert abs(flux["value"] - 1000.0) < 1.0


@needs_emulator
@needs_private
def test_updater_recovers_synthetic_truth():
    import update_with_field_data as U
    cfg = load_config(with_overrides=False)
    obs, res, si, so = U.selftest(cfg, n=2500, seed=99)
    direct = si[si.input.isin(res["informed"])]
    assert direct.truth_in_post90.mean() >= 0.8
    assert direct.width_ratio.median() < 0.6
    assert res["ess"] > 100
    assert so[so.metric == "net"].truth_in_post90.all()


@needs_private
def test_batch_fit_is_unbiased():
    import lab_simulator as L
    import model2_cation_fate as m2
    cfg = load_config(with_overrides=False)
    _, eq = m2.rock_moles_per_kg()
    lab = cfg["lab"]
    est = []
    for s in range(40):
        rng = np.random.default_rng(500 + s)
        d = L.simulate_batch(lab, 0.5, 0.4, lab["batch_ph"], 3, 5.08, eq, rng)
        est.append(L.fit_batch(d.ph, d.days, d.frac, 5.08)[:2])
    est = np.array(est)
    assert abs(est[:, 1].mean() - 0.4) < 0.01
    assert abs(est[:, 0].mean() - 0.5) < 0.02
