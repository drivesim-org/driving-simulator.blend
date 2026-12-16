#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Exact FSB extractor for MZ-22 (Birkenallee West / Nordhoff Mid):
  wx in [945.0, 1075.0], wz in [-285.0, -165.0], center (1010.0, -225.0).
Extracts ground triangles (asphalt mat==0, sidewalk mat==2, other), connected building
components from FSB bldg_pos/bldg_idx, existing landmarks.json masks, free parcels,
and generates high-res diagnostic maps.
Strictly ASCII / English (zero Cyrillic).
"""

import gzip
import json
import math
import os
import sys
from collections import defaultdict, deque

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300")
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BBOX = (945.0, 1075.0, -285.0, -165.0)
TILES = [(401, 399), (402, 399)]
RES = 0.25
ADDR_GZ = "/home/user/.cache/drivesim-map/addresses.json.gz"


def clip_tri_to_bbox(tri, bbox):
    x0, x1, z0, z1 = bbox
    pts = [(float(p[0]), float(p[2])) for p in tri]

    def clip(poly, axis, val, keep_ge):
        if not poly:
            return []
        out = []
        n = len(poly)
        for i in range(n):
            a = poly[i]
            b = poly[(i + 1) % n]
            va, vb = a[axis], b[axis]
            ina = (va >= val) if keep_ge else (va <= val)
            inb = (vb >= val) if keep_ge else (vb <= val)
            if ina and inb:
                out.append(b)
            elif ina and not inb:
                t = (val - va) / (vb - va) if abs(vb - va) > 1e-9 else 0.0
                out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
            elif not ina and inb:
                t = (val - va) / (vb - va) if abs(vb - va) > 1e-9 else 0.0
                out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
                out.append(b)
        return out

    poly = clip(pts, 0, x0, True)
    poly = clip(poly, 0, x1, False)
    poly = clip(poly, 1, z0, True)
    poly = clip(poly, 1, z1, False)
    return poly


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
                    "full_minX": mx0, "full_maxX": mx1, "full_minZ": mz0, "full_maxZ": mz1,
                    "minX": round(max(x0, mx0), 2), "maxX": round(min(x1, mx1), 2),
                    "minZ": round(max(z0, mz0), 2), "maxZ": round(min(z1, mz1), 2),
                })
    return out


def load_addresses():
    if not os.path.exists(ADDR_GZ):
        return []
    hits = []
    with gzip.open(ADDR_GZ, "rt", encoding="utf-8") as f:
        data = json.load(f)
    for s in data.get("streets", []):
        st = str(s.get("n", ""))
        h = s.get("h", [])
        for i in range(0, len(h), 3):
            num = str(h[i])
            lat, lon = float(h[i + 1]), float(h[i + 2])
            wx, wz = rc.latlon_to_world(lat, lon)
            if BBOX[0] - 40 <= wx <= BBOX[1] + 40 and BBOX[2] - 40 <= wz <= BBOX[3] + 40:
                hits.append({"street": st, "num": num, "wx": round(wx, 1), "wz": round(wz, 1)})
    return hits


def extract_ground():
    x0, x1, z0, z1 = BBOX
    nx = int(round((x1 - x0) / RES))
    nz = int(round((z1 - z0) / RES))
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
        gp_i = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        wx = tcx + gp_i[:, 0] * 0.02
        wy = yb + gp_i[:, 1] * 0.01
        wz = tcz + gp_i[:, 2] * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            t = gidx[k]
            xs, ys, zs = wx[t], wy[t], wz[t]
            if xs.max() < x0 - 2 or xs.min() > x1 + 2 or zs.max() < z0 - 2 or zs.min() > z1 + 2:
                continue
            m = int(mats[k])
            pts_px = [((float(xs[i]) - x0) / RES, (float(zs[i]) - z0) / RES) for i in range(3)]
            if m == 0:
                da.polygon(pts_px, fill=255)
            elif m == 2:
                ds.polygon(pts_px, fill=255)
            elif m in (7, 8):
                dg.polygon(pts_px, fill=255)
            else:
                do.polygon(pts_px, fill=255)
            if xs.max() >= x0 and xs.min() <= x1 and zs.max() >= z0 and zs.min() <= z1:
                ground_tris.append({
                    "m": m,
                    "p": [[round(float(xs[i]), 3), round(float(ys[i]), 3), round(float(zs[i]), 3)] for i in range(3)],
                    "clip": [[round(float(x), 2), round(float(z), 2)] for x, z in clip_tri_to_bbox(np.column_stack([xs, ys, zs]), BBOX)],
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
    comps = []
    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        if "bldg_pos" not in secs:
            continue
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        bp = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3)
        wx = tcx + bp[:, 0] * 0.02
        wy = yb + bp[:, 1] * 0.01
        wz = tcz + bp[:, 2] * 0.02
        bidx = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)
        key_to_v = {}
        vmap = np.empty(len(wx), dtype=np.int32)
        for vi in range(len(wx)):
            k = (int(round(wx[vi] * 2)), int(round(wy[vi] * 2)), int(round(wz[vi] * 2)))
            if k not in key_to_v:
                key_to_v[k] = len(key_to_v)
            vmap[vi] = key_to_v[k]
        wt = vmap[bidx]
        adj = defaultdict(list)
        for ti, t in enumerate(wt):
            for v in t:
                adj[v].append(ti)
        vis = np.zeros(len(wt), dtype=bool)
        for ti in range(len(wt)):
            if vis[ti]:
                continue
            q = deque([ti])
            vis[ti] = True
            ct = []
            while q:
                u = q.popleft()
                ct.append(u)
                for v in wt[u]:
                    for nt in adj[v]:
                        if not vis[nt]:
                            vis[nt] = True
                            q.append(nt)
            tarr = bidx[ct]
            uniq = np.unique(tarr)
            pts = np.column_stack([wx[uniq], wy[uniq], wz[uniq]])
            bx0, bx1 = float(pts[:, 0].min()), float(pts[:, 0].max())
            bz0, bz1 = float(pts[:, 2].min()), float(pts[:, 2].max())
            if bx1 < x0 or bx0 > x1 or bz1 < z0 or bz0 > z1:
                continue
            by0, by1 = float(pts[:, 1].min()), float(pts[:, 1].max())
            ov_ids = []
            for em in existing_masks:
                if em["full_maxX"] > bx0 and em["full_minX"] < bx1 and em["full_maxZ"] > bz0 and em["full_minZ"] < bz1:
                    if em["id"] not in ov_ids:
                        ov_ids.append(em["id"])
            comps.append({
                "tile": f"{ix}_{iz}",
                "x0": round(bx0, 2), "x1": round(bx1, 2),
                "z0": round(bz0, 2), "z1": round(bz1, 2),
                "y0": round(by0, 2), "y1": round(by1, 2),
                "h_tot": round(by1 - by0, 2),
                "tris": len(ct),
                "overlap_ids": ov_ids,
                "pts2d": [[round(float(pts[i, 0]), 2), round(float(pts[i, 2]), 2)] for i in range(len(pts))],
            })
    comps.sort(key=lambda c: (c["z0"], c["x0"]))
    return comps


def main():
    existing = load_existing_masks()
    addrs = load_addresses()
    g = extract_ground()
    blds = extract_buildings(existing)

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

    np.save(os.path.join(BASE_DIR, "mz22_asph_grid.npy"), g["asph"])
    np.save(os.path.join(BASE_DIR, "mz22_mask_grid.npy"), mask_grid)
    out = {
        "bbox": list(BBOX),
        "res": RES,
        "center": [1010.0, -225.0],
        "existing_masks": existing,
        "addresses": addrs,
        "buildings": blds,
        "ground_tris": g["tris"],
    }
    with open(os.path.join(BASE_DIR, "mz22_data.json"), "w", encoding="utf-8") as f:
        json.dump(out, f)

    print(f"Ground tris: {len(g['tris'])} | asph cells={g['asph'].sum()} side={g['side'].sum()} grass={g['grass'].sum()} other={g['other'].sum()}")
    print(f"Existing masks: {len(existing)} | Buildings: {len(blds)} | Addresses: {len(addrs)}")
    for i, b in enumerate(blds):
        print(f"  B{i:02d}: x=[{b['x0']:.1f},{b['x1']:.1f}] z=[{b['z0']:.1f},{b['z1']:.1f}] h={b['h_tot']:.1f} ov={b['overlap_ids']}")

    # Diagnostic map (8 px/m = 1040 x 960)
    scale = 8
    w = int((x1 - x0) * scale)
    h = int((z1 - z0) * scale)
    im = Image.new("RGB", (w, h), (24, 28, 32))
    dr = ImageDraw.Draw(im)

    def w2p(wx, wz):
        return ((wx - x0) * scale, (wz - z0) * scale)

    for gx in range(int(x0), int(x1) + 1, 10):
        px, _ = w2p(gx, z0)
        dr.line([(px, 0), (px, h)], fill=(46, 52, 58), width=1)
        if gx % 20 == 0:
            dr.text((px + 2, 2), str(gx), fill=(190, 200, 210))
    for gz in range(int(z0), int(z1) + 1, 10):
        _, pz = w2p(x0, gz)
        dr.line([(0, pz), (w, pz)], fill=(46, 52, 58), width=1)
        if gz % 20 == 0:
            dr.text((2, pz + 2), str(gz), fill=(190, 200, 210))

    # Raster layers from ground masks (resized from RES=0.25 to scale=8 px/m)
    ma, ms, mg, mo = g["asph"], g["side"], g["grass"], g["other"]
    arr = np.array(im.convert("RGB"))
    for mask_arr, col in ((mg, (52, 98, 56)), (mo, (130, 115, 85)), (ms, (175, 172, 160)), (ma, (85, 88, 94))):
        up = np.repeat(np.repeat(mask_arr, 2, axis=0), 2, axis=1)
        hh = min(arr.shape[0], up.shape[0])
        ww = min(arr.shape[1], up.shape[1])
        arr[:hh, :ww][up[:hh, :ww]] = col
    im = Image.fromarray(arr)
    dr = ImageDraw.Draw(im)

    # Existing masks (red outline + light red tint)
    for em in existing:
        p0 = w2p(em["minX"], em["minZ"])
        p1 = w2p(em["maxX"], em["maxZ"])
        dr.rectangle([p0, p1], outline=(240, 70, 70), width=2)
        lbl = em["id"].replace("zob_sector_", "").replace("baunatal_", "").replace("bz_z4_", "").replace("uf1_", "")
        dr.text((p0[0] + 4, p0[1] + 4), lbl[:18], fill=(255, 150, 150))

    # FSB buildings
    for i, b in enumerate(blds):
        p0 = w2p(b["x0"], b["z0"])
        p1 = w2p(b["x1"], b["z1"])
        dr.rectangle([p0, p1], outline=(70, 175, 255), width=2)
        dr.text((p0[0] + 3, p0[1] + 2), f"B{i} h={b['h_tot']:.0f}", fill=(150, 220, 255))

    # Forbidden point (936.5, -166.8) and z4_b113 box
    fx, fz = w2p(936.5, -166.8)
    dr.ellipse([fx - 6, fz - 6, fx + 6, fz + 6], fill=(255, 0, 255))
    dr.text((fx - 60, fz - 16), "FORBID (936.5,-166.8)", fill=(255, 0, 255))

    # Center marker
    cx, cz = w2p(1010.0, -225.0)
    dr.ellipse([cx - 5, cz - 5, cx + 5, cz + 5], fill=(255, 255, 0))
    dr.text((cx + 8, cz - 6), "CENTER (1010,-225)", fill=(255, 255, 0))

    map_path = os.path.join(BASE_DIR, "diag_mz22_map.png")
    im.save(map_path)
    print(f"Saved {map_path}")


if __name__ == "__main__":
    main()
