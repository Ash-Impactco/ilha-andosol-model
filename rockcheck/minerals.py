"""Mineral properties shared by the reactivity score and the simulator.

Rate constants: Palandri and Kharaka (2004), USGS Open-File Report 2004-1068,
read from data/rate_constants.csv. Molar volumes: Robie and Hemingway (1995),
USGS Bulletin 2131, read from data/minerals.csv. Molar masses are computed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import pandas as pd

from .constants import OXIDE_MASS, R_KJ, T_REF_K, oxide_sum_mass
from .data import get_feedstock, get_measured_minerals, load_minerals, load_rate_constants
from .norm import Norm, cipw_norm

RELEASE_OXIDES = ["CaO", "MgO", "Na2O", "K2O", "SiO2"]

# Formula of each reference mineral as a sum of oxides, used for molar mass.
_FULL_OXIDES = {
    "albite": {"Na2O": 0.5, "Al2O3": 0.5, "SiO2": 3},
    "anorthite": {"CaO": 1, "Al2O3": 1, "SiO2": 2},
    "k_feldspar": {"K2O": 0.5, "Al2O3": 0.5, "SiO2": 3},
    "quartz": {"SiO2": 1},
    "forsterite": {"MgO": 2, "SiO2": 1},
    "fayalite": {"FeO": 2, "SiO2": 1},
    "diopside": {"CaO": 1, "MgO": 1, "SiO2": 2},
    "hedenbergite": {"CaO": 1, "FeO": 1, "SiO2": 2},
    "augite": {"CaO": 1, "MgO": 1, "SiO2": 2},
    "enstatite": {"MgO": 1, "SiO2": 1},
    "ferrosilite": {"FeO": 1, "SiO2": 1},
    "wollastonite": {"CaO": 1, "SiO2": 1},
    "calcite": {"CaO": 1, "CO2": 1},
}


def reference_molar_mass(mineral: str) -> float:
    return oxide_sum_mass(_FULL_OXIDES[mineral])


def reference_density(mineral: str) -> float:
    """Density in g/cm3 = computed molar mass / tabulated molar volume."""
    df = load_minerals().set_index("mineral")
    return reference_molar_mass(mineral) / float(df.loc[mineral, "molar_volume_cm3_mol"])


@dataclass
class RateParams:
    mineral: str
    log_k_acid: Optional[float]
    ea_acid: Optional[float]
    n_acid: Optional[float]
    log_k_neutral: Optional[float]
    ea_neutral: Optional[float]
    log_k_base: Optional[float]
    ea_base: Optional[float]
    n_base: Optional[float]
    table: str


def _opt(v) -> Optional[float]:
    return None if v is None or pd.isna(v) else float(v)


def rate_params(mineral: str) -> Optional[RateParams]:
    """Rate parameters for a mineral, or None if the table has no numbers for it."""
    df = load_rate_constants().set_index("mineral")
    if mineral not in df.index:
        return None
    r = df.loc[mineral]
    p = RateParams(
        mineral,
        _opt(r["log_k_acid"]),
        _opt(r["Ea_acid_kJ_mol"]),
        _opt(r["n_acid"]),
        _opt(r["log_k_neutral"]),
        _opt(r["Ea_neutral_kJ_mol"]),
        _opt(r["log_k_base"]),
        _opt(r["Ea_base_kJ_mol"]),
        _opt(r["n_base"]),
        "" if pd.isna(r["pk_table"]) else str(r["pk_table"]),
    )
    if p.log_k_acid is None and p.log_k_neutral is None and p.log_k_base is None:
        return None
    return p


def _arrhenius(log_k25: float, ea_kj: float, temp_k: float) -> float:
    return 10.0 ** log_k25 * math.exp(-ea_kj / R_KJ * (1.0 / temp_k - 1.0 / T_REF_K))


def dissolution_rate(mineral: str, ph: float, temp_c: float = 25.0) -> Optional[float]:
    """Far-from-equilibrium dissolution rate in mol per m2 per second.

    rate = k_acid * aH^n_acid + k_neutral + k_base * aH^n_base, each k corrected
    from 25 C with its Arrhenius activation energy (Palandri and Kharaka 2004).
    Returns None when no parameters are available.
    """
    p = rate_params(mineral)
    if p is None:
        return None
    temp_k = temp_c + 273.15
    a_h = 10.0 ** (-ph)
    rate = 0.0
    if p.log_k_acid is not None:
        rate += _arrhenius(p.log_k_acid, p.ea_acid, temp_k) * a_h ** (p.n_acid if p.n_acid is not None else 1.0)
    if p.log_k_neutral is not None:
        rate += _arrhenius(p.log_k_neutral, p.ea_neutral, temp_k)
    if p.log_k_base is not None:
        rate += _arrhenius(p.log_k_base, p.ea_base, temp_k) * a_h ** p.n_base
    return rate


def plagioclase_rate_key(an_fraction: float) -> str:
    """Name of the plagioclase rate entry for a molar anorthite fraction (standard An ranges)."""
    an = 100.0 * an_fraction
    if an < 10:
        return "albite"
    if an < 30:
        return "oligoclase"
    if an < 50:
        return "andesine"
    if an < 70:
        return "labradorite"
    if an < 90:
        return "bytownite"
    return "anorthite"


@dataclass
class Phase:
    """One mineral in a feedstock, ready for scoring or simulation."""

    name: str
    wt_pct: float
    rate_key: Optional[str] = None  # entry in rate_constants.csv, None = treated as inert
    molar_mass: Optional[float] = None  # g/mol of the formula unit the rate refers to
    density: Optional[float] = None  # g/cm3
    release: Dict[str, float] = field(default_factory=dict)  # mol oxide released per mol dissolved
    basis: str = ""
    note: str = ""

    @property
    def reactive(self) -> bool:
        return self.rate_key is not None and rate_params(self.rate_key) is not None and self.molar_mass is not None


def _reference_phase(mineral: str, wt_pct: float, basis: str, note: str = "") -> Phase:
    df = load_minerals().set_index("mineral")
    if mineral not in df.index:
        return Phase(name=mineral, wt_pct=wt_pct, basis=basis, note=note or "No rate data in this tool; treated as inert.")
    r = df.loc[mineral]
    rate_key = None if pd.isna(r["rate_key"]) else str(r["rate_key"])
    release = {ox: float(r[ox]) for ox in RELEASE_OXIDES if float(r[ox]) != 0.0}
    extra = "" if pd.isna(r["note"]) else str(r["note"])
    return Phase(
        name=mineral,
        wt_pct=wt_pct,
        rate_key=rate_key,
        molar_mass=reference_molar_mass(mineral),
        density=reference_density(mineral),
        release=release,
        basis=basis,
        note=(note + " " + extra).strip(),
    )


def phases_from_measured(table: pd.DataFrame) -> List[Phase]:
    """Phases from a measured mineral table with columns mineral, wt_pct (and optionally basis)."""
    phases = []
    for _, row in table.iterrows():
        basis = str(row["basis"]) if "basis" in row and not pd.isna(row["basis"]) else "measured"
        phases.append(_reference_phase(str(row["mineral"]).strip().lower(), float(row["wt_pct"]), basis))
    return phases


def phases_from_norm(norm: Norm) -> List[Phase]:
    """Phases from a CIPW norm. Solid solutions get their own composition."""
    phases: List[Phase] = []
    m = dict(norm.minerals_wt)
    xmg = norm.mg_number if norm.mg_number is not None else 1.0
    basis = "normative (calculated)"

    plag = m.pop("albite", 0.0) + m.pop("anorthite", 0.0)
    if plag > 0:
        an = norm.plagioclase_an or 0.0
        df = load_minerals().set_index("mineral")
        vol = an * float(df.loc["anorthite", "molar_volume_cm3_mol"]) + (1 - an) * float(df.loc["albite", "molar_volume_cm3_mol"])
        mass = an * reference_molar_mass("anorthite") + (1 - an) * reference_molar_mass("albite")
        phases.append(
            Phase(
                name="plagioclase (An%d)" % round(an * 100),
                wt_pct=plag,
                rate_key=plagioclase_rate_key(an),
                molar_mass=mass,
                density=mass / vol,
                release={"CaO": an, "Na2O": (1 - an) / 2.0, "SiO2": 3.0 - an},
                basis=basis,
                note="Rate constants of %s. Al is assumed to stay in secondary solids." % plagioclase_rate_key(an),
            )
        )
    if m.get("diopside", 0) > 0:
        mass = xmg * reference_molar_mass("diopside") + (1 - xmg) * reference_molar_mass("hedenbergite")
        phases.append(
            Phase(
                name="clinopyroxene (Mg# %.2f)" % xmg,
                wt_pct=m.pop("diopside"),
                rate_key="diopside",
                molar_mass=mass,
                density=reference_density("diopside"),
                release={"CaO": 1.0, "MgO": xmg, "SiO2": 2.0},
                basis=basis,
                note="Rate constants and density of diopside. Fe is assumed to stay in secondary oxides.",
            )
        )
    if m.get("hypersthene", 0) > 0:
        mass = xmg * reference_molar_mass("enstatite") + (1 - xmg) * reference_molar_mass("ferrosilite")
        phases.append(
            Phase(
                name="orthopyroxene (Mg# %.2f)" % xmg,
                wt_pct=m.pop("hypersthene"),
                rate_key="enstatite",
                molar_mass=mass,
                density=reference_density("enstatite"),
                release={"MgO": xmg, "SiO2": 1.0},
                basis=basis,
                note="Rate constants and density of enstatite. Fe is assumed to stay in secondary oxides.",
            )
        )
    if m.get("olivine", 0) > 0:
        mass = xmg * reference_molar_mass("forsterite") + (1 - xmg) * reference_molar_mass("fayalite")
        phases.append(
            Phase(
                name="olivine (Fo%d)" % round(xmg * 100),
                wt_pct=m.pop("olivine"),
                rate_key="forsterite",
                molar_mass=mass,
                density=reference_density("forsterite"),
                release={"MgO": 2.0 * xmg, "SiO2": 1.0},
                basis=basis,
                note="Rate constants and density of forsterite. Fe is assumed to stay in secondary oxides.",
            )
        )
    for name in ("k_feldspar", "wollastonite", "quartz", "calcite"):
        if m.get(name, 0) > 0:
            phases.append(_reference_phase(name, m.pop(name), basis))
    for name, wt in m.items():
        phases.append(Phase(name=name, wt_pct=wt, basis=basis, note="Accessory phase; treated as inert."))
    return phases


def feedstock_phases(feedstock_id: Optional[str] = None, oxides: Optional[Dict[str, float]] = None, measured: Optional[pd.DataFrame] = None) -> List[Phase]:
    """Best available mineralogy: measured if it exists, otherwise a CIPW norm."""
    if measured is None and feedstock_id is not None:
        measured = get_measured_minerals(feedstock_id)
    if measured is not None and len(measured) > 0:
        return phases_from_measured(measured)
    if oxides is None:
        if feedstock_id is None:
            raise ValueError("Give a feedstock id, oxides or a measured mineral table.")
        oxides = get_feedstock(feedstock_id)["oxides"]
    return phases_from_norm(cipw_norm(oxides))


def phases_frame(phases: List[Phase]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "phase": p.name,
                "wt_pct": round(p.wt_pct, 2),
                "basis": p.basis,
                "rate_constants": p.rate_key if p.reactive else "none (inert here)",
                "note": p.note,
            }
            for p in phases
        ]
    )


__all__ = [
    "Phase",
    "RateParams",
    "dissolution_rate",
    "feedstock_phases",
    "phases_frame",
    "phases_from_measured",
    "phases_from_norm",
    "plagioclase_rate_key",
    "rate_params",
    "reference_density",
    "reference_molar_mass",
    "OXIDE_MASS",
]
