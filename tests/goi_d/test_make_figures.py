"""Gói phụ trách: Gói D – thực nghiệm, thống kê - bảng summary.tex phải chèn thẳng được vào báo cáo."""
import re

import pandas as pd

from ipp.analysis.make_figures import SUMMARY_COLS, write_summary_tex


def test_summary_tex_escapes_underscores(tmp_path):
    row = dict.fromkeys(SUMMARY_COLS, 1.0) | {"problem": "P1_clutter_s100", "planner": "RRT*"}
    out = tmp_path / "summary.tex"
    write_summary_tex(pd.DataFrame([row]), out)
    tex = out.read_text()
    assert r"P1\_clutter\_s100" in tex
    assert not re.search(r"(?<!\\)_", tex)                    # "_" trần gây lỗi "Missing $ inserted"
