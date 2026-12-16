#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Forensic FSB extractor for Baunatal Red-Zone Z7 (bz_theodor_heuss_south_loop).
Territory: x in [565.0 .. 1120.0], z in [115.0 .. 345.0] (DriveSim UTM 32N metres).

Extracts:
  - Exact individual OSM building polygons from FSB collQ/collCnt + real heights.
  - Classifies every hero, garage, carport, tower, and uncovered FSB building into
    3 clean building GLB buckets:
      1. tha57_widelot : THA #5/#7, east-facing/west-facing brick garages, #1-3 house,
                         Praxis Klingmann + 1F annex, diagonal & echelon white garages,
                         wide parking lot carports & curved garages, Mozartstr. 3/5/7/9
                         & Mozartstr. 7-9 garage court.
      2. tha_west      : THA #11-#15, Schubertstr. 2 brick corner, THA #17-#21 (#19 arched
                         stairwell tower), THA #23-#25 + rear garages, THA #27-#29
                         (Fahrschule terrace), Wagnerstr. 8/8a.
      3. tha_north_east: Duererstr. 1/3/5 green-coping 4F slabs, Kaethe-Kollwitz-Weg 11-15
                         south bend, north L-shaped precast garage row opposite #19.
  - Exact 0.25m FSB asphalt raster (ground_a8 == 0) & sidewalk raster (ground_a8 == 2).
  - Exact traced Theodor-Heuss-Allee north/south asphalt edges & eastern median gap,
    plus Mozartstrasse entry & wide parking lot asphalt boundaries.
  - Guarantees strictly disjoint masks against ALL retained landmarks.
Strictly English/German (ZERO Cyrillic).
"""

import fcntl
import gzip
import json
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

OUT_JSON = os.path.join(BASE_DIR, "z7_data.json")
ASPH_NPY = os.path.join(BASE_DIR, "z7_asph_grid.npy")
SIDEWALK_NPY = os.path.join(BASE_DIR, "z7_sidewalk_grid.npy")
ASPH_META = os.path.join(BASE_DIR, "z7_asph_meta.json")
ADDR_GZ = "/home/user/.cache/drivesim-map/addresses.json.gz"

TILES = [(401, 400), (402, 400), (401, 399), (402, 399)]
Z7_BBOX = (565.0, 1120.0, 115.0, 345.0)
GRID_X0, GRID_X1 = 555.0, 1130.0
GRID_Z0, GRID_Z1 = 100.0, 355.0
GRID_RES = 0.25

# 13 legacy individual THA landmarks wholly replaced & upgraded by Z7
REPLACED_IDS = [
    "theodor_heuss_allee_5_7",
    "baunatal_garage_row_west",
    "baunatal_garage_row_east",
    "theodor_heuss_allee_7_waste_bins",
    "theodor_heuss_allee_1_3_tower",
    "theodor_heuss_allee_1_3_block",
    "theodor_heuss_allee_11_15",
    "theodor_heuss_allee_17_21",
    "theodor_heuss_allee_23_25",
    "theodor_heuss_allee_27_29",
    "theodor_heuss_allee_north_3",
    "theodor_heuss_allee_north_5",
    "theodor_heuss_allee_streetscape",
]

OWN_IDS = {
    "bz_z7_tha_5_7_garages_1_3",
    "bz_z7_klingmann_widelot_garages",
    "bz_z7_mozart_towers_3_9",
    "bz_z7_tha_west_11_29",
    "bz_z7_tha_north_eastcurve",
    "bz_z7_tha_streetscape",
}

# Exact retained masks for multi-zone neighbor sectors whose coarse single mask
# previously overlapped Z7 (we never delete them; we preserve 100% of their non-Z7 geometry!)
REFINED_NEIGHBOR_MASKS = {
    "baunatal_maximilian_kolbe_south": [
        # All Kirchbaunaer Str. 15-19, tram crossing, Im Wiesental, bdks Diakonie & east blocks (x >= 1054)
        (1054.0, 1192.0, -224.0, 245.0),
    ],
    "zob_sector_east_towers": [
        # All ZOB east towers & Duererstr. 7 north of z=120.5 (and strictly west of x=1054)
        (770.0, 1054.0, -208.0, 120.5),
        # Duererstr. 2 / 2A / 4 stepped solar-PV slabs already modeled inside zob_sector_east_towers
        (898.0, 956.0, 120.5, 145.0),
    ],
}


def box_overlaps(a, b, pad=0.0):
    return (
        a[1] + pad > b[0]
        and a[0] - pad < b[1]
        and a[3] + pad > b[2]
        and a[2] - pad < b[3]
    )


def load_retained_masks():
    with open(rc.LANDMARKS_LOCK, "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_SH)
        try:
            with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
        finally:
            fcntl.flock(lf, fcntl.LOCK_UN)

    rep_set = set(REPLACED_IDS) | OWN_IDS
    masks = []
    for b in data.get("buildings", []):
        bid = b.get("id", "")
        if bid in rep_set:
            continue
        if bid in REFINED_NEIGHBOR_MASKS:
            for mx0, mx1, mz0, mz1 in REFINED_NEIGHBOR_MASKS[bid]:
                if mx1 >= GRID_X0 - 20 and mx0 <= GRID_X1 + 20 and mz1 >= GRID_Z0 - 20 and mz0 <= GRID_Z1 + 20:
                    masks.append((bid, mx0, mx1, mz0, mz1))
            continue
        ms = ([b["mask"]] if b.get("mask") else []) + b.get("masks", [])
        for m in ms:
            mx0, mx1 = float(m["minX"]), float(m["maxX"])
            mz0, mz1 = float(m["minZ"]), float(m["maxZ"])
            if mx1 >= GRID_X0 - 20 and mx0 <= GRID_X1 + 20 and mz1 >= GRID_Z0 - 20 and mz0 <= GRID_Z1 + 20:
                masks.append((bid, mx0, mx1, mz0, mz1))
    return masks


def clip_mask_against_retained(box, retained_masks, margin=0.15):
    x0, x1, z0, z1 = [float(v) for v in box]
    for _pass in range(4):
        changed = False
        for bid, mx0, mx1, mz0, mz1 in retained_masks:
            if box_overlaps((x0, x1, z0, z1), (mx0, mx1, mz0, mz1), pad=0.02):
                cands = []
                if mx0 > x0 + 1.0 and mx0 < x1:
                    cands.append((x0, mx0 - margin, z0, z1))
                if mx1 < x1 - 1.0 and mx1 > x0:
                    cands.append((mx1 + margin, x1, z0, z1))
                if mz0 > z0 + 1.0 and mz0 < z1:
                    cands.append((x0, x1, z0, mz0 - margin))
                if mz1 < z1 - 1.0 and mz1 > z0:
                    cands.append((x0, x1, mz1 + margin, z1))
                best = None
                best_area = 0.0
                for c in cands:
                    if c[1] - c[0] >= 1.0 and c[3] - c[2] >= 1.0:
                        a = (c[1] - c[0]) * (c[3] - c[2])
                        if a > best_area:
                            best_area = a
                            best = c
                if best is None:
                    return None
                x0, x1, z0, z1 = best
                changed = True
        if not changed:
            break
    for bid, mx0, mx1, mz0, mz1 in retained_masks:
        if box_overlaps((x0, x1, z0, z1), (mx0, mx1, mz0, mz1), pad=0.01):
            return None
    return [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)]


def load_addresses():
    with gzip.open(ADDR_GZ, "rt", encoding="utf-8") as f:
        data = json.load(f)
    pts = []
    for s in data.get("streets", []):
        if "baunatal" not in (s.get("c") or "").lower():
            continue
        st = str(s.get("n", ""))
        h = s.get("h", [])
        for i in range(0, len(h), 3):
            wx, wz = float(h[i + 1]), float(h[i + 2])
            if GRID_X0 - 30 <= wx <= GRID_X1 + 30 and GRID_Z0 - 30 <= wz <= GRID_Z1 + 30:
                pts.append((wx, wz, st, str(h[i])))
    xy = np.array([[p[0], p[1]] for p in pts], dtype=np.float64) if pts else np.zeros((0, 2))
    return pts, xy


def rasterize_ground():
    nx = int(math.ceil((GRID_X1 - GRID_X0) / GRID_RES))
    nz = int(math.ceil((GRID_Z1 - GRID_Z0) / GRID_RES))
    im_a = Image.new("L", (nx, nz), 0)
    dr_a = ImageDraw.Draw(im_a)
    im_s = Image.new("L", (nx, nz), 0)
    dr_s = ImageDraw.Draw(im_s)

    for ix, iz in TILES:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        wx = tcx + gp[:, 0] * 0.02
        wz = tcz + gp[:, 2] * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            m = int(mats[k])
            if m not in (0, 2):
                continue
            tri = gidx[k]
            xs, zs = wx[tri], wz[tri]
            if xs.max() < GRID_X0 or xs.min() > GRID_X1 or zs.max() < GRID_Z0 or zs.min() > GRID_Z1:
                continue
            pts = [((float(xs[i]) - GRID_X0) / GRID_RES, (float(zs[i]) - GRID_Z0) / GRID_RES) for i in range(3)]
            if m == 0:
                dr_a.polygon(pts, fill=255)
            else:
                dr_s.polygon(pts, fill=255)

    asph = np.array(im_a) > 0
    sidewalk = np.array(im_s) > 0
    np.save(ASPH_NPY, asph)
    np.save(SIDEWALK_NPY, sidewalk)
    with open(ASPH_META, "w", encoding="utf-8") as f:
        json.dump(
            {"x0": GRID_X0, "x1": GRID_X1, "z0": GRID_Z0, "z1": GRID_Z1, "res": GRID_RES, "nx": nx, "nz": nz},
            f,
            indent=2,
        )
    return asph, sidewalk


def is_asphalt_pt(asph, wx, wz, pad_m=0.0):
    nz, nx = asph.shape
    ix = int(round((wx - GRID_X0) / GRID_RES))
    iz = int(round((wz - GRID_Z0) / GRID_RES))
    r = int(math.ceil(pad_m / GRID_RES))
    x0, x1 = max(0, ix - r), min(nx - 1, ix + r)
    z0, z1 = max(0, iz - r), min(nz - 1, iz + r)
    if x0 > x1 or z0 > z1:
        return False
    return bool(asph[z0 : z1 + 1, x0 : x1 + 1].any())


def count_poly_asphalt_hits(poly_xz, asph):
    xs = [p[0] for p in poly_xz]
    zs = [p[1] for p in poly_xz]
    x0, x1 = min(xs), max(xs)
    z0, z1 = min(zs), max(zs)
    n = len(poly_xz)
    hits = 0
    sx = x0 + 0.25
    while sx <= x1 - 0.20:
        sz = z0 + 0.25
        while sz <= z1 - 0.20:
            inside = False
            j = n - 1
            for i in range(n):
                xi, zi = poly_xz[i]
                xj, zj = poly_xz[j]
                if ((zi > sz) != (zj > sz)) and (sx < (xj - xi) * (sz - zi) / (zj - zi + 1e-12) + xi):
                    inside = not inside
                j = i
            if inside and is_asphalt_pt(asph, sx, sz, pad_m=0.0):
                hits += 1
            sz += 0.5
        sx += 0.5
    return hits


def simplify_poly_xz(pts, min_edge=0.20):
    if len(pts) < 3:
        return pts
    clean = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) >= min_edge:
            clean.append(p)
    if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < min_edge:
        clean.pop()
    return clean if len(clean) >= 3 else pts


def ensure_ccw_blender(pts_xz):
    area2 = 0.0
    n = len(pts_xz)
    for i in range(n):
        x0, y0 = pts_xz[i][0], -pts_xz[i][1]
        x1, y1 = pts_xz[(i + 1) % n][0], -pts_xz[(i + 1) % n][1]
        area2 += x0 * y1 - x1 * y0
    return list(reversed(pts_xz)) if area2 < 0.0 else pts_xz


def trace_tha_road_profile(asph):
    """
    Traces exact Theodor-Heuss-Allee north & south asphalt edges from x=575 to x=1045
    in 2.0m increments, plus any split carriageway median gap on the eastern approach.
    """
    nz, nx = asph.shape
    # Approximate centerline z_est(x) along Theodor-Heuss-Allee
    anchors = [
        (575.0, 232.0), (605.0, 217.5), (640.0, 200.5), (675.0, 185.0),
        (710.0, 174.0), (750.0, 169.5), (800.0, 169.0), (850.0, 169.5),
        (900.0, 170.5), (950.0, 168.5), (1000.0, 163.5), (1045.0, 152.5),
    ]

    def z_est(x):
        for i in range(len(anchors) - 1):
            x0, z0 = anchors[i]
            x1, z1 = anchors[i + 1]
            if x0 <= x <= x1:
                t = (x - x0) / (x1 - x0)
                return z0 + t * (z1 - z0)
        return anchors[-1][1]

    profile = []
    for wx_i in range(576, 1046, 2):
        wx = float(wx_i)
        zc = z_est(wx)
        ix = int(round((wx - GRID_X0) / GRID_RES))
        iz0 = max(0, int(round((zc - 16.0 - GRID_Z0) / GRID_RES)))
        iz1 = min(nz - 1, int(round((zc + 16.0 - GRID_Z0) / GRID_RES)))
        col = asph[iz0 : iz1 + 1, ix]
        runs = []
        in_r = False
        r0 = 0
        for k, v in enumerate(col):
            if v and not in_r:
                r0 = k
                in_r = True
            elif not v and in_r:
                za = GRID_Z0 + (iz0 + r0) * GRID_RES
                zb = GRID_Z0 + (iz0 + k) * GRID_RES
                if zb - za >= 1.8:
                    runs.append((round(za, 2), round(zb, 2)))
                in_r = False
        if in_r:
            za = GRID_Z0 + (iz0 + r0) * GRID_RES
            zb = GRID_Z0 + (iz0 + len(col)) * GRID_RES
            if zb - za >= 1.8:
                runs.append((round(za, 2), round(zb, 2)))

        near = [r for r in runs if r[1] >= zc - 10.5 and r[0] <= zc + 10.5]
        if not near:
            continue
        if len(near) == 1:
            zn, zs = near[0]
            profile.append({
                "x": wx, "zn": zn, "zs": zs,
                "w": round(zs - zn, 2), "split": False,
            })
        else:
            # Find biggest central gap between the two carriageways
            zn, zs = near[0][0], near[-1][1]
            best_gap = None
            for i in range(len(near) - 1):
                g0, g1 = near[i][1], near[i + 1][0]
                if g1 - g0 >= 1.2:
                    if best_gap is None or (g1 - g0) > (best_gap[1] - best_gap[0]):
                        best_gap = [round(g0, 2), round(g1, 2)]
            profile.append({
                "x": wx, "zn": zn, "zs": zs,
                "w": round(zs - zn, 2), "split": best_gap is not None,
                "gap": best_gap,
            })
    return profile


def classify_building(cx, cz, area, h_tot, addr):
    """Classifies each Z7 FSB polygon into its exact architectural role & 4-way building GLB bucket."""
    # --- BUCKET 1: tha57_garages_1_3 (Hero THA #5/#7 + East/West Brick Garages + THA #1-3 House) ---
    if 795.0 <= cx <= 831.0 and 183.0 <= cz <= 209.0:
        return "tha_5_7_brick", "tha57_garages_1_3"
    if 834.0 <= cx <= 844.0 and 182.0 <= cz <= 197.0:
        return "tha5_garage_west", "tha57_garages_1_3"
    if 847.0 <= cx <= 857.0 and 181.0 <= cz <= 196.0:
        return "tha5_garage_east", "tha57_garages_1_3"
    if 823.0 <= cx <= 839.0 and 206.0 <= cz <= 237.5:
        return "tha_1_3_house", "tha57_garages_1_3"

    # --- BUCKET 2A: klingmann_widelot_garages (Praxis Klingmann + 1F Annex + Diagonal/Echelon Garages + Wide Lot Carports & Internal Garages) ---
    if 870.0 <= cx <= 905.5 and 190.5 <= cz <= 225.5:
        return "praxis_klingmann_tower", "klingmann_widelot_garages"
    if 902.5 <= cx <= 923.5 and 190.0 <= cz <= 209.5:
        return "praxis_klingmann_annex", "klingmann_widelot_garages"
    if 907.0 <= cx <= 944.0 and 198.0 <= cz <= 241.0:
        if cx < 917.5 and cz > 231.0 and area < 25.0:
            return "mozart_garage_diag_sw_cap", "klingmann_widelot_garages"
        if (cx - 920.0) * 0.82 + (cz - 220.0) * 0.57 < 1.5:
            return "mozart_garage_diag_nw", "klingmann_widelot_garages"
        return "mozart_garage_diag_se", "klingmann_widelot_garages"
    if 889.0 <= cx <= 914.0 and 242.5 <= cz <= 254.5:
        return "mozart_garage_echelon", "klingmann_widelot_garages"
    if 922.5 <= cx <= 940.0 and 236.0 <= cz <= 256.5:
        return "mozart_garage_se_aisle", "klingmann_widelot_garages"
    if 968.0 <= cx <= 1007.0 and 191.5 <= cz <= 225.0:
        if cx < 984.0:
            return "widelot_garage_west", "klingmann_widelot_garages"
        if cz > 213.0:
            return "widelot_garage_south_2bay", "klingmann_widelot_garages"
        return "widelot_garage_east", "klingmann_widelot_garages"
    if 1014.0 <= cx <= 1049.0 and 181.5 <= cz <= 209.0:
        return "widelot_curved_carport", "klingmann_widelot_garages"

    # --- BUCKET 2B: mozart_towers_3_9 (Mozartstr 3/5/7/9 Cruciform Towers + East Mozartstr 7-9 Garages) ---
    if 942.5 <= cx <= 977.0 and 211.0 <= cz <= 245.0:
        return "mozart_3_yellow_tower", "mozart_towers_3_9"
    if 998.5 <= cx <= 1033.0 and 198.5 <= cz <= 233.0:
        return "mozart_5_white_tower", "mozart_towers_3_9"
    if 1022.0 <= cx <= 1059.0 and 244.0 <= cz <= 340.0:
        return ("mozart_7_tower" if cz < 290.0 else "mozart_9_tower"), "mozart_towers_3_9"
    if 1053.0 <= cx <= 1098.0 and 280.0 <= cz <= 326.0:
        return "mozart_east_garage_row", "mozart_towers_3_9"

    # --- BUCKET 2: tha_west (THA #11-#29 south side + Wagnerstr 8/8a) ---
    # 2a. THA #27-#29 (Fahrschule stepped ochre/cream blocks + 4 uncovered south wings)
    if 564.0 <= cx <= 603.0 and 233.0 <= cz <= 285.0:
        return "tha_27_29_fahrschule", "tha_west"
    # 2b. Wagnerstr 8/8a south corner
    if 564.0 <= cx <= 581.0 and 330.0 <= cz <= 348.0:
        return "wagner_8_house", "tha_west"
    # 2c. THA #23-#25 + 7 uncovered rear garages
    if 600.0 <= cx <= 644.0 and 220.0 <= cz <= 261.0:
        if cz >= 244.5 and area < 24.0:
            return "tha_23_25_garage", "tha_west"
        return "tha_23_25_block", "tha_west"
    # 2d. THA #17-#21 (#19 arched glass stairwell tower)
    if 652.0 <= cx <= 707.0 and 192.0 <= cz <= 225.0:
        return "tha_17_21_arched", "tha_west"
    # 2e. THA #11-#15 + Schubertstr 2 red-brick corner
    if 716.0 <= cx <= 777.0 and 180.5 <= cz <= 227.0:
        if cx >= 759.5 and (cz >= 200.5 or cx >= 764.0):
            return "schubert_2_brick_corner", "tha_west"
        return "tha_11_15_stucco", "tha_west"

    # --- BUCKET 3: tha_north_east (North side of THA: Duererstr 1/3/5 + Kaethe-Kollwitz + North L-Garage) ---
    # 3a. Duererstrasse 5 (north_5 south half, z >= 121) & Duererstrasse 1 & 3 (north_3)
    if 811.0 <= cx <= 878.0 and 120.8 <= cz <= 148.5:
        return "duerer_1_5_green_coping", "tha_north_east"
    # 3b. Kaethe-Kollwitz-Weg 11-15 south bend (14 uncovered polygons)
    if 595.0 <= cx <= 640.0 and 147.0 <= cz <= 179.0:
        return "kaethe_kollwitz_south", "tha_north_east"
    # 3c. North L-shaped white precast garage row opposite THA #19
    if 650.0 <= cx <= 686.5 and 134.5 <= cz <= 168.0:
        return "tha_north_19_l_garage", "tha_north_east"

    # Fallback inside Z7
    if cz < 180.0:
        return ("generic_garage" if area <= 32.0 else "generic_north"), "tha_north_east"
    if cx < 790.0:
        return ("generic_garage" if area <= 32.0 else "generic_west"), "tha_west"
    return ("generic_garage" if area <= 32.0 else "generic_east"), "klingmann_widelot_garages"


def main():
    retained_masks = load_retained_masks()
    print(f"Loaded {len(retained_masks)} retained neighbor masks near Z7")
    addrs, addr_xy = load_addresses()
    asph, sidewalk = rasterize_ground()
    ts = fsu.FSBSurfaceSampler(TILES, 830.0, 185.0, roi=(GRID_X0, GRID_X1, GRID_Z0, GRID_Z1))

    def nearest_addr(wx, wz):
        if len(addr_xy) == 0:
            return ""
        d2 = (addr_xy[:, 0] - wx) ** 2 + (addr_xy[:, 1] - wz) ** 2
        i = int(np.argmin(d2))
        return f"{addrs[i][2]} {addrs[i][3]}" if d2[i] < 625.0 else ""

    buildings = []
    seen = []
    skipped_retained = 0
    skipped_outside = 0

    for ix, iz in TILES:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        if "collQ" not in secs or "collCnt" not in secs:
            continue
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        yb = float(hdr["yBase"])
        cq = fsu._decode_section(payload, secs["collQ"]).reshape(-1, 2)
        cc = fsu._decode_section(payload, secs["collCnt"])
        bpos = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3) if "bldg_pos" in secs else None
        bx_all = tcx + bpos[:, 0] * 0.02 if bpos is not None else None
        by_all = yb + bpos[:, 1] * 0.01 if bpos is not None else None
        bz_all = tcz + bpos[:, 2] * 0.02 if bpos is not None else None

        off = 0
        for ci, cnt in enumerate(cc):
            cnt = int(cnt)
            poly = cq[off : off + cnt]
            off += cnt
            if cnt < 3:
                continue
            xs = tcx + poly[:, 0] * 0.02
            zs = tcz + poly[:, 1] * 0.02
            cx, cz = float(xs.mean()), float(zs.mean())

            # Strict Z7 territory check
            if not (Z7_BBOX[0] <= cx <= Z7_BBOX[1] and Z7_BBOX[2] <= cz <= Z7_BBOX[3]):
                skipped_outside += 1
                continue

            if any(math.hypot(cx - sx, cz - sz) < 0.9 for sx, sz in seen):
                continue

            # Skip buildings whose centroid falls inside any retained neighbor mask!
            in_ret = False
            for rbid, mx0, mx1, mz0, mz1 in retained_masks:
                if mx0 <= cx <= mx1 and mz0 <= cz <= mz1:
                    in_ret = True
                    break
            if in_ret:
                skipped_retained += 1
                continue

            seen.append((cx, cz))
            raw_pts = [(round(float(xs[k]), 2), round(float(zs[k]), 2)) for k in range(cnt)]
            pts = ensure_ccw_blender(simplify_poly_xz(raw_pts, min_edge=0.18))
            if len(pts) < 3:
                continue

            x0, x1 = float(min(q[0] for q in pts)), float(max(q[0] for q in pts))
            z0, z1 = float(min(q[1] for q in pts)), float(max(q[1] for q in pts))
            area = 0.5 * abs(sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))))
            if area < 1.5:
                continue

            ty = float(ts.hgt_at(cx, cz))
            h_est = 9.0
            if bx_all is not None:
                m = (bx_all >= x0 - 0.4) & (bx_all <= x1 + 0.4) & (bz_all >= z0 - 0.4) & (bz_all <= z1 + 0.4)
                if m.any():
                    h_est = max(2.8, float(by_all[m].max()) - ty)

            addr = nearest_addr(cx, cz)
            role, bucket = classify_building(cx, cz, area, h_est, addr)

            # Compute exact non-overlapping mask padded by 0.35m and clipped against retained neighbor masks
            raw_mask = [x0 - 0.35, x1 + 0.35, z0 - 0.35, z1 + 0.35]
            # Clamp to Z7 boundary (+0.5m tolerance only if free of retained masks)
            raw_mask[0] = max(Z7_BBOX[0] - 0.2, raw_mask[0])
            raw_mask[1] = min(Z7_BBOX[1] + 0.2, raw_mask[1])
            raw_mask[2] = max(Z7_BBOX[2] - 0.2, raw_mask[2])
            raw_mask[3] = min(Z7_BBOX[3] + 0.2, raw_mask[3])
            clipped = clip_mask_against_retained(raw_mask, retained_masks, margin=0.15)
            if clipped is None:
                print(f"  [SKIP-MASK-CLIP] {role} c=({cx:.1f},{cz:.1f}) blocked by retained mask")
                skipped_retained += 1
                continue

            obb = rc.compute_obb_xz(pts)
            asph_hits = count_poly_asphalt_hits(pts, asph)
            corner_ys = [float(ts.hgt_at(px, pz)) for px, pz in pts]
            min_y = min(corner_ys)
            max_y = max(corner_ys)

            buildings.append({
                "id": f"z7_b_{len(buildings):03d}_{role}",
                "role": role,
                "bucket": bucket,
                "addr": addr,
                "cx": round(cx, 2),
                "cz": round(cz, 2),
                "base_y": round(min_y, 2),
                "max_y": round(max_y, 2),
                "h_fsb": round(h_est, 2),
                "area": round(area, 2),
                "asphalt_hits": asph_hits,
                "poly": pts,
                "mask": clipped,
                "obb": {
                    "cx": round(obb["cx"], 2),
                    "cz": round(obb["cz"], 2),
                    "length": round(obb["length"], 2),
                    "width": round(obb["width"], 2),
                    "yawDeg": round(obb["yawDeg"], 2),
                },
            })

    # Make all Z7 masks pairwise disjoint across different GLB buckets (tight interior shrink if 2 buckets touch)
    # Within same bucket, pairwise overlap doesn't hurt, but making ALL masks across buckets strictly disjoint guarantees 0 cross-bucket overlaps!
    for i in range(len(buildings)):
        for j in range(i + 1, len(buildings)):
            if buildings[i]["bucket"] == buildings[j]["bucket"]:
                continue
            mi, mj = buildings[i]["mask"], buildings[j]["mask"]
            if box_overlaps(mi, mj, pad=0.01):
                # Shrink each slightly along overlapping axis
                ox = min(mi[1], mj[1]) - max(mi[0], mj[0])
                oz = min(mi[3], mj[3]) - max(mi[2], mj[2])
                if ox < oz:
                    mid = 0.5 * (max(mi[0], mj[0]) + min(mi[1], mj[1]))
                    if mi[0] < mj[0]:
                        mi[1] = round(mid - 0.05, 2)
                        mj[0] = round(mid + 0.05, 2)
                    else:
                        mj[1] = round(mid - 0.05, 2)
                        mi[0] = round(mid + 0.05, 2)
                else:
                    mid = 0.5 * (max(mi[2], mj[2]) + min(mi[3], mj[3]))
                    if mi[2] < mj[2]:
                        mi[3] = round(mid - 0.05, 2)
                        mj[2] = round(mid + 0.05, 2)
                    else:
                        mj[3] = round(mid - 0.05, 2)
                        mi[2] = round(mid + 0.05, 2)

    tha_profile = trace_tha_road_profile(asph)

    by_bucket = {}
    by_role = {}
    for b in buildings:
        by_bucket[b["bucket"]] = by_bucket.get(b["bucket"], 0) + 1
        by_role[b["role"]] = by_role.get(b["role"], 0) + 1

    total_asph_hits = sum(b["asphalt_hits"] for b in buildings)

    payload = {
        "zone": "Z7",
        "zone_id": "bz_theodor_heuss_south_loop",
        "bbox": list(Z7_BBOX),
        "replaced_ids": REPLACED_IDS,
        "refined_neighbor_masks": REFINED_NEIGHBOR_MASKS,
        "summary": {
            "total_buildings": len(buildings),
            "skipped_retained": skipped_retained,
            "skipped_outside": skipped_outside,
            "by_bucket": by_bucket,
            "by_role": by_role,
            "asphalt_hits_total": total_asph_hits,
            "tha_profile_samples": len(tha_profile),
        },
        "tha_profile": tha_profile,
        "buildings": buildings,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=True)

    print("\n=== Z7 EXTRACTION SUMMARY ===")
    print(json.dumps(payload["summary"], indent=2))
    print(f"Buildings with asphalt_hits > 0:")
    for b in buildings:
        if b["asphalt_hits"] > 0:
            print(f"  {b['id']:38s} hits={b['asphalt_hits']} c=({b['cx']},{b['cz']})")
    print(f"\nSample THA road profile (split={sum(1 for r in tha_profile if r['split'])}):")
    for r in tha_profile[::12]:
        print(" ", r)


if __name__ == "__main__":
    main()
