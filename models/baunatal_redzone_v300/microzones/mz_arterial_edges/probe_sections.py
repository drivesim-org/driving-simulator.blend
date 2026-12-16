#!/usr/bin/env python3
"""Precise cross-section explorer with world coords, mats, heights, existing clearance."""
import math, os, sys, json
import numpy as np

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MZ = os.path.join(REDZONE_DIR, "microzones/mz_arterial_edges")
for _p in (MZ, os.path.join(REDZONE_DIR, "microzones/mz_crosswalks"), REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import fsb_exact as fx, corridor_scan as cs

idx = fx.ExactFSBIndex()

def show_section(roi, cx, cz, tx, tz, half=5.0, step=0.25):
    L = math.hypot(tx, tz); tx, tz = tx / L, tz / L
    nx, nz = -tz, tx
    print(f"\n[{roi}] section at ({cx:.2f},{cz:.2f}) t=({tx:+.2f},{tz:+.2f}) n=({nx:+.2f},{nz:+.2f}) half={half}")
    ks = range(int(-half / step), int(half / step) + 1)
    hdr = "".join(str(int(round(s)) % 10) if abs(s - round(s)) < 1e-6 else " " for s in (k * step for k in ks))
    print("  s:   " + hdr)
    row = []
    details = []
    for k in ks:
        s = k * step
        qx = cx + nx * s; qz = cz + nz * s
        h = idx.hits_at(qx, qz)
        ms = sorted(set(m for m, _, _ in h))
        ys = [y for _, y, _ in h]
        if not ms:
            ch = "~"
        elif 0 in ms:
            ch = "#"
        else:
            # check free
            pad_hit = idx.has_asphalt_pad(qx, qz, pad=0.25)
            d_ex = cs.min_dist_existing(roi, qx, qz, max_d=0.7)
            g_ok = all((qx - gx) ** 2 + (qz - gz) ** 2 >= 0.55 ** 2 for gx, gz in cs.GULLY)
            cat = "F" if (not pad_hit and d_ex >= 0.5 and g_ok) else "."
            ch = f"{cat}{ms[0]}" if len(ms) == 1 else f"{cat}X"
        row.append((s, qx, qz, ms, ys, ch))
    print("  ch:   " + "".join(r[5] for r in row))
    # print free runs with world coords
    i = 0
    while i < len(row):
        if row[i][5].startswith("F"):
            j = i
            while j + 1 < len(row) and row[j + 1][5].startswith("F"):
                j += 1
            r0, r1 = row[i], row[j]
            mid = row[(i + j) // 2]
            print(f"   FREE s=[{r0[0]:+.2f}..{r1[0]:+.2f}] width={r1[0]-r0[0]:.2f}m mat={mid[3]} world=({r0[1]:.2f},{r0[2]:.2f})->({r1[1]:.2f},{r1[2]:.2f}) y={mid[4][0]:.2f}" if mid[4] else "")
            i = j + 1
        else:
            i += 1

if __name__ == "__main__":
    # FEA north corridor stations
    for x in (410, 430, 450, 470, 490):
        z = -313.5 - (x - 408) * (4.5 / 94.0)
        show_section("fea", x, z, 1.0, -0.048, half=3.5, step=0.25)
    # FEA west corridor stations
    for z in (-300, -280, -260, -240, -224):
        x = 234.4 - (z + 306) * 0.025
        show_section("fea", x, z, -0.02, 1.0, half=3.0, step=0.25)
    # BK Kirchbaunaer stations
    for z in (-182, -166, -150):
        x = 1126.7 - (z + 181) * 0.09
        show_section("birken", x, z, -0.07, 1.0, half=3.5, step=0.25)
    # NH south stations
    for z in (-368, -356, -346):
        x = 1175.5 - (-366 - z) * 0.36
        show_section("nordhoff", x, z, -0.36, 0.93, half=3.0, step=0.25)
    # AR east stations
    for x in (1030, 1050, 1128, 1146):
        z = -678.0 if x < 1090 else -678.3
        show_section("altenritter_e", x, z, 1.0, 0.0, half=4.5, step=0.25)
    # NH median C6 wide section
    for z, x in ((-448, 1113), (-444, 1115.5), (-440, 1118)):
        show_section("nordhoff", x, z, -0.43, 0.90, half=12.0, step=0.5)
    # AR C1 patch wide section
    show_section("altenritter_e", 1004, -622, 0.0, 1.0, half=6.0, step=0.25)
