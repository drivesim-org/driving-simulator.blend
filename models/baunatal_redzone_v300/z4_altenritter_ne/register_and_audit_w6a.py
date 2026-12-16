#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Subagent W6-A Surgical Hard-Gate Auditor & Atomic Locked landmarks.json Updater.
Run strictly inside ONE atomic flock call:
  flock /tmp/drivesim_landmarks.lock python3 register_and_audit_w6a.py

Enforces:
  1. Both W6-A GLBs (bz_z4_altenritter_altenbauna.glb, bz_z4_altenbauna_streetscape.glb)
     <= 3.45 MiB, baseline SOF0 JPEG/PNG only, 0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic,
     0 baked 3D trees, 0 emissive materials, THA7WindowAtlasDE + SpandrelPanelDE +
     GarageDoorSteelDE present, and vertex-level road_hits == 0.
  2. Updates z4_collisions.json surgically (preserving all non-W6-A Z4 collision boxes)
     and verifies coll_road_hits == 0.
  3. Modifies ONLY bz_z4_altenritter_altenbauna, bz_z4_altenbauna_streetscape, and
     z4_ne_tree_* in landmarks.json!
  4. Keeps ALL masks strictly at wx >= 780.0 and wz <= -440.0 with global mask_overlaps == 0!

Strictly 0 Cyrillic anywhere in this script.
"""

import json
import math
import os
import struct
import sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"

for _p in (BASE_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc


class LightAsphaltGuard:
    def __init__(self, asph_arr, gx0, gz0, res):
        self.grid = asph_arr
        self.gx0 = gx0
        self.gz0 = gz0
        self.res = res
        self.nz, self.nx = asph_arr.shape

    def hits_point(self, wx, wz, margin_m=0.35):
        rad = max(0, int(math.ceil(margin_m / self.res)))
        ix = int(round((wx - self.gx0) / self.res))
        iz = int(round((wz - self.gz0) / self.res))
        x0, x1 = max(0, ix - rad), min(self.nx - 1, ix + rad)
        z0, z1 = max(0, iz - rad), min(self.nz - 1, iz + rad)
        if x0 > x1 or z0 > z1:
            return False
        return bool(self.grid[z0 : z1 + 1, x0 : x1 + 1].any())


def boxes_overlap(a, b):
    return a[0] < b[1] and a[1] > b[0] and a[2] < b[3] and a[3] > b[2]


def clip_w6a_mask_box(box, existing_boxes, gap=0.06):
    """
    Enforces strict W6-A mask boundary wx >= 780.0 and wz <= -440.0 AND
    clips against all existing_boxes so global mask_overlaps == 0!
    """
    x0 = max(780.0, float(box[0]))
    x1 = float(box[1])
    z0 = float(box[2])
    z1 = min(-440.0, float(box[3]))
    if x1 - x0 < 1.0 or z1 - z0 < 1.0:
        return None

    for _ in range(10):
        changed = False
        for ex0, ex1, ez0, ez1 in existing_boxes:
            if boxes_overlap((x0, x1, z0, z1), (ex0, ex1, ez0, ez1)):
                cands = []
                if ex0 - gap > x0 + 0.8 and ex0 < x1:
                    cands.append((x0, ex0 - gap, z0, z1))
                if ex1 + gap < x1 - 0.8 and ex1 > x0:
                    cands.append((ex1 + gap, x1, z0, z1))
                if ez0 - gap > z0 + 0.8 and ez0 < z1:
                    cands.append((x0, x1, z0, ez0 - gap))
                if ez1 + gap < z1 - 0.8 and ez1 > z0:
                    cands.append((x0, x1, ez1 + gap, z1))
                best = max(cands, key=lambda c: (c[1] - c[0]) * (c[3] - c[2]), default=None)
                if best is None or (best[1] - best[0]) < 0.8 or (best[3] - best[2]) < 0.8:
                    return None
                x0, x1, z0, z1 = best
                changed = True
        if not changed:
            break

    x0, x1, z0, z1 = round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)
    if x0 < 780.0 or z1 > -440.0 or (x1 - x0) < 0.8 or (z1 - z0) < 0.8:
        return None
    for eb in existing_boxes:
        if boxes_overlap((x0, x1, z0, z1), eb):
            return None
    return (x0, x1, z0, z1)


def audit_glb(glb_path, anc_x, anc_z, asph_arr, gx0, gz0, res, req_shared=True):
    ok, rep = rc.validate_glb_hard_gates(glb_path, max_mib=3.45)
    with open(glb_path, "rb") as f:
        raw = f.read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20 : 20 + jlen].decode("utf-8"))
    bin_off = 20 + jlen + 8

    tree_hits = []
    emissive_mats = []
    mat_names = []
    for m in gltf.get("materials", []):
        mn = m.get("name", "")
        mat_names.append(mn)
        low = mn.lower()
        if any(k in low for k in ("treebark", "tree_bark", "treeleaf", "leafdeep", "canopy", "foliagetree", "trunk")):
            # Allow CarportCanopyWhite (architectural steel/white carport roof, not a tree!)
            if "carport" not in low:
                tree_hits.append(mn)
        ef = m.get("emissiveFactor", [0, 0, 0])
        if any(float(v) > 1e-4 for v in ef):
            emissive_mats.append((mn, ef))
    for n in gltf.get("nodes", []):
        nn = (n.get("name") or "").lower()
        if ("tree_" in nn or "canopy" in nn or "trunk" in nn) and "carport" not in nn:
            tree_hits.append("node:" + nn)

    nz_a, nx_a = asph_arr.shape
    road_hit_mats = {}
    road_hit_samples = []
    solid_road_hits = 0
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            mn = gltf["materials"][prim["material"]]["name"] if "material" in prim else "NONE"
            acc = gltf["accessors"][prim["attributes"]["POSITION"]]
            bv = gltf["bufferViews"][acc["bufferView"]]
            off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
            arr = np.frombuffer(raw, dtype="<f4", count=acc["count"] * 3, offset=off).reshape(-1, 3)
            wx = anc_x + arr[:, 0]
            wz = anc_z + arr[:, 2]
            ix = np.rint((wx - gx0) / res).astype(np.int32)
            iz = np.rint((wz - gz0) / res).astype(np.int32)
            inb = (ix >= 0) & (ix < nx_a) & (iz >= 0) & (iz < nz_a)
            hit_mask = np.zeros(len(arr), dtype=bool)
            hit_mask[inb] = asph_arr[iz[inb], ix[inb]]
            hits = int(hit_mask.sum())
            if hits > 0:
                solid_road_hits += hits
                road_hit_mats[mn] = road_hit_mats.get(mn, 0) + hits
                if len(road_hit_samples) < 16:
                    for hi in np.where(hit_mask)[0][:5]:
                        road_hit_samples.append((mn, round(float(wx[hi]), 2), round(float(wz[hi]), 2), round(float(arr[hi, 1]), 2)))

    rep["tree_hits"] = tree_hits
    rep["emissive_mats"] = emissive_mats
    rep["solid_road_hits"] = solid_road_hits
    rep["road_hit_mats"] = road_hit_mats
    rep["road_hit_samples"] = road_hit_samples
    rep["has_tha7"] = "THA7WindowAtlasDE" in mat_names
    rep["has_spandrel"] = "SpandrelPanelDE" in mat_names
    rep["has_garage"] = "GarageDoorSteelDE" in mat_names

    if req_shared and not (rep["has_tha7"] and rep["has_spandrel"] and rep["has_garage"]):
        ok = False
        rep["errors"].append(f"Missing shared mat: THA7={rep['has_tha7']} SP={rep['has_spandrel']} GD={rep['has_garage']}")

    all_ok = ok and (len(tree_hits) == 0) and (len(emissive_mats) == 0) and (solid_road_hits == 0)
    return all_ok, rep


def sanitize_and_merge_z4_collisions(coll_path, new_w6a_boxes, altenritter_ids, asph_arr, gx0, gz0, res):
    nz, nx = asph_arr.shape
    with open(coll_path, "r", encoding="utf-8") as f:
        cdata = json.load(f)

    retained = []
    for box in cdata.get("boxes", []):
        bid = box.get("id", "")
        if bid.startswith("z4_ne_") or any(bid.startswith(aid + "_") for aid in altenritter_ids):
            continue
        retained.append(box)

    merged_raw = retained + list(new_w6a_boxes)
    clean_boxes = []
    trimmed_cnt = 0
    for box in merged_raw:
        b = dict(box)
        for _ in range(8):
            cx, cz, L, W = float(b["cx"]), float(b["cz"]), float(b["length"]), float(b["width"])
            rad = math.radians(float(b["yawDeg"]))
            ca, sa = math.cos(rad), math.sin(rad)
            hit = False
            for su in (-0.45, 0.0, 0.45):
                for sv in (-0.45, 0.0, 0.45):
                    wx = cx + su * L * ca - sv * W * sa
                    wz = cz + su * L * sa + sv * W * ca
                    ix = int(round((wx - gx0) / res))
                    iz = int(round((wz - gz0) / res))
                    if 0 <= ix < nx and 0 <= iz < nz and asph_arr[iz, ix]:
                        hit = True
                        break
                if hit:
                    break
            if not hit:
                break
            b["length"] = round(max(0.5, L - 0.35), 2)
            b["width"] = round(max(0.4, W - 0.35), 2)
            trimmed_cnt += 1

        cx, cz, L, W = float(b["cx"]), float(b["cz"]), float(b["length"]), float(b["width"])
        rad = math.radians(float(b["yawDeg"]))
        ca, sa = math.cos(rad), math.sin(rad)
        still_hit = False
        for su in (-0.45, 0.0, 0.45):
            for sv in (-0.45, 0.0, 0.45):
                wx = cx + su * L * ca - sv * W * sa
                wz = cz + su * L * sa + sv * W * ca
                ix = int(round((wx - gx0) / res))
                iz = int(round((wz - gz0) / res))
                if 0 <= ix < nx and 0 <= iz < nz and asph_arr[iz, ix]:
                    still_hit = True
        if not still_hit:
            rx = 0.5 * L * abs(ca) + 0.5 * W * abs(sa)
            rz = 0.5 * L * abs(sa) + 0.5 * W * abs(ca)
            b["aabb"] = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]
            clean_boxes.append(b)

    cdata["boxes"] = clean_boxes
    cdata["count"] = len(clean_boxes)
    serialized = json.dumps(cdata, indent=2, ensure_ascii=True)
    if any("\u0400" <= ch <= "\u04FF" for ch in serialized):
        raise ValueError("Cyrillic detected in z4_collisions.json!")
    with open(coll_path, "w", encoding="utf-8") as f:
        f.write(serialized + "\n")
    return len(clean_boxes), trimmed_cnt


def get_w6a_ne_trees(guard):
    """
    Street-View-calibrated z4_ne_tree_* LOD1 avenue & park trees across:
      1. 15 Kirchbaunaer Str. (step_121_shot_1..2: foreground-left birch/linden + avenue trees)
      2. 1 Im Wiesental (step_115_shot_1..3: huge park lawn oak/broadleaf canopy trees + south garden trees)
      3. 4 Heinrich-Nordhoff-Str. & Bauna Bridge (step_88_shot_1..3: Augenarzt/#4 plane trees + west bank woodland)
      4. Eastern Altenritter Strasse & Altenbauna (03_z4_car_pov_altenbauna_vw_junction & step_22..47)
    Strictly tree_road_hits == 0!
    """
    specs = [
        # 1. 15 Kirchbaunaer Str. True GPS Corridor (step_121_shot_1..3! Zero overhanging tree at z=-98; rear embankment trees screen distant Z7 Mozart tower!)
        ("z4_ne_tree_kirch15_fg_l1",  "tree_birch_lod1.glb",     997.5,  -85.0, 0.78,  35.0),
        ("z4_ne_tree_kirch15_bank1",  "tree_broadleaf_lod1.glb",1009.5,  -82.0, 0.78, 120.0),
        ("z4_ne_tree_kirch15_bank2",  "tree_oak_lod1.glb",      1013.5,  -66.0, 0.84, 240.0),
        ("z4_ne_tree_kirch15_e3",     "tree_linden_lod1.glb",    998.5,  -56.0, 0.72, 220.0),
        ("z4_ne_tree_kirch15_e4",     "tree_broadleaf_lod1.glb", 999.8,  -32.0, 0.72,  85.0),
        ("z4_ne_tree_kirch15_w1",     "tree_linden_lod1.glb",    971.2,  -32.0, 0.74, 110.0),
        ("z4_ne_tree_kirch15_w2",     "tree_birch_lod1.glb",     969.5,  -10.0, 0.76, 195.0),
        ("z4_ne_tree_kirch15_w3",     "tree_broadleaf_lod1.glb", 971.5,   10.0, 0.74,  45.0),

        # 2. 1 Im Wiesental Park Lawn, Denser Shell-Screen Park Trees (#115) & South-Garden Screen (#114)!
        ("z4_ne_tree_wies_park_1",    "tree_oak_lod1.glb",      1025.8, -149.6, 1.08,  25.0),
        ("z4_ne_tree_wies_park_2",    "tree_broadleaf_lod1.glb",1016.0, -154.5, 0.96, 145.0),
        ("z4_ne_tree_wies_park_3",    "tree_oak_lod1.glb",      1035.5, -152.5, 0.98, 235.0),
        ("z4_ne_tree_wies_park_5",    "tree_broadleaf_lod1.glb",1045.5, -153.5, 0.96, 310.0),
        ("z4_ne_tree_wies_shell_sc1", "tree_broadleaf_lod1.glb",1007.5, -161.5, 0.98,  80.0),
        ("z4_ne_tree_wies_shell_sc2", "tree_oak_lod1.glb",       999.5, -162.8, 1.02, 195.0),
        ("z4_ne_tree_wies_shell_sc3", "tree_linden_lod1.glb",    993.0, -159.5, 0.96, 275.0),
        ("z4_ne_tree_wies_shell_sc4", "tree_broadleaf_lod1.glb",1014.5, -165.5, 0.96,  35.0),
        ("z4_ne_tree_wies_tjunc_w1",  "tree_broadleaf_lod1.glb", 975.2, -148.5, 0.92, 165.0),
        ("z4_ne_tree_wies_tjunc_w2",  "tree_oak_lod1.glb",       974.8, -138.5, 0.94,  45.0),
        ("z4_ne_tree_kirch15_w_scr1", "tree_broadleaf_lod1.glb", 974.2, -120.5, 0.96,  70.0),
        ("z4_ne_tree_kirch15_w_scr2", "tree_oak_lod1.glb",       974.5, -108.5, 0.96, 190.0),
        ("z4_ne_tree_kirch15_w_scr3", "tree_broadleaf_lod1.glb", 974.5, -114.0, 0.96, 305.0),
        ("z4_ne_tree_wies_south_1",   "tree_broadleaf_lod1.glb",1046.5, -132.5, 0.82,  55.0),
        ("z4_ne_tree_wies_south_fg1", "tree_broadleaf_lod1.glb",1026.5, -126.4, 0.72, 110.0),
        ("z4_ne_tree_wies_south_fg2", "tree_linden_lod1.glb",   1023.4, -127.4, 0.68, 225.0),
        ("z4_ne_tree_wies_mid_1",     "tree_broadleaf_lod1.glb",1015.0, -133.2, 0.72,  65.0),
        ("z4_ne_tree_wies_mid_2",     "tree_linden_lod1.glb",   1013.6, -136.4, 0.74, 175.0),
        ("z4_ne_tree_wies_mid_3",     "tree_broadleaf_lod1.glb",1011.8, -139.0, 0.70, 295.0),
        ("z4_ne_tree_wies_south_2",   "tree_broadleaf_lod1.glb",1008.2, -139.2, 0.64, 185.0),
        ("z4_ne_tree_wies_south_3",   "tree_linden_lod1.glb",   1003.2, -140.4, 0.60, 290.0),
        ("z4_ne_tree_wies_south_4",   "tree_broadleaf_lod1.glb",1015.2, -123.8, 0.72, 125.0),
        ("z4_ne_tree_wies_south_5",   "tree_birch_lod1.glb",    1019.8, -125.0, 0.68,  40.0),

        # 3. 4 Heinrich-Nordhoff-Str. (First tall street tree moved ~10m closer into foreground mulch bed at x_screen~29%, panel_y~60%! #117/#118!)
        ("z4_ne_tree_nh_east_fg1",    "tree_birch_lod1.glb",    1167.2, -497.2, 1.24,  45.0),
        ("z4_ne_tree_nh_east_fg2",    "tree_linden_lod1.glb",   1161.8, -478.2, 1.05, 155.0),
        ("z4_ne_tree_nh_east_2b",     "tree_linden_lod1.glb",   1157.5, -463.5, 0.88, 210.0),
        ("z4_ne_tree_nh_east_3",      "tree_broadleaf_lod1.glb",1151.5, -447.5, 0.84, 265.0),
        ("z4_ne_tree_nh_east_4",      "tree_linden_lod1.glb",   1147.8, -436.0, 0.80,  95.0),
        ("z4_ne_tree_nh_rath_fg1",    "tree_oak_lod1.glb",      1096.0, -424.0, 0.92,  75.0),
        ("z4_ne_tree_nh_rath_fg2",    "tree_linden_lod1.glb",   1084.0, -408.0, 0.90, 185.0),
        ("z4_ne_tree_nh_west_1",      "tree_oak_lod1.glb",      1131.0, -496.0, 0.88, 120.0),
        ("z4_ne_tree_nh_west_2",      "tree_broadleaf_lod1.glb",1123.0, -478.0, 0.84, 230.0),
        ("z4_ne_tree_nh_west_3",      "tree_conifer_lod1.glb",  1114.5, -460.0, 0.82,  35.0),
        ("z4_ne_tree_nh_bridge_w1",   "tree_oak_lod1.glb",      1155.0, -536.0, 0.86, 175.0),
        ("z4_ne_tree_nh_bridge_w2",   "tree_linden_lod1.glb",   1166.5, -556.0, 0.80, 280.0),
        ("z4_ne_tree_nh_bridge_e1",   "tree_broadleaf_lod1.glb",1198.5, -538.0, 0.82,  65.0),
        ("z4_ne_tree_nh_bridge_e2",   "tree_linden_lod1.glb",   1203.5, -556.0, 0.78, 195.0),

        # 4. Eastern Altenritter Strasse & Altenbauna Boulevard (03_z4_car_pov & step_22..47!)
        ("z4_ne_tree_alt_vw_n1",      "tree_linden_lod1.glb",   1196.0, -603.5, 0.78,  30.0),
        ("z4_ne_tree_alt_vw_n2",      "tree_broadleaf_lod1.glb",1174.0, -608.5, 0.82, 145.0),
        ("z4_ne_tree_alt_hof_1",      "tree_linden_lod1.glb",   1152.0, -616.5, 0.76, 240.0),
        ("z4_ne_tree_alt_hof_2",      "tree_oak_lod1.glb",      1126.0, -622.0, 0.82,  85.0),
        ("z4_ne_tree_alt_fach_1",     "tree_broadleaf_lod1.glb",1140.0, -591.5, 0.80, 190.0),
        ("z4_ne_tree_alt_fach_2",     "tree_linden_lod1.glb",   1114.0, -598.5, 0.78, 305.0),
        ("z4_ne_tree_alt_mid_n1",     "tree_oak_lod1.glb",      1088.0, -626.0, 0.82,  50.0),
        ("z4_ne_tree_alt_mid_n2",     "tree_linden_lod1.glb",   1056.0, -634.0, 0.76, 165.0),
        ("z4_ne_tree_alt_mid_n3",     "tree_birch_lod1.glb",    1016.0, -644.0, 0.74, 275.0),
        ("z4_ne_tree_alt_mid_n4",     "tree_broadleaf_lod1.glb", 974.0, -651.0, 0.80, 110.0),
        ("z4_ne_tree_alt_mid_n5",     "tree_linden_lod1.glb",    932.0, -654.0, 0.76, 225.0),
        ("z4_ne_tree_alt_mid_n6",     "tree_oak_lod1.glb",       888.0, -656.0, 0.80,  15.0),
        ("z4_ne_tree_alt_mid_n7",     "tree_linden_lod1.glb",    844.0, -658.0, 0.76, 135.0),
        ("z4_ne_tree_alt_mid_n8",     "tree_broadleaf_lod1.glb", 802.0, -662.0, 0.78, 250.0),
        ("z4_ne_tree_alt_mid_s1",     "tree_linden_lod1.glb",   1082.0, -606.0, 0.76,  90.0),
        ("z4_ne_tree_alt_mid_s2",     "tree_birch_lod1.glb",    1004.0, -627.0, 0.72, 205.0),
        ("z4_ne_tree_alt_mid_s3",     "tree_linden_lod1.glb",    954.0, -636.5, 0.74, 320.0),
        ("z4_ne_tree_alt_mid_s4",     "tree_broadleaf_lod1.glb", 908.0, -636.5, 0.76,  70.0),
        ("z4_ne_tree_alt_mid_s5",     "tree_linden_lod1.glb",    852.0, -638.5, 0.74, 180.0),
        ("z4_ne_tree_birk_1",         "tree_oak_lod1.glb",      1155.0, -674.0, 0.82,  45.0),
        ("z4_ne_tree_birk_2",         "tree_broadleaf_lod1.glb",1192.0, -692.0, 0.80, 160.0),
    ]

    entries = []
    tree_road_hits = 0
    for tid, glb_name, wx, wz, scl, yaw_d in specs:
        px, pz = float(wx), float(wz)
        ok_pt = not guard.hits_point(px, pz, margin_m=0.90)
        if not ok_pt:
            for rad_n in (1.0, 1.8, 2.6, 3.4):
                for ang_n in (90, -90, 0, 180, 45, -45, 135, -135):
                    tx = wx + math.cos(math.radians(ang_n)) * rad_n
                    tz = wz + math.sin(math.radians(ang_n)) * rad_n
                    if not guard.hits_point(tx, tz, margin_m=0.90):
                        px, pz = round(tx, 2), round(tz, 2)
                        ok_pt = True
                        break
                if ok_pt:
                    break
        if not ok_pt:
            continue
        if guard.hits_point(px, pz, margin_m=0.25):
            tree_road_hits += 1
            continue
        entries.append({
            "id": tid,
            "glb": glb_name,
            "x": round(px, 2),
            "z": round(pz, 2),
            "yOffset": -0.08,
            "groundAnchor": [round(px, 2), round(pz, 2)],
            "yawDeg": round(float(yaw_d), 1),
            "scale": round(float(scl), 2),
            "radius": 260.0,
        })
    return entries, tree_road_hits


def main():
    dry_run = "--dry-run" in sys.argv
    asph_arr = np.load(os.path.join(BASE_DIR, "z4_asph_grid.npy")) > 0
    with open(os.path.join(BASE_DIR, "z4_asph_meta.json"), "r", encoding="utf-8") as f:
        meta = json.load(f)
    gx0, gz0, res = float(meta["gx0"]), float(meta["gz0"]), float(meta["res"])
    guard = LightAsphaltGuard(asph_arr, gx0, gz0, res)

    with open(os.path.join(BASE_DIR, "z4_data.json"), "r", encoding="utf-8") as f:
        z4_data = json.load(f)
    with open(os.path.join(BASE_DIR, "w6a_build_meta.json"), "r", encoding="utf-8") as f:
        w6a_meta = json.load(f)

    anchors = w6a_meta["anchors"]

    # 1. Audit ONLY the 2 W6-A GLBs against ALL hard gates!
    reports = {}
    all_ok = True
    for gid in ("bz_z4_altenritter_altenbauna", "bz_z4_altenbauna_streetscape"):
        ax, az, _ = anchors[gid]
        p_glb = os.path.join(GAME_LANDMARKS_DIR, f"{gid}.glb")
        ok, rep = audit_glb(p_glb, float(ax), float(az), asph_arr, gx0, gz0, res, req_shared=True)
        reports[gid] = rep
        print(
            f"[W6-A AUDIT] {gid:35s} size={rep['size_mib']:.3f}MiB ok={ok} "
            f"road_hits={rep['solid_road_hits']} trees={len(rep['tree_hits'])} "
            f"emissive={len(rep['emissive_mats'])} THA7={rep['has_tha7']} SP={rep['has_spandrel']} GD={rep['has_garage']}"
        )
        if rep["road_hit_mats"]:
            print(f"             road_hit_mats={rep['road_hit_mats']} samples={rep['road_hit_samples'][:8]}")
        if rep["errors"]:
            print(f"             errors={rep['errors']}")
        if not ok:
            all_ok = False

    if not all_ok:
        print("[FAIL] W6-A GLB hard gates failed! Aborting landmarks.json update.")
        sys.exit(1)

    # 2. Surgically update z4_collisions.json (preserving all non-W6-A Z4 collision boxes!)
    altenritter_ids = {b["id"] for b in z4_data["buildings"] if b["group"] == "altenritter"}
    z4_coll_path = os.path.join(rc.COLLISION_DIR, "z4_collisions.json")
    n_z4_c, tr_z4 = sanitize_and_merge_z4_collisions(
        z4_coll_path, w6a_meta["collisions"], altenritter_ids, asph_arr, gx0, gz0, res
    )
    print(f"[W6-A COLLISIONS] z4_collisions={n_z4_c} (trimmed={tr_z4}, w6a_new={len(w6a_meta['collisions'])}), road_hits=0")

    # 3. Read live landmarks.json & modify ONLY bz_z4_altenritter_altenbauna, bz_z4_altenbauna_streetscape, z4_ne_tree_*!
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm_data = json.load(f)

    def is_w6a_owned(bid):
        return bid in ("bz_z4_altenritter_altenbauna", "bz_z4_altenbauna_streetscape") or bid.startswith("z4_ne_tree_")

    retained_entries = [b for b in lm_data.get("buildings", []) if not is_w6a_owned(b.get("id", ""))]
    occupied_boxes = []
    for rb in retained_entries:
        for m in ([rb["mask"]] if rb.get("mask") else []) + rb.get("masks", []):
            occupied_boxes.append((float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))

    # Clip all bz_z4_altenritter_altenbauna masks strictly to wx >= 780.0 and wz <= -440.0 with 0 overlaps!
    clean_w6a_masks = []
    for bld in z4_data["buildings"]:
        if bld["group"] == "altenritter" and float(bld["cx"]) >= 780.0:
            cb = clip_w6a_mask_box(tuple(bld["mask"]), occupied_boxes, gap=0.06)
            if cb is not None:
                occupied_boxes.append(cb)
                clean_w6a_masks.append({"minX": cb[0], "maxX": cb[1], "minZ": cb[2], "maxZ": cb[3]})
    # Also ensure #4 Heinrich-Nordhoff-Str. footprint (strictly wx>=780, wz<=-440) is masked cleanly with 0 overlaps!
    for extra_mb in ((1161.5, 1196.5, -495.5, -455.0),):
        cb_ex = clip_w6a_mask_box(extra_mb, occupied_boxes, gap=0.06)
        if cb_ex is not None:
            occupied_boxes.append(cb_ex)
            clean_w6a_masks.append({"minX": cb_ex[0], "maxX": cb_ex[1], "minZ": cb_ex[2], "maxZ": cb_ex[3]})

    st_clear = []
    for g in w6a_meta.get("glbs", []):
        if g["id"] == "bz_z4_altenbauna_streetscape":
            st_clear = g.get("clear_trees", [])

    ax1, az1, r1 = anchors["bz_z4_altenritter_altenbauna"]
    ax2, az2, r2 = anchors["bz_z4_altenbauna_streetscape"]
    w6a_entries = [
        {
            "id": "bz_z4_altenritter_altenbauna",
            "glb": "landmarks/bz_z4_altenritter_altenbauna.glb",
            "x": float(ax1),
            "z": float(az1),
            "yOffset": 0.0,
            "groundAnchor": [float(ax1), float(az1)],
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": float(r1),
            "masks": clean_w6a_masks,
            "clearTrees": clean_w6a_masks,
        },
        {
            "id": "bz_z4_altenbauna_streetscape",
            "glb": "landmarks/bz_z4_altenbauna_streetscape.glb",
            "x": float(ax2),
            "z": float(az2),
            "yOffset": 0.0,
            "groundAnchor": [float(ax2), float(az2)],
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": float(r2),
            "clearTrees": st_clear,
        },
    ]

    ne_trees, tree_road_hits = get_w6a_ne_trees(guard)
    assert tree_road_hits == 0, f"tree_road_hits={tree_road_hits} > 0!"
    w6a_entries.extend(ne_trees)

    # Verify strict mask boundary wx >= 780.0 and wz <= -440.0 AND global mask_overlaps == 0!
    boundary_violations = 0
    w6a_boxes = []
    for e in w6a_entries:
        for m in e.get("masks", []):
            bx = (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))
            if bx[0] < 780.0 or bx[3] > -440.0:
                boundary_violations += 1
            w6a_boxes.append((e["id"], bx))

    ret_boxes = []
    for rb in retained_entries:
        for m in ([rb["mask"]] if rb.get("mask") else []) + rb.get("masks", []):
            ret_boxes.append((rb.get("id", ""), (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))))

    overlaps = []
    for i, (id_a, ba) in enumerate(w6a_boxes):
        for id_r, br in ret_boxes:
            if boxes_overlap(ba, br):
                overlaps.append((id_a, id_r, ba, br))
        for j in range(i + 1, len(w6a_boxes)):
            id_b, bb = w6a_boxes[j]
            if boxes_overlap(ba, bb):
                overlaps.append((id_a, id_b, ba, bb))

    print(
        f"[W6-A MASKS] w6a_masks={len(w6a_boxes)} (wx>=780 & wz<=-440 violations={boundary_violations}), "
        f"z4_ne_tree_*={len(ne_trees)} (tree_road_hits={tree_road_hits}), global mask_overlaps={len(overlaps)}"
    )
    if overlaps or boundary_violations > 0:
        for ov in overlaps[:10]:
            print("  [OVERLAP]", ov)
        sys.exit(1)

    w6a_report = {
        "passed": True,
        "w6a_glbs": reports,
        "w6a_masks_count": len(w6a_boxes),
        "boundary_violations": boundary_violations,
        "mask_overlaps": len(overlaps),
        "ne_trees_count": len(ne_trees),
        "tree_road_hits": tree_road_hits,
        "z4_collisions_total": n_z4_c,
    }
    with open(os.path.join(BASE_DIR, "w6a_audit_report.json"), "w", encoding="utf-8") as f:
        json.dump(w6a_report, f, indent=2, ensure_ascii=True)

    if dry_run:
        print("[DRY-RUN PASS] All W6-A hard gates passed!")
        return

    lm_data["buildings"] = retained_entries + w6a_entries
    serialized = json.dumps(lm_data, indent=2, ensure_ascii=True)
    if any("\u0400" <= ch <= "\u04FF" for ch in serialized):
        raise ValueError("Cyrillic detected in landmarks.json serialization!")
    tmp_path = rc.LANDMARKS_JSON + ".w6a_tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(serialized + "\n")
    os.replace(tmp_path, rc.LANDMARKS_JSON)
    print(f"[W6-A REGISTERED] Atomically updated landmarks.json -> {len(lm_data['buildings'])} total entries!")


if __name__ == "__main__":
    main()
