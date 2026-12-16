#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Exact FSB extractor for MZ-16 (Altenritter Str. North Courtyards & Residential Corridor,
wx in [645, 900], wz in [-805, -640], center 51.259122, 9.412416, 508 m public road).
Extracts ground triangles (asphalt, sidewalk, curb, grass/other), building connected
components with exact footprints/heights, address points, road asphalt contours, and
generates a diagnostic map showing existing landmark masks and RedZoneMask.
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
TILES = [(401, 398), (400, 398)]
BBOX = (645.0, 900.0, -805.0, -640.0)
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
            va = a[axis]
            vb = b[axis]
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

    poly = pts
    poly = clip(poly, 0, x0, True)
    poly = clip(poly, 0, x1, False)
    poly = clip(poly, 1, z0, True)
    poly = clip(poly, 1, z1, False)
    return poly


def main():
    mask = rc.RedZoneMask()
    addr_pts = load_addresses()
    with open(os.path.join(BASE_DIR, "mz16_addresses.json"), "w", encoding="utf-8") as f:
        json.dump(addr_pts, f, indent=2)
    print(f"Addresses in ROI: {len(addr_pts)}")
    for a in addr_pts[:15]:
        print("  addr:", a)

    ground_tris = []
    raw_comps = []
    asph_tris = []

    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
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
            clipped = clip_tri_to_bbox(tri, BBOX)
            ground_tris.append({
                "m": m,
                "p": [[round(float(v), 2) for v in t] for t in tri],
                "clip": [[round(float(x), 2), round(float(z), 2)] for x, z in clipped],
            })
            if m == 0:
                # keep raw asphalt triangles intersecting bbox
                asph_tris.append([round(float(v), 3) for t in tri for v in t])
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
            all_tris = [[[round(float(v), 2) for v in bp[idx]] for idx in bidx[ct]] for ct in ctris]
            raw_comps.append({
                "tile": f"{ix}_{iz}",
                "cx": round(cx, 2),
                "cz": round(cz, 2),
                "bbox": [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)],
                "y_bot": round(y_bot, 2),
                "y_max": round(y_max, 2),
                "h_tot": round(h_tot, 2),
                "n_verts": int(len(pts)),
                "n_tris": int(len(ctris)),
                "pts": [[round(float(v), 2) for v in p] for p in pts],
                "tris": all_tris,
            })

    print(f"Total raw building components: {len(raw_comps)}")

    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    existing_masks = []
    for b in lm.get("buildings", []):
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            existing_masks.append((b["id"], m))

    mz_comps = []
    for c in raw_comps:
        x0, x1, z0, z1 = c["bbox"]
        if x1 <= BBOX[0] or x0 >= BBOX[1] or z1 <= BBOX[2] or z0 >= BBOX[3]:
            continue
        cx0, cx1 = max(x0, BBOX[0]), min(x1, BBOX[1])
        cz0, cz1 = max(z0, BBOX[2]), min(z1, BBOX[3])
        if cx1 - cx0 < 1.0 or cz1 - cz0 < 1.0:
            continue
        ov_ids = []
        for bid, m in existing_masks:
            if m["maxX"] > cx0 and m["minX"] < cx1 and m["maxZ"] > cz0 and m["minZ"] < cz1:
                if bid not in ov_ids:
                    ov_ids.append(bid)
        best_addr = ""
        best_d = 1e9
        for wx, wz, st, num in addr_pts:
            d = math.hypot(wx - c["cx"], wz - c["cz"])
            if d < best_d:
                best_d = d
                best_addr = f"{st} {num}"
        c["bbox_clipped"] = [round(cx0, 2), round(cx1, 2), round(cz0, 2), round(cz1, 2)]
        c["overlap_ids"] = ov_ids
        c["near_addr"] = best_addr if best_d < 40.0 else ""
        c["addr_dist"] = round(best_d, 1)
        c["in_mask_center"] = bool(mask.contains(c["cx"], c["cz"]))
        mz_comps.append(c)

    mz_comps.sort(key=lambda a: (a["bbox_clipped"][0], a["bbox_clipped"][2]))
    print(f"Components intersecting MZ-16 bbox: {len(mz_comps)}")
    for i, c in enumerate(mz_comps):
        ov = c["overlap_ids"]
        print(f"  [{i:2d}] bbox={c['bbox_clipped']} size=({c['bbox_clipped'][1]-c['bbox_clipped'][0]:.1f}x{c['bbox_clipped'][3]-c['bbox_clipped'][2]:.1f}) h={c['h_tot']} y={c['y_bot']}..{c['y_max']} tris={c['n_tris']} ov={ov} mask={c['in_mask_center']} addr={c['near_addr']}")

    out = {
        "bbox": list(BBOX),
        "ground_tris": ground_tris,
        "components": mz_comps,
        "addresses": addr_pts,
        "asph_tris": asph_tris,
    }
    out_path = os.path.join(BASE_DIR, "mz16_data.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f)
    print(f"Wrote {out_path}, size={os.path.getsize(out_path)/1024:.1f} KB")

    # Diagnostic map (scale=7 px/m)
    scale = 7
    pad_x = 5.0
    mx0, mx1 = BBOX[0] - pad_x, BBOX[1] + pad_x
    mz0, mz1 = BBOX[2] - pad_x, BBOX[3] + pad_x
    w = int((mx1 - mx0) * scale)
    h = int((mz1 - mz0) * scale)
    im = Image.new("RGB", (w, h), (26, 30, 34))
    dr = ImageDraw.Draw(im)

    def w2p(wx, wz):
        return ((wx - mx0) * scale, (wz - mz0) * scale)

    # Grid lines every 25m
    for gx in range(int(mx0), int(mx1) + 1, 25):
        px, _ = w2p(gx, mz0)
        dr.line([(px, 0), (px, h)], fill=(46, 52, 58), width=1)
        dr.text((px + 2, 2), str(gx), fill=(180, 190, 200))
    for gz in range(int(mz0), int(mz1) + 1, 25):
        _, pz = w2p(mx0, gz)
        dr.line([(0, pz), (w, pz)], fill=(46, 52, 58), width=1)
        dr.text((2, pz + 2), str(gz), fill=(180, 190, 200))

    # RedZoneMask boundary
    prev = None
    for z in range(int(mz0), int(mz1) + 1):
        xs_in = [x for x in range(int(mx0), int(mx1) + 1) if mask.contains(x, z)]
        if xs_in:
            px, pz = w2p(max(xs_in), z)
            if prev is not None:
                dr.line([prev, (px, pz)], fill=(255, 190, 60), width=2)
            prev = (px, pz)
        else:
            prev = None

    # Ground materials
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
        if len(gt["clip"]) < 3:
            continue
        pts = [w2p(x, z) for x, z in gt["clip"]]
        col = mat_colors.get(gt["m"], (50, 50, 55))
        dr.polygon(pts, fill=col)

    # Existing landmark masks overlapping bbox
    for bid, m in existing_masks:
        if m["maxX"] < BBOX[0] or m["minX"] > BBOX[1] or m["maxZ"] < BBOX[2] or m["minZ"] > BBOX[3]:
            continue
        p0 = w2p(max(m["minX"], BBOX[0]), max(m["minZ"], BBOX[2]))
        p1 = w2p(min(m["maxX"], BBOX[1]), min(m["maxZ"], BBOX[3]))
        dr.rectangle([p0[0], p0[1], p1[0], p1[1]], outline=(230, 70, 70), width=2)
        dr.text((p0[0] + 2, p0[1] + 2), bid[:18], fill=(255, 140, 140))

    # FSB building components
    for i, c in enumerate(mz_comps):
        cx0, cx1, cz0, cz1 = c["bbox_clipped"]
        p0, p1 = w2p(cx0, cz0), w2p(cx1, cz1)
        ov = bool(c["overlap_ids"])
        col = (255, 110, 110) if ov else (80, 210, 255)
        dr.rectangle([p0[0], p0[1], p1[0], p1[1]], outline=col, width=2)
        dr.text((p0[0] + 2, p0[1] - 12), f"#{i} {c['h_tot']:.1f}m", fill=(255, 240, 160))

    # Main bbox
    bx0, bz0 = w2p(BBOX[0], BBOX[2])
    bx1, bz1 = w2p(BBOX[1], BBOX[3])
    dr.rectangle([bx0, bz0, bx1, bz1], outline=(255, 255, 255), width=2)
    dr.text((bx0 + 6, bz0 + 6), "MZ-16 BBOX [645..900, -805..-640]", fill=(255, 255, 255))

    map_path = os.path.join(BASE_DIR, "diag_mz16_map.png")
    im.save(map_path)
    print(f"Saved diagnostic map: {map_path}")


if __name__ == "__main__":
    main()
