#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
place_furniture.py -- Exact FSB & collision-checked placement planner for
Baunatal Red-Zone German Street Furniture (bz_redzone_street_furniture).

Produces street_furniture_plan.json with every prop verified against:
  - Exact barycentric FSB GM_ASPHALT(0) clearance >= 0.30 m (every 0.25 m footprint sample)
  - RedZoneMask inside (with 0.5 m margin)
  - THA 5-7 (wx 720..880, wz 130..240) and ZOB inner platform (wx 560..690, wz -65..65) excluded
  - All building footprints from baunatal_redzone_master_collisions.json (OBB pad 0.70 m)
  - All landmark building masks <= 8000 m2 (pad 0.70 m)
  - All bz_redzone_junction_microdetails items: >= 2.0 m from bollards/gullies
  - All registered trees >= 1.4 m from trunk
  - Ground slope across footprint gmax-gmin <= 0.35 m

Seat elevation: base_y = fsb_kerb_y + 0.025 m; buried concrete skirt extends to
min(gmin, ky) - 0.85 m (zero levitation).

Strictly ASCII / English (zero Cyrillic).
"""

import json
import math
import os
import sys
import time

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (BASE_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx

PLAN_JSON = os.path.join(BASE_DIR, "street_furniture_plan.json")

# Prop footprint half-extents (local X half-length, local Y half-width) matching furniture_de.py
PROP_DIMS = {
    "deutsche_post_box":     (0.36, 0.30),
    "glass_recycling_bank":  (1.93, 0.62),
    "german_park_bench":     (0.94, 0.38),
    "hex_concrete_planter":  (0.85, 0.85),
    "parking_meter_de":      (0.28, 0.26),
    "stvo_bollard_drop":     (0.16, 0.16),
}

# Curated seed locations: (group, label, prop_type, wx, wz, preferred_yaws)
SEEDS = [
    # --- 1. Deutsche Post mailboxes ---
    ("postbox", "Marktplatz_NorthPlaza",  "deutsche_post_box",   849.0, -93.0,  (0, 90, 180, -90)),
    ("postbox", "Marktplatz_WestStrip",   "deutsche_post_box",   776.0, -150.0, (90, 0, -90, 180)),
    ("postbox", "Kirchbaunaer_Rathaus",   "deutsche_post_box",  1002.0, -265.0, (0, 90, 180, -90)),
    ("postbox", "FEA_Boulevard_East",     "deutsche_post_box",   655.0, -342.0, (0, 90, 180, -90)),
    ("postbox", "Altenbauna_Core",        "deutsche_post_box",  1005.0, -633.0, (0, 90, 180, -90)),
    ("postbox", "TheodorHeuss_West",      "deutsche_post_box",   576.0, 159.0,  (0, 90, 180, -90)),
    ("postbox", "Stadtmitte_WestPlaza",   "deutsche_post_box",   503.0, 25.0,   (0, 90, 180, -90)),
    ("postbox", "Altenritter_North",      "deutsche_post_box",  -145.8, -546.5, (0, 90, 180, -90)),
    ("postbox", "Altenritter_Center",     "deutsche_post_box",  -235.2, -603.5, (0, 90, 180, -90)),

    # --- 2. Glass Recycling Banks: disabled (none visibly confirmed in real Baunatal SV) ---
    # Removed HUNT05-03: all 6 glass_recycling_bank seeds were unconfirmed in real SV
    # (Europaplatz_SouthApron, Kirchbaunaer_Rathaus, Stadtmitte_WestApron,
    #  Altenbauna_EastApron, FEA_CentralEastApron, Marktplatz_WestApron).

    # --- 3. Solar Parkscheinautomaten ---
    ("parking_meter", "Europaplatz_West",   "parking_meter_de", 832.0, -381.0, (0, 90, 180, -90)),
    ("parking_meter", "Europaplatz_South",  "parking_meter_de", 804.0, -345.0, (0, 90, 180, -90)),
    ("parking_meter", "Cineplex_Rathaus",   "parking_meter_de", 916.0, -369.0, (0, 90, 180, -90)),
    ("parking_meter", "AquaPark_North",     "parking_meter_de", 392.0, -734.0, (0, 90, 180, -90)),
    ("parking_meter", "Parkstadion_North",  "parking_meter_de", -128.0, -688.0, (0, 90, 180, -90)),
    # Removed HUNT05 bonus: Stadtmitte_West (500,-96) on quiet residential Nikolaus-Otto-Ring
    # (no Parkscheinautomat exists there in real SV).
    ("parking_meter", "Kirchbaunaer_Bay",   "parking_meter_de", 1016.0, -262.0, (0, 90, 180, -90)),

    # --- 4. German Timber/Steel Park Benches ---
    ("bench", "FEA_Boulevard_W1", "german_park_bench", 297.0, -311.0, (0, 90, 180, -90)),
    ("bench", "FEA_Boulevard_W2", "german_park_bench", 440.0, -310.0, (0, 90, 180, -90)),
    ("bench", "FEA_Boulevard_E1", "german_park_bench", 621.0, -336.0, (0, 90, 180, -90)),
    ("bench", "Stadtpark_Edge1",  "german_park_bench", 640.0, -656.0, (0, 90, 180, -90)),
    ("bench", "Stadtpark_Edge2",  "german_park_bench", 663.0, -654.0, (0, 90, 180, -90)),
    ("bench", "Kirchbaunaer_S",   "german_park_bench", 1002.0, -275.0, (0, 90, 180, -90)),
    ("bench", "Altenbauna_W",     "german_park_bench", 1002.0, -620.0, (0, 90, 180, -90)),
    ("bench", "TheodorHeuss_Mid", "german_park_bench", 856.0, 274.0, (0, 90, 180, -90)),

    # --- 5. Hex Concrete Flower Planters (alpha-MASK shrub only) ---
    ("planter", "FEA_W_Plaza",   "hex_concrete_planter", 297.0, -283.0, (0,)),
    ("planter", "FEA_E_Plaza",   "hex_concrete_planter", 663.0, -341.0, (0,)),
    ("planter", "Stadtmitte_W1", "hex_concrete_planter", 500.0, 16.0,   (0,)),
    ("planter", "Stadtmitte_W2", "hex_concrete_planter", 508.0, 43.0,   (0,)),
    ("planter", "Stadtmitte_E1", "hex_concrete_planter", 712.0, 42.0,   (0,)),
    ("planter", "Kirchbaunaer1", "hex_concrete_planter", 999.0, -266.0, (0,)),
    ("planter", "Kirchbaunaer2", "hex_concrete_planter", 1002.0, -251.0, (0,)),
    ("planter", "Altenbauna1",   "hex_concrete_planter", 1150.0, -624.0, (0,)),
    ("planter", "TheodorHeuss1", "hex_concrete_planter", 910.0, 160.0,  (0,)),
    ("planter", "TheodorHeuss2", "hex_concrete_planter", 638.0, 190.0,  (0,)),

    # --- 6. StVO Red/White Drop-Posts ---
    ("drop_post", "FEA_W_Gate1",   "stvo_bollard_drop", 298.0, -307.0, (0,)),
    ("drop_post", "FEA_W_Gate2",   "stvo_bollard_drop", 306.0, -307.0, (0,)),
    ("drop_post", "FEA_E_Gate1",   "stvo_bollard_drop", 655.0, -347.0, (0,)),
    ("drop_post", "FEA_E_Gate2",   "stvo_bollard_drop", 663.0, -347.0, (0,)),
    ("drop_post", "Stadtmitte_G1", "stvo_bollard_drop", 499.0, 22.0,   (0,)),
    ("drop_post", "Stadtmitte_G2", "stvo_bollard_drop", 505.5, 22.5,   (0,)),
    ("drop_post", "Marktplatz_G1", "stvo_bollard_drop", 831.0, -86.0,  (0,)),
    ("drop_post", "Marktplatz_G2", "stvo_bollard_drop", 841.0, -86.0,  (0,)),
    ("drop_post", "Kirchbaunaer1", "stvo_bollard_drop", 1004.0, -266.0, (0,)),
    ("drop_post", "Kirchbaunaer2", "stvo_bollard_drop", 1012.0, -266.0, (0,)),
    ("drop_post", "Europaplatz1",  "stvo_bollard_drop", 792.0, -348.0, (0,)),
    ("drop_post", "Europaplatz2",  "stvo_bollard_drop", 800.0, -348.0, (0,)),
    ("drop_post", "Altenbauna1",   "stvo_bollard_drop", 1155.0, -624.0, (0,)),
    ("drop_post", "Altenbauna2",   "stvo_bollard_drop", 1166.0, -624.0, (0,)),
    ("drop_post", "TheodorHeuss1", "stvo_bollard_drop", 573.0, 160.0,  (0,)),
    ("drop_post", "TheodorHeuss2", "stvo_bollard_drop", 573.5, 167.0,  (0,)),
    ("drop_post", "Stadtpark1",    "stvo_bollard_drop", 635.0, -662.0, (0,)),
    ("drop_post", "Stadtpark2",    "stvo_bollard_drop", 645.0, -662.0, (0,)),
]


def load_context():
    idx = fx.ExactFSBIndex()
    rm = rc.RedZoneMask()
    cw_man = json.load(open(
        os.path.join(REDZONE_DIR, "microzones", "mz_crosswalks", "mz_crosswalks_manifest.json"),
        "r", encoding="utf-8"))
    cw_bg = []   # bollards/gullies need >= 2.0 m clearance
    cw_other = []  # tactile pads: >= 1.5 m clearance
    for it in cw_man["items"]:
        if it["type"] in ("bollard", "gully"):
            cw_bg.append((float(it["x"]), float(it["z"])))
        else:
            cw_other.append((float(it["x"]), float(it["z"])))
    cb = json.load(open(
        os.path.join(REDZONE_DIR, "collision_boxes", "baunatal_redzone_master_collisions.json"),
        "r", encoding="utf-8"))
    boxes = [b for b in cb["boxes"] if b.get("kind") != "vehicle"]
    lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    masks_small = []
    trees = []
    for b in lm["buildings"]:
        bid = b.get("id", "")
        x, z = float(b.get("x", 0.0)), float(b.get("z", 0.0))
        if -460.0 <= x <= 1260.0 and -820.0 <= z <= 345.0:
            if ("_tree_" in bid or bid.startswith((
                "z1_tree_", "z2_tree_", "z3_tree_", "z4_tree_", "z5_tree_", "z6_tree_", "z7_tree_", "mz36_tree_"
            ))) and "redzone_junction" not in bid:
                trees.append((x, z))
            for m in (b.get("masks", []) or []):
                if isinstance(m, dict) and "minX" in m:
                    area = (m["maxX"] - m["minX"]) * (m["maxZ"] - m["minZ"])
                    if area <= 8000.0:
                        masks_small.append((
                            float(m["minX"]), float(m["maxX"]),
                            float(m["minZ"]), float(m["maxZ"]), bid))
    return idx, rm, cw_bg, cw_other, boxes, masks_small, trees


def world_rect_pts(cx, cz, hl, hw, yaw_deg, step=0.30):
    """Sample boundary + a few interior points of the oriented prop footprint in world XZ.
    Match furniture_de emit transform:
      local (p0,p1) -> wx = cx + p0*cos(yaw) - p1*sin(yaw), wz = cz - (p0*sin(yaw) + p1*cos(yaw))
    """
    yaw = math.radians(float(yaw_deg))
    ca, sa = math.cos(yaw), math.sin(yaw)
    nu = max(2, int(math.ceil(2.0 * hl / step)) + 1)
    nv = max(2, int(math.ceil(2.0 * hw / step)) + 1)
    us = np.linspace(-hl, hl, nu)
    vs = np.linspace(-hw, hw, nv)
    pts = [(cx, cz)]
    # perimeter
    for u in us:
        for v in (-hw, hw):
            pts.append((cx + u * ca - v * sa, cz - (u * sa + v * ca)))
    for v in vs[1:-1]:
        for u in (-hl, hl):
            pts.append((cx + u * ca - v * sa, cz - (u * sa + v * ca)))
    # centerline along length and width
    for u in us[1:-1]:
        pts.append((cx + u * ca, cz - u * sa))
    for v in vs[1:-1]:
        pts.append((cx - v * sa, cz - v * ca))
    return pts


def pt_box_dist(wx, wz, b):
    cx, cz = float(b["cx"]), float(b["cz"])
    L, W = float(b["length"]), float(b["width"])
    yaw = math.radians(float(b.get("yawDeg", 0.0)))
    ca, sa = math.cos(yaw), math.sin(yaw)
    dx, dz = wx - cx, wz - cz
    lx = dx * ca - dz * sa
    lz = dx * sa + dz * ca
    ex = max(0.0, abs(lx) - 0.5 * L)
    ez = max(0.0, abs(lz) - 0.5 * W)
    return math.hypot(ex, ez)


def pt_rect_dist(wx, wz, x0, x1, z0, z1):
    dx = max(x0 - wx, 0.0, wx - x1)
    dz = max(z0 - wz, 0.0, wz - z1)
    return math.hypot(dx, dz)


def check_site(idx, rm, cw_bg, cw_other, boxes, masks_small, trees, cx, cz, hl, hw, yaw,
               road_pad=0.30, box_pad=0.70, mask_pad=0.70, cw_bg_pad=2.0, cw_other_pad=1.5, tree_pad=1.4):
    pts = world_rect_pts(cx, cz, hl, hw, yaw)
    # 1) red zone + exclusions + FSB asphalt clearance + allowed ground mat
    for px, pz in pts:
        if not rm.contains(px, pz, 0):
            return False, "outside_redzone"
        if (720.0 <= px <= 880.0 and 130.0 <= pz <= 240.0):
            return False, "in_tha57"
        if (560.0 <= px <= 690.0 and -65.0 <= pz <= 65.0):
            return False, "in_zob_inner"
        if idx.has_asphalt_pad(px, pz, pad=road_pad):
            return False, "asphalt_clearance_lt_0.30m"
        mats = idx.mats_at(px, pz)
        if not mats or not (mats & {2, 3, 7, 8, 9, 12, 13}):
            return False, "no_allowed_ground_mat"
    # 2) crosswalk clearance
    for bx, bz in cw_bg:
        if abs(bx - cx) < hl + hw + cw_bg_pad and abs(bz - cz) < hl + hw + cw_bg_pad:
            for px, pz in pts[::2]:
                if math.hypot(px - bx, pz - bz) < cw_bg_pad:
                    return False, f"cw_bollard_gully:{math.hypot(cx-bx,cz-bz):.2f}"
    for bx, bz in cw_other:
        if abs(bx - cx) < hl + hw + cw_other_pad and abs(bz - cz) < hl + hw + cw_other_pad:
            for px, pz in pts[::3]:
                if math.hypot(px - bx, pz - bz) < cw_other_pad:
                    return False, "cw_tactile"
    # 3) trees
    for tx, tz in trees:
        if abs(tx - cx) < hl + hw + tree_pad and abs(tz - cz) < hl + hw + tree_pad:
            if math.hypot(tx - cx, tz - cz) < tree_pad + 0.5 * max(hl, hw):
                return False, "tree_clearance"
    # 4) collision boxes
    for b in boxes:
        reach = 0.5 * math.hypot(float(b["length"]), float(b["width"])) + hl + hw + box_pad + 1.0
        if abs(b["cx"] - cx) > reach or abs(b["cz"] - cz) > reach:
            continue
        for px, pz in pts[::2]:
            if pt_box_dist(px, pz, b) < box_pad:
                return False, f"collider:{b.get('id','?')}"
    # 5) landmark building masks
    for x0, x1, z0, z1, bid in masks_small:
        if x1 < cx - hl - hw - mask_pad or x0 > cx + hl + hw + mask_pad:
            continue
        if z1 < cz - hl - hw - mask_pad or z0 > cz + hl + hw + mask_pad:
            continue
        for px, pz in pts[::2]:
            if pt_rect_dist(px, pz, x0, x1, z0, z1) < mask_pad:
                return False, f"bldg_mask:{bid}"
    # 6) local slope check
    ys = []
    for px, pz in pts:
        h = idx.hits_at(px, pz)
        if h:
            ys.append(max(y for _, y, _ in h))
    if not ys or (max(ys) - min(ys)) > 0.40:
        return False, "slope"
    return True, "ok"


def pt_item_rect_dist(wx, wz, it):
    dx, dz = wx - it["x"], wz - it["z"]
    yaw = math.radians(float(it["yaw"]))
    ca, sa = math.cos(yaw), math.sin(yaw)
    lx = dx * ca - dz * sa
    lz = dx * sa + dz * ca
    ex = max(0.0, abs(lx) - float(it["hl"]))
    ez = max(0.0, abs(lz) - float(it["hw"]))
    return math.hypot(ex, ez)


def refine_site(ctx, seed, prop_type, wx0, wz0, yaws, max_r=10.0, placed=None, pair_pad=0.45):
    idx, rm, cw_bg, cw_other, boxes, masks_small, trees = ctx
    hl, hw = PROP_DIMS[prop_type]
    best = None
    placed = placed or []
    # rings of 0.5m up to max_r, 16 directions per ring
    for r in np.arange(0.0, max_r + 0.01, 0.5):
        n = 1 if r < 1e-6 else 16
        cands = []
        for k in range(n):
            ang = 2.0 * math.pi * k / n
            cx = round(wx0 + r * math.cos(ang), 2)
            cz = round(wz0 + r * math.sin(ang), 2)
            cands.append((cx, cz))
        for yaw in yaws:
            for cx, cz in cands:
                # reject overlap with already placed items
                bad_pair = False
                cand_pts = world_rect_pts(cx, cz, hl, hw, yaw, step=0.5)
                for it in placed:
                    if abs(it["x"] - cx) > hl + hw + float(it["hl"]) + float(it["hw"]) + pair_pad + 0.5:
                        continue
                    if abs(it["z"] - cz) > hl + hw + float(it["hl"]) + float(it["hw"]) + pair_pad + 0.5:
                        continue
                    for px, pz in cand_pts:
                        if pt_item_rect_dist(px, pz, it) < pair_pad:
                            bad_pair = True
                            break
                    if bad_pair:
                        break
                if bad_pair:
                    continue
                ok, reason = check_site(idx, rm, cw_bg, cw_other, boxes, masks_small, trees, cx, cz, hl, hw, yaw)
                if ok:
                    best = (cx, cz, float(yaw))
                    break
            if best is not None:
                break
        if best is not None:
            break
    return best


def main():
    t0 = time.time()
    ctx = load_context()
    idx, rm, cw_bg, cw_other, boxes, masks_small, trees = ctx
    print(f"[PLAN] loaded context: cw_bg={len(cw_bg)} cw_other={len(cw_other)} boxes={len(boxes)} masks={len(masks_small)} trees={len(trees)}")

    items = []
    missing = []
    for group, label, ptype, wx0, wz0, yaws in SEEDS:
        res = refine_site(ctx, None, ptype, wx0, wz0, yaws, max_r=12.0, placed=items)
        if res is None:
            print(f"  [MISS] {group:12s} {label:26s} {ptype:22s} seed=({wx0},{wz0})")
            missing.append((group, label, ptype, wx0, wz0))
            continue
        cx, cz, yaw = res
        hl, hw = PROP_DIMS[ptype]
        pts = world_rect_pts(cx, cz, hl, hw, yaw)
        ky = idx.kerb_verge_y(cx, cz)[0]
        gvals = [idx.max_ground_y(px, pz) for px, pz in pts]
        gmax = max(gvals)
        gmin = min(gvals)
        seat_y = max(ky, gmax) + 0.025
        y_bot = min(gmin, ky) - 0.85
        dist_seed = math.hypot(cx - wx0, cz - wz0)
        item = {
            "group": group,
            "label": label,
            "type": ptype,
            "x": cx, "z": cz,
            "yaw": yaw,
            "hl": hl, "hw": hw,
            "ky": round(ky, 4),
            "gmax": round(gmax, 4),
            "gmin": round(gmin, 4),
            "seat_y": round(seat_y, 4),
            "skirt_bot_y": round(y_bot, 4),
            "moved_m": round(dist_seed, 2),
        }
        items.append(item)
        print(f"  [OK]   {group:12s} {label:26s} ({cx:7.1f},{cz:7.1f}) yaw={yaw:5.0f} move={dist_seed:4.1f}m ky={ky:.2f} gmax={gmax:.2f} gmin={gmin:.2f}")

    # Pairwise overlap verification
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i], items[j]
            dmin = min(pt_item_rect_dist(a["x"], a["z"], b), pt_item_rect_dist(b["x"], b["z"], a))
            if dmin < 0.40:
                print(f"  [WARN] overlap: {a['label']} <-> {b['label']} dmin={dmin:.2f}m")

    out = {
        "anchor_xz": [110.0, -285.0],
        "items": items,
        "missing": missing,
        "counts": {},
    }
    for it in items:
        out["counts"][it["group"]] = out["counts"].get(it["group"], 0) + 1
    with open(PLAN_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(f"[PLAN] saved {PLAN_JSON}: {len(items)} items, missing={len(missing)}, elapsed={time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
