#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Nezavisimyi (post-hoc) audit razvernutykh GLB zony Kassel North / Vellmar:
proveryaet REALNUYU geometriyu GLB (a ne tolko statistiku ekstraktora) protiv
zhivykh .fsb dorog/trotuarov i masok drugikh landmarks.

- road_hits_ground: treugolniki GLB na urovne zemli (<= 0.6 m nad relefom),
  chi XZ-proektsiya pokryvaet yacheiki dorogi/trotuara .fsb (s erodirovaniem 1 yacheiki).
- overhang_cells: vysokie elementy (karnizy/markizy) nad trotuarom - tolko informatsiya.
- Proverka: vse vershiny vnutri granits zony, net peresechenii masok s chuzhimi landmarks.
"""
import fcntl
import json
import math
import os
import struct
import sys

import numpy as np

WORK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_north_vellmar_v300"
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
import baunatal_core_fsb_utils as fsu  # noqa: E402

GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
LM_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
LOCK = "/tmp/drivesim_landmarks.lock"
ZX0, ZX1, ZZ0, ZZ1 = 1600.0, 7400.0, -11400.0, -7250.0
STEP = 0.5

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def read_glb(path):
    raw = open(path, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    gl = json.loads(raw[20:20 + jlen])
    boff = 20 + jlen
    blen = struct.unpack_from("<I", raw, boff)[0]
    return gl, raw[boff + 8: boff + 8 + blen]


def accessor(gl, binb, idx):
    a = gl["accessors"][idx]
    bv = gl["bufferViews"][a["bufferView"]]
    dt = np.dtype(CT[a["componentType"]])
    nc = NC[a["type"]]
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride", 0)
    if stride and stride != dt.itemsize * nc:
        arr = np.zeros((a["count"], nc), dtype=dt)
        for i in range(a["count"]):
            arr[i] = np.frombuffer(binb, dtype=dt, count=nc, offset=off + i * stride)
    else:
        arr = np.frombuffer(binb, dtype=dt, count=a["count"] * nc, offset=off).reshape(a["count"], nc)
    arr = arr.astype(np.float64)
    if a.get("normalized"):
        arr /= float(np.iinfo(dt).max)
    return arr


def node_mats(gl):
    """Mirovye matritsy uzlov (TRS / matrix)."""
    out = {}

    def trs(n):
        if "matrix" in n:
            return np.array(n["matrix"], dtype=np.float64).reshape(4, 4).T
        t = np.eye(4)
        t[:3, 3] = n.get("translation", [0, 0, 0])
        x, y, z, w = n.get("rotation", [0, 0, 0, 1])
        r = np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ])
        s = np.diag(n.get("scale", [1, 1, 1]))
        m = np.eye(4)
        m[:3, :3] = r @ s
        return t @ m

    def walk(i, parent):
        m = parent @ trs(gl["nodes"][i])
        out[i] = m
        for c in gl["nodes"][i].get("children", []):
            walk(c, m)

    for sc in gl.get("scenes", []):
        for r in sc.get("nodes", []):
            walk(r, np.eye(4))
    return out


def raster_tri(grid, gx0, gz0, nx, nz, tri):
    xs, zs = tri[:, 0], tri[:, 1]
    ix0 = max(0, int((xs.min() - gx0) / STEP))
    ix1 = min(nx - 1, int((xs.max() - gx0) / STEP))
    iz0 = max(0, int((zs.min() - gz0) / STEP))
    iz1 = min(nz - 1, int((zs.max() - gz0) / STEP))
    if ix1 < ix0 or iz1 < iz0:
        return
    (ax, az), (bx, bz), (cx, cz) = tri
    den = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
    if abs(den) < 1e-9:
        return
    px = gx0 + (np.arange(ix0, ix1 + 1) + 0.5) * STEP
    pz = gz0 + (np.arange(iz0, iz1 + 1) + 0.5) * STEP
    PX, PZ = np.meshgrid(px, pz)
    l1 = ((bz - cz) * (PX - cx) + (cx - bx) * (PZ - cz)) / den
    l2 = ((cz - az) * (PX - cx) + (ax - cx) * (PZ - cz)) / den
    l3 = 1 - l1 - l2
    ins = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
    grid[iz0:iz1 + 1, ix0:ix1 + 1] |= ins


def erode(m):
    e = m.copy()
    e[1:, :] &= m[:-1, :]
    e[:-1, :] &= m[1:, :]
    e[:, 1:] &= m[:, :-1]
    e[:, :-1] &= m[:, 1:]
    return e


def main():
    data = json.load(open(os.path.join(WORK_DIR, "kassel_north_vellmar_data.json")))
    with open(LOCK, "w") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_SH)
        try:
            lm = json.load(open(LM_JSON, encoding="utf-8"))
        finally:
            fcntl.flock(lf.fileno(), fcntl.LOCK_UN)
    ours = {s["id"] for s in data["sectors"]}
    reg = {b["id"]: b for b in lm["buildings"] if b.get("id") in ours}
    others = []
    for b in lm["buildings"]:
        if b.get("id") in ours:
            continue
        ms = list(b.get("masks", []))
        if "mask" in b:
            ms.append(b["mask"])
        for m in ms:
            others.append((b.get("id"), m["minX"], m["maxX"], m["minZ"], m["maxZ"]))
        gm = b.get("groundMask")
        if isinstance(gm, dict) and "minX" in gm:
            others.append((b.get("id") + ":groundMask", gm["minX"], gm["maxX"], gm["minZ"], gm["maxZ"]))
    ok_all = True
    for sec in data["sectors"]:
        sid = sec["id"]
        ax, az = sec["anchor"]
        ay = sec["anchor_y"]
        ent = reg.get(sid)
        assert ent is not None, f"{sid} not registered"
        assert "groundMask" not in ent
        assert abs(ent["x"] - ax) < 0.11 and abs(ent["z"] - az) < 0.11
        gl, binb = read_glb(os.path.join(GLB_DIR, f"{sid}.glb"))
        nm = node_mats(gl)
        tris_w = []
        for ni, m in nm.items():
            n = gl["nodes"][ni]
            if "mesh" not in n:
                continue
            for pr in gl["meshes"][n["mesh"]]["primitives"]:
                pos = accessor(gl, binb, pr["attributes"]["POSITION"])
                pos = (np.c_[pos, np.ones(len(pos))] @ m.T)[:, :3]
                idx = accessor(gl, binb, pr["indices"]).astype(np.int64).reshape(-1, 3) if "indices" in pr else np.arange(len(pos)).reshape(-1, 3)
                tris_w.append(pos[idx])
        T = np.concatenate(tris_w)
        T[:, :, 0] += ax
        T[:, :, 1] += ay
        T[:, :, 2] += az
        xmin, xmax = T[:, :, 0].min(), T[:, :, 0].max()
        zmin, zmax = T[:, :, 2].min(), T[:, :, 2].max()
        in_zone = ZX0 <= xmin and xmax <= ZX1 and ZZ0 <= zmin and zmax <= ZZ1
        # .fsb dorogi/trotuary
        x0, x1, z0, z1 = xmin - 5, xmax + 5, zmin - 5, zmax + 5
        ix0 = int(math.floor((x0 - 45) / 500.0)) + 400
        ix1 = int(math.floor((x1 + 45) / 500.0)) + 400
        iz0 = int(math.floor((z0 - 45) / 500.0)) + 400
        iz1 = int(math.floor((z1 + 45) / 500.0)) + 400
        tids = [(i, j) for i in range(ix0, ix1 + 1) for j in range(iz0, iz1 + 1)]
        fsb = fsu.FSBSurfaceSampler(tids, ax, az, roi=(x0, x1, z0, z1), cell_size=4.0)
        gx0, gz0 = x0, z0
        nx = int((x1 - x0) / STEP) + 1
        nz = int((z1 - z0) / STEP) + 1
        road = np.zeros((nz, nx), bool)
        for k, tri in enumerate(fsb.tris):
            raster_tri(road, gx0, gz0, nx, nz, tri[:, [0, 2]])
        road_core = erode(road)
        ground = np.zeros((nz, nx), bool)
        high = np.zeros((nz, nx), bool)
        # tolko ne-vertikalnye treugolniki (proektsiya imeet ploshchad)
        for tri in T:
            xz = tri[:, [0, 2]]
            area = abs((xz[1, 0] - xz[0, 0]) * (xz[2, 1] - xz[0, 1]) - (xz[2, 0] - xz[0, 0]) * (xz[1, 1] - xz[0, 1]))
            if area < 1e-4:
                continue
            cxm, czm = xz[:, 0].mean(), xz[:, 1].mean()
            if not (x0 < cxm < x1 and z0 < czm < z1):
                continue
            h = tri[:, 1].min() - fsb.hgt_at(cxm, czm)
            raster_tri(ground if h <= 0.6 else high, gx0, gz0, nx, nz, xz)
        hits_g = int((ground & road_core).sum())
        hits_h = int((high & road_core & ~ground).sum())
        ov = []
        for m in ent["masks"]:
            for oid, ox0, ox1, oz0, oz1 in others:
                if m["minX"] < ox1 and m["maxX"] > ox0 and m["minZ"] < oz1 and m["maxZ"] > oz0:
                    ov.append(oid)
        ok = in_zone and hits_g == 0 and not ov
        ok_all &= ok
        print(f"{'PASS' if ok else 'FAIL'} {sid:40s} tris={len(T):6d} bbox x[{xmin:.0f},{xmax:.0f}] z[{zmin:.0f},{zmax:.0f}] "
              f"in_zone={in_zone} road_hits_ground_cells={hits_g} overhang_cells={hits_h} mask_overlaps={len(set(ov))}", flush=True)
        if ov:
            print("   overlaps:", sorted(set(ov))[:10])
    print("ALL PASS" if ok_all else "SOME FAIL")


if __name__ == "__main__":
    main()
