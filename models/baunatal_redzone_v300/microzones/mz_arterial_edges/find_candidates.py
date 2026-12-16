#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extract exact free-strip candidates along target arterials using:
  - ExactFSBIndex (exact GM_ASPHALT / GM_VERGE / GM_SIDEWALK / GM_KERB)
  - 2m existing occupancy grid (existing_occ_2m.npy)
  - crosswalk gullies/bollards clearance from mz_crosswalks_manifest.json
Outputs JSON candidate polylines/sites to scratch/qa_arterial_edges/candidates.json.
Strictly ASCII / English.
"""

import json
import math
import os
import sys
from collections import deque

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSS_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
for _p in (CROSS_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fsb_exact as fx

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"
GX0, GZ0, RES = -460.0, -820.0, 2.0


def main():
    g = np.load(os.path.join(OUT_DIR, "fsb_mat_grid_2m.npy"))
    occ = np.load(os.path.join(OUT_DIR, "existing_occ_2m.npy"))
    H, W = g.shape

    # Existing GLB occupancy dilated by 1 cell (2m margin) for safety
    occ_d = occ.copy()
    occ_d[1:] |= occ[:-1]; occ_d[:-1] |= occ[1:]
    occ_d[:, 1:] |= occ[:, :-1]; occ_d[:, :-1] |= occ[:, 1:]

    # Asphalt mask dilated by 1 cell (2m) -> conservative clearance (>= 0.25m)
    asph = (g == 0)
    asph_d = asph.copy()
    for _ in range(1):
        t = asph_d.copy()
        t[1:] |= asph_d[:-1]; t[:-1] |= asph_d[1:]
        t[:, 1:] |= asph_d[:, :-1]; t[:, :-1] |= asph_d[:, 1:]
        asph_d = t

    wx = GX0 + (np.arange(W) + 0.5) * RES
    wz = GZ0 + (np.arange(H) + 0.5) * RES
    XX, ZZ = np.meshgrid(wx, wz)
    # Strict exclusions: THA 5-7, ZOB inner plaza
    excl = ((XX >= 715.0) & (XX <= 885.0) & (ZZ >= 125.0) & (ZZ <= 245.0)) | \
           ((XX >= 540.0) & (XX <= 710.0) & (ZZ >= -80.0) & (ZZ <= 80.0))
    # Also exclude building/landmarks? occupied grid already includes every existing redzone GLB vertex.
    # Add 2m safety margin around occ: occ_d already 1 cell.
    free = (~asph_d) & (~occ_d) & (~excl) & (g != 255)

    # Check stats
    print(f"free cells: {int(free.sum())} ({(free.mean()*100):.2f}%)")

    # Find connected components of free cells (4-neighbor) restricted to arterial regions
    # and report component shape (PCA length/width, bbox)
    regions = {
        "nordhoff": (1030, 1250, -645, -345),
        "kirchbaunaer_birkenallee": (900, 1120, -360, -140),
        "altenritter_east": (640, 1250, -715, -565),
        "fea": (180, 790, -405, -205),
    }
    candidates = {}
    for rname, (x0, x1, z0, z1) in regions.items():
        ix0 = max(0, int((x0 - GX0) / RES)); ix1 = min(W, int((x1 - GX0) / RES))
        iz0 = max(0, int((z0 - GZ0) / RES)); iz1 = min(H, int((z1 - GZ0) / RES))
        mask = free[iz0:iz1, ix0:ix1]
        subg = g[iz0:iz1, ix0:ix1]
        Hs, Ws = mask.shape
        visited = np.zeros_like(mask, bool)
        comps = []
        for j in range(Hs):
            for i in range(Ws):
                if mask[j, i] and not visited[j, i]:
                    q = deque([(j, i)]); visited[j, i] = True; pts = []
                    while q:
                        cj, ci = q.popleft(); pts.append((cj, ci))
                        for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            nj, ni = cj + dj, ci + di
                            if 0 <= nj < Hs and 0 <= ni < Ws and mask[nj, ni] and not visited[nj, ni]:
                                visited[nj, ni] = True; q.append((nj, ni))
                    comps.append(pts)
        comps.sort(key=lambda c: -len(c))
        print(f"\n=== {rname}: {len(comps)} free comps ===")
        out_list = []
        for ci, comp in enumerate(comps):
            if len(comp) < 12:  # < 48 m2
                continue
            js = np.array([p[0] for p in comp]); is_ = np.array([p[1] for p in comp])
            wx0 = GX0 + (ix0 + is_.min()) * RES
            wx1 = GX0 + (ix0 + is_.max() + 1) * RES
            wz0 = GZ0 + (iz0 + js.min()) * RES
            wz1 = GZ0 + (iz0 + js.max() + 1) * RES
            spanx = wx1 - wx0; spanz = wz1 - wz0
            # PCA on cell centers
            cx = GX0 + (ix0 + is_ + 0.5) * RES
            cz = GZ0 + (iz0 + js + 0.5) * RES
            pts = np.column_stack([cx, cz])
            mean = pts.mean(axis=0)
            cov = (pts - mean).T @ (pts - mean) / len(pts)
            evals, evecs = np.linalg.eigh(cov)
            axis = evecs[:, -1]
            perp = evecs[:, 0]
            u = (pts - mean) @ axis
            v = (pts - mean) @ perp
            length = float(u.max() - u.min()) + RES
            width = float(v.max() - v.min()) + RES
            mats_set = sorted(set(int(m) for m in subg[js, is_].tolist()))
            print(f"  C{ci:2d}: cells={len(comp):3d} area={len(comp)*4:4d}m2 bbox=({wx0:.0f},{wx1:.0f},{wz0:.0f},{wz1:.0f}) "
                  f"PCA L={length:.1f} W={width:.1f} axis=({axis[0]:.2f},{axis[1]:.2f}) mats={mats_set}")
            out_list.append({
                "idx": ci, "cells": len(comp), "area_m2": len(comp) * 4,
                "bbox": [round(float(wx0), 1), round(float(wx1), 1), round(float(wz0), 1), round(float(wz1), 1)],
                "pca_len_m": round(length, 1), "pca_width_m": round(width, 1),
                "axis_deg": round(math.degrees(math.atan2(axis[1], axis[0])), 1),
                "mats": mats_set,
                "cells_xz": [[round(float(GX0 + (ix0 + p[1] + 0.5) * RES), 1),
                              round(float(GZ0 + (iz0 + p[0] + 0.5) * RES), 1)] for p in comp],
            })
        candidates[rname] = out_list

    with open(os.path.join(OUT_DIR, "candidates.json"), "w") as f:
        json.dump(candidates, f, indent=1)
    print("\nSaved candidates.json")


if __name__ == "__main__":
    main()
