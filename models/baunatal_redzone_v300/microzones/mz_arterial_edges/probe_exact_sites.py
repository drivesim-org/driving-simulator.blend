#!/usr/bin/env python3
"""Exact FSB site probe: cross-sections across each candidate strip."""
import os, sys, math
import numpy as np

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MZ = os.path.join(REDZONE_DIR, "microzones/mz_arterial_edges")
for _p in (MZ, os.path.join(REDZONE_DIR, "microzones/mz_crosswalks"), REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import fsb_exact as fx

idx = fx.ExactFSBIndex()

def ascii_line(cx, cz, tx, tz, half_len=4.5, step=0.25):
    """Print exact FSB mats along tangent direction at (cx,cz)."""
    chars = []
    for k in range(int(-half_len / step), int(half_len / step) + 1):
        s = k * step
        x = cx + tx * s; z = cz + tz * s
        h = idx.hits_at(x, z)
        ms = sorted(set(m for m, _, _ in h))
        if not ms:
            c = "~"
        elif 0 in ms:
            c = "#"
        elif len(ms) == 1:
            c = str(ms[0])[-1]
        else:
            c = "X"
        chars.append(c)
    return "".join(chars)

def ascii_cross(cx, cz, nx, nz, half=4.0, step=0.25):
    return ascii_line(cx, cz, nx, nz, half_len=half, step=step)

def probe_strip(name, x0, z0, x1, z1, cross_half=5.0, n_cross=5):
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    tx, tz = dx / L, dz / L
    nx, nz = -tz, tx
    print(f"\n=== {name} ({x0:.1f},{z0:.1f})->({x1:.1f},{z1:.1f}) L={L:.1f}m cross_half={cross_half} ===")
    # print header
    ks = range(int(-cross_half / 0.25), int(cross_half / 0.25) + 1)
    hdr = "".join(str(int(abs(k) // 4) % 10) if k % 4 == 0 else " " for k in ks)
    print("        " + hdr)
    for i in range(n_cross + 1):
        t = i / float(n_cross) if n_cross else 0.0
        cx = x0 + dx * t; cz = z0 + dz * t
        s = ascii_cross(cx, cz, nx, nz, cross_half, 0.25)
        print(f" t={t:.2f} ({cx:7.1f},{cz:7.1f}) {s}")

if __name__ == "__main__":
    # Candidate cycle strips
    probe_strip("FEA_C7_west", 234.5, -304.0, 234.5, -222.0, cross_half=3.0, n_cross=8)
    probe_strip("BK_C4_east", 1126.5, -184.0, 1125.5, -148.0, cross_half=3.0, n_cross=8)
    probe_strip("BK_C6", 1056.0, -282.0, 1062.0, -264.0, cross_half=3.0, n_cross=4)
    probe_strip("NH_C7_south", 1176.0, -370.0, 1164.5, -341.0, cross_half=3.0, n_cross=6)
    probe_strip("AR_C2_C6", 1028.0, -678.0, 1150.0, -678.5, cross_half=4.0, n_cross=8)
    probe_strip("FEA_C4_north", 410.0, -313.5, 498.0, -318.0, cross_half=4.5, n_cross=8)
    probe_strip("FEA_C2_center", 551.0, -268.0, 557.5, -224.0, cross_half=4.5, n_cross=5)
    probe_strip("FEA_C13_west", 224.5, -268.0, 225.5, -226.0, cross_half=5.0, n_cross=5)
    probe_strip("FEA_C3_embank", 742.0, -290.0, 762.0, -290.0, cross_half=4.0, n_cross=4)
    probe_strip("BK_C7_curve", 1070.0, -233.0, 1082.0, -222.5, cross_half=4.0, n_cross=4)
    probe_strip("NH_C6_median", 1112.0, -451.0, 1120.0, -435.0, cross_half=5.0, n_cross=4)
    probe_strip("AR_C1_patch", 1004.0, -631.0, 1004.0, -615.0, cross_half=5.0, n_cross=4)
    probe_strip("AR_C7_west", 642.5, -641.0, 642.5, -611.0, cross_half=4.0, n_cross=5)
    probe_strip("NH_C0_junction", 1180.0, -608.0, 1210.0, -598.0, cross_half=5.0, n_cross=5)
