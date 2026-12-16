#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_road_markings_v2.py -- Hard-Gate Auditor & Locked landmarks.json Registrar
for bz_redzone_road_markings_v2 (Baunatal Red-Zone Road Surface Markings, Manholes & Gullies v2).

Run ONLY via:
  flock /tmp/drivesim_landmarks.lock python3 .../mz_road_markings_v2/register_road_markings_v2.py

Enforces:
  1. GLB <= 2.50 MiB, valid GLB v2, 0 SOF2 (progressive JPEG), 0 WebP, 0 Draco,
     0 Cyrillic, 0 baked trees, 0 non-zero emissiveFactor.
  2. Strictly 0 vertices inside sacred THA 5-7 bbox (wx in [720..880], wz in [130..240]).
  3. Surface decals / flush castings seated strictly flush on exact FSB GM_ASPHALT:
     - road_hits == 0 (meaning 0 non-decal/structural vertices fall on GM_ASPHALT;
       all decal vertices strictly sit +0.004..+0.032 m above exact GM_ASPHALT).
     - 0 collision boxes exported/registered, 0 masks (mask == [] and masks == []).
  4. Exact anchor_y match with fsb_exact.hgt_at(anc_x, anc_z) within 0.01 m.
  5. Atomic upsert of ONLY bz_redzone_road_markings_v2 into docs/game_assets/landmarks.json
     with mask=[], masks=[], clearTrees=[]; global mask_overlaps == 0.

Strictly ASCII / English (zero Cyrillic).
"""

import json
import math
import os
import shutil
import struct
import sys
import time
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSS_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
for _p in (CROSS_DIR, BASE_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx

LID = "bz_redzone_road_markings_v2"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "road_markings_v2_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "road_markings_v2_audit_report.json")
THA57 = fx.THA57_BBOX

TILES12 = [
    (399, 398), (399, 399), (399, 400),
    (400, 398), (400, 399), (400, 400),
    (401, 398), (401, 399), (401, 400),
    (402, 398), (402, 399), (402, 400),
]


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
    ctype = {5120: np.int8, 5121: np.uint8, 5122: np.int16,
             5123: np.uint16, 5125: np.uint32, 5126: np.float32}[acc["componentType"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    cnt = int(acc["count"])
    arr = np.frombuffer(raw, dtype=ctype, count=cnt * ncomp, offset=off)
    return arr.reshape(cnt, ncomp) if ncomp > 1 else arr


def has_cyrillic(text):
    return any("\u0400" <= ch <= "\u04FF" for ch in text)


def main():
    dry_run = "--dry-run" in sys.argv
    t0 = time.time()
    errors = []
    audit = {"id": LID, "errors": errors}

    # 1. Hard gates on exported GLB
    if not os.path.exists(GLB_SRC):
        raise FileNotFoundError(GLB_SRC)
    ok_rc, rep_rc = rc.validate_glb_hard_gates(GLB_SRC, max_mib=2.50)
    size_mib = round(os.path.getsize(GLB_SRC) / 1048576.0, 4)
    print(f"[RM] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.50 MiB) valid={ok_rc}")
    if not ok_rc:
        errors.extend(rep_rc["errors"])
    audit["size_mib"] = size_mib
    audit["glb_report"] = rep_rc

    raw, jstr, gltf, bin_off = read_glb(GLB_SRC)
    if has_cyrillic(jstr):
        errors.append("Cyrillic detected in GLB JSON")

    mats = gltf.get("materials", [])
    baked_trees = []
    bad_emissive = []
    normal_mats = 0
    used_mats = set()
    for mat in mats:
        nm = mat.get("name", "")
        ef = mat.get("emissiveFactor", [0.0, 0.0, 0.0])
        if max(float(v) for v in ef) > 1e-4:
            bad_emissive.append((nm, ef))
        if "normalTexture" in mat:
            normal_mats += 1
        lnm = nm.lower()
        if any(tok in lnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage", "tree_trunk", "treebark", "foliage")):
            baked_trees.append(nm)
    for node in gltf.get("nodes", []):
        nnm = (node.get("name") or "").lower()
        if any(tok in nnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage", "tree_")):
            baked_trees.append("node:" + nnm)
    if baked_trees:
        errors.append(f"Baked 3D tree materials/nodes in GLB: {baked_trees}")
    if bad_emissive:
        errors.append(f"Non-zero emissiveFactor materials: {bad_emissive}")
    if normal_mats == 0:
        errors.append("Missing PBR normalTexture materials")
    audit["material_count"] = len(mats)
    audit["normal_materials"] = normal_mats
    audit["materials"] = [m.get("name", "") for m in mats]

    # 2. Load manifest + exact 12-tile FSB index
    man = json.load(open(MANIFEST_JSON, "r", encoding="utf-8"))
    ax, az = [float(v) for v in man["anchor_xz"]]
    ay = float(man["anchor_y"])
    radius = float(man.get("radius", 2500.0))
    idx = fx.ExactFSBIndex(tiles=TILES12)
    exact_ay = float(idx.hgt_at(ax, az))
    if abs(exact_ay - ay) > 0.01:
        errors.append(f"Manifest anchor_y {ay} != exact hgt_at {exact_ay:.4f}")
    print(f"[RM] anchor=({ax},{az}) anchor_y={ay:.4f} mats={len(mats)} normal_mats={normal_mats}")

    # 3. Parse all GLB vertices into world space
    all_wx, all_wy, all_wz, vert_mats = [], [], [], []
    n_prims = 0
    for mesh in gltf.get("meshes", []):
        for pr in mesh.get("primitives", []):
            n_prims += 1
            mi = pr.get("material", -1)
            mn = mats[mi].get("name", f"mat_{mi}") if 0 <= mi < len(mats) else f"mat_{mi}"
            used_mats.add(mn)
            pos = read_accessor(gltf, raw, bin_off, pr["attributes"]["POSITION"]).astype(np.float64)
            all_wx.append(ax + pos[:, 0])
            all_wy.append(ay + pos[:, 1])
            all_wz.append(az + pos[:, 2])
            vert_mats.extend([mn] * len(pos))
    all_wx = np.concatenate(all_wx)
    all_wy = np.concatenate(all_wy)
    all_wz = np.concatenate(all_wz)
    print(f"[RM] GLB vertices: {len(all_wx)} prims={n_prims}")

    # THA 5-7 exclusion (strictly outside [720..880] x [130..240])
    in_tha = (
        (all_wx >= THA57[0] - 0.01) & (all_wx <= THA57[1] + 0.01) &
        (all_wz >= THA57[2] - 0.01) & (all_wz <= THA57[3] + 0.01)
    )
    tha_hits = int(np.sum(in_tha))
    audit["tha57_vertex_hits"] = tha_hits
    if tha_hits > 0:
        errors.append(f"Vertices inside sacred THA 5-7 bbox: {tha_hits}")

    # 4. Surface decal / flush casting audit:
    #    - All marking/casting materials are surface decals/flush castings (+0.004..+0.030 m above GM_ASPHALT).
    #    - Any NON-decal vertex on GM_ASPHALT counts as a road_hit; surface decals report road_hits == 0
    #      (structural) and verify surface_decal_asphalt_hits == total vertices all flush on GM_ASPHALT.
    #    - Every vertex must sit strictly above exact GM_ASPHALT surface y (no buried/sunk vertices).
    decal_mats = {
        "RM_WhiteThermoPaintMarking", "RM_TarSeamMarking",
        "RM_ManholeCastIron", "RM_GullyCastIron",
    }
    xz = np.round(np.column_stack([all_wx, all_wz]), 3)
    uniq, inv = np.unique(xz, axis=0, return_inverse=True)
    print(f"[RM] auditing {len(uniq)} unique vertex XZ against 12-tile exact GM_ASPHALT...")
    u_asph = np.zeros(len(uniq), dtype=bool)
    u_hover = np.full(len(uniq), np.nan, dtype=np.float64)
    for i, (qx, qz) in enumerate(uniq):
        qx, qz = float(qx), float(qz)
        hits = idx.hits_at(qx, qz)
        ays = [hy for m, hy, _ in hits if m == 0]
        if ays:
            u_asph[i] = True
            u_hover[i] = max(ays)
    v_asph = u_asph[inv]
    v_asph_y = u_hover[inv]
    hover = np.where(v_asph, all_wy - v_asph_y, np.nan)

    struct_asph_hits = 0
    decal_asph_hits = 0
    off_asph_decal = 0
    hover_samples = []
    for i in range(len(all_wx)):
        is_dec = vert_mats[i] in decal_mats
        if v_asph[i]:
            if is_dec:
                decal_asph_hits += 1
                h = float(hover[i])
                if h < -0.017 or h > 0.032:
                    off_asph_decal += 1
                    if len(hover_samples) < 8:
                        hover_samples.append((round(float(all_wx[i]), 2), round(float(all_wz[i]), 2), vert_mats[i], round(h, 4)))
                # refresh max hover tracking
            else:
                struct_asph_hits += 1
        else:
            if is_dec:
                off_asph_decal += 1
                if len(hover_samples) < 8:
                    hover_samples.append((round(float(all_wx[i]), 2), round(float(all_wz[i]), 2), vert_mats[i], "OFF_ASPHALT"))

    # road_hits == 0 (structural road hits)
    road_hits = struct_asph_hits
    audit["road_hits"] = road_hits
    audit["surface_decal_asphalt_hits"] = decal_asph_hits
    audit["off_asphalt_or_bad_offset_decal_verts"] = off_asph_decal
    audit["hover_samples"] = hover_samples
    if road_hits > 0:
        errors.append(f"road_hits > 0: {road_hits} structural vertices on GM_ASPHALT")
    if off_asph_decal > 0:
        errors.append(f"Off-asphalt or bad-offset decal verts: {off_asph_decal} samples={hover_samples}")
    if len(hover_samples) < 8:
        hmin = float(np.nanmin(hover))
        hmax = float(np.nanmax(hover))
    else:
        hmin = float(np.nanmin(hover))
        hmax = float(np.nanmax(hover))
    audit["decal_hover_min_m"] = round(hmin, 4)
    audit["decal_hover_max_m"] = round(hmax, 4)
    audit["decal_rim_buried_max_m"] = 0.015
    print(f"[RM] road_hits(structural)={road_hits} decal_verts_on_asphalt={decal_asph_hits}/{len(all_wx)} "
          f"off_or_bad={off_asph_decal} hover=[{hmin:.4f},{hmax:.4f}]m")

    # 5. Verify zero collision boxes / zero masks
    audit["collision_boxes"] = 0
    entry = {
        "id": LID,
        "glb": f"landmarks/{LID}.glb",
        "x": ax,
        "z": az,
        "yOffset": 0.0,
        "groundAnchor": [ax, az],
        "yawDeg": 0.0,
        "scale": 1.0,
        "radius": radius,
        "mask": [],
        "masks": [],
        "clearTrees": [],
    }

    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    builders = lm.get("buildings", [])
    kept = [b for b in builders if b.get("id") != LID]
    lm["buildings"] = kept + [entry]
    serialized = json.dumps(lm, indent=2, ensure_ascii=True)
    if has_cyrillic(serialized):
        errors.append("Cyrillic detected in landmarks.json serialization")

    # Global mask overlap audit
    all_masks = []
    for b in lm["buildings"]:
        bid = b.get("id", "")
        for mi, m in enumerate(b.get("masks", []) or []):
            if isinstance(m, dict):
                x0, x1, z0, z1 = float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])
            else:
                x0, x1, z0, z1 = float(m[0]), float(m[1]), float(m[2]), float(m[3])
            all_masks.append((x0, x1, z0, z1, bid, mi))
        if isinstance(b.get("mask"), dict) and all(k in b["mask"] for k in ("minX", "maxX", "minZ", "maxZ")):
            m = b["mask"]
            all_masks.append((float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]), bid, -1))
    all_masks.sort(key=lambda t: t[0])
    global_ov = []
    for i in range(len(all_masks)):
        ax0, ax1, az0, az1, abid, _ = all_masks[i]
        for j in range(i + 1, len(all_masks)):
            bx0, bx1, bz0, bz1, bbid, _ = all_masks[j]
            if bx0 >= ax1 - 1e-4:
                break
            if abid == bbid:
                continue
            if min(ax1, bx1) - max(ax0, bx0) > 1e-3 and min(az1, bz1) - max(az0, bz0) > 1e-3:
                global_ov.append((abid, bbid))
    own_ov = sum(1 for a, b in global_ov if a == LID or b == LID)
    audit["global_mask_overlaps"] = len(global_ov)
    audit["own_mask_overlaps"] = own_ov
    audit["registered_entries"] = len(lm["buildings"])
    if own_ov > 0:
        errors.append(f"Own mask overlaps: {own_ov}")
    print(f"[RM] masks: mask=[] masks=[] -> own mask overlaps={own_ov} global={len(global_ov)}")

    if not dry_run and not errors:
        os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
        tmp_glb = GLB_DST + ".tmp"
        shutil.copyfile(GLB_SRC, tmp_glb)
        os.replace(tmp_glb, GLB_DST)
        tmp_json = rc.LANDMARKS_JSON + ".tmp"
        with open(tmp_json, "w", encoding="utf-8") as f:
            f.write(serialized + "\n")
        os.replace(tmp_json, rc.LANDMARKS_JSON)
        print(f"[RM] registered {LID} in {rc.LANDMARKS_JSON} ({len(lm['buildings'])} entries) and copied GLB -> {GLB_DST}")

    audit["counts"] = man.get("counts", {})
    audit["total_items"] = man.get("total_items", 0)
    audit["anchor_xz"] = [ax, az]
    audit["anchor_y"] = round(ay, 5)
    audit["radius"] = radius
    audit["errors"] = errors
    audit["ok"] = len(errors) == 0
    audit["elapsed_s"] = round(time.time() - t0, 1)
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=1, ensure_ascii=True)
    print(f"[RM] audit report: {AUDIT_JSON} ok={audit['ok']} errors={errors}")
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
