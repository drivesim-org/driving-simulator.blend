#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Exact FSB Ground Surface Query Engine for Baunatal Red-Zone Micro-Detail Placement.

Loads the 11 red-zone FSB tiles (399..402 x 398..400) and provides fast, exact
2D triangle containment and barycentric elevation queries for:
  - GM_ASPHALT (0), GM_PAVING (2), GM_SETT (3), GM_SIDEWALK (7),
    GM_KERB (8), GM_VERGE (9), GM_ASPHALT_OLD (10), GM_PATH (12), GM_CYCLE (13).

Strictly ASCII / English (zero Cyrillic).
"""

import math
import os
import sys

import numpy as np

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

REDZONE_TILES = [
    (399, 398), (399, 399),
    (400, 398), (400, 399), (400, 400),
    (401, 398), (401, 399), (401, 400),
    (402, 398), (402, 399), (402, 400),
]

# Forbidden THA 5-7 bbox (never touch existing Z1..Z7 / THA 5-7)
THA57_BBOX = (720.0, 880.0, 130.0, 240.0)


def in_tha57(wx, wz, pad=0.0):
    return (
        THA57_BBOX[0] - pad <= wx <= THA57_BBOX[1] + pad
        and THA57_BBOX[2] - pad <= wz <= THA57_BBOX[3] + pad
    )


class ExactFSBIndex:
    """Fast exact spatial index over all FSB ground triangles in the red-zone."""

    def __init__(self, tiles=REDZONE_TILES, cell_size=4.0):
        self.tiles = list(tiles)
        self.cell_size = float(cell_size)
        self.tris_list = []
        self.mats_list = []
        self.mark_tris = []
        self.mark_mats = []
        self.header_signs = []

        for ix, iz in self.tiles:
            p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
            if not os.path.exists(p):
                continue
            hdr, payload = fsu._read_fsb(p)
            secs = hdr["sections"]
            tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])

            # Header signs (for Z350 crosswalk sites)
            for s in hdr.get("signs", []):
                codes = [str(c) for c in s.get("s", [])]
                sx = float(s["x"])
                sz = float(s["z"])
                wx = tcx + sx if abs(sx) <= 250.0 else sx
                wz = tcz + sz if abs(sz) <= 250.0 else sz
                self.header_signs.append({
                    "wx": wx, "wz": wz, "codes": codes,
                    "yaw": float(s.get("yaw", 0.0)),
                    "tile": f"{ix}_{iz}",
                })

            # Ground triangles
            gp_i = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
            gp = np.column_stack([
                tcx + gp_i[:, 0] * 0.02,
                yb + gp_i[:, 1] * 0.01,
                tcz + gp_i[:, 2] * 0.02,
            ])
            gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
            ga8 = fsu._decode_section(payload, secs["ground_a8"])
            mats = ga8[gidx[:, 0]]
            tris = gp[gidx]
            self.tris_list.append(tris)
            self.mats_list.append(mats.astype(np.int32))

            # Road markings (mark_a8 == 20 white paint)
            if "mark_pos" in secs and "mark_idx" in secs and "mark_a8" in secs:
                mp = fsu._decode_section(payload, secs["mark_pos"]).reshape(-1, 3)
                mi = fsu._decode_section(payload, secs["mark_idx"]).reshape(-1, 3)
                ma = fsu._decode_section(payload, secs["mark_a8"])
                if len(mi) > 0:
                    mwx = tcx + mp[:, 0] * 0.02
                    mwy = yb + mp[:, 1] * 0.01
                    mwz = tcz + mp[:, 2] * 0.02
                    mt = np.stack([mwx[mi], mwy[mi], mwz[mi]], axis=-1)  # (M,3,3)
                    mm = ma[mi[:, 0]].astype(np.int32)
                    self.mark_tris.append(mt)
                    self.mark_mats.append(mm)

        self.tris = np.vstack(self.tris_list) if self.tris_list else np.zeros((0, 3, 3), dtype=np.float64)
        self.mats = np.concatenate(self.mats_list) if self.mats_list else np.zeros((0,), dtype=np.int32)
        self.mark_tris = np.vstack(self.mark_tris) if self.mark_tris else np.zeros((0, 3, 3), dtype=np.float64)
        self.mark_mats = np.concatenate(self.mark_mats) if self.mark_mats else np.zeros((0,), dtype=np.int32)

        # Precompute bbox and barycentric denominator
        x = self.tris[:, :, 0]
        z = self.tris[:, :, 2]
        self.xmin = x.min(axis=1)
        self.xmax = x.max(axis=1)
        self.zmin = z.min(axis=1)
        self.zmax = z.max(axis=1)
        x0, z0 = self.tris[:, 0, 0], self.tris[:, 0, 2]
        x1, z1 = self.tris[:, 1, 0], self.tris[:, 1, 2]
        x2, z2 = self.tris[:, 2, 0], self.tris[:, 2, 2]
        self.den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)

        # Spatial grid
        self.grid = {}
        c0 = np.floor(self.xmin / self.cell_size).astype(np.int32)
        c1 = np.floor(self.xmax / self.cell_size).astype(np.int32)
        d0 = np.floor(self.zmin / self.cell_size).astype(np.int32)
        d1 = np.floor(self.zmax / self.cell_size).astype(np.int32)
        for tid in range(len(self.tris)):
            for cx in range(int(c0[tid]), int(c1[tid]) + 1):
                for cz in range(int(d0[tid]), int(d1[tid]) + 1):
                    self.grid.setdefault((cx, cz), []).append(tid)
        # Convert grid lists to numpy arrays for fast vectorized queries
        for k in list(self.grid.keys()):
            self.grid[k] = np.array(self.grid[k], dtype=np.int32)

        # Marking grid (for zebra crossings)
        self.marks20 = self.mark_tris[self.mark_mats == 20] if len(self.mark_mats) else np.zeros((0, 3, 3))
        self.marks20_c = self.marks20.mean(axis=1) if len(self.marks20) else np.zeros((0, 3))

        # Height cache
        self._hgt = fsu.FSBSurfaceSampler(self.tiles, 389.25, -222.55, roi=None, cell_size=4.0)

    def _get_candidates(self, wx, wz, r_cells=1):
        cx = int(math.floor(wx / self.cell_size))
        cz = int(math.floor(wz / self.cell_size))
        if r_cells == 0:
            return self.grid.get((cx, cz))
        arrs = []
        for dx in range(-r_cells, r_cells + 1):
            for dz in range(-r_cells, r_cells + 1):
                a = self.grid.get((cx + dx, cz + dz))
                if a is not None:
                    arrs.append(a)
        if not arrs:
            return None
        return np.concatenate(arrs) if len(arrs) > 1 else arrs[0]

    def hgt_at(self, wx, wz):
        return float(self._hgt.hgt_at(float(wx), float(wz)))

    def hits_at(self, wx, wz, r_cells=1, eps=1e-4):
        """Return list of (mat, y, tid) for all ground triangles covering (wx, wz)."""
        tids = self._get_candidates(wx, wz, r_cells=r_cells)
        if tids is None or len(tids) == 0:
            return []
        tx = self.tris[tids]  # (K,3,3)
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
        out = []
        for k in idxs:
            tid = int(tids[k])
            y = w0[k] * y0[k] + w1[k] * y1[k] + w2[k] * y2[k]
            out.append((int(self.mats[tid]), float(y), tid))
        return out

    def mats_at(self, wx, wz):
        return {m for m, _, _ in self.hits_at(wx, wz)}

    def has_asphalt(self, wx, wz, eps=1e-4):
        for m, _, _ in self.hits_at(wx, wz, eps=eps):
            if m == 0:
                return True
        return False

    def has_asphalt_pad(self, wx, wz, pad=0.02, eps=1e-4):
        """Check if (wx, wz) or any point at distance pad is GM_ASPHALT (0)."""
        if self.has_asphalt(wx, wz, eps=eps):
            return True
        if pad <= 1e-6:
            return False
        d = pad * 0.70710678
        for ox, oz in (
            (pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
            (d, d), (-d, d), (d, -d), (-d, -d),
        ):
            if self.has_asphalt(wx + ox, wz + oz, eps=eps):
                return True
        return False

    def max_y(self, wx, wz, allowed_mats=None):
        hits = self.hits_at(wx, wz)
        if allowed_mats is not None:
            hits = [h for h in hits if h[0] in allowed_mats]
        if not hits:
            return None
        return max(h[1] for h in hits)

    def max_ground_y(self, wx, wz):
        """Max elevation among all non-asphalt ground triangles at point (or hgt_at)."""
        hits = self.hits_at(wx, wz)
        non_a = [y for m, y, _ in hits if m != 0]
        if non_a:
            return max(non_a)
        if hits:
            return max(y for _, y, _ in hits)
        return self.hgt_at(wx, wz)

    def kerb_verge_y(self, wx, wz, search_r=0.9):
        """
        Sample local fsb_kerb_y (exact GM_KERB top / GM_VERGE top elevation nearby).
        Returns (y_kerb, y_ground, mats_present).
        """
        hits = self.hits_at(wx, wz)
        mats = {m for m, _, _ in hits}
        # Exact GM_KERB (8) triangles covering point
        ky = [y for m, y, _ in hits if m == 8]
        vy = [y for m, y, _ in hits if m == 9]
        gy = [y for m, y, _ in hits if m in (8, 9, 7, 2, 3)]
        if ky:
            yk = max(ky)
        elif vy:
            yk = max(vy)
        elif gy:
            yk = max(gy)
        else:
            yk = self.hgt_at(wx, wz)
        yg = max(gy) if gy else yk
        return float(yk), float(yg), mats

    def search_kerb_verge_spot(self, cx, cz, max_r=7.0, min_asph_clear=0.08, step=0.4):
        """
        Search outward from (cx, cz) for the nearest point strictly on GM_KERB (8) or
        GM_VERGE (9) and at least min_asph_clear outside GM_ASPHALT (0).
        Returns (wx, wz, y_kerb, mats) or None.
        """
        # Try rings from 0 to max_r
        ring_list = []
        if self.is_valid_kerb_verge_spot(cx, cz, min_asph_clear):
            return (float(cx), float(cz), self.kerb_verge_y(cx, cz)[0], self.mats_at(cx, cz))
        r = step
        while r <= max_r + 1e-6:
            n = max(8, int(round(2.0 * math.pi * r / step)))
            for k in range(n):
                ang = 2.0 * math.pi * k / n
                wx = cx + r * math.cos(ang)
                wz = cz + r * math.sin(ang)
                if in_tha57(wx, wz, pad=2.0):
                    continue
                if self.is_valid_kerb_verge_spot(wx, wz, min_asph_clear):
                    return (float(wx), float(wz), self.kerb_verge_y(wx, wz)[0], self.mats_at(wx, wz))
            r += step
        return None

    def is_valid_kerb_verge_spot(self, wx, wz, min_asph_clear=0.08):
        """True iff point lies on GM_KERB (8) or GM_VERGE (9) and >= min_asph_clear from GM_ASPHALT."""
        if in_tha57(wx, wz, pad=2.0):
            return False
        mats = self.mats_at(wx, wz)
        if not (8 in mats or 9 in mats):
            return False
        if self.has_asphalt_pad(wx, wz, pad=min_asph_clear):
            return False
        return True

    def footprint_clear_asphalt(self, cx, cz, ux, uz, hl, hw, pad=0.03):
        """Check rectangle footprint (center, unit axis, half-length, half-width) clears GM_ASPHALT."""
        vx, vz = -uz, ux
        # 4 corners + 4 edge midpoints + center + 3x3 interior
        pts = [(cx, cz)]
        for su in (-1.0, -0.5, 0.0, 0.5, 1.0):
            for sv in (-1.0, 0.0, 1.0):
                pts.append((cx + ux * su * hl + vx * sv * hw, cz + uz * su * hl + vz * sv * hw))
        for sv in (-0.5, 0.5):
            for su in (-1.0, 1.0):
                pts.append((cx + ux * su * hl + vx * sv * hw, cz + uz * su * hl + vz * sv * hw))
        for wx, wz in pts:
            if self.has_asphalt_pad(wx, wz, pad=pad):
                return False
        return True

    def footprint_on_kerb_verge(self, cx, cz, ux, uz, hl, hw, min_frac=0.65):
        """Check fraction of footprint sample points that lie on GM_KERB (8) or GM_VERGE (9)."""
        vx, vz = -uz, ux
        pts = [(cx, cz)]
        for su in (-1.0, 0.0, 1.0):
            for sv in (-1.0, 0.0, 1.0):
                if su == 0.0 and sv == 0.0:
                    continue
                pts.append((cx + ux * su * hl + vx * sv * hw, cz + uz * su * hl + vz * sv * hw))
        good = 0
        for wx, wz in pts:
            mats = self.mats_at(wx, wz)
            if 8 in mats or 9 in mats:
                good += 1
        return good / float(len(pts)) >= min_frac
