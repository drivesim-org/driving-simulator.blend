#!/usr/bin/env python3
"""
Extract exact DriveSim FSB terrain grids, HVBG LoD2 building footprints/heights/orientations,
OSM roads & Esri satellite orthophotos for Wave 97:
  1. Bebra-Asmushausen (15th-c. Late-Gothic Ev. Pfarrkirche Asmushausen & B 27 Bebratal)
  2. Philippsthal-Heimboldshausen (Ev. Kirche Heimboldshausen 3-Gable Fachwerk + Slate Tower & B 62)
  3. Knuellwald-Appenfeld (Alte Dorfschule / DGH Appenfeld, Historic Trafoturm & L 3152 Efzetal)
  4. Fuldatal-Wahnhausen (1778/1899 Ev. Kirche Wahnhausen Slate Dachreiter + Neo-Gothic Apse & B 3)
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

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave97_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave97_refs"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave97_preview"
for d in (OUT_DIR, REF_DIR, PREV_DIR):
    os.makedirs(d, exist_ok=True)


def fetch_esri_satellite():
    sectors = [
        ("sat_asmushausen.jpg",     (29320, 29780,  26355,  26815)),
        ("sat_heimboldshausen.jpg", (38905, 39365,  43640,  44100)),
        ("sat_appenfeld.jpg",       ( 5580,  6040,  34420,  34880)),
        ("sat_wahnhausen.jpg",      (11315, 11775, -12765, -12305)),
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

    # Build 2x2 zoomed center composite (sat_zoom4.jpg)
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
    print("Downloading Esri satellite tiles for Wave 97...")
    fetch_esri_satellite()

    scene = {}
    scene["asmushausen"] = extract_sector(
        "1. Bebra-Asmushausen (15th-c. Late-Gothic Ev. Pfarrkirche)", "asmushausen",
        29280.0, 29760.0, 26350.0, 26850.0, step=2.0
    )
    scene["heimboldshausen"] = extract_sector(
        "2. Philippsthal-Heimboldshausen (Ev. Kirche 3-Gable Fachwerk + Tower)", "heimboldshausen",
        38900.0, 39380.0, 43640.0, 44160.0, step=2.0
    )
    scene["appenfeld"] = extract_sector(
        "3. Knuellwald-Appenfeld (Alte Dorfschule / DGH & L 3152 Efzetal)", "appenfeld",
        5580.0, 6060.0, 34420.0, 34900.0, step=2.0
    )
    scene["wahnhausen"] = extract_sector(
        "4. Fuldatal-Wahnhausen (1778/1899 Ev. Kirche & Fulda Valley)", "wahnhausen",
        11240.0, 11760.0, -12740.0, -12280.0, step=2.0
    )

    out_json = os.path.join(OUT_DIR, "wave97_scene_data.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(scene, f, indent=1)
    print(f"\n[DONE] Saved {out_json} ({os.path.getsize(out_json)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
