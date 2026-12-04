"""Carbonate-system helpers shared by Models 2-4: Method B efficiency factor (Dietzen and Rosing
2023 as implemented and reported by Dietzen et al. 2026) and lab-to-in-situ pH conversion.

Method B factor: the share of base cations released by carbonic-acid weathering at a given soil
pH and pCO2, taken as the open-system carbonate capture efficiency X/(1+X) with
X = K * pCO2 / [H+]^2 (DECISIONS D5). log10 K = -7.89 reproduces both end points that Dietzen
et al. (2026) report (factor 0.45 at in-situ pH 4.60 with 40,000 ppm, 0.69 at pH 5.62 with
1,000 ppm); the 25 degC standard log10(KH*K1) = -7.82 is the sensitivity case.
Protocol rule (lines 1955-1977): compute the factor for each pH value, then average.
"""
from __future__ import annotations

import numpy as np

LOGK_METHOD_B = -7.89        # published-consistent (D5)
LOGK_KH_K1_25C = -7.82       # log10(KH) + log10(K1) at 25 degC: -1.47 + -6.35
PCO2_LAB_PPM = 420.0         # laboratory slurry in contact with air


def method_b_factor(ph, pco2_ppm, logk=LOGK_METHOD_B):
    h = 10.0 ** (-np.asarray(ph, dtype=float))
    x = 10.0 ** logk * (np.asarray(pco2_ppm, dtype=float) * 1e-6) / h ** 2
    return x / (1.0 + x)


def method_b_average(ph_values, pco2_ppm, logk=LOGK_METHOD_B):
    """Protocol convention: factor per pH value, then the mean (never average pH first)."""
    return float(np.mean(method_b_factor(np.asarray(ph_values), pco2_ppm, logk)))


def insitu_ph_from_lab(ph_lab, pco2_ppm, pco2_lab_ppm=PCO2_LAB_PPM, logk=LOGK_KH_K1_25C):
    """Re-equilibrate a lab pH (slurry in air) to soil pCO2 while conserving alkalinity
    (alk = [HCO3-] - [H+]; carbonate and hydroxide are negligible below pH 7)."""
    ph_lab = np.asarray(ph_lab, dtype=float)
    k = 10.0 ** logk
    h_lab = 10.0 ** (-ph_lab)
    alk = k * pco2_lab_ppm * 1e-6 / h_lab - h_lab
    c = k * np.asarray(pco2_ppm, dtype=float) * 1e-6
    # solve h^2 + alk*h - c = 0 for h > 0
    h = (-alk + np.sqrt(alk ** 2 + 4.0 * c)) / 2.0
    return -np.log10(h)


def lab_ph_from_insitu(ph_insitu, pco2_ppm, pco2_lab_ppm=PCO2_LAB_PPM, logk=LOGK_KH_K1_25C):
    """Inverse of insitu_ph_from_lab."""
    return insitu_ph_from_lab(ph_insitu, pco2_lab_ppm, pco2_lab_ppm=pco2_ppm, logk=logk)
