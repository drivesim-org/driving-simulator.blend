#!/usr/bin/env python3
"""Probe roundabout entry approaches and turn-lane arrow placements with FSB asphalt checks."""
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

def poly_len(pts):
    return sum(math.hypot(pts[i+1][0]-pts[i][0], pts[i+1][2]-pts[i][2]) for i in range(len(pts)-1))

def poly_at(pts, s):
    acc = 0.0
    for i in range(len(pts)-1):
        ax, az = pts[i][0], pts[i][2]; bx, bz = pts[i+1][0], pts[i+1][2]
        L = math.hypot(bx-ax, bz-az)
        if acc + L >= s and L > 1e-6:
            t = (s - acc) / L
            return (ax + (bx-ax)*t, az + (bz-az)*t, (bx-ax)/L, (bz-az)/L)
        acc += L
    ax, az = pts[-2][0], pts[-2][2]; bx, bz = pts[-1][0], pts[-1][2]
    L = math.hypot(bx-ax, bz-az) or 1.0
    return (bx, bz, (bx-ax)/L, (bz-az)/L)

# Roundabout clusters
rbn = [(nid, nd) for nid, nd in nodes.items() if -470<=nd.get("x",9999)<=1275 and -830<=nd.get("z",9999)<=350 and nd.get("t")==4]
visited = set()
clusters = []
for nid, nd in rbn:
    if nid in visited: continue
    q = [nid]; visited.add(nid); grp = []
    while q:
        cur = q.pop(); cnd = nodes[cur]; grp.append((cur, cnd))
        for oid, ond in rbn:
            if oid in visited: continue
            if math.hypot(cnd["x"]-ond["x"], cnd["z"]-ond["z"]) < 55.0:
                visited.add(oid); q.append(oid)
    gids = set(g[0] for g in grp)
    # find edges entering this cluster (one endpoint in gids, one outside, not roundabout edge)
    entries = []
    for eid, ed in edges.items():
        a, b = ed["a"], ed["b"]
        if (a in gids) == (b in gids): continue
        if ed.get("f", 0) & 4: continue
        # which node is in cluster?
        in_node = a if a in gids else b
        out_node = b if a in gids else a
        # edge direction a->b: if b is in cluster, forward (lf) approaches cluster; if a is in cluster, backward lb approaches cluster
        # wait: out/in terminology: arm.out = (edge.a == node). approach is out ? lb>0 : lf>0
        # If b == in_node (edge goes A(outside)->B(cluster)): out=False -> approach is lf>0 (forward)
        # If a == in_node (edge goes A(cluster)->B(outside)): out=True -> approach is lb>0 (backward)
        approach_dir = +1 if in_node == b else -1
        lanes_app = ed.get("lf",0) if approach_dir == +1 else ed.get("lb",0)
        lanes_exit = ed.get("lb",0) if approach_dir == +1 else ed.get("lf",0)
        if lanes_app <= 0: continue
        pts = decode_q(ed.get("q", []))
        L = poly_len(pts) if len(pts) >= 2 else 0
        if L < 6.0: continue
        # place 1.5m before cluster cut from in_node
        cut_in = ed.get("cb", 0) if in_node == b else ed.get("ca", 0)
        s_test = (L - cut_in - 1.8) if approach_dir == +1 else (cut_in + 1.8)
        s_test = max(1.0, min(L - 1.0, s_test))
        px, pz, tx, tz = poly_at(pts, s_test)
        nx, nz = tz, -tx
        W = ed.get("w", 6.5)
        hits = sum(1 for v in np.linspace(-W*0.42, W*0.42, 9) if idx.has_asphalt(px + nx*v, pz + nz*v))
        entries.append((eid, ed.get("n",""), approach_dir, lanes_app, lanes_exit, W, round(px,1), round(pz,1), hits))
    cx = sum(g[1]["x"] for g in grp)/len(grp); cz = sum(g[1]["z"] for g in grp)/len(grp)
    print(f"\nRB cluster ({cx:.1f},{cz:.1f}) nodes={sorted(gids)} entries={len(entries)}")
    for en in entries:
        print("  ", en)
