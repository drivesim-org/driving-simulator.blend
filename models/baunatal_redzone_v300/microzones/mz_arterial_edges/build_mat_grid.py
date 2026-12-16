#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analyze red-zone FSB asphalt components, median islands, and arterial verges.
Outputs JSON summary + diagnostic PNGs.
Strictly ASCII / English.
"""

import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSS_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
for _p in (CROSS_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"
os.makedirs(OUT_DIR, exist_ok=True)

REDZONE_TILES = [
    (399, 398), (399, 399),
    (400, 398), (400, 399), (400, 400),
    (401, 398), (401, 399), (401, 400),
    (402, 398), (402, 399), (402, 400),
]

# Grid extent covering redzone
GX0, GX1 = -460.0, 1260.0
GZ0, GZ1 = -820.0, 345.0
RES = 2.0  # 2m grid for component/morphology analysis


def load_fsb_tiles():
    tiles = []
    for ix, iz in REDZONE_TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        gp = np.column_stack([tcx + gp[:, 0] * 0.02, yb + gp[:, 1] * 0.01, tcz + gp[:, 2] * 0.02])
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats = ga8[gidx[:, 0]].astype(np.int32)
        tris = gp[gidx]
        # store bytearray of mats per pixel using PIL polygon to build material grid
        tiles.append((tris, mats))
    return tiles


def rasterize_mats(tiles, res=2.0):
    W = int(round((GX1 - GX0) / res))
    H = int(round((GZ1 - GZ0) / res))
    # Draw each material layer in order, last wins
    order = [9, 2, 3, 7, 8, 12, 13, 10, 0]
    grid = np.full((H, W), 255, dtype=np.uint8)
    for m in order:
        im = Image.new("L", (W, H), 255)
        draw = ImageDraw.Draw(im)
        for tris, mats in tiles:
            sel = np.where(mats == m)[0]
            if len(sel) == 0:
                continue
            tr = tris[sel]
            px = (tr[:, :, 0] - GX0) / res
            pz = (tr[:, :, 2] - GZ0) / res
            for k in range(len(tr)):
                draw.polygon([(float(px[k, 0]), float(pz[k, 0])),
                              (float(px[k, 1]), float(pz[k, 1])),
                              (float(px[k, 2]), float(pz[k, 2]))], fill=m)
        arr = np.array(im)
        mask = arr != 255
        grid[mask] = m
    return grid


def main():
    tiles = load_fsb_tiles()
    print(f"Loaded {len(tiles)} FSB tiles")
    grid = rasterize_mats(tiles, res=RES)
    H, W = grid.shape
    print(f"Grid {W}x{H} ({RES} m/px)")

    # Save grid
    np.save(os.path.join(OUT_DIR, "fsb_mat_grid_2m.npy"), grid)

    # Save colorized map
    cmap = {
        0: (42, 45, 50), 2: (170, 150, 130), 3: (130, 110, 100),
        7: (190, 195, 200), 8: (245, 215, 50), 9: (110, 170, 95),
        10: (75, 60, 50), 12: (200, 130, 100), 13: (220, 60, 60),
        255: (230, 230, 230),
    }
    rgb = np.zeros((H, W, 3), dtype=np.uint8)
    for m, c in cmap.items():
        rgb[grid == m] = c
    im = Image.fromarray(rgb)
    im.save(os.path.join(OUT_DIR, "fsb_mat_map_2m.png"))

    # Quick check: count grid pixels by mat
    from collections import Counter
    cnt = Counter(grid.ravel().tolist())
    print("Grid pixel counts (4 m^2 each):", dict(sorted(cnt.items())))

    # Find non-asphalt connected regions that look like medians on key corridors
    # Specifically look at Nordhoff corridor x=[1000,1270], z=[-640,-340]
    for name, (x0, x1, z0, z1) in [
        ("nordhoff", (1000, 1265, -640, -340)),
        ("kirchbauna", (820, 1120, -350, -150)),
        ("altenritter_east", (640, 1250, -700, -560)),
        ("fea_mid", (180, 760, -360, -200)),
    ]:
        ix0 = max(0, int((x0 - GX0) / RES))
        ix1 = min(W, int((x1 - GX0) / RES))
        iz0 = max(0, int((z0 - GZ0) / RES))
        iz1 = min(H, int((z1 - GZ0) / RES))
        sub = grid[iz0:iz1, ix0:ix1]
        asph = (sub == 0).sum() * RES * RES
        verge = (sub == 9).sum() * RES * RES
        kerb = (sub == 8).sum() * RES * RES
        side = (sub == 7).sum() * RES * RES
        print(f"ROI {name}: asph={asph:.0f}m2 verge={verge:.0f}m2 kerb={kerb:.0f}m2 sidewalk={side:.0f}m2")


if __name__ == "__main__":
    main()
