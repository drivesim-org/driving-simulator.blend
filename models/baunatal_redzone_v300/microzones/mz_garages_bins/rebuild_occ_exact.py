#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rebuild_occ_exact.py -- Rebuild exact yaw/scale-aware occupancy raster of all
existing non-tree landmark GLBs + building masks in the red-zone, then re-run
the per-zone free courtyard scan.
Strictly ASCII/English identifiers and output.
"""

import json
import math
import os
import struct
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MICROZONES_DIR = os.path.dirname(BASE_DIR)
REDZONE_DIR = os.path.dirname(MICROZONES_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSS_DIR = os.path.join(MICROZONES_DIR, "mz_crosswalks")
for _p in (CROSS_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc

META_IN = os.path.join(BASE_DIR, "courtyard_scan_meta.json")
with open(META_IN, "r", encoding="utf-8") as f:
    META = json.load(f)
X0, Z0, RES = float(META["x0"]), float(META["z0"]), float(META["res"])
X1, Z1 = float(META["x1"]), float(META["z1"])
H, W = int(META["H"]), int(META["W"])


def main():
    t0 = time.time()
    lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    im_occ = Image.new("L", (W, H), 0)
    dr_occ = ImageDraw.Draw(im_occ)
    im_tree = Image.new("L", (W, H), 0)
    dr_tree = ImageDraw.Draw(im_tree)
    n_glb = 0
    n_trees = 0
    for b in lm.get("buildings", []):
        bid = str(b.get("id", ""))
        bx = float(b.get("x", 0.0))
        bz = float(b.get("z", 0.0))
        if not (X0 - 150 <= bx <= X1 + 150 and Z0 - 150 <= bz <= Z1 + 150):
            continue
        if "_tree_" in bid or ("tree_" in bid.lower() and not bid.startswith("bz_")):
            tree_pts = True
            n_trees += 1
            px = (bx - X0) / RES
            pz = (bz - Z0) / RES
            r = 2.0 / RES
            dr_tree.ellipse([px - r, pz - r, px + r, pz + r], fill=255)
            continue
        if bid == "bz_redzone_garages_bins_de":
            continue
        rel = b.get("glb") or f"landmarks/{bid}.glb"
        gpath = os.path.join(rc.LANDMARKS_DIR, os.path.basename(rel))
        if not os.path.exists(gpath):
            gpath = os.path.join(rc.LANDMARKS_DIR, f"{bid}.glb")
        if not os.path.exists(gpath):
            continue
        yaw_deg = float(b.get("yawDeg", 0.0))
        scale = float(b.get("scale", 1.0))
        yaw = math.radians(yaw_deg)
        c, s = math.cos(yaw), math.sin(yaw)
        try:
            raw = open(gpath, "rb").read()
            if raw[:4] != b"glTF":
                continue
            jlen = struct.unpack_from("<I", raw, 12)[0]
            g = json.loads(raw[20 : 20 + jlen].decode("utf-8", "replace"))
            bin_off = 20 + jlen + 8
            hit = False
            for m in g.get("meshes", []):
                for pr in m.get("primitives", []):
                    acc = g["accessors"][pr["attributes"]["POSITION"]]
                    bv = g["bufferViews"][acc["bufferView"]]
                    off = bin_off + int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
                    cnt = int(acc["count"])
                    pos = np.frombuffer(raw, dtype=np.float32, count=cnt * 3, offset=off).reshape(-1, 3).astype(np.float64)
                    lx = pos[:, 0] * scale
                    lz = pos[:, 2] * scale
                    # DriveSim transform: wx = dx + lx*c + lz*s ; wz = dy - lx*s + lz*c
                    px_w = bx + lx * c + lz * s
                    pz_w = bz - lx * s + lz * c
                    if (px_w.min() > X1 or px_w.max() < X0 or pz_w.min() > Z1 or pz_w.max() < Z0):
                        continue
                    if "indices" in pr:
                        iacc = g["accessors"][pr["indices"]]
                        ibv = g["bufferViews"][iacc["bufferView"]]
                        ioff = bin_off + int(ibv.get("byteOffset", 0)) + int(iacc.get("byteOffset", 0))
                        icnt = int(iacc["count"])
                        ctype = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32}[iacc["componentType"]]
                        idx = np.frombuffer(raw, dtype=ctype, count=icnt, offset=ioff).reshape(-1, 3).astype(np.int64)
                    else:
                        idx = np.arange((cnt // 3) * 3, dtype=np.int64).reshape(-1, 3)
                    tx = (px_w[idx] - X0) / RES
                    tz = (pz_w[idx] - Z0) / RES
                    xmin = tx.min(axis=1); xmax = tx.max(axis=1)
                    zmin = tz.min(axis=1); zmax = tz.max(axis=1)
                    sel = (xmax >= 0) & (xmin < W) & (zmax >= 0) & (zmin < H)
                    for k in np.where(sel)[0]:
                        dr_occ.polygon([(float(tx[k, 0]), float(tz[k, 0])),
                                        (float(tx[k, 1]), float(tz[k, 1])),
                                        (float(tx[k, 2]), float(tz[k, 2]))], fill=255)
                    hit = True
            if hit:
                n_glb += 1
        except Exception as e:
            print("skip", bid, e, flush=True)

    # Masks with yaw/scale already in world coords (masks are world AABBs configurable)
    im_mask = Image.new("L", (W, H), 0)
    dr_mask = ImageDraw.Draw(im_mask)
    for b in lm.get("buildings", []):
        for m in ([b["mask"]] if b.get("mask") else []) + (b.get("masks") or []):
            if isinstance(m, dict):
                mx0, mx1, mz0, mz1 = float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])
            else:
                mx0, mx1, mz0, mz1 = float(m[0]), float(m[1]), float(m[2]), float(m[3])
            if mx1 < X0 or mx0 > X1 or mz1 < Z0 or mz0 > Z1:
                continue
            dr_mask.rectangle([(mx0 - X0) / RES, (mz0 - Z0) / RES, (mx1 - X0) / RES, (mz1 - Z0) / RES], fill=255)

    old = np.load(os.path.join(BASE_DIR, "courtyard_scan.npz"))
    mat = old["mat"]
    in_rz = old["in_rz"]
    occ = np.array(im_occ) > 0
    masks = np.array(im_mask) > 0
    tree = np.array(im_tree) > 0
    np.savez_compressed(
        os.path.join(BASE_DIR, "courtyard_scan.npz"),
        mat=mat, occ=occ, masks=masks, tree=tree, in_rz=in_rz,
    )
    print(f"[rebuild_occ] n_glb={n_glb} trees={n_trees} occ={occ.mean()*100:.2f}% elapsed={time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
