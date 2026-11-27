"""Validation against published results this project did not fit to.

Each check states its published target and its source; `check_*` functions return plain results (no pass/fail
hidden inside), so a failing model is visible as a failing model rather than a silently adjusted one.
"""
from __future__ import annotations

import math
from typing import Dict, Mapping

import numpy as np

from .constants import EXPONENT_RANGE, MIXTURE_MAX_SUPPRESSION_PCT
from .mixture import quaternary_suppression
from .observer import SensorType, perceived_intensity
from .tongue import Person


def fitted_exponent(concs_mM, intensities) -> float:
    """Slope of log(intensity) against log(concentration): the Stevens exponent, by least squares."""
    c = np.asarray(concs_mM, dtype=float)
    y = np.asarray(intensities, dtype=float)
    if len(c) != len(y) or len(c) < 2:
        raise ValueError("need matching arrays with at least two points")
    if np.any(c <= 0) or np.any(y <= 0):
        raise ValueError("log fit needs positive values")
    return float(np.polyfit(np.log(c), np.log(y), 1)[0])


def exponent_in_published_range(quality: str, exponent: float, tol: float = 0.0) -> bool:
    lo, hi = EXPONENT_RANGE[quality]
    return lo - tol <= exponent <= hi + tol


def rank_order(values: Mapping[str, float]) -> list:
    """Qualities from smallest to largest value (ties broken by name for determinism)."""
    return [k for k, _ in sorted(values.items(), key=lambda kv: (kv[1], kv[0]))]


def published_suppression() -> Dict[str, float]:
    return {q: s.value for q, s in MIXTURE_MAX_SUPPRESSION_PCT.items()}


def check_sweet_least_suppressed(model_supp: Mapping[str, float], rel_tol: float = 1e-6) -> bool:
    """mixture_2010 finding: sweetness was the least suppressed quality in the quaternary mixture.
    Returns False when sweet is tied with another quality (within rel_tol): a tie is not a prediction."""
    if "sweet" not in model_supp or len(model_supp) < 2:
        raise ValueError("need sweet and at least one other quality")
    s = model_supp["sweet"]
    others = [v for q, v in model_supp.items() if q != "sweet"]
    return all(s < v - rel_tol * max(1.0, abs(v)) for v in others)


def rank_agreement(model_supp: Mapping[str, float]) -> float:
    """Spearman rank correlation between model and published suppression over the shared qualities (no tuning applied)."""
    qs = [q for q in model_supp if q in MIXTURE_MAX_SUPPRESSION_PCT]
    if len(qs) < 3:
        raise ValueError("need at least three shared qualities")
    pub = published_suppression()
    a = np.argsort(np.argsort([model_supp[q] for q in qs])).astype(float)
    b = np.argsort(np.argsort([pub[q] for q in qs])).astype(float)
    vals = [model_supp[q] for q in qs]
    if max(vals) - min(vals) <= 1e-9 * max(1.0, max(abs(v) for v in vals)):
        return float("nan")                      # all model values tied: no ranking exists, so no agreement to report
    if np.std(a) == 0 or np.std(b) == 0:
        return float("nan")
    return float(np.corrcoef(a, b)[0, 1])


def mean_abs_error_pct(model_supp: Mapping[str, float]) -> float:
    pub = published_suppression()
    qs = [q for q in model_supp if q in pub]
    return float(np.mean([abs(model_supp[q] - pub[q]) for q in qs]))
