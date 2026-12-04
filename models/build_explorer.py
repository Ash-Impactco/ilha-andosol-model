"""Build report/interactive/explorer.html: one offline file (no network, no libraries), generated from
data/derived by this script. Black and white.

PLANNING MODEL ONLY. No rock has been spread and no field data exist. Every number in the explorer is
a model output (Model 2 PHREEQC runs, the Model 2 emulator, the Model 4 Monte Carlo, the rock-char,
lab and statistics modules); none is measured or creditable removal.

Tabs: soil profile (PHREEQC runs, animated by year), what-if (emulator lookup grid, greyed where the
emulator would extrapolate), net removal (Monte Carlo percentiles), rock-char and biochar, lab mode,
trial statistics, about.
"""
from __future__ import annotations

import json
import math
import os
import sys
from datetime import date

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import model2_cation_fate as m2  # noqa: E402
from common import OUT, REPORT, load_config, load_results, prior_ppf, update_results  # noqa: E402

GRID_YEARS = [1, 2, 3, 5, 7, 10, 15, 20, 25, 30]


def sig(v, n=3):
    """Round to n significant figures; NaN and infinity become None (JSON null)."""
    if v is None:
        return None
    v = float(v)
    if not math.isfinite(v):
        return None
    if v == 0:
        return 0.0
    return float(f"{v:.{n}g}")


def arr(a, n=3):
    return [sig(v, n) for v in np.asarray(a, dtype=float)]


# ---------------------------------------------------------------------------------------
def scen_block():
    d = pd.read_csv(OUT / "model2_scenarios.csv")
    out, ph_all, bs_all = {}, [], []
    for (lu, c, n, r), h in d.groupby(["land_use", "pco2_ppm", "n_kg_ha", "rate_t_ha"]):
        h = h.sort_values("year")
        rel = h.release.where(h.release > 1e-9)
        rec = dict(release_frac=arr(h.release_frac, 4), sorb_top=arr(h.net_sorption_top / rel), sorb_sub=arr(h.net_sorption_sub / rel),
                   solution=arr(h.d_solution / rel), export=arr(h.export_share), method_b_insitu=arr(h.method_b_insitu),
                   method_b_lab=arr(h.method_b_lab))
        for cell in range(1, m2.NCELL + 1):
            for v in ("ph", "bs"):
                for kind in ("", "_ctrl"):
                    col = f"{v}{kind}_c{cell}"
                    rec[col] = arr(h[col], 4 if v == "ph" else 3)
                    (ph_all if v == "ph" else bs_all).extend(h[col].tolist())
        out[f"{lu}|{int(c)}|{int(n)}|{int(r)}"] = rec
    rng = dict(ph=[math.floor(min(ph_all) * 10) / 10, math.ceil(max(ph_all) * 10) / 10], bs=[0.0, 1.0])
    return out, rng


def grid_block(cfg):
    """Emulator lookup grid over six sliders, other inputs at their prior medians. A grid point is
    out of range when its nearest training run (normalised emulator space) is further than the 95th
    percentile of nearest-neighbour distances among the training runs themselves."""
    from scipy.spatial import cKDTree
    pr = cfg["priors"]
    q = lambda name, u: float(prior_ppf(pr[name], u))
    rng = np.random.default_rng(cfg["meta"]["seed"] + 41)
    u = rng.random((20000, 3))
    rain, aet, runoff = (prior_ppf(pr[k], u[:, j]) for j, k in enumerate(["rainfall_mm", "aet_mm", "runoff_frac"]))
    drain = np.clip(rain - aet - runoff * rain, 390.0, 1940.0)
    axes = {
        "k": [0.01, 0.0178, 0.0316, 0.0562, 0.1],
        "cec": [round(q("cec7_cmolc_kg", v), 1) for v in (0.1, 0.5, 0.9)],
        "bs": [round(q("base_saturation", v), 2) for v in (0.1, 0.5, 0.9)],
        "slope": [round(q("sub_cec_ph_slope", v), 2) for v in (0.1, 0.5, 0.9)],
        "drain": [round(float(np.percentile(drain, p)), -1) for p in (10, 50, 90)],
        "rate": [1.0, 40.0, 100.0],
    }
    order = ["k", "cec", "bs", "slope", "drain", "rate"]
    mesh = np.meshgrid(*[axes[a] for a in order], indexing="ij")
    flat = {a: m.ravel() for a, m in zip(order, mesh)}
    n = len(flat["k"])
    med = {k: q(k, 0.5) for k in ["soil_ph_lab", "bulk_density_g_cm3", "theta_fc", "diss_ph_order", "n_leach_frac", "sub_sum_bases_cmolc_kg"]}
    inp = dict(cec7=flat["cec"], bs=flat["bs"], ph_lab=np.full(n, med["soil_ph_lab"]), rho_b=np.full(n, med["bulk_density_g_cm3"]),
               theta=np.full(n, med["theta_fc"]), drain_mm=flat["drain"], k_per_yr=flat["k"], ph_order=np.full(n, med["diss_ph_order"]),
               n_leach_frac=np.full(n, med["n_leach_frac"]), n_kg_ha=np.full(n, 50.0), rate_t_ha=flat["rate"],
               sub_sb=np.full(n, med["sub_sum_bases_cmolc_kg"]), sub_slope=flat["slope"])
    emu = m2.load_emulator()
    em = emu.predict(inp)
    yi = [y - 1 for y in GRID_YEARS]
    xg = m2._emu_x(inp, emu.bounds)
    inside_box = np.all((xg >= -0.01) & (xg <= 1.01), axis=1)      # 1% tolerance: the design rates sit at the sampled edges
    name = dict(k="k_per_yr", cec="cec7", bs="bs", slope="sub_slope", drain="drain_mm", rate="rate_t_ha")
    cols = [m2.EMU_INPUTS.index(name[a]) for a in order]
    tree = cKDTree(emu.x[:, cols])                                   # spacing of training runs in the six slider inputs
    thr = float(np.percentile(tree.query(emu.x[:, cols], k=2)[0][:, 1], 95))
    dist = tree.query(xg[:, cols], k=1)[0]
    oor = (~inside_box) | (dist > thr)
    tau = np.maximum.accumulate(em["release_frac"], axis=1)
    outs = dict(release_frac=tau[:, yi], sorb_share=em["sorb_share"][:, yi], export_share=em["export_share"][:, yi],
                nfz_share=np.clip(em["nfz_share"], 0.0, 1.0)[:, yi], dph=(em["dph_top"] - em["dph_ctrl"])[:, yi])
    res2 = load_results().get("model2", {})
    return dict(order=order, axes=axes, years=GRID_YEARS, oor=[int(v) for v in oor],
                out={k: arr(v.ravel(), 3) for k, v in outs.items()},
                fixed={k: sig(v) for k, v in med.items()}, threshold=sig(thr), runs=int(res2["training_runs"]),
                oor_share=sig(float(np.mean(oor))), ef={r: res2["emulator_at_design_rate_y30"][r]["nfz_share"]["error_factor"] for r in ("40", "100")},
                rmse={k: res2.get(k) for k in ("emulator_rmse_export_share_y10", "emulator_rmse_export_share_y30", "emulator_rmse_sorb_share_y30")})


def m4_block():
    s = pd.read_csv(OUT / "model4_summary.csv")
    out = {}
    for (case, metric), h in s.groupby(["case", "metric"]):
        h = h.sort_values("year")
        out.setdefault(case, {})[metric] = dict(year=h.year.astype(int).tolist(), P30=arr(h.P30, 5), P50=arr(h.P50, 5), P90=arr(h.P90, 5))   # five figures: the page rounds once more for display
    voi = pd.read_csv(OUT / "model4_voi.csv")
    packed = {}
    for t, h in voi.groupby("target"):
        h = h.sort_values(["above_floor", "voi_per_eur"], ascending=False)
        packed[t] = [dict(m=r.measurement, cost=sig(r.cost_eur, 6), voi=sig(r.voi_t_ha, 6), floor=sig(r.noise_floor_t_ha, 6),
                          above=int(bool(r.above_floor)), per=sig(r.voi_per_eur, 6)) for r in h.itertuples()]
    fm = pd.read_csv(OUT / "model4_first_measurements.csv")          # one list for report, explorer and summary (D18)
    # six significant figures here: the page rounds for display, and rounding twice would not match the report
    first = [dict(rank=int(r["rank"]), m=r.measurement, target=r.target_label, unit=r.unit, gain=sig(r.gain, 6), floor=sig(r.noise_floor, 6),
                  share=sig(100 * r.share_of_resolvable, 6), cost=sig(r.cost_eur, 6), idx=sig(100 * r.share_per_keur, 6),
                  marginal=int(bool(r.marginal))) for _, r in fm.iterrows()]
    return out, packed, first


def rc_block():
    d = pd.read_csv(OUT / "rockchar_phreeqc.csv")
    out = {}
    for (sc, r), h in d.groupby(["scenario", "product_t_ha"]):
        h = h.sort_values("year")
        out[f"{sc}|{int(r)}"] = {c: arr(h[c]) for c in ["release_frac", "ph_c1", "ph_ctrl_c1", "bs_c1", "bs_ctrl_c1", "fill_rock",
                                                        "fill_amendment", "method_b_insitu", "sorb_share", "export_share"]}
    led = pd.read_csv(OUT / "rockchar_ledger_mc.csv").replace([np.inf, -np.inf], np.nan)
    cols = ["scenario", "product_t_ha", "p_breakthrough_by_30", "p_breakthrough_by_100", "p_none_by_300", "breakthrough_yr_p10",
            "breakthrough_yr_p50", "breakthrough_yr_p90", "biochar_co2_100yr_p50", "biochar_co2_500yr_p50", "biochar_co2_1000yr_p50"]
    rows = [[r[c] if c == "scenario" else sig(r[c]) for c in cols] for _, r in led.iterrows()]
    return out, dict(cols=cols, rows=rows)


def lab_block():
    bp = pd.read_csv(OUT / "lab_batch_prediction.csv")
    batch = {}
    for (kq, lq, ph), h in bp.groupby(["field_rate_quantile", "lab_factor_quantile", "ph"]):
        h = h.sort_values("days")
        batch[f"{kq}|{lq}|{ph:g}"] = dict(days=h.days.tolist(), f=arr(h.release_frac))
    runs = pd.read_csv(OUT / "lab_columns_mesocosms.csv")
    last = runs[runs.interval == runs.groupby("kind").interval.transform("max")]
    cm = [dict(kind=r.kind, rate=sig(r.rate_t_ha), kq=r.field_rate_quantile, rel=sig(r.release_frac), held=sig(r.retained_in_soil_share),
               leached=sig(max(r.leached_share, 0.0)), dph=sig(r.d_ph_0_10cm), dbs=sig(r.d_bs_0_10cm)) for r in last.itertuples()]
    mp = pd.read_csv(OUT / "lab_mesocosm_power.csv")
    power = [dict(rate=sig(r.rate_t_ha), n=int(r.replicates), bs_h=sig(r.power_bs_homogenised), ph_h=sig(r.power_ph_homogenised),
                  bs_f=sig(r.power_bs_field_cores), ph_f=sig(r.power_ph_field_cores), lk=sig(r.field_log10k_sd_after)) for r in mp.itertuples()]
    bd = pd.read_csv(OUT / "lab_batch_design.csv")
    design = [dict(d=r.design, reactors=int(r.reactors), se=sig(r.se_order_lab), o0=sig(r.order_sd_prior), o1=sig(r.order_sd_after),
                   k0=sig(r.field_log10k_sd_prior), k1=sig(r.field_log10k_sd_after), cost=sig(r.cost_eur)) for r in bd.itertuples()]
    return dict(batch=batch, cm=cm, power=power, design=design, ph=sorted(bp.ph.unique().tolist()))


def stats_block():
    p = pd.read_csv(OUT / "stats_power.csv")
    rows = [[r.layout, int(r.year), sig(r.var_ratio), r.test, r.response, r.contrast, sig(r.power, 2)] for r in p.itertuples()]
    f = pd.read_csv(OUT / "stats_feasibility.csv")
    feas = [[r.layout, sig(r.plot_side_m), sig(r.plots_needed), sig(r.plots_fit_upper_bound), sig(r.area_needed_ha)] for r in f.itertuples()]
    return dict(rows=rows, feas=feas)


def headline():
    """Headline planning numbers for the About tab and the guide: both readings, straight from the Model 4 summary."""
    res = load_results()
    s4 = pd.read_csv(OUT / "model4_summary.csv")

    def tri(case, metric, year=30):
        r = s4[(s4.case == case) & (s4.metric == metric) & (s4.year == year)].iloc[0]
        return [sig(r.P30, 6), sig(r.P50, 6), sig(r.P90, 6)]     # six figures: rounding twice would not match the report

    hb, hc, ca = "40t_N50_B_insitu_net", "40t_N50_column_hco3", "40t_N50_A_net"
    rows = [["Net removal at year 30, counted at 20 cm, Method B (t CO2e/ha)", tri(hb, "net_nfz"), 2],
            ["Net removal at year 30, counted at 20 cm, column bicarbonate only (t CO2e/ha)", tri(hc, "net_nfz"), 2],
            ["Net removal at year 30, counted at 60 cm (t CO2e/ha)", tri(ca, "net"), 2],
            ["Share of dissolved cations counted at 20 cm, year 30, Method B", tri(hb, "credit_frac_nfz"), 3],
            ["Share of dissolved cations counted at 60 cm, year 30", tri(ca, "credit_frac"), 4],
            ["Project emissions by year 30 (t CO2e/ha)", tri(hb, "emissions"), 2]]
    return dict(eta_total=res["model3"]["eta_total_p5_p30_p50_p95"], rows=rows, generated=date.today().isoformat())


# ---------------------------------------------------------------------------------------
TEMPLATE = r"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex, nofollow, noarchive">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ERW planning explorer: Azorean Andosols under grazed pasture (offline)</title>
<style>
*{box-sizing:border-box}
body{margin:0;font:14px/1.45 -apple-system,"Helvetica Neue",Arial,sans-serif;color:#000;background:#fff}
header{padding:14px 20px 10px;border-bottom:2px solid #000}
h1{font-size:19px;margin:0 0 4px}
.warn{font-size:12.5px;border:1.5px solid #000;padding:6px 10px;margin-top:6px;display:inline-block;max-width:1100px}
nav{display:flex;flex-wrap:wrap;border-bottom:1px solid #000;padding:0 14px}
nav button{font:inherit;background:none;border:none;border-bottom:3px solid transparent;padding:9px 11px;cursor:pointer;color:#555}
nav button.on{color:#000;border-bottom-color:#000;font-weight:600}
main{padding:14px 20px 40px;max-width:1400px}
section{display:none} section.on{display:block}
.controls{display:flex;flex-wrap:wrap;gap:12px 20px;align-items:flex-end;margin-bottom:12px}
.ctl{display:flex;flex-direction:column;font-size:12px;color:#444}
.ctl b{color:#000;font-weight:600}
select,input,button{font:inherit}
.row{display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start}
.panel{border:1px solid #000;padding:10px 12px;flex:1 1 330px;min-width:310px;overflow-x:auto}
.panel h3{margin:0 0 6px;font-size:14px}
.note{font-size:12px;color:#444;max-width:1100px}
table{border-collapse:collapse;font-size:12.5px;margin:4px 0}
th,td{border:1px solid #888;padding:3px 7px;text-align:right}
th{background:#eee} td:first-child,th:first-child{text-align:left}
.grey{opacity:.3}
.oor{border:2px dashed #000;padding:6px 10px;margin:6px 0;font-weight:600}
button.play{border:1.5px solid #000;background:#fff;padding:3px 12px;cursor:pointer}
.kv{font-size:13px;margin:3px 0}
</style>
</head>
<body>
<header>
<h1>Enhanced weathering planning explorer: Azorean Andosols under grazed pasture</h1>
<div class="note">Isometric Enhanced Weathering in Agriculture v1.3, planning and decision model. Feedstock: São Miguel quarry basalt (anonymised). Generated <span id="gen"></span> by models/build_explorer.py from data/derived. Works offline.</div>
<div class="warn"><b>PLANNING MODEL ONLY.</b> No rock has been spread and no field or lab data exist. Every number here is a model output under stated priors, not measured or creditable removal. Percentiles are planning percentiles of the prior Monte Carlo, not the protocol's P30.</div>
</header>
<nav>
<button data-t="t_prof" class="on">Soil profile</button>
<button data-t="t_what">What-if (emulator)</button>
<button data-t="t_net">Net removal</button>
<button data-t="t_rc">Rock-char and biochar</button>
<button data-t="t_lab">Lab mode</button>
<button data-t="t_stats">Trial statistics</button>
<button data-t="t_about">About</button>
</nav>
<main>

<section id="t_prof" class="on">
<div class="controls">
<label class="ctl">Land use<select id="p_land"><option value="pasture">Grazed pasture (rock in 0-10 cm)</option><option value="arable">Arable (rock in 0-20 cm)</option></select></label>
<label class="ctl">Soil pCO2 (ppm)<select id="p_pco2"><option>4000</option><option>10000</option><option>30000</option></select></label>
<label class="ctl">Fertiliser N (kg/ha/yr)<select id="p_n"><option>0</option><option selected>50</option><option>150</option></select></label>
<label class="ctl">Rock rate (t/ha)<select id="p_rate"><option>1</option><option>20</option><option selected>40</option><option>80</option><option>100</option></select></label>
<label class="ctl">Show<select id="p_var"><option value="ph">Pore-water pH (in situ)</option><option value="bs">Exchanger base saturation</option></select></label>
<label class="ctl">Year after spreading: <b id="p_year_l">1</b><input id="p_year" type="range" min="1" max="30" value="1"></label>
<button class="play" id="p_play">Play</button>
</div>
<div class="row">
<div class="panel"><h3>Soil column, control against treated</h3><svg id="p_svg" width="430" height="410"></svg><div class="note" id="p_interp"></div></div>
<div class="panel"><h3>Water: where the released charge is</h3><svg id="p_water" width="430" height="200"></svg><div id="p_water_txt"></div>
<div class="note">Shares of the base-cation charge released by the rock, treated minus control. Charge held on exchange sites is not yet carried as bicarbonate; only charge leaving 60 cm as alkalinity can become ocean storage (D15).</div></div>
<div class="panel"><h3>Rock: dissolved fraction</h3><svg id="p_rock" width="430" height="250"></svg><div class="note">PHREEQC runs at central soil parameters (Model 2). Rates of 20 and 80 t/ha are interpolated between runs.</div></div>
</div>
</section>

<section id="t_what">
<p class="note">Emulator lookup grid: Model 2's emulator, trained on <span id="w_runs"></span> PHREEQC runs, evaluated on a grid of six inputs with the others at their prior medians. Where no training run lies within the usual spacing of the runs for this combination of the six inputs (further than 95% of runs are from their nearest neighbour), the emulator would be extrapolating and the results are greyed out; <span id="w_share"></span> of the grid points are flagged in this way. The sliders move only between grid points, so they cannot leave the precomputed grid.</p>
<div class="controls" id="w_ctl"></div>
<div id="w_oor"></div>
<div class="row" id="w_charts">
<div class="panel"><h3>Rock dissolved (fraction of applied)</h3><svg id="w_c1" width="420" height="240"></svg></div>
<div class="panel"><h3>Share of released charge held on exchangers, past 20 cm and exported below 60 cm</h3><svg id="w_c2" width="420" height="240"></svg></div>
<div class="panel"><h3>Topsoil (0-20 cm) pH change, treated minus control</h3><svg id="w_c3" width="420" height="240"></svg></div>
</div>
<p class="note" id="w_note"></p>
</section>

<section id="t_net">
<div class="controls">
<label class="ctl">Rock rate (t/ha)<select id="m_rate"><option>1</option><option selected>40</option><option>100</option></select></label>
<label class="ctl">Fertiliser N (kg/ha/yr)<select id="m_n"><option>0</option><option selected>50</option><option>150</option></select></label>
<label class="ctl">Where removal is counted<select id="m_read"><option value="nfz" selected>At 20 cm: the protocol's near-field zone</option><option value="p60">At 60 cm: alkalinity leaving the model column</option></select></label>
<label class="ctl">Reading of the acid (non-carbonic) correction<select id="m_acc">
<option value="B_insitu_net" selected>B: Dietzen-Rosing factor, in-situ pH, on the flux that leaves (headline)</option>
<option value="A_net">A: porewater anions, rock minus control (no deduction)</option>
<option value="column_hco3">Bicarbonate the column carries (stricter; not a protocol method)</option>
<option value="B_lab_net">B: lab pH, on the flux that leaves</option><option value="B_insitu_gross">B: in-situ pH, on gross weathering</option>
<option value="B_lab_gross">B: lab pH, on gross weathering</option><option value="A_absolute">A: porewater anions, absolute</option><option value="C">C: fertiliser N</option></select></label>
<label class="ctl">Immobile tracer set (measurement term)<select id="m_par"><option value="basaltic">Basaltic soil parent</option><option value="trachytic">Trachytic soil parent</option></select></label>
</div>
<div id="m_msg"></div>
<div class="row">
<div class="panel"><h3>Net removal (t CO2e/ha): counted minus project emissions</h3><svg id="m_c1" width="460" height="270"></svg>
<div class="note">Band: P30 to P90 of the prior Monte Carlo; solid line P50; dashed P30. The table also gives the net value after the measurement penalty (counted minus 0.524 standard errors of the soil mass balance with 30 samples, minus emissions). Two readings of where removal is counted are offered: at 20 cm, the protocol's near-field zone on untilled land, and at 60 cm, where alkalinity leaves the model column. Both are model projections; neither is creditable removal.</div></div>
<div class="panel"><h3>Percentiles by year</h3><div id="m_tab"></div></div>
<div class="panel"><h3>Value of information of the first measurements</h3>
<label class="ctl">View<select id="m_voit">
<option value="__first" selected>First measurements: merged list across targets</option>
<option value="cert_nfz_y30">Counted at 20 cm, net after the soil-balance penalty (floored), year 30</option>
<option value="net_nfz_y30">Counted at 20 cm, net removal, method B, year 30</option>
<option value="net_nfz_y30_A_net">Counted at 20 cm, net removal, no acid deduction, year 30</option>
<option value="net_nfz_y30_column_hco3">Counted at 20 cm, net removal, column bicarbonate, year 30</option>
<option value="net_nfz_y30_100t">Counted at 20 cm, net removal at 100 t/ha, year 30</option>
<option value="stored_nfz_y30">Counted at 20 cm before emissions, year 30</option>
<option value="net_y30_A_net">Counted at 60 cm, net removal, year 30</option>
<option value="cert_y30_A_net">Counted at 60 cm, net after an unfloored penalty, year 30 (first version's target)</option>
<option value="physical_y30">Alkalinity leaving 60 cm, year 30</option>
<option value="tau_y10">Fraction of rock dissolved, year 10 (a fraction, not t/ha)</option>
</select></label>
<div id="m_voi"></div><div class="note">Expected gain in the planning P30 of a target if the measurement removed the uncertainty of its inputs (Model 4, D12, D18). The noise floor is the gain the same method finds for random inputs that do nothing. The merged list uses one rule: a gain counts if it clears the floor and is at least 1% of the resolvable gain of its target (mean minus P30); targets in priority order (net after the penalty at 20 cm floored at zero, net at 20 cm, alkalinity leaving 60 cm, fraction dissolved), then gain per euro; each measurement once; no padding. Its ranking index is percentage points of the resolvable gain per 1,000 EUR: it ranks within a target and is not a return, because the net balance is negative from planning P30 to P90. Choose a single target to see every candidate on it; rows marked "no" do not clear the floor and are not ranked. Costs are indicative assumptions (A28).</div></div>
</div>
</section>

<section id="t_rc">
<div class="controls">
<label class="ctl">Scenario<select id="r_sc"></select></label>
<label class="ctl">Rock or blend rate (t/ha)<select id="r_rate"><option>40</option><option>100</option></select></label>
<label class="ctl">Year: <b id="r_year_l">10</b><input id="r_year" type="range" min="1" max="30" value="10"></label>
</div>
<div class="row">
<div class="panel"><h3>Rock dissolved: all scenarios at this rate</h3><svg id="r_c1" width="440" height="260"></svg></div>
<div class="panel"><h3>Selected scenario in the chosen year</h3><svg id="r_fill" width="420" height="90"></svg><div id="r_txt"></div>
<div class="note">Bar: share of the 0-60 cm exchange acidity (to pH 7) neutralised by the rock and by lime or biochar ash. Alkalinity can leave 60 cm in quantity only once this fills (proton-budget perspective, D16).</div></div>
</div>
<div class="panel"><h3>Proton-budget ledger (Monte Carlo; a quick screen for the onset of export, not a forecast)</h3><div id="r_led"></div>
<div class="note">Breakthrough: year in which the exchange acidity of 0-60 cm is filled and carbonic alkalinity can leave the column. Biochar CO2 is the permanent carbon fraction (woolf2021) at 100, 500 and 1,000 years, gross of production emissions, kept apart from rock alkalinity. The ledger has no slowing of dissolution as pH rises, so at high rates its breakthrough years are the earliest plausible, not the expected (report, section 8; D19).</div></div>
</section>

<section id="t_lab">
<p class="note">Predicted results of lab tests that have not been run (models/lab_simulator.py; plan in report/lab_test_plan.md).</p>
<div class="row">
<div class="panel"><h3>Batch reactors (pH-stat)</h3>
<div class="controls"><label class="ctl">Field rate quantile<select id="l_k"><option>P10</option><option selected>P50</option><option>P90</option></select></label>
<label class="ctl">Lab-to-field factor quantile<select id="l_lf"><option>P10</option><option selected>P50</option><option>P90</option></select></label></div>
<svg id="l_c1" width="420" height="240"></svg><div id="l_design"></div></div>
<div class="panel"><h3>Soil columns and mesocosms</h3><div id="l_cm"></div></div>
<div class="panel"><h3>Mesocosm power after 12 months</h3>
<div class="controls"><label class="ctl">Replicate spread<select id="l_sd"><option value="h">Homogenised soil (lab SD)</option><option value="f">Field-core SD</option></select></label></div>
<svg id="l_c2" width="420" height="240"></svg></div>
</div>
</section>

<section id="t_stats">
<div class="controls">
<label class="ctl">Layout<select id="s_lay"></select></label>
<label class="ctl">Response<select id="s_resp"><option value="d_camg">Total Ca+Mg (protocol test variable)</option><option value="d_ph">pH</option><option value="d_bs" selected>Base saturation</option><option value="all three">All three (MANOVA)</option></select></label>
<label class="ctl">Contrast<select id="s_con"></select></label>
<label class="ctl">Plot-to-plot variance (share of core variance)<select id="s_var"><option>0.05</option><option selected>0.25</option><option>1</option></select></label>
</div>
<div class="panel"><h3>Power by test and year (simulated)</h3><div id="s_tab"></div>
<div class="note">Darker cells: higher power. Core-pooled tests treat cores as independent and are shown only to illustrate pseudo-replication; the plot is the experimental unit (A35).</div></div>
<div class="panel" style="margin-top:14px"><h3>Does the layout fit 10 ha?</h3><div id="s_feas"></div></div>
</section>

<section id="t_about">
<div class="panel">
<h3>What this is</h3>
<p class="note">A planning and decision tool for an enhanced weathering trial on Andosols under grazed pasture in São Miguel. It shows how the four models behave under their priors so that the first measurements and the trial design can be chosen. It is not a carbon claim and contains no field data.</p>
<h3>Where the numbers come from</h3>
<p class="note">Soil profile: Model 2 PHREEQC runs (data/derived/model2_scenarios.csv). What-if: Model 2 emulator (model2_lhs_runs.csv). Net removal: Model 4 Monte Carlo (model4_summary.csv, model4_voi.csv, model4_first_measurements.csv). Rock-char: rockchar_phreeqc.csv and rockchar_ledger_mc.csv. Lab: lab_*.csv. Statistics: stats_power.csv and stats_feasibility.csv. Assumptions are in ASSUMPTIONS.md and decisions in DECISIONS.md.</p>
<div id="a_head"></div>
<h3>Confidentiality</h3>
<p class="note">The quarry's raw analysis is under NDA. Feedstock information appears only as sums over cations, fractions or CO2 potentials.</p>
</div>
</section>
</main>
<script id="data" type="application/json">__DATA__</script>
<script>
"use strict";
const D=JSON.parse(document.getElementById('data').textContent);
const NS='http://www.w3.org/2000/svg';
const $=id=>document.getElementById(id);
function S(tag,attrs,parent,text){const e=document.createElementNS(NS,tag);for(const k in attrs)e.setAttribute(k,attrs[k]);if(text!==undefined)e.textContent=text;if(parent)parent.appendChild(e);return e;}
function clear(e){while(e.firstChild)e.removeChild(e.firstChild);}
function ok(v){return v!==null&&v!==undefined&&isFinite(v);}
function fmt(v,d){return ok(v)?Number(v).toFixed(d===undefined?2:d):'n/a';}
function pct(v,d){return ok(v)?(100*v).toFixed(d===undefined?1:d)+'%':'n/a';}
function ticks(a,b,n){const s0=(b-a)/n;const mag=Math.pow(10,Math.floor(Math.log10(s0)));const f=s0/mag;const st=(f<1.5?1:f<3?2:f<7?5:10)*mag;const o=[];for(let t=Math.ceil(a/st)*st;t<=b+st*1e-6;t+=st)o.push(+t.toFixed(10));return o;}
function tf(t){const a=Math.abs(t);return a===0?'0':a>=10?t.toFixed(0):a>=1?t.toFixed(1):a>=0.01?t.toFixed(2):t.toExponential(0);}
function chart(svg,o){
 clear(svg);const W=+svg.getAttribute('width'),H=+svg.getAttribute('height'),m={l:50,r:10,t:10,b:36};
 const xs=[],ys=[];o.series.forEach(s=>{s.x.forEach((x,i)=>{if(ok(s.y[i])){xs.push(x);ys.push(s.y[i]);}});});
 (o.bands||[]).forEach(b=>{b.lo.concat(b.hi).forEach(v=>{if(ok(v))ys.push(v);});});
 if(!xs.length){S('text',{x:W/2,y:H/2,'text-anchor':'middle'},svg,'no data');return;}
 let x0=o.xmin!==undefined?o.xmin:Math.min(...xs),x1=o.xmax!==undefined?o.xmax:Math.max(...xs);
 let y0=o.ymin!==undefined?o.ymin:Math.min(0,...ys),y1=o.ymax!==undefined?o.ymax:Math.max(...ys);
 if(y1-y0<1e-12){y1=y0+1;} if(o.ymax===undefined)y1+=(y1-y0)*0.06; if(o.ymin===undefined&&y0<0)y0-=(y1-y0)*0.06;
 const X=v=>m.l+(v-x0)/(x1-x0)*(W-m.l-m.r),Y=v=>H-m.b-(Math.max(y0,Math.min(y1,v))-y0)/(y1-y0)*(H-m.t-m.b);
 S('line',{x1:m.l,y1:H-m.b,x2:W-m.r,y2:H-m.b,stroke:'#000'},svg);S('line',{x1:m.l,y1:m.t,x2:m.l,y2:H-m.b,stroke:'#000'},svg);
 ticks(x0,x1,6).forEach(t=>{S('line',{x1:X(t),x2:X(t),y1:H-m.b,y2:H-m.b+4,stroke:'#000'},svg);S('text',{x:X(t),y:H-m.b+15,'text-anchor':'middle','font-size':11},svg,tf(t));});
 ticks(y0,y1,5).forEach(t=>{S('line',{x1:m.l-4,x2:m.l,y1:Y(t),y2:Y(t),stroke:'#000'},svg);S('text',{x:m.l-6,y:Y(t)+4,'text-anchor':'end','font-size':11},svg,tf(t));});
 if(y0<0&&y1>0)S('line',{x1:m.l,x2:W-m.r,y1:Y(0),y2:Y(0),stroke:'#777','stroke-width':0.8},svg);
 S('text',{x:(m.l+W-m.r)/2,y:H-3,'text-anchor':'middle','font-size':11.5},svg,o.xlab||'');
 const yc=(m.t+H-m.b)/2;S('text',{x:12,y:yc,'text-anchor':'middle','font-size':11.5,transform:'rotate(-90 12 '+yc+')'},svg,o.ylab||'');
 (o.bands||[]).forEach(b=>{let d='';b.x.forEach((x,i)=>{d+=(i?'L':'M')+X(x)+','+Y(b.hi[i]);});for(let i=b.x.length-1;i>=0;i--)d+='L'+X(b.x[i])+','+Y(b.lo[i]);S('path',{d:d+'Z',fill:b.fill||'#ddd',stroke:'none'},svg);});
 o.series.forEach(s=>{let d='',pen=false;s.x.forEach((x,i)=>{const y=s.y[i];if(!ok(y)){pen=false;return;}d+=(pen?'L':'M')+X(x).toFixed(1)+','+Y(y).toFixed(1);pen=true;});
  S('path',{d:d,fill:'none',stroke:s.color||'#000','stroke-width':s.w||1.6,'stroke-dasharray':s.dash||''},svg);
  if(s.marker)s.x.forEach((x,i)=>{if(ok(s.y[i]))S('circle',{cx:X(x),cy:Y(s.y[i]),r:2.5,fill:s.color||'#000'},svg);});});
 if(o.vline!==undefined)S('line',{x1:X(o.vline),x2:X(o.vline),y1:m.t,y2:H-m.b,stroke:'#000','stroke-dasharray':'3 3'},svg);
 const nl=o.series.filter(s=>s.label).length;let ly=o.legendBottom?H-m.b-8-14*(nl-1):m.t+6;const lx=o.legendLeft?m.l+10:W-m.r-170;
 o.series.filter(s=>s.label).forEach(s=>{S('line',{x1:lx,x2:lx+22,y1:ly,y2:ly,stroke:s.color||'#000','stroke-width':s.w||1.6,'stroke-dasharray':s.dash||''},svg);S('text',{x:lx+26,y:ly+4,'font-size':10.5},svg,s.label);ly+=14;});
}
function table(cols,rows,shadeFrom){let h='<table><tr>'+cols.map(c=>'<th>'+c+'</th>').join('')+'</tr>';rows.forEach(r=>{h+='<tr>'+r.map((v,j)=>{if(shadeFrom!==undefined&&j>=shadeFrom&&ok(v)){const g=Math.round(255-200*v);return '<td style="background:rgb('+g+','+g+','+g+');color:'+(g<120?'#fff':'#000')+'">'+fmt(v,2)+'</td>';}return '<td>'+(v===null?'n/a':v)+'</td>';}).join('')+'</tr>';});return h+'</table>';}
document.querySelectorAll('nav button').forEach(b=>{b.onclick=()=>{document.querySelectorAll('nav button').forEach(x=>x.classList.toggle('on',x===b));document.querySelectorAll('section').forEach(s=>s.classList.toggle('on',s.id===b.dataset.t));};});
$('gen').textContent=D.head.generated;

/* ---------------- soil profile ---------------- */
const YRS=Array.from({length:30},(_,i)=>i+1);
function scen(l,c,n,r){const k=(rr)=>l+'|'+c+'|'+n+'|'+rr;if(D.scen[k(r)])return D.scen[k(r)];
 const ab=r<40?[1,40]:[40,100];const w=(r-ab[0])/(ab[1]-ab[0]);const A=D.scen[k(ab[0])],B=D.scen[k(ab[1])];const o={interp:true};
 for(const key in A){o[key]=A[key].map((v,i)=>ok(v)&&ok(B[key][i])?v+(B[key][i]-v)*w:null);}return o;}
function shade(kind,v){const r=D.ranges[kind];const t=Math.max(0,Math.min(1,(v-r[0])/(r[1]-r[0])));const g=Math.round(245-205*t);return {fill:'rgb('+g+','+g+','+g+')',text:g<125?'#fff':'#000'};}
const DOTS=(()=>{let s=12345;const out=[];for(let i=0;i<160;i++){s=(s*1103515245+12345)%2147483648;const a=s/2147483648;s=(s*1103515245+12345)%2147483648;out.push([a,s/2147483648]);}return out;})();
function drawProfile(){
 const l=$('p_land').value,c=$('p_pco2').value,n=$('p_n').value,r=+$('p_rate').value,y=+$('p_year').value,v=$('p_var').value;
 $('p_year_l').textContent=y;const s=scen(l,c,n,r),i=y-1,svg=$('p_svg');clear(svg);
 const top=34,cH=50,cW=120,xs=[78,238];const cells=l==='pasture'?[1]:[1,2];const remain=Math.max(0,1-s.release_frac[i]);const n0=Math.round(8+52*Math.sqrt(r/100));
 ['Control (no rock)','Treated, '+r+' t/ha'].forEach((t,j)=>S('text',{x:xs[j]+cW/2,y:22,'text-anchor':'middle','font-size':12.5,'font-weight':600},svg,t));
 for(let c1=1;c1<=6;c1++){const yy=top+(c1-1)*cH;S('text',{x:70,y:yy+cH/2+4,'text-anchor':'end','font-size':11},svg,((c1-1)*10)+'-'+(c1*10)+' cm');
  [['_ctrl_c',0],['_c',1]].forEach(([suf,j])=>{const val=s[v+suf+c1][i];const g=shade(v,val);
   S('rect',{x:xs[j],y:yy,width:cW,height:cH,fill:g.fill,stroke:'#000'},svg);
   if(j===1&&cells.includes(c1)){const nd=Math.round(n0*remain/cells.length);
    for(let k=0;k<nd;k++){const p=DOTS[k+(c1-1)*80];S('circle',{cx:xs[1]+6+p[0]*(cW-12),cy:yy+5+p[1]*(cH-10),r:1.6,fill:'#000',stroke:'#fff','stroke-width':0.6},svg);}}
   S('text',{x:xs[j]+cW/2,y:yy+cH/2+4,'text-anchor':'middle','font-size':12.5,'font-weight':600,fill:g.text,stroke:g.fill,'stroke-width':4,'paint-order':'stroke'},svg,v==='ph'?fmt(val,2):pct(val,0));});}
 S('line',{x1:xs[0]-4,x2:xs[1]+cW+4,y1:top+2*cH,y2:top+2*cH,stroke:'#000','stroke-width':2.5},svg);
 S('text',{x:xs[1]+cW+8,y:top+2*cH-5,'font-size':10.5},svg,'topsoil');S('text',{x:xs[1]+cW+8,y:top+2*cH+13,'font-size':10.5},svg,'subsoil');
 const yb=top+6*cH;[0,1].forEach(j=>{S('line',{x1:xs[j]+cW/2,x2:xs[j]+cW/2,y1:yb+4,y2:yb+30,stroke:'#000','stroke-width':1.5},svg);S('path',{d:'M'+(xs[j]+cW/2-5)+','+(yb+24)+'L'+(xs[j]+cW/2)+','+(yb+32)+'L'+(xs[j]+cW/2+5)+','+(yb+24),fill:'none',stroke:'#000','stroke-width':1.5},svg);});
 S('text',{x:xs[1]+cW/2+10,y:yb+22,'font-size':11},svg,'drainage');
 const lg=v==='ph'?D.ranges.ph:[0,1];for(let k=0;k<10;k++){const val=lg[0]+(lg[1]-lg[0])*(k+0.5)/10;S('rect',{x:78+k*28,y:yb+44,width:28,height:10,fill:shade(v,val).fill,stroke:'#000','stroke-width':0.5},svg);}
 S('text',{x:78,y:yb+67,'font-size':10.5},svg,v==='ph'?'pH '+lg[0]:'0%');S('text',{x:358,y:yb+67,'font-size':10.5,'text-anchor':'end'},svg,v==='ph'?'pH '+lg[1]:'100%');
 S('text',{x:218,y:yb+67,'font-size':10.5,'text-anchor':'middle'},svg,'dots: rock remaining in the treated topsoil');
 $('p_interp').textContent=s.interp?'This rate is interpolated between the PHREEQC runs at 1, 40 and 100 t/ha.':'';
 const w=$('p_water');clear(w);const parts=[['Exchanger 0-20 cm',s.sorb_top[i],'#bbb'],['Exchanger 20-60 cm',s.sorb_sub[i],'#777'],['Pore water',s.solution[i],'#fff'],['Left 60 cm as alkalinity',s.export[i],'#000']];
 let x=10;const bw=410;parts.forEach(([lab,val,col])=>{const wd=Math.max(0,(ok(val)?val:0))*bw;S('rect',{x:x,y:20,width:wd,height:34,fill:col,stroke:'#000','stroke-width':0.6},w);x+=wd;});
 parts.forEach(([lab,val,col],k)=>{S('rect',{x:10,y:72+k*20,width:14,height:12,fill:col,stroke:'#000','stroke-width':0.6},w);S('text',{x:30,y:82+k*20,'font-size':11.5},w,lab+': '+pct(val,2));});
 $('p_water_txt').innerHTML='<div class="kv">Rock dissolved by year '+y+': <b>'+pct(s.release_frac[i],1)+'</b> of the applied cation charge</div><div class="kv">Method B factor (share of weathering by carbonic acid, D13): in-situ pH '+fmt(s.method_b_insitu[i],2)+', lab pH '+fmt(s.method_b_lab[i],2)+'</div>';
 const series=[];[1,20,40,80,100].forEach(rr=>{const t=scen(l,c,n,rr);series.push({x:YRS,y:t.release_frac,color:rr===r?'#000':'#aaa',w:rr===r?2.2:1,label:rr===r?r+' t/ha (selected)':undefined});});
 series.push({x:YRS,y:YRS.map(()=>null),color:'#aaa',w:1,label:'other rates'});
 chart($('p_rock'),{series:series,xlab:'Years after spreading',ylab:'Fraction dissolved',ymin:0,vline:y,legendLeft:true});
}
['p_land','p_pco2','p_n','p_rate','p_var','p_year'].forEach(id=>$(id).addEventListener('input',drawProfile));
let timer=null;$('p_play').onclick=()=>{if(timer){clearInterval(timer);timer=null;$('p_play').textContent='Play';return;}$('p_play').textContent='Pause';
 timer=setInterval(()=>{const e=$('p_year');e.value=(+e.value%30)+1;drawProfile();},450);};
drawProfile();

/* ---------------- what-if grid ---------------- */
const G=D.grid;const AX={k:['Rock dissolution rate (per yr)',v=>fmt(v,3)],cec:['Topsoil CEC (cmolc/kg)',v=>fmt(v,1)],bs:['Topsoil base saturation',v=>pct(v,0)],
 slope:['Subsoil variable charge (cmolc/kg per pH)',v=>fmt(v,2)],drain:['Drainage (mm/yr)',v=>fmt(v,0)],rate:['Rock rate (t/ha)',v=>fmt(v,0)]};
G.order.forEach(a=>{const L=document.createElement('label');L.className='ctl';const mid=Math.floor(G.axes[a].length/2);
 L.innerHTML=AX[a][0]+': <b id="w_'+a+'_l"></b><input id="w_'+a+'" type="range" min="0" max="'+(G.axes[a].length-1)+'" step="1" value="'+(a==='rate'?1:mid)+'">';$('w_ctl').appendChild(L);});
function drawWhat(){const ix=G.order.map(a=>+$('w_'+a).value);G.order.forEach((a,j)=>{$('w_'+a+'_l').textContent=AX[a][1](G.axes[a][ix[j]]);});
 let idx=0;G.order.forEach((a,j)=>{idx=idx*G.axes[a].length+ix[j];});const ny=G.years.length,sl=k=>G.out[k].slice(idx*ny,idx*ny+ny);
 const bad=G.oor[idx]===1;$('w_oor').innerHTML=bad?'<div class="oor">Outside the emulator\'s training runs: no PHREEQC run lies this close to this combination of inputs. Treat these curves as unreliable; run PHREEQC directly for this case.</div>':'';
 $('w_charts').classList.toggle('grey',bad);
 chart($('w_c1'),{series:[{x:G.years,y:sl('release_frac'),marker:true}],xlab:'Years after spreading',ylab:'Fraction dissolved',ymin:0});
 chart($('w_c2'),{series:[{x:G.years,y:sl('sorb_share'),marker:true,label:'held on exchangers'},{x:G.years,y:sl('nfz_share'),dash:'2 2',marker:true,label:'past 20 cm'},{x:G.years,y:sl('export_share'),dash:'5 3',marker:true,label:'exported below 60 cm'}],xlab:'Years after spreading',ylab:'Share of released charge',ymin:0,ymax:1.05,legendBottom:true,legendLeft:true});
 chart($('w_c3'),{series:[{x:G.years,y:sl('dph'),marker:true}],xlab:'Years after spreading',ylab:'pH change'});
 $('w_note').textContent='Other inputs fixed at prior medians: lab pH '+G.fixed.soil_ph_lab+', bulk density '+G.fixed.bulk_density_g_cm3+' g/cm3, water content '+G.fixed.theta_fc+', pH order '+G.fixed.diss_ph_order+', nitrate leaching share '+G.fixed.n_leach_frac+', subsoil bases '+G.fixed.sub_sum_bases_cmolc_kg+' cmolc/kg, fertiliser 50 kg N/ha/yr. Emulator cross-validation RMSE: export share '+fmt(G.rmse.emulator_rmse_export_share_y30,3)+' (year 30), held share '+fmt(G.rmse.emulator_rmse_sorb_share_y30,3)+' (year 30). The share past 20 cm of a held-out run is predicted to within a typical factor of '+fmt(G.ef['40'],2)+' at 40 t/ha and '+fmt(G.ef['100'],2)+' at 100 t/ha.';}
$('w_runs').textContent=G.runs;$('w_share').textContent=pct(G.oor_share,1);
G.order.forEach(a=>$('w_'+a).addEventListener('input',drawWhat));drawWhat();

/* ---------------- net removal ---------------- */
function drawNet(){const r=$('m_rate').value,n=$('m_n').value,acc=$('m_acc').value,par=$('m_par').value,nz=$('m_read').value==='nfz';
 const key=r+'t_N'+n+'_'+acc+(par==='trachytic'?'_trachytic':'');const c=D.m4[key];
 if(!c){$('m_msg').innerHTML='<div class="oor">Not run for this combination. All eight readings of the acid correction were run at 40 t/ha with 50 kg N/ha; other rates and N levels have A (rock minus control), B (in-situ pH, on the flux that leaves) and the column bicarbonate; the trachytic tracer set was run for A and B.</div>';clear($('m_c1'));$('m_tab').innerHTML='';return;}
 $('m_msg').innerHTML='';const nt=nz?c.net_nfz:c.net;
 chart($('m_c1'),{bands:[{x:nt.year,lo:nt.P30,hi:nt.P90,fill:'#ddd'}],series:[{x:nt.year,y:nt.P50,marker:true,label:'P50'},{x:nt.year,y:nt.P30,dash:'5 3',label:'P30'}],xlab:'Years after spreading',ylab:'t CO2e per ha'});
 const metrics=nz?[['stored_nfz','Counted at 20 cm (after acid correction, river and ocean)'],['emissions','Project emissions'],['net_nfz','Net removal'],['cert_nfz','Net after the penalty of a 0-20 cm soil balance, floored at zero'],['credit_frac_nfz','Share of dissolved cations counted'],['nfz_share','Share of released charge past 20 cm'],['tau','Fraction of rock dissolved']]
  :[['stored','Counted at 60 cm (after acid correction, river and ocean)'],['emissions','Project emissions'],['net','Net removal'],['cert_floor','Net after the soil-balance penalty, floored at zero'],['credit_frac','Share of dissolved cations counted'],['exp_share','Share of released charge past 60 cm'],['tau','Fraction of rock dissolved']];
 const rows=[];metrics.forEach(([m,lab])=>{if(!c[m])return;const d=(m.indexOf('share')>=0||m.indexOf('credit')>=0)?4:3;c[m].year.forEach((y,i)=>{rows.push([lab,y,fmt(c[m].P30[i],d),fmt(c[m].P50[i],d),fmt(c[m].P90[i],d)]);});});
 $('m_tab').innerHTML=table(['Quantity','Year','P30','P50','P90'],rows);}
['m_rate','m_n','m_acc','m_par','m_read'].forEach(id=>$(id).addEventListener('input',drawNet));drawNet();
function sg(v){return ok(v)?(Math.abs(v)<1e-6?'0':String(Number(Number(v).toPrecision(2)))):'n/a';}
function drawVOI(){const t=$('m_voit').value;
 if(t==='__first'){$('m_voi').innerHTML=table(['Rank','First measurement','Target on which it counts','Gain in P30','Noise floor','Share of resolvable gain (%)','Cost (EUR)','Ranking index'],D.first.map(r=>[r.rank,r.m+(r.marginal?' (marginal)':''),r.target,sg(r.gain)+(r.unit==='fraction'?'':' t CO2e/ha'),sg(r.floor),fmt(r.share,1),fmt(r.cost,0),fmt(r.idx,1)]));return;}
 const v=D.voi[t]||[];
 $('m_voi').innerHTML=table(['Measurement','Cost (EUR)','Gain in P30','Noise floor','Above floor','Ranking index (gain per EUR)'],v.map(r=>[r.m,fmt(r.cost,0),sg(r.voi),sg(r.floor),r.above?'yes':'no',(r.above&&ok(r.per))?Number(r.per).toExponential(1):'not ranked']));}
$('m_voit').addEventListener('input',drawVOI);drawVOI();

/* ---------------- rock-char ---------------- */
const SC={rock:'Rock only',rock_lime:'Rock plus lime (2 t/ha)',rock_biochar:'Rock plus biochar (central)',rock_biochar_best:'Rock plus biochar (favourable case)',rockchar:'Rock-char blend'};
Object.keys(SC).forEach(k=>{const o=document.createElement('option');o.value=k;o.textContent=SC[k];$('r_sc').appendChild(o);});
function drawRC(){const sc=$('r_sc').value,r=$('r_rate').value,y=+$('r_year').value,i=y-1;$('r_year_l').textContent=y;
 const series=Object.keys(SC).map((k,j)=>{const d=D.rc[k+'|'+r];return {x:YRS,y:d?d.release_frac:[],color:k===sc?'#000':'#999',w:k===sc?2.4:1,dash:['','5 3','2 2','8 3 2 3','1 3'][j],label:SC[k]};});
 chart($('r_c1'),{series:series,xlab:'Years after spreading',ylab:'Fraction of rock dissolved',ymin:0,vline:y,legendLeft:true});
 const d=D.rc[sc+'|'+r];const f=$('r_fill');clear(f);if(!d)return;const fr=Math.max(0,d.fill_rock[i]||0),fa=Math.max(0,d.fill_amendment[i]||0);
 S('rect',{x:10,y:16,width:400,height:28,fill:'#fff',stroke:'#000'},f);S('rect',{x:10,y:16,width:Math.min(1,fr)*400,height:28,fill:'#000'},f);
 S('rect',{x:10+Math.min(1,fr)*400,y:16,width:Math.min(1-Math.min(1,fr),fa)*400,height:28,fill:'#999'},f);
 S('text',{x:10,y:62,'font-size':11},f,'black: rock '+pct(fr,1)+'   grey: lime or biochar ash '+pct(fa,1)+'   white: still acidic');
 $('r_txt').innerHTML='<div class="kv">Rock dissolved: <b>'+pct(d.release_frac[i],1)+'</b></div><div class="kv">pH 0-10 cm, treated against control: '+fmt(d.ph_c1[i],2)+' against '+fmt(d.ph_ctrl_c1[i],2)+'</div><div class="kv">Base saturation 0-10 cm: '+pct(d.bs_c1[i],0)+' against '+pct(d.bs_ctrl_c1[i],0)+'</div><div class="kv">Released charge exported below 60 cm: '+pct(d.export_share[i],2)+'</div>';}
['r_sc','r_rate','r_year'].forEach(id=>$(id).addEventListener('input',drawRC));drawRC();
(()=>{const L=D.ledger;const lab={scenario:'Scenario',product_t_ha:'Rate (t/ha)',p_breakthrough_by_30:'P(breakthrough by yr 30)',p_breakthrough_by_100:'P(by yr 100)',p_none_by_300:'P(none by yr 300)',breakthrough_yr_p10:'Year P10',breakthrough_yr_p50:'Year P50',breakthrough_yr_p90:'Year P90',biochar_co2_100yr_p50:'Biochar t CO2/ha at 100 yr (P50)',biochar_co2_500yr_p50:'at 500 yr',biochar_co2_1000yr_p50:'at 1,000 yr'};
 $('r_led').innerHTML=table(L.cols.map(c=>lab[c]),L.rows.map(r=>r.map((v,j)=>j===0?(SC[v]||v):(v===null?(j>=5&&j<=7?'> 300':'n/a'):(j>=2&&j<=4?fmt(v,2):j>=8?fmt(v,1):fmt(v,0))))));})();

/* ---------------- lab mode ---------------- */
function drawLab(){const kq=$('l_k').value,lq=$('l_lf').value;
 const series=D.lab.ph.map((ph,j)=>{const b=D.lab.batch[kq+'|'+lq+'|'+ph];return {x:b.days,y:b.f,dash:['','5 3','1 3'][j%3],marker:true,label:'pH '+ph};});
 chart($('l_c1'),{series:series,xlab:'Days',ylab:'Fraction of rock charge released',ymin:0,legendLeft:true});
 const sd=$('l_sd').value;const P=D.lab.power;const ser=[];[40,100].forEach((r,j)=>{const h=P.filter(p=>p.rate===r);
  ser.push({x:h.map(p=>p.n),y:h.map(p=>sd==='h'?p.bs_h:p.bs_f),dash:j?'5 3':'',marker:true,label:'base saturation, '+r+' t/ha'});
  ser.push({x:h.map(p=>p.n),y:h.map(p=>sd==='h'?p.ph_h:p.ph_f),color:'#888',dash:j?'5 3':'',marker:true,label:'pH, '+r+' t/ha'});});
 chart($('l_c2'),{series:ser,xlab:'Mesocosms per treatment',ylab:'Power (one-sided, alpha 0.05)',ymin:0,ymax:1.02});}
['l_k','l_lf','l_sd'].forEach(id=>$(id).addEventListener('input',drawLab));drawLab();
$('l_design').innerHTML=table(['Batch design','Reactors','SE of pH order','Order SD before / after','Field log10 rate SD before / after'],D.lab.design.map(d=>[d.d,d.reactors,fmt(d.se,3),fmt(d.o0,3)+' / '+fmt(d.o1,3),fmt(d.k0,3)+' / '+fmt(d.k1,3)]))+'<div class="note">A batch rate barely narrows the field rate: the lab-to-field factor (10 to 1,000) is wider than the field prior.</div>';
$('l_cm').innerHTML=table(['Test','Rate (t/ha)','Field rate','Dissolved','Held in soil','Leached','pH change 0-10 cm','Base saturation change'],D.lab.cm.map(c=>[c.kind==='column'?'Column (end)':'Mesocosm (12 months)',c.rate,c.kq,pct(c.rel,2),pct(c.held,1),pct(c.leached,2),fmt(c.dph,3),fmt(c.dbs,3)]))+'<div class="note">Almost all released charge stays on the exchanger: sample the soil by depth at the end, do not rely on effluent.</div>';

/* ---------------- statistics ---------------- */
const SR=D.stats.rows;[...new Set(SR.map(r=>r[0]))].forEach(l=>{const o=document.createElement('option');o.textContent=l;$('s_lay').appendChild(o);});
function fillContrasts(){const lay=$('s_lay').value,resp=$('s_resp').value;const cs=[...new Set(SR.filter(r=>r[0]===lay&&r[4]===resp).map(r=>r[5]))];const cur=$('s_con').value;clear($('s_con'));
 cs.forEach(c=>{const o=document.createElement('option');o.textContent=c;$('s_con').appendChild(o);});if(cs.includes(cur))$('s_con').value=cur;else if(cs.includes('rock_40'))$('s_con').value='rock_40';}
function drawStats(){const lay=$('s_lay').value,resp=$('s_resp').value,con=$('s_con').value,vr=+$('s_var').value;
 const h=SR.filter(r=>r[0]===lay&&r[4]===resp&&(r[5]===con||r[5]==='all treatments'||r[5]==='interaction')&&Math.abs(r[2]-vr)<1e-9);
 const years=[...new Set(h.map(r=>r[1]))].sort((a,b)=>a-b);const tests=[...new Set(h.map(r=>r[3]+(r[5]!==con?' ['+r[5]+']':'')))];
 const rows=tests.map(t=>[t].concat(years.map(y=>{const m=h.find(r=>(r[3]+(r[5]!==con?' ['+r[5]+']':''))===t&&r[1]===y);return m?m[6]:null;})));
 $('s_tab').innerHTML=table(['Test'].concat(years.map(y=>'Year '+y)),rows,1);}
['s_lay','s_resp'].forEach(id=>$(id).addEventListener('input',()=>{fillContrasts();drawStats();}));['s_con','s_var'].forEach(id=>$(id).addEventListener('input',drawStats));
fillContrasts();drawStats();
$('s_feas').innerHTML=table(['Layout','Plot side (m)','Plots needed','Plots that fit (upper bound)','Area needed (ha)'],D.stats.feas.map(r=>[r[0],fmt(r[1],0),ok(r[2])?fmt(r[2],0):'n/a',fmt(r[3],0),ok(r[4])?fmt(r[4],1):'n/a']));

/* ---------------- about ---------------- */
(()=>{const h=D.head;let t='<h3>Headline planning numbers (40 t/ha, 50 kg N/ha; model projections, not creditable removal)</h3><table><tr><th>Quantity</th><th>P30 / P50 / P90</th></tr>';
 h.rows.forEach(r=>{t+='<tr><td>'+r[0]+'</td><td>'+r[1].map(v=>fmt(v,r[2])).join(' / ')+'</td></tr>';});
 t+='<tr><td>River and ocean retention (P5 / P30 / P50 / P95)</td><td>'+h.eta_total.map(v=>fmt(v,3)).join(' / ')+'</td></tr>';
 $('a_head').innerHTML=t+'</table><p class="note">Built on '+h.generated+'. A guide for readers who are not specialists, built from the same data files, is in <a href="guide.html">guide.html</a>.</p>';})();
</script>
</body>
</html>
"""


def main():
    cfg = load_config()
    scen, ranges = scen_block()
    grid = grid_block(cfg)
    m4d, voi, first = m4_block()
    rc, ledger = rc_block()
    data = dict(scen=scen, ranges=ranges, grid=grid, m4=m4d, voi=voi, first=first, rc=rc, ledger=ledger, lab=lab_block(), stats=stats_block(),
                head=headline())
    payload = json.dumps(data, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")
    html = TEMPLATE.replace("__DATA__", payload)
    path = REPORT / "interactive" / "explorer.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
    res = dict(size_kb=round(path.stat().st_size / 1024), grid_points=len(grid["oor"]),
               grid_out_of_range_share=round(float(np.mean(grid["oor"])), 3), scenarios=len(scen))
    update_results("explorer", res, replace=True)
    print("Explorer written:", path.relative_to(REPORT.parent), res)


if __name__ == "__main__":
    main()
