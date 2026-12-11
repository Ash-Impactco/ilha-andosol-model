"""Minimum sample mass from Gy's formula for the fundamental sampling error.

    sigma^2 = K * d^3 / Ms            (Ms much smaller than the lot)
    sigma^2 = K * d^3 * (1/Ms - 1/ML) (general form)
    K = c * l * f * g

    sigma  relative standard deviation of the fundamental error (0.05 = 5%)
    d      nominal top size in cm (the size that about 95% of the mass passes)
    Ms     sample mass in g, ML lot mass in g
    c      mineralogical factor, g/cm3: c = ((1 - a) / a) * ((1 - a) * rho_m + a * rho_g)
           a = mass fraction of the constituent of interest,
           rho_m its density, rho_g the density of the rest
    l      liberation factor, 0 to 1 (1 = fully liberated; l = (d_lib / d)^0.5 below that)
    f      shape factor, 0.5 for most broken rock
    g      size range factor, 0.25 for uncalibrated crushed material

Source for the formula and factor values: Minnitt, Rice and Spangenberg (2007),
J. South. Afr. Inst. Min. Metall. 107, 505-511. The fundamental error is only
one part of the total sampling error. Segregation and poor increment
extraction add to it and are not reduced by taking more mass in one scoop.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Optional

DEFAULT_SHAPE = 0.5
DEFAULT_SIZE_RANGE = 0.25
MIN_INCREMENTS = 30  # ITRC (2020) incremental sampling guidance, citing USEPA (2003)

SEGREGATION_NOTE = (
    "Segregation: coarse particles roll to the toe of a stockpile and fines stay near the top, "
    "and dense minerals settle. One scoop from one place is therefore biased however large it is. "
    "To avoid it: take at least %d increments of equal size spread over the whole pile (top, middle, "
    "toe, several sides and depths), or better, sample the falling stream while the pile is being "
    "built or loaded; use a scoop or tube wide enough to take the largest particles without "
    "rejecting them; combine the increments, then reduce the composite with a riffle or rotary "
    "splitter, never by grabbing from the bag." % MIN_INCREMENTS
)


def mineralogical_factor(fraction_of_interest: float, density_of_interest: float, density_of_rest: float) -> float:
    """c in g/cm3 for a two-component material."""
    a = fraction_of_interest
    if not 0 < a < 1:
        raise ValueError("fraction_of_interest must be between 0 and 1 (exclusive)")
    return (1 - a) / a * ((1 - a) * density_of_interest + a * density_of_rest)


def liberation_factor(top_size_cm: float, liberation_size_cm: Optional[float]) -> float:
    """l = 1 if liberated (or no liberation size given), else (d_lib / d)^0.5."""
    if liberation_size_cm is None or liberation_size_cm >= top_size_cm:
        return 1.0
    return math.sqrt(liberation_size_cm / top_size_cm)


@dataclass
class SamplingPlan:
    min_sample_mass_g: float
    sampling_constant_k: float
    factors: dict
    increments: int
    increment_mass_g: float
    assumptions: List[str] = field(default_factory=list)
    segregation_note: str = SEGREGATION_NOTE

    @property
    def min_sample_mass_kg(self) -> float:
        return self.min_sample_mass_g / 1000.0


def gy_sample_mass(
    top_size_mm: float,
    target_relative_error: float,
    heterogeneity_constant: Optional[float] = None,
    fraction_of_interest: Optional[float] = None,
    density_of_interest: float = 3.3,
    density_of_rest: float = 2.7,
    liberation_size_mm: Optional[float] = None,
    shape_factor: float = DEFAULT_SHAPE,
    size_range_factor: float = DEFAULT_SIZE_RANGE,
    lot_mass_kg: Optional[float] = None,
    increments: int = MIN_INCREMENTS,
) -> SamplingPlan:
    """Minimum sample mass for a target fundamental sampling error.

    top_size_mm: nominal top particle size (about 95% passing).
    target_relative_error: relative standard deviation wanted, as a fraction (0.05 = 5%).
    heterogeneity: give either heterogeneity_constant (K = c*l*f*g in g/cm3) directly,
        or fraction_of_interest with the two densities (and optionally a liberation size).
    lot_mass_kg: if given, the general form with the finite-lot term is used.
    """
    if top_size_mm <= 0:
        raise ValueError("top_size_mm must be positive")
    if not 0 < target_relative_error < 1:
        raise ValueError("target_relative_error must be a fraction between 0 and 1")
    d_cm = top_size_mm / 10.0
    assumptions = []
    if heterogeneity_constant is not None:
        k = float(heterogeneity_constant)
        factors = {"K": k}
        assumptions.append("Sampling constant K = %.3g g/cm3 supplied directly." % k)
    else:
        if fraction_of_interest is None:
            raise ValueError("Give heterogeneity_constant or fraction_of_interest")
        c = mineralogical_factor(fraction_of_interest, density_of_interest, density_of_rest)
        lib_cm = None if liberation_size_mm is None else liberation_size_mm / 10.0
        l = liberation_factor(d_cm, lib_cm)  # noqa: E741
        k = c * l * shape_factor * size_range_factor
        factors = {"c": c, "l": l, "f": shape_factor, "g": size_range_factor, "K": k}
        assumptions.append(
            "Constituent of interest is %.3g%% of the mass, density %.2f g/cm3, in a matrix of %.2f g/cm3 (c = %.3g g/cm3)."
            % (fraction_of_interest * 100, density_of_interest, density_of_rest, c)
        )
        assumptions.append(
            "Liberation factor l = %.2f (%s)."
            % (l, "fully liberated, the cautious choice" if l == 1.0 else "from the liberation size, exponent 0.5")
        )
        assumptions.append("Shape factor f = %.2f and size range factor g = %.2f (Minnitt et al. 2007)." % (shape_factor, size_range_factor))
    if k <= 0:
        raise ValueError("The sampling constant must be positive")

    var = target_relative_error ** 2
    kd3 = k * d_cm ** 3
    if lot_mass_kg is not None:
        ml = lot_mass_kg * 1000.0
        ms = 1.0 / (var / kd3 + 1.0 / ml)
        assumptions.append("Finite lot of %g kg taken into account." % lot_mass_kg)
    else:
        ms = kd3 / var
        assumptions.append("Sample assumed much smaller than the lot.")
    n = max(int(increments), MIN_INCREMENTS)
    assumptions.append(
        "Target is the fundamental error only: %.1f%% relative standard deviation at a top size of %g mm."
        % (target_relative_error * 100, top_size_mm)
    )
    assumptions.append(
        "At least %d increments per composite, the default of ITRC (2020) incremental sampling guidance. "
        "The same mass must be respected again at each later size-reduction and splitting step." % MIN_INCREMENTS
    )
    return SamplingPlan(
        min_sample_mass_g=ms,
        sampling_constant_k=k,
        factors=factors,
        increments=n,
        increment_mass_g=ms / n,
        assumptions=assumptions,
    )


def achieved_error(sample_mass_g: float, top_size_mm: float, heterogeneity_constant: float) -> float:
    """Relative standard deviation of the fundamental error for a given sample mass."""
    if sample_mass_g <= 0:
        raise ValueError("sample_mass_g must be positive")
    return math.sqrt(heterogeneity_constant * (top_size_mm / 10.0) ** 3 / sample_mass_g)
