#!/usr/bin/env python3
"""
Extract exact DriveSim FSB terrain grids, HVBG LoD2 building footprints/heights/orientations,
OSM roads & Esri satellite orthophotos for Wave 90:
  1. Waldkappel-Bischhausen (Ev. Kirche Bischhausen & B 7 Wehretal)
  2. Bad Wildungen-Hundsdorf (Ev. Kirche Hundsdorf & B 253 Kellerwald)
  3. Knuellwald-Berndshausen (Ev. Kirche Berndshausen & A 7 Knuell)
  4. Knuellwald-Rengshausen (Ev. Kirche Rengshausen & A 7 / Beisetal)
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

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave90_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave90_refs"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave90_preview"
for d in (OUT_DIR, REF_DIR, PREV_DIR):
    os.makedirs(d, exist_ok=True)


def fetch_esri_satellite():
    sectors = [
        ("sat_bischhausen.jpg",  ( 37080,  37550, 12140, 12590)),
        ("sat_hundsdorf.jpg",    (-25440, -24980, 18980, 19420)),
        ("sat_berndshausen.jpg", (  5460,   5920, 23030, 23470)),
        ("sat_rengshausen.jpg",  (  9420,   9880, 27080, 27520)),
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
    print("Downloading Esri satellite tiles for Wave 90...")
    fetch_esri_satellite()

    scene = {}
    scene["bischhausen"] = extract_sector(
        "1. Waldkappel-Bischhausen (Ev. Kirche Bischhausen & B 7)", "bischhausen",
        37080.0, 37550.0, 12140.0, 12590.0, step=2.0
    )
    scene["hundsdorf"] = extract_sector(
        "2. Bad Wildungen-Hundsdorf (Ev. Kirche Hundsdorf & B 253)", "hundsdorf",
        -25440.0, -24980.0, 18980.0, 19420.0, step=2.0
    )
    scene["berndshausen"] = extract_sector(
        "3. Knuellwald-Berndshausen (Ev. Kirche Berndshausen & A 7)", "berndshausen",
        5460.0, 5920.0, 23030.0, 23470.0, step=2.0
    )
    scene["rengshausen"] = extract_sector(
        "4. Knuellwald-Rengshausen (Ev. Kirche Rengshausen & Beisetal)", "rengshausen",
        9420.0, 9880.0, 27080.0, 27520.0, step=2.0
    )

    out_json = os.path.join(OUT_DIR, "wave90_scene_data.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(scene, f, indent=1)
    print(f"\n[DONE] Saved {out_json} ({os.path.getsize(out_json)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
