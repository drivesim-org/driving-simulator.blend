#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
place_crosswalks.py -- Placement planner for the Baunatal Red-Zone
Road-Edge & Intersection Micro-Detail Module (ID: bz_redzone_junction_microdetails).

Places three families of German roadside junction details strictly on
GM_KERB / GM_VERGE / sidewalk-verge strips (>= 2 cm outside GM_ASPHALT):
  1. Tactile dropped-kerb concrete slabs (DIN 32984 Noppenplatte / Rippenplatte)
     at main Baunatal pedestrian crossings (Z350 signs, FEA, Kirchbaunaer,
     Altenritter, Rudolf-Diesel, ZOB, Theodor-Heuss, marked junctions).
  2. Cast-iron street stormwater gullies (Strassenablauf) every ~28-35 m
     along main arterial kerblines.
  3. Granite corner bollards where major cycleways / paths meet junctions.

Strictly ASCII / English (zero Cyrillic).
"""

import json
import math
import os
import sys
import time
from collections import defaultdict

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
if REDZONE_DIR not in sys.path:
    sys.path.insert(0, REDZONE_DIR)

import fsb_exact as fx
import redzone_common as rc

MICROZONES_JSON = (
    "/home/user/.gemini/antigravity/brain/"
    "dc538804-6411-49e8-a859-3df201100547/scratch/baunatal_48_microzones.json"
)

NON_ROAD_MATS = {2, 3, 7, 8, 9, 12, 13}
VERGE_MATS = {2, 7, 9, 12, 13}
RZ_BBOX = (-465.0, 1265.0, -825.0, 350.0)

NAMED_SITES = [
    ("ZOB_Stadtmitte", 661.63, -26.51),
    ("FEA_Central_Junction", 525.72, -310.49),
    ("FEA_West_Junction", 708.11, -345.98),
    ("FEA_Nordhoff_Crossing", 740.5, -343.1),
    ("Kirchbaunaer_Nordhoff", 1062.4, -322.8),
    ("Altenritter_RudolfDiesel", 556.36, 59.0),
    ("TheodorHeuss_MZ41", 603.36, 215.13),
]


# ==============================================================================
# Fast cached point sampling over ExactFSBIndex
# ==============================================================================

class FastFSB:
    def __init__(self, idx):
        self.idx = idx
        self._c = {}
        self._pad_cache = {}

    def q(self, wx, wz):
        """Return (mats_tuple, has_asph, ground_y). Cached at 1 cm."""
        key = (int(round(wx * 100.0)), int(round(wz * 100.0)))
        v = self._c.get(key)
        if v is not None:
            return v
        hits = self.idx.hits_at(float(wx), float(wz), eps=1e-4)
        if hits:
            mats = tuple(sorted({m for m, _, _ in hits}))
            has_a = 0 in mats
            non_a = [hy for m, hy, _ in hits if m != 0]
            if non_a:
                gy = max(non_a)
            else:
                gy = max(hy for _, hy, _ in hits)
        else:
            mats = ()
            has_a = False
            gy = self.idx.hgt_at(float(wx), float(wz))
        v = (mats, has_a, float(gy))
        self._c[key] = v
        return v

    def asph_pad(self, wx, wz, pad):
        """True if GM_ASPHALT present at (wx,wz) or within pad (8-dir)."""
        k = (int(round(wx * 50.0)), int(round(wz * 50.0)), int(round(pad * 1000.0)))
        v = self._pad_cache.get(k)
        if v is not None:
            return v
        if self.q(wx, wz)[1]:
            self._pad_cache[k] = True
            return True
        d = pad * 0.70710678
        for ox, oz in (
            (pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
            (d, d), (-d, d), (d, -d), (-d, -d),
        ):
            if self.q(wx + ox, wz + oz)[1]:
                self._pad_cache[k] = True
                return True
        self._pad_cache[k] = False
        return False


# ==============================================================================
# Kerb top-edge chain extraction + synthetic kerbless asphalt boundary chains
# ==============================================================================

def _chain_from_edges(edges, min_len=4.0, kind="kerb"):
    key = lambda p: (round(p[0], 2), round(p[1], 2))
    adj = defaultdict(list)
    nodes = {}
    for ei, (p, q) in enumerate(edges):
        kp = key(p)
        kq = key(q)
        if kp == kq:
            continue
        adj[kp].append((kq, ei))
        adj[kq].append((kp, ei))
        nodes[kp] = p
        nodes[kq] = q

    used = [False] * len(edges)
    raw = []

    def trace(sk):
        for nk, ei in adj[sk]:
            if used[ei]:
                continue
            pts = [sk]
            e = ei
            nxt = nk
            while True:
                used[e] = True
                pts.append(nxt)
                if len(adj[nxt]) != 2:
                    break
                ne = None
                for kk, ee in adj[nxt]:
                    if not used[ee]:
                        ne = (kk, ee)
                        break
                if ne is None:
                    break
                nxt, e = ne[0], ne[1]
            if len(pts) >= 2:
                raw.append(pts)

    for sk in [k for k, v in adj.items() if len(v) != 2]:
        trace(sk)
    for ei, (p, q) in enumerate(edges):
        if used[ei]:
            continue
        kp = key(p)
        pts = [kp]
        e = ei
        nxt = key(q)
        while True:
            used[e] = True
            pts.append(nxt)
            ne = None
            for kk, ee in adj[nxt]:
                if not used[ee]:
                    ne = (kk, ee)
                    break
            if ne is None:
                break
            nxt, e = ne[0], ne[1]
            if len(pts) > 50000:
                break
        if len(pts) >= 2:
            raw.append(pts)

    chains = []
    for pts in raw:
        xy = [nodes[k] for k in pts]
        seg = [
            math.hypot(xy[i + 1][0] - xy[i][0], xy[i + 1][1] - xy[i][1])
            for i in range(len(xy) - 1)
        ]
        L = float(sum(seg))
        if L < min_len:
            continue
        cum = [0.0]
        for s in seg:
            cum.append(cum[-1] + s)
        chains.append({"xy": xy, "cum": cum, "length": L, "kind": kind})
    chains.sort(key=lambda c: -c["length"])
    return chains


def extract_kerb_chains(idx):
    m8 = idx.tris[idx.mats == 8]
    ys = m8[:, :, 1]
    order = np.argsort(ys, axis=1)
    edges = []
    for i in range(len(m8)):
        t = m8[i]
        a = t[order[i, 2]]
        b = t[order[i, 1]]
        if abs(float(a[1]) - float(b[1])) < 0.09:
            L = math.hypot(float(a[0]) - float(b[0]), float(a[2]) - float(b[2]))
            if L > 0.12:
                edges.append(((float(a[0]), float(a[2]), float(a[1])),
                              (float(b[0]), float(b[2]), float(b[1]))))
    return _chain_from_edges(edges, min_len=4.0, kind="kerb")


def extract_asphalt_boundary_chains(idx, max_edges=45000):
    m0 = idx.tris[idx.mats == 0]
    if len(m0) == 0:
        return []
    seen = set()
    cand = []
    for t in m0:
        for a_i, b_i in ((0, 1), (1, 2), (2, 0)):
            a = t[a_i]
            b = t[b_i]
            ka = (round(float(a[0]), 2), round(float(a[2]), 2))
            kb = (round(float(b[0]), 2), round(float(b[2]), 2))
            if ka == kb:
                continue
            L = math.hypot(ka[0] - kb[0], ka[1] - kb[1])
            if L < 0.18 or L > 12.0:
                continue
            ek = (ka, kb) if ka < kb else (kb, ka)
            if ek in seen:
                continue
            seen.add(ek)
            cand.append((float(a[0]), float(a[2]), float(a[1]),
                         float(b[0]), float(b[2]), float(b[1])))
    if len(cand) > max_edges:
        step = len(cand) // max_edges + 1
        cand = cand[::step]
    edges = []
    for ax, az, ay, bx, bz, by in cand:
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        if not (RZ_BBOX[0] <= mx <= RZ_BBOX[1] and RZ_BBOX[2] <= mz <= RZ_BBOX[3]):
            continue
        dx, dz = bx - ax, bz - az
        nl = math.hypot(dx, dz)
        if nl < 1e-6:
            continue
        nx, nz = -dz / nl, dx / nl
        ms_p = idx.mats_at(mx + nx * 0.22, mz + nz * 0.22)
        ms_m = idx.mats_at(mx - nx * 0.22, mz - nz * 0.22)
        ap = 0 in ms_p
        am = 0 in ms_m
        if ap and not am and any(m in VERGE_MATS for m in ms_m):
            edges.append(((ax, az, ay), (bx, bz, by)))
        elif am and not ap and any(m in VERGE_MATS for m in ms_p):
            edges.append(((ax, az, ay), (bx, bz, by)))
    return _chain_from_edges(edges, min_len=4.0, kind="synth")


def _raw_chain_point(cum, xy, s):
    lo, hi = 0, len(cum) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if cum[mid] <= s:
            lo = mid
        else:
            hi = mid
    t = (s - cum[lo]) / max(1e-9, cum[hi] - cum[lo])
    x0, z0, y0 = xy[lo]
    x1, z1, y1 = xy[hi]
    return (x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, y0 + (y1 - y0) * t)


def chain_point(ch, s):
    cum = ch["cum"]
    xy = ch["xy"]
    x, z, y = _raw_chain_point(cum, xy, s)
    s0 = max(0.0, s - 1.2)
    s1 = min(cum[-1], s + 1.2)
    p0 = _raw_chain_point(cum, xy, s0)
    p1 = _raw_chain_point(cum, xy, s1)
    tx, tz = p1[0] - p0[0], p1[1] - p0[1]
    tn = math.hypot(tx, tz) or 1.0
    return x, z, y, tx / tn, tz / tn


# ==============================================================================
# Planner
# ==============================================================================

class CrosswalkPlanner:
    def __init__(self, idx=None, log=True):
        t0 = time.time()
        self.idx = idx if idx is not None else fx.ExactFSBIndex()
        self.fq = FastFSB(self.idx)
        self.log = log
        self.chains = extract_kerb_chains(self.idx)
        self.synth_chains = extract_asphalt_boundary_chains(self.idx)
        self.all_chains = self.chains + self.synth_chains
        self.items = []
        self._station_cache = {}
        self._mark20 = self.idx.marks20_c[:, [0, 2]] if len(self.idx.marks20_c) else np.zeros((0, 2))
        self._mark_grid = defaultdict(list)
        for i, p in enumerate(self._mark20):
            self._mark_grid[(int(math.floor(p[0] / 2.5)), int(math.floor(p[1] / 2.5)))].append(i)
        self._build_chain_grid()
        if log:
            print(f"[planner] ready in {time.time() - t0:.1f}s kerb={len(self.chains)} synth={len(self.synth_chains)}")

    def _build_chain_grid(self, cell=4.0):
        self._cgrid = defaultdict(list)
        self._csize = cell
        self._cch = []
        self._cs = []
        self._cxz = []
        for ci, ch in enumerate(self.all_chains):
            L = ch["length"]
            n = max(2, int(L / 1.0) + 1)
            for k in range(n):
                s = min(L - 0.01, k * (L - 0.005) / max(1, n - 1))
                x, z, _, _, _ = chain_point(ch, s)
                pid = len(self._cch)
                self._cch.append(ci)
                self._cs.append(s)
                self._cxz.append((x, z))
                cx = int(math.floor(x / cell))
                cz = int(math.floor(z / cell))
                self._cgrid[(cx, cz)].append(pid)
        self._cxz = np.array(self._cxz, dtype=np.float64)
        self._cch = np.array(self._cch, dtype=np.int32)
        self._cs = np.array(self._cs, dtype=np.float64)

    # ---- simple helpers -----------------------------------------------------

    def _in_rz(self, wx, wz, margin=0.0):
        x0, x1, z0, z1 = RZ_BBOX
        return x0 + margin <= wx <= x1 - margin and z0 + margin <= wz <= z1 - margin

    def _ok_pos(self, wx, wz, pad_tha=3.5, rz_margin=0.5):
        return self._in_rz(wx, wz, rz_margin) and not fx.in_tha57(wx, wz, pad=pad_tha)

    def _mark_near(self, wx, wz, r):
        c = 2.5
        cx = int(math.floor(wx / c))
        cz = int(math.floor(wz / c))
        best = 1e9
        ri = int(math.ceil(r / c)) + 1
        for dx in range(-ri, ri + 1):
            for dz in range(-ri, ri + 1):
                for i in self._mark_grid.get((cx + dx, cz + dz), ()):
                    p = self._mark20[i]
                    d = math.hypot(p[0] - wx, p[1] - wz)
                    if d < best:
                        best = d
        return best

    def _mark_count(self, wx, wz, r):
        c = 2.5
        cx, cz = int(math.floor(wx / c)), int(math.floor(wz / c))
        ri = int(math.ceil(r / c)) + 1
        cnt = 0
        r2 = r * r
        for dx in range(-ri, ri + 1):
            for dz in range(-ri, ri + 1):
                for i in self._mark_grid.get((cx + dx, cz + dz), ()):
                    p = self._mark20[i]
                    dxp, dzp = p[0] - wx, p[1] - wz
                    if dxp * dxp + dzp * dzp <= r2:
                        cnt += 1
        return cnt

    def _min_dist(self, wx, wz, kinds):
        best = 1e9
        for it in self.items:
            if it["type"] in kinds:
                d = math.hypot(it["x"] - wx, it["z"] - wz)
                if d < best:
                    best = d
        return best

    # ---- footprint validation ----------------------------------------------

    def _rect_ok(self, cx, cz, tx, tz, hal, hw, pad=0.032, side_reach=0.62):
        """
        Footprint centered (cx,cz), tangent (tx,tz), half-length hal along tangent,
        half-width hw across. Returns (ok_asph, mats_ok, gmax, gmin, asph_sides).
        """
        q = self.fq.q
        ap = self.fq.asph_pad
        gmax = -1e9
        gmin = 1e9
        mats_ok = True
        for su, sv in ((-1.0, -1.0), (-1.0, 1.0), (0.0, 0.0), (1.0, -1.0), (1.0, 1.0)):
            if True:
                qx = cx + tx * su * hal - tz * sv * hw
                qz = cz + tz * su * hal + tx * sv * hw
                if ap(qx, qz, pad):
                    return False, False, 0.0, 0.0, (False, False)
                mats, has_a, gy = q(qx, qz)
                if (not mats) or (0 in mats) or (10 in mats) or not any(m in NON_ROAD_MATS for m in mats):
                    mats_ok = False
                if gy > gmax:
                    gmax = gy
                if gy < gmin:
                    gmin = gy
        # road side probes
        asph_p = False
        asph_m = False
        probes = (hw + 0.14, hw + 0.30, hw + side_reach) if side_reach > 0.7 else (hw + 0.14, hw + 0.30, hw + 0.62)
        for d in probes:
            if q(cx - tz * d, cz + tx * d)[1]:
                asph_p = True
            if q(cx + tz * d, cz - tx * d)[1]:
                asph_m = True
        return True, mats_ok, gmax, gmin, (asph_p, asph_m)

    def _station(self, ch, s):
        key = (id(ch), round(s, 2))
        if key in self._station_cache:
            return self._station_cache[key]
        res = None
        x, z, y, tx, tz = chain_point(ch, s)
        if self._in_rz(x, z) and not fx.in_tha57(x, z, pad=4.2):
            q = self.fq.q
            hits = self.idx.hits_at(x, z, eps=1e-4)
            if ch["kind"] == "kerb":
                ky = float(y)
                m8y = [hy for m, hy, _ in hits if m == 8]
                if m8y:
                    my = max(m8y)
                    if abs(my - ky) < 0.35:
                        ky = max(ky, float(my))
            else:
                non_a = [hy for m, hy, _ in hits if m in VERGE_MATS]
                if not non_a:
                    self._station_cache[key] = None
                    return None
                ky = max(float(max(non_a)), float(y))
            nx0, nz0 = -tz, tx
            best_n = None
            for sgn in (1.0, -1.0):
                nx, nz = sgn * nx0, sgn * nz0
                a_near = 0
                ok_mats = 0
                for d in (0.05, 0.16, 0.30, 0.46):
                    mats, has_a, gy = q(x + nx * d, z + nz * d)
                    if has_a:
                        a_near += 1
                    if any(m in NON_ROAD_MATS for m in mats):
                        ok_mats += 1
                opp = 0
                for d in (0.06, 0.20, 0.36):
                    if q(x - nx * d, z - nz * d)[1]:
                        opp += 1
                score = opp - 2.0 * a_near + 0.8 * ok_mats
                if best_n is None or score > best_n[0]:
                    best_n = (score, nx, nz, a_near, opp, ok_mats)
            score, nx, nz, a_near, opp, ok_mats = best_n
            if ok_mats >= 2 and a_near == 0 and (ch["kind"] == "synth" or opp >= 1):
                res = {"x": x, "z": z, "ky": ky, "tx": tx, "tz": tz,
                       "nx": nx, "nz": nz, "kind": ch["kind"]}
        self._station_cache[key] = res
        return res

    # ---- add items ----------------------------------------------------------

    def _add_item(self, kind, px, pz, tx, tz, nx, nz, ky, gmax, gmin, label,
                  d_in=0.0, width=0.0, along=0.0, chain_kind="station"):
        self.items.append({
            "type": kind,
            "x": round(px, 3), "z": round(pz, 3),
            "ky": round(ky, 3),
            "y_top": round(ky + 0.025, 3),
            "y_base": round(ky + 0.025, 3),
            "gmax": round(gmax, 3), "gmin": round(gmin, 3),
            "tx": round(tx, 5), "tz": round(tz, 5),
            "nx": round(nx, 5), "nz": round(nz, 5),
            "yaw_rad": round(math.atan2(tz, tx), 5),
            "label": label,
            "d_in": d_in, "width": width, "along": along,
            "chain_kind": chain_kind,
        })
        return self.items[-1]

    def _try_tactile(self, ch, s, label):
        st = self._station(ch, s)
        if st is None:
            return None
        cx, cz, ky, tx, tz = st["x"], st["z"], st["ky"], st["tx"], st["tz"]
        nx, nz = st["nx"], st["nz"]
        # full 0.66 x 0.66 pad first, then narrow 0.66 x 0.34
        for kind, width in (("tactile_full", 0.66), ("tactile_blister", 0.34)):
            hal = 0.33
            hw = width * 0.5
            ctr_d = 0.055 + hw
            px = cx + nx * ctr_d
            pz = cz + nz * ctr_d
            if not self._ok_pos(px, pz):
                continue
            if self._min_dist(px, pz, ("tactile_full", "tactile_blister", "tactile_ribbed")) < 1.25:
                continue
            if self._min_dist(px, pz, ("gully",)) < 1.3:
                continue
            ok, mats_ok, gmax, gmin, _ = self._rect_ok(px, pz, tx, tz, hal, hw, pad=0.034)
            if not ok or not mats_ok:
                continue
            if gmax - gmin > 0.16 or abs(gmax - ky) > 0.22:
                continue
            ky_eff = max(ky, gmax)
            item = self._add_item(kind, px, pz, tx, tz, nx, nz, ky_eff, gmax, gmin,
                                  label, d_in=0.055, width=width, along=2.0 * hal)
            # optional ribbed guidance slab just outward
            if kind == "tactile_full":
                self._try_ribbed(px + nx * (hw + 0.03 + 0.167), pz + nz * (hw + 0.03 + 0.167),
                                 tx, tz, nx, nz, ky_eff, label + "_rib")
            return item
        return None

    def _try_ribbed(self, px, pz, tx, tz, nx, nz, ky_eff, label):
        if not self._ok_pos(px, pz):
            return None
        if self._min_dist(px, pz, ("tactile_full", "tactile_blister", "tactile_ribbed")) < 0.50:
            return None
        if self._min_dist(px, pz, ("gully",)) < 1.1:
            return None
        ok, mats_ok, gmax, gmin, _ = self._rect_ok(px, pz, tx, tz, 0.33, 0.167, pad=0.034)
        if not ok or not mats_ok:
            return None
        if gmax - gmin > 0.16 or abs(gmax - ky_eff) > 0.12:
            return None
        return self._add_item("tactile_ribbed", px, pz, tx, tz, nx, nz, max(ky_eff, gmax), gmax, gmin,
                              label, d_in=0.0, width=0.334, along=0.66)

    def _try_gully(self, ch, s, label):
        st = self._station(ch, s)
        if st is None:
            return None
        cx, cz, ky, tx, tz = st["x"], st["z"], st["ky"], st["tx"], st["tz"]
        nx, nz = st["nx"], st["nz"]
        hal, hw = 0.25, 0.15
        for d_in in (0.034, 0.045, 0.060, 0.080, 0.105):
            ctr_d = d_in + hw
            px = cx + nx * ctr_d
            pz = cz + nz * ctr_d
            if not self._ok_pos(px, pz):
                continue
            if self._min_dist(px, pz, ("tactile_full", "tactile_blister", "tactile_ribbed")) < 0.85:
                continue
            if self._min_dist(px, pz, ("gully",)) < 5.2:
                continue
            if self._min_dist(px, pz, ("bollard",)) < 1.15:
                continue
            ok, mats_ok, gmax, gmin, _ = self._rect_ok(px, pz, tx, tz, hal, hw, pad=0.030)
            if not ok or not mats_ok:
                continue
            if gmax - gmin > 0.20 or abs(gmax - ky) > 0.18:
                continue
            ky_eff = max(ky, gmax)
            return self._add_item("gully", px, pz, tx, tz, nx, nz, ky_eff, gmax, gmin,
                                  label, d_in=d_in, width=0.30, along=0.50)
        return None

    def _try_bollard(self, ch, s, label):
        st = self._station(ch, s)
        if st is None:
            return None
        cx, cz, ky, tx, tz = st["x"], st["z"], st["ky"], st["tx"], st["tz"]
        nx, nz = st["nx"], st["nz"]
        rad = 0.125
        for d_ctr in (0.32, 0.42, 0.54, 0.68, 0.84):
            px = cx + nx * d_ctr
            pz = cz + nz * d_ctr
            if not self._ok_pos(px, pz):
                continue
            if self._min_dist(px, pz, ("tactile_full", "tactile_blister", "tactile_ribbed")) < 0.80:
                continue
            if self._min_dist(px, pz, ("gully",)) < 1.0:
                continue
            if self._min_dist(px, pz, ("bollard",)) < 1.7:
                continue
            ok = True
            gmax = -1e9
            gmin = 1e9
            q = self.fq.q
            for k in range(8):
                ang = 2.0 * math.pi * k / 8.0
                qx = px + rad * math.cos(ang)
                qz = pz + rad * math.sin(ang)
                if self.fq.asph_pad(qx, qz, 0.040):
                    ok = False
                    break
                mats, has_a, gy = q(qx, qz)
                if (not mats) or has_a or (10 in mats) or not any(m in NON_ROAD_MATS for m in mats):
                    ok = False
                    break
                gmax = max(gmax, gy)
                gmin = min(gmin, gy)
            if not ok:
                continue
            mats, has_a, gy = q(px, pz)
            if has_a or (10 in mats) or not any(m in NON_ROAD_MATS for m in mats):
                continue
            gmax = max(gmax, gy)
            gmin = min(gmin, gy)
            if gmax - gmin > 0.18 or abs(gmax - ky) > 0.26:
                continue
            return self._add_item("bollard", px, pz, tx, tz, nx, nz, max(ky, gmax), gmax, gmin,
                                  label, d_in=0.0, width=0.22, along=0.22,
                                  chain_kind=st["kind"])
        return None

    # ---- station search -----------------------------------------------------

    def _stations_near(self, wx, wz, max_r=14.0):
        cell = self._csize
        cx0 = int(math.floor((wx - max_r - 4.0) / cell))
        cx1 = int(math.floor((wx + max_r + 4.0) / cell))
        cz0 = int(math.floor((wz - max_r - 4.0) / cell))
        cz1 = int(math.floor((wz + max_r + 4.0) / cell))
        pids = []
        for cx in range(cx0, cx1 + 1):
            for cz in range(cz0, cz1 + 1):
                pids.extend(self._cgrid.get((cx, cz), ()))
        if not pids:
            return []
        pids = np.unique(np.array(pids, dtype=np.int32))
        pts = self._cxz[pids]
        dx = pts[:, 0] - wx
        dz = pts[:, 1] - wz
        m = (dx * dx + dz * dz) <= (max_r + 2.0) ** 2
        pids = pids[m]
        cand = []
        seen = set()
        for pid in pids:
            ci = int(self._cch[pid])
            s0 = float(self._cs[pid])
            ch = self.all_chains[ci]
            best = None
            for ds in (-1.5, -0.75, 0.0, 0.75, 1.5):
                s2 = max(0.02, min(ch["length"] - 0.02, s0 + ds))
                x, z, _, _, _ = chain_point(ch, s2)
                d = math.hypot(x - wx, z - wz)
                if best is None or d < best[0]:
                    best = (d, s2)
            d, s2 = best
            if d > max_r:
                continue
            key = (ci, round(s2, 1))
            if key in seen:
                continue
            seen.add(key)
            cand.append((ch, s2, d))
        cand.sort(key=lambda t: t[2])
        return cand

    # ---- generic grid searches ---------------------------------------------

    def _generic_tactile(self, wx, wz, label, max_r=12.0, want=1):
        made = 0
        for r in np.arange(1.2, max_r + 0.01, 1.6):
            n_ang = max(8, int(round(2.0 * math.pi * r / 1.6)))
            for k in range(n_ang):
                ang = 2.0 * math.pi * k / n_ang
                px = wx + r * math.cos(ang)
                pz = wz + r * math.sin(ang)
                if not self._ok_pos(px, pz, pad_tha=3.5, rz_margin=0.6):
                    continue
                if self._min_dist(px, pz, ("tactile_full", "tactile_blister", "tactile_ribbed")) < 1.15:
                    continue
                if self._min_dist(px, pz, ("gully",)) < 1.2:
                    continue
                mats0, has_a0, _ = self.fq.q(px, pz)
                if (not mats0) or has_a0 or (10 in mats0) or not any(m in NON_ROAD_MATS for m in mats0):
                    continue
                near_road = False
                for j in range(8):
                    a3 = 2.0 * math.pi * j / 8.0
                    for dd in (0.8, 1.8, 3.2):
                        if self.fq.q(px + dd * math.cos(a3), pz + dd * math.sin(a3))[1]:
                            near_road = True
                            break
                    if near_road:
                        break
                if not near_road:
                    continue
                for oi in range(2):
                    oa = math.pi * oi / 2.0
                    tx, tz = math.cos(oa), math.sin(oa)
                    nx, nz = -tz, tx
                    for kind, hal, hw in (("tactile_full", 0.33, 0.33), ("tactile_blister", 0.33, 0.17)):
                        ok, mats_ok, gmax, gmin, (asp, asm) = self._rect_ok(px, pz, tx, tz, hal, hw, pad=0.038, side_reach=3.2)
                        if not ok or not mats_ok:
                            continue
                        if gmax - gmin > 0.16:
                            continue
                        if asp == asm:
                            continue
                        if asp and not asm:
                            out_x, out_z = -nx, -nz
                        else:
                            out_x, out_z = nx, nz
                        ky = gmax
                        item = self._add_item(kind, px, pz, tx, tz, out_x, out_z, ky, gmax, gmin,
                                              label, d_in=0.0, width=2.0 * hw, along=2.0 * hal,
                                              chain_kind="generic")
                        made += 1
                        break
                    if made >= want:
                        return made
                if made >= want:
                    return made
            if made >= want:
                return made
        return made

    def _generic_gully(self, wx, wz, label, max_r=11.0):
        for r in np.arange(1.0, max_r + 0.01, 1.3):
            n_ang = max(8, int(round(2.0 * math.pi * r / 1.3)))
            for k in range(n_ang):
                ang = 2.0 * math.pi * k / n_ang
                px = wx + r * math.cos(ang)
                pz = wz + r * math.sin(ang)
                if not self._ok_pos(px, pz, pad_tha=3.5, rz_margin=0.6):
                    continue
                if self._min_dist(px, pz, ("tactile_full", "tactile_blister", "tactile_ribbed")) < 0.75:
                    continue
                if self._min_dist(px, pz, ("gully",)) < 5.0:
                    continue
                if self._min_dist(px, pz, ("bollard",)) < 1.1:
                    continue
                mats0, has_a0, _ = self.fq.q(px, pz)
                if (not mats0) or has_a0 or (10 in mats0) or not any(m in NON_ROAD_MATS for m in mats0):
                    continue
                # must be close to asphalt (within 0.9 m)
                near_road = False
                for j in range(8):
                    a3 = 2.0 * math.pi * j / 8.0
                    for dd in (0.35, 0.55, 0.78):
                        if self.fq.q(px + dd * math.cos(a3), pz + dd * math.sin(a3))[1]:
                            near_road = True
                            break
                    if near_road:
                        break
                if not near_road:
                    continue
                for oi in range(2):
                    oa = math.pi * oi / 2.0
                    tx, tz = math.cos(oa), math.sin(oa)
                    nx, nz = -tz, tx
                    ok, mats_ok, gmax, gmin, (asp, asm) = self._rect_ok(px, pz, tx, tz, 0.25, 0.15, pad=0.030)
                    if not ok or not mats_ok:
                        continue
                    if gmax - gmin > 0.16:
                        continue
                    if asp == asm:
                        continue
                    if asp and not asm:
                        out_x, out_z = -nx, -nz
                    else:
                        out_x, out_z = nx, nz
                    return self._add_item("gully", px, pz, tx, tz, out_x, out_z, gmax, gmax, gmin,
                                          label, d_in=0.0, width=0.30, along=0.50,
                                          chain_kind="generic")
        return None

    def _generic_bollard(self, wx, wz, label, max_r=10.0):
        for r in np.arange(1.0, max_r + 0.01, 1.4):
            n_ang = max(8, int(round(2.0 * math.pi * r / 1.4)))
            for k in range(n_ang):
                ang = 2.0 * math.pi * k / n_ang
                px = wx + r * math.cos(ang)
                pz = wz + r * math.sin(ang)
                if not self._ok_pos(px, pz, pad_tha=3.5, rz_margin=0.6):
                    continue
                if self._min_dist(px, pz, ("tactile_full", "tactile_blister", "tactile_ribbed")) < 0.80:
                    continue
                if self._min_dist(px, pz, ("gully",)) < 1.0:
                    continue
                if self._min_dist(px, pz, ("bollard",)) < 1.7:
                    continue
                mats0, has_a0, _ = self.fq.q(px, pz)
                if (not mats0) or has_a0 or (10 in mats0) or not any(m in NON_ROAD_MATS for m in mats0):
                    continue
                ok = True
                gmax = -1e9
                gmin = 1e9
                for j in range(8):
                    a2 = 2.0 * math.pi * j / 8.0
                    qx = px + 0.13 * math.cos(a2)
                    qz = pz + 0.13 * math.sin(a2)
                    if self.fq.asph_pad(qx, qz, 0.040):
                        ok = False
                        break
                    mats, has_a, gy = self.fq.q(qx, qz)
                    if (not mats) or has_a or (10 in mats) or not any(m in NON_ROAD_MATS for m in mats):
                        ok = False
                        break
                    gmax = max(gmax, gy)
                    gmin = min(gmin, gy)
                if not ok or gmax - gmin > 0.16:
                    continue
                mats, has_a, gy = self.fq.q(px, pz)
                gmax = max(gmax, gy)
                gmin = min(gmin, gy)
                has_road = False
                for j in range(10):
                    a2 = 2.0 * math.pi * j / 10.0
                    for d in (0.42, 0.75, 1.15):
                        if self.fq.q(px + d * math.cos(a2), pz + d * math.sin(a2))[1]:
                            has_road = True
                            break
                    if has_road:
                        break
                if not has_road:
                    continue
                return self._add_item("bollard", px, pz, 1.0, 0.0, 0.0, 1.0, gmax, gmax, gmin,
                                      label, d_in=0.0, width=0.22, along=0.22,
                                      chain_kind="generic")
        return None

    # ---- main plan ----------------------------------------------------------

    def plan(self):
        t0 = time.time()
        mz = json.load(open(MICROZONES_JSON, "r", encoding="utf-8"))["microzones"]
        junctions = []
        for m in mz:
            for j in m.get("junctions", []):
                if fx.in_tha57(j["wx"], j["wz"], pad=4.0):
                    continue
                junctions.append({
                    "mz": m["id"], "nid": j["nid"], "deg": j.get("deg", 3),
                    "x": float(j["wx"]), "z": float(j["wz"]),
                    "mark_cnt": 0,
                })
        for j in junctions:
            j["mark_cnt"] = self._mark_count(j["x"], j["z"], 25.0)
        j_sorted = sorted(junctions, key=lambda j: -j["mark_cnt"])

        z350 = [
            s for s in self.idx.header_signs
            if "350" in s["codes"] and not fx.in_tha57(s["wx"], s["wz"], pad=4.0)
        ]
        if self.log:
            print(f"[planner] junctions={len(junctions)} z350={len(z350)} t={time.time() - t0:.1f}s")

        # =====================================================================
        # A) TACTILE PADS
        # =====================================================================
        # A1: Z350 crossing sign clusters
        clusters = []
        for s in z350:
            placed = False
            for c in clusters:
                if math.hypot(c["x"] - s["wx"], c["z"] - s["wz"]) < 18.0:
                    c["pts"].append((s["wx"], s["wz"]))
                    c["x"] = sum(p[0] for p in c["pts"]) / len(c["pts"])
                    c["z"] = sum(p[1] for p in c["pts"]) / len(c["pts"])
                    placed = True
                    break
            if not placed:
                clusters.append({"x": s["wx"], "z": s["wz"], "pts": [(s["wx"], s["wz"])]})
        for ci, cl in enumerate(clusters):
            made = 0
            used = []
            for ch, s, d in self._stations_near(cl["x"], cl["z"], max_r=14.0):
                st = self._station(ch, s)
                if st is None:
                    continue
                if any((st["nx"] * u[0] + st["nz"] * u[1]) > 0.45 and
                       math.hypot(st["x"] - u[2], st["z"] - u[3]) < 4.5 for u in used):
                    continue
                if made > 0 and any(math.hypot(st["x"] - u[2], st["z"] - u[3]) < 5.5 for u in used):
                    continue
                it = self._try_tactile(ch, s, f"Z350_{ci}")
                if it is not None:
                    used.append((st["nx"], st["nz"], st["x"], st["z"]))
                    made += 1
                    if made >= 2:
                        break
            if made < 2:
                made += self._generic_tactile(cl["x"], cl["z"], f"Z350_GEN_{ci}", max_r=13.0, want=2 - made)

        # A2: named Baunatal crossing sites
        for name, wx, wz in NAMED_SITES:
            made = 0
            used = []
            for ch, s, d in self._stations_near(wx, wz, max_r=13.0):
                st = self._station(ch, s)
                if st is None:
                    continue
                if any((st["nx"] * u[0] + st["nz"] * u[1]) > 0.45 and
                       math.hypot(st["x"] - u[2], st["z"] - u[3]) < 4.5 for u in used):
                    continue
                if made > 0 and any(math.hypot(st["x"] - u[2], st["z"] - u[3]) < 5.0 for u in used):
                    continue
                it = self._try_tactile(ch, s, f"NAMED_{name}")
                if it is not None:
                    used.append((st["nx"], st["nz"], st["x"], st["z"]))
                    made += 1
                    if made >= 2:
                        break
            if made < 2:
                made += self._generic_tactile(wx, wz, f"NAMED_GEN_{name}", max_r=13.0, want=2 - made)
            if self.log:
                print(f"  [tactile] {name}: +{made} t={time.time() - t0:.1f}s")
        if self.log:
            n_t = sum(1 for it in self.items if it["type"].startswith("tactile"))
            print(f"[planner] tactile after named: {n_t} t={time.time() - t0:.1f}s")

        # A3: marked junctions (top 45 by white paint count)
        for j in j_sorted:
            if j["mark_cnt"] < 45:
                continue
            scored = []
            for ch, s, d in self._stations_near(j["x"], j["z"], max_r=20.0):
                x, z, _, _, _ = chain_point(ch, s)
                md = self._mark_near(x, z, 6.0)
                if md <= 5.5:
                    scored.append((md, d, ch, s))
            scored.sort(key=lambda t: (t[0], t[1]))
            made = 0
            used = []
            tried = set()
            for md, d, ch, s in scored:
                kk = (id(ch), round(s, 1))
                if kk in tried:
                    continue
                tried.add(kk)
                st = self._station(ch, s)
                if st is None:
                    continue
                if any(math.hypot(st["x"] - u[2], st["z"] - u[3]) < 4.5 and (st["nx"] * u[0] + st["nz"] * u[1]) > 0.4 for u in used):
                    continue
                if made > 0 and any(math.hypot(st["x"] - u[2], st["z"] - u[3]) < 4.0 for u in used):
                    continue
                it = self._try_tactile(ch, s, f"JUNC_{j['mz']}_{j['nid']}")
                if it is not None:
                    used.append((st["nx"], st["nz"], st["x"], st["z"]))
                    made += 1
                    if made >= 2:
                        break
            if made == 0 and j["mark_cnt"] >= 70:
                self._generic_tactile(j["x"], j["z"], f"JUNC_GEN_{j['mz']}_{j['nid']}", max_r=14.0, want=1)

        n_tac = sum(1 for it in self.items if it["type"].startswith("tactile"))
        if self.log:
            print(f"[planner] tactile total: {n_tac} t={time.time() - t0:.1f}s")

        # =====================================================================
        # B) CAST-IRON GULLIES every ~28-35 m along main arterial kerblines
        # =====================================================================
        main_chains = []
        for ch in self.all_chains:
            if ch["length"] < 34.0:
                continue
            xy = ch["xy"]
            in_tha = sum(1 for p in xy if fx.in_tha57(p[0], p[1], pad=3.0))
            if in_tha > 0.5 * len(xy):
                continue
            in_rz = sum(1 for p in xy if self._in_rz(p[0], p[1], -5.0))
            if in_rz < 0.6 * len(xy):
                continue
            mid = xy[len(xy) // 2]
            jcnt = 0
            for j in junctions:
                if math.hypot(j["x"] - mid[0], j["z"] - mid[1]) < 75.0:
                    jcnt += 1
            main_chains.append((min(jcnt, 3), ch["length"], ch))
        main_chains.sort(key=lambda t: (-t[0], -t[1]))
        if self.log:
            print(f"[planner] main gully chains: {len(main_chains)} t={time.time() - t0:.1f}s")

        TARGET_GULLIES = 195
        n_g = 0
        for ci_ch, (jcnt, L, ch) in enumerate(main_chains):
            if n_g >= TARGET_GULLIES:
                break
            start = 8.0 + ((ci_ch * 7.3) % 5.0)
            s = start
            last_ok = -1e9
            while s < L - 2.0 and n_g < TARGET_GULLIES:
                if s - last_ok >= 27.5:
                    sj0 = max(1.0, min(L - 1.0, s + (((ci_ch * 13.7 + int(s)) % 4.0) - 2.0) * 0.5))
                    ok_here = False
                    for doff in (0.0, -1.0, 1.0, -2.0, 2.0, -3.0, 3.0):
                        sj = max(1.0, min(L - 1.0, sj0 + doff))
                        if self._try_gully(ch, sj, f"CHAIN_{ci_ch}") is not None:
                            ok_here = True
                            break
                    if ok_here:
                        n_g += 1
                        last_ok = s
                s += 2.0
        if self.log:
            print(f"[planner] gullies after chains: {n_g} t={time.time() - t0:.1f}s")

        # B2: major showcase junctions
        for j in j_sorted[:30]:
            if any(it["type"] == "gully" and math.hypot(it["x"] - j["x"], it["z"] - j["z"]) < 6.5 for it in self.items):
                continue
            made = False
            for ch, s, d in self._stations_near(j["x"], j["z"], max_r=14.0)[:110]:
                if self._try_gully(ch, s, f"JUNC_GULLY_{j['mz']}_{j['nid']}") is not None:
                    made = True
                    break
            if not made:
                self._generic_gully(j["x"], j["z"], f"JUNC_GULLY_GEN_{j['mz']}_{j['nid']}", max_r=11.0)

        # B3: named sites (guarantee gully within ~7 m)
        for name, wx, wz in NAMED_SITES:
            if any(it["type"] == "gully" and math.hypot(it["x"] - wx, it["z"] - wz) < 7.0 for it in self.items):
                continue
            made = False
            for ch, s, d in self._stations_near(wx, wz, max_r=15.0)[:120]:
                if self._try_gully(ch, s, f"NAMED_GULLY_{name}") is not None:
                    made = True
                    break
            if not made:
                self._generic_gully(wx, wz, f"NAMED_GULLY_GEN_{name}", max_r=12.0)
            if self.log:
                near = any(it["type"] == "gully" and math.hypot(it["x"] - wx, it["z"] - wz) < 7.5 for it in self.items)
                print(f"  [gully] {name}: near={near} t={time.time() - t0:.1f}s")

        if self.log:
            print(f"[planner] gullies total: {sum(1 for it in self.items if it['type'] == 'gully')} t={time.time() - t0:.1f}s")

        # =====================================================================
        # C) GRANITE BOLLARDS where major cycleways/paths meet junctions
        # =====================================================================
        sel = np.isin(self.idx.mats, [12, 13])
        path_pts = self.idx.tris[sel].reshape(-1, 3)[:, [0, 2]] if np.any(sel) else np.zeros((0, 2))
        j_cycl = []
        if len(path_pts):
            for j in junctions:
                d = float(np.hypot(path_pts[:, 0] - j["x"], path_pts[:, 1] - j["z"]).min())
                if d < 26.0:
                    j_cycl.append((d, j))
        j_cycl.sort(key=lambda t: (t[0], -t[1]["mark_cnt"]))
        if self.log:
            print(f"[planner] junctions near cycle/path: {len(j_cycl)} t={time.time() - t0:.1f}s")

        for d_path, j in j_cycl:
            made = 0
            for ch, s, d in self._stations_near(j["x"], j["z"], max_r=14.0)[:70]:
                st = self._station(ch, s)
                if st is None or d > 14.0:
                    continue
                if self._try_bollard(ch, s, f"CYCLE_{j['mz']}_{j['nid']}") is not None:
                    made += 1
                    if made >= 2:
                        break

        # C2: named sites
        for name, wx, wz in NAMED_SITES:
            if any(it["type"] == "bollard" and math.hypot(it["x"] - wx, it["z"] - wz) < 7.5 for it in self.items):
                continue
            made = False
            for ch, s, d in self._stations_near(wx, wz, max_r=15.0)[:120]:
                if self._try_bollard(ch, s, f"NAMED_BOLLARD_{name}") is not None:
                    made = True
                    break
            if not made:
                self._generic_bollard(wx, wz, f"NAMED_BOLLARD_GEN_{name}", max_r=10.0)
            if self.log:
                near = any(it["type"] == "bollard" and math.hypot(it["x"] - wx, it["z"] - wz) < 7.5 for it in self.items)
                print(f"  [bollard] {name}: near={near} t={time.time() - t0:.1f}s")

        # C3: top marked junctions
        for j in j_sorted[:24]:
            if any(it["type"] == "bollard" and math.hypot(it["x"] - j["x"], it["z"] - j["z"]) < 8.0 for it in self.items):
                continue
            made = 0
            for ch, s, d in self._stations_near(j["x"], j["z"], max_r=13.0)[:90]:
                if self._try_bollard(ch, s, f"JUNC_BOLLARD_{j['mz']}_{j['nid']}") is not None:
                    made += 1
                    if made >= 2:
                        break
            if made == 0:
                self._generic_bollard(j["x"], j["z"], f"JUNC_BOLLARD_GEN_{j['mz']}_{j['nid']}", max_r=10.0)

        if self.log:
            counts = defaultdict(int)
            for it in self.items:
                counts[it["type"]] += 1
            print(f"[planner] DONE {time.time() - t0:.1f}s counts={dict(counts)} total={len(self.items)}")
        return self.items


def build_plan():
    planner = CrosswalkPlanner()
    return planner.plan()


if __name__ == "__main__":
    t0 = time.time()
    items = build_plan()
    with open(os.path.join(BASE_DIR, "crosswalks_plan.json"), "w", encoding="utf-8") as f:
        json.dump({"items": items}, f, indent=1)
    counts = defaultdict(int)
    for it in items:
        counts[it["type"]] += 1
    print("COUNTS:", dict(counts), "TOTAL:", len(items), "elapsed", round(time.time() - t0, 1))
    for name, wx, wz in NAMED_SITES:
        near = [it for it in items if math.hypot(it["x"] - wx, it["z"] - wz) < 7.5]
        tc = defaultdict(int)
        for it in near:
            tc[it["type"]] += 1
        print(f"SITE {name} ({wx:.1f},{wz:.1f}): {dict(tc)} total={len(near)}")
        for it in near:
            print(f"   {it['type']:16s} x={it['x']:8.2f} z={it['z']:8.2f} ky={it['ky']:.2f} gmax={it['gmax']:.2f} gmin={it['gmin']:.2f} label={it['label']}")
