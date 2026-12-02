"""Model "Cena dokonale informace" podle SPEC.md a SPEC_ADDITIONS.md.

Rezimy: veil, private, disclosed, disclosed_prevention (+ disclosed_noisy pro test kvality).
CE = u^-1(EU), EU = prumer uzitku pres populaci.
"""
import numpy as np

N = 20000
W = 1.0
L = 0.5
P_BAR = 0.02
P_MAX = 0.5
SEED = 20261202
TOL = 1e-12
MAX_STEPS = 200
CYCLE_WINDOW = 20
TAIL_Q = 0.01
TAIL_P = 0.9

REGIMES = ["veil", "private", "disclosed", "disclosed_prevention"]
OPTION_NAMES = ["insured_noprev", "uninsured_noprev", "insured_prev", "uninsured_prev"]


def utility(x, g):
    x = np.asarray(x, dtype=float)
    if abs(g - 1.0) < 1e-12:
        return np.log(x)
    return x ** (1.0 - g) / (1.0 - g)


def ce_from_eu(eu, g):
    """(1-g)*EU = prumer c^(1-g) > 0, takze vzorec je vzdy definovan."""
    if abs(g - 1.0) < 1e-12:
        return float(np.exp(eu))
    return float(((1.0 - g) * eu) ** (1.0 / (1.0 - g)))


def sample_risks_raw(k, seed=SEED, n=N, p_bar=P_BAR):
    rng = np.random.default_rng(seed)
    return rng.gamma(shape=k, scale=p_bar / k, size=n)


def sample_risks(k, seed=SEED, n=N, p_bar=P_BAR):
    return np.minimum(sample_risks_raw(k, seed, n, p_bar), P_MAX)


def tail_gamma_mean(tail_q=TAIL_Q, tail_p=TAIL_P, p_bar=P_BAR):
    return (p_bar - tail_q * tail_p) / (1 - tail_q)


def sample_tail(k, tail_q=TAIL_Q, tail_p=TAIL_P, seed=SEED, n=N, p_bar=P_BAR):
    """Ocas: s pravdepodobnosti tail_q p=tail_p, jinak gamma s prumerem tak, aby celkovy prumer byl p_bar.
    Oriznuti na P_MAX se tyka jen gamma casti; tail_p je pravdepodobnost a smi byt 0.9."""
    m = tail_gamma_mean(tail_q, tail_p, p_bar)
    if m <= 0:
        raise ValueError("tail scenario: gamma mean <= 0")
    rng = np.random.default_rng(seed)
    base = np.minimum(rng.gamma(shape=k, scale=m / k, size=n), P_MAX)
    is_tail = rng.random(n) < tail_q
    return np.where(is_tail, tail_p, base), is_tail


def eu_uninsured(p, g, W=W, L=L):
    return (1 - p) * utility(W, g) + p * utility(W - L, g)


def buys(P, p, g, W=W, L=L):
    """Kupuje, prave kdyz u(W-P) >= EU_bez(p); pri rovnosti kupuje (tolerance TOL)."""
    return utility(W - P, g) >= eu_uninsured(p, g, W, L) - TOL


def posterior(q, rho, pbar):
    """Posteriorni riziko pojistovny/jedince: p_hat = pbar*(1 + rho*(q/pbar - 1))."""
    if rho == 1.0:
        return q
    return pbar * (1.0 + rho * (q / pbar - 1.0))


def run_veil(p, g, load, W=W, L=L):
    # Pojisteni za spolecnou cenu; rozhodnuti ex ante: u(W-P) >= EU_bez(p_bar).
    # Pri selhani poolu nikdo nekupuje.
    pbar = p.mean()
    P = (1 + load) * pbar * L
    zeros = np.zeros(p.shape, dtype=bool)
    if utility(W - P, g) >= eu_uninsured(pbar, g, W, L) - TOL:
        insured = np.ones(p.shape, dtype=bool)
        u = np.full(p.shape, float(utility(W - P, g)))
        premium = np.full(p.shape, P)
        status = "converged"
    else:
        insured = zeros
        u = eu_uninsured(p, g, W, L)
        premium = np.full(p.shape, np.nan)
        status = "pool_collapsed"
    return dict(u=u, insured=insured, premium=premium, prevent=zeros, price=P, status=status)


def _cycle_period(prices):
    if len(prices) < CYCLE_WINDOW:
        return 0
    w = np.asarray(prices[-CYCLE_WINDOW:])
    for j in range(2, CYCLE_WINDOW // 2 + 1):
        if np.all(np.abs(w[j:] - w[:-j]) < 1e-9):
            return j
    return 0


def private_iteration(p, g, load, W=W, L=L, P_start=None, info=None):
    q = p if info is None else info
    P = (1 + load) * p.mean() * L if P_start is None else float(P_start)
    traj = []
    prices = [P]
    status = "max_steps"
    P_final = P
    for _ in range(MAX_STEPS):
        mask = buys(P, q, g, W, L)
        share = float(mask.mean())
        mean_p = float(p[mask].mean()) if mask.any() else np.nan
        traj.append([P, share, mean_p])
        P_new = (1 + load) * mean_p * L if mask.any() else np.nan
        if not np.isfinite(P_new):
            return np.nan, traj, "no_buyers"
        if abs(P_new - P) < TOL:
            return P_new, traj, "converged"
        P = P_new
        P_final = P
        prices.append(P)
        period = _cycle_period(prices)
        if period:
            return P_final, traj, f"cycle_period_{period}"
    return P_final, traj, status


def run_private(p, g, load, W=W, L=L, P_start=None, info=None):
    q = p if info is None else info
    P, traj, status = private_iteration(p, g, load, W, L, P_start, info)
    zeros = np.zeros(p.shape, dtype=bool)
    if np.isfinite(P):
        insured = buys(P, q, g, W, L)
        u = np.where(insured, utility(W - P, g), eu_uninsured(p, g, W, L))
        premium = np.where(insured, P, np.nan)
    else:
        insured = zeros
        u = eu_uninsured(p, g, W, L)
        premium = np.full(p.shape, np.nan)
    return dict(u=u, insured=insured, premium=premium, prevent=zeros, price=P, status=status,
                trajectory=traj)


def _u_or_neg(w, g):
    ok = w > 0
    return np.where(ok, utility(np.where(ok, w, 1.0), g), -np.inf)


def run_disclosed(p, g, load, c=0.005, r=0.5, rho=1.0, prevention=False, W=W, L=L):
    """Individualni cena podle posteriorniho rizika. Kazdy jedinec vybere maximum z dostupnych variant:
    0 bez prevence, pojisten; 1 bez prevence, nepojisten; 2 prevence, pojisten; 3 prevence, nepojisten.
    Rozhodnuti se pocita z posteriorniho rizika (p_hat); realizovany uzitek z: skutecneho p u nepojisteneho,
    p_hat-premia u pojisteneho (plne pojisteni). Varianta je dostupna, pokud W - c - premium > 0."""
    pbar = p.mean()
    n = p.shape[0]
    q0 = p
    q1 = p * (1 - r)
    ph0 = posterior(q0, rho, pbar)
    ph1 = posterior(q1, rho, pbar)
    ones = np.ones(n, dtype=bool)
    zeros = np.zeros(n, dtype=bool)
    nan = np.full(n, np.nan)

    P0 = (1 + load) * ph0 * L
    v0 = _u_or_neg(W - P0, g)
    opts = [dict(id=0, dec=v0, real=v0, ins=ones, prev=zeros, prem=P0),
            dict(id=1, dec=eu_uninsured(ph0, g, W, L), real=eu_uninsured(q0, g, W, L),
                 ins=zeros, prev=zeros, prem=nan)]
    if prevention:
        P1 = (1 + load) * ph1 * L
        v1 = _u_or_neg(W - c - P1, g)
        opts.append(dict(id=2, dec=v1, real=v1, ins=ones, prev=ones, prem=P1))
        if W - c - L > 0:
            uc = utility(W - c, g)
            ul = utility(W - c - L, g)
            dec_u1 = (1 - ph1) * uc + ph1 * ul
            real_u1 = (1 - q1) * uc + q1 * ul
        else:
            dec_u1 = np.full(n, -np.inf)
            real_u1 = np.full(n, -np.inf)
        opts.append(dict(id=3, dec=dec_u1, real=real_u1, ins=zeros, prev=ones, prem=nan))

    best = np.full(n, -np.inf)
    idx = np.zeros(n, dtype=int)
    for j, o in enumerate(opts):
        better = o["dec"] > best + TOL
        best = np.where(better, o["dec"], best)
        idx = np.where(better, j, idx)
    rows = np.arange(n)
    real = np.stack([o["real"] for o in opts])
    ins = np.stack([o["ins"] for o in opts])
    prev = np.stack([o["prev"] for o in opts])
    prem = np.stack([o["prem"] for o in opts])
    ids = np.array([o["id"] for o in opts])
    return dict(u=real[idx, rows], insured=ins[idx, rows].astype(bool),
                premium=prem[idx, rows], prevent=prev[idx, rows].astype(bool),
                option=ids[idx])


def summarize(out, p, g, ce_veil, W=W):
    ce = ce_from_eu(out["u"].mean(), g)
    ins = out["insured"]
    res = dict(
        CE=ce,
        insured_share=float(ins.mean()),
        mean_premium=float(out["premium"][ins].mean()) if ins.any() else np.nan,
        mean_p_insured=float(p[ins].mean()) if ins.any() else np.nan,
        value_of_info_pct=(ce - ce_veil) / W * 100,
        prevention_share=float(out["prevent"].mean()),
    )
    if "option" in out:
        res["option_shares"] = {name: float(np.mean(out["option"] == i))
                                for i, name in enumerate(OPTION_NAMES)}
    if "price" in out:
        res["price"] = float(out["price"]) if np.isfinite(out["price"]) else np.nan
        res["status"] = out["status"]
    return res


def regime_outputs(p, g, load, c, r, W=W, L=L):
    return {
        "veil": run_veil(p, g, load, W, L),
        "private": run_private(p, g, load, W, L),
        "disclosed": run_disclosed(p, g, load, c, r, 1.0, False, W, L),
        "disclosed_prevention": run_disclosed(p, g, load, c, r, 1.0, True, W, L),
    }


def evaluate_population(p, g, load, c, r, W=W, L=L):
    outs = regime_outputs(p, g, load, c, r, W, L)
    ce_veil = ce_from_eu(outs["veil"]["u"].mean(), g)
    summary = {name: summarize(o, p, g, ce_veil, W) for name, o in outs.items()}
    summary["veil"]["value_of_info_pct"] = 0.0
    return dict(p=p, outs=outs, summary=summary, ce_veil=ce_veil)


def evaluate(k=4.0, g=2.0, load=0.1, r=0.5, c=0.005, seed=SEED, n=N, p_bar=P_BAR, W=W, L=L):
    return evaluate_population(sample_risks(k, seed, n, p_bar), g, load, c, r, W, L)


def voi(name, **kw):
    return evaluate(**kw)["summary"][name]["value_of_info_pct"]


def noisy_run(p, g, load, c, r, rho, prevention, ce_veil, W=W, L=L):
    out = run_disclosed(p, g, load, c, r, rho, prevention, W, L)
    s = summarize(out, p, g, ce_veil, W)
    return s


def analytic_voi_pct(g, k, load=0.1, p_bar=P_BAR, W=W, L=L):
    """SPEC_ADDITIONS A: value_of_info_pct ~ -100*(g/2)*(1+load)^2*L^2*Var(p)/W, Var(p)=p_bar^2/k."""
    var = p_bar**2 / k
    return -100.0 * (g / 2.0) * (1 + load) ** 2 * L**2 * var / W


def referendum(outs, g, ce_veil, W=W):
    u_v = outs["veil"]["u"]
    res = {}
    for name in ["private", "disclosed", "disclosed_prevention"]:
        u = outs[name]["u"]
        ce = ce_from_eu(u.mean(), g)
        diff = u - u_v
        score = np.where(np.abs(diff) <= TOL, 0.5, (diff > 0).astype(float))
        share_regime = float(score.mean())
        res[name] = {
            "ex_ante_prefer_veil": bool(ce_veil > ce),
            "ex_ante_CE_regime": ce,
            "ex_post_share_prefer_regime": share_regime,
            "ex_post_share_prefer_veil": 1.0 - share_regime,
        }
    return res


def group_stats(outs, mask):
    res = {}
    for name in REGIMES:
        o = outs[name]
        ins = o["insured"][mask]
        prem = o["premium"][mask][ins]
        res[name] = {
            "n": int(mask.sum()),
            "insured_share": float(ins.mean()) if mask.any() else np.nan,
            "uninsured_share": float(1 - ins.mean()) if mask.any() else np.nan,
            "mean_premium_if_insured": float(prem.mean()) if ins.any() else np.nan,
            "prevention_share": float(o["prevent"][mask].mean()) if mask.any() else np.nan,
        }
    return res


def private_path(p, g, load, ce_veil, multipliers, W=W, L=L):
    Pc = (1 + load) * p.mean() * L
    rows = []
    for m in multipliers:
        out = run_private(p, g, load, W, L, P_start=m * Pc)
        ce = ce_from_eu(out["u"].mean(), g)
        ins = out["insured"]
        rows.append(dict(
            start_multiplier=m,
            start_premium=m * Pc,
            final_premium=float(out["price"]) if np.isfinite(out["price"]) else np.nan,
            insured_share=float(ins.mean()),
            CE=ce,
            value_of_info_pct=(ce - ce_veil) / W * 100,
            status=out["status"],
            iterations=len(out["trajectory"]),
        ))
    fin = [r["final_premium"] for r in rows if np.isfinite(r["final_premium"])]
    sh = [r["insured_share"] for r in rows]
    spread_p = (max(fin) - min(fin)) if len(fin) > 1 else 0.0
    spread_s = max(sh) - min(sh)
    return dict(starts=rows, premium_spread=float(spread_p), share_spread=float(spread_s),
                states_differ=bool(spread_p > 1e-9 or spread_s > 1e-9))


def decile_changes(p, outs, g, W=W):
    order = np.argsort(p, kind="stable")
    groups = np.array_split(order, 10)
    ce_veil = [ce_from_eu(outs["veil"]["u"][idx].mean(), g) for idx in groups]
    out = {"decile_mean_p": [float(p[idx].mean()) for idx in groups]}
    for name in ["private", "disclosed", "disclosed_prevention"]:
        u = outs[name]["u"]
        out[name] = [
            (ce_from_eu(u[idx].mean(), g) - cv) / W * 100 for idx, cv in zip(groups, ce_veil)
        ]
    return out


def uptake_draws(seed=SEED + 1, n=N):
    """Nahodna cisla pro vyber testovanych; tested = u < t, takze mnoziny jsou vnorene pro rostouci t."""
    return np.random.default_rng(seed).random(n)


def run_private_uptake(p, tested, g, load, W=W, L=L):
    """Testovani znaji p_i, netestovani p_eff. Pojistovna jedna cena; mean p kupujicich z SKUTECNYCH p."""
    info = np.where(tested, p, p.mean())
    out = run_private(p, g, load, W, L, info=info)
    return out


def run_disclosed_uptake(p, tested, g, load, W=W, L=L):
    """Testovani: P_i = (1+load) p_i L, rozhodnuti podle p_i.
    Netestovani: cena podle jejich skutecneho prumeru, rozhodnuti podle p_eff (jejich odhad)."""
    n = p.shape[0]
    p_eff = p.mean()
    untested = ~tested
    P_u = (1 + load) * p[untested].mean() * L if untested.any() else 0.0
    P_i = (1 + load) * p * L
    ins_t = buys(P_i, p, g, W, L)
    buy_u = bool(utility(W - P_u, g) >= eu_uninsured(p_eff, g, W, L) - TOL)
    insured = np.where(tested, ins_t, buy_u)
    premium = np.where(tested, P_i, P_u)
    premium = np.where(insured, premium, np.nan)
    u = np.where(insured, utility(W - np.where(insured, premium, 0.0), g), eu_uninsured(p, g, W, L))
    return dict(u=u, insured=insured.astype(bool), premium=premium, prevent=np.zeros(n, dtype=bool),
                status="individual_prices", P_untested=float(P_u))


def uptake_metrics(out, p, tested, g, ce_veil, W=W):
    s = summarize(out, p, g, ce_veil, W)
    ins = out["insured"]
    untested = ~tested
    s["insured_share_tested"] = float(ins[tested].mean()) if tested.any() else np.nan
    s["insured_share_untested"] = float(ins[untested].mean()) if untested.any() else np.nan
    s["n_tested"] = int(tested.sum())
    s["iterations"] = len(out["trajectory"]) if "trajectory" in out else None
    s["premium"] = s["mean_premium"]
    s.setdefault("status", out.get("status"))
    return s
