#!/usr/bin/env python3
"""Probe signalized stop lines, roundabout approach points, and turn-lane arrows on FSB."""
import gzip, json, math, os, sys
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

nodes = {}; edges = {}
for fn in ("49_49.json.gz", "49_50.json.gz", "50_49.json.gz", "50_50.json.gz"):
    d = json.load(gzip.open("/home/user/.cache/drivesim-map/w/" + fn, "rt"))
    for nid, nd in d["nodes"]: nodes[nid] = nd
    for eid, ed in d["edges"]: edges[eid] = ed

def decode_q(q):
    x=y=z=0; pts=[]
    for i in range(0, len(q)-2, 3):
        x+=q[i]; y+=q[i+1]; z+=q[i+2]
        pts.append((x/100.0, y/100.0, z/100.0))
    return pts

def poly_at(pts, s):
    acc = 0.0
    for i in range(len(pts)-1):
        ax, ay, az = pts[i]; bx, by, bz = pts[i+1]
        L = math.hypot(bx-ax, bz-az)
        if acc + L >= s and L > 1e-6:
            t = (s - acc) / L
            return (ax + (bx-ax)*t, ay + (by-ay)*t, az + (bz-az)*t, (bx-ax)/L, (bz-az)/L)
        acc += L
    # clamp end
    ax, ay, az = pts[-2]; bx, by, bz = pts[-1]
    L = math.hypot(bx-ax, bz-az) or 1.0
    return (bx, by, bz, (bx-ax)/L, (bz-az)/L)

print("=== Check signalized arm stop line positions (s = len - sl) ===")
for nid, nd in sorted(nodes.items()):
    x, z = nd.get("x", 9999), nd.get("z", 9999)
    if -470 <= x <= 1275 and -830 <= z <= 350 and nd.get("t") == 3:
        for ai, arm in enumerate(nd.get("arms", [])):
            eid = arm["e"]
            sl = arm.get("sl")
            ed = edges.get(eid)
            if not ed or sl is None: continue
            pts = decode_q(ed.get("q", []))
            if len(pts) < 2: continue
            L = sum(math.hypot(pts[i+1][0]-pts[i][0], pts[i+1][2]-pts[i][2]) for i in range(len(pts)-1))
            a, b = ed["a"], ed["b"]
            # station from A
            if b == nid:
                s_stop = L - sl
                dir_approach = -1  # B->A
            elif a == nid:
                s_stop = sl
                dir_approach = +1  # A->B
            else:
                continue
            px, py, pz, tx, tz = poly_at(pts, max(0, min(L, s_stop)))
            # test across lateral offsets -4..+4
            nx, nz = tz, -tx  # left normal
            on_a = []
            for v in np.linspace(-4.5, 4.5, 10):
                h = idx.hits_at(px + nx*v, pz + nz*v)
                on_a.append(1 if any(m==0 for m,_,_ in h) else 0)
            print(f"node {nid:6d} ({x:7.1f},{z:7.1f}) arm{ai} e={eid:6d} {ed.get('n','')[:22]:22s} sl={sl:5.2f} L={L:5.1f} pt=({px:7.1f},{pz:7.1f}) asph_frac={sum(on_a)}/10 lf/lb={ed.get('lf')}/{ed.get('lb')} tf={ed.get('tf','')!r} tb={ed.get('tb','')!r}")
