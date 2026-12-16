#!/usr/bin/env python3
"""
Extract exact DriveSim FSB terrain grids, HVBG LoD2 building footprints/heights/orientations,
OSM roads & Esri satellite orthophotos for Wave 85:
  1. Fritzlar-Werkel (Ev. Kirche Werkel & A 49 / Frankfurter Strasse / Fritzlarer Boerde)
  2. Fritzlar-Lohne (1665 Romanesque-Baroque Onion-Dome Wehrkirche Lohne)
  3. Homberg-Wernswig (1753 Johann Friedrich Jussow Ev. Kirche & B 254 / Kanonenbahn)
  4. Ottrau-Weissenborn (1577/1913 K-Streben Fachwerk Ev. Kirche & Knuellgebirge)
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

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave85_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave85_refs"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave85_preview"
for d in (OUT_DIR, REF_DIR, PREV_DIR):
    os.makedirs(d, exist_ok=True)


def fetch_esri_satellite():
    sectors = [
        ("sat_werkel.jpg",      (-6520, -6060, 10580, 11020)),
        ("sat_lohne.jpg",       (-9560, -9110,  7900,  8350)),
        ("sat_wernswig.jpg",    (-2810, -2350, 28410, 28850)),
        ("sat_weissenborn.jpg", ( 2550,  3010, 47620, 48060)),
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
    print("Downloading Esri satellite tiles for Wave 85...")
    fetch_esri_satellite()

    scene = {}
    scene["werkel"] = extract_sector(
        "1. Fritzlar-Werkel (Ev. Kirche Werkel & A 49 / Boerde)", "werkel",
        -6520.0, -6060.0, 10580.0, 11020.0, step=2.0
    )
    scene["lohne"] = extract_sector(
        "2. Fritzlar-Lohne (1665 Onion-Dome Wehrkirche Lohne)", "lohne",
        -9560.0, -9110.0, 7900.0, 8350.0, step=2.0
    )
    scene["wernswig"] = extract_sector(
        "3. Homberg-Wernswig (1753 Jussow Ev. Kirche & B 254)", "wernswig",
        -2810.0, -2350.0, 28410.0, 28850.0, step=2.0
    )
    scene["weissenborn"] = extract_sector(
        "4. Ottrau-Weissenborn (1577/1913 K-Streben Fachwerkkirche)", "weissenborn",
        2550.0, 3010.0, 47620.0, 48060.0, step=2.0
    )

    out_json = os.path.join(OUT_DIR, "wave85_scene_data.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(scene, f, indent=1)
    print(f"\n[DONE] Saved {out_json} ({os.path.getsize(out_json)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
