#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Exact FSB extractor for MZ-09 & MZ-10 (Altenritter Str. north mid & Stadtpark north,
wx in [280, 790], wz in [-805, -560]).
Extracts ground triangles, building components, existing masks, addresses, and
builds a fast rasterized 1m FSB material/elevation grid + diagnostic map.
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

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (BASE_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

TILES = [(400, 398), (401, 398)]
BBOX = (280.0, 790.0, -805.0, -560.0)
ADDR_GZ = "/home/user/.cache/drivesim-map/addresses.json.gz"


def load_addresses():
    if not os.path.exists(ADDR_GZ):
        return []
    with gzip.open(ADDR_GZ, "rt", encoding="utf-8") as f:
        data = json.load(f)
    pts = []
    for s in data.get("streets", []):
        st = str(s.get("n", ""))
        h = s.get("h", [])
        for i in range(0, len(h), 3):
            num = str(h[i])
            lat = float(h[i + 1])
            lon = float(h[i + 2])
            wx, wz = rc.latlon_to_world(lat, lon)
            if BBOX[0] <= wx <= BBOX[1] and BBOX[2] <= wz <= BBOX[3]:
                pts.append((round(wx, 2), round(wz, 2), st, num))
    return pts


def main():
    mask = rc.RedZoneMask()
    addr_pts = load_addresses()
    print(f"Addresses in ROI: {len(addr_pts)}")

    ground_tris = []
    raw_comps = []

    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            print(f"Missing tile {p}")
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        print(f"Tile {ix}_{iz}: cx={tcx} cz={tcz} yBase={yb}")

        gp_i = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        gp = np.column_stack([
            tcx + gp_i[:, 0] * 0.02,
            yb + gp_i[:, 1] * 0.01,
            tcz + gp_i[:, 2] * 0.02,
        ])
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats = ga8[gidx[:, 0]]
        tris = gp[gidx]
        inb = (
            (tris[:, :, 0].max(axis=1) >= BBOX[0])
            & (tris[:, :, 0].min(axis=1) <= BBOX[1])
            & (tris[:, :, 2].max(axis=1) >= BBOX[2])
            & (tris[:, :, 2].min(axis=1) <= BBOX[3])
        )
        for k in np.where(inb)[0]:
            m = int(mats[k])
            tri = tris[k]
            ground_tris.append({
                "m": m,
                "p": [[round(float(v), 2) for v in t] for t in tri],
            })
        print(f"Tile {ix}_{iz}: ground tris in ROI = {int(inb.sum())}")

        # Buildings
        bp_i = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3)
        bp = np.column_stack([
            tcx + bp_i[:, 0] * 0.02,
            yb + bp_i[:, 1] * 0.01,
            tcz + bp_i[:, 2] * 0.02,
        ])
        bidx = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)

        key_to_v = {}
        vmap = np.empty(len(bp), dtype=np.int32)
        for vi in range(len(bp)):
            k = (int(round(bp[vi, 0] * 5)), int(round(bp[vi, 1] * 5)), int(round(bp[vi, 2] * 5)))
            if k not in key_to_v:
                key_to_v[k] = len(key_to_v)
            vmap[vi] = key_to_v[k]
        wtris = vmap[bidx]
        adj = defaultdict(list)
        for ti, t in enumerate(wtris):
            adj[t[0]].append(ti)
            adj[t[1]].append(ti)
            adj[t[2]].append(ti)
        vis = np.zeros(len(wtris), dtype=bool)

        for ti in range(len(wtris)):
            if vis[ti]:
                continue
            q = deque([ti])
            vis[ti] = True
            ctris = []
            while q:
                u = q.popleft()
                ctris.append(u)
                for v in wtris[u]:
                    for nt in adj[v]:
                        if not vis[nt]:
                            vis[nt] = True
                            q.append(nt)
            tarr = bidx[ctris]
            pts = bp[np.unique(tarr)]
            x0, x1 = float(pts[:, 0].min()), float(pts[:, 0].max())
            z0, z1 = float(pts[:, 2].min()), float(pts[:, 2].max())
            if x1 < BBOX[0] or x0 > BBOX[1] or z1 < BBOX[2] or z0 > BBOX[3]:
                continue
            cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            ys = np.sort(pts[:, 1])
            y_bot = float(ys[max(0, int(0.03 * len(ys)))])
            y_max = float(ys[min(len(ys) - 1, int(0.98 * len(ys)))])
            h_tot = max(2.6, min(44.0, y_max - y_bot))
            raw_comps.append({
                "tile": f"{ix}_{iz}",
                "cx": round(cx, 2),
                "cz": round(cz, 2),
                "bbox": [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)],
                "y_bot": round(y_bot, 2),
                "y_max": round(y_max, 2),
                "h_tot": round(h_tot, 2),
                "n_tris": int(len(ctris)),
                "pts": [[round(float(v), 2) for v in p] for p in pts],
            })

    print(f"Total raw building components: {len(raw_comps)}")

    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    existing_masks = []
    for b in lm.get("buildings", []):
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            if not isinstance(m, dict):
                continue
            if m["maxX"] >= BBOX[0] and m["minX"] <= BBOX[1] and m["maxZ"] >= BBOX[2] and m["minZ"] <= BBOX[3]:
                existing_masks.append((b["id"], m))

    mz_comps = []
    for c in raw_comps:
        x0, x1, z0, z1 = c["bbox"]
        if x1 <= BBOX[0] or x0 >= BBOX[1] or z1 <= BBOX[2] or z0 >= BBOX[3]:
            continue
        ov_ids = []
        for bid, m in existing_masks:
            if m["maxX"] > x0 and m["minX"] < x1 and m["maxZ"] > z0 and m["minZ"] < z1:
                if bid not in ov_ids:
                    ov_ids.append(bid)
        c["overlap_ids"] = ov_ids
        c["in_mask_center"] = bool(mask.contains(c["cx"], c["cz"]))
        mz_comps.append(c)

    mz_comps.sort(key=lambda a: (a["bbox"][0], a["bbox"][2]))
    print(f"Components in ROI: {len(mz_comps)}")
    unmasked = [c for c in mz_comps if not c["overlap_ids"]]
    print(f"UNMASKED native OSM components: {len(unmasked)}")
    for i, c in enumerate(mz_comps):
        if not c["overlap_ids"]:
            sz_x = c["bbox"][1] - c["bbox"][0]
            sz_z = c["bbox"][3] - c["bbox"][2]
            print(f"  [{i:2d}] bbox={c['bbox']} size=({sz_x:.1f}x{sz_z:.1f}) h={c['h_tot']:.1f} y={c['y_bot']:.1f}..{c['y_max']:.1f} mask={c['in_mask_center']}")

    out = {
        "bbox": list(BBOX),
        "ground_tris": ground_tris,
        "components": mz_comps,
        "addresses": addr_pts,
    }
    out_path = os.path.join(BASE_DIR, "mz09_10_data.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f)
    print(f"Wrote {out_path}, size={os.path.getsize(out_path)/1024:.1f} KB")

    # Fast vectorized rasterization of 1m FSB grid using FSBSurfaceSampler
    ts = fsu.FSBSurfaceSampler(TILES, 535.0, -682.5, roi=(BBOX[0], BBOX[1], BBOX[2], BBOX[3]), cell_size=4.0)
    gx0 = math.floor(BBOX[0])
    gx1 = math.ceil(BBOX[1])
    gz0 = math.floor(BBOX[2])
    gz1 = math.ceil(BBOX[3])
    gx = np.arange(gx0, gx1 + 1, 1.0)
    gz = np.arange(gz0, gz1 + 1, 1.0)
    H, W = len(gz), len(gx)
    M = np.full((H, W), -1, dtype=np.int16)
    Y = np.full((H, W), np.nan, dtype=np.float32)
    cell = float(ts.cell_size)
    for j, zv in enumerate(gz):
        for i, xv in enumerate(gx):
            cx = int(math.floor(xv / cell))
            cz = int(math.floor(zv / cell))
            for tid in ts.grid.get((cx, cz), ()):
                yv = ts._bary_tri_y(ts.tris[tid], float(xv), float(zv))
                if yv is not None:
                    M[j, i] = int(ts.tri_mats[tid])
                    Y[j, i] = float(yv)
                    break
    np.savez_compressed(os.path.join(BASE_DIR, "mz09_10_fsb_1m.npz"), gx=gx, gz=gz, M=M, Y=Y)
    print(f"Saved 1m FSB grid: shape={M.shape}, asph={int((M==0).sum())}, sidewalk={int((M==7).sum())}")

    # Diagnostic map (scale=4 px/m)
    scale = 4
    pad_x = 5.0
    mx0, mx1 = BBOX[0] - pad_x, BBOX[1] + pad_x
    mz0, mz1 = BBOX[2] - pad_x, BBOX[3] + pad_x
    w = int((mx1 - mx0) * scale)
    h = int((mz1 - mz0) * scale)
    im = Image.new("RGB", (w, h), (26, 30, 34))
    dr = ImageDraw.Draw(im)

    def w2p(wx, wz):
        return ((wx - mx0) * scale, (wz - mz0) * scale)

    for gx_v in range(int(mx0), int(mx1) + 1, 50):
        px, _ = w2p(gx_v, mz0)
        dr.line([(px, 0), (px, h)], fill=(46, 52, 58), width=1)
        dr.text((px + 2, 2), str(gx_v), fill=(180, 190, 200))
    for gz_v in range(int(mz0), int(mz1) + 1, 50):
        _, pz = w2p(mx0, gz_v)
        dr.line([(0, pz), (w, pz)], fill=(46, 52, 58), width=1)
        dr.text((2, pz + 2), str(gz_v), fill=(180, 190, 200))

    mat_colors = {
        0: (74, 76, 82),     # asphalt
        2: (140, 140, 132),  # paving
        3: (150, 145, 130),  # sett
        7: (115, 125, 110),  # sidewalk
        8: (185, 185, 165),  # kerb
        9: (45, 85, 45),     # verge
        6: (55, 95, 55),     # grass
    }
    for gt in ground_tris:
        pts = [w2p(p[0], p[2]) for p in gt["p"]]
        col = mat_colors.get(gt["m"], (50, 50, 55))
        dr.polygon(pts, fill=col)

    for bid, m in existing_masks:
        p0 = w2p(max(m["minX"], mx0), max(m["minZ"], mz0))
        p1 = w2p(min(m["maxX"], mx1), min(m["maxZ"], mz1))
        dr.rectangle([p0[0], p0[1], p1[0], p1[1]], outline=(230, 70, 70), width=1)

    for i, c in enumerate(mz_comps):
        cx0, cx1, cz0, cz1 = c["bbox"]
        p0, p1 = w2p(cx0, cz0), w2p(cx1, cz1)
        ov = bool(c["overlap_ids"])
        col = (255, 110, 110) if ov else (70, 220, 255)
        dr.rectangle([p0[0], p0[1], p1[0], p1[1]], outline=col, width=2)
        dr.text((p0[0] + 2, p0[1] + 2), f"{i}:{c['h_tot']:.0f}m", fill=(255, 245, 140))

    bx0, bz0 = w2p(BBOX[0], BBOX[2])
    bx1, bz1 = w2p(BBOX[1], BBOX[3])
    dr.rectangle([bx0, bz0, bx1, bz1], outline=(255, 255, 255), width=2)
    dr.text((bx0 + 6, bz0 + 6), "MZ-09 & MZ-10 BBOX [280..790, -805..-560]", fill=(255, 255, 255))

    map_path = os.path.join(BASE_DIR, "diag_mz09_10_map.png")
    im.save(map_path)
    print(f"Saved diagnostic map: {map_path}")


if __name__ == "__main__":
    main()
