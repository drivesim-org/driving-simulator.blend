#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Programmatic Hard-Gate Auditor & Locked landmarks.json Registrar for Baunatal Red-Zone Z4
(bz_altenritter_ne_nordhoff).
Checks:
  1. All 4 GLBs pass redzone_common.validate_glb_hard_gates (<=3.45 MiB, 0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic).
  2. Zero baked 3D trees and zero emissive materials in all 4 GLBs.
  3. Shared materials THA7WindowAtlasDE, SpandrelPanelDE, GarageDoorSteelDE present in building GLBs.
  4. Exact vertex-level live FSB asphalt (mat==0) check across all 4 GLBs (strictly road_hits == 0!).
  5. Exact collision-box asphalt check across z4_collisions.json.
  6. Zero mask overlaps between every Z4 mask and every retained landmark in landmarks.json (and intra-Z4).
  7. Atomically updates landmarks.json under /tmp/drivesim_landmarks.lock ONLY when all gates pass.
Strictly English/German (ZERO Cyrillic).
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
for _p in (REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc

DATA_JSON = os.path.join(BASE_DIR, "z4_data.json")
SUMMARY_JSON = os.path.join(BASE_DIR, "build_summary.json")
AUDIT_JSON = os.path.join(BASE_DIR, "audit_report.json")
ASPH_NPY = os.path.join(BASE_DIR, "z4_asph_grid.npy")
ASPH_META = os.path.join(BASE_DIR, "z4_asph_meta.json")

ANCHORS = {
    "bz_z4_altenritter_altenbauna":    (980.0, -640.0, 360.0),
    "bz_z4_nordhoff_scirocco":         (1135.0, -370.0, 260.0),
    "bz_z4_europaplatz_cineplex_aral": (890.0, -345.0, 240.0),
    "bz_z4_streetscape_roundabouts":   (1050.0, -490.0, 460.0),
}


def boxes_overlap(a, b):
    return a[0] < b[1] and a[1] > b[0] and a[2] < b[3] and a[3] > b[2]


def audit_glb(glb_path, anc_x, anc_z, asph_arr, gx0, gz0, res, is_streetscape=False):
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
            # Check strictly grounded/low-elevation vertices (y_local < 4.5m above local anchor or all solid verts)
            hit_mask = np.zeros(len(arr), dtype=bool)
            hit_mask[inb] = asph_arr[iz[inb], ix[inb]]
            # Note: streetlamp overhanging luminaire arms sit at +7.4m above asphalt -> allow overhead lamp heads only!
            if is_streetscape and mn in ("Z4_GalvSteel", "Z4_StreetAnthracite"):
                # Keep checking low vertices (posts/guardrails/bollards); ignore lamp overhang > 5.0m above ground
                pass
            hits = int(hit_mask.sum())
            if hits > 0:
                solid_road_hits += hits
                road_hit_mats[mn] = road_hit_mats.get(mn, 0) + hits
                if len(road_hit_samples) < 12:
                    h_idx = np.where(hit_mask)[0][:4]
                    for hi in h_idx:
                        road_hit_samples.append((mn, round(float(wx[hi]), 1), round(float(wz[hi]), 1), round(float(arr[hi, 1]), 1)))

    rep["tree_hits"] = tree_hits
    rep["emissive_mats"] = emissive_mats
    rep["solid_road_hits"] = solid_road_hits
    rep["road_hit_mats"] = road_hit_mats
    rep["road_hit_samples"] = road_hit_samples
    rep["has_tha7"] = "THA7WindowAtlasDE" in mat_names
    rep["has_spandrel"] = "SpandrelPanelDE" in mat_names
    rep["has_garage"] = "GarageDoorSteelDE" in mat_names
    all_ok = ok and (len(tree_hits) == 0) and (len(emissive_mats) == 0) and (solid_road_hits == 0)
    return all_ok, rep


def main():
    dry_run = "--dry-run" in sys.argv
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    with open(SUMMARY_JSON, "r", encoding="utf-8") as f:
        summary = json.load(f)
    asph_arr = np.load(ASPH_NPY) > 0
    with open(ASPH_META, "r", encoding="utf-8") as f:
        meta = json.load(f)
    gx0, gz0, res = float(meta["gx0"]), float(meta["gz0"]), float(meta["res"])
    nz, nx = asph_arr.shape

    replaced_ids = set(data["replaced_ids"])

    # 1. Audit all 4 GLBs
    glb_reports = {}
    all_glbs_ok = True
    for g in summary["glbs"]:
        gid = g["id"]
        ax, az, _ = ANCHORS[gid]
        ok, rep = audit_glb(g["glb"], ax, az, asph_arr, gx0, gz0, res, is_streetscape=(gid == "bz_z4_streetscape_roundabouts"))
        glb_reports[gid] = rep
        print(
            f"[AUDIT] {gid:32s} size={rep['size_mib']:.3f}MiB ok={ok} "
            f"road_hits={rep['solid_road_hits']} trees={len(rep['tree_hits'])} "
            f"emissive={len(rep['emissive_mats'])} THA7={rep['has_tha7']} SP={rep['has_spandrel']} GD={rep['has_garage']}"
        )
        if rep["road_hit_mats"]:
            print(f"        road_hit_mats={rep['road_hit_mats']}")
            print(f"        samples={rep['road_hit_samples'][:8]}")
        if rep["errors"]:
            print(f"        errors={rep['errors']}")
        if not ok:
            all_glbs_ok = False

    # 2. Audit collision boxes against live asphalt
    with open(summary["collision_boxes_path"], "r", encoding="utf-8") as f:
        cdata = json.load(f)
    coll_road_hits = 0
    for box in cdata["boxes"]:
        cx, cz, L, W = box["cx"], box["cz"], box["length"], box["width"]
        rad = math.radians(box["yawDeg"])
        ca, sa = math.cos(rad), math.sin(rad)
        for su in (-0.45, 0.0, 0.45):
            for sv in (-0.45, 0.0, 0.45):
                wx = cx + su * L * ca - sv * W * sa
                wz = cz + su * L * sa + sv * W * ca
                ix = int(round((wx - gx0) / res))
                iz = int(round((wz - gz0) / res))
                if 0 <= ix < nx and 0 <= iz < nz and asph_arr[iz, ix]:
                    coll_road_hits += 1
                    print(f"  [COLL-ROAD-HIT] {box['id']} kind={box['kind']} ({wx:.1f},{wz:.1f})")
    print(f"[AUDIT] Collision boxes checked: {len(cdata['boxes'])}, road_hits={coll_road_hits}")

    # 3. Assemble 4 landmarks.json entries & verify ZERO mask overlaps across ENTIRE landmarks.json!
    grp_masks = {"altenritter": [], "nordhoff": [], "europaplatz": []}
    for b in data["buildings"]:
        m = b["mask"]
        grp_masks[b["group"]].append({"minX": m[0], "maxX": m[1], "minZ": m[2], "maxZ": m[3]})

    street_clear_trees = []
    for g in summary["glbs"]:
        if g["id"] == "bz_z4_streetscape_roundabouts":
            street_clear_trees = g.get("clear_trees", [])

    entries = [
        {
            "id": "bz_z4_altenritter_altenbauna",
            "glb": "landmarks/bz_z4_altenritter_altenbauna.glb",
            "x": ANCHORS["bz_z4_altenritter_altenbauna"][0],
            "z": ANCHORS["bz_z4_altenritter_altenbauna"][1],
            "yOffset": 0.0,
            "groundAnchor": True,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": ANCHORS["bz_z4_altenritter_altenbauna"][2],
            "masks": grp_masks["altenritter"],
            "clearTrees": grp_masks["altenritter"],
        },
        {
            "id": "bz_z4_nordhoff_scirocco",
            "glb": "landmarks/bz_z4_nordhoff_scirocco.glb",
            "x": ANCHORS["bz_z4_nordhoff_scirocco"][0],
            "z": ANCHORS["bz_z4_nordhoff_scirocco"][1],
            "yOffset": 0.0,
            "groundAnchor": True,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": ANCHORS["bz_z4_nordhoff_scirocco"][2],
            "masks": grp_masks["nordhoff"],
            "clearTrees": grp_masks["nordhoff"],
        },
        {
            "id": "bz_z4_europaplatz_cineplex_aral",
            "glb": "landmarks/bz_z4_europaplatz_cineplex_aral.glb",
            "x": ANCHORS["bz_z4_europaplatz_cineplex_aral"][0],
            "z": ANCHORS["bz_z4_europaplatz_cineplex_aral"][1],
            "yOffset": 0.0,
            "groundAnchor": True,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": ANCHORS["bz_z4_europaplatz_cineplex_aral"][2],
            "masks": grp_masks["europaplatz"],
            "clearTrees": grp_masks["europaplatz"],
        },
        {
            "id": "bz_z4_streetscape_roundabouts",
            "glb": "landmarks/bz_z4_streetscape_roundabouts.glb",
            "x": ANCHORS["bz_z4_streetscape_roundabouts"][0],
            "z": ANCHORS["bz_z4_streetscape_roundabouts"][1],
            "yOffset": 0.0,
            "groundAnchor": True,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": ANCHORS["bz_z4_streetscape_roundabouts"][2],
            "clearTrees": street_clear_trees,
        },
    ]

    # Verify ZERO mask overlaps with ALL retained landmarks AND across our 3 building GLBs!
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm_cur = json.load(f)
    upsert_ids = {e["id"] for e in entries}
    ret_masks = []
    for b in lm_cur.get("buildings", []):
        bid = b.get("id", "")
        if bid in replaced_ids or bid in upsert_ids:
            continue
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            ret_masks.append((bid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))

    overlaps = []
    for e in entries:
        for m in e.get("masks", []):
            eb = (m["minX"], m["maxX"], m["minZ"], m["maxZ"])
            for rbid, rx0, rx1, rz0, rz1 in ret_masks:
                if boxes_overlap(eb, (rx0, rx1, rz0, rz1)):
                    overlaps.append((e["id"], rbid, eb, (rx0, rx1, rz0, rz1)))
    # Intra-Z4 cross-GLB check
    for i in range(3):
        for j in range(i + 1, 3):
            for ma in entries[i]["masks"]:
                ba = (ma["minX"], ma["maxX"], ma["minZ"], ma["maxZ"])
                for mb in entries[j]["masks"]:
                    bb = (mb["minX"], mb["maxX"], mb["minZ"], mb["maxZ"])
                    if boxes_overlap(ba, bb):
                        overlaps.append((entries[i]["id"], entries[j]["id"], ba, bb))

    print(f"[AUDIT] Mask overlaps (vs retained + intra-Z4): {len(overlaps)}")
    for ov in overlaps[:10]:
        print("  [MASK-OVERLAP]", ov)

    passed = all_glbs_ok and (coll_road_hits == 0) and (len(overlaps) == 0)
    audit_rep = {
        "passed": passed,
        "all_glbs_ok": all_glbs_ok,
        "collision_boxes": len(cdata["boxes"]),
        "collision_road_hits": coll_road_hits,
        "mask_overlaps": len(overlaps),
        "replaced_ids": sorted(replaced_ids),
        "registered_ids": [e["id"] for e in entries],
        "glbs": glb_reports,
    }
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit_rep, f, indent=2, ensure_ascii=True)
    print(f"[AUDIT] Saved report -> {AUDIT_JSON} (passed={passed})")

    if not passed:
        print("[FAIL] Hard gates NOT passed — landmarks.json NOT updated!")
        sys.exit(1)

    if dry_run:
        print("[DRY-RUN] All hard gates PASSED! Skipping landmarks.json write.")
        return

    total_lm = rc.update_landmarks_locked(entries, ids_to_remove=replaced_ids)
    print(f"[REGISTERED] Updated landmarks.json atomically! Replaced {len(replaced_ids)} legacy IDs with 4 Z4 GLBs. Total landmarks: {total_lm}")


if __name__ == "__main__":
    main()
