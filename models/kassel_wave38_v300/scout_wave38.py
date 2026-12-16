#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Phase A Scout for Wave 38 (Knuell Gateway, A 7 Fulda Valley & Final NW Kassel Ring):
  1. Neukirchen (Knuell) — 1500 Nikolaikirche Welsche Haube, Marktplatz, Rathaus & Maerchenhaus (tile 391_485, 50.869N, 9.338E)
  2. Malsfeld — Ev. Kirche Malsfeld, Malsfelder Brauerei brick brewhouse & chimney, Bahnhof Malsfeld (tile 419_436, 51.090N, 9.540E)
  3. Kassel Harleshausen-West / Jungfernkopf-Nord — Wolfhager Strasse (B 251) NW urban ring closure (tile 402_381)

Extracts exact 5m .fsb terrain grids, HVBG LoD2 OBBs, roads, NW Kassel existing mask check,
Esri zoom-18 satellite mosaics & Wikimedia Commons photos. Zero Cyrillic.
"""

import os
import sys
import json
import gzip
import math
import glob
import urllib.request
import urllib.parse
import numpy as np
from io import BytesIO
from PIL import Image

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300")
from extract_niederzwehren_data import TerrainSampler, decode_section
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/kassel_wave29_v300")
from scout_wave29 import utm32_to_ll, ll_to_utm32_wxz, fit_obb_poly, extract_grid, extract_roads_in_boxes

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave38_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave38_refs"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(REF_DIR, exist_ok=True)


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
    # 0. Inspect ALL existing NW Kassel landmark masks first so we pick a 100% 0%-overlap box!
    lm = json.load(open("/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"))["buildings"]
    print("=== EXISTING NW KASSEL MASKS (x in [0..5000], z in [-12500..-7500]) ===")
    for b in lm:
        m = b.get("mask") or {}
        if not m:
            continue
        if m.get("maxX", -9e9) >= 0 and m.get("minX", 9e9) <= 5000 and m.get("maxZ", -9e9) >= -12500 and m.get("minZ", 9e9) <= -7500:
            print(f"  {b['id']:42s}: X=[{m['minX']:7.1f}..{m['maxX']:7.1f}] Z=[{m['minZ']:8.1f}..{m['maxZ']:8.1f}]")

    wx_n, wz_n = ll_to_utm32_wxz(50.8690, 9.3380)
    wx_m, wz_m = ll_to_utm32_wxz(51.0900, 9.5400)
    # Tile 402_381 is wx in [1000..1500], wz in [-9500..-9000]! Let's scout a generous window around it [750..2100, -10100..-8700]
    zones = {
        "neukirchen": (round(wx_n - 550, -1), round(wx_n + 550, -1), round(wz_n - 550, -1), round(wz_n + 550, -1)),
        "malsfeld":   (round(wx_m - 600, -1), round(wx_m + 600, -1), round(wz_m - 550, -1), round(wz_m + 550, -1)),
        "kassel_nw":  (800.0, 2200.0, -10050.0, -8750.0),
    }

    for k, (x0, x1, z0, z1) in zones.items():
        cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        near = [(round(math.hypot(b["x"] - cx, b["z"] - cz), 1), b["id"]) for b in lm if math.hypot(b["x"] - cx, b["z"] - cz) < 3500.0]
        la, lo = utm32_to_ll(cx, cz)
        print(f"[SEED] {k:11s}: ({la:.5f}, {lo:.5f}) box={zones[k]} | near<3.5km={len(near)} {near[:4]}")

    tile_keys = set()
    for (x0, x1, z0, z1) in zones.values():
        ix0, ix1 = int(math.floor(x0 / 500.0)) + 400, int(math.floor(x1 / 500.0)) + 400
        iz0, iz1 = int(math.floor(z0 / 500.0)) + 400, int(math.floor(z1 / 500.0)) + 400
        for ix in range(ix0 - 1, ix1 + 2):
            for iz in range(iz0 - 1, iz1 + 2):
                tile_keys.add((ix, iz))
    ts = TerrainSampler(sorted(tile_keys))
    print(f"Loaded {len(ts.tiles)} .fsb tiles for Wave 38.")

    grids = {k: extract_grid(ts, *bb, step=5.0) for k, bb in zones.items()}
    with open(os.path.join(OUT_DIR, "wave38_terrain_grids.json"), "w") as f:
        json.dump(grids, f)
    for k, g in grids.items():
        flat = [v for row in g["heights"] for v in row]
        print(f"[TERRAIN] {k:11s}: minY={min(flat):.1f}m, maxY={max(flat):.1f}m, delta={max(flat)-min(flat):.1f}m")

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
            res = fit_obb_poly(pts)
            if not res or res[0] < 18.0:
                continue
            area, ocx, ocz, lu, lv, deg = res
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

    with open(os.path.join(OUT_DIR, "wave38_obbs.json"), "w") as f:
        json.dump(obbs, f)
    for k, lst in obbs.items():
        tall = sorted(lst, key=lambda o: o["h_max"], reverse=True)[:10]
        big = sorted(lst, key=lambda o: o["area"], reverse=True)[:8]
        print(f"\n[OBBS] {k:11s}: {len(lst)} total")
        print("  TALLEST:", [(o["cx"], o["cz"], o["lu"], o["lv"], o["deg"], o["y_gnd"], o["h_max"]) for o in tall[:8]])
        print("  LARGEST:", [(o["cx"], o["cz"], o["lu"], o["lv"], o["deg"], o["y_gnd"], o["h_max"]) for o in big[:6]])

    roads = extract_roads_in_boxes(zones)
    with open(os.path.join(OUT_DIR, "wave38_roads_rails.json"), "w") as f:
        json.dump({"roads": roads}, f)
    for k, rlist in roads.items():
        names = sorted({r["name"] for r in rlist if r["name"]})
        print(f"[ROADS] {k:11s}: {len(rlist)} edges | sample={names[:16]}")

    # Esri zoom-18 satellite mosaics
    fetch_esri_mosaic(50.8690, 9.3380, 18, 2, os.path.join(REF_DIR, "01_sat_neukirchen_z18.png"))
    fetch_esri_mosaic(51.0900, 9.5400, 18, 2, os.path.join(REF_DIR, "02_sat_malsfeld_z18.png"))
    la_k, lo_k = utm32_to_ll(1250.0, -9250.0)
    fetch_esri_mosaic(la_k, lo_k, 18, 2, os.path.join(REF_DIR, "03_sat_kassel_nw_402_381_z18.png"))

    # Wikimedia Commons architectural photos
    fetch_wiki("Nikolaikirche Neukirchen Knuell", "04_wiki_neukirchen_kirche", 2)
    fetch_wiki("Neukirchen Knuell Marktplatz Rathaus", "04_wiki_neukirchen_markt", 2)
    fetch_wiki("Malsfeld Brauerei", "05_wiki_malsfeld_brauerei", 2)
    fetch_wiki("Kirche Malsfeld", "05_wiki_malsfeld_kirche", 2)
    print("\n=== WAVE 38 PHASE A SCOUT COMPLETE ===")


if __name__ == "__main__":
    main()
