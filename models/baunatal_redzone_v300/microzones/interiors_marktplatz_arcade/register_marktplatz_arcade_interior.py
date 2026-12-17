#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_marktplatz_arcade_interior.py -- Hard-Gate Auditor & Locked Registrar for
bz_marktplatz_arcade_interior (Marktplatz Arkaden + enterable shops + drivable
Tiefgarage portal & illuminated underground parking hall).

Run under external flock:
  flock /tmp/drivesim_landmarks.lock python3 register_marktplatz_arcade_interior.py

Enforces:
  1. GLB <= 3.45 MiB, valid GLB v2, 0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic,
     0 baked 3D trees, 0 origami car materials, 0 emissiveFactor > 1e-4.
  2. PBR normalTexture materials + alphaMode=BLEND doubleSided glass present.
  3. FS_DRIVABLE* nodes present, zero FS_COLLIDER rendered meshes.
  4. Exact vertex-level live FSB GM_ASPHALT (mat==0) check: road_hits == 0.
  5. Strict vertex bbox inside Marktplatz site envelope.
  6. Declarative drivableDecks + 3D vertical-bounded collisionBoxes (world XZ +
     absolute world Y, relativeY omitted) with zero blocking of ramp lane,
     Tiefgarage driving aisle, portal opening, or arcade walkthrough.
  7. Zero masks (global mask_overlaps stays 0), sacred THA 5-7 untouched.
  8. Atomic GLB copy to docs/game_assets/landmarks/ + atomic landmarks.json upsert.
  9. Saves collision_boxes/marktplatz_arcade_interior_collisions.json.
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

LID = "bz_marktplatz_arcade_interior"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "marktplatz_arcade_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "marktplatz_arcade_audit_report.json")
COLLISION_JSON = os.path.join(rc.COLLISION_DIR, "marktplatz_arcade_interior_collisions.json")
ANCHOR = (893.0, -48.0)
RADIUS = 96.0
TILES = [(401, 399)]
MAX_MIB = 3.45
# Marktplatz arcade + shop + Tiefgarage + east ramp site envelope
BBOX = (855.0, 965.0, -120.5, -40.5)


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


def box_hits_volume(cb, x0, x1, z0, z1, y0, y1):
    """True if collider box AABB (with its vertical span) intersects the clear travel volume."""
    ox = min(cb["maxX"], x1) - max(cb["minX"], x0)
    oz = min(cb["maxZ"], z1) - max(cb["minZ"], z0)
    oy = min(cb["maxY"], y1) - max(cb["minY"], y0)
    return (ox > 0.02) and (oz > 0.02) and (oy > 0.02)


def main():
    dry_run = "--dry-run" in sys.argv
    errors = []

    if not os.path.exists(GLB_SRC):
        raise FileNotFoundError(GLB_SRC)
    ok_rc, rep_rc = rc.validate_glb_hard_gates(GLB_SRC, max_mib=MAX_MIB)
    size_mib = round(os.path.getsize(GLB_SRC) / 1048576.0, 4)
    print(f"[MZ-ARCADE] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= {MAX_MIB} MiB) valid={ok_rc}", flush=True)
    if not ok_rc:
        errors.extend(rep_rc["errors"])

    raw, jstr, gltf, bin_off = read_glb(GLB_SRC)
    if any("\u0400" <= ch <= "\u04FF" for ch in jstr):
        errors.append("Cyrillic detected in GLB JSON")

    mats = gltf.get("materials", [])
    baked_trees, origami_cars, bad_emissive, normal_mats, blend_mats, nondouble_mats = [], [], [], [], [], []
    for mat in mats:
        nm = mat.get("name", "")
        ef = mat.get("emissiveFactor", [0.0, 0.0, 0.0])
        if max(float(v) for v in ef) > 1e-4:
            bad_emissive.append((nm, ef))
        if "normalTexture" in mat:
            normal_mats.append(nm)
        if mat.get("alphaMode") == "BLEND":
            blend_mats.append((nm, bool(mat.get("doubleSided"))))
            if not mat.get("doubleSided"):
                nondouble_mats.append(nm)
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
    if nondouble_mats:
        errors.append(f"Glass BLEND materials missing doubleSided: {nondouble_mats}")

    node_names = [n.get("name", "") for n in gltf.get("nodes", [])]
    drv_nodes = [n for n in node_names if n.upper().startswith("FS_DRIVABLE")]
    col_nodes = [n for n in node_names if n.upper().startswith("FS_COLLIDER")]
    if not drv_nodes:
        errors.append("Missing FS_DRIVABLE* node/mesh for drivable Tiefgarage deck & ramp")
    if col_nodes:
        errors.append(f"Rendered FS_COLLIDER* nodes forbidden (use declarative collisionBoxes): {col_nodes}")

    # Exact live FSB GM_ASPHALT check on ALL GLB vertices
    ts = fsu.FSBSurfaceSampler(TILES, ANCHOR[0], ANCHOR[1], roi=(840.0, 975.0, -160.0, -34.0), cell_size=2.0)
    ay = float(ts.hgt_at(ANCHOR[0], ANCHOR[1]))

    def point_on_asphalt(wx, wz):
        cx = int(math.floor(float(wx) / 2.0))
        cz = int(math.floor(float(wz) / 2.0))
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
            all_wx.append(wx)
            all_wy.append(wy)
            all_wz.append(wz)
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
    print(f"[MZ-ARCADE] Actual vertex bbox: {actual_bbox} within {list(BBOX)}", flush=True)

    drivable_tri_count = 0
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
    drivable_decks = man.get("drivable_decks", [])
    print(f"[MZ-ARCADE] FS_DRIVABLE tris={drivable_tri_count} | collision boxes={len(collision_boxes)} | drivable decks={len(drivable_decks)}", flush=True)

    if not collision_boxes:
        errors.append("Manifest has no collision_boxes")
    if not drivable_decks:
        errors.append("Manifest has no drivable_decks")

    bad_boxes = []
    for cb in collision_boxes:
        if not (cb["maxX"] > cb["minX"] and cb["maxZ"] > cb["minZ"] and cb["maxY"] > cb["minY"]):
            bad_boxes.append({"invalid_bounds": cb})
            continue
        for fx in (0.15, 0.5, 0.85):
            for fz in (0.15, 0.5, 0.85):
                sx = cb["minX"] + (cb["maxX"] - cb["minX"]) * fx
                sz = cb["minZ"] + (cb["maxZ"] - cb["minZ"]) * fz
                if point_on_asphalt(sx, sz):
                    bad_boxes.append({"on_asphalt": [round(sx, 2), round(sz, 2)], "box": cb})
                    break
    if bad_boxes:
        errors.append(f"Invalid collisionBoxes: {bad_boxes[:3]}")

    # Verify ZERO solid colliders blocking ramp lane, portal opening, TG aisle, arcade walkway
    # Clear travel volumes (x0, x1, z0, z1, y0, y1) matching floor + 2.1 m vehicle envelope:
    clear_volumes = {
        "ramp_lane": (905.4, 919.8, -48.55, -44.55, 203.75, 207.45),
        "tg_portal_opening": (904.3, 905.6, -48.90, -44.20, 204.40, 206.85),
        "tg_aisle": (882.2, 904.3, -47.35, -44.65, 204.45, 206.85),
        "tg_lobby_doorway": (881.85, 882.38, -47.55, -46.20, 204.45, 206.55),
        "arcade_walkway": (862.75, 867.10, -115.95, -96.60, 204.40, 207.05),
        "courtyard_plaza_edge": (867.95, 895.60, -107.8, -66.70, 204.20, 207.00),
    }
    blocking = {}
    for cb in collision_boxes:
        for vname, (vx0, vx1, vz0, vz1, vy0, vy1) in clear_volumes.items():
            if box_hits_volume(cb, vx0, vx1, vz0, vz1, vy0, vy1):
                blocking.setdefault(vname, []).append(cb)
    if blocking:
        errors.append(f"Collision boxes blocking clear travel volumes: "
                      f"{ {k: len(v) for k, v in blocking.items()} } samples={blocking}")

    # Verify collisionBoxes vertical bounds are absolute world Y (no relativeY flag)
    for cb in collision_boxes:
        if cb.get("relativeY"):
            errors.append(f"collisionBox relativeY must be omitted/false: {cb}")
            break

    # Verify drivableDecks are world XYZ and cover the Tiefgarage slab + ramp with drivable grade
    deck_ok = True
    for dd in drivable_decks:
        pts = dd.get("points") or dd.get("v") or []
        if len(pts) < 3 or any(len(p) != 3 for p in pts):
            deck_ok = False
            errors.append(f"Invalid drivableDeck points: {dd}")
            break
        if dd.get("surface") not in ("concrete", "asphalt", "paving", 0, 1, 2):
            deck_ok = False
            errors.append(f"Invalid drivableDeck surface: {dd.get('surface')}")
            break

    stripped_boxes = []
    for cb in collision_boxes:
        stripped_boxes.append({
            "minX": round(float(cb["minX"]), 3), "maxX": round(float(cb["maxX"]), 3),
            "minZ": round(float(cb["minZ"]), 3), "maxZ": round(float(cb["maxZ"]), 3),
            "minY": round(float(cb["minY"]), 3), "maxY": round(float(cb["maxY"]), 3),
        })
    stripped_decks = []
    for dd in drivable_decks:
        sd = {"surface": dd["surface"]}
        pts = dd.get("points") or dd.get("v") or []
        sd["points"] = [[round(float(c), 4) for c in p] for p in pts]
        stripped_decks.append(sd)

    # Global landmarks.json safety check (masks untouched -> zero new overlaps)
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    buildings = lm.get("buildings", [])
    sacred_ids = ("theodor_heuss_allee_5_7", "baunatal_garage_row_west",
                  "baunatal_garage_row_east", "theodor_heuss_allee_1_3_block",
                  "theodor_heuss_allee_7_waste_bins", "theodor_heuss_allee_streetscape")
    sacred_ok = all(any(b.get("id") == sid for b in buildings) for sid in sacred_ids)
    if not sacred_ok:
        errors.append("Sacred THA 5-7 entries missing from landmarks.json")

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
        "drivableDecks": stripped_decks,
    }

    # Collision audit JSON (master audit format compatible)
    coll_boxes_out = []
    for idx, cb in enumerate(collision_boxes):
        cx = 0.5 * (cb["minX"] + cb["maxX"])
        cz = 0.5 * (cb["minZ"] + cb["maxZ"])
        length = cb["maxX"] - cb["minX"]
        width = cb["maxZ"] - cb["minZ"]
        coll_boxes_out.append({
            "id": f"{LID}_{cb.get('kind', 'solid')}_{idx:02d}",
            "kind": cb.get("kind", "solid"),
            "landmark_id": LID,
            "cx": round(cx, 3), "cz": round(cz, 3),
            "length": round(length, 3), "width": round(width, 3),
            "yawDeg": 0.0,
            "baseY": round(float(cb["minY"]), 3),
            "height": round(float(cb["maxY"] - cb["minY"]), 3),
            "minY": round(float(cb["minY"]), 3),
            "maxY": round(float(cb["maxY"]), 3),
            "aabb": [round(cb["minX"], 3), round(cb["maxX"], 3),
                     round(cb["minZ"], 3), round(cb["maxZ"], 3)],
        })
    coll_payload = {
        "zone": "Z5",
        "zone_id": LID,
        "count": len(coll_boxes_out),
        "boxes": coll_boxes_out,
    }

    passed = len(errors) == 0
    audit_rep = {
        "errors": errors,
        "id": LID,
        "glb_src": GLB_SRC,
        "glb_dst": GLB_DST,
        "size_mib": size_mib,
        "within_3_45_mib": size_mib <= MAX_MIB,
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
        "declarative_drivable_decks": len(stripped_decks),
        "clear_volume_blocking": {k: len(v) for k, v in blocking.items()},
        "materials": {
            "normal_mats": normal_mats,
            "blend_mats": blend_mats,
            "baked_trees": len(baked_trees),
            "origami_cars": len(origami_cars),
            "bad_emissive": len(bad_emissive),
            "total_materials": len(mats),
        },
        "hard_gates_rc": rep_rc,
        "anchor_xz": list(ANCHOR),
        "anchor_y": round(float(ay), 4),
        "radius": RADIUS,
        "registered_entry_summary": {
            "id": LID, "x": ANCHOR[0], "z": ANCHOR[1], "radius": RADIUS,
            "collisionBoxes": len(stripped_boxes), "drivableDecks": len(stripped_decks),
        },
    }
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit_rep, f, indent=2, ensure_ascii=True)

    if not passed:
        print("[MZ-ARCADE][FAIL] Hard gates NOT passed -- landmarks.json NOT updated!", flush=True)
        for e in errors:
            print("  ERROR:", e, flush=True)
        sys.exit(1)

    if dry_run:
        print("[MZ-ARCADE][DRY-RUN] All hard gates PASSED. Skipping copy / landmarks.json write.", flush=True)
        return

    # Write collision audit JSON atomically
    os.makedirs(rc.COLLISION_DIR, exist_ok=True)
    tmp_c = COLLISION_JSON + ".tmp"
    with open(tmp_c, "w", encoding="utf-8") as f:
        f.write(json.dumps(coll_payload, indent=2, ensure_ascii=True) + "\n")
    os.replace(tmp_c, COLLISION_JSON)
    print(f"[MZ-ARCADE] Collision audit JSON -> {COLLISION_JSON} ({len(coll_boxes_out)} boxes)", flush=True)

    # Copy GLB to docs/game_assets/landmarks/
    os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
    tmp_glb = GLB_DST + ".tmp"
    with open(GLB_SRC, "rb") as fs, open(tmp_glb, "wb") as fd:
        fd.write(fs.read())
    os.replace(tmp_glb, GLB_DST)
    print(f"[MZ-ARCADE] Copied compacted GLB -> {GLB_DST}", flush=True)

    # Upsert entry into landmarks.json atomically (already under external flock)
    kept = [b for b in buildings if b.get("id") != LID]
    lm["buildings"] = kept + [entry]
    serialized = json.dumps(lm, indent=2, ensure_ascii=True)
    if any("\u0400" <= ch <= "\u04FF" for ch in serialized):
        raise ValueError("Cyrillic detected in landmarks.json payload")
    tmp_path = rc.LANDMARKS_JSON + ".mz_arcade_tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(serialized + "\n")
    os.replace(tmp_path, rc.LANDMARKS_JSON)
    print(f"[MZ-ARCADE][REGISTERED] landmarks.json updated: kept={len(kept)} added=1 total={len(lm['buildings'])}", flush=True)


if __name__ == "__main__":
    main()
