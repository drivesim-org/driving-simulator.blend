#!/usr/bin/env python3
"""
Extract exact DriveSim FSB terrain grids, HVBG LoD2 building footprints/heights/orientations,
OSM roads & Esri satellite orthophotos for Wave 81:
  1. Burgwald-Birkenbringhausen (1460/1934 Ev.-Luth. Wehrkirche & Upper Eder / B 252)
  2. Frankenberg-Geismar (Ev. Martinskirche w/ concrete waffle glass wall & B 253)
  3. Sontra-Ulfen (775 AD St.-Johannes-Kirche w/ red Fachwerk belfry & B 27/B 400)
  4. Soehrewald-Eiterhagen (1745 Romanesque-Baroque Ev. Kirche & L 3228 Soehre)
"""
import os
import sys
import json
import math
import urllib.request

NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
W78_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave78_v300"
for d in (NZ_DIR, W78_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)
import extract_niederzwehren_data as ext
from extract_wave78_data import w2ll, tiles_for_bbox, fetch_url

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave81_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave81_refs"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave81_preview"
for d in (OUT_DIR, REF_DIR, PREV_DIR):
    os.makedirs(d, exist_ok=True)


def fetch_esri_satellite():
    sectors = [
        ("sat_birkenbringhausen.jpg", (-46960, -46520, 25480, 25920)),
        ("sat_geismar.jpg",           (-38020, -37580, 19720, 20160)),
        ("sat_ulfen.jpg",             ( 43000,  43440, 22520, 22960)),
        ("sat_eiterhagen.jpg",        ( 13100,  13540,  6680,  7120)),
    ]
    for fname, (x0, x1, z0, z1) in sectors:
        lon0, lat1 = w2ll(x0, z0)
        lon1, lat0 = w2ll(x1, z1)
        bbox = f"{lon0:.6f},{lat0:.6f},{lon1:.6f},{lat1:.6f}"
        url = (
            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export"
            f"?bbox={bbox}&bboxSR=4326&size=1280,1280&imageSR=4326&format=jpg&f=image"
        )
        out_p = os.path.join(REF_DIR, fname)
        if fetch_url(url, out_p):
            print(f"  [SAT] {fname} ({os.path.getsize(out_p)//1024} KB)")


def extract_sector(title, stem, x0, x1, z0, z1, step=2.0):
    tkeys = tiles_for_bbox(x0, x1, z0, z1)
    samp = ext.TerrainSampler(tkeys)
    print(f"\n=== {title} ({len(samp.tiles)} FSB tiles) ===")
    ext.save_terrain_grid(samp, os.path.join(OUT_DIR, f"grid_{stem}.json"), x0 - 20, x1 + 20, z0 - 20, z1 + 20, step=step)
    bldgs = samp.extract_buildings(x0, x1, z0, z1)
    roads, sigs = ext.extract_roads_in_bbox(x0, x1, z0, z1)
    extra = ext.extract_stops_signs_addrs(x0, x1, z0, z1)
    places = extra.get("places", [])
    print(f"  Extracted {len(bldgs)} bldgs, {len(roads)} roads, {len(places)} places")
    tall = sorted(bldgs, key=lambda b: -(b["eave_h"] + b["ridge_h"]))[:8]
    for b in tall:
        print(f"    B: ({b['cx']:8.1f}, {b['cz']:8.1f}) L={b['len']:5.1f} W={b['wid']:4.1f} eave={b['eave_h']:4.1f} ridge={b['ridge_h']:4.1f} tot={b['eave_h']+b['ridge_h']:4.1f} yaw={math.degrees(b['yaw']):+6.1f}deg")
    return {"buildings": bldgs, "roads": roads, "places": places}


def main():
    print("Downloading Esri satellite tiles for Wave 81...")
    fetch_esri_satellite()

    scene = {}
    scene["birkenbringhausen"] = extract_sector(
        "1. Burgwald-Birkenbringhausen (1460/1934 Ev.-Luth. Wehrkirche & B 252)", "birkenbringhausen",
        -46960.0, -46520.0, 25480.0, 25920.0, step=2.0
    )
    scene["geismar"] = extract_sector(
        "2. Frankenberg-Geismar (Ev. Martinskirche & B 253 Kellerwald)", "geismar",
        -38020.0, -37580.0, 19720.0, 20160.0, step=2.0
    )
    scene["ulfen"] = extract_sector(
        "3. Sontra-Ulfen (St.-Johannes-Kirche & B 27/B 400 Werra-Meissner)", "ulfen",
        43000.0, 43440.0, 22520.0, 22960.0, step=2.0
    )
    scene["eiterhagen"] = extract_sector(
        "4. Soehrewald-Eiterhagen (1745 Ev. Kirche & L 3228 Soehre)", "eiterhagen",
        13100.0, 13540.0, 6680.0, 7120.0, step=2.0
    )

    out_json = os.path.join(OUT_DIR, "wave81_scene_data.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(scene, f, indent=1)
    print(f"\n[DONE] Saved {out_json} ({os.path.getsize(out_json)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
