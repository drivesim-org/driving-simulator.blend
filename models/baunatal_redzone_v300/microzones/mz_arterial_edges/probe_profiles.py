#!/usr/bin/env python3
"""Probe lateral height/mat profiles along chosen corridors to pick smooth lanes."""
import os, sys, math
import numpy as np

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MZ = os.path.join(REDZONE_DIR, "microzones/mz_arterial_edges")
for _p in (MZ, os.path.join(REDZONE_DIR, "microzones/mz_crosswalks"), REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import fsb_exact as fx, corridor_scan as cs

idx = fx.ExactFSBIndex()

def free_info(qx, qz, roi, pad=0.30, d_min=0.55):
    h = idx.hits_at(qx, qz)
    ms = sorted(set(m for m, _, _ in h))
    if not ms or 0 in ms:
        return None
    if idx.has_asphalt_pad(qx, qz, pad=pad):
        return None
    if fx.in_tha57(qx, qz, pad=1.0) or (545 <= qx <= 705 and -75 <= qz <= 75):
        return None
    for gx, gz in cs.GULLY:
        if (qx - gx) ** 2 + (qz - gz) ** 2 < max(0.55, d_min) ** 2:
            return None
    if cs.min_dist_existing(roi, qx, qz, max_d=d_min + 0.4) < d_min:
        return None
    ys = [v for _, v, _ in h]
    return (tuple(ms), max(ys), min(ys))

def profile_stations(name, roi, x0, z0, x1, z1, stride=6.0, half=4.0, step=0.2, pad=0.30, d_min=0.55):
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    tx, tz = dx / L, dz / L
    nx, nz = -tz, tx
    print(f"\n=== {name} [{roi}] L={L:.1f} n=({nx:+.2f},{nz:+.2f}) ===")
    t = 0.0
    while t <= L + 1e-6:
        cx = x0 + tx * t; cz = z0 + tz * t
        row = []
        s = -half
        while s <= half + 1e-9:
            qx = cx + nx * s; qz = cz + nz * s
            info = free_info(qx, qz, roi, pad, d_min)
            if info is None:
                row.append((s, None, None, None))
            else:
                row.append((s, info[0], info[1], info[2]))
            s += step
        # collect contiguous free runs and print y range and max intra-run slope
        runs = []
        cur = []
        for r in row:
            if r[1] is not None:
                cur.append(r)
            else:
                if cur:
                    runs.append(cur); cur = []
        if cur:
            runs.append(cur)
        rstrs = []
        for run in runs:
            if run[-1][0] - run[0][0] < 0.3:
                continue
            ys = [v[2] for v in run]
            mats_str = "/".join(str(m) for m in run[len(run) // 2][1])
            rstrs.append(f"[{run[0][0]:+.1f}..{run[-1][0]:+.1f}] y[{min(ys):.2f}..{max(ys):.2f}] m={mats_str}")
        print(f" t={t:5.1f} ({cx:7.1f},{cz:7.1f}) " + " | ".join(rstrs))
        t += stride

if __name__ == "__main__":
    profile_stations("NH_C7", "nordhoff", 1176.0, -370.0, 1164.0, -341.0, 4.0, 2.0)
    profile_stations("BK_C4", "birken", 1128.9, -184.0, 1125.4, -147.0, 4.0, 2.0)
    profile_stations("AR_East2", "altenritter_e", 1024.0, -678.5, 1056.0, -678.5, 4.0, 2.0)
    profile_stations("AR_East6", "altenritter_e", 1122.0, -677.2, 1158.0, -677.8, 4.0, 2.0)
    profile_stations("FEA_W15", "fea", 233.8, -304.0, 231.9, -222.0, 6.0, 1.6)
    profile_stations("FEA_North", "fea", 408.0, -312.7, 492.0, -317.0, 6.0, 2.0)
    profile_stations("NH_C0", "nordhoff", 1178.0, -609.0, 1212.0, -598.0, 5.0, 4.0)
    profile_stations("NH_C6", "nordhoff", 1119.0, -449.2, 1112.2, -434.5, 3.0, 2.0)
    profile_stations("AR_C1", "altenritter_e", 1004.0, -632.0, 1004.0, -614.0, 3.0, 3.0)
    profile_stations("FEA_Center", "fea", 556.0, -234.0, 557.5, -223.0, 2.5, 4.0)
    profile_stations("BK_C6", "birken", 1056.0, -282.0, 1062.0, -264.0, 3.0, 2.5)
    profile_stations("BK_C7", "birken", 1070.0, -233.0, 1082.0, -222.5, 2.5, 3.5)
