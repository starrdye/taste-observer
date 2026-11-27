# Contributing

Thanks for looking. This is early research code, so correctness matters more than features.

## Ground rules
1. **Every published number needs a source key.** Add the source to `docs/REFERENCES.md` (author, year, journal, DOI, and how much of it you read), then cite its key in the code. `tests/test_references.py` fails if a cited key is missing.
2. **Name your assumptions.** A value that is not from a source must be a named constant marked `ASSUMPTION` in the code, and the README must say so.
3. **Do not tune to the validation targets.** Published results used for checking (for example the mixture suppression in `validation.py`) must not be fitted to. If you must fit, say so and hold out a different result.
4. **Report negative results as results.**
5. **Tests first.** New behaviour needs a test that would fail if the behaviour broke. Prefer closed-form or hand-derived expected values to snapshots.

## Setup and checks
```bash
pip install numpy pytest
python -m pytest -q                 # all tests must pass
python tools/mutate.py              # every mutation must be caught; add entries for new rules
PYTHONPATH=. python tools/make_banner.py --mutations N --mutations-total N   # refresh the banner from a real run
```
The demo needs `node` for `tests/test_demo_core.py` (skipped if node is absent).

## Pull requests
Keep them small, state what you checked and what you did not, and do not commit data you do not have the right to share.

## Reporting problems
Open an issue with the command you ran, what you expected and what happened. A wrong citation or number is a valid bug.
