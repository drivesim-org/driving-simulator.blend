#!/usr/bin/env python3
"""
DriveSim 3.0.0 Headless EGL Engine QA Renderer harness for Kassel sectors.

Invokes the real C++ DriveSim 3.0.0 engine (`kassel_qa_snapshot`) under a multi-slot
flock (`/tmp/drivesim_engine_qa_slot_{0..3}.lock`) with software llvmpipe OpenGL ES 3
(`EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=16`),
allowing up to 4 concurrent EGL jobs on the 72-core CPU.

CLI usage:
  render_engine_qa.py --cameras cameras.json [--summary summary.json]
                      [--map-dir DIR] [--assets-dir DIR] [--view-radius 1200]
                      [--quality high] [--binary PATH] [--slots 4] [--threads 16]

  render_engine_qa.py --cameras cameras.json --split 4 --out-dir shots/ [--summary summary.json]
      Split the JSON camera batch into up to N concurrent worker processes (one per EGL slot),
      each rendering a disjoint subset in one booted Game instance.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

DEFAULT_BINARY = "/home/user/Projects/drivesim/driving-simulator.cpp/build/kassel_qa_snapshot"
DEFAULT_MAP_DIR = "/home/user/.cache/drivesim-map"
DEFAULT_ASSETS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets"


def acquire_slot_lock(slots: int = 4, timeout_s: float = 1800.0):
    """Acquire one of `slots` global flock slots under /tmp/drivesim_engine_qa_slot_{i}.lock."""
    slots = max(1, int(slots))
    deadline = time.monotonic() + timeout_s
    while True:
        for idx in range(slots):
            lock_path = f"/tmp/drivesim_engine_qa_slot_{idx}.lock"
            fh = open(lock_path, "a+")
            try:
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                fh.seek(0)
                fh.truncate()
                fh.write(f"pid={os.getpid()} ts={time.time():.3f}\n")
                fh.flush()
                return idx, fh
            except BlockingIOError:
                fh.close()
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Timed out waiting for an EGL QA slot (0..{slots - 1})")
        time.sleep(0.25)


def release_slot_lock(fh):
    if fh is None:
        return
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    finally:
        fh.close()


def engine_env(threads: int = 16) -> dict[str, str]:
    env = os.environ.copy()
    env["EGL_PLATFORM"] = "surfaceless"
    env["LIBGL_ALWAYS_SOFTWARE"] = "1"
    env["GALLIUM_DRIVER"] = "llvmpipe"
    env["LP_NUM_THREADS"] = str(max(1, int(threads)))
    # Keep shader cache on ramdisk for fast startup
    if os.path.isdir("/dev/shm/antigravity-ramdisk-1000/cache/mesa_shader_cache"):
        env.setdefault("MESA_SHADER_CACHE_DIR", "/dev/shm/antigravity-ramdisk-1000/cache/mesa_shader_cache")
    return env


def run_engine_batch(
    cameras_json: str | Path,
    summary_path: str | Path | None = None,
    map_dir: str = DEFAULT_MAP_DIR,
    assets_dir: str = DEFAULT_ASSETS_DIR,
    view_radius: float = 1200.0,
    quality: str = "high",
    binary: str = DEFAULT_BINARY,
    slots: int = 4,
    threads: int = 16,
    timeout_s: float = 1800.0,
) -> subprocess.CompletedProcess:
    bin_path = Path(binary)
    if not bin_path.exists():
        raise FileNotFoundError(f"kassel_qa_snapshot binary not found: {bin_path}")

    slot_idx, lock_fh = acquire_slot_lock(slots=slots)
    try:
        cmd = [
            str(bin_path),
            "--cameras", str(cameras_json),
            "--map-dir", str(map_dir),
            "--assets-dir", str(assets_dir),
            "--view-radius", str(view_radius),
            "--quality", str(quality),
        ]
        if summary_path:
            cmd += ["--summary", str(summary_path)]
        return subprocess.run(cmd, env=engine_env(threads), capture_output=True, text=True, timeout=timeout_s)
    finally:
        release_slot_lock(lock_fh)


def run_parallel_split(
    cameras_json: str | Path,
    out_dir: str | Path,
    summary_path: str | Path | None = None,
    map_dir: str = DEFAULT_MAP_DIR,
    assets_dir: str = DEFAULT_ASSETS_DIR,
    view_radius: float = 1200.0,
    quality: str = "high",
    binary: str = DEFAULT_BINARY,
    split: int = 4,
    slots: int = 4,
    threads: int = 16,
    timeout_s: float = 1800.0,
) -> tuple[list[subprocess.CompletedProcess], dict | None]:
    """Split a cameras JSON across up to `split` slot-locked workers and merge summaries."""
    data = json.loads(Path(cameras_json).read_text(encoding="utf-8"))
    cams = data["cameras"] if isinstance(data, dict) and "cameras" in data else data
    if not isinstance(cams, list) or not cams:
        raise ValueError(f"No cameras found in {cameras_json}")

    out_dir_p = Path(out_dir)
    out_dir_p.mkdir(parents=True, exist_ok=True)
    n = min(max(1, int(split)), len(cams))
    buckets: list[list[dict]] = [[] for _ in range(n)]
    for i, cam in enumerate(cams):
        c = dict(cam)
        if c.get("out") and not os.path.isabs(str(c["out"])):
            c["out"] = str(out_dir_p / str(c["out"]))
        buckets[i % n].append(c)

    procs = []
    summaries = []
    tmp_dir = Path(tempfile.mkdtemp(prefix="drivesim_qa_split_"))
    try:
        for idx, bucket in enumerate(buckets):
            b_json = tmp_dir / f"batch_{idx}.json"
            b_sum = tmp_dir / f"summary_{idx}.json"
            b_json.write_text(json.dumps({"cameras": bucket}, indent=2), encoding="utf-8")
            p = subprocess.Popen(
                [
                    str(binary),
                    "--cameras", str(b_json),
                    "--map-dir", str(map_dir),
                    "--assets-dir", str(assets_dir),
                    "--view-radius", str(view_radius),
                    "--quality", str(quality),
                    "--summary", str(b_sum),
                ],
                env=engine_env(threads),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            procs.append((p, b_sum))

        results = []
        for p, b_sum in procs:
            stdout, stderr = p.communicate(timeout=timeout_s)
            cp = subprocess.CompletedProcess(p.args, p.returncode, stdout, stderr)
            results.append(cp)
            if b_sum.exists():
                try:
                    summaries.append(json.loads(b_sum.read_text(encoding="utf-8")))
                except Exception:
                    pass

        merged = None
        if summaries:
            merged = dict(summaries[0])
            merged_shots = []
            for s in summaries:
                merged_shots.extend(s.get("shots", []))
            order = {c.get("id", ""): i for i, c in enumerate(cams)}
            merged_shots.sort(key=lambda s: order.get(s.get("id", ""), 10**9))
            merged["shots"] = merged_shots
            if summary_path:
                Path(summary_path).parent.mkdir(parents=True, exist_ok=True)
                Path(summary_path).write_text(json.dumps(merged, indent=2), encoding="utf-8")
        return results, merged
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="DriveSim 3.0.0 headless EGL QA snapshot renderer")
    ap.add_argument("--cameras", required=True, help="Path to cameras JSON (array or {\"cameras\": [...]})")
    ap.add_argument("--summary", default=None, help="Output qa_shots_summary.json path")
    ap.add_argument("--map-dir", default=DEFAULT_MAP_DIR, help="Cached map directory (regions/he + tiles/)")
    ap.add_argument("--assets-dir", default=DEFAULT_ASSETS_DIR, help="game_assets directory (landmarks.json + GLBs)")
    ap.add_argument("--view-radius", type=float, default=1200.0, help="View radius in metres (up to 1800)")
    ap.add_argument("--quality", default="high", choices=["high", "ultra", "nomercy"], help="Graphics preset")
    ap.add_argument("--binary", default=DEFAULT_BINARY, help="Path to kassel_qa_snapshot binary")
    ap.add_argument("--slots", type=int, default=int(os.environ.get("DRIVESIM_EGL_SLOTS", "6")), help="Number of concurrent EGL slot locks (0..slots-1)")
    ap.add_argument("--threads", type=int, default=16, help="LP_NUM_THREADS for llvmpipe")
    ap.add_argument("--split", type=int, default=1, help="Split camera batch across N parallel EGL workers")
    ap.add_argument("--out-dir", default=None, help="Base output directory when splitting relative output paths")
    args = ap.parse_args()

    t0 = time.time()
    if args.split > 1:
        out_dir = args.out_dir or str(Path(args.cameras).resolve().parent / "engine_shots")
        results, merged = run_parallel_split(
            cameras_json=args.cameras,
            out_dir=out_dir,
            summary_path=args.summary,
            map_dir=args.map_dir,
            assets_dir=args.assets_dir,
            view_radius=args.view_radius,
            quality=args.quality,
            binary=args.binary,
            split=args.split,
            slots=args.slots,
            threads=args.threads,
        )
        rc = 0
        for cp in results:
            if cp.stdout:
                sys.stdout.write(cp.stdout)
            if cp.stderr:
                sys.stderr.write(cp.stderr)
            rc = rc or cp.returncode
        print(f"[render_engine_qa] split={args.split} done in {time.time() - t0:.1f}s (rc={rc})")
        if merged:
            print(f"[render_engine_qa] shots={len(merged.get('shots', []))} summary={args.summary}")
        return rc
    else:
        cp = run_engine_batch(
            cameras_json=args.cameras,
            summary_path=args.summary,
            map_dir=args.map_dir,
            assets_dir=args.assets_dir,
            view_radius=args.view_radius,
            quality=args.quality,
            binary=args.binary,
            slots=args.slots,
            threads=args.threads,
        )
        if cp.stdout:
            sys.stdout.write(cp.stdout)
        if cp.stderr:
            sys.stderr.write(cp.stderr)
        print(f"[render_engine_qa] done in {time.time() - t0:.1f}s (rc={cp.returncode})")
        return cp.returncode


if __name__ == "__main__":
    sys.exit(main())
