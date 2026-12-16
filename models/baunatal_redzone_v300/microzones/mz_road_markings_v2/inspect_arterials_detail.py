#!/usr/bin/env python3
"""Print detailed edges for the 7 target arterials and promising stopline/arrow/camera sites."""
import gzip, json, math, os, sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks"))
import fsb_exact as fx

net = json.load(open(os.path.join(BASE_DIR, "road_net_cache.json")))
edges = net["edges"]

nodes = {}; ed_raw = {}
for fn in ("49_49.json.gz", "49_50.json.gz", "50_49.json.gz", "50_50.json.gz"):
    d = json.load(gzip.open("/home/user/.cache/drivesim-map/w/" + fn, "rt"))
    for nid, nd in d["nodes"]: nodes[nid] = nd
    for eid, ed in d["edges"]: ed_raw[eid] = ed

arterials = (
    "Friedrich-Ebert-Allee", "Altenritter Straße", "Kirchbaunaer Straße",
    "Heinrich-Nordhoff-Straße", "Theodor-Heuss-Allee", "Rudolf-Diesel-Straße",
    "Schulze-Delitzsch-Straße",
)

def plen(pts):
    return sum(math.hypot(pts[i+1][0]-pts[i][0], pts[i+1][2]-pts[i][2]) for i in range(len(pts)-1))

for nm in arterials:
    es = [e for e in edges if e["n"] == nm]
    print(f"\n=== {nm} ({len(es)} edges) ===")
    for e in sorted(es, key=lambda x: -plen(x["pts"])):
        L = plen(e["pts"])
        p0, p1 = e["pts"][0], e["pts"][-1]
        if L < 8: continue
        print(f"  e={e['id']:6d} L={L:5.1f} ({p0[0]:7.1f},{p0[2]:7.1f})->({p1[0]:7.1f},{p1[2]:7.1f}) lf={e['lf']} lb={e['lb']} lw={e['lw']} w={e['w']} f={e['f']} ca={e['ca']:.1f} cb={e['cb']:.1f} tf={e['tf']!r} tb={e['tb']!r}")
