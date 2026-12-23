"""Mục 6.3: informed sampling trên tay máy Panda 7 bậc tự do (MotionBenchMaker), dùng planner của VAMP.

    python -m ipp.bench.vamp_mbm run       # tải bài toán, chạy, ghi results/vamp/
    python -m ipp.bench.vamp_mbm figures   # bảng, kiểm định, hình trong figures/vamp/

VAMP (Thomason et al. 2024) kiểm tra va chạm bằng SIMD, viết bằng C++. Trên macOS phải biên dịch từ nguồn, xem
goi/A/README.md. Bài toán lấy từ repo VAMP, cố định theo commit VAMP_COMMIT.

Câu hỏi: khi kiểm tra va chạm rẻ đi, lấy mẫu informed còn giúp gì ở d = 7 không? AORRTC của VAMP có cờ use_phs (lấy
mẫu trong prolate hyperspheroid), nên so được cùng một planner khi bật và tắt informed sampling:
  - cùng 10^4 vòng lặp: lợi ích của mỗi vòng;
  - bản có PHS ở 10^4 vòng với bản không PHS ở 10^5 vòng: bản không PHS được chạy nhiều vòng hơn hẳn.
VAMP không có ngân sách thời gian, nên ngân sách là số vòng lặp và thời gian được đo kèm.
c* của các bài toán này không biết được: chi phí được so với chi phí tốt nhất mọi lần chạy tìm được trên bài toán đó.
"""
from __future__ import annotations

import argparse
import io
import json
import platform
import re
import tarfile
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

VAMP_COMMIT = "7a5052da0565ac17825af217ea82978ad46b28f6"
PROBLEMS_URL = f"https://raw.githubusercontent.com/KavrakiLab/vamp/{VAMP_COMMIT}/resources/panda/problems.tar.bz2"
SETS = ["table_pick", "table_under_pick", "box", "bookshelf_small", "bookshelf_tall", "bookshelf_thin", "cage"]
PER_SET = 10        # 10 bài toán hợp lệ đầu tiên của mỗi bộ
SEEDS = 3           # số dãy Halton khác nhau cho mỗi bài toán (xorshift của VAMP không chạy trên ARM)
SKIP = 1_000_003

VARIANTS = [
    ("RRT-Connect", "rrtc", {}, None),
    ("AORRTC, PHS, 10^4", "aorrtc", {"use_phs": True}, 10_000),
    ("AORRTC, không PHS, 10^4", "aorrtc", {"use_phs": False}, 10_000),
    ("AORRTC, không PHS, 10^5", "aorrtc", {"use_phs": False}, 100_000),
    ("FCIT*, 10^4", "fcit", {"optimize": True}, 10_000),
]
REF = "AORRTC, PHS, 10^4"
COMPARE = [(REF, "AORRTC, không PHS, 10^4"), (REF, "AORRTC, không PHS, 10^5"), (REF, "FCIT*, 10^4")]


def _pose(tf: dict) -> np.ndarray:
    from vamp.transformations import quaternion_matrix, translation_matrix
    return translation_matrix(tf["position"]) @ quaternion_matrix(tf["orientation"])


def _scene(data: dict) -> dict:
    """Cảnh MoveIt (YAML) -> dict cho vamp.problem_dict_to_vamp; theo resources/problem_tar_to_pkl_json.py của VAMP."""
    from vamp.transformations import euler_from_matrix, translation_from_matrix
    objs = {"sphere": [], "cylinder": [], "box": []}
    for co in data["world"]["collision_objects"]:
        prim = co["primitives"][0]
        pose = (_pose(co["pose"]) if "pose" in co else np.eye(4)) @ _pose(co["primitive_poses"][0])
        o = {"name": co["id"], "position": translation_from_matrix(pose).tolist(),
             "orientation_euler_xyz": euler_from_matrix(pose)}
        dims = prim["dimensions"]
        if prim["type"] == "sphere":
            o["radius"] = dims[0]
        elif prim["type"] == "cylinder":
            o.update(length=dims[0], radius=dims[1])
        else:
            o["half_extents"] = [x / 2 for x in dims]
        objs[prim["type"]].append(o)
    return objs


def _request(data: dict, joints: list) -> dict:
    js = data["start_state"]["joint_state"]
    goal = {c["joint_name"]: c["position"] for c in data["goal_constraints"][0]["joint_constraints"]}
    return {"start": [js["position"][js["name"].index(j)] for j in joints], "goal": [goal[j] for j in joints]}


def load_problems(cache: Path) -> dict:
    """{bộ: [bài toán]}; mỗi bài toán có start, goal, các vật cản và cờ valid (start, goal không va chạm)."""
    import vamp
    import yaml
    tarball = cache / "problems.tar.bz2"
    if not tarball.exists():
        cache.mkdir(parents=True, exist_ok=True)
        tarball.write_bytes(urllib.request.urlopen(PROBLEMS_URL, timeout=60).read())
    joints = vamp.panda.joint_names()
    parts: dict = {}
    with tarfile.open(tarball, "r:bz2") as tar:
        for m in tar.getmembers():
            if not m.isfile():
                continue
            _, folder, fname = m.name.split("/")
            data = yaml.load(io.BytesIO(tar.extractfile(m).read()), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
            p = parts.setdefault((folder.replace("_panda", ""), int(re.findall(r"\d+", fname)[0])), {})
            p.update(_scene(data) if "scene" in fname else _request(data, joints))
    out: dict = {}
    for (name, idx), p in sorted(parts.items()):
        p.update(problem=name, index=idx)
        env = vamp.problem_dict_to_vamp(p)
        p["valid"] = bool(vamp.panda.validate(p["start"], env) and vamp.panda.validate(p["goal"], env))
        out.setdefault(name, []).append(p)
    return out


def _solve(p: dict, env, cls: str, kw: dict, iters: int | None, seed: int) -> dict:
    import vamp
    _, plan, settings, _ = vamp.configure_robot_and_planner_with_kwargs("panda", cls, **kw)
    if iters is not None:
        settings.max_iterations = settings.max_samples = iters
    rng = vamp.panda.halton()
    rng.skip(seed * SKIP)
    r = plan(p["start"], p["goal"], env, settings, rng)
    ok = bool(r.solved)
    path = r.path.numpy() if ok else None
    valid = ok and bool(r.path.validate(env)) and np.allclose(path[0], p["start"], atol=1e-4) \
        and np.allclose(path[-1], p["goal"], atol=1e-4)
    return {"solved": ok, "valid": valid, "cost": float(r.path.cost()) if ok else np.inf,
            "time_ms": r.nanoseconds / 1e6, "iterations": int(r.iterations)}


def run(out: Path) -> None:
    import contextlib
    import os

    import vamp
    problems = load_problems(out)
    rows, t0 = [], time.perf_counter()
    for name in SETS:
        chosen = [p for p in problems[name] if p["valid"]][:PER_SET]
        for p in chosen:
            env = vamp.problem_dict_to_vamp(p)
            for seed in range(SEEDS):
                for label, cls, kw, iters in VARIANTS:
                    with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):   # VAMP in "Setting planner"
                        r = _solve(p, env, cls, kw, iters, seed)
                    rows.append({"set": name, "index": p["index"], "seed": seed, "planner": label, **r})
        print(f"  {name}: xong, {time.perf_counter() - t0:.0f} s", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(out / "runs.csv", index=False)
    meta = {"vamp_commit": VAMP_COMMIT, "per_set": PER_SET, "seeds": SEEDS, "variants": [v[0] for v in VARIANTS],
            "machine": platform.platform(), "processor": platform.processor(), "python": platform.python_version(),
            "numpy": np.__version__, "seconds": round(time.perf_counter() - t0, 1)}
    (out / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Đã lưu {out}/runs.csv ({len(df)} lần chạy, giải được {100 * df['solved'].mean():.1f}%, "
          f"hợp lệ {100 * df.loc[df['solved'], 'valid'].mean():.1f}%)")


def add_ratio(df: pd.DataFrame) -> pd.DataFrame:
    """Chi phí so với chi phí tốt nhất đã biết của bài toán (mọi planner, mọi seed): ratio = cost / c_best_known.

    Đường không qua kiểm tra của chính VAMP (Path.validate, va chạm từng đoạn, đúng điểm đầu và cuối) được tính như
    chưa giải: chi phí vô hạn. AORRTC trả về vài đường như vậy sau bước làm mượt; xem mục 6.3.
    """
    df = df.copy()
    df.loc[~df["valid"].astype(bool), "cost"] = np.inf
    best = df.groupby(["set", "index"])["cost"].transform("min")
    df["ratio"] = df["cost"] / best
    return df


def paired_tests(df: pd.DataFrame, alpha: float = 0.05) -> pd.DataFrame:
    """Wilcoxon ghép cặp theo (bài toán, seed) trên ratio và thời gian; Holm trên mọi phép so của một đại lượng."""
    from statsmodels.stats.multitest import multipletests

    from ..analysis.stats import a12, paired_p, quartiles
    rows = []
    for metric in ("ratio", "time_ms"):
        block = []
        for name, g in df.groupby("set", sort=False):
            w = g.pivot_table(index=["index", "seed"], columns="planner", values=metric, aggfunc="first")
            for a, b in COMPARE:
                x, y = w[a].to_numpy(float), w[b].to_numpy(float)
                big = np.nanmax(np.concatenate([x[np.isfinite(x)], y[np.isfinite(y)], [1.0]])) * 10
                xs, ys = np.where(np.isfinite(x), x, big), np.where(np.isfinite(y), y, big)   # chưa giải = tệ nhất
                block.append({"metric": metric, "set": name, "A": a, "B": b, "median_A": quartiles(x)[1],
                              "median_B": quartiles(y)[1], "n": len(x), "p": paired_p(xs, ys), "A12": a12(xs, ys)})
        rej, ph, _, _ = multipletests([r["p"] for r in block], alpha=alpha, method="holm")
        for r, h, j in zip(block, ph, rej):
            r.update(p_holm=float(h), significant=bool(j), better=(r["A"] if r["A12"] < 0.5 else r["B"]) if j else "-")
        rows += block
    return pd.DataFrame(rows)


def summary(df: pd.DataFrame) -> pd.DataFrame:
    from ..analysis.stats import quartiles
    rows = []
    for (name, plan), g in df.groupby(["set", "planner"], sort=False):
        q1, med, q3 = quartiles(g["ratio"])
        rows.append({"set": name, "planner": plan, "n": len(g), "solved": float(g["solved"].mean()),
                     "success": float(g["valid"].mean()),            # có đường VÀ đường hợp lệ
                     "time_ms_med": float(g["time_ms"].median()), "ratio_q1": q1, "ratio_med": med, "ratio_q3": q3})
    return pd.DataFrame(rows)


def _num(v: float, digits: int) -> str:
    if not np.isfinite(v):
        return r"$\infty$" if np.isinf(v) else "--"
    return f"{v:,.{digits}f}".replace(",", "\0").replace(".", "{,}").replace("\0", ".")


def write_tex(summ: pd.DataFrame, path: Path) -> None:
    """Gộp mọi bộ bài toán: mỗi biến thể một dòng, median của các median theo bộ."""
    lines = [r"\begin{tabular}{lrrr}", r"\toprule",
             r"Planner & Đường hợp lệ (\%) & Thời gian (ms) & Chi phí / tốt nhất đã biết \\", r"\midrule"]
    for plan in [v[0] for v in VARIANTS]:
        g = summ[summ["planner"] == plan]
        lines.append(" & ".join([plan.replace("^4", "$^4$").replace("^5", "$^5$"),
                                 _num(100 * (g["success"] * g["n"]).sum() / g["n"].sum(), 1),
                                 _num(g["time_ms_med"].median(), 1), _num(g["ratio_med"].median(), 3)]) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def plot(summ: pd.DataFrame, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    style = {"RRT-Connect": ("#6b6b6b", "v"), "AORRTC, PHS, 10^4": ("#2a6fdb", "o"),
             "AORRTC, không PHS, 10^4": ("#e4572e", "s"), "AORRTC, không PHS, 10^5": ("#e4572e", "D"),
             "FCIT*, 10^4": ("#29a36a", "^")}
    fig, axes = plt.subplots(1, len(SETS), figsize=(13, 2.6), sharey=True)
    for ax, name in zip(axes, SETS):
        g = summ[summ["set"] == name].set_index("planner")
        for plan, (col, mk) in style.items():
            r = g.loc[plan]
            ax.errorbar(r["time_ms_med"], 100 * (r["ratio_med"] - 1),
                        yerr=[[100 * (r["ratio_med"] - r["ratio_q1"])], [100 * (r["ratio_q3"] - r["ratio_med"])]],
                        fmt=mk, color=col, mfc=col if "không" not in plan else "white", ms=5, lw=1, capsize=2,
                        label=plan.replace("^4", "$^4$").replace("^5", "$^5$"))
        ax.set_xscale("log")
        ax.set_yscale("symlog", linthresh=0.1)       # 0 = bằng tốt nhất đã biết; chênh 0,2% và 100% cùng thấy được
        ax.set_yticks([0, 0.1, 1, 10, 100], ["0", "0,1", "1", "10", "100"])
        ax.set_ylim(-0.02, 400)
        ax.set_title(name, fontsize=8)
        ax.tick_params(labelsize=7)
        ax.grid(color="#e6e6e6", lw=0.6)
    axes[0].set_ylabel("Chi phí vượt tốt nhất đã biết (%)\nmedian, IQR, thang symlog", fontsize=8)
    fig.supxlabel("Thời gian lập kế hoạch, median (ms, thang log)", fontsize=8)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=5, fontsize=7.5, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    for ext in ("pdf", "png"):
        fig.savefig(path.with_suffix(f".{ext}"), dpi=160)
    plt.close(fig)


def figures(res: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    df = add_ratio(pd.read_csv(res / "runs.csv"))
    summ = summary(df)
    tests = paired_tests(df)
    summ.to_csv(out / "vamp_summary.csv", index=False)
    tests.to_csv(out / "vamp_tests.csv", index=False)
    write_tex(summ, out / "vamp_summary.tex")
    plot(summ, out / "vamp_cost_time")
    print(summ.round(4).to_string(index=False))
    print(tests[["metric", "set", "B", "median_A", "median_B", "p_holm", "A12", "better"]].round(4).to_string(index=False))
    print(f"Đã lưu {out}")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "figures"])
    ap.add_argument("--results", default="results/vamp")
    ap.add_argument("--out", default="figures/vamp")
    a = ap.parse_args(argv)
    run(Path(a.results)) if a.cmd == "run" else figures(Path(a.results), Path(a.out))


if __name__ == "__main__":
    main()
