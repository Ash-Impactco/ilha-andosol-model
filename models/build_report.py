"""Build the assessment report (Markdown and PDF) and the short summary from the model outputs.

    .venv/bin/python models/build_report.py           # needs a full (not --quick) model run
    .venv/bin/python models/build_report.py --draft   # any run; writes to a scratch folder, marked DRAFT

Nothing in the text is typed in by hand as a result: every number is read from data/derived at build time
through one accessor (report_render.Numbers) that logs its file and key. The log is Appendix A of the report
and is written to data/derived/report_numbers.csv for the spot-check test. Statements that depend on the
results are guarded by `claim`, which stops the build if a result no longer supports the sentence.

PLANNING MODEL ONLY: no rock has been spread and no field data exist. Nothing here is measured or
creditable removal.
"""
from __future__ import annotations

import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

from common import OUT, load_config, update_results
from references import REF
from report_render import ROOT, Doc, Numbers, fnum, fsig, pdf_text, to_markdown, to_pdf

REPORT = ROOT / "report"
NAME = "Andosol_Isometric_Assessment"
ROCK = "São Miguel quarry basalt (anonymised)"

SHORT = {
    "isoEW": "Isometric EW protocol v1.3", "isoFS": "Isometric Feedstock Module v1.2",
    "isoRO": "Isometric River and Ocean Losses Module v1.0", "isoMQ": "Isometric Model Module v1.0",
    "isoGHG": "Isometric GHG Accounting Module v1.1",
    "dietzen2023": "Dietzen and Rosing 2023", "dietzen2026": "Dietzen et al. 2026", "suhrhoff2025": "Suhrhoff et al. 2025",
    "reershemius2023": "Reershemius et al. 2023", "parkhurst2013": "Parkhurst and Appelo 2013",
    "humphreys2022": "Humphreys et al. 2022", "gregor2021": "Gregor and Gruber 2021", "saltelli2010": "Saltelli et al. 2010",
    "herman2017": "Herman and Usher 2017", "woolf2021": "Woolf et al. 2021", "beier2008": "Beier et al. 2008",
    "madruga2015": "Madruga et al. 2015", "fontes2004": "Fontes et al. 2004", "silva2025": "Silva et al. 2025",
    "auxtero2004": "Auxtero et al. 2004", "white2003": "White and Brantley 2003", "kanzaki2025": "Kanzaki et al. 2025",
    "holm1979": "Holm 1979", "usertrial": "the user's earlier trial-design model", "madeira2003": "Madeira et al. 2003",
    "renforth2019": "Renforth 2019",
}


class Cite:
    def __init__(self):
        self.used = []

    def __call__(self, *keys):
        for k in keys:
            if k not in REF:
                raise KeyError(k)
            if k not in self.used:
                self.used.append(k)
        return "; ".join(SHORT[k] for k in keys)


def claim(cond, what):
    if not cond:
        raise AssertionError(f"The results no longer support this sentence of the report: {what}")


def guard_full_run(N, cfg):
    """Stop unless every model output on disk comes from a full run (not --quick)."""
    want = [("model4 n_mc", N.raw("model4", "n_mc"), cfg["meta"]["n_mc"]),
            ("trial statistics n_sim", N.raw("trial_statistics", "n_sim"), cfg["statistics"]["n_sim_power"]),
            ("updater self-test n", N.raw("update", "selftest_n"), cfg["meta"]["n_mc"]),
            ("Model 2 hypercube runs", N.raw("model2", "lhs_runs"), 300),
            ("lab recalibration sets", int(N.csv("lab_recalibration_selftest.csv").n_sets.min()), 25)]
    bad = [f"{name}: {got} (full run: {exp})" for name, got, exp in want if int(got) != int(exp)]
    if bad:
        raise SystemExit("Report not built: outputs on disk are from a quick run. " + "; ".join(bad) +
                         ". Run `.venv/bin/python run_all.py` first.")


def git_head():
    """Short hash of the last commit; says so if tracked code has changed since."""
    try:
        run = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        head = run("rev-parse", "--short", "HEAD")
        dirty = run("status", "--porcelain", "--untracked-files=no", "--", "models", "tests", "run_all.py", "config.yaml")
        return head + (" plus uncommitted code changes" if dirty else "")
    except Exception:
        return "unknown"


def last_label(path, pattern):
    """Highest numbered entry in ASSUMPTIONS.md or DECISIONS.md."""
    import re
    return max(int(m) for m in re.findall(pattern, (ROOT / path).read_text(), flags=re.M))


def band(N, *keys, nd=2, as_pct=False):
    """A two-ended range from results.json; one number if both ends print the same."""
    lo, hi = N.raw(*keys)
    same = fnum(lo * (100 if as_pct else 1), nd) == fnum(hi * (100 if as_pct else 1), nd)
    return N.r(*keys, 0, nd=nd, as_pct=as_pct) if same else N.r(*keys, nd=nd, as_pct=as_pct)


def p3(N, case, metric, year, nd=2, as_pct=False):
    """Planning P30, P50 and P90 of one Model 4 quantity, as 'a / b / c [tag]'."""
    return N.cr("model4_summary.csv", ["P30", "P50", "P90"], nd=nd, as_pct=as_pct, sep=" / ", case=case, metric=metric, year=year)


# =======================================================================================
def build(N: Numbers, cfg, draft=False):
    D = Doc()
    cite = Cite()
    C = "40t_N50_A_net"                                       # central Model 4 case
    S4 = "model4_summary.csv"
    yrs = [1, 3, 5, 10, 30]
    today = datetime.date.today().strftime("%-d %B %Y")

    # ---- results the wording depends on ------------------------------------------------
    net_p90 = [N.cell_raw(S4, "P90", case=C, metric="net", year=y) for y in yrs]
    net_p30 = [N.cell_raw(S4, "P30", case=C, metric="net", year=y) for y in yrs]
    claim(max(net_p90) < 0, "net removal at 40 t/ha is negative from planning P30 to P90 in every reported year")
    claim(N.cell_raw(S4, "P90", case=C, metric="credit_frac", year=30) < 0.05, "creditable fraction at year 30 is below 5% at P90")
    claim(N.raw("model2", "sorb_share_40t", "30") > 0.95, "more than 95% of released charge is still sorbed at year 30")
    sob_net = N.raw("model4", "sobol_top5_net_y30")
    claim(sob_net[0][0] == "Monitoring emissions" and sob_net[0][1] > 0.5, "monitoring emissions dominate the variance of net removal")
    sob_cert = N.raw("model4", "sobol_top3_cert_y30")
    claim(sob_cert[0][0] == "Soil heterogeneity (CV)" and sob_cert[0][1] > 0.5, "soil heterogeneity dominates the variance of the net after penalty")
    claim(max(N.raw("trial_statistics", "protocol_ttest_power_planned_rock40").values()) <= 0.15,
          "the protocol t-test on Ca+Mg has power close to its false-positive rate")
    claim(N.raw("trial_statistics", "holm_bs_power_planned_rock40", "3") >= 0.8, "base saturation is detectable by year 3")
    claim(N.raw("model1", "mdtau_basaltic_40t_n30") is None, "30 samples cannot detect dissolution at 40 t/ha on basaltic soils")
    fm = N.csv("model4_first_measurements.csv")
    claim(len(fm) >= 1 and fm.iloc[0].measurement.startswith("Soil heterogeneity"), "the soil heterogeneity pilot ranks first")
    lc = N.csv("rockchar_ledger_vs_phreeqc.csv").set_index("rates")
    hi = lc.loc["60-100 t/ha"]
    claim(hi.release_frac_y30_ledger_p50 > 1.5 * hi.release_frac_y30_phreeqc_p50, "the ledger dissolves much more rock than PHREEQC at high rates")
    claim(hi.export_share_y30_ledger_f85_phreeqc_release_p90 < 0.05, "with PHREEQC release the ledger exports little by year 30")
    lo = lc.loc["1-10 t/ha"]
    claim(lo.release_frac_y30_phreeqc_p50 > lo.release_frac_y30_ledger_p50, "at 1 to 10 t/ha PHREEQC dissolves more rock than the ledger")
    claim(lo.export_share_y30_phreeqc_p50 > lo.export_share_y30_ledger_f85_phreeqc_release_p50,
          "at 1 to 10 t/ha PHREEQC exports a little where the piston rule exports nothing")
    claim(N.cell_raw(S4, "P50", case="100t_N50_A_net", metric="tau", year=30) < N.cell_raw(S4, "P50", case=C, metric="tau", year=30),
          "100 t/ha dissolves a smaller fraction than 40 t/ha")
    claim(N.cell_raw(S4, "P50", case=C, metric="stored", year=30) <= N.cell_raw(S4, "P50", case=C, metric="physical", year=30),
          "stored removal under Equation 4 is no larger than the physical removal")
    MD = "model1_min_detectable_tau.csv"
    mdk = dict(cv=0.15, depth_m=0.1, post_add=1.0, n=30)

    # ===================================================================================
    D.h1("Enhanced weathering of basalt on Azorean Andosols under grazed pasture: a planning assessment against "
         "Isometric Enhanced Weathering in Agriculture v1.3")
    D.p(f"Lomba da Maia trial, São Miguel. Prepared for Ilha Carbon. Built on {today} from the code in this repository "
        f"(code state {git_head()}). Feedstock: {ROCK}." + (" DRAFT built from a quick run: numbers are not final." if draft else ""))
    D.note("Planning model only. No rock has been spread and no field data exist. Nothing in this report is measured or "
           "creditable removal, and nothing in it should be quoted as a carbon claim. Its purpose is to decide what to "
           "measure, how many samples to take and what the first field results are likely to mean.")
    D.p("How to read the numbers. A tag such as [m12] marks a number produced by the code; Appendix A gives the file and key "
        "behind every tag. A name and year in brackets marks a number taken from a source in the reference list. Labels "
        "such as A26 and D15 point to `ASSUMPTIONS.md` and `DECISIONS.md` in the repository. Unless stated otherwise, "
        "ranges are planning percentiles of the Monte Carlo over what is not yet known about the site and the rock "
        "(P30 is below the median, P90 above). They are not the protocol's percentiles of measured removal (D12).")

    # ---------------------------------------------------------------------------------
    D.h2("1. Summary")
    D.h3("Five headline findings")
    f1 = (f"**The rock dissolves, but the Andosol keeps the charge.** At 40 t/ha the model has "
          f"{p3(N, C, 'tau', 10, nd=0, as_pct=True)} of the rock dissolved by year 10 and {p3(N, C, 'tau', 30, nd=0, as_pct=True)} by year 30 "
          f"(planning P30 / P50 / P90). In the central PHREEQC column {N.r('model2', 'sorb_share_40t', '30', nd=1, as_pct=True)} of "
          f"the base-cation charge released by year 30 is still on exchange sites in the top 60 cm and "
          f"{N.r('model2', 'export_share_40t', '30', nd=1, as_pct=True)} has left as alkalinity. Across the 300-run hypercube "
          f"the share that has left by year 30 is {N.r('model2', 'lhs_export_share_y30_p10_p50_p90', nd=1, as_pct=True, sep=' / ')} "
          f"(P10 / P50 / P90). The protocol counts cations held on exchange sites as a temporary loss ({cite('isoEW')}, "
          f"Equation 4), and the model also deducts cations taken off in grazed biomass (A38), so the creditable fraction of what "
          f"dissolves is {p3(N, C, 'credit_frac', 30, nd=1, as_pct=True)} at year 30.")
    f2 = (f"**Net removal per hectare is negative at planning P30 in every year from 1 to 30.** At 40 t/ha it is "
          f"{N.c(S4, 'P30', case=C, metric='net', year=1)} t CO2e/ha at year 1 and {N.c(S4, 'P30', case=C, metric='net', year=30)} "
          f"at year 30 (planning P90: {N.c(S4, 'P90', case=C, metric='net', year=1)} and {N.c(S4, 'P90', case=C, metric='net', year=30)}). "
          f"With almost nothing stored in the protocol's sense, the net is the project's own emissions with a minus sign. "
          f"One assumed input, monitoring emissions of 0.005 to 0.05 t CO2e/ha/yr (A26), explains "
          f"{N.r('model4', 'sobol_top5_net_y30', 0, 1, nd=2)} of the variance at year 30, so the size of the negative number is "
          f"an assumption and not a finding. The physical removal behind it, alkalinity that has left 60 cm and survives "
          f"river and ocean, is {p3(N, C, 'physical', 30, nd=3)} t CO2e/ha by year 30.")
    f3 = (f"**The protocol's soil test is unlikely to see the weathering on these soils, for two separate reasons.** "
          f"First, tracer contrast: on basaltic tephra soils the rock and the soil hold about the same titanium (median "
          f"contrast {N.r('model1', 'ti_contrast_p50_basaltic', nd=1)}), and with 30 samples per treatment no dissolution "
          f"fraction can be detected at 40 t/ha, while at 100 t/ha the smallest detectable fraction is "
          f"{N.c(MD, 'mdtau', nd=2, parent='basaltic', rate_t_ha=100, **mdk)} (to the nearest 0.05). On trachytic soils (contrast "
          f"{N.r('model1', 'ti_contrast_p50_trachytic', nd=1)}) it is {N.c(MD, 'mdtau', nd=2, parent='trachytic', rate_t_ha=40, **mdk)} at 40 t/ha. "
          f"Second, even with a perfect tracer the released cations stay in the sampled layer: by year 10 only "
          f"{N.r('trial_statistics', 'visible_dissolution_0_10cm_rock40', '10', nd=1, as_pct=True)} of the rock shows as cation loss "
          f"from 0-10 cm. The protocol's one-tailed test for a fall in base cations then has power "
          f"{N.r('trial_statistics', 'protocol_ttest_power_planned_rock40', '3', nd=2)} at year 3 and "
          f"{N.r('trial_statistics', 'protocol_ttest_power_planned_rock40', '10', nd=2)} at year 10, no better than its "
          f"false-positive rate of 0.05. Exchangeable base saturation and pH do respond: their contrasts against control "
          f"reach power {N.r('trial_statistics', 'holm_bs_power_planned_rock40', '3', nd=2)} and "
          f"{N.r('trial_statistics', 'holm_ph_power_planned_rock40', '3', nd=2)} by year 3 in the planned layout.")
    f4 = (f"**Losses after the soil are small and well constrained.** The river step keeps "
          f"{N.r('model3', 'eta_river_used', nd=2)} of the alkalinity and the ocean step "
          f"{N.r('model3', 'eta_ocean_p5_p30_p50_p95', 2, nd=3)} (planning P50), giving a total efficiency of "
          f"{N.r('model3', 'eta_total_p5_p30_p50_p95', 0, nd=3)} to {N.r('model3', 'eta_total_p5_p30_p50_p95', 3, nd=3)} "
          f"(P5 to P95). The module's worked example has a median of 0.836 ({cite('isoRO')}). The uncertainty that matters "
          f"is in the soil, not downstream.")
    lab_b = N.raw("lab", "batch_field_log10k_sd_prior_after")
    f5 = (f"**The first euros belong to soil heterogeneity, baseline soil chemistry and a monitoring log; in the lab, "
          f"mesocosms teach the field rate and batch reactors do not.** {first_five_sentence(N, fm)} A batch reactor series "
          f"narrows the pH order of dissolution (prior SD {N.r('lab', 'batch_order_sd_prior_after', 0, nd=3)}, after "
          f"{N.r('lab', 'batch_order_sd_prior_after', 1, nd=3)}) but hardly narrows the field rate (SD of log10 rate "
          f"{N.r('lab', 'batch_field_log10k_sd_prior_after', 0, nd=3)}, after {N.r('lab', 'batch_field_log10k_sd_prior_after', 1, nd=3)}), "
          f"because a wide lab-to-field factor sits between them (A36). Four mesocosms at 100 t/ha narrow it to "
          f"{N.r('lab', 'mesocosm_field_log10k_sd_after_100t_n4', nd=3)}.")
    claim(lab_b[1] > 0.8 * lab_b[0], "batch tests barely narrow the field rate")
    D.ol([f1, f2, f3, f4, f5])

    D.h3("Answers to the five questions of the brief")
    D.table(["Question", "Short answer", "Section"], [
        ["(a) Detectability and sample numbers",
         f"Appendix 3 of the protocol implies {N.r('model1', 'appendix3_samples_per_treatment', nd=0)} samples per control or "
         f"treatment plot group. With about that number a dissolved fraction of "
         f"{N.c(MD, 'mdtau', nd=2, parent='trachytic', rate_t_ha=80, **mdk)} or more is detectable on trachytic soils at 80 t/ha, and "
         f"nothing is detectable on basaltic soils at 40 t/ha. Detectability of dissolution is in any case not the binding "
         f"limit: the cations do not leave the sampled layer.", "3"],
        ["(b) Creditable fraction after Andosol losses",
         f"{p3(N, C, 'credit_frac', 10, nd=1, as_pct=True)} of dissolved cations at year 10 and "
         f"{p3(N, C, 'credit_frac', 30, nd=1, as_pct=True)} at year 30 (P30 / P50 / P90, Method A).", "4"],
        ["(c) Net removal per ha at P30, years 1 to 30",
         f"{N.c(S4, 'P30', case=C, metric='net', year=1)}, {N.c(S4, 'P30', case=C, metric='net', year=10)} and "
         f"{N.c(S4, 'P30', case=C, metric='net', year=30)} t CO2e/ha at years 1, 10 and 30 (40 t/ha). Negative because "
         f"emissions exceed what is stored; the size depends on the monitoring prior.", "5"],
        ["(d) Value of information of first measurements",
         f"{int(len(fm))} of 10 candidate measurements give a gain that clears the noise floor and is material on at least one "
         f"target. Ranked list in Table {{T_FIRST}}.", "6"],
        ["(e) Forward model that updates as data arrive",
         "Built and tested on synthetic data: `models/update_with_field_data.py` with templates in `data/field/templates`. "
         "A lab simulator and test plan cover the steps before the field.", "7"],
    ], f"The five questions of the brief and where they are answered. Sources as tagged; Model 4 rows are for 40 t/ha, "
       f"50 kg N/ha, Method A.", widths=[24, 62, 8])

    # ---------------------------------------------------------------------------------
    D.h2("2. Scope, method and inputs")
    D.p(f"The brief asks how the Isometric protocol ({cite('isoEW')}) would play out on allophanic Andosols under grazed "
        f"pasture at 290 to 660 m on São Miguel, with basalt fines from a local quarry spread at 1, 40 and 100 t/ha. Four linked "
        f"models answer it. Model 1 simulates the soil mass balance with immobile tracers ({cite('reershemius2023', 'suhrhoff2025')}) "
        f"and asks what dissolution could be detected. Model 2 is a one-dimensional PHREEQC column ({cite('parkhurst2013')}) "
        f"of 0-60 cm with two exchangers whose charge depends on pH, first-order rock dissolution that slows as pH rises, "
        f"nitrate acidity and sea-salt inputs; an emulator fitted to 300 runs carries it into the Monte Carlo. Model 3 applies "
        f"the river and ocean loss terms ({cite('isoRO')}) with PyCO2SYS ({cite('humphreys2022')}). Model 4 puts Equation 4 of the "
        f"protocol together with project emissions and a measurement term from Model 1, and runs "
        f"{N.r('model4', 'n_mc', nd=0)} Monte Carlo draws, Sobol indices ({cite('saltelli2010', 'herman2017')}) and value of "
        f"information. Around these sit a field-data updater, a lab simulator, trial statistics, a second perspective "
        f"(a proton budget with biochar and rock-char) and an offline explorer.")
    D.p(f"Data precedence followed the brief: local data first, then literature. The feedstock analysis is under a "
        f"non-disclosure agreement, so the rock is called {ROCK}, its raw values stay outside the repository, and only "
        f"derived quantities appear here. Soil inputs are priors from the Azores literature because no site soil data "
        f"exist yet; the conflicts found between local notes and literature are logged in D9.")
    ph2 = "phase2"
    D.table(["Input", "Range used", "Basis"], [
        ["Rainfall at 290 to 660 m (mm/yr)", N.r(ph2, "rain_mm", nd=0, sep=" / "), f"Low / central / high from altitude regressions on station records ({cite('silva2025')}; A12, A21)"],
        ["Drainage below the root zone (mm/yr)", N.r(ph2, "drainage_mm", nd=0, sep=" / "), "Rainfall minus evapotranspiration of 500 to 700 mm/yr and runoff (A13); low / central / high"],
        ["Topsoil CEC at pH 7 (cmolc/kg)", N.r(ph2, "cec7_range", nd=1, sep=" / "), f"Derived from Azores Andosol data ({cite('madruga2015', 'madeira2003')}; A10); low / central / high"],
        ["Effective CEC at soil pH (cmolc/kg)", N.r(ph2, "ecec_range", nd=1, sep=" / "), "Derived as above (A10)"],
        ["Bulk density (g/cm3)", "0.7 to 1.1", f"{cite('madruga2015')}; changes on drying ({cite('fontes2004')})"],
        ["Maximum CO2 potential of the rock (t CO2 per t)",
         f"{band(N, ph2, 'q_eta15_all')} at 1.5 mol CO2 per mol of divalent-equivalent cation; {band(N, ph2, 'q_eta2_all')} at the protocol ceiling of 2",
         f"Adjusted Steinour formula of the {cite('isoFS')} on the private analysis; a ceiling, not an expected removal ({cite('renforth2019')})"],
        ["Share of the rock's cation charge carried by Na and K", N.r(ph2, "na_k_share_of_charge", nd=2), "Private analysis; matters because Na and K need an interference check under the protocol"],
        ["Potential at 40 t/ha (t CO2e/ha)", N.r("model4", "potential_t_co2_ha_40t_p50", nd=1), "Model 4 median, all four cations after river and ocean efficiency"],
    ], "Main site and rock inputs. The full list of 25 priors with sources is in `config.yaml` and `data/parameters_*.csv`.",
        widths=[30, 26, 44])
    D.p("The protocol requirements were tabulated first (`report/protocol_requirements.md`, 33 rows with section numbers, plus "
        "14 questions for Isometric). The rows rated high difficulty on Andosols are: the export route to the ocean on a "
        "small island with short streams and groundwater discharge; the choice of soil-based quantification where bulk "
        "density, organic carbon and tracer contrast are all awkward; the significance test on base cations; the rule that "
        "removal counts only when cations leave the near-field zone; and bulk density on allophanic soils that change when dried.")

    # ---------------------------------------------------------------------------------
    D.h2("3. Question (a): detectability and sample numbers")
    D.h3("3.1 What the soil mass balance could detect (Model 1)")
    D.p(f"Model 1 simulates composite soil samples before and after spreading, with soil heterogeneity, application "
        f"unevenness (coefficient of variation {N.r('model1', 'app_cv', nd=2)}), analytical error and a "
        f"{N.r('model1', 'fs_rel_err', nd=2, as_pct=False)} relative error on the rock's own composition, and applies the "
        f"protocol's one-tailed test at alpha 0.05. The result depends first on tracer contrast, the ratio of the tracer in "
        f"the rock to the tracer in the soil. Two soil parents bracket the site (A15): basaltic tephra and trachytic pumice.")
    tc = N.csv("model1_tracer_contrast.csv")
    D.table(["Soil parent", "Element", "Contrast P5", "Contrast P50", "Contrast P95"],
            [[r.parent, r.element, fnum(r.contrast_p05, 1), fnum(r.contrast_p50, 1), fnum(r.contrast_p95, 1)] for r in tc.itertuples()],
            f"Rock-to-soil concentration ratio for candidate tracers and for Ca+Mg [{N.table('model1_tracer_contrast.csv', 'all rows')}]. "
            f"A ratio near 1 means the rock cannot be told from the soil with that element.", widths=[16, 12, 12, 12, 12])
    md = N.csv("model1_min_detectable_tau.csv")
    md = md[(md.cv == 0.15) & (md.depth_m == 0.1) & (md.post_add == 1.0) & md.rate_t_ha.isin([40, 80, 100])]
    ns = sorted(md.n.unique())
    rows = []
    for (par, rate), h in md.groupby(["parent", "rate_t_ha"]):
        h = h.set_index("n").mdtau
        rows.append([par, str(int(rate))] + ["none" if pd.isna(h[n]) else fnum(h[n], 2) for n in ns])
    D.table(["Soil parent", "Rate (t/ha)"] + [f"n = {n}" for n in ns], rows,
            f"Smallest dissolved fraction detectable with 80% power, by number of composite samples per treatment and round "
            f"(titanium tracer, soil CV 15%, 0-10 cm sampling) [{N.table('model1_min_detectable_tau.csv', 'cv 0.15, depth 0.1 m, post_add 1.0')}]. "
            f"\"none\" means that even complete dissolution would not reach 80% power.")
    D.fig("fig_m1_mdtau_vs_n.png", "Model 1: smallest detectable dissolution fraction against samples per treatment, for the two soil parents.")
    D.p(f"Appendix 3 of the protocol suggests one sample per 0.075 ha in the control and treatment plots of a 3-plot design "
        f"({cite('isoEW')}), which for the planned plot groups gives {N.r('model1', 'appendix3_samples_per_treatment', nd=0)} samples "
        f"per treatment. At 30 samples, the nearest number in the simulated sweep, the power to detect a dissolved fraction of "
        f"0.25 at 40 t/ha is {N.r('model1', 'power_tau025_basaltic_40t_n30', nd=2)} on basaltic soils and "
        f"{N.r('model1', 'power_tau025_trachytic_40t_n30', nd=2)} on trachytic soils; the power to detect 0.5 at "
        f"100 t/ha is {N.r('model1', 'power_tau05_basaltic_100t_n30', nd=2)} and {N.r('model1', 'power_tau05_trachytic_100t_n30', nd=2)}. "
        f"Across the prior for the soil's tracer level, the share of plausible soils on which 35 samples reach 80% power for a "
        f"fraction of 0.25 at 40 t/ha is {N.r('model1', 'prior_power_share_ge80_basaltic', nd=2)} (basaltic) and "
        f"{N.r('model1', 'prior_power_share_ge80_trachytic', nd=2)} (trachytic). Sensitivity runs on the correlation between "
        f"tracer and cations, spreading unevenness and feedstock error move the detectable fraction at 100 t/ha and 30 samples "
        f"over the range {N.r('model1', 'mdtau_100t_basaltic_range_sens', nd=2)} (basaltic) and "
        f"{N.r('model1', 'mdtau_100t_trachytic_range_sens', nd=2)} (trachytic). The 1 t/ha rate cannot be detected with any "
        f"number of samples tested (up to 100).")
    claim(N.raw("model1", "mdtau_basaltic_1t_n100") is None and N.raw("model1", "mdtau_trachytic_1t_n100") is None,
          "1 t/ha is undetectable at n = 100")

    D.h3("3.2 What the soil mass balance can see on these soils")
    vis = "visible_dissolution_0_10cm_rock"
    D.p(f"Detecting a dissolved fraction assumes the dissolved cations have left the sampled layer. In Model 2 they have not: "
        f"they sit on exchange sites in the top 10 cm. The share of the rock that shows as cation loss from 0-10 cm is "
        f"{N.r('trial_statistics', vis + '40', '3', nd=1, as_pct=True)}, {N.r('trial_statistics', vis + '40', '5', nd=1, as_pct=True)} and "
        f"{N.r('trial_statistics', vis + '40', '10', nd=1, as_pct=True)} at years 3, 5 and 10 for 40 t/ha, and "
        f"{N.r('trial_statistics', vis + '100', '10', nd=1, as_pct=True)} at year 10 for 100 t/ha (D15). These are far below the "
        f"detectable fractions in the table above. On high-CEC variable-charge soils the method therefore measures the "
        f"export of cations from the layer, which is slow, and not the dissolution of the rock, which is not. This is the "
        f"cation-storage control described by {cite('kanzaki2025')}, in a strong form.")

    D.h3("3.3 Trial design and statistics")
    ts = "trial_statistics"
    D.p(f"The trial statistics module treats the plot as the experimental unit and cores as subsamples (A35), simulates the "
        f"planned layout (5 treatments in 4 blocks, 80 m plots, 6 analysed cores per plot; {cite('usertrial')}) "
        f"{N.r(ts, 'n_sim', nd=0)} times per case, and applies the tests the user asked about: t-tests, analysis of variance "
        f"in randomised blocks, multivariate analysis of variance with Pillai's trace, Holm-adjusted contrasts "
        f"({cite('holm1979')}), mixed models and variance components.")
    yr4 = ["1", "3", "5", "10"]
    D.table(["Test (rock 40 t/ha against control)", "Year 1", "Year 3", "Year 5", "Year 10"], [
        ["Protocol: one-tailed test for a fall in Ca+Mg"] + [N.r(ts, "protocol_ttest_power_planned_rock40", y) for y in yr4],
        ["Same test, rock 100 t/ha"] + [N.r(ts, "protocol_ttest_power_planned_rock100", y) for y in yr4],
        ["Same test, 48 m plots in 6 blocks"] + [N.r(ts, "protocol_ttest_power_small_plots_rock40", y) for y in yr4],
        ["Holm-adjusted contrast, exchangeable base saturation"] + [N.r(ts, "holm_bs_power_planned_rock40", y) for y in yr4],
        ["Holm-adjusted contrast, soil pH"] + [N.r(ts, "holm_ph_power_planned_rock40", y) for y in yr4],
        ["MANOVA (Ca+Mg, pH, base saturation), all treatments"] + [N.r(ts, "manova_power_planned", y) for y in yr4],
    ], "Power (share of simulated trials significant at alpha 0.05) in the planned layout, with plot-to-plot variance at a quarter "
       "of core-to-core variance. A power near 0.05 means the test fires no more often than by chance.", widths=[40, 12, 12, 12, 12])
    D.fig("fig_stats_power.png", "Trial statistics: power against years after spreading for the protocol test and for the responses that do move.")
    feas = N.csv("stats_feasibility.csv").set_index("layout")
    D.p(f"The planned layout does not fit the land: 20 plots of 80 m with alleys need "
        f"{N.c('stats_feasibility.csv', 'area_needed_ha', nd=1, layout='planned_5x4_80m')} ha against 10 ha available, and at most "
        f"{N.r(ts, 'plots_fit_10ha_by_side', '80', nd=0)} such plots fit. Two layouts fit: 4 treatments in 3 blocks of 80 m plots "
        f"({N.c('stats_feasibility.csv', 'area_needed_ha', nd=1, layout='fits_10ha_4x3_80m')} ha) or 5 treatments in 6 blocks of 48 m "
        f"plots ({N.c('stats_feasibility.csv', 'area_needed_ha', nd=1, layout='small_plots_5x6_48m')} ha). Blocks buy more power than "
        f"cores (`data/derived/stats_allocation.csv`), so the smaller plots in more blocks are the better use of 10 ha. "
        f"A rock by biochar factorial in 4 blocks of 48 m plots needs "
        f"{N.c('stats_feasibility.csv', 'area_needed_ha', nd=1, layout='biochar_2x2_4blocks_48m')} ha.")
    claim(not bool(feas.loc["planned_5x4_80m", "fits"]), "the planned layout does not fit 10 ha")
    vc = N.csv("stats_variance_components.csv")
    D.p(f"Three further points for the analysis plan. Pooling cores as if they were independent plots (pseudo-replication) "
        f"inflates significance and is not used. A signed-rank test on 4 plot pairs cannot reach significance at all "
        f"(maximum power {N.r(ts, 'wilcoxon_4_plots_max_power', nd=2)}), so non-parametric fall-backs need more blocks. And a mixed "
        f"model with plots as random effects gave the same decision as the simpler test on plot means in "
        f"{N.r(ts, 'mixed_vs_plot_mean_same_decision', nd=0, as_pct=True)} of checked simulations, so plot means are an adequate primary "
        f"analysis. With 20 plots the between-plot share of variance is poorly estimated: when its true value is "
        f"{N.c('stats_variance_components.csv', 'true_between_plot_share', nd=2, layout='planned_5x4_80m', year=5, var_ratio=0.25)}, "
        f"the estimate spans {N.cr('stats_variance_components.csv', ['est_share_p10', 'est_share_p90'], nd=2, layout='planned_5x4_80m', year=5, var_ratio=0.25)} "
        f"(P10 to P90).")
    claim(len(vc) >= 1, "variance components table present")
    D.p("Answer to (a). On basaltic soils no feasible number of samples detects dissolution at 40 t/ha by titanium mass "
        "balance, and on any soil the protocol's test looks for a cation loss that the Andosol delays for decades. The trial "
        "should still take the protocol's samples, because the baseline and the tracer data are needed, but its primary "
        "evidence in the first years will be exchangeable bases, pH and porewater, not the total-element mass balance. "
        "Whether Isometric accepts that evidence is question 14 in the list for Isometric.")

    # ---------------------------------------------------------------------------------
    D.h2("4. Question (b): the creditable fraction after Andosol losses")
    D.h3("4.1 Where the cations go (Model 2)")
    m2 = "model2"
    D.p(f"In the central run at 40 t/ha the rock releases {N.r(m2, 'release_frac_40t', '1', nd=1, as_pct=True)} of its base-cation "
        f"charge in year 1, {N.r(m2, 'release_frac_40t', '10', nd=1, as_pct=True)} by year 10 and "
        f"{N.r(m2, 'release_frac_40t', '30', nd=1, as_pct=True)} by year 30. Pore-water pH in the top 10 cm rises from "
        f"{N.r(m2, 'ph_top_insitu_start', nd=2)} to {N.r(m2, 'ph_top_insitu_40t', '10', nd=2)} at year 10 and "
        f"{N.r(m2, 'ph_top_insitu_40t', '30', nd=2)} at year 30, while the no-rock plot with 50 kg N/ha drifts down to "
        f"{N.r(m2, 'ph_top_insitu_ctrl_y30', nd=2)}. The dissolution slows as pH rises, which is why 100 t/ha dissolves a smaller "
        f"fraction than 40 t/ha. Almost all of the released charge displaces acidity on exchange sites: the sorbed share is "
        f"{N.r(m2, 'sorb_share_40t', '10', nd=1, as_pct=True)} at year 10 and {N.r(m2, 'sorb_share_40t', '30', nd=1, as_pct=True)} at year 30. "
        f"The share exported below 60 cm as alkalinity by year 30 is {N.r(m2, 'export_share_40t', '30', nd=1, as_pct=True)} at 40 t/ha, "
        f"{N.r(m2, 'export_share_100t', '30', nd=1, as_pct=True)} at 100 t/ha and {N.r(m2, 'export_share_1t_y30', nd=1, as_pct=True)} at 1 t/ha.")
    D.p(f"The reason is capacity. The exchange acidity that must be neutralised before the soil stops holding cations is "
        f"about {N.r(m2, 'acid_capacity_top_eq_ha_central', nd=0)} eq/ha in 0-20 cm and {N.r(m2, 'acid_capacity_sub_eq_ha_central', nd=0)} "
        f"eq/ha in 20-60 cm in the central case, against {N.r(m2, 'release_40t_y1_eq_ha', nd=0)} eq/ha released in year 1 at 40 t/ha. "
        f"The 300-run hypercube over soil, rock and water inputs gives the same picture: sorbed share at year 30 "
        f"{N.r(m2, 'lhs_sorb_share_y30_p10_p50_p90', nd=1, as_pct=True, sep=' / ')} and exported share "
        f"{N.r(m2, 'lhs_export_share_y30_p10_p50_p90', nd=1, as_pct=True, sep=' / ')} (P10 / P50 / P90). Rainfall at the low end "
        f"does not change it ({N.r(m2, 'low_rain_export_share_40t_y30', nd=1, as_pct=True)} exported at year 30). Calcite never "
        f"approaches saturation in the column (highest saturation index {N.r(m2, 'si_calcite_max', nd=2)}), so no carbonate "
        f"forms in the soil.")
    D.fig("fig_m2_cation_fate.png", "Model 2 (PHREEQC): where rock-derived cations go in 0-60 cm, by application rate, as shares of the cations released so far.")
    D.fig("fig_m2_profiles.png", "Model 2: profiles of pore-water pH and exchanger base saturation at 40 t/ha.")

    D.h3("4.2 Strong acids and the choice of accounting method")
    D.p(f"The protocol deducts weathering by acids other than carbonic acid ({cite('isoEW')}, Methods A, B and C). On this "
        f"site the three methods diverge. Method A uses anions in porewater: sea spray alone carries about "
        f"{N.r(m2, 'marine_anion_flux_eq_ha_yr_control', nd=0)} eq/ha/yr of chloride and sulfate through the no-rock column, of the "
        f"same order as the rock's release in year 1, so Method A is workable only as rock minus control (question 11 for Isometric). "
        f"Method B uses the efficiency factor of {cite('dietzen2023')} with pH at the start and end of each period: computed at "
        f"in-situ pH the factor at 40 t/ha is {N.r(m2, 'method_b_insitu_40t', '1', nd=2)} in year 1 and "
        f"{N.r(m2, 'method_b_insitu_40t', '30', nd=2)} in year 30, but computed at laboratory pH it is "
        f"{N.r(m2, 'method_b_lab_40t', '1', nd=2)} and {N.r(m2, 'method_b_lab_40t', '30', nd=2)} (D13, question 10 for Isometric). "
        f"Method C deducts 1 to 2 mol of acidity per mol of fertiliser nitrogen (A24).")
    acc = [("40t_N50_A_net", "A, rock minus control"), ("40t_N50_A_absolute", "A, absolute anions on the rock plot"),
           ("40t_N50_B_insitu_net", "B, in-situ pH, applied after sorption"), ("40t_N50_B_insitu_gross", "B, in-situ pH, applied to gross weathering"),
           ("40t_N50_B_lab_net", "B, laboratory pH, applied after sorption"), ("40t_N50_B_lab_gross", "B, laboratory pH, applied to gross weathering"),
           ("40t_N50_C", "C, fertiliser acidity")]
    D.table(["Reading of the non-carbonic deduction", "Creditable fraction, year 10", "Creditable fraction, year 30", "Net removal, year 30 (t CO2e/ha)"],
            [[lab, p3(N, case, "credit_frac", 10, nd=1, as_pct=True), p3(N, case, "credit_frac", 30, nd=1, as_pct=True), p3(N, case, "net", 30)]
             for case, lab in acc],
            "Creditable fraction of dissolved cations and net removal at 40 t/ha under each reading of the protocol "
            "(planning P30 / P50 / P90). The method matters little while almost all cations are still sorbed.", widths=[40, 20, 20, 20])
    D.fig("fig_m4_creditable_fraction.png", "Model 4: creditable share of weathered cations over time under each accounting reading (medians).")

    D.h3("4.3 River and ocean (Model 3)")
    m3 = "model3"
    D.p(f"For the alkalinity that does leave the soil, the single mixing point river model keeps "
        f"{N.r(m3, 'eta_river_used', nd=3)}: with drainage alkalinity raised by only "
        f"{N.r(m3, 'drainage_alk_meq_l', '40 t/ha, year 30 (Model 2)', nd=3)} meq/L the stream stays undersaturated in calcite "
        f"(highest saturation index in the mix {N.r(m3, 'max_si_calcite_mix_model2_cases', nd=2)}). An upper-bound case, all of "
        f"year 1 release at 100 t/ha leaving in the lowest drainage, does precipitate calcite and keeps only "
        f"{N.r(m3, 'eta_river_by_case', 'upper bound: all of year-1 release at 100 t/ha, 392 mm drainage', nd=2)}; it shows what "
        f"would matter if the soil released its cations quickly. The ocean factor is "
        f"{N.r(m3, 'eta_ocean_p5_p30_p50_p95', 0, nd=3)} to {N.r(m3, 'eta_ocean_p5_p30_p50_p95', 3, nd=3)} (P5 to P95), "
        f"{N.r(m3, 'eta_ocean_warmest_month_p50', nd=3)} in the warmest month and {N.r(m3, 'eta_ocean_pco2_plus70_p50', nd=3)} "
        f"with atmospheric pCO2 70 ppm higher. Whether groundwater and spring discharge to short coastal streams counts as "
        f"riverine transport at all is questions 1, 6 and 7 for Isometric (A7).")
    D.fig("fig_m3_downstream.png", "Model 3: calcite saturation at the river mixing point and the distribution of the ocean retention factor.")
    D.p(f"Answer to (b). After Andosol losses the creditable fraction of dissolved cations is "
        f"{p3(N, C, 'credit_frac', 1, nd=1, as_pct=True)} at year 1, {p3(N, C, 'credit_frac', 10, nd=1, as_pct=True)} at year 10 and "
        f"{p3(N, C, 'credit_frac', 30, nd=1, as_pct=True)} at year 30 (planning P30 / P50 / P90, 40 t/ha, Method A). The loss is "
        f"sorption, which the protocol calls temporary: the cations are expected to leave eventually, but not within the 30 "
        f"years modelled. Median sorbed share in Model 4 is {N.r('model4', 'ns_share_40t_p50', '30', nd=1, as_pct=True)} at year 30.")

    # ---------------------------------------------------------------------------------
    D.h2("5. Question (c): net removal per hectare, years 1 to 30")
    rows = []
    for metric, lab, nd in [("tau", "Fraction of rock dissolved", 3), ("stored", "Stored under Equation 4 (t CO2e/ha)", 3),
                            ("physical", "Physical removal: alkalinity past 60 cm, after river and ocean (t CO2e/ha)", 3),
                            ("emissions", "Project emissions (t CO2e/ha)", 2), ("net", "Net removal (t CO2e/ha)", 2),
                            ("cert_floor", "Net with issuance at the protocol P30 of the measurement, floored at zero (t CO2e/ha)", 2),
                            ("cert", "Same, not floored: shows the size of the measurement penalty (t CO2e/ha)", 2)]:
        rows.append([lab] + [p3(N, C, metric, y, nd=nd) for y in yrs])
    D.table(["Quantity (cumulative)"] + [f"Year {y}" for y in yrs], rows,
            "Model 4 at 40 t/ha, pasture, 50 kg N/ha, Method A, basaltic soil parent for the measurement term: planning "
            "P30 / P50 / P90 of each quantity's own distribution.", widths=[30, 14, 14, 14, 14, 14])
    D.fig("fig_m4_fan.png", "Model 4: fan charts at 40 t/ha of the net after the measurement penalty and of the physical removal net of emissions.")
    em = [("e_haulage", "Road haulage of rock"), ("e_spreading", "Loading and spreading"), ("e_feedstock", "Quarry emissions allocated to fines"),
          ("e_monitoring", "Monitoring (sampling trips, shipping, analysis)"), ("emissions", "Total")]
    D.table(["Emission term (t CO2e/ha, cumulative to year 30)", "P30 / P50 / P90"], [[lab, p3(N, C, m, 30, nd=3)] for m, lab in em],
            "Project emissions at 40 t/ha by term. All factors are placeholders with ranges (A26): they must be replaced by "
            "documented factors under the GHG Accounting Module.", widths=[60, 40])
    mon, tot = N.cell_raw(S4, "P50", case=C, metric="e_monitoring", year=30), N.cell_raw(S4, "P50", case=C, metric="emissions", year=30)
    claim(mon > 0.5 * tot, "monitoring is the largest emission term at year 30")
    D.p(f"Net removal is stored removal minus emissions. Stored removal under Equation 4 is {p3(N, C, 'stored', 30, nd=3)} "
        f"t CO2e/ha at year 30, against a potential of {N.r('model4', 'potential_t_co2_ha_40t_p50', nd=1)} t CO2e/ha if every cation "
        f"dissolved and reached the ocean. It is smaller than the physical removal of {p3(N, C, 'physical', 30, nd=3)} because "
        f"Equation 4 also deducts cations taken off in grazed biomass and any new carbonate, and the model subtracts both from "
        f"the small share that is not sorbed although its PHREEQC column has no plant uptake (A38). That is the conservative "
        f"reading; with the physical removal in its place the net at year 30 would be {p3(N, C, 'physical_net', 30)}, which is "
        f"hardly different. Emissions reach {p3(N, C, 'emissions', 30)} t CO2e/ha, most of it monitoring, which "
        f"accrues every year while the one-off haulage and spreading do not. The net at planning P30 therefore falls from "
        f"{N.c(S4, 'P30', case=C, metric='net', year=1)} at year 1 to {N.c(S4, 'P30', case=C, metric='net', year=30)} at year 30.")
    sob = N.csv("model4_sobol_y30.csv").sort_values("ST", ascending=False).head(5)
    sc = N.csv("model4_sobol_cert_y30.csv").sort_values("ST", ascending=False).head(3)
    sp = N.csv("model4_sobol_physical_y10.csv").sort_values("ST", ascending=False).head(5)
    rows = [["Net removal, year 30", r.label, fnum(r.S1, 2), fnum(r.ST, 2)] for r in sob.itertuples()]
    rows += [["Net after measurement penalty, year 30", r.label, fnum(r.S1, 2), fnum(r.ST, 2)] for r in sc.itertuples()]
    rows += [["Physical removal, year 10", r.label, fnum(r.S1, 2), fnum(r.ST, 2)] for r in sp.itertuples()]
    D.table(["Output", "Input", "First-order index", "Total index"], rows,
            f"Sobol variance shares at 40 t/ha [{N.table('model4_sobol_y30.csv', 'top 5 by total index')}, "
            f"{N.table('model4_sobol_cert_y30.csv', 'top 3 by total index')}, {N.table('model4_sobol_physical_y10.csv', 'top 5 by total index')}]. "
            f"The first-order index is the share of output variance explained by the input alone; the total index adds its interactions.",
            widths=[30, 34, 16, 14])
    D.fig("fig_m4_sensitivity.png", "Model 4: Sobol indices and tornado chart for net removal at year 30.")
    D.p(f"Three different things drive three different outputs. Net removal follows the emission placeholders. The net "
        f"after the measurement penalty follows soil heterogeneity, because the standard error of the soil mass balance on a "
        f"basaltic soil is {N.r('model4', 'se_stored_40t_basaltic_p50_y30', nd=1)} t CO2e/ha (median, year 30) against "
        f"{N.r('model4', 'se_stored_40t_trachytic_p50_y30', nd=1)} on a trachytic soil. The physical removal follows the soil's "
        f"exchange chemistry and the nitrate leaching share. A reader who wants the single most honest summary of (c) should "
        f"take the physical removal and the creditable fraction, and treat the net as a statement about monitoring logistics.")
    rate_rows = []
    for r in (1, 40, 100):
        case = f"{r}t_N50_A_net"
        rate_rows.append([str(r), p3(N, case, "tau", 30, nd=2), p3(N, case, "physical", 30, nd=3), p3(N, case, "emissions", 30), p3(N, case, "net", 30)])
    D.table(["Rate (t/ha)", "Fraction dissolved, year 30", "Physical removal, year 30", "Emissions, year 30", "Net removal, year 30"], rate_rows,
            "The three rates of the brief at year 30 (t CO2e/ha, planning P30 / P50 / P90, 50 kg N/ha, Method A).", widths=[10, 22, 22, 22, 22])
    D.p("Answer to (c). At planning P30 the net removal per hectare is negative at every rate and every year to 30, and it "
        "stays negative at planning P90. This is a statement about timing on a high-capacity soil and about project "
        "emissions, not evidence that the rock fails to weather. No certificate would be issued on these numbers, and the "
        "model gives no year within its 30-year horizon at which that changes at 40 t/ha.")

    # ---------------------------------------------------------------------------------
    D.h2("6. Question (d): value of information of the first measurements")
    D.p(f"Value of information is the expected gain in the planning P30 of a target if a measurement removed the uncertainty "
        f"of the inputs it informs (D12). The estimator is noisy, so each target carries a noise floor: the largest gain the "
        f"same estimator finds for twenty sets of random inputs that do nothing. A measurement is ranked only where it clears "
        f"the floor (D18). Because a P30 is not an average, the quantity can also be negative, which means that resolving the "
        f"input would lower the expected P30; negative values are shown and never ranked. Ten candidate first measurements "
        f"were tested on four targets. Number clearing the floor: {N.r('model4', 'voi_above_floor_count', 'cert_y30', nd=0)} for the net "
        f"after the measurement penalty at year 30, {N.r('model4', 'voi_above_floor_count', 'net_y30', nd=0)} for net removal at year 30, "
        f"{N.r('model4', 'voi_above_floor_count', 'physical_y30', nd=0)} for physical removal at year 30 and "
        f"{N.r('model4', 'voi_above_floor_count', 'tau_y10', nd=0)} for the fraction dissolved at year 10.")
    T_FIRST = D.n_tab + 1
    unit = lambda u: "" if u == "fraction" else " t CO2e/ha"
    any_marginal = bool(fm.marginal.astype(bool).any())
    head = ["Rank", "Measurement", "Target on which it counts", "Gain in planning P30", "Noise floor", "Share of the resolvable gain",
            "Indicative cost (EUR)", "Ranking index (share per 1,000 EUR)"] + (["Note"] if any_marginal else [])
    D.table(head,
            [[str(int(r["rank"])), r.measurement, r.target_label, fsig(r.gain, 2) + unit(r.unit), fsig(r.noise_floor, 2),
              fnum(100 * r.share_of_resolvable, 1) + "%", fnum(r.cost_eur, 0), fnum(100 * r.share_per_keur, 1)]
             + ([("marginal" if bool(r.marginal) else "")] if any_marginal else []) for _, r in fm.iterrows()],
            f"First measurements, merged across targets by one rule (D18): a gain counts if it clears the noise floor and is at "
            f"least 1% of the resolvable gain of the target (its mean minus its P30); target priority (net after penalty, net, "
            f"physical, fraction dissolved), then gain per euro; each measurement once; no padding "
            f"[{N.table('model4_first_measurements.csv', 'all rows')}]. The floor depends on how many inputs a measurement "
            f"informs, so it differs between rows of one target. Costs are indicative (A28). The index is in percentage "
            f"points of the resolvable gain per 1,000 EUR; it ranks within a target and is not a return.",
            widths=([5, 27, 18, 12, 8, 10, 9, 10, 8] if any_marginal else [5, 29, 20, 13, 9, 10, 9, 10]))
    D.fig("fig_m4_voi.png", "Model 4: value of information for the net after the measurement penalty at year 30; the dotted marks are the noise floor.")
    voi = N.csv("model4_voi.csv")
    tg = [("cert_y30_A_net", "Net after penalty, y30"), ("net_y30_A_net", "Net, y30"), ("physical_y30", "Physical, y30"), ("tau_y10", "Fraction dissolved, y10")]
    rows = []
    for m in voi.measurement.unique():
        row = [m]
        for t, _ in tg:
            h = voi[(voi.measurement == m) & (voi.target == t)].iloc[0]
            row.append(f"{fsig(h.voi_t_ha, 2)} ({'yes' if bool(h.above_floor) else 'no'})")
        rows.append(row)
    D.table(["Measurement"] + [lab for _, lab in tg], rows,
            f"Gain in planning P30 for every candidate measurement on every target, with whether it clears that target's noise "
            f"floor [{N.table('model4_voi.csv', 'four targets, all measurements')}]. Units are t CO2e/ha except the last column, a fraction.",
            widths=[40, 15, 15, 15, 15])
    D.p("Three cautions apply. First, the gain per euro is a ranking index and not a return: at 40 t/ha the net balance is "
        "negative from planning P30 to P90, so no measurement changes the credits a trial would earn. Second, the estimate "
        "assumes each measurement removes all uncertainty in its inputs, which flatters the laboratory rate tests: the lab "
        "simulator in section 7 shows that a batch series leaves most of the field-rate uncertainty in place. Third, costs "
        "are indicative. The practical reading is that the cheap baseline measurements come first, that a pilot of soil "
        "heterogeneity and tracer levels decides whether a soil mass balance is worth attempting at all, and that a log of "
        "monitoring trips is the only way to replace the placeholder that drives the net.")

    # ---------------------------------------------------------------------------------
    D.h2("7. Question (e): a forward model that updates as data arrive")
    D.h3("7.1 The updater")
    up = "update"
    D.p("`models/update_with_field_data.py` reads field and lab results from `data/field` (templates in "
        "`data/field/templates`, instructions in `data/field/README.md`) and updates the model in two stages (D17). "
        "Measurements of a single input, such as baseline CEC, base saturation, pH, bulk density, subsoil bases, feedstock "
        "analyses, soil heterogeneity or a mesocosm rate, update that input's prior exactly on a fine grid. Measurements that "
        "need the soil model, such as drainage, the pH change against control, the dissolution visible to soil mass balance "
        "or cation export from lysimeters, then reweight the Monte Carlo sample through the Model 2 emulator. The script "
        "writes the prior and updated percentiles of every input and of net removal, and a file of proposed prior overrides "
        "that a person must review before it is applied. It never changes the priors itself.")
    wr = N.raw(up, "selftest_width_ratio_by_input")
    D.p(f"No real observations exist ({N.r(up, 'real_observations', nd=0)} on disk), so the updater was tested on synthetic "
        f"data drawn from a known truth (A37). It updated {N.r(up, 'selftest_inputs_updated', nd=0)} inputs; the 90% interval of each "
        f"narrowed to a median of {N.r(up, 'selftest_median_width_ratio', nd=2)} of its prior width, and the truth lay inside the updated "
        f"90% interval for {N.r(up, 'selftest_truth_in_post90_share', nd=0, as_pct=True)} of them. The effective sample size after "
        f"the model-based stage was {N.r(up, 'selftest_ess_stage2', nd=0)} of {N.r(up, 'selftest_n', nd=0)} draws. Net removal at year 30 "
        f"hardly moved: prior {N.r(up, 'selftest_net_y30_prior_p30_p50_p90', nd=2, sep=' / ')}, updated "
        f"{N.r(up, 'selftest_net_y30_post_p30_p50_p90', nd=2, sep=' / ')} (P30 / P50 / P90; synthetic truth {N.r(up, 'selftest_net_y30_truth', nd=2)}). "
        f"That is the expected result: the synthetic soil and rock data sharpen the soil terms, but net removal is set by "
        f"monitoring emissions, which only a logistics record can inform.")
    claim(min(wr.values()) < 0.3, "the updater narrows at least one input substantially")
    D.fig("fig_update_selftest.png", "Updater self-test on synthetic data (not field results): priors and updated distributions of the inputs, and net removal.")

    D.h3("7.2 Lab tests before the field")
    lab = "lab"
    D.p(f"`models/lab_simulator.py` predicts what batch reactors, soil columns and mesocosms would show before they are run, "
        f"and `report/lab_test_plan.md` turns that into a plan. Batch reactors (pH-stat, three pH values, five sampling "
        f"times, three replicates) recover the pH order of dissolution with a standard error near "
        f"{N.c('lab_batch_design.csv', 'se_order_lab', nd=3, design='3 pH x 3 replicates')} in the reactor. With an allowance of "
        f"{fnum(cfg['lab']['lab_order_extra_sd'], 2)} for the step from a stirred reactor to soil (config `lab.lab_order_extra_sd`), the "
        f"order's SD narrows from {N.r(lab, 'batch_order_sd_prior_after', 0, nd=3)} to {N.r(lab, 'batch_order_sd_prior_after', 1, nd=3)}. "
        f"Batch reactors inform the field rate only through "
        f"the lab-to-field factor ({cite('white2003')}; A36). Soil columns flushed with three years of drainage in 16 weeks retain "
        f"{N.r(lab, 'column_retained_share_40_100_p50', 0, nd=1, as_pct=True)} of the released charge at 40 t/ha and leach "
        f"{N.r(lab, 'column_leached_share_40_100_p50', 0, nd=1, as_pct=True)}: a column test confirms retention and will not show "
        f"alkalinity export. Mesocosms run for 12 months release {N.r(lab, 'mesocosm_release_frac_40_100_p50', 0, nd=1, as_pct=True)} of "
        f"the rock at 40 t/ha and {N.r(lab, 'mesocosm_release_frac_40_100_p50', 1, nd=1, as_pct=True)} at 100 t/ha and raise base "
        f"saturation in 0-10 cm by {N.r(lab, 'mesocosm_d_bs_0_10cm_40_100_p50', nd=3, sep=' and ')} and pH by "
        f"{N.r(lab, 'mesocosm_d_ph_0_10cm_40_100_p50', nd=2, sep=' and ')}. The smallest number of mesocosms per treatment that "
        f"gives 80% power on base saturation at 40 t/ha is {N.r(lab, 'mesocosm_n_for_power80_bs_40t', nd=0)}.")
    mp = N.csv("lab_mesocosm_power.csv")
    D.table(["Rate (t/ha)", "Mesocosms per treatment", "Power, base saturation", "Power, pH", "SD of log10 field rate after the test"],
            [[fnum(r.rate_t_ha, 0), str(int(r.replicates)), fnum(r.power_bs_homogenised, 2), fnum(r.power_ph_homogenised, 2), fnum(r.field_log10k_sd_after, 3)]
             for r in mp.itertuples() if int(r.replicates) in (3, 4, 6, 8)],
            f"Mesocosms after 12 months with homogenised soil: power at alpha 0.05 and what the test would teach about the field "
            f"rate (prior SD of log10 rate {fnum(mp.field_log10k_sd_prior.iloc[0], 3)}) [{N.table('lab_mesocosm_power.csv', 'replicates 3, 4, 6, 8')}].",
            widths=[12, 20, 20, 16, 32])
    D.fig("fig_lab_overview.png", "Lab simulator: predicted batch release curves, column mass balance and mesocosm power.")
    rs = N.csv("lab_recalibration_selftest.csv")
    narrow = float(rs.coverage_order.mean()) < 0.90
    D.p(f"The recalibration path was tested by simulating {N.r(lab, 'batch_selftest_n_sets', nd=0)} batch data sets at each of three "
        f"true parameter sets and fitting them. The largest bias was {N.r(lab, 'batch_selftest_max_abs_bias_order', nd=3)} in the order and "
        f"{N.r(lab, 'batch_selftest_max_abs_bias_log10k', nd=3)} in log10 of the lab rate. The nominal 95% interval from the plain "
        f"reactor-level bootstrap covered the truth in {band(N, lab, 'batch_selftest_coverage_order_plain_min_max', nd=0, as_pct=True)} "
        f"of sets for the order and {band(N, lab, 'batch_selftest_coverage_log10k_plain_min_max', nd=0, as_pct=True)} for the rate "
        f"(lowest to highest of the three truths). A coverage figure from {int(rs.n_sets.iloc[0])} sets has a sampling error of about "
        f"{fnum(100 * (0.95 * 0.05 / float(rs.n_sets.iloc[0])) ** 0.5, 0)} points. "
        + (f"The interval for the order is therefore too narrow: {len(cfg['lab']['batch_ph']) * int(cfg['lab']['batch_replicates'])} reactors "
           f"leave only {N.r(lab, 'batch_selftest_dof', nd=0)} "
           f"replicate degrees of freedom. " if narrow else "Both are consistent with the nominal level. ")
        + f"The standard error passed to the updater is widened by {N.r(lab, 'batch_selftest_widening', nd=2)} (the t multiplier over "
        f"1.96), which gives coverage of {band(N, lab, 'batch_selftest_coverage_order_widened_min_max', nd=0, as_pct=True)} for the order "
        f"and {band(N, lab, 'batch_selftest_coverage_log10k_widened_min_max', nd=0, as_pct=True)} for the rate. The spread of the fitted "
        f"order across sets ({band(N, lab, 'batch_selftest_sd_fitted_order_min_max', nd=3)}) is close to the mean bootstrap standard "
        f"error ({band(N, lab, 'batch_selftest_mean_se_order_min_max', nd=3)}), so the standard error is unbiased and only uncertain. "
        f"In the update itself the allowance for the step from reactor to soil is larger than either.")
    D.p("Answer to (e). The forward model exists, runs from one command and has been shown to recover a known truth from "
        "synthetic data. The order of work it supports is: baseline soil and feedstock replicates, then mesocosms for the "
        "field rate, then lysimeters and repeated soil rounds, with the updater run after each.")

    # ---------------------------------------------------------------------------------
    D.h2("8. A second perspective: proton budget, biochar and rock-char")
    rc = "rockchar"
    L = "rockchar_ledger_mc.csv"
    D.p("At the user's request the model was given biochar and rock-char parameters and a second way of looking at the "
        "problem (D16). The second view is a proton budget: rock alkalinity, less the acidity from nitrate leaching, fills "
        "the soil's exchange acidity like a piston, and carbonic alkalinity leaves 60 cm only once the fill passes 70 to 100% "
        "of the capacity. It needs no PHREEQC, runs in seconds, and keeps rock alkalinity and biochar carbon in separate "
        "ledgers with separate durability (D7).")
    led = N.csv(L)
    scen = [("rock", "Rock only"), ("rock_lime", "Rock plus lime (2 t/ha)"), ("rock_biochar", "Rock plus biochar (5-20 t/ha)"), ("rockchar", "Rock-char blend (10-30% biochar)")]
    yr = lambda v: "none in 300 years" if (v is None or v == float("inf")) else fnum(v, 0)
    rows = []
    for s, lab_s in scen:
        for r in (40, 100):
            h = led[(led.scenario == s) & (led.product_t_ha == r)].iloc[0]
            rows.append([lab_s, str(r), fnum(h.p_breakthrough_by_30, 2), fnum(h.p_breakthrough_by_100, 2),
                         f"{yr(h.breakthrough_yr_p10)} / {yr(h.breakthrough_yr_p50)} / {yr(h.breakthrough_yr_p90)}"])
    D.table(["Scenario", "Product (t/ha)", "Chance export has begun by year 30", "By year 100", "Year export begins (P10 / P50 / P90)"], rows,
            f"Proton-budget ledger: onset of alkalinity export below 60 cm [{N.table(L, 'rates 40 and 100 t/ha')}]. A quick screen, not a forecast: see text.",
            widths=[30, 12, 20, 12, 26])
    D.fig("fig_rc_proton_budget.png", "Proton budget at 40 t/ha (median draw) and the PHREEQC amendment runs: fraction of rock dissolved with lime, biochar and a rock-char blend.")
    lk = "ledger_check"
    D.p(f"The ledger and PHREEQC seem to disagree: at 100 t/ha the ledger has export under way by year 30 in "
        f"{N.c(L, 'p_breakthrough_by_30', nd=0, as_pct=True, scenario='rock', product_t_ha=100)} of draws, while the PHREEQC column "
        f"at 100 t/ha has exported {N.r(rc, 'phreeqc_y30_export_share', 'rock_100', nd=1, as_pct=True)} of the released charge. They "
        f"measure different things (onset against amount), so the ledger's rule was applied to the 300 PHREEQC runs themselves "
        f"(`models/ledger_check.py`). For the {N.r(lk, 'runs_60_100t', nd=0)} runs at 60 to 100 t/ha, the ledger's own "
        f"release, first order with no dependence on pH, dissolves {N.r(lk, 'release_frac_y30_60_100t_phreeqc_vs_ledger_p50', 1, nd=0, as_pct=True)} "
        f"of the rock by year 30 where PHREEQC dissolves {N.r(lk, 'release_frac_y30_60_100t_phreeqc_vs_ledger_p50', 0, nd=0, as_pct=True)} "
        f"(medians), because in PHREEQC the rising pH slows the rock. Fed with the PHREEQC release, the ledger has export begun by "
        f"year 30 in {N.r(lk, 'p_breakthrough_y30_60_100t_f85_phreeqc_vs_ledger_release', 0, nd=0, as_pct=True)} of those runs, against "
        f"{N.r(lk, 'p_breakthrough_y30_60_100t_f85_phreeqc_vs_ledger_release', 1, nd=0, as_pct=True)} with its own release, and its exported "
        f"share at year 30 is {N.r(lk, 'export_share_y30_60_100t_ledger_f85_phreeqc_release_p50_p90', nd=1, as_pct=True, sep=' / ')} "
        f"(P50 / P90) beside PHREEQC's {N.r(lk, 'export_share_y30_60_100t_phreeqc_p50_p90', nd=1, as_pct=True, sep=' / ')}; with its own "
        f"release it would be {N.r(lk, 'export_share_y30_60_100t_ledger_f85_ledger_release_p50_p90', nd=1, as_pct=True, sep=' / ')}. "
        f"Most of the disagreement is therefore about how much rock dissolves, not about storage.")
    D.p(f"Two differences remain, and they point in opposite directions. At high rates the ledger brings export forward because "
        f"it leaves out the slowing of dissolution as pH rises, so its breakthrough years are the earliest plausible and not "
        f"the expected. At 1 to 10 t/ha the soil stays acid, PHREEQC dissolves more rock than the ledger "
        f"({N.c('rockchar_ledger_vs_phreeqc.csv', 'release_frac_y30_phreeqc_p50', nd=0, as_pct=True, rates='1-10 t/ha')} against "
        f"{N.c('rockchar_ledger_vs_phreeqc.csv', 'release_frac_y30_ledger_p50', nd=0, as_pct=True, rates='1-10 t/ha')} by year 30), and "
        f"exchange equilibrium lets a little alkalinity through before the sites are full "
        f"({N.c('rockchar_ledger_vs_phreeqc.csv', 'export_share_y30_phreeqc_p50', nd=1, as_pct=True, rates='1-10 t/ha')} of the release at "
        f"the median) where the piston rule lets none. The ledger is a quick screen for when export could begin at high rates; "
        f"it is not a bound on the amount exported at any rate.")
    lcs = N.csv("rockchar_ledger_vs_phreeqc.csv")
    D.table(["Rates", "Runs", "Dissolved by year 30: PHREEQC / ledger", "Fill ratio at year 30 with PHREEQC release (P50 / P90)",
             "Same with ledger release", "Export share, PHREEQC (P50 / P90)", "Export share, ledger rule on PHREEQC release (P50 / P90)"],
            [[r.rates, str(int(r.runs)), f"{fnum(r.release_frac_y30_phreeqc_p50, 2)} / {fnum(r.release_frac_y30_ledger_p50, 2)}",
              f"{fnum(r.fill_ratio_y30_phreeqc_release_p50, 2)} / {fnum(r.fill_ratio_y30_phreeqc_release_p90, 2)}",
              f"{fnum(r.fill_ratio_y30_ledger_release_p50, 2)} / {fnum(r.fill_ratio_y30_ledger_release_p90, 2)}",
              f"{fnum(r.export_share_y30_phreeqc_p50, 3)} / {fnum(r.export_share_y30_phreeqc_p90, 3)}",
              f"{fnum(r.export_share_y30_ledger_f85_phreeqc_release_p50, 3)} / {fnum(r.export_share_y30_ledger_f85_phreeqc_release_p90, 3)}"]
             for r in lcs.itertuples()],
            f"Ledger against PHREEQC on the same 300 hypercube runs, fill fraction 0.85 [{N.table('rockchar_ledger_vs_phreeqc.csv', 'all rows')}]. "
            f"The fill ratio is net alkalinity added divided by the exchange acidity of 0-60 cm.", widths=[12, 7, 16, 18, 15, 15, 17])
    D.h3("Biochar and rock-char")
    D.p(f"In the PHREEQC amendment runs, co-applied lime or alkaline biochar raises soil pH and so slows the rock: at 40 t/ha "
        f"the fraction dissolved by year 30 is {N.r(rc, 'phreeqc_y30_release_frac', 'rock_40', nd=2)} for rock alone, "
        f"{N.r(rc, 'phreeqc_y30_release_frac', 'rock_lime_40', nd=2)} with 2 t/ha of lime, {N.r(rc, 'phreeqc_y30_release_frac', 'rock_biochar_40', nd=2)} "
        f"with central biochar, and {N.r(rc, 'phreeqc_y30_release_frac', 'rockchar_40', nd=2)} for a rock-char blend (which carries less "
        f"rock). Exported shares at year 30 stay between {fnum(min(N.raw(rc, 'phreeqc_y30_export_share').values()) * 100, 1)}% and "
        f"{fnum(max(N.raw(rc, 'phreeqc_y30_export_share').values()) * 100, 1)}% in every amendment run "
        f"[{N.table('rockchar_phreeqc.csv', 'year 30, all scenarios')}], so no tested amendment unlocks export within 30 years. "
        f"Biochar does bring its own carbon: 10 t/ha holds {N.r(rc, 'biochar_co2_t_ha_10t_100yr', '10', nd=1)} to "
        f"{N.r(rc, 'biochar_co2_t_ha_10t_100yr', '90', nd=1)} t CO2/ha after 100 years (P10 to P90, gross of production emissions; "
        f"{cite('woolf2021')}; A34), and by simple extrapolation {N.r(rc, 'biochar_co2_t_ha_10t_1000yr', '10', nd=1)} to "
        f"{N.r(rc, 'biochar_co2_t_ha_10t_1000yr', '90', nd=1)} after 1,000 years. That is a different pool with a different durability "
        f"and a different protocol; it must not be added to the weathering ledger.")
    D.p(f"Biochar also interferes with the soil mass balance. Its ash carries base cations without the rock's tracer, so a "
        f"mass balance that ignores it misreads them: the bias is {N.r(rc, 'somba_bias_rock_biochar', '40', nd=1, as_pct=True)} of the "
        f"rock's cations at 40 t/ha and {N.r(rc, 'somba_bias_rock_biochar', '1', nd=0, as_pct=True)} at 1 t/ha (medians). Any "
        f"co-applied amendment must be analysed like the feedstock (question 13 for Isometric). In the trial statistics, a "
        f"rock by biochar interaction is hard to detect even in the best case: power at year 10 is "
        f"{N.r(ts, 'biochar_interaction_power_y10', 'd_ph', nd=2)} for pH and {N.r(ts, 'biochar_interaction_power_y10', 'd_bs', nd=2)} for base saturation.")
    D.fig("fig_rc_carbon_ledger.png", "Carbon ledger at 40 t/ha of product: rock alkalinity and biochar carbon kept as separate pools.")

    # ---------------------------------------------------------------------------------
    D.h2("9. The explorer")
    D.p(f"`report/interactive/explorer.html` is a single offline file in black and white with seven tabs: soil profile "
        f"over time, a what-if panel on the Model 2 emulator, net removal (with the first-measurements list of section 6 as "
        f"the default view of its value-of-information panel), rock-char and biochar, lab mode, trial statistics and an About tab. "
        f"It embeds {N.r('explorer', 'scenarios', nd=0)} PHREEQC scenarios and a {N.r('explorer', 'grid_points', nd=0)}-point emulator "
        f"grid; {N.r('explorer', 'grid_out_of_range_share', nd=1, as_pct=True)} of grid points lie outside the range the emulator was "
        f"trained on and are flagged as such in the page. It carries no raw feedstock values.")

    # ---------------------------------------------------------------------------------
    D.h2("10. The three assumptions that matter most")
    D.ol([
        f"**Monitoring emissions of 0.005 to 0.05 t CO2e/ha/yr (A26).** A placeholder with no site record behind it. It explains "
        f"{N.r('model4', 'sobol_top5_net_y30', 0, 1, nd=2)} of the variance of net removal at year 30 and sets how negative the net "
        f"is. A logistics log from the first year replaces it.",
        f"**The Andosol's exchange capacity and how it grows with pH (A10, A11, A31).** No table of CEC at pH 7, effective CEC or "
        f"variable charge was obtained for the site's soils; Model 2 uses one exchanger per layer calibrated to literature ranges "
        f"({cite('madeira2003', 'auxtero2004')}). The finding that cations stay sorbed for 30 years rests on this capacity. In the "
        f"proton budget the subsoil's variable charge carries a total Sobol index of {fnum(N.raw(rc, 'ledger_sobol_top')[0]['ST'], 2)} "
        f"[{N.table('rockchar_ledger_sobol.csv', 'largest total index')}] for the year export begins. Baseline CEC, base saturation and "
        f"subsoil profiles replace it.",
        f"**Soil tracer level and soil heterogeneity (A15, A16, A29, A33).** Whether the trial soils are closer to the basaltic or "
        f"the trachytic endmember decides whether a soil mass balance can work at all, and soil heterogeneity explains "
        f"{N.r('model4', 'sobol_top3_cert_y30', 0, 1, nd=2)} of the variance of the net after the measurement penalty. Neither has "
        f"been measured at the site. A 30-core pilot replaces both.",
    ])
    D.p("Other limits to keep in mind: the dissolution rate is a field-scale prior spanning more than an order of magnitude; "
        "the emulator reproduces the mean of the small export term but not single draws (correlation "
        f"{N.r(m2, 'emulator_export_share_y30_corr', nd=2)} on held-out runs, D14); organic acids, preferential flow and "
        "secondary clay formation are not modelled (A31); and the documents not fetched are listed in A5. Each of these is "
        "smaller than the three above for the questions asked.")

    # ---------------------------------------------------------------------------------
    D.h2("11. Verification")
    ver = verification_rows(N, cite)
    D.table(["Check", "Result"], ver, "Checks run on this build. Test names refer to the `tests` folder.", widths=[40, 60])
    D.p("A spot-check test (`tests/test_report.py`) draws ten tagged numbers from Appendix A at random with a fixed seed, "
        "reads each again from its source file and compares it with the text. The DOI check asks Crossref, or DataCite "
        "where the DOI is registered there, for the title and year of every DOI in the reference registry and compares "
        "them with ours (`data/derived/doi_check.csv`). Sources without a DOI (protocol documents, software manuals, "
        "the 1977 soil survey) are not covered by it.")

    # ---------------------------------------------------------------------------------
    D.h2("12. Files and how to rerun")
    last_a = last_label("ASSUMPTIONS.md", r"^- \*\*A(\d+)\.")
    last_d = last_label("DECISIONS.md", r"^## D(\d+)\.")
    D.table(["File or folder", "What it is"], [
        ["`run_all.py`", "Runs every step in order with fixed seeds, then the tests. `--quick` gives a fast, coarse run."],
        ["`config.yaml`", "All priors, design choices, costs and lab settings, each with units and source."],
        ["`models/`", "Model 1 to 4, rock-char, trial statistics, lab simulator, updater, explorer and report builders."],
        ["`data/derived/`", "Every table behind this report, and `results.json` with the headline numbers of each module."],
        ["`data/field/`", "Templates and instructions for field and lab data; the updater reads from here."],
        ["`report/protocol_requirements.md`", "Protocol requirements table and the questions for Isometric."],
        ["`report/lab_test_plan.md`", "Lab test plan produced by the lab simulator."],
        ["`report/interactive/explorer.html`", "Offline explorer."],
        ["`ASSUMPTIONS.md`, `DECISIONS.md`", f"Every assumption (A1 to A{last_a}) and decision (D1 to D{last_d}) with its reason."],
        ["`README.md`", "How to run, what is where, and the three assumptions that matter most."],
        ["`tests/`", "pytest checks, including the non-disclosure scan of files, history and this PDF."],
    ], "Main files. Raw inputs, including the feedstock analysis, are in `data/raw`, which is not in git.", widths=[34, 66])
    D.p("To rerun everything: `.venv/bin/python run_all.py`. To update with field data: fill a template in `data/field`, then "
        "`.venv/bin/python run_all.py update`.")

    # ---------------------------------------------------------------------------------
    D.h2("Appendix A. Source of every tagged number")
    rows = []
    for r in N.rows:
        sel = json.loads(r["selector"])
        where = " > ".join(sel["keys"]) if "keys" in sel else (sel["table"] if "table" in sel else
                                                             "; ".join(f"{k}={v}" for k, v in sel["filters"].items()) + " | " + ", ".join(sel["cols"]))
        rows.append([r["tag"], f"`{r['file'].replace('data/derived/', '')}`", where, r["shown"]])
    D.table(["Tag", "File in data/derived", "Key, or row filter and columns", "As shown"], rows,
            "Every number tagged in the text, with the file and key it was read from at build time.", widths=[7, 27, 46, 20])

    D.h2("Appendix B. References")
    D.ul([REF[k] for k in sorted(cite.used, key=lambda k: REF[k].lower())])

    for kind, b in D.blocks:
        if kind == "table":
            for r in b["rows"]:
                for j, c in enumerate(r):
                    r[j] = c.replace("{T_FIRST}", str(T_FIRST))
    return D, cite, fm


def first_five_sentence(N, fm):
    top = fm.head(5)
    names = "; ".join(f"({int(r['rank'])}) {r.measurement[0].lower() + r.measurement[1:]}" for _, r in top.iterrows())
    tag = N.table("model4_first_measurements.csv", "first five rows")
    lead = "The first five measurements by value of information are" if len(top) == 5 else \
        f"Only {len(top)} measurements clear the noise floor; in order they are"
    return f"{lead}: {names} [{tag}]."


def verification_rows(N, cite):
    rows = []
    p = OUT / "pytest_summary.json"
    if p.exists():
        s = json.loads(p.read_text())
        rows.append(["pytest", f"{s['passed']} passed, {s['failed']} failed, {s['skipped']} skipped (last full run before this build: {s['when']})"])
    else:
        rows.append(["pytest", "not yet run for this build"])
    rows.append(["Forward and inverse soil mass balance (`test_model1.py`)", "Exact round trip; density-invariant; reproduces the published "
                 f"Mg-based dissolved fraction of {cite('dietzen2026')} and the consistency of {cite('suhrhoff2025')} Table 2"])
    rows.append(["PHREEQC base-cation conservation (`test_model2.py`)",
                 f"Largest relative mass-balance error over all Model 2 runs {N.r('model2', 'max_abs_mass_balance_rel', nd=3)}; amendment runs "
                 f"{N.r('rockchar', 'max_mass_balance_rel', nd=4)}"])
    rows.append(["Efficiency factor of Method B (`test_model2.py`)", f"End points and the laboratory to in-situ pH pair published in {cite('dietzen2026')} "
                 f"for the factor of {cite('dietzen2023')} reproduced"])
    rows.append(["Equation 4, value of information and ledger (`test_model4.py`)", "Net equals stored minus emissions; the measurement penalty is "
                 "never negative; a dummy measurement stays under the noise floor; the merged list follows its rule; the piston conserves charge"])
    rows.append(["Report (`test_report.py`)", "Ten tagged numbers re-read from their source files; Markdown, PDF, summary, lab plan, README "
                 "and explorer scanned for long dashes and local paths"])
    rows.append(["Emulator against direct PHREEQC runs at random Monte Carlo draws",
                 f"Largest error in the dissolved fraction at year 30: {N.r('model4', 'emulator_check_y30_abs_err_release_frac_max', nd=3)}; mean exported share "
                 f"PHREEQC against emulator {N.r('model4', 'emulator_check_y30_export_share_phreeqc_vs_emulator_mean', nd=4, sep=' / ')}"])
    rows.append(["Ocean factor (`test_model3.py`)", "Equals the numerical derivative of DIC with respect to alkalinity; falls with temperature"])
    rows.append(["Updater (`test_update_lab.py`)", "Grid posterior matches the analytical answer; lysimeter units; synthetic truth recovered"])
    d = OUT / "doi_check.csv"
    label = "DOI check against Crossref and DataCite (`tools/check_dois.py`)"
    if d.exists():
        dc = pd.read_csv(d)
        ok = int((dc.status == "match").sum())
        noted = int(dc.note.notna().sum()) if "note" in dc else 0
        rows.append([label, f"{ok} of {len(dc)} DOIs in the reference registry (`models/references.py`, which holds every source cited "
                            f"here) resolve to the cited title and year; " +
                     ("others: " + "; ".join(f"{r.key} ({r.status})" for r in dc[dc.status != "match"].itertuples()) if ok < len(dc) else "none failed") +
                     (f". For {noted} of them the year comes from the series information of the record, because the registered year is the "
                      f"year the article was put online (see the `note` column of the file)" if noted else "")])
    else:
        rows.append([label, "not yet run for this build"])
    rows.append(["Non-disclosure scan (`test_nda.py`)", "Tracked files, git history and this PDF scanned for names and raw feedstock values; "
                 "the same scan runs before every commit (`tools/pre-commit`)"])
    return rows


def headline_findings(md):
    """The five numbered findings of section 1 exactly as the report gives them, without the source tags."""
    block = md.split("### Five headline findings", 1)[1].split("\n### ", 1)[0]
    items = [re.sub(r" \[m\d+\]", "", x) for x in re.findall(r"^\d+\. .+$", block, flags=re.M)]
    if len(items) != 5:
        raise SystemExit(f"expected five headline findings in the report, found {len(items)}")
    return items


def write_summary(N, fm, path, md):
    """Short summary for the hand-over: the five findings as in the report, the first measurements, the files."""
    lines = ["# Summary for hand-over (planning model, not a carbon claim)", "",
             "No rock has been spread and no field data exist. Nothing below is measured or creditable removal. Percentiles are "
             "planning percentiles of what is not yet known about the site and the rock (D12).", "",
             "## Five headline findings", "", *headline_findings(md), "",
             "## First measurements ranked by value of information", "",
             "Source: data/derived/model4_first_measurements.csv; rule in models/first_measurements.py (D18). The gain is the rise in "
             "the planning P30 of the named quantity if the measurement were made. Quantities are taken in priority order and, within "
             "one quantity, measurements are ordered by gain per euro, which is why a cheaper measurement can stand above one with a "
             "larger gain. The ranking is not a financial return: at 40 t/ha the net balance stays negative from planning P30 to P90, "
             "so no measurement changes what a trial would be issued. It ranks what each euro teaches.", ""]
    for _, r in fm.head(5).iterrows():
        unit = "" if r.unit == "fraction" else f" {r.unit}"
        lines.append(f"{int(r['rank'])}. {r.measurement}: gain {fsig(r.gain, 2)}{unit} on \"{r.target_label}\" (noise floor "
                     f"{fsig(r.noise_floor, 2)}{unit}; {fnum(100 * r.share_of_resolvable, 1)}% of the resolvable gain), indicative cost "
                     f"{fnum(r.cost_eur, 0)} EUR" + (", marginal" if bool(r.marginal) else ""))
    if len(fm) < 5:
        lines.append(f"Only {len(fm)} measurements clear the noise floor; the list is not padded.")
    lines += ["", "## Main files", "", f"- report/{NAME}.md and report/{NAME}.pdf", "- report/protocol_requirements.md", "- report/lab_test_plan.md",
              "- report/interactive/explorer.html", "- models/ (run_all.py runs them in order)", "- data/derived/ (tables and results.json)",
              "- data/field/ (templates for field and lab data)", "- ASSUMPTIONS.md, DECISIONS.md, README.md", "- tests/ and tools/"]
    path.write_text("\n".join(lines) + "\n")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    draft = "--draft" in argv
    cfg = load_config()
    N = Numbers()
    if not draft:
        guard_full_run(N, cfg)
    D, cite, fm = build(N, cfg, draft=draft)
    out_dir = Path(argv[argv.index("--out") + 1]) if "--out" in argv else REPORT
    out_dir.mkdir(parents=True, exist_ok=True)
    md = to_markdown(D, fig_prefix="../figures/")
    (out_dir / f"{NAME}.md").write_text(md)
    to_pdf(D, out_dir / f"{NAME}.pdf", title="Planning assessment: enhanced weathering on Azorean Andosols",
           footer="Planning model only. No rock has been spread. Not a carbon claim.")
    text = pdf_text(out_dir / f"{NAME}.pdf")
    if len(text) < 0.5 * len(md) or "Planning model only" not in text:
        raise SystemExit("PDF text could not be extracted with pdfplumber")
    if not draft:
        N.frame().to_csv(OUT / "report_numbers.csv", index=False)
        write_summary(N, fm, REPORT / "summary.md", md)
        update_results("report", dict(tagged_numbers=len(N.rows), tables=D.n_tab, figures=D.n_fig, references=len(cite.used),
                                      md_chars=len(md), pdf_chars=len(text)), replace=True)
    print(f"Report written: {out_dir / (NAME + '.md')} and .pdf ({len(N.rows)} tagged numbers, {D.n_tab} tables, {D.n_fig} figures)")


if __name__ == "__main__":
    main()
