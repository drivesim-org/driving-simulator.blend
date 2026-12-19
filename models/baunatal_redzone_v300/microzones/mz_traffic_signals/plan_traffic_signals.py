#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
plan_traffic_signals.py -- Fast vectorized placement planner for Baunatal Red-Zone
German Peitschenmast Traffic Signal Cantilevers (Ampelanlagen) & Pedestrian
Signal Poles with yellow Anforderungstaster call boxes
(bz_redzone_traffic_signals_de).

Strictly ASCII / English (zero Cyrillic).
"""

import json
import math
import os
import sys
import time

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MICROZONES_DIR = os.path.dirname(BASE_DIR)
REDZONE_DIR = os.path.dirname(MICROZONES_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSSWALK_DIR = os.path.join(MICROZONES_DIR, "mz_crosswalks")
for _p in (CROSSWALK_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx
import baunatal_core_fsb_utils as fsu

PLAN_JSON = os.path.join(BASE_DIR, "traffic_signals_plan.json")
BLDG_NPZ = os.path.join(MICROZONES_DIR, "mz_wayfinding", "fsb_bldg_occ.npz")
BLDG_JSON = os.path.join(MICROZONES_DIR, "mz_wayfinding", "fsb_bldg_occ.json")
CW_MANIFEST = os.path.join(CROSSWALK_DIR, "mz_crosswalks_manifest.json")
SF_PLAN = os.path.join(MICROZONES_DIR, "mz_street_furniture", "street_furniture_plan.json")
WF_PLAN = os.path.join(MICROZONES_DIR, "mz_wayfinding", "wayfinding_plan.json")
LANDMARKS_JSON = rc.LANDMARKS_JSON

ZOB_INNER = (545.0, 705.0, -75.0, 75.0)
THA57 = (720.0, 880.0, 130.0, 240.0)

JUNCTIONS = [
    {"id": "ulmen_nordhoff_altritter", "name": "Ulmenstrasse / Heinrich-Nordhoff-Str. / Altenritter Str.", "center": (1186.7, -584.1), "pref_boom_deg": [205.0, 25.0, 295.0, 115.0], "n_ped": 3, "priority": 1, "add_stvo": "z205"},
    {"id": "fea_langenberg_europaplatz", "name": "Friedrich-Ebert-Allee / Langenbergstrasse / Europaplatz", "center": (830.5, -358.8), "pref_boom_deg": [180.0, 0.0, 90.0, 270.0], "n_ped": 3, "priority": 1, "add_stvo": "z350"},
    {"id": "birkenallee_altritter", "name": "Birkenallee / Altenritter Strasse", "center": (1090.6, -637.1), "pref_boom_deg": [330.0, 150.0, 60.0, 240.0], "n_ped": 3, "priority": 1, "add_stvo": "z205"},
    {"id": "kirchbaunaer_wiesental_markt", "name": "Kirchbaunaer Str. / Im Wiesental / Marktstrasse", "center": (1038.4, -261.1), "pref_boom_deg": [100.0, 280.0, 15.0, 195.0], "n_ped": 3, "priority": 1, "add_stvo": "z350"},
    {"id": "kirchbaunaer_markt", "name": "Kirchbaunaer Str. / Marktstrasse", "center": (993.0, -150.7), "pref_boom_deg": [120.0, 300.0, 60.0, 240.0], "n_ped": 3, "priority": 1, "add_stvo": "z205"},
    {"id": "kirchbaunaer_stadtmitte", "name": "Kirchbaunaer Str. / Stadtmitte East", "center": (990.7, -27.8), "pref_boom_deg": [10.0, 190.0, 280.0, 100.0], "n_ped": 2, "priority": 1, "add_stvo": "z350"},
    {"id": "kirchbaunaer_mozart", "name": "Kirchbaunaer Str. / Mozartstrasse", "center": (1079.0, 213.1), "pref_boom_deg": [140.0, 320.0, 50.0, 230.0], "n_ped": 3, "priority": 1, "add_stvo": "z205"},
    {"id": "fea_central_5arm", "name": "Friedrich-Ebert-Allee / Rudolf-Diesel-Str. 5-Arm", "center": (525.7, -310.5), "pref_boom_deg": [0.0, 180.0, 70.0, 250.0], "n_ped": 2, "priority": 1, "add_stvo": "z205"},
    {"id": "fea_rd_ped_crossing", "name": "Friedrich-Ebert-Allee Pedestrian Signal Crossing East", "center": (561.5, -319.5), "pref_boom_deg": [0.0, 180.0, 90.0, 270.0], "n_ped": 2, "priority": 2, "add_stvo": "z350"},
    {"id": "fea_sds_west", "name": "Friedrich-Ebert-Allee / Schulze-Delitzsch-Str. / Bahnhofstr.", "center": (-333.6, -361.3), "pref_boom_deg": [0.0, 180.0, 90.0, 270.0], "n_ped": 2, "priority": 1, "add_stvo": "z205"},
    {"id": "tha_rd_curve", "name": "Theodor-Heuss-Allee / Rudolf-Diesel-Str. Curve Crossing", "center": (603.4, 215.1), "pref_boom_deg": [20.0, 200.0, 290.0, 110.0], "n_ped": 3, "priority": 1, "add_stvo": "z350"},
    {"id": "tha_kkw", "name": "Theodor-Heuss-Allee / Kaethe-Kollwitz-Weg Crossing", "center": (655.7, 193.1), "pref_boom_deg": [55.0, 235.0, 145.0, 325.0], "n_ped": 2, "priority": 1, "add_stvo": "z350"},
    {"id": "tha_beethoven_w", "name": "Theodor-Heuss-Allee / Beethovenstrasse Crossing West", "center": (704.8, 177.8), "pref_boom_deg": [40.0, 220.0, 130.0, 310.0], "n_ped": 2, "priority": 1, "add_stvo": "z350"},
    {"id": "fea_kirch_arc", "name": "Friedrich-Ebert-Allee / Kirchbaunaer-Arc Arterial Crossing", "center": (393.3, -303.1), "pref_boom_deg": [75.0, 255.0, 165.0, 345.0], "n_ped": 2, "priority": 1, "add_stvo": "z350"},
    {"id": "fea_stadthalle", "name": "Friedrich-Ebert-Allee / Stadthalle Signalized Crossing", "center": (708.1, -346.0), "pref_boom_deg": [175.0, 355.0, 265.0, 85.0], "n_ped": 2, "priority": 1, "add_stvo": "z205"},
    {"id": "alt_aquapark", "name": "Altenritter Strasse / Am Stadtpark / AquaPark", "center": (614.4, -711.0), "pref_boom_deg": [135.0, 315.0, 45.0, 225.0], "n_ped": 3, "priority": 1, "add_stvo": "z350"},
    {"id": "alt_rathaus", "name": "Altenritter Strasse / Rathaus Crossing", "center": (886.7, -648.0), "pref_boom_deg": [170.0, 350.0, 80.0, 260.0], "n_ped": 3, "priority": 1, "add_stvo": "z350"},
    {"id": "rd_lindenhof_north", "name": "Rudolf-Diesel-Strasse / Lindenhof / Kaethe-Kollwitz-Weg", "center": (569.0, 135.3), "pref_boom_deg": [60.0, 240.0, 150.0, 330.0], "n_ped": 2, "priority": 1, "add_stvo": "z350"},
    {"id": "alt_nordhoff_ne", "name": "Altenritter Str. / Heinrich-Nordhoff-Str. NE Gate", "center": (1241.5, -586.2), "pref_boom_deg": [160.0, 340.0, 70.0, 250.0], "n_ped": 2, "priority": 2, "add_stvo": "z350"},
]


class FastAsphQuery:
    """Vectorized batch GM_ASPHALT (mat 0) query over exact FSB triangles."""

    def __init__(self, idx, cell_size=4.0):
        self.idx = idx
        self.cell = float(cell_size)
        self.tris = idx.tris[np.isin(idx.mats, (0, 10, 1, 13))]
        self.grid = {}
        if len(self.tris):
            xmin = self.tris[:, :, 0].min(axis=1)
            xmax = self.tris[:, :, 0].max(axis=1)
            zmin = self.tris[:, :, 2].min(axis=1)
            zmax = self.tris[:, :, 2].max(axis=1)
            c0 = np.floor(xmin / self.cell).astype(np.int32)
            c1 = np.floor(xmax / self.cell).astype(np.int32)
            d0 = np.floor(zmin / self.cell).astype(np.int32)
            d1 = np.floor(zmax / self.cell).astype(np.int32)
            for tid in range(len(self.tris)):
                for cx in range(int(c0[tid]), int(c1[tid]) + 1):
                    for cz in range(int(d0[tid]), int(d1[tid]) + 1):
                        self.grid.setdefault((cx, cz), []).append(tid)
            for k in list(self.grid.keys()):
                self.grid[k] = np.array(self.grid[k], dtype=np.int32)
        self.tx0 = self.tris[:, 0, 0]
        self.tz0 = self.tris[:, 0, 2]
        self.tx1 = self.tris[:, 1, 0]
        self.tz1 = self.tris[:, 1, 2]
        self.tx2 = self.tris[:, 2, 0]
        self.tz2 = self.tris[:, 2, 2]
        self.tden = (self.tz1 - self.tz2) * (self.tx0 - self.tx2) + (self.tx2 - self.tx1) * (self.tz0 - self.tz2)
        self.ty0 = self.tris[:, 0, 1]
        self.ty1 = self.tris[:, 1, 1]
        self.ty2 = self.tris[:, 2, 1]

    def _raw_hits(self, pts, return_y=False):
        pts = np.asarray(pts, dtype=np.float64)
        n = len(pts)
        out = np.zeros(n, dtype=bool)
        ys = np.full(n, -1e9, dtype=np.float64)
        if len(self.tris) == 0 or n == 0:
            return (out, ys) if return_y else out
        cx = np.floor(pts[:, 0] / self.cell).astype(np.int64)
        cz = np.floor(pts[:, 1] / self.cell).astype(np.int64)
        keys = (cx + 100000) * 1000003 + (cz + 100000)
        order = np.argsort(keys)
        sk = keys[order]
        uniq, starts = np.unique(sk, return_index=True)
        for gi, kv in enumerate(uniq):
            s0 = int(starts[gi])
            s1 = int(starts[gi + 1]) if gi + 1 < len(uniq) else n
            idxs = order[s0:s1]
            kv_i = int(kv)
            c_x = kv_i // 1000003 - 100000
            c_z = kv_i - (c_x + 100000) * 1000003 - 100000
            tids = self.grid.get((c_x, c_z))
            if tids is None:
                continue
            qx = pts[idxs, 0][:, None]
            qz = pts[idxs, 1][:, None]
            x0 = self.tx0[tids][None, :]
            z0 = self.tz0[tids][None, :]
            x1 = self.tx1[tids][None, :]
            z1 = self.tz1[tids][None, :]
            x2 = self.tx2[tids][None, :]
            z2 = self.tz2[tids][None, :]
            den = self.tden[tids][None, :]
            ok = np.abs(den) > 1e-10
            den_s = np.where(ok, den, 1.0)
            w0 = ((z1 - z2) * (qx - x2) + (x2 - x1) * (qz - z2)) / den_s
            w1 = ((z2 - z0) * (qx - x2) + (x0 - x2) * (qz - z2)) / den_s
            w2 = 1.0 - w0 - w1
            inside = ok & (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            hit = np.any(inside, axis=1)
            out[idxs[hit]] = True
            if return_y and np.any(hit):
                ytri = w0 * self.ty0[tids][None, :] + w1 * self.ty1[tids][None, :] + w2 * self.ty2[tids][None, :]
                ytri = np.where(inside, ytri, -1e9)
                ys[idxs[hit]] = ytri.max(axis=1)[hit]
        return (out, ys) if return_y else out

    def any_hit(self, pts, pad=0.0):
        pts = np.asarray(pts, dtype=np.float64)
        res = self._raw_hits(pts)
        if pad <= 1e-6:
            return res
        d = pad * 0.70710678
        offsets = [(pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad), (d, d), (-d, d), (d, -d), (-d, -d)]
        need = ~res
        if not np.any(need):
            return res
        base = pts[need]
        for ox, oz in offsets:
            sub = base + np.array([ox, oz])
            h = self._raw_hits(sub)
            if np.any(h):
                idxs = np.where(need)[0]
                res[idxs[h]] = True
                need[idxs[h]] = False
                base = pts[need]
                if len(base) == 0:
                    break
        return res

    def road_ys(self, pts):
        return self._raw_hits(pts, return_y=True)


class Planner:
    def __init__(self):
        self.idx = fx.ExactFSBIndex()
        self.asph = FastAsphQuery(self.idx)
        self.mask = rc.RedZoneMask()
        occ_data = np.load(BLDG_NPZ)["occ"]
        occ_meta = json.load(open(BLDG_JSON, "r", encoding="utf-8"))
        self.occ = occ_data
        self.ox0, self.oz0, self.ores = float(occ_meta["x0"]), float(occ_meta["z0"]), float(occ_meta["res"])
        self.obstacles = []
        cw = json.load(open(CW_MANIFEST, "r", encoding="utf-8"))
        for it in cw["items"]:
            self.obstacles.append((float(it["x"]), float(it["z"]), "cw_" + it.get("type", "")))
        if os.path.exists(SF_PLAN):
            sf = json.load(open(SF_PLAN, "r", encoding="utf-8"))
            for it in sf["items"]:
                self.obstacles.append((float(it["x"]), float(it["z"]), "sf"))
        if os.path.exists(WF_PLAN):
            wf = json.load(open(WF_PLAN, "r", encoding="utf-8"))
            for s in wf.get("streets", []):
                self.obstacles.append((float(s["x"]), float(s["z"]), "wf_street"))
            for t in wf.get("towers", []):
                self.obstacles.append((float(t["x"]), float(t["z"]), "wf_tower"))
            for p in wf.get("parkleit", []):
                self.obstacles.append((float(p["x"]), float(p["z"]), "wf_park"))
        for ix, iz in fx.REDZONE_TILES:
            p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
            if not os.path.exists(p):
                continue
            hdr, _ = fsu._read_fsb(p)
            tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
            for o in hdr.get("objects", []):
                if o.get("k") == "lamp":
                    self.obstacles.append((tcx + float(o["x"]), tcz + float(o["z"]), "fsb_lamp"))
        for s in self.idx.header_signs:
            self.obstacles.append((float(s["wx"]), float(s["wz"]), "fsb_sign"))
        for sx, sz, tag in [
            (-350.0, -355.2, "uf3_sig"), (-357.2, -348.2, "uf3_sig"), (-346.2, -371.5, "uf3_sig"),
            (-364.2, -365.5, "uf3_sig"), (-365.2, -344.2, "uf3_sig"),
            (520.5, -303.6, "uf2_sig"), (520.5, -316.1, "uf2_sig"), (553.0, -314.75, "uf2_sig"),
            (554.5, -314.75, "uf2_sig"), (550.5, -307.9, "uf2_sig"), (550.5, -320.6, "uf2_sig"),
            (1188.5, -596.5, "z4_sig"), (1176.5, -576.5, "z4_sig"),
            (1203.5, -568.5, "z4_sig"), (1224.5, -593.5, "z4_sig"),
        ]:
            self.obstacles.append((sx, sz, tag))
        lm = json.load(open(LANDMARKS_JSON, "r", encoding="utf-8"))
        self.trees = []
        for b in lm.get("buildings", []):
            bid = b.get("id", "")
            if "_tree_" in bid:
                x, z = float(b.get("x", 1e9)), float(b.get("z", 1e9))
                if -520.0 < x < 1350.0 and -900.0 < z < 420.0:
                    self.trees.append((x, z, bid))
        self.obs_arr = np.array([[o[0], o[1]] for o in self.obstacles], dtype=np.float64)
        self.tree_arr = np.array([[t[0], t[1]] for t in self.trees], dtype=np.float64) if self.trees else np.zeros((0, 2))
        # Build local clean raster cache
        print(f"[plan] obstacles={len(self.obstacles)} trees={len(self.trees)}", flush=True)

    def build_local(self, cx, cz, half=19.0, res=0.35):
        x0, z0 = cx - half, cz - half
        nx = int(round(2 * half / res)) + 1
        nz = nx
        xs = x0 + np.arange(nx) * res
        zs = z0 + np.arange(nz) * res
        X = xs[None, :]
        Z = zs[:, None]
        asph = np.zeros((nz, nx), dtype=bool)
        mat = np.full((nz, nx), -1, dtype=np.int32)
        tris = self.idx.tris
        sel = ((tris[:, :, 0].max(axis=1) >= x0 - 1) & (tris[:, :, 0].min(axis=1) <= x0 + 2 * half + 1) &
               (tris[:, :, 2].max(axis=1) >= z0 - 1) & (tris[:, :, 2].min(axis=1) <= z0 + 2 * half + 1))
        for tid in np.where(sel)[0]:
            tri = tris[tid]
            m = int(self.idx.mats[tid])
            ax, ay, az = float(tri[0, 0]), float(tri[0, 1]), float(tri[0, 2])
            bx, by, bz = float(tri[1, 0]), float(tri[1, 1]), float(tri[1, 2])
            cx_, cy_, cz_ = float(tri[2, 0]), float(tri[2, 1]), float(tri[2, 2])
            den = (bz - cz_) * (ax - cx_) + (cx_ - bx) * (az - cz_)
            if abs(den) < 1e-10:
                continue
            ix0 = max(0, int(math.floor((min(ax, bx, cx_) - x0) / res)))
            ix1 = min(nx - 1, int(math.ceil((max(ax, bx, cx_) - x0) / res)))
            iz0 = max(0, int(math.floor((min(az, bz, cz_) - z0) / res)))
            iz1 = min(nz - 1, int(math.ceil((max(az, bz, cz_) - z0) / res)))
            if ix0 > ix1 or iz0 > iz1:
                continue
            Xs = X[:, ix0:ix1 + 1]
            Zs = Z[iz0:iz1 + 1, :]
            w0 = ((bz - cz_) * (Xs - cx_) + (cx_ - bx) * (Zs - cz_)) / den
            w1 = ((cz_ - az) * (Xs - cx_) + (ax - cx_) * (Zs - cz_)) / den
            w2 = 1.0 - w0 - w1
            inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            sub = mat[iz0:iz1 + 1, ix0:ix1 + 1]
            sub[inside] = m
            if m == 0:
                asph[iz0:iz1 + 1, ix0:ix1 + 1] |= inside
        # dilate asphalt for pole footprint clearance
        r_c = int(math.ceil(0.56 / res))
        asph_dil = asph.copy()
        for dz in range(-r_c, r_c + 1):
            for dx in range(-r_c, r_c + 1):
                if dx * dx + dz * dz > r_c * r_c + 1:
                    continue
                asph_dil |= np.roll(np.roll(asph, dz, axis=0), dx, axis=1)
        # building
        ix = np.floor((xs[None, :] - self.ox0) / self.ores).astype(np.int32)
        iz = np.floor((zs[:, None] - self.oz0) / self.ores).astype(np.int32)
        bldg = np.zeros((nz, nx), dtype=bool)
        okb = (ix >= 0) & (ix < self.occ.shape[1]) & (iz >= 0) & (iz < self.occ.shape[0])
        bldg[okb] = self.occ[np.broadcast_to(iz, (nz, nx))[okb], np.broadcast_to(ix, (nz, nx))[okb]] > 0
        # redzone mask & exclusions
        cal = self.mask.cal
        px_map = cal["pin_x"] + (xs[None, :] - cal["pin_wx"]) / cal["m_per_px"]
        py_map = cal["pin_y"] + (zs[:, None] - cal["pin_wz"]) / cal["m_per_px"]
        sx = np.round(px_map / self.mask.ds).astype(np.int32)
        sy = np.round(py_map / self.mask.ds).astype(np.int32)
        okx = (sx >= 0) & (sx < self.mask.sW)
        oky = (sy >= 0) & (sy < self.mask.sH)
        in_rz = (okx & oky) & self.mask.inside[np.clip(sy, 0, self.mask.sH - 1), np.clip(sx, 0, self.mask.sW - 1)]
        excl = ((xs[None, :] >= ZOB_INNER[0] - 5.0) & (xs[None, :] <= ZOB_INNER[1] + 5.0) &
                (zs[:, None] >= ZOB_INNER[2] - 5.0) & (zs[:, None] <= ZOB_INNER[3] + 5.0)) | \
               ((xs[None, :] >= THA57[0] - 6.0) & (xs[None, :] <= THA57[1] + 6.0) &
                (zs[:, None] >= THA57[2] - 6.0) & (zs[:, None] <= THA57[3] + 6.0))
        # obstacles raster
        obs = np.zeros((nz, nx), dtype=bool)
        for ox, oz, _ in self.obstacles:
            if abs(ox - cx) <= half + 2 and abs(oz - cz) <= half + 2:
                ii = int(round((ox - x0) / res)); jj = int(round((oz - z0) / res))
                r_o = int(math.ceil(1.30 / res))
                for dz in range(-r_o, r_o + 1):
                    for dx in range(-r_o, r_o + 1):
                        if dx * dx + dz * dz <= r_o * r_o:
                            if 0 <= jj + dz < nz and 0 <= ii + dx < nx:
                                obs[jj + dz, ii + dx] = True
        # tree clearance 1.4m
        for tx, tz, _ in self.trees:
            if abs(tx - cx) <= half + 2 and abs(tz - cz) <= half + 2:
                ii = int(round((tx - x0) / res)); jj = int(round((tz - z0) / res))
                r_t = int(math.ceil(1.35 / res))
                for dz in range(-r_t, r_t + 1):
                    for dx in range(-r_t, r_t + 1):
                        if dx * dx + dz * dz <= r_t * r_t:
                            if 0 <= jj + dz < nz and 0 <= ii + dx < nx:
                                obs[jj + dz, ii + dx] = True
        # asphalt distance map
        dist = np.full((nz, nx), 99.0, dtype=np.float32)
        dist[asph] = 0.0
        mc = int(round(10.0 / res))
        for dz in range(-mc, mc + 1):
            for dx in range(-mc, mc + 1):
                d = math.hypot(dx, dz) * res
                if d > 10.0:
                    continue
                sh = np.roll(np.roll(asph, dz, axis=0), dx, axis=1)
                dist = np.where(sh, np.minimum(dist, d), dist)
        good_mats = np.isin(mat, [2, 3, 7, 8, 9, 10, 12, 13])
        clean = in_rz & (~asph_dil) & (~excl) & (~bldg) & (~obs) & good_mats
        return {
            "x0": x0, "z0": z0, "res": res, "nx": nx, "nz": nz, "xs": xs, "zs": zs,
            "asph": asph, "mat": mat, "clean": clean, "dist": dist, "bldg": bldg,
            "in_rz": in_rz, "excl": excl, "obs": obs,
        }

    def check_boom(self, wx, wz, deg, boom_len=4.65, head_offsets=(2.05, 3.85)):
        rad = math.radians(deg)
        ux, uz = math.cos(rad), math.sin(rad)
        ts = np.linspace(0.45, boom_len, 14)
        pts = np.column_stack([wx + ux * ts, wz + uz * ts])
        hits, ys = self.asph.road_ys(pts)
        n_over = int(hits.sum())
        if n_over < 5:
            return None
        max_ry = float(ys[hits].max())
        head_hits = 0
        for ho in head_offsets:
            q = np.array([[wx + ux * ho, wz + uz * ho]])
            h, hy = self.asph.road_ys(q)
            if bool(h[0]) or self.asph.any_hit(q, pad=0.35)[0]:
                head_hits += 1
                if bool(h[0]):
                    max_ry = max(max_ry, float(hy[0]))
        if head_hits < 2:
            return None
        return {"over": n_over, "head_hits": head_hits, "max_road_y": max_ry}

    def find_mast(self, j, used_all):
        cx, cz = j["center"]
        g = self.build_local(cx, cz, half=18.0, res=0.35)
        xs, zs = g["xs"], g["zs"]
        js, is_ = np.where(g["clean"])
        best = None
        for jj, ii in zip(js, is_):
            wx, wz = float(xs[ii]), float(zs[jj])
            d_c = math.hypot(wx - cx, wz - cz)
            if d_c < 4.8 or d_c > 16.0:
                continue
            if any(math.hypot(wx - ux, wz - uz) < 3.6 for ux, uz in used_all):
                continue
            ad = float(g["dist"][jj, ii])
            if ad < 0.65 or ad > 4.2:
                continue
            pref = j["pref_boom_deg"]
            # test candidate boom angles: fine sweep 15 deg + prefer angles
            for deg in range(0, 360, 15):
                ang_align = min(abs(((deg - p + 180.0) % 360.0) - 180.0) for p in pref)
                if ang_align > 65.0:
                    continue
                bq = self.check_boom(wx, wz, float(deg))
                if bq is None:
                    continue
                score = bq["over"] * 2.2 + bq["head_hits"] * 4.0 - d_c * 0.22 - ang_align * 0.035 - abs(ad - 1.2) * 0.35
                if best is None or score > best["score"]:
                    ky, gy, _ = self.idx.kerb_verge_y(wx, wz)
                    # sample ground min/max under mast footprint
                    fsb_vals = [self.idx.max_ground_y(wx + ox, wz + oz) for ox in (-0.25, 0.0, 0.25) for oz in (-0.25, 0.0, 0.25)]
                    fsb_vals.append(ky)
                    best = {
                        "score": round(score, 3),
                        "x": round(wx, 3), "z": round(wz, 3),
                        "r_from_center": round(d_c, 2),
                        "boom_yaw_deg": float(deg),
                        "boom_len": 4.65,
                        "head_offsets": [2.05, 3.85],
                        "ky": round(ky, 4), "gy": round(gy, 4),
                        "gmin": round(min(fsb_vals), 4), "gmax": round(max(fsb_vals), 4),
                        "mats": sorted({int(g["mat"][jj, ii])}),
                        "over_asph_pts": bq["over"],
                        "max_road_y": round(bq["max_road_y"], 4),
                        "road_clear_bottom_abs": round(bq["max_road_y"] + 5.55, 3),
                        "ad": round(ad, 2),
                        "min_obs_dist": round(float(np.min(np.hypot(self.obs_arr[:, 0] - wx, self.obs_arr[:, 1] - wz))), 2) if len(self.obs_arr) else 99.0,
                    }
        if best is None:
            return None, g
        return best, g

    def find_peds(self, j, mast, used, g):
        cx, cz = j["center"]
        n_want = int(j.get("n_ped", 2))
        xs, zs = g["xs"], g["zs"]
        # Pedestrians need slightly smaller obs clearance (1.15m) so allow cells that are clean except obs
        p_clean = g["in_rz"] & (~g["excl"]) & (~g["bldg"]) & np.isin(g["mat"], [2, 3, 7, 8, 9, 10, 12, 13])
        # Asphalt clear by >= 0.50m: dilate asphalt 0.50
        r_c = int(math.ceil(0.50 / g["res"]))
        asph50 = g["asph"].copy()
        for dz in range(-r_c, r_c + 1):
            for dx in range(-r_c, r_c + 1):
                if dx * dx + dz * dz > r_c * r_c + 1:
                    continue
                asph50 |= np.roll(np.roll(g["asph"], dz, axis=0), dx, axis=1)
        p_ok = p_clean & (~asph50) & (~g["obs"])
        js, is_ = np.where(p_ok)
        boom_rad = math.radians(mast["boom_yaw_deg"])
        cands = []
        for jj, ii in zip(js, is_):
            wx, wz = float(xs[ii]), float(zs[jj])
            r_cd = math.hypot(wx - cx, wz - cz)
            if r_cd < 4.0 or r_cd > 15.5:
                continue
            d_mast = math.hypot(wx - mast["x"], wz - mast["z"])
            if d_mast < 4.4:
                continue
            if any(math.hypot(wx - ux, wz - uz) < 3.8 for ux, uz in used):
                continue
            ad = float(g["dist"][jj, ii])
            if ad > 4.0:
                continue
            # find facing direction toward road (asphalt within 0.75..4.5m)
            best_dir = None
            for da in range(0, 360, 15):
                ra = math.radians(da)
                dx, dz = math.cos(ra), math.sin(ra)
                ts = np.array([0.85, 1.4, 2.1, 3.0, 4.0])
                pts = np.column_stack([wx + dx * ts, wz + dz * ts])
                if self.asph.any_hit(pts).any():
                    align = abs(math.cos(ra - boom_rad))
                    if best_dir is None or align > best_dir[0]:
                        best_dir = (align, float(da))
            if best_dir is None:
                continue
            ky, gy, _ = self.idx.kerb_verge_y(wx, wz)
            fsb_vals = [self.idx.max_ground_y(wx + ox, wz + oz) for ox in (-0.18, 0.0, 0.18) for oz in (-0.18, 0.0, 0.18)]
            fsb_vals.append(ky)
            # obstacle distance (actual, not raster)
            od = float(np.min(np.hypot(self.obs_arr[:, 0] - wx, self.obs_arr[:, 1] - wz))) if len(self.obs_arr) else 99.0
            cands.append({
                "x": round(wx, 3), "z": round(wz, 3),
                "yaw_deg": best_dir[1],
                "ky": round(ky, 4), "gy": round(gy, 4),
                "gmin": round(min(fsb_vals), 4), "gmax": round(max(fsb_vals), 4),
                "r_from_center": round(r_cd, 2),
                "mats": sorted({int(g["mat"][jj, ii])}),
                "d_mast": round(d_mast, 2),
                "obs_dist": round(od, 2),
                "align": round(best_dir[0], 2),
                "ad": round(ad, 2),
            })
        # Greedy pick spread around junction
        cands.sort(key=lambda c: (-(c["align"] * 2.4 + min(c["obs_dist"], 4.0) * 0.5 + min(c["ad"], 2.5) * 0.2) + abs(c["d_mast"] - 8.5) * 0.15))
        chosen = []
        for c in cands:
            if len(chosen) >= n_want:
                break
            if any(math.hypot(c["x"] - u["x"], c["z"] - u["z"]) < 4.2 for u in chosen):
                continue
            ang_c = math.atan2(c["z"] - cz, c["x"] - cx)
            sep_ok = True
            for u in chosen:
                ang_u = math.atan2(u["z"] - cz, u["x"] - cx)
                dd = abs(((ang_c - ang_u + math.pi) % (2 * math.pi)) - math.pi)
                if dd < math.radians(55.0) and abs(c["r_from_center"] - u["r_from_center"]) < 4.5:
                    sep_ok = False
                    break
            if not sep_ok:
                continue
            chosen.append(c)
        return chosen


def main():
    t0 = time.time()
    pl = Planner()
    used_all = []
    out_juncs = []
    failed = []
    total_masts = 0
    total_peds = 0
    for j in sorted(JUNCTIONS, key=lambda x: (x["priority"], x["id"])):
        mast, g = pl.find_mast(j, used_all)
        if mast is None:
            print(f"[plan] FAIL mast {j['id']}", flush=True)
            failed.append(j["id"])
            continue
        used = [(mast["x"], mast["z"])]
        mast["add_stvo"] = j.get("add_stvo", "none")
        peds = pl.find_peds(j, mast, used, g)
        item = {
            "id": j["id"], "name": j["name"], "center": list(j["center"]),
            "priority": j["priority"], "mast": mast, "peds": peds,
            "add_stvo": j.get("add_stvo", "none"),
        }
        out_juncs.append(item)
        used_all.append((mast["x"], mast["z"]))
        for p in peds:
            used_all.append((p["x"], p["z"]))
        total_masts += 1
        total_peds += len(peds)
        print(
            f"[plan] {j['id']:30s} mast=({mast['x']:8.2f},{mast['z']:8.2f}) r={mast['r_from_center']:4.1f} "
            f"boom={mast['boom_yaw_deg']:5.1f} over={mast['over_asph_pts']:2d}/14 roadY={mast['max_road_y']:.2f} "
            f"mats={mast['mats']} ad={mast['ad']:.2f} obs={mast['min_obs_dist']:.1f} peds={len(peds)}",
            flush=True,
        )
        for pi, p in enumerate(peds):
            print(f"       ped{pi}: ({p['x']:8.2f},{p['z']:8.2f}) yaw={p['yaw_deg']:5.1f} r={p['r_from_center']:4.1f} mats={p['mats']} ad={p['ad']:.2f} df={p['obs_dist']:.1f}", flush=True)
    plan = {
        "version": "1.0",
        "junction_count": len(out_juncs),
        "mast_count": total_masts,
        "ped_pole_count": total_peds,
        "failed": failed,
        "junctions": out_juncs,
    }
    with open(PLAN_JSON, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=1, ensure_ascii=True)
    print(f"[plan] saved {PLAN_JSON}: junctions={len(out_juncs)} masts={total_masts} peds={total_peds} failed={failed} ({time.time()-t0:.1f}s)", flush=True)


if __name__ == "__main__":
    main()
