#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Exact FSB extractor and free-plot analyzer for micro-zone MZ-09
(Altenritter Str. north mid, wx in [310, 560], wz in [-780, -675]).
Strictly ASCII / English (zero Cyrillic).
"""
import json
import math
import os
import sys
from collections import defaultdict, deque

import numpy as np
from PIL import Image, ImageDraw

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TILES = [(400, 398), (401, 398)]
BBOX = (310.0, 560.0, -780.0, -675.0)
ROI = (BBOX[0] - 8.0, BBOX[1] + 8.0, BBOX[2] - 8.0, BBOX[3] + 8.0)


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
            if BBOX[0] - 15 <= x <= BBOX[1] + 15 and BBOX[2] - 15 <= z <= BBOX[3] + 15:
                trees.append({
                    "id": bid, "x": round(x, 2), "z": round(z, 2),
                    "glb": glb, "scale": float(b.get("scale", 1.0)),
                })
            continue
        if BBOX[0] - 80 <= x <= BBOX[1] + 80 and BBOX[2] - 80 <= z <= BBOX[3] + 80:
            entries.append({"id": bid, "glb": glb, "x": round(x, 2), "z": round(z, 2)})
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
        print(f"  MASK {m['id']}: x[{m['minX']:.1f},{m['maxX']:.1f}] z[{m['minZ']:.1f},{m['maxZ']:.1f}]")

    ground_tris = []
    mat_hist = defaultdict(int)
    raw_comps = []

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

    # Minimal per-component tiles stored; filter strictly bbox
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
    print(f"Building comps intersecting bbox: {len(mz_comps)}")
    for c in sorted(mz_comps, key=lambda a: (a["bbox"][2], a["bbox"][0])):
        print(f"  comp bbox={c['bbox']} h={c['h_tot']} y=[{c['y_bot']},{c['y_max']}] ov={c['overlap_ids']}")

    sampler = fsu.FSBSurfaceSampler(TILES, 435.0, -728.0, roi=ROI, cell_size=4.0)

    # Analyze grid of free plots: not on mat0/mat9, outside masks, away from trees and sidewalks
    def point_in_tri(px, pz, tri):
        (x1, z1), (x2, z2), (x3, z3) = [(t[0], t[2]) for t in tri]
        d1 = (px - x2) * (z1 - z2) - (x1 - x2) * (pz - z2)
        d2 = (px - x3) * (z2 - z3) - (x2 - x3) * (pz - z3)
        d3 = (px - x1) * (z3 - z1) - (x3 - x1) * (pz - z1)
        has_neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
        has_pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
        return not (has_neg and has_pos)

    # Build 2m cell grid classification
    gx0, gx1 = int(BBOX[0]), int(BBOX[1])
    gz0, gz1 = int(BBOX[2]), int(BBOX[3])
    cell = 2
    nx = (gx1 - gx0) // cell
    nz = (gz1 - gz0) // cell
    mat_grid = np.zeros((nx, nz), dtype=np.int8)  # -1 unknown, 0 free, 1 asph, 2 mat9, 3 mask, 4 tree
    for i in range(nx):
        wx = gx0 + (i + 0.5) * cell
        for j in range(nz):
            wz = gz0 + (j + 0.5) * cell
            cls = 0
            # mask?
            for m in masks:
                if m["minX"] <= wx <= m["maxX"] and m["minZ"] <= wz <= m["maxZ"]:
                    cls = 3
                    break
            if cls == 0:
                for t in trees:
                    if math.hypot(t["x"] - wx, t["z"] - wz) < 3.2:
                        cls = 4
                        break
            if cls == 0:
                for gt in ground_tris:
                    m = gt["m"]
                    if m not in (0, 9):
                        continue
                    if point_in_tri(wx, wz, gt["p"]):
                        cls = 1 if m == 0 else 2
                        break
            mat_grid[i, j] = cls

    # Summarize free runs for candidate building rectangles
    def rect_free(x0, x1, z0, z1):
        i0 = max(0, int(math.floor((x0 - gx0) / cell)))
        i1 = min(nx, int(math.ceil((x1 - gx0) / cell)))
        j0 = max(0, int(math.floor((z0 - gz0) / cell)))
        j1 = min(nz, int(math.ceil((z1 - gz0) / cell)))
        sub = mat_grid[i0:i1, j0:j1]
        return int(np.sum(sub == 0)), sub.size

    # Print ASCII grid at 4m resolution (letter codes)
    step = 2
    print("=== MZ-09 8m grid map (x 310..560 left->right, z -780..-675 top->bottom) ===")
    print("Legend: .=free A=asphalt S=sidewalk/verge M=mask T=tree")
    for j in range(nz - 1, -1, -step):
        wz = gz0 + j * cell
        row = []
        for i in range(0, nx, step):
            wx = gx0 + i * cell
            sub = mat_grid[i:min(nx, i + step), max(0, j - step + 1):j + 1]
            vals = sub.flatten()
            if np.any(vals == 1):
                ch = "A"
            elif np.any(vals == 3):
                ch = "M"
            elif np.any(vals == 2):
                ch = "S"
            elif np.any(vals == 4):
                ch = "T"
            else:
                ch = "."
            row.append(ch)
        print(f"{wz:6.0f} {''.join(row)}")
    print("       " + "".join(str(int(gx0 + i * cell) // 10 % 10) for i in range(0, nx, step)))

    out = {
        "bbox": list(BBOX),
        "ground_tris": ground_tris,
        "components": mz_comps,
        "masks": masks,
        "trees": trees,
        "mat_hist": dict(sorted(mat_hist.items())),
    }
    out_path = os.path.join(BASE_DIR, "mz09_data.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f)
    print(f"Wrote {out_path} ({os.path.getsize(out_path)/1024:.1f} KB)")

    # Diagnostic map
    scale = 3
    W = int((BBOX[1] - BBOX[0]) * scale)
    H = int((BBOX[3] - BBOX[2]) * scale)
    im = Image.new("RGB", (W, H), (26, 30, 34))
    dr = ImageDraw.Draw(im)
    def w2p(wx, wz):
        return ((wx - BBOX[0]) * scale, (wz - BBOX[2]) * scale)
    for gx in range(int(BBOX[0]), int(BBOX[1]) + 1, 20):
        px, _ = w2p(gx, BBOX[2])
        dr.line([(px, 0), (px, H)], fill=(46, 52, 58), width=1)
        dr.text((px + 2, 2), str(gx), fill=(190, 200, 210))
    for gz in range(int(BBOX[2]), int(BBOX[3]) + 1, 20):
        _, pz = w2p(BBOX[0], gz)
        dr.line([(0, pz), (W, pz)], fill=(46, 52, 58), width=1)
        dr.text((2, pz + 2), str(gz), fill=(190, 200, 210))
    for gt in ground_tris:
        col = (88, 92, 98) if gt["m"] == 0 else ((150, 170, 120) if gt["m"] == 9 else (70, 80, 70))
        pts = [w2p(p[0], p[2]) for p in gt["p"]]
        dr.polygon(pts, fill=col)
    for m in masks:
        p0 = w2p(m["minX"], m["minZ"])
        p1 = w2p(m["maxX"], m["maxZ"])
        dr.rectangle([p0, p1], outline=(255, 170, 40), width=1)
        dr.text((p0[0] + 3, p0[1] + 3), f"{m['id'][:14]}", fill=(255, 200, 100))
    for t in trees:
        px, pz = w2p(t["x"], t["z"])
        dr.ellipse([px - 2, pz - 2, px + 2, pz + 2], fill=(60, 220, 80))
    for c in mz_comps:
        x0, x1, z0, z1 = c["bbox"]
        p0, p1 = w2p(x0, z0), w2p(x1, z1)
        dr.rectangle([p0, p1], outline=(80, 170, 255), width=1)
    im.save(os.path.join(BASE_DIR, "diag_mz09_fsb_full.png"))
    print("Saved diagnostic map")


if __name__ == "__main__":
    main()
