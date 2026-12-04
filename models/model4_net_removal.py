"""Model 4: net removal per hectare under protocol Equation 4, its uncertainty, what drives it, and the
value of information (VOI) of the first field measurements.

Two readings are carried side by side (REVIEW.md C1; DECISIONS D20). Neither is creditable removal:

  20 cm reading  "protocol arithmetic at a 20 cm near-field zone". The protocol counts removal when base cations
                 leave the near-field zone (NFZ), which it recommends to be 20 cm deep where there is no tillage.
                 NetSorption is then what the top 20 cm holds; cations held between 20 and 60 cm have left the NFZ.
  60 cm reading  "alkalinity past 60 cm". What the column model says has left the whole 0-60 cm profile.

For each Monte Carlo draw of the priors (config.yaml), year by year (1-30):
  W        weathering = cumulative cation release (Model 2 emulator: release fraction x cations applied)
  past20   charge that has crossed 20 cm = W - NetSorption(0-20 cm) - pore water of 0-20 cm (Model 2, by balance)
  past60   charge that has crossed 60 cm (Model 2 alkalinity export, rock plots minus control plots)
  keep     1 - grazing export fraction - new carbonate fraction. Biomass and carbonate take their share of the
           released cations from every pool in proportion (A38, revised): the pool that leaves is multiplied by
           keep. The first report subtracted both, in full, from the pool that leaves (the additive rule); that
           form is kept as a labelled sensitivity (stored_additive, stored_nfz_additive).
  NonCarb  non-carbonic acid neutralisation, by accounting variant:
             A_net      Method A, rock-plot minus control-plot anion flux (Model 2: the rock adds no anions): zero
             A_absolute Method A read literally: all anion charge leaving the NFZ, sea salt included (question 11)
             B_*        Method B factor from topsoil pH at the start and end of each year (D13), applied to the
                        pool that leaves after the other deductions (net) or to gross weathering (gross,
                        question 12), with in-situ or lab pH (question 10)
             C          Method C: all fertiliser N nitrified, 1-2 H+ per N, all charged to the rock
             column_hco3  no formula: only the bicarbonate that the column itself carries across the depth counts
                        (Model 2 records cations and bicarbonate separately; the rest of the cation flux replaces
                        acidity that the control plot would have leached). Not a protocol method: the model's own
                        estimate of the carbonic part, shown beside Methods A and B.
  stored_nfz = max(0, past20 x keep - NonCarb) x eta_RiverOcean (Model 3) x 44.01 g CO2 per eq     [20 cm reading]
  stored     = max(0, past60 x keep - NonCarb) x eta x 44.01 g CO2 per eq                          [60 cm reading]
  physical   = past60 x eta, no deduction (what the column says leaves the profile)
  E          emissions: haulage, spreading, quarry fines allocation (once) and monitoring (per year)
  net_nfz, net = stored_nfz - E, stored - E
  cert_nfz   = max(0, stored_nfz - 0.5244 x SE) - E: the balance once the protocol's P30 of the measured
               distribution is applied and floored at zero (no negative issuance); SE from Model 1 for a soil
               mass balance with 30 samples of the 0-20 cm layer (sampling to the bottom of the NFZ) (D12)
  cert, cert_floor   the same for the 60 cm reading with the 0-10 cm sampling error of the first report
                     (cert is not floored, as in the first report; cert_floor is)

All percentiles are PLANNING percentiles of prior uncertainty (D12), not protocol percentiles of measured
removal. PLANNING MODEL ONLY: no rock has been spread and nothing here is measured or creditable removal.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from carbonate import insitu_ph_from_lab, lab_ph_from_insitu, method_b_factor
from common import OUT, PRIVATE, load_config, prior_ppf, savefig, style, update_results, load_results, LINESTYLES, MARKERS
import model2_cation_fate as m2

QUICK = os.environ.get("ERW_QUICK") == "1"
T_PER_EQ = 44.0095e-6          # t CO2 per eq of base-cation charge carried as bicarbonate
Z_P30 = 0.5244
YEARS_OUT = [1, 3, 5, 10, 20, 30]
PCTS = [10, 30, 40, 50, 90]
NY = m2.N_YEARS
INPUTS = ["cec7_cmolc_kg", "base_saturation", "soil_ph_lab", "bulk_density_g_cm3", "theta_fc", "rainfall_mm", "aet_mm",
          "runoff_frac", "sub_sum_bases_cmolc_kg", "sub_cec_ph_slope", "diss_rate_per_yr", "diss_ph_order", "fs_potential_rel",
          "n_leach_frac", "h_per_n", "biomass_export_frac", "new_carbonate_frac", "method_b_logk", "soil_cv",
          "haul_km", "road_ef_kg_tkm", "spread_diesel_l_t", "feedstock_embodied_kg_t", "monitoring_t_ha_yr", "eta_total"]
ACCOUNTING = ["A_net", "A_absolute", "B_insitu_net", "B_insitu_gross", "B_lab_net", "B_lab_gross", "C", "column_hco3"]
HEADLINE = "B_insitu_net"      # non-carbonic reading used for the headline of the 20 cm reading (REVIEW.md M2)
ACC_LABEL = {"A_net": "no deduction (Method A, rock minus control)", "A_absolute": "Method A, all anions",
             "B_insitu_net": "Method B, in-situ pH, on the net flux", "B_insitu_gross": "Method B, in-situ pH, on gross weathering",
             "B_lab_net": "Method B, slurry pH, on the net flux", "B_lab_gross": "Method B, slurry pH, on gross weathering",
             "C": "Method C, fertiliser nitrogen", "column_hco3": "bicarbonate carried in the column"}
LABELS = {
    "cec7_cmolc_kg": "Topsoil CEC at pH 7", "base_saturation": "Topsoil base saturation", "soil_ph_lab": "Topsoil pH (lab)",
    "bulk_density_g_cm3": "Topsoil bulk density", "theta_fc": "Soil water content", "rainfall_mm": "Rainfall",
    "aet_mm": "Evapotranspiration", "runoff_frac": "Surface runoff", "sub_sum_bases_cmolc_kg": "Subsoil exchangeable bases",
    "sub_cec_ph_slope": "Subsoil variable charge", "diss_rate_per_yr": "Rock dissolution rate", "diss_ph_order": "pH order of dissolution",
    "fs_potential_rel": "Rock cation content", "n_leach_frac": "Nitrate leaching share", "h_per_n": "Acid per unit N (Method C)",
    "biomass_export_frac": "Grazing removal", "new_carbonate_frac": "New carbonate", "method_b_logk": "Method B constant",
    "soil_cv": "Soil heterogeneity (CV)", "haul_km": "Haul distance", "road_ef_kg_tkm": "Road emission factor",
    "spread_diesel_l_t": "Spreading diesel", "feedstock_embodied_kg_t": "Quarry fines allocation", "monitoring_t_ha_yr": "Monitoring emissions",
    "eta_total": "River and ocean retention",
}


# ---------------------------------------------------------------------------------------
# inputs
# ---------------------------------------------------------------------------------------
def eta_samples():
    path = OUT / "model3_eta_samples.csv"
    return np.sort(pd.read_csv(path).eta_total.values) if path.exists() else np.array([0.80, 0.83, 0.86])


def ppf(cfg, name, u, eta=None):
    if name == "eta_total":
        e = eta_samples() if eta is None else eta
        return np.quantile(e, np.clip(u, 0, 1))
    return prior_ppf(cfg["priors"][name], u)


def inputs_from_unit(cfg, U, eta=None):
    return {k: ppf(cfg, k, U[:, j], eta) for j, k in enumerate(INPUTS)}


def draw_inputs(cfg, n, rng):
    return inputs_from_unit(cfg, rng.random((n, len(INPUTS))))


def central_inputs(cfg):
    return inputs_from_unit(cfg, np.full((1, len(INPUTS)), 0.5))


# ---------------------------------------------------------------------------------------
# measurement term from Model 1 (private sweep): SE of the dissolved fraction
# ---------------------------------------------------------------------------------------
class SETable:
    """Robust standard error of tau-hat ((P95 - P5) / 3.29) for 30 samples per treatment and central
    post-application noise, for a 0-10 cm or a 0-20 cm sample layer; interpolated over rate, soil CV and true tau."""

    def __init__(self):
        from scipy.interpolate import RegularGridInterpolator
        path = PRIVATE / "model1_sweep_full.csv"
        self.ok = path.exists()
        self.f = {}
        if not self.ok:
            return
        d = pd.read_csv(path)
        d = d[(d.post_add == 1.0) & (d.n == 30)].copy()
        d["se"] = ((d.tau_hat_p95 - d.tau_hat_p05) / 3.29).clip(lower=1e-4)
        for (parent, depth), h in d.groupby(["parent", "depth_m"]):
            rates, cvs, taus = sorted(h.rate_t_ha.unique()), sorted(h.cv.unique()), sorted(h.tau.unique())
            grid = h.set_index(["rate_t_ha", "cv", "tau"]).se
            vals = np.array([[[np.log(grid.loc[(r, c, t)]) for t in taus] for c in cvs] for r in rates])
            self.f[(parent, round(float(depth), 2))] = (RegularGridInterpolator((rates, cvs, taus), vals), (min(rates), max(rates)),
                                                        (min(cvs), max(cvs)))

    def __call__(self, parent, rate, cv, tau, depth=0.1):
        if not self.ok:
            return np.full(np.broadcast(cv, tau).shape, 0.3)
        f, (r0, r1), (c0, c1) = self.f[(parent, round(float(depth), 2))]
        cv, tau = np.broadcast_arrays(np.asarray(cv, float), np.asarray(tau, float))
        pts = np.column_stack([np.full(cv.size, np.clip(rate, r0, r1)), np.clip(cv.ravel(), c0, c1), np.clip(tau.ravel(), 0, 1)])
        return np.exp(f(pts)).reshape(cv.shape)


# ---------------------------------------------------------------------------------------
# forward model
# ---------------------------------------------------------------------------------------
def method_b_series(inp, em, lab=False):
    """Method B efficiency factor for each year: mean of the factor at the topsoil pH at the start and at the
    end of the year (D13), 4,000 ppm, in-situ pH or (lab=True) the pH a slurry would read."""
    ph0 = insitu_ph_from_lab(inp["soil_ph_lab"], 4000.0)
    ins = ph0[:, None] + em["dph_top"]
    prev = np.concatenate([ph0[:, None], ins[:, :-1]], axis=1)
    if lab:
        ins, prev = lab_ph_from_insitu(ins, 4000.0), lab_ph_from_insitu(prev, 4000.0)
    lk = inp["method_b_logk"][:, None]
    return (method_b_factor(prev, 4000.0, lk) + method_b_factor(ins, 4000.0, lk)) / 2


def noncarbonic(accounting, pool, W, inp, em, n_kg, anion_flux):
    """Cumulative non-carbonic acid neutralisation (eq/ha) under one accounting reading. `pool` is the charge the
    'net' readings of Method B are applied to; `W` is gross weathering, used by the 'gross' readings."""
    n = W.shape[0]
    years = np.arange(1, NY + 1)
    if accounting == "A_net":
        return np.zeros_like(W)
    if accounting == "A_absolute":
        return anion_flux * years[None, :] * np.ones((n, 1))
    if accounting.startswith("B_"):
        f = method_b_series(inp, em, lab="_lab" in accounting)
        base = pool if accounting.endswith("_net") else W
        inc = np.diff(np.concatenate([np.zeros((n, 1)), base], axis=1), axis=1)
        return np.cumsum((1 - f) * np.maximum(inc, 0), axis=1)
    if accounting == "C":
        return (n_kg * 1000.0 / 14.007 * inp["h_per_n"])[:, None] * years[None, :]
    raise ValueError(accounting)


def forward(inp, emu, eq_kg, se_tab, rate=40.0, n_kg=50.0, accounting="A_net", parent="basaltic", anion_flux=6000.0):
    n = len(inp["cec7_cmolc_kg"])
    rain = inp["rainfall_mm"]
    drain = np.clip(rain - inp["aet_mm"] - inp["runoff_frac"] * rain, 390.0, 1940.0)
    em = emu.predict(dict(cec7=inp["cec7_cmolc_kg"], bs=inp["base_saturation"], ph_lab=inp["soil_ph_lab"],
                          rho_b=inp["bulk_density_g_cm3"], theta=inp["theta_fc"], drain_mm=drain, k_per_yr=inp["diss_rate_per_yr"],
                          ph_order=inp["diss_ph_order"], n_leach_frac=inp["n_leach_frac"], n_kg_ha=np.full(n, n_kg),
                          rate_t_ha=np.full(n, rate), sub_sb=inp["sub_sum_bases_cmolc_kg"], sub_slope=inp["sub_cec_ph_slope"]))
    applied = rate * 1000.0 * eq_kg * inp["fs_potential_rel"]                    # eq/ha of base cations applied
    tau = np.maximum.accumulate(em["release_frac"], axis=1)
    W = tau * applied[:, None]
    NS = np.minimum(em["sorb_share"], 1.0) * W                                   # NetSorption over 0-60 cm
    alk60 = np.clip(em["export_share"], 0, 1) * W                                # alkalinity past 60 cm, rock minus control
    # Charge that has crossed 20 cm. It is a cumulative amount: in the direct column runs it falls from one year to
    # the next in 2 of 300 runs and by no more than 0.001% of the release, so the emulated amount is not allowed to
    # fall either. It cannot exceed what has dissolved. (The amount past 60 cm does dip in the direct runs, by up to
    # 0.08% of the release, so it is left as emulated.)
    past20 = np.minimum(np.maximum.accumulate(np.clip(em["nfz_share"], 0, 1) * W, axis=1), W)
    # What is counted at 60 cm is capped at the cation charge that crossed 20 cm. In some direct runs (heavy fertiliser,
    # little rock) the alkalinity past 60 cm is larger: the control column turns acid at 60 cm and the rock column later,
    # so the difference holds acid that was not exported. The protocol notes that and does not credit it (D22).
    past60 = np.minimum(alk60, past20)
    # the part of each that the column carries as bicarbonate (cumulative past 20 cm never falls in the direct runs)
    hco3_20 = np.minimum(np.maximum.accumulate(np.clip(em["nfz_hco3_share"], 0, 1) * W, axis=1), past20)
    hco3_60 = np.minimum(np.clip(em["export_hco3_share"], 0, 1) * W, past60)
    bio_f, carb_f = inp["biomass_export_frac"][:, None], inp["new_carbonate_frac"][:, None]
    keep = np.clip(1.0 - bio_f - carb_f, 0.0, 1.0)
    bio, carb = bio_f * W, carb_f * W
    nc = lambda pool: noncarbonic(accounting, pool, W, inp, em, n_kg, anion_flux)   # noqa: E731

    def after(pool):
        return np.maximum(pool - nc(pool), 0.0)
    if accounting == "column_hco3":
        left20, left60 = hco3_20 * keep, hco3_60 * keep
        left20_add, left60_add = np.maximum(hco3_20 - bio - carb, 0.0), np.maximum(hco3_60 - bio - carb, 0.0)
    else:
        left20, left60 = after(past20 * keep), after(past60 * keep)              # proportional rule (A38, revised)
        left20_add = after(np.maximum(past20 - bio - carb, 0.0))                 # additive sensitivity, 20 cm
        left60_add = after(np.maximum(W - NS - bio - carb, 0.0))                 # the first report's rule (0-60 cm)
    eta = inp["eta_total"][:, None]
    k = eta * T_PER_EQ
    stored_nfz, stored, physical = left20 * k, left60 * k, alk60 * k                # physical: all alkalinity past 60 cm
    ones = np.ones((1, NY))
    years = np.arange(1, NY + 1)
    e_haulage = (rate * inp["haul_km"] * inp["road_ef_kg_tkm"] / 1000.0)[:, None] * ones            # one-off, t CO2e/ha
    e_spreading = (rate * inp["spread_diesel_l_t"] * 2.68 / 1000.0)[:, None] * ones                 # one-off
    e_feedstock = (rate * inp["feedstock_embodied_kg_t"] / 1000.0)[:, None] * ones                  # one-off
    e_monitoring = inp["monitoring_t_ha_yr"][:, None] * years[None, :]                              # accrues each year
    E = e_haulage + e_spreading + e_feedstock + e_monitoring
    cv = np.repeat(inp["soil_cv"][:, None], NY, axis=1)
    # The penalty uses the standard error of the weathering term alone. It is not scaled down by the Method B
    # factor (which overstates it) and leaves out the error of the sorption term (which understates it).
    se_stored = se_tab(parent, rate, cv, tau) * applied[:, None] * k                     # 0-10 cm sample layer
    se_stored_nfz = se_tab(parent, rate, cv, tau, depth=0.2) * applied[:, None] * k      # 0-20 cm: the whole NFZ

    def frac(x):
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(W > 1, np.clip(x / np.maximum(W, 1), 0, 1), 0.0)
    ph0 = insitu_ph_from_lab(inp["soil_ph_lab"], 4000.0)[:, None]
    return dict(W_t=W * T_PER_EQ, potential_t=applied * T_PER_EQ, tau=tau, emissions=E,
                # 20 cm reading: protocol arithmetic at a 20 cm near-field zone
                nfz_share=frac(past20), nfz_hco3_share=frac(hco3_20), exp_hco3_share=frac(hco3_60), stored_nfz=stored_nfz, net_nfz=stored_nfz - E, se_stored_nfz=se_stored_nfz,
                cert_nfz=np.maximum(stored_nfz - Z_P30 * se_stored_nfz, 0.0) - E, credit_frac_nfz=frac(left20),
                # 60 cm reading: alkalinity past 60 cm
                exp_share=frac(past60), stored=stored, net=stored - E, se_stored=se_stored,
                cert=stored - Z_P30 * se_stored - E, cert_floor=np.maximum(stored - Z_P30 * se_stored, 0.0) - E,
                credit_frac=frac(left60), physical=physical, physical_net=physical - E,
                # sensitivity: biomass and carbonate subtracted in full from the pool that leaves
                stored_nfz_additive=left20_add * k, credit_frac_nfz_additive=frac(left20_add),
                stored_additive=left60_add * k, credit_frac_additive=frac(left60_add),
                ns_share=np.where(W > 1, NS / np.maximum(W, 1), 0.0), keep=keep * ones,
                method_b_insitu=method_b_series(inp, em), method_b_lab=method_b_series(inp, em, lab=True),
                ph_lab_treated=lab_ph_from_insitu(ph0 + em["dph_top"], 4000.0),
                ph_lab_control=lab_ph_from_insitu(ph0 + em["dph_ctrl"], 4000.0),
                e_haulage=e_haulage, e_spreading=e_spreading, e_feedstock=e_feedstock, e_monitoring=e_monitoring)


def pct_table(out, keys, label):
    rows = []
    for k in keys:
        for y in YEARS_OUT:
            v = out[k][:, y - 1]
            rows.append(dict(case=label, metric=k, year=y, mean=float(np.mean(v)),
                             **{f"P{p}": float(np.percentile(v, p)) for p in PCTS}, share_positive=float(np.mean(v > 0))))
    return rows


# ---------------------------------------------------------------------------------------
# sensitivity and value of information
# ---------------------------------------------------------------------------------------
def sobol_indices(cfg, emu, eq_kg, se_tab, n_base, year=30, key="cert", **kw):
    from SALib.analyze import sobol as sobol_an
    from SALib.sample import sobol as sobol_sa
    from common import salib_problem
    prob = salib_problem(INPUTS)
    U = sobol_sa.sample(prob, n_base, calc_second_order=False, seed=7)
    inp = inputs_from_unit(cfg, U)
    y = forward(inp, emu, eq_kg, se_tab, **kw)[key][:, year - 1]
    s = sobol_an.analyze(prob, y, calc_second_order=False, seed=7)
    return pd.DataFrame(dict(input=INPUTS, label=[LABELS[k] for k in INPUTS], S1=s["S1"], S1_conf=s["S1_conf"], ST=s["ST"],
                             ST_conf=s["ST_conf"])).sort_values("ST", ascending=False)


def tornado(cfg, emu, eq_kg, se_tab, year=30, key="cert", **kw):
    base_u = np.full((1, len(INPUTS)), 0.5)
    y0 = forward(inputs_from_unit(cfg, base_u), emu, eq_kg, se_tab, **kw)[key][0, year - 1]
    rows = []
    for j, k in enumerate(INPUTS):
        vals = []
        for q in (0.1, 0.9):
            u = base_u.copy(); u[0, j] = q
            vals.append(forward(inputs_from_unit(cfg, u), emu, eq_kg, se_tab, **kw)[key][0, year - 1])
        rows.append(dict(input=k, label=LABELS[k], low=vals[0] - y0, high=vals[1] - y0, swing=abs(vals[1] - vals[0])))
    return pd.DataFrame(rows).sort_values("swing", ascending=False), y0


def measurement_menu(cfg):
    """First field measurements, the priors each one informs, and indicative costs (A28)."""
    c = {k: (v[0] + v[1]) / 2 for k, v in cfg["costs_eur"].items()}
    return [
        ("Topsoil CEC, base saturation and pH (24 composite samples)", ["cec7_cmolc_kg", "base_saturation", "soil_ph_lab"], 24 * (c["soil_cec_bs"] + c["soil_ph"])),
        ("Subsoil 20-60 cm CEC and bases (8 profiles x 2 depths)", ["sub_sum_bases_cmolc_kg", "sub_cec_ph_slope"], 16 * c["soil_cec_bs"]),
        ("Rock dissolution: batch reactor series", ["diss_rate_per_yr"], c["batch_reactor_series"]),
        ("Rock in soil columns (rate and pH feedback)", ["diss_rate_per_yr", "diss_ph_order"], c["soil_column_series"]),
        ("Lysimeters: drainage and nitrate (32, one year)", ["n_leach_frac", "rainfall_mm", "aet_mm", "runoff_frac"], 32 * (c["lysimeter_installed"] + 12 * c["water_sample_alk_cations"])),
        ("Feedstock replicate analyses and XRD (3 each)", ["fs_potential_rel"], 3 * (c["feedstock_xrd_quant"] + c["feedstock_trace_icpms"])),
        ("Soil heterogeneity pilot (30 cores, tracers)", ["soil_cv"], 30 * c["soil_total_digest_icp"]),
        ("Grazing offtake from farm records", ["biomass_export_frac"], 250.0),
        ("Bulk density and field water content (20 rings)", ["bulk_density_g_cm3", "theta_fc"], 20 * 15.0),
        ("Monitoring logistics log (first year: trips, distances, sample shipping)", ["monitoring_t_ha_yr"], 200.0),
    ]


def _voi_from_labels(y, lab, p30):
    cond = [(np.sum(lab == b), np.percentile(y[lab == b], 30)) for b in np.unique(lab) if np.sum(lab == b) >= 20]
    return sum(w * v for w, v in cond) / sum(w for w, _ in cond) - p30


def _labels(X, n_bins, seed):
    from scipy.cluster.vq import kmeans2
    X = (X - X.mean(0)) / np.where(X.std(0) > 0, X.std(0), 1)
    if X.shape[1] == 1:
        edges = np.quantile(X[:, 0], np.linspace(0, 1, n_bins + 1))
        return np.clip(np.searchsorted(edges, X[:, 0], side="right") - 1, 0, n_bins - 1)
    _, lab = kmeans2(X, 2 * n_bins, seed=seed, minit="++")
    return lab


def voi(cfg, inp, out_key_values, n_bins=10, seed=5, n_dummy=20):
    """VOI_i = E[P30(Y | theta_i)] - P30(Y) (D12): bins of the informed inputs (quantile bins for one
    input, k-means clusters for several), P30 within each bin, averaged over bins. The same estimator
    applied to random dummy inputs (n_dummy draws, one and several dimensions) gives a noise floor: a
    measurement whose VOI is not above the floor for its dimensionality is indistinguishable from
    learning nothing (D18). A P30 is not an expectation, so this quantity can also be negative: resolving
    an input can lower the expected P30 when the prior P30 was favourable with respect to it."""
    y = out_key_values
    p30 = np.percentile(y, 30)
    rng = np.random.default_rng(seed + 100)
    floors = {}
    for dim in (1, 2, 3, 4):
        floors[dim] = max(_voi_from_labels(y, _labels(rng.random((len(y), dim)), n_bins, seed + j), p30) for j in range(n_dummy))
    rows = []
    for name, keys, cost in measurement_menu(cfg):
        X = np.column_stack([inp[k] for k in keys])
        v = _voi_from_labels(y, _labels(X, n_bins, seed), p30)
        fl = floors[min(len(keys), 4)]
        rows.append(dict(measurement=name, informs=", ".join(LABELS[k] for k in keys), cost_eur=round(cost, -1),
                         voi_t_ha=v, noise_floor_t_ha=fl, above_floor=bool(v > fl)))
    d = pd.DataFrame(rows)
    area = cfg["design"]["area_ha"]
    price = sum(cfg["costs_eur"]["carbon_price_eur_t"]) / 2
    d["voi_eur_trial"] = d.voi_t_ha * area * price
    d["voi_per_eur"] = d.voi_eur_trial / d.cost_eur
    return d.sort_values(["above_floor", "voi_per_eur"], ascending=[False, False])


# ---------------------------------------------------------------------------------------
def figures(summary, sob, tor, voi_cert, voi_net, fans):
    import matplotlib.pyplot as plt
    style()
    yrs = np.arange(1, NY + 1)
    # fan chart: net removal under the two readings (40 t/ha) and the 20 cm reading at 100 t/ha
    fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.3), sharey=True)
    for ax, (v, title) in zip(axes, [(fans["nfz40"], "40 t/ha: protocol arithmetic at a 20 cm\nnear-field zone (Method B, in-situ pH)"),
                                     (fans["past60_40"], "40 t/ha: alkalinity past 60 cm"),
                                     (fans["nfz100"], "100 t/ha: protocol arithmetic at a 20 cm\nnear-field zone (Method B, in-situ pH)")]):
        ax.fill_between(yrs, np.percentile(v, 10, axis=0), np.percentile(v, 90, axis=0), color="0.85", label="planning P10-P90")
        ax.plot(yrs, np.percentile(v, 50, axis=0), "-", color="black", label="planning P50")
        ax.plot(yrs, np.percentile(v, 30, axis=0), "--", color="black", label="planning P30")
        ax.axhline(0, color="0.5", lw=0.8)
        ax.set_title(title, fontsize=8); ax.set_xlabel("Years after spreading")
    axes[0].set_ylabel("Net of emissions, t CO2e per ha (cumulative)"); axes[0].legend(fontsize=7, loc="lower left")
    fig.suptitle("Model 4: net removal under two readings (planning model; pasture, 50 kg N/ha, basaltic soil)", fontsize=9)
    fig.tight_layout()
    savefig(fig, "fig_m4_fan.png")
    # share of weathered cations that counts, by accounting variant, for both readings (P50)
    fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.6))
    for ax, (metric, title) in zip(axes, [("credit_frac_nfz", "20 cm reading: share leaving the near-field zone that counts"),
                                          ("credit_frac", "60 cm reading: share leaving the profile that counts")]):
        h_all = summary[(summary.metric == metric) & summary.case.str.startswith("40t_N50_") & ~summary.case.str.endswith("_trachytic")]
        for k, (case, h) in enumerate(h_all.groupby("case", sort=False)):
            ax.plot(h.year, h.P50, LINESTYLES[k % 4], marker=MARKERS[k % 6], color="black" if k < 4 else "0.5", ms=3,
                    label=ACC_LABEL[case.replace("40t_N50_", "")])
        ax.set_xscale("log"); ax.set_xticks(YEARS_OUT); ax.set_xticklabels(YEARS_OUT)
        ax.set_xlabel("Years after spreading"); ax.set_title(title, fontsize=8)
    axes[0].set_ylabel("Share of weathered cations (planning P50)"); axes[1].legend(fontsize=6)
    fig.suptitle("Model 4: what is left after Andosol losses, by reading of the acid correction (40 t/ha)", fontsize=9)
    fig.tight_layout()
    savefig(fig, "fig_m4_creditable_fraction.png")
    # Sobol and tornado for the 20 cm reading
    fig, axes = plt.subplots(1, 2, figsize=(9.0, 4.0))
    top = sob.head(12).iloc[::-1]
    axes[0].barh(top.label, top.ST, color="0.6", label="total"); axes[0].barh(top.label, top.S1, color="black", height=0.4, label="first order")
    axes[0].set_xlabel("Sobol index"); axes[0].legend(fontsize=7); axes[0].set_title("Sobol indices, year 30", fontsize=8)
    t = tor.head(12).iloc[::-1]
    axes[1].barh(t.label, t.low, color="0.7", label="input at P10"); axes[1].barh(t.label, t.high, color="black", label="input at P90")
    axes[1].axvline(0, color="0.4", lw=0.8); axes[1].set_xlabel("Change in t CO2e/ha"); axes[1].legend(fontsize=7)
    axes[1].set_title("Tornado, year 30", fontsize=8)
    fig.suptitle("Model 4: what drives net removal at year 30 under the 20 cm reading (40 t/ha, Method B, in-situ pH)", fontsize=9)
    fig.tight_layout()
    savefig(fig, "fig_m4_sensitivity.png")
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 3.6), sharey=True)
    order = list(voi_net.sort_values("voi_t_ha").measurement)
    for ax, (vt, title) in zip(axes, [(voi_net, "Net removal, 20 cm reading, year 30"),
                                      (voi_cert, "The same after the measurement penalty, floored at zero")]):
        v = vt.set_index("measurement").loc[order]
        ax.barh([m[:46] for m in order], v.voi_t_ha, color=["0.2" if a else "0.75" for a in v.above_floor], edgecolor="0.0", lw=0.4)
        for j, fl in enumerate(v.noise_floor_t_ha):
            ax.plot([fl, fl], [j - 0.4, j + 0.4], color="0.0", ls=":", lw=1.0)
        ax.set_xlabel("Gain in expected planning P30, t CO2e/ha"); ax.set_title(title, fontsize=8)
    fig.suptitle("Model 4: value of information (dark: above the noise floor, dotted)", fontsize=9)
    fig.tight_layout()
    savefig(fig, "fig_m4_voi.png")


def emulator_spot_check(cfg, emu, n=8, seed=5, rate=40.0, n_kg=50.0):
    """Emulator against direct paired PHREEQC runs at random Monte Carlo draws (pasture, 4,000 ppm)."""
    rng = np.random.default_rng(seed)
    inp = draw_inputs(cfg, n, rng)
    base = m2.central_params(cfg)
    rows = []
    for i in range(n):
        rain = float(inp["rainfall_mm"][i])
        drain = float(np.clip(rain - inp["aet_mm"][i] - inp["runoff_frac"][i] * rain, 390.0, 1940.0))
        v = dict(cec7=inp["cec7_cmolc_kg"][i], bs=inp["base_saturation"][i], ph_lab=inp["soil_ph_lab"][i],
                 rho_b=inp["bulk_density_g_cm3"][i], theta=inp["theta_fc"][i], drain_mm=drain, k_per_yr=inp["diss_rate_per_yr"][i],
                 ph_order=inp["diss_ph_order"][i], n_leach_frac=inp["n_leach_frac"][i], n_kg_ha=n_kg, rate_t_ha=rate,
                 sub_sb=inp["sub_sum_bases_cmolc_kg"][i], sub_slope=inp["sub_cec_ph_slope"][i])
        v = {k: float(x) for k, x in v.items()}
        p = {**base, "theta": v["theta"], "drain_mm": drain, "rain_mm": (drain + m2.AET_MM) / (1 - m2.RUNOFF),
             "k_per_yr": v["k_per_yr"], "ph_order": v["ph_order"], "n_leach_frac": v["n_leach_frac"], "n_kg_ha": n_kg,
             "rate_t_ha": rate, "top": dict(cec7=v["cec7"], bs=v["bs"], ph_lab=v["ph_lab"], rho_b=v["rho_b"]),
             "sub": dict(sb=v["sub_sb"], slope=v["sub_slope"], ph_lab=base["sub"]["ph_lab"], rho_b=base["sub"]["rho_b"])}
        d = m2.with_shares(m2.paired_run(p)).set_index("year")
        em = emu.predict({k: np.array([x]) for k, x in v.items()})
        for y in (10, 30):
            row = dict(draw=i, year=y)
            for o in ("release_frac", "sorb_share", "export_share", "nfz_share", "nfz_hco3_share", "export_hco3_share"):
                row[f"{o}_phreeqc"] = float(d[o][y]); row[f"{o}_emulator"] = float(em[o][0, y - 1])
            rows.append(row)
    return pd.DataFrame(rows)


def direct_check(cfg, emu, eq_kg, se_tab, spot, n, seed, rate, anion_flux, n_kg=50.0):
    """Stored and net removal under the 20 cm reading at the spot-check draws, once with the shares of the direct
    PHREEQC runs and once as Model 4 computes them from the emulator (same draws, same emissions). The check that
    matters at 100 t/ha, where the share past 20 cm is steep and heavy-tailed."""
    inp = draw_inputs(cfg, n, np.random.default_rng(seed))                 # the draws of emulator_spot_check
    o = {acc: forward(inp, emu, eq_kg, se_tab, rate=rate, n_kg=n_kg, accounting=acc, anion_flux=anion_flux) for acc in ("A_net", "column_hco3")}
    q = lambda z: [round(float(x), 3) for x in np.percentile(z, [30, 50, 90])]     # noqa: E731
    res = dict(n=int(n))
    for y in (10, 30):
        h, yi = spot[spot.year == y], y - 1
        k = o["A_net"]["potential_t"] * inp["eta_total"] * o["A_net"]["keep"][:, yi]
        E = o["A_net"]["emissions"][:, yi]
        direct = {"A_net": h.nfz_share_phreeqc.values * h.release_frac_phreeqc.values * k,
                  "column_hco3": h.nfz_hco3_share_phreeqc.values * h.release_frac_phreeqc.values * k}
        r = dict(nfz_share_p30_p50_p90_phreeqc=[round(float(x), 4) for x in np.percentile(h.nfz_share_phreeqc, [30, 50, 90])],
                 nfz_share_p30_p50_p90_emulator=[round(float(x), 4) for x in np.percentile(o["A_net"]["nfz_share"][:, yi], [30, 50, 90])],
                 release_frac_abs_err_max=round(float((h.release_frac_emulator - h.release_frac_phreeqc).abs().max()), 3))
        for acc in direct:
            st_e = o[acc]["stored_nfz"][:, yi]
            r[acc] = dict(stored_p30_p50_p90_phreeqc=q(direct[acc]), stored_p30_p50_p90_emulator=q(st_e),
                          net_p30_p50_p90_phreeqc=q(direct[acc] - E), net_p30_p50_p90_emulator=q(st_e - E),
                          net_positive_phreeqc=int((direct[acc] - E > 0).sum()), net_positive_emulator=int((st_e - E > 0).sum()))
        d60 = np.minimum(h.export_share_phreeqc.values, h.nfz_share_phreeqc.values) * h.release_frac_phreeqc.values * k   # 60 cm reading, capped (D22)
        e60 = o["A_net"]["stored"][:, yi]
        r["p60_A_net"] = dict(stored_p30_p50_p90_phreeqc=q(d60), stored_p30_p50_p90_emulator=q(e60),
                              stored_mean_phreeqc_emulator=[round(float(d60.mean()), 3), round(float(e60.mean()), 3)],
                              net_p30_p50_p90_phreeqc=q(d60 - E), net_p30_p50_p90_emulator=q(e60 - E),
                              net_positive_phreeqc=int((d60 - E > 0).sum()), net_positive_emulator=int((e60 - E > 0).sum()))
        res[f"y{y}"] = r
    return res


def main():
    cfg = load_config()
    rng = np.random.default_rng(cfg["meta"]["seed"] + 4)
    n = 2000 if QUICK else cfg["meta"]["n_mc"]
    emu = m2.load_emulator()
    _, eq_kg = m2.rock_moles_per_kg()
    se_tab = SETable()
    res2 = load_results().get("model2", {})
    anion_flux = float(res2.get("marine_anion_flux_eq_ha_yr_control", 6000.0))
    inp = draw_inputs(cfg, n, rng)
    rows, outs = [], {}
    keys = ["W_t", "tau", "nfz_share", "exp_share", "nfz_hco3_share", "exp_hco3_share", "ns_share", "keep", "method_b_insitu",
            "method_b_lab", "ph_lab_treated", "ph_lab_control", "credit_frac_nfz", "credit_frac", "credit_frac_nfz_additive",
            "credit_frac_additive", "stored_nfz", "stored", "stored_nfz_additive", "stored_additive", "physical", "emissions",
            "net_nfz", "net", "physical_net", "cert_nfz", "cert", "cert_floor", "se_stored_nfz", "se_stored",
            "e_haulage", "e_spreading", "e_feedstock", "e_monitoring"]
    three = ["A_net", HEADLINE, "column_hco3"]
    for rate in cfg["design"]["rates_t_ha"]:
        for n_kg in cfg["scenarios"]["n_kg_ha_yr"]:
            accs = ACCOUNTING if (rate == 40 and n_kg == 50) else three
            for acc in accs:
                for parent in (["basaltic", "trachytic"] if acc in ("A_net", HEADLINE) else ["basaltic"]):
                    out = forward(inp, emu, eq_kg, se_tab, rate=rate, n_kg=n_kg, accounting=acc, parent=parent, anion_flux=anion_flux)
                    label = f"{rate:g}t_N{n_kg:g}_{acc}" + ("" if parent == "basaltic" else "_trachytic")
                    rows += pct_table(out, keys, label)
                    if n_kg == 50 and parent == "basaltic" and acc in three:
                        outs[(rate, acc)] = out
    summary = pd.DataFrame(rows)
    summary.to_csv(OUT / "model4_summary.csv", index=False)
    # direct PHREEQC runs at random Monte Carlo draws against the emulator, at the two rates that matter
    checks = {40: (3 if QUICK else 20, 5), 100: (3 if QUICK else 40, 7)}                 # rate: (draws, seed)
    spots = {r: emulator_spot_check(cfg, emu, n=nn, seed=sd, rate=float(r)).assign(rate_t_ha=float(r)) for r, (nn, sd) in checks.items()}
    spot = pd.concat(spots.values(), ignore_index=True)
    spot.to_csv(OUT / "model4_emulator_check.csv", index=False)
    direct = {f"{r}t": direct_check(cfg, emu, eq_kg, se_tab, spots[r], nn, sd, float(r), anion_flux) for r, (nn, sd) in checks.items()}
    kw = dict(rate=40.0, n_kg=50.0, accounting="A_net", parent="basaltic", anion_flux=anion_flux)
    kwB = {**kw, "accounting": HEADLINE}
    nb = 256 if QUICK else cfg["meta"]["n_sobol_base"]
    sob = sobol_indices(cfg, emu, eq_kg, se_tab, nb, year=30, key="net", **kw)                 # 60 cm reading
    sob.to_csv(OUT / "model4_sobol_y30.csv", index=False)
    sob_cert = sobol_indices(cfg, emu, eq_kg, se_tab, nb, year=30, key="cert", **kw)
    sob_cert.to_csv(OUT / "model4_sobol_cert_y30.csv", index=False)
    sob10 = sobol_indices(cfg, emu, eq_kg, se_tab, nb, year=10, key="physical", **kw)
    sob10.to_csv(OUT / "model4_sobol_physical_y10.csv", index=False)
    sob_nfz = sobol_indices(cfg, emu, eq_kg, se_tab, nb, year=30, key="net_nfz", **kwB)       # 20 cm reading
    sob_nfz.to_csv(OUT / "model4_sobol_net_nfz_y30.csv", index=False)
    sob_snfz = sobol_indices(cfg, emu, eq_kg, se_tab, nb, year=30, key="stored_nfz", **kwB)
    sob_snfz.to_csv(OUT / "model4_sobol_stored_nfz_y30.csv", index=False)
    sob_nfz100 = sobol_indices(cfg, emu, eq_kg, se_tab, nb, year=30, key="net_nfz", **{**kwB, "rate": 100.0})
    sob_nfz100.to_csv(OUT / "model4_sobol_net_nfz_100t_y30.csv", index=False)
    tor, y0 = tornado(cfg, emu, eq_kg, se_tab, year=30, key="net", **kw)
    tor.to_csv(OUT / "model4_tornado_y30.csv", index=False)
    tor_nfz, _ = tornado(cfg, emu, eq_kg, se_tab, year=30, key="net_nfz", **kwB)
    tor_nfz.to_csv(OUT / "model4_tornado_nfz_y30.csv", index=False)
    out, outB, outH = outs[(40, "A_net")], outs[(40, HEADLINE)], outs[(40, "column_hco3")]
    outB100 = outs[(100, HEADLINE)]
    targets = [("cert_nfz_y30", outB["cert_nfz"][:, 29]), ("net_nfz_y30", outB["net_nfz"][:, 29]),
               ("net_nfz_y30_A_net", out["net_nfz"][:, 29]), ("net_nfz_y30_column_hco3", outH["net_nfz"][:, 29]),
               ("stored_nfz_y30", outB["stored_nfz"][:, 29]), ("net_nfz_y30_100t", outB100["net_nfz"][:, 29]),
               ("net_y10_A_net", out["net"][:, 9]), ("net_y30_A_net", out["net"][:, 29]), ("cert_y30_A_net", out["cert"][:, 29]),
               ("net_y30_B_insitu_net", outB["net"][:, 29]), ("physical_y30", out["physical"][:, 29]), ("tau_y10", out["tau"][:, 9]),
               ("stored_y30_A_net", out["stored"][:, 29])]
    vois = {t: voi(cfg, inp, y) for t, y in targets}
    pd.concat([v.assign(target=t) for t, v in vois.items()]).to_csv(OUT / "model4_voi.csv", index=False)
    figures(summary, sob_nfz, tor_nfz, vois["cert_nfz_y30"], vois["net_nfz_y30"],
            dict(nfz40=outB["net_nfz"], past60_40=out["net"], nfz100=outB100["net_nfz"]))

    def get(case, metric, year, p="P50"):
        h = summary[(summary.case == case) & (summary.metric == metric) & (summary.year == year)]
        return round(float(h[p].iloc[0]), 4)

    def g3(case, metric, year):
        return [get(case, metric, year, p) for p in ("P30", "P50", "P90")]

    def first_positive(v):
        """First year in which each planning percentile of a cumulative net is above zero (None: never by year 30)."""
        o = {}
        for q in (30, 50, 90):
            pos = np.where(np.percentile(v, q, axis=0) > 0)[0]
            o[f"P{q}"] = int(pos[0] + 1) if len(pos) else None
        return o

    rates = [int(r) for r in cfg["design"]["rates_t_ha"]]
    s30 = spot[spot.year == 30]
    hl, vo = f"40t_N50_{HEADLINE}", lambda t: vois[t]
    above = lambda v, nd=4: v[v.above_floor][["measurement", "voi_t_ha", "noise_floor_t_ha", "cost_eur"]].round(nd).values.tolist()  # noqa: E731
    res = {
        "n_mc": n, "headline_accounting": HEADLINE,
        "emulator_check_y30_abs_err_release_frac_max": round(float((s30.release_frac_emulator - s30.release_frac_phreeqc).abs().max()), 3),
        "emulator_check_y30_export_share_phreeqc_vs_emulator_mean": [round(float(s30.export_share_phreeqc.mean()), 4),
                                                                      round(float(s30.export_share_emulator.mean()), 4)],
        "emulator_check_runs": int(spot.draw.count() // 2),
        "direct_check": direct,
        "potential_t_co2_ha_40t_p50": round(float(np.median(out["potential_t"])), 2),
        "tau_40t_p50": {y: get("40t_N50_A_net", "tau", y) for y in YEARS_OUT},
        "ns_share_40t_p50": {y: get("40t_N50_A_net", "ns_share", y) for y in YEARS_OUT},
        # ---- 20 cm reading: protocol arithmetic at a 20 cm near-field zone
        "nfz_share_p30_p50_p90": {f"{r}t": {y: g3(f"{r}t_N50_A_net", "nfz_share", y) for y in YEARS_OUT} for r in rates},
        "nfz_hco3_part_of_flux_p30_p50_p90_y30": {f"{r}t": [round(float(x), 2) for x in np.percentile(
            outs[(r, "A_net")]["nfz_hco3_share"][:, 29] / np.maximum(outs[(r, "A_net")]["nfz_share"][:, 29], 1e-9), [30, 50, 90])] for r in rates},
        "method_b_insitu_40t_p30_p50_p90": {y: g3(hl, "method_b_insitu", y) for y in YEARS_OUT},
        "credit_frac_nfz_40t_p30_p50_p90": {acc: {y: g3(f"40t_N50_{acc}", "credit_frac_nfz", y) for y in YEARS_OUT} for acc in ACCOUNTING},
        "stored_nfz_p30_p50_p90": {f"{r}t_{acc}": {y: g3(f"{r}t_N50_{acc}", "stored_nfz", y) for y in YEARS_OUT} for r in rates for acc in three},
        "net_nfz_p30_p50_p90": {f"{r}t_{acc}": {y: g3(f"{r}t_N50_{acc}", "net_nfz", y) for y in YEARS_OUT} for r in rates for acc in three},
        "net_nfz_share_of_draws_positive_y30": {f"{r}t_{acc}": round(float(np.mean(outs[(r, acc)]["net_nfz"][:, 29] > 0)), 3) for r in rates for acc in three},
        "net_nfz_first_positive_year": {f"{r}t_{acc}": first_positive(outs[(r, acc)]["net_nfz"]) for r in rates for acc in three},
        "net_nfz_largest_p30_over_years": {f"{r}t_{acc}": round(float(np.percentile(outs[(r, acc)]["net_nfz"], 30, axis=0).max()), 4) for r in rates for acc in three},
        "net_nfz_largest_p90_over_years": {f"{r}t_{acc}": round(float(np.percentile(outs[(r, acc)]["net_nfz"], 90, axis=0).max()), 4) for r in rates for acc in three},
        "cert_nfz_40t_p30_p50_p90_y30": g3(hl, "cert_nfz", 30),
        "cert_nfz_share_of_draws_penalised_to_zero_y30": {f"{r}t": round(float(np.mean(
            outs[(r, HEADLINE)]["stored_nfz"][:, 29] - Z_P30 * outs[(r, HEADLINE)]["se_stored_nfz"][:, 29] <= 0)), 4) for r in rates},
        "cert_nfz_trachytic_share_penalised_to_zero_y30_40t": None,
        "se_stored_nfz_40t_basaltic_p50_y30": get(hl, "se_stored_nfz", 30),
        "se_stored_nfz_40t_trachytic_p50_y30": get(hl + "_trachytic", "se_stored_nfz", 30),
        "stored_nfz_additive_40t_p30_p50_p90_y30": g3(hl, "stored_nfz_additive", 30),
        # ---- 60 cm reading: alkalinity past 60 cm
        "exp_share_p30_p50_p90": {f"{r}t": {y: g3(f"{r}t_N50_A_net", "exp_share", y) for y in YEARS_OUT} for r in rates},
        "credit_frac_40t_p30_p50_p90": {acc: {y: g3(f"40t_N50_{acc}", "credit_frac", y) for y in YEARS_OUT} for acc in ACCOUNTING},
        "stored_p30_p50_p90": {f"{r}t_{acc}": {y: g3(f"{r}t_N50_{acc}", "stored", y) for y in YEARS_OUT} for r in rates for acc in three},
        "net_p30_p50_p90": {f"{r}t_{acc}": {y: g3(f"{r}t_N50_{acc}", "net", y) for y in YEARS_OUT} for r in rates for acc in three},
        "net_largest_p90_over_years": {f"{r}t_{acc}": round(float(np.percentile(outs[(r, acc)]["net"], 90, axis=0).max()), 4) for r in rates for acc in three},
        "physical_40t_p30_p50_p90_y30": g3("40t_N50_A_net", "physical", 30),
        # the first report's rule (biomass and carbonate subtracted in full from what leaves 60 cm): sensitivity
        "stored_additive_40t_A_net_p30_p50_p90_y30": g3("40t_N50_A_net", "stored_additive", 30),
        "stored_additive_40t_A_net_mean_y30": get("40t_N50_A_net", "stored_additive", 30, "mean"),
        "credit_frac_additive_40t_A_net_p30_p50_p90_y30": g3("40t_N50_A_net", "credit_frac_additive", 30),
        "net_first_report_rule_40t_p30_p50_p90": {y: [round(float(x), 4) for x in np.percentile(
            out["stored_additive"][:, y - 1] - out["emissions"][:, y - 1], [30, 50, 90])] for y in YEARS_OUT},
        # ---- shared
        "emissions_p30_p50_p90_y30": {f"{r}t": g3(f"{r}t_N50_A_net", "emissions", 30) for r in rates},
        "emissions_40t_p50_y30": get("40t_N50_A_net", "emissions", 30),
        "keep_p30_p50_p90": [round(float(x), 3) for x in np.percentile(out["keep"][:, 0], [30, 50, 90])],
        # the protocol's pH 5.2 screen (slurry pH; REVIEW.md M4)
        "share_draws_ph_slurry_at_or_below_5p2": {
            "baseline": round(float(np.mean(inp["soil_ph_lab"] <= 5.2)), 3),
            **{f"control_y{y}": round(float(np.mean(out["ph_lab_control"][:, y - 1] <= 5.2)), 3) for y in (1, 10, 30)},
            **{f"treated_40t_y{y}": round(float(np.mean(out["ph_lab_treated"][:, y - 1] <= 5.2)), 3) for y in (1, 10, 30)}},
        "cert_40t_basaltic_p30_p50_y30": [get("40t_N50_A_net", "cert", 30, p) for p in ("P30", "P50")],
        "cert_40t_trachytic_p30_p50_y30": [get("40t_N50_A_net_trachytic", "cert", 30, p) for p in ("P30", "P50")],
        "cert_floor_40t_basaltic_p30_p50_p90_y30": g3("40t_N50_A_net", "cert_floor", 30),
        "se_stored_40t_basaltic_p50_y30": get("40t_N50_A_net", "se_stored", 30),
        "se_stored_40t_trachytic_p50_y30": get("40t_N50_A_net_trachytic", "se_stored", 30),
        "sobol_top5_net_nfz_y30": sob_nfz.head(5)[["label", "ST"]].round(3).values.tolist(),
        "sobol_top5_stored_nfz_y30": sob_snfz.head(5)[["label", "ST"]].round(3).values.tolist(),
        "sobol_top5_net_nfz_100t_y30": sob_nfz100.head(5)[["label", "ST"]].round(3).values.tolist(),
        "sobol_top5_net_y30": sob.head(5)[["label", "ST"]].round(3).values.tolist(),
        "sobol_top3_cert_y30": sob_cert.head(3)[["label", "ST"]].round(3).values.tolist(),
        "sobol_top5_physical_y10": sob10.head(5)[["label", "ST"]].round(3).values.tolist(),
        "tornado_top5": tor.head(5)[["label", "swing"]].round(3).values.tolist(),
        "tornado_nfz_top5": tor_nfz.head(5)[["label", "swing"]].round(3).values.tolist(),
        "voi_above_floor_count": {t: int(v.above_floor.sum()) for t, v in vois.items()},
        "voi_above_floor": {t: above(v, 5) for t, v in vois.items()},
    }
    tr = forward(inp, emu, eq_kg, se_tab, **{**kwB, "parent": "trachytic"})
    res["cert_nfz_trachytic_share_penalised_to_zero_y30_40t"] = round(float(np.mean(
        tr["stored_nfz"][:, 29] - Z_P30 * tr["se_stored_nfz"][:, 29] <= 0)), 4)
    update_results("model4", res, replace=True)
    print("Model 4 done:", {k: res[k] for k in ("net_nfz_p30_p50_p90", "net_nfz_share_of_draws_positive_y30",
                                                 "net_nfz_first_positive_year", "voi_above_floor_count")})


if __name__ == "__main__":
    main()
