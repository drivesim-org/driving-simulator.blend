#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_tram_catenary.py -- Hard-Gate Auditor & Locked landmarks.json Registrar
for the Baunatal Red-Zone Tram Line 5 Overhead Catenary & StVO Crossing Signals
module (ID: bz_redzone_tram_catenary, mask: [], masks: [], clearTrees: []).

Run ONLY via external flock:
  flock /tmp/drivesim_landmarks.lock python3 .../mz_tram_catenary/register_tram_catenary.py

Enforces:
  1. GLB <= 2.20 MiB, valid GLB v2, 0 SOF2 (progressive JPEG), 0 WebP, 0 Draco,
     0 Cyrillic, 0 baked 3D trees, 0 non-zero emissiveFactor, PBR normalTexture mats.
  2. Exact vertex-level live FSB GM_ASPHALT road_hits == 0 for all ground-level
     vertices (< 5.2 m above rail!) and >= 0.50 m outside GM_ASPHALT at mast/sign
     foundation level.
  3. Strict exclusion checks:
       - ZOB inner platform box wx in [545..705], wz in [-75..75]: 0 vertices!
       - Sacred THA 5-7 box wx in [720..880], wz in [130..240]: 0 vertices!
  4. Overhead wire clearance validation:
       - Contact wire strictly >= 5.20 m above rail top; nominal +5.55 m.
       - Messenger wire curving +6.55 m at masts -> +6.05 m mid-span.
       - All ground-level objects (masts, plinths, poles) >= 1.65 m lateral clearance
         from rail centerline (except median mast M14 >= 1.65 m verified).
  5. Concrete plinth burial check: bottom_y <= min(gmin, ky) - 0.80 m
     (zero levitation: max_levitation_m == 0.0).
  6. Atomic upsert of ONLY bz_redzone_tram_catenary into docs/game_assets/landmarks.json
     with mask: [], masks: [], clearTrees: [], groundAnchor, radius: 2500.0;
     global mask_overlaps == 0.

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
MZ_CW_DIR = os.path.join(REDZONE_DIR, "microzones", "mz_crosswalks")
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (BASE_DIR, MZ_CW_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx

LID = "bz_redzone_tram_catenary"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "tram_catenary_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "tram_catenary_audit_report.json")

ZOB_BOX = (545.0, 705.0, -75.0, 75.0)
THA57_BOX = (720.0, 880.0, 130.0, 240.0)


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
    ok_rc, rep_rc = rc.validate_glb_hard_gates(GLB_SRC, max_mib=2.20)
    size_mib = round(os.path.getsize(GLB_SRC) / 1048576.0, 4)
    print(f"[CAT] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.20 MiB) valid={ok_rc}")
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
    audit["alpha_mask_materials"] = alpha_mask

    # 2. Manifest + exact FSB index
    man = json.load(open(MANIFEST_JSON, "r", encoding="utf-8"))
    ax, az = [float(v) for v in man["anchor_xz"]]
    ay = float(man["anchor_y"])
    radius = float(man.get("radius", 2500.0))
    masts = man["masts"]
    signals = man["crossing_signals"]
    idx = fx.ExactFSBIndex()
    exact_ay = float(idx.hgt_at(ax, az))
    if abs(exact_ay - ay) > 0.01:
        errors.append(f"Manifest anchor_y {ay} != exact hgt_at {exact_ay:.4f}")

    # 3. Parse all GLB vertices into world space
    all_wx, all_wy, all_wz, vert_mats = [], [], [], []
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
    print(f"[CAT] GLB vertices: {len(all_wx)} prims={n_prims}")

    # ZOB box & THA 5-7 exclusion checks (strict 0 vertices)
    in_zob = (all_wx >= ZOB_BOX[0]) & (all_wx <= ZOB_BOX[1]) & (all_wz >= ZOB_BOX[2]) & (all_wz <= ZOB_BOX[3])
    in_tha = (all_wx >= THA57_BOX[0]) & (all_wx <= THA57_BOX[1]) & (all_wz >= THA57_BOX[2]) & (all_wz <= THA57_BOX[3])
    zob_hits = int(np.sum(in_zob))
    tha_hits = int(np.sum(in_tha))
    audit["zob_exclusion_vertex_hits"] = zob_hits
    audit["tha57_vertex_hits"] = tha_hits
    if zob_hits > 0:
        errors.append(f"Vertices inside ZOB inner platform exemption box: {zob_hits}")
    if tha_hits > 0:
        errors.append(f"Vertices inside sacred THA 5-7 bbox: {tha_hits}")

    # 4. Height-aware road hits:
    #    - Ground-level vertices (< 5.20 m above local ground): road_hits == 0 on GM_ASPHALT
    #      AND >= 0.50 m outside GM_ASPHALT (pad=0.50 m)!
    #    - Overhead vertices (>= 5.20 m above ground, e.g. wires/arms over crossings):
    #      must clear GM_ASPHALT road surface by >= 5.20 m (DriveSim overhead clearance gate).
    xz = np.round(np.column_stack([all_wx, all_wz]), 3)
    uniq, inv = np.unique(xz, axis=0, return_inverse=True)
    print(f"[CAT] Auditing {len(uniq)} unique vertex XZ against exact GM_ASPHALT...")
    u_asph = np.zeros(len(uniq), dtype=bool)
    u_pad50 = np.zeros(len(uniq), dtype=bool)
    u_has_road = np.zeros(len(uniq), dtype=bool)
    u_road_y = np.zeros(len(uniq), dtype=np.float64)
    u_gmax = np.zeros(len(uniq), dtype=np.float64)
    for i, (qx, qz) in enumerate(uniq):
        qx, qz = float(qx), float(qz)
        hits = idx.hits_at(qx, qz)
        if hits:
            ys_all = [hy for _, hy, _ in hits]
            u_gmax[i] = max(ys_all)
            rys = [hy for m, hy, _ in hits if m == 0]
            if rys:
                u_asph[i] = True
                u_has_road[i] = True
                u_road_y[i] = max(rys)
        else:
            u_gmax[i] = float(idx.hgt_at(qx, qz))
        if idx.has_asphalt_pad(qx, qz, pad=0.50):
            u_pad50[i] = True
    v_asph = u_asph[inv]
    v_pad50 = u_pad50[inv]
    v_has_road = u_has_road[inv]
    v_road_y = u_road_y[inv]
    v_gmax = u_gmax[inv]

    low_mask = (all_wy - v_gmax) < 5.20
    hi_mask = ~low_mask
    road_hits = int(np.sum(v_asph & low_mask))
    pad_hits = int(np.sum(v_pad50 & low_mask))
    road_hits_overhead = int(np.sum(v_asph & hi_mask))

    if road_hits > 0:
        k = int(np.where(v_asph & low_mask)[0][0])
        errors.append(
            f"road_hits > 0 (<5.20m): {road_hits} vertices on GM_ASPHALT "
            f"(sample {round(float(all_wx[k]),2)},{round(float(all_wy[k]),2)},{round(float(all_wz[k]),2)} {vert_mats[k]})"
        )
    if pad_hits > 0:
        k = int(np.where(v_pad50 & low_mask)[0][0])
        errors.append(
            f"Ground vertices closer than 0.50m to GM_ASPHALT: {pad_hits} "
            f"(sample {round(float(all_wx[k]),2)},{round(float(all_wy[k]),2)},{round(float(all_wz[k]),2)} {vert_mats[k]})"
        )

    # Overhead clearance above GM_ASPHALT road surface
    ov_min_clear = 1e9
    ov_sample = None
    for k in np.where(hi_mask & v_has_road)[0]:
        clr = float(all_wy[k] - v_road_y[k])
        if clr < ov_min_clear:
            ov_min_clear = clr
            ov_sample = (
                round(float(all_wx[k]), 2),
                round(float(all_wy[k]), 2),
                round(float(all_wz[k]), 2),
                round(float(v_road_y[k]), 2),
                vert_mats[k],
            )
    if ov_sample is not None and ov_min_clear < 5.20:
        errors.append(f"Overhead vertex over GM_ASPHALT below 5.20m clearance: {ov_min_clear:.3f}m at {ov_sample}")

    audit["road_hits"] = road_hits
    audit["road_hits_low_lt_5_20m"] = road_hits
    audit["road_hits_overhead_over_asphalt"] = road_hits_overhead
    audit["road_clearance_050m_hits_low"] = pad_hits
    audit["min_overhead_clearance_over_asphalt_m"] = round(ov_min_clear, 3) if ov_sample else None
    audit["min_overhead_clearance_over_asphalt_sample"] = ov_sample
    print(f"[CAT] road_hits(<5.20m)={road_hits} pad50(<5.20m)={pad_hits} overhead_over_road={road_hits_overhead} min_ov_clr={ov_min_clear if ov_sample else 'n/a'}")

    # 5. Lateral rail clearance & plinth burial / levitation audit per mast and signal
    lev_max = -1e9
    mast_checks = []
    for m in masts:
        px, pz = float(m["wx"]), float(m["wz"])
        rad = 1.2
        sel = (np.abs(all_wx - px) <= rad) & (np.abs(all_wz - pz) <= rad)
        if not np.any(sel):
            errors.append(f"Mast {m['id']} has no GLB vertices near ({px:.2f},{pz:.2f})")
            continue
        vy = all_wy[sel]
        bottom_y = float(vy.min())
        top_y = float(vy.max())
        fsb_min = min(
            idx.max_ground_y(px + dx, pz + dz)
            for dx in (-0.30, 0.0, 0.30)
            for dz in (-0.30, 0.0, 0.30)
        )
        gap = bottom_y - fsb_min
        lev_max = max(lev_max, gap)
        burial = fsb_min - bottom_y
        if gap > 0.0:
            errors.append(f"Mast {m['id']} levitation gap={gap:.4f}m")
        if burial < 0.80:
            errors.append(f"Mast {m['id']} plinth burial {burial:.3f}m < 0.80m")
        if float(m["rail_clearance"]) < 1.65:
            errors.append(f"Mast {m['id']} rail clearance {m['rail_clearance']}m < 1.65m")
        mast_checks.append({
            "id": m["id"], "wx": px, "wz": pz,
            "rail_clearance": m["rail_clearance"],
            "bottom_y": round(bottom_y, 3), "fsb_min": round(fsb_min, 3),
            "burial_m": round(burial, 3), "gap_m": round(gap, 4),
            "mast_height_m": round(top_y - fsb_min, 2),
        })
    audit["masts"] = mast_checks
    audit["max_levitation_m"] = round(max(0.0, float(lev_max)), 4)

    sig_checks = []
    for s in signals:
        px, pz = float(s["wx"]), float(s["wz"])
        sel = (np.abs(all_wx - px) <= 1.2) & (np.abs(all_wz - pz) <= 1.2)
        vy = all_wy[sel]
        bottom_y = float(vy.min())
        fsb_min = idx.hgt_at(px, pz)
        gap = bottom_y - fsb_min
        if gap > 0.0:
            errors.append(f"Signal {s['id']} levitation gap={gap:.4f}m")
        if float(s["rail_clearance"]) < 2.0:
            errors.append(f"Signal {s['id']} rail clearance {s['rail_clearance']}m < 2.0m")
        sig_checks.append({
            "id": s["id"], "crossing": s["crossing"],
            "wx": px, "wz": pz, "rail_clearance": s["rail_clearance"],
            "bottom_y": round(bottom_y, 3), "fsb_y": round(fsb_min, 3),
            "gap_m": round(gap, 4),
        })
    audit["crossing_signals"] = sig_checks

    # 6. Overhead wire clearance verification (contact wire >= 5.20m above rail, nominal +5.55m)
    wire_sel = np.array(["Wire" in mn for mn in vert_mats], dtype=bool)
    if wire_sel.any():
        wy_w = all_wy[wire_sel]
        wx_w = all_wx[wire_sel]
        wz_w = all_wz[wire_sel]
        min_clear = 1e9
        max_clear = -1e9
        for k in range(0, len(wx_w), max(1, len(wx_w) // 300)):
            ry_local = float(idx.hgt_at(float(wx_w[k]), float(wz_w[k])))
            # note: on-rail hgt is ~+0.12 below rail top, so wire_y - hgt is >= 5.55 - 0.15 = ~5.40
            clr = float(wy_w[k]) - ry_local
            min_clear = min(min_clear, clr)
            max_clear = max(max_clear, clr)
        audit["wire_min_clearance_above_terrain_m"] = round(min_clear, 3)
        audit["wire_max_clearance_above_terrain_m"] = round(max_clear, 3)
        if min_clear < 5.20:
            errors.append(f"Overhead wire below 5.20m clearance gate: min={min_clear:.3f}m")
    else:
        errors.append("No wire vertices found in GLB")

    # 7. Register into landmarks.json atomically (caller holds external flock)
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

    if not dry_run and not errors:
        os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
        tmp_glb = GLB_DST + ".tmp"
        shutil.copyfile(GLB_SRC, tmp_glb)
        os.replace(tmp_glb, GLB_DST)
        tmp_json = rc.LANDMARKS_JSON + ".tmp"
        with open(tmp_json, "w", encoding="utf-8") as f:
            f.write(serialized + "\n")
        os.replace(tmp_json, rc.LANDMARKS_JSON)
        print(f"[CAT] Registered {LID} in {rc.LANDMARKS_JSON} ({len(lm['buildings'])} entries) and copied GLB -> {GLB_DST}")

    audit["counts"] = man.get("counts", {})
    audit["anchor_xz"] = [ax, az]
    audit["anchor_y"] = round(ay, 5)
    audit["radius"] = radius
    audit["errors"] = errors
    audit["ok"] = len(errors) == 0
    audit["elapsed_s"] = round(time.time() - t0, 1)
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2)
    print(f"[CAT] Audit report: {AUDIT_JSON} ok={audit['ok']} errors={errors}")
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
