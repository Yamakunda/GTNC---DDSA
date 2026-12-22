"""Kiểm chứng phần lý thuyết informed sampling.

    python -m ipp.analysis.phs_check --out results/phs

1) Tỉ lệ chấp nhận khi lấy mẫu loại bỏ trong hộp bao sát PHS = zeta_d / 2^d (công thức so với Monte Carlo).
2) Xác suất một mẫu đều trong miền [0,1]^d rơi vào PHS khi c_best = 1.05 c_min (công thức so với Monte Carlo).
3) Kiểm tra sampler trực tiếp là đều: tỉ lệ mẫu nằm trong PHS co lại hệ số s phải bằng s^d.
4) Hộp bao song song trục TỌA ĐỘ khi PHS nằm chéo (start, goal trên đường chéo miền): tỉ lệ chấp nhận
   = lambda(PHS) / thể tích hộp, thấp hơn zeta_d / 2^d và tiến về 0 khi c_best -> c_min.
5) Thời gian mỗi mẫu của lấy mẫu trực tiếp và loại bỏ (phụ thuộc máy, ghi riêng vào phs_time.csv).
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ..geometry.world import BoxWorld  # noqa: E402
from ..sampling.informed import InformedSampler, PHSSampler, phs_volume, unit_ball_volume  # noqa: E402


def _f_hat(X, start, goal):
    return np.linalg.norm(X - start, axis=1) + np.linalg.norm(X - goal, axis=1)


def endpoints(d: int, diagonal: bool) -> tuple[np.ndarray, np.ndarray]:
    """Hai tiêu điểm cách nhau 0,8 quanh tâm miền [0,1]^d: song song trục x0 hoặc trên đường chéo."""
    u = np.full(d, 1 / np.sqrt(d)) if diagonal else np.eye(d)[0]
    return 0.5 - 0.4 * u, 0.5 + 0.4 * u


def box_accept_theory(S: PHSSampler, c_best: float) -> float:
    """lambda(PHS) / thể tích hộp bao song song trục tọa độ."""
    lo, hi = S.bounding_box(c_best)
    return phs_volume(c_best, S.c_min, S.d) / float(np.prod(hi - lo))


def run(dims=range(2, 11), n_mc=200_000, seed=0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rng_diag = np.random.default_rng(seed + 1)      # dòng riêng, để thêm mục 4 không làm đổi số liệu mục 1-3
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
        inside = _f_hat(X, start, goal) <= c_best
        # (2) miền [0,1]^d
        Y = rng.random((n_mc, d))
        inside_dom = _f_hat(Y, start, goal) <= c_best
        # (3) tính đều của sampler trực tiếp, hệ số co s = 0.5
        Z = np.array([S.sample(c_best, rng) for _ in range(min(n_mc, 20000))])
        U = np.linalg.solve(S.C, (Z - S.centre).T).T / S.radii(c_best)       # về hình cầu đơn vị
        frac_half = float((np.linalg.norm(U, axis=1) <= 0.5).mean())
        # (4) PHS nằm chéo, hộp bao vẫn song song trục tọa độ
        sd, gd = endpoints(d, diagonal=True)
        Sd = PHSSampler(sd, gd)
        W = rng_diag.uniform(*Sd.bounding_box(c_best), size=(n_mc, d))
        rows.append({
            "d": d,
            "accept_box_theory": unit_ball_volume(d) / 2 ** d,
            "accept_box_mc": float(inside.mean()),
            "p_domain_theory": min(phs_volume(c_best, S.c_min, d), 1.0),
            "p_domain_mc": float(inside_dom.mean()),
            "inner_half_theory": 0.5 ** d,
            "inner_half_mc": frac_half,
            "accept_diag_theory": box_accept_theory(Sd, c_best),
            "accept_diag_mc": float((_f_hat(W, sd, gd) <= c_best).mean()),
        })
    return pd.DataFrame(rows)


def sampling_time(dims=(2, 3, 4, 6, 8, 10), max_draws=60_000, n_max=4000, repeats=5, seed=0) -> pd.DataFrame:
    """Median (qua `repeats` lần) thời gian mỗi mẫu được nhận, micro giây. PHS nằm trọn trong miền."""
    rows = []
    for d in dims:
        for diagonal in (False, True):
            s, g = endpoints(d, diagonal)
            big = BoxWorld(np.full(d, -1.0), np.full(d, 2.0))
            for mode in ("direct", "rejection"):
                S = InformedSampler(big, s, g, mode)
                S.MAX_REJECT = 10 ** 9                              # đo lấy mẫu loại bỏ thuần túy
                c = 1.05 * S.phs.c_min
                p = 1.0 if mode == "direct" else box_accept_theory(S.phs, c)
                n = int(np.clip(max_draws / repeats * p, 20, n_max))
                rng, t = np.random.default_rng(seed), []
                for _ in range(repeats):
                    t0 = time.perf_counter()
                    for _ in range(n):
                        S.sample(c, rng)
                    t.append((time.perf_counter() - t0) / n * 1e6)
                rows.append({"d": d, "phs": "chéo" if diagonal else "song song trục", "mode": mode, "n": n * repeats,
                             "accept": S.accepted / S.attempts, "us_per_sample": float(np.median(t))})
    return pd.DataFrame(rows)


def plot_probability(df: pd.DataFrame, out: Path) -> None:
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
    plt.close(fig)


def plot_time(t: pd.DataFrame, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(5, 3.2))
    for (mode, phs), g in t.groupby(["mode", "phs"], sort=False):
        name = "Trực tiếp" if mode == "direct" else "Loại bỏ"
        ax.semilogy(g["d"], g["us_per_sample"], ("o" if mode == "direct" else "s") + ("--" if phs == "chéo" else "-"),
                    color="#2a6fdb" if mode == "direct" else "#e4572e", label=f"{name}, PHS {phs}")
    ax.set_xlabel("Số chiều d")
    ax.set_ylabel("Thời gian mỗi mẫu (µs)")
    ax.legend(fontsize=7, frameon=False, handlelength=3.5)
    fig.tight_layout()
    fig.savefig(out / "phs_time.png", dpi=160)
    fig.savefig(out / "phs_time.pdf")
    plt.close(fig)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/phs")
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    df = run()
    df.to_csv(out / "phs_check.csv", index=False)
    df.round(5).to_latex(out / "phs_check.tex", index=False, escape=True)
    plot_probability(df, out)
    t = sampling_time()
    t.to_csv(out / "phs_time.csv", index=False)
    plot_time(t, out)
    print(df.round(4).to_string(index=False))
    print(t.round(4).to_string(index=False))
    print(f"Đã lưu {out}")


if __name__ == "__main__":
    main()
