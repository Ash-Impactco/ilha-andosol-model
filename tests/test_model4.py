"""Model 4: Equation 4 identities, the noise floor of the value-of-information estimator, the merged
list of first measurements and the proton-budget piston. Planning model only; no field data."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "models"))
from common import OUT, load_config  # noqa: E402

needs_emulator = pytest.mark.skipif(not (OUT / "model2_lhs_runs.csv").exists(), reason="Model 2 hypercube not run yet")
needs_private = pytest.mark.skipif(
    not os.path.exists(os.path.join(os.path.dirname(__file__), "..", "data", "raw", "private", "feedstock_private.json")),
    reason="private feedstock overlay missing")
needs_voi = pytest.mark.skipif(not (OUT / "model4_voi.csv").exists() or not (OUT / "model4_summary.csv").exists(),
                               reason="Model 4 not run yet")


@pytest.fixture(scope="module")
def run():
    import model2_cation_fate as m2
    import model4_net_removal as m4
    cfg = load_config()
    emu = m2.load_emulator()
    _, eq_kg = m2.rock_moles_per_kg()
    inp = m4.draw_inputs(cfg, 1500, np.random.default_rng(11))
    return cfg, m4, inp, (emu, eq_kg, m4.SETable())


@needs_emulator
@needs_private
def test_equation4_identities(run):
    """Net is stored minus emissions; emissions are the sum of their terms; the measurement penalty only
    lowers the result; flooring issuance at zero cannot give more than the net."""
    cfg, m4, inp, model = run
    o = m4.forward(inp, *model, rate=40.0, n_kg=50.0, accounting="A_net")
    e = o["emissions"]
    assert np.allclose(o["net"], o["stored"] - e)
    assert np.allclose(e, o["e_haulage"] + o["e_spreading"] + o["e_feedstock"] + o["e_monitoring"])
    assert np.allclose(o["physical_net"], o["physical"] - e)
    assert np.all(o["stored"] >= 0) and np.all(o["stored"] <= o["potential_t"][:, None] + 1e-9)
    assert np.all(o["physical"] >= 0) and np.all(o["physical"] <= o["potential_t"][:, None] + 1e-9)
    assert np.all(o["se_stored"] >= 0)
    assert np.all(o["cert"] <= o["net"] + 1e-12)
    assert np.all(o["cert_floor"] >= o["cert"] - 1e-12) and np.all(o["cert_floor"] <= o["net"] + 1e-12)
    assert np.all((o["tau"] >= 0) & (o["tau"] <= 1 + 1e-9)) and np.all(np.diff(o["tau"], axis=1) >= -1e-12)
    assert np.all((o["credit_frac"] >= 0) & (o["credit_frac"] <= 1))
    assert np.allclose(np.diff(o["e_haulage"], axis=1), 0.0)          # one-off terms do not grow
    assert np.all(np.diff(o["e_monitoring"], axis=1) > 0)             # monitoring accrues every year


@needs_emulator
@needs_private
def test_deductions_never_raise_stored_removal(run):
    """Every other reading of the non-carbonic deduction stores no more than rock minus control (A_net)."""
    cfg, m4, inp, model = run
    base = m4.forward(inp, *model, accounting="A_net")["stored"]
    for acc in m4.ACCOUNTING[1:]:
        assert np.all(m4.forward(inp, *model, accounting=acc)["stored"] <= base + 1e-12), acc


@needs_emulator
@needs_private
def test_two_readings_are_ordered(run):
    """The 20 cm reading (protocol arithmetic at a 20 cm near-field zone) and the 60 cm reading (REVIEW.md C1):
    what is counted at 60 cm is capped at the cation charge that crossed 20 cm (avoided acid export is not
    credited, D22), so the 20 cm reading stores at least as much with no acid deduction; net is stored minus emissions under both; the measurement penalty only lowers the result; the
    deeper sample layer has the larger standard error; and nothing stored exceeds the potential."""
    cfg, m4, inp, model = run
    o = m4.forward(inp, *model, rate=40.0, n_kg=50.0, accounting="A_net")
    assert np.all(o["stored_nfz"] >= o["stored"] - 1e-12)
    assert np.all(o["nfz_share"] >= o["exp_share"] - 1e-12)
    assert np.allclose(o["net_nfz"], o["stored_nfz"] - o["emissions"])
    assert np.all(o["cert_nfz"] <= o["net_nfz"] + 1e-12)
    assert np.all(o["cert_nfz"] >= -o["emissions"] - 1e-12)             # floored: never worse than the emissions
    assert np.all(o["stored_nfz"] >= 0) and np.all(o["stored_nfz"] <= o["potential_t"][:, None] + 1e-9)
    assert np.all((o["credit_frac_nfz"] >= 0) & (o["credit_frac_nfz"] <= 1))
    assert np.all(np.diff(o["stored_nfz"], axis=1) >= -1e-12)           # cumulative charge past 20 cm does not fall
    assert np.all(o["se_stored_nfz"] >= 0)
    assert np.median(o["se_stored_nfz"][:, -1]) > np.median(o["se_stored"][:, -1])
    assert np.all(o["nfz_hco3_share"] <= o["nfz_share"] + 1e-12)        # bicarbonate is a part of the flux


@needs_emulator
@needs_private
def test_proportional_rule_keeps_at_least_the_additive_rule(run):
    """Biomass and new carbonate (REVIEW.md M1): scaling the pool that leaves by the share not taken off stores
    at least as much as subtracting both terms in full from that pool, under both readings; and the share kept
    lies between 0 and 1."""
    cfg, m4, inp, model = run
    for acc in ("A_net", m4.HEADLINE, "column_hco3"):
        o = m4.forward(inp, *model, rate=40.0, n_kg=50.0, accounting=acc)
        assert np.all((o["keep"] >= 0) & (o["keep"] <= 1))
        assert np.all(o["stored_nfz"] >= o["stored_nfz_additive"] - 1e-12), acc
        if acc != "column_hco3":
            assert np.all(o["stored_additive"] >= 0)


@needs_emulator
@needs_private
def test_every_acid_reading_stores_no_more_than_no_deduction(run):
    """Under the 20 cm reading too, every reading of the non-carbonic deduction, and the column's own
    bicarbonate, stores no more than the case with no deduction (REVIEW.md M2)."""
    cfg, m4, inp, model = run
    base = m4.forward(inp, *model, accounting="A_net")
    for acc in m4.ACCOUNTING[1:]:
        o = m4.forward(inp, *model, accounting=acc)
        assert np.all(o["stored_nfz"] <= base["stored_nfz"] + 1e-12), acc
        assert np.all(o["stored"] <= base["stored"] + 1e-12), acc
    assert m4.HEADLINE in m4.ACCOUNTING and m4.HEADLINE != "A_net"      # the headline carries a deduction


@needs_emulator
@needs_private
def test_rate_scaling(run):
    """Potential and the one-off emissions scale with the rate; monitoring does not."""
    cfg, m4, inp, model = run
    a = m4.forward(inp, *model, rate=40.0)
    b = m4.forward(inp, *model, rate=100.0)
    assert np.allclose(b["potential_t"], 2.5 * a["potential_t"])
    assert np.allclose(b["e_haulage"], 2.5 * a["e_haulage"])
    assert np.allclose(b["e_monitoring"], a["e_monitoring"])


def test_voi_recovers_a_known_driver_and_ignores_the_rest():
    """A target built from one input alone: the measurement of that input gains nearly the whole resolvable
    amount (mean minus P30) and clears the noise floor; of the nine measurements that inform other inputs,
    hardly any may clear it (the floor is the largest of twenty dummies, so about one in twenty does by chance)."""
    import model4_net_removal as m4
    cfg = load_config()
    inp = m4.draw_inputs(cfg, 6000, np.random.default_rng(3))
    rng = np.random.default_rng(4)
    y = -30.0 * inp["monitoring_t_ha_yr"] + rng.normal(0.0, 0.002, 6000)
    d = m4.voi(cfg, inp, y).set_index("measurement")
    resolvable = float(np.mean(y) - np.percentile(y, 30))
    log = d.loc[[m for m in d.index if m.startswith("Monitoring logistics log")][0]]
    assert bool(log.above_floor)
    assert 0.8 * resolvable < log.voi_t_ha < 1.05 * resolvable
    others = d[~d.index.str.startswith("Monitoring logistics log")]
    assert len(others) == 9
    assert int(others.above_floor.sum()) <= 2
    assert float(others.voi_t_ha.abs().max()) < 0.1 * resolvable


def test_first_measurements_rule(monkeypatch):
    """The merging rule on a made-up table: floor and materiality tests, target priority, clear rows before
    marginal rows, each measurement once, no padding."""
    import first_measurements as F
    monkeypatch.setattr(F, "resolvable_gain", lambda *a, **k: {"cert_nfz_y30": 2.0, "net_nfz_y30": 1.0, "physical_y30": 0.1, "tau_y10": 0.1})
    rows = []

    def add(m, target, gain, floor, cost):
        rows.append(dict(measurement=m, informs="x", target=target, voi_t_ha=gain, noise_floor_t_ha=floor,
                         above_floor=gain > floor, cost_eur=cost, voi_per_eur=gain / cost))
    add("A clear on cert", "cert_nfz_y30", 1.0, 0.1, 1000.0)
    add("B marginal on cert", "cert_nfz_y30", 0.15, 0.1, 10.0)           # 1.5 x floor: marginal, although cheapest
    add("C immaterial on cert", "cert_nfz_y30", 0.005, 0.001, 10.0)      # clears the floor, 0.25% of resolvable
    add("C immaterial on cert", "net_nfz_y30", 0.3, 0.01, 10.0)          # counts here
    add("D nothing", "cert_nfz_y30", 0.05, 0.1, 10.0)
    add("D nothing", "physical_y30", -0.01, 0.001, 10.0)
    add("E physical", "physical_y30", 0.02, 0.001, 500.0)
    add("E physical", "tau_y10", 0.03, 0.001, 500.0)
    add("A clear on cert", "net_nfz_y30", 0.5, 0.01, 1000.0)
    d = F.first_measurements(pd.DataFrame(rows))
    assert list(d.measurement) == ["A clear on cert", "C immaterial on cert", "E physical", "B marginal on cert"]
    assert list(d["rank"]) == [1, 2, 3, 4]
    assert list(d.target) == ["cert_nfz_y30", "net_nfz_y30", "physical_y30", "cert_nfz_y30"]
    assert list(d.marginal) == [False, False, False, True]
    assert d.iloc[0].also_clears == "net_nfz_y30" and d.iloc[2].also_clears == "tau_y10"
    assert "D nothing" not in set(d.measurement)
    assert np.isclose(d.iloc[0].share_of_resolvable, 0.5) and np.isclose(d.iloc[0].share_per_keur, 0.5)


@needs_voi
def test_first_measurements_file_follows_the_rule():
    """The list on disk is what the rule gives from the value-of-information table on disk."""
    import first_measurements as F
    f = pd.read_csv(OUT / "model4_first_measurements.csv")
    d = F.first_measurements()
    assert list(f.measurement) == list(d.measurement) and list(f.target) == list(d.target)
    assert (f.gain > f.noise_floor).all()
    assert (f.share_of_resolvable >= F.MATERIAL_SHARE).all()
    assert list(f["rank"]) == list(range(1, len(f) + 1))
    assert f.measurement.is_unique
    clear = f[~f.marginal.astype(bool)]
    order = [t for t, *_ in F.TARGETS]
    assert list(clear.target.map(order.index)) == sorted(clear.target.map(order.index))


def test_ledger_piston_conserves_charge():
    """Piston fill: nothing leaves until the capacity is full, then every further equivalent leaves; what
    has left never comes back; a soil that is acidified again exports nothing."""
    import ledger_check as L
    years = np.arange(0, 31)
    net = np.vstack([100.0 * years, 10.0 * years, 100.0 * years - 3.0 * years ** 2])     # eq/ha, cumulative
    cap = np.array([1200.0, 1200.0, 5000.0])
    out = L.piston(net, cap)
    assert np.all(np.diff(out, axis=1) >= -1e-9)
    assert np.all(out[0][net[0] <= cap[0]] == 0.0)
    assert np.isclose(out[0, -1], net[0, -1] - cap[0])            # 3000 added, 1200 held, 1800 exported
    assert np.all(out[1] == 0.0)                                  # 300 added against 1200 of capacity
    assert np.all(out[2] == 0.0)                                  # peaks at 833, far below 5000
