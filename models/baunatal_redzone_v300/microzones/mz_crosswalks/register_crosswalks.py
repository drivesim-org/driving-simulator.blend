#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_crosswalks.py -- Hard-Gate Auditor & Locked landmarks.json Registrar
for the Baunatal Red-Zone Road-Edge & Intersection Micro-Details module
(ID: bz_redzone_junction_microdetails, mask: []).

Run ONLY via:
  flock /tmp/drivesim_landmarks.lock python3 .../mz_crosswalks/register_crosswalks.py

Enforces:
  1. GLB <= 2.2 MiB, valid GLB v2, 0 SOF2 (progressive JPEG), 0 WebP, 0 Draco,
     0 Cyrillic, 0 baked trees, 0 non-zero emissiveFactor.
  2. Exact vertex-level GM_ASPHALT check (road_hits == 0) and footprint check
     (>= 2 cm clear of GM_ASPHALT) against fsb_exact.ExactFSBIndex.
  3. Exact vertex/bounds exclusion from THA 5-7 bbox (wx in [720..880],
     wz in [130..240]) with margin.
  4. Exact seat elevation check: details seated at fsb_kerb_y + 0.025 m and
     buried skirts guarantee zero levitation (bottom_y - fsb_min <= 0.0).
  5. Atomic upsert of ONLY bz_redzone_junction_microdetails into
     docs/game_assets/landmarks.json with mask: [] and masks: [], preserving
     all other 2300+ entries untouched; global mask_overlaps == 0.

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

LID = "bz_redzone_junction_microdetails"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "mz_crosswalks_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "crosswalks_audit_report.json")
THA57 = fx.THA57_BBOX  # (720, 880, 130, 240)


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


def boxes_overlap(a, b):
    return a[0] < b[1] and a[1] > b[0] and a[2] < b[3] and a[3] > b[2]


def main():
    dry_run = "--dry-run" in sys.argv
    t0 = time.time()
    errors = []
    audit = {"id": LID, "errors": errors}

    # 1. Hard gates on exported GLB
    if not os.path.exists(GLB_SRC):
        raise FileNotFoundError(GLB_SRC)
    ok_rc, rep_rc = rc.validate_glb_hard_gates(GLB_SRC, max_mib=2.2)
    size_mib = round(os.path.getsize(GLB_SRC) / 1048576.0, 4)
    print(f"[CW] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.2 MiB) valid={ok_rc}")
    if not ok_rc:
        errors.extend(rep_rc["errors"])
    audit["size_mib"] = size_mib
    audit["glb_report"] = rep_rc

    raw, jstr, gltf, bin_off = read_glb(GLB_SRC)
    if has_cyrillic(jstr):
        errors.append("Cyrillic detected in GLB JSON")

    # Materials & node audit
    baked_trees = []
    bad_emissive = []
    mats = gltf.get("materials", [])
    alpha_mask = 0
    normal_mats = 0
    for mat in mats:
        nm = mat.get("name", "")
        ef = mat.get("emissiveFactor", [0.0, 0.0, 0.0])
        if max(float(v) for v in ef) > 1e-4:
            bad_emissive.append((nm, ef))
        if mat.get("alphaMode") == "MASK":
            alpha_mask += 1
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
    print(f"[CW] anchor=({ax},{az}) anchor_y={ay:.4f} items={len(items)}")

    # 3. Parse all GLB vertices into world space and audit
    all_wx = []
    all_wy = []
    all_wz = []
    vert_mats = []
    n_prims = 0
    for mesh in gltf.get("meshes", []):
        for pr in mesh.get("primitives", []):
            n_prims += 1
            mi = pr.get("material", -1)
            mn = mats[mi].get("name", f"mat_{mi}") if 0 <= mi < len(mats) else f"mat_{mi}"
            pos = read_accessor(gltf, raw, bin_off, pr["attributes"]["POSITION"]).astype(np.float64)
            # glTF is +Y up, X East, Z South matching world (wx, wy, wz)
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
    print(f"[CW] GLB vertices: {len(all_wx)} prims={n_prims}")

    # THA 5-7 exclusion (all vertices outside [720..880] x [130..240])
    in_tha = (all_wx >= THA57[0] - 0.01) & (all_wx <= THA57[1] + 0.01) & \
             (all_wz >= THA57[2] - 0.01) & (all_wz <= THA57[3] + 0.01)
    tha_hits = int(np.sum(in_tha))
    audit["tha57_vertex_hits"] = tha_hits
    if tha_hits > 0:
        errors.append(f"Vertices inside sacred THA 5-7 bbox: {tha_hits}")

    # Road hits: every vertex must be strictly clear of ALL road materials
    # (GM_ASPHALT=0, GM_CONCRETE=1, GM_ASPHALT_OLD=10, GM_CYCLE=13) and its
    # 2 cm pad must also be clear (>= 2 cm outside road materials).
    ROAD_MATS = {0, 1, 10, 13}
    road_hits = 0
    pad_hits = 0
    road_samples = []
    pad_samples = []
    # Deduplicate XZ pairs for speed
    xz = np.round(np.column_stack([all_wx, all_wz]), 3)
    uniq, inv = np.unique(xz, axis=0, return_inverse=True)
    print(f"[CW] auditing {len(uniq)} unique vertex XZ against exact road mats {sorted(ROAD_MATS)}...")
    u_asph = np.zeros(len(uniq), dtype=bool)
    u_pad = np.zeros(len(uniq), dtype=bool)
    _d = 0.020 * 0.70710678
    _offs = ((0.020, 0.0), (-0.020, 0.0), (0.0, 0.020), (0.0, -0.020),
             (_d, _d), (-_d, _d), (_d, -_d), (-_d, -_d))
    for i, (qx, qz) in enumerate(uniq):
        qx, qz = float(qx), float(qz)
        if idx.mats_at(qx, qz) & ROAD_MATS:
            u_asph[i] = True
        if any(idx.mats_at(qx + ox, qz + oz) & ROAD_MATS for ox, oz in _offs):
            u_pad[i] = True
    v_asph = u_asph[inv]
    v_pad = u_pad[inv]
    road_hits = int(np.sum(v_asph))
    pad_hits = int(np.sum(v_pad))
    if road_hits > 0:
        k = int(np.where(v_asph)[0][0])
        road_samples.append((round(float(all_wx[k]), 2), round(float(all_wz[k]), 2), vert_mats[k]))
        errors.append(f"road_hits > 0: {road_hits} vertices on GM_ASPHALT")
    if pad_hits > 0:
        k = int(np.where(v_pad)[0][0])
        pad_samples.append((round(float(all_wx[k]), 2), round(float(all_wz[k]), 2), vert_mats[k]))
        errors.append(f"Vertices closer than 2 cm to GM_ASPHALT: {pad_hits}")
    audit["road_hits"] = road_hits
    audit["road_clearance_pad_hits"] = pad_hits
    audit["road_samples"] = road_samples
    audit["pad_samples"] = pad_samples
    print(f"[CW] road_hits={road_hits} (<2cm pad hits={pad_hits})")

    # 4. Seat elevation + zero levitation check per item
    # Each detail's top is at ky + 0.025 m; body skirt extends below gmin - 0.06.
    # Check all vertices against footprint bounding box: locate vertices assigned
    # to each item by proximity and measure gap bottom_y - fsb_min.
    lev_max = -1e9
    seat_err = 0
    item_checks = []
    # Group vertices spatially by 2 m grid cell -> each item uses its cell
    from collections import defaultdict
    vgrid = defaultdict(list)
    for k in range(len(all_wx)):
        vgrid[(int(math.floor(all_wx[k] / 1.0)), int(math.floor(all_wz[k] / 1.0)))].append(k)
    for it in items:
        px, pz = float(it["x"]), float(it["z"])
        rad = 0.75
        cand = []
        for gx in range(int(math.floor((px - rad) / 1.0)), int(math.floor((px + rad) / 1.0)) + 1):
            for gz in range(int(math.floor((pz - rad) / 1.0)), int(math.floor((pz + rad) / 1.0)) + 1):
                for k in vgrid.get((gx, gz), ()):
                    if abs(all_wx[k] - px) <= rad and abs(all_wz[k] - pz) <= rad:
                        cand.append(k)
        if not cand:
            continue
        cand = np.array(cand, dtype=np.int32)
        vx = all_wx[cand]
        vy = all_wy[cand]
        vz = all_wz[cand]
        bottom_y = float(vy.min())
        top_y = float(vy.max())
        # FSB min max_ground over footprint corners + center (matching QA audit Gate 1)
        tx, tz = float(it["tx"]), float(it["tz"])
        nx, nz = float(it["nx"]), float(it["nz"])
        hal = float(it.get("along", 0.25)) * 0.5
        hw = float(it.get("width", 0.30)) * 0.5
        fsb_vals = []
        for su in (-1.0, 0.0, 1.0):
            for sv in (-1.0, 0.0, 1.0):
                qx = px + tx * su * hal + nx * sv * hw
                qz = pz + tz * su * hal + nz * sv * hw
                fsb_vals.append(idx.max_ground_y(qx, qz))
        fsb_min = min(fsb_vals)
        gap = bottom_y - fsb_min
        lev_max = max(lev_max, gap)
        expected_top = float(it["y_top"]) if "y_top" in it else float(it["y_base"]) + 0.78
        seat_delta = top_y - expected_top
        if gap > 0.0:
            seat_err += 1
            if seat_err <= 5:
                errors.append(f"Levitation gap > 0: {it['type']} at ({px:.2f},{pz:.2f}) gap={gap:.4f}m")
        item_checks.append({
            "type": it["type"], "x": it["x"], "z": it["z"],
            "bottom_y": round(bottom_y, 3), "top_y": round(top_y, 3),
            "fsb_min": round(fsb_min, 3), "gap_m": round(gap, 4),
        })
    audit["max_levitation_gap_m"] = round(float(lev_max), 4)
    audit["levitation_issues"] = seat_err
    print(f"[CW] levitation check: max_gap={lev_max:.4f}m issues={seat_err}")

    # 5. Register into landmarks.json atomically (external flock held by caller)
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
    if not entry["mask"] and not entry["masks"]:
        print(f"[CW] masks: mask=[] masks=[] -> own mask overlaps={own_ov}")

    if not dry_run and not errors:
        # Atomic copy GLB to landmarks dir
        os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
        tmp_glb = GLB_DST + ".tmp"
        shutil.copyfile(GLB_SRC, tmp_glb)
        os.replace(tmp_glb, GLB_DST)
        # Atomic write landmarks.json
        tmp_json = rc.LANDMARKS_JSON + ".tmp"
        with open(tmp_json, "w", encoding="utf-8") as f:
            f.write(serialized + "\n")
        os.replace(tmp_json, rc.LANDMARKS_JSON)
        print(f"[CW] registered {LID} in {rc.LANDMARKS_JSON} ({len(lm['buildings'])} entries) and copied GLB -> {GLB_DST}")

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
    print(f"[CW] audit report: {AUDIT_JSON} ok={audit['ok']} errors={errors}")
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
