"""Phân tích ablation: mốc so sánh, tỉ lệ mẫu có ích, kiểm định theo cặp định trước."""
import numpy as np
import pandas as pd

from ipp.analysis import ablation as A
from ipp.planners import RRTStar
from ipp.problems import single_box_nd
from ipp.sampling import phs_volume

VARIANTS = ["IRRT* direct", "IRRT* uniform", "RRT* gamma1.1", "RRT* knn"]


def test_reference_of_each_variant():
    assert [A.reference(p, VARIANTS) for p in VARIANTS] == [None, "IRRT* direct", "IRRT* direct", "RRT* gamma1.1"]
    assert A.reference("RRT*", ["RRT*", "IRRT* direct"]) == "IRRT* direct"


def test_useful_fraction_matches_formula():
    """P3, d = 3: PHS nằm trọn trong miền nên xác suất phải khớp thể tích PHS; tổng lấy trọng số theo số vòng."""
    prob = single_box_nd(3)
    p_in = A.informed_probability({"world": prob.world.to_dict(), "start": prob.start, "goal": prob.goal})
    a, b = phs_volume(1.0, prob.c_min, 3), phs_volume(0.97, prob.c_min, 3)
    assert abs(p_in(1.0) - a) < 0.005 and abs(p_in(0.97) - b) < 0.005
    ev = pd.DataFrame({"it": [5, 10, 40, 100], "cost": [np.inf, 1.0, 0.97, 0.97]})
    assert abs(A.useful_fraction(ev, p_in) - (30 * a + 60 * b) / 90) < 0.005


def test_useful_fraction_matches_counted_samples():
    """So với đếm trực tiếp số mẫu của RRT* rơi vào X_PHS(c_best)."""
    prob, hits = single_box_nd(2), []

    class Spy(RRTStar):
        def _sample(self, rng):
            x = super()._sample(rng)
            if self.goal_idx >= 0:
                hits.append(np.linalg.norm(x - self.start) + np.linalg.norm(x - self.goal) <= self.c_best)
            return x

    res = Spy().solve(prob.fresh(), 60, seed=0, max_iters=3000)
    p_in = A.informed_probability({"world": prob.world.to_dict(), "start": prob.start, "goal": prob.goal})
    assert abs(A.useful_fraction(pd.DataFrame([e.as_dict() for e in res.events]), p_in) - np.mean(hits)) < 0.04


def test_paired_test_uses_the_seed_pairs():
    """Hiệu nhỏ nhưng cùng dấu ở mọi seed: chỉ kiểm định ghép cặp thấy được khi dao động giữa các seed lớn hơn nhiều."""
    x = np.random.default_rng(1).uniform(1.0, 2.0, 30)
    assert A.paired_p(x, x + 0.01) < 1e-6 and A.paired_p(x, x) == 1.0
    unsolved = x.copy()
    unsolved[:3] = np.inf
    assert A.paired_p(unsolved, unsolved) == 1.0                        # inf - inf không được thành nan
    worse = np.where(np.isinf(unsolved), np.inf, x + 0.01)
    assert A.paired_p(unsolved, worse) < 1e-4


def test_planned_tests_and_outputs(tmp_path):
    rng = np.random.default_rng(0)
    prob = single_box_nd(2)
    level = {"IRRT* direct": 0.01, "IRRT* uniform": 0.05, "RRT* gamma1.1": 0.05, "RRT* knn": 0.05}
    runs, events = [], []
    for p, gap in level.items():
        for r in range(30):
            c = np.inf if (p == "RRT* knn" and r < 5) else prob.c_star * (1 + gap * rng.uniform(0.8, 1.2))
            key = {"problem": prob.name, "planner": p, "run": r}
            runs.append(key | {"cost_final": c, "c_star": prob.c_star, "iterations": 100, "n_nodes": 90, "wall_time": 1.0,
                               "edge_checks": 10})
            events += [key | {"it": 1, "t": 0.1, "cost": np.inf}, key | {"it": 100, "t": 1.0, "cost": c}]
    problems = {prob.name: {"world": prob.world.to_dict(), "start": prob.start.tolist(), "goal": prob.goal.tolist()}}
    t = A.planned_tests(pd.DataFrame(runs), pd.DataFrame(events), problems)
    q = t.set_index("planner")
    assert q.loc["IRRT* uniform", "verdict"] == "kém hơn" and q.loc["IRRT* uniform", "A12"] == 1.0
    assert q.loc["RRT* knn", "ref"] == "RRT* gamma1.1" and np.isclose(q.loc["RRT* knn", "success"], 25 / 30)
    assert (q["p_holm"].dropna() >= q["p"].dropna()).all()
    assert q["p_holm_paired"].notna().sum() == 3 and q.loc["IRRT* uniform", "p_holm_paired"] < 1e-6
    thieu = pd.DataFrame(runs).query("not (planner == 'RRT* knn' and run == 0)")      # thiếu một seed: không ghép cặp được
    u = A.planned_tests(thieu, pd.DataFrame(events), problems).set_index("planner")
    assert np.isnan(u.loc["RRT* knn", "p_paired"]) and u["p_holm_paired"].isna().all()       # không để lọt p chưa hiệu chỉnh
    assert u["p_holm"].notna().sum() == 3
    A.write_rows(t, tmp_path / "rows.tex")
    A.plot_gap(t, tmp_path / "gap")
    for by in ("it", "t"):
        A.plot_convergence(pd.DataFrame(events), pd.DataFrame(runs), tmp_path / f"conv_{by}", by)
        assert (tmp_path / f"conv_{by}.pdf").stat().st_size > 0
    rows = (tmp_path / "rows.tex").read_text(encoding="utf-8")
    assert len(rows.splitlines()) == 1 + len(level) and "nan" not in rows
    ref_row = next(x for x in rows.splitlines() if x.startswith("IRRT* direct"))
    assert "(" not in ref_row and "textbf" not in ref_row            # mốc không có p và không in đậm
    assert (tmp_path / "gap.pdf").stat().st_size > 0
