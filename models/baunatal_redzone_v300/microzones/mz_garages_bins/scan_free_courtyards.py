#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scan_free_courtyards.py -- Rasterize FSB ground materials, building occupancy,
existing landmarks GLB footprints, tree positions, RedZoneMask, and identify
verified FREE flat courtyard/parking aprons across Baunatal Red-Zone Z1..Z7
(strictly excluding THA 5-7 and ZOB).
Strictly ASCII/English identifiers and output (zero Cyrillic).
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
import baunatal_core_fsb_utils as fsu

TILES = [
    (399, 398), (399, 399),
    (400, 398), (400, 399), (400, 400),
    (401, 398), (401, 399), (401, 400),
    (402, 398), (402, 399), (402, 400),
]
# Whole redzone scan bbox (inside FSB tile union)
X0, X1 = -470.0, 1270.0
Z0, Z1 = -830.0, 355.0
RES = 0.5  # 0.5 m grid
W = int(round((X1 - X0) / RES))
H = int(round((Z1 - Z0) / RES))

THA57 = (720.0, 880.0, 130.0, 240.0)
ZOB = (520.0, 735.0, -95.0, 95.0)


def main():
    t0 = time.time()
    out_dir = BASE_DIR
    print(f"[scan] grid {W}x{H} res={RES}m bbox=({X0},{X1},{Z0},{Z1})", flush=True)

    # 1) Rasterize FSB ground materials and height
    mat_grid = np.full((H, W), 255, dtype=np.uint8)
    y_grid = np.full((H, W), np.nan, dtype=np.float32)
    # Draw order: background (255) -> asphalt(0), then non-asphalt overlays? Actually we want exact material
    # We'll draw each material into separate PIL masks or use material code.
    # FSB triangles can overlap slightly; use priority: 9(grass), 7(sidewalk), 8(kerb), 2(paving), 3(sett), 12(path), 10(old asph), 0(asphalt)
    # Wait: in build_1m_grids.py DRAW_ORDER = [9, 7, 8, 2, 3, 12, 13, 10, 0] meaning asphalt drawn last overwrites!
    # We want to know if ANY triangle covering cell is mat 0 (asphalt). So track asphalt separately!
    im_asph = Image.new("L", (W, H), 0)
    im_nonasph = Image.new("L", (W, H), 0)
    im_mat = {}
    for m in (2, 3, 7, 8, 9, 10, 12, 13):
        im_mat[m] = Image.new("L", (W, H), 0)
    dr_asph = ImageDraw.Draw(im_asph)
    dr_na = ImageDraw.Draw(im_nonasph)
    drs = {m: ImageDraw.Draw(im) for m, im in im_mat.items()}

    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        gx = tcx + gp[:, 0] * 0.02
        gy = yb + gp[:, 1] * 0.01
        gz = tcz + gp[:, 2] * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats = ga8[gidx[:, 0]].astype(np.int32)
        px = (gx - X0) / RES
        pz = (gz - Z0) / RES
        for tid in range(len(gidx)):
            m = int(mats[tid])
            tri = gidx[tid]
            pts = [(float(px[tri[0]]), float(pz[tri[0]])),
                   (float(px[tri[1]]), float(pz[tri[1]])),
                   (float(px[tri[2]]), float(pz[tri[2]]))]
            if max(p[0] for p in pts) < 0 or min(p[0] for p in pts) >= W or \
               max(p[1] for p in pts) < 0 or min(p[1] for p in pts) >= H:
                continue
            if m == 0:
                dr_asph.polygon(pts, fill=255)
            else:
                dr_na.polygon(pts, fill=255)
                if m in drs:
                    drs[m].polygon(pts, fill=255)

    asph = np.array(im_asph) > 0
    nonasph = (np.array(im_nonasph) > 0) & (~asph)
    mat_grid[nonasph] = 7  # default non-asphalt
    for m in (9, 7, 8, 2, 3, 12, 10):
        mm = np.array(im_mat[m]) > 0
        # only where not asphalt
        mat_grid[mm & (~asph)] = m
    mat_grid[asph] = 0
    print(f"[scan] FSB raster done in {time.time()-t0:.1f}s | asphalt={asph.mean()*100:.1f}% nonasph_no_asph={nonasph.mean()*100:.1f}%", flush=True)

    # 2) Rasterize existing landmarks GLB footprints (all non-tree buildings with glb in landmarks dir)
    lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    im_occ = Image.new("L", (W, H), 0)
    dr_occ = ImageDraw.Draw(im_occ)
    im_tree = Image.new("L", (W, H), 0)
    dr_tree = ImageDraw.Draw(im_tree)
    n_glb = 0
    n_trees = 0
    tree_pts = []
    for b in lm.get("buildings", []):
        bid = str(b.get("id", ""))
        bx = float(b.get("x", 0.0))
        bz = float(b.get("z", 0.0))
        if not (X0 - 60 <= bx <= X1 + 60 and Z0 - 60 <= bz <= Z1 + 60):
            continue
        if "_tree_" in bid or bid.startswith("mz") and "_tree_" in bid:
            tree_pts.append((bx, bz, float(b.get("scale", 1.0)), bid))
            n_trees += 1
            # mark tree crown/trunk clearance circle ~ 2.0m radius (trunk + safe clearance)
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
        # Skip masks-only duplicates? If glb exists, rasterize its actual polygons
        try:
            raw = open(gpath, "rb").read()
            if raw[:4] != b"glTF":
                continue
            jlen = struct.unpack_from("<I", raw, 12)[0]
            g = json.loads(raw[20 : 20 + jlen].decode("utf-8", "replace"))
            bin_off = 20 + jlen + 8
            ax = bx
            az = bz
            # Apply yawDeg & scale if needed? Most entries have yawDeg=0, scale=1, but check
            yaw_deg = float(b.get("yawDeg", 0.0))
            scale = float(b.get("scale", 1.0))
            # Quick bbox check from accessor min/max
            hit = False
            # Pre-check rough radius
            if abs(ax - 0.5 * (X0 + X1)) > 1500:
                continue
            for m in g.get("meshes", []):
                for pr in m.get("primitives", []):
                    acc = g["accessors"][pr["attributes"]["POSITION"]]
                    bv = g["bufferViews"][acc["bufferView"]]
                    off = bin_off + int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
                    cnt = int(acc["count"])
                    pos = np.frombuffer(raw, dtype=np.float32, count=cnt * 3, offset=off).reshape(-1, 3).astype(np.float64)
                    # glTF: x = east, z = south
                    px_w = ax + pos[:, 0] * scale
                    pz_w = az + pos[:, 2] * scale
                    # skip if outside
                    if px_w.max() < X0 or px_w.min() > X1 or pz_w.max() < Z0 or pz_w.min() > Z1:
                        continue
                    # skip vertices very high above ground? Actually footprints include roofs; projecting XZ footprint is fine
                    # Filter out ground-level street textures? No, footprint all vertices is good conservative occupancy.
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
            print("skip", bid, e)
    occ = np.array(im_occ) > 0
    print(f"[scan] GLB footprints raster done: {n_glb} GLBs, {n_trees} trees, occ={occ.mean()*100:.2f}% elapsed={time.time()-t0:.1f}s", flush=True)

    # 3) Existing building masks from landmarks.json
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
    masks = np.array(im_mask) > 0

    # 4) RedZoneMask
    rz = rc.RedZoneMask()
    xs = X0 + (np.arange(W) + 0.5) * RES
    zs = Z0 + (np.arange(H) + 0.5) * RES
    in_rz = np.zeros((H, W), dtype=bool)
    # vectorized contains
    px_v = rz.cal["pin_x"] + (xs - rz.cal["pin_wx"]) / rz.cal["m_per_px"]
    py_v = rz.cal["pin_y"] + (zs - rz.cal["pin_wz"]) / rz.cal["m_per_px"]
    sx_i = np.round(px_v / rz.ds).astype(np.int32)
    sy_i = np.round(py_v / rz.ds).astype(np.int32)
    valid_x = (sx_i >= 0) & (sx_i < rz.sW)
    valid_y = (sy_i >= 0) & (sy_i < rz.sH)
    sx_c = np.clip(sx_i, 0, rz.sW - 1)
    sy_c = np.clip(sy_i, 0, rz.sH - 1)
    in_rz = rz.inside[np.ix_(sy_c, sx_c)] & valid_y[:, None] & valid_x[None, :]

    # 5) Save arrays
    np.savez_compressed(
        os.path.join(BASE_DIR, "courtyard_scan.npz"),
        mat=mat_grid, occ=occ, masks=masks, tree=(np.array(im_tree) > 0), in_rz=in_rz,
    )
    with open(os.path.join(BASE_DIR, "courtyard_scan_meta.json"), "w") as f:
        json.dump({"x0": X0, "x1": X1, "z0": Z0, "z1": Z1, "res": RES, "W": W, "H": H}, f)

    # Exact exclusion checks (THA 5-7, ZOB)
    excl = np.zeros((H, W), dtype=bool)
    ix0, ix1 = int((720 - X0) / RES), int((880 - X0) / RES)
    iz0, iz1 = int((130 - Z0) / RES), int((240 - Z0) / RES)
    excl[max(0, iz0):min(H, iz1), max(0, ix0):min(W, ix1)] = True
    ix0, ix1 = int((520 - X0) / RES), int((735 - X0) / RES)
    iz0, iz1 = int((-95 - Z0) / RES), int((95 - Z0) / RES)
    excl[max(0, iz0):min(H, iz1), max(0, ix0):min(W, ix1)] = True

    # Free non-asphalt courtyard/verge candidate mask (strict)
    free = in_rz & (~excl) & (~asph) & (~occ) & (~masks) & (~(np.array(im_tree) > 0))
    # Require FSB non-asphalt material in (2=paving, 3=sett, 7=sidewalk, 9=verge, 8=kerb, 12=path)
    nonasph_mats = np.isin(mat_grid, (2, 3, 7, 8, 9, 12))
    free &= nonasph_mats
    print(f"[scan] total free cells={int(free.sum())} ({free.mean()*100:.2f}%)", flush=True)

    # Connected components of free space, find large flat clusters where structures fit
    # Use simple morphological erosion by footprint sizes: garage row ~ 12.2m x 3.2m (24x6 cells at 0.5m)
    # Actually let's scan candidate centers on 2m step with sliding window clearance:
    # - garage row (12.0 x 3.2 m) or (6.0 x 3.2 m)
    # - add 1.0m clearance from occ/masks, 0.5m from asph, 1.5m from trees
    def dilate(mask, r_cells):
        # circular dilation
        out = mask.copy()
        yy, xx = np.ogrid[-r_cells:r_cells + 1, -r_cells:r_cells + 1]
        disk = (xx * xx + yy * yy) <= r_cells * r_cells
        H_, W_ = mask.shape
        for dy, dx in zip(*np.where(disk)):
            dy -= r_cells
            dx -= r_cells
            if dy == 0 and dx == 0:
                continue
            src_y0 = max(0, -dy); src_y1 = min(H_, H_ - dy)
            src_x0 = max(0, -dx); src_x1 = min(W_, W_ - dx)
            dst_y0 = max(0, dy); dst_y1 = min(H_, H_ + dy)
            dst_x0 = max(0, dx); dst_x1 = min(W_, W_ + dx)
            out[dst_y0:dst_y1, dst_x0:dst_x1] |= mask[src_y0:src_y1, src_x0:src_x1]
        return out

    # Print summary of free area per zone
    zones = rc.ZONES
    for zk, zd in zones.items():
        zx0, zx1, zz0, zz1 = zd["bbox"]
        ix0, ix1 = max(0, int((zx0 - X0) / RES)), min(W, int((zx1 - X0) / RES))
        iz0, iz1 = max(0, int((zz0 - Z0) / RES)), min(H, int((zz1 - Z0) / RES))
        sub = free[iz0:iz1, ix0:ix1]
        # material breakdown
        ms = mat_grid[iz0:iz1, ix0:ix1][sub]
        vals, cnts = np.unique(ms, return_counts=True)
        md = {int(v): int(c) * RES * RES for v, c in zip(vals, cnts)}
        print(f"  {zk} bbox=({zx0:.0f},{zx1:.0f},{zz0:.0f},{zz1:.0f}) free={sub.sum()*RES*RES:.0f}m2 mats_m2={md}", flush=True)

    # Render diagnostic overview map
    img = np.zeros((H, W, 3), dtype=np.uint8)
    img[in_rz] = (35, 45, 65)
    img[asph] = (70, 75, 85)
    img[occ] = (180, 90, 60)
    img[masks] = (140, 60, 50)
    img[np.array(im_tree) > 0] = (60, 150, 70)
    img[nonasph & (~asph)] = (95, 125, 105)
    img[free] = (90, 220, 170)
    img[excl] = (160, 40, 140)
    # downsample 2x
    img2 = img[::2, ::2]
    Image.fromarray(img2).save(os.path.join(BASE_DIR, "diag_free_courtyards.png"))
    print(f"[scan] saved diag_free_courtyards.png total time {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
