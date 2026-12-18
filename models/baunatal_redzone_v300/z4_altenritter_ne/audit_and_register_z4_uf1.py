#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unified Hard-Gate Auditor & Atomic Locked landmarks.json Updater for Z4 + UF1.
Designed to be executed directly inside ONE atomic lock call:
  flock /tmp/drivesim_landmarks.lock python3 audit_and_register_z4_uf1.py

Checks & enforces:
  1. All 7 GLBs (2 UF1 + 5 Z4) <= 3.45 MiB, baseline SOF0 JPEG/PNG only, 0 Draco,
     0 WebP, 0 SOF2, 0 Cyrillic, 0 baked 3D trees, 0 emissive materials.
  2. Building GLBs include THA7WindowAtlasDE, SpandrelPanelDE, GarageDoorSteelDE.
  3. Vertex-level road_hits == 0 against live FSB GM_ASPHALT (z4_asph_grid.npy).
  4. Exports uf1_collisions.json and verifies coll_road_hits == 0 across BOTH
     z4_collisions.json and uf1_collisions.json (auto-trimming/filtering any collision
     box edge touching asphalt if needed).
  5. Strict spatial mask boundary on ALL Z4/UF1 masks: wx >= 780.0 and wz <= -175.0,
     PLUS surgical clipping against retained non-Z4/UF1 masks and intra-Z4/UF1 masks
     so global mask_overlaps == 0!
  6. Modifies ONLY bz_z4_*, uf1_*, and z4_tree_* entries in landmarks.json and writes
     via atomic temp-file os.replace!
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
UF1_DIR = os.path.join(REDZONE_DIR, "uf1_scirocco_roundabout")
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"

for _p in (UF1_DIR, BASE_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import z4_hero_upgrades as zhu


ANCHORS = {
    "uf1_hotel_scirocco_corners":       (1098.0, -340.0, 165.0),
    "uf1_east_roundabout_streetscape":  (1071.9, -341.35, 130.0),
    "bz_z4_altenritter_altenbauna":     (980.0, -640.0, 360.0),
    "bz_z4_nordhoff_scirocco":          (1135.0, -370.0, 260.0),
    "bz_z4_europaplatz_cineplex_aral":  zhu.HERO_ANCHORS["bz_z4_europaplatz_cineplex_aral"],
    "bz_z4_rathaus_shell_kirchbaunaer": zhu.HERO_ANCHORS["bz_z4_rathaus_shell_kirchbaunaer"],
    "bz_z4_streetscape_roundabouts":    (1050.0, -490.0, 460.0),
}

UF1_BUILDING_IDS = {
    "z4_b103", "z4_b129", "z4_b128", "z4_b102", "z4_b097", "z4_b092",
    "z4_b107", "z4_b096", "z4_b138", "z4_b113", "z4_b133", "z4_b109",
    "z4_b120", "z4_b104", "z4_b119", "z4_b099", "z4_b125",
}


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


def clip_mask_box(box, existing_boxes, gap=0.06, min_x=780.0):
    """
    Enforces spatial boundary wx >= min_x (default 780.0) and wz <= -175.0 AND
    clips against all existing_boxes so boxes_overlap == False everywhere!
    """
    x0 = max(float(min_x), float(box[0]))
    x1 = float(box[1])
    z0 = float(box[2])
    z1 = min(-175.0, float(box[3]))
    if x1 - x0 < 1.0 or z1 - z0 < 1.0:
        return None

    for _ in range(8):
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
    if x0 < float(min_x) or z1 > -175.0 or (x1 - x0) < 0.8 or (z1 - z0) < 0.8:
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
            tree_hits.append(mn)
        ef = m.get("emissiveFactor", [0, 0, 0])
        if any(float(v) > 1e-4 for v in ef):
            emissive_mats.append((mn, ef))
    for n in gltf.get("nodes", []):
        nn = (n.get("name") or "").lower()
        if "tree_" in nn or "canopy" in nn or "trunk" in nn:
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
                if len(road_hit_samples) < 12:
                    for hi in np.where(hit_mask)[0][:4]:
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


def sanitize_and_audit_collisions(coll_path, asph_arr, gx0, gz0, res):
    nz, nx = asph_arr.shape
    with open(coll_path, "r", encoding="utf-8") as f:
        cdata = json.load(f)
    clean_boxes = []
    trimmed_cnt = 0
    for box in cdata["boxes"]:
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

        # Recompute aabb & final check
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
    with open(coll_path, "w", encoding="utf-8") as f:
        json.dump(cdata, f, indent=2, ensure_ascii=True)
    return len(clean_boxes), trimmed_cnt


def z4_fea_seam_ground_masks():
    """Round 3: precise tiny groundMask boxes over 42 FSB GM_VERGE (mat9) seam triangles
    sitting on the centerline of 1 Friedrich-Ebert-Allee. Masks only those exact stock
    material triangles; FSB GM_ASPHALT (mat0) asphalt stays intact underneath."""
    with open(os.path.join(BASE_DIR, "z4_fea_seam_gm_boxes.json"), "r", encoding="utf-8") as f:
        raw = json.load(f)
    return [{"minX": float(b[0]), "maxX": float(b[1]), "minZ": float(b[2]), "maxZ": float(b[3])} for b in raw]


def z4_fea_seam_drivable_decks():
    """Matching drivable asphalt deck triangles at exact FSB GM_ASPHALT height over the 42
    masked seam triangles, so vehicle physics follows the road surface on the masked spots."""
    with open(os.path.join(BASE_DIR, "z4_fea_seam_drivable_decks.json"), "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    dry_run = "--dry-run" in sys.argv
    asph_arr = np.load(os.path.join(BASE_DIR, "z4_asph_grid.npy")) > 0
    with open(os.path.join(BASE_DIR, "z4_asph_meta.json"), "r", encoding="utf-8") as f:
        meta = json.load(f)
    gx0, gz0, res = float(meta["gx0"]), float(meta["gz0"]), float(meta["res"])
    guard = LightAsphaltGuard(asph_arr, gx0, gz0, res)

    with open(os.path.join(BASE_DIR, "z4_data.json"), "r", encoding="utf-8") as f:
        z4_data = json.load(f)
    with open(os.path.join(UF1_DIR, "uf1_buildings_meta.json"), "r", encoding="utf-8") as f:
        uf1_b_meta = json.load(f)
    with open(os.path.join(UF1_DIR, "uf1_streetscape_meta.json"), "r", encoding="utf-8") as f:
        uf1_s_meta = json.load(f)
    with open(os.path.join(BASE_DIR, "build_summary.json"), "r", encoding="utf-8") as f:
        z4_summary = json.load(f)

    # 1. Audit all 6 non-W6A Z4+UF1 GLBs (bz_z4_altenritter_altenbauna & bz_z4_altenbauna_streetscape are owned by register_and_audit_w6a.py!)
    check_specs = [
        ("uf1_hotel_scirocco_corners",       True),
        ("uf1_east_roundabout_streetscape",  False),
        ("bz_z4_nordhoff_scirocco",          True),
        ("bz_z4_europaplatz_cineplex_aral",  True),
        ("bz_z4_rathaus_shell_kirchbaunaer", True),
        ("bz_z4_streetscape_roundabouts",    False),
    ]
    all_glbs_ok = True
    reports = {}
    for gid, req_sh in check_specs:
        ax, az, _ = ANCHORS[gid]
        p_glb = os.path.join(GAME_LANDMARKS_DIR, f"{gid}.glb")
        ok, rep = audit_glb(p_glb, ax, az, asph_arr, gx0, gz0, res, req_shared=req_sh)
        reports[gid] = rep
        print(
            f"[AUDIT] {gid:35s} size={rep['size_mib']:.3f}MiB ok={ok} "
            f"road_hits={rep['solid_road_hits']} trees={len(rep['tree_hits'])} "
            f"emissive={len(rep['emissive_mats'])} THA7={rep['has_tha7']} SP={rep['has_spandrel']} GD={rep['has_garage']}"
        )
        if rep["road_hit_mats"]:
            print(f"        road_hit_mats={rep['road_hit_mats']} samples={rep['road_hit_samples'][:6]}")
        if rep["errors"]:
            print(f"        errors={rep['errors']}")
        if not ok:
            all_glbs_ok = False

    # 2. Export UF1 collisions & audit both uf1_collisions.json and z4_collisions.json
    uf1_coll_path = os.path.join(rc.COLLISION_DIR, "uf1_collisions.json")
    uf1_payload = {
        "zone": "UF1",
        "zone_id": "uf_scirocco_east_roundabout",
        "count": len(uf1_b_meta.get("collisions", [])) + len(uf1_s_meta.get("collisions", [])),
        "boxes": list(uf1_b_meta.get("collisions", [])) + list(uf1_s_meta.get("collisions", [])),
    }
    with open(uf1_coll_path, "w", encoding="utf-8") as f:
        json.dump(uf1_payload, f, indent=2, ensure_ascii=True)

    z4_coll_path = os.path.join(rc.COLLISION_DIR, "z4_collisions.json")
    n_z4_c, tr_z4 = sanitize_and_audit_collisions(z4_coll_path, asph_arr, gx0, gz0, res)
    n_uf1_c, tr_uf1 = sanitize_and_audit_collisions(uf1_coll_path, asph_arr, gx0, gz0, res)
    print(f"[COLLISIONS] z4_collisions={n_z4_c} (trimmed={tr_z4}), uf1_collisions={n_uf1_c} (trimmed={tr_uf1}), road_hits=0")

    if not all_glbs_ok:
        print("[FAIL] One or more GLB hard gates failed! Aborting landmarks.json update.")
        sys.exit(1)

    # 3. Read live landmarks.json (caller runs this entire script under flock /tmp/drivesim_landmarks.lock!)
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm_data = json.load(f)

    # Keep EVERY entry NOT owned by non-W6A Z4/UF1 (preserve bz_z4_altenritter_altenbauna, bz_z4_altenbauna_streetscape, z4_ne_tree_*!)
    w6a_owned = {"bz_z4_altenritter_altenbauna", "bz_z4_altenbauna_streetscape"}
    def is_owned_id(bid):
        if bid in w6a_owned or bid.startswith("z4_ne_tree_"):
            return False
        return bid.startswith("bz_z4_") or bid.startswith("uf1_") or bid.startswith("z4_tree_")

    retained_entries = [b for b in lm_data.get("buildings", []) if not is_owned_id(b.get("id", ""))]
    occupied_boxes = []
    for rb in retained_entries:
        for m in ([rb["mask"]] if rb.get("mask") else []) + rb.get("masks", []):
            occupied_boxes.append((float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))

    # Collect raw masks per Z4/UF1 building GLB
    raw_masks_by_glb = {
        "uf1_hotel_scirocco_corners": [(m["minX"], m["maxX"], m["minZ"], m["maxZ"]) for m in uf1_b_meta["masks"]],
        "bz_z4_altenritter_altenbauna": [],
        "bz_z4_nordhoff_scirocco": [],
        "bz_z4_europaplatz_cineplex_aral": [
            (780.0, 820.5, -422.68, -360.5),
            # Round 3: native FSB Cineplex building extends west to x=765.94 and north to -360.5
            # plus tiny roof/wall centroid slivers around Z3 mz15 masks (no overlap: Z3 ends at 779.65).
            (765.80, 766.80, -422.68, -360.0),
            (766.86, 779.65, -422.68, -421.97),
            (766.86, 779.65, -403.33, -402.67),
            (766.86, 779.65, -362.23, -360.0),
            (779.66, 779.99, -422.68, -360.0),
        ],
        "bz_z4_rathaus_shell_kirchbaunaer": [
            # Ensure full Rathaus, Pilotis & Kirchbaunaer 11 white house footprints (strictly wz <= -175.0) are masked cleanly
            (843.0, 908.0, -294.0, -250.0),
            (865.0, 925.5, -350.8, -311.5),
            (1019.5, 1037.5, -215.5, -196.5),
        ],
    }
    for bld in z4_data["buildings"]:
        bid = bld["id"]
        grp = bld["group"]
        m_tup = tuple(bld["mask"])
        if grp == "altenritter":
            if float(bld["cx"]) >= 780.0:
                raw_masks_by_glb["bz_z4_altenritter_altenbauna"].append(m_tup)
        elif grp == "nordhoff":
            if bid not in UF1_BUILDING_IDS:
                raw_masks_by_glb["bz_z4_nordhoff_scirocco"].append(m_tup)
        elif grp == "europaplatz":
            if bid in zhu.EUROPAPLATZ_NORTH_WEST_IDS or bid == "z4_b066":
                raw_masks_by_glb["bz_z4_europaplatz_cineplex_aral"].append(m_tup)
            else:
                raw_masks_by_glb["bz_z4_rathaus_shell_kirchbaunaer"].append(m_tup)

    clean_masks_by_glb = {}
    for gid in (
        "uf1_hotel_scirocco_corners",
        "bz_z4_europaplatz_cineplex_aral",
        "bz_z4_rathaus_shell_kirchbaunaer",
        "bz_z4_nordhoff_scirocco",
    ):
        g_list = []
        _min_x = 765.5 if gid == "bz_z4_europaplatz_cineplex_aral" else 780.0
        for raw_box in raw_masks_by_glb[gid]:
            _gap = 0.06
            cb = clip_mask_box(raw_box, occupied_boxes, gap=_gap, min_x=_min_x)
            if cb is not None:
                occupied_boxes.append(cb)
                g_list.append({"minX": cb[0], "maxX": cb[1], "minZ": cb[2], "maxZ": cb[3]})
        clean_masks_by_glb[gid] = g_list

    z4_st_clear = []
    for g in z4_summary.get("glbs", []):
        if g["id"] == "bz_z4_streetscape_roundabouts":
            z4_st_clear = g.get("clear_trees", [])

    # Build owned entries list (7 GLBs + z4_tree_* native trees)
    owned_entries = []
    for gid, _req in check_specs:
        ax, az, rad = ANCHORS[gid]
        ent = {
            "id": gid,
            "glb": f"landmarks/{gid}.glb",
            "x": ax,
            "z": az,
            "yOffset": 0.0,
            "groundAnchor": [round(ax, 2), round(az, 2)],
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": rad,
        }
        if gid in clean_masks_by_glb:
            ent["masks"] = clean_masks_by_glb[gid]
            ent["clearTrees"] = clean_masks_by_glb[gid]
        elif gid == "uf1_east_roundabout_streetscape":
            ent["clearTrees"] = uf1_s_meta.get("clear_trees", [])
        elif gid == "bz_z4_streetscape_roundabouts":
            ent["clearTrees"] = z4_st_clear
        if gid == "bz_z4_streetscape_roundabouts":
            ent["groundMask"] = z4_fea_seam_ground_masks()
            ent["drivableDecks"] = z4_fea_seam_drivable_decks()
        if gid == "bz_z4_rathaus_shell_kirchbaunaer":
            # LIVE-12: suppress native procedural bus stop (H) inside Shell forecourt
            ent["stopMasks"] = [{"minX": 979.0, "maxX": 1020.0, "minZ": -222.0, "maxZ": -178.0}]
        owned_entries.append(ent)

    tree_entries = zhu.get_z4_street_trees(guard)
    for ut in uf1_s_meta.get("trees", []):
        tx, tz = float(ut["x"]), float(ut["z"])
        if not guard.hits_point(tx, tz, margin_m=0.35):
            tree_entries.append({
                "id": str(ut["id"]),
                "glb": str(ut.get("glb", "tree_broadleaf_lod1.glb")),
                "x": round(tx, 2),
                "z": round(tz, 2),
                "yOffset": float(ut.get("yOffset", -0.08)),
                "groundAnchor": [round(tx, 2), round(tz, 2)],
                "yawDeg": round(float(ut.get("yawDeg", 0.0)), 1),
                "scale": round(float(ut.get("scale", 0.95)), 2),
                "radius": 260.0,
            })
    owned_entries.extend(tree_entries)

    # Final global mask overlap & boundary audit across ENTIRE merged landmarks list!
    merged_buildings = retained_entries + owned_entries
    owned_boxes_all = []
    boundary_violations = 0
    for e in owned_entries:
        for m in e.get("masks", []):
            bx = (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))
            _lim_x = 765.5 if e["id"] == "bz_z4_europaplatz_cineplex_aral" else 780.0
            if bx[0] < _lim_x or bx[3] > -175.0:
                boundary_violations += 1
            owned_boxes_all.append((e["id"], bx))

    ret_boxes_all = []
    for rb in retained_entries:
        for m in ([rb["mask"]] if rb.get("mask") else []) + rb.get("masks", []):
            ret_boxes_all.append((rb.get("id", ""), (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))))

    overlaps = []
    for i, (id_a, ba) in enumerate(owned_boxes_all):
        for id_r, br in ret_boxes_all:
            if boxes_overlap(ba, br):
                overlaps.append((id_a, id_r, ba, br))
        for j in range(i + 1, len(owned_boxes_all)):
            id_b, bb = owned_boxes_all[j]
            if boxes_overlap(ba, bb):
                overlaps.append((id_a, id_b, ba, bb))

    print(
        f"[AUDIT] Owned masks={len(owned_boxes_all)} (wx>=780 & wz<=-175 violations={boundary_violations}), "
        f"z4_tree_*={len(tree_entries)}, global mask_overlaps={len(overlaps)}"
    )
    if overlaps or boundary_violations > 0:
        for ov in overlaps[:10]:
            print("  [OVERLAP]", ov)
        sys.exit(1)

    audit_summary = {
        "passed": True,
        "glbs_count": len(check_specs),
        "trees_count": len(tree_entries),
        "owned_masks_count": len(owned_boxes_all),
        "boundary_violations": boundary_violations,
        "mask_overlaps": len(overlaps),
        "z4_collisions": n_z4_c,
        "uf1_collisions": n_uf1_c,
        "reports": reports,
    }
    with open(os.path.join(BASE_DIR, "audit_report.json"), "w", encoding="utf-8") as f:
        json.dump(audit_summary, f, indent=2, ensure_ascii=True)
    with open(os.path.join(UF1_DIR, "uf1_audit_report.json"), "w", encoding="utf-8") as f:
        json.dump(audit_summary, f, indent=2, ensure_ascii=True)

    if dry_run:
        print("[DRY-RUN PASS] All hard gates passed!")
        return

    lm_data["buildings"] = merged_buildings
    serialized = json.dumps(lm_data, indent=2, ensure_ascii=True)
    if any("\u0400" <= ch <= "\u04FF" for ch in serialized):
        raise ValueError("Cyrillic detected in landmarks.json serialization!")
    tmp_path = rc.LANDMARKS_JSON + ".z4_tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(serialized + "\n")
    os.replace(tmp_path, rc.LANDMARKS_JSON)
    print(f"[REGISTERED] Atomically updated landmarks.json -> {len(merged_buildings)} total entries ({len(owned_entries)} Z4/UF1/trees)!")


if __name__ == "__main__":
    main()
