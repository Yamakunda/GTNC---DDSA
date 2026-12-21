"""Gói phụ trách: Gói B (RRT*) và Gói C (Informed RRT*) - bất biến I1-I4 và tính đúng."""
import numpy as np
import pytest

from ipp.planners import InformedRRTStar, RRTStar
from ipp.problems import clutter_2d, single_box_nd


@pytest.mark.parametrize("cls,kw", [(RRTStar, {}), (RRTStar, {"neighbors": "knn"}), (RRTStar, {"nn": "brute"}),
                                    (InformedRRTStar, {}), (InformedRRTStar, {"sampler": "rejection"}),
                                    (InformedRRTStar, {"prune": False})])
def test_invariants_and_valid_path(cls, kw):
    prob = clutter_2d(100)
    pl = cls(**kw)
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
