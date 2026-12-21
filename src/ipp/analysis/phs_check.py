"""Kiểm chứng phần lý thuyết informed sampling (mục 6.2 của kế hoạch).

Gói phụ trách: Gói C – Informed RRT*, lý thuyết

    python -m ipp.analysis.phs_check --out results/phs

1) Tỉ lệ chấp nhận khi lấy mẫu loại bỏ trong hộp bao sát PHS = zeta_d / 2^d (công thức so với Monte Carlo).
2) Xác suất một mẫu đều trong miền [0,1]^d rơi vào PHS khi c_best = 1.05 c_min (công thức so với Monte Carlo).
3) Kiểm tra sampler trực tiếp là đều: tỉ lệ mẫu nằm trong PHS co lại hệ số s phải bằng s^d.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ..sampling.informed import PHSSampler, phs_volume, unit_ball_volume  # noqa: E402


def run(dims=range(2, 11), n_mc=200_000, seed=0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for d in dims:
        start = np.full(d, 0.5)
        goal = np.full(d, 0.5)
        start[0], goal[0] = 0.1, 0.9
        S = PHSSampler(start, goal)
        c_best = 1.05 * S.c_min
        # (1) hộp bao sát PHS
        blo, bhi = S.bounding_box(c_best)
        X = rng.uniform(blo, bhi, size=(n_mc, d))
        inside = np.linalg.norm(X - start, axis=1) + np.linalg.norm(X - goal, axis=1) <= c_best
        # (2) miền [0,1]^d
        Y = rng.random((n_mc, d))
        inside_dom = np.linalg.norm(Y - start, axis=1) + np.linalg.norm(Y - goal, axis=1) <= c_best
        # (3) tính đều của sampler trực tiếp: hệ số co s = 0.5 theo mọi bán trục
        Z = np.array([S.sample(c_best, rng) for _ in range(min(n_mc, 20000))])
        U = np.linalg.solve(S.C, (Z - S.centre).T).T / S.radii(c_best)       # về hình cầu đơn vị
        frac_half = float((np.linalg.norm(U, axis=1) <= 0.5).mean())
        rows.append({
            "d": d,
            "accept_box_theory": unit_ball_volume(d) / 2 ** d,
            "accept_box_mc": float(inside.mean()),
            "p_domain_theory": min(phs_volume(c_best, S.c_min, d), 1.0),
            "p_domain_mc": float(inside_dom.mean()),
            "inner_half_theory": 0.5 ** d,
            "inner_half_mc": frac_half,
        })
    return pd.DataFrame(rows)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/phs")
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    df = run()
    df.to_csv(out / "phs_check.csv", index=False)
    df.round(5).to_latex(out / "phs_check.tex", index=False)
    fig, ax = plt.subplots(figsize=(5, 3.4))
    ax.semilogy(df["d"], df["accept_box_theory"], "o-", label=r"$\zeta_d/2^d$ (lý thuyết)")
    ax.semilogy(df["d"], df["accept_box_mc"], "x", label="Monte Carlo, hộp bao PHS")
    ax.semilogy(df["d"], df["p_domain_theory"], "s-", label=r"$\lambda(X_{PHS})/\lambda(X)$, $c_{best}=1.05c_{min}$")
    ax.semilogy(df["d"], df["p_domain_mc"], "+", label="Monte Carlo, miền [0,1]^d")
    ax.set_xlabel("Số chiều d")
    ax.set_ylabel("Xác suất mẫu đều rơi vào PHS")
    ax.legend(fontsize=7, frameon=False)
    fig.tight_layout()
    fig.savefig(out / "phs_probability.png", dpi=160)
    fig.savefig(out / "phs_probability.pdf")
    print(df.round(4).to_string(index=False))
    print(f"Đã lưu {out}")


if __name__ == "__main__":
    main()
