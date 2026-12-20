# -*- coding: utf-8 -*-
"""Cycle 5 pre-analysis inside Blender: LFS asphalt map, curbside seeds, sidewalk scan stats."""
import os, sys, json, math
import PIL, PIL.Image
ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
SDIR = ROOT + "/models/kassel_v400/sectors/KS-068"
for p in (ROOT + "/models/baunatal_redzone_v300", ROOT + "/models/baunatal_v300",
          ROOT + "/models/kassel_v400/tools", ROOT + "/models/kassel_v400/sectors/KS-068/build"):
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
scene = MapScene(name="c5_analysis", tiles=ALL_TILES, anchor_xz=(1200.0, -5000.0), radius=1250.0)
fs = scene.fsb

# --- 1. LFS ASCII map (x 1822..1976 step 2, z -5236..-5152 step 2) ---
print("=== LFS MAP (rows z from -5152 down to -5236; # = asphalt pad0.05, B fire_station, S service, D drill, X breach, o burn) ===")
xs = list(range(1822, 1979, 2))
for z in range(-5152, -5239, -2):
    row = []
    for x in xs:
        if fs.has_asphalt_pad(x, z, pad=0.05, eps=0.0):
            ch = "#"
        elif 1837 <= x <= 1894 and -5218 <= z <= -5198:
            ch = "B"
        elif 1838 <= x <= 1854 and -5141 <= z <= -5130:
            ch = "S"
        elif 1833 <= x <= 1843 and -5161 <= z <= -5151:
            ch = "D"
        elif abs(x - 1856) <= 3 and abs(z + 5178) <= 2:
            ch = "X"
        elif abs(x - 1903) <= 3 and abs(z + 5213) <= 2:
            ch = "o"
        else:
            ch = "."
        row.append(ch)
    print(f"z={z:6d} " + "".join(row))
print("       " + "".join(str((x // 10) % 10) if x % 10 == 0 else " " for x in xs))
# ground levels at key spots
for (x, z) in ((1856, -5178), (1880, -5180), (1822, -5182), (1910, -5186), (1903, -5213), (1845, -5194), (1890, -5194), (1915, -5196)):
    print(f"  pt({x},{z}) g={sample_ground_y(fs, x, z):.2f} asphalt={fs.has_asphalt_pad(x, z, pad=0.05, eps=0.0)}")

# --- 2. Curbside seed scan per block ---
# Build conservative building occupancy boxes from GT polygons
gt_boxes = []
for b in gt["buildings"]:
    area = float(b.get("area_m2") or 0.0)
    if area < 20.0:
        continue
    poly = b.get("polygon_world") or b.get("hull_world") or []
    if len(poly) < 3:
        continue
    xs_ = [float(p[0]) for p in poly]; zs_ = [float(p[1]) for p in poly]
    gt_boxes.append((min(xs_), max(xs_), min(zs_), max(zs_)))

def inr(x, z, rect, m=0.0):
    return rect[0] + m <= x <= rect[1] - m and rect[2] + m <= z <= rect[3] - m

def test_bay(cx, cz, yaw_deg, rect_box):
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    nx, nz = -sa, ca
    if not inr(cx, cz, rect_box, 3.2):
        return False
    gs = []
    for lx in (-2.60, -1.30, 0.0, 1.30, 2.60):
        for lz in (-1.20, 0.0, 1.20):
            qx = cx + ca * lx + nx * lz
            qz = cz + sa * lx + nz * lz
            if not inr(qx, qz, rect_box, 1.5):
                return False
            if fs.has_asphalt_pad(qx, qz, pad=0.07, eps=0.0):
                return False
            for bx0, bx1, bz0, bz1 in gt_boxes:
                if bx0 - 0.55 <= qx <= bx1 + 0.55 and bz0 - 0.55 <= qz <= bz1 + 0.55:
                    return False
            gs.append(float(sample_ground_y(fs, qx, qz)))
    if max(gs) - min(gs) > 0.55:
        return False
    wv = []
    for lx in (-1.45, 1.45):
        for lz in (-0.80, 0.80):
            qx = cx + ca * lx + nx * lz
            qz = cz + sa * lx + nz * lz
            if fs.has_asphalt_pad(qx, qz, pad=0.10, eps=0.0):
                return False
            for bx0, bx1, bz0, bz1 in gt_boxes:
                if bx0 - 0.50 <= qx <= bx1 + 0.50 and bz0 - 0.50 <= qz <= bz1 + 0.50:
                    return False
            wv.append(float(sample_ground_y(fs, qx, qz)))
    if max(wv) - min(wv) > 0.085:
        return False
    return True

seeds = {k: [] for k in B.BLOCK_ORDER}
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
        nn = max(1, int(math.ceil(L / 6.0)))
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
            while s < 16.0:
                s += 0.35
                if fs.has_asphalt(x + nx * s, z + nz * s):
                    last = s
            if last is None or last < 0.5 or last > 12.0:
                continue
            for extra in (0.42, 0.62, 0.85):
                de = last + extra
                cx, cz = x + nx * de, z + nz * de
                key = B.assign_block(cx, cz)
                rect_box = B.BLOCKS[key]["rects"][0]
                if key == "ks068_ne_lfs_west":
                    # reserve forecourt & drill yard area
                    if 1830 <= cx <= 1915 and -5222 <= cz <= -5160:
                        continue
                if test_bay(cx, cz, yaw, rect_box):
                    if all(math.hypot(cx - sx, cz - sz) >= 6.4 for (sx, sz, _) in seeds[key]):
                        seeds[key].append((round(cx, 2), round(cz, 2), round(yaw, 1)))
                    break

print("=== CURBSIDE SEEDS ===")
for k, lst in seeds.items():
    if lst:
        print(k, len(lst))
        for s in lst[:14]:
            print("   ", s)

# --- 3. Sidewalk scan stats ---
print("=== SIDEWALK SCAN ===")
for key in B.BLOCK_ORDER:
    rect_box = B.BLOCKS[key]["rects"][0]
    runs = B._scan_street_sidewalks(scene, [rect_box], [], width=2.15, max_clear=3.6)
    tot = sum((len(B._resample_run_uniform(r, 1.0)) - 1) for _, r in runs if len(B._resample_run_uniform(r, 1.0)) >= 6)
    by_name = {}
    for nm, r in runs:
        pts = B._resample_run_uniform(r, 1.0)
        if len(pts) >= 6:
            by_name[nm] = by_name.get(nm, 0) + len(pts) - 1
    print(f"{key}: runs={len(runs)} potential_m={tot:.0f} top={sorted(by_name.items(), key=lambda t: -t[1])[:6]}")

# --- 4. Druseltalstrasse corridor building frontage & gaps ---
print("=== ARTERIAL CURATED SHOPS ===")
for bid, spec in B.CURATED_SHOPS.items():
    b = next((bb for bb in gt["buildings"] if bb["id"] == bid), None)
    if not b:
        continue
    cx, cz = float(b["cx"]), float(b["cz"])
    key = B.assign_block(cx, cz)
    print(f"  {bid:24s} {key:28s} cx={cx:7.1f} cz={cz:7.1f} area={b.get('area_m2',0):6.1f} h={b.get('height_m')} {spec[0]}")
