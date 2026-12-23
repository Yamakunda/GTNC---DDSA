"""Bảng summary.tex phải chèn thẳng được vào báo cáo; mọi hình phải sinh được khi có lần chạy chưa giải."""
import json
import re

import numpy as np
import pandas as pd

from ipp.analysis.make_figures import SUMMARY_COLS, _num, main, write_summary_tex


def test_summary_tex_escapes_underscores(tmp_path):
    row = dict.fromkeys(SUMMARY_COLS, 1.0) | {"problem": "P1_clutter_s100", "planner": "RRT*"}
    out = tmp_path / "summary.tex"
    write_summary_tex(pd.DataFrame([row]), out)
    tex = out.read_text(encoding="utf-8")
    assert r"P1\_clutter\_s100" in tex
    assert not re.search(r"(?<!\\)_", tex)                    # "_" trần gây lỗi "Missing $ inserted"


def test_summary_tex_shows_iqr_and_unsolved(tmp_path):
    row = dict.fromkeys(SUMMARY_COLS, 1.0) | {
        "problem": "p", "planner": "RRT*", "success": 0.5, "gap_med": 0.0195, "gap_q1": 0.01, "gap_q3": np.inf,
        "edge_checks_med": 12345.0}
    out = tmp_path / "summary.tex"
    write_summary_tex(pd.DataFrame([row]), out)
    tex = out.read_text(encoding="utf-8")
    assert r"1{,}95 [1{,}00; $\infty$]" in tex
    assert "12.345" in tex
    body = [ln for ln in tex.splitlines() if ln.endswith(r"\\")]
    assert len(body) == 2 and all(ln.count("&") == 6 for ln in body)     # tiêu đề và dòng số liệu cùng 7 cột


def test_num_uses_vietnamese_separators():
    assert [_num(1234.5, 1), _num(np.inf, 1), _num(np.nan, 1)] == ["1.234{,}5", r"$\infty$", "--"]


def test_main_writes_every_output(tmp_path):
    """Chạy trọn make_figures trên dữ liệu giả, trong đó planner Slow trượt hết ở khe hẹp nhất."""
    runs, events, problems = [], [], {}
    specs = {f"P2_wallgap_w{w:g}": {"kind": "wallgap2d", "w": w} for w in (0.04, 0.01)}
    specs |= {f"P3_box_d{d}": {"kind": "singlebox", "d": d} for d in (2, 3)}
    for prob, spec in specs.items():
        d = spec.get("d", 2)
        world = {"bounds_lo": [0] * d, "bounds_hi": [1] * d, "box_lo": [], "box_hi": []}
        problems[prob] = {"spec": spec, "world": world, "start": [0.1] * d, "goal": [0.9] * d, "c_star": 1.0}
        for plan in ("Fast", "Slow (OMPL)"):
            for run in range(4):
                c = np.inf if plan != "Fast" and spec.get("w") == 0.01 else 1.02 + 0.01 * run
                t1 = 0.1 + 0.01 * run if np.isfinite(c) else np.inf
                runs.append({"problem": prob, "planner": plan, "run": run, "time_first": t1, "cost_first": c + len(plan),
                             "cost_final": c, "c_star": 1.0, "edge_checks": 100, "state_checks": 100, "iterations": 9,
                             "path_valid": True})
                events += [{"problem": prob, "planner": plan, "run": run, "t": t, "edge_checks": int(100 * t),
                            "cost": c if t >= t1 else np.inf} for t in (0.05, 0.2, 1.0)]
    res, out = tmp_path / "res", tmp_path / "fig"
    res.mkdir()
    pd.DataFrame(runs).to_parquet(res / "runs.parquet")
    pd.DataFrame(events).to_parquet(res / "events.parquet")
    (res / "problems.json").write_text(json.dumps(problems))
    main([str(res), "--out", str(out)])
    names = [f"{k}_{p}" for k in ("cost_time", "cost_checks") for p in specs]
    names += ["time_first_box", "success_vs_w", "time_first_vs_w", "within5_vs_d", "problems"]
    for n in names:
        assert (out / f"{n}.pdf").stat().st_size > 0 and (out / f"{n}.png").stat().st_size > 0
    for n in ("summary.csv", "summary.tex", "tests_cost.csv", "tests_time.csv", "curves.csv", "curves_checks.csv"):
        assert (out / n).exists()
