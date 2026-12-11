"""Atomic weights and molar masses.

Atomic weights are the abridged standard atomic weights published by the IUPAC
Commission on Isotopic Abundances and Atomic Weights (source key CIAAW in
data/SOURCES.md). Every molar mass below is computed from them.
"""

from __future__ import annotations

ATOMIC_WEIGHT = {
    "H": 1.0080,
    "C": 12.011,
    "O": 15.999,
    "Na": 22.990,
    "Mg": 24.305,
    "Al": 26.982,
    "Si": 28.085,
    "P": 30.974,
    "S": 32.06,
    "K": 39.098,
    "Ca": 40.078,
    "Ti": 47.867,
    "Mn": 54.938,
    "Fe": 55.845,
}

# Oxide formulas as element counts.
OXIDE_FORMULA = {
    "SiO2": {"Si": 1, "O": 2},
    "TiO2": {"Ti": 1, "O": 2},
    "Al2O3": {"Al": 2, "O": 3},
    "Fe2O3": {"Fe": 2, "O": 3},
    "FeO": {"Fe": 1, "O": 1},
    "MnO": {"Mn": 1, "O": 1},
    "MgO": {"Mg": 1, "O": 1},
    "CaO": {"Ca": 1, "O": 1},
    "Na2O": {"Na": 2, "O": 1},
    "K2O": {"K": 2, "O": 1},
    "P2O5": {"P": 2, "O": 5},
    "SO3": {"S": 1, "O": 3},
    "CO2": {"C": 1, "O": 2},
    "H2O": {"H": 2, "O": 1},
}


def molar_mass(formula: dict) -> float:
    """Molar mass in g/mol of a formula given as {element: count}."""
    return sum(ATOMIC_WEIGHT[el] * n for el, n in formula.items())


OXIDE_MASS = {name: molar_mass(f) for name, f in OXIDE_FORMULA.items()}
M_CO2 = OXIDE_MASS["CO2"]


def oxide_sum_mass(oxides: dict) -> float:
    """Molar mass in g/mol of a mineral written as a sum of oxides, {oxide: moles}."""
    return sum(OXIDE_MASS[ox] * n for ox, n in oxides.items())


# Gas constant in kJ per mol per K (CODATA exact value 8.314462618 J/mol/K).
R_KJ = 8.314462618e-3
T_REF_K = 298.15
SECONDS_PER_DAY = 86400.0
DAYS_PER_MONTH = 365.25 / 12.0
