# -*- coding: utf-8 -*-
"""Cycle 5 quick curbside seed scan (corrected lateral clearance) + Druseltal building dims."""
import os, sys, json, math
import PIL, PIL.Image
ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
SDIR = ROOT + "/models/kassel_v400/sectors/KS-068"
for p in (ROOT + "/models/baunatal_redzone_v300", ROOT + "/models/baunatal_v300",
          ROOT + "/models/kassel_v400/tools", SDIR + "/build"):
    if p not in sys.path:
        sys.path.insert(0, p)
import bpy
import kassel_builder_kit as kbk
from mapkit import MapScene
from mapkit.terrain_math import sample_ground_y
import build_ks_068 as B

gt = kbk.load_sector_gt("KS-068")
osm = gt.get("osm", {}) or {}
B.OSM_STREETS = list(osm.get("streets", []) or [])
B.OSM_PARKING = [a for a in (osm.get("amenities", []) or []) if a.get("amenity") in ("parking", "parking_space")]
B.OSM_ROAD_PTS = B.build_osm_road_points()
ALL_TILES = [(ix, iz) for ix in range(400, 405) for iz in range(388, 392)]
scene = MapScene(name="c5_seeds", tiles=ALL_TILES, anchor_xz=(1200.0, -5000.0), radius=1250.0)
fs = scene.fsb

gt_boxes = []
for b in gt["buildings"]:
    bid = str(b.get("id", ""))
    if bid == "Building_DEHE06180000K3oI":
        continue
    btype = str(b.get("building_type") or "").lower()
    area = float(b.get("area_m2") or 0.0)
    if area < 25.0:
        continue
    if bid not in B.HERO_IDS and btype in ("garage", "garages", "carport", "hut", "service", "shed") and area < 60.0:
        continue
    poly = b.get("polygon_world") or b.get("hull_world") or []
    if len(poly) < 3:
        continue
    xs_ = [float(p[0]) for p in poly]; zs_ = [float(p[1]) for p in poly]
    gt_boxes.append((min(xs_), max(xs_), min(zs_), max(zs_)))

def inr(x, z, rect, m=0.0):
    return rect[0] + m <= x <= rect[1] - m and rect[2] + m <= z <= rect[3] - m

def occ_hit(x, z, pad=0.55):
    for bx0, bx1, bz0, bz1 in gt_boxes:
        if bx0 - pad <= x <= bx1 + pad and bz0 - pad <= z <= bz1 + pad:
            return True
    return False

def test_bay(cx, cz, yaw_deg, rect_box, pad_asph=0.06):
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    nx, nz = -sa, ca
    if not inr(cx, cz, rect_box, 3.3):
        return False
    gs = []
    for lx in (-2.55, -1.28, 0.0, 1.28, 2.55):
        for lz in (-1.16, 0.0, 1.16):
            qx = cx + ca * lx + nx * lz
            qz = cz + sa * lx + nz * lz
            if not inr(qx, qz, rect_box, 1.4):
                return False
            if fs.has_asphalt_pad(qx, qz, pad=pad_asph, eps=0.0):
                return False
            if occ_hit(qx, qz, 0.55):
                return False
            gs.append(float(sample_ground_y(fs, qx, qz)))
    if max(gs) - min(gs) > 0.55:
        return False
    wv = []
    for lx in (-1.42, 1.42):
        for lz in (-0.78, 0.78):
            qx = cx + ca * lx + nx * lz
            qz = cz + sa * lx + nz * lz
            if fs.has_asphalt_pad(qx, qz, pad=0.10, eps=0.0) or occ_hit(qx, qz, 0.50):
                return False
            wv.append(float(sample_ground_y(fs, qx, qz)))
    if max(wv) - min(wv) > 0.085:
        return False
    return True

seeds = {k: [] for k in B.BLOCK_ORDER}
# Also record sidewalk/road centerline info for furniture planning
for st in B.OSM_STREETS:
    nm = B._norm_street_name(st.get("name") or "")
    hw = st.get("highway") or ""
    if not nm or hw in ("footway", "path", "track", "steps", "cycleway", "service", "pedestrian"):
        continue
    if not any(nm.startswith(p) for p in B.SW_PRIO_NAMES):
        continue
    g = [(float(p[0]), float(p[1])) for p in (st.get("geometry_world") or []) if p and len(p) >= 2]
    if len(g) < 2:
        continue
    dense = []
    for i in range(len(g) - 1):
        ax, az = g[i]; bx, bz = g[i + 1]
        L = math.hypot(bx - ax, bz - az)
        if L < 0.4:
            continue
        nn = max(1, int(math.ceil(L / 7.0)))
        for k in range(nn):
            dense.append((ax + (bx - ax) * k / nn, az + (bz - az) * k / nn))
    dense.append(g[-1])
    nd = len(dense)
    for i in range(nd):
        x, z = dense[i]
        i0 = max(0, i - 1); i1 = min(nd - 1, i + 1)
        tx, tz = dense[i1][0] - dense[i0][0], dense[i1][1] - dense[i0][1]
        tl = math.hypot(tx, tz)
        if tl < 1e-6:
            continue
        yaw = math.degrees(math.atan2(tz, tx))
        for side in (1.0, -1.0):
            nx, nz = -tz / tl * side, tx / tl * side
            last = None
            s = 0.0
            if fs.has_asphalt(x, z):
                last = 0.0
            while s < 15.0:
                s += 0.35
                if fs.has_asphalt(x + nx * s, z + nz * s):
                    last = s
            if last is None or last < 0.5 or last > 11.0:
                continue
            for extra in (1.42, 1.62, 1.85, 2.15, 2.5, 2.9):
                de = last + extra
                cx, cz = x + nx * de, z + nz * de
                key = B.assign_block(cx, cz)
                rect_box = B.BLOCKS[key]["rects"][0]
                if key == "ks068_ne_lfs_west":
                    if 1830 <= cx <= 1925 and -5222 <= cz <= -5154:
                        continue
                if key == "ks068_sw_hub_augustinum":
                    if 845 <= cx <= 915 and -5435 <= cz <= -5355:
                        continue
                if test_bay(cx, cz, yaw, rect_box):
                    if all(math.hypot(cx - sx, cz - sz) >= 6.6 for (sx, sz, _) in seeds[key]):
                        seeds[key].append((round(cx, 2), round(cz, 2), round(yaw, 1)))
                    break

print("=== CURBSIDE SEEDS C5 ===")
for k, lst in seeds.items():
    print(f"'{k}': [")
    for s in lst[:20]:
        print(f"    {s},")
    print("],")

# Druseltal podium candidate dimensions
print("=== PODIUM CANDIDATES ===")
cand_ids = [
    "way/193927931", "way/166622239",
    "way/319295424", "way/369279087", "way/193856273", "way/193855846", "way/193927941", "way/193927933",
    "way/305742841", "way/319295419", "way/319295417", "way/193927938", "way/193927939", "way/193927947", "way/193927944", "way/193927930", "way/363529837",
    "way/193601372", "way/1217177844", "way/193601379", "way/193601382", "way/369248654", "way/369248642", "way/369248643",
    "way/369252082", "way/369252083", "way/369252079", "way/369252088", "way/369249665", "way/192461301", "way/192461296", "way/349148913", "way/1105711466", "way/369252076",
    "way/192459376", "way/184499804", "way/160462964", "way/184499807", "way/184499770",
]
by_id = {str(b.get("id")): b for b in gt["buildings"]}
for bid in cand_ids:
    b = by_id.get(bid)
    if not b:
        print(f"  MISSING {bid}")
        continue
    poly = B.clean_poly(b.get("polygon_world") or b.get("hull_world") or [])
    cx, cz = float(b["cx"]), float(b["cz"])
    key = B.assign_block(cx, cz)
    # compute obb dims
    obc, oa, ang = B.min_area_obb(poly) if len(poly) >= 3 else (None,0,0)
    if obc:
        lens = sorted([math.hypot(obc[(i+1)%4][0]-obc[i][0], obc[(i+1)%4][1]-obc[i][1]) for i in range(4)])
        dim = f"{lens[-1]:.1f}x{lens[1]:.1f}"
    else:
        dim = "?"
    print(f"  {bid:23s} {key:28s} cx={cx:7.1f} cz={cz:7.1f} area={b.get('area_m2',0):6.1f} h={b.get('height_m')} lv={b.get('levels')} bt={b.get('building_type')} dim={dim} name={b.get('name') or ''}")
