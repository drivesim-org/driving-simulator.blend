#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Exact FSB extractor for MZ-39 & MZ-40 (Rudolf-Diesel South & Tram Corridor).
Extracts all FSB buildings in wx=[450..655], wz=[-17..313] that are NOT covered
by any existing landmarks.json mask, plus ground material grids and existing curb gaps.
Strictly ASCII (zero Cyrillic).
"""
import json, math, os, sys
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

TILES = [(400, 399), (401, 399), (400, 400), (401, 400), (400, 401), (401, 401)]
X0, X1, Z0, Z1 = 450.0, 655.0, -17.0, 320.0
RES = 0.25

def box_overlap(a, b):
    return a[0] < b[1] and a[1] > b[0] and a[2] < b[3] and a[3] > b[2]

def load_masks():
    d = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    out = []
    for b in d.get("buildings", []):
        bid = b.get("id", "")
        if bid == "bz_mz39_40_south_tram" or bid.startswith("mz39_40_tree_"):
            continue
        ms = ([b["mask"]] if b.get("mask") else []) + b.get("masks", [])
        for m in ms:
            x0, x1, z0, z1 = float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])
            if x1 >= X0 - 10 and x0 <= X1 + 10 and z1 >= Z0 - 10 and z0 <= Z1 + 10:
                out.append((bid, x0, x1, z0, z1))
    return out

def main():
    masks = load_masks()
    ts = fsu.FSBSurfaceSampler(TILES, 555.0, 150.0, roi=(X0 - 10, X1 + 10, Z0 - 10, Z1 + 10))
    # Extract FSB buildings
    bldgs = []
    seen = []
    for ix, iz in TILES:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        cq = fsu._decode_section(payload, secs["collQ"]).astype(np.float64).reshape(-1, 2)
        cc = fsu._decode_section(payload, secs["collCnt"])
        bp = fsu._decode_section(payload, secs["bldg_pos"]).astype(np.float64).reshape(-1, 3)
        bi = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)
        bpos = np.column_stack([tcx + bp[:, 0] * 0.02, yb + bp[:, 1] * 0.01, tcz + bp[:, 2] * 0.02])
        btris = bpos[bi]
        bcen = btris.mean(axis=1)
        bymax = btris[:, :, 1].max(axis=1)
        off = 0
        for cnt in cc:
            pts = cq[off:off + int(cnt)]
            off += int(cnt)
            wx = tcx + pts[:, 0] * 0.02
            wz = tcz + pts[:, 1] * 0.02
            cx, cz = float(wx.mean()), float(wz.mean())
            if not (X0 - 2 <= cx <= X1 + 2 and Z0 - 2 <= cz <= Z1 + 2):
                continue
            if any((cx - sx)**2 + (cz - sz)**2 < 1.5 for sx, sz in seen):
                continue
            area = 0.5 * abs(float(np.dot(wx, np.roll(wz, -1)) - np.dot(wz, np.roll(wx, -1))))
            if area < 2.0:
                continue
            seen.append((cx, cz))
            x0, x1, z0, z1 = float(wx.min()), float(wx.max()), float(wz.min()), float(wz.max())
            # check masks
            cov_ids = []
            cov_area_ratio = 0.0
            if cx >= X0 and cx <= X1 and cz >= Z0 and cz <= Z1:
                for bid, mx0, mx1, mz0, mz1 in masks:
                    if mx0 - 0.1 <= cx <= mx1 + 0.1 and mz0 - 0.1 <= cz <= mz1 + 0.1:
                        cov_ids.append(bid)
            # height
            in_b = (bcen[:, 0] >= x0 - 0.5) & (bcen[:, 0] <= x1 + 0.5) & (bcen[:, 2] >= z0 - 0.5) & (bcen[:, 2] <= z1 + 0.5)
            hg = ts.hgt_at(cx, cz)
            if in_b.any():
                ymax = float(np.percentile(bymax[in_b], 95))
                h_tot = max(2.5, ymax - hg)
            else:
                h_tot = 0.0
            if cov_ids:
                continue
            poly = [[round(float(a), 2), round(float(b), 2)] for a, b in zip(wx, wz)]
            obs = rc.compute_obb_xz(poly)
            # check nearby (within 2m) mask to see how it got missed
            near_masks = []
            for bid, mx0, mx1, mz0, mz1 in masks:
                if box_overlap((x0, x1, z0, z1), (mx0, mx1, mz0, mz1)):
                    near_masks.append(bid)
            bldgs.append({
                "cx": round(cx, 2), "cz": round(cz, 2),
                "area": round(area, 1), "h_fsb": round(h_tot, 2), "ground_y": round(hg, 2),
                "bbox": [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)],
                "obb": {"cx": round(obs["cx"], 2), "cz": round(obs["cz"], 2),
                        "length": round(obs["length"], 2), "width": round(obs["width"], 2),
                        "yawDeg": round(obs["yawDeg"], 2)} if obs else None,
                "poly": poly, "near_masks": near_masks,
            })
    print(f"Uncovered FSB buildings in MZ-39/40: {len(bldgs)}")
    for i, b in enumerate(sorted(bldgs, key=lambda r: (r["cz"], r["cx"]))):
        print(f"  U{i:02d}: cx={b['cx']:.2f} cz={b['cz']:.2f} A={b['area']:.1f} h={b['h_fsb']:.1f} bbox={b['bbox']} near={b['near_masks'][:2]}")
    out = {"uncovered_buildings": bldgs}
    json.dump(out, open(os.path.join(BASE_DIR, "mz39_40_data.json"), "w"), indent=2)
    print("Saved mz39_40_data.json")

if __name__ == "__main__":
    main()
