#!/usr/bin/env python3
"""Find verified free spots WITH FSB ground triangles (non-asphalt) in the 5 target zones."""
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
import baunatal_core_fsb_utils as fsu

idx = fx.ExactFSBIndex()
mask = rc.RedZoneMask()
npz = np.load(os.path.join(BASE_DIR, "existing_glb_occ_1m.npz"))
glb_occ = npz["occ"]; GX0, GZ0, GRES = float(npz["x0"]), float(npz["z0"]), float(npz["res"])
gh, gw = glb_occ.shape
occ = np.load(os.path.join(MZ_WF, "fsb_bldg_occ.npz"))["occ"]
ometa = json.load(open(os.path.join(MZ_WF, "fsb_bldg_occ.json")))
OX0, OZ0, ORES = float(ometa["x0"]), float(ometa["z0"]), float(ometa["res"])
onz, onx = occ.shape

# Collect FSB objects & signs + crosswalk items + wayfinding items as point obstacles
obst_pts = []
for ix, iz in fx.REDZONE_TILES:
    p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
    hdr, _ = fsu._read_fsb(p)
    tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
    for o in hdr.get("objects", []):
        obst_pts.append((tcx + float(o["x"]), tcz + float(o["z"])))
    for s in hdr.get("signs", []):
        sx, sz = float(s["x"]), float(s["z"])
        wx = tcx + sx if abs(sx) <= 250.0 else sx
        wz = tcz + sz if abs(sz) <= 250.0 else sz
        obst_pts.append((wx, wz))
for fn in ["mz_crosswalks/mz_crosswalks_manifest.json", "mz_wayfinding/wayfinding_manifest.json"]:
    p = os.path.join(os.path.dirname(BASE_DIR), fn)
    if os.path.exists(p):
        d = json.load(open(p))
        for it in d.get("items", []):
            obst_pts.append((float(it.get("x",0)), float(it.get("z",0))))
obst_arr = np.array(obst_pts, dtype=np.float64) if obst_pts else np.zeros((0,2))

# Vectorized FSB triangle raster per zone, tracking whether non-asph ground exists and whether mat 0 exists
def probe_zone(name, x0, x1, z0, z1, res=1.0, min_mat_good=True):
    xs = np.arange(x0, x1+0.001, res); zs = np.arange(z0, z1+0.001, res)
    nx, nz = len(xs), len(zs)
    X, Z = np.meshgrid(xs, zs); fX = X.ravel(); fZ = Z.ravel()
    # Mask
    cal = mask.cal
    px = cal["pin_x"] + (fX - cal["pin_wx"]) / cal["m_per_px"]
    py = cal["pin_y"] + (fZ - cal["pin_wz"]) / cal["m_per_px"]
    sx = np.round(px / mask.ds).astype(np.int32); sy = np.round(py / mask.ds).astype(np.int32)
    ok = (sx>=0)&(sx<mask.sW)&(sy>=0)&(sy<mask.sH)
    in_rz = np.zeros(len(fX), dtype=bool)
    in_rz[ok] = mask.inside[sy[ok], sx[ok]]
    excl = ((fX >= 545.0) & (fX <= 705.0) & (fZ >= -75.0) & (fZ <= 75.0)) | \
           ((fX >= 720.0) & (fX <= 880.0) & (fZ >= 130.0) & (fZ <= 240.0))
    # GLB + FSB bldg occ (dilated)
    gi = np.floor((fX - GX0)/GRES).astype(np.int32); gj = np.floor((fZ - GZ0)/GRES).astype(np.int32)
    g_hit = np.zeros(len(fX), dtype=bool)
    m = (gi>=0)&(gi<gw)&(gj>=0)&(gj<gh); g_hit[m] = glb_occ[gj[m], gi[m]] > 0
    oi = np.floor((fX - OX0)/ORES).astype(np.int32); oj = np.floor((fZ - OZ0)/ORES).astype(np.int32)
    b_hit = np.zeros(len(fX), dtype=bool)
    m = (oi>=0)&(oi<onx)&(oj>=0)&(oj<onz); b_hit[m] = occ[oj[m], oi[m]] > 0
    def dil(arr, r):
        out = arr.reshape(nz, nx).copy()
        for dz in range(-r, r+1):
            for dx in range(-r, r+1):
                if dx==0 and dz==0: continue
                sh = np.zeros_like(out)
                sy0, sy1 = max(0,-dz), nz-max(0,dz); sx0, sx1 = max(0,-dx), nx-max(0,dx)
                ty0, ty1 = max(0,dz), nz-max(0,-dz); tx0, tx1 = max(0,dx), nx-max(0,-dx)
                sh[ty0:ty1, tx0:tx1] = out[sy0:sy1, sx0:sx1]
                out |= sh
        return out
    g2 = dil(g_hit, 1); b2 = dil(b_hit, 2)
    # Obstacle points dilated 1m
    obs = np.zeros(len(fX), dtype=bool)
    if len(obst_arr):
        sel = (obst_arr[:,0]>=x0-2)&(obst_arr[:,0]<=x1+2)&(obst_arr[:,1]>=z0-2)&(obst_arr[:,1]<=z1+2)
        sub = obst_arr[sel]
        for ox, oz in sub:
            oi2 = int(round((ox - x0)/res)); oj2 = int(round((oz - z0)/res))
            if 0<=oi2<nx and 0<=oj2<nz: obs.reshape(nz, nx)[max(0,oj2-1):min(nz,oj2+2), max(0,oi2-1):min(nx,oi2+2)] = True
    # Fast FSB mat rasterization: track mat codes present per cell
    mat_grid = np.full((nz, nx), -1, dtype=np.int32)
    asph = np.zeros((nz, nx), dtype=bool)
    tris = idx.tris; mats = idx.mats
    # Pre-filter tris in bbox
    tsel = (tris[:, :, 0].max(axis=1) >= x0-1) & (tris[:, :, 0].min(axis=1) <= x1+1) & \
           (tris[:, :, 2].max(axis=1) >= z0-1) & (tris[:, :, 2].min(axis=1) <= z1+1)
    tids = np.where(tsel)[0]
    Xg = xs[None, :]; Zg = zs[:, None]
    for tid in tids:
        tri = tris[tid]; m0 = int(mats[tid])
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
        sub = mat_grid[iz0:iz1+1, ix0:ix1+1]
        sub[ins] = m0
        if m0 == 0:
            asph[iz0:iz1+1, ix0:ix1+1] |= ins
    # Dilate asphalt by 1 cell (0.5m+)
    asph_d = dil(asph.ravel(), 1).ravel()
    has_ground = (mat_grid.ravel() >= 0)
    free = in_rz & (~excl) & (~g2.ravel()) & (~b2.ravel()) & (~obs.ravel()) & (~asph_d) & has_ground
    print(f"\n=== {name}: free_with_ground={int(free.sum())} (mat_non0_any={int(((mat_grid.ravel()>=0)&(mat_grid.ravel()!=0)).sum())}) ===")
    # Show clusters
    from collections import deque
    vis = np.zeros(len(fX), dtype=bool); free2 = free.reshape(nz, nx)
    clusters = []
    for j in range(nz):
        for i in range(nx):
            if free2[j, i] and not vis[j, i]:
                q = deque([(j, i)]); vis[j, i] = True; cells = []
                while q:
                    cj, ci = q.popleft(); cells.append((cj, ci))
                    for dj, di in ((-1,0),(1,0),(0,-1),(0,1)):
                        nj, ni = cj+dj, ci+di
                        if 0<=nj<nz and 0<=ni<nx and free2[nj, ni] and not vis[nj, ni]:
                            vis[nj, ni] = True; q.append((nj, ni))
                if len(cells) >= 4:
                    js = [c[0] for c in cells]; is_ = [c[1] for c in cells]
                    ms_set = {}
                    for cj, ci in cells:
                        mm = int(mat_grid[cj, ci]); ms_set[mm] = ms_set.get(mm,0)+1
                    clusters.append((len(cells), xs[min(is_)], xs[max(is_)], zs[min(js)], zs[max(js)], ms_set, cells))
    clusters.sort(key=lambda c: -c[0])
    for cnt, cx0, cx1, cz0, cz1, msd, cells in clusters[:12]:
        cx, cz = 0.5*(cx0+cx1), 0.5*(cz0+cz1)
        print(f"  n={cnt:4d} x=[{cx0:6.1f},{cx1:6.1f}] z=[{cz0:7.1f},{cz1:7.1f}] mats={msd}")

probe_zone("Herkules E-Center / Marktplatz Civic", 760, 975, -228, -30)
probe_zone("Europaplatz / Cineplex / Rathaus", 780, 1020, -455, -240)
probe_zone("Marktplatz outer / ZOB perimeter", 545, 800, -320, 125)
probe_zone("AquaPark entrance forecourt", 440, 640, -755, -590)
probe_zone("Kirchbaunaer commercial strip", 900, 1130, -380, -130)
