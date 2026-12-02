"""Spust default beh, sweepy, dodatky A-F, sanity checks; zapis results.json a figures/*.png."""
import json
import os
import sys

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import sim

HERE = os.path.dirname(os.path.abspath(__file__))
FIG_DIR = os.path.join(HERE, "figures")
RESULTS = os.path.join(HERE, "results.json")

HEAT_G = [0.5, 1, 2, 3, 5]
HEAT_CV = [0.25, 0.5, 0.75, 1.0, 1.5]
PREV_R = [0, 0.25, 0.5, 0.75, 1.0]
PREV_C = [0, 0.0025, 0.005, 0.01, 0.02]
RHOS = [0, 0.25, 0.5, 0.75, 1.0]
PATH_MULT = [0.5, 1.0, 3.0]
DEFAULT = dict(k=4.0, g=2.0, load=0.1, r=0.5, c=0.005)
TAIL_Q = sim.TAIL_Q
TAIL_P = sim.TAIL_P


def clean(x):
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else float(x)
    return x


def prevention_threshold(c):
    f = lambda r: sim.voi("disclosed_prevention", r=r, c=c, **{k: DEFAULT[k] for k in ("k", "g", "load")})
    if f(0.0) > 0:
        return 0.0
    if f(1.0) <= 0:
        return None
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if f(mid) > 0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def sweeps():
    heat = [[sim.voi("disclosed", g=g, k=1.0 / cv**2) for cv in HEAT_CV] for g in HEAT_G]
    ratio = [[heat[i][j] / sim.analytic_voi_pct(g, 1.0 / cv**2) for j, cv in enumerate(HEAT_CV)]
             for i, g in enumerate(HEAT_G)]
    prev = [[sim.voi("disclosed_prevention", r=r, c=c) for r in PREV_R] for c in PREV_C]
    thr = {str(c): prevention_threshold(c) for c in PREV_C}
    monotone = all(all(np.diff(row) >= -1e-12) for row in prev)
    return {
        "heatmap_disclosed": {
            "description": "value_of_info_pct (disclosed vs veil) by CRRA g and CV; k = 1/CV^2",
            "rows_g": HEAT_G,
            "cols_cv": HEAT_CV,
            "cols_k": [1.0 / cv**2 for cv in HEAT_CV],
            "matrix": heat,
            "analytic_ratio_matrix": ratio,
        },
        "prevention": {
            "description": "value_of_info_pct (disclosed_prevention vs veil) by cost c (rows) and efficacy r (cols)",
            "rows_c": PREV_C,
            "cols_r": PREV_R,
            "matrix": prev,
            "threshold_r_by_c": thr,
            "threshold_note": "smallest r in [0,1] where VOI > 0, bisection (assumes one crossing); null = never positive",
            "monotone_in_r_on_grid": bool(monotone),
        },
    }


def analytic_block(base, heat_ratio):
    approx = sim.analytic_voi_pct(DEFAULT["g"], DEFAULT["k"], DEFAULT["load"])
    simv = base["summary"]["disclosed"]["value_of_info_pct"]
    g_le2 = [heat_ratio[i][j] for i, g in enumerate(HEAT_G) if g <= 2 for j in range(len(HEAT_CV))]
    return {
        "approximation_pct": approx,
        "simulated_pct": simv,
        "ratio": simv / approx,
        "formula": "-100*(g/2)*(1+load)^2*L^2*Var(p)/W, Var(p)=p_bar^2/k",
        "heatmap_rows_g": HEAT_G,
        "heatmap_cols_cv": HEAT_CV,
        "heatmap_ratio": heat_ratio,
        "ratio_range_g_le_2": [float(min(g_le2)), float(max(g_le2))],
    }


def test_quality(base):
    p = base["p"]
    g, load, c, r = DEFAULT["g"], DEFAULT["load"], DEFAULT["c"], DEFAULT["r"]
    ce_veil = base["ce_veil"]
    dis, pre = [], []
    for rho in RHOS:
        dis.append(sim.noisy_run(p, g, load, c, r, rho, False, ce_veil))
        pre.append(sim.noisy_run(p, g, load, c, r, rho, True, ce_veil))
    return {
        "description": "disclosed with noisy test: p_hat = p_bar*(1+rho*(p/p_bar-1)); decisions by p_hat, welfare by true p",
        "rho": RHOS,
        "disclosed_noisy": {
            "CE": [d["CE"] for d in dis],
            "value_of_info_pct": [d["value_of_info_pct"] for d in dis],
            "insured_share": [d["insured_share"] for d in dis],
        },
        "disclosed_prevention_noisy": {
            "CE": [d["CE"] for d in pre],
            "value_of_info_pct": [d["value_of_info_pct"] for d in pre],
            "insured_share": [d["insured_share"] for d in pre],
            "prevention_share": [d["prevention_share"] for d in pre],
        },
        "rho0_value_of_info_pct": dis[0]["value_of_info_pct"],
    }


def regime_block(base, p, extra):
    outs = base["outs"]
    return {
        "population": {"p_bar_sample_mean": float(p.mean()), "p_min": float(p.min()), "p_max": float(p.max())},
        "regimes": base["summary"],
        "veil_CE": base["ce_veil"],
        "private_trajectory": [[t[0], t[1], t[2]] for t in outs["private"]["trajectory"]],
        "private_status": outs["private"]["status"],
        **extra,
    }


def tail_run():
    k = DEFAULT["k"]
    m = sim.tail_gamma_mean(TAIL_Q, TAIL_P)
    if m <= 0:
        print(f"WARNING: tail scenario skipped, gamma mean {m} <= 0")
        return None
    p, is_tail = sim.sample_tail(k, TAIL_Q, TAIL_P)
    base = sim.evaluate_population(p, DEFAULT["g"], DEFAULT["load"], DEFAULT["c"], DEFAULT["r"])
    ref = sim.referendum(base["outs"], DEFAULT["g"], base["ce_veil"])
    gstats = sim.group_stats(base["outs"], is_tail)
    decile = sim.decile_changes(p, base["outs"], DEFAULT["g"])
    tail_p_vals = p[is_tail]
    gamma_part = p[~is_tail]
    info = {
        "tail_q": TAIL_Q,
        "tail_p": TAIL_P,
        "tail_gamma_mean": m,
        "clip_rule": "clip to P_MAX=0.5 applied only to gamma part; tail_p kept at 0.9",
        "n_tail": int(is_tail.sum()),
        "tail_share_of_population": float(is_tail.mean()),
        "tail_p_mean": float(tail_p_vals.mean()) if tail_p_vals.size else np.nan,
        "tail_p_min": float(tail_p_vals.min()) if tail_p_vals.size else np.nan,
        "gamma_part_max": float(gamma_part.max()),
        "population_mean_p": float(p.mean()),
        "tail_group_stats": gstats,
        "referendum": ref,
        "by_decile": decile,
        "private_status": base["outs"]["private"]["status"],
    }
    return base, info


def tail_summary_text(info):
    d = info["tail_group_stats"]["disclosed"]
    dp = info["tail_group_stats"]["disclosed_prevention"]
    return d, dp


def private_path(base):
    p = base["p"]
    return sim.private_path(p, DEFAULT["g"], DEFAULT["load"], base["ce_veil"], PATH_MULT)


UPTAKE_T = [0, 0.05, 0.1, 0.25, 0.5, 0.75, 1.0]


def uptake_block(base):
    p = base["p"]
    g, load, cv = DEFAULT["g"], DEFAULT["load"], base["ce_veil"]
    draws = sim.uptake_draws()
    priv, dis = [], []
    for t in UPTAKE_T:
        tested = draws < t
        priv.append(dict(t=t, **sim.uptake_metrics(sim.run_private_uptake(p, tested, g, load), p, tested, g, cv)))
        dis.append(dict(t=t, **sim.uptake_metrics(sim.run_disclosed_uptake(p, tested, g, load), p, tested, g, cv)))
    fine = np.round(np.linspace(0, 1, 101), 2)
    collapse_t = None
    min_share = 1.0
    for t in fine:
        tested = draws < t
        out = sim.run_private_uptake(p, tested, g, load)
        min_share = min(min_share, float(out["insured"].mean()))
        if collapse_t is None and out["status"] != "converged":
            collapse_t = float(t)
    return {
        "description": "tested share t (nested sets from uniform draws, seed SEED+1); private: one community price, mean of TRUE p among buyers; disclosed_uptake: untested priced at their true mean, decided on p_eff",
        "seed": sim.SEED + 1,
        "t_grid": UPTAKE_T,
        "private": priv,
        "disclosed_uptake": dis,
        "collapse_threshold_private": collapse_t,
        "collapse_search": {"grid_step": 0.01, "min_insured_share_on_grid": min_share,
                            "note": "collapse = private status != converged on fine grid; null = none found"},
    }


def uptake_checks(base, up):
    out = []
    b_p = base["summary"]["private"]
    b_d = base["summary"]["disclosed"]
    p0, p1 = up["private"][0], up["private"][-1]
    d0, d1 = up["disclosed_uptake"][0], up["disclosed_uptake"][-1]
    out.append(("uptake t=0 private: VOI ~ 0 and insured=1 (tol 1e-9)",
                abs(p0["value_of_info_pct"]) < 1e-9 and abs(p0["insured_share"] - 1.0) < 1e-9,
                f"VOI={p0['value_of_info_pct']:.3e}, insured={p0['insured_share']:.6f}"))
    ok1 = (abs(p1["value_of_info_pct"] - b_p["value_of_info_pct"]) < 1e-9
           and abs(p1["insured_share"] - b_p["insured_share"]) < 1e-9
           and abs(p1["premium"] - b_p["mean_premium"]) < 1e-9)
    out.append(("uptake t=1 private = baseline private (VOI, insured, premium; tol 1e-9)", ok1,
                f"VOI={p1['value_of_info_pct']:.9f} vs {b_p['value_of_info_pct']:.9f}, "
                f"insured={p1['insured_share']:.6f} vs {b_p['insured_share']:.6f}"))
    ok2 = (abs(d1["value_of_info_pct"] - b_d["value_of_info_pct"]) < 1e-9
           and abs(d1["insured_share"] - b_d["insured_share"]) < 1e-9)
    out.append(("uptake t=1 disclosed = baseline disclosed (VOI, insured; tol 1e-9)", ok2,
                f"VOI={d1['value_of_info_pct']:.9f} vs {b_d['value_of_info_pct']:.9f}"))
    out.append(("uptake t=0 disclosed = veil (VOI ~ 0 and insured=1; tol 1e-9)",
                abs(d0["value_of_info_pct"]) < 1e-9 and abs(d0["insured_share"] - 1.0) < 1e-9,
                f"VOI={d0['value_of_info_pct']:.3e}, insured={d0['insured_share']:.6f}"))
    p = base["p"]
    g, load = DEFAULT["g"], DEFAULT["load"]
    draws = sim.uptake_draws()
    worst = 0.0
    for t in [0.3, 0.75]:
        tested = draws < t
        for o in (sim.run_private_uptake(p, tested, g, load), sim.run_disclosed_uptake(p, tested, g, load)):
            un = ~o["insured"]
            if un.any():
                worst = max(worst, float(np.max(np.abs(o["u"][un] - sim.eu_uninsured(p, g)[un]))))
    out.append(("uptake: uninsured realized utility = EU_bez(true p) (private and disclosed, tol 1e-12)",
                worst < 1e-12, f"max |u - EU_bez(p_true)| = {worst:.2e}"))
    return out


def _uptake_row(p, tested, g, load, cv, t):
    m = sim.uptake_metrics(sim.run_private_uptake(p, tested, g, load), p, tested, g, cv)
    return dict(t=float(t), VOI=m["value_of_info_pct"], insured_share=m["insured_share"],
                insured_share_tested=m["insured_share_tested"], insured_share_untested=m["insured_share_untested"],
                premium=m["premium"], status=m["status"], iterations=m["iterations"], CE=m["CE"])


def uptake_tail(tb):
    p = tb["p"]
    g, load, cv = DEFAULT["g"], DEFAULT["load"], tb["ce_veil"]
    draws = sim.uptake_draws()

    def collapsed(t):
        out = sim.run_private_uptake(p, draws < t, g, load)
        return out["status"] == "no_buyers" or float(out["insured"].mean()) < 0.01

    rows = [_uptake_row(p, draws < t, g, load, cv, t) for t in UPTAKE_T]
    fine = np.round(np.linspace(0, 1, 101), 2)
    fine_rows = [_uptake_row(p, draws < t, g, load, cv, t) for t in fine]
    first_bad = None
    for i, t in enumerate(fine):
        if collapsed(t):
            first_bad = i
            break
    critical = None
    if first_bad is not None and first_bad > 0:
        lo, hi = float(fine[first_bad - 1]), float(fine[first_bad])
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if collapsed(mid):
                hi = mid
            else:
                lo = mid
        critical = 0.5 * (lo + hi)
    elif first_bad == 0:
        critical = 0.0
    return {
        "description": "tail scenario (p=0.9 for 1%), private uptake sweep; same draws as main uptake",
        "t_grid": UPTAKE_T,
        "rows": rows,
        "fine_rows": fine_rows,
        "grid_first_collapse_t": float(fine[first_bad]) if first_bad is not None else None,
        "critical_t": critical,
        "collapse_definition": "status == no_buyers or insured_share < 0.01",
        "method": "fine grid step 0.01, then bisection between last non-collapsed and first collapsed grid point (40 iterations)",
        "veil_CE": cv,
    }


def make_fig09(base, up):
    t = [r["t"] for r in up["private"]]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].plot(t, [r["value_of_info_pct"] for r in up["private"]], "o-", color="C3", label="private")
    axes[0].plot(t, [r["value_of_info_pct"] for r in up["disclosed_uptake"]], "s-", color="C0",
                 label="disclosed (untested at true mean)")
    axes[0].axhline(0, color="black", lw=0.8)
    axes[0].set_xlabel("tested share t")
    axes[0].set_ylabel("value of information (pp of W)")
    axes[0].set_title("Uptake: value of information vs t")
    axes[0].legend()
    axes[1].plot(t, [r["insured_share"] for r in up["private"]], "o-", color="C3", label="private, all")
    axes[1].plot(t, [r["insured_share_tested"] if r["insured_share_tested"] == r["insured_share_tested"] else np.nan
                     for r in up["private"]], "^--", color="C1", label="private, tested")
    axes[1].plot(t, [r["insured_share_untested"] for r in up["private"]], "v--", color="C2",
                 label="private, untested")
    axes[1].set_ylim(0, 1.05)
    axes[1].set_xlabel("tested share t")
    axes[1].set_ylabel("insured share")
    axes[1].set_title("Uptake: insured share vs t (private)")
    axes[1].legend(fontsize=8)
    if up["collapse_threshold_private"] is not None:
        for ax in axes:
            ax.axvline(up["collapse_threshold_private"], color="grey", ls=":")
    save(fig, "09_uptake.png")


def make_fig10(ut):
    if ut is None:
        return
    fr = ut["fine_rows"]
    t = [r["t"] for r in fr]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].plot(t, [r["VOI"] for r in fr], "-", color="C3", label="private, tail (fine grid)")
    axes[0].plot([r["t"] for r in ut["rows"]], [r["VOI"] for r in ut["rows"]], "o", color="C3")
    axes[0].axhline(0, color="black", lw=0.8)
    axes[0].set_xlabel("tested share t")
    axes[0].set_ylabel("value of information (pp of W)")
    axes[0].set_title("Tail scenario: private uptake VOI vs t")
    axes[0].legend()
    axes[1].plot(t, [r["insured_share"] for r in fr], "-", color="C3", label="all")
    axes[1].plot(t, [r["insured_share_tested"] if r["insured_share_tested"] == r["insured_share_tested"] else np.nan
                     for r in fr], "--", color="C1", label="tested")
    axes[1].plot(t, [r["insured_share_untested"] for r in fr], "--", color="C2", label="untested")
    axes[1].set_ylim(0, 1.05)
    axes[1].set_xlabel("tested share t")
    axes[1].set_ylabel("insured share")
    axes[1].set_title("Tail scenario: private insured share vs t")
    axes[1].legend(fontsize=8)
    if ut["critical_t"] is not None:
        for ax in axes:
            ax.axvline(ut["critical_t"], color="grey", ls=":", label=f"collapse t*={ut['critical_t']:.3f}")
        axes[1].legend(fontsize=8)
    save(fig, "10_uptake_tail.png")


def sanity(base, test, tail_info, analytic):
    out = []
    W, L = sim.W, sim.L
    ce_v = base["ce_veil"]
    out.append(("CE_veil <= W and > W-L", ce_v <= W and ce_v > W - L, f"CE_veil={ce_v:.6f}"))

    dis = base["summary"]["disclosed"]
    ins = base["outs"]["disclosed"]["insured"]
    p_ins = base["p"][ins]
    out.append(("disclosed: mean premium >= mean(p_insured)*L",
                dis["mean_premium"] >= p_ins.mean() * L,
                f"premium={dis['mean_premium']:.6f}, p*L={p_ins.mean() * L:.6f}"))

    v_cv0 = sim.voi("disclosed", k=1e6)
    out.append(("CV->0 (k=1e6): VOI disclosed ~ 0 (|x|<0.01 pp)", abs(v_cv0) < 0.01, f"VOI={v_cv0:.3e} pp"))

    v_neu = sim.voi("disclosed", g=1e-6, load=0.0)
    out.append(("load=0, g->0: VOI disclosed ~ 0 (|x|<0.01 pp)", abs(v_neu) < 0.01, f"VOI={v_neu:.3e} pp"))

    P_i = (1 + DEFAULT["load"]) * base["p"] * L
    order = np.argsort(base["p"], kind="stable")
    mono_all = bool(np.all(np.diff(P_i[order]) >= 0))
    prem_ins = P_i[ins][np.argsort(base["p"][ins], kind="stable")]
    mono_ins = bool(np.all(np.diff(prem_ins) >= 0))
    out.append(("disclosed monotonicity: higher p -> higher premium", mono_all and mono_ins,
                f"all={mono_all}, insured={mono_ins}"))

    rho0 = test["rho0_value_of_info_pct"]
    out.append(("rho=0 (no information): VOI disclosed_noisy ~ 0 (|x|<1e-6 pp)", abs(rho0) < 1e-6,
                f"VOI={rho0:.3e} pp"))

    ar = analytic["ratio"]
    out.append(("analytic benchmark: ratio in [0.5, 2] (default)", 0.5 <= ar <= 2.0, f"ratio={ar:.4f}"))
    lo, hi = analytic["ratio_range_g_le_2"]
    out.append(("analytic benchmark: ratio in [0.5, 2] for all heatmap cells g<=2", 0.5 <= lo and hi <= 2.0,
                f"range=[{lo:.3f}, {hi:.3f}]"))

    dp_ce = base["summary"]["disclosed_prevention"]["CE"]
    d_ce = base["summary"]["disclosed"]["CE"]
    out.append(("disclosed_prevention CE >= disclosed CE (superset of options)", dp_ce >= d_ce - 1e-12,
                f"prev={dp_ce:.8f}, disc={d_ce:.8f}"))

    if tail_info is not None:
        tp = tail_info["tail_p_mean"]
        out.append(("tail: share of p=tail_p ~ tail_q (|diff|<0.003) and mean p=tail_p",
                    abs(tail_info["tail_share_of_population"] - TAIL_Q) < 0.003 and abs(tp - TAIL_P) < 1e-12,
                    f"share={tail_info['tail_share_of_population']:.5f}, mean p={tp:.3f}"))
    return out


def make_figures(base, deciles, sw, test, ref, tail):
    summary = base["summary"]
    traj = np.asarray(base["outs"]["private"]["trajectory"], dtype=float)
    it = np.arange(len(traj))
    veil_price = (1 + DEFAULT["load"]) * base["p"].mean() * sim.L

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].plot(it, traj[:, 0], "o-", label="private premium P")
    axes[0].axhline(veil_price, color="grey", ls="--", label="veil premium")
    axes[0].set_xlabel("iteration")
    axes[0].set_ylabel("premium (wealth units)")
    axes[0].set_title("Private: premium trajectory")
    axes[0].legend()
    axes[1].plot(it, traj[:, 1], "o-", color="C3")
    axes[1].set_xlabel("iteration")
    axes[1].set_ylabel("insured share")
    axes[1].set_ylim(0, 1.02)
    axes[1].set_title("Private: insured share (adverse selection)")
    save(fig, "01_spirala.png")

    names = ["private", "disclosed", "disclosed_prevention"]
    labels = ["private", "disclosed", "disclosed\n+ prevention"]
    vals = [summary[n]["value_of_info_pct"] for n in names]
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    bars = ax.bar(labels, vals, color=["C3", "C0", "C2"])
    ax.axhline(0, color="black", lw=0.8)
    for b, v in zip(bars, vals):
        ax.annotate(f"{v:+.3f}", (b.get_x() + b.get_width() / 2, v),
                    ha="center", va="bottom" if v >= 0 else "top", fontsize=9)
    ax.set_ylabel("value of information (pp of W)")
    ax.set_title("Value of information vs veil (default parameters)")
    save(fig, "02_hodnota_informace.png")

    x = np.arange(1, 11)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(x - 0.2, deciles["disclosed"], 0.4, label="disclosed", color="C0")
    ax.bar(x + 0.2, deciles["private"], 0.4, label="private", color="C3")
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(x)
    ax.set_xlabel("risk decile (1 = lowest p, 10 = highest p)")
    ax.set_ylabel("CE change vs veil (pp of W)")
    ax.set_title("Who gains and who loses: CE change by risk decile")
    ax.legend()
    save(fig, "03_decily.png")

    H = np.asarray(sw["heatmap_disclosed"]["matrix"])
    fig, ax = plt.subplots(figsize=(7, 5))
    m = np.max(np.abs(H)) or 1.0
    im = ax.imshow(H, cmap="RdBu", vmin=-m, vmax=m)
    ax.set_xticks(range(len(HEAT_CV)), [str(c) for c in HEAT_CV])
    ax.set_yticks(range(len(HEAT_G)), [str(g) for g in HEAT_G])
    ax.set_xlabel("CV of risk")
    ax.set_ylabel("CRRA g")
    for i in range(H.shape[0]):
        for j in range(H.shape[1]):
            ax.text(j, i, f"{H[i, j]:+.3f}", ha="center", va="center", fontsize=8)
    fig.colorbar(im, ax=ax, label="VOI disclosed (pp of W)")
    ax.set_title("Disclosed: value of information")
    save(fig, "04_heatmapa.png")

    P = np.asarray(sw["prevention"]["matrix"])
    fig, ax = plt.subplots(figsize=(7, 5))
    m = np.max(np.abs(P)) or 1.0
    im = ax.imshow(P, cmap="RdBu", vmin=-m, vmax=m)
    ax.set_xticks(range(len(PREV_R)), [str(r) for r in PREV_R])
    ax.set_yticks(range(len(PREV_C)), [str(c) for c in PREV_C])
    ax.set_xlabel("prevention efficacy r")
    ax.set_ylabel("prevention cost c (wealth units)")
    for i in range(P.shape[0]):
        for j in range(P.shape[1]):
            ax.text(j, i, f"{P[i, j]:+.3f}", ha="center", va="center", fontsize=8)
    fig.colorbar(im, ax=ax, label="VOI disclosed+prevention (pp of W)")
    ax.set_title("Disclosed + prevention: value of information")
    save(fig, "05_prevence.png")

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(test["rho"], test["disclosed_noisy"]["value_of_info_pct"], "o-", label="disclosed (noisy test)")
    ax.plot(test["rho"], test["disclosed_prevention_noisy"]["value_of_info_pct"], "s--",
            label="disclosed + prevention (noisy test)")
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xlabel("test quality rho (0 = no information, 1 = perfect test)")
    ax.set_ylabel("value of information (pp of W)")
    ax2 = ax.twinx()
    ax2.plot(test["rho"], test["disclosed_noisy"]["insured_share"], ":", color="grey", label="insured share")
    ax2.set_ylabel("insured share (disclosed, dotted)")
    ax2.set_ylim(0, 1.05)
    ax.legend(loc="lower left")
    ax.set_title("Test quality: value of information vs rho")
    save(fig, "06_kvalita_testu.png")

    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    rnames = ["private", "disclosed", "disclosed_prevention"]
    shares = [ref[n]["ex_post_share_prefer_regime"] * 100 for n in rnames]
    bars = ax.bar(["private", "disclosed", "disclosed\n+ prevention"], shares, color=["C3", "C0", "C2"])
    ax.axhline(50, color="black", ls="--", lw=1)
    for b, s in zip(bars, shares):
        ax.annotate(f"{s:.1f}%", (b.get_x() + b.get_width() / 2, s), ha="center", va="bottom", fontsize=9)
    ax.set_ylim(0, 100)
    ax.set_ylabel("share of people preferring regime over veil, ex post (%)")
    ex = ", ".join(f"{n}: {'veil' if ref[n]['ex_ante_prefer_veil'] else 'regime'}" for n in rnames)
    ax.set_title(f"Referendum vs veil (ex post)\nex ante choice: {ex}", fontsize=10)
    save(fig, "07_referendum.png")

    tnames = ["veil", "private", "disclosed", "disclosed_prevention"]
    tsum = tail["summary"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    vals = [tsum[n]["value_of_info_pct"] for n in tnames[1:]]
    bars = axes[0].bar(["private", "disclosed", "disclosed\n+ prevention"], vals, color=["C3", "C0", "C2"])
    axes[0].axhline(0, color="black", lw=0.8)
    for b, v in zip(bars, vals):
        axes[0].annotate(f"{v:+.3f}", (b.get_x() + b.get_width() / 2, v),
                         ha="center", va="bottom" if v >= 0 else "top", fontsize=9)
    axes[0].set_ylabel("value of information (pp of W)")
    axes[0].set_title("Tail scenario: value of information")
    shares_i = [tsum[n]["insured_share"] for n in tnames]
    axes[1].bar(["veil", "private", "disclosed", "disclosed\n+ prevention"], shares_i,
                color=["grey", "C3", "C0", "C2"])
    axes[1].set_ylim(0, 1.05)
    axes[1].set_ylabel("insured share")
    axes[1].set_title(f"Tail scenario: insured share (p={TAIL_P} for {TAIL_Q * 100:.0f}% of people)")
    save(fig, "08_tail.png")


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, name), dpi=150)
    plt.close(fig)


def main():
    os.makedirs(FIG_DIR, exist_ok=True)
    base = sim.evaluate(**DEFAULT)
    p = base["p"]
    raw = sim.sample_risks_raw(DEFAULT["k"])
    outs = base["outs"]
    summary = base["summary"]
    traj = outs["private"]["trajectory"]
    deciles = sim.decile_changes(p, outs, DEFAULT["g"])
    ref = sim.referendum(outs, DEFAULT["g"], base["ce_veil"])

    sw = sweeps()
    analytic = analytic_block(base, sw["heatmap_disclosed"]["analytic_ratio_matrix"])
    test = test_quality(base)
    tail_pack = tail_run()
    tail_info = tail_pack[1] if tail_pack else None
    tail_base = tail_pack[0] if tail_pack else None
    path = private_path(base)
    up = uptake_block(base)
    up_tail = uptake_tail(tail_base) if tail_base else None

    checks = sanity(base, test, tail_info, analytic) + uptake_checks(base, up)
    print("SANITY CHECKS")
    all_ok = True
    for name, ok, detail in checks:
        all_ok &= bool(ok)
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}  ({detail})")
    print(f"  overall: {'ALL PASS' if all_ok else 'FAILURES'}")

    print("\nRESULTS (default run)")
    for name in sim.REGIMES:
        s = summary[name]
        print(f"  {name:22s} CE={s['CE']:.6f}  VOI={s['value_of_info_pct']:+.4f} pp  "
              f"insured={s['insured_share']:.4f}  premium={s['mean_premium']:.6f}  "
              f"prevention={s['prevention_share']:.4f}")
    print(f"  private status: {outs['private']['status']}, iterations: {len(traj)}, "
          f"final P={outs['private']['price']:.6f}")
    print(f"  disclosed_prevention options: {summary['disclosed_prevention']['option_shares']}")

    print("\nANALYTIC BENCHMARK (disclosed, default)")
    print(f"  approximation={analytic['approximation_pct']:+.6f} pp, simulated={analytic['simulated_pct']:+.6f} pp, "
          f"ratio sim/approx={analytic['ratio']:.4f}")
    print(f"  heatmap ratio range (g<=2): [{analytic['ratio_range_g_le_2'][0]:.3f}, "
          f"{analytic['ratio_range_g_le_2'][1]:.3f}]")

    print("\nTEST QUALITY (disclosed, noisy test)")
    for i, rho in enumerate(RHOS):
        print(f"  rho={rho:<5} VOI disclosed={test['disclosed_noisy']['value_of_info_pct'][i]:+.4f} pp  "
              f"insured={test['disclosed_noisy']['insured_share'][i]:.4f}  "
              f"VOI prev={test['disclosed_prevention_noisy']['value_of_info_pct'][i]:+.4f} pp")

    print("\nREFERENDUM (default, ex post share preferring regime over veil)")
    for n in ["private", "disclosed", "disclosed_prevention"]:
        r_ = ref[n]
        print(f"  {n:22s} ex_ante_prefer_veil={r_['ex_ante_prefer_veil']}  "
              f"prefer_regime={r_['ex_post_share_prefer_regime']:.4f}  prefer_veil={r_['ex_post_share_prefer_veil']:.4f}")

    print("\nTAIL SCENARIO (p=%.2f for %.1f%% of people)" % (TAIL_P, TAIL_Q * 100))
    if tail_info:
        print(f"  n_tail={tail_info['n_tail']} share={tail_info['tail_share_of_population']:.5f} "
              f"mean p of tail={tail_info['tail_p_mean']:.3f}  gamma max={tail_info['gamma_part_max']:.4f}")
        tsum = tail_base["summary"]
        for n in sim.REGIMES:
            print(f"  {n:22s} CE={tsum[n]['CE']:.6f}  VOI={tsum[n]['value_of_info_pct']:+.4f} pp  "
                  f"insured={tsum[n]['insured_share']:.4f}")
        g_disc = tail_info["tail_group_stats"]["disclosed"]
        g_prev = tail_info["tail_group_stats"]["disclosed_prevention"]
        print(f"  disclosed: tail uninsured = {g_disc['uninsured_share'] * 100:.2f}%  "
              f"mean premium if insured = {g_disc['mean_premium_if_insured']}")
        print(f"  disclosed_prevention: tail uninsured = {g_prev['uninsured_share'] * 100:.2f}%  "
              f"prevention share = {g_prev['prevention_share'] * 100:.2f}%  "
              f"mean premium if insured = {g_prev['mean_premium_if_insured']}")
        print("  tail referendum (ex post share preferring regime):",
              {n: round(v["ex_post_share_prefer_regime"], 4) for n, v in tail_info["referendum"].items()})

    print("\nPRIVATE PATH DEPENDENCE (starts 0.5x, 1x, 3x community premium)")
    for row in path["starts"]:
        print(f"  start x{row['start_multiplier']:<4} final P={row['final_premium']:.6f} "
              f"insured={row['insured_share']:.4f} CE={row['CE']:.6f} VOI={row['value_of_info_pct']:+.4f} "
              f"status={row['status']} iters={row['iterations']}")
    print(f"  states differ: {path['states_differ']} (premium spread {path['premium_spread']:.3e}, "
          f"share spread {path['share_spread']:.3e})")

    print("\nUPTAKE SWEEP (private: one price, true-p mean; disclosed: untested at true mean)")
    for r_p, r_d in zip(up["private"], up["disclosed_uptake"]):
        print(f"  t={r_p['t']:<5} private VOI={r_p['value_of_info_pct']:+.4f} insured={r_p['insured_share']:.4f} "
              f"(tested {r_p['insured_share_tested']:.4f}, untested {r_p['insured_share_untested']:.4f}) "
              f"premium={r_p['premium']:.6f} iters={r_p['iterations']} | "
              f"disclosed VOI={r_d['value_of_info_pct']:+.4f} insured={r_d['insured_share']:.4f}")
    print(f"  private collapse threshold (main population): {up['collapse_threshold_private']}")

    if up_tail:
        print("\nUPTAKE SWEEP, TAIL SCENARIO (private)")
        for r in up_tail["rows"]:
            print(f"  t={r['t']:<5} VOI={r['VOI']:+.4f} insured={r['insured_share']:.4f} "
                  f"(tested {r['insured_share_tested']}, untested {r['insured_share_untested']}) "
                  f"premium={r['premium']} status={r['status']} iters={r['iterations']}")
        print(f"  grid first collapse t: {up_tail['grid_first_collapse_t']}, "
              f"critical t (bisection): {up_tail['critical_t']}")

    sample_tail_info = tail_info
    results = {
        "params": {
            "N": sim.N, "W": sim.W, "L": sim.L, "p_bar": sim.P_BAR, "p_max": sim.P_MAX,
            "k": DEFAULT["k"], "CV": 1 / DEFAULT["k"] ** 0.5, "g": DEFAULT["g"], "load": DEFAULT["load"],
            "r": DEFAULT["r"], "c": DEFAULT["c"], "seed": sim.SEED,
            "max_private_steps": sim.MAX_STEPS, "tolerance": sim.TOL,
            "tail_q": TAIL_Q, "tail_p": TAIL_P,
        },
        "population": {
            "p_bar_sample_mean": float(p.mean()),
            "p_min": float(p.min()),
            "p_max": float(p.max()),
            "n_clipped_at_0.5": int(np.sum(raw > sim.P_MAX)),
            "note": "veil and private premiums use the sample mean of p (effective pool mean after clipping), not nominal p_bar",
        },
        "regimes": summary,
        "veil_CE": base["ce_veil"],
        "private_trajectory": [[t[0], t[1], t[2]] for t in traj],
        "private_status": outs["private"]["status"],
        "private_converged": outs["private"]["status"] == "converged",
        "by_decile": {
            "description": "CE change vs veil (pp of W) within each decile of p (1 = lowest risk)",
            "decile_mean_p": deciles["decile_mean_p"],
            "private": deciles["private"],
            "disclosed": deciles["disclosed"],
            "disclosed_prevention": deciles["disclosed_prevention"],
        },
        "value_of_law_pct": (base["ce_veil"] - summary["disclosed"]["CE"]) / sim.W * 100,
        "value_of_law_note": "CE_veil - CE_disclosed; equals -VOI(disclosed) by construction. Positive = pooling (veil) is better",
        "sweeps": sw,
        "analytic_benchmark": analytic,
        "test_quality": test,
        "referendum": ref,
        "tail_scenario": (dict(
            params={"tail_q": TAIL_Q, "tail_p": TAIL_P, "k": DEFAULT["k"], "gamma_mean": tail_info["tail_gamma_mean"]},
            population={k_: v for k_, v in tail_info.items() if k_ not in ("tail_group_stats", "referendum", "by_decile")},
            regimes=tail_base["summary"],
            veil_CE=tail_base["ce_veil"],
            private_trajectory=[[t[0], t[1], t[2]] for t in tail_base["outs"]["private"]["trajectory"]],
            private_status=tail_base["outs"]["private"]["status"],
            by_decile=tail_info["by_decile"],
            referendum=tail_info["referendum"],
            tail_group_stats=tail_info["tail_group_stats"],
        ) if tail_info else None),
        "private_path_dependence": path,
        "uptake_sweep": up,
        "uptake_sweep_tail": up_tail,
        "checks": [{"name": n, "passed": bool(ok), "detail": d} for n, ok, d in checks],
    }
    with open(RESULTS, "w", encoding="utf-8") as f:
        json.dump(clean(results), f, indent=2, ensure_ascii=False)
    print(f"\nwrote {RESULTS}")

    make_figures(base, deciles, sw, test, ref, tail_base and {"summary": tail_base["summary"]} or None)
    make_fig09(base, up)
    make_fig10(up_tail)
    print(f"wrote 10 figures to {FIG_DIR}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
