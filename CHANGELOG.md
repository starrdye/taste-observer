# Changelog

## 0.1.0 (2026-11-28)
First public version.
- Cited constants with a source key for every published number; references verified against Crossref.
- Diffusion solver (checked against the closed-form solution), person model, Hill sensor bank with Poisson counts, d-prime and detection thresholds.
- Mixture mechanisms (independent, symmetric shared pool, asymmetric competition) and validation helpers.
- Interactive demo page whose JavaScript maths is tested against the Python package.
- First result: untuned receptor-level competition does no better than chance at the published suppression ordering.
- 62 tests; mutation check catches 49 of 49.
