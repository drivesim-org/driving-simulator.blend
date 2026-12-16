#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
High-resolution exact FSB material map renderer for target arterials.
Usage: python3 analyze_fsb_arterials.py
Writes PNGs to scratch/qa_arterial_edges.
Strictly ASCII / English.
"""

import math
import os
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
os.makedirs(OUT_DIR, exist_ok=True)

REDZONE_TILES = [
    (399, 398), (399, 399),
    (400, 398), (400, 399), (400, 400),
    (401, 398), (401, 399), (401, 400),
    (402, 398), (402, 399), (402, 400),
]

MAT_COLORS = {
    0: (36, 40, 46),      # ASPHALT
    1: (90, 90, 90),
    2: (175, 155, 125),   # PAVING
    3: (135, 112, 98),    # SETT
    4: (100, 100, 100),
    5: (100, 100, 100),
    7: (190, 198, 210),   # SIDEWALK
    8: (250, 210, 40),    # KERB
    9: (105, 165, 85),    # VERGE
    10: (95, 70, 50),     # ASPHALT_OLD
    12: (215, 130, 95),   # PATH
    13: (220, 60, 60),    # CYCLE
    255: (235, 235, 225), # terrain fallback (no ground tri)
}
DRAW_ORDER = [9, 7, 8, 2, 3, 12, 13, 10, 0]


def load_tiles():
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


def render_map(tiles, x0, x1, z0, z1, res, out_name):
    W = int(round((x1 - x0) / res))
    H = int(round((z1 - z0) / res))
    im = Image.new("RGB", (W, H), MAT_COLORS[255])
    draw = ImageDraw.Draw(im)
    roi = []
    for tris, mats in tiles:
        xmin = tris[:, :, 0].min(axis=1)
        xmax = tris[:, :, 0].max(axis=1)
        zmin = tris[:, :, 2].min(axis=1)
        zmax = tris[:, :, 2].max(axis=1)
        sel = (xmax >= x0) & (xmin <= x1) & (zmax >= z0) & (zmin <= z1)
        if np.any(sel):
            roi.append((tris[sel], mats[sel]))
    if not roi:
        print("No tris:", out_name)
        return
    tris = np.vstack([r[0] for r in roi])
    mats = np.concatenate([r[1] for r in roi])
    px = (tris[:, :, 0] - x0) / res
    pz = (tris[:, :, 2] - z0) / res
    for m in DRAW_ORDER:
        idxs = np.where(mats == m)[0]
        col = MAT_COLORS.get(m, (128, 128, 128))
        for k in idxs:
            draw.polygon([
                (float(px[k, 0]), float(pz[k, 0])),
                (float(px[k, 1]), float(pz[k, 1])),
                (float(px[k, 2]), float(pz[k, 2])),
            ], fill=col)
    # grid every 25 m
    step = 25
    for gx in range(int(math.ceil(x0 / step) * step), int(x1) + 1, step):
        p = (gx - x0) / res
        col = (220, 60, 60) if gx % 100 == 0 else (200, 160, 160)
        draw.line([(p, 0), (p, H)], fill=col, width=1)
        if gx % 50 == 0:
            draw.text((p + 2, 2), str(gx), fill=(160, 0, 0))
    for gz in range(int(math.ceil(z0 / step) * step), int(z1) + 1, step):
        p = (gz - z0) / res
        col = (220, 60, 60) if gz % 100 == 0 else (200, 160, 160)
        draw.line([(0, p), (W, p)], fill=col, width=1)
        if gz % 50 == 0:
            draw.text((2, p + 2), str(gz), fill=(160, 0, 0))
    # legend
    draw.rectangle([W - 155, 4, W - 4, 118], fill=(255, 255, 255), outline=(80, 80, 80))
    labels = [(0, "ASPHALT"), (9, "VERGE"), (7, "SIDEWALK"), (8, "KERB"), (2, "PAVING"), (12, "PATH"), (255, "TERRAIN")]
    for i, (m, nm) in enumerate(labels):
        draw.rectangle([W - 150, 9 + i * 15, W - 135, 21 + i * 15], fill=MAT_COLORS[m], outline=(0, 0, 0))
        draw.text((W - 130, 9 + i * 15), nm, fill=(0, 0, 0))
    out_p = os.path.join(OUT_DIR, out_name)
    im.save(out_p)
    print(f"Saved {out_p} ({W}x{H})")


if __name__ == "__main__":
    tiles = load_tiles()
    render_map(tiles, 1040, 1245, -630, -350, 1.0, "hi_nordhoff.png")
    render_map(tiles, 920, 1110, -350, -160, 1.0, "hi_birkenallee.png")
    render_map(tiles, 650, 1240, -710, -570, 1.2, "hi_altenritter_east.png")
    render_map(tiles, 280, 760, -390, -220, 1.2, "hi_fea.png")
    print("Done")
