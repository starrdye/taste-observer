// Core maths for the demo page. A direct JavaScript port of taste_observer/observer.py and mixture.py (the formulas only);
// tests/test_demo_core.py runs this file in node and compares it with the Python package, so the two cannot drift apart.
(function (root) {
  "use strict";
  var QUALS = ["sweet", "sour", "salty", "bitter"];

  function hill(c, k, n) {
    n = n || 1;
    if (!(k > 0) || !(n > 0)) throw new Error("k and n must be positive");
    if (c < 0) throw new Error("concentration cannot be negative");
    if (c === 0) return 0;
    var cn = Math.pow(c, n);
    return cn / (cn + Math.pow(k, n));
  }

  // Mean event rate per second: pores x area x gain x peak-rate-per-pore x hill(c).
  function meanRate(c, k, pores, gain, area, peak, n) {
    return pores * area * gain * peak * hill(c, k, n);
  }

  function dprime(muSignal, muBackground) {
    if (muSignal < 0 || muBackground < 0) throw new Error("expected counts must be non-negative");
    return 2 * (Math.sqrt(muSignal) - Math.sqrt(muBackground));
  }

  // Closed form of the Python bisection: smallest concentration giving d' against a fixed background rate.
  function detectionThreshold(k, pores, gain, area, peak, windowS, d, bgHz, n) {
    n = n || 1;
    var bg = (bgHz || 0) * windowS;
    var need = Math.pow(d / 2 + Math.sqrt(bg), 2) - bg;       // signal count needed above the background
    var cap = pores * area * gain * peak * windowS;           // count at saturation
    var h = need / cap;
    if (h >= 1) return Infinity;
    if (h <= 0) return 0;
    return k * Math.pow(h / (1 - h), 1 / n);
  }

  // Asymmetric competition: response_q = cap * d_q / (1 + sum_{j != q} s_j d_j). Suppression of q in the full mixture
  // versus alone (alone: the other drives are zero) is therefore 100 * others / (1 + others).
  function suppressionPct(drives, strength, q) {
    var others = 0;
    for (var i = 0; i < QUALS.length; i++) {
      var j = QUALS[i];
      if (j !== q) others += strength[j] * drives[j];
    }
    return 100 * others / (1 + others);
  }

  function sweetStrictlyLeast(supp, relTol) {
    relTol = relTol === undefined ? 1e-6 : relTol;
    var s = supp.sweet;
    for (var i = 0; i < QUALS.length; i++) {
      var q = QUALS[i];
      if (q === "sweet") continue;
      var v = supp[q];
      if (!(s < v - relTol * Math.max(1, Math.abs(v)))) return false;
    }
    return true;
  }

  function ranks(vals) {
    var idx = vals.map(function (v, i) { return [v, i]; }).sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; });
    var r = new Array(vals.length);
    idx.forEach(function (p, pos) { r[p[1]] = pos; });
    return r;
  }

  function corr(a, b) {
    var n = a.length, ma = a.reduce(function (x, y) { return x + y; }, 0) / n, mb = b.reduce(function (x, y) { return x + y; }, 0) / n;
    var sa = 0, sb = 0, sab = 0;
    for (var i = 0; i < n; i++) { sa += (a[i] - ma) * (a[i] - ma); sb += (b[i] - mb) * (b[i] - mb); sab += (a[i] - ma) * (b[i] - mb); }
    return sab / Math.sqrt(sa * sb);
  }

  // Spearman rank agreement with the published values; NaN when the model values are all tied (no ranking exists).
  function rankAgreement(supp, published) {
    var qs = QUALS.filter(function (q) { return q in supp && q in published; });
    var vals = qs.map(function (q) { return supp[q]; });
    var spread = Math.max.apply(null, vals) - Math.min.apply(null, vals);
    if (spread <= 1e-9 * Math.max(1, Math.max.apply(null, vals.map(Math.abs)))) return NaN;
    return corr(ranks(vals), ranks(qs.map(function (q) { return published[q]; })));
  }

  // One Poisson draw: Knuth for small means, a rounded normal for large ones.
  function poisson(mu, rnd) {
    rnd = rnd || Math.random;
    if (mu <= 0) return 0;
    if (mu < 30) {
      var L = Math.exp(-mu), k = 0, p = 1;
      do { k++; p *= rnd(); } while (p > L);
      return k - 1;
    }
    var u1 = Math.max(rnd(), 1e-12), u2 = rnd();
    var z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
    return Math.max(0, Math.round(mu + Math.sqrt(mu) * z));
  }

  var api = { QUALS: QUALS, hill: hill, meanRate: meanRate, dprime: dprime, detectionThreshold: detectionThreshold,
              suppressionPct: suppressionPct, sweetStrictlyLeast: sweetStrictlyLeast, rankAgreement: rankAgreement, poisson: poisson };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.TasteCore = api;
})(typeof window !== "undefined" ? window : this);
