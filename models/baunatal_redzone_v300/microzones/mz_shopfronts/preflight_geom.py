#!/usr/bin/env python3
"""Fast vectorized preflight geometry audit for build_shopfronts.py."""
import json, math, os, sys
import numpy as np
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)
import build_shopfronts as bs
import redzone_common as rc
import fsb_exact as fx

idx = fx.ExactFSBIndex()
mask = rc.RedZoneMask()
ay = float(idx.hgt_at(bs.ANCHOR_X, bs.ANCHOR_Z))
uv_data = json.load(open(bs.UV_JSON, "r", encoding="utf-8"))
occ = np.load(os.path.join(bs.MZ_WF, "fsb_bldg_occ.npz"))["occ"]
ometa = json.load(open(os.path.join(bs.MZ_WF, "fsb_bldg_occ.json")))
OX0, OZ0, ORES = float(ometa["x0"]), float(ometa["z0"]), float(ometa["res"])
onz, onx = occ.shape
def bldg_hit(wx, wz):
    ix = int(math.floor((wx - OX0)/ORES)); iz = int(math.floor((wz - OZ0)/ORES))
    return bool(occ[iz, ix]) if (0<=ix<onx and 0<=iz<onz) else False

# Build fast vectorized asphalt hit query (from mz_bus_stops FastAsphQuery)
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
        if pad <= 1e-6 or np.all(res): return res
        d = pad * 0.70710678
        offsets = [(pad,0),(-pad,0),(0,pad),(0,-pad),(d,d),(-d,d),(d,-d),(-d,-d)]
        need = ~res; base = pts[need]
        for ox, oz in offsets:
            if len(base) == 0: break
            h = self.raw_hits(base + np.array([ox, oz]))
            if np.any(h):
                idxs = np.where(need)[0]; res[idxs[h]] = True; need[idxs[h]] = False; base = pts[need]
        return res
asph_q = FastAsph(idx)

mb = bs.MeshAcc(bs.ANCHOR_X, ay, bs.ANCHOR_Z)
for it in bs.ITEMS:
    cx, cz = float(it["x"]), float(it["z"])
    ky, gy, _ = idx.kerb_verge_y(cx, cz)
    gvals = [idx.max_ground_y(cx, cz), ky, idx.hgt_at(cx, cz)]
    for ox, oz in ((0.2,0),(-0.2,0),(0,0.2),(0,-0.2)):
        gvals.append(idx.max_ground_y(cx+ox, cz+oz))
    gmin = min(gvals); y_ref = float(min(gmin, ky)); y_bot = y_ref - 0.95
    k = it["kind"]
    if k == "cart_shelter": bs.build_cart_shelter(mb, it, uv_data, y_ref, y_bot)
    elif k == "pylon": bs.build_pylon(mb, it, uv_data, y_ref, y_bot)
    elif k == "flagpole": bs.build_flagpole(mb, it, uv_data, y_ref, y_bot)
    elif k == "light_column": bs.build_light_column(mb, it, uv_data, y_ref, y_bot)
    elif k == "parasol": bs.build_parasol(mb, it, uv_data, y_ref, y_bot)
    elif k == "planter": bs.build_planter(mb, it, uv_data, y_ref, y_bot)
    elif k == "ev_station": bs.build_ev_station(mb, it, uv_data, y_ref, y_bot)
print(f"Geometry built: verts={len(mb.verts)} faces={len(mb.faces)}", flush=True)
wx = np.array([mb.ax + v[0] for v in mb.verts])
wy = np.array([mb.ay + v[2] for v in mb.verts])
wz = np.array([mb.az - v[1] for v in mb.verts])
xz = np.round(np.column_stack([wx, wz]), 3)
uniq, inv = np.unique(xz, axis=0, return_inverse=True)
print("unique XZ:", len(uniq), flush=True)
# Mask vectorized
cal = mask.cal
px = cal["pin_x"] + (uniq[:,0] - cal["pin_wx"]) / cal["m_per_px"]
py = cal["pin_y"] + (uniq[:,1] - cal["pin_wz"]) / cal["m_per_px"]
sx = np.round(px / mask.ds).astype(np.int32); sy = np.round(py / mask.ds).astype(np.int32)
ok = (sx>=0)&(sx<mask.sW)&(sy>=0)&(sy<mask.sH)
inm = np.zeros(len(uniq), dtype=bool); inm[ok] = mask.inside[sy[ok], sx[ok]]
out_mask = uniq[~inm]
tha = uniq[(uniq[:,0]>=720)&(uniq[:,0]<=880)&(uniq[:,1]>=130)&(uniq[:,1]<=240)]
zob = uniq[(uniq[:,0]>=545)&(uniq[:,0]<=705)&(uniq[:,1]>=-75)&(uniq[:,1]<=75)]
asph = asph_q.raw_hits(uniq)
pad35 = asph_q.any_hit(uniq, pad=0.35)
pad50 = asph_q.any_hit(uniq, pad=0.50)
# bldg vectorized
bi = np.floor((uniq[:,0]-OX0)/ORES).astype(np.int32); bj = np.floor((uniq[:,1]-OZ0)/ORES).astype(np.int32)
bok = (bi>=0)&(bi<onx)&(bj>=0)&(bj<onz)
bhit = np.zeros(len(uniq), dtype=bool); bhit[bok] = occ[bj[bok], bi[bok]] > 0
print("out_mask:", int((~inm).sum()), out_mask[:5].tolist())
print("tha57:", len(tha))
print("zob:", len(zob))
print("asph raw:", int(asph.sum()), uniq[asph][:5].tolist())
print("pad35:", int(pad35.sum()), uniq[pad35][:6].tolist())
print("pad50:", int(pad50.sum()), uniq[pad50][:12].tolist())
print("bldg:", int(bhit.sum()), uniq[bhit][:5].tolist())
# Identify offending items for pad50 and asph
for lbl, mask_arr in [("asph", asph), ("pad50", pad50), ("out_mask", ~inm), ("bldg", bhit)]:
    if not np.any(mask_arr): continue
    from collections import Counter
    # nearest item to each hit point
    hits = uniq[mask_arr]
    c = Counter()
    for qx, qz in hits:
        best = min(bs.ITEMS, key=lambda it: math.hypot(float(it["x"])-qx, float(it["z"])-qz))
        c[best["id"]] += 1
    print(f"  {lbl} by item:", dict(c.most_common(8)))
