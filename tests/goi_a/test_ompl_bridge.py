"""Gói phụ trách: Gói A – nền tảng, tích hợp - OMPL chạy được qua bridge và dùng chung collision checker."""
import numpy as np
import pytest

ompl = pytest.importorskip("ompl")

from ipp.planners.ompl_bridge import OMPLPlanner  # noqa: E402
from ipp.problems import single_box_nd  # noqa: E402


@pytest.mark.parametrize("name", ["RRTConnect", "InformedRRTstar", "BITstar"])
def test_ompl_solves_and_counts(name):
    prob = single_box_nd(2)
    res = OMPLPlanner(name).solve(prob.fresh(), 1.0, seed=1)
    assert res.solved and res.path_valid
    assert res.cost_final >= prob.c_star - 1e-9
    assert res.edge_checks > 0                       # đi qua MotionValidator của nhóm
    if name != "RRTConnect":
        assert res.cost_final < 1.05 * prob.c_star
