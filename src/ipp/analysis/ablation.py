"""Bảng và hình cho ablation của gói C (mục 5.8 của báo cáo).

    python -m ipp.analysis.ablation results/ablation results/ablation_iters

make_figures so mọi cặp planner (12 biến thể = 66 cặp), nên hiệu chỉnh Holm rất chặt. Ablation chỉ hỏi "bỏ hoặc thay
MỘT thành phần thì sao", nên ở đây mỗi biến thể chỉ so với một mốc đã định trước:
  - biến thể của Informed RRT* so với "IRRT* direct" (bản mặc định);
  - biến thể bán kính của RRT* so với RRT* gốc; RRT* gốc so với "IRRT* direct".
Mann-Whitney hai phía trên chi phí cuối, hiệu chỉnh Holm trong từng bài toán; lần chạy chưa giải xếp tệ nhất.
Phân tích độ nhạy: Wilcoxon signed-rank ghép cặp theo seed (cột p_paired, p_holm_paired), cùng hiệu chỉnh Holm.
Kết luận chính vẫn theo Mann-Whitney, là kiểm định định trước và cũng là kiểm định của thực nghiệm chính.

Đầu ra trong figures/<tên>/ (tên của thư mục kết quả):
  ablation_tests.csv   mỗi dòng một cặp (biến thể, mốc): gap, CI, p, p sau Holm (thường và ghép cặp), A12, số vòng,
                       tỉ lệ mẫu có ích
  ablation_rows.tex    các dòng bảng để chép vào báo cáo
  <tên>_gap.pdf/png    gap median và CI 95% của từng biến thể
  <tên>_conv.pdf/png   gap theo số vòng lặp (hoặc thời gian) của RRT*, lấy mẫu đều và lấy mẫu trực tiếp
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter, LogLocator, NullLocator  # noqa: E402
from scipy.stats import mannwhitneyu, wilcoxon  # noqa: E402
from statsmodels.stats.multitest import multipletests  # noqa: E402

from . import stats as S  # noqa: E402

REF = "IRRT* direct"
RRT_BASE = ("RRT* gamma1.1", "RRT*")          # cùng một cấu hình, tên khác nhau ở hai file config
INK, MUTED, ACCENT = "#333333", "#8a8a8a", "#2a6fdb"


def reference(planner: str, planners) -> str | None:
    """Mốc so sánh của một biến thể; None nếu nó chính là mốc chung."""
    if planner == REF:
        return None
    if planner.startswith("RRT*") and planner not in RRT_BASE:
        return next(p for p in RRT_BASE if p in planners)
    return REF


def informed_probability(problem: dict, n_mc: int = 200_000, seed: int = 0):
    """Hàm c -> xác suất một mẫu đều trong miền rơi vào X_PHS(c), ước lượng bằng Monte Carlo (đúng cả khi PHS tràn miền)."""
    w, s, g = problem["world"], np.array(problem["start"]), np.array(problem["goal"])
    X = np.random.default_rng(seed).uniform(w["bounds_lo"], w["bounds_hi"], size=(n_mc, len(s)))
    f = np.sort(np.linalg.norm(X - s, axis=1) + np.linalg.norm(X - g, axis=1))
    return lambda c: np.searchsorted(f, c, side="right") / n_mc


def useful_fraction(events: pd.DataFrame, prob) -> float:
    """Tỉ lệ kỳ vọng số mẫu nằm trong X_PHS(c_best) kể từ lời giải đầu, của một lần chạy lấy mẫu ĐỀU trong miền.

    c_best không đổi giữa hai sự kiện liên tiếp (mọi lần giảm đều được ghi), nên đây là tổng có trọng số theo số vòng lặp.
    """
    e = events[np.isfinite(events["cost"])].sort_values("it")
    it, c = e["it"].to_numpy(), e["cost"].to_numpy()
    steps = np.diff(it)
    return float((steps * prob(c[:-1])).sum() / steps.sum()) if steps.sum() else np.nan


def paired_p(x: np.ndarray, y: np.ndarray) -> float:
    """Wilcoxon signed-rank trên hiệu chi phí cùng seed; hai lần đều chưa giải thì hiệu bằng 0."""
    with np.errstate(invalid="ignore"):
        d = np.where(x == y, 0.0, x - y)
    return float(wilcoxon(d).pvalue) if d.any() else 1.0


def planned_tests(runs: pd.DataFrame, events: pd.DataFrame, problems: dict, alpha: float = 0.05) -> pd.DataFrame:
    out = []
    tw = S.time_to_within(events, runs).set_index(["problem", "planner", "run"])["t_within"]
    for prob, g in runs.groupby("problem"):
        planners = list(g["planner"].unique())
        cost = {p: q.sort_values("run")["cost_final"].to_numpy(float) for p, q in g.groupby("planner")}
        seeds = {p: sorted(q["run"]) for p, q in g.groupby("planner")}
        c_star = g["c_star"].iloc[0]
        p_in = informed_probability(problems[prob])
        rows = []
        for p in planners:
            q = g[g["planner"] == p]
            med, lo, hi = S.median_ci((cost[p] - c_star) / c_star)
            sampled_uniformly = p.startswith("RRT*") or p == "IRRT* uniform"
            ev = events[(events["problem"] == prob) & (events["planner"] == p)]
            rows.append({
                "problem": prob, "planner": p, "ref": reference(p, planners), "n": len(q),
                "success": float(np.isfinite(cost[p]).mean()), "gap_med": med, "gap_lo": lo, "gap_hi": hi,
                "iters_med": float(q["iterations"].median()), "nodes_med": float(q["n_nodes"].median()),
                "time_med": float(q["wall_time"].median()), "edge_checks_med": float(q["edge_checks"].median()),
                "t_within5_med": float(tw.loc[prob, p].median()),
                "useful_frac": float(np.median([useful_fraction(e, p_in) for _, e in ev.groupby("run")]))
                if sampled_uniformly else 1.0,
            })
            if (ref := rows[-1]["ref"]) is not None:
                x, y = cost[p], cost[ref]
                rows[-1].update(gap_ref=float(np.median((y - c_star) / c_star)), A12=S.a12(x, y),
                                p=1.0 if np.array_equal(x, y) else float(mannwhitneyu(x, y).pvalue),
                                p_paired=paired_p(x, y) if seeds[p] == seeds[ref] else np.nan)
        tested = [r for r in rows if r["ref"]]
        rej, p_holm, _, _ = multipletests([r["p"] for r in tested], alpha=alpha, method="holm")
        pp = np.array([r["p_paired"] for r in tested])
        pp_holm = multipletests(pp, alpha=alpha, method="holm")[1] if np.isfinite(pp).all() else np.full_like(pp, np.nan)
        for r, ph, rj, pph in zip(tested, p_holm, rej, pp_holm):
            r.update(p_holm=float(ph), significant=bool(rj), p_holm_paired=float(pph),
                     verdict=("kém hơn" if r["A12"] > 0.5 else "tốt hơn") if rj else "không khác biệt")
        out.extend(rows)
    return pd.DataFrame(out)


def _num(x: float, fmt: str) -> str:
    return format(x, fmt).replace(".", "{,}")


def write_rows(t: pd.DataFrame, path: Path) -> None:
    """Mỗi biến thể một dòng; mỗi bài toán một ô 'gap% (p sau Holm)', in đậm khi khác mốc có ý nghĩa."""
    probs = list(dict.fromkeys(t["problem"]))
    lines = ["% biến thể & " + " & ".join(probs) + r" \\"]
    for p, g in t.groupby("planner", sort=False):
        g = g.set_index("problem")
        cells = []
        for pr in probs:
            r = g.loc[pr]
            cell = _num(100 * r["gap_med"], ".2f") if np.isfinite(r["gap_med"]) else r"$\infty$"
            if pd.notna(r["ref"]):              # None thành NaN khi vào DataFrame
                cell = rf"\textbf{{{cell}}}" if r["significant"] else cell
                cell += r" {\scriptsize(" + ("$<$0{,}001" if r["p_holm"] < 1e-3 else _num(r["p_holm"], ".3f")) + ")}"
            cells.append(cell)
        lines.append(f"{p} & " + " & ".join(cells) + r" \\")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _log_axis(axis, subs) -> None:
    """Vạch của trục log: ghi số thường (0.5, 1, 2) thay cho 10^k; không có vạch phụ nên nhãn không chồng nhau."""
    axis.set_major_locator(LogLocator(subs=subs))
    axis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    axis.set_minor_locator(NullLocator())


def plot_gap(t: pd.DataFrame, path: Path) -> None:
    probs = list(dict.fromkeys(t["problem"]))
    order = list(dict.fromkeys(t["planner"]))
    fig, axes = plt.subplots(1, len(probs), figsize=(1.4 * len(probs) + 1.2, 0.24 * len(order) + 1.0), sharey=True)
    for ax, pr in zip(np.atleast_1d(axes), probs):
        g = t[t["problem"] == pr].set_index("planner")
        ax.axvline(100 * g.loc[REF, "gap_med"], color=ACCENT, lw=0.8, ls=":", zorder=1)
        for y, p in enumerate(order):
            r = g.loc[p]
            if not np.isfinite(r["gap_med"]):
                continue
            col = ACCENT if p == REF else INK
            ax.plot([100 * r["gap_lo"], 100 * min(r["gap_hi"], 1e3)], [y, y], color=col, lw=1.6, solid_capstyle="round")
            filled = p == REF or r["significant"]
            ax.plot(100 * r["gap_med"], y, "o", ms=5.5, mec=col, mew=1.3, mfc=col if filled else "white", zorder=3)
        ax.set_title(pr, fontsize=8, color=INK)
        if g["gap_med"].max() > 10 * g["gap_med"].min() > 0:       # một biến thể quá kém sẽ ép các chấm khác vào nhau
            ax.set_xscale("log")
            _log_axis(ax.xaxis, (1, 2, 5))
        else:
            ax.set_xlim(left=0)
        ax.grid(axis="x", color="#e6e6e6", lw=0.6)
        ax.set_axisbelow(True)
        ax.tick_params(labelsize=7, colors=INK, length=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(MUTED)
    first = np.atleast_1d(axes)[0]
    first.set_yticks(range(len(order)), order)
    first.set_ylim(len(order) - 0.5, -0.5)
    fig.supxlabel("Gap median (%) và CI 95%. Chấm đặc: khác mốc có ý nghĩa sau Holm; chấm rỗng: không", fontsize=7.5,
                  color=INK)
    fig.tight_layout()
    fig.savefig(path.with_suffix(".pdf"))
    fig.savefig(path.with_suffix(".png"), dpi=170)
    plt.close(fig)


def plot_convergence(events: pd.DataFrame, runs: pd.DataFrame, path: Path, by: str = "it") -> None:
    """Gap median và CI 95% theo số vòng lặp (by="it") hoặc thời gian (by="t"); lần chạy chưa giải có gap vô hạn."""
    base = next(p for p in RRT_BASE if p in set(runs["planner"]))
    lines = [(base, "RRT*", "#e4572e", "--"), ("IRRT* uniform", "Tỉa cây, lấy mẫu đều", "#29a36a", "-."),
             (REF, "Informed RRT* (trực tiếp)", ACCENT, "-")]
    c_star = runs.groupby("problem")["c_star"].first()
    probs = list(dict.fromkeys(runs["problem"]))
    fig, axes = plt.subplots(1, len(probs), figsize=(1.35 * len(probs) + 0.5, 2.3))
    for ax, pr in zip(np.atleast_1d(axes), probs):
        ev = events[(events["problem"] == pr) & events["planner"].isin([x[0] for x in lines])]
        end = ev.groupby(["planner", "run"])[by].max().min()
        grid = np.geomspace(end / 100, end, 60)
        at = S.cost_at_times(ev.assign(t=ev[by]), grid)
        for plan, label, col, ls in lines:
            ci = np.array([S.median_ci(100 * (c / c_star[pr] - 1)) for _, c in at[at["planner"] == plan].groupby("t")["cost"]])
            ci[~np.isfinite(ci)] = np.nan
            ax.plot(grid, ci[:, 0], color=col, ls=ls, lw=1.5, label=label)
            ax.fill_between(grid, ci[:, 1], ci[:, 2], color=col, alpha=0.15, lw=0)
        ax.set_xscale("log")
        ax.set_yscale("log")
        _log_axis(ax.xaxis, (1, 3) if ax.get_xlim()[1] < 30 * ax.get_xlim()[0] else (1,))
        _log_axis(ax.yaxis, (1, 2, 5))
        ax.set_title(pr, fontsize=8, color=INK)
        ax.grid(color="#e6e6e6", lw=0.6)
        ax.tick_params(labelsize=6.5, colors=INK, length=0, which="both")
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    first = np.atleast_1d(axes)[0]
    first.set_ylabel("Gap (%)", fontsize=8, color=INK)
    fig.supxlabel("Số vòng lặp" if by == "it" else "Thời gian (s)", fontsize=8, color=INK)
    fig.legend(*first.get_legend_handles_labels(), loc="upper center", ncol=3, fontsize=7.5, frameon=False,
               handlelength=3)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(path.with_suffix(".pdf"))
    fig.savefig(path.with_suffix(".png"), dpi=170)
    plt.close(fig)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("results", nargs="+")
    ap.add_argument("--out", default="figures")
    args = ap.parse_args(argv)
    for res in map(Path, args.results):
        out = Path(args.out) / res.name
        out.mkdir(parents=True, exist_ok=True)
        runs, events, problems = S.load(res)
        cfg = json.load(open(res / "meta.json", encoding="utf-8"))["config"]
        t = planned_tests(runs, events, problems)
        order = {p["name"]: i for i, p in enumerate(cfg["planners"])}
        t = t.sort_values(["problem", "planner"], key=lambda c: c.map(order) if c.name == "planner" else c)
        t.to_csv(out / "ablation_tests.csv", index=False)
        write_rows(t, out / "ablation_rows.tex")
        plot_gap(t, out / f"{res.name}_gap")
        plot_convergence(events, runs.sort_values("problem"), out / f"{res.name}_conv", "it" if cfg.get("max_iters") else "t")
        cols = ["problem", "planner", "gap_med", "gap_lo", "gap_hi", "gap_ref", "A12", "p_holm", "p_holm_paired", "verdict",
                "iters_med", "useful_frac"]
        print(t[cols].round(4).to_string(index=False))
        print(f"Đã lưu {out}")


if __name__ == "__main__":
    main()
