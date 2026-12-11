"""A simplified CIPW norm: a calculated mineralogy from bulk chemistry.

Use it only when no measured mineralogy (XRD) exists. A norm is a bookkeeping
exercise that assigns oxides to ideal anhydrous minerals in a fixed order. It
is not a measurement: real rocks contain glass, hydrous minerals and solid
solutions that the norm cannot see.

Scope of this version: common basaltic and ultramafic compositions. It handles
apatite, ilmenite, calcite, orthoclase, albite, anorthite, corundum, magnetite,
hematite, diopside, wollastonite, hypersthene, olivine, quartz and nepheline.
Peralkaline and strongly silica-undersaturated rocks are flagged, not solved.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .constants import OXIDE_MASS, oxide_sum_mass

DEFAULT_FE3_FRACTION = 0.15  # molar Fe3+/total Fe when only total iron is reported. Tool assumption.


@dataclass
class Norm:
    minerals_wt: Dict[str, float]
    plagioclase_an: Optional[float]
    mg_number: Optional[float]
    assumptions: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    @property
    def total(self) -> float:
        return sum(self.minerals_wt.values())


def cipw_norm(oxides: Dict[str, float], fe3_fraction: float = DEFAULT_FE3_FRACTION) -> Norm:
    """Normative mineralogy in wt% from oxide wt%.

    If both FeO and Fe2O3T are supplied, FeO is used as measured and the rest of
    the iron is ferric. If only Fe2O3T is supplied, fe3_fraction of the iron
    atoms are taken as ferric.
    """
    g = lambda k: float(oxides.get(k) or 0.0)  # noqa: E731
    assumptions = ["Normative (calculated) mineralogy, not measured. Glass and hydrous minerals are not represented."]
    warnings: List[str] = []

    fe_total_mol = 2.0 * g("Fe2O3T") / OXIDE_MASS["Fe2O3"]  # mol Fe atoms
    if g("FeO") > 0 and g("Fe2O3T") > 0:
        feo = g("FeO") / OXIDE_MASS["FeO"]
        fe2o3 = max(0.0, (fe_total_mol - feo) / 2.0)
        assumptions.append("FeO is used as reported; the rest of the total iron is taken as Fe2O3.")
    elif g("Fe2O3T") > 0:
        feo = fe_total_mol * (1.0 - fe3_fraction)
        fe2o3 = fe_total_mol * fe3_fraction / 2.0
        assumptions.append(
            "Only total iron is reported. %d%% of the iron atoms are assumed to be ferric (tool assumption)."
            % round(fe3_fraction * 100)
        )
    else:
        feo = g("FeO") / OXIDE_MASS["FeO"]
        fe2o3 = g("Fe2O3") / OXIDE_MASS["Fe2O3"]

    mol = {k: g(k) / OXIDE_MASS[k] for k in ("SiO2", "TiO2", "Al2O3", "MnO", "MgO", "CaO", "Na2O", "K2O", "P2O5", "CO2")}
    si, al, ca, na, k = mol["SiO2"], mol["Al2O3"], mol["CaO"], mol["Na2O"], mol["K2O"]
    mg = mol["MgO"]
    feo += mol["MnO"]  # Mn is counted with ferrous iron

    out_mol: Dict[str, float] = {}

    ap = mol["P2O5"]
    ca_ap = min(ca, 10.0 / 3.0 * ap)
    ap = ca_ap * 3.0 / 10.0
    ca -= ca_ap
    out_mol["apatite"] = ap

    il = min(mol["TiO2"], feo)
    feo -= il
    out_mol["ilmenite"] = il
    if mol["TiO2"] - il > 1e-9:
        warnings.append("More TiO2 than ferrous iron; the excess Ti is left unassigned.")

    cc = min(mol["CO2"], ca)
    ca -= cc
    out_mol["calcite"] = cc

    orth = min(k, al)
    al -= orth
    if k - orth > 1e-9:
        warnings.append("K2O exceeds Al2O3 (peralkaline). The excess K is left unassigned.")
    ab = min(na, al)
    al -= ab
    if na - ab > 1e-9:
        warnings.append("Na2O exceeds the remaining Al2O3 (peralkaline). The excess Na is left unassigned.")
    an = min(ca, al)
    al -= an
    ca -= an
    out_mol["corundum"] = al

    mt = min(fe2o3, feo)
    feo -= mt
    out_mol["magnetite"] = mt
    out_mol["hematite"] = fe2o3 - mt

    mgfe = mg + feo
    xmg = mg / mgfe if mgfe > 0 else 1.0
    di = min(ca, mgfe)
    ca -= di
    mgfe -= di
    wo = ca
    hy = mgfe

    need = 6.0 * orth + 6.0 * ab + 2.0 * an + 2.0 * di + wo + hy
    ol = 0.0
    ne = 0.0
    quartz = 0.0
    if si >= need:
        quartz = si - need
    else:
        deficit = need - si
        if deficit <= hy / 2.0:
            ol = deficit
            hy -= 2.0 * deficit
            deficit = 0.0
        else:
            ol = hy / 2.0
            deficit -= hy / 2.0
            hy = 0.0
        if deficit > 0:
            conv = min(ab, deficit / 4.0)
            ne = conv
            ab -= conv
            deficit -= 4.0 * conv
        if deficit > 1e-6:
            warnings.append(
                "Silica deficit remains after olivine and nepheline. The rock is strongly "
                "undersaturated and this simplified norm is incomplete."
            )

    w_fe = 1.0 - xmg
    masses = {
        "apatite": out_mol["apatite"] * (10.0 / 3.0 * OXIDE_MASS["CaO"] + OXIDE_MASS["P2O5"]),
        "ilmenite": out_mol["ilmenite"] * oxide_sum_mass({"FeO": 1, "TiO2": 1}),
        "calcite": out_mol["calcite"] * oxide_sum_mass({"CaO": 1, "CO2": 1}),
        "k_feldspar": orth * oxide_sum_mass({"K2O": 1, "Al2O3": 1, "SiO2": 6}),
        "albite": ab * oxide_sum_mass({"Na2O": 1, "Al2O3": 1, "SiO2": 6}),
        "anorthite": an * oxide_sum_mass({"CaO": 1, "Al2O3": 1, "SiO2": 2}),
        "corundum": out_mol["corundum"] * OXIDE_MASS["Al2O3"],
        "magnetite": out_mol["magnetite"] * oxide_sum_mass({"FeO": 1, "Fe2O3": 1}),
        "hematite": out_mol["hematite"] * OXIDE_MASS["Fe2O3"],
        "diopside": di * (oxide_sum_mass({"CaO": 1, "SiO2": 2}) + xmg * OXIDE_MASS["MgO"] + w_fe * OXIDE_MASS["FeO"]),
        "wollastonite": wo * oxide_sum_mass({"CaO": 1, "SiO2": 1}),
        "hypersthene": hy * (OXIDE_MASS["SiO2"] + xmg * OXIDE_MASS["MgO"] + w_fe * OXIDE_MASS["FeO"]),
        "olivine": ol * (OXIDE_MASS["SiO2"] + 2.0 * (xmg * OXIDE_MASS["MgO"] + w_fe * OXIDE_MASS["FeO"])),
        "nepheline": ne * oxide_sum_mass({"Na2O": 1, "Al2O3": 1, "SiO2": 2}),
        "quartz": quartz * OXIDE_MASS["SiO2"],
    }
    minerals = {name: m for name, m in masses.items() if m > 0.005}

    plag_units = an + 2.0 * ab  # an is per CaAl2Si2O8, ab is per Na2O unit = 2 NaAlSi3O8
    an_frac = an / plag_units if plag_units > 0 else None
    if an_frac is not None:
        assumptions.append("Albite and anorthite are reported separately; together they form plagioclase of An%d." % round(an_frac * 100))
    assumptions.append("Mg and ferrous Fe are shared between diopside, hypersthene and olivine at one Mg number (%.2f)." % xmg)
    return Norm(minerals_wt=minerals, plagioclase_an=an_frac, mg_number=xmg, assumptions=assumptions, warnings=warnings)
