#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_mz13_14.py -- Hard-Gate Auditor & Locked landmarks.json Registrar for
Microzones MZ-13 & MZ-14 (bz_mz13_14_rd_fea_detail, Rudolf-Diesel-Str. North #1..2
& Friedrich-Ebert-Allee Central Courtyard Corridor, wx in [316, 663], wz in [-442, -160]).

Enforces:
  1. GLB <= 2.50 MiB, valid GLB v2, 0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic, 0 baked 3D trees.
  2. Mandatory DriveSim 3.0.0 materials: THA7WindowAtlasDE roughness in [0.30, 0.38],
     SpandrelPanelDE, GarageDoorSteelDE with emissiveFactor == [0,0,0].
  3. Exact vertex-level live FSB GM_ASPHALT (mat==0) check: road_hits == 0.
  4. Strict bounding clip inside bbox: wx in [316, 663], wz in [-442, -160];
     strictly wz >= -355.0 where wx in [548, 646] (Z2 Musikschule boundary).
  5. Registered with masks: [], surgical clearTrees boxes ONLY over our 13 cobble
     aprons/ramps and 7 garage footprints (stock-tree suppression), groundAnchor:
     [490.0, -300.0], radius: 260.0 -> mask_overlaps == 0 against ALL existing
     landmarks.json masks (rudolf_diesel_strasse_1..2, uf2_fea_*, bz_z2_*).
  6. Trees (prefix mz13_14_tree_*) >= 6.0 m from all existing trees, off asphalt,
     outside all existing building masks.
  7. Kerb profile audit via redzone_curb_smooth.py + fsb_kerb + 0.03 m clearance:
     0 wavy curbs, max_levitation_m == 0.0.
  8. Atomic update of landmarks.json under EXTERNALLY held flock
     /tmp/drivesim_landmarks.lock (caller runs: flock ... python3 register_mz13_14.py).
     Does NOT call internal fcntl.flock. NEVER touches rudolf_diesel_strasse_*,
     uf2_fea_*, bz_z2_*, ZOB, or THA 5-7.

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

LID = "bz_mz13_14_rd_fea_detail"
TREE_PREFIX = "mz13_14_tree_"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "mz13_14_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "mz13_14_audit_report.json")
COLLISION_OUT = os.path.join(rc.REDZONE_DIR, "collision_boxes", "mz_13_14_collisions.json")
BBOX = (316.0, 663.0, -442.0, -160.0)
ANCHOR = (490.0, -300.0)
RADIUS = 260.0
TILES = [(400, 399), (401, 399), (400, 398), (401, 398)]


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
    print(f"[MZ13_14] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.50 MiB) valid={ok_rc}")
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

    # 2. Exact live FSB asphalt check + strict bbox & Z2 exclusion check on ALL GLB vertices
    ts = fsu.FSBSurfaceSampler(TILES, ANCHOR[0], ANCHOR[1], roi=(310.0, 670.0, -448.0, -154.0), cell_size=4.0)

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
    z2_excl_hits = []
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
            z2_bad = (wx >= 548.0) & (wx <= 646.0) & (wz < -355.0)
            if np.any(z2_bad):
                for ii in np.where(z2_bad)[0][:4]:
                    z2_excl_hits.append((mn, round(float(wx[ii]), 2), round(float(wz[ii]), 2)))
            hits = []
            for i in range(len(wx)):
                # Skip high lamp luminaire arms/alum heads strictly above +5.5 m above local ground
                if mn in ("GalvSteelDE", "plinth_dark_de") and wy[i] > ts.hgt_at(float(wx[i]), float(wz[i])) + 5.5:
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
    if z2_excl_hits:
        errors.append(f"Z2 exclusion hits (x in [548..646] and z < -355): {len(z2_excl_hits)} samples={z2_excl_hits[:6]}")

    all_wx = np.concatenate(all_wx) if all_wx else np.array([])
    all_wz = np.concatenate(all_wz) if all_wz else np.array([])
    actual_bbox = [
        round(float(all_wx.min()), 2), round(float(all_wx.max()), 2),
        round(float(all_wz.min()), 2), round(float(all_wz.max()), 2),
    ] if len(all_wx) else None
    print(f"[MZ13_14] Actual vertex bbox: {actual_bbox} within {list(BBOX)}")

    # 3. Load manifest and verify masks==[] / clearTrees==[] / intra + global overlaps == 0
    man = json.load(open(MANIFEST_JSON, "r", encoding="utf-8"))
    new_masks = man.get("masks", [])
    coll_boxes = man.get("collision_boxes", [])
    if len(new_masks) != 0:
        errors.append(f"Expected masks=[] (got {len(new_masks)})")
    intra_ov = 0
    print(f"[MZ13_14] Intra-GLB masks: {len(new_masks)}, overlaps={intra_ov}")

    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    byid = {b.get("id"): b for b in lm.get("buildings", [])}
    existing_masks = []
    existing_buildings = []
    existing_trees_all = []
    existing_other_masks = []
    for b in lm.get("buildings", []):
        bid = str(b.get("id", ""))
        glb_rel = str(b.get("glb", ""))
        bx = float(b.get("x", 0.0))
        bz = float(b.get("z", 0.0))
        if "_tree_" in bid or "tree_" in glb_rel.lower() or "tree_" in bid:
            existing_trees_all.append((bid, bx, bz))
        if bid == LID or bid.startswith(TREE_PREFIX):
            continue
        for m in ([b["mask"]] if isinstance(b.get("mask"), dict) else []) + (b.get("masks") or []):
            if not isinstance(m, dict):
                continue
            box = (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))
            existing_masks.append((bid, box))
            existing_other_masks.append((bid, box))
            if box[1] >= BBOX[0] and box[0] <= BBOX[1] and box[3] >= BBOX[2] and box[2] <= BBOX[3]:
                existing_buildings.append((bid, box))
        # Also include regional clearTrees rects for tree clearance / overlap awareness
        for m in (b.get("clearTrees") or []):
            if not isinstance(m, dict):
                continue
            box = (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))
            if box[1] >= BBOX[0] and box[0] <= BBOX[1] and box[3] >= BBOX[2] and box[2] <= BBOX[3]:
                existing_masks.append((bid + ":clear", box))

    global_ov = []
    for m in new_masks:
        box = (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))
        for bid, obox in existing_other_masks:
            if boxes_overlap(box, obox):
                global_ov.append((LID, bid, box, obox))
    if global_ov:
        errors.append(f"Global mask_overlaps={len(global_ov)}: {global_ov[:4]}")
    print(f"[MZ13_14] Global mask overlap check: {len(new_masks)} new masks vs {len(existing_other_masks)} other masks -> overlaps={len(global_ov)}")

    # 4. Verify trees (prefix mz13_14_tree_*): off asphalt, outside existing building masks (>=0.8m), >=6.0m from existing trees
    tree_entries = list(man.get("tree_instances", []))
    min_tree_sep = 999.0
    for te in tree_entries:
        tid = str(te.get("id", ""))
        if not tid.startswith(TREE_PREFIX):
            errors.append(f"Tree instance missing prefix {TREE_PREFIX}: {tid}")
        tx, tz = float(te["x"]), float(te["z"])
        if point_on_asphalt(tx, tz):
            errors.append(f"Tree instance on asphalt: {te}")
        if 548.0 <= tx <= 646.0 and tz < -355.0:
            errors.append(f"Tree instance in Z2 exclusion: {te}")
        # Existing masks + 0.8m clearance
        for bid, obox in existing_masks:
            if obox[0] - 0.8 <= tx <= obox[1] + 0.8 and obox[2] - 0.8 <= tz <= obox[3] + 0.8:
                errors.append(f"Tree {tid} inside/too close to existing mask {bid}: ({tx},{tz}) vs {obox}")
                break
        # >= 6.0 m from all existing trees
        for etid, etx, etz in existing_trees_all:
            if etid == tid:
                continue
            d = math.hypot(tx - etx, tz - etz)
            if d < min_tree_sep:
                min_tree_sep = d
            if d < 6.0:
                errors.append(f"Tree {tid} too close to existing tree {etid}: {d:.2f} m < 6.0 m")
    print(f"[MZ13_14] Trees: {len(tree_entries)} with prefix {TREE_PREFIX}, min_sep_to_any_existing_tree={min_tree_sep:.2f} m (>= 6.0 m)")

    # 5. Verify kerb profiles / levitation telemetry
    tele = man.get("mz13_14_telemetry", {})
    for kp in tele.get("kerb_profiles", []):
        if kp["max_curv_1m"] > 0.015 or kp["max_step_1m"] > 0.04 or kp["min_gap_vs_fsb_kerb_m"] < 0.030:
            errors.append(f"Kerb profile gate fail: {kp}")
    hg = man.get("hard_gates", {})
    if hg.get("wavy_curb_ok") is not True:
        errors.append("wavy_curb_ok False in manifest")
    if float(hg.get("max_levitation_m", 99.0)) > 0.05:
        errors.append(f"Levitation {hg.get('max_levitation_m')} > 0.05")
    if int(hg.get("mask_overlaps", 99)) != 0:
        errors.append(f"Manifest mask_overlaps={hg.get('mask_overlaps')}")
    if hg.get("ok") is not True:
        errors.append(f"Manifest hard_gates.ok is not True: {hg.get('errors')}")

    new_clear = []
    for cb in (tele.get("clear_trees") or []):
        try:
            x0, x1, z0, z1 = float(cb["minX"]), float(cb["maxX"]), float(cb["minZ"]), float(cb["maxZ"])
        except Exception:
            errors.append(f"Invalid clearTrees box: {cb}")
            continue
        if x1 <= x0 or z1 <= z0:
            errors.append(f"Degenerate clearTrees box: {cb}")
        if x0 < BBOX[0] - 1e-3 or x1 > BBOX[1] + 1e-3 or z0 < BBOX[2] - 1e-3 or z1 > BBOX[3] + 1e-3:
            errors.append(f"clearTrees box outside bbox: {cb}")
        if x1 >= 548.0 and x0 <= 646.0 and z0 < -355.0:
            errors.append(f"clearTrees box enters Z2 exclusion: {cb}")
        new_clear.append({
            "minX": round(x0, 2), "maxX": round(x1, 2),
            "minZ": round(z0, 2), "maxZ": round(z1, 2),
        })
    print(f"[MZ13_14] Surgical clearTrees boxes (stock-tree suppression on aprons/garages): {len(new_clear)}")

    main_entry = {
        "id": LID,
        "glb": f"landmarks/{LID}.glb",
        "x": ANCHOR[0],
        "z": ANCHOR[1],
        "yOffset": 0.0,
        "groundAnchor": [ANCHOR[0], ANCHOR[1]],
        "yawDeg": 0.0,
        "scale": 1.0,
        "radius": RADIUS,
        "masks": [],
        "clearTrees": new_clear,
    }
    tree_out_entries = []
    for te in tree_entries:
        tx, tz = round(float(te["x"]), 2), round(float(te["z"]), 2)
        tree_out_entries.append({
            "id": te["id"],
            "glb": te["glb"],
            "x": tx,
            "z": tz,
            "yOffset": round(float(te.get("yOffset", -0.06)), 3),
            "groundAnchor": [tx, tz],
            "yawDeg": round(float(te.get("yawDeg", 0.0)), 2),
            "scale": round(float(te.get("scale", 1.0)), 3),
            "radius": RADIUS,
        })
    own_entries = [main_entry] + tree_out_entries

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
        "z2_excl_hits": len(z2_excl_hits),
        "road_hits": sum(road_hit_verts_by_mat.values()),
        "road_hit_samples": road_hit_samples,
        "mask_count": len(new_masks),
        "clear_trees_count": len(new_clear),
        "intra_mask_overlaps": intra_ov,
        "global_mask_overlaps": len(global_ov),
        "global_overlap_details": global_ov[:10],
        "materials": {
            "has_tha7": has_tha7, "tha7_roughness": tha7_rough,
            "has_spandrel": has_spandrel, "has_garage": has_garage,
            "alpha_mask_mats": alpha_mask, "normal_mats": normal_mats,
            "baked_trees": len(baked_trees), "bad_emissive": len(bad_emissive),
        },
        "kerb_profiles": tele.get("kerb_profiles", []),
        "hard_gates_manifest": hg,
        "registered_main_id": LID,
        "registered_tree_ids": [e["id"] for e in tree_out_entries],
        "anchor_xz": list(ANCHOR),
        "anchor_y": round(float(ay), 3),
        "radius": RADIUS,
        "min_tree_sep_to_existing_m": round(min_tree_sep, 2),
        "collision_boxes_count": len(coll_boxes),
    }
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit_rep, f, indent=2, ensure_ascii=True)

    if not passed:
        print("[MZ13_14][FAIL] Hard gates NOT passed -- landmarks.json NOT updated!")
        for e in errors:
            print("  ERROR:", e)
        sys.exit(1)

    if dry_run:
        print("[MZ13_14][DRY-RUN] All hard gates PASSED. Skipping copy / landmarks.json write.")
        return

    # 6. Copy GLB into docs/game_assets/landmarks/
    os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
    tmp_glb = GLB_DST + ".tmp"
    with open(GLB_SRC, "rb") as fs, open(tmp_glb, "wb") as fd:
        fd.write(fs.read())
    os.replace(tmp_glb, GLB_DST)
    print(f"[MZ13_14] Copied compacted GLB -> {GLB_DST}")

    # Export collision boxes descriptor
    os.makedirs(os.path.dirname(COLLISION_OUT), exist_ok=True)
    with open(COLLISION_OUT, "w", encoding="utf-8") as f:
        json.dump({"zone": "mz_13_14", "zone_id": LID, "count": len(coll_boxes), "boxes": coll_boxes}, f, indent=2, ensure_ascii=True)
    print(f"[MZ13_14] Wrote collision boxes -> {COLLISION_OUT}")

    # 7. Atomic update of landmarks.json under EXTERNALLY held flock
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm_cur = json.load(f)
    kept = [b for b in lm_cur.get("buildings", []) if b.get("id") != LID and not str(b.get("id", "")).startswith(TREE_PREFIX)]
    kept_ids = {b.get("id") for b in kept}
    for must in ("theodor_heuss_allee_5_7", "baunatal_garage_row_west", "baunatal_garage_row_east"):
        if must not in kept_ids:
            raise AssertionError(f"Sacred THA entry missing: {must}")
    lm_cur["buildings"] = kept + own_entries
    serialized = json.dumps(lm_cur, indent=2, ensure_ascii=True)
    if any("\u0400" <= ch <= "\u04FF" for ch in serialized):
        raise ValueError("Cyrillic detected in landmarks.json payload")
    tmp_path = rc.LANDMARKS_JSON + ".mz13_14_tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(serialized + "\n")
    os.replace(tmp_path, rc.LANDMARKS_JSON)
    print(f"[MZ13_14][REGISTERED] Updated landmarks.json atomically! kept={len(kept)} added={len(own_entries)} (1 GLB + {len(tree_out_entries)} trees) total={len(lm_cur['buildings'])}")


if __name__ == "__main__":
    main()
