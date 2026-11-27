"""Taste mixtures: what a receptor-level model predicts, with NO term that was fitted to the published suppression.

Two candidate mechanisms, each with a single explicit parameter, so the model can be falsified:

1. Independent channels (the null). Each quality's sensor sees only its own tastant. Mixing changes nothing: a quality's
   perceived intensity in a mixture equals its intensity alone. This predicts zero suppression.
2. Shared-resource competition. All sensors draw on a common pool (a total response ceiling), so strong activity in one
   quality reduces the others. One parameter, `pool_fraction` in [0, 1]: 0 = independent, 1 = the full ceiling is shared.

The published result (mixture_2010) is that suppression is large, uneven, and smallest for sweet. validation.py asks
whether either mechanism, with no tuning to those numbers, reproduces the pattern. It may not; a null result is reportable.
"""
from __future__ import annotations

from typing import Dict, Mapping

import numpy as np

from .observer import SensorType, hill
from .tongue import Person


def independent_rates(bank: Mapping[str, SensorType], stimulus_mM: Mapping[str, float], person: Person, area_cm2: float) -> Dict[str, float]:
    """Mean response rate per sensor type with no interaction."""
    return {q: float(s.mean_rate(stimulus_mM.get(q, 0.0), person, area_cm2)) for q, s in bank.items()}


def shared_pool_rates(bank: Mapping[str, SensorType], stimulus_mM: Mapping[str, float], person: Person, area_cm2: float,
                      pool_fraction: float) -> Dict[str, float]:
    """Responses when a fraction of each sensor's capacity is shared across qualities.

    Each sensor's own drive is d_q = hill(c_q) in [0, 1]. The shared part of the capacity is divided in proportion to the
    drives: response_q = peak_q * [(1 - f) * d_q + f * d_q / max(1, sum_k d_k)]. With f = 0 this is the independent model;
    with f = 1 a sum of drives above 1 is rescaled so the total cannot exceed the ceiling.
    """
    if not 0.0 <= pool_fraction <= 1.0:
        raise ValueError("pool_fraction must be in [0, 1]")
    drives = {q: float(hill(stimulus_mM.get(q, 0.0), s.half_saturation_mM, s.hill_n)) for q, s in bank.items()}
    total = sum(drives.values())
    denom = max(1.0, total)
    out = {}
    for q, s in bank.items():
        d = drives[q]
        shared = d / denom
        capacity = person.pores(area_cm2) * person.gain_for(q) * s.peak_rate_per_pore_hz
        out[q] = capacity * ((1.0 - pool_fraction) * d + pool_fraction * shared)
    return out


def asymmetric_competition_rates(bank: Mapping[str, SensorType], stimulus_mM: Mapping[str, float], person: Person, area_cm2: float,
                                 strength: Mapping[str, float]) -> Dict[str, float]:
    """Each quality q is reduced by the weighted drive of the OTHER qualities:
        response_q = capacity_q * d_q / (1 + sum_{k != q} strength_k * d_k)
    `strength[k]` is how strongly quality k suppresses the others. It must be given for every quality in the bank; there is
    no default, because any value chosen here would be a modelling claim. With all strengths 0 this is the independent model.
    """
    missing = [q for q in bank if q not in strength]
    if missing:
        raise ValueError(f"strength required for every quality; missing {missing}")
    if any(v < 0 for v in strength.values()):
        raise ValueError("strengths must be non-negative")
    drives = {q: float(hill(stimulus_mM.get(q, 0.0), s.half_saturation_mM, s.hill_n)) for q, s in bank.items()}
    out = {}
    for q, s in bank.items():
        others = sum(strength[k] * drives[k] for k in bank if k != q)
        capacity = person.pores(area_cm2) * person.gain_for(q) * s.peak_rate_per_pore_hz
        out[q] = capacity * drives[q] / (1.0 + others)
    return out


def asymmetric_quaternary_suppression(bank, stimulus_mM, person, area_cm2, strength) -> Dict[str, float]:
    mix = asymmetric_competition_rates(bank, stimulus_mM, person, area_cm2, strength)
    out = {}
    for q in stimulus_mM:
        alone = asymmetric_competition_rates(bank, {q: stimulus_mM[q]}, person, area_cm2, strength)[q]
        out[q] = suppression_pct(alone, mix[q])
    return out


def suppression_pct(alone: float, in_mixture: float) -> float:
    """Percent reduction of a response in the mixture relative to alone (positive = suppressed). 0 if alone is 0."""
    if alone < 0 or in_mixture < 0:
        raise ValueError("responses must be non-negative")
    if alone == 0:
        return 0.0
    return 100.0 * (alone - in_mixture) / alone


def quaternary_suppression(bank: Mapping[str, SensorType], stimulus_mM: Mapping[str, float], person: Person, area_cm2: float,
                           pool_fraction: float) -> Dict[str, float]:
    """Suppression (%) of each quality when all of `stimulus_mM` is presented together versus each alone."""
    mix = shared_pool_rates(bank, stimulus_mM, person, area_cm2, pool_fraction)
    out = {}
    for q in stimulus_mM:
        alone = shared_pool_rates(bank, {q: stimulus_mM[q]}, person, area_cm2, pool_fraction)[q]
        out[q] = suppression_pct(alone, mix[q])
    return out


def perceived_total_additive(perceived: Mapping[str, float]) -> float:
    """Perceptual additivity (mixture_2010): overall intensity predicted by the sum of the perceived quality intensities."""
    return float(sum(perceived.values()))


def perceived_total_stimulus_additive(alone: Mapping[str, float]) -> float:
    """Stimulus additivity: the sum of each stimulus's intensity when tasted alone. mixture_2010 found this overestimates."""
    return float(sum(alone.values()))
