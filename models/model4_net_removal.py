"""Model 4: net removal per hectare under protocol Equation 4, its uncertainty, what drives it, and the
value of information (VOI) of the first field measurements.

For each Monte Carlo draw of the priors (config.yaml), year by year (1-30):
  W        weathering = cumulative cation release (Model 2 emulator: release fraction x cations applied)
  NS       NetSorption = Model 2 sorbed share x W (rock plots minus control plots, 0-60 cm)
  Bio      biomass removal = grazing export fraction x W
  Carb     net new carbonate = fraction x W (Model 2: calcite never saturates, prior mode 0)
  NonCarb  non-carbonic acid neutralisation, by accounting variant:
             A_net      Method A, rock-plot minus control-plot anion flux (Model 2: the rock adds no anions) [central]
             A_absolute Method A read literally: all anion charge leaving the NFZ, sea salt included (question 11)
             B_*        Method B factor from topsoil pH at the start and end of each year (D13), applied to
                        weathering after the other deductions (net) or to gross weathering (gross, question 12),
                        with in-situ or lab pH (question 10)
             C          Method C: all fertiliser N nitrified, 1-2 H+ per N, all charged to the rock
  stored   = max(0, W - Bio - Carb - NS - NonCarb) x eta_RiverOcean (Model 3) x 44.01 g CO2 per eq
  physical = alkalinity actually leaving 60 cm (Model 2 export share x W) x eta  (what the model says happens)
  E        emissions: haulage, spreading, quarry fines allocation (once) and monitoring (per year)
  net      = stored - E
  cert     = stored - 0.5244 x SE(stored) - E: the expected certificate balance once the protocol's P30 of the
             measured distribution is applied, SE from Model 1 (soil mass balance with 30 samples) (D12);
             cert_floor floors the P30 at zero (no negative issuance) before emissions are subtracted
Sobol, tornado and the main VOI ranking use net (what we need to know to predict removal); a second VOI
ranking uses cert (what we need to know to predict certificates, where sampling noise dominates).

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
YEARS_OUT = [1, 3, 5, 10, 30]
PCTS = [30, 40, 50, 90]
NY = m2.N_YEARS
INPUTS = ["cec7_cmolc_kg", "base_saturation", "soil_ph_lab", "bulk_density_g_cm3", "theta_fc", "rainfall_mm", "aet_mm",
          "runoff_frac", "sub_sum_bases_cmolc_kg", "sub_cec_ph_slope", "diss_rate_per_yr", "diss_ph_order", "fs_potential_rel",
          "n_leach_frac", "h_per_n", "biomass_export_frac", "new_carbonate_frac", "method_b_logk", "soil_cv",
          "haul_km", "road_ef_kg_tkm", "spread_diesel_l_t", "feedstock_embodied_kg_t", "monitoring_t_ha_yr", "eta_total"]
ACCOUNTING = ["A_net", "A_absolute", "B_insitu_net", "B_insitu_gross", "B_lab_net", "B_lab_gross", "C"]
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
    """Robust standard error of tau-hat ((P95 - P5) / 3.29) for 30 samples per treatment, 10 cm pasture
    sampling, central post-application noise; interpolated over rate, soil CV and true tau."""

    def __init__(self):
        from scipy.interpolate import RegularGridInterpolator
        path = PRIVATE / "model1_sweep_full.csv"
        self.ok = path.exists()
        self.f = {}
        if not self.ok:
            return
        d = pd.read_csv(path)
        d = d[(d.depth_m == 0.1) & (d.post_add == 1.0) & (d.n == 30)].copy()
        d["se"] = ((d.tau_hat_p95 - d.tau_hat_p05) / 3.29).clip(lower=1e-4)
        for parent, h in d.groupby("parent"):
            rates, cvs, taus = sorted(h.rate_t_ha.unique()), sorted(h.cv.unique()), sorted(h.tau.unique())
            grid = h.set_index(["rate_t_ha", "cv", "tau"]).se
            vals = np.array([[[np.log(grid.loc[(r, c, t)]) for t in taus] for c in cvs] for r in rates])
            self.f[parent] = (RegularGridInterpolator((rates, cvs, taus), vals), (min(rates), max(rates)), (min(cvs), max(cvs)))

    def __call__(self, parent, rate, cv, tau):
        if not self.ok:
            return np.full(np.broadcast(cv, tau).shape, 0.3)
        f, (r0, r1), (c0, c1) = self.f[parent]
        cv, tau = np.broadcast_arrays(np.asarray(cv, float), np.asarray(tau, float))
        pts = np.column_stack([np.full(cv.size, np.clip(rate, r0, r1)), np.clip(cv.ravel(), c0, c1), np.clip(tau.ravel(), 0, 1)])
        return np.exp(f(pts)).reshape(cv.shape)


# ---------------------------------------------------------------------------------------
# forward model
# ---------------------------------------------------------------------------------------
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
    NS = np.minimum(em["sorb_share"], 1.0) * W
    exp_share = np.clip(em["export_share"], 0, 1)
    bio = inp["biomass_export_frac"][:, None] * W
    carb = inp["new_carbonate_frac"][:, None] * W
    years = np.arange(1, NY + 1)
    net_pool = np.maximum(W - NS - bio - carb, 0.0)
    if accounting == "A_net":
        noncarb = np.zeros_like(W)
    elif accounting == "A_absolute":
        noncarb = anion_flux * years[None, :] * np.ones((n, 1))
    elif accounting.startswith("B_"):
        ph0 = insitu_ph_from_lab(inp["soil_ph_lab"], 4000.0)
        ins = ph0[:, None] + em["dph_top"]
        prev = np.concatenate([ph0[:, None], ins[:, :-1]], axis=1)
        if "_lab" in accounting:
            ins, prev = lab_ph_from_insitu(ins, 4000.0), lab_ph_from_insitu(prev, 4000.0)
        lk = inp["method_b_logk"][:, None]
        f = (method_b_factor(prev, 4000.0, lk) + method_b_factor(ins, 4000.0, lk)) / 2
        base = net_pool if accounting.endswith("_net") else W
        inc = np.diff(np.concatenate([np.zeros((n, 1)), base], axis=1), axis=1)
        noncarb = np.cumsum((1 - f) * np.maximum(inc, 0), axis=1)
    elif accounting == "C":
        noncarb = (n_kg * 1000.0 / 14.007 * inp["h_per_n"])[:, None] * years[None, :]
    else:
        raise ValueError(accounting)
    eta = inp["eta_total"][:, None]
    stored = np.maximum(W - NS - bio - carb - noncarb, 0.0) * eta * T_PER_EQ
    physical = exp_share * W * eta * T_PER_EQ
    ones = np.ones((1, NY))
    e_haulage = (rate * inp["haul_km"] * inp["road_ef_kg_tkm"] / 1000.0)[:, None] * ones            # one-off, t CO2e/ha
    e_spreading = (rate * inp["spread_diesel_l_t"] * 2.68 / 1000.0)[:, None] * ones                 # one-off
    e_feedstock = (rate * inp["feedstock_embodied_kg_t"] / 1000.0)[:, None] * ones                  # one-off
    e_monitoring = inp["monitoring_t_ha_yr"][:, None] * years[None, :]                              # accrues each year
    E = e_haulage + e_spreading + e_feedstock + e_monitoring
    se_tau = se_tab(parent, rate, np.repeat(inp["soil_cv"][:, None], NY, axis=1), tau)
    se_stored = se_tau * applied[:, None] * eta * T_PER_EQ
    with np.errstate(invalid="ignore", divide="ignore"):
        credit_frac = np.where(W > 1, np.clip((W - NS - bio - carb - noncarb) / W, 0, 1), 0.0)
    return dict(W_t=W * T_PER_EQ, potential_t=applied * T_PER_EQ, tau=tau, stored=stored, physical=physical, emissions=E,
                net=stored - E, physical_net=physical - E, cert=stored - Z_P30 * se_stored - E,
                cert_floor=np.maximum(stored - Z_P30 * se_stored, 0.0) - E, se_stored=se_stored,
                credit_frac=credit_frac, ns_share=np.where(W > 1, NS / np.maximum(W, 1), 0.0),
                e_haulage=e_haulage, e_spreading=e_spreading, e_feedstock=e_feedstock, e_monitoring=e_monitoring)


def pct_table(out, keys, label):
    rows = []
    for k in keys:
        for y in YEARS_OUT:
            v = out[k][:, y - 1]
            rows.append(dict(case=label, metric=k, year=y, mean=float(np.mean(v)),
                             **{f"P{p}": float(np.percentile(v, p)) for p in PCTS}))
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
def figures(summary, sob, tor, voi_t, fan):
    import matplotlib.pyplot as plt
    style()
    # fan chart: central case, net (protocol) and physical
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.2), sharey=True)
    for ax, (key, title) in zip(axes, [("cert", "Expected certificate balance (stored - 0.52 SE - emissions)"),
                                       ("physical_net", "Alkalinity leaving 60 cm x eta - emissions")]):
        v = fan[key]
        yrs = np.arange(1, NY + 1)
        ax.fill_between(yrs, np.percentile(v, 10, axis=0), np.percentile(v, 90, axis=0), color="0.85", label="planning P10-P90")
        ax.plot(yrs, np.percentile(v, 50, axis=0), "-", color="black", label="planning P50")
        ax.plot(yrs, np.percentile(v, 30, axis=0), "--", color="black", label="planning P30")
        ax.axhline(0, color="0.5", lw=0.8)
        ax.set_title(title, fontsize=8); ax.set_xlabel("Years after spreading")
    axes[0].set_ylabel("t CO2e per ha (cumulative)"); axes[0].legend(fontsize=7)
    fig.suptitle("Model 4: 40 t/ha, pasture, 50 kg N/ha, Method A (rock minus control), basaltic soil", fontsize=9)
    savefig(fig, "fig_m4_fan.png")
    # creditable fraction by accounting variant (P50 with P30 marks)
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    s = summary[(summary.metric == "credit_frac") & summary.case.str.startswith("40t_N50_")]
    for k, (case, h) in enumerate(s.groupby("case", sort=False)):
        ax.plot(h.year, h.P50, LINESTYLES[k % 4], marker=MARKERS[k % 6], color="black" if k < 4 else "0.5", ms=3, label=case.replace("40t_N50_", ""))
    ax.set_xscale("log"); ax.set_xticks(YEARS_OUT); ax.set_xticklabels(YEARS_OUT)
    ax.set_xlabel("Years after spreading"); ax.set_ylabel("Creditable share of weathered cations (P50)")
    ax.set_title("Model 4: creditable fraction after Andosol losses, by accounting reading", fontsize=8); ax.legend(fontsize=6)
    savefig(fig, "fig_m4_creditable_fraction.png")
    # Sobol and tornado
    fig, axes = plt.subplots(1, 2, figsize=(9.0, 4.0))
    top = sob.head(12).iloc[::-1]
    axes[0].barh(top.label, top.ST, color="0.6", label="total"); axes[0].barh(top.label, top.S1, color="black", height=0.4, label="first order")
    axes[0].set_xlabel("Sobol index"); axes[0].legend(fontsize=7); axes[0].set_title("Sobol indices, year 30", fontsize=8)
    t = tor.head(12).iloc[::-1]
    axes[1].barh(t.label, t.low, color="0.7", label="input at P10"); axes[1].barh(t.label, t.high, color="black", label="input at P90")
    axes[1].axvline(0, color="0.4", lw=0.8); axes[1].set_xlabel("Change in t CO2e/ha"); axes[1].legend(fontsize=7)
    axes[1].set_title("Tornado, year 30", fontsize=8)
    fig.suptitle("Model 4: what drives net removal at year 30 (40 t/ha, Method A rock minus control)", fontsize=9)
    fig.tight_layout()
    savefig(fig, "fig_m4_sensitivity.png")
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    v = voi_t.iloc[::-1]
    ax.barh([m[:48] for m in v.measurement], v.voi_t_ha, color=["0.2" if a else "0.75" for a in v.above_floor], edgecolor="0.0", lw=0.4)
    for j, fl in enumerate(v.noise_floor_t_ha):
        ax.plot([fl, fl], [j - 0.4, j + 0.4], color="0.0", ls=":", lw=1.0)
    ax.set_xlabel("Gain in expected planning P30, t CO2e/ha (net after measurement penalty, year 30)")
    ax.set_title("Model 4: value of information (dark: above the noise floor, dotted)", fontsize=8)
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
            rows.append(dict(draw=i, year=y, release_frac_phreeqc=float(d.release_frac[y]), release_frac_emulator=float(em["release_frac"][0, y - 1]),
                             sorb_share_phreeqc=float(d.sorb_share[y]), sorb_share_emulator=float(em["sorb_share"][0, y - 1]),
                             export_share_phreeqc=float(d.export_share[y]), export_share_emulator=float(em["export_share"][0, y - 1])))
    return pd.DataFrame(rows)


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
    rows, fan = [], None
    keys = ["W_t", "tau", "credit_frac", "ns_share", "stored", "physical", "emissions", "net", "physical_net", "cert", "cert_floor", "se_stored",
            "e_haulage", "e_spreading", "e_feedstock", "e_monitoring"]
    for rate in cfg["design"]["rates_t_ha"]:
        for n_kg in cfg["scenarios"]["n_kg_ha_yr"]:
            accs = ACCOUNTING if (rate == 40 and n_kg == 50) else ["A_net", "B_insitu_net"]
            for acc in accs:
                for parent in (["basaltic", "trachytic"] if acc == "A_net" else ["basaltic"]):
                    out = forward(inp, emu, eq_kg, se_tab, rate=rate, n_kg=n_kg, accounting=acc, parent=parent, anion_flux=anion_flux)
                    label = f"{rate:g}t_N{n_kg:g}_{acc}" + ("" if parent == "basaltic" else "_trachytic")
                    rows += pct_table(out, keys, label)
                    if rate == 40 and n_kg == 50 and acc == "A_net" and parent == "basaltic":
                        fan = out
    summary = pd.DataFrame(rows)
    summary.to_csv(OUT / "model4_summary.csv", index=False)
    spot = emulator_spot_check(cfg, emu, n=3 if QUICK else 8)
    spot.to_csv(OUT / "model4_emulator_check.csv", index=False)
    kw = dict(rate=40.0, n_kg=50.0, accounting="A_net", parent="basaltic", anion_flux=anion_flux)
    nb = 256 if QUICK else cfg["meta"]["n_sobol_base"]
    sob = sobol_indices(cfg, emu, eq_kg, se_tab, nb, year=30, key="net", **kw)
    sob.to_csv(OUT / "model4_sobol_y30.csv", index=False)
    sob_cert = sobol_indices(cfg, emu, eq_kg, se_tab, nb, year=30, key="cert", **kw)
    sob_cert.to_csv(OUT / "model4_sobol_cert_y30.csv", index=False)
    sob10 = sobol_indices(cfg, emu, eq_kg, se_tab, nb, year=10, key="physical", **kw)
    sob10.to_csv(OUT / "model4_sobol_physical_y10.csv", index=False)
    tor, y0 = tornado(cfg, emu, eq_kg, se_tab, year=30, key="net", **kw)
    tor.to_csv(OUT / "model4_tornado_y30.csv", index=False)
    out = forward(inp, emu, eq_kg, se_tab, **kw)
    voi10 = voi(cfg, inp, out["net"][:, 9])
    voi30 = voi(cfg, inp, out["net"][:, 29])
    voi_cert = voi(cfg, inp, out["cert"][:, 29])
    outB = forward(inp, emu, eq_kg, se_tab, **{**kw, "accounting": "B_insitu_net"})
    voiB = voi(cfg, inp, outB["net"][:, 29])
    voi_phys = voi(cfg, inp, out["physical"][:, 29])
    voi_tau = voi(cfg, inp, out["tau"][:, 9])
    voi_stored = voi(cfg, inp, out["stored"][:, 29])
    pd.concat([voi10.assign(target="net_y10_A_net"), voi30.assign(target="net_y30_A_net"), voi_cert.assign(target="cert_y30_A_net"),
               voiB.assign(target="net_y30_B_insitu_net"), voi_phys.assign(target="physical_y30"), voi_tau.assign(target="tau_y10"),
               voi_stored.assign(target="stored_y30_A_net")]).to_csv(OUT / "model4_voi.csv", index=False)
    figures(summary, sob, tor, voi_cert, fan)

    def get(case, metric, year, p="P50"):
        h = summary[(summary.case == case) & (summary.metric == metric) & (summary.year == year)]
        return round(float(h[p].iloc[0]), 3)

    res = {
        "n_mc": n,
        "emulator_check_y30_abs_err_release_frac_max": round(float((spot[spot.year == 30].release_frac_emulator - spot[spot.year == 30].release_frac_phreeqc).abs().max()), 3),
        "emulator_check_y30_export_share_phreeqc_vs_emulator_mean": [round(float(spot[spot.year == 30].export_share_phreeqc.mean()), 4),
                                                                      round(float(spot[spot.year == 30].export_share_emulator.mean()), 4)],
        "potential_t_co2_ha_40t_p50": round(float(np.median(out["potential_t"])), 2),
        "tau_40t_p50": {y: get("40t_N50_A_net", "tau", y) for y in YEARS_OUT},
        "ns_share_40t_p50": {y: get("40t_N50_A_net", "ns_share", y) for y in YEARS_OUT},
        "credit_frac_40t_A_net_p30_p50_p90": {y: [get("40t_N50_A_net", "credit_frac", y, p) for p in ("P30", "P50", "P90")] for y in YEARS_OUT},
        "credit_frac_40t_B_insitu_net_p50": {y: get("40t_N50_B_insitu_net", "credit_frac", y) for y in YEARS_OUT},
        "credit_frac_40t_C_p50": {y: get("40t_N50_C", "credit_frac", y) for y in YEARS_OUT},
        "stored_40t_A_net_p30_p50_p90_y30": [get("40t_N50_A_net", "stored", 30, p) for p in ("P30", "P50", "P90")],
        "physical_40t_p30_p50_p90_y30": [get("40t_N50_A_net", "physical", 30, p) for p in ("P30", "P50", "P90")],
        "emissions_40t_p50_y30": get("40t_N50_A_net", "emissions", 30),
        "net_40t_A_net_p30": {y: get("40t_N50_A_net", "net", y, "P30") for y in YEARS_OUT},
        "net_40t_A_net_p50": {y: get("40t_N50_A_net", "net", y) for y in YEARS_OUT},
        "net_40t_A_net_p90": {y: get("40t_N50_A_net", "net", y, "P90") for y in YEARS_OUT},
        "cert_40t_basaltic_p30_p50_y30": [get("40t_N50_A_net", "cert", 30, p) for p in ("P30", "P50")],
        "cert_40t_trachytic_p30_p50_y30": [get("40t_N50_A_net_trachytic", "cert", 30, p) for p in ("P30", "P50")],
        "se_stored_40t_basaltic_p50_y30": get("40t_N50_A_net", "se_stored", 30),
        "se_stored_40t_trachytic_p50_y30": get("40t_N50_A_net_trachytic", "se_stored", 30),
        "net_100t_A_net_p30_p50_p90_y30": [get("100t_N50_A_net", "net", 30, p) for p in ("P30", "P50", "P90")],
        "net_1t_A_net_p50_y30": get("1t_N50_A_net", "net", 30),
        "sobol_top5_net_y30": sob.head(5)[["label", "ST"]].round(3).values.tolist(),
        "sobol_top3_cert_y30": sob_cert.head(3)[["label", "ST"]].round(3).values.tolist(),
        "cert_floor_40t_basaltic_p30_p50_p90_y30": [get("40t_N50_A_net", "cert_floor", 30, p) for p in ("P30", "P50", "P90")],
        "sobol_top5_physical_y10": sob10.head(5)[["label", "ST"]].round(3).values.tolist(),
        "tornado_top5": tor.head(5)[["label", "swing"]].round(3).values.tolist(),
        "voi_top5_y10": voi10.head(5)[["measurement", "voi_t_ha", "cost_eur", "voi_per_eur"]].round(4).values.tolist(),
        "voi_top5_y30": voi30.head(5)[["measurement", "voi_t_ha", "cost_eur", "voi_per_eur"]].round(4).values.tolist(),
        "voi_top3_cert_y30": voi_cert.head(3)[["measurement", "voi_t_ha", "cost_eur", "voi_per_eur"]].round(4).values.tolist(),
        "voi_top3_B_y30": voiB.head(3)[["measurement", "voi_t_ha", "cost_eur", "voi_per_eur"]].round(4).values.tolist(),
        "voi_above_floor_count": {t: int(v.above_floor.sum()) for t, v in [("net_y10", voi10), ("net_y30", voi30), ("cert_y30", voi_cert),
                                                                         ("net_y30_B", voiB), ("physical_y30", voi_phys), ("tau_y10", voi_tau),
                                                                         ("stored_y30", voi_stored)]},
        "voi_cert_y30_above_floor": voi_cert[voi_cert.above_floor][["measurement", "voi_t_ha", "noise_floor_t_ha", "cost_eur"]].round(4).values.tolist(),
        "voi_tau_y10_above_floor": voi_tau[voi_tau.above_floor][["measurement", "voi_t_ha", "noise_floor_t_ha", "cost_eur"]].round(5).values.tolist(),
        "voi_physical_y30_above_floor": voi_phys[voi_phys.above_floor][["measurement", "voi_t_ha", "noise_floor_t_ha", "cost_eur"]].round(5).values.tolist(),
        "voi_net_y30_above_floor": voi30[voi30.above_floor][["measurement", "voi_t_ha", "noise_floor_t_ha", "cost_eur"]].round(4).values.tolist(),
    }
    update_results("model4", res, replace=True)
    print("Model 4 done:", res)


if __name__ == "__main__":
    main()
