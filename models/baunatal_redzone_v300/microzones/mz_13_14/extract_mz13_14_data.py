#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
extract_mz13_14_data.py -- Extract exact FSB ground triangles, asphalt contours,
building components, curb elevations, existing landmark masks, trees, and
road centerlines for MZ-13 & MZ-14 (Rudolf-Diesel-Str. North #1..2 & FEA Central
Courtyard Corridor, wx in [316, 663], wz in [-442, -160]).
Generates a diagnostic PNG map and JSON data file.
Strictly ASCII / English (zero Cyrillic).
"""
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

TILES = [(400, 399), (401, 399), (400, 398), (401, 398)]
BBOX = (316.0, 663.0, -442.0, -160.0)
ROI = (BBOX[0] - 14.0, BBOX[1] + 14.0, BBOX[2] - 14.0, BBOX[3] + 14.0)
ANCHOR = (490.0, -300.0)


def load_existing():
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    masks = []
    trees = []
    entries = []
    for b in lm.get("buildings", []):
        bid = str(b.get("id", ""))
        glb = str(b.get("glb", ""))
        x, z = float(b.get("x", 0.0)), float(b.get("z", 0.0))
        if "_tree_" in bid or "tree_" in glb.lower():
            if ROI[0] - 15 <= x <= ROI[1] + 15 and ROI[2] - 15 <= z <= ROI[3] + 15:
                trees.append({
                    "id": bid, "x": round(x, 2), "z": round(z, 2),
                    "glb": glb, "scale": float(b.get("scale", 1.0)),
                })
            continue
        if ROI[0] - 80 <= x <= ROI[1] + 80 and ROI[2] - 80 <= z <= ROI[3] + 80:
            entries.append({"id": bid, "glb": glb, "x": round(x, 2), "z": round(z, 2),
                            "radius": b.get("radius", 0.0)})
        ml = list(b.get("masks") or [])
        if isinstance(b.get("mask"), dict):
            ml.append(b["mask"])
        for m in ml:
            if not isinstance(m, dict):
                continue
            r = (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))
            if r[1] >= ROI[0] and r[0] <= ROI[1] and r[3] >= ROI[2] and r[2] <= ROI[3]:
                masks.append({"id": bid, "minX": r[0], "maxX": r[1], "minZ": r[2], "maxZ": r[3]})
    return masks, trees, entries


def main():
    os.makedirs(BASE_DIR, exist_ok=True)
    masks, trees, entries = load_existing()
    print(f"Existing masks in ROI: {len(masks)}, trees in ROI+15: {len(trees)}, entries: {len(entries)}")
    for m in masks:
        if m["id"] not in ("baunatal_rudolf_diesel_west_courtyards", "zob_sector_north_carl_bantzer"):
            print(f"  MASK {m['id']}: x[{m['minX']:.1f},{m['maxX']:.1f}] z[{m['minZ']:.1f},{m['maxZ']:.1f}]")

    ground_tris = []
    mat_hist = defaultdict(int)
    raw_comps = []
    asph_polys = []

    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            print(f"Missing tile {p}")
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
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
            (tris[:, :, 0].max(axis=1) >= ROI[0])
            & (tris[:, :, 0].min(axis=1) <= ROI[1])
            & (tris[:, :, 2].max(axis=1) >= ROI[2])
            & (tris[:, :, 2].min(axis=1) <= ROI[3])
        )
        for k in np.where(inb)[0]:
            m = int(mats[k])
            mat_hist[m] += 1
            ground_tris.append({
                "m": m,
                "p": [[round(float(v), 3) for v in tri] for tri in tris[k]],
            })
        print(f"Tile {ix}_{iz}: center=({tcx:.1f},{tcz:.1f}) ground tris in ROI={int(inb.sum())}, hist={dict(sorted(mat_hist.items()))}")

        # Building components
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
            if x1 < ROI[0] or x0 > ROI[1] or z1 < ROI[2] or z0 > ROI[3]:
                continue
            ys = np.sort(pts[:, 1])
            y_bot = float(ys[max(0, int(0.03 * len(ys)))])
            y_max = float(ys[min(len(ys) - 1, int(0.98 * len(ys)))])
            h_tot = max(2.6, min(44.0, y_max - y_bot))
            raw_comps.append({
                "tile": f"{ix}_{iz}",
                "cx": round(0.5 * (x0 + x1), 2),
                "cz": round(0.5 * (z0 + z1), 2),
                "bbox": [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)],
                "y_bot": round(y_bot, 2),
                "y_max": round(y_max, 2),
                "h_tot": round(h_tot, 2),
                "n_tris": int(len(ctris)),
            })

    mz_comps = []
    for c in raw_comps:
        x0, x1, z0, z1 = c["bbox"]
        if x1 < BBOX[0] or x0 > BBOX[1] or z1 < BBOX[2] or z0 > BBOX[3]:
            continue
        ov_ids = []
        for m in masks:
            if min(x1, m["maxX"]) - max(x0, m["minX"]) > 1e-3 and min(z1, m["maxZ"]) - max(z0, m["minZ"]) > 1e-3:
                if m["id"] not in ov_ids:
                    ov_ids.append(m["id"])
        c["overlap_ids"] = ov_ids
        mz_comps.append(c)
    print(f"Building comps intersecting BBOX: {len(mz_comps)}")
    for c in sorted(mz_comps, key=lambda a: (a["bbox"][2], a["bbox"][0])):
        print(f"  comp bbox={c['bbox']} h={c['h_tot']} y=[{c['y_bot']},{c['y_max']}] ov={c['overlap_ids']}")

    # Generate diagnostic map (scale 2 px/m)
    x0, x1, z0, z1 = BBOX
    sc = 2.0
    W = int((x1 - x0) * sc)
    H = int((z1 - z0) * sc)
    img = Image.new("RGB", (W, H), (35, 52, 35))
    drw = ImageDraw.Draw(img)

    def w2p(wx, wz):
        return (int((wx - x0) * sc), int((wz - z0) * sc))

    # Draw ground triangles
    mat_cols = {
        0: (45, 48, 55),     # asphalt
        7: (130, 126, 118),  # sidewalk/footpath
        9: (75, 95, 65),     # verge/grass
        2: (120, 115, 105),  # paving
        8: (145, 140, 130),  # curb/paving
        1: (70, 90, 68),     # grass
    }
    for gt in ground_tris:
        m = gt["m"]
        col = mat_cols.get(m, (70, 85, 65))
        pts = [w2p(p[0], p[2]) for p in gt["p"]]
        drw.polygon(pts, fill=col)

    # Draw existing masks
    for m in masks:
        p0 = w2p(m["minX"], m["minZ"])
        p1 = w2p(m["maxX"], m["maxZ"])
        if m["id"] in ("baunatal_rudolf_diesel_west_courtyards", "zob_sector_north_carl_bantzer"):
            drw.rectangle([p0, p1], outline=(200, 80, 80), width=1)
        else:
            drw.rectangle([p0, p1], outline=(255, 140, 0), width=2)

    # Draw FSB building comps
    for c in mz_comps:
        bx0, bx1, bz0, bz1 = c["bbox"]
        drw.rectangle([w2p(bx0, bz0), w2p(bx1, bz1)], outline=(90, 180, 255), width=1)

    # Draw existing trees
    for t in trees:
        px, pz = w2p(t["x"], t["z"])
        drw.ellipse([px - 3, pz - 3, px + 3, pz + 3], fill=(50, 230, 70))

    # Mark Z2 Musikschule exclusion boundary: wz = -355 for wx in [548..646]
    drw.line([w2p(548.0, -355.0), w2p(646.0, -355.0)], fill=(255, 0, 255), width=2)

    # Grid lines every 50 m
    for gx in range(350, 650, 50):
        p0, p1 = w2p(gx, z0), w2p(gx, z1)
        drw.line([p0, p1], fill=(80, 80, 80), width=1)
        drw.text((p0[0] + 2, p0[1] + 2), str(gx), fill=(255, 255, 255))
    for gz in range(-400, -150, 50):
        p0, p1 = w2p(x0, gz), w2p(x1, gz)
        drw.line([p0, p1], fill=(80, 80, 80), width=1)
        drw.text((p0[0] + 2, p0[1] + 2), str(gz), fill=(255, 255, 255))

    diag_path = os.path.join(BASE_DIR, "diag_mz13_14_map.png")
    img.save(diag_path)
    print(f"Saved diagnostic map: {diag_path} ({W}x{H})")

    sampler = fsu.FSBSurfaceSampler(TILES, ANCHOR[0], ANCHOR[1], roi=ROI, cell_size=4.0)

    data = {
        "microzone": "MZ-13_14",
        "id": "bz_mz13_14_rd_fea_detail",
        "anchor_xz": list(ANCHOR),
        "bbox": list(BBOX),
        "fsb_tiles": TILES,
        "existing_masks_near": masks,
        "existing_trees_near": trees,
        "existing_entries_near": entries,
        "fsb_building_comps": mz_comps,
        "mat_hist": {str(k): v for k, v in sorted(mat_hist.items())},
    }
    out = os.path.join(BASE_DIR, "mz13_14_data.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=True)
    print(f"Saved data: {out}")

    # Also save asph triangles for quick checks
    asph_arr = [gt["p"] for gt in ground_tris if gt["m"] == 0]
    np.save(os.path.join(BASE_DIR, "mz13_14_asph_tris.npy"), np.array(asph_arr, dtype=np.float32))
    print(f"Saved asph tris: {len(asph_arr)}")


if __name__ == "__main__":
    main()
