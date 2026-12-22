"""Informed RRT* (Gammell, Srinivasa & Barfoot, IROS 2014; bản đầy đủ: Gammell, Barfoot & Srinivasa, T-RO 2018) - tự cài.

Trước khi có lời giải: chạy giống hệt RRT* (cùng seed thì ra cùng cây). Khi đã có lời giải (c_best < inf), khác RRT*
ở (1) và (2); (3) là tùy chọn của bài báo, mặc định tắt. Mỗi điểm bật / tắt riêng được để làm ablation:

1) Lấy mẫu trong tập informed X_PHS thay vì cả miền.
   sampler = "direct" (mặc định), "rejection" hoặc "uniform" (= RRT*).
2) Tỉa cây mỗi khi c_best giảm hơn `prune_threshold` (tỉ lệ) so với lần tỉa trước.
   prune_rule = "admissible" (mặc định, Alg. 7 trong T-RO 2018): bỏ đỉnh v khi v VÀ mọi con cháu của v đều nằm ngoài
   X_PHS, tức ||v - x_start|| + ||x_goal - v|| > c_best. Vế trái là cận dưới của mọi đường qua v, nên đỉnh bị bỏ
   không bao giờ cải thiện được lời giải.
   prune_rule = "cost": bỏ v khi cost(v) + ||x_goal - v|| > c_best. Tỉa mạnh hơn, nhưng cost(v) là chi phí HIỆN TẠI
   trong cây, còn giảm được nhờ rewire. Tiêu chuẩn này vì vậy có thể bỏ nhầm đỉnh có ích (T-RO 2018, mục III-C và V-B).
   Cả hai đều giữ đường tốt nhất và mọi tổ tiên của đỉnh được giữ -> không có đỉnh mồ côi, c_best giữ nguyên (I4).
3) Bán kính láng giềng.
   rewire = "free" (mặc định): bán kính của RRT*, tính theo lambda(X_free). Khi X_PHS nhỏ thì lớn hơn mức cần thiết,
   nên vẫn thỏa điều kiện tối ưu tiệm cận.
   rewire = "informed" (T-RO 2018, công thức 22): thay lambda(X_free) bằng min(lambda(X_free), lambda(X_PHS)) và thay
   n bằng số đỉnh nằm trong X_PHS. Mỗi vòng rẻ hơn, nhưng ít rewire hơn nên hội tụ chậm hơn trên các bài toán của nhóm.
"""
from __future__ import annotations

import math

import numpy as np

from ..sampling.informed import InformedSampler, phs_volume, unit_ball_volume
from .base import Event, PlanResult
from .rrt_star import RRTStar


class InformedRRTStar(RRTStar):
    name = "Informed RRT*"

    def __init__(self, sampler: str = "direct", prune: bool = True, prune_threshold: float = 0.01,
                 prune_rule: str = "admissible", rewire: str = "free", **kw):
        super().__init__(**kw)
        if prune_rule not in ("admissible", "cost"):
            raise ValueError(f"không biết prune_rule {prune_rule!r}")
        if rewire not in ("informed", "free"):
            raise ValueError(f"không biết rewire {rewire!r}")
        self.sampler_mode = sampler
        self.prune = prune
        self.prune_threshold = prune_threshold
        self.prune_rule = prune_rule
        self.rewire = rewire

    def _setup(self, problem) -> None:
        super()._setup(problem)
        self.informed = InformedSampler(self.W, self.start, self.goal, self.sampler_mode)
        self.gamma_free = self.gamma
        self.n_outside = 0              # số đỉnh ngoài X_PHS, tính lại mỗi khi c_best giảm
        self.last_prune_cost = np.inf
        self.pruned_total = 0
        self.n_prunes = 0

    def _sample(self, rng: np.random.Generator) -> np.ndarray:
        if self.goal_idx < 0:
            return super()._sample(rng)
        return self.informed.sample(self.c_best, rng)

    def _f_hat(self) -> np.ndarray:
        """||v - x_start|| + ||x_goal - v|| của mọi đỉnh: cận dưới độ dài mọi đường từ start tới goal qua v."""
        X = self.X[: self.n]
        return np.linalg.norm(X - self.start, axis=1) + np.linalg.norm(X - self.goal, axis=1)

    def _on_improve(self, c_best: float) -> None:
        if self.prune and c_best < (1 - self.prune_threshold) * self.last_prune_cost:
            self._prune(c_best)
            self.last_prune_cost = c_best
        if self.rewire == "informed":
            vol = phs_volume(c_best, self.informed.phs.c_min, self.d)
            gamma_phs = self.gamma_factor * (2 * (1 + 1 / self.d) * vol / unit_ball_volume(self.d)) ** (1 / self.d)
            self.gamma = min(self.gamma_free, gamma_phs)
            self.n_outside = int((self._f_hat() > c_best + 1e-9).sum())

    def _near(self, x_new: np.ndarray) -> np.ndarray:
        if self.goal_idx < 0 or self.rewire == "free":
            return super()._near(x_new)
        n = self.n + 1 - self.n_outside
        if self.neighbors == "knn":
            return self.nn.knn(x_new, int(math.ceil(self.k_rrt * math.log(n))))
        return self.nn.radius(x_new, min(self.gamma * (math.log(n) / n) ** (1 / self.expo), self.eta))

    def _prune(self, c_best: float) -> None:
        n = self.n
        if self.prune_rule == "cost":
            f = self.cost[:n] + np.linalg.norm(self.X[:n] - self.goal, axis=1)
        else:
            f = self._f_hat()
        keep = f <= c_best + 1e-9
        keep[0] = True
        keep[self.goal_idx] = True
        front = np.flatnonzero(keep)
        while front.size:                       # giữ mọi tổ tiên của đỉnh được giữ
            par = self.parent[front]
            par = par[par >= 0]
            front = np.unique(par[~keep[par]])
            keep[front] = True
        self.n_prunes += 1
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
        extra = max(1024, self.n)
        self.X = np.vstack([self.X, np.empty((extra, self.d))])
        self.parent = np.concatenate([self.parent, np.full(extra, -1, dtype=np.int64)])
        self.cost = np.concatenate([self.cost, np.full(extra, np.inf)])

    def solve(self, problem, time_budget: float, seed: int, max_iters: int | None = None,
              record_every: float = 0.05, snapshot_every: int = 0):
        if np.array_equal(problem.start, problem.goal):     # start trùng goal: đường một điểm, chi phí 0
            path = np.array([problem.start, problem.goal], dtype=float)
            return PlanResult(self.name, problem.name, seed, [Event(0.0, 0, 1, 0.0, 0, 0)], path, 0.0, 0.0, 0.0,
                              n_nodes=1, path_valid=problem.path_valid(path))
        res = super().solve(problem, time_budget, seed, max_iters, record_every, snapshot_every)
        res.extra.update({"pruned": self.pruned_total, "n_prunes": self.n_prunes, "gamma": self.gamma})
        if self.informed.attempts:
            res.extra["accept_rate"] = self.informed.accepted / self.informed.attempts
        return res
