#!/usr/bin/env python3
"""
Extract exact DriveSim FSB terrain grids, HVBG LoD2 building footprints/heights/orientations,
OSM roads, rails, stops, signs, addresses, Esri satellite tiles & Wikimedia architectural photos
for Wave 40 -- East Kassel, Tram 4 & Soehre Ring Infill:
  1. Kassel-Bettenhausen Leipziger Platz & Ev. Marienkirche (Tram 4 & 8)
  2. Kaufungen-Niederkaufungen Historic Church Core (Ev. Kirche Niederkaufungen & Fachwerk)
  3. Kaufungen-Niederkaufungen Bahnhof (Tram 4 Spine -- surgical non-overlapping split!)
  4. Lohfelden-Vollmarshausen (1839 Bromeis Ev. Kirche Vollmarshausen & Dreiseithoef Fachwerk)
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

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave40_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave40_refs"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave40_preview"
for d in (OUT_DIR, REF_DIR, PREV_DIR):
    os.makedirs(d, exist_ok=True)


def tiles_for_bbox(x0, x1, z0, z1):
    ix0, ix1 = int(math.floor((x0 - 50) / 500.0)) + 400, int(math.floor((x1 + 50) / 500.0)) + 400
    iz0, iz1 = int(math.floor((z0 - 50) / 500.0)) + 400, int(math.floor((z1 + 50) / 500.0)) + 400
    return [(ix, iz) for ix in range(ix0, ix1 + 1) for iz in range(iz0, iz1 + 1)]


def fetch_url(url, out_path, timeout=15):
    if os.path.exists(out_path) and os.path.getsize(out_path) > 5000:
        return True
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "DriveSimKasselArchScout/2.1 (https://openstreetmap.org)"})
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
    def w2ll(wx, wz):
        lon = 9.46912 + (wx - 4716.07) / 69650.0
        lat = 51.28463 + (-wz - 3582.10) / 111250.0
        return lon, lat

    sectors = [
        ("sat_bettenhausen.jpg",   (8660,  9180, -6160, -5620)),
        ("sat_nk_kirche.jpg",      (13860, 14240, -4080, -3720)),
        ("sat_nk_bahnhof.jpg",     (14320, 14680, -3720, -3360)),
        ("sat_vollmarshausen.jpg", (11120, 11540, -1320,  -940)),
    ]
    for fname, (x0, x1, z0, z1) in sectors:
        lon0, lat1 = w2ll(x0, z0)
        lon1, lat0 = w2ll(x1, z1)
        bbox = f"{lon0:.5f},{lat0:.5f},{lon1:.5f},{lat1:.5f}"
        url = (
            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export"
            f"?bbox={bbox}&bboxSR=4326&size=1280,1280&imageSR=4326&format=jpg&f=image"
        )
        if fetch_url(url, os.path.join(REF_DIR, fname)):
            print(f"  [SAT] Downloaded {fname} ({os.path.getsize(os.path.join(REF_DIR, fname))//1024} KB)")


def fetch_wikimedia_photos():
    queries = [
        ("ref_marienkirche_bettenhausen.jpg", "Marienkirche Bettenhausen Kassel"),
        ("ref_kirche_niederkaufungen.jpg",    "Evangelische Kirche Niederkaufungen"),
        ("ref_kirche_vollmarshausen.jpg",     "Evangelische Kirche Vollmarshausen"),
        ("ref_niederkaufungen_tram4.jpg",     "Niederkaufungen Bahnhof RegioTram"),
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
            req = urllib.request.Request(api, headers={"User-Agent": "DriveSimKasselArchScout/2.1"})
            res = json.loads(urllib.request.urlopen(req, timeout=12).read().decode("utf-8"))
            pages = sorted(res.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
            for pg in pages:
                title = pg.get("title", "").lower()
                if any(bad in title for bad in ("innen", "orgel", "glocke", "altar", "plan", "map", "wappen", "grab")):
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
        time.sleep(1.1)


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
        best_a, best_d = "", 20.0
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
        "poles": extra["poles"],
        "platforms": extra["platforms"],
        "signs": extra["signs"],
        "addrs": addrs,
    }


def main():
    scene = {}
    scene["bettenhausen"]   = extract_sector("Kassel-Bettenhausen Marienkirche & Leipziger Platz", "bettenhausen",  8660,  9180, -6160, -5620)
    scene["nk_kirche"]      = extract_sector("Kaufungen-Niederkaufungen Kirche",                   "nk_kirche",    13840, 14250, -4080, -3700)
    scene["nk_bahnhof"]     = extract_sector("Kaufungen-Niederkaufungen Tram 4 Bahnhof",           "nk_bahnhof",   14300, 14700, -3730, -3350)
    scene["vollmarshausen"] = extract_sector("Lohfelden-Vollmarshausen 1839 Bromeis Kirche",       "vollmarshausen",11100, 11540, -1330,  -930)

    out_json = os.path.join(OUT_DIR, "wave40_scene_data.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(scene, f)
    print(f"\nSaved {out_json} ({os.path.getsize(out_json)//1024} KB)")

    fetch_esri_satellite()
    fetch_wikimedia_photos()


if __name__ == "__main__":
    main()
