"""Gói phụ trách: Gói A – nền tảng, tích hợp - unit test cho collision checker."""
import numpy as np

from ipp.geometry import BoxWorld


def world():
    return BoxWorld([0, 0], [1, 1], [[0.4, 0.0]], [[0.6, 0.8]])


def test_points():
    w = world()
    assert w.is_valid([0.1, 0.5])
    assert not w.is_valid([0.5, 0.5])            # trong hộp
    assert w.is_valid([0.4, 0.5])                # trên mặt hộp: tự do (phần trong mở)
    assert not w.is_valid([1.1, 0.5])            # ngoài miền
    assert w.counters.state_checks == 4


def test_segments():
    w = world()
    assert not w.segment_valid([0.1, 0.5], [0.9, 0.5])    # xuyên hộp
    assert w.segment_valid([0.1, 0.9], [0.9, 0.9])        # đi phía trên
    assert w.segment_valid([0.4, 0.0], [0.4, 0.8])        # dọc theo mặt hộp
    assert w.segment_valid([0.3, 0.9], [0.6, 0.8])        # chạm đúng góc hộp
    assert not w.segment_valid([0.3, 0.9], [0.55, 0.7])   # cắt vào góc
    assert not w.segment_valid([0.5, 0.9], [0.5, 0.1])    # thẳng đứng, v_x = 0, trong slab
    assert w.segment_valid([0.3, 0.9], [0.3, 0.1])        # thẳng đứng, ngoài slab


def test_batch_matches_single():
    rng = np.random.default_rng(0)
    lo = rng.random((10, 3)) * 0.7
    w = BoxWorld([0, 0, 0], [1, 1, 1], lo, lo + 0.05 + 0.3 * rng.random((10, 3)))
    A = rng.random((300, 3))
    B = rng.random((300, 3))
    batch = w.segments_valid(A, B)
    single = np.array([w.segment_valid(a, b) for a, b in zip(A, B)])
    assert np.array_equal(batch, single)
    # đối chiếu với kiểm tra rời rạc rất mịn: nếu rời rạc thấy va chạm thì chính xác cũng phải thấy
    for a, b, ok in zip(A, B, batch):
        pts = a + np.linspace(0, 1, 400)[:, None] * (b - a)
        if not w._points_free(pts).all():
            assert not ok
