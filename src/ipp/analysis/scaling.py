"""Kiểm chứng độ phức tạp (mục 6.3-6.4 của kế hoạch): log-log và profiling.

Gói phụ trách: Gói B – RRT*, kd-tree

    python -m ipp.analysis.scaling --out results/scaling           # đầy đủ (~10-15 phút)
    python -m ipp.analysis.scaling --out results/scaling --quick   # chạy thử (~1 phút)

Ba thí nghiệm:
 1) nn_query : thời gian một truy vấn nearest / radius theo số điểm n, kd-tree so với brute force.
               Lý thuyết: kd-tree ~ O(log n) (d nhỏ), brute force ~ O(n) -> độ dốc log-log ~0 và ~1.
 2) rrt_total: tổng thời gian RRT* cho N vòng lặp, kd-tree so với brute force.
               Lý thuyết: O(N log N) và O(N^2) -> độ dốc ~1 và ~2 (khi N đủ lớn để phần O(n) trội).
 3) profile  : tỷ trọng thời gian sampling / nearest-neighbour / collision checking / phần còn lại.
"""
from __future__ import annotations

import argparse
import cProfile
import pstats
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.ticker import NullFormatter  # noqa: E402
import pandas as pd  # noqa: E402

from ..geometry.world import BoxWorld  # noqa: E402
from ..planners import InformedRRTStar, RRTStar  # noqa: E402
from ..problems import Problem, clutter_2d  # noqa: E402
from ..spatial import make_nn  # noqa: E402


def slope(x, y) -> float:
    m = np.isfinite(y) & (y > 0)
    return float(np.polyfit(np.log(np.asarray(x)[m]), np.log(np.asarray(y)[m]), 1)[0])


def nn_query(ns, dims=(2, 4), n_queries=300, seed=0) -> pd.DataFrame:
    rows = []
    rng = np.random.default_rng(seed)
    for d in dims:
        for n in ns:
            P = rng.random((n, d))
            Q = rng.random((n_queries, d))
            r = 1.5 * (np.log(n) / n) ** (1 / d)                    # bán kính kiểu RRT*
            for kind in ("kdtree", "brute"):
                nn = make_nn(kind, d)
                t0 = time.perf_counter()
                for p in P:
                    nn.add(p)
                t_add = (time.perf_counter() - t0) / n
                t0 = time.perf_counter()
                for q in Q:
                    nn.nearest(q)
                t_near = (time.perf_counter() - t0) / n_queries
                t0 = time.perf_counter()
                for q in Q:
                    nn.radius(q, r)
                t_rad = (time.perf_counter() - t0) / n_queries
                rows.append({"d": d, "n": n, "nn": kind, "t_add": t_add, "t_nearest": t_near, "t_radius": t_rad})
            print(f"  nn_query d={d} n={n} xong", flush=True)
    return pd.DataFrame(rows)


def empty_problem(d: int) -> Problem:
    w = BoxWorld(np.zeros(d), np.ones(d))
    return Problem(f"empty_d{d}", w, np.full(d, 0.1), np.full(d, 0.9), float(np.sqrt(d) * 0.8))


def rrt_total(Ns, dims=(2, 4), seeds=(0, 1, 2)) -> pd.DataFrame:
    rows = []
    for d in dims:
        prob = empty_problem(d)
        for N in Ns:
            for kind in ("kdtree", "brute"):
                for s in seeds:
                    res = RRTStar(nn=kind).solve(prob.fresh(), time_budget=1e9, seed=s, max_iters=N)
                    rows.append({"d": d, "N": N, "nn": kind, "seed": s, "time": res.wall_time,
                                 "n_nodes": res.n_nodes, "edge_checks": res.edge_checks})
            print(f"  rrt_total d={d} N={N} xong", flush=True)
    return pd.DataFrame(rows)


def profile_breakdown(budget=5.0, seeds=(0, 1, 2)) -> pd.DataFrame:
    prob = clutter_2d(100)
    rows = []
    for cls in (RRTStar, InformedRRTStar):
        for s in seeds:
            res = cls(profile=True).solve(prob.fresh(), budget, s)
            e = res.extra
            tot = res.wall_time
            rows.append({"planner": res.planner, "seed": s, "sampling": e["t_sample"] / tot,
                         "nearest_neighbour": e["t_nn"] / tot, "collision": e["t_cc"] / tot,
                         "other": e["t_other"] / tot, "iterations": res.iterations})
    return pd.DataFrame(rows)


def cprofile_top(budget=3.0, out: Path | None = None) -> str:
    prob = clutter_2d(100)
    pr = cProfile.Profile()
    pr.enable()
    RRTStar().solve(prob.fresh(), budget, 0)
    pr.disable()
    st = pstats.Stats(pr)
    st.sort_stats("cumulative")
    if out:
        st.dump_stats(str(out))
    import io
    buf = io.StringIO()
    pstats.Stats(pr, stream=buf).sort_stats("tottime").print_stats(15)
    return buf.getvalue()


def plots(nnq: pd.DataFrame, tot: pd.DataFrame, prof: pd.DataFrame, out: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
    for ax, metric in zip(axes, ("t_nearest", "t_radius")):
        for (d, kind), g in nnq.groupby(["d", "nn"]):
            g = g.sort_values("n")
            ax.loglog(g["n"], g[metric] * 1e6, "o-" if kind == "kdtree" else "s--",
                      label=f"{kind}, d={d} (dốc {slope(g['n'], g[metric]):.2f})")
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.set_xlabel("Số điểm n")
        ax.set_ylabel(f"{metric} (micro giây / truy vấn)")
        ax.legend(fontsize=7, frameon=False)
    fig.tight_layout()
    fig.savefig(out / "loglog_nn_query.png", dpi=160)
    fig.savefig(out / "loglog_nn_query.pdf")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(5, 3.6))
    agg = tot.groupby(["d", "nn", "N"])["time"].median().reset_index()
    for (d, kind), g in agg.groupby(["d", "nn"]):
        ax.loglog(g["N"], g["time"], "o-" if kind == "kdtree" else "s--",
                  label=f"{kind}, d={d} (dốc {slope(g['N'], g['time']):.2f})")
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xlabel("Số vòng lặp N")
    ax.set_ylabel("Tổng thời gian RRT* (s)")
    ax.legend(fontsize=7, frameon=False)
    fig.tight_layout()
    fig.savefig(out / "loglog_rrt_total.png", dpi=160)
    fig.savefig(out / "loglog_rrt_total.pdf")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(5, 3.2))
    m = prof.groupby("planner")[["sampling", "nearest_neighbour", "collision", "other"]].mean()
    m.plot.barh(stacked=True, ax=ax, color=["#8e5bd8", "#2a6fdb", "#e4572e", "#bbbbbb"])
    ax.set_xlabel("Tỷ trọng thời gian")
    ax.legend(fontsize=7, frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(out / "profile_breakdown.png", dpi=160)
    fig.savefig(out / "profile_breakdown.pdf")
    plt.close(fig)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/scaling")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if args.quick:
        ns, Ns, seeds, budget = [500, 2000, 8000], [500, 1000, 2000], (0,), 1.0
    else:
        ns, Ns, seeds, budget = [500, 1000, 2000, 4000, 8000, 16000, 32000, 64000], \
            [1000, 2000, 4000, 8000, 16000], (0, 1, 2), 5.0
    nnq = nn_query(ns)
    nnq.to_csv(out / "nn_query.csv", index=False)
    tot = rrt_total(Ns, seeds=seeds)
    tot.to_csv(out / "rrt_total.csv", index=False)
    prof = profile_breakdown(budget, seeds)
    prof.to_csv(out / "profile.csv", index=False)
    (out / "cprofile_top.txt").write_text(cprofile_top(budget))
    plots(nnq, tot, prof, out)
    print(prof.groupby("planner").mean(numeric_only=True).round(3).to_string())
    print(f"Đã lưu {out}")


if __name__ == "__main__":
    main()
