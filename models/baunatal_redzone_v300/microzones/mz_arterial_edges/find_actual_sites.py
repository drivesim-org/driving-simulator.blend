#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Scan genuinely free arterial verge strips, median islands, and guardrail edges.
Uses face-coverage grid (existing_cov_2m.npy) + FSB material grid (fsb_mat_grid_2m.npy).
Strictly ASCII / English.
"""

import json
import math
import os
from collections import deque

import numpy as np

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"
GX0, GX1, GZ0, GZ1, RES = -460.0, 1260.0, -820.0, 345.0, 2.0


def dilate(mask, r=1):
    m = mask.copy()
    for _ in range(r):
        t = m.copy()
        t[1:] |= m[:-1]; t[:-1] |= m[1:]
        t[:, 1:] |= m[:, :-1]; t[:, :-1] |= m[:, 1:]
        # diagonal too
        t[1:, 1:] |= m[:-1, :-1]; t[:-1, :-1] |= m[1:, 1:]
        t[1:, :-1] |= m[:-1, 1:]; t[:-1, 1:] |= m[1:, :-1]
        m = t
    return m


def main():
    g = np.load(os.path.join(OUT_DIR, "fsb_mat_grid_2m.npy"))
    cov = np.load(os.path.join(OUT_DIR, "existing_cov_2m.npy"))
    H, W = g.shape

    asph = (g == 0)
    asph_d1 = dilate(asph, 1)  # exclude adjacent cells too
    cov_d1 = dilate(cov, 1)

    wx = GX0 + (np.arange(W) + 0.5) * RES
    wz = GZ0 + (np.arange(H) + 0.5) * RES
    XX, ZZ = np.meshgrid(wx, wz)
    excl = ((XX >= 715.0) & (XX <= 885.0) & (ZZ >= 125.0) & (ZZ <= 245.0)) | \
           ((XX >= 540.0) & (XX <= 710.0) & (ZZ >= -80.0) & (ZZ <= 80.0))
    # free cell: not asphalt, not within 1 cell of asphalt (so >= ~2m+ from asphalt edge), not covered by existing GLB (+1 cell), not excl, has FSB ground
    free = (~asph_d1) & (~cov_d1) & (~excl) & (g != 255)
    print(f"strictly free cells: {int(free.sum())} ({free.mean()*100:.2f}%)")

    # Save visual
    from PIL import Image
    cmap = {0: (40, 44, 50), 9: (90, 150, 80), 7: (150, 165, 185), 8: (240, 210, 50),
            2: (165, 145, 115), 3: (125, 105, 95), 12: (200, 120, 90), 13: (220, 60, 60),
            10: (85, 70, 60), 255: (225, 225, 215)}
    rgb = np.full((H, W, 3), 225, dtype=np.uint8)
    for m, c in cmap.items():
        rgb[g == m] = c
    rgb[cov == 1] = (rgb[cov == 1] * 0.35 + np.array([160, 30, 30]) * 0.65).astype(np.uint8)
    rgb[free] = np.array([0, 230, 255], dtype=np.uint8)  # bright cyan free!
    im = Image.fromarray(rgb)
    def crop(x0, x1, z0, z1, name, scale=2):
        ix0 = max(0, int((x0 - GX0) / RES)); ix1 = min(W, int((x1 - GX0) / RES))
        iz0 = max(0, int((z0 - GZ0) / RES)); iz1 = min(H, int((z1 - GZ0) / RES))
        im.crop((ix0, iz0, ix1, iz1)).resize(((ix1 - ix0) * scale, (iz1 - iz0) * scale), Image.NEAREST).save(os.path.join(OUT_DIR, name))
    crop(280, 800, -420, -150, "strictfree_fea.png", 2)
    crop(800, 1250, -360, -40, "strictfree_birken.png", 2)
    crop(940, 1250, -640, -330, "strictfree_nordhoff.png", 2)
    crop(600, 1250, -720, -560, "strictfree_altenritter.png", 2)

    # connected components of free & FSB ground (pavement/verge/etc), restricted to within 8 cells (~16m) of asphalt
    dist_asph = np.full((H, W), 999, dtype=np.int16)
    # BFS from asphalt
    q = deque()
    ys, xs = np.where(asph)
    for y, x in zip(ys, xs):
        dist_asph[y, x] = 0
        q.append((y, x))
    while q:
        cy, cx = q.popleft()
        d = dist_asph[cy, cx]
        if d >= 8:
            continue
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < H and 0 <= nx < W and dist_asph[ny, nx] > d + 1:
                dist_asph[ny, nx] = d + 1
                q.append((ny, nx))

    near_road_free = free & (dist_asph <= 6) & np.isin(g, (2, 3, 7, 9, 12))
    visited = np.zeros_like(near_road_free, bool)
    comps = []
    for j in range(H):
        for i in range(W):
            if near_road_free[j, i] and not visited[j, i]:
                qq = deque([(j, i)]); visited[j, i] = True; pts = []
                while qq:
                    cj, ci = qq.popleft(); pts.append((cj, ci))
                    for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nj, ni = cj + dj, ci + di
                        if 0 <= nj < H and 0 <= ni < W and near_road_free[nj, ni] and not visited[nj, ni]:
                            visited[nj, ni] = True; qq.append((nj, ni))
                comps.append(pts)
    comps.sort(key=lambda c: -len(c))

    # filter for narrow strips (width 1.5..8m, length >= 10m) OR median islands
    strips = []
    medians = []
    for ci, comp in enumerate(comps):
        if len(comp) < 6:
            break
        js = np.array([p[0] for p in comp]); is_ = np.array([p[1] for p in comp])
        cx = GX0 + (is_ + 0.5) * RES
        cz = GZ0 + (js + 0.5) * RES
        pts = np.column_stack([cx, cz])
        mean = pts.mean(axis=0)
        covm = (pts - mean).T @ (pts - mean) / len(pts)
        evals, evecs = np.linalg.eigh(covm)
        axis = evecs[:, -1]
        perp_ax = evecs[:, 0]
        u = (pts - mean) @ axis
        v = (pts - mean) @ perp_ax
        length = float(u.max() - u.min()) + RES
        width = float(v.max() - v.min()) + RES
        # check if bracket median: for each cell check asphalt within 2 cells on opposite sides along either x or z
        med_cells = 0
        for jj, ii in comp:
            if (asph[jj, max(0, ii-2):ii].any() and asph[jj, ii+1:min(W, ii+3)].any()) or \
               (asph[max(0, jj-2):jj, ii].any() and asph[jj+1:min(H, jj+3), ii].any()):
                med_cells += 1
        is_median = med_cells >= max(2, len(comp) * 0.25)
        rec = {
            "idx": ci, "n": len(comp), "area": len(comp) * 4,
            "bbox": [round(float(cx.min()), 1), round(float(cx.max()), 1), round(float(cz.min()), 1), round(float(cz.max()), 1)],
            "L": round(length, 1), "W": round(width, 1),
            "center": [round(float(mean[0]), 1), round(float(mean[1]), 1)],
            "axis": [round(float(axis[0]), 3), round(float(axis[1]), 3)],
            "mats": sorted(set(int(g[p[0], p[1]]) for p in comp)),
            "is_median": is_median,
            "med_frac": round(med_cells / len(comp), 2),
            "cells_xz": [[round(float(GX0 + (ii + 0.5) * RES), 1), round(float(GZ0 + (jj + 0.5) * RES), 1)] for jj, ii in comp],
        }
        if is_median and len(comp) >= 4:
            medians.append(rec)
        elif len(comp) >= 8 and 1.5 <= width <= 9.0 and length >= 10.0:
            strips.append(rec)
    print(f"\nMedian candidates: {len(medians)}; Strip candidates: {len(strips)}")
    print("--- TOP MEDIANS ---")
    for r in sorted(medians, key=lambda r: -r["area"])[:20]:
        print(f"  M r={r['idx']} n={r['n']:3d} area={r['area']:4d} bbox={r['bbox']} L={r['L']:5.1f} W={r['W']:4.1f} mats={r['mats']} mfrac={r['med_frac']}")
    print("--- TOP STRIPS ---")
    for r in sorted(strips, key=lambda r: -r["L"])[:30]:
        print(f"  S r={r['idx']} n={r['n']:3d} area={r['area']:4d} bbox={r['bbox']} L={r['L']:5.1f} W={r['W']:4.1f} axis=({r['axis'][0]:+.2f},{r['axis'][1]:+.2f}) mats={r['mats']}")
    with open(os.path.join(OUT_DIR, "strict_free_candidates.json"), "w") as f:
        json.dump({"medians": medians, "strips": strips}, f, indent=1)


if __name__ == "__main__":
    main()
