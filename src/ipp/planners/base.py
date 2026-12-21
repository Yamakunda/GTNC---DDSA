"""Giao diện chung cho mọi planner (tự cài và OMPL).

Gói phụ trách: Gói A – nền tảng, tích hợp

Mọi planner trả về PlanResult gồm danh sách Event. Một Event được ghi khi chi phí tốt nhất
giảm (để vẽ đường cost-time chính xác) và định kỳ mỗi `record_every` giây.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict

import numpy as np


@dataclass
class Event:
    t: float               # giây kể từ lúc bắt đầu
    it: int                # số vòng lặp
    n_nodes: int           # số đỉnh trong cây (-1 nếu không biết, vd OMPL)
    cost: float            # c_best hiện tại (inf nếu chưa có lời giải)
    state_checks: int
    edge_checks: int

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass
class PlanResult:
    planner: str
    problem: str
    seed: int
    events: list = field(default_factory=list)
    path: np.ndarray | None = None
    time_first: float = float("inf")    # thời gian tới lời giải đầu tiên
    cost_first: float = float("inf")
    cost_final: float = float("inf")
    iterations: int = 0
    n_nodes: int = 0
    state_checks: int = 0
    edge_checks: int = 0
    wall_time: float = 0.0
    path_valid: bool | None = None
    extra: dict = field(default_factory=dict)

    @property
    def solved(self) -> bool:
        return np.isfinite(self.cost_final)

    def summary(self) -> dict:
        d = {k: v for k, v in asdict(self).items() if k not in ("events", "path", "extra")}
        d.update({f"x_{k}": v for k, v in self.extra.items() if np.isscalar(v)})
        return d


class Planner:
    name = "base"

    def solve(self, problem, time_budget: float, seed: int, max_iters: int | None = None,
              record_every: float = 0.05) -> PlanResult:
        raise NotImplementedError


def steer(x_from: np.ndarray, x_to: np.ndarray, eta: float) -> np.ndarray:
    """Đi từ x_from về phía x_to tối đa một bước eta."""
    v = x_to - x_from
    dist = float(np.linalg.norm(v))
    if dist <= eta:
        return x_to.copy()
    return x_from + v * (eta / dist)
