"""Thống kê phải đúng trên dữ liệu nhỏ tính được bằng tay, kể cả khi có lần chạy chưa giải (inf)."""
import numpy as np
import pandas as pd
import pytest
from scipy import stats as sps

from ipp.analysis import stats as S

INF = np.inf


def make_runs(cost: dict, first: dict | None = None, t_first: dict | None = None) -> pd.DataFrame:
    """cost, first, t_first: planner -> danh sách giá trị theo seed. c* = 1. Mặc định mỗi planner có lời giải đầu riêng."""
    rows = []
    for k, (plan, cs) in enumerate(cost.items()):
        for i, c in enumerate(cs):
            rows.append({"problem": "p", "planner": plan, "run": i, "cost_final": c, "c_star": 1.0,
                         "cost_first": first[plan][i] if first else 10.0 + k,
                         "time_first": t_first[plan][i] if t_first else (0.1 if np.isfinite(c) else INF),
                         "edge_checks": 1, "state_checks": 1, "iterations": 1, "path_valid": True})
    return pd.DataFrame(rows)


def make_events(rows) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["planner", "run", "t", "edge_checks", "cost"]).assign(problem="p")


# ---- median, CI, tứ phân vị

@pytest.mark.parametrize("n, lo, hi", [(20, 6, 15), (30, 10, 21), (50, 18, 33)])
def test_median_ci_order_statistics_cover_95(n, lo, hi):
    med, a, b = S.median_ci(np.random.default_rng(0).permutation(np.arange(1, n + 1)))
    assert (med, a, b) == ((n + 1) / 2, lo, hi)
    # X(lo) <= median < X(hi) khi số điểm dưới median nằm trong [lo, hi - 1]
    assert sps.binom.cdf(hi - 1, n, 0.5) - sps.binom.cdf(lo - 1, n, 0.5) >= 0.95


def test_quartiles_match_numpy_and_accept_inf():
    x = np.random.default_rng(1).normal(size=51)
    assert np.allclose(S.quartiles(x), np.percentile(x, [25, 50, 75]))
    assert S.quartiles([1, 2, 3, INF, INF]) == (2, 3, INF)
    assert S.quartiles([1, INF, INF, INF]) == (INF, INF, INF)
    assert all(np.isnan(S.quartiles([])))


# ---- bảng tổng hợp

def test_summary_counts_unsolved_runs_as_infinite():
    """10/50 lần giải được: gap median phải là inf, không phải median của 10 lần may mắn."""
    s = S.summary_table(make_runs({"A": [1.05] * 10 + [INF] * 40})).iloc[0]
    assert s["success"] == 0.2
    assert s["gap_med"] == s["cost_med"] == s["t_first_med"] == INF


def test_summary_gap_median_iqr_and_ci():
    s = S.summary_table(make_runs({"A": 1 + np.arange(1, 51) / 100})).iloc[0]
    assert np.allclose([s["gap_q1"], s["gap_med"], s["gap_q3"]], [0.1325, 0.255, 0.3775])
    assert np.allclose([s["gap_lo"], s["gap_hi"]], [0.18, 0.33])


# ---- kiểm định

def test_a12_direction_and_ties():
    assert S.a12([1, 2], [3, 4]) == 0
    assert S.a12([3, 4], [1, 2]) == 1
    assert S.a12([1, 1], [1, 1]) == 0.5


def test_pairwise_matches_scipy_and_manual_holm():
    rng = np.random.default_rng(2)
    cost = {"A": 1 + rng.random(30), "B": 1.2 + rng.random(30), "C": 1.9 + rng.random(30)}
    t = S.pairwise_tests(make_runs(cost)).set_index(["A", "B"])
    p = np.array([sps.mannwhitneyu(cost[a], cost[b]).pvalue for a, b in t.index])
    assert np.allclose(t["p"], p)
    order = np.argsort(p)
    holm = np.empty(3)
    holm[order] = np.minimum(np.maximum.accumulate(p[order] * [3, 2, 1]), 1)
    assert np.allclose(t["p_holm"], holm)
    assert t.loc[("A", "C"), "better"] == "A" and t.loc[("A", "C"), "significant"]


def test_pairwise_ranks_unsolved_last():
    t = S.pairwise_tests(make_runs({"A": [1.01] * 10 + [INF] * 40, "B": [1.10] * 50})).iloc[0]
    assert t["better"] == "B" and t["A12"] == 0.8
    assert t["median_A"] == INF


def test_pairwise_identical_results_are_not_significant():
    t = S.pairwise_tests(make_runs({"A": [INF] * 30, "B": [INF] * 30})).iloc[0]
    assert t["p"] == 1 and not t["significant"] and t["better"] == "-"


def test_same_first_solution_is_paired_on_cost_and_skipped_on_time():
    """RRT* và Informed RRT* cùng seed có cùng lời giải đầu: so chi phí thì thêm Wilcoxon, không so thời gian đầu."""
    rng = np.random.default_rng(3)
    base = 1.5 + rng.random(30)
    cost = {"Informed RRT*": base - 0.05 - 0.01 * rng.random(30), "RRT*": base, "X": 1.5 + rng.random(30)}
    first = {"Informed RRT*": base + 1, "RRT*": base + 1, "X": base + 2}
    # RRT* đo chậm hơn hẳn: nếu vẫn kiểm định thì sẽ ra "có ý nghĩa" dù hai bên chạy cùng một mã
    t_first = {"Informed RRT*": 0.1 + 0.01 * rng.random(30), "RRT*": 0.2 + 0.01 * rng.random(30),
               "X": 0.3 + 0.01 * rng.random(30)}
    runs = make_runs(cost, first, t_first)

    c = S.pairwise_tests(runs, "cost_final").set_index(["A", "B"])
    pair = ("Informed RRT*", "RRT*")
    assert c["same_first"].to_dict() == {pair: True, ("Informed RRT*", "X"): False, ("RRT*", "X"): False}
    assert np.isclose(c.loc[pair, "p_paired"], sps.wilcoxon(cost[pair[0]] - cost[pair[1]]).pvalue)
    assert c.loc[pair, "p_paired"] < 1e-6 < 0.05 < c.loc[pair, "p"]      # ghép cặp nhạy hơn
    assert c["p_paired"].notna().sum() == 1

    t = S.pairwise_tests(runs, "time_first").set_index(["A", "B"])
    assert np.isnan(t.loc[pair, "p"]) and not t.loc[pair, "significant"] and t.loc[pair, "better"] == "-"
    others = t.drop(index=[pair])
    assert others["significant"].all()
    assert np.isclose(others["p_holm"].min(), 2 * others["p"].min())     # Holm chỉ tính 2 cặp được kiểm định


def test_paired_p_handles_no_difference():
    assert S.paired_p([1, 2, 3], [1, 2, 3]) == 1.0


# ---- đường chi phí

def test_cost_at_times_is_a_step_function():
    ev = make_events([("A", 0, 0.1, 10, INF), ("A", 0, 0.2, 20, 1.5), ("A", 0, 0.4, 40, 1.2)])
    assert S.cost_at_times(ev, np.array([0.05, 0.2, 0.3, 9]))["cost"].tolist() == [INF, 1.5, 1.5, 1.2]
    assert S.cost_at_times(ev, np.array([5, 39, 40]), "edge_checks")["cost"].tolist() == [INF, 1.5, 1.2]


def test_curve_by_edge_checks_stops_where_data_stops():
    """Planner chậm không được kéo dài quá số lần kiểm tra nó đã làm; planner dừng sớm thì giữ nguyên kết quả."""
    rows = []
    for run in range(5):
        rows += [("fast", run, 0.1, 10, 1.5), ("fast", run, 1.0, 1000, 1.1)]
        rows += [("slow", run, 0.1, 5, 1.6), ("slow", run, 1.0, 100 + run, 1.3)]
        rows += [("stops", run, 0.1, 8, 2.0)]
    c = S.curve_summary(make_events(rows), x="edge_checks")
    last = c.groupby("planner")["edge_checks"].max()
    assert last["slow"] <= 100
    assert np.isclose(last["fast"], 1000) and np.isclose(last["stops"], 1000)
    by_time = S.curve_summary(make_events(rows)).groupby("planner")["t"].max()
    assert np.allclose(by_time, 1.0)                                    # theo thời gian: mọi planner cùng ngân sách


def test_time_to_within():
    runs = make_runs({"A": [1.04, 1.2]})
    ev = make_events([("A", 0, 0.1, 1, 1.5), ("A", 0, 0.3, 2, 1.04), ("A", 1, 0.2, 1, 1.2)])
    assert S.time_to_within(ev, runs)["t_within"].tolist() == [0.3, INF]
