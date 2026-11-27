"""Tastant transport: one-dimensional diffusion into a layer of tongue-surface tissue.

The surface is held at the liquid's concentration (a sip much larger than the tongue's surface volume, the same
assumption as the sip-and-hold model of Wu and Zhao 2020, wu_zhao_2020). The far end is closed. Backward-Euler finite
volumes; unconditionally stable, first order in time. This is a plain diffusion solver, not a reproduction of the
porous-medium model: the diffusivity and layer thickness are inputs, and this module does not supply defaults.
"""
from __future__ import annotations

import math
from typing import Callable, Optional

import numpy as np


def diffusion_time(length_m: float, d_m2_s: float) -> float:
    """Characteristic time L^2 / D, seconds."""
    if length_m <= 0 or d_m2_s <= 0:
        raise ValueError("length and diffusivity must be positive")
    return length_m ** 2 / d_m2_s


def _thomas(lower: np.ndarray, diag: np.ndarray, upper: np.ndarray, rhs: np.ndarray) -> np.ndarray:
    n = len(diag)
    cp = np.empty(n - 1)
    dp = np.empty(n)
    cp[0] = upper[0] / diag[0]
    dp[0] = rhs[0] / diag[0]
    for i in range(1, n):
        m = diag[i] - lower[i - 1] * cp[i - 1]
        if i < n - 1:
            cp[i] = upper[i] / m
        dp[i] = (rhs[i] - lower[i - 1] * dp[i - 1]) / m
    x = np.empty(n)
    x[-1] = dp[-1]
    for i in range(n - 2, -1, -1):
        x[i] = dp[i] - cp[i] * x[i + 1]
    return x


def diffuse_1d(c_init, d_m2_s: float, dx_m: float, dt_s: float, n_steps: int,
               surface: Optional[Callable[[float], float]] = None) -> np.ndarray:
    """Advance a cell-centred concentration profile and return the history, shape (n_steps + 1, n_cells).

    Cell 0 is next to the surface; the surface face sits dx/2 from its centre.
    surface=None: closed at both ends (mass is conserved). surface=f(t): the surface face is held at f(t) (mM) and the
    far end is closed.
    """
    c = np.array(c_init, dtype=float)
    n = len(c)
    if n < 2:
        raise ValueError("need at least two cells")
    if d_m2_s <= 0 or dx_m <= 0 or dt_s <= 0 or n_steps < 0:
        raise ValueError("diffusivity, dx and dt must be positive and n_steps non-negative")
    r = d_m2_s * dt_s / dx_m ** 2
    off = -r * np.ones(n - 1)
    diag = (1.0 + 2.0 * r) * np.ones(n)
    diag[-1] = 1.0 + r
    diag[0] = 1.0 + (3.0 * r if surface is not None else r)
    hist = np.empty((n_steps + 1, n))
    hist[0] = c
    for s in range(1, n_steps + 1):
        rhs = c.copy()
        if surface is not None:
            rhs[0] += 2.0 * r * surface(s * dt_s)
        c = _thomas(off, diag, off, rhs)
        hist[s] = c
    return hist


def pulsed_surface(c_on_mM: float, freq_hz: float, duty: float = 0.5) -> Callable[[float], float]:
    """Square-wave surface concentration: c_on for the first `duty` of each period, zero for the rest."""
    if freq_hz <= 0 or not 0.0 < duty <= 1.0 or c_on_mM < 0:
        raise ValueError("need freq > 0, 0 < duty <= 1, c_on >= 0")
    period = 1.0 / freq_hz

    def f(t: float) -> float:
        return c_on_mM if (t % period) < duty * period - 1e-15 else 0.0

    return f


def concentration_at_depth(profile: np.ndarray, dx_m: float, depth_m: float) -> float:
    """Linear interpolation of one cell-centred profile at `depth_m` below the surface (cell i is at (i + 0.5) dx)."""
    if depth_m < 0:
        raise ValueError("depth must be non-negative")
    x = (np.arange(len(profile)) + 0.5) * dx_m
    return float(np.interp(depth_m, x, profile))


def semi_infinite_erfc(x_m: np.ndarray, t_s: float, d_m2_s: float, c_surface: float = 1.0) -> np.ndarray:
    """Analytic solution for a surface held at c_surface into an initially empty half-space: c0 * erfc(x / 2 sqrt(Dt))."""
    z = np.asarray(x_m, dtype=float) / (2.0 * math.sqrt(d_m2_s * t_s))
    return c_surface * np.vectorize(math.erfc)(z)
