"""Trial statistics: can the planned plot trial show a weathering signal, with which test, and where
does the variance come from?

PLANNING MODEL ONLY. No field data exist. Every power below comes from simulated trials.

The protocol test (Isometric EW v1.3, Section 10.1.3, R-GHTQ-1) is the primary one: for soil-based
quantification, a statistically significant decrease of base cations between the beginning and the
end of a reporting period, one-tailed, alpha 0.05. It is run here as a paired t-test on plot means
(the plot is the experimental unit; cores are subsamples). Everything else is supplementary (D8):
a core-pooled t-test and Mann-Whitney test (what a project might do, but pseudo-replicated when
plots differ), the Wilcoxon signed-rank test on plots, randomised-block ANOVA with Holm-adjusted
contrasts against the control, MANOVA (Pillai's trace) on three sum-based soil responses, a linear
mixed model on cores (small check only; in a balanced design it matches the plot-mean ANOVA), and a
variance-components breakdown. A 2x2 rock x biochar layout tests whether a biochar boost to weathering
(the best case of the prior) could be seen as an interaction.

Simulated world: Model 1's soil mass-balance forward model and per-core heterogeneity give Ca+Mg in
the 0-10 cm layer; Model 2's PHREEQC column gives how much rock dissolved, how much of it stayed on the
exchange sites of the 0-10 cm cell (which a total-element mass balance cannot see as a loss), and the
pH and base saturation of rock, lime, biochar and control plots. Responses are changes from just
after spreading (start of the reporting period) to year t.

NDA (D11): only powers, p-value summaries and sums over cations are written; no per-cation effects.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd
from scipy import stats

from common import OUT, load_config, savefig, style, update_results, LINESTYLES, MARKERS
import model1_detectability as m1

QUICK = os.environ.get("ERW_QUICK") == "1"
YEARS = [1, 3, 5, 10]
DEPTH = 0.10
RESP = ["d_camg", "d_ph", "d_bs"]
RESP_LABEL = {"d_camg": "Total Ca+Mg (0-10 cm)", "d_ph": "pH (0-10 cm)", "d_bs": "Base saturation (0-10 cm)"}
DIRECTION = {"d_camg": -1, "d_ph": 1, "d_bs": 1}     # expected sign of the rock effect on the change

# treatments: rock t/ha, and which Model 2 / rock-char run supplies pH and base saturation
TREATMENTS = {
    "control": dict(rate=0.0, src="control"), "no_rock": dict(rate=0.0, src="control"), "lime": dict(rate=0.0, src="lime"),
    "rock_20": dict(rate=20.0, src="rock"), "rock_40": dict(rate=40.0, src="rock"), "rock_80": dict(rate=80.0, src="rock"),
    "rock_100": dict(rate=100.0, src="rock"), "biochar": dict(rate=0.0, src="biochar"),
    "rock_40_biochar": dict(rate=40.0, src="rock_biochar"),
}
LAYOUTS = {   # name: (treatments, blocks, plot side m)
    "planned_5x4_80m": (["control", "no_rock", "lime", "rock_40", "rock_100"], 4, 80),
    "fits_10ha_4x3_80m": (["control", "lime", "rock_40", "rock_100"], 3, 80),
    "earlier_rates_4x4_80m": (["control", "rock_20", "rock_40", "rock_80"], 4, 80),
    "small_plots_5x6_48m": (["control", "no_rock", "lime", "rock_40", "rock_100"], 6, 48),
    "biochar_2x2_4blocks_48m": (["control", "biochar", "rock_40", "rock_40_biochar"], 4, 48),
}
ROCKS = ("rock_20", "rock_40", "rock_80", "rock_100", "rock_40_biochar")


# ---------------------------------------------------------------------------------------
# Truth from Models 1 and 2
# ---------------------------------------------------------------------------------------
def truth_tables(cfg):
    """Per treatment and year: SOMBA-visible dissolution in 0-10 cm, pH and base saturation (cell 1)."""
    import model2_cation_fate as m2
    top = m2.central_params(cfg)["top"]
    cec7, rho, bs0 = float(top["cec7"]), float(top["rho_b"]), float(top["bs"])
    sites_c1 = cec7 / 100.0 * rho * 1000.0 * DEPTH * 1e4            # eq/ha of exchange sites in the 0-10 cm cell
    g = pd.read_csv(OUT / "model2_scenarios.csv")
    g = g[(g.land_use == "pasture") & (g.pco2_ppm == 4000) & (g.n_kg_ha == 50)]
    rc = pd.read_csv(OUT / "rockchar_phreeqc.csv")
    ph0 = float(g.ph_top0.iloc[0])

    def visible_tau(d):
        pot = d.release / d.release_frac.clip(lower=1e-9)
        kept = (d.bs_c1 - d.bs_ctrl_c1) * sites_c1
        return ((d.release - kept) / pot).clip(lower=0.0).clip(upper=d.release_frac)

    rows = []
    for y in YEARS:
        gy = g[g.year == y].set_index("rate_t_ha")
        ctrl = dict(ph=float(gy.ph_ctrl_c1.iloc[0]), bs=float(gy.bs_ctrl_c1.iloc[0]))
        rock = {r: dict(tau=float(visible_tau(gy.loc[[r]]).iloc[0]), ph=float(gy.loc[r, "ph_c1"]), bs=float(gy.loc[r, "bs_c1"]))
                for r in (1.0, 40.0, 100.0)}
        ry = rc[(rc.year == y) & (rc.product_t_ha == 40.0)].set_index("scenario")
        lime = ry.loc["rock_lime"]
        bb = ry.loc["rock_biochar_best"]
        for name, t in TREATMENTS.items():
            if t["src"] == "control":
                v = dict(tau=0.0, ph=ctrl["ph"], bs=ctrl["bs"])
            elif t["src"] == "lime":
                v = dict(tau=0.0, ph=float(lime.ph_ctrl_c1), bs=float(lime.bs_ctrl_c1))
            elif t["src"] == "biochar":
                v = dict(tau=0.0, ph=float(bb.ph_ctrl_c1), bs=float(bb.bs_ctrl_c1))
            elif t["src"] == "rock_biochar":
                v = dict(tau=float(visible_tau(ry.loc[["rock_biochar_best"]]).iloc[0]), ph=float(bb.ph_c1), bs=float(bb.bs_c1))
            else:   # rock: interpolate in rate between the Model 2 runs (0, 1, 40, 100 t/ha)
                rr = np.array([0.0, 1.0, 40.0, 100.0])
                v = {k: float(np.interp(t["rate"], rr, [0.0 if k == "tau" else ctrl[k]] + [rock[r][k] for r in (1.0, 40.0, 100.0)]))
                     for k in ("tau", "ph", "bs")}
                v["tau"] = float(np.interp(t["rate"], rr[1:], [rock[r]["tau"] for r in (1.0, 40.0, 100.0)])) if t["rate"] >= 1 else 0.0
            rows.append(dict(treatment=name, year=y, rate=t["rate"], tau_visible=v["tau"], ph_end=v["ph"], bs_end=v["bs"],
                             ph0=ph0, bs0=bs0))
    return pd.DataFrame(rows)


def core_sd_camg(cfg, rate, tau, rng):
    """Core-to-core standard deviation of total Ca+Mg (mol/kg) from Model 1's per-sample simulator."""
    i_f, j_f = m1.feedstock_endmember()
    i_s, j_s = m1.soil_endmember("basaltic")
    cv = float(m1._table_row("andosol", "Soil heterogeneity used in sweeps (CV)")["value"])
    mb, cb, mp, cp = m1.per_sample_moments(rate, tau, DEPTH, cv, 1.0, i_s, j_s, i_f, j_f, rng, m=20000)
    return float(np.sqrt(cb[1, 1] if rate == 0 else cp[1, 1]))


# ---------------------------------------------------------------------------------------
# Simulated trials (vectorised over simulations)
# ---------------------------------------------------------------------------------------
def simulate(cfg, truth, layout, year, var_ratio, n_sim, rng, cores=None, blocks=None):
    trts, b_default, _ = LAYOUTS[layout]
    B = blocks or b_default
    nc = cores or int(cfg["design"]["individual_cores_per_plot"])
    st = cfg["statistics"]
    i_f, j_f = m1.feedstock_endmember()
    i_s, j_s = m1.soil_endmember("basaltic")
    K = len(trts)
    tr = truth[truth.year == year].set_index("treatment")
    Y = np.zeros((n_sim, K, B, 3))
    cores_start, cores_end = {}, {}
    for k, name in enumerate(trts):
        t = tr.loc[name]
        rate = float(t.rate)
        a = rate * 0.1 * np.exp(st["plot_app_cv"] * rng.standard_normal((n_sim, B)) - st["plot_app_cv"] ** 2 / 2)
        tau_p = np.clip(t.tau_visible * np.exp(st["plot_tau_cv"] * rng.standard_normal((n_sim, B)) - st["plot_tau_cv"] ** 2 / 2), 0, 1)
        _, j0 = m1.somba_forward(a, 0.0, DEPTH, i_s, j_s, i_f, j_f)
        _, j1 = m1.somba_forward(a, tau_p, DEPTH, i_s, j_s, i_f, j_f)
        sd0, sd1 = SD_CACHE[(rate, 0.0)], SD_CACHE[(rate, round(float(t.tau_visible), 4))]
        # cores: plot mean + core noise; plot x time noise (does not cancel in a change) on top
        c0 = j0[..., None] + sd0 * rng.standard_normal((n_sim, B, nc))
        c1 = j1[..., None] + sd1 * rng.standard_normal((n_sim, B, nc))
        sp = np.sqrt(var_ratio) * 0.5 * (sd0 + sd1)
        c1 = c1 + (sp * rng.standard_normal((n_sim, B)))[..., None]
        cores_start[name], cores_end[name] = c0, c1
        Y[:, k, :, 0] = c1.mean(-1) - c0.mean(-1)
        resp_scale = np.exp(st["plot_tau_cv"] * rng.standard_normal((n_sim, B)) - st["plot_tau_cv"] ** 2 / 2)
        for r, (end, start, sd) in enumerate([(t.ph_end, t.ph0, st["core_sd_ph"]), (t.bs_end, t.bs0, st["core_sd_bs"])], start=1):
            ctrl_end = float(tr.loc["control"].ph_end if r == 1 else tr.loc["control"].bs_end)
            eff = ctrl_end + resp_scale * (end - ctrl_end) - start
            noise = sd * np.sqrt(2.0 / nc) * rng.standard_normal((n_sim, B)) + np.sqrt(var_ratio) * sd * rng.standard_normal((n_sim, B))
            Y[:, k, :, r] = eff + noise
    # permanent block and plot differences cancel in a change from the same plots; no block x time effect is
    # simulated, so the block term only costs degrees of freedom here (A35)
    return trts, Y, cores_start, cores_end, nc


def rcbd(Y):
    """Two-way randomised-block ANOVA without interaction, vectorised over simulations (and responses)."""
    S, K, B = Y.shape[:3]
    m = Y.mean(axis=(1, 2), keepdims=True)
    mk = Y.mean(axis=2, keepdims=True)
    mb = Y.mean(axis=1, keepdims=True)
    resid = Y - mk - mb + m
    sse = (resid ** 2).sum(axis=(1, 2))
    sst = B * ((mk - m) ** 2).sum(axis=(1, 2))
    df_t, df_e = K - 1, (K - 1) * (B - 1)
    F = (sst / df_t) / (sse / df_e)
    return stats.f.sf(F, df_t, df_e), sse / df_e, mk[:, :, 0], df_e


def holm(p):
    """Holm step-down adjustment along the last axis."""
    order = np.argsort(p, axis=-1)
    ps = np.take_along_axis(p, order, axis=-1)
    m = p.shape[-1]
    adj = np.maximum.accumulate(np.minimum(ps * (m - np.arange(m)), 1.0), axis=-1)
    out = np.empty_like(adj)
    np.put_along_axis(out, order, adj, axis=-1)
    return out


def pillai(Y):
    """MANOVA, Pillai's trace for treatment in a randomised-block layout; F approximation. Y: (S, K, B, p)."""
    S, K, B, P = Y.shape
    m = Y.mean(axis=(1, 2), keepdims=True)
    mk = Y.mean(axis=2, keepdims=True)
    mb = Y.mean(axis=1, keepdims=True)
    R = (Y - mk - mb + m).reshape(S, K * B, P)
    E = np.einsum("sni,snj->sij", R, R)
    D = (mk - m)[:, :, 0, :]
    H = B * np.einsum("ski,skj->sij", D, D)
    V = np.trace(np.linalg.solve(H + E, H), axis1=1, axis2=2)
    q, v = K - 1, (K - 1) * (B - 1)
    s = min(P, q)
    mm, nn = (abs(P - q) - 1) / 2.0, (v - P - 1) / 2.0
    F = (2 * nn + s + 1) / (2 * mm + s + 1) * V / np.clip(s - V, 1e-12, None)
    return stats.f.sf(F, s * (2 * mm + s + 1), s * (2 * nn + s + 1)), V


def signed_rank_null(n):
    """Exact null distribution of the Wilcoxon signed-rank W+ for n pairs: P(W+ >= w)."""
    counts = np.zeros(n * (n + 1) // 2 + 1)
    counts[0] = 1
    for r in range(1, n + 1):
        counts[r:] = counts[r:] + counts[:-r].copy()
    return np.cumsum(counts[::-1])[::-1] / 2 ** n


def power_tests(cfg, truth, layout, year, var_ratio, n_sim, rng, cores=None, blocks=None):
    trts, Y, c0, c1, nc = simulate(cfg, truth, layout, year, var_ratio, n_sim, rng, cores, blocks)
    a = float(cfg["statistics"]["alpha"])
    K, B = Y.shape[1], Y.shape[2]
    rows = []
    base = dict(layout=layout, year=year, var_ratio=var_ratio, blocks=B, cores=nc)
    p_anova, mse, means, df_e = rcbd(np.moveaxis(Y, 3, 0).reshape(-1, K, B))
    p_anova = p_anova.reshape(3, -1)
    mse, means = mse.reshape(3, -1), means.reshape(3, -1, K)
    for r, resp in enumerate(RESP):
        rows.append(dict(**base, test="RCBD ANOVA (treatment F-test)", response=resp, contrast="all treatments",
                         power=float(np.mean(p_anova[r] < a))))
    ci = trts.index("control")
    rock_idx = [i for i, t in enumerate(trts) if t in ROCKS]
    null_w = signed_rank_null(B)
    for r, resp in enumerate(RESP):
        sign = DIRECTION[resp]
        if rock_idx:
            tstat = sign * (means[r][:, rock_idx] - means[r][:, [ci]]) / np.sqrt(2 * mse[r][:, None] / B)
            p_one = stats.t.sf(tstat, df_e)
            p_holm = holm(p_one)
            for j, i in enumerate(rock_idx):
                rows.append(dict(**base, test="Holm-adjusted contrast vs control (one-sided)", response=resp, contrast=trts[i],
                                 power=float(np.mean(p_holm[:, j] < a))))
    for i in rock_idx:
        name = trts[i]
        d = -Y[:, i, :, 0]                                   # decrease of Ca+Mg in each plot
        t_pl = d.mean(1) / (d.std(1, ddof=1) / np.sqrt(B))
        rows.append(dict(**base, test="Protocol: one-tailed paired t-test on plot means", response="d_camg", contrast=name,
                         power=float(np.mean(stats.t.sf(t_pl, B - 1) < a))))
        x0, x1 = c0[name].reshape(n_sim, -1), c1[name].reshape(n_sim, -1)
        tw = stats.ttest_ind(x0, x1, axis=1, equal_var=False, alternative="greater")
        rows.append(dict(**base, test="Core-pooled one-tailed Welch t-test (pseudo-replicated)", response="d_camg", contrast=name,
                         power=float(np.mean(tw.pvalue < a))))
        mw = stats.mannwhitneyu(x0, x1, axis=1, alternative="greater", method="asymptotic")
        rows.append(dict(**base, test="Core-pooled Mann-Whitney (pseudo-replicated)", response="d_camg", contrast=name,
                         power=float(np.mean(mw.pvalue < a))))
        ranks = stats.rankdata(np.abs(d), axis=1)
        wplus = np.where(d > 0, ranks, 0).sum(1).astype(int)
        rows.append(dict(**base, test="Wilcoxon signed-rank on plot changes (one-sided)", response="d_camg", contrast=name,
                         power=float(np.mean(null_w[wplus] < a))))
    p_man, _ = pillai(Y)
    rows.append(dict(**base, test="MANOVA, Pillai's trace (Ca+Mg, pH, base saturation)", response="all three", contrast="all treatments",
                     power=float(np.mean(p_man < a))))
    if "rock_40_biochar" in trts and "biochar" in trts:
        g = {t: trts.index(t) for t in ("control", "biochar", "rock_40", "rock_40_biochar")}
        for r, resp in enumerate(RESP):
            inter = means[r][:, g["rock_40_biochar"]] - means[r][:, g["rock_40"]] - means[r][:, g["biochar"]] + means[r][:, g["control"]]
            tstat = DIRECTION[resp] * inter / np.sqrt(4 * mse[r] / B)
            rows.append(dict(**base, test="Rock x biochar interaction (one-sided, best-case biochar)", response=resp,
                             contrast="interaction", power=float(np.mean(stats.t.sf(tstat, df_e) < a))))
    return rows, Y


def variance_components(cfg, truth, n_sim, rng, layout="planned_5x4_80m", year=5, var_ratio=0.25):
    """How well a trial identifies its own variance components: method-of-moments estimates of the
    between-plot share of the change in Ca+Mg, against the value used to simulate it."""
    trts, Y, c0, c1, nc = simulate(cfg, truth, layout, year, var_ratio, n_sim, rng)
    K, B = Y.shape[1], Y.shape[2]
    _, mse, _, _ = rcbd(Y[..., 0])
    within = np.mean([(c0[t].var(axis=2, ddof=1) + c1[t].var(axis=2, ddof=1)).mean(axis=1) for t in trts], axis=0) / nc
    plot_var = np.maximum(mse - within, 0.0)
    share = plot_var / (plot_var + within * nc / 2.0)
    true_share = var_ratio / (var_ratio + 1.0)
    return dict(layout=layout, year=year, var_ratio=var_ratio, true_between_plot_share=round(true_share, 3),
                est_share_p10=round(float(np.percentile(share, 10)), 3), est_share_p50=round(float(np.median(share)), 3),
                est_share_p90=round(float(np.percentile(share, 90)), 3), p_share_zero=round(float(np.mean(share == 0)), 3))


def mixed_model_check(cfg, truth, n_fit, rng, layout="fits_10ha_4x3_80m", year=10, var_ratio=0.25):
    """Small check: core-level linear mixed model (random plot intercept) against the plot-mean RCBD contrast."""
    import warnings
    import statsmodels.formula.api as smf
    trts, Y, c0, c1, nc = simulate(cfg, truth, layout, year, var_ratio, n_fit, rng)
    B = Y.shape[2]
    _, mse, means, df_e = rcbd(Y[..., 0])
    ci, ri = trts.index("control"), trts.index("rock_100")
    p_plot = stats.t.sf(-(means[:, ri] - means[:, ci]) / np.sqrt(2 * mse / B), df_e)
    rows = []
    for s in range(n_fit):
        recs = []
        for t in trts:
            for b in range(B):
                for time, arr in ((0, c0[t]), (1, c1[t])):
                    for v in arr[s, b]:
                        recs.append(dict(y=v, trt=t, block=b, time=time, plot=f"{t}_{b}"))
        df = pd.DataFrame(recs)
        df["trt"] = pd.Categorical(df.trt, categories=trts)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            fit = smf.mixedlm("y ~ C(trt) * C(time) + C(block)", df, groups=df["plot"]).fit(reml=True)
        name = "C(trt)[T.rock_100]:C(time)[T.1]"
        z = fit.params[name] / fit.bse[name]
        rows.append(dict(sim=s, p_mixed=float(stats.norm.cdf(z)), p_plot_mean=float(p_plot[s])))
    return pd.DataFrame(rows)


def feasibility(cfg):
    area = float(cfg["design"]["area_ha"]) * 1e4
    alley = float(cfg["statistics"]["alley_m"])
    rows = []
    for side in cfg["statistics"]["plot_sides_m"]:
        fit = int(area // (side + alley) ** 2)
        for name, (trts, B, s) in LAYOUTS.items():
            if s == side:
                rows.append(dict(layout=name, plot_side_m=side, plot_ha=round(side ** 2 / 1e4, 2), plots_needed=len(trts) * B,
                                 plots_fit_upper_bound=fit, fits=len(trts) * B <= fit,
                                 area_needed_ha=round(len(trts) * B * (side + alley) ** 2 / 1e4, 1)))
        rows.append(dict(layout=f"any ({side} m plots)", plot_side_m=side, plot_ha=round(side ** 2 / 1e4, 2), plots_needed=np.nan,
                         plots_fit_upper_bound=fit, fits=np.nan, area_needed_ha=np.nan))
    return pd.DataFrame(rows)


SD_CACHE: dict = {}


def fill_sd_cache(cfg, truth, rng):
    for _, t in truth.iterrows():
        for tau in (0.0, round(float(t.tau_visible), 4)):
            key = (float(t.rate), tau)
            if key not in SD_CACHE:
                SD_CACHE[key] = core_sd_camg(cfg, float(t.rate), tau, rng)


def figures(pw, alloc):
    import matplotlib.pyplot as plt
    style()
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for a_, contrast in zip(ax, ("rock_40", "rock_100")):
        sub = pw[(pw.layout == "planned_5x4_80m") & (pw.var_ratio == 0.25) & (pw.contrast == contrast)]
        tests = [("Protocol: one-tailed paired t-test on plot means", "d_camg"),
                 ("Core-pooled one-tailed Welch t-test (pseudo-replicated)", "d_camg"),
                 ("Holm-adjusted contrast vs control (one-sided)", "d_camg"),
                 ("Holm-adjusted contrast vs control (one-sided)", "d_bs"),
                 ("Holm-adjusted contrast vs control (one-sided)", "d_ph")]
        for i, (tname, resp) in enumerate(tests):
            s = sub[(sub.test == tname) & (sub.response == resp)].sort_values("year")
            lab = tname.split(" (")[0].replace("Protocol: ", "Protocol ") + ("" if resp == "d_camg" else f", {RESP_LABEL[resp]}")
            a_.plot(s.year, s.power, LINESTYLES[i % 4], marker=MARKERS[i], color="black", label=lab)
        a_.axhline(0.8, color="0.6", lw=0.8)
        a_.set(xlabel="Years after spreading (end of reporting period)", title=f"{contrast.replace('_', ' ')} t/ha, 5 treatments x 4 blocks",
               ylim=(0, 1.02))
    ax[0].set_ylabel("Power (share of simulated trials significant)")
    ax[0].legend(fontsize=6.5, loc="upper left")
    savefig(fig, "fig_stats_power.png")

    fig, ax = plt.subplots(figsize=(5.5, 3.6))
    for i, nc in enumerate(sorted(alloc.cores.unique())):
        s = alloc[alloc.cores == nc].sort_values("blocks")
        ax.plot(s.blocks, s.power, LINESTYLES[i % 4], marker=MARKERS[i], color="black", label=f"{nc} cores per plot")
    ax.axhline(0.8, color="0.6", lw=0.8)
    ax.set(xlabel="Blocks (plots per treatment)", ylabel="Power, base saturation contrast", ylim=(0, 1.02),
           title="Rock 40 t/ha vs control after 1 year: blocks against cores")
    ax.legend()
    savefig(fig, "fig_stats_allocation.png")


def main():
    cfg = load_config()
    rng = np.random.default_rng(int(cfg["meta"]["seed"]) + 81)
    n_sim = 100 if QUICK else int(cfg["statistics"]["n_sim_power"])
    truth = truth_tables(cfg)
    fill_sd_cache(cfg, truth, rng)
    rows = []
    for layout in LAYOUTS:
        for year in YEARS:
            for vr in cfg["statistics"]["plot_var_ratio"]:
                r, _ = power_tests(cfg, truth, layout, year, vr, n_sim, rng)
                rows += r
    pw = pd.DataFrame(rows)
    alloc = []
    for B in (3, 4, 6, 8):
        for nc in (6, 15, 30):
            r, _ = power_tests(cfg, truth, "planned_5x4_80m", 1, 0.25, n_sim, rng, cores=nc, blocks=B)
            alloc += [x for x in r if x["test"].startswith("Holm") and x["contrast"] == "rock_40" and x["response"] == "d_bs"]
    alloc = pd.DataFrame(alloc)
    vc = pd.DataFrame([variance_components(cfg, truth, n_sim, rng, var_ratio=vr) for vr in cfg["statistics"]["plot_var_ratio"]])
    mm = mixed_model_check(cfg, truth, 10 if QUICK else 30, rng)
    feas = feasibility(cfg)
    truth[["treatment", "year", "rate", "tau_visible"]].round(4).to_csv(OUT / "stats_visible_dissolution.csv", index=False)
    pw.to_csv(OUT / "stats_power.csv", index=False)
    alloc.to_csv(OUT / "stats_allocation.csv", index=False)
    vc.to_csv(OUT / "stats_variance_components.csv", index=False)
    mm.to_csv(OUT / "stats_mixed_model_check.csv", index=False)
    feas.to_csv(OUT / "stats_feasibility.csv", index=False)
    figures(pw, alloc)

    def pget(layout, test, contrast, year, resp="d_camg", vr=0.25):
        h = pw[(pw.layout == layout) & (pw.test == test) & (pw.contrast == contrast) & (pw.year == year) & (pw.response == resp) & (pw.var_ratio == vr)]
        return round(float(h.power.iloc[0]), 2) if len(h) else None

    prot = "Protocol: one-tailed paired t-test on plot means"
    hc = "Holm-adjusted contrast vs control (one-sided)"
    res = {
        "n_sim": n_sim,
        "visible_dissolution_0_10cm_rock40": {int(y): round(float(v), 3) for y, v in truth[truth.treatment == "rock_40"].set_index("year").tau_visible.items()},
        "visible_dissolution_0_10cm_rock100": {int(y): round(float(v), 3) for y, v in truth[truth.treatment == "rock_100"].set_index("year").tau_visible.items()},
        "protocol_ttest_power_planned_rock40": {y: pget("planned_5x4_80m", prot, "rock_40", y) for y in YEARS},
        "protocol_ttest_power_planned_rock100": {y: pget("planned_5x4_80m", prot, "rock_100", y) for y in YEARS},
        "holm_bs_power_planned_rock40": {y: pget("planned_5x4_80m", hc, "rock_40", y, "d_bs") for y in YEARS},
        "holm_ph_power_planned_rock40": {y: pget("planned_5x4_80m", hc, "rock_40", y, "d_ph") for y in YEARS},
        "manova_power_planned": {y: round(float(pw[(pw.layout == "planned_5x4_80m") & (pw.test.str.startswith("MANOVA")) & (pw.year == y) & (pw.var_ratio == 0.25)].power.iloc[0]), 2) for y in YEARS},
        "protocol_ttest_power_small_plots_rock40": {y: pget("small_plots_5x6_48m", prot, "rock_40", y) for y in YEARS},
        "biochar_interaction_power_y10": {r: pget("biochar_2x2_4blocks_48m", "Rock x biochar interaction (one-sided, best-case biochar)", "interaction", 10, r) for r in RESP},
        "wilcoxon_4_plots_max_power": round(float(pw[pw.test.str.startswith("Wilcoxon") & (pw.blocks == 4)].power.max()), 3),
        "plots_fit_10ha_by_side": {int(r.plot_side_m): int(r.plots_fit_upper_bound) for r in feas[feas.layout.str.startswith("any")].itertuples()},
        "variance_components": vc.to_dict("records"),
        "mixed_vs_plot_mean_same_decision": round(float(np.mean((mm.p_mixed < 0.05) == (mm.p_plot_mean < 0.05))), 2),
        "mixed_vs_plot_mean_median_abs_dp": round(float(np.median(np.abs(mm.p_mixed - mm.p_plot_mean))), 3),
    }
    update_results("trial_statistics", res, replace=True)
    print("  trial statistics done")


if __name__ == "__main__":
    main()
