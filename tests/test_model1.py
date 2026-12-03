"""Model 1 checks: SOMBA forward/inverse consistency, published known answers, CLT shortcut."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
import model1_detectability as m1  # noqa: E402

PRIVATE = ROOT / "data" / "raw" / "private" / "feedstock_private.json"


def test_forward_inverse_roundtrip_is_exact():
    # generic endmembers (not the NDA feedstock): Suhrhoff example basalt j_f = 3.11, i_f = 0.206 mol/kg
    for tau in [0.0, 0.1, 0.37, 0.8, 1.0]:
        for rate in [1, 40, 250]:
            im, jm = m1.somba_forward(rate * 0.1, tau, 0.15, 0.045, 0.48, 0.206, 3.11)
            assert m1.somba_tau(im, jm, 0.045, 0.48, 0.206, 3.11) == pytest.approx(tau, abs=1e-9)


def test_tau_is_density_invariant():
    im, jm = m1.somba_forward(4.0, 0.3, 0.1, 0.045, 0.48, 0.206, 3.11, rho_s=700, rho_f=2700)
    im2, jm2 = m1.somba_forward(4.0, 0.3, 0.1, 0.045, 0.48, 0.206, 3.11, rho_s=1300, rho_f=3100)
    assert m1.somba_tau(im, jm, 0.045, 0.48, 0.206, 3.11) == pytest.approx(0.3, abs=1e-9)
    assert m1.somba_tau(im2, jm2, 0.045, 0.48, 0.206, 3.11) == pytest.approx(0.3, abs=1e-9)


def test_dietzen_2026_mg_tau_known_answer():
    # Dietzen et al. (2026) Table 3: predicted 1436, treated 987, control 639 ppm Mg; published 0.56 +/- 0.06
    assert m1.tau_simple(1436, 987, 639) == pytest.approx(0.56, abs=0.02)


def test_suhrhoff_2025_table2_consistency():
    """Fit the (unpublished) soil endmember to the two population rows of Suhrhoff et al. (2025)
    Table 2, then predict their per-sample tau for well-conditioned samples."""
    from scipy.optimize import least_squares
    i_f, j_f = 0.206, 3.11
    examples = [
        [(0.033, 0.569, 1.300), (0.054, 0.777, -1.525), (0.053, 0.389, 8.379), (0.076, 0.522, 0.940), (0.061, 0.564, 0.631),
         (0.051, 0.455, 6.083), (0.063, 0.641, 0.313), (0.066, 0.623, 0.506)],
        [(0.089, 0.707, 0.652), (0.082, 0.808, 0.400), (0.093, 0.698, 0.694), (0.085, 0.764, 0.515), (0.072, 0.846, 0.078),
         (0.079, 0.880, 0.217), (0.096, 0.751, 0.635), (0.093, 0.817, 0.519)],
    ]
    population = [[(0.057, 0.563, 0.433), (0.057, 0.591, 0.25)], [(0.088, 0.809, 0.481), (0.089, 0.802, 0.5)]]
    devs = []
    for rows, pop in zip(examples, population):
        pop = np.array(pop)
        fit = least_squares(lambda q: m1.somba_tau(pop[:, 0], pop[:, 1], q[0], q[1], i_f, j_f) - pop[:, 2], x0=[0.03, 0.4])
        i_s, j_s = fit.x
        assert np.allclose(m1.somba_tau(pop[:, 0], pop[:, 1], i_s, j_s, i_f, j_f), pop[:, 2], atol=1e-6)
        for i, j, t in rows:
            if abs(i - i_s) > 0.015:
                devs.append(abs(m1.somba_tau(i, j, i_s, j_s, i_f, j_f) - t))
    assert len(devs) >= 9
    assert np.median(devs) < 0.03


def test_protocol_sample_number_formula():
    assert m1.protocol_n(1.0, 1.0) == pytest.approx(2 * (1.645 + 0.84) ** 2)


@pytest.mark.skipif(not PRIVATE.exists(), reason="private feedstock data not present")
def test_clt_shortcut_matches_brute_force():
    rng = np.random.default_rng(7)
    i_f, j_f = m1.feedstock_endmember()
    i_s, j_s = m1.soil_endmember("trachytic")
    n, reps = 20, 3000
    mom = m1.per_sample_moments(100, 0.5, 0.10, 0.15, 1.0, i_s, j_s, i_f, j_f, rng, 40000)
    clt = m1.simulate_tau_hat(mom, n, i_f, j_f, rng, reps)[0]
    # brute force: draw n individual samples per replicate
    brute = []
    sig = m1.lognormal_sigma(0.15); sp = sig * np.sqrt(2.0); sa = m1.lognormal_sigma(m1.APP_CV)
    for _ in range(reps):
        z = rng.standard_normal((n, 2)); z2 = m1.RHO_IJ * z[:, 0] + np.sqrt(1 - m1.RHO_IJ ** 2) * z[:, 1]
        bi, bj = i_s * np.exp(sig * z[:, 0] - sig ** 2 / 2), j_s * np.exp(sig * z2 - sig ** 2 / 2)
        w = rng.standard_normal((n, 3)); w2 = m1.RHO_IJ * w[:, 0] + np.sqrt(1 - m1.RHO_IJ ** 2) * w[:, 1]
        si, sj = i_s * np.exp(sp * w[:, 0] - sp ** 2 / 2), j_s * np.exp(sp * w2 - sp ** 2 / 2)
        a = 10.0 * np.exp(sa * w[:, 2] - sa ** 2 / 2)
        pi, pj = m1.somba_forward(a, 0.5, 0.10, si, sj, i_f, j_f)
        fi, fj = i_f * (1 + m1.FS_REL_ERR * rng.standard_normal()), j_f * (1 + m1.FS_REL_ERR * rng.standard_normal())
        brute.append(m1.somba_tau(pi.mean(), pj.mean(), bi.mean(), bj.mean(), fi, fj))
    brute = np.array(brute)
    assert np.nanmedian(clt) == pytest.approx(np.nanmedian(brute), abs=0.03)
    iqr = lambda x: np.subtract(*np.nanpercentile(x, [75, 25]))
    assert iqr(clt) == pytest.approx(iqr(brute), rel=0.12)
