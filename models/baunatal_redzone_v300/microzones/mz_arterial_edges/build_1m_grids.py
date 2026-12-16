#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
1m-resolution free-space scanner around the 4 main arterial corridors.
Uses exact FSB ground triangles (rasterized at 1m) and existing GLB coverage
(rasterized at 1m, dilated by 1m for clearance). Identifies candidate strips
for terracotta cycleways, guardrails, and planted medians.
Strictly ASCII / English.
"""

import json
import math
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"

REDZONE_TILES = [
    (399, 398), (399, 399),
    (400, 398), (400, 399), (400, 400),
    (401, 398), (401, 399), (401, 400),
    (402, 398), (402, 399), (402, 400),
]
MAT_COLORS = {
    0: (36, 40, 46), 2: (175, 155, 125), 3: (135, 112, 98),
    7: (190, 198, 210), 8: (250, 210, 40), 9: (105, 165, 85),
    10: (95, 70, 50), 12: (215, 130, 95), 13: (220, 60, 60),
    255: (235, 235, 225),
}
DRAW_ORDER = [9, 7, 8, 2, 3, 12, 13, 10, 0]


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
        tiles.append((gp[gidx], mats))
    return tiles


def render_roi(tiles, x0, x1, z0, z1, res):
    W = int(round((x1 - x0) / res))
    H = int(round((z1 - z0) / res))
    g = np.full((H, W), 255, dtype=np.uint8)
    roi = []
    for tris, mats in tiles:
        xmin = tris[:, :, 0].min(axis=1); xmax = tris[:, :, 0].max(axis=1)
        zmin = tris[:, :, 2].min(axis=1); zmax = tris[:, :, 2].max(axis=1)
        sel = (xmax >= x0) & (xmin <= x1) & (zmax >= z0) & (zmin <= z1)
        if np.any(sel):
            roi.append((tris[sel], mats[sel]))
    tris = np.vstack([r[0] for r in roi]); mats = np.concatenate([r[1] for r in roi])
    px = (tris[:, :, 0] - x0) / res
    pz = (tris[:, :, 2] - z0) / res
    for m in DRAW_ORDER:
        idxs = np.where(mats == m)[0]
        if len(idxs) == 0:
            continue
        im = Image.new("L", (W, H), 255)
        draw = ImageDraw.Draw(im)
        for k in idxs:
            draw.polygon([(float(px[k, 0]), float(pz[k, 0])),
                          (float(px[k, 1]), float(pz[k, 1])),
                          (float(px[k, 2]), float(pz[k, 2]))], fill=m)
        arr = np.array(im)
        mask = arr != 255
        g[mask] = m
    return g


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    tiles = load_fsb_tiles()
    roi_defs = [
        ("nordhoff", 1030, 1250, -640, -335, 1.0),
        ("birken", 900, 1130, -360, -140, 1.0),
        ("altenritter_e", 640, 1250, -720, -570, 1.0),
        ("fea", 180, 790, -405, -205, 1.0),
    ]
    # Build 1m grids
    grids = {}
    for name, x0, x1, z0, z1, res in roi_defs:
        print(f"Rasterizing {name} at {res}m ...")
        g = render_roi(tiles, x0, x1, z0, z1, res)
        grids[name] = (g, x0, x1, z0, z1, res)
        np.save(os.path.join(OUT_DIR, f"grid1m_{name}.npy"), g)
    print("Done rasterizing 1m grids.")


if __name__ == "__main__":
    main()
