#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build 1m face-coverage grids of existing redzone GLBs (excluding bz_redzone_arterial_edges)
for the 4 arterial ROIs, then scan for free strips (width 1.2-2.5m, length >= 8m) and
free median islands (enclosed between asphalt lanes).
Strictly ASCII / English.
"""

import json
import math
import os
import struct
import sys
from collections import deque

import numpy as np
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"

ROIS = [
    ("nordhoff", 1030.0, 1250.0, -640.0, -335.0),
    ("birken", 900.0, 1130.0, -360.0, -140.0),
    ("altenritter_e", 640.0, 1250.0, -720.0, -570.0),
    ("fea", 180.0, 790.0, -405.0, -205.0),
]


def build_cov_roi(name, x0, x1, z0, z1, res=1.0):
    W = int(round((x1 - x0) / res))
    H = int(round((z1 - z0) / res))
    im = Image.new("L", (W, H), 0)
    draw = ImageDraw.Draw(im)
    lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    ldir = rc.LANDMARKS_DIR
    n_glb = 0
    for b in lm["buildings"]:
        bid = b.get("id", "")
        if bid.startswith("bz_redzone_arterial_edges") or "_tree_" in bid or "tree_" in bid.lower():
            continue
        if not bid.startswith(("bz_", "zob_", "uf", "baunatal_", "theodor_heuss_allee")):
            continue
        rel = b.get("glb") or f"landmarks/{bid}.glb"
        p = os.path.join(ldir, os.path.basename(rel))
        if not os.path.exists(p):
            continue
        # quick bbox check using anchors/radius? Just read.
        try:
            raw = open(p, "rb").read()
            jlen = struct.unpack_from("<I", raw, 12)[0]
            g = json.loads(raw[20 : 20 + jlen].decode("utf-8", "replace"))
            bin_off = 20 + jlen + 8
            ax = float(b.get("x", 0.0)); az = float(b.get("z", 0.0))
            # rough bbox from scene bounds first
            hit = False
            for m in g.get("meshes", []):
                for pr in m.get("primitives", []):
                    acc = g["accessors"][pr["attributes"]["POSITION"]]
                    mn = acc.get("min"); mx = acc.get("max")
                    if mn and mx:
                        if ax + mx[0] < x0 or ax + mn[0] > x1 or az + mx[2] < z0 or az + mn[2] > z1:
                            continue
                    hit = True
                    bv = g["bufferViews"][acc["bufferView"]]
                    off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
                    cnt = acc["count"]
                    pos = np.frombuffer(raw, dtype=np.float32, count=cnt * 3, offset=off).reshape(-1, 3).astype(np.float64)
                    wx = pos[:, 0] + ax; wz = pos[:, 2] + az
                    if "indices" in pr:
                        iacc = g["accessors"][pr["indices"]]
                        ibv = g["bufferViews"][iacc["bufferView"]]
                        ioff = bin_off + ibv.get("byteOffset", 0) + iacc.get("byteOffset", 0)
                        icnt = iacc["count"]
                        ctype = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32}[iacc["componentType"]]
                        idx = np.frombuffer(raw, dtype=ctype, count=icnt, offset=ioff).reshape(-1, 3).astype(np.int64)
                    else:
                        idx = np.arange((cnt // 3) * 3, dtype=np.int64).reshape(-1, 3)
                    px = (wx - x0) / res; pz = (wz - z0) / res
                    tx = px[idx]; tz = pz[idx]
                    xmin = tx.min(axis=1); xmax = tx.max(axis=1)
                    zmin = tz.min(axis=1); zmax = tz.max(axis=1)
                    sel = (xmax >= 0) & (xmin < W) & (zmax >= 0) & (zmin < H)
                    for k in np.where(sel)[0]:
                        draw.polygon([(float(tx[k, 0]), float(tz[k, 0])),
                                      (float(tx[k, 1]), float(tz[k, 1])),
                                      (float(tx[k, 2]), float(tz[k, 2]))], fill=255)
            if hit:
                n_glb += 1
        except Exception as e:
            print("skip", bid, e)
    arr = np.array(im) > 0
    np.save(os.path.join(OUT_DIR, f"cov1m_{name}.npy"), arr)
    print(f"cov1m_{name}: {W}x{H} glbs={n_glb} covered={arr.mean()*100:.2f}%")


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


def scan_roi(name, x0, x1, z0, z1, res=1.0):
    g = np.load(os.path.join(OUT_DIR, f"grid1m_{name}.npy"))
    cov = np.load(os.path.join(OUT_DIR, f"cov1m_{name}.npy"))
    H, W = g.shape
    asph = (g == 0)
    # strict clearance: must not be asphalt, and not within 1 cell (1m) of asphalt -> conservative for >=0.25m
    asph_d = dilate(asph, 1)
    # existing GLB clearance: 0 (no dilation needed at 1m, exact footprint)
    wx = x0 + (np.arange(W) + 0.5) * res
    wz = z0 + (np.arange(H) + 0.5) * res
    XX, ZZ = np.meshgrid(wx, wz)
    excl_tha = (XX >= 715) & (XX <= 885) & (ZZ >= 125) & (ZZ <= 245)
    excl_zob = (XX >= 540) & (XX <= 710) & (ZZ >= -80) & (ZZ <= 80)
    nonasph = (~asph) & (g != 255)
    free = (~asph_d) & (~cov) & (~excl_tha) & (~excl_zob) & nonasph

    # 1) Free strips (1m grid): connected comps of free, measure via PCA
    visited = np.zeros_like(free, bool)
    comps = []
    for j in range(H):
        for i in range(W):
            if free[j, i] and not visited[j, i]:
                q = deque([(j, i)]); visited[j, i] = True; pts = []
                while q:
                    cj, ci = q.popleft(); pts.append((cj, ci))
                    for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nj, ni = cj + dj, ci + di
                        if 0 <= nj < H and 0 <= ni < W and free[nj, ni] and not visited[nj, ni]:
                            visited[nj, ni] = True; q.append((nj, ni))
                comps.append(pts)
    comps.sort(key=lambda c: -len(c))
    strips = []
    medians = []
    for ci, comp in enumerate(comps):
        if len(comp) < 6:
            break
        js = np.array([p[0] for p in comp]); is_ = np.array([p[1] for p in comp])
        cx = x0 + (is_ + 0.5) * res; cz = z0 + (js + 0.5) * res
        pts = np.column_stack([cx, cz])
        mean = pts.mean(axis=0)
        covm = (pts - mean).T @ (pts - mean) / len(pts)
        evals, evecs = np.linalg.eigh(covm)
        axis = evecs[:, -1]
        perp_ax = evecs[:, 0]
        u = (pts - mean) @ axis; v = (pts - mean) @ perp_ax
        length = float(u.max() - u.min()) + res
        width = float(v.max() - v.min()) + res
        # median test: for each cell, check if asphalt exists within 3 cells on both sides horizontally or vertically
        med_n = 0
        for jj, ii in comp:
            h_ok = asph[jj, max(0, ii - 3):ii].any() and asph[jj, ii + 1:min(W, ii + 4)].any()
            v_ok = asph[max(0, jj - 3):jj, ii].any() and asph[jj + 1:min(H, jj + 4), ii].any()
            if h_ok or v_ok:
                med_n += 1
        is_med = med_n >= max(2, 0.25 * len(comp))
        rec = {
            "idx": ci, "n": len(comp), "area": len(comp),
            "bbox": [round(float(cx.min()), 1), round(float(cx.max()), 1), round(float(cz.min()), 1), round(float(cz.max()), 1)],
            "L": round(length, 1), "W": round(width, 1),
            "center": [round(float(mean[0]), 1), round(float(mean[1]), 1)],
            "axis": [round(float(axis[0]), 3), round(float(axis[1]), 3)],
            "mats": sorted(set(int(g[p[0], p[1]]) for p in comp)),
            "med_frac": round(med_n / len(comp), 2),
            "cells_xz": [[round(float(x0 + (ii + 0.5) * res), 1), round(float(z0 + (jj + 0.5) * res), 1)] for jj, ii in comp],
        }
        if is_med and len(comp) >= 4:
            medians.append(rec)
        elif length >= 8.0 and 1.0 <= width <= 12.0:
            strips.append(rec)
    strips.sort(key=lambda r: -r["L"])
    medians.sort(key=lambda r: -r["area"])
    print(f"\n=== {name}: free cells={int(free.sum())} strips={len(strips)} medians={len(medians)} ===")
    for r in strips[:12]:
        print(f"  S r={r['idx']:3d} area={r['area']:4d}m2 bbox={r['bbox']} L={r['L']:5.1f} W={r['W']:4.1f} axis=({r['axis'][0]:+.2f},{r['axis'][1]:+.2f}) mats={r['mats']}")
    for r in medians[:12]:
        print(f"  M r={r['idx']:3d} area={r['area']:4d}m2 bbox={r['bbox']} L={r['L']:5.1f} W={r['W']:4.1f} mfrac={r['med_frac']} mats={r['mats']}")
    return {"strips": strips, "medians": medians}


def main():
    for name, x0, x1, z0, z1 in ROIS:
        build_cov_roi(name, x0, x1, z0, z1, 1.0)
    out = {}
    for name, x0, x1, z0, z1 in ROIS:
        out[name] = scan_roi(name, x0, x1, z0, z1, 1.0)
    with open(os.path.join(OUT_DIR, "sites_1m.json"), "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
