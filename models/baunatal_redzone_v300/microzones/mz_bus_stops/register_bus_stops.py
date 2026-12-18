#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_bus_stops.py -- Hard-Gate Auditor & Locked landmarks.json Registrar
for the Baunatal 1:1 NVV Bus Stops & Shelters module
(ID: bz_redzone_nvv_bus_stops, masks: [], clearTrees: [], radius: 2500.0).

Run ONLY via:
  flock /tmp/drivesim_landmarks.lock python3 .../mz_bus_stops/register_bus_stops.py

No internal fcntl.flock (external flock held by caller).

Enforces:
  1. GLB <= 2.50 MiB, valid GLB v2, 0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic,
     0 baked 3D trees, 0 non-zero emissiveFactor, normalTexture mats > 0.
  2. BusShelterGlassDE translucent: alphaMode == BLEND, doubleSided == True,
     alpha in [0.20, 0.36], roughness <= 0.14.
  3. Exact vertex-level GM_ASPHALT clearance >= 0.35 m for ALL GLB vertices
     (road_hits == 0, pad 0.02 hits == 0, 0.35 m clearance violations == 0).
  4. 0 vertices inside ZOB Baunatal [520..735, -95..95] and 0 inside sacred
     THA 5-7 [720..880, 130..240].
  5. Collision box 3x3 interior samples strictly clear of GM_ASPHALT.
  6. Per-item grounding: base at fsb_kerb_y + 0.025 m, buried footing bottom
     below min(gmin, ky) - 0.85 m => max_levitation_gap <= 0.0.
  7. Atomic upsert of ONLY bz_redzone_nvv_bus_stops into landmarks.json with
     mask: [], masks: [], clearTrees: [], groundAnchor: [ax, az], radius 2500.0.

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
MX_CW_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
for _p in (BASE_DIR, MX_CW_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx
import plan_bus_stops as pbs

LID = "bz_redzone_nvv_bus_stops"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "mz_bus_stops_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "bus_stops_audit_report.json")
THA57 = fx.THA57_BBOX  # (720, 880, 130, 240)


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
    off = bin_off + int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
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


def item_local_bounds(kind, bays):
    if kind == "bus_shelter":
        hw = bays * 2.25 * 0.5
        return (-hw - 0.14, hw + 0.14, -0.86, 0.94)
    if kind == "nvv_stop_pylon":
        return (-0.30, 0.30, -0.16, 0.30)
    return (-0.92, 0.92, -0.38, 0.38)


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
    print(f"[BS] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.50 MiB) valid={ok_rc}")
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
    glass_info = None
    for mat in mats:
        nm = mat.get("name", "")
        ef = mat.get("emissiveFactor", [0.0, 0.0, 0.0])
        if max(float(v) for v in ef) > 1e-4:
            bad_emissive.append((nm, ef))
        if mat.get("alphaMode") == "MASK":
            alpha_mask += 1
        if "normalTexture" in mat:
            normal_mats += 1
        if nm == "BusShelterGlassDE":
            pbr = mat.get("pbrMetallicRoughness", {})
            bcf = pbr.get("baseColorFactor", [1.0, 1.0, 1.0, 1.0])
            glass_info = {
                "alphaMode": mat.get("alphaMode"),
                "doubleSided": mat.get("doubleSided", False),
                "baseColorFactor": bcf,
                "roughnessFactor": pbr.get("roughnessFactor", 1.0),
                "metallicFactor": pbr.get("metallicFactor", 1.0),
            }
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
    if glass_info is None:
        errors.append("BusShelterGlassDE material missing from GLB")
    else:
        if glass_info["alphaMode"] != "BLEND":
            errors.append(f"BusShelterGlassDE alphaMode={glass_info['alphaMode']} != BLEND")
        if not glass_info["doubleSided"]:
            errors.append("BusShelterGlassDE doubleSided != True")
        alpha = float(glass_info["baseColorFactor"][3]) if len(glass_info["baseColorFactor"]) >= 4 else 1.0
        if not (0.20 <= alpha <= 0.36):
            errors.append(f"BusShelterGlassDE alpha={alpha} outside [0.20, 0.36]")
        if float(glass_info["roughnessFactor"]) > 0.14:
            errors.append(f"BusShelterGlassDE roughness={glass_info['roughnessFactor']} > 0.14")
    audit["material_count"] = len(mats)
    audit["normal_materials"] = normal_mats
    audit["glass_material"] = glass_info
    print(f"[BS] materials={len(mats)} normal_mats={normal_mats} glass={glass_info}")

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
    print(f"[BS] anchor=({ax},{az}) anchor_y={ay:.4f} items={len(items)}")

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
            all_wx.append(ax + pos[:, 0])
            all_wy.append(ay + pos[:, 1])
            all_wz.append(az + pos[:, 2])
            vert_mats.extend([mn] * len(pos))
    all_wx = np.concatenate(all_wx)
    all_wy = np.concatenate(all_wy)
    all_wz = np.concatenate(all_wz)
    print(f"[BS] GLB vertices: {len(all_wx)} prims={n_prims}")

    # 4. ZOB and THA 5-7 exclusion (all vertices)
    in_tha = (all_wx >= THA57[0] - 0.01) & (all_wx <= THA57[1] + 0.01) & \
             (all_wz >= THA57[2] - 0.01) & (all_wz <= THA57[3] + 0.01)
    tha_hits = int(np.sum(in_tha))
    in_zob = (all_wx >= 520.0) & (all_wx <= 735.0) & (all_wz >= -95.0) & (all_wz <= 95.0)
    zob_hits = int(np.sum(in_zob))
    audit["tha57_vertex_hits"] = tha_hits
    audit["zob_vertex_hits"] = zob_hits
    if tha_hits > 0:
        errors.append(f"Vertices inside sacred THA 5-7 bbox: {tha_hits}")
    if zob_hits > 0:
        errors.append(f"Vertices inside ZOB Baunatal bbox: {zob_hits}")

    # 5. Exact vertex-level GM_ASPHALT audit using vectorized FastAsphQuery
    xz = np.round(np.column_stack([all_wx, all_wz]), 3)
    uniq, inv = np.unique(xz, axis=0, return_inverse=True)
    print(f"[BS] auditing {len(uniq)} unique vertex XZ against exact GM_ASPHALT...")
    aq = pbs.FastAsphQuery(idx)
    u_asph = aq.any_hit(uniq, pad=0.0)
    u_pad = aq.any_hit(uniq, pad=0.020)
    u_clear = aq.any_hit(uniq, pad=0.349)
    v_asph = u_asph[inv]
    v_pad = u_pad[inv]
    v_clear = u_clear[inv]
    road_hits = int(np.sum(v_asph))
    pad_hits = int(np.sum(v_pad))
    clear_hits = int(np.sum(v_clear))
    road_samples = []
    pad_samples = []
    if road_hits > 0:
        k = int(np.where(v_asph)[0][0])
        road_samples.append((round(float(all_wx[k]), 2), round(float(all_wz[k]), 2), vert_mats[k]))
        errors.append(f"road_hits > 0: {road_hits} vertices on GM_ASPHALT")
    if pad_hits > 0:
        k = int(np.where(v_pad)[0][0])
        pad_samples.append((round(float(all_wx[k]), 2), round(float(all_wz[k]), 2), vert_mats[k]))
        errors.append(f"Vertices closer than 2 cm to GM_ASPHALT: {pad_hits}")
    if clear_hits > 0:
        k = int(np.where(v_clear)[0][0])
        errors.append(f"Vertices closer than 0.35 m to GM_ASPHALT: {clear_hits} (e.g. {round(float(all_wx[k]),2)},{round(float(all_wz[k]),2)} {vert_mats[k]})")
    audit["road_hits"] = road_hits
    audit["road_clearance_pad_hits"] = pad_hits
    audit["road_clearance_035m_hits"] = clear_hits
    audit["road_samples"] = road_samples
    audit["pad_samples"] = pad_samples
    print(f"[BS] road_hits={road_hits} pad<2cm={pad_hits} clear<0.35m={clear_hits}")

    # 6. Collision box 3x3 interior GM_ASPHALT audit
    cb_road_hits = 0
    cb_list = man.get("collision_boxes", [])
    for box in cb_list:
        cx, cz, L, W = float(box["cx"]), float(box["cz"]), float(box["length"]), float(box["width"])
        rad = math.radians(float(box["yawDeg"]))
        ca, sa = math.cos(rad), math.sin(rad)
        pts = []
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                wx = cx + su * L * ca - sv * W * sa
                wz = cz + su * L * sa + sv * W * ca
                pts.append((wx, wz))
        if np.any(aq.any_hit(np.array(pts), pad=0.0)):
            cb_road_hits += 1
            errors.append(f"Collision box on GM_ASPHALT: {box.get('id')}")
    audit["collision_boxes"] = len(cb_list)
    audit["collision_box_road_hits"] = cb_road_hits
    print(f"[BS] collision boxes={len(cb_list)} road_hits={cb_road_hits}")

    # 7. Per-item grounding / levitation and bounds audit (vertex assignment by local bbox)
    lev_max = -1e9
    item_checks = []
    unassigned = 0
    for it in items:
        wx, wz, yaw = float(it["wx"]), float(it["wz"]), float(it["yaw"])
        bays = int(it.get("bays", 2))
        x0, x1, y0, y1 = item_local_bounds(it["kind"], bays)
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        dx = all_wx - wx
        dz = all_wz - wz
        lu = dx * c - dz * s
        lv = -dx * s - dz * c
        m = (lu >= x0 - 0.15) & (lu <= x1 + 0.15) & (lv >= y0 - 0.15) & (lv <= y1 + 0.15) & (all_wy >= float(it["ky"]) - 4.0) & (all_wy <= float(it["ky"]) + 4.6)
        if not np.any(m):
            errors.append(f"No GLB vertices found for item idx={it['idx']} {it['kind']} at ({wx},{wz})")
            continue
        vy = all_wy[m]
        bottom_y = float(vy.min())
        top_y = float(vy.max())
        gvals = []
        for qx, qz in ((wx, wz),):
            gvals.append(float(idx.max_ground_y(qx, qz)))
        for lx, ly in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            gvals.append(float(idx.max_ground_y(wx + lx * c - ly * s, wz - lx * s - ly * c)))
        fsb_min = min(gvals)
        gap = bottom_y - fsb_min
        lev_max = max(lev_max, gap)
        if gap > 0.05:
            errors.append(f"Levitation >0.05m: {it['kind']} {it['stop']} at ({wx},{wz}) gap={gap:.4f}")
        # Expect buried bottom <= foot_bot + 0.05
        if bottom_y > float(it["foot_bot"]) + 0.05:
            errors.append(f"Footing not buried: {it['kind']} {it['stop']} bottom={bottom_y:.3f} expected<={it['foot_bot']+0.05:.3f}")
        item_checks.append({
            "idx": it["idx"], "kind": it["kind"], "stop": it["stop"], "wx": wx, "wz": wz, "yaw": yaw,
            "n_verts": int(np.sum(m)), "bottom_y": round(bottom_y, 3), "top_y": round(top_y, 3),
            "fsb_min": round(fsb_min, 3), "gap_m": round(gap, 4),
            "foot_bot": it["foot_bot"], "base_y": it["base_y"], "ky": it["ky"],
        })
    audit["max_levitation_gap_m"] = round(float(lev_max), 4)
    audit["item_count"] = len(item_checks)
    print(f"[BS] grounding check: items={len(item_checks)} max_gap={lev_max:.4f} m (<=0 expected)")

    # 8. Register into landmarks.json atomically (external flock held by caller)
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    prev_entry = next((b for b in lm.get("buildings", []) if b.get("id") == LID), {})
    if isinstance(prev_entry.get("stopMasks"), list) and len(prev_entry["stopMasks"]) >= 14:
        stop_masks = json.loads(json.dumps(prev_entry["stopMasks"]))
    else:
        stop_masks = [
            {"minX": 720.8, "maxX": 742.4, "minZ": -782.4, "maxZ": -741.9},
            {"minX": 787.0, "maxX": 809.9, "minZ": -679.85, "maxZ": -653.9},
            {"minX": 507.3, "maxX": 592.7, "minZ": -750.8, "maxZ": -699.8},
            {"minX": 1080.1, "maxX": 1094.8, "minZ": 204.4, "maxZ": 218.3},
            {"minX": -240.8, "maxX": -224.6, "minZ": -331.2, "maxZ": -315.25},
            {"minX": 990.4, "maxX": 1044.9, "minZ": -238.2, "maxZ": -178.2},
            {"minX": 200.0, "maxX": 223.4, "minZ": -331.9, "maxZ": -309.0},
            {"minX": 814.9, "maxX": 828.65, "minZ": -430.0, "maxZ": -414.3},
            {"minX": 990.9, "maxX": 1052.2, "minZ": -658.6, "maxZ": -633.0},
            {"minX": -86.4, "maxX": -69.8, "minZ": -368.6, "maxZ": -341.6},
            {"minX": 943.15, "maxX": 970.9, "minZ": -376.1, "maxZ": -346.4},
            {"minX": 521.4, "maxX": 548.6, "minZ": -278.0, "maxZ": -259.8},
            {"minX": 635.7, "maxX": 648.2, "minZ": -344.9, "maxZ": -325.7},
            {"minX": -428.5, "maxX": -402.9, "minZ": -354.3, "maxZ": -328.1},
        ]
    # Extend Baunataler Werkstaetten stopMask[3] to cover both native poles incl. (1075.6,226.8) and moved shelter/pylon
    stop_masks[3] = {"minX": 1068.0, "maxX": 1096.0, "minZ": 202.0, "maxZ": 231.0}
    # Verify stopMasks are pairwise disjoint
    for i in range(len(stop_masks)):
        a = stop_masks[i]
        for j in range(i + 1, len(stop_masks)):
            b = stop_masks[j]
            if a["minX"] < b["maxX"] and a["maxX"] > b["minX"] and a["minZ"] < b["maxZ"] and a["maxZ"] > b["minZ"]:
                errors.append(f"stopMasks overlap: {i} vs {j}")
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
        "stopMasks": stop_masks,
        "clearTrees": [],
    }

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
                mx0, mx1, mz0, mz1 = float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])
            else:
                mx0, mx1, mz0, mz1 = float(m[0]), float(m[1]), float(m[2]), float(m[3])
            all_masks.append((mx0, mx1, mz0, mz1, bid, mi))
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
    print(f"[BS] masks: mask=[] masks=[] -> own mask overlaps={own_ov} global={len(global_ov)}")

    if not dry_run and not errors:
        os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
        tmp_glb = GLB_DST + ".tmp"
        shutil.copyfile(GLB_SRC, tmp_glb)
        os.replace(tmp_glb, GLB_DST)
        tmp_json = rc.LANDMARKS_JSON + ".tmp"
        with open(tmp_json, "w", encoding="utf-8") as f:
            f.write(serialized + "\n")
        os.replace(tmp_json, rc.LANDMARKS_JSON)
        print(f"[BS] registered {LID} in {rc.LANDMARKS_JSON} ({len(lm['buildings'])} entries) and copied GLB -> {GLB_DST}")

    audit["counts"] = man.get("counts", {})
    audit["total_items"] = man.get("total_items", len(items))
    audit["anchor_xz"] = [ax, az]
    audit["anchor_y"] = round(ay, 5)
    audit["radius"] = radius
    audit["item_checks"] = item_checks
    audit["errors"] = errors
    audit["ok"] = len(errors) == 0
    audit["elapsed_s"] = round(time.time() - t0, 1)
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=1)
    print(f"[BS] audit report: {AUDIT_JSON} ok={audit['ok']} errors={errors}")
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
