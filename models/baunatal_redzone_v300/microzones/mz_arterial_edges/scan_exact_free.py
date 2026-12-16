#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Exact FSB triangle-based free-space scanner along the 4 arterial corridors.
Finds FSB non-asphalt triangles (pavement/verge/sidewalk/path) whose area is NOT
covered by existing redzone GLBs and >= 0.3 m from GM_ASPHALT (mat 0).
Reports contiguous clusters with length >= 4 m and usable width >= 0.4 m
(for guardrails), >= 1.2 m (for cycleways), >= 1.5 m (for medians).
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
ROIS = {
    "nordhoff": (1030.0, 1250.0, -640.0, -335.0),
    "birken": (900.0, 1130.0, -360.0, -140.0),
    "altenritter_e": (640.0, 1250.0, -720.0, -570.0),
    "fea": (180.0, 790.0, -405.0, -205.0),
}


def dilate(mask, r=1):
    m = mask.copy()
    for _ in range(r):
        t = m.copy()
        t[1:] |= m[:-1]; t[:-1] |= m[1:]
        t[:, 1:] |= m[:, :-1]; t[:, :-1] |= m[:, 1:]
        t[1:, 1:] |= m[:-1, :-1]; t[:-1, :-1] |= m[1:, 1:]
        t[1:, :-1] |= m[:-1, 1:]; t[:-1, 1:] |= m[1:, :-1]
        m = t
    return m


def main():
    idx = fx.ExactFSBIndex()
    tris = idx.tris
    mats = idx.mats
    # centroids
    cent = tris.mean(axis=1)  # (N,3)
    # area
    v0 = tris[:, 0, :]; v1 = tris[:, 1, :]; v2 = tris[:, 2, :]
    area = 0.5 * np.abs((v1[:, 0] - v0[:, 0]) * (v2[:, 2] - v0[:, 2]) - (v2[:, 0] - v0[:, 0]) * (v1[:, 2] - v0[:, 2]))

    for name, (x0, x1, z0, z1) in ROIS.items():
        g = np.load(os.path.join(OUT_DIR, f"grid1m_{name}.npy"))
        cov = np.load(os.path.join(OUT_DIR, f"cov1m_{name}.npy"))
        H, W = g.shape
        # existing coverage dilated by 1m (to keep >= 0.5-1m clearance from existing GLBs? maybe 0.5m)
        cov_d = dilate(cov, 1)
        # asphalt mask dilated by 1m -> min 1m clear of asphalt
        asph = (g == 0)
        asph_d = dilate(asph, 1)

        sel = (cent[:, 0] >= x0) & (cent[:, 0] < x1) & (cent[:, 2] >= z0) & (cent[:, 2] < z1)
        nonasph = sel & np.isin(mats, (2, 3, 7, 8, 9, 12))
        # check coverage & asphalt distance per triangle via centroid + vertices
        free_tris = []
        for tid in np.where(nonasph)[0]:
            t = tris[tid]
            # sample 3 verts + centroid
            pts = [(cent[tid, 0], cent[tid, 2]),
                   (0.5 * (t[0, 0] + t[1, 0]), 0.5 * (t[0, 2] + t[1, 2])),
                   (0.5 * (t[1, 0] + t[2, 0]), 0.5 * (t[1, 2] + t[2, 2])),
                   (0.5 * (t[2, 0] + t[0, 0]), 0.5 * (t[2, 2] + t[0, 2]))]
            ok = True
            for px, pz in pts:
                ix = int((px - x0)); iz = int((pz - z0))
                if not (0 <= ix < W and 0 <= iz < H):
                    ok = False; break
                if cov_d[iz, ix] or asph_d[iz, ix]:
                    ok = False; break
            if ok:
                free_tris.append(tid)
        print(f"\n=== {name}: nonasph tris={int(nonasph.sum())}, fully free tris={len(free_tris)} ===")
        if not free_tris:
            continue
        # Build 1m voxel occupancy of free_tris and cluster connected cells
        free_grid = np.zeros((H, W), dtype=np.uint8)
        for tid in free_tris:
            t = tris[tid]
            xs = [t[k, 0] for k in range(3)]; zs = [t[k, 2] for k in range(3)]
            for ix in range(max(0, int(min(xs) - x0)), min(W, int(max(xs) - x0) + 1)):
                for iz in range(max(0, int(min(zs) - z0)), min(H, int(max(zs) - z0) + 1)):
                    px = x0 + ix + 0.5; pz = z0 + iz + 0.5
                    # barycentric inside?
                    x0_, z0_ = t[0, 0], t[0, 2]; x1_, z1_ = t[1, 0], t[1, 2]; x2_, z2_ = t[2, 0], t[2, 2]
                    den = (z1_ - z2_) * (x0_ - x2_) + (x2_ - x1_) * (z0_ - z2_)
                    if abs(den) < 1e-8: continue
                    w0 = ((z1_ - z2_) * (px - x2_) + (x2_ - x1_) * (pz - z2_)) / den
                    w1 = ((z2_ - z0_) * (px - x2_) + (x0_ - x2_) * (pz - z2_)) / den
                    w2 = 1.0 - w0 - w1
                    if w0 >= -0.05 and w1 >= -0.05 and w2 >= -0.05:
                        if not cov_d[iz, ix] and not asph_d[iz, ix]:
                            free_grid[iz, ix] = 1
        # connected clusters
        visited = np.zeros((H, W), bool)
        comps = []
        for j in range(H):
            for i in range(W):
                if free_grid[j, i] and not visited[j, i]:
                    q = deque([(j, i)]); visited[j, i] = True; pts = []
                    while q:
                        cj, ci = q.popleft(); pts.append((cj, ci))
                        for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            nj, ni = cj + dj, ci + di
                            if 0 <= nj < H and 0 <= ni < W and free_grid[nj, ni] and not visited[nj, ni]:
                                visited[nj, ni] = True; q.append((nj, ni))
                    comps.append(pts)
        comps.sort(key=lambda c: -len(c))
        for ci, comp in enumerate(comps[:20]):
            if len(comp) < 6:
                break
            js = np.array([p[0] for p in comp]); is_ = np.array([p[1] for p in comp])
            cx = x0 + is_ + 0.5; cz = z0 + js + 0.5
            pts = np.column_stack([cx, cz])
            mean = pts.mean(axis=0)
            covm = (pts - mean).T @ (pts - mean) / len(pts)
            evals, evecs = np.linalg.eigh(covm)
            axis = evecs[:, -1]; perp_ax = evecs[:, 0]
            u = (pts - mean) @ axis; v = (pts - mean) @ perp_ax
            L = float(u.max() - u.min()) + 1.0
            Wd = float(v.max() - v.min()) + 1.0
            print(f"  C{ci:2d}: cells={len(comp):3d} bbox=({cx.min():.0f},{cx.max():.0f},{cz.min():.0f},{cz.max():.0f}) L={L:5.1f} W={Wd:4.1f} axis=({axis[0]:+.2f},{axis[1]:+.2f})")


if __name__ == "__main__":
    main()
