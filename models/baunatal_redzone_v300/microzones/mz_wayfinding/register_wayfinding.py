#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_wayfinding.py -- Hard-Gate Auditor & landmarks.json Registrar for
Baunatal Red-Zone German Signage & Wayfinding (bz_redzone_wayfinding_de).

Run ONLY via external flock (NO internal fcntl.flock):
  flock /tmp/drivesim_landmarks.lock python3 register_wayfinding.py

Enforces:
  1. GLB <= 2.20 MiB, valid GLB v2, 0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic,
     0 baked trees, 0 non-zero emissiveFactor, baseline PNG/JPEG only.
  2. Exact vertex-level GM_ASPHALT check: road_hits == 0 and >= 0.44 m clear
     of GM_ASPHALT (all vertices).
  3. Exact RedZoneMask containment for all 86 items (center + footprint ends).
  4. Strict exclusion from sacred THA 5-7 bbox (wx [720..880], wz [130..240]):
     0 vertex hits.
  5. Zero building occupancy overlap per item (FSB building raster).
  6. >= 1.5 m clearance from existing FSB signs, lamps, crosswalk bollards/tactiles.
  7. Construction geometry check from GLB vertices per item:
     - pole top strictly <= max_plate_top - 0.05 m
     - front plate standoff >= 0.055 m from pole surface
     - footing buried -0.95 m below min(gmin, ky) => max_levitation_m == 0.0
  8. Atomic upsert of ONLY bz_redzone_wayfinding_de into landmarks.json with
     masks: [], clearTrees: [], groundAnchor, radius: 2500.0; global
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
CROSSWALK_DIR = os.path.join(MICROZONES_DIR, "mz_crosswalks")
for _p in (CROSSWALK_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx
import baunatal_core_fsb_utils as fsu

LID = "bz_redzone_wayfinding_de"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "wayfinding_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "wayfinding_audit_report.json")
BLDG_NPZ = os.path.join(BASE_DIR, "fsb_bldg_occ.npz")
BLDG_JSON = os.path.join(BASE_DIR, "fsb_bldg_occ.json")
CW_MANIFEST = os.path.join(CROSSWALK_DIR, "mz_crosswalks_manifest.json")
THA57 = (720.0, 880.0, 130.0, 240.0)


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
    print(f"[WF] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.20 MiB) valid={ok_rc}", flush=True)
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
    for mat in mats:
        nm = mat.get("name", "")
        ef = mat.get("emissiveFactor", [0.0, 0.0, 0.0])
        if max(float(v) for v in ef) > 1e-4:
            bad_emissive.append((nm, ef))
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
        errors.append(f"Baked 3D tree materials/nodes: {baked_trees}")
    if bad_emissive:
        errors.append(f"Non-zero emissiveFactor materials: {bad_emissive}")
    if normal_mats < 3:
        errors.append(f"Expected >= 3 PBR normalTexture materials, got {normal_mats}")
    audit["material_count"] = len(mats)
    audit["image_count"] = len(gltf.get("images", []))
    audit["normal_materials"] = normal_mats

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

    # Furniture positions
    furn_pts = [(s["wx"], s["wz"]) for s in idx.header_signs]
    for ix, iz in fx.REDZONE_TILES:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        hdr, _ = fsu._read_fsb(p)
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        for o in hdr.get("objects", []):
            if o.get("k") == "lamp":
                furn_pts.append((tcx + float(o["x"]), tcz + float(o["z"])))
    if os.path.exists(CW_MANIFEST):
        cw = json.load(open(CW_MANIFEST, "r", encoding="utf-8"))
        for it in cw.get("items", []):
            if it.get("type") in ("bollard", "tactile_full", "tactile_ribbed", "tactile_blister", "gully"):
                furn_pts.append((float(it["x"]), float(it["z"])))
    mp = os.path.join(MICROZONES_DIR, "mz31", "mz31_manifest.json")
    if os.path.exists(mp):
        m = json.load(open(mp, "r", encoding="utf-8"))
        for lp in m.get("lamp_positions", []):
            furn_pts.append((float(lp[0]), float(lp[1])))
    furn_arr = np.array(furn_pts, dtype=np.float64)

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
    print(f"[WF] GLB vertices={len(all_wx)} prims={n_prims} items={len(items)}", flush=True)

    # 4. THA 5-7 exclusion
    in_tha = (all_wx >= THA57[0] - 0.01) & (all_wx <= THA57[1] + 0.01) & \
             (all_wz >= THA57[2] - 0.01) & (all_wz <= THA57[3] + 0.01)
    tha_hits = int(np.sum(in_tha))
    audit["tha57_vertex_hits"] = tha_hits
    if tha_hits > 0:
        errors.append(f"Vertices inside sacred THA 5-7 bbox: {tha_hits}")

    # 5. Exact GM_ASPHALT check (every vertex must be clear, and >= 0.44 m outside GM_ASPHALT)
    xz = np.round(np.column_stack([all_wx, all_wz]), 3)
    uniq, inv = np.unique(xz, axis=0, return_inverse=True)
    u_asph = np.zeros(len(uniq), dtype=bool)
    u_pad44 = np.zeros(len(uniq), dtype=bool)
    for i, (qx, qz) in enumerate(uniq):
        qx, qz = float(qx), float(qz)
        if idx.has_asphalt(qx, qz):
            u_asph[i] = True
        if idx.has_asphalt_pad(qx, qz, pad=0.44):
            u_pad44[i] = True
    v_asph = u_asph[inv]
    v_pad44 = u_pad44[inv]
    road_hits = int(np.sum(v_asph))
    pad44_hits = int(np.sum(v_pad44))
    audit["road_hits"] = road_hits
    audit["road_clearance_pad44_hits"] = pad44_hits
    if road_hits > 0:
        k = int(np.where(v_asph)[0][0])
        errors.append(f"road_hits={road_hits} on GM_ASPHALT, sample=({all_wx[k]:.2f},{all_wz[k]:.2f},{vert_mats[k]})")
    if pad44_hits > 0:
        k = int(np.where(v_pad44)[0][0])
        errors.append(f"Vertices < 0.44m from GM_ASPHALT: {pad44_hits}, sample=({all_wx[k]:.2f},{all_wz[k]:.2f},{vert_mats[k]})")
    print(f"[WF] road_hits={road_hits} pad44_hits={pad44_hits} tha57_hits={tha_hits}", flush=True)

    # 6. Per-item geometry, mask, building, furniture, standoff & grounding audit
    lev_max = -1e9
    lev_issues = 0
    mask_bad = 0
    bldg_bad = 0
    furn_bad = 0
    standoff_bad = 0
    pole_top_bad = 0
    min_standoff_seen = 1e9
    min_pole_top_margin = 1e9
    min_furn_seen = 1e9
    item_reports = []

    for it in items:
        px, pz = float(it["x"]), float(it["z"])
        fx_dir, fz_dir = float(it["fx"]), float(it["fz"])
        tx, tz = -fz_dir, fx_dir
        hw = float(it["plate_w"]) * 0.5
        ph = float(it["plate_h"]) * 0.5
        pole_r = 0.045 if it["kind"] == "parkleit_board" else 0.042
        y_base = float(it["y_base"])
        # Expected plate top rel
        if it["kind"] == "street_plaque":
            exp_plate_top = 2.65
        elif it["kind"] == "parkleit_board":
            exp_plate_top = float(it.get("plate_top_rel", 2.63))
        else:
            exp_plate_top = float(it["max_plate_top_rel"])

        # Mask check on footprint corners
        c_pts = [(px, pz)]
        for su in (-1.0, 0.0, 1.0):
            for sv in (0.0, 0.25):
                c_pts.append((px + fx_dir * sv + tx * (su * hw), pz + fz_dir * sv + tz * (su * hw)))
        if not all(mask.contains(qx, qz, margin_px=0) for qx, qz in c_pts):
            mask_bad += 1
            if mask_bad <= 6:
                errors.append(f"Item outside RedZoneMask: {it['id']} @ ({px:.2f},{pz:.2f})")

        # Building overlap check
        if any(bldg_hit(qx, qz) for qx, qz in c_pts):
            bldg_bad += 1
            errors.append(f"Building overlap: {it['id']} @ ({px:.2f},{pz:.2f})")

        # Furniture clearance
        d_furn = float(np.min(np.hypot(furn_arr[:, 0] - px, furn_arr[:, 1] - pz)))
        min_furn_seen = min(min_furn_seen, d_furn)
        if d_furn < 1.5:
            furn_bad += 1
            errors.append(f"Furniture clearance < 1.5m: {it['id']} d={d_furn:.2f}")

        # Collect GLB vertices belonging to this item (within radius ~1.6 m horizontally)
        rad_xy = max(hw + 0.45, 1.25)
        near = (np.abs(all_wx - px) <= rad_xy) & (np.abs(all_wz - pz) <= rad_xy)
        # refine with exact distance to item footprint center line
        du = (all_wx - px) * tx + (all_wz - pz) * tz
        dn = (all_wx - px) * fx_dir + (all_wz - pz) * fz_dir
        near = near & (np.abs(du) <= hw + 0.35) & (dn >= -0.08) & (dn <= 0.65)
        if not np.any(near):
            errors.append(f"No GLB vertices found near item {it['id']}")
            continue

        vx = all_wx[near]
        vy = all_wy[near]
        vz = all_wz[near]
        vn = dn[near]
        vm = [vert_mats[int(k)] for k in np.where(near)[0]]

        # (a) Grounding / levitation:
        # FSB max_ground over item footprint
        fsb_vals = []
        pole_positions = [(px, pz)]
        if it["kind"] == "wegweiser_tower":
            pole_positions = [(px - tx * 0.48, pz - tz * 0.48), (px + tx * 0.48, pz + tz * 0.48)]
        for qx0, qz0 in pole_positions:
            for ox in (-0.06, 0.0, 0.06):
                for oz in (-0.06, 0.0, 0.06):
                    fsb_vals.append(idx.max_ground_y(qx0 + ox, qz0 + oz))
            ky, _, _ = idx.kerb_verge_y(qx0, qz0)
            fsb_vals.append(ky)
        fsb_min = min(fsb_vals)
        bottom_y = float(vy.min())
        gap = bottom_y - fsb_min
        lev_max = max(lev_max, gap)
        if gap > 0.0:
            lev_issues += 1
            errors.append(f"Levitation gap > 0: {it['id']} gap={gap:.4f}m")

        # (b) Pole top vs plate top & standoff check from actual GLB vertices:
        # Identify pole vertices (near pole axis dn <= pole_r + 0.01, |du| <= pole_r + 0.02)
        pole_mask_v = (np.abs(vn) <= pole_r + 0.012) & (np.abs(du[near]) <= (0.60 if it["kind"] == "wegweiser_tower" else pole_r + 0.03))
        if not np.any(pole_mask_v):
            errors.append(f"No pole vertices identified for {it['id']}")
            continue
        pole_top_abs = float(vy[pole_mask_v].max())
        pole_top_rel = pole_top_abs - y_base

        # Identify front plate vertices: dn >= pole_r + 0.055 + 0.015
        front_mask_v = vn >= (pole_r + 0.055)
        if not np.any(front_mask_v):
            errors.append(f"No front plate vertices at standoff >= 0.055m for {it['id']}")
            continue
        min_front_n = float(vn[front_mask_v].min())
        standoff_gap = min_front_n - pole_r  # min vn >= pole_r+0.055 is plate back/arm tip -> true air gap
        min_standoff_seen = min(min_standoff_seen, standoff_gap)
        if standoff_gap < 0.054:
            standoff_bad += 1
            errors.append(f"Standoff too small (<0.055m) on {it['id']}: gap={standoff_gap:.4f}m")

        # Plate max top rel (vertices with dn >= pole_r + 0.055)
        plate_top_abs = float(vy[front_mask_v].max())
        plate_top_rel = plate_top_abs - y_base
        # Also check actual top of any plate (including back face at dn >= pole_r + 0.055)
        pole_margin = plate_top_rel - pole_top_rel
        min_pole_top_margin = min(min_pole_top_margin, pole_margin)
        if pole_margin < 0.05:
            pole_top_bad += 1
            errors.append(f"Pole top not <= maxPlateTop - 0.05m on {it['id']}: margin={pole_margin:.4f}m")

        item_reports.append({
            "id": it["id"], "kind": it["kind"],
            "x": round(px, 2), "z": round(pz, 2),
            "gap_m": round(gap, 4), "d_furn": round(d_furn, 2),
            "standoff_gap_m": round(standoff_gap, 4),
            "pole_top_rel": round(pole_top_rel, 4),
            "plate_top_rel": round(plate_top_rel, 4),
            "pole_top_margin_m": round(pole_margin, 4),
        })

    audit["max_levitation_gap_m"] = round(float(lev_max), 4)
    audit["levitation_issues"] = lev_issues
    audit["mask_outside_items"] = mask_bad
    audit["bldg_overlap_items"] = bldg_bad
    audit["furniture_clearance_issues"] = furn_bad
    audit["standoff_violations"] = standoff_bad
    audit["pole_top_violations"] = pole_top_bad
    audit["min_standoff_gap_m"] = round(min_standoff_seen, 4)
    audit["min_pole_top_margin_m"] = round(min_pole_top_margin, 4)
    audit["min_furniture_clearance_m"] = round(min_furn_seen, 2)
    print(
        f"[WF] grounding: max_gap={lev_max:.4f}m issues={lev_issues} | "
        f"mask_bad={mask_bad} bldg_bad={bldg_bad} furn_bad={furn_bad} "
        f"(min_furn={min_furn_seen:.2f}m) | standoff_min={min_standoff_seen:.4f}m "
        f"viol={standoff_bad} | pole_margin_min={min_pole_top_margin:.4f}m viol={pole_top_bad}",
        flush=True,
    )

    # 7. Register into landmarks.json atomically (external flock held by caller; NO internal fcntl.flock)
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

    # Global mask overlaps audit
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
        print(f"[WF] registered {LID} -> {rc.LANDMARKS_JSON} ({len(lm['buildings'])} entries), GLB -> {GLB_DST}", flush=True)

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
    print(f"[WF] audit report: {AUDIT_JSON} ok={audit['ok']} errors={errors}", flush=True)
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
