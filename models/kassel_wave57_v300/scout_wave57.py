#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Phase A Scout for Wave 57 (Werra, Fulda & Eder Historic Valley Corridors):
  1. Wehretal-Reichensachsen  — Ev. Kirche Reichensachsen & Rathaus Wehretal (B 27 / B 452)
  2. Ludwigsau-Friedlos       — Ev. Kirche Friedlos & B 27 Fulda Valley Village
  3. Melsungen-Roehrenfurth   — Ev. Kirche Roehrenfurth & B 83 Fulda Loop
  4. Fritzlar-Geismar         — Ev. St. Martinskirche Geismar & 723 AD Donareiche Site

Resolves exact Nominatim hero coordinates, checks ALL existing masks in landmarks.json,
decodes native 5m .fsb terrain grids + HVBG LoD2 OBBs, and fetches Esri z18 satellite + Wikimedia refs. Zero Cyrillic.
"""

import os
import sys
import json
import math
import time
import urllib.request
import urllib.parse
import numpy as np
from io import BytesIO
from PIL import Image

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300")
from extract_niederzwehren_data import TerrainSampler, decode_section
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/kassel_wave29_v300")
from scout_wave29 import ll_to_utm32_wxz, fit_obb_poly, extract_grid

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave57_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave57_refs"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(REF_DIR, exist_ok=True)


def nom_search(query):
    url = f"https://nominatim.openstreetmap.org/search?format=jsonv2&q={urllib.parse.quote(query)}&limit=1"
    try:
        arr = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "DriveSimArchitect/1.0"}), timeout=10).read().decode())
        if arr:
            la, lo = float(arr[0]["lat"]), float(arr[0]["lon"])
            wx, wz = ll_to_utm32_wxz(la, lo)
            return (la, lo, wx, wz, arr[0]["display_name"])
    except Exception as e:
        print(f"  [WARN] Nominatim '{query}': {e}")
    return None


def fetch_esri_sat(lat, lon, out_png, zoom=18, grid_r=1):
    n = 2 ** zoom
    tx = int((lon + 180.0) / 360.0 * n)
    lat_r = math.radians(lat)
    ty = int((1.0 - math.log(math.tan(lat_r) + 1.0 / math.cos(lat_r)) / math.pi) / 2.0 * n)
    sz = (2 * grid_r + 1) * 256
    canvas = Image.new("RGB", (sz, sz))
    for dy in range(-grid_r, grid_r + 1):
        for dx in range(-grid_r, grid_r + 1):
            url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{zoom}/{ty + dy}/{tx + dx}"
            try:
                raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "DriveSimArchitect/1.0"}), timeout=12).read()
                tile = Image.open(BytesIO(raw)).convert("RGB")
                canvas.paste(tile, ((dx + grid_r) * 256, (dy + grid_r) * 256))
            except Exception as e:
                print(f"  [WARN] Esri tile ({dx},{dy}): {e}")
    canvas.save(out_png)
    print(f"[SAT] Saved {out_png}")


def fetch_wiki(query, out_jpg, prefer_words=()):
    time.sleep(1.5)
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "generator": "search", "gsrsearch": query, "gsrnamespace": "6",
        "gsrlimit": "8", "prop": "imageinfo", "iiprop": "url|mime", "iiurlwidth": "1200", "format": "json"
    })
    try:
        data = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "DriveSimArchitect/1.0"}), timeout=15).read())
        pages = list(data.get("query", {}).get("pages", {}).values())
        if prefer_words:
            pages.sort(key=lambda p: -sum(1 for w in prefer_words if w.lower() in p.get("title", "").lower()))
        for p in pages:
            t = p.get("title", "")
            ii = p.get("imageinfo", [{}])[0]
            if ii.get("mime", "").startswith("image/") and not t.lower().endswith(".svg"):
                img_u = ii.get("thumburl") or ii.get("url")
                time.sleep(1.0)
                raw = urllib.request.urlopen(urllib.request.Request(img_u, headers={"User-Agent": "DriveSimArchitect/1.0"}), timeout=20).read()
                open(out_jpg, "wb").write(raw)
                print(f"[WIKI] Saved {out_jpg} <- {t}")
                return True
    except Exception as e:
        print(f"  [WARN] Wiki '{query}': {e}")
    return False


if __name__ == "__main__":
    print("=== WAVE 57 EXACT NOMINATIM HERO RESOLUTION ===")
    queries = [
        ("reichensachsen_k", "Evangelische Kirche Reichensachsen"),
        ("reichensachsen_r", "Rathaus Wehretal Reichensachsen"),
        ("friedlos_k",       "Evangelische Kirche Friedlos"),
        ("friedlos_c",       "Friedlos Ludwigsau"),
        ("roehrenfurth_k",   "Kirche Röhrenfurth Melsungen"),
        ("roehrenfurth_c",   "Röhrenfurth Melsungen"),
        ("geismar_k",        "Martinskirche Geismar Fritzlar"),
        ("geismar_c",        "Geismar Fritzlar"),
    ]
    hits = {}
    for k, q in queries:
        time.sleep(0.9)
        r = nom_search(q)
        if r:
            hits[k] = r
            print(f"  {k:18s}: ({r[2]:8.1f}, {r[3]:8.1f}) lat={r[0]:.5f} lon={r[1]:.5f} | {r[4][:70]}")

    def pick(keys, fb_ll):
        for k in keys:
            if k in hits:
                return hits[k][0], hits[k][1], hits[k][2], hits[k][3]
        wx, wz = ll_to_utm32_wxz(*fb_ll)
        return fb_ll[0], fb_ll[1], wx, wz

    centers = {
        "reichensachsen": pick(["reichensachsen_k", "reichensachsen_r"], (51.1485, 9.9920)),
        "friedlos":       pick(["friedlos_k", "friedlos_c"],             (50.9160, 9.7340)),
        "roehrenfurth":   pick(["roehrenfurth_k", "roehrenfurth_c"],     (51.1520, 9.5320)),
        "geismar":        pick(["geismar_k", "geismar_c"],               (51.1470, 9.2540)),
    }
    zones = {
        k: (round(wx - 450, -1), round(wx + 450, -1), round(wz - 450, -1), round(wz + 450, -1))
        for k, (_, _, wx, wz) in centers.items()
    }

    # Check ALL nearby masks in landmarks.json (< 3.0 km)
    lm = json.load(open("/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"))["buildings"]
    print("\n=== ALL NEARBY EXISTING LANDMARK MASKS (< 3.0 km) ===")
    for k, (_, _, cx, cz) in centers.items():
        near = []
        for b in lm:
            ms = ([b["mask"]] if isinstance(b.get("mask"), dict) else []) + [m for m in b.get("masks", []) if isinstance(m, dict)]
            for m in ms:
                mx, mz = 0.5 * (m["minX"] + m["maxX"]), 0.5 * (m["minZ"] + m["maxZ"])
                d = math.hypot(mx - cx, mz - cz)
                if d < 3000.0:
                    near.append((round(d, 0), b.get("id", b.get("glb")), m["minX"], m["maxX"], m["minZ"], m["maxZ"]))
        near.sort()
        print(f"  {k:16s} center=({cx:.0f},{cz:.0f}) | near={len(near)}")
        for item in near[:8]:
            print(f"    d={item[0]:5.0f}m {item[1]:42s} X=[{item[2]:8.1f}..{item[3]:8.1f}] Z=[{item[4]:8.1f}..{item[5]:8.1f}]")

    # Load .fsb tiles
    tile_keys = set()
    for (x0, x1, z0, z1) in zones.values():
        ix0, ix1 = int(math.floor(x0 / 500.0)) + 400, int(math.floor(x1 / 500.0)) + 400
        iz0, iz1 = int(math.floor(z0 / 500.0)) + 400, int(math.floor(z1 / 500.0)) + 400
        for ix in range(ix0 - 1, ix1 + 2):
            for iz in range(iz0 - 1, iz1 + 2):
                tile_keys.add((ix, iz))
    ts = TerrainSampler(sorted(tile_keys))
    print(f"\nLoaded {len(ts.tiles)} .fsb tiles for Wave 57.")

    grids = {k: extract_grid(ts, *bb, step=5.0) for k, bb in zones.items()}
    json.dump(grids, open(os.path.join(OUT_DIR, "wave57_terrain_grids.json"), "w"))
    for k, g in grids.items():
        flat = [v for row in g["heights"] for v in row]
        print(f"[TERRAIN] {k:16s}: minY={min(flat):.1f}m, maxY={max(flat):.1f}m, delta={max(flat)-min(flat):.1f}m")

    # Decode HVBG LoD2 OBBs with exact (area, ocx, ocz, lu, lv, deg) unpack!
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
                off += cnt; continue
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
            area, ocx, ocz, lu, lv, deg = fit_obb_poly(pts)
            yg = float(ts.height_at(ocx, ocz))
            h_max, h_med = 8.5, 7.2
            if bpos is not None and len(bpos) > 0:
                m = (bpos[:, 0] >= px0 - 1.5) & (bpos[:, 0] <= px1 + 1.5) & (bpos[:, 2] >= pz0 - 1.5) & (bpos[:, 2] <= pz1 + 1.5)
                ys = bpos[m, 1]
                if len(ys) >= 3:
                    h_max = max(3.0, float(np.max(ys) - yg))
                    h_med = max(2.8, float(np.percentile(ys, 75) - yg))
            rec = {
                "cx": round(float(ocx), 2), "cz": round(float(ocz), 2),
                "lu": round(float(lu), 2), "lv": round(float(lv), 2),
                "deg": round(float(deg), 2), "area": round(float(area), 1),
                "y_gnd": round(yg, 2), "h_med": round(h_med, 2), "h_max": round(h_max, 2),
            }
            for k in matched:
                obbs[k].append(rec)

    json.dump(obbs, open(os.path.join(OUT_DIR, "wave57_obbs.json"), "w"))
    for k, lst in obbs.items():
        cx, cz = centers[k][2], centers[k][3]
        near = [o for o in lst if abs(o["cx"] - cx) <= 220 and abs(o["cz"] - cz) <= 220]
        print(f"\n=== {k.upper()} (total={len(lst)}, within +-220m={len(near)}) ===")
        print("  TALLEST within +-220m:")
        for o in sorted(near, key=lambda x: -x["h_max"])[:10]:
            print(f"    ({o['cx']:8.1f}, {o['cz']:8.1f}) {o['lu']:5.1f}x{o['lv']:5.1f} deg={o['deg']:6.1f} gy={o['y_gnd']:5.1f} h={o['h_max']:5.1f} area={o['area']:5.0f}")
        print("  LARGEST within +-220m:")
        for o in sorted(near, key=lambda x: -x["area"])[:6]:
            print(f"    ({o['cx']:8.1f}, {o['cz']:8.1f}) {o['lu']:5.1f}x{o['lv']:5.1f} deg={o['deg']:6.1f} gy={o['y_gnd']:5.1f} h={o['h_max']:5.1f} area={o['area']:5.0f}")

    # Fetch Esri z18 satellite tiles
    for idx, (k, (lat, lon, _, _)) in enumerate(centers.items(), 1):
        fetch_esri_sat(lat, lon, os.path.join(REF_DIR, f"0{idx}_sat_{k}_z18.png"), zoom=18, grid_r=1)

    # Fetch Wikimedia architectural photos for all 4 churches
    fetch_wiki("Reichensachsen Kirche", os.path.join(REF_DIR, "05_wiki_reichensachsen_kirche.jpg"), ("Reichensachsen", "Kirche"))
    fetch_wiki("Friedlos Kirche", os.path.join(REF_DIR, "06_wiki_friedlos_kirche.jpg"), ("Friedlos", "Kirche"))
    fetch_wiki("Röhrenfurth Kirche", os.path.join(REF_DIR, "07_wiki_roehrenfurth_kirche.jpg"), ("Röhrenfurth", "Kirche"))
    fetch_wiki("Geismar Kirche Fritzlar", os.path.join(REF_DIR, "08_wiki_geismar_kirche.jpg"), ("Geismar", "Kirche", "Fritzlar"))
    print("\n=== WAVE 57 PHASE A SCOUT COMPLETE ===")
