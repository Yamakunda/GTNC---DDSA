"""Kd-tree tăng dần có "bucket" ở lá, tự cài cho RRT*/Informed RRT*.

Thiết kế (giải thích trong báo cáo, mục 3.5 và 4.4):
- Mỗi lá giữ tối đa `leaf_size` chỉ số điểm (mảng NumPy). Khoảng cách trong lá tính một lần bằng NumPy,
  nên hằng số trong Python nhỏ hơn nhiều so với kd-tree mỗi nút một điểm. Lá 64 điểm được chọn bằng số đo
  (`leaf_study` trong analysis/scaling.py). Cỡ lá chỉ đổi thời gian, không đổi kết quả truy vấn.
- add(): đi từ gốc xuống lá theo (dim, split) -> O(độ sâu); khi lá đầy thì tách theo
  chiều trải rộng nhất tại trung vị. Với điểm chèn theo thứ tự ngẫu nhiên (như RRT*), độ sâu
  kỳ vọng O(log n). Nếu chèn theo thứ tự xấu, cây mất cân bằng -> gọi rebuild() (O(n log n)).
- nearest(), knn(): duyệt nhánh-và-cận, cắt nhánh khi cận dưới (khoảng cách tới siêu phẳng chia)
  >= khoảng cách tốt nhất hiện tại. Kỳ vọng O(log n) khi d nhỏ; xấu đi nhanh khi d lớn.
- radius(r): trả mọi điểm trong hình cầu bán kính r. Nhánh được cắt theo HỘP bao cạnh 2r của hình cầu, nên với cây
  cân bằng chi phí là O(d n^(1-1/d) + d k_box), k_box là số điểm trong hộp bao (k_box ~ k 2^d / zeta_d nếu điểm đều).
- `scanned` đếm số điểm đã tính khoảng cách: thước đo không phụ thuộc máy và ngôn ngữ.
"""
from __future__ import annotations

import heapq

import numpy as np


class _Node:
    __slots__ = ("idx", "dim", "split", "left", "right", "depth")

    def __init__(self, idx=None, depth: int = 0):
        # mảng chỉ số (np.int64) nếu là lá, None nếu là nút trong
        self.idx = np.zeros(0, dtype=np.int64) if idx is None else np.asarray(idx, dtype=np.int64)
        self.dim = -1
        self.split = 0.0
        self.left = None
        self.right = None
        self.depth = depth


class KDTree:
    def __init__(self, d: int, leaf_size: int = 64, capacity: int = 1024):
        self.d = d
        self.leaf_size = leaf_size
        self.pts = np.empty((capacity, d))
        self.n = 0
        self.root = _Node()
        self.max_depth = 0
        self.scanned = 0

    def __len__(self) -> int:
        return self.n

    def add(self, x) -> int:
        if self.n == self.pts.shape[0]:
            self.pts = np.vstack([self.pts, np.empty_like(self.pts)])
        i = self.n
        self.pts[i] = x
        self.n += 1
        node = self.root
        while node.idx is None:
            node = node.left if x[node.dim] < node.split else node.right
        node.idx = np.append(node.idx, i)
        if len(node.idx) > self.leaf_size:
            self._split_leaf(node)
        return i

    def _choose_split(self, idx):
        P = self.pts[idx]
        spread = P.max(axis=0) - P.min(axis=0)
        dim = int(np.argmax(spread))
        if spread[dim] <= 0.0:
            return None
        vals = P[:, dim]
        split = float(np.median(vals))
        lo = vals.min()
        if split <= lo:                         # trung vị trùng giá trị nhỏ nhất: lấy giá trị kế tiếp
            split = float(vals[vals > lo].min())    # (min + max) / 2 có thể làm tròn về min -> nhánh trái rỗng
        mask = vals < split
        idx = np.asarray(idx, dtype=np.int64)
        return dim, split, idx[mask], idx[~mask]

    def _split_leaf(self, node: _Node) -> None:
        res = self._choose_split(node.idx)
        if res is None:
            return                                # mọi điểm trùng nhau: để lá lớn lên
        node.dim, node.split, left, right = res
        node.left = _Node(left, node.depth + 1)
        node.right = _Node(right, node.depth + 1)
        node.idx = None
        self.max_depth = max(self.max_depth, node.depth + 1)

    def rebuild(self, points: np.ndarray | None = None) -> None:
        """Dựng lại cây cân bằng từ đầu (dùng sau khi tỉa cây trong Informed RRT*)."""
        if points is not None:
            pts = np.array(points, dtype=float).reshape(-1, self.d)
            cap = max(1024, 2 * len(pts))
            self.pts = np.empty((cap, self.d))
            self.pts[: len(pts)] = pts
            self.n = len(pts)
        self.max_depth = 0
        self.root = self._build(np.arange(self.n, dtype=np.int64), 0)

    def _build(self, idx, depth: int) -> _Node:
        node = _Node(idx, depth)
        self.max_depth = max(self.max_depth, depth)
        if len(idx) <= self.leaf_size:
            return node
        res = self._choose_split(idx)
        if res is None:
            return node
        node.dim, node.split, left, right = res
        node.idx = None
        node.left = self._build(left, depth + 1)
        node.right = self._build(right, depth + 1)
        return node

    def _leaf_d2(self, idx, x):
        self.scanned += len(idx)
        diff = self.pts[idx] - x
        return np.einsum("ij,ij->i", diff, diff)

    def nearest(self, x) -> int:
        best_i, best = -1, np.inf
        stack = [(self.root, 0.0)]
        while stack:
            node, lb = stack.pop()
            if lb >= best:
                continue
            if node.idx is not None:
                if len(node.idx):
                    d2 = self._leaf_d2(node.idx, x)
                    k = int(d2.argmin())
                    if d2[k] < best:
                        best, best_i = float(d2[k]), int(node.idx[k])
                continue
            diff = x[node.dim] - node.split
            near, far = (node.left, node.right) if diff < 0 else (node.right, node.left)
            stack.append((far, max(lb, diff * diff)))   # khoảng cách tới siêu phẳng là cận dưới
            stack.append((near, lb))
        return best_i

    def radius(self, x, r: float) -> np.ndarray:
        """Gom chỉ số của mọi lá giao hình cầu trước, rồi tính khoảng cách MỘT lần bằng NumPy
        (giảm chi phí gọi NumPy cho từng lá - hằng số quan trọng trong Python)."""
        r2 = r * r
        parts = []
        stack = [self.root]
        while stack:
            node = stack.pop()
            if node.idx is not None:
                if len(node.idx):
                    parts.append(node.idx)
                continue
            diff = x[node.dim] - node.split
            if diff < 0:
                stack.append(node.left)
                if diff * diff <= r2:
                    stack.append(node.right)
            else:
                stack.append(node.right)
                if diff * diff <= r2:
                    stack.append(node.left)
        if not parts:
            return np.zeros(0, dtype=np.int64)
        idx = np.concatenate(parts)
        return idx[self._leaf_d2(idx, x) <= r2]

    def knn(self, x, k: int) -> np.ndarray:
        k = min(k, self.n)
        if k <= 0:
            return np.zeros(0, dtype=np.int64)
        heap: list[tuple[float, int]] = []        # max-heap theo khoảng cách: lưu (-d2, i)
        stack = [(self.root, 0.0)]
        while stack:
            node, lb = stack.pop()
            if len(heap) == k and lb >= -heap[0][0]:
                continue
            if node.idx is not None:
                if len(node.idx):
                    d2 = self._leaf_d2(node.idx, x)
                    for dist2, i in zip(d2.tolist(), node.idx.tolist()):
                        if len(heap) < k:
                            heapq.heappush(heap, (-dist2, i))
                        elif dist2 < -heap[0][0]:
                            heapq.heapreplace(heap, (-dist2, i))
                continue
            diff = x[node.dim] - node.split
            near, far = (node.left, node.right) if diff < 0 else (node.right, node.left)
            stack.append((far, max(lb, diff * diff)))
            stack.append((near, lb))
        heap.sort(key=lambda t: -t[0])
        return np.array([i for _, i in heap], dtype=int)
