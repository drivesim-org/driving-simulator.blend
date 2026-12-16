#!/usr/bin/env python3
"""
Extract exact DriveSim FSB terrain grids, HVBG LoD2 building footprints/heights/orientations,
OSM roads, addresses, Esri satellite orthophotos & Wikimedia architectural reference photos
for Wave 46 -- Legendary North Hesse Fairytale Castles & 754 m Hoher Meissner Summit:
  1. 1215 Krukenburg Castle Ruin (surgical peak split, radius 3000m)
  2. Helmarshausen Historic Altstadt (Diemel valley below Krukenburg, radius 1400m)
  3. 1415 Burg Ludwigstein (Werra Valley / B 27 hilltop castle, radius 3000m)
  4. 1369 Schloss Berlepsch (Neo-Gothic hilltop fairy-tale castle, radius 3000m)
  5. 754 m Hoher Meissner Summit & Sender Hoher Meissner Broadcast Masts (radius 4500m)
"""
import os
import sys
import json
import math
import time
import urllib.request
import urllib.parse

NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
if NZ_DIR not in sys.path:
    sys.path.insert(0, NZ_DIR)
import extract_niederzwehren_data as ext

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave46_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave46_refs"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave46_preview"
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
        req = urllib.request.Request(url, headers={"User-Agent": "DriveSimKasselArchScout/2.3 (https://openstreetmap.org)"})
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
        ("sat_krukenburg.jpg",    ( 3660,  3890, -42360, -42140)),
        ("sat_helmarshausen.jpg", ( 3520,  3880, -42140, -41820)),
        ("sat_ludwigstein.jpg",   (35240, 35500,  -8140,  -7880)),
        ("sat_berlepsch.jpg",     (29790, 30030, -16310, -16090)),
        ("sat_meissner.jpg",      (30950, 31450,   4600,   5150)),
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


def fetch_wikimedia_photos():
    queries = [
        ("ref_krukenburg.jpg",    "Krukenburg Helmarshausen"),
        ("ref_helmarshausen.jpg", "Helmarshausen Evangelische Kirche"),
        ("ref_ludwigstein.jpg",   "Burg Ludwigstein"),
        ("ref_berlepsch.jpg",     "Schloss Berlepsch"),
        ("ref_meissner.jpg",      "Sender Hoher Meißner"),
    ]
    for fname, q in queries:
        out_p = os.path.join(REF_DIR, fname)
        if os.path.exists(out_p) and os.path.getsize(out_p) > 5000:
            continue
        api = (
            "https://commons.wikimedia.org/w/api.php?action=query&generator=search"
            "&gsrnamespace=6&gsrlimit=8&prop=imageinfo&iiprop=url|mime|size&iiurlwidth=1280"
            "&format=json&gsrsearch=" + urllib.parse.quote(q)
        )
        try:
            req = urllib.request.Request(api, headers={"User-Agent": "DriveSimKasselArchScout/2.3"})
            res = json.loads(urllib.request.urlopen(req, timeout=12).read().decode("utf-8"))
            pages = sorted(res.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
            for pg in pages:
                title = pg.get("title", "").lower()
                if any(bad in title for bad in ("innen", "orgel", "glocke", "altar", "plan", "map", "wappen", "grab", "tafel", "grundriss", "karte")):
                    continue
                ii = pg.get("imageinfo", [{}])[0]
                if "jpeg" not in ii.get("mime", "").lower() or ii.get("width", 0) < 500:
                    continue
                u = ii.get("thumburl") or ii.get("url")
                if u and fetch_url(u, out_p):
                    print(f"  [REF] Downloaded {fname} ({pg.get('title','')}, {os.path.getsize(out_p)//1024} KB)")
                    break
        except Exception as e:
            print(f"  [WARN] Wikimedia API error for {fname}: {e}")
        time.sleep(1.0)


def extract_sector(title, stem, x0, x1, z0, z1):
    tkeys = tiles_for_bbox(x0, x1, z0, z1)
    samp = ext.TerrainSampler(tkeys)
    print(f"\n=== {title} ({len(samp.tiles)} FSB tiles) ===")
    ext.save_terrain_grid(samp, os.path.join(OUT_DIR, f"grid_{stem}.json"), x0 - 20, x1 + 20, z0 - 20, z1 + 20, step=2.0)
    bldgs = samp.extract_buildings(x0, x1, z0, z1)
    roads, sigs = ext.extract_roads_in_bbox(x0, x1, z0, z1)
    rails = ext.extract_rails_in_bbox(x0, x1, z0, z1)
    extra = ext.extract_stops_signs_addrs(x0, x1, z0, z1)
    extra["signs"].extend(samp.extract_tile_signs(x0, x1, z0, z1))
    addrs = extra.get("addrs", [])
    for b in bldgs:
        best_a, best_d = "", 24.0
        for a in addrs:
            d = math.hypot(b["cx"] - a["x"], b["cz"] - a["z"])
            if d < best_d:
                best_d = d
                best_a = f"{a.get('s','')} {a.get('h','')}".strip()
        b["addr"] = best_a
    print(f"  Extracted {len(bldgs)} bldgs, {len(roads)} roads, {len(rails)} rails, {len(extra['places'])} places")
    return {
        "buildings": bldgs,
        "roads": roads,
        "rails": rails,
        "signals": sigs,
        "places": extra["places"],
        "addrs": addrs,
    }


def main():
    scene = {}
    scene["krukenburg"]    = extract_sector("1215 Krukenburg Castle Peak",    "krukenburg",     3660,  3890, -42360, -42140)
    scene["helmarshausen"] = extract_sector("Helmarshausen Historic Village", "helmarshausen",  3520,  3880, -42140, -41820)
    scene["ludwigstein"]   = extract_sector("1415 Burg Ludwigstein Peak",     "ludwigstein",   35240, 35500,  -8140,  -7880)
    scene["berlepsch"]     = extract_sector("1369 Schloss Berlepsch Peak",    "berlepsch",     29790, 30030, -16310, -16090)
    scene["meissner"]      = extract_sector("754m Hoher Meissner Summit",     "meissner",      30950, 31450,   4600,   5150)

    out_json = os.path.join(OUT_DIR, "wave46_scene_data.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(scene, f)
    print(f"\nSaved {out_json} ({os.path.getsize(out_json)//1024} KB)")

    fetch_esri_satellite()
    fetch_wikimedia_photos()


if __name__ == "__main__":
    main()
