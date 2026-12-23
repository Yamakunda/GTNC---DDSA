"""Kd-tree phải cho kết quả giống hệt brute force."""
import numpy as np
from hypothesis import given, settings, strategies as st

from ipp.spatial import BruteForceNN, KDTree


def build(points, d, leaf=4):
    kd, bf = KDTree(d, leaf_size=leaf), BruteForceNN(d)
    for p in points:
        kd.add(p)
        bf.add(p)
    return kd, bf


@settings(max_examples=40, deadline=None)
@given(n=st.integers(1, 400), d=st.integers(1, 5), seed=st.integers(0, 10_000))
def test_queries_match_bruteforce(n, d, seed):
    rng = np.random.default_rng(seed)
    P = rng.random((n, d))
    if seed % 3 == 0:
        P = np.round(P, 1)                     # nhiều điểm trùng tọa độ
    kd, bf = build(P, d)
    for q in rng.random((20, d)):
        i, j = kd.nearest(q), bf.nearest(q)
        assert np.isclose(np.linalg.norm(P[i] - q), np.linalg.norm(P[j] - q))
        r = rng.uniform(0.05, 0.5)
        assert set(kd.radius(q, r).tolist()) == set(bf.radius(q, r).tolist())
        k = int(rng.integers(1, 10))
        dk = np.sort(np.linalg.norm(P[kd.knn(q, k)] - q, axis=1))
        db = np.sort(np.linalg.norm(P[bf.knn(q, k)] - q, axis=1))
        assert np.allclose(dk, db)


def test_rebuild_keeps_answers():
    rng = np.random.default_rng(1)
    P = rng.random((2000, 3))
    kd, bf = build(P, 3, leaf=16)
    kd.rebuild(P[:1500])
    bf.rebuild(P[:1500])
    for q in rng.random((50, 3)):
        assert set(kd.radius(q, 0.1).tolist()) == set(bf.radius(q, 0.1).tolist())
        assert kd.add(q) == bf.add(q) == len(kd) - 1


def test_depth_is_logarithmic_for_random_insertion():
    rng = np.random.default_rng(2)
    kd = KDTree(2, leaf_size=16)
    for p in rng.random((20000, 2)):
        kd.add(p)
    assert kd.max_depth <= 3 * np.log2(20000 / 16)


def test_nearly_equal_coordinates_do_not_recurse_forever():
    """Hai giá trị cách nhau 1 ulp: (min + max) / 2 làm tròn về min, từng làm rebuild() đệ quy vô hạn."""
    a, b = 1.0, np.nextafter(1.0, 2.0)
    P = np.array([[a]] * 12 + [[b]] * 8)
    kd = KDTree(1, leaf_size=4)
    kd.rebuild(P)
    assert sorted(kd.radius(np.array([a]), 1.0).tolist()) == list(range(20))
    assert kd.max_depth == 1                                       # tách đúng thành hai nhóm trùng nhau
    kd, bf = build(P, 1)
    assert set(kd.radius(np.array([b]), 0.0).tolist()) == set(bf.radius(np.array([b]), 0.0).tolist())


def test_all_points_identical():
    kd, bf = build(np.full((100, 3), 0.5), 3)
    assert len(kd.radius(np.full(3, 0.5), 0.0)) == len(bf.radius(np.full(3, 0.5), 0.0)) == 100
    assert kd.max_depth == 0


def test_knn_edge_cases():
    kd, bf = build(np.random.default_rng(4).random((10, 2)), 2)
    q = np.array([0.5, 0.5])
    assert len(kd.knn(q, 0)) == len(bf.knn(q, 0)) == 0
    assert kd.knn(q, 99).tolist() == bf.knn(q, 99).tolist()         # k > n: trả cả n điểm, gần trước


def test_sorted_insertion_degenerates_and_rebuild_fixes_it():
    """Chèn theo thứ tự tăng dần là trường hợp xấu: độ sâu tuyến tính. rebuild() đưa về O(log n)."""
    n = 8000
    P = np.column_stack([np.arange(n) / n, np.full(n, 0.5)])
    kd, _ = build(P, 2, leaf=16)
    assert kd.max_depth > n / 32
    kd.rebuild(P)
    assert kd.max_depth <= np.ceil(np.log2(n / 16)) + 1


def test_nearest_scans_far_fewer_points_than_bruteforce():
    n, rng = 20000, np.random.default_rng(5)
    kd = KDTree(2)
    kd.rebuild(rng.random((n, 2)))
    kd.scanned = 0
    for q in rng.random((200, 2)):
        kd.nearest(q)
    assert kd.scanned / 200 < 0.02 * n
