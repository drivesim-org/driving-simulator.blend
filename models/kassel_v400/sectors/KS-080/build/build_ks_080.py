#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-080 -- Wolfsanger-Hasenhecke / Hasenhecke (Cycle 5 builder).

Splits KS-080 [8350, 10400, -10200, -9100] into 8 disjoint sub-block GLBs
(<= 2.05 MiB each) for full-detail coverage with ZERO slim-mode compromises:
  1. ks080_nww_hasenhecke_northwest  -- NW-west Hasenhecke hillside + Friedhof Nordost Kapelle
  2. ks080_nwe_hasenhecke_west       -- NW-east Hasenhecke residential hillside + Pumpstation
  3. ks080_new_hasenhecke_ost_west   -- NE-west Hasenhecke Mitte/West/Vor der Hasenhecke stops,
                                        apartment rows, cam05/cam06/cam09 foregrounds
  4. ks080_nee_hasenhecke_ost_east   -- NE-east Hasenhecke Siedlung, Getraenke Broll & Norkin
                                        storefronts, sliced zigzag apartment complexes
  5. ks080_sww_wolfsanger_west       -- SW-west Grenzweg / Hoheweg / Friedhof high-rise towers
  6. ks080_swe_wolfsanger_north      -- SW-east Ginsterweg / Schlehenweg / Hoheweg towers,
                                        cam07 + cam10 + cam03 foregrounds
  7. ks080_sew_grenzweg_west         -- SE-west Grenzweg avenue corridor, Dessenborn stop, cam02
  8. ks080_see_grenzweg_east         -- SE-east Triftweg / Grenzweg detached houses & gardens

Cycle 4 upgrades:
  * 8 balanced disjoint sub-blocks <= 2.05 MiB each (cut lines x=8537, 10118, 8772, 9723).
  * Full framed THA7 casement windows (sills, lintels, mullions, shutters), more dormers,
    entrance canopies + steps, eave fascia strips, warm Hessian plaster/brick + clay/slate roofs.
  * Recovered ALL 50 previously skipped tiny garages/sheds + corrected DEHE convex-hull
    footprints (all buildings ~2.8-3.0 m capped with GarageDoorSteelDE steel doors).
  * Crisp 1-bay (2.65 m) kerbside glass shelter at cam06 + planters/bench/hedges; foreground
    hedge stubs, planters, benches, pylons, recycling banks, lamps and 34 parked cars;
    288 native tree_*_lod1.glb trees (linden/oak/birch/conifer, 0 GLB tris).
Strictly ASCII / English.
"""
import json
import math
import os
import random
import sys

# Pre-load Blender's bundled Python 3.13 numpy & PIL BEFORE kbk injects venv 3.14 paths
import numpy
import PIL

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de
from mapkit import props as mkprops
from mapkit.terrain_math import sample_ground_y, is_asphalt, footprint_min_ground_y

SECTOR_ID = "KS-080"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-080"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"

FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]
WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "brick_sand_de", "brick_red_de", "stone_wall_de",
]

BLOCKS = [
    {
        "key": "nww",
        "id": "ks080_nww_hasenhecke_northwest",
        "name": "KS-080 NWW Hasenhecke Northwest / Friedhof Chapel",
        "bounds": (8350.0, 8536.0, -10200.0, -9653.0),
        "anchor": (8443.0, -9926.0),
        "masks": [{"minX": 8352.0, "maxX": 8534.0, "minZ": -10198.0, "maxZ": -9655.0}],
    },
    {
        "key": "nwe",
        "id": "ks080_nwe_hasenhecke_west",
        "name": "KS-080 NWE Hasenhecke West / Hillside",
        "bounds": (8538.0, 9372.0, -10200.0, -9653.0),
        "anchor": (8955.0, -9926.0),
        "masks": [{"minX": 8540.0, "maxX": 9370.0, "minZ": -10198.0, "maxZ": -9655.0}],
    },
    {
        "key": "new",
        "id": "ks080_new_hasenhecke_ost_west",
        "name": "KS-080 NEW Hasenhecke Ost West / Mitte & West Stops",
        "bounds": (9378.0, 10117.0, -10200.0, -9653.0),
        "anchor": (9747.0, -9926.0),
        "masks": [{"minX": 9380.0, "maxX": 10115.0, "minZ": -10198.0, "maxZ": -9655.0}],
    },
    {
        "key": "nee",
        "id": "ks080_nee_hasenhecke_ost_east",
        "name": "KS-080 NEE Hasenhecke Ost East / Trade Park & Siedlung",
        "bounds": (10119.0, 10400.0, -10200.0, -9653.0),
        "anchor": (10259.0, -9926.0),
        "masks": [{"minX": 10121.0, "maxX": 10398.0, "minZ": -10198.0, "maxZ": -9655.0}],
    },
    {
        "key": "sww",
        "id": "ks080_sww_wolfsanger_west",
        "name": "KS-080 SWW Wolfsanger West / Towers & Chapel Loop",
        "bounds": (8350.0, 8771.0, -9647.0, -9100.0),
        "anchor": (8560.0, -9373.0),
        "masks": [{"minX": 8352.0, "maxX": 8769.0, "minZ": -9645.0, "maxZ": -9102.0}],
    },
    {
        "key": "swe",
        "id": "ks080_swe_wolfsanger_north",
        "name": "KS-080 SWE Wolfsanger Nord / Ginsterweg & Schlehenweg",
        "bounds": (8773.0, 9372.0, -9647.0, -9100.0),
        "anchor": (9072.0, -9373.0),
        "masks": [{"minX": 8775.0, "maxX": 9370.0, "minZ": -9645.0, "maxZ": -9102.0}],
    },
    {
        "key": "sew",
        "id": "ks080_sew_grenzweg_west",
        "name": "KS-080 SEW Grenzweg West / Avenue & Dessenborn",
        "bounds": (9378.0, 9723.0, -9647.0, -9100.0),
        "anchor": (9550.0, -9373.0),
        "masks": [{"minX": 9380.0, "maxX": 9721.0, "minZ": -9645.0, "maxZ": -9102.0}],
    },
    {
        "key": "see",
        "id": "ks080_see_grenzweg_east",
        "name": "KS-080 SEE Grenzweg East / Triftweg Gardens",
        "bounds": (9725.0, 10400.0, -9647.0, -9100.0),
        "anchor": (10062.0, -9373.0),
        "masks": [{"minX": 9727.0, "maxX": 10398.0, "minZ": -9645.0, "maxZ": -9102.0}],
    },
]

MAX_BUILD_VERTS = 19500
MAX_TOTAL_VERTS = 31300
BUILD_GLB_MAX_MIB = 2.08
# Cycle 5 per-block vertex budgets (all 8 GLBs compact at 512 px PBR <= 2.08 MiB)
BLOCK_BUILD_CAP = {
    "nww": 19500, "nwe": 19500, "new": 19600, "nee": 20800,
    "sww": 21200, "swe": 21000, "sew": 20400, "see": 19500,
}
BLOCK_TOTAL_CAP = {
    "nww": 29200, "nwe": 28400, "new": 34000, "nee": 34000,
    "sww": 33000, "swe": 35000, "sew": 33500, "see": 26800,
}
# Mode escalation margins relative to MAX_BUILD_VERTS: full until (MAX - M_FULL), slim until (MAX - M_SLIM), ultra until (MAX + M_NONE)
M_FULL = 4000
M_SLIM = 1200
M_NONE = 250
BLOCK_M_FULL = {"nww": 4000, "nwe": 4000, "new": 3800, "nee": 2400, "sww": 2400, "swe": 2200, "sew": 2300, "see": 4000}
TARGET_TREES_PER_BLOCK = 36
ROAD_MATS = {0, 3, 10}  # GM_ASPHALT, GM_SETT, GM_ASPHALT_OLD
SHOP_NORKIN_ID = "way/277204434"
SHOP_BROLL_ID = "way/277204449"


# ---------------------------------------------------------------------------
# Polygon helpers
# ---------------------------------------------------------------------------

def poly_signed_area2(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return s


def poly_area(pts):
    return abs(poly_signed_area2(pts)) * 0.5


def poly_centroid(pts):
    n = len(pts)
    return sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n


def ensure_ccw(pts):
    p = [(float(q[0]), float(q[1])) for q in pts]
    if poly_signed_area2(p) > 0.0:
        p.reverse()
    return p


def dedup_poly(poly, eps=0.35):
    pts = []
    for p in poly:
        if len(p) < 2:
            continue
        pt = (float(p[0]), float(p[1]))
        if not pts or math.hypot(pt[0] - pts[-1][0], pt[1] - pts[-1][1]) > eps:
            pts.append(pt)
    if len(pts) >= 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= eps:
        pts.pop()
    return pts


def simplify_poly(poly, max_pts=9):
    """Iteratively remove vertex with smallest perpendicular deviation to keep shape clean."""
    pts = list(poly)
    while len(pts) > max_pts:
        n = len(pts)
        best_i = -1
        best_d = 1e18
        for i in range(n):
            a = pts[(i - 1) % n]
            b = pts[i]
            c = pts[(i + 1) % n]
            dx, dz = c[0] - a[0], c[1] - a[1]
            L = math.hypot(dx, dz)
            if L < 1e-6:
                d = 0.0
            else:
                d = abs(dx * (b[1] - a[1]) - dz * (b[0] - a[0])) / L
            if d < best_d:
                best_d = d
                best_i = i
        pts.pop(best_i)
    return pts


def clip_halfplane(poly, nx, nz, c):
    """Clip polygon to half-plane nx*x + nz*z <= c."""
    out = []
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        da = nx * a[0] + nz * a[1] - c
        db = nx * b[0] + nz * b[1] - c
        if da <= 0.0:
            out.append(a)
        if (da < 0.0 and db > 0.0) or (da > 0.0 and db < 0.0):
            t = da / (da - db)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def clip_poly_rect(poly, x0, x1, z0, z1):
    p = list(poly)
    p = clip_halfplane(p, -1.0, 0.0, -x0)   # x >= x0
    p = clip_halfplane(p, 1.0, 0.0, x1)     # x <= x1
    p = clip_halfplane(p, 0.0, -1.0, -z0)   # z >= z0
    p = clip_halfplane(p, 0.0, 1.0, z1)     # z <= z1
    return p


def shrink_toward(pts, factor):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def _covers_asphalt(sc, x, z, pad=0.7):
    if is_asphalt(sc.fsb, x, z) or bool(sc.fsb.mats_at(x, z) & ROAD_MATS):
        return True
    if pad <= 0.0:
        return False
    for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
                   (pad * 0.7, pad * 0.7), (-pad * 0.7, pad * 0.7),
                   (pad * 0.7, -pad * 0.7), (-pad * 0.7, -pad * 0.7)):
        if is_asphalt(sc.fsb, x + ox, z + oz):
            return True
    return False


def safe_footprint(sc, poly, bounds, min_area=14.0, pad=0.62, max_pts=9):
    x0b, x1b, z0b, z1b = bounds
    pts = dedup_poly(poly, eps=0.35)
    if len(pts) < 3:
        return None
    pts = clip_poly_rect(pts, x0b + 0.25, x1b - 0.25, z0b + 0.25, z1b - 0.25)
    pts = dedup_poly(pts, eps=0.30)
    if len(pts) < 3 or poly_area(pts) < min_area:
        return None
    pts = simplify_poly(pts, max_pts=max_pts)
    pts = ensure_ccw(pts)
    if abs(poly_signed_area2(pts)) < 2.0 * min_area * 0.85:
        return None
    min_edge = 0.12 if min_area <= 2.5 else 0.25
    for fac in (1.0, 0.97, 0.94, 0.90, 0.86, 0.82, 0.77, 0.72, 0.66, 0.60, 0.54, 0.48, 0.42, 0.36):
        test = shrink_toward(pts, fac)
        if abs(poly_signed_area2(test)) < 2.0 * min_area * 0.80:
            if min_area <= 2.5:
                break
            return None
        ok = True
        for i in range(len(test)):
            a = test[i]
            b = test[(i + 1) % len(test)]
            dx, dz = b[0] - a[0], b[1] - a[1]
            dl = math.hypot(dx, dz)
            if dl < min_edge:
                ok = False
                break
            nx, nz = -dz / dl, dx / dl
            ns = max(1, int(math.ceil(dl / 1.1)))
            for k in range(ns + 1):
                t = k / float(ns)
                ex, ez = a[0] + dx * t, a[1] + dz * t
                if _covers_asphalt(sc, ex, ez, pad=pad):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            cx, cz = poly_centroid(test)
            xs = [p[0] for p in test]
            zs = [p[1] for p in test]
            for gx in (0.25, 0.5, 0.75):
                for gz in (0.25, 0.5, 0.75):
                    px = min(xs) + (max(xs) - min(xs)) * gx
                    pz = min(zs) + (max(zs) - min(zs)) * gz
                    if is_asphalt(sc.fsb, px, pz) or bool(sc.fsb.mats_at(px, pz) & ROAD_MATS):
                        ok = False
                        break
                if not ok:
                    break
            if ok and not _covers_asphalt(sc, cx, cz, pad=pad * 0.7):
                clean = dedup_poly(test, eps=0.30)
                if len(clean) >= 3 and poly_area(clean) >= min_area * 0.80:
                    return ensure_ccw(clean)
    return None


def bld_poly_raw(bld):
    """True footprint polygon: Hesse LoD2 hull for DEHE records only when it matches the
    building footprint; for terrace/row records where hull_world is the convex hull of an
    entire zigzag apartment row (2-4x the OSM polygon and covering neighbours), keep the
    faithful OSM polygon instead."""
    bid = str(bld.get("id", ""))
    pw = dedup_poly(bld.get("polygon_world") or [], eps=0.35)
    if bid.startswith("Building_DEHE"):
        hw = dedup_poly(bld.get("hull_world") or [], eps=0.25)
        if len(hw) >= 3 and poly_area(hw) >= 1.5:
            if len(pw) < 3 or poly_area(pw) < 1.5 or poly_area(hw) <= poly_area(pw) * 1.45:
                return hw
    return pw


def slice_long_polygon(bld, bounds, step=16.0):
    """Slice oversized / zigzag footprints along parent OBB long axis into faithful chunks.
    Returns list of dicts: {"pts": [...], "long_axis": (ux, uz), "parent_width": W, "is_zigzag": bool}.
    """
    raw = bld_poly_raw(bld)
    if len(raw) < 3:
        return []
    try:
        corners, met = kbk.oriented_rect_from_poly(raw)
    except Exception:
        return [{"pts": raw, "long_axis": None, "parent_width": None, "is_zigzag": False}]
    area = poly_area(raw)
    if area <= 0.0:
        return []
    ratio = float(met["area"]) / area
    long_len = float(met["length"])
    is_zigzag = (ratio > 1.55 and area >= 220.0) or (long_len > 52.0 and area >= 480.0)
    if not is_zigzag:
        return [{"pts": raw, "long_axis": None, "parent_width": None, "is_zigzag": False}]
    d01 = math.hypot(corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
    d03 = math.hypot(corners[3][0] - corners[0][0], corners[3][1] - corners[0][1])
    if d01 >= d03:
        ux, uz = (corners[1][0] - corners[0][0]) / d01, (corners[1][1] - corners[0][1]) / d01
        pwidth = float(met["width"])
    else:
        ux, uz = (corners[3][0] - corners[0][0]) / d03, (corners[3][1] - corners[0][1]) / d03
        pwidth = float(met["width"])
    # Canonical sign so long_axis is deterministic across chunks
    if ux < -1e-6 or (abs(ux) <= 1e-6 and uz < 0.0):
        ux, uz = -ux, -uz
    projs = [p[0] * ux + p[1] * uz for p in raw]
    pmin, pmax = min(projs), max(projs)
    span = pmax - pmin
    if span < 14.0:
        return [{"pts": raw, "long_axis": None, "parent_width": None, "is_zigzag": False}]
    nch = max(2, int(math.ceil(span / step)))
    chunks = []
    for k in range(nch):
        a = pmin + span * k / nch
        b = pmin + span * (k + 1) / nch
        sub = clip_halfplane(clip_halfplane(raw, -ux, -uz, -a), ux, uz, b)
        if len(sub) >= 3 and poly_area(sub) >= 14.0:
            chunks.append({
                "pts": dedup_poly(sub, eps=0.30),
                "long_axis": (ux, uz),
                "parent_width": pwidth,
                "is_zigzag": True,
            })
    return chunks if chunks else [{"pts": raw, "long_axis": None, "parent_width": None, "is_zigzag": False}]


# ---------------------------------------------------------------------------
# Low-level geometry emission
# ---------------------------------------------------------------------------

def emit_quad(mesh, sc, w_a, w_b, w_c, w_d, mat, uv_scale=2.0, force_up=False, uv_rect=None):
    la = sc.to_local(*w_a)
    lb = sc.to_local(*w_b)
    lc = sc.to_local(*w_c)
    ld = sc.to_local(*w_d)
    if force_up:
        e1 = (lb[0] - la[0], lb[1] - la[1])
        e2 = (ld[0] - la[0], ld[1] - la[1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            la, lb, lc, ld = la, ld, lc, lb
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    else:
        u = 1.0 / float(uv_scale)
        du = math.sqrt((lb[0] - la[0]) ** 2 + (lb[1] - la[1]) ** 2 + (lb[2] - la[2]) ** 2) * u
        dv = math.sqrt((ld[0] - la[0]) ** 2 + (ld[1] - la[1]) ** 2 + (ld[2] - la[2]) ** 2) * u
        uvs = [(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)]
    idxs = [mesh.add_vert(*la), mesh.add_vert(*lb), mesh.add_vert(*lc), mesh.add_vert(*ld)]
    mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def emit_outward_quad(mesh, sc, w_a, w_b, w_c, w_d, out_nx, out_nz, mat, uv_scale=2.0, uv_rect=None):
    """w_a bottom-left, w_b bottom-right, w_c top-right, w_d top-left (world coords)."""
    la = sc.to_local(*w_a)
    lb = sc.to_local(*w_b)
    lc = sc.to_local(*w_c)
    ld = sc.to_local(*w_d)
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * out_nx + cny * (-out_nz) >= 0.0:
        pts = (la, lb, lc, ld)
    else:
        pts = (lb, la, ld, lc)
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    else:
        u = 1.0 / float(uv_scale)
        w = math.hypot(lb[0] - la[0], lb[1] - la[1]) * u
        h = math.sqrt((ld[0] - la[0]) ** 2 + (ld[1] - la[1]) ** 2 + (ld[2] - la[2]) ** 2) * u
        uvs = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
    idxs = [mesh.add_vert(*p) for p in pts]
    mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def emit_tri_outward(mesh, sc, p_a, p_b, p_c, out_nx, out_nz, mat, uv_scale=2.0):
    la = sc.to_local(*p_a)
    lb = sc.to_local(*p_b)
    lc = sc.to_local(*p_c)
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    pts = (la, lb, lc) if (cnx * out_nx + cny * (-out_nz)) >= 0.0 else (lb, la, lc)
    u = 1.0 / float(uv_scale)
    uvs = [(0.0, 0.0), (math.hypot(lb[0] - la[0], lb[1] - la[1]) * u, 0.0), (0.0, 1.0)]
    idxs = [mesh.add_vert(*p) for p in pts]
    mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, style="simple", shutters=False):
    """Lean proud German window using THA7WindowAtlasDE glass.
    style: bare (1 quad, 4v), simple (glass+sill, 8v), casement (glass+mullion+sill+lintel, 16v),
    casement+shutters (24v), frame (5 quads, 20v)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv=(0.05, 0.05, 0.45, 0.95)):
        w_pts = [pt(ua, ya, d), pt(ub, ya, d), pt(ub, yb, d), pt(ua, yb, d)]
        emit_outward_quad(sc.mesh, sc, w_pts[0], w_pts[1], w_pts[2], w_pts[3], nx, nz, mat, uv_rect=uv)

    quad(u0, u1, y0, y1, 0.030, "THA7WindowAtlasDE")
    if style == "bare":
        return
    if style == "simple":
        quad(u0 - 0.06, u1 + 0.06, y0 - 0.09, y0 - 0.045, 0.10, frame_mat, uv=(0.0, 0.0, 1.0, 1.0))
        return
    if style == "casement":
        quad(u0 - 0.06, u1 + 0.06, y0 - 0.09, y0 - 0.045, 0.10, frame_mat, uv=(0.0, 0.0, 1.0, 1.0))
        quad(u0 - 0.04, u1 + 0.04, y1, y1 + 0.055, 0.085, frame_mat, uv=(0.0, 0.0, 1.0, 1.0))
        quad(uc - 0.032, uc + 0.032, y0, y1, 0.060, frame_mat, uv=(0.0, 0.0, 1.0, 1.0))
        if shutters:
            sw = min(0.44, ww * 0.42)
            quad(u0 - 0.06 - sw, u0 - 0.07, y0 - 0.01, y1 + 0.01, 0.085, "ShutterGreenDE", uv=(0.0, 0.0, 1.0, 1.0))
            quad(u1 + 0.07, u1 + 0.06 + sw, y0 - 0.01, y1 + 0.01, 0.085, "ShutterGreenDE", uv=(0.0, 0.0, 1.0, 1.0))
        return
    # frame style (hero)
    fw = 0.085
    fd = 0.070
    quad(u0, u0 + fw, y0, y1, fd, frame_mat, uv=(0.0, 0.0, 1.0, 1.0))
    quad(u1 - fw, u1, y0, y1, fd, frame_mat, uv=(0.0, 0.0, 1.0, 1.0))
    quad(u0, u1, y1 - fw, y1, fd, frame_mat, uv=(0.0, 0.0, 1.0, 1.0))
    quad(u0, u1, y0, y0 + fw, fd, frame_mat, uv=(0.0, 0.0, 1.0, 1.0))
    quad(uc - 0.032, uc + 0.032, y0 + fw, y1 - fw, 0.060, frame_mat, uv=(0.0, 0.0, 1.0, 1.0))
    quad(u0 - 0.07, u1 + 0.07, y0 - 0.11, y0 - 0.055, 0.13, frame_mat, uv=(0.0, 0.0, 1.0, 1.0))


def add_small_roof_box(sc, cx, y_bot, cz, sx, sz, h, mat, yaw=0.0):
    """Small oriented box (roof chimney / HVAC) with 5 faces (no bottom)."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = sx * 0.5, sz * 0.5
    corners = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners.append((cx + lx * ca - lz * sa, cz + lx * sa + lz * ca))
    y_top = y_bot + h
    # top
    emit_quad(sc.mesh, sc, (corners[0][0], y_top, corners[0][1]), (corners[1][0], y_top, corners[1][1]),
              (corners[2][0], y_top, corners[2][1]), (corners[3][0], y_top, corners[3][1]),
              mat, uv_scale=2.0, force_up=True)
    for i in range(4):
        a = corners[i]
        b = corners[(i + 1) % 4]
        nx, nz = b[1] - a[1], -(b[0] - a[0])
        L = math.hypot(nx, nz) or 1.0
        emit_outward_quad(sc.mesh, sc, (a[0], y_bot, a[1]), (b[0], y_bot, b[1]),
                          (b[0], y_top, b[1]), (a[0], y_top, a[1]), nx / L, nz / L, mat, uv_scale=2.0)


def emit_door_canopy(sc, fr, uc, y_plinth, floor_h, door_mat="plinth_dark_de", canopy_mat="DarkMetalFrameDE"):
    """Lean German residential entrance: dark door leaf + cantilevered slab canopy (3 quads = 12 verts)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    dw, dh = 0.92, min(2.06, floor_h - 0.28)
    a = (p0x + ux * (uc - dw * 0.5) + nx * 0.045, y_plinth + 0.02, p0z + uz * (uc - dw * 0.5) + nz * 0.045)
    b = (p0x + ux * (uc + dw * 0.5) + nx * 0.045, y_plinth + 0.02, p0z + uz * (uc + dw * 0.5) + nz * 0.045)
    c = (p0x + ux * (uc + dw * 0.5) + nx * 0.045, y_plinth + dh, p0z + uz * (uc + dw * 0.5) + nz * 0.045)
    d = (p0x + ux * (uc - dw * 0.5) + nx * 0.045, y_plinth + dh, p0z + uz * (uc - dw * 0.5) + nz * 0.045)
    emit_outward_quad(sc.mesh, sc, a, b, c, d, nx, nz, door_mat)
    cy = y_plinth + dh + 0.14
    cw, cd, ct = dw + 0.66, 0.76, 0.11
    u0, u1 = uc - cw * 0.5, uc + cw * 0.5
    ia = (p0x + ux * u0 + nx * 0.02, cy + ct, p0z + uz * u0 + nz * 0.02)
    ib = (p0x + ux * u1 + nx * 0.02, cy + ct, p0z + uz * u1 + nz * 0.02)
    ic = (p0x + ux * u1 + nx * cd, cy + ct, p0z + uz * u1 + nz * cd)
    id_ = (p0x + ux * u0 + nx * cd, cy + ct, p0z + uz * u0 + nz * cd)
    emit_quad(sc.mesh, sc, ia, ib, ic, id_, canopy_mat, uv_scale=2.0, force_up=True)
    fa = (p0x + ux * u0 + nx * cd, cy, p0z + uz * u0 + nz * cd)
    fb = (p0x + ux * u1 + nx * cd, cy, p0z + uz * u1 + nz * cd)
    fc = (p0x + ux * u1 + nx * cd, cy + ct, p0z + uz * u1 + nz * cd)
    fd = (p0x + ux * u0 + nx * cd, cy + ct, p0z + uz * u0 + nz * cd)
    emit_outward_quad(sc.mesh, sc, fa, fb, fc, fd, nx, nz, canopy_mat)
    # entrance stone step (front riser + top tread, 8v)
    sw_step, sd_step, sh_step = dw + 0.42, 0.50, 0.15
    su0, su1 = uc - sw_step * 0.5, uc + sw_step * 0.5
    sy0 = y_plinth
    sta = (p0x + ux * su0 + nx * sd_step, sy0, p0z + uz * su0 + nz * sd_step)
    stb = (p0x + ux * su1 + nx * sd_step, sy0, p0z + uz * su1 + nz * sd_step)
    stc = (p0x + ux * su1 + nx * sd_step, sy0 + sh_step, p0z + uz * su1 + nz * sd_step)
    std = (p0x + ux * su0 + nx * sd_step, sy0 + sh_step, p0z + uz * su0 + nz * sd_step)
    emit_outward_quad(sc.mesh, sc, sta, stb, stc, std, nx, nz, "granite_de", uv_scale=1.0)
    tt_a = (p0x + ux * su0 + nx * 0.02, sy0 + sh_step, p0z + uz * su0 + nz * 0.02)
    tt_b = (p0x + ux * su1 + nx * 0.02, sy0 + sh_step, p0z + uz * su1 + nz * 0.02)
    emit_quad(sc.mesh, sc, tt_a, tt_b, stc, std, "granite_de", uv_scale=1.0, force_up=True)


def emit_shed_dormer(sc, fr, uc, eave_y, roof_h, short_span, wall_mat):
    """Lean merged shed dormer (Schleppgaube) on a gable slope: front wall + window + roof quad + 2 cheeks (18v)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    half_s, ov = short_span * 0.5, 0.32
    if half_s < 2.6 or roof_h < 1.35:
        return False

    def h_main(d):
        return eave_y + roof_h * (d + ov) / (half_s + ov)

    d0 = min(1.45, 0.24 * short_span)
    d1 = d0 + 1.35
    if d1 > half_s - 0.35:
        d1 = half_s - 0.35
    if d1 <= d0 + 0.55:
        return False
    h0 = h_main(d0) + 0.03
    h1 = h_main(d1) - 0.03
    hd = 0.88
    yt = h0 + hd
    if h1 < yt + 0.06:
        h1 = yt + 0.06
    w_d = 1.36
    hl = w_d * 0.5
    # Front-plane base points pulled d0 inward from the face line
    def FP(su, y, d):
        return (p0x + ux * (uc + su) - nx * d, y, p0z + uz * (uc + su) - nz * d)

    fl_b, fr_b = FP(-hl, h0, d0), FP(hl, h0, d0)
    fl_t, fr_t = FP(-hl, yt, d0), FP(hl, yt, d0)
    emit_outward_quad(sc.mesh, sc, fl_b, fr_b, fr_t, fl_t, nx, nz, wall_mat)
    # window inset on front wall
    wi = 0.16
    wy0, wy1 = h0 + 0.20, yt - 0.16
    wa = FP(-hl + wi, wy0, d0 - 0.035)
    wb = FP(hl - wi, wy0, d0 - 0.035)
    wc = FP(hl - wi, wy1, d0 - 0.035)
    wd = FP(-hl + wi, wy1, d0 - 0.035)
    emit_outward_quad(sc.mesh, sc, wa, wb, wc, wd, nx, nz, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    # roof quad from front top edge back into main roof surface (force up-facing normal)
    bl_b, br_b = FP(-hl - 0.06, h1, d1), FP(hl + 0.06, h1, d1)
    emit_quad(sc.mesh, sc, fl_t, fr_t, br_b, bl_b, "roof_clay_de", uv_scale=1.0, force_up=True)
    # cheek wedges (triangles)
    for su, sgn in ((-hl, -1.0), (hl, 1.0)):
        p_b = FP(su, h_main(d0) - 0.02, d0)
        p_t = FP(su, yt, d0)
        p_k = FP(su, h1, d1)
        emit_tri_outward(sc.mesh, sc, p_b, p_t, p_k, ux * sgn, uz * sgn, wall_mat, uv_scale=2.0)
    return True


def add_lean_building(sc, fp_in, floors, floor_h, roof, roof_mat, wall_mat, name="b",
                      plinth_h=0.55, add_cornice=True, roof_h=None, simple_flat=False,
                      has_plinth_mat=True, collider=True, with_plinth_cap=None, force_long_axis=None,
                      flat_deck_mat=None, flat_parapet=False):
    """Custom lean 4-sided/multi-sided German building grounded on live FSB with buried skirt."""
    fp = ensure_ccw(fp_in)
    n = len(fp)
    cx, cz = poly_centroid(fp)
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    samp = list(fp) + [(cx, cz)]
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        samp.append((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])))
    g_fp = min(sample_ground_y(sc.fsb, x, z) for x, z in samp)
    # AABB corners guard
    g_all = min([g_fp] + [sample_ground_y(sc.fsb, x, z) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))])
    y_bot = g_all - 2.0
    plinth_top = g_fp + plinth_h
    eave_y = plinth_top + floors * floor_h
    plinth_mat = "plinth_dark_de" if (has_plinth_mat and wall_mat.startswith("plaster")) else "concrete_conc"
    mesh = sc.mesh
    if with_plinth_cap is None:
        with_plinth_cap = (not simple_flat)

    faces = []
    for i in range(n):
        p0, p1 = fp[i], fp[(i + 1) % n]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 0.25:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        # plinth wall
        emit_outward_quad(mesh, sc,
                          (p0[0] + nx * 0.035, y_bot, p0[1] + nz * 0.035),
                          (p1[0] + nx * 0.035, y_bot, p1[1] + nz * 0.035),
                          (p1[0] + nx * 0.035, plinth_top, p1[1] + nz * 0.035),
                          (p0[0] + nx * 0.035, plinth_top, p0[1] + nz * 0.035),
                          nx, nz, plinth_mat, uv_scale=2.0)
        if with_plinth_cap:
            emit_quad(mesh, sc,
                      (p0[0] + nx * 0.035, plinth_top, p0[1] + nz * 0.035),
                      (p1[0] + nx * 0.035, plinth_top, p1[1] + nz * 0.035),
                      (p1[0] + nx * 0.10, plinth_top, p1[1] + nz * 0.10),
                      (p0[0] + nx * 0.10, plinth_top, p0[1] + nz * 0.10),
                      "granite_de", force_up=True)
        # main wall
        emit_outward_quad(mesh, sc,
                          (p0[0], plinth_top, p0[1]), (p1[0], plinth_top, p1[1]),
                          (p1[0], eave_y, p1[1]), (p0[0], eave_y, p0[1]),
                          nx, nz, wall_mat, uv_scale=2.0)
        if add_cornice:
            emit_outward_quad(mesh, sc,
                              (p0[0] + nx * 0.07, eave_y - 0.17, p0[1] + nz * 0.07),
                              (p1[0] + nx * 0.07, eave_y - 0.17, p1[1] + nz * 0.07),
                              (p1[0] + nx * 0.07, eave_y, p1[1] + nz * 0.07),
                              (p0[0] + nx * 0.07, eave_y, p0[1] + nz * 0.07),
                              nx, nz, "plinth_dark_de", uv_scale=2.0)
        faces.append({"p0": p0, "p1": p1, "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L})

    rh = roof_h
    if roof in ("gable", "hip") and len(faces) == 4:
        ov = 0.32
        nbrs = []
        for i in range(4):
            f_cur = faces[i]
            f_prev = faces[(i - 1) % 4]
            ex = f_cur["nx"] + f_prev["nx"]
            ez = f_cur["nz"] + f_prev["nz"]
            el = math.hypot(ex, ez) or 1.0
            nbrs.append((fp[i][0] + ex / el * ov * 1.12, fp[i][1] + ez / el * ov * 1.12))
        y_e = eave_y - 0.05
        L0 = faces[0]["L"]
        L1 = faces[1]["L"]
        short_span = min(L0, L1)
        if rh is None:
            rh = min(3.25, max(1.20, short_span * (0.29 if roof == "gable" else 0.26)))
        y_r = eave_y + rh
        use_02 = (L0 >= L1)
        if force_long_axis is not None:
            fx_, fz_ = force_long_axis
            dot0 = abs(faces[0]["ux"] * fx_ + faces[0]["uz"] * fz_)
            dot1 = abs(faces[1]["ux"] * fx_ + faces[1]["uz"] * fz_)
            use_02 = (dot0 >= dot1)
        if roof == "gable":
            if use_02:
                fr = faces[0]
                fr2 = faces[2]
                r0 = (0.5 * (fp[3][0] + fp[0][0]), 0.5 * (fp[3][1] + fp[0][1]))
                r1 = (0.5 * (fp[1][0] + fp[2][0]), 0.5 * (fp[1][1] + fp[2][1]))
                emit_outward_quad(mesh, sc, (nbrs[0][0], y_e, nbrs[0][1]), (nbrs[1][0], y_e, nbrs[1][1]),
                                  (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1]), fr["nx"], fr["nz"], roof_mat, uv_scale=1.0)
                emit_outward_quad(mesh, sc, (nbrs[2][0], y_e, nbrs[2][1]), (nbrs[3][0], y_e, nbrs[3][1]),
                                  (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1]), fr2["nx"], fr2["nz"], roof_mat, uv_scale=1.0)
                gable_faces = (1, 3)
            else:
                fr = faces[1]
                fr2 = faces[3]
                r0 = (0.5 * (fp[0][0] + fp[1][0]), 0.5 * (fp[0][1] + fp[1][1]))
                r1 = (0.5 * (fp[2][0] + fp[3][0]), 0.5 * (fp[2][1] + fp[3][1]))
                emit_outward_quad(mesh, sc, (nbrs[1][0], y_e, nbrs[1][1]), (nbrs[2][0], y_e, nbrs[2][1]),
                                  (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1]), fr["nx"], fr["nz"], roof_mat, uv_scale=1.0)
                emit_outward_quad(mesh, sc, (nbrs[3][0], y_e, nbrs[3][1]), (nbrs[0][0], y_e, nbrs[0][1]),
                                  (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1]), fr2["nx"], fr2["nz"], roof_mat, uv_scale=1.0)
                gable_faces = (0, 2)
            for fi in gable_faces:
                frg = faces[fi]
                p_l = (frg["p0"][0], y_e, frg["p0"][1])
                p_r = (frg["p1"][0], y_e, frg["p1"][1])
                p_m = (frg["p0"][0] + frg["ux"] * frg["L"] * 0.5, y_r, frg["p0"][1] + frg["uz"] * frg["L"] * 0.5)
                emit_tri_outward(mesh, sc, p_l, p_r, p_m, frg["nx"], frg["nz"], wall_mat, uv_scale=2.0)
        else:  # hip
            if use_02:
                fr = faces[0]
                fr2 = faces[2]
                half = max(0.0, (L0 - L1) * 0.5)
                r0 = (cx - fr["ux"] * half, cz - fr["uz"] * half)
                r1 = (cx + fr["ux"] * half, cz + fr["uz"] * half)
                emit_outward_quad(mesh, sc, (nbrs[0][0], y_e, nbrs[0][1]), (nbrs[1][0], y_e, nbrs[1][1]),
                                  (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1]), fr["nx"], fr["nz"], roof_mat, uv_scale=1.0)
                emit_outward_quad(mesh, sc, (nbrs[2][0], y_e, nbrs[2][1]), (nbrs[3][0], y_e, nbrs[3][1]),
                                  (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1]), fr2["nx"], fr2["nz"], roof_mat, uv_scale=1.0)
                end_pairs = ((1, r1), (3, r0))
            else:
                fr = faces[1]
                fr2 = faces[3]
                half = max(0.0, (L1 - L0) * 0.5)
                r0 = (cx - fr["ux"] * half, cz - fr["uz"] * half)
                r1 = (cx + fr["ux"] * half, cz + fr["uz"] * half)
                emit_outward_quad(mesh, sc, (nbrs[1][0], y_e, nbrs[1][1]), (nbrs[2][0], y_e, nbrs[2][1]),
                                  (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1]), fr["nx"], fr["nz"], roof_mat, uv_scale=1.0)
                emit_outward_quad(mesh, sc, (nbrs[3][0], y_e, nbrs[3][1]), (nbrs[0][0], y_e, nbrs[0][1]),
                                  (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1]), fr2["nx"], fr2["nz"], roof_mat, uv_scale=1.0)
                end_pairs = ((2, r1), (0, r0))
            for fi, rp in end_pairs:
                frg = faces[fi]
                a_w = (nbrs[fi][0], y_e, nbrs[fi][1])
                b_w = (nbrs[(fi + 1) % 4][0], y_e, nbrs[(fi + 1) % 4][1])
                emit_tri_outward(mesh, sc, a_w, b_w, (rp[0], y_r, rp[1]), frg["nx"], frg["nz"], roof_mat, uv_scale=1.0)
    else:
        # flat roof: flush gravel-ballast deck + optional lean 4-corner parapet lip
        deck_mat = flat_deck_mat or roof_mat
        if flat_parapet and n == 4:
            rh = 0.26
            top_y = eave_y + rh
            deck_y = eave_y
            import math as _m
            deck = [(p[0], deck_y, p[1]) for p in fp]
            emit_quad(mesh, sc, deck[0], deck[1], deck[2], deck[3], deck_mat, uv_scale=2.0, force_up=True)
            for i in range(4):
                frg = faces[i]
                p0, p1 = frg["p0"], frg["p1"]
                nx, nz = frg["nx"], frg["nz"]
                # outer parapet lip (flush with wall face, slightly proud)
                emit_outward_quad(mesh, sc,
                                  (p0[0] + nx * 0.05, eave_y - 0.02, p0[1] + nz * 0.05),
                                  (p1[0] + nx * 0.05, eave_y - 0.02, p1[1] + nz * 0.05),
                                  (p1[0] + nx * 0.05, top_y, p1[1] + nz * 0.05),
                                  (p0[0] + nx * 0.05, top_y, p0[1] + nz * 0.05), nx, nz, wall_mat)
                # concrete coping strip on top (from outer edge to 0.18 m inward)
                c0 = (p0[0] + nx * 0.05, top_y, p0[1] + nz * 0.05)
                c1 = (p1[0] + nx * 0.05, top_y, p1[1] + nz * 0.05)
                c2 = (p1[0] - nx * 0.18, top_y, p1[1] - nz * 0.18)
                c3 = (p0[0] - nx * 0.18, top_y, p0[1] - nz * 0.18)
                emit_quad(mesh, sc, c0, c1, c2, c3, "concrete_conc", force_up=True)
            flat_deck_y = deck_y
        else:
            rh = 0.0
            top_y = eave_y
            deck = [(p[0], top_y, p[1]) for p in fp]
            if n == 4:
                emit_quad(mesh, sc, deck[0], deck[1], deck[2], deck[3], deck_mat, uv_scale=2.0, force_up=True)
            else:
                cc = sc.to_local(cx, top_y, cz)
                ci = mesh.add_vert(*cc)
                for i in range(n):
                    a_ = sc.to_local(cx, top_y, cz)
                    b_ = sc.to_local(deck[i][0], top_y, deck[i][2])
                    c_ = sc.to_local(deck[(i + 1) % n][0], top_y, deck[(i + 1) % n][2])
                    e1 = (b_[0] - a_[0], b_[1] - a_[1])
                    e2 = (c_[0] - a_[0], c_[1] - a_[1])
                    if e1[0] * e2[1] - e1[1] * e2[0] >= 0:
                        mesh.add_face((ci, mesh.add_vert(*b_), mesh.add_vert(*c_)), deck_mat, uvs=[(0.5, 0.5), (0, 0), (1, 0)])
                    else:
                        mesh.add_face((ci, mesh.add_vert(*c_), mesh.add_vert(*b_)), deck_mat, uvs=[(0.5, 0.5), (1, 0), (0, 0)])
            flat_deck_y = top_y

    if collider:
        cx_o, cz_o = poly_centroid(fp)
        try:
            corners, met = kbk.oriented_rect_from_poly(fp)
        except Exception:
            met = None
        if met is not None:
            sc.register_collision_box(
                box_id=name, kind="building", cx=met["cx"], cz=met["cz"],
                length=met["length"], width=met["width"], yaw_deg=math.degrees(met["yaw_rad"]),
                base_y=g_fp, height=(eave_y + rh) - g_fp, footprint_xz=fp,
            )
    return {
        "faces": faces, "plinth_top": plinth_top, "eave_y": eave_y, "floors": floors,
        "floor_h": floor_h, "roof": roof, "roof_h": rh, "fp": fp, "cx": cx, "cz": cz,
        "g_fp": g_fp, "area": poly_area(fp), "h_total": (eave_y + rh) - g_fp,
        "flat_deck_y": (flat_deck_y if roof == "flat" else eave_y),
    }


# ---------------------------------------------------------------------------
# Building typology selection
# ---------------------------------------------------------------------------

def shop_label_for(bld):
    bid = str(bld.get("id") or "")
    nm = (bld.get("name") or "").lower()
    sh = (bld.get("shop_name") or "").lower()
    if bid == SHOP_BROLL_ID or "broll" in nm or "broll" in sh:
        return "GETRAENKE BROLL"
    if bid == SHOP_NORKIN_ID or "norkin" in nm or "norkin" in sh:
        return "NORKIN"
    return ""


def pick_building_style(bld, idx):
    nm = (bld.get("name") or "").lower()
    sh = (bld.get("shop_name") or "").lower()
    bt = (bld.get("building_type") or "").lower()
    rs = (bld.get("roof_shape") or "").lower()
    bcol = (bld.get("building_colour") or "").lower()
    bmat = (bld.get("building_material") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    area = float(bld.get("area_m2") or 100.0)
    h = float(bld.get("height_m") or 9.0)
    label = shop_label_for(bld)

    if "kapelle" in nm:
        wall, roof, roof_mat = "stone_wall_de", "hip", "roof_slate_de"
    elif "pumpstation" in nm:
        wall, roof, roof_mat = "plaster_grey_de", "flat", "roof_slate_de"
    elif label == "GETRAENKE BROLL":
        wall, roof, roof_mat = "plaster_cream_de", "flat", "roof_metal_de"
    elif label == "NORKIN":
        wall, roof, roof_mat = "plaster_grey_de", "flat", "roof_metal_de"
    elif bt in ("industrial", "warehouse", "commercial", "retail"):
        wall = "plaster_grey_de" if idx % 2 == 0 else "brick_sand_de"
        roof, roof_mat = "flat", ("roof_metal_de" if idx % 3 != 0 else "roof_slate_de")
    elif bt in ("garage", "garages", "carport", "hut", "shed", "shelter"):
        wall, roof, roof_mat = ("plaster_grey_de" if idx % 2 == 0 else "concrete_conc"), "flat", "concrete_conc"
    elif h >= 18.0:
        wall = ["plaster_grey_de", "plaster_cream_de", "plaster_warm_de"][idx % 3]
        roof, roof_mat = "flat", ("roof_slate_de" if idx % 2 == 0 else "roof_metal_de")
    elif bt in ("apartments", "residential") and h >= 11.5:
        wall = ["plaster_cream_de", "plaster_warm_de", "plaster_grey_de", "brick_sand_de"][idx % 4]
        roof = "flat" if "flat" in rs else ("hip" if "hip" in rs else "gable")
        roof_mat = "roof_slate_de" if ("slate" in rcol or "black" in rcol or "grey" in rcol) else "roof_clay_de"
    else:
        if "brick" in bmat or "red" in bcol:
            wall = "brick_red_de" if idx % 3 == 0 else "brick_sand_de"
        elif "grey" in bcol or "gray" in bcol:
            wall = "plaster_grey_de"
        elif "dark" in bcol or "brown" in bcol:
            wall = "plaster_warm_de"
        else:
            wall = ["plaster_cream_de", "plaster_warm_de", "plaster_grey_de", "brick_sand_de",
                    "plaster_cream_de", "plaster_warm_de", "brick_red_de"][idx % 7]
        if "flat" in rs or "skillion" in rs:
            roof, roof_mat = "flat", "roof_slate_de"
        elif "hip" in rs:
            roof, roof_mat = "hip", ("roof_clay_de" if idx % 3 != 0 else "roof_slate_de")
        else:
            roof = "gable" if (idx % 5 != 0 or area < 200) else "hip"
            # Wolfsanger is predominantly red-clay tiled roofs with occasional slate accents
            roof_mat = "roof_clay_de" if (idx % 5 != 0) else "roof_slate_de"
    return wall, roof, roof_mat


def is_selected_building(bld):
    """Cycle 4: every building inside bbox is selected; tiny sheds (< 22 m2) go through
    the lean 2.85 m capped shed builder with GarageDoorSteelDE doors."""
    return True


def is_tiny_shed(bld, area):
    t = (bld.get("building_type") or "").lower()
    if t in ("carport", "hut", "shed", "shelter", "roof"):
        return area < 250.0
    return area < 22.0


def build_tiny_shed(sc, bld, bounds, idx, block_key=""):
    """Lean recovered garage/shed (<= 22 m2): capped at 2.80-2.95 m with steel garage door."""
    raw = bld_poly_raw(bld)
    if len(raw) < 3:
        return None
    fp = safe_footprint(sc, raw, bounds, min_area=1.8, pad=0.30, max_pts=9)
    if fp is None:
        fp = safe_footprint(sc, raw, bounds, min_area=1.2, pad=0.20, max_pts=9)
    if fp is None:
        return None
    bt = (bld.get("building_type") or "").lower()
    wall, roof, roof_mat = pick_building_style(bld, idx)
    if bt in ("garages", "garage") or idx % 3 == 0:
        roof_mat = "concrete_conc"
    floor_h = 2.50
    rec = add_lean_building(
        sc, fp, floors=1, floor_h=floor_h, roof="flat", roof_mat=roof_mat, wall_mat=wall,
        name=f"{block_key}_{idx:03d}_t"[:34], plinth_h=0.35, add_cornice=False,
        simple_flat=True, has_plinth_mat=False, with_plinth_cap=False, collider=True,
    )
    faces = rec["faces"]
    if not faces:
        return rec
    order = sorted(range(len(faces)), key=lambda k: -faces[k]["L"])
    fr = faces[order[0]]
    L = fr["L"]
    if L >= 1.6:
        nd = 2 if L >= 5.4 else 1
        for k in range(nd):
            uc = L * (k + 0.5) / nd
            ww = min(2.45, (L / nd) * 0.80)
            ya = rec["plinth_top"] + 0.03
            yb = rec["plinth_top"] + min(2.12, floor_h - 0.10)
            p0x, p0z = fr["p0"]
            nx, nz, ux, uz = fr["nx"], fr["nz"], fr["ux"], fr["uz"]
            pts = [(p0x + ux * (uc - ww * 0.5) + nx * 0.04, ya, p0z + uz * (uc - ww * 0.5) + nz * 0.04),
                   (p0x + ux * (uc + ww * 0.5) + nx * 0.04, ya, p0z + uz * (uc + ww * 0.5) + nz * 0.04),
                   (p0x + ux * (uc + ww * 0.5) + nx * 0.04, yb, p0z + uz * (uc + ww * 0.5) + nz * 0.04),
                   (p0x + ux * (uc - ww * 0.5) + nx * 0.04, yb, p0z + uz * (uc - ww * 0.5) + nz * 0.04)]
            emit_outward_quad(sc.mesh, sc, pts[0], pts[1], pts[2], pts[3], nx, nz, "GarageDoorSteelDE", uv_scale=2.0)
    return rec


def build_one_footprint(sc, bld, chunk, bounds, idx, mode="full", block_key=""):
    """Build one building (or sliced chunk) on `sc` with adaptive budget `mode`."""
    BCAP = BLOCK_BUILD_CAP.get(block_key, MAX_BUILD_VERTS)
    nm = (bld.get("name") or "").lower()
    sh = (bld.get("shop_name") or "").lower()
    bt = (bld.get("building_type") or "").lower()
    rs = (bld.get("roof_shape") or "").lower()
    bcol = (bld.get("building_colour") or "").lower()
    bmat = (bld.get("building_material") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    area_orig = float(bld.get("area_m2") or 100.0)
    h_total = float(bld.get("height_m") or 9.0)
    label = shop_label_for(bld)

    if isinstance(chunk, dict):
        fp_raw = chunk["pts"]
        long_axis = chunk.get("long_axis")
        parent_w = chunk.get("parent_width")
        is_zig_chunk = bool(chunk.get("is_zigzag"))
    else:
        fp_raw = chunk
        long_axis = None
        parent_w = None
        is_zig_chunk = False

    # Garages & sheds: realistic 2.5-3.0 m single story
    is_garage = bt in ("garages", "garage", "carport", "hut", "shed", "shelter")
    if is_garage:
        h_total = 2.85

    wall, roof, roof_mat = pick_building_style(bld, idx)

    # Sliced zigzag apartment chunks: align to parent OBB axes as rectangular sections
    # so long pitched roofs read continuously across chunks instead of saw-toothing.
    fp = None
    if is_zig_chunk and long_axis is not None:
        try:
            corners, met = kbk.oriented_rect_from_poly(fp_raw)
            ux, uz = long_axis
            vx, vz = -uz, ux
            us = [p[0] * ux + p[1] * uz for p in corners]
            vs = [p[0] * vx + p[1] * vz for p in corners]
            ua, ub = min(us), max(us)
            va, vb = min(vs), max(vs)
            if ub - ua > 31.0:
                um = 0.5 * (ua + ub)
                ua, ub = um - 15.0, um + 15.0
            if vb - va > 48.0:
                vm = 0.5 * (va + vb)
                va, vb = vm - 24.0, vm + 24.0
            pa_chunk = poly_area(fp_raw)
            rect_area = max(1.0, (ub - ua) * (vb - va))
            sf = math.sqrt(max(0.30, min(1.0, pa_chunk / rect_area)))
            um, vm = 0.5 * (ua + ub), 0.5 * (va + vb)
            ua, ub = um - 0.5 * (ub - ua) * sf, um + 0.5 * (ub - ua) * sf
            va, vb = vm - 0.5 * (vb - va) * sf, vm + 0.5 * (vb - va) * sf
            fp_rect = [
                (ua * ux + va * vx, ua * uz + va * vz),
                (ub * ux + va * vx, ub * uz + va * vz),
                (ub * ux + vb * vx, ub * uz + vb * vz),
                (ua * ux + vb * vx, ua * uz + vb * vz),
            ]
            fp = safe_footprint(sc, fp_rect, bounds, min_area=14.0, pad=0.62, max_pts=4)
            if fp is None:
                fp = safe_footprint(sc, fp_raw, bounds, min_area=14.0, pad=0.62, max_pts=9)
            if "flat" in rs:
                roof, roof_mat = "flat", "roof_slate_de"
            else:
                roof, roof_mat = "gable", "roof_clay_de"
        except Exception:
            fp = safe_footprint(sc, fp_raw, bounds, min_area=14.0, pad=0.62, max_pts=9)
    else:
        fp = safe_footprint(sc, fp_raw, bounds, min_area=14.0, pad=0.62, max_pts=9)
    if fp is None:
        return None
    if (not is_zig_chunk) and roof in ("gable", "hip") and len(fp) != 4:
        try:
            corners, met = kbk.oriented_rect_from_poly(fp)
            cx0, cz0 = float(met["cx"]), float(met["cz"])
            pa = poly_area(fp)
            sc_f = math.sqrt(max(0.20, min(1.0, pa / max(1.0, float(met["area"])))))
            fp_rect = [(cx0 + (p[0] - cx0) * sc_f, cz0 + (p[1] - cz0) * sc_f) for p in corners]
            fp2 = safe_footprint(sc, fp_rect, bounds, min_area=14.0, pad=0.62, max_pts=4)
            if fp2 is not None:
                fp = fp2
        except Exception:
            roof, roof_mat = "flat", "roof_slate_de"

    area = poly_area(fp)
    # Height -> floors / floor_h
    short_span = None
    if is_zig_chunk and parent_w:
        short_span = min(16.0, max(9.0, float(parent_w) * 0.42))
    if roof == "flat":
        rh = 0.0
    else:
        if short_span is None:
            try:
                L_edges = []
                for i in range(len(fp)):
                    a = fp[i]
                    b = fp[(i + 1) % len(fp)]
                    L_edges.append(math.hypot(b[0] - a[0], b[1] - a[1]))
                short_span = min(L_edges[0], L_edges[1]) if len(L_edges) == 4 else min(L_edges)
            except Exception:
                short_span = 8.0
        if is_zig_chunk:
            rh = 2.85
        else:
            rh = min(3.25, max(1.20, short_span * (0.29 if roof == "gable" else 0.26)))
    flat_parapet_pre = bool(roof == "flat" and not is_garage and mode in ("full", "slim")
                            and area >= 85.0 and not is_zig_chunk)
    _flat_add = 0.26 if flat_parapet_pre else 0.0
    wall_h = max(2.5, h_total - 0.55 - _flat_add) if roof == "flat" else max(2.5, h_total - 0.55 - rh)
    if is_garage:
        floors = 1
        floor_h = max(2.2, h_total - 0.55 - rh)
    elif roof == "flat":
        floors = max(1, min(10, int(round(wall_h / 3.0))))
        floor_h = max(2.55, wall_h / floors)
    else:
        floors = max(1, min(6, int(round(wall_h / 2.85))))
        floor_h = max(2.55, wall_h / floors)

    is_hero_named = bool(nm)
    is_shop = bool(label)
    is_tower = h_total >= 17.5 and not is_garage
    is_hall = bt in ("industrial", "warehouse", "commercial", "retail") or area >= 900.0
    is_small_house = (not is_garage and not is_tower and not is_hall and not is_hero_named
                      and area < 85.0 and bt in ("yes", "terrace", "residential", "house"))
    flat_parapet = bool(flat_parapet_pre and len(fp) == 4)
    simple_flat = (roof == "flat" and not flat_parapet)
    simple_core = (is_garage or is_small_house or area < 130.0 or mode in ("slim", "ultra", "none"))
    add_cornice = (area >= 150.0 and not simple_flat and mode == "full" and not is_small_house
                   and roof != "flat")
    keep_plinth_cap = (not simple_core) and (is_hero_named or is_hall or is_tower or is_shop
                                             or (idx % 3 == 0))

    name = f"{block_key}_{idx:03d}"[:34]
    rec = add_lean_building(
        sc, fp, floors=floors, floor_h=round(floor_h, 3), roof=roof, roof_mat=roof_mat,
        wall_mat=wall, name=name, plinth_h=0.55, add_cornice=add_cornice,
        simple_flat=simple_flat, has_plinth_mat=(not is_garage),
        with_plinth_cap=keep_plinth_cap,
        roof_h=rh if is_zig_chunk else None,
        force_long_axis=long_axis if is_zig_chunk else None,
        flat_deck_mat=("RoofGravelDE" if (roof == "flat" and not is_garage and roof_mat != "concrete_conc") else None),
        flat_parapet=flat_parapet,
    )
    faces = rec["faces"]
    if not faces:
        return rec
    shutters_on = (mode == "full" and not is_hall and not is_tower and not is_garage
                   and not is_shop and area < 230.0 and idx % 2 == 0)

    # Sort faces by length descending
    order = sorted(range(len(faces)), key=lambda k: -faces[k]["L"])
    main_i = order[0]
    second_i = order[1] if len(order) > 1 else None
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]

    # --- Garage doors ---
    if is_garage:
        if mode != "none" and faces[main_i]["L"] >= 2.4:
            fr = faces[main_i]
            L = fr["L"]
            nd = max(1, min(4, int(L / 3.4)))
            for k in range(nd):
                uc = L * (k + 0.5) / nd
                ww = min(2.55, L / nd * 0.80)
                ya = rec["plinth_top"] + 0.08
                yb = rec["plinth_top"] + min(2.20, floor_h - 0.15)
                # garage door panel (single quad)
                p0x, p0z = fr["p0"]
                w_pts = {
                    "a": (p0x + fr["ux"] * (uc - ww * 0.5) + fr["nx"] * 0.04, ya, p0z + fr["uz"] * (uc - ww * 0.5) + fr["nz"] * 0.04),
                    "b": (p0x + fr["ux"] * (uc + ww * 0.5) + fr["nx"] * 0.04, ya, p0z + fr["uz"] * (uc + ww * 0.5) + fr["nz"] * 0.04),
                    "c": (p0x + fr["ux"] * (uc + ww * 0.5) + fr["nx"] * 0.04, yb, p0z + fr["uz"] * (uc + ww * 0.5) + fr["nz"] * 0.04),
                    "d": (p0x + fr["ux"] * (uc - ww * 0.5) + fr["nx"] * 0.04, yb, p0z + fr["uz"] * (uc - ww * 0.5) + fr["nz"] * 0.04),
                }
                emit_outward_quad(sc.mesh, sc, w_pts["a"], w_pts["b"], w_pts["c"], w_pts["d"],
                                  fr["nx"], fr["nz"], "GarageDoorSteelDE", uv_scale=2.0)
        return rec

    # Cycle 5: camera-corridor priority for dense apartment side-wall window grids
    near_cam = False
    for _cxm, _czm in CAMERA_LANDMARKS.get(block_key, ()):
        if math.hypot(rec["cx"] - _cxm, rec["cz"] - _czm) <= 72.0:
            near_cam = True
            break

    # --- Windows ---
    if mode != "none" and len(sc.mesh.verts) < BCAP + 3200:
        for rank, fi in enumerate(order):
            fr = faces[fi]
            L = fr["L"]
            if L < 3.4:
                continue
            is_main = (rank == 0)
            is_sec = (rank == 1)

            if is_shop:
                if not is_main and not is_sec and L < 7.0:
                    continue
                nb = max(1, min(4, int(round((L - 1.2) / 4.2))))
                style = "casement" if is_main else "simple"
            elif mode == "ultra":
                if not is_main:
                    continue
                nb = 1
                style = "simple" if (bt in ("apartments", "residential") and floors >= 3) else "bare"
            elif mode == "slim":
                is_apt_win = (bt in ("apartments", "residential") and floors >= 3)
                if is_apt_win:
                    # Cycle 5: slim 3-4 storey apartments keep framed+sill windows on TWO facades
                    if not is_main and not (is_sec and L >= 6.5):
                        continue
                    if is_main:
                        nb = max(1, min(3, int(round((L - 1.4) / 5.0))))
                    else:
                        nb = max(1, min(2, int(round((L - 1.4) / 5.0))))
                    style = "simple"
                else:
                    if not is_main and not (is_sec and L >= 11.0):
                        continue
                    nb = 1 if not is_main else (2 if L >= 12.0 else 1)
                    style = "simple" if is_main else "bare"
            else:
                # full mode
                if is_tower:
                    if not is_main and L < 7.0:
                        continue
                    nb = (2 if L >= 15.0 else 1) if is_main else 1
                    style = "simple"
                elif bt in ("apartments", "residential") and floors >= 3:
                    # Cycle 5: apartments along camera corridors get dense 2-bay framed+sill grids
                    # on their four largest street walls (fixes the cam07 blank beige wall);
                    # other apartments keep framed side windows on their two largest side faces.
                    if is_main:
                        if near_cam:
                            nb = max(1, min(4, int(round((L - 1.4) / 5.2))))
                        else:
                            nb = max(1, min(3, int(round((L - 2.0) / 6.2))))
                        style = "casement" if (floors <= 4 and area >= 230.0 and idx % 2 == 0) else "simple"
                    elif near_cam:
                        if rank <= 4 and L >= 5.0:
                            nb = 2 if L >= 8.0 else 1
                            style = "simple"
                        elif L >= 9.0:
                            nb = 1
                            style = "simple"
                        else:
                            continue
                    else:
                        if L >= 9.0:
                            nb = max(1, min(3, int(round((L - 2.0) / 5.4))))
                            style = "simple"
                        else:
                            continue
                elif is_hall:
                    if not is_main and L < 12.0:
                        continue
                    nb = max(1, min(4, int(round((L - 1.5) / 7.5)))) if is_main else 1
                    style = "simple" if is_main else "bare"
                elif is_hero_named:
                    if not is_main and L < 5.0:
                        continue
                    nb = max(1, min(5, int(round((L - 1.2) / 3.8))))
                    style = "frame" if is_main else ("casement" if is_sec else "bare")
                elif is_zig_chunk:
                    if not is_main and not (is_sec and L > 9.0):
                        continue
                    nb = max(1, min(3, int(round((L - 1.4) / 5.2))))
                    style = "simple" if is_main else "bare"
                else:
                    if not is_main and not is_sec and L < 9.0:
                        continue
                    if is_main:
                        nb = max(1, min(3, int(round((L - 1.2) / 4.2))))
                        style = "casement" if (area >= 70.0 and idx % 3 != 2) else "simple"
                    elif is_sec and L >= 7.0:
                        nb = 1 if L < 14.0 else 2
                        style = "simple" if area >= 130.0 else "bare"
                    else:
                        nb = 1
                        style = "bare"
            usable = max(0.8, L - 1.0)
            bay_w = usable / nb
            if style == "bare":
                ww = min(1.55 if is_main else 1.25, bay_w * 0.56)
                wh = min(1.40, floor_h - 0.85)
            elif style == "simple":
                ww = min(1.35, bay_w * 0.48)
                wh = min(1.38 if not is_hall else 1.05, floor_h - 1.0)
            else:
                ww = min(1.30, bay_w * 0.48)
                wh = min(1.45, floor_h - 1.0)
            if wh < 0.55:
                continue
            wy_base = 0.88 if style != "bare" else 1.00
            fl_start = 1 if (is_shop and rank == 0) else 0
            for fl in range(fl_start, floors):
                fl_y0 = rec["plinth_top"] + fl * floor_h
                wy0 = fl_y0 + wy_base
                if wy0 + wh > rec["eave_y"] - 0.20:
                    wy0 = max(fl_y0 + 0.30, rec["eave_y"] - 0.20 - wh)
                use_shut = bool(shutters_on and style == "casement" and fl == 0 and is_main)
                for k in range(nb):
                    uc = 0.5 + usable * (k + 0.5) / nb
                    emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, style=style, shutters=use_shut)

    # --- Hero towers: lean balconies (skip even floors on 6+ storey) + entrance canopy ---
    if is_tower and mode in ("full", "slim") and len(sc.mesh.verts) < BCAP + 3500:
        fr_m = faces[main_i]
        L_m = fr_m["L"]
        nx, nz = fr_m["nx"], fr_m["nz"]
        yaw_f = math.atan2(fr_m["uz"], fr_m["ux"])
        ca, sa = math.cos(yaw_f), math.sin(yaw_f)

        def obox(cx_, y_c, cz_, lx, lz, dy, mat_, sides=(0,)):
            hx, hz = lx * 0.5, lz * 0.5
            cs = [(cx_ + x0 * ca - z0 * sa, cz_ + x0 * sa + z0 * ca)
                  for x0, z0 in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz))]
            y0_, y1_ = y_c - dy * 0.5, y_c + dy * 0.5
            emit_quad(sc.mesh, sc, (cs[0][0], y1_, cs[0][1]), (cs[1][0], y1_, cs[1][1]),
                      (cs[2][0], y1_, cs[2][1]), (cs[3][0], y1_, cs[3][1]), mat_, force_up=True)
            for i in sides:
                a, b = cs[i], cs[(i + 1) % 4]
                enx, enz = b[1] - a[1], -(b[0] - a[0])
                el = math.hypot(enx, enz) or 1.0
                emit_outward_quad(sc.mesh, sc, (a[0], y0_, a[1]), (b[0], y0_, b[1]),
                                  (b[0], y1_, b[1]), (a[0], y1_, a[1]), enx / el, enz / el, mat_)

        for fl in range(1, min(floors, 7)):
            if fl % 2 == 0 and floors > 5:
                continue
            fl_y = rec["plinth_top"] + fl * floor_h
            for uc_f in ((0.30, 0.70) if (L_m >= 21.0 and floors <= 6) else (0.50,)):
                uc = L_m * uc_f
                bx = fr_m["p0"][0] + fr_m["ux"] * uc + nx * 0.62
                bz = fr_m["p0"][1] + fr_m["uz"] * uc + nz * 0.62
                obox(bx, fl_y - 0.08, bz, 2.2, 1.05, 0.14, "concrete_conc", sides=(0,))
                # slim solid parapet/rail panel on outer edge (single quad, 4v)
                rx = fr_m["p0"][0] + fr_m["ux"] * uc + nx * 1.06
                rz = fr_m["p0"][1] + fr_m["uz"] * uc + nz * 1.06
                p_a = (rx - fr_m["ux"] * 1.08, fl_y + 0.02, rz - fr_m["uz"] * 1.08)
                p_b = (rx + fr_m["ux"] * 1.08, fl_y + 0.02, rz + fr_m["uz"] * 1.08)
                p_c = (rx + fr_m["ux"] * 1.08, fl_y + 0.92, rz + fr_m["uz"] * 1.08)
                p_d = (rx - fr_m["ux"] * 1.08, fl_y + 0.92, rz - fr_m["uz"] * 1.08)
                emit_outward_quad(sc.mesh, sc, p_a, p_b, p_c, p_d, nx, nz, "GalvSteelDE", uv_scale=1.5)
        # entrance canopy
        fr_e = faces[second_i] if second_i is not None else fr_m
        if fr_e["L"] >= 6.0:
            ex = fr_e["p0"][0] + fr_e["ux"] * (fr_e["L"] * 0.5) + fr_e["nx"] * 0.45
            ez = fr_e["p0"][1] + fr_e["uz"] * (fr_e["L"] * 0.5) + fr_e["nz"] * 0.45
            add_small_roof_box(sc, ex, rec["plinth_top"] + 2.35, ez, 1.8, 0.9, 0.12, "DarkMetalFrameDE",
                               yaw=math.atan2(fr_e["uz"], fr_e["ux"]))

    # --- Roof clutter (chimneys / HVAC / warehouse skylights) ---
    if mode in ("full", "slim") and len(sc.mesh.verts) < BCAP + 3500:
        cx_, cz_ = rec["cx"], rec["cz"]
        if (roof == "flat" and not is_garage
                and (is_hall or is_tower or area >= 150.0
                     or (bt in ("apartments", "residential") and floors >= 3 and area >= 120.0 and idx % 2 == 0))
                and not is_zig_chunk):
            roof_z = rec.get("flat_deck_y", rec["eave_y"]) + 0.03
            span_r = math.sqrt(max(40.0, area))
            oxr = 0.15 * span_r * ((idx % 3) - 1)
            ozr = 0.11 * span_r * (((idx // 3) % 3) - 1)
            add_small_roof_box(sc, cx_ + oxr, roof_z - 0.05, cz_ + ozr, 2.2 if is_hall else 1.5, 1.8 if is_hall else 1.3,
                               0.95 if is_hall else 1.25, "plaster_grey_de", yaw=0.0)
            if area >= 260.0 and idx % 3 != 2 and not is_hall:
                add_small_roof_box(sc, cx_ - oxr * 0.85, roof_z - 0.05, cz_ - ozr * 0.85, 1.15, 1.0, 0.72, "GalvSteelDE", yaw=0.0)
            if is_hall and area >= 900.0:
                add_small_roof_box(sc, cx_ + 5.5, roof_z - 0.05, cz_ - 4.0, 1.7, 1.4, 0.85, "GalvSteelDE", yaw=0.0)
                fr_h = faces[main_i]
                ux_, uz_ = fr_h["ux"], fr_h["uz"]
                for s_off in (-6.0, 0.0, 6.0):
                    su = fr_h["L"] * 0.5 + s_off
                    scx = fr_h["p0"][0] + ux_ * su
                    scz = fr_h["p0"][1] + uz_ * su
                    add_small_roof_box(sc, scx, roof_z - 0.02, scz, 2.6, 1.15, 0.38, "GalvSteelDE",
                                       yaw=math.atan2(uz_, ux_))
        elif roof in ("gable", "hip") and area >= 52.0 and not is_zig_chunk and (idx % 2 == 0):
            # ~50% of gable/hip houses get a brick chimney straddling the ridge
            add_small_roof_box(sc, cx_, rec["eave_y"] + rec["roof_h"] * 0.32, cz_,
                               0.62, 0.62, rec["roof_h"] * 0.70 + 0.55, "brick_red_de", yaw=0.0)
        # Pitched shed dormers (Schleppgauben) on >= 65% of eligible gable houses (lean 18v each)
        if (roof == "gable" and not is_zig_chunk and not is_garage and not is_hall and not is_tower
                and not is_shop and mode == "full" and area >= 76.0 and len(faces) == 4
                and idx % 3 != 2 and len(sc.mesh.verts) < BCAP + 2200):
            try:
                f_d = faces[main_i]
                span_d = min(faces[0]["L"], faces[1]["L"])
                if f_d["L"] >= 6.8 and span_d >= 6.0:
                    emit_shed_dormer(sc, f_d, f_d["L"] * 0.5, rec["eave_y"], rec["roof_h"], span_d, wall)
            except Exception:
                pass
        # Roof eave fascia strip on selected pitched houses (crisp silhouette, 4v main / 8v both)
        if (roof in ("gable", "hip") and not is_zig_chunk and not is_garage and mode == "full"
                and area >= 68.0 and idx % 2 == 0 and len(faces) >= 4
                and len(sc.mesh.verts) < BCAP + 2200):
            for fasc_i in (main_i,) if idx % 4 != 0 else (main_i, second_i):
                if fasc_i is None:
                    continue
                frf = faces[fasc_i]
                if frf["L"] < 4.0:
                    continue
                ux_f, uz_f, nx_f, nz_f = frf["ux"], frf["uz"], frf["nx"], frf["nz"]
                p0x_f, p0z_f = frf["p0"]
                off = 0.36
                fa_f = (p0x_f + nx_f * off, rec["eave_y"] - 0.13, p0z_f + nz_f * off)
                fb_f = (p0x_f + ux_f * frf["L"] + nx_f * off, rec["eave_y"] - 0.13, p0z_f + uz_f * frf["L"] + nz_f * off)
                fc_f = (p0x_f + ux_f * frf["L"] + nx_f * off, rec["eave_y"] + 0.03, p0z_f + uz_f * frf["L"] + nz_f * off)
                fd_f = (p0x_f + nx_f * off, rec["eave_y"] + 0.03, p0z_f + nz_f * off)
                emit_outward_quad(sc.mesh, sc, fa_f, fb_f, fc_f, fd_f, nx_f, nz_f, "DarkMetalFrameDE", uv_scale=1.5)
        # Entrance canopy + door leaf + stone step on half of residential houses (20v each)
        if (mode in ("full", "slim") and not is_garage and not is_hall and not is_shop
                and not is_tower and area >= 78.0 and idx % 2 == 1
                and len(sc.mesh.verts) < BCAP + 2200):
            try:
                f_c = faces[second_i] if (second_i is not None and faces[second_i]["L"] >= 6.2) else faces[main_i]
                if f_c["L"] >= 5.6:
                    emit_door_canopy(sc, f_c, f_c["L"] * 0.50, rec["plinth_top"], floor_h)
            except Exception:
                pass

    # --- Bespoke shops (Norkin / Getraenke Broll) ---
    if is_shop:
        shop_node = {"NORKIN": (10151.4, -9723.0), "GETRAENKE BROLL": (10358.4, -9977.2)}[label]
        best_fi = main_i
        best_score = -1e9
        for fi, fr in enumerate(faces):
            if fr["L"] < 5.5:
                continue
            mx = 0.5 * (fr["p0"][0] + fr["p1"][0])
            mz = 0.5 * (fr["p0"][1] + fr["p1"][1])
            vx_, vz_ = shop_node[0] - mx, shop_node[1] - mz
            vl = math.hypot(vx_, vz_) or 1.0
            dot = (vx_ * fr["nx"] + vz_ * fr["nz"]) / vl
            score = dot * 10.0 + fr["L"] * 0.25
            if score > best_score:
                best_score = score
                best_fi = fi
        fr = faces[best_fi]
        L = fr["L"]
        if L >= 5.0:
            nx, nz = fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            u0, u1 = L * 0.08, L * 0.92
            ya = rec["plinth_top"] + 0.15
            yb = rec["plinth_top"] + min(2.95, floor_h - 0.30)
            w_a = (p0x + fr["ux"] * u0 + nx * 0.05, ya, p0z + fr["uz"] * u0 + nz * 0.05)
            w_b = (p0x + fr["ux"] * u1 + nx * 0.05, ya, p0z + fr["uz"] * u1 + nz * 0.05)
            w_c = (p0x + fr["ux"] * u1 + nx * 0.05, yb, p0z + fr["uz"] * u1 + nz * 0.05)
            w_d = (p0x + fr["ux"] * u0 + nx * 0.05, yb, p0z + fr["uz"] * u0 + nz * 0.05)
            emit_outward_quad(sc.mesh, sc, w_a, w_b, w_c, w_d, nx, nz, "THA7WindowAtlasDE",
                              uv_rect=(0.02, 0.05, 0.48, 0.95))
            for frac in (0.0, 1.0 / 3.0, 2.0 / 3.0, 1.0):
                uu = u0 + (u1 - u0) * frac
                mw = 0.09 if frac in (0.0, 1.0) else 0.07
                ma = (p0x + fr["ux"] * (uu - mw * 0.5) + nx * 0.09, ya, p0z + fr["uz"] * (uu - mw * 0.5) + nz * 0.09)
                mb = (p0x + fr["ux"] * (uu + mw * 0.5) + nx * 0.09, ya, p0z + fr["uz"] * (uu + mw * 0.5) + nz * 0.09)
                mc = (p0x + fr["ux"] * (uu + mw * 0.5) + nx * 0.09, yb, p0z + fr["uz"] * (uu + mw * 0.5) + nz * 0.09)
                md = (p0x + fr["ux"] * (uu - mw * 0.5) + nx * 0.09, yb, p0z + fr["uz"] * (uu - mw * 0.5) + nz * 0.09)
                emit_outward_quad(sc.mesh, sc, ma, mb, mc, md, nx, nz, "DarkMetalFrameDE")
            try:
                bg = (20, 86, 44) if label.startswith("GET") else (24, 56, 112)
                sign_key = sc.mat_bank.make_shop_sign_tex(label, bg_rgb=bg, fg_rgb=(250, 248, 240))
            except Exception:
                sign_key = None
            fy0, fy1 = yb + 0.06, min(yb + 0.66, rec["eave_y"] - 0.15)
            if sign_key and fy1 > fy0 + 0.2:
                s_a = (p0x + fr["ux"] * u0 + nx * 0.11, fy0, p0z + fr["uz"] * u0 + nz * 0.11)
                s_b = (p0x + fr["ux"] * u1 + nx * 0.11, fy0, p0z + fr["uz"] * u1 + nz * 0.11)
                s_c = (p0x + fr["ux"] * u1 + nx * 0.11, fy1, p0z + fr["uz"] * u1 + nz * 0.11)
                s_d = (p0x + fr["ux"] * u0 + nx * 0.11, fy1, p0z + fr["uz"] * u0 + nz * 0.11)
                emit_outward_quad(sc.mesh, sc, s_a, s_b, s_c, s_d, nx, nz, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
            aw_mat = "RedSteelDE" if label.startswith("GET") else "DarkMetalFrameDE"
            ay0, ay1 = fy1, fy1 + 0.55
            a_a = (p0x + fr["ux"] * u0 + nx * 0.12, ay0, p0z + fr["uz"] * u0 + nz * 0.12)
            a_b = (p0x + fr["ux"] * u1 + nx * 0.12, ay0, p0z + fr["uz"] * u1 + nz * 0.12)
            a_c = (p0x + fr["ux"] * u1 + nx * 0.95, ay1, p0z + fr["uz"] * u1 + nz * 0.95)
            a_d = (p0x + fr["ux"] * u0 + nx * 0.95, ay1, p0z + fr["uz"] * u0 + nz * 0.95)
            emit_outward_quad(sc.mesh, sc, a_a, a_b, a_c, a_d, nx, nz, aw_mat)
            v_a = (p0x + fr["ux"] * u0 + nx * 0.95, ay1 - 0.20, p0z + fr["uz"] * u0 + nz * 0.95)
            v_b = (p0x + fr["ux"] * u1 + nx * 0.95, ay1 - 0.20, p0z + fr["uz"] * u1 + nz * 0.95)
            v_c = (p0x + fr["ux"] * u1 + nx * 0.95, ay1, p0z + fr["uz"] * u1 + nz * 0.95)
            v_d = (p0x + fr["ux"] * u0 + nx * 0.95, ay1, p0z + fr["uz"] * u0 + nz * 0.95)
            emit_outward_quad(sc.mesh, sc, v_a, v_b, v_c, v_d, nx, nz, aw_mat)
            for ua_, ub_, ya_, yb_, dd in ((u0, u1, fy1, fy1 + 0.10, 0.13),
                                           (u0, u0 + 0.10, ya, fy1, 0.11),
                                           (u1 - 0.10, u1, ya, fy1, 0.11)):
                t_a = (p0x + fr["ux"] * ua_ + nx * dd, ya_, p0z + fr["uz"] * ua_ + nz * dd)
                t_b = (p0x + fr["ux"] * ub_ + nx * dd, ya_, p0z + fr["uz"] * ub_ + nz * dd)
                t_c = (p0x + fr["ux"] * ub_ + nx * dd, yb_, p0z + fr["uz"] * ub_ + nz * dd)
                t_d = (p0x + fr["ux"] * ua_ + nx * dd, yb_, p0z + fr["uz"] * ua_ + nz * dd)
                emit_outward_quad(sc.mesh, sc, t_a, t_b, t_c, t_d, nx, nz, "DarkMetalFrameDE")
            if sign_key:
                for fi, fr2 in enumerate(faces):
                    if fi == best_fi or fr2["L"] < 6.0:
                        continue
                    L2 = fr2["L"]
                    s_u0, s_u1 = L2 * 0.25, L2 * 0.75
                    sy0, sy1 = rec["plinth_top"] + floor_h * 0.55, rec["plinth_top"] + floor_h * 0.55 + 0.72
                    sa2 = (fr2["p0"][0] + fr2["ux"] * s_u0 + fr2["nx"] * 0.12, sy0, fr2["p0"][1] + fr2["uz"] * s_u0 + fr2["nz"] * 0.12)
                    sb2 = (fr2["p0"][0] + fr2["ux"] * s_u1 + fr2["nx"] * 0.12, sy0, fr2["p0"][1] + fr2["uz"] * s_u1 + fr2["nz"] * 0.12)
                    sc2 = (fr2["p0"][0] + fr2["ux"] * s_u1 + fr2["nx"] * 0.12, sy1, fr2["p0"][1] + fr2["uz"] * s_u1 + fr2["nz"] * 0.12)
                    sd2 = (fr2["p0"][0] + fr2["ux"] * s_u0 + fr2["nx"] * 0.12, sy1, fr2["p0"][1] + fr2["uz"] * s_u0 + fr2["nz"] * 0.12)
                    emit_outward_quad(sc.mesh, sc, sa2, sb2, sc2, sd2, fr2["nx"], fr2["nz"], sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
                px = p0x + fr["ux"] * (L * 0.5) + nx * 2.4
                pz = p0z + fr["uz"] * (L * 0.5) + nz * 2.4
                if bounds[0] + 1.5 <= px <= bounds[1] - 1.5 and bounds[2] + 1.5 <= pz <= bounds[3] - 1.5 and not sc.is_asphalt(px, pz):
                    gy_p = sample_ground_y(sc.fsb, px, pz)
                    add_small_roof_box(sc, px, gy_p - 0.4, pz, 0.16, 0.16, 5.2, "GalvSteelDE",
                                       yaw=math.atan2(fr["uz"], fr["ux"]))
                    ux_, uz_ = fr["ux"], fr["uz"]
                    hx_, hz_ = nx, nz
                    sw_, sh_ = 2.4, 1.25
                    sy_base = gy_p + 3.55
                    sa_ = (px - ux_ * sw_ * 0.5 + hx_ * 0.06, sy_base, pz - uz_ * sw_ * 0.5 + hz_ * 0.06)
                    sb_ = (px + ux_ * sw_ * 0.5 + hx_ * 0.06, sy_base, pz + uz_ * sw_ * 0.5 + hz_ * 0.06)
                    sc_ = (px + ux_ * sw_ * 0.5 + hx_ * 0.06, sy_base + sh_, pz + uz_ * sw_ * 0.5 + hz_ * 0.06)
                    sd_ = (px - ux_ * sw_ * 0.5 + hx_ * 0.06, sy_base + sh_, pz - uz_ * sw_ * 0.5 + hz_ * 0.06)
                    emit_outward_quad(sc.mesh, sc, sa_, sb_, sc_, sd_, hx_, hz_, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
                    ba_ = (px - ux_ * sw_ * 0.5 - hx_ * 0.06, sy_base, pz - uz_ * sw_ * 0.5 - hz_ * 0.06)
                    bb_ = (px + ux_ * sw_ * 0.5 - hx_ * 0.06, sy_base, pz + uz_ * sw_ * 0.5 - hz_ * 0.06)
                    bc_ = (px + ux_ * sw_ * 0.5 - hx_ * 0.06, sy_base + sh_, pz + uz_ * sw_ * 0.5 - hz_ * 0.06)
                    bd_ = (px - ux_ * sw_ * 0.5 - hx_ * 0.06, sy_base + sh_, pz - uz_ * sw_ * 0.5 - hz_ * 0.06)
                    emit_outward_quad(sc.mesh, sc, ba_, bb_, bc_, bd_, -hx_, -hz_, "SignBackDE")

    return rec


def add_kapelle_friedhof(sc, bld, bounds):
    """Bespoke Friedhof Nordost chapel: stone walls, steep slate hip roof, bell turret + spire + cross,
    tall arched windows, west portal steps and stone plinth."""
    raw = bld_poly_raw(bld)
    if len(raw) < 3:
        return None
    try:
        corners, met = kbk.oriented_rect_from_poly(raw)
    except Exception:
        return None
    cx, cz = float(met["cx"]), float(met["cz"])
    # shrink OBB slightly to match chapel body area (~715 m2 close to 678 m2)
    sc_f = math.sqrt(max(0.30, min(1.0, 715.0 / max(1.0, float(met["area"])))))
    fp_rect = [(cx + (p[0] - cx) * sc_f, cz + (p[1] - cz) * sc_f) for p in corners]
    fp = safe_footprint(sc, fp_rect, bounds, min_area=50.0, pad=0.8, max_pts=4)
    if fp is None:
        return None
    # 10.65 m total: 1 main + 1 gallery/choir level with tall arched windows
    rh = min(3.25, max(2.0, 0.5 * min(
        math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1]),
        math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])) * 0.30))
    floors = 2
    floor_h = max(2.9, (10.65 - 0.70 - rh) / floors)
    rec = add_lean_building(
        sc, fp, floors=floors, floor_h=floor_h, roof="hip", roof_mat="roof_slate_de",
        wall_mat="stone_wall_de", name="kapelle_friedhof_nordost", plinth_h=0.70,
        add_cornice=True, roof_h=rh,
    )
    faces = rec["faces"]
    order = sorted(range(len(faces)), key=lambda k: -faces[k]["L"])
    # tall arched-style church windows: frame casement on all 4 facades
    for rank, fi in enumerate(order):
        fr = faces[fi]
        L = fr["L"]
        nb = max(2, min(5, int(round((L - 2.0) / 4.2))))
        ww = min(1.15, (L - 2.0) / nb * 0.44)
        wh = min(2.05, floor_h - 0.62)
        for fl in range(floors):
            wy0 = rec["plinth_top"] + fl * floor_h + (0.62 if fl == 0 else 0.55)
            if wy0 + wh > rec["eave_y"] - 0.18:
                wy0 = rec["eave_y"] - 0.18 - wh
            for k in range(nb):
                uc = 1.0 + (L - 2.0) * (k + 0.5) / nb
                emit_window(sc, fr, uc, wy0, ww, wh, "WhiteFrameDE", style="frame" if rank < 2 else "casement")
    # portal on longest face center
    fr0 = faces[order[0]]
    L0 = fr0["L"]
    p0x, p0z = fr0["p0"]
    nx, nz = fr0["nx"], fr0["nz"]
    u_c = L0 * 0.5
    dx_, dz_ = fr0["ux"], fr0["uz"]
    # stone portal surround + recessed dark double door
    pw, ph = 1.75, 2.65
    ya = rec["plinth_top"] + 0.05
    for ua_, ub_, ya_, yb_, dd, mat_ in (
        (u_c - pw * 0.5, u_c + pw * 0.5, ya, ya + ph, 0.06, "DarkMetalFrameDE"),
        (u_c - pw * 0.5 - 0.28, u_c - pw * 0.5, ya, ya + ph + 0.28, 0.16, "stone_wall_de"),
        (u_c + pw * 0.5, u_c + pw * 0.5 + 0.28, ya, ya + ph + 0.28, 0.16, "stone_wall_de"),
        (u_c - pw * 0.5 - 0.28, u_c + pw * 0.5 + 0.28, ya + ph, ya + ph + 0.30, 0.18, "stone_wall_de"),
    ):
        a = (p0x + dx_ * ua_ + nx * dd, ya_, p0z + dz_ * ua_ + nz * dd)
        b = (p0x + dx_ * ub_ + nx * dd, ya_, p0z + dz_ * ub_ + nz * dd)
        c = (p0x + dx_ * ub_ + nx * dd, yb_, p0z + dz_ * ub_ + nz * dd)
        d = (p0x + dx_ * ua_ + nx * dd, yb_, p0z + dz_ * ua_ + nz * dd)
        emit_outward_quad(sc.mesh, sc, a, b, c, d, nx, nz, mat_, uv_scale=2.0)

    # Bell turret (Dachreiter) near ridge centre + slate pyramidal spire + gold cross
    roof_base = rec["eave_y"] + rec["roof_h"] * 0.55
    tw = 2.3
    tur_h = 3.1
    add_small_roof_box(sc, cx, rec["eave_y"] + rec["roof_h"] * 0.30, cz, tw * 1.75, tw * 1.75, tur_h + rec["roof_h"] * 0.25,
                       "stone_wall_de", yaw=0.0)
    top_y = rec["eave_y"] + rec["roof_h"] * 0.30 + tur_h + rec["roof_h"] * 0.25
    hw = tw * 0.95
    b0 = (cx - hw, top_y, cz + hw)
    b1 = (cx + hw, top_y, cz + hw)
    b2 = (cx + hw, top_y, cz - hw)
    b3 = (cx - hw, top_y, cz - hw)
    apex = (cx, top_y + 4.4, cz)
    for pa, pb, onx, onz in ((b0, b1, 0.0, 1.0), (b1, b2, 1.0, 0.0), (b2, b3, 0.0, -1.0), (b3, b0, -1.0, 0.0)):
        emit_tri_outward(sc.mesh, sc, pa, pb, apex, onx, onz, "roof_slate_de", uv_scale=1.5)
    # gold cross
    add_small_roof_box(sc, cx, top_y + 4.25, cz, 0.14, 0.14, 1.55, "GalvSteelDE")
    add_small_roof_box(sc, cx, top_y + 5.05, cz, 0.95, 0.14, 0.16, "GalvSteelDE")
    # low stone cemetery entrance pillars flanking chapel path (near longest face portal)
    pillar_xz = []
    for sgn in (-1.0, 1.0):
        wx_p = p0x + dx_ * (u_c + sgn * 3.2) + nx * 2.4
        wz_p = p0z + dz_ * (u_c + sgn * 3.2) + nz * 2.4
        if bounds[0] + 1.0 <= wx_p <= bounds[1] - 1.0 and bounds[2] + 1.0 <= wz_p <= bounds[3] - 1.0 and not (sc.is_asphalt(wx_p, wz_p) or bool(sc.fsb.mats_at(wx_p, wz_p) & ROAD_MATS)):
            gy = sample_ground_y(sc.fsb, wx_p, wz_p)
            # gate pillar + stone cap + small ball finial
            add_small_roof_box(sc, wx_p, gy - 0.5, wz_p, 0.68, 0.68, 2.15, "stone_wall_de")
            add_small_roof_box(sc, wx_p, gy + 1.65, wz_p, 0.84, 0.84, 0.18, "granite_de")
            add_small_roof_box(sc, wx_p, gy + 1.83, wz_p, 0.34, 0.34, 0.34, "stone_wall_de")
            pillar_xz.append((wx_p, wz_p))
    # Low stone cemetery wall running along the open east/south perimeter of the forecourt
    # (2 segments ~12 m each, 0.95 m high with granite coping and buried skirt)
    for w_a, w_b in (
        ((cx + 15.5, cz - 2.0), (cx + 15.5, cz + 12.0)),
        ((cx - 10.0, cz + 14.5), (cx + 15.0, cz + 14.5)),
    ):
        if not (bounds[0] + 1.5 <= w_a[0] <= bounds[1] - 1.5 and bounds[0] + 1.5 <= w_b[0] <= bounds[1] - 1.5
                and bounds[2] + 1.5 <= w_a[1] <= bounds[3] - 1.5 and bounds[2] + 1.5 <= w_b[1] <= bounds[3] - 1.5):
            continue
        # verify whole wall line clear of road mats
        ok_w = True
        for k in range(7):
            t = k / 6.0
            qx, qz = w_a[0] + (w_b[0] - w_a[0]) * t, w_a[1] + (w_b[1] - w_a[1]) * t
            if sc.is_asphalt(qx, qz) or bool(sc.fsb.mats_at(qx, qz) & ROAD_MATS):
                ok_w = False
                break
        if not ok_w:
            continue
        dxw, dzw = w_b[0] - w_a[0], w_b[1] - w_a[1]
        Lw = math.hypot(dxw, dzw)
        uxw, uzw = dxw / Lw, dzw / Lw
        nxw, nzw = -uzw, uxw
        yaw_w = math.atan2(uzw, uxw)
        nseg_w = max(2, int(Lw // 4.0))
        for k in range(nseg_w):
            ta = k / nseg_w; tb = (k + 1) / nseg_w
            sax, saz = w_a[0] + dxw * ta, w_a[1] + dzw * ta
            sbx, sbz = w_a[0] + dxw * tb, w_a[1] + dzw * tb
            gy_a = sample_ground_y(sc.fsb, sax, saz)
            gy_b = sample_ground_y(sc.fsb, sbx, sbz)
            gy_lo = min(gy_a, gy_b) - 0.6
            gy_top = max(gy_a, gy_b) + 0.92
            # wall faces (outward both sides) + granite coping
            emit_outward_quad(sc.mesh, sc, (sax + nxw * 0.22, gy_lo, saz + nzw * 0.22), (sbx + nxw * 0.22, gy_lo, sbz + nzw * 0.22),
                              (sbx + nxw * 0.22, gy_top, sbz + nzw * 0.22), (sax + nxw * 0.22, gy_top, saz + nzw * 0.22),
                              nxw, nzw, "stone_wall_de", uv_scale=2.0)
            emit_outward_quad(sc.mesh, sc, (sax - nxw * 0.22, gy_lo, saz - nzw * 0.22), (sbx - nxw * 0.22, gy_lo, sbz - nzw * 0.22),
                              (sbx - nxw * 0.22, gy_top, sbz - nzw * 0.22), (sax - nxw * 0.22, gy_top, saz - nzw * 0.22),
                              -nxw, -nzw, "stone_wall_de", uv_scale=2.0)
            emit_quad(sc.mesh, sc, (sax - nxw * 0.27, gy_top, saz - nzw * 0.27), (sbx - nxw * 0.27, gy_top, sbz - nzw * 0.27),
                      (sbx + nxw * 0.27, gy_top, sbz + nzw * 0.27), (sax + nxw * 0.27, gy_top, saz + nzw * 0.27),
                      "granite_de", force_up=True)
    # Rows of weathered cemetery headstones + stone crosses in the forecourt south/east of chapel
    head_offsets = [
        (10.5, 5.0), (10.5, 8.2), (10.5, 11.4),
        (5.5, 10.5), (2.0, 10.5), (-1.5, 10.5), (-5.0, 10.5),
        (12.5, 2.2), (-9.0, 6.5), (-9.0, 9.5), (-9.0, 12.5),
    ]
    for hi, (ox, oz) in enumerate(head_offsets):
        hx = cx + ox
        hz = cz + oz
        if not (bounds[0] + 2.0 <= hx <= bounds[1] - 2.0 and bounds[2] + 2.0 <= hz <= bounds[3] - 2.0):
            continue
        if sc.is_asphalt(hx, hz) or bool(sc.fsb.mats_at(hx, hz) & ROAD_MATS):
            continue
        gy_h = sample_ground_y(sc.fsb, hx, hz)
        if hi % 3 == 2:
            # stone cross headstone: vertical shaft + horizontal crossbar
            add_small_roof_box(sc, hx, gy_h - 0.3, hz, 0.20, 0.20, 1.55, "stone_wall_de", yaw=0.1)
            add_small_roof_box(sc, hx, gy_h + 0.82, hz, 0.72, 0.18, 0.18, "stone_wall_de", yaw=0.1)
        else:
            # upright rounded granite/sandstone stele
            mat_h = "granite_de" if hi % 2 == 0 else "stone_wall_de"
            add_small_roof_box(sc, hx, gy_h - 0.3, hz, 0.78, 0.18, 1.15, mat_h, yaw=0.15 * (hi % 3 - 1))
    return rec


# ---------------------------------------------------------------------------
# Collision box sanitizer
# ---------------------------------------------------------------------------

# Camera eye positions per block (for prop yaw defaults in EXTRA_FURN)
CAMERA_LANDMARKS = {
    "nww": [(8443.0, -9926.0)],
    "nwe": [(8955.0, -9926.0)],
    "new": [(9796.01, -10197.65), (9875.79, -10053.66), (9682.75, -10066.69)],
    "nee": [(10259.0, -9926.0)],
    "sww": [(8560.0, -9373.0)],
    "swe": [(8886.48, -9137.24), (8940.17, -9130.51), (9278.73, -9143.31)],
    "sew": [(9561.05, -9546.87)],
    "see": [(10062.0, -9373.0)],
}


def sanitize_collision_boxes(scene):
    kept = []
    for box in list(scene.collision_boxes):
        cx, cz = float(box["cx"]), float(box["cz"])
        L0, W0 = float(box["length"]), float(box["width"])
        yaw = math.radians(float(box.get("yawDeg", 0.0)))
        ca, sa = math.cos(yaw), math.sin(yaw)

        def hits(Lv, Wv):
            for su in (-0.43, 0.0, 0.43):
                for sv in (-0.43, 0.0, 0.43):
                    wx = cx + su * Lv * ca - sv * Wv * sa
                    wz = cz + su * Lv * sa + sv * Wv * ca
                    if scene.is_asphalt(wx, wz):
                        return True
            return False

        if not hits(L0, W0):
            kept.append(box)
            continue
        shrunk = False
        for fac in (0.90, 0.80, 0.70, 0.60, 0.50, 0.40):
            nl, nw = L0 * fac, W0 * fac
            if nl < 1.3 or nw < 0.85:
                break
            if not hits(nl, nw):
                box["length"] = round(nl, 2)
                box["width"] = round(nw, 2)
                hl, hw = 0.5 * nl, 0.5 * nw
                camp, samp = abs(ca), abs(sa)
                rx = hl * camp + hw * samp
                rz = hl * samp + hw * camp
                box["aabb"] = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]
                kept.append(box)
                shrunk = True
                break
        if not shrunk:
            print(f"[KS-080] dropped asphalt-hitting collision box {box.get('id')}")
    scene.collision_boxes[:] = kept


# ---------------------------------------------------------------------------
# Street details: curbs, RM zebra crossings, hedges, lamps, stops, furniture, trees
# ---------------------------------------------------------------------------

def add_rm_crosswalk(scene, p0, p1, width=3.0, stripes=5):
    """Crisp zebra crossing decals using RM_ZebraStripeDE (RM_* decal gate +0.005..+0.040 m)."""
    try:
        scene.mat_bank.register_solid_mat("RM_ZebraStripeDE", (0.86, 0.86, 0.84), roughness=0.72, metallic=0.0, spec=0.18)
    except Exception:
        pass
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.2:
        return False
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    pitch = L / max(1, stripes)
    bar_w = min(0.50, pitch * 0.55)
    nv = max(1, int(round(W / 0.70)))
    dt = W / nv

    def road_surface_y(wx, wz):
        try:
            return float(scene.fsb.surface_y(wx, wz, mode="road"))
        except Exception:
            return float(scene.road_y(wx, wz))

    placed = 0
    for b in range(stripes):
        uc = (b + 0.5) * pitch
        ua, ub = uc - bar_w * 0.5, uc + bar_w * 0.5
        for tv in range(nv):
            va = -W * 0.5 + tv * dt
            vb = va + dt
            wp = [(x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
                  (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
                  (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
                  (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va)]
            mcx = sum(p[0] for p in wp) * 0.25
            mcz = sum(p[1] for p in wp) * 0.25
            if not scene.is_asphalt(mcx, mcz):
                continue
            lp = [scene.to_local(wx, road_surface_y(wx, wz) + 0.022, wz) for wx, wz in wp]
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                lp = [lp[0], lp[3], lp[2], lp[1]]
            idxs = [scene.mesh.add_vert(*p) for p in lp]
            scene.mesh.add_face(idxs, "RM_ZebraStripeDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
            placed += 1
    return placed > 0



def clear_of_asphalt(scene, wx, wz, pad=1.4):
    for ox, oz in ((0.0, 0.0), (pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
                   (pad * 0.7, pad * 0.7), (-pad * 0.7, pad * 0.7),
                   (pad * 0.7, -pad * 0.7), (-pad * 0.7, -pad * 0.7)):
        if scene.is_asphalt(wx + ox, wz + oz):
            return False
    return True


def clear_of_roads(scene, wx, wz, r=1.4, n_ring=12):
    """True if point and ring of radius r are clear of GM_ASPHALT and GM_SETT/GM_ASPHALT_OLD."""
    if scene.is_asphalt(wx, wz) or (scene.fsb.mats_at(wx, wz) & ROAD_MATS):
        return False
    if r <= 0.1:
        return True
    for frac in (0.5, 1.0):
        rr = r * frac
        for i in range(n_ring):
            ang = 2.0 * math.pi * i / n_ring
            px, pz = wx + rr * math.cos(ang), wz + rr * math.sin(ang)
            if scene.is_asphalt(px, pz) or (scene.fsb.mats_at(px, pz) & ROAD_MATS):
                return False
    return True


def find_clear_spot(scene, wx, wz, bounds, pad=1.6, max_r=10.0, placed_props=None, min_prop_sep=2.2, footprints=None, fp_margin=2.0):
    x0, x1, z0, z1 = bounds
    for rad in (0.0, 1.0, 2.0, 3.2, 4.6, 6.2, 8.0, 10.0, 12.0, 15.0):
        if rad > max_r + 0.1:
            break
        steps = 1 if rad == 0.0 else 16
        for k in range(steps):
            ang = 2.0 * math.pi * k / steps
            cx = wx + rad * math.cos(ang)
            cz = wz + rad * math.sin(ang)
            if not (x0 + 1.5 + pad <= cx <= x1 - 1.5 - pad and z0 + 1.5 + pad <= cz <= z1 - 1.5 - pad):
                continue
            if not clear_of_roads(scene, cx, cz, r=min(pad, 2.6)):
                continue
            if footprints is not None and inside_any_footprint(cx, cz, footprints, margin=fp_margin + pad * 0.4):
                continue
            if placed_props is not None and any(math.hypot(cx - px, cz - pz) < min_prop_sep for px, pz in placed_props):
                continue
            return (round(cx, 2), round(cz, 2))
    return None


def inside_any_footprint(x, z, footprints, margin=2.0):
    for fx, fz, fr in footprints:
        if math.hypot(x - fx, z - fz) < fr + margin:
            return True
    return False


def _tree_safe(scene, tx, tz, footprints, placed_trees, min_sep=7.2, fp_margin=2.6):
    if not clear_of_asphalt(scene, tx, tz, pad=2.4):
        return False
    if scene.is_asphalt(tx, tz) or (scene.fsb.mats_at(tx, tz) & ROAD_MATS):
        return False
    if inside_any_footprint(tx, tz, footprints, margin=fp_margin):
        return False
    if any(math.hypot(tx - px, tz - pz) < min_sep for px, pz in placed_trees):
        return False
    return True


def add_tree_safe(scene, tx, tz, footprints, placed_trees, species="linden", scale=0.95, yaw_deg=None, min_sep=7.2):
    if not _tree_safe(scene, tx, tz, footprints, placed_trees, min_sep=min_sep):
        return False
    try:
        scene.add_tree((round(tx, 2), round(tz, 2)), species=species, scale=round(scale, 2),
                       yaw_deg=round(yaw_deg if yaw_deg is not None else (tx * 13.7 + tz * 7.1) % 360.0, 1))
        placed_trees.append((round(tx, 2), round(tz, 2)))
        return True
    except Exception:
        return False


def scatter_trees(scene, footprints, count, bounds, placed_trees, seed=101,
                  species=("linden", "oak", "linden", "birch"), min_sep=7.2, max_tries=None):
    x0, x1, z0, z1 = bounds
    rng = random.Random(seed)
    added = 0
    tries = 0
    limit = max_tries or (count * 80)
    while added < count and tries < limit:
        tries += 1
        tx = rng.uniform(x0 + 4.0, x1 - 4.0)
        tz = rng.uniform(z0 + 4.0, z1 - 4.0)
        if not _tree_safe(scene, tx, tz, footprints, placed_trees, min_sep=min_sep, fp_margin=2.8):
            continue
        sp = species[added % len(species)]
        scv = round(rng.uniform(0.82, 1.10), 2)
        yaw = round(rng.uniform(0.0, 360.0), 1)
        try:
            scene.add_tree((round(tx, 2), round(tz, 2)), species=sp, scale=scv, yaw_deg=yaw)
            placed_trees.append((round(tx, 2), round(tz, 2)))
            added += 1
        except Exception:
            pass
    return added


def scan_road_offsets(scene, sc_edges, bounds, offset_dists=(3.6, 4.4, -3.6, -4.4), seg_len=13.0, max_slope=0.030):
    """Scan FSB road edges for gentle clear road-side polylines usable for curbs/lamps."""
    x0, x1, z0, z1 = bounds
    segments = []
    for r in sc_edges:
        pts = r.get("pts") or []
        if len(pts) < 2:
            continue
        for i in range(len(pts) - 1):
            ax, _, az = pts[i]
            bx, _, bz = pts[i + 1]
            if not (x0 - 20 <= ax <= x1 + 20 and z0 - 20 <= az <= z1 + 20):
                continue
            dx, dz = bx - ax, bz - az
            L = math.hypot(dx, dz)
            if L < 9.0:
                continue
            ux, uz = dx / L, dz / L
            for off in offset_dists:
                nx, nz = -uz * off, ux * off
                nseg = max(1, int(L // seg_len))
                for k in range(nseg):
                    s0 = k * seg_len
                    s1 = min(L, s0 + seg_len)
                    if s1 - s0 < 8.0:
                        continue
                    p_a = (ax + ux * s0 + nx, az + uz * s0 + nz)
                    p_b = (ax + ux * s1 + nx, az + uz * s1 + nz)
                    mx, mz = 0.5 * (p_a[0] + p_b[0]), 0.5 * (p_a[1] + p_b[1])
                    if not (x0 + 4.0 <= mx <= x1 - 4.0 and z0 + 4.0 <= mz <= z1 - 4.0):
                        continue
                    if not (x0 + 2.0 <= p_a[0] <= x1 - 2.0 and z0 + 2.0 <= p_a[1] <= z1 - 2.0):
                        continue
                    if not (x0 + 2.0 <= p_b[0] <= x1 - 2.0 and z0 + 2.0 <= p_b[1] <= z1 - 2.0):
                        continue
                    ok = True
                    nsteps = max(2, int(math.ceil((s1 - s0) / 1.5)))
                    ys = []
                    for q in range(nsteps + 1):
                        t = q / float(nsteps)
                        px = p_a[0] + (p_b[0] - p_a[0]) * t
                        pz = p_a[1] + (p_b[1] - p_a[1]) * t
                        for lat in (-0.8, 0.0, 0.8):
                            if scene.is_asphalt(px + (-uz) * lat, pz + ux * lat):
                                ok = False
                                break
                        if not ok:
                            break
                        ys.append(sample_ground_y(scene.fsb, px, pz))
                    if not ok:
                        continue
                    dy_max = 0.0
                    for q in range(len(ys) - 1):
                        dy = abs(ys[q + 1] - ys[q]) / max(0.5, (s1 - s0) / nsteps)
                        if dy > dy_max:
                            dy_max = dy
                    if dy_max <= max_slope:
                        segments.append({
                            "a": (round(p_a[0], 2), round(p_a[1], 2)),
                            "b": (round(p_b[0], 2), round(p_b[1], 2)),
                            "slope": dy_max,
                            "road_cls": r.get("road_class", ""),
                        })
    return segments


# Pre-validated Cycle 2 bus stop clusters per block:
# (kind, x, z, yaw_deg) where kind in ("pylon", "shelter", "sign", "bench")
STOP_CLUSTERS = {
    # (kind, wx, wz, yaw_deg, with_timetable[, bays]) -- yaws pre-computed to face camera/road.
    "nww": [],
    "nwe": [
        # Hasenhecke north hillside stop (validated flat verge, 8640,-10030)
        ("pylon", 8640.0, -10030.0, 110.0, True),
    ],
    "new": [
        # --- Hasenhecke West (cam09): foreground NVV stop + bench ---
        ("pylon", 9792.35, -10192.89, 322.4, True),
        ("sign", 9792.96, -10193.69, 52.4, True),
        ("shelter", 9790.53, -10187.98, 236.0, True, 2),
        ("bench", 9794.12, -10190.27, 345.6, True),
        # --- Hasenhecke Mitte (cam06): crisp 1-bay kerbside glass shelter right beside stop curb ---
        ("pylon", 9870.03, -10049.66, 304.8, True),
        ("sign", 9868.74, -10050.29, 25.5, True),
        ("shelter", 9871.59, -10048.35, 137.8, True, 1),
        # --- Vor der Hasenhecke (cam05): foreground NVV stop + second left-verge pylon pair ---
        ("pylon", 9668.78, -10052.15, 316.1, True),
        ("sign", 9669.48, -10054.11, 43.5, True),
        ("shelter", 9669.66, -10057.71, 80.1, True, 2),
        ("pylon", 9682.35, -10058.91, 351.2, True),
    ],
    "nee": [
        # --- Hasenhecke Siedlung stop (new pylon on flat grass, 10122,-9822) ---
        ("pylon", 10122.0, -9822.0, 30.0, True),
    ],
    "sww": [],
    "swe": [
        # --- Schlehenweg / Ginsterweg corridor (cam10) ---
        ("pylon", 8888.45, -9143.65, 162.9, True),
        ("sign", 8886.31, -9144.31, 271.4, True),
        ("shelter", 8897.27, -9141.46, 343.0, True, 2),
        ("bench", 8887.33, -9146.10, 174.5, True),
        # --- Ginsterweg cam07 new in-frame pylon (replaces off-frame 8938 pylon) ---
        ("pylon", 8941.08, -9136.27, 158.5, True),
        # --- Hoheweg stop ---
        ("pylon", 9023.2, -9198.3, 52.0, True),
        ("shelter", 9010.3, -9192.9, 138.0, True, 2),
        # --- Grenzweg / Hoheweg junction cam03 foreground pylon ---
        ("pylon", 9279.29, -9146.26, 169.3, True),
    ],
    "sew": [
        # --- Dessenborn E pole ---
        ("pylon", 9381.7, -9328.1, 28.0, True),
        ("shelter", 9382.5, -9318.5, 240.0, True, 2),
        ("sign", 9384.2, -9323.0, 28.0, True),
        # --- Grenzweg avenue: trail bench + cam02 stop pylon ---
        ("bench", 9550.25, -9568.64, 206.4, True),
        ("pylon", 9556.72, -9550.41, 230.7, True),
    ],
    "see": [],
}

# Pre-validated continuous paver sidewalks (Granite paver only -> zero extra texture cost, 0 mat-0 vertices)
SIDEWALK_LINES = {
    "nww": [
        [(8436.7, -10056.6), (8442.9, -10054.9), (8449.2, -10053.2)],
        [(8465.2, -10062.3), (8471.4, -10060.6), (8477.7, -10058.9)],
    ],
    "nwe": [
        [(8567.6, -10028.6), (8576.6, -10029.4), (8585.6, -10030.1), (8594.6, -10030.9), (8603.6, -10031.2)],
        [(8559.5, -10064.6), (8557.6, -10070.8), (8555.6, -10077.0)],
    ],
    "new": [
        [(10072.4, -9841.2), (10066.5, -9847.5), (10060.5, -9853.7)],
        [(9772.8, -9911.2), (9766.7, -9916.3), (9760.5, -9921.4), (9754.4, -9926.5)],
        {"pts": [(9868.5, -10051.9), (9862.2, -10057.6), (9855.9, -10063.3)], "side": -1, "width": 1.25, "curb_h": 0.09},
        [(9723.0, -10132.8), (9726.6, -10127.4), (9730.2, -10122.0)],
    ],
    "nee": [
        [(10200.3, -9705.8), (10204.5, -9700.8), (10208.8, -9695.9)],
        [(10219.3, -9683.7), (10224.1, -9679.3), (10228.9, -9674.9)],
        [(10353.1, -9957.7), (10359.0, -9954.8), (10364.8, -9952.0)],
    ],
    "sww": [
        [(8457.2, -9413.3), (8452.7, -9418.0), (8448.3, -9422.8)],
        [(8648.3, -9238.9), (8635.9, -9242.5)],
        [(8673.3, -9231.7), (8660.8, -9235.3)],
        [(8594.4, -9155.7), (8602.2, -9154.0), (8610.0, -9152.3), (8617.8, -9150.6)],
        [(8747.8, -9146.6), (8755.8, -9147.6), (8763.7, -9148.7), (8769.0, -9149.4)],
    ],
    "swe": [
        [(9140.9, -9237.6), (9127.9, -9237.6)],
        [(9150.1, -9625.1), (9162.9, -9627.3)],
        [(9175.6, -9630.2), (9188.4, -9632.3)],
    ],
    "sew": [
        [(9451.9, -9548.2), (9463.7, -9542.6)],
        [(9416.6, -9564.8), (9428.4, -9559.2)],
    ],
    "see": [
        [(10261.8, -9626.3), (10268.5, -9621.2), (10275.1, -9616.2), (10281.8, -9611.1),
         (10288.5, -9606.0), (10295.2, -9600.9), (10301.9, -9595.9)],
        [(10311.1, -9605.3), (10321.5, -9597.5)],
        [(10360.5, -9562.8), (10370.8, -9555.0)],
    ],
}

# Pre-validated trimmed privet hedges (3.5-5.5 m stubs along clear verges; alphaMode=MASK foliage cards)
HEDGE_LINES = {
    "nww": [
        [(8401.63, -9915.63), (8398.37, -9912.37)],
        [(8424.0, -9934.3), (8424.0, -9929.7)],
        [(8430.0, -9910.3), (8430.0, -9905.7)],
        [(8499.4, -10031.7), (8500.0, -10026.7)],
    ],
    "nwe": [
        [(8546.0, -10174.0), (8549.5, -10174.0)],
        [(8582.0, -10066.0), (8585.5, -10066.0)],
        [(8627.0, -10165.0), (8629.6, -10167.35)],
        [(8636.0, -9697.0), (8636.0, -9693.5)],
        [(8645.0, -10039.0), (8648.5, -10039.0)],
    ],
    "new": [
        # Hasenhecke West (cam09) — privet foreground stubs flanking corridor left & right
        [(9796.32, -10189.85), (9794.18, -10187.07)],
        [(9796.7, -10192.4), (9795.7, -10189.6)],
        [(9783.27, -10194.2), (9781.14, -10191.43)],
        # Hasenhecke Mitte (cam06) — foreground garden hedges L/C/R
        [(9861.26, -10054.15), (9856.97, -10053.90)],
        [(9870.28, -10045.36), (9869.73, -10041.9)],
        [(9865.49, -10050.5), (9864.94, -10047.04)],
        # Vor der Hasenhecke (cam05) — foreground privet stubs flanking the sidewalk stub & stop
        [(9683.23, -10056.39), (9681.36, -10054.79)],
        [(9670.97, -10064.2), (9671.31, -10060.72)],
    ],
    "nee": [
        [(10127.0, -9868.0), (10129.6, -9865.65)],
        [(10145.0, -9940.0), (10145.0, -9936.5)],
        [(10145.0, -9706.0), (10148.5, -9706.0)],
        [(10154.0, -9778.0), (10154.0, -9774.5)],
    ],
    "sww": [
        [(8394.0, -9297.0), (8396.6, -9294.65)],
        [(8412.0, -9243.0), (8412.0, -9239.5)],
    ],
    "swe": [
        # Ginsterweg / Schlehenweg (cam10) — left foreground + right verge
        [(8888.12, -9145.34), (8891.61, -9147.55)],
        [(8892.65, -9145.17), (8895.07, -9147.7)],
        # cam07 Ginsterweg verge
        [(8943.9, -9136.2), (8948.1, -9136.2)],
        [(8945.23, -9133.44), (8947.92, -9131.2)],
        # Hoheweg / Grenzweg junction (cam03)
        [(9276.56, -9153.30), (9277.54, -9158.40)],
    ],
    "sew": [
        # Grenzweg cam02 immediate foreground stubs + avenue garden hedges
        [(9556.05, -9545.07), (9557.75, -9548.13)],
        [(9553.47, -9547.64), (9555.17, -9550.7)],
        [(9541.70, -9567.66), (9538.01, -9571.31)],
        [(9537.13, -9573.85), (9533.48, -9577.58)],
        [(9413.0, -9288.0), (9416.5, -9288.0)],
    ],
    "see": [
        [(9733.0, -9550.0), (9737.0, -9550.0)],
        [(9733.0, -9526.0), (9737.0, -9526.0)],
        [(9733.0, -9574.0), (9737.0, -9574.0)],
    ],
}

# Pre-validated RM zebra crossings (center x, z, road tangent ux, uz, half_span) per block
ZEBRA_CROSSINGS = {
    "nww": [],
    "nwe": [(8735.5, -10034.2, -0.8498, -0.5271, 4.6)],
    "new": [],
    "nee": [(10236.1, -9906.8, 0.7470, 0.6649, 5.2), (10183.2, -9854.1, 0.6220, 0.7820, 5.2)],
    "sww": [],
    "swe": [(9293.5, -9142.7, 0.6000, -0.8000, 5.5), (9278.0, -9133.6, 0.4000, -0.9165, 5.5)],
    "sew": [(9529.3, -9257.2, 0.7000, 0.7140, 5.0)],
    "see": [(9774.7, -9283.0, 0.7100, 0.7040, 5.0)],
}


# Pre-validated curbside parked cars (x, z, yaw_deg, style, paint_mat); clear of GM_ASPHALT/GM_PATH & footprints.
# 33 cars across 8 blocks (recovered SW 9322.41,-9138.15 + dense bay coverage).
CAR_SPOTS = {
    "nww": [
        (8498.75, -10100.36, 9.6, "sedan", "CarSilverLiteDE"),
        (8507.67, -10104.51, 52.5, "wagon", "CarBlueLiteDE"),
        (8434.47, -9885.65, -76.2, "sedan", "CarRedLiteDE"),
    ],
    "nwe": [
        (8559.41, -10066.78, 60.0, "sedan", "CarRedLiteDE"),
        (8548.03, -10069.14, 45.0, "wagon", "CarBlueLiteDE"),
        (8562.65, -10028.91, -10.6, "wagon", "CarWhiteLiteDE"),
        (8595.64, -10030.45, 4.8, "sedan", "CarGraphiteLiteDE"),
        (8851.74, -9732.96, -31.2, "sedan", "CarSilverLiteDE"),
    ],
    "new": [
        (9780.89, -10184.05, 124.1, "wagon", "CarSilverLiteDE"),
        (9914.19, -10112.37, 44.3, "sedan", "CarGraphiteLiteDE"),
        (9904.23, -10023.14, -139.3, "wagon", "CarWhiteLiteDE"),
        (9812.45, -10107.33, -133.3, "sedan", "CarBlueLiteDE"),
        (10016.23, -9899.16, 39.0, "sedan", "CarRedLiteDE"),
    ],
    "nee": [
        (10139.61, -9867.99, 39.5, "sedan", "CarSilverLiteDE"),
        (10144.31, -9862.27, 39.5, "wagon", "CarGraphiteLiteDE"),
        (10379.3, -9931.63, -26.2, "sedan", "CarBlueLiteDE"),
        (10321.07, -9960.34, -26.2, "wagon", "CarRedLiteDE"),
    ],
    "sww": [
        (8672.37, -9237.35, 163.9, "wagon", "CarSilverLiteDE"),
        (8684.1, -9233.96, 163.9, "sedan", "CarBlueLiteDE"),
        (8656.71, -9241.88, 163.9, "sedan", "CarRedLiteDE"),
        (8641.06, -9246.4, 163.9, "wagon", "CarWhiteLiteDE"),
    ],
    "swe": [
        (8895.77, -9144.82, 15.0, "wagon", "CarSilverLiteDE"),
        (9322.41, -9138.15, -63.6, "sedan", "CarRedLiteDE"),
        (9075.68, -9592.4, -95.0, "sedan", "CarGraphiteLiteDE"),
        (9056.23, -9447.81, -95.0, "wagon", "CarWhiteLiteDE"),
    ],
    "sew": [
        (9511.92, -9575.20, 118.5, "sedan", "CarGraphiteLiteDE"),
        (9492.54, -9540.24, -25.2, "wagon", "CarRedLiteDE"),
        (9466.48, -9541.27, -25.2, "sedan", "CarSilverLiteDE"),
    ],
    "see": [
        (10375.94, -9540.96, -37.0, "wagon", "CarSilverLiteDE"),
        (10271.94, -9619.45, -37.0, "sedan", "CarBlueLiteDE"),
        (10356.2, -9555.36, -37.0, "sedan", "CarRedLiteDE"),
        (10284.7, -9609.32, -37.0, "wagon", "CarWhiteLiteDE"),
    ],
}

# Extra residential street furniture per block: (kind, x, z, yaw)
# kinds: recycle (3-igloo glass bank), bench, postbox, planter (hex concrete bowl + shrub)
EXTRA_FURN = {
    "nww": [("recycle", 8444.0, -10068.0, 20.0), ("bench", 8434.0, -10054.0, 95.0),
            ("postbox", 8432.0, -10056.0, 20.0), ("planter", 8432.0, -10070.0, 0.0)],
    "nwe": [("bench", 8612.0, -10030.0, 90.0), ("planter", 8612.0, -10032.0, 0.0),
            ("postbox", 8616.0, -10034.0, 60.0)],
    "new": [
        ("bench", 9868.0, -10047.38, 308.9),
        ("planter", 9868.16, -10048.79, 0.0),
        ("planter", 9795.34, -10191.86, 0.0),
        # Vor der Hasenhecke (cam05) foreground bench + planter beside the new pylon pair
        ("bench", 9683.84, -10059.42, 8.5),
        ("planter", 9684.92, -10059.87, 0.0),
    ],
    "nee": [("recycle", 10128.0, -10156.0, 0.0)],
    "sww": [("recycle", 8358.0, -9576.0, 45.0), ("bench", 8360.0, -9572.0, 45.0)],
    "swe": [("planter", 8891.65, -9142.67, 0.0), ("postbox", 8893.0, -9128.5, 45.0)],
    "sew": [("bench", 9557.21, -9551.29, 221.0), ("postbox", 9544.5, -9546.5, 206.0),
            ("planter", 9556.29, -9550.65, 0.0)],
    "see": [("recycle", 9738.0, -9456.0, 0.0), ("bench", 9734.0, -9472.0, 200.0),
            ("postbox", 9728.0, -9482.0, 20.0), ("planter", 9728.0, -9466.0, 0.0)],
}

# Explicit foreground streetlamp rows (validated non-asphalt open verges, >= 11 m apart)
EXTRA_LAMPS = {
    "new": [
        [(9872.5, -10040.5), (9862.5, -10049.5)],
        [(9788.0, -10197.0), (9780.5, -10188.0)],
    ],
    "sew": [
        [(9537.0, -9558.0), (9548.0, -9548.0)],
    ],
    "swe": [
        [(8885.0, -9152.0), (8895.0, -9145.0)],
    ],
}

# Levelled bench pads (stone plinth slabs on sloped lawns): key -> (wx, wz, yaw_deg, length, depth)
BENCH_PADS = {
    "swe": [(8941.07, -9134.32, 166.6, 3.4, 1.55)],
}

# Flush granite footpaths (no curb ribbon -> zero curb_wavy, grounded slab): key -> (pts, width)
FOOTPATHS = {
    "new": [
        ([(9681.25, -10062.11), (9680.48, -10058.95), (9679.74, -10055.77),
          (9679.0, -10052.59), (9678.24, -10049.42), (9677.47, -10046.25)], 1.20),
    ],
}

# Levelled granite terraces flush with the sidewalk plateau under kerbside shelters:
# key -> (wx, wz, yaw_deg, length, depth)
SHELTER_TERRACES = {
    "new": [(9871.59, -10048.35, 137.8, 3.55, 2.1)],
}

# Courtyard / yard wheelie-bin clusters: key -> (wx, wz, yaw_deg)
BIN_SPOTS = {
    "sww": [(8694.0, -9252.0, 20.0)],
    "swe": [(8961.0, -9141.0, 38.0)],
    "nee": [(10136.0, -9838.0, 30.0)],
    "new": [(9875.0, -10110.0, 40.0)],
    "sew": [(9588.0, -9292.0, 20.0)],
    "see": [(9756.0, -9442.0, 32.0)],
}

STVO_UV = {
    "Z205": (0.00, 0.50, 0.25, 1.00),
    "Z215": (0.25, 0.50, 0.50, 1.00),
    "Z274-30": (0.50, 0.50, 0.75, 1.00),
    "Z283": (0.75, 0.50, 1.00, 1.00),
    "Z350": (0.00, 0.00, 0.25, 0.50),
    "H": (0.25, 0.00, 0.50, 0.50),
    "Z101": (0.50, 0.00, 0.75, 0.50),
    "Z286": (0.75, 0.00, 1.00, 0.50),
}


def add_clean_stvo_sign(sc, wx, wz, yaw_deg=0.0, code="H", height=2.35, base_y=None):
    """Grounded StVO traffic sign with buried post skirt and clean front/back atlas plate."""
    gy = min(sample_ground_y(sc.fsb, wx + ox, wz + oz) for ox, oz in ((0.0, 0.0), (0.4, 0.0), (-0.4, 0.0), (0.0, 0.4), (0.0, -0.4)))
    if base_y is not None:
        gy = max(gy, float(base_y) - 0.01)
    y_bot = gy - 0.45
    y_top = gy + height + 0.06
    lx, ly, lz = sc.to_local(wx, y_bot, wz)
    z0 = lz
    z1 = (y_top - sc.anchor_y)
    sc.mesh.add_cylinder_world(lx, ly, z0, z1, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    rad = math.radians(float(yaw_deg))
    fx, fz = math.cos(rad), -math.sin(rad)
    rx, rz = math.sin(rad), math.cos(rad)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    else:
        pw, ph = 0.66, 0.66
    cy_m = gy + height - 0.36
    y0, y1 = cy_m - ph * 0.5, cy_m + ph * 0.5
    d_f = 0.028
    cx_f, cz_f = wx + fx * d_f, wz + fz * d_f
    a = (cx_f - rx * pw * 0.5, y0, cz_f - rz * pw * 0.5)
    b = (cx_f + rx * pw * 0.5, y0, cz_f + rz * pw * 0.5)
    c = (cx_f + rx * pw * 0.5, y1, cz_f + rz * pw * 0.5)
    d = (cx_f - rx * pw * 0.5, y1, cz_f - rz * pw * 0.5)
    uv = STVO_UV.get(code, STVO_UV["H"])
    emit_outward_quad(sc.mesh, sc, a, b, c, d, fx, fz, "StvoSignsAtlasDE", uv_rect=uv)
    # dark metal backing plate slightly behind
    cx_b, cz_b = wx - fx * 0.008, wz - fz * 0.008
    ba = (cx_b - rx * pw * 0.5, y0, cz_b - rz * pw * 0.5)
    bb = (cx_b + rx * pw * 0.5, y0, cz_b + rz * pw * 0.5)
    bc = (cx_b + rx * pw * 0.5, y1, cz_b + rz * pw * 0.5)
    bd = (cx_b - rx * pw * 0.5, y1, cz_b - rz * pw * 0.5)
    emit_outward_quad(sc.mesh, sc, ba, bb, bc, bd, -fx, -fz, "SignBackDE")
    sc.prop_anchors.append({
        "kind": f"stvo_{code}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gy, 3),
        "anchor_y": round(y_bot, 3),
        "bottom_y": round(y_bot, 3),
        "embed_m": 0.45,
    })
    return True


def emit_levelled_bench_pad(sc, wx, wz, yaw_deg, length=4.2, depth=2.2):
    """Crisp levelled stone plinth slab + 2-step terrace for park benches on sloping lawns.
    Top deck sits +0.03 m above max ground under pad; buried skirt to min ground - 0.9 m."""
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    corners = []
    ys = []
    for lx in (-0.5 * length, 0.0, 0.5 * length):
        for ly in (-0.5 * depth, 0.0, 0.5 * depth):
            qx = wx + lx * ca - ly * sa
            qz = wz - (lx * sa + ly * ca)
            corners.append((qx, qz))
            ys.append(sample_ground_y(sc.fsb, qx, qz))
    g_lo = min(ys)
    g_hi = max(ys)
    top_y = g_hi + 0.035
    bot_y = g_lo - 0.85
    hx, hy = 0.5 * length, 0.5 * depth

    def cpt(lx, ly, y):
        return (wx + lx * ca - ly * sa, y, wz - (lx * sa + ly * ca))

    cs = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    # 4 side walls (granite_de) outward
    for i in range(4):
        ax_, az_ = cs[i]
        bx_, bz_ = cs[(i + 1) % 4]
        mx, mz = 0.5 * (ax_ + bx_), 0.5 * (az_ + bz_)
        # outward normal in local space: rotate edge (dx,dy) -> (dy, -dx) (CCW corners)
        edx, edy = bx_ - ax_, bz_ - az_
        lnx, lny = edy, -edx
        # world outward = local-to-world dir of (lnx, lny)
        wnx = lnx * ca - lny * sa
        wnz = -(lnx * sa + lny * ca)
        wl = math.hypot(wnx, wnz) or 1.0
        emit_outward_quad(sc.mesh, sc, cpt(ax_, az_, bot_y), cpt(bx_, bz_, bot_y),
                          cpt(bx_, bz_, top_y), cpt(ax_, az_, top_y), wnx / wl, wnz / wl, "BordsteinGranitDE", uv_scale=0.6)
    emit_quad(sc.mesh, sc, cpt(-hx, -hy, top_y), cpt(hx, -hy, top_y),
              cpt(hx, hy, top_y), cpt(-hx, hy, top_y), "BordsteinGranitDE", uv_scale=0.6, force_up=True)
    # 2 stone step strips on the camera-facing side (+Y local = front)
    step_y0 = hy + 0.02
    for k, (sd, sy_off) in enumerate(((0.42, 0.16), (0.84, 0.07))):
        sy_ = max(g_lo, top_y - 0.17 * (k + 1))
        # only emit if honestly above local ground
        if sy_ < g_lo + 0.04:
            continue
        a0 = cpt(-hx + 0.2, step_y0 + sd * 0.33 * k, sy_)
        b0 = cpt(hx - 0.2, step_y0 + sd * 0.33 * k, sy_)
        c0 = cpt(hx - 0.2, step_y0 + sd * (0.33 * k + 0.33), sy_)
        d0 = cpt(-hx + 0.2, step_y0 + sd * (0.33 * k + 0.33), sy_)
        emit_quad(sc.mesh, sc, a0, b0, c0, d0, "BordsteinGranitDE", uv_scale=0.6, force_up=True)
    return top_y


def emit_granite_footpath(sc, pts, width=1.2, mat="concrete_conc"):
    """Smooth flush granite footpath slab (no BordsteinGranitDE curb ribbon -> 0 curb_wavy).
    Top sits +0.045 m above local ground, sides buried 0.30 m -> grounded, zero levitation."""
    if len(pts) < 2:
        return
    hw = 0.5 * float(width)
    # resample stations ~1.9 m so the slab follows the curve smoothly
    st = []
    for i in range(len(pts) - 1):
        ax, az = float(pts[i][0]), float(pts[i][1])
        bx, bz = float(pts[i + 1][0]), float(pts[i + 1][1])
        L = math.hypot(bx - ax, bz - az)
        if L < 0.2:
            continue
        nseg = max(1, int(math.ceil(L / 1.9)))
        for k in range(nseg):
            t = k / float(nseg)
            st.append((ax + (bx - ax) * t, az + (bz - az) * t))
    st.append((float(pts[-1][0]), float(pts[-1][1])))
    stations = []
    for i, (wx, wz) in enumerate(st):
        if i == 0:
            dx, dz = st[1][0] - wx, st[1][1] - wz
        elif i == len(st) - 1:
            dx, dz = wx - st[i - 1][0], wz - st[i - 1][1]
        else:
            dx, dz = st[i + 1][0] - st[i - 1][0], st[i + 1][1] - st[i - 1][1]
        dl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / dl, dz / dl
        nx, nz = -uz, ux
        gs = []
        for o in (-hw, -0.5 * hw, 0.0, 0.5 * hw, hw):
            gs.append(sample_ground_y(sc.fsb, wx + nx * o, wz + nz * o))
        g_hi = max(gs)
        g_lo = min(gs)
        y_top = g_hi + 0.045
        y_bot = g_lo - 0.30
        stations.append({
            "l_t": (wx - nx * hw, y_top, wz - nz * hw), "r_t": (wx + nx * hw, y_top, wz + nz * hw),
            "l_b": (wx - nx * hw, y_bot, wz - nz * hw), "r_b": (wx + nx * hw, y_bot, wz + nz * hw),
            "ux": ux, "uz": uz, "nx": nx, "nz": nz,
        })
    for i in range(len(stations) - 1):
        s0 = stations[i]
        s1 = stations[i + 1]
        emit_quad(sc.mesh, sc, s0["l_t"], s0["r_t"], s1["r_t"], s1["l_t"], mat, uv_scale=1.0, force_up=True)
        nxa, nza = s0["nx"], s0["nz"]
        emit_outward_quad(sc.mesh, sc, s0["l_b"], s1["l_b"], s1["l_t"], s0["l_t"], -nxa, -nza, mat, uv_scale=1.5)
        emit_outward_quad(sc.mesh, sc, s0["r_b"], s1["r_b"], s1["r_t"], s0["r_t"], nxa, nza, mat, uv_scale=1.5)
    e0 = stations[0]
    e1 = stations[-1]
    emit_outward_quad(sc.mesh, sc, e0["l_b"], e0["r_b"], e0["r_t"], e0["l_t"], -e0["ux"], -e0["uz"], mat, uv_scale=1.5)
    emit_outward_quad(sc.mesh, sc, e1["l_b"], e1["r_b"], e1["r_t"], e1["l_t"], e1["ux"], e1["uz"], mat, uv_scale=1.5)


def emit_hedge_core(sc, a, b, height=1.2, width=0.82, mat="HedgePrivetDE"):
    """Cycle 5: opaque trimmed-privet core prism with chamfered/softened top edges.
    Three rings per station (buried base -> full-width shoulder -> inset top cap) make
    hedges read as rounded clipped privet with organic leaf cards wrapping them."""
    ax, az = float(a[0]), float(a[1])
    bx, bz = float(b[0]), float(b[1])
    seg_len = math.hypot(bx - ax, bz - az)
    if seg_len < 0.6:
        return
    n_st = max(2, int(math.ceil(seg_len / 1.4)))
    ux, uz = (bx - ax) / seg_len, (bz - az) / seg_len
    nx, nz = -uz, ux
    hw = 0.5 * width * 0.44
    ht = hw * 0.58
    stations = []
    for i in range(n_st + 1):
        t = i / float(n_st)
        wx = ax + (bx - ax) * t
        wz = az + (bz - az) * t
        gy = min(sample_ground_y(sc.fsb, wx + ox, wz + oz) for ox, oz in ((0.0, 0.0), (0.3, 0.0), (-0.3, 0.0), (0.0, 0.3), (0.0, -0.3)))
        y_bot = gy - 0.14
        y_sh = gy + height * 0.64
        y_top = gy + height * 0.84
        stations.append((
            (wx - nx * hw, y_bot, wz - nz * hw), (wx + nx * hw, y_bot, wz + nz * hw),
            (wx - nx * hw, y_sh, wz - nz * hw), (wx + nx * hw, y_sh, wz + nz * hw),
            (wx - nx * ht, y_top, wz - nz * ht), (wx + nx * ht, y_top, wz + nz * ht),
        ))
    for i in range(n_st):
        s0 = stations[i]
        s1 = stations[i + 1]
        # lower vertical sides + chamfered top bevel
        emit_outward_quad(sc.mesh, sc, s0[0], s1[0], s1[2], s0[2], -nx, -nz, mat, uv_scale=1.5)
        emit_outward_quad(sc.mesh, sc, s0[2], s1[2], s1[4], s0[4], -nx, -nz, mat, uv_scale=1.5)
        emit_outward_quad(sc.mesh, sc, s0[1], s1[1], s1[3], s0[3], nx, nz, mat, uv_scale=1.5)
        emit_outward_quad(sc.mesh, sc, s0[3], s1[3], s1[5], s0[5], nx, nz, mat, uv_scale=1.5)
        emit_quad(sc.mesh, sc, s0[4], s1[4], s1[5], s0[5], mat, uv_scale=1.5, force_up=True)
    e0 = stations[0]
    e1 = stations[-1]
    emit_outward_quad(sc.mesh, sc, e0[0], e0[1], e0[3], e0[2], -ux, -uz, mat, uv_scale=1.5)
    emit_outward_quad(sc.mesh, sc, e0[2], e0[3], e0[5], e0[4], -ux, -uz, mat, uv_scale=1.5)
    emit_outward_quad(sc.mesh, sc, e1[0], e1[1], e1[3], e1[2], ux, uz, mat, uv_scale=1.5)
    emit_outward_quad(sc.mesh, sc, e1[2], e1[3], e1[5], e1[4], ux, uz, mat, uv_scale=1.5)


def emit_shelter_terrace(sc, wx, wz, yaw_deg, length=3.6, depth=2.15):
    """Levelled granite terrace flush with the Hasenhecke sidewalk plateau under the cam06 shelter."""
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    ys = []
    for lx in (-0.5 * length, -0.25 * length, 0.0, 0.25 * length, 0.5 * length):
        for ly in (-0.5 * depth, 0.0, 0.5 * depth):
            qx = wx + lx * ca - ly * sa
            qz = wz - (lx * sa + ly * ca)
            ys.append(sample_ground_y(sc.fsb, qx, qz))
    g_lo = min(ys)
    g_hi = max(ys)
    top_y = g_hi + 0.032
    bot_y = g_lo - 0.6
    hx, hy = 0.5 * length, 0.5 * depth

    def cpt(lx, ly, y):
        return (wx + lx * ca - ly * sa, y, wz - (lx * sa + ly * ca))

    cs = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    for i in range(4):
        ax_, az_ = cs[i]
        bx_, bz_ = cs[(i + 1) % 4]
        edx, edy = bx_ - ax_, bz_ - az_
        lnx, lny = edy, -edx
        wnx = lnx * ca - lny * sa
        wnz = -(lnx * sa + lny * ca)
        wl = math.hypot(wnx, wnz) or 1.0
        emit_outward_quad(sc.mesh, sc, cpt(ax_, az_, bot_y), cpt(bx_, bz_, bot_y),
                          cpt(bx_, bz_, top_y), cpt(ax_, az_, top_y), wnx / wl, wnz / wl, "granite_de", uv_scale=1.0)
    emit_quad(sc.mesh, sc, cpt(-hx, -hy, top_y), cpt(hx, -hy, top_y),
              cpt(hx, hy, top_y), cpt(-hx, hy, top_y), "BordsteinGranitDE", uv_scale=0.7, force_up=True)
    return top_y


def emit_bin_cluster(sc, wx, wz, yaw_deg=0.0):
    """Three grounded wheelie bins (lean 72 verts, solid PBR materials) on a yard/courtyard."""
    gy = min(sample_ground_y(sc.fsb, wx + ox, wz + oz)
             for ox, oz in ((0.0, 0.0), (0.7, 0.0), (-0.7, 0.0), (0.0, 0.6), (0.0, -0.6))) - 0.03
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    lid_mats = ("ShutterGreenDE", "GalvSteelDE", "ShutterGreenDE")
    for k in (-1, 0, 1):
        lx = k * 0.66
        bx = wx + lx * ca
        bz = wz - lx * sa
        add_small_roof_box(sc, bx, gy, bz, 0.60, 0.62, 1.02, "DarkMetalFrameDE", yaw=a)
        # lid top plate slightly proud, up-facing
        hx_, hz_ = 0.33, 0.33
        pts = [(bx + ux_ * ca - uz_ * sa, gy + 1.065, bz - (ux_ * sa + uz_ * ca))
               for ux_, uz_ in ((-hx_, -hz_), (hx_, -hz_), (hx_, hz_), (-hx_, hz_))]
        emit_quad(sc.mesh, sc, pts[0], pts[1], pts[2], pts[3], lid_mats[k + 1], uv_scale=1.0, force_up=True)
    return gy


def _register_car_materials(sc):
    """Register compact low-poly parked-car solid materials (smooth PBR, no textures)."""
    try:
        mb = sc.mat_bank
        for nm, rgb, rough, metal, spec in (
            ("CarSilverLiteDE", (0.58, 0.60, 0.63), 0.28, 0.42, 0.42),
            ("CarWhiteLiteDE", (0.78, 0.78, 0.75), 0.30, 0.28, 0.40),
            ("CarRedLiteDE", (0.42, 0.045, 0.055), 0.28, 0.36, 0.42),
            ("CarBlueLiteDE", (0.055, 0.14, 0.32), 0.28, 0.38, 0.42),
            ("CarGraphiteLiteDE", (0.09, 0.10, 0.12), 0.30, 0.40, 0.40),
            ("CarRoofLiteDE", (0.36, 0.38, 0.41), 0.34, 0.34, 0.38),
            ("CarTireDE", (0.045, 0.046, 0.050), 0.84, 0.0, 0.12),
            ("CarRimDE", (0.56, 0.58, 0.60), 0.36, 0.68, 0.42),
        ):
            mb.register_solid_mat(nm, rgb, roughness=rough, metallic=metal, spec=spec)
    except Exception:
        pass


def add_parked_car_lite(scene, wx, wz, yaw_deg, style="sedan", paint_mat="CarSilverLiteDE"):
    """Compact sculpted German passenger car (~250 verts) with flush 8-seg wheels.
    All tire bottoms sit at min local max_ground + 0.004 -> grounded, 0 levitation, 0 road hits.
    """
    style = str(style).lower()
    if style == "van":
        L, W, r_w, belt = 4.65, 1.86, 0.33, 0.96
        stations = [(-2.30, 0.76, 0.32, 0.78), (-2.06, 0.90, 0.24, 0.98), (-0.78, 0.95, 0.22, 1.06),
                    (0.58, 0.95, 0.22, 1.06), (1.22, 0.93, 0.23, 1.02), (1.96, 0.88, 0.26, 0.88), (2.28, 0.78, 0.30, 0.74)]
        roof_z = 1.84
        glass_x0, glass_x1 = -1.95, 1.15
        wheel_x = (-1.45, 1.46)
    elif style == "wagon":
        L, W, r_w, belt = 4.50, 1.80, 0.32, 0.86
        stations = [(-2.25, 0.72, 0.30, 0.70), (-2.03, 0.86, 0.24, 0.86), (-0.68, 0.90, 0.22, 0.94),
                    (0.53, 0.90, 0.22, 0.94), (1.28, 0.88, 0.24, 0.88), (1.96, 0.82, 0.26, 0.78), (2.22, 0.72, 0.30, 0.66)]
        roof_z = 1.46
        glass_x0, glass_x1 = -1.90, 1.16
        wheel_x = (-1.37, 1.39)
    else:
        L, W, r_w, belt = 4.32, 1.76, 0.31, 0.84
        stations = [(-2.13, 0.70, 0.30, 0.70), (-1.96, 0.84, 0.24, 0.84), (-0.92, 0.88, 0.22, 0.92),
                    (0.44, 0.88, 0.22, 0.92), (1.12, 0.86, 0.24, 0.86), (1.76, 0.80, 0.26, 0.74), (2.11, 0.70, 0.30, 0.64)]
        roof_z = 1.40
        glass_x0, glass_x1 = -1.40, 1.02
        wheel_x = (-1.31, 1.32)

    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)

    def _g(px, pz):
        try:
            return float(scene.fsb.surface_y(px, pz, mode="max_ground"))
        except Exception:
            return float(sample_ground_y(scene.fsb, px, pz))

    ys = [_g(wx, wz)]
    for lx in (-1.65, 0.0, 1.65):
        for lz in (-0.82, 0.82):
            ys.append(_g(wx + lx * ca - lz * sa, wz - (lx * sa + lz * ca)))
    yg = min(ys) + 0.006

    def WL(lx, y, lz):
        return scene.to_local(wx + lx * ca - lz * sa, y + yg, wz - (lx * sa + lz * ca))

    def quad(pts, mat, uv=(0, 0, 0.5, 0.4), exp_c=None, up=False):
        lp = [WL(*pt) for pt in pts]
        if up:
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0:
                lp = [lp[0], lp[3], lp[2], lp[1]]
        elif exp_c is not None:
            ec = WL(*exp_c)
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            qx = sum(p[0] for p in lp) * 0.25 - ec[0]
            qy = sum(p[1] for p in lp) * 0.25 - ec[1]
            qz = sum(p[2] for p in lp) * 0.25 - ec[2]
            if nx * qx + ny * qy + nz * qz < 0:
                lp = [lp[3], lp[2], lp[1], lp[0]]
        idxs = [scene.mesh.add_vert(*p) for p in lp]
        scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])

    rings = []
    for (sx, hw_b, yb, hw_s) in stations:
        rings.append({
            "b_r": (sx, yb + 0.02, -hw_b), "b_l": (sx, yb + 0.02, hw_b),
            "s_r": (sx, belt, -hw_s), "s_l": (sx, belt, hw_s),
            "t_r": (sx, belt + 0.055, -hw_s * 0.96), "t_l": (sx, belt + 0.055, hw_s * 0.96),
        })
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        mid_x = 0.5 * (stations[i][0] + stations[i + 1][0])
        for key_a, key_b, mat in (
            ("b_r", "s_r", paint_mat), ("s_r", "t_r", paint_mat),
            ("b_l", "t_l", paint_mat), ("t_l", "s_l", paint_mat),
            ("t_l", "t_r", paint_mat),
        ):
            quad((r0[key_a], r1[key_a], r1[key_b], r0[key_b]), mat, exp_c=(mid_x, 0.45, 0.0))
    for r_end, sx_end in ((rings[0], stations[0][0] - 0.36), (rings[-1], stations[-1][0] + 0.36)):
        for ka, kb in (("b_r", "s_r"), ("s_r", "t_r"), ("t_r", "t_l"), ("t_l", "s_l"), ("s_l", "b_r")):
            quad((r_end[ka], r_end[kb], (sx_end, r_end[kb][1] * 0.85 + 0.25, 0.0), (sx_end, r_end[ka][1] * 0.8 + 0.1, 0.0)),
                 paint_mat, exp_c=(sx_end, 0.6, 0.0))
    gl = []
    for gx, hw_c, zt in ((glass_x0, 0.64, roof_z), (glass_x0 + 0.40, 0.74, roof_z),
                         (glass_x1 - 0.52, 0.74, roof_z), (glass_x1, 0.64, roof_z - 0.06)):
        gl.append(((gx, belt + 0.02, -0.76 if abs(gx) < 1.9 else -0.68),
                   (gx, belt + 0.02, 0.76 if abs(gx) < 1.9 else 0.68),
                   (gx, zt, -hw_c), (gx, zt, hw_c)))
    for i in range(len(gl) - 1):
        a0, a1 = gl[i], gl[i + 1]
        mx_ = 0.5 * (a0[0][0] + a1[0][0])
        quad((a0[0], a1[0], a1[2], a0[2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(mx_, belt + 0.4, -1.0))
        quad((a0[1], a1[1], a1[3], a0[3]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(mx_, belt + 0.4, 1.0))
        quad((a0[2], a1[2], a1[3], a0[3]), "CarRoofLiteDE", up=True)
    quad((gl[0][2], gl[0][3], gl[1][3], gl[1][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(glass_x0 - 1.0, 1.1, 0.0))
    quad((gl[-1][2], gl[-1][3], gl[-2][3], gl[-2][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(glass_x1 + 1.0, 1.1, 0.0))
    quad((gl[0][2], gl[1][2], gl[1][3], gl[0][3]), "CarRoofLiteDE", up=True)
    quad((gl[-2][2], gl[-1][2], gl[-1][3], gl[-2][3]), "CarRoofLiteDE", up=True)
    # 4 octagonal wheels (outer tire ring + single rim cap on outer face) -> ~20v per wheel
    for wx_l in wheel_x:
        for wz_l in (-W * 0.5 + 0.09, W * 0.5 - 0.09):
            segs = 8
            outer, inner = [], []
            sgn = 1 if wz_l > 0 else -1
            for k in range(segs):
                ang = math.tau * k / segs
                cx = wx_l + math.cos(ang) * r_w
                cy = math.sin(ang) * r_w + r_w
                outer.append((cx, cy, wz_l + 0.10 * sgn))
                inner.append((cx, cy, wz_l - 0.10 * sgn))
            for k in range(segs):
                kn = (k + 1) % segs
                quad((outer[k], outer[kn], inner[kn], inner[k]), "CarTireDE", exp_c=(wx_l, r_w * 2, wz_l))
            # outer cap disc as 2 quads for 8-gon
            lpts = [WL(*pp) for pp in outer]
            for a, b, c, d in ((lpts[0], lpts[1], lpts[2], lpts[3]), (lpts[0], lpts[3], lpts[4], lpts[6])):
                idxs = [scene.mesh.add_vert(*pp) for pp in (a, b, c, d)]
                scene.mesh.add_face(idxs, "CarTireDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            rl = []
            for k in range(4):
                ang = math.tau * k / 4 + math.pi * 0.25
                rl.append((wx_l + math.cos(ang) * r_w * 0.56, math.sin(ang) * r_w * 0.56 + r_w, wz_l + 0.104 * sgn))
            quad((rl[0], rl[1], rl[2], rl[3]), "CarRimDE", exp_c=(wx_l, r_w * 2, wz_l))
    try:
        scene.register_collision_box(
            f"{scene.name}_car_{len(scene.collision_boxes) + 1:02d}", "vehicle",
            wx, wz, L, W, yaw_deg, yg, 1.45,
        )
    except Exception:
        pass
    return yg


def _prop_base_y(sc, wx, wz, r):
    """Minimum max_ground under a small prop footprint (embed slightly so feet never levitate)."""
    ys = []
    for ox in (-r, 0.0, r):
        for oz in (-r, 0.0, r):
            try:
                ys.append(float(sc.fsb.surface_y(wx + ox, wz + oz, mode="max_ground")))
            except Exception:
                ys.append(float(sample_ground_y(sc.fsb, wx + ox, wz + oz)))
    return min(ys) - 0.025


def _yaw_face_cam(wx, wz, cam_xz):
    vx, vz = cam_xz[0] - wx, cam_xz[1] - wz
    L = math.hypot(vx, vz) or 1.0
    return round(math.degrees(math.atan2(-vx / L, -vz / L)) % 360.0, 1)


def _yaw_sign_face_cam(wx, wz, cam_xz):
    vx, vz = cam_xz[0] - wx, cam_xz[1] - wz
    L = math.hypot(vx, vz) or 1.0
    return round(math.degrees(math.atan2(-vz / L, vx / L)) % 360.0, 1)


def scene_clear_fail(sc, hx, hz, footprints):
    """Hedge clearance: center + 8-point pad 0.68 m clear of ALL ground road/hard-surface mats, >=1.2 m off footprints."""
    HARD = {0, 1, 2, 3, 7, 8, 10, 12}
    if sc.is_asphalt(hx, hz) or any(m in HARD for m in sc.fsb.mats_at(hx, hz)):
        return True
    pad = 0.68
    for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
                   (pad * 0.7, pad * 0.7), (-pad * 0.7, pad * 0.7),
                   (pad * 0.7, -pad * 0.7), (-pad * 0.7, -pad * 0.7)):
        if sc.is_asphalt(hx + ox, hz + oz) or any(m in HARD for m in sc.fsb.mats_at(hx + ox, hz + oz)):
            return True
    if inside_any_footprint(hx, hz, footprints, margin=1.2):
        return True
    return False


def add_block_details(sc, gt, key, bounds, footprints, placed_trees, placed_props, bld_recs):
    """Place verified sidewalks, curbs, RM zebra crossings, lamps, bus stop clusters, hedges, furniture, cars, trees."""
    fsb = gt["fsb"]
    TOTAL_CAP = BLOCK_TOTAL_CAP.get(key, MAX_TOTAL_VERTS)
    x0, x1, z0, z1 = bounds
    HARD_MATS = {0, 1, 2, 3, 7, 8, 10, 12}

    def in_block(x, z, margin=1.5):
        return x0 + margin <= x <= x1 - margin and z0 + margin <= z <= z1 - margin

    # --- 1. Continuous smooth paver sidewalks + curbs ---
    for line in SIDEWALK_LINES.get(key, []):
        if len(sc.mesh.verts) > TOTAL_CAP - 1500:
            break
        try:
            if isinstance(line, dict):
                sc.add_sidewalk(line["pts"], side=int(line.get("side", 1)), width=float(line.get("width", 1.9)),
                                curb_h=float(line.get("curb_h", 0.11)), paver="BordsteinGranitDE",
                                sett_gutter=0.0, curb_style="granite_de", guard_asphalt=True)
            else:
                sc.add_sidewalk(line, side=1, width=1.9, curb_h=0.11, paver="BordsteinGranitDE",
                                sett_gutter=0.0, curb_style="granite_de", guard_asphalt=True)
        except Exception as exc:
            print(f"[KS-080] warn sidewalk {key}: {exc}")
    for fp_pts, fp_w in FOOTPATHS.get(key, []):
        try:
            emit_granite_footpath(sc, fp_pts, width=fp_w)
        except Exception as exc:
            print(f"[KS-080] warn footpath {key}: {exc}")
    segs = scan_road_offsets(sc, fsb.get("roads") or [], bounds, max_slope=0.030)
    segs.sort(key=lambda s: s["slope"])
    used_curbs = 0
    for seg in segs:
        if used_curbs >= 2:
            break
        a, b = seg["a"], seg["b"]
        mid = (0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]))
        if inside_any_footprint(mid[0], mid[1], footprints, margin=1.4):
            continue
        try:
            sc.add_curb_ribbon([a, b], curb_h=0.12, width=0.18, skirt_depth=0.28,
                               style="granite_de", guard_asphalt=True)
            used_curbs += 1
        except Exception:
            pass

    # --- 2. Streetlamp rows (up to 3 gentle rows per block) ---
    lamp_pts_rows = []
    for seg in segs:
        if len(lamp_pts_rows) >= 3:
            break
        a, b = seg["a"], seg["b"]
        if inside_any_footprint(a[0], a[1], footprints, margin=1.6) or inside_any_footprint(b[0], b[1], footprints, margin=1.6):
            continue
        if any(math.hypot(a[0] - r[0][0], a[1] - r[0][1]) < 42.0 for r in lamp_pts_rows):
            continue
        lamp_pts_rows.append((a, b))
    for a, b in lamp_pts_rows:
        if len(sc.mesh.verts) > TOTAL_CAP - 600:
            break
        try:
            sc.add_lamp_row([a, b], spacing=24.0, style="de_galv_led", min_dedup_m=15.0, height=8.0)
        except Exception:
            pass

    # --- 3. RM zebra crossings ---
    placed_cw = 0
    for cx, cz, ux, uz, half_span in ZEBRA_CROSSINGS.get(key, []):
        if placed_cw >= 2:
            break
        if not sc.is_asphalt(cx, cz):
            found = None
            for rad in (1.5, 3.0, 5.0, 7.5, 10.0):
                for k in range(12):
                    ang = k * math.pi / 6.0
                    tx, tz = cx + rad * math.cos(ang), cz + rad * math.sin(ang)
                    if sc.is_asphalt(tx, tz):
                        found = (tx, tz)
                        break
                if found:
                    break
            if found is None:
                continue
            cx, cz = found
        p_a = (cx - (-uz) * half_span, cz - ux * half_span)
        p_b = (cx + (-uz) * half_span, cz + ux * half_span)
        if not (in_block(p_a[0], p_a[1], 1.0) and in_block(p_b[0], p_b[1], 1.0)):
            continue
        try:
            if add_rm_crosswalk(sc, p_a, p_b, width=3.0, stripes=5):
                placed_cw += 1
        except Exception as exc:
            print(f"[KS-080] warn crosswalk {key}: {exc}")

    # --- 3b. Recycling banks BEFORE hedges so the 3-igloo banks always fit the vertex budget ---
    for kind, wx, wz, yaw_deg in EXTRA_FURN.get(key, []):
        if kind != "recycle" or not in_block(wx, wz, 1.5):
            continue
        if len(sc.mesh.verts) > TOTAL_CAP - 4400:
            continue
        try:
            by = _prop_base_y(sc, wx, wz, 1.5)
            furniture_de.add_glass_recycling_bank(sc, (round(wx, 2), round(wz, 2)), yaw=yaw_deg, base_y=by)
            placed_props.append((wx, wz))
        except Exception as exc:
            print(f"[KS-080] warn recycle {key}: {exc}")

    # --- 4. Trimmed privet hedges FIRST (guaranteed in every block; dense BotanicalLeafMaskDE rows) ---
    HEDGE_CAP = 9 if key == "new" else 6
    hedges_added = 0
    for h_a, h_b in HEDGE_LINES.get(key, []):
        if hedges_added >= HEDGE_CAP or len(sc.mesh.verts) > TOTAL_CAP - 500:
            break
        if not (in_block(h_a[0], h_a[1], 2.5) and in_block(h_b[0], h_b[1], 2.5)):
            continue
        ok_h = True
        for t in (0.0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0):
            hx = h_a[0] + (h_b[0] - h_a[0]) * t
            hz = h_a[1] + (h_b[1] - h_a[1]) * t
            if scene_clear_fail(sc, hx, hz, footprints):
                ok_h = False
                break
        if not ok_h:
            continue
        try:
            h_height = 1.16 + 0.05 * (hedges_added % 4)
            sc.add_hedge([h_a, h_b], height=h_height, width=0.82,
                         style="privet_trimmed", seed=300 + 17 * hedges_added + sum(ord(c) for c in key))
            emit_hedge_core(sc, h_a, h_b, height=h_height, width=0.82)
            placed_props.append((0.5 * (h_a[0] + h_b[0]), 0.5 * (h_a[1] + h_b[1])))
            hedges_added += 1
        except Exception as exc:
            print(f"[KS-080] warn hedge {key}: {exc}")

    # --- 5a0. Levelled granite terraces under kerbside shelters (flush with sidewalk plateau) ---
    for twx, twz, tyaw, tlen, tdep in SHELTER_TERRACES.get(key, []):
        try:
            emit_shelter_terrace(sc, twx, twz, tyaw, length=tlen, depth=tdep)
        except Exception as exc:
            print(f"[KS-080] warn terrace {key}: {exc}")

    # --- 5. Guaranteed pre-validated NVV bus stop clusters (direct method calls, grounded base_y) ---
    cam_pts = CAMERA_LANDMARKS.get(key, ())
    stops_placed = 0
    for entry in STOP_CLUSTERS.get(key, []):
        kind, wx, wz, yaw_deg, with_tt = entry[:5]
        bays = int(entry[5]) if len(entry) > 5 else 2
        if not in_block(wx, wz, 1.2):
            continue
        if len(sc.mesh.verts) > TOTAL_CAP - 260:
            break
        try:
            if kind == "shelter":
                sc.add_bus_shelter((round(wx, 2), round(wz, 2)), yaw=yaw_deg, bays=bays, style="de_glass_dark")
                placed_props.append((wx, wz))
                stops_placed += 1
            elif kind == "pylon":
                by = _prop_base_y(sc, wx, wz, 0.30)
                furniture_de.add_nvv_stop_pylon(sc, (round(wx, 2), round(wz, 2)), yaw=yaw_deg,
                                                base_y=by, with_timetable=bool(with_tt))
                placed_props.append((wx, wz))
                stops_placed += 1
            elif kind == "sign":
                add_clean_stvo_sign(sc, round(wx, 2), round(wz, 2), yaw_deg=yaw_deg, code="H", height=2.35)
                placed_props.append((wx, wz))
                stops_placed += 1
            elif kind == "bench":
                by = _prop_base_y(sc, wx, wz, 0.55)
                furniture_de.add_german_park_bench(sc, (round(wx, 2), round(wz, 2)), yaw=yaw_deg,
                                                   base_y=by, length=1.8)
                placed_props.append((wx, wz))
                stops_placed += 1
        except Exception as exc:
            print(f"[KS-080] warn {kind} {key} ({wx},{wz}): {exc}")

    # --- 5b. Levelled bench pads + benches (sloping lawns) ---
    for pwx, pwz, pyaw, plen, pdepth in BENCH_PADS.get(key, []):
        try:
            pad_top = emit_levelled_bench_pad(sc, pwx, pwz, pyaw, length=plen, depth=pdepth)
            furniture_de.add_german_park_bench(sc, (round(pwx, 2), round(pwz, 2)), yaw=pyaw,
                                               base_y=pad_top - 0.005, length=1.8)
            placed_props.append((pwx, pwz))
        except Exception as exc:
            print(f"[KS-080] warn bench pad {key}: {exc}")

    # --- 6. Extra residential furniture FIRST (benches, postboxes, hex planters) ---
    for kind, wx, wz, yaw_deg in EXTRA_FURN.get(key, []):
        if not in_block(wx, wz, 1.5):
            continue
        try:
            if kind == "recycle":
                continue  # already placed in step 3b
            elif kind == "bench":
                if len(sc.mesh.verts) > TOTAL_CAP - 1400:
                    continue
                by = _prop_base_y(sc, wx, wz, 0.55)
                furniture_de.add_german_park_bench(sc, (round(wx, 2), round(wz, 2)), yaw=yaw_deg,
                                                   base_y=by, length=1.8)
                placed_props.append((wx, wz))
            elif kind == "postbox":
                if len(sc.mesh.verts) > TOTAL_CAP - 820:
                    continue
                by = _prop_base_y(sc, wx, wz, 0.30)
                furniture_de.add_deutsche_post_box(sc, (round(wx, 2), round(wz, 2)), yaw=yaw_deg, base_y=by)
                placed_props.append((wx, wz))
            elif kind == "planter":
                if len(sc.mesh.verts) > TOTAL_CAP - 340:
                    continue
                by = _prop_base_y(sc, wx, wz, 0.78)
                furniture_de.add_hex_concrete_planter(sc, (round(wx, 2), round(wz, 2)), yaw=yaw_deg,
                                                      base_y=by, seed=17 + int(abs(wx + wz)) % 97)
                placed_props.append((wx, wz))
        except Exception as exc:
            print(f"[KS-080] warn extra {kind} {key}: {exc}")

    # --- 6b. Explicit foreground streetlamp rows ---
    for lrow in EXTRA_LAMPS.get(key, []):
        if len(sc.mesh.verts) > TOTAL_CAP - 260:
            break
        if any(inside_any_footprint(px, pz, footprints, margin=1.6) for px, pz in lrow):
            continue
        try:
            sc.add_lamp_row(lrow, spacing=22.0, style="de_galv_led", min_dedup_m=14.0, height=8.0)
        except Exception as exc:
            print(f"[KS-080] warn lamp row {key}: {exc}")

    # --- 6c. Courtyard wheelie-bin clusters (grounded, lean 3-bin boxes) ---
    for bwx, bwz, byaw in BIN_SPOTS.get(key, []):
        if not in_block(bwx, bwz, 2.5):
            continue
        if sc.is_asphalt(bwx, bwz) or any(m in HARD_MATS for m in sc.fsb.mats_at(bwx, bwz)):
            continue
        try:
            if inside_any_footprint(bwx, bwz, footprints, margin=0.8):
                continue
            emit_bin_cluster(sc, bwx, bwz, byaw)
            placed_props.append((bwx, bwz))
        except Exception as exc:
            print(f"[KS-080] warn bins {key}: {exc}")

    # --- 7. Parked cars (lean sculpted cars on curbside verges, grounded, 0 road hits) ---
    _register_car_materials(sc)
    for wx, wz, yaw_deg, style, paint_mat in CAR_SPOTS.get(key, []):
        if not in_block(wx, wz, 3.5):
            continue
        if len(sc.mesh.verts) > TOTAL_CAP - 420:
            break
        try:
            add_parked_car_lite(sc, wx, wz, yaw_deg, style=style, paint_mat=paint_mat)
            placed_props.append((wx, wz))
        except Exception as exc:
            print(f"[KS-080] warn car {key}: {exc}")

    # --- 8. Extra StVO traffic signs (up to 2) ---
    for si, seg in enumerate(segs[:6]):
        if len(sc.mesh.verts) > TOTAL_CAP - 420 or si >= 2:
            break
        a = seg["a"]
        sp = find_clear_spot(sc, a[0], a[1], bounds, pad=0.8, max_r=4.0, placed_props=placed_props,
                             min_prop_sep=2.2, footprints=footprints, fp_margin=1.5)
        if sp is not None:
            try:
                code = ("Z205", "Z274-30", "Z205")[si % 3]
                add_clean_stvo_sign(sc, sp[0], sp[1], yaw_deg=1.57 if si % 2 == 0 else 0.0, code=code, height=2.2)
                placed_props.append(sp)
            except Exception:
                pass

    # --- 9. Native avenue & perimeter trees (zero GLB verts; 4 species, 36+ per block) ---
    avenue_pts = []
    if key == "new":
        avenue_pts = [
            # Hasenhecke West corridor (cam09) — roadside linden/oak rows + conifer accents
            (9790.20, -10183.60, "linden", 1.04), (9784.60, -10178.20, "oak", 1.00),
            (9780.80, -10196.80, "oak", 1.02), (9774.90, -10189.90, "linden", 1.04), (9771.30, -10182.60, "linden", 1.00),
            (9772.50, -10197.50, "conifer", 1.05), (9768.50, -10193.50, "birch", 0.96),
            # Vor der Hasenhecke corridor (cam05)
            (9666.90, -10063.50, "linden", 1.04), (9664.07, -10050.65, "linden", 1.05),
            (9681.67, -10050.08, "linden", 1.02), (9679.73, -10041.57, "oak", 1.00),
            (9663.00, -10042.00, "oak", 1.00), (9658.00, -10024.00, "linden", 1.02), (9656.00, -10008.00, "linden", 1.02),
            (9661.50, -10068.50, "conifer", 1.04), (9652.50, -10034.50, "birch", 0.98),
            # Hasenhecke Mitte corridor (cam06)
            (9878.65, -10040.55, "oak", 1.02), (9883.28, -10034.01, "linden", 1.00),
            (9859.22, -10058.28, "linden", 1.04), (9852.64, -10063.26, "oak", 1.02),
            (9876.00, -10034.00, "conifer", 1.06), (9851.50, -10050.50, "birch", 0.98),
            # Mid corridor belts
            (9740.0, -10020.0, "linden", 1.02), (9734.0, -10002.0, "oak", 1.00),
            (9712.0, -9940.0, "linden", 1.04), (9708.0, -9910.0, "conifer", 1.02),
            (9760.0, -9880.0, "birch", 0.98), (9800.0, -9950.0, "linden", 1.02),
            (9820.0, -10060.0, "oak", 1.04), (9660.0, -9910.0, "linden", 1.02),
            (9560.0, -9990.0, "linden", 1.00), (9452.0, -9912.0, "oak", 1.02),
            (9444.0, -9994.0, "birch", 1.00),
        ]
    elif key == "nee":
        avenue_pts = [
            # Siedlung / trade park east belt (all 4 species)
            (10140.0, -9822.0, "linden", 1.00), (10156.0, -9810.0, "oak", 1.02),
            (10332.0, -9975.0, "birch", 1.04), (10380.0, -9952.0, "birch", 0.98),
            (10134.0, -9732.0, "linden", 0.98), (10350.0, -9988.0, "linden", 1.00),
            (10140.0, -9788.0, "conifer", 1.06), (10236.0, -9864.0, "oak", 1.02),
            (10276.0, -9902.0, "linden", 1.02), (10124.0, -9848.0, "conifer", 1.02),
            (10224.0, -9802.0, "birch", 0.98), (10304.0, -9742.0, "linden", 1.00),
            (10168.0, -9968.0, "oak", 1.04), (10192.0, -9920.0, "linden", 1.02),
            (10200.0, -9790.0, "conifer", 1.04), (10364.0, -9816.0, "linden", 1.02),
            (10390.0, -9764.0, "oak", 1.00), (10336.0, -9702.0, "birch", 0.98),
        ]
    elif key == "nwe":
        avenue_pts = [
            (8610.0, -10092.0, "linden", 1.02), (8640.0, -10064.0, "linden", 0.98),
            (8672.0, -10050.0, "oak", 1.05), (8716.0, -10022.0, "linden", 1.02),
            (8750.0, -10012.0, "linden", 1.00), (8792.0, -9972.0, "oak", 1.04),
            (8838.0, -9932.0, "linden", 1.06), (8886.0, -9874.0, "linden", 1.00),
            (8926.0, -9880.0, "oak", 1.02), (8972.0, -9918.0, "linden", 1.04),
            (9012.0, -9954.0, "linden", 0.98), (9060.0, -9962.0, "oak", 1.02),
            (9120.0, -9944.0, "linden", 1.00), (9186.0, -10052.0, "linden", 1.04),
            (9142.0, -10084.0, "oak", 1.00), (9056.0, -10096.0, "birch", 1.02),
            (8952.0, -10044.0, "linden", 1.00), (8710.0, -10060.0, "conifer", 1.04),
            (8600.0, -10060.0, "birch", 0.96), (8660.0, -9690.0, "linden", 1.02),
            (8720.0, -9720.0, "oak", 1.02), (8790.0, -9760.0, "conifer", 1.04),
            (8860.0, -9800.0, "linden", 1.00), (8960.0, -9860.0, "birch", 0.98),
            (9040.0, -9880.0, "linden", 1.02), (9160.0, -9890.0, "oak", 1.04),
            (9260.0, -9940.0, "conifer", 1.02), (9320.0, -10040.0, "linden", 1.00),
        ]
    elif key == "nww":
        avenue_pts = [
            (8500.0, -10064.0, "linden", 1.02), (8516.0, -10052.0, "oak", 1.00),
            (8560.0, -10062.0, "linden", 1.00), (8584.0, -10078.0, "oak", 1.04),
            (8420.0, -10020.0, "linden", 1.02), (8400.0, -9980.0, "conifer", 1.06),
            (8406.0, -9940.0, "linden", 1.00), (8420.0, -9900.0, "linden", 1.02),
            (8410.0, -9860.0, "oak", 1.00), (8400.0, -9800.0, "birch", 0.98),
            (8410.0, -9740.0, "linden", 1.02), (8420.0, -9690.0, "conifer", 1.04),
            (8480.0, -10020.0, "linden", 1.02), (8460.0, -9760.0, "oak", 1.02),
            (8500.0, -9840.0, "linden", 1.00), (8490.0, -9920.0, "birch", 0.96),
            (8520.0, -10120.0, "linden", 1.02), (8480.0, -10150.0, "conifer", 1.04),
            (8430.0, -10110.0, "oak", 1.00), (8400.0, -10060.0, "linden", 1.00),
        ]
    elif key == "sww":
        avenue_pts = [
            # Kapelle cemetery grounds perimeter + SW-west tower greens
            (8408.0, -9524.0, "oak", 1.05), (8412.0, -9544.0, "linden", 1.02),
            (8406.0, -9562.0, "oak", 1.06), (8394.0, -9580.0, "linden", 0.98),
            (8418.0, -9506.0, "linden", 0.94), (8420.0, -9476.0, "conifer", 1.06),
            (8430.0, -9440.0, "linden", 1.02), (8440.0, -9390.0, "oak", 1.00),
            (8500.0, -9330.0, "linden", 1.02), (8560.0, -9290.0, "birch", 0.98),
            (8620.0, -9285.0, "linden", 1.00), (8660.0, -9170.0, "linden", 1.02),
            (8600.0, -9180.0, "oak", 1.00), (8540.0, -9200.0, "conifer", 1.04),
            (8480.0, -9240.0, "linden", 1.02), (8510.0, -9300.0, "linden", 1.00),
            (8570.0, -9370.0, "oak", 1.02), (8630.0, -9460.0, "linden", 1.02),
            (8700.0, -9540.0, "conifer", 1.04), (8710.0, -9620.0, "linden", 1.00),
            (8395.0, -9620.0, "oak", 1.02), (8420.0, -9300.0, "linden", 1.00),
            (8460.0, -9480.0, "birch", 0.98), (8520.0, -9540.0, "linden", 1.02),
            (8600.0, -9560.0, "oak", 1.00), (8660.0, -9500.0, "linden", 1.02),
            (8700.0, -9380.0, "conifer", 1.04),
        ]
    elif key == "swe":
        avenue_pts = [
            # Ginsterweg / Schlehenweg corridor (cam10 & cam07)
            (8893.16, -9146.07, "linden", 1.04), (8903.31, -9143.31, "linden", 1.05),
            (8881.82, -9148.59, "linden", 1.00), (8911.59, -9152.00, "oak", 1.00),
            (8942.24, -9139.21, "linden", 1.04), (8949.94, -9148.41, "oak", 1.00), (8953.51, -9140.21, "linden", 1.04),
            (8878.00, -9118.00, "linden", 1.04), (8888.00, -9110.00, "oak", 0.98), (8898.00, -9106.00, "linden", 1.02),
            (8914.00, -9124.00, "linden", 1.06), (8924.00, -9112.00, "oak", 0.96), (8934.00, -9104.00, "linden", 1.02),
            # Hoheweg / Grenzweg junction (cam03) + tower greens
            (9276.43, -9158.00, "linden", 1.02), (9279.05, -9171.75, "oak", 1.00),
            (9292.00, -9120.00, "linden", 1.08), (9298.00, -9104.00, "linden", 1.00),
            (8970.0, -9150.0, "linden", 1.02), (9092.0, -9160.0, "oak", 1.00),
            (9192.0, -9190.0, "linden", 1.04), (9340.0, -9240.0, "birch", 0.96),
            (8960.0, -9230.0, "conifer", 1.04), (9030.0, -9270.0, "linden", 1.02),
            (9120.0, -9300.0, "oak", 1.00), (9220.0, -9290.0, "conifer", 1.04),
            (9300.0, -9340.0, "linden", 1.02), (9020.0, -9106.0, "birch", 0.98),
            (9120.0, -9110.0, "linden", 1.02), (9240.0, -9112.0, "oak", 1.00),
            (8800.0, -9210.0, "linden", 1.00), (8840.0, -9340.0, "conifer", 1.04),
            (8810.0, -9240.0, "linden", 1.02), (8846.0, -9262.0, "oak", 1.00),
            (8856.0, -9290.0, "linden", 1.00), (8830.0, -9410.0, "linden", 1.04),
            (8880.0, -9440.0, "oak", 1.00), (8900.0, -9520.0, "conifer", 1.04),
            (8820.0, -9520.0, "birch", 0.98), (8860.0, -9620.0, "linden", 1.02),
            (8930.0, -9600.0, "linden", 1.00), (8990.0, -9440.0, "oak", 1.02),
            (8970.0, -9330.0, "conifer", 1.04), (9000.0, -9540.0, "linden", 1.02),
            (9060.0, -9300.0, "linden", 1.00), (9150.0, -9360.0, "oak", 1.02),
            (9200.0, -9420.0, "linden", 1.04), (9260.0, -9480.0, "birch", 0.98),
            (9310.0, -9410.0, "linden", 1.02), (9240.0, -9560.0, "oak", 1.00),
            (9140.0, -9190.0, "linden", 1.02), (9310.0, -9280.0, "conifer", 1.04),
        ]
    elif key == "sew":
        avenue_pts = [
            # Grenzweg double linden/oak avenue (cam02) + park belt
            (9553.52, -9553.90, "linden", 1.06), (9547.97, -9560.41, "oak", 1.00),
            (9542.58, -9567.17, "linden", 1.08), (9537.03, -9573.67, "linden", 1.04),
            (9531.69, -9580.53, "oak", 1.06), (9526.43, -9587.55, "linden", 1.04),
            (9560.60, -9562.56, "oak", 1.02), (9554.91, -9568.80, "linden", 1.06),
            (9549.08, -9574.77, "linden", 1.04), (9543.49, -9581.19, "oak", 1.02),
            (9537.94, -9587.69, "linden", 1.06), (9532.40, -9594.19, "linden", 1.04),
            # Grenzweg outer belt
            (9538.0, -9524.0, "linden", 1.08), (9528.0, -9540.0, "oak", 1.04),
            (9518.0, -9556.0, "linden", 1.10), (9496.0, -9588.0, "oak", 1.06), (9484.0, -9604.0, "linden", 1.04),
            (9544.0, -9392.0, "linden", 1.02), (9606.0, -9334.0, "linden", 1.00), (9428.0, -9518.0, "linden", 0.98),
            (9444.0, -9502.0, "oak", 1.06), (9460.0, -9486.0, "linden", 1.02), (9520.0, -9410.0, "conifer", 1.04),
            (9580.0, -9360.0, "linden", 1.02), (9640.0, -9300.0, "oak", 1.00), (9690.0, -9250.0, "birch", 0.98),
            (9660.0, -9400.0, "linden", 1.00), (9690.0, -9460.0, "conifer", 1.04), (9630.0, -9480.0, "oak", 1.02),
            (9450.0, -9420.0, "linden", 1.02), (9400.0, -9340.0, "linden", 1.00), (9440.0, -9220.0, "linden", 1.02),
        ]
    elif key == "see":
        avenue_pts = [
            # Triftweg / Grenzweg east residential belt (all 4 species)
            (9628.0, -9476.0, "oak", 1.02), (9642.0, -9462.0, "linden", 1.04),
            (9672.0, -9432.0, "oak", 1.06), (9704.0, -9404.0, "linden", 1.02),
            (9742.0, -9366.0, "linden", 1.00), (9784.0, -9324.0, "oak", 1.04),
            (9844.0, -9286.0, "linden", 1.02), (9912.0, -9354.0, "oak", 1.00),
            (9980.0, -9424.0, "linden", 1.04), (10092.0, -9560.0, "linden", 1.02),
            (10152.0, -9504.0, "oak", 0.98), (10216.0, -9452.0, "linden", 1.06),
            (10280.0, -9394.0, "birch", 1.00), (9764.0, -9500.0, "linden", 1.02),
            (9826.0, -9540.0, "conifer", 1.04), (9900.0, -9510.0, "linden", 1.02),
            (9960.0, -9600.0, "oak", 1.00), (10100.0, -9420.0, "linden", 1.02),
            (10200.0, -9340.0, "conifer", 1.04), (10320.0, -9300.0, "linden", 1.00),
            (10360.0, -9420.0, "oak", 1.02), (9850.0, -9420.0, "birch", 0.98),
            (9780.0, -9220.0, "linden", 1.02), (9880.0, -9220.0, "oak", 1.00),
            (9980.0, -9290.0, "linden", 1.02), (10100.0, -9260.0, "conifer", 1.04),
            (10220.0, -9230.0, "linden", 1.00), (10340.0, -9200.0, "oak", 1.02),
            (9740.0, -9580.0, "linden", 1.02), (9790.0, -9600.0, "birch", 0.98),
        ]
    for tx, tz, sp, scv in avenue_pts:
        if in_block(tx, tz, 3.5):
            add_tree_safe(sc, tx, tz, footprints, placed_trees, species=sp, scale=scv, min_sep=7.2)

    # Scatter additional native trees to reach TARGET_TREES_PER_BLOCK
    target_trees = TARGET_TREES_PER_BLOCK
    existing_in_block = sum(1 for tx, tz in placed_trees if in_block(tx, tz, 0.0))
    need_more = max(0, target_trees - existing_in_block)
    if need_more > 0:
        scatter_trees(sc, footprints, need_more, bounds, placed_trees,
                      seed=1000 + sum(ord(c) for c in key) * 7, min_sep=7.2,
                      species=("linden", "oak", "birch", "conifer", "linden", "oak"))
    return len(sc.tree_instances)


def build_sector():
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = gt["bbox"]
    sec = gt["sector"]
    tiles = sec["tiles"]
    buildings_all = gt["buildings"]

    # Seed existing trees near bbox+30m from other sectors to guarantee tree separation >= 6.2 m
    placed_trees = []
    try:
        prev = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        for b in prev.get("buildings", []):
            if b.get("sectorId") == SECTOR_ID:
                continue
            bid_l = str(b.get("id", "")).lower()
            glb_l = os.path.basename(str(b.get("glb", ""))).lower()
            if "_tree_" in bid_l or "tree_" in glb_l:
                tx, tz = float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0)
                if bbox[0] - 30 <= tx <= bbox[1] + 30 and bbox[2] - 30 <= tz <= bbox[3] + 30:
                    placed_trees.append((tx, tz))
    except Exception:
        pass

    # Assign buildings by centroid to 8 disjoint sub-blocks (matches BLOCKS bounds)
    def block_of(cx, cz):
        for cfg in BLOCKS:
            x0, x1, z0, z1 = cfg["bounds"]
            if x0 <= cx <= x1 and z0 <= cz <= z1:
                return cfg["key"]
        # Gap-centroid fallback: assign to nearest sub-block if within 8 m
        best = None
        bd = 1e9
        for cfg in BLOCKS:
            x0, x1, z0, z1 = cfg["bounds"]
            dx = max(x0 - cx, 0.0, cx - x1)
            dz = max(z0 - cz, 0.0, cz - z1)
            d = math.hypot(dx, dz)
            if d < bd:
                bd = d
                best = cfg["key"]
        return best if bd < 8.0 else None

    assigned = {blk["key"]: [] for blk in BLOCKS}
    skipped_small = 0
    for b in buildings_all:
        raw = bld_poly_raw(b)
        if len(raw) < 3:
            skipped_small += 1
            continue
        cx = sum(q[0] for q in raw) / len(raw)
        cz = sum(q[1] for q in raw) / len(raw)
        if not (bbox[0] <= cx <= bbox[1] and bbox[2] <= cz <= bbox[3]):
            continue
        b2 = dict(b)
        b2["polygon_world"] = [[q[0], q[1]] for q in raw]
        b2["_true_area"] = poly_area(raw)
        key = block_of(cx, cz)
        if key is None:
            skipped_small += 1
            continue
        assigned[key].append(b2)
    print(f"[KS-080] candidate buildings: {sum(len(v) for v in assigned.values())}/{len(buildings_all)} "
          f"(unassigned {skipped_small})")

    scene_specs = []
    summary = {}
    for cfg in BLOCKS:
        key = cfg["key"]
        bounds = cfg["bounds"]
        x0, x1, z0, z1 = bounds
        sc = MapScene(
            name=cfg["id"],
            tiles=tiles,
            anchor_xz=cfg["anchor"],
            radius=640.0,
            mask_bounds=bbox,
            cell_size=4.0,
        )
        try:
            sc.mat_bank.register_solid_mat("ShutterGreenDE", (0.075, 0.165, 0.105), roughness=0.52, metallic=0.0, spec=0.28)
            sc.mat_bank.register_solid_mat("HedgePrivetDE", (0.024, 0.058, 0.024), roughness=0.88, metallic=0.0, spec=0.10)
            sc.mat_bank.register_solid_mat("RoofGravelDE", (0.215, 0.205, 0.190), roughness=0.95, metallic=0.0, spec=0.08)
        except Exception:
            pass
        blds = assigned[key]
        BCAP = BLOCK_BUILD_CAP.get(key, MAX_BUILD_VERTS)

        def prio(b):
            nm = (b.get("name") or "").lower()
            bt = (b.get("building_type") or "").lower()
            h = float(b.get("height_m") or 0.0)
            a = float(b.get("_true_area") or b.get("area_m2") or 0.0)
            p0 = 0 if nm else 1
            p1 = 0 if bt in ("industrial", "warehouse", "apartments") or h >= 17.5 else 1
            p2 = 1 if is_tiny_shed(b, a) else 0
            return (p0, p1, p2, -a, -h)
        blds.sort(key=prio)

        footprints = []
        placed_props = []
        placed_count = 0
        tiny_count = 0
        recs = []
        chunks_total = 0

        for idx, bld in enumerate(blds):
            nm = (bld.get("name") or "").lower()
            bt = (bld.get("building_type") or "").lower()
            area_true = float(bld.get("_true_area") or bld.get("area_m2") or 0.0)
            # Bespoke Kapelle Friedhof Nordost
            if "kapelle" in nm:
                rec = add_kapelle_friedhof(sc, bld, bounds)
                if rec is not None:
                    placed_count += 1
                    chunks_total += 1
                    r_fp = math.sqrt(max(20.0, rec["area"]) / math.pi)
                    footprints.append((rec["cx"], rec["cz"], r_fp))
                    recs.append(rec)
                continue

            # Recovered tiny garages/sheds (< 22 m2): lean 2.80-2.95 m capped with steel doors
            if is_tiny_shed(bld, area_true):
                if len(sc.mesh.verts) > BCAP + 2600:
                    continue
                rec = build_tiny_shed(sc, bld, bounds, idx, block_key=key)
                if rec is not None:
                    placed_count += 1
                    chunks_total += 1
                    tiny_count += 1
                    r_fp = math.sqrt(max(2.0, rec["area"]) / math.pi)
                    footprints.append((rec["cx"], rec["cz"], r_fp))
                    recs.append(rec)
                continue

            cur_verts = len(sc.mesh.verts)
            if cur_verts > BCAP + M_NONE:
                mode = "none"
            elif cur_verts > BCAP - M_SLIM:
                mode = "ultra"
            elif cur_verts > BCAP - BLOCK_M_FULL.get(key, M_FULL):
                mode = "slim"
            else:
                mode = "full"

            chunks = slice_long_polygon(bld, bounds, step=22.0 if area_true > 1500 else 24.0)
            if bt in ("garages", "garage") and len(chunks) > 4:
                chunks = chunks[:4]
            for ci, chunk in enumerate(chunks):
                if len(sc.mesh.verts) > BCAP + 1500 and mode == "none":
                    break
                rec = build_one_footprint(sc, bld, chunk, bounds, idx * 10 + ci, mode=mode, block_key=key)
                if rec is not None:
                    placed_count += 1
                    chunks_total += 1
                    r_fp = math.sqrt(max(12.0, rec["area"]) / math.pi)
                    footprints.append((rec["cx"], rec["cz"], r_fp))
                    recs.append(rec)

        bld_verts = len(sc.mesh.verts)
        print(f"  [{cfg['id']}] buildings+roofs: {placed_count} parts ({len(blds)} source blds, {tiny_count} recovered tiny), verts={bld_verts}, tris={sc.mesh.triangle_count()}")

        sanitize_collision_boxes(sc)

        n_trees = add_block_details(sc, gt, key, bounds, footprints, placed_trees, placed_props, recs)
        sanitize_collision_boxes(sc)
        print(f"  [{cfg['id']}] after details: verts={len(sc.mesh.verts)}, tris={sc.mesh.triangle_count()}, leaves_trees={n_trees}, trees_total={len(sc.tree_instances)}")

        glb_path = os.path.join(OUT_DIR, f"{cfg['id']}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{cfg['id']}_manifest.json")
        ok, rep = sc.build_and_verify(glb_path, max_mib=BUILD_GLB_MAX_MIB, out_manifest_json=manifest_path, raise_on_fail=False)
        size_mib = os.path.getsize(glb_path) / 1048576.0 if os.path.exists(glb_path) else 0.0
        print(f"[{cfg['id']}] build_ok={ok} size={size_mib:.3f} MiB parts={chunks_total} "
              f"trees={len(sc.tree_instances)} tris={sc.mesh.triangle_count()} "
              f"errs={str(rep.get('errors', []))[:260]}")
        if not ok:
            print(f"  mapkit details: { {k: rep.get(k) for k in ('road_hits', 'road_hit_details', 'max_levitation_m', 'wavy_curb_ok', 'wheel_sink_m', 'size_mib') if k in rep} }")
        scene_specs.append({
            "scene": sc,
            "id": cfg["id"],
            "name": cfg["name"],
            "glb": glb_path,
            "report": rep if isinstance(rep, dict) else {},
            "extra_masks": cfg["masks"],
        })
        summary[key] = {
            "ok": bool(ok),
            "size_mib": round(size_mib, 3),
            "source_buildings": len(blds),
            "built_parts": chunks_total,
            "tiny_recovered": tiny_count,
            "verts": len(sc.mesh.verts),
            "trees": len(sc.tree_instances),
            "errors": list(rep.get("errors", []))[:5] if isinstance(rep, dict) else [],
        }

    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=[])
    print(f"[KS-080] register_sector_scenes: { {k: v for k, v in res.items() if k != 'registered'} }")

    os.makedirs(os.path.join(SDIR, "build"), exist_ok=True)
    with open(os.path.join(SDIR, "build", "build_summary.json"), "w", encoding="utf-8") as f:
        json.dump({"blocks": summary, "register_ids": res.get("registered")}, f, indent=2)
    print("DONE KS-080 Cycle 5 build.")


if __name__ == "__main__":
    build_sector()
