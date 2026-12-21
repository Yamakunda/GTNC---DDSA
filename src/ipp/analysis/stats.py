"""Thống kê theo quy chuẩn mục 3.3 của đề.

Gói phụ trách: Gói D – thực nghiệm, thống kê

- median + CI 95% của median bằng thống kê thứ tự (nhị thức), xử lý được run chưa giải (cost = inf)
- success rate theo thời gian
- Mann-Whitney U hai phía + hiệu chỉnh Holm cho nhiều cặp + effect size Vargha-Delaney A12
- optimality gap (c - c*) / c*
"""
from __future__ import annotations

import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats


def load(results_dir) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    p = Path(results_dir)
    runs = pd.read_parquet(p / "runs.parquet")
    events = pd.read_parquet(p / "events.parquet")
    problems = json.load(open(p / "problems.json"))
    return runs, events, problems


def median_ci(x, conf: float = 0.95) -> tuple[float, float, float]:
    """Median và CI của median dựa trên thống kê thứ tự (không cần giả định phân phối)."""
    x = np.sort(np.asarray(x, dtype=float))
    n = len(x)
    if n == 0:
        return np.nan, np.nan, np.nan
    med = float(np.median(x))           # inf nếu hơn nửa số run chưa có lời giải
    alpha = 1 - conf
    lo = int(stats.binom.ppf(alpha / 2, n, 0.5))
    hi = int(stats.binom.ppf(1 - alpha / 2, n, 0.5))
    lo = max(lo - 1, 0)
    hi = min(hi, n - 1)
    return med, float(x[lo]), float(x[hi])


def cost_at_times(events: pd.DataFrame, grid: np.ndarray) -> pd.DataFrame:
    """Chi phí tốt nhất của từng run tại các mốc thời gian trong grid (hàm bậc thang)."""
    rows = []
    for (prob, plan, run), g in events.groupby(["problem", "planner", "run"], sort=False):
        g = g.sort_values("t")
        t = g["t"].to_numpy()
        c = np.minimum.accumulate(g["cost"].to_numpy())
        k = np.searchsorted(t, grid, side="right") - 1
        vals = np.where(k >= 0, c[np.maximum(k, 0)], np.inf)
        rows.append(pd.DataFrame({"problem": prob, "planner": plan, "run": run, "t": grid, "cost": vals}))
    return pd.concat(rows, ignore_index=True)


def curve_summary(events: pd.DataFrame, n_points: int = 60) -> pd.DataFrame:
    """Median + CI của chi phí và success rate theo thời gian, cho từng (bài toán, planner)."""
    out = []
    for prob, ge in events.groupby("problem"):
        tmax = ge["t"].max()
        tmin = max(ge.loc[ge["t"] > 0, "t"].min(), 1e-3)
        grid = np.geomspace(tmin, tmax, n_points)
        ca = cost_at_times(ge, grid)
        for (plan, t), g in ca.groupby(["planner", "t"]):
            med, lo, hi = median_ci(g["cost"])
            out.append({"problem": prob, "planner": plan, "t": t, "median": med, "lo": lo, "hi": hi,
                        "success": float(np.isfinite(g["cost"]).mean())})
    return pd.DataFrame(out)


def summary_table(runs: pd.DataFrame) -> pd.DataFrame:
    """Bảng chính: success, thời gian tới lời giải đầu, chi phí cuối, gap, số collision check."""
    r = runs.copy()
    r["gap"] = (r["cost_final"] - r["c_star"]) / r["c_star"]
    rows = []
    for (prob, plan), g in r.groupby(["problem", "planner"]):
        q = lambda s: (np.nanmedian(s), np.nanpercentile(s, 25), np.nanpercentile(s, 75))  # noqa: E731
        tf = g["time_first"].replace(np.inf, np.nan)
        gp = g["gap"].replace(np.inf, np.nan)
        rows.append({
            "problem": prob, "planner": plan, "n": len(g),
            "success": g["cost_final"].pipe(np.isfinite).mean(),
            "t_first_med": q(tf)[0], "t_first_q1": q(tf)[1], "t_first_q3": q(tf)[2],
            "cost_med": np.median(g["cost_final"]),
            "gap_med": q(gp)[0], "gap_q1": q(gp)[1], "gap_q3": q(gp)[2],
            "edge_checks_med": np.median(g["edge_checks"]), "state_checks_med": np.median(g["state_checks"]),
            "iters_med": np.median(g["iterations"]), "valid_paths": (g["path_valid"] != False).mean(),  # noqa: E712
        })
        for c in ("mem_peak_mb", "mem_solve_mb"):          # kết quả cũ (trước khi đo bộ nhớ) không có hai cột này
            if c in g:
                rows[-1][f"{c}_med"] = np.median(g[c])
    return pd.DataFrame(rows)


def a12(x, y) -> float:
    """Vargha-Delaney A12 = P(X > Y) + 0.5 P(X = Y). Với metric càng nhỏ càng tốt, A12 < 0.5 nghĩa là X tốt hơn."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    gt = (x[:, None] > y[None, :]).sum()
    eq = (x[:, None] == y[None, :]).sum()
    return float((gt + 0.5 * eq) / (len(x) * len(y)))


def pairwise_tests(runs: pd.DataFrame, metric: str = "cost_final", alpha: float = 0.05) -> pd.DataFrame:
    """Mann-Whitney U cho mọi cặp planner trên từng bài toán, hiệu chỉnh Holm theo từng bài toán."""
    from statsmodels.stats.multitest import multipletests

    out = []
    for prob, g in runs.groupby("problem"):
        planners = sorted(g["planner"].unique())
        rows = []
        for a, b in itertools.combinations(planners, 2):
            x = g.loc[g["planner"] == a, metric].to_numpy(float)
            y = g.loc[g["planner"] == b, metric].to_numpy(float)
            big = np.nanmax(np.concatenate([x[np.isfinite(x)], y[np.isfinite(y)], [1.0]])) * 10
            x, y = np.where(np.isfinite(x), x, big), np.where(np.isfinite(y), y, big)   # chưa giải = tệ nhất
            if np.all(x == x[0]) and np.all(y == x[0]):
                p = 1.0
            else:
                p = stats.mannwhitneyu(x, y, alternative="two-sided").pvalue
            rows.append({"problem": prob, "metric": metric, "A": a, "B": b, "median_A": np.median(x),
                         "median_B": np.median(y), "p": p, "A12": a12(x, y)})
        if rows:
            ps = [r["p"] for r in rows]
            rej, p_holm, _, _ = multipletests(ps, alpha=alpha, method="holm")
            for r, ph, rj in zip(rows, p_holm, rej):
                r["p_holm"] = ph
                r["significant"] = bool(rj)
                r["better"] = (r["A"] if r["A12"] < 0.5 else r["B"]) if rj else "-"
        out.extend(rows)
    return pd.DataFrame(out)


def time_to_within(events: pd.DataFrame, runs: pd.DataFrame, eps: float = 0.05) -> pd.DataFrame:
    """Thời gian đầu tiên chi phí <= (1 + eps) c* (inf nếu không đạt). Dùng cho đồ thị 'lợi ích theo d'."""
    cstar = runs.groupby("problem")["c_star"].first()
    rows = []
    for (prob, plan, run), g in events.groupby(["problem", "planner", "run"]):
        target = (1 + eps) * cstar[prob]
        hit = g.loc[g["cost"] <= target, "t"]
        rows.append({"problem": prob, "planner": plan, "run": run,
                     "t_within": float(hit.min()) if len(hit) else np.inf})
    return pd.DataFrame(rows)
