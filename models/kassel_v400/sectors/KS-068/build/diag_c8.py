# -*- coding: utf-8 -*-
"""Cycle 8 diagnostic: K3oG east/west & K3oD footprints, asphalt map around LFS Ausbildung G."""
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
B.SHOP_SPECS = dict(B.CURATED_SHOPS)
by_id = {str(b.get("id")): b for b in gt["buildings"]}
ALL_TILES = [(ix, iz) for ix in range(400, 405) for iz in range(388, 392)]
scene = MapScene(name="c8diag", tiles=ALL_TILES, anchor_xz=(1620.0, -4800.0), radius=1050.0)
B.register_extra_mats(scene)
fs = scene.fsb
key = "ks068_ne_lfs_west"
rects = B.BLOCKS[key]["rects"]
stats = {"built":0,"skipped":0,"heroes":0,"windows":0,"trees":0,"errors":[],"props":0}
occupied = []
B.add_lfs_west_heroes(scene, by_id, stats, occupied)
# inspect building records
for rec in scene.building_records:
    nm = getattr(rec, "name", "")
    if any(k in nm for k in ("k3od", "k3og", "k3op", "k3oh")):
        fp = [(float(p[0]), float(p[1])) for p in rec.footprint]
        print(f"REC {nm}: floors={rec.floors} fh={rec.floor_h} plinth={rec.plinth_top_y:.2f} eave={rec.eave_y:.2f} roof={rec.roof}")
        for ei in range(4):
            fr = rec.faces[str(ei)]
            p0 = fr["p0"]; ux, uz = fr["ux"], fr["uz"]; nx, nz = fr["nx"], fr["nz"]; L = fr["L"]
            mid = (p0[0] + ux * L * 0.5, p0[1] + uz * L * 0.5)
            # asphalt along normal at 2, 4, 6, 8, 10 m
            asp = []
            for d in (1.5, 3.0, 5.0, 7.0, 9.0, 12.0):
                qx, qz = mid[0] + nx * d, mid[1] + nz * d
                asp.append((d, int(fs.has_asphalt_pad(qx, qz, pad=0.05, eps=0.0))))
            print(f"   ei={ei} L={L:.1f} n=({nx:.2f},{nz:.2f}) mid=({mid[0]:.1f},{mid[1]:.1f}) p0=({p0[0]:.1f},{p0[1]:.1f}) u=({ux:.2f},{uz:.2f}) asp={asp}")

# asphalt ASCII map around K3oG east (x 1610..1680, z -5170..-5085 step 2)
print("=== ASPHALT MAP x 1610..1680 (cols), z -5170..-5085 (rows) ===")
xs = list(range(1610, 1683, 2))
print("      " + "".join(str((x // 10) % 10) if x % 10 == 0 else " " for x in xs))
print("      " + "".join(str(x % 10) if x % 10 == 0 else " " for x in xs))
for z in range(-5170, -5083, 2):
    row = []
    for x in xs:
        ch = "#" if fs.has_asphalt_pad(x, z, pad=0.05, eps=0.0) else "."
        # mark building footprint approx
        if 1602 <= x <= 1622 and -5158 <= z <= -5096:
            ch = "G"
        if 1555 <= x <= 1610 and -5152 <= z <= -5122:
            ch = "D"
        row.append(ch)
    print(f"z={z:6d} " + "".join(row))
for pt in ((1625,-5125),(1630,-5130),(1640,-5135),(1650,-5140),(1661,-5139)):
    print(pt, "g=", round(float(sample_ground_y(fs, *pt)), 2))
# check K3oG west actual building faces
print("scripts ok")
