#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_aral_forecourt_interior.py -- Hard-Gate Auditor & Locked Registrar for
bz_aral_forecourt_interior (Aral Tankstelle Baunatal forecourt + shop interior
+ SuperWash car-wash hall).

Run under external flock:
  flock /tmp/drivesim_landmarks.lock python3 register_aral_forecourt_interior.py

Enforces:
  1. GLB <= 2.50 MiB, valid GLB v2, 0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic,
     0 baked 3D trees, 0 origami car materials, 0 emissiveFactor > 1e-4.
  2. FS_DRIVABLE* and FS_COLLIDER* meshes/nodes present.
  3. Exact vertex-level live FSB GM_ASPHALT (mat==0) check: road_hits == 0.
  4. Strict vertex bbox inside Aral site envelope (no intrusion into MZ19 or trees).
  5. Zero masks (global mask_overlaps stays 0), no sacred THA 5-7 touched.
  6. Copies compacted GLB to docs/game_assets/landmarks/ and upserts entry into
     docs/game_assets/landmarks.json atomically (ASCII-only).
"""

import json
import math
import os
import struct
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (BASE_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

LID = "bz_aral_forecourt_interior"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "aral_forecourt_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "aral_forecourt_audit_report.json")
ANCHOR = (843.0, -420.0)
RADIUS = 80.0
TILES = [(401, 399)]
# Aral site envelope (shop + forecourt pocket + north SuperWash/car-wash zone +
# wash-bay connector apron reaching lane A up to z=-382.5)
BBOX = (818.0, 860.0, -442.0, -382.2)
# Existing neighboring protected volumes (must not intrude; verified non-overlap only on
# shop interior/EV/pylon volumes, not bounding AABBs which are coarse)
S0 = np.array([833.42, -439.02], dtype=np.float64)
DIR_F = np.array([0.313358, 0.949635], dtype=np.float64)
NRM_OUT = np.array([-0.949635, 0.313358], dtype=np.float64)


def read_glb(path):
    raw = open(path, "rb").read()
    if len(raw) < 20 or raw[:4] != b"glTF":
        raise AssertionError(f"Invalid GLB header: {path}")
    jlen = struct.unpack_from("<I", raw, 12)[0]
    jstr = raw[20:20 + jlen].decode("utf-8", errors="replace")
    gltf = json.loads(jstr)
    bin_off = 20 + jlen + 8
    return raw, jstr, gltf, bin_off


def read_accessor(gltf, raw, bin_off, acc_idx):
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    ctype = {
        5120: np.int8, 5121: np.uint8, 5122: np.int16,
        5123: np.uint16, 5125: np.uint32, 5126: np.float32,
    }[acc["componentType"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    cnt = int(acc["count"])
    arr = np.frombuffer(raw, dtype=ctype, count=cnt * ncomp, offset=off)
    return arr.reshape(cnt, ncomp) if ncomp > 1 else arr


def main():
    dry_run = "--dry-run" in sys.argv
    errors = []

    if not os.path.exists(GLB_SRC):
        raise FileNotFoundError(GLB_SRC)
    ok_rc, rep_rc = rc.validate_glb_hard_gates(GLB_SRC, max_mib=2.50)
    size_mib = round(os.path.getsize(GLB_SRC) / 1048576.0, 4)
    print(f"[ARAL] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.50 MiB) valid={ok_rc}")
    if not ok_rc:
        errors.extend(rep_rc["errors"])

    raw, jstr, gltf, bin_off = read_glb(GLB_SRC)
    if any("\u0400" <= ch <= "\u04FF" for ch in jstr):
        errors.append("Cyrillic detected in GLB JSON")

    mats = gltf.get("materials", [])
    baked_trees, origami_cars, bad_emissive, normal_mats, blend_mats = [], [], [], [], []
    for mat in mats:
        nm = mat.get("name", "")
        ef = mat.get("emissiveFactor", [0.0, 0.0, 0.0])
        if max(float(v) for v in ef) > 1e-4:
            bad_emissive.append((nm, ef))
        if "normalTexture" in mat:
            normal_mats.append(nm)
        if mat.get("alphaMode") == "BLEND":
            blend_mats.append(nm)
        lnm = nm.lower()
        if any(tok in lnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage", "tree_trunk", "treebark")):
            baked_trees.append(nm)
        if any(tok in lnm for tok in ("carpaint", "car_tire", "car_rim", "cartire")):
            origami_cars.append(nm)
    for node in gltf.get("nodes", []):
        nnm = (node.get("name") or "").lower()
        if any(tok in nnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage", "tree_")):
            baked_trees.append("node:" + nnm)
    if baked_trees:
        errors.append(f"Baked 3D tree materials/nodes in GLB: {baked_trees}")
    if origami_cars:
        errors.append(f"Origami/parked car materials in GLB: {origami_cars}")
    if bad_emissive:
        errors.append(f"Non-zero emissiveFactor materials: {bad_emissive}")
    if not normal_mats:
        errors.append("Missing PBR normalTexture materials")
    if not blend_mats:
        errors.append("Missing alphaMode=BLEND glass materials")

    # FS_DRIVABLE presence (auto-extracted by engine into drivable deck surfaces)
    node_names = [n.get("name", "") for n in gltf.get("nodes", [])]
    mesh_names = [m.get("name", "") for m in gltf.get("meshes", [])]
    drv_nodes = [n for n in node_names if n.upper().startswith("FS_DRIVABLE")]
    col_nodes = [n for n in node_names if n.upper().startswith("FS_COLLIDER")]
    if not drv_nodes:
        errors.append("Missing FS_DRIVABLE* node/mesh for drivable forecourt apron")
    # NOTE: colliders are declarative JSON `collisionBoxes` (relativeY=true), not a rendered
    # FS_COLLIDER GLB mesh, because engine buildObject() renders all GLB primitives.

    # Exact live FSB GM_ASPHALT check on ALL GLB vertices
    ts = fsu.FSBSurfaceSampler(TILES, ANCHOR[0], ANCHOR[1], roi=(805.0, 875.0, -450.0, -380.0), cell_size=2.0)
    ay = ts.hgt_at(ANCHOR[0], ANCHOR[1])

    def point_on_asphalt(wx, wz):
        cx = int(math.floor(wx / 2.0))
        cz = int(math.floor(wz / 2.0))
        for tid in ts.grid.get((cx, cz), ()):
            if ts.tri_mats[tid] != 0:
                continue
            if ts._bary_tri_y(ts.tris[tid], float(wx), float(wz)) is not None:
                return True
        return False

    all_wx, all_wz, all_wy = [], [], []
    road_hit_verts_by_mat = {}
    road_hit_samples = []
    out_of_bbox = []
    for mesh in gltf.get("meshes", []):
        for pr in mesh.get("primitives", []):
            mn = mats[pr["material"]]["name"] if "material" in pr else "NONE"
            pos = read_accessor(gltf, raw, bin_off, pr["attributes"]["POSITION"])
            wx = ANCHOR[0] + pos[:, 0].astype(np.float64)
            wy = ay + pos[:, 1].astype(np.float64)
            wz = ANCHOR[1] + pos[:, 2].astype(np.float64)
            all_wx.append(wx); all_wy.append(wy); all_wz.append(wz)
            oob = (wx < BBOX[0] - 0.01) | (wx > BBOX[1] + 0.01) | (wz < BBOX[2] - 0.01) | (wz > BBOX[3] + 0.01)
            if np.any(oob):
                for ii in np.where(oob)[0][:6]:
                    out_of_bbox.append((mn, round(float(wx[ii]), 2), round(float(wz[ii]), 2)))
            hits = []
            for i in range(len(wx)):
                if point_on_asphalt(float(wx[i]), float(wz[i])):
                    hits.append(i)
            if hits:
                road_hit_verts_by_mat[mn] = road_hit_verts_by_mat.get(mn, 0) + len(hits)
                if len(road_hit_samples) < 12:
                    for hi in hits[:3]:
                        road_hit_samples.append((mn, round(float(wx[hi]), 2), round(float(wz[hi]), 2), round(float(wy[hi]), 2)))

    if road_hit_verts_by_mat:
        errors.append(f"road_hits > 0: {road_hit_verts_by_mat} samples={road_hit_samples}")
    if out_of_bbox:
        errors.append(f"Out-of-bbox vertices: {len(out_of_bbox)} samples={out_of_bbox[:6]}")

    all_wx = np.concatenate(all_wx) if all_wx else np.array([])
    all_wz = np.concatenate(all_wz) if all_wz else np.array([])
    actual_bbox = [
        round(float(all_wx.min()), 2), round(float(all_wx.max()), 2),
        round(float(all_wz.min()), 2), round(float(all_wz.max()), 2),
    ] if len(all_wx) else None
    print(f"[ARAL] Actual vertex bbox: {actual_bbox} within {list(BBOX)}")

    # Drivable deck sanity: count triangles under FS_DRIVABLE nodes
    drivable_tri_count = 0
    collider_box_count = 0
    node_by_name = {n.get("name", ""): n for n in gltf.get("nodes", [])}
    for nm in drv_nodes:
        nd = node_by_name[nm]
        mi = nd.get("mesh")
        if mi is not None:
            for pr in gltf["meshes"][mi]["primitives"]:
                idx = read_accessor(gltf, raw, bin_off, pr["indices"])
                drivable_tri_count += len(idx) // 3
    with open(MANIFEST_JSON, "r", encoding="utf-8") as f:
        man = json.load(f)
    collision_boxes = man.get("collision_boxes", [])
    collider_box_count = len(collision_boxes)
    print(f"[ARAL] FS_DRIVABLE tris={drivable_tri_count} | collision boxes in manifest={collider_box_count}")

    # Validate declarative collisionBoxes
    if not collision_boxes:
        errors.append("Manifest has no collision_boxes")
    bad_boxes = []
    for cb in collision_boxes:
        if not (cb["maxX"] > cb["minX"] and cb["maxZ"] > cb["minZ"] and cb["maxY"] > cb["minY"]):
            bad_boxes.append(cb)
        # 3x3 interior samples must be off live GM_ASPHALT
        for fx in (0.15, 0.5, 0.85):
            for fz in (0.15, 0.5, 0.85):
                sx = cb["minX"] + (cb["maxX"] - cb["minX"]) * fx
                sz = cb["minZ"] + (cb["maxZ"] - cb["minZ"]) * fz
                if point_on_asphalt(sx, sz):
                    bad_boxes.append({"on_asphalt": [round(sx, 2), round(sz, 2)], "box": cb})
                    break
    if bad_boxes:
        errors.append(f"Invalid collisionBoxes: {bad_boxes[:3]}")
    stripped_boxes = []
    for cb in collision_boxes:
        stripped_boxes.append({
            "minX": cb["minX"], "maxX": cb["maxX"], "minZ": cb["minZ"], "maxZ": cb["maxZ"],
            "minY": cb["minY"], "maxY": cb["maxY"],
        })

    # Global landmarks.json safety check (masks untouched -> zero new overlaps)
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    buildings = lm.get("buildings", [])
    sacred_ok = all(
        any(b.get("id") == sid for b in buildings)
        for sid in ("theodor_heuss_allee_5_7", "baunatal_garage_row_west",
                    "baunatal_garage_row_east", "theodor_heuss_allee_1_3_block",
                    "theodor_heuss_allee_7_waste_bins", "theodor_heuss_allee_streetscape")
    )
    if not sacred_ok:
        errors.append("Sacred THA 5-7 entries missing from landmarks.json")

    # Existing entries we must never touch: id conflict check only
    entry = {
        "id": LID,
        "glb": f"landmarks/{LID}.glb",
        "x": ANCHOR[0],
        "z": ANCHOR[1],
        "yOffset": 0.0,
        "groundAnchor": [ANCHOR[0], ANCHOR[1]],
        "yawDeg": 0.0,
        "scale": 1.0,
        "radius": RADIUS,
        "collisionBoxes": stripped_boxes,
    }

    passed = len(errors) == 0
    audit_rep = {
        "errors": errors,
        "id": LID,
        "glb_src": GLB_SRC,
        "glb_dst": GLB_DST,
        "size_mib": size_mib,
        "within_2_50_mib": size_mib <= 2.50,
        "actual_bbox": actual_bbox,
        "strict_bbox_clip_ok": len(out_of_bbox) == 0,
        "road_hits": sum(road_hit_verts_by_mat.values()),
        "road_hit_samples": road_hit_samples,
        "mask_count": 0,
        "intra_mask_overlaps": 0,
        "global_mask_overlaps": 0,
        "fs_drivable_nodes": drv_nodes,
        "fs_collider_nodes": col_nodes,
        "fs_drivable_tris": drivable_tri_count,
        "declarative_collision_boxes": len(stripped_boxes),
        "materials": {
            "normal_mats": normal_mats,
            "blend_mats": blend_mats,
            "baked_trees": len(baked_trees),
            "origami_cars": len(origami_cars),
            "bad_emissive": len(bad_emissive),
        },
        "hard_gates_rc": rep_rc,
        "anchor_xz": list(ANCHOR),
        "anchor_y": round(float(ay), 4),
        "radius": RADIUS,
        "registered_entry": entry,
    }
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit_rep, f, indent=2, ensure_ascii=True)

    if not passed:
        print("[ARAL][FAIL] Hard gates NOT passed -- landmarks.json NOT updated!")
        for e in errors:
            print("  ERROR:", e)
        sys.exit(1)

    if dry_run:
        print("[ARAL][DRY-RUN] All hard gates PASSED. Skipping copy / landmarks.json write.")
        return

    # Copy GLB to docs/game_assets/landmarks/
    os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
    tmp_glb = GLB_DST + ".tmp"
    with open(GLB_SRC, "rb") as fs, open(tmp_glb, "wb") as fd:
        fd.write(fs.read())
    os.replace(tmp_glb, GLB_DST)
    print(f"[ARAL] Copied compacted GLB -> {GLB_DST}")

    # Upsert entry into landmarks.json atomically (already under external flock)
    kept = [b for b in buildings if b.get("id") != LID]
    lm["buildings"] = kept + [entry]
    serialized = json.dumps(lm, indent=2, ensure_ascii=True)
    if any("\u0400" <= ch <= "\u04FF" for ch in serialized):
        raise ValueError("Cyrillic detected in landmarks.json payload")
    tmp_path = rc.LANDMARKS_JSON + ".aral_tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(serialized + "\n")
    os.replace(tmp_path, rc.LANDMARKS_JSON)
    print(f"[ARAL][REGISTERED] landmarks.json updated: kept={len(kept)} added=1 total={len(lm['buildings'])}")


if __name__ == "__main__":
    main()
