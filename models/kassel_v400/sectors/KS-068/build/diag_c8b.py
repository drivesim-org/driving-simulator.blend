# -*- coding: utf-8 -*-
import PIL, PIL.Image
import sys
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
scene = MapScene(name="c8diag2", tiles=ALL_TILES, anchor_xz=(1620.0, -4800.0), radius=1050.0)
B.register_extra_mats(scene)
stats = {"built":0,"skipped":0,"heroes":0,"windows":0,"trees":0,"errors":[],"props":0}
occupied = []
B.add_lfs_west_heroes(scene, by_id, stats, occupied)
for rec in scene.building_records:
    nm = getattr(rec, "name", "")
    if nm.endswith("k3og_east") or nm.endswith("fire_station"):
        print("REC", nm, "plinth=", rec.plinth_top_y, "eave=", rec.eave_y, "roof_h=", rec.roof_h, "floors=", rec.floors, "fh=", rec.floor_h)
        for ei in range(4):
            fr = rec.faces[str(ei)]
            p0=fr["p0"]; ux,uz=fr["ux"],fr["uz"]; nx,nz=fr["nx"],fr["nz"]; L=fr["L"]
            if (nm.endswith("k3og_east") and ei==1) or (nm.endswith("fire_station") and ei==0):
                print(f"  ei={ei} L={L:.2f} p0={p0} n=({nx:.2f},{nz:.2f}) u=({ux:.2f},{uz:.2f})")
                for u in [i*L/10 for i in range(11)]:
                    for d in (0.4, 1.2, 2.5):
                        wx=p0[0]+ux*u+nx*d; wz=p0[1]+uz*u+nz*d
                        g=float(sample_ground_y(scene.fsb, wx, wz))
                        if d==0.4:
                            asp=scene.fsb.has_asphalt_pad(wx,wz,pad=0.05,eps=0.0)
                            print(f"    u={u:5.1f} d=0.4 g={g:.2f} asp={int(asp)}", end="")
                        if d==2.5:
                            print(f" | d=2.5 g={g:.2f}")
print("done")
