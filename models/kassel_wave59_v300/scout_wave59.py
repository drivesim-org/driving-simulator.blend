#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Phase A Scout for Wave 59 (Upland & Waldeck Architectural Showstoppers — smashing past 300 landmarks!):
  1. Willingen (Upland)       — 1917 Willinger Eisenbahnviadukt (294 m stone arch railway viaduct) + Town Core
  2. Waldeck-Sachsenhausen    — 13th-c. Gothic St. Nikolaus Stadtkirche & Historic Altstadt
  3. Edertal-Bergheim         — 1786 Late-Baroque Schloss Bergheim & Ev. Kirche
  4. Bad Arolsen-Landau       — 1290 Hilltop Medieval Town, Schloss Landau & Wasserkunst

Resolves exact Nominatim hero coordinates, inspects exact rail & struct_pos geometry for the Willingen viaduct,
decodes native 5m .fsb grids + HVBG LoD2 OBBs, and fetches Esri z18 satellite + Wikimedia photos. Zero Cyrillic.
"""

import os
import sys
import json
import gzip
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

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave59_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave59_refs"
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
    time.sleep(2.4)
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
                time.sleep(1.2)
                raw = urllib.request.urlopen(urllib.request.Request(img_u, headers={"User-Agent": "DriveSimArchitect/1.0"}), timeout=20).read()
                open(out_jpg, "wb").write(raw)
                print(f"[WIKI] Saved {out_jpg} <- {t}")
                return True
    except Exception as e:
        print(f"  [WARN] Wiki '{query}': {e}")
    return False


if __name__ == "__main__":
    print("=== WAVE 59 EXACT NOMINATIM HERO RESOLUTION ===")
    queries = [
        ("will_viadukt",  "Viadukt Willingen"),
        ("will_kirche",   "Evangelische Kirche Willingen"),
        ("will_center",   "Willingen Upland Briloner Straße"),
        ("sachs_kirche",  "Nikolauskirche Sachsenhausen Waldeck"),
        ("sachs_center",  "Sachsenhausen Waldeck Marktplatz"),
        ("berg_schloss",  "Schloss Bergheim Edertal"),
        ("berg_kirche",   "Kirche Bergheim Edertal"),
        ("landau_kirche", "Stadtkirche Landau Bad Arolsen"),
        ("landau_schloss","Schloss Landau Bad Arolsen"),
        ("landau_center", "Landau Bad Arolsen Marktplatz"),
    ]
    hits = {}
    for k, q in queries:
        time.sleep(0.9)
        r = nom_search(q)
        if r:
            hits[k] = r
            print(f"  {k:16s}: ({r[2]:8.1f}, {r[3]:8.1f}) lat={r[0]:.5f} lon={r[1]:.5f} | {r[4][:68]}")

    def pick(keys, fb_ll):
        for k in keys:
            if k in hits:
                return hits[k][0], hits[k][1], hits[k][2], hits[k][3]
        wx, wz = ll_to_utm32_wxz(*fb_ll)
        return fb_ll[0], fb_ll[1], wx, wz

    centers = {
        "willingen":     pick(["will_viadukt", "will_kirche", "will_center"], (51.2945, 8.6095)),
        "sachsenhausen": pick(["sachs_kirche", "sachs_center"],               (51.2425, 9.0125)),
        "bergheim":      pick(["berg_schloss", "berg_kirche"],                (51.1685, 9.1310)),
        "landau":        pick(["landau_kirche", "landau_schloss", "landau_center"], (51.3450, 9.0920)),
    }
    zones = {
        k: (round(wx - 460, -1), round(wx + 460, -1), round(wz - 460, -1), round(wz + 460, -1))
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
        for item in near[:6]:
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
    print(f"\nLoaded {len(ts.tiles)} .fsb tiles for Wave 59.")

    grids = {k: extract_grid(ts, *bb, step=5.0) for k, bb in zones.items()}
    json.dump(grids, open(os.path.join(OUT_DIR, "wave59_terrain_grids.json"), "w"))
    for k, g in grids.items():
        flat = [v for row in g["heights"] for v in row]
        print(f"[TERRAIN] {k:16s}: minY={min(flat):.1f}m, maxY={max(flat):.1f}m, delta={max(flat)-min(flat):.1f}m")

    # Inspect exact Willingen Viaduct rail centerline & struct_pos in covering .fsb tiles!
    w_x0, w_x1, w_z0, w_z1 = zones["willingen"]
    viaduct_structs = []
    for (ix, iz), t in ts.tiles.items():
        hdr, payload, secs = t["hdr"], t["payload"], t["secs"]
        cx_t, cz_t = float(hdr["cx"]), float(hdr["cz"])
        if abs(cx_t - 0.5*(w_x0+w_x1)) > 750 or abs(cz_t - 0.5*(w_z0+w_z1)) > 750:
            continue
        if "struct_pos" in secs:
            sp = decode_section(payload, secs["struct_pos"]).reshape((-1, 3)).astype(np.float64)
            y_base = float(hdr.get("yBase", 0.0))
            pts = np.empty_like(sp)
            pts[:, 0] = cx_t + sp[:, 0] * 0.02
            pts[:, 1] = y_base + sp[:, 1] * 0.01
            pts[:, 2] = cz_t + sp[:, 2] * 0.02
            print(f"  [STRUCT tile {ix}_{iz}] verts={len(pts)} X=[{pts[:,0].min():.1f}..{pts[:,0].max():.1f}] Y=[{pts[:,1].min():.1f}..{pts[:,1].max():.1f}] Z=[{pts[:,2].min():.1f}..{pts[:,2].max():.1f}]")
            viaduct_structs.append({
                "tile": f"{ix}_{iz}", "n": int(len(pts)),
                "minX": round(float(pts[:,0].min()), 1), "maxX": round(float(pts[:,0].max()), 1),
                "minY": round(float(pts[:,1].min()), 1), "maxY": round(float(pts[:,1].max()), 1),
                "minZ": round(float(pts[:,2].min()), 1), "maxZ": round(float(pts[:,2].max()), 1),
            })

    # Extract exact rail polylines near Willingen Viaduct from rails.json.gz!
    rails_path = "/home/user/driving-simulator/public/map/rails.json.gz"
    will_rails = []
    if os.path.exists(rails_path):
        rdata = json.load(gzip.open(rails_path, "rt"))
        tracks = rdata if isinstance(rdata, list) else rdata.get("rails", rdata.get("tracks", []))
        for tr in tracks:
            pts = tr.get("pts", tr.get("points", tr if isinstance(tr, list) else []))
            seg = []
            for p in pts:
                px = p[0] if isinstance(p, (list, tuple)) else p.get("x", 0)
                pz = p[-1] if isinstance(p, (list, tuple)) else p.get("z", 0)
                py = p[1] if isinstance(p, (list, tuple)) and len(p) == 3 else (p.get("y") if isinstance(p, dict) else None)
                if w_x0 <= px <= w_x1 and w_z0 <= pz <= w_z1:
                    seg.append([round(float(px), 2), round(float(py), 2) if py is not None else None, round(float(pz), 2)])
            if len(seg) >= 2:
                will_rails.append(seg)
    print(f"  [RAILS near Willingen]: {len(will_rails)} polyline segments")
    for idx, s in enumerate(will_rails[:4]):
        print(f"    rail[{idx}] len={len(s)}: start={s[0]} mid={s[len(s)//2]} end={s[-1]}")
    json.dump({"structs": viaduct_structs, "rails": will_rails}, open(os.path.join(OUT_DIR, "wave59_willingen_viaduct.json"), "w"))

    # Decode HVBG LoD2 OBBs with exact (area, ocx, ocz, lu, lv, deg) unpack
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

    json.dump(obbs, open(os.path.join(OUT_DIR, "wave59_obbs.json"), "w"))
    for k, lst in obbs.items():
        cx, cz = centers[k][2], centers[k][3]
        near = [o for o in lst if abs(o["cx"] - cx) <= 250 and abs(o["cz"] - cz) <= 250]
        print(f"\n=== {k.upper()} (total={len(lst)}, within +-250m={len(near)}) ===")
        print("  TALLEST within +-250m:")
        for o in sorted(near, key=lambda x: -x["h_max"])[:10]:
            print(f"    ({o['cx']:8.1f}, {o['cz']:8.1f}) {o['lu']:5.1f}x{o['lv']:5.1f} deg={o['deg']:6.1f} gy={o['y_gnd']:5.1f} h={o['h_max']:5.1f} area={o['area']:5.0f}")
        print("  LARGEST within +-250m:")
        for o in sorted(near, key=lambda x: -x["area"])[:6]:
            print(f"    ({o['cx']:8.1f}, {o['cz']:8.1f}) {o['lu']:5.1f}x{o['lv']:5.1f} deg={o['deg']:6.1f} gy={o['y_gnd']:5.1f} h={o['h_max']:5.1f} area={o['area']:5.0f}")

    # Fetch Esri z18 satellite tiles
    for idx, (k, (lat, lon, _, _)) in enumerate(centers.items(), 1):
        fetch_esri_sat(lat, lon, os.path.join(REF_DIR, f"0{idx}_sat_{k}_z18.png"), zoom=18, grid_r=1)

    # Fetch Wikimedia Commons architectural photos
    fetch_wiki("Viadukt Willingen", os.path.join(REF_DIR, "05_wiki_willingen_viadukt.jpg"), ("Viadukt", "Willingen"))
    fetch_wiki("St. Nikolaus Sachsenhausen Waldeck", os.path.join(REF_DIR, "06_wiki_sachsenhausen_kirche.jpg"), ("Nikolaus", "Sachsenhausen"))
    fetch_wiki("Schloss Bergheim Edertal", os.path.join(REF_DIR, "07_wiki_schloss_bergheim.jpg"), ("Bergheim", "Schloss"))
    fetch_wiki("Landau Bad Arolsen Stadtkirche", os.path.join(REF_DIR, "08_wiki_landau_kirche.jpg"), ("Landau", "Kirche", "Stadtkirche"))
    print("\n=== WAVE 59 PHASE A SCOUT COMPLETE ===")
