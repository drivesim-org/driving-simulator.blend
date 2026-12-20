#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-083 -- Industriepark West / Kraftwerk & Neue Muehle (Tier 3, Cycle 2) Builder.

Builds 6 disjoint sub-block GLBs (<= 2.20 MiB each):
  1. ks083_kraftwerk_hero       -- Bespoke Fernwaermekraftwerk Kassel boiler house (polygon matched
                                   cladding bands, louvered turbine strips, roof condensers, duct trusses,
                                   conveyor gallery, signage), 112 m tapered chimney, 35.4 m scrubber,
                                   30.6 m secondary stack, turbine annex, pipes, tanks, silos, sidewalks.
  2. ks083_neue_muehle_ost      -- Hero Neue Muehle historic mill/guesthouse (white plaster base,
                                   slate upper gable & steep roof, entry awning, shuttered windows,
                                   hedges/shrubs, wire mesh fence), Energietechnikmuseum & Wasserkraftwerk
                                   bespoke mill ensemble, weir/sluice gates, water ribbon, NVV stop, hillside.
  3. ks083_neue_muehle_west     -- West Neue Muehle settlement, forested hillside behind Neue Muehle
                                   (native tree_*_lod1.glb), Dennhaeuser Str sidewalks/curbs, NVV stop.
  4. ks083_industriepark_nord   -- Werner-Heisenberg-Str / DEG Dach-Fassade-Holz eG, Kasseler Werkstatt
                                   Werk 2, Schlachthof, Bemoflex (polygon footprints + docks + parking),
                                   sidewalks, bus stops, signage.
  5. ks083_metropark_sued       -- Werkakademie, Berufsbildungszentrum, south industrial park + sidewalks.
  6. ks083_metro_nord           -- METRO wholesale full polygon footprint + loading bays, METRO Nord
                                   halls, Kasseler Str / Werner-Heisenberg corridors, sidewalks, trees.
"""
import numpy as _np_preloaded
import PIL as _pil_preloaded
import PIL.Image as _pil_image
import PIL.ImageDraw as _pil_draw
import PIL.ImageFont as _pil_font
Image = _pil_image
ImageDraw = _pil_draw
ImageFont = _pil_font
import math
import os
import sys
from types import SimpleNamespace

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk
from mapkit import MapScene, furniture_de, architecture
from mapkit.architecture import _ensure_ccw_xz, _face_frame, _emit_face_quad, BuildingHandle
from mapkit.terrain_math import smooth_road_edge_y

SECTOR_ID = "KS-083"
SECTOR_TILES = [
    [410, 393], [410, 394], [410, 395],
    [411, 393], [411, 394], [411, 395],
    [412, 393], [412, 394], [412, 395],
    [413, 393], [413, 394], [413, 395],
]


# ==============================================================================
# Geometry helpers
# ==============================================================================

def _poly_area(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        a += x0 * z1 - x1 * z0
    return abs(a) * 0.5


def _pt_in_poly(pt, poly):
    x, z = pt
    n = len(poly)
    inside = False
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        if ((z0 > z) != (z1 > z)) and (x < (x1 - x0) * (z - z0) / (z1 - z0 + 1e-12) + x0):
            inside = not inside
    return inside


def _clean_poly(poly):
    pts = [tuple(map(float, p[:2])) for p in poly]
    if len(pts) > 3 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 0.05:
        pts = pts[:-1]
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 0.05:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 0.05:
        out.pop()
    return out


def _simplify_poly(poly, min_edge=0.5, col_tol=0.12):
    pts = [tuple(map(float, p[:2])) for p in poly]
    if len(pts) > 3 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 0.05:
        pts = pts[:-1]
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 1e-3:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 1e-3:
        out.pop()
    changed = True
    while changed and len(out) > 3:
        changed = False
        n = len(out)
        for i in range(n):
            a = out[(i - 1) % n]
            b = out[i]
            c = out[(i + 1) % n]
            ab = math.hypot(b[0] - a[0], b[1] - a[1])
            bc = math.hypot(c[0] - b[0], c[1] - b[1])
            ac = math.hypot(c[0] - a[0], c[1] - a[1])
            if ab < min_edge or bc < min_edge or ac < 1e-6:
                out.pop(i)
                changed = True
                break
            area2 = abs((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0]))
            if area2 / max(ac, 1e-6) < col_tol:
                out.pop(i)
                changed = True
                break
    return out


def _clip_poly_rect(poly, x0, x1, z0, z1):
    def clip_edge(pts, inside_fn, intersect_fn):
        if not pts:
            return []
        out = []
        prev = pts[-1]
        prev_in = inside_fn(prev)
        for cur in pts:
            cur_in = inside_fn(cur)
            if cur_in:
                if not prev_in:
                    out.append(intersect_fn(prev, cur))
                out.append(cur)
            elif prev_in:
                out.append(intersect_fn(prev, cur))
            prev, prev_in = cur, cur_in
        return out

    pts = _clean_poly(poly)

    def ix_x(p, q, xval):
        t = (xval - p[0]) / (q[0] - p[0] + 1e-12)
        return (xval, p[1] + (q[1] - p[1]) * t)

    def ix_z(p, q, zval):
        t = (zval - p[1]) / (q[1] - p[1] + 1e-12)
        return (p[0] + (q[0] - p[0]) * t, zval)

    pts = clip_edge(pts, lambda p: p[0] >= x0, lambda p, q: ix_x(p, q, x0))
    pts = clip_edge(pts, lambda p: p[0] <= x1, lambda p, q: ix_x(p, q, x1))
    pts = clip_edge(pts, lambda p: p[1] >= z0, lambda p, q: ix_z(p, q, z0))
    pts = clip_edge(pts, lambda p: p[1] <= z1, lambda p, q: ix_z(p, q, z1))
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 0.05:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 0.05:
        out.pop()
    return out


def _ear_clip(pts):
    """Triangulate simple polygon; returns list of (i,j,k) index tuples or None."""
    n = len(pts)
    if n < 3:
        return None
    idx = list(range(n))
    area2 = 0.0
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        area2 += x0 * z1 - x1 * z0
    if area2 < 0:
        idx.reverse()

    def cross(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def in_tri(p, a, b, c):
        d1 = cross(a, b, p)
        d2 = cross(b, c, p)
        d3 = cross(c, a, p)
        neg = (d1 < -1e-9) or (d2 < -1e-9) or (d3 < -1e-9)
        pos = (d1 > 1e-9) or (d2 > 1e-9) or (d3 > 1e-9)
        return not (neg and pos)

    tris = []
    guard = 0
    while len(idx) > 3 and guard < 4000:
        guard += 1
        m = len(idx)
        found = False
        for i in range(m):
            ia, ib, ic = idx[(i - 1) % m], idx[i], idx[(i + 1) % m]
            a, b, c = pts[ia], pts[ib], pts[ic]
            if cross(a, b, c) <= 1e-6:
                continue
            ok = True
            for k in idx:
                if k in (ia, ib, ic):
                    continue
                if in_tri(pts[k], a, b, c):
                    ok = False
                    break
            if ok:
                tris.append((ia, ib, ic))
                idx.pop(i)
                found = True
                break
        if not found:
            return None
    if len(idx) == 3:
        tris.append((idx[0], idx[1], idx[2]))
    return tris


def _obb_from_poly(poly):
    arr = [(float(p[0]), float(p[1])) for p in poly]
    n = len(arr)
    best = None
    for i in range(n):
        dx = arr[(i + 1) % n][0] - arr[i][0]
        dz = arr[(i + 1) % n][1] - arr[i][1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in arr]
        pv = [p[0] * vx + p[1] * vz for p in arr]
        u0, u1 = min(pu), max(pu)
        v0, v1 = min(pv), max(pv)
        lu, lv = u1 - u0, v1 - v0
        area = lu * lv
        if best is None or area < best[0]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = uc * ux + vc * vx
            cz = uc * uz + vc * vz
            if lu >= lv:
                yaw = math.degrees(math.atan2(uz, ux))
                best = (area, cx, cz, lu, lv, yaw)
            else:
                yaw = math.degrees(math.atan2(vz, vx))
                best = (area, cx, cz, lv, lu, yaw)
    return best


def _poly_clear_asphalt(sc, poly, margin=0.28, inset_check=0.25):
    n = len(poly)
    if n < 3 or _poly_area(poly) < 8.0:
        return False
    # Every polygon vertex must be strictly off asphalt
    if any(sc.is_asphalt(p[0], p[1]) for p in poly):
        return False
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    cx = sum(xs) / n
    cz = sum(zs) / n
    if sc.is_asphalt(cx, cz):
        return False
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.05:
            continue
        mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        vx, vz = cx - mx, cz - mz
        vl = math.hypot(vx, vz) or 1.0
        ix, iz = vx / vl, vz / vl
        steps = max(2, int(math.ceil(L / 0.40)))
        for k in range(steps + 1):
            t = k / steps
            ex, ez = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            for off in (margin, 0.0, -inset_check):
                if sc.is_asphalt(ex + ix * off, ez + iz * off):
                    return False
            # Also pull each vertex inward toward centroid to catch clipped corners
            if k == 0:
                vx0, vz0 = cx - x0, cz - z0
                vl0 = math.hypot(vx0, vz0) or 1.0
                if sc.is_asphalt(x0 + vx0 / vl0 * margin, z0 + vz0 / vl0 * margin):
                    return False
    nx = max(2, min(16, int(math.ceil((max(xs) - min(xs)) / 3.5))))
    nz = max(2, min(16, int(math.ceil((max(zs) - min(zs)) / 3.5))))
    for ix_i in range(nx):
        for iz_i in range(nz):
            px = min(xs) + (max(xs) - min(xs)) * (ix_i + 0.5) / nx
            pz = min(zs) + (max(zs) - min(zs)) * (iz_i + 0.5) / nz
            if _pt_in_poly((px, pz), poly) and sc.is_asphalt(px, pz):
                return False
    return True


def _box_clear(sc, x0, x1, z0, z1, margin_m=1.0, step=1.2):
    xa, xb = sorted((x0, x1))
    za, zb = sorted((z0, z1))
    nx = max(2, int(math.ceil((xb - xa + 2 * margin_m) / step)) + 1)
    nz = max(2, int(math.ceil((zb - za + 2 * margin_m) / step)) + 1)
    for ix in range(nx):
        px = (xa - margin_m) + (xb - xa + 2 * margin_m) * ix / (nx - 1)
        for iz in range(nz):
            pz = (za - margin_m) + (zb - za + 2 * margin_m) * iz / (nz - 1)
            if sc.is_asphalt(px, pz):
                return False
    return True


def _poly_clear(sc, pts_xz, width_m=1.0):
    hw = width_m * 0.5
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        steps = max(2, int(math.ceil(L / 1.0)))
        if L > 0.2:
            nx, nz = -(z1 - z0) / L, (x1 - x0) / L
        else:
            nx, nz = 1.0, 0.0
        for k in range(steps + 1):
            t = k / steps
            ex, ez = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            for off in (-hw, 0.0, hw):
                if sc.is_asphalt(ex + nx * off, ez + nz * off):
                    return False
    return True


def _to_local(sc, wx, wy, wz):
    return sc.to_local(wx, wy, wz)


def _add_box_world(sc, x0, x1, y0, y1, z0, z1, mat, uv_scale=None, skip_bottom=False):
    lx0, ly0, lz0 = sc.to_local(x0, y0, z0)
    lx1, ly1, lz1 = sc.to_local(x1, y1, z1)
    pmin = (min(lx0, lx1), min(ly0, ly1), min(lz0, lz1))
    pmax = (max(lx0, lx1), max(ly0, ly1), max(lz0, lz1))
    sc.mesh.add_box_world(pmin, pmax, mat, uv_scale=uv_scale, skip_bottom=skip_bottom)


def _add_quad_world(sc, pts_w, mat, up=False, uv_scale=None):
    locs = [sc.to_local(*p) for p in pts_w]
    if up:
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
        e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            locs = [locs[0], locs[3], locs[2], locs[1]]
    sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], mat, uv_scale=uv_scale)


def _add_tri_world(sc, a, b, c, mat, up=True, uv_scale=None):
    la, lb, lc = sc.to_local(*a), sc.to_local(*b), sc.to_local(*c)
    if up:
        e1 = (lb[0] - la[0], lb[1] - la[1])
        e2 = (lc[0] - la[0], lc[1] - la[1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            lb, lc = lc, lb
    sc.mesh.add_tri_world(la, lb, lc, mat, smooth=False)


def _safe_register_mask(sc, x0, x1, z0, z1, label=None):
    """Register a tight mask only if it does not overlap any mask already in sc.masks."""
    xa, xb = sorted((float(x0), float(x1)))
    za, zb = sorted((float(z0), float(z1)))
    for m in getattr(sc, "masks", []):
        if (min(xb, float(m["maxX"])) - max(xa, float(m["minX"])) > 0.02
                and min(zb, float(m["maxZ"])) - max(za, float(m["minZ"])) > 0.02):
            return None
    return sc.register_mask(xa, xb, za, zb, label=label)


def _add_quad_strip_2sided(sc, a, b, y0_off, y1_off, mat):
    """Cheap double-sided thin rail/post quad between world points a and b (already at y height)."""
    _add_quad_world(sc, [a, b, (b[0], b[1] + y1_off - y0_off, b[2]), (a[0], a[1] + y1_off - y0_off, a[2])], mat, uv_scale=0.8)


def _emit_face_box_world(sc, fr, u0, u1, y0, y1, d0, d1, mat, uv_scale=0.7):
    """3D box projecting from a facade face frame between depths d0..d1 (world quads, outward-normal safe)."""
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]

    def wp(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # 8 corners: front (d0) and back (d1)
    a0 = wp(u0, y0, d0); a1 = wp(u1, y0, d0); a2 = wp(u1, y1, d0); a3 = wp(u0, y1, d0)
    b0 = wp(u0, y0, d1); b1 = wp(u1, y0, d1); b2 = wp(u1, y1, d1); b3 = wp(u0, y1, d1)
    # outer face (at d1)
    _add_quad_world(sc, [b0, b1, b2, b3], mat, uv_scale=uv_scale)
    # inner face (at d0)
    _add_quad_world(sc, [a1, a0, a3, a2], mat, uv_scale=uv_scale)
    # top, bottom, left, right
    _add_quad_world(sc, [b3, b2, a2, a3], mat, up=True, uv_scale=uv_scale)
    _add_quad_world(sc, [b0, b1, a1, a0], mat, up=False, uv_scale=uv_scale)
    _add_quad_world(sc, [b0, b3, a3, a0], mat, uv_scale=uv_scale)
    _add_quad_world(sc, [b1, b2, a2, a1], mat, uv_scale=uv_scale)


def _add_dock_apron(sc, fr, u0, u1, d0, d1, cell=1.5, lift=0.055):
    """Terrain-hugging concrete loading apron + steel dock leveler plate + yellow edge stripes strictly off asphalt."""
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    nu = max(1, int(round((u1 - u0) / cell)))
    nd = max(1, int(round((d1 - d0) / cell)))
    emitted = []
    for iu in range(nu):
        ua = u0 + (u1 - u0) * iu / nu
        ub = u0 + (u1 - u0) * (iu + 1) / nu
        for id_ in range(nd):
            da = d0 + (d1 - d0) * id_ / nd
            db = d0 + (d1 - d0) * (id_ + 1) / nd
            pts = [
                (p0x + ux * ua + nx * da, p0z + uz * ua + nz * da),
                (p0x + ux * ub + nx * da, p0z + uz * ub + nz * da),
                (p0x + ux * ub + nx * db, p0z + uz * ub + nz * db),
                (p0x + ux * ua + nx * db, p0z + uz * ua + nz * db),
            ]
            if any(sc.is_asphalt(p[0], p[1]) for p in pts):
                continue
            ys = [sc.ground_y(p[0], p[1]) + lift for p in pts]
            _add_quad_world(sc, [(pts[0][0], ys[0], pts[0][1]), (pts[1][0], ys[1], pts[1][1]),
                                 (pts[2][0], ys[2], pts[2][1]), (pts[3][0], ys[3], pts[3][1])],
                            "concrete_conc", up=True, uv_scale=0.5)
            emitted.append((ua, ub, da, db))
    # outboard concrete edge skirt down to ground (-0.3m)
    for iu in range(nu):
        ua = u0 + (u1 - u0) * iu / nu
        ub = u0 + (u1 - u0) * (iu + 1) / nu
        pa = (p0x + ux * ua + nx * d1, p0z + uz * ua + nz * d1)
        pb = (p0x + ux * ub + nx * d1, p0z + uz * ub + nz * d1)
        if sc.is_asphalt(pa[0], pa[1]) or sc.is_asphalt(pb[0], pb[1]):
            continue
        ga, gb = sc.ground_y(pa[0], pa[1]), sc.ground_y(pb[0], pb[1])
        _add_quad_world(sc, [(pa[0], ga - 0.30, pa[1]), (pb[0], gb - 0.30, pb[1]),
                             (pb[0], gb + lift, pb[1]), (pa[0], ga + lift, pa[1])], "PowerConcreteDark", uv_scale=0.5)
    if not emitted:
        return
    # Steel dock leveler plate + yellow chevron edge stripes centered near outward lip
    uc0, uc1 = u0 + (u1 - u0) * 0.34, u0 + (u1 - u0) * 0.66
    dl0, dl1 = d0 + (d1 - d0) * 0.35, d0 + (d1 - d0) * 0.88
    lpts = [
        (p0x + ux * uc0 + nx * dl0, p0z + uz * uc0 + nz * dl0),
        (p0x + ux * uc1 + nx * dl0, p0z + uz * uc1 + nz * dl0),
        (p0x + ux * uc1 + nx * dl1, p0z + uz * uc1 + nz * dl1),
        (p0x + ux * uc0 + nx * dl1, p0z + uz * uc0 + nz * dl1),
    ]
    if not any(sc.is_asphalt(p[0], p[1]) for p in lpts):
        ys = [sc.ground_y(p[0], p[1]) + lift + 0.035 for p in lpts]
        _add_quad_world(sc, [(lpts[0][0], ys[0], lpts[0][1]), (lpts[1][0], ys[1], lpts[1][1]),
                             (lpts[2][0], ys[2], lpts[2][1]), (lpts[3][0], ys[3], lpts[3][1])],
                        "PowerLouverDark", up=True, uv_scale=0.6)
    # yellow safety stripes along both outer edges of apron + front lip
    for (ua_s, ub_s, da_s, db_s) in ((u0 + 0.18, u0 + 0.48, d0 + 0.3, d1 - 0.3), (u1 - 0.48, u1 - 0.18, d0 + 0.3, d1 - 0.3)):
        spts = [
            (p0x + ux * ua_s + nx * da_s, p0z + uz * ua_s + nz * da_s),
            (p0x + ux * ub_s + nx * da_s, p0z + uz * ub_s + nz * da_s),
            (p0x + ux * ub_s + nx * db_s, p0z + uz * ub_s + nz * db_s),
            (p0x + ux * ua_s + nx * db_s, p0z + uz * ua_s + nz * db_s),
        ]
        if any(sc.is_asphalt(p[0], p[1]) for p in spts):
            continue
        ys = [sc.ground_y(p[0], p[1]) + lift + 0.018 for p in spts]
        _add_quad_world(sc, [(spts[0][0], ys[0], spts[0][1]), (spts[1][0], ys[1], spts[1][1]),
                             (spts[2][0], ys[2], spts[2][1]), (spts[3][0], ys[3], spts[3][1])],
                        "PowerYellow", up=True, uv_scale=0.7)


def _add_loading_dock(sc, fr, u_c, width=3.4, height=3.5, with_canopy=True, with_apron=True):
    """Industrial recessed loading-dock roller shutter with guide tracks, yellow bumpers, bollards, hood canopy & tiered apron.
    Returns dock metadata dict on success, None on skip."""
    L = float(fr["L"])
    u0, u1 = u_c - width * 0.5, u_c + width * 0.5
    if u0 < 0.6 or u1 > L - 0.6:
        return None
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]

    def wp(u, d):
        return (p0x + ux * u + nx * d, p0z + uz * u + nz * d)

    # ground level just outside the door
    mx, mz = wp(u_c, 0.6)
    if sc.is_asphalt(mx, mz) or sc.is_asphalt(*wp(u0, 0.4)) or sc.is_asphalt(*wp(u1, 0.4)):
        return None
    g_out = sc.ground_y(mx, mz)
    y_d0 = max(float(fr["y_base"]), g_out + 0.16)
    y_d1 = min(float(fr["y_top"]) - 0.42, y_d0 + height)
    if y_d1 - y_d0 < 2.2:
        return None
    # dark inner reveal frame (slightly proud so it reads as a deep recessed opening)
    _emit_face_quad(sc, fr, u0 - 0.30, u1 + 0.30, y_d0 - 0.06, y_d1 + 0.32, 0.030, "PowerLouverDark")
    # steel sectional roller shutter door (GarageDoorSteelDE is emissive-zero compliant)
    _emit_face_quad(sc, fr, u0, u1, y_d0, y_d1, 0.052, "GarageDoorSteelDE")
    # deep dark side shadow reveals (inner jamb strips)
    _emit_face_quad(sc, fr, u0, u0 + 0.16, y_d0, y_d1, 0.066, "PowerLouverDark")
    _emit_face_quad(sc, fr, u1 - 0.16, u1, y_d0, y_d1, 0.066, "PowerLouverDark")
    # horizontal segmented roller ribs across shutter
    n_ribs = max(3, int((y_d1 - y_d0) / 0.78))
    for rk in range(1, n_ribs):
        yr = y_d0 + (y_d1 - y_d0) * rk / n_ribs
        _emit_face_quad(sc, fr, u0 + 0.14, u1 - 0.14, yr - 0.035, yr + 0.035, 0.068, "PowerSteelBlue")
    # galvanized vertical guide tracks both sides
    for ue in (u0 - 0.06, u1 - 0.06):
        _emit_face_quad(sc, fr, ue, ue + 0.12, y_d0 - 0.05, y_d1 + 0.28, 0.078, "PowerSteelLight")
    # top roll-up shutter housing box (3D)
    _emit_face_box_world(sc, fr, u0 - 0.26, u1 + 0.26, y_d1 + 0.26, y_d1 + 0.78, 0.0, 0.36, "PowerSteelBlue", uv_scale=0.5)
    # yellow steel/rubber dock bumpers at both jambs near base (3D boxes)
    for ub0, ub1 in ((u0 - 0.42, u0 - 0.08), (u1 + 0.08, u1 + 0.42)):
        _emit_face_box_world(sc, fr, ub0, ub1, y_d0 + 0.16, y_d0 + 0.78, 0.0, 0.30, "PowerYellow", uv_scale=0.6)
        _emit_face_box_world(sc, fr, ub0, ub1, y_d0 + 0.52, y_d0 + 0.72, 0.28, 0.34, "DockBumperBlack", uv_scale=0.6)
        _emit_face_box_world(sc, fr, ub0, ub1, y_d0 - 0.06, y_d0 + 0.14, 0.0, 0.22, "PowerConcreteDark", uv_scale=0.6)
    # protective yellow bollards flanking the dock bay (grounded off-asphalt)
    for ue in (u0 - 0.66, u1 + 0.66):
        bx, bz = wp(ue, 0.85)
        if _box_clear(sc, bx - 0.16, bx + 0.16, bz - 0.16, bz + 0.16, margin_m=0.10):
            bg = sc.ground_y(bx, bz)
            _add_box_world(sc, bx - 0.085, bx + 0.085, bg - 0.30, bg + 1.12, bz - 0.085, bz + 0.085, "PowerYellow", skip_bottom=True)
            _add_box_world(sc, bx - 0.090, bx + 0.090, bg + 0.78, bg + 0.96, bz - 0.090, bz + 0.090, "DockBumperBlack", skip_bottom=True)
    # corrugated hood canopy projecting outward with steel knee braces
    if with_canopy:
        c_proj = 1.65
        # check canopy ground projection is strictly off asphalt so no low overhang over road
        if not any(sc.is_asphalt(*wp(u, c_proj)) for u in (u0, 0.5 * (u0 + u1), u1)):
            _emit_face_box_world(sc, fr, u0 - 0.28, u1 + 0.28, y_d1 + 0.76, y_d1 + 0.96, 0.0, c_proj, "PowerCorrugated", uv_scale=0.45)
            _emit_face_box_world(sc, fr, u0 - 0.22, u1 + 0.22, y_d1 + 0.70, y_d1 + 0.80, c_proj - 0.10, c_proj + 0.06, "PowerSteelLight", uv_scale=0.5)
            # knee braces
            for ub in (u0 - 0.14, u1 + 0.14):
                pa = wp(ub, 0.05)
                pb = wp(ub, c_proj - 0.15)
                _add_quad_world(sc, [(pa[0], y_d1 - 1.05, pa[1]), (pb[0], y_d1 + 0.72, pb[1]),
                                     (pb[0], y_d1 + 0.86, pb[1]), (pa[0], y_d1 - 0.91, pa[1])],
                                "PowerSteelBlue", uv_scale=0.6)
    # concrete ramp apron & dock leveler apron
    if with_apron:
        _add_dock_apron(sc, fr, u0 - 0.75, u1 + 0.75, 0.16, 3.25, cell=1.45, lift=0.055)
    return {"u_c": round(u_c, 3), "u0": round(u0, 3), "u1": round(u1, 3),
            "width": width, "y_d0": y_d1 - height, "y_d1": y_d1, "y_top_house": y_d1 + 1.04}


def _add_loading_docks_for_hall(sc, pb, eave_y, wall_mat, min_len=26.0, max_faces=2, dock_width=3.4, custom_faces=None):
    """Auto-place recessed loading-dock roller shutters + aprons along clear faces of large flat industrial halls.
    Returns list of placed dock metadata dicts (including face frame + u_c)."""
    if pb is None or not hasattr(pb, "faces"):
        return []
    n_faces = len(pb.faces)
    candidates = []
    if custom_faces:
        for fi in custom_faces:
            fr = pb.faces.get(str(fi))
            if fr is not None and fr["L"] >= 12.0:
                candidates.append(str(fi))
    else:
        for i in range(n_faces):
            fk = str(i)
            fr = pb.faces.get(fk)
            if fr is None:
                continue
            L = float(fr["L"])
            if L < min_len:
                continue
            # sample clearance 0.4..3.1 m outward along face
            steps = max(2, int(L / 2.0))
            ok = 0; tot = 0
            for k in range(steps + 1):
                u = min(L - 0.5, max(0.5, L * k / steps))
                for d in (0.45, 1.6, 2.9):
                    px = fr["p0"][0] + fr["ux"] * u + fr["nx"] * d
                    pz = fr["p0"][1] + fr["uz"] * u + fr["nz"] * d
                    tot += 1
                    if not sc.is_asphalt(px, pz):
                        ok += 1
            if tot > 0 and ok / float(tot) >= 0.70:
                candidates.append((ok / float(tot), L, fk))
        candidates.sort(key=lambda t: -(t[0] * t[1]))
        candidates = [c[2] for c in candidates[:max_faces]]
    placed = []
    for fk in candidates:
        fr = pb.faces.get(str(fk))
        if fr is None:
            continue
        L = float(fr["L"])
        if L < dock_width + 1.4:
            continue
        n_d = max(1, min(4, int(L // 16.0)))
        # spread docks along middle 72% of the face
        span = L * 0.72
        start = 0.5 * (L - span)
        for k in range(n_d):
            u_c = start + span * (k + 0.5) / n_d
            meta = _add_loading_dock(sc, fr, u_c, width=dock_width, height=3.3 if float(eave_y) < 12.0 else 4.1,
                                     with_canopy=True, with_apron=True)
            if meta is not None:
                rec = dict(meta)
                rec["face"] = str(fk)
                rec["fr"] = fr
                rec["L"] = L
                rec["idx"] = k
                placed.append(rec)
    return placed


def _add_sign_quad(sc, cx, cz, y0, y1, width, ux, uz, mat_key):
    """Vertical textured sign panel facing outward normal (nx,nz) = (-uz? no: ux,uz along width, outward = (-uz, ux) rotated?)."""
    # Tangent along sign width: (ux, uz) in world XZ; outward normal = (uz, -ux)?? We'll take explicit orientation:
    nx_o, nz_o = uz, -ux  # right-hand perpendicular; callers pass ux,uz so outward faces desired side
    x0 = cx - ux * width * 0.5
    z0 = cz - uz * width * 0.5
    x1 = cx + ux * width * 0.5
    z1 = cz + uz * width * 0.5
    bl = sc.to_local(x0, y0, z0)
    br = sc.to_local(x1, y0, z1)
    tr = sc.to_local(x1, y1, z1)
    tl = sc.to_local(x0, y1, z0)
    # outward in local coords: world (nx, nz) -> local (nx, -nz)
    onx, ony = nx_o, -nz_o
    e1 = (br[0] - bl[0], br[1] - bl[1], br[2] - bl[2])
    e2 = (tl[0] - bl[0], tl[1] - bl[1], tl[2] - bl[2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    if fnx * onx + fny * ony >= 0.0:
        pts = (bl, br, tr, tl)
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    else:
        pts = (bl, tl, tr, br)
        uvs = [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat_key, uvs=uvs, smooth=False)


def _ensure_custom_atlases(sc: MapScene) -> None:
    """Cycle 4 compact baseline-SOF0 JPEG/PNG atlases: TOR 1-8 bay signs + 3-panel StVO plate atlas."""
    mb = sc.mat_bank
    cache = mb.cache_dir
    # ---- TOR 1..8 loading-bay atlas (4 cols x 2 rows, 1024x192 baseline JPEG) ----
    tor_key = "ShopSign_ks083_tor"
    if tor_key not in mb._proc_files:
        path = os.path.join(cache, "mk_ks083_tor_atlas.jpg")
        if not os.path.exists(path):
            W, H = 1024, 192
            cw, ch = W // 4, H // 2
            im = Image.new("RGB", (W, H), (18, 26, 36))
            dr = ImageDraw.Draw(im)
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 54)
            except Exception:
                font = ImageFont.load_default()
            for k in range(8):
                col = k % 4
                row = k // 4
                x0 = col * cw
                y0 = row * ch
                dr.rectangle([x0 + 4, y0 + 4, x0 + cw - 5, y0 + ch - 5], fill=(16, 24, 34), outline=(246, 192, 22), width=6)
                txt = "TOR %d" % (k + 1)
                bb = dr.textbbox((0, 0), txt, font=font)
                tw, th = bb[2] - bb[0], bb[3] - bb[1]
                dr.text((x0 + (cw - tw) // 2, y0 + (ch - th) // 2 - bb[1]), txt, font=font, fill=(248, 246, 236))
            im.save(path, format="JPEG", quality=88, optimize=True, progressive=False)
        mb._proc_files[tor_key] = path
    # ---- Compact 3-panel StVO plate atlas (288x96 PNG: H, Z274-30, Z283) ----
    stvo_key = "ShopSign_ks083_stvo"
    if stvo_key not in mb._proc_files:
        path = os.path.join(cache, "mk_ks083_stvo_3.png")
        if not os.path.exists(path):
            W, H = 288, 96
            im = Image.new("RGB", (W, H), (236, 236, 232))
            dr = ImageDraw.Draw(im)
            try:
                f_h = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 66)
                f_s = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40)
            except Exception:
                f_h = f_s = ImageFont.load_default()
            # panel 0: blue H stop sign
            dr.rectangle([4, 4, 92, 92], fill=(26, 82, 164), outline=(244, 244, 240), width=4)
            bb = dr.textbbox((0, 0), "H", font=f_h)
            dr.text((48 - (bb[2] - bb[0]) // 2, 48 - (bb[3] - bb[1]) // 2 - bb[1]), "H", font=f_h, fill=(248, 248, 244))
            # panel 1: 30 speed limit
            cx1 = 144
            dr.rectangle([102, 4, 186, 88], fill=(244, 244, 240))
            dr.ellipse([cx1 - 39, 6, cx1 + 39, 84], fill=(244, 244, 240), outline=(206, 26, 22), width=9)
            bb = dr.textbbox((0, 0), "30", font=f_s)
            dr.text((cx1 - (bb[2] - bb[0]) // 2, 46 - (bb[3] - bb[1]) // 2 - bb[1]), "30", font=f_s, fill=(20, 20, 22))
            # panel 2: no stopping (blue disc, red ring + X)
            cx2 = 240
            dr.rectangle([196, 4, 284, 92], fill=(244, 244, 240))
            dr.ellipse([cx2 - 38, 8, cx2 + 38, 84], fill=(26, 82, 164), outline=(206, 26, 22), width=8)
            dr.line([(cx2 - 25, 21), (cx2 + 25, 71)], fill=(206, 26, 22), width=7)
            dr.line([(cx2 - 25, 71), (cx2 + 25, 21)], fill=(206, 26, 22), width=7)
            im.save(path, format="PNG", optimize=True)
        mb._proc_files[stvo_key] = path


BRAND_STYLES = {
    "way/118135333": {"p": "MetroBlue", "s": "PowerYellow", "text": "METRO", "bg": (8, 46, 108), "fg": (255, 208, 24)},
    "way/1313455827": {"p": "DEGGreen", "s": "AccentAmber", "text": "DEG DACH FASSADE HOLZ", "bg": (12, 68, 34), "fg": (248, 242, 224)},
    "Building_DEHE06180000tRLN": {"p": "WerkBlue", "s": "AccentAmber", "text": "KASSELER WERKSTATT WERK 2", "bg": (16, 44, 86), "fg": (246, 247, 250)},
    "Building_DEHE06180000tROJ": {"p": "SchlachRed", "s": "SchlachCream", "text": "SCHLACHTHOF KASSEL", "bg": (108, 22, 18), "fg": (246, 238, 214)},
    "Building_DEHE06180000E8JU": {"p": "BemoBlue", "s": "BemoRed", "text": "BEMOFLEX", "bg": (8, 58, 142), "fg": (246, 247, 250)},
}
BRAND_SIGN_RGB = {st["text"]: (st["bg"], st["fg"]) for st in BRAND_STYLES.values()}


def _register_custom_mats(sc: MapScene) -> None:
    mb = sc.mat_bank
    # Kraftwerk industrial palette
    mb.register_solid_mat("PowerSteelBlue", (0.24, 0.30, 0.36), roughness=0.62, metallic=0.35, spec=0.30)
    mb.register_solid_mat("PowerSteelLight", (0.56, 0.60, 0.63), roughness=0.54, metallic=0.42, spec=0.34)
    mb.register_solid_mat("PowerCorrugated", (0.40, 0.44, 0.48), roughness=0.64, metallic=0.38, spec=0.30)
    mb.register_solid_mat("PowerConcrete", (0.52, 0.53, 0.52), roughness=0.84, metallic=0.0, spec=0.18)
    mb.register_solid_mat("PowerConcreteDark", (0.32, 0.33, 0.34), roughness=0.86, metallic=0.0, spec=0.15)
    mb.register_solid_mat("PowerChimneyRed", (0.58, 0.07, 0.05), roughness=0.58, metallic=0.05, spec=0.28)
    mb.register_solid_mat("PowerChimneyWhite", (0.78, 0.77, 0.74), roughness=0.60, metallic=0.05, spec=0.28)
    mb.register_solid_mat("PowerChimneyGrey", (0.54, 0.54, 0.53), roughness=0.82, metallic=0.0, spec=0.16)
    mb.register_solid_mat("PowerPipeRust", (0.36, 0.20, 0.12), roughness=0.72, metallic=0.25, spec=0.22)
    mb.register_solid_mat("PowerYellow", (0.94, 0.72, 0.035), roughness=0.48, metallic=0.14, spec=0.30)
    mb.register_solid_mat("PowerBeaconRed", (0.85, 0.08, 0.05), roughness=0.35, metallic=0.0, spec=0.45)
    mb.register_solid_mat("PowerLouverDark", (0.11, 0.13, 0.15), roughness=0.58, metallic=0.30, spec=0.30)
    # Neue Muehle / Fulda weir palette
    mb.register_solid_mat("WeirConcrete", (0.48, 0.48, 0.45), roughness=0.88, metallic=0.0, spec=0.15)
    mb.register_solid_mat("WeirFoamWhite", (0.98, 0.98, 0.98), roughness=0.45, metallic=0.0, spec=0.32)
    mb.register_solid_mat("WeirGravelDry", (0.74, 0.71, 0.62), roughness=0.92, metallic=0.0, spec=0.15)
    mb.register_solid_mat("WeirGravelWet", (0.34, 0.32, 0.28), roughness=0.75, metallic=0.0, spec=0.34)
    mb.register_solid_mat("RiprapRockLight", (0.56, 0.55, 0.50), roughness=0.88, metallic=0.0, spec=0.16)
    # NOTE: NO opaque water quads/materials -- Fulda river uses the live DriveSim Sierra Water surface.
    mb.register_solid_mat("MillTimberDark", (0.16, 0.10, 0.06), roughness=0.80, metallic=0.0, spec=0.18)
    mb.register_solid_mat("MillTimberGreen", (0.13, 0.22, 0.15), roughness=0.72, metallic=0.0, spec=0.20)
    mb.register_solid_mat("MillRoofSlate", (0.17, 0.19, 0.21), roughness=0.70, metallic=0.05, spec=0.24)
    mb.register_solid_mat("MillWhitePlaster", (0.93, 0.92, 0.89), roughness=0.82, metallic=0.0, spec=0.18)
    mb.register_solid_mat("MillChimneyBrick", (0.55, 0.24, 0.16), roughness=0.78, metallic=0.0, spec=0.20)
    mb.register_solid_mat("WireFenceBlack", (0.06, 0.065, 0.07), roughness=0.52, metallic=0.55, spec=0.30)
    mb.register_solid_mat("ShrubGreenDark", (0.09, 0.19, 0.08), roughness=0.86, metallic=0.0, spec=0.14)
    # Industrial hall trim
    mb.register_solid_mat("IndHVACLight", (0.62, 0.64, 0.66), roughness=0.50, metallic=0.40, spec=0.35)
    mb.register_solid_mat("IndDockDark", (0.14, 0.15, 0.17), roughness=0.70, metallic=0.20, spec=0.30)
    mb.register_solid_mat("IndDoorGreen", (0.10, 0.29, 0.18), roughness=0.58, metallic=0.15, spec=0.28)
    mb.register_solid_mat("RM_ZebraWhite", (0.93, 0.93, 0.91), roughness=0.78, metallic=0.0, spec=0.20)
    mb.register_solid_mat("RM_PaintLineWhiteDE", (0.93, 0.93, 0.91), roughness=0.78, metallic=0.0, spec=0.20)
    # Cycle 3 additions
    mb.register_solid_mat("MeadowOlive", (0.36, 0.43, 0.23), roughness=0.94, metallic=0.0, spec=0.12)
    mb.register_solid_mat("MeadowDry", (0.50, 0.47, 0.29), roughness=0.93, metallic=0.0, spec=0.12)
    mb.register_solid_mat("CurbJointDark", (0.24, 0.24, 0.23), roughness=0.88, metallic=0.0, spec=0.14)
    mb.register_solid_mat("DockBumperBlack", (0.07, 0.075, 0.08), roughness=0.86, metallic=0.05, spec=0.16)
    mb.register_solid_mat("SlateCourseLight", (0.21, 0.23, 0.26), roughness=0.68, metallic=0.06, spec=0.26)
    mb.register_solid_mat("MillCopperGreen", (0.22, 0.44, 0.35), roughness=0.62, metallic=0.30, spec=0.34)
    mb.register_solid_mat("PowerRoofWalkway", (0.80, 0.83, 0.86), roughness=0.40, metallic=0.44, spec=0.38)
    # Cycle 4 additions: roof contrast, wet forecourt granite, brand fascias, palette-reclaim solids
    mb.register_solid_mat("PowerRoofBitumen", (0.045, 0.050, 0.062), roughness=0.93, metallic=0.0, spec=0.12)
    mb.register_solid_mat("PowerRoofRib", (0.95, 0.96, 0.97), roughness=0.40, metallic=0.46, spec=0.42)
    mb.register_solid_mat("RoofMetalSolidDE", (0.52, 0.55, 0.58), roughness=0.58, metallic=0.38, spec=0.32)
    mb.register_solid_mat("WetGraniteBlockDE", (0.40, 0.41, 0.42), roughness=0.58, metallic=0.04, spec=0.32)
    mb.register_solid_mat("PlasterGreySolidDE", (0.54, 0.56, 0.58), roughness=0.86, metallic=0.0, spec=0.18)
    mb.register_solid_mat("PlasterCreamSolidDE", (0.79, 0.75, 0.65), roughness=0.84, metallic=0.0, spec=0.18)
    mb.register_solid_mat("MetroBlue", (0.012, 0.085, 0.30), roughness=0.48, metallic=0.10, spec=0.30)
    mb.register_solid_mat("DEGGreen", (0.015, 0.20, 0.085), roughness=0.50, metallic=0.08, spec=0.28)
    mb.register_solid_mat("WerkBlue", (0.030, 0.12, 0.30), roughness=0.50, metallic=0.10, spec=0.30)
    mb.register_solid_mat("AccentAmber", (0.86, 0.44, 0.04), roughness=0.52, metallic=0.08, spec=0.28)
    mb.register_solid_mat("SchlachRed", (0.38, 0.055, 0.045), roughness=0.68, metallic=0.04, spec=0.22)
    mb.register_solid_mat("SchlachCream", (0.82, 0.77, 0.64), roughness=0.80, metallic=0.0, spec=0.18)
    mb.register_solid_mat("BemoBlue", (0.030, 0.18, 0.52), roughness=0.48, metallic=0.10, spec=0.32)
    mb.register_solid_mat("BemoRed", (0.68, 0.07, 0.06), roughness=0.52, metallic=0.06, spec=0.28)
    # Delivery vehicles & pallet yard materials (zero texture bytes)
    mb.register_solid_mat("VehWhiteDE", (0.84, 0.85, 0.84), roughness=0.34, metallic=0.18, spec=0.42)
    mb.register_solid_mat("VehBlueDE", (0.05, 0.17, 0.40), roughness=0.34, metallic=0.22, spec=0.44)
    mb.register_solid_mat("VehRedDE", (0.50, 0.06, 0.05), roughness=0.34, metallic=0.18, spec=0.42)
    mb.register_solid_mat("VehGreenDE", (0.06, 0.21, 0.11), roughness=0.34, metallic=0.18, spec=0.42)
    mb.register_solid_mat("VehGreyDE", (0.40, 0.42, 0.44), roughness=0.36, metallic=0.22, spec=0.42)
    mb.register_solid_mat("VehGlassDark", (0.045, 0.065, 0.085), roughness=0.15, metallic=0.35, spec=0.55)
    mb.register_solid_mat("VehHeadlightDE", (0.95, 0.93, 0.80), roughness=0.22, metallic=0.10, spec=0.55)
    mb.register_solid_mat("VehTailRedDE", (0.55, 0.035, 0.025), roughness=0.30, metallic=0.05, spec=0.45)
    mb.register_solid_mat("PalletWoodDE", (0.40, 0.28, 0.16), roughness=0.86, metallic=0.0, spec=0.16)
    mb.register_solid_mat("CardboardDE", (0.56, 0.44, 0.29), roughness=0.90, metallic=0.0, spec=0.14)
    mb.register_solid_mat("WrapWhiteDE", (0.76, 0.78, 0.80), roughness=0.46, metallic=0.06, spec=0.36)
    mb.register_solid_mat("CrateBlueDE", (0.07, 0.19, 0.42), roughness=0.55, metallic=0.04, spec=0.28)
    # Cycle 4 textured cool-grey wet paver variants (diffuse only -> tiny texture payload)
    mb._tex_specs["ForecourtWetGreyDE"] = {
        "diff": "rectangular_paving_diff.jpg", "tint": (0.74, 0.88, 1.08),
        "roughness": 0.60, "metallic": 0.03, "max_dim": 384,
    }
    mb._tex_specs["ForecourtWetGreyDarkDE"] = {
        "diff": "rectangular_paving_diff.jpg", "tint": (0.58, 0.71, 0.90),
        "roughness": 0.56, "metallic": 0.04, "max_dim": 256,
    }
    _ensure_custom_atlases(sc)


def _add_sign_quad_uv(sc, cx, cz, y0, y1, width, ux, uz, mat_key, uv_rect):
    """Sign panel with custom UV sub-rectangle (u0, v0, u1, v1) facing outward along (uz, -ux)."""
    nx_o, nz_o = uz, -ux
    x0 = cx - ux * width * 0.5
    z0 = cz - uz * width * 0.5
    x1 = cx + ux * width * 0.5
    z1 = cz + uz * width * 0.5
    bl = sc.to_local(x0, y0, z0)
    br = sc.to_local(x1, y0, z1)
    tr = sc.to_local(x1, y1, z1)
    tl = sc.to_local(x0, y1, z0)
    onx, ony = nx_o, -nz_o
    e1 = (br[0] - bl[0], br[1] - bl[1], br[2] - bl[2])
    e2 = (tl[0] - bl[0], tl[1] - bl[1], tl[2] - bl[2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    u0, v0, u1, v1 = uv_rect
    base_uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if fnx * onx + fny * ony >= 0.0:
        pts = (bl, br, tr, tl)
        uvs = base_uv
    else:
        pts = (bl, tl, tr, br)
        uvs = [base_uv[0], base_uv[3], base_uv[2], base_uv[1]]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat_key, uvs=uvs, smooth=False)


def _wquad(sc, pts, mat, up=False, exp_c=None, uv_rect=None):
    """Vertical/horizontal quad from world points with auto outward facing (toward/away from exp_c)."""
    lp = [sc.to_local(*p) for p in pts]
    if up:
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1])
        e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            lp = [lp[0], lp[3], lp[2], lp[1]]
    elif exp_c is not None:
        if len(exp_c) == 2:
            ec_y = sum(p[1] for p in pts) / len(pts)
            ec_w = (exp_c[0], ec_y, exp_c[1])
        else:
            ec_w = exp_c
        ec = sc.to_local(*ec_w)
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        qx = sum(p[0] for p in lp) * 0.25 - ec[0]
        qy = sum(p[1] for p in lp) * 0.25 - ec[1]
        qz = sum(p[2] for p in lp) * 0.25 - ec[2]
        if nx * qx + ny * qy + nz * qz < 0.0:
            lp = [lp[3], lp[2], lp[1], lp[0]]
    idxs = [sc.mesh.add_vert(*p) for p in lp]
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    else:
        eu = math.sqrt(sum((lp[1][k] - lp[0][k]) ** 2 for k in range(3))) * 0.5
        ev = math.sqrt(sum((lp[3][k] - lp[0][k]) ** 2 for k in range(3))) * 0.5
        uvs = [(0.0, 0.0), (eu, 0.0), (eu, ev), (0.0, ev)]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _wbox(sc, g, lx0, lx1, ly0, ly1, y0, y1, mat, exp_c=None, skip_bottom=True, uv_rect=None):
    """Oriented box in vehicle local frame g(lx, ly) -> (wx, wz)."""
    c = [(lx0, ly0), (lx1, ly0), (lx1, ly1), (lx0, ly1)]
    pw = [g(a, b) for a, b in c]
    cx = sum(p[0] for p in pw) * 0.25
    cz = sum(p[1] for p in pw) * 0.25
    ec = exp_c if exp_c is not None else (cx, 0.5 * (y0 + y1), cz)
    for i in range(4):
        j = (i + 1) % 4
        a, b = pw[i], pw[j]
        _wquad(sc, [(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])], mat, exp_c=ec, uv_rect=uv_rect)
    _wquad(sc, [(pw[0][0], y1, pw[0][1]), (pw[1][0], y1, pw[1][1]), (pw[2][0], y1, pw[2][1]), (pw[3][0], y1, pw[3][1])], mat, up=True)
    if not skip_bottom:
        _wquad(sc, [(pw[0][0], y0, pw[0][1]), (pw[1][0], y0, pw[1][1]), (pw[2][0], y0, pw[2][1]), (pw[3][0], y0, pw[3][1])], mat, up=True)


def _wheel_truck(sc, g, lx, ly, y_c, r_w, w_w, outward=1.0):
    """8-seg truck wheel (tread quads + outer 8-gon side cap + 6-gon rim). Bottom sits at y_c - r_w."""
    segs = 8
    ly_out = ly + outward * (w_w * 0.5)
    ly_in = ly - outward * (w_w * 0.5)
    outer, inner = [], []
    for k in range(segs):
        ang = math.tau * k / segs + 0.3927
        px = lx + math.cos(ang) * r_w
        py = y_c + math.sin(ang) * r_w
        outer.append(g(px, ly_out))
        inner.append(g(px, ly_in))
    cxw, czw = g(lx, 0.5 * (ly_out + ly_in))
    ec = (cxw, y_c, czw)
    for k in range(segs):
        kn = (k + 1) % segs
        a, b = outer[k], outer[kn]
        c, d = inner[kn], inner[k]
        _wquad(sc, [(a[0], y_c + math.sin(math.tau * k / segs + 0.3927) * r_w, a[1]),
                    (b[0], y_c + math.sin(math.tau * kn / segs + 0.3927) * r_w, b[1]),
                    (c[0], y_c + math.sin(math.tau * kn / segs + 0.3927) * r_w, c[1]),
                    (d[0], y_c + math.sin(math.tau * k / segs + 0.3927) * r_w, d[1])], "DockBumperBlack", exp_c=ec)
    # outer 8-gon side disc
    idxs = []
    for k in range(segs):
        wp = g(lx + math.cos(math.tau * k / segs + 0.3927) * r_w * 0.96, ly_out + outward * 0.02)
        idxs.append(sc.mesh.add_vert(*sc.to_local(wp[0], y_c + math.sin(math.tau * k / segs + 0.3927) * r_w * 0.96, wp[1])))
    sc.mesh.add_face(idxs, "DockBumperBlack", uvs=[(0.0, 0.0)] * segs, smooth=False)
    # 6-gon bright rim disc
    idxs2 = []
    for k in range(6):
        wp = g(lx + math.cos(math.tau * k / 6.0) * r_w * 0.46, ly_out + outward * 0.022)
        idxs2.append(sc.mesh.add_vert(*sc.to_local(wp[0], y_c + math.sin(math.tau * k / 6.0) * r_w * 0.46, wp[1])))
    sc.mesh.add_face(idxs2, "PowerSteelLight", uvs=[(0.0, 0.0)] * 6, smooth=False)


def _add_delivery_truck(sc, wx, wz, fx, fz, body_mat="VehWhiteDE", stripe_mat="MetroBlue", logo_key=None, logo_rect=None):
    """Grounded 7.8 m delivery box truck backed square to a loading dock. Local +X = outward normal (fx,fz)."""
    fl = math.hypot(fx, fz) or 1.0
    fx, fz = fx / fl, fz / fl
    sx, sz = -fz, fx

    def g(lx, ly):
        return (wx + fx * lx + sx * ly, wz + fz * lx + sz * ly)

    # wheel ground samples (rear axle lx=-2.45, front lx=+2.30, half-track 1.04)
    axles = (-2.45, 2.30)
    r_w = 0.47
    wgs = []
    for ax in axles:
        for ly in (-1.04, 1.04):
            p = g(ax, ly)
            wgs.append(sc.ground_y(p[0], p[1]))
    med_g = 0.5 * (sorted(wgs)[1] + sorted(wgs)[2])
    # wheels (outer side = same side as each half-track)
    for ax in axles:
        for ly in (-1.04, 1.04):
            p = g(ax, ly)
            gyw = sc.ground_y(p[0], p[1])
            _wheel_truck(sc, g, ax, ly, gyw + r_w - 0.015, r_w, 0.36 if ax > 0 else 0.50, outward=(1.0 if ly > 0 else -1.0))
    # chassis rails + fuel tank + underrun bars
    _wbox(sc, g, -3.65, 3.60, -0.58, 0.58, med_g + 0.56, med_g + 0.94, "PowerLouverDark")
    _wbox(sc, g, -3.35, -3.15, -1.18, -0.92, med_g + 0.42, med_g + 0.78, "DockBumperBlack")
    _wbox(sc, g, -3.35, -3.15, 0.92, 1.18, med_g + 0.42, med_g + 0.78, "DockBumperBlack")
    _wbox(sc, g, 1.15, 2.05, -1.10, -0.72, med_g + 0.36, med_g + 0.78, "PowerSteelLight")
    # cargo box: 5.8 m long x 2.42 wide x 2.34 high, floor at med_g+0.95
    yc0 = med_g + 0.95
    yc1 = med_g + 3.29
    _wbox(sc, g, -3.86, 1.94, -1.21, 1.21, yc0, yc1, body_mat)
    # waist accent stripe + roof-edge stripe + lower rub rail on both sides
    for ly_s in (-1.226, 1.226):
        _wquad(sc, [(g(-3.80, ly_s)[0], yc0 + 1.82, g(-3.80, ly_s)[1]), (g(1.88, ly_s)[0], yc0 + 1.82, g(1.88, ly_s)[1]),
                    (g(1.88, ly_s)[0], yc0 + 2.14, g(1.88, ly_s)[1]), (g(-3.80, ly_s)[0], yc0 + 2.14, g(-3.80, ly_s)[1])],
                stripe_mat, exp_c=g(0.0, 0.0))
    # rear roll-up door + ribs (lx = -3.87)
    y_d0, y_d1 = yc0 + 0.10, yc1 - 0.12
    _wquad(sc, [(g(-3.875, -1.02)[0], y_d0, g(-3.875, -1.02)[1]), (g(-3.875, 1.02)[0], y_d0, g(-3.875, 1.02)[1]),
                (g(-3.875, 1.02)[0], y_d1, g(-3.875, 1.02)[1]), (g(-3.875, -1.02)[0], y_d1, g(-3.875, -1.02)[1])],
            "PowerSteelLight", exp_c=g(0.0, 0.0))
    for rk in range(1, 6):
        yr = y_d0 + (y_d1 - y_d0) * rk / 6.0
        _wquad(sc, [(g(-3.885, -1.00)[0], yr - 0.035, g(-3.885, -1.00)[1]), (g(-3.885, 1.00)[0], yr - 0.035, g(-3.885, 1.00)[1]),
                    (g(-3.885, 1.00)[0], yr + 0.035, g(-3.885, 1.00)[1]), (g(-3.885, -1.00)[0], yr + 0.035, g(-3.885, -1.00)[1])],
                "PowerSteelBlue", exp_c=g(0.0, 0.0))
    # cab: lx 2.02..3.84, width 2.28
    ycab0 = med_g + 0.72
    ycab1 = med_g + 2.66
    _wbox(sc, g, 2.06, 3.84, -1.13, 1.13, ycab0, ycab1, body_mat)
    # windshield sloped at front (+x)
    _wquad(sc, [(g(3.64, -1.02)[0], ycab1 - 0.02, g(3.64, -1.02)[1]), (g(3.64, 1.02)[0], ycab1 - 0.02, g(3.64, 1.02)[1]),
                (g(3.875, 1.00)[0], ycab1 - 0.85, g(3.875, 1.00)[1]), (g(3.875, -1.00)[0], ycab1 - 0.85, g(3.875, -1.00)[1])],
            "VehGlassDark", exp_c=g(0.0, 0.0))
    # side cab windows
    for ly_s in (-1.142, 1.142):
        _wquad(sc, [(g(2.42, ly_s)[0], ycab0 + 0.85, g(2.42, ly_s)[1]), (g(3.55, ly_s)[0], ycab0 + 0.85, g(3.55, ly_s)[1]),
                    (g(3.55, ly_s)[0], ycab1 - 0.12, g(3.55, ly_s)[1]), (g(2.42, ly_s)[0], ycab1 - 0.12, g(2.42, ly_s)[1])],
                "VehGlassDark", exp_c=g(0.0, 0.0))
    # grille + bumper + headlights
    _wquad(sc, [(g(3.855, -0.62)[0], ycab0 + 0.14, g(3.855, -0.62)[1]), (g(3.855, 0.62)[0], ycab0 + 0.14, g(3.855, 0.62)[1]),
                (g(3.855, 0.62)[0], ycab0 + 0.70, g(3.855, 0.62)[1]), (g(3.855, -0.62)[0], ycab0 + 0.70, g(3.855, -0.62)[1])],
            "PowerLouverDark", exp_c=g(0.0, 0.0))
    _wbox(sc, g, 3.78, 3.94, -1.16, 1.16, med_g + 0.42, med_g + 0.72, "DockBumperBlack")
    # ---- Cycle 5 detailing: mirrors, roof aero spoiler, mudguards, taillights, headlights, plate
    for sy_m in (-1.0, 1.0):
        ly_a = 1.13 * sy_m
        ly_b = 1.43 * sy_m
        _wbox(sc, g, 3.62, 3.70, min(ly_a, ly_b), max(ly_a, ly_b), ycab1 - 0.86, ycab1 - 0.80, "DockBumperBlack")
        _wbox(sc, g, 3.56, 3.68, min(1.32 * sy_m, 1.46 * sy_m), max(1.32 * sy_m, 1.46 * sy_m),
              ycab1 - 1.02, ycab1 - 0.46, "DockBumperBlack")
    # cab roof aero fairing / spoiler
    _wbox(sc, g, 1.95, 2.16, -1.08, 1.08, ycab1, ycab1 + 0.36, body_mat)
    _wbox(sc, g, 2.12, 3.55, -0.92, 0.92, ycab1, ycab1 + 0.16, body_mat)
    # black wheel arch mudguards + rear mudflaps
    for sy_m in (-1.0, 1.0):
        ly0, ly1 = sorted((1.20 * sy_m, 1.36 * sy_m))
        _wbox(sc, g, -3.08, -1.82, ly0, ly1, med_g + r_w * 1.78, med_g + r_w * 1.90, "DockBumperBlack")
        _wbox(sc, g, 1.72, 2.88, ly0, ly1, med_g + r_w * 1.78, med_g + r_w * 1.90, "DockBumperBlack")
        _wbox(sc, g, -3.10, -3.05, ly0, ly1, med_g + 0.30, med_g + r_w * 1.86, "DockBumperBlack")
    # headlights + front indicators
    for sy_h in (-1.0, 1.0):
        a0, a1 = sorted((0.70 * sy_h, 1.06 * sy_h))
        _wquad(sc, [(g(3.868, a0)[0], ycab0 + 0.40, g(3.868, a0)[1]), (g(3.868, a1)[0], ycab0 + 0.40, g(3.868, a1)[1]),
                    (g(3.868, a1)[0], ycab0 + 0.64, g(3.868, a1)[1]), (g(3.868, a0)[0], ycab0 + 0.64, g(3.868, a0)[1])],
                "VehHeadlightDE", exp_c=g(0.0, 0.0))
    # rear taillights + license plate + underrun bar
    for sy_t in (-1.0, 1.0):
        a0, a1 = sorted((0.88 * sy_t, 1.18 * sy_t))
        _wquad(sc, [(g(-3.885, a0)[0], med_g + 0.48, g(-3.885, a0)[1]), (g(-3.885, a1)[0], med_g + 0.48, g(-3.885, a1)[1]),
                    (g(-3.885, a1)[0], med_g + 0.76, g(-3.885, a1)[1]), (g(-3.885, a0)[0], med_g + 0.76, g(-3.885, a0)[1])],
                "VehTailRedDE", exp_c=g(0.0, 0.0))
    _wquad(sc, [(g(-3.885, -0.26)[0], med_g + 0.52, g(-3.885, -0.26)[1]), (g(-3.885, 0.26)[0], med_g + 0.52, g(-3.885, 0.26)[1]),
                (g(-3.885, 0.26)[0], med_g + 0.70, g(-3.885, 0.26)[1]), (g(-3.885, -0.26)[0], med_g + 0.70, g(-3.885, -0.26)[1])],
            "VehWhiteDE", exp_c=g(0.0, 0.0))
    # brand logo panels on both cargo sides
    if logo_key:
        ur = logo_rect if logo_rect is not None else (0.0, 0.0, 1.0, 1.0)
        for side_s in (-1.0, 1.0):
            ly_s = 1.234 * side_s
            cx_l = -0.95
            _wquad(sc, [(g(cx_l - 1.05, ly_s)[0], yc0 + 0.55, g(cx_l - 1.05, ly_s)[1]),
                        (g(cx_l + 1.05, ly_s)[0], yc0 + 0.55, g(cx_l + 1.05, ly_s)[1]),
                        (g(cx_l + 1.05, ly_s)[0], yc0 + 0.96, g(cx_l + 1.05, ly_s)[1]),
                        (g(cx_l - 1.05, ly_s)[0], yc0 + 0.96, g(cx_l - 1.05, ly_s)[1])],
                    logo_key, exp_c=g(0.0, 0.0), uv_rect=ur)


def _add_delivery_van(sc, wx, wz, fx, fz, body_mat="VehWhiteDE", stripe_mat="VehBlueDE", logo_key=None, logo_rect=None):
    """Grounded 5.0 m delivery van backed square to a loading dock. Local +X = outward normal (fx,fz)."""
    fl = math.hypot(fx, fz) or 1.0
    fx, fz = fx / fl, fz / fl
    sx, sz = -fz, fx

    def g(lx, ly):
        return (wx + fx * lx + sx * ly, wz + fz * lx + sz * ly)

    axles = (-1.55, 1.55)
    r_w = 0.34
    wgs = []
    for ax in axles:
        for ly in (-0.86, 0.86):
            p = g(ax, ly)
            wgs.append(sc.ground_y(p[0], p[1]))
    med_g = 0.5 * (sorted(wgs)[1] + sorted(wgs)[2])
    for ax in axles:
        for ly in (-0.86, 0.86):
            p = g(ax, ly)
            gyw = sc.ground_y(p[0], p[1])
            _wheel_truck(sc, g, ax, ly, gyw + r_w - 0.012, r_w, 0.24, outward=(1.0 if ly > 0 else -1.0))
    # main cargo body (lx -2.48..1.45, height 0.36..2.02)
    y0 = med_g + 0.36
    y1 = med_g + 2.02
    _wbox(sc, g, -2.48, 1.45, -0.96, 0.96, y0, y1, body_mat)
    # hood + nose (lx 1.45..2.48, top 1.42)
    _wbox(sc, g, 1.45, 2.46, -0.93, 0.93, y0 + 0.06, med_g + 1.42, body_mat)
    # sloped windshield
    _wquad(sc, [(g(1.45, -0.86)[0], y1 - 0.03, g(1.45, -0.86)[1]), (g(1.45, 0.86)[0], y1 - 0.03, g(1.45, 0.86)[1]),
                (g(1.98, 0.83)[0], med_g + 1.44, g(1.98, 0.83)[1]), (g(1.98, -0.83)[0], med_g + 1.44, g(1.98, -0.83)[1])],
            "VehGlassDark", exp_c=g(0.0, 0.0))
    # cab side windows
    for ly_s in (-0.972, 0.972):
        _wquad(sc, [(g(0.35, ly_s)[0], med_g + 1.14, g(0.35, ly_s)[1]), (g(1.32, ly_s)[0], med_g + 1.14, g(1.32, ly_s)[1]),
                    (g(1.32, ly_s)[0], y1 - 0.08, g(1.32, ly_s)[1]), (g(0.35, ly_s)[0], y1 - 0.08, g(0.35, ly_s)[1])],
                "VehGlassDark", exp_c=g(0.0, 0.0))
    # side accent stripe + rear doors dark seam
    for ly_s in (-0.972, 0.972):
        _wquad(sc, [(g(-2.44, ly_s)[0], y0 + 0.68, g(-2.44, ly_s)[1]), (g(1.36, ly_s)[0], y0 + 0.68, g(1.36, ly_s)[1]),
                    (g(1.36, ly_s)[0], y0 + 0.84, g(1.36, ly_s)[1]), (g(-2.44, ly_s)[0], y0 + 0.84, g(-2.44, ly_s)[1])],
                stripe_mat, exp_c=g(0.0, 0.0))
    # rear doors panel with centre seam (lx=-2.49)
    _wquad(sc, [(g(-2.49, -0.84)[0], y0 + 0.10, g(-2.49, -0.84)[1]), (g(-2.49, -0.03)[0], y0 + 0.10, g(-2.49, -0.03)[1]),
                (g(-2.49, -0.03)[0], y1 - 0.10, g(-2.49, -0.03)[1]), (g(-2.49, -0.84)[0], y1 - 0.10, g(-2.49, -0.84)[1])],
            "PowerSteelLight", exp_c=g(0.0, 0.0))
    _wquad(sc, [(g(-2.49, 0.03)[0], y0 + 0.10, g(-2.49, 0.03)[1]), (g(-2.49, 0.84)[0], y0 + 0.10, g(-2.49, 0.84)[1]),
                (g(-2.49, 0.84)[0], y1 - 0.10, g(-2.49, 0.84)[1]), (g(-2.49, 0.03)[0], y1 - 0.10, g(-2.49, 0.03)[1])],
            "PowerSteelLight", exp_c=g(0.0, 0.0))
    # front grille + bumper
    _wquad(sc, [(g(2.465, -0.50)[0], med_g + 0.72, g(2.465, -0.50)[1]), (g(2.465, 0.50)[0], med_g + 0.72, g(2.465, 0.50)[1]),
                (g(2.465, 0.50)[0], med_g + 1.04, g(2.465, 0.50)[1]), (g(2.465, -0.50)[0], med_g + 1.04, g(2.465, -0.50)[1])],
            "PowerLouverDark", exp_c=g(0.0, 0.0))
    _wbox(sc, g, 2.40, 2.53, -0.95, 0.95, med_g + 0.36, med_g + 0.64, "DockBumperBlack")
    # ---- Cycle 5 van detailing: mirrors, headlights, taillights, plate, roof rails
    for sy_m in (-1.0, 1.0):
        _wbox(sc, g, 1.28, 1.40, min(0.94 * sy_m, 1.22 * sy_m), max(0.94 * sy_m, 1.22 * sy_m),
              med_g + 1.20, med_g + 1.38, "DockBumperBlack")
        a0, a1 = sorted((0.44 * sy_m, 0.78 * sy_m))
        _wquad(sc, [(g(2.475, a0)[0], med_g + 0.86, g(2.475, a0)[1]), (g(2.475, a1)[0], med_g + 0.86, g(2.475, a1)[1]),
                    (g(2.475, a1)[0], med_g + 1.06, g(2.475, a1)[1]), (g(2.475, a0)[0], med_g + 1.06, g(2.475, a0)[1])],
                "VehHeadlightDE", exp_c=g(0.0, 0.0))
        b0, b1 = sorted((0.72 * sy_m, 0.92 * sy_m))
        _wquad(sc, [(g(-2.495, b0)[0], med_g + 0.86, g(-2.495, b0)[1]), (g(-2.495, b1)[0], med_g + 0.86, g(-2.495, b1)[1]),
                    (g(-2.495, b1)[0], med_g + 1.36, g(-2.495, b1)[1]), (g(-2.495, b0)[0], med_g + 1.36, g(-2.495, b0)[1])],
                "VehTailRedDE", exp_c=g(0.0, 0.0))
    _wquad(sc, [(g(-2.495, -0.24)[0], med_g + 0.64, g(-2.495, -0.24)[1]), (g(-2.495, 0.24)[0], med_g + 0.64, g(-2.495, 0.24)[1]),
                (g(-2.495, 0.24)[0], med_g + 0.78, g(-2.495, 0.24)[1]), (g(-2.495, -0.24)[0], med_g + 0.78, g(-2.495, -0.24)[1])],
            "VehWhiteDE", exp_c=g(0.0, 0.0))
    # roof rails along cargo top sides
    for sy_r in (-0.80, 0.80):
        _wbox(sc, g, -2.25, 0.85, sy_r - 0.035, sy_r + 0.035, y1, y1 + 0.06, "PowerSteelLight")
    if logo_key:
        ur = logo_rect if logo_rect is not None else (0.0, 0.0, 1.0, 1.0)
        for side_s in (-1.0, 1.0):
            ly_s = 0.974 * side_s
            cx_l = -0.65
            _wquad(sc, [(g(cx_l - 0.85, ly_s)[0], y0 + 1.02, g(cx_l - 0.85, ly_s)[1]),
                        (g(cx_l + 0.85, ly_s)[0], y0 + 1.02, g(cx_l + 0.85, ly_s)[1]),
                        (g(cx_l + 0.85, ly_s)[0], y0 + 1.36, g(cx_l + 0.85, ly_s)[1]),
                        (g(cx_l - 0.85, ly_s)[0], y0 + 1.36, g(cx_l - 0.85, ly_s)[1])],
                    logo_key, exp_c=g(0.0, 0.0), uv_rect=ur)



def _add_semi_trailer(sc, wx, wz, yaw_deg=0.0, body_mat="VehWhiteDE", stripe_mat="MetroBlue", logo_key=None):
    """Grounded 13.6 m semi-trailer parked on a yard apron (tandem rear axles + landing gear legs)."""
    rad = math.radians(yaw_deg)
    fx, fz = math.cos(rad), -math.sin(rad)
    sx, sz = -fz, fx

    def g(lx, ly):
        return (wx + fx * lx + sx * ly, wz + fz * lx + sz * ly)

    axles = (-4.55, -3.25)
    r_w = 0.50
    wgs = []
    for ax in axles:
        for ly in (-1.02, 1.02):
            p = g(ax, ly)
            wgs.append(sc.ground_y(p[0], p[1]))
    for lx_lg in (4.15,):
        for ly in (-0.92, 0.92):
            p = g(lx_lg, ly)
            wgs.append(sc.ground_y(p[0], p[1]))
    med_g = 0.5 * (sorted(wgs)[2] + sorted(wgs)[3])
    # tandem rear wheels (both axles, 8-seg wheel)
    for ax in axles:
        for ly in (-1.02, 1.02):
            p = g(ax, ly)
            gyw = sc.ground_y(p[0], p[1])
            _wheel_truck(sc, g, ax, ly, gyw + r_w - 0.018, r_w, 0.48, outward=(1.0 if ly > 0 else -1.0))
    # chassis beam + rear underrun + landing gear legs (grounded to their own terrain)
    _wbox(sc, g, -6.6, 6.2, -0.56, 0.56, med_g + 0.82, med_g + 1.12, "PowerLouverDark")
    _wbox(sc, g, -6.72, -6.64, -1.18, 1.18, med_g + 0.42, med_g + 0.70, "DockBumperBlack")
    for ly in (-0.92, 0.92):
        p = g(4.15, ly)
        gly = sc.ground_y(p[0], p[1])
        _wbox(sc, g, 4.02, 4.28, ly - 0.09, ly + 0.09, gly - 0.10, med_g + 1.05, "PowerSteelLight")
        _wbox(sc, g, 3.92, 4.38, ly - 0.16, ly + 0.16, gly - 0.10, gly + 0.05, "DockBumperBlack")
    # black rear mudguards above tandem wheels
    for ly in (-1.02, 1.02):
        a0, a1 = sorted((ly - 0.32, ly + 0.32))
        _wbox(sc, g, -5.25, -2.58, a0, a1, med_g + 0.96, med_g + 1.06, "DockBumperBlack")
        _wbox(sc, g, -5.18, -5.12, a0, a1, med_g + 0.30, med_g + 0.98, "DockBumperBlack")
    # cargo box: 13.6 x 2.56 x 2.80 high, floor at med_g+1.12
    y0 = med_g + 1.12
    y1 = med_g + 3.92
    _wbox(sc, g, -6.80, 6.80, -1.28, 1.28, y0, y1, body_mat)
    # lower aerodynamic side skirts + brand accent band + reflective marker strips
    for side_s in (-1.0, 1.0):
        ly_o = (1.30 + 0.0) * side_s
        # skirt panel between landing gear and tandem
        _wbox(sc, g, -2.50, 3.80, min(1.24 * side_s, 1.31 * side_s), max(1.24 * side_s, 1.31 * side_s),
              med_g + 0.42, y0 + 0.02, "VehGreyDE")
        # accent stripe band
        d = 1.292 * side_s
        _wquad(sc, [(g(-6.74, d)[0], y0 + 1.96, g(-6.74, d)[1]), (g(6.74, d)[0], y0 + 1.96, g(6.74, d)[1]),
                    (g(6.74, d)[0], y0 + 2.26, g(6.74, d)[1]), (g(-6.74, d)[0], y0 + 2.26, g(-6.74, d)[1])],
                stripe_mat, exp_c=g(0.0, 0.0))
        # reflective alternating marker squares along lower rail (white/red)
        for mk in range(6):
            mx = -6.1 + mk * 2.35
            mat_m = "VehWhiteDE" if mk % 2 == 0 else "VehTailRedDE"
            _wquad(sc, [(g(mx - 0.14, d)[0], y0 + 0.14, g(mx - 0.14, d)[1]), (g(mx + 0.14, d)[0], y0 + 0.14, g(mx + 0.14, d)[1]),
                        (g(mx + 0.14, d)[0], y0 + 0.26, g(mx + 0.14, d)[1]), (g(mx - 0.14, d)[0], y0 + 0.26, g(mx - 0.14, d)[1])],
                    mat_m, exp_c=g(0.0, 0.0))
    # rear roll-up door with horizontal ribs + taillights + plate
    yd0, yd1 = y0 + 0.12, y1 - 0.10
    _wquad(sc, [(g(-6.812, -1.12)[0], yd0, g(-6.812, -1.12)[1]), (g(-6.812, 1.12)[0], yd0, g(-6.812, 1.12)[1]),
                (g(-6.812, 1.12)[0], yd1, g(-6.812, 1.12)[1]), (g(-6.812, -1.12)[0], yd1, g(-6.812, -1.12)[1])],
            "PowerSteelLight", exp_c=g(0.0, 0.0))
    for rk in range(1, 8):
        yr = yd0 + (yd1 - yd0) * rk / 8.0
        _wquad(sc, [(g(-6.816, -1.10)[0], yr - 0.035, g(-6.816, -1.10)[1]), (g(-6.816, 1.10)[0], yr - 0.035, g(-6.816, 1.10)[1]),
                    (g(-6.816, 1.10)[0], yr + 0.035, g(-6.816, 1.10)[1]), (g(-6.816, -1.10)[0], yr + 0.035, g(-6.816, -1.10)[1])],
                "PowerSteelBlue", exp_c=g(0.0, 0.0))
    for sy_t in (-1.0, 1.0):
        a0, a1 = sorted((0.94 * sy_t, 1.22 * sy_t))
        _wquad(sc, [(g(-6.79, a0)[0], med_g + 0.48, g(-6.79, a0)[1]), (g(-6.79, a1)[0], med_g + 0.48, g(-6.79, a1)[1]),
                    (g(-6.79, a1)[0], med_g + 0.78, g(-6.79, a1)[1]), (g(-6.79, a0)[0], med_g + 0.78, g(-6.79, a0)[1])],
                "VehTailRedDE", exp_c=g(0.0, 0.0))
    _wquad(sc, [(g(-6.79, -0.28)[0], med_g + 0.50, g(-6.79, -0.28)[1]), (g(-6.79, 0.28)[0], med_g + 0.50, g(-6.79, 0.28)[1]),
                (g(-6.79, 0.28)[0], med_g + 0.68, g(-6.79, 0.28)[1]), (g(-6.79, -0.28)[0], med_g + 0.68, g(-6.79, -0.28)[1])],
            "VehWhiteDE", exp_c=g(0.0, 0.0))
    # amber corner marker lights on front top bulkhead
    for sy_c in (-1.0, 1.0):
        _wbox(sc, g, 6.78, 6.86, min(0.95 * sy_c, 1.18 * sy_c), max(0.95 * sy_c, 1.18 * sy_c),
              y1 - 0.24, y1 - 0.10, "AccentAmber")
    if logo_key:
        for side_s in (-1.0, 1.0):
            d = 1.294 * side_s
            _wquad(sc, [(g(-3.05, d)[0], y0 + 0.80, g(-3.05, d)[1]), (g(0.65, d)[0], y0 + 0.80, g(0.65, d)[1]),
                        (g(0.65, d)[0], y0 + 1.62, g(0.65, d)[1]), (g(-3.05, d)[0], y0 + 1.62, g(-3.05, d)[1])],
                    logo_key, exp_c=g(0.0, 0.0))


def _add_floodlight_mast(sc, wx, wz, yaw_deg=0.0, height=13.5):
    """Yard high-mast floodlight (tapered galvanized pole + crossarm + 3 LED flood heads)."""
    if sc.is_asphalt(wx, wz) or sc.ground_y(wx, wz) <= 137.95:
        return
    gy = sc.ground_y(wx, wz)
    rad = math.radians(yaw_deg)
    fx, fz = math.cos(rad), -math.sin(rad)
    sx, sz = -fz, fx

    def g(lx, ly):
        return (wx + fx * lx + sx * ly, wz + fz * lx + sz * ly)

    # concrete foundation plinth + base flange
    _add_box_world(sc, wx - 0.42, wx + 0.42, gy - 0.35, gy + 0.24, wz - 0.42, wz + 0.42, "concrete_conc", skip_bottom=True)
    _wbox(sc, g, -0.24, 0.24, -0.24, 0.24, gy + 0.24, gy + 0.30, "GalvSteelDE")
    # tapered 3-stage galvanized pole
    for (y_a, y_b, r_a, r_b) in ((0.30, 5.6, 0.15, 0.125), (5.6, 10.0, 0.12, 0.095), (10.0, height, 0.09, 0.065)):
        ya, yb = gy + y_a, gy + y_b
        _wbox(sc, g, -r_a, r_a, -r_a, r_a, ya, ya + 0.06, "GalvSteelDE")
        _wbox(sc, g, -r_b, r_b, -r_b, r_b, ya, yb, "GalvSteelDE")
    # crossarm along local Y + diagonal brace
    top = gy + height
    _wbox(sc, g, -0.07, 0.07, -1.45, 1.45, top - 0.42, top - 0.28, "GalvSteelDE")
    _wbox(sc, g, -0.05, 0.05, -0.72, 0.72, top - 0.95, top - 0.88, "GalvSteelDE")
    # 3 flood heads angled outward (+X)
    for ly_h in (-1.15, 0.0, 1.15):
        _wbox(sc, g, 0.06, 0.34, ly_h - 0.26, ly_h + 0.26, top - 0.60, top - 0.34, "PowerLouverDark")
        _wquad(sc, [(g(0.345, ly_h - 0.24)[0], top - 0.58, g(0.345, ly_h - 0.24)[1]),
                    (g(0.345, ly_h + 0.24)[0], top - 0.58, g(0.345, ly_h + 0.24)[1]),
                    (g(0.345, ly_h + 0.24)[0], top - 0.36, g(0.345, ly_h + 0.24)[1]),
                    (g(0.345, ly_h - 0.24)[0], top - 0.36, g(0.345, ly_h - 0.24)[1])], "VehHeadlightDE", exp_c=g(0.0, 0.0))


def _add_pallet_stack(sc, wx, wz, yaw_deg=0.0, seed=0, style=0):
    """Low-tri palletised goods stack (pallet + cartons / shrink-wrap / blue crates) grounded on terrain."""
    y0 = sc.ground_y(wx, wz) - 0.025
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def g(lx, ly):
        return (wx + lx * ca + ly * sa, wz - lx * sa + ly * ca)

    _wbox(sc, g, -0.62, 0.62, -0.41, 0.41, y0, y0 + 0.15, "PalletWoodDE")
    # 3 skid notches as dark strips on the two long sides (cheap)
    for sx_s in (-0.38, 0.0, 0.38):
        for ly_s in (-0.415, 0.415):
            _wquad(sc, [(g(sx_s - 0.08, ly_s)[0], y0 + 0.015, g(sx_s - 0.08, ly_s)[1]), (g(sx_s + 0.08, ly_s)[0], y0 + 0.015, g(sx_s + 0.08, ly_s)[1]),
                        (g(sx_s + 0.08, ly_s)[0], y0 + 0.105, g(sx_s + 0.08, ly_s)[1]), (g(sx_s - 0.08, ly_s)[0], y0 + 0.105, g(sx_s - 0.08, ly_s)[1])],
                    "PowerLouverDark", exp_c=g(0.0, 0.0))
    yb = y0 + 0.15
    if style % 3 == 0:
        # stacked cartons (2 bottom + 1 top wrapped)
        _wbox(sc, g, -0.58, -0.02, -0.37, 0.37, yb, yb + 0.52, "CardboardDE")
        _wbox(sc, g, 0.02, 0.58, -0.37, 0.37, yb, yb + 0.52, "CardboardDE")
        _wbox(sc, g, -0.48, 0.48, -0.34, 0.34, yb + 0.52, yb + 1.02, "WrapWhiteDE")
    elif style % 3 == 1:
        # single large shrink-wrapped block stack + small upper box
        _wbox(sc, g, -0.56, 0.56, -0.36, 0.36, yb, yb + 0.68, "WrapWhiteDE")
        _wbox(sc, g, -0.52, -0.06, -0.33, 0.33, yb + 0.68, yb + 1.08, "CardboardDE")
        _wbox(sc, g, 0.02, 0.50, -0.33, 0.33, yb + 0.68, yb + 1.04, "CrateBlueDE")
    else:
        # stacked blue beverage crates (3 tiers)
        for k_t in range(3):
            _wbox(sc, g, -0.54, 0.54, -0.36, 0.36, yb + k_t * 0.34, yb + k_t * 0.34 + 0.32,
                  "CrateBlueDE" if k_t % 2 == 0 else "VehBlueDE")


def _add_dumpster(sc, wx, wz, yaw_deg=0.0, length=3.0, width=1.75, height=1.52, mat="PowerSteelBlue", lid_col="PowerConcreteDark"):
    """Grounded German steel waste container (Muellcontainer / skip) with ribbed body, sloped lid,
    side lifting eyes, crane lugs and castor/feet buried -0.25 m (zero levitation)."""
    if sc.is_asphalt(wx, wz) or sc.ground_y(wx, wz) <= 137.95:
        return False
    gy = sc.ground_y(wx, wz)
    rad = math.radians(yaw_deg)
    fx, fz = math.cos(rad), -math.sin(rad)
    sx, sz = -fz, fx

    def g(lx, ly):
        return (wx + fx * lx + sx * ly, wz + fz * lx + sz * ly)

    hl, hw = length * 0.5, width * 0.5
    y0, y1 = gy - 0.25, gy + height
    # main body (slightly tapered in reality -> box + sloped top)
    _wbox(sc, g, -hl, hl, -hw, hw, y0, y1 - 0.16, mat, skip_bottom=True)
    # sloped/top lid lip (proud 4 cm so it catches light)
    _wbox(sc, g, -hl - 0.03, hl + 0.03, -hw - 0.03, hw + 0.03, y1 - 0.16, y1, lid_col, skip_bottom=True)
    # vertical stiffening ribs on both long sides
    for ly_s in (-hw - 0.018, hw + 0.018):
        for rx in (-hl + 0.35, -hl * 0.28, hl * 0.28, hl - 0.35):
            _wquad(sc, [(g(rx - 0.05, ly_s)[0], gy + 0.06, g(rx - 0.05, ly_s)[1]),
                        (g(rx + 0.05, ly_s)[0], gy + 0.06, g(rx + 0.05, ly_s)[1]),
                        (g(rx + 0.05, ly_s)[0], y1 - 0.20, g(rx + 0.05, ly_s)[1]),
                        (g(rx - 0.05, ly_s)[0], y1 - 0.20, g(rx - 0.05, ly_s)[1])],
                    "PowerLouverDark", exp_c=g(0.0, 0.0))
    # front/rear lifting pockets + hazard stripe band
    for ex in (-hl - 0.012, hl + 0.012):
        _wquad(sc, [(g(ex, -hw * 0.72)[0], y1 - 0.62, g(ex, -hw * 0.72)[1]),
                    (g(ex, hw * 0.72)[0], y1 - 0.62, g(ex, hw * 0.72)[1]),
                    (g(ex, hw * 0.72)[0], y1 - 0.46, g(ex, hw * 0.72)[1]),
                    (g(ex, -hw * 0.72)[0], y1 - 0.46, g(ex, -hw * 0.72)[1])],
                "PowerYellow", exp_c=g(0.0, 0.0))
    # four corner crane lugs at top
    for lx_l in (-hl + 0.12, hl - 0.12):
        for ly_l in (-hw + 0.10, hw - 0.10):
            _wbox(sc, g, lx_l - 0.06, lx_l + 0.06, ly_l - 0.05, ly_l + 0.05, y1, y1 + 0.14, "PowerLouverDark", skip_bottom=True)
    # feet / castor blocks
    for lx_f in (-hl + 0.45, hl - 0.45):
        for ly_f in (-hw + 0.25, hw - 0.25):
            _wbox(sc, g, lx_f - 0.10, lx_f + 0.10, ly_f - 0.08, ly_f + 0.08, gy - 0.25, gy + 0.06, "DockBumperBlack", skip_bottom=True)
    return True


def _add_guardrail_de(sc, p0, p1, n_posts=4, height=0.78, mat="GalvSteelDE"):
    """German galvanized W-beam crash barrier (Leitplanke) following terrain, posts buried -0.35 m.
    Caller must pre-verify the line is off-asphalt and nearly flat."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 3.0:
        return False
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    # verify strict lateral off-asphalt + flatness before emitting anything
    for k in range(9):
        t = k / 8.0
        ex, ez = x0 + dx * t, z0 + dz * t
        for lat in (-1.15, -0.55, 0.0, 0.55, 1.15):
            if sc.is_asphalt(ex + vx * lat, ez + vz * lat):
                return False
    ys = [sc.ground_y(x0 + dx * t, z0 + dz * t) for t in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)]
    if max(ys) - min(ys) > 0.24 or min(ys) <= 137.95:
        return False

    def obox(cx, cz, yaw_w, hx, hy, y0, y1, mat_k):
        c, s = math.cos(yaw_w), math.sin(yaw_w)
        # local +X along (c, -s) world XZ (matching _wbox frame); yaw_w = atan2(-uz, ux)
        def gg(lx, ly):
            return (cx + lx * c - ly * s, cz + lx * s + ly * c)
        cs = [(lx, ly) for lx, ly in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]
        pw = [gg(*p) for p in cs]
        ec = (cx, 0.5 * (y0 + y1), cz)
        for i in range(4):
            a, b = pw[i], pw[(i + 1) % 4]
            _wquad(sc, [(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])], mat_k, exp_c=ec)
        _wquad(sc, [(pw[0][0], y1, pw[0][1]), (pw[1][0], y1, pw[1][1]), (pw[2][0], y1, pw[2][1]), (pw[3][0], y1, pw[3][1])], mat_k, up=True)
        _wquad(sc, [(pw[0][0], y0, pw[0][1]), (pw[1][0], y0, pw[1][1]), (pw[2][0], y0, pw[2][1]), (pw[3][0], y0, pw[3][1])], mat_k, up=False)

    yaw_w = math.atan2(uz, ux)
    # posts + spacer blocks
    for k in range(n_posts):
        t = k / float(max(1, n_posts - 1))
        px, pz = x0 + dx * t, z0 + dz * t
        gy = sc.ground_y(px, pz)
        obox(px, pz, yaw_w, 0.06, 0.075, gy - 0.35, gy + height + 0.08, "PowerSteelLight")
    # W-beam rail in 3 facets (lower, center ridge, upper) following terrain
    def y_at(t):
        return sc.ground_y(x0 + dx * t, z0 + dz * t)
    n_seg = max(2, int(round(L / 2.2)))
    for si in range(n_seg):
        ta, tb = si / float(n_seg), (si + 1) / float(n_seg)
        ax_, az_ = x0 + dx * ta, z0 + dz * ta
        bx_, bz_ = x0 + dx * tb, z0 + dz * tb
        aya, byb = y_at(ta), y_at(tb)
        for (dy_e, dy_r, off) in ((-0.24, -0.12, 0.0), (-0.12, 0.0, 0.05), (0.0, 0.11, 0.0)):
            for sgn in (-1.0, 1.0):  # both faces (front & back)
                lat = sgn * (0.015 + off)
                pa = (ax_ + vx * lat, aya + height + dy_e, az_ + vz * lat)
                pb = (bx_ + vx * lat, byb + height + dy_e, bz_ + vz * lat)
                pc = (bx_ + vx * lat, byb + height + dy_r, bz_ + vz * lat)
                pd = (ax_ + vx * lat, aya + height + dy_r, az_ + vz * lat)
                _wquad(sc, [pa, pb, pc, pd], mat, exp_c=((ax_ + bx_) * 0.5 - vx * lat, (aya + byb) * 0.5 + height, (az_ + bz_) * 0.5 - vz * lat))
    return True


def _add_paint_rect(sc, x0, x1, z0, z1, mat="RM_PaintLineWhiteDE", lift=0.018, cell=1.5):
    """Terrain-hugging flat road/yard marking sheet (RM_* decal exempt from road_hits, must stay
    in +0.005..+0.040 m above asphalt and strictly off asphalt for every cell)."""
    xa, xb = sorted((float(x0), float(x1)))
    za, zb = sorted((float(z0), float(z1)))
    if xb - xa < 0.1 or zb - za < 0.1:
        return False
    nu = max(2, int(math.ceil((xb - xa) / cell)))
    nv = max(2, int(math.ceil((zb - za) / cell)))
    # pre-verify: corners, centres and edge midpoints must all be strictly off GM_ASPHALT
    def chk(px, pz):
        return not (sc.is_asphalt(px, pz) or sc.is_asphalt(px + 0.12, pz) or sc.is_asphalt(px - 0.12, pz) or sc.is_asphalt(px, pz + 0.12) or sc.is_asphalt(px, pz - 0.12))
    for iu in range(nu + 1):
        px = xa + (xb - xa) * iu / nu
        for iv in range(nv + 1):
            if not chk(px, za + (zb - za) * iv / nv):
                return False
    for iu in range(nu):
        for iv in range(nv):
            xa0, xa1 = xa + (xb - xa) * iu / nu, xa + (xb - xa) * (iu + 1) / nu
            za0, za1 = za + (zb - za) * iv / nv, za + (zb - za) * (iv + 1) / nv
            if not (chk(0.5 * (xa0 + xa1), 0.5 * (za0 + za1)) and chk(0.5 * (xa0 + xa1), za0) and chk(0.5 * (xa0 + xa1), za1) and chk(xa0, 0.5 * (za0 + za1)) and chk(xa1, 0.5 * (za0 + za1))):
                return False
    for iu in range(nu):
        for iv in range(nv):
            xa0, xa1 = xa + (xb - xa) * iu / nu, xa + (xb - xa) * (iu + 1) / nu
            za0, za1 = za + (zb - za) * iv / nv, za + (zb - za) * (iv + 1) / nv
            corners = [(xa0, za0), (xa1, za0), (xa1, za1), (xa0, za1)]
            ys = [sc.ground_y(cx_, cz_) for cx_, cz_ in corners]
            w3 = [(corners[0][0], ys[0] + lift, corners[0][1]), (corners[1][0], ys[1] + lift, corners[1][1]),
                  (corners[2][0], ys[2] + lift, corners[2][1]), (corners[3][0], ys[3] + lift, corners[3][1])]
            _add_quad_world(sc, w3, mat, up=True, uv_scale=1.0)
    return True


def _add_parked_car_lite(sc, wx, wz, yaw_deg=0.0, style="sedan", body_mat="VehWhiteDE", trim_mat="VehGreyDE", plate_y=None):
    """Grounded compact German passenger car (~185 tris): indexed 4-station sculpted body loft,
    inset THA7 glasshouse with B-pillar strip, roof cap, bumpers, headlights/taillights, mirrors
    and 4 six-segment wheels seated flush on terrain (bottom == local ground_y, zero levitation/sink)."""
    style = str(style).lower()
    if style == "van":
        L, W, H, r_w = 4.85, 1.90, 1.90, 0.35
        belt = 0.96
        stations = [(-2.42, 0.76, 0.30, 0.78), (-1.40, 0.94, 0.22, 1.04), (1.10, 0.94, 0.22, 1.03), (2.40, 0.78, 0.28, 0.74)]
        roof_z = 1.88
        glass_x0, glass_x1 = -2.05, 1.18
        wheel_x = (-1.52, 1.52)
        gh_r0, gh_r1 = 0.08, 0.14
    elif style == "wagon":
        L, W, H, r_w = 4.65, 1.82, 1.50, 0.33
        belt = 0.86
        stations = [(-2.32, 0.72, 0.28, 0.70), (-1.50, 0.89, 0.22, 0.91), (0.95, 0.89, 0.22, 0.92), (2.30, 0.72, 0.28, 0.66)]
        roof_z = 1.48
        glass_x0, glass_x1 = -1.95, 1.20
        wheel_x = (-1.42, 1.44)
        gh_r0, gh_r1 = 0.14, 0.30
    else:
        L, W, H, r_w = 4.45, 1.78, 1.44, 0.32
        belt = 0.84
        stations = [(-2.20, 0.70, 0.28, 0.70), (-1.40, 0.87, 0.22, 0.90), (0.90, 0.88, 0.22, 0.92), (2.18, 0.70, 0.28, 0.64)]
        roof_z = 1.42
        glass_x0, glass_x1 = -1.45, 1.05
        wheel_x = (-1.35, 1.36)
        gh_r0, gh_r1 = 0.22, 0.24

    # per-wheel terrain sampling: ground at the 4 wheel contact points + centre
    a = math.radians(float(yaw_deg))
    ca, sa = math.cos(a), math.sin(a)

    def world(lx, lz):
        # yaw_deg: Blender yaw where +X=East, +Y=North; in world XZ local(lx,lz) -> (wx + lx*ca - lz*sa, wz - (lx*sa + lz*ca))
        return (wx + lx * ca - lz * sa, wz - (lx * sa + lz * ca))

    w_gy = []
    for wxl in wheel_x:
        for wzl in (-W * 0.5 + 0.10, W * 0.5 - 0.10):
            px_, pz_ = world(wxl, wzl)
            w_gy.append(sc.ground_y(px_, pz_))
    gy = max(w_gy) if w_gy else sc.ground_y(wx, wz)
    gy_c = sc.ground_y(wx, wz)
    if gy_c - gy > 0.10:
        gy = gy_c
    yg = gy + 0.004

    def WL(lx, y, lz):
        px_, pz_ = world(lx, lz)
        return sc.to_local(px_, yg + y, pz_)

    loc = {}

    def addv(lx, y, lz):
        p = WL(lx, y, lz)
        idx = sc.mesh.add_vert(*p)
        loc[idx] = p
        return idx

    def face(ids, mat, exp_c=None, up=False, smooth=True, uvs=None):
        ids = list(ids)
        lp = [loc[int(i)] for i in ids]
        flip = False
        if up:
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                flip = True
        elif exp_c is not None:
            ec = WL(*exp_c)
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            qx = sum(p[0] for p in lp) / len(lp) - ec[0]
            qy = sum(p[1] for p in lp) / len(lp) - ec[1]
            qz = sum(p[2] for p in lp) / len(lp) - ec[2]
            if nx_ * qx + ny_ * qy + nz_ * qz < 0.0:
                flip = True
        if flip:
            ids = ids[::-1]
            if uvs is not None:
                uvs = list(uvs)[::-1]
        sc.mesh.add_face(ids, mat, uvs=uvs, smooth=smooth)

    def quad_plain(pts, mat, exp_c):
        lp = [WL(*p) for p in pts]
        ec = WL(*exp_c)
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        ny_ = e1[2] * e2[0] - e1[0] * e2[2]
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        qx = sum(p[0] for p in lp) * 0.25 - ec[0]
        qy = sum(p[1] for p in lp) * 0.25 - ec[1]
        qz = sum(p[2] for p in lp) * 0.25 - ec[2]
        if nx_ * qx + ny_ * qy + nz_ * qz < 0.0:
            lp = [lp[3], lp[2], lp[1], lp[0]]
        idxs = [sc.mesh.add_vert(*p) for p in lp]
        sc.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

    # 1) body loft: 4 stations x 6 shared verts
    rings = []
    for (sx, hw_b, yb, hw_s) in stations:
        rings.append({
            "b_r": addv(sx, yb + 0.02, -hw_b), "b_l": addv(sx, yb + 0.02, hw_b),
            "s_r": addv(sx, belt, -hw_s), "s_l": addv(sx, belt, hw_s),
            "t_r": addv(sx, belt + 0.055, -hw_s * 0.96), "t_l": addv(sx, belt + 0.055, hw_s * 0.96),
        })
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        mid_x = 0.5 * (stations[i][0] + stations[i + 1][0])
        for key_a, key_b in (("b_r", "s_r"), ("s_r", "t_r"), ("b_l", "t_l"), ("t_l", "s_l"), ("t_l", "t_r")):
            face((r0[key_a], r1[key_a], r1[key_b], r0[key_b]), body_mat, exp_c=(mid_x, 0.45, 0.0), smooth=True)
    face((rings[0]["b_r"], rings[0]["s_r"], rings[0]["t_r"], rings[0]["t_l"], rings[0]["s_l"], rings[0]["b_l"]),
         body_mat, exp_c=(stations[0][0] + 0.7, 0.60, 0.0), smooth=True)
    face((rings[-1]["b_r"], rings[-1]["s_r"], rings[-1]["t_r"], rings[-1]["t_l"], rings[-1]["s_l"], rings[-1]["b_l"]),
         body_mat, exp_c=(stations[-1][0] - 0.7, 0.60, 0.0), smooth=True)

    # 2) greenhouse: 4-station indexed loft (THA7WindowAtlasDE glass-only, UVs inside window pane)
    bw = W * 0.5 - 0.13
    wt = bw - 0.10
    span = glass_x1 - glass_x0
    roof_x0 = glass_x0 + span * gh_r0
    roof_x1 = glass_x1 - span * gh_r1
    gh_st = [
        (glass_x0, belt + 0.06, wt),
        (roof_x0, roof_z, wt - 0.015),
        (roof_x1, roof_z - 0.02, wt - 0.015),
        (glass_x1, belt + 0.06, wt),
    ]
    gv = []
    guv_by_id = {}
    gy_span = max(0.08, roof_z - (belt + 0.02))
    for (gx, yt, wth) in gh_st:
        ugx = 0.05 + 0.40 * max(0.0, min(1.0, (gx - glass_x0) / max(0.05, span)))
        row = {}
        for key, yy, zz in (("br", belt + 0.02, -bw), ("bl", belt + 0.02, bw),
                            ("tr", yt, -wth), ("tl", yt, wth)):
            vid = addv(gx, yy, zz)
            row[key] = vid
            vgy = 0.05 + 0.56 * max(0.0, min(1.0, (yy - (belt + 0.02)) / gy_span))
            guv_by_id[vid] = (ugx, vgy)
        gv.append(row)

    def gh_face(keys_ids, exp_c):
        face(keys_ids, "THA7WindowAtlasDE", exp_c=exp_c, smooth=False,
             uvs=[guv_by_id[int(i)] for i in keys_ids])

    for i in range(3):
        x0s = gh_st[i][0]; x1s = gh_st[i + 1][0]
        mx_ = 0.5 * (x0s + x1s)
        gh_face((gv[i]["br"], gv[i + 1]["br"], gv[i + 1]["tr"], gv[i]["tr"]), (mx_, belt + 0.45, -2.0))
        gh_face((gv[i]["bl"], gv[i + 1]["bl"], gv[i + 1]["tl"], gv[i]["tl"]), (mx_, belt + 0.45, 2.0))
    x0s, yt0, _w0 = gh_st[0]
    xr0, yr0, _wr0 = gh_st[1]
    gh_face((gv[0]["tr"], gv[0]["tl"], gv[1]["tl"], gv[1]["tr"]), (0.5 * (x0s + xr0) - 0.6, 0.5 * (yt0 + yr0), 0.0))
    xr1, yr1, _wr1 = gh_st[2]
    x1s, yt1, _w1 = gh_st[3]
    gh_face((gv[2]["tr"], gv[2]["tl"], gv[3]["tl"], gv[3]["tr"]), (0.5 * (x1s + xr1) + 0.6, 0.5 * (yt1 + yr1), 0.0))
    # roof panel
    face((gv[1]["tr"], gv[1]["tl"], gv[2]["tl"], gv[2]["tr"]), body_mat, up=True, smooth=True)
    # B-pillar dark strip both sides
    bx_mid = 0.5 * (roof_x0 + roof_x1) * 0.5
    for sgn in (-1.0, 1.0):
        z_s = sgn * (wt + 0.006)
        quad_plain(((bx_mid - 0.05, belt + 0.12, z_s), (bx_mid + 0.05, belt + 0.12, z_s),
                    (bx_mid + 0.05, roof_z - 0.06, z_s), (bx_mid - 0.05, roof_z - 0.06, z_s)),
                   "DarkMetalFrameDE", (bx_mid, belt + 0.5, 0.0))

    # 3) headlights, taillights, door mirrors
    fx = stations[-1][0] + 0.014
    rx_ = stations[0][0] - 0.014
    yh0, yh1 = belt - 0.30, belt - 0.12
    for sgn in (-1.0, 1.0):
        z0s, z1s = sgn * 0.24, sgn * 0.60
        quad_plain(((fx, yh0, z0s), (fx, yh0, z1s), (fx, yh1, z1s), (fx, yh1, z0s)), "VehHeadlightDE", (fx - 0.6, 0.6, 0.0))
        quad_plain(((rx_, yh0 + 0.03, z0s), (rx_, yh0 + 0.03, z1s), (rx_, yh1 + 0.03, z1s), (rx_, yh1 + 0.03, z0s)),
                   "VehTailRedDE", (rx_ + 0.6, 0.6, 0.0))
    mx_ = glass_x1 - 0.42
    my0, my1 = belt + 0.13, belt + 0.27
    for sgn in (-1.0, 1.0):
        z_b = sgn * (W * 0.5 - 0.02)
        z_o = sgn * (W * 0.5 + 0.20)
        quad_plain(((mx_ - 0.04, my0, z_b), (mx_ + 0.06, my0, z_o), (mx_ + 0.06, my1, z_o), (mx_ - 0.04, my1, z_b)),
                   trim_mat, (mx_, (my0 + my1) * 0.5, sgn * W * 0.30))

    # 4) flush wheels: 6-seg tread + sidewall + alloy rim hex
    for wx_l in wheel_x:
        for wz_l in (-W * 0.5 + 0.08, W * 0.5 - 0.08):
            sgn_o = 1.0 if wz_l > 0 else -1.0
            z_out = wz_l + 0.105 * sgn_o
            z_in = wz_l - 0.105 * sgn_o
            ring_in, ring_out, rim_v = [], [], []
            for k in range(6):
                ang = -math.pi * 0.5 + math.tau * k / 6.0
                px_ = wx_l + math.cos(ang) * r_w
                py_ = math.sin(ang) * r_w + r_w
                ring_in.append(addv(px_, py_, z_in))
                ring_out.append(addv(px_, py_, z_out))
                rim_v.append(addv(wx_l + math.cos(ang) * r_w * 0.58,
                                  math.sin(ang) * r_w * 0.58 + r_w, z_out + 0.012 * sgn_o))
            wc = (wx_l, r_w, wz_l)
            for k in range(6):
                kn = (k + 1) % 6
                face((ring_out[k], ring_out[kn], ring_in[kn], ring_in[k]), "DockBumperBlack", exp_c=wc, smooth=True)
                face((ring_out[k], ring_out[kn], rim_v[kn], rim_v[k]), "DockBumperBlack", exp_c=wc, smooth=True)
            face(rim_v, "PowerSteelLight", exp_c=wc, smooth=False)

    # collision box + prop anchor (telemetry for audit wheel_sink/levitation)
    try:
        sc.prop_anchors.append({
            "kind": f"car_{style}",
            "pos_xz": (round(wx, 2), round(wz, 2)),
            "min_ground_y": round(gy, 3),
            "anchor_y": round(yg, 3),
            "bottom_y": round(yg, 3),
            "embed_m": 0.0,
            "overridden_base": True,
        })
    except Exception:
        pass
    try:
        sc.register_collision_box(
            f"{sc.name}_car_{len(sc.collision_boxes) + 1:02d}", "vehicle",
            wx, wz, L * 0.93, W * 0.90, float(yaw_deg), yg, H,
        )
    except Exception:
        pass
    return (round(wx, 2), round(wz, 2))


def _add_stvo_plate(sc, wx, wz, yaw_deg, panel_idx, height=2.25):
    """Compact German StVO sign plate (H / 30 / no-stopping) on a thin galvanized post; uses 3-panel atlas."""
    wx = float(wx)
    wz = float(wz)
    if sc.is_asphalt(wx, wz):
        return
    gy = sc.ground_y(wx, wz)
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), -math.sin(rad)
    # post: 6-seg cylinder via tiny box-proxy 4-sided prism (12 tris)
    px_top = gy + height + 0.08
    _add_box_world(sc, wx - 0.032, wx + 0.032, gy - 0.32, px_top, wz - 0.032, wz + 0.032, "GalvSteelDE", skip_bottom=True)
    u0 = panel_idx / 3.0
    u1 = (panel_idx + 1) / 3.0
    y0 = gy + height - 0.56
    y1 = gy + height + 0.08
    _add_sign_quad_uv(sc, wx + ux * 0.0, wz + uz * 0.0, y0, y1, 0.62, ux, uz, "ShopSign_ks083_stvo", (u0, 0.0, u1, 1.0))


def _apply_brand_fascia(sc, pb, bid, eave_y, placed_docks):
    """Cycle 4: brand-specific fascia accent bands, prominent logo signage and numbered TOR 1-8 bay panels."""
    st = BRAND_STYLES.get(bid)
    if st is None or pb is None or not hasattr(pb, "faces"):
        return
    if not pb.faces:
        return
    y_base = float(next(iter(pb.faces.values()))["y_base"])
    wall_h = float(eave_y) - y_base
    low_hall = wall_h < 6.0
    key = sc.mat_bank.make_shop_sign_tex(st["text"], bg_rgb=st["bg"], fg_rgb=st["fg"])
    for fk, fr in pb.faces.items():
        L = float(fr["L"])
        if L < 16.0:
            continue
        if low_hall:
            # Low warehouse (Bemoflex, h=4.47 m): slim fascia strip above windows/docks only
            b_hi = eave_y - 0.16
            b_lo = eave_y - 0.96
            _emit_face_quad(sc, fr, 0.0, L, b_lo, b_hi, 0.15, st["p"])
            _emit_face_quad(sc, fr, 0.0, L, b_lo - 0.17, b_lo, 0.165, st["s"])
            if L >= 24.0:
                sw = min(L * 0.38, 10.5)
                sxw = fr["p0"][0] + fr["ux"] * (L * 0.5) + fr["nx"] * 0.21
                szw = fr["p0"][1] + fr["uz"] * (L * 0.5) + fr["nz"] * 0.21
                _add_sign_quad(sc, sxw, szw, b_lo + 0.08, b_hi - 0.08, sw, fr["ux"], fr["uz"], key)
        else:
            # primary fascia band + secondary accent stripes (proud of wall so they read cleanly)
            _emit_face_quad(sc, fr, 0.0, L, eave_y - 2.80, eave_y - 0.48, 0.15, st["p"])
            _emit_face_quad(sc, fr, 0.0, L, eave_y - 3.10, eave_y - 2.80, 0.165, st["s"])
            _emit_face_quad(sc, fr, 0.0, L, eave_y - 0.48, eave_y - 0.28, 0.165, st["s"])
            if L >= 26.0:
                sw = min(L * 0.42, 15.5)
                sxw = fr["p0"][0] + fr["ux"] * (L * 0.5) + fr["nx"] * 0.21
                szw = fr["p0"][1] + fr["uz"] * (L * 0.5) + fr["nz"] * 0.21
                _add_sign_quad(sc, sxw, szw, eave_y - 2.58, eave_y - 0.82, sw, fr["ux"], fr["uz"], key)
    # numbered loading bays: sequential TOR 1..8 per hall
    bay_num = 0
    for dock in placed_docks:
        bay_num += 1
        if bay_num > 8:
            break
        fr = dock["fr"]
        u_c = float(dock["u_c"])
        k_i = bay_num - 1
        col = k_i % 4
        row = k_i // 4
        u0 = col * 0.25
        u1 = u0 + 0.25
        v1 = 1.0 - row * 0.5
        v0 = v1 - 0.5
        if low_hall:
            # mount bay plate on projecting roll-up shutter housing face above the door
            sxw = fr["p0"][0] + fr["ux"] * u_c + fr["nx"] * 0.385
            szw = fr["p0"][1] + fr["uz"] * u_c + fr["nz"] * 0.385
            _add_sign_quad_uv(sc, sxw, szw, dock["y_d1"] + 0.28, dock["y_d1"] + 0.72, 1.70, fr["ux"], fr["uz"],
                              "ShopSign_ks083_tor", (u0, v0, u1, v1))
        else:
            sxw = fr["p0"][0] + fr["ux"] * u_c + fr["nx"] * 0.185
            szw = fr["p0"][1] + fr["uz"] * u_c + fr["nz"] * 0.185
            _add_sign_quad_uv(sc, sxw, szw, eave_y - 2.56, eave_y - 1.96, 2.15, fr["ux"], fr["uz"],
                              "ShopSign_ks083_tor", (u0, v0, u1, v1))


def _dock_vehicle(sc, dock, kind, body_mat="VehWhiteDE", stripe_mat="MetroBlue", logo_key=None, u_shift=0.0):
    fr = dock["fr"]
    u_c = float(dock["u_c"]) + float(u_shift)
    if kind == "truck":
        L_v = 7.8
    else:
        L_v = 5.0
    d_rear = 0.85
    d_c = d_rear + L_v * 0.5
    wx = fr["p0"][0] + fr["ux"] * u_c + fr["nx"] * d_c
    wz = fr["p0"][1] + fr["uz"] * u_c + fr["nz"] * d_c
    fx, fz = fr["nx"], fr["nz"]
    if kind == "truck":
        _add_delivery_truck(sc, wx, wz, fx, fz, body_mat=body_mat, stripe_mat=stripe_mat, logo_key=logo_key)
    else:
        _add_delivery_van(sc, wx, wz, fx, fz, body_mat=body_mat, stripe_mat=stripe_mat, logo_key=logo_key)


def _add_hall_logistics(sc: MapScene, hall_records, docks_by_hall, key):
    """Brand fascia, TOR bay signs, docked box trucks/vans and pallet stacks for the 5 named logistics halls."""
    hall_eave = {bid: eave for (pb, eff, h, eave, bid, nm, wm, rt) in hall_records}
    # ---- brand fascias + TOR bay signage ----
    for bid, docks in docks_by_hall.items():
        if bid not in BRAND_STYLES:
            continue
        pb = None
        for rec in hall_records:
            if rec[4] == bid:
                pb = rec[0]
                break
        _apply_brand_fascia(sc, pb, bid, hall_eave.get(bid, 9.5), docks)

    def _pick_dock(bid, face_s, idx):
        for d in docks_by_hall.get(bid, []):
            if str(d.get("face")) == str(face_s):
                return d
        # fallback by order if face strings differ
        arr = docks_by_hall.get(bid, [])
        return arr[idx] if idx < len(arr) else None

    def _docks_on_face(bid, face_s):
        return [d for d in docks_by_hall.get(bid, []) if str(d.get("face")) == str(face_s)]

    # ---- METRO: 4 box trucks on east face (face2) + 2 on north-west face (face1 dock2/3) ----
    if "way/118135333" in docks_by_hall:
        metro_logo = sc.mat_bank.make_shop_sign_tex("METRO", bg_rgb=(8, 46, 108), fg_rgb=(255, 208, 24))
        for d in docks_by_hall["way/118135333"]:
            fi = int(str(d.get("face")))
            if fi == 2:
                _dock_vehicle(sc, d, "truck", "VehWhiteDE", "MetroBlue", metro_logo)
            elif fi == 1 and d.get("idx") in (2, 3):
                _dock_vehicle(sc, d, "truck", "VehWhiteDE", "MetroBlue", metro_logo)

    # ---- DEG: 1 box truck (face9 dock1) + 3 vans (face9 dock0/2/3) ----
    if "way/1313455827" in docks_by_hall:
        deg_logo = sc.mat_bank.make_shop_sign_tex("DEG DACH FASSADE HOLZ", bg_rgb=(12, 68, 34), fg_rgb=(248, 242, 224))
        for d in docks_by_hall["way/1313455827"]:
            fi = int(str(d.get("face")))
            if fi == 9:
                if d.get("idx") == 1:
                    _dock_vehicle(sc, d, "truck", "VehWhiteDE", "DEGGreen", deg_logo)
                else:
                    _dock_vehicle(sc, d, "van", "VehGreenDE" if d.get("idx") == 2 else "VehWhiteDE", "DEGGreen", deg_logo)

    # ---- Werkstatt: box trucks on faces 15 (dock2), 11 (dock0,2), 6 (dock0,2); vans face11 dock1 & face19 dock0 (-3.0 shift) ----
    if "Building_DEHE06180000tRLN" in docks_by_hall:
        wk_logo = sc.mat_bank.make_shop_sign_tex("KASSELER WERKSTATT WERK 2", bg_rgb=(16, 44, 86), fg_rgb=(246, 247, 250))
        for d in docks_by_hall["Building_DEHE06180000tRLN"]:
            fi = int(str(d.get("face")))
            idx = d.get("idx")
            if (fi == 11 and idx in (0, 2)) or (fi == 6 and idx in (0, 2)):
                _dock_vehicle(sc, d, "truck", "VehWhiteDE" if idx % 2 == 0 else "VehGreyDE", "WerkBlue", wk_logo)
            elif fi == 11 and idx == 1:
                _dock_vehicle(sc, d, "van", "VehGreyDE", "WerkBlue", wk_logo)
            elif fi == 19 and idx == 0:
                _dock_vehicle(sc, d, "van", "VehWhiteDE", "WerkBlue", wk_logo, u_shift=-9.0)

    # ---- Schlachthof: 2 box trucks on face1 dock1 & dock2 ----
    if "Building_DEHE06180000tROJ" in docks_by_hall:
        sl_logo = sc.mat_bank.make_shop_sign_tex("SCHLACHTHOF KASSEL", bg_rgb=(108, 22, 18), fg_rgb=(246, 238, 214))
        for d in docks_by_hall["Building_DEHE06180000tROJ"]:
            fi = int(str(d.get("face")))
            idx = d.get("idx")
            if fi == 1 and idx in (1, 2):
                _dock_vehicle(sc, d, "truck", "VehWhiteDE", "SchlachRed", sl_logo)

    # ---- Bemoflex: 6 delivery vans on face3 & face1 ----
    if "Building_DEHE06180000E8JU" in docks_by_hall:
        bm_logo = sc.mat_bank.make_shop_sign_tex("BEMOFLEX", bg_rgb=(8, 58, 142), fg_rgb=(246, 247, 250))
        for d in docks_by_hall["Building_DEHE06180000E8JU"]:
            fi = int(str(d.get("face")))
            if fi in (3, 1):
                bm = "VehWhiteDE" if d.get("idx") % 2 == 0 else "VehBlueDE"
                _dock_vehicle(sc, d, "van", bm, "BemoRed", bm_logo)

    # ---- pallet stacks placed on verified clear apron gaps beside the docked bays ----
    PALLETS = {
        "metro_nord": [
            (6706.1, -3069.2, 0), (6712.6, -3095.5, 1), (6719.1, -3121.8, 2),
            (6723.5, -3139.4, 0), (6657.0, -3028.4, 1), (6671.3, -3025.2, 2),
        ],
        "industriepark_nord": [
            (6577.1, -2391.1, 0), (6593.2, -2391.7, 1), (6609.3, -2392.4, 2),
            (6520.1, -2585.9, 1), (6534.5, -2585.3, 0),
            (6535.3, -2619.9, 2), (6521.1, -2620.5, 1),
        ],
        "werkstatt_sued": [
            (6600.8, -2737.6, 0), (6612.6, -2743.2, 2), (6588.0, -2783.7, 1),
            (6584.1, -2771.7, 0), (6709.2, -2755.1, 2), (6703.5, -2739.4, 1),
        ],
    }
    for pi, (px, pz, sty) in enumerate(PALLETS.get(key, [])):
        if not _box_clear(sc, px - 0.9, px + 0.9, pz - 0.9, pz + 0.9, margin_m=0.2):
            continue
        gy = sc.ground_y(px, pz)
        if gy < 137.95:
            continue
        _add_pallet_stack(sc, px, pz, yaw_deg=float((pi * 37) % 180), seed=pi + 11, style=sty + pi)

    # ---- Cycle 5: METRO south yard semi-trailer park row + high-mast yard floodlights
    if key == "metro_nord":
        metro_yard_logo = sc.mat_bank.make_shop_sign_tex("METRO", bg_rgb=(8, 46, 108), fg_rgb=(255, 208, 24))
        for ti, (tx, tz, tyaw, tbm, tsm) in enumerate([
            (6654.0, -3240.0, 0.0, "VehWhiteDE", "MetroBlue"),
            (6706.0, -3240.0, 0.0, "VehGreyDE", "MetroBlue"),
            (6730.0, -3240.0, 0.0, "VehWhiteDE", "MetroBlue"),
            (6750.0, -3250.0, 0.0, "VehGreyDE", "MetroBlue"),
        ]):
            if _box_clear(sc, tx - 6.95, tx + 6.95, tz - 1.55, tz + 1.55, margin_m=0.35):
                ring = [sc.ground_y(tx + dx, tz + dz) for dx in (-6.8, 0.0, 6.8) for dz in (-1.2, 0.0, 1.2)]
                if max(ring) - min(ring) <= 0.45 and min(ring) > 137.95:
                    _add_semi_trailer(sc, tx, tz, tyaw, tbm, tsm, metro_yard_logo)
        for mx, mz, myaw in [(6648.0, -3232.0, 180.0), (6678.0, -3222.0, 0.0),
                             (6700.0, -3244.0, 0.0), (6726.0, -3222.0, 180.0)]:
            if _box_clear(sc, mx - 0.55, mx + 0.55, mz - 0.55, mz + 0.55, margin_m=0.40):
                ring = [sc.ground_y(mx + dx, mz + dz) for dx in (-0.5, 0.0, 0.5) for dz in (-0.5, 0.0, 0.5)]
                if max(ring) - min(ring) <= 0.30 and min(ring) > 137.95:
                    _add_floodlight_mast(sc, mx, mz, myaw)


# ==============================================================================
# Polygon building builder (exact footprints + compact windows + safe collision)
# ==============================================================================

class _PolyBld(object):
    def __init__(self, faces):
        self.faces = faces


def _add_poly_building(sc: MapScene, poly_in, h_total, wall_mat, roof_mat,
                       name="poly_bld", floors=None, frame_mat="WhiteFrameDE",
                       add_windows=True, plinth_h=0.65, parapet_h=0.55,
                       hvac=False, skylights=False, collider=True,
                       max_bays_per_face=None, sign_text=None, sign_face=-1):
    poly = _simplify_poly(poly_in)
    if len(poly) < 3 or _poly_area(poly) < 6.0:
        return None
    arr = _ensure_ccw_xz(poly)
    pts = [(float(p[0]), float(p[1])) for p in arr]
    n = len(pts)
    # Grounding
    samp = list(pts) + [(sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)]
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        samp.append((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])))
    gmin = min(sc.ground_y(p[0], p[1]) for p in samp)
    y_base = gmin - 1.8
    plinth_top = gmin + plinth_h
    wall_h = max(2.6, float(h_total) - 0.55)
    if floors is None:
        floors = max(1, min(8, int(round(wall_h / 3.3))))
    eave_y = plinth_top + wall_h
    floors = max(1, min(8, int(floors)))
    floor_h = max(2.6, min(4.2, wall_h / floors))

    faces = {}
    frames = []
    for i in range(n):
        fr = _face_frame(pts[i], pts[(i + 1) % n], plinth_top, eave_y)
        frames.append(fr)
        faces[str(i)] = fr
    pb = _PolyBld(faces)

    # Plinth + walls (outward 0.03 m plinth reveal)
    for i, fr in enumerate(frames):
        if fr["L"] < 0.05:
            continue
        _emit_face_quad(sc, fr, -0.03, fr["L"] + 0.03, y_base, plinth_top, 0.03, "plinth_dark_de")
        _emit_face_quad(sc, fr, 0.0, fr["L"], plinth_top, eave_y, 0.0, wall_mat)

    # Parapet outer + inner + coping + roof deck
    top_y = eave_y + float(parapet_h)
    deck_y = eave_y + 0.16
    inset = 0.28
    for i, fr in enumerate(frames):
        if fr["L"] < 0.05:
            continue
        _emit_face_quad(sc, fr, 0.0, fr["L"], eave_y, top_y, 0.12, wall_mat)
        _emit_face_quad(sc, fr, -inset + 0.02, fr["L"] + inset - 0.02, deck_y, top_y, -inset + 0.02, wall_mat)
    # Coping strips (top ring)
    for i, fr in enumerate(frames):
        if fr["L"] < 0.05:
            continue
        p0 = fr["p0"]
        ux, uz, nx, nz, L = fr["ux"], fr["uz"], fr["nx"], fr["nz"], fr["L"]
        a_out = (p0[0] + nx * 0.13, top_y, p0[1] + nz * 0.13)
        b_out = (p0[0] + ux * L + nx * 0.13, top_y, p0[1] + uz * L + nz * 0.13)
        a_in = (p0[0] - nx * (inset - 0.02), top_y, p0[1] - nz * (inset - 0.02))
        b_in = (p0[0] + ux * L - nx * (inset - 0.02), top_y, p0[1] + uz * L - nz * (inset - 0.02))
        _add_quad_world(sc, [a_out, b_out, b_in, a_in], "granite_de", up=True, uv_scale=0.5)

    # Roof deck ear-clipped triangles (slightly inset using centroid shift)
    cx = sum(p[0] for p in pts) / n
    cz = sum(p[1] for p in pts) / n
    inner_pts = []
    for i, fr in enumerate(frames):
        p0 = fr["p0"]
        # offset inward along this & previous normal by inset
        fr_prev = frames[(i - 1) % n]
        inner_pts.append((
            p0[0] - fr["nx"] * inset - fr_prev["nx"] * inset,
            p0[1] - fr["nz"] * inset - fr_prev["nz"] * inset,
        ))
    tris = _ear_clip(inner_pts)
    if tris is None:
        # fallback fan from centroid
        c3 = (cx, deck_y, cz)
        for i in range(n):
            a = inner_pts[i]
            b = inner_pts[(i + 1) % n]
            _add_tri_world(sc, c3, (a[0], deck_y, a[1]), (b[0], deck_y, b[1]), roof_mat, up=True, uv_scale=0.4)
    else:
        for ia, ib, ic in tris:
            a, b, c = inner_pts[ia], inner_pts[ib], inner_pts[ic]
            _add_tri_world(sc, (a[0], deck_y, a[1]), (b[0], deck_y, b[1]), (c[0], deck_y, c[1]), roof_mat, up=True, uv_scale=0.4)

    # Fascia band under eave
    for fr in frames:
        if fr["L"] < 0.05:
            continue
        _emit_face_quad(sc, fr, 0.0, fr["L"], eave_y - 0.14, eave_y, 0.06, "plinth_dark_de")

    # Compact 6-tri framed windows + 3D sills on all visible faces
    if add_windows:
        wf = 1 if float(h_total) <= 11.0 else 2
        for i, fr in enumerate(frames):
            L = float(fr["L"])
            if L < 14.0:
                continue
            bays = max(1, min(3 if max_bays_per_face is None else max_bays_per_face, int(round(L / 36.0))))
            kbk._emit_compact_facade_windows(sc, pb, str(i), floors=wf, bays=bays,
                                             with_shop_ground=False, frame_mat=frame_mat)

    # Optional roof HVAC / skylights placed strictly inside polygon
    if hvac or skylights:
        bx0 = min(p[0] for p in pts)
        bx1 = max(p[0] for p in pts)
        bz0 = min(p[1] for p in pts)
        bz1 = max(p[1] for p in pts)
        k = 0
        for fx in (0.28, 0.5, 0.72):
            for fz in (0.32, 0.68):
                px = bx0 + (bx1 - bx0) * fx
                pz = bz0 + (bz1 - bz0) * fz
                if not _pt_in_poly((px, pz), pts):
                    continue
                k += 1
                if hvac and k <= 3:
                    _add_box_world(sc, px - 2.2, px + 2.2, deck_y, deck_y + 1.5, pz - 1.6, pz + 1.6, "IndHVACLight", uv_scale=2.0)
                elif skylights and k <= 5:
                    _add_box_world(sc, px - 1.4, px + 1.4, deck_y + 0.16, deck_y + 0.55, pz - 5.0, pz + 5.0, "SpandrelPanelDE", uv_scale=1.5)

    # Optional shop/industrial sign on chosen face
    if sign_text:
        fi = sign_face if 0 <= sign_face < n else max(range(n), key=lambda j: frames[j]["L"])
        fr = frames[fi]
        L = fr["L"]
        sw = min(L * 0.55, max(8.0, min(22.0, len(sign_text) * 0.9)))
        uc = L * 0.5
        sxw = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.16
        szw = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.16
        key = sc.mat_bank.make_shop_sign_tex(sign_text, bg_rgb=BRAND_SIGN_RGB.get(sign_text, ((22, 56, 92), (246, 247, 248)))[0], fg_rgb=BRAND_SIGN_RGB.get(sign_text, ((22, 56, 92), (246, 247, 248)))[1])
        _add_sign_quad(sc, sxw, szw, eave_y - 2.6, eave_y - 0.9, sw, fr["ux"], fr["uz"], key)

    # Safe OBB collision box (3x3 asphalt check identical to verify_scene)
    if collider:
        obb = _obb_from_poly(pts)
        if obb is not None:
            area, ocx, ocz, lu, lv, yaw = obb
            fac = 1.0
            for _ in range(14):
                rad = math.radians(yaw)
                ca, sa = math.cos(rad), math.sin(rad)
                hit = False
                for su in (-0.42, 0.0, 0.42):
                    for sv in (-0.42, 0.0, 0.42):
                        wx = ocx + su * lu * fac * ca - sv * lv * fac * sa
                        wz = ocz + su * lu * fac * sa + sv * lv * fac * ca
                        if sc.is_asphalt(wx, wz):
                            hit = True
                            break
                    if hit:
                        break
                if not hit:
                    break
                fac -= 0.06
            if fac > 0.25:
                sc.register_collision_box(
                    name, "building", ocx, ocz, lu * fac, lv * fac, yaw,
                    gmin, h_total, footprint_xz=pts,
                )
    return pb


def _add_rect_bld(sc: MapScene, corners4, h_total, wall_mat, roof_mat, roof="flat",
                  name="bld", floors=None, frame_mat="WhiteFrameDE", plinth_h=0.65,
                  shop_sign=None):
    """4-corner oriented building via mapkit BuildingHandle (supports gable/hip/flat)."""
    if len(corners4) != 4:
        return _add_poly_building(sc, corners4, h_total, wall_mat, roof_mat, name=name, frame_mat=frame_mat)
    roof_allow = 2.8 if roof in ("gable", "hip") else 0.4
    wall_h = max(3.0, float(h_total) - roof_allow)
    if floors is None:
        floors = max(1, min(8, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.85, wall_h / floors))
    bh = sc.add_building(
        corners4, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
        wall_mat=wall_mat, plinth_h=plinth_h, mask=False, collider=True, name=name,
    )
    if roof in ("gable", "hip", "flat"):
        wf = 1 if float(h_total) <= 11.0 else 2
        for fk in list(bh.faces.keys()):
            if not (isinstance(fk, str) and fk.isdigit()):
                continue
            fr = bh.faces[fk]
            L = float(fr["L"])
            if L < 12.0:
                continue
            if roof == "flat":
                bays = max(1, min(2, int(round(L / 40.0))))
            else:
                bays = max(1, min(2, int(round(L / 12.0))))
            kbk._emit_compact_facade_windows(sc, bh, fk, floors=wf, bays=bays,
                                             with_shop_ground=False, frame_mat=frame_mat)
    if shop_sign:
        fr = bh.faces.get("0")
        if fr:
            L = fr["L"]
            sw = min(L * 0.6, max(8.0, min(20.0, len(shop_sign) * 0.9)))
            uc = L * 0.5
            sxw = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.16
            szw = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.16
            key = sc.mat_bank.make_shop_sign_tex(shop_sign, bg_rgb=BRAND_SIGN_RGB.get(shop_sign, ((22, 56, 92), (246, 247, 248)))[0], fg_rgb=BRAND_SIGN_RGB.get(shop_sign, ((22, 56, 92), (246, 247, 248)))[1])
            _add_sign_quad(sc, sxw, szw, bh.eave_y - 2.4, bh.eave_y - 0.7, sw, fr["ux"], fr["uz"], key)
    return bh


# ==============================================================================
# Kraftwerk Kassel bespoke hero
# ==============================================================================

def _add_banded_tower(sc, wx, wz, segments, segs=18, cap_top=True):
    for seg_i, (y0, y1, r0, r1, mat) in enumerate(segments):
        ring0, ring1 = [], []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            ring0.append(sc.to_local(wx + math.cos(a) * r0, y0, wz + math.sin(a) * r0))
            ring1.append(sc.to_local(wx + math.cos(a) * r1, y1, wz + math.sin(a) * r1))
        for k in range(segs):
            kn = (k + 1) % segs
            sc.mesh.add_quad_auto_uv(ring0[kn], ring0[k], ring1[k], ring1[kn], mat, smooth=True)
        if cap_top and seg_i == len(segments) - 1:
            ctr = sc.to_local(wx, y1, wz)
            for k in range(segs):
                kn = (k + 1) % segs
                sc.mesh.add_tri_world(ring1[kn], ring1[k], ctr, mat)


def _add_solid_tower(sc, wx, wz, y0, y1, r0, r1, mat, segs=16, cap_top=True):
    _add_banded_tower(sc, wx, wz, [(y0, y1, r0, r1, mat)], segs=segs, cap_top=cap_top)


def _add_ring_torus(sc, wx, wz, y_center, r_in, r_out, thickness, mat, segs=20):
    y_bot = y_center - thickness * 0.5
    y_top = y_center + thickness * 0.5

    def pt(a, r, y):
        return sc.to_local(wx + math.cos(a) * r, y, wz + math.sin(a) * r)

    for k in range(segs):
        a0 = 2.0 * math.pi * k / segs
        a1 = 2.0 * math.pi * (k + 1) / segs
        sc.mesh.add_quad_auto_uv(pt(a1, r_out, y_bot), pt(a0, r_out, y_bot), pt(a0, r_out, y_top), pt(a1, r_out, y_top), mat)
        sc.mesh.add_quad_auto_uv(pt(a1, r_out, y_top), pt(a0, r_out, y_top), pt(a0, r_in, y_top), pt(a1, r_in, y_top), mat, force_up=True)
        sc.mesh.add_quad_auto_uv(pt(a0, r_in, y_bot), pt(a0, r_out, y_bot), pt(a1, r_out, y_bot), pt(a1, r_in, y_bot), mat)


def _add_glass_ribbon(sc, a_pt, b_pt, y_rel, h_band, mat="THA7WindowAtlasDE"):
    gy_a = sc.ground_y(a_pt[0], a_pt[1])
    gy_b = sc.ground_y(b_pt[0], b_pt[1])
    ya, yb = gy_a + y_rel, gy_b + y_rel
    q0 = sc.to_local(a_pt[0], ya, a_pt[1])
    q1 = sc.to_local(b_pt[0], yb, b_pt[1])
    q2 = sc.to_local(b_pt[0], yb + h_band, b_pt[1])
    q3 = sc.to_local(a_pt[0], ya + h_band, a_pt[1])
    # choose winding so quad is vertical double-sided; both sides rendered by default materials
    sc.mesh.add_quad_auto_uv(q0, q1, q2, q3, mat, uv_scale=0.35)


def _add_bespoke_kraftwerk(sc: MapScene) -> None:
    # ---- 1. Main 112 m tapered reinforced-concrete chimney at (5796.0, -2864.0)
    cx, cz = 5796.0, -2864.0
    g0 = sc.ground_y(cx, cz)
    chimney_segments = [
        (g0 - 1.5, g0 + 3.4, 4.9, 4.35, "PowerConcreteDark"),
        (g0 + 3.4, g0 + 22.0, 4.35, 3.95, "PowerChimneyGrey"),
        (g0 + 22.0, g0 + 45.0, 3.95, 3.55, "PowerChimneyGrey"),
        (g0 + 45.0, g0 + 75.0, 3.55, 2.75, "PowerChimneyGrey"),
        (g0 + 75.0, g0 + 84.0, 2.75, 2.55, "PowerChimneyWhite"),
        (g0 + 84.0, g0 + 91.0, 2.55, 2.42, "PowerChimneyRed"),
        (g0 + 91.0, g0 + 98.0, 2.42, 2.30, "PowerChimneyWhite"),
        (g0 + 98.0, g0 + 104.5, 2.30, 2.20, "PowerChimneyRed"),
        (g0 + 104.5, g0 + 111.5, 2.20, 2.10, "PowerChimneyWhite"),
        (g0 + 111.5, g0 + 112.0, 2.24, 2.24, "PowerConcreteDark"),
    ]
    _add_banded_tower(sc, cx, cz, chimney_segments, segs=20, cap_top=True)
    _add_box_world(sc, cx - 0.20, cx + 0.20, g0 + 111.9, g0 + 112.5, cz - 0.20, cz + 0.20, "PowerBeaconRed")
    # Concrete collars/rings + maintenance galleries + exterior stair cage
    for ring_y, r in ((45.0, 3.5), (76.0, 3.2), (99.5, 3.0)):
        _add_ring_torus(sc, cx, cz, g0 + ring_y, r - 0.62, r + 0.05, 0.48, "PowerYellow", segs=14)
    # Vertical stair/ladder cage up south side of chimney
    _add_box_world(sc, cx - 0.45, cx + 0.45, g0 + 2.0, g0 + 74.0, cz + 3.4, cz + 4.15, "PowerSteelBlue", uv_scale=0.5)
    # Dark soot band near flue top
    _add_ring_torus(sc, cx, cz, g0 + 111.7, 2.02, 2.28, 0.6, "PowerLouverDark", segs=16)

    # ---- 2. Cylindrical FGD scrubber tower (h=35.4 m, r=8.3 m) at (5845.1, -2910.2)
    sx, sz = 5845.1, -2910.2
    sg = sc.ground_y(sx, sz)
    scrubber_segments = [
        (sg - 1.5, sg + 23.0, 8.4, 7.9, "PowerConcrete"),
        (sg + 23.0, sg + 23.8, 8.25, 8.25, "PowerSteelBlue"),
        (sg + 23.8, sg + 31.5, 7.7, 6.6, "PowerSteelBlue"),
        (sg + 31.5, sg + 35.4, 6.4, 3.2, "PowerConcreteDark"),
    ]
    _add_banded_tower(sc, sx, sz, scrubber_segments, segs=16, cap_top=True)
    _add_ring_torus(sc, sx, sz, sg + 23.4, 7.8, 8.55, 0.7, "PowerYellow", segs=16)
    _add_ring_torus(sc, sx, sz, sg + 30.8, 6.5, 7.25, 0.65, "PowerConcreteDark", segs=16)
    _add_box_world(sc, sx - 0.20, sx + 0.20, sg + 35.3, sg + 35.9, sz - 0.20, sz + 0.20, "PowerBeaconRed")
    for k in range(8):
        ang = k * math.pi / 4.0
        rx = sx + math.cos(ang) * 8.1
        rz = sz + math.sin(ang) * 8.1
        if _box_clear(sc, rx - 0.28, rx + 0.28, rz - 0.28, rz + 0.28, margin_m=0.3):
            _add_box_world(sc, rx - 0.28, rx + 0.28, sg - 1.0, sg + 23.0, rz - 0.28, rz + 0.28, "PowerConcreteDark")

    # ---- 3. Secondary slender steel stack (h=30.6 m) at (5846.9, -2898.7)
    tx, tz = 5846.9, -2898.7
    tg = sc.ground_y(tx, tz)
    stack2_segments = [
        (tg - 1.5, tg + 2.8, 1.5, 1.15, "PowerConcreteDark"),
        (tg + 2.8, tg + 24.5, 1.15, 0.95, "PowerSteelBlue"),
        (tg + 24.5, tg + 27.5, 0.95, 0.95, "PowerChimneyRed"),
        (tg + 27.5, tg + 30.6, 0.95, 0.88, "PowerChimneyWhite"),
    ]
    _add_banded_tower(sc, tx, tz, stack2_segments, segs=14, cap_top=True)
    _add_box_world(sc, tx - 0.15, tx + 0.15, tg + 30.5, tg + 31.0, tz - 0.15, tz + 0.15, "PowerBeaconRed")
    _add_ring_torus(sc, tx, tz, tg + 22.0, 0.9, 1.5, 0.35, "PowerConcreteDark", segs=14)

    # ---- 4. Bespoke Boiler & Turbine House (Fernwaermekraftwerk Kassel, footprint 8052 m^2 polygon, h=25.6 m)
    # Main boiler house sits on maximal inscribed rectangle (68 x 64 m at -40 deg) inside way/527642571
    ang = math.radians(-40.0)
    ux, uz = math.cos(ang), math.sin(ang)
    vx, vz = -uz, ux
    bcx, bcz = 5797.3, -2851.6
    hu, hv = 42.0, 36.0
    c01 = (bcx - ux * hu - vx * hv, bcz - uz * hu - vz * hv)
    c11 = (bcx + ux * hu - vx * hv, bcz + uz * hu - vz * hv)
    c10 = (bcx + ux * hu + vx * hv, bcz + uz * hu + vz * hv)
    c00 = (bcx - ux * hu + vx * hv, bcz - uz * hu + vz * hv)
    corners = [c01, c11, c10, c00]
    # Verify all corners & edge samples are clear of asphalt; shrink if needed
    for _ in range(10):
        if _poly_clear_asphalt(sc, corners, margin=0.2):
            break
        hu *= 0.95
        hv *= 0.95
        c01 = (bcx - ux * hu - vx * hv, bcz - uz * hu - vz * hv)
        c11 = (bcx + ux * hu - vx * hv, bcz + uz * hu - vz * hv)
        c10 = (bcx + ux * hu + vx * hv, bcz + uz * hu + vz * hv)
        c00 = (bcx - ux * hu + vx * hv, bcz - uz * hu + vz * hv)
        corners = [c01, c11, c10, c00]

    gb = min(sc.ground_y(p[0], p[1]) for p in corners)
    H_BOILER = 25.6
    y0_b = gb - 1.5
    y_pl = gb + 0.8
    y_top = gb + H_BOILER
    # Four faces of boiler house (ensure CCW)
    arr = _ensure_ccw_xz(corners)
    bpts = [(float(p[0]), float(p[1])) for p in arr]
    bframes = []
    for i in range(4):
        fr = _face_frame(bpts[i], bpts[(i + 1) % 4], y_pl, y_top)
        bframes.append(fr)
        # Plinth
        _emit_face_quad(sc, fr, -0.05, fr["L"] + 0.05, y0_b, y_pl, 0.05, "PowerConcreteDark")
        # Lower concrete/concrete-block base 0..8m
        _emit_face_quad(sc, fr, 0.0, fr["L"], y_pl, gb + 8.2, 0.0, "PowerConcrete")
        # Mid corrugated metal cladding band 8.2..17.5m
        _emit_face_quad(sc, fr, 0.0, fr["L"], gb + 8.2, gb + 17.5, 0.02, "PowerCorrugated")
        # Upper steel-blue band 17.5..24.2m
        _emit_face_quad(sc, fr, 0.0, fr["L"], gb + 17.5, gb + 24.2, 0.02, "PowerSteelBlue")
        # Top parapet concrete band
        _emit_face_quad(sc, fr, -0.04, fr["L"] + 0.04, gb + 24.2, y_top, 0.04, "PowerConcreteDark")
        # Horizontal cladding rib bands (3D trim strips) at 8.2, 12.8, 17.5, 21.0, 24.2
        for band_y in (8.2, 12.8, 17.5, 21.0, 24.2):
            _emit_face_quad(sc, fr, 0.0, fr["L"], gb + band_y - 0.18, gb + band_y + 0.18, 0.14, "PowerSteelLight")
        # Vertical structural pilasters every ~11.5m
        n_p = max(2, int(round(fr["L"] / 11.5)))
        for k in range(n_p + 1):
            u_c = min(fr["L"] - 0.5, max(0.5, k * fr["L"] / n_p))
            _emit_face_quad(sc, fr, u_c - 0.45, u_c + 0.45, y_pl, gb + 24.2, 0.20, "PowerConcrete")
        # Large louvered turbine ventilation strips at 18.2..23.4 m on each face
        n_lou = max(1, int(fr["L"] / 17.0))
        for k in range(n_lou):
            u0 = (k + 0.5) * fr["L"] / n_lou - 3.0
            u1 = u0 + 6.0
            if u1 > fr["L"] - 1.2:
                continue
            # Dark frame + 5 horizontal louver slats + central glass strip
            _emit_face_quad(sc, fr, u0 - 0.22, u1 + 0.22, gb + 18.0, gb + 23.5, 0.24, "PowerLouverDark")
            for sl in range(5):
                sy = gb + 18.4 + sl * 0.95
                _emit_face_quad(sc, fr, u0, u1, sy, sy + 0.55, 0.34, "PowerSteelLight")
            _emit_face_quad(sc, fr, u0 + 0.4, u1 - 0.4, gb + 20.4, gb + 21.6, 0.28, "THA7WindowAtlasDE")
        # Ground-floor large sliding industrial doors + high-bay ribbon windows 3.4..7.6m
        n_rib = max(2, int(round(fr["L"] / 13.0)))
        for k in range(n_rib):
            u0 = (k + 0.5) * fr["L"] / n_rib - 2.0
            u1 = u0 + 4.0
            if u1 > fr["L"] - 1.0:
                continue
            _emit_face_quad(sc, fr, u0 - 0.15, u1 + 0.15, gb + 3.2, gb + 7.4, 0.16, "PowerLouverDark")
            _emit_face_quad(sc, fr, u0, u1, gb + 3.4, gb + 7.1, 0.20, "THA7WindowAtlasDE")
            # mullion bar
            _emit_face_quad(sc, fr, 0.5 * (u0 + u1) - 0.08, 0.5 * (u0 + u1) + 0.08, gb + 3.4, gb + 7.1, 0.23, "PowerSteelLight")
        # Second-level ribbon windows 13.6..16.4m
        for k in range(n_lou):
            u0 = (k + 0.5) * fr["L"] / n_lou - 2.4
            u1 = u0 + 4.8
            if u1 > fr["L"] - 1.2:
                continue
            _emit_face_quad(sc, fr, u0 - 0.15, u1 + 0.15, gb + 13.6, gb + 16.4, 0.16, "PowerLouverDark")
            _emit_face_quad(sc, fr, u0, u1, gb + 13.85, gb + 16.15, 0.20, "THA7WindowAtlasDE")

    # Boiler house roof: deck + parapet + condensers + duct trusses + roof vents
    fr0 = bframes[0]
    # roof deck polygon (flat dark bitumen membrane for crisp contrast vs bright galvanized walkways)
    _add_quad_world(sc, [(p[0], y_top + 0.05, p[1]) for p in bpts], "PowerRoofBitumen", up=True, uv_scale=0.3)
    # Roof air-cooled condensers (large banks) + louvered housings (6 banks on enlarged roof)
    for fu, fv, Lc, Wc, Hc in [(-0.44, -0.34, 11.5, 7.2, 3.4), (0.44, -0.34, 11.5, 7.2, 3.4),
                               (-0.44, 0.36, 11.5, 7.2, 3.4), (0.44, 0.36, 11.5, 7.2, 3.4),
                               (0.0, -0.38, 10.0, 6.0, 2.9), (0.0, 0.40, 10.0, 6.0, 2.9)]:
        px = bcx + ux * (hu * fu) + vx * (hv * fv)
        pz = bcz + uz * (hu * fu) + vz * (hv * fv)
        if not _pt_in_poly((px, pz), bpts):
            continue
        # build oriented box aligned with boiler house axes via world quads
        def obox(xc, zc, lx, lz, yb, yt, mat):
            ax, az = ux, uz
            bx, bz = vx, vz
            p = [
                (xc - ax * lx * 0.5 - bx * lz * 0.5, zc - az * lx * 0.5 - bz * lz * 0.5),
                (xc + ax * lx * 0.5 - bx * lz * 0.5, zc + az * lx * 0.5 - bz * lz * 0.5),
                (xc + ax * lx * 0.5 + bx * lz * 0.5, zc + az * lx * 0.5 + bz * lz * 0.5),
                (xc - ax * lx * 0.5 + bx * lz * 0.5, zc - az * lx * 0.5 + bz * lz * 0.5),
            ]
            for i in range(4):
                a, b = p[i], p[(i + 1) % 4]
                _add_quad_world(sc, [(a[0], yb, a[1]), (b[0], yb, b[1]), (b[0], yt, b[1]), (a[0], yt, a[1])], mat, uv_scale=0.5)
            _add_quad_world(sc, [(p[0][0], yt, p[0][1]), (p[1][0], yt, p[1][1]), (p[2][0], yt, p[2][1]), (p[3][0], yt, p[3][1])], "IndHVACLight", up=True, uv_scale=0.5)
            # top fan ring / vents
            _add_quad_world(sc, [(xc - ax * lx * 0.32 - bx * lz * 0.32, yt + 0.25, zc - az * lx * 0.32 - bz * lz * 0.32),
                                 (xc + ax * lx * 0.32 - bx * lz * 0.32, yt + 0.25, zc + az * lx * 0.32 - bz * lz * 0.32),
                                 (xc + ax * lx * 0.32 + bx * lz * 0.32, yt + 0.25, zc + az * lx * 0.32 + bz * lz * 0.32),
                                 (xc - ax * lx * 0.32 + bx * lz * 0.32, yt + 0.25, zc - az * lx * 0.32 + bz * lz * 0.32)],
                            "PowerLouverDark", up=True, uv_scale=0.5)
        obox(px, pz, Lc, Wc, y_top, y_top + Hc, "PowerConcrete")
        obox(px, pz, Lc * 0.86, Wc * 0.86, y_top + Hc, y_top + Hc + 0.55, "PowerSteelLight")

    # Roof duct trusses running between condensers and chimney/scrubber side
    for fu in (-0.28, 0.0, 0.28):
        px = bcx + ux * (hu * fu)
        pz = bcz + uz * (hu * fu)
        if not _pt_in_poly((px, pz), bpts):
            continue
        # long duct box along v axis
        def obox2(xc, zc, lx, lz, yb, yt, mat):
            p = [
                (xc - ux * lx * 0.5 - vx * lz * 0.5, zc - uz * lx * 0.5 - vz * lz * 0.5),
                (xc + ux * lx * 0.5 - vx * lz * 0.5, zc + uz * lx * 0.5 - vz * lz * 0.5),
                (xc + ux * lx * 0.5 + vx * lz * 0.5, zc + uz * lx * 0.5 + vz * lz * 0.5),
                (xc - ux * lx * 0.5 + vx * lz * 0.5, zc - uz * lx * 0.5 + vz * lz * 0.5),
            ]
            for i in range(4):
                a, b = p[i], p[(i + 1) % 4]
                _add_quad_world(sc, [(a[0], yb, a[1]), (b[0], yb, b[1]), (b[0], yt, b[1]), (a[0], yt, a[1])], mat, uv_scale=0.5)
            _add_quad_world(sc, [(p[0][0], yt, p[0][1]), (p[1][0], yt, p[1][1]), (p[2][0], yt, p[2][1]), (p[3][0], yt, p[3][1])], mat, up=True, uv_scale=0.5)
        obox2(px, pz, 2.2, 44.0, y_top + 5.8, y_top + 7.4, "PowerPipeRust")
        for sv in (-14.0, -4.5, 4.5, 14.0):
            tx2 = px + vx * sv
            tz2 = pz + vz * sv
            obox2(tx2, tz2, 2.8, 0.5, y_top, y_top + 6.0, "PowerSteelBlue")

    # Roof exhaust/flue gas duct towers and boiler vent stacks (visible plant silhouette)
    for fu, fv, r_h, mat in [(-0.16, -0.10, 6.2, "PowerSteelLight"), (-0.16, 0.08, 6.2, "PowerSteelLight"),
                             (0.22, -0.06, 4.6, "PowerConcreteDark"), (0.22, 0.12, 4.6, "PowerConcreteDark")]:
        px = bcx + ux * (hu * fu) + vx * (hv * fv)
        pz = bcz + uz * (hu * fu) + vz * (hv * fv)
        if not _pt_in_poly((px, pz), bpts):
            continue
        _add_box_world(sc, px - 0.85, px + 0.85, y_top, y_top + r_h, pz - 0.85, pz + 0.85, mat, uv_scale=0.5)
        _add_box_world(sc, px - 1.02, px + 1.02, y_top + r_h, y_top + r_h + 0.35, pz - 1.02, pz + 1.02, "PowerLouverDark", uv_scale=0.5)
        _add_box_world(sc, px - 0.22, px + 0.22, y_top + r_h + 0.35, y_top + r_h + 0.62, pz - 0.22, pz + 0.22, "PowerBeaconRed")

    # ---- Cycle 3: Industrial boiler-house roofscape (walkways, safety railings, access hatches, insulated pipe runs, skylight louvers)
    y_rw = y_top + 0.10
    def rw_pt(fu, fv):
        return (bcx + ux * (hu * fu) + vx * (hv * fv), bcz + uz * (hu * fu) + vz * (hv * fv))

    def rw_strip(u0, v0, u1, v1, mat, yb, yt):
        p0 = rw_pt(u0, v0); p1 = rw_pt(u1, v0); p2 = rw_pt(u1, v1); p3 = rw_pt(u0, v1)
        _add_quad_world(sc, [(p0[0], yt, p0[1]), (p1[0], yt, p1[1]), (p2[0], yt, p2[1]), (p3[0], yt, p3[1])], mat, up=True, uv_scale=0.6)
        if yt - yb > 0.05:
            for a, b in ((p0, p1), (p1, p2), (p2, p3), (p3, p0)):
                _add_quad_world(sc, [(a[0], yb, a[1]), (b[0], yb, b[1]), (b[0], yt, b[1]), (a[0], yt, a[1])], mat, uv_scale=0.6)

    # Perimeter maintenance walkway loop (3.2 m wide bright galvanized steel channels hugging the parapet)
    ou = (hu - 0.70) / hu
    ov = (hv - 0.70) / hv
    iu = (hu - 0.70 - 3.2) / hu
    iv = (hv - 0.70 - 3.2) / hv
    en_u, en_v = ou, ov
    rw_strip(-ou, iv, ou, ov, "PowerRoofWalkway", y_top + 0.05, y_rw)
    rw_strip(-ou, -ov, ou, -iv, "PowerRoofWalkway", y_top + 0.05, y_rw)
    rw_strip(-ou, -iv, -iu, iv, "PowerRoofWalkway", y_top + 0.05, y_rw)
    rw_strip(iu, -iv, ou, iv, "PowerRoofWalkway", y_top + 0.05, y_rw)
    # Cross walkways threading the 26 m condenser banks (3.0 m wide aisles along v at u=+-0.215 and along u at v=0)
    rw_strip(-0.233, -iv, -0.197, iv, "PowerRoofWalkway", y_top + 0.05, y_rw)
    rw_strip(0.197, -iv, 0.233, iv, "PowerRoofWalkway", y_top + 0.05, y_rw)
    rw_strip(-iu, -0.018, iu, 0.018, "PowerRoofWalkway", y_top + 0.05, y_rw)
    # Cycle 5: bright yellow painted safety kerb strips along outer edge of perimeter walkways (pops at 1.3 km)
    yu_e = 0.80 / hu
    yv_e = 0.80 / hv
    rw_strip(-ou, ov - yv_e, ou, ov, "PowerYellow", y_rw, y_rw + 0.035)
    rw_strip(-ou, -ov, ou, -ov + yv_e, "PowerYellow", y_rw, y_rw + 0.035)
    rw_strip(-ou, -ov + yv_e, -ou + yu_e, ov - yv_e, "PowerYellow", y_rw, y_rw + 0.035)
    rw_strip(ou - yu_e, -ov + yv_e, ou, ov - yv_e, "PowerYellow", y_rw, y_rw + 0.035)
    # bright corrugated anti-slip center rib strips along walkways for distant readability
    for (u_a, u_b) in ((-ou + 0.012, ou - 0.012),):
        for vv in (ov - 0.045, -ov + 0.02):
            rw_strip(u_a, vv, u_b, vv + 0.032, "PowerRoofRib", y_rw, y_rw + 0.050)
        for uu in (-ou + 0.02, ou - 0.045):
            rw_strip(uu, -ov + 0.045, uu + 0.032, ov - 0.045, "PowerRoofRib", y_rw, y_rw + 0.050)

    # Yellow steel safety perimeter railing along outer edge of walkway (posts + top/mid rails)
    rail_v = en_v - 0.02
    rail_u = en_u - 0.02
    rail_h = 1.32
    def rw_rail_run(fu0, fv0, fu1, fv1, n_seg=8):
        for k in range(n_seg + 1):
            t = k / n_seg
            fu = fu0 + (fu1 - fu0) * t
            fv = fv0 + (fv1 - fv0) * t
            px, pz = rw_pt(fu, fv)
            _add_box_world(sc, px - 0.085, px + 0.085, y_rw, y_rw + rail_h, pz - 0.085, pz + 0.085, "PowerYellow", skip_bottom=True)
        for rh in (0.62, rail_h):
            a = rw_pt(fu0, fv0); b = rw_pt(fu1, fv1)
            _add_quad_world(sc, [(a[0], y_rw + rh, a[1]), (b[0], y_rw + rh, b[1]),
                                 (b[0], y_rw + rh + 0.13, b[1]), (a[0], y_rw + rh + 0.13, a[1])], "PowerYellow", uv_scale=0.7)
    rw_rail_run(-rail_u, rail_v, rail_u, rail_v, 10)
    rw_rail_run(-rail_u, -rail_v, rail_u, -rail_v, 10)
    rw_rail_run(-rail_u, -rail_v, -rail_u, rail_v, 8)
    rw_rail_run(rail_u, -rail_v, rail_u, rail_v, 8)

    # Roof access hatches / penthouses (3 raised steel-clad housings with sloped lids & door)
    for fu, fv, lwu, lwv, hht in [(-0.72, 0.10, 6.2, 4.6, 2.35), (0.72, -0.10, 6.2, 4.6, 2.35), (0.0, 0.72, 5.2, 4.2, 1.85)]:
        px, pz = rw_pt(fu, fv)
        if not _pt_in_poly((px, pz), bpts):
            continue
        # Build oriented penthouse parallelepiped
        p = [
            (px - ux * lwu * 0.5 - vx * lwv * 0.5, pz - uz * lwu * 0.5 - vz * lwv * 0.5),
            (px + ux * lwu * 0.5 - vx * lwv * 0.5, pz + uz * lwu * 0.5 - vz * lwv * 0.5),
            (px + ux * lwu * 0.5 + vx * lwv * 0.5, pz + uz * lwu * 0.5 + vz * lwv * 0.5),
            (px - ux * lwu * 0.5 + vx * lwv * 0.5, pz - uz * lwu * 0.5 + vz * lwv * 0.5),
        ]
        for i in range(4):
            a, b = p[i], p[(i + 1) % 4]
            _add_quad_world(sc, [(a[0], y_top + 0.05, a[1]), (b[0], y_top + 0.05, b[1]),
                                 (b[0], y_top + hht, b[1]), (a[0], y_top + hht, a[1])], "PowerCorrugated", uv_scale=0.5)
        # Sloped steel cap overhang
        ov = 0.35
        cap = [
            (px - ux * (lwu * 0.5 + ov) - vx * (lwv * 0.5 + ov), pz - uz * (lwu * 0.5 + ov) - vz * (lwv * 0.5 + ov)),
            (px + ux * (lwu * 0.5 + ov) - vx * (lwv * 0.5 + ov), pz + uz * (lwu * 0.5 + ov) - vz * (lwv * 0.5 + ov)),
            (px + ux * (lwu * 0.5 + ov) + vx * (lwv * 0.5 + ov), pz + uz * (lwu * 0.5 + ov) + vz * (lwv * 0.5 + ov)),
            (px - ux * (lwu * 0.5 + ov) + vx * (lwv * 0.5 + ov), pz - uz * (lwu * 0.5 + ov) + vz * (lwv * 0.5 + ov)),
        ]
        _add_quad_world(sc, [(cap[0][0], y_top + hht + 0.42, cap[0][1]), (cap[1][0], y_top + hht + 0.42, cap[1][1]),
                             (cap[2][0], y_top + hht + 0.15, cap[2][1]), (cap[3][0], y_top + hht + 0.15, cap[3][1])],
                        "PowerSteelLight", up=True, uv_scale=0.5)
        # Access door on outward face
        _add_quad_world(sc, [(cap[0][0], y_top + hht + 0.42, cap[0][1]), (cap[3][0], y_top + hht + 0.15, cap[3][1]),
                             (cap[3][0], y_top + hht - 0.12, cap[3][1]), (cap[0][0], y_top + hht - 0.08, cap[0][1])],
                        "PowerCorrugated", uv_scale=0.5)
        # flange strip
        _add_quad_world(sc, [(cap[1][0], y_top + hht + 0.42, cap[1][1]), (cap[2][0], y_top + hht + 0.15, cap[2][1]),
                             (cap[2][0], y_top + hht - 0.12, cap[2][1]), (cap[1][0], y_top + hht - 0.08, cap[1][1])],
                        "PowerSteelLight", uv_scale=0.5)

    # Insulated pipe runs along the two cross aisles (white lagging with rust flange rings & support saddles)
    def rw_pipe_run(fu0, fv0, fu1, fv1, rad=0.42, y_pipe=1.15):
        a = rw_pt(fu0, fv0); b = rw_pt(fu1, fv1)
        dx, dz = b[0] - a[0], b[1] - a[1]
        L_p = math.hypot(dx, dz)
        if L_p < 1.0:
            return
        px_n, pz_n = -dz / L_p * rad, dx / L_p * rad
        y0p, y1p = y_rw + y_pipe, y_rw + y_pipe + rad * 2.0
        # twin wide strips = cylindrical-look pipe lagging (4-sided box approx via top + 2 sides)
        _add_quad_world(sc, [(a[0] + px_n, y1p, a[1] + pz_n), (b[0] + px_n, y1p, b[1] + pz_n),
                             (b[0] - px_n, y1p, b[1] - pz_n), (a[0] - px_n, y1p, a[1] - pz_n)],
                        "PowerChimneyWhite", up=True, uv_scale=0.6)
        for sgn in (-1, 1):
            ox, oz = px_n * sgn, pz_n * sgn
            _add_quad_world(sc, [(a[0] + ox, y_rw + y_pipe * 0.62, a[1] + oz), (b[0] + ox, y_rw + y_pipe * 0.62, b[1] + oz),
                                 (b[0] + ox, y1p, b[1] + oz), (a[0] + ox, y1p, a[1] + oz)], "PowerChimneyWhite", uv_scale=0.6)
        # flange rings every ~12 m + steel saddle supports down to walkway
        n_fl = max(2, int(round(L_p / 12.0)))
        for k in range(n_fl + 1):
            t = k / n_fl
            cx_p = a[0] + dx * t; cz_p = a[1] + dz * t
            # flange collar
            _add_quad_world(sc, [(cx_p + px_n * 1.18, y1p + 0.10, cz_p + pz_n * 1.18), (cx_p - px_n * 1.18, y1p + 0.10, cz_p - pz_n * 1.18),
                                 (cx_p - px_n * 1.18, y_rw + y_pipe - 0.12, cz_p - pz_n * 1.18), (cx_p + px_n * 1.18, y_rw + y_pipe - 0.12, cz_p + pz_n * 1.18)],
                            "PowerPipeRust", uv_scale=0.6)
            if 0 < k < n_fl:
                # saddle
                _add_box_world(sc, cx_p - 0.12, cx_p + 0.12, y_rw, y_rw + y_pipe - 0.02, cz_p - 0.12, cz_p + 0.12, "PowerSteelBlue", skip_bottom=True)
    rw_pipe_run(-0.215, -iv + 0.02, -0.215, iv - 0.02)
    rw_pipe_run(0.215, -iv + 0.02, 0.215, iv - 0.02)
    rw_pipe_run(-iu + 0.5, 0.0, iu - 0.5, 0.0, rad=0.34, y_pipe=0.92)

    # Skylight louver vents (4 pitched slatted monitors between condenser banks)
    for fu, fv in [(-0.30, -0.70), (0.30, -0.70), (-0.30, 0.72), (0.30, 0.72)]:
        px, pz = rw_pt(fu, fv)
        if not _pt_in_poly((px, pz), bpts):
            continue
        lux, lvz = 4.6, 2.1
        # frame curb
        _add_box_world(sc, px - 0.55, px + 0.55, y_top + 0.05, y_top + 0.42, pz - 0.55, pz + 0.55, "PowerLouverDark", skip_bottom=True)
        # glazed flat skylight plate
        p = [(px - ux * lux * 0.5 - vx * lvz * 0.5, pz - uz * lux * 0.5 - vz * lvz * 0.5),
             (px + ux * lux * 0.5 - vx * lvz * 0.5, pz + uz * lux * 0.5 - vz * lvz * 0.5),
             (px + ux * lux * 0.5 + vx * lvz * 0.5, pz + uz * lux * 0.5 + vz * lvz * 0.5),
             (px - ux * lux * 0.5 + vx * lvz * 0.5, pz - uz * lux * 0.5 + vz * lvz * 0.5)]
        _add_quad_world(sc, [(q[0], y_top + 0.56, q[1]) for q in p], "THA7WindowAtlasDE", up=True, uv_scale=0.35)
        # 4 angled louver slats over skylight
        for s in range(4):
            fv_s = -lvz * 0.42 + s * (lvz * 0.28)
            qa = (px - ux * lux * 0.48 + vx * fv_s, pz - uz * lux * 0.48 + vz * fv_s)
            qb = (px + ux * lux * 0.48 + vx * fv_s, pz + uz * lux * 0.48 + vz * fv_s)
            qc = (qb[0] + vx * 0.24, qb[1] + vz * 0.24)
            qd = (qa[0] + vx * 0.24, qa[1] + vz * 0.24)
            _add_quad_world(sc, [(qa[0], y_top + 0.74, qa[1]), (qb[0], y_top + 0.74, qb[1]),
                                 (qc[0], y_top + 0.62, qc[1]), (qd[0], y_top + 0.62, qd[1])],
                            "PowerSteelLight", uv_scale=0.5)
        for e0, e1 in ((p[0], p[1]), (p[2], p[3])):
            _add_quad_world(sc, [(e0[0], y_top + 0.42, e0[1]), (e1[0], y_top + 0.42, e1[1]),
                                 (e1[0], y_top + 0.70, e1[1]), (e0[0], y_top + 0.70, e0[1])],
                            "PowerLouverDark", uv_scale=0.5)

    # External steel stair tower + maintenance platforms attached to boiler house SE face (face 0/1)
    for fi, uc_frac in ((0, 0.82), (1, 0.24)):
        fr = bframes[fi]
        Lf = fr["L"]
        du0 = uc_frac * Lf - 2.6
        du1 = uc_frac * Lf + 2.6
        dd = 3.1
        def fpt(u, y, d):
            return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, y, fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)
        corners_st = [fpt(du0, 0, 0.0), fpt(du1, 0, 0.0), fpt(du1, 0, dd), fpt(du0, 0, dd)]
        if not _box_clear(sc, min(p[0] for p in corners_st) - 0.3, max(p[0] for p in corners_st) + 0.3,
                          min(p[1] for p in corners_st) - 0.3, max(p[1] for p in corners_st) + 0.3, margin_m=0.3):
            continue
        st_top = gb + 26.4
        # corner posts
        for uu in (du0, du1):
            for dd_ in (0.10, dd - 0.10):
                p = fpt(uu, 0, dd_)
                _add_box_world(sc, p[0] - 0.10, p[0] + 0.10, gb - 0.6, st_top, p[2] - 0.10, p[2] + 0.10, "PowerSteelBlue")
        # landing platforms every 4.4m with yellow guard rails along outer face
        n_land = 6
        for k in range(n_land):
            y_pl = gb + 4.0 + k * 4.2
            # platform slab (outer strip)
            a0 = fpt(du0 + 0.1, y_pl, 0.1)
            a1 = fpt(du1 - 0.1, y_pl, 0.1)
            a2 = fpt(du1 - 0.1, y_pl, dd - 0.15)
            a3 = fpt(du0 + 0.1, y_pl, dd - 0.15)
            _add_quad_world(sc, [(a0[0], y_pl, a0[2]), (a1[0], y_pl, a1[2]), (a2[0], y_pl, a2[2]), (a3[0], y_pl, a3[2])],
                            "PowerConcrete", up=True, uv_scale=0.5)
            _add_quad_world(sc, [(a3[0], y_pl - 0.16, a3[2]), (a2[0], y_pl - 0.16, a2[2]), (a1[0], y_pl - 0.16, a1[2]), (a0[0], y_pl - 0.16, a0[2])],
                            "PowerConcreteDark", uv_scale=0.5)
            # outer guard rails (2 horizontal thin bars)
            for rh in (0.55, 1.08):
                ra = fpt(du0 + 0.12, y_pl + rh, dd - 0.10)
                rb = fpt(du1 - 0.12, y_pl + rh, dd - 0.10)
                _add_quad_world(sc, [(ra[0], ra[1], ra[2]), (rb[0], rb[1], rb[2]),
                                     (rb[0], rb[1] + 0.07, rb[2]), (ra[0], ra[1] + 0.07, ra[2])], "PowerYellow", uv_scale=0.6)
            # vertical rail posts
            for uu in (du0 + 0.14, 0.5 * (du0 + du1), du1 - 0.14):
                rp = fpt(uu, y_pl, dd - 0.10)
                _add_box_world(sc, rp[0] - 0.045, rp[0] + 0.045, y_pl, y_pl + 1.12, rp[2] - 0.045, rp[2] + 0.045, "PowerYellow")
        # diagonal staircase flight zig-zag represented by struts (two inclined steel beams + landing)
        for k in range(n_land - 1):
            y0s = gb + 4.1 + k * 4.2
            y1s = y0s + 4.2
            a = fpt(du0 + 0.35, y0s, dd - 0.55)
            b = fpt(du1 - 0.35, y1s, dd - 0.55)
            mx, my, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]), 0.5 * (a[2] + b[2])
            dxs, dys, dzs = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            sl = math.sqrt(dxs * dxs + dys * dys + dzs * dzs)
            # inclined stringer as thin box approximated by 4-quad prism via local basis
            sx, sy, sz = dxs / sl, dys / sl, dzs / sl
            wx, wz = -sz, sx
            wl_ = math.hypot(wx, wz) or 1.0
            wx, wz = wx / wl_, wz / wl_
            for side in (-0.55, 0.55):
                c0 = (a[0] + wx * side, a[1], a[2] + wz * side)
                c1 = (b[0] + wx * side, b[1], b[2] + wz * side)
                _add_quad_world(sc, [c0, c1, (c1[0], c1[1] + 0.26, c1[2]), (c0[0], c0[1] + 0.26, c0[2])],
                                "PowerSteelLight", uv_scale=0.6)

    # Flue gas duct bridge from boiler house east face toward FGD scrubber (30 m tall cylindrical tower)
    fb_a = (bcx + ux * hu, bcz + uz * hu)
    fb_b = (bcx + ux * (hu + 22.0) + vx * 4.0, bcz + uz * (hu + 22.0) + vz * 4.0)
    if _poly_clear(sc, [fb_a, fb_b], width_m=3.2):
        gfl = sc.ground_y(0.5 * (fb_a[0] + fb_b[0]), 0.5 * (fb_a[1] + fb_b[1]))
        xa, xb = sorted((fb_a[0], fb_b[0]))
        za, zb = sorted((fb_a[1], fb_b[1]))
        _add_box_world(sc, xa, xb, gfl + 17.0, gfl + 21.6, za, zb, "PowerCorrugated", uv_scale=0.4)
        _add_box_world(sc, xa, xb, gfl + 21.6, gfl + 22.3, za, zb, "PowerSteelLight", uv_scale=0.4)
        # support trestle pier mid-span
        pmx, pmz = 0.5 * (fb_a[0] + fb_b[0]), 0.5 * (fb_a[1] + fb_b[1])
        if _box_clear(sc, pmx - 0.5, pmx + 0.5, pmz - 0.5, pmz + 0.5, margin_m=0.3):
            _add_box_world(sc, pmx - 0.42, pmx + 0.42, gfl - 0.8, gfl + 22.0, pmz - 0.42, pmz + 0.42, "PowerSteelBlue")

    # External coal-conveyor gallery from boiler house NW side to fuel bunker (clear of asphalt)
    conv_a = (bcx - ux * (hu + 2.0) - vx * (hv * 0.3), bcz - uz * (hu + 2.0) - vz * (hv * 0.3))
    conv_b = (bcx - ux * (hu + 24.0) - vx * (hv * 0.3), bcz - uz * (hu + 24.0) - vz * (hv * 0.3))
    if _poly_clear(sc, [conv_a, conv_b], width_m=1.2):
        cxg = 0.5 * (conv_a[0] + conv_b[0])
        czg = 0.5 * (conv_a[1] + conv_b[1])
        gg = sc.ground_y(cxg, czg)
        # gallery inclined box
        _add_box_world(sc, min(conv_a[0], conv_b[0]), max(conv_a[0], conv_b[0]),
                       gg + 14.0, gg + 16.8, min(conv_a[1], conv_b[1]), max(conv_a[1], conv_b[1]),
                       "PowerPipeRust", uv_scale=0.4)
        # support trestle columns every 8m
        for t in (0.3, 0.62, 0.92):
            px = conv_a[0] + (conv_b[0] - conv_a[0]) * t
            pz = conv_a[1] + (conv_b[1] - conv_a[1]) * t
            if _box_clear(sc, px - 0.3, px + 0.3, pz - 0.3, pz + 0.3, margin_m=0.3):
                gy = sc.ground_y(px, pz)
                _add_box_world(sc, px - 0.28, px + 0.28, gy - 1.0, gg + 14.2, pz - 0.28, pz + 0.28, "PowerSteelBlue")

    # Industrial signage on boiler house south-east face (frame 1 or 2)
    sign_key = sc.mat_bank.make_shop_sign_tex("KRAFTWERK KASSEL", bg_rgb=(20, 52, 88), fg_rgb=(246, 248, 250))
    for fi in (0, 1, 2, 3):
        fr = bframes[fi]
        # pick the two longest faces for signage
        if fr["L"] < 55.0:
            continue
        uc = fr["L"] * 0.5
        sxw = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.22
        szw = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.22
        _add_sign_quad(sc, sxw, szw, gb + 20.0, gb + 23.0, 20.0, fr["ux"], fr["uz"], sign_key)

    # ---- 5. Turbine annex (LoD2 K61g polygon, h=21.1 m) using exact polygon footprint
    annex_poly = [
        (5809.8, -2908.9), (5812.3, -2911.0), (5817.4, -2915.3), (5824.2, -2907.2),
        (5884.1, -2835.1), (5891.6, -2826.0), (5892.7, -2824.7), (5885.1, -2818.3),
        (5855.2, -2853.2), (5850.6, -2858.6), (5842.4, -2868.3),
    ]
    if _poly_clear_asphalt(sc, annex_poly, margin=0.2):
        _add_poly_building(sc, annex_poly, 21.1, "PowerSteelBlue", "concrete_conc",
                           name="kraftwerk_annex", floors=6, frame_mat="DarkMetalFrameDE",
                           add_windows=True, plinth_h=0.8, parapet_h=0.6, hvac=False, collider=True)
        # roof HVAC boxes
        for t in (0.3, 0.7):
            px = annex_poly[0][0] + (annex_poly[5][0] - annex_poly[0][0]) * t
            pz = annex_poly[0][1] + (annex_poly[5][1] - annex_poly[0][1]) * t
            if _pt_in_poly((px, pz), annex_poly):
                gyp = sc.ground_y(px, pz) + 21.1
                _add_box_world(sc, px - 1.4, px + 1.4, gyp, gyp + 1.8, pz - 1.6, pz + 1.6, "IndHVACLight", uv_scale=2.0)

    # ---- 6. Pipe bridge / steam ducts connecting boiler house to scrubber & stack
    if _box_clear(sc, 5822.0, 5843.0, -2908.0, -2854.0, margin_m=0.5):
        pg = sc.ground_y(5836.0, -2877.0)
        _add_box_world(sc, 5822.0, 5843.0, pg + 17.5, pg + 21.4, -2908.0, -2854.0, "PowerPipeRust", uv_scale=0.4)
        _add_box_world(sc, 5822.0, 5843.0, pg + 21.4, pg + 22.0, -2908.0, -2854.0, "PowerSteelLight", uv_scale=0.4)
    if _box_clear(sc, 5828.0, 5856.0, -2903.0, -2896.0, margin_m=0.4):
        pg2 = sc.ground_y(5840.0, -2900.0)
        _add_box_world(sc, 5828.0, 5856.0, pg2 + 11.0, pg2 + 12.4, -2903.0, -2896.0, "PowerChimneyWhite", uv_scale=0.4)
    if _box_clear(sc, 5828.0, 5848.0, -2872.0, -2865.0, margin_m=0.4):
        pg3 = sc.ground_y(5838.0, -2868.0)
        _add_box_world(sc, 5828.0, 5848.0, pg3 + 12.4, pg3 + 13.8, -2872.0, -2865.0, "PowerPipeRust", uv_scale=0.4)
    for px, pz in ((5830.0, -2870.0), (5838.0, -2900.0)):
        if _box_clear(sc, px - 0.4, px + 0.4, pz - 0.4, pz + 0.4, margin_m=0.3):
            py = sc.ground_y(px, pz)
            _add_box_world(sc, px - 0.35, px + 0.35, py - 0.8, py + 20.5, pz - 0.35, pz + 0.35, "PowerSteelBlue")

    # ---- 7. Fuel/storage cylindrical tanks & silos
    for (tx2, tz2, rad, hh) in [(5866.0, -2858.0, 3.2, 11.0), (5872.5, -2848.0, 2.4, 9.0)]:
        if _box_clear(sc, tx2 - rad, tx2 + rad, tz2 - rad, tz2 + rad, margin_m=1.0):
            ty = sc.ground_y(tx2, tz2)
            _add_solid_tower(sc, tx2, tz2, ty - 1.0, ty + hh, rad, rad, "PowerChimneyWhite", segs=16, cap_top=True)
            _add_solid_tower(sc, tx2, tz2, ty + hh, ty + hh + 1.2, rad * 0.92, 0.5, "PowerSteelBlue", segs=16, cap_top=True)

    # ---- 8. Yellow gantry crane rail along boiler house south apron
    gantry_gx = [gx for gx in (5772.0, 5792.0, 5812.0) if _box_clear(sc, gx - 0.3, gx + 0.3, -2902.3, -2901.7, margin_m=0.3)]
    for gx in gantry_gx:
        gz_c = -2902.0
        gy_c = sc.ground_y(gx, gz_c)
        _add_box_world(sc, gx - 0.25, gx + 0.25, gy_c - 0.8, gy_c + 8.4, gz_c - 0.25, gz_c + 0.25, "PowerYellow")
    if len(gantry_gx) >= 2 and _box_clear(sc, min(gantry_gx), max(gantry_gx), -2902.3, -2901.7, margin_m=0.2):
        gy_g = sc.ground_y(sum(gantry_gx) / len(gantry_gx), -2902.0)
        _add_box_world(sc, min(gantry_gx), max(gantry_gx), gy_g + 8.2, gy_g + 8.8, -2902.3, -2901.7, "PowerYellow")

    # Collision boxes
    sc.register_collision_box("kraftwerk_boiler", "structure", bcx, bcz, 2 * hu * 0.94, 2 * hv * 0.94,
                              math.degrees(ang), gb, H_BOILER, footprint_xz=bpts)
    sc.register_collision_box("kraftwerk_chimney", "structure", cx, cz, 6.5, 6.5, 0.0, g0, 112.0)
    sc.register_collision_box("kraftwerk_scrubber", "structure", sx, sz, 17.5, 17.5, 0.0, sg, 35.4)
    sc.register_collision_box("kraftwerk_stack2", "structure", tx, tz, 3.0, 3.0, 0.0, tg, 30.6)


# ==============================================================================
# Neue Muehle bespoke historic mill / guesthouse + weir + forest
# ==============================================================================

class _SteepMillHandle(BuildingHandle):
    """BuildingHandle with a real steep historic gable roof height (default caps gable roof_h at 3.6 m)."""

    def __init__(self, *args, steep_roof_h=5.8, **kwargs):
        self._steep_roof_h = float(steep_roof_h)
        super().__init__(*args, **kwargs)

    def _compute_roof_height(self):
        return float(self._steep_roof_h)


def _add_mill_awning(sc, fr, u_c, y_top, width=2.8, proj=1.45, drop=0.42):
    """Dark slate/timber entry awning projecting from a face frame with side brackets and posts."""
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    ua, ub = u_c - width * 0.5, u_c + width * 0.5
    ya = y_top

    def wp(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    a = wp(ua, ya, 0.04)
    b = wp(ub, ya, 0.04)
    c = wp(ub, ya - drop, proj)
    d_ = wp(ua, ya - drop, proj)
    _add_quad_world(sc, [a, b, c, d_], "MillRoofSlate", up=True, uv_scale=0.7)
    _add_quad_world(sc, [d_, c, b, a], "MillTimberDark", up=False, uv_scale=0.7)
    # Front fascia beam + side sloped fascia strips + white gutter bead
    fa = wp(ua, ya - drop - 0.15, proj)
    fb = wp(ub, ya - drop - 0.15, proj)
    _add_quad_world(sc, [fa, fb, (fb[0], fb[1] + 0.17, fb[2]), (fa[0], fa[1] + 0.17, fa[2])], "MillTimberDark", uv_scale=0.7)
    _add_quad_world(sc, [fa, fb, (fb[0], fb[1] - 0.08, fb[2]), (fa[0], fa[1] - 0.08, fa[2])], "MillTimberDark", uv_scale=0.7)
    # Timber rafter tails under the awning roof (4 projecting beams from wall to front fascia)
    n_raf = 4
    for rk in range(n_raf):
        t = (rk + 0.5) / n_raf
        ur = ua + (ub - ua) * t
        # sloped underside rafter pair (left/right cheeks of a 0.11m wide beam)
        for du_r in (-0.055, 0.055):
            p_wall_top = wp(ur + du_r, ya - 0.06, 0.04)
            p_wall_bot = wp(ur + du_r, ya - 0.22, 0.04)
            p_front_top = wp(ur + du_r, ya - drop - 0.04, proj)
            p_front_bot = wp(ur + du_r, ya - drop - 0.19, proj)
            _add_quad_world(sc, [p_wall_bot, p_front_bot, p_front_top, p_wall_top], "MillTimberDark", uv_scale=0.7)
        # underside soffit face between cheeks
        p_a = wp(ur - 0.055, ya - 0.20, 0.05)
        p_b = wp(ur + 0.055, ya - 0.20, 0.05)
        p_c = wp(ur + 0.055, ya - drop - 0.17, proj - 0.02)
        p_d = wp(ur - 0.055, ya - drop - 0.17, proj - 0.02)
        _add_quad_world(sc, [p_d, p_c, p_b, p_a], "MillTimberDark", up=False, uv_scale=0.7)
    # Decorative timber eaves brackets at both ends (double strut + scroll block)
    for ue in (ua, ub):
        pa = wp(ue, ya, 0.04)
        pc = wp(ue, ya - drop, proj)
        _add_quad_world(sc, [(pa[0], pa[1], pa[2]), (pc[0], pc[1], pc[2]),
                             (pc[0], pc[1] - 0.17, pc[2]), (pa[0], pa[1] - 0.17, pa[2])], "MillTimberDark", uv_scale=0.7)
        pb = wp(ue, ya - drop - 0.05, proj - 0.05)
        pw = wp(ue, ya - drop - 0.62, 0.08)
        _add_tri_world(sc, (pb[0], pb[1], pb[2]), (pw[0], pw[1], pw[2]),
                       (pa[0], pa[1] - drop, pa[2]), "MillTimberDark", up=False)
        # inner knee brace + vertical wall bracket board
        pw2 = wp(ue, ya - drop - 0.36, 0.06)
        pm = wp(ue, ya - drop * 0.52, proj * 0.52)
        _add_quad_world(sc, [(pm[0], pm[1] - 0.16, pm[2]), (pc[0], pc[1] - 0.16, pc[2]),
                             (pc[0], pc[1] - 0.06, pc[2]), (pm[0], pm[1] - 0.06, pm[2])], "MillTimberDark", uv_scale=0.7)
        _add_quad_world(sc, [(pa[0], pa[1] - 0.62, pa[2]), (pw[0], pw[1], pw[2]),
                             (pw2[0], pw2[1], pw2[2]), (pa[0], pa[1] - 0.30, pa[2])], "MillTimberDark", uv_scale=0.7)
    # Two slender dark timber posts (only if grounded footprint is off-asphalt)
    for ue in (ua + 0.16, ub - 0.16):
        pp = wp(ue, 0.0, proj - 0.10)
        if _box_clear(sc, pp[0] - 0.16, pp[0] + 0.16, pp[2] - 0.16, pp[2] + 0.16, margin_m=0.10):
            gy = sc.ground_y(pp[0], pp[2])
            top_y = ya - drop - 0.02
            _add_box_world(sc, pp[0] - 0.065, pp[0] + 0.065, gy - 0.35, top_y, pp[2] - 0.065, pp[2] + 0.065,
                           "MillTimberDark", uv_scale=0.6)


def _emit_shuttered_mill_window(sc, fr, u_c, y0, y1, ww, frame_mat="WhiteFrameDE", shutters=True):
    """Bright white plaster mill window: white surround, THA7 glass, mullions, projecting sill, dark green shutters."""
    u0, u1 = u_c - ww * 0.5, u_c + ww * 0.5
    _emit_face_quad(sc, fr, u0 - 0.14, u1 + 0.14, y0 - 0.12, y1 + 0.14, 0.035, frame_mat)
    _emit_face_quad(sc, fr, u0, u1, y0, y1, 0.052, "THA7WindowAtlasDE")
    _emit_face_quad(sc, fr, u0 - 0.12, u0, y0 - 0.10, y1 + 0.12, 0.070, frame_mat)
    _emit_face_quad(sc, fr, u1, u1 + 0.12, y0 - 0.10, y1 + 0.12, 0.070, frame_mat)
    _emit_face_quad(sc, fr, u0, u1, y1, y1 + 0.12, 0.070, frame_mat)
    _emit_face_quad(sc, fr, u0, u1, y0 - 0.10, y0, 0.070, frame_mat)
    um = 0.5 * (u0 + u1)
    _emit_face_quad(sc, fr, um - 0.035, um + 0.035, y0, y1, 0.068, frame_mat)
    ym = y0 + (y1 - y0) * 0.56
    _emit_face_quad(sc, fr, u0, u1, ym - 0.03, ym + 0.03, 0.066, frame_mat)
    _emit_face_quad(sc, fr, u0 - 0.20, u1 + 0.20, y0 - 0.15, y0 - 0.10, 0.045, frame_mat)
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]

    def wp(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    _add_quad_world(sc, [wp(u0 - 0.20, y0 - 0.10, 0.02), wp(u1 + 0.20, y0 - 0.10, 0.02),
                         wp(u1 + 0.20, y0 - 0.11, 0.19), wp(u0 - 0.20, y0 - 0.11, 0.19)], frame_mat, up=True)
    if shutters:
        sw = 0.42
        gap = 0.13
        sy0, sy1 = y0 - 0.10, y1 + 0.12
        for sgn in (-1, 1):
            if sgn < 0:
                sa, sb = u0 - gap - sw, u0 - gap
            else:
                sa, sb = u1 + gap, u1 + gap + sw
            _emit_face_quad(sc, fr, sa, sb, sy0, sy1, 0.072, "MillTimberGreen")
            _emit_face_quad(sc, fr, sa, sa + 0.055, sy0, sy1, 0.086, "MillTimberDark")
            _emit_face_quad(sc, fr, sb - 0.055, sb, sy0, sy1, 0.086, "MillTimberDark")
            _emit_face_quad(sc, fr, sa, sb, sy1 - 0.055, sy1, 0.086, "MillTimberDark")
            _emit_face_quad(sc, fr, sa, sb, sy0, sy0 + 0.055, 0.086, "MillTimberDark")
            for k in range(4):
                sy = sy0 + (sy1 - sy0) * (k + 1) / 5.0
                _emit_face_quad(sc, fr, sa + 0.06, sb - 0.06, sy - 0.024, sy + 0.024, 0.084, "MillTimberDark")


def _emit_mill_door(sc, fr, u_c, y0, ww=1.15, hh=2.25):
    """Timber mill entry door with white surround, glazed upper lite, and granite threshold step."""
    u0, u1 = u_c - ww * 0.5, u_c + ww * 0.5
    _emit_face_quad(sc, fr, u0 - 0.15, u1 + 0.15, y0, y0 + hh + 0.16, 0.045, "WhiteFrameDE")
    _emit_face_quad(sc, fr, u0, u1, y0, y0 + hh, 0.065, "MillTimberDark")
    _emit_face_quad(sc, fr, u0 + 0.20, u1 - 0.20, y0 + 1.05, y0 + hh - 0.20, 0.078, "THA7WindowAtlasDE")
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]

    def wp(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    _add_quad_world(sc, [wp(u0 - 0.25, y0 - 0.04, 0.02), wp(u1 + 0.25, y0 - 0.04, 0.02),
                         wp(u1 + 0.25, y0 - 0.05, 0.58), wp(u0 - 0.25, y0 - 0.05, 0.58)], "granite_de", up=True, uv_scale=0.6)
    _add_quad_world(sc, [wp(u0 - 0.25, y0 - 0.48, 0.58), wp(u1 + 0.25, y0 - 0.48, 0.58),
                         wp(u1 + 0.25, y0 - 0.05, 0.58), wp(u0 - 0.25, y0 - 0.05, 0.58)], "granite_de", uv_scale=0.6)
    for ue in (u0 - 0.25, u1 + 0.25):
        _add_quad_world(sc, [wp(ue, y0 - 0.48, 0.02), wp(ue, y0 - 0.48, 0.58),
                             wp(ue, y0 - 0.05, 0.58), wp(ue, y0 - 0.05, 0.02)], "granite_de", uv_scale=0.6)


def _add_paver_strip(sc, x0, x1, z0, z1, cell=2.0, lift=0.07, banded=False, mat_default="ForecourtWetGreyDE"):
    """Terrain-hugging weathered wet-grey granite-paver forecourt/sidewalk apron strictly outside GM_ASPHALT.
    If banded=True, cycles cool dressed-granite courses, darker wet borders + crisp joint reveals across the apron."""
    nx = max(1, int(round((x1 - x0) / cell)))
    nz = max(1, int(round((z1 - z0) / cell)))
    for ix in range(nx):
        ax = x0 + (x1 - x0) * ix / nx
        bx = x0 + (x1 - x0) * (ix + 1) / nx
        for iz in range(nz):
            az = z0 + (z1 - z0) * iz / nz
            bz = z0 + (z1 - z0) * (iz + 1) / nz
            pts = [(ax, az), (bx, az), (bx, bz), (ax, bz)]
            cxm, czm = 0.5 * (ax + bx), 0.5 * (az + bz)
            if sc.is_asphalt(cxm, czm) or any(sc.is_asphalt(p[0], p[1]) for p in pts):
                continue
            mat = mat_default
            if banded:
                # Cool dressed-granite courses with darker wet-stone cross bands & weathered border
                if (iz % 4) == 0:
                    mat = "ForecourtWetGreyDarkDE"
                elif (ix % 5) == 0 and (iz % 2 == 0):
                    mat = "ForecourtWetGreyDarkDE"
                elif (ix == 0) or (ix == nx - 1) or (iz == nz - 1):
                    mat = "ForecourtWetGreyDarkDE"
            ys = [sc.ground_y(p[0], p[1]) + lift for p in pts]
            _add_quad_world(sc, [(pts[0][0], ys[0], pts[0][1]), (pts[1][0], ys[1], pts[1][1]),
                                 (pts[2][0], ys[2], pts[2][1]), (pts[3][0], ys[3], pts[3][1])],
                            mat, up=True, uv_scale=0.62)
    # outer buried edge skirt strips along x1 (only where the strip stays strictly off GM_ASPHALT)
    for k in range(nz):
        u0 = z0 + (z1 - z0) * k / nz
        u1 = z0 + (z1 - z0) * (k + 1) / nz
        if (sc.is_asphalt(x1, u0) or sc.is_asphalt(x1, u1)
                or sc.is_asphalt(x1, 0.5 * (u0 + u1)) or sc.is_asphalt(x1 - 0.15, 0.5 * (u0 + u1))):
            continue
        g0 = sc.ground_y(x1, u0)
        g1 = sc.ground_y(x1, u1)
        _add_quad_world(sc, [(x1, g0 - 0.30, u0), (x1, g1 - 0.30, u1),
                             (x1, g1 + lift, u1), (x1, g0 + lift, u0)],
                        "WetGraniteBlockDE", uv_scale=0.5)


def _add_weathered_curb_line(sc, p0, p1, block_len=1.15, w=0.24, top_h=0.15, mat="granite_de", joint_mat="CurbJointDark"):
    """Individual weathered granite curb blocks with dark mortar joints, terrain-hugging and buried."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 0.4:
        return
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    n_b = max(1, int(round(L / block_len)))
    bl = L / n_b
    for k in range(n_b):
        a = k * bl + 0.035
        b = (k + 1) * bl - 0.035
        # sample segment midpoint clear check
        mx, mz = x0 + ux * (0.5 * (a + b)), z0 + uz * (0.5 * (a + b))
        corners = [
            (x0 + ux * a - nx * w * 0.5, z0 + uz * a - nz * w * 0.5),
            (x0 + ux * b - nx * w * 0.5, z0 + uz * b - nz * w * 0.5),
            (x0 + ux * b + nx * w * 0.5, z0 + uz * b + nz * w * 0.5),
            (x0 + ux * a + nx * w * 0.5, z0 + uz * a + nz * w * 0.5),
        ]
        if any(sc.is_asphalt(c[0], c[1]) for c in corners) or sc.is_asphalt(mx, mz):
            continue
        gy = min(sc.ground_y(c[0], c[1]) for c in corners)
        # slightly vary block top height deterministically for weathered look
        h_var = top_h + 0.005 * ((k * 7) % 3 - 1)
        yb = gy - 0.35
        yt = gy + h_var
        # 4 walls + bevel top
        for i in range(4):
            ca, cb = corners[i], corners[(i + 1) % 4]
            _add_quad_world(sc, [(ca[0], yb, ca[1]), (cb[0], yb, cb[1]), (cb[0], yt, cb[1]), (ca[0], yt, ca[1])],
                            mat, uv_scale=0.7)
        # top face (split into chamfered crown + flat top)
        inn = 0.045
        cx = sum(c[0] for c in corners) / 4.0
        cz = sum(c[1] for c in corners) / 4.0
        top_pts = []
        for c in corners:
            vx, vz = cx - c[0], cz - c[1]
            vl = math.hypot(vx, vz) or 1.0
            # pull corner inward along both edge directions approximately
            top_pts.append((c[0] + vx / vl * inn * 1.4, c[1] + vz / vl * inn * 1.4))
        _add_quad_world(sc, [(p[0], yt + 0.012, p[1]) for p in top_pts], mat, up=True, uv_scale=0.7)
        # sloped bevel rims from block edge to top_pts
        for i in range(4):
            ca, cb = corners[i], corners[(i + 1) % 4]
            ta, tb = top_pts[i], top_pts[(i + 1) % 4]
            _add_quad_world(sc, [(ca[0], yt, ca[1]), (cb[0], yt, cb[1]), (tb[0], yt + 0.012, tb[1]), (ta[0], yt + 0.012, ta[1])],
                            mat, uv_scale=0.7)
        # dark joint gap at block end (thin strip)
        if k < n_b - 1:
            j0 = k * bl + bl - 0.035
            j1 = j0 + 0.07
            jc = [
                (x0 + ux * j0 - nx * w * 0.5, z0 + uz * j0 - nz * w * 0.5),
                (x0 + ux * j1 - nx * w * 0.5, z0 + uz * j1 - nz * w * 0.5),
                (x0 + ux * j1 + nx * w * 0.5, z0 + uz * j1 + nz * w * 0.5),
                (x0 + ux * j0 + nx * w * 0.5, z0 + uz * j0 + nz * w * 0.5),
            ]
            if not any(sc.is_asphalt(c[0], c[1]) for c in jc):
                gyl = min(sc.ground_y(c[0], c[1]) for c in jc)
                _add_quad_world(sc, [(c[0], gyl + h_var - 0.02, c[1]) for c in jc], joint_mat, up=True, uv_scale=0.7)


def _add_forecourt_joint_lines(sc, x0, x1, z0, z1, z_steps=3, x_lines=None, lift=0.078):
    """Thin dark stone paver joint bands flush a few mm above the paver apron (strictly off asphalt)."""
    if x_lines:
        for xl in x_lines:
            zc = z0
            while zc < z1 - 0.05:
                zn = min(z1, zc + 1.8)
                pts = [(xl - 0.09, zc), (xl + 0.09, zc), (xl + 0.09, zn), (xl - 0.09, zn)]
                if not any(sc.is_asphalt(p[0], p[1]) for p in pts):
                    ys = [sc.ground_y(p[0], p[1]) + lift for p in pts]
                    _add_quad_world(sc, [(pts[0][0], ys[0], pts[0][1]), (pts[1][0], ys[1], pts[1][1]),
                                         (pts[2][0], ys[2], pts[2][1]), (pts[3][0], ys[3], pts[3][1])],
                                    "CurbJointDark", up=True, uv_scale=0.7)
                zc = zn
    for k in range(1, z_steps):
        zl = z0 + (z1 - z0) * k / z_steps
        xc = x0
        while xc < x1 - 0.05:
            xn = min(x1, xc + 1.8)
            pts = [(xc, zl - 0.08), (xn, zl - 0.08), (xn, zl + 0.08), (xc, zl + 0.08)]
            if not any(sc.is_asphalt(p[0], p[1]) for p in pts):
                ys = [sc.ground_y(p[0], p[1]) + lift for p in pts]
                _add_quad_world(sc, [(pts[0][0], ys[0], pts[0][1]), (pts[1][0], ys[1], pts[1][1]),
                                     (pts[2][0], ys[2], pts[2][1]), (pts[3][0], ys[3], pts[3][1])],
                                "CurbJointDark", up=True, uv_scale=0.7)
            xc = xn


def _add_bike_rack(sc, cx, cz, yaw_deg=90.0, hoops=4, spacing=0.78):
    """Galvanized steel hoop bike rack (inverted-U hoops with cross rail) grounded off asphalt."""
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), -math.sin(rad)  # along rack length in world xz
    vx, vz = math.sin(rad), math.cos(rad)   # bike wheel slot direction (perpendicular)
    # foot rail beam linking all hoops
    half_L = spacing * (hoops - 1) * 0.5 + 0.25
    a = (cx - ux * half_L, cz - uz * half_L)
    b = (cx + ux * half_L, cz + uz * half_L)
    if _poly_clear(sc, [a, b], width_m=0.7):
        ga = sc.ground_y(a[0], a[1])
        gb = sc.ground_y(b[0], b[1])
        _add_quad_world(sc, [(a[0], ga + 0.06, a[1]), (b[0], gb + 0.06, b[1]),
                             (b[0], gb + 0.13, b[1]), (a[0], ga + 0.13, a[1])], "GalvSteelDE", uv_scale=0.8)
        for i in range(hoops):
            t = (i - (hoops - 1) * 0.5) * spacing
            hx = cx + ux * t
            hz = cz + uz * t
            if not _box_clear(sc, hx - 0.35, hx + 0.35, hz - 0.35, hz + 0.35, margin_m=0.08):
                continue
            gy = sc.ground_y(hx, hz)
            hh = 0.82
            # two vertical legs spaced along slot direction v (0.48m apart), buried 0.35m
            leg = 0.19
            for sgn in (-1, 1):
                lx = hx + vx * leg * sgn
                lz = hz + vz * leg * sgn
                _add_box_world(sc, lx - 0.032, lx + 0.032, gy - 0.35, gy + hh, lz - 0.032, lz + 0.032, "GalvSteelDE", skip_bottom=True)
            # top curved hoop approximated with 3 segments
            top_pts = [
                (hx - vx * leg, gy + hh, hz - vz * leg),
                (hx - vx * leg * 0.62, gy + hh + 0.13, hz - vz * leg * 0.62),
                (hx + vx * leg * 0.62, gy + hh + 0.13, hz + vz * leg * 0.62),
                (hx + vx * leg, gy + hh, hz + vz * leg),
            ]
            for k in range(3):
                p0, p1 = top_pts[k], top_pts[k + 1]
                dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
                # 4-sided thin tube via side quads (left/right vertical + top)
                for side in (-0.034, 0.034):
                    _add_quad_world(sc, [(p0[0] + ux * side, p0[1], p0[2] + uz * side),
                                         (p1[0] + ux * side, p1[1], p1[2] + uz * side),
                                         (p1[0] + ux * side, p1[1] + 0.065, p1[2] + uz * side),
                                         (p0[0] + ux * side, p0[1] + 0.065, p0[2] + uz * side)],
                                    "GalvSteelDE", uv_scale=0.8)
                _add_quad_world(sc, [(p0[0] - ux * 0.034, p0[1] + 0.065, p0[2] - uz * 0.034),
                                     (p1[0] - ux * 0.034, p1[1] + 0.065, p1[2] - uz * 0.034),
                                     (p1[0] + ux * 0.034, p1[1] + 0.065, p1[2] + uz * 0.034),
                                     (p0[0] + ux * 0.034, p0[1] + 0.065, p0[2] + uz * 0.034)],
                                "GalvSteelDE", up=True, uv_scale=0.8)


def _add_hanging_iron_sign(sc, fr, u_c, y_arm, proj=1.45, sign_text="NEUE MUEHLE", board_w=1.42, board_h=0.34):
    """Wrought-iron wall bracket with scroll brace and double-sided hanging historic mill sign."""
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]

    def wp(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # horizontal bracket arm (double-sided thin iron strip + top bar)
    a0 = wp(u_c, y_arm, 0.04)
    a1 = wp(u_c, y_arm, proj)
    _add_quad_world(sc, [a0, a1, (a1[0], a1[1] + 0.07, a1[2]), (a0[0], a0[1] + 0.07, a0[2])], "WireFenceBlack", uv_scale=0.8)
    _add_quad_world(sc, [a0, (a0[0] + nx * 0.06, a0[1] + 0.06, a0[2] + nz * 0.06),
                         (a1[0] + nx * 0.06, a1[1] + 0.06, a1[2] + nz * 0.06), a1], "WireFenceBlack", uv_scale=0.8)
    # scroll diagonal brace from wall lower down to mid arm
    b0 = wp(u_c, y_arm - 0.72, 0.04)
    b1 = wp(u_c, y_arm - 0.02, proj * 0.62)
    _add_quad_world(sc, [b0, b1, (b1[0], b1[1] + 0.06, b1[2]), (b0[0], b0[1] + 0.06, b0[2])], "WireFenceBlack", uv_scale=0.8)
    # decorative scroll ring (iron circle under arm)
    cx_s = wp(u_c, y_arm - 0.30, proj * 0.42)
    cy_s = cx_s[1]; rad_s = 0.19
    segs = 8
    ring_a, ring_b = [], []
    for k in range(segs):
        an0 = 2 * math.pi * k / segs
        an1 = 2 * math.pi * (k + 1) / segs
        qa = (cx_s[0] + ux * math.cos(an0) * rad_s, cy_s + math.sin(an0) * rad_s, cx_s[2] + uz * math.cos(an0) * rad_s)
        qb = (cx_s[0] + ux * math.cos(an1) * rad_s, cy_s + math.sin(an1) * rad_s, cx_s[2] + uz * math.cos(an1) * rad_s)
        _add_quad_world(sc, [(qa[0] - nx * 0.03, qa[1] - 0.03, qa[2] - nz * 0.03),
                             (qb[0] - nx * 0.03, qb[1] - 0.03, qb[2] - nz * 0.03),
                             (qb[0] + nx * 0.03, qb[1] + 0.03, qb[2] + nz * 0.03),
                             (qa[0] + nx * 0.03, qa[1] + 0.03, qa[2] + nz * 0.03)], "WireFenceBlack", uv_scale=0.8)
    # hanging chains/rods from arm to board
    u_cnt = wp(u_c, 0.0, proj * 0.68)
    sign_yc = y_arm - 0.62
    for dx_r in (-board_w * 0.34, board_w * 0.34):
        p_hook = (u_cnt[0] + ux * dx_r, y_arm + 0.02, u_cnt[2] + uz * dx_r)
        p_top = (p_hook[0], sign_yc + board_h * 0.5, p_hook[2])
        _add_quad_world(sc, [(p_hook[0] - nx * 0.02, p_top[1], p_hook[2] - nz * 0.02),
                             (p_top[0] + nx * 0.02, sign_yc + board_h * 0.5, p_top[2] + nz * 0.02),
                             (p_hook[0] + nx * 0.02, p_hook[1], p_hook[2] + nz * 0.02),
                             (p_hook[0] - nx * 0.02, p_hook[1], p_hook[2] - nz * 0.02)], "WireFenceBlack", uv_scale=0.8)
    # sign board double-sided (plaque faces along wall normal so readable from front/behind)
    key = sc.mat_bank.make_shop_sign_tex(sign_text, bg_rgb=(34, 24, 14), fg_rgb=(240, 214, 150))
    # outward sign normal = wall normal (nx,nz); tangent along u (ux,uz)
    cxw, czw = u_cnt[0], u_cnt[2]
    # iron frame board (proud box front + back dark)
    _add_sign_quad(sc, cxw + nx * 0.05, czw + nz * 0.05, sign_yc - board_h * 0.5, sign_yc + board_h * 0.5, board_w, ux, uz, key)
    # reverse side readable from opposite direction
    _add_sign_quad(sc, cxw - nx * 0.05, czw - nz * 0.05, sign_yc - board_h * 0.5, sign_yc + board_h * 0.5, board_w, -ux, -uz, key)
    # dark frame border strips around board
    for sy in (sign_yc - board_h * 0.5 - 0.05, sign_yc + board_h * 0.5):
        pa = (cxw - ux * (board_w * 0.5 + 0.05), sy, czw - uz * (board_w * 0.5 + 0.05))
        pb = (cxw + ux * (board_w * 0.5 + 0.05), sy, czw + uz * (board_w * 0.5 + 0.05))
        _add_quad_world(sc, [pa, pb, (pb[0], pb[1] + 0.06, pb[2]), (pa[0], pa[1] + 0.06, pa[2])], "WireFenceBlack", uv_scale=0.8)


def _add_wire_fence(sc: MapScene, pts_xz, height=1.55, post_step=2.6):
    """Black steel wire-mesh roadside/parcel fence (posts + top/mid rails + thin wire bars)."""
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        if not _poly_clear(sc, [(x0, z0), (x1, z1)], width_m=0.5):
            continue
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.5:
            continue
        ux, uz = (x1 - x0) / L, (z1 - z0) / L
        nx, nz = -uz, ux
        n_posts = max(1, int(round(L / post_step)))
        for k in range(n_posts + 1):
            t = k / n_posts
            px, pz = x0 + ux * L * t, z0 + uz * L * t
            py = sc.ground_y(px, pz)
            _add_box_world(sc, px - 0.045, px + 0.045, py - 0.35, py + height, pz - 0.045, pz + 0.045, "WireFenceBlack")
        # top & mid horizontal rails (thin boxes oriented along segment using quads)
        for ry in (height, height * 0.55, 0.25):
            ya = sc.ground_y(x0, z0) + ry
            yb = sc.ground_y(x1, z1) + ry
            a0 = (x0 + nx * 0.02, ya, z0 + nz * 0.02)
            b0 = (x1 + nx * 0.02, yb, z1 + nz * 0.02)
            # horizontal rail as thin double quads
            _add_quad_world(sc, [a0, b0, (b0[0], b0[1] + 0.04, b0[2]), (a0[0], a0[1] + 0.04, a0[2])], "WireFenceBlack", uv_scale=1.0)
        # vertical wire mesh bars every ~0.45m (single thin strip quads, cheap)
        n_bars = max(2, int(L / 0.55))
        for k in range(1, n_bars):
            t = k / n_bars
            px, pz = x0 + ux * L * t, z0 + uz * L * t
            py = sc.ground_y(px, pz)
            a0 = (px - 0.012 * nx, py + 0.12, pz - 0.012 * nz)
            _add_quad_world(sc, [a0, (a0[0], py + height, a0[2]),
                                 (a0[0] + 0.03 * ux, py + height, a0[2] + 0.03 * uz),
                                 (a0[0] + 0.03 * ux, py + 0.12, a0[2] + 0.03 * uz)], "WireFenceBlack", uv_scale=1.0)


def _add_slate_courses_on_gable(sc, bh, roof_h, courses=8, overhang=0.32):
    """Add stepped horizontal slate course relief bands + shadow lines on both gable roof slopes."""
    if getattr(bh, "n_edges", 0) != 4:
        return
    pts_w = []
    for i in range(4):
        fr = bh.faces[str(i)]
        fr_prev = bh.faces[str((i - 1) % 4)]
        px, pz = fr["p0"]
        ox = fr["nx"] * overhang + fr_prev["nx"] * overhang
        oz = fr["nz"] * overhang + fr_prev["nz"] * overhang
        pts_w.append((px + ox, pz + oz))
    L0 = bh.faces["0"]["L"]
    L1 = bh.faces["1"]["L"]
    y_e = bh.eave_y - 0.08
    y_r = bh.eave_y + roof_h
    if L0 >= L1:
        fr0 = bh.faces["0"]
        r0 = (0.5 * (bh.footprint[1, 0] + bh.footprint[2, 0]), 0.5 * (bh.footprint[1, 1] + bh.footprint[2, 1]))
        r1 = (0.5 * (bh.footprint[0, 0] + bh.footprint[3, 0]), 0.5 * (bh.footprint[0, 1] + bh.footprint[3, 1]))
        # slope A eave = pts_w[0]..pts_w[1] (along face 0), slope B eave = pts_w[2]..pts_w[3]
        slopes = [
            ((pts_w[0][0], pts_w[0][1]), (pts_w[1][0], pts_w[1][1]), r1, r0),  # edge0 side: p0->r0? check alignment
            ((pts_w[2][0], pts_w[2][1]), (pts_w[3][0], pts_w[3][1]), r0, r1),
        ]
        # For edge 0 slope: pts_w[0] (corner 0) evolves to r0? In _build_pitched_roof: slope A = pts_w[0] -> pts_w[1] -> r1 -> r0
        # So pts_w[0] pairs with r0, pts_w[1] pairs with r1.
        slopes = [
            ((pts_w[0][0], pts_w[0][1]), (pts_w[1][0], pts_w[1][1]), r0, r1),
            ((pts_w[3][0], pts_w[3][1]), (pts_w[2][0], pts_w[2][1]), r0, r1),
        ]
    else:
        fr1 = bh.faces["1"]
        r0 = (0.5 * (bh.footprint[0, 0] + bh.footprint[1, 0]), 0.5 * (bh.footprint[0, 1] + bh.footprint[1, 1]))
        r1 = (0.5 * (bh.footprint[2, 0] + bh.footprint[3, 0]), 0.5 * (bh.footprint[2, 1] + bh.footprint[3, 1]))
        slopes = [
            ((pts_w[1][0], pts_w[1][1]), (pts_w[2][0], pts_w[2][1]), r0, r1),
            ((pts_w[3][0], pts_w[3][1]), (pts_w[0][0], pts_w[0][1]), r0, r1),
        ]
    for (e0, e1, q0, q1) in slopes:
        # outward slope normal hint for slight vertical lift
        for c in range(courses):
            t0 = c / float(courses)
            t1 = (c + 1) / float(courses)
            # leave tiny overlap so no gap shows
            ta = t0
            tb = min(1.0, t1 + 0.012)
            ya = y_e + (y_r - y_e) * ta
            yb = y_e + (y_r - y_e) * tb
            # slightly raise at bottom edge (thicker slate tail)
            lift = 0.032 if (c % 2 == 0) else 0.052
            mat = "SlateCourseLight" if (c % 2 == 1) else "MillRoofSlate"
            pa0 = (e0[0] + (q0[0] - e0[0]) * ta, ya + lift, e0[1] + (q0[1] - e0[1]) * ta)
            pa1 = (e1[0] + (q1[0] - e1[0]) * ta, ya + lift, e1[1] + (q1[1] - e1[1]) * ta)
            pb1 = (e1[0] + (q1[0] - e1[0]) * tb, yb + lift, e1[1] + (q1[1] - e1[1]) * tb)
            pb0 = (e0[0] + (q0[0] - e0[0]) * tb, yb + lift, e0[1] + (q0[1] - e0[1]) * tb)
            # emit slope quad (not strictly up-facing; use winding matching slope A/B normals)
            _add_quad_world(sc, [pa0, pa1, pb1, pb0], mat, up=False, uv_scale=0.55)
            # dark shadow reveal line at bottom lip of each course
            if c > 0:
                la0 = (pa0[0], pa0[1] - 0.055, pa0[2])
                la1 = (pa1[0], pa1[1] - 0.055, pa1[2])
                _add_quad_world(sc, [la0, la1, pa1, pa0], "MillTimberDark", up=False, uv_scale=0.55)


def _add_iron_ridge_finial(sc, base_x, base_z, y_base, height=1.35):
    """Classic verdigris copper orb + iron lightning-rod spear finial on a roof ridge end."""
    # small stone/iron base block
    _add_box_world(sc, base_x - 0.14, base_x + 0.14, y_base - 0.25, y_base + 0.28, base_z - 0.14, base_z + 0.14, "PowerConcreteDark", skip_bottom=True)
    # iron rod
    _add_box_world(sc, base_x - 0.035, base_x + 0.035, y_base + 0.25, y_base + height, base_z - 0.035, base_z + 0.035, "WireFenceBlack", skip_bottom=True)
    # verdigris orb (copper ball) via small 8-seg vertical spindle
    yb = y_base + 0.42
    _add_solid_tower(sc, base_x, base_z, yb, yb + 0.36, 0.135, 0.135, "MillCopperGreen", segs=8, cap_top=True)
    # decorative iron ring collar + arrow tip
    _add_box_world(sc, base_x - 0.09, base_x + 0.09, y_base + height - 0.15, y_base + height + 0.02, base_z - 0.06, base_z + 0.06, "WireFenceBlack", skip_bottom=True)
    _add_box_world(sc, base_x - 0.035, base_x + 0.035, y_base + height, y_base + height + 0.24, base_z - 0.035, base_z + 0.035, "WireFenceBlack", skip_bottom=True)


def _add_bespoke_neue_muehle(sc: MapScene, gt) -> None:
    """Neue Muehle historic mill/guesthouse, Energietechnikmuseum + Wasserkraftwerk + weir + sluice + water."""
    # ---- 1. Hero Neue Muehle historic mill/guesthouse on way/217499671 polygon
    # 2-story bright white plastered base + white gable ends + steep dark-slate roof (5.8m ridge) + shutters + awning
    house_poly = [
        (6069.59, -2589.35), (6058.28, -2570.74), (6052.03, -2574.51), (6063.35, -2593.12),
    ]
    g_h = min(sc.ground_y(p[0], p[1]) for p in house_poly)
    # 2-story bright-white plastered building; steep dark slate roof via _SteepMillHandle (roof_h = 5.8 m)
    bh = _SteepMillHandle(
        sc, "neue_muehle_hist_mill", house_poly, floors=2, floor_h=3.35,
        roof="gable", roof_mat="MillRoofSlate", wall_mat="MillWhitePlaster",
        plinth_h=0.45, mask=False, collider=True, steep_roof_h=5.8,
    )
    sc.building_records.append(bh)
    eave_y = bh.eave_y
    roof_h = bh.roof_h
    plinth_top = bh.plinth_top_y
    # Multi-bay shuttered white windows on all 4 faces (2 floors); gable ends get zwerch/large attic windows
    for fk in ("0", "1", "2", "3"):
        fr = bh.faces[fk]
        L = float(fr["L"])
        is_end = fk in ("1", "3")
        bays = 5 if fk in ("0", "2") else 2
        margin = min(1.05, L * 0.11)
        span = max(0.6, L - 2.0 * margin)
        bay_w = span / bays
        # Ground + upper floor window rows
        for fl in range(2):
            fl_h = (eave_y - plinth_top) / 2.0
            cy = plinth_top + fl * fl_h + fl_h * 0.53
            is_awning_bay = (fl == 0 and fk == "1" and False)
            ww = 1.05 if is_end else 1.12
            wh = 1.48
            y0 = cy - wh * 0.5
            y1 = y0 + wh
            for b in range(bays):
                uc = margin + (b + 0.5) * bay_w
                # Leaves space for central entry door on camera-facing gable end (face 1) & awning on face 0
                if fk == "1" and fl == 0:
                    continue  # ground floor gable end: entrance door + awning + step
                if fk == "0" and fl == 0 and b == 2:
                    continue  # entry door bay on long west side replaced with door below
                _emit_shuttered_mill_window(sc, fr, uc, y0, y1, ww)
        # Attic gable window (bright white gable end above eave) on faces 1 & 3
        if is_end:
            uc = L * 0.5
            gy0 = eave_y + 0.55
            gy1 = eave_y + 1.95
            _emit_shuttered_mill_window(sc, fr, uc, gy0, gy1, 0.95, shutters=False)
            # small white oculus/pediment timber trim in gable peak
            _emit_face_quad(sc, fr, 0.0, L, eave_y + 0.0, eave_y + 0.14, 0.06, "WhiteFrameDE")
            _emit_face_quad(sc, fr, 0.0, L, eave_y - 0.14, eave_y + 0.0, 0.07, "MillTimberDark")
            # dark timber bargeboard strips along roof rake slopes
            half = L * 0.5
            for sgn_u in (0.0, L):
                for k in range(6):
                    t0, t1 = k / 6.0, (k + 1) / 6.0
                    ua = sgn_u + (half - sgn_u) * t0
                    ub = sgn_u + (half - sgn_u) * t1
                    ya = eave_y + roof_h * t0
                    yb = eave_y + roof_h * t1
                    _emit_face_quad(sc, fr, min(ua, ub) - 0.09, max(ua, ub) + 0.09, min(ya, yb) - 0.16, max(ya, yb) + 0.16, 0.08, "MillTimberDark")
    # Entry door + step on camera-facing gable end (face 1) & timber door on long west face (face 0)
    fr1 = bh.faces["1"]
    _emit_mill_door(sc, fr1, fr1["L"] * 0.5, plinth_top + 0.02, ww=1.18, hh=2.30)
    _add_mill_awning(sc, fr1, fr1["L"] * 0.5, plinth_top + 2.72, width=3.05, proj=1.50, drop=0.40)
    fr0 = bh.faces["0"]
    margin0 = min(1.05, fr0["L"] * 0.11)
    span0 = fr0["L"] - 2.0 * margin0
    uc0 = margin0 + (2 + 0.5) * span0 / 5.0
    _emit_mill_door(sc, fr0, uc0, plinth_top + 0.02, ww=1.15, hh=2.25)
    _add_mill_awning(sc, fr0, uc0, plinth_top + 2.68, width=2.65, proj=1.35, drop=0.36)
    # Dark slate roof overhang fascia / eave gutter boards on all 4 sides + white-soffit line
    for fk in ("0", "1", "2", "3"):
        fr = bh.faces[fk]
        _emit_face_quad(sc, fr, -0.30, fr["L"] + 0.30, eave_y - 0.26, eave_y - 0.08, 0.30, "MillTimberDark")
        # horizontal white cornice string course under the eaves
        _emit_face_quad(sc, fr, 0.0, fr["L"], eave_y - 0.48, eave_y - 0.30, 0.085, "WhiteFrameDE")
    # Ridge cap + brick chimney with concrete cap on roof ridge
    arr_h = [(float(p[0]), float(p[1])) for p in _ensure_ccw_xz(house_poly)]
    r0 = (0.5 * (arr_h[0][0] + arr_h[3][0]), 0.5 * (arr_h[0][1] + arr_h[3][1]))
    r1 = (0.5 * (arr_h[1][0] + arr_h[2][0]), 0.5 * (arr_h[1][1] + arr_h[2][1]))
    ridx, ridz = r1[0] - r0[0], r1[1] - r0[1]
    rlen = math.hypot(ridx, ridz) or 1.0
    rux, ruz = ridx / rlen, ridz / rlen
    # ridge cap beam (thin box via 4 world quads along ridge)
    y_r = eave_y + roof_h
    rcap_hw, rcap_h = 0.16, 0.16
    ra = (r0[0] - rux * 0.35, r0[1] - ruz * 0.35)
    rb = (r1[0] + rux * 0.35, r1[1] + ruz * 0.35)
    rnx, rnz = -ruz, rux
    for ox, oz in ((rnx * rcap_hw, rnz * rcap_hw), (-rnx * rcap_hw, -rnz * rcap_hw)):
        _add_quad_world(sc, [(ra[0] + ox, y_r + rcap_h - 0.02, ra[1] + oz), (rb[0] + ox, y_r + rcap_h - 0.02, rb[1] + oz),
                             (rb[0] + ox, y_r - 0.10, rb[1] + oz), (ra[0] + ox, y_r - 0.10, ra[1] + oz)],
                        "MillRoofSlate", uv_scale=0.8)
    _add_quad_world(sc, [(ra[0] + rnx * rcap_hw, y_r + rcap_h - 0.02, ra[1] + rnz * rcap_hw),
                         (rb[0] + rnx * rcap_hw, y_r + rcap_h - 0.02, rb[1] + rnz * rcap_hw),
                         (rb[0] - rnx * rcap_hw, y_r + rcap_h - 0.02, rb[1] - rnz * rcap_hw),
                         (ra[0] - rnx * rcap_hw, y_r + rcap_h - 0.02, ra[1] - rnz * rcap_hw)], "MillRoofSlate", up=True, uv_scale=0.8)
    # brick chimney near south ridge end
    chx, chz = r0[0] + rux * rlen * 0.24, r0[1] + ruz * rlen * 0.24
    _add_box_world(sc, chx - 0.48, chx + 0.48, y_r - 1.1, y_r + 1.75, chz - 0.48, chz + 0.48, "MillChimneyBrick", uv_scale=0.8)
    _add_box_world(sc, chx - 0.62, chx + 0.62, y_r + 1.75, y_r + 2.02, chz - 0.62, chz + 0.62, "PowerConcreteDark")
    _add_box_world(sc, chx - 0.52, chx + 0.52, y_r + 1.94, y_r + 2.14, chz - 0.52, chz + 0.52, "MillChimneyBrick", uv_scale=0.8)
    # ---- Cycle 3: visible stepped slate course relief + verdigris ridge finials + hanging wrought-iron mill sign
    _add_slate_courses_on_gable(sc, bh, roof_h, courses=8, overhang=0.32)
    _add_iron_ridge_finial(sc, ra[0] - rux * 0.06, ra[1] - ruz * 0.06, y_r + 0.12, height=1.20)
    _add_iron_ridge_finial(sc, rb[0] + rux * 0.06, rb[1] + ruz * 0.06, y_r + 0.12, height=1.20)
    # Classic wrought-iron hanging sign on camera-facing gable end (face 1, left of entry awning)
    _add_hanging_iron_sign(sc, bh.faces["1"], bh.faces["1"]["L"] * 0.26, plinth_top + 3.92,
                           proj=1.16, sign_text="NEUE MUEHLE", board_w=1.74, board_h=0.42)
    # Side gable gutter + downspout on face 1 and face 3 corners
    for fk_g in ("1", "3"):
        frg = bh.faces[fk_g]
        for u_end in (0.18, frg["L"] - 0.18):
            gx = frg["p0"][0] + frg["ux"] * u_end + frg["nx"] * 0.14
            gz = frg["p0"][1] + frg["uz"] * u_end + frg["nz"] * 0.14
            _add_box_world(sc, gx - 0.055, gx + 0.055, plinth_top - 0.2, eave_y - 0.1, gz - 0.055, gz + 0.055, "MillTimberDark", skip_bottom=True)

    # Front hedges along road-side / garden of the mill house (verified clear of asphalt & buildings)
    for hp, hw, hh, sd in [
        ([(6046.0, -2546.0), (6046.0, -2566.0)], 0.80, 1.15, 11),
        ([(6048.0, -2574.0), (6048.0, -2590.0)], 0.80, 1.20, 12),
        ([(6062.5, -2584.0), (6067.5, -2590.0)], 0.78, 1.18, 13),
        ([(6074.0, -2538.0), (6086.0, -2538.0)], 0.80, 1.10, 14),
        ([(6090.0, -2538.0), (6102.0, -2538.0)], 0.78, 1.05, 15),
    ]:
        if _poly_clear(sc, hp, width_m=hw + 0.6):
            try:
                sc.add_hedge(hp, height=hh, width=hw, style="privet_trimmed", seed=sd)
            except Exception:
                pass
    # ---- Cycle 3: Denser clipped hedges & shrubs along Dennhaeuser Str (z -2622..-2646) & south verge
    for hp, hw, hh, sd in [
        ([(6044.6, -2622.0), (6044.6, -2644.0)], 0.82, 1.18, 41),
        ([(6044.9, -2648.0), (6045.2, -2652.5)], 0.78, 1.05, 42),
    ]:
        if _poly_clear(sc, hp, width_m=hw + 0.5):
            try:
                sc.add_hedge(hp, height=hh, width=hw, style="privet_trimmed", seed=sd)
            except Exception:
                pass
    # Low dark-green shrub clusters along front garden / riverside (verified clear)
    for sx2, sz2, sr in [(6046.5, -2549.0, 0.80), (6048.0, -2552.0, 0.85), (6054.5, -2556.0, 0.85),
                         (6044.5, -2558.0, 0.82), (6044.5, -2566.0, 0.80), (6045.0, -2586.0, 0.85),
                         (6048.0, -2594.0, 0.88), (6049.5, -2588.0, 0.88), (6052.0, -2598.0, 0.82),
                         (6046.2, -2626.0, 0.78), (6046.8, -2634.0, 0.84), (6046.4, -2640.0, 0.78),
                         (6048.5, -2646.0, 0.80), (6051.0, -2650.5, 0.76)]:
        if _box_clear(sc, sx2 - sr, sx2 + sr, sz2 - sr, sz2 + sr, margin_m=0.25):
            gy = sc.ground_y(sx2, sz2)
            _add_solid_tower(sc, sx2, sz2, gy - 0.25, gy + 0.98, sr, sr * 0.55, "ShrubGreenDark", segs=9, cap_top=True)
    # Black steel wire mesh roadside fence along the west/front verge behind Neue Muehle (verified clear lines)
    for fpts in [
        [(6042.2, -2540.0), (6042.2, -2584.0), (6042.2, -2628.0)],
        [(6070.5, -2598.0), (6071.5, -2614.0), (6072.0, -2628.0)],
    ]:
        _add_wire_fence(sc, fpts, height=1.55)

    # ---- 2. Energietechnikmuseum (way/84426525, 60m long historic mill on Fulda, gabled dark slate roof)
    museum_poly = [(6122.91, -2543.43), (6135.11, -2544.63), (6141.0, -2484.9), (6128.8, -2483.7)]
    # Long white-plaster/stone base (2 floors) + dark slate steep gable roof along long axis
    mb = sc.add_building(
        museum_poly, floors=2, floor_h=3.6, roof="gable", roof_mat="MillRoofSlate",
        wall_mat="PlasterCreamSolidDE", plinth_h=0.7, mask=False, collider=True, name="energietechnikmuseum_mill",
    )
    for fk in list(mb.faces.keys()):
        if not (isinstance(fk, str) and fk.isdigit()):
            continue
        fr = mb.faces[fk]
        L = float(fr["L"])
        if L < 4.0:
            continue
        bays = max(2, min(10, int(round(L / 5.5))))
        kbk._emit_compact_facade_windows(sc, mb, fk, floors=2, bays=bays, with_shop_ground=False, frame_mat="WhiteFrameDE")
        # timber gable/lintel trim bands
        for ty in (mb.eave_y, mb.plinth_top_y + 3.5):
            _emit_face_quad(sc, fr, 0.0, L, ty - 0.14, ty + 0.10, 0.07, "MillTimberDark")
    # Roof dormers along long roof (3 timber dormers)
    fr_long = max([mb.faces[str(i)] for i in range(4)], key=lambda f: f["L"])
    for du in (0.25, 0.5, 0.75):
        px = fr_long["p0"][0] + fr_long["ux"] * fr_long["L"] * du + fr_long["nx"] * 0.4
        pz = fr_long["p0"][1] + fr_long["uz"] * fr_long["L"] * du + fr_long["nz"] * 0.4
        gy = sc.ground_y(px, pz)
        _add_box_world(sc, px - 0.9, px + 0.9, gy + 7.6, gy + 9.6, pz - 0.9, pz + 0.9, "MillWhitePlaster")
        _add_box_world(sc, px - 1.05, px + 1.05, gy + 9.6, gy + 10.25, pz - 1.05, pz + 1.05, "MillRoofSlate")
    # timber gable trim + museum signage on west wall facing road
    mus_key = sc.mat_bank.make_shop_sign_tex("ENERGIETECHNIKMUSEUM", bg_rgb=(64, 42, 24), fg_rgb=(248, 242, 224))
    _add_sign_quad(sc, 6126.2, -2510.0, g_h + 3.4, g_h + 4.7, 6.5,
                   -0.11, -0.99, mus_key)

    # ---- 3. Wasserkraftwerk Neue Muehle (way/84426542, straddling mill race)
    wkw_poly = [(6136.8, -2527.6), (6155.5, -2527.2), (6155.4, -2519.9), (6137.5, -2520.2)]
    wb = sc.add_building(
        wkw_poly, floors=1, floor_h=4.6, roof="gable", roof_mat="MillRoofSlate",
        wall_mat="PlasterCreamSolidDE", plinth_h=0.6, mask=False, collider=True, name="wasserkraftwerk_mill",
    )
    for fk in ("0", "1", "2", "3"):
        if fk in wb.faces:
            kbk._emit_compact_facade_windows(sc, wb, fk, floors=1, bays=max(1, int(wb.faces[fk]["L"] / 4.5)),
                                             with_shop_ground=False, frame_mat="DarkMetalFrameDE")
    # Timber sluice gate housing beside Wasserkraftwerk
    wx_s, wz_s = 6156.2, -2524.0
    if _box_clear(sc, wx_s - 2.0, wx_s + 2.0, wz_s - 2.4, wz_s + 2.4, margin_m=0.2):
        wg = sc.ground_y(wx_s, wz_s)
        _add_box_world(sc, wx_s - 1.9, wx_s + 1.9, wg - 1.4, wg + 3.4, wz_s - 2.3, wz_s + 2.3, "MillTimberDark", uv_scale=0.5)
        _add_box_world(sc, wx_s - 2.2, wx_s + 2.2, wg + 3.4, wg + 3.85, wz_s - 2.7, wz_s + 2.7, "MillRoofSlate", uv_scale=0.5)
        # Sluice gate timber/steel vertical wicket bars facing channel
        for k in range(5):
            bx = wx_s - 1.3 + k * 0.65
            _add_box_world(sc, bx - 0.07, bx + 0.07, wg - 0.6, wg + 3.1, wz_s + 2.3, wz_s + 2.48, "MillTimberDark")
    # Waterwheel on the south side of Wasserkraftwerk
    whx, whz = 6142.5, -2529.0
    if _box_clear(sc, whx - 2.3, whx + 2.3, whz - 0.6, whz + 0.6, margin_m=0.2):
        whg = max(sc.ground_y(whx, whz), 137.2)
        wh_cy = whg + 1.6
        wh_r = 2.2
        segs = 14
        for k in range(segs):
            a0 = 2.0 * math.pi * k / segs
            a1 = 2.0 * math.pi * (k + 1) / segs
            p0 = (whx + math.cos(a0) * wh_r, wh_cy + math.sin(a0) * wh_r, whz)
            p1 = (whx + math.cos(a1) * wh_r, wh_cy + math.sin(a1) * wh_r, whz)
            p2 = (p1[0], p1[1], whz + 0.55)
            p3 = (p0[0], p0[1], whz + 0.55)
            _add_quad_world(sc, [p0, p1, p2, p3], "MillTimberDark", uv_scale=0.5)
            _add_quad_world(sc, [(p0[0], p0[1], whz - 0.55), (p1[0], p1[1], whz - 0.55), p1, p0], "MillTimberDark", uv_scale=0.5)
        # spokes
        for k in range(6):
            a = 2.0 * math.pi * k / 6.0
            px = whx + math.cos(a) * wh_r * 0.9
            py = wh_cy + math.sin(a) * wh_r * 0.9
            _add_quad_world(sc, [(whx, wh_cy, whz - 0.15), (px, py, whz - 0.15), (px, py, whz + 0.15), (whx, wh_cy, whz + 0.15)], "MillTimberDark", uv_scale=0.6)

    # ---- 4. Weir crest, sluice piers, sluice gates & terrain-hugging spillway foam
    # NOTE: no opaque water plane here -- the Fulda channel uses the live DriveSim Sierra Water surface.
    # Sluice piers + weir crest wall (all verified clear of GM_ASPHALT); built BEFORE foam/gravel so cells skip them.
    PIER_BOXES = [
        (6137.0, -2535.0, 2.2, 3.4, 3.8),
        (6146.0, -2536.5, 1.8, 3.2, 3.6),
        (6156.0, -2542.0, 2.4, 3.6, 4.0),
        (6167.0, -2550.5, 2.0, 3.2, 3.4),
    ]
    WEIR_BOXES = [
        (6138.8, 6152.2, -2533.6, -2531.2),
        (6137.0, 6167.0, -2531.8, -2530.4),
    ]

    def _near_weir_struct(x, z, margin=0.22):
        for px, pz, w, d, _hh in PIER_BOXES:
            if abs(x - px) < w * 0.5 + margin and abs(z - pz) < d * 0.5 + margin:
                return True
        for x0_, x1_, z0_, z1_ in WEIR_BOXES:
            if x0_ - margin <= x <= x1_ + margin and z0_ - margin <= z <= z1_ + margin:
                return True
        return False

    for px, pz, w, d, hh in PIER_BOXES:
        if not _box_clear(sc, px - w * 0.5, px + w * 0.5, pz - d * 0.5, pz + d * 0.5, margin_m=0.2):
            continue
        gy = sc.ground_y(px, pz)
        top_y = max(gy + hh, 140.0)
        _add_box_world(sc, px - w * 0.5, px + w * 0.5, gy - 2.2, top_y, pz - d * 0.5, pz + d * 0.5, "WeirConcrete", uv_scale=0.4)
        _add_box_world(sc, px - w * 0.5 - 0.1, px + w * 0.5 + 0.1, top_y, top_y + 0.25, pz - d * 0.5 - 0.1, pz + d * 0.5 + 0.1, "PowerConcreteDark")
        # steel sluice guide rails on upstream face of each pier
        _add_box_world(sc, px - 0.09, px + 0.09, gy - 1.6, top_y + 0.2, pz - d * 0.5 - 0.13, pz - d * 0.5 - 0.03, "MillTimberDark")
    for x0_, x1_, z0_, z1_ in WEIR_BOXES:
        if _box_clear(sc, x0_, x1_, z0_, z1_, margin_m=0.2):
            gy_c = sc.ground_y(0.5 * (x0_ + x1_), 0.5 * (z0_ + z1_))
            _add_box_world(sc, x0_, x1_, gy_c - 2.5, 139.9 if z1_ < -2532.0 else 139.7, z0_, z1_, "WeirConcrete", uv_scale=0.45)
    # Sluice gate steel/timber wickets between piers
    for gx0, gx1, gz in [(6140.2, 6154.2, -2542.5), (6158.0, 6166.0, -2550.0)]:
        for k in range(6):
            bx = gx0 + (gx1 - gx0) * k / 5.0
            if _box_clear(sc, bx - 0.12, bx + 0.12, gz - 0.18, gz + 0.18, margin_m=0.15):
                gy = sc.ground_y(bx, gz)
                _add_box_world(sc, bx - 0.10, bx + 0.10, gy - 1.0, 139.8, gz - 0.16, gz + 0.16, "MillTimberDark")

    # ---- Cycle 4: crisp whitewater foam + exposed dry/wet bank gravel-bar edges (live Sierra Water 100% uncovered)
    def _foam_cell(ax, bx, az, bz):
        cxm, czm = 0.5 * (ax + bx), 0.5 * (az + bz)
        if _near_weir_struct(cxm, czm, 0.25):
            return
        pts = [(ax, az), (bx, az), (bx, bz), (ax, bz)]
        if any(sc.is_asphalt(px, pz) for px, pz in pts):
            return
        if sc.is_asphalt(cxm, az) or sc.is_asphalt(cxm, bz) or sc.is_asphalt(ax, czm) or sc.is_asphalt(bx, czm):
            return
        gs = [sc.ground_y(px, pz) for px, pz in pts]
        min_gy = min(gs)
        # conservative ground sample across full cell bounds for levitation safety (lift <= 0.044 m)
        samp = list(gs) + [sc.ground_y(ax, czm), sc.ground_y(bx, czm), sc.ground_y(cxm, az), sc.ground_y(cxm, bz), sc.ground_y(cxm, czm)]
        fsb_min = min(samp)
        lift = min(0.044, max(0.010, 0.052 + min_gy - fsb_min))
        ys = [g + lift for g in gs]
        _add_quad_world(sc, [(ax, ys[0], az), (bx, ys[1], az), (bx, ys[2], bz), (ax, ys[3], bz)],
                        "WeirFoamWhite", up=True, uv_scale=0.7)

    # 4a. Mill-race trough whitewater chute just downstream of the weir crest & piers (x 6148..6174, z -2560..-2524)
    for ix in range(19):
        ax = 6148.0 + ix * 1.35
        bx = ax + 1.35
        for iz in range(45):
            az = -2584.0 + iz * 1.35
            bz = az + 1.35
            cxm, czm = 0.5 * (ax + bx), 0.5 * (az + bz)
            gc = sc.ground_y(cxm, czm)
            if gc > 137.06:
                continue
            # elongated whitewater streaks: sparse organic skips only at shallow edges
            if (ix * 3 + iz * 5) % 9 == 0 and gc > 136.75:
                continue
            _foam_cell(ax, bx, az, bz)
    # 4b. North Fulda weir lip / basin whitewater fan (x 6184..6228, z -2494..-2456) along the low-water shelf
    for ix in range(16):
        ax = 6181.0 + ix * 2.15
        bx = ax + 2.15
        for iz in range(15):
            az = -2496.0 + iz * 2.15
            bz = az + 2.15
            cxm, czm = 0.5 * (ax + bx), 0.5 * (az + bz)
            gc = sc.ground_y(cxm, czm)
            if gc > 137.16:
                continue
            gs = [sc.ground_y(ax, az), sc.ground_y(bx, az), sc.ground_y(bx, bz), sc.ground_y(ax, bz)]
            if max(gs) - min(gs) > 0.78 or min(gs) < 136.30:
                continue
            if (ix * 2 + iz * 3) % 7 == 0:
                continue
            _foam_cell(ax, bx, az, bz)

    # 4c. Exposed bank gravel bars (dry pale shingle + wet darker rim just at water line) along both banks
    # of the mill race & north basin; strictly on bank shelf, leaving channel center water uncovered.
    def _gravel_cell(ax, bx, az, bz):
        cxm, czm = 0.5 * (ax + bx), 0.5 * (az + bz)
        if _near_weir_struct(cxm, czm, 0.3):
            return
        pts = [(ax, az), (bx, az), (bx, bz), (ax, bz)]
        if any(sc.is_asphalt(px, pz) for px, pz in pts):
            return
        gs = [sc.ground_y(px, pz) for px, pz in pts]
        # skip cells straddling inside-water piers/wickets or steep faces
        if max(gs) - min(gs) > 0.80 or min(gs) < 136.82 or max(gs) > 137.64:
            return
        gc = sc.ground_y(cxm, czm)
        mat = "WeirGravelDry" if gc >= 137.16 else "WeirGravelWet"
        lift = 0.032 if mat == "WeirGravelDry" else 0.028
        ys = [g + lift for g in gs]
        _add_quad_world(sc, [(ax, ys[0], az), (bx, ys[1], az), (bx, ys[2], bz), (ax, ys[3], bz)],
                        mat, up=True, uv_scale=0.8)

    # mill-race banks (x 6144..6228, z -2612..-2518)
    for ix in range(48):
        ax = 6144.0 + ix * 1.75
        bx = ax + 1.75
        for iz in range(40):
            az = -2612.0 + iz * 2.35
            bz = az + 2.35
            cxm, czm = 0.5 * (ax + bx), 0.5 * (az + bz)
            gc = sc.ground_y(cxm, czm)
            if not (136.86 <= gc <= 137.54):
                continue
            _gravel_cell(ax, bx, az, bz)
    # north basin east/west shore shelves (x 6178..6252, z -2488..-2444)
    for ix in range(24):
        ax = 6178.0 + ix * 2.2
        bx = ax + 2.2
        for iz in range(19):
            az = -2490.0 + iz * 2.3
            bz = az + 2.3
            cxm, czm = 0.5 * (ax + bx), 0.5 * (az + bz)
            gc = sc.ground_y(cxm, czm)
            if not (136.86 <= gc <= 137.50):
                continue
            _gravel_cell(ax, bx, az, bz)

    # ---- 5. Riverside benches + arched streetlamps + NVV stop + Cycle 4 cool wet-grey paver forecourt
    # Terrain-hugging weathered wet grey granite paver apron (strictly off asphalt; zero warm tan cast)
    _add_paver_strip(sc, 6037.4, 6043.4, -2548.0, -2522.0, cell=1.5, lift=0.07, banded=True)
    _add_paver_strip(sc, 6037.4, 6043.4, -2514.0, -2496.0, cell=1.5, lift=0.07, banded=True)
    # Forecourt / bus-stop boarding apron in camera foreground (extended east to x 6048.2 for full right-frame coverage)
    _add_paver_strip(sc, 6037.3, 6048.2, -2588.0, -2548.0, cell=1.35, lift=0.07, banded=True)
    _add_paver_strip(sc, 6042.8, 6048.2, -2548.0, -2538.0, cell=1.35, lift=0.07, banded=True)
    # Subtle paver joint bands + cool wet-granite curb blocks around the forecourt
    _add_forecourt_joint_lines(sc, 6038.2, 6047.4, -2586.5, -2549.0, z_steps=5, x_lines=[6039.5, 6041.9, 6044.3, 6046.2], lift=0.079)
    _add_weathered_curb_line(sc, (6037.7, -2548.2), (6037.9, -2586.5), block_len=1.25, w=0.24, top_h=0.14, mat="WetGraniteBlockDE")
    _add_weathered_curb_line(sc, (6048.1, -2548.6), (6048.1, -2586.8), block_len=1.25, w=0.22, top_h=0.12, mat="WetGraniteBlockDE")
    _add_weathered_curb_line(sc, (6038.6, -2586.8), (6047.75, -2586.8), block_len=1.15, w=0.22, top_h=0.12, mat="WetGraniteBlockDE")
    # Close-range glass bus shelter centered cleanly inside the sv_commons_01 frame (px ~390-650, not clipped at left edge)
    SHELTER_C = (6040.2, -2555.0)
    sc.add_bus_shelter(SHELTER_C, yaw=-90.0, bays=1, style="de_glass_dark")
    # Standalone timber/steel waiting bench beside the shelter, facing the road/shelter
    if _box_clear(sc, 6042.7, 6044.5, -2559.0, -2557.0, margin_m=0.15):
        furniture_de.add_german_park_bench(sc, (6043.6, -2558.0), yaw=90.0, length=1.8)
    # NVV stop pylon just left of the shelter frame (px ~300, beside boarding area)
    if _box_clear(sc, 6038.2, 6038.9, -2555.25, -2554.55, margin_m=0.10):
        furniture_de.add_nvv_stop_pylon(sc, (6038.55, -2554.9), yaw=-90.0)
    # Galvanized steel bike rack beside the forecourt north edge
    _add_bike_rack(sc, 6046.4, -2558.6, yaw_deg=8.0, hoops=4, spacing=0.78)
    # Roadside German StVO signage (compact 3-panel atlas: zero extra StvoSignsAtlasDE PNG bloat) + blue mill directional sign
    for sx_sg, sz_sg, yaw_sg, pidx_sg in [
        (6038.05, -2546.2, -90.0, 0),
        (6038.05, -2552.6, -90.0, 2),
        (6038.15, -2558.6, -90.0, 1),
    ]:
        if _box_clear(sc, sx_sg - 0.25, sx_sg + 0.25, sz_sg - 0.25, sz_sg + 0.25, margin_m=0.12):
            _add_stvo_plate(sc, sx_sg, sz_sg, yaw_sg, pidx_sg, height=2.25)
    # Blue directional tourist sign "NEUE MUEHLE >" on twin steel posts at forecourt entrance
    if _box_clear(sc, 6038.1, 6038.9, -2564.4, -2563.6, margin_m=0.12):
        dg = sc.ground_y(6038.5, -2564.0)
        dir_key = sc.mat_bank.make_shop_sign_tex("NEUE MUEHLE  >", bg_rgb=(22, 86, 146), fg_rgb=(246, 248, 250))
        for px_d in (6038.22, 6038.78):
            _add_box_world(sc, px_d - 0.035, px_d + 0.035, dg - 0.35, dg + 2.35, -2564.03, -2563.97, "GalvSteelDE", skip_bottom=True)
        # south face (camera-facing) + north face (reverse)
        _add_sign_quad(sc, 6038.5, -2563.92, dg + 1.72, dg + 2.24, 1.62, -1.0, 0.0, dir_key)
        _add_sign_quad(sc, 6038.5, -2564.08, dg + 1.72, dg + 2.24, 1.62, 1.0, 0.0, dir_key)
    # Park bench + planter + litter bin near the forecourt edge
    if _box_clear(sc, 6041.4, 6043.2, -2538.6, -2537.4, margin_m=0.2):
        furniture_de.add_german_park_bench(sc, (6042.3, -2538.0), yaw=0.0, length=1.8)
    if _box_clear(sc, 6040.8, 6042.0, -2533.6, -2532.4, margin_m=0.2):
        furniture_de.add_hex_concrete_planter(sc, (6041.4, -2533.0), yaw=15.0, with_shrub=False, seed=83)
        _add_low_shrub(sc, 6041.4, -2533.0, rad=0.46, hh=1.02)
    if _box_clear(sc, 6043.8, 6044.4, -2545.8, -2545.2, margin_m=0.15):
        furniture_de.add_stvo_bollard(sc, (6044.1, -2545.5), yaw=0.0, style="drop_post")
    for bx, bz, byaw in [(6124.0, -2506.0, 10.0), (6126.0, -2538.0, -15.0)]:
        if _box_clear(sc, bx - 1.2, bx + 1.2, bz - 1.2, bz + 1.2, margin_m=0.5):
            furniture_de.add_german_park_bench(sc, (bx, bz), yaw=byaw, length=1.8)
    # Arched streetlamps along riverside (only at verified clear stations)
    for lx, lz in [(6108.0, -2496.0), (6107.0, -2520.0), (6106.0, -2545.0), (6104.0, -2568.0)]:
        if _box_clear(sc, lx - 1.2, lx + 1.2, lz - 1.2, lz + 1.2, margin_m=0.4):
            sc.add_lamp_row([(lx, lz)], spacing=24.0, style="de_galv_led", min_dedup_m=14.0, height=7.6)
    # Bus stop NVV pylon near (6040.08, -2503.11) and (6029.4, -2519.2) if clear
    for px, pz in [(6040.08, -2503.11), (6029.4, -2519.2)]:
        if _box_clear(sc, px - 0.45, px + 0.45, pz - 0.45, pz + 0.45, margin_m=0.35):
            furniture_de.add_nvv_stop_pylon(sc, (px, pz), yaw=15.0)

    # ---- 6. Fulda weir riprap banks & riverside foot/cycle path + riparian meadow variation
    # 6a. Weir riprap boulder aprons on both banks of the mill race (z -2528..-2630, x 6142..6208),
    # kept strictly off GM_ASPHALT and on the true bank slope (ground_y 137.1..138.45, >0.35m slope).
    for rp_z in range(-2528, -2631, -6):
        for rp_x in range(6142, 6211, 5):
            if sc.is_asphalt(rp_x, rp_z):
                continue
            gy = sc.ground_y(rp_x, rp_z)
            if not (137.15 <= gy <= 138.45):
                continue
            # require actual steep bank (at least one neighbour dropping/rising > 0.35 m)
            slp = max(abs(sc.ground_y(rp_x - 3, rp_z) - gy), abs(sc.ground_y(rp_x + 3, rp_z) - gy),
                      abs(sc.ground_y(rp_x, rp_z - 3) - gy), abs(sc.ground_y(rp_x, rp_z + 3) - gy))
            if slp < 0.35:
                continue
            # emit 2-3 irregular faceted rock blocks hugging the bank (no floating/detached parts)
            for k_rock in range(2):
                ox = ((rp_x * 3 + rp_z * 5 + k_rock * 7) % 11 - 5) * 0.22
                oz = ((rp_x * 5 - rp_z * 3 + k_rock * 9) % 11 - 5) * 0.22
                rx, rz = rp_x + ox, rp_z + oz
                rw_r = 0.62 + 0.26 * (((rp_x + rp_z + k_rock * 3) % 7) / 6.0)
                if sc.is_asphalt(rx, rz):
                    continue
                rg = sc.ground_y(rx, rz)
                if rg < 137.0:
                    continue
                # low irregular polygonal boulder: octagon in XZ with 3 tiered rings
                rk_m = (rp_x // 5 + rp_z // 6 + k_rock) % 3
                mat_r = "RiprapRockLight" if rk_m == 0 else ("PowerConcreteDark" if rk_m == 1 else "WeirConcrete")
                segs_r = 6
                ring0 = []
                ring1 = []
                ring2 = []
                for k_s in range(segs_r):
                    ang = 2 * math.pi * k_s / segs_r + 0.3 * ((rp_x + k_rock) % 3)
                    rad_k = rw_r * (0.82 + 0.26 * (((k_s * 5 + rp_x + rp_z) % 4) / 3.0))
                    px_ = rx + math.cos(ang) * rad_k
                    pz_ = rz + math.sin(ang) * rad_k
                    ring0.append((px_, rg - 0.30, pz_))
                    ring1.append((px_ * 0.92 + rx * 0.08, rg + 0.34 + 0.10 * ((k_s + rp_x) % 2), pz_ * 0.92 + rz * 0.08))
                    ring2.append((rx + math.cos(ang) * rad_k * 0.45, rg + 0.52 + 0.08 * ((k_s + rp_z) % 2), rz + math.sin(ang) * rad_k * 0.45))
                for k_s in range(segs_r):
                    kn = (k_s + 1) % segs_r
                    _add_quad_world(sc, [ring0[kn], ring0[k_s], ring1[k_s], ring1[kn]], mat_r, uv_scale=0.7)
                    _add_quad_world(sc, [ring1[kn], ring1[k_s], ring2[k_s], ring2[kn]], mat_r, up=True, uv_scale=0.7)
                ctr_r = (rx, rg + 0.58, rz)
                for k_s in range(segs_r):
                    kn = (k_s + 1) % segs_r
                    _add_tri_world(sc, ctr_r, ring2[k_s], ring2[kn], mat_r, up=True, uv_scale=0.7)
    # 6b. East-bank riverside foot/cycle path along the Fulda (terrain-hugging granite/grassbound trail,
    # strictly off GM_ASPHALT, z -2380..-2900). Smooth polyline from bank scan.
    bank_path = [
        (6312.0, -2380.0), (6308.0, -2400.0), (6296.0, -2420.0), (6292.0, -2440.0),
        (6298.0, -2460.0), (6302.0, -2480.0), (6310.0, -2500.0), (6311.0, -2520.0),
        (6311.0, -2540.0), (6311.0, -2560.0), (6312.0, -2580.0), (6314.0, -2600.0),
        (6314.0, -2620.0), (6308.0, -2640.0), (6300.0, -2660.0), (6298.0, -2680.0),
        (6298.0, -2700.0), (6297.0, -2720.0), (6295.0, -2740.0), (6298.0, -2760.0),
        (6308.0, -2780.0), (6312.0, -2800.0), (6308.0, -2820.0), (6298.0, -2840.0),
        (6297.0, -2860.0), (6294.0, -2880.0), (6291.0, -2900.0),
    ]
    _add_riverside_path(sc, bank_path, width=2.3, lift=0.05)
    # 6c. Riparian meadow variation patches on both banks (low-cost mottled olive/dry grass quads
    # hugging terrain above 138.0 m and strictly off asphalt).
    _add_meadow_patches(sc, (6150.0, 6335.0, -2910.0, -2370.0), cell=11.5, lift=0.045, skip_river=True)
    _add_meadow_patches(sc, (5880.0, 6065.0, -2730.0, -2390.0), cell=13.0, lift=0.045, skip_river=True)


def _add_riverside_path(sc, pts, width=2.2, lift=0.05):
    """Terrain-hugging riverside foot/cycle path made of compact gravel/granite strips (strictly off asphalt)."""
    hw = width * 0.5
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 0.8:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        n_st = max(1, int(round(L / 4.0)))
        for k in range(n_st):
            t0, t1 = k / n_st, (k + 1) / n_st
            ax, az = x0 + dx * t0, z0 + dz * t0
            bx, bz = x0 + dx * t1, z0 + dz * t1
            # split width into 2 strips so path hugs crowned banks
            for sw_i in (-1, 1):
                o0, o1 = (0.0, hw) if sw_i < 0 else (-hw, 0.0)
                p0 = (ax + nx * o0, az + nz * o0)
                p1 = (bx + nx * o0, bz + nz * o0)
                p2 = (bx + nx * o1, bz + nz * o1)
                p3 = (ax + nx * o1, az + nz * o1)
                if any(sc.is_asphalt(p[0], p[1]) for p in (p0, p1, p2, p3)):
                    continue
                ys = [sc.ground_y(p[0], p[1]) + lift for p in (p0, p1, p2, p3)]
                # skip near-vertical cliff faces (<136.9 m)
                if min(ys) < 137.0:
                    continue
                mat = "concrete_block_de" if (k % 2 == 0) else "granite_de"
                _add_quad_world(sc, [(p0[0], ys[0], p0[1]), (p1[0], ys[1], p1[1]),
                                     (p2[0], ys[2], p2[1]), (p3[0], ys[3], p3[1])],
                                mat, up=True, uv_scale=0.55)
            # thin weathered edge borders on west/east side of path
            for sgn in (-1, 1):
                e0 = (ax + nx * hw * sgn, az + nz * hw * sgn)
                e1 = (bx + nx * hw * sgn, bz + nz * hw * sgn)
                q0 = (e0[0] - nx * 0.16 * sgn, e0[1] - nz * 0.16 * sgn)
                q1 = (e1[0] - nx * 0.16 * sgn, e1[1] - nz * 0.16 * sgn)
                if any(sc.is_asphalt(p[0], p[1]) for p in (e0, e1, q0, q1)):
                    continue
                ys = [sc.ground_y(e0[0], e0[1]) + lift + 0.015, sc.ground_y(e1[0], e1[1]) + lift + 0.015,
                      sc.ground_y(q1[0], q1[1]) + lift + 0.015, sc.ground_y(q0[0], q0[1]) + lift + 0.015]
                if min(ys) < 137.0:
                    continue
                _add_quad_world(sc, [(q0[0], ys[3], q0[1]), (q1[0], ys[2], q1[1]),
                                     (e1[0], ys[1], e1[1]), (e0[0], ys[0], e0[1])],
                                "CurbJointDark", up=True, uv_scale=0.7)


def _add_meadow_patches(sc, rect, cell=12.0, lift=0.045, skip_river=True):
    """Subtle mottled meadow/grass variation patches hugging terrain (never over water <137.9m or asphalt)."""
    x0, x1, z0, z1 = rect
    nx = max(1, int(round((x1 - x0) / cell)))
    nz = max(1, int(round((z1 - z0) / cell)))
    for ix in range(nx):
        ax = x0 + (x1 - x0) * ix / nx
        bx = x0 + (x1 - x0) * (ix + 1) / nx
        for iz in range(nz):
            az = z0 + (z1 - z0) * iz / nz
            bz = z0 + (z1 - z0) * (iz + 1) / nz
            hsh = (ix * 37 + iz * 91 + int(x0)) % 11
            if hsh not in (1, 4, 7, 9):
                continue
            # shrink patch slightly so ground texture blends around it
            cx, cz = 0.5 * (ax + bx), 0.5 * (az + bz)
            sx, sz = (bx - ax) * 0.42, (bz - az) * 0.42
            pts = [(cx - sx, cz - sz), (cx + sx, cz - sz), (cx + sx, cz + sz), (cx - sx, cz + sz)]
            if any(sc.is_asphalt(p[0], p[1]) for p in pts):
                continue
            gys = [sc.ground_y(p[0], p[1]) for p in pts]
            if skip_river and min(gys) < 137.9:
                continue
            if max(gys) - min(gys) > 3.0:
                continue
            mat = "MeadowOlive" if hsh in (1, 7) else "MeadowDry"
            ys = [g + lift for g in gys]
            _add_quad_world(sc, [(pts[0][0], ys[0], pts[0][1]), (pts[1][0], ys[1], pts[1][1]),
                                 (pts[2][0], ys[2], pts[2][1]), (pts[3][0], ys[3], pts[3][1])],
                            mat, up=True, uv_scale=0.35)


# ==============================================================================
# Streets, crosswalks, sidewalks, parking, furniture
# ==============================================================================

def _add_rm_zebra(sc: MapScene, p0, p1, width=3.0):
    """Zebra crossing using RM_ZebraWhite capped at +0.018 m above live asphalt (audit-safe)."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 0.5:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    bar_w, gap = 0.50, 0.50
    margin = 0.25
    usable = max(1.0, L - 2.0 * margin)
    n_bars = max(2, int(usable / (bar_w + gap)))
    pitch = usable / n_bars
    for b in range(n_bars):
        uc = margin + (b + 0.5) * pitch
        ua = max(0.05, uc - bar_w * 0.5)
        ub = min(L - 0.05, uc + bar_w * 0.5)
        va, vb = -width * 0.5, width * 0.5
        # subdivide along traffic (v) in 2 steps to hug road surface
        vs = [va, 0.5 * (va + vb), vb]
        for k in range(len(vs) - 1):
            v0, v1 = vs[k], vs[k + 1]
            pts = [
                (x0 + ux * ua + vx * v0, z0 + uz * ua + vz * v0),
                (x0 + ux * ua + vx * v1, z0 + uz * ua + vz * v1),
                (x0 + ux * ub + vx * v1, z0 + uz * ub + vz * v1),
                (x0 + ux * ub + vx * v0, z0 + uz * ub + vz * v0),
            ]
            # Only emit bars fully over asphalt
            if not all(sc.is_asphalt(p[0], p[1]) for p in pts):
                continue
            w3 = [(p[0], sc.road_y(p[0], p[1]) + 0.017, p[1]) for p in pts]
            _add_quad_world(sc, w3, "RM_ZebraWhite", up=True, uv_scale=1.0)


def _densify(pts, step=2.5):
    out = [pts[0]]
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / step)))
        for k in range(1, n + 1):
            t = k / n
            out.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    return out


def _clipped_road_edge(gt, eid, bbox, pad=1.5):
    x0, x1, z0, z1 = bbox
    r = None
    for rr in gt["fsb"]["road_edges"]:
        if rr["edge_id"] == eid:
            r = rr
            break
    if r is None:
        return []
    pts = [(float(p[0]), float(p[2])) for p in r["pts"]]
    if len(pts) < 2:
        return []
    dense = _densify(pts, 2.5)
    runs = []
    cur = []
    for p in dense:
        if x0 + pad <= p[0] <= x1 - pad and z0 + pad <= p[1] <= z1 - pad:
            cur.append(p)
        else:
            if len(cur) >= 4:
                runs.append(cur)
            cur = []
    if len(cur) >= 4:
        runs.append(cur)
    out = []
    for run in runs:
        L = sum(math.hypot(run[i + 1][0] - run[i][0], run[i + 1][1] - run[i][1]) for i in range(len(run) - 1))
        if L >= 8.0:
            out.append(run)
    return out


def _find_edge_sidewalk(sc, center_pts, side=1, width=1.8, offset=0.32, max_out=20.0):
    pts = _densify(center_pts, 2.5)
    n = len(pts)
    edge = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = pts[i1][0] - pts[i0][0]
        tz = pts[i1][1] - pts[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tl * side, tx / tl * side
        wx, wz = pts[i]
        d = 0.0
        found = None
        while d <= max_out:
            if not sc.is_asphalt(wx + nx * d, wz + nz * d):
                found = d
                break
            d += 0.2
        if found is None:
            edge.append(None)
            continue
        de = found + offset
        ok = True
        for k in range(4):
            dd = de + width * k / 3.0 + 0.08
            if sc.is_asphalt(wx + nx * dd, wz + nz * dd):
                ok = False
                break
        edge.append((wx + nx * de, wz + nz * de) if ok else None)
    return edge


def _extract_runs(edge, max_jump=10.0, min_len=14.0):
    runs = []
    cur = []
    for i, p in enumerate(edge):
        if p is not None:
            if cur and math.hypot(p[0] - cur[-1][0], p[1] - cur[-1][1]) > max_jump:
                if len(cur) >= 3:
                    runs.append(cur)
                cur = [p]
            else:
                cur.append(p)
        else:
            if len(cur) >= 3:
                runs.append(cur)
            cur = []
    if len(cur) >= 3:
        runs.append(cur)
    out = []
    for run in runs:
        L = sum(math.hypot(run[i + 1][0] - run[i][0], run[i + 1][1] - run[i][1]) for i in range(len(run) - 1))
        if L >= min_len:
            out.append(run)
    return out


def _add_clean_sidewalk(sc, run, side=1, width=1.85, curb_h=0.12):
    """Wave-free compact curb+sidewalk built on smooth_road_edge_y (no bumpy FSB max_ground overlay).

    run: polyline of curb-edge points outside GM_ASPHALT (offset >= 0.28 m from asphalt edge).
    Outward normal direction = left normal of tangent * side (matching _find_edge_sidewalk).
    """
    if len(run) < 2:
        return False
    # Verify run itself and its width band are clear of asphalt
    for p in run:
        if sc.is_asphalt(p[0], p[1]):
            return False
    n = len(run)
    if n < 2:
        return False
    # Pre-check segment width bands
    for i in range(n - 1):
        x0, z0 = run[i]
        x1, z1 = run[i + 1]
        tx_s, tz_s = x1 - x0, z1 - z0
        tl = math.hypot(tx_s, tz_s) or 1.0
        nx_s, nz_s = -tz_s / tl * side, tx_s / tl * side
        for t in (0.0, 0.5, 1.0):
            ex, ez = x0 + tx_s * t, z0 + tz_s * t
            for off in (0.0, curb_w * 0.5 if False else 0.10, width * 0.5, width):
                if sc.is_asphalt(ex + nx_s * off, ez + nz_s * off):
                    return False
    prof = smooth_road_edge_y(sc.fsb, run, sigma_m=7.0, max_curv=0.006, curb_h=curb_h)
    p_xz = [(float(x), float(z)) for x, z in prof["pts_xz"]]
    y_road = [float(v) for v in prof["y_road"]]
    y_top = [float(v) for v in prof["y_top"]]
    n = len(p_xz)
    if n < 2:
        return False
    # Smooth normals along arc length
    normals = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = p_xz[i1][0] - p_xz[i0][0]
        tz = p_xz[i1][1] - p_xz[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        normals.append((-tz / tl * side, tx / tl * side))
    # Cumulative arc length
    s_acc = [0.0]
    for i in range(1, n):
        s_acc.append(s_acc[-1] + math.hypot(p_xz[i][0] - p_xz[i - 1][0], p_xz[i][1] - p_xz[i - 1][1]))
    uv_m = float(sc.mesh.uv_meters)
    inv_uv = 1.0 / uv_m
    curb_w = 0.16
    bev = min(0.03, curb_h * 0.35, curb_w * 0.3)
    skirt = 0.35

    def pt(i, off, y):
        nx, nz = normals[i]
        return (p_xz[i][0] + nx * off, y, p_xz[i][1] + nz * off)

    def strip(i, a0, y0a, a1, y1a, a0b, y0b, a1b, y1b, mat, flip_uv=False):
        # quad between station i (inner a, outer b) and i+1
        # Let's define cross-section pairs: (off_in, y_in) and (off_out, y_out) at each station
        p00 = sc.to_local(*pt(i, a0, y0a))
        p01 = sc.to_local(*pt(i, a1, y1a))
        p10 = sc.to_local(*pt(i + 1, a0b, y0b))
        p11 = sc.to_local(*pt(i + 1, a1b, y1b))
        v0, v1 = s_acc[i] * inv_uv, s_acc[i + 1] * inv_uv
        w_m = max(0.01, math.hypot(a1 - a0, y1a - y0a)) * inv_uv
        # ensure upward normal for top surfaces (caller controls y ordering)
        e1 = (p10[0] - p00[0], p10[1] - p00[1])
        e2 = (p01[0] - p00[0], p01[1] - p00[1])
        cross_z = e1[0] * e2[1] - e1[1] * e2[0]
        if cross_z >= 0.0:
            pts = (p00, p10, p11, p01)
            uvs = [(0.0, v0), (0.0, v1), (w_m, v1), (w_m, v0)]
        else:
            pts = (p00, p01, p11, p10)
            uvs = [(0.0, v0), (w_m, v0), (w_m, v1), (0.0, v1)]
        idxs = [sc.mesh.add_vert(*p) for p in pts]
        sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=True)

    for i in range(n - 1):
        yr0, yr1 = y_road[i], y_road[i + 1]
        yt0, yt1 = y_top[i], y_top[i + 1]
        # 1) Buried road-side skirt (vertical)
        p00 = sc.to_local(*pt(i, 0.0, yr0 - skirt))
        p10 = sc.to_local(*pt(i + 1, 0.0, yr1 - skirt))
        p11 = sc.to_local(*pt(i + 1, 0.0, yt1 - bev))
        p01 = sc.to_local(*pt(i, 0.0, yt0 - bev))
        idxs = [sc.mesh.add_vert(*p) for p in (p00, p10, p11, p01)]
        sc.mesh.add_face(idxs, "granite_de", uvs=[(0.0, s_acc[i] * inv_uv), (0.0, s_acc[i + 1] * inv_uv),
                                                  (0.12 * inv_uv, s_acc[i + 1] * inv_uv), (0.12 * inv_uv, s_acc[i] * inv_uv)], smooth=True)
        # 2) Curb bevel + flat top (0..curb_w) at y_top (granite_de PBR, smooth profile)
        strip(i, 0.0, yt0 - bev, bev, yt0, 0.0, yt1 - bev, bev, yt1, "granite_de")
        strip(i, bev, yt0, curb_w, yt0, bev, yt1, curb_w, yt1, "granite_de")
        # 3) Paver sidewalk top (curb_w..width)
        strip(i, curb_w, yt0 + 0.004, width, yt0 + 0.004, curb_w, yt1 + 0.004, width, yt1 + 0.004, "concrete_block_de")
        # 4) Outer buried skirt down to ground - 0.35m
        g_out0 = min(sc.ground_y(*pt(i, width + 0.05, 0)[0::2]) if False else sc.ground_y(p_xz[i][0] + normals[i][0] * (width + 0.05),
                                                                                          p_xz[i][1] + normals[i][1] * (width + 0.05)) - 0.35, yr0 - skirt)
        g_out1 = min(sc.ground_y(p_xz[i + 1][0] + normals[i + 1][0] * (width + 0.05),
                                 p_xz[i + 1][1] + normals[i + 1][1] * (width + 0.05)) - 0.35, yr1 - skirt)
        q00 = sc.to_local(*pt(i, width, g_out0))
        q00t = sc.to_local(*pt(i, width, yt0 + 0.004))
        q10 = sc.to_local(*pt(i + 1, width, g_out1))
        q10t = sc.to_local(*pt(i + 1, width, yt1 + 0.004))
        idxs = [sc.mesh.add_vert(*p) for p in (q00, q10, q10t, q00t)]
        sc.mesh.add_face(idxs, "concrete_block_de", uvs=[(0.0, s_acc[i] * inv_uv), (0.0, s_acc[i + 1] * inv_uv),
                                                         (0.4, s_acc[i + 1] * inv_uv), (0.4, s_acc[i] * inv_uv)], smooth=True)
    return True


def _add_road_sidewalks(sc: MapScene, gt, edge_sides, bbox, width=1.85, curb_h=0.12):
    """Follow real FSB road edges within block bbox and emit wave-free curb+paver sidewalks strictly off asphalt."""
    for eid, side in edge_sides:
        for cpts in _clipped_road_edge(gt, eid, bbox, pad=1.2):
            edge = _find_edge_sidewalk(sc, cpts, side=side, width=width, offset=0.34)
            for run in _extract_runs(edge, max_jump=7.0, min_len=10.0):
                # Split into clean sub-runs where every segment stays off asphalt (avoid junction corner cuts)
                clean = []
                cur = []
                for i, p in enumerate(run):
                    if i == 0 or not cur:
                        cur.append(p)
                        continue
                    x0, z0 = cur[-1]
                    x1, z1 = p
                    ok = True
                    for t in (0.25, 0.5, 0.75, 1.0):
                        qx, qz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
                        if sc.is_asphalt(qx, qz):
                            ok = False
                            break
                    if ok:
                        cur.append(p)
                    else:
                        if len(cur) >= 2:
                            clean.append(cur)
                        cur = [p]
                if len(cur) >= 2:
                    clean.append(cur)
                for cr in clean:
                    L = sum(math.hypot(cr[k + 1][0] - cr[k][0], cr[k + 1][1] - cr[k][1]) for k in range(len(cr) - 1))
                    if L >= 8.0:
                        _add_clean_sidewalk(sc, cr, side=side, width=width, curb_h=curb_h)


def _place_bus_stop(sc: MapScene, stops_xy, yaw=0.0):
    for sx, sz in stops_xy:
        # pylon first at exact stop if clear
        if _box_clear(sc, sx - 0.45, sx + 0.45, sz - 0.45, sz + 0.45, margin_m=0.35):
            furniture_de.add_nvv_stop_pylon(sc, (sx, sz), yaw=yaw)
        # 1-bay shelter clear search (footprint ~3.2 x 2.4)
        found = None
        for rad in (2.5, 4.0, 6.0, 8.0, 11.0):
            for deg in range(0, 360, 20):
                a = math.radians(deg)
                tx = sx + math.cos(a) * rad
                tz = sz + math.sin(a) * rad
                if _box_clear(sc, tx - 2.2, tx + 2.2, tz - 1.9, tz + 1.9, margin_m=0.35):
                    found = (tx, tz)
                    break
            if found:
                break
        if found:
            try:
                sc.add_bus_shelter(found, yaw=yaw, bays=1, style="de_glass_dark")
            except Exception:
                pass
            # bench near shelter
            bx, bz = found[0] - 2.2, found[1] + 1.5
            if _box_clear(sc, bx - 1.1, bx + 1.1, bz - 1.1, bz + 1.1, margin_m=0.35):
                furniture_de.add_german_park_bench(sc, (bx, bz), yaw=yaw, length=1.7)


def _try_tree(sc: MapScene, placed, x, z, species="linden", scale=0.88, sep=7.0, bld_rects=None):
    if sc.is_asphalt(x, z):
        return False
    # Never place trees inside the Fulda river / weir water channel (terrain < 137.95 m)
    if sc.ground_y(x, z) < 137.95:
        return False
    for px, pz in placed:
        if math.hypot(x - px, z - pz) < sep:
            return False
    if bld_rects:
        for (bx0, bx1, bz0, bz1) in bld_rects:
            if bx0 - 1.2 <= x <= bx1 + 1.2 and bz0 - 1.2 <= z <= bz1 + 1.2:
                return False
    if species == "pine":
        species = "conifer"
    if species not in ("linden", "oak", "birch", "conifer"):
        species = "linden"
    e = sc.add_tree((x, z), species=species, scale=scale, yaw_deg=float((int(x * 3 + z * 7)) % 360))
    if isinstance(e, dict):
        e["species"] = species
    placed.append((x, z))
    return True


def _add_low_shrub(sc: MapScene, cx, cz, rad=0.46, hh=1.02):
    """Low solid green shrub dome sitting inside a concrete planter (replaces FurnDE_PlanterShrub PNG bloat)."""
    gy = sc.ground_y(cx, cz)
    _add_solid_tower(sc, cx, cz, gy + 0.42, gy + hh, rad, rad * 0.58, "ShrubGreenDark", segs=8, cap_top=True)


def _add_forest(sc: MapScene, placed, rect, bld_rects, spacing=12.5, max_trees=58, sep_m=None):
    x0, x1, z0, z1 = rect
    n = 0
    gx = x0
    row_i = 0
    sep = float(sep_m) if sep_m is not None else spacing * 0.92
    while gx <= x1 and n < max_trees:
        gz = z0
        row_i2 = row_i
        while gz <= z1 and n < max_trees:
            # staggered half-offset rows for dense natural canopy packing (keeps >= sep_m)
            gx_j = gx + (0.5 * spacing if (row_i % 2 == 1) else 0.0)
            jx = ((math.sin(gx * 1.7 + gz * 0.9) + 1.0) * 0.5 - 0.5) * (spacing * 0.34)
            jz = ((math.cos(gx * 0.8 + gz * 1.9) + 1.0) * 0.5 - 0.5) * (spacing * 0.34)
            tx, tz = gx_j + jx, gz + jz
            if x0 <= tx <= x1 and z0 <= tz <= z1:
                sp = ["oak", "linden", "oak", "birch", "conifer", "linden", "oak"][(row_i + int(gz)) % 7]
                sc_val = 0.96 + 0.14 * (((row_i * 7 + int(gx)) % 5) / 4.0)
                if _try_tree(sc, placed, tx, tz, species=sp, scale=sc_val, sep=sep, bld_rects=bld_rects):
                    n += 1
            gz += spacing
        gx += spacing
        row_i += 1
    return n



def _prop_spot_ok(sc, x, z, rx, rz, placed_trees, relief_max=0.34, margin=0.45, tree_pad=2.2):
    """Guard terrain flatness, off-asphalt, and clearance from native trees for small furniture."""
    if sc.is_asphalt(x, z) or sc.ground_y(x, z) <= 137.95:
        return False
    if not _box_clear(sc, x - rx, x + rx, z - rz, z + rz, margin_m=margin):
        return False
    gys = [sc.ground_y(x + dx, z + dz) for dx in (-rx, 0.0, rx) for dz in (-rz, 0.0, rz)]
    if max(gys) - min(gys) > relief_max:
        return False
    for tx, tz in placed_trees:
        if abs(x - tx) < rx + tree_pad and abs(z - tz) < rz + tree_pad:
            return False
    return True



def _add_curated_street_furniture(sc, key, placed_trees):
    """Cycle 5: German post boxes, glass recycling banks, bike racks and benches along WHS & Kasseler Str."""
    try:
        if key == "metro_nord":
            if _prop_spot_ok(sc, 6712.0, -3226.0, 1.9, 0.75, placed_trees):
                furniture_de.add_glass_recycling_bank(sc, (6712.0, -3226.0), yaw=0.0, bins=("weiss", "braun", "gruen"))
            for px, pz in [(6662.0, -3226.0), (6692.0, -3242.0)]:
                if _prop_spot_ok(sc, px, pz, 0.42, 0.42, placed_trees):
                    furniture_de.add_deutsche_post_box(sc, (px, pz), yaw=0.0)
            if _prop_spot_ok(sc, 6530.0, -2930.0, 1.9, 0.8, placed_trees):
                _add_bike_rack(sc, 6530.0, -2930.0, yaw_deg=0.0, hoops=4, spacing=0.78)
        elif key == "werkstatt_sued":
            for rx_, rz_ in [(6564.0, -2638.0), (6654.0, -2638.0), (6604.0, -2638.5)]:
                if _prop_spot_ok(sc, rx_, rz_, 1.45, 0.75, placed_trees):
                    furniture_de.add_glass_recycling_bank(sc, (rx_, rz_), yaw=0.0, bins=("weiss", "braun"))
            if _prop_spot_ok(sc, 6640.0, -2645.0, 0.42, 0.42, placed_trees):
                furniture_de.add_deutsche_post_box(sc, (6640.0, -2645.0), yaw=0.0)
            for bx_, bz_, byaw_ in [(6538.0, -2920.0, 0.0), (6552.0, -2636.0, 0.0)]:
                if _prop_spot_ok(sc, bx_, bz_, 1.9, 0.8, placed_trees):
                    _add_bike_rack(sc, bx_, bz_, yaw_deg=byaw_, hoops=4, spacing=0.78)
            if _prop_spot_ok(sc, 6618.0, -2638.0, 1.1, 0.6, placed_trees, relief_max=0.22):
                furniture_de.add_german_park_bench(sc, (6618.0, -2638.0), yaw=0.0, length=1.8)
        elif key == "industriepark_nord":
            if _prop_spot_ok(sc, 6592.0, -2615.0, 0.42, 0.42, placed_trees):
                furniture_de.add_deutsche_post_box(sc, (6592.0, -2615.0), yaw=0.0)
            if _prop_spot_ok(sc, 6620.0, -2605.0, 1.45, 0.75, placed_trees):
                furniture_de.add_glass_recycling_bank(sc, (6620.0, -2605.0), yaw=0.0, bins=("weiss", "braun"))
            for bx_, bz_ in [(6620.0, -2575.0), (6634.0, -2585.0)]:
                if _prop_spot_ok(sc, bx_, bz_, 1.9, 0.8, placed_trees):
                    _add_bike_rack(sc, bx_, bz_, yaw_deg=0.0, hoops=4, spacing=0.78)
        elif key == "metropark_sued":
            if _prop_spot_ok(sc, 6660.0, -3452.0, 0.42, 0.42, placed_trees):
                furniture_de.add_deutsche_post_box(sc, (6660.0, -3452.0), yaw=0.0)
            for bx_, bz_ in [(6760.0, -3440.0), (6720.0, -3320.0)]:
                if _prop_spot_ok(sc, bx_, bz_, 1.9, 0.8, placed_trees):
                    _add_bike_rack(sc, bx_, bz_, yaw_deg=0.0, hoops=4, spacing=0.78)
    except Exception:
        pass


def _add_cart_corral(sc, wx, wz, yaw_deg=0.0, length=4.6, width=1.25, accent="MetroBlue"):
    """German steel shopping-cart corral (4 corner posts, twin side rails, branded end panels)."""
    gy = sc.ground_y(wx, wz)
    rad = math.radians(yaw_deg)
    c, s_ = math.cos(rad), math.sin(rad)

    def g(lx, ly):
        return (wx + lx * c - ly * s_, wz + lx * s_ + ly * c)

    lx_h, lz_h = length * 0.5, width * 0.5
    # 4 corner posts (5-seg steel posts buried -0.18 m)
    for plx, plz in ((-lx_h, -lz_h), (-lx_h, lz_h), (lx_h, -lz_h), (lx_h, lz_h)):
        px, pz = g(plx, plz)
        lx_, ly_, lz_ = sc.to_local(px, gy, pz)
        sc.mesh.add_cylinder_world(lx_, ly_, lz_ - 0.18, lz_ + 0.94, 0.036, "GalvSteelDE", segs=5, cap_top=True)
    # twin rails along both long sides
    for side in (-1.0, 1.0):
        ly = side * lz_h
        _wbox(sc, g, -lx_h, lx_h, ly - 0.022, ly + 0.022, gy + 0.48, gy + 0.52, "GalvSteelDE")
        _wbox(sc, g, -lx_h, lx_h, ly - 0.022, ly + 0.022, gy + 0.86, gy + 0.90, "GalvSteelDE")
    # end panels (brand accent) + mid divider panel
    for ex in (-lx_h, lx_h):
        _wbox(sc, g, ex - 0.025, ex + 0.025, -lz_h + 0.04, lz_h - 0.04, gy + 0.16, gy + 0.90, accent)
    _wbox(sc, g, -0.018, 0.018, -lz_h + 0.05, lz_h - 0.05, gy + 0.22, gy + 0.86, "GalvSteelDE")
    return True


def _add_cycle6_extras(sc, key, placed_trees):
    """Cycle 6: yard logistics real-life (dumpsters, cart corrals, bay paint, 2-3 parked cars, guard rails)."""
    def spot_ok(x, z, rx, rz, relief_max=0.22, margin=0.34, tree_pad=1.9):
        if sc.is_asphalt(x, z) or sc.ground_y(x, z) <= 137.95:
            return False
        if not _box_clear(sc, x - rx, x + rx, z - rz, z + rz, margin_m=margin):
            return False
        ys = [sc.ground_y(x + dx, z + dz) for dx in (-rx, 0.0, rx) for dz in (-rz, 0.0, rz)]
        if max(ys) - min(ys) > relief_max:
            return False
        for tx, tz in placed_trees:
            if abs(x - tx) < rx + tree_pad and abs(z - tz) < rz + tree_pad:
                return False
        return True

    def paint_line(x0, z0, x1, z1, w=0.13):
        xa, xb = sorted((x0, x1))
        za, zb = sorted((z0, z1))
        if abs(xb - xa) < 0.04 or abs(zb - za) < 0.04:
            return False
        return _add_paint_rect(sc, xa, xb, za, zb, mat="RM_PaintLineWhiteDE", lift=0.018, cell=2.4)

    def paint_box(x0, x1, z0, z1, w=0.13):
        paint_line(x0, z0, x1, z0 + w, w=w)          # south edge
        paint_line(x0, z1 - w, x1, z1, w=w)          # north edge
        paint_line(x0, z0, x0 + w, z1, w=w)          # west edge
        paint_line(x1 - w, z0, x1, z1, w=w)          # east edge

    if key == "metro_nord":
        # steel dumpsters on verified clear apron pockets beside the trailer row / west yard
        for dx_, dz_ in [(6686.0, -3234.0), (6640.0, -3246.0)]:
            if spot_ok(dx_, dz_, 1.65, 1.0, relief_max=0.20, margin=0.35, tree_pad=2.0):
                _add_dumpster(sc, dx_, dz_, yaw_deg=0.0, length=3.0, width=1.75, height=1.52, mat="PowerSteelBlue", lid_col="PowerConcreteDark")
        # cart corrals around METRO hall corners / entrance forecourt
        for cx_, cz_, yw_ in [(6579.5, -3157.0, 90.0), (6579.5, -3169.0, 90.0), (6730.0, -3163.0, 0.0)]:
            rx_, rz_ = (0.75, 2.55) if abs(yw_ - 90.0) < 1.0 else (2.55, 0.75)
            if spot_ok(cx_, cz_, rx_, rz_, relief_max=0.16, margin=0.32, tree_pad=1.8):
                _add_cart_corral(sc, cx_, cz_, yaw_deg=yw_, length=4.6, width=1.25, accent="MetroBlue")
        # 1 parked car in METRO west bay (bay stripes x 6597..6621, z -3250.8..-3243.9)
        if spot_ok(6619.0, -3247.0, 1.15, 2.45, relief_max=0.14, margin=0.22, tree_pad=1.6):
            _add_parked_car_lite(sc, 6619.0, -3247.0, yaw_deg=90.0, style="sedan", body_mat="VehWhiteDE", trim_mat="VehGreyDE")
        # guard rails at two flat junction corners
        for p0_, p1_ in [((6578.1, -3189.8), (6583.1, -3198.4)), ((6775.8, -3245.5), (6780.8, -3254.2))]:
            _add_guardrail_de(sc, p0_, p1_, n_posts=4)
    elif key == "metropark_sued":
        # METRO south-yard trailer row (4 grounded semi-trailers, original customer logo panels)
        metro_yard_logo = sc.mat_bank.make_shop_sign_tex("METRO", bg_rgb=(8, 46, 108), fg_rgb=(255, 208, 24))
        for tx_, tz_, tbm_, tsm_ in [
            (6654.0, -3316.0, "VehWhiteDE", "MetroBlue"),
            (6678.0, -3316.0, "VehGreyDE", "MetroBlue"),
            (6702.0, -3316.0, "VehWhiteDE", "MetroBlue"),
            (6724.0, -3316.0, "VehGreyDE", "MetroBlue"),
        ]:
            if _box_clear(sc, tx_ - 6.95, tx_ + 6.95, tz_ - 1.55, tz_ + 1.55, margin_m=0.35):
                ring = [sc.ground_y(tx_ + dx, tz_ + dz) for dx in (-6.8, 0.0, 6.8) for dz in (-1.2, 0.0, 1.2)]
                if max(ring) - min(ring) <= 0.45 and min(ring) > 137.95:
                    _add_semi_trailer(sc, tx_, tz_, 0.0, tbm_, tsm_, metro_yard_logo)
        # trailer-bay white lines (clear of FSB asphalt bands)
        paint_line(6642.5, -3320.5, 6735.5, -3320.5)
        for bx_ in (6647.0, 6661.0, 6671.0, 6685.0, 6695.0, 6709.0, 6717.0, 6731.0):
            paint_line(bx_, -3320.5, bx_, -3311.5)
        # dumpsters group beside south yard
        for dx_, dz_, ym_ in [(6648.0, -3328.0, 0.0), (6680.0, -3328.0, 0.0), (6646.0, -3340.0, 0.0)]:
            if spot_ok(dx_, dz_, 1.65, 1.0, relief_max=0.20, margin=0.35, tree_pad=2.0):
                _add_dumpster(sc, dx_, dz_, yaw_deg=ym_, length=3.0, width=1.75, height=1.52, mat="WerkBlue" if dx_ < 6670 else "PowerSteelBlue", lid_col="PowerConcreteDark")
        # yard floodlight masts (south trailer row illumination)
        for mx_, mz_, myaw_ in [(6650.0, -3334.0, 0.0), (6644.0, -3306.0, 0.0), (6742.0, -3306.0, 180.0)]:
            if _box_clear(sc, mx_ - 0.55, mx_ + 0.55, mz_ - 0.55, mz_ + 0.55, margin_m=0.40):
                ring = [sc.ground_y(mx_ + dx, mz_ + dz) for dx in (-0.5, 0.0, 0.5) for dz in (-0.5, 0.0, 0.5)]
                if max(ring) - min(ring) <= 0.30 and min(ring) > 137.95:
                    _add_floodlight_mast(sc, mx_, mz_, myaw_)
        # 3 parked cars in marked yard stalls + white stall outline paint
        for cx_, cz_, sty_, bm_ in [(6675.0, -3296.0, "wagon", "VehGreyDE"), (6700.0, -3300.0, "sedan", "VehWhiteDE"), (6740.0, -3296.0, "sedan", "VehBlueDE")]:
            if spot_ok(cx_, cz_, 2.65, 1.35, relief_max=0.14, margin=0.22, tree_pad=1.6):
                paint_box(cx_ - 2.65, cx_ + 2.65, cz_ - 1.35, cz_ + 1.35)
                _add_parked_car_lite(sc, cx_, cz_, yaw_deg=0.0, style=sty_, body_mat=bm_, trim_mat="VehGreyDE")
        # 2 cart corrals by south wheel-zone / building corner
        for cx_, cz_, yw_ in [(6660.0, -3296.0, 0.0), (6730.0, -3300.0, 0.0)]:
            if spot_ok(cx_, cz_, 2.55, 0.75, relief_max=0.16, margin=0.32, tree_pad=1.8):
                _add_cart_corral(sc, cx_, cz_, yaw_deg=yw_, length=4.6, width=1.25, accent="PowerSteelBlue")
        # guard rails near flat metropark junction corners
        for p0_, p1_ in [((6593.9, -3308.9), (6593.9, -3318.9)), ((6622.6, -3466.4), (6622.6, -3476.4))]:
            _add_guardrail_de(sc, p0_, p1_, n_posts=4)
    elif key == "industriepark_nord":
        if spot_ok(6606.0, -2598.0, 1.65, 1.0, relief_max=0.20, margin=0.35, tree_pad=2.0):
            _add_dumpster(sc, 6606.0, -2598.0, yaw_deg=0.0, length=3.0, width=1.75, height=1.52, mat="DEGGreen", lid_col="PowerConcreteDark")
        for cx_, cz_, sty_, bm_ in [(6669.5, -2378.0, "wagon", "VehWhiteDE"), (6533.5, -2640.0, "sedan", "VehRedDE")]:
            if spot_ok(cx_, cz_, 1.15, 2.45, relief_max=0.14, margin=0.22, tree_pad=1.6):
                _add_parked_car_lite(sc, cx_, cz_, yaw_deg=90.0, style=sty_, body_mat=bm_, trim_mat="VehGreyDE")
        for p0_, p1_ in [((6564.2, -2535.7), (6574.2, -2535.7)), ((6496.4, -2460.8), (6506.4, -2460.8))]:
            _add_guardrail_de(sc, p0_, p1_, n_posts=4)
    elif key == "werkstatt_sued":
        for dx_, dz_, mat_ in [(6598.0, -2646.0, "PowerSteelBlue"), (6542.0, -2636.0, "PowerSteelBlue")]:
            if spot_ok(dx_, dz_, 1.65, 1.0, relief_max=0.20, margin=0.35, tree_pad=2.0):
                _add_dumpster(sc, dx_, dz_, yaw_deg=0.0, length=3.0, width=1.75, height=1.52, mat=mat_, lid_col="PowerConcreteDark")
        if spot_ok(6548.0, -2648.0, 1.15, 2.45, relief_max=0.14, margin=0.22, tree_pad=1.6):
            _add_parked_car_lite(sc, 6548.0, -2648.0, yaw_deg=90.0, style="sedan", body_mat="VehGreyDE", trim_mat="VehGreyDE")
        for p0_, p1_ in [((6562.1, -2831.8), (6572.1, -2831.8)), ((6583.7, -2911.4), (6593.7, -2911.4))]:
            _add_guardrail_de(sc, p0_, p1_, n_posts=4)
    elif key == "kraftwerk_hero":
        # 2 parked cars in the verified south visitor/staff bay (stripes x 5784..5802, z -2787.7..-2781.8)
        for cx_, cz_, sty_, bm_ in [(5796.6, -2784.7, "wagon", "VehWhiteDE"), (5800.2, -2784.7, "sedan", "VehBlueDE")]:
            if spot_ok(cx_, cz_, 1.15, 2.45, relief_max=0.14, margin=0.22, tree_pad=1.6):
                _add_parked_car_lite(sc, cx_, cz_, yaw_deg=90.0, style=sty_, body_mat=bm_, trim_mat="VehGreyDE")


def _add_street_dressing(sc: MapScene, bbox, gt, pid, bus_stops=None, extra_trees=None, forest_rect=None, skip_bld_ids=None, key=None):
    x0, x1, z0, z1 = bbox
    placed_trees = []
    placed_props = []
    bld_rects = []
    # Include ALL matched buildings (including bespoke hero footprints) so trees/props/hedges never land inside heroes
    for b in gt["buildings"]:
        poly = b["polygon_world"]
        xs = [p[0] for p in poly]
        zs = [p[1] for p in poly]
        bld_rects.append((min(xs), max(xs), min(zs), max(zs)))
    # Explicit bespoke hero footprints whose OSM ids are bespoke/absent from gt matched list
    if bbox[0] <= 6060 <= bbox[1] and bbox[2] <= -2580 <= bbox[3]:
        bld_rects.append((6051.5, 6070.2, -2594.2, -2570.0))   # Neue Muehle historic mill (way/217499671)
    if bbox[0] <= 5800 <= bbox[1] and bbox[2] <= -2860 <= bbox[3]:
        bld_rects.append((5730.0, 5865.0, -2920.0, -2790.0))   # Kraftwerk boiler house + turbine annex

    if bus_stops:
        _place_bus_stop(sc, bus_stops, yaw=10.0)

    # Forested hillside (native trees, 0 GLB tris): densified behind Neue Muehle in Cycle 4
    if forest_rect:
        if key == "neue_muehle_ost":
            # Dense mixed woodland canopy behind the mill: >= 6.6 m spacing, strictly off Fulda channel
            _add_forest(sc, placed_trees, forest_rect, bld_rects, spacing=8.0, max_trees=128, sep_m=6.65)
        elif key == "neue_muehle_west":
            _add_forest(sc, placed_trees, forest_rect, bld_rects, spacing=9.6, max_trees=92, sep_m=6.65)
        else:
            _add_forest(sc, placed_trees, forest_rect, bld_rects, spacing=12.5, max_trees=58)

    # Extra curated trees
    if extra_trees:
        for tx, tz, sp, sc_val in extra_trees:
            if x0 + 1 <= tx <= x1 - 1 and z0 + 1 <= tz <= z1 - 1:
                _try_tree(sc, placed_trees, tx, tz, species=sp, scale=sc_val, sep=6.75, bld_rects=bld_rects)

    # Grid scan for additional street/yard trees, roadside lamps, planters, bollards, benches
    # Cycle 4: lamps ONLY where genuinely roadside (within 10 m of live asphalt) and capped per block
    # (removes 100+ stray field lamps in kraftwerk_hero -> big geometry headroom + cleaner rural fields).
    step = 28
    max_grid_lamps = 12 if key in ("metro_nord", "werkstatt_sued", "metropark_sued", "industriepark_nord") else 6
    lamp_grid_count = 0
    gx = int(x0) + 18
    while gx < int(x1) - 10:
        gz = int(z0) + 18
        while gz < int(z1) - 10:
            fx, fz = float(gx), float(gz)
            cell = ((gx - int(x0)) // step) + ((gz - int(z0)) // step) * 5 + pid * 11
            if _box_clear(sc, fx - 1.5, fx + 1.5, fz - 1.5, fz + 1.5, margin_m=0.4):
                if any(bx0 - 2.5 <= fx <= bx1 + 2.5 and bz0 - 2.5 <= fz <= bz1 + 2.5 for (bx0, bx1, bz0, bz1) in bld_rects):
                    pass
                elif cell % 4 == 0 and len(placed_trees) < 46:
                    sp = ["linden", "oak", "birch", "linden"][cell % 4]
                    _try_tree(sc, placed_trees, fx, fz, species=sp, scale=0.86, sep=11.0, bld_rects=bld_rects)
                elif cell % 4 == 1 and lamp_grid_count < max_grid_lamps:
                    near_road = False
                    for dx_n, dz_n in ((0, 6), (0, -6), (6, 0), (-6, 0), (0, 9), (0, -9), (9, 0), (-9, 0), (6, 6), (-6, 6), (6, -6), (-6, -6)):
                        if sc.is_asphalt(fx + dx_n, fz + dz_n):
                            near_road = True
                            break
                    if near_road and _box_clear(sc, fx - 2.6, fx + 2.6, fz - 2.6, fz + 2.6, margin_m=0.3):
                        g_center = sc.ground_y(fx, fz)
                        g_ring = [sc.ground_y(fx + dx, fz + dz) for dx in (-2.4, 0.0, 2.4) for dz in (-2.4, 0.0, 2.4)]
                        if max(g_ring) - min(g_ring) <= 0.55 and g_center > 137.95:
                            n_add = sc.add_lamp_row([(fx, fz)], spacing=24.0, style="de_galv_led", min_dedup_m=15.0, height=8.0)
                            lamp_grid_count += n_add
                elif cell % 7 == 2 and len(placed_props) < 8:
                    k = len(placed_props)
                    if _box_clear(sc, fx - 0.9, fx + 0.9, fz - 0.9, fz + 0.9, margin_m=0.35):
                        if k % 3 == 0:
                            furniture_de.add_hex_concrete_planter(sc, (fx, fz), yaw=float(k * 25), with_shrub=False, seed=int(fx))
                            _add_low_shrub(sc, fx, fz, rad=0.46, hh=1.02)
                        elif k % 3 == 1:
                            furniture_de.add_stvo_bollard(sc, (fx, fz), yaw=0.0, style="drop_post")
                        else:
                            furniture_de.add_german_park_bench(sc, (fx, fz), yaw=float((k * 40) % 360), length=1.8)
                        placed_props.append((fx, fz))
            gz += step
        gx += step

    # Short organic hedges (clear of asphalt/buildings); cap 2 generic hedges in neue_muehle_ost (curated hedges already dense)
    max_hedges = 2 if key == "neue_muehle_ost" else 4
    hc = 0
    hx = int(x0) + 22
    while hx < int(x1) - 30 and hc < max_hedges:
        hz = int(z0) + 18
        while hz < int(z1) - 12 and hc < max_hedges:
            p0 = (float(hx), float(hz))
            p1 = (float(hx + 8.0), float(hz))
            if _poly_clear(sc, [p0, p1], width_m=1.8):
                if not any(bx0 - 2.0 <= hx <= bx1 + 10.0 and bz0 - 2.0 <= hz <= bz1 + 2.0 for (bx0, bx1, bz0, bz1) in bld_rects):
                    if not any(math.hypot(tx - hx, tz - hz) < 6.0 for tx, tz in placed_trees + placed_props):
                        try:
                            sc.add_hedge([p0, p1], height=1.05, width=0.75, style="privet_trimmed", seed=300 + pid * 17 + hc)
                            hc += 1
                        except Exception:
                            pass
            hz += 34
        hx += 44

    # ---- Cycle 4: Continuous de_galv_led lamp rows + avenue trees along Werner-Heisenberg-Strasse ----
    WHS_LAMPS = {
        "metro_nord": [
            (6765.7, -3221.9), (6746.0, -3197.3), (6738.3, -3168.4), (6731.6, -3140.2),
            (6724.0, -3111.4), (6718.0, -3082.6), (6711.2, -3054.0), (6703.0, -3026.1),
            (6698.4, -3000.3), (6691.6, -2974.8), (6686.3, -2945.1),
        ],
        "werkstatt_sued": [
            (6694.0, -2897.3), (6696.2, -2868.6), (6695.0, -2838.7), (6723.8, -2824.6),
            (6753.0, -2819.7), (6780.5, -2814.0),
            (6661.0, -2918.8), (6629.2, -2911.3), (6601.3, -2914.3),
        ],
        "metropark_sued": [(6785.3, -3326.7), (6776.7, -3299.4), (6767.7, -3270.7)],
    }
    WHS_TREES = {
        "metro_nord": [
            (6751.7, -3238.0, "linden", 0.94), (6745.0, -3218.0, "oak", 0.98),
            (6738.5, -3197.0, "linden", 0.92), (6734.0, -3176.0, "oak", 0.96),
            (6729.2, -3155.0, "linden", 0.93), (6724.5, -3134.0, "birch", 0.92),
            (6720.6, -3116.0, "linden", 0.90), (6715.7, -3095.0, "oak", 0.97),
            (6710.9, -3074.0, "linden", 0.92), (6706.2, -3054.0, "linden", 0.90),
            (6701.5, -3034.0, "oak", 0.95), (6697.6, -3017.0, "linden", 0.90),
        ],
        "werkstatt_sued": [
            (6680.2, -2901.9, "linden", 0.93), (6680.8, -2884.9, "oak", 0.97),
            (6684.2, -2861.1, "linden", 0.92), (6691.6, -2841.7, "oak", 0.96),
            (6716.9, -2839.8, "linden", 0.93), (6732.3, -2823.0, "oak", 0.96),
            (6752.8, -2818.9, "linden", 0.92), (6772.5, -2814.9, "oak", 0.95),
            (6668.9, -2917.6, "birch", 0.90), (6611.0, -2925.9, "linden", 0.90),
        ],
        "metropark_sued": [
            (6787.0, -3334.8, "oak", 0.96), (6780.9, -3315.2, "linden", 0.93),
            (6774.8, -3295.7, "oak", 0.95), (6768.4, -3275.5, "linden", 0.92),
        ],
    }
    for lx, lz in WHS_LAMPS.get(key, []):
        if _box_clear(sc, lx - 1.4, lx + 1.4, lz - 1.4, lz + 1.4, margin_m=0.25):
            g0 = sc.ground_y(lx, lz)
            ring = [sc.ground_y(lx + dx, lz + dz) for dx in (-1.4, 0.0, 1.4) for dz in (-1.4, 0.0, 1.4)]
            if max(ring) - min(ring) <= 0.65 and g0 > 137.95 and not sc.is_asphalt(lx, lz):
                sc.add_lamp_row([(lx, lz)], spacing=24.0, style="de_galv_led", min_dedup_m=16.0, height=8.2)
    for tx, tz, sp, sc_val in WHS_TREES.get(key, []):
        if x0 + 1 <= tx <= x1 - 1 and z0 + 1 <= tz <= z1 - 1:
            _try_tree(sc, placed_trees, tx, tz, species=sp, scale=sc_val, sep=6.75, bld_rects=bld_rects)
    # denser near-sto
    # ---- Cycle 3: Dense clipped street-side hedges & low shrubs along Dennhaeuser Str (z -2650..-2620)
    if "neue_muehle_west" in str(getattr(sc, "name", "")):
        for hp, hw, hh, sd in [
            ([(6029.6, -2626.0), (6029.6, -2646.0)], 0.85, 1.22, 51),
            ([(6029.8, -2648.5), (6030.6, -2655.0)], 0.80, 1.08, 52),
            ([(6038.4, -2662.0), (6046.0, -2662.0)], 0.80, 1.06, 53),
            ([(6042.5, -2624.0), (6042.5, -2638.0)], 0.72, 0.95, 54),
        ]:
            if _poly_clear(sc, hp, width_m=hw + 0.65):
                try:
                    sc.add_hedge(hp, height=hh, width=hw, style="privet_trimmed", seed=sd)
                except Exception:
                    pass
        # Low shrub clusters flanking the road verge near the -2648 junction
        for sx2, sz2, sr in [(6028.8, -2630.0, 0.80), (6028.6, -2637.0, 0.84),
                             (6028.8, -2643.0, 0.78), (6031.5, -2651.0, 0.72),
                             (6037.5, -2647.5, 0.78), (6040.5, -2649.0, 0.80),
                             (6039.0, -2663.5, 0.76)]:
            if _box_clear(sc, sx2 - sr, sx2 + sr, sz2 - sr, sz2 + sr, margin_m=0.25):
                gy = sc.ground_y(sx2, sz2)
                _add_solid_tower(sc, sx2, sz2, gy - 0.25, gy + 1.02, sr, sr * 0.55, "ShrubGreenDark", segs=9, cap_top=True)
        # Extra street-side native trees along Dennhaeuser Str south approach
        for tx, tz, sp, scv in [(6027.0, -2636.0, "linden", 0.92), (6027.5, -2658.0, "oak", 0.96),
                                (6049.0, -2666.0, "birch", 0.90), (6052.0, -2634.0, "linden", 0.90)]:
            if x0 + 1 <= tx <= x1 - 1 and z0 + 1 <= tz <= z1 - 1:
                _try_tree(sc, placed_trees, tx, tz, species=sp, scale=scv, sep=6.5, bld_rects=bld_rects)
        # Timber/steel pedestrian bench + drop-post near the bus-stop side path
        if _box_clear(sc, 6030.2, 6031.8, -2645.2, -2644.4, margin_m=0.25):
            furniture_de.add_german_park_bench(sc, (6031.0, -2644.8), yaw=90.0, length=1.7)

    # ---- Cycle 5: curated German street furniture along Werner-Heisenberg-Str / Kasseler Str
    _add_curated_street_furniture(sc, key, placed_trees)
    # ---- Cycle 6: yard logistics extras (dumpsters, cart corrals, bay paint, parked cars, guard rails)
    _add_cycle6_extras(sc, key, placed_trees)


def _add_dock_and_parking(sc: MapScene, name, search_center, hw, hh, bld_rects, bays=5, angle_deg=90, with_cars=False, w=18.0, d=6.0):
    """Search a clear rectangle near hall, then emit loading dock apron + parking bays."""
    tx, tz = search_center
    found = None
    for rad in range(0, 90, 6):
        for deg in range(0, 360, 30):
            a = math.radians(deg)
            cx = tx + math.cos(a) * rad
            cz = tz + math.sin(a) * rad
            if not (5406 <= cx - w * 0.5 and cx + w * 0.5 <= 6794 and -3494 <= cz - d * 0.5 and cz + d * 0.5 <= -2356):
                continue
            if any(not (cx + w * 0.5 < a0 - 1.0 or cx - w * 0.5 > a1 + 1.0 or cz + d * 0.5 < b0 - 1.0 or cz - d * 0.5 > b1 + 1.0) for (a0, a1, b0, b1) in bld_rects):
                continue
            if _box_clear(sc, cx - w * 0.5, cx + w * 0.5, cz - d * 0.5, cz + d * 0.5, margin_m=0.3):
                found = (cx, cz)
                break
        if found:
            break
    if not found:
        return False
    cx, cz = found
    corners = [
        (cx - w * 0.5, cz - d * 0.5), (cx + w * 0.5, cz - d * 0.5),
        (cx + w * 0.5, cz + d * 0.5), (cx - w * 0.5, cz + d * 0.5),
    ]
    try:
        sc.add_parking_bay(corners, bays=bays, angle_deg=angle_deg, surface="concrete_conc",
                           with_cars=with_cars, depth=d)
        return True
    except Exception:
        return False


# ==============================================================================
# Style picker for small buildings
# ==============================================================================

def _pick_style(bld, idx):
    area = float(bld.get("area_m2") or _poly_area(bld.get("polygon_world") or []))
    name = str(bld.get("name") or "").lower()
    h = float(bld.get("height_m") or 8.0)
    btype = str(bld.get("building_type") or "").lower()
    # Cycle 4: prune redundant plaster/roof texture families -> solid equivalents (reclaims 200-350 KiB per block)
    if "pumpstation" in name or "pumpstation" in btype:
        return "MillChimneyBrick", "flat", "MillRoofSlate"
    if "kombi" in name or "hkw" in name:
        return "PowerSteelBlue", "flat", "concrete_conc"
    if btype in ("residential", "detached", "apartments"):
        wall = ["PlasterCreamSolidDE", "PlasterCreamSolidDE", "MillWhitePlaster", "PlasterGreySolidDE"][idx % 4]
        roof = "gable" if h < 11.0 else "flat"
        return wall, roof, "MillRoofSlate" if roof == "gable" else "RoofMetalSolidDE"
    if btype in ("garages", "garage", "shed"):
        return "concrete_conc", "flat", "RoofMetalSolidDE"
    if area >= 1400.0 or any(k in name for k in ("metro", "werkstatt", "schlachthof", "deg ", "bemoflex", "berufs")):
        walls = ["PlasterGreySolidDE", "concrete_conc", "PowerSteelBlue", "MillWhitePlaster"]
        return walls[idx % len(walls)], "flat", ["RoofMetalSolidDE", "concrete_conc", "RoofMetalSolidDE"][idx % 3]
    if h >= 14.0:
        return ("PlasterCreamSolidDE" if idx % 2 == 0 else "PlasterGreySolidDE"), "flat", "concrete_conc"
    if area >= 260.0:
        wall = ["PlasterGreySolidDE", "MillWhitePlaster", "concrete_conc", "PlasterCreamSolidDE"][idx % 4]
        roof = "gable" if (idx % 3 == 0 and area < 650.0) else "flat"
        return wall, roof, ("MillRoofSlate" if roof == "gable" else "RoofMetalSolidDE")
    wall = ["PlasterCreamSolidDE", "PlasterCreamSolidDE", "PlasterGreySolidDE", "MillWhitePlaster"][idx % 4]
    roof = "gable" if (idx % 2 == 0 and h < 9.5) else "flat"
    rmat = "MillRoofSlate" if roof == "gable" else "RoofMetalSolidDE"
    return wall, roof, rmat


# ==============================================================================
# Sub-block build
# ==============================================================================

CUSTOM_BLACKLIST_KEYS = {}
SIGN_TEXTS = {
    "way/118135333": "METRO",
    "Building_DEHE06180000tRLN": "KASSELER WERKSTATT WERK 2",
    "way/1313455827": "DEG DACH FASSADE HOLZ",
    "Building_DEHE06180000tROJ": "SCHLACHTHOF KASSEL",
    "Building_DEHE06180000E8JU": "BEMOFLEX",
    "way/194273072": "KOMBI-HKW",
    "way/142047470": "FERNWAERME",
}
KEY_POLY_IDS = {
    "way/118135333", "Building_DEHE06180000tRLN", "way/1313455827",
    "Building_DEHE06180000tROJ", "Building_DEHE06180000E8JU",
    "way/194273072", "way/194273076",
}


def build_block(key, eid, ename, qbbox, blds, pid, gt, road_sidewalks, bus_stops, extra_trees, forest_rect, parking_specs):
    x0, x1, z0, z1 = qbbox
    anc_x = 0.5 * (x0 + x1)
    anc_z = 0.5 * (z0 + z1)
    half_diag = math.hypot(x1 - x0, z1 - z0) * 0.5
    rad = round(half_diag + 60.0, 1)

    sc = MapScene(
        name=eid,
        tiles=SECTOR_TILES,
        anchor_xz=(round(anc_x, 2), round(anc_z, 2)),
        radius=rad,
        mask_bounds=qbbox,
    )
    sc._ks_bbox = list(qbbox)
    _register_custom_mats(sc)

    SKIP_IDS = {
        "Building_DEHE06180000K61p", "Building_DEHE06180000K62f",
        "Building_DEHE06180000K62g", "Building_DEHE06180000K61g",
        "way/527642571", "way/217499671", "way/84426525", "way/84426542",
    }

    # Bespoke heroes
    if key == "kraftwerk_hero":
        _add_bespoke_kraftwerk(sc)
    elif key == "neue_muehle_ost":
        _add_bespoke_neue_muehle(sc, gt)

    # Buildings: sort by area*height descending & dedup nested shells
    def rank(b):
        a = max(float(b.get("area_m2") or 0.0), _poly_area(b.get("polygon_world") or []))
        return -(a * max(float(b.get("height_m") or 0.0), 5.0))

    ordered = sorted(blds, key=rank)
    accepted = []
    hall_records = []
    added = 0
    used_records = []

    def _shrink_poly(poly, f):
        cx = sum(p[0] for p in poly) / len(poly)
        cz = sum(p[1] for p in poly) / len(poly)
        return [(cx + (p[0] - cx) * f, cz + (p[1] - cz) * f) for p in poly]

    def _poly_nested_in(poly, ctr, parent_poly):
        if not _pt_in_poly(ctr, parent_poly):
            return False
        inside = 0
        for p in poly:
            if _pt_in_poly(p, parent_poly):
                inside += 1
        return inside >= int(math.ceil(0.80 * len(poly)))

    for idx, bld in enumerate(ordered):
        if bld["id"] in SKIP_IDS:
            continue
        area = float(bld.get("area_m2") or 0.0)
        pa = _poly_area(bld.get("polygon_world") or [])
        eff = max(area, pa)
        h = float(bld.get("height_m") or 0.0)
        # Cycle 3: recover small outbuildings/sheds down to 3 m^2 (was 22 m^2)
        if eff < 3.0 and h < 15.0:
            continue
        ctr = (float(bld["cx"]), float(bld["cz"]))
        poly_orig = bld.get("polygon_world") or []
        nested = False
        for ap, ab in accepted:
            if eff <= ab * 1.15 and _poly_nested_in(poly_orig, ctr, ap):
                nested = True
                break
        if nested:
            continue

        w_mat, r_type, r_mat = _pick_style(bld, idx + pid * 23)
        if h >= 15.0 and r_type not in ("gable", "hip"):
            r_type = "flat"
            r_mat = "concrete_conc"

        # Decide footprint: exact polygon clipped to block or 4-corner building
        poly_raw = _clip_poly_rect(poly_orig, x0 + 0.35, x1 - 0.35, z0 + 0.35, z1 - 0.35)
        corners_raw, metrics = kbk.oriented_rect_from_poly(poly_orig)
        corners4 = _clip_poly_rect(corners_raw, x0 + 0.35, x1 - 0.35, z0 + 0.35, z1 - 0.35)
        name_s = "b_%03d_%s" % (idx, "".join(c if (c.isalnum() or c == "_") else "_" for c in (bld.get("name") or bld.get("id") or "b"))[:22])
        frame_m = "WhiteFrameDE" if idx % 2 == 0 else "DarkMetalFrameDE"

        built = False
        pb_obj = None
        eave_used = h - 0.55
        # Tier 1: exact polygon first (gives 100% real footprint for halls + irregular shapes)
        if len(poly_raw) >= 3 and _poly_area(poly_raw) >= max(6.0, eff * 0.30):
            clipped_area = _poly_area(poly_raw)
            use_poly = (bld["id"] in KEY_POLY_IDS) or (len(poly_raw) > 4 and r_type == "flat" and eff >= 260.0 and len(poly_raw) <= 34 and clipped_area >= 0.68 * eff)
            if use_poly and _poly_clear_asphalt(sc, poly_raw, margin=0.16):
                sign_txt = None
                for sid_k, stxt in SIGN_TEXTS.items():
                    if bld["id"] == sid_k:
                        sign_txt = stxt
                pb_obj = _add_poly_building(
                    sc, poly_raw, h, w_mat, r_mat, name=name_s,
                    frame_mat=frame_m, add_windows=(eff >= 45.0 or h >= 9.0),
                    plinth_h=0.65, hvac=(clipped_area >= 1500.0 and h >= 8.0),
                    sign_text=sign_txt,
                )
                if pb_obj is not None:
                    accepted.append((poly_raw, max(eff, 0.0)))
                    built = True
                    added += 1
                    used_records.append(bld)
                    if pb_obj.faces:
                        eave_used = max(float(fr["y_top"]) for fr in pb_obj.faces.values())

        # Tier 2: progressively shrunken exact polygon toward centroid (keeps true irregular footprint)
        if not built and len(poly_raw) >= 3 and eff >= 10.0:
            for f_sh in (0.97, 0.93, 0.88, 0.82, 0.76, 0.70, 0.64):
                sp = _shrink_poly(poly_raw, f_sh)
                if _poly_area(sp) < 6.0:
                    continue
                if _poly_clear_asphalt(sc, sp, margin=0.10):
                    pb_obj = _add_poly_building(
                        sc, sp, h, w_mat, r_mat, name=name_s,
                        frame_mat=frame_m, add_windows=(eff >= 45.0 or h >= 9.0),
                        plinth_h=0.65, hvac=(eff >= 1500.0 and h >= 8.0),
                        sign_text=SIGN_TEXTS.get(bld["id"]),
                    )
                    if pb_obj is not None:
                        accepted.append((sp, max(eff, 0.0)))
                        built = True
                        added += 1
                        used_records.append(bld)
                        if pb_obj.faces:
                            eave_used = max(float(fr["y_top"]) for fr in pb_obj.faces.values())
                        break

        # Tier 3: 4-corner clipped OBB shrunk toward centroid
        if not built and len(corners4) == 4:
            for f_sh in (0.96, 0.90, 0.83, 0.75, 0.66, 0.56, 0.48):
                sc4 = _shrink_poly(corners4, f_sh)
                if _poly_clear_asphalt(sc, sc4, margin=0.10):
                    pb_obj = _add_poly_building(
                        sc, sc4, h, w_mat, r_mat, name=name_s,
                        frame_mat=frame_m, add_windows=(eff >= 45.0 or h >= 9.0),
                        plinth_h=0.65, hvac=(eff >= 1500.0 and h >= 8.0),
                        sign_text=SIGN_TEXTS.get(bld["id"]),
                    )
                    if pb_obj is not None:
                        accepted.append((sc4, max(eff, 0.0)))
                        built = True
                        added += 1
                        used_records.append(bld)
                        eave_used = max(float(fr["y_top"]) for fr in pb_obj.faces.values())
                        break

        # Tier 4: OBB from metrics (always 4 points), shrunk clear of asphalt
        if not built:
            yaw = float(metrics.get("yaw_rad", 0.0))
            cx_m, cz_m = float(metrics["cx"]), float(metrics["cz"])
            L_m = max(float(metrics["length"]) - 0.7, 0.9)
            W_m = max(float(metrics["width"]) - 0.7, 0.9)
            ux_m, uz_m = math.cos(yaw), math.sin(yaw)
            vx_m, vz_m = -uz_m, ux_m
            roof4 = r_type if r_type in ("flat", "gable", "hip") else "flat"
            for f_sh in (0.95, 0.88, 0.80, 0.70, 0.60, 0.50, 0.42):
                hu_m, hv_m = L_m * 0.5 * f_sh, W_m * 0.5 * f_sh
                c4 = [
                    (cx_m - ux_m * hu_m - vx_m * hv_m, cz_m - uz_m * hu_m - vz_m * hv_m),
                    (cx_m + ux_m * hu_m - vx_m * hv_m, cz_m + uz_m * hu_m - vz_m * hv_m),
                    (cx_m + ux_m * hu_m + vx_m * hv_m, cz_m + uz_m * hu_m + vz_m * hv_m),
                    (cx_m - ux_m * hu_m + vx_m * hv_m, cz_m - uz_m * hu_m + vz_m * hv_m),
                ]
                c4c = _clip_poly_rect(c4, x0 + 0.35, x1 - 0.35, z0 + 0.35, z1 - 0.35)
                if len(c4c) >= 3 and _poly_clear_asphalt(sc, c4c, margin=0.10):
                    if roof4 == "flat":
                        pb_obj = _add_poly_building(
                            sc, c4c, h, w_mat, r_mat, name=name_s,
                            frame_mat=frame_m, add_windows=(eff >= 45.0 or h >= 9.0),
                            plinth_h=0.65, hvac=(eff >= 1500.0 and h >= 8.0),
                            sign_text=SIGN_TEXTS.get(bld["id"]),
                        )
                        if pb_obj is not None and pb_obj.faces:
                            eave_used = max(float(fr["y_top"]) for fr in pb_obj.faces.values())
                    else:
                        pb_obj = _add_rect_bld(sc, c4c, h, w_mat, r_mat, roof=roof4, name=name_s,
                                               frame_mat=frame_m, shop_sign=SIGN_TEXTS.get(bld["id"]))
                        eave_used = h - 2.8
                    if pb_obj is not None:
                        accepted.append((c4c, max(eff, 0.0)))
                        built = True
                        added += 1
                        used_records.append(bld)
                        break

        # Tier 5: tiny 1.2x1.2m shed/shelter at centroid if strictly clear
        if not built and all(not sc.is_asphalt(ctr[0] + dx, ctr[1] + dz) for dx in (-0.6, 0.0, 0.6) for dz in (-0.6, 0.0, 0.6)):
            c4t = [(ctr[0] - 0.6, ctr[1] - 0.6), (ctr[0] + 0.6, ctr[1] - 0.6),
                   (ctr[0] + 0.6, ctr[1] + 0.6), (ctr[0] - 0.6, ctr[1] + 0.6)]
            pb_obj = _add_poly_building(
                sc, c4t, min(h, 6.0), w_mat, r_mat, name=name_s,
                frame_mat=frame_m, add_windows=False, plinth_h=0.5, hvac=False,
            )
            if pb_obj is not None:
                accepted.append((c4t, max(eff, 0.0)))
                built = True
                added += 1
                used_records.append(bld)
                eave_used = min(h, 6.0) - 0.55

        if built and pb_obj is not None:
            hall_records.append((pb_obj, eff, h, eave_used, bld["id"], name_s, w_mat, r_type))

    # ---- Cycle 3/4: Loading docks with recessed roller shutters, yellow bumpers, bollards & steel leveler aprons
    # Applied to all large flat industrial halls (eff >= 1100 m^2, h <= 16 m) in each block.
    docks_by_hall = {}
    for (pb_obj, eff, h, eave_used, bid, name_s, w_mat, r_type) in hall_records:
        if eff < 1100.0 or h > 16.0:
            continue
        if not hasattr(pb_obj, "faces") or not pb_obj.faces:
            continue
        max_dock_faces = 2 if eff >= 3000.0 else 1
        dock_w = 3.55 if eff < 7000.0 else 3.85
        min_L = 24.0 if eff < 7000.0 else 34.0
        placed_docks = _add_loading_docks_for_hall(sc, pb_obj, eave_used - 0.2, w_mat, min_len=min_L, max_faces=max_dock_faces, dock_width=dock_w)
        if placed_docks:
            docks_by_hall[bid] = placed_docks

    # ---- Cycle 4: Brand fascias, TOR 1-8 bay signage, grounded docked trucks/vans & pallet stacks
    _add_hall_logistics(sc, hall_records, docks_by_hall, key)

    # Sidewalks / curbs along real roads
    if road_sidewalks:
        _add_road_sidewalks(sc, gt, road_sidewalks, qbbox, width=1.85, curb_h=0.12)

    # Zebra crossings & parking/dock bays
    if key == "neue_muehle_ost":
        _add_rm_zebra(sc, (6032.5, -2550.0), (6040.5, -2550.0), width=2.8)
        _add_rm_zebra(sc, (6033.0, -2595.0), (6041.0, -2595.0), width=2.8)
    elif key == "neue_muehle_west":
        _add_rm_zebra(sc, (6028.5, -2498.0), (6038.5, -2498.0), width=2.8)
    elif key in ("industriepark_nord", "werkstatt_sued"):
        _add_rm_zebra(sc, (6624.0, -2924.5), (6632.0, -2914.7), width=2.8)
        _add_rm_zebra(sc, (6547.5, -2734.6), (6558.5, -2727.4), width=2.8)
    elif key == "metropark_sued":
        _add_rm_zebra(sc, (6636.0, -3448.0), (6642.0, -3448.0), width=2.8)
    elif key == "metro_nord":
        _add_rm_zebra(sc, (6534.0, -3044.0), (6543.0, -3037.5), width=2.8)

    if parking_specs:
        # compute building rectangles for avoidance
        brs = []
        for b in blds:
            poly = b["polygon_world"]
            xs = [p[0] for p in poly]
            zs = [p[1] for p in poly]
            brs.append((min(xs), max(xs), min(zs), max(zs)))
        for (nm, search_xy, hw, hh, bays, angle, cars, w, d) in parking_specs:
            _add_dock_and_parking(sc, nm, search_xy, hw, hh, brs, bays=bays, angle_deg=angle, with_cars=cars, w=w, d=d)

    # Street dressing & forest
    _add_street_dressing(
        sc, qbbox, gt, pid,
        bus_stops=bus_stops, extra_trees=extra_trees,
        forest_rect=forest_rect, skip_bld_ids=SKIP_IDS, key=key,
    )

    # Cycle 4: reclaim block_warm_de 74 KiB bench/pad texture -> solid dark timber (bus-shelter benches)
    for _fi_m, _fm in enumerate(sc.mesh.face_mats):
        if _fm == "block_warm_de":
            sc.mesh.face_mats[_fi_m] = "MillTimberDark"

    glb_path = os.path.join(ksh.ASSETS_DIR, "landmarks", f"{eid}.glb")
    os.makedirs(os.path.dirname(glb_path), exist_ok=True)
    ok, rep = sc.build_and_verify(glb_path, max_mib=2.09, raise_on_fail=False)
    print(f"[KS-083] {key}: blds={added}/{len(blds)} ok={ok} size={rep.get('size_mib')} MiB tris={rep.get('triangles') or rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} masks={len(rep.get('masks', []))} trees={len(rep.get('tree_instances', []))} curb_curv={rep.get('wavy_curb_max_curv')}")
    if not ok:
        print(f"[KS-083] ISSUES {key}: {rep.get('issues') or rep.get('errors')}")
    return {
        "scene": sc,
        "id": eid,
        "name": ename,
        "glb": glb_path,
        "report": rep,
    }


def _quad_of(wx, wz):
    if wx < 6180.0:
        if wz < -2740.0:
            return "kraftwerk_hero"
        return "neue_muehle_ost" if wx >= 6045.0 else "neue_muehle_west"
    if wz >= -2620.0:
        return "industriepark_nord"
    if wz >= -2925.0:
        return "werkstatt_sued"
    return "metro_nord" if wz >= -3255.0 else "metropark_sued"


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = gt["bbox"]
    blds = gt["buildings"]
    print(f"[KS-083] loaded {len(blds)} matched buildings in {bbox}")

    blocks = {
        "kraftwerk_hero": [],
        "neue_muehle_west": [],
        "neue_muehle_ost": [],
        "industriepark_nord": [],
        "werkstatt_sued": [],
        "metropark_sued": [],
        "metro_nord": [],
    }
    for b in blds:
        blocks[_quad_of(float(b["cx"]), float(b["cz"]))].append(b)

    # Forested hillside directly behind / west-northwest of Neue Muehle camera
    # (x 5890..6044, z -2672..-2496; avoids buildings & roads)
    forest_nm = (5890.0, 6044.0, -2672.0, -2496.0)

    defs = [
        (
            "kraftwerk_hero", "ks083_kraftwerk_hero",
            "KS-083 Fernwaermekraftwerk Kassel Hero",
            (5400.0, 6180.0, -3500.0, -2740.0), 0,
            [(52023, -1)],
            [(5906.83, -2932.04), (5903.9, -2923.06)],
            [(5910.0, -2790.0, "linden", 0.95), (5896.0, -2796.0, "oak", 1.0)],
            None,
            [("kraftwerk_south", (5790.0, -2790.0), 40, 30, 5, 90, False, 18, 6)],
        ),
        (
            "neue_muehle_west", "ks083_neue_muehle_west",
            "KS-083 Neue Muehle West & Forested Hillside",
            (5400.0, 6045.0, -2740.0, -2350.0), 1,
            [(47819, -1), (77543, -1), (1186, 1)],
            [(6029.4, -2519.2)],
            [(6008.0, -2548.0, "linden", 0.95), (6016.0, -2476.0, "oak", 1.05),
             (6034.0, -2504.0, "birch", 0.95), (6026.0, -2532.0, "oak", 0.98),
             (6014.0, -2518.0, "birch", 0.92), (6002.0, -2536.0, "linden", 0.97)],
            forest_nm,
            [("neue_muehle_west_lot", (6008.0, -2560.0), 30, 30, 4, 90, False, 14, 5.5)],
        ),
        (
            "neue_muehle_ost", "ks083_neue_muehle_ost",
            "KS-083 Neue Muehle Historic Gasthaus, Weir & Mill",
            (6045.0, 6180.0, -2740.0, -2350.0), 2,
            [(47819, 1), (77543, 1), (1185, 1)],
            [(6040.08, -2503.11)],
             [(6108.0, -2480.0, "linden", 1.0), (6104.0, -2562.0, "birch", 0.95),
             (6076.0, -2586.0, "oak", 0.92), (6090.0, -2548.0, "linden", 0.95)],
            (6050.0, 6176.0, -2738.0, -2604.0),
            [],
        ),
        (
            "industriepark_nord", "ks083_industriepark_nord",
            "KS-083 Industriepark Nord / DEG Dach-Fassade-Holz & METRO",
            (6180.0, 6800.0, -2620.0, -2350.0), 3,
            [(16932, 1)],
            [(6679.35, -2893.2), (6695.02, -2921.75)],
            [(6560.0, -2600.0, "linden", 0.95), (6486.0, -2460.0, "oak", 1.0)],
            None,
            [
                ("deg_north_dock", (6592.0, -2378.0), 70, 40, 7, 90, False, 22, 7.0),
                ("bemoflex_lot", (6528.0, -2640.0), 50, 30, 5, 90, False, 18, 6.0),
            ],
        ),
        (
            "werkstatt_sued", "ks083_werkstatt_sued",
            "KS-083 Kasseler Werkstatt Werk 2 & Schlachthof / Werner-Heisenberg-Strasse",
            (6180.0, 6800.0, -2925.0, -2620.0), 6,
            [(16932, 1), (53601, 1), (6390, 1), (6389, 1)],
            [(6679.35, -2893.2), (6695.02, -2921.75)],
            [(6560.0, -2640.0, "linden", 0.95), (6504.0, -2690.0, "oak", 0.95)],
            None,
            [
                ("kasseler_werkstatt_lot", (6622.0, -2712.0), 60, 40, 6, 90, False, 20, 6.5),
            ],
        ),
        (
            "metropark_sued", "ks083_metropark_sued",
            "KS-083 Metropark Sued / Werkakademie & Bildungszentrum",
            (6180.0, 6800.0, -3500.0, -3255.0), 4,
            [(50493, 1), (16931, -1)],
            [(6764.65, -3418.47)],
            [(6640.0, -3455.0, "linden", 0.95), (6710.0, -3310.0, "oak", 1.0)],
            None,
            [("metropark_sued_lot", (6725.0, -3448.0), 60, 40, 5, 90, False, 18, 6.2)],
        ),
        (
            "metro_nord", "ks083_metro_nord",
            "KS-083 METRO Kassel & Kasseler Strasse Corridor",
            (6180.0, 6800.0, -3255.0, -2925.0), 5,
            [(110590, 1), (94445, 1), (16932, -1)],
            [],
            [(6540.0, -3080.0, "linden", 0.95), (6680.0, -3230.0, "oak", 1.0)],
            None,
            [("metro_dock", (6645.0, -3185.0), 85, 45, 8, 90, False, 24, 7.0)],
        ),
    ]

    specs = []
    for key, eid, ename, qbbox, pid, sw_edges, stops, xtrees, forest, parking in defs:
        spec = build_block(key, eid, ename, qbbox, blocks[key], pid, gt, sw_edges, stops, xtrees, forest, parking)
        specs.append(spec)

    res = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=gt["sector"].get("existing_landmark_ids", []))
    print(f"[KS-083] registered: {res}")


if __name__ == "__main__":
    main()
