"""Transport: a numerical solver is only trusted if it matches closed-form answers."""
import math

import numpy as np
import pytest

from taste_observer import transport as tr


def test_mass_is_conserved_with_closed_ends():
    c0 = np.zeros(40); c0[:5] = 10.0
    h = tr.diffuse_1d(c0, d_m2_s=1e-9, dx_m=1e-5, dt_s=0.05, n_steps=400)
    assert np.allclose(h.sum(axis=1), c0.sum(), rtol=1e-12)


def test_uniform_profile_stays_uniform():
    h = tr.diffuse_1d(np.full(30, 3.0), 1e-9, 1e-5, 0.1, 50)
    assert np.allclose(h, 3.0)


def test_closed_ends_relax_to_the_mean():
    c0 = np.zeros(20); c0[0] = 20.0
    h = tr.diffuse_1d(c0, 1e-9, 1e-5, 1.0, 5000)
    assert np.allclose(h[-1], c0.mean(), atol=1e-6)


def test_matches_the_semi_infinite_analytic_solution():
    d, dx, dt, n = 1e-9, 2e-6, 0.002, 4000
    cells = 300
    h = tr.diffuse_1d(np.zeros(cells), d, dx, dt, n, surface=lambda t: 1.0)
    t = n * dt                                          # 8 s; diffusion length 2*sqrt(Dt) ~ 180 um << 600 um slab
    x = (np.arange(cells) + 0.5) * dx
    exact = tr.semi_infinite_erfc(x, t, d, 1.0)
    assert np.max(np.abs(h[-1] - exact)) < 0.01


def test_error_shrinks_when_the_time_step_is_halved():
    d, dx, cells, T = 1e-9, 2e-6, 300, 8.0
    x = (np.arange(cells) + 0.5) * dx
    exact = tr.semi_infinite_erfc(x, T, d, 1.0)
    errs = []
    for dt in (0.04, 0.02, 0.01):
        h = tr.diffuse_1d(np.zeros(cells), d, dx, dt, int(round(T / dt)), surface=lambda t: 1.0)
        errs.append(np.max(np.abs(h[-1] - exact)))
    assert errs[0] > errs[1] > errs[2]


def test_surface_held_at_zero_with_initial_mass_loses_mass_at_the_surface():
    c0 = np.full(20, 5.0)
    h = tr.diffuse_1d(c0, 1e-9, 1e-5, 0.5, 600, surface=lambda t: 0.0)
    assert h[-1].sum() < c0.sum() and np.all(np.diff(h.sum(axis=1)) <= 1e-12)


def test_concentration_never_overshoots_the_surface_value():
    h = tr.diffuse_1d(np.zeros(60), 1e-9, 1e-5, 0.2, 500, surface=lambda t: 7.0)
    assert h.max() <= 7.0 + 1e-9 and h.min() >= -1e-12


def test_deeper_cells_lag_the_surface():
    h = tr.diffuse_1d(np.zeros(80), 1e-9, 1e-5, 0.1, 300, surface=lambda t: 1.0)
    assert np.all(np.diff(h[-1]) <= 1e-12)             # monotone decrease with depth


def test_diffusion_time_scales_with_length_squared():
    assert tr.diffusion_time(2e-4, 1e-9) == pytest.approx(4 * tr.diffusion_time(1e-4, 1e-9))
    with pytest.raises(ValueError):
        tr.diffusion_time(0, 1e-9)


def test_pulsed_surface_is_a_square_wave():
    f = tr.pulsed_surface(5.0, freq_hz=0.5, duty=0.5)    # period 2 s
    assert (f(0.0), f(0.9), f(1.1), f(1.9), f(2.0), f(2.5)) == (5.0, 5.0, 0.0, 0.0, 5.0, 5.0)
    for bad in ((5, 0, 0.5), (5, 1, 0.0), (5, 1, 1.5), (-1, 1, 0.5)):
        with pytest.raises(ValueError):
            tr.pulsed_surface(*bad)


def test_concentration_at_depth_interpolates_and_rejects_negative_depth():
    prof = np.array([4.0, 2.0, 0.0])
    assert tr.concentration_at_depth(prof, 1e-5, 0.5e-5) == pytest.approx(4.0)       # first cell centre
    assert tr.concentration_at_depth(prof, 1e-5, 1.0e-5) == pytest.approx(3.0)       # halfway between cells 0 and 1
    with pytest.raises(ValueError):
        tr.concentration_at_depth(prof, 1e-5, -1.0)


def test_argument_checks():
    for bad in (dict(d_m2_s=0), dict(dx_m=0), dict(dt_s=0), dict(n_steps=-1)):
        kw = dict(c_init=np.zeros(5), d_m2_s=1e-9, dx_m=1e-5, dt_s=0.1, n_steps=3); kw.update(bad)
        with pytest.raises(ValueError):
            tr.diffuse_1d(**kw)
    with pytest.raises(ValueError):
        tr.diffuse_1d([1.0], 1e-9, 1e-5, 0.1, 3)


def test_pulsed_stimulus_gives_higher_peak_deep_in_the_tissue_than_a_slow_pulse_average():
    """Fast pulses average out toward the mean at depth, slow pulses leave bigger swings: a property, not a fitted number."""
    d, dx, dt, cells = 1e-9, 2e-6, 0.01, 200
    swings = {}
    for f in (2.0, 0.2):
        n = int(40 / dt)
        h = tr.diffuse_1d(np.zeros(cells), d, dx, dt, n, surface=tr.pulsed_surface(1.0, f))
        k = int(10 / dt)
        deep = h[k:, 20]                                  # 40 um deep, after 10 s
        swings[f] = deep.max() - deep.min()
    assert swings[0.2] > swings[2.0]


def test_a_gap_to_the_infinite_layer_solution_is_explained_by_the_closed_end():
    """The demo shows solver-versus-closed-form differences; at long times the front reaches the closed end of a finite layer and the
    infinite-layer closed form stops applying. The gap must match erfc(L / (2 sqrt(D t))), which is what the demo prints."""
    d, dx, dt, cells = 1e-9, 2e-6, 0.002, 300
    L = cells * dx
    h = tr.diffuse_1d(np.zeros(cells), d, dx, dt, int(16 / dt), surface=lambda t: 1.0)
    x = (np.arange(cells) + 0.5) * dx
    gap = np.max(np.abs(h[-1] - tr.semi_infinite_erfc(x, 16.0, d, 1.0)))
    predicted = math.erfc(L / (2 * math.sqrt(d * 16.0)))
    assert gap == pytest.approx(predicted, rel=0.05)
    early = np.max(np.abs(h[int(2 / dt)] - tr.semi_infinite_erfc(x, 2.0, d, 1.0)))
    assert early < 1e-3 and predicted > early * 3
