"""Kiểm chứng độ phức tạp: log-log và profiling (mục 5.7 của báo cáo).

    python -m ipp.analysis.scaling --out results/scaling           # đầy đủ (~25 phút)
    python -m ipp.analysis.scaling --out results/scaling --quick   # chạy thử (~1 phút)

Các thí nghiệm:
 1) nn_query  : thời gian và SỐ ĐIỂM ĐÃ DUYỆT của một truy vấn nearest / radius theo số điểm n, kd-tree so với brute force.
                Lý thuyết: nearest O(log n) và O(n) -> độ dốc log-log ~0 và ~1.
 2) rrt_total : tổng thời gian RRT* cho N vòng lặp. Lý thuyết: O(N log N) và O(N^2) -> độ dốc ~1 và ~2 khi N đủ lớn
                để phần O(n) của brute force trội hơn chi phí cố định mỗi vòng.
 3) neighbours: số láng giềng trong bán kính r_n so với công thức (gamma/gamma*)^d 2(1+1/d) log n;
                số đỉnh phải cập nhật chi phí khi rewire (phần không nằm trong cận O(N log N)); bộ nhớ mỗi đỉnh.
 4) leaf_study: chọn cỡ lá của kd-tree; so cách gom lá với cách tính khoảng cách từng lá.
 5) profile   : tỷ trọng thời gian sampling / nearest-neighbour / collision checking / phần còn lại.
 6) rrt_variants: tắt từng bước của RRT* (file rrt_variants.py).

Cách đo: các phương án được đo XEN KẼ và lặp lại, lấy giá trị nhỏ nhất. Việc khác trên máy chỉ có thể làm phép đo chậm
đi, nên giá trị nhỏ nhất gần chi phí thật nhất. Thí nghiệm 1-5 chạy một tiến trình.
"""
from __future__ import annotations

import argparse
import cProfile
import io
import json
import math
import pstats
import time
import tracemalloc
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ..bench.run import collect_meta  # noqa: E402
from ..geometry.world import BoxWorld  # noqa: E402
from ..planners import InformedRRTStar, RRTStar  # noqa: E402
from ..problems import Problem, clutter_2d, single_box_nd  # noqa: E402
from ..sampling.informed import unit_ball_volume  # noqa: E402
from ..spatial import BruteForceNN, KDTree, make_nn  # noqa: E402
from . import rrt_variants  # noqa: E402

COLOR = {"kdtree": "#2a6fdb", "brute": "#e4572e"}
NAME = {"kdtree": "Kd-tree", "brute": "Brute force"}
PARTS = [("sampling", "Lấy mẫu", "#8e5bd8"), ("nearest_neighbour", "Láng giềng", "#2a6fdb"),
         ("collision", "Va chạm", "#e4572e"), ("other", "Phần còn lại", "#b5b5b5")]


def slope(x, y, x_min: float = 0.0) -> float:
    """Độ dốc hồi quy log-log trên các điểm có x >= x_min."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    m = np.isfinite(y) & (y > 0) & (x >= x_min)
    return float(np.polyfit(np.log(x[m]), np.log(y[m]), 1)[0])


def crossover(n, fast, slow) -> float:
    """n nhỏ nhất mà từ đó trở đi fast luôn nhanh hơn slow (nội suy log-log); nan nếu chưa xảy ra."""
    n = np.asarray(n, float)
    diff = np.log(np.asarray(fast, float)) - np.log(np.asarray(slow, float))
    if diff[-1] >= 0:
        return np.nan
    bad = np.flatnonzero(diff >= 0)
    if len(bad) == 0:
        return float(n[0])
    i = bad[-1]
    w = diff[i] / (diff[i] - diff[i + 1])
    return float(np.exp(np.log(n[i]) + w * (np.log(n[i + 1]) - np.log(n[i]))))


def rrt_radius(n: int, d: int) -> float:
    """Bán kính r_n của RRT* trên miền trống [0,1]^d với tham số mặc định."""
    gamma = 1.1 * (2 * (1 + 1 / d) / unit_ball_volume(d)) ** (1 / d)
    return min(gamma * (math.log(n) / n) ** (1 / d), 0.2 * math.sqrt(d))


def nn_query(ns, dims=(2, 4), n_queries=200, repeats=7, seed=0) -> pd.DataFrame:
    rows, pc = [], time.perf_counter
    rng = np.random.default_rng(seed)
    for d in dims:
        for n in ns:
            P, Q = rng.random((n, d)), rng.random((n_queries, d))
            r = rrt_radius(n, d)
            nns, best = {}, {}
            for kind in ("kdtree", "brute"):
                nn = nns[kind] = make_nn(kind, d)
                t = pc()
                for p in P:
                    nn.add(p)
                best[kind] = {"t_add": (pc() - t) / n, "t_nearest": np.inf, "t_radius": np.inf}
            for _ in range(repeats):
                for kind, nn in nns.items():
                    for col, query in (("t_nearest", nn.nearest), ("t_radius", lambda q, nn=nn: nn.radius(q, r))):
                        t = pc()
                        for q in Q:
                            query(q)
                        best[kind][col] = min(best[kind][col], (pc() - t) / n_queries)
            kd = nns["kdtree"]
            k = float(np.mean([len(kd.radius(q, r)) for q in Q]))
            for kind in nns:
                row = {"d": d, "n": n, "nn": kind, **best[kind], "k": k, "scan_nearest": n, "scan_radius": n}
                if kind == "kdtree":
                    kd.scanned = 0
                    for q in Q:
                        kd.nearest(q)
                    row["scan_nearest"], kd.scanned = kd.scanned / n_queries, 0
                    for q in Q:
                        kd.radius(q, r)
                    row["scan_radius"], row["depth"] = kd.scanned / n_queries, kd.max_depth
                rows.append(row)
            print(f"  nn_query d={d} n={n} xong", flush=True)
    return pd.DataFrame(rows)


def brute_alloc(ns=(16000, 32000, 64000), dims=(2, 4), repeats=300, seed=0) -> pd.DataFrame:
    """Chi phí mỗi điểm (ns) của brute force khi cấp phát mảng tạm mới và khi dùng lại một bộ đệm."""
    rng, rows, pc = np.random.default_rng(seed), [], time.perf_counter
    for d in dims:
        for n in ns:
            P, q = rng.random((n, d)), rng.random(d)
            buf = np.empty_like(P)
            best = {"new": np.inf, "reuse": np.inf}
            for _ in range(repeats):
                for kind in best:
                    t = pc()
                    diff = P - q if kind == "new" else np.subtract(P, q, out=buf)
                    np.argmin(np.einsum("ij,ij->i", diff, diff))
                    del diff
                    best[kind] = min(best[kind], pc() - t)
            rows.append({"d": d, "n": n, "ns_new": best["new"] / n * 1e9, "ns_reuse": best["reuse"] / n * 1e9})
    return pd.DataFrame(rows)


def empty_problem(d: int) -> Problem:
    w = BoxWorld(np.zeros(d), np.ones(d))
    return Problem(f"empty_d{d}", w, np.full(d, 0.1), np.full(d, 0.9), float(np.sqrt(d) * 0.8))


def rrt_total(Ns, dims=(2, 4), seeds=(0, 1, 2)) -> pd.DataFrame:
    rows = []
    for d in dims:
        prob = empty_problem(d)
        for N in Ns:
            for s in seeds:
                for kind in ("kdtree", "brute"):
                    res = RRTStar(nn=kind).solve(prob.fresh(), time_budget=1e9, seed=s, max_iters=N)
                    rows.append({"d": d, "N": N, "nn": kind, "seed": s, "time": res.wall_time,
                                 "n_nodes": res.n_nodes, "edge_checks": res.edge_checks})
            print(f"  rrt_total d={d} N={N} xong", flush=True)
    return pd.DataFrame(rows)


class _CountingRRTStar(RRTStar):
    """Đếm số đỉnh được cập nhật chi phí trong mỗi lần đổi cha (kích thước cây con)."""

    def _setup(self, problem) -> None:
        self.updates: list[int] = []
        super()._setup(problem)

    def _reparent(self, i: int, new_parent: int, new_cost: float) -> None:
        before = self.cost[: self.n].copy()
        super()._reparent(i, new_parent, new_cost)
        self.updates.append(int((self.cost[: self.n] != before).sum()))


def neighbours(Ns, dims=(2, 4), n_queries=2000, seed=0) -> pd.DataFrame:
    """Số láng giềng trung bình trong r_n trên cây RRT* thật: tại điểm đều trong miền, và tại điểm cách biên ít nhất r_n."""
    rows = []
    rng = np.random.default_rng(seed)
    for d in dims:
        for N in Ns:
            pl = _CountingRRTStar()
            tracemalloc.start()
            pl.solve(empty_problem(d), 1e9, seed, max_iters=N)
            mem = tracemalloc.get_traced_memory()[0]                # phần còn giữ khi chạy xong: cây, kd-tree, danh sách con
            tracemalloc.stop()
            r = rrt_radius(pl.n + 1, d)
            u = rng.random((n_queries, d))
            rows.append({"d": d, "N": N, "n": pl.n, "r": r,
                         "k_theory": 1.1 ** d * 2 * (1 + 1 / d) * math.log(pl.n + 1),
                         "k_interior": np.mean([len(pl.nn.radius(q, r)) for q in r + u * (1 - 2 * r)]),
                         "k_all": np.mean([len(pl.nn.radius(q, r)) for q in u]),
                         "reparent_per_it": len(pl.updates) / N, "updates_per_it": sum(pl.updates) / N,
                         "updates_max": max(pl.updates, default=0), "bytes_per_node": mem / pl.n})
    return pd.DataFrame(rows)


class PerLeafKDTree(KDTree):
    """Phương án đã bỏ: truy vấn bán kính tính khoảng cách riêng cho từng lá thay vì gom chỉ số rồi tính một lần."""

    def radius(self, x, r: float) -> np.ndarray:
        r2, parts, stack = r * r, [np.zeros(0, dtype=np.int64)], [self.root]
        while stack:
            node = stack.pop()
            if node.idx is not None:
                if len(node.idx):
                    parts.append(node.idx[self._leaf_d2(node.idx, x) <= r2])
                continue
            diff = x[node.dim] - node.split
            near, far = (node.left, node.right) if diff < 0 else (node.right, node.left)
            stack.append(near)
            if diff * diff <= r2:
                stack.append(far)
        return np.concatenate(parts)


def leaf_study(N, dims=(2, 3, 4), leaves=(8, 16, 32, 64, 128), repeats=5, seed=0) -> pd.DataFrame:
    """Phát lại chuỗi thao tác của RRT* (nearest, radius(r_n), add) từ cây rỗng tới N điểm; micro giây mỗi vòng."""
    variants = {("gom lá", lf): (lambda d, lf=lf: KDTree(d, leaf_size=lf)) for lf in leaves}
    variants.update({("từng lá", lf): (lambda d, lf=lf: PerLeafKDTree(d, leaf_size=lf)) for lf in (16, 64) if lf in leaves})
    variants[("brute force", 0)] = BruteForceNN
    rows, pc = [], time.perf_counter
    for d in dims:
        rng = np.random.default_rng(seed)
        P, Q = rng.random((N, d)), rng.random((N, d))
        radii = [0.0] + [rrt_radius(i + 1, d) for i in range(1, N)]
        times = {v: [] for v in variants}
        for _ in range(repeats):
            for v, make in variants.items():
                nn = make(d)
                nn.add(P[0])
                t = pc()
                for i in range(1, N):
                    nn.nearest(Q[i])
                    nn.radius(P[i], radii[i])
                    nn.add(P[i])
                times[v].append((pc() - t) / N * 1e6)
        rows += [{"d": d, "N": N, "method": m, "leaf": lf, "us_min": min(t), "us_med": float(np.median(t))}
                 for (m, lf), t in times.items()]
        print(f"  leaf_study d={d} xong", flush=True)
    return pd.DataFrame(rows)


def profile_breakdown(budget=5.0, seeds=(0, 1, 2)) -> pd.DataFrame:
    rows = []
    for prob in (clutter_2d(100), single_box_nd(4)):
        for s in seeds:
            for cls in (RRTStar, InformedRRTStar):
                res = cls(profile=True).solve(prob.fresh(), budget, s)
                e, tot = res.extra, res.wall_time
                rows.append({"problem": prob.name, "planner": res.planner, "seed": s, "sampling": e["t_sample"] / tot,
                             "nearest_neighbour": e["t_nn"] / tot, "collision": e["t_cc"] / tot,
                             "other": e["t_other"] / tot, "iterations": res.iterations, "n_nodes": res.n_nodes,
                             "edge_checks": res.edge_checks})
    return pd.DataFrame(rows)


def cprofile_top(budget=3.0) -> str:
    pr = cProfile.Profile()
    pr.enable()
    RRTStar().solve(clutter_2d(100).fresh(), budget, 0)
    pr.disable()
    buf = io.StringIO()
    pstats.Stats(pr, stream=buf).strip_dirs().sort_stats("tottime").print_stats(15)
    return buf.getvalue()


def summarize(nnq: pd.DataFrame, tot: pd.DataFrame) -> pd.DataFrame:
    """Độ dốc log-log (cả dải và nửa sau của dải) và điểm giao: mọi con số trích trong báo cáo đều nằm ở đây."""
    rows = []
    med = tot.groupby(["d", "nn", "N"])["time"].min().reset_index()
    for data, x, cols in ((nnq, "n", ("t_nearest", "t_radius", "scan_nearest", "scan_radius")), (med, "N", ("time",))):
        for d, gd in data.groupby("d"):
            by = {k: g.sort_values(x) for k, g in gd.groupby("nn")}
            for col in cols:
                xs = by["kdtree"][x].to_numpy()
                mid = xs[len(xs) // 2]
                cross = crossover(xs, by["kdtree"][col], by["brute"][col])
                for kind, g in by.items():
                    rows.append({"metric": "rrt_total" if col == "time" else col, "d": d, "nn": kind,
                                 "slope_all": slope(g[x], g[col]), "slope_tail": slope(g[x], g[col], mid),
                                 "tail_from": mid, "slope_last": slope(g[x], g[col], xs[-2]), "crossover": cross,
                                 "brute_over_kd_last": by["brute"][col].iloc[-1] / by["kdtree"][col].iloc[-1]})
    return pd.DataFrame(rows)


def _style(ax) -> None:
    for axis in (ax.xaxis, ax.yaxis):
        if axis.get_scale() == "log":
            axis.set_minor_formatter(plt.NullFormatter())         # nhãn 2x10^3, 3x10^3... chồng lên nhau
    ax.grid(color="#e6e6e6", lw=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def _save(fig, out: Path, name: str) -> None:
    for ext in ("png", "pdf"):
        fig.savefig(out / f"{name}.{ext}", dpi=160)
    plt.close(fig)


def plots(nnq: pd.DataFrame, tot: pd.DataFrame, leaf: pd.DataFrame, prof: pd.DataFrame, out: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(9.6, 3.3))
    for ax, (col, scale, title) in zip(axes, (("t_nearest", 1e6, "Láng giềng gần nhất (µs)"), ("t_radius", 1e6, "Trong bán kính $r_n$ (µs)"),
                                              ("scan_nearest", 1, "Số điểm duyệt, láng giềng gần nhất"))):
        for (d, kind), g in nnq.groupby(["d", "nn"]):
            if col == "scan_nearest" and kind == "brute" and d != nnq["d"].min():
                continue                                             # brute force luôn duyệt n điểm, không phụ thuộc d
            g = g.sort_values("n")
            ax.loglog(g["n"], g[col] * scale, marker="o" if d == 2 else "s", ls="-" if d == 2 else "--", ms=4, lw=1.6,
                      color=COLOR[kind], label=f"{NAME[kind]}, d = {d}")
        ax.set_title(title, fontsize=9)
        ax.set_xlabel("Số điểm n", fontsize=8)
        _style(ax)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=4, fontsize=8, frameon=False, handlelength=3)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    _save(fig, out, "loglog_nn_query")

    dims = sorted(tot["d"].unique())
    fig, axes = plt.subplots(1, len(dims), figsize=(7.6, 3.4), sharey=True)
    med = tot.groupby(["d", "nn", "N"])["time"].min().reset_index()
    for ax, d in zip(np.atleast_1d(axes), dims):
        g = med[med["d"] == d]
        for kind, h in g.groupby("nn"):
            ax.loglog(h["N"], h["time"], marker="o" if kind == "kdtree" else "s", ms=4.5, lw=1.8, color=COLOR[kind], label=NAME[kind])
        N = np.array(sorted(g["N"].unique()), float)
        t0 = g.loc[g["nn"] == "kdtree", "time"].min()
        ax.loglog(N, 0.6 * t0 * N * np.log(N) / (N[0] * np.log(N[0])), ":", color="#777777", lw=1.2, label="Mốc $N\\log N$")
        top = g.loc[g["nn"] == "brute", "time"].max()
        ax.loglog(N[-3:], 1.5 * top * (N[-3:] / N[-1]) ** 2, "-.", color="#777777", lw=1.2, label="Mốc $N^2$")
        ax.set_title(f"d = {d}", fontsize=9)
        ax.set_xlabel("Số vòng lặp N", fontsize=8)
        _style(ax)
    np.atleast_1d(axes)[0].set_ylabel("Tổng thời gian RRT* (s)", fontsize=8)
    fig.legend(*np.atleast_1d(axes)[0].get_legend_handles_labels(), loc="upper center", ncol=4, fontsize=8, frameon=False, handlelength=3)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    _save(fig, out, "loglog_rrt_total")

    fig, ax = plt.subplots(figsize=(5, 3.2))
    for (d, g), col, mk in zip(leaf[leaf["method"] == "gom lá"].groupby("d"), ("#2a6fdb", "#e4572e", "#29a36a"), "os^"):
        ax.plot(g["leaf"], g["us_min"], marker=mk, ms=5, lw=1.8, color=col, label=f"d = {d}")
    ax.set_xscale("log", base=2)
    ax.set_xticks(sorted(leaf.loc[leaf["leaf"] > 0, "leaf"].unique()))
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Số điểm tối đa trong một lá", fontsize=8)
    ax.set_ylabel("Thời gian láng giềng mỗi vòng (µs)", fontsize=8)
    ax.legend(fontsize=8, frameon=False)
    _style(ax)
    fig.tight_layout()
    _save(fig, out, "leaf_size")

    m = prof.groupby(["problem", "planner"])[[p[0] for p in PARTS]].mean().iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 2.7))
    left = np.zeros(len(m))
    for col, label, color in PARTS:
        v = m[col].to_numpy()
        ax.barh(range(len(m)), v, left=left, height=0.62, color=color, edgecolor="white", lw=1.5, label=label)
        for y, (a, w) in enumerate(zip(left, v)):
            if w >= 0.05:
                ax.text(a + w / 2, y, f"{100 * w:.0f}%", ha="center", va="center", fontsize=8,
                        color="black" if col == "other" else "white")
        left += v
    ax.set_yticks(range(len(m)), [f"{pl}\n{pr}" for pr, pl in m.index], fontsize=8)
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{100 * v:.0f}%"))
    ax.legend(fontsize=8, frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4)
    _style(ax)
    ax.grid(False)
    fig.tight_layout()
    _save(fig, out, "profile_breakdown")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/scaling")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--jobs", type=int, default=4, help="chỉ dùng cho rrt_variants (ngân sách theo số vòng lặp)")
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if args.quick:
        ns, Ns, seeds, budget, n_leaf, reps = [500, 2000, 8000], [500, 1000, 2000], (0,), 1.0, 2000, 2
    else:
        ns, Ns, seeds, budget, n_leaf, reps = [500 * 2 ** i for i in range(8)], [1000 * 2 ** i for i in range(7)], \
            (0, 1, 2), 5.0, 16000, 5
    meta = collect_meta({"ns": ns, "Ns": Ns, "seeds": list(seeds), "budget": budget, "n_leaf": n_leaf, "repeats": reps})
    (out / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    prof = profile_breakdown(budget, seeds)
    prof.to_csv(out / "profile.csv", index=False)
    (out / "cprofile_top.txt").write_text(cprofile_top(budget), encoding="utf-8")
    leaf = leaf_study(n_leaf, repeats=reps)
    leaf.to_csv(out / "leaf_study.csv", index=False)
    nnq = nn_query(ns)
    nnq.to_csv(out / "nn_query.csv", index=False)
    brute_alloc().to_csv(out / "brute_alloc.csv", index=False)
    near = neighbours(Ns[::2])
    near.to_csv(out / "neighbours.csv", index=False)
    tot = rrt_total(Ns, seeds=seeds)
    tot.to_csv(out / "rrt_total.csv", index=False)
    summ = summarize(nnq, tot)
    summ.to_csv(out / "summary.csv", index=False)
    plots(nnq, tot, leaf, prof, out)
    for t in (summ, near, leaf, prof.groupby(["problem", "planner"]).mean(numeric_only=True)):
        print(t.round(3).to_string(), end="\n\n")
    rrt_variants.main(["--out", str(out), "--jobs", str(args.jobs)] + (["--quick"] if args.quick else []))
    print(f"Đã lưu {out}")


if __name__ == "__main__":
    main()
