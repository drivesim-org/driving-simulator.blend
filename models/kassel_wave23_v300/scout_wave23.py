#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Phase A Scout for Wave 23 (Lake Edersee Monumental Dam & Hilltop Castles):
  1. Edertalsperre 1914 Masonry Gravity Dam & Kraftwerk Hemfurth (wx~-23876, wz~7657)
  2. Schloss Waldeck & Historic Cliffside Town above Lake Edersee (wx~-23988, wz~5399)
  3. Bad Wildungen Baroque Schloss Friedrichstein & Alt-Wildungen (wx~-19600, wz~14844)

Extracts exact native 5m .fsb terrain grids, individual HVBG LoD2 collQ/collCnt OBBs,
road polylines (w/*.json.gz), Esri zoom-18 satellite mosaics & Wikimedia Commons photos.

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
from io import BytesIO
from PIL import Image

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300")
from extract_niederzwehren_data import TerrainSampler, decode_section

MAP_DIR = "/home/user/driving-simulator/public/map"
OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave23_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave23_refs"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(REF_DIR, exist_ok=True)


def utm32_to_ll(wx, wz):
    E = wx + 528000.0
    N = 5678000.0 - wz
    a = 6378137.0; f = 1.0 / 298.257223563; e2 = f * (2.0 - f); ep2 = e2 / (1.0 - e2); k0 = 0.9996
    x = E - 500000.0; M = N / k0
    mu = M / (a * (1.0 - e2 / 4.0 - 3.0 * e2**2 / 64.0 - 5.0 * e2**3 / 256.0))
    e1 = (1.0 - math.sqrt(1.0 - e2)) / (1.0 + math.sqrt(1.0 - e2))
    phi1 = (mu + (3.0 * e1 / 2.0 - 27.0 * e1**3 / 32.0) * math.sin(2.0 * mu)
            + (21.0 * e1**2 / 16.0 - 55.0 * e1**4 / 32.0) * math.sin(4.0 * mu)
            + (151.0 * e1**3 / 96.0) * math.sin(6.0 * mu))
    N1 = a / math.sqrt(1.0 - e2 * math.sin(phi1)**2)
    T1 = math.tan(phi1)**2; C1 = ep2 * math.cos(phi1)**2
    R1 = a * (1.0 - e2) / ((1.0 - e2 * math.sin(phi1)**2)**1.5)
    D = x / (N1 * k0)
    lat = phi1 - (N1 * math.tan(phi1) / R1) * (
        D**2 / 2.0 - (5.0 + 3.0 * T1 + 10.0 * C1 - 4.0 * C1**2 - 9.0 * ep2) * D**4 / 24.0
        + (61.0 + 90.0 * T1 + 298.0 * C1 + 45.0 * T1**2 - 252.0 * ep2 - 3.0 * C1**2) * D**6 / 720.0)
    lon = math.radians(9.0) + (
        D - (1.0 + 2.0 * T1 + C1) * D**3 / 6.0
        + (5.0 - 2.0 * C1 + 28.0 * T1 - 3.0 * C1**2 + 8.0 * ep2 + 24.0 * T1**2) * D**5 / 120.0) / math.cos(phi1)
    return math.degrees(lat), math.degrees(lon)


def fit_obb_poly(pts):
    arr = np.asarray(pts, dtype=np.float64)
    n = len(arr)
    angs = []
    for i in range(n):
        dx = arr[(i + 1) % n, 0] - arr[i, 0]
        dz = arr[(i + 1) % n, 1] - arr[i, 1]
        if dx * dx + dz * dz > 0.25:
            angs.append(math.atan2(dz, dx))
    if not angs:
        angs = [0.0]
    best = None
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
            best = (area, cu * ca - cv * sa, cu * sa + cv * ca, lu, lv, math.degrees(ang))
    return best


def extract_grid(ts, x0, x1, z0, z1, step=5.0):
    nx = int(round((x1 - x0) / step)) + 1
    nz = int(round((z1 - z0) / step)) + 1
    heights = [[round(ts.height_at(x0 + i * step, z0 + j * step), 2) for i in range(nx)] for j in range(nz)]
    return {"x0": x0, "z0": z0, "step": step, "nx": nx, "nz": nz, "heights": heights}


def extract_roads_in_boxes(boxes):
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
            if e.get("q") and isinstance(e["q"][0], (list, tuple)):
                cx_q, cy_q, cz_q = na["x"], na["y"], na["z"]
                for dp in e["q"]:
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
            rec = {"id": eid, "name": e.get("n", ""), "ref": e.get("r", ""), "c": e.get("c", 0), "w": e.get("w", 6.0), "pts": pts}
            for k in matched:
                x0, x1, z0, z1 = boxes[k]
                if any(x0 <= pt[0] <= x1 and z0 <= pt[2] <= z1 for pt in pts):
                    out[k].append(rec)
    return out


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
    zones = {
        "edertalsperre": (-24300.0, -23400.0,  7200.0,  8150.0),
        "waldeck":       (-24450.0, -23500.0,  4950.0,  5900.0),
        "friedrichstein":(-20050.0, -19150.0, 14400.0, 15300.0),
    }

    # Verify 0 nearby landmarks in landmarks.json
    lm = json.load(open("/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"))["buildings"]
    for k, (x0, x1, z0, z1) in zones.items():
        cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        near = [(math.hypot(b["x"] - cx, b["z"] - cz), b["id"]) for b in lm if math.hypot(b["x"] - cx, b["z"] - cz) < 3500.0]
        print(f"[NEAR-CHECK] {k:16s}: {len(near)} landmarks within 3.5 km -> {near[:4]}")

    tile_keys = set()
    for (x0, x1, z0, z1) in zones.values():
        ix0, ix1 = int(math.floor(x0 / 500.0)) + 400, int(math.floor(x1 / 500.0)) + 400
        iz0, iz1 = int(math.floor(z0 / 500.0)) + 400, int(math.floor(z1 / 500.0)) + 400
        for ix in range(ix0 - 1, ix1 + 2):
            for iz in range(iz0 - 1, iz1 + 2):
                tile_keys.add((ix, iz))
    ts = TerrainSampler(sorted(tile_keys))
    print(f"Loaded {len(ts.tiles)} .fsb tiles for Wave 23.")

    grids = {k: extract_grid(ts, *bb, step=5.0) for k, bb in zones.items()}
    with open(os.path.join(OUT_DIR, "wave23_terrain_grids.json"), "w") as f:
        json.dump(grids, f)

    # Print elevation ranges to verify cliffs & valley depths!
    for k, g in grids.items():
        flat = [v for row in g["heights"] for v in row]
        print(f"[TERRAIN] {k:16s}: minY={min(flat):.1f}m, maxY={max(flat):.1f}m, delta={max(flat)-min(flat):.1f}m")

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
                    h_med = float(np.percentile(ys, 70))
            rec = {
                "cx": round(ocx, 2), "cz": round(ocz, 2),
                "lu": round(lu, 2), "lv": round(lv, 2), "deg": round(deg, 2),
                "area": round(area, 1),
                "y_gnd": round(g_y, 2),
                "h_med": round(max(2.6, min(65.0, h_med)), 2),
                "h_max": round(max(3.0, min(72.0, h_max)), 2),
            }
            for k in matched:
                obbs[k].append(rec)

    for k, lst in obbs.items():
        print(f"\n=== {k.upper()} OBBs (total={len(lst)}) — Tallest 10 + Largest 8 ===")
        for b in sorted(lst, key=lambda x: -x["h_max"])[:10]:
            print(f"  TALL cx={b['cx']:8.1f} cz={b['cz']:8.1f} lu={b['lu']:5.1f} lv={b['lv']:4.1f} deg={b['deg']:6.1f} y={b['y_gnd']:5.1f} h={b['h_med']:4.1f}/{b['h_max']:4.1f} area={b['area']:6.1f}")
        for b in sorted(lst, key=lambda x: -x["area"])[:8]:
            print(f"  BIG  cx={b['cx']:8.1f} cz={b['cz']:8.1f} lu={b['lu']:5.1f} lv={b['lv']:4.1f} deg={b['deg']:6.1f} y={b['y_gnd']:5.1f} h={b['h_med']:4.1f}/{b['h_max']:4.1f} area={b['area']:6.1f}")
    with open(os.path.join(OUT_DIR, "wave23_obbs.json"), "w") as f:
        json.dump(obbs, f)

    roads = extract_roads_in_boxes(zones)
    for k in zones:
        names = sorted({r["name"] for r in roads[k] if r["name"]})
        print(f"[ROADS] {k:14s}: {len(roads[k])} roads | streets: {names[:16]}")
    with open(os.path.join(OUT_DIR, "wave23_roads_rails.json"), "w") as f:
        json.dump({"roads": roads, "rails": {k: [] for k in zones}}, f)

    for fn, wx, wz in [
        ("01_sat_edertalsperre_z18.png",  -23876.0,  7657.0),
        ("02_sat_waldeck_z18.png",        -23988.0,  5399.0),
        ("03_sat_friedrichstein_z18.png", -19600.0, 14844.0),
    ]:
        lat, lon = utm32_to_ll(wx, wz)
        fetch_esri_mosaic(lat, lon, 18, 2, os.path.join(REF_DIR, fn))

    fetch_wiki("Edertalsperre Sperrmauer", "04_wiki_edertalsperre", 3)
    fetch_wiki("Schloss Waldeck Edersee", "05_wiki_waldeck", 3)
    fetch_wiki("Schloss Friedrichstein Bad Wildungen", "06_wiki_friedrichstein", 3)


if __name__ == "__main__":
    main()
