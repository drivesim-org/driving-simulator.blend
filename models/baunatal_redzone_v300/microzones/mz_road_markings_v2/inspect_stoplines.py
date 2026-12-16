#!/usr/bin/env python3
"""Compute exact stop line station = max(sl, cut) per engine completeNode arm.stopS."""
import gzip, json, math, os, sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSS_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
for p in (CROSS_DIR, REDZONE_DIR, V300_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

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

def poly_len(pts):
    return sum(math.hypot(pts[i+1][0]-pts[i][0], pts[i+1][2]-pts[i][2]) for i in range(len(pts)-1))

print("Signalized approaches (t=3) with ca/cb/sl:")
n_found = 0
for nid, nd in sorted(nodes.items()):
    x, z = nd.get("x", 9999), nd.get("z", 9999)
    if -470 <= x <= 1275 and -830 <= z <= 350 and nd.get("t") == 3:
        for ai, arm in enumerate(nd.get("arms", [])):
            eid = arm["e"]; sl = arm.get("sl"); ed = edges.get(eid)
            if not ed or sl is None: continue
            a, b = ed["a"], ed["b"]
            is_out = (a == nid)
            lf, lb = ed.get("lf", 0), ed.get("lb", 0)
            is_app = (lb > 0) if is_out else (lf > 0)
            if not is_app: continue
            pts = decode_q(ed.get("q", []))
            L = poly_len(pts) if len(pts) >= 2 else 0
            cut = ed.get("ca", 0) if is_out else ed.get("cb", 0)
            stopS = max(float(sl), float(cut))
            n_found += 1
            print(f"node {nid:6d} ({x:7.1f},{z:7.1f}) arm{ai} e={eid:6d} out={int(is_out)} sl={sl:5.2f} cut={cut:5.2f} stopS={stopS:5.2f} L={L:5.1f} w={ed.get('w')} lf={lf} lb={lb} tf={ed.get('tf','')!r} tb={ed.get('tb','')!r} n={ed.get('n','')!r}")
print("Total approach arms:", n_found)
