#!/usr/bin/env python3
"""
Extract exact DriveSim FSB terrain grids, HVBG LoD2 building footprints/heights/orientations,
FSB struct_pos checks (for clearStruct!), OSM roads, Esri satellite orthophotos & Wikimedia photos
for Wave 61 -- Habichtswald Basalt Summits, Upper Weser & Upper Eder:
  1. Zierenberg-Burghasungen (1074 Kloster Hasungen on 480m Basalt Mesa + Burghasungen village)
  2. Wesertal-Gieselwerder (Ev. Christuskirche + Muehlenplatz/Rathaus Upper Weser core)
  3. Allendorf (Eder) (Ev. Kirche Allendorf + Altstadt Fachwerk + Viessmann Campus)
  4. Habichtswald-Doernberg (Ev. Kirche Doernberg + village + 579m Hoher Doernberg Naturparkzentrum)
"""
import os
import sys
import json
import math
import time
import struct
import urllib.request
import urllib.parse

NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
if NZ_DIR not in sys.path:
    sys.path.insert(0, NZ_DIR)
import extract_niederzwehren_data as ext

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave61_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave61_refs"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave61_preview"
for d in (OUT_DIR, REF_DIR, PREV_DIR):
    os.makedirs(d, exist_ok=True)


def utm32_to_ll(E, N):
    a = 6378137.0
    f = 1 / 298.257223563
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    k0 = 0.9996
    x = E - 500000.0
    M = N / k0
    mu = M / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256))
    phi1 = (mu
            + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu)
            + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu)
            + (151 * e1 ** 3 / 96) * math.sin(6 * mu))
    N1 = a / math.sqrt(1 - e2 * math.sin(phi1) ** 2)
    T1 = math.tan(phi1) ** 2
    C1 = ep2 * math.cos(phi1) ** 2
    R1 = a * (1 - e2) / ((1 - e2 * math.sin(phi1) ** 2) ** 1.5)
    D = x / (N1 * k0)
    lat = phi1 - (N1 * math.tan(phi1) / R1) * (
        D ** 2 / 2
        - (5 + 3 * T1 + 10 * C1 - 4 * C1 ** 2 - 9 * ep2) * D ** 4 / 24
        + (61 + 90 * T1 + 298 * C1 + 45 * T1 ** 2 - 252 * ep2 - 3 * C1 ** 2) * D ** 6 / 720
    )
    lon = math.radians(9.0) + (
        D - (1 + 2 * T1 + C1) * D ** 3 / 6
        + (5 - 2 * C1 + 28 * T1 - 3 * C1 ** 2 + 8 * ep2 + 24 * T1 ** 2) * D ** 5 / 120
    ) / math.cos(phi1)
    return math.degrees(lon), math.degrees(lat)


def w2ll(wx, wz):
    return utm32_to_ll(wx + 528000.0, -wz + 5678000.0)


def tiles_for_bbox(x0, x1, z0, z1):
    ix0, ix1 = int(math.floor((x0 - 50) / 500.0)) + 400, int(math.floor((x1 + 50) / 500.0)) + 400
    iz0, iz1 = int(math.floor((z0 - 50) / 500.0)) + 400, int(math.floor((z1 + 50) / 500.0)) + 400
    return [(ix, iz) for ix in range(ix0, ix1 + 1) for iz in range(iz0, iz1 + 1)]


def fetch_url(url, out_path, timeout=15):
    if os.path.exists(out_path) and os.path.getsize(out_path) > 5000:
        return True
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "DriveSimKasselArchScout/2.7 (https://openstreetmap.org)"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
        if len(data) > 2000:
            with open(out_path, "wb") as f:
                f.write(data)
            return True
    except Exception as e:
        print(f"  [WARN] fetch failed {os.path.basename(out_path)}: {e}")
    return False


def fetch_esri_satellite():
    sectors = [
        ("sat_burghasungen.jpg", (-9020, -8480, -8120, -7620)),
        ("sat_gieselwerder.jpg", (9900, 10340, -38820, -38360)),
        ("sat_allendorf_eder.jpg", (-51220, -50140, 24540, 25140)),
        ("sat_doernberg.jpg",    (-4340, -3900, -10120, -9720)),
        ("sat_naturpark.jpg",    (-4280, -3980, -12550, -12250)),
    ]
    for fname, (x0, x1, z0, z1) in sectors:
        lon0, lat1 = w2ll(x0, z0)
        lon1, lat0 = w2ll(x1, z1)
        bbox = f"{lon0:.6f},{lat0:.6f},{lon1:.6f},{lat1:.6f}"
        url = (
            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export"
            f"?bbox={bbox}&bboxSR=4326&size=1280,1280&imageSR=4326&format=jpg&f=image"
        )
        if fetch_url(url, os.path.join(REF_DIR, fname)):
            print(f"  [SAT] Downloaded {fname} ({os.path.getsize(os.path.join(REF_DIR, fname))//1024} KB)")


def fetch_wp_photos():
    wp_pages = [
        ("ref_kloster_hasungen.jpg",     "Kloster_Hasungen"),
        ("ref_burghasungen.jpg",         "Burghasungen"),
        ("ref_gieselwerder.jpg",         "Gieselwerder"),
        ("ref_gieselwerder_kirche.jpg",  "Christuskirche_(Gieselwerder)"),
        ("ref_allendorf_eder.jpg",       "Allendorf_(Eder)"),
        ("ref_allendorf_kirche.jpg",     "Evangelische_Kirche_Allendorf_(Eder)"),
        ("ref_viessmann.jpg",            "Viessmann"),
        ("ref_doernberg_kirche.jpg",     "Evangelische_Kirche_(Dörnberg)"),
        ("ref_doernberg.jpg",            "Dörnberg_(Habichtswald)"),
        ("ref_hoher_doernberg.jpg",      "Hoher_Dörnberg"),
    ]
    for fname, title in wp_pages:
        out_p = os.path.join(REF_DIR, fname)
        if os.path.exists(out_p) and os.path.getsize(out_p) > 5000:
            continue
        url = "https://de.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(title)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "DriveSimKasselArchScout/2.7"})
            res = json.loads(urllib.request.urlopen(req, timeout=12).read().decode("utf-8"))
            img_u = (res.get("originalimage") or res.get("thumbnail") or {}).get("source", "")
            if img_u and not img_u.endswith(".svg") and "Locator" not in img_u and "Location" not in img_u:
                if fetch_url(img_u, out_p):
                    print(f"  [WP-REF] Downloaded {fname} from {title} ({os.path.getsize(out_p)//1024} KB)")
        except Exception as e:
            print(f"  [WARN] WP REST skip {title}: {e}")
        time.sleep(0.35)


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
    tall = sorted(bldgs, key=lambda b: -(b["eave_h"] + b["ridge_h"]))[:16]
    for b in tall:
        print(f"    B: ({b['cx']:8.1f}, {b['cz']:8.1f}) L={b['len']:5.1f} W={b['wid']:4.1f} eave={b['eave_h']:4.1f} ridge={b['ridge_h']:4.1f} tot={b['eave_h']+b['ridge_h']:4.1f} yaw={math.degrees(b['yaw']):+6.1f}deg")
    for pl in places[:6]:
        print(f"    PLACE: {pl}")
    return {"buildings": bldgs, "roads": roads, "places": places}


def main():
    print("Downloading Esri satellite tiles & Wikipedia architectural reference photos...")
    fetch_esri_satellite()
    fetch_wp_photos()

    scene = {}
    scene["burghasungen"] = extract_sector(
        "1. Zierenberg-Burghasungen (1074 Kloster Hasungen + Village)", "burghasungen",
        -9020.0, -8480.0, -8120.0, -7620.0, step=2.0
    )
    scene["gieselwerder"] = extract_sector(
        "2. Wesertal-Gieselwerder (Christuskirche + Upper Weser Core)", "gieselwerder",
        9900.0, 10340.0, -38820.0, -38360.0, step=2.0
    )
    scene["allendorf_eder"] = extract_sector(
        "3. Allendorf (Eder) (Ev. Kirche + Altstadt + Viessmann Campus)", "allendorf_eder",
        -51220.0, -50140.0, 24540.0, 25140.0, step=3.0
    )
    scene["doernberg"] = extract_sector(
        "4a. Habichtswald-Doernberg (Ev. Kirche + Village)", "doernberg",
        -4340.0, -3900.0, -10120.0, -9720.0, step=2.0
    )
    scene["naturpark"] = extract_sector(
        "4b. 579m Hoher Doernberg (Naturparkzentrum Habichtswald)", "naturpark",
        -4280.0, -3980.0, -12550.0, -12250.0, step=2.0
    )

    out_json = os.path.join(OUT_DIR, "wave61_scene_data.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(scene, f)
    print(f"\nSaved {out_json} ({os.path.getsize(out_json)//1024} KB)")


if __name__ == "__main__":
    main()
