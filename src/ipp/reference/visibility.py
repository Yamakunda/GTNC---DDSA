"""Lời giải tối ưu tham chiếu c* để tính optimality gap.

Gói phụ trách: Gói D – thực nghiệm, thống kê

1) c_star_2d: visibility graph + Dijkstra cho môi trường hộp 2D.
   Cơ sở lý thuyết (Lozano-Pérez & Wesley 1979): đường ngắn nhất tránh vật cản đa giác
   là đường gấp khúc chỉ đổi hướng tại đỉnh vật cản. Vì vậy chỉ cần xét đồ thị có đỉnh =
   {start, goal, các góc hộp} và cạnh = các cặp "nhìn thấy nhau" (đoạn nối không đi vào
   phần trong của hộp nào). Độ phức tạp ở đây: O(V^2 * m) cho dựng cạnh (vector hóa),
   O(E log V) cho Dijkstra; V = 4m + 2.
2) single_box_c_star: lời giải giải tích cho lớp P3 (một hộp chắn trong R^d).
"""
from __future__ import annotations

import heapq

import numpy as np

from ..geometry.world import BoxWorld


def _box_corners_2d(world: BoxWorld) -> np.ndarray:
    lo, hi = world.box_lo, world.box_hi
    corners = np.concatenate([
        np.stack([lo[:, 0], lo[:, 1]], axis=1),
        np.stack([lo[:, 0], hi[:, 1]], axis=1),
        np.stack([hi[:, 0], lo[:, 1]], axis=1),
        np.stack([hi[:, 0], hi[:, 1]], axis=1),
    ])
    return corners


def visibility_graph_2d(world: BoxWorld, start, goal, chunk: int = 4096):
    """Trả về (nodes (V,2), danh sách kề {i: [(j, w), ...]}). Nút 0 = start, nút 1 = goal."""
    assert world.d == 2, "visibility graph chỉ dùng cho 2D"
    start = np.asarray(start, float)
    goal = np.asarray(goal, float)
    corners = _box_corners_2d(world) if world.m else np.zeros((0, 2))
    if len(corners):
        corners = corners[world._points_free(corners)]          # bỏ góc nằm trong hộp khác/ngoài miền
        # Không làm tròn: góc lệch 1e-13 có thể rơi vào trong chính hộp của nó, mất cạnh và c* bị lớn hơn thật.
        corners = np.unique(corners, axis=0)
    nodes = np.vstack([start, goal, corners])
    V = len(nodes)
    I, J = np.triu_indices(V, k=1)
    adj = {i: [] for i in range(V)}
    for s in range(0, len(I), chunk):
        ii, jj = I[s:s + chunk], J[s:s + chunk]
        ok = ~world._segments_hit(nodes[ii], nodes[jj])          # không tăng bộ đếm
        for i, j in zip(ii[ok], jj[ok]):
            w = float(np.linalg.norm(nodes[i] - nodes[j]))
            adj[int(i)].append((int(j), w))
            adj[int(j)].append((int(i), w))
    return nodes, adj


def dijkstra(adj, src: int, dst: int):
    dist = {src: 0.0}
    prev = {}
    pq = [(0.0, src)]
    done = set()
    while pq:
        du, u = heapq.heappop(pq)
        if u in done:
            continue
        done.add(u)
        if u == dst:
            break
        for v, w in adj[u]:
            nd = du + w
            if nd < dist.get(v, np.inf):
                dist[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))
    if dst not in dist:
        return np.inf, []
    path = [dst]
    while path[-1] != src:
        path.append(prev[path[-1]])
    return dist[dst], path[::-1]


def c_star_2d(world: BoxWorld, start, goal, return_path: bool = False):
    """Chi phí tối ưu chính xác (độ dài) cho môi trường hộp 2D."""
    nodes, adj = visibility_graph_2d(world, start, goal)
    cost, idx = dijkstra(adj, 0, 1)
    if return_path:
        return cost, nodes[idx] if idx else np.zeros((0, 2))
    return cost


def single_box_c_star(start_x: float, goal_x: float, half_depth: float, half_width: float,
                      center: float = 0.5) -> float:
    """P3: start/goal trên trục x0, hộp [c-a, c+a] x [c-h, c+h]^(d-1).

    Đường tối ưu chỉ lệch theo MỘT tọa độ khác x0 tới mặt hộp (lệch đồng thời nhiều tọa độ
    luôn tốn hơn), nên bài toán quy về 2D: vòng qua hai góc của hình chữ nhật.
      c* = sqrt((c-a - x_s)^2 + h^2) + 2a + sqrt((x_g - (c+a))^2 + h^2)
    Công thức đúng với mọi d >= 2, miễn miền đủ rộng để đi qua mặt hộp.
    """
    a, h = half_depth, half_width
    return float(np.hypot(center - a - start_x, h) + 2 * a + np.hypot(goal_x - (center + a), h))
