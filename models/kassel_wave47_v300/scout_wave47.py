#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Phase A Scout for Wave 47 (High-Density Urban Masterpieces):
  1. Bad Wildungen Historic Altstadt & 1403 Ev. Stadtkirche (tile 360_430.fsb = 220 KB)
  2. Kassel-Unterneustadt / Holzmarkt (East Bank of the Fulda, tile 414_386.fsb = 168 KB)
  3. Kassel-Bad Wilhelmshoehe Kurhessen-Therme & Mulang Quarter (tile 403_386.fsb = 157 KB)

Checks ALL existing nearby masks in landmarks.json FIRST, resolves exact Nominatim coordinates,
decodes native 5m .fsb grids + HVBG LoD2 OBBs + roads, and fetches Esri z18 satellite & Wikimedia photos. Zero Cyrillic.
"""

import os
import sys
import json
import math
import urllib.request
import urllib.parse
import numpy as np
from io import BytesIO
from PIL import Image

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300")
from extract_niederzwehren_data import TerrainSampler, decode_section
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/kassel_wave29_v300")
from scout_wave29 import utm32_to_ll, ll_to_utm32_wxz, fit_obb_poly, extract_grid, extract_roads_in_boxes

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave47_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave47_refs"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(REF_DIR, exist_ok=True)


def nom_search(query):
    url = f"https://nominatim.openstreetmap.org/search?format=jsonv2&q={urllib.parse.quote(query)}&limit=1"
    try:
        arr = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "DriveSimArchitect/1.0"}), timeout=8).read().decode())
        if arr:
            la, lo = float(arr[0]["lat"]), float(arr[0]["lon"])
            wx, wz = ll_to_utm32_wxz(la, lo)
            return (la, lo, wx, wz, arr[0]["display_name"])
    except Exception as e:
        print(f"  [WARN] Nominatim '{query}': {e}")
    return None


def fetch_esri_mosaic(lat, lon, zoom, grid_r, out_path):
    n = 2 ** zoom
    lat_rad = math.radians(lat)
    xt = int((lon + 180.0) / 360.0 * n)
    yt = int((1.0 - math.log(math.tan(lat_rad) + 1.0 / math.cos(lat_rad)) / math.pi) / 2.0 * n)
    side = 2 * grid_r + 1
    mosaic = Image.new("RGB", (side * 256, side * 256))
    for dy in range(-grid_r, grid_r + 1):
        for dx in range(-grid_r, grid_r + 1):
            url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{zoom}/{yt + dy}/{xt + dx}"
            req = urllib.request.Request(url, headers={"User-Agent": "DriveSimArchitect/1.0"})
            try:
                with urllib.request.urlopen(req, timeout=12) as resp:
                    mosaic.paste(Image.open(BytesIO(resp.read())).convert("RGB"), ((dx + grid_r) * 256, (dy + grid_r) * 256))
            except Exception as ex:
                print(f"  [WARN] Esri tile failed: {ex}")
    mosaic.save(out_path)
    print(f"[SAT] Saved {out_path}")


def fetch_wiki(query, prefix, max_n=2):
    api = ("https://commons.wikimedia.org/w/api.php?action=query&generator=search"
           f"&gsrsearch={urllib.parse.quote(query)}&gsrnamespace=6&gsrlimit=8"
           "&prop=imageinfo&iiprop=url|mime&iiurlwidth=1280&format=json")
    try:
        j = json.loads(urllib.request.urlopen(urllib.request.Request(api, headers={"User-Agent": "DriveSimArchitect/1.0"}), timeout=15).read().decode("utf-8"))
        saved = 0
        for p in j.get("query", {}).get("pages", {}).values():
            if saved >= max_n:
                break
            ii = (p.get("imageinfo") or [{}])[0]
            url = ii.get("thumburl") or ii.get("url")
            if not url or "jpeg" not in ii.get("mime", ""):
                continue
            out = os.path.join(REF_DIR, f"{prefix}_{saved + 1}.jpg")
            open(out, "wb").write(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "DriveSimArchitect/1.0"}), timeout=15).read())
            saved += 1
            print(f"[WIKI] Saved {out} <- {p.get('title','')}")
    except Exception as ex:
        print(f"  [WARN] Wiki ({query}): {ex}")


def main():
    print("=== EXACT NOMINATIM HERO RESOLUTION ===")
    queries = [
        ("bw_kirche",     "Stadtkirche Bad Wildungen"),
        ("bw_brunnen",    "Brunnenstraße Bad Wildungen"),
        ("bw_rathaus",    "Am Markt Bad Wildungen"),
        ("un_kirchplatz", "Unterneustädter Kirchplatz Kassel"),
        ("un_holzmarkt",  "Holzmarkt Kassel"),
        ("un_leipziger",  "Leipziger Straße 10 Kassel"),
        ("kt_therme",     "Kurhessen-Therme Kassel"),
        ("kt_mulang",     "Mulangstraße Kassel"),
        ("kt_allee",      "Wilhelmshöher Allee 361 Kassel"),
    ]
    res = {}
    for k, q in queries:
        r = nom_search(q)
        res[k] = r
        if r:
            print(f"  {k:15s}: ({r[2]:8.1f}, {r[3]:8.1f}) lat={r[0]:.5f} lon={r[1]:.5f} | {r[4][:82]}")
        else:
            print(f"  {k:15s}: NOT FOUND")

    def pick_center(keys, fallback_ll):
        for k in keys:
            if res.get(k):
                return res[k][0], res[k][1], res[k][2], res[k][3]
        wx, wz = ll_to_utm32_wxz(*fallback_ll)
        return fallback_ll[0], fallback_ll[1], wx, wz

    la_bw, lo_bw, wx_bw, wz_bw = pick_center(["bw_kirche", "bw_brunnen"], (51.1167, 9.1200))
    la_un, lo_un, wx_un, wz_un = pick_center(["un_kirchplatz", "un_holzmarkt"], (51.3145, 9.5060))
    la_kt, lo_kt, wx_kt, wz_kt = pick_center(["kt_therme", "kt_allee"], (51.3140, 9.4230))

    zones = {
        "bad_wildungen":  (round(wx_bw - 450, -1), round(wx_bw + 450, -1), round(wz_bw - 450, -1), round(wz_bw + 450, -1)),
        "unterneustadt":  (round(wx_un - 500, -1), round(wx_un + 500, -1), round(wz_un - 500, -1), round(wz_un + 500, -1)),
        "kurhessen_therme":(round(wx_kt - 500, -1), round(wx_kt + 500, -1), round(wz_kt - 500, -1), round(wz_kt + 500, -1)),
    }

    # CRITICAL: Dump ALL existing landmark masks within 1.8 km of each zone so we pick 100% 0%-overlap boxes!
    lm = json.load(open("/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"))["buildings"]
    print("\n=== ALL NEARBY EXISTING LANDMARK MASKS (< 1.8 km) ===")
    for k, (x0, x1, z0, z1) in zones.items():
        cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        near = []
        for b in lm:
            ms = ([b["mask"]] if isinstance(b.get("mask"), dict) else []) + [m for m in b.get("masks", []) if isinstance(m, dict)]
            for m in ms:
                mx, mz = 0.5 * (m["minX"] + m["maxX"]), 0.5 * (m["minZ"] + m["maxZ"])
                d = math.hypot(mx - cx, mz - cz)
                if d < 1800.0:
                    near.append((round(d, 0), b.get("id", b.get("glb")), m["minX"], m["maxX"], m["minZ"], m["maxZ"]))
        near.sort()
        print(f"  {k:18s} center=({cx:.0f},{cz:.0f}) | near={len(near)}")
        for item in near[:16]:
            print(f"    d={item[0]:5.0f}m {item[1]:44s} X=[{item[2]:8.1f}..{item[3]:8.1f}] Z=[{item[4]:8.1f}..{item[5]:8.1f}]")

    tile_keys = set()
    for (x0, x1, z0, z1) in zones.values():
        ix0, ix1 = int(math.floor(x0 / 500.0)) + 400, int(math.floor(x1 / 500.0)) + 400
        iz0, iz1 = int(math.floor(z0 / 500.0)) + 400, int(math.floor(z1 / 500.0)) + 400
        for ix in range(ix0 - 1, ix1 + 2):
            for iz in range(iz0 - 1, iz1 + 2):
                tile_keys.add((ix, iz))
    ts = TerrainSampler(sorted(tile_keys))
    print(f"\nLoaded {len(ts.tiles)} .fsb tiles for Wave 47.")

    grids = {k: extract_grid(ts, *bb, step=5.0) for k, bb in zones.items()}
    with open(os.path.join(OUT_DIR, "wave47_terrain_grids.json"), "w") as f:
        json.dump(grids, f)
    for k, g in grids.items():
        flat = [v for row in g["heights"] for v in row]
        print(f"[TERRAIN] {k:18s}: minY={min(flat):.1f}m, maxY={max(flat):.1f}m, delta={max(flat)-min(flat):.1f}m")

    obbs = {k: [] for k in zones}
    for (ix, iz), t in ts.tiles.items():
        hdr, payload, secs = t["hdr"], t["payload"], t["secs"]
        if "collQ" not in secs or "collCnt" not in secs:
            continue
        cq = decode_section(payload, secs["collQ"]).reshape((-1, 2)).astype(np.float64)
        cc = decode_section(payload, secs["collCnt"]).astype(np.int64)
        cx_t, cz_t = float(hdr["cx"]), float(hdr["cz"])
        y_base = float(hdr.get("yBase", 0.0))
        bpos = None
        if "bldg_pos" in secs:
            bp = decode_section(payload, secs["bldg_pos"]).reshape((-1, 3)).astype(np.float64)
            bpos = np.empty_like(bp)
            bpos[:, 0] = cx_t + bp[:, 0] * 0.02
            bpos[:, 1] = y_base + bp[:, 1] * 0.01
            bpos[:, 2] = cz_t + bp[:, 2] * 0.02
        off = 0
        for cnt in cc:
            cnt = int(cnt)
            if cnt < 3 or off + cnt > len(cq):
                off += cnt
                continue
            poly = cq[off:off + cnt]
            off += cnt
            pts = np.empty((cnt, 2), dtype=np.float64)
            pts[:, 0] = cx_t + poly[:, 0] * 0.02
            pts[:, 1] = cz_t + poly[:, 1] * 0.02
            px0, px1 = float(pts[:, 0].min()), float(pts[:, 0].max())
            pz0, pz1 = float(pts[:, 1].min()), float(pts[:, 1].max())
            pcx, pcz = 0.5 * (px0 + px1), 0.5 * (pz0 + pz1)
            matched = [k for k, (x0, x1, z0, z1) in zones.items() if x0 <= pcx <= x1 and z0 <= pcz <= z1]
            if not matched:
                continue
            res_o = fit_obb_poly(pts)
            if not res_o or res_o[0] < 18.0:
                continue
            area, ocx, ocz, lu, lv, deg = res_o
            g_y = ts.height_at(ocx, ocz)
            h_med, h_max = 7.5, 10.5
            if bpos is not None:
                m_in = (bpos[:, 0] >= px0 - 0.5) & (bpos[:, 0] <= px1 + 0.5) & (bpos[:, 2] >= pz0 - 0.5) & (bpos[:, 2] <= pz1 + 0.5)
                ys = bpos[m_in, 1] - g_y
                ys = ys[ys > 1.5]
                if len(ys) > 0:
                    h_max = float(np.percentile(ys, 98))
                    h_med = float(np.percentile(ys, 65))
            rec = {
                "cx": round(ocx, 2), "cz": round(ocz, 2),
                "lu": round(lu, 2), "lv": round(lv, 2), "deg": round(deg, 2),
                "area": round(area, 1), "y_gnd": round(g_y, 2),
                "h_med": round(h_med, 2), "h_max": round(h_max, 2),
            }
            for k in matched:
                obbs[k].append(rec)

    with open(os.path.join(OUT_DIR, "wave47_obbs.json"), "w") as f:
        json.dump(obbs, f)
    for k, lst in obbs.items():
        tall = sorted(lst, key=lambda o: o["h_max"], reverse=True)[:10]
        big = sorted(lst, key=lambda o: o["area"], reverse=True)[:6]
        print(f"\n[OBBS] {k:18s}: {len(lst)} total")
        print("  TALLEST:", [(o["cx"], o["cz"], o["lu"], o["lv"], o["deg"], o["y_gnd"], o["h_max"]) for o in tall[:8]])
        print("  LARGEST:", [(o["cx"], o["cz"], o["lu"], o["lv"], o["deg"], o["y_gnd"], o["h_max"]) for o in big[:5]])

    roads = extract_roads_in_boxes(zones)
    with open(os.path.join(OUT_DIR, "wave47_roads_rails.json"), "w") as f:
        json.dump({"roads": roads}, f)
    for k in zones:
        names = sorted({r["name"] for r in roads[k] if r["name"]})
        print(f"[ROADS] {k:18s}: {len(roads[k])} edges | sample={names[:14]}")

    fetch_esri_mosaic(la_bw, lo_bw, 18, 1, os.path.join(REF_DIR, "01_sat_bad_wildungen_z18.png"))
    fetch_esri_mosaic(la_un, lo_un, 18, 1, os.path.join(REF_DIR, "02_sat_unterneustadt_z18.png"))
    fetch_esri_mosaic(la_kt, lo_kt, 18, 1, os.path.join(REF_DIR, "03_sat_kurhessen_therme_z18.png"))

    fetch_wiki("Stadtkirche Bad Wildungen", "04_wiki_bw_stadtkirche", 2)
    fetch_wiki("Bad Wildungen Brunnenstrasse Fachwerk", "04_wiki_bw_altstadt", 2)
    fetch_wiki("Unterneustadt Kassel", "05_wiki_unterneustadt", 2)
    fetch_wiki("Kurhessen-Therme Kassel", "06_wiki_kurhessen_therme", 2)
    print("\n=== WAVE 47 PHASE A SCOUT COMPLETE ===")


if __name__ == "__main__":
    main()
