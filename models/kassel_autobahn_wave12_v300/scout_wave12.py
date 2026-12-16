#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Phase A Scout for Wave 12:
  1. Autobahn A 44 Fuldatalbruecke Bergshausen & Fuldabrueck-Bergshausen village
  2. Autobahn A 7 / A 49 Autohof Lohfeldener Ruessel & Raststaette Kassel
  3. Kassel-Wehlheiden / Goethestern & Friedrich-Ebert-Strasse / Annastrasse

Extracts exact native 5m DriveSim .fsb terrain grids, HVBG LoD2 OBB footprints,
full road/bridge polylines (with exact deck y elevations), tram tracks (rails.json.gz),
plus fetches Esri World Imagery satellite tiles & Wikimedia Commons photos.

Strictly English/German identifiers and comments (ZERO Cyrillic).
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
from PIL import Image

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300")
from extract_niederzwehren_data import TerrainSampler

MAP_DIR = "/home/user/driving-simulator/public/map"
OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_autobahn_wave12_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_autobahn_wave12_refs"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(REF_DIR, exist_ok=True)


def utm32_to_ll(wx, wz):
    """Exact inverse of DriveSim UTM32N (originE=528000, originN=5678000) -> (lat, lon)."""
    E = wx + 528000.0
    N = 5678000.0 - wz
    a = 6378137.0
    f = 1.0 / 298.257223563
    e2 = f * (2.0 - f)
    ep2 = e2 / (1.0 - e2)
    k0 = 0.9996
    x = E - 500000.0
    M = N / k0
    mu = M / (a * (1.0 - e2 / 4.0 - 3.0 * e2**2 / 64.0 - 5.0 * e2**3 / 256.0))
    e1 = (1.0 - math.sqrt(1.0 - e2)) / (1.0 + math.sqrt(1.0 - e2))
    phi1 = (mu
            + (3.0 * e1 / 2.0 - 27.0 * e1**3 / 32.0) * math.sin(2.0 * mu)
            + (21.0 * e1**2 / 16.0 - 55.0 * e1**4 / 32.0) * math.sin(4.0 * mu)
            + (151.0 * e1**3 / 96.0) * math.sin(6.0 * mu))
    N1 = a / math.sqrt(1.0 - e2 * math.sin(phi1)**2)
    T1 = math.tan(phi1)**2
    C1 = ep2 * math.cos(phi1)**2
    R1 = a * (1.0 - e2) / ((1.0 - e2 * math.sin(phi1)**2)**1.5)
    D = x / (N1 * k0)
    lat = phi1 - (N1 * math.tan(phi1) / R1) * (
        D**2 / 2.0
        - (5.0 + 3.0 * T1 + 10.0 * C1 - 4.0 * C1**2 - 9.0 * ep2) * D**4 / 24.0
        + (61.0 + 90.0 * T1 + 298.0 * C1 + 45.0 * T1**2 - 252.0 * ep2 - 3.0 * C1**2) * D**6 / 720.0
    )
    lon = math.radians(9.0) + (
        D - (1.0 + 2.0 * T1 + C1) * D**3 / 6.0
        + (5.0 - 2.0 * C1 + 28.0 * T1 - 3.0 * C1**2 + 8.0 * ep2 + 24.0 * T1**2) * D**5 / 120.0
    ) / math.cos(phi1)
    return math.degrees(lat), math.degrees(lon)


def extract_grid(ts, x0, x1, z0, z1, step=5.0):
    nx = int(round((x1 - x0) / step)) + 1
    nz = int(round((z1 - z0) / step)) + 1
    heights = []
    for j in range(nz):
        wz = z0 + j * step
        row = [round(ts.height_at(x0 + i * step, wz), 2) for i in range(nx)]
        heights.append(row)
    return {"x0": x0, "z0": z0, "step": step, "nx": nx, "nz": nz, "heights": heights}


def fit_obb(pts_2d):
    """Minimum-area oriented bounding box via PCA / convex-hull angle sweep."""
    arr = np.asarray(pts_2d, dtype=np.float64)
    if len(arr) < 3:
        return None
    best = None
    # Sample 36 orientations (every 5 deg) + edge orientations from convex hull
    angs = np.linspace(0.0, math.pi * 0.5, 36, endpoint=False)
    for ang in angs:
        ca, sa = math.cos(ang), math.sin(ang)
        u = arr[:, 0] * ca + arr[:, 1] * sa
        v = -arr[:, 0] * sa + arr[:, 1] * ca
        u0, u1 = float(u.min()), float(u.max())
        v0, v1 = float(v.min()), float(v.max())
        lu, lv = u1 - u0, v1 - v0
        area = lu * lv
        if best is None or area < best[0]:
            cu, cv = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = cu * ca - cv * sa
            cz = cu * sa + cv * ca
            best = (area, cx, cz, lu, lv, math.degrees(ang))
    return best


def extract_obbs_from_ts(ts, x0, x1, z0, z1):
    """Extract clean OBB records from raw FSB connected building meshes."""
    raw_bldgs = ts.extract_buildings(x0, x1, z0, z1)
    out = []
    for b in raw_bldgs:
        cx, cz = float(b["cx"]), float(b["cz"])
        if not (x0 <= cx <= x1 and z0 <= cz <= z1):
            continue
        verts = b.get("verts")
        if verts is not None and len(verts) >= 3:
            pts2 = [(float(v[0]), float(v[2])) for v in verts]
            ys = [float(v[1]) for v in verts]
            res = fit_obb(pts2)
            if not res:
                continue
            area, ocx, ocz, lu, lv, deg = res
            g = ts.height_at(ocx, ocz)
            h_max = max(0.0, max(ys) - g)
            # Estimate eave height as 75th percentile of upper vertices above ground
            y_hi = sorted([y - g for y in ys if y - g > 1.5])
            h_med = y_hi[int(len(y_hi) * 0.65)] if y_hi else h_max * 0.75
            out.append({
                "cx": round(ocx, 2), "cz": round(ocz, 2),
                "lu": round(lu, 2), "lv": round(lv, 2),
                "deg": round(deg, 2), "area": round(area, 1),
                "h_med": round(max(2.5, h_med), 2),
                "h_max": round(max(2.8, h_max), 2),
            })
        else:
            # Fallback to bounding box keys if present
            bx0, bx1 = b.get("minX", cx - 5), b.get("maxX", cx + 5)
            bz0, bz1 = b.get("minZ", cz - 5), b.get("maxZ", cz + 5)
            lu, lv = bx1 - bx0, bz1 - bz0
            g = ts.height_at(cx, cz)
            h_max = max(3.0, float(b.get("maxY", g + 8.0)) - g)
            out.append({
                "cx": round(cx, 2), "cz": round(cz, 2),
                "lu": round(lu, 2), "lv": round(lv, 2),
                "deg": 0.0, "area": round(lu * lv, 1),
                "h_med": round(h_max * 0.78, 2),
                "h_max": round(h_max, 2),
            })
    return out


def extract_roads_in_boxes(boxes):
    """Extract road polylines with exact node/intermediate elevations across bboxes."""
    out = {k: [] for k in boxes}
    for p in sorted(glob.glob(f"{MAP_DIR}/w/*.json.gz")):
        bn = os.path.basename(p).replace(".json.gz", "")
        cx_i, cz_i = map(int, bn.split("_"))
        wx_lo, wx_hi = (cx_i - 50) * 4000.0, (cx_i - 49) * 4000.0
        wz_lo, wz_hi = (cz_i - 50) * 4000.0, (cz_i - 49) * 4000.0
        matched = [k for k, (x0, x1, z0, z1) in boxes.items()
                   if not (wx_hi < x0 or wx_lo > x1 or wz_hi < z0 or wz_lo > z1)]
        if not matched:
            continue
        d = json.loads(gzip.open(p, "rt").read())
        nodes = {nid: nd for nid, nd in d.get("nodes", [])}
        for eid, e in d.get("edges", []):
            na, nb = nodes.get(e["a"]), nodes.get(e["b"])
            if not na or not nb:
                continue
            pts = [[round(na["x"], 2), round(na["y"], 2), round(na["z"], 2)]]
            # Handle optional intermediate geometry `q` (delta-encoded) or `p` (absolute)
            if e.get("q"):
                q = e["q"]
                # Verify format: list of [dx,dy,dz] or flat
                if isinstance(q[0], (list, tuple)):
                    cx_q, cy_q, cz_q = na["x"], na["y"], na["z"]
                    for dp in q:
                        if abs(dp[0]) > 500:
                            pts.append([round(dp[0], 2), round(dp[1], 2), round(dp[2], 2)])
                        else:
                            cx_q += dp[0]; cy_q += dp[1]; cz_q += dp[2]
                            pts.append([round(cx_q, 2), round(cy_q, 2), round(cz_q, 2)])
            for ip in e.get("p", []):
                if isinstance(ip, dict):
                    pts.append([round(ip["x"], 2), round(ip["y"], 2), round(ip["z"], 2)])
                elif isinstance(ip, (list, tuple)) and len(ip) >= 3:
                    pts.append([round(ip[0], 2), round(ip[1], 2), round(ip[2], 2)])
            pts.append([round(nb["x"], 2), round(nb["y"], 2), round(nb["z"], 2)])
            rec = {
                "id": eid, "name": e.get("n", ""), "ref": e.get("r", ""),
                "c": e.get("c", 0), "w": e.get("w", 6.0),
                "br": e.get("br", 0), "pts": pts,
            }
            for k in matched:
                x0, x1, z0, z1 = boxes[k]
                if any(x0 <= pt[0] <= x1 and z0 <= pt[2] <= z1 for pt in pts):
                    out[k].append(rec)
    return out


def extract_rails_in_bbox(x0, x1, z0, z1):
    rp = f"{MAP_DIR}/rails.json.gz"
    if not os.path.exists(rp):
        return []
    raw = json.loads(gzip.open(rp, "rt").read())
    tracks = raw.get("rails", raw.get("tracks", [])) if isinstance(raw, dict) else raw
    out = []
    for tr in tracks:
        p_flat = tr.get("p", [])
        if not p_flat or len(p_flat) < 6:
            continue
        norm = [[round(p_flat[i], 2), round(p_flat[i + 1], 2), round(p_flat[i + 2], 2)]
                for i in range(0, len(p_flat) - 2, 3)]
        if any(x0 <= p[0] <= x1 and z0 <= p[2] <= z1 for p in norm):
            out.append({"k": tr.get("k", 0), "pts": norm})
    return out


def fetch_esri_mosaic(lat, lon, zoom, grid_r, out_path):
    """Fetch (2*grid_r+1)x(2*grid_r+1) Esri World Imagery satellite tiles stitched into one PNG."""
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
                    from io import BytesIO
                    tile = Image.open(BytesIO(resp.read())).convert("RGB")
                    mosaic.paste(tile, ((dx + grid_r) * 256, (dy + grid_r) * 256))
            except Exception as ex:
                print(f"  [WARN] Esri tile ({xt+dx},{yt+dy}) failed: {ex}")
    mosaic.save(out_path)
    print(f"[SAT] Saved {out_path} ({mosaic.size[0]}x{mosaic.size[1]}, z={zoom}, center={lat:.5f},{lon:.5f})")


def fetch_wikimedia_photos(query, prefix, max_n=2):
    api = ("https://commons.wikimedia.org/w/api.php?action=query&generator=search"
           f"&gsrsearch={urllib.parse.quote(query)}&gsrnamespace=6&gsrlimit=6"
           "&prop=imageinfo&iiprop=url|mime&iiurlwidth=1280&format=json")
    req = urllib.request.Request(api, headers={"User-Agent": "DriveSimArchitect/1.0 (https://example.org)"})
    saved = 0
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            j = json.loads(resp.read().decode("utf-8"))
        pages = list(j.get("query", {}).get("pages", {}).values())
        for p in pages:
            if saved >= max_n:
                break
            ii = (p.get("imageinfo") or [{}])[0]
            mime = ii.get("mime", "")
            url = ii.get("thumburl") or ii.get("url")
            if not url or ("jpeg" not in mime and "png" not in mime):
                continue
            ext = ".jpg" if "jpeg" in mime else ".png"
            out_p = os.path.join(REF_DIR, f"{prefix}_{saved + 1}{ext}")
            r2 = urllib.request.Request(url, headers={"User-Agent": "DriveSimArchitect/1.0"})
            try:
                with urllib.request.urlopen(r2, timeout=15) as rimg:
                    open(out_p, "wb").write(rimg.read())
                saved += 1
                print(f"[WIKI] Saved {out_p} <- {p.get('title','')}")
            except Exception as ex2:
                print(f"  [WARN] Wiki download failed {url}: {ex2}")
    except Exception as ex:
        print(f"  [WARN] Wiki query failed ({query}): {ex}")


def main():
    zones = {
        "fuldatalbruecke":     (6250.0, 7350.0, -1300.0, -650.0),
        "lohfeldener_ruessel": (8300.0, 9650.0, -3450.0, -1750.0),
        "goethestern":         (4780.0, 5620.0, -7260.0, -6740.0),
    }

    # Collect required .fsb tiles
    tile_keys = set()
    for (x0, x1, z0, z1) in zones.values():
        ix0, ix1 = int(math.floor(x0 / 500.0)) + 400, int(math.floor(x1 / 500.0)) + 400
        iz0, iz1 = int(math.floor(z0 / 500.0)) + 400, int(math.floor(z1 / 500.0)) + 400
        for ix in range(ix0 - 1, ix1 + 2):
            for iz in range(iz0 - 1, iz1 + 2):
                tile_keys.add((ix, iz))
    print(f"Loading {len(tile_keys)} .fsb tiles...")
    ts = TerrainSampler(sorted(tile_keys))
    print(f"Loaded {len(ts.tiles)} valid .fsb tiles.")

    # 1. Extract terrain grids
    grids = {k: extract_grid(ts, *bb, step=5.0) for k, bb in zones.items()}
    with open(os.path.join(OUT_DIR, "wave12_terrain_grids.json"), "w") as f:
        json.dump(grids, f)
    print("[GRID] Saved wave12_terrain_grids.json")

    # 2. Extract HVBG LoD2 OBBs
    obbs = {k: extract_obbs_from_ts(ts, *bb) for k, bb in zones.items()}
    for k, lst in obbs.items():
        print(f"[OBB] {k:22s}: {len(lst)} buildings")
    with open(os.path.join(OUT_DIR, "wave12_obbs.json"), "w") as f:
        json.dump(obbs, f)

    # 3. Extract roads + Goethestern tram rails
    roads = extract_roads_in_boxes(zones)
    rails_gs = extract_rails_in_bbox(*zones["goethestern"])
    for k, lst in roads.items():
        print(f"[ROAD] {k:22s}: {len(lst)} edges")
    print(f"[RAIL] goethestern           : {len(rails_gs)} tracks")
    with open(os.path.join(OUT_DIR, "wave12_roads_rails.json"), "w") as f:
        json.dump({"roads": roads, "rails_goethestern": rails_gs}, f)

    # 4. Print exact lat/lon of our 3 hero anchors & download Esri satellite + Wikimedia photos
    sat_targets = [
        ("01_sat_fuldatalbruecke_z17.png", 6800.0, -870.0, 17, 2),
        ("02_sat_lohfeldener_ruessel_z17.png", 8720.0, -2120.0, 17, 2),
        ("03_sat_raststaette_kassel_z17.png", 9300.0, -3150.0, 17, 2),
        ("04_sat_goethestern_z18.png", 5060.0, -7010.0, 18, 2),
    ]
    for fn, wx, wz, zm, gr in sat_targets:
        lat, lon = utm32_to_ll(wx, wz)
        print(f"[LL] {fn}: ({wx}, {wz}) -> lat={lat:.5f}, lon={lon:.5f}")
        fetch_esri_mosaic(lat, lon, zm, gr, os.path.join(REF_DIR, fn))

    fetch_wikimedia_photos("Fuldatalbruecke Bergshausen", "05_wiki_fuldatalbruecke", 2)
    fetch_wikimedia_photos("Autohof Lohfeldener Ruessel OR Raststaette Kassel", "06_wiki_autohof_kassel", 2)
    fetch_wikimedia_photos("Goethestern Kassel OR Adventskirche Kassel", "07_wiki_goethestern", 2)


if __name__ == "__main__":
    main()
