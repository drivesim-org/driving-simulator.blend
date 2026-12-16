#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analyze the 12-tile FSB GM_ASPHALT network and existing marks20 across the red-zone
to map exact arterial centerlines, lane widths, junction approaches, and roundabouts.
Strictly ASCII / English (zero Cyrillic).
"""
import json
import os
import sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSS_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
for p in (CROSS_DIR, REDZONE_DIR, V300_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import fsb_exact as fx
import redzone_common as rc
import baunatal_core_fsb_utils as fsu

TILES12 = [
    (399, 398), (399, 399), (399, 400),
    (400, 398), (400, 399), (400, 400),
    (401, 398), (401, 399), (401, 400),
    (402, 398), (402, 399), (402, 400),
]

def main():
    idx = fx.ExactFSBIndex(tiles=TILES12)
    ax, az = 389.25, -222.55
    ay = idx.hgt_at(ax, az)
    print(f"Loaded 12 tiles: tris={len(idx.tris)} mats={len(idx.mats)} marks20={len(idx.marks20)} anchor_y={ay:.5f}")

    # Save compact cache of asphalt tris and marks20 for fast reuse
    asph = idx.tris[idx.mats == 0]  # GM_ASPHALT (hard-gate surface)
    np.savez_compressed(
        os.path.join(BASE_DIR, "fsb12_cache.npz"),
        asph_tris=asph.astype(np.float32),
        marks20=idx.marks20.astype(np.float32),
    )
    print("Saved fsb12_cache.npz: asph=", len(asph), "marks20=", len(idx.marks20))

    # Print summary of asphalt coverage at key arterials
    # 1. Build 5m occupancy raster of GM_ASPHALT in redzone
    x0, x1, z0, z1 = -480.0, 1280.0, -840.0, 360.0
    res = 5.0
    W = int(round((x1 - x0) / res))
    H = int(round((z1 - z0) / res))
    grid = np.zeros((H, W), dtype=bool)
    # Rasterize asphalt tris by bbox centers & dense sampling
    for t in asph:
        tx = t[:, 0]; tz = t[:, 2]
        if tx.max() < x0 or tx.min() > x1 or tz.max() < z0 or tz.min() > z1:
            continue
        # sample triangle centroid + midpoints
        pts = [
            (tx[0]+tx[1]+tx[2])/3.0, (tz[0]+tz[1]+tz[2])/3.0,
            0.5*(tx[0]+tx[1]), 0.5*(tz[0]+tz[1]),
            0.5*(tx[1]+tx[2]), 0.5*(tz[1]+tz[2]),
            0.5*(tx[2]+tx[0]), 0.5*(tz[2]+tz[0]),
        ]
        for k in range(0, len(pts), 2):
            ix = int((pts[k] - x0) / res)
            iz = int((pts[k+1] - z0) / res)
            if 0 <= ix < W and 0 <= iz < H:
                grid[iz, ix] = True
    print("5m asphalt grid occupied cells:", int(grid.sum()))

    # Probe specific cross-sections to characterize each arterial
    def scan_row(z, x_lo=-460, x_hi=1260, name=""):
        print(f"\n--- Horizontal scan z={z} ({name}) ---")
        runs = []
        in_run = False
        s = 0
        for x in range(int(x_lo), int(x_hi)+1, 2):
            hits = idx.hits_at(float(x), float(z))
            is_a = any(m == 0 for m, _, _ in hits)
            if is_a and not in_run:
                in_run = True; s = x
            elif not is_a and in_run:
                in_run = False
                if x - s >= 4:
                    runs.append((s, x-2))
        if in_run and x_hi - s >= 4:
            runs.append((s, int(x_hi)))
        print("  asphalt runs x:", runs)
        return runs

    def scan_col(x, z_lo=-820, z_hi=350, name=""):
        print(f"\n--- Vertical scan x={x} ({name}) ---")
        runs = []
        in_run = False
        s = 0
        for z in range(int(z_lo), int(z_hi)+1, 2):
            hits = idx.hits_at(float(x), float(z))
            is_a = any(m == 0 for m, _, _ in hits)
            if is_a and not in_run:
                in_run = True; s = z
            elif not is_a and in_run:
                in_run = False
                if z - s >= 4:
                    runs.append((s, z-2))
        if in_run and z_hi - s >= 4:
            runs.append((s, int(z_hi)))
        print("  asphalt runs z:", runs)
        return runs

    scan_row(-310, name="FEA central")
    scan_row(-355, name="FEA east")
    scan_row(-710, name="Altenritter west")
    scan_row(-640, name="Altenritter east")
    scan_col(550, name="Rudolf-Diesel")
    scan_col(990, name="Kirchbaunaer south")
    scan_col(1060, name="Kirchbaunaer north")
    scan_row(180, name="THA south")
    scan_row(-590, name="Heinrich-Nordhoff")
    scan_col(-330, name="Schulze-Delitzsch")

if __name__ == "__main__":
    main()
