"""A person's tongue: how many taste pores per unit area, and a per-quality receptor gain.

Anatomy comes from published density statistics (constants.py). Sampling pore and papilla density independently is an
assumption: this project found no published correlation between them. The per-quality gain has no published spread
that this project could use, so it defaults to exactly 1 and any spread must be asked for with `gain_sigma`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict

import numpy as np

from .constants import PAPILLA_DENSITY_CM2, PORE_DENSITY_CM2, QUALITIES


def gamma_params(mean: float, sd: float) -> tuple:
    """Shape and scale of the gamma distribution with this mean and standard deviation."""
    if mean <= 0 or sd <= 0:
        raise ValueError("mean and sd must be positive")
    return (mean / sd) ** 2, sd ** 2 / mean


@dataclass(frozen=True)
class Person:
    pore_density_cm2: float
    papilla_density_cm2: float
    gain: Dict[str, float] = field(default_factory=lambda: {q: 1.0 for q in QUALITIES})

    def pores(self, area_cm2: float) -> float:
        """Expected number of taste pores under `area_cm2` of tongue."""
        if area_cm2 < 0:
            raise ValueError("area must be non-negative")
        return self.pore_density_cm2 * area_cm2

    def gain_for(self, quality: str) -> float:
        return self.gain.get(quality, 1.0)

    def with_pore_density(self, pore_density_cm2: float) -> "Person":
        return Person(pore_density_cm2, self.papilla_density_cm2, dict(self.gain))

    def with_gain(self, quality: str, g: float) -> "Person":
        if g < 0:
            raise ValueError("gain must be non-negative")
        gains = dict(self.gain)
        gains[quality] = g
        return Person(self.pore_density_cm2, self.papilla_density_cm2, gains)


def reference_person() -> Person:
    """The mean of the published density statistics (not a measured individual)."""
    return Person(PORE_DENSITY_CM2.mean, PAPILLA_DENSITY_CM2.mean)


def sample_people(n: int, rng: np.random.Generator, gain_sigma: float = 0.0) -> list:
    """Draw n people: pore and papilla density from gamma distributions with the published mean and sd; gain is
    log-normal with median 1 and log-sd `gain_sigma` (0 means every gain is exactly 1)."""
    if n < 0 or gain_sigma < 0:
        raise ValueError("n and gain_sigma must be non-negative")
    ks, th = gamma_params(PORE_DENSITY_CM2.mean, PORE_DENSITY_CM2.sd)
    kp, tp = gamma_params(PAPILLA_DENSITY_CM2.mean, PAPILLA_DENSITY_CM2.sd)
    pores = rng.gamma(ks, th, size=n)
    papillae = rng.gamma(kp, tp, size=n)
    out = []
    for i in range(n):
        g = {q: float(np.exp(rng.normal(0.0, gain_sigma))) if gain_sigma > 0 else 1.0 for q in QUALITIES}
        out.append(Person(float(pores[i]), float(papillae[i]), g))
    return out
