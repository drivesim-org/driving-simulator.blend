#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Plan free arterial sites on the 2m FSB material grid + 2m existing-GLB occupancy grid.
Searches for:
  1. Free cycleway strips: contiguous runs of FSB mat 9 (VERGE) or 7 (SIDEWALK) or 2 (PAVING)
     of width >= 4 cells (8m along? no, width across >= 1.4m) not occupied by existing GLBs
     and >= 0.25m clear of mat 0 asphalt.
  2. Free median slots: interior non-asphalt strips between two asphalt rows, width >= 1.6m.
  3. Guardrail edges along free sidewalks/embankments.
Outputs candidate coordinates. Strictly ASCII / English.
"""

import json
import math
import os
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"
GX0, GZ0, RES = -460.0, -820.0, 2.0


def main():
    g = np.load(os.path.join(OUT_DIR, "fsb_mat_grid_2m.npy"))
    occ = np.load(os.path.join(OUT_DIR, "existing_occ_2m.npy"))
    H, W = g.shape

    # Exclusion: THA 5-7 (720..880, 130..240), ZOB inner plaza (545..705, -75..75)
    wx = GX0 + (np.arange(W) + 0.5) * RES
    wz = GZ0 + (np.arange(H) + 0.5) * RES
    XX, ZZ = np.meshgrid(wx, wz)
    excl = ((XX >= 715) & (XX <= 885) & (ZZ >= 125) & (ZZ <= 245)) | \
           ((XX >= 540) & (XX <= 710) & (ZZ >= -80) & (ZZ <= 80))

    # Align with exact FSB check: 2m grid cell is clear if not asphalt and not in 1-cell (2m) dilation of asphalt
    asph = (g == 0)
    asph_d = asph.copy()
    for _ in range(1):
        t = asph_d.copy()
        t[1:] |= asph_d[:-1]; t[:-1] |= asph_d[1:]
        t[:, 1:] |= asph_d[:, :-1]; t[:, :-1] |= asph_d[:, 1:]
        asph_d = t
    free_any = (~asph_d) & (occ == 0) & (~excl) & (g != 255)

    # 1) Find long vertical (NS) or horizontal (EW) free strip segments of VERGE (9) or SIDEWALK (7)
    # For each column x, find contiguous vertical runs of free_any & mat in (9, 7, 2)
    print("=== Free vertical strips (NS) width>=2 (>=4m), length>=16m ===")
    for i in range(W):
        col = free_any[:, i] & np.isin(g[:, i], (9, 7, 2))
        j = 0
        while j < H:
            if col[j]:
                j1 = j
                while j1 < H and col[j1]:
                    j1 += 1
                length = (j1 - j) * RES
                if length >= 16.0:
                    # measure width at middle
                    jm = (j + j1) // 2
                    w0 = i
                    while w0 > 0 and free_any[jm, w0 - 1] and g[jm, w0 - 1] in (9, 7, 2):
                        w0 -= 1
                    w1 = i
                    while w1 < W - 1 and free_any[jm, w1 + 1] and g[jm, w1 + 1] in (9, 7, 2):
                        w1 += 1
                    # check max width over run
                    maxw = 0
                    for jj in range(j, j1, 2):
                        a = i
                        while a > 0 and free_any[jj, a - 1] and g[jj, a - 1] in (9, 7, 2): a -= 1
                        b = i
                        while b < W - 1 and free_any[jj, b + 1] and g[jj, b + 1] in (9, 7, 2): b += 1
                        maxw = max(maxw, (b - a + 1) * RES)
                    if maxw >= 4.0 and maxw <= 12.0:
                        x_mid = GX0 + (i + 0.5) * RES
                        z_mid = GZ0 + ((j + j1) * 0.5) * RES
                        mat_mid = int(g[jm, i])
                        # report only first col of each contiguous block (avoid dup: check i-1)
                        if i > 0 and free_any[jm, i - 1] and g[jm, i - 1] in (9, 7, 2):
                            pass
                        else:
                            print(f"NS x={x_mid:7.1f} z=[{GZ0+j*RES:6.0f},{GZ0+j1*RES:6.0f}] len={length:5.0f}m width~{maxw:4.1f}m mat={mat_mid}")
                j = j1
            else:
                j += 1

    print("\n=== Free horizontal strips (EW) length>=16m, width>=4m ===")
    for j in range(H):
        row = free_any[j, :] & np.isin(g[j, :], (9, 7, 2))
        i = 0
        while i < W:
            if row[i]:
                i1 = i
                while i1 < W and row[i1]:
                    i1 += 1
                length = (i1 - i) * RES
                if length >= 16.0:
                    im = (i + i1) // 2
                    maxw = 0
                    for ii in range(i, i1, 2):
                        a = j
                        while a > 0 and free_any[a - 1, ii] and g[a - 1, ii] in (9, 7, 2): a -= 1
                        b = j
                        while b < H - 1 and free_any[b + 1, ii] and g[b + 1, ii] in (9, 7, 2): b += 1
                        maxw = max(maxw, (b - a + 1) * RES)
                    if maxw >= 4.0 and maxw <= 12.0:
                        if j > 0 and free_any[j - 1, im] and g[j - 1, im] in (9, 7, 2):
                            pass
                        else:
                            z_mid = GZ0 + (j + 0.5) * RES
                            print(f"EW z={z_mid:7.1f} x=[{GX0+i*RES:6.0f},{GX0+i1*RES:6.0f}] len={length:5.0f}m width~{maxw:4.1f}m mat={int(g[j, im])}")
                i = i1
            else:
                i += 1

    # 2) Free median slots: non-asphalt, non-occupied cells with asphalt on left AND right (or up AND down) within 4 cells (8m)
    print("\n=== Free median slot cells (non-asph, non-occ, asphalt both sides within 8m) ===")
    med_cells = []
    for j in range(2, H - 2):
        for i in range(2, W - 2):
            if not free_any[j, i]:
                continue
            # check horizontal bracketing by asphalt within 4 cells each side
            l = asph[j, max(0, i - 5):i].any()
            r = asph[j, i + 1:min(W, i + 6)].any()
            u = asph[max(0, j - 5):j, i].any()
            d = asph[j + 1:min(H, j + 6), i].any()
            if (l and r) or (u and d):
                med_cells.append((i, j))
    print(f"median candidate cells: {len(med_cells)}")
    # cluster med_cells into groups by grid proximity (4-neighbor)
    from collections import deque
    mset = set(med_cells)
    visited = set()
    clusters = []
    for c in med_cells:
        if c in visited: continue
        q = deque([c]); visited.add(c); comp = []
        while q:
            ci, cj = q.popleft(); comp.append((ci, cj))
            for di, dj in ((1,0),(-1,0),(0,1),(0,-1)):
                nb = (ci+di, cj+dj)
                if nb in mset and nb not in visited:
                    visited.add(nb); q.append(nb)
        clusters.append(comp)
    clusters.sort(key=lambda c: -len(c))
    print(f"clusters: {len(clusters)}")
    for idx, comp in enumerate(clusters[:60]):
        xs = [c[0] for c in comp]; zs = [c[1] for c in comp]
        x0 = GX0 + min(xs) * RES; x1 = GX0 + (max(xs) + 1) * RES
        z0 = GZ0 + min(zs) * RES; z1 = GZ0 + (max(zs) + 1) * RES
        if len(comp) >= 6:  # >=24 m^2
            print(f"  M{idx}: n={len(comp):3d} area={len(comp)*4:5.0f}m2 x=[{x0:6.0f},{x1:6.0f}] z=[{z0:6.0f},{z1:6.0f}] center=({(x0+x1)/2:.0f},{(z0+z1)/2:.0f})")


if __name__ == "__main__":
    main()
