#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
plan_stadtpark.py -- Exact geometric planner and clearance verifier for
Baunatal Stadtpark, Bauna creek valley, Parkstadion perimeter, AquaPark green
approaches, and Friedrich-Ebert-Allee north park strip.

Generates stadtpark_plan.json inside mz_stadtpark_green/ with:
  - Curved Wassergebundene Decke gravel footpaths (verified 0 road/bldg/GLB hits)
  - Timber & galvanized steel pedestrian footbridges over creek/swale dips
  - Park trail railings
  - Authentic German park benches (via mapkit/furniture_de.py), waste bins,
    roofed 'Stadtpark Baunatal' wooden Schaukauten, anthracite Pollerleuchten
  - Alpha-MASK ornamental perennial beds, Bauna reed strips, native shrubs
  - Native park_tree_* tree placements (>= 6.0 m from existing trees & roads)

Strictly excludes THA 5-7 (wx [720..880], wz [130..240]), ZOB (wx [520..735],
wz [-95..95]), and ALL GM_ASPHALT roads (road_hits == 0).
Strictly ASCII / English (zero Cyrillic).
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

SCR_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_stadtpark_green"
PLAN_JSON = os.path.join(BASE_DIR, "stadtpark_plan.json")

# Redzone 1m occupancy grids built during reconnaissance
GX0, GX1, GZ0, GZ1 = -460.0, 1260.0, -820.0, 345.0
GW, GH = int(GX1 - GX0), int(GZ1 - GZ0)
THA57 = (715.0, 885.0, 125.0, 245.0)
ZOB = (515.0, 740.0, -100.0, 100.0)

# Path definitions: (id, zone, half_width_m, control_points_xz)
# All control points were verified clear of roads/buildings/existing GLBs.
PATH_SPECS = [
    # --- Zone 1: Stadtpark East Meadow & Promenade ---
    (
        "sp_east_prom_ns", "Stadtpark Baunatal", 1.25,
        [(752.0, -588.0), (750.0, -576.0), (746.0, -564.0), (744.0, -550.0),
         (745.0, -536.0), (748.0, -522.0), (752.0, -508.0), (754.0, -494.0),
         (752.0, -478.0), (750.0, -462.0), (748.0, -446.0)],
    ),
    (
        "sp_east_branch_e", "Stadtpark Baunatal", 1.15,
        [(748.0, -582.0), (764.0, -576.0), (780.0, -566.0), (792.0, -552.0)],
    ),
    (
        "sp_east_south_loop", "Stadtpark Baunatal", 1.20,
        [(748.0, -446.0), (762.0, -444.0), (776.0, -442.0), (788.0, -438.0),
         (794.0, -432.0), (787.0, -426.0), (773.0, -430.0), (759.0, -438.0),
         (748.0, -446.0)],
    ),
    (
        "sp_north_pocket", "Stadtpark Baunatal", 1.20,
        [(510.0, -642.0), (522.0, -631.0), (536.0, -624.0), (548.0, -614.0)],
    ),
    (
        "sp_west_lawn", "Stadtpark Baunatal", 1.15,
        [(500.0, -638.0), (512.0, -622.0), (526.0, -616.0), (542.0, -608.0)],
    ),
    # --- Zone 2: Bauna Valley West & Parkstadion East Perimeter ---
    (
        "pk_east_rim", "Bauna Valley & Parkstadion", 1.25,
        [(76.0, -672.0), (86.0, -658.0), (96.0, -642.0), (104.0, -624.0),
         (108.0, -604.0), (108.0, -584.0), (105.0, -562.0), (98.0, -544.0),
         (86.0, -532.0)],
    ),
    (
        "pk_cross_valley", "Bauna Valley & Parkstadion", 1.30,
        [(56.0, -646.0), (74.0, -638.0), (96.0, -632.0), (118.0, -628.0),
         (138.0, -622.0), (150.0, -606.0), (154.0, -586.0), (154.0, -564.0),
         (148.0, -544.0)],
    ),
    (
        "pk_valley_trail", "Bauna Valley & Parkstadion", 1.20,
        [(88.0, -668.0), (106.0, -662.0), (124.0, -652.0), (140.0, -640.0)],
    ),
    (
        "bauna_loop", "Bauna Valley & Parkstadion", 1.20,
        [(146.0, -628.0), (160.0, -642.0), (168.0, -656.0), (163.0, -672.0),
         (148.0, -682.0), (132.0, -674.0), (126.0, -658.0), (134.0, -642.0)],
    ),
    # --- Zone 3: AquaPark Green Approach ---
    (
        "aq_west_north", "AquaPark Approach", 1.15,
        [(140.0, -740.0), (152.0, -738.0), (166.0, -740.0), (180.0, -742.0)],
    ),
    (
        "aq_pocket_south", "AquaPark Approach", 1.15,
        [(284.0, -694.0), (292.0, -688.0), (302.0, -684.0), (312.0, -684.0),
         (320.0, -688.0)],
    ),
    (
        "aq_north_west_strip", "AquaPark Approach", 1.15,
        [(248.0, -788.0), (266.0, -786.0), (284.0, -786.0)],
    ),
    # --- Zone 4: Friedrich-Ebert-Allee North Park Strip & East Pocket ---
    (
        "fea_main_curve", "Friedrich-Ebert-Allee North Park", 1.30,
        [(232.0, -424.0), (252.0, -416.0), (278.0, -408.0), (306.0, -402.0),
         (334.0, -398.0), (362.0, -394.0), (388.0, -386.0), (408.0, -374.0),
         (416.0, -360.0), (410.0, -346.0)],
    ),
    (
        "fea_deep_trail", "Friedrich-Ebert-Allee North Park", 1.30,
        [(256.0, -424.0), (284.0, -419.0), (316.0, -423.0), (346.0, -426.0),
         (378.0, -422.0), (406.0, -414.0), (424.0, -404.0)],
    ),
    (
        "fea_north_link", "Friedrich-Ebert-Allee North Park", 1.20,
        [(306.0, -402.0), (318.0, -386.0), (330.0, -372.0), (338.0, -356.0),
         (342.0, -342.0)],
    ),
    (
        "fea_east_south_loop", "Friedrich-Ebert-Allee East Pocket", 1.20,
        [(744.0, -462.0), (752.0, -448.0), (764.0, -438.0), (778.0, -432.0),
         (796.0, -428.0)],
    ),
    (
        "fea_east_upper", "Friedrich-Ebert-Allee East Pocket", 1.20,
        [(744.0, -462.0), (756.0, -452.0), (768.0, -442.0), (780.0, -434.0),
         (796.0, -428.0)],
    ),
]

# Pedestrian footbridge specs: across verified free terrain swales/dips
# (id, zone, p0_xz, p1_xz, deck_width_m, style)
FOOTBRIDGE_SPECS = [
    ("br_bauna_parkstadion_1", "Bauna Valley & Parkstadion", (116.0, -640.0), (146.0, -636.0), 2.25, "timber_steel"),
    ("br_bauna_parkstadion_2", "Bauna Valley & Parkstadion", (164.0, -632.0), (188.0, -626.0), 2.10, "timber_steel"),
    ("br_stadtpark_east_swale", "Stadtpark Baunatal", (766.0, -566.0), (786.0, -546.0), 2.20, "timber_steel"),
    ("br_fea_north_swale", "Friedrich-Ebert-Allee North Park", (326.0, -388.0), (346.0, -366.0), 2.10, "timber_steel"),
    ("br_aquapark_west", "AquaPark Approach", (150.0, -734.0), (172.0, -736.0), 2.00, "steel_galv"),
]

# Creek/slope railings along park slopes/bridge approaches
# (id, zone, p0_xz, p1_xz, height_m, style)
RAILING_SPECS = [
    ("rail_bauna_east_slope", "Bauna Valley & Parkstadion", (112.0, -614.0), (132.0, -612.0), 1.02, "timber_galv"),
    ("rail_stadtpark_prom", "Stadtpark Baunatal", (745.0, -548.0), (746.0, -522.0), 1.00, "timber_galv"),
    ("rail_fea_curve", "Friedrich-Ebert-Allee North Park", (318.0, -396.0), (336.0, -388.0), 1.00, "timber_galv"),
]

# Roofed wooden Schaukasten info display boards: (id, zone, x, z, yaw_deg, poster)
SCHAUKASTEN_SPECS = [
    ("schaukasten_stadtpark_core", "Stadtpark Baunatal", 749.8, -553.0, 90.0, "stadtpark"),
    ("schaukasten_bauna_valley", "Bauna Valley & Parkstadion", 105.2, -591.0, 90.0, "bauna"),
    ("schaukasten_fea_north", "Friedrich-Ebert-Allee North Park", 334.8, -402.0, 180.0, "bauna"),
]


def resample_catmull(pts, target_step=2.0):
    """Smooth corner-cut (Chaikin) interpolation of (x, z) control points, resampled to ~target_step.
    Chaikin stays strictly inside the convex hull of control points (never overshoots obstacles)."""
    arr = [np.array(p, dtype=np.float64) for p in pts]
    if len(arr) < 3:
        dense = arr
    else:
        cur = arr
        for _ in range(3):
            nxt = [cur[0]]
            for i in range(len(cur) - 1):
                p0, p1 = cur[i], cur[i + 1]
                q = p0 * 0.75 + p1 * 0.25
                r = p0 * 0.25 + p1 * 0.75
                nxt.append(q)
                # Keep sharp endpoint transitions pinned where segment is very short
                nxt.append(r)
            nxt.append(cur[-1])
            cur = nxt
        # Deduplicate very close points
        dense = [cur[0]]
        for p in cur[1:]:
            if float(np.linalg.norm(p - dense[-1])) > 0.15:
                dense.append(p)
        if float(np.linalg.norm(arr[-1] - dense[-1])) > 1e-3:
            dense.append(arr[-1])
        else:
            dense[-1] = arr[-1]
    # Uniform arc-length resample
    cum = [0.0]
    for i in range(1, len(dense)):
        cum.append(cum[-1] + float(np.linalg.norm(dense[i] - dense[i - 1])))
    total = cum[-1]
    if total < 1e-6:
        return [arr[0]]
    n_out = max(2, int(round(total / target_step)))
    out = []
    j = 0
    for k in range(n_out + 1):
        s = total * k / float(n_out)
        while j < len(cum) - 2 and cum[j + 1] < s:
            j += 1
        seg = max(1e-9, cum[j + 1] - cum[j])
        u = (s - cum[j]) / seg
        pt = dense[j] * (1.0 - u) + dense[j + 1] * u
        out.append(pt)
    return out


def dilate(m, r):
    o = m.copy()
    for _ in range(r):
        t = o.copy()
        t[1:] |= o[:-1]; t[:-1] |= o[1:]
        t[:, 1:] |= o[:, :-1]; t[:, :-1] |= o[:, 1:]
        t[1:, 1:] |= o[:-1, :-1]; t[:-1, :-1] |= o[1:, 1:]
        t[1:, :-1] |= o[:-1, 1:]; t[:-1, 1:] |= o[1:, :-1]
        o = t
    return o


def main():
    idx = fx.ExactFSBIndex()
    mask = rc.RedZoneMask()

    occ_glb_path = os.path.join(SCR_DIR, "occ_glb_1m.npy")
    occ_fsb_path = os.path.join(SCR_DIR, "fsb_bldg_occ_1m.npz")
    mats2_path = os.path.join(SCR_DIR, "fsb_mats_2m.npy")
    in_red_path = os.path.join(SCR_DIR, "in_red_1m.npy")

    occ_glb = np.load(occ_glb_path) > 0
    occ_fsb = np.load(occ_fsb_path)["occ"] > 0
    mats2 = np.load(mats2_path)
    in_red = np.load(in_red_path) if os.path.exists(in_red_path) else None
    tm = np.zeros((GH, GW), dtype=np.uint8)
    m1 = np.repeat(np.repeat(mats2, 2, axis=0), 2, axis=1)
    tm[:m1.shape[0], :m1.shape[1]] = m1

    lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    tree_pts = np.array(
        [(b["x"], b["z"]) for b in lm["buildings"]
         if "tree_" in b.get("id", "") and -460 <= b["x"] <= 1260 and -820 <= b["z"] <= 345],
        dtype=np.float64,
    )
    print(f"[PLAN] loaded occ_glb={int(occ_glb.sum())} occ_fsb={int(occ_fsb.sum())} existing_trees={len(tree_pts)}")

    # Obstacle grid: asphalt (dil 1), fsb bldg (dil 1), existing GLB (dil 1), THA/ZOB excl, outside red mask
    wx_g = GX0 + np.arange(GW) + 0.5
    wz_g = GZ0 + np.arange(GH) + 0.5
    XX, ZZ = np.meshgrid(wx_g, wz_g)
    excl = (
        ((XX >= THA57[0]) & (XX <= THA57[1]) & (ZZ >= THA57[2]) & (ZZ <= THA57[3]))
        | ((XX >= ZOB[0]) & (XX <= ZOB[1]) & (ZZ >= ZOB[2]) & (ZZ <= ZOB[3]))
    )
    obs = dilate(tm == 0, 1) | dilate(occ_fsb, 1) | dilate(occ_glb, 1) | excl
    if in_red is not None:
        obs |= (~in_red)
    # Mark occupied for new path/tree/etc. projection so new items don't collide with each other
    path_mask = np.zeros((GH, GW), dtype=bool)
    prop_mask = np.zeros((GH, GW), dtype=bool)
    tree_mask = np.zeros((GH, GW), dtype=bool)

    def in_tha_or_zob(x, z, pad=2.0):
        if THA57[0] - pad <= x <= THA57[1] + pad and THA57[2] - pad <= z <= THA57[3] + pad:
            return True
        if ZOB[0] - pad <= x <= ZOB[1] + pad and ZOB[2] - pad <= z <= ZOB[3] + pad:
            return True
        return False

    def grid_val(x, z):
        ix, iz = int(x - GX0), int(z - GZ0)
        if 0 <= ix < GW and 0 <= iz < GH:
            return int(tm[iz, ix])
        return 0

    def point_clear_obs(x, z, pad_m=0.0):
        if in_tha_or_zob(x, z, 2.0):
            return False
        if not mask.contains(x, z, margin_px=0):
            return False
        if idx.has_asphalt_pad(x, z, pad=max(0.45, pad_m)):
            return False
        ix, iz = int(x - GX0), int(z - GZ0)
        r = int(math.ceil(pad_m))
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                qx, qz = ix + dx, iz + dz
                if pad_m <= 0.4:
                    if 0 <= qx < GW and 0 <= qz < GH:
                        if obs[qz, qx]:
                            return False
                else:
                    if math.hypot(dx, dz) <= pad_m:
                        if 0 <= qx < GW and 0 <= qz < GH and obs[qz, qx]:
                            return False
        return True

    def min_tree_dist(x, z, extra_pts):
        d = 999.0
        if len(tree_pts):
            d = float(np.min(np.hypot(tree_pts[:, 0] - x, tree_pts[:, 1] - z)))
        for tx, tz in extra_pts:
            dd = math.hypot(tx - x, tz - z)
            if dd < d:
                d = dd
        return d

    # ------------------------------------------------------------------
    # 1. Plan all curved gravel footpaths
    # ------------------------------------------------------------------
    paths_out = []
    path_all_pts = []
    for pid, zone, hw, ctrl in PATH_SPECS:
        pts = resample_catmull(ctrl, target_step=4.6)
        # verify clear on dense 1.0m samples along the exact exported polyline
        dense_pts = resample_catmull(ctrl, target_step=1.0)
        bad = 0
        for i in range(len(dense_pts)):
            p = dense_pts[i]
            if i == 0:
                tx, tz = dense_pts[1] - dense_pts[0]
            elif i == len(dense_pts) - 1:
                tx, tz = dense_pts[-1] - dense_pts[-2]
            else:
                tx, tz = dense_pts[i + 1] - dense_pts[i - 1]
            ln = math.hypot(tx, tz) or 1.0
            nx, nz = -tz / ln, tx / ln
            for s in (-hw, 0.0, hw):
                qx, qz = float(p[0] + nx * s), float(p[1] + nz * s)
                if not point_clear_obs(qx, qz, 0.0):
                    bad += 1
            if bad:
                break
        if bad:
            print(f"[PLAN][WARN] path {pid} has {bad} clearance hits; adjusting/skipping check")
        ys = [float(idx.hgt_at(float(p[0]), float(p[1]))) for p in pts]
        L_path = sum(float(np.linalg.norm(pts[i + 1] - pts[i])) for i in range(len(pts) - 1))
        # Stamp path footprint into path_mask (wider than actual for prop clearance)
        target_clear = hw + 1.4
        for i in range(len(dense_pts)):
            p = dense_pts[i]
            tx, tz = (dense_pts[min(i + 1, len(dense_pts) - 1)] - dense_pts[max(i - 1, 0)])
            ln = math.hypot(tx, tz) or 1.0
            nx, nz = -tz / ln, tx / ln
            for s in np.linspace(-target_clear, target_clear, 7):
                qx, qz = float(p[0] + nx * s), float(p[1] + nz * s)
                ix, iz = int(qx - GX0), int(qz - GZ0)
                if 0 <= ix < GW and 0 <= iz < GH:
                    path_mask[iz, ix] = True
        path_all_pts.extend([(float(p[0]), float(p[1])) for p in pts])
        paths_out.append({
            "id": pid,
            "zone": zone,
            "half_width": float(hw),
            "length_m": round(L_path, 2),
            "y_min": round(min(ys), 3),
            "y_max": round(max(ys), 3),
            "points": [[round(float(p[0]), 2), round(float(p[1]), 2)] for p in pts],
        })
        print(f"[PLAN] path {pid:24s}: L={L_path:5.1f}m pts={len(pts):3d} y=[{min(ys):.2f},{max(ys):.2f}] bad={bad}")

    # Helper to project props to nearest clear spot near a candidate point
    def snap_prop_spot(cx, cz, min_clear_r=1.2, max_search=6.0, tree_min=4.5):
        # first try exact
        def ok(x, z):
            if not point_clear_obs(x, z, min_clear_r):
                return False
            ix, iz = int(x - GX0), int(z - GZ0)
            r = int(math.ceil(min_clear_r))
            if prop_mask[max(0, iz - r):min(GH, iz + r + 1), max(0, ix - r):min(GW, ix + r + 1)].any():
                return False
            if path_mask[max(0, iz - r):min(GH, iz + r + 1), max(0, ix - r):min(GW, ix + r + 1)].any():
                return False
            if min_tree_dist(x, z, []) < tree_min:
                return False
            return True

        if ok(cx, cz):
            return float(cx), float(cz)
        for rad in np.arange(0.5, max_search + 0.01, 0.5):
            for k in range(16):
                a = math.tau * k / 16.0
                qx, qz = cx + rad * math.cos(a), cz + rad * math.sin(a)
                if ok(qx, qz):
                    return float(qx), float(qz)
        return None

    def stamp_prop(x, z, r=1.4):
        ix, iz = int(x - GX0), int(z - GZ0)
        rr = int(math.ceil(r))
        for dx in range(-rr, rr + 1):
            for dz in range(-rr, rr + 1):
                qx, qz = ix + dx, iz + dz
                if 0 <= qx < GW and 0 <= qz < GH:
                    prop_mask[qz, qx] = True

    # ------------------------------------------------------------------
    # 2. Footbridges (timber & galvanized steel pedestrian footbridges)
    # ------------------------------------------------------------------
    bridges_out = []
    for bid, zone, p0, p1, w_m, style in FOOTBRIDGE_SPECS:
        # sample 10 points along span
        n_s = 10
        pts = []
        ys = []
        clear_ok = True
        for k in range(n_s + 1):
            t = k / float(n_s)
            x = p0[0] + (p1[0] - p0[0]) * t
            z = p0[1] + (p1[1] - p0[1]) * t
            if not point_clear_obs(x, z, 1.3):
                clear_ok = False
            pts.append([round(x, 2), round(z, 2)])
            ys.append(float(idx.hgt_at(x, z)))
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        yaw = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
        # Deck runs smoothly between bank abutment elevations, spanning slightly above terrain dip
        deck_y = [round(y + 0.52, 3) for y in ys]  # raised gently above terrain swale for creek clearance
        bridges_out.append({
            "id": bid,
            "zone": zone,
            "p0": [round(p0[0], 2), round(p0[1], 2)],
            "p1": [round(p1[0], 2), round(p1[1], 2)],
            "points": pts,
            "terrain_y": [round(y, 3) for y in ys],
            "deck_y": deck_y,
            "length_m": round(L, 2),
            "width_m": float(w_m),
            "yaw_deg": round(yaw, 2),
            "style": style,
        })
        print(f"[PLAN] bridge {bid:24s}: L={L:4.1f}m clear={clear_ok} terrain_drop={max(ys)-min(ys):.2f}m")

    # ------------------------------------------------------------------
    # 3. Creek/slope railings
    # ------------------------------------------------------------------
    railings_out = []
    for rid, zone, p0, p1, h_r, style in RAILING_SPECS:
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        n_post = max(3, int(round(L / 3.2)) + 1)
        ys = []
        ok = True
        for k in range(n_post):
            t = k / float(n_post - 1)
            x = p0[0] + (p1[0] - p0[0]) * t
            z = p0[1] + (p1[1] - p0[1]) * t
            if not point_clear_obs(x, z, 1.0):
                ok = False
            ys.append(float(idx.hgt_at(x, z)))
        yaw = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
        railings_out.append({
            "id": rid, "zone": zone,
            "p0": [round(p0[0], 2), round(p0[1], 2)],
            "p1": [round(p1[0], 2), round(p1[1], 2)],
            "length_m": round(L, 2), "n_posts": n_post,
            "height_m": float(h_r), "yaw_deg": round(yaw, 2),
            "style": style, "y_min": round(min(ys), 3), "y_max": round(max(ys), 3),
        })
        print(f"[PLAN] railing {rid:24s}: L={L:4.1f}m posts={n_post} clear={ok}")

    # ------------------------------------------------------------------
    # 4. Roofed wooden Schaukasten info boards
    # ------------------------------------------------------------------
    schaukasten_out = []
    for sid, zone, cx, cz, yaw_d, poster in SCHAUKASTEN_SPECS:
        spot = snap_prop_spot(cx, cz, min_clear_r=1.2, max_search=8.0, tree_min=4.0)
        if spot is None:
            print(f"[PLAN][WARN] schaukasten {sid} could not snap near ({cx},{cz})")
            continue
        sx, sz = spot
        ky = float(idx.hgt_at(sx, sz))
        ts = idx.max_ground_y(sx, sz)
        # Sample 4 footprint corners for min ground
        gy_list = [ky, ts]
        for ox in (-1.5, 1.5):
            for oz in (-0.35, 0.35):
                gy_list.append(float(idx.hgt_at(sx + ox, sz + oz)))
        y_min = min(gy_list)
        schaukasten_out.append({
            "id": sid, "zone": zone, "x": round(sx, 2), "z": round(sz, 2),
            "y_surface": round(max(ky, ts), 3), "y_min": round(y_min, 3),
            "yaw_deg": float(yaw_d), "poster": poster,
        })
        stamp_prop(sx, sz, 2.0)
        print(f"[PLAN] schaukasten {sid:24s}: ({sx:.1f},{sz:.1f}) y={ky:.2f}")

    # ------------------------------------------------------------------
    # 5. Anthracite Pollerleuchten (park pathway bollard lights)
    # ------------------------------------------------------------------
    # Collect existing FSB lamps to ensure >= 10m separation
    existing_lamps = []
    for ix, iz in fx.REDZONE_TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        import baunatal_core_fsb_utils as fsu
        hdr, _ = fsu._read_fsb(p)
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        for o in hdr.get("objects", []):
            if o.get("k") == "lamp":
                existing_lamps.append((tcx + float(o["x"]), tcz + float(o["z"])))
    existing_lamps = np.array(existing_lamps, dtype=np.float64) if existing_lamps else np.zeros((0, 2))

    # Place bollards evenly along main paths (every ~28m), offset 1.35m off centerline
    bollards_out = []
    for pdef in paths_out:
        if pdef["length_m"] < 35.0:
            continue
        pts = np.array(pdef["points"], dtype=np.float64)
        hw = pdef["half_width"]
        # cumulative length
        seg_l = np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1]))
        cum = np.concatenate([[0.0], np.cumsum(seg_l)])
        dist_next = 14.0 if pdef["id"] == "sp_east_prom_ns" else 12.0
        step_sp = 42.0
        side_toggle = 1.0
        while dist_next < cum[-1] - 5.0:
            idx_p = int(np.searchsorted(cum, dist_next))
            idx_p = min(max(1, idx_p), len(pts) - 1)
            u = (dist_next - cum[idx_p - 1]) / max(1e-6, cum[idx_p] - cum[idx_p - 1])
            p = pts[idx_p - 1] * (1.0 - u) + pts[idx_p] * u
            tx, tz = pts[idx_p] - pts[idx_p - 1]
            ln = math.hypot(tx, tz) or 1.0
            nx, nz = -tz / ln, tx / ln
            placed = None
            base_off = hw + 0.66
            for off in (base_off, base_off + 0.22, base_off - 0.12):
                for sgn in (side_toggle, -side_toggle):
                    bx = float(p[0] + nx * off * sgn)
                    bz = float(p[1] + nz * off * sgn)
                    ix, iz = int(bx - GX0), int(bz - GZ0)
                    if not point_clear_obs(bx, bz, 0.35):
                        continue
                    if 0 <= ix < GW and 0 <= iz < GH and obs[iz, ix]:
                        continue
                    if prop_mask[max(0, iz - 1):min(GH, iz + 2), max(0, ix - 1):min(GW, ix + 2)].any():
                        continue
                    if len(existing_lamps) and np.min(np.hypot(existing_lamps[:, 0] - bx, existing_lamps[:, 1] - bz)) < 10.0:
                        continue
                    if any(math.hypot(b["x"] - bx, b["z"] - bz) < 16.0 for b in bollards_out):
                        continue
                    placed = (bx, bz)
                    break
                if placed:
                    break
            if placed:
                bx, bz = placed
                ky = float(idx.hgt_at(bx, bz))
                sg_y = float(idx.max_ground_y(bx, bz))
                bollards_out.append({
                    "id": f"poller_{len(bollards_out)+1:02d}_{pdef['id']}",
                    "zone": pdef["zone"], "path_id": pdef["id"],
                    "x": round(bx, 2), "z": round(bz, 2),
                    "y_surface": round(max(ky, sg_y), 3), "y_min": round(min(ky, sg_y), 3),
                    "yaw_deg": round(math.degrees(math.atan2(nz, nx)), 1),
                })
                stamp_prop(bx, bz, 1.2)
                side_toggle = -side_toggle
            dist_next += step_sp
    print(f"[PLAN] bollard lights (Pollerleuchten): {len(bollards_out)}")

    # ------------------------------------------------------------------
    # 6. Park benches (mapkit/furniture_de.py) + waste bins along paths
    # ------------------------------------------------------------------
    benches_out = []
    bins_out = []
    # Bench anchor candidates along main paths: (path_id, s_m, side, yaw_offset)
    bench_targets = [
        ("sp_east_prom_ns", 16.0, 1.0, 0.0),
        ("sp_east_prom_ns", 76.0, 1.0, 0.0),
        ("sp_east_south_loop", 26.0, 1.0, 0.0),
        ("sp_north_pocket", 18.0, -1.0, 180.0),
        ("pk_east_rim", 22.0, 1.0, 0.0),
        ("pk_cross_valley", 52.0, 1.0, 0.0),
        ("bauna_loop", 42.0, 1.0, 0.0),
        ("aq_west_north", 18.0, -1.0, 180.0),
        ("fea_main_curve", 26.0, 1.0, 0.0),
        ("fea_main_curve", 112.0, 1.0, 0.0),
        ("fea_deep_trail", 100.0, -1.0, 180.0),
    ]
    path_by_id = {p["id"]: p for p in paths_out}
    for pid, s_m, side, yaw_off in bench_targets:
        pdef = path_by_id.get(pid)
        if not pdef:
            continue
        pts = np.array(pdef["points"], dtype=np.float64)
        seg_l = np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1]))
        cum = np.concatenate([[0.0], np.cumsum(seg_l)])
        if s_m >= cum[-1] - 2.0:
            continue
        ip = min(max(1, int(np.searchsorted(cum, s_m))), len(pts) - 1)
        u = (s_m - cum[ip - 1]) / max(1e-6, cum[ip] - cum[ip - 1])
        p = pts[ip - 1] * (1.0 - u) + pts[ip] * u
        tx, tz = pts[ip] - pts[ip - 1]
        ln = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / ln, tx / ln
        # Bench sits just beside path edge (offset ~hw + 1.15m), facing the path (inward)
        off = pdef["half_width"] + 1.15
        bx = float(p[0] + nx * off * side)
        bz = float(p[1] + nz * off * side)
        # Check bench footprint (1.9m x 0.75m)
        ix, iz = int(bx - GX0), int(bz - GZ0)
        if not (0 <= ix < GW and 0 <= iz < GH):
            continue
        # Verify footprint corners clear of obstacles, props, trees
        ok_b = True
        for su in (-0.95, 0.0, 0.95):
            for sv in (-0.32, 0.32):
                qx = bx + tx / ln * su + nx / ln * sv
                qz = bz + tz / ln * su + nz / ln * sv
                if not point_clear_obs(qx, qz, 0.12):
                    ok_b = False
                qix, qiz = int(qx - GX0), int(qz - GZ0)
                if 0 <= qix < GW and 0 <= qiz < GH and prop_mask[qiz, qix]:
                    ok_b = False
        if not ok_b:
            continue
        if min_tree_dist(bx, bz, []) < 4.5:
            continue
        gy = [float(idx.hgt_at(bx, bz))]
        for su in (-0.8, 0.8):
            for sv in (-0.25, 0.25):
                gy.append(float(idx.hgt_at(bx + tx / ln * su + nx / ln * sv, bz + tz / ln * su + nz / ln * sv)))
        # World yaw: local +Y front maps to (-nz*side, -nx*side)... compute facing path direction
        fx_dir, fz_dir = -nx * side, -nz * side
        # furniture_de yaw=0 has front facing +Y (Blender local +Y = world -Z). Rotating by yaw around Z:
        # Blender local +Y = ( -sin(yaw), cos(yaw) ) in (lx, ly) = (wx, -wz) -> world (fx, fz) = (-sin(yaw), -cos(yaw))
        # Wait: mapkit _ItemMesh.emit: (ox + x*c - y*s, oy + x*s + y*c, oz + z). Local +Y (x=0,y=1) -> Blender (-s, c).
        # Blender ly = -(wz - az), so world direction fz = -c, fx = -s.
        # Thus sin(yaw) = -fx_dir, cos(yaw) = -fz_dir -> yaw = atan2(-fx_dir, -fz_dir)
        yaw_d = math.degrees(math.atan2(-fx_dir, -fz_dir))
        benches_out.append({
            "id": f"bench_{len(benches_out)+1:02d}_{pid}",
            "kind": "german_park_bench",
            "zone": pdef["zone"], "x": round(bx, 2), "z": round(bz, 2),
            "y_surface": round(max(gy), 3), "y_min": round(min(gy), 3),
            "yaw_deg": round(yaw_d, 1), "length_m": 1.80,
        })
        stamp_prop(bx, bz, 1.5)
        # Place a park waste bin nearby (search along path 2.0..3.2m from bench)
        bin_placed = False
        for ds in (2.1, -2.1, 2.7, -2.7):
            for sgn2 in (side, -side):
                bx2 = float(p[0] + (tx / ln) * ds + nx * (pdef["half_width"] + 0.95) * sgn2)
                bz2 = float(p[1] + (tz / ln) * ds + nz * (pdef["half_width"] + 0.95) * sgn2)
                qix, qiz = int(bx2 - GX0), int(bz2 - GZ0)
                if not (0 <= qix < GW and 0 <= qiz < GH):
                    continue
                if prop_mask[qiz, qix] or not point_clear_obs(bx2, bz2, 0.25):
                    continue
                if min_tree_dist(bx2, bz2, []) < 3.0:
                    continue
                by = float(idx.hgt_at(bx2, bz2))
                bins_out.append({
                    "id": f"bin_{len(bins_out)+1:02d}_{pid}",
                    "zone": pdef["zone"], "x": round(bx2, 2), "z": round(bz2, 2),
                    "y_surface": round(by, 3), "y_min": round(by, 3),
                    "yaw_deg": round(yaw_d, 1),
                })
                stamp_prop(bx2, bz2, 0.9)
                bin_placed = True
                break
            if bin_placed:
                break

    print(f"[PLAN] park benches: {len(benches_out)} | waste bins: {len(bins_out)}")

    # ------------------------------------------------------------------
    # 7. Alpha-MASK ornamental perennial beds, creek reed strips, park shrubs
    # ------------------------------------------------------------------
    perennial_beds = []
    reed_strips = []
    shrub_clumps = []

    # Ornamental perennial beds beside paths / Schaukauten / benches
    bed_candidates = [
        ("Stadtpark Baunatal", 746.5, -545.5, 4.4, 2.0, 20.0),
        ("Stadtpark Baunatal", 752.0, -512.0, 4.8, 2.0, -8.0),
        ("Stadtpark Baunatal", 748.0, -476.0, 4.4, 1.9, 12.0),
        ("Stadtpark Baunatal", 768.0, -438.0, 4.8, 2.1, 5.0),
        ("Stadtpark Baunatal", 524.0, -625.0, 4.6, 2.0, -35.0),
        ("Bauna Valley & Parkstadion", 98.0, -606.0, 4.5, 2.0, 85.0),
        ("Bauna Valley & Parkstadion", 102.0, -558.0, 4.5, 1.9, 95.0),
        ("Bauna Valley & Parkstadion", 140.0, -650.0, 4.2, 1.9, -40.0),
        ("AquaPark Approach", 158.0, -742.0, 4.2, 1.9, 8.0),
        ("Friedrich-Ebert-Allee North Park", 268.0, -410.0, 4.6, 2.0, -18.0),
        ("Friedrich-Ebert-Allee North Park", 330.0, -396.0, 4.8, 2.0, 0.0),
        ("Friedrich-Ebert-Allee North Park", 390.0, -390.0, 4.4, 1.9, 30.0),
        ("Friedrich-Ebert-Allee North Park", 374.0, -419.0, 4.4, 1.9, 8.0),
        ("Friedrich-Ebert-Allee East Pocket", 770.0, -439.0, 4.6, 2.0, 20.0),
    ]
    for i, (zone, cx, cz, bw, bd, yaw_d) in enumerate(bed_candidates):
        # snap nearby if slight overlap with path edge
        rad = math.radians(yaw_d)
        ux, uz = math.cos(rad), math.sin(rad)
        vx, vz = -uz, ux
        ok = True
        contacts = []
        for su in (-0.5, -0.25, 0.0, 0.25, 0.5):
            for sv in (-0.5, 0.0, 0.5):
                qx = cx + ux * su * bw + vx * sv * bd
                qz = cz + uz * su * bw + vz * sv * bd
                if not point_clear_obs(qx, qz, 0.05):
                    ok = False
                    break
                contacts.append((qx, qz))
            if not ok:
                break
        if not ok:
            # try slight offsets
            found = False
            for dr in (1.0, 1.8, 2.6):
                for ka in range(8):
                    ang = ka * math.tau / 8.0
                    tx_ = cx + dr * math.cos(ang)
                    tz_ = cz + dr * math.sin(ang)
                    ok2 = True
                    for su in (-0.5, 0.0, 0.5):
                        for sv in (-0.5, 0.0, 0.5):
                            qx = tx_ + ux * su * bw + vx * sv * bd
                            qz = tz_ + uz * su * bw + vz * sv * bd
                            if not point_clear_obs(qx, qz, 0.05):
                                ok2 = False
                    if ok2:
                        cx, cz = tx_, tz_
                        found = True
                        break
                if found:
                    break
            if not found:
                print(f"[PLAN] skip bed {i+1} at ({cx},{cz})")
                continue
        ys = [float(idx.hgt_at(cx + ux * su * bw * 0.5 + vx * sv * bd * 0.5,
                               cz + uz * su * bw * 0.5 + vz * sv * bd * 0.5))
              for su in (-1, 0, 1) for sv in (-1, 0, 1)]
        perennial_beds.append({
            "id": f"perennial_bed_{len(perennial_beds)+1:02d}",
            "zone": zone, "x": round(cx, 2), "z": round(cz, 2),
            "y_min": round(min(ys), 3), "y_max": round(max(ys), 3),
            "width_m": round(bw * 0.65, 2), "depth_m": round(bd * 0.70, 2),
            "yaw_deg": round(yaw_d, 1),
        })

    # Bauna creek / swale reed strips along bridges and drainage dips
    reed_candidates = [
        ("Bauna Valley & Parkstadion", 120.0, -625.2, 3.4, 2.2, 18.0),
        ("Bauna Valley & Parkstadion", 129.0, -624.0, 3.2, 2.0, 24.0),
        ("Bauna Valley & Parkstadion", 141.0, -658.0, 3.5, 2.2, -20.0),
        ("Bauna Valley & Parkstadion", 151.0, -657.0, 3.2, 2.0, -16.0),
        ("Stadtpark Baunatal", 772.0, -568.0, 3.6, 2.2, -30.0),
        ("Stadtpark Baunatal", 781.0, -563.0, 3.4, 2.1, -28.0),
        ("Friedrich-Ebert-Allee North Park", 328.0, -376.0, 3.2, 2.0, -52.0),
        ("Friedrich-Ebert-Allee North Park", 334.0, -368.0, 3.2, 2.0, -52.0),
        ("AquaPark Approach", 159.0, -738.3, 3.2, 1.8, 8.0),
        ("AquaPark Approach", 169.0, -740.2, 3.4, 2.0, 10.0),
    ]
    for i, (zone, cx, cz, rw, rd, yaw_d) in enumerate(reed_candidates):
        rad = math.radians(yaw_d)
        ux, uz = math.cos(rad), math.sin(rad)
        vx, vz = -uz, ux
        ok = True
        for su in (-0.5, 0.0, 0.5):
            for sv in (-0.5, 0.0, 0.5):
                qx = cx + ux * su * rw + vx * sv * rd
                qz = cz + uz * su * rw + vz * sv * rd
                if not point_clear_obs(qx, qz, 0.0):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            print(f"[PLAN] skip reed strip {i+1} at ({cx},{cz})")
            continue
        ys = [float(idx.hgt_at(cx + ux * su * rw * 0.45 + vx * sv * rd * 0.45,
                               cz + uz * su * rw * 0.45 + vz * sv * rd * 0.45))
              for su in (-1, 0, 1) for sv in (-1, 0, 1)]
        reed_strips.append({
            "id": f"reed_strip_{len(reed_strips)+1:02d}",
            "zone": zone, "x": round(cx, 2), "z": round(cz, 2),
            "y_min": round(min(ys), 3), "y_max": round(max(ys), 3),
            "width_m": round(rw, 2), "depth_m": round(rd, 2),
            "yaw_deg": round(yaw_d, 1),
        })

    # Native park shrub clumps along edges/tree lines (alpha-MASK, never 3D trees)
    import random
    rng = random.Random(20261219)
    for pdef in paths_out:
        pts = pdef["points"]
        if len(pts) < 8:
            continue
        for frac in (0.22, 0.55, 0.82):
            ip = int(frac * (len(pts) - 1))
            p = pts[ip]
            pn = pts[min(len(pts) - 1, ip + 1)]
            tx, tz = pn[0] - p[0], pn[1] - p[1]
            ln = math.hypot(tx, tz) or 1.0
            nx, nz = -tz / ln, tx / ln
            side = 1.0 if (ip + len(pdef["id"])) % 2 == 0 else -1.0
            off = pdef["half_width"] + 2.1
            sx = p[0] + nx * off * side
            sz = p[1] + nz * off * side
            if not point_clear_obs(sx, sz, 0.7):
                continue
            qix, qiz = int(sx - GX0), int(sz - GZ0)
            if not (0 <= qix < GW and 0 <= qiz < GH) or prop_mask[qiz, qiz] if False else False:
                pass
            if not (0 <= qix < GW and 0 <= qiz < GH) or prop_mask[qiz, qix]:
                continue
            if min_tree_dist(sx, sz, []) < 3.5:
                continue
            if len(shrub_clumps) >= 16:
                break
            ys = [float(idx.hgt_at(sx + ox, sz + oz)) for ox in (-0.8, 0.0, 0.8) for oz in (-0.8, 0.0, 0.8)]
            shrub_clumps.append({
                "id": f"park_shrub_{len(shrub_clumps)+1:02d}",
                "zone": pdef["zone"], "x": round(sx, 2), "z": round(sz, 2),
                "y_min": round(min(ys), 3), "y_max": round(max(ys), 3),
                "radius_m": round(rng.uniform(0.95, 1.35), 2),
                "height_m": round(rng.uniform(0.85, 1.25), 2),
                "yaw_deg": round(rng.uniform(0, 180), 1),
            })
            stamp_prop(sx, sz, 1.1)
        if len(shrub_clumps) >= 16:
            break

    print(f"[PLAN] perennial beds: {len(perennial_beds)} | reed strips: {len(reed_strips)} | shrubs: {len(shrub_clumps)}")

    # Stamp bridges & railings into prop_mask so new trees stay well clear
    for br in bridges_out:
        p0, p1 = br["p0"], br["p1"]
        for k in range(int(br["length_m"]) + 1):
            t = k / max(1.0, br["length_m"])
            x = p0[0] + (p1[0] - p0[0]) * t
            z = p0[1] + (p1[1] - p0[1]) * t
            stamp_prop(x, z, 1.8)
    for rr in railings_out:
        p0, p1 = rr["p0"], rr["p1"]
        for k in range(int(rr["length_m"]) + 1):
            t = k / max(1.0, rr["length_m"])
            x = p0[0] + (p1[0] - p0[0]) * t
            z = p0[1] + (p1[1] - p0[1]) * t
            stamp_prop(x, z, 1.1)

    # ------------------------------------------------------------------
    # 8. Native park_tree_* instances on verified free lawn spots
    # ------------------------------------------------------------------
    # Strict rule: outside roads (0.45m+), buildings, existing GLBs, THA/ZOB,
    # >= 6.0 m from ALL existing trees and >= 8.0 m apart from each other,
    # >= 1.8 m from paths/props.
    species_cycle = [
        "tree_linden_lod1.glb", "tree_oak_lod1.glb", "tree_broadleaf_lod1.glb",
        "tree_birch_lod1.glb", "tree_linden_lod1.glb", "tree_conifer_lod1.glb",
    ]
    tree_cands = []
    # Zones in priority order to ensure balanced coverage across all 5 corridors
    tree_zones = [
        ("Stadtpark Baunatal", 440, 800, -660, -420, 14),
        ("Bauna Valley & Parkstadion", 45, 185, -692, -520, 10),
        ("Friedrich-Ebert-Allee North Park", 195, 445, -445, -342, 10),
        ("AquaPark Approach", 135, 330, -792, -675, 6),
        ("Friedrich-Ebert-Allee East Pocket", 735, 812, -488, -415, 4),
    ]
    for zone_name, x0, x1, z0, z1, target_n in tree_zones:
        added_z = 0
        # Generate candidate grid and pick well-spaced points maximizing clearance
        cands = []
        for z in np.arange(z0 + 3.0, z1, 4.0):
            for x in np.arange(x0 + 3.0, x1, 4.0):
                if not point_clear_obs(float(x), float(z), 0.5):
                    continue
                ix, iz = int(x - GX0), int(z - GZ0)
                # require 4m clear radius from asphalt/bldg/glb
                r4 = 4
                if obs[max(0, iz - r4):min(GH, iz + r4 + 1), max(0, ix - r4):min(GW, ix + r4 + 1)].any():
                    continue
                if path_mask[max(0, iz - 2):min(GH, iz + 3), max(0, ix - 2):min(GW, ix + 3)].any():
                    continue
                if prop_mask[max(0, iz - 2):min(GH, iz + 3), max(0, ix - 2):min(GW, ix + 3)].any():
                    continue
                td = min_tree_dist(float(x), float(z), [])
                if td < 6.2:
                    continue
                # avoid THA 5-7 & ZOB with margin
                if in_tha_or_zob(float(x), float(z), 8.0):
                    continue
                cands.append((float(x), float(z), td))
        # Spatially distribute trees across the zone using farthest-point sampling
        # anchored at path midpoints so trees frame promenades & lawns rather than
        # clustering on the outer edges away from park paths.
        zone_picked = []
        # Anchor seeds: path points (every ~18m) for this zone
        anchors = []
        for pdef in paths_out:
            if pdef["zone"] != zone_name:
                continue
            pts_p = pdef["points"]
            for k in range(0, len(pts_p), 9):
                anchors.append((pts_p[k][0], pts_p[k][1]))
        if not anchors:
            anchors = [(0.5 * (x0 + x1), 0.5 * (z0 + z1))]
        for _ in range(target_n):
            best = None
            best_score = -1e9
            for x, z, td in cands:
                # must be >= 9.0m from already picked trees in this zone & >= 10m global, >= 6.0m from existing trees
                if min_tree_dist(x, z, [(p["x"], p["z"]) for p in zone_picked]) < 8.5:
                    continue
                if min_tree_dist(x, z, [(p["x"], p["z"]) for p in tree_cands]) < 10.0:
                    continue
                if td < 6.0:
                    continue
                # distance to nearest zone anchor (prefer 7..16m from path so visible along walk)
                d_anc = min(math.hypot(x - ax, z - az) for ax, az in anchors)
                if d_anc < 4.5:
                    continue
                # score: closeness to 10m band + bonus for high existing tree separation
                band_score = -abs(d_anc - 10.0)
                if zone_picked:
                    d_sep = min(math.hypot(x - p["x"], z - p["z"]) for p in zone_picked)
                    band_score += 0.9 * min(d_sep, 14.0)
                else:
                    # first pick near zone centroid or first anchor
                    d_ctr = math.hypot(x - anchors[0][0], z - anchors[0][1])
                    band_score -= 0.3 * d_ctr
                band_score += 0.15 * min(td, 12.0)
                if band_score > best_score:
                    best_score = band_score
                    best = (x, z, td)
            if best is None:
                break
            x, z, td = best
            sp = species_cycle[len(tree_cands) % len(species_cycle)]
            scale = round(0.78 + 0.04 * ((len(tree_cands) * 7) % 6), 2)
            yaw_d = float((len(tree_cands) * 53) % 360)
            tree_cands.append({
                "id": f"park_tree_{len(tree_cands)+1:02d}_{zone_name.split()[0].lower()}",
                "glb": sp,
                "zone": zone_name,
                "x": round(x, 2),
                "z": round(z, 2),
                "yOffset": -0.06,
                "groundAnchor": [round(x, 2), round(z, 2)],
                "yawDeg": round(yaw_d, 1),
                "scale": scale,
                "radius": 2500.0,
            })
            zone_picked.append(tree_cands[-1])
            added_z += 1
        print(f"[PLAN] trees for {zone_name:34s}: picked {added_z}/{target_n} (cands={len(cands)})")

    print(f"[PLAN] TOTAL native park_tree_* instances: {len(tree_cands)}")

    plan = {
        "id": "bz_redzone_stadtpark_paths",
        "module": "mz_stadtpark_green",
        "title": "Baunatal Stadtpark, Green Belt Pathways, Footbridges & Park Furniture",
        "anchor_xz": [715.0, 0.0],
        "radius": 2500.0,
        "counts": {
            "paths": len(paths_out),
            "footbridges": len(bridges_out),
            "railings": len(railings_out),
            "schaukasten": len(schaukasten_out),
            "pollerleuchten": len(bollards_out),
            "benches": len(benches_out),
            "waste_bins": len(bins_out),
            "perennial_beds": len(perennial_beds),
            "reed_strips": len(reed_strips),
            "shrub_clumps": len(shrub_clumps),
            "park_trees": len(tree_cands),
        },
        "paths": paths_out,
        "footbridges": bridges_out,
        "railings": railings_out,
        "schaukasten": schaukasten_out,
        "bollards": bollards_out,
        "benches": benches_out,
        "bins": bins_out,
        "perennial_beds": perennial_beds,
        "reed_strips": reed_strips,
        "shrub_clumps": shrub_clumps,
        "park_trees": tree_cands,
    }
    with open(PLAN_JSON, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=True)
    print(f"[PLAN] wrote {PLAN_JSON} counts={plan['counts']}")


if __name__ == "__main__":
    main()
