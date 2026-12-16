#!/usr/bin/env python3
"""Inspect exact signal stop approach arms and roundabout entry arms with FSB asphalt coverage."""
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
    ax, ay, az = pts[-2]; bx, by, bz = pts[-1]
    L = math.hypot(bx-ax, bz-az) or 1.0
    return (bx, by, bz, (bx-ax)/L, (bz-az)/L)

def poly_len(pts):
    return sum(math.hypot(pts[i+1][0]-pts[i][0], pts[i+1][2]-pts[i][2]) for i in range(len(pts)-1))

print("=== SIGNALIZED APPROACH STOP LINES (isApproach per engine) ===")
for nid, nd in sorted(nodes.items()):
    x, z = nd.get("x", 9999), nd.get("z", 9999)
    if -470 <= x <= 1275 and -830 <= z <= 350 and nd.get("t") == 3:
        for ai, arm in enumerate(nd.get("arms", [])):
            eid = arm["e"]; sl = arm.get("sl"); ed = edges.get(eid)
            if not ed or sl is None: continue
            pts = decode_q(ed.get("q", []))
            if len(pts) < 2: continue
            a, b = ed["a"], ed["b"]
            # out = edge.a == node (loop edge simplification)
            is_out = (a == nid)
            lf, lb = ed.get("lf", 0), ed.get("lb", 0)
            is_approach = (lb > 0) if is_out else (lf > 0)
            if not is_approach: continue
            L = poly_len(pts)
            s_stop = float(sl) if is_out else (L - float(sl))
            if s_stop < 1.0 or s_stop > L - 1.0:
                continue
            px, py, pz, tx, tz = poly_at(pts, s_stop)
            nx, nz = tz, -tx
            W = ed.get("w", 6.2)
            # test across lane band
            from_off = (ed.get("w", 6.2)/2 - ed.get("lb",0)*0)  # simplify: test across W/2
            hits_a = 0; tot = 0
            for v in np.linspace(-W*0.42, W*0.42, 9):
                tot += 1
                if idx.has_asphalt(px + nx*v, pz + nz*v):
                    hits_a += 1
            print(f"node {nid:6d} arm{ai} e={eid:6d} out={int(is_out)} lf={lf} lb={lb} lw={ed.get('lw')} w={W:4.1f} sl={sl:5.2f} s_stop={s_stop:5.1f}/{L:5.1f} pt=({px:7.1f},{pz:7.1f}) asph={hits_a}/{tot} {ed.get('n','')[:22]:22s} tf={ed.get('tf','')!r} tb={ed.get('tb','')!r}")

# Cluster roundabout nodes into groups by proximity
rbn = [(nid, nd) for nid, nd in nodes.items() if -470<=nd.get("x",9999)<=1275 and -830<=nd.get("z",9999)<=350 and nd.get("t")==4]
print(f"\n=== ROUNDABOUT CLUSTERS (from {len(rbn)} t=4 nodes) ===")
visited = set()
clusters = []
for nid, nd in rbn:
    if nid in visited: continue
    q = [nid]; visited.add(nid); grp = []
    while q:
        cur = q.pop()
        cnd = nodes[cur]; grp.append((cur, cnd))
        for other_id, ond in rbn:
            if other_id in visited: continue
            if math.hypot(cnd["x"]-ond["x"], cnd["z"]-ond["z"]) < 55.0:
                visited.add(other_id); q.append(other_id)
    cx = sum(g[1]["x"] for g in grp)/len(grp)
    cz = sum(g[1]["z"] for g in grp)/len(grp)
    clusters.append((cx, cz, grp))
    # find approach edges entering cluster nodes (not roundabout edges themselves)
    gids = set(g[0] for g in grp)
    app = []
    for gid, gnd in grp:
        for arm in gnd.get("arms", []):
            eid = arm["e"]; ed = edges.get(eid)
            if not ed: continue
            if (ed.get("f", 0) & 4): continue  # skip roundabout ring edge itself
            a, b = ed["a"], ed["b"]
            if (a in gids) and (b in gids): continue
            pts = decode_q(ed.get("q", []))
            if len(pts) < 2: continue
            L = poly_len(pts)
            app.append((gid, eid, ed.get("n",""), ed.get("lf"), ed.get("lb"), ed.get("w"), L))
    print(f"Cluster center=({cx:7.1f},{cz:7.1f}) nodes={sorted(gids)} approaches={len(app)}")
    for ainfo in app[:6]:
        print("  app:", ainfo)
