"""Kiểm tra sampler PHS."""
import numpy as np
import pytest

from ipp.geometry.world import BoxWorld
from ipp.sampling import InformedSampler, PHSSampler, phs_volume, unit_ball_volume
from ipp.sampling.informed import sample_unit_ball


def f_hat(X, s, g):
    return np.linalg.norm(X - s, axis=1) + np.linalg.norm(X - g, axis=1)


def test_rotation_maps_e1_to_goal_direction():
    cases = [(np.random.default_rng(d).random((2, d))) for d in (2, 3, 5)]
    cases += [np.array([[0.9, 0.5, 0.5], [0.1, 0.5, 0.5]]), np.array([[0.5, 0.1], [0.5, 0.9]])]     # -e1 và e2
    for s, g in cases:
        d = len(s)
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
        f = f_hat(X, s, g)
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
    inside = f_hat(X, s, g) <= c
    mc = inside.mean() * np.prod(hi - lo)
    assert abs(mc - phs_volume(c, 1.0, d)) / phs_volume(c, 1.0, d) < 0.02


def test_unit_ball_uniform_radius():
    rng = np.random.default_rng(2)
    d = 4
    R = np.array([np.linalg.norm(sample_unit_ball(d, rng)) for _ in range(20000)])
    assert abs((R <= 0.5).mean() - 0.5 ** d) < 0.01               # P(||x|| <= r) = r^d
    assert np.isclose(unit_ball_volume(2), np.pi) and np.isclose(unit_ball_volume(3), 4 * np.pi / 3)


@pytest.mark.parametrize("mode", ["direct", "rejection"])
@pytest.mark.parametrize("d", [2, 3, 4])
def test_both_samplers_are_uniform_on_a_rotated_phs(mode, d):
    """Mẫu đều trong PHS(c) thì P(f_hat <= c') = lambda(PHS(c')) / lambda(PHS(c)) với mọi c' <= c."""
    s, g = np.full(d, 0.3), np.full(d, 0.7)
    S = InformedSampler(BoxWorld(np.zeros(d), np.ones(d)), s, g, mode)
    c_min = S.phs.c_min
    c = 1.1 * c_min
    rng = np.random.default_rng(d)
    X = np.array([S.sample(c, rng) for _ in range(6000)])
    f = f_hat(X, s, g)
    assert f.max() <= c + 1e-9
    for k in (1.02, 1.05, 1.08):
        expect = phs_volume(k * c_min, c_min, d) / phs_volume(c, c_min, d)
        assert abs((f <= k * c_min).mean() - expect) < 0.025       # 0.025 ~ 4 độ lệch chuẩn với 6000 mẫu


@pytest.mark.parametrize("mode", ["direct", "rejection"])
@pytest.mark.parametrize("c", [1.05, 1.3])                         # PHS tràn ra ngoài miền / thể tích lớn hơn miền
def test_samples_respect_domain_bounds(mode, c):
    lo, hi = np.zeros(2), np.array([1.0, 0.6])
    s, g = np.array([0.02, 0.05]), np.array([0.98, 0.05])
    S = InformedSampler(BoxWorld(lo, hi), s, g, mode)
    rng = np.random.default_rng(4)
    X = np.array([S.sample(c, rng) for _ in range(2000)])
    assert np.all((X >= lo) & (X <= hi))
    assert np.all(f_hat(X, s, g) <= c + 1e-9)
    assert S.accepted == 2000 and S.attempts > 2000                # đã có mẫu bị loại và lấy lại


@pytest.mark.parametrize("mode", ["direct", "rejection"])
@pytest.mark.parametrize("s,g", [([0.1, 0.5], [0.9, 0.5]), ([0.1, 0.1], [0.9, 0.8]), ([0.0, 0.1], [0.0, 0.9])],
                         ids=["song song trục", "nằm chéo", "trên biên miền"])
@pytest.mark.parametrize("excess", [-1e-16, 0.0, 1e-15, 1e-12, 1e-9])
def test_near_degenerate_phs_terminates(mode, s, g, excess):
    """c_best ~ c_min: PHS co về đoạn thẳng. Lấy mẫu loại bỏ với PHS nằm chéo từng lặp vô hạn ở đây."""
    s, g = np.array(s), np.array(g)
    S = InformedSampler(BoxWorld([0, 0], [1, 1]), s, g, mode)
    c = S.phs.c_min * (1 + excess)
    rng = np.random.default_rng(0)
    X = np.array([S.sample(c, rng) for _ in range(20)])
    assert np.isfinite(X).all() and np.all((X >= 0) & (X <= 1))
    assert np.all(f_hat(X, s, g) <= S.phs.c_min + 1e-8)
    assert S.attempts <= 20 * (S.MAX_REJECT + 50)


def test_start_equals_goal_gives_a_ball():
    p = np.array([0.5, 0.5, 0.5])
    S = PHSSampler(p, p)
    assert S.c_min == 0 and np.allclose(S.C, np.eye(3))
    rng = np.random.default_rng(3)
    R = np.array([np.linalg.norm(S.sample(0.4, rng) - p) for _ in range(5000)])
    assert R.max() <= 0.2 + 1e-12
    assert abs((R <= 0.1).mean() - 0.5 ** 3) < 0.02
    assert np.isclose(phs_volume(0.4, 0.0, 3), unit_ball_volume(3) * 0.2 ** 3)


def test_unknown_mode_is_rejected():
    with pytest.raises(ValueError):
        InformedSampler(BoxWorld([0, 0], [1, 1]), [0.1, 0.1], [0.9, 0.9], "directt")
