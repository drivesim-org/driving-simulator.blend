#!/usr/bin/env python3
"""Check FSB GM_ASPHALT coverage along the 7 main arterials' road_net edges."""
import json, math, os, sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks"))
import fsb_exact as fx

TILES12 = [(399,398),(399,399),(399,400),(400,398),(400,399),(400,400),(401,398),(401,399),(401,400),(402,398),(402,399),(402,400)]
idx = fx.ExactFSBIndex(tiles=TILES12)
net = json.load(open(os.path.join(BASE_DIR, "road_net_cache.json")))
edges = net["edges"]

def plen(pts):
    return sum(math.hypot(pts[i+1][0]-pts[i][0], pts[i+1][2]-pts[i][2]) for i in range(len(pts)-1))

def in_tha57(x, z):
    return 720.0 <= x <= 880.0 and 130.0 <= z <= 240.0

arterials = (
    "Friedrich-Ebert-Allee", "Altenritter Straße", "Kirchbaunaer Straße",
    "Heinrich-Nordhoff-Straße", "Theodor-Heuss-Allee", "Rudolf-Diesel-Straße",
    "Schulze-Delitzsch-Straße",
)
for nm in arterials:
    es = [e for e in edges if e["n"] == nm and plen(e["pts"]) >= 12.0]
    print(f"\n=== {nm} ===")
    for e in sorted(es, key=lambda x: -plen(x["pts"])):
        pts = e["pts"]
        # sample every 3m along edge and check % of centerline & lane offsets on GM_ASPHALT
        L = plen(pts)
        n = max(2, int(L / 3.0))
        on_c = 0; on_l = 0; on_r = 0; tot = 0; tha_skip = 0
        for k in range(n+1):
            s = L * k / n
            acc = 0.0; px=pz=tx=tz=None
            for i in range(len(pts)-1):
                ax,az = pts[i][0], pts[i][2]; bx,bz = pts[i+1][0], pts[i+1][2]
                seg = math.hypot(bx-ax, bz-az)
                if acc + seg >= s and seg > 1e-6:
                    t = (s - acc) / seg
                    px = ax + (bx-ax)*t; pz = az + (bz-az)*t
                    tx = (bx-ax)/seg; tz = (bz-az)/seg
                    break
                acc += seg
            if px is None: continue
            if in_tha57(px, pz): tha_skip += 1; continue
            tot += 1
            nx, nz = tz, -tx
            if idx.has_asphalt(px, pz): on_c += 1
            if idx.has_asphalt(px + nx*1.5, pz + nz*1.5): on_l += 1
            if idx.has_asphalt(px - nx*1.5, pz - nz*1.5): on_r += 1
        if tot == 0: continue
        p0, p1 = pts[0], pts[-1]
        print(f"  e={e['id']:6d} L={L:5.1f} ca/cb={e['ca']:4.1f}/{e['cb']:4.1f} w={e['w']:4.1f} lf/lb={e['lf']}/{e['lb']} tf={e['tf']!r} tb={e['tb']!r} asph_c={on_c}/{tot} L={on_l}/{tot} R={on_r}/{tot} tha={tha_skip} ({p0[0]:.0f},{p0[2]:.0f})->({p1[0]:.0f},{p1[2]:.0f})")
