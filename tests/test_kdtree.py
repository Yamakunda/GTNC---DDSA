"""Gói phụ trách: Gói B – RRT*, kd-tree - kd-tree phải cho kết quả giống hệt brute force."""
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
