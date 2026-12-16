#!/usr/bin/env python3
"""
Extract exact DriveSim FSB terrain grids, HVBG LoD2 building footprints/heights/orientations,
OSM roads, rails & Esri satellite orthophotos for GRAND MILESTONE Wave 107 (500-Landmark Wave!):
  1. Homberg (Efze)-Allmuthshausen (12th-c. Romanesque + 1781 Fachwerk Ev. Kirche Allmuthshausen!)
  2. Schenklengsfeld-Malkomes (1734 Crimson-Red 3D Fachwerkkapelle Malkomes w/ Red Louver Turret!)
  3. Bebra-Blankenheim (1229 Augustinian Nunnery Kloster Blankenheim Cruciform Basilica + Klosterhaus!)
  4. Gilserberg-Lischeid (1855 Rundbogenstil 26.7m Dorfkirche Lischeid w/ Cross-Niche Gable & Bronze Portal!)
"""
import os
import sys
import json
from PIL import Image

NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
W78_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave78_v300"
for d in (NZ_DIR, W78_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)
import extract_niederzwehren_data as ext
from extract_wave78_data import w2ll, tiles_for_bbox, fetch_url

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave107_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave107_refs"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave107_preview"
for d in (OUT_DIR, REF_DIR, PREV_DIR):
    os.makedirs(d, exist_ok=True)


def fetch_esri_satellite():
    sectors = [
        ("sat_allmuthshausen.jpg", (  2230,   2690,  30360,  30820)),
        ("sat_malkomes.jpg",       ( 29440,  29900,  43975,  44435)),
        ("sat_blankenheim.jpg",    ( 26070,  26530,  34730,  35190)),
        ("sat_lischeid.jpg",       (-26690, -26230,  36795,  37255)),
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
            crop = im.crop((w // 2 - 140, h // 2 - 140, w // 2 + 140, h // 2 + 140)).resize((512, 512), Image.LANCZOS)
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
    print("Downloading Esri satellite tiles for Wave 107...")
    fetch_esri_satellite()

    scene = {}
    scene["allmuthshausen"] = extract_sector(
        "1. Homberg (Efze)-Allmuthshausen (12th-c. Ev. Kirche)", "allmuthshausen",
        2220.0, 2700.0, 30350.0, 30830.0, step=2.0
    )
    scene["malkomes"] = extract_sector(
        "2. Schenklengsfeld-Malkomes (1734 Fachwerkkapelle)", "malkomes",
        29430.0, 29910.0, 43965.0, 44445.0, step=2.0
    )
    scene["blankenheim"] = extract_sector(
        "3. Bebra-Blankenheim (1229 Kloster Blankenheim)", "blankenheim",
        26060.0, 26540.0, 34720.0, 35200.0, step=2.0
    )
    scene["lischeid"] = extract_sector(
        "4. Gilserberg-Lischeid (1855 Dorfkirche Lischeid)", "lischeid",
        -26700.0, -26220.0, 36785.0, 37265.0, step=2.0
    )

    out_json = os.path.join(OUT_DIR, "wave107_scene_data.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(scene, f, indent=1)
    print(f"\n[DONE] Saved {out_json} ({os.path.getsize(out_json)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
