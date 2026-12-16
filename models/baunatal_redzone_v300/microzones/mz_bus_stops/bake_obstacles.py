#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bake_obstacles.py -- Fast one-time baker of 3D obstacle vertices near all 24 real
Baunatal OSM bus stop poles (excluding ZOB and THA 5-7).

Uses the exact DriveSim landmarks.json model_to_world placement formula:
  wx = x + lx * cos(yaw) + lz * sin(yaw)
  wz = z - lx * sin(yaw) + lz * cos(yaw)
  wy = ground_y + yOffset + ly
where ground_y = hgt_at(groundAnchor) for list anchors, else median of local-box
corner hgt_at values (matching src/render/landmarks.cpp).

Saves obstacles within 24 m of each pole with height above local FSB terrain in
[0.55, 4.6] m (solid vertical obstacles that can collide with shelters/pylons/benches).
Strictly ASCII / English (zero Cyrillic).
"""

import json
import math
import os
import struct
import sys
import time

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MX_CW_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
for _p in (BASE_DIR, MX_CW_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx
import plan_bus_stops as pbs


def load_glb_prims(path):
    raw = open(path, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    g = json.loads(raw[20:20 + jlen].decode("utf-8"))
    bin_off = 20 + jlen + 8
    acc = g["accessors"]
    bvs = g["bufferViews"]
    ctype = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
    out = []
    for mesh in g.get("meshes", []):
        for pr in mesh.get("primitives", []):
            a = acc[pr["attributes"]["POSITION"]]
            bv = bvs[a["bufferView"]]
            off = bin_off + int(bv.get("byteOffset", 0)) + int(a.get("byteOffset", 0))
            arr = np.frombuffer(raw, dtype=ctype[a["componentType"]], count=a["count"] * 3, offset=off).reshape(-1, 3).astype(np.float64)
            out.append(arr)
    return np.vstack(out) if out else np.zeros((0, 3))


def main():
    t0 = time.time()
    idx = fx.ExactFSBIndex()
    lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    # All pole coords
    poles = []
    for st in pbs.STOPS:
        for pi, (px, pz, fl) in enumerate(st["poles"]):
            poles.append((st["id"], pi, px, pz))
    # Bounding boxes around each pole (r=24m)
    R = 24.0
    pole_arr = np.array([[p[2], p[3]] for p in poles], dtype=np.float64)

    pts_per_pole = [None] * len(poles)
    checked = 0
    loaded = 0
    for b in lm.get("buildings", []):
        bid = b.get("id", "")
        if bid.startswith("bz_redzone_nvv_bus_stops") or "_tree_" in bid:
            continue
        ex, ez = float(b.get("x", 0)), float(b.get("z", 0))
        # coarse reject: any pole within 500m
        d2c = (pole_arr[:, 0] - ex) ** 2 + (pole_arr[:, 1] - ez) ** 2
        if float(d2c.min()) > 520.0 * 520.0:
            continue
        glb_rel = b.get("glb") or f"landmarks/{bid}.glb"
        gp = os.path.join(rc.LANDMARKS_DIR, os.path.basename(glb_rel))
        if not os.path.exists(gp):
            gp = os.path.join(rc.LANDMARKS_DIR, f"{bid}.glb")
        if not os.path.exists(gp):
            continue
        checked += 1
        arr = load_glb_prims(gp)
        if len(arr) == 0:
            continue
        loaded += 1
        sc = float(b.get("scale", 1.0))
        yaw = math.radians(float(b.get("yawDeg", 0.0)))
        ca, sa = math.cos(yaw), math.sin(yaw)
        lx = arr[:, 0] * sc
        ly = arr[:, 1] * sc
        lz = arr[:, 2] * sc
        wx = ex + lx * ca + lz * sa
        wz = ez - lx * sa + lz * ca
        # Ground anchor y matching compute_placement
        ga = b.get("groundAnchor")
        xmin, xmax = float(arr[:, 0].min()), float(arr[:, 0].max())
        zmin, zmax = float(arr[:, 2].min()), float(arr[:, 2].max())
        span = max(xmax - xmin, zmax - zmin) * sc
        if isinstance(ga, list) and len(ga) >= 2:
            gy = float(idx.hgt_at(float(ga[0]), float(ga[1])))
        else:
            ys = [float(idx.hgt_at(ex, ez))]
            if span >= 1.0:
                for ux, uz in ((xmin, zmin), (xmax, zmin), (xmax, zmax), (xmin, zmax)):
                    ys.append(float(idx.hgt_at(ex + ux * sc * ca + uz * sc * sa, ez - ux * sc * sa + uz * sc * ca)))
            ys.sort()
            gy = ys[len(ys) // 2]
        wy = gy + float(b.get("yOffset", 0.0)) + ly
        # quick bbox xz of this glb
        bx0, bx1 = float(wx.min()), float(wx.max())
        bz0, bz1 = float(wz.min()), float(wz.max())
        for k, (sid, pi, px, pz) in enumerate(poles):
            if bx1 < px - R or bx0 > px + R or bz1 < pz - R or bz0 > pz + R:
                continue
            m = (np.abs(wx - px) <= R) & (np.abs(wz - pz) <= R)
            if not np.any(m):
                continue
            qx, qy, qz = wx[m], wy[m], wz[m]
            # local terrain height array at those points via idx.hgt_at (fast enough: few thousand points)
            # Use vectorized tile interpolation from idx._hgt tiles
            hgt = np.array([float(idx.hgt_at(float(a), float(c))) for a, c in zip(qx, qz)])
            dy = qy - hgt
            keep = (dy >= 0.55) & (dy <= 4.6)
            if np.any(keep):
                pts = np.column_stack([qx[keep], qz[keep]])
                if pts_per_pole[k] is None:
                    pts_per_pole[k] = [pts]
                else:
                    pts_per_pole[k].append(pts)
            # Also record surface top height map? keep ground height at pole:
    out = {}
    total_pts = 0
    for k, (sid, pi, px, pz) in enumerate(poles):
        if pts_per_pole[k] is None:
            arr = np.zeros((0, 2))
        else:
            arr = np.vstack(pts_per_pole[k])
            # dedup on 0.1m grid
            q = np.round(arr * 10.0)
            _, uidx = np.unique(q, axis=0, return_index=True)
            arr = arr[uidx]
        key = f"{sid}|{pi}|{px:.1f}|{pz:.1f}"
        out[key] = {
            "stop": sid, "pole_idx": pi, "px": px, "pz": pz,
            "ground_y": round(float(idx.kerb_verge_y(px, pz)[0]), 3),
            "obstacles": [[round(float(x), 2), round(float(z), 2)] for x, z in arr],
            "count": int(len(arr)),
        }
        total_pts += len(arr)
        print(f"  {key}: obstacles={len(arr)}")
    cache_path = os.path.join(BASE_DIR, "obstacles_cache.json")
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=True)
    print(f"Baked {len(poles)} poles, {total_pts} obstacle pts from {loaded}/{checked} GLBs in {time.time()-t0:.1f}s -> {cache_path}")


if __name__ == "__main__":
    main()
