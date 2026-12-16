#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
find_final_sites.py -- Fast exact courtyard site finder across Z1..Z7
(strictly excluding THA 5-7 and ZOB) for real-depth Fertiggaragen (5.4 m deep),
Muelltonnenboxen, and Fahrrad-Anlehnbuegel, allowing both paved FSB ground
and flat raw terrain (mat=255), while strictly excluding GM_ASPHALT (mat=0).
Strictly ASCII/English identifiers and output.
"""

import json
import math
import os
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MICROZONES_DIR = os.path.dirname(BASE_DIR)
REDZONE_DIR = os.path.dirname(MICROZONES_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSS_DIR = os.path.join(MICROZONES_DIR, "mz_crosswalks")
for _p in (CROSS_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx

SCAN = np.load(os.path.join(BASE_DIR, "courtyard_scan.npz"))
MAT = SCAN["mat"]
OCC = SCAN["occ"]
MASKS = SCAN["masks"]
TREE = SCAN["tree"]
IN_RZ = SCAN["in_rz"]
with open(os.path.join(BASE_DIR, "courtyard_scan_meta.json"), "r", encoding="utf-8") as f:
    META = json.load(f)
X0, Z0, RES = float(META["x0"]), float(META["z0"]), float(META["res"])
X1, Z1 = float(META["x1"]), float(META["z1"])
H, W = MAT.shape

idx = fx.ExactFSBIndex()
rz = rc.RedZoneMask()
occ_all = OCC | MASKS

ZONES = {
    "Z1": (-460.0, 155.0, -820.0, -110.0),
    "Z2": (155.0, 695.0, -820.0, -345.0),
    "Z3": (155.0, 760.0, -345.0, -115.0),
    "Z4": (695.0, 1260.0, -815.0, -220.0),
    "Z6": (390.0, 565.0, -220.0, 310.0),
    "Z7": (565.0, 1120.0, 115.0, 345.0),
}


def dilate(mask, r):
    if r <= 0:
        return mask.copy()
    out = np.zeros_like(mask, dtype=bool)
    yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
    disk = (xx * xx + yy * yy) <= (r * r + 0.5)
    for dy, dx in zip(*np.where(disk)):
        dy -= r
        dx -= r
        sy0 = max(0, -dy); sy1 = min(H, H - dy)
        sx0 = max(0, -dx); sx1 = min(W, W - dx)
        dy0 = max(0, dy); dy1 = min(H, H + dy)
        dx0 = max(0, dx); dx1 = min(W, W + dx)
        out[dy0:dy1, dx0:dx1] |= mask[sy0:sy1, sx0:sx1]
    return out


# Strict grid: 1.5m from GLB/masks (dilate 3), 1.0m from asphalt (dilate 2), 3m from trees
occ_dil = dilate(occ_all, 3)
asph_dil = dilate(MAT == 0, 2)
tree_dil = dilate(TREE, 2)
FREE = IN_RZ & (~occ_dil) & (~asph_dil) & (~tree_dil) & (MAT != 0) & (~occ_all) & (~TREE)

excl = np.zeros((H, W), dtype=bool)
def set_excl(xa, xb, za, zb):
    ix0, ix1 = int(round((xa - X0) / RES)), int(round((xb - X0) / RES))
    iz0, iz1 = int(round((za - Z0) / RES)), int(round((zb - Z0) / RES))
    excl[max(0, iz0):min(H, iz1), max(0, ix0):min(W, ix1)] = True
set_excl(715.0, 885.0, 125.0, 245.0)
set_excl(515.0, 740.0, -100.0, 100.0)
FREE &= ~excl

print(f"[find] FREE cells={int(FREE.sum())}", flush=True)
ii = np.zeros((H + 1, W + 1), dtype=np.int32)
ii[1:, 1:] = FREE.astype(np.int32).cumsum(0).cumsum(1)


def exact_check(cx, cz, L, Wd, yaw, asph_pad=0.55, bldg_pad=1.15):
    rad = math.radians(yaw); ca, sa = math.cos(rad), math.sin(rad)
    hl, hw = L * 0.5, Wd * 0.5
    hs = []
    nu = max(4, int(math.ceil(L / 1.0)))
    nv = max(3, int(math.ceil(Wd / 1.0)))
    for su in np.linspace(-1.0, 1.0, nu + 1):
        for sv in np.linspace(-1.0, 1.0, nv + 1):
            px = cx + (su * hl) * ca - (sv * hw) * sa
            pz = cz + (su * hl) * sa + (sv * hw) * ca
            if not rz.contains(px, pz, margin_px=0):
                return None
            if 710.0 <= px <= 890.0 and 120.0 <= pz <= 250.0:
                return None
            if 515.0 <= px <= 740.0 and -100.0 <= pz <= 100.0:
                return None
            if idx.has_asphalt_pad(px, pz, pad=asph_pad):
                return None
            ix = int(round((px - X0) / RES)); iz = int(round((pz - Z0) / RES))
            if not (0 <= ix < W and 0 <= iz < H):
                return None
            if MAT[iz, ix] == 0 or not IN_RZ[iz, ix]:
                return None
            r = int(math.ceil(bldg_pad / RES))
            if occ_all[max(0, iz - r):min(H, iz + r + 1), max(0, ix - r):min(W, ix + r + 1)].any():
                sub = occ_all[max(0, iz - r):min(H, iz + r + 1), max(0, ix - r):min(W, ix + r + 1)]
                oy, ox = np.where(sub)
                dy = (oy + max(0, iz - r) - iz) * RES
                dx = (ox + max(0, ix - r) - ix) * RES
                if (dx * dx + dy * dy).min() < bldg_pad * bldg_pad - 1e-6:
                    return None
            rt = 6
            if TREE[max(0, iz - rt):min(H, iz + rt + 1), max(0, ix - rt):min(W, ix + rt + 1)].any():
                return None
            hs.append(idx.hgt_at(px, pz))
    if max(hs) - min(hs) > 0.30:
        return None
    return (min(hs), max(hs))


def search_zone(zk, L, Wd, max_out=12):
    zx0, zx1, zz0, zz1 = ZONES[zk]
    cands = []
    for yaw in (0, 90):
        a, b = (L, Wd) if yaw == 0 else (Wd, L)
        nx = int(round(a / RES))
        nz = int(round(b / RES))
        ix_min = max(0, int((zx0 - X0) / RES))
        ix_max = min(W - nx, int((zx1 - X0) / RES) - nx)
        iz_min = max(0, int((zz0 - Z0) / RES))
        iz_max = min(H - nz, int((zz1 - Z0) / RES) - nz)
        if ix_max < ix_min or iz_max < iz_min:
            continue
        ys = np.arange(iz_min, iz_max + 1, 2)
        xs = np.arange(ix_min, ix_max + 1, 2)
        Y = ys[:, None]; X = xs[None, :]
        S = ii[Y + nz, X + nx] - ii[Y, X + nx] - ii[Y + nz, X] + ii[Y, X]
        gj, gi = np.where(S == nx * nz)
        for j, i in zip(gj, gi):
            ix0 = int(xs[i]); iz0 = int(ys[j])
            cx = X0 + (ix0 + nx * 0.5) * RES
            cz = Z0 + (iz0 + nz * 0.5) * RES
            nb = int(occ_all[max(0, iz0 - 50):min(H, iz0 + nz + 50),
                             max(0, ix0 - 50):min(W, ix0 + nx + 50)].sum())
            if nb < 1200:
                continue
            cands.append((nb, cx, cz, yaw))
    cands.sort(reverse=True)
    picked = []
    for nb, cx, cz, yaw in cands:
        if any(math.hypot(cx - p[1], cz - p[2]) < 20.0 for p in picked):
            continue
        res = exact_check(cx, cz, L, Wd, yaw)
        if res is None:
            continue
        hmin, hmax = res
        picked.append((nb, round(cx, 2), round(cz, 2), yaw, round(hmin, 2), round(hmax, 2)))
        if len(picked) >= max_out:
            break
    return picked


for zk in ("Z1", "Z2", "Z3", "Z4", "Z6", "Z7"):
    print(f"\n=== {zk} ===")
    for label, L, Wd in [
        ("g4 12.6x5.4", 12.6, 5.4),
        ("g3 9.45x5.4", 9.45, 5.4),
        ("g2 6.3x5.4", 6.3, 5.4),
    ]:
        res = search_zone(zk, L, Wd, max_out=12)
        print(f"  {label}: {len(res)}")
        for r in res[:8]:
            print(f"    ({r[1]:7.1f},{r[2]:7.1f}) yaw={r[3]:2d} h=({r[4]:.2f}..{r[5]:.2f}) nb={r[0]}")
