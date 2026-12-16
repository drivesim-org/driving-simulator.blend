#!/usr/bin/env python3
"""
Extract exact DriveSim FSB terrain grids, HVBG LoD2 building footprints/heights/orientations,
OSM roads, rails & Esri satellite orthophotos for Wave 104:
  1. Niestetal-Heiligenrode (Ev. Kirche Heiligenrode w/ Timbered Fachwerk Dachreiter + Glockenhaube!)
  2. Voehl-Schmittlotheim (Nationalpark Kellerwald-Edersee Gateway: Ev. Kapelle & Ederbahn Bahnhof!)
  3. Lichtenfels-Neukirchen (1864 Rundbogenstil Ev. Kirche w/ 31.4m Octagonal Spire & Oculus Medallions!)
  4. Hessisch Lichtenau-Reichenbach (1207 Teutonic Knights Romanesque 3-Aisle Klosterkirche Basilica!)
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

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave104_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave104_refs"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave104_preview"
for d in (OUT_DIR, REF_DIR, PREV_DIR):
    os.makedirs(d, exist_ok=True)


def fetch_esri_satellite():
    sectors = [
        ("sat_heiligenrode.jpg",   ( 12195,  12655,  -6385,  -5925)),
        ("sat_schmittlotheim.jpg", (-35160, -34700,  11130,  11590)),
        ("sat_neukirchen.jpg",     (-47950, -47490,  13540,  14000)),
        ("sat_reichenbach.jpg",    ( 26175,  26635,   9675,  10135)),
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
    rails = ext.extract_rails_in_bbox(x0, x1, z0, z1)
    extra = ext.extract_stops_signs_addrs(x0, x1, z0, z1)
    places = extra.get("places", [])
    print(f"  Extracted {len(bldgs)} bldgs, {len(roads)} roads, {len(rails)} rails, {len(places)} places")
    return {"buildings": bldgs, "roads": roads, "rails": rails, "places": places}


def main():
    print("Downloading Esri satellite tiles for Wave 104...")
    fetch_esri_satellite()

    scene = {}
    scene["heiligenrode"] = extract_sector(
        "1. Niestetal-Heiligenrode (Ev. Kirche & Fachwerk-Dachreiter)", "heiligenrode",
        12180.0, 12680.0, -6390.0, -5910.0, step=2.0
    )
    scene["schmittlotheim"] = extract_sector(
        "2. Voehl-Schmittlotheim (Kellerwald-Edersee Kapelle & Ederbahn)", "schmittlotheim",
        -35160.0, -34660.0, 11120.0, 11600.0, step=2.0
    )
    scene["neukirchen"] = extract_sector(
        "3. Lichtenfels-Neukirchen (1864 Rundbogenstil 31.4m Kirche)", "neukirchen",
        -47960.0, -47480.0, 13530.0, 14010.0, step=2.0
    )
    scene["reichenbach"] = extract_sector(
        "4. Hessisch Lichtenau-Reichenbach (1207 Klosterkirche Basilica)", "reichenbach",
        26160.0, 26640.0, 9660.0, 10140.0, step=2.0
    )

    out_json = os.path.join(OUT_DIR, "wave104_scene_data.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(scene, f, indent=1)
    print(f"\n[DONE] Saved {out_json} ({os.path.getsize(out_json)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
