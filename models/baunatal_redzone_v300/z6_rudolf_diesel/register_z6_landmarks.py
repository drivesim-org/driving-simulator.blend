#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Atomic locked landmarks.json updater & global hard-gate auditor for Baunatal Red-Zone Z6 (Wave 3).

Strict Rules Enforced:
  - Must be invoked inside ONE `flock /tmp/drivesim_landmarks.lock python3 register_z6_landmarks.py --under-flock` call
    (or acquires /tmp/drivesim_landmarks.lock internally if run standalone).
  - Modifies ONLY `bz_z6_*` and `z6_tree_*` entries in landmarks.json — 100% of all other entries
    in landmarks.json are preserved untouched!
  - Keeps ALL Z6 building masks strictly at wx <= 571.5 and wz >= -145.0, and dynamically subtracts
    every non-Z6 mask in landmarks.json so mask_overlaps == 0 globally!
  - Registers Street-View-calibrated botanical LOD1 `z6_tree_*` placements across Rudolf-Diesel-Str.,
    Tram Crossing, Lindenhof, Gethsemane Kirche, and THA #51-59, verifying tree_road_hits == 0!
  - Verifies all 4 deployed `bz_z6_*` GLBs pass <= 3.45 MiB, baseline JPEG/PNG only, 0 Draco, 0 WebP,
    0 SOF2, 0 emissives, 0 baked 3D trees, road_hits == 0, and 0 Cyrillic anywhere!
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

DATA_JSON = os.path.join(BASE_DIR, "z6_data.json")
SUMMARY_JSON = os.path.join(BASE_DIR, "z6_build_summary.json")
AUDIT_JSON = os.path.join(BASE_DIR, "z6_audit_report.json")
ASPH_NPY = os.path.join(BASE_DIR, "z6_asph_grid.npy")
ASPH_META = os.path.join(BASE_DIR, "z6_asph_meta.json")
COLL_JSON = os.path.join(rc.COLLISION_DIR, "z6_collisions.json")


def _is_owned_z6_id(bid):
    return bid.startswith("bz_z6_") or bid.startswith("z6_tree_")


def _get_building_masks(entry):
    boxes = []
    for k in ("mask", "masks"):
        val = entry.get(k)
        if not val:
            continue
        if isinstance(val, dict) and "minX" in val:
            boxes.append({
                "minX": float(val["minX"]), "maxX": float(val["maxX"]),
                "minZ": float(val["minZ"]), "maxZ": float(val["maxZ"]),
            })
        elif isinstance(val, list):
            for it in val:
                if isinstance(it, dict) and "minX" in it:
                    boxes.append({
                        "minX": float(it["minX"]), "maxX": float(it["maxX"]),
                        "minZ": float(it["minZ"]), "maxZ": float(it["maxZ"]),
                    })
    return boxes


def _rects_overlap(a, b, eps=1e-3):
    ox = min(a["maxX"], b["maxX"]) - max(a["minX"], b["minX"])
    oz = min(a["maxZ"], b["maxZ"]) - max(a["minZ"], b["minZ"])
    return (ox > eps and oz > eps), ox, oz


def _subtract_one(box, cut, gap=0.03):
    cx0, cx1 = cut["minX"] - gap, cut["maxX"] + gap
    cz0, cz1 = cut["minZ"] - gap, cut["maxZ"] + gap
    bx0, bx1, bz0, bz1 = box["minX"], box["maxX"], box["minZ"], box["maxZ"]
    if cx1 <= bx0 or cx0 >= bx1 or cz1 <= bz0 or cz0 >= bz1:
        return [box]
    out = []
    if cx0 > bx0 + 0.25:
        out.append({"minX": round(bx0, 2), "maxX": round(min(bx1, cx0), 2), "minZ": round(bz0, 2), "maxZ": round(bz1, 2)})
    if cx1 < bx1 - 0.25:
        out.append({"minX": round(max(bx0, cx1), 2), "maxX": round(bx1, 2), "minZ": round(bz0, 2), "maxZ": round(bz1, 2)})
    ix0, ix1 = max(bx0, cx0), min(bx1, cx1)
    if ix1 - ix0 > 0.25:
        if cz0 > bz0 + 0.25:
            out.append({"minX": round(ix0, 2), "maxX": round(ix1, 2), "minZ": round(bz0, 2), "maxZ": round(min(bz1, cz0), 2)})
        if cz1 < bz1 - 0.25:
            out.append({"minX": round(ix0, 2), "maxX": round(ix1, 2), "minZ": round(max(bz0, cz1), 2), "maxZ": round(bz1, 2)})
    return [r for r in out if (r["maxX"] - r["minX"] >= 0.25 and r["maxZ"] - r["minZ"] >= 0.25)]


def _subtract_all(box, cuts, gap=0.03):
    frags = [box]
    for c in cuts:
        nxt = []
        for f in frags:
            nxt.extend(_subtract_one(f, c, gap=gap))
        frags = nxt
        if not frags:
            break
    return frags


# Street-View-calibrated botanical LOD1 tree placements across Z6!
# Format: (id, glb, wx_hint, wz_hint, scale, yaw_deg)
# Note: scale ~0.52..0.96 matches real Street View canopy heights cleanly!
Z6_TREE_SPECS = [
    # 1. North Rudolf-Diesel-Strasse Avenue & Parallel Parking Bay (step_12, step_26_shot_1, step_41_shot_1)
    ("z6_tree_north_ave_w01",     "tree_linden_lod1.glb",    563.5, -136.0, 0.78,  25.0),
    ("z6_tree_north_ave_w02",     "tree_broadleaf_lod1.glb", 562.2, -120.0, 0.74, 115.0),
    ("z6_tree_north_ave_w03",     "tree_linden_lod1.glb",    561.5, -106.0, 0.76, 205.0),
    ("z6_tree_rd9_courtyard_birch","tree_birch_lod1.glb",    553.2, -96.5,  0.86,  45.0),
    ("z6_tree_rd9_bay_linden",    "tree_linden_lod1.glb",    557.2, -82.0,  0.72, 155.0),
    ("z6_tree_midn_verge_w01",    "tree_linden_lod1.glb",    557.8, -68.0,  0.76,  70.0),
    ("z6_tree_midn_verge_w02",    "tree_broadleaf_lod1.glb", 557.2, -56.0,  0.78, 185.0),
    ("z6_tree_midn_verge_w03",    "tree_linden_lod1.glb",    556.5, -44.0,  0.75, 290.0),
    ("z6_tree_midn_verge_w04",    "tree_broadleaf_lod1.glb", 555.8, -32.0,  0.80,  35.0),

    # 2. Tramway Level Crossing & Kiosk Pavilion Verge (step_41_shot_4.png & step_46.png!)
    ("z6_tree_tram_nw_sign30",    "tree_broadleaf_lod1.glb", 555.6, -23.5,  0.72, 125.0),
    ("z6_tree_tram_ne_kiosk1",    "tree_linden_lod1.glb",    564.8, -25.0,  0.80, 215.0),
    ("z6_tree_tram_ne_kiosk_lawn","tree_linden_lod1.glb",    570.0, -20.8,  0.80,  85.0),
    ("z6_tree_tram_ne_kiosk2",    "tree_linden_lod1.glb",    565.2, -15.4,  0.76,  60.0),
    ("z6_tree_tram_pav_roof_scr", "tree_linden_lod1.glb",    575.9, -17.5,  0.94,  75.0),
    ("z6_tree_tram_ne_bg_screen1","tree_linden_lod1.glb",    575.4,  -8.2,  0.94, 140.0),
    ("z6_tree_tram_ne_bg_screen2","tree_broadleaf_lod1.glb", 574.6,   6.0,  0.92, 250.0),
    ("z6_tree_tram_sw_rail1",     "tree_linden_lod1.glb",    553.8,   8.8,  0.84, 175.0),
    ("z6_tree_tram_se_rail1",     "tree_linden_lod1.glb",    565.8,   4.8,  0.82, 265.0),
    ("z6_tree_tram_west_track",   "tree_oak_lod1.glb",       504.0,   1.5,  0.82,  95.0),

    # 3. RD #11-15 Bungalows & East Parking Bay Divider Islands (step_16_shot_3 & step_48_shot_1..4!)
    ("z6_tree_rd11_west_01",      "tree_linden_lod1.glb",    553.2,  21.5,  0.82,  40.0),
    ("z6_tree_rd13_west_02",      "tree_linden_lod1.glb",    551.8,  32.5,  0.84, 150.0),
    ("z6_tree_rd15_west_03",      "tree_broadleaf_lod1.glb", 551.2,  44.5,  0.82, 240.0),
    ("z6_tree_rd_east_bay_01",    "tree_linden_lod1.glb",    562.2,  19.0,  0.76,  85.0),
    ("z6_tree_rd_east_bay_02",    "tree_broadleaf_lod1.glb", 562.2,  37.0,  0.80, 195.0),
    ("z6_tree_rd_east_bay_03",    "tree_linden_lod1.glb",    562.8,  55.0,  0.78, 305.0),
    ("z6_tree_gha_sw_park1",      "tree_oak_lod1.glb",       550.2,  74.0,  0.90,  55.0),
    ("z6_tree_gha_sw_park2",      "tree_linden_lod1.glb",    552.8,  88.0,  0.84, 165.0),
    ("z6_tree_gha_sw_park3",      "tree_broadleaf_lod1.glb", 554.8, 100.0,  0.80, 275.0),
    ("z6_tree_rd_east_bay_04",    "tree_linden_lod1.glb",    565.2,  73.0,  0.78, 110.0),
    ("z6_tree_rd_east_bay_05",    "tree_broadleaf_lod1.glb", 566.5,  91.0,  0.82, 220.0),
    ("z6_tree_rd_east_bay_06",    "tree_linden_lod1.glb",    568.5, 107.0,  0.76, 330.0),

    # 4. Lindenhof Plaza & Kaethe-Kollwitz-Weg / RD #17-21 Avenue (step_55_shot_1..4 & step_60!)
    ("z6_tree_lindenhof_plz_w1",  "tree_linden_lod1.glb",    563.2, 128.6,  0.72,  30.0),
    ("z6_tree_lindenhof_plz_w2",  "tree_linden_lod1.glb",    568.4, 144.2,  0.74, 140.0),
    ("z6_tree_lindenhof_plz_w3",  "tree_linden_lod1.glb",    548.5, 143.0,  0.76, 250.0),
    ("z6_tree_rd17_right_edge",   "tree_birch_lod1.glb",     556.8, 146.2,  0.80,  65.0),
    ("z6_tree_lindenhof_court_1", "tree_birch_lod1.glb",     546.5, 138.0,  0.82,  75.0),
    ("z6_tree_lindenhof_court_2", "tree_broadleaf_lod1.glb", 538.5, 142.5,  0.78, 185.0),
    ("z6_tree_kollwitz_plz_e1",   "tree_linden_lod1.glb",    576.4, 136.4,  0.88,  95.0),
    ("z6_tree_kollwitz_plz_e2",   "tree_linden_lod1.glb",    579.2, 146.2,  0.86, 210.0),
    ("z6_tree_kollwitz_plz_e3",   "tree_broadleaf_lod1.glb", 582.2, 155.8,  0.84, 315.0),
    ("z6_tree_rd17_ave_w1",       "tree_linden_lod1.glb",    570.6, 153.8,  0.76,  60.0),
    ("z6_tree_rd19_ave_w2",       "tree_broadleaf_lod1.glb", 575.4, 168.5,  0.80, 170.0),
    ("z6_tree_rd21_ave_w3",       "tree_linden_lod1.glb",    580.2, 183.5,  0.76, 280.0),
    ("z6_tree_rd19_ave_e1",       "tree_linden_lod1.glb",    585.4, 164.0,  0.80, 120.0),
    ("z6_tree_rd21_ave_e2",       "tree_broadleaf_lod1.glb", 590.5, 179.0,  0.82, 230.0),

    # 5. Gethsemane Kirche Forecourt & Split South Theodor-Heuss-Allee Islands (step_67_shot_1 & step_67_shot_2!)
    ("z6_tree_tha_splitter_isl",  "tree_broadleaf_lod1.glb", 598.8, 205.5,  0.62, 110.0),
    ("z6_tree_beethoven_isl_w",   "tree_linden_lod1.glb",    592.62, 233.28, 0.85, 35.0),
    ("z6_tree_beethoven_isl_e",   "tree_linden_lod1.glb",    592.82, 230.52, 0.64, 145.0),
    ("z6_tree_gethsemane_se_1",   "tree_linden_lod1.glb",    584.2, 213.8,  0.62,  45.0),
    ("z6_tree_gethsemane_s_2",    "tree_linden_lod1.glb",    552.2, 231.8,  0.74, 160.0),
    ("z6_tree_gethsemane_sw_3",   "tree_linden_lod1.glb",    547.2, 234.5,  0.82, 270.0),
    ("z6_tree_gethsemane_nw_4",   "tree_conifer_lod1.glb",   544.5, 214.0,  0.82,  85.0),
    ("z6_tree_parish_lawn_1",     "tree_birch_lod1.glb",     537.5, 239.5,  0.80, 195.0),
    ("z6_tree_parish_lawn_2",     "tree_linden_lod1.glb",    516.5, 248.5,  0.84, 310.0),

    # 6. THA #51-59 Embankment Flanks & South Courtyard (step_67_shot_3 & step_67_shot_4!)
    ("z6_tree_tha51_east_flank",  "tree_linden_lod1.glb",    548.5, 279.5,  0.78,  50.0),
    ("z6_tree_tha53_verge",       "tree_birch_lod1.glb",     546.5, 275.5,  0.68, 165.0),
    ("z6_tree_tha59_west_flank",  "tree_broadleaf_lod1.glb", 505.5, 279.0,  0.72, 275.0),
    ("z6_tree_tha55_south_yard1", "tree_conifer_lod1.glb",   519.0, 297.5,  0.84,  90.0),
    ("z6_tree_tha53_south_yard2", "tree_oak_lod1.glb",       529.5, 300.5,  0.82, 200.0),
]


def _snap_tree_safe(tx, tz, grid, meta, bldg_boxes):
    """Ensure every z6_tree_* trunk is >= 0.45m clear of live FSB asphalt AND outside all building masks!"""
    x0, z0, res = float(meta["x0"]), float(meta["z0"]), float(meta["res"])
    nz, nx = grid.shape
    r_cells = int(math.ceil(0.45 / res))

    def is_safe(wx, wz):
        ix = int(round((wx - x0) / res))
        iz = int(round((wz - z0) / res))
        a0, a1 = max(0, ix - r_cells), min(nx - 1, ix + r_cells)
        b0, b1 = max(0, iz - r_cells), min(nz - 1, iz + r_cells)
        if a0 <= a1 and b0 <= b1 and bool(grid[b0 : b1 + 1, a0 : a1 + 1].any()):
            return False
        for mb in bldg_boxes:
            if (mb["minX"] - 0.8) <= wx <= (mb["maxX"] + 0.8) and (mb["minZ"] - 0.8) <= wz <= (mb["maxZ"] + 0.8):
                return False
        return True

    if is_safe(tx, tz):
        return round(tx, 2), round(tz, 2)
    for rad in np.arange(0.6, 5.5, 0.5):
        for ai in range(16):
            ang = math.tau * ai / 16.0
            cx, cz = tx + rad * math.cos(ang), tz + rad * math.sin(ang)
            if is_safe(cx, cz):
                return round(float(cx), 2), round(float(cz), 2)
    raise RuntimeError(f"Could not find asphalt-safe & building-safe position near ({tx}, {tz})")


def _read_glb_positions(glb_path):
    raw = open(glb_path, "rb").read()
    jlen, _ = struct.unpack_from("<II", raw, 12)
    gltf = json.loads(raw[20 : 20 + jlen].decode("utf-8"))
    blen, _ = struct.unpack_from("<II", raw, 20 + jlen)
    bin_data = raw[28 + jlen : 28 + jlen + blen]
    accs = gltf.get("accessors", [])
    bvs = gltf.get("bufferViews", [])
    pts_all = []
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            ai = prim["attributes"]["POSITION"]
            acc = accs[ai]
            bv = bvs[acc["bufferView"]]
            off = int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
            cnt = int(acc["count"])
            stride = int(bv.get("byteStride", 12))
            if stride == 12:
                arr = np.frombuffer(bin_data, dtype=np.float32, count=cnt * 3, offset=off).reshape(cnt, 3)
            else:
                buf = np.frombuffer(bin_data, dtype=np.uint8, count=cnt * stride, offset=off).reshape(cnt, stride)
                arr = np.frombuffer(buf[:, :12].tobytes(), dtype=np.float32).reshape(cnt, 3)
            pts_all.append(arr)
    return gltf, (np.vstack(pts_all) if pts_all else np.zeros((0, 3), dtype=np.float32))


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    with open(SUMMARY_JSON, "r", encoding="utf-8") as f:
        summary = json.load(f)
    grid = np.load(ASPH_NPY)
    meta = json.load(open(ASPH_META, "r", encoding="utf-8"))

    use_inner_lock = ("--under-flock" not in sys.argv)
    lf = open(rc.LANDMARKS_LOCK, "w") if use_inner_lock else None
    if lf is not None:
        fcntl.flock(lf, fcntl.LOCK_EX)
    try:
        with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
            lm_data = json.load(f)

        orig_buildings = lm_data.get("buildings", [])
        orig_count = len(orig_buildings)

        # Preserve 100% of all non-Z6 entries untouched!
        retained = [b for b in orig_buildings if not _is_owned_z6_id(b.get("id", ""))]
        non_z6_masks = []
        for b in retained:
            non_z6_masks.extend(_get_building_masks(b))

        # Build strictly clamped (wx <= 571.5, wz >= -145.0) & globally non-overlapping Z6 masks!
        assigned_z6_masks = []

        def make_bucket_masks(bucket_name):
            out_m = []
            for b in data["buildings"]:
                if b["bucket"] != bucket_name or not b.get("mask"):
                    continue
                m0, m1, m2, m3 = [float(v) for v in b["mask"]]
                pad_l = 0.55 if b.get("role") == "lindenhof_rd17_21_block" else 0.0
                clamped = {
                    "minX": round(m0 - pad_l, 2),
                    "maxX": round(min(571.50, m1 + pad_l), 2),
                    "minZ": round(max(-145.00, m2 - pad_l), 2),
                    "maxZ": round(m3 + pad_l, 2),
                }
                if clamped["maxX"] - clamped["minX"] < 0.30 or clamped["maxZ"] - clamped["minZ"] < 0.30:
                    continue
                frags = _subtract_all(clamped, non_z6_masks + assigned_z6_masks + out_m, gap=0.03)
                out_m.extend(frags)
            assigned_z6_masks.extend(out_m)
            return out_m

        south_masks = make_bucket_masks("south")
        north_masks = make_bucket_masks("north")

        anchors = summary["anchors"]
        z6_glb_entries = [
            {
                "id": "bz_z6_gethsemane_south_blocks",
                "glb": "landmarks/bz_z6_gethsemane_south_blocks.glb",
                "x": anchors["bz_z6_gethsemane_south_blocks"][0],
                "z": anchors["bz_z6_gethsemane_south_blocks"][1],
                "yOffset": 0.0,
                "groundAnchor": anchors["bz_z6_gethsemane_south_blocks"],
                "yawDeg": 0.0,
                "scale": 1.0,
                "radius": 210.0,
                "masks": south_masks,
                "clearTrees": south_masks,
            },
            {
                "id": "bz_z6_lindenhof_north_blocks",
                "glb": "landmarks/bz_z6_lindenhof_north_blocks.glb",
                "x": anchors["bz_z6_lindenhof_north_blocks"][0],
                "z": anchors["bz_z6_lindenhof_north_blocks"][1],
                "yOffset": 0.0,
                "groundAnchor": anchors["bz_z6_lindenhof_north_blocks"],
                "yawDeg": 0.0,
                "scale": 1.0,
                "radius": 265.0,
                "masks": north_masks,
                "clearTrees": north_masks + [{"minX": 542.5, "maxX": 546.5, "minZ": 66.0, "maxZ": 69.2}],
            },
            {
                "id": "bz_z6_tram_north_streetscape",
                "glb": "landmarks/bz_z6_tram_north_streetscape.glb",
                "x": anchors["bz_z6_tram_north_streetscape"][0],
                "z": anchors["bz_z6_tram_north_streetscape"][1],
                "yOffset": 0.0,
                "groundAnchor": anchors["bz_z6_tram_north_streetscape"],
                "yawDeg": 0.0,
                "scale": 1.0,
                "radius": 240.0,
                "masks": [],
            },
            {
                "id": "bz_z6_south_plaza_streetscape",
                "glb": "landmarks/bz_z6_south_plaza_streetscape.glb",
                "x": anchors["bz_z6_south_plaza_streetscape"][0],
                "z": anchors["bz_z6_south_plaza_streetscape"][1],
                "yOffset": 0.0,
                "groundAnchor": anchors["bz_z6_south_plaza_streetscape"],
                "yawDeg": 0.0,
                "scale": 1.0,
                "radius": 240.0,
                "masks": [],
            },
        ]

        # Individual building footprints (skipping multi-block sector clear-masks > 2400 m2 that cover open grass verges),
        # plus full Gethsemane Kirche east sanctuary envelope!
        all_bldg_boxes = [
            m for m in non_z6_masks
            if max(m["maxX"] - m["minX"], m["maxZ"] - m["minZ"]) <= 95.0
        ] + [
            {"minX": b["bbox"][0], "maxX": b["bbox"][1], "minZ": b["bbox"][2], "maxZ": b["bbox"][3]}
            for b in data["buildings"]
        ]
        z6_tree_entries = []
        for tid, tglb, tx_h, tz_h, tscl, tyaw in Z6_TREE_SPECS:
            tx, tz = _snap_tree_safe(tx_h, tz_h, grid, meta, all_bldg_boxes)
            y_off_t = 0.36 if tid in ("z6_tree_beethoven_isl_w", "z6_tree_beethoven_isl_e") else -0.06
            z6_tree_entries.append({
                "id": tid,
                "glb": tglb,
                "x": tx,
                "z": tz,
                "yOffset": y_off_t,
                "groundAnchor": [tx, tz],
                "yawDeg": round(float(tyaw), 1),
                "scale": round(float(tscl), 2),
                "radius": 260.0,
            })

        final_buildings = retained + z6_glb_entries + z6_tree_entries

        # Verify mask boundaries & global mask_overlaps == 0 BEFORE atomic write!
        z6_max_wx = max((m["maxX"] for m in south_masks + north_masks), default=0.0)
        z6_min_wz = min((m["minZ"] for m in south_masks + north_masks), default=0.0)
        assert z6_max_wx <= 571.5001, f"Z6 mask maxX={z6_max_wx} exceeds 571.5!"
        assert z6_min_wz >= -145.0001, f"Z6 mask minZ={z6_min_wz} below -145.0!"

        entry_masks = [(b["id"], _get_building_masks(b)) for b in final_buildings]
        z6_overlaps = []
        global_overlaps = []
        n_e = len(entry_masks)
        for i in range(n_e):
            id_i, ms_i = entry_masks[i]
            if not ms_i:
                continue
            for j in range(i + 1, n_e):
                id_j, ms_j = entry_masks[j]
                if not ms_j:
                    continue
                for mi in ms_i:
                    for mj in ms_j:
                        ov, ox, oz = _rects_overlap(mi, mj, eps=1e-3)
                        if ov:
                            rec = {"a": id_i, "b": id_j, "ox": round(ox, 3), "oz": round(oz, 3)}
                            global_overlaps.append(rec)
                            if _is_owned_z6_id(id_i) or _is_owned_z6_id(id_j):
                                z6_overlaps.append(rec)

        if z6_overlaps:
            raise RuntimeError(f"Z6 mask overlaps detected: {z6_overlaps[:5]}")

        lm_data["buildings"] = final_buildings
        serialized = json.dumps(lm_data, indent=2, ensure_ascii=True)
        if any("\u0400" <= ch <= "\u04FF" for ch in serialized):
            raise ValueError("Cyrillic detected in landmarks.json!")

        tmp_path = rc.LANDMARKS_JSON + ".z6.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            f.write(serialized + "\n")
        os.replace(tmp_path, rc.LANDMARKS_JSON)
    finally:
        if lf is not None:
            fcntl.flock(lf, fcntl.LOCK_UN)
            lf.close()

    # Post-write full binary GLB & collision audit
    x0, z0, res = float(meta["x0"]), float(meta["z0"]), float(meta["res"])
    nz, nx = grid.shape
    glb_audit = {}
    total_road_hits = 0
    all_glb_ok = True

    for e in z6_glb_entries:
        gp = os.path.join(rc.BLEND_ROOT, "docs", "game_assets", e["glb"])
        ok, rep = rc.validate_glb_hard_gates(gp, max_mib=3.45)
        gltf, pos = _read_glb_positions(gp)
        wx = float(e["x"]) + pos[:, 0]
        wz = float(e["z"]) + pos[:, 2]
        ix = np.rint((wx - x0) / res).astype(np.int32)
        iz = np.rint((wz - z0) / res).astype(np.int32)
        valid = (ix >= 0) & (ix < nx) & (iz >= 0) & (iz < nz)
        rh = int(grid[iz[valid], ix[valid]].sum()) if valid.any() else 0
        total_road_hits += rh

        emissives = [m.get("name") for m in gltf.get("materials", []) if any(float(x) > 1e-4 for x in m.get("emissiveFactor", [0, 0, 0]))]
        n_norm = sum(1 for m in gltf.get("materials", []) if "normalTexture" in m)
        n_mr = sum(1 for m in gltf.get("materials", []) if "metallicRoughnessTexture" in m.get("pbrMetallicRoughness", {}))
        n_mask = sum(1 for m in gltf.get("materials", []) if m.get("alphaMode") == "MASK")
        tree_nodes = [
            n.get("name") for n in gltf.get("nodes", [])
            if any(tok in (n.get("name") or "").lower().replace("-", "_").split("_") for tok in ("tree", "trees", "trunk", "canopy"))
        ]
        g_ok = ok and rh == 0 and len(emissives) == 0 and len(tree_nodes) == 0
        all_glb_ok = all_glb_ok and g_ok
        glb_audit[e["id"]] = {
            "ok": g_ok,
            "size_mib": rep["size_mib"],
            "verts_binary": int(len(pos)),
            "road_hits": rh,
            "images": rep["image_count"],
            "materials": rep["material_count"],
            "normal_mats": n_norm,
            "roughness_mats": n_mr,
            "alpha_mask_mats": n_mask,
            "emissives": emissives,
            "tree_nodes": tree_nodes,
            "errors": rep["errors"],
        }

    # Verify tree_road_hits == 0
    tree_road_hits = 0
    for te in z6_tree_entries:
        ix = int(round((te["x"] - x0) / res))
        iz = int(round((te["z"] - z0) / res))
        for dx_i in (-1, 0, 1):
            for dz_i in (-1, 0, 1):
                jx, jz = ix + dx_i, iz + dz_i
                if 0 <= jx < nx and 0 <= jz < nz and bool(grid[jz, jx]):
                    tree_road_hits += 1

    # Verify collision boxes & 0 Cyrillic across all Z6 scripts and JSONs
    coll = json.load(open(COLL_JSON, "r", encoding="utf-8"))
    coll_hits = 0
    for box in coll.get("boxes", []):
        ix = int(round((float(box["cx"]) - x0) / res))
        iz = int(round((float(box["cz"]) - z0) / res))
        if 0 <= ix < nx and 0 <= iz < nz and bool(grid[iz, ix]):
            coll_hits += 1

    cyrillic_files = []
    check_paths = [rc.LANDMARKS_JSON, COLL_JSON, DATA_JSON, SUMMARY_JSON] + [
        os.path.join(BASE_DIR, fn) for fn in os.listdir(BASE_DIR) if fn.endswith(".py")
    ]
    for p in check_paths:
        txt = open(p, "r", encoding="utf-8", errors="replace").read()
        if any("\u0400" <= ch <= "\u04FF" for ch in txt):
            cyrillic_files.append(p)

    audit = {
        "zone": "Z6",
        "orig_landmarks_count": orig_count,
        "final_landmarks_count": len(final_buildings),
        "registered_glbs": [e["id"] for e in z6_glb_entries],
        "registered_trees_count": len(z6_tree_entries),
        "z6_max_mask_wx": round(z6_max_wx, 2),
        "z6_min_mask_wz": round(z6_min_wz, 2),
        "z6_mask_overlaps": len(z6_overlaps),
        "global_mask_overlaps": len(global_overlaps),
        "total_road_hits": total_road_hits,
        "tree_road_hits": tree_road_hits,
        "collision_boxes_count": coll.get("count", 0),
        "collision_center_asphalt_hits": coll_hits,
        "cyrillic_files": cyrillic_files,
        "all_glbs_pass_hard_gates": all_glb_ok,
        "glbs": glb_audit,
        "ALL_GATES_PASS": (
            all_glb_ok
            and total_road_hits == 0
            and tree_road_hits == 0
            and coll_hits == 0
            and len(z6_overlaps) == 0
            and len(global_overlaps) == 0
            and z6_max_wx <= 571.5
            and z6_min_wz >= -145.0
            and len(cyrillic_files) == 0
        ),
    }
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2, ensure_ascii=True)

    print("=== Z6 WAVE-3 FULL HARD-GATE AUDIT ===")
    print(json.dumps(audit, indent=2))
    assert audit["ALL_GATES_PASS"], "Z6 HARD GATE AUDIT FAILED!"


if __name__ == "__main__":
    main()
