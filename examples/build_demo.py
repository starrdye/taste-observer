"""Builds demo/index.html: one self-contained page (no network). All numbers on it come from the taste_observer package at build
time (transport profiles, published constants, the random-strength statistics) or from demo/core.js, which is tested against
the package. Run:  PYTHONPATH=. python examples/build_demo.py
"""
import json
from pathlib import Path

import numpy as np

from taste_observer import mixture as mx
from taste_observer import observer as ob
from taste_observer import tongue
from taste_observer import transport as tr
from taste_observer import validation as va
from taste_observer.constants import (EXPONENT_RANGE, PAPILLA_DENSITY_CM2, PORE_DENSITY_CM2, THRESHOLD_MM)

ROOT = Path(__file__).resolve().parents[1]

# ---- 1) transport data (the demo's own illustrative choices: D and slab thickness are NOT from a source) -------------------------
D, DX, DT, CELLS = 1e-9, 2e-6, 0.002, 300                   # m2/s; 2 um cells; 0.6 mm slab
TIMES = [0.25, 0.5, 1, 2, 4, 8, 16]
steps = int(round(max(TIMES) / DT))
hist = tr.diffuse_1d(np.zeros(CELLS), D, DX, DT, steps, surface=lambda t: 1.0)
x_um = ((np.arange(CELLS) + 0.5) * DX * 1e6)
keep = np.arange(0, CELLS, 3)
profiles = {}
for t in TIMES:
    k = int(round(t / DT))
    exact = tr.semi_infinite_erfc((np.arange(CELLS) + 0.5) * DX, k * DT, D, 1.0)
    import math
    profiles[str(t)] = dict(num=[round(float(v), 5) for v in hist[k][keep]], exact=[round(float(v), 5) for v in exact[keep]],
                            max_err=float(np.max(np.abs(hist[k] - exact))),
                            # the closed form assumes an infinitely deep layer; this is the size of the closed end's effect at this time
                            closed_end=math.erfc(CELLS * DX / (2.0 * math.sqrt(D * k * DT))))
depth_um = 50.0
ser_t = [round(i * DT, 3) for i in range(0, steps + 1, 100)]
ser_c = [round(tr.concentration_at_depth(hist[i], DX, depth_um * 1e-6), 5) for i in range(0, steps + 1, 100)]

# ---- 2) constants and the bank -------------------------------------------------------------------------------------------------
bank = ob.default_bank()
bank_k = {q: bank[q].half_saturation_mM for q in bank}
thr_pub = {q: THRESHOLD_MM[q].value for q in ("sweet", "sour", "salty", "bitter")}

# ---- 3) the random-strength statistic from examples/mixture_suppression.py, recomputed here with the same seed ---------------------
STIM = {"sweet": 560.0, "salty": 320.0, "sour": 10.0, "bitter": 0.18}
person = tongue.reference_person()
rng = np.random.default_rng(0)
n, hits, same = 5000, 0, 0
pub_order = va.rank_order(va.published_suppression())
for _ in range(n):
    st = {q: float(rng.uniform(0.0, 5.0)) for q in bank}
    sp = mx.asymmetric_quaternary_suppression(bank, STIM, person, 1.0, st)
    hits += va.check_sweet_least_suppressed(sp)
    same += va.rank_order(sp) == pub_order
sym = mx.quaternary_suppression(bank, STIM, person, 1.0, 1.0)

data = dict(
    transport=dict(D=D, slab_um=CELLS * DX * 1e6, x_um=[round(float(v), 2) for v in x_um[keep]], times=TIMES, profiles=profiles,
                   depth_um=depth_um, series_t=ser_t, series_c=ser_c),
    bank_k=bank_k, thr_pub=thr_pub, peak=ob.PEAK_RATE_PER_PORE_HZ, k_over=ob.K_OVER_THRESHOLD,
    pores=dict(mean=PORE_DENSITY_CM2.mean, sd=PORE_DENSITY_CM2.sd, lo=PORE_DENSITY_CM2.lo, hi=PORE_DENSITY_CM2.hi, n=PORE_DENSITY_CM2.n),
    papillae=dict(mean=PAPILLA_DENSITY_CM2.mean, lo=PAPILLA_DENSITY_CM2.lo, hi=PAPILLA_DENSITY_CM2.hi),
    published=va.published_suppression(), stim=STIM, exponent_range={k: list(v) for k, v in EXPONENT_RANGE.items()},
    mixture=dict(n=n, sweet_least_pct=100.0 * hits / n, same_order_pct=100.0 * same / n, symmetric={k: round(v, 2) for k, v in sym.items()}),
)

core = (ROOT / "demo" / "core.js").read_text()
html = (ROOT / "demo" / "template.html").read_text().replace("/*DATA*/", "const DATA = " + json.dumps(data) + ";").replace("/*CORE*/", core)
(ROOT / "demo" / "index.html").write_text(html)
print("wrote demo/index.html", len(html), "bytes;", "transport max error at 8 s:", round(profiles["8"]["max_err"], 5),
      "| sweet-least %.1f%% same-order %.1f%%" % (data["mixture"]["sweet_least_pct"], data["mixture"]["same_order_pct"]))
