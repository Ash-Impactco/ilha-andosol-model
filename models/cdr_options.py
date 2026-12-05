"""Other carbon removal options on Azorean land: screening arithmetic for the site tab "Other options" (DECISIONS D30).

Reads data/cdr_options.yaml (figures read in fetched sources on 5 December 2026, the options and the case study) and
writes data/derived/cdr_options.json, from which models/build_site.py builds the tab. It also rewrites
data/references_used.csv, so that the sources of the tab appear on the References page.

This is a desk screening and not part of the enhanced weathering model: published per-hectare or per-tonne ranges
multiplied by areas and tonnages. Nothing here is measured or creditable removal. Rules kept by the code and checked
by tests/test_cdr_options.py:
  * every figure comes from an evidence entry that names its source, or from arithmetic done here on such entries;
  * the words of the options carry no figures;
  * an avoided emission is never booked as a removal, and rows that differ in kind or durability are never added up;
  * one hectare of the pasture block goes to one use only.
"""
from __future__ import annotations

import json
import re

import numpy as np
import pandas as pd
import yaml

from common import DATA, OUT, load_config
from references import REF, write_used
from rockchar import C_TO_CO2, biochar_carbon_frac, f_perm

SRC = DATA / "cdr_options.yaml"
DEST = OUT / "cdr_options.json"
KINDS = ("removal", "avoided emission", "both")
VERDICTS = ("fits", "conditional", "poor fit", "open")     # "open" is for the reference option, which the model itself studies
WORDS = ("name", "short", "lasts", "base", "why", "what")
CLASS_T = (400.0, 525.0, 650.0)         # one temperature inside each pyrolysis class of Woolf et al. (2021), for the check of table 2
ALLOWED_IN_WORDS = ("CO2", "A40")       # the only places where a digit may stand in the words of an option
HORIZON = 100                           # years over which the persistence of biochar carbon is counted


def load() -> dict:
    return yaml.safe_load(SRC.read_text(encoding="utf-8"))


def check(d) -> None:
    """Stop if the data file breaks its own rules."""
    ev, bad = d["evidence"], []
    for k, e in ev.items():
        if e.get("ref") not in REF:
            bad.append(f"evidence {k}: source {e.get('ref')!r} is not in models/references.py")
        bad += [f"evidence {k}: no {f}" for f in ("unit", "what", "read") if not e.get(f)]
        if "low" in e and "high" in e and e["low"] > e["high"]:
            bad.append(f"evidence {k}: low above high")
    ids = [o["id"] for o in d["options"]]
    if len(ids) != len(set(ids)):
        bad.append("option ids are not unique")
    for o in d["options"] + [dict(d["case_study"], id="case study", kind="removal", verdict="fits", zones=[], caveats=[])]:
        if o["kind"] not in KINDS or o["verdict"] not in VERDICTS:
            bad.append(f"option {o['id']}: unknown kind or verdict")
        bad += [f"option {o['id']}: zone {z} is not defined" for z in o["zones"] if z not in d["zones"]]
        bad += [f"option {o['id']}: evidence {k} is not defined" for k in o["evidence"] if k not in ev]
        bad += [f"option {o['id']}: source {r} is not in models/references.py" for r in o["refs"] if r not in REF]
        words = " ".join([str(o.get(f, "")) for f in WORDS] + list(o["caveats"]))
        for a in ALLOWED_IN_WORDS:
            words = words.replace(a, "")
        if re.search(r"\d", words):
            bad.append(f"option {o['id']}: a figure is typed into the words; figures belong in the evidence")
    if bad:
        raise SystemExit("cdr_options: data/cdr_options.yaml breaks its rules:\n  " + "\n  ".join(bad))


# ----------------------------------------------------------------------------------------- biochar from wood
def biochar_yield(t_c, lignin_pct, kelvin=False):
    """Dry, ash-free biochar per unit of dry, ash-free feedstock: Woolf et al. (2021) eq 3. With kelvin=True the
    temperature is read as the supporting information of the source regression prints it (ASSUMPTIONS A40)."""
    t = np.asarray(t_c, dtype=float) + (273.15 if kelvin else 0.0)
    return 0.1261 + 0.5391 * np.exp(-0.004 * t) + 0.002733 * float(lignin_pct)


def biochar_fc(t_c, ash, lignin_pct, kelvin=False) -> float:
    """Organic carbon fraction of dry biochar from eq 1 to 4 of the same paper (ash is conserved in the kiln)."""
    y = biochar_yield(t_c, lignin_pct, kelvin)
    return float(biochar_carbon_frac(t_c, ash / (ash + y * (1.0 - ash))))


def yield_check(ev) -> dict:
    """Both readings of eq 3 against the paper's own table 2, for wood (little ash) and rice residues (much ash)."""
    out = {}
    for name, ash, lig, tab in (("wood", "wood_ash_frac", "wood_lignin_pct", (0.70, 0.77, 0.81)),
                                ("rice residues", "rice_ash_frac", "rice_lignin_pct", (0.46, 0.48, 0.48))):
        row = {"table": list(tab)}
        for label, k in (("celsius", False), ("kelvin", True)):
            calc = [biochar_fc(t, ev[ash]["value"], ev[lig]["value"], k) for t in CLASS_T]
            row[label] = [round(x, 3) for x in calc]
            row[label + "_mean_gap"] = round(float(np.mean([abs(c - t) for c, t in zip(calc, tab)])), 3)
        out[name] = row
    return out


def stored_per_t_wood(ev, t_c, soil_t, kelvin=False):
    """t CO2 still held after HORIZON years in the biochar made from one tonne of dry wood (gross: no process emissions)."""
    ash = ev["wood_ash_frac"]["value"]
    carbon = (1.0 - ash) * biochar_yield(t_c, ev["wood_lignin_pct"]["value"], kelvin) * biochar_carbon_frac(t_c, 0.0)
    return carbon * f_perm(t_c, soil_t, HORIZON) * C_TO_CO2


def _find(cfg, key):
    if isinstance(cfg, dict):
        if key in cfg:
            return cfg[key]
        for v in cfg.values():
            hit = _find(v, key)
            if hit is not None:
                return hit
    return None


def r6(x) -> float:
    return float(f"{float(x):.6g}")


# ----------------------------------------------------------------------------------------- factors
def factors(d) -> dict:
    ev = d["evidence"]

    def v(k, f="value"):
        return float(ev[k][f])

    kiln = _find(load_config(with_overrides=False), "biochar_pyrolysis_c")
    table = pd.read_csv(DATA / "andosol_parameters.csv")
    soil = table[table.parameter == "Soil temperature"].iloc[0]
    carbon = table[table.parameter == "Organic carbon"].iloc[0]
    tt, ss = np.meshgrid(np.arange(float(kiln["low"]), float(kiln["high"]) + 0.5, 1.0),
                         np.arange(float(soil.low), float(soil.high) + 0.01, 0.5))
    per_t = {k: stored_per_t_wood(ev, tt, ss, k) for k in (False, True)}
    left = f_perm(tt, ss, HORIZON)
    wood_c = (1.0 - v("wood_ash_frac")) * v("wood_c_daf") * C_TO_CO2
    fall = v("peat_rewet_meta_c") * C_TO_CO2
    released = v("smg_geothermal_co2_t_day") * 365.0
    f = {
        "c_to_co2": C_TO_CO2, "horizon_yr": HORIZON,
        "kiln_c": [float(kiln["low"]), float(kiln["high"])], "soil_c": [float(soil.low), float(soil.high)],
        "biochar_per_t": [per_t[True].min(), per_t[False].max()],
        "biochar_per_t_celsius": [per_t[False].min(), per_t[False].max()],
        "biochar_per_t_kelvin": [per_t[True].min(), per_t[True].max()],
        "biochar_share_of_wood_c": [per_t[True].min() / wood_c, per_t[False].max() / wood_c],
        "biochar_left": [left.min(), left.max()],
        "peat": [fall - v("peat_rewetted_co2e", "ch4"), v("peat_drained_grass_poor_co2e") - v("peat_rewetted_co2e")],
        "peat_worst": fall - v("peat_rewetted_co2e", "ch4_high"),
        "forest_plan": v("nf_c_increment_hierro", "low") * C_TO_CO2,
        "forest_upper": v("nf_c_increment_hierro", "high") * C_TO_CO2,
        "forest_years": [v("nf_tree_c", "low") / v("nf_c_increment_hierro", "low"), v("nf_tree_c", "high") / v("nf_c_increment_hierro", "low")],
        "cryptomeria": [(v("az_cryptomeria_c_rate") - v("az_cryptomeria_c_rate", "sd")) * C_TO_CO2,
                        (v("az_cryptomeria_c_rate") + v("az_cryptomeria_c_rate", "sd")) * C_TO_CO2],
        "cryptomeria_mean": v("az_cryptomeria_c_rate") * C_TO_CO2,
        "pasture_soc": [v("grass_soc_improved", "low") * C_TO_CO2, v("grass_soc_improved", "high") * C_TO_CO2],
        "pasture_soc_grazing": v("grass_soc_improved", "grazing") * C_TO_CO2,
        "andosol_org_c_pct": [float(carbon.low), float(carbon.high)], "andosol_org_c_typical_pct": float(carbon.value),
        "trees": [(v("silvopasture_biomass_c", "low") + v("silvopasture_biomass_c", "below_low")) * C_TO_CO2,
                  (v("silvopasture_biomass_c", "high") + v("silvopasture_biomass_c", "below_high")) * C_TO_CO2],
        "trees_soil": [v("silvopasture_soc", "low") * C_TO_CO2, v("silvopasture_soc", "high") * C_TO_CO2],
        "hedgerow_km": [(v("hedgerow_biomass_c_km", "low") + v("hedgerow_biomass_c_km", "below_low")) * C_TO_CO2,
                        (v("hedgerow_biomass_c_km", "high") + v("hedgerow_biomass_c_km", "below_high")) * C_TO_CO2],
        "geo_released_t": released,
        "geo_at_icelandic_share_t": released * v("hellisheidi_injection", "share_of_plant"),
        "geo_mineral": [v("mineralised_fraction_sites", "low"), v("mineralised_fraction_sites", "high")],
        "yardstick_t": v("az_ghg_2024_mt") * 1e6, "land_sink_t": -v("az_lulucf_2024_t"),
    }
    return {k: ([r6(x) for x in val] if isinstance(val, list) else r6(val)) for k, val in f.items()}


# ----------------------------------------------------------------------------------------- the area tool
def tool(d, f) -> dict:
    ev = d["evidence"]
    wood = float(ev["smg_pittosporum_agb_t_yr"]["value"])
    share = float(ev["hellisheidi_injection"]["share_of_plant"])
    return {
        "yardstick_t": f["yardstick_t"],
        "inputs": [
            {"id": "peat_ha", "label": "Degraded upland peat rewetted", "unit": "ha", "min": 0, "max": int(ev["smg_graminhais_peat_ha"]["value"]),
             "step": 1, "default": int(ev["smg_peat_restored_ha"]["low"])},
            {"id": "block_ha", "label": "A block of pasture to plan", "unit": "ha", "min": 0, "max": 5000, "step": 50, "default": 1000},
            {"id": "forest_pct", "label": "Share of the block turned into native forest", "unit": "%", "min": 0, "max": 100, "step": 5, "default": 10},
            {"id": "trees_pct", "label": "Share of the block planted with trees and still grazed", "unit": "%", "min": 0, "max": 100, "step": 5, "default": 20},
            {"id": "wood_pct", "label": "Share of the yearly Pittosporum growth made into biochar", "unit": "%", "min": 0, "max": 100, "step": 5, "default": 25},
            {"id": "geo_pct", "label": "Share of the geothermal plants' CO2 injected into basalt", "unit": "%", "min": 0, "max": 100, "step": 1,
             "default": int(round(share * 100))},
        ],
        # quantity = the named quantity times `scale`; result = quantity times `low` and `high` (t CO2 or CO2e a year)
        "rows": [
            {"id": "peat", "option": "peat", "quantity": "peat_ha", "scale": 1.0, "unit": "ha", "low": f["peat"][0], "high": f["peat"][1]},
            {"id": "forest", "option": "native_forest", "quantity": "forest_ha", "scale": 1.0, "unit": "ha", "low": f["forest_plan"], "high": f["forest_upper"]},
            {"id": "trees", "option": "trees_pasture", "quantity": "trees_ha", "scale": 1.0, "unit": "ha", "low": f["trees"][0], "high": f["trees"][1]},
            {"id": "soc", "option": "pasture_soc", "quantity": "open_ha", "scale": 1.0, "unit": "ha", "low": f["pasture_soc"][0], "high": f["pasture_soc"][1]},
            {"id": "biochar", "option": "biochar", "quantity": "wood_pct", "scale": wood / 100.0, "unit": "t dry wood", "low": f["biochar_per_t"][0],
             "high": f["biochar_per_t"][1]},
            {"id": "geo", "option": "geo_co2", "quantity": "geo_pct", "scale": f["geo_released_t"] / 100.0, "unit": "t CO2 injected",
             "low": f["geo_mineral"][0], "high": 1.0},
        ],
    }


def tool_rows(t, state=None) -> list:
    """The table of the area tool for one setting of the sliders; the page's script repeats exactly this arithmetic."""
    s = {i["id"]: i["default"] for i in t["inputs"]}
    s.update(state or {})
    if s["forest_pct"] + s["trees_pct"] > 100:
        raise ValueError("the shares of the pasture block add up to more than the block")
    s["forest_ha"] = s["block_ha"] * s["forest_pct"] / 100.0
    s["trees_ha"] = s["block_ha"] * s["trees_pct"] / 100.0
    s["open_ha"] = s["block_ha"] - s["forest_ha"] - s["trees_ha"]
    rows = []
    for r in t["rows"]:
        q = s[r["quantity"]] * r["scale"]
        rows.append({"id": r["id"], "option": r["option"], "quantity": r6(q), "unit": r["unit"], "low": r6(q * r["low"]), "high": r6(q * r["high"]),
                     "pct_low": r6(100.0 * q * r["low"] / t["yardstick_t"]), "pct_high": r6(100.0 * q * r["high"] / t["yardstick_t"])})
    return rows


# ----------------------------------------------------------------------------------------- case study
def case(d, f) -> dict:
    ev = d["evidence"]
    peat, laurel = ev["smg_peat_restored_ha"], ev["smg_laurel_restored_ha"]
    ter = float(ev["ter_peat_degraded_ha"]["value"])
    wood = {k: float(ev[k + "_pittosporum_agb_t_yr"]["value"]) for k in ("smg", "ter", "gra")}
    out = {
        "peat_restored_t": [peat["low"] * f["peat"][0], peat["high"] * f["peat"][1]], "peat_restored_worst_t": peat["high"] * f["peat_worst"],
        "peat_terceira_t": [ter * f["peat"][0], ter * f["peat"][1]], "peat_terceira_worst_t": ter * f["peat_worst"],
        "forest_if_pasture_plan_t": [laurel["low"] * f["forest_plan"], laurel["high"] * f["forest_plan"]],
        "forest_if_pasture_upper_t": laurel["high"] * f["forest_upper"],
        "biochar_smg_t": [wood["smg"] * f["biochar_per_t"][0], wood["smg"] * f["biochar_per_t"][1]],
        "biochar_three_islands_t": [sum(wood.values()) * f["biochar_per_t"][0], sum(wood.values()) * f["biochar_per_t"][1]],
        "geo_t": [f["geo_at_icelandic_share_t"], f["geo_released_t"]],
    }
    out = {k: ([r6(x) for x in val] if isinstance(val, list) else r6(val)) for k, val in out.items()}
    out["pct_of_yardstick"] = {k: ([r6(100.0 * x / f["yardstick_t"]) for x in val] if isinstance(val, list) else r6(100.0 * val / f["yardstick_t"]))
                               for k, val in out.items()}
    return out


def build() -> dict:
    d = load()
    check(d)
    f = factors(d)
    t = tool(d, f)
    return {"meta": dict(d["meta"], note="Desk screening from published sources; not measured, not creditable, not part of the enhanced "
                                         "weathering model. Figures are ranges; rows of different kind or durability are never added up."),
            "zones": d["zones"], "options": d["options"], "not_screened": d["not_screened"], "case_study": d["case_study"],
            "factors": f, "yield_check": yield_check(d["evidence"]), "case": case(d, f), "tool": t, "default_rows": tool_rows(t),
            "evidence": d["evidence"]}


def main() -> None:
    out = build()
    DEST.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    n = write_used(DATA / "references_used.csv")
    f = out["factors"]
    print(f"Other options: {len(out['options'])} options, {len(out['evidence'])} evidence entries, {n} references listed. "
          f"Biochar {f['biochar_per_t'][0]:.2f} to {f['biochar_per_t'][1]:.2f} t CO2 per t dry wood; peat {f['peat'][0]:.1f} to {f['peat'][1]:.1f} "
          f"t CO2e/ha/yr avoided (worst case {f['peat_worst']:.1f}); yield check {out['yield_check']['rice residues']}")


if __name__ == "__main__":
    main()
