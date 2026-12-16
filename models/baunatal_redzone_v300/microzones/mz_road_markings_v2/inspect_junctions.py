#!/usr/bin/env python3
"""Inspect red-zone nodes, signals, stopRec (sl), roundabouts, and turn:lanes."""
import gzip, json, math, os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
nodes = {}
edges = {}
signals = []
for fn in ("49_49.json.gz", "49_50.json.gz", "50_49.json.gz", "50_50.json.gz"):
    d = json.load(gzip.open("/home/user/.cache/drivesim-map/w/" + fn, "rt"))
    for nid, nd in d["nodes"]:
        nodes[nid] = nd
    for eid, ed in d["edges"]:
        edges[eid] = ed
    for sid, sd in d.get("signals", []):
        signals.append((sid, sd))

# Node 't' control values: check CTRL_* in types.h
# Let's count node types in redzone
from collections import Counter
ct = Counter()
rns = []
for nid, nd in nodes.items():
    x, z = nd["x"], nd["z"]
    if -470 <= x <= 1275 and -830 <= z <= 350:
        ct[nd.get("t", -1)] += 1
        if nd.get("t", 0) in (1, 2, 3, 4, 5):
            rns.append((nid, nd))
print("Redzone node types:", dict(ct))

# Print nodes with signals (t==1?) and roundabout (t==2? 4?)
# Check CTRL_ enum in types.h separately; print sample nodes
for tval in sorted(ct.keys()):
    sample = [nd for nd in nodes.values() if nd.get("x",9999) and -470<=nd["x"]<=1275 and -830<=nd["z"]<=350 and nd.get("t",-1)==tval][:3]
    print(f"  t={tval} count={ct[tval]} sample coords:", [(round(s['x'],1), round(s['z'],1), len(s.get('arms',[])), [a.get('sl') for a in s.get('arms',[])][:4]) for s in sample])
