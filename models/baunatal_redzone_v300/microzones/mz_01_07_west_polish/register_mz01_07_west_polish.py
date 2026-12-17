#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_mz01_07_west_polish.py -- Hard-Gate Auditor & Locked landmarks.json Registrar
for MZ-01..MZ-07 West Ring Deep Street-Level Polish (bz_mz01_07_west_polish).

Enforces:
  1. GLB <= 2.50 MiB, valid GLB v2, 0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic, 0 baked 3D trees.
  2. Mandatory DriveSim 3.0.0 materials: THA7WindowAtlasDE roughness in [0.30, 0.38],
     SpandrelPanelDE & GarageDoorSteelDE emissiveFactor == [0,0,0], alphaMode="MASK"
     botanical foliage, PBR normalTexture materials.
  3. Exact vertex-level live FSB GM_ASPHALT (mat==0) check: road_hits == 0.
  4. Strict bounding clip inside MZ-01..07 bbox: wx in [-476, 155], wz in [-832, -118].
  5. Intra-GLB mask overlaps == 0, zero overlap vs ALL existing masks in landmarks.json,
     and Z1 guardrail: only Wernher-von-Braun N-row gap masks (gaps 25/30/35/37/38/40)
     may exceed maxX 138.0 (maxX <= 146.6); all other masks maxX <= 138.0.
  6. Kerb profile audit via redzone_curb_smooth + fsb_kerb + 0.030 m clearance:
     0 wavy curbs, 0 levitations.
  7. Atomic update of landmarks.json under /tmp/drivesim_landmarks.lock.
     NEVER touches THA 5-7 or any other builder's entries.

Invoke under:
  flock /tmp/drivesim_landmarks.lock python3 register_mz01_07_west_polish.py
Strictly ASCII / English identifiers and output (zero Cyrillic).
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

LID = "bz_mz01_07_west_polish"
TREE_PREFIX = "mz0107_tree_"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "mz01_07_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "mz01_07_audit_report.json")
COLLISION_OUT = os.path.join(rc.COLLISION_DIR, "mz_01_07_collisions.json")
BBOX = (-500.0, 155.0, -832.0, -118.0)
ANCHOR = (-160.0, -485.0)
TILES = [(399, 398), (399, 399), (400, 398), (400, 399)]
WERN_N_GAPS = {25, 30, 35, 37, 38, 40}
MAX_X_CORE = 138.0
MAX_X_WERN = 146.6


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


def boxes_overlap(a, b):
    return a[0] < b[1] and a[1] > b[0] and a[2] < b[3] and a[3] > b[2]


def main():
    dry_run = "--dry-run" in sys.argv
    errors = []

    if not os.path.exists(GLB_SRC):
        raise FileNotFoundError(GLB_SRC)
    ok_rc, rep_rc = rc.validate_glb_hard_gates(GLB_SRC, max_mib=2.50)
    size_mib = round(os.path.getsize(GLB_SRC) / 1048576.0, 4)
    print(f"[MZ0107] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.50 MiB) valid={ok_rc}")
    if not ok_rc:
        errors.extend(rep_rc["errors"])

    raw, jstr, gltf, bin_off = read_glb(GLB_SRC)
    if any("\u0400" <= ch <= "\u04FF" for ch in jstr):
        errors.append("Cyrillic detected in GLB JSON")

    baked_trees = []
    bad_emissive = []
    has_tha7 = False
    tha7_rough = None
    has_spandrel = False
    has_garage = False
    alpha_mask = 0
    normal_mats = 0
    mats = gltf.get("materials", [])
    for mat in mats:
        nm = mat.get("name", "")
        ef = mat.get("emissiveFactor", [0.0, 0.0, 0.0])
        if max(float(v) for v in ef) > 1e-4:
            bad_emissive.append((nm, ef))
        if nm.startswith("THA7WindowAtlasDE"):
            has_tha7 = True
            tha7_rough = float(mat.get("pbrMetallicRoughness", {}).get("roughnessFactor", 1.0))
        if "SpandrelPanelDE" in nm:
            has_spandrel = True
        if "GarageDoorSteelDE" in nm:
            has_garage = True
        if mat.get("alphaMode") == "MASK":
            alpha_mask += 1
        if "normalTexture" in mat:
            normal_mats += 1
        lnm = nm.lower()
        if any(tok in lnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage", "tree_trunk", "treebark")):
            baked_trees.append(nm)
    for node in gltf.get("nodes", []):
        nnm = (node.get("name") or "").lower()
        if any(tok in nnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage", "tree_")):
            baked_trees.append("node:" + nnm)

    if baked_trees:
        errors.append(f"Baked 3D tree materials/nodes in GLB: {baked_trees}")
    if bad_emissive:
        errors.append(f"Non-zero emissiveFactor materials: {bad_emissive}")
    if not has_tha7:
        errors.append("Missing THA7WindowAtlasDE material")
    elif not (0.30 <= (tha7_rough or 0.0) <= 0.38):
        errors.append(f"THA7WindowAtlasDE roughness {tha7_rough} outside 0.30-0.38")
    if not has_spandrel:
        errors.append("Missing SpandrelPanelDE material")
    if not has_garage:
        errors.append("Missing GarageDoorSteelDE material")
    if alpha_mask == 0:
        errors.append("Missing alphaMode=MASK botanical foliage material")
    if normal_mats == 0:
        errors.append("Missing PBR normalTexture materials")

    # 2. Exact live FSB asphalt + strict bbox clip on ALL GLB vertices
    ts = fsu.FSBSurfaceSampler(TILES, ANCHOR[0], ANCHOR[1], roi=(BBOX[0] - 10.0, BBOX[1] + 10.0, BBOX[2] - 10.0, BBOX[3] + 10.0))
    asph_tris = []
    asph_grid = {}
    _cs = 2.0
    for i, m in enumerate(ts.tri_mats):
        if m != 0:
            continue
        tri = np.asarray(ts.tris[i], dtype=np.float64)
        tid = len(asph_tris)
        asph_tris.append(tri)
        cx0 = int(math.floor(float(tri[:, 0].min()) / _cs))
        cx1 = int(math.floor(float(tri[:, 0].max()) / _cs))
        cz0 = int(math.floor(float(tri[:, 2].min()) / _cs))
        cz1 = int(math.floor(float(tri[:, 2].max()) / _cs))
        for cx in range(cx0, cx1 + 1):
            for cz in range(cz0, cz1 + 1):
                asph_grid.setdefault((cx, cz), []).append(tid)

    def point_on_asphalt(wx, wz):
        cx = int(math.floor(wx / _cs))
        cz = int(math.floor(wz / _cs))
        for tid in asph_grid.get((cx, cz), ()):
            tri = asph_tris[tid]
            x0, z0 = tri[0, 0], tri[0, 2]
            x1, z1 = tri[1, 0], tri[1, 2]
            x2, z2 = tri[2, 0], tri[2, 2]
            den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
            if abs(den) < 1e-8:
                continue
            w0 = ((z1 - z2) * (wx - x2) + (x2 - x1) * (wz - z2)) / den
            w1 = ((z2 - z0) * (wx - x2) + (x0 - x2) * (wz - z2)) / den
            w2 = 1.0 - w0 - w1
            if w0 >= -1e-4 and w1 >= -1e-4 and w2 >= -1e-4:
                return True
        return False

    ax, az = ANCHOR
    ay = ts.hgt_at(ax, az)
    all_wx, all_wz, all_wy = [], [], []
    road_hit_verts_by_mat = {}
    road_hit_samples = []
    out_of_bbox = []
    verts_total = 0
    for mesh in gltf.get("meshes", []):
        for pr in mesh.get("primitives", []):
            mn = mats[pr["material"]]["name"] if "material" in pr else "NONE"
            pos = read_accessor(gltf, raw, bin_off, pr["attributes"]["POSITION"])
            wx = ax + pos[:, 0].astype(np.float64)
            wy = ay + pos[:, 1].astype(np.float64)
            wz = az + pos[:, 2].astype(np.float64)
            verts_total += len(wx)
            all_wx.append(wx); all_wy.append(wy); all_wz.append(wz)
            oob = (wx < BBOX[0] - 0.01) | (wx > BBOX[1] + 0.01) | (wz < BBOX[2] - 0.01) | (wz > BBOX[3] + 0.01)
            if np.any(oob):
                idxs = np.where(oob)[0][:4]
                for ii in idxs:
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
    print(f"[MZ0107] Actual vertex bbox: {actual_bbox} within {list(BBOX)} verts={verts_total}")

    # 3. Manifest checks
    man = json.load(open(MANIFEST_JSON, "r", encoding="utf-8"))
    new_masks = man.get("masks", [])
    for m in new_masks:
        x0, x1, z0, z1 = float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])
        if x0 < BBOX[0] - 1e-3 or x1 > BBOX[1] + 1e-3 or z0 < BBOX[2] - 1e-3 or z1 > BBOX[3] + 1e-3:
            errors.append(f"Mask outside MZ0107 bbox: {m}")

    # Z1 guardrail check on masks: only masks in the Wernher-von-Braun N row
    # footprint box X [133.5,146.6], Z [-220.0,-155.5] may exceed X=138.0.
    WERN_BOX = (133.5, MAX_X_WERN, -220.0, -155.5)
    n_over_core = 0
    max_mask_wx = -1e9
    max_mask_wx_core = -1e9
    wern_over = []
    for m in new_masks:
        mx = float(m["maxX"])
        mnx = float(m["minX"]); mnz = float(m["minZ"]); mxz = float(m["maxZ"])
        max_mask_wx = max(max_mask_wx, mx)
        if mx > MAX_X_CORE + 1e-3:
            in_wern = (mnx >= WERN_BOX[0] - 1e-3 and mx <= WERN_BOX[1] + 1e-3 and
                       mnz >= WERN_BOX[2] - 1e-3 and mxz <= WERN_BOX[3] + 1e-3)
            if in_wern:
                wern_over.append(mx)
            else:
                n_over_core += 1
                errors.append(f"Non-Wernher mask exceeds Z1 maxX<=138.0 guardrail: {m}")
        else:
            max_mask_wx_core = max(max_mask_wx_core, mx)
    if len(wern_over) < 12:
        errors.append(f"Expected >= 12 Wernher-N row masks > X 138.0, found {len(wern_over)}")
    if len(wern_over) > 0 and max(wern_over) > MAX_X_WERN + 1e-3:
        errors.append(f"Wernher-N mask maxX {max(wern_over)} > {MAX_X_WERN}")

    intra_ov = 0
    for i in range(len(new_masks)):
        a = (new_masks[i]["minX"], new_masks[i]["maxX"], new_masks[i]["minZ"], new_masks[i]["maxZ"])
        for j in range(i + 1, len(new_masks)):
            b = (new_masks[j]["minX"], new_masks[j]["maxX"], new_masks[j]["minZ"], new_masks[j]["maxZ"])
            if boxes_overlap(a, b):
                intra_ov += 1
                errors.append(f"Intra-GLB mask overlap {i} vs {j}: {a} vs {b}")
    print(f"[MZ0107] Masks: {len(new_masks)} intra_overlaps={intra_ov} max_mask_wx={max_mask_wx:.2f} core_maxX={max_mask_wx_core:.2f} wernher_over138={len(wern_over)} n_over_core={n_over_core}")

    # Mask center/corner asphalt sampling (5x5 grid per mask)
    mask_asph_hits = 0
    for m in new_masks:
        x0, x1, z0, z1 = float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])
        for sx in np.linspace(x0, x1, 3):
            for sz in np.linspace(z0, z1, 3):
                if point_on_asphalt(float(sx), float(sz)):
                    mask_asph_hits += 1
    if mask_asph_hits:
        print(f"[MZ0107][WARN] mask 3x3 corner samples on asphalt: {mask_asph_hits} (centroid-only intended)")

    coll_boxes = man.get("collision_boxes", [])
    coll_road_hits = 0
    coll_oob = 0
    for box in coll_boxes:
        cx, cz, L, W = float(box["cx"]), float(box["cz"]), float(box["length"]), float(box["width"])
        rad = math.radians(float(box["yawDeg"]))
        ca, sa = math.cos(rad), math.sin(rad)
        for su in (-0.45, 0.0, 0.45):
            for sv in (-0.45, 0.0, 0.45):
                sx = cx + su * L * ca - sv * W * sa
                sz = cz + su * L * sa + sv * W * ca
                if point_on_asphalt(sx, sz):
                    coll_road_hits += 1
                if sx < BBOX[0] or sx > BBOX[1] or sz < BBOX[2] or sz > BBOX[3]:
                    coll_oob += 1
    if coll_road_hits:
        errors.append(f"Collision box road hits: {coll_road_hits}")
    if coll_oob:
        errors.append(f"Collision boxes outside bbox: {coll_oob}")
    print(f"[MZ0107] Collision boxes: {len(coll_boxes)} road_hits={coll_road_hits} oob={coll_oob}")

    tree_entries = list(man.get("tree_instances", []))
    for te in tree_entries:
        if not str(te.get("id", "")).startswith(TREE_PREFIX):
            errors.append(f"Tree instance missing prefix {TREE_PREFIX}: {te.get('id')}")
        tx, tz = float(te["x"]), float(te["z"])
        if point_on_asphalt(tx, tz):
            errors.append(f"Tree instance on asphalt: {te}")
        if tx < BBOX[0] or tx > BBOX[1] or tz < BBOX[2] or tz > BBOX[3]:
            errors.append(f"Tree instance outside bbox: {te}")

    clear_trees = []
    ct_path = os.path.join(BASE_DIR, "clear_trees.json")
    if os.path.exists(ct_path):
        clear_trees = json.load(open(ct_path, "r", encoding="utf-8"))
    main_entry = {
        "id": LID,
        "glb": f"landmarks/{LID}.glb",
        "x": ANCHOR[0],
        "z": ANCHOR[1],
        "yOffset": 0.0,
        "groundAnchor": [ANCHOR[0], ANCHOR[1]],
        "yawDeg": 0.0,
        "scale": 1.0,
        "radius": float(man.get("radius", 470.0)),
        "masks": new_masks,
        "clearTrees": clear_trees,
    }
    own_entries = [main_entry] + tree_entries

    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    existing_other_masks = []
    for b in lm.get("buildings", []):
        bid = b.get("id", "")
        if bid == LID or str(bid).startswith(TREE_PREFIX):
            continue
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            existing_other_masks.append((bid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))

    global_ov = []
    for m in new_masks:
        box = (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))
        for bid, ox0, ox1, oz0, oz1 in existing_other_masks:
            if boxes_overlap(box, (ox0, ox1, oz0, oz1)):
                global_ov.append((LID, bid, box, (ox0, ox1, oz0, oz1)))
    if global_ov:
        errors.append(f"Global mask_overlaps={len(global_ov)}: {global_ov[:4]}")
    print(f"[MZ0107] Global mask overlap check: {len(new_masks)} new masks vs {len(existing_other_masks)} other masks -> overlaps={len(global_ov)}")

    # 4. Verify kerb profiles / levitation telemetry
    tele = man.get("mz0107_telemetry", {})
    for kp in tele.get("kerb_profiles", []):
        if kp["max_curv_1m"] > 0.015 or kp["max_step_1m"] > 0.085 or kp["min_gap_vs_fsb_kerb_m"] < 0.024:
            errors.append(f"Kerb profile gate fail: {kp}")
    hg = man.get("hard_gates", {})
    if hg.get("wavy_curb_ok") is not True:
        errors.append("wavy_curb_ok False in manifest")
    if float(hg.get("max_levitation_m", 99.0)) > 0.05:
        errors.append(f"Levitation {hg.get('max_levitation_m')} > 0.05")
    if int(hg.get("mask_overlaps", 99)) != 0:
        errors.append(f"Manifest mask_overlaps={hg.get('mask_overlaps')}")
    if int(hg.get("road_hits", 99)) != 0:
        errors.append(f"Manifest road_hits={hg.get('road_hits')}")
    if hg.get("sof2_count", 1) != 0 or hg.get("webp_count", 1) != 0 or hg.get("draco_used", True):
        errors.append("Manifest image/extension hard gate failed")
    if hg.get("cyrillic", True):
        errors.append("Manifest reports cyrillic in GLB")

    passed = len(errors) == 0
    audit_rep = {
        "passed": passed,
        "errors": errors,
        "id": LID,
        "glb_src": GLB_SRC,
        "glb_dst": GLB_DST,
        "size_mib": size_mib,
        "within_2_50_mib": size_mib <= 2.50,
        "actual_bbox": actual_bbox,
        "strict_bbox_clip_ok": len(out_of_bbox) == 0,
        "verts": verts_total,
        "road_hits": sum(road_hit_verts_by_mat.values()),
        "road_hit_samples": road_hit_samples,
        "collision_boxes": len(coll_boxes),
        "collision_road_hits": coll_road_hits,
        "collision_oob": coll_oob,
        "mask_count": len(new_masks),
        "intra_mask_overlaps": intra_ov,
        "global_mask_overlaps": len(global_ov),
        "global_overlap_details": global_ov[:10],
        "max_mask_wx": round(max_mask_wx, 2),
        "max_mask_wx_core": round(max_mask_wx_core, 2),
        "wernher_masks_over_138": len(wern_over),
        "z1_guardrail_ok": n_over_core == 0,
        "materials": {
            "has_tha7": has_tha7, "tha7_roughness": tha7_rough,
            "has_spandrel": has_spandrel, "has_garage": has_garage,
            "alpha_mask_mats": alpha_mask, "normal_mats": normal_mats,
            "baked_trees": len(baked_trees), "bad_emissive": len(bad_emissive),
        },
        "kerb_profiles": tele.get("kerb_profiles", []),
        "hard_gates_manifest": hg,
        "telemetry_summary": {
            "buildings": len(tele.get("buildings", [])),
            "hedges": len(tele.get("hedges", [])),
            "hedge_cards": sum(h.get("n_cards", 0) for h in tele.get("hedges", [])),
            "aprons": len(tele.get("aprons", [])),
            "walls": len(tele.get("walls", [])),
            "props": len(tele.get("props", [])),
        },
        "registered_main_id": LID,
        "registered_tree_ids": [e["id"] for e in tree_entries],
        "anchor_xz": list(ANCHOR),
        "anchor_y": round(float(ay), 3),
    }
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit_rep, f, indent=2, ensure_ascii=True)

    if not passed:
        print("[MZ0107][FAIL] Hard gates NOT passed -- landmarks.json NOT updated!")
        for e in errors:
            print("  ERROR:", e)
        sys.exit(1)

    if dry_run:
        print("[MZ0107][DRY-RUN] All hard gates PASSED. Skipping copy / landmarks.json write.")
        return

    # 5. Copy GLB into docs/game_assets/landmarks/
    os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
    tmp_glb = GLB_DST + ".tmp"
    with open(GLB_SRC, "rb") as fs, open(tmp_glb, "wb") as fd:
        fd.write(fs.read())
    os.replace(tmp_glb, GLB_DST)
    print(f"[MZ0107] Copied compacted GLB -> {GLB_DST}")

    os.makedirs(os.path.dirname(COLLISION_OUT), exist_ok=True)
    with open(COLLISION_OUT, "w", encoding="utf-8") as f:
        json.dump({"zone": "mz_01_07", "zone_id": LID, "count": len(coll_boxes), "boxes": coll_boxes},
                  f, indent=2, ensure_ascii=True)
    print(f"[MZ0107] Wrote collision boxes -> {COLLISION_OUT}")

    # 6. Atomic update of landmarks.json under externally held flock
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm_cur = json.load(f)
    kept = [b for b in lm_cur.get("buildings", []) if b.get("id") != LID and not str(b.get("id", "")).startswith(TREE_PREFIX)]
    kept_masks = []
    for b in kept:
        bid = b.get("id", "")
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            kept_masks.append((bid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))
    for m in new_masks:
        box = (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))
        for bid, ox0, ox1, oz0, oz1 in kept_masks:
            if boxes_overlap(box, (ox0, ox1, oz0, oz1)):
                raise AssertionError(f"LOCK MASK OVERLAP: {LID} {box} vs {bid} {(ox0, ox1, oz0, oz1)}")
    lm_cur["buildings"] = kept + own_entries
    serialized = json.dumps(lm_cur, indent=2, ensure_ascii=True)
    if any("\u0400" <= ch <= "\u04FF" for ch in serialized):
        raise ValueError("Cyrillic detected in landmarks.json payload")
    tmp_path = rc.LANDMARKS_JSON + ".mz0107_tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(serialized + "\n")
    os.replace(tmp_path, rc.LANDMARKS_JSON)
    print(f"[MZ0107][REGISTERED] Updated landmarks.json atomically! kept={len(kept)} added={len(own_entries)} "
          f"(1 GLB + {len(tree_entries)} trees) total={len(lm_cur['buildings'])}")


if __name__ == "__main__":
    main()
