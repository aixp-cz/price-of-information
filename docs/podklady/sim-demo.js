var SimDemo = (function () {
  var W = 1, L = 0.5, g = 2, load = 0.1, TOL = 1e-12, MAX_STEPS = 200;
  var TAIL_P = 0.9;

  function u(x) {
    return Math.pow(x, 1 - g) / (1 - g);
  }

  function uOrNeg(x) {
    return x > 0 ? u(x) : -Infinity;
  }

  function eu0(p) {
    return (1 - p) * u(W) + p * u(W - L);
  }

  function buys(P, p) {
    return u(W - P) >= eu0(p) - TOL;
  }

  function mean(a) {
    var s = 0;
    for (var i = 0; i < a.length; i++) s += a[i];
    return s / a.length;
  }

  function ceOf(meanU) {
    return Math.pow((1 - g) * meanU, 1 / (1 - g));
  }

  function veil(p) {
    var n = p.length, pe = mean(p), P = (1 + load) * pe * L;
    var pooled = buys(P, pe);
    var out = {
      u: new Array(n),
      insured: new Array(n),
      premium: new Array(n),
      prevent: new Array(n),
      status: pooled ? "converged" : "pool_collapsed"
    };
    for (var i = 0; i < n; i++) {
      out.insured[i] = pooled;
      out.u[i] = pooled ? u(W - P) : eu0(p[i]);
      out.premium[i] = pooled ? P : NaN;
      out.prevent[i] = false;
    }
    return out;
  }

  function privateIteration(p, info) {
    var n = p.length, P = (1 + load) * mean(p) * L;
    for (var step = 0; step < MAX_STEPS; step++) {
      var sum = 0, cnt = 0;
      for (var i = 0; i < n; i++) {
        if (buys(P, info[i])) { sum += p[i]; cnt++; }
      }
      if (cnt === 0) return { P: NaN, status: "no_buyers" };
      var Pnew = (1 + load) * (sum / cnt) * L;
      if (Math.abs(Pnew - P) < TOL) return { P: Pnew, status: "converged" };
      P = Pnew;
    }
    return { P: P, status: "max_steps" };
  }

  function priv(p, info) {
    var n = p.length, it = privateIteration(p, info);
    var out = {
      u: new Array(n),
      insured: new Array(n),
      premium: new Array(n),
      prevent: new Array(n),
      status: it.status
    };
    for (var i = 0; i < n; i++) {
      var ins = isFinite(it.P) && buys(it.P, info[i]);
      out.insured[i] = ins;
      out.u[i] = ins ? u(W - it.P) : eu0(p[i]);
      out.premium[i] = ins ? it.P : NaN;
      out.prevent[i] = false;
    }
    return out;
  }

  function disclosed(p, tested, prevention, r, c) {
    var n = p.length, pe = mean(p);
    var su = 0, cu = 0;
    for (var i = 0; i < n; i++) if (!tested[i]) { su += p[i]; cu++; }
    var Pu = cu > 0 ? (1 + load) * (su / cu) * L : 0;
    var buyU = u(W - Pu) >= eu0(pe) - TOL;
    var out = {
      u: new Array(n),
      insured: new Array(n),
      premium: new Array(n),
      prevent: new Array(n),
      status: "individual_prices"
    };
    for (var i = 0; i < n; i++) {
      var pi = p[i];
      if (tested[i] && prevention) {
        var opts = [];
        var P0 = (1 + load) * pi * L;
        var v0 = uOrNeg(W - P0);
        opts.push({ dec: v0, real: v0, ins: true, prev: false, prem: P0 });
        opts.push({ dec: eu0(pi), real: eu0(pi), ins: false, prev: false, prem: NaN });
        var q1 = pi * (1 - r);
        var P1 = (1 + load) * q1 * L;
        var v1 = uOrNeg(W - c - P1);
        opts.push({ dec: v1, real: v1, ins: true, prev: true, prem: P1 });
        var d3 = -Infinity;
        if (W - c - L > 0) {
          d3 = (1 - q1) * u(W - c) + q1 * u(W - c - L);
        }
        opts.push({ dec: d3, real: d3, ins: false, prev: true, prem: NaN });
        var best = -Infinity, idx = 0;
        for (var j = 0; j < opts.length; j++) {
          if (opts[j].dec > best + TOL) { best = opts[j].dec; idx = j; }
        }
        var o = opts[idx];
        out.insured[i] = o.ins;
        out.u[i] = o.real;
        out.premium[i] = o.prem;
        out.prevent[i] = o.prev;
      } else {
        var ins = tested[i] ? buys((1 + load) * pi * L, pi) : buyU;
        var prem = tested[i] ? (1 + load) * pi * L : Pu;
        out.insured[i] = ins;
        out.u[i] = ins ? u(W - prem) : eu0(pi);
        out.premium[i] = ins ? prem : NaN;
        out.prevent[i] = false;
      }
    }
    return out;
  }

  function summarize(out, p, ceVeil) {
    var n = p.length, ins = 0, premSum = 0, prev = 0, su = 0;
    for (var i = 0; i < n; i++) {
      su += out.u[i];
      if (out.insured[i]) { ins++; premSum += out.premium[i]; }
      if (out.prevent[i]) prev++;
    }
    var ce = ceOf(su / n);
    var res = {
      CE: ce,
      voi: (ce - ceVeil) / W * 100,
      insured_share: ins / n,
      premium: ins > 0 ? premSum / ins : NaN,
      prevention_share: prev / n
    };
    if (out.status) res.status = out.status;
    return res;
  }

  function referendum(regimeOut, veilOut, ceVeil) {
    var n = veilOut.u.length, res = {};
    ["private", "disclosed", "prevention"].forEach(function (name) {
      var ro = regimeOut[name], score = 0, ce = ceOf(mean(ro.u));
      for (var i = 0; i < n; i++) {
        var diff = ro.u[i] - veilOut.u[i];
        score += Math.abs(diff) <= TOL ? 0.5 : (diff > 0 ? 1 : 0);
      }
      res[name] = {
        ex_ante_prefer_veil: ceVeil > ce,
        ex_post_share_regime: score / n
      };
    });
    return res;
  }

  function compute(pop, opts) {
    opts = opts || {};
    var tail = !!opts.tail;
    var t = opts.t === undefined ? 1 : opts.t;
    var r = opts.r === undefined ? 0.5 : opts.r;
    var c = opts.c === undefined ? 0.005 : opts.c;
    var p = tail ? pop.tail : pop.base;
    var n = p.length;
    var tested = new Array(n);
    for (var i = 0; i < n; i++) tested[i] = pop.u[i] < t;

    var veilOut = veil(p);
    var ceVeil = ceOf(mean(veilOut.u));
    var veilSum = summarize(veilOut, p, ceVeil);
    veilSum.voi = 0;
    var pe = mean(p);
    var info = p.map(function (x, j) { return tested[j] ? x : pe; });
    var privOut = priv(p, info);
    var privSum = summarize(privOut, p, ceVeil);
    var disOut = disclosed(p, tested, false, r, c);
    var disSum = summarize(disOut, p, ceVeil);
    var preOut = disclosed(p, tested, true, r, c);
    var preSum = summarize(preOut, p, ceVeil);

    var meta = { n_tail: 0, tail_uninsured_disclosed: null, tail_uninsured_prevention: null };
    if (tail) {
      var nT = 0, uD = 0, uP = 0;
      for (var k = 0; k < n; k++) {
        if (p[k] === TAIL_P) {
          nT++;
          if (!disOut.insured[k]) uD++;
          if (!preOut.insured[k]) uP++;
        }
      }
      meta.n_tail = nT;
      if (nT > 0) {
        meta.tail_uninsured_disclosed = uD / nT;
        meta.tail_uninsured_prevention = uP / nT;
      }
    }

    var regimeOut = { private: privOut, disclosed: disOut, prevention: preOut };
    var result = {
      p_bar: mean(p),
      regimes: {
        veil: veilSum,
        private: privSum,
        disclosed: disSum,
        prevention: preSum
      },
      referendum: referendum(regimeOut, veilOut, ceVeil),
      meta: meta
    };
    return result;
  }

  return { compute: compute };
})();
if (typeof module !== "undefined") module.exports = SimDemo;
