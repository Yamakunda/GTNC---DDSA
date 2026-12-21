"""Bộ sinh 3 lớp bài toán P1-P3 (có seed cố định).

Gói phụ trách: Gói A – nền tảng, tích hợp

P1 clutter_2d   : 2D, nhiều hộp ngẫu nhiên -> nhiều lớp đồng luân. c* = visibility graph.
P2 wall_gap_2d  : 2D, tường có khe rộng w (w giảm dần -> hành lang hẹp). c* = visibility graph.
   bugtrap_2d   : biến thể bẫy chữ U của P2.
P3 single_box_nd: R^d (d = 2, 3, 4, ...), một hộp chắn giữa start và goal. c* giải tích.

Lưu ý: hộp chạm biên miền phải KÉO DÀI RA NGOÀI miền, vì điểm trên biên hộp được coi là tự do;
nếu hộp chỉ chạm đúng biên miền thì planner có thể "lách" dọc biên.
"""
from __future__ import annotations

import numpy as np

from ..geometry.world import BoxWorld
from ..reference.visibility import c_star_2d, single_box_c_star
from .problem import Problem

_OUT = 0.1   # phần kéo dài ra ngoài miền


def clutter_2d(seed: int = 0, n_obs: int = 50, min_half: float = 0.015, max_half: float = 0.06,
               margin: float = 0.03, max_tries: int = 50) -> Problem:
    """P1: n_obs hộp ngẫu nhiên trong [0,1]^2, start (0.05,0.05), goal (0.95,0.95)."""
    rng = np.random.default_rng(seed)
    start = np.array([0.05, 0.05])
    goal = np.array([0.95, 0.95])
    for _ in range(max_tries):
        lo_list, hi_list = [], []
        while len(lo_list) < n_obs:
            c = rng.uniform(0.0, 1.0, size=2)
            h = rng.uniform(min_half, max_half, size=2)
            lo, hi = c - h, c + h
            # không phủ lên start/goal (chừa lề margin)
            if all(np.any(p < lo - margin) or np.any(p > hi + margin) for p in (start, goal)):
                lo_list.append(lo)
                hi_list.append(hi)
        world = BoxWorld([0, 0], [1, 1], np.array(lo_list), np.array(hi_list))
        c_star = c_star_2d(world, start, goal)
        if np.isfinite(c_star):
            return Problem(f"P1_clutter_s{seed}", world, start, goal, c_star,
                           {"kind": "clutter2d", "seed": seed, "n_obs": n_obs})
    raise RuntimeError("không sinh được bài toán khả thi, thử seed khác")


def wall_gap_2d(w: float = 0.02, gap_center: float = 0.8, thickness: float = 0.05) -> Problem:
    """P2: tường dọc tại x = 0.5 với khe rộng w quanh y = gap_center; start/goal ở phía dưới hai bên."""
    x0, x1 = 0.5 - thickness / 2, 0.5 + thickness / 2
    box_lo = [[x0, -_OUT], [x0, gap_center + w / 2]]
    box_hi = [[x1, gap_center - w / 2], [x1, 1 + _OUT]]
    world = BoxWorld([0, 0], [1, 1], box_lo, box_hi)
    start = np.array([0.1, 0.2])
    goal = np.array([0.9, 0.2])
    return Problem(f"P2_wallgap_w{w:g}", world, start, goal, c_star_2d(world, start, goal),
                   {"kind": "wallgap2d", "w": w})


def bugtrap_2d() -> Problem:
    """Biến thể P2: start nằm trong bẫy chữ U mở về phía ngược với goal."""
    box_lo = [[0.20, 0.60], [0.20, 0.35], [0.40, 0.35]]
    box_hi = [[0.45, 0.65], [0.45, 0.40], [0.45, 0.65]]
    world = BoxWorld([0, 0], [1, 1], box_lo, box_hi)
    start = np.array([0.33, 0.5])
    goal = np.array([0.9, 0.5])
    return Problem("P2_bugtrap", world, start, goal, c_star_2d(world, start, goal), {"kind": "bugtrap2d"})


def single_box_nd(d: int = 2, half_depth: float = 0.05, half_width: float = 0.25,
                  start_x: float = 0.1, goal_x: float = 0.9) -> Problem:
    """P3: miền [0,1]^d, hộp [0.5±a] x [0.5±h]^(d-1), start/goal trên trục x0 tại 0.5 các tọa độ còn lại."""
    c = 0.5
    lo = np.full(d, c - half_width)
    hi = np.full(d, c + half_width)
    lo[0], hi[0] = c - half_depth, c + half_depth
    world = BoxWorld(np.zeros(d), np.ones(d), lo[None, :], hi[None, :])
    start = np.full(d, c)
    goal = np.full(d, c)
    start[0], goal[0] = start_x, goal_x
    c_star = single_box_c_star(start_x, goal_x, half_depth, half_width, c)
    return Problem(f"P3_box_d{d}", world, start, goal, c_star, {"kind": "singlebox", "d": d})


def make_problem(spec: dict) -> Problem:
    """Tạo bài toán từ một dict trong file config YAML."""
    spec = dict(spec)
    kind = spec.pop("kind")
    if kind == "clutter2d":
        return clutter_2d(**spec)
    if kind == "wallgap2d":
        return wall_gap_2d(**spec)
    if kind == "bugtrap2d":
        return bugtrap_2d(**spec)
    if kind == "singlebox":
        return single_box_nd(**spec)
    raise ValueError(f"không biết loại bài toán {kind}")
