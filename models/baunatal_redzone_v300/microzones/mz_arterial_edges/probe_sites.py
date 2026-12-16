#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fine probe of selected arterial edge sites for final modeling plan.
Prints, for each candidate site:
  - ASCII map of exact FSB mats (free / covered / asphalt / excluded / cd-near)
  - Centerline coordinates, width, length, Y range
Strictly ASCII / English.
"""

import json
import math
import os
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSS_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
for _p in (CROSS_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fsb_exact as fx

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"


def load_cov_exact():
    rois = {
        "nordhoff": (1030, 1250, -640, -335),
        "birken": (900, 1130, -360, -140),
        "altenritter_e": (640, 1250, -720, -570),
        "fea": (180, 790, -405, -205),
    }
    covs = {}
    for name, (x0, x1, z0, z1) in rois.items():
        covs[name] = np.load(os.path.join(OUT_DIR, f"cov1m_{name}.npy"))
    return rois, covs


def cov_at(wx, wz, rois, covs):
    for name, (x0, x1, z0, z1) in rois.items():
        if x0 <= wx < x1 and z0 <= wz < z1:
            c = covs[name]
            ix = int(wx - x0); iz = int(wz - z0)
            if 0 <= ix < c.shape[1] and 0 <= iz < c.shape[0]:
                return bool(c[iz, ix])
    return False


def probe(idx, rois, covs, gully_pts, name, x0, x1, z0, z1, sx=1.0, sz=1.0):
    print(f"\n=== {name} x=[{x0},{x1}] z=[{z0},{z1}] step=({sx},{sz}) ===")
    xs = np.arange(x0, x1 + 1e-6, sx)
    zs = np.arange(z0, z1 + 1e-6, sz)
    for z in zs:
        row = []
        for x in xs:
            if fx.in_tha57(float(x), float(z), pad=2.0):
                row.append("T"); continue
            if 540 <= x <= 710 and -80 <= z <= 80:
                row.append("Z"); continue
            hits = idx.hits_at(float(x), float(z))
            mats = sorted({h[0] for h in hits})
            if not hits:
                row.append(" "); continue
            if 0 in mats:
                row.append("#"); continue
            if cov_at(float(x), float(z), rois, covs):
                row.append("O"); continue
            if any(abs(gx - x) < 0.85 and abs(gz - z) < 0.85 for gx, gz in gully_pts):
                row.append("x"); continue
            m = mats[0]
            row.append({2: "p", 3: "c", 7: "s", 8: "k", 9: "v", 10: "o", 12: "w", 13: "R"}.get(m, "?"))
        print(f"{z:6.1f}|{''.join(row)}|")


def main():
    idx = fx.ExactFSBIndex()
    rois, covs = load_cov_exact()
    cw = json.load(open(os.path.join(CROSS_DIR, "mz_crosswalks_manifest.json")))
    gully_pts = [(it["x"], it["z"]) for it in cw["items"] if it["type"] in ("gully", "bollard")]

    probe(idx, rois, covs, gully_pts, "FEA_C2", 540, 564, -276, -220, 2.0, 4.0)
    probe(idx, rois, covs, gully_pts, "FEA_C3", 726, 768, -276, -268, 2.0, 1.0)
    probe(idx, rois, covs, gully_pts, "FEA_C4", 726, 774, -294, -286, 2.0, 1.0)
    probe(idx, rois, covs, gully_pts, "FEA_C5", 394, 404, -290, -208, 1.0, 6.0)
    probe(idx, rois, covs, gully_pts, "FEA_C7", 714, 722, -302, -272, 1.0, 3.0)
    probe(idx, rois, covs, gully_pts, "Nord_C0", 1170, 1222, -616, -590, 2.0, 2.0)
    probe(idx, rois, covs, gully_pts, "Birken_C0", 916, 938, -336, -290, 2.0, 4.0)
    probe(idx, rois, covs, gully_pts, "Birken_C4", 1050, 1068, -284, -260, 1.0, 2.0)
    probe(idx, rois, covs, gully_pts, "Birken_C5", 1062, 1088, -238, -216, 2.0, 2.0)
    probe(idx, rois, covs, gully_pts, "Alten_C2", 996, 1010, -636, -610, 1.0, 2.0)
    probe(idx, rois, covs, gully_pts, "Alten_C4", 1118, 1152, -682, -672, 2.0, 1.0)
    probe(idx, rois, covs, gully_pts, "Alten_C5", 1038, 1062, -682, -672, 2.0, 1.0)


if __name__ == "__main__":
    main()
