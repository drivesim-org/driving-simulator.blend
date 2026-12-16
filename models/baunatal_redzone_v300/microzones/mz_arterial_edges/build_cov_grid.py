#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build true 2m XZ face-coverage grid of ALL existing redzone GLBs (triangles projected to XZ),
excluding our own future bz_redzone_arterial_edges.
Strictly ASCII / English.
"""

import json
import math
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"
X0, X1, Z0, Z1, RES = -460.0, 1260.0, -820.0, 345.0, 2.0
W = int(round((X1 - X0) / RES))
H = int(round((Z1 - Z0) / RES))


def main():
    im = Image.new("L", (W, H), 0)
    draw = ImageDraw.Draw(im)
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
                    pos = np.frombuffer(raw, dtype=np.float32, count=cnt * 3, offset=off).reshape(-1, 3).astype(np.float64)
                    wx = pos[:, 0] + ax
                    wz = pos[:, 2] + az
                    # triangle indices
                    if "indices" in pr:
                        iacc = g["accessors"][pr["indices"]]
                        ibv = g["bufferViews"][iacc["bufferView"]]
                        ioff = bin_off + ibv.get("byteOffset", 0) + iacc.get("byteOffset", 0)
                        icnt = iacc["count"]
                        ctype = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32}[iacc["componentType"]]
                        idx = np.frombuffer(raw, dtype=ctype, count=icnt, offset=ioff).reshape(-1, 3).astype(np.int64)
                    else:
                        n3 = (cnt // 3) * 3
                        idx = np.arange(n3, dtype=np.int64).reshape(-1, 3)
                    px = (wx - X0) / RES
                    pz = (wz - Z0) / RES
                    # vectorized bbox filter per triangle
                    tx = px[idx]; tz = pz[idx]
                    xmin = tx.min(axis=1); xmax = tx.max(axis=1)
                    zmin = tz.min(axis=1); zmax = tz.max(axis=1)
                    sel = (xmax >= 0) & (xmin < W) & (zmax >= 0) & (zmin < H)
                    for k in np.where(sel)[0]:
                        draw.polygon([(float(tx[k, 0]), float(tz[k, 0])),
                                      (float(tx[k, 1]), float(tz[k, 1])),
                                      (float(tx[k, 2]), float(tz[k, 2]))], fill=255)
        except Exception as e:
            print("skip", bid, e)
    arr = np.array(im) > 0
    np.save(os.path.join(OUT_DIR, "existing_cov_2m.npy"), arr)
    print(f"Built face cov {W}x{H} from {n_glb} GLBs: covered={arr.mean()*100:.2f}%")


if __name__ == "__main__":
    main()
