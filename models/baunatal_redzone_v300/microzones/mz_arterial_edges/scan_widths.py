#!/usr/bin/env python3
"""Stationwise exact free-interval scan along candidate corridors."""
import os, sys, math, json
import numpy as np

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MZ = os.path.join(REDZONE_DIR, "microzones/mz_arterial_edges")
for _p in (MZ, os.path.join(REDZONE_DIR, "microzones/mz_crosswalks"), REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import fsb_exact as fx, corridor_scan as cs

idx = fx.ExactFSBIndex()

def free_info(qx, qz, roi, pad=0.28, d_min=0.55):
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
    y = max(v for _, v, _ in h)
    return (tuple(ms), y)

def scan_corridor(name, roi, x0, z0, x1, z1, stride=3.0, half=4.5, step=0.1, pad=0.28, d_min=0.55):
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    tx, tz = dx / L, dz / L
    nx, nz = -tz, tx
    print(f"\n=== {name} [{roi}] ({x0:.1f},{z0:.1f})->({x1:.1f},{z1:.1f}) L={L:.1f} ===")
    n_st = int(L / stride)
    for i in range(n_st + 1):
        t = i * stride
        cx = x0 + tx * t; cz = z0 + tz * t
        # find free runs along s
        runs = []
        cur = None
        k = int(round(-half / step))
        kmax = int(round(half / step))
        prev_s = None
        while k <= kmax:
            s = k * step
            qx = cx + nx * s; qz = cz + nz * s
            info = free_info(qx, qz, roi, pad, d_min)
            if info is not None:
                if cur is not None and prev_s is not None and s - prev_s <= step * 1.05:
                    cur[3] = s
                else:
                    if cur is not None:
                        runs.append(cur)
                    cur = [s, s, info, s]
                prev_s = s
            k += 1
        if cur is not None:
            runs.append(cur)
        # choose longest run width >= 1.0
        rstr = " ".join(f"F[{r[0]:+.1f}..{r[3]:+.1f}]w={r[3]-r[0]:.2f}m y={r[2][1]:.2f} m={r[2][0]}" for r in runs if r[3] - r[0] >= 0.8)
        if rstr:
            print(f" t={t:5.1f} ({cx:7.1f},{cz:7.1f}) {rstr}")

if __name__ == "__main__":
    scan_corridor("FEA_W15", "fea", 233.8, -304.0, 231.9, -222.0, stride=4.0, half=2.5)
    scan_corridor("BK_Kirchbaunaer", "birken", 1128.9, -184.0, 1125.4, -147.0, stride=4.0, half=3.0)
    scan_corridor("AR_East2", "altenritter_e", 1024.0, -678.5, 1056.0, -678.5, stride=4.0, half=4.5)
    scan_corridor("AR_East6", "altenritter_e", 1122.0, -677.2, 1158.0, -677.8, stride=4.0, half=4.0)
    scan_corridor("FEA_North", "fea", 408.0, -312.7, 432.0, -312.3, stride=4.0, half=3.0)
    scan_corridor("FEA_North2", "fea", 432.0, -312.3, 494.0, -317.2, stride=4.0, half=3.0)
    scan_corridor("FEA_Center", "fea", 551.0, -268.0, 557.5, -224.0, stride=4.0, half=4.5)
    scan_corridor("NH_C7", "nordhoff", 1176.0, -370.0, 1164.0, -341.0, stride=3.0, half=3.0)
    scan_corridor("NH_C6", "nordhoff", 1117.0, -450.0, 1114.0, -434.0, stride=2.0, half=4.0)
    scan_corridor("NH_C0", "nordhoff", 1178.0, -609.0, 1212.0, -598.0, stride=4.0, half=4.0)
    scan_corridor("AR_C1", "altenritter_e", 1004.0, -632.0, 1004.0, -614.0, stride=2.0, half=5.0)
    scan_corridor("BK_C7", "birken", 1070.0, -233.0, 1082.0, -222.5, stride=2.0, half=4.0)
