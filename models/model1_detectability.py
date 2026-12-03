"""Model 1: can a soil mass balance (SOMBA) detect rock dissolution on these Andosols, and with
how many samples?

Method: Suhrhoff et al. (2025) simplified three-endmember SOMBA (DECISIONS D4). Mixtures are
forward-simulated with soil heterogeneity, uneven spreading and feedstock-analysis error, then
inverted with the closed form. tau is always computed from population means (their section 3.2).
Detection is a one-tailed test at alpha 0.05 (protocol R-GHTQ-1, line 1132): the critical value
of tau-hat is the 95th percentile of the simulated tau-hat when nothing dissolved (tau = 0).

Sample means of n samples are drawn from the exact per-sample mean and covariance (estimated
by Monte Carlo from the forward model) via the central limit theorem; this is checked against
brute-force sampling in tests/test_model1.py.

NDA (D11): feedstock Ti and Ca+Mg enter only at run time. Tracked outputs give powers, sample
numbers and contrast classes rounded as stated; the full standard-error table for Model 4 goes
to data/derived/private/.
PLANNING MODEL ONLY: no field data exist.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from common import (OUT, PRIVATE, _table_row, load_config, load_private_feedstock, savefig, style,
                    update_results, LINESTYLES, MARKERS)
from phase2_parameters import BEIER_513, BEIER_515

QUICK = os.environ.get("ERW_QUICK") == "1"
M_TIO2, M_CAO, M_MGO = 79.866, 56.077, 40.304
PARENT_OXIDES = {"basaltic": BEIER_513, "trachytic": BEIER_515}
PARENT_ROWS = {
    "basaltic": dict(TiO2="Parent TiO2, basaltic", Zr="Parent Zr, basaltic", Nb="Parent Nb, basaltic", Th="Parent Th, basaltic",
                     retained="Soil total Ca+Mg retained from parent, basaltic"),
    "trachytic": dict(TiO2="Parent TiO2, trachytic", Zr="Parent Zr, trachytic", Nb="Parent Nb, trachytic", Th="Parent Th, trachytic",
                      retained="Soil total Ca+Mg retained from parent, trachytic"),
}
FS_REL_ERR = 0.10        # feedstock endmember uncertainty, 1 sigma (Suhrhoff used 5-10%; A30)
APP_CV = 0.15            # uneven spreading, per-sample CV of local application (A29)
RHO_IJ = 0.5             # correlation of tracer and cation heterogeneity in soil (A29)
RHO_S = 800.0            # soil bulk density kg/m3 (central, andosol table)
RHO_F = 2925.0           # feedstock particle density kg/m3 (central, local sheet)


# ---------------------------------------------------------------------------------------
# Core equations
# ---------------------------------------------------------------------------------------
def somba_forward(a_kg_m2, tau, depth_m, i_s, j_s, i_f, j_f, rho_s=RHO_S, rho_f=RHO_F):
    """Post-weathering mix composition (mol/kg) from Suhrhoff et al. (2025) eqs 3-9 with the
    weathered-feedstock endmember [j]wf = [j]s, rho_wf = rho_s, [i]wf = [i]s + (rho_f/rho_s)[i]f."""
    xf0 = a_kg_m2 / (rho_f * depth_m)
    xs, xf, xwf = 1.0 - xf0, xf0 * (1.0 - tau), xf0 * tau
    i_wf = i_s + (rho_f / rho_s) * i_f
    mass = xs * rho_s + xf * rho_f + xwf * rho_s
    i_mix = (xs * rho_s * i_s + xf * rho_f * i_f + xwf * rho_s * i_wf) / mass
    j_mix = (xs * rho_s * j_s + xf * rho_f * j_f + xwf * rho_s * j_s) / mass
    return i_mix, j_mix


def somba_tau(i_mix, j_mix, i_s, j_s, i_f, j_f):
    """Closed-form dissolution fraction (D4); density-invariant."""
    dis, djs = i_mix - i_s, j_mix - j_s
    dif, djf = i_mix - i_f, j_mix - j_f
    return (djs * dif - djf * dis) / (dis * (j_f - j_s) + djs * i_s)


def tau_simple(j_predicted, j_treated, j_control):
    """Suhrhoff et al. (2025) eqs 1-2 as used by Dietzen et al. (2026): fraction of the predicted
    post-application cation excess that has gone."""
    return (j_predicted - j_treated) / (j_predicted - j_control)


def protocol_n(sigma, delta, z_alpha=1.645, z_beta=0.84):
    """Protocol line 2369: n >= 2 [(z_alpha + z_beta) sigma / delta]^2."""
    return 2.0 * ((z_alpha + z_beta) * sigma / delta) ** 2


def lognormal_sigma(cv):
    return np.sqrt(np.log1p(np.asarray(cv) ** 2))


# ---------------------------------------------------------------------------------------
# Endmembers
# ---------------------------------------------------------------------------------------
def feedstock_endmember():
    fs = load_private_feedstock()["oxides_wt_pct"]
    return fs["TiO2"] * 10 / M_TIO2, fs["CaO"] * 10 / M_CAO + fs["MgO"] * 10 / M_MGO


def soil_endmember(parent, tio2=None, enrich=1.3, om=0.165, retained=None):
    rows = PARENT_ROWS[parent]
    if tio2 is None:
        tio2 = float(_table_row("andosol", rows["TiO2"])["value"])
    if retained is None:
        retained = float(_table_row("andosol", rows["retained"])["value"])
    ox = PARENT_OXIDES[parent]
    i_s = tio2 * 10 / M_TIO2 * enrich * (1 - om)
    j_s = (ox["CaO"] * 10 / M_CAO + ox["MgO"] * 10 / M_MGO) * retained * (1 - om)
    return i_s, j_s


def sample_soil_endmembers(parent, n, rng):
    rows = PARENT_ROWS[parent]
    def tri(row):
        r = _table_row("andosol", row)
        lo, mo, hi = float(r["low"]), float(r["value"]), float(r["high"])
        return rng.triangular(lo, min(max(mo, lo), hi), hi, n) if hi > lo else np.full(n, lo)
    tio2 = rng.uniform(float(_table_row("andosol", rows["TiO2"])["low"]), float(_table_row("andosol", rows["TiO2"])["high"]), n)
    enrich, om, retained = rng.uniform(1.0, 1.6, n), rng.uniform(0.08, 0.25, n), tri(rows["retained"])
    i_s, j_s = soil_endmember(parent, tio2, enrich, om, retained)
    return dict(i_s=i_s, j_s=j_s, tio2=tio2, enrich=enrich, om=om, retained=retained)


# ---------------------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------------------
def per_sample_moments(rate_t_ha, tau, depth, cv, post_add, i_s, j_s, i_f, j_f, rng, m=20000, rho_ij=RHO_IJ, app_cv=APP_CV):
    """Mean and covariance of one baseline sample and one post-application sample (i, j)."""
    sig = lognormal_sigma(cv)
    z = rng.standard_normal((m, 3))
    z2 = rho_ij * z[:, 0] + np.sqrt(1 - rho_ij ** 2) * z[:, 1]
    # baseline soil sample
    bi = i_s * np.exp(sig * z[:, 0] - sig ** 2 / 2)
    bj = j_s * np.exp(sig * z2 - sig ** 2 / 2)
    # post-application: soil heterogeneity plus additional variance (100% or 50% of baseline, A29)
    sp = sig * np.sqrt(1.0 + post_add)
    w = rng.standard_normal((m, 3))
    w2 = rho_ij * w[:, 0] + np.sqrt(1 - rho_ij ** 2) * w[:, 1]
    si = i_s * np.exp(sp * w[:, 0] - sp ** 2 / 2)
    sj = j_s * np.exp(sp * w2 - sp ** 2 / 2)
    sa = lognormal_sigma(app_cv)
    a = rate_t_ha * 0.1 * np.exp(sa * w[:, 2] - sa ** 2 / 2)
    pi, pj = somba_forward(a, tau, depth, si, sj, i_f, j_f)
    base = np.vstack([bi, bj]); post = np.vstack([pi, pj])
    return base.mean(1), np.cov(base), post.mean(1), np.cov(post)


def simulate_tau_hat(mom, n, i_f, j_f, rng, reps, fs_err=FS_REL_ERR):
    """tau-hat from population means of n baseline and n post samples, with feedstock error."""
    mb, cb, mp, cp = mom
    lb, lp = np.linalg.cholesky(cb / n + 1e-18 * np.eye(2)), np.linalg.cholesky(cp / n + 1e-18 * np.eye(2))
    zb, zp = rng.standard_normal((reps, 2)), rng.standard_normal((reps, 2))
    # explicit 2x2 product: numpy 2.0 with Apple Accelerate raises spurious matmul warnings
    b = mb + zb[:, :1] * lb[:, 0] + zb[:, 1:] * lb[:, 1]
    p = mp + zp[:, :1] * lp[:, 0] + zp[:, 1:] * lp[:, 1]
    fi = i_f * (1 + fs_err * rng.standard_normal(reps))
    fj = j_f * (1 + fs_err * rng.standard_normal(reps))
    return somba_tau(p[:, 0], p[:, 1], b[:, 0], b[:, 1], fi, fj), p[:, 0] - b[:, 0], np.sqrt(cb[0, 0] / n + cp[0, 0] / n)


def run_sweep(cfg, rng):
    i_f, j_f = feedstock_endmember()
    rates = [1, 20, 40, 80, 100]
    taus = [0.0, 0.1, 0.25, 0.5, 0.75, 1.0]
    cvs = [0.05, 0.10, 0.15, 0.20, 0.30]
    depths = [0.10, 0.20]
    post_adds = [1.0, 0.5]
    ns = [6, 10, 15, 20, 30, 50, 100]
    reps = 1000 if QUICK else 4000
    m = 5000 if QUICK else 20000
    rows = []
    for parent in ["basaltic", "trachytic"]:
        i_s, j_s = soil_endmember(parent)
        for rate in rates:
            for cv in cvs:
                for depth in depths:
                    for pa in post_adds:
                        moms = {t: per_sample_moments(rate, t, depth, cv, pa, i_s, j_s, i_f, j_f, rng, m) for t in taus}
                        for n in ns:
                            t0, di0, se_i = simulate_tau_hat(moms[0.0], n, i_f, j_f, rng, reps)
                            crit = np.nanpercentile(t0, 95)
                            # tracer presence: one-tailed z-test on the increase in Ti
                            delta_i = moms[0.0][2][0] - moms[0.0][0][0]
                            p_ti = float(np.mean(di0 / se_i > 1.645))
                            n_prot = protocol_n(np.sqrt((moms[0.0][1][0, 0] + moms[0.0][3][0, 0]) / 2), delta_i)
                            for t in taus:
                                th = simulate_tau_hat(moms[t], n, i_f, j_f, rng, reps)[0] if t > 0 else t0
                                ok = np.isfinite(th)
                                q = np.nanpercentile(th, [5, 50, 95])
                                rows.append(dict(parent=parent, rate_t_ha=rate, cv=cv, depth_m=depth, post_add=pa, n=n, tau=t,
                                                 power=float(np.mean(th[ok] > crit)) if t > 0 else float(np.mean(th[ok] > crit)),
                                                 tau_hat_p05=q[0], tau_hat_p50=q[1], tau_hat_p95=q[2],
                                                 tau_hat_sd=float(np.nanstd(th)), crit=crit, frac_finite=float(ok.mean()),
                                                 power_ti_presence=p_ti, n_protocol_ti=n_prot))
    return pd.DataFrame(rows), (i_f, j_f)


def contrast_table(rng, i_f, j_f, nd=20000):
    """Tracer and cation contrast (feedstock / soil) under prior soil uncertainty, as classes."""
    tp = load_private_feedstock()["trace_prior_ppm"]
    out = []
    for parent in ["basaltic", "trachytic"]:
        s = sample_soil_endmembers(parent, nd, rng)
        cons = {"Ti": i_f / s["i_s"], "Ca+Mg": j_f / s["j_s"]}
        for el in ["Zr", "Nb", "Th"]:
            r = _table_row("andosol", PARENT_ROWS[parent][el])
            soil = rng.uniform(float(r["low"]), float(r["high"]), nd) * s["enrich"] * (1 - s["om"])
            lo, mo, hi = tp[el]
            cons[el] = rng.triangular(lo, mo, hi, nd) / soil
        for el, c in cons.items():
            q = np.percentile(c, [5, 50, 95])
            out.append(dict(parent=parent, element=el, contrast_p05=round(q[0], 1), contrast_p50=round(q[1], 1), contrast_p95=round(q[2], 1),
                            p_above_5=round(float(np.mean(c >= 5)), 2), p_below_1=round(float(np.mean(c < 1)), 2)))
    return pd.DataFrame(out)


def min_detectable_tau(df, power=0.8):
    """Smallest tau with power >= 0.8 (linear interpolation on the tau grid); NaN if never."""
    rows = []
    keys = ["parent", "rate_t_ha", "cv", "depth_m", "post_add", "n"]
    for k, g in df[df.tau > 0].groupby(keys):
        g = g.sort_values("tau")
        t, p = g.tau.values, g.power.values
        md = np.nan
        for a in range(len(t)):
            if p[a] >= power:
                md = t[a] if a == 0 else t[a - 1] + (power - p[a - 1]) * (t[a] - t[a - 1]) / (p[a] - p[a - 1])
                break
        rows.append(dict(zip(keys, k), mdtau=md))
    return pd.DataFrame(rows)


def prior_power(rng, i_f, j_f, n_draw=600, design=None):
    """Power at the design point across prior soil compositions (what tracer screening resolves)."""
    design = design or dict(rate=40, tau=0.25, depth=0.10, cv=0.15, post_add=1.0, n=35)
    out = []
    reps = 400 if QUICK else 800
    for parent in ["basaltic", "trachytic"]:
        s = sample_soil_endmembers(parent, n_draw, rng)
        for k in range(n_draw):
            m0 = per_sample_moments(design["rate"], 0.0, design["depth"], design["cv"], design["post_add"], s["i_s"][k], s["j_s"][k], i_f, j_f, rng, 4000)
            m1 = per_sample_moments(design["rate"], design["tau"], design["depth"], design["cv"], design["post_add"], s["i_s"][k], s["j_s"][k], i_f, j_f, rng, 4000)
            t0 = simulate_tau_hat(m0, design["n"], i_f, j_f, rng, reps)[0]
            t1 = simulate_tau_hat(m1, design["n"], i_f, j_f, rng, reps)[0]
            crit = np.nanpercentile(t0, 95)
            out.append(dict(parent=parent, contrast_ti=i_f / s["i_s"][k], contrast_camg=j_f / s["j_s"][k],
                            enrich=s["enrich"][k], om=s["om"][k], retained=s["retained"][k], tio2_parent=s["tio2"][k],
                            power=float(np.mean(t1[np.isfinite(t1)] > crit)), se_tau=float(np.nanstd(t1))))
    return pd.DataFrame(out)


def sensitivity_slice(rng, i_f, j_f):
    """Minimum detectable tau at 100 t/ha, 30 samples, CV 15%, 0-10 cm, for the assumptions
    that most affect it: tracer-cation correlation, spreading CV and feedstock error (A29, A30)."""
    taus = np.linspace(0.1, 1.0, 10)
    reps = 1000 if QUICK else 3000
    out = []
    for parent in ["basaltic", "trachytic"]:
        i_s, j_s = soil_endmember(parent)
        for rho in [0.0, 0.5, 0.8]:
            for acv in [0.0, 0.15, 0.30]:
                for fe in [0.05, 0.10]:
                    m0 = per_sample_moments(100, 0.0, 0.10, 0.15, 1.0, i_s, j_s, i_f, j_f, rng, 8000, rho, acv)
                    t0 = simulate_tau_hat(m0, 30, i_f, j_f, rng, reps, fe)[0]
                    crit = np.nanpercentile(t0, 95)
                    pw = []
                    for t in taus:
                        m1 = per_sample_moments(100, t, 0.10, 0.15, 1.0, i_s, j_s, i_f, j_f, rng, 8000, rho, acv)
                        th = simulate_tau_hat(m1, 30, i_f, j_f, rng, reps, fe)[0]
                        pw.append(float(np.mean(th[np.isfinite(th)] > crit)))
                    pw = np.array(pw)
                    k = np.argmax(pw >= 0.8) if (pw >= 0.8).any() else None
                    md = np.nan if k is None else (taus[k] if k == 0 else taus[k - 1] + (0.8 - pw[k - 1]) * (taus[k] - taus[k - 1]) / (pw[k] - pw[k - 1]))
                    out.append(dict(parent=parent, rho_ij=rho, app_cv=acv, fs_rel_err=fe, mdtau=round(md * 20) / 20 if np.isfinite(md) else np.nan))
    return pd.DataFrame(out)


def appendix3_samples():
    """Protocol Appendix 3 soil sampling densities applied to this trial layout."""
    plot_ha = 0.64
    per_treatment_ha = 4 * plot_ha
    rows = [
        dict(design="3-plot, control or treatment plots", density_ha_per_sample=0.075, area_ha=per_treatment_ha,
             samples=int(np.ceil(per_treatment_ha / 0.075))),
        dict(design="3-plot, deployment area (10 ha)", density_ha_per_sample=2.85, area_ha=10.0, samples=int(np.ceil(10 / 2.85))),
        dict(design="2-plot, any plot", density_ha_per_sample=1.0, area_ha=per_treatment_ha, samples=int(np.ceil(per_treatment_ha / 1.0))),
        dict(design="Protocol example: 25 ha control (3-plot)", density_ha_per_sample=0.075, area_ha=25.0, samples=int(np.ceil(25 / 0.075))),
    ]
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------------------
def figures(df, md, pp, ct):
    import matplotlib.pyplot as plt
    style()
    # power against rate
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0), sharey=True)
    for ax, parent in zip(axes, ["basaltic", "trachytic"]):
        for k, t in enumerate([0.25, 0.5, 1.0]):
            g = df[(df.parent == parent) & (df.cv == 0.15) & (df.depth_m == 0.10) & (df.post_add == 1.0) & (df.n == 30) & (df.tau == t)]
            ax.plot(g.rate_t_ha, g.power, LINESTYLES[k], marker=MARKERS[k], label=f"tau = {t}")
        ax.axhline(0.8, color="0.5", lw=0.8)
        ax.set_title(f"{parent} soil parent"); ax.set_xlabel("Application rate (t/ha)")
    axes[0].set_ylabel("Power (one-tailed, alpha 0.05)"); axes[0].legend()
    fig.suptitle("Model 1: chance of detecting dissolution with Ti as tracer (30 samples, CV 15%, 0-10 cm)", fontsize=9)
    savefig(fig, "fig_m1_power_vs_rate.png")
    # minimum detectable tau against n
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0), sharey=True)
    for ax, parent in zip(axes, ["basaltic", "trachytic"]):
        for k, rate in enumerate([20, 40, 100]):
            g = md[(md.parent == parent) & (md.rate_t_ha == rate) & (md.cv == 0.15) & (md.depth_m == 0.10) & (md.post_add == 1.0)]
            ax.plot(g.n, g.mdtau, LINESTYLES[k], marker=MARKERS[k], label=f"{rate} t/ha")
        ax.set_xscale("log"); ax.set_title(f"{parent} soil parent"); ax.set_xlabel("Samples per treatment and round")
        ax.set_xticks([6, 10, 20, 30, 50, 100]); ax.set_xticklabels(["6", "10", "20", "30", "50", "100"])
        ax.minorticks_off(); ax.set_xlim(5, 120); ax.set_ylim(0, 1.02)
    axes[0].set_ylabel("Minimum detectable tau (80% power)"); axes[0].legend()
    fig.suptitle("Model 1: smallest dissolution fraction detectable (missing points: not detectable even at tau = 1)", fontsize=9)
    savefig(fig, "fig_m1_mdtau_vs_n.png")
    # prior power distribution
    fig, ax = plt.subplots(figsize=(4.6, 3.0))
    for k, parent in enumerate(["basaltic", "trachytic"]):
        g = pp[pp.parent == parent].sort_values("power")
        ax.plot(g.power.values, np.linspace(0, 1, len(g)), LINESTYLES[k], label=parent)
    ax.axvline(0.8, color="0.5", lw=0.8)
    ax.set_xlabel("Power to detect tau = 0.25 at 40 t/ha, 35 samples"); ax.set_ylabel("Cumulative share of prior soils")
    ax.legend(); ax.set_title("Model 1: power depends on the unknown soil tracer level", fontsize=9)
    savefig(fig, "fig_m1_prior_power.png")


def main():
    cfg = load_config()
    rng = np.random.default_rng(cfg["meta"]["seed"] + 1)
    df, (i_f, j_f) = run_sweep(cfg, rng)
    md = min_detectable_tau(df)
    ct = contrast_table(rng, i_f, j_f)
    pp = prior_power(rng, i_f, j_f, n_draw=150 if QUICK else 600)
    a3 = appendix3_samples()
    sens = sensitivity_slice(rng, i_f, j_f)
    sens.to_csv(OUT / "model1_sensitivity_mdtau.csv", index=False)
    # private, full precision (used by Model 4 and the explorer builder)
    df.to_csv(PRIVATE / "model1_sweep_full.csv", index=False)
    pp.to_csv(PRIVATE / "model1_prior_power.csv", index=False)
    # tracked, rounded
    pub = df[df.tau.isin([0.25, 0.5, 1.0])][["parent", "rate_t_ha", "cv", "depth_m", "post_add", "n", "tau", "power", "power_ti_presence"]].copy()
    pub["power"] = (pub.power * 20).round() / 20
    pub["power_ti_presence"] = (pub.power_ti_presence * 20).round() / 20
    pub.to_csv(OUT / "model1_power.csv", index=False)
    mdp = md.copy(); mdp["mdtau"] = (mdp.mdtau * 20).round() / 20
    mdp.to_csv(OUT / "model1_min_detectable_tau.csv", index=False)
    ct.to_csv(OUT / "model1_tracer_contrast.csv", index=False)
    a3.to_csv(OUT / "model1_appendix3_samples.csv", index=False)
    figures(df, md, pp, ct)

    def mdt(parent, rate, n, cv=0.15):
        v = md[(md.parent == parent) & (md.rate_t_ha == rate) & (md.n == n) & (md.cv == cv) & (md.depth_m == 0.10) & (md.post_add == 1.0)].mdtau
        return None if v.empty or np.isnan(v.iloc[0]) else round(float(v.iloc[0]), 2)

    def pw(parent, rate, n, tau, cv=0.15):
        v = df[(df.parent == parent) & (df.rate_t_ha == rate) & (df.n == n) & (df.cv == cv) & (df.depth_m == 0.10) & (df.post_add == 1.0) & (df.tau == tau)].power
        return round(float(v.iloc[0]), 2)

    res = {
        "mdtau_basaltic_40t_n30": mdt("basaltic", 40, 30), "mdtau_trachytic_40t_n30": mdt("trachytic", 40, 30),
        "mdtau_basaltic_100t_n30": mdt("basaltic", 100, 30), "mdtau_trachytic_100t_n30": mdt("trachytic", 100, 30),
        "mdtau_basaltic_1t_n100": mdt("basaltic", 1, 100), "mdtau_trachytic_1t_n100": mdt("trachytic", 1, 100),
        "power_tau025_basaltic_40t_n30": pw("basaltic", 40, 30, 0.25), "power_tau025_trachytic_40t_n30": pw("trachytic", 40, 30, 0.25),
        "power_tau05_basaltic_100t_n30": pw("basaltic", 100, 30, 0.5), "power_tau05_trachytic_100t_n30": pw("trachytic", 100, 30, 0.5),
        "prior_power_share_ge80_basaltic": round(float((pp[pp.parent == "basaltic"].power >= 0.8).mean()), 2),
        "prior_power_share_ge80_trachytic": round(float((pp[pp.parent == "trachytic"].power >= 0.8).mean()), 2),
        "ti_contrast_p50_basaltic": float(ct[(ct.parent == "basaltic") & (ct.element == "Ti")].contrast_p50.iloc[0]),
        "ti_contrast_p50_trachytic": float(ct[(ct.parent == "trachytic") & (ct.element == "Ti")].contrast_p50.iloc[0]),
        "appendix3_samples_per_treatment": int(a3.samples.iloc[0]),
        "mdtau_100t_trachytic_range_sens": [float(sens[sens.parent == "trachytic"].mdtau.min()), float(sens[sens.parent == "trachytic"].mdtau.max())],
        "mdtau_100t_basaltic_range_sens": [float(sens[sens.parent == "basaltic"].mdtau.min()), float(sens[sens.parent == "basaltic"].mdtau.max())],
        "fs_rel_err": FS_REL_ERR, "app_cv": APP_CV, "rho_ij": RHO_IJ,
    }
    update_results("model1", res, replace=True)
    print("Model 1 done:", res)


if __name__ == "__main__":
    main()
