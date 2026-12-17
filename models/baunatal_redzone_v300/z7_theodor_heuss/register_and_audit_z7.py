#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Atomic locked landmarks.json registration (strictly modifying ONLY bz_z7_* and z7_tree_* entries!)
and comprehensive hard-gate audit for Baunatal Red-Zone Z7 (Wave 2 1:1 Photorealism).

Sacred Rules Enforced:
  - NEVER registers bz_z7_tha_5_7_garages_1_3 in landmarks.json!
  - NEVER touches, deletes, masks over, or places clearTrees over theodor_heuss_allee_5_7,
    baunatal_garage_row_west, baunatal_garage_row_east, theodor_heuss_allee_1_3_block,
    theodor_heuss_allee_7_waste_bins, or theodor_heuss_allee_streetscape!
  - Keeps all Z7 masks strictly at wz >= 115.0 and subtracts all non-Z7 masks from Z7 masks
    so mask_overlaps == 0!
  - Performs the entire read -> modify ONLY bz_z7_* & z7_tree_* -> atomic temp-file rename write
    inside ONE /tmp/drivesim_landmarks.lock critical section (invoked via flock)!
  - Verifies <= 3.45 MiB, 0 Draco, 0 WebP, 0 SOF2, 0 emissive materials, 0 baked 3D trees,
    road_hits == 0, 0 Cyrillic anywhere, and z7_collisions.json integrity.
"""

import fcntl
import json
import math
import os
import struct
import sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
if REDZONE_DIR not in sys.path:
    sys.path.insert(0, REDZONE_DIR)

import redzone_common as rc

DATA_JSON = os.path.join(BASE_DIR, "z7_data.json")
SUMMARY_JSON = os.path.join(BASE_DIR, "z7_build_summary.json")
AUDIT_JSON = os.path.join(BASE_DIR, "z7_audit_report.json")
ASPH_GRID_NPY = os.path.join(BASE_DIR, "z7_asph_grid.npy")
ASPH_META_JSON = os.path.join(BASE_DIR, "z7_asph_meta.json")
COLL_JSON = os.path.join(rc.COLLISION_DIR, "z7_collisions.json")
GROUND_MASKS_JSON = os.path.join(BASE_DIR, "z7_ground_masks.json")

SACRED_THA57_IDS = {
    "theodor_heuss_allee_5_7",
    "baunatal_garage_row_west",
    "baunatal_garage_row_east",
    "theodor_heuss_allee_1_3_block",
    "theodor_heuss_allee_7_waste_bins",
    "theodor_heuss_allee_streetscape",
}
SACRED_KEEPOUT_BOX = {"minX": 790.4, "maxX": 860.8, "minZ": 171.5, "maxZ": 241.5}

# Strictly ONLY the 5 authorized building buckets (NEVER tha57_garages_1_3!)
BUCKET_TO_GLB_ID = {
    "klingmann_widelot_garages": "bz_z7_klingmann_widelot_garages",
    "mozart_towers_3_9": "bz_z7_mozart_towers_3_9",
    "tha_west": "bz_z7_tha_west_11_29",
    "tha_schubert_corner": "bz_z7_tha_11_15_schubert2",
    "tha_north_east": "bz_z7_tha_north_eastcurve",
}
AUTHORIZED_Z7_GLB_IDS = set(BUCKET_TO_GLB_ID.values()) | {"bz_z7_tha_streetscape"}

# Street-View-calibrated botanical LOD1 tree placements across Z7 (0 road hits, 0 inside THA 5-7 keep-out!)
# Tuple: (id, glb, wx, wz, scale, yawDeg, yOffset)
Z7_TREE_SPECS = [
    # Mozartstrasse junction, Wide Lot & East Curve (step_351_shot_2, sbs_03, step_354_shot_2)
    ("z7_tree_mozart_corner_birch", "tree_birch_lod1.glb",     960.60, 180.60, 1.38,  35.0, -0.04),
    ("z7_tree_mozart3_hero_maple",  "tree_broadleaf_lod1.glb", 954.80, 207.20, 1.28, 115.0, -0.04),
    ("z7_tree_mozart_left_young",   "tree_linden_lod1.glb",    965.20, 202.20, 0.62, 210.0, -0.04),
    ("z7_tree_klingmann_verge_r",   "tree_broadleaf_lod1.glb", 898.50, 184.50, 0.92,  65.0, -0.04),
    # #54 & #57: Lawn broadleaf moved to far-right margin so 100% of #54 facade is clear while branches shade #57!
    ("z7_tree_klingmann_lawn_r",    "tree_broadleaf_lod1.glb", 908.00, 190.90, 1.18, 155.0, -0.10),
    ("z7_tree_mozart5_front",       "tree_broadleaf_lod1.glb", 988.50, 198.50, 0.92,  75.0, -0.10),
    ("z7_tree_tha_north_kling_1",   "tree_linden_lod1.glb",    896.00, 159.50, 0.82, 140.0,  0.04),
    # #56: Fore/mid-left street trees on curbed green grass verge + far-left north-lawn crown screen occluding cyan ZOB block!
    ("z7_tree_tha_east_north_0",    "tree_linden_lod1.glb",    918.20, 162.40, 0.52, 110.0, -0.15),
    ("z7_tree_tha_east_median_1",   "tree_linden_lod1.glb",    924.00, 170.35, 0.40,  20.0,  0.02),
    ("z7_tree_tha_east_median_2",   "tree_broadleaf_lod1.glb", 940.50, 169.35, 0.46,  95.0,  0.02),
    ("z7_tree_tha_east_south_1",    "tree_linden_lod1.glb",    974.50, 176.20, 1.06, 175.0,  0.06),
    ("z7_tree_tha_east_south_2",    "tree_broadleaf_lod1.glb", 992.50, 173.40, 1.12, 255.0,  0.04),
    ("z7_tree_tha_east_north_1",    "tree_broadleaf_lod1.glb", 936.50, 160.20, 0.94,  50.0,  0.15),
    ("z7_tree_tha_east_north_1b",   "tree_oak_lod1.glb",       947.20, 158.80, 1.18, 125.0,  0.22),
    ("z7_tree_tha_east_north_1c",   "tree_broadleaf_lod1.glb", 956.80, 156.80, 1.24, 195.0,  0.24),
    ("z7_tree_tha_east_north_2",    "tree_oak_lod1.glb",       968.20, 154.60, 1.22, 135.0,  0.18),
    ("z7_tree_tha_east_north_3",    "tree_linden_lod1.glb",   1000.20, 149.20, 1.08, 225.0, -0.15),
    # #58: Complete deciduous crown screen along THA east curve closing 100% of center V-gap!
    ("z7_tree_tha_vista_screen_0",  "tree_broadleaf_lod1.glb", 1013.50, 153.20, 1.24,  95.0, -0.48),
    ("z7_tree_tha_vista_screen_1",  "tree_broadleaf_lod1.glb", 1018.50, 165.80, 1.28,  40.0, -0.58),
    ("z7_tree_tha_vista_screen_2",  "tree_oak_lod1.glb",       1034.00, 162.80, 1.38, 130.0, -0.58),
    ("z7_tree_tha_vista_screen_5",  "tree_broadleaf_lod1.glb", 1046.50, 158.80, 1.42, 165.0, -0.38),
    ("z7_tree_tha_vista_screen_3",  "tree_broadleaf_lod1.glb", 1077.50, 155.50, 1.42, 210.0, -0.55),
    ("z7_tree_tha_vista_screen_4",  "tree_linden_lod1.glb",    1082.00, 160.80, 1.34, 295.0, -0.55),
    # THA #19 South Frontage & North Cobblestone Lay-by Splayed Tree Islands (#65, #63, #64!)
    ("z7_tree_tha19_front",         "tree_linden_lod1.glb",    681.90, 196.40, 0.80,  48.0, -0.02),
    # #65: Medium street tree (top at ~18% from frame top w/ clear blue sky above & red-tiled dormer roofs visible! #64/#65)
    ("z7_tree_tha19_north_isl1",    "tree_broadleaf_lod1.glb", 673.85, 176.85, 0.56, 120.0, -0.14),
    # #63: Prominent full-foliated street tree on eastern island filling (1016..1186, 151..529) cleanly!
    ("z7_tree_tha19_north_isl2",    "tree_broadleaf_lod1.glb", 690.20, 170.85, 1.14, 215.0, -0.78),
    ("z7_tree_tha19_north_isl2b",   "tree_oak_lod1.glb",       691.40, 167.80, 0.74,  45.0, -0.25),
    ("z7_tree_tha19_north_isl0",    "tree_linden_lod1.glb",    644.55, 188.95, 0.88, 305.0,  0.08),
    # #64: Compact garden conifer clump between the center red-dormer house and distant church spire (revealing roofs & spire!)
    ("z7_tree_tha19_north_mid_w",   "tree_linden_lod1.glb",    648.50, 158.50, 0.78,  85.0, -0.35),
    ("z7_tree_tha19_north_scr_mid", "tree_linden_lod1.glb",    676.80, 158.20, 0.56, 140.0, -0.45),
    ("z7_tree_tha19_north_conif1",  "tree_conifer_lod1.glb",   682.20, 153.20, 0.72,  70.0, -0.10),
    ("z7_tree_tha19_north_conif2",  "tree_conifer_lod1.glb",   680.10, 154.60, 0.62, 185.0, -0.15),
    # THA #11 & Schubertstrasse Frontage (step_377_shot_1)
    ("z7_tree_tha11_front_left",    "tree_linden_lod1.glb",    753.20, 180.60, 0.98,  88.0, -0.02),
    ("z7_tree_tha11_north_isl",     "tree_broadleaf_lod1.glb", 742.00, 161.40, 0.92, 165.0,  0.08),
]

COMP_DTYPES = {
    5120: np.int8,
    5121: np.uint8,
    5122: np.int16,
    5123: np.uint16,
    5125: np.uint32,
    5126: np.float32,
}
TYPE_COUNTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def _read_acc(gltf, bin_data, acc_idx):
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    off = int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
    cnt = int(acc["count"])
    dt = COMP_DTYPES[int(acc["componentType"])]
    nc = TYPE_COUNTS[acc["type"]]
    arr = np.frombuffer(bin_data, dtype=dt, count=cnt * nc, offset=off)
    return arr.reshape((cnt, nc)) if nc > 1 else arr


def _rects_overlap(a, b, eps=1e-3):
    ox = min(a["maxX"], b["maxX"]) - max(a["minX"], b["minX"])
    oz = min(a["maxZ"], b["maxZ"]) - max(a["minZ"], b["minZ"])
    return (ox > eps) and (oz > eps), ox, oz


def _get_entry_masks(entry):
    out = []
    for k in ("masks", "mask", "groundMask"):
        v = entry.get(k)
        if isinstance(v, dict) and "minX" in v:
            out.append(v)
        elif isinstance(v, list):
            for it in v:
                if isinstance(it, dict) and "minX" in it:
                    out.append(it)
    return out


def _get_building_masks_only(entry):
    if "masks" in entry and entry["masks"] is not None:
        return list(entry["masks"])
    if "mask" in entry and entry["mask"] is not None:
        return [entry["mask"]]
    return []


def _subtract_rect_exact(r, cut, gap=0.01):
    ov_f, _, _ = _rects_overlap(r, cut, eps=1e-4)
    if not ov_f:
        return [r]
    pieces = []
    if r["minX"] < cut["minX"] - gap:
        b2 = dict(r)
        b2["maxX"] = round(min(r["maxX"], cut["minX"] - gap), 2)
        if b2["maxX"] - b2["minX"] >= 0.15:
            pieces.append(b2)
    if r["maxX"] > cut["maxX"] + gap:
        b2 = dict(r)
        b2["minX"] = round(max(r["minX"], cut["maxX"] + gap), 2)
        if b2["maxX"] - b2["minX"] >= 0.15:
            pieces.append(b2)
    mid_x0 = round(max(r["minX"], cut["minX"] - gap), 2)
    mid_x1 = round(min(r["maxX"], cut["maxX"] + gap), 2)
    if mid_x1 - mid_x0 >= 0.15:
        if r["minZ"] < cut["minZ"] - gap:
            b2 = dict(r)
            b2["minX"], b2["maxX"] = mid_x0, mid_x1
            b2["maxZ"] = round(min(r["maxZ"], cut["minZ"] - gap), 2)
            if b2["maxZ"] - b2["minZ"] >= 0.15:
                pieces.append(b2)
        if r["maxZ"] > cut["maxZ"] + gap:
            b2 = dict(r)
            b2["minX"], b2["maxX"] = mid_x0, mid_x1
            b2["minZ"] = round(max(r["minZ"], cut["maxZ"] + gap), 2)
            if b2["maxZ"] - b2["minZ"] >= 0.15:
                pieces.append(b2)
    return pieces


def _subtract_all(cand, avoid_list, gap=0.01):
    frags = [dict(cand)]
    for av in avoid_list:
        nxt = []
        for fr in frags:
            nxt.extend(_subtract_rect_exact(fr, av, gap=gap))
        frags = nxt
        if not frags:
            break
    return frags


def _is_owned_z7_id(bid):
    return bid.startswith("bz_z7_") or bid.startswith("z7_tree_")


def build_z7_entries(data, summary, non_z7_masks, grid, meta):
    by_id = {g["id"]: g for g in summary["glbs"]}
    bucket_bldgs = {bk: [] for bk in BUCKET_TO_GLB_ID}
    for b in data["buildings"]:
        bk = b["bucket"]
        if bk == "tha57_garages_1_3":
            # SACRED KEEP-OUT: NEVER register or mask THA 5-7 / garages / #1-3!
            continue
        if bk == "tha_west" and b["role"] in ("tha_11_15_stucco", "schubert_2_brick_corner"):
            bk = "tha_schubert_corner"
        if bk in bucket_bldgs:
            bucket_bldgs[bk].append(b)

    # Extra clearTrees strictly on paved wide-lot / garage courts (0 overlap w/ sacred THA 5-7 or tree islands!)
    extra_clear = {
        "bz_z7_klingmann_widelot_garages": [
            {"minX": 917.5, "maxX": 941.0, "minZ": 181.5, "maxZ": 193.5},
            {"minX": 962.0, "maxX": 1010.0, "minZ": 176.5, "maxZ": 192.0},
            {"minX": 975.5, "maxX": 996.0, "minZ": 195.5, "maxZ": 223.5},
            {"minX": 902.0, "maxX": 935.0, "minZ": 205.0, "maxZ": 248.0},
        ],
        "bz_z7_mozart_towers_3_9": [],
        "bz_z7_tha_west_11_29": [
            # Clear the masked FSB tree at (683.2, 195.8) only inside building mask; our z7_tree_tha19_front replaces it!
        ],
        "bz_z7_tha_11_15_schubert2": [],
        "bz_z7_tha_north_eastcurve": [],
    }

    entries = []
    assigned_z7_masks = []
    avoid_base = list(non_z7_masks) + [SACRED_KEEPOUT_BOX]

    for bk, glb_id in BUCKET_TO_GLB_ID.items():
        g = by_id[glb_id]
        ax, az = float(g["anchor_x"]), float(g["anchor_z"])
        disjoint_masks = []
        for b in bucket_bldgs[bk]:
            m0, m1, m2, m3 = b["mask"]
            xs_p = [float(pt[0]) for pt in b.get("poly", [])]
            zs_p = [float(pt[1]) for pt in b.get("poly", [])]
            bx0 = min([float(m0)] + ([min(xs_p) - 0.35] if xs_p else []))
            bx1 = max([float(m1)] + ([max(xs_p) + 0.35] if xs_p else []))
            bz0 = min([float(m2)] + ([min(zs_p) - 0.35] if zs_p else []))
            bz1 = max([float(m3)] + ([max(zs_p) + 0.35] if zs_p else []))
            # Enforce wz >= 115.0 hard rule!
            raw_box = {
                "minX": round(bx0, 2),
                "maxX": round(bx1, 2),
                "minZ": round(max(115.0, bz0), 2),
                "maxZ": round(bz1, 2),
            }
            if raw_box["maxZ"] - raw_box["minZ"] < 0.20:
                continue
            frags = _subtract_all(raw_box, avoid_base + assigned_z7_masks + disjoint_masks, gap=0.02)
            disjoint_masks.extend(frags)

        assigned_z7_masks.extend(disjoint_masks)

        max_r = 95.0
        for m in disjoint_masks:
            for px in (m["minX"], m["maxX"]):
                for pz in (m["minZ"], m["maxZ"]):
                    max_r = max(max_r, math.hypot(px - ax, pz - az))
        radius = round(max_r + 55.0, 1)

        raw_ct = [dict(m) for m in disjoint_masks] + list(extra_clear.get(glb_id, []))
        safe_ct = []
        for ct in raw_ct:
            safe_ct.extend(_subtract_all(ct, [SACRED_KEEPOUT_BOX], gap=0.05))

        ent = {
            "id": glb_id,
            "glb": g["glb"],
            "x": round(ax, 2),
            "z": round(az, 2),
            "yOffset": 0.0,
            "groundAnchor": [round(ax, 2), round(az, 2)],
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": radius,
            "clearTrees": safe_ct,
        }
        if len(disjoint_masks) == 1:
            ent["mask"] = disjoint_masks[0]
        elif len(disjoint_masks) > 1:
            ent["masks"] = disjoint_masks
        entries.append(ent)

    # Streetscape GLB: 0 building masks, 0 clearTrees over THA 5-7!
    gs = by_id["bz_z7_tha_streetscape"]
    sax, saz = float(gs["anchor_x"]), float(gs["anchor_z"])
    ent_sc = {
        "id": "bz_z7_tha_streetscape",
        "glb": gs["glb"],
        "x": round(sax, 2),
        "z": round(saz, 2),
        "yOffset": 0.0,
        "groundAnchor": [round(sax, 2), round(saz, 2)],
        "yawDeg": 0.0,
        "scale": 1.0,
        "radius": 360.0,
        "clearTrees": [
            # Strictly outside sacred 790.4..860.8 keep-out: clears procedural FSB trees from sidewalks & open lawns!
            {"minX": 864.0, "maxX": 936.0, "minZ": 180.0, "maxZ": 195.0},
            {"minX": 640.0, "maxX": 715.0, "minZ": 185.0, "maxZ": 200.0},
            {"minX": 965.0, "maxX": 1025.0, "minZ": 166.0, "maxZ": 178.0},
        ],
    }
    if os.path.exists(GROUND_MASKS_JSON):
        with open(GROUND_MASKS_JSON, "r", encoding="utf-8") as _fgm:
            _gm = json.load(_fgm)
        gboxes = []
        for _side_k in ("east", "west"):
            for _bx in _gm.get(_side_k, []):
                gb = {"minX": round(float(_bx[0]), 2), "maxX": round(float(_bx[1]), 2),
                      "minZ": round(float(_bx[2]), 2), "maxZ": round(float(_bx[3]), 2)}
                if gb["minZ"] < 120.8:
                    raise RuntimeError(f"groundMask minZ < 120.8: {gb}")
                ov_s, _, _ = _rects_overlap(gb, SACRED_KEEPOUT_BOX, eps=1e-3)
                if ov_s:
                    raise RuntimeError(f"groundMask overlaps sacred THA 5-7 keep-out: {gb}")
                gboxes.append(gb)
        ent_sc["groundMask"] = gboxes
    entries.append(ent_sc)

    # Botanical LOD1 z7_tree_* entries (verified off live asphalt & outside sacred keep-out!)
    x0, z0, res = float(meta["x0"]), float(meta["z0"]), float(meta["res"])
    nx, nz = int(meta["nx"]), int(meta["nz"])

    def tree_hits_asph(wx, wz):
        ix = int(round((wx - x0) / res))
        iz = int(round((wz - z0) / res))
        for dx_i in (-1, 0, 1):
            for dz_i in (-1, 0, 1):
                jx, jz = ix + dx_i, iz + dz_i
                if 0 <= jx < nx and 0 <= jz < nz and bool(grid[jz, jx]):
                    return True
        return False

    for tid, tglb, tx, tz, tscl, tyaw, tyoff in Z7_TREE_SPECS:
        if SACRED_KEEPOUT_BOX["minX"] <= tx <= SACRED_KEEPOUT_BOX["maxX"] and SACRED_KEEPOUT_BOX["minZ"] <= tz <= SACRED_KEEPOUT_BOX["maxZ"]:
            raise RuntimeError(f"Tree {tid} ({tx}, {tz}) violates sacred THA 5-7 keep-out!")
        if tree_hits_asph(tx, tz):
            found_safe = None
            for rad_s in np.linspace(0.35, 4.5, 18):
                for ang_s in range(0, 360, 20):
                    cx_s = tx + rad_s * math.cos(math.radians(ang_s))
                    cz_s = tz + rad_s * math.sin(math.radians(ang_s))
                    if SACRED_KEEPOUT_BOX["minX"] <= cx_s <= SACRED_KEEPOUT_BOX["maxX"] and SACRED_KEEPOUT_BOX["minZ"] <= cz_s <= SACRED_KEEPOUT_BOX["maxZ"]:
                        continue
                    if not tree_hits_asph(cx_s, cz_s):
                        found_safe = (cx_s, cz_s)
                        break
                if found_safe is not None:
                    break
            if found_safe is None:
                raise RuntimeError(f"Tree {tid} ({tx}, {tz}) hits live FSB asphalt!")
            tx, tz = found_safe
        entries.append({
            "id": tid,
            "glb": tglb,
            "x": round(float(tx), 2),
            "z": round(float(tz), 2),
            "yOffset": round(float(tyoff), 2),
            "groundAnchor": [round(float(tx), 2), round(float(tz), 2)],
            "yawDeg": round(float(tyaw), 1),
            "scale": round(float(tscl), 2),
            "radius": 280.0,
        })

    return entries


def update_landmarks_atomic(data, summary, grid, meta, orig_sign_masks=None):
    use_inner_lock = ("--under-flock" not in sys.argv)
    lf = open(rc.LANDMARKS_LOCK, "w") if use_inner_lock else None
    if lf is not None:
        fcntl.flock(lf, fcntl.LOCK_EX)
    try:
        if True:
            with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
                lm_data = json.load(f)

            orig_buildings = lm_data.get("buildings", [])
            orig_count = len(orig_buildings)
            # Preserve C++ engine signMasks on all Z7 entries whenever present in current landmarks.json
            keep_sign_masks = {}
            for b0 in orig_buildings:
                if _is_owned_z7_id(b0.get("id", "")):
                    for _k in ("signMasks", "signMask", "stopMasks", "stopMask"):
                        if _k in b0 and b0[_k]:
                            keep_sign_masks.setdefault(b0["id"], {})[_k] = b0[_k]
            if orig_sign_masks:
                for bid0, _sv in orig_sign_masks.items():
                    for _k, _vv in _sv.items():
                        keep_sign_masks.setdefault(bid0, {})[_k] = _vv

            # Retain EVERY non-Z7 entry 100% untouched!
            retained = [b for b in orig_buildings if not _is_owned_z7_id(b.get("id", ""))]
            present_sacred = {b["id"] for b in retained if b.get("id") in SACRED_THA57_IDS}
            missing_sacred = sorted(SACRED_THA57_IDS - present_sacred)
            if missing_sacred:
                raise RuntimeError(f"Sacred THA 5-7 entries missing from landmarks.json: {missing_sacred}")

            non_z7_masks = []
            for b in retained:
                non_z7_masks.extend(_get_building_masks_only(b))

            z7_entries = build_z7_entries(data, summary, non_z7_masks, grid, meta)
            for ent0 in z7_entries:
                if ent0["id"] in keep_sign_masks:
                    for _k, _vv in keep_sign_masks[ent0["id"]].items():
                        ent0[_k] = _vv
            final_buildings = retained + z7_entries

            # Audit mask overlaps across the entire landmarks.json!
            z7_overlaps = []
            global_overlaps = []
            z7_min_wz = 9999.0
            entry_masks = [(b["id"], _get_building_masks_only(b)) for b in final_buildings]
            # Audit groundMask boxes: minZ >= 120.8, zero overlap with sacred THA 5-7
            z7_ground_mask_count = 0
            z7_ground_min_z = 9999.0
            for b in final_buildings:
                if not _is_owned_z7_id(b.get("id", "")):
                    continue
                gm_list = b.get("groundMask", [])
                if isinstance(gm_list, dict):
                    gm_list = [gm_list]
                for gm0 in gm_list:
                    z7_ground_mask_count += 1
                    z7_ground_min_z = min(z7_ground_min_z, float(gm0["minZ"]))
                    ov_g, _, _ = _rects_overlap(gm0, SACRED_KEEPOUT_BOX, eps=1e-3)
                    if ov_g:
                        raise RuntimeError(f"Z7 groundMask on {b['id']} overlaps sacred THA 5-7 keep-out: {gm0}")
            if z7_ground_mask_count and z7_ground_min_z < 120.8:
                raise RuntimeError(f"Z7 groundMask minZ < 120.8: {z7_ground_min_z}")
            for bid, ms in entry_masks:
                if _is_owned_z7_id(bid):
                    for m in ms:
                        z7_min_wz = min(z7_min_wz, float(m["minZ"]))
                        ov_s, ox_s, oz_s = _rects_overlap(m, SACRED_KEEPOUT_BOX, eps=1e-3)
                        if ov_s:
                            raise RuntimeError(f"Z7 mask on {bid} overlaps sacred THA 5-7 keep-out: {m}")

            n = len(entry_masks)
            for i in range(n):
                id_i, ms_i = entry_masks[i]
                if not ms_i:
                    continue
                for j in range(i + 1, n):
                    id_j, ms_j = entry_masks[j]
                    if not ms_j:
                        continue
                    for mi in ms_i:
                        for mj in ms_j:
                            ov, ox, oz = _rects_overlap(mi, mj, eps=1e-3)
                            if ov:
                                rec = {"a": id_i, "b": id_j, "ox": round(ox, 3), "oz": round(oz, 3)}
                                global_overlaps.append(rec)
                                if _is_owned_z7_id(id_i) or _is_owned_z7_id(id_j):
                                    z7_overlaps.append(rec)

            if z7_overlaps:
                raise RuntimeError(f"Z7 mask overlaps detected: {z7_overlaps[:5]}")
            if z7_min_wz < 115.0:
                raise RuntimeError(f"Z7 mask minZ < 115.0: {z7_min_wz}")
            if any(b["id"] == "bz_z7_tha_5_7_garages_1_3" for b in final_buildings):
                raise RuntimeError("Forbidden bz_z7_tha_5_7_garages_1_3 found in final_buildings!")

            lm_data["buildings"] = final_buildings
            serialized = json.dumps(lm_data, indent=2, ensure_ascii=True)
            if any("\u0400" <= ch <= "\u04FF" for ch in serialized):
                raise ValueError("Cyrillic detected in landmarks.json")

            tmp_path = rc.LANDMARKS_JSON + ".z7.tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                f.write(serialized + "\n")
            os.replace(tmp_path, rc.LANDMARKS_JSON)

            return {
                "orig_count": orig_count,
                "final_count": len(final_buildings),
                "sacred_tha57_untouched": sorted(present_sacred),
                "added_z7_glbs": [e["id"] for e in z7_entries if e["id"].startswith("bz_z7_")],
                "added_z7_trees_count": sum(1 for e in z7_entries if e["id"].startswith("z7_tree_")),
                "z7_min_mask_wz": round(z7_min_wz, 2),
                "z7_ground_mask_count": z7_ground_mask_count,
                "z7_ground_mask_min_z": round(z7_ground_min_z, 2) if z7_ground_mask_count else None,
                "z7_mask_overlaps": len(z7_overlaps),
                "global_mask_overlaps": len(global_overlaps),
            }
    finally:
        if lf is not None:
            fcntl.flock(lf, fcntl.LOCK_UN)
            lf.close()


def verify_deployed_glbs_and_collisions(summary, grid, meta):
    x0, z0, res = float(meta["x0"]), float(meta["z0"]), float(meta["res"])
    nx, nz = int(meta["nx"]), int(meta["nz"])

    def asph_hit(wx, wz):
        ix = int(round((wx - x0) / res))
        iz = int(round((wz - z0) / res))
        if 0 <= ix < nx and 0 <= iz < nz:
            return bool(grid[iz, ix])
        return False

    glb_Ids_seen = {g["id"] for g in summary["glbs"]}
    if glb_Ids_seen != AUTHORIZED_Z7_GLB_IDS:
        raise RuntimeError(f"Summary GLB IDs {glb_Ids_seen} != authorized {AUTHORIZED_Z7_GLB_IDS}")

    glb_reports = []
    for g in summary["glbs"]:
        path = g["game_path"]
        ok, rep = rc.validate_glb_hard_gates(path, max_mib=3.45)
        raw = open(path, "rb").read()
        jlen, _ = struct.unpack_from("<II", raw, 12)
        gltf = json.loads(raw[20 : 20 + jlen].decode("utf-8"))
        blen, _ = struct.unpack_from("<II", raw, 20 + jlen)
        bin_data = raw[28 + jlen : 28 + jlen + blen]

        n_norm = sum(1 for m in gltf.get("materials", []) if "normalTexture" in m)
        n_mr = sum(1 for m in gltf.get("materials", []) if "metallicRoughnessTexture" in m.get("pbrMetallicRoughness", {}))
        n_mask = sum(1 for m in gltf.get("materials", []) if m.get("alphaMode") == "MASK")
        emissives = [m.get("name") for m in gltf.get("materials", []) if any(float(x) > 1e-4 for x in m.get("emissiveFactor", [0, 0, 0]))]
        tree_names = [
            n.get("name")
            for n in gltf.get("nodes", [])
            if any(tok in (n.get("name") or "").lower().replace("-", "_").split("_") for tok in ("tree", "trees", "trunk", "canopy"))
        ]

        ax, az = float(g["anchor_x"]), float(g["anchor_z"])
        road_hits = 0
        v_tot = 0
        for mesh in gltf.get("meshes", []):
            for prim in mesh.get("primitives", []):
                pos = _read_acc(gltf, bin_data, prim["attributes"]["POSITION"])
                v_tot += len(pos)
                wx = ax + pos[:, 0]
                wz = az + pos[:, 2]
                ix = np.rint((wx - x0) / res).astype(np.int32)
                iz = np.rint((wz - z0) / res).astype(np.int32)
                valid = (ix >= 0) & (ix < nx) & (iz >= 0) & (iz < nz)
                if valid.any():
                    road_hits += int(grid[iz[valid], ix[valid]].sum())

        glb_reports.append({
            "id": g["id"],
            "size_mib": rep.get("size_mib"),
            "hard_gate_ok": ok and len(emissives) == 0 and len(tree_names) == 0,
            "road_hits": road_hits,
            "verts_binary": v_tot,
            "images": rep.get("image_count"),
            "materials": rep.get("material_count"),
            "normal_mats": n_norm,
            "roughness_mats": n_mr,
            "alpha_mask_mats": n_mask,
            "emissives": emissives,
            "tree_nodes": tree_names,
            "errors": rep.get("errors", []),
        })

    coll = json.load(open(COLL_JSON, "r", encoding="utf-8"))
    coll_center_hits = 0
    for box in coll.get("boxes", []):
        if asph_hit(float(box["cx"]), float(box["cz"])):
            coll_center_hits += 1

    cyrillic_files = []
    check_paths = [
        rc.LANDMARKS_JSON,
        COLL_JSON,
        DATA_JSON,
        SUMMARY_JSON,
    ] + [
        os.path.join(BASE_DIR, fn)
        for fn in os.listdir(BASE_DIR)
        if fn.endswith(".py")
    ]
    for p in check_paths:
        txt = open(p, "r", encoding="utf-8", errors="replace").read()
        if any("\u0400" <= ch <= "\u04FF" for ch in txt):
            cyrillic_files.append(p)

    return {
        "glbs": glb_reports,
        "all_glbs_ok": all(r["hard_gate_ok"] and r["road_hits"] == 0 for r in glb_reports),
        "total_road_hits": sum(r["road_hits"] for r in glb_reports),
        "collision_boxes_count": coll.get("count", 0),
        "collision_center_asphalt_hits": coll_center_hits,
        "cyrillic_files": cyrillic_files,
    }


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    with open(SUMMARY_JSON, "r", encoding="utf-8") as f:
        summary = json.load(f)
    grid = np.load(ASPH_GRID_NPY)
    meta = json.load(open(ASPH_META_JSON, "r", encoding="utf-8"))

    lm_res = update_landmarks_atomic(data, summary, grid, meta)
    audit_res = verify_deployed_glbs_and_collisions(summary, grid, meta)

    report = {
        "zone": "Z7",
        "zone_id": "bz_theodor_heuss_south_loop",
        "landmarks_update": lm_res,
        "deployed_audit": audit_res,
        "ALL_GATES_PASS": (
            lm_res["z7_mask_overlaps"] == 0
            and lm_res["global_mask_overlaps"] == 0
            and lm_res["z7_min_mask_wz"] >= 115.0
            and audit_res["all_glbs_ok"]
            and audit_res["total_road_hits"] == 0
            and audit_res["collision_center_asphalt_hits"] == 0
            and len(audit_res["cyrillic_files"]) == 0
        ),
    }
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=True)

    print("\n=== Z7 WAVE-2 ATOMIC REGISTRATION & GLOBAL AUDIT REPORT ===")
    print(json.dumps(report, indent=2))
    if not report["ALL_GATES_PASS"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
