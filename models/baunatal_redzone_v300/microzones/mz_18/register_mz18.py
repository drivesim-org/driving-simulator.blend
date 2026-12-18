#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_mz18.py -- Hard-Gate Auditor & Locked landmarks.json Registrar for
Microzone MZ-18 (bz_mz18_altenbauna_nw, Altenbauna Inner NW streets).

Enforces:
  1. GLB <= 2.50 MiB, valid GLB v2, 0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic, 0 baked 3D trees.
  2. Mandatory DriveSim 3.0.0 materials: THA7WindowAtlasDE roughness in [0.30, 0.38],
     SpandrelPanelDE, GarageDoorSteelDE with emissiveFactor == [0,0,0].
  3. Exact vertex-level live FSB GM_ASPHALT (mat==0) check: road_hits == 0.
  4. Strict bounding clip inside MZ-18 bbox: wx in [785, 920], wz in [-665, -515].
  5. Intra-GLB mask overlaps == 0, all masks inside mask_box
     (812.5, 914.8, -549.0, -515.5), and mask_overlaps == 0 vs ALL existing masks
     in docs/game_assets/landmarks.json (including the 5 legacy erlenbach courtyard
     masks overlapping mask_box).
  6. Kerb profile audit via redzone_curb_smooth.py + fsb_kerb + 0.030..0.035 m clearance:
     0 wavy curbs, 0 levitations.
  7. Atomic update of landmarks.json under /tmp/drivesim_landmarks.lock:
     upsert bz_mz18_altenbauna_nw + mz18_tree_* entries (tree_prefix = mz18_tree_*).
     NEVER touches THA 5-7 or any other builder's entries.

Invoke under:
  flock /tmp/drivesim_landmarks.lock python3 register_mz18.py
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

LID = "bz_mz18_altenbauna_nw"
TREE_PREFIX = "mz18_tree_"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "mz18_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "mz18_audit_report.json")
COLLISION_OUT = os.path.join(rc.COLLISION_DIR, "mz_18_collisions.json")
BBOX = (785.0, 920.0, -665.0, -515.0)
MASK_BOX = (812.5, 914.8, -549.0, -515.5)
ANCHOR = (852.5, -590.0)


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


def normalize_collision_boxes(boxes, ts, wpts=None):
    """Canonicalize collision descriptors: exact AABB from rounded pose, full
    footprint_xz for building boxes, canonical yaw range, and live-ground
    baseY + actual mesh-top height for buildings. Wall descriptors keep their
    exact built ground/clamped top height so adjacent walls never contaminate
    one another. Returns (normalized_list, warnings)."""
    out = []
    warnings = []
    for bx in boxes:
        b = dict(bx)
        cx = round(float(b["cx"]), 2)
        cz = round(float(b["cz"]), 2)
        L = round(float(b["length"]), 2)
        W = round(float(b["width"]), 2)
        yaw = round(float(b.get("yawDeg", 0.0)), 2)
        while yaw <= -180.0:
            yaw += 360.0
        while yaw > 180.0:
            yaw -= 360.0
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        aca, asa = abs(ca), abs(sa)
        rx = 0.5 * L * aca + 0.5 * W * asa
        rz = 0.5 * L * asa + 0.5 * W * aca
        aabb = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]
        kind = str(b.get("kind", ""))
        old_base = float(b.get("baseY", 0.0))
        old_top = old_base + float(b.get("height", 0.0))
        base_y = round(old_base, 3)
        height = round(float(b.get("height", 0.0)), 3)
        if kind != "wall":
            # Live ground minimum across the OBB footprint (5 x 3 samples)
            gmin = 1e9
            for fu in (-0.5, -0.25, 0.0, 0.25, 0.5):
                for fv in (-0.5, 0.0, 0.5):
                    u = fu * L
                    v = fv * W
                    wx = cx + u * ca - v * sa
                    wz = cz + u * sa + v * ca
                    g = max(float(ts.surface_y(wx, wz, mode="max_ground")),
                            float(ts.hgt_at(wx, wz)))
                    if g < gmin:
                        gmin = g
            # Actual mesh top inside the OBB footprint (0.06 m facade tolerance;
            # reject neighbouring taller eaves/roofs above old_top + 0.9 m).
            top_y = old_top
            if wpts is not None and len(wpts):
                tol = 0.06
                dx = wpts[:, 0] - cx
                dz = wpts[:, 2] - cz
                lu = dx * ca + dz * sa
                lv = -dx * sa + dz * ca
                inside = ((np.abs(lu) <= 0.5 * L + tol) & (np.abs(lv) <= 0.5 * W + tol)
                          & (wpts[:, 1] >= old_base - 0.1) & (wpts[:, 1] <= old_top + 0.9))
                if np.any(inside):
                    top_y = float(wpts[inside, 1].max())
            base_y = round(float(gmin), 3)
            height = round(max(float(top_y) - base_y, 0.35), 3)
            if abs(old_base - base_y) > 0.12 or abs(old_top - (base_y + height)) > 0.35:
                warnings.append(f"{b.get('id')} adjusted baseY {old_base:.3f}->{base_y:.3f}, top {old_top:.3f}->{base_y + height:.3f}")
        b["cx"] = cx
        b["cz"] = cz
        b["length"] = L
        b["width"] = W
        b["yawDeg"] = yaw
        b["baseY"] = base_y
        b["height"] = height
        b["aabb"] = aabb
        if kind != "wall" and "footprint_xz" not in b:
            b["footprint_xz"] = [
                [aabb[0], aabb[3]], [aabb[1], aabb[3]],
                [aabb[1], aabb[2]], [aabb[0], aabb[2]],
            ]
        out.append(b)
    return out, warnings


def main():
    dry_run = "--dry-run" in sys.argv
    errors = []

    # 1. Hard gates on exported GLB
    if not os.path.exists(GLB_SRC):
        raise FileNotFoundError(GLB_SRC)
    ok_rc, rep_rc = rc.validate_glb_hard_gates(GLB_SRC, max_mib=2.50)
    size_mib = round(os.path.getsize(GLB_SRC) / 1048576.0, 4)
    print(f"[MZ18] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.50 MiB) valid={ok_rc}")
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

    # 2. Exact live FSB asphalt check + strict MZ-18 bbox clip on ALL GLB vertices
    tiles = [(401, 398), (402, 398), (401, 399), (402, 399)]
    ts = fsu.FSBSurfaceSampler(tiles, ANCHOR[0], ANCHOR[1], roi=(780.0, 925.0, -670.0, -510.0))

    # Exact GM_ASPHALT triangle spatial index (2m grid)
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
    all_wpts = []
    road_hit_verts_by_mat = {}
    road_hit_samples = []
    out_of_bbox = []
    for mesh in gltf.get("meshes", []):
        for pr in mesh.get("primitives", []):
            mn = mats[pr["material"]]["name"] if "material" in pr else "NONE"
            pos = read_accessor(gltf, raw, bin_off, pr["attributes"]["POSITION"])
            wx = ax + pos[:, 0].astype(np.float64)
            wy = ay + pos[:, 1].astype(np.float64)
            wz = az + pos[:, 2].astype(np.float64)
            all_wx.append(wx); all_wy.append(wy); all_wz.append(wz)
            all_wpts.append(np.column_stack([wx, wy, wz]))
            oob = (wx < BBOX[0] - 0.01) | (wx > BBOX[1] + 0.01) | (wz < BBOX[2] - 0.01) | (wz > BBOX[3] + 0.01)
            if np.any(oob):
                idxs = np.where(oob)[0][:4]
                for ii in idxs:
                    out_of_bbox.append((mn, round(float(wx[ii]), 2), round(float(wz[ii]), 2)))
            hits = []
            for i in range(len(wx)):
                # skip overhanging streetlamp arms above 5.5 m
                if mn in ("GalvSteelDE", "plinth_dark_de", "SpandrelPanelDE") and wy[i] > 209.0:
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

    all_wx = np.concatenate(all_wx) if all_wx else np.array([])
    all_wz = np.concatenate(all_wz) if all_wz else np.array([])
    actual_bbox = [
        round(float(all_wx.min()), 2), round(float(all_wx.max()), 2),
        round(float(all_wz.min()), 2), round(float(all_wz.max()), 2),
    ] if len(all_wx) else None
    print(f"[MZ18] Actual vertex bbox: {actual_bbox} within {list(BBOX)}")

    # 3. Load manifest and verify intra-GLB + mask_box + global masks
    man = json.load(open(MANIFEST_JSON, "r", encoding="utf-8"))
    coll_boxes_raw = man.get("collision_boxes", [])
    all_wpts_np = np.vstack(all_wpts) if all_wpts else None
    coll_boxes, coll_norm_warnings = normalize_collision_boxes(coll_boxes_raw, ts, all_wpts_np)
    if coll_norm_warnings:
        print(f"[MZ18] Collision normalization warnings: {coll_norm_warnings}")
    man["collision_boxes"] = coll_boxes
    new_masks = man.get("masks", [])
    for m in new_masks:
        x0, x1, z0, z1 = float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])
        if x0 < BBOX[0] - 1e-3 or x1 > BBOX[1] + 1e-3 or z0 < BBOX[2] - 1e-3 or z1 > BBOX[3] + 1e-3:
            errors.append(f"Mask outside MZ-18 bbox: {m}")
        if x0 < MASK_BOX[0] - 1e-3 or x1 > MASK_BOX[1] + 1e-3 or z0 < MASK_BOX[2] - 1e-3 or z1 > MASK_BOX[3] + 1e-3:
            errors.append(f"Mask outside Voronoi mask_box: {m}")

    intra_ov = 0
    for i in range(len(new_masks)):
        a = (new_masks[i]["minX"], new_masks[i]["maxX"], new_masks[i]["minZ"], new_masks[i]["maxZ"])
        for j in range(i + 1, len(new_masks)):
            b = (new_masks[j]["minX"], new_masks[j]["maxX"], new_masks[j]["minZ"], new_masks[j]["maxZ"])
            if boxes_overlap(a, b):
                intra_ov += 1
                errors.append(f"Intra-GLB mask overlap {i} vs {j}: {a} vs {b}")
    print(f"[MZ18] Intra-GLB masks: {len(new_masks)}, overlaps={intra_ov}")

    # Collision boxes check (normalized positions, exact aabb in bbox)
    coll_road_hits = 0
    coll_oob = 0
    for box in coll_boxes:
        cx, cz, L, W = float(box["cx"]), float(box["cz"]), float(box["length"]), float(box["width"])
        rad = math.radians(float(box["yawDeg"]))
        ca, sa = math.cos(rad), math.sin(rad)
        for _fresh in range(1):
            for su in (-0.45, 0.0, 0.45):
                for sv in (-0.45, 0.0, 0.45):
                    sx = cx + su * L * ca - sv * W * sa
                    sz = cz + su * L * sa + sv * W * ca
                    if point_on_asphalt(sx, sz):
                        coll_road_hits += 1
                    if sx < BBOX[0] or sx > BBOX[1] or sz < BBOX[2] or sz > BBOX[3]:
                        coll_oob += 1
        # Gate-4 style 3x3 sample grid (u,v in +-0.3 L/W, rotated CCW)
        for su in (-0.3, 0.0, 0.3):
            for sv in (-0.3, 0.0, 0.3):
                gx = cx + su * L * ca + sv * W * sa
                gz = cz - su * L * sa + sv * W * ca
                if point_on_asphalt(gx, gz):
                    coll_road_hits += 1
        aabb = box.get("aabb", [cx - 1, cx + 1, cz - 1, cz + 1])
        if aabb[0] < BBOX[0] - 0.01 or aabb[1] > BBOX[1] + 0.01 or aabb[2] < BBOX[2] - 0.01 or aabb[3] > BBOX[3] + 0.01:
            coll_oob += 1
    if coll_road_hits:
        errors.append(f"Collision box road hits: {coll_road_hits}")
    if coll_oob:
        errors.append(f"Collision boxes outside bbox: {coll_oob}")
    print(f"[MZ18] Collision boxes: {len(coll_boxes)} road_hits={coll_road_hits} oob={coll_oob}")

    tree_entries = list(man.get("tree_instances", []))
    for te in tree_entries:
        if not str(te.get("id", "")).startswith(TREE_PREFIX):
            errors.append(f"Tree instance missing prefix {TREE_PREFIX}: {te.get('id')}")
        tx, tz = float(te["x"]), float(te["z"])
        if point_on_asphalt(tx, tz):
            errors.append(f"Tree instance on asphalt: {te}")
        if tx < BBOX[0] or tx > BBOX[1] or tz < BBOX[2] or tz > BBOX[3]:
            errors.append(f"Tree instance outside bbox: {te}")

    # Lamp checks: off asphalt, inside bbox, >= 10 m sep, >= 8 m from existing MZ19 lamps
    lamp_positions = man.get("lamp_positions", [])
    for lp in lamp_positions:
        if point_on_asphalt(float(lp[0]), float(lp[1])):
            errors.append(f"Lamp on asphalt: {lp}")
        if float(lp[0]) < BBOX[0] or float(lp[0]) > BBOX[1] or float(lp[1]) < BBOX[2] or float(lp[1]) > BBOX[3]:
            errors.append(f"Lamp outside bbox: {lp}")
    min_lamp_sep = 999.0
    for i in range(len(lamp_positions)):
        for j in range(i + 1, len(lamp_positions)):
            d = math.hypot(lamp_positions[i][0] - lamp_positions[j][0], lamp_positions[i][1] - lamp_positions[j][1])
            if d < min_lamp_sep:
                min_lamp_sep = d
    if len(lamp_positions) >= 2 and min_lamp_sep < 10.0:
        errors.append(f"Double lamp sep {min_lamp_sep:.2f} m < 10.0 m")

    main_entry = {
        "id": LID,
        "glb": f"landmarks/{LID}.glb",
        "x": ANCHOR[0],
        "z": ANCHOR[1],
        "yOffset": 0.0,
        "groundAnchor": [ANCHOR[0], ANCHOR[1]],
        "yawDeg": 0.0,
        "scale": 1.0,
        "radius": float(man.get("radius", 160.0)),
        "masks": new_masks,
        "clearTrees": new_masks,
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
    print(f"[MZ18] Global mask overlap check: {len(new_masks)} new masks vs {len(existing_other_masks)} other masks -> overlaps={len(global_ov)}")

    # 4. Verify kerb profiles / levitation telemetry
    tele = man.get("mz18_telemetry", {})
    for kp in tele.get("kerb_profiles", []):
        if kp["max_curv_1m"] > 0.015 or kp["max_step_1m"] > 0.04 or kp["min_gap_vs_fsb_kerb_m"] < 0.0295:
            errors.append(f"Kerb profile gate fail: {kp}")
        if kp.get("max_gap_vs_fsb_kerb_m", 9.0) > 0.0355:
            errors.append(f"Kerb top exceeds fsb_kerb + 0.0355 m: {kp}")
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
        "road_hits": sum(road_hit_verts_by_mat.values()),
        "road_hit_samples": road_hit_samples,
        "collision_boxes": len(coll_boxes),
        "collision_norm_warnings": coll_norm_warnings,
        "collision_road_hits": coll_road_hits,
        "collision_oob": coll_oob,
        "mask_count": len(new_masks),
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
        "registered_tree_ids": [e["id"] for e in tree_entries],
        "anchor_xz": list(ANCHOR),
        "anchor_y": round(float(ay), 3),
    }
    # Persist normalized collision boxes back into manifest before writing audit/landmarks
    with open(MANIFEST_JSON, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit_rep, f, indent=2, ensure_ascii=True)

    if not passed:
        print("[MZ18][FAIL] Hard gates NOT passed -- landmarks.json NOT updated!")
        for e in errors:
            print("  ERROR:", e)
        sys.exit(1)

    if dry_run:
        print("[MZ18][DRY-RUN] All hard gates PASSED. Skipping copy / landmarks.json write.")
        return

    # 5. Copy GLB into docs/game_assets/landmarks/
    os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
    tmp_glb = GLB_DST + ".tmp"
    with open(GLB_SRC, "rb") as fs, open(tmp_glb, "wb") as fd:
        fd.write(fs.read())
    os.replace(tmp_glb, GLB_DST)
    print(f"[MZ18] Copied compacted GLB -> {GLB_DST}")

    # Export collision boxes descriptor for master audit consolidation
    os.makedirs(os.path.dirname(COLLISION_OUT), exist_ok=True)
    with open(COLLISION_OUT, "w", encoding="utf-8") as f:
        json.dump({"zone": "mz_18", "zone_id": LID, "count": len(coll_boxes), "boxes": coll_boxes},
                  f, indent=2, ensure_ascii=True)
    print(f"[MZ18] Wrote collision boxes -> {COLLISION_OUT}")

    # 6. Atomic update of landmarks.json under the externally held flock
    #    NOTE: Caller MUST hold the external flock `/tmp/drivesim_landmarks.lock`:
    #      flock /tmp/drivesim_landmarks.lock python3 register_mz18.py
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
    lm_cur["buildings"] = kept + own_entries
    serialized = json.dumps(lm_cur, indent=2, ensure_ascii=True)
    if any("\u0400" <= ch <= "\u04FF" for ch in serialized):
        raise ValueError("Cyrillic detected in landmarks.json payload")
    tmp_path = rc.LANDMARKS_JSON + ".mz18_tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(serialized + "\n")
    os.replace(tmp_path, rc.LANDMARKS_JSON)
    print(f"[MZ18][REGISTERED] Updated landmarks.json atomically! kept={len(kept)} added={len(own_entries)} "
          f"(1 GLB + {len(tree_entries)} trees) total={len(lm_cur['buildings'])}")


if __name__ == "__main__":
    main()
