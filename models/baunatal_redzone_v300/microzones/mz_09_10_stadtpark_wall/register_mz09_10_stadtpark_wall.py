#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_mz09_10_stadtpark_wall.py -- Hard-Gate Auditor & Locked landmarks.json Registrar
for Microzones MZ-09 & MZ-10 Stadtpark North Residential Wall (bz_mz09_10_stadtpark_wall).

Enforces:
  1. GLB <= 2.50 MiB, valid GLB v2, 0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic, 0 baked 3D trees,
     0 parked cars / origami car materials.
  2. Mandatory DriveSim 3.0.0 material rules:
     - THA7WindowAtlasDE roughness in [0.30, 0.38]
     - SpandrelPanelDE & GarageDoorSteelDE emissiveFactor == [0, 0, 0]
     - alphaMode=MASK botanical foliage material present
     - PBR normalTexture materials present
  3. Exact vertex-level live FSB GM_ASPHALT (mat==0) check: road_hits == 0.
  4. Strict bounding clip inside MZ-09/MZ-10 + northern infill corridor bbox:
     wx in [455, 805], wz in [-810, -555], Z2 guardrail wz <= -355.5 in wx 548.5..646.0.
  5. Intra-GLB mask overlaps == 0 and global mask_overlaps == 0 against ALL existing
     landmarks.json masks (including both legacy `mask` and `masks` list).
  6. Kerb profile audit: wavy_curb_max_curv <= allowed, sqrt(mask_overlaps)==0,
     manifest hard_gates.ok True, max_levitation_m <= 0.05.
  7. Atomic update of landmarks.json under EXTERNALLY held flock /tmp/drivesim_landmarks.lock.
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

LID = "bz_mz09_10_stadtpark_wall"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "mz09_10_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "mz09_10_audit_report.json")
COLLISION_OUT = os.path.join(rc.COLLISION_DIR, "mz_09_10_stadtpark_wall_collisions.json")
BBOX = (455.0, 805.0, -810.0, -555.0)
Z2_GUARD_X = (548.5, 646.0)
Z2_GUARD_MAX_Z = -355.5
ANCHOR = (650.0, -695.0)
RADIUS = 190.0
TILES = [(400, 398), (401, 398)]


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


def boxes_overlap(a, b, eps=1e-3):
    return (
        min(a[1], b[1]) - max(a[0], b[0]) > eps
        and min(a[3], b[3]) - max(a[2], b[2]) > eps
    )


def main():
    dry_run = "--dry-run" in sys.argv
    errors = []

    # 1. Hard gates on exported GLB
    if not os.path.exists(GLB_SRC):
        raise FileNotFoundError(GLB_SRC)
    ok_rc, rep_rc = rc.validate_glb_hard_gates(GLB_SRC, max_mib=2.50)
    size_mib = round(os.path.getsize(GLB_SRC) / 1048576.0, 4)
    print(f"[MZ09_10] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.50 MiB) valid={ok_rc}")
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
    if not has_garage:
        errors.append("Missing GarageDoorSteelDE material")
    if alpha_mask == 0:
        errors.append("Missing alphaMode=MASK botanical foliage material")
    if normal_mats == 0:
        errors.append("Missing PBR normalTexture materials")

    # 2. Exact live FSB asphalt check + strict bbox & Z2 guardrail on ALL GLB vertices
    ts = fsu.FSBSurfaceSampler(TILES, ANCHOR[0], ANCHOR[1], roi=(450.0, 810.0, -815.0, -550.0), cell_size=4.0)
    ax, az = ANCHOR
    ay = ts.hgt_at(ax, az)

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
    guardrail_hits = []
    for mesh in gltf.get("meshes", []):
        for pr in mesh.get("primitives", []):
            mn = mats[pr["material"]]["name"] if "material" in pr else "NONE"
            pos = read_accessor(gltf, raw, bin_off, pr["attributes"]["POSITION"])
            wx = ax + pos[:, 0].astype(np.float64)
            wy = ay + pos[:, 1].astype(np.float64)
            wz = az + pos[:, 2].astype(np.float64)
            all_wx.append(wx)
            all_wy.append(wy)
            all_wz.append(wz)
            oob = (wx < BBOX[0] - 0.01) | (wx > BBOX[1] + 0.01) | (wz < BBOX[2] - 0.01) | (wz > BBOX[3] + 0.01)
            if np.any(oob):
                for ii in np.where(oob)[0][:4]:
                    out_of_bbox.append((mn, round(float(wx[ii]), 2), round(float(wz[ii]), 2)))
            guard = (wx >= Z2_GUARD_X[0]) & (wx <= Z2_GUARD_X[1]) & (wz > Z2_GUARD_MAX_Z)
            if np.any(guard):
                for ii in np.where(guard)[0][:4]:
                    guardrail_hits.append((mn, round(float(wx[ii]), 2), round(float(wz[ii]), 2)))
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
    if guardrail_hits:
        errors.append(f"Z2 guardrail hits: {len(guardrail_hits)} samples={guardrail_hits[:6]}")

    all_wx = np.concatenate(all_wx) if all_wx else np.array([])
    all_wz = np.concatenate(all_wz) if all_wz else np.array([])
    all_wy = np.concatenate(all_wy) if all_wy else np.array([])
    actual_bbox = [
        round(float(all_wx.min()), 2), round(float(all_wx.max()), 2),
        round(float(all_wz.min()), 2), round(float(all_wz.max()), 2),
    ] if len(all_wx) else None
    actual_y = [round(float(all_wy.min()), 2), round(float(all_wy.max()), 2)] if len(all_wy) else None
    print(f"[MZ09_10] Actual vertex bbox: {actual_bbox} y={actual_y} within {list(BBOX)}")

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
    print(f"[MZ09_10] Intra-GLB masks: {len(new_masks)}, overlaps={intra_ov}")

    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    existing_masks = []
    clear_tree_boxes = []
    for b in lm.get("buildings", []):
        bid = str(b.get("id", ""))
        if bid == LID:
            continue
        for m in ([b["mask"]] if isinstance(b.get("mask"), dict) else []) + (b.get("masks") or []):
            if not isinstance(m, dict):
                continue
            box = (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))
            existing_masks.append((bid, box))
        for m in (b.get("clearTrees") or []):
            if not isinstance(m, dict):
                continue
            clear_tree_boxes.append((bid, (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))))

    global_ov = []
    for m in new_masks:
        box = (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))
        for bid, obox in existing_masks:
            if boxes_overlap(box, obox):
                global_ov.append((LID, bid, box, obox))
    if global_ov:
        errors.append(f"Global mask_overlaps={len(global_ov)}: {global_ov[:4]}")
    print(f"[MZ09_10] Global mask overlap check: {len(new_masks)} new masks vs {len(existing_masks)} other masks -> overlaps={len(global_ov)}")

    ct_info = []
    for m in new_masks:
        box = (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))
        for bid, obox in clear_tree_boxes:
            if boxes_overlap(box, obox):
                ct_info.append((m.get("label", ""), bid))
    print(f"[MZ09_10] Informational clearTrees overlaps (non-blocking): {ct_info}")

    # 4. Verify manifest hard gates / kerb profiles / levitation
    hg = man.get("hard_gates", {})
    if hg.get("ok") is not True:
        errors.append(f"Manifest hard_gates.ok is not True: {hg.get('errors')}")
    if float(hg.get("max_levitation_m", 99.0)) > 0.05:
        errors.append(f"Levitation {hg.get('max_levitation_m')} > 0.05")
    if int(hg.get("mask_overlaps", 99)) != 0:
        errors.append(f"Manifest mask_overlaps={hg.get('mask_overlaps')}")
    if hg.get("wavy_curb_ok") is not True:
        errors.append("wavy_curb_ok False in manifest")
    if int(hg.get("road_hits", 99)) != 0:
        errors.append(f"Manifest road_hits={hg.get('road_hits')}")
    tele = man.get("mz09_10_telemetry", {})
    for kp in tele.get("kerb_profiles", []):
        if kp["max_curv"] > kp["allowed"] + 1e-4:
            errors.append(f"Wavy kerb profile: {kp}")

    # Surgical FSB stock-tree suppression: single stock tree at (769.8,-629.3)
    # grows dead-center out of the Row B cobble apron blocking Bay 1 entry
    # (MAP-07 tree-in-solid-pavement). Tight 3.4 x 3.4 m box around its trunk.
    clear_trees = [
        {"minX": 768.10, "maxX": 771.50, "minZ": -631.00, "maxZ": -627.60,
         "label": "mz22_rowB_apron_tree_769p8_m629p3"},
    ]
    for cb in clear_trees:
        assert BBOX[0] <= cb["minX"] < cb["maxX"] <= BBOX[1], f"clearTrees X OOB: {cb}"
        assert BBOX[2] <= cb["minZ"] < cb["maxZ"] <= BBOX[3], f"clearTrees Z OOB: {cb}"
        assert not (Z2_GUARD_X[0] <= cb["minX"] <= Z2_GUARD_X[1] and cb["maxZ"] > Z2_GUARD_MAX_Z)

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
        "clearTrees": clear_trees,
    }
    own_entries = [main_entry]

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
        "actual_y": actual_y,
        "strict_bbox_clip_ok": len(out_of_bbox) == 0,
        "z2_guardrail_hits": len(guardrail_hits),
        "road_hits": sum(road_hit_verts_by_mat.values()),
        "road_hit_samples": road_hit_samples,
        "mask_count": len(new_masks),
        "intra_mask_overlaps": intra_ov,
        "global_mask_overlaps": len(global_ov),
        "global_overlap_details": global_ov[:10],
        "informational_clearTrees_overlaps": ct_info,
        "materials": {
            "has_tha7": has_tha7, "tha7_roughness": tha7_rough,
            "has_spandrel": has_spandrel, "has_garage": has_garage,
            "alpha_mask_mats": alpha_mask, "normal_mats": normal_mats,
            "baked_trees": len(baked_trees), "parked_cars": len(parked_cars),
            "bad_emissive": len(bad_emissive),
        },
        "kerb_profiles": tele.get("kerb_profiles", []),
        "hard_gates_manifest": hg,
        "registered_id": LID,
        "anchor_xz": list(ANCHOR),
        "anchor_y": round(float(ay), 3),
        "radius": RADIUS,
        "collision_boxes_count": len(coll_boxes),
        "telemetry": tele,
    }
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit_rep, f, indent=2, ensure_ascii=True)

    if not passed:
        print("[MZ09_10][FAIL] Hard gates NOT passed -- landmarks.json NOT updated!")
        for e in errors:
            print("  ERROR:", e)
        sys.exit(1)

    if dry_run:
        print("[MZ09_10][DRY-RUN] All hard gates PASSED. Skipping copy / landmarks.json write.")
        return

    # 5. Copy GLB into docs/game_assets/landmarks/
    os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
    tmp_glb = GLB_DST + ".tmp"
    with open(GLB_SRC, "rb") as fs, open(tmp_glb, "wb") as fd:
        fd.write(fs.read())
    os.replace(tmp_glb, GLB_DST)
    print(f"[MZ09_10] Copied compacted GLB -> {GLB_DST}")

    # Export collision boxes descriptor
    os.makedirs(os.path.dirname(COLLISION_OUT), exist_ok=True)
    with open(COLLISION_OUT, "w", encoding="utf-8") as f:
        json.dump({"zone": "mz_09_10_stadtpark_wall", "zone_id": LID, "count": len(coll_boxes), "boxes": coll_boxes}, f, indent=2, ensure_ascii=True)
    print(f"[MZ09_10] Wrote collision boxes -> {COLLISION_OUT}")

    # 6. Atomic update of landmarks.json under EXTERNALLY held flock
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm_cur = json.load(f)
    kept = [b for b in lm_cur.get("buildings", []) if b.get("id") != LID]
    kept_ids = {b.get("id") for b in kept}
    for must in ("theodor_heuss_allee_5_7", "baunatal_garage_row_west", "baunatal_garage_row_east"):
        if must not in kept_ids:
            raise AssertionError(f"Sacred THA entry missing: {must}")
    lm_cur["buildings"] = kept + own_entries
    serialized = json.dumps(lm_cur, indent=2, ensure_ascii=True)
    if any("\u0400" <= ch <= "\u04FF" for ch in serialized):
        raise ValueError("Cyrillic detected in landmarks.json payload")
    tmp_path = rc.LANDMARKS_JSON + ".mz09_10_tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(serialized + "\n")
    os.replace(tmp_path, rc.LANDMARKS_JSON)
    print(f"[MZ09_10][REGISTERED] Updated landmarks.json atomically! kept={len(kept)} added={len(own_entries)} total={len(lm_cur['buildings'])}")


if __name__ == "__main__":
    main()
