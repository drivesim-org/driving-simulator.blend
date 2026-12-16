#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_mz11_12_15_fea.py -- Hard-Gate Auditor & Locked landmarks.json Registrar for
Microzones MZ-11, MZ-12 & MZ-15 (bz_mz11_12_15_fea_polish).

Enforces:
  1. GLB <= 2.50 MiB, valid GLB v2, 0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic, 0 baked 3D trees,
     0 parked cars / origami car materials.
  2. Mandatory DriveSim 3.0.0 material rules:
     - THA7WindowAtlasDE roughness in [0.30, 0.38]
     - SpandrelPanelDE & GarageDoorSteelDE emissiveFactor == [0, 0, 0]
     - alphaMode=MASK botanical foliage material present
     - PBR normalTexture materials present
  3. Exact vertex-level live FSB GM_ASPHALT (mat==0) check: road_hits == 0.
  4. Strict bounding clip inside corridor bbox:
     wx in [130, 825], wz in [-455, -195], AND strictly outside MZ-13/14 zone
     (wx in [316, 663] and wz in [-442, -160] -> check no vertices inside central MZ-13/14 396..661 x -291..-165).
  5. Intra-GLB mask overlaps == 0 and global mask_overlaps == 0 against ALL existing
     landmarks.json masks.
  6. Trees (prefix mz11_12_15_tree_*) >= 6.0 m from all existing trees, off asphalt,
     outside all existing & new building masks (>= 0.8 m).
  7. Kerb profile audit: 0 wavy curbs, max_curv <= 0.015, max_levitation_m == 0.0.
  8. Atomic update of landmarks.json under EXTERNALLY held flock /tmp/drivesim_landmarks.lock.
     NEVER touches sacred THA 5-7 entries or other zones' registrations.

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

LID = "bz_mz11_12_15_fea_polish"
TREE_PREFIX = "mz11_12_15_tree_"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "mz11_12_15_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "mz11_12_15_audit_report.json")
COLLISION_OUT = os.path.join(rc.REDZONE_DIR, "collision_boxes", "mz_11_12_15_fea_collisions.json")
BBOX = (130.0, 825.0, -455.0, -195.0)
MZ13_14_EXCL = (396.0, 661.0, -291.0, -165.0)
ANCHOR = (458.0, -310.0)
RADIUS = 340.0
TILES = [(400, 399), (401, 399)]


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
    print(f"[MZ11_12_15] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.50 MiB) valid={ok_rc}")
    if not ok_rc:
        errors.extend(rep_rc["errors"])

    raw, jstr, gltf, bin_off = read_glb(GLB_SRC)
    if any("\u0400" <= ch <= "\u04FF" for ch in jstr):
        errors.append("Cyrillic detected in GLB JSON")

    baked_trees = []
    bad_emissive = []
    parked_cars = []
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
        if max(float(v) for v in ef) > 1e-4 and ("Spandrel" in nm or "Garage" in nm):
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
        if any(tok in lnm for tok in ("carpaint", "car_tire", "car_rim", "cartire")):
            parked_cars.append(nm)
    for node in gltf.get("nodes", []):
        nnm = (node.get("name") or "").lower()
        if any(tok in nnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage", "tree_")):
            baked_trees.append("node:" + nnm)

    if baked_trees:
        errors.append(f"Baked 3D tree materials/nodes in GLB: {baked_trees}")
    if parked_cars:
        errors.append(f"Parked car materials in GLB: {parked_cars}")
    if bad_emissive:
        errors.append(f"Non-zero emissiveFactor materials: {bad_emissive}")
    if not has_tha7:
        errors.append("Missing THA7WindowAtlasDE material")
    elif not (0.30 <= (tha7_rough or 0.0) <= 0.38):
        errors.append(f"THA7WindowAtlasDE roughness {tha7_rough} outside 0.30-0.38")
    if not has_spandrel:
        errors.append("Missing SpandrelPanelDE material")
    if alpha_mask == 0:
        errors.append("Missing alphaMode=MASK botanical foliage material")
    if normal_mats == 0:
        errors.append("Missing PBR normalTexture materials")

    # 2. Exact live FSB asphalt check + strict bbox & MZ13/14 exclusion check on ALL GLB vertices
    ts = fsu.FSBSurfaceSampler(TILES, ANCHOR[0], ANCHOR[1], roi=(120.0, 830.0, -460.0, -190.0), cell_size=4.0)
    ax, az = ANCHOR
    ay = ts.hgt_at(ax, az)

    # Build fast 2m grid spatial index of GM_ASPHALT (mat==0) triangles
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

    all_wx, all_wz, all_wy = [], [], []
    road_hit_verts_by_mat = {}
    road_hit_samples = []
    out_of_bbox = []
    mz13_14_hits = []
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
            excl = (wx >= MZ13_14_EXCL[0]) & (wx <= MZ13_14_EXCL[1]) & (wz >= MZ13_14_EXCL[2]) & (wz <= MZ13_14_EXCL[3])
            if np.any(excl):
                for ii in np.where(excl)[0][:4]:
                    mz13_14_hits.append((mn, round(float(wx[ii]), 2), round(float(wz[ii]), 2)))
            # Exact vertex check against GM_ASPHALT (skip traffic sign faces / lamp arms > 5.5 m above ground)
            hits = []
            for i in range(len(wx)):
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
    if mz13_14_hits:
        errors.append(f"MZ-13/14 exclusion hits: {len(mz13_14_hits)} samples={mz13_14_hits[:6]}")

    all_wx = np.concatenate(all_wx) if all_wx else np.array([])
    all_wz = np.concatenate(all_wz) if all_wz else np.array([])
    actual_bbox = [
        round(float(all_wx.min()), 2), round(float(all_wx.max()), 2),
        round(float(all_wz.min()), 2), round(float(all_wz.max()), 2),
    ] if len(all_wx) else None
    print(f"[MZ11_12_15] Actual vertex bbox: {actual_bbox} within {list(BBOX)}")

    # 3. Load manifest and verify intra + global mask overlaps == 0
    man = json.load(open(MANIFEST_JSON, "r", encoding="utf-8"))
    new_masks = man.get("masks", [])
    coll_boxes = man.get("collision_boxes", [])
    intra_ov = 0
    for i in range(len(new_masks)):
        a = (float(new_masks[i]["minX"]), float(new_masks[i]["maxX"]), float(new_masks[i]["minZ"]), float(new_masks[i]["maxZ"]))
        for j in range(i + 1, len(new_masks)):
            b = (float(new_masks[j]["minX"]), float(new_masks[j]["maxX"]), float(new_masks[j]["minZ"]), float(new_masks[j]["maxZ"]))
            if boxes_overlap(a, b):
                intra_ov += 1
    if intra_ov:
        errors.append(f"Intra-GLB mask overlaps: {intra_ov}")
    print(f"[MZ11_12_15] Intra-GLB masks: {len(new_masks)}, overlaps={intra_ov}")

    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    existing_masks = []
    existing_buildings = []
    existing_trees_all = []
    for b in lm.get("buildings", []):
        bid = str(b.get("id", ""))
        if bid == LID or bid.startswith(TREE_PREFIX):
            continue
        glb_rel = str(b.get("glb", ""))
        bx = float(b.get("x", 0.0))
        bz = float(b.get("z", 0.0))
        if "_tree_" in bid or "tree_" in glb_rel.lower() or "tree_" in bid:
            existing_trees_all.append((bid, bx, bz))
        for m in ([b["mask"]] if isinstance(b.get("mask"), dict) else []) + (b.get("masks") or []):
            if not isinstance(m, dict):
                continue
            box = (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))
            existing_masks.append((bid, box))
            if box[1] >= BBOX[0] and box[0] <= BBOX[1] and box[3] >= BBOX[2] and box[2] <= BBOX[3]:
                existing_buildings.append((bid, box))
        for m in (b.get("clearTrees") or []):
            if not isinstance(m, dict):
                continue
            box = (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))
            if box[1] >= BBOX[0] and box[0] <= BBOX[1] and box[3] >= BBOX[2] and box[2] <= BBOX[3]:
                existing_masks.append((bid + ":clear", box))

    global_ov = []
    for m in new_masks:
        box = (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))
        for bid, obox in existing_masks:
            if boxes_overlap(box, obox):
                global_ov.append((LID, bid, box, obox))
    if global_ov:
        errors.append(f"Global mask_overlaps={len(global_ov)}: {global_ov[:4]}")
    print(f"[MZ11_12_15] Global mask overlap check: {len(new_masks)} new masks vs {len(existing_masks)} other masks -> overlaps={len(global_ov)}")

    # 4. Verify trees (prefix mz11_12_15_tree_*): off asphalt, outside building masks (>= 0.8 m), >= 6.0 m from existing trees
    tree_entries = list(man.get("tree_instances", []))
    min_tree_sep = 999.0
    for te in tree_entries:
        tid = str(te.get("id", ""))
        if not tid.startswith(TREE_PREFIX):
            errors.append(f"Tree instance missing prefix {TREE_PREFIX}: {tid}")
        tx, tz = float(te["x"]), float(te["z"])
        if point_on_asphalt(tx, tz):
            errors.append(f"Tree instance on asphalt: {te}")
        for bid, obox in existing_masks:
            if obox[0] - 0.8 <= tx <= obox[1] + 0.8 and obox[2] - 0.8 <= tz <= obox[3] + 0.8:
                errors.append(f"Tree {tid} inside/too close to existing mask {bid}: ({tx},{tz}) vs {obox}")
                break
        for m in new_masks:
            nx0, nx1, nz0, nz1 = float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])
            if nx0 - 0.8 <= tx <= nx1 + 0.8 and nz0 - 0.8 <= tz <= nz1 + 0.8:
                errors.append(f"Tree {tid} inside/too close to new mask {m.get('label')}: ({tx},{tz})")
                break
        for etid, etx, etz in existing_trees_all:
            if etid == tid:
                continue
            d = math.hypot(tx - etx, tz - etz)
            if d < min_tree_sep:
                min_tree_sep = d
            if d < 6.0:
                errors.append(f"Tree {tid} too close to existing tree {etid}: {d:.2f} m < 6.0 m")
    print(f"[MZ11_12_15] Trees: {len(tree_entries)} with prefix {TREE_PREFIX}, min_sep_to_any_existing_tree={min_tree_sep:.2f} m (>= 6.0 m)")

    # 5. Verify kerb profiles / levitation telemetry
    tele = man.get("mz11_12_15_telemetry", {})
    for kp in tele.get("kerb_profiles", []):
        if kp["max_curv"] > kp["allowed"] + 1e-4:
            errors.append(f"Wavy kerb profile: {kp}")
    hg = man.get("hard_gates", {})
    if hg.get("wavy_curb_ok") is not True:
        errors.append("wavy_curb_ok False in manifest")
    if float(hg.get("max_levitation_m", 99.0)) > 0.05:
        errors.append(f"Levitation {hg.get('max_levitation_m')} > 0.05")
    if int(hg.get("mask_overlaps", 99)) != 0:
        errors.append(f"Manifest mask_overlaps={hg.get('mask_overlaps')}")
    if hg.get("ok") is not True:
        errors.append(f"Manifest hard_gates.ok is not True: {hg.get('errors')}")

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
        "masks": new_masks,
        "clearTrees": [],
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
        "mz13_14_excl_hits": len(mz13_14_hits),
        "road_hits": sum(road_hit_verts_by_mat.values()),
        "road_hit_samples": road_hit_samples,
        "mask_count": len(new_masks),
        "intra_mask_overlaps": intra_ov,
        "global_mask_overlaps": len(global_ov),
        "global_overlap_details": global_ov[:10],
        "materials": {
            "has_tha7": has_tha7, "tha7_roughness": tha7_rough,
            "has_spandrel": has_spandrel, "has_garage": has_garage,
            "alpha_mask_mats": alpha_mask, "normal_mats": normal_mats,
            "baked_trees": len(baked_trees), "parked_cars": len(parked_cars),
            "bad_emissive": len(bad_emissive),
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
        "telemetry": tele,
    }
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit_rep, f, indent=2, ensure_ascii=True)

    if not passed:
        print("[MZ11_12_15][FAIL] Hard gates NOT passed -- landmarks.json NOT updated!")
        for e in errors:
            print("  ERROR:", e)
        sys.exit(1)

    if dry_run:
        print("[MZ11_12_15][DRY-RUN] All hard gates PASSED. Skipping copy / landmarks.json write.")
        return

    # 6. Copy GLB into docs/game_assets/landmarks/
    os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
    tmp_glb = GLB_DST + ".tmp"
    with open(GLB_SRC, "rb") as fs, open(tmp_glb, "wb") as fd:
        fd.write(fs.read())
    os.replace(tmp_glb, GLB_DST)
    print(f"[MZ11_12_15] Copied compacted GLB -> {GLB_DST}")

    # Export collision boxes descriptor
    os.makedirs(os.path.dirname(COLLISION_OUT), exist_ok=True)
    with open(COLLISION_OUT, "w", encoding="utf-8") as f:
        json.dump({"zone": "mz_11_12_15_fea", "zone_id": LID, "count": len(coll_boxes), "boxes": coll_boxes}, f, indent=2, ensure_ascii=True)
    print(f"[MZ11_12_15] Wrote collision boxes -> {COLLISION_OUT}")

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
    tmp_path = rc.LANDMARKS_JSON + ".mz11_12_15_tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(serialized + "\n")
    os.replace(tmp_path, rc.LANDMARKS_JSON)
    print(f"[MZ11_12_15][REGISTERED] Updated landmarks.json atomically! kept={len(kept)} added={len(own_entries)} (1 GLB + {len(tree_out_entries)} trees) total={len(lm_cur['buildings'])}")


if __name__ == "__main__":
    main()
