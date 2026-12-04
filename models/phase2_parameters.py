"""Phase 2: Andosol and feedstock parameter tables, private feedstock overlay, and the
theoretical CO2 uptake of the feedstock (Renforth 2019; Isometric adjusted Steinour).

Writes (tracked):   data/andosol_parameters.csv, data/feedstock_parameters.csv (anonymised),
                    data/references_used.csv, data/derived/feedstock_potential.csv
Writes (private):   data/raw/private/feedstock_private.json (raw-derived values, gitignored)
Planning model only: no field data exist and nothing here is measured removal.
"""
from __future__ import annotations

import csv
import json
import re

import numpy as np

from common import (DATA, FEEDSTOCK_LABEL, OUT, RAW, load_quarry_oxides, oxide_eq_per_kg,
                    steinour_isometric, update_results)
from references import REF

# --------------------------------------------------------------------------
# Published inputs (values typed from the cited papers; see notes for table/page)
# --------------------------------------------------------------------------
MADRUGA_AP = {  # Madruga et al. 2015 Table 1, Ap horizons of two Azorean Andisols (NH4OAc pH 7)
    "Eutric Hapludand (Altares, Terceira) Ap 0-38 cm": dict(bd=0.8, pH=5.6, Ca=6.5, Mg=3.3, K=0.2, Na=1.2, allophane_pct=7),
    "Typic Udivitrand (FA11, Faial) Ap 0-40 cm": dict(bd=0.8, pH=5.4, Ca=3.7, Mg=1.5, K=0.3, Na=1.2, allophane_pct=5),
}
BS_FARM = (0.26, 0.77)          # indicative fertiliser tests, another São Miguel farm (A10)
AL_EXCH = (0.0, 5.49)           # cmolc/kg, Auxtero and Madeira 2009 Table 1 (1 M KCl)
BEIER_513 = dict(SiO2=46.95, TiO2=2.74, Al2O3=12.33, Fe2O3=11.06, MgO=12.13, CaO=10.97,
                 Na2O=2.56, K2O=1.38, P2O5=0.48, Zr=259, Nb=48.0, Th=3.82, Cr=996, Ni=319)
BEIER_515 = dict(SiO2=59.29, TiO2=1.28, MgO=1.58, CaO=3.53, Na2O=5.99, K2O=4.32, P2O5=0.38,
                 Zr=607, Nb=130, Th=13.5)
RAIN_STATIONS = {  # Silva et al. 2025 Table 1: altitude m, MAP mm (1978/79-2019/20)
    "Salga": (290, 1524.1), "Lameiro": (308, 1666.4), "Algarvia": (340, 1777.2),
    "Lomba da Erva": (379, 2224.1), "Salto do Fojo": (480, 2276.8), "Lombo": (580, 2183.9),
}
# Silva et al. 2025 altitude regressions: (intercept at sea level mm, mm per m)
RAIN_REGRESSIONS = {
    "full record 1978/79-2019/20": (1120.0, 1.80),
    "oldest sub-dataset 1978/79-2009/10": (1270.0, 1.96),
    "latest decade 2010/11-2019/20": (947.0, 1.44),
}
ALT_RANGE = (290.0, 660.0)
AET = (500.0, 581.0, 700.0)     # mm/yr: low, central (Cruz et al. 2009 archipelago mean), high
RUNOFF = (0.05, 0.12, 0.20)     # fraction of rainfall (A13)

# São Miguel alkali basalt trace-element priors for the feedstock (quarry has no trace data):
# Beier et al. 2008 São Miguel basalts; 513DS-1 is primitive, evolved basalts are higher.
FS_TRACE_PRIOR = {"Zr": (250, 300, 400), "Nb": (45, 60, 85), "Th": (3.5, 5.0, 8.0)}  # low, mode, high ppm (A22)


def rainfall_at(alt_m, regression):
    a, b = RAIN_REGRESSIONS[regression]
    return a + b * alt_m


def water_balance():
    """Rainfall at the trial altitudes (three Silva regressions) and drainage = P - AET - runoff."""
    p_full = [rainfall_at(z, "full record 1978/79-2019/20") for z in ALT_RANGE]
    p_old = [rainfall_at(z, "oldest sub-dataset 1978/79-2009/10") for z in ALT_RANGE]
    p_new = [rainfall_at(z, "latest decade 2010/11-2019/20") for z in ALT_RANGE]
    p_central = float(np.mean(p_full))
    p_low, p_high = min(p_new), max(p_old)
    drain_low = p_low - AET[2] - RUNOFF[2] * p_low
    drain_central = p_central - AET[1] - RUNOFF[1] * p_central
    drain_high = p_high - AET[0] - RUNOFF[0] * p_high
    return dict(p_full=p_full, p_old=p_old, p_new=p_new, p_central=p_central, p_low=p_low, p_high=p_high,
                drain=(drain_low, drain_central, drain_high))


def build_andosol_rows():
    sb = [d["Ca"] + d["Mg"] + d["K"] + d["Na"] for d in MADRUGA_AP.values()]
    cec7 = (min(sb) / BS_FARM[1], np.mean(sb) / 0.5, max(sb) / BS_FARM[0])
    ecec = (min(sb) + AL_EXCH[0], np.mean(sb) + 1.0, max(sb) + AL_EXCH[1])
    wb = water_balance()
    rain = [v[1] for v in RAIN_STATIONS.values()]
    T = "Terceira and Faial (other Azores islands)"
    R = []
    # parameter, value, low, high, units, source keys, island, horizon, notes
    R.append(("Soil order and great groups", "Andisols: Hapludands, Udivitrands", "", "", "-", "madruga2015; pintoricardo1977",
              "São Miguel", "profile", "Udivitrands predominate on São Miguel (Ricardo et al. 1977, as cited by Madruga et al. 2015). Site soils not yet described."))
    R.append(("Soil pH (H2O)", 5.5, 5.2, 6.5, "-", "madruga2015; farm2024", T + "; São Miguel farm",
              "Ap", "Ap horizons 5.4 and 5.6 (Madruga Table 1); 5.2-6.5 in 11 fertiliser tests from another São Miguel farm (indicative only, A10)."))
    R.append(("Bulk density", 0.8, 0.6, 1.0, "g/cm3", "madruga2015; fontes2004; assume", T, "Ap",
              "0.8 in both Andisol Ap horizons (Madruga Table 1). Lower bound 0.6 for organic-rich upland pasture topsoils is our assumption."))
    R.append(("Organic carbon", 8.0, 1.0, 27.0, "% (w/w)", "auxtero2009", "Azores (several islands)", "A and Ah",
              "Auxtero and Madeira Table 1: 9.7-268.7 g/kg OC across Azorean pedons. Madruga Table 1 OC not used (A9). Central 8% is our assumption for pasture topsoil."))
    R.append(("Allophane content", 6.0, 0.0, 40.0, "% (w/w)", "madruga2015; auxtero2009", "Azores (several islands)", "Ap; all horizons",
              "Ap horizons 5-7% (Madruga); 0-40% across Azorean horizons (Auxtero and Madeira)."))
    for el, key, lo, hi in [("Ca", "Ca", 3.7, 6.5), ("Mg", "Mg", 1.5, 3.3), ("K", "K", 0.2, 0.3), ("Na", "Na", 1.2, 1.2)]:
        R.append((f"Exchangeable {el} (NH4OAc pH 7)", round((lo + hi) / 2, 2), lo, hi, "cmolc/kg", "madruga2015", T, "Ap", "Two Andisol Ap horizons."))
    R.append(("Exchangeable Ca, allophanic Bw horizons", 0.5, 0.4, 0.56, "cmolc/kg", "brief_cost622", "Azores (Madeira et al. 2003 pedons)", "Bw",
              "As stated in the second brief (COST 622 proceedings citing Madeira et al. 2003). Not re-verified against the original table (paywalled). Flag."))
    R.append(("Sum of exchangeable bases", round(np.mean(sb), 1), round(min(sb), 1), round(max(sb), 1), "cmolc/kg", "madruga2015", T, "Ap",
              "Column printed after Na+ in Madruga Table 1 is this sum (A9)."))
    R.append(("Exchangeable Al (1 M KCl)", 1.0, AL_EXCH[0], AL_EXCH[1], "cmolc/kg", "auxtero2009", "Azores (several islands)", "all horizons",
              "Highest in non-allophanic Alic Hapludand. Not a São Miguel pasture value."))
    R.append(("Base saturation (CEC pH 7 basis)", 50, 26, 77, "%", "farm2024", "São Miguel (another farm)", "0-15 cm", "Indicative only, used once (A10)."))
    R.append(("CEC at pH 7 (derived)", round(cec7[1]), round(cec7[0]), round(cec7[2]), "cmolc/kg", "code; madruga2015; farm2024", "derived", "Ap",
              "Sum of bases divided by base saturation (A10). Wide range; measure on site."))
    R.append(("Effective CEC at field pH (derived)", round(ecec[1]), round(ecec[0]), round(ecec[2]), "cmolc/kg", "code; madruga2015; auxtero2009", "derived", "Ap",
              "Sum of bases plus exchangeable Al. Compulsive-exchange CEC at field pH is much lower than CEC at pH 7 in allophanic Azorean Andisols (Madeira et al. 2003)."))
    dep = ((cec7[0] - ecec[0]) / (7 - 5.2), (cec7[1] - ecec[1]) / (7 - 5.5), (cec7[2] - ecec[2]) / (7 - 5.4))
    R.append(("pH dependence of CEC (variable charge, derived)", round(dep[1], 1), round(dep[0], 1), round(dep[2], 1), "cmolc/kg per pH unit", "code; auxtero2004; madeira2003", "derived", "Ap",
              f"No São Miguel value obtained (A11). Taken as (CEC at pH 7 - ECEC)/(7 - field pH) from the two rows above: {dep[0]:.1f} to {dep[2]:.1f}, central {dep[1]:.1f}."))
    R.append(("Variable charge behaviour", "qualitative", "", "", "-", "auxtero2004; madeira2003", "Azores (several islands)", "Ah; Bw",
              "Organic-rich Ah: low point of zero charge, large negative charge at field pH. Allophane-rich Bw: high point of zero charge, net positive charge, nitrate retention."))
    R.append(("P retention", 90, 17, 99, "%", "auxtero2009; bajouco2020", "Azores; São Miguel pasture", "all horizons; 0-15 cm",
              "Above 90% in most Andisols; total P 2.66 g/kg in São Miguel pasture topsoils (Bajouco et al.)."))
    R.append(("Soil parent material, scenario 1", "basaltic tephra", "", "", "-", "beier2008; freitas2009", "São Miguel", "parent",
              "Topsoil chemistry follows parent material (Freitas and Pacheco 2009). Proxy: São Miguel basalt 513DS-1 (primitive; upper bracket, A3)."))
    R.append(("Soil parent material, scenario 2", "trachytic pumice", "", "", "-", "beier2008; ellis2022", "São Miguel", "parent",
              "Furnas and Fogo pumice in the NE; proxies are 515DS-1 trachyandesite and Sete Cidades Pepom trachyte (A15)."))
    for name, v, lo, hi, u, src, note in [
        ("Parent TiO2, basaltic", 2.74, 2.7, 3.3, "wt%", "beier2008; assume", "513DS-1; upper end for more evolved basalts is our assumption."),
        ("Parent Zr, basaltic", 259, 259, 350, "ppm", "beier2008; assume", "513DS-1; upper end assumption."),
        ("Parent Nb, basaltic", 48, 48, 80, "ppm", "beier2008; assume", "513DS-1; upper end assumption."),
        ("Parent Th, basaltic", 3.8, 3.8, 7.0, "ppm", "beier2008; assume", "513DS-1; upper end assumption."),
        ("Parent TiO2, trachytic", 0.9, 0.5, 1.3, "wt%", "beier2008; assume", "515DS-1 trachyandesite 1.28 is the upper value; trachyte pumice is lower."),
        ("Parent Zr, trachytic", 607, 450, 1100, "ppm", "beier2008; ellis2022", "515DS-1 607 ppm; Pepom pumice about 420-1100 ppm (read from plotted data)."),
        ("Parent Nb, trachytic", 130, 100, 200, "ppm", "beier2008; assume", "515DS-1 130 ppm; range assumption."),
        ("Parent Th, trachytic", 13.5, 10, 25, "ppm", "beier2008; assume", "515DS-1 13.5 ppm; range assumption."),
    ]:
        R.append((name, v, lo, hi, u, src, "São Miguel", "parent rock", note))
    R.append(("Residual enrichment of immobile elements in soil", 1.2, 1.0, 1.6, "x parent", "assume", "assumed", "topsoil", "A16."))
    R.append(("Organic matter dilution of soil mineral fraction", 0.15, 0.08, 0.25, "mass fraction", "assume; auxtero2009", "assumed", "topsoil",
              "A16; organic C 5-15% in pasture Andosol topsoil implies organic matter of about 9-26%."))
    R.append(("Soil total Ca+Mg retained from parent, basaltic", 0.35, 0.15, 0.60, "fraction of parent", "assume", "assumed", "topsoil",
              "No total-digestion data for site soils. Sets baseline cation level and hence noise in Model 1."))
    R.append(("Soil total Ca+Mg retained from parent, trachytic", 0.5, 0.3, 0.7, "fraction of parent", "assume", "assumed", "topsoil",
              "Trachytic parent has little Ca and Mg to begin with."))
    R.append(("Soil heterogeneity, Ca (log-normal sigma)", 0.47, 0.355, 0.582, "-", "suhrhoff2025", "US fields (other region, flag)", "plough layer",
              "Suhrhoff et al. 2025 Table 1, 5 fields, samples pooled from 2-12 cores. Not Andosols."))
    R.append(("Soil heterogeneity, Mg (log-normal sigma)", 0.45, 0.218, 0.687, "-", "suhrhoff2025", "US fields (other region, flag)", "plough layer", "As above."))
    R.append(("Soil heterogeneity, Na (log-normal sigma)", 0.35, 0.072, 0.630, "-", "suhrhoff2025", "US fields (other region, flag)", "plough layer", "As above."))
    R.append(("Soil heterogeneity, Ti (log-normal sigma)", 0.20, 0.120, 0.288, "-", "suhrhoff2025", "US fields (other region, flag)", "plough layer", "As above."))
    R.append(("Soil heterogeneity used in sweeps (CV)", 0.15, 0.05, 0.30, "-", "brief; suhrhoff2025", "assumed", "0-20 cm",
              "Second brief asks for 5-30%; Suhrhoff's US fields are higher (CV about 20-70%). Both are run."))
    R.append(("Mean annual rainfall, 290-580 m stations", round(np.mean(rain)), round(min(rain)), round(max(rain)), "mm/yr", "silva2025", "São Miguel", "-",
              "Salga 290 m, Lameiro 308 m, Algarvia 340 m, Lomba da Erva 379 m, Salto do Fojo 480 m, Lombo 580 m (1978/79-2019/20)."))
    R.append(("Rainfall at trial, 290-660 m (derived)", round(wb["p_central"]), round(wb["p_low"]), round(wb["p_high"]), "mm/yr", "silva2025; code", "São Miguel", "-",
              "Silva et al. regressions: full record 1120 + 1.80 z (central), latest decade 947 + 1.44 z (low), oldest sub-dataset 1270 + 1.96 z (high). Island cluster MAP 836-2926 mm. Recent decline noted by the authors (A21)."))
    R.append(("Actual evapotranspiration", AET[1], AET[0], AET[2], "mm/yr", "cruz2009; assume", "Azores archipelago mean", "-",
              "581 mm/yr archipelago mean (Cruz et al. 2009). Range is our assumption for grazed pasture at 290-660 m (A13)."))
    R.append(("Surface runoff fraction", RUNOFF[1], RUNOFF[0], RUNOFF[2], "fraction of rainfall", "assume; fontes2004", "assumed", "-", "A13; Andosols are highly permeable."))
    R.append(("Drainage below root zone (derived)", round(wb["drain"][1]), round(wb["drain"][0]), round(wb["drain"][2]), "mm/yr", "code", "derived", "-",
              "Rainfall minus evapotranspiration minus runoff, combining the low and high ends."))
    R.append(("Groundwater recharge, Azores", "", 8.5, 62.1, "% of rainfall", "cruz2015; cruz2009", "Azores", "-",
              f"Derived drainage is about {100 * wb['drain'][0] / wb['p_low']:.0f}-{100 * wb['drain'][2] / wb['p_high']:.0f}% of rainfall, mostly above this range, so it is treated as an upper estimate of water flux."))
    R.append(("Mean annual rainfall, Ribeira Grande municipality (local project note)", 1250, 1000, 1500, "mm/yr", "localnote", "São Miguel", "-",
              "Municipal figure that includes low coastal ground; conflicts with the altitude-specific station data above. Run as a low-rainfall sensitivity case (DECISIONS D9)."))
    R.append(("Soil temperature", 13.5, 12.0, 15.0, "°C", "climaat; madruga2015; assume", "São Miguel", "0-20 cm",
              "Island mean air 15.6 °C, highest points 10 °C (CLIMAAT); lapse about 0.9 °C/100 m below 600 m (Madruga et al. 2015)."))
    R.append(("Soil pCO2, Isometric defaults", "4,000 / 50,000", "", "", "ppm (µatm)", "isoEW", "protocol", "NFZ",
              "EW v1.3 G-H3BY-0: 4,000 for unsaturated, 50,000 for saturated systems, unless soil gas is measured."))
    R.append(("Soil pCO2 used in Model 2", 4000, 4000, 30000, "ppm", "isoEW; brief", "scenario", "0-60 cm", "4,000 (protocol default) with 10,000 and 30,000 as sensitivity."))
    return R, dict(cec7=cec7, ecec=ecec, wb=wb, sum_bases=(min(sb), max(sb)))


# --------------------------------------------------------------------------
# Feedstock (NDA): raw values only in the private overlay
# --------------------------------------------------------------------------
def read_supplier_toc():
    """Total organic carbon (wt% C) from the supplier declaration in data/raw (A18)."""
    p = RAW / "local" / "quarry_dop.txt"
    if not p.exists():
        return 0.0
    m = re.search(r"C TOC\s*([0-9.]+)\s*%", p.read_text())
    return float(m.group(1)) if m else 0.0


def feedstock_potential(q, toc):
    p2o5_range = (0.48, 0.76)   # A17
    so3_range = (0.0, 0.1)      # A17
    rows = []
    for label, ox, c_kg in [(FEEDSTOCK_LABEL, q, None),
                            ("Published São Miguel basalt 513DS-1 (Beier et al. 2008; upper bracket)", BEIER_513, 0.0)]:
        for incl in (False, True):
            for eta_name, eta in [("eta=1 (carbonate mineral)", 1.0), ("eta=1.4", 1.4), ("eta=1.5 (Renforth central)", 1.5),
                                  ("eta=1.7", 1.7), ("eta=2 (Isometric maximum)", 2.0)]:
                vals = []
                for p2o5 in (p2o5_range if ox is q else (ox["P2O5"],)):
                    for so3 in (so3_range if ox is q else (0.0,)):
                        o = dict(ox); o["P2O5"] = p2o5; o["SO3"] = so3
                        cfs = ((q.get("CO2") or 0) * 10 + toc * 10 * 44.009 / 12.011) if c_kg is None else c_kg
                        vals.append(steinour_isometric(o, eta, include_na_k=incl, c_feedstock_kg_t=cfs) / 1000.0)
                rows.append(dict(feedstock=label, include_Na_K=incl, eta=eta_name,
                                 t_CO2_per_t_min=round(min(vals), 3), t_CO2_per_t_max=round(max(vals), 3)))
    return rows


def write_private_overlay(q, toc):
    """Everything raw-derived that later models need, kept out of git (D3)."""
    priv = dict(
        label=FEEDSTOCK_LABEL,
        oxides_wt_pct={k: v for k, v in q.items() if v is not None},
        P2O5_range=[0.48, 0.76], SO3_range=[0.0, 0.1], toc_wt_pct=toc,
        eq_per_kg=dict(Ca=oxide_eq_per_kg(q, ("CaO",)), Mg=oxide_eq_per_kg(q, ("MgO",)),
                       Na=oxide_eq_per_kg(q, ("Na2O",)), K=oxide_eq_per_kg(q, ("K2O",))),
        TiO2_wt_pct=q.get("TiO2"),
        trace_prior_ppm=FS_TRACE_PRIOR,
        relative_uncertainty=0.05,  # analytical plus stockpile representativeness, 1 sigma (A22)
    )
    (RAW / "private").mkdir(exist_ok=True)
    (RAW / "private" / "feedstock_private.json").write_text(json.dumps(priv, indent=2))
    return priv


def build_feedstock_rows(frows, q, priv):
    """Anonymised feedstock table: potentials, fractions and data availability only (no raw values)."""
    def pick(incl, eta_start):
        r = [x for x in frows if x["feedstock"] == FEEDSTOCK_LABEL and x["include_Na_K"] == incl and x["eta"].startswith(eta_start)][0]
        return r["t_CO2_per_t_min"], r["t_CO2_per_t_max"]
    eq = priv["eq_per_kg"]; tot = sum(eq.values())
    R = []
    for incl, lab in [(False, "Ca+Mg only"), (True, "Ca+Mg+Na+K")]:
        for eta_start, etal in [("eta=1 ", "eta 1 (carbonate mineral)"), ("eta=1.5", "eta 1.5 (Renforth central)"), ("eta=2", "eta 2 (Isometric maximum, all bicarbonate)")]:
            lo, hi = pick(incl, eta_start)
            R.append((f"CO2 uptake potential, {lab}, {etal}", round((lo + hi) / 2, 3), lo, hi, "t CO2 per t rock", "renforth2019; isoFS; code",
                      "Adjusted Steinour (Feedstock Module R-GREH-0); range from unmeasured P2O5 and SO3 (A17) and carbon deduction (A18)."))
    R.append(("Share of base-cation charge from Na and K", round((eq["Na"] + eq["K"]) / tot, 2), "", "", "fraction", "code", "Na and K are mobile and monovalent; they leave the NFZ fastest."))
    R.append(("Grain size", "0-4 mm", "", "", "-", "usertrial", "Unmilled quarry fines, as described in the user's earlier trial model. No sieve analysis yet."))
    R.append(("Feedstock particle density", 2.92, 2.85, 3.0, "g/cm3", "localsheet", "Volumetric weight range on a local technical sheet for an olivine basalt (held privately). Used as rho_f in Model 1."))
    R.append(("Rock type", "alkali olivine basalt", "", "", "-", "brief", "XRD needed for mineral mode and glass content."))
    for el, (lo, mo, hi) in FS_TRACE_PRIOR.items():
        R.append((f"Feedstock {el} prior (not measured)", mo, lo, hi, "ppm", "beier2008; assume",
                  "No trace-element analysis of the quarry fines yet; prior from published São Miguel basalts (A22)."))
    R.append(("Data availability score vs Feedstock Module v1.2", "6 of 18", "", "", "-", "code; isoFS", "See report/protocol_requirements.md."))
    return R


def write_csv(path, header, rows, src_col):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        for r in rows:
            r = list(r)
            r[src_col] = " | ".join(REF[k.strip()] for k in str(r[src_col]).split(";"))
            w.writerow(r)


def main():
    rows, derived = build_andosol_rows()
    write_csv(DATA / "andosol_parameters.csv",
              ["parameter", "value", "low", "high", "units", "source", "island", "horizon", "notes"], rows, 5)
    q = load_quarry_oxides()
    toc = read_supplier_toc()
    priv = write_private_overlay(q, toc)
    frows = feedstock_potential(q, toc)
    with open(OUT / "feedstock_potential.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(frows[0].keys())); w.writeheader(); w.writerows(frows)
    write_csv(DATA / "feedstock_parameters.csv",
              ["parameter", "value", "low", "high", "units", "source", "notes"], build_feedstock_rows(frows, q, priv), 5)
    with open(DATA / "references_used.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["key", "citation"])
        for k, v in REF.items():
            w.writerow([k, v])

    def pick(label_start, incl, eta_start):
        r = [x for x in frows if x["feedstock"].startswith(label_start) and x["include_Na_K"] == incl and x["eta"].startswith(eta_start)][0]
        return [r["t_CO2_per_t_min"], r["t_CO2_per_t_max"]]

    wb = derived["wb"]
    res = {
        "cec7_range": [round(x, 1) for x in derived["cec7"]], "ecec_range": [round(x, 1) for x in derived["ecec"]],
        "sum_bases_range": list(derived["sum_bases"]),
        "rain_mm": [round(wb["p_low"]), round(wb["p_central"]), round(wb["p_high"])],
        "rain_full_290_660": [round(x) for x in wb["p_full"]], "rain_latest_290_660": [round(x) for x in wb["p_new"]],
        "rain_oldest_290_660": [round(x) for x in wb["p_old"]],
        "drainage_mm": [round(x) for x in wb["drain"]],
        "q_eta1_CaMg": pick("São Miguel quarry", False, "eta=1 "), "q_eta1_all": pick("São Miguel quarry", True, "eta=1 "),
        "q_eta15_CaMg": pick("São Miguel quarry", False, "eta=1.5"), "q_eta15_all": pick("São Miguel quarry", True, "eta=1.5"),
        "q_eta2_CaMg": pick("São Miguel quarry", False, "eta=2"), "q_eta2_all": pick("São Miguel quarry", True, "eta=2"),
        "b_eta1_CaMg": pick("Published", False, "eta=1 "), "b_eta2_all": pick("Published", True, "eta=2"),
        "na_k_share_of_charge": round((priv["eq_per_kg"]["Na"] + priv["eq_per_kg"]["K"]) / sum(priv["eq_per_kg"].values()), 2),   # two decimals: D11
        "earlier_estimate": [0.15, 0.38],
    }
    update_results("phase2", res, replace=True)
    print("Phase 2 done:", {k: res[k] for k in ["q_eta1_CaMg", "q_eta2_all", "rain_mm", "drainage_mm", "na_k_share_of_charge"]})


if __name__ == "__main__":
    main()
