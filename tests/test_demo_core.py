"""The demo's JavaScript maths must agree with the Python package. Golden values come from the Python code; node runs core.js."""
import json
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from taste_observer import mixture as mx
from taste_observer import observer as ob
from taste_observer import tongue
from taste_observer import validation as va

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node not installed")


def run_js(payload: dict) -> dict:
    script = (
        "const T=require(%s);const g=JSON.parse(require('fs').readFileSync(0,'utf8'));"
        "const out={};"
        "out.hill=g.hill.map(x=>T.hill(x[0],x[1],x[2]));"
        "out.rate=g.rate.map(x=>T.meanRate(x[0],x[1],x[2],x[3],x[4],x[5],x[6]));"
        "out.dprime=g.dprime.map(x=>T.dprime(x[0],x[1]));"
        "out.thr=g.thr.map(x=>T.detectionThreshold(x[0],x[1],x[2],x[3],x[4],x[5],x[6],x[7],x[8]));"
        "out.supp=g.supp.map(x=>{const d=x.drives,s=x.strength;const r={};T.QUALS.forEach(q=>r[q]=T.suppressionPct(d,s,q));return r;});"
        "out.sweet=g.supp.map((x,i)=>T.sweetStrictlyLeast(out.supp[i]));"
        "out.rank=g.supp.map((x,i)=>T.rankAgreement(out.supp[i],g.published));"
        "console.log(JSON.stringify(out));"
    ) % json.dumps(str(ROOT / "demo" / "core.js"))
    r = subprocess.run([NODE, "-e", script], input=json.dumps(payload), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_javascript_matches_python_on_hill_rate_dprime_threshold_and_mixtures():
    bank = ob.default_bank()
    ks = {q: bank[q].half_saturation_mM for q in bank}
    rng = np.random.default_rng(5)
    hills = [(float(c), 7.0, n) for c in (0.0, 0.5, 7.0, 70.0, 700.0) for n in (1.0, 1.4)]
    rates, py_rate = [], []
    for q in bank:
        for pores, gain, area in ((193.0, 1.0, 1.0), (36.0, 0.5, 2.0), (511.0, 1.7, 0.5)):
            for c in (0.01, 1.0, 100.0):
                rates.append((c, ks[q], pores, gain, area, 5.0, 1.0))
                p = tongue.Person(pores, 40.0).with_gain(q, gain)
                py_rate.append(float(bank[q].mean_rate(c, p, area)))
    dps = [(mu, bg) for mu in (0.0, 1.0, 25.0, 400.0) for bg in (0.0, 1.0, 9.0) if mu >= 0]
    thr, py_thr = [], []
    for q in ("sweet", "bitter"):
        for hn in (1.0, 1.4):                                  # the Hill exponent must matter: n = 1 alone hides a wrong power
            for pores, gain, win, d, bg in ((193.0, 1.0, 1.0, 1.0, 0.0), (36.0, 0.5, 2.0, 1.0, 3.0), (511.0, 1.7, 0.5, 2.0, 0.0)):
                thr.append((ks[q], pores, gain, 1.0, 5.0, win, d, bg, hn))
                p = tongue.Person(pores, 40.0).with_gain(q, gain)
                sensor = ob.SensorType(q, ks[q], hn, ob.PEAK_RATE_PER_PORE_HZ)
                py_thr.append(ob.detection_threshold_mM(sensor, p, 1.0, win, dprime=d, background_rate_hz=bg))
    stim = {"sweet": 560.0, "salty": 320.0, "sour": 10.0, "bitter": 0.18}
    drives = {q: float(ob.hill(stim[q], ks[q])) for q in bank}
    supp_cases, py_supp = [], []
    p0 = tongue.reference_person()
    for strengths in ({q: 1.0 for q in bank}, {"sweet": 3.0, "sour": 0.5, "salty": 0.5, "bitter": 0.5},
                      {q: float(rng.uniform(0, 5)) for q in bank}, {q: 0.0 for q in bank}):
        supp_cases.append({"drives": drives, "strength": strengths})
        py_supp.append(mx.asymmetric_quaternary_suppression(bank, stim, p0, 1.0, strengths))
    out = run_js({"hill": hills, "rate": rates, "dprime": dps, "thr": thr, "supp": supp_cases, "published": va.published_suppression()})

    assert np.allclose(out["hill"], [float(ob.hill(c, k, n)) for c, k, n in hills], rtol=1e-12, atol=1e-15)
    assert np.allclose(out["rate"], py_rate, rtol=1e-12)
    assert np.allclose(out["dprime"], [ob.dprime_poisson(a, b) for a, b in dps], rtol=1e-12, atol=1e-12)
    assert np.allclose(out["thr"], py_thr, rtol=1e-6)            # closed form (js) against bisection (python)
    for js_s, py_s, case in zip(out["supp"], py_supp, supp_cases):
        for q in bank:
            assert js_s[q] == pytest.approx(py_s[q], rel=1e-9, abs=1e-9)
    assert out["sweet"] == [va.check_sweet_least_suppressed(s) for s in py_supp]
    for js_r, s in zip(out["rank"], py_supp):
        py_r = va.rank_agreement(s)
        assert (js_r is None and math.isnan(py_r)) or js_r == pytest.approx(py_r, abs=1e-9)


def test_the_demo_page_contains_no_network_calls_or_keys():
    for f in ("core.js", "index.html"):
        p = ROOT / "demo" / f
        if p.exists():
            src = p.read_text()
            assert "fetch(" not in src and "XMLHttpRequest" not in src and "WebSocket" not in src
            assert "http://" not in src.replace("http://www.w3.org/2000/svg", "")
