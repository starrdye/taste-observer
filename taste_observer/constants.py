"""Published numbers the model starts from.

Nothing here was measured by this project. Each entry names its source (a key in docs/REFERENCES.md; a test fails if a
key is missing there) and says whether the number is copied as stated or is an interpretation of a range or phrase.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

QUALITIES = ("sweet", "sour", "salty", "bitter", "umami")


@dataclass(frozen=True)
class Sourced:
    value: float
    ref: str
    note: str = ""


@dataclass(frozen=True)
class Dist:
    """A published mean and spread for a population, with its range and sample size as reported."""
    mean: float
    sd: float
    lo: float
    hi: float
    n: int
    ref: str
    note: str = ""


# Detection thresholds, mM. The source review quotes human thresholds from older studies it cites (Indow 1966,
# Herrmann 1972, Yamaguchi 1987); this project read the review, not those studies.
THRESHOLD_MM = {
    "bitter": Sourced(0.005, "fstr2023", "text: 'several uM'; 5 uM is an interpretation"),
    "sour": Sourced(0.1, "fstr2023", "text: 'about 0.1 mM'"),
    "salty": Sourced(math.sqrt(1 * 10), "fstr2023", "text: 1 to 10 mM; geometric mean used (interpretation)"),
    "sweet": Sourced(math.sqrt(3 * 30), "fstr2023", "text: 3 to 30 mM; geometric mean used (interpretation)"),
    "umami": Sourced(1.0, "fstr2023", "text: 'about 1 mM'"),
}

# Power-law exponents of perceived intensity against concentration (magnitude estimation).
EXPONENT = {
    "sweet": Sourced(1.4, "intensity_scales_mix", "published 1.3 to 1.5 for sweet and salt; midpoint used (interpretation)"),
    "salty": Sourced(1.4, "sensory_scales_taste", "NaCl 1.4 in one study; 1.3 to 1.5 across studies; midpoint"),
    "sour": Sourced(1.05, "intensity_scales_mix", "published 1.0 to 1.1; midpoint (interpretation)"),
    "bitter": Sourced(1.05, "sensory_scales_taste", "quinine 1.0 in one study; 1.0 to 1.1 across studies; midpoint"),
}
EXPONENT_RANGE = {"sweet": (1.3, 1.5), "salty": (1.3, 1.5), "sour": (1.0, 1.1), "bitter": (1.0, 1.1)}
# No source for umami was found in this project's searches, so no default exists: asking for it raises KeyError.

# Anatomy of the living human tongue (one study; 10 to 12 people; the range is the 'spread between people' to model).
PORE_DENSITY_CM2 = Dist(193.0, 133.0, 36.0, 511.0, 10, "fp_pores_1990", "taste pores per cm2, n=10")
PAPILLA_DENSITY_CM2 = Dist(41.1, 16.8, 22.1, 73.6, 12, "fp_pores_1990", "fungiform papillae per cm2, 12 people mapped")
PORES_PER_PAPILLA = Dist(3.75, 1.4, 0.0, 22.0, 10, "fp_pores_1990", "mean per subject; 0 to 22 per papilla")

# Published mixture-suppression results the model is checked against (see validation.py).
MIXTURE_MAX_SUPPRESSION_PCT = {  # strongest suppression in the quaternary mixture, general Labeled Magnitude Scale
    "sweet": Sourced(42.7, "mixture_2010", "0.56 M sucrose in sucrose+NaCl+citric acid+quinine"),
    "salty": Sourced(84.5, "mixture_2010", "0.32 M NaCl"),
    "sour": Sourced(83.2, "mixture_2010", "10 mM citric acid"),
    "bitter": Sourced(86.2, "mixture_2010", "0.18 mM quinine sulfate"),
}
