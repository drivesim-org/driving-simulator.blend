#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analyze truly free arterial strips using face-coverage grid + dilated FSB asphalt.
Prints candidate long strips (cycleways, guardrail edges, median islands).
Strictly ASCII / English.
"""

import json
import math
import os
import sys
from collections import deque

import numpy as np

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"
GX0, GX1, GZ0, GZ1, RES = -460.0, 1260.0, -820.0, 345.0, 2.0


def main():
    g = np.load(os.path.join(OUT_DIR, "fsb_mat_grid_2m.npy"))
    cov = np.load(os.path.join(OUT_DIR, "existing_cov_2m.npy"))
    H, W = g.shape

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
    excl = ((XX >= 715.0) & (XX <= 885.0) & (ZZ >= 125.0) & (ZZ <= 245.0)) | \
           ((XX >= 540.0) & (XX <= 710.0) & (ZZ >= -80.0) & (ZZ <= 80.0))
    free = (~asph_d) & (~cov) & (~excl) & (g != 255)
    print(f"free cells: {int(free.sum())} ({free.mean()*100:.2f}%)")

    # connected components of free cells where mat is pavement/verge/sidewalk/path (not asphalt)
    mask_all = free & np.isin(g, (2, 3, 7, 9, 12))
    visited = np.zeros_like(mask_all, bool)
    comps = []
    for j in range(H):
        for i in range(W):
            if mask_all[j, i] and not visited[j, i]:
                q = deque([(j, i)]); visited[j, i] = True; pts = []
                while q:
                    cj, ci = q.popleft(); pts.append((cj, ci))
                    for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nj, ni = cj + dj, ci + di
                        if 0 <= nj < H and 0 <= ni < W and mask_all[nj, ni] and not visited[nj, ni]:
                            visited[nj, ni] = True; q.append((nj, ni))
                comps.append(pts)
    comps.sort(key=lambda c: -len(c))
    print(f"total free pavement/verge comps: {len(comps)}")
    out = []
    for ci, comp in enumerate(comps[:80]):
        if len(comp) < 6:
            break
        js = np.array([p[0] for p in comp]); is_ = np.array([p[1] for p in comp])
        cx = GX0 + (is_ + 0.5) * RES
        cz = GZ0 + (js + 0.5) * RES
        pts = np.column_stack([cx, cz])
        mean = pts.mean(axis=0)
        cov_ = (pts - mean).T @ (pts - mean) / len(pts)
        evals, evecs = np.linalg.eigh(cov_)
        axis = evecs[:, -1]
        perp = evecs[:, 0]
        u = (pts - mean) @ axis
        v = (pts - mean) @ perp
        length = float(u.max() - u.min()) + RES
        width = float(v.max() - v.min()) + RES
        mats_set = sorted(set(int(g[p[0], p[1]]) for p in comp))
        rec = {
            "idx": ci, "cells": len(comp), "area": len(comp) * 4,
            "bbox": [round(float(cx.min()), 1), round(float(cx.max()), 1), round(float(cz.min()), 1), round(float(cz.max()), 1)],
            "L": round(length, 1), "W": round(width, 1),
            "center": [round(float(mean[0]), 1), round(float(mean[1]), 1)],
            "axis": [round(float(axis[0]), 3), round(float(axis[1]), 3)],
            "mats": mats_set,
        }
        out.append(rec)
        if len(comp) >= 15 or length >= 16.0:
            print(f"C{ci:2d}: n={len(comp):3d} area={rec['area']:4d} bbox={rec['bbox']} L={rec['L']:5.1f} W={rec['W']:4.1f} axis=({axis[0]:+.2f},{axis[1]:+.2f}) mats={mats_set}")

    with open(os.path.join(OUT_DIR, "free_comps_facecov.json"), "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
