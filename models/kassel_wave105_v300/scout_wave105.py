#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Phase A Scout for Wave 105 (4 Wide-Open Uncovered Hesse Mega-Tiles, 109-110 KB, 3.44-5.25 km clear):
  1. tile 313_461 (wx~-43250, wz~ 30750, 110 KB, 3.55 km clear — Burgwald / Rosenthal)
  2. tile 458_430 (wx~ 29250, wz~ 15250, 110 KB, 5.25 km clear — Waldkappel / Spangenberg / Sontra)
  3. tile 329_444 (wx~-35250, wz~ 22250, 109 KB, 3.44 km clear — Frankenberg / Frankenau / Haina)
  4. tile 320_418 (wx~-39750, wz~  9250, 109 KB, 3.75 km clear — Lichtenfels / Voehl)

Decodes native 5m .fsb DGM1 terrain + HVBG OBBs + struct_pos, reverse-geocodes village & church via Nominatim,
checks Commons GPS EXIF, verifies >= 3 km clearance in landmarks.json, fetches Esri z18 sat + Wikimedia photos. Zero Cyrillic.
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

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave105_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave105_refs"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(REF_DIR, exist_ok=True)
UA = {"User-Agent": "DriveSimArchitect/1.0 (https://example.org)"}


def fetch_json(url):
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=18).read().decode("utf-8"))


def nom_reverse(lat, lon):
    time.sleep(1.0)
    url = f"https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat={lat:.6f}&lon={lon:.6f}&zoom=17"
    try:
        d = fetch_json(url)
        return d.get("display_name", ""), d.get("address", {})
    except Exception as e:
        return f"ERR: {e}", {}


def nom_search(q, limit=4):
    time.sleep(1.0)
    url = "https://nominatim.openstreetmap.org/search?format=json&limit=" + str(limit) + "&q=" + urllib.parse.quote(q)
    try:
        return fetch_json(url)
    except Exception as e:
        print(f"  [WARN] nom_search({q}): {e}")
        return []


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
                raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=14).read()
                tile = Image.open(BytesIO(raw)).convert("RGB")
                canvas.paste(tile, ((dx + grid_r) * 256, (dy + grid_r) * 256))
            except Exception as e:
                print(f"  [WARN] Esri tile ({dx},{dy}): {e}")
    canvas.save(out_png)
    print(f"[SAT] Saved {out_png}")


def wxz_to_ll_approx(wx, wz, seed_ll):
    la, lo = seed_ll
    for _ in range(8):
        x0, z0 = ll_to_utm32_wxz(la, lo)
        xla, zla = ll_to_utm32_wxz(la + 1e-4, lo)
        xlo, zlo = ll_to_utm32_wxz(la, lo + 1e-4)
        J = np.array([[(xla - x0) / 1e-4, (xlo - x0) / 1e-4],
                      [(zla - z0) / 1e-4, (zlo - z0) / 1e-4]])
        dl = np.linalg.solve(J, np.array([wx - x0, wz - z0]))
        la += float(dl[0]); lo += float(dl[1])
    return la, lo


def scout_wiki_and_commons(village, muni, out_prefix):
    if not village:
        return
    for art in [f"{village} ({muni})", village] if muni else [village]:
        try:
            u = "https://de.wikipedia.org/w/api.php?action=query&prop=images|extracts&explaintext=1&exchars=1600&imlimit=20&titles=" + urllib.parse.quote(art) + "&format=json"
            d = fetch_json(u)
            found = False
            for pg in d.get("query", {}).get("pages", {}).values():
                if "missing" in pg:
                    continue
                ext = pg.get("extract", "")
                if "begriffsklärung" in ext.lower() or "steht für:" in ext.lower():
                    continue
                found = True
                imgs = [im["title"] for im in pg.get("images", []) if im["title"].lower().endswith((".jpg", ".jpeg", ".png"))]
                print(f"  [DEWIKI] {pg.get('title')} | imgs={imgs[:10]}")
                for ln in ext.splitlines():
                    if any(k in ln.lower() for k in ("kirche", "turm", "haube", "fachwerk", "erbaut", "jahrhundert", "schloss", "burg", "kapelle")):
                        print(f"    {ln[:220]}")
            if found:
                break
        except Exception as e:
            print(f"  [WARN] dewiki({art}): {e}")

    for q in [f"{village} {muni} Kirche", f"{village} Kirche", f"{village} {muni}", village]:
        try:
            u = "https://commons.wikimedia.org/w/api.php?action=query&list=search&srnamespace=6&srlimit=10&format=json&srsearch=" + urllib.parse.quote(q)
            hits = [x["title"] for x in fetch_json(u).get("query", {}).get("search", []) if x["title"].lower().endswith((".jpg", ".jpeg", ".png"))]
            if hits:
                print(f"  [COMMONS] '{q}': {hits[:8]}")
                good = [h for h in hits if not any(bad in h.lower() for bad in ("innen", "altar", "orgel", "empore", "tafel", "grab", "karte", "map", "wappen", "logo", "epitaph"))]
                for j, title in enumerate((good or hits)[:2], 1):
                    u2 = "https://commons.wikimedia.org/w/api.php?action=query&titles=" + urllib.parse.quote(title) + "&prop=imageinfo&iiprop=url|extmetadata&iiurlwidth=1280&format=json"
                    d2 = fetch_json(u2)
                    for pg in d2.get("query", {}).get("pages", {}).values():
                        ii = pg.get("imageinfo", [])
                        if ii:
                            em = ii[0].get("extmetadata", {})
                            if "GPSLatitude" in em:
                                ela, elo = float(em["GPSLatitude"]["value"]), float(em["GPSLongitude"]["value"])
                                ewx, ewz = ll_to_utm32_wxz(ela, elo)
                                print(f"  [EXIF] {title}: ({ela:.5f}, {elo:.5f}) -> wx={ewx:8.1f}, wz={ewz:8.1f}")
                            iu = ii[0].get("thumburl") or ii[0].get("url")
                            raw = urllib.request.urlopen(urllib.request.Request(iu, headers=UA), timeout=20).read()
                            out_p = f"{out_prefix}_{j}.jpg"
                            open(out_p, "wb").write(raw)
                            print(f"  [DL] {out_p} ({len(raw)//1024} KB) <- {title}")
                break
        except Exception as e:
            print(f"  [WARN] commons({q}): {e}")


if __name__ == "__main__":
    seeds = {
        "sec1": (50.9770, 8.7810, -43250.0, 30750.0),
        "sec2": (51.1160, 9.8190,  29250.0, 15250.0),
        "sec3": (51.0530, 8.8950, -35250.0, 22250.0),
        "sec4": (51.1700, 8.8310, -39750.0,  9250.0),
    }

    print("=== WAVE 105 TILE CENTER REVERSE GEOCODE ===")
    villages = {}
    munis = {}
    for k, (la, lo, wx, wz) in seeds.items():
        rla, rlo = wxz_to_ll_approx(wx, wz, (la, lo))
        dn, addr = nom_reverse(rla, rlo)
        v = addr.get("village") or addr.get("suburb") or addr.get("hamlet") or addr.get("town") or addr.get("municipality") or ""
        m = addr.get("municipality") or addr.get("town") or addr.get("city") or ""
        villages[k] = v
        munis[k] = m
        print(f"  {k}: ({wx:8.0f}, {wz:7.0f}) -> ({rla:.5f}, {rlo:.5f}) | v={v} | m={m} | {dn[:95]}")

    zones = {k: (wx - 600.0, wx + 600.0, wz - 600.0, wz + 600.0) for k, (_, _, wx, wz) in seeds.items()}

    tile_keys = set()
    for (x0, x1, z0, z1) in zones.values():
        ix0, ix1 = int(math.floor(x0 / 500.0)) + 400, int(math.floor(x1 / 500.0)) + 400
        iz0, iz1 = int(math.floor(z0 / 500.0)) + 400, int(math.floor(z1 / 500.0)) + 400
        for ix in range(ix0 - 1, ix1 + 2):
            for iz in range(iz0 - 1, iz1 + 2):
                tile_keys.add((ix, iz))
    ts = TerrainSampler(sorted(tile_keys))
    print(f"\nLoaded {len(ts.tiles)} .fsb tiles for Wave 105.")

    grids = {k: extract_grid(ts, *bb, step=5.0) for k, bb in zones.items()}
    json.dump(grids, open(os.path.join(OUT_DIR, "wave105_terrain_grids.json"), "w"))

    obbs = {k: [] for k in zones}
    struct_counts = {k: 0 for k in zones}
    for (ix, iz), t in ts.tiles.items():
        hdr, payload, secs = t["hdr"], t["payload"], t["secs"]
        cx_t, cz_t = float(hdr["cx"]), float(hdr["cz"])
        y_base = float(hdr.get("yBase", 0.0))
        if "struct_pos" in secs:
            sp = decode_section(payload, secs["struct_pos"]).reshape((-1, 3)).astype(np.float64)
            if len(sp) > 0:
                sxs = cx_t + sp[:, 0] * 0.02
                szs = cz_t + sp[:, 2] * 0.02
                for k, (x0, x1, z0, z1) in zones.items():
                    struct_counts[k] += int(np.sum((sxs >= x0) & (sxs <= x1) & (szs >= z0) & (szs <= z1)))
        if "collQ" not in secs or "collCnt" not in secs:
            continue
        cq = decode_section(payload, secs["collQ"]).reshape((-1, 2)).astype(np.float64)
        cc = decode_section(payload, secs["collCnt"]).astype(np.int64)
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

    json.dump(obbs, open(os.path.join(OUT_DIR, "wave105_obbs.json"), "w"))

    lm = json.load(open("/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"))["buildings"]
    for idx, (k, lst) in enumerate(obbs.items(), 1):
        top = sorted(lst, key=lambda x: -x["h_max"])[:10]
        print(f"\n=== {k.upper()} (total={len(lst)}, struct_verts={struct_counts[k]}) TALLEST ===")
        for o in top:
            print(f"    ({o['cx']:8.1f}, {o['cz']:8.1f}) {o['lu']:5.1f}x{o['lv']:5.1f} deg={o['deg']:6.1f} gy={o['y_gnd']:5.1f} h={o['h_max']:5.1f} area={o['area']:5.0f}")
        if top:
            t0 = top[0]
            la, lo = wxz_to_ll_approx(t0["cx"], t0["cz"], seeds[k][:2])
            dn, addr = nom_reverse(la, lo)
            v = addr.get("village") or addr.get("suburb") or addr.get("hamlet") or addr.get("town") or villages[k]
            m = addr.get("municipality") or addr.get("town") or addr.get("city") or munis[k]
            print(f"  >> TALLEST REVERSE: ({la:.5f}, {lo:.5f}) | v={v} | m={m} | {dn[:95]}")
            ch_hits = nom_search(f"Kirche {v} {m}", limit=3)
            if not ch_hits:
                ch_hits = nom_search(f"Kirche {v} Hessen", limit=3)
            for ch in ch_hits:
                cwx, cwz = ll_to_utm32_wxz(float(ch["lat"]), float(ch["lon"]))
                print(f"  >> NOM CHURCH: ({float(ch['lat']):.5f}, {float(ch['lon']):.5f}) wx={cwx:8.1f}, wz={cwz:8.1f} | {ch['display_name'][:80]}")
            fetch_esri_sat(la, lo, os.path.join(REF_DIR, f"0{idx}_sat_{k}_z18.png"), zoom=18, grid_r=1)
            scout_wiki_and_commons(v, m, os.path.join(REF_DIR, f"0{idx+4}_wiki_{k}"))
            near = []
            for b in lm:
                ms = ([b["mask"]] if isinstance(b.get("mask"), dict) else []) + [m for m in b.get("masks", []) if isinstance(m, dict)]
                for m_box in ms:
                    d = math.hypot(0.5 * (m_box["minX"] + m_box["maxX"]) - t0["cx"], 0.5 * (m_box["minZ"] + m_box["maxZ"]) - t0["cz"])
                    if d < 6500.0:
                        near.append((round(d, 0), b.get("id")))
            near.sort()
            print(f"  >> NEAREST LANDMARKS (<6.5km): {near[:4]}")
    print("\n=== WAVE 105 TILE SCOUT COMPLETE ===")
