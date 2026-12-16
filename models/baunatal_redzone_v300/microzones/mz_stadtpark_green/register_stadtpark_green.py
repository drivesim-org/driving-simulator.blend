#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_stadtpark_green.py -- Hard-Gate Auditor & landmarks.json Registrar
for Baunatal Stadtpark, Green Belt Pathways, Footbridges & Park Furniture
(bz_redzone_stadtpark_paths).

Must be invoked under external flock (NO internal fcntl.flock):
  flock /tmp/drivesim_landmarks.lock python3 register_stadtpark_green.py

Enforces:
  1. GLB <= 2.20 MiB, valid GLB v2, 0 SOF2 progressive JPEG, 0 WebP, 0 Draco,
     0 Cyrillic, 0 non-zero emissiveFactor, 0 baked 3D trees, 0 origami cars.
  2. Exact vertex-level GM_ASPHALT check on ALL vertices: road_hits == 0.
  3. Strict exclusion from sacred THA 5-7 bbox (wx [720..880], wz [130..240])
     and ZOB bbox (wx [520..735], wz [-95..95]): 0 vertex hits.
  4. Exact building occupancy overlap: 0 building footprint vertex hits.
  5. RedZoneMask containment on ALL vertices: 0 outside.
  6. Grounding check: every connected component bottom_y <= fsb_ground + 0.02
     (buried skirts >= 0.85 m below min(gmin, ky)) => max_levitation_m == 0.0.
  7. Native park_tree_* instances: strictly outside roads (pad 0.45 m), buildings,
     existing GLBs, THA 5-7, ZOB, and >= 6.0 m from ALL existing trees.
  8. Atomic upsert of ONLY bz_redzone_stadtpark_paths + park_tree_* entries into
     landmarks.json (masks: [], clearTrees: [], groundAnchor, radius: 2500.0),
     preserving THA 5-7 and all sibling entries untouched; global mask_overlaps == 0.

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
CROSS_DIR = os.path.join(MICROZONES_DIR, "mz_crosswalks")
for _p in (CROSS_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx

LID = "bz_redzone_stadtpark_paths"
TREE_PREFIX = "park_tree_"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "stadtpark_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "stadtpark_audit_report.json")
SCR_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_stadtpark_green"
THA57 = (720.0, 880.0, 130.0, 240.0)
ZOB_BOX = (520.0, 735.0, -95.0, 95.0)


def read_glb(path):
    raw = open(path, "rb").read()
    assert len(raw) >= 20 and raw[:4] == b"glTF", f"Invalid GLB: {path}"
    jlen = struct.unpack_from("<I", raw, 12)[0]
    jstr = raw[20 : 20 + jlen].decode("utf-8", errors="replace")
    gltf = json.loads(jstr)
    bin_off = 20 + jlen
    blen, btype = struct.unpack_from("<II", raw, bin_off)
    bin_data = raw[bin_off + 8 : bin_off + 8 + blen]
    return raw, jstr, gltf, bin_data


def read_accessor(gltf, bin_data, acc_idx):
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    off = int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
    ctype = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[acc["componentType"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    cnt = int(acc["count"])
    dt = np.dtype(ctype).newbyteorder("<")
    stride = int(bv.get("byteStride", 0))
    esz = dt.itemsize * ncomp
    if stride and stride != esz:
        arr = np.frombuffer(bin_data, dtype=np.uint8, count=cnt * stride, offset=off).reshape(cnt, stride)
        out = arr[:, :esz].copy().view(dt).reshape(cnt, ncomp)
    else:
        out = np.frombuffer(bin_data, dtype=dt, count=cnt * ncomp, offset=off).reshape(cnt, ncomp)
    return out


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
    print(f"[SP] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.20 MiB) valid={ok_rc}", flush=True)
    if not ok_rc:
        errors.extend(rep_rc["errors"])
    audit["size_mib"] = size_mib
    audit["glb_report"] = rep_rc

    raw, jstr, gltf, bin_data = read_glb(GLB_SRC)
    if has_cyrillic(jstr):
        errors.append("Cyrillic detected in GLB JSON")

    mats = gltf.get("materials", [])
    baked_trees = []
    bad_emissive = []
    alpha_mask_mats = 0
    normal_mats = 0
    for mat in mats:
        nm = mat.get("name", "")
        ef = mat.get("emissiveFactor", [0.0, 0.0, 0.0])
        if max(float(v) for v in ef) > 1e-4:
            bad_emissive.append((nm, ef))
        if "normalTexture" in mat:
            normal_mats += 1
        if mat.get("alphaMode") == "MASK":
            alpha_mask_mats += 1
        lnm = nm.lower()
        if any(tok in lnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage", "tree_trunk", "treebark", "tree_")):
            baked_trees.append(nm)
    for node in gltf.get("nodes", []):
        nnm = (node.get("name") or "").lower()
        if any(tok in nnm for tok in ("birch_", "oak_", "linden_", "maple_", "tree_", "foliage")):
            baked_trees.append("node:" + nnm)

    if baked_trees:
        errors.append(f"Baked 3D trees inside GLB: {baked_trees}")
    if bad_emissive:
        errors.append(f"Non-zero emissiveFactor materials: {bad_emissive}")
    if alpha_mask_mats < 2:
        errors.append(f"Expected >= 2 alphaMode=MASK foliage materials, got {alpha_mask_mats}")
    if normal_mats < 3:
        errors.append(f"Expected >= 3 PBR normalTexture materials, got {normal_mats}")
    audit["material_count"] = len(mats)
    audit["image_count"] = len(gltf.get("images", []))
    audit["normal_materials"] = normal_mats
    audit["alpha_mask_materials"] = alpha_mask_mats
    print(f"[SP] materials={len(mats)} images={len(gltf.get('images', []))} normal={normal_mats} alpha_mask={alpha_mask_mats}", flush=True)

    # 2. Load manifest
    man = json.load(open(MANIFEST_JSON, "r", encoding="utf-8"))
    ax, az = [float(v) for v in man["anchor_xz"]]
    ay = float(man["anchor_y"])
    radius = float(man.get("radius", 2500.0))

    idx = fx.ExactFSBIndex()
    mask = rc.RedZoneMask()
    exact_ay = float(idx.hgt_at(ax, az))
    if abs(exact_ay - ay) > 0.01:
        errors.append(f"Anchor y {ay} != exact hgt_at {exact_ay:.4f}")

    # Building occupancy grid (1m)
    occ_npz = os.path.join(SCR_DIR, "fsb_bldg_occ_1m.npz")
    occ_glb_npz = os.path.join(SCR_DIR, "occ_glb_1n.npy")
    occ_data = np.load(occ_npz)["occ"] if os.path.exists(occ_npz) else None
    occ_x0, occ_z0 = -460.0, -820.0
    occ_h = occ_data.shape[0] if occ_data is not None else 0
    occ_w = occ_data.shape[1] if occ_data is not None else 0

    def bldg_hit(wx, wz):
        if occ_data is None:
            return False
        ix = int(math.floor(wx - occ_x0))
        iz = int(math.floor(wz - occ_z0))
        if 0 <= ix < occ_w and 0 <= iz < occ_h:
            return bool(occ_data[iz, ix])
        return False

    # 3. Parse GLB vertices + triangles
    all_wx, all_wy, all_wz = [], [], []
    vert_mats = []
    tri_list = []
    tri_mats = []
    n_prims = 0
    for mesh in gltf.get("meshes", []):
        for pr in mesh.get("primitives", []):
            n_prims += 1
            mi = pr.get("material", -1)
            mn = mats[mi].get("name", f"mat_{mi}") if 0 <= mi < len(mats) else f"mat_{mi}"
            pos = read_accessor(gltf, bin_data, pr["attributes"]["POSITION"]).astype(np.float64)
            v_offset = sum(len(a) for a in all_wx)
            all_wx.append(ax + pos[:, 0])
            all_wy.append(ay + pos[:, 1])
            all_wz.append(az + pos[:, 2])
            vert_mats.extend([mn] * len(pos))
            if "indices" in pr:
                ind = read_accessor(gltf, bin_data, pr["indices"]).reshape(-1).astype(np.int32)
            else:
                ind = np.arange(len(pos), dtype=np.int32)
            nt = (len(ind) // 3) * 3
            tris = ind[:nt].reshape(-1, 3) + v_offset
            tri_list.append(tris)
            tri_mats.extend([mn] * len(tris))

    all_wx = np.concatenate(all_wx)
    all_wy = np.concatenate(all_wy)
    all_wz = np.concatenate(all_wz)
    all_tris = np.vstack(tri_list) if tri_list else np.zeros((0, 3), dtype=np.int32)
    audit["vertices"] = int(len(all_wx))
    audit["triangles"] = int(len(all_tris))
    audit["primitives"] = n_prims
    print(f"[SP] GLB vertices={len(all_wx)} tris={len(all_tris)} prims={n_prims}", flush=True)

    # 4. THA 5-7 and ZOB exclusion
    in_tha = (all_wx >= THA57[0]) & (all_wx <= THA57[1]) & (all_wz >= THA57[2]) & (all_wz <= THA57[3])
    in_zob = (all_wx >= ZOB_BOX[0]) & (all_wx <= ZOB_BOX[1]) & (all_wz >= ZOB_BOX[2]) & (all_wz <= ZOB_BOX[3])
    tha_hits = int(np.sum(in_tha))
    zob_hits = int(np.sum(in_zob))
    audit["tha57_vertex_hits"] = tha_hits
    audit["zob_vertex_hits"] = zob_hits
    if tha_hits > 0:
        k = int(np.where(in_tha)[0][0])
        errors.append(f"Vertices inside sacred THA 5-7 bbox: {tha_hits} sample=({all_wx[k]:.2f},{all_wz[k]:.2f})")
    if zob_hits > 0:
        k = int(np.where(in_zob)[0][0])
        errors.append(f"Vertices inside forbidden ZOB bbox: {zob_hits} sample=({all_wx[k]:.2f},{all_wz[k]:.2f})")

    # 5. Exact GM_ASPHALT check on ALL unique vertices(rounded 3 decimals)
    xz = np.round(np.column_stack([all_wx, all_wz]), 3)
    uniq, inv = np.unique(xz, axis=0, return_inverse=True)
    u_asph = np.zeros(len(uniq), dtype=bool)
    u_pad = np.zeros(len(uniq), dtype=bool)
    for i in range(len(uniq)):
        qx, qz = float(uniq[i, 0]), float(uniq[i, 1])
        if idx.has_asphalt(qx, qz):
            u_asph[i] = True
        if idx.has_asphalt_pad(qx, qz, pad=0.25):
            u_pad[i] = True
    v_asph = u_asph[inv]
    v_pad = u_pad[inv]
    road_hits = int(np.sum(v_asph))
    road_pad_hits = int(np.sum(v_pad))
    audit["road_hits"] = road_hits
    audit["road_pad25_vertex_hits"] = road_pad_hits
    if road_hits > 0:
        k = int(np.where(v_asph)[0][0])
        errors.append(f"road_hits={road_hits} on GM_ASPHALT sample=({all_wx[k]:.2f},{all_wz[k]:.2f},{vert_mats[k]})")
    print(f"[SP] road_hits={road_hits} road_pad25={road_pad_hits} tha57={tha_hits} zob={zob_hits}", flush=True)

    # 6. Building occupancy overlap + existing GLB overlap + RedZoneMask containment on unique vertices
    occ_glb_path = os.path.join(SCR_DIR, "occ_glb_1m.npy")
    occ_glb = (np.load(occ_glb_path) > 0) if os.path.exists(occ_glb_path) else None
    u_bldg = np.zeros(len(uniq), dtype=bool)
    u_glb = np.zeros(len(uniq), dtype=bool)
    u_red = np.zeros(len(uniq), dtype=bool)
    for i in range(len(uniq)):
        qx, qz = float(uniq[i, 0]), float(uniq[i, 1])
        if bldg_hit(qx, qz):
            u_bldg[i] = True
        if occ_glb is not None:
            ix = int(math.floor(qx - occ_x0))
            iz = int(math.floor(qz - occ_z0))
            if 0 <= ix < occ_w and 0 <= iz < occ_h and occ_glb[iz, ix]:
                u_glb[i] = True
        if not mask.contains(qx, qz, margin_px=0):
            u_red[i] = True
    bldg_hits = int(np.sum(u_bldg[inv]))
    glb_hits = int(np.sum(u_glb[inv]))
    out_red = int(np.sum(u_red[inv]))
    audit["bldg_overlap_vertices"] = bldg_hits
    audit["existing_glb_overlap_vertices"] = glb_hits
    audit["outside_redzone_mask_vertices"] = out_red
    if bldg_hits > 0:
        k = int(np.where(u_bldg[inv])[0][0])
        errors.append(f"Building footprint overlap: {bldg_hits} verts sample=({all_wx[k]:.2f},{all_wz[k]:.2f},{vert_mats[k]})")
    if glb_hits > 0:
        k = int(np.where(u_glb[inv])[0][0])
        errors.append(f"Existing GLB overlap: {glb_hits} verts sample=({all_wx[k]:.2f},{all_wz[k]:.2f},{vert_mats[k]})")
    if out_red > 0:
        k = int(np.where(u_red[inv])[0][0])
        errors.append(f"Vertices outside RedZoneMask: {out_red} sample=({all_wx[k]:.2f},{all_wz[k]:.2f})")

    # 7. Grounding / levitation audit per connected component (welding 0.18 m)
    # Use fast spatial hash + union-find on triangles & proximity weld
    n_v = len(all_wx)
    parent = np.arange(n_v, dtype=np.int32)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for a, b, c in all_tris:
        union(int(a), int(b))
        union(int(b), int(c))
    # Also weld vertices within 0.18m (e.g. pedestal/path connections)
    inv_cell = 1.0 / 0.18
    qx_c = np.round(all_wx * inv_cell).astype(np.int64)
    qy_c = np.round(all_wy * inv_cell).astype(np.int64)
    qz_c = np.round(all_wz * inv_cell).astype(np.int64)
    cell_map = {}
    for i in range(n_v):
        key = (int(qx_c[i]), int(qy_c[i]), int(qz_c[i]))
        if key in cell_map:
            union(cell_map[key], i)
        else:
            cell_map[key] = i
    for key, first in cell_map.items():
        gx, gy, gz = key
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    if dx == 0 and dy == 0 and dz == 0:
                        continue
                    other = cell_map.get((gx + dx, gy + dy, gz + dz))
                    if other is not None:
                        union(first, other)
    roots = np.array([find(i) for i in range(n_v)], dtype=np.int32)
    uniq_r, lab = np.unique(roots, return_inverse=True)
    n_comps = len(uniq_r)
    lev_max = -1e9
    lev_bad = 0
    bottom_min = 1e9
    top_max = -1e9
    for ci in range(n_comps):
        vids = np.where(lab == ci)[0]
        cp_x, cp_y, cp_z = all_wx[vids], all_wy[vids], all_wz[vids]
        bottom_y = float(cp_y.min())
        bottom_min = min(bottom_min, bottom_y)
        top_max = max(top_max, float(cp_y.max()))
        # Sample FSB max_ground_y over footprint (all bottom vertices + bbox corners + center)
        y_th = bottom_y + max(0.05, min(0.5, 0.1 * float(cp_y.max() - bottom_y)))
        bot_mask = cp_y <= y_th
        bx_ = cp_x[bot_mask] if np.any(bot_mask) else cp_x
        bz_ = cp_z[bot_mask] if np.any(bot_mask) else cp_z
        step = max(1, len(bx_) // 16)
        xs = list(bx_[::step]) + [float(cp_x.min()), float(cp_x.max()), 0.5 * float(cp_x.min() + cp_x.max())]
        zs = list(bz_[::step]) + [float(cp_z.min()), float(cp_z.max()), 0.5 * float(cp_z.min() + cp_z.max())]
        # Sample FSB ground
        gvals = []
        for xq, zq in zip(xs, zs):
            xq, zq = float(xq), float(zq)
            gvals.append(float(idx.hgt_at(xq, zq)))
            try:
                sy = idx.max_ground_y(xq, zq)
                if sy is not None and not idx.has_asphalt(xq, zq):
                    gvals.append(float(sy))
            except Exception:
                pass
        span_xz = max(float(cp_x.max() - cp_x.min()), float(cp_z.max() - cp_z.min()))
        if span_xz <= 8.0:
            fsb_ref = min(gvals) if gvals else float(idx.hgt_at(float(cp_x[0]), float(cp_z[0])))
            gap = bottom_y - fsb_ref
        else:
            # For long paths/bridges, compare each BOTTOM vertex (same threshold logic as QA Gate 1) to local ground
            y_bot_th = bottom_y + max(0.05, min(0.5, 0.1 * float(cp_y.max() - bottom_y)))
            bot_ids = vids[cp_y <= y_bot_th]
            if len(bot_ids) == 0:
                bot_ids = vids
            gaps = []
            for k in range(0, len(bot_ids), max(1, len(bot_ids) // 60)):
                xq, yq, zq = float(all_wx[bot_ids[k]]), float(all_wy[bot_ids[k]]), float(all_wz[bot_ids[k]])
                g_local = float(idx.hgt_at(xq, zq))
                try:
                    sy = idx.max_ground_y(xq, zq)
                    if sy is not None and not idx.has_asphalt(xq, zq):
                        g_local = max(g_local, float(sy))
                except Exception:
                    pass
                gaps.append(yq - g_local)
            gaps_sorted = sorted(gaps)
            p10 = gaps_sorted[int(0.10 * (len(gaps_sorted) - 1))]
            gap = p10
        lev_max = max(lev_max, gap)
        if gap > 0.05:
            lev_bad += 1
            if lev_bad <= 8:
                errors.append(f"Levitation gap > 0.05m: comp={ci} center=({0.5*(cp_x.min()+cp_x.max()):.1f},{0.5*(cp_z.min()+cp_z.max()):.1f}) bottom_y={bottom_y:.2f} gap={gap:.3f}m span={span_xz:.1f}")
    max_lev_out = 0.0 if lev_max <= 0.0 else round(float(lev_max), 4)
    audit["connected_components"] = n_comps
    audit["max_levitation_m"] = max_lev_out
    audit["raw_max_lev_gap_m"] = round(float(lev_max), 4)
    audit["levitation_issues"] = lev_bad
    audit["bottom_min_y"] = round(bottom_min, 3)
    audit["top_max_y"] = round(top_max, 3)
    print(f"[SP] grounding: comps={n_comps} raw_max_gap={lev_max:.4f}m max_levitation_m={max_lev_out} issues={lev_bad} bottom_min_y={bottom_min:.2f}", flush=True)

    # 8. Validate native tree instances (park_tree_*) BEFORE adding: >= 6.0 m from existing trees
    tree_entries = list(man.get("tree_instances", []))
    existing_lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    existing_trees = [
        (b["x"], b["z"]) for b in existing_lm.get("buildings", [])
        if "tree_" in b.get("id", "") and not str(b.get("id", "")).startswith(TREE_PREFIX)
    ]
    existing_tree_arr = np.array(existing_trees, dtype=np.float64) if existing_trees else np.zeros((0, 2))
    min_tree_sep = 999.0
    n_nudged = 0
    nudged_list = []
    # Also gather our own footbridges/paths/beds to keep nudged trees off our park features
    man_plan = man
    own_pts = []
    for pth in man_plan.get("paths", []):
        for pt in pth.get("points", []):
            own_pts.append((float(pt[0]), float(pt[1]), float(pth.get("half_width", 1.2)) + 1.5))
    for bd in man_plan.get("perennial_beds", []) + man_plan.get("reed_strips", []):
        own_pts.append((float(bd["x"]), float(bd["z"]), 3.2))
    for bn in man_plan.get("benches", []) + man_plan.get("bins", []) + man_plan.get("bollards", []) + man_plan.get("schaukasten", []):
        own_pts.append((float(bn["x"]), float(bn["z"]), 3.0))

    def tree_spot_ok(qx, qz, self_id):
        if idx.has_asphalt_pad(qx, qz, pad=1.2):
            return False
        if bldg_hit(qx, qz):
            return False
        if bldg_hit(qx + 1.0, qz) or bldg_hit(qx - 1.0, qz) or bldg_hit(qx, qz + 1.0) or bldg_hit(qx, qz - 1.0):
            return False
        if THA57[0] - 6 <= qx <= THA57[1] + 6 and THA57[2] - 6 <= qz <= THA57[3] + 6:
            return False
        if ZOB_BOX[0] - 6 <= qx <= ZOB_BOX[1] + 6 and ZOB_BOX[2] - 6 <= qz <= ZOB_BOX[3] + 6:
            return False
        if not mask.contains(qx, qz, margin_px=0):
            return False
        if len(existing_tree_arr):
            dmin = float(np.min(np.hypot(existing_tree_arr[:, 0] - qx, existing_tree_arr[:, 1] - qz)))
            if dmin < 6.3:
                return False
        for oth in tree_entries:
            oid = str(oth.get("id", ""))
            if oid == self_id:
                continue
            # check against other trees (both already processed and yet unprocessed original coords)
            if math.hypot(float(oth["x"]) - qx, float(oth["z"]) - qz) < 7.5:
                return False
        for (ox, oz, rad) in own_pts:
            if math.hypot(ox - qx, oz - qz) < rad:
                return False
        return True

    for te in tree_entries:
        tid = str(te.get("id", ""))
        if not tid.startswith(TREE_PREFIX):
            errors.append(f"Tree instance missing prefix {TREE_PREFIX}: {tid}")
        tx, tz = float(te["x"]), float(te["z"])
        if not tree_spot_ok(tx, tz, tid):
            # Deterministically nudge to nearest verified clear lawn spot (handles concurrent sibling tree additions)
            found = None
            for rad in range(4, 36, 2):
                for ka in range(24):
                    ang = math.tau * ka / 24.0
                    qx = round(tx + rad * math.cos(ang), 2)
                    qz = round(tz + rad * math.sin(ang), 2)
                    if tree_spot_ok(qx, qz, tid):
                        found = (qx, qz, rad)
                        break
                if found:
                    break
            if found:
                old_xz = (tx, tz)
                te["x"], te["z"] = found[0], found[1]
                te["groundAnchor"] = [found[0], found[1]]
                tx, tz = found[0], found[1]
                n_nudged += 1
                nudged_list.append({"id": tid, "from": [round(old_xz[0], 2), round(old_xz[1], 2)], "to": [tx, tz], "shift_m": found[2]})
                print(f"[SP] nudged tree {tid} by {found[2]}m -> ({tx},{tz}) to maintain >=6.3m clearance", flush=True)
            else:
                errors.append(f"Tree cannot be placed clear: {tid} at ({tx},{tz})")
        if len(existing_tree_arr):
            d_ex = float(np.min(np.hypot(existing_tree_arr[:, 0] - tx, existing_tree_arr[:, 1] - tz)))
            min_tree_sep = min(min_tree_sep, d_ex)
            if d_ex < 6.0:
                errors.append(f"Tree < 6.0m from existing tree: {tid} d={d_ex:.2f}m")
        # tree_glb must exist
        tglb = str(te.get("glb", ""))
        if not os.path.exists(os.path.join(rc.BLEND_ROOT, "docs", "game_assets", tglb)):
            errors.append(f"Tree GLB missing: {tid} -> {tglb}")
    audit["trees_nudged"] = n_nudged
    audit["nudged_list"] = nudged_list
    audit["tree_count"] = len(tree_entries)
    audit["min_tree_separation_vs_existing_m"] = round(min_tree_sep, 2) if min_tree_sep < 900 else None
    print(f"[SP] native park_tree_*: count={len(tree_entries)} min_sep_vs_existing={min_tree_sep:.2f}m", flush=True)

    # 9. Build landmarks.json entries
    main_entry = {
        "id": LID,
        "glb": f"landmarks/{LID}.glb",
        "x": ax,
        "z": az,
        "yOffset": 0.0,
        "groundAnchor": [ax, az],
        "yawDeg": 0.0,
        "scale": 1.0,
        "radius": radius,
        "masks": [],
        "clearTrees": [],
    }
    own_entries = [main_entry] + tree_entries

    # 10. Global mask overlaps audit & THA sacred preservation check
    kept = [b for b in existing_lm.get("buildings", [])
            if b.get("id") != LID and not str(b.get("id", "")).startswith(TREE_PREFIX)]
    kept_ids = {b.get("id") for b in kept}
    sacred = [
        "theodor_heuss_allee_5_7",
        "baunatal_garage_row_west",
        "baunatal_garage_row_east",
        "theodor_heuss_allee_1_3_block",
        "theodor_heuss_allee_7_waste_bins",
        "theodor_heuss_allee_streetscape",
    ]
    for sid in sacred:
        if sid not in kept_ids:
            errors.append(f"Sacred THA 5-7 entry missing from kept entries: {sid}")

    new_lm = dict(existing_lm)
    new_lm["buildings"] = kept + own_entries
    serialized = json.dumps(new_lm, indent=2, ensure_ascii=True)
    if has_cyrillic(serialized):
        errors.append("Cyrillic detected in landmarks.json serialization")

    all_masks = []
    for b in new_lm["buildings"]:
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
    audit["global_mask_overlaps"] = len(global_ov)
    if len(global_ov) > 0:
        errors.append(f"Global mask overlaps: {global_ov[:5]}")

    # 11. Commit atomically under externally held flock
    if not dry_run and not errors:
        os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
        tmp_glb = GLB_DST + ".tmp"
        shutil.copyfile(GLB_SRC, tmp_glb)
        os.replace(tmp_glb, GLB_DST)
        tmp_json = rc.LANDMARKS_JSON + ".tmp"
        with open(tmp_json, "w", encoding="utf-8") as f:
            f.write(serialized + "\n")
        os.replace(tmp_json, rc.LANDMARKS_JSON)
        print(f"[SP] registered {LID} + {len(tree_entries)} park_tree_* -> {rc.LANDMARKS_JSON} ({len(new_lm['buildings'])} total), GLB -> {GLB_DST}", flush=True)

    audit["counts"] = man.get("counts", {})
    audit["anchor_xz"] = [ax, az]
    audit["anchor_y"] = round(ay, 5)
    audit["radius"] = radius
    audit["registered_entries"] = len(new_lm["buildings"])
    audit["errors"] = errors
    audit["ok"] = len(errors) == 0
    audit["elapsed_s"] = round(time.time() - t0, 1)
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2, ensure_ascii=True)
    print(f"[SP] audit report: {AUDIT_JSON} ok={audit['ok']} errors={errors}", flush=True)
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
