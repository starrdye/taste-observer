# taste-observer

A small, open, tested simulator of **peripheral taste**: a person's tongue (taste-pore density), a bank of receptor sensors
(one per taste quality) with per-person gain, and an observer that turns a stimulus into noisy counts, thresholds and
perceived intensity. The design follows the vision-science toolbox ISETBio (stimulus, then receptor mosaic, then observer),
applied to taste.

**Status: early research code (v0.1).** It does not predict how food tastes, and it is not validated against human data.
Taste is not flavour: smell and mouthfeel are out of scope.

## What is here, and how far to trust it
| Part | What it does | State |
|---|---|---|
| `transport.py` | diffusion of a tastant into the tongue-surface layer | solver checked against the closed-form solution; **not** a reproduction of the published porous-tongue model |
| `tongue.py` | people with pore and papilla density sampled from published statistics | density statistics are from one small study (n = 10 to 12) |
| `observer.py` | Hill sensors, Poisson counts, d-prime, detection thresholds, power-law read-out | maths tested; Hill half-saturation and peak rate are **named assumptions**, not measurements |
| `mixture.py`, `validation.py` | candidate mixture-suppression mechanisms and checks against a published result | see the result below |
| `docs/REFERENCES.md` | every source, with DOI and how much of it was read | a test fails if code cites an undefined key |

## First result (examples/mixture_suppression.py)
Against Green et al. (2010), who found sweetness the least suppressed taste in mixtures (up to 42.7% against 83 to 86% for the
others): independent receptor channels predict zero suppression; a symmetric shared pool predicts the same suppression for all
four tastes (so it cannot rank them); and random asymmetric strengths reproduce "sweet least suppressed" in 22.5% of draws
(25% is chance for one of four) and the full published ordering in 3.9% (chance 4.2%). **A receptor-level competition model with
untuned strengths does no better than chance here.** That is a negative result about this model family, not about taste.

## Quick start
```
pip install numpy pytest
python -m pytest -q                      # 62 tests
python tools/mutate.py                   # breaks one rule at a time; the tests must fail for each (49 of 49 when last run)
PYTHONPATH=. python examples/mixture_suppression.py
PYTHONPATH=. python examples/build_demo.py && open demo/index.html   # interactive demo, no network needed
```

## Demo
`demo/index.html` is one self-contained page: scrub a tastant diffusing into the tongue surface (solver against the closed form), change a person's pore density and receptor gain and watch the response and detection threshold, and try mixture strengths against the published suppression. Its maths (`demo/core.js`) is tested against the Python package, so the two cannot drift apart. The demo's diffusivity and layer thickness are illustrative choices, not from a source, and the page says so.

## Limits you should know about
- No umami: no usable exponent source was found, so asking for one raises an error instead of returning a guess.
- Cross-person comparisons use ratios only: magnitude ratings are not comparable across individuals (Bartoshuk 2000).
- Per-quality receptor gain has no published spread, so it defaults to exactly 1; any spread is an input you must justify.
- The porous-medium tongue and spiking-network models in the literature are cited, not reimplemented. Neither had public code
  when checked (the spiking model's code is "available on reasonable request").
- Single-author, pre-validation. Please open an issue if a number or citation is wrong.

## Citing
See `CITATION.cff` and `docs/REFERENCES.md`. A Zenodo DOI will be minted at the first tagged release.

## Licence
MIT.
