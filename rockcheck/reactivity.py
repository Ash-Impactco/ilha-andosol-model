"""A transparent 0 to 100 reactivity score. A screening indicator, not a prediction.

    score = 100 * (W_CHEM * (M + G) + W_SIZE * S)

    M  mineral term   = sum over crystalline phases of x_i * f(r_i)
    G  glass term     = x_glass * F_GLASS
    S  size term      = position of the surface-weighted particle diameter on a
                        log scale between D_COARSE (S = 0) and D_FINE (S = 1)

    x_i   mass fraction of phase i in the whole rock (crystalline + glass = 1)
    r_i   far-from-equilibrium dissolution rate of phase i at REF_PH and REF_TEMP_C
          from Palandri and Kharaka (2004), mol per m2 per s
    f(r)  (log10 r - LOG_R_SLOW) / (LOG_R_FAST - LOG_R_SLOW), clipped to 0..1.
          Phases with no Ca, Mg, Na or K, or with no rate data, score 0.

The rate constants are cited. The weights, the reference conditions, the two
ends of each scale and the glass factor are choices made in this tool. They are
shown with every result so that anyone can change them and see the effect.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

import pandas as pd

from .minerals import Phase, dissolution_rate

W_CHEM = 0.6
W_SIZE = 0.4
REF_PH = 5.5
REF_TEMP_C = 25.0
LOG_R_SLOW = -13.0
LOG_R_FAST = -8.0
F_GLASS = 0.75
D_COARSE_UM = 1000.0
D_FINE_UM = 10.0

FORMULA_TEXT = (
    "score = 100 x (%.1f x (M + G) + %.1f x S).  M = sum of x_i x f(r_i) over crystalline phases, "
    "with f rising linearly from 0 at log10 r = %g to 1 at log10 r = %g (r at pH %.1f and %g C, "
    "Palandri and Kharaka 2004).  G = glass mass fraction x %.2f.  S = 0 at %g um and 1 at %g um "
    "on a log scale of the surface-weighted diameter."
    % (W_CHEM, W_SIZE, LOG_R_SLOW, LOG_R_FAST, REF_PH, REF_TEMP_C, F_GLASS, D_COARSE_UM, D_FINE_UM)
)


def rate_factor(rate: Optional[float]) -> float:
    if rate is None or rate <= 0:
        return 0.0
    f = (math.log10(rate) - LOG_R_SLOW) / (LOG_R_FAST - LOG_R_SLOW)
    return min(1.0, max(0.0, f))


def size_term(diameter_um: float) -> float:
    if diameter_um <= 0:
        raise ValueError("Particle diameter must be positive")
    s = (math.log10(D_COARSE_UM) - math.log10(diameter_um)) / (math.log10(D_COARSE_UM) - math.log10(D_FINE_UM))
    return min(1.0, max(0.0, s))


def sauter_from_psd(sizes_um: Sequence[float], cumulative_passing_pct: Sequence[float]) -> float:
    """Surface-weighted (Sauter) mean diameter from a sieve or laser PSD.

    sizes_um: ascending sizes. cumulative_passing_pct: mass % finer than each size.
    Each interval is represented by the geometric mean of its two ends. Material
    finer than the first size is represented by half of that size (assumption).
    """
    if len(sizes_um) != len(cumulative_passing_pct) or len(sizes_um) < 2:
        raise ValueError("Give at least two sizes with matching cumulative % passing")
    pairs = sorted(zip(sizes_um, cumulative_passing_pct))
    total = pairs[-1][1]
    if total <= 0:
        raise ValueError("Cumulative % passing must reach above zero")
    inv = 0.0
    prev_size, prev_cum = pairs[0]
    if prev_cum > 0:
        inv += (prev_cum / total) / (prev_size / 2.0)
    for size, cum in pairs[1:]:
        frac = (cum - prev_cum) / total
        if frac < -1e-9:
            raise ValueError("Cumulative % passing must not decrease with size")
        if frac > 0:
            inv += frac / math.sqrt(size * prev_size)
        prev_size, prev_cum = size, cum
    return 1.0 / inv


def sauter_from_d50_d90(d50_um: float, d90_um: float) -> float:
    """Sauter diameter assuming a lognormal volume distribution through d50 and d90.

    ln(sigma_g) = ln(d90/d50) / 1.2816 and D[3,2] = d50 * exp(-0.5 * ln(sigma_g)^2).
    """
    if d90_um < d50_um:
        raise ValueError("d90 must not be smaller than d50")
    ln_sigma = math.log(d90_um / d50_um) / 1.2816
    return d50_um * math.exp(-0.5 * ln_sigma ** 2)


@dataclass
class ReactivityScore:
    score: float
    mineral_term: float
    glass_term: float
    size_term: float
    diameter_um: float
    diameter_basis: str
    breakdown: pd.DataFrame
    assumptions: List[str] = field(default_factory=list)
    formula: str = FORMULA_TEXT


def reactivity_score(
    phases: List[Phase],
    glass_wt_pct: float = 0.0,
    d50_um: Optional[float] = None,
    d90_um: Optional[float] = None,
    psd: Optional[Dict[str, Sequence[float]]] = None,
) -> ReactivityScore:
    """Score a feedstock.

    phases: crystalline phases with wt% (see rockcheck.minerals).
    glass_wt_pct: amorphous or glass content of the whole rock in wt%.
    Particle size: give a full PSD as {"sizes_um": [...], "cumulative_passing_pct": [...]},
    or d50 and d90, or d50 alone.
    """
    if not 0 <= glass_wt_pct <= 100:
        raise ValueError("Glass content must be between 0 and 100 wt%")
    cryst_total = sum(p.wt_pct for p in phases)
    if cryst_total <= 0 and glass_wt_pct <= 0:
        raise ValueError("No phases given")
    scale = (100.0 - glass_wt_pct) / cryst_total if cryst_total > 0 else 0.0

    rows = []
    m_term = 0.0
    for p in phases:
        x = p.wt_pct * scale / 100.0
        has_cations = any(p.release.get(ox, 0) > 0 for ox in ("CaO", "MgO", "Na2O", "K2O"))
        rate = dissolution_rate(p.rate_key, REF_PH, REF_TEMP_C) if (p.reactive and has_cations) else None
        f = rate_factor(rate)
        m_term += x * f
        rows.append(
            {
                "phase": p.name,
                "mass_fraction": round(x, 4),
                "log10_rate": None if rate is None else round(math.log10(rate), 2),
                "rate_factor": round(f, 3),
                "contribution": round(x * f, 4),
            }
        )
    g_term = glass_wt_pct / 100.0 * F_GLASS
    if glass_wt_pct > 0:
        rows.append({"phase": "glass / amorphous", "mass_fraction": round(glass_wt_pct / 100.0, 4), "log10_rate": None, "rate_factor": F_GLASS, "contribution": round(g_term, 4)})

    if psd is not None:
        d = sauter_from_psd(psd["sizes_um"], psd["cumulative_passing_pct"])
        basis = "surface-weighted diameter from the full PSD"
    elif d50_um is not None and d90_um is not None:
        d = sauter_from_d50_d90(d50_um, d90_um)
        basis = "surface-weighted diameter from d50 and d90, lognormal shape assumed"
    elif d50_um is not None:
        d = float(d50_um)
        basis = "d50 used directly (no spread information)"
    else:
        raise ValueError("Give a particle size: psd, d50 and d90, or d50")
    s_term = size_term(d)

    score = 100.0 * (W_CHEM * (m_term + g_term) + W_SIZE * s_term)
    assumptions = [
        "Screening indicator only. It ranks feedstocks; it does not predict a weathering rate in soil.",
        "Weights (%.1f chemistry, %.1f particle size), the reference pH %.1f and %g C, and both scale ends are tool choices."
        % (W_CHEM, W_SIZE, REF_PH, REF_TEMP_C),
        "Rates are laboratory far-from-equilibrium rates (Palandri and Kharaka 2004). Field rates are usually lower.",
        "Glass factor %.2f is an assumption. No basaltic glass rate constants could be fetched for this tool." % F_GLASS,
        "Particle size basis: %s (%.1f um)." % (basis, d),
        "Phases are rescaled so that crystalline phases plus glass sum to 100%.",
    ]
    return ReactivityScore(
        score=round(score, 1),
        mineral_term=m_term,
        glass_term=g_term,
        size_term=s_term,
        diameter_um=d,
        diameter_basis=basis,
        breakdown=pd.DataFrame(rows),
        assumptions=assumptions,
    )
