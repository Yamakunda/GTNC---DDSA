"""Thống kê theo quy chuẩn mục 3.3 của đề.

- median + CI 95% của median bằng thống kê thứ tự (nhị thức), xử lý được run chưa giải (cost = inf)
- success rate theo thời gian
- Mann-Whitney U hai phía + hiệu chỉnh Holm cho nhiều cặp + effect size Vargha-Delaney A12
- Wilcoxon signed-rank ghép cặp theo seed cho các cặp planner có cùng lời giải đầu (phân tích độ nhạy)
- optimality gap (c - c*) / c*

Lần chạy chưa giải có chi phí, gap và thời gian = inf ở MỌI bảng, không bị loại: median = inf nghĩa là hơn nửa
số lần chạy chưa giải được.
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


def quartiles(x) -> tuple[float, float, float]:
    """(Q1, median, Q3), nội suy tuyến tính như np.percentile nhưng nhận inf (np.percentile trả nan khi nội suy với inf)."""
    x = np.sort(np.asarray(x, dtype=float))
    if len(x) == 0 or np.isnan(x).any():
        return np.nan, np.nan, np.nan
    out = []
    for q in (0.25, 0.5, 0.75):
        pos = q * (len(x) - 1)
        a, b, frac = x[int(np.floor(pos))], x[int(np.ceil(pos))], pos % 1
        out.append(float(a if a == b else a + frac * (b - a)))
    return tuple(out)


def cost_at_times(events: pd.DataFrame, grid: np.ndarray, x: str = "t") -> pd.DataFrame:
    """Chi phí tốt nhất của từng run tại các mốc trong grid (hàm bậc thang).

    x: trục hoành, "t" (giây) hoặc "edge_checks" (số lần kiểm tra cạnh, không phụ thuộc ngôn ngữ).
    """
    rows = []
    for (prob, plan, run), g in events.groupby(["problem", "planner", "run"], sort=False):
        g = g.sort_values([x, "t"])
        t = g[x].to_numpy()
        c = np.minimum.accumulate(g["cost"].to_numpy())
        k = np.searchsorted(t, grid, side="right") - 1
        vals = np.where(k >= 0, c[np.maximum(k, 0)], np.inf)
        rows.append(pd.DataFrame({"problem": prob, "planner": plan, "run": run, x: grid, "cost": vals}))
    return pd.concat(rows, ignore_index=True)


def _full_range(ge: pd.DataFrame, x: str) -> pd.Series:
    """Với mỗi planner: mốc x lớn nhất mà mọi lần chạy đều đã đi tới (dữ liệu của một bài toán).

    Planner chạy hết ngân sách nhưng thực hiện ít lần kiểm tra cạnh thì không có số liệu ở xa hơn mốc này.
    Lần chạy dừng sớm (RRT-Connect dừng ở lời giải đầu) giữ nguyên kết quả mãi, nên không giới hạn: inf.
    """
    last = ge.groupby(["planner", "run"])[["t", x] if x != "t" else ["t"]].max()
    full = last["t"] >= 0.9 * ge["t"].max()
    return last[x].where(full, np.inf).groupby("planner").min()


def curve_summary(events: pd.DataFrame, n_points: int = 60, x: str = "t") -> pd.DataFrame:
    """Median + CI của chi phí và success rate theo x ("t" hoặc "edge_checks"), cho từng (bài toán, planner)."""
    out = []
    for prob, ge in events.groupby("problem"):
        xmax = ge[x].max()
        xmin = max(ge.loc[ge[x] > 0, x].min(), 1e-3)
        grid = np.geomspace(xmin, xmax, n_points)
        limit = _full_range(ge, x) if x != "t" else None
        ca = cost_at_times(ge, grid, x)
        for (plan, v), g in ca.groupby(["planner", x]):
            if limit is not None and v > limit[plan]:
                continue
            med, lo, hi = median_ci(g["cost"])
            out.append({"problem": prob, "planner": plan, x: v, "median": med, "lo": lo, "hi": hi,
                        "success": float(np.isfinite(g["cost"]).mean())})
    return pd.DataFrame(out)


def summary_table(runs: pd.DataFrame) -> pd.DataFrame:
    """Bảng chính: success, thời gian tới lời giải đầu, chi phí cuối, gap (median, IQR, CI 95%), số collision check."""
    r = runs.copy()
    r["gap"] = (r["cost_final"] - r["c_star"]) / r["c_star"]
    rows = []
    for (prob, plan), g in r.groupby(["problem", "planner"]):
        row = {"problem": prob, "planner": plan, "n": len(g),
               "success": g["cost_final"].pipe(np.isfinite).mean()}
        for name, col in (("t_first", "time_first"), ("cost", "cost_final"), ("gap", "gap")):
            row[f"{name}_q1"], row[f"{name}_med"], row[f"{name}_q3"] = quartiles(g[col])
        _, row["gap_lo"], row["gap_hi"] = median_ci(g["gap"])
        row.update({
            "edge_checks_med": np.median(g["edge_checks"]), "state_checks_med": np.median(g["state_checks"]),
            "iters_med": np.median(g["iterations"]), "valid_paths": (g["path_valid"] != False).mean(),  # noqa: E712
        })
        for c in ("mem_peak_mb", "mem_solve_mb"):  # results/ cũ chưa có hai cột này
            if c in g:
                row[f"{c}_med"] = np.median(g[c])
        rows.append(row)
    return pd.DataFrame(rows)


def a12(x, y) -> float:
    """Vargha-Delaney A12 = P(X > Y) + 0.5 P(X = Y). Với metric càng nhỏ càng tốt, A12 < 0.5 nghĩa là X tốt hơn."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    gt = (x[:, None] > y[None, :]).sum()
    eq = (x[:, None] == y[None, :]).sum()
    return float((gt + 0.5 * eq) / (len(x) * len(y)))


def paired_p(x, y) -> float:
    """Wilcoxon signed-rank hai phía trên hiệu x - y cùng seed. Không có hiệu nào khác 0 thì p = 1."""
    d = np.asarray(x, float) - np.asarray(y, float)
    return float(stats.wilcoxon(d).pvalue) if d.any() else 1.0


def _same_first_solution(ga: pd.DataFrame, gb: pd.DataFrame) -> bool:
    """Hai planner (đã sắp theo run) có lời giải đầu trùng khít ở mọi seed, vd RRT* và Informed RRT* tự cài.

    Khi đó hai mẫu không độc lập, và chênh lệch thời gian tới lời giải đầu chỉ là nhiễu đo.
    """
    if "cost_first" not in ga or list(ga["run"]) != list(gb["run"]):
        return False
    a, b = ga["cost_first"].to_numpy(float), gb["cost_first"].to_numpy(float)
    both = np.isfinite(a) & np.isfinite(b)
    return bool(both.any() and np.array_equal(a[both], b[both]))


def pairwise_tests(runs: pd.DataFrame, metric: str = "cost_final", alpha: float = 0.05) -> pd.DataFrame:
    """Mann-Whitney U cho mọi cặp planner trên từng bài toán, hiệu chỉnh Holm theo từng bài toán.

    Kết luận (cột significant, better) theo Mann-Whitney. Với cặp có cùng lời giải đầu (cột same_first):
      - metric "time_first": không kiểm định (p = nan) và không tính vào số cặp của Holm;
      - metric khác: thêm Wilcoxon ghép cặp theo seed (p_paired, p_holm_paired) làm phân tích độ nhạy.
    """
    from statsmodels.stats.multitest import multipletests

    out = []
    for prob, g in runs.groupby("problem"):
        by = {p: q.sort_values("run") for p, q in g.groupby("planner")}
        rows = []
        for a, b in itertools.combinations(sorted(by), 2):
            x, y = by[a][metric].to_numpy(float), by[b][metric].to_numpy(float)
            med_a, med_b = quartiles(x)[1], quartiles(y)[1]
            big = np.nanmax(np.concatenate([x[np.isfinite(x)], y[np.isfinite(y)], [1.0]])) * 10
            x, y = np.where(np.isfinite(x), x, big), np.where(np.isfinite(y), y, big)   # chưa giải = tệ nhất
            same = _same_first_solution(by[a], by[b])
            p = p_paired = np.nan
            if not (same and metric == "time_first"):
                p = 1.0 if np.all(x == x[0]) and np.all(y == x[0]) else \
                    float(stats.mannwhitneyu(x, y, alternative="two-sided").pvalue)
                p_paired = paired_p(x, y) if same else np.nan
            rows.append({"problem": prob, "metric": metric, "A": a, "B": b, "median_A": med_a, "median_B": med_b,
                         "same_first": same, "p": p, "A12": a12(x, y), "p_holm": np.nan, "significant": False,
                         "better": "-", "p_paired": p_paired, "p_holm_paired": np.nan})
        for col, col_holm in (("p", "p_holm"), ("p_paired", "p_holm_paired")):
            tested = [r for r in rows if np.isfinite(r[col])]
            if not tested:
                continue
            rej, p_holm, _, _ = multipletests([r[col] for r in tested], alpha=alpha, method="holm")
            for r, ph, rj in zip(tested, p_holm, rej):
                r[col_holm] = float(ph)
                if col == "p" and rj:
                    r["significant"] = True
                    r["better"] = r["A"] if r["A12"] < 0.5 else r["B"]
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
