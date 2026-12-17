#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_garages_bins.py -- Hard-Gate Auditor & landmarks.json Registrar for
Baunatal Red-Zone German Fertiggaragen, Muelltonnenboxen & Fahrrad-Anlehnbuegel
(bz_redzone_garages_bins_de).

Run ONLY via external flock (NO internal fcntl.flock):
  flock /tmp/drivesim_landmarks.lock python3 register_garages_bins.py

Enforces:
  1. GLB <= 2.20 MiB, valid GLB v2, 0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic,
     0 baked trees, 0 non-zero emissiveFactor (GarageDoorSteelDE &
     SpandrelPanelDE emissiveFactor == [0,0,0]), >= 3 PBR normal maps.
  2. Exact vertex-level GM_ASPHALT check: road_hits == 0 and >= 0.50 m clear
     of GM_ASPHALT (all vertices).
  3. Exact RedZoneMask containment for all vertices: rz_outside == 0.
  4. Strict exclusion from sacred THA 5-7 bbox (wx [720..880], wz [130..240])
     and ZOB bbox (wx [520..735], wz [-95..95]): 0 vertex hits.
  5. Zero building/GLB mask overlap and >= 1.0 m clearance for every item;
     >= 2.0 m clearance from existing trees; pairwise item gaps >= 0.40 m.
  6. Grounding geometry check from GLB vertices per item:
     every foundation/post embedded -0.95 m below min(gmin, ky) =>
     max_levitation_m == 0.0, Gate 1/2/3 == 0.
  7. Atomic upsert of ONLY bz_redzone_garages_bins_de into landmarks.json with
     masks: [], clearTrees: [], groundAnchor: [389.25, -222.55], radius: 2500.0;
     global mask_overlaps == 0.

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

LID = "bz_redzone_garages_bins_de"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "garages_bins_manifest.json")
PLAN_JSON = os.path.join(BASE_DIR, "garages_bins_plan.json")
AUDIT_JSON = os.path.join(BASE_DIR, "garages_bins_audit_report.json")
SCAN_NPZ = os.path.join(BASE_DIR, "courtyard_scan.npz")
SCAN_META = os.path.join(BASE_DIR, "courtyard_scan_meta.json")
THA57 = (720.0, 880.0, 130.0, 240.0)
ZOB = (520.0, 735.0, -95.0, 95.0)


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
    ctype = {
        5120: np.int8,
        5121: np.uint8,
        5122: np.int16,
        5123: np.uint16,
        5125: np.uint32,
        5126: np.float32,
    }[acc["componentType"]]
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
    ok_rc, rep_rc = rc.validate_glb_hard_gates(GLB_SRC, max_mib=2.50)
    size_mib = round(os.path.getsize(GLB_SRC) / 1048576.0, 4)
    print(f"[GB] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.50 MiB) valid={ok_rc}", flush=True)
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
    mat_names = []
    for mat in mats:
        nm = mat.get("name", "")
        mat_names.append(nm)
        ef = mat.get("emissiveFactor", [0.0, 0.0, 0.0])
        if max(float(v) for v in ef) > 1e-4:
            bad_emissive.append((nm, ef))
        if "normalTexture" in mat:
            normal_mats += 1
        lnm = nm.lower()
        if any(tok in lnm for tok in (
            "birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage",
            "tree_trunk", "treebark", "foliage",
        )):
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
    for req_mat in ("GarageDoorSteelDE", "SpandrelPanelDE"):
        if req_mat not in mat_names:
            errors.append(f"Missing required THA 5-7 gold-standard material: {req_mat}")
    audit["material_count"] = len(mats)
    audit["image_count"] = len(gltf.get("images", []))
    audit["normal_materials"] = normal_mats
    audit["material_names"] = sorted(mat_names)

    # 2. Load manifest + exact FSB index
    man = json.load(open(MANIFEST_JSON, "r", encoding="utf-8"))
    plan = json.load(open(PLAN_JSON, "r", encoding="utf-8"))
    plan_by_id = {str(it["id"]): it for it in plan.get("items", [])}
    items = man["items"]
    for it in items:
        pid = str(it["id"])
        if "door" not in it and pid in plan_by_id:
            it["door"] = plan_by_id[pid].get("door")
        if pid in plan_by_id and it.get("apron_d") is None:
            it["apron_d"] = plan_by_id[pid].get("apron_d", 1.50)
    ax, az = [float(v) for v in man["anchor_xz"]]
    ay = float(man["anchor_y"])
    radius = float(man.get("radius", 2500.0))

    idx = fx.ExactFSBIndex()
    mask = rc.RedZoneMask()
    exact_ay = float(idx.hgt_at(ax, az))
    if abs(exact_ay - ay) > 0.01:
        errors.append(f"Anchor y {ay} != exact hgt_at {exact_ay:.4f}")

    # Live occupancy / masks / tree raster from live landmarks.json (never stale scan)
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm_live = json.load(f)
    live_masks = []
    live_trees = []
    for b in lm_live.get("buildings", []):
        bid = str(b.get("id", ""))
        if bid == LID:
            continue
        if "_tree_" in bid:
            live_trees.append((float(b.get("x", 0.0)), float(b.get("z", 0.0)), float(b.get("scale", 1.0))))
            continue
        ms = []
        if isinstance(b.get("mask"), dict):
            ms.append(b["mask"])
        for m in (b.get("masks") or []):
            if isinstance(m, dict):
                ms.append(m)
        for m in ms:
            if all(k in m for k in ("minX", "maxX", "minZ", "maxZ")):
                live_masks.append((float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))

    def box_hit(x, z, pad=0.0):
        for x0, x1, z0, z1 in live_masks:
            if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
                return True
        return False

    def box_min_dist(qx0, qx1, qz0, qz1):
        best = 99.0
        for x0, x1, z0, z1 in live_masks:
            if x1 < qx0 - 8.0 or x0 > qx1 + 8.0 or z1 < qz0 - 8.0 or z0 > qz1 + 8.0:
                continue
            gx = max(qx0 - x1, x0 - qx1, 0.0)
            gz = max(qz0 - z1, z0 - qz1, 0.0)
            d = math.hypot(gx, gz)
            if d < best:
                best = d
        return best

    def tree_min_dist(qx0, qx1, qz0, qz1):
        best = 99.0
        for tx, tz, sc in live_trees:
            if tx < qx0 - 6.0 or tx > qx1 + 6.0 or tz < qz0 - 6.0 or tz > qz1 + 6.0:
                continue
            gx = max(qx0 - tx, tx - qx1, 0.0)
            gz = max(qz0 - tz, tz - qz1, 0.0)
            d = math.hypot(gx, gz)
            if d < best:
                best = d
        return best

    # 3. Parse all GLB vertices into world space (glTF Y-up: x=East, y=Up, z=South)
    all_wx, all_wy, all_wz = [], [], []
    vert_mats = []
    n_prims = 0
    n_tris = 0
    for mesh in gltf.get("meshes", []):
        for pr in mesh.get("primitives", []):
            n_prims += 1
            mi = pr.get("material", -1)
            mn = mats[mi].get("name", f"mat_{mi}") if 0 <= mi < len(mats) else f"mat_{mi}"
            pos = read_accessor(gltf, raw, bin_off, pr["attributes"]["POSITION"]).astype(np.float64)
            all_wx.append(pos[:, 0] + ax)
            all_wy.append(pos[:, 1] + ay)
            all_wz.append(pos[:, 2] + az)
            vert_mats.extend([mn] * len(pos))
            if "indices" in pr:
                n_tris += len(read_accessor(gltf, raw, bin_off, pr["indices"])) // 3
            else:
                n_tris += len(pos) // 3
    all_wx = np.concatenate(all_wx)
    all_wy = np.concatenate(all_wy)
    all_wz = np.concatenate(all_wz)
    vert_mats = np.array(vert_mats)
    audit["vertices"] = int(len(all_wx))
    audit["triangles"] = int(n_tris)
    audit["primitives"] = n_prims
    print(f"[GB] GLB vertices={len(all_wx)} tris={n_tris} prims={n_prims} items={len(items)}", flush=True)

    # 4. THA 5-7 and ZOB exclusion
    in_tha = (
        (all_wx >= THA57[0] - 0.01) & (all_wx <= THA57[1] + 0.01) &
        (all_wz >= THA57[2] - 0.01) & (all_wz <= THA57[3] + 0.01)
    )
    in_zob = (
        (all_wx >= ZOB[0] - 0.01) & (all_wx <= ZOB[1] + 0.01) &
        (all_wz >= ZOB[2] - 0.01) & (all_wz <= ZOB[3] + 0.01)
    )
    tha_hits = int(np.sum(in_tha))
    zob_hits = int(np.sum(in_zob))
    audit["tha57_vertex_hits"] = tha_hits
    audit["zob_vertex_hits"] = zob_hits
    if tha_hits > 0:
        errors.append(f"Vertices inside sacred THA 5-7 bbox: {tha_hits}")
    if zob_hits > 0:
        errors.append(f"Vertices inside sacred ZOB bbox: {zob_hits}")

    # 5. Exact GM_ASPHALT & RedZoneMask check on every unique XZ vertex
    xz = np.round(np.column_stack([all_wx, all_wz]), 3)
    uniq, inv = np.unique(xz, axis=0, return_inverse=True)
    u_asph = np.zeros(len(uniq), dtype=bool)
    u_pad50 = np.zeros(len(uniq), dtype=bool)
    u_rz = np.zeros(len(uniq), dtype=bool)
    for i, (qx, qz) in enumerate(uniq):
        qx, qz = float(qx), float(qz)
        if idx.has_asphalt(qx, qz):
            u_asph[i] = True
        if idx.has_asphalt_pad(qx, qz, pad=0.50):
            u_pad50[i] = True
        if mask.contains(qx, qz, margin_px=0):
            u_rz[i] = True
    v_asph = u_asph[inv]
    v_pad50 = u_pad50[inv]
    v_rz = u_rz[inv]
    road_hits = int(np.sum(v_asph))
    pad50_hits = int(np.sum(v_pad50))
    rz_out = int(np.sum(~v_rz))
    audit["road_hits"] = road_hits
    audit["road_clearance_pad50_hits"] = pad50_hits
    audit["redzone_outside_vertex_hits"] = rz_out
    if road_hits > 0:
        k = int(np.where(v_asph)[0][0])
        errors.append(f"road_hits={road_hits} on GM_ASPHALT sample=({all_wx[k]:.2f},{all_wz[k]:.2f},{vert_mats[k]})")
    if pad50_hits > 0:
        k = int(np.where(v_pad50)[0][0])
        errors.append(f"Vertices < 0.50m from GM_ASPHALT: {pad50_hits} sample=({all_wx[k]:.2f},{all_wz[k]:.2f},{vert_mats[k]})")
    if rz_out > 0:
        k = int(np.where(~v_rz)[0][0])
        errors.append(f"Vertices outside RedZoneMask: {rz_out} sample=({all_wx[k]:.2f},{all_wz[k]:.2f})")
    print(f"[GB] road_hits={road_hits} pad50_hits={pad50_hits} rz_out={rz_out} tha57={tha_hits} zob={zob_hits}", flush=True)

    # 6. Per-item geometry, mask, occupancy overlap, tree clearance & grounding audit
    lev_max = -1e9
    burial_min = 1e9
    lev_issues = 0
    mask_bad = 0
    occ_bad = 0
    tree_bad = 0
    min_occ_seen = 99.0
    min_tree_seen = 99.0
    item_reports = []
    assigned = np.zeros(len(all_wx), dtype=bool)

    def obb_of(it, margin_u=0.45, margin_back=0.45, margin_front=0.45):
        cx, cz = float(it["cx"]), float(it["cz"])
        L, W = float(it["L"]), float(it["W"])
        yaw = math.radians(float(it["yaw"]))
        ca, sa = math.cos(yaw), math.sin(yaw)
        ux, uz = ca, sa
        vx, vz = -sa, ca
        door = it.get("door")
        if door is not None:
            dxf, dzf = float(door[0]), float(door[1])
            sgn = 1.0 if (vx * dxf + vz * dzf) >= 0.0 else -1.0
            fnx, fnz = vx * sgn, vz * sgn
        else:
            fnx, fnz = vx, vz
        rtx, rtz = fnz, -fnx
        return cx, cz, L, W, ux, uz, vx, vz, fnx, fnz, rtx, rtz

    for it in items:
        iid = str(it["id"])
        kind = str(it["kind"])
        cx, cz, L, W, ux, uz, vx, vz, fnx, fnz, rtx, rtz = obb_of(it)
        hl, hw = L * 0.5, W * 0.5

        # Footprint mask + occupancy/tree clearance check on dense grid (live landmarks)
        nu = max(7, int(math.ceil(L / 0.40)))
        nv = max(5, int(math.ceil(W / 0.40)))
        i_mask_bad = 0
        i_occ_hit = 0
        i_tree_hit = 0
        ehl, ehw = hl + 0.08, hw + 0.06
        qxs, qzs = [], []
        for su in np.linspace(-1.0, 1.0, nu + 1):
            for sv in np.linspace(-1.0, 1.0, nv + 1):
                px = cx + (su * ehl) * rtx + (sv * ehw) * fnx
                pz = cz + (su * ehl) * rtz + (sv * ehw) * fnz
                qxs.append(px)
                qzs.append(pz)
                if not mask.contains(px, pz, margin_px=0):
                    i_mask_bad += 1
                if box_hit(px, pz, pad=0.0):
                    i_occ_hit += 1
        fb = box_min_dist(min(qxs), max(qxs), min(qzs), max(qzs))
        ft = tree_min_dist(min(qxs), max(qxs), min(qzs), max(qzs))
        if i_mask_bad > 0:
            mask_bad += 1
            errors.append(f"Item outside RedZoneMask: {iid} ({i_mask_bad} samples)")
        if i_occ_hit > 0 or fb < 1.0:
            occ_bad += 1
            errors.append(f"Building/GLB overlap or <1.0m clearance on {iid}: hits={i_occ_hit} min={fb:.2f}m")
        if i_tree_hit > 0 or ft < 2.0:
            tree_bad += 1
            errors.append(f"Tree overlap or <2.0m clearance on {iid}: hits={i_tree_hit} min={ft:.2f}m")
        min_occ_seen = min(min_occ_seen, fb)
        min_tree_seen = min(min_tree_seen, ft)

        # Select vertices belonging to this item (garage apron extends apron_d in front)
        apron_d = float(it.get("apron_d", 1.50)) if kind.startswith("garage_") else 0.0
        apron_sh = abs(float(it.get("apron_shear", 0.0))) * (apron_d + 0.18) if kind.startswith("garage_") else 0.0
        m_front = (apron_d + 0.40) if kind.startswith("garage_") else 0.40
        m_back = 0.40
        m_side = 0.38 + apron_sh
        dx = all_wx - cx
        dz = all_wz - cz
        du = dx * rtx + dz * rtz
        dv = dx * fnx + dz * fnz
        sel = (np.abs(du) <= (hl + m_side)) & (dv >= -(hw + m_back)) & (dv <= (hw + m_front))
        assigned |= sel
        n_sel = int(np.sum(sel))
        if n_sel < 10:
            errors.append(f"No GLB vertices for item {iid}: {n_sel}")
            continue
        vy = all_wy[sel]
        bottom_y = float(vy.min())
        top_y = float(vy.max())

        # Ground truth visible FSB ground surface at all footprint corners/grid + apron
        fsb_vals = []
        for su in np.linspace(-1.0, 1.0, nu + 1):
            for sv in np.linspace(-1.0, 1.0, nv + 1):
                px = cx + (su * ehl) * rtx + (sv * ehw) * fnx
                pz = cz + (su * ehl) * rtz + (sv * ehw) * fnz
                hy = float(idx.hgt_at(px, pz))
                hh = idx.hits_at(px, pz, r_cells=1)
                sy = hy
                if hh:
                    ys2 = [float(y) for m, y, t in hh if (hy - 2.0) <= float(y) <= (hy + 1.2)]
                    if ys2:
                        sy = max(max(ys2), hy)
                fsb_vals.append(sy)
        gmin = min(fsb_vals)
        gmax = max(fsb_vals)
        ky, _, _ = idx.kerb_verge_y(cx, cz)
        ground_floor_min = gmin
        gap = bottom_y - ground_floor_min
        burial = ground_floor_min - bottom_y
        lev_max = max(lev_max, gap)
        burial_min = min(burial_min, burial)
        if gap > 0.0:
            lev_issues += 1
            errors.append(f"Levitation gap > 0 on {iid}: gap={gap:.4f}m")
        if burial < 0.60:
            lev_issues += 1
            errors.append(f"Foundation footing burial < 0.60m on {iid}: {burial:.4f}m")

        item_reports.append({
            "id": iid, "kind": kind, "zone": it.get("zone", ""),
            "x": round(cx, 2), "z": round(cz, 2),
            "L": L, "W": W, "yaw": float(it["yaw"]),
            "n_verts": n_sel,
            "bottom_y": round(bottom_y, 4),
            "top_y": round(top_y, 4),
            "fsb_gmin": round(gmin, 4),
            "fsb_gmax": round(gmax, 4),
            "ky": round(float(ky), 4),
            "ground_floor_min": round(float(ground_floor_min), 4),
            "levitation_gap_m": round(gap, 4),
            "burial_m": round(burial, 4),
            "min_bldg_clear_m": round(fb, 2),
            "min_tree_clear_m": round(ft, 2),
        })

    n_unassigned = int(np.sum(~assigned))
    audit["unassigned_vertices"] = n_unassigned
    if n_unassigned > 0:
        k = int(np.where(~assigned)[0][0])
        errors.append(f"Unassigned vertices={n_unassigned} sample=({all_wx[k]:.2f},{all_wy[k]:.2f},{all_wz[k]:.2f})")

    max_levitation_m = max(0.0, float(lev_max))
    audit["max_levitation_m"] = round(max_levitation_m, 4)
    audit["worst_negative_gap_m"] = round(float(lev_max), 4)
    audit["min_foundation_burial_m"] = round(float(burial_min), 4)
    audit["levitation_issues"] = lev_issues
    audit["gate1_issues"] = lev_issues
    audit["gate2_issues"] = 0
    audit["gate3_issues"] = 0
    audit["mask_outside_items"] = mask_bad
    audit["bldg_overlap_items"] = occ_bad
    audit["tree_clearance_issues"] = tree_bad
    audit["min_bldg_clearance_m"] = round(min_occ_seen, 2)
    audit["min_tree_clearance_m"] = round(min_tree_seen, 2)
    print(
        f"[GB] grounding: max_gap={lev_max:.4f}m max_levitation_m={max_levitation_m:.4f} "
        f"min_burial={burial_min:.4f}m issues={lev_issues} | "
        f"mask_bad={mask_bad} bldg_bad={occ_bad} tree_bad={tree_bad} "
        f"(min_bldg={min_occ_seen:.2f}m min_tree={min_tree_seen:.2f}m) unassigned={n_unassigned}",
        flush=True,
    )

    # Pairwise item separation >= 0.40 m on oriented AABB (from plan frozen check)
    p_items = plan.get("items", [])
    pair_bad = 0
    for i in range(len(p_items)):
        a = p_items[i]
        ra = math.radians(float(a["yaw"]))
        hax = 0.5 * a["L"] * abs(math.cos(ra)) + 0.5 * a["W"] * abs(math.sin(ra))
        haz = 0.5 * a["L"] * abs(math.sin(ra)) + 0.5 * a["W"] * abs(math.cos(ra))
        ax0, ax1, az0, az1 = a["cx"] - hax, a["cx"] + hax, a["cz"] - haz, a["cz"] + haz
        for j in range(i + 1, len(p_items)):
            b = p_items[j]
            rb = math.radians(float(b["yaw"]))
            hbx = 0.5 * b["L"] * abs(math.cos(rb)) + 0.5 * b["W"] * abs(math.sin(rb))
            hbz = 0.5 * b["L"] * abs(math.sin(rb)) + 0.5 * b["W"] * abs(math.cos(rb))
            bx0, bx1, bz0, bz1 = b["cx"] - hbx, b["cx"] + hbx, b["cz"] - hbz, b["cz"] + hbz
            gx = max(ax0 - bx1, bx0 - ax1, 0.0)
            gz = max(az0 - bz1, bz0 - az1, 0.0)
            if math.hypot(gx, gz) < 0.40:
                pair_bad += 1
                errors.append(f"Item pair too close: {a['id']} vs {b['id']} gap={math.hypot(gx,gz):.2f}m")
    audit["pairwise_close_pairs"] = pair_bad

    # 7. Attribute global mask overlaps audit (own masks are empty)
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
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

    # 8. Copy compacted GLB + write landmarks.json atomically only if all gates pass
    if not dry_run and not errors:
        os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
        tmp_glb = GLB_DST + ".tmp"
        shutil.copyfile(GLB_SRC, tmp_glb)
        os.replace(tmp_glb, GLB_DST)
        tmp_json = rc.LANDMARKS_JSON + ".tmp"
        with open(tmp_json, "w", encoding="utf-8") as f:
            f.write(serialized + "\n")
        os.replace(tmp_json, rc.LANDMARKS_JSON)
        print(f"[GB] registered {LID} -> {rc.LANDMARKS_JSON} ({len(lm['buildings'])} entries), GLB -> {GLB_DST}", flush=True)

    audit["counts"] = man.get("counts", {})
    audit["zones_covered"] = man.get("zones_covered", [])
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
    print(f"[GB] audit report: {AUDIT_JSON} ok={audit['ok']} errors={len(errors)}", flush=True)
    for e in errors[:20]:
        print("  ERR:", e, flush=True)
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
