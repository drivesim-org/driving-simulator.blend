#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analyze FSB road/kerb network and free plots in MZ-16 (wx [645,900], wz [-805,-640]).
Produces mz16_layout.json with:
  - free kerb/sidewalk boundary chains (ordered polylines)
  - verified free building plots
  - existing mask bounds
Strictly ASCII / English.
"""
import json, math, os, sys
from collections import defaultdict, deque
import numpy as np
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300")
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
import redzone_common as rc
import baunatal_core_fsb_utils as fsu

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BBOX = (645.0, 900.0, -805.0, -640.0)
TILE = "/home/user/.cache/drivesim-map/tiles/401_398.fsb"

hdr, payload = fsu._read_fsb(TILE)
secs = hdr["sections"]
tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
gp_i = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
gp = np.column_stack([tcx + gp_i[:, 0] * 0.02, yb + gp_i[:, 1] * 0.01, tcz + gp_i[:, 2] * 0.02])
gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
ga8 = fsu._decode_section(payload, secs["ground_a8"])
mats = ga8[gidx[:, 0]]
tris = gp[gidx]

rz = rc.RedZoneMask()
lm = json.load(open(rc.LANDMARKS_JSON))
ov_masks = []
for b in lm.get("buildings", []):
    bid = b["id"]
    for mm in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
        if mm["maxX"] > BBOX[0] and mm["minX"] < BBOX[1] and mm["maxZ"] > BBOX[2] and mm["minZ"] < BBOX[3]:
            ov_masks.append((bid, float(mm["minX"]), float(mm["maxX"]), float(mm["minZ"]), float(mm["maxZ"])))

def in_ov(x, z, pad=0.0):
    for bid, x0, x1, z0, z1 in ov_masks:
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            return True
    return False

def is_free(x, z, pad=0.0):
    if not (BBOX[0] + 0.8 <= x <= BBOX[1] - 0.8 and BBOX[2] + 0.8 <= z <= BBOX[3] - 0.8):
        return False
    if not rz.contains(x, z):
        return False
    if in_ov(x, z, pad):
        return False
    return True

# 1) Connected components of mat 8 (GM_KERB) triangles in bbox
inb = (mats == 8) & (
    (tris[:, :, 0].max(1) >= BBOX[0]) & (tris[:, :, 0].min(1) <= BBOX[1]) &
    (tris[:, :, 2].max(1) >= BBOX[2]) & (tris[:, :, 2].min(1) <= BBOX[3])
)
kt = tris[inb]
key2v = {}
vid = []
for pt in kt.reshape(-1, 3):
    k = (int(round(pt[0] * 20)), int(round(pt[1] * 20)), int(round(pt[2] * 20)))
    if k not in key2v:
        key2v[k] = len(key2v)
    vid.append(key2v[k])
tidx = np.array(vid).reshape(-1, 3)
adj = defaultdict(list)
for ti, t in enumerate(tidx):
    adj[t[0]].append(ti); adj[t[1]].append(ti); adj[t[2]].append(ti)
vis = np.zeros(len(tidx), dtype=bool)
comps = []
for ti in range(len(tidx)):
    if vis[ti]: continue
    q = deque([ti]); vis[ti] = True; ct = []
    while q:
        u = q.popleft(); ct.append(u)
        for v in tidx[u]:
            for nt in adj[v]:
                if not vis[nt]: vis[nt] = True; q.append(nt)
    pts = np.unique(np.round(kt[ct].reshape(-1, 3), 2), axis=0)
    comps.append(pts)

# Print kerb boundary outline of each big free component via ordered nearest-neighbor path
print("=== FSB GM_KERB chains & free fractions ===")
kerb_chains = []
for ci, pts in enumerate(comps):
    if len(pts) < 12:
        continue
    free_pts = [p for p in pts if is_free(float(p[0]), float(p[2]))]
    if len(free_pts) < 10:
        continue
    fp = np.array([[p[0], p[1], p[2]] for p in free_pts], dtype=np.float64)
    print(f"chain #{ci}: total={len(pts)} free={len(free_pts)} x=[{fp[:,0].min():.1f},{fp[:,0].max():.1f}] z=[{fp[:,2].min():.1f},{fp[:,2].max():.1f}] y=[{fp[:,1].min():.1f},{fp[:,1].max():.1f}]")

# 2) Search for connected free pockets among mat 9 (verge) + unknown (-1), excluding M in (0,7,8)
# Use 2m grid free sampling inside bbox, checking exact free mat via ts
ts = fsu.FSBSurfaceSampler([(401, 398)], 777.5, -721.7, roi=(600, 960, -850, -600))
def mat_at(x, z):
    cell = float(ts.cell_size)
    cx = int(math.floor(x / cell)); cz = int(math.floor(z / cell))
    for tid in ts.grid.get((cx, cz), ()):
        if ts._bary_tri_y(ts.tris[tid], x, z) is not None:
            return int(ts.tri_mats[tid])
    return -1

# Identify large free non-asphalt pockets (candidates for curbs, houses, walls, hedges)
# Print every 10m along z: free sidewalk/kerb (mat 7/8) and free verge (mat 9) x-intervals
print("\n=== Free FSB mat 8 (kerb) & mat 7 (sidewalk) intervals per z (2m step) ===")
for z in range(-795, -639, 5):
    runs8, runs7 = [], []
    for m_id, runs in ((8, runs8), (7, runs7)):
        in_r = False; xs = None
        for x in range(645, 901, 2):
            ok = (mat_at(float(x), float(z)) == m_id) and is_free(float(x), float(z))
            if ok and not in_r:
                in_r = True; xs = x
            elif not ok and in_r:
                in_r = False
                if x - xs >= 4:
                    runs.append((xs, x - 2))
        if in_r and 900 - xs >= 4:
            runs.append((xs, 900))
    if runs8 or runs7:
        s8 = ", ".join(f"[{a}..{b}]" for a, b in runs8)
        s7 = ", ".join(f"[{a}..{b}]" for a, b in runs7)
        print(f"z={z:4d}: kerb8={s8:35s} side7={s7}")
