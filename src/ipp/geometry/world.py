"""Môi trường gồm các hộp chữ nhật song song trục (axis-aligned box) trong R^d.

Gói phụ trách: Gói A – nền tảng, tích hợp

Quy ước:
- Vật cản là PHẦN TRONG MỞ của hộp: điểm nằm đúng trên mặt hộp được coi là tự do.
  Nhờ vậy đường ngắn nhất (đi sát cạnh/đỉnh hộp) thuộc bao đóng của C_free và c*
  tính bằng visibility graph khớp với giới hạn mà planner tiến tới.
- Kiểm tra cạnh (segment) là CHÍNH XÁC bằng slab test, không rời rạc hóa,
  nên không có tham số độ phân giải và không có hiện tượng "cắt góc".
- Mọi lần gọi đều tăng bộ đếm -> đại lượng độc lập ngôn ngữ (mục 5.3 của đề).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, asdict

import numpy as np


@dataclass
class Counters:
    state_checks: int = 0   # số lần kiểm tra một trạng thái
    edge_checks: int = 0    # số lần kiểm tra một cạnh
    cc_time: float = 0.0    # tổng thời gian kiểm tra va chạm (chỉ đo khi world.timed = True)

    def reset(self) -> None:
        self.state_checks = 0
        self.edge_checks = 0
        self.cc_time = 0.0

    def snapshot(self) -> dict:
        return asdict(self)


class BoxWorld:
    """Không gian cấu hình hình hộp [bounds_lo, bounds_hi] chứa m hộp vật cản."""

    def __init__(self, bounds_lo, bounds_hi, box_lo=None, box_hi=None, timed: bool = False):
        self.bounds_lo = np.asarray(bounds_lo, dtype=float)
        self.bounds_hi = np.asarray(bounds_hi, dtype=float)
        self.d = int(self.bounds_lo.shape[0])
        if box_lo is None or len(box_lo) == 0:
            self.box_lo = np.zeros((0, self.d))
            self.box_hi = np.zeros((0, self.d))
        else:
            self.box_lo = np.asarray(box_lo, dtype=float).reshape(-1, self.d)
            self.box_hi = np.asarray(box_hi, dtype=float).reshape(-1, self.d)
        assert self.box_lo.shape == self.box_hi.shape
        assert np.all(self.box_lo < self.box_hi), "mỗi hộp phải có lo < hi"
        self.counters = Counters()
        self.timed = timed

    # ------------------------------------------------------------------ info
    @property
    def m(self) -> int:
        return self.box_lo.shape[0]

    @property
    def extent(self) -> float:
        """Đường chéo của miền (dùng để chọn bước steer, giống OMPL)."""
        return float(np.linalg.norm(self.bounds_hi - self.bounds_lo))

    def volume(self) -> float:
        return float(np.prod(self.bounds_hi - self.bounds_lo))

    def free_volume_upper(self) -> float:
        """Cận trên của mu(X_free): thể tích miền trừ tổng thể tích hộp (bỏ qua chồng lấn -> có thể âm, nên lấy max)."""
        lo = np.maximum(self.box_lo, self.bounds_lo)
        hi = np.minimum(self.box_hi, self.bounds_hi)
        vol_boxes = np.prod(np.clip(hi - lo, 0, None), axis=1).sum() if self.m else 0.0
        return max(self.volume() - vol_boxes, 0.25 * self.volume())

    def copy(self, timed: bool | None = None) -> "BoxWorld":
        return BoxWorld(self.bounds_lo, self.bounds_hi, self.box_lo, self.box_hi,
                        self.timed if timed is None else timed)

    # ---------------------------------------------------------------- states
    def in_bounds(self, x: np.ndarray) -> bool:
        return bool(np.all(x >= self.bounds_lo) and np.all(x <= self.bounds_hi))

    def _points_free(self, X: np.ndarray) -> np.ndarray:
        """X: (k, d) -> mảng bool (k,), không tăng bộ đếm."""
        ok = np.all((X >= self.bounds_lo) & (X <= self.bounds_hi), axis=1)
        if self.m:
            inside = np.all((X[:, None, :] > self.box_lo[None]) & (X[:, None, :] < self.box_hi[None]), axis=2)
            ok &= ~inside.any(axis=1)
        return ok

    def is_valid(self, x) -> bool:
        t0 = time.perf_counter() if self.timed else 0.0
        self.counters.state_checks += 1
        x = np.asarray(x, dtype=float)
        if np.any(x < self.bounds_lo) or np.any(x > self.bounds_hi):
            res = False
        elif self.m == 0:
            res = True
        else:
            res = not np.any(np.all((x > self.box_lo) & (x < self.box_hi), axis=1))
        if self.timed:
            self.counters.cc_time += time.perf_counter() - t0
        return res

    def is_valid_batch(self, X) -> np.ndarray:
        t0 = time.perf_counter() if self.timed else 0.0
        X = np.atleast_2d(np.asarray(X, dtype=float))
        self.counters.state_checks += X.shape[0]
        res = self._points_free(X)
        if self.timed:
            self.counters.cc_time += time.perf_counter() - t0
        return res

    # ----------------------------------------------------------------- edges
    def _segments_hit(self, A: np.ndarray, B: np.ndarray) -> np.ndarray:
        """Slab test chính xác. A, B: (k, d). Trả về (k,) True nếu đoạn AB cắt phần trong mở của hộp nào đó.

        Đoạn p(t) = a + t v, t in [0, 1]. Với mỗi hộp và mỗi chiều j:
          v_j != 0: khoảng t nằm giữa hai mặt phẳng là [min(t1,t2), max(t1,t2)]
          v_j == 0: cả đoạn nằm trong slab nếu lo_j < a_j < hi_j (mở), ngược lại không bao giờ.
        Cắt phần trong mở  <=>  max(t_enter, 0) < min(t_exit, 1).
        """
        if self.m == 0:
            return np.zeros(A.shape[0], dtype=bool)
        V = B - A                                  # (k, d)
        zero = V == 0.0
        safeV = np.where(zero, 1.0, V)
        lo = self.box_lo[None, :, :]               # (1, m, d)
        hi = self.box_hi[None, :, :]
        a = A[:, None, :]                          # (k, 1, d)
        v = safeV[:, None, :]
        t1 = (lo - a) / v
        t2 = (hi - a) / v
        tmin = np.minimum(t1, t2)
        tmax = np.maximum(t1, t2)
        if zero.any():
            z = zero[:, None, :]                   # (k, 1, d)
            inside = (lo < a) & (a < hi)           # (k, m, d)
            tmin = np.where(z, np.where(inside, -np.inf, np.inf), tmin)
            tmax = np.where(z, np.where(inside, np.inf, -np.inf), tmax)
        t_enter = np.maximum(tmin.max(axis=2), 0.0)
        t_exit = np.minimum(tmax.min(axis=2), 1.0)
        return np.any(t_enter < t_exit, axis=1)

    def segment_valid(self, a, b) -> bool:
        """Đoạn thẳng a->b không cắt vật cản (giả định a, b nằm trong miền; miền lồi nên cả đoạn nằm trong miền)."""
        t0 = time.perf_counter() if self.timed else 0.0
        self.counters.edge_checks += 1
        a = np.asarray(a, dtype=float)
        b = np.asarray(b, dtype=float)
        res = not bool(self._segments_hit(a[None, :], b[None, :])[0])
        if self.timed:
            self.counters.cc_time += time.perf_counter() - t0
        return res

    def segments_valid(self, A, B) -> np.ndarray:
        """Kiểm tra nhiều cạnh một lúc (vector hóa) - dùng cho kiểm tra theo lô."""
        t0 = time.perf_counter() if self.timed else 0.0
        A = np.atleast_2d(np.asarray(A, dtype=float))
        B = np.atleast_2d(np.asarray(B, dtype=float))
        self.counters.edge_checks += A.shape[0]
        res = ~self._segments_hit(A, B)
        if self.timed:
            self.counters.cc_time += time.perf_counter() - t0
        return res

    # ----------------------------------------------------------------- misc
    def to_dict(self) -> dict:
        return {
            "bounds_lo": self.bounds_lo.tolist(),
            "bounds_hi": self.bounds_hi.tolist(),
            "box_lo": self.box_lo.tolist(),
            "box_hi": self.box_hi.tolist(),
        }
