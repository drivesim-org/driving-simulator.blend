#!/usr/bin/env python3
# trace_mz26_curbs.py -- Dense asphalt boundary trace + curb gap candidate generator for MZ-26.
# Strictly ASCII / English. Zero Cyrillic.
import json
import math
import os
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
META = json.load(open(os.path.join(BASE_DIR, "mz26_grid_meta.json")))
GX0, GZ0, RES = float(META["gx0"]), float(META["gz0"]), float(META["res"])
ASPH = np.load(os.path.join(BASE_DIR, "mz26_asph_grid.npy"))
NZ, NX = ASPH.shape


def is_asph_world(x, z):
    i = int(round((x - GX0) / RES))
    j = int(round((z - GZ0) / RES))
    if 0 <= i < NX and 0 <= j < NZ:
        return bool(ASPH[j, i])
    return False


def march_squares():
    def val(j, i):
        if 0 <= j < NZ and 0 <= i < NX:
            return 1 if ASPH[j, i] else 0
        return 0

    def inside(j, i):
        return 0 <= j < NZ and 0 <= i < NX and bool(ASPH[j, i])

    adj = {}
    for j in range(NZ):
        for i in range(NX):
            if not ASPH[j, i]:
                continue
            if not inside(j - 1, i):
                adj.setdefault((i, j), []).append((i + 1, j))
            if not inside(j, i + 1):
                adj.setdefault((i + 1, j), []).append((i + 1, j + 1))
            if not inside(j + 1, i):
                adj.setdefault((i + 1, j + 1), []).append((i, j + 1))
            if not inside(j, i - 1):
                adj.setdefault((i, j + 1), []).append((i, j))
    loops = []
    visited = set()
    for start, nbrs in adj.items():
        for nb in nbrs:
            if (start, nb) in visited:
                continue
            loop = [start]
            cur = start
            nxt = nb
            visited.add((cur, nxt))
            while True:
                loop.append(nxt)
                if nxt == start:
                    break
                cand = [q for q in adj.get(nxt, []) if (nxt, q) not in visited]
                if not cand:
                    break
                cur = nxt
                nxt = cand[0]
                visited.add((cur, nxt))
            if len(loop) >= 5:
                loops.append(loop)
    return loops


def simplify_dp(pts, eps):
    if len(pts) <= 2:
        return pts
    ax, az = pts[0]
    bx, bz = pts[-1]
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    maxd = -1.0
    idx = 0
    for i in range(1, len(pts) - 1):
        px, pz = pts[i]
        if L < 1e-9:
            d = math.hypot(px - ax, pz - az)
        else:
            d = abs(dz * px - dx * pz + bx * az - bz * ax) / L
        if d > maxd:
            maxd = d
            idx = i
    if maxd > eps:
        left = simplify_dp(pts[: idx + 1], eps)
        right = simplify_dp(pts[idx:], eps)
        return left[:-1] + right
    return [pts[0], pts[-1]]


def dp_closed(pts, eps):
    n = len(pts)
    if n < 6:
        return pts
    p0 = pts[0]
    far_i = max(range(n), key=lambda k: (pts[k][0] - p0[0]) ** 2 + (pts[k][1] - p0[1]) ** 2)
    a = simplify_dp(pts[: far_i + 1], eps)
    b = simplify_dp(pts[far_i:] + [pts[0]], eps)
    return a[:-1] + b[:-1]


def main():
    loops = march_squares()
    out = []
    for li, loop in enumerate(loops):
        world = [(GX0 + i * RES, GZ0 + j * RES) for (i, j) in loop]
        if len(world) < 8:
            continue
        L = sum(math.hypot(world[k + 1][0] - world[k][0], world[k + 1][1] - world[k][1]) for k in range(len(world) - 1))
        if L < 12.0:
            continue
        simp = dp_closed(world[:-1], 0.20)
        simp = [[round(x, 2), round(z, 2)] for x, z in simp]
        print(f"loop {li}: perimeter={L:.1f}m pts={len(simp)}")
        out.append({"loop": li, "len": round(L, 1), "pts": simp})
    with open(os.path.join(BASE_DIR, "mz26_dense_contours.json"), "w", encoding="ascii") as f:
        json.dump(out, f, indent=1)
    print("saved mz26_dense_contours.json")


if __name__ == "__main__":
    main()
