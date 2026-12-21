"""Sinh mọi bảng và đồ thị cho chương 5 của báo cáo từ một thư mục kết quả.

Gói phụ trách: Gói D – thực nghiệm, thống kê

    python -m ipp.analysis.make_figures results/main --out figures/main

Đầu ra:
  cost_time_<bài toán>.png/pdf   đường cost-time (median + CI 95%) và success rate theo thời gian
  time_first_box.png             boxplot thời gian tới lời giải đầu
  success_vs_w.png               success rate theo độ rộng khe w (P2)
  within5_vs_d.png               thời gian để chi phí <= 1.05 c* theo số chiều d (P3)
  problems.png                   hình các bài toán 2D kèm đường tối ưu
  summary.csv / summary.tex      bảng chính
  tests_cost.csv, tests_time.csv kiểm định Mann-Whitney + Holm
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import stats as S  # noqa: E402

PALETTE = ["#2a6fdb", "#e4572e", "#29a36a", "#8e5bd8", "#f2a541", "#6b6b6b", "#17becf", "#b5651d",
           "#d62f8c", "#7f7f00"]
SUMMARY_COLS = ["problem", "planner", "success", "t_first_med", "cost_med", "gap_med", "edge_checks_med"]


def _colors(planners):
    return {p: PALETTE[i % len(PALETTE)] for i, p in enumerate(sorted(planners))}


def plot_cost_time(curves: pd.DataFrame, runs: pd.DataFrame, out: Path) -> None:
    cols = _colors(curves["planner"].unique())
    for prob, g in curves.groupby("problem"):
        cstar = runs.loc[runs["problem"] == prob, "c_star"].iloc[0]
        fig, (ax, ax2) = plt.subplots(2, 1, figsize=(6.4, 5.2), sharex=True,
                                      gridspec_kw={"height_ratios": [3, 1]})
        for plan, gp in g.groupby("planner"):
            gp = gp.sort_values("t")
            m = np.isfinite(gp["median"])
            ax.plot(gp["t"][m], gp["median"][m], color=cols[plan], label=plan, lw=1.6)
            lo = gp["lo"].where(np.isfinite(gp["lo"]))
            hi = gp["hi"].where(np.isfinite(gp["hi"]))
            ax.fill_between(gp["t"], lo, hi, color=cols[plan], alpha=0.15, lw=0)
            ax2.plot(gp["t"], 100 * gp["success"], color=cols[plan], lw=1.4)
        if np.isfinite(cstar):
            ax.axhline(cstar, color="k", ls="--", lw=0.8, label="c* (tối ưu)")
        ax.set_xscale("log")
        ax.set_ylabel("Chi phí đường đi (median, CI 95%)")
        ax.set_title(prob)
        ax.legend(fontsize=7, frameon=False)
        ax2.set_ylabel("Success (%)")
        ax2.set_xlabel("Thời gian (s, thang log)")
        ax2.set_ylim(-3, 103)
        fig.tight_layout()
        for ext in ("png", "pdf"):
            fig.savefig(out / f"cost_time_{prob}.{ext}", dpi=160)
        plt.close(fig)


def plot_time_first(runs: pd.DataFrame, out: Path) -> None:
    probs = sorted(runs["problem"].unique())
    planners = sorted(runs["planner"].unique())
    fig, axes = plt.subplots(1, len(probs), figsize=(2.6 * len(probs), 3.6), squeeze=False)
    for ax, prob in zip(axes[0], probs):
        data = [runs.loc[(runs["problem"] == prob) & (runs["planner"] == p), "time_first"]
                .replace(np.inf, np.nan).dropna().to_numpy() for p in planners]
        ax.boxplot(data, showfliers=False)
        ax.set_xticks(range(1, len(planners) + 1))
        ax.set_xticklabels(planners, rotation=70, fontsize=6)
        ax.set_yscale("log")
        ax.set_title(prob, fontsize=8)
    axes[0][0].set_ylabel("Thời gian tới lời giải đầu (s)")
    fig.tight_layout()
    fig.savefig(out / "time_first_box.png", dpi=160)
    fig.savefig(out / "time_first_box.pdf")
    plt.close(fig)


def plot_success_vs_w(runs: pd.DataFrame, problems: dict, out: Path) -> None:
    r = runs[runs["problem"].str.startswith("P2_wallgap")].copy()
    if r.empty:
        return
    r["w"] = r["problem"].map(lambda p: problems[p]["spec"]["w"])
    cols = _colors(r["planner"].unique())
    fig, ax = plt.subplots(figsize=(5, 3.4))
    for plan, g in r.groupby("planner"):
        s = g.groupby("w")["cost_final"].apply(lambda c: 100 * np.isfinite(c).mean())
        ax.plot(s.index, s.values, "o-", color=cols[plan], label=plan)
    ax.set_xscale("log")
    ax.invert_xaxis()
    ax.set_xlabel("Độ rộng khe w (thang log, hẹp dần sang phải)")
    ax.set_ylabel("Success (%) trong ngân sách")
    ax.legend(fontsize=7, frameon=False)
    fig.tight_layout()
    fig.savefig(out / "success_vs_w.png", dpi=160)
    fig.savefig(out / "success_vs_w.pdf")
    plt.close(fig)


def plot_within_vs_d(events: pd.DataFrame, runs: pd.DataFrame, out: Path, eps: float = 0.05) -> None:
    sel = runs["problem"].str.startswith("P3_box")
    if not sel.any():
        return
    tw = S.time_to_within(events[events["problem"].isin(runs.loc[sel, "problem"].unique())], runs[sel], eps)
    tw["d"] = tw["problem"].str.extract(r"d(\d+)").astype(int)
    cols = _colors(tw["planner"].unique())
    fig, ax = plt.subplots(figsize=(5, 3.4))
    for plan, g in tw.groupby("planner"):
        med = g.groupby("d")["t_within"].median()
        ax.plot(med.index, med.replace(np.inf, np.nan).values, "o-", color=cols[plan], label=plan)
    ax.set_yscale("log")
    ax.set_xlabel("Số chiều d")
    ax.set_ylabel(f"Median thời gian tới {1 + eps:.2f} c* (s)")
    ax.legend(fontsize=7, frameon=False)
    fig.tight_layout()
    fig.savefig(out / "within5_vs_d.png", dpi=160)
    fig.savefig(out / "within5_vs_d.pdf")
    plt.close(fig)
    tw.to_csv(out / "time_within5.csv", index=False)


def plot_problems(problems: dict, out: Path) -> None:
    from ..geometry.world import BoxWorld
    from ..reference.visibility import c_star_2d

    two_d = {k: v for k, v in problems.items() if len(v["start"]) == 2}
    if not two_d:
        return
    fig, axes = plt.subplots(1, len(two_d), figsize=(3 * len(two_d), 3.1), squeeze=False)
    for ax, (name, p) in zip(axes[0], sorted(two_d.items())):
        w = p["world"]
        world = BoxWorld(w["bounds_lo"], w["bounds_hi"], w["box_lo"], w["box_hi"])
        for lo, hi in zip(world.box_lo, world.box_hi):
            ax.add_patch(plt.Rectangle(lo, *(hi - lo), color="#555", lw=0))
        _, path = c_star_2d(world, p["start"], p["goal"], return_path=True)
        if len(path):
            ax.plot(path[:, 0], path[:, 1], "-", color="#e4572e", lw=1.5)
        ax.plot(*p["start"], "o", color="#29a36a")
        ax.plot(*p["goal"], "*", color="#2a6fdb", ms=10)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(f"{name}\nc* = {p['c_star']:.4f}", fontsize=7)
    fig.tight_layout()
    fig.savefig(out / "problems.png", dpi=160)
    fig.savefig(out / "problems.pdf")
    plt.close(fig)


def write_summary_tex(summ: pd.DataFrame, path: Path) -> None:
    """Bảng chính cho báo cáo. escape=True vì tên bài toán và tên cột có dấu "_"."""
    summ[SUMMARY_COLS].to_latex(path, index=False, float_format="%.4g", escape=True)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("results")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    out = Path(args.out or Path("figures") / Path(args.results).name)
    out.mkdir(parents=True, exist_ok=True)
    runs, events, problems = S.load(args.results)

    summ = S.summary_table(runs)
    summ.to_csv(out / "summary.csv", index=False)
    write_summary_tex(summ, out / "summary.tex")
    S.pairwise_tests(runs, "cost_final").to_csv(out / "tests_cost.csv", index=False)
    S.pairwise_tests(runs, "time_first").to_csv(out / "tests_time.csv", index=False)

    curves = S.curve_summary(events)
    curves.to_csv(out / "curves.csv", index=False)
    plot_cost_time(curves, runs, out)
    plot_time_first(runs, out)
    plot_success_vs_w(runs, problems, out)
    plot_within_vs_d(events, runs, out)
    plot_problems(problems, out)
    print(summ[SUMMARY_COLS].to_string(index=False))
    print(f"Đã lưu bảng và đồ thị vào {out}")


if __name__ == "__main__":
    main()
