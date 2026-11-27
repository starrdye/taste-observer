"""The sensor bank and the observer.

One sensor type per taste quality. Each responds to the concentration reaching the receptors through a Hill function
scaled by how many pores the person has, how large their receptor gain is, and how much tongue area the stimulus covers.
Responses are Poisson counts, so noise and signal-to-noise fall out of the model (the ISETBio design, isetbio_jov).

What this module claims: the mechanics of a stimulus-to-response simulation with a per-person mosaic. What it does NOT claim:
that the Hill parameters are measured values. `half_saturation_mM` defaults to the published detection threshold
(constants.py) times `K_OVER_THRESHOLD`, an arbitrary factor you must justify or fit; it is a named parameter, not a result.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Mapping, Optional

import numpy as np

from .constants import QUALITIES, THRESHOLD_MM
from .tongue import Person

K_OVER_THRESHOLD = 20.0   # ASSUMPTION: half-saturation = 20 x detection threshold. Not from a source; vary it.
PEAK_RATE_PER_PORE_HZ = 5.0   # ASSUMPTION: events per second per pore at saturation. Not from a source; vary it.


def hill(c, k: float, n: float = 1.0):
    """Fraction of maximal response at concentration c (mM). Zero at zero, 0.5 at c = k, tends to 1."""
    if k <= 0 or n <= 0:
        raise ValueError("k and n must be positive")
    c = np.asarray(c, dtype=float)
    if np.any(c < 0):
        raise ValueError("concentration cannot be negative")
    cn = c ** n
    return cn / (cn + k ** n)


@dataclass(frozen=True)
class SensorType:
    quality: str
    half_saturation_mM: float
    hill_n: float = 1.0
    peak_rate_per_pore_hz: float = PEAK_RATE_PER_PORE_HZ

    def mean_rate(self, conc_mM, person: Person, area_cm2: float):
        """Mean event rate (per second) over the covered tongue area."""
        return (person.pores(area_cm2) * person.gain_for(self.quality) * self.peak_rate_per_pore_hz
                * hill(conc_mM, self.half_saturation_mM, self.hill_n))


def default_bank(k_over_threshold: float = K_OVER_THRESHOLD, qualities=("sweet", "sour", "salty", "bitter")) -> Dict[str, SensorType]:
    return {q: SensorType(q, THRESHOLD_MM[q].value * k_over_threshold) for q in qualities}


def expected_counts(bank: Mapping[str, SensorType], stimulus_mM: Mapping[str, float], person: Person,
                    area_cm2: float, window_s: float) -> Dict[str, float]:
    """Expected event count per sensor type in a time window. Qualities absent from the stimulus get zero concentration."""
    if window_s < 0:
        raise ValueError("window must be non-negative")
    return {q: float(s.mean_rate(stimulus_mM.get(q, 0.0), person, area_cm2) * window_s) for q, s in bank.items()}


def sample_counts(bank, stimulus_mM, person, area_cm2, window_s, rng: np.random.Generator) -> Dict[str, int]:
    """One Poisson draw per sensor type."""
    mu = expected_counts(bank, stimulus_mM, person, area_cm2, window_s)
    return {q: int(rng.poisson(m)) for q, m in mu.items()}


def dprime_poisson(mu_signal: float, mu_background: float) -> float:
    """Sensitivity of an ideal observer who sees one Poisson count and must say whether the stimulus is present.
    Uses the variance-stabilised form (sqrt transform: a Poisson count's square root has variance about 1/4)."""
    if mu_signal < 0 or mu_background < 0:
        raise ValueError("expected counts must be non-negative")
    return 2.0 * (math.sqrt(mu_signal) - math.sqrt(mu_background))


def detection_threshold_mM(bank_sensor: SensorType, person: Person, area_cm2: float, window_s: float,
                           dprime: float = 1.0, background_rate_hz: float = 0.0, c_max: float = 1e6) -> float:
    """Smallest concentration whose count gives `dprime` against a fixed background event rate (bisection)."""
    if dprime <= 0 or window_s <= 0:
        raise ValueError("dprime and window must be positive")
    bg = background_rate_hz * window_s

    def d(c: float) -> float:
        mu = bank_sensor.mean_rate(c, person, area_cm2) * window_s + bg
        return dprime_poisson(mu, bg)

    if d(c_max) < dprime:
        return float("inf")
    lo, hi = 0.0, c_max
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if d(mid) >= dprime:
            hi = mid
        else:
            lo = mid
    return hi


def perceived_intensity(rate_hz: float, scale: float, exponent: float) -> float:
    """Psychophysical read-out: intensity = scale * rate^exponent (Stevens-type power law, wu_zhao_2020-style outputs feed this).
    `scale` fixes the unit; between people it is NOT comparable (bartoshuk_2000), so cross-person claims use ratios."""
    if rate_hz < 0 or scale <= 0 or exponent <= 0:
        raise ValueError("rate must be >= 0; scale and exponent must be > 0")
    return scale * rate_hz ** exponent


def perceived_by_quality(rates_hz: Mapping[str, float], exponents: Mapping[str, float], scale: float = 1.0) -> Dict[str, float]:
    """Apply the psychophysical read-out per quality. The receptor stage cannot produce an exponent above its Hill n
    (see tests), so the Stevens exponent lives here, in the read-out, and is a named input, not an emergent result."""
    missing = [q for q in rates_hz if q not in exponents]
    if missing:
        raise ValueError(f"exponent required for every quality; missing {missing}")
    return {q: perceived_intensity(r, scale, exponents[q]) for q, r in rates_hz.items()}
