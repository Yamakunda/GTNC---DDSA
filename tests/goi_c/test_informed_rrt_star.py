"""Informed RRT*: bất biến I1-I4, pha trước lời giải, tập informed, tỉa cây, bán kính, trường hợp biên, cấu hình ablation."""
from pathlib import Path

import numpy as np
import pytest
import yaml

from ipp.geometry.world import BoxWorld
from ipp.planners import InformedRRTStar, RRTStar, make_planner
from ipp.problems import Problem, clutter_2d, single_box_nd
from ipp.sampling import phs_volume, unit_ball_volume

CONFIGS = Path(__file__).resolve().parents[2] / "configs"


def free_problem(start, goal):
    d = len(start)
    s, g = np.array(start, float), np.array(goal, float)
    return Problem("free", BoxWorld(np.zeros(d), np.ones(d)), s, g, float(np.linalg.norm(g - s)))


@pytest.mark.parametrize("kw", [{}, {"sampler": "rejection"}, {"sampler": "uniform"}, {"prune": False},
                                {"prune_rule": "cost"}, {"rewire": "informed"},
                                {"rewire": "informed", "neighbors": "knn"}], ids=str)
def test_invariants_and_valid_path(kw):
    prob = clutter_2d(100)
    pl = InformedRRTStar(**kw)
    res = pl.solve(prob.fresh(), time_budget=60, seed=3, max_iters=3000)
    assert pl.check_invariants() == []
    assert res.solved, "phải tìm được lời giải trong 3000 vòng"
    assert res.path_valid
    assert np.isclose(prob.path_cost(res.path), res.cost_final)
    assert res.cost_final >= prob.c_star - 1e-9                    # không thể tốt hơn tối ưu
    costs = [e.cost for e in res.events if np.isfinite(e.cost)]
    assert all(b <= a + 1e-12 for a, b in zip(costs, costs[1:]))  # I4


def test_informed_converges_closer_than_rrt_star_in_4d():
    prob = single_box_nd(4)
    gaps = {}
    for cls in (RRTStar, InformedRRTStar):
        g = []
        for s in range(3):
            r = cls().solve(prob.fresh(), 60, seed=s, max_iters=4000)
            g.append(r.cost_final / prob.c_star - 1)
        gaps[cls.__name__] = np.median(g)
    assert gaps["InformedRRTStar"] < gaps["RRTStar"]


@pytest.mark.parametrize("prob", [clutter_2d(100), single_box_nd(3)], ids=lambda p: p.name)
def test_same_as_rrt_star_until_first_solution(prob):
    """Trước khi có lời giải không được dùng c_best: cùng seed phải ra cùng lời giải đầu, ở cùng vòng lặp."""
    a = RRTStar().solve(prob.fresh(), 60, seed=11, max_iters=2000)
    b = InformedRRTStar().solve(prob.fresh(), 60, seed=11, max_iters=2000)
    first = [next(e for e in r.events if np.isfinite(e.cost)) for r in (a, b)]
    assert first[0].it == first[1].it and a.cost_first == b.cost_first
    assert first[0].edge_checks == first[1].edge_checks


@pytest.mark.parametrize("d", [2, 4])
def test_samples_follow_the_shrinking_informed_set(d):
    seen = []

    class Spy(InformedRRTStar):
        def _sample(self, rng):
            x = super()._sample(rng)
            seen.append((self.c_best, x))
            return x

    prob = single_box_nd(d)
    Spy().solve(prob.fresh(), 60, seed=1, max_iters=2500)
    before = np.array([x for c, x in seen if not np.isfinite(c)])
    after = [(c, x) for c, x in seen if np.isfinite(c)]
    assert len(before) and len(after) and len({c for c, _ in after}) > 1, "c_best phải giảm ít nhất một lần"
    for c, x in after:
        assert np.linalg.norm(x - prob.start) + np.linalg.norm(x - prob.goal) <= c + 1e-9
        assert np.all((x >= 0) & (x <= 1))


def grown_tree(rule):
    """Cây chưa tỉa trên P1, có lời giải; trả về planner và cận dưới f_hat, chi phí của từng đỉnh."""
    pl = InformedRRTStar(prune=False, prune_rule=rule)
    pl.solve(clutter_2d(100).fresh(), 60, seed=5, max_iters=2500)
    return pl, pl._f_hat().copy(), pl.cost[: pl.n] + np.linalg.norm(pl.X[: pl.n] - pl.goal, axis=1)


def test_admissible_pruning_only_removes_useless_vertices():
    pl, f_hat, _ = grown_tree("admissible")
    X, c = pl.X[: pl.n].copy(), pl.c_best
    path = pl.extract_path()
    pl._prune(c)
    left = {tuple(x) for x in pl.X[: pl.n]}
    removed = np.array([tuple(x) not in left for x in X])
    assert removed.any() and np.all(f_hat[removed] > c)              # chỉ bỏ đỉnh ngoài X_PHS
    assert pl.c_best == c and np.array_equal(pl.extract_path(), path)
    assert pl.check_invariants() == []
    leaves = [v for v in range(1, pl.n) if not pl.children[v] and v != pl.goal_idx]
    assert np.all(pl._f_hat()[leaves] <= c + 1e-9)                   # không còn lá nào ngoài X_PHS
    x = np.random.default_rng(0).random((200, 2))                    # kd-tree dựng lại khớp với cây
    assert [pl.nn.nearest(q) for q in x] == [int(np.argmin(((pl.X[: pl.n] - q) ** 2).sum(1))) for q in x]


def test_cost_pruning_can_remove_vertices_of_the_informed_set():
    """Lý do chọn "admissible": tiêu chuẩn theo chi phí hiện tại bỏ cả đỉnh nằm trong X_PHS."""
    pl, f_hat, f_cost = grown_tree("cost")
    c = pl.c_best
    assert ((f_cost > c + 1e-9) & (f_hat <= c)).any()
    n = pl.n
    pl._prune(c)
    assert pl.n == int((f_cost <= c + 1e-9).sum()) < n               # con cháu của đỉnh bị bỏ cũng bị bỏ
    assert pl.c_best == c and pl.check_invariants() == []


def test_informed_radius_matches_formula():
    prob = single_box_nd(3)
    free, inf = InformedRRTStar(), InformedRRTStar(rewire="informed")
    for pl in (free, inf):
        pl.solve(prob.fresh(), 60, seed=2, max_iters=3000)
    d, c = 3, inf.c_best
    vol = min(prob.world.free_volume_estimate(), phs_volume(c, prob.c_min, d))
    assert np.isclose(inf.gamma, 1.1 * (2 * (1 + 1 / d) * vol / unit_ball_volume(d)) ** (1 / d))
    assert inf.gamma < free.gamma == free.gamma_free
    assert inf.n_outside <= int((inf._f_hat() > c + 1e-9).sum())


def test_no_solution_is_reported_as_failure():
    wall = BoxWorld([0, 0], [1, 1], [[0.45, -0.1]], [[0.55, 1.1]])
    prob = Problem("blocked", wall, np.array([0.1, 0.5]), np.array([0.9, 0.5]), np.inf)
    pl = InformedRRTStar()
    res = pl.solve(prob, 60, seed=0, max_iters=800)
    assert not res.solved and res.path is None and res.path_valid is None
    assert res.cost_final == res.time_first == np.inf
    assert pl.informed.attempts == 0 and pl.n_prunes == 0            # chưa có c_best thì không dùng tập informed


@pytest.mark.parametrize("sampler,iters,tol", [("direct", 500, 1e-6), ("rejection", 150, 1e-2)])
def test_converges_to_c_min_in_free_space(sampler, iters, tol):
    """Không vật cản: c* = c_min nên PHS co về đoạn thẳng nằm chéo; planner vẫn phải chạy và dừng đúng số vòng."""
    prob = free_problem([0.1, 0.1], [0.9, 0.8])
    pl = InformedRRTStar(sampler=sampler)
    res = pl.solve(prob, 60, seed=0, max_iters=iters)
    assert res.iterations == iters and res.path_valid
    assert -1e-12 <= res.cost_final - prob.c_min < tol
    assert pl.check_invariants() == []


def test_start_equals_goal():
    prob = free_problem([0.5, 0.5], [0.5, 0.5])
    res = InformedRRTStar().solve(prob, 60, seed=0, max_iters=100)
    assert res.solved and res.cost_final == 0.0 and res.path_valid
    assert np.isfinite(res.events[0].cost) and res.summary()["n_nodes"] == 1


@pytest.mark.parametrize("kw", [{}, {"sampler": "rejection"}])
def test_deterministic_given_seed(kw):
    prob = single_box_nd(3)
    a, b = (InformedRRTStar(**kw).solve(prob.fresh(), 60, seed=7, max_iters=1500) for _ in range(2))
    assert a.cost_final == b.cost_final and a.n_nodes == b.n_nodes and np.array_equal(a.path, b.path)


@pytest.mark.parametrize("name", ["ablation", "ablation_iters"])
def test_ablation_variants_change_one_component(name):
    """Mỗi biến thể Informed RRT* chỉ khác bản mặc định đúng một thành phần."""
    cfg = yaml.safe_load((CONFIGS / f"{name}.yaml").read_text(encoding="utf-8"))
    specs = {p["name"]: p for p in cfg["planners"]}
    assert len(specs) == len(cfg["planners"])
    ref = vars(InformedRRTStar())
    n_diff = {k: sum(vars(make_planner(p))[a] != v for a, v in ref.items())
              for k, p in specs.items() if p["cls"] == "informed_rrt_star"}
    assert n_diff.pop("IRRT* direct") == 0
    assert set(n_diff.values()) == {1}
    assert any(p["cls"] == "rrt_star" and set(p) <= {"name", "cls", "gamma_factor"} and p.get("gamma_factor", 1.1) == 1.1
               for p in specs.values()), "phải có RRT* gốc làm mốc"


@pytest.mark.parametrize("kw", [{"prune_rule": "x"}, {"rewire": "x"}])
def test_unknown_option_is_rejected(kw):
    with pytest.raises(ValueError):
        InformedRRTStar(**kw)
