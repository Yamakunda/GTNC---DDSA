"""Kiểm tra kết quả benchmark trước khi phân tích, theo kiểu `make check-data` của repo Data Engineering.

Gói phụ trách: Gói A – nền tảng, tái lập.

Hai việc:
1. Kiểm tra tính đủ và tính đúng của từng thư mục results/<tên>/:
   - đủ 4 file: runs.parquet, events.parquet, meta.json, problems.json
   - số dòng == meta["n_jobs"], mỗi cặp (bài toán, planner) có đủ `runs` lần, không trùng (bài toán, planner, run)
   - mọi lần chạy có lời giải đều path_valid == True
   - chi phí không nhỏ hơn c* (sai số 1e-6) và không nhỏ hơn c_min
   - worker_stderr.log không có Traceback
2. Manifest SHA-256 (scripts/results.manifest): kết quả benchmark phụ thuộc thời gian nên chạy lại
   không ra cùng byte. Vì vậy manifest dùng để cả nhóm xác nhận đang phân tích CÙNG MỘT bản kết quả
   (bản gói A chạy ở ngày 3, chia sẻ qua 04_Ket_qua_chia_se/), không dùng để so hai lần chạy.

    python -m ipp.bench.check                     # kiểm tra mọi results/*/ và đối chiếu manifest nếu có
    python -m ipp.bench.check results/main        # chỉ một thư mục
    python -m ipp.bench.check --write results/main results/ablation   # gói A ghi manifest sau khi chốt
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

MANIFEST = Path("scripts/results.manifest")
REQUIRED = ["runs.parquet", "events.parquet", "meta.json", "problems.json"]
TOL = 1e-6


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def manifest_files(d: Path) -> list[Path]:
    return [d / f for f in ("runs.parquet", "events.parquet", "meta.json", "problems.json") if (d / f).exists()]


def check_dir(d: Path) -> list[str]:
    """Trả về danh sách lỗi; in OK/CẢNH BÁO cho từng mục."""
    errs: list[str] = []
    missing = [f for f in REQUIRED if not (d / f).exists()]
    if missing:
        # scaling/phs không phải benchmark: chỉ cần có file kết quả
        if not (d / "runs.parquet").exists() and any(d.glob("*.csv")):
            print(f"OK      {d}: thư mục phân tích ({len(list(d.glob('*')))} file), bỏ qua kiểm tra benchmark")
            return errs
        return [f"{d}: thiếu {', '.join(missing)}"]

    runs = pd.read_parquet(d / "runs.parquet")
    meta = json.load(open(d / "meta.json"))
    n_runs = int(meta.get("runs", 0))

    if "finished" not in meta:
        errs.append(f"{d}: meta.json không có 'finished' (lần chạy bị ngắt?)")
    if len(runs) != meta.get("n_jobs"):
        errs.append(f"{d}: runs.parquet có {len(runs)} dòng, meta n_jobs = {meta.get('n_jobs')}")

    dup = runs.duplicated(["problem", "planner", "run"]).sum()
    if dup:
        errs.append(f"{d}: {dup} dòng trùng (problem, planner, run)")

    counts = runs.groupby(["problem", "planner"]).size()
    short = counts[counts != n_runs]
    for (p, pl), c in short.items():
        errs.append(f"{d}: {p} / {pl} có {c} lần, cần {n_runs}")

    solved = runs[np.isfinite(runs["cost_final"])]
    bad_path = solved[solved["path_valid"] != True]  # noqa: E712
    if len(bad_path):
        errs.append(f"{d}: {len(bad_path)} lần chạy có đường đi không hợp lệ")

    cs = solved[np.isfinite(solved["c_star"])]
    below = cs[cs["cost_final"] < cs["c_star"] - TOL]
    if len(below):
        errs.append(f"{d}: {len(below)} lần chạy có chi phí < c* (c* sai hoặc kiểm tra va chạm sai)")
    below_min = solved[solved["cost_final"] < solved["c_min"] - TOL]
    if len(below_min):
        errs.append(f"{d}: {len(below_min)} lần chạy có chi phí < khoảng cách thẳng c_min")

    log = d / "worker_stderr.log"
    if log.exists() and "Traceback" in log.read_text(errors="ignore"):
        errs.append(f"{d}: worker_stderr.log có Traceback")

    if not errs:
        rate = len(solved) / max(len(runs), 1)
        print(f"OK      {d}: {len(runs)} lần chạy, {counts.size} cặp bài toán × planner × {n_runs} lần, "
              f"giải được {rate:.1%}, đường đi hợp lệ 100%, commit {str(meta.get('git_commit'))[:7]}")
    return errs


def write_manifest(dirs: list[Path]) -> None:
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# sha256  số_dòng  đường_dẫn   (sinh bởi: python -m ipp.bench.check --write ...)"]
    for d in dirs:
        for f in manifest_files(d):
            n = len(pd.read_parquet(f)) if f.suffix == ".parquet" else sum(1 for _ in open(f))
            lines.append(f"{sha256(f)}  {n}  {f.as_posix()}")
    MANIFEST.write_text("\n".join(lines) + "\n")
    print(f"đã ghi {MANIFEST} ({len(lines) - 1} file). Nhớ commit file này.")


def check_manifest(only: list[Path] | None) -> list[str]:
    if not MANIFEST.exists():
        print(f"(chưa có {MANIFEST}: bỏ qua đối chiếu manifest)")
        return []
    errs = []
    for line in MANIFEST.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        s, n, path = line.split(None, 2)
        p = Path(path)
        if only and not any(p.is_relative_to(o) for o in only):
            continue
        if not p.exists():
            errs.append(f"THIẾU   {path} (chép từ 04_Ket_qua_chia_se/)")
        elif sha256(p) != s:
            errs.append(f"LỆCH    {path}: khác bản đã chốt, đang dùng kết quả của lần chạy khác")
        else:
            print(f"OK      {path}")
    return errs


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Kiểm tra results/ trước khi phân tích")
    ap.add_argument("dirs", nargs="*", help="mặc định: mọi thư mục trong results/")
    ap.add_argument("--write", action="store_true", help="ghi scripts/results.manifest từ các thư mục đã cho")
    args = ap.parse_args(argv)

    dirs = [Path(x) for x in args.dirs] or sorted(p for p in Path("results").glob("*") if p.is_dir())
    if not dirs:
        sys.exit("Chưa có results/. Chạy make smoke hoặc chép từ 04_Ket_qua_chia_se/.")

    errs = []
    for d in dirs:
        errs += check_dir(d)
    if args.write:
        if errs:
            print("\n".join(errs))
            sys.exit("Không ghi manifest vì kết quả còn lỗi.")
        write_manifest(dirs)
        return
    errs += check_manifest(dirs if args.dirs else None)

    if errs:
        print("\n".join(errs))
        sys.exit(f"Kết quả KHÔNG đạt ({len(errs)} lỗi).")
    print("Kết quả đạt: đủ, hợp lệ và khớp manifest (nếu có).")


if __name__ == "__main__":
    main()
