#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
terrain_math.py -- Anti-Wave & Anti-Levitation Terrain Core for mapkit.

Provides mathematically stable surface queries against DriveSim FSB tiles
(FSBSurfaceSampler) so that streetscape ribbons never wave, props never
levitate on slopes, and non-bridge geometry stays strictly clear of live
GM_ASPHALT (material id == 0) road triangles.

Strictly 0 Cyrillic anywhere in this module.
"""

import math
import numpy as np


# ==============================================================================
# 1. Exact asphalt elevation sampler (never trusts noisy max_ground)
# ==============================================================================

def _is_asphalt_raw(fsb, wx, wz):
    """Return True if (wx, wz) falls inside a live FSB GM_ASPHALT (mat == 0) triangle."""
    cell = float(getattr(fsb, "cell_size", 4.0))
    cx = int(math.floor(wx / cell))
    cz = int(math.floor(wz / cell))
    grid = getattr(fsb, "grid", None)
    if grid is not None:
        for tid in grid.get((cx, cz), ()):
            if fsb.tri_mats[tid] != 0:
                continue
            if fsb._bary_tri_y(fsb.tris[tid], wx, wz) is not None:
                return True
        return False
    # Fallback for lightweight stub samplers without triangle grids
    if hasattr(fsb, "is_asphalt"):
        return bool(fsb.is_asphalt(wx, wz))
    return False


def is_asphalt(fsb, wx, wz):
    """Public boolean check whether world point (wx, wz) lies on GM_ASPHALT."""
    return _is_asphalt_raw(fsb, float(wx), float(wz))


def sample_asphalt_y(fsb, wx, wz):
    """
    Sample the exact FSB GM_ASPHALT (mat == 0) surface elevation under (wx, wz).
    Never blindly uses max_ground (which picks up raised sidewalks or stray roofs).
    Guards against unrealistic spikes by clamping to hgt_at +/- 1.25 m.
    """
    wx = float(wx)
    wz = float(wz)
    base_h = float(fsb.hgt_at(wx, wz))
    cell = float(getattr(fsb, "cell_size", 4.0))
    cx = int(math.floor(wx / cell))
    cz = int(math.floor(wz / cell))

    best_asph = None
    grid = getattr(fsb, "grid", None)
    if grid is not None:
        # 1. Exact barycentric hit on mat == 0 triangles in the local cell first.
        cands = grid.get((cx, cz))
        if cands:
            ys = []
            for tid in cands:
                if fsb.tri_mats[tid] != 0:
                    continue
                y = fsb._bary_tri_y(fsb.tris[tid], wx, wz)
                if y is not None:
                    ys.append(float(y))
            if ys:
                best_asph = max(ys)

        # 2. Fallback: nearest asphalt triangle in 3x3 cell neighborhood.
        if best_asph is None:
            best_d2 = 1e18
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for tid in grid.get((cx + dx, cz + dz), ()):
                        if fsb.tri_mats[tid] != 0:
                            continue
                        tri = fsb.tris[tid]
                        mx = (float(tri[0, 0]) + float(tri[1, 0]) + float(tri[2, 0])) / 3.0
                        mz = (float(tri[0, 2]) + float(tri[1, 2]) + float(tri[2, 2])) / 3.0
                        d2 = (mx - wx) ** 2 + (mz - wz) ** 2
                        if d2 < best_d2:
                            best_d2 = d2
                            best_asph = (float(tri[0, 1]) + float(tri[1, 1]) + float(tri[2, 1])) / 3.0

    # 3. Fallback to road_y_near if available, then hgt_at.
    if best_asph is None:
        if hasattr(fsb, "road_y_near"):
            best_asph = float(fsb.road_y_near(wx, wz, search_r=cell * 1.5))
        else:
            best_asph = base_h

    # Reject stray roof triangles or gross anomalies.
    if not math.isfinite(best_asph) or abs(best_asph - base_h) > 1.25:
        best_asph = base_h
    return float(best_asph)


def sample_ground_y(fsb, wx, wz):
    """
    Sample live FSB ground elevation at (wx, wz) with stray-roof rejection.
    Uses road surface if exact, else max_ground clamped within terrain envelope.
    """
    wx = float(wx)
    wz = float(wz)
    base_h = float(fsb.hgt_at(wx, wz))
    if _is_asphalt_raw(fsb, wx, wz):
        y = sample_asphalt_y(fsb, wx, wz)
        return float(y)
    if hasattr(fsb, "surface_y"):
        try:
            sy = float(fsb.surface_y(wx, wz, mode="max_ground"))
        except TypeError:
            sy = float(fsb.surface_y(wx, wz))
        if math.isfinite(sy) and (base_h - 2.0) <= sy <= (base_h + 1.2):
            return max(sy, base_h)
    return base_h


def sample_road_or_ground_y_safe(fsb, wx, wz):
    """Return exact asphalt Y if on GM_ASPHALT, else safe ground Y."""
    if _is_asphalt_raw(fsb, wx, wz):
        return sample_asphalt_y(fsb, wx, wz)
    return sample_ground_y(fsb, wx, wz)


# ==============================================================================
# 2. Anti-wave road-edge elevation profile
# ==============================================================================

def _resample_uniform(s, y, ds):
    s = np.asarray(s, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    span = float(s[-1] - s[0])
    if span <= 1e-6:
        return s.copy(), y.copy()
    n = max(3, int(math.ceil(span / max(ds, 1e-3))) + 1)
    su = np.linspace(float(s[0]), float(s[-1]), n)
    yu = np.interp(su, s, y)
    return su, yu


def _gaussian_smooth_arc(s, y, sigma_m):
    s = np.asarray(s, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    n = len(s)
    if n < 3 or sigma_m <= 1e-4:
        return y.copy()
    out = np.empty(n, dtype=np.float64)
    inv2s2 = 0.5 / (sigma_m * sigma_m)
    for i in range(n):
        ds = s - s[i]
        keep = np.abs(ds) <= 4.0 * sigma_m
        if not np.any(keep):
            out[i] = y[i]
            continue
        w = np.exp(-(ds[keep] * ds[keep]) * inv2s2)
        out[i] = float(np.dot(w, y[keep]) / max(float(w.sum()), 1e-12))
    return out


def _savitzky_golay_5(y, passes=2):
    y = np.asarray(y, dtype=np.float64)
    n = len(y)
    if n < 5:
        return y.copy()
    out = y.copy()
    coeffs = np.array([-3.0, 12.0, 17.0, 12.0, -3.0], dtype=np.float64) / 35.0
    for _ in range(max(1, int(passes))):
        nxt = out.copy()
        for i in range(2, n - 2):
            nxt[i] = float(np.dot(coeffs, out[i - 2 : i + 3]))
        out = nxt
    return out


def _clamp_curvature(s, y, max_curv, max_iters=400):
    y = np.asarray(y, dtype=np.float64).copy()
    n = len(y)
    if n < 3 or max_curv <= 0.0:
        return y
    s = np.asarray(s, dtype=np.float64)
    ds = np.maximum(np.diff(s), 1e-4)
    a = ds[1:]
    b = ds[:-1]
    for _ in range(max_iters):
        d1 = np.diff(y) / ds
        d2 = 2.0 * (d1[1:] - d1[:-1]) / (ds[1:] + ds[:-1])
        excess = d2 - np.clip(d2, -max_curv, max_curv)
        if float(np.max(np.abs(excess))) <= 1e-7:
            break
        resp = -2.0 / (ds[1:] + ds[:-1]) * (1.0 / a + 1.0 / b)
        corr = np.clip(excess / resp * 0.55, -0.35, 0.35)
        y[1:-1] += corr
    return y


def _dedup_polyline(pts_xz, min_step=0.05):
    arr = np.asarray(pts_xz, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[1] < 2 or len(arr) == 0:
        raise ValueError("pts_xz must be a non-empty sequence of (wx, wz) pairs")
    arr = arr[:, :2]
    keep = [0]
    for i in range(1, len(arr)):
        if math.hypot(arr[i, 0] - arr[keep[-1], 0], arr[i, 1] - arr[keep[-1], 1]) > min_step:
            keep.append(i)
    return arr[keep]


def smooth_road_edge_y(fsb, pts_xz, sigma_m=3.5, max_curv=0.015, curb_h=0.0):
    """
    Compute a smooth, wave-free road-edge longitudinal elevation profile.

    Samples FSB GM_ASPHALT (mat == 0) / smooth ground -- NEVER raw noisy max_ground --
    and applies:
      1) Median-of-3 single-point de-spike
      2) Arc-length Gaussian low-pass filter (sigma_m default 3.5 m)
      3) Quadratic Savitzky-Golay smoothing (preserves steady road grade)
      4) Hard curvature clamp |d2y/ds2| <= max_curv (default 0.015 1/m)
      5) Final light Gaussian + curvature clamp to eliminate discretization corners

    Returns dict with:
      's', 'pts_xz', 'x', 'z', 'y_road', 'y_top', 'curb_h',
      'max_curv' (measured), 'max_curv_allowed', 'sigma_m'
    """
    arr = _dedup_polyline(pts_xz, min_step=0.05)
    curb_h = float(curb_h)

    if len(arr) == 1:
        wy = sample_asphalt_y(fsb, float(arr[0, 0]), float(arr[0, 1]))
        return {
            "s": np.array([0.0]),
            "pts_xz": arr.copy(),
            "x": arr[:, 0].copy(),
            "z": arr[:, 1].copy(),
            "y_road": np.array([wy]),
            "y_top": np.array([wy + curb_h]),
            "curb_h": curb_h,
            "max_curv": 0.0,
            "max_curv_allowed": float(max_curv),
            "sigma_m": float(sigma_m),
        }

    seg_len = np.hypot(np.diff(arr[:, 0]), np.diff(arr[:, 1]))
    s_in = np.concatenate([[0.0], np.cumsum(seg_len)])
    span = float(s_in[-1])
    if span < 1e-3:
        wy = sample_asphalt_y(fsb, float(arr[0, 0]), float(arr[0, 1]))
        return {
            "s": np.zeros(len(arr)),
            "pts_xz": arr.copy(),
            "x": arr[:, 0].copy(),
            "z": arr[:, 1].copy(),
            "y_road": np.full(len(arr), wy),
            "y_top": np.full(len(arr), wy + curb_h),
            "curb_h": curb_h,
            "max_curv": 0.0,
            "max_curv_allowed": float(max_curv),
            "sigma_m": float(sigma_m),
        }

    y_raw = np.array([sample_asphalt_y(fsb, float(px), float(pz)) for px, pz in arr], dtype=np.float64)

    # Median-of-3 de-spike
    if len(y_raw) >= 5:
        ym = y_raw.copy()
        for i in range(1, len(y_raw) - 1):
            ym[i] = float(np.median(y_raw[i - 1 : i + 2]))
        y_raw = ym

    # Uniform arc-length grid
    ds = max(0.35, min(1.0, span / 160.0))
    su, yu = _resample_uniform(s_in, y_raw, ds)

    if sigma_m > 0:
        yu = _gaussian_smooth_arc(su, yu, float(sigma_m))
    yu = _savitzky_golay_5(yu, passes=2)
    yu = _clamp_curvature(su, yu, max_curv=float(max_curv))

    if sigma_m > 0:
        yu = _gaussian_smooth_arc(su, yu, max(0.75, min(1.5, float(sigma_m) * 0.35)))
    yu = _clamp_curvature(su, yu, max_curv=float(max_curv), max_iters=300)

    d1 = np.diff(yu) / np.diff(su)
    if len(d1) >= 2:
        d2 = 2.0 * np.diff(d1) / (np.diff(su)[1:] + np.diff(su)[:-1])
        achieved = float(np.max(np.abs(d2)))
    else:
        achieved = 0.0

    y_out = np.interp(s_in, su, yu)
    return {
        "s": s_in,
        "pts_xz": arr.copy(),
        "x": arr[:, 0].copy(),
        "z": arr[:, 1].copy(),
        "y_road": y_out,
        "y_top": y_out + curb_h,
        "curb_h": curb_h,
        "max_curv": achieved,
        "max_curv_allowed": float(max_curv),
        "sigma_m": float(sigma_m),
    }


# ==============================================================================
# 3. Anti-levitation grounded prop anchor
# ==============================================================================

def footprint_min_ground_y(fsb, wx, wz, footprint_r=1.0):
    """Compute minimum ground elevation across a circular footprint (no embed)."""
    wx = float(wx)
    wz = float(wz)
    r = max(0.0, float(footprint_r))
    samples = [(wx, wz)]
    if r > 1e-3:
        for ri, frac in ((r, 1.0), (0.5 * r, 0.5)):
            for k in range(8):
                ang = (2.0 * math.pi * k) / 8.0
                samples.append((wx + math.cos(ang) * ri, wz + math.sin(ang) * ri))
    ys = []
    for px, pz in samples:
        base_h = float(fsb.hgt_at(px, pz))
        if _is_asphalt_raw(fsb, px, pz):
            sy = sample_asphalt_y(fsb, px, pz)
        elif hasattr(fsb, "surface_y"):
            try:
                sy = float(fsb.surface_y(px, pz, mode="road"))
            except TypeError:
                sy = float(fsb.surface_y(px, pz))
            if not math.isfinite(sy) or sy > base_h + 1.2 or sy < base_h - 2.0:
                sy = base_h
        else:
            sy = base_h
        ys.append(sy)
    return float(min(ys))


def ground_prop_safely(fsb, wx, wz, footprint_r=1.0, embed_m=0.22):
    """
    Compute a safe ground anchor Y for shelters, benches, cabinets, signs, lamps.

    Samples the center + 8 perimeter + 8 half-radius points, takes the MINIMUM
    true ground elevation across the footprint (rejecting stray roofs/overhangs),
    and subtracts embed_m (buried skirt depth).

    Returns float world Y anchor (already embedded). Therefore any geometry built
    up from this anchor has min_y <= local_ground_y and can NEVER levitate.
    """
    return footprint_min_ground_y(fsb, wx, wz, footprint_r=footprint_r) - float(embed_m)


# ==============================================================================
# 4. Asphalt clearance guard (road_hits == 0 by construction)
# ==============================================================================

def asphalt_clearance_guard(fsb, poly_xz, pad_m=0.20, sample_step=0.8):
    """
    Check whether a closed polygon or open polyline (world XZ) intrudes onto live
    FSB GM_ASPHALT (mat == 0) road triangles.

    Samples vertices, edge midpoints, and intermediate points at `sample_step`.
    Returns dict:
      'ok': bool (True if zero asphalt hits)
      'clear': bool (alias of ok)
      'hits': int
      'hit_points': list of (wx, wz)
      'pad_m': pad_m
    """
    pts = [tuple(map(float, p[:2])) for p in poly_xz]
    if not pts:
        return {"ok": True, "clear": True, "hits": 0, "hit_points": [], "pad_m": float(pad_m)}

    closed = len(pts) >= 3
    n = len(pts)
    segs = n if closed else n - 1
    probe_pts = []

    for i in range(segs):
        ax, az = pts[i]
        bx, bz = pts[(i + 1) % n]
        dist = math.hypot(bx - ax, bz - az)
        steps = max(1, int(math.ceil(dist / max(0.1, float(sample_step)))))
        for k in range(steps + 1):
            t = k / float(steps)
            probe_pts.append((ax + (bx - ax) * t, az + (bz - az) * t))
    if not closed:
        probe_pts.append(pts[-1])

    # Optional interior probe for closed polygons (grid + centroid)
    if closed:
        cx = sum(p[0] for p in pts) / n
        cz = sum(p[1] for p in pts) / n
        probe_pts.append((cx, cz))
        xs = [p[0] for p in pts]
        zs = [p[1] for p in pts]
        x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
        nx = max(1, int(math.ceil((x1 - x0) / 2.0)))
        nz = max(1, int(math.ceil((z1 - z0) / 2.0)))
        for ix in range(nx + 1):
            for iz in range(nz + 1):
                probe_pts.append((x0 + (x1 - x0) * ix / nx, z0 + (z1 - z0) * iz / nz))

    # Check primary points + perpendicular offsets at pad_m if requested
    hit_pts = []
    pad = max(0.0, float(pad_m))
    for wx, wz in probe_pts:
        if is_asphalt(fsb, wx, wz):
            hit_pts.append((round(wx, 2), round(wz, 2)))
            continue
        if pad > 0.0:
            for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad)):
                if is_asphalt(fsb, wx + ox, wz + oz):
                    hit_pts.append((round(wx + ox, 2), round(wz + oz, 2)))
                    break

    return {
        "ok": len(hit_pts) == 0,
        "clear": len(hit_pts) == 0,
        "hits": len(hit_pts),
        "hit_points": hit_pts[:16],
        "pad_m": pad,
    }


def nudge_points_off_asphalt(fsb, pts_xz, outward_hint=None, pad_m=0.15, max_push_m=6.0, step_m=0.25):
    """
    Push polyline points outward away from GM_ASPHALT until clear by at least pad_m.
    Useful as an optional guard when a street edge is approximated near live asphalt.
    """
    pts = np.asarray(pts_xz, dtype=np.float64)[:, :2]
    n = len(pts)
    out = pts.copy()
    for i in range(n):
        px, pz = float(pts[i, 0]), float(pts[i, 1])
        if not is_asphalt(fsb, px, pz):
            # Check pad margin?
            ok = True
            for ox, oz in ((pad_m, 0), (-pad_m, 0), (0, pad_m), (0, -pad_m)):
                if is_asphalt(fsb, px + ox, pz + oz):
                    ok = False
                    break
            if ok:
                continue
        # Determine outward direction
        if outward_hint is not None:
            nx, nz = float(outward_hint[0]), float(outward_hint[1])
        else:
            i0 = max(0, i - 1)
            i1 = min(n - 1, i + 1)
            tx = pts[i1, 0] - pts[i0, 0]
            tz = pts[i1, 1] - pts[i0, 1]
            tl = math.hypot(tx, tz)
            if tl < 1e-5:
                nx, nz = 0.0, 1.0
            else:
                nx, nz = -tz / tl, tx / tl
        nl = math.hypot(nx, nz)
        if nl < 1e-5:
            continue
        nx, nz = nx / nl, nz / nl
        d = 0.0
        while d <= max_push_m:
            tx, tz = px + nx * d, pz + nz * d
            ok = not is_asphalt(fsb, tx, tz)
            if ok and pad_m > 0.0:
                for ox, oz in ((pad_m, 0), (-pad_m, 0), (0, pad_m), (0, -pad_m)):
                    if is_asphalt(fsb, tx + ox, tz + oz):
                        ok = False
                        break
            if ok:
                out[i, 0] = tx
                out[i, 1] = tz
                break
            d += step_m
    return out
