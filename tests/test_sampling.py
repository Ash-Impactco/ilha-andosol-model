import pytest

from rockcheck import sampling


def test_hand_checked_gy_calculation():
    """Hand calculation.

    Top size d = 10 mm = 1 cm. Constituent of interest 10% of the mass (a = 0.1),
    density 3.3 g/cm3, in a matrix of 2.7 g/cm3.
      c = ((1 - 0.1) / 0.1) * ((1 - 0.1) * 3.3 + 0.1 * 2.7) = 9 * 3.24 = 29.16 g/cm3
      l = 1 (liberated), f = 0.5, g = 0.25
      K = 29.16 * 1 * 0.5 * 0.25 = 3.645 g/cm3
    Target sigma = 5%: Ms = K * d^3 / sigma^2 = 3.645 * 1 / 0.0025 = 1458 g
    """
    plan = sampling.gy_sample_mass(10.0, 0.05, fraction_of_interest=0.1, density_of_interest=3.3, density_of_rest=2.7)
    assert plan.factors["c"] == pytest.approx(29.16)
    assert plan.sampling_constant_k == pytest.approx(3.645)
    assert plan.min_sample_mass_g == pytest.approx(1458.0)
    assert plan.increments == 30
    assert plan.increment_mass_g == pytest.approx(48.6)


def test_mass_scales_with_cube_of_size_and_inverse_square_of_error():
    a = sampling.gy_sample_mass(10.0, 0.05, heterogeneity_constant=3.645).min_sample_mass_g
    assert sampling.gy_sample_mass(20.0, 0.05, heterogeneity_constant=3.645).min_sample_mass_g == pytest.approx(8 * a)
    assert sampling.gy_sample_mass(10.0, 0.10, heterogeneity_constant=3.645).min_sample_mass_g == pytest.approx(a / 4)


def test_round_trip_error():
    plan = sampling.gy_sample_mass(5.0, 0.02, heterogeneity_constant=2.0)
    assert sampling.achieved_error(plan.min_sample_mass_g, 5.0, 2.0) == pytest.approx(0.02)


def test_liberation_factor_reduces_mass():
    full = sampling.gy_sample_mass(10.0, 0.05, fraction_of_interest=0.1)
    part = sampling.gy_sample_mass(10.0, 0.05, fraction_of_interest=0.1, liberation_size_mm=2.5)
    assert part.factors["l"] == pytest.approx(0.5)
    assert part.min_sample_mass_g == pytest.approx(0.5 * full.min_sample_mass_g)


def test_finite_lot_needs_less_than_infinite_lot():
    inf = sampling.gy_sample_mass(10.0, 0.05, heterogeneity_constant=3.645).min_sample_mass_g
    fin = sampling.gy_sample_mass(10.0, 0.05, heterogeneity_constant=3.645, lot_mass_kg=10.0).min_sample_mass_g
    assert fin < inf
    assert 1 / fin == pytest.approx(1 / inf + 1 / 10000.0)


def test_increments_never_below_thirty_and_note_present():
    plan = sampling.gy_sample_mass(10.0, 0.05, heterogeneity_constant=1.0, increments=5)
    assert plan.increments == 30
    assert "Segregation" in plan.segregation_note


def test_bad_input():
    with pytest.raises(ValueError):
        sampling.gy_sample_mass(0, 0.05, heterogeneity_constant=1.0)
    with pytest.raises(ValueError):
        sampling.gy_sample_mass(10, 5, heterogeneity_constant=1.0)
    with pytest.raises(ValueError):
        sampling.gy_sample_mass(10, 0.05)
