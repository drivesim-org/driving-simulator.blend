#!/usr/bin/env python3
"""Diagnose free non-asphalt pockets in 5 target zones with exact FSB ground and GLB/bldg clearance."""
import json, math, os, sys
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

idx = fx.ExactFSBIndex()
mask = rc.RedZoneMask()
npz = np.load(os.path.join(BASE_DIR, "existing_glb_occ_1m.npz"))
glb_occ = npz["occ"]; GX0, GZ0, GRES = float(npz["x0"]), float(npz["z0"]), float(npz["res"])
gh, gw = glb_occ.shape
occ = np.load(os.path.join(MZ_WF, "fsb_bldg_occ.npz"))["occ"]
ometa = json.load(open(os.path.join(MZ_WF, "fsb_bldg_occ.json")))
OX0, OZ0, ORES = float(ometa["x0"]), float(ometa["z0"]), float(ometa["res"])
onz, onx = occ.shape

# Vectorized mask
def mask_vec(xs, zs):
    cal = mask.cal
    px = cal["pin_x"] + (xs - cal["pin_wx"]) / cal["m_per_px"]
    py = cal["pin_y"] + (zs - cal["pin_wz"]) / cal["m_per_px"]
    sx = np.round(px / mask.ds).astype(np.int32); sy = np.round(py / mask.ds).astype(np.int32)
    ok = (sx>=0)&(sx<mask.sW)&(sy>=0)&(sy<mask.sH)
    out = np.zeros(len(xs), dtype=bool)
    out[ok] = mask.inside[sy[ok], sx[ok]]
    return out

def dil(arr2d, r):
    nz, nx = arr2d.shape
    out = arr2d.copy()
    for dz in range(-r, r+1):
        for dx in range(-r, r+1):
            if dx==0 and dz==0: continue
            sh = np.zeros_like(arr2d)
            sy0, sy1 = max(0,-dz), nz-max(0,dz); sx0, sx1 = max(0,-dx), nx-max(0,dx)
            ty0, ty1 = max(0,dz), nz-max(0,-dz); tx0, tx1 = max(0,dx), nx-max(0,-dx)
            sh[ty0:ty1, tx0:tx1] = arr2d[sy0:sy1, sx0:sx1]
            out |= sh
    return out

def scan_free(name, x0, x1, z0, z1, res=1.0):
    xs = np.arange(x0, x1+0.001, res); zs = np.arange(z0, z1+0.001, res)
    nx, nz = len(xs), len(zs)
    X, Z = np.meshgrid(xs, zs); fX = X.ravel(); fZ = Z.ravel()
    in_rz = mask_vec(fX, fZ).reshape(nz, nx)
    excl = ((fX >= 545.0) & (fX <= 705.0) & (fZ >= -75.0) & (fZ <= 75.0)) | \
           ((fX >= 720.0) & (fX <= 880.0) & (fZ >= 130.0) & (fZ <= 240.0))
    excl = excl.reshape(nz, nx)
    # GLB occ + 1m dilation
    gi = np.floor((fX - GX0)/GRES).astype(np.int32); gj = np.floor((fZ - GZ0)/GRES).astype(np.int32)
    g_hit = np.zeros(len(fX), dtype=bool)
    m = (gi>=0)&(gi<gw)&(gj>=0)&(gj<gh); g_hit[m] = glb_occ[gj[m], gi[m]] > 0
    g_d = dil(g_hit.reshape(nz, nx), 1)
    # FSB bldg occ + 0.5m dilation (1 cell at 0.5m res)
    oi = np.floor((fX - OX0)/ORES).astype(np.int32); oj = np.floor((fZ - OZ0)/ORES).astype(np.int32)
    b_hit = np.zeros(len(fX), dtype=bool)
    m = (oi>=0)&(oi<onx)&(oj>=0)&(oj<onz); b_hit[m] = occ[oj[m], oi[m]] > 0
    b_d = dil(b_hit.reshape(nz, nx), 1)
    # FSB ground material at each cell: use fast exact query for each cell? On 1m grid up to 60k cells -> too slow with mats_at.
    # Instead rasterize FSB ground tris for mats present at cell: track bitmask of mats
    tris = idx.tris; mats = idx.mats
    tsel = (tris[:, :, 0].max(axis=1) >= x0-1) & (tris[:, :, 0].min(axis=1) <= x1+1) & \
           (tris[:, :, 2].max(axis=1) >= z0-1) & (tris[:, :, 2].min(axis=1) <= z1+1)
    tids = np.where(tsel)[0]
    mat_mask = np.zeros((nz, nx), dtype=np.int32)  # bitmask per mat (mat<31)
    Xg = xs[None, :]; Zg = zs[:, None]
    for tid in tids:
        tri = tris[tid]; m0 = int(mats[tid])
        if m0 >= 30: continue
        ax_, ay_, az_ = tri[0]; bx_, by_, bz_ = tri[1]; cx_, cy_, cz_ = tri[2]
        den = (bz_-cz_)*(ax_-cx_) + (cx_-bx_)*(az_-cz_)
        if abs(den) < 1e-10: continue
        ix0 = max(0, int(math.floor((min(ax_,bx_,cx_) - x0)/res)))
        ix1 = min(nx-1, int(math.ceil((max(ax_,bx_,cx_) - x0)/res)))
        iz0 = max(0, int(math.floor((min(az_,bz_,cz_) - z0)/res)))
        iz1 = min(nz-1, int(math.ceil((max(az_,bz_,cz_) - z0)/res)))
        if ix0 > ix1 or iz0 > iz1: continue
        Xs = Xg[:, ix0:ix1+1]; Zs = Zg[iz0:iz1+1, :]
        w0 = ((bz_-cz_)*(Xs-cx_) + (cx_-bx_)*(Zs-cz_))/den
        w1 = ((cz_-az_)*(Xs-cx_) + (ax_-cx_)*(Zs-cz_))/den
        w2 = 1.0 - w0 - w1
        ins = (w0>=-1e-4)&(w1>=-1e-4)&(w2>=-1e-4)
        mat_mask[iz0:iz1+1, ix0:ix1+1][ins] |= (1 << m0)
    asph = (mat_mask & 1) > 0
    asph_d = dil(asph, 1)  # 1m buffer around asphalt
    non_asph = (mat_mask & ~1) > 0
    free = in_rz & (~excl) & (~g_d) & (~b_d) & (~asph_d) & non_asph
    print(f"\n=== {name} free_with_nonasph={int(free.sum())} ===")
    # Find clusters with fast label via simple BFS only if small count
    from collections import deque
    vis = np.zeros_like(free)
    clusters = []
    for j in range(nz):
        for i in range(nx):
            if free[j, i] and not vis[j, i]:
                q = deque([(j, i)]); vis[j, i] = True; cells = []
                while q:
                    cj, ci = q.popleft(); cells.append((cj, ci))
                    for dj, di in ((-1,0),(1,0),(0,-1),(0,1)):
                        nj, ni = cj+dj, ci+di
                        if 0<=nj<nz and 0<=ni<nx and free[nj, ni] and not vis[nj, ni]:
                            vis[nj, ni] = True; q.append((nj, ni))
                if len(cells) >= 4:
                    js = [c[0] for c in cells]; is_ = [c[1] for c in cells]
                    # summarize mats
                    mc = {}
                    for cj, ci in cells:
                        mm = int(mat_mask[cj, ci])
                        for bit in range(1, 30):
                            if mm & (1 << bit): mc[bit] = mc.get(bit, 0) + 1
                    clusters.append((len(cells), xs[min(is_)], xs[max(is_)], zs[min(js)], zs[max(js)], mc, cells))
    clusters.sort(key=lambda c: -c[0])
    for cnt, cx0, cx1, cz0, cz1, mc, cells in clusters[:15]:
        # list actual (x,z) points for cluster footprint sample
        print(f"  n={cnt:4d} x=[{cx0:6.1f},{cx1:6.1f}] ({cx1-cx0:4.0f}m) z=[{cz0:7.1f},{cz1:7.1f}] ({cz1-cz0:4.0f}m) mats={mc}")

scan_free("Herkules E-Center / Marktplatz Civic", 760, 975, -228, -30)
scan_free("Europaplatz / Cineplex / Rathaus", 780, 1020, -455, -240)
scan_free("Marktplatz outer / ZOB perimeter", 545, 800, -320, 125)
scan_free("AquaPark entrance forecourt", 440, 640, -755, -590)
scan_free("Kirchbaunaer commercial strip", 900, 1130, -380, -130)
