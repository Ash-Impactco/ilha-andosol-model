"""Model 3: losses between the base of the soil column (60 cm) and durable storage in the ocean.

Follows the Isometric River and Ocean Losses Module v1.0:
  eta_Total = eta_River x eta_Ocean (Equation 1), each defined on a marginal (project-attributable) basis.

River (default single-mixing-point model, Section 4.1.5): drainage water from the rock plots is mixed
with stream water at 0-50% drainage, re-equilibrated with the stream's own pCO2, and calcite is
allowed to precipitate as soon as it is saturated (SI = 0, the module's conservative default). The
same calculation is repeated with drainage from the no-rock plots; the difference in dissolved
inorganic carbon (DIC) that survives, divided by the alkalinity the rock added, is eta_River (the
module's dual-run marginal approach). All rock alkalinity is assigned to Ca, which maximises calcite
saturation (conservative, and it keeps the NDA cation ratios out of the calculation).

Ocean (default Option 1, Section 4.2.1.1): eta_Ocean = dDIC/dAlk at constant pCO2, the inverse of
the isocapnic quotient from PyCO2SYS, for Azores surface water. Discharge reaches the sea mostly in
October-March (about 75% of rain, Cruz et al. 2009), so the monthly values are weighted by a
rain-shaped discharge curve. Isometric will compute the real value from OceanSODA-ETHZ; this is a
planning estimate (A25). The rock is a silicate (no carbonate), so f = 0 in Equation 10.

PLANNING MODEL ONLY: no field data exist.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd
import PyCO2SYS as pyco2
from phreeqpython import PhreeqPython

from common import OUT, load_config, sample_priors, savefig, style, update_results, LINESTYLES, MARKERS

QUICK = os.environ.get("ERW_QUICK") == "1"
RAIN_MMOL = dict(Na=0.20, Cl=0.233, Mg=0.0226, Ca=0.0044, K=0.0043, S6=0.012)   # as Model 2 (A31)
STREAM_MMOL = dict(Na=0.80, Cl=0.90, Mg=0.20, Ca=0.15, K=0.05, S6=0.08)        # assumed island stream (A32)
MIX_FRACTIONS = [0.0, 0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5]
RESET = "DELETE\n  -all\nEND\n"
# discharge weights by month (Jan..Dec): 75% of the rain falls October-March (Cruz et al. 2009)
DISCHARGE_W = np.array([0.125, 0.125, 0.125, 0.25 / 6, 0.25 / 6, 0.25 / 6, 0.25 / 6, 0.25 / 6, 0.25 / 6, 0.125, 0.125, 0.125])


def lee2006_ta(sss, sst):
    """Surface total alkalinity (umol/kg), subtropical relation of Lee et al. (2006), quoted from
    memory of the published equation (references.py flags this; check before any claim)."""
    return 2305 + 58.66 * (sss - 35) + 2.32 * (sss - 35) ** 2 - 1.41 * (sst - 20) + 0.040 * (sst - 20) ** 2


def eta_ocean(sst, sss, pco2, ta=None):
    """dDIC/dAlk at constant pCO2 (inverse isocapnic quotient), Lueker et al. carbonic constants."""
    sst, sss, pco2 = np.broadcast_arrays(np.asarray(sst, float), np.asarray(sss, float), np.asarray(pco2, float))
    ta = lee2006_ta(sss, sst) if ta is None else np.broadcast_to(np.asarray(ta, float), sst.shape)
    r = pyco2.sys(par1=ta, par2=pco2, par1_type=1, par2_type=4, temperature=sst, salinity=sss,
                  opt_k_carbonic=10, opt_total_borate=2)
    return 1.0 / np.asarray(r["isocapnic_quotient"]), np.asarray(r["saturation_aragonite"])


def monthly_sst(t_min, t_max):
    """Sinusoidal seasonal cycle, coldest in March, warmest in September (A25)."""
    m = np.arange(12)
    return (t_min + t_max) / 2 - (t_max - t_min) / 2 * np.cos(2 * np.pi * (m - 2) / 12)


def ocean_mc(cfg, n, rng, pco2_shift=0.0):
    pr = cfg["priors"]
    s = sample_priors(cfg, ["sss", "pco2_atm_uatm"], n, rng)
    # seasonal range: the prior's 15-24 degC as the mean cold and warm months, each +/-1 degC
    t_min = pr["sst_c"]["low"] + rng.uniform(-1, 1, n)
    t_max = pr["sst_c"]["high"] + rng.uniform(-1, 1, n)
    ta_err = rng.normal(0, 10, n)                     # uncertainty of the TA relation, umol/kg (A25)
    eta_w, eta_flat, omega = np.zeros(n), np.zeros(n), np.zeros(n)
    sst = np.stack([monthly_sst(a, b) for a, b in zip(t_min, t_max)])          # (n, 12)
    sss = np.repeat(s["sss"][:, None], 12, axis=1)
    pc = np.repeat(s["pco2_atm_uatm"][:, None] + pco2_shift, 12, axis=1)
    ta = lee2006_ta(sss, sst) + ta_err[:, None]
    e, om = eta_ocean(sst.ravel(), sss.ravel(), pc.ravel(), ta.ravel())
    e, om = e.reshape(n, 12), om.reshape(n, 12)
    eta_w = (e * DISCHARGE_W).sum(axis=1)
    eta_flat = e.mean(axis=1)
    omega = (om * DISCHARGE_W).sum(axis=1)
    return pd.DataFrame(dict(eta_ocean=eta_w, eta_ocean_unweighted=eta_flat, eta_ocean_warmest=e.min(axis=1),
                             omega_aragonite=omega, sss=s["sss"], pco2=s["pco2_atm_uatm"] + pco2_shift, t_min=t_min, t_max=t_max))


# ---------------------------------------------------------------------------------------
# River: single mixing point (PHREEQC)
# ---------------------------------------------------------------------------------------
def _stream_solution(num, ph, alk_meq, temp=15.0):
    c = STREAM_MMOL
    return f"""SOLUTION {num} stream
  temp {temp}
  units mmol/kgw
  pH {ph:.3f}
  Na {c['Na']}; Mg {c['Mg']}; Ca {c['Ca']}; K {c['K']}; S(6) {c['S6']}
  Alkalinity {alk_meq:.4f} as HCO3
  Cl {c['Cl']} charge
"""


def _drainage_solution(num, conc, no3_mmol, dalk_meq, soil_logpco2, temp=13.5):
    """Drainage at 60 cm: concentrated sea-salt rain, leached nitrate (balanced by Ca from the
    exchanger), plus the rock's alkalinity as Ca(HCO3)2, in equilibrium with soil CO2."""
    r = {k: v * conc for k, v in RAIN_MMOL.items()}
    ca = r["Ca"] + no3_mmol / 2 + dalk_meq / 2
    return f"""SOLUTION {num} drainage
  temp {temp}
  units mmol/kgw
  pH 5.0 charge
  Na {r['Na']:.5f}; Mg {r['Mg']:.5f}; Ca {ca:.5f}; K {r['K']:.5f}; S(6) {r['S6']:.5f}; Cl {r['Cl']:.5f}
  N(5) {no3_mmol:.5f}
  C(4) 1 CO2(g) {soil_logpco2:.3f}
"""


def river_mixing(dalk_meq, stream_ph, stream_alk, conc, no3_mmol, soil_pco2_ppm=4000, ip=None):
    """Mix rock-plot and no-rock drainage with stream water at each fraction; re-equilibrate with the
    stream's pCO2 and let calcite precipitate at SI >= 0. Returns one row per mixing fraction."""
    ip = ip or PhreeqPython().ip
    lp_soil = np.log10(soil_pco2_ppm * 1e-6)
    s = RESET + _stream_solution(1, stream_ph, stream_alk)
    s += "SELECTED_OUTPUT\n  -reset false\nUSER_PUNCH\n  -headings lpco2\n  10 PUNCH SI(\"CO2(g)\")\nEND\n"
    ip.run_string(s)
    lp_stream = float(ip.get_selected_output_array()[-1][0])
    s = RESET + _stream_solution(1, stream_ph, stream_alk)
    s += _drainage_solution(2, conc, no3_mmol, dalk_meq, lp_soil) + _drainage_solution(3, conc, no3_mmol, 0.0, lp_soil)
    s += "END\n"
    rows_in = []
    for k, f in enumerate(MIX_FRACTIONS):
        for tag, src in (("rock", 2), ("norock", 3)):
            s += f"""MIX 1
  1 {1 - f:.4f}
  {src} {f:.4f}
EQUILIBRIUM_PHASES 1
  CO2(g) {lp_stream:.4f} 10
  Calcite 0 0
SELECTED_OUTPUT
  -reset false
USER_PUNCH
  -headings f case dic alk ph si_cal_before si_cal_after
  10 PUNCH {f}, {1 if tag == 'rock' else 0}, TOT("C(4)") * 1000, ALK * 1000, -LA("H+"), SI("Calcite"), SI("Calcite")
END
"""
            rows_in.append((f, tag))
    ip.run_string(s)
    arr = ip.get_selected_output_array()
    df = pd.DataFrame(arr[1:], columns=arr[0])
    # PHREEQC punches the mixture before (step 1) and after (step 2) reaction for each MIX; keep the last per (f, case)
    df = df.groupby(["f", "case"], as_index=False).last()
    # saturation of the unreacted mixture: run again without equilibrium phases
    s2 = RESET + _stream_solution(1, stream_ph, stream_alk)
    s2 += _drainage_solution(2, conc, no3_mmol, dalk_meq, lp_soil) + _drainage_solution(3, conc, no3_mmol, 0.0, lp_soil) + "END\n"
    for f in MIX_FRACTIONS:
        s2 += f"""MIX 1
  1 {1 - f:.4f}
  2 {f:.4f}
SELECTED_OUTPUT
  -reset false
USER_PUNCH
  -headings f si_mix
  10 PUNCH {f}, SI("Calcite")
END
"""
    ip.run_string(s2)
    a2 = ip.get_selected_output_array()
    mix_si = pd.DataFrame(a2[1:], columns=a2[0]).groupby("f", as_index=False).last()
    rock = df[df.case == 1].set_index("f")
    nor = df[df.case == 0].set_index("f")
    out = pd.DataFrame({"f": MIX_FRACTIONS})
    out["dic_added_umol"] = [f * dalk_meq * 1000 for f in MIX_FRACTIONS]
    out["dic_rock_umol"] = rock.loc[MIX_FRACTIONS, "dic"].values * 1000
    out["dic_norock_umol"] = nor.loc[MIX_FRACTIONS, "dic"].values * 1000
    out["si_calcite_mix"] = mix_si.set_index("f").loc[MIX_FRACTIONS, "si_mix"].values
    out["ph_rock"] = rock.loc[MIX_FRACTIONS, "ph"].values
    out["si_calcite_after"] = rock.loc[MIX_FRACTIONS, "si_cal_after"].values
    with np.errstate(invalid="ignore", divide="ignore"):
        out["eta_river"] = np.where(out.dic_added_umol > 0, (out.dic_rock_umol - out.dic_norock_umol) / out.dic_added_umol, np.nan)
    out["stream_log_pco2"] = lp_stream
    return out


def drainage_cases(cfg):
    """Rock alkalinity in drainage (meq/L) from Model 2: year-30 annual export at 40 and 100 t/ha, and
    an upper bound where the whole first-year release at 100 t/ha leaves in the driest drainage."""
    path = OUT / "model2_scenarios.csv"
    cases = []
    drain_mm = 1157.0
    if path.exists():
        g = pd.read_csv(path)
        g = g[(g.land_use == "pasture") & (g.pco2_ppm == 4000) & (g.n_kg_ha == 50)]
        for r in (40, 100):
            h = g[g.rate_t_ha == r].set_index("year")
            annual = h.loc[30, "alk_export"] - h.loc[29, "alk_export"]
            cases.append((f"{r} t/ha, year 30 (Model 2)", max(annual, 0.0) / (drain_mm * 1e4)))
        rel100 = float(g[(g.rate_t_ha == 100) & (g.year == 1)].release.iloc[0])
    else:
        rel100 = 25000.0
        cases += [("40 t/ha, year 30 (Model 2 not run)", 0.1), ("100 t/ha, year 30 (Model 2 not run)", 0.1)]
    cases.append(("upper bound: all of year-1 release at 100 t/ha, 392 mm drainage", rel100 / (392.0 * 1e4)))
    return [(name, eq_l * 1000.0) for name, eq_l in cases]       # meq/L


def figures(mix, mc):
    import matplotlib.pyplot as plt
    style()
    fig, axes = plt.subplots(1, 2, figsize=(8.0, 3.2))
    for k, (case, h) in enumerate(mix.groupby("case_name", sort=False)):
        h = h[(h.stream_ph == h.stream_ph.min()) & (h.stream_alk == h.stream_alk.max())]
        axes[0].plot(h.f, h.si_calcite_mix, LINESTYLES[k % 4], marker=MARKERS[k], color="black", ms=3, label=case[:38])
    axes[0].axhline(0, color="0.5", lw=0.8)
    axes[0].set_xlabel("Share of rock-plot drainage in the mix"); axes[0].set_ylabel("Calcite saturation index")
    axes[0].set_title("River mixing point (most saturated stream)", fontsize=9); axes[0].legend(fontsize=6)
    axes[1].hist(mc.eta_ocean, bins=40, color="0.7", edgecolor="black", lw=0.3)
    axes[1].set_xlabel("eta_Ocean (mol CO2 per mol alkalinity)"); axes[1].set_ylabel("Monte Carlo draws")
    axes[1].set_title("Ocean retention, Azores surface water", fontsize=9)
    fig.suptitle("Model 3: losses after the soil column (planning estimates)", fontsize=9)
    savefig(fig, "fig_m3_downstream.png")


def main():
    cfg = load_config()
    rng = np.random.default_rng(cfg["meta"]["seed"] + 3)
    pr = cfg["priors"]
    ip = PhreeqPython().ip
    # nitrate in drainage: 50 kg N/ha, central leaching share, central drainage
    n_leach = (pr["n_leach_frac"]["low"] + pr["n_leach_frac"]["high"]) / 2
    drain_mm, rain_mm = 1157.0, 1975.0
    no3_mmol = 50.0 * 1000 / 14.007 * n_leach / (drain_mm * 1e4) * 1000
    conc = rain_mm / drain_mm
    rows = []
    stream_phs = [pr["stream_ph"]["low"], 7.0, pr["stream_ph"]["high"]]
    stream_alks = [pr["stream_alk_meq_l"]["low"], pr["stream_alk_meq_l"]["high"]]
    for name, dalk in drainage_cases(cfg):
        for sph in stream_phs:
            for salk in stream_alks:
                m = river_mixing(dalk, sph, salk, conc, no3_mmol, ip=ip)
                m["case_name"], m["dalk_meq_l"], m["stream_ph"], m["stream_alk"] = name, dalk, sph, salk
                rows.append(m)
    mix = pd.concat(rows, ignore_index=True)
    mix.to_csv(OUT / "model3_river_mixing.csv", index=False)
    n = 2000 if QUICK else cfg["meta"]["n_mc"]
    mc = ocean_mc(cfg, n, rng)
    mc_future = ocean_mc(cfg, 2000, np.random.default_rng(cfg["meta"]["seed"] + 33), pco2_shift=70.0)
    eta_river = mix[mix.f > 0].groupby("case_name", sort=False).eta_river.min()
    # eta_River for Model 4: the Model 2 cases give 1.0 unless calcite saturates; take the worst Model 2 case
    m2_cases = [c for c in eta_river.index if "Model 2" in c]
    eta_r = float(min(1.0, eta_river[m2_cases].min())) if m2_cases else 1.0
    mc["eta_river"] = eta_r
    mc["eta_total"] = mc.eta_ocean * mc.eta_river
    mc.to_csv(OUT / "model3_eta_samples.csv", index=False)
    figures(mix, mc)
    q = lambda s: [round(float(x), 3) for x in np.percentile(s, [5, 30, 50, 95])]
    res = {
        "eta_ocean_p5_p30_p50_p95": q(mc.eta_ocean),
        "eta_ocean_unweighted_p50": round(float(mc.eta_ocean_unweighted.median()), 3),
        "eta_ocean_warmest_month_p50": round(float(mc.eta_ocean_warmest.median()), 3),
        "eta_ocean_pco2_plus70_p50": round(float(mc_future.eta_ocean.median()), 3),
        "omega_aragonite_p50": round(float(mc.omega_aragonite.median()), 2),
        "eta_river_by_case": {k: round(float(v), 4) for k, v in eta_river.items()},
        "eta_river_used": round(eta_r, 4),
        "max_si_calcite_mix_model2_cases": round(float(mix[mix.case_name.isin(m2_cases)].si_calcite_mix.max()), 2) if m2_cases else None,
        "max_si_calcite_mix_upper_bound": round(float(mix[~mix.case_name.isin(m2_cases)].si_calcite_mix.max()), 2),
        "drainage_alk_meq_l": {name: round(d, 3) for name, d in drainage_cases(cfg)},
        "eta_total_p5_p30_p50_p95": q(mc.eta_total),
    }
    update_results("model3", res, replace=True)
    print("Model 3 done:", res)


if __name__ == "__main__":
    main()
