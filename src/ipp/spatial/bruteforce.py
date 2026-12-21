"""Tìm láng giềng brute force (NumPy) - mốc so sánh cho kd-tree, O(n d) mỗi truy vấn.

Gói phụ trách: Gói B – RRT*, kd-tree
"""
from __future__ import annotations

import numpy as np


class BruteForceNN:
    def __init__(self, d: int, capacity: int = 1024):
        self.d = d
        self.pts = np.empty((capacity, d))
        self.n = 0

    def __len__(self) -> int:
        return self.n

    def add(self, x) -> int:
        if self.n == self.pts.shape[0]:
            self.pts = np.vstack([self.pts, np.empty_like(self.pts)])
        self.pts[self.n] = x
        self.n += 1
        return self.n - 1

    def rebuild(self, points: np.ndarray) -> None:
        self.pts = np.array(points, dtype=float).reshape(-1, self.d).copy()
        self.n = self.pts.shape[0]
        if self.n == 0:
            self.pts = np.empty((1024, self.d))

    def _d2(self, x) -> np.ndarray:
        diff = self.pts[: self.n] - x
        return np.einsum("ij,ij->i", diff, diff)

    def nearest(self, x) -> int:
        return int(np.argmin(self._d2(x)))

    def radius(self, x, r: float) -> np.ndarray:
        return np.flatnonzero(self._d2(x) <= r * r)

    def knn(self, x, k: int) -> np.ndarray:
        d2 = self._d2(x)
        k = min(k, self.n)
        if k == self.n:
            return np.argsort(d2)
        idx = np.argpartition(d2, k - 1)[:k]
        return idx[np.argsort(d2[idx])]
