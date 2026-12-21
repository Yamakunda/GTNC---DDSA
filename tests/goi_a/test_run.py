"""Gói phụ trách: Gói A – nền tảng, tích hợp - runner ghi đủ bộ nhớ đỉnh, và mỗi lần chạy OMPL có seed riêng."""
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

from ipp.bench import run


def test_peak_rss_sees_a_temporary_allocation():
    """Đỉnh phải giữ lại 200 MB đã cấp phát rồi giải phóng, đúng đơn vị MB."""
    code = ("import numpy as np; from ipp.bench.run import peak_rss_mb as f; a = f();"
            "x = np.ones(25 * 2**20); del x; print(f() - a)")
    grown = float(subprocess.check_output([sys.executable, "-c", code]))
    assert 150 < grown < 260


def test_runner_records_memory_and_reseeds_ompl(tmp_path):
    pytest.importorskip("ompl")
    cfg = tmp_path / "c.yaml"
    cfg.write_text("""
name: t
runs: 3
budget: 0.3
problems: [{kind: singlebox, d: 2}]
planners:
  - {name: own, cls: rrt_star}
  - {name: connect, cls: ompl, planner: RRTConnect}
""")
    frames = []
    for k in ("a", "b"):
        run.main([str(cfg), "--jobs", "2", "--out", str(tmp_path / k)])
        frames.append(pd.read_parquet(tmp_path / k / "runs.parquet"))
    r = frames[0]
    assert len(r) == 6
    assert (r["mem_solve_mb"] >= 0).all() and (r["mem_peak_mb"] > r["mem_solve_mb"]).all()
    # RRT-Connect dừng ở lời giải đầu: cùng seed phải ra cùng chi phí, khác seed thì khác
    c1, c2 = (f.loc[f["planner"] == "connect"].sort_values("run")["cost_final"].to_numpy() for f in frames)
    assert np.allclose(c1, c2)
    assert len(np.unique(c1)) == 3
