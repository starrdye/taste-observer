<p align="center"><img src="docs/assets/banner.svg" alt="taste-observer: peripheral taste, simulated" width="100%"></p>

<p align="center">
  <a href="LICENSE"><img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-3fb950"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-3776ab">
  <img alt="status: early research code" src="https://img.shields.io/badge/status-early%20research%20code-e3b341">
  <img alt="not validated against human data" src="https://img.shields.io/badge/validated%20on%20humans-no-f0883e">
</p>

**taste-observer** is a small, open, tested simulator of *peripheral taste*: a person's tongue (taste-pore density), a bank of receptor sensors (one per taste quality) with per-person gain, and an observer that turns a stimulus into noisy counts, detection thresholds and perceived intensity. Its design follows the vision-science toolbox [ISETBio](https://github.com/isetbio/isetbio) (stimulus, then receptor mosaic, then observer), applied to taste.

> **Read this first.** This is v0.1 research code. It does **not** predict how food tastes, it is **not validated against human data**, and taste is not flavour: smell and mouthfeel are out of scope.

## Try it in 30 seconds
```bash
pip install numpy pytest
PYTHONPATH=. python examples/build_demo.py && open demo/index.html     # interactive page, no network
```
`demo/index.html` is one self-contained page: scrub a tastant diffusing into the tongue surface (solver against the closed-form answer), change a person's pore density and receptor gain, and try mixture strengths against the published suppression. Its maths (`demo/core.js`) is tested against the Python package so the two cannot drift apart. The demo's diffusivity and layer thickness are illustrative choices, and the page says so.

## First result
Does receptor-level competition explain why **sweetness is suppressed least in taste mixtures**? Green et al. (2010) found sweetness suppressed by up to 42.7% in a four-taste mixture and the other three by 83 to 86%.

<p align="center"><img src="docs/assets/mixture_result.svg" alt="Suppression in a four-taste mixture: symmetric shared-pool model against published values" width="640"></p>

| Model | What it predicts |
|---|---|
| Independent channels | 0% suppression for every taste |
| Symmetric shared pool | the same 67.3% for every taste, so it cannot say which is least suppressed |
| Asymmetric competition, 5,000 random strength vectors | "sweet least suppressed" in **22.5%** of draws (chance for one of four: 25%); the full published ordering in **3.9%** (chance: 4.2%) |

**Untuned receptor-level competition does no better than chance here.** That is a negative result about this model family, not about taste. You can choose strengths that reproduce the ordering, but they are free inputs, so that is fitting and not an explanation. A reportable explanation needs the strengths set from independent data (for example receptor binding) and then tested. Reproduce it: `PYTHONPATH=. python examples/mixture_suppression.py`.

## What is here, and how far to trust it
| Part | What it does | State |
|---|---|---|
| [`transport.py`](taste_observer/transport.py) | diffusion of a tastant into the tongue-surface layer | solver checked against the closed-form solution; **not** a reproduction of the published porous-medium model |
| [`tongue.py`](taste_observer/tongue.py) | people with pore and papilla density sampled from published statistics | the statistics come from one small study (n = 10 to 12) |
| [`observer.py`](taste_observer/observer.py) | Hill sensors, Poisson counts, d-prime, detection thresholds, power-law read-out | maths tested; Hill half-saturation (20 x the detection threshold) and peak rate are **named assumptions**, not measurements |
| [`mixture.py`](taste_observer/mixture.py), [`validation.py`](taste_observer/validation.py) | candidate mixture mechanisms; checks against a published result | the published suppression is the held-out check, never a fitting target |
| [`docs/REFERENCES.md`](docs/REFERENCES.md) | every source, with DOI and how much of it was read | a test fails if code cites a key that is not defined there |

## Quality checks
```bash
python -m pytest -q          # 62 tests: closed-form checks, hand-derived values, citation discipline
python tools/mutate.py       # breaks one rule at a time; the tests must fail for each (49 of 49 caught when last run)
```

## Known limits
- **Detection thresholds are unrealistic.** The model's d-prime = 1 threshold is about 190 times lower than published human thresholds, because it has no internal noise or decision criterion. The demo shows this on screen.
- **No umami.** No usable exponent source was found, so asking for one raises an error instead of returning a guess.
- **Cross-person comparisons use ratios only.** Magnitude ratings are not comparable across individuals (Bartoshuk 2000).
- **Per-quality receptor gain has no published spread**, so it defaults to exactly 1; any spread is an input you must justify.
- **Not reimplemented:** the porous-medium tongue models and the spiking-network model in the literature are cited, not reproduced. Neither had public code when checked (the spiking model's code is "available on reasonable request").
- Single author, pre-validation. Citation metadata was read from Crossref, but most papers were read as abstracts or excerpts, and `docs/REFERENCES.md` says which. Please open an issue if a number or citation is wrong.

## Related work
[ISETBio](https://github.com/isetbio/isetbio) (the design precedent); Wu and Zhao 2020 and 2021 (porous-medium tongue transport); Lazovsky et al. 2025 (spiking taste network); [BitterMatch](https://github.com/YuliSl/BitterMatch) (bitter receptor and ligand matching). None is a per-person taste observer; this project is a first small step, not a replacement for any of them. Full list with DOIs: [`docs/REFERENCES.md`](docs/REFERENCES.md).

## Citing
See [`CITATION.cff`](CITATION.cff) (GitHub shows a "Cite this repository" button) and cite the papers in `docs/REFERENCES.md` that your analysis relies on. A Zenodo DOI will be minted at the first tagged release.

## Contributing
Issues and pull requests welcome; see [`CONTRIBUTING.md`](CONTRIBUTING.md). The most useful contributions are corrections to numbers or citations, independent data for the competition strengths, and validation against published human data.

## Licence
MIT. See [`LICENSE`](LICENSE).
