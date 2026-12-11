"""Theoretical maximum CO2 uptake of a rock from its bulk chemistry.

Method: the modified Steinour approach as written by Renforth (2019, Nature
Communications 10, 1401, equations 9 and 10). The cations Ca, Mg, Na and K are
counted as if all of them were released and balanced by carbon.

Two pathways:
  "bicarbonate": cations end up balanced by dissolved bicarbonate. Each mole of
      CaO, MgO, Na2O or K2O carries two charges, so it balances eta moles of
      CO2, with eta = 2 at most.
  "carbonate": Ca and Mg end up as solid carbonate, 1 mol CO2 per mol CaO or
      MgO. Na and K do not form stable carbonates in soil and count as zero.

The result is an upper bound. It says nothing about how fast, or whether, the
rock dissolves.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .constants import M_CO2, OXIDE_MASS

UPPER_BOUND_NOTE = (
    "Upper bound. This is the CO2 that would be held if every Ca, Mg, Na and K atom in "
    "the rock were released and stayed balanced by carbon. Real uptake is lower and "
    "slower: only part of the rock dissolves, and soil and river processes lose part of "
    "what does. It is not a measured or verified removal."
)


@dataclass
class CO2Potential:
    pathway: str
    eta: float
    t_co2_per_t_rock: float
    contributions: Dict[str, float]
    inorganic_carbon_correction: float
    assumptions: List[str] = field(default_factory=list)
    note: str = UPPER_BOUND_NOTE

    @property
    def kg_co2_per_t_rock(self) -> float:
        return self.t_co2_per_t_rock * 1000.0


def co2_potential(
    oxides: Dict[str, float],
    pathway: str = "bicarbonate",
    eta: Optional[float] = None,
    subtract_inorganic_carbon: bool = False,
    include_sulfur_phosphorus: bool = False,
    delta_p: float = -1.0,
) -> CO2Potential:
    """Theoretical CO2 uptake in t CO2 per t rock.

    oxides: wt% of CaO, MgO, Na2O, K2O (and optionally SO3, P2O5, CO2).
        Missing oxides count as zero.
    pathway: "bicarbonate" or "carbonate".
    eta: mol CO2 per mol of divalent cation on the bicarbonate pathway.
        Defaults to 2 (the stoichiometric maximum). Renforth (2019) uses 1.5 to
        allow for carbonate-system buffering in seawater.
    subtract_inorganic_carbon: if True, Ca and Mg already bound in carbonate
        (taken from the CO2 wt% of the rock) are removed before the calculation.
    include_sulfur_phosphorus: if True, SO3 and P2O5 reduce the potential with
        coefficients gamma = -1 and delta = delta_p (Renforth 2019, eq. 10 and
        Supplementary Figure 9, where delta is about -1 below pH 6 and about -2
        above pH 8).
    """
    if pathway not in ("bicarbonate", "carbonate"):
        raise ValueError("pathway must be 'bicarbonate' or 'carbonate'")
    if pathway == "carbonate":
        eta_used = 1.0
        species = ["CaO", "MgO"]
    else:
        eta_used = 2.0 if eta is None else float(eta)
        if not 0.0 < eta_used <= 2.0:
            raise ValueError("eta must be above 0 and at most 2")
        species = ["CaO", "MgO", "Na2O", "K2O"]

    for name, value in oxides.items():
        if value is not None and value < 0:
            raise ValueError("Negative oxide content for %s" % name)

    mol = {ox: float(oxides.get(ox) or 0.0) / OXIDE_MASS[ox] for ox in species}
    assumptions = [
        "Oxide contents are wt% of the dry rock; oxides not supplied count as zero.",
        "All Ca, Mg%s are assumed to be released and to stay in solution or carbonate."
        % (", Na and K" if pathway == "bicarbonate" else ""),
        "Molar masses are computed from IUPAC abridged standard atomic weights.",
    ]
    if pathway == "bicarbonate":
        assumptions.append(
            "Bicarbonate pathway with eta = %.2f mol CO2 per mol of CaO, MgO, Na2O or K2O "
            "(2 is the stoichiometric maximum)." % eta_used
        )
    else:
        assumptions.append("Carbonate pathway: 1 mol CO2 per mol CaO or MgO; Na2O and K2O count as zero.")

    correction_mol = 0.0
    if subtract_inorganic_carbon:
        c_mol = float(oxides.get("CO2") or 0.0) / M_CO2
        correction_mol = min(c_mol, mol.get("CaO", 0.0) + mol.get("MgO", 0.0))
        assumptions.append(
            "Inorganic carbon already in the rock (%.2f wt%% CO2) is assumed to be bound to Ca or Mg; "
            "those cations are removed from the calculation." % float(oxides.get("CO2") or 0.0)
        )

    sp_mol = 0.0
    if include_sulfur_phosphorus:
        s = float(oxides.get("SO3") or 0.0) / OXIDE_MASS["SO3"]
        p = float(oxides.get("P2O5") or 0.0) / OXIDE_MASS["P2O5"]
        sp_mol = -1.0 * s + float(delta_p) * p
        assumptions.append(
            "SO3 and P2O5 reduce the potential with coefficients -1 and %.1f (Renforth 2019)." % float(delta_p)
        )

    factor = M_CO2 / 100.0 * eta_used
    contributions = {ox: factor * m for ox, m in mol.items()}
    total_mol = sum(mol.values()) - correction_mol + sp_mol
    total = max(0.0, factor * total_mol)
    return CO2Potential(
        pathway=pathway,
        eta=eta_used,
        t_co2_per_t_rock=total,
        contributions=contributions,
        inorganic_carbon_correction=factor * correction_mol,
        assumptions=assumptions,
    )


def both_pathways(oxides: Dict[str, float], **kwargs) -> Dict[str, CO2Potential]:
    """Convenience: the bicarbonate and the carbonate result side by side."""
    return {
        "bicarbonate": co2_potential(oxides, pathway="bicarbonate", **kwargs),
        "carbonate": co2_potential(oxides, pathway="carbonate", **{k: v for k, v in kwargs.items() if k != "eta"}),
    }
