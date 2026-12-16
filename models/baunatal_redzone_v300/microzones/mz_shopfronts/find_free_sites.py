#!/usr/bin/env python3
"""Fast vectorized 1m free-site finder for mz_shopfronts."""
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

# Load saved 1m GLB occupancy
npz = np.load(os.path.join(BASE_DIR, "existing_glb_occ_1m.npz"))
glb_occ = npz["occ"]
GX0, GZ0, GRES = float(npz["x0"]), float(npz["z0"]), float(npz["res"])
gh, gw = glb_occ.shape

# FSB building occupancy 0.5m
occ = np.load(os.path.join(MZ_WF, "fsb_bldg_occ.npz"))["occ"]
ometa = json.load(open(os.path.join(MZ_WF, "fsb_bldg_occ.json")))
OX0, OZ0, ORES = float(ometa["x0"]), float(ometa["z0"]), float(ometa["res"])
onz, onx = occ.shape

idx = fx.ExactFSBIndex()
mask = rc.RedZoneMask()

class FastAsph:
    def __init__(self, idx, cell_size=4.0):
        self.cell = cell_size
        self.tris = idx.tris[idx.mats == 0]
        self.grid = {}
        if len(self.tris):
            xmin = self.tris[:, :, 0].min(axis=1); xmax = self.tris[:, :, 0].max(axis=1)
            zmin = self.tris[:, :, 2].min(axis=1); zmax = self.tris[:, :, 2].max(axis=1)
            c0 = np.floor(xmin / cell_size).astype(np.int32); c1 = np.floor(xmax / cell_size).astype(np.int32)
            d0 = np.floor(zmin / cell_size).astype(np.int32); d1 = np.floor(zmax / cell_size).astype(np.int32)
            for tid in range(len(self.tris)):
                for cx in range(int(c0[tid]), int(c1[tid]) + 1):
                    for cz in range(int(d0[tid]), int(d1[tid]) + 1):
                        self.grid.setdefault((cx, cz), []).append(tid)
            for k in list(self.grid.keys()):
                self.grid[k] = np.array(self.grid[k], dtype=np.int32)
        self.tx0 = self.tris[:, 0, 0]; self.tz0 = self.tris[:, 0, 2]
        self.tx1 = self.tris[:, 1, 0]; self.tz1 = self.tris[:, 1, 2]
        self.tx2 = self.tris[:, 2, 0]; self.tz2 = self.tris[:, 2, 2]
        self.tden = (self.tz1 - self.tz2) * (self.tx0 - self.tx2) + (self.tx2 - self.tx1) * (self.tz0 - self.tz2)

    def raw_hits(self, pts):
        pts = np.asarray(pts, dtype=np.float64)
        out = np.zeros(len(pts), dtype=bool)
        if len(self.tris) == 0 or len(pts) == 0: return out
        cx = np.floor(pts[:, 0] / self.cell).astype(np.int64)
        cz = np.floor(pts[:, 1] / self.cell).astype(np.int64)
        keys = (cx + 100000) * 1000003 + (cz + 100000)
        order = np.argsort(keys); sk = keys[order]
        uniq, starts = np.unique(sk, return_index=True)
        for gi, kv in enumerate(uniq):
            s0 = int(starts[gi]); s1 = int(starts[gi + 1]) if gi + 1 < len(uniq) else len(pts)
            idxs = order[s0:s1]
            kv_i = int(kv)
            c_x = kv_i // 1000003 - 100000
            c_z = kv_i - (c_x + 100000) * 1000003 - 100000
            tids = self.grid.get((c_x, c_z))
            if tids is None: continue
            qx = pts[idxs, 0][:, None]; qz = pts[idxs, 1][:, None]
            x0 = self.tx0[tids][None, :]; z0 = self.tz0[tids][None, :]
            x1 = self.tx1[tids][None, :]; z1 = self.tz1[tids][None, :]
            x2 = self.tx2[tids][None, :]; z2 = self.tz2[tids][None, :]
            den = self.tden[tids][None, :]
            ok = np.abs(den) > 1e-10
            den_s = np.where(ok, den, 1.0)
            w0 = ((z1 - z2) * (qx - x2) + (x2 - x1) * (qz - z2)) / den_s
            w1 = ((z2 - z0) * (qx - x2) + (x0 - x2) * (qz - z2)) / den_s
            w2 = 1.0 - w0 - w1
            hit = np.any(ok & (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4), axis=1)
            out[idxs[hit]] = True
        return out

    def any_hit(self, pts, pad=0.0):
        pts = np.asarray(pts, dtype=np.float64)
        res = self.raw_hits(pts)
        if pad <= 1e-6: return res
        if np.any(res): return res  # still need to check all if any true? caller checks ~res anyway
        d = pad * 0.70710678
        offsets = [(pad,0),(-pad,0),(0,pad),(0,-pad),(d,d),(-d,d),(d,-d),(-d,-d)]
        need = ~res
        base = pts[need]
        for ox, oz in offsets:
            if len(base) == 0: break
            sub = base + np.array([ox, oz])
            h = self.raw_hits(sub)
            if np.any(h):
                idxs = np.where(need)[0]
                res[idxs[h]] = True
                need[idxs[h]] = False
                base = pts[need]
        return res

asph = FastAsph(idx)

# Vectorized mask query
def mask_vec(xs, zs):
    cal = mask.cal
    px = cal["pin_x"] + (xs - cal["pin_wx"]) / cal["m_per_px"]
    py = cal["pin_y"] + (zs - cal["pin_wz"]) / cal["m_per_px"]
    sx = np.round(px / mask.ds).astype(np.int32)
    sy = np.round(py / mask.ds).astype(np.int32)
    ok = (sx >= 0) & (sx < mask.sW) & (sy >= 0) & (sy < mask.sH)
    out = np.zeros(len(xs), dtype=bool)
    out[ok] = mask.inside[sy[ok], sx[ok]]
    return out

# Vectorized FSB triangle material rasterization on 1m grid for a zone
def build_zone_grid(name, x0, x1, z0, z1, res=1.0):
    xs = np.arange(x0, x1 + 0.01, res)
    zs = np.arange(z0, z1 + 0.01, res)
    nx, nz = len(xs), len(zs)
    X, Z = np.meshgrid(xs, zs)
    fX = X.ravel(); fZ = Z.ravel()
    in_rz = mask_vec(fX, fZ)
    # ZOB inner + THA57 exclusion
    excl = ((fX >= 545.0) & (fX <= 705.0) & (fZ >= -75.0) & (fZ <= 75.0)) | \
           ((fX >= 720.0) & (fX <= 880.0) & (fZ >= 130.0) & (fZ <= 240.0))
    # GLB occ + FSB bldg occ
    gi = np.floor((fX - GX0) / GRES).astype(np.int32)
    gj = np.floor((fZ - GZ0) / GRES).astype(np.int32)
    g_hit = np.zeros(len(fX), dtype=bool)
    ok = (gi >= 0) & (gi < gw) & (gj >= 0) & (gj < gh)
    g_hit[ok] = glb_occ[gj[ok], gi[ok]] > 0
    oi = np.floor((fX - OX0) / ORES).astype(np.int32)
    oj = np.floor((fZ - OZ0) / ORES).astype(np.int32)
    b_hit = np.zeros(len(fX), dtype=bool)
    ok = (oi >= 0) & (oi < onx) & (oj >= 0) & (oj < onz)
    b_hit[ok] = occ[oj[ok], oi[ok]] > 0
    # Dilate GLB and FSB building occ by 2 cells (2m) for >=0.5m clearance buffer
    def dilate1d(arr2d, r):
        out = arr2d.copy()
        for dz in range(-r, r+1):
            for dx in range(-r, r+1):
                if dx == 0 and dz == 0: continue
                sh = np.zeros_like(arr2d)
                sy0 = max(0, -dz); sy1 = arr2d.shape[0] - max(0, dz)
                sx0 = max(0, -dx); sx1 = arr2d.shape[1] - max(0, dx)
                ty0 = max(0, dz); ty1 = arr2d.shape[0] - max(0, -dz)
                tx0 = max(0, dx); tx1 = arr2d.shape[1] - max(0, -dx)
                sh[ty0:ty1, tx0:tx1] = arr2d[sy0:sy1, sx0:sx1]
                out |= sh
        return out
    g2 = dilate1d(g_hit.reshape(nz, nx), 1)  # 1m buffer
    b2 = dilate1d(b_hit.reshape(nz, nx), 2)  # 1m buffer (0.5m res * 2)
    # Asphalt raw + 0.5m pad
    ah = asph.raw_hits(np.column_stack([fX, fZ])).reshape(nz, nx)
    ap = asph.any_hit(np.column_stack([fX, fZ]), pad=0.55).reshape(nz, nx)
    # Also sample ground material via nearby non-asph hit (fast check: use idx.mats_at only on candidate free cells later)
    free = in_rz.reshape(nz, nx) & (~excl.reshape(nz, nx)) & (~g2) & (~b2) & (~ap)
    print(f"\n=== {name} x=[{x0},{x1}] z=[{z0},{z1}] cells={nx*nz} free={int(free.sum())} ===")
    # Connected components (4-conn) on free
    visited = np.zeros_like(free)
    clusters = []
    from collections import deque
    for j in range(nz):
        for i in range(nx):
            if free[j, i] and not visited[j, i]:
                q = deque([(j, i)]); visited[j, i] = True
                cells = []
                while q:
                    cj, ci = q.popleft(); cells.append((cj, ci))
                    for dj, di in ((-1,0),(1,0),(0,-1),(0,1)):
                        nj, ni = cj+dj, ci+di
                        if 0 <= nj < nz and 0 <= ni < nx and free[nj, ni] and not visited[nj, ni]:
                            visited[nj, ni] = True; q.append((nj, ni))
                if len(cells) >= 6:
                    js = [c[0] for c in cells]; is_ = [c[1] for c in cells]
                    clusters.append((len(cells), xs[min(is_)], xs[max(is_)], zs[min(js)], zs[max(js)], cells))
    clusters.sort(key=lambda c: -c[0])
    for cnt, cx0, cx1, cz0, cz1, cells in clusters[:18]:
        # sample center mat
        cx = 0.5*(cx0+cx1); cz = 0.5*(cz0+cz1)
        # pick actual free cell closest to center
        best = None
        for cj, ci in cells:
            d2 = (xs[ci]-cx)**2 + (zs[cj]-cz)**2
            if best is None or d2 < best[0]:
                best = (d2, xs[ci], zs[cj])
        _, px, pz = best
        ms = sorted(idx.mats_at(px, pz))
        print(f"  cluster n={cnt:4d} x=[{cx0:6.1f},{cx1:6.1f}] ({cx1-cx0:4.0f}m) z=[{cz0:7.1f},{cz1:7.1f}] ({cz1-cz0:4.0f}m) center=({px:.1f},{pz:.1f}) mats={ms}")

build_zone_grid("Herkules E-Center / Marktplatz Civic", 760, 975, -228, -30)
build_zone_grid("Europaplatz / Cineplex / Rathaus", 780, 1020, -455, -240)
build_zone_grid("ZOB outer / Marktplatz perimeter", 545, 800, -320, 125)
build_zone_grid("AquaPark entrance forecourt", 440, 640, -755, -590)
build_zone_grid("Kirchbaunaer commercial strip", 900, 1130, -380, -130)
