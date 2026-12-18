#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
plan_road_markings_v2.py -- Placement & exact-FSB-conforming geometry planner for
bz_redzone_road_markings_v2 (Baunatal Red-Zone Road Surface Markings, Manholes & Gullies).

Generates all road-surface micro-details strictly flush on exact FSB GM_ASPHALT
triangles (+0.018 m thermoplastic paint / arrows / stop lines / tar seams,
+0.008 m flush cast-iron Kanaldeckel & Regeneinlauf gullies), following exact
road slope normals so ZERO Z-fighting and ZERO floating corners occur.

Strictly outside sacred THA 5-7 bbox (wx in [720..880], wz in [130..240]).
Strictly ASCII / English (zero Cyrillic).

Outputs:
  road_markings_v2_plan.json   (all planned items + triangle-level exact world geometry)
"""

import gzip
import json
import math
import os
import sys
import time
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSS_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
for _p in (CROSS_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fsb_exact as fx
import redzone_common as rc

TILES12 = [
    (399, 398), (399, 399), (399, 400),
    (400, 398), (400, 399), (400, 400),
    (401, 398), (401, 399), (401, 400),
    (402, 398), (402, 399), (402, 400),
]

THA57_BBOX = (720.0, 880.0, 130.0, 240.0)  # sacred THA 5-7 exclusion
ANCHOR_X, ANCHOR_Z = 962.96, -651.03

PAINT_OFFSET = 0.028   # crisp white thermoplastic markings (+28 mm above asphalt)
TAR_OFFSET   = 0.022   # subtle tar seam repair strip (+22 mm)
CAST_OFFSET  = 0.012   # flush cast-iron manhole / gully top surface (+12 mm <= +15 mm)


def in_tha57(wx, wz, pad=0.15):
    return (
        THA57_BBOX[0] - pad <= wx <= THA57_BBOX[1] + pad
        and THA57_BBOX[2] - pad <= wz <= THA57_BBOX[3] + pad
    )


class AsphaltSurface:
    """Fast exact barycentric elevation & normal sampler over GM_ASPHALT (mat==0)."""
    def __init__(self):
        cache = np.load(os.path.join(BASE_DIR, "fsb12_cache.npz"))
        self.asph = cache["asph_tris"].astype(np.float64)  # (N, 3, 3)
        self.m20 = cache["marks20"].astype(np.float64)
        n = len(self.asph)
        self.xmin = self.asph[:, :, 0].min(axis=1)
        self.xmax = self.asph[:, :, 0].max(axis=1)
        self.zmin = self.asph[:, :, 2].min(axis=1)
        self.zmax = self.asph[:, :, 2].max(axis=1)
        x0, z0 = self.asph[:, 0, 0], self.asph[:, 0, 2]
        x1, z1 = self.asph[:, 1, 0], self.asph[:, 1, 2]
        x2, z2 = self.asph[:, 2, 0], self.asph[:, 2, 2]
        self.den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
        # Spatial grid 6m cells
        self.cell = 6.0
        self.grid = {}
        c0 = np.floor(self.xmin / self.cell).astype(np.int32)
        c1 = np.floor(self.xmax / self.cell).astype(np.int32)
        d0 = np.floor(self.zmin / self.cell).astype(np.int32)
        d1 = np.floor(self.zmax / self.cell).astype(np.int32)
        for tid in range(n):
            for cx in range(int(c0[tid]), int(c1[tid]) + 1):
                for cz in range(int(d0[tid]), int(d1[tid]) + 1):
                    self.grid.setdefault((cx, cz), []).append(tid)
        for k in list(self.grid.keys()):
            self.grid[k] = np.array(self.grid[k], dtype=np.int32)
        # Precompute upward triangle normals per asphalt tri
        v0 = self.asph[:, 0]; v1 = self.asph[:, 1]; v2 = self.asph[:, 2]
        nrm = np.cross(v1 - v0, v2 - v0)
        # In world (X East, Y Up, Z South): up-facing normal has ny > 0.
        # cross((v1-v0),(v2-v0)) in XZ: verify sign using average plane; enforce ny > 0
        flip = nrm[:, 1] < 0
        nrm[flip] *= -1.0
        ln = np.linalg.norm(nrm, axis=1)
        self.tri_norm = nrm / np.maximum(ln[:, None], 1e-12)

        # Cache for marks20 inclusion test
        self._m20_grid = {}
        self.m20_c = self.m20.mean(axis=1)

    def query(self, wx, wz, eps=1e-4):
        """Return (y, normal_xyz) on highest GM_ASPHALT triangle covering (wx,wz), or (None, None)."""
        cx = int(math.floor(wx / self.cell))
        cz = int(math.floor(wz / self.cell))
        cands = []
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                a = self.grid.get((cx + dx, cz + dz))
                if a is not None:
                    cands.append(a)
        if not cands:
            return None, None
        tids = np.concatenate(cands) if len(cands) > 1 else cands[0]
        tx = self.asph[tids]
        x0, y0, z0 = tx[:, 0, 0], tx[:, 0, 1], tx[:, 0, 2]
        x1, y1, z1 = tx[:, 1, 0], tx[:, 1, 1], tx[:, 1, 2]
        x2, y2, z2 = tx[:, 2, 0], tx[:, 2, 1], tx[:, 2, 2]
        den = self.den[tids]
        okd = np.abs(den) > 1e-10
        w0 = np.zeros_like(den)
        w1 = np.zeros_like(den)
        w0[okd] = ((z1[okd] - z2[okd]) * (wx - x2[okd]) + (x2[okd] - x1[okd]) * (wz - z2[okd])) / den[okd]
        w1[okd] = ((z2[okd] - z0[okd]) * (wx - x2[okd]) + (x0[okd] - x2[okd]) * (wz - z2[okd])) / den[okd]
        w2 = 1.0 - w0 - w1
        inside = okd & (w0 >= -eps) & (w1 >= -eps) & (w2 >= -eps)
        idxs = np.where(inside)[0]
        if len(idxs) == 0:
            return None, None
        # Pick highest covering asphalt triangle
        ys = w0[idxs] * y0[idxs] + w1[idxs] * y1[idxs] + w2[idxs] * y2[idxs]
        best_k = int(np.argmax(ys))
        best_y = float(ys[best_k])
        best_tid = int(tids[idxs[best_k]])
        return best_y, self.tri_norm[best_tid]

    def is_asphalt(self, wx, wz):
        y, _ = self.query(wx, wz)
        return y is not None

    def hits_marks20(self, wx, wz, r=0.4):
        cx = int(math.floor(wx / 4.0))
        cz = int(math.floor(wz / 4.0))
        sel = (
            (self.m20_c[:, 0] >= wx - 4.0) & (self.m20_c[:, 0] <= wx + 4.0) &
            (self.m20_c[:, 2] >= wz - 4.0) & (self.m20_c[:, 2] <= wz + 4.0)
        )
        if not np.any(sel):
            return False
        tris = self.m20[sel]
        x0, x1, x2 = tris[:, 0, 0], tris[:, 1, 0], tris[:, 2, 0]
        z0, z1, z2 = tris[:, 0, 2], tris[:, 1, 2], tris[:, 2, 2]
        den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
        ok = np.abs(den) > 1e-10
        w0 = np.zeros_like(den); w1 = np.zeros_like(den)
        w0[ok] = ((z1[ok] - z2[ok]) * (wx - x2[ok]) + (x2[ok] - x1[ok]) * (wz - z2[ok])) / den[ok]
        w1[ok] = ((z2[ok] - z0[ok]) * (wx - x2[ok]) + (x0[ok] - x2[ok]) * (wz - z2[ok])) / den[ok]
        w2 = 1.0 - w0 - w1
        return bool(np.any(ok & (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)))


class Polyline2D:
    def __init__(self, pts):
        # pts: list of (x, y, z)
        self.pts = [(float(p[0]), float(p[2])) for p in pts]
        self.cum = [0.0]
        for i in range(len(self.pts) - 1):
            dx = self.pts[i + 1][0] - self.pts[i][0]
            dz = self.pts[i + 1][1] - self.pts[i][1]
            self.cum.append(self.cum[-1] + math.hypot(dx, dz))
        self.length = self.cum[-1]

    def sample(self, s):
        """Return (x, z, tx, tz) at station s along polyline (a->b)."""
        if self.length < 1e-6:
            return self.pts[0][0], self.pts[0][1], 1.0, 0.0
        s = max(0.0, min(self.length, float(s)))
        # binary search
        lo, hi = 0, len(self.cum) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if self.cum[mid] <= s:
                lo = mid
            else:
                hi = mid
        ax, az = self.pts[lo]
        bx, bz = self.pts[lo + 1]
        seg = self.cum[lo + 1] - self.cum[lo]
        if seg < 1e-9:
            return bx, bz, 1.0, 0.0
        t = (s - self.cum[lo]) / seg
        tx = (bx - ax) / seg
        tz = (bz - az) / seg
        return ax + (bx - ax) * t, az + (bz - az) * t, tx, tz

    def offset_pt(self, s, off):
        """World (x,z) at station s and lateral offset off (positive = LEFT of a->b)."""
        x, z, tx, tz = self.sample(s)
        # left normal = (tz, -tx)
        nx, nz = tz, -tx
        return x + nx * off, z + nz * off, tx, tz


def emit_conforming_tri(surf, p0, p1, p2, offset, subdiv=0.40, max_depth=14):
    """
    Longest-edge bisection in XZ until EVERY edge is <= subdiv (default 0.40 m), then lift
    every vertex to exact max(GM_ASPHALT, GM_ASPHALT_OLD) barycentric elevation + offset.
    Bisecting only the longest edge reaches <= 0.40 m with minimal triangles (no 4-way bloat
    on narrow Z297 arrow stems) while preserving watertight shared vertices.
    Returns (tris_xyz, norms_xyz) or (None, None) if any vertex is off asphalt/THA57.
    """
    out_2d = []

    def recurse(a, b, c, depth):
        lab = math.hypot(a[0] - b[0], a[1] - b[1])
        lbc = math.hypot(b[0] - c[0], b[1] - c[1])
        lca = math.hypot(c[0] - a[0], c[1] - a[1])
        longest = max(lab, lbc, lca)
        if longest > subdiv and depth < max_depth:
            if lab >= lbc and lab >= lca:
                m = (0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]))
                recurse(a, m, c, depth + 1)
                recurse(m, b, c, depth + 1)
            elif lbc >= lab and lbc >= lca:
                m = (0.5 * (b[0] + c[0]), 0.5 * (b[1] + c[1]))
                recurse(b, m, a, depth + 1)
                recurse(m, c, a, depth + 1)
            else:
                m = (0.5 * (c[0] + a[0]), 0.5 * (c[1] + a[1]))
                recurse(c, m, b, depth + 1)
                recurse(m, a, b, depth + 1)
        else:
            area2 = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if abs(area2) > 2e-4:
                out_2d.append((a, b, c))

    recurse(p0, p1, p2, 0)

    tris = []
    norms = []
    for a, b, c in out_2d:
        pts3 = []
        n_sum = np.zeros(3)
        ok = True
        for px, pz in (a, b, c):
            if in_tha57(px, pz, pad=0.05):
                return None, None
            y, n = surf.query(px, pz)
            if y is None:
                ok = False
                break
            pts3.append([px, y + offset, pz])
            n_sum += n
        if not ok:
            continue
        nl = float(np.linalg.norm(n_sum))
        n_avg = (n_sum / nl) if nl > 1e-9 else np.array([0.0, 1.0, 0.0])
        v0 = np.array(pts3[0]); v1 = np.array(pts3[1]); v2 = np.array(pts3[2])
        cr = np.cross(v1 - v0, v2 - v0)
        if cr[1] < 0:
            pts3 = [pts3[0], pts3[2], pts3[1]]
        tris.append(pts3)
        norms.append(n_avg.tolist())
    if not tris:
        return None, None
    return tris, norms


def emit_conforming_quad(surf, p0, p1, p2, p3, offset, subdiv=0.40, max_depth=18):
    t1, n1 = emit_conforming_tri(surf, p0, p1, p2, offset, subdiv=subdiv, max_depth=max_depth)
    if t1 is None:
        return None, None
    t2, n2 = emit_conforming_tri(surf, p0, p2, p3, offset, subdiv=subdiv, max_depth=max_depth)
    if t2 is None:
        return None, None
    return t1 + t2, n1 + n2


def emit_road_strip(surf, pl, s0, s1, off0, off1, width, offset, step=0.38, subdiv=0.40):
    """
    Emit a longitudinal road marking strip from station s0..s1 at lateral offset off0..off1
    (positive = LEFT of a->b).
    """
    L = abs(s1 - s0)
    if L < 0.05:
        return None, None
    n = max(1, int(math.ceil(L / step)))
    tris_out = []
    norms_out = []
    for k in range(n):
        sa = s0 + (s1 - s0) * k / n
        sb = s0 + (s1 - s0) * (k + 1) / n
        # 4 corners: lateral range [off0, off1]
        # If off0 == off1, symmetric strip +-width/2
        if abs(off1 - off0) < 1e-6:
            oA, oB = off0 - width * 0.5, off0 + width * 0.5
        else:
            oA, oB = min(off0, off1), max(off0, off1)
        ax, az, _, _ = pl.offset_pt(sa, oA)
        bx, bz, _, _ = pl.offset_pt(sa, oB)
        cx, cz, _, _ = pl.offset_pt(sb, oB)
        dx, dz, _, _ = pl.offset_pt(sb, oA)
        ts, ns = emit_conforming_quad(surf, (ax, az), (bx, bz), (cx, cz), (dx, dz), offset, subdiv=subdiv)
        if ts is None:
            return None, None
        tris_out.extend(ts)
        norms_out.extend(ns)
    return tris_out, norms_out


def emit_road_arrow(surf, pl, s_center, off_lane, dir_sign, through, left, right, merge_left,
                    lw=3.25, stretch=1.0, offset=PAINT_OFFSET):
    """
    Authentic German RMS/StVO Zeichen 297 (Richtlinien fuer die Markierung von Strassen)
    5.0 m lane arrow, strictly aligned to lane centerline and driving direction.
    Local arrow coords: u = lateral (+ = left of driving direction), v = along driving direction.
    """
    u_max = min(0.86, 0.36 * lw)
    u_scale = min(1.0, u_max / 0.90)
    rng_rd = np.random.default_rng(int(round(abs(s_center) * 17 + off_lane * 31)) & 0xFFFFFFFF)

    def pt_world(u, v):
        uc = max(-u_max, min(u_max, u * u_scale))
        s = s_center + v * stretch * dir_sign
        # Driving direction lateral: if dir_sign=+1 (a->b), left = +off; if -1 (b->a), left = -off
        off = off_lane + uc * dir_sign
        wx, wz, _, _ = pl.offset_pt(s, off)
        return (wx, wz)

    tris_out, norms_out = [], []

    def add_conforming_poly_world(world_pts2d):
        # Triangulate convex polygon (fan from pt 0) and conform
        for k in range(1, len(world_pts2d) - 1):
            ts, ns = emit_conforming_tri(surf, world_pts2d[0], world_pts2d[k], world_pts2d[k + 1],
                                         offset, subdiv=0.40, max_depth=18)
            if ts is None:
                return False
            tris_out.extend(ts)
            norms_out.extend(ns)
        return True

    def add_uv_quad(u0, v0, u1, v1, u2, v2, u3, v3):
        pts = [pt_world(u0, v0), pt_world(u1, v1), pt_world(u2, v2), pt_world(u3, v3)]
        return add_conforming_poly_world(pts)

    def add_uv_tri(u0, v0, u1, v1, u2, v2):
        pts = [pt_world(u0, v0), pt_world(u1, v1), pt_world(u2, v2)]
        return add_conforming_poly_world(pts)

    def add_arrowhead(uC, vC, du, dv, Lah, Wah):
        dl = max(1e-6, math.hypot(du, dv))
        au, av = du / dl, dv / dl
        bu, bv = -av, au
        def map_ab(a, b):
            return (uC + au * a + bu * b, vC + av * a + bv * b)
        pTip = map_ab(Lah, 0.0)
        pTop = map_ab(0.0, Wah)
        pNotch = map_ab(0.22 * Lah, 0.0)
        pBot = map_ab(0.0, -Wah)
        ok1 = add_uv_tri(pTip[0], pTip[1], pTop[0], pTop[1], pNotch[0], pNotch[1])
        ok2 = add_uv_tri(pTip[0], pTip[1], pNotch[0], pNotch[1], pBot[0], pBot[1])
        return ok1 and ok2

    stem_hw = 0.115  # 0.23 m proportional stem width

    if through:
        if not add_uv_quad(-stem_hw, 0.0, stem_hw, 0.0, stem_hw, 3.30, -stem_hw, 3.30):
            return None, None
        if not add_arrowhead(0.0, 3.30, 0.0, 1.0, 1.70, 0.40):
            return None, None
    elif left or right or merge_left:
        if not add_uv_quad(-stem_hw, 0.0, stem_hw, 0.0, stem_hw, 1.75, -stem_hw, 1.75):
            return None, None

    def add_turn_branch(sgn, is_merge=False):
        # sgn=+1 -> left (+u); sgn=-1 -> right (-u)
        vStart = 1.12 if through else 1.75
        vMid = 3.22 if through else 3.65
        uNeck = 0.39
        uEnd = 0.50
        if is_merge:
            # Zeichen 297.1 merge_left arrow bends toward left (+u? merge_to_left shifts into left lane;
            # in Germany Einfdelpfeil / Einordnenpfeil points toward left/right depending on direction)
            P0u, P0v = 0.0, 0.0
            C1u, C1v = 0.0, 2.1
            C2u, C2v = 0.12, vMid
            P3u, P3v = 0.45, vMid
        else:
            P0u, P0v = 0.0, vStart
            C1u, C1v = 0.0, (2.25 if through else 2.75)
            C2u, C2v = 0.06, vMid
            P3u, P3v = uEnd, vMid
        segs = 6
        cu, cv = [], []
        for i in range(segs + 1):
            t = i / float(segs)
            it = 1.0 - t
            cu.append(it**3 * P0u + 3*it*it*t*C1u + 3*it*t*t*C2u + t**3 * P3u)
            cv.append(it**3 * P0v + 3*it*it*t*C1v + 3*it*t*t*C2v + t**3 * P3v)
        prevL = prevR = None
        for i in range(segs + 1):
            i0 = max(0, i - 1); i1 = min(segs, i + 1)
            tu = cu[i1] - cu[i0]; tv = cv[i1] - cv[i0]
            tl = math.hypot(tu, tv)
            if tl > 1e-6:
                tu /= tl; tv /= tl
            else:
                tu, tv = 0.0, 1.0
            t = i / float(segs)
            hw = stem_hw * (1.0 - 0.08 * t)
            nu, nv = -tv, tu
            Lu = sgn * (cu[i] + nu * hw); Lv = cv[i] + nv * hw
            Ru = sgn * (cu[i] - nu * hw); Rv = cv[i] - nv * hw
            if i > 0:
                if not add_uv_quad(prevL[0], prevL[1], Lu, Lv, Ru, Rv, prevR[0], prevR[1]):
                    return False
            prevL = (Lu, Lv); prevR = (Ru, Rv)
        Lah, Wah = 0.52, 0.21
        return add_arrowhead(sgn * uNeck, vMid, sgn * 1.0, 0.0, Lah, Wah)

    if left:
        if not add_turn_branch(+1.0):
            return None, None
    if right:
        if not add_turn_branch(-1.0):
            return None, None
    if merge_left and not through:
        if not add_turn_branch(+1.0, is_merge=True):
            return None, None
    if merge_left and through:
        if not add_turn_branch(+1.0, is_merge=False):
            return None, None

    return tris_out, norms_out


def emit_circular_manhole(surf, cx, cz, yaw_rad, radius=0.325, offset=CAST_OFFSET, sides=16):
    """Circular cast-iron Kanaldeckel (DIN round cover) conformed per-vertex to local
    GM_ASPHALT at +20 mm, with a dark cast-iron bevel rim descending to outer local
    asphalt - 15 mm into the road so it sits solidly without floating or half-moon clipping."""
    r_uv = radius / 0.92
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    ring_uv = []
    ring_top = []
    ring_bot = []
    for k in range(sides):
        ang = 2.0 * math.pi * k / sides
        cang, sang = math.cos(ang), math.sin(ang)
        lx = cang * radius
        lz = sang * radius
        wx = cx + lx * ca + lz * sa
        wz = cz - lx * sa + lz * ca
        if in_tha57(wx, wz, pad=0.05):
            return None, None, None
        wy, nrm = surf.query(wx, wz)
        if wy is None:
            return None, None, None
        ring_top.append(([wx, wy + offset, wz], nrm))
        ring_uv.append((0.5 + 0.5 * cang * (radius / r_uv),
                        0.5 + 0.5 * sang * (radius / r_uv)))
        # outer bevel rim radius +24 mm, descending to local asphalt - 15 mm
        orad = radius + 0.024
        ox = cx + cang * orad * ca + sang * orad * sa
        oz = cz - cang * orad * sa + sang * orad * ca
        if in_tha57(ox, oz, pad=0.05):
            return None, None, None
        oy, onrm = surf.query(ox, oz)
        if oy is None:
            return None, None, None
        ou = 0.5 + 0.5 * cang * 0.88
        ov = 0.5 + 0.5 * sang * 0.88
        ring_bot.append(([ox, oy - 0.015, oz], ou, ov, onrm))

    cy, cnorm = surf.query(cx, cz)
    if cy is None or in_tha57(cx, cz, pad=0.05):
        return None, None, None

    tris = []
    norms = []
    uvs = []

    def push_tri(p0, p1, p2, uv0, uv1, uv2, n_pref, prefer_up=False, prefer_out=None):
        v0 = np.array(p0); v1 = np.array(p1); v2 = np.array(p2)
        cr = np.cross(v1 - v0, v2 - v0)
        if prefer_up:
            if cr[1] < 0:
                p1, p2 = p2, p1; uv1, uv2 = uv2, uv1; cr = -cr
        elif prefer_out is not None:
            if float(np.dot(cr, prefer_out)) < 0:
                p1, p2 = p2, p1; uv1, uv2 = uv2, uv1; cr = -cr
        ln = float(np.linalg.norm(cr))
        n = (cr / ln).tolist() if ln > 1e-12 else [0.0, 1.0, 0.0]
        tris.append([p0, p1, p2])
        norms.append(n)
        uvs.append([uv0, uv1, uv2])

    center_p3 = [cx, cy + offset, cz]
    center_uv = [0.5, 0.5]
    # 1) Top disk fan conformed per-vertex (+20 mm over local asphalt)
    for k in range(sides):
        k2 = (k + 1) % sides
        p1, _ = ring_top[k]
        p2, _ = ring_top[k2]
        push_tri(center_p3, p1, p2, center_uv, list(ring_uv[k]), list(ring_uv[k2]),
                 cnorm, prefer_up=True)
    # 2) Dark cast-iron bevel rim from conformed top disk rim down to outer asphalt -15 mm
    for k in range(sides):
        k2 = (k + 1) % sides
        p_in1, _ = ring_top[k]
        p_in2, _ = ring_top[k2]
        b1, ou1, ov1, _ = ring_bot[k]
        b2, ou2, ov2, _ = ring_bot[k2]
        ang_mid = 2.0 * math.pi * (k + 0.5) / sides
        rad_dir = ca * math.cos(ang_mid) + sa * math.sin(ang_mid)
        rad_z = -sa * math.cos(ang_mid) + ca * math.sin(ang_mid)
        out_vec = np.array([rad_dir, 0.7, rad_z])
        uv_in1 = [0.5 + (ring_uv[k][0] - 0.5) * 1.03, 0.5 + (ring_uv[k][1] - 0.5) * 1.03]
        uv_in2 = [0.5 + (ring_uv[k2][0] - 0.5) * 1.03, 0.5 + (ring_uv[k2][1] - 0.5) * 1.03]
        push_tri(p_in1, b1, b2, uv_in1, [ou1, ov1], [ou2, ov2], [0, 1, 0], prefer_out=out_vec)
        push_tri(p_in1, b2, p_in2, uv_in1, [ou2, ov2], uv_in2, [0, 1, 0], prefer_out=out_vec)

    return tris, norms, uvs


def emit_rect_gully(surf, cx, cz, tx, tz, along=0.50, width=0.34, offset=CAST_OFFSET, subdiv=0.35):
    """
    Cast-iron rectangular storm drain grate (Regeneinlauf / Gully) conformed per-vertex to
    local GM_ASPHALT at +20 mm, with a dark cast-iron bevel rim descending to outer local
    asphalt - 15 mm so it embeds cleanly without floating or clipping.
    tx,tz = road longitudinal unit tangent; along is along road, width across road.
    """
    nx, nz = tz, -tx  # left normal
    ha, hw = along * 0.5, width * 0.5

    def top_point(da, dw):
        wx = cx + tx * da + nx * dw
        wz = cz + tz * da + nz * dw
        if in_tha57(wx, wz, pad=0.05):
            return None
        wy, nrm = surf.query(wx, wz)
        if wy is None:
            return None
        return [wx, wy + offset, wz]

    # Verify top grid corners + cells all on GM_ASPHALT
    for fu in (-1.0, 0.0, 1.0):
        for fw in (-1.0, 0.0, 1.0):
            if top_point(fu * ha, fw * hw) is None:
                return None, None, None

    tris = []
    norms = []
    uvs = []

    def push_tri(p0, p1, p2, uv0, uv1, uv2, prefer_up=False, prefer_out=None):
        v0 = np.array(p0); v1 = np.array(p1); v2 = np.array(p2)
        cr = np.cross(v1 - v0, v2 - v0)
        if prefer_up:
            if cr[1] < 0:
                p1, p2 = p2, p1; uv1, uv2 = uv2, uv1; cr = -cr
        elif prefer_out is not None:
            if float(np.dot(cr, prefer_out)) < 0:
                p1, p2 = p2, p1; uv1, uv2 = uv2, uv1; cr = -cr
        ln = float(np.linalg.norm(cr))
        n = (cr / ln).tolist() if ln > 1e-12 else [0.0, 1.0, 0.0]
        tris.append([p0, p1, p2])
        norms.append(n)
        uvs.append([uv0, uv1, uv2])

    # Top surface grid 2x1 conformed per-vertex (+20 mm over local asphalt)
    nu_seg, nw_seg = 2, 1
    for ia in range(nu_seg):
        a0 = -ha + along * ia / nu_seg
        a1 = -ha + along * (ia + 1) / nu_seg
        u0 = ia / float(nu_seg); u1 = (ia + 1) / float(nu_seg)
        for iw in range(nw_seg):
            w0 = -hw + width * iw / nw_seg
            w1 = -hw + width * (iw + 1) / nw_seg
            v0 = iw / float(nw_seg); v1 = (iw + 1) / float(nw_seg)
            corners = [(a0, w0, u0, v0), (a1, w0, u1, v0), (a1, w1, u1, v1), (a0, w1, u0, v1)]
            p3s = [top_point(da, dw) for da, dw, _, _ in corners]
            if any(p is None for p in p3s):
                return None, None, None
            puvs = [[u, v] for _, _, u, v in corners]
            push_tri(p3s[0], p3s[1], p3s[2], puvs[0], puvs[1], puvs[2], prefer_up=True)
            push_tri(p3s[0], p3s[2], p3s[3], puvs[0], puvs[2], puvs[3], prefer_up=True)

    # Bevel rim around all 4 sides descending to outer local asphalt -15 mm
    pad = 0.022
    top_rect = [
        (ha,  hw, 1.0, 1.0),
        (ha, -hw, 1.0, 0.0),
        (-ha, -hw, 0.0, 0.0),
        (-ha,  hw, 0.0, 1.0),
    ]
    out_rect = [
        (ha + pad,  hw + pad, 0.96, 0.95),
        (ha + pad, -hw - pad, 0.96, 0.05),
        (-ha - pad, -hw - pad, 0.04, 0.05),
        (-ha - pad,  hw + pad, 0.04, 0.95),
    ]
    side_dirs = []
    for i in range(4):
        a0, w0 = top_rect[i][0], top_rect[i][1]
        a1, w1 = top_rect[(i + 1) % 4][0], top_rect[(i + 1) % 4][1]
        da, dw = a1 - a0, w1 - w0
        mid_a, mid_w = 0.5 * (a0 + a1), 0.5 * (w0 + w1)
        for cand in ((-dw, da), (dw, -da)):
            if cand[0] * mid_a + cand[1] * mid_w > 0:
                oa, ow = cand[0], cand[1]
                ln = math.hypot(oa, ow)
                side_dirs.append((oa / ln, ow / ln))
                break
    out_bot = []
    for da, dw, _, _ in out_rect:
        ox = cx + tx * da + nx * dw
        oz = cz + tz * da + nz * dw
        if in_tha57(ox, oz, pad=0.05):
            return None, None, None
        yb, _ = surf.query(ox, oz)
        if yb is None:
            return None, None, None
        out_bot.append(yb - 0.015)

    for i in range(4):
        i2 = (i + 1) % 4
        a0, w0, u0, v0 = top_rect[i]
        a1, w1, u1, v1 = top_rect[i2]
        oa0, ow0, ou0, ov0 = out_rect[i]
        oa1, ow1, ou1, ov1 = out_rect[i2]
        oa_dir, ow_dir = side_dirs[i]
        outx = tx * oa_dir + nx * ow_dir
        outz = tz * oa_dir + nz * ow_dir
        out_vec = np.array([outx, 0.7, outz])
        top0 = top_point(a0, w0)
        top1 = top_point(a1, w1)
        if top0 is None or top1 is None:
            return None, None, None
        b0 = [cx + tx * oa0 + nx * ow0, out_bot[i], cz + tz * oa0 + nz * ow0]
        b1 = [cx + tx * oa1 + nx * ow1, out_bot[i2], cz + tz * oa1 + nz * ow1]

        def rim_uv(u, v):
            return [0.5 + (u - 0.5) * 0.88, 0.5 + (v - 0.5) * 0.86]
        uv_t0 = rim_uv(u0, v0); uv_t1 = rim_uv(u1, v1)
        uv_o0 = rim_uv(ou0, ov0); uv_o1 = rim_uv(ou1, ov1)
        push_tri(top0, b0, b1, uv_t0, uv_o0, uv_o1, prefer_out=out_vec)
        push_tri(top0, b1, top1, uv_t0, uv_o1, uv_t1, prefer_out=out_vec)

    return tris, norms, uvs


def main():
    t0 = time.time()
    surf = AsphaltSurface()
    net = json.load(open(os.path.join(BASE_DIR, "road_net_cache.json"), "r", encoding="utf-8"))
    edges_by_id = {int(e["id"]): e for e in net["edges"]}

    # Re-load raw world chunk nodes/edges for exact stop-line stations (sl, ca, cb) and roundabouts
    nodes = {}; raw_edges = {}
    for fn in ("49_49.json.gz", "49_50.json.gz", "50_49.json.gz", "50_50.json.gz"):
        d = json.load(gzip.open("/home/user/.cache/drivesim-map/w/" + fn, "rt"))
        for nid, nd in d["nodes"]:
            nodes[int(nid)] = nd
        for eid, ed in d["edges"]:
            raw_edges[int(eid)] = ed

    def decode_q(q):
        x = y = z = 0; pts = []
        for i in range(0, len(q) - 2, 3):
            x += q[i]; y += q[i + 1]; z += q[i + 2]
            pts.append((x / 100.0, y / 100.0, z / 100.0))
        return pts

    # Load existing crosswalk gullies to avoid direct stacking
    cw_man = json.load(open(os.path.join(CROSS_DIR, "mz_crosswalks_manifest.json"), "r", encoding="utf-8"))
    existing_gullies = [(float(it["x"]), float(it["z"])) for it in cw_man["items"] if it["type"] == "gully"]

    # Parse turn:lanes (OSM left->right, matching C++ parseTurns)
    def parse_turn_spec(spec, n_lanes):
        """Return list of dicts left->right (OSM order)."""
        if not spec:
            return [{"through": True, "left": False, "right": False, "merge_left": False} for _ in range(n_lanes)]
        parts = spec.split("|")
        if len(parts) != n_lanes:
            return [{"through": True, "left": False, "right": False, "merge_left": False} for _ in range(n_lanes)]
        out = []
        for p in parts:
            out.append({
                "left": ("left" in p) and ("merge" not in p),
                "right": ("right" in p) and ("merge" not in p),
                "through": ("through" in p) or ("merge" in p),
                "merge_left": ("merge_to_left" in p),
            })
        return out

    # Geometry accumulators keyed by material
    # Materials:
    #   RM_WhiteThermoPaintMarking  (stop lines, arrows, shark teeth)
    #   RM_TarSeamMarking           (subtle dark bitumen repair strips)
    #   RM_ManholeCastIron          (circular Kanaldeckel)
    #   RM_GullyCastIron            (curb-side Regeneinlauf / Gully grates)
    geoms = {
        "RM_WhiteThermoPaintMarking": {"tris": [], "norms": [], "uvs": []},
        "RM_TarSeamMarking": {"tris": [], "norms": [], "uvs": []},
        "RM_ManholeCastIron": {"tris": [], "norms": [], "uvs": []},
        "RM_GullyCastIron": {"tris": [], "norms": [], "uvs": []},
    }
    items_meta = {
        "stop_lines": [],
        "shark_teeth": [],
        "arrows": [],
        "manholes": [],
        "gullies": [],
        "tar_seams": [],
    }

    def push_tris_with_uv(mat, tris, norms, uv_fn):
        for tri, n in zip(tris, norms):
            uv = [uv_fn(p) for p in tri]
            geoms[mat]["tris"].append(tri)
            geoms[mat]["norms"].append([n, n, n])
            geoms[mat]["uvs"].append(uv)

    # --------------------------------------------------------------------------
    # Helper: UV projection for paint / tar strips (world-space metric tiling)
    # --------------------------------------------------------------------------
    def uv_paint(p):
        # 1.0 m per UV tile (texture 512px represents 1.0 m of thermoplastic paint)
        return (p[0] * 0.85, p[2] * 0.85)

    def uv_tar(p):
        # 2.2 m per UV tile across strip
        return (p[0] * 0.45, p[2] * 0.30)

    # ==========================================================================
    # 1. WHITE THERMOPLASTIC STOP LINES (Haltlinie Z294) at signalized approaches
    # ==========================================================================
    # Use exact engine stop station stopS = max(sl, cut) on signalized nodes (t=3)
    arterial_names = {
        "Friedrich-Ebert-Allee", "Altenritter Straße", "Kirchbaunaer Straße",
        "Heinrich-Nordhoff-Straße", "Theodor-Heuss-Allee", "Rudolf-Diesel-Straße",
        "Schulze-Delitzsch-Straße",
    }
    # Track placed stop positions to avoid duplicates
    placed_stops = []
    for nid, nd in sorted(nodes.items()):
        nx_p, nz_p = nd.get("x", 9999), nd.get("z", 9999)
        if not (-470 <= nx_p <= 1270 and -830 <= nz_p <= 350 and nd.get("t") == 3):
            continue
        for ai, arm in enumerate(nd.get("arms", [])):
            eid = arm["e"]; sl = arm.get("sl"); red = raw_edges.get(eid)
            if not red or sl is None:
                continue
            pts = decode_q(red.get("q", []))
            if len(pts) < 2:
                continue
            pl = Polyline2D(pts)
            L = pl.length
            if L < 8.0:
                continue
            a_id, b_id = red["a"], red["b"]
            is_out = (a_id == nid)  # engine: arm.out = (edge->a == node)
            lf, lb = red.get("lf", 0), red.get("lb", 0)
            is_app = (lb > 0) if is_out else (lf > 0)
            if not is_app:
                continue
            cut = float(red.get("ca", 0.0) if is_out else red.get("cb", 0.0))
            stopS = max(float(sl), cut)
            # Approach station along polyline from a->b:
            # If is_out (edge starts at nid, approach comes backward b->a): stop at station cut + stopS from a
            # If not is_out (edge ends at nid, approach comes forward a->b): stop at station L - stopS from a
            if is_out:
                dir_app = -1.0  # driving b->a
                s_stop = min(L - 1.0, stopS + 0.30)  # bar sits on approach side of line
                off_from = +L * 0.0 + (red["w"] * 0.5 - lb * red["lw"]) * 0.0  # compute below
                # Engine stopLine(armA, false): from=oD, to=oL, i.e. [oD..oL]
                W = float(red["w"]); lw = float(red["lw"]); oD = -W * 0.5 + lf * lw; oL = W * 0.5
                if lf > 0 and lb > 0:
                    lo, hi = oD, oL
                else:
                    lo, hi = -W * 0.5 + 0.06, W * 0.5 - 0.06
            else:
                dir_app = +1.0  # driving a->b
                s_stop = max(1.0, L - stopS - 0.30)
                # Engine stopLine(armB, true): from=oR, to=oD, i.e. [oR..oD]
                W = float(red["w"]); lw = float(red["lw"]); oR = -W * 0.5; oD = -W * 0.5 + lf * lw
                if lf > 0 and lb > 0:
                    lo, hi = oR, oD
                else:
                    lo, hi = -W * 0.5 + 0.06, W * 0.5 - 0.06
            # Restrict to lo..hi where approaching lanes actually sit (clamp inside carriageway with small margin)
            lo = max(-W * 0.5 + 0.05, lo + 0.06)
            hi = min(W * 0.5 - 0.05, hi - 0.06)
            if hi - lo < 1.6:
                lo, hi = -W * 0.5 + 0.10, W * 0.5 - 0.10
            s_a = s_stop - 0.25  # stop line depth 0.50 m
            s_b = s_stop + 0.25
            # Clamp to stay strictly clear of junction cut: for forward (ends at nid), s_b <= L - cut - 0.1
            if not is_out and s_b > L - cut - 0.15:
                continue
            if is_out and s_a < cut + 0.15:
                continue
            # Emit conforming strip
            ts, ns = emit_road_strip(surf, pl, s_a, s_b, lo, hi, width=0.0, offset=PAINT_OFFSET, step=0.38, subdiv=0.40)
            if ts is None:
                continue
            # UV: repeat along width W so thermal grain scales at ~0.5 m/tile
            def make_uv_stop(s_base, lo_l, hi_l):
                wlen = max(0.5, abs(hi_l - lo_l))
                def fn(p):
                    # nearest point along pl
                    return (p[0] * 0.9 + p[2] * 0.2, p[2] * 0.9 - p[0] * 0.2)
                return fn
            push_tris_with_uv("RM_WhiteThermoPaintMarking", ts, ns, uv_paint)
            cx_s, cz_s, _, _ = pl.offset_pt(s_stop, 0.5 * (lo + hi))
            placed_stops.append((round(cx_s, 2), round(cz_s, 2)))
            items_meta["stop_lines"].append({
                "kind": "Z294_stop_line",
                "node_id": int(nid), "edge_id": int(eid), "road_name": red.get("n", ""),
                "x": round(cx_s, 2), "z": round(cz_s, 2),
                "dir_app": int(dir_app), "width_m": round(hi - lo, 2),
                "station": round(s_stop, 2), "n_tris": len(ts),
            })

    print(f"[plan] Z294 stop lines placed: {len(items_meta['stop_lines'])}")

    # ==========================================================================
    # 2. YIELD SHARK TEETH (Z341 Haifischzähne / Wartelinie) at roundabout entries
    # ==========================================================================
    rbn_nodes = [(int(nid), nd) for nid, nd in nodes.items()
                 if -470 <= nd.get("x", 9999) <= 1270 and -830 <= nd.get("z", 9999) <= 350 and nd.get("t") == 4]
    visited_rb = set()
    rb_clusters = []
    for nid, nd in rbn_nodes:
        if nid in visited_rb:
            continue
        stack = [nid]; visited_rb.add(nid); grp = []
        while stack:
            cur = stack.pop(); cnd = nodes[cur]; grp.append((cur, cnd))
            for oid, ond in rbn_nodes:
                if oid in visited_rb:
                    continue
                if math.hypot(cnd["x"] - ond["x"], cnd["z"] - ond["z"]) < 55.0:
                    visited_rb.add(oid); stack.append(oid)
        rb_clusters.append(grp)

    for grp in rb_clusters:
        gids = set(g[0] for g in grp)
        cx_rb = sum(g[1]["x"] for g in grp) / len(grp)
        cz_rb = sum(g[1]["z"] for g in grp) / len(grp)
        # Find approaches entering this roundabout cluster
        for eid, red in raw_edges.items():
            a_id, b_id = red["a"], red["b"]
            if (a_id in gids) == (b_id in gids):
                continue
            if (red.get("f", 0) & 4):
                continue
            in_node = a_id if a_id in gids else b_id
            is_out_at_in = (a_id == in_node)  # engine arm.out
            lf, lb = red.get("lf", 0), red.get("lb", 0)
            lanes_app = lb if is_out_at_in else lf
            if lanes_app <= 0:
                continue
            pts = decode_q(red.get("q", []))
            if len(pts) < 2:
                continue
            pl = Polyline2D(pts)
            L = pl.length
            if L < 7.0:
                continue
            cut = float(red.get("ca", 0.0) if is_out_at_in else red.get("cb", 0.0))
            if is_out_at_in:
                # approach travels b->a (dir -1), enters node at s=cut, moving toward smaller s
                dir_app = -1.0
                s_bar = cut + 2.0  # 2.0 m before cut
                W = float(red.get("w", 6.2)); lw = float(red.get("lw", 3.1))
                from_off = W * 0.5
                to_off = W * 0.5 - lanes_app * lw
                lo, hi = min(from_off, to_off), max(from_off, to_off)
            else:
                dir_app = +1.0
                s_bar = L - cut - 2.0
                W = float(red.get("w", 6.2)); lw = float(red.get("lw", 3.1))
                from_off = -W * 0.5
                to_off = -W * 0.5 + lanes_app * lw
                lo, hi = min(from_off, to_off), max(from_off, to_off)
            # Shark teeth: triangles with base on approach side (-dir_app) and tip pointing into roundabout (+dir_app)
            # German Z341: tooth base = 0.50 m wide, height = 0.58 m, pitch = 0.78 m
            base_w = 0.50; tip_h = 0.58; pitch = 0.80
            n_teeth = max(2, int((hi - lo - 0.15) / pitch))
            total_w = (n_teeth - 1) * pitch + base_w
            start_o = 0.5 * (lo + hi) - 0.5 * total_w + 0.5 * base_w
            for ti in range(n_teeth):
                o_mid = start_o + ti * pitch
                # base corners at s_bar - (tip_h/2)*dir_app? Let base be at s_bar (away from rb) and apex at s_bar + tip_h*dir_app
                # In 2D: base along lateral at s_base = s_bar, apex at s_base + tip_h*dir_app
                s_base = s_bar
                s_tip = s_bar + tip_h * dir_app
                p_base_l = pl.offset_pt(s_base, o_mid - base_w * 0.5)[:2]
                p_base_r = pl.offset_pt(s_base, o_mid + base_w * 0.5)[:2]
                p_tip = pl.offset_pt(s_tip, o_mid)[:2]
                ts, ns = emit_conforming_tri(surf, p_base_l, p_base_r, p_tip, PAINT_OFFSET, subdiv=0.40, max_depth=18)
                if ts is None:
                    continue
                push_tris_with_uv("RM_WhiteThermoPaintMarking", ts, ns, uv_paint)
                items_meta["shark_teeth"].append({
                    "kind": "Z341_shark_tooth",
                    "roundabout_center": [round(cx_rb, 1), round(cz_rb, 1)],
                    "edge_id": int(eid), "road_name": red.get("n", ""),
                    "x": round(p_tip[0], 2), "z": round(p_tip[1], 2),
                    "n_tris": len(ts),
                })

    print(f"[plan] Z341 shark teeth placed: {len(items_meta['shark_teeth'])}")

    # ==========================================================================
    # 3. GERMAN TURNING LANE ARROWS (Z297 Pfeilmarkierungen)
    # ==========================================================================
    # Select all marked arterial edges with explicit turn:lanes OR >=2 lanes on the 7 arterials
    arrow_edges_processed = []
    def add_arrows_on_edge(eid_cur, red, pl, stations_and_lanes):
        for st_s, fwd, lane_off, spec, lw_e in stations_and_lanes:
            dir_sign = 1.0 if fwd else -1.0
            # Check arrow center station bounds strictly inside cutA+5.5 .. len-cutB-5.5
            L = pl.length
            if st_s < 5.5 or st_s > L - 5.5:
                continue
            ts, ns = emit_road_arrow(
                surf, pl, st_s, lane_off, dir_sign,
                through=spec.get("through", False),
                left=spec.get("left", False),
                right=spec.get("right", False),
                merge_left=spec.get("merge_left", False),
                lw=lw_e, stretch=1.0, offset=PAINT_OFFSET,
            )
            if ts is None:
                continue
            push_tris_with_uv("RM_WhiteThermoPaintMarking", ts, ns, uv_paint)
            wx, wz, _, _ = pl.offset_pt(st_s, lane_off)
            items_meta["arrows"].append({
                "kind": "Z297_arrow",
                "edge_id": int(eid_cur), "road_name": red.get("n", ""),
                "x": round(wx, 2), "z": round(wz, 2),
                "fwd": bool(fwd), "lane_off": round(lane_off, 2),
                "spec": {k: v for k, v in spec.items() if v},
                "n_tris": len(ts),
            })

    for eid, e in sorted(edges_by_id.items(), key=lambda kv: kv[0]):
        nm = e.get("n", "")
        if nm not in arterial_names:
            continue
        red = raw_edges.get(eid)
        if not red:
            continue
        pts = decode_q(red.get("q", []))
        if len(pts) < 2:
            continue
        pl = Polyline2D(pts)
        L = pl.length
        ca, cb = float(red.get("ca", 0.0)), float(red.get("cb", 0.0))
        s0, s1 = ca + 1.5, L - cb - 1.5
        if s1 - s0 < 10.0:
            continue
        lf, lb = int(red.get("lf", 0)), int(red.get("lb", 0))
        lw = float(red.get("lw", 3.2)) or 3.2
        W = float(red.get("w", lw * max(1, lf + lb)))
        tf, tb = red.get("tf", ""), red.get("tb", "")
        oR = -W * 0.5
        oL = +W * 0.5

        # Determine arrow stations along edge (measured from A->B)
        # Emit 1-2 arrow sets along long edges (e.g., 28m before end, and 75m before end if edge >= 105m)
        def emit_for_dir(fwd, n_lanes, turn_str, stop_at_end):
            if n_lanes <= 0:
                return
            specs = parse_turn_spec(turn_str, n_lanes)
            # Only emit if turn_str non-empty OR n_lanes >= 2
            if not turn_str and n_lanes < 2:
                return
            # Determine stations: German urban arrows ~ 26 m before stop/end and ~ 65 m before
            # For forward (a->b), approaching b (stop_at_end=True means near s1)
            if fwd:
                if stop_at_end:
                    cand_s = [s1 - 26.0]
                    if s1 - s0 > 72.0:
                        cand_s.append(s1 - 64.0)
                else:
                    cand_s = [s0 + 26.0]
                    if s1 - s0 > 72.0:
                        cand_s.append(s0 + 64.0)
            else:
                if stop_at_end:
                    # traveling b->a, near b (s1) means arrow near s1 - 24 (tail toward s1, tip toward b? no: if approaching b, arrow near b)
                    # Wait: forward approaches b; backward approaches a.
                    cand_s = [s0 + 26.0]
                    if s1 - s0 > 72.0:
                        cand_s.append(s0 + 64.0)
                else:
                    cand_s = [s1 - 26.0]
                    if s1 - s0 > 72.0:
                        cand_s.append(s1 - 64.0)
            # Check if edge node B is signalized/roundabout (for stop_at_end)
            # In our C++: arrows(e, turnF, true, oR, lw, F, ctlB ? stopB : s1)
            # For forward, arrow is placed at stopS - back (back=7 or 32); for simple clean placement use 26m before junction/end
            st_lanes = []
            for li, spec in enumerate(specs):
                if not any(spec.values()):
                    continue
                from_right = n_lanes - 1 - li
                if fwd:
                    off = oR + (from_right + 0.5) * lw
                else:
                    off = oL - (from_right + 0.5) * lw
                for sc in cand_s:
                    # avoid overlap with stop lines or existing marks20
                    wx, wz, _, _ = pl.offset_pt(sc, off)
                    if in_tha57(wx, wz, pad=1.0):
                        continue
                    if surf.hits_marks20(wx, wz):
                        continue
                    # avoid duplicating stop line at same station
                    if any(math.hypot(wx - px, wz - pz) < 5.0 for px, pz in placed_stops):
                        continue
                    # Avoid having 2 lane arrows at same station too close? That's intended (side-by-side lanes!)
                    st_lanes.append((sc, fwd, off, spec, lw))
            if st_lanes:
                arrow_edges_processed.append((eid, nm, fwd, st_lanes))
                add_arrows_on_edge(eid, red, pl, st_lanes)

        # Determine if node_a/node_b has signals or roundabout
        nA = nodes.get(red["a"], {}); nB = nodes.get(red["b"], {})
        ctlA = nA.get("t", 0) in (3, 4)
        ctlB = nB.get("t", 0) in (3, 4)
        # Forward (a->b) approaches B
        if lf > 0 and (tf or lf >= 2):
            emit_for_dir(True, lf, tf, stop_at_end=True)
        # Backward (b->a) approaches A
        if lb > 0 and (tb or lb >= 2):
            emit_for_dir(False, lb, tb, stop_at_end=True)

        # For single-lane marked arterial edges (long stretches of Rudolf-Diesel, Schulze-Delitzsch, etc.)
        # where W=6.5 (1+1 lanes) and no turn:lanes string: add subtle straight-ahead Z297 arrows in lanes every ~110m
        if lf >= 1 and lb >= 1 and not tf and not tb and (lf + lb) <= 2 and L >= 45.0:
            # Forward lane center (right lane)
            lane_f = -W * 0.5 + 0.5 * lw
            lane_b = +W * 0.5 - 0.5 * lw
            for sc in np.arange(s0 + 22.0, s1 - 16.0, 75.0):
                wx, wz, _, _ = pl.offset_pt(float(sc), lane_f)
                if not in_tha57(wx, wz, pad=1.0) and not surf.hits_marks20(wx, wz):
                    if not any(math.hypot(wx - px, wz - pz) < 6.0 for px, pz in placed_stops):
                        st = [(float(sc), True, lane_f, {"through": True, "left": False, "right": False, "merge_left": False}, lw)]
                        add_arrows_on_edge(eid, red, pl, st)
            for sc in np.arange(s1 - 22.0, s0 + 16.0, -75.0):
                wx, wz, _, _ = pl.offset_pt(float(sc), lane_b)
                if not in_tha57(wx, wz, pad=1.0) and not surf.hits_marks20(wx, wz):
                    if not any(math.hypot(wx - px, wz - pz) < 6.0 for px, pz in placed_stops):
                        st = [(float(sc), False, lane_b, {"through": True, "left": False, "right": False, "merge_left": False}, lw)]
                        add_arrows_on_edge(eid, red, pl, st)

    print(f"[plan] Z297 arrows placed: {len(items_meta['arrows'])}")

    # ==========================================================================
    # 4. CAST-IRON CIRCULAR MANHOLE COVERS (Kanaldeckel, Ø 0.65 m, +0.008 m)
    # ==========================================================================
    # Placed along lane centers every ~38-44 m on major arterials (staggered per edge)
    manhole_xy = []
    for eid, e in sorted(edges_by_id.items(), key=lambda kv: kv[0]):
        nm = e.get("n", "")
        if nm not in arterial_names:
            continue
        red = raw_edges.get(eid)
        if not red:
            continue
        pts = decode_q(red.get("q", []))
        if len(pts) < 2:
            continue
        pl = Polyline2D(pts)
        L = pl.length
        if L < 28.0:
            continue
        ca, cb = float(red.get("ca", 0.0)), float(red.get("cb", 0.0))
        s0, s1 = ca + 5.0, L - cb - 5.0
        if s1 - s0 < 18.0:
            continue
        W = float(red.get("w", 6.5)); lw = float(red.get("lw", 3.25))
        lf, lb = int(red.get("lf", 0)), int(red.get("lb", 0))
        # Wave 18: place Kanaldeckel flush in the outer curb gutter (not lane center).
        if lf > 0 and lb == 0:
            mh_side = -1.0
        elif lb > 0 and lf == 0:
            mh_side = +1.0
        else:
            mh_side = -1.0
        # Deterministic spacing 38-44 m, start offset staggered by edge id
        spacing = 39.0 + (eid % 7)
        s_cur = s0 + 9.0 + (eid % 11)
        while s_cur <= s1:
            # Find exact outer GM_ASPHALT boundary on chosen side, then sit 0.42 m inside gutter
            max_search = W * 0.5 + 2.5
            boundary_off = W * 0.5
            d = max_search
            while d >= 0.0:
                qx, qz, _, _ = pl.offset_pt(s_cur, mh_side * d)
                if surf.is_asphalt(qx, qz):
                    boundary_off = d
                    break
                d -= 0.15
            if boundary_off < 2.2:
                s_cur += spacing
                continue
            gutter_off = mh_side * (boundary_off - 0.42)
            wx, wz, tx, tz = pl.offset_pt(s_cur, gutter_off)
            yaw = math.atan2(tz, tx)
            ok = True
            if in_tha57(wx, wz, pad=0.6):
                ok = False
            # Keep clear of stop lines, arrows, and prior manholes/gullies
            if ok and any(math.hypot(wx - px, wz - pz) < 4.5 for px, pz in placed_stops):
                ok = False
            if ok and any(math.hypot(wx - ax, wz - az) < 7.0 for ax, az in [(m["x"], m["z"]) for m in items_meta["arrows"]]):
                ok = False
            if ok and any(math.hypot(wx - mx, wz - mz) < 12.0 for mx, mz in manhole_xy):
                ok = False
            if ok:
                ts, ns, uvs = emit_circular_manhole(surf, wx, wz, yaw, radius=0.325, offset=CAST_OFFSET, sides=16)
                if ts is not None:
                    for tri, n, uv in zip(ts, ns, uvs):
                        geoms["RM_ManholeCastIron"]["tris"].append(tri)
                        geoms["RM_ManholeCastIron"]["norms"].append([n, n, n])
                        geoms["RM_ManholeCastIron"]["uvs"].append(uv)
                    manhole_xy.append((wx, wz))
                    items_meta["manholes"].append({
                        "kind": "Kanaldeckel_DIN",
                        "edge_id": int(eid), "road_name": nm,
                        "x": round(wx, 2), "z": round(wz, 2),
                        "radius_m": 0.325, "n_tris": len(ts),
                    })
            s_cur += spacing

    print(f"[plan] Circular cast-iron manholes (Kanaldeckel) placed: {len(items_meta['manholes'])}")

    # ==========================================================================
    # 5. STORM DRAIN GRATES (Regeneinlauf / Gully, +0.008 m) along outer gutters
    # ==========================================================================
    gully_xy = []
    for eid, e in sorted(edges_by_id.items(), key=lambda kv: kv[0]):
        nm = e.get("n", "")
        if nm not in arterial_names:
            continue
        red = raw_edges.get(eid)
        if not red:
            continue
        pts = decode_q(red.get("q", []))
        if len(pts) < 2:
            continue
        pl = Polyline2D(pts)
        L = pl.length
        if L < 20.0:
            continue
        ca, cb = float(red.get("ca", 0.0)), float(red.get("cb", 0.0))
        s0, s1 = ca + 4.0, L - cb - 4.0
        if s1 - s0 < 14.0:
            continue
        W = float(red.get("w", 6.5)); lw = float(red.get("lw", 3.25))
        lf, lb = int(red.get("lf", 0)), int(red.get("lb", 0))

        # Determine right-side outer asphalt gutter edge (right-hand traffic):
        # Forward lanes occupy [-W/2 .. -W/2 + lf*lw]; right kerb side is -W/2 (right of a->b)
        # Backward lanes occupy [+W/2 - lb*lw .. +W/2]; right kerb side for b->a is +W/2 (left of a->b)
        # If 1-way (lf>0, lb=0), right gutter is -W/2. If (lb>0, lf=0), right gutter is +W/2.
        if lf > 0 and lb == 0:
            side_sign = -1.0  # right edge of a->b is negative offset
            s_dir = +1.0
        elif lb > 0 and lf == 0:
            side_sign = +1.0
            s_dir = -1.0
        else:
            # 2-way road: alternating or right gutter on both directions? Place on right gutter of forward (-W/2) and occasionally backward (+W/2)
            side_sign = -1.0
            s_dir = +1.0

        spacing = 27.0 + (eid % 5)
        s_cur = s0 + 12.0 + (eid % 9)
        while s_cur <= s1:
            # Find exact outer GM_ASPHALT boundary along this side from centerline outward
            # Step outward from W/2 - 0.6 until off GM_ASPHALT, then pull back 0.42 m so grate sits flush in gutter
            max_search = W * 0.5 + 2.5
            boundary_off = W * 0.5
            # coarse scan
            d = max_search
            while d >= 0.0:
                qx, qz, _, _ = pl.offset_pt(s_cur, side_sign * d)
                if surf.is_asphalt(qx, qz):
                    boundary_off = d
                    break
                d -= 0.15
            if boundary_off < 2.2:
                s_cur += spacing
                continue
            # Place center 0.36 m inside boundary so 0.34m wide grate has 0.19m asphalt margin to kerb
            gutter_off = side_sign * (boundary_off - 0.42)
            wx, wz, tx, tz = pl.offset_pt(s_cur, gutter_off)
            ok = True
            if in_tha57(wx, wz, pad=0.8):
                ok = False
            if ok and any(math.hypot(wx - px, wz - pz) < 3.2 for px, pz in placed_stops):
                ok = False
            if ok and any(math.hypot(wx - ax, wz - az) < 4.5 for ax, az in [(m["x"], m["z"]) for m in items_meta["arrows"]]):
                ok = False
            if ok and any(math.hypot(wx - mx, wz - mz) < 3.5 for mx, mz in manhole_xy):
                ok = False
            if ok and any(math.hypot(wx - gx, wz - gz) < 6.0 for gx, gz in gully_xy):
                ok = False
            if ok:
                ts, ns, uvs = emit_rect_gully(surf, wx, wz, tx, tz, along=0.50, width=0.34, offset=CAST_OFFSET)
                if ts is not None:
                    for tri, n, uv in zip(ts, ns, uvs):
                        geoms["RM_GullyCastIron"]["tris"].append(tri)
                        geoms["RM_GullyCastIron"]["norms"].append([n, n, n])
                        geoms["RM_GullyCastIron"]["uvs"].append(uv)
                    gully_xy.append((wx, wz))
                    items_meta["gullies"].append({
                        "kind": "Regeneinlauf_Gully",
                        "edge_id": int(eid), "road_name": nm,
                        "x": round(wx, 2), "z": round(wz, 2),
                        "along_m": 0.50, "width_m": 0.34, "n_tris": len(ts),
                    })
            s_cur += spacing

    print(f"[plan] Storm drain gullies (Regeneinlauf) placed: {len(items_meta['gullies'])}")

    # ==========================================================================
    # 6. SUBTLE DARK ASPHALT TAR-SEAM REPAIR STRIPS (+0.014 m)
    # ==========================================================================
    # Tasteful, low-contrast longitudinal tar seams along lane-center/centerline seams on long arterials
    tar_xy = []
    for eid, e in sorted(edges_by_id.items(), key=lambda kv: kv[0]):
        nm = e.get("n", "")
        if nm not in arterial_names:
            continue
        red = raw_edges.get(eid)
        if not red:
            continue
        pts = decode_q(red.get("q", []))
        if len(pts) < 2:
            continue
        pl = Polyline2D(pts)
        L = pl.length
        if L < 32.0:
            continue
        ca, cb = float(red.get("ca", 0.0)), float(red.get("cb", 0.0))
        s0, s1 = ca + 4.0, L - cb - 4.0
        if s1 - s0 < 14.0:
            continue
        W = float(red.get("w", 6.5)); lw = float(red.get("lw", 3.25))
        lf, lb = int(red.get("lf", 0)), int(red.get("lb", 0))
        # Place one longitudinal seam segment of length 8-14 m on ~half of long edges at centerline seam (off=0 or between lanes)
        if (eid % 3) != 0:
            continue
        seam_off = 0.0  # central asphalt seam (between opposing lanes)
        # Choose a station mid-edge or offset
        seg_len = 9.0 + (eid % 5) * 1.2
        s_a = s0 + 6.0 + (eid % 13)
        if s_a + seg_len > s1:
            continue
        # Verify centerline seam points are on asphalt & clear of THA57
        mid_wx, mid_wz, _, _ = pl.offset_pt(0.5 * (2 * s_a + seg_len), seam_off)
        if in_tha57(mid_wx, mid_wz, pad=1.0):
            continue
        ts, ns = emit_road_strip(
            surf, pl, s_a, s_a + seg_len, seam_off - 0.16, seam_off + 0.16,
            width=0.0, offset=TAR_OFFSET, step=0.38, subdiv=0.40
        )
        if ts is None:
            continue
        push_tris_with_uv("RM_TarSeamMarking", ts, ns, uv_tar)
        tar_xy.append((mid_wx, mid_wz))
        items_meta["tar_seams"].append({
            "kind": "TarSeamRepair",
            "edge_id": int(eid), "road_name": nm,
            "x": round(mid_wx, 2), "z": round(mid_wz, 2),
            "length_m": round(seg_len, 1), "n_tris": len(ts),
        })

    print(f"[plan] Subtle tar-seam strips placed: {len(items_meta['tar_seams'])}")

    # ==========================================================================
    # Serialize plan JSON with compact float rounding
    # ==========================================================================
    ser_geoms = {}
    tot_tris = 0
    for mat, g in geoms.items():
        tris_r = [[[round(float(c), 4) for c in p] for p in tri] for tri in g["tris"]]
        norms_r = [[[round(float(c), 4) for c in v] for v in n3] for n3 in g["norms"]]
        uvs_r = [[[round(float(c), 4) for c in uv] for uv in uvt] for uvt in g["uvs"]]
        ser_geoms[mat] = {"tris": tris_r, "norms": norms_r, "uvs": uvs_r}
        tot_tris += len(tris_r)

    counts = {k: len(v) for k, v in items_meta.items()}
    plan = {
        "id": "bz_redzone_road_markings_v2",
        "module": "mz_road_markings_v2",
        "title": "Baunatal Red-Zone Road Surface Markings, Cast-Iron Manholes & Storm-Drain Gullies v2",
        "anchor_xz": [ANCHOR_X, ANCHOR_Z],
        "counts": counts,
        "total_items": sum(counts.values()),
        "total_tris": tot_tris,
        "meta": items_meta,
        "geoms": ser_geoms,
    }
    out_plan = os.path.join(BASE_DIR, "road_markings_v2_plan.json")
    with open(out_plan, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=True)
    print(f"[plan] Saved {out_plan}: total_items={plan['total_items']} total_tris={tot_tris} in {time.time()-t0:.1f}s")
    for k, v in counts.items():
        print(f"  {k:14s}: {v}")


if __name__ == "__main__":
    main()
