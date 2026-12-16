#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Trace free roadside verge/sidewalk strips along the 4 arterial corridors by
walking along continuous non-asphalt bands bounded by asphalt.
Outputs plans for cycleway strips, guardrail runs, and median island slots.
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
        t[1:, 1:] |= m[:-1, :-1]; t[:-1, :-1] |= m[1:, 1:]
        t[1:, :-1] |= m[:-1, 1:]; t[:-1, 1:] |= m[1:, :-1]
        m = t
    return m


def main():
    g = np.load(os.path.join(OUT_DIR, "fsb_mat_grid_2m.npy"))
    cov = np.load(os.path.join(OUT_DIR, "existing_cov_2m.npy"))
    H, W = g.shape
    asph = (g == 0)
    asph_d1 = dilate(asph, 1)
    cov_d1 = dilate(cov, 1)
    wx = GX0 + (np.arange(W) + 0.5) * RES
    wz = GZ0 + (np.arange(H) + 0.5) * RES
    XX, ZZ = np.meshgrid(wx, wz)
    excl = ((XX >= 715.0) & (XX <= 885.0) & (ZZ >= 125.0) & (ZZ <= 245.0)) | \
           ((XX >= 540.0) & (XX <= 710.0) & (ZZ >= -80.0) & (ZZ <= 80.0))
    free = (~asph_d1) & (~cov_d1) & (~excl) & (g != 255)

    # For each arterial corridor, scan cross-sections perpendicular to rough road axis and find free segments
    corridors = [
        ("Nordhoff", 1040, 1245, -630, -360, "NS"),        # road runs roughly N-S
        ("Kirchbaunaer_Birken", 920, 1110, -350, -160, "NS"),
        ("Altenritter_East", 650, 1240, -710, -575, "EW"), # road runs roughly E-W
        ("FEA", 280, 780, -400, -220, "EW"),
    ]
    plans = {}
    for name, x0, x1, z0, z1, orient in corridors:
        ix0 = max(0, int((x0 - GX0) / RES)); ix1 = min(W, int((x1 - GX0) / RES))
        iz0 = max(0, int((z0 - GZ0) / RES)); iz1 = min(H, int((z1 - GZ0) / RES))
        sub_free = free[iz0:iz1, ix0:ix1]
        sub_g = g[iz0:iz1, ix0:ix1]
        sub_asph = asph[iz0:iz1, ix0:ix1]
        Hs, Ws = sub_free.shape
        print(f"\n=== {name} ({orient}) x=[{x0},{x1}] z=[{z0},{z1}] ===")
        if orient == "NS":
            # scan rows (z), find free x-segments that are 1..4 cells wide, adjacent (1 cell) to asphalt
            segs_by_z = []
            for j in range(Hs):
                z = GZ0 + (iz0 + j + 0.5) * RES
                row_f = sub_free[j]; row_a = sub_asph[j]
                i = 0
                while i < Ws:
                    if row_f[i]:
                        i1 = i
                        while i1 < Ws and row_f[i1]:
                            i1 += 1
                        w = i1 - i
                        # check proximity to asphalt within 2 cells
                        near = False
                        if i >= 1 and row_a[max(0, i - 2):i].any(): near = True
                        if i1 < Ws and row_a[i1:min(Ws, i1 + 2)].any(): near = True
                        if near and 1 <= w <= 5:
                            xm = GX0 + (ix0 + 0.5 * (i + i1 - 1) + 0.5) * RES
                            segs_by_z.append((z, round(xm, 1), w * RES))
                        i = i1
                    else:
                        i += 1
            # group into chains by tracking nearest x within 4m
            segs_by_z.sort()
            chains = []
            for z, xm, w in segs_by_z:
                placed = False
                for ch in chains:
                    lz, lx, lw = ch[-1]
                    if abs(xm - lx) <= 3.1 and abs(z - lz) <= 3.0:
                        ch.append((z, xm, w)); placed = True; break
                if not placed:
                    chains.append([(z, xm, w)])
            chains = [c for c in chains if len(c) >= 5]
            chains.sort(key=lambda c: -len(c))
            print(f"  NS free chains (len>=5 cells=10m): {len(chains)}")
            for ci, ch in enumerate(chains[:15]):
                zs = [p[0] for p in ch]; xs = [p[1] for p in ch]; ws = [p[2] for p in ch]
                print(f"  CH{ci:2d}: n={len(ch):2d} len={max(zs)-min(zs)+2:4.0f}m z=[{min(zs):6.0f},{max(zs):6.0f}] x=[{min(xs):5.1f},{max(xs):5.1f}] w={min(ws):.0f}..{max(ws):.0f}m")
            plans[name] = [{"n": len(ch), "z0": min(p[0] for p in ch), "z1": max(p[0] for p in ch),
                            "x0": min(p[1] for p in ch), "x1": max(p[1] for p in ch),
                            "w": max(p[2] for p in ch), "pts": [[p[1], p[0]] for p in ch]} for ch in chains[:20]]
        else:
            segs_by_x = []
            for i in range(Ws):
                x = GX0 + (ix0 + i + 0.5) * RES
                col_f = sub_free[:, i]; col_a = sub_asph[:, i]
                j = 0
                while j < Hs:
                    if col_f[j]:
                        j1 = j
                        while j1 < Hs and col_f[j1]:
                            j1 += 1
                        w = j1 - j
                        near = False
                        if j >= 1 and col_a[max(0, j - 2):j].any(): near = True
                        if j1 < Hs and col_a[j1:min(Hs, j1 + 2)].any(): near = True
                        if near and 1 <= w <= 5:
                            zm = GZ0 + (iz0 + 0.5 * (j + j1 - 1) + 0.5) * RES
                            segs_by_x.append((x, round(zm, 1), w * RES))
                        j = j1
                    else:
                        j += 1
            segs_by_x.sort()
            chains = []
            for x, zm, w in segs_by_x:
                placed = False
                for ch in chains:
                    lx, lz, lw = ch[-1]
                    if abs(zm - lz) <= 3.1 and abs(x - lx) <= 3.0:
                        ch.append((x, zm, w)); placed = True; break
                if not placed:
                    chains.append([(x, zm, w)])
            chains = [c for c in chains if len(c) >= 5]
            chains.sort(key=lambda c: -len(c))
            print(f"  EW free chains (len>=5 cells=10m): {len(chains)}")
            for ci, ch in enumerate(chains[:15]):
                xs = [p[0] for p in ch]; zs = [p[1] for p in ch]; ws = [p[2] for p in ch]
                print(f"  CH{ci:2d}: n={len(ch):2d} len={max(xs)-min(xs)+2:4.0f}m x=[{min(xs):6.0f},{max(xs):6.0f}] z=[{min(zs):5.1f},{max(zs):5.1f}] w={min(ws):.0f}..{max(ws):.0f}m")
            plans[name] = [{"n": len(ch), "x0": min(p[0] for p in ch), "x1": max(p[0] for p in ch),
                            "z0": min(p[1] for p in ch), "z1": max(p[1] for p in ch),
                            "w": max(p[2] for p in ch), "pts": [[p[0], p[1]] for p in ch]} for ch in chains[:20]]

    with open(os.path.join(OUT_DIR, "chains.json"), "w") as f:
        json.dump(plans, f, indent=1)


if __name__ == "__main__":
    main()
