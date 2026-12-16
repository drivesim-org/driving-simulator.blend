#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
find_sites_all_zones.py -- Per-zone verified courtyard site finder across
Z1, Z2, Z3, Z4, Z6, Z7 (strictly excluding THA 5-7 and ZOB).
Reports candidate garage rows, Muelltonnenboxen, and bike hoop racks near
existing buildings with exact FSB asphalt clearance, building footprint
clearance, tree clearance, and flatness checks.
Strictly ASCII/English identifiers and output.
"""

import json
import math
import os
import struct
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
H, W = MAT.shape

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


occ_all = OCC | MASKS
excl = np.zeros((H, W), dtype=bool)

def set_excl(xa, xb, za, zb):
    ix0, ix1 = int(round((xa - X0) / RES)), int(round((xb - X0) / RES))
    iz0, iz1 = int(round((za - Z0) / RES)), int(round((zb - Z0) / RES))
    excl[max(0, iz0):min(H, iz1), max(0, ix0):min(W, ix1)] = True

set_excl(715.0, 885.0, 125.0, 245.0)   # THA 5-7 + 5m pad
set_excl(515.0, 740.0, -100.0, 100.0)  # ZOB + 5m pad

# strict buffers: >= 1.0m from buildings/masks -> dilate 2 cells (1.0m) plus exact check 1.2m
occ_dil = dilate(occ_all, 2)
asph_dil = dilate(MAT == 0, 2)
tree_dil = dilate(TREE, 2)  # 2m + 1m = 3m
free = IN_RZ & (~excl) & (~occ_dil) & (~asph_dil) & (~tree_dil) & np.isin(MAT, (2, 3, 7, 8, 9, 12)) & (MAT != 0) & (~occ_all) & (~TREE)

idx = fx.ExactFSBIndex()
rz = rc.RedZoneMask()

# nearest building/mask pixel distance map via BFS (in 0.5m cells, capped at 80 cells=40m)
from collections import deque
bdg_dist = np.full((H, W), 999, dtype=np.int16)
q = deque()
ys, xs = np.where(occ_all)
# subsample boundary? No, push all occ cells (about 1.6M? too many). Instead compute distance via box checks for candidates only.
print(f"Scan ready: free_cells={int(free.sum())}")


def exact_check(cx, cz, L, Wd, yaw_deg, asph_pad=0.65, bldg_pad=1.15, tree_min=3.0):
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    hl, hw = L * 0.5, Wd * 0.5
    hs = []
    # Perimeter + interior grid of footprint
    n_u = max(4, int(math.ceil(L / 0.8)))
    n_v = max(3, int(math.ceil(Wd / 0.8)))
    for su in np.linspace(-1.0, 1.0, n_u + 1):
        for sv in np.linspace(-1.0, 1.0, n_v + 1):
            px = cx + (su * hl) * ca - (sv * hw) * sa
            pz = cz + (su * hl) * sa + (sv * hw) * ca
            # RedZoneMask
            if not rz.contains(px, pz, margin_px=0):
                return None, "rz"
            # Excl THA/ZOB
            if 715.0 <= px <= 885.0 and 125.0 <= pz <= 245.0:
                return None, "tha"
            if 515.0 <= px <= 740.0 and -100.0 <= pz <= 100.0:
                return None, "zob"
            # FSB asphalt clear
            if idx.has_asphalt_pad(px, pz, pad=asph_pad):
                return None, "asph"
            # Asphalt on cell grid
            ix = int(round((px - X0) / RES))
            iz = int(round((pz - Z0) / RES))
            if not (0 <= ix < W and 0 <= iz < H):
                return None, "oob"
            if MAT[iz, ix] == 0 or not IN_RZ[iz, ix]:
                return None, "mat"
            # bldg clearance: check cells in ring up to bldg_pad
            r_c = int(math.ceil(bldg_pad / RES))
            ix0, ix1 = max(0, ix - r_c), min(W, ix + r_c + 1)
            iz0, iz1 = max(0, iz - r_c), min(H, iz + r_c + 1)
            if occ_all[iz0:iz1, ix0:ix1].any():
                # verify exact distance
                sub = occ_all[iz0:iz1, ix0:ix1]
                oy, ox = np.where(sub)
                dx = (ox + ix0 - ix) * RES
                dz = (oy + iz0 - iz) * RES
                if np.any(dx * dx + dz * dz < bldg_pad * bldg_pad):
                    return None, "bldg"
            # tree clearance
            rt = int(math.ceil(tree_min / RES))
            ix0t, ix1t = max(0, ix - rt), min(W, ix + rt + 1)
            iz0t, iz1t = max(0, iz - rt), min(H, iz + rt + 1)
            if TREE[iz0t:iz1t, ix0t:ix1t].any():
                return None, "tree"
            hs.append(idx.hgt_at(px, pz))
    hmin, hmax = min(hs), max(hs)
    if hmax - hmin > 0.35:
        return None, "slope"
    return (hmin, hmax), "ok"


def search_zone(zone_key, L, Wd, step_m=0.5, max_n=25, near_min=1200):
    zx0, zx1, zz0, zz1 = ZONES[zone_key]
    cands = []
    for yaw in (0, 90):
        a, b = (L, Wd) if yaw == 0 else (Wd, L)
        nx = int(round(a / RES))
        nz = int(round(b / RES))
        st = max(1, int(round(step_m / RES)))
        ix_min = max(0, int((zx0 - X0) / RES))
        ix_max = min(W - nx, int((zx1 - X0) / RES) - nx)
        iz_min = max(0, int((zz0 - Z0) / RES))
        iz_max = min(H - nz, int((zz1 - Z0) / RES) - nz)
        if ix_max <= ix_min or iz_max <= iz_min:
            continue
        # Build integral image once outside loop? do local slice
        sub = free[iz_min:iz_max + nz + 1, ix_min:ix_max + nx + 1]
        ii = np.zeros((sub.shape[0] + 1, sub.shape[1] + 1), dtype=np.int32)
        ii[1:, 1:] = sub.astype(np.int32).cumsum(0).cumsum(1)
        ys_a = np.arange(0, (iz_max - iz_min) + 1, st)
        xs_a = np.arange(0, (ix_max - ix_min) + 1, st)
        Y = ys_a[:, None]
        X = xs_a[None, :]
        S = ii[Y + nz, X + nx] - ii[Y, X + nx] - ii[Y + nz, X] + ii[Y, X]
        gj, gi = np.where(S == nx * nz)
        for j, i in zip(gj, gi):
            ix0 = ix_min + int(xs_a[i])
            iz0 = iz_min + int(ys_a[j])
            cx = X0 + (ix0 + nx * 0.5) * RES
            cz = Z0 + (iz0 + nz * 0.5) * RES
            n_by = int(occ_all[max(0, iz0 - 40):min(H, iz0 + nz + 40),
                               max(0, ix0 - 40):min(W, ix0 + nx + 40)].sum())
            if n_by < near_min:
                continue
            cands.append((n_by, cx, cz, yaw))
    cands.sort(reverse=True)
    picked = []
    for nb, cx, cz, yaw in cands:
        if any(math.hypot(cx - p["cx"], cz - p["cz"]) < 25.0 for p in picked):
            continue
        res, reason = exact_check(cx, cz, L, Wd, yaw)
        if res is None:
            continue
        hmin, hmax = res
        picked.append({
            "zone": zone_key, "cx": round(cx, 2), "cz": round(cz, 2),
            "L": L, "W": Wd, "yaw": yaw,
            "hmin": round(hmin, 3), "hmax": round(hmax, 3),
            "hrange": round(hmax - hmin, 3), "nb": nb,
        })
        if len(picked) >= max_n:
            break
    return picked


for zk in ("Z1", "Z2", "Z3", "Z4", "Z6", "Z7"):
    print(f"\n==================== {zk} ====================")
    for label, L, Wd in [
        ("g4", 12.6, 3.1),
        ("g3", 9.45, 3.1),
        ("g2", 6.3, 3.1),
        ("b4", 3.4, 1.35),
        ("b2", 1.8, 1.35),
        ("bk", 3.3, 0.75),
    ]:
        res = search_zone(zk, L, Wd, step_m=0.5, max_n=12, near_min=1500 if label.startswith("g") else 800)
        print(f"  -- {label} ({L}x{Wd}): {len(res)}")
        for r in res[:8]:
            print(f"     ({r['cx']:7.1f},{r['cz']:7.1f}) yaw={r['yaw']:2d} h=({r['hmin']:.2f}..{r['hmax']:.2f} d={r['hrange']:.2f}) nb={r['nb']}")
