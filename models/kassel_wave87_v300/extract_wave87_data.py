#!/usr/bin/env python3
"""
Extract exact DriveSim FSB terrain grids, HVBG LoD2 building footprints/heights/orientations,
OSM roads & Esri satellite orthophotos for Wave 87:
  1. Bad Wildungen-Braunau (Ev. Kirche Braunau w/ round tower oculi & Kellerwald)
  2. Calden-Meimbressen (Pale-limestone Ev. Kirche Meimbressen w/ dark stone quoins)
  3. Grossalmerode-Laudenbach (Ev. Kirche Laudenbach 2-tier slate belfry & Hoher Meissner)
  4. Bebra-Solz (Ev. Kirche Solz tall stone tower & Herrenhaus Trott zu Solz!)
"""
import os
import sys
import json
import math

NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
W78_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave78_v300"
for d in (NZ_DIR, W78_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)
import extract_niederzwehren_data as ext
from extract_wave78_data import w2ll, tiles_for_bbox, fetch_url

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave87_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave87_refs"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave87_preview"
for d in (OUT_DIR, REF_DIR, PREV_DIR):
    os.makedirs(d, exist_ok=True)


def fetch_esri_satellite():
    sectors = [
        ("sat_braunau.jpg",     (-19200, -18720,  19020,  19460)),
        ("sat_meimbressen.jpg", ( -3600,  -3140, -17140, -16690)),
        ("sat_laudenbach.jpg",  ( 28600,  29080,   1820,   2260)),
        ("sat_solz.jpg",        ( 33540,  34020,  26950,  27400)),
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
    tall = sorted(bldgs, key=lambda b: -(b["eave_h"] + b["ridge_h"]))[:6]
    for b in tall:
        print(f"    B: ({b['cx']:8.1f}, {b['cz']:8.1f}) L={b['len']:5.1f} W={b['wid']:4.1f} tot={b['eave_h']+b['ridge_h']:4.1f} yaw={math.degrees(b['yaw']):+6.1f}deg")
    return {"buildings": bldgs, "roads": roads, "places": places}


def main():
    print("Downloading Esri satellite tiles for Wave 87...")
    fetch_esri_satellite()

    scene = {}
    scene["braunau"] = extract_sector(
        "1. Bad Wildungen-Braunau (Ev. Kirche Braunau & Kellerwald)", "braunau",
        -19200.0, -18720.0, 19020.0, 19460.0, step=2.0
    )
    scene["meimbressen"] = extract_sector(
        "2. Calden-Meimbressen (Pale-Limestone Ev. Kirche Meimbressen)", "meimbressen",
        -3600.0, -3140.0, -17140.0, -16690.0, step=2.0
    )
    scene["laudenbach"] = extract_sector(
        "3. Grossalmerode-Laudenbach (Ev. Kirche Laudenbach & Hoher Meissner)", "laudenbach",
        28600.0, 29080.0, 1820.0, 2260.0, step=2.0
    )
    scene["solz"] = extract_sector(
        "4. Bebra-Solz (Ev. Kirche Solz & Herrenhaus Trott zu Solz)", "solz",
        33540.0, 34020.0, 26950.0, 27400.0, step=2.0
    )

    out_json = os.path.join(OUT_DIR, "wave87_scene_data.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(scene, f, indent=1)
    print(f"\n[DONE] Saved {out_json} ({os.path.getsize(out_json)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
