"""Phần phân tích của mục 6.3; không cần cài VAMP."""
import numpy as np
import pandas as pd

from ipp.bench import vamp_mbm as V


def _fake_runs(seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for name in V.SETS[:2]:
        for idx in range(8):
            base = 4 + rng.random()
            for s in range(2):
                for plan, _, _, _ in V.VARIANTS:
                    worse = {"AORRTC, PHS, 10^4": 1.0, "RRT-Connect": 1.6}.get(plan, 1.1)
                    solved = not (plan == "FCIT*, 10^4" and idx == 0)
                    rows.append({"set": name, "index": idx, "seed": s, "planner": plan, "solved": solved,
                                 "valid": solved, "cost": base * worse * (1 + 0.01 * rng.random()) if solved else np.inf,
                                 "time_ms": 1 + 10 * rng.random(), "iterations": 1})
    return pd.DataFrame(rows)


def test_ratio_is_relative_to_best_known_cost():
    df = V.add_ratio(_fake_runs())
    best = df.groupby(["set", "index"])["ratio"].min()
    assert np.allclose(best, 1.0)
    assert np.isinf(df.loc[~df["solved"], "ratio"]).all()


def test_paired_tests_find_the_planted_difference():
    t = V.paired_tests(V.add_ratio(_fake_runs()))
    r = t[(t["metric"] == "ratio") & (t["B"] == "AORRTC, không PHS, 10^4")]
    assert len(r) == 2 and r["significant"].all() and (r["better"] == V.REF).all()
    tm = t[t["metric"] == "time_ms"]
    assert not tm["significant"].any()        # thời gian ngẫu nhiên như nhau
    assert t["p_holm"].between(0, 1).all()


def test_summary_and_tex(tmp_path):
    summ = V.summary(V.add_ratio(_fake_runs()))
    fcit = summ[summ["planner"] == "FCIT*, 10^4"]
    assert np.isclose(fcit["success"].min(), 14 / 16)
    V.write_tex(summ, tmp_path / "t.tex")
    tex = (tmp_path / "t.tex").read_text(encoding="utf-8")
    assert tex.count(r"\\") == 1 + len(V.VARIANTS) and "10$^4$" in tex and "{,}" in tex


def test_invalid_path_counts_as_unsolved():
    df = _fake_runs()
    i = df.index[(df["planner"] == V.REF) & (df["index"] == 3)][0]
    df.loc[i, "valid"] = False                      # có đường nhưng VAMP báo va chạm
    out = V.add_ratio(df)
    assert np.isinf(out.loc[i, "ratio"])
    assert np.isfinite(out.loc[(out["index"] == 3) & (out["planner"] != V.REF), "ratio"]).all()
