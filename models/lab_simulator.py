"""Lab simulator: batch reactors, soil columns and mesocosms for São Miguel quarry basalt (anonymised).

PLANNING MODEL ONLY. No lab test has been run. Everything here predicts what a test WOULD show under
the priors, and how much each test would narrow them. Outputs feed report/lab_test_plan.md.

  Batch reactors  pH-stat, rock powder in solution. First-order release at a rate that scales with
                  10^(-order x pH). Tells us the pH order well; tells us the FIELD rate only through the
                  lab-to-field factor, which spans two orders of magnitude (white2003; A36).
  Soil columns    Model 2's PHREEQC column, irrigated with synthetic rain: three years of field drainage
                  in 16 weeks. Shows how much of the released charge stays on the exchanger and how
                  little reaches the effluent.
  Mesocosms       Model 2 at field conditions for 12 months, leachate collected at 30 cm (config
                  design.mesocosm). Release by mass balance (exchangeable change plus leachate) gives a
                  field-relevant rate.
Recalibration: observations_from_batch() turns filled lab_batch templates into observations for
update_with_field_data.py. A fake-data self-test checks that the fit recovers known parameters.
NDA: the rock's charge per kg is read from the private overlay and never written to tracked files.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
from scipy import optimize, stats

sys.path.insert(0, os.path.dirname(__file__))
import model2_cation_fate as m2  # noqa: E402
from common import FIG, OUT, PRIVATE, REPORT, load_config, load_results, prior_ppf, savefig, style, update_results  # noqa: E402

QUICK = os.environ.get("ERW_QUICK") == "1"
YEAR_D = 365.25
K_Q = {"P10": 0.10, "P50": 0.50, "P90": 0.90}


def ph_ref():
    """Reference pH of the field rate: in-situ topsoil pH at the start (Model 2 central run)."""
    return float(load_results().get("model2", {}).get("ph_top_insitu_start", 5.08))


def log10_sd(spec):
    """Standard deviation of log10 of a loguniform prior."""
    return (np.log10(spec["high"]) - np.log10(spec["low"])) / np.sqrt(12.0)


# ---------------------------------------------------------------------------------------
# batch reactors
# ---------------------------------------------------------------------------------------
def batch_fraction(log10_klab_ref, order, ph, days, ph0):
    k = 10.0 ** log10_klab_ref * 10.0 ** (-order * (np.asarray(ph, float) - ph0))
    return 1.0 - np.exp(-k * np.asarray(days, float) / YEAR_D)


def fit_batch(ph, days, frac, ph0):
    """Least squares on log release fraction; returns log10 k_lab at ph0, the pH order and their SEs."""
    ph, days, frac = (np.asarray(a, float) for a in (ph, days, frac))
    ok = frac > 0
    ph, days, frac = ph[ok], days[ok], frac[ok]

    def res(th):
        return np.log(np.clip(batch_fraction(th[0], th[1], ph, days, ph0), 1e-12, None)) - np.log(frac)

    x0 = [np.log10(np.median(-np.log(1 - np.clip(frac, 0, 0.99)) / (days / YEAR_D))), 0.4]
    r = optimize.least_squares(res, x0, bounds=([-4, -0.5], [5, 1.5]))
    dof = max(len(frac) - 2, 1)
    s2 = float(np.sum(r.fun ** 2) / dof)
    try:
        cov = s2 * np.linalg.inv(r.jac.T @ r.jac)
        se = np.sqrt(np.diag(cov))
    except np.linalg.LinAlgError:
        se = np.array([np.nan, np.nan])
    return float(r.x[0]), float(r.x[1]), float(se[0]), float(se[1])


def simulate_batch(lab, log10_klab, order, ph_list, reps, ph0, eq_kg, rng):
    """One synthetic batch data set: replicate-level and analytical lognormal noise, values below the
    limit of quantification dropped."""
    rows = []
    pot_meq_l = eq_kg * lab["batch_solid_g_per_l"]          # eq/kg x g/L = meq/L
    for ph in ph_list:
        for rep in range(reps):
            f_rep = np.exp(rng.normal(0, lab["batch_replicate_cv"]))
            for d in lab["batch_days"]:
                f = batch_fraction(log10_klab, order, ph, d, ph0) * f_rep * np.exp(rng.normal(0, lab["batch_analytical_cv"]))
                meq = f * pot_meq_l
                if meq >= lab["icp_loq_meq_l"]:
                    rows.append(dict(ph=ph, rep=rep, days=d, meq_l=meq, frac=min(f, 0.999)))
    return pd.DataFrame(rows)


def batch_prediction(cfg, eq_kg, ph0):
    lab, pr = cfg["lab"], cfg["priors"]
    rows = []
    for kq, u in K_Q.items():
        kf = float(prior_ppf(pr["diss_rate_per_yr"], u))
        for lq, ul in K_Q.items():
            lf = float(prior_ppf(pr["lab_field_factor"], ul))
            for ph in lab["batch_ph"]:
                for d in lab["batch_days"]:
                    f = float(batch_fraction(np.log10(kf * lf), 0.4, ph, d, ph0))
                    loq_ratio = f * eq_kg * lab["batch_solid_g_per_l"] / lab["icp_loq_meq_l"]
                    rows.append(dict(field_rate_quantile=kq, lab_factor_quantile=lq, ph=ph, days=d, release_frac=round(f, 4),
                                     signal_over_loq=float(f"{loq_ratio:.2g}")))
    return pd.DataFrame(rows)


def batch_design(cfg, eq_kg, ph0, rng, nsim):
    lab, pr = cfg["lab"], cfg["priors"]
    kf = float(prior_ppf(pr["diss_rate_per_yr"], 0.5))
    lf = float(prior_ppf(pr["lab_field_factor"], 0.5))
    truth = (np.log10(kf * lf), 0.4)
    sd_lf, sd_k = log10_sd(pr["lab_field_factor"]), log10_sd(pr["diss_rate_per_yr"])
    sd_order_prior = (pr["diss_ph_order"]["high"] - pr["diss_ph_order"]["low"]) / np.sqrt(12.0)
    designs = [("2 pH x 2 replicates", [4.0, 6.0], 2), ("3 pH x 3 replicates", lab["batch_ph"], lab["batch_replicates"]),
               ("4 pH x 3 replicates", [3.5, 4.5, 5.5, 6.5], 3)]
    rows = []
    for name, phs, reps in designs:
        est = []
        for _ in range(nsim):
            d = simulate_batch(lab, *truth, phs, reps, ph0, eq_kg, rng)
            if len(d) >= 4:
                est.append(fit_batch(d.ph, d.days, d.frac, ph0)[:2])
        est = np.array(est)
        se_k, se_o = est[:, 0].std(), est[:, 1].std()
        obs_k = np.sqrt(se_k ** 2 + sd_lf ** 2)
        obs_o = np.sqrt(se_o ** 2 + lab["lab_order_extra_sd"] ** 2)
        post = lambda prior, obs: 1.0 / np.sqrt(1.0 / prior ** 2 + 1.0 / obs ** 2)
        rows.append(dict(design=name, reactors=len(phs) * reps, samples=len(phs) * reps * len(lab["batch_days"]),
                         bias_order=est[:, 1].mean() - truth[1], se_order_lab=se_o, se_log10_klab=se_k,
                         order_sd_prior=sd_order_prior, order_sd_after=post(sd_order_prior, obs_o),
                         field_log10k_sd_prior=sd_k, field_log10k_sd_after=post(sd_k, obs_k),
                         cost_eur=round(np.mean(cfg["costs_eur"]["batch_reactor_series"]) * len(phs) * reps / 9, -1)))
    return pd.DataFrame(rows)


def fit_batch_bootstrap(ph, days, frac, reactor, ph0, nboot=200, seed=0, stratum=None):
    """Point fit plus standard errors from a reactor-level bootstrap: time points from one reactor share
    its replicate error, so the least-squares (Jacobian) SE would be too small. Reactors are resampled
    within strata (the target pH when given, so that replicates whose measured pH differs slightly still
    count as replicates of one another)."""
    d = pd.DataFrame(dict(ph=np.asarray(ph, float), days=np.asarray(days, float), frac=np.asarray(frac, float),
                          reactor=np.asarray(reactor)))
    d["stratum"] = d.ph if stratum is None else np.asarray(stratum, float)
    lk, order, _, _ = fit_batch(d.ph, d.days, d.frac, ph0)
    rng = np.random.default_rng(seed)
    groups = {r: g for r, g in d.groupby("reactor")}
    by_ph = d.groupby("stratum").reactor.unique()
    est = []
    for _ in range(nboot):
        pick = [rng.choice(rs) for rs in by_ph for _ in range(len(rs))]
        b = pd.concat([groups[r] for r in pick])
        est.append(fit_batch(b.ph, b.days, b.frac, ph0)[:2])
    est = np.array(est)
    m = int(by_ph.apply(len).min())
    corr = np.sqrt(m / (m - 1.0)) if m > 1 else 1.0     # resampling m clusters understates the variance by (m-1)/m
    return lk, order, float(est[:, 0].std() * corr), float(est[:, 1].std() * corr)


def observations_from_batch(df, ph0=None, nboot=200, seed=0):
    """Filled lab_batch template -> observations of the pH order and the field-equivalent rate.
    Charge released (meq/L) is converted to a fraction of the rock's planning charge (private)."""
    cfg = load_config(with_overrides=False)
    lab, pr = cfg["lab"], cfg["priors"]
    ph0 = ph_ref() if ph0 is None else ph0
    _, eq_kg = m2.rock_moles_per_kg()
    d = df.copy()
    d["meq_l"] = 2 * d.ca_mg_l / 40.078 + 2 * d.mg_mg_l / 24.305 + d.na_mg_l / 22.990 + d.k_mg_l / 39.098
    blanks = d[d.solid_g <= 0].groupby("time_days").meq_l.mean()
    d = d[d.solid_g > 0].copy()
    d["meq_l"] -= d.time_days.map(blanks).fillna(0.0)
    d["frac"] = (d.meq_l / (eq_kg * d.solid_g / (d.solution_ml / 1000.0))).clip(upper=0.999)
    d["ph"] = d.groupby("reactor_id").ph_measured.transform("mean").round(2)
    target = d.ph_target if "ph_target" in d and d.ph_target.notna().all() else d.ph
    lk, order, se_k, se_o = fit_batch_bootstrap(d.ph, d.time_days, d.frac, d.reactor_id, ph0, nboot, seed, stratum=target)
    widen, dof = small_sample_widening(d.reactor_id.nunique(), pd.Series(target).nunique())
    mean_log_lf = (np.log10(pr["lab_field_factor"]["low"]) + np.log10(pr["lab_field_factor"]["high"])) / 2
    note = f"reactor bootstrap SE x {widen:.2f} (t multiplier, {dof} degrees of freedom)"
    return [dict(observation="diss_ph_order", value=order, sd=se_o * widen, n=1, extra_sd=lab["lab_order_extra_sd"],
                 source="lab_batch.csv", note="pH-stat batch fit; " + note, sd_bootstrap=se_o),
            dict(observation="log10_diss_rate_per_yr", value=lk - mean_log_lf, sd=se_k * widen, n=1, extra_sd=log10_sd(pr["lab_field_factor"]),
                 source="lab_batch.csv", note="lab rate divided by the lab-to-field factor (A36); " + note, sd_bootstrap=se_k)]


def small_sample_widening(n_reactors, n_strata):
    """Factor that turns a bootstrap SE from few reactors into a standard deviation whose +/-1.96 interval has
    about 95% coverage: t(0.975, dof) / 1.96 with dof = reactors minus strata (the replicate degrees of freedom).
    The self-test below shows that the unwidened interval is too narrow for the pH order."""
    dof = max(int(n_reactors) - int(n_strata), 1)
    return float(stats.t.ppf(0.975, dof) / 1.96), dof


def batch_selftest(cfg, eq_kg, ph0, rng, n_sets):
    """Fake-data check of the recalibration path: synthetic per-sample results (all charge written as Ca)
    go through observations_from_batch for three known truths, n_sets data sets each. Reports bias and
    how often the nominal 95% interval covers the truth, with the plain bootstrap SE and with the SE
    widened for the small number of reactors (small_sample_widening)."""
    lab, pr = cfg["lab"], cfg["priors"]
    widen, dof = small_sample_widening(len(lab["batch_ph"]) * lab["batch_replicates"], len(lab["batch_ph"]))
    mean_log_lf = (np.log10(pr["lab_field_factor"]["low"]) + np.log10(pr["lab_field_factor"]["high"])) / 2
    rows = []
    for k_u, order in [(0.25, 0.3), (0.5, 0.4), (0.75, 0.55)]:
        kf = float(prior_ppf(pr["diss_rate_per_yr"], k_u))
        lf = float(prior_ppf(pr["lab_field_factor"], 0.5))
        fit = []
        for i in range(n_sets):
            d = simulate_batch(lab, np.log10(kf * lf), order, lab["batch_ph"], lab["batch_replicates"], ph0, eq_kg, rng)
            t = pd.DataFrame(dict(reactor_id=[f"pH{r.ph:g}-{r.rep}" for r in d.itertuples()], ph_target=d.ph, ph_measured=d.ph,
                                  temp_c=20.0, solid_g=lab["batch_solid_g_per_l"] / 10.0, solution_ml=100.0, time_days=d.days,
                                  ca_mg_l=d.meq_l * 40.078 / 2, mg_mg_l=0.0, na_mg_l=0.0, k_mg_l=0.0, si_mg_l=np.nan))
            if i == 0:
                t.to_csv(PRIVATE / f"lab_batch_synthetic_order{order:g}.csv", index=False)   # private: charge per kg could be inferred
            o = {r["observation"]: r for r in observations_from_batch(t, ph0, nboot=60 if QUICK else 150, seed=i)}
            fit.append((o["diss_ph_order"]["value"], o["diss_ph_order"]["sd_bootstrap"],
                        o["log10_diss_rate_per_yr"]["value"] + mean_log_lf, o["log10_diss_rate_per_yr"]["sd_bootstrap"],
                        o["diss_ph_order"]["sd"], o["log10_diss_rate_per_yr"]["sd"]))
        f = np.array(fit)
        tk = np.log10(kf * lf)
        cover = lambda est, truth, sd: float(np.mean(np.abs(est - truth) <= 1.96 * sd))
        rows.append(dict(true_order=order, mean_fitted_order=f[:, 0].mean(), bias_order=f[:, 0].mean() - order,
                         sd_fitted_order=f[:, 0].std(), mean_se_order=f[:, 1].mean(),
                         coverage_order=cover(f[:, 0], order, f[:, 1]), coverage_order_widened=cover(f[:, 0], order, f[:, 4]),
                         true_log10_klab=tk, bias_log10_klab=f[:, 2].mean() - tk, sd_fitted_log10_klab=f[:, 2].std(),
                         mean_se_log10_klab=f[:, 3].mean(), coverage_log10_klab=cover(f[:, 2], tk, f[:, 3]),
                         coverage_log10_klab_widened=cover(f[:, 2], tk, f[:, 5]),
                         widening=widen, dof=dof, n_sets=n_sets))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------
# soil columns and mesocosms (Model 2's PHREEQC column)
# ---------------------------------------------------------------------------------------
def lab_params(cfg, kind, rate, k):
    p = m2.central_params(cfg)
    p.update(rate_t_ha=float(rate), k_per_yr=float(k))
    lab = cfg["lab"]
    if kind == "column":
        n_i = int(lab["column_intervals"])
        t_lab = lab["column_weeks"] / 52.18
        drain_total = lab["column_field_years_of_drainage"] * p["drain_mm"]
        # each model "year" is one effluent interval: drainage and dissolution are scaled to the interval
        p.update(years=n_i, drain_mm=drain_total / n_i, rain_mm=drain_total / n_i, k_per_yr=k * t_lab / n_i,
                 n_kg_ha=0.0, pco2_ppm=float(lab["column_pco2_ppm"]))
    else:
        p.update(years=1)
    return p


_CTRL: dict = {}


def column_metrics(p, out_cell, kind):
    dft, mt = m2.run_column(p, rock_on=True)
    if kind not in _CTRL:
        _CTRL[kind] = m2.run_column(p, rock_on=False)
    dfc, mc = _CTRL[kind]
    to_ha = mt["kgw_m2"] * 1e4
    applied = p["rate_t_ha"] * 1000.0 * mt["eq_kg"]
    rows = []
    for y in range(1, p["years"] + 1):
        snaps = []
        for df in (dft, dfc):
            out = df[df.cell == out_cell].sort_values("shift")
            k = int(np.searchsorted(out.t.values, y + 1e-9) - 1)
            snaps.append((out.alk.values[:k + 1].sum() * to_ha, out.base_sol.values[:k + 1].sum() * to_ha,
                          df[df["shift"] == out["shift"].values[k]].set_index("cell")))
        (at, bt, st), (ac, bc, sc) = snaps
        rel = (mt["m0"] - st.loc[1, "rock"]) * mt["eq_kg"] * to_ha
        ex = lambda s, cells: s.loc[cells, "base_ex"].sum() * to_ha
        bs1 = lambda s: s.loc[1, "base_ex"] / (s.loc[1, "base_ex"] + s.loc[1, "h_ex"])
        inside = list(range(1, out_cell + 1))
        rows.append(dict(interval=y, release_frac=rel / applied,
                         retained_0_10cm_share=(ex(st, [1]) - ex(sc, [1])) / rel,
                         retained_in_soil_share=(ex(st, inside) - ex(sc, inside)) / rel,
                         leached_share=(bt - bc) / rel, leached_alk_share=(at - ac) / rel,
                         d_ph_0_10cm=st.loc[1, "pH"] - sc.loc[1, "pH"], d_bs_0_10cm=bs1(st) - bs1(sc),
                         d_leachate_meq_l=(bt - bc) / (10.0 * p["drain_mm"] * y)))
    return pd.DataFrame(rows)


def run_columns_and_mesocosms(cfg):
    pr = cfg["priors"]
    out = []
    for kind, cell in (("column", m2.NCELL), ("mesocosm", 3)):
        for rate in (40.0, 100.0):
            for kq, u in K_Q.items():
                k = float(prior_ppf(pr["diss_rate_per_yr"], u))
                d = column_metrics(lab_params(cfg, kind, rate, k), cell, kind)
                out.append(d.assign(kind=kind, rate_t_ha=rate, field_rate_quantile=kq, field_rate_per_yr=k))
    return pd.concat(out, ignore_index=True)


def mesocosm_power(cfg, runs):
    """Two-sample one-sided t-test power for the end-of-year change in 0-10 cm base saturation and pH,
    plus the precision of the field rate recovered from the mesocosm mass balance."""
    lab, st = cfg["lab"], cfg["statistics"]
    alpha = st["alpha"]
    p = m2.central_params(cfg)
    sites = p["top"]["cec7"] / 100.0 * p["top"]["rho_b"] * 1000.0 * 0.1 * 1e4     # eq/ha of exchange sites in 0-10 cm
    _, eq_kg = m2.rock_moles_per_kg()
    sd_lk_prior = log10_sd(cfg["priors"]["diss_rate_per_yr"])
    rows = []
    m = runs[(runs.kind == "mesocosm") & (runs.field_rate_quantile == "P50")]
    for r in m.itertuples():
        applied = r.rate_t_ha * 1000.0 * eq_kg
        for n in (3, 4, 6, 8, 12):
            df_ = 2 * n - 2
            tcrit = stats.t.ppf(1 - alpha, df_)
            row = dict(rate_t_ha=r.rate_t_ha, replicates=n)
            for lab_sd, tag in ((True, "homogenised"), (False, "field_cores")):
                sd_bs = lab["mesocosm_sd_bs"] if lab_sd else st["core_sd_bs"]
                sd_ph = lab["mesocosm_sd_ph"] if lab_sd else st["core_sd_ph"]
                for name, delta, sd in (("bs", r.d_bs_0_10cm, sd_bs), ("ph", r.d_ph_0_10cm, sd_ph)):
                    nc = delta / (sd * np.sqrt(2.0 / n))
                    row[f"power_{name}_{tag}"] = float(1 - stats.nct.cdf(tcrit, df_, nc))
            se_f = lab["mesocosm_sd_bs"] * sites / applied * np.sqrt(2.0 / n)
            se_lk = se_f / (max(r.release_frac, 1e-6) * np.log(10.0))
            obs = np.sqrt(se_lk ** 2 + lab["mesocosm_field_log10_sd"] ** 2)
            row.update(release_frac=r.release_frac, se_log10k_mesocosm=se_lk,
                       field_log10k_sd_prior=sd_lk_prior, field_log10k_sd_after=1.0 / np.sqrt(1 / sd_lk_prior ** 2 + 1 / obs ** 2))
            rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------
def figures(bp, runs, mp):
    import matplotlib.pyplot as plt
    style()
    fig, ax = plt.subplots(1, 3, figsize=(11.5, 3.5))
    a = ax[0]
    h = bp[(bp.field_rate_quantile == "P50") & (bp.lab_factor_quantile == "P50")]
    for (ph, g), ls in zip(h.groupby("ph"), ["-", "--", ":"]):
        a.plot(g.days, g.release_frac, color="0.0", ls=ls, marker="o", ms=3, label=f"pH {ph:g}")
    lo = bp[(bp.field_rate_quantile == "P50") & (bp.lab_factor_quantile == "P10") & (bp.ph == 5.0)]
    hi = bp[(bp.field_rate_quantile == "P50") & (bp.lab_factor_quantile == "P90") & (bp.ph == 5.0)]
    a.fill_between(lo.days, lo.release_frac, hi.release_frac, color="0.85", label="pH 5, lab factor P10-P90")
    a.set_xlabel("Days")
    a.set_ylabel("Fraction of rock charge released")
    a.set_title("Batch reactors (predicted)")
    a.legend(frameon=False, fontsize=7)
    a = ax[1]
    c = runs[(runs.kind == "column")]
    c = c[c.interval == c.interval.max()]
    labels, ret, lea = [], [], []
    for r in c.itertuples():
        labels.append(f"{r.rate_t_ha:g} t/ha\n{r.field_rate_quantile}")
        ret.append(r.retained_in_soil_share)
        lea.append(max(r.leached_share, 0.0))
    x = np.arange(len(labels))
    a.bar(x, ret, color="0.6", edgecolor="0.0", label="held on the column's exchanger")
    a.bar(x, lea, bottom=ret, color="0.0", label="in effluent")
    a.set_xticks(x)
    a.set_xticklabels(labels, fontsize=6)
    a.set_ylabel("Share of released charge")
    a.set_title("Soil columns, end of test (predicted)")
    a.legend(frameon=False, fontsize=7, loc="lower right")
    a = ax[2]
    for (rate, g), ls in zip(mp.groupby("rate_t_ha"), ["-", "--"]):
        a.plot(g.replicates, g.power_bs_homogenised, color="0.0", ls=ls, marker="o", ms=3, label=f"base saturation, {rate:g} t/ha")
        a.plot(g.replicates, g.power_ph_homogenised, color="0.55", ls=ls, marker="s", ms=3, label=f"pH, {rate:g} t/ha")
    a.axhline(0.8, color="0.3", lw=0.6, ls=":")
    a.set_ylim(0, 1.02)
    a.set_xlabel("Mesocosms per treatment")
    a.set_ylabel("Power (one-sided, alpha 0.05)")
    a.set_title("Mesocosms after 12 months (predicted)")
    a.legend(frameon=False, fontsize=6)
    savefig(fig, "fig_lab_overview")


def write_plan(cfg, bp, bd, runs, mp, st, res):
    """report/lab_test_plan.md, written from this run's numbers."""
    c = {k: float(np.mean(v)) for k, v in cfg["costs_eur"].items()}
    lab = cfg["lab"]
    col = runs[(runs.kind == "column") & (runs.interval == runs.interval.max())]
    mes = runs[runs.kind == "mesocosm"]
    f = lambda v, d=2: f"{v:.{d}f}"
    lines = [
        "# Lab test plan (planning model output)",
        "",
        "PLANNING DOCUMENT. No lab test has been run and no rock has been spread. Every number below is a model prediction "
        "from `models/lab_simulator.py` (run with `run_all.py lab`) under the priors in `config.yaml`; none is a measurement. "
        "The feedstock is São Miguel quarry basalt (anonymised); its composition stays private.",
        "",
        "## What each test can and cannot tell us",
        "",
        "| Test | Informs | Cannot inform | Planning verdict |",
        "|---|---|---|---|",
        "| Batch reactors (pH-stat) | pH order of dissolution; relative reactivity of size fractions | Field dissolution rate (the lab-to-field factor spans 10 to 1,000; white2003, A36) | Cheap; run once for the order |",
        "| Soil columns (60 cm, synthetic rain) | Where released charge goes: exchanger versus effluent; pH and base saturation response by depth | Field rate (repacked, wet, no plants) | Run to fix the endpoints the field trial must measure |",
        "| Mesocosms (30 cm, 12 months, outdoors) | Field-relevant rate by mass balance; size of the base saturation and pH signal | Subsoil fate below 30 cm | Highest value lab test |",
        "",
        "## Batch reactors",
        "",
        f"Design simulated: pH-stat at pH {', '.join(f'{p:g}' for p in lab['batch_ph'])}; sampling at days "
        f"{', '.join(str(d) for d in lab['batch_days'])}; {lab['batch_solid_g_per_l']} g/L; analytical CV {lab['batch_analytical_cv']:.0%}, "
        f"replicate CV {lab['batch_replicate_cv']:.0%}; values below the ICP limit of quantification dropped.",
        "",
        "| Design | Reactors | Samples | SE of pH order | Order SD before -> after | Field log10 rate SD before -> after | Indicative cost (EUR) |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in bd.itertuples():
        lines.append(f"| {r.design} | {r.reactors} | {r.samples} | {f(r.se_order_lab, 3)} | {f(r.order_sd_prior, 3)} -> {f(r.order_sd_after, 3)} | "
                     f"{f(r.field_log10k_sd_prior, 3)} -> {f(r.field_log10k_sd_after, 3)} | {r.cost_eur:,.0f} |")
    lines += [
        "",
        "Reading: batch reactors pin down the pH order but leave the field rate almost as uncertain as before, because the "
        "lab-to-field factor is wider than the prior on the field rate itself. Do not use a batch rate as a field rate.",
        "",
        f"Self-test of the recalibration path (synthetic data, three known truths, {int(st.n_sets.iloc[0])} data sets each): mean fitted pH order "
        f"{', '.join(f(v, 3) for v in st.mean_fitted_order)} against true {', '.join(f(v, 2) for v in st.true_order)}; "
        f"the nominal 95% interval built from the plain reactor-bootstrap SE (+/-1.96 SE) covered the true order in "
        f"{', '.join(f'{v:.0%}' for v in st.coverage_order)} of data sets and the true lab rate in "
        f"{', '.join(f'{v:.0%}' for v in st.coverage_log10_klab)}. With {int(st.n_sets.iloc[0])} data sets a coverage figure has a "
        f"sampling error of about 4 points, so the plain interval is too narrow for the order: {len(lab['batch_ph']) * lab['batch_replicates']} "
        f"reactors leave only {int(st.dof.iloc[0])} replicate degrees of freedom. The SE handed to the updater is therefore widened by "
        f"{f(st.widening.iloc[0], 2)} (t multiplier over 1.96); with it the interval covered the true order in "
        f"{', '.join(f'{v:.0%}' for v in st.coverage_order_widened)} and the true lab rate in "
        f"{', '.join(f'{v:.0%}' for v in st.coverage_log10_klab_widened)} of data sets. The spread of the fitted order across data sets "
        f"({', '.join(f(v, 3) for v in st.sd_fitted_order)}) is close to the mean bootstrap SE ({', '.join(f(v, 3) for v in st.mean_se_order)}), "
        f"so the SE itself is not biased; it is only uncertain. Report lab intervals with the t multiplier.",
        "",
        "## Soil columns",
        "",
        f"Simulated: Model 2's 60 cm Andosol column (topsoil 0-20 cm over subsoil), rock mixed into 0-10 cm, irrigated with synthetic rain "
        f"equal to {lab['column_field_years_of_drainage']} years of field drainage over {lab['column_weeks']} weeks, pCO2 {lab['column_pco2_ppm']} ppm, no fertiliser.",
        "",
        "| Rate (t/ha) | Field rate quantile | Released (share of charge) | Held on exchanger | In effluent | pH change 0-10 cm | Base saturation change 0-10 cm |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in col.itertuples():
        lines.append(f"| {r.rate_t_ha:g} | {r.field_rate_quantile} | {f(r.release_frac, 4)} | {f(r.retained_in_soil_share, 3)} | "
                     f"{f(r.leached_share, 4)} | {f(r.d_ph_0_10cm, 3)} | {f(r.d_bs_0_10cm, 3)} |")
    lines += [
        "",
        "Reading: nearly all released charge stays on the exchanger, so effluent chemistry alone would miss the dissolution. "
        "End-of-test destructive sampling by depth (exchangeable Ca, Mg, Na, K, Al and pH) is the measurement that matters.",
        "",
        "## Mesocosms",
        "",
        f"Simulated: Model 2 at central field conditions for 12 months; leachate collected at 30 cm; rock in 0-10 cm. "
        f"Between-mesocosm SD for homogenised soil: base saturation {lab['mesocosm_sd_bs']}, pH {lab['mesocosm_sd_ph']} (A36).",
        "",
        "| Rate (t/ha) | Field rate quantile | Released after 12 months | Held in 0-30 cm | Leached past 30 cm | pH change 0-10 cm | Base saturation change 0-10 cm |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in mes.itertuples():
        lines.append(f"| {r.rate_t_ha:g} | {r.field_rate_quantile} | {f(r.release_frac, 4)} | {f(r.retained_in_soil_share, 3)} | "
                     f"{f(r.leached_share, 4)} | {f(r.d_ph_0_10cm, 3)} | {f(r.d_bs_0_10cm, 3)} |")
    lines += [
        "",
        "| Rate (t/ha) | Mesocosms per treatment | Power, base saturation (homogenised / field-core SD) | Power, pH (homogenised / field-core SD) | Field log10 rate SD before -> after |",
        "|---|---|---|---|---|",
    ]
    for r in mp.itertuples():
        lines.append(f"| {r.rate_t_ha:g} | {r.replicates} | {f(r.power_bs_homogenised)} / {f(r.power_bs_field_cores)} | "
                     f"{f(r.power_ph_homogenised)} / {f(r.power_ph_field_cores)} | {f(r.field_log10k_sd_prior, 3)} -> {f(r.field_log10k_sd_after, 3)} |")
    lines += [
        "",
        "## Recommended sequence",
        "",
        "1. Feedstock characterisation first (replicate oxides, XRD, particle size): it sets the denominator of every rate. Results go to "
        "`data/raw/private/feedstock_analyses.csv` only (NDA).",
        f"2. Batch reactors, {bd.iloc[1].design}: for the pH order. Indicative cost {bd.iloc[1].cost_eur:,.0f} EUR.",
        f"3. Mesocosms at 100 t/ha equivalent plus controls, at least {res['mesocosm_n_for_power80_bs_100t']} per treatment, sampled destructively at 12 months: "
        "the main lab route to the field rate.",
        f"4. Two to four soil columns (indicative {c['soil_column_series']:,.0f} EUR per series) to confirm the exchanger-first behaviour and the depth profile.",
        "5. Enter results in the templates under `data/field/templates/`, run `update_with_field_data.py`, review "
        "`data/field/overrides_proposed.yaml`, then rename it `overrides.yaml` and rerun `run_all.py`.",
        "",
        "## Measurements and quality control",
        "",
        "- Solutions: Ca, Mg, Na, K, Si by ICP-OES; alkalinity by titration; pH; blanks and a certified reference water in every run.",
        "- Soils: exchangeable Ca, Mg, Na, K (NH4OAc pH 7) and exchangeable Al (1 M KCl); pH in water and CaCl2; total digest Ca, Mg, Ti, Zr for the mass balance.",
        "- Mass balance closure target: released charge accounted for within 10% (solution plus exchanger plus leachate).",
        "",
        "Costs are indicative 2026 assumptions (config.yaml costs_eur, A28), not quotes.",
    ]
    (REPORT / "lab_test_plan.md").write_text("\n".join(lines) + "\n")


def main():
    cfg = load_config()
    rng = np.random.default_rng(cfg["meta"]["seed"] + 31)
    _, eq_kg = m2.rock_moles_per_kg()
    ph0 = ph_ref()
    bp = batch_prediction(cfg, eq_kg, ph0)
    bp.to_csv(OUT / "lab_batch_prediction.csv", index=False)
    bd = batch_design(cfg, eq_kg, ph0, rng, 60 if QUICK else 300)
    bd.to_csv(OUT / "lab_batch_design.csv", index=False)
    st = batch_selftest(cfg, eq_kg, ph0, rng, 5 if QUICK else 25)
    st.to_csv(OUT / "lab_recalibration_selftest.csv", index=False)
    runs = run_columns_and_mesocosms(cfg)
    runs.to_csv(OUT / "lab_columns_mesocosms.csv", index=False)
    mp = mesocosm_power(cfg, runs)
    mp.to_csv(OUT / "lab_mesocosm_power.csv", index=False)
    figures(bp, runs, mp)
    m100 = mp[(mp.rate_t_ha == 100) & (mp.power_bs_homogenised >= 0.8)]
    m40 = mp[(mp.rate_t_ha == 40) & (mp.power_bs_homogenised >= 0.8)]
    col = runs[(runs.kind == "column") & (runs.interval == runs.interval.max()) & (runs.field_rate_quantile == "P50")]
    mes = runs[(runs.kind == "mesocosm") & (runs.field_rate_quantile == "P50")]
    res = {
        "ph_ref_insitu": round(ph0, 2),
        "batch_order_sd_prior_after": [round(float(bd.iloc[1].order_sd_prior), 3), round(float(bd.iloc[1].order_sd_after), 3)],
        "batch_field_log10k_sd_prior_after": [round(float(bd.iloc[1].field_log10k_sd_prior), 3), round(float(bd.iloc[1].field_log10k_sd_after), 3)],
        "batch_selftest_max_abs_bias_order": round(float(st.bias_order.abs().max()), 4),
        "batch_selftest_min_coverage_order": round(float(st.coverage_order.min()), 2),
        "batch_selftest_max_abs_bias_log10k": round(float(st.bias_log10_klab.abs().max()), 4),
        "batch_selftest_min_coverage_log10k": round(float(st.coverage_log10_klab.min()), 2),
        "batch_selftest_coverage_order_plain_min_max": [round(float(st.coverage_order.min()), 2), round(float(st.coverage_order.max()), 2)],
        "batch_selftest_coverage_log10k_plain_min_max": [round(float(st.coverage_log10_klab.min()), 2), round(float(st.coverage_log10_klab.max()), 2)],
        "batch_selftest_coverage_order_widened_min_max": [round(float(st.coverage_order_widened.min()), 2), round(float(st.coverage_order_widened.max()), 2)],
        "batch_selftest_coverage_log10k_widened_min_max": [round(float(st.coverage_log10_klab_widened.min()), 2),
                                                           round(float(st.coverage_log10_klab_widened.max()), 2)],
        "batch_selftest_widening": round(float(st.widening.iloc[0]), 3),
        "batch_selftest_dof": int(st.dof.iloc[0]),
        "batch_selftest_n_sets": int(st.n_sets.iloc[0]),
        "batch_selftest_sd_fitted_order_min_max": [round(float(st.sd_fitted_order.min()), 4), round(float(st.sd_fitted_order.max()), 4)],
        "batch_selftest_mean_se_order_min_max": [round(float(st.mean_se_order.min()), 4), round(float(st.mean_se_order.max()), 4)],
        "column_retained_share_40_100_p50": [round(float(v), 3) for v in col.retained_in_soil_share],
        "column_leached_share_40_100_p50": [round(float(v), 4) for v in col.leached_share],
        "mesocosm_release_frac_40_100_p50": [round(float(v), 4) for v in mes.release_frac],
        "mesocosm_d_bs_0_10cm_40_100_p50": [round(float(v), 3) for v in mes.d_bs_0_10cm],
        "mesocosm_d_ph_0_10cm_40_100_p50": [round(float(v), 3) for v in mes.d_ph_0_10cm],
        "mesocosm_n_for_power80_bs_100t": int(m100.replicates.min()) if len(m100) else None,
        "mesocosm_n_for_power80_bs_40t": int(m40.replicates.min()) if len(m40) else None,
        "mesocosm_field_log10k_sd_after_100t_n4": round(float(mp[(mp.rate_t_ha == 100) & (mp.replicates == 4)].field_log10k_sd_after.iloc[0]), 3),
    }
    write_plan(cfg, bp, bd, runs, mp, st, res)
    update_results("lab", res, replace=True)
    print("Lab simulator done:", res)


if __name__ == "__main__":
    main()
