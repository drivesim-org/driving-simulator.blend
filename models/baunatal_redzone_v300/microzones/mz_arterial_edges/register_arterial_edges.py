#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_arterial_edges.py -- Hard-Gate Auditor & Locked landmarks.json Registrar
for the Baunatal Arterial Cycleways, Guardrails & Median Islands module
(ID: bz_redzone_arterial_edges, masks: [], clearTrees: []).

Run ONLY via:
  flock /tmp/drivesim_landmarks.lock python3 .../mz_arterial_edges/register_arterial_edges.py

NOTE: This script intentionally contains NO internal fcntl.flock call; the
external flock command above provides mutual exclusion while this script
atomically copies the GLB and atomically replaces landmarks.json via os.replace.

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
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (BASE_DIR, os.path.join(REDZONE_DIR, "microzones/mz_crosswalks"), REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx

LID = "bz_redzone_arterial_edges"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "mz_arterial_edges_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "arterial_edges_audit_report.json")
CROSS_MANIFEST = os.path.join(REDZONE_DIR, "microzones/mz_crosswalks/mz_crosswalks_manifest.json")
THA57 = fx.THA57_BBOX  # (720, 880, 130, 240)
ZOB_INNER = (545.0, 705.0, -75.0, 75.0)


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


def main():
    dry_run = "--dry-run" in sys.argv
    t0 = time.time()
    errors = []
    audit = {"id": LID, "errors": errors}

    # 1. Hard gates on exported GLB
    if not os.path.exists(GLB_SRC):
        raise FileNotFoundError(GLB_SRC)
    ok_rc, rep_rc = rc.validate_glb_hard_gates(GLB_SRC, max_mib=2.2)
    size_mib = round(os.path.getsize(GLB_SRC) / 1048576.0, 4)
    print(f"[AE] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.2 MiB) valid={ok_rc}")
    if not ok_rc:
        errors.extend(rep_rc["errors"])
    audit["size_mib"] = size_mib
    audit["glb_report"] = rep_rc

    raw, jstr, gltf, bin_off = read_glb(GLB_SRC)
    if has_cyrillic(jstr):
        errors.append("Cyrillic detected in GLB JSON")

    mats = gltf.get("materials", [])
    baked_trees = []
    bad_emissive = []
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
    if alpha_mask == 0:
        errors.append("Missing alphaMode=MASK groundcover shrub material")
    audit["material_count"] = len(mats)
    audit["normal_materials"] = normal_mats
    audit["alpha_mask_materials"] = alpha_mask
    audit["materials"] = [m.get("name", "") for m in mats]

    # 2. Load manifest
    man = json.load(open(MANIFEST_JSON, "r", encoding="utf-8"))
    ax, az = [float(v) for v in man["anchor_xz"]]
    ay = float(man["anchor_y"])
    radius = float(man.get("radius", 2500.0))
    idx = fx.ExactFSBIndex()
    exact_ay = float(idx.hgt_at(ax, az))
    if abs(exact_ay - ay) > 0.01:
        errors.append(f"Manifest anchor_y {ay} != exact hgt_at {exact_ay:.4f}")
    print(f"[AE] anchor=({ax},{az}) anchor_y={ay:.4f} radius={radius}")

    # 3. Parse all GLB vertices into world space and audit
    all_wx, all_wy, all_wz, vert_mats = [], [], [], []
    tri_idx_list = []
    v_offset = 0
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
            if "indices" in pr:
                ind = read_accessor(gltf, raw, bin_off, pr["indices"]).astype(np.int64).reshape(-1, 3)
            else:
                ind = np.arange(len(pos) // 3 * 3, dtype=np.int64).reshape(-1, 3)
            tri_idx_list.append(ind + v_offset)
            v_offset += len(pos)
    all_wx = np.concatenate(all_wx)
    all_wy = np.concatenate(all_wy)
    all_wz = np.concatenate(all_wz)
    all_tris_idx = np.vstack(tri_idx_list) if tri_idx_list else np.zeros((0, 3), dtype=np.int64)
    print(f"[AE] GLB vertices: {len(all_wx)} prims={n_prims}")

    # THA 5-7 and ZOB inner plaza exclusions
    in_tha = (all_wx >= THA57[0] - 0.01) & (all_wx <= THA57[1] + 0.01) & \
             (all_wz >= THA57[2] - 0.01) & (all_wz <= THA57[3] + 0.01)
    tha_hits = int(np.sum(in_tha))
    in_zob = (all_wx >= ZOB_INNER[0]) & (all_wx <= ZOB_INNER[1]) & \
             (all_wz >= ZOB_INNER[2]) & (all_wz <= ZOB_INNER[3])
    zob_hits = int(np.sum(in_zob))
    audit["tha57_vertex_hits"] = tha_hits
    audit["zob_plaza_vertex_hits"] = zob_hits
    if tha_hits > 0:
        errors.append(f"Vertices inside sacred THA 5-7 bbox: {tha_hits}")
    if zob_hits > 0:
        errors.append(f"Vertices inside ZOB inner plaza: {zob_hits}")

    # 4. Exact GM_ASPHALT vertex audit across all unique XZ
    xz = np.round(np.column_stack([all_wx, all_wz]), 3)
    uniq, inv = np.unique(xz, axis=0, return_inverse=True)
    print(f"[AE] auditing {len(uniq)} unique vertex XZ against exact GM_ASPHALT...")
    u_asph = np.zeros(len(uniq), dtype=bool)
    u_pad = np.zeros(len(uniq), dtype=bool)
    min_asph_clear = 1e9
    for i, (qx, qz) in enumerate(uniq):
        qx, qz = float(qx), float(qz)
        if idx.has_asphalt(qx, qz):
            u_asph[i] = True
        if idx.has_asphalt_pad(qx, qz, pad=0.020):
            u_pad[i] = True
        # track whether any vertex lies within 0.25 m of GM_ASPHALT
        if not u_asph[i] and not u_pad[i]:
            if idx.has_asphalt_pad(qx, qz, pad=0.25):
                min_asph_clear = min(min_asph_clear, 0.25)
    v_asph = u_asph[inv]
    v_pad = u_pad[inv]
    road_hits = int(np.sum(v_asph))
    pad_hits = int(np.sum(v_pad))
    audit["road_hits"] = road_hits
    audit["road_clearance_pad_hits"] = pad_hits
    audit["any_vertex_within_025m_asphalt"] = bool(min_asph_clear < 1e8)
    if road_hits > 0:
        k = int(np.where(v_asph)[0][0])
        errors.append(f"road_hits > 0: {road_hits} vertices on GM_ASPHALT at ({all_wx[k]:.2f},{all_wz[k]:.2f}) {vert_mats[k]}")
    if pad_hits > 0:
        k = int(np.where(v_pad)[0][0])
        errors.append(f"Vertices closer than 2 cm to GM_ASPHALT: {pad_hits} at ({all_wx[k]:.2f},{all_wz[k]:.2f}) {vert_mats[k]}")
    print(f"[AE] road_hits={road_hits} (<2cm pad hits={pad_hits})")

    # 4b. Crosswalk gully/bollard clearance >= 0.5 m
    cw = json.load(open(CROSS_MANIFEST, "r", encoding="utf-8"))
    gully_pts = [(float(it["x"]), float(it["z"])) for it in cw["items"] if it["type"] in ("gully", "bollard")]
    min_gully = 1e9
    min_gully_pt = None
    for gx, gz in gully_pts:
        d2 = (uniq[:, 0] - gx) ** 2 + (uniq[:, 1] - gz) ** 2
        d = float(np.sqrt(d2.min()))
        if d < min_gully:
            min_gully = d
            min_gully_pt = (round(gx, 2), round(gz, 2))
    audit["min_crosswalk_clearance_m"] = round(min_gully, 3)
    audit["nearest_crosswalk_item_xz"] = min_gully_pt
    if min_gully < 0.50:
        errors.append(f"Crosswalk gully/bollard clearance {min_gully:.3f} m < 0.50 m at {min_gully_pt}")
    print(f"[AE] min crosswalk gully/bollard clearance={min_gully:.3f}m at {min_gully_pt}")

    # 4c. Existing red-zone GLB clearance check (spatial grid from pre-extracted triangles)
    ex_npz = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges/existing_tris_rois.npz"
    min_ex = 1e9
    min_ex_info = None
    if os.path.exists(ex_npz):
        import corridor_scan as cs
        scr = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"
        roi_defs = {"nordhoff": (1020, 1260, -650, -330), "birken": (890, 1140, -370, -130),
                    "altenritter_e": (630, 1260, -730, -560), "fea": (170, 800, -410, -200)}
        cov_d = {}
        for rn, (x0, x1, z0, z1) in roi_defs.items():
            fp = os.path.join(scr, f"cov1m_{rn}.npy")
            if not os.path.exists(fp):
                continue
            cd = np.load(fp).copy()
            for _ in range(2):
                t = cd.copy()
                t[1:] |= cd[:-1]; t[:-1] |= cd[1:]
                t[:, 1:] |= cd[:, :-1]; t[:, :-1] |= cd[:, 1:]
                t[1:, 1:] |= cd[:-1, :-1]; t[:-1, :-1] |= cd[1:, 1:]
                t[1:, :-1] |= cd[:-1, 1:]; t[:-1, 1:] |= cd[1:, :-1]
                cd = t
            cov_d[rn] = cd
        near_pts = []
        for qx, qz in uniq:
            qx, qz = float(qx), float(qz)
            for rn, (x0, x1, z0, z1) in roi_defs.items():
                if rn not in cov_d:
                    continue
                if x0 <= qx <= x1 and z0 <= qz <= z1:
                    cd = cov_d[rn]
                    i = int(qx - x0); j = int(qz - z0)
                    if 0 <= j < cd.shape[0] and 0 <= i < cd.shape[1] and cd[j, i]:
                        near_pts.append((qx, qz, rn))
        print(f"[AE] checking existing GLB clearance on {len(near_pts)} near-coverage vertices...")
        for qx, qz, rn in near_pts:
            d = cs.min_dist_existing(rn, qx, qz, max_d=1.1)
            if d < min_ex:
                min_ex = d
                min_ex_info = (round(qx, 2), round(qz, 2), rn)
        if not near_pts:
            min_ex = 99.0
        audit["min_existing_glb_clearance_m"] = round(min_ex, 3)
        audit["min_existing_glb_clearance_at"] = min_ex_info
        print(f"[AE] min existing red-zone GLB clearance={min_ex:.3f}m at {min_ex_info}")
        if min_ex < 0.25:
            errors.append(f"Existing GLB clearance too small: {min_ex:.3f} m at {min_ex_info}")

    # 5. Levitation audit per 3D connected component (exact QA-style spatial weld 0.15 m + triangle edge connectivity)
    wpos = np.column_stack([all_wx, all_wy, all_wz])
    nv = len(wpos)
    parent = np.arange(nv, dtype=np.int64)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    # spatial voxel weld cell 0.15 m (mirrors qa_levitation_curb_collision_audit.py)
    weld_cell = 0.15
    inv_cell = 1.0 / weld_cell
    keys_grid = {}
    for i in range(nv):
        k = (int(round(float(wpos[i, 0]) * inv_cell)),
             int(round(float(wpos[i, 1]) * inv_cell)),
             int(round(float(wpos[i, 2]) * inv_cell)))
        first = keys_grid.get(k)
        if first is None:
            keys_grid[k] = i
        else:
            union(first, i)
    for (gx, gy, gz), first in keys_grid.items():
        for dx, dy, dz in ((1, 0, 0), (0, 1, 0), (0, 0, 1),
                           (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, 1, 1)):
            other = keys_grid.get((gx + dx, gy + dy, gz + dz))
            if other is not None:
                union(first, other)

    # triangle edge connectivity
    if len(all_tris_idx) > 0:
        edges = np.vstack([all_tris_idx[:, [0, 1]], all_tris_idx[:, [1, 2]], all_tris_idx[:, [2, 0]]])
        for ia, ib in edges:
            ia = int(ia); ib = int(ib)
            if find(ia) != find(ib):
                union(ia, ib)

    roots = np.array([find(i) for i in range(nv)], dtype=np.int64)
    uniq_roots, inv_roots = np.unique(roots, return_inverse=True)
    lev_max = -1e9
    comp_checks = []
    for ci in range(len(uniq_roots)):
        sel = inv_roots == ci
        cp = wpos[sel]
        lo = cp.min(axis=0); hi = cp.max(axis=0)
        x0, x1 = float(lo[0]), float(hi[0])
        z0, z1 = float(lo[2]), float(hi[2])
        bottom_y = float(lo[1]); top_y = float(hi[1])
        span_xz = max(x1 - x0, z1 - z0)
        comp_h = top_y - bottom_y
        y_thresh = bottom_y + max(0.05, min(0.5, comp_h * 0.1))
        bot_mask = cp[:, 1] <= y_thresh
        bot_pts = cp[bot_mask] if np.any(bot_mask) else cp
        step = max(1, len(bot_pts) // 12)
        sub = bot_pts[::step]
        sx = np.concatenate([sub[:, 0], [x0, x1, x0, x1, 0.5 * (x0 + x1)]])
        sz = np.concatenate([sub[:, 2], [z0, z0, z1, z1, 0.5 * (z0 + z1)]])
        fsb_vals = [float(idx.max_ground_y(float(xq), float(zq))) for xq, zq in zip(sx, sz)]
        fsb_min = float(min(fsb_vals))
        if span_xz <= 8.0:
            gap = bottom_y - fsb_min
        else:
            sub2 = bot_pts[::max(1, len(bot_pts) // 40)]
            gaps2 = [float(p[1]) - float(idx.max_ground_y(float(p[0]), float(p[2]))) for p in sub2]
            gap = float(np.percentile(gaps2, 10)) if gaps2 else (bottom_y - fsb_min)
        lev_max = max(lev_max, gap)
        comp_checks.append({
            "n": int(sel.sum()),
            "bbox_xz": [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)],
            "top_y": round(top_y, 3),
            "bottom_y": round(bottom_y, 3),
            "fsb_min": round(fsb_min, 3),
            "gap_m": round(gap, 4),
        })
        if gap > 0.0:
            errors.append(f"Levitation gap > 0: component bbox={comp_checks[-1]['bbox_xz']} gap={gap:.4f}m")
    audit["components_audited"] = len(comp_checks)
    audit["max_levitation_gap_m"] = round(float(lev_max), 4)
    audit["max_levitation_m"] = 0.0 if lev_max <= 0.0 else round(float(lev_max), 4)
    audit["component_checks"] = comp_checks
    print(f"[AE] levitation: components={len(comp_checks)} max_gap={lev_max:.4f}m max_levitation_m={audit['max_levitation_m']}")

    # 6. Register into landmarks.json atomically (external flock held by caller)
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

    # Global mask overlap audit (same logic as audit_all_redzone_master.py)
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
    if not entry["mask"] and not entry["masks"]:
        print(f"[AE] masks: mask=[] masks=[] clearTrees=[] -> own mask overlaps={own_ov}")

    if not dry_run and not errors:
        os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
        tmp_glb = GLB_DST + ".tmp"
        shutil.copyfile(GLB_SRC, tmp_glb)
        os.replace(tmp_glb, GLB_DST)
        tmp_json = rc.LANDMARKS_JSON + ".tmp"
        with open(tmp_json, "w", encoding="utf-8") as f:
            f.write(serialized + "\n")
        os.replace(tmp_json, rc.LANDMARKS_JSON)
        print(f"[AE] registered {LID} in {rc.LANDMARKS_JSON} ({len(lm['buildings'])} entries) and copied GLB -> {GLB_DST}")

    audit["counts"] = man.get("counts", {})
    audit["total_items"] = man.get("total_items", 0)
    audit["anchor_xz"] = [ax, az]
    audit["anchor_y"] = round(ay, 5)
    audit["radius"] = radius
    audit["errors"] = errors
    audit["ok"] = len(errors) == 0
    audit["elapsed_s"] = round(time.time() - t0, 1)
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=1)
    print(f"[AE] audit report: {AUDIT_JSON} ok={audit['ok']} errors={errors}")
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
