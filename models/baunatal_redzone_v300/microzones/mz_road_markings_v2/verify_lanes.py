#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify lane-side convention (right-hand traffic) against FSB GM_ASPHALT triangles."""
import json, math, os, sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSS_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
for p in (CROSS_DIR, REDZONE_DIR, V300_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)
import fsb_exact as fx

TILES12 = [(399,398),(399,399),(399,400),(400,398),(400,399),(400,400),(401,398),(401,399),(401,400),(402,398),(402,399),(402,400)]
idx = fx.ExactFSBIndex(tiles=TILES12)
net = json.load(open(os.path.join(BASE_DIR, "road_net_cache.json")))

def resample_poly(pts, step=1.0):
    out = []
    for i in range(len(pts)-1):
        ax, ay, az = pts[i]; bx, by, bz = pts[i+1]
        L = math.hypot(bx-ax, bz-az)
        n = max(1, int(math.ceil(L / step)))
        for k in range(n):
            t = k / float(n)
            out.append((ax + (bx-ax)*t, ay + (by-ay)*t, az + (bz-az)*t))
    out.append(tuple(pts[-1]))
    return out

def check_edge(e):
    pts = resample_poly(e["pts"], 1.0)
    if len(pts) < 3:
        return
    # tangent at mid
    mid_i = len(pts)//2
    tx = pts[mid_i+1][0] - pts[mid_i-1][0]
    tz = pts[mid_i+1][2] - pts[mid_i-1][2]
    L = math.hypot(tx, tz)
    if L < 1e-4: return
    tx /= L; tz /= L
    rx, rz = -tz, tx  # right side when traveling A->B (since +Z = South)
    # Test asphalt presence at lateral offsets -6..+6
    asph_r = idx.has_asphalt_pad(pts[mid_i][0] + rx*1.5, pts[mid_i][2] + rz*1.5, pad=0.1)
    asph_l = idx.has_asphalt_pad(pts[mid_i][0] - rx*1.5, pts[mid_i][2] - rz*1.5, pad=0.1)
    print(f"e={e['id']:6d} {e['n'][:22]:22s} f=({pts[0][0]:7.1f},{pts[0][2]:7.1f})->({pts[-1][0]:7.1f},{pts[-1][2]:7.1f}) lf={e['lf']} lb={e['lb']} w={e['w']:4.1f} asphR={int(asph_r)} asphL={int(asph_l)} tf={e['tf']!r} tb={e['tb']!r}")

for nm in ("Friedrich-Ebert-Allee", "Altenritter Straße", "Kirchbaunaer Straße", "Heinrich-Nordhoff-Straße"):
    print("\n---", nm, "---")
    for e in net["edges"]:
        if e["n"] == nm and (e["ca"] + e["cb"]) > 15:
            check_edge(e)
