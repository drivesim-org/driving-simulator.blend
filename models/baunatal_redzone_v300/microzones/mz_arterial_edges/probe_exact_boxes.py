#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Exact FSB 0.5m probe of candidate arterial strip boxes (for geometry planning).
Prints continuous free (non-asphalt, non-occupied, non-excluded) bands with exact
FSB elevation range, and checks clearance from crosswalk gullies/bollards.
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
    # combine cov1m grids into a world lookup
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


def probe_box(idx, rois, covs, gully_pts, name, x0, x1, z0, z1, step=1.0):
    print(f"\n=== EXACT PROBE {name} bbox=({x0},{x1},{z0},{z1}) step={step} ===")
    zs = np.arange(z0, z1 + 1e-6, step)
    xs = np.arange(x0, x1 + 1e-6, step)
    rows = []
    for z in zs:
        line = []
        for x in xs:
            if fx.in_tha57(float(x), float(z), pad=2.0):
                line.append("T"); continue
            if 540 <= x <= 710 and -80 <= z <= 80:
                line.append("Z"); continue
            hits = idx.hits_at(float(x), float(z))
            mats = sorted({h[0] for h in hits})
            if not hits:
                line.append(" "); continue
            if 0 in mats:
                line.append("#"); continue
            if cov_at(float(x), float(z), rois, covs):
                line.append("O"); continue
            # gully/bollard clearance
            near_cd = False
            for gx, gz in gully_pts:
                if abs(gx - x) < 0.75 and abs(gz - z) < 0.75:
                    near_cd = True; break
            if near_cd:
                line.append("x"); continue
            # mat char
            m = mats[0]
            line.append({2: "p", 3: "c", 7: "s", 8: "k", 9: "v", 10: "o", 12: "w", 13: "R"}.get(m, "?"))
        rows.append((z, "".join(line)))
    print("     " + "".join(str(int(x) % 10) for x in xs))
    for z, s in rows:
        print(f"{z:5.0f}|{s}|")


def main():
    idx = fx.ExactFSBIndex()
    rois, covs = load_cov_exact()
    cw = json.load(open(os.path.join(CROSS_DIR, "mz_crosswalks_manifest.json")))
    gully_pts = [(it["x"], it["z"]) for it in cw["items"] if it["type"] in ("gully", "bollard")]
    # Probe key free strips
    probe_box(idx, rois, covs, gully_pts, "FEA_s2", 404, 512, -322, -308, 2.0)
    probe_box(idx, rois, covs, gully_pts, "FEA_s7", 228, 240, -310, -218, 4.0)
    probe_box(idx, rois, covs, gully_pts, "Nord_s5", 1106, 1126, -458, -430, 1.0)
    probe_box(idx, rois, covs, gully_pts, "Nord_s7", 1160, 1182, -374, -336, 1.5)
    probe_box(idx, rois, covs, gully_pts, "Nord_s2", 1026, 1072, -400, -386, 2.0)
    probe_box(idx, rois, covs, gully_pts, "Birken_s6", 1120, 1134, -190, -144, 2.0)
    probe_box(idx, rois, covs, gully_pts, "Birken_s5", 1014, 1034, -208, -172, 2.0)
    probe_box(idx, rois, covs, gully_pts, "Alten_s3", 640, 696, -658, -642, 3.0)
    probe_box(idx, rois, covs, gully_pts, "Alten_s4", 1021, 1072, -684, -674, 2.0)


if __name__ == "__main__":
    main()
