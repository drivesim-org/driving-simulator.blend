#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
plan_bus_stops.py -- Data-driven placement planner for Baunatal NVV Bus Stops & Shelters.

For every real Baunatal OSM bus stop inside RedZoneMask (excluding ZOB 520..735,-95..95
and THA 5-7 720..880,130..240), locates exact, collision-free footprints on sidewalk/
verge/kerb strips >= 0.35 m outside GM_ASPHALT for:
  - Baunatal NVV red glass bus shelters (bays=2, L=4.85, W=2.16 envelope)
  - NVV H-stop pylons with real NVV line numbers
  - German timber/steel waiting benches at unsheltered poles
and writes bus_stops_plan.json.

Strictly ASCII / English (zero Cyrillic).
"""

import glob
import json
import math
import os
import struct
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MX_CW_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
for _p in (BASE_DIR, MX_CW_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx
import baunatal_core_fsb_utils as fsu

# 14 real Baunatal stops inside RedZone excluding ZOB (Stadtmitte 690.4,-17.5, 685.5,-26.3)
# Real NVV lines per stop from DriveSim timetable.json.gz / buslines.json.gz
STOPS = [
    {
        "id": "altenzentrum",
        "name": "Altenzentrum",
        "display": "Altenzentrum",
        "lines": ["60", "159"],
        "poles": [(735.4, -747.9, 128), (726.8, -776.4, 129)],
        "needs_shelter": True,
        "shelter_pole": 1,
        "benches": [0],
    },
    {
        "id": "am_goldacker",
        "name": "Am Goldacker",
        "display": "Am Goldacker",
        "lines": ["51", "60", "66", "67", "159"],
        "poles": [(793.0, -659.9, 148), (803.7, -671.3, 148)],
        "needs_shelter": True,
        "shelter_pole": 1,
        "benches": [0],
    },
    {
        "id": "aqua_park",
        "name": "Aqua-Park",
        "display": "Aqua-Park",
        "lines": ["51", "66", "67", "159"],
        "poles": [(514.3, -744.8, 135), (585.7, -705.8, 129)],
        "needs_shelter": False,  # z2_bus_shelter_north/south already exist
        "benches": [1],
    },
    {
        "id": "baunataler_werkstaetten",
        "name": "Baunataler Werkstaetten",
        "display": "Baunataler Werkst.",
        "lines": ["61", "63", "64", "66", "67"],
        "poles": [(1088.6, 211.3, 183)],
        "needs_shelter": True,
        "shelter_pole": 0,
        "benches": [],
    },
    {
        "id": "erich_kaestner_schule",
        "name": "Erich Kaestner Schule",
        "display": "Erich-Kaestner-Schule",
        "lines": ["67", "159"],
        "poles": [(-230.6, -324.2, 640)],
        "needs_shelter": True,
        "shelter_pole": 0,
        "benches": [],
    },
    {
        "id": "friedhof",
        "name": "Friedhof",
        "display": "Friedhof",
        "lines": ["51", "60", "66", "67"],
        "poles": [(996.4, -191.2, 137), (1038.9, -231.7, 137)],
        "needs_shelter": True,
        "shelter_pole": 1,
        "benches": [0],
    },
    {
        "id": "jugendzentrum",
        "name": "Jugendzentrum",
        "display": "Jugendzentrum",
        "lines": ["54", "61", "66", "67", "159"],
        "poles": [(214.9, -315.0, 183), (208.0, -325.4, 151)],
        "needs_shelter": False,  # z3_bus_shelter_north/south already exist
        "benches": [],
    },
    {
        "id": "langenbergstrasse",
        "name": "Langenbergstrasse",
        "display": "Langenbergstrasse",
        "lines": ["60"],
        "poles": [(821.9, -420.5, 134)],
        "needs_shelter": True,
        "shelter_pole": 0,
        "benches": [],
    },
    {
        "id": "laerchenweg",
        "name": "Laerchenweg",
        "display": "Laerchenweg",
        "lines": ["51", "66", "67"],
        "poles": [(996.9, -640.0, 128), (1046.0, -652.6, 129)],
        "needs_shelter": True,
        "shelter_pole": 1,
        "benches": [0],
    },
    {
        "id": "parkstadion",
        "name": "Parkstadion",
        "display": "Parkstadion",
        "lines": ["54", "61", "66", "67", "159"],
        "poles": [(-75.8, -347.6, 131), (-80.4, -362.6, 129)],
        "needs_shelter": True,
        "shelter_pole": 1,
        "benches": [0],
    },
    {
        "id": "rathaus",
        "name": "Rathaus",
        "display": "Rathaus",
        "lines": ["60", "63", "67"],
        "poles": [(962.4, -369.1, 129), (949.5, -352.4, 129)],
        "needs_shelter": True,  # existing 4-bay shelter at (966.8,-374.5) covers pole 0 side
        "shelter_pole": 1,
        "benches": [0],
    },
    {
        "id": "rudolf_diesel_strasse",
        "name": "Rudolf-Diesel-Strasse",
        "display": "Rudolf-Diesel-Str.",
        "lines": ["54", "61", "63", "66", "67", "159"],
        "poles": [(542.4, -272.0, 132), (527.4, -267.8, 132)],
        "needs_shelter": True,
        "shelter_pole": 0,
        "benches": [1],
    },
    {
        "id": "rundsporthalle",
        "name": "Rundsporthalle",
        "display": "Rundsporthalle",
        "lines": ["67"],
        "poles": [(641.7, -334.7, 640)],
        "needs_shelter": True,
        "shelter_pole": 0,
        "benches": [],
    },
    {
        "id": "schulungszentrum",
        "name": "Schulungszentrum",
        "display": "Schulungszentrum",
        "lines": ["61", "67"],
        "poles": [(-408.9, -335.1, 135), (-422.5, -348.3, 135)],
        "needs_shelter": True,
        "shelter_pole": 1,
        "benches": [],
    },
]


def in_zob(x, z, pad=0.0):
    return 520.0 - pad <= x <= 735.0 + pad and -95.0 - pad <= z <= 95.0 + pad


def in_tha57(x, z, pad=0.0):
    return 720.0 - pad <= x <= 880.0 + pad and 130.0 - pad <= z <= 240.0 + pad


def load_glb_points(path):
    raw = open(path, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    g = json.loads(raw[20:20 + jlen].decode("utf-8"))
    bin_off = 20 + jlen + 8
    acc = g["accessors"]
    bvs = g["bufferViews"]
    ctype = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
    pts = []
    for mesh in g.get("meshes", []):
        for pr in mesh.get("primitives", []):
            a = acc[pr["attributes"]["POSITION"]]
            bv = bvs[a["bufferView"]]
            off = bin_off + int(bv.get("byteOffset", 0)) + int(a.get("byteOffset", 0))
            arr = np.frombuffer(raw, dtype=ctype[a["componentType"]], count=a["count"] * 3, offset=off).reshape(-1, 3)
            pts.append(arr.astype(np.float64))
    return np.vstack(pts) if pts else np.zeros((0, 3))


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

    def _raw_hits(self, pts):
        """Return bool array over pts (N,2): True if point lies inside any mat==0 triangle."""
        pts = np.asarray(pts, dtype=np.float64)
        out = np.zeros(len(pts), dtype=bool)
        if len(self.tris) == 0 or len(pts) == 0:
            return out
        cx = np.floor(pts[:, 0] / self.cell).astype(np.int64)
        cz = np.floor(pts[:, 1] / self.cell).astype(np.int64)
        keys = (cx + 100000) * 1000003 + (cz + 100000)
        order = np.argsort(keys)
        sk = keys[order]
        uniq, starts = np.unique(sk, return_index=True)
        for gi, kv in enumerate(uniq):
            s0 = int(starts[gi])
            s1 = int(starts[gi + 1]) if gi + 1 < len(uniq) else len(pts)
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
            ok = (np.abs(den) > 1e-10)
            w0 = np.zeros((len(idxs), len(tids)), dtype=np.float64)
            w1 = np.zeros_like(w0)
            den_s = np.where(ok, den, 1.0)
            w0 = ((z1 - z2) * (qx - x2) + (x2 - x1) * (qz - z2)) / den_s
            w1 = ((z2 - z0) * (qx - x2) + (x0 - x2) * (qz - z2)) / den_s
            w2 = 1.0 - w0 - w1
            hit = np.any(ok & (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4), axis=1)
            out[idxs[hit]] = True
            out[idxs[hit]] = True
        return out

    def any_hit(self, pts, pad=0.0):
        pts = np.asarray(pts, dtype=np.float64)
        res = self._raw_hits(pts)
        if pad <= 1e-6:
            return res
        d = pad * 0.70710678
        offsets = [(pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
                   (d, d), (-d, d), (d, -d), (-d, -d)]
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

    def hit(self, wx, wz, pad=0.0):
        return bool(self.any_hit(np.array([[wx, wz]]), pad=pad)[0])


class Planner:
    def __init__(self):
        self.rz = rc.RedZoneMask()
        self.idx = fx.ExactFSBIndex()
        self.asph = FastAsphQuery(self.idx)
        lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
        self.lm = lm
        self.cboxes = []
        seen = set()
        for fn in sorted(glob.glob(os.path.join(rc.COLLISION_DIR, "*_collisions.json"))):
            if os.path.basename(fn) == "baunatal_redzone_master_collisions.json":
                continue
            dd = json.load(open(fn, "r", encoding="utf-8"))
            for b in dd.get("boxes", []):
                cid = b.get("id", "")
                if cid in seen:
                    continue
                seen.add(cid)
                cx, cz = float(b.get("cx", 0)), float(b.get("cz", 0))
                L, W = float(b.get("length", 2)), float(b.get("width", 2))
                yr = math.radians(float(b.get("yawDeg", 0)))
                aabb = b.get("aabb")
                if isinstance(aabb, list) and len(aabb) == 4:
                    x0, x1, z0, z1 = [float(v) for v in aabb]
                else:
                    rx = 0.5 * (L * abs(math.cos(yr)) + W * abs(math.sin(yr)))
                    rz = 0.5 * (L * abs(math.sin(yr)) + W * abs(math.cos(yr)))
                    x0, x1, z0, z1 = cx - rx, cx + rx, cz - rz, cz + rz
                self.cboxes.append((cid, b.get("kind", ""), x0, x1, z0, z1, cx, cz, L, W, yr))
        self._obs_cache = {}
        self._glb_raw = {}
        self._init_height_tiles()

    def _init_height_tiles(self):
        self._htiles = []
        for ix, iz in fx.REDZONE_TILES:
            p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
            if not os.path.exists(p):
                continue
            hdr, payload = fsu._read_fsb(p)
            secs = hdr["sections"]
            tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
            size = float(hdr.get("size", 500.0))
            n_grid = int(hdr.get("terrainN", 101))
            t_min = float(hdr.get("terrainMin", hdr["yBase"]))
            t_scale = float(hdr.get("terrainScale", 0.04))
            hgt_raw = fsu._decode_section(payload, secs["hgt"])
            hgt = (t_min + hgt_raw.astype(np.float64) * t_scale).reshape(n_grid, n_grid)
            self._htiles.append((tcx - size * 0.5, tcz - size * 0.5, size, n_grid, hgt))

    def hgt_vec(self, wx, wz):
        wx = np.asarray(wx, dtype=np.float64)
        wz = np.asarray(wz, dtype=np.float64)
        out = np.full(len(wx), 209.0, dtype=np.float64)
        hs = np.zeros(len(wx), dtype=bool)
        for x0, z0, size, n, h in self._htiles:
            m = (~hs) & (wx >= x0) & (wx <= x0 + size) & (wz >= z0) & (wz <= z0 + size)
            if not np.any(m):
                continue
            step = size / (n - 1)
            fx_ = np.clip((wx[m] - x0) / step, 0.0, n - 1.0001)
            fz_ = np.clip((wz[m] - z0) / step, 0.0, n - 1.0001)
            i = np.floor(fx_).astype(np.int32)
            j = np.floor(fz_).astype(np.int32)
            tx = fx_ - i
            tz = fz_ - j
            h00 = h[j, i]
            h10 = h[j, i + 1]
            h01 = h[j + 1, i]
            h11 = h[j + 1, i + 1]
            v1 = h00 + (h10 - h00) * tx + (h01 - h00) * tz
            v2 = h11 + (h01 - h11) * (1.0 - tx) + (h10 - h11) * (1.0 - tz)
            out[m] = np.where(tx + tz <= 1.0, v1, v2)
            hs[m] = True
        return out

    def _load_glb_world(self, b):
        bid = b.get("id", "")
        if bid in self._glb_raw:
            return self._glb_raw[bid]
        ex, ez = float(b.get("x", 0)), float(b.get("z", 0))
        glb_rel = b.get("glb") or f"landmarks/{bid}.glb"
        gp = os.path.join(rc.LANDMARKS_DIR, os.path.basename(glb_rel))
        if not os.path.exists(gp):
            gp = os.path.join(rc.LANDMARKS_DIR, f"{bid}.glb")
        if not os.path.exists(gp):
            self._glb_raw[bid] = None
            return None
        ga = b.get("groundAnchor")
        if isinstance(ga, list) and len(ga) >= 2:
            gy = float(self.idx.hgt_at(float(ga[0]), float(ga[1])))
        else:
            gy = float(self.idx.hgt_at(ex, ez))
        arr = load_glb_points(gp)
        if len(arr) == 0:
            self._glb_raw[bid] = None
            return None
        sc = float(b.get("scale", 1.0))
        yaw = math.radians(float(b.get("yawDeg", 0.0)))
        ca, sa = math.cos(yaw), math.sin(yaw)
        lx = arr[:, 0] * sc
        ly = arr[:, 1] * sc
        lz = arr[:, 2] * sc
        wx = ex + lx * ca + lz * sa
        wz = ez - lx * sa + lz * ca
        wy = gy + float(b.get("yOffset", 0.0)) + ly
        res = (wx, wy, wz)
        self._glb_raw[bid] = res
        return res

    def load_local_obstacles(self, px, pz, half=32.0, max_h=2.95):
        key = (round(px, 1), round(pz, 1), half, max_h)
        if key in self._obs_cache:
            return self._obs_cache[key]
        pts_list = []
        for b in self.lm.get("buildings", []):
            bid = b.get("id", "")
            if bid.startswith("bz_redzone_nvv_bus_stops") or "_tree_" in bid:
                continue
            raw = self._load_glb_world(b)
            if raw is None:
                continue
            wx, wy, wz = raw
            m = (np.abs(wx - px) <= half) & (np.abs(wz - pz) <= half)
            if not np.any(m):
                continue
            qx, qy, qz = wx[m], wy[m], wz[m]
            dy = qy - self.hgt_vec(qx, qz)
            keep = (dy >= -0.08) & (dy <= max_h)
            if np.any(keep):
                pts_list.append(np.column_stack([qx[keep], qz[keep]]))
        res = np.vstack(pts_list) if pts_list else np.zeros((0, 2))
        self._obs_cache[key] = res
        return res

    def _dummy_load_local_obstacles_old(self, px, pz, half=32.0):
        """Load actual GLB vertices of landmarks overlapping [px-half..px+half] for collision avoidance."""
        key = (round(px, 1), round(pz, 1), half)
        if key in self._obs_cache:
            return self._obs_cache[key]
        pts_list = []
        for b in self.lm.get("buildings", []):
            bid = b.get("id", "")
            if bid.startswith("bz_redzone_nvv_bus_stops") or "_tree_" in bid:
                continue
            ex, ez = float(b.get("x", 0)), float(b.get("z", 0))
            if abs(ex - px) > half + 320 or abs(ez - pz) > half + 320:
                continue
            glb_rel = b.get("glb") or f"landmarks/{bid}.glb"
            gp = os.path.join(rc.LANDMARKS_DIR, os.path.basename(glb_rel))
            if not os.path.exists(gp):
                gp = os.path.join(rc.LANDMARKS_DIR, f"{bid}.glb")
            if not os.path.exists(gp):
                continue
            ga = b.get("groundAnchor")
            try:
                if isinstance(ga, list) and len(ga) >= 2:
                    gy = float(self.idx.hgt_at(float(ga[0]), float(ga[1])))
                else:
                    gy = float(self.idx.hgt_at(ex, ez))
                arr = load_glb_points(gp)
                if len(arr) == 0:
                    continue
                wx = arr[:, 0] + ex
                wz = arr[:, 2] + ez
                wy = arr[:, 1] + gy + float(b.get("yOffset", 0.0))
                d = np.maximum(np.abs(wx - px), np.abs(wz - pz))
                m = (d <= half) & (wy <= gy + 4.5)
                if np.any(m):
                    pts_list.append(np.column_stack([wx[m], wz[m]]))
            except Exception:
                pass
        res = np.vstack(pts_list) if pts_list else np.zeros((0, 2))
        self._obs_cache[key] = res
        return res

    def build_grid(self, px, pz, half=26.0, res=0.30, obs_pts=None):
        x0 = px - half
        z0 = pz - half
        nx = int(round(2 * half / res)) + 1
        nz = int(round(2 * half / res)) + 1
        xs = x0 + np.arange(nx) * res
        zs = z0 + np.arange(nz) * res
        asph = np.zeros((nz, nx), dtype=bool)
        mat = np.full((nz, nx), -1, dtype=np.int32)
        xmin, xmax, zmin, zmax = xs[0], xs[-1], zs[0], zs[-1]
        tris = self.idx.tris
        sel = (tris[:, :, 0].max(axis=1) >= xmin - 1) & (tris[:, :, 0].min(axis=1) <= xmax + 1) & \
              (tris[:, :, 2].max(axis=1) >= zmin - 1) & (tris[:, :, 2].min(axis=1) <= zmax + 1)
        tids = np.where(sel)[0]
        X = xs[None, :]
        Z = zs[:, None]
        for tid in tids:
            tri = tris[tid]
            m = int(self.idx.mats[tid])
            ax, ay, az = float(tri[0, 0]), float(tri[0, 1]), float(tri[0, 2])
            bx, by, bz = float(tri[1, 0]), float(tri[1, 1]), float(tri[1, 2])
            cx_, cy_, cz_ = float(tri[2, 0]), float(tri[2, 1]), float(tri[2, 2])
            den = (bz - cz_) * (ax - cx_) + (cx_ - bx) * (az - cz_)
            if abs(den) < 1e-10:
                continue
            ix0 = max(0, int(math.floor((min(ax, bx, cx_) - xmin) / res)))
            ix1 = min(nx - 1, int(math.ceil((max(ax, bx, cx_) - xmin) / res)))
            iz0 = max(0, int(math.floor((min(az, bz, cz_) - zmin) / res)))
            iz1 = min(nz - 1, int(math.ceil((max(az, bz, cz_) - zmin) / res)))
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
        # Dilate asphalt by ceil(0.35/res) cells
        r_clear = int(math.ceil(0.35 / res))
        asph_dil = asph.copy()
        for dz in range(-r_clear, r_clear + 1):
            for dx in range(-r_clear, r_clear + 1):
                if dx * dx + dz * dz > r_clear * r_clear + 1:
                    continue
                asph_dil |= np.roll(np.roll(asph, dz, axis=0), dx, axis=1)
        in_rz = np.zeros((nz, nx), dtype=bool)
        excl = np.zeros((nz, nx), dtype=bool)
        # vectorized redzone mask lookup
        cal = self.rz.cal
        px_map = cal["pin_x"] + (xs[None, :] - cal["pin_wx"]) / cal["m_per_px"]
        py_map = cal["pin_y"] + (zs[:, None] - cal["pin_wz"]) / cal["m_per_px"]
        sx = np.round(px_map / self.rz.ds).astype(np.int32)
        sy = np.round(py_map / self.rz.ds).astype(np.int32)
        okx = (sx >= 0) & (sx < self.rz.sW)
        oky = (sy >= 0) & (sy < self.rz.sH)
        sx_c = np.clip(sx, 0, self.rz.sW - 1)
        sy_c = np.clip(sy, 0, self.rz.sH - 1)
        in_rz = (okx & oky) & self.rz.inside[np.broadcast_to(sy_c, (nz, nx)), np.broadcast_to(sx_c, (nz, nx))]
        excl = ((xs[None, :] >= 518.0) & (xs[None, :] <= 737.0) & (zs[:, None] >= -97.0) & (zs[:, None] <= 97.0)) | \
               ((xs[None, :] >= 718.0) & (xs[None, :] <= 882.0) & (zs[:, None] >= 128.0) & (zs[:, None] <= 242.0))
        cbox = np.zeros((nz, nx), dtype=bool)
        r_cb = int(math.ceil(0.45 / res))
        for cid, kind, bx0, bx1, bz0, bz1, *_ in self.cboxes:
            if bx1 + 1.0 < xmin or bx0 - 1.0 > xmax or bz1 + 1.0 < zmin or bz0 - 1.0 > zmax:
                continue
            ix0 = max(0, int(math.floor((bx0 - xmin) / res)) - r_cb)
            ix1 = min(nx - 1, int(math.ceil((bx1 - xmin) / res)) + r_cb)
            iz0 = max(0, int(math.floor((bz0 - zmin) / res)) - r_cb)
            iz1 = min(nz - 1, int(math.ceil((bz1 - zmin) / res)) + r_cb)
            if ix0 <= ix1 and iz0 <= iz1:
                cbox[iz0:iz1 + 1, ix0:ix1 + 1] = True
        obs = np.zeros((nz, nx), dtype=bool)
        if obs_pts is not None and len(obs_pts) > 0:
            oi = np.round((obs_pts[:, 0] - xmin) / res).astype(np.int32)
            oj = np.round((obs_pts[:, 1] - zmin) / res).astype(np.int32)
            valid = (oi >= 0) & (oi < nx) & (oj >= 0) & (oj < nz)
            obs[oj[valid], oi[valid]] = True
            r_obs = max(1, int(math.ceil(0.45 / res)))
            obs_d = obs.copy()
            for dz in range(-r_obs, r_obs + 1):
                for dx in range(-r_obs, r_obs + 1):
                    if dx * dx + dz * dz > r_obs * r_obs + 1:
                        continue
                    obs_d |= np.roll(np.roll(obs, dz, axis=0), dx, axis=1)
            obs = obs_d
        # Asphalt distance map (cells * res), capped at 7m
        dist = np.full((nz, nx), 9.0, dtype=np.float32)
        dist[asph] = 0.0
        mc = int(round(7.0 / res))
        for dz in range(-mc, mc + 1):
            for dx in range(-mc, mc + 1):
                d = math.hypot(dx, dz) * res
                if d > 7.0:
                    continue
                sh = np.roll(np.roll(asph, dz, axis=0), dx, axis=1)
                dist = np.where(sh, np.minimum(dist, d), dist)
        gy, gx = np.gradient(dist, res)
        gnorm = np.hypot(gx, gy) + 1e-6
        nx_a = -gx / gnorm
        nz_a = -gy / gnorm
        # Fallback normals for cells >7 m from asphalt: nearest asphalt cell (vectorized)
        aj, ai = np.where(asph)
        if len(ai) > 0:
            stride = max(1, len(ai) // 2500)
            ax_c = xs[ai[::stride]]
            az_c = zs[aj[::stride]]
            far_j, far_i = np.where(dist >= 8.5)
            if len(far_i) > 0:
                fxs = xs[far_i][:, None]
                fzs = zs[far_j][:, None]
                d2 = (fxs - ax_c[None, :]) ** 2 + (fzs - az_c[None, :]) ** 2
                k = np.argmin(d2, axis=1)
                vx = ax_c[k] - xs[far_i]
                vz = az_c[k] - zs[far_j]
                vd = np.maximum(np.hypot(vx, vz), 1e-6)
                nx_a[far_j, far_i] = vx / vd
                nz_a[far_j, far_i] = vz / vd
        clean = in_rz & (~asph_dil) & (~excl) & (~cbox) & (~obs)
        good_mat = np.isin(mat, [2, 3, 7, 8, 9, 12])
        return {
            "x0": x0, "z0": z0, "res": res, "nx": nx, "nz": nz, "xs": xs, "zs": zs,
            "asph": asph, "asph_dil": asph_dil, "mat": mat, "in_rz": in_rz,
            "cbox": cbox, "obs": obs, "dist": dist, "nx_a": nx_a, "nz_a": nz_a,
            "clean": clean & good_mat, "clean_any": clean, "good_mat": good_mat,
        }

    def grid_cell(self, g, x, z):
        i = int(round((x - g["x0"]) / g["res"]))
        j = int(round((z - g["z0"]) / g["res"]))
        if 0 <= i < g["nx"] and 0 <= j < g["nz"]:
            return i, j
        return None

    def check_exact_footprint(self, cx, cz, yaw_deg, loc_pts, asph_clear=0.35):
        c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
        wpts = []
        for lx, ly in loc_pts:
            wx = cx + lx * c - ly * s
            wz = cz - lx * s - ly * c
            if not self.rz.contains(wx, wz):
                return False, "rz"
            if in_zob(wx, wz, 1.5) or in_tha57(wx, wz, 1.5):
                return False, "excl"
            wpts.append((wx, wz))
        hits = self.asph.any_hit(np.array(wpts), pad=asph_clear)
        if np.any(hits):
            return False, "asph"
        return True, "ok"

    def check_world_points(self, wpts, asph_clear=0.35):
        for wx, wz in wpts:
            if not self.rz.contains(wx, wz):
                return False, "rz"
            if in_zob(wx, wz, 1.5) or in_tha57(wx, wz, 1.5):
                return False, "excl"
        hits = self.asph.any_hit(np.array(wpts), pad=asph_clear)
        if np.any(hits):
            return False, "asph"
        return True, "ok"

    def gen_rect_pts(self, cx, cz, yaw_deg, x0, x1, y0, y1, step=0.30):
        c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
        nu = max(2, int(math.ceil((x1 - x0) / step)))
        nv = max(2, int(math.ceil((y1 - y0) / step)))
        out = []
        for iu in range(nu + 1):
            lx = x0 + (x1 - x0) * iu / nu
            for iv in range(nv + 1):
                ly = y0 + (y1 - y0) * iv / nv
                out.append((cx + lx * c - ly * s, cz - lx * s - ly * c))
        return out

    def search_shelter(self, px, pz):
        obs_pts = self.load_local_obstacles(px, pz, half=30.0)
        g = self.build_grid(px, pz, half=22.0, res=0.45, obs_pts=obs_pts)
        # Exact vertex envelope of add_baunatal_bus_shelter(bays=2):
        # local X in [-2.43, 2.43], local Y in [-1.03, 1.13]
        sh_verts = [
            (-2.43, -1.03), (2.43, -1.03), (2.43, 1.13), (-2.43, 1.13),
            (-2.43, 0.0), (2.43, 0.0), (0.0, -1.03), (0.0, 1.13),
            (0.0, 0.0), (-1.2, -1.03), (1.2, 1.13), (-1.2, 1.13), (1.2, -1.03),
        ]
        cands = []
        xs, zs = g["xs"], g["zs"]
        js, is_ = np.where(g["clean_any"] & (g["dist"] >= 1.4) & (g["dist"] <= 6.8))
        for j, i in zip(js, is_):
            cx, cz = float(xs[i]), float(zs[j])
            d_pole = math.hypot(cx - px, cz - pz)
            if d_pole > 16.0:
                continue
            nx_a, nz_a = float(g["nx_a"][j, i]), float(g["nz_a"][j, i])
            yaw = math.degrees(math.atan2(-nx_a, -nz_a)) % 360.0
            pts = self.gen_rect_pts(cx, cz, yaw, -2.43, 2.43, -1.03, 1.13, step=0.55)
            ok_grid = True
            for wx, wz in pts:
                ci = self.grid_cell(g, wx, wz)
                if ci is None or not g["clean_any"][ci[1], ci[0]]:
                    ok_grid = False
                    break
            if not ok_grid:
                continue
            ok_ex, why = self.check_world_points(pts, asph_clear=0.35)
            if not ok_ex:
                continue
            di, dj = self.grid_cell(g, cx, cz)
            ad = float(g["dist"][dj, di])
            m_here = int(g["mat"][dj, di])
            mat_bonus = 0.0 if m_here in (7, 8, 9) else 1.8
            n_good = 0
            for wx, wz in pts:
                ci = self.grid_cell(g, wx, wz)
                if ci is not None and g["good_mat"][ci[1], ci[0]]:
                    n_good += 1
            frac_good = n_good / float(max(1, len(pts)))
            score = d_pole + abs(ad - 2.3) * 0.6 + mat_bonus - frac_good
            cands.append((score, cx, cz, yaw, d_pole, ad, m_here))
        cands.sort(key=lambda t: t[0])
        return cands[:10], g

    def search_small(self, px, pz, mode="pylon", prop_id=None):
        obs_pts = self.load_local_obstacles(px, pz, half=18.0, max_h=3.45 if mode == "pylon" else 2.95)
        g = self.build_grid(px, pz, half=14.0, res=0.40, obs_pts=obs_pts)
        if mode == "pylon":
            lx0, lx1, ly0, ly1 = -0.30, 0.30, -0.16, 0.30
            asph_clear = 0.35
            max_r = 9.0
            pref_ad = 1.2
        else:
            lx0, lx1, ly0, ly1 = -0.92, 0.92, -0.38, 0.38
            asph_clear = 0.35
            max_r = 10.0
            pref_ad = 1.6
        verts = [(lx0, ly0), (lx1, ly0), (lx1, ly1), (lx0, ly1), (0, 0)]
        cands = []
        xs, zs = g["xs"], g["zs"]
        js, is_ = np.where(g["clean_any"] & (g["dist"] >= 0.45) & (g["dist"] <= 8.0))
        for j, i in zip(js, is_):
            cx, cz = float(xs[i]), float(zs[j])
            d_pole = math.hypot(cx - px, cz - pz)
            if d_pole > max_r:
                continue
            nx_a, nz_a = float(g["nx_a"][j, i]), float(g["nz_a"][j, i])
            yaw = math.degrees(math.atan2(-nx_a, -nz_a)) % 360.0
            for dyaw in (0.0,) if mode == "pylon" else (0.0, 20.0, -20.0):
                yaw_t = (yaw + dyaw) % 360.0
                pts = self.gen_rect_pts(cx, cz, yaw_t, lx0, lx1, ly0, ly1, step=0.45)
                ok_grid = True
                for wx, wz in pts:
                    ci = self.grid_cell(g, wx, wz)
                    if ci is None or not g["clean_any"][ci[1], ci[0]]:
                        ok_grid = False
                        break
                if not ok_grid:
                    continue
                ok_ex, why = self.check_world_points(pts, asph_clear=asph_clear)
                if not ok_ex:
                    continue
                ad = float(g["dist"][j, i])
                m_here = int(g["mat"][j, i])
                mat_bonus = 0.0 if m_here in (7, 8, 9, 12) else 0.8
                score = d_pole + abs(ad - pref_ad) * 0.4 + mat_bonus + abs(dyaw) * 0.01
                cands.append((score, cx, cz, yaw_t, d_pole, ad, m_here))
                break
        cands.sort(key=lambda t: t[0])
        return cands[:10], g


def main():
    pl = Planner()
    plan = {"stops": [], "items": []}
    for st in STOPS:
        print(f"\n================ {st['id']} ({st['name']}) lines={st['lines']} ================", flush=True)
        entry = {"id": st["id"], "name": st["name"], "display": st["display"], "lines": st["lines"], "poles": [], "shelter": None}
        for pi, (px, pz, fl) in enumerate(st["poles"]):
            cands, g = pl.search_small(px, pz, mode="pylon")
            if cands:
                sc, cx, cz, yaw, d_pole, ad, m_here = cands[0]
                ky = pl.idx.kerb_verge_y(cx, cz)[0]
                ky_pole = pl.idx.kerb_verge_y(px, pz)[0]
                print(f"  PYLON pole[{pi}] ({px},{pz}) fl={fl} -> ({cx:.2f},{cz:.2f}) yaw={yaw:.1f} d={d_pole:.2f} ad={ad:.2f} m={m_here} ky={ky:.2f}", flush=True)
                entry["poles"].append({
                    "pole_idx": pi, "pole_wx": px, "pole_wz": pz, "flags": fl,
                    "wx": round(cx, 2), "wz": round(cz, 2), "yaw": round(yaw, 1),
                    "ky": round(ky, 3), "ky_pole": round(ky_pole, 3), "dist_pole": round(d_pole, 2),
                })
            else:
                print(f"  PYLON pole[{pi}] ({px},{pz}) NO SPOT FOUND!", flush=True)
                entry["poles"].append({"pole_idx": pi, "pole_wx": px, "pole_wz": pz, "flags": fl, "wx": None, "wz": None})
        if st["needs_shelter"]:
            sp_i = st["shelter_pole"]
            spx, spz, _ = st["poles"][sp_i]
            cands, g = pl.search_shelter(spx, spz)
            if cands:
                print(f"  SHELTER candidates near pole[{sp_i}] ({spx},{spz}):", flush=True)
                for c in cands[:4]:
                    sc, cx, cz, yaw, d_pole, ad, m_here = c
                    ky = pl.idx.kerb_verge_y(cx, cz)[0]
                    print(f"    ({cx:.2f},{cz:.2f}) yaw={yaw:.1f} d_pole={d_pole:.2f} ad={ad:.2f} m={m_here} ky={ky:.2f} score={sc:.2f}", flush=True)
                sc, cx, cz, yaw, d_pole, ad, m_here = cands[0]
                ky = pl.idx.kerb_verge_y(cx, cz)[0]
                entry["shelter"] = {
                    "pole_idx": sp_i, "wx": round(cx, 2), "wz": round(cz, 2),
                    "yaw": round(yaw, 1), "ky": round(ky, 3), "dist_pole": round(d_pole, 2), "ad": round(ad, 2),
                }
            else:
                print(f"  SHELTER near pole[{sp_i}] ({spx},{spz}) NO SPOT FOUND!", flush=True)
        for bp in st.get("benches", []):
            bpx, bpz, _ = st["poles"][bp]
            cands, g = pl.search_small(bpx, bpz, mode="bench")
            if cands:
                sc, cx, cz, yaw, d_pole, ad, m_here = cands[0]
                ky = pl.idx.kerb_verge_y(cx, cz)[0]
                print(f"  BENCH pole[{bp}] ({bpx},{bpz}) -> ({cx:.2f},{cz:.2f}) yaw={yaw:.1f} d={d_pole:.2f} ad={ad:.2f} m={m_here} ky={ky:.2f}", flush=True)
                entry.setdefault("benches", []).append({
                    "pole_idx": bp, "wx": round(cx, 2), "wz": round(cz, 2),
                    "yaw": round(yaw, 1), "ky": round(ky, 3), "dist_pole": round(d_pole, 2),
                })
            else:
                print(f"  BENCH pole[{bp}] ({bpx},{bpz}) NO SPOT FOUND!", flush=True)
        plan["stops"].append(entry)
    out = os.path.join(BASE_DIR, "bus_stops_plan.json")
    json.dump(plan, open(out, "w", encoding="utf-8"), indent=1)
    print("\nSaved plan:", out)


if __name__ == "__main__":
    main()
