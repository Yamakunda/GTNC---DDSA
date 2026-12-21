"""Bọc planner của OMPL 2.x (pip install ompl) để chạy chung bài toán, chung collision checker.

Gói phụ trách: Gói A – nền tảng, tích hợp

- StateValidityChecker và MotionValidator đều gọi BoxWorld của nhóm -> OMPL và planner tự cài
  dùng CHUNG một hàm kiểm tra va chạm (slab test chính xác) và chung bộ đếm.
- OMPL không trả về từng lần cải thiện chi phí qua Python, nên ta gọi solve() nhiều lần với
  bước `step` giây; planner OMPL giữ cây giữa các lần gọi, nên đây vẫn là một lần chạy liên tục.
  Đường cost-time của OMPL vì vậy có độ phân giải `step` giây.
- Planner đã chạy thử với bản pip ompl 2.0.3: RRTConnect, RRTstar, InformedRRTstar, SORRTstar, BITstar.
  AIT*/EIT* chưa có trong Python bindings bản pip. AORRTC có trong bindings nhưng bị treo
  (solve không trả về) khi dùng MotionValidator viết bằng Python, nên bị chặn ở đây.
"""
from __future__ import annotations

import time

import numpy as np

from .base import Event, Planner, PlanResult

_NON_OPTIMIZING = {"RRTConnect", "RRT", "KPIECE1", "BKPIECE1", "LBKPIECE1"}
_SEEDED = False
_BROKEN = {"AORRTC"}


class OMPLPlanner(Planner):
    def __init__(self, planner: str = "RRTConnect", step: float = 0.05, range_frac: float | None = 0.2,
                 label: str | None = None, **params):
        if planner in _BROKEN:
            raise ValueError(f"{planner} bị treo qua Python bindings (ompl 2.0.3) - xem docstring")
        self.planner_name = planner
        self.step = step
        self.range_frac = range_frac
        self.params = params                  # vd {"setRewireFactor": 1.1}
        self.name = label or f"{planner} (OMPL)"

    def solve(self, problem, time_budget: float, seed: int, max_iters: int | None = None,
              record_every: float = 0.05, snapshot_every: int = 0) -> PlanResult:
        from ompl import base as ob, geometric as og, util as ou

        global _SEEDED
        ou.setLogLevel(ou.LOG_ERROR)
        if not _SEEDED:
            # OMPL chỉ cho đặt seed MỘT lần mỗi tiến trình (trước khi tạo RNG). Vì vậy kết quả OMPL
            # chỉ tái lập được theo tiến trình, không theo từng lần chạy -> ghi rõ trong báo cáo.
            ou.RNG.setSeed(int(seed) % (2 ** 31 - 1) + 1)
            _SEEDED = True
        W = problem.world
        W.counters.reset()
        d = problem.d
        space = ob.RealVectorStateSpace(d)
        bounds = ob.RealVectorBounds(d)
        for j in range(d):
            bounds.setLow(j, float(W.bounds_lo[j]))
            bounds.setHigh(j, float(W.bounds_hi[j]))
        space.setBounds(bounds)
        ss = og.SimpleSetup(space)
        si = ss.getSpaceInformation()

        def to_np(s):
            return np.array([s[j] for j in range(d)])

        ss.setStateValidityChecker(lambda s: W.is_valid(to_np(s)))

        class _MV(ob.MotionValidator):
            def checkMotion(self, s1, s2, *args):
                return W.segment_valid(to_np(s1), to_np(s2))

        mv = _MV(si)
        si.setMotionValidator(mv)
        st = space.allocState()
        gl = space.allocState()
        for j in range(d):
            st[j] = float(problem.start[j])
            gl[j] = float(problem.goal[j])
        ss.setStartAndGoalStates(st, gl)
        ss.setOptimizationObjective(ob.PathLengthOptimizationObjective(si))
        planner = getattr(og, self.planner_name)(si)
        if self.range_frac and hasattr(planner, "setRange"):
            planner.setRange(self.range_frac * W.extent)
        for k, v in self.params.items():
            getattr(planner, k)(v)
        ss.setPlanner(planner)
        ss.setup()

        res = PlanResult(self.name, problem.name, seed)
        best = np.inf
        t0 = time.perf_counter()
        steps = 0
        while True:
            now = time.perf_counter() - t0
            remaining = time_budget - now
            if remaining <= 1e-3:
                break
            # bước nhỏ cho tới khi có lời giải đầu (để đo time_first chính xác), sau đó bước `step`
            dt = self.step if np.isfinite(best) else min(self.step, 0.005)
            ss.solve(min(dt, remaining))
            steps += 1
            now = time.perf_counter() - t0
            cost = ss.getSolutionPath().length() if ss.haveExactSolutionPath() else np.inf
            if cost < best - 1e-12:
                if not np.isfinite(best):
                    res.time_first, res.cost_first = now, cost
                best = cost
            c = W.counters
            res.events.append(Event(now, steps, -1, best, c.state_checks, c.edge_checks))
            if np.isfinite(best) and self.planner_name in _NON_OPTIMIZING:
                break                          # planner không tối ưu: dừng ở lời giải đầu
        res.wall_time = time.perf_counter() - t0
        res.iterations = steps
        res.cost_final = best
        res.state_checks = W.counters.state_checks
        res.edge_checks = W.counters.edge_checks
        if np.isfinite(best):
            path = ss.getSolutionPath()
            res.path = np.array([[path.getState(i)[j] for j in range(d)] for i in range(path.getStateCount())])
            res.path_valid = problem.path_valid(res.path)
        return res
