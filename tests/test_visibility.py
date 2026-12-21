"""Gói phụ trách: Gói D – thực nghiệm, thống kê - c* tham chiếu phải đúng trên các trường hợp biết trước đáp án."""
import numpy as np

from ipp.geometry import BoxWorld
from ipp.problems import single_box_nd, wall_gap_2d
from ipp.reference import c_star_2d, single_box_c_star


def test_empty_world_is_straight_line():
    w = BoxWorld([0, 0], [1, 1])
    assert np.isclose(c_star_2d(w, [0.1, 0.1], [0.9, 0.6]), np.hypot(0.8, 0.5))


def test_visibility_matches_analytic_single_box():
    p = single_box_nd(2)
    assert np.isclose(c_star_2d(p.world, p.start, p.goal), p.c_star)
    assert np.isclose(p.c_star, single_box_c_star(0.1, 0.9, 0.05, 0.25))


def test_wall_gap_goes_through_gap():
    p = wall_gap_2d(0.02, gap_center=0.8)
    cost, path = c_star_2d(p.world, p.start, p.goal, return_path=True)
    assert np.isfinite(cost)
    assert path[:, 1].max() >= 0.79 - 1e-9                   # đường phải leo lên khe
    assert p.path_valid(path)


def test_infeasible_returns_inf():
    w = BoxWorld([0, 0], [1, 1], [[0.45, -0.1]], [[0.55, 1.1]])   # tường kín
    assert c_star_2d(w, [0.1, 0.5], [0.9, 0.5]) == np.inf
