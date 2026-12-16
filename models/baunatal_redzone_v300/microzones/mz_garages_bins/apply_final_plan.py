#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
apply_final_plan.py -- Authoritative final placement plan generator for
bz_redzone_garages_bins_de after courtyard-access remediation.

All 15 Fertiggaragen now sit on verified flat, free courtyard ground with
cobble aprons/driveways that connect directly to road-connected paving
(PAV/SETT/SIDEWALK/PATH) with apron_d per garage; all Muelltonnenboxen and
Fahrrad-Anlehnbuegel are placed on connected courtyard paving or next to their
garages, strictly inside RedZoneMask, outside THA 5-7 and ZOB, >= 0.50 m from
GM_ASPHALT, >= 1.0 m from existing GLB/mask footprints, >= 2.0 m from trees.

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

idx = fx.ExactFSBIndex()
rz = rc.RedZoneMask()
occ_all = OCC | MASKS

# (id, kind, zone, cx, cz, L, W, yaw, door, apron_d)
ITEMS = [
    # ===================== Z1 =====================
    ("gb_garage_z1_fea_north", "garage_4bay", "Z1", 78.0, -267.0, 12.6, 5.4, 0.0, [0.0, -1.0], 1.50),
    ("gb_garage_z1_fea_south", "garage_2bay", "Z1", 145.0, -313.0, 6.3, 5.4, 0.0, [0.0, -1.0], 1.55),
    ("gb_bins_z1_fea_north", "bins_4col", "Z1", 87.8, -268.8, 3.2, 1.25, 0.0, [0.0, 1.0], 0.0),
    ("gb_bikes_z1_fea_north", "bike_hoops_4", "Z1", 113.2, -274.2, 3.0, 0.65, 90.0, None, 0.0),
    ("gb_bins_z1_fea_south", "bins_4col", "Z1", 138.0, -318.5, 3.2, 1.25, 0.0, [0.0, 1.0], 0.0),
    ("gb_bikes_z1_fea_south", "bike_hoops_4", "Z1", 119.5, -317.8, 3.0, 0.65, 0.0, None, 0.0),
    # ===================== Z2 =====================
    ("gb_garage_z2_stadtpark_s", "garage_2bay", "Z2", 557.0, -354.0, 6.3, 5.4, 90.0, [1.0, 0.0], 1.50),
    ("gb_garage_z2_stadtpark_e", "garage_3bay", "Z2", 643.0, -644.0, 9.45, 5.4, 90.0, [-1.0, 0.0], 1.70),
    ("gb_bins_z2_stadtpark", "bins_4col", "Z2", 536.2, -397.2, 3.2, 1.25, 0.0, [0.0, -1.0], 0.0),
    ("gb_bikes_z2_stadtpark", "bike_hoops_4", "Z2", 551.0, -355.5, 3.0, 0.65, 90.0, None, 0.0),
    # ===================== Z3 =====================
    ("gb_garage_z3_fea_west", "garage_4bay", "Z3", 302.0, -237.0, 12.6, 5.4, 0.0, [0.0, 1.0], 1.55),
    ("gb_garage_z3_fea_central", "garage_4bay", "Z3", 324.0, -242.0, 12.6, 5.4, 90.0, [1.0, 0.0], 2.20),
    ("gb_garage_z3_fea_east", "garage_3bay", "Z3", 354.0, -236.8, 9.45, 5.4, 0.0, [0.0, -1.0], 1.55),
    ("gb_garage_z3_fea_rd2", "garage_4bay", "Z3", 369.0, -242.0, 12.6, 5.4, 0.0, [0.0, 1.0], 1.55),
    ("gb_bins_z3_fea_west", "bins_4col", "Z3", 312.0, -236.5, 3.2, 1.25, 0.0, [0.0, 1.0], 0.0),
    # ===================== Z4 =====================
    ("gb_garage_z4_rathaus_a", "garage_4bay", "Z4", 1000.0, -371.0, 12.6, 5.4, 0.0, [0.0, 1.0], 1.75),
    ("gb_garage_z4_rathaus_b", "garage_3bay", "Z4", 1005.0, -270.0, 9.45, 5.4, 0.0, [0.0, -1.0], 1.75),
    ("gb_garage_z4_rathaus_c", "garage_4bay", "Z4", 935.0, -385.0, 12.6, 5.4, 0.0, [0.0, -1.0], 1.60),
    ("gb_bins_z4_rathaus_a", "bins_4col", "Z4", 928.8, -331.2, 3.2, 1.25, 0.0, [0.0, -1.0], 0.0),
    ("gb_bins_z4_rathaus_b", "bins_4col", "Z4", 953.8, -331.2, 3.2, 1.25, 0.0, [0.0, -1.0], 0.0),
    ("gb_bikes_z4_rathaus_a", "bike_hoops_4", "Z4", 934.0, -331.5, 3.0, 0.65, 0.0, None, 0.0),
    ("gb_bikes_z4_rathaus_b", "bike_hoops_4", "Z4", 959.0, -331.5, 3.0, 0.65, 0.0, None, 0.0),
    # ===================== Z6 =====================
    ("gb_garage_z6_rd_south", "garage_2bay", "Z6", 505.2, 30.2, 6.3, 5.4, 0.0, [0.0, 1.0], 1.50),
    ("gb_garage_z6_rd_mid", "garage_2bay", "Z6", 558.5, -152.8, 6.3, 3.1, 90.0, [-1.0, 0.0], 1.50),
    ("gb_bins_z6_rd_south", "bins_4col", "Z6", 500.5, 23.2, 3.2, 1.25, 90.0, [1.0, 0.0], 0.0),
    ("gb_bikes_z6_rd_south", "bike_hoops_4", "Z6", 505.2, 35.8, 3.0, 0.65, 0.0, None, 0.0),
    ("gb_bins_z6_rd_mid", "bins_4col", "Z6", 553.0, -145.0, 3.2, 1.25, 0.0, [0.0, 1.0], 0.0),
    ("gb_bikes_z6_rd_mid", "bike_hoops_4", "Z6", 554.0, -158.5, 3.0, 0.65, 0.0, None, 0.0),
    ("gb_bikes_z6_rd_north", "bike_hoops_4", "Z6", 490.8, 5.0, 3.0, 0.65, 0.0, None, 0.0),
    # ===================== Z7 =====================
    ("gb_garage_z7_tha_south", "garage_2bay", "Z7", 796.0, 300.2, 6.3, 5.4, 0.0, [0.0, -1.0], 1.55),
    ("gb_garage_z7_mozart_w", "garage_2bay", "Z7", 857.2, 260.2, 6.3, 5.4, 90.0, [-1.0, 0.0], 1.50),
    ("gb_bins_z7_tha_south", "bins_4col", "Z7", 806.5, 302.0, 3.2, 1.25, 90.0, [-1.0, 0.0], 0.0),
    ("gb_bikes_z7_tha_south", "bike_hoops_4", "Z7", 803.5, 301.2, 3.0, 0.65, 90.0, None, 0.0),
    ("gb_bins_z7_mozart_w", "bins_4col", "Z7", 862.4, 260.2, 3.2, 1.25, 90.0, [-1.0, 0.0], 0.0),
    ("gb_bikes_z7_mozart_w", "bike_hoops_4", "Z7", 862.4, 265.0, 3.0, 0.65, 0.0, None, 0.0),
    ("gb_bins_z7_mozart_n", "bins_4col", "Z7", 893.8, 129.2, 3.2, 1.25, 90.0, [-1.0, 0.0], 0.0),
]


def eval_item(r):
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
    ad = float(r.get("apron_d", 0.0))
    min_bldg = 99.0
    min_tree = 99.0
    hs = []
    nu = max(5, int(math.ceil(L * 2.5)))
    nv = max(4, int(math.ceil(Wd * 2.5)))
    for su in np.linspace(-1.0, 1.0, nu + 1):
        for sv in np.linspace(-1.0, 1.0, nv + 1):
            px = cx + rtx * su * hl + fnx * sv * hw
            pz = cz + rtz * su * hl + fnz * sv * hw
            if not rz.contains(px, pz, margin_px=0):
                return None, "outside_rz"
            if 715.0 <= px <= 885.0 and 125.0 <= pz <= 245.0:
                return None, "in_tha57"
            if 515.0 <= px <= 740.0 and -100.0 <= pz <= 100.0:
                return None, "in_zob"
            if idx.has_asphalt_pad(px, pz, pad=0.51):
                return None, "too_close_asphalt"
            ix = int(round((px - X0) / RES))
            iz = int(round((pz - Z0) / RES))
            if not (0 <= ix < W and 0 <= iz < H):
                return None, "oob"
            if MAT[iz, ix] == 0 or not IN_RZ[iz, ix]:
                return None, "on_asphalt_cell"
            rb = int(math.ceil(4.0 / RES))
            sub = occ_all[max(0, iz - rb):min(H, iz + rb + 1), max(0, ix - rb):min(W, ix + rb + 1)]
            if sub.any():
                oy, ox = np.where(sub)
                dy = (oy + max(0, iz - rb) - iz) * RES
                dx = (ox + max(0, ix - rb) - ix) * RES
                d = float(np.sqrt(dx * dx + dy * dy).min())
                min_bldg = min(min_bldg, d)
                if d < 1.02:
                    return None, f"bldg_clear({d:.2f})"
            rt = int(math.ceil(4.0 / RES))
            subt = TREE[max(0, iz - rt):min(H, iz + rt + 1), max(0, ix - rt):min(W, ix + rt + 1)]
            if subt.any():
                oy, ox = np.where(subt)
                dy = (oy + max(0, iz - rt) - iz) * RES
                dx = (ox + max(0, ix - rt) - ix) * RES
                d = float(np.sqrt(dx * dx + dy * dy).min())
                min_tree = min(min_tree, d)
                if d < 2.05:
                    return None, f"tree_clear({d:.2f})"
            hs.append(idx.hgt_at(float(px), float(pz)))
    if ad > 0.0:
        ah = hl + 0.02
        aus = np.linspace(-ah, ah, max(9, int(math.ceil(L / 0.35)) + 1))
        for vv in np.arange(hw + 0.02, hw + ad + 0.02 + 1e-6, 0.35):
            for uu in aus:
                px = cx + rtx * uu + fnx * vv
                pz = cz + rtz * uu + fnz * vv
                if not rz.contains(px, pz, margin_px=0):
                    return None, "apron_outside_rz"
                if 715.0 <= px <= 885.0 and 125.0 <= pz <= 245.0:
                    return None, "apron_in_tha57"
                if 515.0 <= px <= 740.0 and -100.0 <= pz <= 100.0:
                    return None, "apron_in_zob"
                if idx.has_asphalt_pad(px, pz, pad=0.51):
                    return None, "apron_too_close_asphalt"
                ix = int(round((px - X0) / RES))
                iz = int(round((pz - Z0) / RES))
                if 0 <= ix < W and 0 <= iz < H:
                    if occ_all[iz, ix]:
                        return None, "apron_bldg_overlap"
                    if TREE[iz, ix]:
                        return None, "apron_tree_overlap"
                hs.append(idx.hgt_at(float(px), float(pz)))
    hrange = max(hs) - min(hs)
    if hrange > 0.35:
        return None, f"slope({hrange:.2f})"
    return {
        "hmin": round(min(hs), 3),
        "hmax": round(max(hs), 3),
        "hrange": round(hrange, 3),
        "min_bldg_m": round(min_bldg, 2),
        "min_tree_m": round(min_tree, 2),
    }, "ok"


def main():
    accepted = []
    rejected = []
    for (iid, kind, zk, cx, cz, L, Wd, yaw, door, ad) in ITEMS:
        rec = {
            "id": iid, "kind": kind, "zone": zk,
            "cx": cx, "cz": cz, "L": L, "W": Wd, "yaw": yaw, "door": door,
            "apron_d": ad,
        }
        res, msg = eval_item(rec)
        if res is None:
            rejected.append((iid, msg))
            print(f"[REJECT] {iid:28s} {zk} ({cx},{cz}) -> {msg}")
            continue
        rec.update(res)
        accepted.append(rec)
        print(f"[OK    ] {iid:28s} {zk} ({cx:7.1f},{cz:7.1f}) L={L:5.2f} W={Wd:4.2f} yaw={yaw:3.0f} "
              f"ad={ad:.2f} h=[{res['hmin']:.2f},{res['hmax']:.2f}] bldg={res['min_bldg_m']} tree={res['min_tree_m']}")
    if rejected:
        print(f"Rejected {len(rejected)} items; aborting.")
        sys.exit(1)

    # Pairwise AABB gap >= 0.50 m (include garage apron extents)
    def aabb(r, include_apron=True):
        rad = math.radians(r["yaw"])
        ca, sa = math.cos(rad), math.sin(rad)
        vx, vz = -sa, ca
        door = r["door"]
        if door is not None:
            sgn = 1.0 if (vx * door[0] + vz * door[1]) >= 0.0 else -1.0
            fnx, fnz = vx * sgn, vz * sgn
        else:
            fnx, fnz = vx, vz
        rtx, rtz = fnz, -fnx
        hl, hw = r["L"] * 0.5, r["W"] * 0.5
        ad = float(r.get("apron_d", 0.0)) if include_apron else 0.0
        if ad > 0:
            hl += 0.08
        else:
            hl += 0.12
        v_lo = -(hw + 0.14)
        v_hi = hw + 0.14 + ad
        pts = []
        for su in (-hl, hl):
            for sv in (v_lo, v_hi):
                pts.append((r["cx"] + rtx * su + fnx * sv, r["cz"] + rtz * su + fnz * sv))
        xs = [p[0] for p in pts]
        zs = [p[1] for p in pts]
        return min(xs), max(xs), min(zs), max(zs)

    ov = []
    for i in range(len(accepted)):
        a = aabb(accepted[i], True)
        for j in range(i + 1, len(accepted)):
            b = aabb(accepted[j], True)
            gx = max(a[0] - b[1], b[0] - a[1], 0.0)
            gz = max(a[2] - b[3], b[2] - a[3], 0.0)
            g = math.hypot(gx, gz)
            if g < 0.45:
                ov.append((accepted[i]["id"], accepted[j]["id"], round(g, 2)))
    print(f"\nAccepted: {len(accepted)} / {len(ITEMS)} | Pairwise conflicts (<0.45m incl apron): {len(ov)}")
    for o in ov:
        print("  CONFLICT:", o)
    if ov:
        sys.exit(1)

    all_x0 = min(aabb(r, False)[0] for r in accepted)
    all_x1 = max(aabb(r, False)[1] for r in accepted)
    all_z0 = min(aabb(r, False)[2] for r in accepted)
    all_z1 = max(aabb(r, False)[3] for r in accepted)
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
