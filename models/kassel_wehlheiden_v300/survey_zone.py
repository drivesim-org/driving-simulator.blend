#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Zone survey for Kassel Wehlheiden / Vorderer Westen south / Suedstadt west (DriveSim 3.0.0).
Draws an overview map of real FSB buildings, roads, street names and existing landmark
exclusions so sector bboxes can be planned. English/German only, zero Cyrillic.
"""
import json
import math
import os
import pickle
import sys
from collections import defaultdict

import numpy as np
from PIL import Image, ImageDraw, ImageFont

WORK_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, WORK_DIR)
import extract_kassel_wehlheiden as ex

ZX0, ZX1, ZZ0, ZZ1 = 3910.0, 5520.0, -6530.0, -5450.0


def main():
    excl = ex.load_existing_exclusion_boxes()
    hits = [e for e in excl if e[1] <= ZX1 and e[2] >= ZX0 and e[3] <= ZZ1 and e[4] >= ZZ0]
    print("Exclusion boxes touching zone:", [(h[0], [round(v) for v in h[1:]]) for h in hits])

    tids = ex.tiles_for_bbox(ZX0, ZX1, ZZ0, ZZ1, margin=40.0)
    fsb = ex.fsu.FSBSurfaceSampler(tids, 0.5 * (ZX0 + ZX1), 0.5 * (ZZ0 + ZZ1), roi=(ZX0 - 30, ZX1 + 30, ZZ0 - 30, ZZ1 + 30), cell_size=4.0)
    bl = ex.extract_individual_fsb_buildings(tids, ZX0, ZX1, ZZ0, ZZ1, fsb)
    print("buildings:", len(bl))
    roads, _ = ex.nz_ext.extract_roads_in_bbox(ZX0 - 20, ZX1 + 20, ZZ0 - 20, ZZ1 + 20)
    addrs = [a for a in ex.load_kassel_addresses() if ZX0 <= a[2] <= ZX1 and ZZ0 <= a[3] <= ZZ1]
    with open(os.path.join(WORK_DIR, "survey_cache.pkl"), "wb") as f:
        pickle.dump({"bl": bl, "roads": roads, "addrs": addrs}, f)

    S = 1.0  # px per metre
    W, H = int((ZX1 - ZX0) * S), int((ZZ1 - ZZ0) * S)
    img = Image.new("RGB", (W, H), (24, 28, 26))
    dr = ImageDraw.Draw(img)

    def P(x, z):
        return ((x - ZX0) * S, (z - ZZ0) * S)

    for k, tri in enumerate(fsb.tris):
        pts = [P(tri[j, 0], tri[j, 2]) for j in range(3)]
        dr.polygon(pts, fill=(70, 72, 78) if fsb.tri_mats[k] == 0 else (110, 110, 115))
    for b in bl:
        h = b["ridge_h"]
        t = max(0.0, min(1.0, (h - 3.0) / 20.0))
        col = (int(80 + 175 * t), int(160 - 80 * t), int(200 - 150 * t))
        dr.polygon([P(*p) for p in b["poly"]], fill=col)
    for gx in range(int(math.ceil(ZX0 / 100.0)) * 100, int(ZX1) + 1, 100):
        dr.line([P(gx, ZZ0), P(gx, ZZ1)], fill=(60, 60, 60))
    for gz in range(int(math.ceil(ZZ0 / 100.0)) * 100, int(ZZ1) + 1, 100):
        dr.line([P(ZX0, gz), P(ZX1, gz)], fill=(60, 60, 60))
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 11)
        fontb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 13)
    except Exception:
        font = fontb = ImageFont.load_default()
    for gx in range(int(math.ceil(ZX0 / 100.0)) * 100, int(ZX1) + 1, 100):
        dr.text(P(gx + 2, ZZ0 + 2), str(gx), fill=(200, 200, 200), font=font)
    for gz in range(int(math.ceil(ZZ0 / 100.0)) * 100, int(ZZ1) + 1, 100):
        dr.text(P(ZX0 + 2, gz + 2), str(gz), fill=(200, 200, 200), font=font)
    st = defaultdict(list)
    for sn, hn, x, z in addrs:
        st[sn].append((x, z))
    for sn, pts in st.items():
        a = np.asarray(pts)
        mx, mz = float(np.median(a[:, 0])), float(np.median(a[:, 1]))
        txt = sn.encode("ascii", "replace").decode()
        dr.text(P(mx, mz), txt, fill=(255, 255, 120), font=fontb)
    for h in hits:
        dr.rectangle([P(h[1], h[3]), P(h[2], h[4])], outline=(255, 40, 40), width=3)
    img.save(os.path.join(WORK_DIR, "survey_overview.png"))

    # Density per 100 m cell
    cnt = defaultdict(int)
    for b in bl:
        cnt[(int(math.floor(b["cx"] / 100)), int(math.floor(b["cz"] / 100)))] += 1
    print("Street centroids:")
    for sn, pts in sorted(st.items(), key=lambda kv: -len(kv[1])):
        a = np.asarray(pts)
        print(f"  {sn:32s} n={len(pts):3d} x={a[:,0].min():.0f}..{a[:,0].max():.0f} z={a[:,1].min():.0f}..{a[:,1].max():.0f}")
    hs = [b["ridge_h"] for b in bl]
    print("ridge_h pct", np.percentile(hs, [10, 50, 90]))


if __name__ == "__main__":
    main()
