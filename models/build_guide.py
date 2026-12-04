"""Build report/interactive/guide.html: one offline file (no network, no libraries) that explains the results
to a reader who is not a specialist. Black and white.

PLANNING MODEL ONLY. No rock has been spread and no field data exist. Every number in the guide is a model
output read from data/derived by this script; none is measured or creditable removal.

The guide and the explorer read the same files in data/derived (the data blocks of the explorer builder are
reused here), and run_all.py rebuilds both after every model run, so the two cannot drift apart. The five
headline findings are taken word for word from the report that the same run has just built.

Parts: the five findings with their evidence; the path of one tonne of basalt; the Isometric checklist;
a comparison of two scenarios; what to measure first; the planned lab tests with their predicted results
and a place to enter measured ones; a glossary whose terms can be hovered anywhere in the page.
"""
from __future__ import annotations

import base64
import json
import os
import re
import sys
from datetime import date

import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import build_explorer as bx  # noqa: E402
from build_report import NAME, headline_findings  # noqa: E402
from common import OUT, REPORT, load_results, update_results  # noqa: E402

ROOT = REPORT.parent
H, HC, C = "40t_N50_B_insitu_net", "40t_N50_column_hco3", "40t_N50_A_net"
YEARS = [1, 3, 5, 10, 20, 30]
KG_PER_T = 1000.0 / 40.0          # t CO2e per ha at 40 t/ha -> kg CO2e per tonne of rock

# Status of each protocol requirement at the planning stage (row number of report/protocol_requirements.md).
#   met  : the trial plan or the documents we hold already cover it, or it is routine; nothing is measured yet
#   data : can only be settled by a measurement, a record or an answer from Isometric that does not exist yet
#   risk : the model or the site says the requirement is hard to meet on these soils, or the text is unclear here
STATUS = {1: "risk", 2: "data", 3: "data", 4: "data", 5: "data", 6: "met", 7: "data", 8: "risk", 9: "risk", 10: "risk", 11: "met",
          12: "risk", 13: "met", 14: "data", 15: "data", 16: "risk", 17: "met", 18: "risk", 19: "risk", 20: "met", 21: "data",
          22: "data", 23: "met", 24: "data", 25: "met", 26: "met", 27: "risk", 28: "data", 29: "data", 30: "data", 31: "met",
          32: "met", 33: "met"}
STATUS_LABEL = {"met": "met in the plan", "data": "needs data", "risk": "at risk"}

GLOSSARY = [
    ("P30", "The value that 30% of the model's outcomes fall below. Isometric issues certificates on the 30th percentile, so it is the cautious figure. Here it is a planning percentile of what is not yet known, not a measured one."),
    ("P50", "The median: half of the model's outcomes fall below it."),
    ("P90", "The value that 90% of the model's outcomes fall below: the optimistic end of the range."),
    ("net sorption", "Cations from the rock that stick to the soil's exchange sites instead of leaving with the drainage water. The protocol treats them as a temporary loss."),
    ("CEC", "Cation exchange capacity: how much positive charge (calcium, magnesium, potassium, sodium, hydrogen, aluminium) a soil can hold on its surfaces."),
    ("base saturation", "The share of the exchange capacity occupied by calcium, magnesium, potassium and sodium rather than by acidity."),
    ("near-field zone", "The soil layer that is sampled, 20 cm deep on untilled land. The protocol counts removal when cations leave it."),
    ("NFZ", "Near-field zone: the soil layer that is sampled, 20 cm deep on untilled land. The protocol counts removal when cations leave it."),
    ("eta_RiverOcean", "The share of the alkalinity leaving the soil that is still stored as bicarbonate after losses in the river and in the ocean."),
    ("Andosol", "A soil formed on volcanic ash, rich in allophane and organic matter, with a large exchange capacity that grows as pH rises."),
    ("Method B", "One of the protocol's three ways to deduct weathering done by acids other than carbonic acid; it uses soil pH and soil CO2."),
    ("bicarbonate", "The dissolved form in which captured CO2 travels with the rock's cations to the sea."),
    ("alkalinity", "The acid-neutralising charge carried by water; here mostly bicarbonate."),
    ("value of information", "How much the planning P30 of a result would rise if a measurement removed the uncertainty of the inputs it informs."),
    ("noise floor", "The gain the same calculation finds for made-up inputs that do nothing. A real gain must exceed it."),
    ("Monte Carlo", "Running the model thousands of times with inputs drawn from their plausible ranges."),
    ("emulator", "A fast statistical stand-in fitted to several hundred PHREEQC runs so that the Monte Carlo can run."),
    ("PHREEQC", "The geochemical program of the US Geological Survey used here to model the soil column."),
    ("t CO2e", "Tonnes of carbon dioxide equivalent."),
]


def _tri(s4, case, metric, year, scale=1.0, n=4):
    r = s4[(s4.case == case) & (s4.metric == metric) & (s4.year == year)]
    if len(r) != 1:
        raise KeyError(f"model4_summary.csv: {case}, {metric}, year {year} matched {len(r)} rows")
    r = r.iloc[0]
    return [bx.sig(r.P30 * scale, n), bx.sig(r.P50 * scale, n), bx.sig(r.P90 * scale, n)]


def _num(a, nd=2):
    return " / ".join(f"{v:.{nd}f}" for v in a) if isinstance(a, (list, tuple)) else f"{a:.{nd}f}"


def _pct(a, nd=0):
    return " / ".join(f"{100 * v:.{nd}f}%" for v in a) if isinstance(a, (list, tuple)) else f"{100 * a:.{nd}f}%"


def _img(name):
    return base64.b64encode((ROOT / "figures" / name).read_bytes()).decode("ascii")


# ---------------------------------------------------------------------------------------
def findings_block(res, s4):
    md = (REPORT / f"{NAME}.md").read_text(encoding="utf-8")
    items = headline_findings(md)
    m4, m3, m1, ts, lab = res["model4"], res["model3"], res["model1"], res["trial_statistics"], res["lab"]
    S = "data/derived/model4_summary.csv"
    R = "data/derived/results.json"
    fm = pd.read_csv(OUT / "model4_first_measurements.csv")
    ev = [
        dict(fig="fig_m2_cation_fate.png", cap="Model 2 (PHREEQC): where the rock's cations go in 0-60 cm, by application rate, as shares of the cations released so far.",
             model="Model 2 (PHREEQC soil column) and Model 4 (Monte Carlo, %d draws)" % m4["n_mc"],
             rows=[["Rock dissolved by year 10 (P30 / P50 / P90)", _pct(_tri(s4, H, "tau", 10)), f"{S}: {H}, tau"],
                   ["Rock dissolved by year 30", _pct(_tri(s4, H, "tau", 30)), f"{S}: {H}, tau"],
                   ["Released charge that has crossed 20 cm by year 30", _pct(_tri(s4, H, "nfz_share", 30), 1), f"{S}: {H}, nfz_share"],
                   ["Released charge that has left 60 cm by year 30", _pct(_tri(s4, H, "exp_share", 30), 2), f"{S}: {H}, exp_share"],
                   ["Part of the extra flux past 20 cm carried by bicarbonate, year 30", _num(m4["nfz_hco3_part_of_flux_p30_p50_p90_y30"]["40t"]),
                    f"{R}: model4, nfz_hco3_part_of_flux_p30_p50_p90_y30"]]),
        dict(fig="fig_m4_fan.png", cap="Model 4: net removal under the 20 cm reading (Method B) and the 60 cm reading at 40 t/ha, and under the 20 cm reading at 100 t/ha.",
             model="Model 4 (protocol Equation 4 with project emissions, Monte Carlo)",
             rows=[["Net removal at year 30, counted at 20 cm, Method B (t CO2e/ha)", _num(_tri(s4, H, "net_nfz", 30)), f"{S}: {H}, net_nfz"],
                   ["Net removal at year 30, counted at 20 cm, column bicarbonate only", _num(_tri(s4, HC, "net_nfz", 30)), f"{S}: {HC}, net_nfz"],
                   ["Net removal at year 30, counted at 60 cm", _num(_tri(s4, C, "net", 30)), f"{S}: {C}, net"],
                   ["Draws with a positive net at year 30, 20 cm reading, Method B: 40 t/ha and 100 t/ha",
                    _pct(m4["net_nfz_share_of_draws_positive_y30"]["40t_B_insitu_net"]) + " and " + _pct(m4["net_nfz_share_of_draws_positive_y30"]["100t_B_insitu_net"]),
                    f"{R}: model4, net_nfz_share_of_draws_positive_y30"],
                   ["Project emissions by year 30 (t CO2e/ha)", _num(_tri(s4, H, "emissions", 30)), f"{S}: {H}, emissions"]]),
        dict(fig="fig_stats_power.png", cap="Trial statistics: power against years after spreading for the protocol test and for the responses that do move.",
             model="Model 1 (soil mass balance with immobile tracers) and the trial statistics module",
             rows=[["Titanium in rock relative to soil, median: basaltic and trachytic soils", _num(m1["ti_contrast_p50_basaltic"], 1) + " and " + _num(m1["ti_contrast_p50_trachytic"], 1),
                    f"{R}: model1, ti_contrast_p50_*"],
                   ["Power of the protocol's test for a fall in base cations, year 3 and year 10 (its false-positive rate is 0.05)",
                    _num(ts["protocol_ttest_power_planned_rock40"]["3"]) + " and " + _num(ts["protocol_ttest_power_planned_rock40"]["10"]),
                    f"{R}: trial_statistics, protocol_ttest_power_planned_rock40"],
                   ["Power to see the rise in base saturation and in pH by year 3", _num(ts["holm_bs_power_planned_rock40"]["3"]) + " and " + _num(ts["holm_ph_power_planned_rock40"]["3"]),
                    f"{R}: trial_statistics, holm_*_power_planned_rock40"],
                   ["Draws in which the penalty of a 0-20 cm soil balance exceeds what is counted, 40 t/ha", _pct(m4["cert_nfz_share_of_draws_penalised_to_zero_y30"]["40t"]),
                    f"{R}: model4, cert_nfz_share_of_draws_penalised_to_zero_y30"]]),
        dict(fig="fig_m3_downstream.png", cap="Model 3: calcite saturation at the river mixing point and the distribution of the ocean retention factor.",
             model="Model 3 (river mixing in PHREEQC and the ocean factor with PyCO2SYS)",
             rows=[["Share kept in the river", _num(m3["eta_river_used"], 3), f"{R}: model3, eta_river_used"],
                   ["Share kept in the ocean (P5 / P30 / P50 / P95)", _num(m3["eta_ocean_p5_p30_p50_p95"], 3), f"{R}: model3, eta_ocean_p5_p30_p50_p95"],
                   ["River and ocean together (P5 / P30 / P50 / P95)", _num(m3["eta_total_p5_p30_p50_p95"], 3), f"{R}: model3, eta_total_p5_p30_p50_p95"]]),
        dict(fig="fig_m4_voi.png", cap="Model 4: value of information for net removal under the 20 cm reading at year 30, before and after the measurement penalty; the dotted marks are the noise floor.",
             model="Model 4 (value of information with a noise floor) and the lab simulator",
             rows=[[f"Rank {int(r['rank'])}: {r.measurement}", f"gain {bx.sig(r.gain, 2)}" + ("" if r.unit == "fraction" else " t CO2e/ha") + f"; about {r.cost_eur:,.0f} EUR",
                    "data/derived/model4_first_measurements.csv"] for _, r in fm.head(5).iterrows()]
             + [["Spread (SD of log10) of the field dissolution rate: before and after a batch reactor series", _num(lab["batch_field_log10k_sd_prior_after"], 3),
                 f"{R}: lab, batch_field_log10k_sd_prior_after"],
                ["The same after four mesocosms at 100 t/ha", _num(lab["mesocosm_field_log10k_sd_after_100t_n4"], 3), f"{R}: lab, mesocosm_field_log10k_sd_after_100t_n4"]]),
    ]
    out = []
    for text, e in zip(items, ev):
        m = re.match(r"^\d+\.\s+\*\*(.+?)\*\*\s*(.*)$", text, flags=re.S)
        if not m:
            raise SystemExit("guide: a headline finding of the report does not start with a bold title")
        out.append(dict(title=m.group(1), text=m.group(2), model=e["model"], rows=e["rows"], cap=e["cap"], img=_img(e["fig"])))
    return out


def story_block(res, s4):
    by = []
    for y in YEARS:
        by.append(dict(tau=_tri(s4, H, "tau", y), nfz=_tri(s4, H, "nfz_share", y), hco3=_tri(s4, H, "nfz_hco3_share", y), exp=_tri(s4, H, "exp_share", y),
                       cnt_a=_tri(s4, C, "stored_nfz", y, KG_PER_T), cnt_b=_tri(s4, H, "stored_nfz", y, KG_PER_T), cnt_c=_tri(s4, HC, "stored_nfz", y, KG_PER_T),
                       cnt60=_tri(s4, C, "stored", y, KG_PER_T), emis=_tri(s4, H, "emissions", y, KG_PER_T), net_b=_tri(s4, H, "net_nfz", y, KG_PER_T),
                       net_c=_tri(s4, HC, "net_nfz", y, KG_PER_T), net60=_tri(s4, C, "net", y, KG_PER_T)))
    return dict(years=YEARS, by=by, potential_kg=bx.sig(res["model4"]["potential_t_co2_ha_40t_p50"] * KG_PER_T, 4), eta=res["model3"]["eta_total_p5_p30_p50_p95"],
                eta_river=res["model3"]["eta_river_used"])


def checklist_block():
    rows, inside = [], False
    for line in (REPORT / "protocol_requirements.md").read_text(encoding="utf-8").split("\n"):
        if line.startswith("| # | Requirement"):          # the requirements table; the file holds other numbered tables
            inside = True
            continue
        if inside and not line.startswith("|"):
            break
        if not inside or not re.match(r"^\| \d+ \| ", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
        if len(cells) != 6:
            raise SystemExit(f"guide: requirement row {cells[0]} has {len(cells)} cells, expected 6")
        n = int(cells[0])
        d = re.search(r"\*\*(High|Medium|Low)", cells[4])
        diff = d.group(1) if d else "not rated"
        st = STATUS[n]
        if diff == "High" and st == "met":
            raise SystemExit(f"guide: requirement {n} is rated High but marked as met")
        rows.append(dict(n=n, req=cells[1], says=cells[2], measure=cells[3], andosol=cells[4], implication=cells[5], difficulty=diff, status=st))
    if sorted(r["n"] for r in rows) != sorted(STATUS):
        raise SystemExit("guide: the requirement rows and the status table do not match")
    return rows


def compare_block(s4):
    groups = []
    # --- rate and fertiliser: Model 4 Monte Carlo
    items = []
    for r in (1, 40, 100):
        for n in (0, 50, 150):
            b, c, a = f"{r}t_N{n}_B_insitu_net", f"{r}t_N{n}_column_hco3", f"{r}t_N{n}_A_net"
            items.append(dict(label=f"{r} t/ha of rock, {n} kg N/ha/yr of fertiliser",
                              v=[_pct(_tri(s4, b, "tau", 10)), _pct(_tri(s4, b, "tau", 30)), _pct(_tri(s4, b, "nfz_share", 30), 1),
                                 _num(_tri(s4, b, "stored_nfz", 30), 3), _num(_tri(s4, b, "emissions", 30)), _num(_tri(s4, b, "net_nfz", 30)),
                                 _num(_tri(s4, c, "net_nfz", 30)), _num(_tri(s4, a, "net", 30))]))
    groups.append(dict(name="Rock rate and fertiliser (Model 4, Monte Carlo)", a=4, b=7, items=items,
                       rows=["Rock dissolved by year 10", "Rock dissolved by year 30", "Released charge past 20 cm by year 30",
                             "Counted at 20 cm, Method B, year 30 (t CO2e/ha)", "Project emissions by year 30 (t CO2e/ha)",
                             "Net, counted at 20 cm, Method B, year 30 (t CO2e/ha)", "Net, counted at 20 cm, column bicarbonate, year 30 (t CO2e/ha)",
                             "Net, counted at 60 cm, year 30 (t CO2e/ha)"],
                       note="Each cell is planning P30 / P50 / P90 over what is not yet known about the site and the rock. Model projections, not creditable removal."))
    # --- pasture against arable: central PHREEQC runs
    scen, _ = bx.scen_block()
    items = []
    for lu, lab in (("pasture", "Grazed pasture, rock left in 0-10 cm"), ("arable", "Arable, rock mixed into 0-20 cm")):
        for r in (40, 100):
            k = next((k for k in scen if k.split("|")[0] == lu and float(k.split("|")[1]) == 4000 and float(k.split("|")[2]) == 50 and float(k.split("|")[3]) == r), None)
            if k is None:
                continue
            h = scen[k]
            items.append(dict(label=f"{lab}, {r} t/ha", v=[_pct(h["release_frac"][9]), _pct(h["release_frac"][29]), _pct(h["sorb_top"][29], 1), _pct(h["sorb_sub"][29], 1),
                                                           _pct(h["export"][29], 2), _num(h["method_b_insitu"][29])]))
    groups.append(dict(name="Pasture against arable (Model 2, central PHREEQC runs)", a=0, b=min(2, len(items) - 1), items=items,
                       rows=["Rock dissolved by year 10", "Rock dissolved by year 30", "Released charge held in 0-20 cm, year 30", "Released charge held in 20-60 cm, year 30",
                             "Released charge that has left 60 cm, year 30", "Method B factor at in-situ pH, year 30"],
                       note="One PHREEQC run each at central soil values, 50 kg N/ha/yr and a soil pCO2 of 4,000 ppm, so there is no uncertainty band. Model projections."))
    # --- with and without biochar: PHREEQC amendment runs
    rc, _ = bx.rc_block()
    labs = dict(rock="Rock only", rock_lime="Rock plus lime", rock_biochar="Rock plus biochar", rockchar="Rock-char blend")
    items = []
    for sc, lab in labs.items():
        for r in (40, 100):
            h = rc.get(f"{sc}|{r}")
            if h is None:
                continue
            items.append(dict(label=f"{lab}, {r} t/ha of product", v=[_pct(h["release_frac"][9]), _pct(h["release_frac"][29]),
                                                                       _num(h["ph_c1"][29]) + " against " + _num(h["ph_ctrl_c1"][29]),
                                                                       _pct(h["bs_c1"][29]) + " against " + _pct(h["bs_ctrl_c1"][29]),
                                                                       _pct(h["sorb_share"][29], 1), _pct(h["export_share"][29], 2)]))
    ib = next((i for i, it in enumerate(items) if it["label"].startswith("Rock plus biochar, 40")), min(1, len(items) - 1))
    groups.append(dict(name="With and without biochar or lime (PHREEQC amendment runs)", a=0, b=ib, items=items,
                       rows=["Rock dissolved by year 10 (share of the rock in the product)", "Rock dissolved by year 30", "Pore-water pH of the top cell at year 30, treated against control",
                             "Base saturation of the top cell at year 30, treated against control", "Released charge held on exchange sites, year 30",
                             "Released charge that has left 60 cm, year 30"],
                       note="One PHREEQC run each at central soil values. Biochar carbon is a separate pool and is not added to the rock's alkalinity here (see the report, section 8). Model projections."))
    return groups


def voi_block():
    voi = pd.read_csv(OUT / "model4_voi.csv")
    voi["above"] = voi.above_floor.astype(str).str.lower().isin(["true", "1"])
    tg = [("cert_nfz_y30", "Counted at 20 cm: net after the soil-balance penalty (floored at zero), year 30", "t CO2e/ha"),
          ("net_nfz_y30", "Counted at 20 cm: net removal, Method B, year 30", "t CO2e/ha"),
          ("net_nfz_y30_column_hco3", "Counted at 20 cm: net removal, column bicarbonate only, year 30", "t CO2e/ha"),
          ("net_nfz_y30_100t", "Counted at 20 cm: net removal at 100 t/ha, year 30", "t CO2e/ha"),
          ("physical_y30", "Alkalinity leaving 60 cm, year 30", "t CO2e/ha"),
          ("tau_y10", "Fraction of rock dissolved, year 10", "(fraction)")]
    label = {t: lab for t, lab, _ in tg}
    clears = {m: "; ".join(label[t] for t in label if ((voi.measurement == m) & (voi.target == t) & voi.above).any()) for m in voi.measurement.unique()}
    targets = []
    for t, lab, unit in tg:
        h = voi[voi.target == t].sort_values("voi_t_ha", ascending=False)
        if h.empty:
            raise SystemExit(f"guide: target {t} is missing from model4_voi.csv")
        targets.append(dict(id=t, label=lab, unit=unit, rows=[dict(m=r.measurement, informs=r.informs, cost=bx.sig(r.cost_eur, 6), voi=bx.sig(r.voi_t_ha, 4),
                                                                    floor=bx.sig(r.noise_floor_t_ha, 4), above=int(r.above), clears=clears[r.measurement])
                                                               for r in h.itertuples()]))
    return dict(targets=targets, first=bx.m4_block()[2])


def lab_block():
    lab = bx.lab_block()
    tests = []
    for ph in lab["ph"]:
        v = {kq: lab["batch"][f"{kq}|P50|{ph:g}"] for kq in ("P10", "P50", "P90")}
        vals = sorted(v[kq]["f"][-1] for kq in v)
        tests.append(dict(id=f"batch_ph{ph:g}".replace(".", "_"), label=f"Batch reactor at pH {ph:g}: fraction of the rock's base-cation charge released after {int(v['P50']['days'][-1])} days",
                          lo=vals[0], mid=v["P50"]["f"][-1], hi=vals[2]))
    names = dict(rel="fraction of the rock's base-cation charge released by the end of the test", held="share of the released cations still held in the soil",
                 leached="share of the released cations in the leachate", dph="rise in pH of 0-10 cm against the control", dbs="rise in base saturation of 0-10 cm against the control")
    cm = pd.DataFrame(lab["cm"])
    for (kind, rate), h in cm.groupby(["kind", "rate"]):
        h = h.set_index("kq")
        if not {"P10", "P50", "P90"} <= set(h.index):
            continue
        for q, nm in names.items():
            vals = sorted(float(h.loc[kq, q]) for kq in ("P10", "P50", "P90"))
            tests.append(dict(id=f"{kind}_{rate:g}_{q}".replace(".", "_"), label=f"{str(kind).capitalize()} with {rate:g} t/ha of rock: {nm}",
                              lo=bx.sig(vals[0], 4), mid=bx.sig(float(h.loc["P50", q]), 4), hi=bx.sig(vals[2], 4)))
    design = [f"{d['d']}: {d['reactors']} reactors, about {d['cost']:,.0f} EUR. Narrows the spread (SD) of the pH order of dissolution from {d['o0']:.3f} to {d['o1']:.3f}, "
              f"and of the field rate (log10) from {d['k0']:.3f} to {d['k1']:.3f}." for d in lab["design"]]
    power = [f"Mesocosms at {p['rate']:g} t/ha with {p['n']} replicates: power {p['bs_h']:.2f} for base saturation and {p['ph_h']:.2f} for pH in homogenised soil "
             f"({p['bs_f']:.2f} and {p['ph_f']:.2f} with the spread of field cores); spread of the field rate (log10) after the test {p['lk']:.3f}." for p in lab["power"]]
    return dict(tests=tests, design=design, power=power)


# ---------------------------------------------------------------------------------------
TEMPLATE = r"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex, nofollow, noarchive">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Guide to the planning model: enhanced weathering on Azorean Andosols (offline)</title>
<style>
*{box-sizing:border-box}
body{margin:0;font:15px/1.5 -apple-system,"Helvetica Neue",Arial,sans-serif;color:#000;background:#fff}
header{padding:16px 22px 10px;border-bottom:2px solid #000}
h1{font-size:21px;margin:0 0 6px}
h2{font-size:18px;margin:36px 0 8px;border-bottom:1px solid #000;padding-bottom:4px;scroll-margin-top:48px}
h3{font-size:15px;margin:14px 0 6px}
main{max-width:1080px;margin:0 auto;padding:0 22px 60px}
nav{position:sticky;top:0;background:#fff;border-bottom:1px solid #000;padding:7px 22px;display:flex;flex-wrap:wrap;gap:4px 16px;font-size:13.5px;z-index:9}
a{color:#000}
.warn{border:1.5px solid #000;padding:8px 12px;margin:12px 0;font-size:13.5px}
.note{font-size:13px;color:#333}
details{border:1px solid #000;margin:8px 0}
summary{cursor:pointer;padding:9px 12px;font-weight:600}
details[open]>summary{border-bottom:1px solid #000}
.body{padding:10px 14px}
table{border-collapse:collapse;font-size:13px;margin:6px 0;width:100%}
th,td{border:1px solid #999;padding:4px 7px;text-align:left;vertical-align:top}
th{background:#eee}
code{font-size:12px;word-break:break-all}
img{max-width:100%;border:1px solid #ccc;margin-top:8px}
select,input,button{font:inherit;padding:3px 7px;border:1px solid #000;background:#fff;color:#000;max-width:100%}
button{cursor:pointer}button.on{background:#000;color:#fff}
.ctl{display:inline-block;margin:4px 14px 8px 0;font-size:13.5px}
.badge{display:inline-block;font-size:12px;padding:1px 7px;margin-right:8px;border:1.5px solid #000;font-weight:600;min-width:108px;text-align:center}
.b-met{background:#fff}.b-data{border-style:dashed}.b-risk{background:#000;color:#fff}
abbr.g{border-bottom:1px dotted #000;cursor:help;position:relative;text-decoration:none}
abbr.g:hover::after,abbr.g:focus::after{content:attr(data-tip);position:absolute;left:0;top:1.55em;background:#000;color:#fff;padding:7px 9px;width:290px;font-size:12.5px;line-height:1.35;font-weight:400;z-index:20;white-space:normal;text-align:left}
.step{display:grid;grid-template-columns:210px 1fr;gap:4px 16px;padding:10px 0;border-bottom:1px solid #ccc}
.track{height:18px;margin:2px 0 5px}
.bar{height:16px;background:#000;display:inline-block;vertical-align:middle;min-width:2px}
.bar.h{background:#fff;border:1.5px solid #000}
.in{width:110px}
.ok{font-weight:600}.off{background:#000;color:#fff;padding:0 5px}
svg text{font-family:inherit}
@media(max-width:760px){.step{grid-template-columns:1fr}}
</style>
</head>
<body>
<header>
<h1>Guide to the planning model: basalt on Azorean Andosols under grazed pasture</h1>
<div class="warn"><b>Planning model only.</b> No rock has been spread and no field data exist. Nothing in this guide is measured or creditable removal, and nothing in it should be quoted as a carbon claim. Every number is an output of the model built on <span id="gen"></span>; ranges are planning percentiles of what is not yet known about the site and the rock.</div>
</header>
<nav><a href="#s_find">Five findings</a><a href="#s_story">One tonne of basalt</a><a href="#s_check">Isometric checklist</a><a href="#s_cmp">Compare two scenarios</a><a href="#s_voi">What to measure first</a><a href="#s_lab">Lab tests</a><a href="#s_gloss">Glossary</a><a href="explorer.html">Full slider model (explorer.html)</a></nav>
<main>

<h2 id="s_find">1. The five headline findings</h2>
<p class="note gl">Click a finding to open the evidence behind it: the figure, the numbers, the file each number comes from and the model that produced it. The wording is the report's own. Dotted words such as P30 or CEC can be hovered for a one-line explanation.</p>
<div id="find"></div>

<h2 id="s_story">2. The story of one tonne of basalt</h2>
<p class="note gl">One tonne spread at 40 t/ha on grazed pasture with 50 kg N/ha/yr of fertiliser, followed from the field to the sea. Ranges are planning P30 / P50 / P90. Bars are drawn on a square-root scale so that small amounts stay visible; hollow bars are emissions.</p>
<label class="ctl">Years after spreading: <b id="st_yl"></b> <input id="st_y" type="range" min="0" max="5" step="1" value="5"></label>
<div id="story"></div>

<h2 id="s_check">3. Isometric checklist</h2>
<p class="note gl">Every requirement of Isometric's Enhanced Weathering in Agriculture v1.3 and its modules, as tabulated in <code>report/protocol_requirements.md</code>, with our status at the planning stage. <b>Met in the plan</b>: the trial plan or the documents we hold already cover it, or it is routine; nothing has been measured yet. <b>Needs data</b>: only a measurement, a record or an answer from Isometric can settle it. <b>At risk</b>: the model or the site says it is hard to meet on these soils, or the text is unclear for this site. Click a row for the reason.</p>
<div id="ck_f"></div>
<div id="ck_l"></div>

<h2 id="s_cmp">4. Compare two scenarios</h2>
<label class="ctl">Kind of comparison <select id="cp_g"></select></label><br>
<label class="ctl">Scenario A <select id="cp_a"></select></label>
<label class="ctl">Scenario B <select id="cp_b"></select></label>
<div id="cp_t" class="gl"></div>
<p class="note" id="cp_n"></p>

<h2 id="s_voi">5. What to measure first</h2>
<p class="note gl">The value of information of each candidate first measurement: how much the planning P30 of a target would rise if the measurement removed the uncertainty of the inputs it informs. Dark bars clear the noise floor (dotted mark); grey bars do not and are not ranked; a hollow bar is a negative value. Click a bar for the cost and for what the measurement would change. At 40 t/ha net removal is negative at planning P30 and P50 under every reading, so this ranks what each euro teaches, not what it earns.</p>
<label class="ctl">Target <select id="v_t"></select></label>
<div id="v_c" style="overflow-x:auto"></div>
<div id="v_d"></div>
<h3>The ranked list (one rule across targets)</h3>
<div id="v_first"></div>
<p class="note">Rule: a gain counts if it clears the noise floor and is at least 1% of the largest gain any measurement could give on that target; targets in priority order (net after the penalty at 20 cm floored at zero, net at 20 cm, alkalinity leaving 60 cm, fraction dissolved), then gain per euro; each measurement once; no padding. The monitoring log ranks first by construction: at 40 t/ha the first target is minus the emissions in nearly every draw.</p>

<h2 id="s_lab">6. Lab tests: predicted results, and a place for measured ones</h2>
<p class="note gl">Each planned test with the model's predicted result: central value and the range between the low (P10) and the high (P90) field dissolution rate of the prior. For the batch reactors the range is drawn at the median of the lab-to-field factor, which is itself uncertain by two orders of magnitude (assumption A36), so a batch result outside the range is not by itself a failure of the model: it mostly tells us that factor. Type a measured value to see it against the prediction. Entries are kept in this browser only. To update the model itself with real results, fill the templates in <code>data/field</code> and run the updater (<code>run_all.py update</code>); this page then shows the new predictions after the rerun.</p>
<div id="lb_t" style="overflow-x:auto"></div>
<button id="lb_clear">Clear the entered results</button>
<h3>What each test narrows</h3>
<ul id="lb_d" class="note"></ul>

<h2 id="s_gloss">7. Glossary</h2>
<div id="gl_l"></div>

<h2>8. The full model</h2>
<p class="gl">The explorer, <a href="explorer.html">explorer.html</a>, holds the soil profile over time, sliders on the emulator, net removal under both readings and every reading of the acid correction, rock-char, lab mode and trial statistics. It is built from the same data files in the same run as this guide.</p>
</main>
<script id="data" type="application/json">__DATA__</script>
<script>
"use strict";
const D=JSON.parse(document.getElementById('data').textContent);const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
const md=s=>esc(s).replace(/\*\*(.+?)\*\*/g,'<b>$1</b>').replace(/`(.+?)`/g,'<code>$1</code>');
const ok=v=>v!==null&&v!==undefined&&isFinite(v);
const f=(v,d)=>ok(v)?Number(v).toFixed(d):'n/a';
const t3=(a,d)=>a.map(v=>f(v,d)).join(' / ');
const p3=(a,d)=>a.map(v=>ok(v)?f(100*v,d)+'%':'n/a').join(' / ');
const sg=v=>ok(v)?(Math.abs(v)<1e-9?'0':String(Number(Number(v).toPrecision(2)))):'n/a';
function tbl(cols,rows){return '<table><tr>'+cols.map(c=>'<th>'+c+'</th>').join('')+'</tr>'+rows.map(r=>'<tr>'+r.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')+'</table>';}
$('gen').textContent=D.generated;

/* glossary: wrap every known term in the given element */
const TIP={};D.gloss.forEach(g=>{TIP[g[0]]=g[1];});
const GRE=new RegExp('('+D.gloss.map(g=>g[0]).sort((a,b)=>b.length-a.length).map(t=>t.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('|')+')');
function gloss(root){const w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,{acceptNode:n=>(n.parentNode.closest('abbr,script,style,select,option,button,svg,code')?NodeFilter.FILTER_REJECT:NodeFilter.FILTER_ACCEPT)});
 const nodes=[];while(w.nextNode())nodes.push(w.currentNode);
 nodes.forEach(n=>{const parts=n.nodeValue.split(GRE);if(parts.length<2)return;const fr=document.createDocumentFragment();
  parts.forEach((p,i)=>{if(i%2){const a=document.createElement('abbr');a.className='g';a.tabIndex=0;a.dataset.tip=TIP[p];a.textContent=p;fr.appendChild(a);}else if(p)fr.appendChild(document.createTextNode(p));});
  n.parentNode.replaceChild(fr,n);});}

/* 1. findings */
$('find').innerHTML=D.findings.map((x,i)=>'<details><summary>'+(i+1)+'. '+md(x.title)+'</summary><div class="body gl"><p>'+md(x.text)+'</p><h3>Evidence</h3><p class="note">Produced by: '+esc(x.model)+'.</p>'
 +tbl(['Number','Value','Where it comes from'],x.rows.map(r=>[esc(r[0]),esc(r[1]),'<code>'+esc(r[2])+'</code>']))
 +'<img alt="'+esc(x.cap)+'" src="data:image/png;base64,'+x.img+'"><p class="note">'+esc(x.cap)+'</p></div></details>').join('');

/* 2. one tonne */
function story(){const i=+$('st_y').value,y=D.story.years[i],s=D.story.by[i],P=D.story.potential_kg,E=D.story.eta;$('st_yl').textContent=y;
 const w=v=>Math.max(0,Math.min(100,100*Math.sqrt(Math.abs(v)/P)));
 const bar=(v,h)=>'<div class="track"><span class="bar'+(h?' h':'')+'" style="width:'+w(v)+'%"></span></div>';
 const st=(title,vis,txt)=>'<div class="step"><div><b>'+title+'</b></div><div>'+vis+'<div>'+txt+'</div></div></div>';
 const W=s.tau.map(v=>v*P);let h='';
 h+=st('1. Spread on the field',bar(P),'One tonne of crushed basalt holds enough calcium, magnesium, sodium and potassium to carry about <b>'+f(P,0)+' kg of CO2</b> to the sea as bicarbonate, if every cation dissolved and nothing were lost on the way (model median).');
 h+=st('2. Dissolving',bar(W[1]),'By year '+y+' the model has <b>'+p3(s.tau,0)+'</b> of the rock dissolved: cations worth about '+t3(W,0)+' kg of CO2 released into the soil (using the median potential).');
 h+=st('3. Held in the soil',bar(W[1]*(1-s.nfz[1])),'Almost all of the released cations stick to the exchange sites of the Andosol (net sorption) inside the top 20 cm. Only <b>'+p3(s.nfz,2)+'</b> of them have crossed 20 cm, the base of the near-field zone, where the protocol counts removal.');
 h+=st('4. Lost to acids',bar(W[1]*s.hco3[1]),'Not every cation that crosses 20 cm travels with bicarbonate. Measured against what was released, <b>'+p3(s.hco3,2)+'</b> has crossed 20 cm together with bicarbonate; the rest of the flux is matched by less soil acidity leaving, which the protocol notes and does not credit. Method B, the protocol\'s own correction, deducts less than this.');
 h+=st('5. Draining to the stream',bar(W[1]*s.exp[1]),'Below 20 cm the subsoil catches most of the cations again. <b>'+p3(s.exp,2)+'</b> of the released cations have left the 60 cm soil column as alkalinity.');
 h+=st('6. Stream and sea','','The river keeps '+f(D.story.eta_river,3)+' of the alkalinity and river and ocean together keep <b>'+f(E[2],2)+'</b> (P5 to P95: '+f(E[0],2)+' to '+f(E[3],2)+'). This factor is eta_RiverOcean; it is the best constrained step of the chain.');
 h+=st('7. What is left',bar(s.cnt_b[1]),'What the protocol\'s arithmetic would count per tonne by year '+y+', after the steps above: <b>'+t3(s.cnt_b,1)+' kg CO2e</b> counted at 20 cm with Method B; '+t3(s.cnt_c,1)+' kg counted at 20 cm with bicarbonate only; '+t3(s.cnt60,2)+' kg counted where alkalinity leaves 60 cm.');
 h+=st('8. The project\'s own emissions',bar(s.emis[1],true),'Haulage, spreading, the quarry share and above all monitoring add up to <b>'+t3(s.emis,1)+' kg CO2e</b> per tonne of rock by year '+y+' at 40 t/ha. Monitoring is an assumed placeholder until a logistics log exists.');
 h+=st('9. Net per tonne','','Counted at 20 cm with Method B: <b>'+t3(s.net_b,1)+' kg CO2e</b>. Counted at 20 cm with bicarbonate only: '+t3(s.net_c,1)+'. Counted at 60 cm: '+t3(s.net60,1)+'. A negative number means the emissions are larger than what has left the soil so far. None of this is creditable removal.');
 $('story').innerHTML=h;gloss($('story'));}
$('st_y').addEventListener('input',story);story();

/* 3. checklist */
const LAB={met:'met in the plan',data:'needs data',risk:'at risk'};let ckf='all';
function check(){const c={met:0,data:0,risk:0};D.check.forEach(r=>{c[r.status]++;});
 $('ck_f').innerHTML=[['all','All ('+D.check.length+')'],['met','Met in the plan ('+c.met+')'],['data','Needs data ('+c.data+')'],['risk','At risk ('+c.risk+')']].map(b=>'<button class="'+(ckf===b[0]?'on':'')+'" data-f="'+b[0]+'">'+b[1]+'</button>').join(' ');
 $('ck_l').innerHTML=D.check.filter(r=>ckf==='all'||r.status===ckf).map(r=>'<details><summary><span class="badge b-'+r.status+'">'+LAB[r.status]+'</span>'+r.n+'. '+md(r.req)+'</summary><div class="body"><p><b>What the protocol says.</b> '+md(r.says)+'</p><p><b>What we must measure.</b> '+md(r.measure)+'</p><p><b>How these soils affect it.</b> '+md(r.andosol)+'</p><p><b>What it means for the trial.</b> '+md(r.implication)+'</p></div></details>').join('');
 gloss($('ck_l'));$('ck_f').querySelectorAll('button').forEach(b=>{b.onclick=()=>{ckf=b.dataset.f;check();};});}
check();

/* 4. compare */
function cmp(){const g=D.compare[+$('cp_g').value],A=g.items[+$('cp_a').value],B=g.items[+$('cp_b').value];
 $('cp_t').innerHTML=tbl(['Quantity','A: '+esc(A.label),'B: '+esc(B.label)],g.rows.map((r,i)=>[esc(r),esc(A.v[i]),esc(B.v[i])]));$('cp_n').textContent=g.note;gloss($('cp_t'));}
function cmpGroup(){const g=D.compare[+$('cp_g').value];const o=g.items.map((it,i)=>'<option value="'+i+'">'+esc(it.label)+'</option>').join('');
 $('cp_a').innerHTML=o;$('cp_b').innerHTML=o;$('cp_a').value=g.a;$('cp_b').value=g.b;cmp();}
$('cp_g').innerHTML=D.compare.map((g,i)=>'<option value="'+i+'">'+esc(g.name)+'</option>').join('');
$('cp_g').addEventListener('input',cmpGroup);$('cp_a').addEventListener('input',cmp);$('cp_b').addEventListener('input',cmp);cmpGroup();

/* 5. value of information */
function voiDetail(t,r){$('v_d').innerHTML='<h3>'+esc(r.m)+'</h3>'+tbl(['What','Value'],[['Indicative cost',Number(r.cost).toLocaleString('en-GB')+' EUR'],['Gain in the planning P30 of this target',sg(r.voi)+' '+t.unit],
 ['Noise floor for this measurement',sg(r.floor)+' '+t.unit],['Clears the noise floor on this target',r.above?'yes':'no'],['What it would pin down',esc(r.informs)],['Targets on which it clears the noise floor',esc(r.clears||'none')]]);}
function voi(){const t=D.voi.targets[+$('v_t').value],rows=t.rows;const mx=Math.max.apply(null,rows.map(r=>Math.max(Math.abs(r.voi),r.floor)))||1;
 const L=340,W=470,rh=25,TW=L+W+110;let s='<svg width="'+TW+'" height="'+(rows.length*rh+10)+'" role="img" aria-label="Value of information by measurement">';
 rows.forEach((r,i)=>{const y=i*rh+4,w=W*Math.abs(r.voi)/mx,fx=L+W*r.floor/mx;
  s+='<g class="vb" data-i="'+i+'" style="cursor:pointer"><rect x="0" y="'+y+'" width="'+TW+'" height="'+(rh-2)+'" fill="#fff"/>'
   +'<text x="'+(L-8)+'" y="'+(y+15)+'" text-anchor="end" font-size="12">'+esc(r.m.length>52?r.m.slice(0,50)+'...':r.m)+'</text>'
   +'<rect x="'+L+'" y="'+(y+3)+'" width="'+Math.max(w,1)+'" height="'+(rh-9)+'" fill="'+(r.voi<0?'#fff':(r.above?'#000':'#bbb'))+'" stroke="#000"/>'
   +'<line x1="'+fx+'" x2="'+fx+'" y1="'+y+'" y2="'+(y+rh-3)+'" stroke="#000" stroke-width="1.5" stroke-dasharray="2 2"/>'
   +'<text x="'+(L+Math.max(w,W*r.floor/mx)+7)+'" y="'+(y+15)+'" font-size="11">'+sg(r.voi)+(r.above?'':' (below the floor)')+'</text></g>';});
 $('v_c').innerHTML=s+'</svg>';$('v_c').querySelectorAll('.vb').forEach(g=>{g.onclick=()=>voiDetail(t,rows[+g.dataset.i]);});voiDetail(t,rows[0]);}
$('v_t').innerHTML=D.voi.targets.map((t,i)=>'<option value="'+i+'">'+esc(t.label)+'</option>').join('');$('v_t').addEventListener('input',voi);voi();
$('v_first').innerHTML=tbl(['Rank','Measurement','Target on which it counts','Gain in P30','Noise floor','Share of the resolvable gain','Cost (EUR)'],
 D.voi.first.map(r=>[r.rank,esc(r.m)+(r.marginal?' (marginal)':''),esc(r.target),sg(r.gain)+(r.unit==='fraction'?'':' t CO2e/ha'),sg(r.floor),f(r.share,1)+'%',Number(r.cost).toLocaleString('en-GB')]));

/* 6. lab tests */
const LS='ilha_guide_lab_v1';let ent={};try{ent=JSON.parse(localStorage.getItem(LS)||'{}')||{};}catch(e){ent={};}
function verdicts(){D.lab.tests.forEach(t=>{const v=ent[t.id],c=$('lv_'+t.id);if(v===undefined||v===null){c.textContent='no result entered yet';return;}
 const rel=(t.mid&&isFinite(v/t.mid))?' ('+f(100*v/t.mid,0)+'% of the central prediction)':'';
 c.innerHTML=(v<t.lo?'<span class="off">below the predicted range</span>':v>t.hi?'<span class="off">above the predicted range</span>':'<span class="ok">inside the predicted range</span>')+rel;});}
function lab(){$('lb_t').innerHTML='<table><tr><th>Planned test and quantity</th><th>Predicted low</th><th>Predicted central</th><th>Predicted high</th><th>Measured (enter)</th><th>Measured against predicted</th></tr>'
 +D.lab.tests.map(t=>'<tr><td>'+esc(t.label)+'</td><td>'+sg(t.lo)+'</td><td>'+sg(t.mid)+'</td><td>'+sg(t.hi)+'</td><td><input class="in" type="number" step="any" data-id="'+t.id+'" value="'+(ok(ent[t.id])?ent[t.id]:'')+'"></td><td id="lv_'+t.id+'"></td></tr>').join('')+'</table>';
 $('lb_t').querySelectorAll('input').forEach(i=>{i.addEventListener('input',()=>{if(i.value==='')delete ent[i.dataset.id];else ent[i.dataset.id]=+i.value;try{localStorage.setItem(LS,JSON.stringify(ent));}catch(e){}verdicts();});});verdicts();}
$('lb_clear').onclick=()=>{ent={};try{localStorage.removeItem(LS);}catch(e){}lab();};
$('lb_d').innerHTML=D.lab.design.concat(D.lab.power).map(x=>'<li>'+esc(x)+'</li>').join('');lab();

/* 7. glossary */
$('gl_l').innerHTML=tbl(['Term','Meaning'],D.gloss.map(g=>['<b>'+esc(g[0])+'</b>',esc(g[1])]));
document.querySelectorAll('.gl').forEach(gloss);
</script>
</body>
</html>
"""


def main():
    res = load_results()
    s4 = pd.read_csv(OUT / "model4_summary.csv")
    check = checklist_block()
    data = dict(generated=date.today().isoformat(), findings=findings_block(res, s4), story=story_block(res, s4), check=check, compare=compare_block(s4),
                voi=voi_block(), lab=lab_block(), gloss=[list(g) for g in GLOSSARY])
    payload = json.dumps(data, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")
    path = REPORT / "interactive" / "guide.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(TEMPLATE.replace("__DATA__", payload), encoding="utf-8")
    counts = {STATUS_LABEL[k]: sum(1 for r in check if r["status"] == k) for k in STATUS_LABEL}
    out = dict(size_kb=round(path.stat().st_size / 1024), findings=len(data["findings"]), checklist_rows=len(check), checklist_status=counts,
               scenario_groups=len(data["compare"]), scenarios=sum(len(g["items"]) for g in data["compare"]), voi_targets=len(data["voi"]["targets"]),
               lab_tests=len(data["lab"]["tests"]), glossary_terms=len(GLOSSARY))
    update_results("guide", out, replace=True)
    print("Guide written:", path.relative_to(ROOT), out)


if __name__ == "__main__":
    main()
