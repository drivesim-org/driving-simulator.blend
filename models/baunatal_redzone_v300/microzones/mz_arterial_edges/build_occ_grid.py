#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Find free arterial verge strips, medians, and guardrail edges using:
  - FSB exact triangle index (ExactFSBIndex)
  - existing redzone GLB XZ occupancy grid (1m)
  - crosswalk gullies/bollards clearance
Strictly ASCII / English.
"""

import json
import math
import os
import struct
import sys
from collections import deque

import numpy as np
from PIL import Image

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSS_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
for _p in (CROSS_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fsb_exact as fx
import redzone_common as rc

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"


def build_existing_occ(x0, x1, z0, z1, res=1.0):
    W = int(round((x1 - x0) / res))
    H = int(round((z1 - z0) / res))
    occ = np.zeros((H, W), dtype=np.uint8)
    lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    ldir = rc.LANDMARKS_DIR
    n_glb = 0
    for b in lm["buildings"]:
        bid = b.get("id", "")
        if bid.startswith("bz_redzone_arterial_edges") or "_tree_" in bid or "tree_" in bid.lower():
            continue
        if not bid.startswith(("bz_", "zob_", "uf", "baunatal_", "theodor_heuss_allee")):
            continue
        rel = b.get("glb") or f"landmarks/{bid}.glb"
        p = os.path.join(ldir, os.path.basename(rel))
        if not os.path.exists(p):
            continue
        try:
            raw = open(p, "rb").read()
            jlen = struct.unpack_from("<I", raw, 12)[0]
            g = json.loads(raw[20 : 20 + jlen].decode("utf-8", "replace"))
            bin_off = 20 + jlen + 8
            ax = float(b.get("x", 0.0)); az = float(b.get("z", 0.0))
            n_glb += 1
            for m in g.get("meshes", []):
                for pr in m.get("primitives", []):
                    acc = g["accessors"][pr["attributes"]["POSITION"]]
                    bv = g["bufferViews"][acc["bufferView"]]
                    off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
                    cnt = acc["count"]
                    arr = np.frombuffer(raw, dtype=np.float32, count=cnt * 3, offset=off).reshape(-1, 3)
                    wx = arr[:, 0] + ax
                    wz = arr[:, 2] + az
                    sel = (wx >= x0) & (wx < x1) & (wz >= z0) & (wz < z1)
                    if not np.any(sel):
                        continue
                    ix = ((wx[sel] - x0) / res).astype(np.int32)
                    iz = ((wz[sel] - z0) / res).astype(np.int32)
                    occ[iz, ix] = 1
        except Exception as e:
            print("skip", bid, e)
    # dilate by 1 cell (1m)
    out = occ.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy < 0: out[:dy] |= occ[-dy:]
            elif dy > 0: out[dy:] |= occ[:-dy]
            else: out |= occ
    out2 = out.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == 0 and dx == 0: continue
            if dy < 0: out2[:dy] |= out[-dy:]
            elif dy > 0: out2[dy:] |= out[:-dy]
            else: out2 |= out
    print(f"Built occ grid {W}x{H} from {n_glb} GLBs, occupied={occ.mean()*100:.1f}% dilated={out2.mean()*100:.1f}%")
    return out2


if __name__ == "__main__":
    # Build coarse 2m occupancy over whole redzone from existing GLBs
    x0, x1, z0, z1, res = -460.0, 1260.0, -820.0, 345.0, 2.0
    W = int(round((x1 - x0) / res))
    H = int(round((z1 - z0) / res))
    occ = np.zeros((H, W), dtype=np.uint8)
    lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    ldir = rc.LANDMARKS_DIR
    n_glb = 0
    for b in lm["buildings"]:
        bid = b.get("id", "")
        if bid.startswith("bz_redzone_arterial_edges") or "_tree_" in bid or "tree_" in bid.lower():
            continue
        if not bid.startswith(("bz_", "zob_", "uf", "baunatal_", "theodor_heuss_allee")):
            continue
        rel = b.get("glb") or f"landmarks/{bid}.glb"
        p = os.path.join(ldir, os.path.basename(rel))
        if not os.path.exists(p):
            continue
        try:
            raw = open(p, "rb").read()
            jlen = struct.unpack_from("<I", raw, 12)[0]
            g = json.loads(raw[20 : 20 + jlen].decode("utf-8", "replace"))
            bin_off = 20 + jlen + 8
            ax = float(b.get("x", 0.0)); az = float(b.get("z", 0.0))
            n_glb += 1
            for m in g.get("meshes", []):
                for pr in m.get("primitives", []):
                    acc = g["accessors"][pr["attributes"]["POSITION"]]
                    bv = g["bufferViews"][acc["bufferView"]]
                    off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
                    cnt = acc["count"]
                    arr = np.frombuffer(raw, dtype=np.float32, count=cnt * 3, offset=off).reshape(-1, 3)
                    wx = arr[:, 0] + ax
                    wz = arr[:, 2] + az
                    sel = (wx >= x0) & (wx < x1) & (wz >= z0) & (wz < z1)
                    if not np.any(sel):
                        continue
                    ix = ((wx[sel] - x0) / res).astype(np.int32)
                    iz = ((wz[sel] - z0) / res).astype(np.int32)
                    occ[iz, ix] = 1
        except Exception as e:
            pass
    np.save(os.path.join(OUT_DIR, "existing_occ_2m.npy"), occ)
    print(f"Saved existing_occ_2m.npy {occ.shape} from {n_glb} GLBs occupied={occ.mean()*100:.1f}%")
