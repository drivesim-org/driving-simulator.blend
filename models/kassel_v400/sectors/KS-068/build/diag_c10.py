# -*- coding: utf-8 -*-
import PIL, PIL.Image
import sys, math, json
ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
SDIR = ROOT + "/models/kassel_v400/sectors/KS-068"
for p in (ROOT + "/models/baunatal_redzone_v300", ROOT + "/models/baunatal_v300",
          ROOT + "/models/kassel_v400/tools", SDIR + "/build"):
    if p not in sys.path:
        sys.path.insert(0, p)
import bpy
import kassel_builder_kit as kbk
from mapkit import MapScene
import build_ks_068 as B
gt = kbk.load_sector_gt("KS-068")
osm = gt.get("osm", {}) or {}
B.OSM_STREETS = list(osm.get("streets", []) or [])
B.OSM_PARKING = [a for a in (osm.get("amenities", []) or []) if a.get("amenity") in ("parking", "parking_space")]
B.OSM_ROAD_PTS = B.build_osm_road_points()
B.SHOP_SPECS = dict(B.CURATED_SHOPS)
by_id = {str(b.get("id")): b for b in gt["buildings"]}
ALL_TILES = [(ix, iz) for ix in range(400, 405) for iz in range(388, 392)]
key="ks068_ne_lfs_west"
scene = MapScene(name="c10diag", tiles=ALL_TILES, anchor_xz=(1620.0, -4800.0), radius=1050.0)
B.register_extra_mats(scene)
tune = B.BLOCK_TUNE[key]
B.RELIEF_CFG["level"]=tune["relief"]; B.RELIEF_CFG["lean"]=tune["lean"]; B.RELIEF_CFG["limit"]=tune["cap"]-4800
rects = B.BLOCKS[key]["rects"]
stats = {"built":0,"skipped":0,"heroes":0,"windows":0,"trees":0,"errors":[],"props":0}
occupied=[]
# build generic blds in B11 only
blds=[]
for b in gt["buildings"]:
    bid=str(b.get("id",""))
    if bid=="Building_DEHE06180000K3oI": continue
    btype=str(b.get("building_type") or "").lower()
    area=float(b.get("area_m2") or 0.0)
    if area<25.0: continue
    if bid not in B.HERO_IDS and btype in ("garage","garages","carport","hut","service","shed") and area<60: continue
    if B.assign_block(float(b["cx"]),float(b["cz"]))==key: blds.append(b)
print("B11 assigned:", [(b["id"], round(b["cx"]), round(b["cz"])) for b in blds if str(b["id"]) not in B.HERO_IDS])
for idx,b in enumerate(blds):
    if str(b.get("id")) in B.HERO_IDS: continue
    B.build_generic_building(scene, b, idx, key, rects, stats, occupied)
for rec in scene.building_records:
    nm=getattr(rec,"name","")
    if nm.startswith(key+"_"):
        fp=[(round(float(p[0]),1),round(float(p[1]),1)) for p in rec.footprint]
        print(f"REC {nm} roof={rec.roof} fl={rec.floors} fh={rec.floor_h} roof_h={rec.roof_h:.2f} wall={rec.wall_mat} fp={fp}")
print("tris after generic:", scene.mesh.triangle_count(), "built", stats["built"])
