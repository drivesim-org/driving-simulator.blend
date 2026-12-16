#!/usr/bin/env python3
"""List all signalized nodes (t=3), roundabouts (t=4), and sign-controlled stop lines (t=2 with sl) in redzone."""
import gzip, json, math, os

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

print("=== SIGNALIZED JUNCTIONS (t=3) ===")
for nid, nd in sorted(nodes.items(), key=lambda kv: -kv[1].get("x", 0)):
    x, z = nd.get("x", 9999), nd.get("z", 9999)
    if -470 <= x <= 1275 and -830 <= z <= 350 and nd.get("t") == 3:
        print(f"node {nid}: ({x:.1f}, {z:.1f}) arms={len(nd.get('arms',[]))} sc={nd.get('sc')}")
        for ai, arm in enumerate(nd.get("arms", [])):
            eid = arm["e"]
            ed = edges.get(eid, {})
            sl = arm.get("sl")
            role = arm.get("r")
            if sl is not None and ed:
                px = decode_q(ed.get("q", []))
                if px:
                    # find point at distance sl from node end
                    # determine if edge starts or ends at this node
                    a, b = ed["a"], ed["b"]
                    end_pt = px[0] if a == nid else px[-1]
                    print(f"  arm {ai} e={eid} r={role} sl={sl} n={ed.get('n','')!r} lf={ed.get('lf')} lb={ed.get('lb')} lw={ed.get('lw')} w={ed.get('w')} tf={ed.get('tf','')!r} tb={ed.get('tb','')!r} pt0=({px[0][0]:.1f},{px[0][2]:.1f}) pt-1=({px[-1][0]:.1f},{px[-1][2]:.1f})")

print("\n=== ROUNDABOUTS (t=4) ===")
rbs = []
for nid, nd in sorted(nodes.items()):
    x, z = nd.get("x", 9999), nd.get("z", 9999)
    if -470 <= x <= 1275 and -830 <= z <= 350 and nd.get("t") == 4:
        rbs.append((nid, x, z, nd))
for nid, x, z, nd in rbs:
    armes = [a["e"] for a in nd.get("arms", [])]
    names = sorted(set(edges.get(e, {}).get("n", "") for e in armes if edges.get(e, {}).get("n")))
    print(f"RB node {nid}: ({x:.1f}, {z:.1f}) arms={len(armes)} names={names[:3]}")
