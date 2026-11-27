"""Example 1: does a receptor-level model reproduce taste-mixture suppression?

Runs the models in taste_observer.mixture against the published pattern (Green et al. 2010, key mixture_2010) with NO
tuning, and prints the result either way. Run:  python examples/mixture_suppression.py

What to read from the output:
  * Independent channels predict zero suppression; the published suppression is 43 to 86 percent. That null is rejected
    by construction of the data, not by this model.
  * A symmetric shared pool suppresses all four qualities equally, so it cannot predict that sweet is least suppressed.
  * An asymmetric model CAN produce the ordering, but only if you hand it per-quality strengths. Strengths chosen to
    fit the ordering are not evidence of a mechanism; this script labels them as inputs and shows a sweep, not a fit.
"""
import numpy as np

from taste_observer import mixture as mx
from taste_observer import observer as ob
from taste_observer import tongue
from taste_observer import validation as va
from taste_observer.constants import MIXTURE_MAX_SUPPRESSION_PCT

# Concentrations of the four equi-intense stimuli used in the cited study, converted from the reported molarities.
STIM = {"sweet": 560.0, "salty": 320.0, "sour": 10.0, "bitter": 0.18}      # mM
person = tongue.reference_person()
bank = ob.default_bank()

print("Published (mixture_2010), maximum suppression in the quaternary mixture, %:", va.published_suppression())
print("\n1) Independent channels (pool_fraction = 0):", mx.quaternary_suppression(bank, STIM, person, 1.0, 0.0))
sym = mx.quaternary_suppression(bank, STIM, person, 1.0, 1.0)
print("2) Symmetric shared pool (pool_fraction = 1):", {k: round(v, 1) for k, v in sym.items()},
      "| sweet strictly least?", va.check_sweet_least_suppressed(sym), "| rank agreement:", va.rank_agreement(sym))

print("\n3) Asymmetric competition: how often does a RANDOM strength vector reproduce the published ordering?")
rng = np.random.default_rng(0)
n, hits, ranks, maes = 5000, 0, [], []
pub_order = va.rank_order(va.published_suppression())
same_order = 0
for _ in range(n):
    st = {q: float(rng.uniform(0.0, 5.0)) for q in bank}
    sp = mx.asymmetric_quaternary_suppression(bank, STIM, person, 1.0, st)
    hits += va.check_sweet_least_suppressed(sp)
    ranks.append(va.rank_agreement(sp))
    maes.append(va.mean_abs_error_pct(sp))
    same_order += va.rank_order(sp) == pub_order
ranks = np.array([r for r in ranks if r == r])
print(f"   {n} random strength vectors (each uniform on 0..5):")
print(f"   sweet strictly least suppressed in {100 * hits / n:.1f}% of draws (chance for one of four qualities would be 25%)")
print(f"   exact published ordering of all four in {100 * same_order / n:.1f}% of draws (chance for 24 orderings would be 4.2%)")
print(f"   median rank agreement {np.median(ranks):.2f}; median mean-absolute-error {np.median(maes):.1f} percentage points")
print("\nThe strengths are free inputs here, so these rates say how easy the ordering is to produce, not what the strengths are.")
print("A reportable result needs the strengths to be set from independent data (for example receptor binding), then tested.")
