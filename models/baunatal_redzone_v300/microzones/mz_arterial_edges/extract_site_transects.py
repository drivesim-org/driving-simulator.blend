#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extract exact free-strip cross-section envelopes (at 1m/2m spacing) for each
candidate arterial site. Uses ExactFSBIndex + cov1m grids + crosswalk clearance.
Prints centerline + half-width and FSB elevation ranges, and saves site_plans.json.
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

ROIS = {
    "nordhoff": (1030, 1250, -640, -335),
    "birken": (900, 1130, -360, -140),
    "altenritter_e": (640, 1250, -720, -570),
    "fea": (180, 790, -405, -205),
}


def main():
    idx = fx.ExactFSBIndex()
    covs = {n: np.load(os.path.join(OUT_DIR, f"cov1m_{n}.npy")) for n in ROIS}
    cw = json.load(open(os.path.join(CROSS_DIR, "mz_crosswalks_manifest.json")))
    gully_pts = [(it["x"], it["z"]) for it in cw["items"] if it["type"] in ("gully", "bollard")]

    def cov_at(wx, wz):
        for name, (x0, x1, z0, z1) in ROIS.items():
            if x0 <= wx < x1 and z0 <= wz < z1:
                c = covs[name]
                ix = int(wx - x0); iz = int(wz - z0)
                if 0 <= ix < c.shape[1] and 0 <= iz < c.shape[0]:
                    return bool(c[iz, ix])
        return False

    def is_free(wx, wz, pad_asph=0.35, pad_cd=0.65, pad_zob=True):
        if fx.in_tha57(wx, wz, pad=2.0):
            return False
        if pad_zob and (540 <= wx <= 710 and -80 <= wz <= 80):
            return False
        for gx, gz in gully_pts:
            if abs(gx - wx) < pad_cd and abs(gz - wz) < pad_cd:
                return False
        if idx.has_asphalt_pad(wx, wz, pad=pad_asph):
            return False
        if cov_at(wx, wz):
            return False
        return True

    # Fine probes of each candidate site: check free width along transects
    def scan_ns(name, x_center, x_span, z0, z1, dz=2.0, dx=0.5):
        print(f"\n=== NS {name} x~{x_center}+/-{x_span} z=[{z0},{z1}] ===")
        good = []
        for z in np.arange(z0, z1 + 1e-6, dz):
            xs = np.arange(x_center - x_span, x_center + x_span + 1e-6, dx)
            free_xs = [float(x) for x in xs if is_free(float(x), float(z))]
            # find longest contiguous run
            runs = []
            cur = []
            for x in xs:
                if is_free(float(x), float(z)):
                    cur.append(float(x))
                else:
                    if cur: runs.append(cur); cur = []
            if cur: runs.append(cur)
            if not runs:
                continue
            best = max(runs, key=len)
            if len(best) * dx >= 0.6:
                xm = 0.5 * (best[0] + best[-1])
                w = best[-1] - best[0]
                y = idx.hgt_at(xm, float(z))
                good.append((float(z), round(xm, 2), round(w, 2), round(float(y), 2)))
                print(f"  z={z:6.1f}: x=[{best[0]:6.1f},{best[-1]:6.1f}] ctr={xm:6.2f} w={w:4.1f}m hgt={y:6.2f}")
        return good

    def scan_ew(name, z_center, z_span, x0, x1, dx=2.0, dz=0.5):
        print(f"\n=== EW {name} z~{z_center}+/-{z_span} x=[{x0},{x1}] ===")
        good = []
        for x in np.arange(x0, x1 + 1e-6, dx):
            zs = np.arange(z_center - z_span, z_center + z_span + 1e-6, dz)
            runs = []; cur = []
            for z in zs:
                if is_free(float(x), float(z)):
                    cur.append(float(z))
                else:
                    if cur: runs.append(cur); cur = []
            if cur: runs.append(cur)
            if not runs:
                continue
            best = max(runs, key=len)
            if len(best) * dz >= 0.6:
                zm = 0.5 * (best[0] + best[-1])
                w = best[-1] - best[0]
                y = idx.hgt_at(float(x), zm)
                good.append((float(x), round(zm, 2), round(w, 2), round(float(y), 2)))
                print(f"  x={x:6.1f}: z=[{best[0]:6.1f},{best[-1]:6.1f}] ctr={zm:6.2f} w={w:4.1f}m hgt={y:6.2f}")
        return good

    plans = {}
    # 1. FEA west/north strip C2 (NS near x=550, z=-270..-224)
    plans["fea_c2"] = scan_ns("fea_c2", 552.0, 12.0, -272, -224, dz=4.0, dx=0.5)
    # 2. FEA east embankment strips C3/C4 (EW near z=-272 and z=-290, x=728..770)
    plans["fea_c3"] = scan_ew("fea_c3", -272.0, 5.0, 728, 770, dx=2.0, dz=0.5)
    plans["fea_c4"] = scan_ew("fea_c4", -290.0, 4.0, 728, 772, dx=2.0, dz=0.5)
    # 3. Nordhoff C0 junction free pad (diagonal)
    plans["nord_c0"] = scan_ns("nord_c0", 1196.0, 26.0, -612, -594, dz=2.0, dx=1.0)
    # 4. Nordhoff C3 (s5) median pocket (diagonal corridor)
    plans["nord_s5"] = scan_ew("nord_s5", -443.0, 12.0, 1108, 1124, dx=1.0, dz=0.5)
    # 5. Nordhoff s7 sidewalk strip (x~1170, z=-374..-336)
    plans["nord_s7"] = scan_ns("nord_s7", 1170.0, 10.0, -374, -336, dz=2.0, dx=0.5)
    # 6. Birken C0 west strip (x~924, z=-336..-290)
    plans["birken_c0"] = scan_ns("birken_c0", 924.0, 12.0, -336, -290, dz=4.0, dx=0.5)
    # 7. Birken C4 path strip (diagonal x~1058, z=-286..-260)
    plans["birken_c4"] = scan_ns("birken_c4", 1058.0, 8.0, -286, -260, dz=2.0, dx=0.5)
    # 8. Birken C5 curved strip (x~1076, z=-238..-218)
    plans["birken_c5"] = scan_ns("birken_c5", 1075.0, 14.0, -238, -218, dz=2.0, dx=0.5)
    # 9. Birken C6 east strip (x~1126, z=-190..-144)
    plans["birken_c6"] = scan_ns("birken_c6", 1126.0, 8.0, -190, -144, dz=4.0, dx=0.5)
    # 10. Altenritter E south sidewalk strip z~-678..-680, x=1036..1160
    plans["alten_south"] = scan_ew("alten_south", -678.5, 4.5, 1036, 1160, dx=4.0, dz=0.5)
    # 11. Altenritter C2 near x~1005, z=-634..-614
    plans["alten_c2"] = scan_ns("alten_c2", 1005.0, 6.0, -634, -614, dz=2.0, dx=0.5)

    with open(os.path.join(OUT_DIR, "site_plans_scan.json"), "w") as f:
        json.dump(plans, f, indent=1)


if __name__ == "__main__":
    main()
