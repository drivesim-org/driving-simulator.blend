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
scene = MapScene(name="c8diag3", tiles=ALL_TILES, anchor_xz=(1620.0, -4800.0), radius=1050.0)
B.register_extra_mats(scene)
stats = {"built":0,"skipped":0,"heroes":0,"windows":0,"trees":0,"errors":[],"props":0}
occupied = []
B.add_lfs_west_heroes(scene, by_id, stats, occupied)
B.add_lfs_north_heroes(scene, by_id, stats, occupied, include_freiland=False)
for rec in scene.building_records:
    nm = getattr(rec, "name", "")
    if nm.endswith("k3og_east") or nm.endswith("fire_station"):
        print("== REC", nm, "plinth_top=", round(rec.plinth_top_y,2), "eave=", round(rec.eave_y,2), "floors=", rec.floors, "fh=", rec.floor_h)
        for ei in range(4):
            fr = rec.faces[str(ei)]
            p0=fr["p0"]; ux,uz=fr["ux"],fr["uz"]; nx,nz=fr["nx"],fr["nz"]; L=fr["L"]
            if (nm.endswith("k3og_east") and ei==1) or (nm.endswith("fire_station") and ei==0):
                print(f"  ei={ei} L={L:.2f} p0=({p0[0]:.2f},{p0[1]:.2f}) n=({nx:.3f},{nz:.3f}) u=({ux:.3f},{uz:.3f})")
                for i in range(13):
                    u = L*i/12.0
                    wx=p0[0]+ux*u+nx*0.5; wz=p0[1]+uz*u+nz*0.5
                    g=float(sample_ground_y(scene.fsb, wx, wz))
                    # asphalt clearance
                    clr=0.0
                    for d in [k*0.25 for k in range(1,41)]:
                        qx=p0[0]+ux*u+nx*d; qz=p0[1]+uz*u+nz*d
                        if scene.fsb.has_asphalt_pad(qx,qz,pad=0.06,eps=0.0):
                            clr=d; break
                    # occupied overlap check (excluding self)
                    occ_clr = 99.0
                    for bx0,bx1,bz0,bz1 in occupied:
                        if bx0-0.2 <= wx <= bx1+0.2 and bz0-0.2 <= wz <= bz1+0.2:
                            pass
                    print(f"    u={u:5.1f} g={g:.2f} wall_bot_top={rec.plinth_top_y:.2f} asph_clr={clr if clr>0 else '>10'}")
print("OCC near k3og:")
for (bx0,bx1,bz0,bz1) in occupied:
    if bx1>1590 and bx0<1680 and bz1>-5190 and bz0<-5090:
        print(f"  occ x[{bx0:.1f},{bx1:.1f}] z[{bz0:.1f},{bz1:.1f}]")
print("done")
