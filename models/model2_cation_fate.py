"""Model 2: fate of rock-derived base cations in a 0-60 cm Andosol column (PHREEQC, 1D transport).

Column: six 10 cm cells. Cells 1-2 (0-20 cm, Ap) carry exchanger X; cells 3-6 (20-60 cm, Bw)
carry exchanger Y. Variable charge is represented by H+ competing for a fixed number of exchange
sites (HX, HY): as the rock raises pH, base cations displace H+ and the base saturation rises.
H+ on the exchanger stands for exchangeable H and Al and for the protons of pH-dependent charge
(A31). The H+ log K of each layer is fitted so that the layer's base saturation is in equilibrium
with pore water at the in-situ pH implied by the lab pH and the scenario soil pCO2. Each cell is
open to soil CO2. Rock dissolves in the top cell (pasture, surface applied) or in cells 1-2
(arable, mixed in) at a first-order rate that slows as pH rises (order n in H+ activity).
Leached fertiliser nitrate enters as HNO3. Rain is sea salt concentrated by evapotranspiration.

Every scenario is run twice, with and without rock. Treated minus control gives the terms of
protocol Equation 4 for the 0-60 cm NFZ: cations released (Weathering), cations held on exchange
sites (NetSorption), alkalinity exported below 60 cm, topsoil pH for Method B, and the anion
fluxes that Method A would see.

Outputs: a scenario grid (land use x pCO2 x N x rate), a Latin hypercube of paired runs over the
priors that Model 4 uses as an emulator, lime and low-rainfall comparisons, validation checks.

NDA (D11): the rock's Ca:Mg:Na:K ratios come from the private overlay at run time; tracked
outputs are sums over cations only. PLANNING MODEL ONLY: no field data exist.
"""
from __future__ import annotations

import os
import time
from itertools import product

import numpy as np
import pandas as pd
from phreeqpython import PhreeqPython

from carbonate import insitu_ph_from_lab, lab_ph_from_insitu, method_b_factor
from common import (OUT, load_config, load_private_feedstock, savefig, style, update_results,
                    LINESTYLES, MARKERS)

QUICK = os.environ.get("ERW_QUICK") == "1"
YEAR = 365.25 * 86400.0
NCELL, DZ = 6, 0.10
TOP_CELLS, SUB_CELLS = (1, 2), (3, 4, 5, 6)
RAIN_MMOL = dict(Na=0.20, Cl=0.233, Mg=0.0226, Ca=0.0044, K=0.0043, S6=0.012)   # sea-salt ratios (A31)
TOP_RATIO = dict(Ca=5.1, Mg=2.4, K=0.25, Na=1.2)     # Ap exchangeable bases, andosol_parameters.csv (Madruga et al. 2015)
SUB_RATIO = dict(Ca=0.48, Mg=0.30, K=0.15, Na=0.30)  # Bw: Ca from the brief (0.4-0.56); others assumed (A31)
AET_MM, RUNOFF = 581.0, 0.12                          # central water balance terms (andosol_parameters.csv)
N_YEARS = 30
EMU_INPUTS = ["cec7", "bs", "ph_lab", "rho_b", "theta", "drain_mm", "k_per_yr", "ph_order", "n_leach_frac",
              "n_kg_ha", "rate_t_ha", "sub_sb", "sub_slope"]
EMU_LOG = {"k_per_yr", "rate_t_ha", "sub_slope"}
EMU_OUTPUTS = ["release_frac", "sorb_share", "export_share", "dph_top", "dph_ctrl", "nfz_share", "nfz_hco3_share",
               "export_hco3_share"]
EXP_FLOOR = 1e-3        # log-space offset for the export-share emulator
EXP_SMOOTH = 0.1        # its smoothing (5-fold CV on the 300-run hypercube, D14)
NFZ_FLOOR = 1e-4        # log-space offset for the emulator of the share past 20 cm (heavy-tailed like the export share)
NFZ_SMOOTH = 0.01       # its smoothing: on held-out runs the log-space form is unbiased at the median and low in the upper
                        # tail, where the linear form doubled the median (REVIEW.md, fix of C1)
# heavy-tailed shares interpolated in log space: output -> (offset, smoothing). The bicarbonate parts use the
# settings of the flux they are part of.
LOG_OUT = {"export_share": (EXP_FLOOR, EXP_SMOOTH), "nfz_share": (NFZ_FLOOR, NFZ_SMOOTH),
           "nfz_hco3_share": (NFZ_FLOOR, NFZ_SMOOTH), "export_hco3_share": (NFZ_FLOOR, EXP_SMOOTH)}

_PP = None
# PHREEQC keeps reactants (KINETICS, REACTION, saved solutions) between runs in one instance:
# every run starts by deleting them, so a control run never inherits the treated run's rock.
RESET = """DELETE
  -all
END
"""


def _ip():
    global _PP
    if _PP is None:
        _PP = PhreeqPython()
    return _PP.ip


def _mode(pr, k):
    q = pr[k]
    if q.get("dist") == "fixed":
        return float(q["value"])
    if "mode" in q:
        return float(q["mode"])
    if q.get("dist") == "loguniform":
        return float(np.sqrt(q["low"] * q["high"]))
    return float((q["low"] + q["high"]) / 2)


def central_params(cfg):
    pr = cfg["priors"]
    m = lambda k: _mode(pr, k)
    rain = m("rainfall_mm")
    return dict(
        years=N_YEARS, theta=m("theta_fc"), temp_c=m("soil_temp_c"), pco2_ppm=4000,
        rain_mm=rain, drain_mm=rain - m("aet_mm") - m("runoff_frac") * rain,
        top=dict(cec7=m("cec7_cmolc_kg"), bs=m("base_saturation"), ph_lab=m("soil_ph_lab"), rho_b=m("bulk_density_g_cm3")),
        sub=dict(sb=m("sub_sum_bases_cmolc_kg"), slope=m("sub_cec_ph_slope"), ph_lab=m("sub_ph_lab"), rho_b=m("sub_bulk_density")),
        rate_t_ha=40.0, k_per_yr=m("diss_rate_per_yr"), ph_order=m("diss_ph_order"),
        land_use="pasture", n_kg_ha=50.0, n_leach_frac=m("n_leach_frac"), lime_t_ha=0.0,
    )


def rock_moles_per_kg():
    """Moles of CaO, MgO, Na2O, K2O, SiO2 per kg of rock (private, never written to tracked files)."""
    ox = load_private_feedstock()["oxides_wt_pct"]
    mol = dict(CaO=ox["CaO"] * 10 / 56.077, MgO=ox["MgO"] * 10 / 40.304, Na2O=ox["Na2O"] * 10 / 61.979,
               K2O=ox["K2O"] * 10 / 94.196, SiO2=ox["SiO2"] * 10 / 60.08)
    eq = 2 * (mol["CaO"] + mol["MgO"] + mol["Na2O"] + mol["K2O"])
    return mol, eq


def _layer_exchange(layer, kind, theta):
    """Exchanger site totals and composition (mol per kg pore water)."""
    if kind == "top":
        t_cmol = layer["cec7"]
        sb_cmol = layer["bs"] * t_cmol
        ratio = TOP_RATIO
    else:
        sb_cmol = layer["sb"]
        t_cmol = sb_cmol + layer["slope"] * max(7.0 - layer["ph_lab"], 0.2)
        ratio = SUB_RATIO
    f = layer["rho_b"] / theta / 100.0            # cmolc/kg soil -> eq per kg pore water
    tot = sum(ratio.values())
    comp = dict(Ca=sb_cmol * ratio["Ca"] / tot * f / 2, Mg=sb_cmol * ratio["Mg"] / tot * f / 2,
                Na=sb_cmol * ratio["Na"] / tot * f, K=sb_cmol * ratio["K"] / tot * f, H=(t_cmol - sb_cmol) * f)
    return comp, t_cmol, sb_cmol


def acid_capacity_eq_ha(top, sub):
    """H-occupied sites (eq/ha) at the start: what the rock's cations can fill before they leave the NFZ."""
    _, t_top, sb_top = _layer_exchange(top, "top", 1.0)
    _, t_sub, sb_sub = _layer_exchange(sub, "sub", 1.0)
    return ((t_top - sb_top) / 100 * top["rho_b"] * 1000 * 0.2 * 1e4,
            (t_sub - sb_sub) / 100 * sub["rho_b"] * 1000 * 0.4 * 1e4)


def _y_species(logk_h):
    return f"""EXCHANGE_MASTER_SPECIES
  Y Y-
EXCHANGE_SPECIES
  Y- = Y-
  log_k 0.0
  Na+ + Y- = NaY
  log_k 0.0
  -gamma 4.08 0.082
  K+ + Y- = KY
  log_k 0.7
  -gamma 3.5 0.015
  Ca+2 + 2Y- = CaY2
  log_k 0.8
  -gamma 5.0 0.165
  Mg+2 + 2Y- = MgY2
  log_k 0.6
  -gamma 5.5 0.2
  H+ + Y- = HY
  log_k {logk_h:.5f}
  -gamma 9.0 0.0
"""


def _x_h_species(logk_h):
    return f"""EXCHANGE_SPECIES
  H+ + X- = HX
  log_k {logk_h:.5f}
  -gamma 9.0 0.0
"""


def _rain_solution(num, conc, temp):
    r = {k: v * conc for k, v in RAIN_MMOL.items()}
    return f"""SOLUTION {num}
  temp {temp:.2f}
  units mmol/kgw
  pH 5.6
  Na {r['Na']:.5f}; Mg {r['Mg']:.5f}; Ca {r['Ca']:.5f}; K {r['K']:.5f}; S(6) {r['S6']:.5f}
  Cl {r['Cl']:.5f} charge
"""


def _exchange_block(cells, comp, ex):
    c = comp
    return f"""EXCHANGE {cells}
  Ca{ex}2 {c['Ca']:.6e}
  Mg{ex}2 {c['Mg']:.6e}
  Na{ex} {c['Na']:.6e}
  K{ex} {c['K']:.6e}
  H{ex} {c['H']:.6e}
"""


def _topsoil_water(comp_top, lk_top, pco2_ppm, conc, temp, num=1):
    """Rain-derived water equilibrated with the topsoil exchanger and soil CO2, saved as solution
    `num`. It is the inflow and the starting pore water of the column: the no-rock soil is then at a
    steady state, as it is kept in the field by processes the model leaves out (weathering of the
    soil's own minerals, nutrient cycling, farm inputs) (A31)."""
    return (_rain_solution(num, conc, temp) + _exchange_block(str(num), comp_top, "X")
            + f"EQUILIBRIUM_PHASES {num}\n  CO2(g) {np.log10(pco2_ppm * 1e-6):.4f} 100\nSAVE solution {num}\nEND\n")


def equilibrium_water(comp, ex, logk_h, pco2_ppm, conc, temp, top=None):
    """pH and base-cation charge (eq/kgw) of pore water equilibrated with a layer's exchanger and soil
    CO2. The topsoil uses rain-derived water; the subsoil uses water that has passed the topsoil
    (top = (comp_top, lk_top))."""
    ip = _ip()
    punch = """SELECTED_OUTPUT
  -reset false
USER_PUNCH
  -headings pH base
  10 PUNCH -LA("H+"), 2*TOT("Ca") + 2*TOT("Mg") + TOT("Na") + TOT("K")
"""
    lp = np.log10(pco2_ppm * 1e-6)
    if ex == "X":
        s = RESET + _x_h_species(logk_h) + _rain_solution(1, conc, temp) + _exchange_block("1", comp, "X")
        s += f"EQUILIBRIUM_PHASES 1\n  CO2(g) {lp:.4f} 100\n" + punch + "END\n"
    else:
        comp_top, lk_top = top
        s = RESET + _x_h_species(lk_top) + _y_species(logk_h) + _topsoil_water(comp_top, lk_top, pco2_ppm, conc, temp)
        s += "USE solution 1\n" + _exchange_block("2", comp, "Y") + f"EQUILIBRIUM_PHASES 2\n  CO2(g) {lp:.4f} 100\n" + punch + "END\n"
    ip.run_string(s)
    row = ip.get_selected_output_array()[-1]
    return float(row[0]), float(row[1])


def equilibrium_ph(comp, ex, logk_h, pco2_ppm, conc, temp, top=None):
    return equilibrium_water(comp, ex, logk_h, pco2_ppm, conc, temp, top)[0]


def fit_logk_h(comp, ex, target_ph, pco2_ppm, conc, temp, lo=-2.0, hi=10.0, top=None):
    """Bisection on the H+ exchange log K so that pore water in equilibrium with the layer's
    exchanger and soil CO2 has the target in-situ pH."""
    ph_for = lambda lk: equilibrium_ph(comp, ex, lk, pco2_ppm, conc, temp, top)
    for _ in range(40):
        mid = (lo + hi) / 2
        if ph_for(mid) < target_ph:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-4:
            break
    return (lo + hi) / 2


def build_input(p, rock_on=True):
    theta, temp, pco2 = p["theta"], p["temp_c"], p["pco2_ppm"]
    q = p["drain_mm"] / 1000.0
    dt = theta * DZ / q * YEAR
    shifts = int(round(p["years"] * YEAR / dt))
    conc = p["rain_mm"] / max(p["drain_mm"], 50.0)
    comp_top, _, _ = _layer_exchange(p["top"], "top", theta)
    comp_sub, _, _ = _layer_exchange(p["sub"], "sub", theta)
    ph_top = float(insitu_ph_from_lab(p["top"]["ph_lab"], pco2))
    ph_sub = float(insitu_ph_from_lab(p["sub"]["ph_lab"], pco2))
    lk_top = fit_logk_h(comp_top, "X", ph_top, pco2, conc, temp)
    lk_sub = fit_logk_h(comp_sub, "Y", ph_sub, pco2, conc, temp, top=(comp_top, lk_top))
    _, inflow_base = equilibrium_water(comp_top, "X", lk_top, pco2, conc, temp)
    kgw_m2 = theta * DZ * 1000.0
    mol, eq_kg = rock_moles_per_kg()
    rock_cells = (1,) if p["land_use"] == "pasture" else (1, 2)
    m0 = p["rate_t_ha"] * 1000.0 / 1e4 / kgw_m2 / len(rock_cells) if rock_on else 0.0   # kg rock per kg pore water
    n_mol = p["n_kg_ha"] * 1000.0 / 14.007 * p["n_leach_frac"] / 1e4 / kgw_m2 * dt / YEAR   # per kgw per shift
    lime_mol = p["lime_t_ha"] * 1e6 / 100.09 / 1e4 / kgw_m2
    s = RESET + _x_h_species(lk_top) + _y_species(lk_sub)
    s += """RATES
Rock
-start
10 ph = -LA("H+")
20 rate = PARM(1) * M * 10^(-PARM(2) * (ph - PARM(3)))
30 SAVE rate * TIME
-end
"""
    s += _topsoil_water(comp_top, lk_top, pco2, conc, temp, num=0)
    s += "COPY solution 0 1-6\nEND\n"
    s += _exchange_block("1-2", comp_top, "X") + _exchange_block("3-6", comp_sub, "Y")
    lp = np.log10(pco2 * 1e-6)
    s += f"""EQUILIBRIUM_PHASES 1
  CO2(g) {lp:.4f} 100
  Calcite 0 {lime_mol:.6e}
EQUILIBRIUM_PHASES 2-6
  CO2(g) {lp:.4f} 100
"""
    if m0 > 0:
        for c in rock_cells:
            s += f"""KINETICS {c}
Rock
  -formula CaO {mol['CaO']:.6f} MgO {mol['MgO']:.6f} Na2O {mol['Na2O']:.6f} K2O {mol['K2O']:.6f} SiO2 {mol['SiO2']:.6f}
  -m0 {m0:.6e}
  -parms {p['k_per_yr'] / YEAR:.6e} {p['ph_order']:.4f} {ph_top:.4f}
"""
    if n_mol > 0:
        s += f"""REACTION 1
  HNO3 1
  {n_mol:.6e} moles
"""
    s += f"""END
TRANSPORT
  -cells {NCELL}
  -lengths {DZ}
  -shifts {shifts}
  -time_step {dt:.6e}
  -initial_time 0
  -flow_direction forward
  -boundary_conditions flux flux
  -dispersivities {DZ / 5}
  -correct_disp true
  -diffusion_coefficient 0
  -punch_cells 1-{NCELL}
  -punch_frequency 1
  -print_frequency 1000000
SELECTED_OUTPUT
  -reset false
USER_PUNCH
  -headings cell t pH alk base_sol base_ex h_ex rock si_cal no3 cl so4 cal hco3
  10 bs = 2*TOT("Ca") + 2*TOT("Mg") + TOT("Na") + TOT("K")
  20 bx = 2*MOL("CaX2") + 2*MOL("MgX2") + MOL("NaX") + MOL("KX") + 2*MOL("CaY2") + 2*MOL("MgY2") + MOL("NaY") + MOL("KY")
  30 hx = MOL("HX") + MOL("HY")
  40 PUNCH CELL_NO, TOTAL_TIME / {YEAR}, -LA("H+"), ALK, bs, bx, hx, KIN("Rock"), SI("Calcite"), TOT("N(5)"), TOT("Cl"), TOT("S(6)"), EQUI("Calcite"), MOL("HCO3-") + 2*MOL("CO3-2")
END
"""
    meta = dict(dt=dt, shifts=shifts, kgw_m2=kgw_m2, m0=m0, eq_kg=eq_kg, rock_cells=rock_cells, conc=conc, lime_mol=lime_mol,
                lk_top=lk_top, lk_sub=lk_sub, ph_top0=ph_top, ph_sub0=ph_sub, rain_base_eq=inflow_base)
    return s, meta


def run_column(p, rock_on=True):
    s, meta = build_input(p, rock_on)
    ip = _ip()
    ip.run_string(s)
    arr = ip.get_selected_output_array()
    if len(arr) < 2:
        raise RuntimeError("PHREEQC returned no output: " + str(ip.get_error_string())[:500])
    df = pd.DataFrame(arr[1:], columns=arr[0])
    df = df[df["t"] > 0].copy()
    df["cell"] = df["cell"].astype(int)
    df["shift"] = df.groupby("cell").cumcount() + 1
    if df["shift"].max() < meta["shifts"]:
        raise RuntimeError(f"PHREEQC stopped after {df['shift'].max()} of {meta['shifts']} shifts")
    return df, meta


def annual_summary(df, meta, p):
    """Annual ledger (eq/ha) for one run: release, storage by layer, exports below 60 cm."""
    to_ha = meta["kgw_m2"] * 1e4
    bottom = df[df.cell == NCELL].sort_values("shift")
    cum = lambda col: np.cumsum(bottom[col].values) * to_ha
    cum_alk, cum_base, cum_no3 = cum("alk"), cum("base_sol"), cum("no3")
    cum_anion = np.cumsum(bottom.cl.values + 2 * bottom.so4.values + bottom.no3.values) * to_ha
    t_bottom = bottom.t.values
    top_out = df[df.cell == TOP_CELLS[-1]].sort_values("shift")   # water leaving 20 cm, the recommended near-field zone
    cum20 = lambda col: np.cumsum(top_out[col].values) * to_ha
    cum_base20, cum_alk20, cum_hco320, cum_hco3 = cum20("base_sol"), cum20("alk"), cum20("hco3"), cum("hco3")
    rows = []
    for y in range(1, p["years"] + 1):
        k = int(np.searchsorted(t_bottom, y + 1e-9) - 1)
        if k < 0:
            continue
        sh = bottom["shift"].values[k]
        snap = df[df["shift"] == sh].set_index("cell")
        rel = sum((meta["m0"] - snap.loc[c, "rock"]) * meta["eq_kg"] for c in meta["rock_cells"]) * to_ha if meta["m0"] > 0 else 0.0
        lime = 2.0 * (meta.get("lime_mol", 0.0) - snap.loc[1, "cal"]) * to_ha if meta.get("lime_mol", 0.0) > 0 else 0.0
        top, sub = list(TOP_CELLS), list(SUB_CELLS)
        bx_top = snap.loc[top, "base_ex"].sum()
        rows.append(dict(
            year=y, release=rel, lime_diss=lime, ex_top=bx_top * to_ha, ex_sub=snap.loc[sub, "base_ex"].sum() * to_ha,
            sol=snap.base_sol.sum() * to_ha, h_ex=snap.h_ex.sum() * to_ha, alk_export=cum_alk[k], base_export=cum_base[k],
            no3_export=cum_no3[k], anion_export=cum_anion[k], rain_in=meta["rain_base_eq"] * sh * to_ha,
            base_flux20=cum_base20[k], alk_flux20=cum_alk20[k], hco3_flux20=cum_hco320[k], hco3_export=cum_hco3[k],
            sol_sub=snap.loc[sub, "base_sol"].sum() * to_ha,
            ph_top=float(snap.loc[top, "pH"].mean()), ph_sub=float(snap.loc[sub, "pH"].mean()),
            bs_top=bx_top / (bx_top + snap.loc[top, "h_ex"].sum()), si_cal_max=float(snap.si_cal.max()),
            **{f"ph_c{c}": float(snap.loc[c, "pH"]) for c in range(1, NCELL + 1)},
            **{f"bs_c{c}": float(snap.loc[c, "base_ex"] / (snap.loc[c, "base_ex"] + snap.loc[c, "h_ex"])) for c in range(1, NCELL + 1)}))
    return pd.DataFrame(rows)


def initial_storage(meta, p):
    """Base cations (eq/ha) on the exchangers plus in the initial pore water (rain composition)."""
    comp_top, _, _ = _layer_exchange(p["top"], "top", p["theta"])
    comp_sub, _, _ = _layer_exchange(p["sub"], "sub", p["theta"])
    to_ha = meta["kgw_m2"] * 1e4
    b = lambda c: 2 * c["Ca"] + 2 * c["Mg"] + c["Na"] + c["K"]
    return (b(comp_top) * len(TOP_CELLS) + b(comp_sub) * len(SUB_CELLS) + meta["rain_base_eq"] * NCELL) * to_ha


def control_key(p):
    """Everything the no-rock column depends on (rock rate, kinetics and land use do not matter)."""
    return (p["theta"], p["temp_c"], p["pco2_ppm"], p["rain_mm"], p["drain_mm"], p["n_kg_ha"], p["n_leach_frac"],
            p["lime_t_ha"], p["years"], tuple(sorted(p["top"].items())), tuple(sorted(p["sub"].items())))


_CONTROL_CACHE: dict = {}


def method_b_series(ph_insitu, ph0, pco2):
    """Method B factor per annual reporting period (D13): factor at the start and end pH of each
    year, then averaged. In-situ version uses pore-water pH at the scenario pCO2; lab version uses
    the slurry pH that the same soil would show in the lab (alkalinity conserved)."""
    ins = np.asarray(ph_insitu, dtype=float)
    ins_prev = np.concatenate([[ph0], ins[:-1]])
    lab, lab_prev = lab_ph_from_insitu(ins, pco2), lab_ph_from_insitu(ins_prev, pco2)
    f_insitu = (method_b_factor(ins_prev, pco2) + method_b_factor(ins, pco2)) / 2
    f_lab = (method_b_factor(lab_prev, pco2) + method_b_factor(lab, pco2)) / 2
    return lab, f_insitu, f_lab


def paired_run(p):
    """Treated and control columns; returns the treated-minus-control ledger per year."""
    dft, mt = run_column(p, rock_on=True)
    key = control_key(p)
    if key not in _CONTROL_CACHE:
        dfc, mc = run_column(p, rock_on=False)
        _CONTROL_CACHE[key] = annual_summary(dfc, mc, p)
    at, ac = annual_summary(dft, mt, p), _CONTROL_CACHE[key]
    d = pd.DataFrame({"year": at.year})
    d["release"] = at.release
    d["release_frac"] = at.release / max(p["rate_t_ha"] * 1000.0 * mt["eq_kg"], 1e-9)
    d["net_sorption"] = (at.ex_top + at.ex_sub) - (ac.ex_top + ac.ex_sub)
    d["net_sorption_top"] = at.ex_top - ac.ex_top
    d["net_sorption_sub"] = at.ex_sub - ac.ex_sub
    d["d_solution"] = at.sol - ac.sol
    d["alk_export"] = at.alk_export - ac.alk_export
    d["base_export"] = at.base_export - ac.base_export
    # Across 20 cm (cells 2 to 3), treated minus control. base_flux20, alk_flux20 and hco3_flux20 are the advected amounts;
    # base_past20 is the same charge from the balance of the subsoil (held or dissolved below 20 cm, plus what left
    # 60 cm). The subsoil has no source of base cations, so that balance is exact and also counts dispersive transport.
    d["base_flux20"] = at.base_flux20 - ac.base_flux20
    d["alk_flux20"] = at.alk_flux20 - ac.alk_flux20
    d["hco3_flux20"] = at.hco3_flux20 - ac.hco3_flux20
    d["hco3_export"] = at.hco3_export - ac.hco3_export
    d["base_past20"] = d.net_sorption_sub + (at.sol_sub - ac.sol_sub) + d.base_export
    d["no3_export_t"], d["anion_export_t"], d["anion_export_c"] = at.no3_export, at.anion_export, ac.anion_export
    d["ph_top0"] = mt["ph_top0"]
    d["ph_top_t"], d["ph_top_c"] = at.ph_top, ac.ph_top
    d["bs_top_t"], d["bs_top_c"] = at.bs_top, ac.bs_top
    d["si_cal_max"] = at.si_cal_max
    for c in range(1, NCELL + 1):
        d[f"ph_c{c}"], d[f"bs_c{c}"] = at[f"ph_c{c}"], at[f"bs_c{c}"]
        d[f"ph_ctrl_c{c}"], d[f"bs_ctrl_c{c}"] = ac[f"ph_c{c}"], ac[f"bs_c{c}"]
    lab, fi, fl = method_b_series(at.ph_top.values, mt["ph_top0"], p["pco2_ppm"])
    d["lab_ph_t"], d["method_b_insitu"], d["method_b_lab"] = lab, fi, fl
    init = initial_storage(mt, p)       # cation mass balance of the treated column (conservation check)
    d["lime_diss_t"] = at.lime_diss
    d["d_lime"] = at.lime_diss - ac.lime_diss   # lime (or biochar ash) dissolved in treated minus control: the rock slows it
    d["mass_balance_err"] = (at.ex_top + at.ex_sub + at.sol - init) - (at.release + at.lime_diss + at.rain_in - at.base_export)
    d["mass_balance_rel"] = d.mass_balance_err / np.maximum(at.release + at.lime_diss + at.rain_in, 1.0)
    d["lk_top"], d["lk_sub"] = mt["lk_top"], mt["lk_sub"]
    return d


def with_shares(d):
    rel = d.release.where(d.release > 1e-6)
    return d.assign(sorb_share=d.net_sorption / rel, export_share=d.alk_export / rel, solution_share=d.d_solution / rel,
                    nfz_share=d.base_past20 / rel, nfz_flux_share=d.base_flux20 / rel, nfz_alk_share=d.alk_flux20 / rel,
                    nfz_hco3_share=d.hco3_flux20 / rel, export_hco3_share=d.hco3_export / rel,
                    dph_top=d.ph_top_t - d.ph_top0, dph_ctrl=d.ph_top_c - d.ph_top0)


def scenario_grid(cfg):
    base = central_params(cfg)
    land, pco2s, ns, rates = ["pasture", "arable"], cfg["scenarios"]["pco2_ppm"], cfg["scenarios"]["n_kg_ha_yr"], [1, 40, 100]
    if QUICK:
        land, pco2s, ns = ["pasture"], [4000], [50]
    ledgers = []
    for lu, pc, n, r in product(land, pco2s, ns, rates):
        p = {**base, "land_use": lu, "pco2_ppm": pc, "n_kg_ha": n, "rate_t_ha": r, "top": dict(base["top"]), "sub": dict(base["sub"])}
        d = with_shares(paired_run(p))
        d["land_use"], d["pco2_ppm"], d["n_kg_ha"], d["rate_t_ha"] = lu, pc, n, r
        ledgers.append(d)
    grid = pd.concat(ledgers, ignore_index=True)
    # lime comparison: 2 t/ha CaCO3 in year 0, no rock, against the same control
    p = {**base, "rate_t_ha": 0.0, "lime_t_ha": 2.0}
    dfl, ml = run_column(p, rock_on=False)
    dfc, mc = run_column({**p, "lime_t_ha": 0.0}, rock_on=False)
    al, ac = annual_summary(dfl, ml, p), annual_summary(dfc, mc, p)
    lime = pd.DataFrame(dict(year=al.year, ph_top_lime=al.ph_top, ph_top_ctrl=ac.ph_top, bs_top_lime=al.bs_top, bs_top_ctrl=ac.bs_top,
                             net_sorption=(al.ex_top + al.ex_sub) - (ac.ex_top + ac.ex_sub), alk_export=al.alk_export - ac.alk_export))
    # local-note rainfall (D9): 1,250 mm instead of the station regression
    rain_low = 1250.0
    p = {**base, "rain_mm": rain_low, "drain_mm": rain_low - AET_MM - RUNOFF * rain_low}
    low = with_shares(paired_run(p))
    low["case"] = f"local-note rainfall {rain_low:,.0f} mm"
    return grid, lime, low


DESIGN_RATE_RUNS = {100.0: 200, 40.0: 120, 1.0: 40}     # extra training runs at the three design rates (D20)
DESIGN_RATE_RUNS_QUICK = {100.0: 8, 40.0: 4, 1.0: 4}
DESIGN_N_LEVELS = [50.0, 50.0, 0.0, 150.0]               # fertiliser levels of the design-rate runs, in rotation
DESIGN_RUN0 = 1000                                        # run numbers of the design-rate runs start here


def lhs_design(cfg, n, seed=11, fixed_rate=None, run0=0):
    """Latin hypercube over the soil, water, nitrogen and rock priors (pasture, 4,000 ppm): paired
    PHREEQC runs that Model 4 interpolates as an emulator. With fixed_rate the application rate is held at
    that value, fertiliser nitrogen takes the three levels of the brief in rotation (half of the runs at
    50 kg N/ha) and the other eleven inputs are sampled as before; run numbers start at run0."""
    from scipy.stats import qmc
    pr = cfg["priors"]
    bounds = {
        "cec7": (pr["cec7_cmolc_kg"]["low"], pr["cec7_cmolc_kg"]["high"]),
        "bs": (pr["base_saturation"]["low"], pr["base_saturation"]["high"]),
        "ph_lab": (pr["soil_ph_lab"]["low"], pr["soil_ph_lab"]["high"]),
        "rho_b": (pr["bulk_density_g_cm3"]["low"], pr["bulk_density_g_cm3"]["high"]),
        "theta": (pr["theta_fc"]["low"], pr["theta_fc"]["high"]),
        "drain_mm": (390.0, 1940.0),
        "k_per_yr": (pr["diss_rate_per_yr"]["low"], pr["diss_rate_per_yr"]["high"]),
        "ph_order": (pr["diss_ph_order"]["low"], pr["diss_ph_order"]["high"]),
        "n_leach_frac": (pr["n_leach_frac"]["low"], pr["n_leach_frac"]["high"]),
        "n_kg_ha": (0.0, 150.0),
        "rate_t_ha": (1.0, 100.0),
        "sub_sb": (pr["sub_sum_bases_cmolc_kg"]["low"], pr["sub_sum_bases_cmolc_kg"]["high"]),
        "sub_slope": (pr["sub_cec_ph_slope"]["low"], pr["sub_cec_ph_slope"]["high"]),
    }
    base = central_params(cfg)
    u = qmc.LatinHypercube(d=len(EMU_INPUTS), seed=seed).random(n)
    rows, failed = [], 0
    for i in range(n):
        v = {}
        for j, name in enumerate(EMU_INPUTS):
            lo, hi = bounds[name]
            v[name] = float(np.exp(np.log(lo) + u[i, j] * (np.log(hi) - np.log(lo)))) if name in EMU_LOG else float(lo + u[i, j] * (hi - lo))
        if fixed_rate is not None:          # the Monte Carlo is evaluated at these rates and fertiliser levels only
            v["rate_t_ha"] = float(fixed_rate)
            v["n_kg_ha"] = DESIGN_N_LEVELS[i % len(DESIGN_N_LEVELS)]
        p = {**base, "theta": v["theta"], "drain_mm": v["drain_mm"], "rain_mm": (v["drain_mm"] + AET_MM) / (1 - RUNOFF),
             "k_per_yr": v["k_per_yr"], "ph_order": v["ph_order"], "n_leach_frac": v["n_leach_frac"], "n_kg_ha": v["n_kg_ha"],
             "rate_t_ha": v["rate_t_ha"],
             "top": dict(cec7=v["cec7"], bs=v["bs"], ph_lab=v["ph_lab"], rho_b=v["rho_b"]),
             "sub": dict(sb=v["sub_sb"], slope=v["sub_slope"], ph_lab=base["sub"]["ph_lab"], rho_b=base["sub"]["rho_b"])}
        try:
            d = with_shares(paired_run(p))
        except Exception as e:  # noqa: BLE001  a failed corner of the hypercube is logged, not fatal
            failed += 1
            print(f"  LHS run {run0 + i} failed: {str(e)[:120]}")
            continue
        cap_top, cap_sub = acid_capacity_eq_ha(p["top"], p["sub"])
        for _, r in d.iterrows():
            rows.append(dict(run=run0 + i, **v, cap_top=cap_top, cap_sub=cap_sub, year=int(r.year), release=r.release,
                             release_frac=r.release_frac, net_sorption=r.net_sorption, alk_export=r.alk_export,
                             sorb_share=r.sorb_share, export_share=r.export_share, dph_top=r.dph_top, dph_ctrl=r.dph_ctrl,
                             ph_top0=r.ph_top0, method_b_insitu=r.method_b_insitu, method_b_lab=r.method_b_lab,
                             mass_balance_rel=r.mass_balance_rel, nfz_share=r.nfz_share, nfz_flux_share=r.nfz_flux_share,
                             nfz_alk_share=r.nfz_alk_share, nfz_hco3_share=r.nfz_hco3_share,
                             export_hco3_share=r.export_hco3_share))
    return pd.DataFrame(rows), failed


def design_rate_runs(cfg, n_by_rate=None, seed=12):
    """Extra paired runs at the design rates of the brief (1, 40 and 100 t/ha) and its fertiliser levels (0, 50
    and 150 kg N/ha), the other eleven inputs on a Latin hypercube. The Monte Carlo evaluates the emulator only at these rates, 100 t/ha is the edge of the
    300-run hypercube (about one run in nine lies above 60 t/ha), and the share of charge past 20 cm rises
    steeply there: trained on the hypercube alone the emulator gave about half the direct value at the central
    case for 100 t/ha, year 30 (REVIEW.md, fix log for C1; D20)."""
    n_by_rate = n_by_rate or (DESIGN_RATE_RUNS_QUICK if QUICK else DESIGN_RATE_RUNS)
    parts, failed, run0 = [], 0, DESIGN_RUN0
    for k, (rate, n) in enumerate(n_by_rate.items()):
        d, f = lhs_design(cfg, n, seed=seed + k, fixed_rate=rate, run0=run0)
        parts.append(d); failed += f; run0 += 1000
    return pd.concat(parts, ignore_index=True), failed


def training_runs():
    """Everything the emulator is trained on: the 300-run hypercube and, when present, the design-rate runs."""
    lhs = pd.read_csv(OUT / "model2_lhs_runs.csv")
    extra = OUT / "model2_design_rate_runs.csv"
    return pd.concat([lhs, pd.read_csv(extra)], ignore_index=True) if extra.exists() else lhs


# ---------------------------------------------------------------------------------------
# Emulator for Model 4: radial-basis interpolation of the 30-year trajectories over the LHS
# ---------------------------------------------------------------------------------------
def _emu_x(df_inputs, lhs_bounds):
    cols = []
    for name in EMU_INPUTS:
        x = np.asarray(df_inputs[name], dtype=float)
        lo, hi = lhs_bounds[name]
        if name in EMU_LOG:
            x, lo, hi = np.log(x), np.log(lo), np.log(hi)
        cols.append((x - lo) / (hi - lo))
    return np.column_stack(cols)


def _emu_y(lhs):
    wide = []
    for out in EMU_OUTPUTS:
        w = lhs.pivot(index="run", columns="year", values=out).sort_index()
        wide.append(w.values)
    return np.hstack(wide)


class Emulator:
    """Interpolates the PHREEQC trajectories (years 1-30) of release fraction, sorbed share, topsoil pH change,
    and the shares of released charge that have crossed 20 cm and 60 cm (all of it, and the part carried as
    bicarbonate) from the 13 emulator inputs."""

    def __init__(self, lhs, smoothing=1e-3):
        from scipy.interpolate import RBFInterpolator
        runs = lhs.groupby("run").first().sort_index()
        self.bounds = {n: (float(runs[n].min()), float(runs[n].max())) for n in EMU_INPUTS}
        self.x = _emu_x(runs, self.bounds)
        self.y = _emu_y(lhs)
        self.ny = N_YEARS
        self.rbf = RBFInterpolator(self.x, self.y, kernel="thin_plate_spline", smoothing=smoothing, degree=1)
        # the shares that cross a depth are tiny and heavy-tailed: interpolate them in log space, which removes most
        # of the median bias of the clipped prediction on held-out runs (emulator_cv; DECISIONS D14, D20)
        self.rbf_log = {}
        for o, (floor, sm) in LOG_OUT.items():
            j = EMU_OUTPUTS.index(o)
            yl = np.log10(np.clip(self.y[:, j * N_YEARS:(j + 1) * N_YEARS], 0.0, None) + floor)
            self.rbf_log[o] = RBFInterpolator(self.x, yl, kernel="thin_plate_spline", smoothing=sm, degree=1)

    def log_from_x(self, o, x):
        return np.clip(10.0 ** self.rbf_log[o](x) - LOG_OUT[o][0], 0.0, 1.0)

    def export_from_x(self, x):
        return self.log_from_x("export_share", x)

    def predict_x(self, xx) -> dict:
        yy = self.rbf(xx)
        out = {name: yy[:, j * self.ny:(j + 1) * self.ny] for j, name in enumerate(EMU_OUTPUTS)}
        out["release_frac"] = np.clip(out["release_frac"], 0.0, 1.0)
        out["sorb_share"] = np.clip(out["sorb_share"], 0.0, 1.0)
        for o in LOG_OUT:
            out[o] = self.log_from_x(o, xx)
        # nfz_share is a cation charge and export_share an alkalinity: no order is forced between them, because the
        # alkalinity past 60 cm also holds the acid that the control column exports and the rock column does not (D22)
        out["nfz_hco3_share"] = np.minimum(out["nfz_hco3_share"], out["nfz_share"])            # a part of the flux
        out["export_hco3_share"] = np.minimum(out["export_hco3_share"], out["export_share"])
        return out

    def predict(self, inputs: dict) -> dict:
        n = len(np.atleast_1d(inputs[EMU_INPUTS[0]]))
        df = {k: np.clip(np.broadcast_to(np.asarray(inputs[k], dtype=float), (n,)), *self.bounds[k]) for k in EMU_INPUTS}
        return self.predict_x(_emu_x(df, self.bounds))


def load_emulator(smoothing=None):
    lhs = training_runs()
    if smoothing is None:
        cv = OUT / "model2_emulator_cv.csv"
        smoothing = float(pd.read_csv(cv).query("chosen == 1").smoothing.iloc[0]) if cv.exists() else 1e-3
    return Emulator(lhs, smoothing=smoothing)


def emulator_cv(lhs, folds=5, seed=3):
    """K-fold cross-validation of the emulator; picks the smoothing with the lowest error."""
    from scipy.interpolate import RBFInterpolator
    runs = np.array(sorted(lhs.run.unique()))
    rng = np.random.default_rng(seed)
    fold_of = dict(zip(runs, rng.permutation(np.arange(len(runs)) % folds)))
    out = []
    preds = {}
    for sm in [1e-4, 1e-3, 1e-2, 1e-1]:
        err = {o: [] for o in EMU_OUTPUTS}
        pred_rows = []
        for f in range(folds):
            tr = lhs[lhs.run.map(fold_of) != f]
            te = lhs[lhs.run.map(fold_of) == f]
            if tr.run.nunique() < len(EMU_INPUTS) + 2 or te.empty:
                continue
            e = Emulator(tr, smoothing=sm)
            te_runs = te.groupby("run").first().sort_index()
            xx = _emu_x({k: np.clip(te_runs[k].values, *e.bounds[k]) for k in EMU_INPUTS}, e.bounds)
            pred = e.predict_x(xx)                                                # exactly what predict() returns
            yhat = np.hstack([pred[o] for o in EMU_OUTPUTS])
            ytrue = _emu_y(te)
            for j, o in enumerate(EMU_OUTPUTS):
                err[o].append((yhat[:, j * N_YEARS:(j + 1) * N_YEARS] - ytrue[:, j * N_YEARS:(j + 1) * N_YEARS]))
            pred_rows.append((ytrue, yhat, te_runs.rate_t_ha.values))
        rec = dict(smoothing=sm)
        if pred_rows:       # skill of the log-space predictions: correlation, bias of mean, median and P90, error factor
            rate_te = np.concatenate([c for _, _, c in pred_rows])
            for o, (floor, _) in LOG_OUT.items():
                jo = EMU_OUTPUTS.index(o)
                yt = np.vstack([a for a, *_ in pred_rows])[:, jo * N_YEARS:(jo + 1) * N_YEARS]
                yp = np.clip(np.vstack([b for _, b, _ in pred_rows])[:, jo * N_YEARS:(jo + 1) * N_YEARS], 0.0, 1.0)
                for y in [10, 30]:
                    a, b = yt[:, y - 1], yp[:, y - 1]
                    rec[f"corr_{o}_y{y}"] = float(np.corrcoef(b, a)[0, 1]) if a.std() > 0 and b.std() > 0 else float("nan")
                    rec[f"mean_{o}_y{y}_true_pred"] = f"{a.mean():.4f}/{b.mean():.4f}"
                    rec[f"median_{o}_y{y}_true_pred"] = f"{np.median(a):.4f}/{np.median(b):.4f}"
                    rec[f"p90_{o}_y{y}_true_pred"] = f"{np.quantile(a, 0.9):.4f}/{np.quantile(b, 0.9):.4f}"
                    rec[f"log10_rmse_{o}_y{y}"] = float(np.sqrt(np.mean((np.log10(np.clip(a, 0, None) + floor) - np.log10(b + floor)) ** 2)))
                for r in DESIGN_RATE_RUNS:                      # held-out runs at exactly this design rate
                    m = np.isclose(rate_te, r)
                    if m.sum() < 5:
                        continue
                    for y in [10, 30]:
                        a, b = yt[m, y - 1], yp[m, y - 1]
                        tag = f"{o}_y{y}_rate{r:g}"
                        rec[f"n_rate{r:g}"] = int(m.sum())
                        rec[f"mean_{tag}_true_pred"] = f"{a.mean():.4f}/{b.mean():.4f}"
                        rec[f"median_{tag}_true_pred"] = f"{np.median(a):.4f}/{np.median(b):.4f}"
                        rec[f"p90_{tag}_true_pred"] = f"{np.quantile(a, 0.9):.4f}/{np.quantile(b, 0.9):.4f}"
                        rec[f"log10_rmse_{tag}"] = float(np.sqrt(np.mean((np.log10(np.clip(a, 0, None) + floor) - np.log10(b + floor)) ** 2)))
            jr = EMU_OUTPUTS.index("release_frac")
            rt = np.vstack([a for a, *_ in pred_rows])[:, jr * N_YEARS:(jr + 1) * N_YEARS]
            rp = np.vstack([b for _, b, _ in pred_rows])[:, jr * N_YEARS:(jr + 1) * N_YEARS]
            for r in DESIGN_RATE_RUNS:
                m = np.isclose(rate_te, r)
                if m.sum() >= 5:
                    rec[f"rmse_release_frac_y30_rate{r:g}"] = float(np.sqrt(np.mean((rp[m, 29] - rt[m, 29]) ** 2)))
        for o in EMU_OUTPUTS:
            if err[o]:
                a = np.vstack(err[o])
                for y in [1, 5, 10, 30]:
                    rec[f"rmse_{o}_y{y}"] = float(np.sqrt(np.mean(a[:, y - 1] ** 2)))
        out.append(rec)
        preds[sm] = pred_rows
    cv = pd.DataFrame(out)
    if "rmse_export_share_y30" in cv:
        best = cv.loc[cv["rmse_export_share_y30"].idxmin(), "smoothing"]
    else:                       # too few runs to cross-validate (quick mode)
        best = 1e-3
    cv["chosen"] = (cv.smoothing == best).astype(int)
    return cv, preds[best]


def _hco3_part(lhs, year, part="nfz_hco3_share", whole="nfz_flux_share"):
    """Share of the treated-minus-control base-cation flux across 20 cm (or of the alkalinity past 60 cm) that
    travels as bicarbonate; runs where the whole is below one part in 10,000 of the release are left out."""
    s = lhs[(lhs.year == year) & (lhs[whole] > 1e-4)]
    r = s[part] / s[whole]
    return [round(float(x), 2) for x in np.nanpercentile(r, [10, 50, 90])]


def _monotone_check(lhs):
    """Do the cumulative treated-minus-control amounts ever fall from one year to the next in the direct runs?"""
    d = lhs.sort_values(["run", "year"])
    rel = d.release.values.reshape(-1, N_YEARS)
    out = {}
    for col, key in (("nfz_share", "past20"), ("export_share", "past60")):
        step = np.diff(d[col].values.reshape(-1, N_YEARS) * rel, axis=1)
        drop = -step.min(axis=1) / np.maximum(rel[:, -1], 1.0)
        out[f"lhs_runs_with_falling_{key}"] = int((drop > 1e-6).sum())
        out[f"lhs_largest_fall_{key}_share_of_release"] = round(float(max(drop.max(), 0.0)), 5)
    return out


# ---------------------------------------------------------------------------------------
def figures(grid, lime, lhs, cv_pred):
    import matplotlib.pyplot as plt
    style()
    g = grid[(grid.land_use == "pasture") & (grid.pco2_ppm == 4000) & (grid.n_kg_ha == 50)]
    fig, axes = plt.subplots(1, 3, figsize=(9.0, 3.0), sharey=True)
    for ax, r in zip(axes, [1, 40, 100]):
        h = g[g.rate_t_ha == r]
        ax.plot(h.year, h.sorb_share, "-", color="black", label="held on exchange sites (NetSorption)")
        ax.plot(h.year, h.export_share, "--", color="black", label="exported below 60 cm as alkalinity")
        ax.plot(h.year, h.solution_share, ":", color="black", label="in pore water")
        ax.set_title(f"{r} t/ha"); ax.set_xlabel("Years after spreading"); ax.axhline(0, color="0.6", lw=0.6)
        ax.set_ylim(-0.05, 1.05)
    axes[0].set_ylabel("Share of cations released so far"); axes[0].legend(loc="center left", fontsize=7)
    fig.suptitle("Model 2 (PHREEQC): where rock-derived cations go, 0-60 cm Andosol, pasture, 4,000 ppm, 50 kg N/ha", fontsize=9)
    savefig(fig, "fig_m2_cation_fate.png")
    # pH and base saturation profiles at selected years (40 t/ha)
    h = g[g.rate_t_ha == 40].set_index("year")
    depth = np.arange(5, 60, 10)
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.4), sharey=True)
    for k, y in enumerate([1, 10, 30]):
        if y in h.index:
            axes[0].plot([h.loc[y, f"ph_c{c}"] for c in range(1, 7)], depth, LINESTYLES[k], marker=MARKERS[k], color="black", label=f"rock, year {y}")
            axes[1].plot([h.loc[y, f"bs_c{c}"] for c in range(1, 7)], depth, LINESTYLES[k], marker=MARKERS[k], color="black", label=f"rock, year {y}")
    for ax, pre in zip(axes, ["ph_ctrl_c", "bs_ctrl_c"]):
        ax.plot([h.iloc[-1][f"{pre}{c}"] for c in range(1, 7)], depth, color="0.6", lw=1.0, label="no rock, year 30")
    axes[0].invert_yaxis(); axes[0].set_ylabel("Depth (cm)"); axes[0].set_xlabel("Pore-water pH (in situ)")
    axes[1].set_xlabel("Base saturation of exchange sites"); axes[0].legend(fontsize=7)
    fig.suptitle("Model 2: soil profiles at 40 t/ha (pasture, 50 kg N/ha)", fontsize=9)
    savefig(fig, "fig_m2_profiles.png")
    # Method B factor against time
    fig, ax = plt.subplots(figsize=(5.2, 3.2))
    for k, pc in enumerate([4000, 10000, 30000]):
        h = grid[(grid.land_use == "pasture") & (grid.pco2_ppm == pc) & (grid.n_kg_ha == 50) & (grid.rate_t_ha == 40)]
        if len(h):
            ax.plot(h.year, h.method_b_insitu, LINESTYLES[k], color="black", label=f"in-situ pH, {pc:,} ppm")
    h = grid[(grid.land_use == "pasture") & (grid.pco2_ppm == 4000) & (grid.n_kg_ha == 50) & (grid.rate_t_ha == 40)]
    ax.plot(h.year, h.method_b_lab, "-", color="0.6", label="lab pH, 4,000 ppm")
    ax.set_xlabel("Reporting year"); ax.set_ylabel("Method B efficiency factor"); ax.set_ylim(0, 1.02); ax.legend(fontsize=7)
    ax.set_title("Model 2: Method B factor on rock plots, 40 t/ha (pasture)", fontsize=9)
    savefig(fig, "fig_m2_method_b.png")
    # fill-then-spill across the hypercube
    if lhs is not None and len(lhs):
        fig, ax = plt.subplots(figsize=(4.6, 3.4))
        for k, y in enumerate([10, 30]):
            s = lhs[lhs.year == y]
            ratio = s.release / (s.cap_top + s.cap_sub)
            ax.semilogx(ratio, s.export_share, MARKERS[k], ms=3, mfc="none" if k else "black", color="black", ls="none", label=f"year {y}")
        ax.axvline(1.0, color="0.6", lw=0.8)
        ax.set_xlabel("Cations released / acid capacity of 0-60 cm"); ax.set_ylabel("Share exported below 60 cm")
        ax.set_title("Model 2 hypercube: fill-then-spill", fontsize=9); ax.legend(fontsize=7)
        savefig(fig, "fig_m2_fill_then_spill.png")
    if cv_pred:
        fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.2))
        yt = np.vstack([a for a, *_ in cv_pred]); yh = np.vstack([b for _, b, *_ in cv_pred])
        for ax, j, lab in zip(axes, [1, 2], ["sorbed share", "exported share"]):
            sl = slice(j * N_YEARS, (j + 1) * N_YEARS)
            ax.plot(yt[:, sl][:, [0, 9, 29]].ravel(), yh[:, sl][:, [0, 9, 29]].ravel(), "o", ms=2, color="black", alpha=0.4)
            ax.plot([0, 1], [0, 1], color="0.5", lw=0.8)
            ax.set_xlabel(f"PHREEQC: {lab}"); ax.set_ylabel(f"Emulator (held out): {lab}")
        fig.suptitle("Model 2 emulator, 5-fold cross-validation (years 1, 10, 30)", fontsize=9)
        savefig(fig, "fig_m2_emulator_cv.png")


def main(reuse=False, design_only=False):
    """reuse=True rebuilds the emulator check, the figures and the headline numbers from the PHREEQC runs already
    saved in data/derived (same numbers, minutes saved); design_only=True reruns only the design-rate runs and
    reuses the scenario grid and the hypercube; a full run recomputes every column run."""
    t0 = time.time()
    cfg = load_config()
    _CONTROL_CACHE.clear()
    n_lhs = 24 if QUICK else 300
    n_design = DESIGN_RATE_RUNS_QUICK if QUICK else DESIGN_RATE_RUNS
    if reuse or design_only:
        grid, lime, low, lhs = (pd.read_csv(OUT / f) for f in ("model2_scenarios.csv", "model2_lime.csv",
                                                                "model2_low_rainfall.csv", "model2_lhs_runs.csv"))
        failed = n_lhs - lhs.run.nunique()
        print(f"  reusing saved column runs ({lhs.run.nunique()} hypercube runs)")
        if design_only:
            extra, failed_extra = design_rate_runs(cfg, n_design)
            extra.to_csv(OUT / "model2_design_rate_runs.csv", index=False)
            print(f"  design-rate runs ({extra.run.nunique()} runs, {failed_extra} failed) done in {time.time() - t0:.0f} s")
        else:
            extra = pd.read_csv(OUT / "model2_design_rate_runs.csv")
            failed_extra = sum(n_design.values()) - extra.run.nunique()
    else:
        grid, lime, low = scenario_grid(cfg)
        grid.to_csv(OUT / "model2_scenarios.csv", index=False)
        lime.to_csv(OUT / "model2_lime.csv", index=False)
        low.to_csv(OUT / "model2_low_rainfall.csv", index=False)
        print(f"  grid done in {time.time() - t0:.0f} s")
        lhs, failed = lhs_design(cfg, n_lhs)
        lhs.to_csv(OUT / "model2_lhs_runs.csv", index=False)
        print(f"  hypercube ({n_lhs} runs, {failed} failed) done in {time.time() - t0:.0f} s")
        extra, failed_extra = design_rate_runs(cfg, n_design)
        extra.to_csv(OUT / "model2_design_rate_runs.csv", index=False)
        print(f"  design-rate runs ({extra.run.nunique()} runs, {failed_extra} failed) done in {time.time() - t0:.0f} s")
    train = pd.concat([lhs, extra], ignore_index=True)          # the emulator is trained on both; hypercube statistics use lhs
    cv, cv_pred = emulator_cv(train, folds=3 if QUICK else 5)
    cv.to_csv(OUT / "model2_emulator_cv.csv", index=False)
    figures(grid, lime, lhs, cv_pred)

    g = grid[(grid.land_use == "pasture") & (grid.pco2_ppm == 4000) & (grid.n_kg_ha == 50)]
    at = lambda r, y, col: float(g[(g.rate_t_ha == r) & (g.year == y)][col].iloc[0])
    base = central_params(cfg)
    cap_top, cap_sub = acid_capacity_eq_ha(base["top"], base["sub"])
    y10 = g[(g.rate_t_ha == 40) & (g.year == 10)].iloc[0]
    # emergent buffer capacity of the topsoil: extra base saturation per unit of extra pH, rock minus no rock (year 10)
    buffer_emergent = (y10.bs_top_t - y10.bs_top_c) * base["top"]["cec7"] / max(y10.ph_top_t - y10.ph_top_c, 1e-6)
    ctrl = g[g.rate_t_ha == 40]
    lhs30 = lhs[lhs.year == 30]
    chosen = cv[cv.chosen == 1].iloc[0]
    anion_c = g[(g.rate_t_ha == 40)].sort_values("year")
    # The emulator against the direct central runs at the design rates (the check that exposed the damping at 100 t/ha)
    emu = Emulator(train, smoothing=float(chosen.smoothing))
    cen = dict(cec7=base["top"]["cec7"], bs=base["top"]["bs"], ph_lab=base["top"]["ph_lab"], rho_b=base["top"]["rho_b"],
               theta=base["theta"], drain_mm=base["drain_mm"], k_per_yr=base["k_per_yr"], ph_order=base["ph_order"],
               n_leach_frac=base["n_leach_frac"], n_kg_ha=50.0, sub_sb=base["sub"]["sb"], sub_slope=base["sub"]["slope"])
    central = {}
    for r in (1, 40, 100):
        em = emu.predict({**{k: np.array([float(v)]) for k, v in cen.items()}, "rate_t_ha": np.array([float(r)])})
        central[r] = {o: {y: [round(at(r, y, o), 4), round(float(em[o][0, y - 1]), 4)] for y in (10, 20, 30)}
                      for o in ("nfz_share", "nfz_hco3_share", "export_share", "release_frac")}
    rate_cv = lambda o, y, r, what: chosen.get(f"{what}_{o}_y{y}_rate{r:g}" + ("_true_pred" if what != "log10_rmse" else ""))  # noqa: E731
    res = {
        "runtime_s": round(time.time() - t0, 1),
        "max_abs_mass_balance_rel": float(np.nanmax(np.abs(grid.mass_balance_rel))),
        "lhs_runs": int(lhs.run.nunique()), "lhs_failed": int(failed),
        "design_rate_runs": {f"{r:g}": int(extra[np.isclose(extra.rate_t_ha, r)].run.nunique()) for r in n_design},
        "design_rate_runs_total": int(extra.run.nunique()), "design_rate_failed": int(failed_extra),
        "training_runs": int(train.run.nunique()),
        "max_abs_mass_balance_rel_design_rate_runs": float(np.nanmax(np.abs(extra.mass_balance_rel))),
        # the error is relative to the cations added so far, so it is largest in year 1, when that sum is smallest
        "max_abs_mass_balance_rel_y10_on": float(np.nanmax(np.abs(grid[grid.year >= 10].mass_balance_rel))),
        "max_abs_mass_balance_rel_training_runs": float(np.nanmax(np.abs(train.mass_balance_rel))),
        "max_abs_mass_balance_rel_training_runs_y10_on": float(np.nanmax(np.abs(train[train.year >= 10].mass_balance_rel))),
        "median_abs_mass_balance_rel_training_runs": float(np.nanmedian(np.abs(train.mass_balance_rel))),
        "mass_balance_rel_training_runs_worst_year": int(train.loc[train.mass_balance_rel.abs().idxmax(), "year"]),
        "emulator_central_direct_vs_emulator": central,
        "emulator_at_design_rate_y30": {f"{r:g}": {o: dict(
            median_true_pred=rate_cv(o, 30, r, "median"), p90_true_pred=rate_cv(o, 30, r, "p90"), mean_true_pred=rate_cv(o, 30, r, "mean"),
            error_factor=(round(float(10 ** rate_cv(o, 30, r, "log10_rmse")), 2) if rate_cv(o, 30, r, "log10_rmse") is not None else None))
            for o in ("nfz_share", "nfz_hco3_share", "export_share")} for r in n_design},
        "emulator_at_design_rate_y10": {f"{r:g}": {o: dict(
            median_true_pred=rate_cv(o, 10, r, "median"), p90_true_pred=rate_cv(o, 10, r, "p90"),
            error_factor=(round(float(10 ** rate_cv(o, 10, r, "log10_rmse")), 2) if rate_cv(o, 10, r, "log10_rmse") is not None else None))
            for o in ("nfz_share",)} for r in n_design},
        "emulator_rmse_release_frac_y30_at_design_rate": {f"{r:g}": (round(float(chosen.get(f"rmse_release_frac_y30_rate{r:g}")), 3)
                                                          if chosen.get(f"rmse_release_frac_y30_rate{r:g}") is not None else None) for r in n_design},
        "design_rate_nfz_share_y30_p10_p50_p90": {f"{r:g}": [round(float(x), 4) for x in np.nanpercentile(
            extra[np.isclose(extra.rate_t_ha, r) & (extra.year == 30)].nfz_share, [10, 50, 90])] for r in n_design},
        "acid_capacity_top_eq_ha_central": round(cap_top, -2), "acid_capacity_sub_eq_ha_central": round(cap_sub, -2),
        "sorb_share_40t": {y: round(at(40, y, "sorb_share"), 3) for y in [1, 5, 10, 20, 30]},
        "export_share_40t": {y: round(at(40, y, "export_share"), 3) for y in [1, 5, 10, 20, 30]},
        "export_share_100t": {y: round(at(100, y, "export_share"), 3) for y in [1, 5, 10, 20, 30]},
        "export_share_1t_y30": round(at(1, 30, "export_share"), 3),
        "release_frac_40t": {y: round(at(40, y, "release_frac"), 3) for y in [1, 10, 30]},
        "method_b_insitu_40t": {y: round(at(40, y, "method_b_insitu"), 3) for y in [1, 10, 30]},
        "method_b_lab_40t": {y: round(at(40, y, "method_b_lab"), 3) for y in [1, 10, 30]},
        "ph_top_insitu_40t": {y: round(at(40, y, "ph_top_t"), 2) for y in [1, 10, 30]},
        "ph_top_insitu_ctrl_y30": round(float(ctrl[ctrl.year == 30].ph_top_c.iloc[0]), 2),
        "ph_top_insitu_start": round(float(ctrl.ph_top0.iloc[0]), 2),
        "control_ph_change_per_yr_50kgN": round((float(ctrl[ctrl.year == 30].ph_top_c.iloc[0]) - float(ctrl.ph_top0.iloc[0])) / 30, 4),
        "buffer_capacity_emergent_cmolc_per_ph": round(float(buffer_emergent), 1),
        "si_calcite_max": round(float(grid.si_cal_max.max()), 2),
        "marine_anion_flux_eq_ha_yr_control": round(float(anion_c.anion_export_c.iloc[-1] / 30), -1),
        "release_40t_y1_eq_ha": round(at(40, 1, "release"), -2),
        "lk_top": round(float(g.lk_top.iloc[0]), 3), "lk_sub": round(float(g.lk_sub.iloc[0]), 3),
        "lhs_export_share_y30_p10_p50_p90": [round(float(x), 3) for x in np.nanpercentile(lhs30.export_share, [10, 50, 90])],
        "lhs_sorb_share_y30_p10_p50_p90": [round(float(x), 3) for x in np.nanpercentile(lhs30.sorb_share, [10, 50, 90])],
        "nfz_share_40t": {y: round(at(40, y, "nfz_share"), 3) for y in [1, 5, 10, 20, 30]},
        "nfz_share_100t": {y: round(at(100, y, "nfz_share"), 3) for y in [1, 5, 10, 20, 30]},
        "nfz_hco3_part_of_flux_y30": {r: round(at(r, 30, "nfz_hco3_share") / max(at(r, 30, "nfz_flux_share"), 1e-9), 2) for r in (40, 100)},
        "nfz_alk_part_of_flux_y30": {r: round(at(r, 30, "nfz_alk_share") / max(at(r, 30, "nfz_flux_share"), 1e-9), 2) for r in (40, 100)},
        "nfz_flux_vs_balance_max_abs_diff": round(float(np.nanmax(np.abs(grid.nfz_flux_share - grid.nfz_share))), 3),
        "lhs_nfz_share_y10_p10_p50_p90": [round(float(x), 3) for x in np.nanpercentile(lhs[lhs.year == 10].nfz_share, [10, 50, 90])],
        "lhs_nfz_share_y30_p10_p50_p90": [round(float(x), 3) for x in np.nanpercentile(lhs30.nfz_share, [10, 50, 90])],
        "emulator_rmse_nfz_share_y30": round(float(chosen.get("rmse_nfz_share_y30", np.nan)), 3),
        "emulator_nfz_share_y30_corr": round(float(chosen.get("corr_nfz_share_y30", np.nan)), 2),
        "emulator_nfz_share_y30_median_true_pred": chosen.get("median_nfz_share_y30_true_pred"),
        "emulator_nfz_share_y30_mean_true_pred": chosen.get("mean_nfz_share_y30_true_pred"),
        "emulator_nfz_share_y30_p90_true_pred": chosen.get("p90_nfz_share_y30_true_pred"),
        "emulator_nfz_share_y10_median_true_pred": chosen.get("median_nfz_share_y10_true_pred"),
        "emulator_nfz_share_y30_error_factor": round(float(10 ** chosen.get("log10_rmse_nfz_share_y30", np.nan)), 2),
        "emulator_nfz_share_y10_error_factor": round(float(10 ** chosen.get("log10_rmse_nfz_share_y10", np.nan)), 2),
        # bicarbonate part of the base-cation flux across 20 cm over the hypercube, and how often the cumulative
        # amounts fall from one year to the next in the direct runs (used to decide what to force to be monotone)
        "lhs_nfz_hco3_part_y10_p10_p50_p90": _hco3_part(lhs, 10), "lhs_nfz_hco3_part_y30_p10_p50_p90": _hco3_part(lhs, 30),
        "lhs_export_hco3_part_y30_p10_p50_p90": _hco3_part(lhs, 30, "export_hco3_share", "export_share"),
        "export_hco3_part_of_alk_y30": {r: round(at(r, 30, "export_hco3_share") / max(at(r, 30, "export_share"), 1e-9), 2) for r in (40, 100)},
        "lhs_nfz_hco3_share_y30_p10_p50_p90": [round(float(x), 4) for x in np.nanpercentile(lhs30.nfz_hco3_share, [10, 50, 90])],
        "emulator_nfz_hco3_share_y30_median_true_pred": chosen.get("median_nfz_hco3_share_y30_true_pred"),
        "emulator_nfz_hco3_share_y30_error_factor": round(float(10 ** chosen.get("log10_rmse_nfz_hco3_share_y30", np.nan)), 2),
        "emulator_export_hco3_share_y30_median_true_pred": chosen.get("median_export_hco3_share_y30_true_pred"),
        "emulator_export_hco3_share_y30_error_factor": round(float(10 ** chosen.get("log10_rmse_export_hco3_share_y30", np.nan)), 2),
        "emulator_export_share_y30_error_factor": round(float(10 ** chosen.get("log10_rmse_export_share_y30", np.nan)), 2),
        "lhs_method_b_insitu_y30_p10_p50_p90": [round(float(x), 2) for x in np.nanpercentile(lhs30.method_b_insitu, [10, 50, 90])],
        "lhs_nfz_flux_over_balance_y30_p10_p50_p90": [round(float(x), 2) for x in np.nanpercentile(lhs30.nfz_flux_share / lhs30.nfz_share.clip(lower=1e-9), [10, 50, 90])],
        # avoided acid export (D22): alkalinity past 60 cm above the cation charge past 20 cm, by more than 0.01 of the release
        "lhs_share_runs_alk_past60_above_base_past20_y30": round(float((lhs30.export_share > lhs30.nfz_share + 0.01).mean()), 3),
        "lhs_max_alk_past60_minus_base_past20_y30": round(float((lhs30.export_share - lhs30.nfz_share).max()), 3),
        "lhs_share_runs_hco3_past60_above_hco3_past20_y30": round(float((lhs30.export_hco3_share > lhs30.nfz_hco3_share + 0.01).mean()), 3),
        **_monotone_check(lhs),
        "emulator_smoothing": float(chosen.smoothing),
        "emulator_rmse_export_share_y10": round(float(chosen.get("rmse_export_share_y10", np.nan)), 3),
        "emulator_rmse_export_share_y30": round(float(chosen.get("rmse_export_share_y30", np.nan)), 3),
        "emulator_rmse_sorb_share_y30": round(float(chosen.get("rmse_sorb_share_y30", np.nan)), 3),
        "emulator_export_share_y30_corr": round(float(chosen.get("corr_export_share_y30", np.nan)), 2),
        "emulator_export_share_y30_mean_true_pred": chosen.get("mean_export_share_y30_true_pred"),
        "emulator_export_share_y30_median_true_pred": chosen.get("median_export_share_y30_true_pred"),
        "lime_ph_gain_y1": round(float(lime.ph_top_lime.iloc[0] - lime.ph_top_ctrl.iloc[0]), 2),
        "low_rain_export_share_40t_y30": round(float(low[low.year == 30].export_share.iloc[0]), 3),
    }
    if reuse or design_only:           # keep the runtime of the run that produced the column runs
        from common import load_results
        res["runtime_s"] = load_results().get("model2", {}).get("runtime_s", res["runtime_s"])
    update_results("model2", res, replace=True)
    print("Model 2 done:", res)


if __name__ == "__main__":
    import sys
    main(reuse="--reuse" in sys.argv, design_only="--design-only" in sys.argv)
