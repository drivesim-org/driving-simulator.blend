# -*- coding: utf-8 -*-
import PIL, PIL.Image
import sys, math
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
key="ks068_ne_doenche_east"
scene = MapScene(name="c10diagb12", tiles=ALL_TILES, anchor_xz=(2065.0, -4800.0), radius=1050.0)
B.register_extra_mats(scene)
rects = B.BLOCKS[key]["rects"]
stats = {"built":0,"skipped":0,"heroes":0,"windows":0,"trees":0,"errors":[],"props":0}
occupied=[]
B.add_freilandlabor_hero(scene, by_id, stats, occupied)
for rec in scene.building_records:
    print("BLDG", getattr(rec,"name",""), [(round(float(p[0]),1),round(float(p[1]),1)) for p in rec.footprint])
# replicate richness calls with tracing by capturing occupied before/after
before=len(occupied)
n=B.add_doenche_east_richness(scene, key, rects, occupied, stats)
print("richness added:", n, "stats:", {k:v for k,v in stats.items() if k not in ('errors',)})
print("occupied new:")
for o in occupied[before:]:
    print("  occ x[%.1f,%.1f] z[%.1f,%.1f] c=(%.1f,%.1f)"%(o[0],o[1],o[2],o[3],0.5*(o[0]+o[1]),0.5*(o[2]+o[3])))
print("tris:", scene.mesh.triangle_count())
