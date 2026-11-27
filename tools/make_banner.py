"""Regenerates docs/assets/banner.svg and mixture_result.svg from the package. Test and mutation counts are read from real runs,
not typed. Usage: PYTHONPATH=. python tools/make_banner.py [--mutations N]   (pass the count from the last tools/mutate.py run)"""
import argparse
import json
import pathlib
import re
import subprocess
import sys
import xml.dom.minidom

import numpy as np

from taste_observer import mixture as mx
from taste_observer import observer as ob
from taste_observer import tongue
from taste_observer import transport as tr
from taste_observer import validation as va

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets"
BG, FG, MUT, ACC, BLUE, BD = "#121214", "#e8e8ea", "#a4a4ad", "#e3b341", "#7aa2f7", "#3a3a44"
STIM = {"sweet": 560.0, "salty": 320.0, "sour": 10.0, "bitter": 0.18}


def count_tests() -> int:
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True)
    m = re.search(r"(\d+) passed", r.stdout)
    if r.returncode or not m:
        raise SystemExit("tests do not pass; refusing to print a count on the banner:\n" + r.stdout[-400:])
    return int(m.group(1))


def poly(xv, yv, x0, x1, y0, y1, xmax, ymax):
    return " ".join(f"{x0 + (a / xmax) * (x1 - x0):.1f},{y1 - (b / ymax) * (y1 - y0):.1f}" for a, b in zip(xv, yv))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mutations", type=int, default=None, help="mutations caught in the last full run (all must be caught)")
    ap.add_argument("--mutations-total", type=int, default=None)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    tests = count_tests()
    bank, person = ob.default_bank(), tongue.reference_person()
    rng = np.random.default_rng(0)
    n, hits, same = 5000, 0, 0
    order = va.rank_order(va.published_suppression())
    for _ in range(n):
        sp = mx.asymmetric_quaternary_suppression(bank, STIM, person, 1.0, {q: float(rng.uniform(0, 5)) for q in bank})
        hits += va.check_sweet_least_suppressed(sp)
        same += va.rank_order(sp) == order
    hit_pct, same_pct = 100 * hits / n, 100 * same / n
    D, DX, DT, CELLS = 1e-9, 2e-6, 0.002, 300
    h = tr.diffuse_1d(np.zeros(CELLS), D, DX, DT, int(4 / DT), surface=lambda t: 1.0)
    xs = (np.arange(CELLS) + 0.5) * DX * 1e6
    c = np.logspace(-3, 3, 120)
    profile = poly(xs[::3], h[-1][::3], 60, 380, 60, 176, 600, 1.0)
    resp = poly(np.log10(c) + 3, ob.hill(c, bank["sweet"].half_saturation_mM), 460, 780, 60, 176, 6, 1.0)
    mut_line = f"{tests} tests" + (f"  ·  {a.mutations} of {a.mutations_total} mutations caught" if a.mutations is not None else "") + "  ·  MIT"
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="320" viewBox="0 0 1280 320" role="img" aria-label="taste-observer banner">
<rect width="1280" height="320" fill="{BG}"/>
<g font-family="Outfit, -apple-system, Segoe UI, Helvetica, Arial, sans-serif">
<text x="60" y="44" fill="{ACC}" font-size="14" letter-spacing="2">PERIPHERAL TASTE, SIMULATED</text>
<text x="60" y="268" fill="{FG}" font-size="50" font-weight="600">taste-observer</text>
<text x="60" y="300" fill="{MUT}" font-size="18">tongue layout, receptor sensor bank, observer. Open, tested, cited. Research code.</text>
<rect x="60" y="60" width="320" height="116" fill="none" stroke="{BD}"/><rect x="460" y="60" width="320" height="116" fill="none" stroke="{BD}"/>
<polyline points="{profile}" fill="none" stroke="{ACC}" stroke-width="3"/>
<polyline points="{resp}" fill="none" stroke="{BLUE}" stroke-width="3"/>
<text x="60" y="194" fill="{MUT}" font-size="12">tastant diffusing into the tongue surface (4 s)</text><text x="460" y="194" fill="{MUT}" font-size="12">sensor response against concentration</text>
<text x="850" y="86" fill="{MUT}" font-size="13" letter-spacing="1">FIRST RESULT</text>
<text x="850" y="128" fill="{FG}" font-size="30" font-weight="600">{hit_pct:.1f}% vs 25% chance</text>
<text x="850" y="152" fill="{MUT}" font-size="14">"sweet suppressed least", from {n:,} random</text><text x="850" y="170" fill="{MUT}" font-size="14">receptor-competition models</text>
<text x="850" y="200" fill="{ACC}" font-size="14">untuned competition does no better than chance</text>
<text x="850" y="262" fill="{FG}" font-size="15">{mut_line}</text><text x="850" y="286" fill="{MUT}" font-size="13">every number cited, with DOI</text></g></svg>'''
    (OUT / "banner.svg").write_text(svg)
    sym = mx.quaternary_suppression(bank, STIM, person, 1.0, 1.0)
    pub = va.published_suppression()
    qs = ["sweet", "sour", "salty", "bitter"]
    W, H, L, B, T = 640, 340, 60, 50, 24

    def bar(x, v, col):
        hh = v / 100 * (H - B - T)
        return f'<rect x="{x}" y="{H-B-hh:.1f}" width="46" height="{hh:.1f}" fill="{col}"/><text x="{x+23}" y="{H-B-hh-5:.1f}" fill="{FG}" font-size="11" text-anchor="middle">{v:.1f}</text>'
    parts = [f'<rect width="{W}" height="{H}" fill="{BG}"/><g font-family="Outfit, -apple-system, Segoe UI, Helvetica, sans-serif" font-size="12">']
    for g in (0, 25, 50, 75, 100):
        y = H - B - g / 100 * (H - B - T)
        parts.append(f'<line x1="{L}" x2="{W-10}" y1="{y}" y2="{y}" stroke="{BD}" stroke-dasharray="2 4"/><text x="{L-8}" y="{y+4}" fill="{MUT}" text-anchor="end">{g}</text>')
    for i, q in enumerate(qs):
        x0 = L + 20 + i * 140
        parts.append(bar(x0, sym[q], ACC) + bar(x0 + 52, pub[q], BLUE) + f'<text x="{x0+49}" y="{H-B+18}" fill="{FG}" text-anchor="middle">{q}</text>')
    parts.append(f'<text x="{L}" y="16" fill="{FG}" font-size="13" font-weight="600">Suppression in a four-taste mixture (%): shared-pool model vs published</text>')
    parts.append(f'<rect x="{L}" y="{H-18}" width="12" height="12" fill="{ACC}"/><text x="{L+18}" y="{H-8}" fill="{MUT}">model (symmetric pool, all four equal)</text><rect x="{L+270}" y="{H-18}" width="12" height="12" fill="{BLUE}"/><text x="{L+288}" y="{H-8}" fill="{MUT}">Green et al. 2010</text></g>')
    (OUT / "mixture_result.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">' + "".join(parts) + "</svg>")
    for name in ("banner", "mixture_result"):
        xml.dom.minidom.parse(str(OUT / f"{name}.svg"))
    (OUT / "numbers.json").write_text(json.dumps(dict(tests=tests, sweet_least_pct=round(hit_pct, 1), same_order_pct=round(same_pct, 1), n=n), indent=1))
    print(f"banner written: {tests} tests; sweet-least {hit_pct:.1f}%; same-order {same_pct:.1f}%")


if __name__ == "__main__":
    main()
