#!/usr/bin/env python3
"""
Extract exact DriveSim FSB terrain grids, HVBG LoD2 building footprints/heights/orientations,
OSM roads, KVG tram tracks, stops, signs, addresses, Esri satellite tiles & Wikimedia
architectural reference photos for Wave 10:
  1. DEZ Einkaufszentrum Kassel (Frankfurter Strasse 225 + DEZ Parkhaus + KVG Tram 5/6/7)
  2. Schloss Schoenfeld & Botanischer Garten (Bosestrasse 15 + Park Schoenfeld / Frankfurter Str.)
  3. Platz der Deutschen Einheit (Grosser Kreisel) & Historic Salzmann-Fabrik (Sandershaeuser Str. 34)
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

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_dez_schoenfeld_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_dez_schoenfeld_refs"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_dez_schoenfeld_preview"
for d in (OUT_DIR, REF_DIR, PREV_DIR):
    os.makedirs(d, exist_ok=True)


def fetch_url(url, out_path, timeout=15):
    if os.path.exists(out_path) and os.path.getsize(out_path) > 5000:
        return True
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "DriveSimKasselArchScout/1.1 (https://openstreetmap.org)"},
        )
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
    # World -> approx WGS84 (anchor: 4716,-3582 = 51.28463, 9.46912; dx/dlon ~ 69650 m/deg, -dz/dlat ~ 111250 m/deg)
    def w2ll(wx, wz):
        lon = 9.46912 + (wx - 4716.07) / 69650.0
        lat = 51.28463 + (-wz - 3582.10) / 111250.0
        return lon, lat

    sectors = [
        ("sat_dez_kassel.jpg",            (4840, 5260, -4320, -3980)),
        ("sat_schloss_schoenfeld.jpg",    (4760, 5480, -5240, -4740)),
        ("sat_platz_einheit_salzmann.jpg",(7660, 8640, -6680, -6340)),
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
        ("ref_dez_kassel.jpg",             "DEZ Einkaufszentrum Kassel"),
        ("ref_schloss_schoenfeld.jpg",     "Schloss Schoenfeld Kassel"),
        ("ref_botanischer_garten.jpg",     "Botanischer Garten Kassel"),
        ("ref_platz_deutschen_einheit.jpg","Platz der Deutschen Einheit Kassel"),
        ("ref_salzmannfabrik_kassel.jpg",  "Salzmannfabrik Kassel"),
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
            req = urllib.request.Request(api, headers={"User-Agent": "DriveSimKasselArchScout/1.1"})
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
        time.sleep(1.2)


def extract_sector(title, stem, x0, x1, z0, z1, tile_keys, bp_name):
    samp = ext.TerrainSampler(tile_keys)
    print(f"\n=== {title} ({len(samp.tiles)} FSB tiles) ===")
    ext.save_terrain_grid(samp, os.path.join(OUT_DIR, f"grid_{stem}.json"), x0 - 20, x1 + 20, z0 - 20, z1 + 20, step=2.0)
    bldgs = samp.extract_buildings(x0, x1, z0, z1)
    roads, sigs = ext.extract_roads_in_bbox(x0, x1, z0, z1)
    rails = ext.extract_rails_in_bbox(x0, x1, z0, z1)
    extra = ext.extract_stops_signs_addrs(x0, x1, z0, z1)
    extra["signs"].extend(samp.extract_tile_signs(x0, x1, z0, z1))
    for b in bldgs:
        best_a, best_d = None, 26.0
        for a in extra["addrs"]:
            d = math.hypot(a["x"] - b["cx"], a["z"] - b["cz"])
            if d < best_d:
                best_d = d; best_a = a
        if best_a:
            b["addr"] = f"{best_a['s']} {best_a['h']}"
    print(f"  Extracted {len(bldgs)} LoD2 buildings, {len(roads)} roads, {len(rails)} rails, {len(extra['places'])} stops")
    for i, b in enumerate(sorted(bldgs, key=lambda x: -(x["len"] * x["wid"]))[:22]):
        print(f"  B{i:2d} | {b.get('addr','?'):28s} | ({b['cx']:7.1f},{b['cz']:8.1f}) | "
              f"{b['len']:5.1f}x{b['wid']:5.1f} | yaw={math.degrees(b['yaw']):6.1f} | "
              f"eave={b['eave_h']:4.1f} ridge={b['ridge_h']:4.1f} | ymin={b['ymin']:.1f}")
    ext.draw_blueprint(title, os.path.join(PREV_DIR, bp_name), x0, x1, z0, z1, bldgs, roads, rails, extra, sigs)
    return {"buildings": bldgs, "roads": roads, "rails": rails, "signals": sigs, **extra}


def main():
    s1 = extract_sector(
        "Sector 1: DEZ Einkaufszentrum Kassel & Frankfurter Strasse",
        "dez", 4840.0, 5280.0, -4340.0, -3996.0,
        [(ix, iz) for ix in (409, 410, 411) for iz in (390, 391, 392)],
        "blueprint_dez.png",
    )
    s2 = extract_sector(
        "Sector 2: Schloss Schoenfeld, Botanischer Garten & Park Schoenfeld",
        "schoenfeld", 4760.0, 5510.0, -5240.0, -4740.0,
        [(ix, iz) for ix in (409, 410, 411) for iz in (389, 390, 391)],
        "blueprint_schoenfeld.png",
    )
    s3 = extract_sector(
        "Sector 3: Platz der Deutschen Einheit & Historic Salzmann-Fabrik",
        "salzmann", 7680.0, 8660.0, -6700.0, -6340.0,
        [(ix, iz) for ix in (415, 416, 417) for iz in (386, 387)],
        "blueprint_salzmann.png",
    )

    with open(os.path.join(OUT_DIR, "dez_schoenfeld_scene_data.json"), "w", encoding="utf-8") as f:
        json.dump({"dez": s1, "schoenfeld": s2, "salzmann": s3}, f)

    print("\nFetching Esri World Imagery & Wikimedia Commons architectural refs...")
    fetch_esri_satellite()
    fetch_wikimedia_photos()
    print("[W10] Extraction complete!")


if __name__ == "__main__":
    main()
