"""Informed RRT* (Gammell, Srinivasa & Barfoot, IROS 2014) - tự cài.

Gói phụ trách: Gói C – Informed RRT*, lý thuyết

Khác RRT* ở hai điểm:
1) Sau khi có lời giải (c_best < inf), lấy mẫu trong tập informed X_PHS thay vì cả miền.
   sampler = "direct" (mặc định), "rejection" hoặc "uniform" (= RRT*, dùng cho ablation).
2) Tỉa cây (pruning) mỗi khi c_best giảm hơn `prune_threshold` (tỉ lệ) so với lần tỉa trước:
   bỏ đỉnh v có cost(v) + ||v - x_goal|| > c_best.
   Vì sao an toàn và không tạo đỉnh mồ côi: với con u của v,
     cost(u) + h(u) = cost(v) + ||v-u|| + ||u-goal|| >= cost(v) + ||v-goal|| = cost(v) + h(v),
   nên nếu v bị tỉa thì mọi con cháu của v cũng bị tỉa. Đỉnh nằm trên đường tốt nhất có
   cost + h <= c_best nên không bao giờ bị tỉa -> c_best giữ nguyên (bất biến I4).
"""
from __future__ import annotations

import numpy as np

from ..sampling.informed import InformedSampler
from .rrt_star import RRTStar


class InformedRRTStar(RRTStar):
    name = "Informed RRT*"

    def __init__(self, sampler: str = "direct", prune: bool = True, prune_threshold: float = 0.01, **kw):
        super().__init__(**kw)
        self.sampler_mode = sampler
        self.prune = prune
        self.prune_threshold = prune_threshold

    def _setup(self, problem) -> None:
        super()._setup(problem)
        self.informed = InformedSampler(self.W, self.start, self.goal, self.sampler_mode)
        self.last_prune_cost = np.inf
        self.pruned_total = 0

    def _sample(self, rng: np.random.Generator) -> np.ndarray:
        if self.goal_idx < 0:
            return super()._sample(rng)
        return self.informed.sample(self.c_best, rng)

    def _on_improve(self, c_best: float) -> None:
        if self.prune and c_best < (1 - self.prune_threshold) * self.last_prune_cost:
            self._prune(c_best)
            self.last_prune_cost = c_best

    def _prune(self, c_best: float) -> None:
        n = self.n
        h = np.linalg.norm(self.X[:n] - self.goal, axis=1)
        keep = self.cost[:n] + h <= c_best + 1e-9
        keep[0] = True
        keep[self.goal_idx] = True
        removed = int((~keep).sum())
        if removed == 0:
            return
        new_index = np.cumsum(keep) - 1
        old_parent = self.parent[:n][keep]
        self.X = self.X[:n][keep].copy()
        self.cost = self.cost[:n][keep].copy()
        self.parent = np.where(old_parent >= 0, new_index[np.maximum(old_parent, 0)], -1).astype(np.int64)
        self.n = int(keep.sum())
        self.goal_idx = int(new_index[self.goal_idx])
        self.children = [[] for _ in range(self.n)]
        for v in range(1, self.n):
            self.children[int(self.parent[v])].append(v)
        self.nn.rebuild(self.X[: self.n])
        self.pruned_total += removed
        # chừa chỗ cho các đỉnh mới
        extra = max(1024, self.n)
        self.X = np.vstack([self.X, np.empty((extra, self.d))])
        self.parent = np.concatenate([self.parent, np.full(extra, -1, dtype=np.int64)])
        self.cost = np.concatenate([self.cost, np.full(extra, np.inf)])

    def solve(self, problem, time_budget: float, seed: int, max_iters: int | None = None,
              record_every: float = 0.05, snapshot_every: int = 0):
        res = super().solve(problem, time_budget, seed, max_iters, record_every, snapshot_every)
        res.extra["pruned"] = self.pruned_total
        if self.informed.attempts:
            res.extra["accept_rate"] = self.informed.accepted / self.informed.attempts
        return res
