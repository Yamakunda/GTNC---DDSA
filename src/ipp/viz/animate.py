"""Animation cho video: cây RRT* / Informed RRT* lớn dần và ellipsoid informed co lại (2D).

Gói phụ trách: Gói C – Informed RRT*, lý thuyết - phần ellipsoid; Gói B – RRT*, kd-tree dùng chung cho cây RRT*.

    python -m ipp.viz.animate --planner informed --problem clutter --out video/irrt_clutter.mp4
    python -m ipp.viz.animate --planner rrt --problem box --out video/rrt_box.gif

Cần ffmpeg cho .mp4 (macOS: brew install ffmpeg); .gif chỉ cần Pillow.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import animation  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402
from matplotlib.patches import Ellipse, Rectangle  # noqa: E402

from ..planners import InformedRRTStar, RRTStar  # noqa: E402
from ..problems import clutter_2d, single_box_nd, wall_gap_2d  # noqa: E402


def _tree_path(X, parent, goal):
    gi = np.flatnonzero(np.all(np.abs(X - goal) < 1e-12, axis=1))
    if not len(gi):
        return None
    idx = [int(gi[0])]
    while parent[idx[-1]] >= 0:
        idx.append(int(parent[idx[-1]]))
    return X[idx[::-1]]


def make_animation(planner_kind="informed", problem_kind="clutter", iters=6000, every=100, seed=1,
                   out="video/anim.gif", fps=12):
    prob = {"clutter": lambda: clutter_2d(100), "box": lambda: single_box_nd(2),
            "wall": lambda: wall_gap_2d(0.02)}[problem_kind]()
    pl = InformedRRTStar() if planner_kind == "informed" else RRTStar()
    res = pl.solve(prob.fresh(), 1e9, seed, max_iters=iters, snapshot_every=every)
    snaps = res.extra["snapshots"]

    fig, ax = plt.subplots(figsize=(5, 5))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for lo, hi in zip(prob.world.box_lo, prob.world.box_hi):
        ax.add_patch(Rectangle(lo, *(hi - lo), color="#555", lw=0))
    ax.plot(*prob.start, "o", color="#29a36a", ms=7, zorder=5)
    ax.plot(*prob.goal, "*", color="#2a6fdb", ms=12, zorder=5)
    lc = LineCollection([], colors="#9bb7e0", linewidths=0.5)
    ax.add_collection(lc)
    (path_line,) = ax.plot([], [], "-", color="#e4572e", lw=2, zorder=4)
    centre = (prob.start + prob.goal) / 2
    angle = np.degrees(np.arctan2(*(prob.goal - prob.start)[::-1]))
    ell = Ellipse(centre, 0, 0, angle=angle, fill=False, ls="--", color="#8e5bd8", lw=1.2)
    ax.add_patch(ell)
    title = ax.set_title("")

    def update(k):
        it, X, P, cb = snaps[k]
        segs = [(X[P[i]], X[i]) for i in range(1, len(X))]
        lc.set_segments(segs)
        path = _tree_path(X, P, prob.goal)
        if path is not None:
            path_line.set_data(path[:, 0], path[:, 1])
        if np.isfinite(cb) and planner_kind == "informed":
            ell.set_width(cb)
            ell.set_height(np.sqrt(max(cb ** 2 - prob.c_min ** 2, 0)))
        gap = f", gap {100 * (cb / prob.c_star - 1):.2f}%" if np.isfinite(cb) else ""
        title.set_text(f"{pl.name} - vòng {it}, {len(X)} đỉnh, c_best = {cb:.4f}{gap}")
        title.set_fontsize(8)
        return lc, path_line, ell, title

    ani = animation.FuncAnimation(fig, update, frames=len(snaps), blit=False)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix == ".mp4":
        ani.save(out, writer=animation.FFMpegWriter(fps=fps, bitrate=1800), dpi=160)
    else:
        ani.save(out, writer=animation.PillowWriter(fps=fps), dpi=100)
    plt.close(fig)
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--planner", choices=["informed", "rrt"], default="informed")
    ap.add_argument("--problem", choices=["clutter", "box", "wall"], default="clutter")
    ap.add_argument("--iters", type=int, default=6000)
    ap.add_argument("--every", type=int, default=100)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="video/anim.gif")
    a = ap.parse_args(argv)
    print(make_animation(a.planner, a.problem, a.iters, a.every, a.seed, a.out))


if __name__ == "__main__":
    main()
