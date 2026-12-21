"""Định nghĩa một bài toán lập kế hoạch đường đi.

Gói phụ trách: Gói A – nền tảng, tích hợp
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..geometry.world import BoxWorld


@dataclass
class Problem:
    """Input của bài toán (mục 6.1 của kế hoạch).

    world : C = [bounds_lo, bounds_hi] và C_obs = hợp các hộp (phần trong mở)
    start, goal : trạng thái đầu và đích (goal là MỘT điểm để c* nhất quán)
    c_star : chi phí tối ưu tham chiếu nếu biết (visibility graph hoặc giải tích)
    """
    name: str
    world: BoxWorld
    start: np.ndarray
    goal: np.ndarray
    c_star: float | None = None
    meta: dict = field(default_factory=dict)

    @property
    def d(self) -> int:
        return self.world.d

    @property
    def c_min(self) -> float:
        """Khoảng cách thẳng start-goal: cận dưới hiển nhiên của c*."""
        return float(np.linalg.norm(self.goal - self.start))

    def fresh(self) -> "Problem":
        """Bản sao với bộ đếm mới (mỗi lần chạy phải dùng world riêng)."""
        return Problem(self.name, self.world.copy(), self.start.copy(), self.goal.copy(),
                       self.c_star, dict(self.meta))

    def path_cost(self, path: np.ndarray) -> float:
        if path is None or len(path) < 2:
            return float("inf")
        return float(np.linalg.norm(np.diff(path, axis=0), axis=1).sum())

    def path_valid(self, path: np.ndarray) -> bool:
        """Kiểm tra lại toàn bộ đường đi (không tăng bộ đếm) - dùng trong test và khi kết thúc mỗi lần chạy."""
        if path is None or len(path) < 2:
            return False
        if not np.allclose(path[0], self.start) or not np.allclose(path[-1], self.goal):
            return False
        if not self.world._points_free(path).all():
            return False
        return not self.world._segments_hit(path[:-1], path[1:]).any()
