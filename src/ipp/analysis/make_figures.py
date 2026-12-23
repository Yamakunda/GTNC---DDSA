"""Sinh mọi bảng và đồ thị cho chương 5 của báo cáo từ một thư mục kết quả.

    python -m ipp.analysis.make_figures results/main --out figures/main

Đầu ra:
  cost_time_<bài toán>.png/pdf   đường cost-time (median + CI 95%) và success rate theo thời gian
  cost_checks_<bài toán>.png/pdf chi phí theo số lần kiểm tra cạnh (đại lượng không phụ thuộc ngôn ngữ, mục 5.3 của đề)
  time_first_box.png             boxplot thời gian tới lời giải đầu
  success_vs_w.png               success rate theo độ rộng khe w (P2)
  time_first_vs_w.png            thời gian tới lời giải đầu theo độ rộng khe w (P2)
  within5_vs_d.png               thời gian để chi phí <= 1.05 c* theo số chiều d (P3)
  problems.png                   hình các bài toán 2D kèm đường tối ưu
  summary.csv / summary.tex      bảng chính: median [Q1; Q3], mọi cột nằm trong summary.csv
  tests_cost.csv, tests_time.csv kiểm định Mann-Whitney + Holm, kèm Wilcoxon ghép cặp cho cặp có cùng lời giải đầu
  curves.csv, curves_checks.csv  số liệu của hai loại đường trên

Trong các hình đường: nét liền = planner tự cài, nét đứt = planner của OMPL (C++).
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

PALETTE = ["#2a6fdb", "#e4572e", "#29a36a", "#8e5bd8", "#b87a00", "#6b6b6b", "#17becf", "#b5651d",
           "#d62f8c", "#7f7f00"]
SUMMARY_COLS = ["problem", "planner", "success", "t_first_med", "t_first_q1", "t_first_q3", "cost_med",
                "gap_med", "gap_q1", "gap_q3", "edge_checks_med"]
X_LABEL = {"t": "Thời gian (s, thang log)", "edge_checks": "Số lần kiểm tra cạnh (thang log)"}


def _colors(planners):
    return {p: PALETTE[i % len(PALETTE)] for i, p in enumerate(sorted(planners))}


def _ls(planner: str) -> str:
    return "--" if "(OMPL)" in planner else "-"


def _save(fig, out: Path, name: str) -> None:
    for ext in ("png", "pdf"):
        fig.savefig(out / f"{name}.{ext}", dpi=160)
    plt.close(fig)


def plot_curves(curves: pd.DataFrame, runs: pd.DataFrame, out: Path, x: str = "t", prefix: str = "cost_time") -> None:
    """Chi phí (median, CI) và success rate theo x, mỗi bài toán một hình."""
    cols = _colors(curves["planner"].unique())
    for prob, g in curves.groupby("problem"):
        cstar = runs.loc[runs["problem"] == prob, "c_star"].iloc[0]
        fig, (ax, ax2) = plt.subplots(2, 1, figsize=(6.4, 5.2), sharex=True,
                                      gridspec_kw={"height_ratios": [3, 1]})
        for plan, gp in g.groupby("planner"):
            gp = gp.sort_values(x)
            m = np.isfinite(gp["median"])
            ax.plot(gp[x][m], gp["median"][m], color=cols[plan], ls=_ls(plan), label=plan, lw=1.6)
            lo = gp["lo"].where(np.isfinite(gp["lo"]))
            hi = gp["hi"].where(np.isfinite(gp["hi"]))
            ax.fill_between(gp[x], lo, hi, color=cols[plan], alpha=0.15, lw=0)
            ax2.plot(gp[x], 100 * gp["success"], color=cols[plan], ls=_ls(plan), lw=1.4)
        if np.isfinite(cstar):
            ax.axhline(cstar, color="k", ls=":", lw=1, label="c* (tối ưu)")
        ax.set_xscale("log")
        ax.set_ylabel("Chi phí đường đi (median, CI 95%)")
        ax.set_title(prob)
        ax.legend(fontsize=7, frameon=False)
        ax2.set_ylabel("Success (%)")
        ax2.set_xlabel(X_LABEL[x])
        ax2.set_ylim(-3, 103)
        fig.tight_layout()
        _save(fig, out, f"{prefix}_{prob}")


def plot_time_first(runs: pd.DataFrame, out: Path) -> None:
    """Boxplot chỉ vẽ được lần chạy đã giải; nhãn ghi k/n khi có lần chưa giải."""
    probs = sorted(runs["problem"].unique())
    planners = sorted(runs["planner"].unique())
    fig, axes = plt.subplots(1, len(probs), figsize=(2.6 * len(probs), 3.6), squeeze=False)
    for ax, prob in zip(axes[0], probs):
        data, labels = [], []
        for p in planners:
            t = runs.loc[(runs["problem"] == prob) & (runs["planner"] == p), "time_first"].to_numpy(float)
            ok = t[np.isfinite(t)]
            data.append(ok)
            labels.append(p if len(ok) == len(t) else f"{p} ({len(ok)}/{len(t)} giải được)")
        ax.boxplot(data, showfliers=False)
        ax.set_xticks(range(1, len(planners) + 1))
        ax.set_xticklabels(labels, rotation=70, fontsize=6)
        ax.set_yscale("log")
        ax.set_title(prob, fontsize=8)
    axes[0][0].set_ylabel("Thời gian tới lời giải đầu (s)")
    fig.tight_layout()
    _save(fig, out, "time_first_box")


def plot_vs_w(runs: pd.DataFrame, problems: dict, out: Path) -> None:
    """P2: success rate và thời gian tới lời giải đầu theo độ rộng khe w."""
    r = runs[runs["problem"].str.startswith("P2_wallgap")].copy()
    if r.empty:
        return
    r["w"] = r["problem"].map(lambda p: problems[p]["spec"]["w"])
    cols = _colors(r["planner"].unique())
    widths = sorted(r["w"].unique())
    for name, ylabel in (("success_vs_w", "Success (%) trong ngân sách"),
                         ("time_first_vs_w", "Thời gian tới lời giải đầu (s)\nmedian, CI 95%")):
        fig, ax = plt.subplots(figsize=(5.6, 3.6))
        for k, (plan, g) in enumerate(r.groupby("planner")):
            by_w = g.groupby("w")
            dodge = 1.0
            if name == "success_vs_w":
                y = by_w["cost_final"].apply(lambda c: 100 * np.isfinite(c).mean())
            else:
                ci = np.array([S.median_ci(t) for _, t in by_w["time_first"]])
                ci = pd.DataFrame(np.where(np.isfinite(ci), ci, np.nan), index=list(by_w.groups))
                y = ci[0]
                dodge = 1.03 ** (len(cols) // 2 - k)     # tách nhẹ theo trục w để các thanh CI không đè lên nhau
                ax.vlines(ci.index * dodge, ci[1], ci[2], color=cols[plan], lw=1.2, alpha=0.6)
                ax.set_yscale("log")
            ax.plot(y.index * dodge, y.values, "o", ls=_ls(plan), color=cols[plan], label=plan, lw=1.6)
        ax.set_xscale("log")
        ax.set_xticks(widths, [f"{w:g}" for w in widths])
        ax.minorticks_off()
        ax.invert_xaxis()
        ax.set_xlabel("Độ rộng khe w (thang log, hẹp dần sang phải)")
        ax.set_ylabel(ylabel)
        ax.legend(fontsize=7, frameon=False)
        fig.tight_layout()
        _save(fig, out, name)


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
        ax.plot(med.index, med.replace(np.inf, np.nan).values, "o", ls=_ls(plan), color=cols[plan], label=plan)
    ax.set_yscale("log")
    ax.set_xticks(sorted(tw["d"].unique()))
    ax.set_xlabel("Số chiều d")
    ax.set_ylabel(f"Median thời gian tới {1 + eps:.2f} c* (s)")
    ax.legend(fontsize=7, frameon=False)
    fig.tight_layout()
    _save(fig, out, "within5_vs_d")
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
    fig.savefig(out / "problems.png", dpi=160, bbox_inches="tight")
    fig.savefig(out / "problems.pdf", bbox_inches="tight")
    plt.close(fig)


def _num(v: float, digits: int) -> str:
    """Số theo kiểu Việt Nam cho LaTeX: 1234.5 -> 1.234{,}5; inf -> $\\infty$; nan -> --."""
    if np.isnan(v):
        return "--"
    if np.isinf(v):
        return r"$\infty$"
    return f"{v:,.{digits}f}".replace(",", "\0").replace(".", "{,}").replace("\0", ".")


def _med_iqr(med: float, q1: float, q3: float, scale: float, digits: int) -> str:
    return f"{_num(scale * med, digits)} [{_num(scale * q1, digits)}; {_num(scale * q3, digits)}]"


def write_summary_tex(summ: pd.DataFrame, path: Path) -> None:
    """Bảng chính cho báo cáo: median [Q1; Q3]. Chỉ là môi trường tabular, chèn bằng \\input."""
    lines = [r"\begin{tabular}{llrrrrr}", r"\toprule",
             r"Bài toán & Planner & Giải được (\%) & Lời giải đầu (ms) & Chi phí & Gap (\%) & Kiểm tra cạnh \\"]
    for prob, g in summ.groupby("problem", sort=False):
        lines.append(r"\midrule")
        for k, r in enumerate(g.to_dict("records")):
            lines.append(" & ".join([
                prob.replace("_", r"\_") if k == 0 else "", r["planner"].replace("_", r"\_"),
                _num(100 * r["success"], 0),
                _med_iqr(r["t_first_med"], r["t_first_q1"], r["t_first_q3"], 1e3, 1),
                _num(r["cost_med"], 4),
                _med_iqr(r["gap_med"], r["gap_q1"], r["gap_q3"], 100, 2),
                _num(r["edge_checks_med"], 0)]) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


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
    plot_curves(curves, runs, out)
    checks = S.curve_summary(events, x="edge_checks")
    checks.to_csv(out / "curves_checks.csv", index=False)
    plot_curves(checks, runs, out, x="edge_checks", prefix="cost_checks")
    plot_time_first(runs, out)
    plot_vs_w(runs, problems, out)
    plot_within_vs_d(events, runs, out)
    plot_problems(problems, out)
    print(summ[SUMMARY_COLS].to_string(index=False))
    print(f"Đã lưu bảng và đồ thị vào {out}")


if __name__ == "__main__":
    main()
