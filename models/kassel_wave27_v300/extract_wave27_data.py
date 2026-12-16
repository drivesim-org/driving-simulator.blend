#!/usr/bin/env python3
"""
Extract exact DriveSim FSB terrain grids, HVBG LoD2 building footprints/heights/orientations,
OSM roads, DB mainlines, stops, signs, addresses, Esri satellite tiles & Wikimedia architectural
reference photos for Wave 27 -- Southern Fulda Valley & Railway Heritage Axis:
  1. Bad Hersfeld (1038 Stiftsruine, 1120 Katharinenturm, 56m Stadtkirche, 1612 Renaissance Rathaus, Linggplatz)
  2. Rotenburg an der Fulda (16th-c. Landgrafenschloss, 1597 Rathaus, Jakobikirche, Stiftskirche, Fulda Bridge)
  3. Bebra (1869 Inselbahnhof, 1910 Kloenne Railway Water Tower, Lokschuppen, Rathaus, Auferstehungskirche)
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

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave27_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave27_refs"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave27_preview"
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
        req = urllib.request.Request(url, headers={"User-Agent": "DriveSimKasselArchScout/1.7 (https://openstreetmap.org)"})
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
        ("sat_bad_hersfeld.jpg", (21350, 21860, 42470, 42890)),
        ("sat_rotenburg.jpg",    (22920, 23380, 28120, 28640)),
        ("sat_bebra.jpg",        (27440, 28260, 30940, 31560)),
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
        ("ref_hersfeld_stiftsruine.jpg", "Stiftsruine Bad Hersfeld"),
        ("ref_hersfeld_stadtkirche.jpg", "Stadtkirche Bad Hersfeld"),
        ("ref_hersfeld_rathaus.jpg",     "Rathaus Bad Hersfeld"),
        ("ref_rotenburg_schloss.jpg",    "Schloss Rotenburg an der Fulda"),
        ("ref_rotenburg_rathaus.jpg",    "Rathaus Rotenburg an der Fulda"),
        ("ref_bebra_bahnhof.jpg",        "Bahnhof Bebra Inselbahnhof"),
        ("ref_bebra_wasserturm.jpg",     "Wasserturm Bebra"),
    ]
    for fname, q in queries:
        out_p = os.path.join(REF_DIR, fname)
        if os.path.exists(out_p) and os.path.getsize(out_p) > 5000:
            continue
        api = (
            "https://commons.wikimedia.org/w/api.php?action=query&generator=search"
            "&gsrnamespace=6&gsrlimit=6&prop=imageinfo&iiprop=url|mime|size&iiurlwidth=1280"
            "&format=json&gsrsearch=" + urllib.parse.quote(q)
        )
        try:
            req = urllib.request.Request(api, headers={"User-Agent": "DriveSimKasselArchScout/1.7"})
            res = json.loads(urllib.request.urlopen(req, timeout=12).read().decode("utf-8"))
            pages = sorted(res.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
            for pg in pages:
                ii = pg.get("imageinfo", [{}])[0]
                if "jpeg" not in ii.get("mime", "").lower() or ii.get("width", 0) < 500:
                    continue
                u = ii.get("thumburl") or ii.get("url")
                if u and fetch_url(u, out_p):
                    print(f"  [REF] Downloaded {fname} ({os.path.getsize(out_p)//1024} KB)")
                    break
        except Exception as e:
            print(f"  [WARN] Wikimedia API error for {fname}: {e}")
        time.sleep(1.1)


def extract_sector(title, stem, x0, x1, z0, z1, bp_name):
    tkeys = tiles_for_bbox(x0, x1, z0, z1)
    samp = ext.TerrainSampler(tkeys)
    print(f"\n=== {title} ({len(samp.tiles)} FSB tiles) ===")
    ext.save_terrain_grid(samp, os.path.join(OUT_DIR, f"grid_{stem}.json"), x0 - 20, x1 + 20, z0 - 20, z1 + 20, step=2.0)
    bldgs = samp.extract_buildings(x0, x1, z0, z1)
    roads, sigs = ext.extract_roads_in_bbox(x0, x1, z0, z1)
    rails = ext.extract_rails_in_bbox(x0, x1, z0, z1)
    extra = ext.extract_stops_signs_addrs(x0, x1, z0, z1)
    extra["signs"].extend(samp.extract_tile_signs(x0, x1, z0, z1))
    for b in bldgs:
        best_a, best_d = None, 22.0
        for a in extra["addrs"]:
            d = math.hypot(a["x"] - b["cx"], a["z"] - b["cz"])
            if d < best_d:
                best_d, best_a = d, f"{a['s']} {a['h']}".strip()
        if best_a:
            b["addr"] = best_a
    ext.draw_blueprint(title, os.path.join(PREV_DIR, bp_name), x0, x1, z0, z1, bldgs, roads, rails, extra, sigs)
    print(f"  bldgs={len(bldgs)} roads={len(roads)} rails={len(rails)} places={len(extra['places'])}")
    return {"buildings": bldgs, "roads": roads, "rails": rails, "signals": sigs, **extra}


def main():
    fetch_esri_satellite()
    fetch_wikimedia_photos()
    data = {
        "bad_hersfeld": extract_sector("Wave 27A: Bad Hersfeld 1038 Stiftsruine & Altstadt", "bad_hersfeld", 21350, 21860, 42470, 42890, "blueprint_bad_hersfeld.png"),
        "rotenburg":    extract_sector("Wave 27B: Rotenburg a.d. Fulda Schloss & Altstadt", "rotenburg", 22920, 23380, 28120, 28640, "blueprint_rotenburg.png"),
        "bebra":        extract_sector("Wave 27C: Bebra 1869 Inselbahnhof & 1910 Wasserturm", "bebra", 27440, 28260, 30940, 31560, "blueprint_bebra.png"),
    }
    out_json = os.path.join(OUT_DIR, "wave27_scene_data.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))
    print(f"\nSaved {out_json} ({os.path.getsize(out_json)//1024} KB)")


if __name__ == "__main__":
    main()
