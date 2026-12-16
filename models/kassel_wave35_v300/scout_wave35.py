#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Phase A Scout for Wave 35 (Historic Schwalm-Eder & Diemelsee Crown Jewels):
  1. Wabern — Baroque Jagdschloss Wabern (1701-1712) & Main-Weser Rail Junction (tile 392_433, wx~-3650, wz~16680)
  2. Treysa (Schwalmstadt) — 13th-c. Gothic Totenkirche Ruin, Butzenturm, Marktplatz, Rathaus & Hexenturm (tile 369_475, wx~-15038, wz~37706)
  3. Diemeltalsperre (Diemelsee Dam, 1912-1923) — 194m x 42m Curved Stone Arch-Gravity Dam & Kraftwerk (tile 305_373, wx~-47147, wz~-13302)

Extracts exact 5m .fsb terrain grids, HVBG LoD2 OBBs, roads, rails, Esri zoom-18 mosaics & Wikimedia photos. Zero Cyrillic.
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

MAP_DIR = "/home/user/driving-simulator/public/map"
OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave35_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave35_refs"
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


def extract_rails_in_boxes(boxes):
    out = {k: [] for k in boxes}
    rp = os.path.join(MAP_DIR, "rails.json.gz")
    if not os.path.exists(rp):
        return out
    rd = json.loads(gzip.open(rp, "rt").read())
    tracks = rd if isinstance(rd, list) else (rd.get("tracks") or rd.get("rails") or rd.get("edges") or [])
    for tr in tracks:
        pts = tr.get("pts") or tr.get("p") or (tr if isinstance(tr, list) else [])
        if not pts or not isinstance(pts, list):
            continue
        norm = []
        for p in pts:
            if isinstance(p, dict):
                norm.append([round(p["x"], 2), round(p.get("y", 0.0), 2), round(p["z"], 2)])
            elif isinstance(p, (list, tuple)) and len(p) >= 3:
                norm.append([round(p[0], 2), round(p[1], 2), round(p[2], 2)])
        if not norm:
            continue
        for k, (x0, x1, z0, z1) in boxes.items():
            if any(x0 <= p[0] <= x1 and z0 <= p[2] <= z1 for p in norm):
                out[k].append({"pts": norm})
    return out


def main():
    # Exact centers:
    # 1. Wabern (Schloss 51.1045, 9.3522 & Bahnhof 51.1021, 9.3452)
    # 2. Treysa (Totenkirche 50.9136, 9.1852 & Marktplatz 50.9135, 9.1886)
    # 3. Diemeltalsperre (51.3722, 8.7230)
    wx_w, wz_w = ll_to_utm32_wxz(51.1035, 9.3490)
    wx_t, wz_t = ll_to_utm32_wxz(50.9135, 9.1870)
    wx_d, wz_d = ll_to_utm32_wxz(51.3722, 8.7230)
    zones = {
        "wabern":    (round(wx_w - 650, -1), round(wx_w + 650, -1), round(wz_w - 600, -1), round(wz_w + 600, -1)),
        "treysa":    (round(wx_t - 550, -1), round(wx_t + 550, -1), round(wz_t - 550, -1), round(wz_t + 550, -1)),
        "diemelsee": (round(wx_d - 550, -1), round(wx_d + 550, -1), round(wz_d - 550, -1), round(wz_d + 550, -1)),
    }

    lm = json.load(open("/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"))["buildings"]
    for k, (x0, x1, z0, z1) in zones.items():
        cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        near = [(round(math.hypot(b["x"] - cx, b["z"] - cz), 1), b["id"]) for b in lm if math.hypot(b["x"] - cx, b["z"] - cz) < 5000.0]
        la, lo = utm32_to_ll(cx, cz)
        print(f"[SEED] {k:10s}: ({la:.5f}, {lo:.5f}) -> box={zones[k]} | near<5km={len(near)} {near[:4]}")

    tile_keys = set()
    for (x0, x1, z0, z1) in zones.values():
        ix0, ix1 = int(math.floor(x0 / 500.0)) + 400, int(math.floor(x1 / 500.0)) + 400
        iz0, iz1 = int(math.floor(z0 / 500.0)) + 400, int(math.floor(z1 / 500.0)) + 400
        for ix in range(ix0 - 1, ix1 + 2):
            for iz in range(iz0 - 1, iz1 + 2):
                tile_keys.add((ix, iz))
    ts = TerrainSampler(sorted(tile_keys))
    print(f"Loaded {len(ts.tiles)} .fsb tiles for Wave 35.")

    grids = {k: extract_grid(ts, *bb, step=5.0) for k, bb in zones.items()}
    with open(os.path.join(OUT_DIR, "wave35_terrain_grids.json"), "w") as f:
        json.dump(grids, f)
    for k, g in grids.items():
        flat = [v for row in g["heights"] for v in row]
        print(f"[TERRAIN] {k:10s}: minY={min(flat):.1f}m, maxY={max(flat):.1f}m, delta={max(flat)-min(flat):.1f}m")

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

    with open(os.path.join(OUT_DIR, "wave35_obbs.json"), "w") as f:
        json.dump(obbs, f)
    for k, lst in obbs.items():
        tall = sorted(lst, key=lambda o: o["h_max"], reverse=True)[:10]
        big = sorted(lst, key=lambda o: o["area"], reverse=True)[:8]
        print(f"\n[OBBS] {k:10s}: {len(lst)} total")
        print("  TALLEST:", [(o["cx"], o["cz"], o["lu"], o["lv"], o["deg"], o["y_gnd"], o["h_max"]) for o in tall[:8]])
        print("  LARGEST:", [(o["cx"], o["cz"], o["lu"], o["lv"], o["deg"], o["y_gnd"], o["h_max"]) for o in big[:6]])

    roads = extract_roads_in_boxes(zones)
    rails = extract_rails_in_boxes(zones)
    with open(os.path.join(OUT_DIR, "wave35_roads_rails.json"), "w") as f:
        json.dump({"roads": roads, "rails": rails}, f)
    for k, rlist in roads.items():
        names = sorted({r["name"] for r in rlist if r["name"]})
        print(f"[ROADS] {k:10s}: {len(rlist)} edges | rails={len(rails[k])} | sample={names[:16]}")

    # Esri zoom-18 satellite mosaics
    fetch_esri_mosaic(51.1045, 9.3522, 18, 2, os.path.join(REF_DIR, "01_sat_wabern_schloss_z18.png"))
    fetch_esri_mosaic(50.9135, 9.1870, 18, 2, os.path.join(REF_DIR, "02_sat_treysa_totenkirche_z18.png"))
    fetch_esri_mosaic(51.3722, 8.7230, 18, 2, os.path.join(REF_DIR, "03_sat_diemeltalsperre_z18.png"))

    # Wikimedia Commons architectural photos
    fetch_wiki("Jagdschloss Wabern", "04_wiki_wabern_schloss", 2)
    fetch_wiki("Bahnhof Wabern", "04_wiki_wabern_bahnhof", 2)
    fetch_wiki("Totenkirche Treysa", "05_wiki_treysa_totenkirche", 2)
    fetch_wiki("Rathaus Treysa Marktplatz", "05_wiki_treysa_rathaus", 2)
    fetch_wiki("Hexenturm Treysa", "05_wiki_treysa_hexenturm", 1)
    fetch_wiki("Diemeltalsperre Staumauer", "06_wiki_diemeltalsperre", 3)
    print("\n=== WAVE 35 PHASE A SCOUT COMPLETE ===")


if __name__ == "__main__":
    main()
