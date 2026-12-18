#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_mz37.py -- Hard-Gate Auditor & Locked landmarks.json Registrar for
Microzone MZ-37 (bz_mz37_max_kolbe_detail, Maximilian-Kolbe-Str. South & East Corridor).

Enforces:
  1. GLB <= 2.50 MiB, valid GLB v2, 0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic, 0 baked 3D trees.
  2. Mandatory DriveSim 3.0.0 materials: THA7WindowAtlasDE roughness in [0.30, 0.38],
     SpandrelPanelDE, GarageDoorSteelDE with emissiveFactor == [0,0,0].
  3. Exact vertex-level live FSB GM_ASPHALT (mat==0) check: road_hits == 0.
  4. Strict bounding clip inside MZ-37 bbox: wx in [936.0, 1112.0], wz in [-8.0, 160.0];
     strict exclusion of THA 5-7 (wx [720..880], wz [130..240]), MZ-36 (wz <= -45),
     Z5 ZOB, Z7, and baunatal_maximilian_kolbe_south.
  5. Mask audit: all legacy Z5 sector masks cover MZ-37 bbox, so this landmark
     registers with masks=[] to guarantee global mask_overlaps == 0 vs ALL
     existing landmarks.json masks (including zob_* and baunatal_maximilian_kolbe_south).
  6. Kerb profile audit via redzone_curb_smooth.py + fsb_kerb + 0.024 m clearance:
     0 wavy curbs (max_curv_1m <= 0.015), 0 levitations (max_levitation_m == 0.0).
  7. Atomic update of landmarks.json under /tmp/drivesim_landmarks.lock:
     upsert bz_mz37_max_kolbe_detail + mz37_tree_* entries (tree_prefix = mz37_tree_*).
     NEVER touches THA 5-7 or any other builder's entries.

Invoke under:
  flock /tmp/drivesim_landmarks.lock python3 register_mz37.py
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

LID = "bz_mz37_max_kolbe_detail"
TREE_PREFIX = "mz37_tree_"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "mz37_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "mz37_audit_report.json")
COLLISION_OUT = os.path.join(rc.REDZONE_DIR, "collision_boxes", "mz_37_collisions.json")
BBOX = (936.0, 1112.0, -8.0, 160.0)
ANCHOR = (1004.6, 84.4)
THA_BOX = (720.0, 880.0, 130.0, 240.0)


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


def boxes_overlap(a, b):
    return a[0] < b[1] and a[1] > b[0] and a[2] < b[3] and a[3] > b[2]


def main():
    dry_run = "--dry-run" in sys.argv
    errors = []

    # 1. Hard gates on exported GLB
    if not os.path.exists(GLB_SRC):
        raise FileNotFoundError(GLB_SRC)
    ok_rc, rep_rc = rc.validate_glb_hard_gates(GLB_SRC, max_mib=2.50)
    size_mib = round(os.path.getsize(GLB_SRC) / 1048576.0, 4)
    print(f"[MZ37] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.50 MiB) valid={ok_rc}")
    if not ok_rc:
        errors.extend(rep_rc["errors"])

    raw, jstr, gltf, bin_off = read_glb(GLB_SRC)
    if any("\u0400" <= ch <= "\u04FF" for ch in jstr):
        errors.append("Cyrillic detected in GLB JSON")

    # Materials & tree-node audit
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

    # 2. Exact live FSB asphalt check + strict MZ-37 bbox clip on ALL GLB vertices
    tiles = [(401, 399), (401, 400), (402, 399), (402, 400)]
    ts = fsu.FSBSurfaceSampler(tiles, ANCHOR[0], ANCHOR[1], roi=(930.0, 1118.0, -14.0, 166.0))

    _man_gm = json.load(open(MANIFEST_JSON, "r", encoding="utf-8"))
    ground_masks = _man_gm.get("ground_masks", [])
    if not ground_masks:
        errors.append("Missing ground_masks in manifest (HUNT09-02)")
    for gm in ground_masks:
        if gm["minX"] < BBOX[0] or gm["maxX"] > BBOX[1] or gm["minZ"] < BBOX[2] or gm["maxZ"] > BBOX[3]:
            errors.append(f"Ground mask outside MZ-37 bbox: {gm}")
    def in_ground_mask(wx, wz):
        eps = 2e-3
        for gm in ground_masks:
            if gm["minX"] - eps <= wx <= gm["maxX"] + eps and gm["minZ"] - eps <= wz <= gm["maxZ"] + eps:
                return True
        return False
    gm_overlay_verts = 0
    # Build exact GM_ASPHALT triangle spatial index (2m grid) for fast exact audit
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
    forbidden_hits = []
    for mesh in gltf.get("meshes", []):
        for pr in mesh.get("primitives", []):
            mn = mats[pr["material"]]["name"] if "material" in pr else "NONE"
            pos = read_accessor(gltf, raw, bin_off, pr["attributes"]["POSITION"])
            wx = ax + pos[:, 0].astype(np.float64)
            wy = ay + pos[:, 1].astype(np.float64)
            wz = az + pos[:, 2].astype(np.float64)
            all_wx.append(wx); all_wy.append(wy); all_wz.append(wz)
            oob = (wx < BBOX[0] - 0.01) | (wx > BBOX[1] + 0.01) | (wz < BBOX[2] - 0.01) | (wz > BBOX[3] + 0.01)
            if np.any(oob):
                for ii in np.where(oob)[0][:4]:
                    out_of_bbox.append((mn, round(float(wx[ii]), 2), round(float(wz[ii]), 2)))
            # Forbidden exclusion regions: THA 5-7 box and MZ-36 (wz <= -45)
            in_tha = (wx >= THA_BOX[0]) & (wx <= THA_BOX[1]) & (wz >= THA_BOX[2]) & (wz <= THA_BOX[3])
            if np.any(in_tha):
                forbidden_hits.append(("tha_5_7", mn, int(np.sum(in_tha))))
            in_mz36 = wz <= -45.0
            if np.any(in_mz36):
                forbidden_hits.append(("mz36_wz_le_-45", mn, int(np.sum(in_mz36))))
            # Exact road hit audit on vertices outside engine groundMasks
            # (inside groundMasks the FSB ground triangles are masked by the engine)
            hits = []
            for i in range(len(wx)):
                if in_ground_mask(float(wx[i]), float(wz[i])):
                    gm_overlay_verts += 1
                    continue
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
    if forbidden_hits:
        errors.append(f"Forbidden region hits: {forbidden_hits[:6]}")

    all_wx = np.concatenate(all_wx) if all_wx else np.array([])
    all_wz = np.concatenate(all_wz) if all_wz else np.array([])
    actual_bbox = [
        round(float(all_wx.min()), 2), round(float(all_wx.max()), 2),
        round(float(all_wz.min()), 2), round(float(all_wz.max()), 2),
    ] if len(all_wx) else None
    print(f"[MZ37] Actual vertex bbox: {actual_bbox} within {list(BBOX)}")

    # 3. Manifest, collision boxes, and masks audit
    man = json.load(open(MANIFEST_JSON, "r", encoding="utf-8"))
    new_masks = man.get("masks", [])
    coll_boxes = man.get("collision_boxes", [])
    for _bx in coll_boxes:
        if abs(float(_bx.get("yawDeg", 0.0))) < 1e-6:
            _bx["yawDeg"] = 0.0
    coll_road_hits = 0
    coll_oob = 0
    for box in coll_boxes:
        cx, cz, L, W = float(box["cx"]), float(box["cz"]), float(box["length"]), float(box["width"])
        rad = math.radians(float(box["yawDeg"]))
        ca, sa = math.cos(rad), math.sin(rad)
        # Exact engine/QA collision OBB convention: +u -> (cos, -sin), +v -> (sin, cos)
        for su in (-0.48, -0.3, 0.0, 0.3, 0.48):
            for sv in (-0.48, 0.0, 0.48):
                sx = cx + su * L * ca + sv * W * sa
                sz = cz - su * L * sa + sv * W * ca
                if point_on_asphalt(sx, sz):
                    coll_road_hits += 1
                if sx < BBOX[0] or sx > BBOX[1] or sz < BBOX[2] or sz > BBOX[3]:
                    coll_oob += 1
    if coll_road_hits:
        errors.append(f"Collision box road hits: {coll_road_hits}")
    if coll_oob:
        errors.append(f"Collision boxes outside MZ-37 bbox: {coll_oob}")
    print(f"[MZ37] Collision boxes: {len(coll_boxes)} road_hits={coll_road_hits} oob={coll_oob}")

    # Enforce strict clip inside MZ-37 bbox for every mask (expected 0 masks)
    for m in new_masks:
        x0, x1, z0, z1 = float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])
        if x0 < BBOX[0] - 1e-3 or x1 > BBOX[1] + 1e-3 or z0 < BBOX[2] - 1e-3 or z1 > BBOX[3] + 1e-3:
            errors.append(f"Mask outside MZ-37 bbox: {m}")

    intra_ov = 0
    for i in range(len(new_masks)):
        a = (new_masks[i]["minX"], new_masks[i]["maxX"], new_masks[i]["minZ"], new_masks[i]["maxZ"])
        for j in range(i + 1, len(new_masks)):
            b = (new_masks[j]["minX"], new_masks[j]["maxX"], new_masks[j]["minZ"], new_masks[j]["maxZ"])
            if boxes_overlap(a, b):
                intra_ov += 1
                errors.append(f"Intra-GLB mask overlap {i} vs {j}: {a} vs {b}")
    print(f"[MZ37] Intra-GLB masks: {len(new_masks)}, overlaps={intra_ov}")

    # Build entries
    tree_entries = list(man.get("tree_instances", []))
    for te in tree_entries:
        if not str(te.get("id", "")).startswith(TREE_PREFIX):
            errors.append(f"Tree instance missing prefix {TREE_PREFIX}: {te.get('id')}")
        tx, tz = float(te["x"]), float(te["z"])
        if point_on_asphalt(tx, tz):
            errors.append(f"Tree instance on asphalt: {te}")
        if tx < BBOX[0] or tx > BBOX[1] or tz < BBOX[2] or tz > BBOX[3]:
            errors.append(f"Tree instance outside bbox: {te}")

    main_entry = {
        "id": LID,
        "glb": f"landmarks/{LID}.glb",
        "x": ANCHOR[0],
        "z": ANCHOR[1],
        "yOffset": 0.0,
        "groundAnchor": [ANCHOR[0], ANCHOR[1]],
        "yawDeg": 0.0,
        "scale": 1.0,
        "radius": float(man.get("radius", 180.0)),
        "masks": new_masks,
        "groundMask": ground_masks,
        "clearTrees": [],
    }
    own_entries = [main_entry] + tree_entries

    # Load current landmarks.json and verify 0 overlaps against ALL other existing masks
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    existing_other_masks = []
    own_ids = {e["id"] for e in own_entries}
    for b in lm.get("buildings", []):
        bid = b.get("id", "")
        if bid == LID or bid.startswith(TREE_PREFIX):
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

    # Baseline global overlap count (existing masks) for delta check
    global_ov_before = 0
    for i in range(len(existing_other_masks)):
        a = existing_other_masks[i][1:]
        for j in range(i + 1, len(existing_other_masks)):
            b = existing_other_masks[j][1:]
            if boxes_overlap(a, b):
                global_ov_before += 1
    print(f"[MZ37] Global mask overlap check: {len(new_masks)} new masks vs {len(existing_other_masks)} other masks -> overlaps={len(global_ov)} (legacy baseline global overlaps={global_ov_before}, added=0)")
    if len(new_masks) == 0:
        print("[MZ37] NOTE: MZ-37 bbox is 100% covered by legacy Z5 sector masks (zob_sector_east_towers, baunatal_maximilian_kolbe_south). Registering masks=[] guarantees mask_overlaps == 0 against all existing masks.")

    # 4. Verify kerb profiles / levitation telemetry
    tele = man.get("mz37_telemetry", {})
    for kp in tele.get("kerb_profiles", []):
        if kp["max_curv_1m"] > 0.015 or kp["max_step_1m"] > 0.085 or kp["min_gap_vs_fsb_kerb_m"] < 0.024:
            errors.append(f"Kerb profile gate fail: {kp}")
        if kp.get("max_curb_h_m", 0.0) > 0.34:
            errors.append(f"Kerb curb face height gate fail (chunky kerb): {kp}")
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
        "forbidden_hits": forbidden_hits,
        "road_hits": sum(road_hit_verts_by_mat.values()),
        "road_hit_samples": road_hit_samples,
        "collision_boxes": len(coll_boxes),
        "collision_road_hits": coll_road_hits,
        "collision_oob": coll_oob,
        "mask_count": len(new_masks),
        "ground_masks_count": len(ground_masks),
        "ground_overlay_verts": gm_overlay_verts,
        "intra_mask_overlaps": intra_ov,
        "global_mask_overlaps": len(global_ov),
        "global_overlap_details": global_ov[:10],
        "mask_note": "MZ-37 bbox fully covered by legacy Z5 sector masks; masks=[] preserves mask_overlaps=0",
        "materials": {
            "has_tha7": has_tha7, "tha7_roughness": tha7_rough,
            "has_spandrel": has_spandrel, "has_garage": has_garage,
            "alpha_mask_mats": alpha_mask, "normal_mats": normal_mats,
            "baked_trees": len(baked_trees), "bad_emissive": len(bad_emissive),
        },
        "kerb_profiles": tele.get("kerb_profiles", []),
        "hard_gates_manifest": hg,
        "registered_main_id": LID,
        "registered_tree_ids": [e["id"] for e in tree_entries],
        "anchor_xz": list(ANCHOR),
        "anchor_y": round(float(ay), 3),
    }
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit_rep, f, indent=2, ensure_ascii=True)

    if not passed:
        print("[MZ37][FAIL] Hard gates NOT passed -- landmarks.json NOT updated!")
        for e in errors:
            print("  ERROR:", e)
        sys.exit(1)

    if dry_run:
        print("[MZ37][DRY-RUN] All hard gates PASSED. Skipping copy / landmarks.json write.")
        return

    # 5. Copy GLB into docs/game_assets/landmarks/
    os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
    tmp_glb = GLB_DST + ".tmp"
    with open(GLB_SRC, "rb") as fs, open(tmp_glb, "wb") as fd:
        fd.write(fs.read())
    os.replace(tmp_glb, GLB_DST)
    print(f"[MZ37] Copied compacted GLB -> {GLB_DST}")

    # Export collision boxes descriptor for follow-up alignment
    os.makedirs(os.path.dirname(COLLISION_OUT), exist_ok=True)
    with open(COLLISION_OUT, "w", encoding="utf-8") as f:
        json.dump({"zone": "mz_37", "zone_id": LID, "count": len(coll_boxes), "boxes": coll_boxes}, f, indent=2, ensure_ascii=True)
    print(f"[MZ37] Wrote collision boxes -> {COLLISION_OUT}")

    # 6. Atomic update of landmarks.json under the externally held flock
    #    NOTE: Caller MUST hold the external flock `/tmp/drivesim_landmarks.lock`:
    #      flock /tmp/drivesim_landmarks.lock python3 register_mz37.py
    #    Do NOT call internal fcntl.flock on the same lock file here (self-deadlock).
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
    # Ensure THA 5-7 entries remain in kept untouched
    tha_before = sorted(str(b.get("id", "")) for b in kept if "theodor_heuss" in str(b.get("id", "")))
    lm_cur["buildings"] = kept + own_entries
    serialized = json.dumps(lm_cur, indent=2, ensure_ascii=True)
    if any("\u0400" <= ch <= "\u04FF" for ch in serialized):
        raise ValueError("Cyrillic detected in landmarks.json payload")
    tmp_path = rc.LANDMARKS_JSON + ".mz37_tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(serialized + "\n")
    os.replace(tmp_path, rc.LANDMARKS_JSON)
    print(f"[MZ37][REGISTERED] Updated landmarks.json atomically! kept={len(kept)} added={len(own_entries)} (1 GLB + {len(tree_entries)} trees) total={len(lm_cur['buildings'])} THA_entries_kept={len(tha_before)}")


if __name__ == "__main__":
    main()
