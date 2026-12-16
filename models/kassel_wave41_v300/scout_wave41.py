#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Phase A Scout for Wave 41 (Kassel North Rail Ring, Waldeck & Fulda Valley):
  1. Vellmar-Niedervellmar (RT1 / B 83, tile 411_377.fsb, 51.353N, 9.483E, wx~5683, wz~-11244)
  2. Twistetal-Twiste (B 252, tile 339_381.fsb, 51.334N, 8.969E, wx~-30117, wz~-9075)
  3. Alheim-Heinebach (B 83 / Fulda Rail, tile 435_446.fsb, 51.042N, 9.654E, wx~17593, wz~23410)

Extracts exact 5m .fsb terrain grids, HVBG LoD2 OBBs, roads, rail tracks, nearby existing landmark masks,
Esri zoom-18 satellite mosaics & Wikimedia Commons architectural photos. Zero Cyrillic.
"""

import os
import sys
import json
import gzip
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

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave41_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave41_refs"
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


def extract_rails_in_boxes(zones):
    out = {k: [] for k in zones}
    rpath = "/home/user/driving-simulator/public/map/rails.json.gz"
    if not os.path.exists(rpath):
        return out
    raw = json.load(gzip.open(rpath, "rt"))
    items = raw if isinstance(raw, list) else (raw.get("rails") or raw.get("tracks") or raw.get("lines") or raw.get("ways") or [])
    print(f"[RAILS_META] type={type(raw).__name__} keys={list(raw.keys()) if isinstance(raw, dict) else 'list'} count={len(items)}")
    if items and isinstance(items[0], dict):
        print("  sample rail:", str(items[0])[:160])
    for it in items:
        pts = it.get("pts", it.get("points", it.get("p", []))) if isinstance(it, dict) else it
        if not isinstance(pts, list) or len(pts) < 2:
            continue
        norm_pts = []
        for p in pts:
            if isinstance(p, (list, tuple)) and len(p) >= 3:
                norm_pts.append((float(p[0]), float(p[1]), float(p[2])))
            elif isinstance(p, (list, tuple)) and len(p) == 2:
                norm_pts.append((float(p[0]), 0.0, float(p[1])))
            elif isinstance(p, dict):
                norm_pts.append((float(p.get("x", 0)), float(p.get("y", 0)), float(p.get("z", 0))))
        if not norm_pts:
            continue
        for k, (x0, x1, z0, z1) in zones.items():
            sub = [p for p in norm_pts if x0 - 50 <= p[0] <= x1 + 50 and z0 - 50 <= p[2] <= z1 + 50]
            if len(sub) >= 2:
                out[k].append({
                    "name": it.get("name", "") if isinstance(it, dict) else "",
                    "kind": it.get("kind", it.get("type", "")) if isinstance(it, dict) else "",
                    "pts": [[round(p[0], 2), round(p[1], 2), round(p[2], 2)] for p in sub],
                })
    return out


def main():
    lm = json.load(open("/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"))["buildings"]
    wx_nv, wz_nv = ll_to_utm32_wxz(51.3530, 9.4830)
    wx_tw, wz_tw = ll_to_utm32_wxz(51.3340, 8.9690)
    wx_hb, wz_hb = ll_to_utm32_wxz(51.0420, 9.6540)

    zones = {
        "niedervellmar": (round(wx_nv - 650, -1), round(wx_nv + 650, -1), round(wz_nv - 650, -1), round(wz_nv + 650, -1)),
        "twiste":        (round(wx_tw - 550, -1), round(wx_tw + 550, -1), round(wz_tw - 550, -1), round(wz_tw + 550, -1)),
        "heinebach":     (round(wx_hb - 600, -1), round(wx_hb + 600, -1), round(wz_hb - 600, -1), round(wz_hb + 600, -1)),
    }

    print("=== NEARBY EXISTING LANDMARK MASKS (< 3.5 km) ===")
    for k, (x0, x1, z0, z1) in zones.items():
        cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        near = []
        for b in lm:
            ms = ([b["mask"]] if isinstance(b.get("mask"), dict) else []) + [m for m in b.get("masks", []) if isinstance(m, dict)]
            for m in ms:
                mx, mz = 0.5 * (m["minX"] + m["maxX"]), 0.5 * (m["minZ"] + m["maxZ"])
                d = math.hypot(mx - cx, mz - cz)
                if d < 3500.0:
                    near.append((round(d, 0), b.get("id", b.get("glb")), m["minX"], m["maxX"], m["minZ"], m["maxZ"]))
        near.sort()
        print(f"  {k:14s} center=({cx:.0f},{cz:.0f}) box={zones[k]} | near={len(near)}")
        for item in near[:10]:
            print(f"    d={item[0]:6.0f}m {item[1]:40s} X=[{item[2]:.1f}..{item[3]:.1f}] Z=[{item[4]:.1f}..{item[5]:.1f}]")

    tile_keys = set()
    for (x0, x1, z0, z1) in zones.values():
        ix0, ix1 = int(math.floor(x0 / 500.0)) + 400, int(math.floor(x1 / 500.0)) + 400
        iz0, iz1 = int(math.floor(z0 / 500.0)) + 400, int(math.floor(z1 / 500.0)) + 400
        for ix in range(ix0 - 1, ix1 + 2):
            for iz in range(iz0 - 1, iz1 + 2):
                tile_keys.add((ix, iz))
    ts = TerrainSampler(sorted(tile_keys))
    print(f"Loaded {len(ts.tiles)} .fsb tiles for Wave 41.")

    grids = {k: extract_grid(ts, *bb, step=5.0) for k, bb in zones.items()}
    with open(os.path.join(OUT_DIR, "wave41_terrain_grids.json"), "w") as f:
        json.dump(grids, f)
    for k, g in grids.items():
        flat = [v for row in g["heights"] for v in row]
        print(f"[TERRAIN] {k:14s}: minY={min(flat):.1f}m, maxY={max(flat):.1f}m, delta={max(flat)-min(flat):.1f}m")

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

    with open(os.path.join(OUT_DIR, "wave41_obbs.json"), "w") as f:
        json.dump(obbs, f)
    for k, lst in obbs.items():
        tall = sorted(lst, key=lambda o: o["h_max"], reverse=True)[:10]
        big = sorted(lst, key=lambda o: o["area"], reverse=True)[:6]
        print(f"\n[OBBS] {k:14s}: {len(lst)} total")
        print("  TALLEST:", [(o["cx"], o["cz"], o["lu"], o["lv"], o["deg"], o["y_gnd"], o["h_max"]) for o in tall[:8]])
        print("  LARGEST:", [(o["cx"], o["cz"], o["lu"], o["lv"], o["deg"], o["y_gnd"], o["h_max"]) for o in big[:5]])

    roads = extract_roads_in_boxes(zones)
    rails = extract_rails_in_boxes(zones)
    with open(os.path.join(OUT_DIR, "wave41_roads_rails.json"), "w") as f:
        json.dump({"roads": roads, "rails": rails}, f)
    for k in zones:
        names = sorted({r["name"] for r in roads[k] if r["name"]})
        print(f"[ROADS/RAILS] {k:14s}: {len(roads[k])} roads, {len(rails[k])} rails | sample={names[:12]}")

    # Esri zoom-18 satellite mosaics
    fetch_esri_mosaic(51.3530, 9.4830, 18, 2, os.path.join(REF_DIR, "01_sat_niedervellmar_z18.png"))
    fetch_esri_mosaic(51.3340, 8.9690, 18, 2, os.path.join(REF_DIR, "02_sat_twiste_z18.png"))
    fetch_esri_mosaic(51.0420, 9.6540, 18, 2, os.path.join(REF_DIR, "03_sat_heinebach_z18.png"))

    # Wikimedia Commons architectural photos
    fetch_wiki("Niedervellmar Kirche", "04_wiki_niedervellmar_kirche", 2)
    fetch_wiki("Bahnhof Niedervellmar", "04_wiki_niedervellmar_bahnhof", 2)
    fetch_wiki("St. Veit Twiste Kirche", "05_wiki_twiste_kirche", 2)
    fetch_wiki("Twiste Twistetal Fachwerk Rathaus", "05_wiki_twiste_dorf", 2)
    fetch_wiki("Heinebach Kirche Alheim", "06_wiki_heinebach_kirche", 2)
    fetch_wiki("Heinebach Alheim Fachwerk", "06_wiki_heinebach_dorf", 2)
    print("\n=== WAVE 41 PHASE A SCOUT COMPLETE ===")


if __name__ == "__main__":
    main()
