#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wide-context exact FSB probe around the candidate arterial sites.
Prints roads/verges/occupied status and Y elevation ranges.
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


def main():
    idx = fx.ExactFSBIndex()
    cw = json.load(open(os.path.join(CROSS_DIR, "mz_crosswalks_manifest.json")))
    gully_pts = [(it["x"], it["z"]) for it in cw["items"] if it["type"] in ("gully", "bollard")]

    rois = {
        "nordhoff": (1030, 1250, -640, -335),
        "birken": (900, 1130, -360, -140),
        "altenritter_e": (640, 1250, -720, -570),
        "fea": (180, 790, -405, -205),
    }
    covs = {n: np.load(os.path.join(OUT_DIR, f"cov1m_{n}.npy")) for n in rois}

    def cov_at(wx, wz):
        for name, (x0, x1, z0, z1) in rois.items():
            if x0 <= wx < x1 and z0 <= wz < z1:
                c = covs[name]
                ix = int(wx - x0); iz = int(wz - z0)
                if 0 <= ix < c.shape[1] and 0 <= iz < c.shape[0]:
                    return bool(c[iz, ix])
        return False

    def show(name, x0, x1, z0, z1, step):
        print(f"\n=== WIDE {name} x=[{x0},{x1}] z=[{z0},{z1}] step={step} ===")
        for z in np.arange(z0, z1 + 1e-6, step):
            row = []
            for x in np.arange(x0, x1 + 1e-6, step):
                hits = idx.hits_at(float(x), float(z))
                mats = sorted({h[0] for h in hits})
                if not hits:
                    row.append(" "); continue
                if 0 in mats:
                    row.append("#"); continue
                if cov_at(float(x), float(z)):
                    row.append("O"); continue
                if any(abs(gx - x) < 0.85 and abs(gz - z) < 0.85 for gx, gz in gully_pts):
                    row.append("x"); continue
                m = mats[0]
                row.append({2: "p", 3: "c", 7: "s", 8: "k", 9: "v", 10: "o", 12: "w", 13: "R"}.get(m, "?"))
            print(f"{z:6.1f}|{''.join(row)}|")

    show("Nord_C0_junction", 1150, 1236, -630, -580, 4.0)
    show("Nord_s5_median", 1094, 1134, -466, -420, 2.0)
    show("Nord_s7_south", 1152, 1192, -384, -330, 3.0)
    show("Birken_C4_C5", 1046, 1094, -290, -214, 2.5)
    show("Birken_C0", 908, 944, -344, -282, 3.0)
    show("Birken_C6_east", 1114, 1140, -200, -140, 2.5)
    show("FEA_C2", 534, 572, -284, -210, 3.0)
    show("FEA_C3_C4", 722, 780, -302, -260, 2.0)
    show("Alten_C4_C5", 1034, 1160, -690, -666, 2.0)
    show("Alten_C2", 986, 1016, -644, -604, 2.0)


if __name__ == "__main__":
    main()
