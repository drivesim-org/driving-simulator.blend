#!/usr/bin/env python3
"""Measure flat contiguous lateral runs restricted to walkable FSB materials (7/12/9) or mat2 pads."""
import math, os, sys
import numpy as np

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MZ = os.path.join(REDZONE_DIR, "microzones/mz_arterial_edges")
for _p in (MZ, os.path.join(REDZONE_DIR, "microzones/mz_crosswalks"), REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import fsb_exact as fx, corridor_scan as cs, site_geometry_probe as sgp

idx = fx.ExactFSBIndex()


def flat_runs(name, roi, pts, allowed, half=4.0, step=0.10, stride=3.0, pad=0.28, dmin=0.55, max_dy=0.12):
    poly = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]; x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(round(L / stride)))
        for k in range(n):
            t = k / float(n)
            poly.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    poly.append(pts[-1])
    print(f"\n=== {name} [{roi}] allowed={allowed} stations={len(poly)} ===")
    for i, (x, z) in enumerate(poly):
        if i == 0:
            tx, tz = poly[1][0] - x, poly[1][1] - z
        elif i == len(poly) - 1:
            tx, tz = x - poly[i - 1][0], z - poly[i - 1][1]
        else:
            tx, tz = poly[i + 1][0] - poly[i - 1][0], poly[i + 1][1] - poly[i - 1][1]
        Lt = math.hypot(tx, tz) or 1.0
        tx, tz = tx / Lt, tz / Lt
        nx, nz = -tz, tx
        cols = []
        k0 = int(round(-half / step)); k1 = int(round(half / step))
        for k in range(k0, k1 + 1):
            s = k * step
            qx = x + nx * s; qz = z + nz * s
            h = idx.hits_at(qx, qz)
            ms = sorted(set(m for m, _, _ in h))
            ok = False; y = None
            if ms and 0 not in ms and set(ms).issubset(set(allowed)):
                if not idx.has_asphalt_pad(qx, qz, pad=pad):
                    if all((qx - gx) ** 2 + (qz - gz) ** 2 >= dmin ** 2 for gx, gz in cs.GULLY):
                        if cs.min_dist_existing(roi, qx, qz, max_d=dmin + 0.4) >= dmin:
                            if not fx.in_tha57(qx, qz, pad=1.0) and not (545 <= qx <= 700 and -75 <= qz <= 75):
                                ok = True
                                y = max(v for _, v, _ in h)
            cols.append((s, ok, y, ms))
        # split into runs by ok and height continuity
        runs = []
        cur = []
        for c in cols:
            if c[1] is not None and c[1]:
                if cur and cur[-1][1] and abs(c[2] - cur[-1][2]) <= 0.06 and (c[0] - cur[-1][0]) <= step * 1.5:
                    cur.append(c)
                else:
                    if cur:
                        runs.append(cur)
                    cur = [c]
            else:
                if cur:
                    runs.append(cur); cur = []
        if cur:
            runs.append(cur)
        # keep runs >= 1.2m
        good = []
        for r in runs:
            w = r[-1][0] - r[0][0]
            if w >= 1.15:
                mids = r[len(r) // 2]
                ys = [c[2] for c in r]
                good.append((r[0][0], r[-1][0], w, mids[3], mids[2], min(ys), max(ys), r[0][0]))
        gstr = " | ".join(f"F[{a:+.2f}..{b:+.2f}]w={w:.2f} m={'/'.join(map(str,ms))} y[{ymin:.2f}..{ymax:.2f}]" for a, b, w, ms, ym, ymin, ymax, _ in good)
        if gstr:
            print(f" i={i:02d} ({x:7.2f},{z:7.2f}) {gstr}")


if __name__ == "__main__":
    flat_runs("BK_C4", "birken", [(1128.9, -183.2), (1127.7, -172.5), (1126.8, -164.5), (1125.8, -155.0), (1125.3, -148.6)], [7], half=3.5, stride=4.0)
    flat_runs("NH_C7", "nordhoff", [(1176.2, -369.6), (1173.8, -364.5), (1171.4, -359.0), (1169.0, -353.5), (1166.4, -347.5), (1164.2, -342.0)], [7], half=3.5, stride=4.0)
    flat_runs("AR_East2", "altenritter_e", [(1025.0, -678.5), (1035.0, -678.5), (1045.0, -678.5), (1055.0, -678.5)], [7], half=4.0, stride=4.0)
    flat_runs("AR_East6", "altenritter_e", [(1123.0, -677.2), (1131.0, -677.3), (1139.0, -677.5), (1147.0, -677.6), (1156.0, -677.8)], [7], half=4.0, stride=4.0)
    flat_runs("FEA_W15", "fea", [(234.3, -302.0), (233.6, -288.0), (233.0, -274.0), (232.4, -260.0), (232.0, -244.0), (231.9, -225.0)], [7], half=3.0, stride=5.0)
    flat_runs("FEA_C3", "fea", [(736.0, -291.2), (743.0, -290.6), (750.0, -290.1), (757.0, -289.8), (763.0, -289.6)], [12], half=3.0, stride=4.0)
    flat_runs("FEA_Center", "fea", [(553.2, -238.0), (554.0, -232.0), (555.0, -226.0), (556.0, -222.0)], [7, 9], half=5.0, stride=3.0, max_dy=0.08)
    flat_runs("BK_C7", "birken", [(1070.2, -232.8), (1073.5, -230.0), (1076.6, -227.2), (1079.4, -224.6), (1080.8, -223.4)], [2], half=4.0, stride=2.5)
    flat_runs("NH_C6", "nordhoff", [(1118.8, -449.2), (1116.8, -445.2), (1115.0, -441.2), (1113.2, -437.2), (1111.6, -434.4)], [2], half=3.0, stride=2.5)
    flat_runs("NH_C0", "nordhoff", [(1180.0, -608.6), (1192.0, -604.6), (1208.0, -599.4)], [2], half=4.5, stride=4.0)
    flat_runs("AR_C1", "altenritter_e", [(1004.0, -631.0), (1004.0, -625.0), (1004.0, -619.0), (1004.0, -615.0)], [2], half=4.0, stride=3.0)
    flat_runs("FEA_C3_pad", "fea", [(735.0, -272.8), (746.0, -272.0), (758.0, -271.2), (762.0, -271.0)], [2], half=4.0, stride=4.0)
