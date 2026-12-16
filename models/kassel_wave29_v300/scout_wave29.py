#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Phase A Scout for Wave 29 (Schwalm-Eder Water Fortress, Volcanic Castle Peak & Historic Saltworks):
  1. Schwalmstadt-Ziegenhain 16th-c. Water Fortress (Wasserfestung Ziegenhain, tile 377_475)
  2. Felsberg 11th-c. Volcanic Basalt Peak Felsburg & Butterfassturm (tile 403_426)
  3. Bad Sooden-Allendorf Historic Gradierwerk & Werra Fachwerk Spa Town (tile 479_395)

Extracts exact native 5m .fsb terrain grids, individual HVBG LoD2 OBBs, road polylines,
OSM named landmarks, Esri zoom-18 satellite mosaics & Wikimedia Commons photos.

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
OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave29_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave29_refs"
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


def ll_to_utm32_wxz(lat_deg, lon_deg):
    a = 6378137.0; f = 1.0 / 298.257223563; e2 = f * (2.0 - f); ep2 = e2 / (1.0 - e2); k0 = 0.9996
    lat = math.radians(lat_deg); lon = math.radians(lon_deg); lon0 = math.radians(9.0)
    N = a / math.sqrt(1.0 - e2 * math.sin(lat)**2)
    T = math.tan(lat)**2; C = ep2 * math.cos(lat)**2; A = math.cos(lat) * (lon - lon0)
    M = a * ((1 - e2/4 - 3*e2**2/64 - 5*e2**3/256)*lat
             - (3*e2/8 + 3*e2**2/32 + 45*e2**3/1024)*math.sin(2*lat)
             + (15*e2**2/256 + 45*e2**3/1024)*math.sin(4*lat)
             - (35*e2**3/3072)*math.sin(6*lat))
    E = 500000.0 + k0 * N * (A + (1 - T + C)*A**3/6 + (5 - 18*T + T**2 + 72*C - 58*ep2)*A**5/120)
    N_utm = k0 * (M + N * math.tan(lat) * (A**2/2 + (5 - T + 9*C + 4*C**2)*A**4/24
                                           + (61 - 58*T + T**2 + 600*C - 330*ep2)*A**6/720))
    return E - 528000.0, 5678000.0 - N_utm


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


def query_osm_named(lat, lon, radius_m=550):
    q = f"""[out:json][timeout:18];
(
  nwr(around:{radius_m},{lat},{lon})["name"]["historic"];
  nwr(around:{radius_m},{lat},{lon})["name"]["building"];
  nwr(around:{radius_m},{lat},{lon})["name"]["amenity"~"place_of_worship|townhall|museum"];
  nwr(around:{radius_m},{lat},{lon})["man_made"="graduation_tower"];
  nwr(around:{radius_m},{lat},{lon})["name"~"Gradierwerk|Schloss|Festung|Kirche|Rathaus|Felsburg|Tor|Museum|Paradeplatz",i];
);
out center tags;"""
    url = "https://overpass-api.de/api/interpreter"
    req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode("utf-8"),
                                 headers={"User-Agent": "DriveSimArchitect/1.0"})
    try:
        j = json.loads(urllib.request.urlopen(req, timeout=22).read().decode("utf-8"))
        res = []
        seen = set()
        for el in j.get("elements", []):
            tags = el.get("tags", {})
            nm = tags.get("name", "") or tags.get("man_made", "") or tags.get("historic", "")
            lat_e = el.get("lat") or (el.get("center") or {}).get("lat")
            lon_e = el.get("lon") or (el.get("center") or {}).get("lon")
            if lat_e is None or lon_e is None:
                continue
            wx, wz = ll_to_utm32_wxz(lat_e, lon_e)
            key = (nm, round(wx, -1), round(wz, -1))
            if key in seen:
                continue
            seen.add(key)
            res.append({"name": nm, "wx": round(wx, 1), "wz": round(wz, 1),
                        "historic": tags.get("historic", ""), "building": tags.get("building", ""),
                        "amenity": tags.get("amenity", ""), "man_made": tags.get("man_made", "")})
        return res
    except Exception as ex:
        print(f"  [WARN] Overpass failed: {ex}")
        return []


def main():
    # Exact centers verified from geographic coordinates + tile IDs:
    # 1. Ziegenhain Water Fortress: 50.9125, 9.2368
    # 2. Felsberg Felsburg Peak:    51.1355, 9.4235
    # 3. Bad Sooden-Allendorf Gradierwerk & Sooden/Allendorf: 51.2712, 9.9725
    seeds = {
        "ziegenhain": (50.9125, 9.2368),
        "felsberg":   (51.1355, 9.4235),
        "bsa":        (51.2715, 9.9740),
    }
    zones = {}
    for k, (la, lo) in seeds.items():
        wx, wz = ll_to_utm32_wxz(la, lo)
        half = 650.0 if k == "bsa" else 550.0
        zones[k] = (round(wx - half, -1), round(wx + half, -1), round(wz - half, -1), round(wz + half, -1))
        print(f"[SEED] {k:12s}: ({la:.4f}, {lo:.4f}) -> wx={wx:.1f}, wz={wz:.1f}, box={zones[k]}")

    lm = json.load(open("/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"))["buildings"]
    for k, (x0, x1, z0, z1) in zones.items():
        cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        near = [(round(math.hypot(b["x"] - cx, b["z"] - cz), 1), b["id"]) for b in lm if math.hypot(b["x"] - cx, b["z"] - cz) < 5000.0]
        print(f"[NEAR-CHECK] {k:12s}: {len(near)} landmarks within 5.0 km -> {near[:5]}")

    tile_keys = set()
    for (x0, x1, z0, z1) in zones.values():
        ix0, ix1 = int(math.floor(x0 / 500.0)) + 400, int(math.floor(x1 / 500.0)) + 400
        iz0, iz1 = int(math.floor(z0 / 500.0)) + 400, int(math.floor(z1 / 500.0)) + 400
        for ix in range(ix0 - 1, ix1 + 2):
            for iz in range(iz0 - 1, iz1 + 2):
                tile_keys.add((ix, iz))
    ts = TerrainSampler(sorted(tile_keys))
    print(f"Loaded {len(ts.tiles)} .fsb tiles for Wave 29.")

    grids = {k: extract_grid(ts, *bb, step=5.0) for k, bb in zones.items()}
    with open(os.path.join(OUT_DIR, "wave29_terrain_grids.json"), "w") as f:
        json.dump(grids, f)

    for k, g in grids.items():
        flat = [v for row in g["heights"] for v in row]
        print(f"[TERRAIN] {k:12s}: minY={min(flat):.1f}m, maxY={max(flat):.1f}m, delta={max(flat)-min(flat):.1f}m")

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

    with open(os.path.join(OUT_DIR, "wave29_obbs.json"), "w") as f:
        json.dump(obbs, f)
    for k, lst in obbs.items():
        tall = sorted(lst, key=lambda o: o["h_max"], reverse=True)[:10]
        big = sorted(lst, key=lambda o: o["area"], reverse=True)[:8]
        print(f"\n[OBBS] {k:12s}: {len(lst)} total")
        print("  TALLEST:", [(o["cx"], o["cz"], o["lu"], o["lv"], o["deg"], o["y_gnd"], o["h_max"]) for o in tall[:8]])
        print("  LARGEST:", [(o["cx"], o["cz"], o["lu"], o["lv"], o["deg"], o["y_gnd"], o["h_max"]) for o in big[:6]])

    roads = extract_roads_in_boxes(zones)
    with open(os.path.join(OUT_DIR, "wave29_roads_rails.json"), "w") as f:
        json.dump({"roads": roads}, f)
    for k, rlist in roads.items():
        names = sorted({r["name"] for r in rlist if r["name"]})
        print(f"[ROADS] {k:12s}: {len(rlist)} edges | sample names={names[:12]}")

    # Query OSM named landmarks for exact ground-truth placement!
    osm_all = {}
    for k, (la, lo) in seeds.items():
        items = query_osm_named(la, lo, radius_m=620 if k == "bsa" else 500)
        osm_all[k] = items
        print(f"\n[OSM] {k:12s}: {len(items)} named features")
        for it in items[:25]:
            print(f"  {it['name']:42s} wx={it['wx']:8.1f} wz={it['wz']:8.1f} [{it['historic']}|{it['building']}|{it['amenity']}|{it['man_made']}]")
    with open(os.path.join(OUT_DIR, "wave29_osm.json"), "w") as f:
        json.dump(osm_all, f, indent=2)

    # Fetch Esri zoom-18 satellite mosaics
    fetch_esri_mosaic(50.9125, 9.2368, 18, 2, os.path.join(REF_DIR, "01_sat_ziegenhain_z18.png"))
    fetch_esri_mosaic(51.1355, 9.4235, 18, 2, os.path.join(REF_DIR, "02_sat_felsberg_felsburg_z18.png"))
    fetch_esri_mosaic(51.2712, 9.9720, 18, 2, os.path.join(REF_DIR, "03_sat_bsa_gradierwerk_z18.png"))

    # Fetch Wikimedia Commons architectural photos
    fetch_wiki("Schloss Ziegenhain Wasserfestung", "04_wiki_ziegenhain_schloss", 2)
    fetch_wiki("Schlosskirche Ziegenhain Paradeplatz", "04_wiki_ziegenhain_kirche", 2)
    fetch_wiki("Felsburg Felsberg Hessen Butterfassturm", "05_wiki_felsburg", 3)
    fetch_wiki("Gradierwerk Bad Sooden-Allendorf", "06_wiki_bsa_gradierwerk", 2)
    fetch_wiki("Soeder Tor St. Crucis Bad Sooden-Allendorf", "06_wiki_bsa_town", 2)
    print("\n=== WAVE 29 PHASE A SCOUT COMPLETE ===")


if __name__ == "__main__":
    main()
