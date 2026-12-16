#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Clean 1m-grid strip analyzer: requires valid FSB ground (grid != 0, != 255),
not covered by existing GLB (cov1m), outside THA5-7 and ZOB plaza, >=1m from
asphalt (already verified at build time), and >=0.65m from crosswalk gullies/bollards.
Outputs JSON of concrete polyline strip candidates per arterial.
Strictly ASCII / English.
"""

import json
import math
import os
import sys
from collections import deque

import numpy as np

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"
CROSS_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_crosswalks"
ROIS = {
    "nordhoff": (1030, 1250, -640, -335),
    "birken": (900, 1130, -360, -140),
    "altenritter_e": (640, 1250, -720, -570),
    "fea": (180, 790, -405, -205),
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
    cw = json.load(open(os.path.join(CROSS_DIR, "mz_crosswalks_manifest.json")))
    gully_pts = [(it["x"], it["z"]) for it in cw["items"] if it["type"] in ("gully", "bollard")]

    all_strips = {}
    for name, (x0, x1, z0, z1) in ROIS.items():
        g = np.load(os.path.join(OUT_DIR, f"grid1m_{name}.npy"))
        cov = np.load(os.path.join(OUT_DIR, f"cov1m_{name}.npy"))
        H, W = g.shape
        wx = x0 + np.arange(W) + 0.5
        wz = z0 + np.arange(H) + 0.5
        XX, ZZ = np.meshgrid(wx, wz)

        asph = (g == 0)
        asph_d = dilate(asph, 1)  # >= 1m clear of asphalt
        cov_d = dilate(cov, 1)    # >= 1m clear of existing GLB
        excl = ((XX >= 715) & (XX <= 885) & (ZZ >= 125) & (ZZ <= 245)) | \
               ((XX >= 540) & (XX <= 710) & (ZZ >= -80) & (ZZ <= 80))
        valid = (~asph_d) & (~cov_d) & (~excl) & (g != 255)
        # gully clearance >= 0.65m
        for gx, gz in gully_pts:
            if x0 - 1 <= gx <= x1 + 1 and z0 - 1 <= gz <= z1 + 1:
                valid &= (((XX - gx) ** 2 + (ZZ - gz) ** 2) > 0.75 ** 2)

        visited = np.zeros((H, W), bool)
        comps = []
        for j in range(H):
            for i in range(W):
                if valid[j, i] and not visited[j, i]:
                    q = deque([(j, i)]); visited[j, i] = True; pts = []
                    while q:
                        cj, ci = q.popleft(); pts.append((cj, ci))
                        for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            nj, ni = cj + dj, ci + di
                            if 0 <= nj < H and 0 <= ni < W and valid[nj, ni] and not visited[nj, ni]:
                                visited[nj, ni] = True; q.append((nj, ni))
                    comps.append(pts)
        comps.sort(key=lambda c: -len(c))
        out = []
        print(f"\n=== {name}: valid cells={int(valid.sum())} comps>=8: {sum(1 for c in comps if len(c)>=8)} ===")
        for ci, comp in enumerate(comps[:30]):
            if len(comp) < 8:
                break
            js = np.array([p[0] for p in comp]); is_ = np.array([p[1] for p in comp])
            cx = x0 + is_ + 0.5; cz = z0 + js + 0.5
            pts = np.column_stack([cx, cz])
            mean = pts.mean(axis=0)
            covm = (pts - mean).T @ (pts - mean) / len(pts)
            evals, evecs = np.linalg.eigh(covm)
            axis = evecs[:, -1]; perp = evecs[:, 0]
            u = (pts - mean) @ axis; v = (pts - mean) @ perp
            L = float(u.max() - u.min()) + 1.0
            Wd = float(v.max() - v.min()) + 1.0
            mats = sorted(set(int(g[p[0], p[1]]) for p in comp))
            rec = {
                "idx": ci, "n": len(comp),
                "bbox": [round(float(cx.min()), 1), round(float(cx.max()), 1),
                         round(float(cz.min()), 1), round(float(cz.max()), 1)],
                "center": [round(float(mean[0]), 1), round(float(mean[1]), 1)],
                "L": round(L, 1), "W": round(Wd, 1),
                "axis": [round(float(axis[0]), 3), round(float(axis[1]), 3)],
                "mats": mats,
                "cells_xz": [[round(float(x0 + (ii + 0.5)), 1), round(float(z0 + (jj + 0.5)), 1)] for jj, ii in comp],
            }
            out.append(rec)
            if L >= 6.0 or len(comp) >= 12:
                print(f"  C{ci:2d}: n={len(comp):3d} bbox=({rec['bbox'][0]:.0f},{rec['bbox'][1]:.0f},{rec['bbox'][2]:.0f},{rec['bbox'][3]:.0f}) "
                      f"L={L:5.1f} W={Wd:4.1f} mats={mats}")
        all_strips[name] = out
    with open(os.path.join(OUT_DIR, "clean_strips.json"), "w") as f:
        json.dump(all_strips, f, indent=1)


if __name__ == "__main__":
    main()
