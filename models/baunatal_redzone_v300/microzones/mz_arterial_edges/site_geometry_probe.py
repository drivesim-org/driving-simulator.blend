#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
site_geometry_probe.py -- For each candidate arterial corridor, measure at every
station the exact free lateral interval along the local normal (respecting
GM_ASPHALT pad 0.30 m, existing red-zone GLBs >= 0.55 m, crosswalk items >= 0.55 m,
and THA 5-7 / ZOB exclusions), plus the exact lateral location of the nearest
GM_ASPHALT edge. Outputs station tables used to select exact cross-section
offsets for build_arterial_edges.py.

Strictly ASCII / English.
"""

import math
import os
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (BASE_DIR, os.path.join(REDZONE_DIR, "microzones/mz_crosswalks"), REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fsb_exact as fx
import corridor_scan as cs

idx = fx.ExactFSBIndex()


def is_free(qx, qz, roi, pad=0.30, d_min=0.55):
    h = idx.hits_at(qx, qz)
    ms = sorted(set(m for m, _, _ in h))
    if not ms or 0 in ms:
        return None
    if idx.has_asphalt_pad(qx, qz, pad=pad):
        return None
    if fx.in_tha57(qx, qz, pad=1.0) or (545.0 <= qx <= 705.0 and -75.0 <= qz <= 75.0):
        return None
    for gx, gz in cs.GULLY:
        if (qx - gx) ** 2 + (qz - gz) ** 2 < max(0.55, d_min) ** 2:
            return None
    if cs.min_dist_existing(roi, qx, qz, max_d=d_min + 0.4) < d_min:
        return None
    ys = [v for _, v, _ in h]
    return (tuple(ms), max(ys), min(ys))


def probe_corridor(name, roi, pts, half=6.0, step=0.15, pad=0.30, d_min=0.55):
    """pts: list of (wx, wz) polyline vertices."""
    # resample at ~3m spacing
    poly = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]; x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(round(L / 3.0)))
        for k in range(n):
            t = k / float(n)
            poly.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    poly.append(pts[-1])
    # compute tangents/normals smoothly
    print(f"\n=== {name} [{roi}] stations={len(poly)} half={half} pad={pad} dmin={d_min} ===")
    for i in range(len(poly)):
        x, z = poly[i]
        if i == 0:
            tx, tz = poly[1][0] - x, poly[1][1] - z
        elif i == len(poly) - 1:
            tx, tz = x - poly[i - 1][0], z - poly[i - 1][1]
        else:
            tx, tz = poly[i + 1][0] - poly[i - 1][0], poly[i + 1][1] - poly[i - 1][1]
        Lt = math.hypot(tx, tz) or 1.0
        tx, tz = tx / Lt, tz / Lt
        nx, nz = -tz, tx
        # scan s
        k0 = int(round(-half / step))
        k1 = int(round(half / step))
        runs = []
        cur = None
        asph_pos = []
        for k in range(k0, k1 + 1):
            s = k * step
            qx = x + nx * s; qz = z + nz * s
            if idx.has_asphalt(qx, qz, eps=1e-4):
                asph_pos.append(s)
            info = is_free(qx, qz, roi, pad=pad, d_min=d_min)
            if info is not None:
                if cur is not None and abs(s - cur[1]) <= step * 1.05:
                    cur[1] = s
                    cur[2].append((s, qx, qz, info))
                else:
                    if cur is not None:
                        runs.append(cur)
                    cur = [s, s, [(s, qx, qz, info)]]
            else:
                if cur is not None:
                    runs.append(cur); cur = None
        if cur is not None:
            runs.append(cur)
        runs = [r for r in runs if r[1] - r[0] >= 0.45]
        rstr = []
        for r in runs:
            mid = r[2][len(r[2]) // 2]
            ms = "/".join(str(m) for m in mid[3][0])
            # slope across run
            ys = [p[3][1] for p in r[2]]
            dy = max(ys) - min(ys)
            rstr.append(f"F[{r[0]:+.2f}..{r[1]:+.2f}]w={r[1]-r[0]:.2f} m={ms} y={mid[3][1]:.2f} dy={dy:.2f}")
        astr = ""
        if asph_pos:
            astr = f" ASPH[{min(asph_pos):+.2f}..{max(asph_pos):+.2f}]"
        print(f" i={i:02d} ({x:7.2f},{z:7.2f}) t=({tx:+.2f},{tz:+.2f}) " + " | ".join(rstr) + astr)


CORRIDORS = [
    # (name, roi, polyline, half)
    ("NH_C0", "nordhoff", [(1178.0, -609.2), (1192.0, -604.6), (1210.0, -599.0)], 6.0),
    ("NH_C6", "nordhoff", [(1118.8, -449.2), (1116.8, -445.2), (1115.0, -441.2), (1113.2, -437.2), (1111.6, -434.4)], 4.0),
    ("NH_C7", "nordhoff", [(1176.2, -369.6), (1173.8, -364.5), (1171.4, -359.0), (1169.0, -353.5), (1166.4, -347.5), (1164.2, -342.0)], 4.0),
    ("BK_C4", "birken", [(1128.9, -183.2), (1127.7, -172.5), (1126.8, -164.5), (1125.8, -155.0), (1125.3, -148.6)], 4.0),
    ("BK_C7", "birken", [(1070.2, -232.8), (1073.5, -230.0), (1076.6, -227.2), (1079.4, -224.6), (1080.8, -223.4)], 4.0),
    ("AR_East2", "altenritter_e", [(1025.0, -678.5), (1035.0, -678.5), (1045.0, -678.5), (1055.0, -678.5)], 4.0),
    ("AR_East6", "altenritter_e", [(1123.0, -677.2), (1131.0, -677.3), (1139.0, -677.5), (1147.0, -677.6), (1156.0, -677.8)], 4.0),
    ("AR_C1", "altenritter_e", [(1004.0, -631.5), (1004.0, -627.0), (1004.0, -622.5), (1004.0, -618.0), (1004.0, -614.8)], 5.0),
    ("FEA_W15", "fea", [(234.3, -302.0), (233.6, -288.0), (233.0, -274.0), (232.4, -260.0), (232.0, -244.0), (231.9, -225.0)], 3.0),
    ("FEA_C3", "fea", [(736.0, -291.2), (743.0, -290.6), (750.0, -290.1), (757.0, -289.8), (763.0, -289.6)], 3.5),
    ("FEA_Center", "fea", [(554.6, -238.0), (555.3, -232.0), (556.0, -226.0), (556.8, -222.5)], 5.0),
    ("FEA_North", "fea", [(410.0, -312.6), (424.0, -312.4), (440.0, -313.9), (456.0, -314.8), (472.0, -315.8), (486.0, -316.5)], 4.0),
]

if __name__ == "__main__":
    only = sys.argv[1:] if len(sys.argv) > 1 else None
    for name, roi, pts, half in CORRIDORS:
        if only and name not in only:
            continue
        probe_corridor(name, roi, pts, half=half)
