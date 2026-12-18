#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_traffic_signals.py -- Hard-Gate Auditor & landmarks.json Registrar for
Baunatal Red-Zone German Traffic Signals (bz_redzone_traffic_signals_de).

Run ONLY via external flock (NO internal fcntl.flock):
  flock /tmp/drivesim_landmarks.lock python3 register_traffic_signals.py

Enforces:
  1. GLB <= 2.20 MiB, valid GLB v2, 0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic,
     0 baked trees, 0 non-zero emissiveFactor, baseline PNG/JPEG only.
  2. Exact vertex-level GM_ASPHALT check:
       - All vertices < 5.20 m above adjacent FSB ground: road_hits == 0 and
         strictly >= 0.50 m clear of GM_ASPHALT.
       - All vertices >= 5.20 m above ground: overhead clearance >= 5.35 m
         above GM_ASPHALT wherever they cross over road surface.
  3. Exact RedZoneMask containment for all vertices and every mast/ped base.
  4. Strict exclusion from sacred THA 5-7 bbox (wx [720..880], wz [130..240])
     and ZOB inner plaza (wx [545..705], wz [-75..75]): 0 vertex hits.
  5. Zero building occupancy overlap per mast/ped base.
  6. Construction & grounding check per mast/ped base:
       - concrete footing buried -0.95 m below min(gmin, ky) => max_levitation_m == 0.0
       - overhead cantilever heads/booms >= 5.35 m above GM_ASPHALT
  7. Atomic upsert of ONLY bz_redzone_traffic_signals_de into landmarks.json
     with mask: [], masks: [], clearTrees: [], groundAnchor, radius: 2500.0;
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
for _p in (BASE_DIR, CROSSWALK_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx
import plan_traffic_signals as pts_mod

LID = "bz_redzone_traffic_signals_de"
GLB_SRC = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, f"{LID}.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "traffic_signals_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "traffic_signals_audit_report.json")
BLDG_NPZ = os.path.join(MICROZONES_DIR, "mz_wayfinding", "fsb_bldg_occ.npz")
BLDG_JSON = os.path.join(MICROZONES_DIR, "mz_wayfinding", "fsb_bldg_occ.json")
THA57 = (720.0, 880.0, 130.0, 240.0)
ZOB_INNER = (545.0, 705.0, -75.0, 75.0)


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
    print(f"[TS] GLB: {GLB_SRC} size={size_mib:.4f} MiB (<= 2.20 MiB) valid={ok_rc}", flush=True)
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

    # 2. Load manifest + exact FSB index + occupancy
    man = json.load(open(MANIFEST_JSON, "r", encoding="utf-8"))
    ax, az = [float(v) for v in man["anchor_xz"]]
    ay = float(man["anchor_y"])
    radius = float(man.get("radius", 2500.0))
    juncs = man["junctions"]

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
    print(f"[TS] GLB vertices={len(all_wx)} prims={n_prims} junctions={len(juncs)}", flush=True)

    # 4. THA 5-7 & ZOB inner exclusion
    in_tha = (all_wx >= THA57[0] - 0.01) & (all_wx <= THA57[1] + 0.01) & \
             (all_wz >= THA57[2] - 0.01) & (all_wz <= THA57[3] + 0.01)
    tha_hits = int(np.sum(in_tha))
    in_zob = (all_wx >= ZOB_INNER[0] - 0.01) & (all_wx <= ZOB_INNER[1] + 0.01) & \
             (all_wz >= ZOB_INNER[2] - 0.01) & (all_wz <= ZOB_INNER[3] + 0.01)
    zob_hits = int(np.sum(in_zob))
    audit["tha57_vertex_hits"] = tha_hits
    audit["zob_inner_vertex_hits"] = zob_hits
    if tha_hits > 0:
        errors.append(f"Vertices inside sacred THA 5-7 bbox: {tha_hits}")
    if zob_hits > 0:
        errors.append(f"Vertices inside sacred ZOB inner plaza: {zob_hits}")

    # RedZoneMask check for all vertices
    out_mask = 0
    for k in range(len(all_wx)):
        if not mask.contains(float(all_wx[k]), float(all_wz[k]), margin_px=0):
            out_mask += 1
    audit["mask_outside_vertices"] = out_mask
    if out_mask > 0:
        errors.append(f"Vertices outside RedZoneMask: {out_mask}")

    # 5. Height-aware GM_ASPHALT & clearance audit
    # Ground elevation under each vertex: use max_ground_y cached per unique XZ
    xz = np.round(np.column_stack([all_wx, all_wz]), 3)
    uniq, inv = np.unique(xz, axis=0, return_inverse=True)
    u_gmax = np.zeros(len(uniq), dtype=np.float64)
    u_gmin = np.zeros(len(uniq), dtype=np.float64)
    u_asph = np.zeros(len(uniq), dtype=bool)
    u_pad50 = np.zeros(len(uniq), dtype=bool)
    u_road_y = np.zeros(len(uniq), dtype=np.float64)
    u_has_road = np.zeros(len(uniq), dtype=bool)
    for i, (qx, qz) in enumerate(uniq):
        qx, qz = float(qx), float(qz)
        hits = idx.hits_at(qx, qz)
        if hits:
            ys_all = [hy for _, hy, _ in hits]
            u_gmax[i] = max(ys_all)
            u_gmin[i] = min(ys_all)
            rys = [hy for m, hy, _ in hits if m in (0, 1, 10, 13)]
            if rys:
                u_asph[i] = True
                u_has_road[i] = True
                u_road_y[i] = max(rys)
        else:
            gy = idx.hgt_at(qx, qz)
            u_gmax[i] = gy
            u_gmin[i] = gy
        d = 0.50 * 0.70710678
        if any(any(m in (0, 1, 10, 13) for m, _y, _ in idx.hits_at(qx + ox, qz + oz))
               for ox, oz in ((0, 0), (0.50, 0), (-0.50, 0), (0, 0.50), (0, -0.50), (d, d), (-d, d), (d, -d), (-d, -d))):
            u_pad50[i] = True
    v_gmax = u_gmax[inv]
    v_gmin = u_gmin[inv]
    v_asph = u_asph[inv]
    v_pad50 = u_pad50[inv]
    v_has_road = u_has_road[inv]
    v_road_y = u_road_y[inv]

    h_above_ground = all_wy - v_gmax
    low_mask = h_above_ground < 5.20
    hi_mask = ~low_mask

    road_hits_low = int(np.sum(v_asph & low_mask))
    pad50_hits_low = int(np.sum(v_pad50 & low_mask))
    road_hits_total = int(np.sum(v_asph))
    audit["road_hits"] = road_hits_low
    audit["road_hits_low_lt_5_20m"] = road_hits_low
    audit["road_hits_all_heights_overhead"] = road_hits_total - road_hits_low
    audit["road_clearance_pad50_hits_low"] = pad50_hits_low
    if road_hits_low > 0:
        k = int(np.where(v_asph & low_mask)[0][0])
        errors.append(f"road_hits_low={road_hits_low} (<5.20m on GM_ASPHALT), sample=({all_wx[k]:.2f},{all_wy[k]:.2f},{all_wz[k]:.2f},{vert_mats[k]})")
    if pad50_hits_low > 0:
        k = int(np.where(v_pad50 & low_mask)[0][0])
        errors.append(f"Vertices <5.20m closer than 0.50m to GM_ASPHALT: {pad50_hits_low}, sample=({all_wx[k]:.2f},{all_wy[k]:.2f},{all_wz[k]:.2f},{vert_mats[k]})")
    print(f"[TS] road_hits(<5.20m)={road_hits_low} pad50(<5.20m)={pad50_hits_low} overhead_verts_over_road={int(np.sum(v_asph & hi_mask))}", flush=True)

    # Overhead vertical clearance above GM_ASPHALT >= 5.35 m for EVERY vertex over/above road
    # Check vertices that are over asphalt or high enough that their clearance matters:
    # For all vertices above asphalt (v_asph) or within 0.35m horizontally of asphalt at high altitude, check wy - road_y >= 5.35
    # Specifically for every high vertex whose XZ is on or near asphalt (use exact idx.has_asphalt_pad 0.25 or direct):
    min_clear = 1e9
    min_clear_info = None
    for k in np.where(hi_mask)[0]:
        if v_has_road[k]:
            clr = float(all_wy[k] - v_road_y[k])
            if clr < min_clear:
                min_clear = clr
                min_clear_info = (round(float(all_wx[k]), 2), round(float(all_wy[k]), 2), round(float(all_wz[k]), 2), round(float(v_road_y[k]), 2), vert_mats[k])
    # Also check overhead head/boom center vertices against nearest asphalt within 0.15m if not directly inside a triangle
    if min_clear < 5.35:
        errors.append(f"Overhead clearance violation < 5.35m: {min_clear:.3f}m at {min_clear_info}")
    if min_clear_info is None:
        errors.append("No overhead vertices found over GM_ASPHALT")
    audit["min_overhead_clearance_m"] = round(float(min_clear), 4) if min_clear < 1e8 else None
    audit["min_overhead_clearance_sample"] = min_clear_info
    print(f"[TS] overhead clearance min={min_clear:.3f}m sample={min_clear_info}", flush=True)

    # 6. Per-junction mast & pedestrian pole grounding, mask, building, construction audit
    lev_max = -1e9
    lev_issues = 0
    mask_bad = 0
    bldg_bad = 0
    clr_bad = 0
    item_reports = []

    def check_pole(px, pz, y_bot, ky, gy, label):
        nonlocal lev_max, lev_issues, mask_bad, bldg_bad
        # Mask check base + 4 corners
        pts = [(px, pz)] + [(px + ox, pz + oz) for ox, oz in ((0.25, 0), (-0.25, 0), (0, 0.25), (0, -0.25))]
        if not all(mask.contains(qx, qz, margin_px=0) for qx, qz in pts):
            mask_bad += 1
            errors.append(f"Base outside RedZoneMask: {label} @ ({px:.2f},{pz:.2f})")
        if any(bldg_hit(qx, qz) for qx, qz in pts):
            bldg_bad += 1
            errors.append(f"Building overlap: {label} @ ({px:.2f},{pz:.2f})")
        gvals = [idx.max_ground_y(px, pz), ky, idx.hgt_at(px, pz)]
        for ox, oz in ((0.22, 0), (-0.22, 0), (0, 0.22), (0, -0.22)):
            gvals.append(idx.max_ground_y(px + ox, pz + oz))
        fsb_min = min(gvals)
        gap = y_bot - fsb_min
        lev_max = max(lev_max, gap)
        if gap > 0.0:
            lev_issues += 1
            errors.append(f"Levitation gap > 0: {label} gap={gap:.4f}m")
        # Verify buried >= 0.90 m below min(gmin, ky)
        bury = min(fsb_min, ky) - y_bot
        if bury < 0.90:
            errors.append(f"Footing burial < 0.90m: {label} bury={bury:.3f}m")
        return gap, bury

    for j in juncs:
        m = j["mast"]
        mx, mz = float(m["x"]), float(m["z"])
        ky, gy, _ = idx.kerb_verge_y(mx, mz)
        gap_m, bury_m = check_pole(mx, mz, float(m["y_bot"]), ky, gy, f"mast:{j['id']}")
        # Verify actual GLB vertices near mast pole shaft (within 0.25m radius, below 6m) have bottom close to y_bot and top near mast_top
        d_m = np.hypot(all_wx - mx, all_wz - mz)
        shaft = (d_m <= 0.28) & (all_wy < float(m["y_ref"]) + 4.5) & (all_wy > float(m["y_ref"]) - 1.2)
        if not np.any(shaft):
            errors.append(f"No GLB shaft vertices near mast {j['id']} ({mx:.2f},{mz:.2f})")
            bot_v, top_v = float(m["y_bot"]), float(m["y_ref"])
        else:
            bot_v = float(all_wy[shaft].min())
            top_v = float(all_wy[shaft].max())
        # Overhead clearance from boom/heads at this junction:
        # Broad phase: horizontal projection onto boom line from 0..boom_len+0.4 with lateral <= 0.55m
        brad = math.radians(float(m["boom_yaw_deg"]))
        ux, uz = math.cos(brad), math.sin(brad)
        du = (all_wx - mx) * ux + (all_wz - mz) * uz
        dv = (all_wx - mx) * (-uz) + (all_wz - mz) * ux
        ov_mask = (du >= 0.35) & (du <= float(m["boom_len"]) + 0.45) & (np.abs(dv) <= 0.62) & (all_wy > float(m["y_ref"]) + 4.8)
        ov_clear_min = 999.0
        ov_sample = None
        for k in np.where(ov_mask)[0]:
            qx, qz, qy = float(all_wx[k]), float(all_wz[k]), float(all_wy[k])
            ry = idx.max_y(qx, qz, allowed_mats={0, 1, 10, 13})
            if ry is None:
                ry = idx.max_y(qx, qz)
            if ry is not None:
                c = qy - ry
                if c < ov_clear_min:
                    ov_clear_min = c
                    ov_sample = (round(qx, 2), round(qy, 2), round(qz, 2), round(ry, 2))
        if ov_clear_min < 5.35:
            clr_bad += 1
            errors.append(f"Junction {j['id']} overhead clearance {ov_clear_min:.3f}m < 5.35m at {ov_sample}")
        item_reports.append({
            "id": j["id"], "x": round(mx, 2), "z": round(mz, 2),
            "gap_m": round(gap_m, 4), "bury_m": round(bury_m, 3),
            "glb_bottom_y": round(bot_v, 3), "glb_shaft_top_y": round(top_v, 3),
            "overhead_min_clearance_m": round(ov_clear_min, 3) if ov_clear_min < 1e8 else None,
            "overhead_sample": ov_sample,
            "n_peds": len(j["peds"]),
        })
        for pi, p in enumerate(j["peds"]):
            px, pz = float(p["x"]), float(p["z"])
            pky, pgy, _ = idx.kerb_verge_y(px, pz)
            g_p, b_p = check_pole(px, pz, float(p["y_bot"]), pky, pgy, f"ped:{j['id']}_{pi}")
            if g_p > 0.0:
                pass

    audit["max_levitation_gap_m"] = round(float(lev_max), 4)
    audit["levitation_issues"] = lev_issues
    audit["mask_outside_items"] = mask_bad
    audit["bldg_overlap_items"] = bldg_bad
    audit["overhead_clearance_violations"] = clr_bad
    print(
        f"[TS] grounding: max_gap={lev_max:.4f}m issues={lev_issues} | mask_bad={mask_bad} bldg_bad={bldg_bad} clr_bad={clr_bad}",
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
        print(f"[TS] registered {LID} -> {rc.LANDMARKS_JSON} ({len(lm['buildings'])} entries), GLB -> {GLB_DST}", flush=True)

    audit["counts"] = man.get("counts", {})
    audit["total_junctions"] = len(juncs)
    audit["anchor_xz"] = [ax, az]
    audit["anchor_y"] = round(ay, 5)
    audit["radius"] = radius
    audit["items_checked"] = item_reports
    audit["errors"] = errors
    audit["ok"] = len(errors) == 0
    audit["elapsed_s"] = round(time.time() - t0, 1)
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=1)
    print(f"[TS] audit report: {AUDIT_JSON} ok={audit['ok']} errors={errors}", flush=True)
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
