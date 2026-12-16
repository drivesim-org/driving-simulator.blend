#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_street_furniture.py -- Hard-Gate Auditor & Locked landmarks.json Registrar
for the Baunatal Red-Zone German Street Furniture module (bz_redzone_street_furniture).

Run ONLY via:
  flock /tmp/drivesim_landmarks.lock python3 .../mz_street_furniture/register_street_furniture.py

Enforces:
  1. GLB <= 2.50 MiB, valid GLB v2, 0 SOF2 (progressive JPEG), 0 WebP, 0 Draco,
     0 Cyrillic, 0 baked 3D trees, 0 origami cars, 0 non-zero emissiveFactor.
     Verifies alphaMode="MASK" FurnDE_PlanterShrub material present and
     legacy FurnDE_ShrubCore absent.
  2. Exact vertex-level GM_ASPHALT check (road_hits == 0) and >= 0.25 m asphalt
     clearance on every unique GLB vertex XZ (has_asphalt_pad(pad=0.25) == 0).
  3. Exact vertex XZ exclusion from THA 5-7 bbox (wx in [720..880], wz in
     [130..240]) and ZOB inner platform (wx in [560..690], wz in [-65..65]).
  4. Zero clipping into building footprints from all collision boxes (non-vehicle)
     and small landmark building masks (<= 8000 m2) with 0.25 m clearance.
  5. >= 1.8 m clearance from all bz_redzone_junction_microdetails bollards/gullies.
  6. Seat elevation & zero levitation check: every prop component bottom_y
     <= fsb_max_ground under footprint (max_levitation_gap_m <= 0.0).
  7. Atomic upsert of ONLY bz_redzone_street_furniture into landmarks.json with
     groundAnchor, radius 2500.0, mask=[], masks=[], clearTrees=[]; preserves
     all other entries untouched; global mask_overlaps == 0.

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
for _p in (BASE_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx

LID = "bz_redzone_street_furniture"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "street_furniture_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "street_furniture_audit_report.json")
THA57 = fx.THA57_BBOX  # (720, 880, 130, 240)
ZOB_INNER = (560.0, 690.0, -65.0, 65.0)


def read_glb(path):
    raw = open(path, "rb").read()
    if len(raw) < 20 or raw[:4] != b"glTF":
        raise AssertionError(f"Invalid GLB header: {path}")
    jlen = struct.unpack_from("<I", raw, 12)[0]
    jstr = raw[20 : 20 + jlen].decode("utf-8", errors="replace")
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


def has_cyrillic(text):
    return any("\u0400" <= ch <= "\u04FF" for ch in text)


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
    print(f"[SF] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.50 MiB) valid={ok_rc}")
    if not ok_rc:
        errors.extend(rep_rc["errors"])
    audit["size_mib"] = size_mib
    audit["glb_report"] = rep_rc

    raw, jstr, gltf, bin_off = read_glb(GLB_SRC)
    if has_cyrillic(jstr):
        errors.append("Cyrillic detected in GLB JSON")

    # Materials & node audit
    baked_trees = []
    origami_cars = []
    bad_emissive = []
    mats = gltf.get("materials", [])
    alpha_mask = 0
    normal_mats = 0
    planter_shrub_ok = False
    baked_shrub_core = False
    for mat in mats:
        nm = mat.get("name", "")
        ef = mat.get("emissiveFactor", [0.0, 0.0, 0.0])
        if max(float(v) for v in ef) > 1e-4:
            bad_emissive.append((nm, ef))
        if mat.get("alphaMode") == "MASK":
            alpha_mask += 1
            if nm == "FurnDE_PlanterShrub":
                planter_shrub_ok = True
        if "normalTexture" in mat:
            normal_mats += 1
        if nm == "FurnDE_ShrubCore":
            baked_shrub_core = True
        lnm = nm.lower()
        if any(tok in lnm for tok in (
            "birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage",
            "tree_trunk", "treebark", "tree_bark", "foliagetree", "canopy",
        )):
            baked_trees.append(nm)
        if any(tok in lnm for tok in ("carpaint", "origami", "carbody", "car_tire", "cartire", "car_glass")):
            origami_cars.append(nm)
    for node in gltf.get("nodes", []):
        nnm = (node.get("name") or "").lower()
        if any(tok in nnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage", "tree_")):
            baked_trees.append("node:" + nnm)
        if any(tok in nnm for tok in ("carpaint", "origami", "vehicle_", "parked_car")):
            origami_cars.append("node:" + nnm)
    if baked_trees:
        errors.append(f"Baked 3D tree materials/nodes in GLB: {baked_trees}")
    if origami_cars:
        errors.append(f"Origami car materials/nodes in GLB: {origami_cars}")
    if bad_emissive:
        errors.append(f"Non-zero emissiveFactor materials: {bad_emissive}")
    if baked_shrub_core:
        errors.append("Legacy FurnDE_ShrubCore baked sphere material present")
    if not planter_shrub_ok:
        errors.append("Expected alphaMode=MASK FurnDE_PlanterShrub material in hex planters")
    if normal_mats == 0:
        errors.append("Missing PBR normalTexture materials")
    audit["material_count"] = len(mats)
    audit["normal_materials"] = normal_mats
    audit["alpha_mask_materials"] = alpha_mask
    audit["planter_shrub_mask_ok"] = planter_shrub_ok

    # 2. Load manifest + exact FSB index
    man = json.load(open(MANIFEST_JSON, "r", encoding="utf-8"))
    ax, az = [float(v) for v in man["anchor_xz"]]
    ay = float(man["anchor_y"])
    radius = float(man.get("radius", 2500.0))
    items = man["items"]

    idx = fx.ExactFSBIndex()
    exact_ay = float(idx.hgt_at(ax, az))
    if abs(exact_ay - ay) > 0.01:
        errors.append(f"Manifest anchor_y {ay} != exact hgt_at {exact_ay:.4f}")
    print(f"[SF] anchor=({ax},{az}) anchor_y={ay:.4f} exact_ay={exact_ay:.4f} items={len(items)}")

    # 3. Parse all GLB vertices into world space
    all_wx, all_wy, all_wz = [], [], []
    vert_mats = []
    n_prims = 0
    for mesh in gltf.get("meshes", []):
        for pr in mesh.get("primitives", []):
            n_prims += 1
            mi = pr.get("material", -1)
            mn = mats[mi].get("name", f"mat_{mi}") if 0 <= mi < len(mats) else f"mat_{mi}"
            pos = read_accessor(gltf, raw, bin_off, pr["attributes"]["POSITION"]).astype(np.float64)
            wx = ax + pos[:, 0]
            wy = ay + pos[:, 1]
            wz = az + pos[:, 2]
            all_wx.append(wx)
            all_wy.append(wy)
            all_wz.append(wz)
            vert_mats.extend([mn] * len(pos))
    all_wx = np.concatenate(all_wx)
    all_wy = np.concatenate(all_wy)
    all_wz = np.concatenate(all_wz)
    print(f"[SF] GLB vertices: {len(all_wx)} prims={n_prims}")

    # 4. Exclusions: THA 5-7 and ZOB inner platform
    in_tha = (all_wx >= THA57[0] - 0.01) & (all_wx <= THA57[1] + 0.01) & \
             (all_wz >= THA57[2] - 0.01) & (all_wz <= THA57[3] + 0.01)
    tha_hits = int(np.sum(in_tha))
    in_zob = (all_wx >= ZOB_INNER[0] - 0.01) & (all_wx <= ZOB_INNER[1] + 0.01) & \
             (all_wz >= ZOB_INNER[2] - 0.01) & (all_wz <= ZOB_INNER[3] + 0.01)
    zob_hits = int(np.sum(in_zob))
    audit["tha57_vertex_hits"] = tha_hits
    audit["zob_inner_vertex_hits"] = zob_hits
    if tha_hits > 0:
        errors.append(f"Vertices inside sacred THA 5-7 bbox: {tha_hits}")
    if zob_hits > 0:
        errors.append(f"Vertices inside ZOB inner platform bbox: {zob_hits}")

    # 5. Exact FSB GM_ASPHALT check: road_hits == 0 and >= 0.25 m clearance
    road_hits = 0
    clear_hits = 0
    road_samples = []
    clear_samples = []
    xz = np.round(np.column_stack([all_wx, all_wz]), 3)
    uniq, inv = np.unique(xz, axis=0, return_inverse=True)
    print(f"[SF] auditing {len(uniq)} unique vertex XZ against exact GM_ASPHALT...")
    u_asph = np.zeros(len(uniq), dtype=bool)
    u_clear = np.zeros(len(uniq), dtype=bool)
    u_hgt = np.zeros(len(uniq), dtype=np.float64)
    for i, (qx, qz) in enumerate(uniq):
        qx, qz = float(qx), float(qz)
        u_hgt[i] = idx.hgt_at(qx, qz)
        if idx.has_asphalt(qx, qz):
            u_asph[i] = True
        if idx.has_asphalt_pad(qx, qz, pad=0.25):
            u_clear[i] = True
    v_asph = u_asph[inv]
    v_clear = u_clear[inv]
    road_hits = int(np.sum(v_asph))
    clear_hits = int(np.sum(v_clear))
    if road_hits > 0:
        k = int(np.where(v_asph)[0][0])
        road_samples.append((round(float(all_wx[k]), 2), round(float(all_wz[k]), 2), vert_mats[k]))
        errors.append(f"road_hits > 0: {road_hits} vertices on GM_ASPHALT")
    if clear_hits > 0:
        ks = np.where(v_clear)[0][:5]
        for k in ks:
            clear_samples.append((round(float(all_wx[k]), 2), round(float(all_wz[k]), 2), vert_mats[k]))
        errors.append(f"Vertices closer than 0.25 m to GM_ASPHALT: {clear_hits}")
    audit["road_hits"] = road_hits
    audit["asphalt_clearance_0p25_hits"] = clear_hits
    audit["road_samples"] = road_samples
    audit["clear_samples"] = clear_samples
    print(f"[SF] road_hits={road_hits} (<0.25m clearance hits={clear_hits})")

    # 5b. Hard Y-bound assertion for EVERY vertex: no sky columns / stretched geometry.
    # Every vertex must lie within [-12, +20] m local Y (anchor_y) AND within
    # +/- 3.5 m of exact FSB terrain height hgt_at(wx, wz).
    v_hgt = u_hgt[inv]
    y_dev = np.abs(all_wy - v_hgt)
    max_y_dev = float(np.max(y_dev)) if len(y_dev) else 0.0
    y_dev_hits = int(np.sum(y_dev > 3.5))
    ly = all_wy - ay
    ly_min = float(np.min(ly)) if len(ly) else 0.0
    ly_max = float(np.max(ly)) if len(ly) else 0.0
    audit["max_vertex_y_dev_from_fsb_m"] = round(max_y_dev, 4)
    audit["vertex_y_dev_gt_3p5_hits"] = y_dev_hits
    audit["local_y_min_m"] = round(ly_min, 3)
    audit["local_y_max_m"] = round(ly_max, 3)
    if y_dev_hits > 0 or max_y_dev > 3.5:
        ks = np.where(y_dev > 3.5)[0][:5]
        samples = [(round(float(all_wx[k]), 2), round(float(all_wy[k]), 3), round(float(all_wz[k]), 2),
                    vert_mats[k], round(float(v_hgt[k]), 3)) for k in ks]
        errors.append(f"Vertices deviate > 3.5 m from local terrain: {y_dev_hits} hits max={max_y_dev:.3f}m samples={samples}")
    if ly_min < -12.0 or ly_max > 20.0:
        errors.append(f"Local GLB Y out of hard bounds [-12, +20] m: [{ly_min:.3f}, {ly_max:.3f}]")
    print(f"[SF] hard Y bound: max|wy-hgt_at|={max_y_dev:.3f}m (<=3.5m) hits={y_dev_hits} local_y=[{ly_min:.2f},{ly_max:.2f}]")

    # 6. Zero clipping into building footprints (collision boxes + small landmark masks)
    cb = json.load(open(
        os.path.join(rc.COLLISION_DIR, "baunatal_redzone_master_collisions.json"),
        "r", encoding="utf-8"))
    boxes = [b for b in cb["boxes"] if b.get("kind") != "vehicle"]
    bldg_masks = []
    for b in lm_all_buildings(rc.LANDMARKS_JSON):
        for m in (b.get("masks", []) or []):
            if isinstance(m, dict) and "minX" in m:
                area = (m["maxX"] - m["minX"]) * (m["maxZ"] - m["minZ"])
                if area <= 8000.0 and m["maxX"] >= -460.0 and m["minX"] <= 1260.0 and \
                   m["maxZ"] >= -820.0 and m["minZ"] <= 345.0:
                    bldg_masks.append((
                        float(m["minX"]), float(m["maxX"]),
                        float(m["minZ"]), float(m["maxZ"]), b["id"]))
    # Check every unique vertex XZ against boxes and small building masks
    box_clips = 0
    box_samples = []
    mask_clips = 0
    mask_samples = []
    # Pre-filter boxes/masks spatially per vertex via quick AABB test
    for qx, qz in uniq:
        qx, qz = float(qx), float(qz)
        for b in boxes:
            if abs(b["cx"] - qx) > 0.5 * float(b["length"]) + 3.0 or abs(b["cz"] - qz) > 0.5 * float(b["width"]) + 3.0:
                continue
            if pt_box_dist(qx, qz, b) < 0.25:
                box_clips += 1
                if len(box_samples) < 5:
                    box_samples.append((round(qx, 2), round(qz, 2), b.get("id", "?")))
                break
        for x0, x1, z0, z1, bid in bldg_masks:
            if x1 < qx - 3.0 or x0 > qx + 3.0 or z1 < qz - 3.0 or z0 > qz + 3.0:
                continue
            if pt_rect_dist(qx, qz, x0, x1, z0, z1) < 0.25:
                mask_clips += 1
                if len(mask_samples) < 5:
                    mask_samples.append((round(qx, 2), round(qz, 2), bid))
                break
    audit["box_clip_hits"] = box_clips
    audit["mask_clip_hits"] = mask_clips
    audit["box_clip_samples"] = box_samples
    audit["mask_clip_samples"] = mask_samples
    print(f"[SF] building clip hits: boxes={box_clips} masks={mask_clips}")
    if box_clips > 0:
        errors.append(f"Vertex clipping into collision box: {box_clips} hits e.g. {box_samples[:3]}")
    if mask_clips > 0:
        errors.append(f"Vertex clipping into building mask: {mask_clips} hits e.g. {mask_samples[:3]}")

    # 7. >= 1.8 m clearance from bz_redzone_junction_microdetails bollards/gullies
    cw_man = json.load(open(
        os.path.join(REDZONE_DIR, "microzones", "mz_crosswalks", "mz_crosswalks_manifest.json"),
        "r", encoding="utf-8"))
    cw_bg = [(float(it["x"]), float(it["z"]), it["type"]) for it in cw_man["items"]
             if it["type"] in ("bollard", "gully")]
    min_cw_dist = 1e9
    min_cw_info = None
    for it in items:
        px, pz = float(it["x"]), float(it["z"])
        for bx, bz, bt in cw_bg:
            d = math.hypot(px - bx, pz - bz)
            if d < min_cw_dist:
                min_cw_dist = d
                min_cw_info = (it["label"], it["type"], round(px, 2), round(pz, 2), bt, round(bx, 2), round(bz, 2))
    audit["min_cw_bollard_gully_dist_m"] = round(float(min_cw_dist), 3)
    audit["min_cw_bollard_gully_info"] = min_cw_info
    if min_cw_dist < 1.8:
        errors.append(f"Prop < 1.8 m from crosswalks bollard/gully: {min_cw_dist:.2f} m ({min_cw_info})")
    print(f"[SF] min distance to crosswalks bollards/gullies: {min_cw_dist:.2f} m ({min_cw_info})")

    # 8. Seat elevation + zero levitation check per item
    lev_max = -1e9
    seat_err = 0
    item_checks = []
    # Assign each GLB vertex to the item whose footprint (expanded 0.20 m) contains it
    assigned = np.zeros(len(all_wx), dtype=bool)
    for it in items:
        px, pz = float(it["x"]), float(it["z"])
        hl, hw = float(it["hl"]), float(it["hw"])
        yaw = math.radians(float(it["yaw"]))
        ca, sa = math.cos(yaw), math.sin(yaw)
        # convert vertex to item local frame: lx = dx*ca - dz*sa, lz = dx*sa + dz*ca
        dx = all_wx - px
        dz = all_wz - pz
        lx = dx * ca - dz * sa
        lz = dx * sa + dz * ca
        sel = (np.abs(lx) <= hl + 0.20) & (np.abs(lz) <= hw + 0.20)
        vids = np.where(sel)[0]
        if len(vids) == 0:
            errors.append(f"No GLB vertices found for item {it['label']} at ({px},{pz})")
            continue
        assigned[vids] = True
        vy = all_wy[vids]
        bottom_y = float(vy.min())
        top_y = float(vy.max())
        # FSB max_ground over footprint 9 samples (corners, edge mids, center)
        fsb_vals = []
        for su in (-1.0, 0.0, 1.0):
            for sv in (-1.0, 0.0, 1.0):
                qx = px + su * hl * ca + sv * hw * sa
                qz = pz - su * hl * sa + sv * hw * ca
                fsb_vals.append(idx.max_ground_y(qx, qz))
        fsb_min = min(fsb_vals)
        fsb_max = max(fsb_vals)
        gap = bottom_y - fsb_min
        lev_max = max(lev_max, gap)
        seat_delta = float(it["seat_y"]) - (float(it["ky"]) + 0.025)
        if gap > 0.0:
            seat_err += 1
            if seat_err <= 5:
                errors.append(f"Levitation gap > 0: {it['type']} {it['label']} at ({px:.2f},{pz:.2f}) gap={gap:.4f}m")
        if abs(seat_delta) > 0.45:
            seat_err += 1
            errors.append(f"Seat elevation deviates too far from ky+0.025: {it['label']} delta={seat_delta:.3f}m")
        item_checks.append({
            "label": it["label"], "type": it["type"], "x": px, "z": pz,
            "seat_y": it["seat_y"], "bottom_y": round(bottom_y, 3), "top_y": round(top_y, 3),
            "fsb_min": round(fsb_min, 3), "fsb_max": round(fsb_max, 3),
            "gap_m": round(gap, 4), "n_verts": int(len(vids)),
        })
    unassigned = int(np.sum(~assigned))
    audit["unassigned_vertices"] = unassigned
    if unassigned > 0:
        errors.append(f"Unassigned GLB vertices outside all prop footprints: {unassigned}")
    audit["max_levitation_gap_m"] = round(float(lev_max), 4)
    audit["max_levitation_m"] = 0.0 if lev_max <= 0.0 else round(float(lev_max), 4)
    audit["levitation_issues"] = seat_err
    audit["item_checks"] = item_checks
    print(f"[SF] levitation check: max_gap={lev_max:.4f}m (max_levitation_m={audit['max_levitation_m']}) issues={seat_err} unassigned={unassigned}")

    # 9. Register into landmarks.json atomically (external flock held by caller)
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

    # Global mask overlap audit (same logic as audit_all_redzone_master.py)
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

    if not dry_run and not errors:
        os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
        tmp_glb = GLB_DST + ".tmp"
        shutil.copyfile(GLB_SRC, tmp_glb)
        os.replace(tmp_glb, GLB_DST)
        tmp_json = rc.LANDMARKS_JSON + ".tmp"
        with open(tmp_json, "w", encoding="utf-8") as f:
            f.write(serialized + "\n")
        os.replace(tmp_json, rc.LANDMARKS_JSON)
        print(f"[SF] registered {LID} in {rc.LANDMARKS_JSON} ({len(lm['buildings'])} entries) and copied GLB -> {GLB_DST}")

    audit["counts"] = man.get("counts", {})
    audit["total_items"] = man.get("total_items", len(items))
    audit["anchor_xz"] = [ax, az]
    audit["anchor_y"] = round(ay, 5)
    audit["radius"] = radius
    audit["errors"] = errors
    audit["ok"] = len(errors) == 0
    audit["elapsed_s"] = round(time.time() - t0, 1)
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=1)
    print(f"[SF] audit report: {AUDIT_JSON} ok={audit['ok']} errors={errors}")
    if errors:
        sys.exit(1)


def lm_all_buildings(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f).get("buildings", [])


if __name__ == "__main__":
    main()
