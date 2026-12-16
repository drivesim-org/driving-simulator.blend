#!/usr/bin/env python3
"""
Extract exact DriveSim FSB terrain grids, HVBG LoD2 building footprints/heights/orientations,
OSM roads, KVG tram/DB rail tracks, stops, signs, addresses, Esri satellite tiles & Wikimedia
architectural reference photos for Wave 7 -- Kassel Historic Inner Ring:
  1. Rathaus Kassel + Brueder-Grimm-Platz (Hessisches Landesmuseum, Torwache, GRIMMWELT)
  2. Kulturbahnhof (Kassel Hauptbahnhof & Himmelsstuermer) + Treppenstrasse
  3. St. Martinskirche (69m Twin Copper Spires) + Martinsplatz + Markthalle + Bruederkirche
"""
import os
import sys
import json
import math
import urllib.request
import urllib.parse

NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
if NZ_DIR not in sys.path:
    sys.path.insert(0, NZ_DIR)
import extract_niederzwehren_data as ext

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_ring_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_inner_ring_refs"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_inner_ring_preview"
for d in (OUT_DIR, REF_DIR, PREV_DIR):
    os.makedirs(d, exist_ok=True)


def fetch_url(url, out_path, timeout=15):
    if os.path.exists(out_path) and os.path.getsize(out_path) > 5000:
        return True
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "DriveSimKasselArchScout/1.0 (https://openstreetmap.org)"},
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


def fetch_wikimedia_photos():
    queries = [
        ("ref_rathaus_kassel.jpg",       "Kassel Rathaus Obere Koenigsstrasse facade"),
        ("ref_landesmuseum_kassel.jpg",  "Hessisches Landesmuseum Kassel Brueder-Grimm-Platz"),
        ("ref_torwache_kassel.jpg",      "Torwache Kassel Brueder-Grimm-Platz"),
        ("ref_grimmwelt_kassel.jpg",     "Grimmwelt Kassel Weinberg"),
        ("ref_kulturbahnhof_kassel.jpg", "Kassel Hauptbahnhof Kulturbahnhof Himmelsstuermer"),
        ("ref_treppenstrasse_kassel.jpg","Treppenstrasse Kassel"),
        ("ref_martinskirche_kassel.jpg", "Martinskirche Kassel Tuerme"),
        ("ref_markthalle_kassel.jpg",    "Markthalle Kassel Marstall"),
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
            req = urllib.request.Request(api, headers={"User-Agent": "DriveSimKasselArchScout/1.0"})
            res = json.loads(urllib.request.urlopen(req, timeout=12).read().decode("utf-8"))
            pages = list(res.get("query", {}).get("pages", {}).values())
            pages.sort(key=lambda p: p.get("index", 99))
            ok = False
            for pg in pages:
                ii = pg.get("imageinfo", [{}])[0]
                if "jpeg" not in ii.get("mime", "").lower():
                    continue
                if ii.get("width", 0) < 600:
                    continue
                u = ii.get("thumburl") or ii.get("url")
                if u and fetch_url(u, out_p):
                    print(f"  [REF] Downloaded {fname} ({os.path.getsize(out_p)//1024} KB)")
                    ok = True
                    break
            if not ok:
                print(f"  [REF] No suitable JPEG for {fname}")
        except Exception as e:
            print(f"  [WARN] Wikimedia API error for {fname}: {e}")


def fetch_esri_satellite():
    # Esri World Imagery export around Kassel Inner Ring (51.3095..51.3200, 9.4860..9.5060)
    sectors = [
        ("sat_rathaus_grimm.jpg",       "9.4875,51.3090,9.4960,51.3145"),
        ("sat_kulturbahnhof_treppe.jpg","9.4865,51.3142,9.4968,51.3202"),
        ("sat_martinskirche_altm.jpg",  "9.4985,51.3142,9.5065,51.3195"),
    ]
    for fname, bbox in sectors:
        url = (
            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export"
            f"?bbox={bbox}&bboxSR=4326&size=1280,1280&imageSR=4326&format=jpg&f=image"
        )
        if fetch_url(url, os.path.join(REF_DIR, fname)):
            print(f"  [SAT] Downloaded {fname} ({os.path.getsize(os.path.join(REF_DIR, fname))//1024} KB)")


def main():
    # Determine exact FSB tile range covering X=[5900..7320], Z=[-7520..-6280]
    # DriveSim tile size = 256 m; check available tiles via TerrainSampler
    tiles = [(ix, iz) for ix in range(409, 417) for iz in range(383, 390)]
    samp = ext.TerrainSampler(tiles)
    print(f"[RING] Loaded {len(samp.tiles)} FSB tiles")

    # Save 3 compact per-sector 2 m terrain grids (fast loading & zero memory bloat!)
    ext.save_terrain_grid(samp, os.path.join(OUT_DIR, "grid_rathaus_grimm.json"),
                          5980.0, 6500.0, -6780.0, -6280.0, step=2.0)
    ext.save_terrain_grid(samp, os.path.join(OUT_DIR, "grid_kulturbahnhof.json"),
                          5900.0, 6580.0, -7520.0, -6920.0, step=2.0)
    ext.save_terrain_grid(samp, os.path.join(OUT_DIR, "grid_martinskirche.json"),
                          6800.0, 7320.0, -7360.0, -6900.0, step=2.0)

    # Full scene extraction across inner ring (X=[5920..7300], Z=[-7500..-6300])
    d_box = (5920.0, 7300.0, -7500.0, -6300.0)
    bldgs = samp.extract_buildings(*d_box)
    roads, sigs = ext.extract_roads_in_bbox(*d_box)
    rails = ext.extract_rails_in_bbox(*d_box)
    extra = ext.extract_stops_signs_addrs(*d_box)
    extra["signs"].extend(samp.extract_tile_signs(*d_box))

    for b in bldgs:
        best_a = None
        best_d = 24.0
        for a in extra["addrs"]:
            d = math.hypot(a["x"] - b["cx"], a["z"] - b["cz"])
            if d < best_d:
                best_d = d
                best_a = a
        if best_a:
            b["addr"] = f"{best_a['s']} {best_a['h']}"

    print(f"[RING] Extracted {len(bldgs)} LoD2 buildings, {len(roads)} roads, {len(rails)} rail segs, "
          f"{len(sigs)} signals, {len(extra['signs'])} signs, {len(extra['addrs'])} addrs, {len(extra['places'])} stops")

    # Dump key landmarks by sector!
    def dump_sector(title, x0, x1, z0, z1, top_n=28):
        print(f"\n=== {title} [{x0}..{x1}, {z0}..{z1}] ===")
        sub = [b for b in bldgs if x0 <= b["cx"] <= x1 and z0 <= b["cz"] <= z1]
        for i, b in enumerate(sorted(sub, key=lambda x: -(x["len"] * x["wid"]))[:top_n]):
            print(f"  B{i:2d} | {b.get('addr','?'):30s} | ({b['cx']:7.1f},{b['cz']:8.1f}) | "
                  f"{b['len']:5.1f}x{b['wid']:4.1f}m | yaw={math.degrees(b['yaw']):6.1f} | "
                  f"eave={b['eave_h']:4.1f} ridge={b['ridge_h']:4.1f} | ymin={b['ymin']:.1f}")
        # Also print tall towers/churches (ymax - ymin >= 22m)
        tall = [b for b in sub if (b["ymax"] - b["ymin"]) >= 22.0]
        if tall:
            print("  -- TALL LANDMARKS (>=22m) --")
            for b in sorted(tall, key=lambda x: -(x["ymax"] - x["ymin"])):
                print(f"  TALL | {b.get('addr','?'):30s} | ({b['cx']:7.1f},{b['cz']:8.1f}) | "
                      f"{b['len']:5.1f}x{b['wid']:4.1f}m | H={b['ymax']-b['ymin']:5.1f}m (eave={b['eave_h']:4.1f}, ridge={b['ridge_h']:4.1f})")

    dump_sector("SECTOR 1: RATHAUS & BRUEDER-GRIMM-PLATZ & GRIMMWELT", 6020, 6465, -6740, -6320)
    dump_sector("SECTOR 2: KULTURBAHNHOF & TREPPENSTRASSE",            5940, 6545, -7460, -6960)
    dump_sector("SECTOR 3: ST. MARTINSKIRCHE & ALTMARKT",              6810, 7260, -7320, -6940)

    with open(os.path.join(OUT_DIR, "inner_ring_scene_data.json"), "w", encoding="utf-8") as f:
        json.dump({"buildings": bldgs, "roads": roads, "rails": rails, "signals": sigs, **extra}, f)

    # Render annotated blueprints for all 3 sectors
    ext.draw_blueprint("Sector 1: Rathaus Kassel, Brueder-Grimm-Platz, Landesmuseum, Torwache & GRIMMWELT",
                       os.path.join(PREV_DIR, "blueprint_rathaus_grimm.png"),
                       6020.0, 6465.0, -6740.0, -6320.0, bldgs, roads, rails, extra, sigs)
    ext.draw_blueprint("Sector 2: Kulturbahnhof (Kassel Hbf), Himmelsstuermer & Treppenstrasse",
                       os.path.join(PREV_DIR, "blueprint_kulturbahnhof.png"),
                       5940.0, 6545.0, -7460.0, -6960.0, bldgs, roads, rails, extra, sigs)
    ext.draw_blueprint("Sector 3: St. Martinskirche, Martinsplatz, Markthalle, Druselturm & Bruederkirche",
                       os.path.join(PREV_DIR, "blueprint_martinskirche.png"),
                       6810.0, 7260.0, -7320.0, -6940.0, bldgs, roads, rails, extra, sigs)

    print("\nFetching Esri World Imagery & Wikimedia Commons architectural refs...")
    fetch_esri_satellite()
    fetch_wikimedia_photos()
    print("[RING] Extraction complete!")


if __name__ == "__main__":
    main()
