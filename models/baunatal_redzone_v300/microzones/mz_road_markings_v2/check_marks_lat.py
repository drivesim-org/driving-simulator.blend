#!/usr/bin/env python3
import numpy as np, math, json, os
BASE = os.path.dirname(os.path.abspath(__file__))
CACHE = np.load(os.path.join(BASE, "fsb12_cache.npz"))
m20 = CACHE["marks20"]
net = json.load(open(os.path.join(BASE, "road_net_cache.json")))
for eid in (224585, 813, 144192, 285497, 208383):
    e = next(x for x in net["edges"] if x["id"]==eid)
    p0, p1 = np.array(e["pts"][0]), np.array(e["pts"][-1])
    print(f"\n=== e={eid} {e['n']} lf={e['lf']} lb={e['lb']} lw={e['lw']} w={e['w']} tf={e['tf']!r} tb={e['tb']!r} ===")
    dx, dz = p1[0]-p0[0], p1[2]-p0[2]
    L = math.hypot(dx, dz)
    tx, tz = dx/L, dz/L
    # average along the whole edge every 2m
    mc = m20.mean(axis=1)
    for s in np.linspace(0.2*L, 0.8*L, 3):
        px = p0[0] + tx*s; pz = p0[2] + tz*s
        rel_x = mc[:,0] - px; rel_z = mc[:,2] - pz
        along = rel_x*tx + rel_z*tz
        lat = rel_x*tz - rel_z*tx  # positive = LEFT of A->B
        sel = (np.abs(along) < 1.5) & (np.abs(lat) < 9.0)
        if sel.sum():
            vals = np.sort(lat[sel])
            # cluster peaks
            bins = np.arange(-8.5, 9.0, 1.0)
            hist, _ = np.histogram(vals, bins=bins)
            peaks = [(round(float(bins[i]),1), int(hist[i])) for i in range(len(hist)) if hist[i]>=2]
            print(f"  s={s:5.1f} ({px:7.1f},{pz:7.1f}): n={sel.sum():3d} peaks(L+ R-)={peaks}")
