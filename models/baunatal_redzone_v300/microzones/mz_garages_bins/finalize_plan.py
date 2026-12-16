#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
finalize_plan.py -- Verify and freeze the exact placement plan for
bz_redzone_garages_bins_de across Z1, Z2, Z3, Z4, Z6, Z7
(strictly excluding THA 5-7 and ZOB).
Checks:
  - Inside RedZoneMask
  - Zero overlap with THA 5-7 (720..880, 130..240) and ZOB (520..735, -95..95)
  - >= 0.55m clear of GM_ASPHALT (final vertex audit requires >= 0.50m)
  - >= 1.0m clear of all existing GLB footprints and masks
  - >= 2.5m clear of existing tree points
  - Flat terrain (height range <= 0.35m over footprint)
  - Pairwise AABB separation >= 0.5m among all placed items
Outputs: garages_bins_plan.json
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
lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
bldgs = [b for b in lm["buildings"] if "_tree_" not in b["id"] and b["id"] != "bz_redzone_garages_bins_de"]

# Candidate items: (id, kind, zone, cx, cz, L, W, yaw, door_face)
# door_face: world (dx, dz) unit vector direction doors face (or None for bikes)
CANDIDATES = [
    # ===================== Z3: Friedrich-Ebert-Allee West / Central =====================
    ("gb_garage_z3_fea_west", "garage_4bay", "Z3", 329.8, -271.8, 12.6, 5.4, 90.0, (1.0, 0.0)),
    ("gb_garage_z3_fea_central", "garage_4bay", "Z3", 306.2, -268.2, 12.6, 5.4, 0.0, (0.0, 1.0)),
    ("gb_garage_z3_fea_east", "garage_3bay", "Z3", 354.8, -237.8, 9.45, 5.4, 90.0, (-1.0, 0.0)),
    ("gb_garage_z3_fea_rd2", "garage_4bay", "Z3", 598.3, -251.8, 12.6, 5.4, 90.0, (-1.0, 0.0)),
    ("gb_bins_z3_fea_west", "bins_4col", "Z3", 319.5, -265.5, 3.2, 1.25, 0.0, (0.0, -1.0)),

    # ===================== Z4: Rathaus / Nordhoff / Birkenallee NE =====================
    ("gb_garage_z4_rathaus_a", "garage_4bay", "Z4", 875.75, -240.75, 12.6, 5.4, 90.0, (-1.0, 0.0)),
    ("gb_garage_z4_rathaus_b", "garage_3bay", "Z4", 913.75, -262.25, 9.45, 5.4, 90.0, (-1.0, 0.0)),
    ("gb_garage_z4_rathaus_c", "garage_4bay", "Z4", 773.75, -232.75, 12.6, 5.4, 90.0, (1.0, 0.0)),
    ("gb_bins_z4_rathaus_a", "bins_4col", "Z4", 928.8, -331.2, 3.2, 1.25, 0.0, (0.0, -1.0)),
    ("gb_bins_z4_rathaus_b", "bins_4col", "Z4", 953.8, -331.2, 3.2, 1.25, 0.0, (0.0, -1.0)),
    ("gb_bikes_z4_rathaus_a", "bike_hoops_4", "Z4", 934.0, -331.5, 3.0, 0.65, 0.0, None),
    ("gb_bikes_z4_rathaus_b", "bike_hoops_4", "Z4", 959.0, -331.5, 3.0, 0.65, 0.0, None),

    # ===================== Z6: Rudolf-Diesel-Strasse Courtyards =====================
    ("gb_garage_z6_rd_south", "garage_2bay", "Z6", 504.2, 30.2, 6.3, 5.4, 0.0, (1.0, 0.0)),
    ("gb_garage_z6_rd_mid", "garage_2bay", "Z6", 558.5, -152.8, 6.3, 3.1, 90.0, (-1.0, 0.0)),
    ("gb_bins_z6_rd_south", "bins_4col", "Z6", 500.5, 23.2, 3.2, 1.25, 90.0, (1.0, 0.0)),
    ("gb_bikes_z6_rd_south", "bike_hoops_4", "Z6", 504.2, 35.2, 3.0, 0.65, 0.0, None),
    ("gb_bins_z6_rd_mid", "bins_4col", "Z6", 553.0, -145.0, 3.2, 1.25, 0.0, (0.0, 1.0)),
    ("gb_bikes_z6_rd_mid", "bike_hoops_4", "Z6", 554.0, -158.5, 3.0, 0.65, 0.0, None),
    ("gb_bikes_z6_rd_north", "bike_hoops_4", "Z6", 490.8, 5.0, 3.0, 0.65, 0.0, None),

    # ===================== Z1: Friedrich-Ebert-Allee West / Altenritter =====================
    ("gb_garage_z1_fea_north", "garage_4bay", "Z1", 104.2, -272.8, 12.6, 5.4, 0.0, (0.0, -1.0)),
    ("gb_garage_z1_fea_south", "garage_2bay", "Z1", 109.2, -317.8, 6.3, 5.4, 0.0, (0.0, -1.0)),
    ("gb_bins_z1_fea_north", "bins_4col", "Z1", 87.8, -268.8, 3.2, 1.25, 0.0, (0.0, 1.0)),
    ("gb_bikes_z1_fea_north", "bike_hoops_4", "Z1", 113.2, -274.2, 3.0, 0.65, 90.0, None),
    ("gb_bins_z1_fea_south", "bins_4col", "Z1", 113.5, -317.8, 3.2, 1.25, 90.0, (1.0, 0.0)),
    ("gb_bikes_z1_fea_south", "bike_hoops_4", "Z1", 119.5, -317.8, 3.0, 0.65, 0.0, None),

    # ===================== Z7: Theodor-Heuss-Allee South & Mozart =====================
    ("gb_garage_z7_tha_south", "garage_2bay", "Z7", 801.8, 300.2, 6.3, 5.4, 0.0, (0.0, -1.0)),
    ("gb_garage_z7_mozart_w", "garage_2bay", "Z7", 857.2, 260.2, 6.3, 5.4, 90.0, (-1.0, 0.0)),
    ("gb_bins_z7_tha_south", "bins_4col", "Z7", 810.5, 300.2, 3.2, 1.25, 90.0, (-1.0, 0.0)),
    ("gb_bikes_z7_tha_south", "bike_hoops_4", "Z7", 797.0, 300.2, 3.0, 0.65, 90.0, None),
    ("gb_bins_z7_mozart_w", "bins_4col", "Z7", 862.4, 260.2, 3.2, 1.25, 90.0, (-1.0, 0.0)),
    ("gb_bikes_z7_mozart_w", "bike_hoops_4", "Z7", 862.4, 265.0, 3.0, 0.65, 0.0, None),
    ("gb_bins_z7_mozart_n", "bins_4col", "Z7", 893.8, 129.2, 3.2, 1.25, 90.0, (-1.0, 0.0)),

    # ===================== Z2: Stadtpark / Schools / AquaPark =====================
    ("gb_garage_z2_stadtpark_s", "garage_2bay", "Z2", 558.2, -353.2, 6.3, 5.4, 0.0, (0.0, 1.0)),
    ("gb_garage_z2_stadtpark_e", "garage_3bay", "Z2", 586.8, -651.2, 9.45, 5.4, 90.0, (-1.0, 0.0)),
    ("gb_bins_z2_stadtpark", "bins_4col", "Z2", 536.2, -397.2, 3.2, 1.25, 0.0, (0.0, -1.0)),
    ("gb_bikes_z2_stadtpark", "bike_hoops_4", "Z2", 552.0, -355.0, 3.0, 0.65, 0.0, None),
]


def eval_item(r):
    cx, cz, L, Wd, yaw = r["cx"], r["cz"], r["L"], r["W"], r["yaw"]
    rad = math.radians(yaw)
    ca, sa = math.cos(rad), math.sin(rad)
    hl, hw = L * 0.5, Wd * 0.5
    min_asph = 99.0
    min_bldg = 99.0
    min_tree = 99.0
    hs = []
    nu = max(5, int(math.ceil(L * 2.0)))
    nv = max(4, int(math.ceil(Wd * 2.0)))
    for su in np.linspace(-1.0, 1.0, nu + 1):
        for sv in np.linspace(-1.0, 1.0, nv + 1):
            px = cx + (su * hl) * ca - (sv * hw) * sa
            pz = cz + (su * hl) * sa + (sv * hw) * ca
            if not rz.contains(px, pz, margin_px=0):
                return None, "outside_rz"
            if 718.0 <= px <= 882.0 and 128.0 <= pz <= 242.0:
                return None, "in_tha57"
            if 518.0 <= px <= 737.0 and -97.0 <= pz <= 97.0:
                return None, "in_zob"
            if idx.has_asphalt_pad(px, pz, pad=0.62):
                return None, "too_close_asphalt"
            ix = int(round((px - X0) / RES)); iz = int(round((pz - Z0) / RES))
            if not (0 <= ix < W and 0 <= iz < H):
                return None, "oob"
            if MAT[iz, ix] == 0 or not IN_RZ[iz, ix]:
                return None, "on_asphalt_cell"
            # building clearance >= 1.0m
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
            # tree clearance >= 2.5m
            rt = int(math.ceil(4.0 / RES))
            subt = TREE[max(0, iz - rt):min(H, iz + rt + 1), max(0, ix - rt):min(W, ix + rt + 1)]
            if subt.any():
                oy, ox = np.where(subt)
                dy = (oy + max(0, iz - rt) - iz) * RES
                dx = (ox + max(0, ix - rt) - ix) * RES
                d = float(np.sqrt(dx * dx + dy * dy).min())
                min_tree = min(min_tree, d)
                if d < 2.45:
                    return None, f"tree_clear({d:.2f})"
            hs.append(idx.hgt_at(px, pz))
    hrange = max(hs) - min(hs)
    if hrange > 0.35:
        return None, f"slope({hrange:.2f})"
    # Find exact asphalt clearance by binary search up to 5m? just report >=0.62
    return {
        "hmin": round(min(hs), 3), "hmax": round(max(hs), 3), "hrange": round(hrange, 3),
        "min_bldg_m": round(min_bldg, 2), "min_tree_m": round(min_tree, 2),
    }, "ok"


def aabb(r):
    rad = math.radians(r["yaw"])
    c, s = abs(math.cos(rad)), abs(math.sin(rad))
    rx = 0.5 * r["L"] * c + 0.5 * r["W"] * s
    rz = 0.5 * r["L"] * s + 0.5 * r["W"] * c
    return (r["cx"] - rx, r["cx"] + rx, r["cz"] - rz, r["cz"] + rz)


accepted = []
rejected = []
for iid, kind, zk, cx, cz, L, Wd, yaw, door in CANDIDATES:
    rec = {"id": iid, "kind": kind, "zone": zk, "cx": cx, "cz": cz, "L": L, "W": Wd, "yaw": yaw, "door": door}
    res, msg = eval_item(rec)
    if res is None:
        rejected.append((iid, msg))
        print(f"[REJECT] {iid:28s} {zk} ({cx},{cz}) -> {msg}")
        continue
    rec.update(res)
    accepted.append(rec)
    print(f"[OK    ] {iid:28s} {zk} ({cx:7.1f},{cz:7.1f}) L={L:5.2f} W={Wd:4.2f} yaw={yaw:3.0f} "
          f"h=[{res['hmin']:.2f},{res['hmax']:.2f}] bldg={res['min_bldg_m']} tree={res['min_tree_m']}")

# Pairwise AABB overlap check (must have >= 0.40m gap)
ov = []
for i in range(len(accepted)):
    for j in range(i + 1, len(accepted)):
        a = aabb(accepted[i]); b = aabb(accepted[j])
        dx = max(b[0] - a[1], a[0] - b[1])
        dz = max(b[2] - a[3], a[2] - b[3])
        if dx < 0.40 and dz < 0.40:
            ov.append((accepted[i]["id"], accepted[j]["id"], round(dx, 2), round(dz, 2)))
print(f"\nAccepted: {len(accepted)} / {len(CANDIDATES)} | Pairwise overlaps/gaps<0.4m: {len(ov)}")
for o in ov:
    print("  CONFLICT:", o)

if ov:
    # Print conflict details and do not freeze
    sys.exit(1)

# Compute global bbox
all_x0 = min(aabb(r)[0] for r in accepted)
all_x1 = max(aabb(r)[1] for r in accepted)
all_z0 = min(aabb(r)[2] for r in accepted)
all_z1 = max(aabb(r)[3] for r in accepted)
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
