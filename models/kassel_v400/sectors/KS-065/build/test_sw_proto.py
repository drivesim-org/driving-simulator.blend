#!/usr/bin/env python3
"""Prototype & test continuous steep-lane sidewalk generator against real FSB & audit Gate 6d."""
import sys, math, json
sys.path.insert(0, "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools")
sys.path.insert(0, "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300")
sys.path.insert(0, "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300")
import numpy as np
import kassel_builder_kit as kbk
import baunatal_core_fsb_utils as fsu
from mapkit.terrain_math import is_asphalt, sample_asphalt_y, sample_ground_y

TILES = [[403,383],[403,384],[403,385],[404,383],[404,384],[404,385]]
fsb = fsu.FSBSurfaceSampler(TILES, 1950.0, -7675.0)
gt = kbk.load_sector_gt("KS-065")
streets = (gt.get("osm") or {}).get("streets") or []

def resample(pts, step=1.5):
    out = []
    for i in range(len(pts)-1):
        ax, az = pts[i]; bx, bz = pts[i+1]
        L = math.hypot(bx-ax, bz-az)
        if L < 1e-6: continue
        n = max(1, int(math.ceil(L/step)))
        for k in range(n):
            t = k/n
            out.append((ax+(bx-ax)*t, az+(bz-az)*t))
    if pts: out.append(pts[-1])
    return out

def trace_sidewalk_run(name, pts_xz, side, width=1.75):
    """Build continuous sidewalk ribbon along street polyline following asphalt edge.
    Returns list of stations (x,z,y_top,yt_road,sx,sz) and validates curb_wavy audit."""
    # first resample street centerline every 1.2m
    dense = resample(pts_xz, 1.2)
    dense = [(x,z) for (x,z) in dense if fsb.hgt_at(x,z) > 0]
    if not dense: return None
    # offset points: for each station, find distance to nearest asphalt edge along normal
    stations = []
    # compute local tangent/normal along dense
    n = len(dense)
    if n < 8: return None
    normals = []
    for i in range(n):
        i0 = max(0, i-1); i1 = min(n-1, i+1)
        tx, tz = dense[i1][0]-dense[i0][0], dense[i1][1]-dense[i0][1]
        tl = math.hypot(tx,tz) or 1.0
        normals.append((-tz/tl*side, tx/tl*side))
    # Find curb line: start from centerline, march outward to first non-asphalt + margin
    curb_pts = []
    for i,(x,z) in enumerate(dense):
        nx, nz = normals[i]
        if not is_asphalt(fsb, x, z):
            # skip stations not on street
            curb_pts.append(None); continue
        d = 0.0
        while d < 14.0 and is_asphalt(fsb, x+nx*(d+0.15), z+nz*(d+0.15)):
            d += 0.15
        # put curb just outside asphalt
        off = d + 0.18
        curb_pts.append((x+nx*off, z+nz*off, nx, nz))
    # split into continuous valid runs where all band offsets off asphalt & buildings
    # for prototype just check asphalt clearance along band
    valid = []
    for i,cp in enumerate(curb_pts):
        if cp is None:
            valid.append(False); continue
        cx, cz, nx, nz = cp
        ok = True
        for off in (0.0, 0.05, 0.16, 0.5, 1.0, width, width+0.15):
            if is_asphalt(fsb, cx+nx*off, cz+nz*off):
                ok = False; break
        valid.append(ok)
    # longest contiguous run
    runs = []
    cur = []
    for i,v in enumerate(valid):
        if v: cur.append(i)
        else:
            if len(cur) >= 8: runs.append(cur)
            cur = []
    if len(cur) >= 8: runs.append(cur)
    runs.sort(key=len, reverse=True)
    return [curb_pts[i] for i in runs[0]] if runs else []

def smooth_y_profile(ys, ds, max_slope=0.018):
    n = len(ys)
    if n < 3: return list(ys)
    ys = list(ys)
    # median of 3
    ym = list(ys)
    for i in range(1, n-1):
        ym[i] = sorted(ys[i-1:i+2])[1]
    ys = ym
    for _ in range(8):
        y2 = list(ys)
        for i in range(1, n-1):
            y2[i] = 0.25*ys[i-1] + 0.5*ys[i] + 0.25*ys[i+1]
        ys = y2
    # clamp slope forward/backward iteratively
    for _ in range(4):
        for i in range(1, n):
            lim = max_slope * ds
            d = ys[i] - ys[i-1]
            if d > lim: ys[i] = ys[i-1] + lim
            elif d < -lim: ys[i] = ys[i-1] - lim
        for i in range(n-2, -1, -1):
            lim = max_slope * ds
            d = ys[i] - ys[i+1]
            if d > lim: ys[i] = ys[i+1] + lim
            elif d < -lim: ys[i] = ys[i+1] - lim
        y2 = list(ys)
        for i in range(1, n-1):
            y2[i] = 0.25*ys[i-1] + 0.5*ys[i] + 0.25*ys[i+1]
        ys = y2
    return ys

def audit_curb_check(stations, y_top):
    """Reproduce audit Gate 6d centroid bin check on one component."""
    pts = []
    for i in range(len(stations)-1):
        # top face quad split into 2 tris
        a, b = stations[i], stations[i+1]
        ya, yb = y_top[i], y_top[i+1]
        for tri in ([(a[0], ya, a[1]), (b[0], ya, b[1]) if False else (b[0], yb, b[1])],):
            pass
    # simpler: compute centroid of each top quad (mean of 4 corners)
    cents = []
    for i in range(len(stations)-1):
        a, b = stations[i], stations[i+1]
        ya, yb = y_top[i], y_top[i+1]
        cx = (a[0]+b[0])/2; cz = (a[1]+b[1])/2
        cy = (ya+yb)/2
        cents.append((cx, cy, cz))
    cents = np.array(cents)
    xz = cents[:, [0,2]]
    xzc = xz - xz.mean(axis=0)
    ev, evec = np.linalg.eigh(xzc.T @ xzc)
    axis = evec[:, -1]
    u = xzc @ axis
    y = cents[:, 1]
    span_u = float(u.max() - u.min())
    if span_u < 3.0:
        return True, 0, 0, span_u
    u0 = float(u.min())
    nb = max(1, int(math.ceil(span_u / 1.0)) + 1)
    bins = {}
    for k in range(len(u)):
        b = int(math.floor(u[k] - u0))
        bins.setdefault(b, []).append(float(y[k]))
    by = [float(np.median(bins[b])) for b in sorted(bins)]
    worst_step = max((abs(by[k+1]-by[k]) for k in range(len(by)-1)), default=0)
    worst_curv = 0
    for k in range(1, len(by)-1):
        d2 = 2*abs((by[k+1]-by[k]) - (by[k]-by[k-1])) / 2.0
        worst_curv = max(worst_curv, d2)
    return (worst_step <= 0.04 and worst_curv <= 0.08), worst_step, worst_curv, span_u

for nm in ("vor der prinzenquelle", "ochsenallee", "schanzenstraße", "stahlbergstraße"):
    for si, st in enumerate(streets):
        if (st.get("name") or "").strip().lower() != nm: continue
        pts = st.get("geometry_world") or []
        if len(pts) < 2: continue
        # clip to sector & check any part inside
        dense = resample(pts, 2.0)
        inside = [p for p in dense if 1505<=p[0]<=2395 and -8245<=p[1]<=-7105]
        if len(inside) < 10: continue
        for side in (1, -1):
            cps = trace_sidewalk_run(nm, pts, side)
            if not cps or len(cps) < 12: continue
            # compute stations, spacing, y profile
            L = sum(math.hypot(cps[i][0]-cps[i-1][0], cps[i][1]-cps[i-1][1]) for i in range(1, len(cps)))
            if L < 20: continue
            # raw asphalt y along curb
            ys_raw = [sample_asphalt_y(fsb, cp[0]-cp[2]*0.2, cp[1]-cp[3]*0.2) for cp in cps]
            # ground max under paver
            ys_g = []
            for cp in cps:
                cx, cz, nx, nz = cp
                g = max(fsb.surface_y(cx+nx*o, cz+nz*o, mode="max_ground") for o in (0.1, 0.5, 1.0, 1.6))
                ys_g.append(g)
            ds = L / max(1, len(cps)-1)
            y_top_sm = smooth_y_profile(ys_raw, ds, max_slope=0.024)
            y_top_sm = [max(y, g+0.03) for y, g in zip(y_top_sm, ys_g)]
            # re-smooth
            y_top_sm = smooth_y_profile(y_top_sm, ds, max_slope=0.024)
            ok, step, curv, span = audit_curb_check(cps, y_top_sm)
            # also compute step between consecutive stations in max_ground clearance
            max_g_diff = max(y_top_sm[i]-ys_g[i] for i in range(len(cps)))
            min_g_diff = min(y_top_sm[i]-ys_g[i] for i in range(len(cps)))
            if L >= 30:
                print(f"{nm:22s} seg{si:2d} side={side:+d} L={L:5.1f}m n={len(cps):3d} ok={ok} step={step:.3f} curv={curv:.3f} span={span:.1f} g_diff=[{min_g_diff:.2f},{max_g_diff:.2f}] start=({cps[0][0]:.0f},{cps[0][1]:.0f})")
