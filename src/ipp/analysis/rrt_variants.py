"""Mỗi bước của RRT* giúp bao nhiêu? Tắt ChooseParent, Rewire hoặc cả hai (= RRT) rồi so với RRT* (mục 5.7).

    python -m ipp.analysis.rrt_variants --out results/scaling --jobs 4

Ngân sách là SỐ VÒNG LẶP, nên kết quả chỉ phụ thuộc seed, không phụ thuộc tốc độ máy; chạy song song không ảnh hưởng.
Mỗi biến thể so với RRT* bằng Mann-Whitney hai phía trên chi phí cuối, hiệu chỉnh Holm trong từng bài toán.
Lần chạy chưa giải có chi phí inf và xếp tệ nhất.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import mannwhitneyu  # noqa: E402
from statsmodels.stats.multitest import multipletests  # noqa: E402

from ..planners import RRTStar  # noqa: E402
from ..problems import make_problem  # noqa: E402
from .stats import a12, median_ci  # noqa: E402

BASE = "RRT*"
VARIANTS = {
    BASE: {},
    "Tắt ChooseParent": {"choose_parent": False},
    "Tắt Rewire": {"rewiring": False},
    "Tắt cả hai (RRT)": {"choose_parent": False, "rewiring": False},
}
STYLE = {BASE: ("#e4572e", "-"), "Tắt ChooseParent": ("#2a6fdb", "--"), "Tắt Rewire": ("#29a36a", "-."),
         "Tắt cả hai (RRT)": ("#8e5bd8", ":")}
PROBLEMS = [{"kind": "clutter2d", "seed": 100}, {"kind": "singlebox", "d": 2}, {"kind": "singlebox", "d": 4}]


def _run(job) -> list[dict]:
    spec, variant, seed, grid = job
    prob = make_problem(spec)
    res = RRTStar(**VARIANTS[variant]).solve(prob.fresh(), 1e9, seed, max_iters=int(grid[-1]))
    if res.solved and not res.path_valid:
        raise RuntimeError(f"đường đi không hợp lệ: {prob.name}, {variant}, seed {seed}")
    it = np.array([e.it for e in res.events])
    cost = np.array([e.cost for e in res.events])
    # sự kiện được ghi mỗi khi chi phí giảm, nên hàm bậc thang này chính xác tại mọi mốc
    k = np.searchsorted(it, grid, side="right") - 1
    at = np.where(k >= 0, cost[np.maximum(k, 0)], np.inf)
    return [{"problem": prob.name, "variant": variant, "seed": seed, "it": int(i), "gap": float(c / prob.c_star - 1),
             "edge_checks": res.edge_checks, "n_nodes": res.n_nodes} for i, c in zip(grid, at)]


def run(grid, seeds, jobs: int = 4) -> pd.DataFrame:
    todo = [(p, v, s, np.asarray(grid)) for p in PROBLEMS for v in VARIANTS for s in seeds]
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        return pd.DataFrame([r for rows in ex.map(_run, todo, chunksize=4) for r in rows])


def tests(df: pd.DataFrame, alpha: float = 0.05) -> pd.DataFrame:
    """Gap ở vòng lặp cuối: median, CI 95%, kiểm định so với RRT*."""
    out = []
    for prob, g in df[df["it"] == df["it"].max()].groupby("problem", sort=False):
        ref = g.loc[g["variant"] == BASE, "gap"].to_numpy()
        rows = []
        for v in VARIANTS:
            x = g.loc[g["variant"] == v, "gap"].to_numpy()
            med, lo, hi = median_ci(x)
            rows.append({"problem": prob, "variant": v, "n": len(x), "solved": int(np.isfinite(x).sum()), "gap_med": med,
                         "gap_lo": lo, "gap_hi": hi, "A12": a12(x, ref),
                         "p": np.nan if v == BASE else float(mannwhitneyu(x, ref, alternative="two-sided").pvalue),
                         "edge_checks_med": float(g.loc[g["variant"] == v, "edge_checks"].median())})
        rej, p_holm, _, _ = multipletests([r["p"] for r in rows[1:]], alpha=alpha, method="holm")
        for r, p, s in zip(rows[1:], p_holm, rej):
            r["p_holm"], r["significant"] = float(p), bool(s)
        out += rows
    return pd.DataFrame(out)


def plot(df: pd.DataFrame, out: Path) -> None:
    probs = list(dict.fromkeys(df["problem"]))
    fig, axes = plt.subplots(1, len(probs), figsize=(9, 3.1))
    for ax, pr in zip(axes, probs):
        for v, (col, ls) in STYLE.items():
            g = df[(df["problem"] == pr) & (df["variant"] == v)]
            ci = np.array([median_ci(100 * x) for _, x in g.groupby("it")["gap"]])
            ci[~np.isfinite(ci)] = np.nan
            its = np.sort(g["it"].unique())
            ax.plot(its, ci[:, 0], color=col, ls=ls, lw=1.8, label=v)
            ax.fill_between(its, ci[:, 1], ci[:, 2], color=col, alpha=0.13, lw=0)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:g}"))
        ax.yaxis.set_minor_formatter(plt.NullFormatter())
        ax.xaxis.set_minor_formatter(plt.NullFormatter())
        ax.set_title(pr, fontsize=9)
        ax.set_xlabel("Số vòng lặp", fontsize=8)
        ax.grid(color="#e6e6e6", lw=0.6)
        ax.tick_params(labelsize=7.5)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].set_ylabel("Gap median (%), CI 95%", fontsize=8)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=4, fontsize=8, frameon=False, handlelength=3)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    for ext in ("png", "pdf"):
        fig.savefig(out / f"rrt_variants.{ext}", dpi=160)
    plt.close(fig)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/scaling")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    n_max, n_seeds = (1000, 3) if args.quick else (8000, 30)
    grid = np.unique(np.append(np.geomspace(100, n_max, 40).astype(int), [n_max // 8, n_max // 4, n_max // 2]))
    df = run(grid, range(100, 100 + n_seeds), args.jobs)          # seed của tập báo cáo
    df.to_csv(out / "rrt_variants.csv", index=False)
    t = tests(df)
    t.to_csv(out / "rrt_variants_tests.csv", index=False)
    plot(df, out)
    print(t.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
