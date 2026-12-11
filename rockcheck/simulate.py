"""Batch weathering simulator built on PHREEQC (through phreeqpython).

What it does: dissolves the reactive minerals of a feedstock in one kilogram of
soil water that stays open to soil air at a fixed CO2 partial pressure, and
tracks pH, alkalinity, dissolved inorganic carbon (DIC) and cations over time.

Kinetics: rate = SA * (k_acid * aH^n + k_neutral + k_base * aH^n_base), with the
rate constants, activation energies and reaction orders of Palandri and Kharaka
(2004). Surface area is geometric, 6 / (density * diameter) times a roughness
factor, and shrinks with the remaining mass to the power 2/3 (shrinking sphere).

It is a first-pass, closed-beaker model. It gives an upper bound on CO2 taken
up as dissolved bicarbonate, before any of the losses listed in NOT_MODELLED.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from .constants import DAYS_PER_MONTH, M_CO2, SECONDS_PER_DAY
from .minerals import Phase, rate_params

ENGINE = "PHREEQC via phreeqpython"
DATABASE = "phreeqc.dat"

NOT_MODELLED = [
    "Cation sorption: Ca, Mg, Na and K held on soil exchange sites instead of staying in solution with bicarbonate.",
    "Secondary minerals: clays, Al and Fe oxides and carbonates that take up cations or alkalinity (only amorphous silica may form here).",
    "Plant uptake of Ca, Mg and K and the acidity that roots release in exchange.",
    "Non-carbonic acids produced during the run: nitrification of fertiliser, organic acids, sulfur oxidation.",
    "Water flow: leaching, drainage rate, preferential flow, wetting and drying. This is one closed beaker of water.",
    "Losses downstream: CO2 degassing and carbonate precipitation in groundwater, rivers and the ocean.",
    "Soil buffering of pH. In a real soil the solid phase, not the rock, sets the pH for a long time.",
    "Surface ageing: coatings, passivating layers and the fall of rates from laboratory to field.",
    "A particle size distribution. One diameter stands for the whole product.",
    "Glass. No basaltic glass rate constants could be fetched, so glass is treated as inert.",
    "Approach to equilibrium of the primary minerals (no affinity term). Rates are far-from-equilibrium rates.",
    "Aluminium and iron chemistry. Al and Fe are assumed to stay in secondary solids and never enter solution.",
    "Seasonal change in temperature, moisture and soil CO2.",
]

NEXT_STEPS = (
    "Next steps: a batch model cannot say where the alkalinity goes. RockCheck's Soil column tab adds water "
    "flow and cation exchange in a simple column. Research-grade reactive transport needs a tool such as "
    "SCEPTER (Kanzaki et al. 2022; source public under the GNU GPL v3) or MIN3P (executable sent on request "
    "from min3p.com; its licence terms come with the download and have to be checked before use). "
    "See docs/models.md."
)


@dataclass
class SimulationInputs:
    phases: List[Phase]
    application_rate_t_ha: float = 20.0
    particle_diameter_um: float = 50.0
    soil_ph: float = 5.5
    pco2_uatm: float = 4000.0
    temp_c: float = 15.0
    water_rock_ratio: float = 500.0  # kg water per kg rock
    duration_days: float = 365.0
    n_steps: int = 73
    roughness: float = 1.0
    theoretical_potential_t_per_t: Optional[float] = None  # bicarbonate upper bound, for comparison only

    def validate(self) -> None:
        if not 3.0 <= self.soil_ph <= 9.0:
            raise ValueError("Soil water pH must be between 3 and 9")
        if not 100.0 <= self.pco2_uatm <= 200000.0:
            raise ValueError("pCO2 must be between 100 and 200,000 uatm")
        if not 0.0 < self.temp_c <= 50.0:
            raise ValueError("Temperature must be above 0 and at most 50 C")
        if self.water_rock_ratio <= 0 or self.duration_days <= 0 or self.application_rate_t_ha <= 0:
            raise ValueError("Water to rock ratio, duration and application rate must be positive")
        if self.particle_diameter_um <= 0 or self.roughness <= 0:
            raise ValueError("Particle diameter and roughness must be positive")
        if self.n_steps < 2:
            raise ValueError("Need at least 2 output steps")


@dataclass
class SimulationResult:
    timeseries: pd.DataFrame
    summary: Dict[str, float]
    milestones: pd.DataFrame
    phase_table: pd.DataFrame
    assumptions: List[str]
    not_modelled: List[str] = field(default_factory=lambda: list(NOT_MODELLED))
    next_steps: str = NEXT_STEPS
    phreeqc_input: str = ""
    engine: str = ENGINE


def geometric_surface_area(diameter_um: float, density_g_cm3: float, roughness: float = 1.0) -> float:
    """Specific surface area in m2/g of spheres: 6 / (density * diameter) * roughness."""
    return 6.0 / (density_g_cm3 * 1.0e6 * diameter_um * 1.0e-6) * roughness


def water_rock_ratio_from_drainage(drainage_mm: float, application_rate_t_ha: float) -> float:
    """kg of water per kg of rock if a given depth of water passes the rock: 1 mm on 1 ha is 10 t."""
    return drainage_mm * 10.0 / application_rate_t_ha


_RATE_BASIC = """  -start
  10 if (M <= 0) then goto 200
  20 sa = PARM(1) * M0 * (M / M0)^(2/3)
  30 r_gas = 8.314462618e-3
  40 tfac = 1 / TK - 1 / 298.15
  50 ah = ACT("H+")
  60 k_a = 10^PARM(2) * EXP(-PARM(3) / r_gas * tfac) * ah^PARM(4)
  70 k_n = 10^PARM(5) * EXP(-PARM(6) / r_gas * tfac)
  80 k_b = 10^PARM(7) * EXP(-PARM(8) / r_gas * tfac) * ah^PARM(9)
  90 moles = sa * (k_a + k_n + k_b) * TIME
  100 if (moles > M) then moles = M
  200 SAVE moles
  -end"""


def _parms(phase: Phase, sa_m2_per_mol: float) -> List[float]:
    p = rate_params(phase.rate_key)
    none = -99.0  # 10^-99 switches a mechanism off
    return [
        sa_m2_per_mol,
        p.log_k_acid if p.log_k_acid is not None else none,
        p.ea_acid if p.ea_acid is not None else 0.0,
        p.n_acid if p.n_acid is not None else (1.0 if p.log_k_acid is not None else 0.0),
        p.log_k_neutral if p.log_k_neutral is not None else none,
        p.ea_neutral if p.ea_neutral is not None else 0.0,
        p.log_k_base if p.log_k_base is not None else none,
        p.ea_base if p.ea_base is not None else 0.0,
        p.n_base if p.n_base is not None else 0.0,
    ]


def _engine():
    try:
        from phreeqpython import PhreeqPython
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "phreeqpython is not installed. Install it with 'pip install phreeqpython'. "
            "A Reaktoro fallback was planned but is not implemented (see DECISIONS.md)."
        ) from exc
    return PhreeqPython(database=DATABASE)


def _selected(pp, text: str) -> pd.DataFrame:
    pp.ip.run_string(text)
    arr = pp.ip.get_selected_output_array()
    cols = [re.sub(r"\((mol|eq)/kgw\)$", "", str(c)) for c in arr[0]]
    return pd.DataFrame(arr[1:], columns=cols)


def co2_water_ph(pco2_uatm: float, temp_c: float, pp=None) -> float:
    """pH of pure water in equilibrium with CO2 at the given partial pressure."""
    pp = pp or _engine()
    log_p = math.log10(pco2_uatm * 1.0e-6)
    text = (
        "SOLUTION 1\n  temp %.3f\n  pH 7\n  water 1\nEQUILIBRIUM_PHASES 1\n  CO2(g) %.5f 10\n"
        "SELECTED_OUTPUT 1\n  -reset false\n  -ph true\nEND\n" % (temp_c, log_p)
    )
    return float(_selected(pp, text)["pH"].iloc[-1])


def build_input(inputs: SimulationInputs, ph_co2_water: float) -> (str, List[Phase], pd.DataFrame):
    """PHREEQC input text for the run, the phases that react, and a table describing them."""
    log_p = math.log10(inputs.pco2_uatm * 1.0e-6)
    rock_g = 1000.0 / inputs.water_rock_ratio  # g rock per kg water
    reactive = [p for p in inputs.phases if p.reactive and p.wt_pct > 0 and sum(p.release.values()) > 0]

    balance_ion = "Cl" if inputs.soil_ph <= ph_co2_water else "Na"
    lines = [
        "TITLE RockCheck batch weathering run",
        "SOLUTION 1 soil water",
        "  temp %.3f" % inputs.temp_c,
        "  pH %.3f" % inputs.soil_ph,
        "  units mol/kgw",
        "  C(4) 1.0e-3 CO2(g) %.5f" % log_p,
        "  %s 1.0e-6 charge" % balance_ion,
        "  water 1",
        "SELECTED_OUTPUT 1",
        "  -reset false",
        "  -time true",
        "  -ph true",
        "  -alkalinity true",
        "  -totals C(4) Ca Mg Na K Si Cl",
        "  -saturation_indices Calcite SiO2(a) Chalcedony",
    ]
    if reactive:
        lines.append("  -kinetic_reactants " + " ".join("Phase%d" % (i + 1) for i in range(len(reactive))))
    lines.append("END")
    if reactive:
        lines.append("RATES")
        for i in range(len(reactive)):
            lines.append("Phase%d" % (i + 1))
            lines.append(_RATE_BASIC)
    lines += ["USE solution 1", "EQUILIBRIUM_PHASES 1", "  CO2(g) %.5f 10" % log_p, "  SiO2(a) 0 0"]
    rows = []
    if reactive:
        lines.append("KINETICS 1")
        for i, p in enumerate(reactive):
            m0 = rock_g * p.wt_pct / 100.0 / p.molar_mass
            ssa = geometric_surface_area(inputs.particle_diameter_um, p.density, inputs.roughness)
            sa_per_mol = ssa * p.molar_mass
            formula = " ".join("%s %.6f" % (ox, n) for ox, n in p.release.items() if n > 0)
            lines += [
                "Phase%d" % (i + 1),
                "  -formula %s" % formula,
                "  -m0 %.8e" % m0,
                "  -m %.8e" % m0,
                "  -parms " + " ".join("%.6g" % v for v in _parms(p, sa_per_mol)),
                "  -tol 1e-10",
            ]
            rows.append(
                {
                    "phase": p.name,
                    "wt_pct": p.wt_pct,
                    "rate_constants": p.rate_key,
                    "molar_mass_g_mol": round(p.molar_mass, 2),
                    "density_g_cm3": round(p.density, 3),
                    "surface_area_m2_g": round(ssa, 4),
                    "initial_mol_per_kgw": m0,
                    "releases": formula,
                }
            )
        lines += [
            "  -steps %.1f in %d steps" % (inputs.duration_days * SECONDS_PER_DAY, inputs.n_steps),
            "  -cvode true",
            "INCREMENTAL_REACTIONS true",
        ]
    lines.append("END")
    return "\n".join(lines) + "\n", reactive, pd.DataFrame(rows)


def run_simulation(inputs: SimulationInputs) -> SimulationResult:
    """Run the batch simulation and return time series, milestones and assumptions."""
    inputs.validate()
    pp = _engine()
    ph_eq = co2_water_ph(inputs.pco2_uatm, inputs.temp_c, pp)
    text, reactive, phase_table = build_input(inputs, ph_eq)
    raw = _selected(pp, text)
    if not reactive:
        raise ValueError("None of the phases has rate constants and releasable cations, so nothing can dissolve.")

    raw = raw.apply(pd.to_numeric, errors="coerce")
    for si_col in ("si_Calcite", "si_SiO2(a)", "si_Chalcedony"):
        raw.loc[raw[si_col] < -900, si_col] = np.nan  # PHREEQC writes -999.999 when an element is absent
    first = raw.iloc[0]
    run = raw.iloc[1:].reset_index(drop=True)
    # the first row is the initial solution; batch rows follow
    t_days = np.concatenate([[0.0], run["time"].to_numpy() / SECONDS_PER_DAY])

    def col(name: str) -> np.ndarray:
        return np.concatenate([[first[name]], run[name].to_numpy()])

    ph = col("pH")
    alk = col("Alk")
    dic = col("C(4)")
    ca, mg, na, k, si = col("Ca"), col("Mg"), col("Na"), col("K"), col("Si")
    cation_eq = 2 * (ca - ca[0]) + 2 * (mg - mg[0]) + (na - na[0]) + (k - k[0])
    d_dic = dic - dic[0]
    wr = inputs.water_rock_ratio
    co2_kg_per_t = d_dic * M_CO2 * wr  # g CO2 per kg rock = kg per t
    co2_t_per_ha = co2_kg_per_t / 1000.0 * inputs.application_rate_t_ha

    ts = pd.DataFrame(
        {
            "time_days": t_days,
            "time_months": t_days / DAYS_PER_MONTH,
            "pH": ph,
            "alkalinity_meq_kgw": alk * 1000.0,
            "DIC_mmol_kgw": dic * 1000.0,
            "Ca_mmol_kgw": ca * 1000.0,
            "Mg_mmol_kgw": mg * 1000.0,
            "Na_mmol_kgw": na * 1000.0,
            "K_mmol_kgw": k * 1000.0,
            "Si_mmol_kgw": si * 1000.0,
            "cation_charge_released_meq_kgw": cation_eq * 1000.0,
            "CO2_uptake_mmol_kgw": d_dic * 1000.0,
            "CO2_uptake_kg_per_t_rock": co2_kg_per_t,
            "CO2_uptake_t_per_ha": co2_t_per_ha,
            "SI_calcite": col("si_Calcite"),
            "SI_amorphous_silica": col("si_SiO2(a)"),
        }
    )
    dissolved_cols = []
    for i, p in enumerate(reactive):
        name = "k_Phase%d" % (i + 1)
        m0 = float(phase_table["initial_mol_per_kgw"].iloc[i])
        remaining = np.concatenate([[m0], run[name].to_numpy()])
        cname = "dissolved_pct: %s" % p.name
        ts[cname] = 100.0 * (1.0 - remaining / m0)
        dissolved_cols.append(cname)

    months = [m for m in (1, 6, 12) if m * DAYS_PER_MONTH <= inputs.duration_days + 1.0]
    rows = []
    for m in months:
        day = min(m * DAYS_PER_MONTH, inputs.duration_days)
        row = {"month": m}
        for c in ("pH", "alkalinity_meq_kgw", "DIC_mmol_kgw", "Ca_mmol_kgw", "Mg_mmol_kgw", "cation_charge_released_meq_kgw", "CO2_uptake_kg_per_t_rock", "CO2_uptake_t_per_ha", "SI_calcite"):
            row[c] = float(np.interp(day, ts["time_days"], ts[c]))
        rows.append(row)
    milestones = pd.DataFrame(rows)

    final = ts.iloc[-1]
    summary = {
        "initial_pH": float(ph[0]),
        "pH_of_CO2_water": ph_eq,
        "initial_alkalinity_meq_kgw": float(alk[0] * 1000.0),
        "final_pH": float(final["pH"]),
        "final_alkalinity_meq_kgw": float(final["alkalinity_meq_kgw"]),
        "final_DIC_mmol_kgw": float(final["DIC_mmol_kgw"]),
        "cation_charge_released_meq_kgw": float(final["cation_charge_released_meq_kgw"]),
        "CO2_uptake_kg_per_t_rock": float(final["CO2_uptake_kg_per_t_rock"]),
        "CO2_uptake_t_per_ha": float(final["CO2_uptake_t_per_ha"]),
        "mol_CO2_per_eq_cation": float(d_dic[-1] / cation_eq[-1]) if cation_eq[-1] > 0 else float("nan"),
        "max_SI_calcite": float(np.nanmax(ts["SI_calcite"])) if ts["SI_calcite"].notna().any() else float("nan"),
        "rock_g_per_kg_water": 1000.0 / wr,
    }
    if inputs.theoretical_potential_t_per_t:
        summary["pct_of_theoretical_potential"] = 100.0 * summary["CO2_uptake_kg_per_t_rock"] / (inputs.theoretical_potential_t_per_t * 1000.0)

    inert = [p for p in inputs.phases if p not in reactive and p.wt_pct > 0]
    acid_note = (
        "The starting pH %.2f is below the pH of pure water at this pCO2 (%.2f), so a strong acid (written as HCl) "
        "supplies the difference. It stands for non-carbonic acidity." % (inputs.soil_ph, ph_eq)
        if inputs.soil_ph <= ph_eq
        else "The starting pH %.2f is above the pH of pure water at this pCO2 (%.2f), so background alkalinity "
        "(written as NaHCO3) supplies the difference." % (inputs.soil_ph, ph_eq)
    )
    assumptions = [
        "Engine: %s with the %s database." % (ENGINE, DATABASE),
        "One closed batch of 1 kg water with %.2f g rock (water to rock ratio %g), %.0f days at %.1f C." % (1000.0 / wr, wr, inputs.duration_days, inputs.temp_c),
        "The water stays in equilibrium with soil air at a fixed pCO2 of %g uatm for the whole run." % inputs.pco2_uatm,
        acid_note,
        "The pH is free to drift as the rock dissolves; the soil does not buffer it.",
        "Rates: Palandri and Kharaka (2004) acid, neutral and base mechanisms with Arrhenius temperature correction, no affinity term.",
        "Surface area: geometric, spheres of %g um, roughness factor %g, shrinking with remaining mass to the power 2/3." % (inputs.particle_diameter_um, inputs.roughness),
        "Each mineral releases Ca, Mg, Na, K and Si in formula proportions. Al and Fe are assumed to stay in secondary solids.",
        "Only amorphous silica may precipitate. Calcite is not allowed to form; its saturation index is reported as a flag.",
        "CO2 uptake is the rise in dissolved inorganic carbon, all of which comes from the soil air. It is an upper bound before losses.",
        "Per hectare figures multiply the per tonne result by the application rate of %g t/ha. They assume every tonne sees the same water." % inputs.application_rate_t_ha,
    ]
    if inert:
        assumptions.append("Treated as inert (no rate constants, or no Ca, Mg, Na or K): " + ", ".join("%s %.1f%%" % (p.name, p.wt_pct) for p in inert) + ".")
    if summary["max_SI_calcite"] > 0:
        assumptions.append("Calcite became supersaturated (SI up to %.2f). In a real soil some of this carbon would precipitate as carbonate, which holds half as much CO2 per cation." % summary["max_SI_calcite"])

    return SimulationResult(
        timeseries=ts,
        summary=summary,
        milestones=milestones,
        phase_table=phase_table.drop(columns=["initial_mol_per_kgw"]),
        assumptions=assumptions,
        phreeqc_input=text,
    )
