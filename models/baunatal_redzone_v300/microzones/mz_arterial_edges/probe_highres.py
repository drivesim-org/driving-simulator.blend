#!/usr/bin/env python3
"""High-res 0.1m scan along x at fixed z rows for candidate corridors; prints free run exact bounds and heights."""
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

def scan_x(roi, zs, x0, x1, step=0.15, pad=0.30):
    for z in zs:
        runs = []
        cur = None
        x = x0
        while x <= x1 + 1e-9:
            h = idx.hits_at(x, z)
            ms = sorted(set(m for m, _, _ in h))
            free = False
            y = None
            if ms and 0 not in ms:
                if not idx.has_asphalt_pad(x, z, pad=pad):
                    d_ex = cs.min_dist_existing(roi, x, z, max_d=0.7)
                    g_ok = all((x - gx) ** 2 + (z - gz) ** 2 >= 0.55 ** 2 for gx, gz in cs.GULLY)
                    if d_ex >= 0.55 and g_ok:
                        free = True
                        y = max(v for _, v, _ in h)
            key = (free, ms[0] if len(ms) == 1 else (tuple(ms) if free else None))
            if cur is not None and cur[0] == key and abs(x - cur[2]) <= step * 1.01:
                cur[2] = x
            else:
                if cur is not None:
                    runs.append(cur)
                cur = [key, x, x]
            x += step
        if cur is not None:
            runs.append(cur)
        rstr = " ".join(f"{'F' if k[0] else 'o'}({k[1] if k[0] else ''})[{s0:.2f}..{s1:.2f}]w={s1-s0:.2f}" if k[0] else f"o[{s0:.2f}..{s1:.2f}]" for k, s0, s1 in runs if (k[0] and s1 - s0 >= 0.5) or (not k[0] and s1 - s0 >= 1.5))
        print(f"z={z:8.1f} {rstr}")

if __name__ == "__main__":
    print("=== Birk Kirchbaunaer east sidewalk ===")
    scan_x("birken", [-182, -176, -170, -164, -158, -152, -147], 1122.0, 1131.0, 0.15, pad=0.30)
    print("\n=== Nordhoff south sidewalk C7 ===")
    scan_x("nordhoff", [-368, -363, -358, -353, -348, -344], 1158.0, 1182.0, 0.15, pad=0.30)
    print("\n=== FEA north corridor z=-314..-312 ===")
    scan_x("fea", [-316.5, -315.5, -314.5, -313.5, -312.5, -311.5], 404.0, 506.0, 0.3, pad=0.30)
    print("\n=== FEA west x=228..238 ===")
    scan_x("fea", [-300, -280, -260, -240, -224], 228.0, 238.0, 0.15, pad=0.30)
    print("\n=== AR east z=-679..-677 ===")
    scan_x("altenritter_e", [-679.0, -678.5, -678.0, -677.5, -677.0], 1022.0, 1162.0, 0.4, pad=0.30)
