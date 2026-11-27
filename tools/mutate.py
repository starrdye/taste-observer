"""Mutation check: break one rule at a time; the tests must fail for each. Restores every file byte for byte.
Usage: python tools/mutate.py"""
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
M = [
    ("observer.py", "return cn / (cn + k ** n)", "return cn / (cn + k)", "Hill ignores n in the denominator"),
    ("observer.py", "return cn / (cn + k ** n)", "return cn / (cn - k ** n)", "Hill sign flipped"),
    ("observer.py", "if k <= 0 or n <= 0:\n        raise ValueError(\"k and n must be positive\")", "if False:\n        raise ValueError(\"k and n must be positive\")", "Hill k and n not validated"),
    ("observer.py", "if np.any(c < 0):\n        raise ValueError(\"concentration cannot be negative\")", "if False:\n        raise ValueError(\"concentration cannot be negative\")", "negative concentration accepted"),
    ("observer.py", "* person.gain_for(self.quality) * self.peak_rate_per_pore_hz", "* self.peak_rate_per_pore_hz", "gain ignored in the sensor rate"),
    ("observer.py", "return (person.pores(area_cm2) * person.gain_for", "return (person.gain_for(self.quality) * person.gain_for", "pores replaced in the sensor rate"),
    ("observer.py", "return 2.0 * (math.sqrt(mu_signal) - math.sqrt(mu_background))", "return (math.sqrt(mu_signal) - math.sqrt(mu_background))", "d-prime missing the factor 2"),
    ("observer.py", "return 2.0 * (math.sqrt(mu_signal) - math.sqrt(mu_background))", "return 2.0 * (mu_signal - mu_background)", "d-prime without the sqrt transform"),
    ("observer.py", "if d(c_max) < dprime:\n        return float(\"inf\")", "if False:\n        return float(\"inf\")", "unreachable threshold not reported as infinite"),
    # (equivalent mutant, dropped: on a continuous function '>=' and '>' converge to the same threshold)
    ("observer.py", "bg = background_rate_hz * window_s", "bg = background_rate_hz", "background not scaled by the window"),
    ("observer.py", "return scale * rate_hz ** exponent", "return scale * rate_hz * exponent", "power law replaced by a product"),
    ("observer.py", "if dprime <= 0 or window_s <= 0:", "if False:", "dprime and window not validated"),
    ("observer.py", "return {q: float(s.mean_rate(stimulus_mM.get(q, 0.0), person, area_cm2) * window_s) for q, s in bank.items()}", "return {q: float(s.mean_rate(stimulus_mM.get(q, 0.0), person, area_cm2)) for q, s in bank.items()}", "window not applied to counts"),
    ("tongue.py", "return (mean / sd) ** 2, sd ** 2 / mean", "return (mean / sd), sd ** 2 / mean", "gamma shape wrong"),
    ("tongue.py", "return self.pore_density_cm2 * area_cm2", "return self.papilla_density_cm2 * area_cm2", "pores taken from the papilla density"),
    ("tongue.py", "float(np.exp(rng.normal(0.0, gain_sigma))) if gain_sigma > 0 else 1.0", "float(np.exp(rng.normal(0.1, gain_sigma))) if gain_sigma > 0 else 1.0", "gain median not one"),
    ("tongue.py", "if g < 0:\n            raise ValueError(\"gain must be non-negative\")", "if False:\n            raise ValueError(\"gain must be non-negative\")", "negative gain accepted"),
    ("tongue.py", "return Person(self.pore_density_cm2, self.papilla_density_cm2, gains)", "return Person(self.pore_density_cm2, self.papilla_density_cm2, dict(self.gain))", "with_gain does not apply the gain"),
    ("transport.py", "diag[-1] = 1.0 + r", "diag[-1] = 1.0 + 2.0 * r", "far end not closed (mass leaks)"),
    ("transport.py", "diag[0] = 1.0 + (3.0 * r if surface is not None else r)", "diag[0] = 1.0 + (2.0 * r if surface is not None else r)", "surface boundary coefficient wrong"),
    ("transport.py", "rhs[0] += 2.0 * r * surface(s * dt_s)", "rhs[0] += r * surface(s * dt_s)", "surface source term halved"),
    ("transport.py", "r = d_m2_s * dt_s / dx_m ** 2", "r = d_m2_s * dt_s / dx_m", "diffusion number wrong"),
    ("transport.py", "return length_m ** 2 / d_m2_s", "return length_m / d_m2_s", "diffusion time not squared"),
    ("transport.py", "return c_on_mM if (t % period) < duty * period - 1e-15 else 0.0", "return c_on_mM if (t % period) > duty * period - 1e-15 else 0.0", "pulse on and off swapped"),
    ("transport.py", "z = np.asarray(x_m, dtype=float) / (2.0 * math.sqrt(d_m2_s * t_s))", "z = np.asarray(x_m, dtype=float) / (math.sqrt(d_m2_s * t_s))", "analytic solution scale wrong"),
    ("mixture.py", "out[q] = capacity * ((1.0 - pool_fraction) * d + pool_fraction * shared)", "out[q] = capacity * ((1.0 - pool_fraction) * d + shared)", "shared fraction not applied"),
    ("mixture.py", "denom = max(1.0, total)", "denom = total if total > 0 else 1.0", "pool rescales even below the ceiling"),
    ("mixture.py", "others = sum(strength[k] * drives[k] for k in bank if k != q)", "others = sum(strength[k] * drives[k] for k in bank)", "a quality suppresses itself"),
    ("mixture.py", "out[q] = capacity * drives[q] / (1.0 + others)", "out[q] = capacity * drives[q] * (1.0 - others)", "competition formula changed"),
    ("mixture.py", "if missing:\n        raise ValueError(f\"strength required for every quality; missing {missing}\")", "if False:\n        raise ValueError(f\"strength required for every quality; missing {missing}\")", "missing strengths silently allowed"),
    ("mixture.py", "return 100.0 * (alone - in_mixture) / alone", "return 100.0 * (alone - in_mixture) / in_mixture if in_mixture else 0.0", "suppression percent uses the wrong base"),
    ("validation.py", "return all(s < v - rel_tol * max(1.0, abs(v)) for v in others)", "return all(s <= v for v in others)", "a tie counted as sweet least suppressed"),
    ("validation.py", "return float(np.polyfit(np.log(c), np.log(y), 1)[0])", "return float(np.polyfit(c, y, 1)[0])", "exponent fitted on linear axes"),
    ("validation.py", "return lo - tol <= exponent <= hi + tol", "return lo - tol < exponent < hi + tol", "exponent range made exclusive"),
    ("validation.py", "return float(\"nan\")                      # all model values tied", "return 0.0                                  # all model values tied", "tied model reported as zero agreement"),
    ("validation.py", "return float(np.mean([abs(model_supp[q] - pub[q]) for q in qs]))", "return float(np.mean([model_supp[q] - pub[q] for q in qs]))", "signed error instead of absolute"),
    ("constants.py", '"sweet": Sourced(42.7, "mixture_2010"', '"sweet": Sourced(47.2, "mixture_2010"', "a published number altered"),
    ("constants.py", '"salty": Sourced(84.5, "mixture_2010"', '"salty": Sourced(83.5, "mixture_2010"', "a second published number altered"),
    ("constants.py", "PORE_DENSITY_CM2 = Dist(193.0, 133.0, 36.0, 511.0, 10,", "PORE_DENSITY_CM2 = Dist(193.0, 33.0, 36.0, 511.0, 10,", "published pore spread altered"),
]


JS = [  # (file under demo/, old, new, what it breaks)  -- the JavaScript port must be pinned by tests/test_demo_core.py
    ("core.js", "return cn / (cn + Math.pow(k, n));", "return cn / (cn + k);", "JS Hill ignores n"),
    ("core.js", "return pores * area * gain * peak * hill(c, k, n);", "return pores * area * peak * hill(c, k, n);", "JS rate ignores gain"),
    ("core.js", "return 2 * (Math.sqrt(muSignal) - Math.sqrt(muBackground));", "return (Math.sqrt(muSignal) - Math.sqrt(muBackground));", "JS d-prime missing factor 2"),
    ("core.js", "var need = Math.pow(d / 2 + Math.sqrt(bg), 2) - bg;", "var need = Math.pow(d / 2, 2);", "JS threshold ignores the background"),
    ("core.js", "return k * Math.pow(h / (1 - h), 1 / n);", "return k * (h / (1 - h));", "JS threshold ignores n"),
    ("core.js", "return 100 * others / (1 + others);", "return 100 * others;", "JS suppression formula changed"),
    ("core.js", "if (q !== \"sweet\") continue;".replace("q !== ", "q === "), "if (q === \"sour\") continue;", "JS sweet check skips the wrong quality"),
    ("core.js", "if (j !== q) others += strength[j] * drives[j];", "others += strength[j] * drives[j];", "JS: a taste suppresses itself"),
    ("core.js", "if (!(s < v - relTol * Math.max(1, Math.abs(v)))) return false;", "if (!(s <= v)) return false;", "JS: a tie counted as sweet least"),
    ("core.js", "if (spread <= 1e-9 * Math.max(1, Math.max.apply(null, vals.map(Math.abs)))) return NaN;", "if (false) return NaN;", "JS: tied model not reported as NaN"),
]


def run_tests():
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True)


def main():
    if run_tests().returncode:
        print("baseline fails; fix first")
        return 2
    caught, survived = 0, []
    for f, old, new, why in M:
        p = ROOT / "taste_observer" / f
        src = p.read_text()
        if src.count(old) != 1:
            print(f"SKIP (pattern count {src.count(old)}): {why}")
            survived.append(why + " [pattern]")
            continue
        try:
            p.write_text(src.replace(old, new))
            r = run_tests()
        finally:
            p.write_text(src)
        ok = r.returncode != 0
        caught += ok
        if not ok:
            survived.append(why)
        print(("caught   " if ok else "SURVIVED ") + why)
    total = len(M)
    for f, old, new, why in JS:
        p = ROOT / "demo" / f
        src = p.read_text()
        total += 1
        if src.count(old) != 1:
            print(f"SKIP (pattern count {src.count(old)}): {why}")
            survived.append(why + " [pattern]")
            continue
        try:
            p.write_text(src.replace(old, new))
            r = run_tests()
        finally:
            p.write_text(src)
        ok = r.returncode != 0
        caught += ok
        if not ok:
            survived.append(why)
        print(("caught   " if ok else "SURVIVED ") + why)
    print(f"\n{caught} of {total} mutations caught")
    if survived:
        print("survivors:", survived)
    return 0 if not survived else 1


if __name__ == "__main__":
    sys.exit(main())
