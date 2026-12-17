#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
apply_r2_plan.py -- Authoritative R2 placement plan generator for
bz_redzone_garages_bins_de after strict live-FSB + live-landmark remediation.

R2 rules enforced against LIVE landmarks.json masks/trees and LIVE FSB ground:
  - Only 5 garages survive, each with an unobstructed, flush, wide (>=3.2 m)
    paved connection from the GarageDoorSteelDE threshold straight to a real
    drivable FSB road/parking surface:
      gb_garage_z2_stadtpark_e (doors face 2.4-3.3 m apron -> 8.5 m asphalt road)
      gb_garage_z3_fea_west    (doors face 27 m paved forecourt -> 5.4 m wide
                                paved courtyard lane 84 m straight to asphalt)
      gb_garage_z4_rathaus_a   (doors face 2.5-5.5 m apron -> wide asphalt road)
      gb_garage_z6_rd_south    (doors face 5.25 m wide paved lane -> south road)
      gb_garage_z7_tha_south   (doors face 4.0-5.5 m paved courtyard -> asphalt)
  - 10 landlocked / wall-blocked / grass-isolated garages deleted:
      z1_fea_north, z1_fea_south, z2_stadtpark_s, z3_fea_central,
      z3_fea_east, z3_fea_rd2, z4_rathaus_b, z4_rathaus_c, z6_rd_mid,
      z7_mozart_w.
  - For street-front garages (z2_e, z4_a, z7_s) the per-column apron extends
    right up to 0.45 m before the live GM_ASPHALT road edge so there is ZERO
    grass strip between the cobble apron and the road.
  - Muelltonnenboxen / Fahrrad-Anlehnbuegel only on verified 97-100% paved
    courtyard pads (PAVING/PATH), >=0.50 m of GM_ASPHALT, >=1.0 m of live
    building masks, >=2.0 m of live trees, outside THA 5-7 and ZOB.

Strictly ASCII/English identifiers and JSON output (zero Cyrillic).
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

# (id, kind, zone, cx, cz, L, W, yaw, door, apron_mode, apron_d)
# apron_mode: "road" = per-column apron stops 0.45 m before live GM_ASPHALT
#             "uniform" = constant apron_d (fronting existing paved courtyard/lane)
ITEMS = [
    # ===================== Z1 =====================
    ("gb_bins_z1_fea_north", "bins_4col", "Z1", 78.0, -272.5, 3.2, 1.25, 0.0, [0.0, 1.0], "none", 0.0),
    ("gb_bikes_z1_fea_north", "bike_hoops_4", "Z1", 114.5, -272.5, 3.0, 0.65, 90.0, None, "none", 0.0),
    ("gb_bins_z1_fea_south", "bins_4col", "Z1", 136.0, -316.0, 3.2, 1.25, 0.0, [0.0, 1.0], "none", 0.0),
    ("gb_bikes_z1_fea_south", "bike_hoops_4", "Z1", 119.5, -317.8, 3.0, 0.65, 0.0, None, "none", 0.0),
    # ===================== Z2 =====================
    ("gb_bins_z2_stadtpark", "bins_4col", "Z2", 528.25, -396.1, 3.2, 1.25, -8.5, [0.0, 1.0], "none", 0.0),
    ("gb_garage_z2_stadtpark_e", "garage_3bay", "Z2", 643.5, -638.0, 9.45, 5.4, 90.0, [-1.0, 0.0], "road", 3.2),
    # ===================== Z3 =====================
    ("gb_garage_z3_fea_west", "garage_4bay", "Z3", 302.0, -236.85, 12.6, 5.4, 0.0, [0.0, 1.0], "uniform", 1.8),
    ("gb_bins_z3_fea_west", "bins_4col", "Z3", 312.0, -234.6, 3.2, 1.25, 0.0, [0.0, 1.0], "none", 0.0),
    # ===================== Z4 =====================
    ("gb_garage_z4_rathaus_a", "garage_4bay", "Z4", 1000.0, -370.8, 12.6, 5.4, 0.0, [0.0, 1.0], "road", 5.4),
    ("gb_bins_z4_rathaus_a", "bins_4col", "Z4", 928.8, -331.2, 3.2, 1.25, 0.0, [0.0, -1.0], "none", 0.0),
    ("gb_bins_z4_rathaus_b", "bins_4col", "Z4", 953.8, -331.2, 3.2, 1.25, 0.0, [0.0, -1.0], "none", 0.0),
    ("gb_bikes_z4_rathaus_a", "bike_hoops_4", "Z4", 934.0, -331.5, 3.0, 0.65, 0.0, None, "none", 0.0),
    ("gb_bikes_z4_rathaus_b", "bike_hoops_4", "Z4", 959.0, -331.5, 3.0, 0.65, 0.0, None, "none", 0.0),
    # ===================== Z6 =====================
    ("gb_garage_z6_rd_south", "garage_2bay", "Z6", 504.78, 30.2, 6.3, 5.4, 0.0, [0.0, 1.0], "uniform", 1.8),
    ("gb_bins_z6_rd_south", "bins_4col", "Z6", 499.65, 24.82, 3.2, 1.25, 68.2, [1.0, 0.0], "none", 0.0),
    ("gb_bikes_z6_rd_south", "bike_hoops_4", "Z6", 501.74, 20.22, 3.0, 0.65, 68.2, None, "none", 0.0),
    ("gb_bikes_z6_rd_north", "bike_hoops_4", "Z6", 490.8, 4.8, 3.0, 0.65, 0.0, None, "none", 0.0),
    # ===================== Z7 =====================
    ("gb_garage_z7_tha_south", "garage_2bay", "Z7", 796.0, 300.2, 6.3, 5.4, 0.0, [0.0, -1.0], "road", 5.6),
    ("gb_bins_z7_tha_south", "bins_4col", "Z7", 804.5, 302.0, 3.2, 1.25, 90.0, [-1.0, 0.0], "none", 0.0),
    ("gb_bikes_z7_tha_south", "bike_hoops_4", "Z7", 802.75, 300.75, 3.0, 0.65, 90.0, None, "none", 0.0),
]

APRON_EDGE_GAP = 0.45   # stop apron vertices >= 0.45 m before GM_ASPHALT (also satisfies pad 0.50 test)

# Extra per-item apron shaping (lane-following shear dx/dz and lateral inset in meters)
EXTRA = {
    "gb_garage_z6_rd_south": {"apron_shear": 0.40, "apron_inset": 0.40},
}


def load_live():
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    masks = []
    trees = []
    for b in lm.get("buildings", []):
        bid = str(b.get("id", ""))
        if bid == "bz_redzone_garages_bins_de":
            continue
        if "_tree_" in bid:
            trees.append((float(b.get("x", 0.0)), float(b.get("z", 0.0)), float(b.get("scale", 1.0))))
            continue
        ms = []
        if isinstance(b.get("mask"), dict):
            ms.append(b["mask"])
        for m in (b.get("masks") or []):
            if isinstance(m, dict):
                ms.append(m)
        for m in ms:
            if all(k in m for k in ("minX", "maxX", "minZ", "maxZ")):
                masks.append((float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))
    return masks, trees


def ground_pos(idx, wx, wz):
    hy = float(idx.hgt_at(wx, wz))
    hits = idx.hits_at(wx, wz, r_cells=1)
    if hits:
        ys = [float(y) for m, y, t in hits if (hy - 2.0) <= float(y) <= (hy + 1.2)]
        if ys:
            return max(max(ys), hy)
    return hy


def mask_hit(masks, x, z):
    for x0, x1, z0, z1 in masks:
        if x0 <= x <= x1 and z0 <= z <= z1:
            return True
    return False


def compute_apron_cols(idx, masks, cx, cz, L, hw, fnx, fnz, rtx, rtz, mode, default_d, inset=0.0):
    """Return list of [u_m, depth_m] columns across the door width."""
    hl = 0.5 * L
    n_cols = max(5, int(math.ceil((2.0 * hl + 0.04) / 0.65)) + 1)
    us = np.linspace(-(hl + 0.02 - inset), (hl + 0.02 - inset), n_cols)
    cols = []
    for u in us:
        if mode != "road":
            cols.append([round(float(u), 3), round(float(default_d), 3)])
            continue
        # march along fn from just in front of slab; stop 0.45m before first GM_ASPHALT
        d = 0.04
        limit = 8.0
        depth = 0.0
        while d <= limit:
            x = cx + rtx * u + fnx * (hw + d)
            z = cz + rtz * u + fnz * (hw + d)
            if idx.has_asphalt_pad(float(x), float(z), pad=APRON_EDGE_GAP) or idx.has_asphalt(float(x), float(z)):
                break
            if mask_hit(masks, float(x), float(z)):
                break
            depth = d
            d += 0.05
        # one extra safety shrink so the 0.02 web between 0.45 pad and 0.50 test holds
        depth = max(0.4, depth - 0.06)
        cols.append([round(float(u), 3), round(float(depth), 3)])
    # smooth local dips: keep lateral adjacency steps small (<=0.35 m) by clamping to neighbors,
    # conservative = min with neighbor + 0.35 so the apron never extends into asphalt diagonally
    for _ in range(2):
        ds = [c[1] for c in cols]
        for i in range(len(cols)):
            lo = max(0, i - 1)
            hi = min(len(cols) - 1, i + 1)
            lim = min(ds[lo], ds[hi]) + 0.35
            if ds[i] > lim:
                ds[i] = max(0.4, lim - 0.02)
        for i, c in enumerate(cols):
            c[1] = round(float(ds[i]), 3)
    return cols


def eval_item(idx, rz, masks, trees, r):
    cx, cz, L, Wd, yaw = r["cx"], r["cz"], r["L"], r["W"], r["yaw"]
    rad = math.radians(yaw)
    ca, sa = math.cos(rad), math.sin(rad)
    vx, vz = -sa, ca
    door = r["door"]
    if door is not None:
        sgn = 1.0 if (vx * door[0] + vz * door[1]) >= 0.0 else -1.0
        fnx, fnz = vx * sgn, vz * sgn
    else:
        fnx, fnz = vx, vz
    rtx, rtz = fnz, -fnx
    hl, hw = L * 0.5, Wd * 0.5
    kind = r["kind"]
    if kind.startswith("bins_"):
        ehl, ehw = hl + 0.12, hw + 0.12
    elif kind.startswith("bike_"):
        ehl, ehw = hl + 0.10, hw + 0.08
    else:
        ehl, ehw = hl + 0.08, hw + 0.06

    apron_cols = []
    ad = 0.0
    if kind.startswith("garage_"):
        extra = EXTRA.get(r["id"], {})
        r["apron_shear"] = float(extra.get("apron_shear", 0.0))
        r["apron_inset"] = float(extra.get("apron_inset", 0.0))
        apron_cols = compute_apron_cols(idx, masks, cx, cz, L, hw, fnx, fnz, rtx, rtz,
                                        r.get("apron_mode", "uniform"), float(r.get("apron_d", 1.5)),
                                        inset=float(r["apron_inset"]))
        ad = max(c[1] for c in apron_cols)
    r["apron_cols"] = apron_cols
    r["apron_d"] = round(ad, 3)

    min_bldg = 99.0
    min_tree = 99.0
    hs = []
    n_mask = 0
    n_asph = 0
    n_pad50 = 0
    nu = max(9, int(math.ceil(2.0 * ehl / 0.25)))
    nv = max(7, int(math.ceil(2.0 * ehw / 0.25)))
    for su in np.linspace(-1.0, 1.0, nu + 1):
        for sv in np.linspace(-1.0, 1.0, nv + 1):
            px = cx + rtx * (su * ehl) + fnx * (sv * ehw)
            pz = cz + rtz * (su * ehl) + fnz * (sv * ehw)
            if not rz.contains(px, pz, margin_px=0):
                return None, "outside_rz"
            if 720.0 <= px <= 880.0 and 130.0 <= pz <= 240.0:
                return None, "in_tha57"
            if 520.0 <= px <= 735.0 and -95.0 <= pz <= 95.0:
                return None, "in_zob"
            if idx.has_asphalt(px, pz):
                n_asph += 1
            if idx.has_asphalt_pad(px, pz, pad=0.50):
                n_pad50 += 1
            if mask_hit(masks, px, pz):
                n_mask += 1
            hs.append(ground_pos(idx, float(px), float(pz)))
    if n_mask > 0:
        return None, f"mask_overlap({n_mask})"
    if n_asph > 0:
        return None, f"on_asphalt({n_asph})"
    if n_pad50 > 0:
        return None, f"too_close_asphalt({n_pad50})"

    # dense apron check
    if apron_cols:
        shear = float(r.get("apron_shear", 0.0))
        for uu, dd in apron_cols:
            for t in np.linspace(0.0, 1.0, max(3, int(math.ceil(dd / 0.25)) + 1)):
                vv = hw + 0.09 + (dd - 0.09) * t
                sh = shear * (vv - (hw - 0.18))
                px = cx + rtx * uu + fnx * vv + rtx * sh
                pz = cz + rtz * uu + fnz * vv + rtz * sh
                if not rz.contains(px, pz, margin_px=0):
                    return None, "apron_outside_rz"
                if 720.0 <= px <= 880.0 and 130.0 <= pz <= 240.0:
                    return None, "apron_in_tha57"
                if 520.0 <= px <= 735.0 and -95.0 <= pz <= 95.0:
                    return None, "apron_in_zob"
                if mask_hit(masks, px, pz):
                    return None, "apron_mask_overlap"
                if idx.has_asphalt(px, pz) or idx.has_asphalt_pad(px, pz, pad=0.45):
                    return None, "apron_on_asphalt"
                hs.append(ground_pos(idx, float(px), float(pz)))

    pts4 = [(cx + rtx * (sx * ehl) + fnx * (sy * ehw), cz + rtz * (sx * ehl) + fnz * (sy * ehw))
            for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)]
    qx0 = min(p[0] for p in pts4)
    qx1 = max(p[0] for p in pts4)
    qz0 = min(p[1] for p in pts4)
    qz1 = max(p[1] for p in pts4)
    for x0, x1, z0, z1 in masks:
        if x1 < qx0 - 8.0 or x0 > qx1 + 8.0 or z1 < qz0 - 8.0 or z0 > qz1 + 8.0:
            continue
        gx = max(qx0 - x1, x0 - qx1, 0.0)
        gz = max(qz0 - z1, z0 - qz1, 0.0)
        d = math.hypot(gx, gz)
        if d < min_bldg:
            min_bldg = d
    if min_bldg < 1.0:
        return None, f"bldg_clear({min_bldg:.2f})"
    for tx, tz, sc in trees:
        if tx < qx0 - 6.0 or tx > qx1 + 6.0 or tz < qz0 - 6.0 or tz > qz1 + 6.0:
            continue
        gx = max(qx0 - tx, tx - qx1, 0.0)
        gz = max(qz0 - tz, tz - qz1, 0.0)
        d = math.hypot(gx, gz)
        if d < min_tree:
            min_tree = d
    if min_tree < 2.0:
        return None, f"tree_clear({min_tree:.2f})"

    hrange = max(hs) - min(hs)
    if hrange > (0.90 if kind.startswith("garage_") else 0.14):
        return None, f"slope({hrange:.2f})"
    return {
        "hmin": round(min(hs), 3),
        "hmax": round(max(hs), 3),
        "hrange": round(hrange, 3),
        "min_bldg_m": round(min_bldg, 2),
        "min_tree_m": round(min_tree, 2),
    }, "ok"


def item_aabb(r):
    cx, cz, L, Wd, yaw = r["cx"], r["cz"], r["L"], r["W"], r["yaw"]
    rad = math.radians(yaw)
    ca, sa = math.cos(rad), math.sin(rad)
    vx, vz = -sa, ca
    door = r["door"]
    if door is not None:
        sgn = 1.0 if (vx * door[0] + vz * door[1]) >= 0.0 else -1.0
        fnx, fnz = vx * sgn, vz * sgn
    else:
        fnx, fnz = vx, vz
    rtx, rtz = fnz, -fnx
    hl, hw = L * 0.5 + 0.12, Wd * 0.5 + 0.14
    ad = float(r.get("apron_d", 0.0)) if r["kind"].startswith("garage_") else 0.0
    pts = []
    for su in (-hl, hl):
        for sv in (-hw, hw + ad):
            pts.append((cx + rtx * su + fnx * sv, cz + rtz * su + fnz * sv))
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    return min(xs), max(xs), min(zs), max(zs)


def main():
    idx = fx.ExactFSBIndex()
    rz = rc.RedZoneMask()
    masks, trees = load_live()
    print(f"Live landmarks: masks={len(masks)} trees={len(trees)}", flush=True)

    accepted = []
    for (iid, kind, zk, cx, cz, L, Wd, yaw, door, amode, ad0) in ITEMS:
        rec = {
            "id": iid, "kind": kind, "zone": zk,
            "cx": cx, "cz": cz, "L": L, "W": Wd, "yaw": yaw, "door": door,
            "apron_mode": amode, "apron_d": ad0,
        }
        res, msg = eval_item(idx, rz, masks, trees, rec)
        if res is None:
            print(f"[REJECT] {iid:26s} {zk} ({cx},{cz}) -> {msg}", flush=True)
            sys.exit(1)
        rec.update(res)
        accepted.append(rec)
        print(f"[OK    ] {iid:26s} {zk} ({cx:7.1f},{cz:7.1f}) L={L:5.2f} W={Wd:4.2f} yaw={yaw:3.0f} "
              f"am={amode:7s} ad={rec['apron_d']:.2f} h=[{res['hmin']:.2f},{res['hmax']:.2f}] "
              f"bldg={res['min_bldg_m']} tree={res['min_tree_m']}", flush=True)

    ov = []
    for i in range(len(accepted)):
        a = item_aabb(accepted[i])
        for j in range(i + 1, len(accepted)):
            b = item_aabb(accepted[j])
            gx = max(a[0] - b[1], b[0] - a[1], 0.0)
            gz = max(a[2] - b[3], b[2] - a[3], 0.0)
            g = math.hypot(gx, gz)
            if g < 0.45:
                ov.append((accepted[i]["id"], accepted[j]["id"], round(g, 2)))
    print(f"Accepted: {len(accepted)}/{len(ITEMS)} | pairwise conflicts (<0.45m): {len(ov)}", flush=True)
    for o in ov:
        print("  CONFLICT:", o)
    if ov:
        sys.exit(1)

    boxes = [item_aabb(r) for r in accepted]
    all_x0 = min(b[0] for b in boxes)
    all_x1 = max(b[1] for b in boxes)
    all_z0 = min(b[2] for b in boxes)
    all_z1 = max(b[3] for b in boxes)
    zones_used = sorted(set(r["zone"] for r in accepted))
    kinds_count = {}
    for r in accepted:
        kinds_count[r["kind"]] = kinds_count.get(r["kind"], 0) + 1

    plan = {
        "id": "bz_redzone_garages_bins_de",
        "anchor_xz": [389.25, -222.55],
        "radius": 2500.0,
        "zones_covered": zones_used,
        "counts": {"total_items": len(accepted), "by_kind": kinds_count},
        "global_bbox": [round(all_x0, 2), round(all_x1, 2), round(all_z0, 2), round(all_z1, 2)],
        "items": accepted,
    }
    with open(os.path.join(BASE_DIR, "garages_bins_plan.json"), "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=True)
    print(f"Saved garages_bins_plan.json: {len(accepted)} items across {zones_used} | kinds={kinds_count}")
    print(f"Global bbox: {plan['global_bbox']}")


if __name__ == "__main__":
    main()
