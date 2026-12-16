#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Find candidate arterial edge sites on the 2m FSB material grid:
  - Terracotta-red cycleway strips on GM_VERGE (mat 9) runs (width >= 1.7m, len >= 24m)
  - Guardrail corridors along sidewalk/verge outer edges (len >= 16m)
  - Dual-carriageway median gaps (asphalt | non-asphalt 1.6..6m | asphalt)
Writes sites_candidates.json to scratch/qa_arterial_edges.
Strictly ASCII / English.
"""

import json
import math
import os
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"
GX0, GX1, GZ0, GZ1, RES = -460.0, 1260.0, -820.0, 345.0, 2.0


def load_grid():
    return np.load(os.path.join(OUT_DIR, "fsb_mat_grid_2m.npy"))


def find_runs_horizontal(row, mats):
    """Return list of (mat, i0, i1) runs for mats in set."""
    H, W = len(row), row.shape[0]
    runs = []
    cur = int(row[0]); st = 0
    for i in range(1, W):
        m = int(row[i])
        if m != cur:
            if cur in mats and (i - st) >= 1:
                runs.append((cur, st, i))
            cur = m; st = i
    if cur in mats and (W - st) >= 1:
        runs.append((cur, st, W))
    return runs


def analyze_corridor(grid, name, x0, x1, z0, z1):
    ix0 = max(0, int((x0 - GX0) / RES))
    ix1 = min(grid.shape[1], int((x1 - GX0) / RES))
    iz0 = max(0, int((z0 - GZ0) / RES))
    iz1 = min(grid.shape[0], int((z1 - GZ0) / RES))
    sub = grid[iz0:iz1, ix0:ix1]
    H, W = sub.shape
    # Find vertical strips of mat 9 (verge) flanked by asphalt on one side (NS roads)
    print(f"\n=== CORRIDOR {name} x=[{x0},{x1}] z=[{z0},{z1}] ===")
    # Track single-column vertical runs of non-asphalt strips (mat 9 / 7) bounded by asphalt
    # Actually better: for each row, find segments of mat 9 between asphalt and non-asphalt
    # Print summary of mat 9 strips width>=2 within 3m of asphalt
    strip_map = np.zeros_like(sub, dtype=np.uint8)
    for j in range(H):
        row = sub[j]
        # asphalt mask and mat9 mask
        a = (row == 0)
        v = (row == 9)
        # dilate asphalt by 2 cells (4m)
        ad = a.copy()
        ad[1:] |= a[:-1]; ad[:-1] |= a[1:]
        ad[2:] |= a[:-2]; ad[:-2] |= a[2:]
        strip_map[j] = (v & ad).astype(np.uint8)
    # connected vertical strips: find columns/segments
    # Print coarse map of strip_map (step 4m)
    step = max(1, int(round(8.0 / RES)))
    lines = []
    for j in range(0, H, step):
        z = z0 + j * RES
        row_s = ""
        for i in range(0, W, step):
            blk = sub[j:j + step, i:i + step]
            sb = strip_map[j:j + step, i:i + step]
            if sb.mean() > 0.35:
                row_s += "v"
            elif (blk == 0).mean() > 0.35:
                row_s += "="
            elif (blk == 7).mean() > 0.35:
                row_s += ":"
            elif (blk == 8).mean() > 0.2:
                row_s += "k"
            elif (blk == 9).mean() > 0.35:
                row_s += "."
            elif (blk == 2).mean() > 0.35:
                row_s += "p"
            elif (blk == 12).mean() > 0.35:
                row_s += "c"
            elif (blk == 255).mean() > 0.5:
                row_s += " "
            else:
                row_s += "?"
        lines.append((z, row_s))
    # print header x every 5 steps
    hdr1 = "       " + "".join(str(int((x0 + k * step * RES) // 100) % 10) if (k % 5 == 0) else " " for k in range(len(lines[0][1])))
    hdr2 = "       " + "".join(str(int((x0 + k * step * RES) // 10) % 10) if (k % 5 == 0) else " " for k in range(len(lines[0][1])))
    print(hdr1); print(hdr2)
    for z, rs in lines:
        print(f"z={z:5.0f} {rs}")


def main():
    g = load_grid()
    analyze_corridor(g, "NORDHOFF", 1030, 1250, -640, -330)
    analyze_corridor(g, "BIRKENALLEE_KIRCHBAUNAER", 900, 1130, -360, -140)
    analyze_corridor(g, "ALTENRITTER_EAST", 640, 1250, -720, -570)
    analyze_corridor(g, "FEA", 180, 790, -400, -210)


if __name__ == "__main__":
    main()
