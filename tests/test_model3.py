"""Model 3: ocean retention from PyCO2SYS and the river mixing point (PHREEQC)."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))

import model3_downstream as m3  # noqa: E402


def test_eta_ocean_equals_numerical_derivative():
    import PyCO2SYS as pyco2
    eta, _ = m3.eta_ocean(19.0, 36.2, 430.0, 2380.0)
    kw = dict(par2=430.0, par1_type=1, par2_type=4, temperature=19.0, salinity=36.2, opt_k_carbonic=10, opt_total_borate=2)
    d0 = pyco2.sys(par1=2380.0, **kw)["dic"]
    d1 = pyco2.sys(par1=2381.0, **kw)["dic"]
    assert float(eta) == pytest.approx(float(d1 - d0), abs=0.002)
    assert 0.78 < float(eta) < 0.90


def test_eta_ocean_falls_with_temperature():
    e_cold, _ = m3.eta_ocean(15.0, 36.2, 430.0)
    e_warm, _ = m3.eta_ocean(24.0, 36.2, 430.0)
    assert float(e_cold) > float(e_warm)


def test_river_mixing_no_loss_when_undersaturated():
    out = m3.river_mixing(0.2, 7.0, 0.5, 1.7, 0.1)
    sub = out[out.f > 0]
    assert (sub.si_calcite_mix < 0).all()
    assert sub.eta_river.min() > 0.97


def test_river_mixing_conservative_precipitation_when_supersaturated():
    out = m3.river_mixing(6.0, 7.6, 1.0, 1.7, 0.1)
    sub = out[out.f > 0]
    assert sub.si_calcite_after.max() <= 1e-6       # calcite allowed to precipitate at SI = 0
    if (sub.si_calcite_mix > 0.05).any():
        assert sub.eta_river.min() < 0.9
