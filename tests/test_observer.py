"""Observer maths, the person model, and the mixture logic. Every expected value is derived by hand or from a closed form."""
import math

import numpy as np
import pytest

from taste_observer import mixture as mx
from taste_observer import observer as ob
from taste_observer import tongue
from taste_observer import validation as va
from taste_observer.constants import PAPILLA_DENSITY_CM2, PORE_DENSITY_CM2, QUALITIES, THRESHOLD_MM

K = 10.0


def sensor(q="sweet", k=K, n=1.0, peak=5.0):
    return ob.SensorType(q, k, n, peak)


# ---- Hill ------------------------------------------------------------------------------------------------------
def test_hill_points_by_hand():
    assert float(ob.hill(0.0, K)) == 0.0
    assert float(ob.hill(K, K)) == pytest.approx(0.5)
    assert float(ob.hill(3 * K, K)) == pytest.approx(0.75)
    assert float(ob.hill(K, K, n=3)) == pytest.approx(0.5)
    assert float(ob.hill(2 * K, K, n=2)) == pytest.approx(0.8)


def test_hill_is_monotone_and_bounded():
    c = np.logspace(-4, 6, 200)
    y = ob.hill(c, K, 1.3)
    assert np.all(np.diff(y) > 0) and y.min() >= 0 and y.max() < 1


def test_hill_rejects_bad_arguments():
    with pytest.raises(ValueError):
        ob.hill(1.0, 0)
    with pytest.raises(ValueError):
        ob.hill(1.0, 1.0, n=0)
    with pytest.raises(ValueError):
        ob.hill(-1.0, 1.0)


def test_a_hill_stage_cannot_make_a_log_log_exponent_above_its_n():
    """The reason the Stevens exponent lives in the read-out stage: slope of c^n/(c^n+k^n) never exceeds n."""
    c = np.logspace(-6, 6, 4001)
    for n in (1.0, 1.4):
        y = ob.hill(c, 1.0, n)
        slope = np.gradient(np.log(y), np.log(c))
        assert slope.max() <= n + 1e-6


# ---- sensor and person -----------------------------------------------------------------------------------------
def test_rate_scales_linearly_with_pores_gain_and_area():
    p = tongue.Person(100.0, 40.0)
    s = sensor()
    base = s.mean_rate(K, p, 1.0)                             # 100 pores * 1 gain * 5 Hz * 0.5
    assert base == pytest.approx(250.0)
    assert s.mean_rate(K, p, 2.0) == pytest.approx(2 * base)
    assert s.mean_rate(K, p.with_pore_density(200.0), 1.0) == pytest.approx(2 * base)
    assert s.mean_rate(K, p.with_gain("sweet", 0.5), 1.0) == pytest.approx(0.5 * base)
    assert s.mean_rate(K, p.with_gain("sour", 0.0), 1.0) == pytest.approx(base)    # another quality's gain does not leak


def test_person_validation():
    p = tongue.Person(100.0, 40.0)
    with pytest.raises(ValueError):
        p.pores(-1.0)
    with pytest.raises(ValueError):
        p.with_gain("sweet", -0.1)
    assert p.gain_for("umami") == 1.0 and p.gain_for("nonexistent") == 1.0


def test_reference_person_uses_the_published_means():
    p = tongue.reference_person()
    assert p.pore_density_cm2 == PORE_DENSITY_CM2.mean and p.papilla_density_cm2 == PAPILLA_DENSITY_CM2.mean


def test_gamma_parameters_reproduce_mean_and_sd():
    k, th = tongue.gamma_params(193.0, 133.0)
    assert k * th == pytest.approx(193.0) and math.sqrt(k) * th == pytest.approx(133.0)
    with pytest.raises(ValueError):
        tongue.gamma_params(0.0, 1.0)


def test_sampled_people_match_the_published_mean_and_spread():
    people = tongue.sample_people(20000, np.random.default_rng(0))
    pores = np.array([p.pore_density_cm2 for p in people])
    papillae = np.array([p.papilla_density_cm2 for p in people])
    assert pores.mean() == pytest.approx(PORE_DENSITY_CM2.mean, rel=0.03) and pores.std() == pytest.approx(PORE_DENSITY_CM2.sd, rel=0.05)
    assert papillae.mean() == pytest.approx(PAPILLA_DENSITY_CM2.mean, rel=0.03) and papillae.std() == pytest.approx(PAPILLA_DENSITY_CM2.sd, rel=0.05)


def test_sampling_is_reproducible_and_gain_defaults_to_exactly_one():
    a = tongue.sample_people(50, np.random.default_rng(7))
    b = tongue.sample_people(50, np.random.default_rng(7))
    assert [x.pore_density_cm2 for x in a] == [x.pore_density_cm2 for x in b]
    assert all(g == 1.0 for x in a for g in x.gain.values())


def test_gain_spread_is_lognormal_with_median_one():
    people = tongue.sample_people(20000, np.random.default_rng(1), gain_sigma=0.3)
    logs = np.log([p.gain["bitter"] for p in people])
    assert abs(np.median(logs)) < 0.01 and logs.std() == pytest.approx(0.3, rel=0.05)
    with pytest.raises(ValueError):
        tongue.sample_people(5, np.random.default_rng(0), gain_sigma=-1.0)


# ---- counts and detection --------------------------------------------------------------------------------------
def test_expected_counts_by_hand_and_missing_qualities_are_zero():
    bank = {"sweet": sensor("sweet"), "sour": sensor("sour")}
    p = tongue.Person(100.0, 40.0)
    mu = ob.expected_counts(bank, {"sweet": K}, p, 1.0, 2.0)
    assert mu["sweet"] == pytest.approx(500.0) and mu["sour"] == 0.0
    with pytest.raises(ValueError):
        ob.expected_counts(bank, {}, p, 1.0, -1.0)


def test_poisson_draws_have_the_right_mean_and_variance():
    bank = {"sweet": sensor("sweet")}
    p = tongue.Person(20.0, 40.0)
    rng = np.random.default_rng(3)
    draws = np.array([ob.sample_counts(bank, {"sweet": K}, p, 1.0, 1.0, rng)["sweet"] for _ in range(20000)])
    assert draws.mean() == pytest.approx(50.0, rel=0.02) and draws.var() == pytest.approx(50.0, rel=0.05)


def test_dprime_by_hand():
    assert ob.dprime_poisson(100.0, 100.0) == 0.0
    assert ob.dprime_poisson(100.0, 0.0) == pytest.approx(20.0)
    assert ob.dprime_poisson(25.0, 9.0) == pytest.approx(4.0)
    with pytest.raises(ValueError):
        ob.dprime_poisson(-1.0, 0.0)


def test_detection_threshold_meets_its_dprime_and_moves_the_right_way():
    s = sensor()
    p = tongue.Person(100.0, 40.0)
    thr = ob.detection_threshold_mM(s, p, 1.0, 1.0, dprime=1.0)
    mu = s.mean_rate(thr, p, 1.0)
    assert ob.dprime_poisson(mu, 0.0) == pytest.approx(1.0, abs=1e-6)
    assert ob.detection_threshold_mM(s, p.with_pore_density(400.0), 1.0, 1.0) < thr         # more pores, lower threshold
    assert ob.detection_threshold_mM(s, p.with_gain("sweet", 0.25), 1.0, 1.0) > thr          # less gain, higher threshold
    assert ob.detection_threshold_mM(s, p, 1.0, 4.0) < thr                                    # longer window, lower threshold
    assert ob.detection_threshold_mM(s, p, 1.0, 1.0, dprime=2.0) > thr                       # stricter criterion, higher threshold


def test_detection_threshold_is_infinite_when_the_sensor_cannot_reach_it_and_rejects_bad_args():
    s = sensor(peak=1e-9)
    assert ob.detection_threshold_mM(s, tongue.Person(1.0, 1.0), 1.0, 1.0, dprime=5.0) == float("inf")
    for kw in (dict(dprime=0), dict(window_s=0)):
        a = dict(bank_sensor=sensor(), person=tongue.Person(100.0, 40.0), area_cm2=1.0, window_s=1.0, dprime=1.0); a.update(kw)
        with pytest.raises(ValueError):
            ob.detection_threshold_mM(**a)


def test_default_bank_uses_the_published_thresholds_times_the_stated_factor():
    bank = ob.default_bank(k_over_threshold=7.0)
    assert set(bank) == {"sweet", "sour", "salty", "bitter"}
    assert bank["bitter"].half_saturation_mM == pytest.approx(THRESHOLD_MM["bitter"].value * 7.0)
    assert "umami" not in bank


def test_perceived_intensity_and_read_out():
    assert ob.perceived_intensity(4.0, 2.0, 1.5) == pytest.approx(16.0)
    out = ob.perceived_by_quality({"sweet": 4.0, "bitter": 9.0}, {"sweet": 1.5, "bitter": 0.5}, scale=1.0)
    assert out == {"sweet": pytest.approx(8.0), "bitter": pytest.approx(3.0)}
    with pytest.raises(ValueError):
        ob.perceived_by_quality({"sweet": 1.0}, {})
    with pytest.raises(ValueError):
        ob.perceived_intensity(-1.0, 1.0, 1.0)


def test_read_out_scale_cancels_in_ratios_between_people():
    """Cross-person claims must use ratios (bartoshuk_2000): the arbitrary scale drops out."""
    a1 = ob.perceived_intensity(10.0, 1.0, 1.3) / ob.perceived_intensity(5.0, 1.0, 1.3)
    a2 = ob.perceived_intensity(10.0, 37.0, 1.3) / ob.perceived_intensity(5.0, 37.0, 1.3)
    assert a1 == pytest.approx(a2)


# ---- mixtures --------------------------------------------------------------------------------------------------
BANK = {q: sensor(q, k=k) for q, k in (("sweet", 10.0), ("salty", 10.0), ("sour", 10.0), ("bitter", 10.0))}
PERSON = tongue.Person(100.0, 40.0)
STIM = {"sweet": 10.0, "salty": 10.0, "sour": 10.0, "bitter": 10.0}


def test_pool_fraction_zero_is_exactly_the_independent_model():
    ind = mx.independent_rates(BANK, STIM, PERSON, 1.0)
    pool = mx.shared_pool_rates(BANK, STIM, PERSON, 1.0, 0.0)
    for q in BANK:
        assert pool[q] == pytest.approx(ind[q])


def test_shared_pool_by_hand_for_four_equal_drives():
    # drive 0.5 each, total 2.0; f=1 -> response = capacity * 0.5/2 = capacity * 0.25
    pool = mx.shared_pool_rates(BANK, STIM, PERSON, 1.0, 1.0)
    capacity = 100.0 * 5.0
    assert pool["sweet"] == pytest.approx(capacity * 0.25)


def test_shared_pool_never_exceeds_the_independent_response_and_total_stays_under_the_ceiling():
    for f in (0.0, 0.3, 1.0):
        pool = mx.shared_pool_rates(BANK, STIM, PERSON, 1.0, f)
        ind = mx.independent_rates(BANK, STIM, PERSON, 1.0)
        assert all(pool[q] <= ind[q] + 1e-9 for q in BANK)
        assert sum(pool.values()) <= 100.0 * 5.0 * 1.0 + 1e-9 or f < 1.0


def test_single_tastant_is_not_suppressed_by_itself():
    sp = mx.quaternary_suppression(BANK, {"sweet": 10.0}, PERSON, 1.0, 1.0)
    assert sp["sweet"] == pytest.approx(0.0)


def test_symmetric_pool_suppresses_all_qualities_equally_so_it_predicts_no_ordering():
    sp = mx.quaternary_suppression(BANK, STIM, PERSON, 1.0, 1.0)
    assert len({round(v, 9) for v in sp.values()}) == 1
    assert not va.check_sweet_least_suppressed(sp)
    assert math.isnan(va.rank_agreement(sp))


def test_pool_fraction_must_be_in_range():
    for bad in (-0.1, 1.1):
        with pytest.raises(ValueError):
            mx.shared_pool_rates(BANK, STIM, PERSON, 1.0, bad)


def test_asymmetric_competition_zero_strength_is_the_independent_model_and_by_hand_value():
    zero = {q: 0.0 for q in BANK}
    ind = mx.independent_rates(BANK, STIM, PERSON, 1.0)
    r = mx.asymmetric_competition_rates(BANK, STIM, PERSON, 1.0, zero)
    assert all(r[q] == pytest.approx(ind[q]) for q in BANK)
    ones = {q: 1.0 for q in BANK}
    r1 = mx.asymmetric_competition_rates(BANK, STIM, PERSON, 1.0, ones)
    assert r1["sweet"] == pytest.approx(500.0 * 0.5 / (1 + 3 * 0.5))        # = 100


def test_asymmetric_competition_demands_every_strength_and_rejects_negatives():
    with pytest.raises(ValueError):
        mx.asymmetric_competition_rates(BANK, STIM, PERSON, 1.0, {"sweet": 1.0})
    with pytest.raises(ValueError):
        mx.asymmetric_competition_rates(BANK, STIM, PERSON, 1.0, {q: -1.0 for q in BANK})


def test_a_stronger_suppressor_suppresses_others_more_and_itself_less():
    weak = {q: 0.5 for q in BANK}
    strong_sweet = dict(weak, sweet=4.0)
    a = mx.asymmetric_quaternary_suppression(BANK, STIM, PERSON, 1.0, weak)
    b = mx.asymmetric_quaternary_suppression(BANK, STIM, PERSON, 1.0, strong_sweet)
    assert b["salty"] > a["salty"] and b["sour"] > a["sour"] and b["bitter"] > a["bitter"]
    assert b["sweet"] == pytest.approx(a["sweet"])                  # sweet's own suppression depends on the others' strengths, unchanged


def test_suppression_pct_and_additivity_helpers():
    assert mx.suppression_pct(10.0, 4.0) == pytest.approx(60.0)
    assert mx.suppression_pct(0.0, 0.0) == 0.0
    assert mx.suppression_pct(10.0, 12.0) == pytest.approx(-20.0)
    with pytest.raises(ValueError):
        mx.suppression_pct(-1.0, 1.0)
    assert mx.perceived_total_additive({"a": 2.0, "b": 3.0}) == 5.0
    assert mx.perceived_total_stimulus_additive({"a": 2.0, "b": 3.0}) == 5.0


# ---- validation helpers -----------------------------------------------------------------------------------------
def test_fitted_exponent_recovers_a_known_power_law():
    c = np.logspace(0, 2, 9)
    assert va.fitted_exponent(c, 3.0 * c ** 1.4) == pytest.approx(1.4)
    for bad in (([1.0], [1.0]), ([1.0, 2.0], [1.0]), ([0.0, 1.0], [1.0, 2.0]), ([1.0, 2.0], [-1.0, 2.0])):
        with pytest.raises(ValueError):
            va.fitted_exponent(*bad)


def test_exponent_range_check_is_inclusive_and_per_quality():
    assert va.exponent_in_published_range("sweet", 1.3) and va.exponent_in_published_range("sweet", 1.5)
    assert not va.exponent_in_published_range("sweet", 1.29) and not va.exponent_in_published_range("bitter", 1.4)
    assert va.exponent_in_published_range("sweet", 1.28, tol=0.02)


def test_rank_order_is_deterministic_for_ties():
    assert va.rank_order({"b": 1.0, "a": 1.0, "c": 0.0}) == ["c", "a", "b"]


def test_sweet_least_suppressed_requires_a_strict_win():
    assert va.check_sweet_least_suppressed({"sweet": 40.0, "salty": 80.0, "sour": 80.0, "bitter": 80.0})
    assert not va.check_sweet_least_suppressed({"sweet": 80.0, "salty": 40.0, "sour": 80.0, "bitter": 80.0})
    assert not va.check_sweet_least_suppressed({"sweet": 40.0, "salty": 40.0, "sour": 80.0, "bitter": 80.0})     # tie is not a win
    with pytest.raises(ValueError):
        va.check_sweet_least_suppressed({"salty": 1.0, "sour": 2.0})


def test_rank_agreement_perfect_reversed_tied_and_too_few():
    pub = va.published_suppression()
    assert va.rank_agreement(dict(pub)) == pytest.approx(1.0)
    assert va.rank_agreement({q: -v for q, v in pub.items()}) == pytest.approx(-1.0)
    assert math.isnan(va.rank_agreement({q: 50.0 for q in pub}))
    with pytest.raises(ValueError):
        va.rank_agreement({"sweet": 1.0, "salty": 2.0})


def test_mean_abs_error_by_hand():
    pub = va.published_suppression()
    assert va.mean_abs_error_pct(dict(pub)) == pytest.approx(0.0)
    assert va.mean_abs_error_pct({q: v + 10.0 for q, v in pub.items()}) == pytest.approx(10.0)


def test_published_suppression_values_are_the_ones_in_the_cited_paper():
    assert va.published_suppression() == {"sweet": 42.7, "salty": 84.5, "sour": 83.2, "bitter": 86.2}


# ---- gaps found by the first mutation run ----------------------------------------------------------------------------
def test_detection_threshold_with_a_background_and_a_window_that_is_not_one_second():
    """With window 1 s the background scaling is invisible; with 2 s it is not. Value derived by hand:
    background count = 3 Hz * 2 s = 6; the signal count mu must satisfy 2*(sqrt(mu+6)-sqrt(6)) = 1."""
    s = sensor(k=10.0, peak=5.0)
    p = tongue.Person(100.0, 40.0)
    thr = ob.detection_threshold_mM(s, p, 1.0, 2.0, dprime=1.0, background_rate_hz=3.0)
    mu_needed = (0.5 + math.sqrt(6.0)) ** 2 - 6.0
    assert s.mean_rate(thr, p, 1.0) * 2.0 == pytest.approx(mu_needed, rel=1e-6)


def test_gain_noise_draws_use_a_zero_centred_normal():
    people = tongue.sample_people(40000, np.random.default_rng(11), gain_sigma=0.2)
    logs = np.log([p.gain["sweet"] for p in people])
    assert abs(logs.mean()) < 0.005


def test_below_the_shared_ceiling_the_pool_model_equals_the_independent_model():
    bank = {q: sensor(q, k=10.0) for q in ("sweet", "salty")}
    low = {"sweet": 1.0, "salty": 1.0}                     # drives about 0.09 each; total 0.18 < 1 so nothing is rescaled
    ind = mx.independent_rates(bank, low, PERSON, 1.0)
    pool = mx.shared_pool_rates(bank, low, PERSON, 1.0, 1.0)
    assert all(pool[q] == pytest.approx(ind[q]) for q in bank)


def test_mean_abs_error_does_not_let_positive_and_negative_errors_cancel():
    pub = va.published_suppression()
    mixed = {"sweet": pub["sweet"] + 10, "salty": pub["salty"] - 10, "sour": pub["sour"], "bitter": pub["bitter"]}
    assert va.mean_abs_error_pct(mixed) == pytest.approx(5.0)


def test_published_numbers_are_pinned_to_their_literal_values_in_the_cited_papers():
    """A test that compares a constant with itself cannot catch the constant being edited; these literals come from the
    abstracts and excerpts recorded in docs/REFERENCES.md."""
    from taste_observer import constants as c
    assert (c.PORE_DENSITY_CM2.mean, c.PORE_DENSITY_CM2.sd, c.PORE_DENSITY_CM2.lo, c.PORE_DENSITY_CM2.hi, c.PORE_DENSITY_CM2.n) == (193.0, 133.0, 36.0, 511.0, 10)
    assert (c.PAPILLA_DENSITY_CM2.mean, c.PAPILLA_DENSITY_CM2.sd, c.PAPILLA_DENSITY_CM2.lo, c.PAPILLA_DENSITY_CM2.hi) == (41.1, 16.8, 22.1, 73.6)
    assert (c.PORES_PER_PAPILLA.mean, c.PORES_PER_PAPILLA.sd, c.PORES_PER_PAPILLA.hi) == (3.75, 1.4, 22.0)
    assert c.EXPONENT_RANGE == {"sweet": (1.3, 1.5), "salty": (1.3, 1.5), "sour": (1.0, 1.1), "bitter": (1.0, 1.1)}
    assert (c.THRESHOLD_MM["sour"].value, c.THRESHOLD_MM["umami"].value, c.THRESHOLD_MM["bitter"].value) == (0.1, 1.0, 0.005)
    assert c.THRESHOLD_MM["salty"].value == pytest.approx(math.sqrt(10.0)) and c.THRESHOLD_MM["sweet"].value == pytest.approx(math.sqrt(90.0))
