#!/usr/bin/env python3
"""Build fast 0.5m clearance rasters for the 5 commercial/civic forecourt zones:
  block[z,x] = bitfield where bit0=asphalt(raw), bit1=asphalt+0.55m, bit2=glb_occ, bit3=fsb_bldg,
               bit4=furniture_1.1m, bit5=out_of_mask_or_zob_or_tha57, bit6=ground_non_asph
Saves to clearance_rasters.npz
"""
import json, math, os, struct, sys
import numpy as np
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MZ_WF = os.path.join(os.path.dirname(BASE_DIR), "mz_wayfinding")
for _p in (os.path.join(os.path.dirname(BASE_DIR), "mz_street_furniture"), MZ_WF, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import redzone_common as rc
import fsb_exact as fx
import baunatal_core_fsb_utils as fsu

idx = fx.ExactFSBIndex()
mask = rc.RedZoneMask()

# Load all RedZone non-tree GLB footprint vertices (excluding own id)
glb_chunks = []
lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
for b in lm["buildings"]:
    bid = b.get("id", "")
    if bid == "bz_redzone_shopfronts_plazas": continue
    if "_tree_" in bid or "tree_" in bid.lower(): continue
    if not bid.startswith(("bz_", "zob_", "uf", "baunatal_", "theodor_heuss_allee_")): continue
    rel = b.get("glb") or f"landmarks/{bid}.glb"
    p = os.path.join(rc.LANDMARKS_DIR, os.path.basename(rel))
    if not os.path.exists(p): p = os.path.join(rc.LANDMARKS_DIR, f"{bid}.glb")
    if not os.path.exists(p): continue
    raw = open(p, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    g = json.loads(raw[20:20+jlen].decode("utf-8", "replace"))
    bin_off = 20 + jlen + 8
    ex, ez = float(b.get("x", 0.0)), float(b.get("z", 0.0))
    sc = float(b.get("scale", 1.0))
    yaw = math.radians(float(b.get("yawDeg", 0.0)))
    ca, sa = math.cos(yaw), math.sin(yaw)
    for m in g.get("meshes", []):
        for pr in m.get("primitives", []):
            acc = g["accessors"][pr["attributes"]["POSITION"]]
            bv = g["bufferViews"][acc["bufferView"]]
            off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
            cnt = int(acc["count"])
            arr = np.frombuffer(raw, dtype=np.float32, count=cnt*3, offset=off).reshape(-1, 3)
            # ground-level vertices only
            sel = (arr[:, 1] > -0.5) & (arr[:, 1] < 26.0)
            if not np.any(sel): continue
            lx = arr[sel, 0] * sc; lz = arr[sel, 2] * sc
            wx = ex + lx * ca + lz * sa
            wz = ez - lx * sa + lz * ca
            glb_chunks.append(np.column_stack([wx, wz]))
glb_xy = np.vstack(glb_chunks)
print(f"GLB footprint pts: {len(glb_xy)}", flush=True)

# FSB occupancy + furniture
occ = np.load(os.path.join(MZ_WF, "fsb_bldg_occ.npz"))["occ"]
ometa = json.load(open(os.path.join(MZ_WF, "fsb_bldg_occ.json")))
OX0, OZ0, ORES = float(ometa["x0"]), float(ometa["z0"]), float(ometa["res"])
onz, onx = occ.shape
furn = []
for ix, iz in fx.REDZONE_TILES:
    p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
    hdr, _ = fsu._read_fsb(p)
    tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
    for o in hdr.get("objects", []):
        furn.append((tcx + float(o["x"]), tcz + float(o["z"])))
    for s in hdr.get("signs", []):
        sx, sz = float(s["x"]), float(s["z"])
        furn.append((tcx + sx if abs(sx)<=250 else sx, tcz + sz if abs(sz)<=250 else sz))
for fn in ["mz_crosswalks/mz_crosswalks_manifest.json", "mz_wayfinding/wayfinding_manifest.json"]:
    p = os.path.join(os.path.dirname(BASE_DIR), fn)
    if os.path.exists(p):
        d = json.load(open(p))
        for it in d.get("items", []):
            furn.append((float(it.get("x",0)), float(it.get("z",0))))
furn_arr = np.array(furn, dtype=np.float64)
print(f"Furniture pts: {len(furn_arr)}", flush=True)

# Rasterize at 0.5m over redzone bounds
RES = 0.5
X0, Z0 = -460.0, -820.0
X1, Z1 = 1260.0, 345.0
NX = int(round((X1 - X0) / RES)); NZ = int(round((Z1 - Z0) / RES))
in_rz = np.zeros((NZ, NX), dtype=bool)
cal = mask.cal
xs = X0 + (np.arange(NX) + 0.5) * RES
zs = Z0 + (np.arange(NZ) + 0.5) * RES
px = cal["pin_x"] + (xs - cal["pin_wx"]) / cal["m_per_px"]
py = cal["pin_y"] + (zs - cal["pin_wz"]) / cal["m_per_px"]
sx = np.round(px / mask.ds).astype(np.int32)
sy = np.round(py / mask.ds).astype(np.int32)
okx = (sx >= 0) & (sx < mask.sW); oky = (sy >= 0) & (sy < mask.sH)
col_ok = np.zeros(NX, dtype=bool); col_ok[okx] = mask.inside[sy[0], sx[okx]] # not right per row, do 2D
sxc = np.clip(sx, 0, mask.sW - 1); syc = np.clip(sy, 0, mask.sH - 1)
in_rz = mask.inside[np.ix_(syc, sxc)] & oky[:, None] & okx[None, :]
print("mask raster done", flush=True)

# GLB occupancy raster (0.5m)
glb_occ = np.zeros((NZ, NX), dtype=np.uint8)
sel = (glb_xy[:,0] >= X0) & (glb_xy[:,0] < X1) & (glb_xy[:,1] >= Z0) & (glb_xy[:,1] < Z1)
g = glb_xy[sel]
ix = np.floor((g[:,0] - X0) / RES).astype(np.int32)
iz = np.floor((g[:,1] - Z0) / RES).astype(np.int32)
glb_occ[iz, ix] = 1
print("glb raster done, occupied:", int(glb_occ.sum()), flush=True)

# FSB bldg occupancy resample to 0.5m (same res as mz_wayfinding: X0=-470, Z0=-830, RES=0.5)
ox0_i = int(round((X0 - OX0) / ORES)); oz0_i = int(round((Z0 - OZ0) / ORES))
# Wait mz_wayfinding X0=-470, Z0=-830, our X0=-460, Z0=-820 -> shift +10m = +20 cells
bldg = np.zeros((NZ, NX), dtype=np.uint8)
bldg[:, :] = occ[oz0_i:oz0_i+NZ, ox0_i:ox0_i+NX]
print("bldg raster done:", int(bldg.sum()), flush=True)

# Furniture raster
furn_r = np.zeros((NZ, NX), dtype=np.uint8)
sel = (furn_arr[:,0] >= X0) & (furn_arr[:,0] < X1) & (furn_arr[:,1] >= Z0) & (furn_arr[:,1] < Z1)
f = furn_arr[sel]
ix = np.floor((f[:,0] - X0) / RES).astype(np.int32)
iz = np.floor((f[:,1] - Z0) / RES).astype(np.int32)
furn_r[iz, ix] = 1
print("furn raster done:", int(furn_r.sum()), flush=True)

def dilate(arr, r):
    out = arr.copy()
    for dz in range(-r, r+1):
        for dx in range(-r, r+1):
            if dx == 0 and dz == 0: continue
            if dx*dx + dz*dz > r*r + 1: continue
            sh = np.zeros_like(arr)
            sy0, sy1 = max(0, -dz), NZ - max(0, dz)
            sx0, sx1 = max(0, -dx), NX - max(0, dx)
            ty0, ty1 = max(0, dz), NZ - max(0, -dz)
            tx0, tx1 = max(0, dx), NX - max(0, -dx)
            sh[ty0:ty1, tx0:tx1] = arr[sy0:sy1, sx0:sx1]
            out |= sh
    return out

# Asphalt raster via full triangle rasterization at 0.5m (fast enough? 231k tris, filtered to 0 only ~? let's see)
tris = idx.tris[idx.mats == 0]
print("asph tris:", len(tris), flush=True)
asph = np.zeros((NZ, NX), dtype=bool)
# rasterize triangles using bounding box fills (fast in numpy per row)
for k in range(len(tris)):
    tri = tris[k]
    ax_, ay_, az_ = tri[0]; bx_, by_, bz_ = tri[1]; cx_, cy_, cz_ = tri[2]
    xmin = min(ax_, bx_, cx_); xmax = max(ax_, bx_, cx_)
    zmin = min(az_, bz_, cz_); zmax = max(az_, bz_, cz_)
    if xmax < X0 or xmin > X1 or zmax < Z0 or zmin > Z1: continue
    ix0 = max(0, int(math.floor((xmin - X0)/RES))); ix1 = min(NX-1, int(math.ceil((xmax - X0)/RES)))
    iz0 = max(0, int(math.floor((zmin - Z0)/RES))); iz1 = min(NZ-1, int(math.ceil((zmax - Z0)/RES)))
    if ix0 > ix1 or iz0 > iz1: continue
    den = (bz_-cz_)*(ax_-cx_) + (cx_-bx_)*(az_-cz_)
    if abs(den) < 1e-10: continue
    Xs = (X0 + (np.arange(ix0, ix1+1) + 0.5)*RES)[None, :]
    Zs = (Z0 + (np.arange(iz0, iz1+1) + 0.5)*RES)[:, None]
    w0 = ((bz_-cz_)*(Xs-cx_) + (cx_-bx_)*(Zs-cz_))/den
    w1 = ((cz_-az_)*(Xs-cx_) + (ax_-cx_)*(Zs-cz_))/den
    w2 = 1.0 - w0 - w1
    ins = (w0>=-1e-3)&(w1>=-1e-3)&(w2>=-1e-3)
    asph[iz0:iz1+1, ix0:ix1+1] |= ins
print("asph raster done:", int(asph.sum()), flush=True)

# Also non-asphalt ground presence via ground triangles (mats != 0)
g_tris = idx.tris[idx.mats != 0]
g_tris_m = idx.mats[idx.mats != 0]
non_asph = np.zeros((NZ, NX), dtype=bool)
for k in range(len(g_tris)):
    tri = g_tris[k]
    ax_, ay_, az_ = tri[0]; bx_, by_, bz_ = tri[1]; cx_, cy_, cz_ = tri[2]
    xmin = min(ax_, bx_, cx_); xmax = max(ax_, bx_, cx_)
    zmin = min(az_, bz_, cz_); zmax = max(az_, bz_, cz_)
    if xmax < X0 or xmin > X1 or zmax < Z0 or zmin > Z1: continue
    ix0 = max(0, int(math.floor((xmin - X0)/RES))); ix1 = min(NX-1, int(math.ceil((xmax - X0)/RES)))
    iz0 = max(0, int(math.floor((zmin - Z0)/RES))); iz1 = min(NZ-1, int(math.ceil((zmax - Z0)/RES)))
    if ix0 > ix1 or iz0 > iz1: continue
    den = (bz_-cz_)*(ax_-cx_) + (cx_-bx_)*(az_-cz_)
    if abs(den) < 1e-10: continue
    Xs = (X0 + (np.arange(ix0, ix1+1) + 0.5)*RES)[None, :]
    Zs = (Z0 + (np.arange(iz0, iz1+1) + 0.5)*RES)[:, None]
    w0 = ((bz_-cz_)*(Xs-cx_) + (cx_-bx_)*(Zs-cz_))/den
    w1 = ((cz_-az_)*(Xs-cx_) + (ax_-cx_)*(Zs-cz_))/den
    w2 = 1.0 - w0 - w1
    ins = (w0>=-1e-3)&(w1>=-1e-3)&(w2>=-1e-3)
    non_asph[iz0:iz1+1, ix0:ix1+1] |= ins
print("non_asph raster done:", int(non_asph.sum()), flush=True)

asph_pad11 = dilate(asph, 2)   # 1.0m pad (2 cells of 0.5m) -> very safe (>=0.55m guaranteed)
# Wait 1 cell = 0.5m, so r=1 gives ~0.5m diagonal 0.7m -> good for 0.55m; use r=1 for 0.55m, r=2 for 1.0m
asph_pad05 = dilate(asph, 1)
glb_blk = dilate(glb_occ > 0, 1)   # >=0.5m clearance around GLB
bldg_blk = dilate(bldg > 0, 1)     # >=0.5m clearance around FSB buildings
furn_blk = dilate(furn_r > 0, 2)   # 1.0m clearance around furniture

packed = np.zeros((NZ, NX), dtype=np.uint8)
packed |= (in_rz.astype(np.uint8) << 0)
packed |= (asph.astype(np.uint8) << 1)
packed |= (asph_pad05.astype(np.uint8) << 2)
packed |= (glb_blk.astype(np.uint8) << 3)
packed |= (bldg_blk.astype(np.uint8) << 4)
packed |= (furn_blk.astype(np.uint8) << 5)
packed |= (non_asph.astype(np.uint8) << 6)

out = os.path.join(BASE_DIR, "clearance_rasters.npz")
np.savez_compressed(out, packed=packed, x0=X0, z0=Z0, res=RES)
print("saved", out, "shape:", packed.shape, flush=True)
