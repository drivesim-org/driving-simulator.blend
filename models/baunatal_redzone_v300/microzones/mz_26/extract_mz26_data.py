#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Exact FSB extractor for MZ-26 (Altenbauna North 4-way Junctions,
wx in [1015, 1150], wz in [-680, -595], center 51.258207, 9.416986).
Extracts ground triangles (asphalt, sidewalk, curb, grass/other), building connected
components with exact footprints/heights, address labels, and diagnostic map.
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
TILES = [(402, 398)]
BBOX = (1015.0, 1150.0, -680.0, -595.0)
MARGIN = 8.0
ROI = (BBOX[0] - MARGIN, BBOX[1] + MARGIN, BBOX[2] - MARGIN, BBOX[3] + MARGIN)
ADDR_GZ = "/home/user/.cache/drivesim-map/addresses.json.gz"


def load_addresses():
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
            if ROI[0] <= wx <= ROI[1] and ROI[2] <= wz <= ROI[3]:
                pts.append((wx, wz, st, num))
    return pts


def main():
    addr_pts = load_addresses()
    with open(os.path.join(BASE_DIR, "mz26_addresses.json"), "w", encoding="utf-8") as f:
        json.dump(addr_pts, f, indent=2)
    print(f"Addresses in ROI: {len(addr_pts)}")
    for a in sorted(addr_pts, key=lambda x: (x[2], x[3])):
        print(f"  {a[2]} {a[3]} @ ({a[0]:.1f}, {a[1]:.1f})")

    ground_tris = []
    mat_hist = defaultdict(int)
    raw_comps = []

    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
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
        print(f"Tile {ix}_{iz}: ground tris in ROI = {int(inb.sum())}, mat hist = {dict(sorted(mat_hist.items()))}")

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
            cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            if x1 < ROI[0] or x0 > ROI[1] or z1 < ROI[2] or z0 > ROI[3]:
                continue
            ys = np.sort(pts[:, 1])
            y_bot = float(ys[max(0, int(0.03 * len(ys)))])
            y_max = float(ys[min(len(ys) - 1, int(0.98 * len(ys)))])
            h_tot = max(2.6, min(44.0, y_max - y_bot))
            all_tris = [[[round(float(v), 3) for v in bp[idx]] for idx in bidx[ct]] for ct in ctris]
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

    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    existing_masks = []
    for b in lm.get("buildings", []):
        glb = b.get("glb", "")
        if glb.startswith("landmarks/"):
            for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
                existing_masks.append((b["id"], m))

    mz_comps = []
    for c in raw_comps:
        x0, x1, z0, z1 = c["bbox"]
        if x1 < BBOX[0] or x0 > BBOX[1] or z1 < BBOX[2] or z0 > BBOX[3]:
            continue
        ov_ids = []
        for bid, m in existing_masks:
            if m["maxX"] > x0 and m["minX"] < x1 and m["maxZ"] > z0 and m["minZ"] < z1:
                if bid not in ov_ids:
                    ov_ids.append(bid)
        best_addr = ""
        best_d = 1e9
        for wx, wz, st, num in addr_pts:
            d = math.hypot(wx - c["cx"], wz - c["cz"])
            if d < best_d:
                best_d = d
                best_addr = f"{st} {num}"
        c["overlap_ids"] = ov_ids
        c["near_addr"] = best_addr if best_d < 40.0 else ""
        c["addr_dist"] = round(best_d, 1)
        mz_comps.append(c)

    print(f"Building components intersecting MZ-26 bbox strictly: {len(mz_comps)}")
    for i, c in enumerate(sorted(mz_comps, key=lambda a: (a["bbox"][2], a["bbox"][0]))):
        print(f"  [{i}] bbox={c['bbox']} h={c['h_tot']} y=[{c['y_bot']},{c['y_max']}] n_tris={c['n_tris']} addr={c['near_addr']} ({c['addr_dist']}m) ov={c['overlap_ids']}")

    out = {
        "bbox": list(BBOX),
        "roi": list(ROI),
        "ground_tris": ground_tris,
        "components": mz_comps,
        "addresses": addr_pts,
    }
    out_path = os.path.join(BASE_DIR, "mz26_data.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f)
    print(f"Wrote {out_path}, size={os.path.getsize(out_path)/1024:.1f} KB")

    # Diagnostic map
    scale = 8
    w = int((BBOX[1] - BBOX[0]) * scale)
    h = int((BBOX[3] - BBOX[2]) * scale)
    im = Image.new("RGB", (w, h), (28, 32, 36))
    dr = ImageDraw.Draw(im)

    def w2p(wx, wz):
        return ((wx - BBOX[0]) * scale, (wz - BBOX[2]) * scale)

    for gx in range(int(BBOX[0]), int(BBOX[1]) + 1, 20):
        px, _ = w2p(gx, BBOX[2])
        dr.line([(px, 0), (px, h)], fill=(50, 56, 62), width=1)
        dr.text((px + 2, 2), str(gx), fill=(180, 190, 200))
    for gz in range(int(BBOX[2]), int(BBOX[3]) + 1, 20):
        _, pz = w2p(BBOX[0], gz)
        dr.line([(0, pz), (w, pz)], fill=(50, 56, 62), width=1)
        dr.text((2, pz + 2), str(gz), fill=(180, 190, 200))

    mat_colors = {
        0: (90, 90, 95),
        1: (120, 120, 110),
        2: (160, 160, 150),
        3: (190, 190, 170),
        4: (140, 130, 110),
        5: (110, 140, 110),
        6: (100, 130, 90),
        7: (45, 85, 45),
        8: (55, 95, 55),
        9: (40, 75, 40),
        10: (70, 110, 55),
        11: (80, 100, 70),
        12: (130, 100, 80),
    }
    for gt in ground_tris:
        pts = [w2p(p[0], p[2]) for p in gt["p"]]
        col = mat_colors.get(gt["m"], (70, 70, 75))
        dr.polygon(pts, fill=col)

    for i, c in enumerate(sorted(mz_comps, key=lambda a: (a["bbox"][2], a["bbox"][0]))):
        for tri in c["tris"]:
            pts = [w2p(p[0], p[2]) for p in tri]
            dr.line(pts + [pts[0]], fill=(80, 160, 255), width=1)
        x0, x1, z0, z1 = c["bbox"]
        p0, p1 = w2p(x0, z0), w2p(x1, z1)
        dr.rectangle([p0, p1], outline=(255, 220, 60), width=1)
        dr.text((p0[0] + 2, p0[1] - 12), f"#{i} h={c['h_tot']:.1f} {c['near_addr'][:16]}", fill=(255, 240, 160))

    for wx, wz, st, num in addr_pts:
        px, pz = w2p(wx, wz)
        dr.ellipse([px - 3, pz - 3, px + 3, pz + 3], fill=(255, 0, 255))
        dr.text((px + 4, pz - 6), f"{st} {num}", fill=(255, 200, 255))

    map_path = os.path.join(BASE_DIR, "diag_mz26_map.png")
    im.save(map_path)
    print(f"Saved diagnostic map: {map_path}")


if __name__ == "__main__":
    main()
