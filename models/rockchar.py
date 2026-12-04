"""Biochar, rock-char and a second way of looking at the plots: a proton budget and a carbon ledger.

PLANNING MODEL ONLY. No rock or biochar has been spread and no field data exist. Nothing here is
measured or creditable removal.

Models 2-4 take the protocol's view: reactive transport (PHREEQC) feeding Equation 4. This module
adds a second view of the same plots:

1. Proton budget of the 0-60 cm Andosol column. Rock, lime and biochar ash supply alkalinity;
   leached nitrate takes some back; the exchange acidity (to pH 7) must be largely neutralised before
   carbonic alkalinity leaves 60 cm. The ledger needs no PHREEQC and gives a year of breakthrough
   for each Monte Carlo draw. Dissolution in the ledger is first order with no pH slow-down, so it is
   a fast (optimistic) bound on Model 2.
2. Direct paired PHREEQC runs (Model 2's column) for rock with lime, rock with biochar and a
   rock-char blend. These show what the ledger cannot: lime and biochar ash raise pH, and because
   the rock's dissolution rate falls as pH rises (Model 2 rate law), they slow the rock while
   filling the acid capacity sooner. Each run's control carries the same amendment, so amendment
   alkalinity is never booked as rock weathering.
3. Carbon ledger. Rock-derived alkalinity and biochar organic carbon side by side, each with its own
   durability: ocean DIC is expected to last over 10,000 years (Isometric EW v1.3, Section 9.2);
   biochar carbon persistence follows Woolf et al. (2021) Table 3. They are reported separately and
   never summed into one figure (D7). The v1.3 protocol text does not mention biochar
   (protocol_requirements.md, question 13).

Biochar enters the column three ways (D7, A27, A34): extra exchange capacity added to the topsoil
CEC (new sites at the soil's pH), ash alkalinity through Model 2's lime pathway (CaCO3-equivalent in
the 0-10 cm cell), and a multiplier on the rock's dissolution rate (sensitivity; field studies found
no clear gain). Ash cations also bias the soil mass balance (SOMBA) unless they are measured; the
size of that bias is computed here.

NDA (D11): the rock's cation charge (eq/kg) is read from the private overlay at run time and only
sums over cations, years and fractions are written.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from common import (OUT, load_config, load_private_feedstock, oxide_eq_per_kg, prior_ppf, salib_problem, savefig,
                    style, update_results, LINESTYLES, MARKERS)

QUICK = os.environ.get("ERW_QUICK") == "1"
T_PER_EQ = 44.0095e-6            # t CO2 per eq of carbonic alkalinity
C_TO_CO2 = 44.0095 / 12.011
CACO3_G_PER_EQ = 100.087 / 2.0
LIME_T_HA = 2.0                  # Model 2 lime case
HORIZON = 300                    # ledger horizon (years); later breakthrough is reported as "none within 300 years"
TOP_M, SUB_M = 0.2, 0.4          # topsoil 0-20 cm and subsoil 20-60 cm thickness (Model 2)

# Woolf et al. (2021) Environ. Sci. Technol. 55:14795, Table 3: fraction of biochar carbon remaining
# (mean, standard error) at soil temperature 10 and 15 degC, for low (350-450 degC), medium (450-600)
# and high (>= 600) pyrolysis temperature.
WOOLF_T3 = {
    100: {10.0: [(0.72, 0.042), (0.79, 0.026), (0.88, 0.019)], 15.0: [(0.63, 0.045), (0.71, 0.030), (0.82, 0.028)]},
    500: {10.0: [(0.30, 0.052), (0.44, 0.035), (0.57, 0.061)], 15.0: [(0.19, 0.050), (0.32, 0.033), (0.44, 0.071)]},
    1000: {10.0: [(0.14, 0.049), (0.25, 0.031), (0.37, 0.075)], 15.0: [(0.083, 0.048), (0.16, 0.026), (0.25, 0.073)]},
}

LEDGER_INPUTS = ["cec7_cmolc_kg", "base_saturation", "bulk_density_g_cm3", "sub_cec_ph_slope", "diss_rate_per_yr",
                 "fs_potential_rel", "n_leach_frac", "breakthrough_fill_frac"]
BIOCHAR_INPUTS = ["biochar_rate_t_ha", "biochar_pyrolysis_c", "biochar_ash_frac", "biochar_weathering_mult",
                  "biochar_cec_gain", "biochar_alkalinity", "rockchar_biochar_share", "soil_temp_c"]
LABELS = {
    "cec7_cmolc_kg": "Topsoil CEC at pH 7", "base_saturation": "Topsoil base saturation",
    "bulk_density_g_cm3": "Topsoil bulk density", "sub_cec_ph_slope": "Subsoil variable charge",
    "diss_rate_per_yr": "Rock dissolution rate", "fs_potential_rel": "Feedstock cation content",
    "n_leach_frac": "Nitrate leaching share", "breakthrough_fill_frac": "Fill needed before breakthrough",
}


# ---------------------------------------------------------------------------------------
# Biochar carbon (Woolf et al. 2021)
# ---------------------------------------------------------------------------------------
def biochar_carbon_frac(t_pyro, ash):
    """Organic carbon mass fraction of dry biochar: Woolf et al. (2021) eq 1 (dry ash-free basis) and eq 4."""
    f_daf = 0.93 - 0.92 * np.exp(-0.0042 * np.asarray(t_pyro, dtype=float))
    return f_daf * (1.0 - np.asarray(ash, dtype=float))


def pyrolysis_class(t_pyro):
    t = np.asarray(t_pyro, dtype=float)
    return np.where(t < 450, 0, np.where(t < 600, 1, 2))


def f_perm(t_pyro, soil_t, horizon=100, z=None):
    """Woolf Table 3 permanence, linear in soil temperature between the 10 and 15 degC rows (clipped to that
    span). z (standard normal) applies the table's standard error."""
    cls = pyrolysis_class(t_pyro)
    w = np.clip((np.asarray(soil_t, dtype=float) - 10.0) / 5.0, 0.0, 1.0)
    rows = WOOLF_T3[horizon]
    lo_m, hi_m = (np.array([m for m, _ in rows[t]]) for t in (10.0, 15.0))
    lo_s, hi_s = (np.array([s for _, s in rows[t]]) for t in (10.0, 15.0))
    mean = lo_m[cls] * (1 - w) + hi_m[cls] * w
    if z is None:
        return mean
    return np.clip(mean + np.asarray(z) * (lo_s[cls] * (1 - w) + hi_s[cls] * w), 0.0, 1.0)


def biochar_co2(mass_t_ha, t_pyro, ash, soil_t, horizon=100, z=None):
    """t CO2 per ha still held in biochar after `horizon` years (gross: production emissions excluded, A34)."""
    return np.asarray(mass_t_ha) * biochar_carbon_frac(t_pyro, ash) * f_perm(t_pyro, soil_t, horizon, z) * C_TO_CO2


# ---------------------------------------------------------------------------------------
# Proton-budget ledger
# ---------------------------------------------------------------------------------------
def rock_eq_per_kg():
    return oxide_eq_per_kg(load_private_feedstock()["oxides_wt_pct"])


def acid_capacity(cec7, bs, rho_b, sub_slope, sub_ph=5.8, sub_rho=0.75, extra_top_cmol=0.0):
    """Exchange acidity to pH 7 (eq/ha) of 0-20 cm and 20-60 cm, as in Model 2 (acid_capacity_eq_ha).
    extra_top_cmol: new biochar sites (cmolc/kg), added unoccupied by bases."""
    top = (np.asarray(cec7) * (1 - np.asarray(bs)) + extra_top_cmol) / 100.0 * np.asarray(rho_b) * 1000 * TOP_M * 1e4
    sub = np.asarray(sub_slope) * max(7.0 - sub_ph, 0.2) / 100.0 * sub_rho * 1000 * SUB_M * 1e4
    return top, sub


def ledger(rock_t_ha, k, fs_rel, eq_kg, cap, amend_eq, acid_eq_yr, horizon=HORIZON):
    """Piston-fill proton budget, vectorised over draws. Returns cumulative rock alkalinity, net alkalinity
    into the column and cumulative carbonic alkalinity leaving 60 cm (all eq/ha, years 0..horizon).

    Rock dissolves first order (no pH slow-down); lime or biochar ash alkalinity arrives in year 1;
    nitrate leaching removes acid_eq_yr each year. Storage fills to `cap`; anything above it leaves.
    """
    n = len(np.atleast_1d(k))
    t = np.arange(horizon + 1)[None, :]
    rock = (np.broadcast_to(rock_t_ha, (n,)) * 1000.0 * eq_kg * np.broadcast_to(fs_rel, (n,)))[:, None] \
        * (1.0 - np.exp(-np.broadcast_to(k, (n,))[:, None] * t))
    net = rock + np.broadcast_to(amend_eq, (n,))[:, None] * (t >= 1) - np.broadcast_to(acid_eq_yr, (n,))[:, None] * t
    inflow = np.diff(net, axis=1, prepend=0.0)
    cap = np.broadcast_to(cap, (n,))
    store, out = np.zeros(n), np.zeros_like(net)
    for j in range(net.shape[1]):
        store = store + inflow[:, j]
        over = np.maximum(store - cap, 0.0)
        store -= over
        out[:, j] = (out[:, j - 1] if j else 0.0) + over
    return rock, net, out


def breakthrough_year(out):
    hit = out > 1e-6
    yr = np.argmax(hit, axis=1).astype(float)
    yr[~hit.any(axis=1)] = np.inf
    return yr


def draw(cfg, names, u):
    return {k: prior_ppf(cfg["priors"][k], u[:, j]) for j, k in enumerate(names)}


def scenario_masses(name, product_t_ha, d):
    """Rock and biochar masses (t/ha), amendment alkalinity (eq/ha), extra CEC (cmolc/kg) and rate multiplier."""
    n = len(d["diss_rate_per_yr"])
    zero, one = np.zeros(n), np.ones(n)
    if name == "rock":
        return np.full(n, product_t_ha), zero, zero, zero, one
    if name == "rock_lime":
        return np.full(n, product_t_ha), zero, np.full(n, LIME_T_HA * 1e6 / CACO3_G_PER_EQ), zero, one
    if name == "rock_biochar":
        bc = d["biochar_rate_t_ha"]
        rock = np.full(n, product_t_ha)
    elif name == "rockchar":
        bc = product_t_ha * d["rockchar_biochar_share"]
        rock = product_t_ha - bc
    else:
        raise ValueError(name)
    amend = bc * d["biochar_alkalinity"] * 1e6 / CACO3_G_PER_EQ
    return rock, bc, amend, bc * d["biochar_cec_gain"], d["biochar_weathering_mult"]


SCENARIOS = ["rock", "rock_lime", "rock_biochar", "rockchar"]
SCEN_LABEL = {"rock": "Rock only", "rock_lime": "Rock + lime (2 t/ha)", "rock_biochar": "Rock + biochar (5-20 t/ha)",
              "rockchar": "Rock-char blend (10-30% biochar)"}


def ledger_mc(cfg, eq_kg, n, seed, rates=(1, 40, 100), n_kg=50.0):
    rng = np.random.default_rng(seed)
    names = LEDGER_INPUTS + BIOCHAR_INPUTS
    d = draw(cfg, names, rng.random((n, len(names))))
    acid = n_kg * 1000.0 / 14.007 * d["n_leach_frac"]
    z = rng.standard_normal((3, n))
    rows, curves = [], {}
    for sc in SCENARIOS:
        for r in rates:
            rock, bc, amend, cec_gain, mult = scenario_masses(sc, float(r), d)
            ct, cs = acid_capacity(d["cec7_cmolc_kg"], d["base_saturation"], d["bulk_density_g_cm3"],
                                   d["sub_cec_ph_slope"], extra_top_cmol=cec_gain)
            cap = d["breakthrough_fill_frac"] * (ct + cs)
            rk, net, out = ledger(rock, d["diss_rate_per_yr"] * mult, d["fs_potential_rel"], eq_kg, cap, amend, acid)
            yb = breakthrough_year(out)
            rel30 = np.maximum(rk[:, 30], 1e-9)
            row = dict(scenario=sc, product_t_ha=r, n_draws=n,
                       p_breakthrough_by_30=float(np.mean(yb <= 30)), p_breakthrough_by_100=float(np.mean(yb <= 100)),
                       p_none_by_300=float(np.mean(~np.isfinite(yb))),
                       export_share_y30_p50=float(np.median(out[:, 30] / rel30)),
                       export_share_y30_p90=float(np.percentile(out[:, 30] / rel30, 90)),
                       fill_ratio_y30_p50=float(np.median(net[:, 30] / (ct + cs))))
            for q in (10, 50, 90):
                row[f"breakthrough_yr_p{q}"] = float(np.percentile(yb, q, method="nearest"))   # inf: none within 300 years
            if sc in ("rock_biochar", "rockchar"):
                for h, zi in zip((100, 500, 1000), z):
                    c = biochar_co2(bc, d["biochar_pyrolysis_c"], d["biochar_ash_frac"], d["soil_temp_c"], h, zi)
                    for q in (10, 50, 90):
                        row[f"biochar_co2_{h}yr_p{q}"] = float(np.percentile(c, q))
            rows.append(row)
            if r == 40:
                curves[sc] = (np.median(net, axis=0), float(np.median(ct + cs)), float(np.median(cap)))
    return pd.DataFrame(rows), curves, d


def ledger_sobol(cfg, eq_kg, n_base, rate=40.0, n_kg=50.0):
    """Variance shares (Sobol, a functional ANOVA) of the breakthrough year for rock only."""
    from SALib.analyze import sobol as sobol_an
    from SALib.sample import sobol as sobol_sa
    prob = salib_problem(LEDGER_INPUTS)
    U = sobol_sa.sample(prob, n_base, calc_second_order=False, seed=7)
    d = draw(cfg, LEDGER_INPUTS, U)
    ct, cs = acid_capacity(d["cec7_cmolc_kg"], d["base_saturation"], d["bulk_density_g_cm3"], d["sub_cec_ph_slope"])
    _, _, out = ledger(np.full(len(U), rate), d["diss_rate_per_yr"], d["fs_potential_rel"], eq_kg,
                       d["breakthrough_fill_frac"] * (ct + cs), np.zeros(len(U)), n_kg * 1000.0 / 14.007 * d["n_leach_frac"])
    y = np.minimum(breakthrough_year(out), HORIZON + 1)
    s = sobol_an.analyze(prob, y, calc_second_order=False, seed=7)
    return pd.DataFrame(dict(input=LEDGER_INPUTS, label=[LABELS[k] for k in LEDGER_INPUTS], S1=s["S1"], ST=s["ST"],
                             ST_conf=s["ST_conf"])).sort_values("ST", ascending=False)


# ---------------------------------------------------------------------------------------
# Direct PHREEQC runs (Model 2 column)
# ---------------------------------------------------------------------------------------
def phreeqc_cases(cfg):
    pr = cfg["priors"]
    mode = lambda k: float(pr[k].get("mode", (pr[k].get("low", 0) + pr[k].get("high", 0)) / 2))
    alk, cec, share, bc_rate = mode("biochar_alkalinity"), mode("biochar_cec_gain"), mode("rockchar_biochar_share"), mode("biochar_rate_t_ha")
    cases = []
    for r in (40.0, 100.0):
        cases += [
            dict(scenario="rock", product_t_ha=r, rock=r, biochar=0.0, lime=0.0, cec_gain=0.0, mult=1.0),
            dict(scenario="rock_lime", product_t_ha=r, rock=r, biochar=0.0, lime=LIME_T_HA, cec_gain=0.0, mult=1.0),
            dict(scenario="rock_biochar", product_t_ha=r, rock=r, biochar=bc_rate, lime=bc_rate * alk, cec_gain=bc_rate * cec, mult=1.0),
            dict(scenario="rock_biochar_best", product_t_ha=r, rock=r, biochar=bc_rate, lime=bc_rate * pr["biochar_alkalinity"]["high"],
                 cec_gain=bc_rate * pr["biochar_cec_gain"]["high"], mult=pr["biochar_weathering_mult"]["high"]),
            dict(scenario="rockchar", product_t_ha=r, rock=r * (1 - share), biochar=r * share, lime=r * share * alk,
                 cec_gain=r * share * cec, mult=1.0),
        ]
    return cases


def run_phreeqc_cases(cfg):
    import model2_cation_fate as m2
    base = m2.central_params(cfg)
    out = []
    for c in phreeqc_cases(cfg):
        top = dict(base["top"])
        if c["cec_gain"] > 0:      # new sites carry no bases: same sum of bases, lower saturation
            cec_new = top["cec7"] + c["cec_gain"]
            top["bs"] = top["bs"] * top["cec7"] / cec_new
            top["cec7"] = cec_new
        p = {**base, "top": top, "sub": dict(base["sub"]), "rate_t_ha": c["rock"], "lime_t_ha": c["lime"],
             "k_per_yr": base["k_per_yr"] * c["mult"]}
        d = m2.with_shares(m2.paired_run(p))
        ct, cs = m2.acid_capacity_eq_ha(p["top"], p["sub"])
        d = d.assign(**{k: v for k, v in c.items()}, cap_eq_ha=ct + cs, fill_rock=d.net_sorption / (ct + cs),
                     fill_amendment=d.lime_diss_t / (ct + cs))
        out.append(d)
    return pd.concat(out, ignore_index=True)


# ---------------------------------------------------------------------------------------
# SOMBA bias from unmeasured biochar ash cations
# ---------------------------------------------------------------------------------------
def somba_bias(cfg, eq_kg, n, seed):
    """Biochar ash base cations as a share of the rock's base cations. If the biochar is not analysed and
    treated as a second endmember, the soil mass balance reads these cations as rock cations not yet lost,
    so the apparent dissolution fraction is biased low by about this share."""
    rng = np.random.default_rng(seed)
    d = draw(cfg, ["biochar_rate_t_ha", "biochar_alkalinity", "rockchar_biochar_share", "fs_potential_rel"], rng.random((n, 4)))
    rows = []
    for r in (1.0, 40.0, 100.0):
        rock_eq = r * 1000.0 * eq_kg * d["fs_potential_rel"]
        for sc, bc in (("rock_biochar", d["biochar_rate_t_ha"]), ("rockchar", r * d["rockchar_biochar_share"])):
            rk = rock_eq if sc == "rock_biochar" else rock_eq * (1 - d["rockchar_biochar_share"])
            ratio = bc * d["biochar_alkalinity"] * 1e6 / CACO3_G_PER_EQ / rk
            rows.append(dict(scenario=sc, product_t_ha=r, bias_p50=float(np.median(ratio)), bias_p90=float(np.percentile(ratio, 90))))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------
# Figures (black and white)
# ---------------------------------------------------------------------------------------
def figures(curves, ph, mc):
    import matplotlib.pyplot as plt
    style()
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    for i, sc in enumerate(SCENARIOS):
        net, cap_full, cap = curves[sc]
        ax[0].plot(np.arange(len(net)), net / 1000.0, LINESTYLES[i % 4], color="black", label=SCEN_LABEL[sc])
    ax[0].axhline(curves["rock"][2] / 1000.0, color="0.5", lw=0.8)
    ax[0].text(5, curves["rock"][2] / 1000.0 * 1.03, "median fill needed before breakthrough", fontsize=7, color="0.3")
    ax[0].axvline(30, color="0.7", lw=0.6)
    ax[0].set(xlim=(0, HORIZON), xlabel="Years after spreading", ylabel="Net alkalinity into 0-60 cm (keq/ha)",
              title="(a) Proton budget, 40 t/ha product, median draw")
    ax[0].legend(loc="lower right")
    sub = ph[ph.product_t_ha == 40.0]
    for i, sc in enumerate(["rock", "rock_lime", "rock_biochar", "rock_biochar_best", "rockchar"]):
        s = sub[sub.scenario == sc]
        ax[1].plot(s.year, s.release_frac, LINESTYLES[i % 4], marker=MARKERS[i], markevery=5, color="black",
                   label={"rock_biochar_best": "Rock + biochar, best case"}.get(sc, SCEN_LABEL.get(sc, sc)))
    ax[1].set(xlabel="Years after spreading", ylabel="Fraction of rock dissolved",
              title="(b) PHREEQC: amendments raise pH and slow the rock")
    ax[1].legend(loc="upper left")
    savefig(fig, "fig_rc_proton_budget.png")

    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    m40 = mc[mc.product_t_ha == 40]
    p40 = ph[(ph.product_t_ha == 40.0) & (ph.year == 30)].set_index("scenario")
    xs, w = np.arange(4), 0.38
    rel = [p40.loc[s, "release"] * T_PER_EQ for s in SCENARIOS]
    exp_ = [p40.loc[s, "alk_export"] * T_PER_EQ for s in SCENARIOS]
    ax.bar(xs - w / 2, rel, w, color="white", edgecolor="black", hatch="//", label="Rock alkalinity released by year 30 (as CO2 if all reached the ocean)")
    ax.bar(xs - w / 2, exp_, w, color="black", label="Of which left 60 cm by year 30 (PHREEQC)")
    bc50 = [0, 0] + [float(m40[m40.scenario == s]["biochar_co2_100yr_p50"].iloc[0]) for s in ("rock_biochar", "rockchar")]
    lo = [0, 0] + [float(m40[m40.scenario == s]["biochar_co2_100yr_p10"].iloc[0]) for s in ("rock_biochar", "rockchar")]
    hi = [0, 0] + [float(m40[m40.scenario == s]["biochar_co2_100yr_p90"].iloc[0]) for s in ("rock_biochar", "rockchar")]
    ax.bar(xs + w / 2, bc50, w, color="0.75", edgecolor="black", label="Biochar carbon left after 100 years (gross, P50)")
    ax.errorbar(xs[2:] + w / 2, bc50[2:], yerr=[np.subtract(bc50, lo)[2:], np.subtract(hi, bc50)[2:]], fmt="none", ecolor="black", capsize=3)
    ax.set_xticks(xs, [SCEN_LABEL[s].replace(" (", "\n(") for s in SCENARIOS], fontsize=7)
    ax.set_ylabel("t CO2 per ha (planning estimate)")
    ax.set_title("Carbon ledger at 40 t/ha product: separate pools, separate durability")
    ax.legend(fontsize=6.5, loc="upper left")
    savefig(fig, "fig_rc_carbon_ledger.png")


def main():
    cfg = load_config()
    eq_kg = rock_eq_per_kg()
    n = 2000 if QUICK else int(cfg["meta"]["n_mc"])
    mc, curves, _ = ledger_mc(cfg, eq_kg, n, seed=int(cfg["meta"]["seed"]) + 71)
    sob = ledger_sobol(cfg, eq_kg, 128 if QUICK else 1024)
    bias = somba_bias(cfg, eq_kg, n, seed=int(cfg["meta"]["seed"]) + 72)
    print("  ledger done; running PHREEQC amendment cases")
    ph = run_phreeqc_cases(cfg)
    keep = ["scenario", "product_t_ha", "rock", "biochar", "lime", "cec_gain", "mult", "year", "release_frac", "release",
            "net_sorption", "alk_export", "export_share", "sorb_share", "nfz_share", "nfz_hco3_share", "fill_rock", "fill_amendment", "d_lime", "cap_eq_ha", "ph_top_t", "ph_top_c",
            "bs_top_t", "bs_top_c", "ph_c1", "ph_ctrl_c1", "bs_c1", "bs_ctrl_c1", "method_b_insitu", "mass_balance_rel"]
    ph = ph[[c for c in keep if c in ph.columns]]
    mc.to_csv(OUT / "rockchar_ledger_mc.csv", index=False)
    sob.to_csv(OUT / "rockchar_ledger_sobol.csv", index=False)
    bias.to_csv(OUT / "rockchar_somba_bias.csv", index=False)
    ph.to_csv(OUT / "rockchar_phreeqc.csv", index=False)
    figures(curves, ph, mc)

    y30 = ph[ph.year == 30].set_index(["scenario", "product_t_ha"])
    fin = lambda v: None if not np.isfinite(v) else round(float(v), 0)
    res = {
        "note": "Planning model only. Second perspective: proton budget, amendment runs in the Model 2 column, carbon ledger.",
        "ledger_breakthrough_yr_40t": {s: {q: fin(mc[(mc.scenario == s) & (mc.product_t_ha == 40)][f"breakthrough_yr_p{q}"].iloc[0])
                                           for q in (10, 50, 90)} for s in SCENARIOS},
        "ledger_breakthrough_yr_100t": {s: {q: fin(mc[(mc.scenario == s) & (mc.product_t_ha == 100)][f"breakthrough_yr_p{q}"].iloc[0])
                                            for q in (10, 50, 90)} for s in SCENARIOS},
        "ledger_p_breakthrough_by_30_100t": {s: round(float(mc[(mc.scenario == s) & (mc.product_t_ha == 100)].p_breakthrough_by_30.iloc[0]), 3)
                                             for s in SCENARIOS},
        "ledger_sobol_top": sob.head(3)[["label", "ST"]].round(3).to_dict("records"),
        "phreeqc_y30_release_frac": {f"{s}_{int(r)}": round(float(v), 3) for (s, r), v in y30.release_frac.items()},
        "phreeqc_y30_export_share": {f"{s}_{int(r)}": round(float(v), 4) for (s, r), v in y30.export_share.items()},
        "phreeqc_y30_nfz_share": {f"{s}_{int(r)}": round(float(v), 4) for (s, r), v in y30.nfz_share.items()},
        "phreeqc_y30_ph_top_treated": {f"{s}_{int(r)}": round(float(v), 2) for (s, r), v in y30.ph_top_t.items()},
        "biochar_co2_t_ha_10t_100yr": {q: round(float(mc[(mc.scenario == "rock_biochar") & (mc.product_t_ha == 40)][f"biochar_co2_100yr_p{q}"].iloc[0]), 1)
                                       for q in (10, 50, 90)},
        "biochar_co2_t_ha_10t_1000yr": {q: round(float(mc[(mc.scenario == "rock_biochar") & (mc.product_t_ha == 40)][f"biochar_co2_1000yr_p{q}"].iloc[0]), 1)
                                        for q in (10, 50, 90)},
        "somba_bias_rock_biochar": {int(r): round(float(v), 3) for r, v in
                                    bias[bias.scenario == "rock_biochar"].set_index("product_t_ha").bias_p50.items()},
        "max_mass_balance_rel": round(float(np.nanmax(np.abs(ph.mass_balance_rel))), 4),
    }
    update_results("rockchar", res, replace=True)
    print("  rock-char module done")


if __name__ == "__main__":
    main()
