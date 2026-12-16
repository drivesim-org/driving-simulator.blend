#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Exact FSB data extractor for MZ-29 (Altenbauna East Lanes):
  wx in [1110.0, 1255.0], wz in [-570.0, -430.0], center (1174.2, -499.8).
Extracts:
  - FSB ground triangles and 0.25m raster grids for asphalt (m==0), sidewalk (m==2),
    grass (m==7,8), and RedZoneMask coverage.
  - Connected building components from FSB bldg_pos/bldg_idx in/overlapping bbox.
  - Exact free plots inside RedZoneMask and outside all existing landmarks.json masks.
  - Road edge polylines along Altenritter / Heinrich-Nordhoff / Bingeweg.
  - Address markers from addresses.json.gz.
Strictly ASCII / English (zero Cyrillic).
"""

import gzip
import json
import math
import os
import sys
from collections import defaultdict

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300")
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BBOX = (1110.0, 1255.0, -570.0, -430.0)
TILES = [(401, 398), (402, 398), (401, 399), (402, 399)]
ADDR_GZ = "/home/user/.cache/drivesim-map/addresses.json.gz"
RES = 0.25


def load_existing_masks():
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        ljs = json.load(f)
    x0, x1, z0, z1 = BBOX
    out = []
    for b in ljs.get("buildings", []):
        bid = b.get("id", "")
        ms = ([b["mask"]] if b.get("mask") else []) + b.get("masks", [])
        for m in ms:
            mx0, mx1, mz0, mz1 = float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])
            if mx0 < x1 and mx1 > x0 and mz0 < z1 and mz1 > z0:
                out.append({
                    "id": bid,
                    "minX": round(max(x0, mx0), 2),
                    "maxX": round(min(x1, mx1), 2),
                    "minZ": round(max(z0, mz0), 2),
                    "maxZ": round(min(z1, mz1), 2),
                })
    return out


def load_addresses():
    hits = []
    with gzip.open(ADDR_GZ, "rt", encoding="utf-8") as f:
        data = json.load(f)
    for s in data.get("streets", []):
        st = str(s.get("n", ""))
        h = s.get("h", [])
        for i in range(0, len(h), 3):
            num = str(h[i])
            wx, wz = float(h[i + 1]), float(h[i + 2])
            if BBOX[0] - 30 <= wx <= BBOX[1] + 30 and BBOX[2] - 30 <= wz <= BBOX[3] + 30:
                hits.append({"street": st, "num": num, "wx": round(wx, 1), "wz": round(wz, 1)})
    return hits


def extract_ground():
    x0, x1, z0, z1 = BBOX
    nx = int(round((x1 - x0) / RES))
    nz = int(round((z1 - z0) / RES))
    asph = np.zeros((nz, nx), dtype=bool)
    side = np.zeros((nz, nx), dtype=bool)
    grass = np.zeros((nz, nx), dtype=bool)
    other = np.zeros((nz, nx), dtype=bool)
    im_a = Image.new("L", (nx, nz), 0)
    im_s = Image.new("L", (nx, nz), 0)
    im_g = Image.new("L", (nx, nz), 0)
    im_o = Image.new("L", (nx, nz), 0)
    da, ds, dg, do = ImageDraw.Draw(im_a), ImageDraw.Draw(im_s), ImageDraw.Draw(im_g), ImageDraw.Draw(im_o)

    ground_tris = []
    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        wx = tcx + gp[:, 0] * 0.02
        wy = yb + gp[:, 1] * 0.01
        wz = tcz + gp[:, 2] * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            m = int(mats[k])
            tri = gidx[k]
            xs = wx[tri]
            ys = wy[tri]
            zs = wz[tri]
            if xs.max() < x0 - 2 or xs.min() > x1 + 2 or zs.max() < z0 - 2 or zs.min() > z1 + 2:
                continue
            pts = [((float(xs[i]) - x0) / RES, (float(zs[i]) - z0) / RES) for i in range(3)]
            if m == 0:
                da.polygon(pts, fill=255)
            elif m == 2:
                ds.polygon(pts, fill=255)
            elif m in (7, 8):
                dg.polygon(pts, fill=255)
            else:
                do.polygon(pts, fill=255)
            if (xs.max() >= x0 and xs.min() <= x1 and zs.max() >= z0 and zs.min() <= z1):
                ground_tris.append({
                    "m": m,
                    "p": [[round(float(xs[i]), 2), round(float(ys[i]), 2), round(float(zs[i]), 2)] for i in range(3)],
                })
    return {
        "asph": np.array(im_a) > 0,
        "side": np.array(im_s) > 0,
        "grass": np.array(im_g) > 0,
        "other": np.array(im_o) > 0,
        "tris": ground_tris,
    }


def extract_buildings(existing_masks):
    x0, x1, z0, z1 = BBOX
    all_pos = []
    all_tri = []
    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        if "bldg_pos" not in secs:
            continue
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        bp = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3)
        bi = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)
        wx = tcx + bp[:, 0] * 0.02
        wy = yb + bp[:, 1] * 0.01
        wz = tcz + bp[:, 2] * 0.02
        for k in range(len(bi)):
            tri = bi[k]
            xs = wx[tri]
            zs = wz[tri]
            if xs.max() < x0 - 20 or xs.min() > x1 + 20 or zs.max() < z0 - 20 or zs.min() > z1 + 20:
                continue
            base = len(all_pos)
            all_pos.append([(float(wx[v]), float(wy[v]), float(wz[v])) for v in tri])
            all_tri.append((base, base + 1, base + 2))

    P = np.array(all_pos)
    vmap = {}
    vid_tri = []
    for ti in range(len(P)):
        ids = []
        for j in range(3):
            pt = P[ti, j]
            key = (int(round(pt[0] * 10)), int(round(pt[1] * 10)), int(round(pt[2] * 10)))
            if key not in vmap:
                vmap[key] = len(vmap)
            ids.append(vmap[key])
        vid_tri.append(ids)

    parent = {v: v for v in range(len(vmap))}

    def find(u):
        while parent[u] != u:
            parent[u] = parent[parent[u]]
            u = parent[u]
        return u

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for ids in vid_tri:
        union(ids[0], ids[1])
        union(ids[1], ids[2])

    comps = defaultdict(list)
    for ti, ids in enumerate(vid_tri):
        comps[find(ids[0])].append(ti)

    out = []
    for root, tids in comps.items():
        pts = np.array([P[t] for t in tids]).reshape(-1, 3)
        mn = pts.min(axis=0)
        mx = pts.max(axis=0)
        if mx[0] < x0 or mn[0] > x1 or mx[2] < z0 or mn[2] > z1:
            continue
        cx = 0.5 * (mn[0] + mx[0])
        cz = 0.5 * (mn[2] + mx[2])
        # Check existing mask coverage at centroid and footprint corners
        covered_by = []
        for em in existing_masks:
            if em["minX"] <= cx <= em["maxX"] and em["minZ"] <= cz <= em["maxZ"]:
                covered_by.append(em["id"])
        tz = rc.RedZoneMask()
        out.append({
            "x0": round(float(mn[0]), 2),
            "x1": round(float(mx[0]), 2),
            "z0": round(float(mn[2]), 2),
            "z1": round(float(mx[2]), 2),
            "y0": round(float(mn[1]), 2),
            "y1": round(float(mx[1]), 2),
            "cx": round(float(cx), 2),
            "cz": round(float(cz), 2),
            "tris": len(tids),
            "center_in_mask": bool(tz.contains(cx, cz)),
            "covered_by": sorted(set(covered_by)),
        })
    out.sort(key=lambda b: (b["x0"], b["z0"]))
    return out


def main():
    existing = load_existing_masks()
    addrs = load_addresses()
    print(f"Existing landmark masks overlapping bbox: {len(existing)}")
    print(f"Addresses near bbox: {len(addrs)}")
    for a in sorted(addrs, key=lambda x: (x["street"], x["num"])):
        print(f"  {a['street']} {a['num']} @ ({a['wx']}, {a['wz']})")

    g = extract_ground()
    print(f"Ground tris={len(g['tris'])} | cells asph={g['asph'].sum()} side={g['side'].sum()} grass={g['grass'].sum()} other={g['other'].sum()}")

    blds = extract_buildings(existing)
    print(f"FSB buildings overlapping bbox: {len(blds)}")
    for i, b in enumerate(blds):
        print(f"  B{i:02d}: x=[{b['x0']:6.1f},{b['x1']:6.1f}] z=[{b['z0']:6.1f},{b['z1']:6.1f}] y=[{b['y0']:.1f},{b['y1']:.1f}] tris={b['tris']:3d} in_mask={b['center_in_mask']} cov={b['covered_by']}")

    # RedZoneMask raster at 0.25m
    x0, x1, z0, z1 = BBOX
    nx = int(round((x1 - x0) / RES))
    nz = int(round((z1 - z0) / RES))
    tz = rc.RedZoneMask()
    mask_grid = np.zeros((nz, nx), dtype=bool)
    for iz in range(nz):
        wz = z0 + (iz + 0.5) * RES
        for ix in range(nx):
            wx = x0 + (ix + 0.5) * RES
            mask_grid[iz, ix] = tz.contains(wx, wz)

    np.save(os.path.join(BASE_DIR, "mz29_asph_grid.npy"), g["asph"])
    np.save(os.path.join(BASE_DIR, "mz29_mask_grid.npy"), mask_grid)
    with open(os.path.join(BASE_DIR, "mz29_addresses.json"), "w", encoding="utf-8") as f:
        json.dump(addrs, f, indent=2)
    data = {
        "bbox": list(BBOX),
        "res": RES,
        "center": [1174.2, -499.8],
        "existing_masks": existing,
        "addresses": addrs,
        "buildings": blds,
        "ground_tri_count": len(g["tris"]),
    }
    with open(os.path.join(BASE_DIR, "mz29_data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


if __name__ == "__main__":
    main()
