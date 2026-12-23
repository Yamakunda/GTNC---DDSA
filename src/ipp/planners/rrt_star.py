"""RRT* (Karaman & Frazzoli, IJRR 2011) - tự cài.

Mã giả (mỗi vòng lặp):
  x_rand  <- Sample()                       (goal bias khi chưa có lời giải)
  x_near  <- Nearest(T, x_rand)
  x_new   <- Steer(x_near, x_rand, eta)
  nếu x_new không hợp lệ: bỏ qua
  X_near  <- Near(T, x_new, r_n)  với r_n = min(gamma (log n / n)^(1/d), eta)   [hoặc k_n láng giềng]
  ChooseParent: trong X_near chọn x_min có cost(x) + ||x - x_new|| nhỏ nhất mà cạnh hợp lệ
                (sắp xếp theo chi phí, kiểm tra va chạm theo thứ tự -> ít lần kiểm tra nhất)
  thêm x_new vào cây với cha x_min
  Rewire: với mỗi x trong X_near, nếu cost(x_new) + ||x_new - x|| < cost(x) và cạnh hợp lệ
          thì đổi cha của x thành x_new và lan truyền độ giảm chi phí xuống cây con của x.

Bất biến (kiểm tra bằng check_invariants, dùng trong unit test):
  I1  T là cây gốc x_start (mỗi đỉnh khác gốc có đúng một cha, không có chu trình)
  I2  cost(v) = cost(parent(v)) + ||parent(v) - v|| với mọi v
  I3  mọi cạnh trong cây không va chạm
  I4  c_best không tăng theo thời gian

Mỗi vòng kiểm tra tối đa |X_near| cạnh. ChooseParent chỉ thử những x có cost(x) + ||x - x_new|| <= cost(x_new), tức
cost(x) <= cost(x_new); Rewire chỉ thử những x có cost(x) > cost(x_new). Hai tập rời nhau, không cạnh nào thử hai lần.
"""
from __future__ import annotations

import math
import time

import numpy as np

from ..sampling.informed import unit_ball_volume
from ..spatial import make_nn
from .base import Event, Planner, PlanResult, steer


class RRTStar(Planner):
    name = "RRT*"

    def __init__(self, eta: float | None = None, eta_frac: float = 0.2, gamma_factor: float = 1.1,
                 neighbors: str = "rdisc", exponent: str = "d", goal_bias: float = 0.05,
                 nn: str = "kdtree", profile: bool = False, label: str | None = None,
                 choose_parent: bool = True, rewiring: bool = True):
        """
        eta           : bước steer tối đa; mặc định eta_frac * đường chéo miền (giống OMPL: 0.2)
        gamma_factor  : gamma = gamma_factor * gamma*  (gamma* theo Karaman & Frazzoli); <1 có thể mất AO
        neighbors     : "rdisc" (bán kính r_n) hoặc "knn" (k_n = k_RRT* log n)
        exponent      : "d" -> (log n / n)^(1/d) như bài gốc; "d+1" -> (log n / n)^(1/(d+1)) theo Solovey et al. 2020
        nn            : "kdtree" hoặc "brute" (dùng cho thí nghiệm log-log)
        profile       : đo thời gian từng phần (sampling / nearest-neighbour / collision / phần còn lại);
                        nearest-neighbour gồm truy vấn và thêm điểm vào kd-tree
        choose_parent : False -> luôn nối với đỉnh gần nhất như RRT
        rewiring      : False -> không đổi cha. Tắt cả hai thì thuật toán là RRT (dùng để đo từng bước giúp bao nhiêu)
        """
        self.eta_param = eta
        self.eta_frac = eta_frac
        self.gamma_factor = gamma_factor
        self.neighbors = neighbors
        self.exponent = exponent
        self.goal_bias = goal_bias
        self.nn_kind = nn
        self.profile = profile
        self.choose_parent = choose_parent
        self.rewiring = rewiring
        if label:
            self.name = label

    def _setup(self, problem) -> None:
        W = problem.world
        d = problem.d
        self.problem = problem
        self.W = W
        self.d = d
        self.start = problem.start.astype(float)
        self.goal = problem.goal.astype(float)
        self.eta = self.eta_param if self.eta_param else self.eta_frac * W.extent
        mu = W.free_volume_estimate()
        self.gamma_star = (2 * (1 + 1 / d)) ** (1 / d) * (mu / unit_ball_volume(d)) ** (1 / d)
        self.gamma = self.gamma_factor * self.gamma_star
        self.k_rrt = math.e * (1 + 1 / d) * self.gamma_factor
        self.expo = d if self.exponent == "d" else d + 1
        cap = 1024
        self.X = np.empty((cap, d))
        self.parent = np.full(cap, -1, dtype=np.int64)
        self.cost = np.full(cap, np.inf)
        self.children: list[list[int]] = []
        self.n = 0
        self.nn = make_nn(self.nn_kind, d)
        self.goal_idx = -1
        self.cost_history: list[float] = []
        self.t_insert = 0.0                  # thời gian thêm điểm vào cấu trúc láng giềng
        self._add_node(self.start, -1, 0.0)

    def _add_node(self, x, parent: int, c: float) -> int:
        if self.n == self.X.shape[0]:
            cap = 2 * self.n
            self.X = np.vstack([self.X, np.empty((self.n, self.d))])
            self.parent = np.concatenate([self.parent, np.full(self.n, -1, dtype=np.int64)])
            self.cost = np.concatenate([self.cost, np.full(self.n, np.inf)])
            assert self.X.shape[0] == cap
        i = self.n
        self.X[i] = x
        self.parent[i] = parent
        self.cost[i] = c
        self.children.append([])
        if parent >= 0:
            self.children[parent].append(i)
        self.n += 1
        t = time.perf_counter()
        j = self.nn.add(x)
        self.t_insert += time.perf_counter() - t
        assert j == i
        return i

    def _reparent(self, i: int, new_parent: int, new_cost: float) -> None:
        old = int(self.parent[i])
        self.children[old].remove(i)
        self.children[new_parent].append(i)
        self.parent[i] = new_parent
        delta = new_cost - self.cost[i]
        stack = [i]                          # lan truyền xuống cây con: worst-case O(n)
        while stack:
            u = stack.pop()
            self.cost[u] += delta
            stack.extend(self.children[u])

    @property
    def c_best(self) -> float:
        return float(self.cost[self.goal_idx]) if self.goal_idx >= 0 else np.inf

    def _sample(self, rng: np.random.Generator) -> np.ndarray:
        if self.goal_idx < 0 and rng.random() < self.goal_bias:
            return self.goal.copy()
        return rng.uniform(self.W.bounds_lo, self.W.bounds_hi)

    def _on_improve(self, c_best: float) -> None:
        """Hook cho lớp con (Informed RRT* dùng để tỉa cây)."""

    def _near(self, x_new: np.ndarray) -> np.ndarray:
        n = self.n + 1
        if self.neighbors == "knn":
            k = int(math.ceil(self.k_rrt * math.log(n)))
            return self.nn.knn(x_new, k)
        r = min(self.gamma * (math.log(n) / n) ** (1 / self.expo), self.eta)
        return self.nn.radius(x_new, r)

    def solve(self, problem, time_budget: float, seed: int, max_iters: int | None = None,
              record_every: float = 0.05, snapshot_every: int = 0) -> PlanResult:
        if np.array_equal(problem.start, problem.goal):      # đường một điểm, chi phí 0
            path = np.array([problem.start, problem.goal], dtype=float)
            return PlanResult(self.name, problem.name, seed, [Event(0.0, 0, 1, 0.0, 0, 0)], path, 0.0, 0.0, 0.0,
                              n_nodes=1, path_valid=problem.path_valid(path))
        rng = np.random.default_rng(seed)
        self._setup(problem)
        W = self.W
        W.timed = self.profile
        W.counters.reset()
        res = PlanResult(self.name, problem.name, seed)
        prof = {"sample": 0.0, "nn": 0.0, "other": 0.0}
        snapshots = []
        pc = time.perf_counter
        t0 = pc()
        last_rec = -np.inf
        best = np.inf
        it = 0
        while True:
            now = pc() - t0
            if now >= time_budget or (max_iters is not None and it >= max_iters):
                break
            it += 1
            ta = pc()
            x_rand = self._sample(rng)
            tb = pc()
            i_near = self.nn.nearest(x_rand)
            tc = pc()
            prof["sample"] += tb - ta
            prof["nn"] += tc - tb
            x_near = self.X[i_near]
            x_new = steer(x_near, x_rand, self.eta)
            if np.linalg.norm(x_new - x_near) < 1e-12:
                continue
            if not W.is_valid(x_new):
                continue
            td = pc()
            near = self._near(x_new)
            prof["nn"] += pc() - td
            if i_near not in near:
                near = np.append(near, i_near)
            dists = np.linalg.norm(self.X[near] - x_new, axis=1)
            through = self.cost[near] + dists
            parent, c_new = -1, np.inf
            # ChooseParent
            for j in (np.argsort(through) if self.choose_parent else np.flatnonzero(near == i_near)):
                if W.segment_valid(self.X[near[j]], x_new):
                    parent, c_new = int(near[j]), float(through[j])
                    break
            if parent < 0:
                continue
            new = self._add_node(x_new, parent, c_new)
            if self.goal_idx < 0 and np.linalg.norm(x_new - self.goal) < 1e-12:
                self.goal_idx = new
            # Rewire
            improve = (c_new + dists) < self.cost[near] - 1e-12 if self.rewiring else np.zeros(len(near), bool)
            for j in np.flatnonzero(improve):
                i = int(near[j])
                if i == parent or i == 0:
                    continue
                if W.segment_valid(x_new, self.X[i]):
                    self._reparent(i, new, c_new + float(dists[j]))
            cb = self.c_best
            now = pc() - t0
            if cb < best - 1e-12:
                if not np.isfinite(best):
                    res.time_first, res.cost_first = now, cb
                best = cb
                self._on_improve(cb)
                self._record(res, now, it, cb)
                last_rec = now
            elif now - last_rec >= record_every:
                self._record(res, now, it, cb)
                last_rec = now
            if snapshot_every and it % snapshot_every == 0:
                snapshots.append((it, self.X[: self.n].copy(), self.parent[: self.n].copy(), cb))
        wall = pc() - t0
        self._record(res, wall, it, self.c_best)
        res.iterations = it
        res.n_nodes = self.n
        res.wall_time = wall
        res.state_checks = W.counters.state_checks
        res.edge_checks = W.counters.edge_checks
        res.cost_final = self.c_best
        res.path = self.extract_path()
        res.path_valid = problem.path_valid(res.path) if res.path is not None else None
        t_nn = prof["nn"] + self.t_insert
        total_prof = prof["sample"] + t_nn + W.counters.cc_time
        res.extra.update({
            "t_sample": prof["sample"], "t_nn": t_nn, "t_cc": W.counters.cc_time,
            "t_other": max(wall - total_prof, 0.0) if self.profile else np.nan,
            "gamma": self.gamma, "eta": self.eta,
        })
        if snapshots:
            res.extra["snapshots"] = snapshots
        return res

    def _record(self, res: PlanResult, t: float, it: int, c: float) -> None:
        self.cost_history.append(c)
        cnt = self.W.counters
        res.events.append(Event(t, it, self.n, c, cnt.state_checks, cnt.edge_checks))

    def extract_path(self) -> np.ndarray | None:
        if self.goal_idx < 0:
            return None
        idx = [self.goal_idx]
        while self.parent[idx[-1]] >= 0:
            idx.append(int(self.parent[idx[-1]]))
        return self.X[idx[::-1]].copy()

    def check_invariants(self, tol: float = 1e-9) -> list[str]:
        """Trả về danh sách vi phạm I1-I4 (rỗng nếu đúng)."""
        errs = []
        n = self.n
        P = self.parent[:n]
        if P[0] != -1:
            errs.append("I1: gốc có cha")
        if np.any(P[1:] < 0) or np.any(P[1:] >= n):
            errs.append("I1: chỉ số cha sai")
        depth = np.full(n, -1)
        depth[0] = 0
        for v in range(1, n):
            path, u, steps = [], v, 0
            while depth[u] < 0 and steps <= n:
                path.append(u)
                u = int(P[u])
                steps += 1
            if steps > n:
                errs.append(f"I1: chu trình tại {v}")
                break
            for k, w in enumerate(reversed(path)):
                depth[w] = depth[u] + k + 1
        nz = np.arange(1, n)
        expect = self.cost[P[nz]] + np.linalg.norm(self.X[nz] - self.X[P[nz]], axis=1)
        if np.any(np.abs(expect - self.cost[nz]) > tol * max(1.0, float(np.max(self.cost[:n])))):
            errs.append("I2: chi phí không nhất quán")
        if n > 1 and self.W._segments_hit(self.X[P[nz]], self.X[nz]).any():
            errs.append("I3: có cạnh va chạm")
        h = np.array(self.cost_history)
        if len(h) > 1 and np.any(np.diff(h[np.isfinite(h)]) > tol):
            errs.append("I4: c_best tăng")
        return errs
