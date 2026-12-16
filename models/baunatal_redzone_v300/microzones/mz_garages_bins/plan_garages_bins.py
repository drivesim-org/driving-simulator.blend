#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
plan_garages_bins.py -- Find verified free courtyard/verge sites across
Baunatal Red-Zone (Z1, Z2, Z3, Z4, Z6, Z7; excluding THA 5-7 and ZOB) for
German Fertiggaragen, Mülltonnenboxen (4-color bin enclosures), and
Fahrrad-Anlehnbügel (galvanized bicycle hoops).

outputs garages_bins_plan.json for build_garages_bins.py.
Strictly ASCII/English identifiers and JSON output.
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

SCAN_NPZ = os.path.join(BASE_DIR, "courtyard_scan.npz")
SCAN_META = os.path.join(BASE_DIR, "courtyard_scan_meta.json")
PLAN_JSON = os.path.join(BASE_DIR, "garages_bins_plan.json")

SCAN = np.load(SCAN_NPZ)
MAT = SCAN["mat"]
OCC = SCAN["occ"]
MASKS = SCAN["masks"]
TREE = SCAN["tree"]
IN_RZ = SCAN["in_rz"]
with open(SCAN_META, "r", encoding="utf-8") as f:
    META = json.load(f)

X0, Z0, RES = float(META["x0"]), float(META["z0"]), float(META["res"])
H, W = MAT.shape


def dilate(mask, r_cells):
    if r_cells <= 0:
        return mask.copy()
    out = np.zeros_like(mask, dtype=bool)
    H_, W_ = mask.shape
    # separable square dilation then optionally circle approx; for rectangular clearance
    # exact Euclidean dilation via disk
    yy, xx = np.ogrid[-r_cells:r_cells + 1, -r_cells:r_cells + 1]
    disk = (xx * xx + yy * yy) <= (r_cells * r_cells + 0.5)
    for dy, dx in zip(*np.where(disk)):
        dy -= r_cells
        dx -= r_cells
        sy0 = max(0, -dy); sy1 = min(H_, H_ - dy)
        sx0 = max(0, -dx); sx1 = min(W_, W_ - dx)
        dy0 = max(0, dy); dy1 = min(H_, H_ + dy)
        dx0 = max(0, dx); dx1 = min(W_, W_ + dx)
        out[dy0:dy1, dx0:dx1] |= mask[sy0:sy1, sx0:sx1]
    return out


print("[plan] Building strict clearance grids...", flush=True)
# Strict buffers:
# - >= 1.0 m from existing GLB/buildings -> dilate by 1.0m = 2 cells (plus footprint itself requires >= 1.0 m gap)
# Let's require clearance >= 1.2 m (3 cells) from occ|masks to have safety margin on exact audit!
occ_dil = dilate(OCC | MASKS, 3)  # ~1.5 m clearance from existing GLB/masks
# - >= 0.50 m from GM_ASPHALT -> use 4 cells = 2.0 m for scan candidates (final exact audit requires >= 0.50m)
asph_dil = dilate(MAT == 0, 4)
# - trees: TREE already 2.0m radius; dilate by 2 more cells (1m) -> >= 3.0m from trunk
tree_dil = dilate(TREE, 3)

# Exclude THA 5-7 (720..880, 130..240) with 10m pad, ZOB (520..735, -95..95) with 5m pad
excl = np.zeros((H, W), dtype=bool)
def set_excl(xa, xb, za, zb):
    ix0, ix1 = int(round((xa - X0) / RES)), int(round((xb - X0) / RES))
    iz0, iz1 = int(round((za - Z0) / RES)), int(round((zb - Z0) / RES))
    excl[max(0, iz0):min(H, iz1), max(0, ix0):min(W, ix1)] = True
set_excl(710.0, 890.0, 120.0, 250.0)   # THA 5-7 + 10m pad
set_excl(515.0, 740.0, -100.0, 100.0)  # ZOB + 5m pad

# Allowed material: non-asphalt (2=paving, 3=sett, 7=sidewalk, 9=verge, 8=kerb, 12=path)
valid_mat = np.isin(MAT, (2, 3, 7, 8, 9, 12))
# Free cell means inside redzone, not excluded, non-asphalt, not occupied/masks/tree
FREE_STRICT = IN_RZ & (~excl) & (~occ_dil) & (~asph_dil) & (~tree_dil) & valid_mat & (MAT != 0) & (~OCC) & (~MASKS) & (~TREE)
print(f"[plan] FREE_STRICT cells: {int(FREE_STRICT.sum())} ({FREE_STRICT.mean()*100:.2f}%)", flush=True)

# Zone membership filter: Z1, Z2, Z3, Z4, Z6, Z7 only
ZONES_ALLOWED = {
    "Z1": (-460.0, 155.0, -820.0, -110.0),
    "Z2": (155.0, 695.0, -820.0, -345.0),
    "Z3": (155.0, 760.0, -345.0, -115.0),
    "Z4": (695.0, 1260.0, -815.0, -220.0),
    "Z6": (390.0, 565.0, -220.0, 310.0),
    "Z7": (565.0, 1120.0, 115.0, 345.0),
}
zone_of = np.full((H, W), "", dtype=object)
for zk, (xa, xb, za, zb) in ZONES_ALLOWED.items():
    ix0, ix1 = int(round((xa - X0) / RES)), int(round((xb - X0) / RES))
    iz0, iz1 = int(round((za - Z0) / RES)), int(round((zb - Z0) / RES))
    zone_of[max(0, iz0):min(H, iz1), max(0, ix0):min(W, ix1)] = zk
FREE_STRICT &= (zone_of != "")

# Existing building proximity mask (to place in residential courtyards near buildings, not middle of nowhere)
# dilate OCC|MASKS by 65m? Instead compute rough distance via coarse grid.
occ_all = OCC | MASKS
# Coarse distance to nearest building/GLB structure: check neighborhood within 40m (80 cells) - too slow full grid.
# Instead check local presence of occ within 15..55m when scoring candidates.

idx = fx.ExactFSBIndex()
mask_rz = rc.RedZoneMask()

def check_exact_rect(cx, cz, L, W_dim, yaw_deg, extra_asph_pad=0.60, extra_occ_pad=1.0):
    """Exact FSB check on footprint rectangle corners/grid + height flatness."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    # u = (ca, sa) direction along length L; v = (-sa, ca) perpendicular
    hl, hw = L * 0.5, W_dim * 0.5
    # Check grid points along footprint and buffer box for asphalt / building
    heights = []
    # Sample points on perimeter (with buffer for asphalt/occ)
    # Exact FSB asphalt check on footprint + 0.5m ring
    for su in np.linspace(-1.0, 1.0, max(3, int(L / 1.0) + 1)):
        for sv in np.linspace(-1.0, 1.0, max(3, int(W_dim / 0.8) + 1)):
            px = cx + (su * hl) * ca + (sv * hw) * (-sa)
            pz = cz + (su * hl) * sa + (sv * hw) * (ca)
            # Check strict grid cell
            ix = int(round((px - X0) / RES))
            iz = int(round((pz - Z0) / RES))
            if not (0 <= ix < W and 0 <= iz < H):
                return None
            if not FREE_STRICT[iz, ix]:
                return None
            # Exact FSB asphalt check with pad
            if idx.has_asphalt_pad(px, pz, pad=extra_asph_pad):
                return None
            # Exact mask
            if not mask_rz.contains(px, pz, margin_px=0):
                return None
            heights.append(idx.hgt_at(px, pz))
    # Also check outer ring of asphalt pad = 0.55m
    # heights flatness
    hmin, hmax = min(heights), max(heights)
    if (hmax - hmin) > 0.45:
        return None
    return (cz, cx, hmin, hmax, hmax - hmin)


def search_size(L, W_dim, cell_step_m=1.0, max_candidates=200):
    """Sliding window over FREE_STRICT using integral image for fast rectangle emptiness."""
    # Integral image of FREE_STRICT boolean
    ii = np.zeros((H + 1, W + 1), dtype=np.int32)
    ii[1:, 1:] = FREE_STRICT.astype(np.int32).cumsum(axis=0).cumsum(axis=1)

    def rect_all_free(x_min, x_max, z_min, z_max):
        # inclusive-exclusive indices
        if x_min < 0 or z_min < 0 or x_max > W or z_max > H:
            return False
        s = ii[z_max, x_max] - ii[z_min, x_max] - ii[z_max, x_min] + ii[z_min, x_min]
        area = (z_max - z_min) * (x_max - x_min)
        return s == area

    # Test axis-aligned rectangles only first, and rotated in 15° steps
    cands = []
    # Search axis-aligned in 4 orientations (0 and 90 deg cover L x W or W x L)
    sizes = [(L, W_dim), (W_dim, L)]
    for (a, b) in sizes:
        nx = int(round(a / RES))
        nz = int(round(b / RES))
        step = max(1, int(round(cell_step_m / RES)))
        ys = range(0, H - nz + 1, step)
        xs = range(0, W - nx + 1, step)
        # Vectorized check via ii
        ys_arr = np.arange(0, H - nz + 1, step)
        xs_arr = np.arange(0, W - nx + 1, step)
        if len(ys_arr) == 0 or len(xs_arr) == 0:
            continue
        Y_idx = ys_arr[:, None]
        X_idx = xs_arr[None, :]
        S = ii[Y_idx + nz, X_idx + nx] - ii[Y_idx, X_idx + nx] - ii[Y_idx + nz, X_idx] + ii[Y_idx, X_idx]
        good = (S == nx * nz)
        gj, gi = np.where(good)
        for j, i in zip(gj, gi):
            ix0 = int(xs_arr[i])
            iz0 = int(ys_arr[j])
            cx = X0 + (ix0 + nx * 0.5) * RES
            cz = Z0 + (iz0 + nz * 0.5) * RES
            zk = zone_of[min(H - 1, iz0 + nz // 2), min(W - 1, ix0 + nx // 2)]
            if not zk:
                continue
            # Check local building presence within 8..60m for courtyard authenticity
            ix_c, iz_c = int((cx - X0) / RES), int((cz - Z0) / RES)
            # Fast check ring at radius ~12-35m
            lx0 = max(0, ix_c - 90); lx1 = min(W, ix_c + 90)
            lz0 = max(0, iz_c - 90); lz1 = min(H, iz_c + 90)
            near_bldg = int(occ_all[lz0:lz1, lx0:lx1].sum())
            cands.append({
                "cx": round(cx, 2), "cz": round(cz, 2),
                "L": round(a, 2), "W": round(b, 2),
                "yaw": 0.0 if a == L else 90.0,
                "zone": zk, "near_bldg": near_bldg,
            })
    print(f"[plan] size {L}x{W_dim}: raw axis-aligned candidates={len(cands)}", flush=True)
    # Deduplicate close candidates and sort by proximity to buildings + zone diversity
    cands.sort(key=lambda c: -c["near_bldg"])
    picked = []
    for c in cands:
        if any(math.hypot(c["cx"] - p["cx"], c["cz"] - p["cz"]) < 35.0 for p in picked):
            continue
        # Exact check
        res = check_exact_rect(c["cx"], c["cz"], c["L"], c["W"], c["yaw"])
        if res is None:
            continue
        _, _, hmin, hmax, hrange = res
        c["hmin"] = round(hmin, 3)
        c["hmax"] = round(hmax, 3)
        c["hrange"] = round(hrange, 3)
        picked.append(c)
        if len(picked) >= max_candidates:
            break
    return picked

# Search for garage rows (2-bay 6.2 x 3.1, 3-bay 9.3 x 3.1, 4-bay 12.4 x 3.1)
garages = []
for L, W_d, kind in [(12.4, 3.15, "garage_4bay"), (9.3, 3.15, "garage_3bay"), (6.2, 3.15, "garage_2bay")]:
    res = search_size(L, W_d, cell_step_m=1.0, max_candidates=40)
    for r in res:
        r["kind"] = kind
        r["bays"] = int(round(L / 3.1))
    garages.extend(res)

# Search for Mülltonnenbox enclosures (4-bin 3.0 x 1.25, 2-bin 1.6 x 1.25)
bins = []
for L, W_d, kind in [(3.0, 1.25, "bins_4col"), (1.65, 1.25, "bins_2col")]:
    res = search_size(L, W_d, cell_step_m=1.0, max_candidates=40)
    for r in res:
        r["kind"] = kind
    bins.extend(res)

# Search for bike hoops (4 hoops 3.0 x 0.65)
bikes = search_size(3.0, 0.65, cell_step_m=1.0, max_candidates=40)
for r in bikes:
    r["kind"] = "bike_hoops_4"

print(f"Found candidates: garages={len(garages)}, bins={len(bins)}, bikes={len(bikes)}")
for label, arr in (("GARAGE", garages), ("BINS", bins), ("BIKES", bikes)):
    print(f"--- {label} top 15 ---")
    for c in arr[:15]:
        print(f"  {c['kind']:12s} {c['zone']} ({c['cx']:7.1f},{c['cz']:7.1f}) yaw={c['yaw']:4.0f} h=({c['hmin']:.2f}..{c['hmax']:.2f} d={c['hrange']:.2f}) near={c['near_bldg']}")

with open(PLAN_JSON, "w", encoding="utf-8") as f:
    json.dump({"garages": garages, "bins": bins, "bikes": bikes}, f, indent=2, ensure_ascii=True)
print(f"Saved {PLAN_JSON}")
