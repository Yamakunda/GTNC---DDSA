"""ipp.bench.check phải bắt được kết quả thiếu, sai hoặc khác bản đã chốt."""
import json

import numpy as np
import pandas as pd

from ipp.bench import check


def _make(d, n_runs=2, cost=1.2, valid=True):
    rows = [dict(problem="P", planner=pl, run=r, cost_final=cost, path_valid=valid, c_star=1.0, c_min=0.9)
            for pl in ("A", "B") for r in range(n_runs)]
    d.mkdir()
    pd.DataFrame(rows).to_parquet(d / "runs.parquet")
    pd.DataFrame([{"t": 0}]).to_parquet(d / "events.parquet")
    json.dump({"runs": n_runs, "n_jobs": len(rows), "finished": "x"}, open(d / "meta.json", "w"))
    json.dump({}, open(d / "problems.json", "w"))


def test_ok(tmp_path):
    _make(tmp_path / "r")
    assert check.check_dir(tmp_path / "r") == []


def test_detects_invalid_path_and_cost_below_cstar(tmp_path):
    _make(tmp_path / "a", valid=False)
    assert any("không hợp lệ" in e for e in check.check_dir(tmp_path / "a"))
    _make(tmp_path / "b", cost=0.95)
    assert any("< c*" in e for e in check.check_dir(tmp_path / "b"))


def test_unsolved_runs_are_allowed(tmp_path):
    _make(tmp_path / "r", cost=np.inf, valid=False)
    assert check.check_dir(tmp_path / "r") == []


def test_manifest_detects_change(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    _make(tmp_path / "results")
    check.write_manifest([check.Path("results")])
    assert check.check_manifest(None) == []
    with open("results/meta.json", "a") as f:
        f.write(" ")
    assert any("LỆCH" in e for e in check.check_manifest(None))
