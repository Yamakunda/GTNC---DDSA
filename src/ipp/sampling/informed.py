"""Informed sampling trong prolate hyperspheroid (PHS) - Gammell et al., IROS 2014 / T-RO 2018.

Tập informed L2:  X_PHS = { x : ||x - x_start|| + ||x_goal - x|| <= c_best }.
Mọi đường đi qua x có độ dài >= ||x - x_start|| + ||x_goal - x|| (bất đẳng thức tam giác),
nên điểm ngoài X_PHS không thể nằm trên đường tốt hơn c_best -> chỉ cần lấy mẫu trong X_PHS.

Lấy mẫu trực tiếp (direct): x = C L x_ball + x_centre
  x_ball  ~ đều trong hình cầu đơn vị d chiều
  L       = diag(c_best/2, r, ..., r),  r = sqrt(c_best^2 - c_min^2) / 2
  C       = ma trận quay đưa trục e1 thành hướng (x_goal - x_start); lấy từ SVD của a1 e1^T
Chi phí O(d^2) mỗi mẫu (nhân ma trận), C tính một lần.

Trường hợp suy biến:
- c_best = c_min (đường thẳng đã tối ưu): r = 0, PHS co về đoạn thẳng start-goal, lấy mẫu trực tiếp vẫn chạy.
- start trùng goal (c_min = 0): không có hướng a1; PHS là hình cầu bán kính c_best/2 nên lấy C = I.
- Lấy mẫu loại bỏ khi PHS dẹt và nằm chéo: tỉ lệ chấp nhận tiến về 0, xem InformedSampler.MAX_REJECT.
"""
from __future__ import annotations

from math import gamma, pi, sqrt

import numpy as np


def unit_ball_volume(d: int) -> float:
    """zeta_d = pi^(d/2) / Gamma(d/2 + 1)."""
    return pi ** (d / 2) / gamma(d / 2 + 1)


def phs_volume(c_best: float, c_min: float, d: int) -> float:
    """lambda(X_PHS) = c_best (c_best^2 - c_min^2)^((d-1)/2) zeta_d / 2^d."""
    if not np.isfinite(c_best):
        return np.inf
    return c_best * max(c_best ** 2 - c_min ** 2, 0.0) ** ((d - 1) / 2) * unit_ball_volume(d) / 2 ** d


def sample_unit_ball(d: int, rng: np.random.Generator) -> np.ndarray:
    """Mẫu đều trong hình cầu đơn vị: hướng ~ Gaussian chuẩn hóa, bán kính ~ U^(1/d)."""
    v = rng.standard_normal(d)
    v /= np.linalg.norm(v)
    return v * rng.random() ** (1.0 / d)


class PHSSampler:
    def __init__(self, start, goal):
        self.start = np.asarray(start, float)
        self.goal = np.asarray(goal, float)
        self.d = self.start.shape[0]
        self.centre = (self.start + self.goal) / 2
        self.c_min = float(np.linalg.norm(self.goal - self.start))
        self.C = np.eye(self.d)
        if self.c_min > 0:
            a1 = (self.goal - self.start) / self.c_min
            U, _, Vt = np.linalg.svd(np.outer(a1, np.eye(self.d)[0]))      # a1 e1^T
            D = np.eye(self.d)
            D[-1, -1] = np.linalg.det(U) * np.linalg.det(Vt.T)
            self.C = U @ D @ Vt                             # C e1 = a1, det C = +1

    def radii(self, c_best: float) -> np.ndarray:
        r = sqrt(max(c_best ** 2 - self.c_min ** 2, 0.0)) / 2
        return np.array([c_best / 2] + [r] * (self.d - 1))

    def contains(self, x, c_best: float) -> bool:
        x = np.asarray(x)
        return np.linalg.norm(x - self.start) + np.linalg.norm(self.goal - x) <= c_best + 1e-12

    def sample(self, c_best: float, rng: np.random.Generator) -> np.ndarray:
        """Một mẫu đều trong PHS (chưa xét biên miền)."""
        return self.C @ (self.radii(c_best) * sample_unit_ball(self.d, rng)) + self.centre

    def bounding_box(self, c_best: float):
        """Hộp bao song song trục của PHS (dùng cho rejection sampling)."""
        L = self.radii(c_best)
        half = np.sqrt(((self.C * L) ** 2).sum(axis=1))      # nửa chiều rộng theo từng trục
        return self.centre - half, self.centre + half


class InformedSampler:
    """Sampler dùng trong Informed RRT*.

    mode = "direct"    : lấy mẫu trực tiếp trong PHS (Gammell 2014)
    mode = "rejection" : lấy mẫu đều trong hộp bao của PHS rồi loại điểm ngoài PHS
    mode = "uniform"   : bỏ qua thông tin c_best (tương đương RRT*) - dùng cho ablation
    Khi thể tích PHS lớn hơn miền thì lấy mẫu đều trong miền rồi loại điểm ngoài PHS (Alg. 1 trong T-RO 2018).

    Cả "direct" và "rejection" đều cho phân phối đều trên PHS ∩ miền, chỉ khác chi phí mỗi mẫu.
    """

    # Hộp bao song song trục tọa độ không co theo PHS khi PHS nằm chéo: c_best -> c_min thì tỉ lệ chấp nhận -> 0
    # và vòng lặp loại bỏ không dừng (bỏ qua cả ngân sách thời gian). Sau MAX_REJECT lần trượt liên tiếp thì lấy
    # mẫu trực tiếp. Phân phối không đổi, vì số lần trượt độc lập với vị trí mẫu được nhận.
    MAX_REJECT = 1000

    def __init__(self, world, start, goal, mode: str = "direct"):
        if mode not in ("direct", "rejection", "uniform"):
            raise ValueError(f"không biết cách lấy mẫu {mode!r}")
        self.world = world
        self.phs = PHSSampler(start, goal)
        self.mode = mode
        self.lo = world.bounds_lo
        self.hi = world.bounds_hi
        self.attempts = 0       # tổng số lần thử (để đo tỉ lệ chấp nhận)
        self.accepted = 0

    def uniform(self, rng) -> np.ndarray:
        return rng.uniform(self.lo, self.hi)

    def sample(self, c_best: float, rng: np.random.Generator) -> np.ndarray:
        if self.mode == "uniform" or not np.isfinite(c_best):
            return self.uniform(rng)
        d = self.phs.d
        if phs_volume(c_best, self.phs.c_min, d) >= np.prod(self.hi - self.lo):
            while True:                                          # PHS lớn hơn miền
                self.attempts += 1
                x = self.uniform(rng)
                if self.phs.contains(x, c_best):
                    self.accepted += 1
                    return x
        if self.mode == "rejection":
            blo, bhi = self.phs.bounding_box(c_best)
            blo, bhi = np.maximum(blo, self.lo), np.minimum(bhi, self.hi)
            for _ in range(self.MAX_REJECT):
                self.attempts += 1
                x = rng.uniform(blo, bhi)
                if self.phs.contains(x, c_best):
                    self.accepted += 1
                    return x
            return self._direct(c_best, rng)
        return self._direct(c_best, rng)

    def _direct(self, c_best: float, rng) -> np.ndarray:
        while True:
            self.attempts += 1
            x = self.phs.sample(c_best, rng)
            if np.all(x >= self.lo) and np.all(x <= self.hi):
                self.accepted += 1
                return x
