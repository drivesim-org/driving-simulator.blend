#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_existing_occ.py -- Load all existing deployed red-zone GLBs (excluding
bz_redzone_arterial_edges and all tree LOD proxies) and save their world-space
triangles filtered to the four arterial ROIs as a compact npz for exact
footprint clearance queries.

Strictly ASCII / English.
"""

import json
import os
import struct
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc

OUT_NPZ = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges/existing_tris_rois.npz"
ROIS = {
    "nordhoff": (1020.0, 1260.0, -650.0, -330.0),
    "birken": (890.0, 1140.0, -370.0, -130.0),
    "altenritter_e": (630.0, 1260.0, -730.0, -560.0),
    "fea": (170.0, 800.0, -410.0, -200.0),
}


def read_glb_tris(path, ax, az):
    raw = open(path, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    g = json.loads(raw[20 : 20 + jlen].decode("utf-8", "replace"))
    bin_off = 20 + jlen + 8
    out = []
    for m in g.get("meshes", []):
        for pr in m.get("primitives", []):
            acc = g["accessors"][pr["attributes"]["POSITION"]]
            bv = g["bufferViews"][acc["bufferView"]]
            off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
            cnt = int(acc["count"])
            pos = np.frombuffer(raw, dtype=np.float32, count=cnt * 3, offset=off).reshape(-1, 3).astype(np.float64)
            pos = pos.copy()
            pos[:, 0] += ax
            pos[:, 2] += az
            if "indices" in pr:
                iacc = g["accessors"][pr["indices"]]
                ibv = g["bufferViews"][iacc["bufferView"]]
                ioff = bin_off + ibv.get("byteOffset", 0) + iacc.get("byteOffset", 0)
                icnt = int(iacc["count"])
                ctype = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32}[iacc["componentType"]]
                idx = np.frombuffer(raw, dtype=ctype, count=icnt, offset=ioff).reshape(-1, 3).astype(np.int64)
            else:
                idx = np.arange((cnt // 3) * 3, dtype=np.int64).reshape(-1, 3)
            if len(idx) == 0:
                continue
            tris = pos[idx]
            out.append(tris)
    if not out:
        return np.zeros((0, 3, 3), dtype=np.float32)
    return np.vstack(out).astype(np.float32)


def main():
    lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    ldir = rc.LANDMARKS_DIR
    per_roi = {k: [] for k in ROIS}
    n_glb = 0
    for b in lm["buildings"]:
        bid = b.get("id", "")
        if bid == "bz_redzone_arterial_edges":
            continue
        if "_tree_" in bid or "tree_" in bid.lower():
            continue
        if not bid.startswith(("bz_", "zob_", "uf", "baunatal_", "theodor_heuss_allee")):
            continue
        rel = b.get("glb") or f"landmarks/{bid}.glb"
        p = os.path.join(ldir, os.path.basename(rel))
        if not os.path.exists(p):
            continue
        ax = float(b.get("x", 0.0)); az = float(b.get("z", 0.0))
        try:
            tris = read_glb_tris(p, ax, az)
        except Exception as e:
            print("skip", bid, e)
            continue
        if len(tris) == 0:
            continue
        n_glb += 1
        xmin = tris[:, :, 0].min(axis=1); xmax = tris[:, :, 0].max(axis=1)
        zmin = tris[:, :, 2].min(axis=1); zmax = tris[:, :, 2].max(axis=1)
        for rn, (x0, x1, z0, z1) in ROIS.items():
            sel = (xmax >= x0) & (xmin <= x1) & (zmax >= z0) & (zmin <= z1)
            if np.any(sel):
                per_roi[rn].append(tris[sel])
    save = {}
    for rn in ROIS:
        arr = np.vstack(per_roi[rn]) if per_roi[rn] else np.zeros((0, 3, 3), dtype=np.float32)
        save[rn] = arr
        print(f"ROI {rn}: {len(arr)} existing tris")
    np.savez_compressed(OUT_NPZ, **save)
    print(f"saved {OUT_NPZ} from {n_glb} GLBs")


if __name__ == "__main__":
    main()
