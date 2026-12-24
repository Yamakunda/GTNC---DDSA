"""Bất biến I1-I4, đường đi hợp lệ, tái lập theo seed."""
import numpy as np
import pytest

from ipp.planners import RRTStar
from ipp.problems import clutter_2d, single_box_nd
from ipp.spatial import KDTree


@pytest.mark.parametrize("kw", [{}, {"neighbors": "knn"}, {"nn": "brute"}])
def test_invariants_and_valid_path(kw):
    prob = clutter_2d(100)
    pl = RRTStar(**kw)
    res = pl.solve(prob.fresh(), time_budget=60, seed=3, max_iters=3000)
    assert pl.check_invariants() == []
    assert res.solved, "phải tìm được lời giải trong 3000 vòng"
    assert res.path_valid
    assert np.isclose(prob.path_cost(res.path), res.cost_final)
    assert res.cost_final >= prob.c_star - 1e-9                    # không thể tốt hơn tối ưu
    costs = [e.cost for e in res.events if np.isfinite(e.cost)]
    assert all(b <= a + 1e-12 for a, b in zip(costs, costs[1:]))  # I4


def test_deterministic_given_seed():
    prob = single_box_nd(3)
    a = RRTStar().solve(prob.fresh(), 60, seed=7, max_iters=1500)
    b = RRTStar().solve(prob.fresh(), 60, seed=7, max_iters=1500)
    assert a.cost_final == b.cost_final and a.n_nodes == b.n_nodes


@pytest.mark.parametrize("prob", [clutter_2d(100), single_box_nd(4)], ids=lambda p: p.name)
@pytest.mark.parametrize("leaf", [4, 16, 64])
def test_tree_does_not_depend_on_nn_structure(prob, leaf, monkeypatch):
    """Kd-tree (mọi cỡ lá) và brute force phải cho cùng một cây: cấu trúc dữ liệu chỉ đổi thời gian."""
    ref = RRTStar(nn="brute")
    ref.solve(prob.fresh(), 1e9, seed=1, max_iters=2000)
    monkeypatch.setattr("ipp.planners.rrt_star.make_nn", lambda kind, d: KDTree(d, leaf_size=leaf))
    pl = RRTStar()
    pl.solve(prob.fresh(), 1e9, seed=1, max_iters=2000)
    assert pl.n == ref.n
    assert np.array_equal(pl.parent[: pl.n], ref.parent[: ref.n])
    assert np.allclose(pl.cost[: pl.n], ref.cost[: ref.n], rtol=0, atol=1e-9)


def test_each_edge_checked_at_most_once_per_iteration():
    """ChooseParent và Rewire kiểm tra hai tập láng giềng rời nhau -> tối đa |X_near| cạnh mỗi vòng, không phải 2|X_near|."""
    prob = clutter_2d(100).fresh()
    pl = RRTStar()
    W, seen, near_size = prob.world, [], []
    orig_seg, orig_valid, orig_near = W.segment_valid, W.is_valid, pl._near

    def is_valid(x):
        seen.append([])                                             # vòng mới
        return orig_valid(x)

    def segment_valid(a, b):
        seen[-1].append(frozenset((tuple(a), tuple(b))))
        return orig_seg(a, b)

    def near(x):
        out = orig_near(x)
        near_size.append((len(seen) - 1, len(out) + 1))             # +1: đỉnh gần nhất có thể nằm ngoài bán kính
        return out

    W.is_valid, W.segment_valid, pl._near = is_valid, segment_valid, near
    pl.solve(prob, 1e9, seed=2, max_iters=3000)
    assert sum(map(len, seen)) == W.counters.edge_checks > 0
    assert all(len(set(s)) == len(s) for s in seen)
    assert all(len(seen[i]) <= k for i, k in near_size)


@pytest.mark.parametrize("kw", [{"rewiring": False}, {"choose_parent": False}, {"choose_parent": False, "rewiring": False}])
def test_variants_keep_invariants(kw):
    prob = clutter_2d(100)
    pl = RRTStar(**kw)
    res = pl.solve(prob.fresh(), 1e9, seed=3, max_iters=3000)
    assert pl.check_invariants() == []
    assert res.solved and res.path_valid
    if not pl.rewiring:                                             # không đổi cha thì chi phí của goal đứng yên
        assert res.cost_final == res.cost_first


def test_start_equals_goal():
    prob = single_box_nd(2).fresh()
    prob.goal = prob.start.copy()
    res = RRTStar().solve(prob, 1.0, seed=0, max_iters=100)
    assert res.solved and res.cost_final == 0.0 and res.path_valid


def test_radius_follows_formula():
    """r_n = min(gamma (log n / n)^(1/d), eta) với n = số đỉnh kể cả x_new, và gamma > gamma*."""
    pl = RRTStar()
    pl.solve(single_box_nd(2).fresh(), 1e9, seed=0, max_iters=2000)
    assert pl.gamma > pl.gamma_star
    r_seen = []
    pl.nn.radius = lambda x, r: r_seen.append(r) or np.zeros(0, dtype=np.int64)
    pl._near(pl.goal)
    n = pl.n + 1
    assert np.isclose(r_seen[0], min(pl.gamma * np.sqrt(np.log(n) / n), pl.eta))
