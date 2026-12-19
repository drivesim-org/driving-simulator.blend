#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_shopfronts.py -- Hard-Gate Auditor & landmarks.json Registrar for
Baunatal Commercial Plazas, Supermarket Cart Shelters & Civic Forecourts
(bz_redzone_shopfronts_plazas).

Run ONLY via external flock (NO internal fcntl.flock):
  flock /tmp/drivesim_landmarks.lock python3 register_shopfronts.py

Enforces:
  1. GLB <= 2.20 MiB, valid GLB v2, 0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic,
     0 baked trees, 0 non-zero emissiveFactor, SF_PolycarbDE alphaMode=BLEND
     & doubleSided=True, >= 3 PBR normalTexture materials, baseline PNG/SOF0 JPEG.
  2. Exact vertex-level GM_ASPHALT check: road_hits == 0 and >= 0.50 m clear
     of GM_ASPHALT (all vertices).
  3. Exact RedZoneMask containment for all 45 items.
  4. Strict exclusion from sacred THA 5-7 bbox (wx [720..880], wz [130..240]):
     0 vertex hits.
  5. Strict exclusion from ZOB inner platform (wx [545..705], wz [-75..75]):
     0 vertex hits.
  6. Zero FSB building occupancy overlap on all vertices.
  7. >= 0.50 m clearance from existing RedZone landmark GLB ground footprints.
  8. Grounding / levitation check from actual GLB vertices per item:
     bottom_y - fsb_min <= 0.0 (footings buried -0.95 m below min(gmin, ky))
     => max_levitation_m == 0.0.
  9. Atomic upsert of ONLY bz_redzone_shopfronts_plazas into landmarks.json
     with masks: [], clearTrees: [], groundAnchor, radius: 2500.0; global
     mask_overlaps == 0.

Strictly ASCII / English identifiers and JSON output (zero Cyrillic).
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
MICROZONES_DIR = os.path.dirname(BASE_DIR)
REDZONE_DIR = os.path.dirname(MICROZONES_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MZ_WF = os.path.join(MICROZONES_DIR, "mz_wayfinding")
for _p in (os.path.join(MICROZONES_DIR, "mz_street_furniture"), MZ_WF, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx

LID = "bz_redzone_shopfronts_plazas"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "shopfronts_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "shopfronts_audit_report.json")
BLDG_NPZ = os.path.join(MZ_WF, "fsb_bldg_occ.npz")
BLDG_JSON = os.path.join(MZ_WF, "fsb_bldg_occ.json")
THA57 = (720.0, 880.0, 130.0, 240.0)
ZOB_INNER = (545.0, 705.0, -75.0, 75.0)


def read_glb(path):
    raw = open(path, "rb").read()
    assert len(raw) >= 20 and raw[:4] == b"glTF", f"Invalid GLB: {path}"
    jlen = struct.unpack_from("<I", raw, 12)[0]
    jstr = raw[20 : 20 + jlen].decode("utf-8", errors="replace")
    gltf = json.loads(jstr)
    bin_off = 20 + jlen + 8
    return raw, jstr, gltf, bin_off


def read_accessor(gltf, raw, bin_off, acc_idx):
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    ctype = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[acc["componentType"]]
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

    # 1. Hard gates on exported GLB (max 2.20 MiB)
    if not os.path.exists(GLB_SRC):
        raise FileNotFoundError(GLB_SRC)
    ok_rc, rep_rc = rc.validate_glb_hard_gates(GLB_SRC, max_mib=2.20)
    size_mib = round(os.path.getsize(GLB_SRC) / 1048576.0, 4)
    print(f"[SF] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.20 MiB) valid={ok_rc}", flush=True)
    if not ok_rc:
        errors.extend(rep_rc["errors"])
    audit["size_mib"] = size_mib
    audit["glb_report"] = rep_rc

    raw, jstr, gltf, bin_off = read_glb(GLB_SRC)
    if has_cyrillic(jstr):
        errors.append("Cyrillic detected in GLB JSON")

    mats = gltf.get("materials", [])
    bad_emissive = []
    baked_trees = []
    normal_mats = 0
    polycarb_ok = False
    for mat in mats:
        nm = mat.get("name", "")
        ef = mat.get("emissiveFactor", [0.0, 0.0, 0.0])
        if max(float(v) for v in ef) > 1e-4:
            bad_emissive.append((nm, ef))
        if "normalTexture" in mat:
            normal_mats += 1
        if nm == "SF_PolycarbDE":
            polycarb_ok = (mat.get("alphaMode") == "BLEND" and mat.get("doubleSided") is True)
        lnm = nm.lower()
        if any(tok in lnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage", "tree_trunk", "treebark", "foliage")):
            baked_trees.append(nm)
    for node in gltf.get("nodes", []):
        nnm = (node.get("name") or "").lower()
        if any(tok in nnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage", "tree_")):
            baked_trees.append("node:" + nnm)
    if baked_trees:
        errors.append(f"Baked 3D tree materials/nodes: {baked_trees}")
    if bad_emissive:
        errors.append(f"Non-zero emissiveFactor materials: {bad_emissive}")
    if not polycarb_ok:
        errors.append("SF_PolycarbDE missing alphaMode=BLEND or doubleSided=True")
    if normal_mats < 3:
        errors.append(f"Expected >= 3 PBR normalTexture materials, got {normal_mats}")
    audit["material_count"] = len(mats)
    audit["image_count"] = len(gltf.get("images", []))
    audit["normal_materials"] = normal_mats
    audit["polycarb_blend_doublesided"] = polycarb_ok

    # 2. Load manifest + exact FSB index + occupancy + furniture
    man = json.load(open(MANIFEST_JSON, "r", encoding="utf-8"))
    ax, az = [float(v) for v in man["anchor_xz"]]
    ay = float(man["anchor_y"])
    radius = float(man.get("radius", 2500.0))
    items = man["items"]

    idx = fx.ExactFSBIndex()
    mask = rc.RedZoneMask()
    exact_ay = float(idx.hgt_at(ax, az))
    if abs(exact_ay - ay) > 0.01:
        errors.append(f"Anchor y {ay} != exact hgt_at {exact_ay:.4f}")

    occ_data = np.load(BLDG_NPZ)["occ"]
    occ_meta = json.load(open(BLDG_JSON, "r", encoding="utf-8"))
    ox0, oz0, ores = float(occ_meta["x0"]), float(occ_meta["z0"]), float(occ_meta["res"])
    onz, onx = occ_data.shape

    def bldg_hit(wx, wz):
        ix = int(math.floor((wx - ox0) / ores))
        iz = int(math.floor((wz - oz0) / ores))
        return bool(occ_data[iz, ix]) if (0 <= ix < onx and 0 <= iz < onz) else False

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
    audit["vertices"] = int(len(all_wx))
    audit["primitives"] = n_prims
    print(f"[SF] GLB vertices={len(all_wx)} prims={n_prims} items={len(items)}", flush=True)

    # 4. THA 5-7 & ZOB inner exclusion
    in_tha = (all_wx >= THA57[0] - 0.01) & (all_wx <= THA57[1] + 0.01) & \
             (all_wz >= THA57[2] - 0.01) & (all_wz <= THA57[3] + 0.01)
    in_zob = (all_wx >= ZOB_INNER[0] - 0.01) & (all_wx <= ZOB_INNER[1] + 0.01) & \
             (all_wz >= ZOB_INNER[2] - 0.01) & (all_wz <= ZOB_INNER[3] + 0.01)
    tha_hits = int(np.sum(in_tha))
    zob_hits = int(np.sum(in_zob))
    audit["tha57_vertex_hits"] = tha_hits
    audit["zob_inner_vertex_hits"] = zob_hits
    if tha_hits > 0:
        errors.append(f"Vertices inside sacred THA 5-7 bbox: {tha_hits}")
    if zob_hits > 0:
        errors.append(f"Vertices inside ZOB inner platform: {zob_hits}")

    # 5. Exact ROAD_MATS check ({GM_ASPHALT, GM_CONCRETE, GM_ASPHALT_OLD, GM_CYCLE} = 0/1/10/13)
    #    road_hits == 0 and >= 0.50 m outside any road-material triangle.
    ROAD_MATS = (0, 1, 10, 13)

    def _road_at(qx, qz):
        return any(m in ROAD_MATS for m, _y, _t in idx.hits_at(qx, qz, eps=1e-4))

    xz = np.round(np.column_stack([all_wx, all_wz]), 3)
    uniq, inv = np.unique(xz, axis=0, return_inverse=True)
    u_asph = np.zeros(len(uniq), dtype=bool)
    u_pad50 = np.zeros(len(uniq), dtype=bool)
    for i, (qx, qz) in enumerate(uniq):
        qx, qz = float(qx), float(qz)
        if _road_at(qx, qz):
            u_asph[i] = True
        pad = 0.50
        d = pad * 0.70710678
        for ox, oz in (
            (0.0, 0.0), (pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
            (d, d), (-d, d), (d, -d), (-d, -d),
        ):
            if _road_at(qx + ox, qz + oz):
                u_pad50[i] = True
                break
    v_asph = u_asph[inv]
    v_pad50 = u_pad50[inv]
    road_hits = int(np.sum(v_asph))
    pad50_hits = int(np.sum(v_pad50))
    audit["road_hits"] = road_hits
    audit["road_clearance_pad50_hits"] = pad50_hits
    if road_hits > 0:
        k = int(np.where(v_asph)[0][0])
        errors.append(f"road_hits={road_hits} on road mats 0/1/10/13, sample=({all_wx[k]:.2f},{all_wz[k]:.2f},{vert_mats[k]})")
    if pad50_hits > 0:
        k = int(np.where(v_pad50)[0][0])
        errors.append(f"Vertices < 0.50m from road mats 0/1/10/13: {pad50_hits}, sample=({all_wx[k]:.2f},{all_wz[k]:.2f},{vert_mats[k]})")
    print(f"[SF] road_hits={road_hits} pad50_hits={pad50_hits} tha57_hits={tha_hits} zob_hits={zob_hits}", flush=True)

    # 6. RedZoneMask containment & FSB bldg overlap on all vertices
    mask_out = 0
    bldg_out = 0
    mask_bad_samples = []
    for k in range(len(uniq)):
        qx, qz = float(uniq[k, 0]), float(uniq[k, 1])
        if not mask.contains(qx, qz, margin_px=0):
            mask_out += 1
            if len(mask_bad_samples) < 6:
                mask_bad_samples.append((round(qx, 2), round(qz, 2)))
        if bldg_hit(qx, qz):
            bldg_out += 1
    audit["mask_outside_vertices"] = mask_out
    audit["bldg_overlap_vertices"] = bldg_out
    if mask_out > 0:
        errors.append(f"Vertices outside RedZoneMask: {mask_out}, samples={mask_bad_samples}")
    if bldg_out > 0:
        errors.append(f"Vertices on FSB building footprint: {bldg_out}")

    # 7. Per-item grounding check + existing GLB clearance in context
    lm_live = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    near_glbs = []
    for b in lm_live.get("buildings", []):
        bid = b.get("id", "")
        if bid == LID: continue
        if "_tree_" in bid or "tree_" in bid.lower(): continue
        if not bid.startswith(("bz_", "zob_", "uf", "baunatal_", "theodor_heuss_allee_")): continue
        rel = b.get("glb") or f"landmarks/{bid}.glb"
        p = os.path.join(rc.LANDMARKS_DIR, os.path.basename(rel))
        if not os.path.exists(p): p = os.path.join(rc.LANDMARKS_DIR, f"{bid}.glb")
        if not os.path.exists(p): continue
        ex, ez = float(b.get("x", 0.0)), float(b.get("z", 0.0))
        if not any(math.hypot(float(it["x"]) - ex, float(it["z"]) - ez) < 240.0 for it in items):
            continue
        try:
            rawb = open(p, "rb").read()
            jlenb = struct.unpack_from("<I", rawb, 12)[0]
            gb = json.loads(rawb[20 : 20 + jlenb].decode("utf-8", "replace"))
            binb = 20 + jlenb + 8
            sc = float(b.get("scale", 1.0))
            yaw = math.radians(float(b.get("yawDeg", 0.0)))
            ca, sa = math.cos(yaw), math.sin(yaw)
            for m in gb.get("meshes", []):
                for pr in m.get("primitives", []):
                    acc = gb["accessors"][pr["attributes"]["POSITION"]]
                    bv = gb["bufferViews"][acc["bufferView"]]
                    off = binb + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
                    cnt = int(acc["count"])
                    arr = np.frombuffer(rawb, dtype=np.float32, count=cnt * 3, offset=off).reshape(-1, 3)
                    sel = (arr[:, 1] > -0.5) & (arr[:, 1] < 26.0)
                    if not np.any(sel): continue
                    lx = arr[sel, 0] * sc; lz = arr[sel, 2] * sc
                    near_glbs.append(np.column_stack([ex + lx * ca + lz * sa, ez - lx * sa + lz * ca]))
        except Exception:
            pass
    glb_ctx = np.vstack(near_glbs) if near_glbs else np.zeros((0, 2))
    print(f"[SF] context GLB footprint verts near items: {len(glb_ctx)}", flush=True)

    lev_max_gap = -1e9
    lev_issues = 0
    glb_clear_min = 99.0
    item_reports = []
    for it in items:
        px, pz = float(it["x"]), float(it["z"])
        yaw = float(it.get("yaw", 0.0))
        L, W = float(it["L"]), float(it["W"])
        rad = math.radians(yaw); ux, uz = math.cos(rad), math.sin(rad); vx, vz = -uz, ux
        margin = 1.65 if it["kind"] == "flagpole" else 1.35
        near = (np.abs(all_wx - px) <= L * 0.5 + margin) & (np.abs(all_wz - pz) <= W * 0.5 + margin) & \
               (np.abs(all_wx - px) <= 3.0) & (np.abs(all_wz - pz) <= 3.0)
        if not np.any(near):
            errors.append(f"No GLB vertices found near item {it['id']}")
            continue
        vy = all_wy[near]
        fsb_vals = []
        for su in (-0.5, 0.0, 0.5):
            for sv in (-0.5, 0.0, 0.5):
                qx = px + ux * su * L + vx * sv * W
                qz = pz + uz * su * L + vz * sv * W
                fsb_vals.append(idx.max_ground_y(qx, qz))
                ky, _, _ = idx.kerb_verge_y(qx, qz)
                fsb_vals.append(ky)
        fsb_min = min(fsb_vals)
        bottom_y = float(vy.min())
        gap = bottom_y - fsb_min
        lev_max_gap = max(lev_max_gap, gap)
        if gap > 1e-4:
            lev_issues += 1
            errors.append(f"Levitation gap > 0 on {it['id']}: gap={gap:.4f}m")

        dglb = 99.0
        if len(glb_ctx):
            selc = (np.abs(glb_ctx[:, 0] - px) <= 12.0) & (np.abs(glb_ctx[:, 1] - pz) <= 12.0)
            if np.any(selc):
                sub = glb_ctx[selc]
                du = np.abs((sub[:, 0] - px) * ux + (sub[:, 1] - pz) * uz) - 0.5 * L
                dv = np.abs((sub[:, 0] - px) * vx + (sub[:, 1] - pz) * vz) - 0.5 * W
                dist = np.where((du <= 0) & (dv <= 0), 0.0, np.hypot(np.maximum(du, 0.0), np.maximum(dv, 0.0)))
                dist = np.where((du <= 0) & (dv > 0), dv, dist)
                dist = np.where((dv <= 0) & (du > 0), du, dist)
                dglb = float(dist.min())
        glb_clear_min = min(glb_clear_min, dglb)
        if dglb < 0.50:
            errors.append(f"Existing GLB clearance < 0.50 m on {it['id']}: {dglb:.3f}m")

        item_reports.append({
            "id": it["id"], "kind": it["kind"], "x": round(px, 2), "z": round(pz, 2),
            "bottom_y": round(bottom_y, 3), "fsb_min": round(fsb_min, 3),
            "levitation_gap_m": round(gap, 4), "d_ctx_glb_m": round(dglb, 2),
        })

    audit["max_levitation_gap_raw_m"] = round(float(lev_max_gap), 4)
    audit["max_levitation_m"] = round(float(max(0.0, lev_max_gap)), 4)
    audit["levitation_issues"] = lev_issues
    audit["min_context_glb_clearance_m"] = round(float(glb_clear_min), 3)
    print(
        f"[SF] grounding: max_gap={lev_max_gap:.4f}m issues={lev_issues} "
        f"max_levitation_m={audit['max_levitation_m']:.4f} "
        f"min_ctx_glb_clear={glb_clear_min:.2f}m",
        flush=True,
    )

    # 8. Register into landmarks.json atomically (external flock held by caller; NO internal fcntl.flock)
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
    kept = [b for b in lm.get("buildings", []) if b.get("id") != LID]
    lm["buildings"] = kept + [entry]
    serialized = json.dumps(lm, indent=2, ensure_ascii=True)
    if has_cyrillic(serialized):
        errors.append("Cyrillic detected in landmarks.json serialization")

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
    if own_ov > 0 or len(global_ov) > 0:
        errors.append(f"Mask overlaps: own={own_ov} global={len(global_ov)}")

    if not dry_run and not errors:
        os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
        tmp_glb = GLB_DST + ".tmp"
        shutil.copyfile(GLB_SRC, tmp_glb)
        os.replace(tmp_glb, GLB_DST)
        tmp_json = rc.LANDMARKS_JSON + ".tmp"
        with open(tmp_json, "w", encoding="utf-8") as f:
            f.write(serialized + "\n")
        os.replace(tmp_json, rc.LANDMARKS_JSON)
        print(f"[SF] registered {LID} -> {rc.LANDMARKS_JSON} ({len(lm['buildings'])} entries), GLB -> {GLB_DST}", flush=True)

    audit["counts"] = man.get("counts", {})
    audit["total_items"] = len(items)
    audit["anchor_xz"] = [ax, az]
    audit["anchor_y"] = round(ay, 5)
    audit["radius"] = radius
    audit["items_checked"] = item_reports
    audit["errors"] = errors
    audit["ok"] = len(errors) == 0
    audit["elapsed_s"] = round(time.time() - t0, 1)
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=1)
    print(f"[SF] audit report: {AUDIT_JSON} ok={audit['ok']} errors={errors}", flush=True)
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
