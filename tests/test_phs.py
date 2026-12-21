"""Gói phụ trách: Gói C – Informed RRT*, lý thuyết - kiểm tra sampler PHS."""
import numpy as np

from ipp.sampling import PHSSampler, phs_volume, unit_ball_volume
from ipp.sampling.informed import sample_unit_ball


def test_rotation_maps_e1_to_goal_direction():
    for d in (2, 3, 5):
        rng = np.random.default_rng(d)
        s, g = rng.random(d), rng.random(d)
        S = PHSSampler(s, g)
        assert np.allclose(S.C @ np.eye(d)[0], (g - s) / np.linalg.norm(g - s))
        assert np.allclose(S.C.T @ S.C, np.eye(d))
        assert np.isclose(np.linalg.det(S.C), 1.0)


def test_samples_inside_phs_and_cover_it():
    rng = np.random.default_rng(0)
    for d in (2, 4):
        s, g = np.zeros(d), np.ones(d)
        S = PHSSampler(s, g)
        c = 1.2 * S.c_min
        X = np.array([S.sample(c, rng) for _ in range(5000)])
        f = np.linalg.norm(X - s, axis=1) + np.linalg.norm(X - g, axis=1)
        assert np.all(f <= c + 1e-9)
        assert np.allclose(X.mean(axis=0), S.centre, atol=0.03)     # đối xứng quanh tâm
        assert f.max() > 0.98 * c                                   # có mẫu gần biên


def test_volume_formula_matches_monte_carlo():
    rng = np.random.default_rng(1)
    d = 3
    s, g = np.zeros(d), np.array([1.0, 0, 0])
    S = PHSSampler(s, g)
    c = 1.3
    lo, hi = S.bounding_box(c)
    X = rng.uniform(lo, hi, size=(200_000, d))
    inside = np.linalg.norm(X - s, axis=1) + np.linalg.norm(X - g, axis=1) <= c
    mc = inside.mean() * np.prod(hi - lo)
    assert abs(mc - phs_volume(c, 1.0, d)) / phs_volume(c, 1.0, d) < 0.02


def test_unit_ball_uniform_radius():
    rng = np.random.default_rng(2)
    d = 4
    R = np.array([np.linalg.norm(sample_unit_ball(d, rng)) for _ in range(20000)])
    assert abs((R <= 0.5).mean() - 0.5 ** d) < 0.01               # P(||x|| <= r) = r^d
    assert np.isclose(unit_ball_volume(2), np.pi) and np.isclose(unit_ball_volume(3), 4 * np.pi / 3)
