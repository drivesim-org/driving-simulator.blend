#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analyze FSB material grid for candidate arterial edge features:
  - planted median islands (enclosed non-asphalt strips between dual carriageways)
  - verge borders for terracotta-red cycleway strips
  - guardrail paths along bridge approaches / sloped embankments / busy arterial sidewalks
Also checks exclusions (THA 5-7, ZOB plaza, junction microdetails clearance, existing masks).
Strictly ASCII / English.
"""

import json
import math
import os
import sys
from collections import deque

import numpy as np
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSS_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
for _p in (CROSS_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"
GX0, GX1, GZ0, GZ1, RES = -460.0, 1260.0, -820.0, 345.0, 2.0


def load_grid():
    p = os.path.join(OUT_DIR, "fsb_mat_grid_2m.npy")
    return np.load(p)


def connected_components(mask):
    H, W = mask.shape
    labels = np.zeros((H, W), dtype=np.int32)
    cur = 0
    comps = []
    for y in range(H):
        row = mask[y]
        xs = np.where(row & (labels[y] == 0))[0]
        for x in xs:
            if labels[y, x] != 0:
                continue
            cur += 1
            q = deque([(y, x)])
            labels[y, x] = cur
            pts = []
            while q:
                cy, cx = q.popleft()
                pts.append((cy, cx))
                for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and labels[ny, nx] == 0:
                        labels[ny, nx] = cur
                        q.append((ny, nx))
            comps.append((cur, pts))
    return labels, comps


def main():
    grid = load_grid()
    H, W = grid.shape
    asph = (grid == 0)
    verge = (grid == 9)
    kerb = (grid == 8)
    side = (grid == 7)

    # Find enclosed non-asphalt islands: non-asphalt regions completely surrounded by asphalt
    # (or between two asphalt carriageways). Use connected components of ~asph.
    non_asph = ~asph
    # To find enclosed holes, flood-fill from border of non_asph
    labels, comps = connected_components(non_asph)
    border_labels = set()
    border_labels.update(labels[0, :].tolist())
    border_labels.update(labels[-1, :].tolist())
    border_labels.update(labels[:, 0].tolist())
    border_labels.update(labels[:, -1].tolist())
    border_labels.discard(0)

    medians = []
    for cid, pts in comps:
        if cid in border_labels:
            continue
        if len(pts) < 8:  # < 32 m^2
            continue
        ys = np.array([p[0] for p in pts])
        xs = np.array([p[1] for p in pts])
        wx0 = GX0 + xs.min() * RES
        wx1 = GX0 + (xs.max() + 1) * RES
        wz0 = GZ0 + ys.min() * RES
        wz1 = GZ0 + (ys.max() + 1) * RES
        # Only redzone interesting
        if wx1 < -460 or wx0 > 1260 or wz1 < -820 or wz0 > 345:
            continue
        area = len(pts) * RES * RES
        medians.append({
            "cid": cid, "n": len(pts), "area": area,
            "bbox": [round(wx0, 1), round(wx1, 1), round(wz0, 1), round(wz1, 1)],
            "cx": round(float(wx0 + wx1) * 0.5, 1), "cz": round(float(wz0 + wz1) * 0.5, 1),
        })
    medians.sort(key=lambda m: -m["area"])
    print(f"Enclosed non-asphalt islands: {len(medians)}")
    for m in medians[:40]:
        print(f"  cid={m['cid']:4d} area={m['area']:7.0f}m2 bbox={m['bbox']} center=({m['cx']},{m['cz']})")

    with open(os.path.join(OUT_DIR, "median_islands.json"), "w") as f:
        json.dump(medians, f, indent=1)


if __name__ == "__main__":
    main()
