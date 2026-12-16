#!/usr/bin/env python3
"""
Extract exact DriveSim FSB terrain grids, HVBG LoD2 building footprints/heights/orientations,
OSM roads & Esri satellite orthophotos for JUBILEE WAVE 100:
  1. Bebra-Iba (1239 Jakobuskirche Iba w/ Full Timbered Upper Fachwerk Story & Slate Belfry!)
  2. Rotenburg-Schwarzenhasel (DUAL HERO: 1858 Ev. Kirche Schwarzenhasel + 3-Story Moated Wasserburg!)
  3. Naumburg-Altendorf (Classical 5-Lunette Sandstone Ev. Kirche + Medieval Welsche-Haube Tower!)
  4. Frankenberg-Schreufa (1690 Crimson-Timbered 3/8-Apse Fachwerkkirche + 1919 Cast-Iron Bells!)
"""
import os
import sys
import json
import math
from PIL import Image

NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
W78_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave78_v300"
for d in (NZ_DIR, W78_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)
import extract_niederzwehren_data as ext
from extract_wave78_data import w2ll, tiles_for_bbox, fetch_url

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave100_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave100_refs"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave100_preview"
for d in (OUT_DIR, REF_DIR, PREV_DIR):
    os.makedirs(d, exist_ok=True)


def fetch_esri_satellite():
    sectors = [
        ("sat_iba.jpg",            ( 33050,  33510, 29880, 30340)),
        ("sat_schwarzenhasel.jpg", ( 25740,  26200, 25315, 25775)),
        ("sat_altendorf.jpg",      (-13950, -13490,  3890,  4350)),
        ("sat_schreufa.jpg",       (-42205, -41745, 18080, 18540)),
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

    grid = Image.new("RGB", (1024, 1024))
    for idx, (fname, _) in enumerate(sectors):
        p = os.path.join(REF_DIR, fname)
        if os.path.exists(p):
            im = Image.open(p)
            w, h = im.size
            crop = im.crop((w // 2 - 128, h // 2 - 128, w // 2 + 128, h // 2 + 128)).resize((512, 512), Image.LANCZOS)
            grid.paste(crop, ((idx % 2) * 512, (idx // 2) * 512))
    grid.save(os.path.join(REF_DIR, "sat_zoom4.jpg"), quality=92)
    print("  [SAT] Saved sat_zoom4.jpg")


def extract_sector(title, stem, x0, x1, z0, z1, step=2.0):
    tkeys = [tk for tk in tiles_for_bbox(x0, x1, z0, z1)
             if os.path.exists(f"/home/user/.cache/drivesim-map/tiles/{tk[0]}_{tk[1]}.fsb")]
    samp = ext.TerrainSampler(tkeys)
    print(f"\n=== {title} ({len(samp.tiles)} FSB tiles) ===")
    ext.save_terrain_grid(samp, os.path.join(OUT_DIR, f"grid_{stem}.json"), x0 - 20, x1 + 20, z0 - 20, z1 + 20, step=step)
    bldgs = samp.extract_buildings(x0, x1, z0, z1)
    roads, sigs = ext.extract_roads_in_bbox(x0, x1, z0, z1)
    extra = ext.extract_stops_signs_addrs(x0, x1, z0, z1)
    places = extra.get("places", [])
    print(f"  Extracted {len(bldgs)} bldgs, {len(roads)} roads, {len(places)} places")
    return {"buildings": bldgs, "roads": roads, "places": places}


def main():
    print("Downloading Esri satellite tiles for Jubilee Wave 100...")
    fetch_esri_satellite()

    scene = {}
    scene["iba"] = extract_sector(
        "1. Bebra-Iba (1239 Jakobuskirche Iba & Kupferschiefer Valley)", "iba",
        33040.0, 33520.0, 29870.0, 30350.0, step=2.0
    )
    scene["schwarzenhasel"] = extract_sector(
        "2. Rotenburg-Schwarzenhasel (1858 Ev. Kirche + Moated Wasserburg)", "schwarzenhasel",
        25760.0, 26240.0, 25180.0, 25760.0, step=2.0
    )
    scene["altendorf"] = extract_sector(
        "3. Naumburg-Altendorf (Classical 5-Lunette Kirche & Elbetal)", "altendorf",
        -13960.0, -13480.0, 3880.0, 4360.0, step=2.0
    )
    scene["schreufa"] = extract_sector(
        "4. Frankenberg-Schreufa (1690 Crimson Fachwerkkirche & Eder/Nuhne)", "schreufa",
        -42220.0, -41760.0, 18120.0, 18600.0, step=2.0
    )

    out_json = os.path.join(OUT_DIR, "wave100_scene_data.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(scene, f, indent=1)
    print(f"\n[DONE] Saved {out_json} ({os.path.getsize(out_json)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
