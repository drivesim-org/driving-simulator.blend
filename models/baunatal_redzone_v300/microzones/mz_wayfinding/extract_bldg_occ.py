#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extract FSB building footprint occupancy grids for Baunatal Red-Zone wayfinding
clearance checks. Strictly ASCII source, zero Cyrillic.
"""

import os
import sys
import json
import numpy as np

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

TILES = [
    (399, 398), (399, 399),
    (400, 398), (400, 399), (400, 400),
    (401, 398), (401, 399), (401, 400),
    (402, 398), (402, 399), (402, 400),
]
X0, X1 = -470.0, 1270.0
Z0, Z1 = -830.0, 355.0
RES = 0.5


def build_occ(out_npz, out_meta):
    nx = int(round((X1 - X0) / RES))
    nz = int(round((Z1 - Z0) / RES))
    occ = np.zeros((nz, nx), dtype=np.uint8)
    n_tris = 0
    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        if "bldg_pos" not in secs or "bldg_idx" not in secs:
            continue
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        bp = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3)
        bi = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)
        wx = tcx + bp[:, 0] * 0.02
        wz = tcz + bp[:, 2] * 0.02
        xs = wx[bi]
        zs = wz[bi]
        # skip triangles completely outside bbox
        keep = (xs.max(axis=1) >= X0 - 2) & (xs.min(axis=1) <= X1 + 2) & \
               (zs.max(axis=1) >= Z0 - 2) & (zs.min(axis=1) <= Z1 + 2)
        xs = xs[keep]
        zs = zs[keep]
        for k in range(len(xs)):
            n_tris += 1
            x0, x1, x2 = xs[k]
            z0, z1, z2 = zs[k]
            ix0 = max(0, int(np.floor((min(x0, x1, x2) - X0) / RES)))
            ix1 = min(nx - 1, int(np.ceil((max(x0, x1, x2) - X0) / RES)))
            iz0 = max(0, int(np.floor((min(z0, z1, z2) - Z0) / RES)))
            iz1 = min(nz - 1, int(np.ceil((max(z0, z1, z2) - Z0) / RES)))
            if ix1 < ix0 or iz1 < iz0:
                continue
            gx = X0 + (np.arange(ix0, ix1 + 1) + 0.5) * RES
            gz = Z0 + (np.arange(iz0, iz1 + 1) + 0.5) * RES
            GX, GZ = np.meshgrid(gx, gz)
            den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
            if abs(den) < 1e-12:
                continue
            w0 = ((z1 - z2) * (GX - x2) + (x2 - x1) * (GZ - z2)) / den
            w1 = ((z2 - z0) * (GX - x2) + (x0 - x2) * (GZ - z2)) / den
            w2 = 1.0 - w0 - w1
            m = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if np.any(m):
                occ[iz0 : iz1 + 1, ix0 : ix1 + 1][m] = 1
    np.savez_compressed(out_npz, occ=occ)
    meta = {"x0": X0, "x1": X1, "z0": Z0, "z1": Z1, "res": RES, "nx": nx, "nz": nz, "tris": n_tris}
    with open(out_meta, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print(f"[BLDG_OCC] tris={n_tris} occ_cells={int(occ.sum())} grid={occ.shape} -> {out_npz}")


if __name__ == "__main__":
    base = os.path.dirname(os.path.abspath(__file__))
    build_occ(os.path.join(base, "fsb_bldg_occ.npz"), os.path.join(base, "fsb_bldg_occ.json"))
