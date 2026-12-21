"""Chạy benchmark theo file config YAML, song song nhiều tiến trình.

Gói phụ trách: Gói A – nền tảng, tích hợp

Ví dụ:
    python -m ipp.bench.run configs/smoke.yaml --jobs 2
    python -m ipp.bench.run configs/main.yaml --jobs 8

Đầu ra trong results/<name>/:
    runs.parquet    một dòng cho mỗi lần chạy (planner, bài toán, seed, thời gian tới lời giải đầu, chi phí cuối, ...)
    events.parquet  các sự kiện cost-time của mọi lần chạy
    problems.json   hình học của các bài toán (để vẽ)
    meta.json       cấu hình máy, phiên bản thư viện, config, thời gian chạy

Mỗi lần chạy dùng một tiến trình mới (maxtasksperchild=1), vì hai lý do:
- bộ nhớ đỉnh do hệ điều hành ghi là của cả đời tiến trình; dùng lại tiến trình thì lần sau dính đỉnh của lần trước;
- OMPL chỉ cho đặt seed một lần mỗi tiến trình, nên phải có tiến trình riêng thì mỗi lần chạy mới có seed riêng.
Thứ tự job được xáo trộn (seed cố định) để máy nóng lên hoặc bận giữa chừng không dồn vào một planner.
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import platform
import random
import subprocess
import sys
import time
from multiprocessing import get_context
from pathlib import Path

import pandas as pd
import yaml

from ..planners import make_planner
from ..problems import make_problem


# ------------------------------------------------------------------ config
def expand(spec: dict) -> list[dict]:
    """{'kind': 'singlebox', 'd': [2, 3]} -> [{'kind': 'singlebox', 'd': 2}, {'kind': 'singlebox', 'd': 3}]."""
    keys = [k for k, v in spec.items() if isinstance(v, list)]
    if not keys:
        return [dict(spec)]
    out = []
    for combo in itertools.product(*[spec[k] for k in keys]):
        s = dict(spec)
        s.update(dict(zip(keys, combo)))
        out.append(s)
    return out


def budget_for(cfg: dict, d: int) -> float:
    b = cfg["budget"]
    if isinstance(b, dict):
        return float(b.get(d, b.get(str(d), max(b.values()))))
    return float(b)


# ------------------------------------------------------------------ worker
def _worker_init(log_path: str) -> None:
    # nanobind (OMPL) in cảnh báo "leaked instances" khi tiến trình thoát: đẩy stderr vào file log
    fd = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    os.dup2(fd, 2)


def peak_rss_mb() -> float:
    """Bộ nhớ RAM đỉnh (MB) của tiến trình từ lúc khởi động, gồm cả phần C++ của OMPL. Không có trên Windows: NaN."""
    try:
        # Linux: dùng VmHWM, vì ru_maxrss của tiến trình con thừa hưởng đỉnh của tiến trình cha qua fork + exec
        with open("/proc/self/status") as f:
            return next(float(line.split()[1]) / 1024 for line in f if line.startswith("VmHWM"))
    except (OSError, StopIteration):
        pass
    try:
        import resource
    except ImportError:
        return float("nan")
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return rss / 2 ** 20 if sys.platform == "darwin" else rss / 2 ** 10       # macOS: byte, hệ khác: KB


def _warm_up(planner_spec: dict) -> None:
    """Nạp sẵn thư viện và chạy nháp vài vòng, để chi phí khởi động không lẫn vào thời gian và bộ nhớ đo được."""
    make_planner({"cls": "informed_rrt_star"}).solve(make_problem({"kind": "singlebox", "d": 2}), 1.0, 0, 300)
    if planner_spec["cls"] == "ompl":
        from ompl import base, geometric, util  # noqa: F401


def run_job(job: dict) -> tuple[dict, list[dict]]:
    # nhận bài toán đã dựng sẵn: tính c* ngay trong tiến trình này sẽ đẩy đỉnh nền lên và che bộ nhớ của planner
    problem = job["problem"].fresh()
    planner = make_planner(dict(job["planner_spec"]))
    _warm_up(job["planner_spec"])
    mem_base = peak_rss_mb()
    res = planner.solve(problem, job["budget"], job["seed"], job.get("max_iters"))
    mem_peak = peak_rss_mb()
    row = res.summary()
    row.update({
        "problem": problem.name, "planner": job["planner_label"], "run": job["run"],
        "d": problem.d, "budget": job["budget"], "c_star": problem.c_star, "c_min": problem.c_min,
        "mem_peak_mb": mem_peak, "mem_solve_mb": mem_peak - mem_base,      # đỉnh cả tiến trình; phần tăng do planner
    })
    ev = [dict(e.as_dict(), problem=problem.name, planner=job["planner_label"], run=job["run"])
          for e in res.events]
    return row, ev


# --------------------------------------------------------------------- meta
def collect_meta(cfg: dict) -> dict:
    def ver(mod):
        try:
            m = __import__(mod)
            return getattr(m, "__version__", "?")
        except Exception:
            return None
    try:
        from importlib.metadata import version
        ompl_v = version("ompl")
    except Exception:
        ompl_v = None
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        commit = None
    cpu = platform.processor() or platform.machine()
    if sys.platform == "darwin":
        try:
            cpu = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"]).decode().strip()
        except Exception:
            pass
    elif os.path.exists("/proc/cpuinfo"):
        for line in open("/proc/cpuinfo"):
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    try:
        ram_gb = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30
    except (AttributeError, ValueError, OSError):
        ram_gb = None
    return {
        "python": sys.version, "platform": platform.platform(), "cpu": cpu, "n_cpu": os.cpu_count(), "ram_gb": ram_gb,
        "numpy": ver("numpy"), "scipy": ver("scipy"), "pandas": ver("pandas"), "ompl": ompl_v,
        "git_commit": commit, "config": cfg,
    }


# ---------------------------------------------------------------------- main
def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Chạy benchmark")
    ap.add_argument("config")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--runs", type=int, default=None, help="ghi đè số lần chạy")
    ap.add_argument("--budget-scale", type=float, default=1.0, help="nhân ngân sách thời gian (chạy thử nhanh)")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)

    cfg = yaml.safe_load(open(args.config))
    name = cfg.get("name", Path(args.config).stem)
    out = Path(args.out or f"results/{name}")
    out.mkdir(parents=True, exist_ok=True)
    runs = args.runs or cfg.get("runs", 50)
    seed_base = cfg.get("seed_base", 100)

    problem_specs = [s for p in cfg["problems"] for s in expand(p)]
    planner_specs = cfg["planners"]
    problems_json = {}
    jobs = []
    for ps in problem_specs:
        prob = make_problem(ps)
        problems_json[prob.name] = {"spec": ps, "world": prob.world.to_dict(), "start": prob.start.tolist(),
                                    "goal": prob.goal.tolist(), "c_star": prob.c_star}
        budget = budget_for(cfg, prob.d) * args.budget_scale
        for ls in planner_specs:
            label = ls.get("name") or ls.get("label") or ls["cls"]
            for r in range(runs):
                jobs.append({"problem": prob, "planner_spec": ls,
                             "planner_label": label, "run": r, "seed": seed_base + r,
                             "budget": budget, "max_iters": cfg.get("max_iters")})
    json.dump(problems_json, open(out / "problems.json", "w"), indent=1)
    meta = collect_meta(cfg)
    meta.update({"n_jobs": len(jobs), "runs": runs, "jobs_parallel": args.jobs, "started": time.strftime("%Y-%m-%d %H:%M:%S")})
    est = sum(j["budget"] for j in jobs) / max(args.jobs, 1)
    print(f"[{name}] {len(problem_specs)} bài toán x {len(planner_specs)} planner x {runs} lần = {len(jobs)} job; "
          f"ước tính tối đa {est / 60:.1f} phút với {args.jobs} tiến trình", flush=True)

    random.Random(0).shuffle(jobs)
    rows, events = [], []
    t0 = time.time()
    ctx = get_context("spawn")
    with ctx.Pool(args.jobs, initializer=_worker_init, initargs=(str(out / "worker_stderr.log"),),
                  maxtasksperchild=1) as pool:
        for k, (row, ev) in enumerate(pool.imap_unordered(run_job, jobs, chunksize=1), 1):
            rows.append(row)
            events.extend(ev)
            if k % max(1, len(jobs) // 20) == 0 or k == len(jobs):
                print(f"  {k}/{len(jobs)} job xong, {time.time() - t0:.0f} s", flush=True)

    runs_df = pd.DataFrame(rows).sort_values(["problem", "planner", "run"])
    ev_df = pd.DataFrame(events)
    runs_df.to_parquet(out / "runs.parquet", index=False)
    ev_df.to_parquet(out / "events.parquet", index=False)
    meta.update({"finished": time.strftime("%Y-%m-%d %H:%M:%S"), "elapsed_s": time.time() - t0})
    json.dump(meta, open(out / "meta.json", "w"), indent=1, default=str)
    bad = runs_df[runs_df["path_valid"] == False]  # noqa: E712
    if len(bad):
        print(f"CẢNH BÁO: {len(bad)} lần chạy trả về đường đi không hợp lệ", flush=True)
    print(f"Đã lưu {out}/runs.parquet ({len(runs_df)} dòng), events.parquet ({len(ev_df)} dòng)")


if __name__ == "__main__":
    main()
