#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz18.py -- High-precision 1:1 Microzone MZ-18 (Altenbauna Inner NW streets,
wx in [785, 920], wz in [-665, -515], center 51.257808, 9.413232).

Builds 4 wave-free granite-kerb + warm-grey paver footpath ribbons strictly
following the extracted FSB road edges (fsb_kerb + 0.030..0.035 m bounded
QP-profile, max curvature <= 0.015 1/m), 5 detailed Hessian houses/garage
(recessed THA7WindowAtlasDE windows, dormers, tiled pitched roofs, thin
0.16 m concrete balcony slabs with slender galvanized picket railings,
recessed entry portals, ribbed GarageDoorSteelDE garage doors, chimneys,
eave gutters), flush cobble/paver walkways and driveway aprons, sandstone
garden retaining walls, pure leaf-card grounded alpha-MASK hedges (zero opaque cores),
streetlamps, carriageway-verge StVO signs, and native tree_instances
(prefix mz18_tree_*). Strictly 0 baked 3D trees, 0 Cyrillic, 0 street cars.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_18/build_mz18.py
"""

import json
import math
import os
import random
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
for _p in (BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene
from mapkit.terrain_math import (
    sample_ground_y,
    sample_road_or_ground_y_safe,
    footprint_min_ground_y,
    is_asphalt,
)
from mapkit.architecture import (
    _face_pt,
    _emit_face_quad,
    _emit_face_box,
    _emit_face_entry_portal,
)
from mapkit.streets import _emit_oriented_curb_strip, _add_vertical_cap, snap_polyline_to_asphalt_edge


def _emit_depth_quad(scene, fr, u_a, y_a, y_b, d_outer, d_inner, mat_name, facing_u_sign=1.0):
    """Emit a vertical depth reveal quad at fixed u."""
    pa = scene.to_local(*_face_pt(fr, u_a, y_a, d_outer))
    pb = scene.to_local(*_face_pt(fr, u_a, y_b, d_outer))
    pc = scene.to_local(*_face_pt(fr, u_a, y_b, d_inner))
    pd = scene.to_local(*_face_pt(fr, u_a, y_a, d_inner))
    e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
    e2 = (pd[0] - pa[0], pd[1] - pa[1], pd[2] - pa[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    tx, ty = fr["ux"], -fr["uz"]
    if nx * tx * facing_u_sign + ny * ty * facing_u_sign >= 0.0:
        pl = (pa, pb, pc, pd)
    else:
        pl = (pa, pd, pc, pb)
    d_uv = abs(d_outer - d_inner) / scene.mesh.uv_meters
    h_uv = abs(y_b - y_a) / scene.mesh.uv_meters
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                        uvs=[(0, 0), (h_uv, 0), (h_uv, d_uv), (0, d_uv)], smooth=False)


def _emit_hdepth_quad(scene, fr, u_a, u_b, y_c, d_outer, d_inner, mat_name, facing_y_sign=1.0):
    """Emit a horizontal depth reveal/lintel/sill quad at fixed y."""
    p0 = scene.to_local(*_face_pt(fr, u_a, y_c, d_outer))
    p1 = scene.to_local(*_face_pt(fr, u_b, y_c, d_outer))
    p2 = scene.to_local(*_face_pt(fr, u_b, y_c, d_inner))
    p3 = scene.to_local(*_face_pt(fr, u_a, y_c, d_inner))
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nz * facing_y_sign >= 0.0:
        pl = (p0, p1, p2, p3)
    else:
        pl = (p0, p3, p2, p1)
    w_uv = abs(u_b - u_a) / scene.mesh.uv_meters
    d_uv = abs(d_outer - d_inner) / scene.mesh.uv_meters
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                        uvs=[(0, 0), (w_uv, 0), (w_uv, d_uv), (0, d_uv)], smooth=False)

TILES = [(401, 398), (402, 398), (401, 399), (402, 399)]
ANCHOR_XZ = (852.5, -590.0)
RADIUS = 160.0
BBOX = (785.0, 920.0, -665.0, -515.0)
CENTER_LAT = 51.257808
CENTER_LON = 9.413232

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz18_altenbauna_nw.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz18_manifest.json")
CHAINS_JSON = os.path.join(BASE_DIR, "mz18_curb_chains.json")

MZ18_TELEMETRY = {
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "walkways": [],
    "hedges": [],
}

# Material keys registered below
CURB_MAT = "BordsteinGranitDE"
PAVER_MAT = "paver_warm_de"
COBBLE_MAT = "cobble_cool_de"


# ==============================================================================
# 0. Generic world-space polygon / box helpers (correct outward normals)
# ==============================================================================

def _emit_poly(scene, w_pts, mat, uvs=None, smooth=False, up=True, out_w=None):
    """Emit an n-gon from world (wx, wy, wz) points with consistent orientation.

    up=True  -> orient normal to have positive world Y (up).
    out_w=(vx,vy,vz) -> orient normal to face along world direction out_w.
    """
    loc = [scene.to_local(*p) for p in w_pts]
    n = len(loc)
    if n < 3:
        return
    e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
    e2 = (loc[2][0] - loc[0][0], loc[2][1] - loc[0][1], loc[2][2] - loc[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    # local Z is world up; local (x, y, z) = (wx-ax, -(wz-az), wy-ay)
    if up:
        ok = nz >= 0.0
    else:
        ox, oy, oz = out_w
        lox, loy, loz = ox, -oz, oy
        ok = (nx * lox + ny * loy + nz * loz) >= 0.0
    if not ok:
        loc = [loc[0]] + loc[:0:-1]
        if uvs is not None:
            uvs = [uvs[0]] + uvs[:0:-1]
    if uvs is None:
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)][:n]
        if len(uvs) < n:
            uvs = [(0.0, 0.0)] * n
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def add_box_world(scene, x0, x1, y0, y1, z0, z1, side_mat, top_mat=None, grads=None):
    """Axis-aligned grounded box with outward side faces + top cap (no bottom)."""
    top_mat = top_mat or side_mat
    if x1 < x0:
        x0, x1 = x1, x0
    if z1 < z0:
        z0, z1 = z1, z0
    if y1 < y0:
        y0, y1 = y1, y0
    w = x1 - x0
    d = z1 - z0
    h = y1 - y0
    uv_m = 2.0
    # sides
    _emit_poly(scene, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], side_mat,
               uvs=[(0, 0), (w / uv_m, 0), (w / uv_m, h / uv_m), (0, h / uv_m)], up=False, out_w=(0, 0, -1))
    _emit_poly(scene, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], side_mat,
               uvs=[(0, 0), (w / uv_m, 0), (w / uv_m, h / uv_m), (0, h / uv_m)], up=False, out_w=(0, 0, 1))
    _emit_poly(scene, [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], side_mat,
               uvs=[(0, 0), (d / uv_m, 0), (d / uv_m, h / uv_m), (0, h / uv_m)], up=False, out_w=(-1, 0, 0))
    _emit_poly(scene, [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], side_mat,
               uvs=[(0, 0), (d / uv_m, 0), (d / uv_m, h / uv_m), (0, h / uv_m)], up=False, out_w=(1, 0, 0))
    # top
    _emit_poly(scene, [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], top_mat,
               uvs=[(0, 0), (w / uv_m, 0), (w / uv_m, d / uv_m), (0, d / uv_m)], up=True)


# ==============================================================================
# 1. Anti-wave Curb + Footpath with bounded 12-14 cm German curb profile
# ==============================================================================

def _qp_bounded_profile(s, lo, hi, iters=60000):
    """Bounded curvature-minimizing QP profile: min sum (d2y/ds2)^2 s.t. lo<=y<=hi."""
    s = np.asarray(s, dtype=np.float64)
    lo = np.asarray(lo, dtype=np.float64)
    hi = np.asarray(hi, dtype=np.float64)
    n = len(s)
    ds = np.diff(s)
    a = ds[1:]
    b = ds[:-1]
    den = 0.5 * (a + b)
    c1 = 2.0 / (den * a)
    c2 = 2.0 / (den * b)
    y = np.clip(0.5 * (lo + hi), lo, hi)
    for _ in range(int(iters)):
        d2 = c1 * (y[2:] - y[1:-1]) - c2 * (y[1:-1] - y[:-2])
        g = np.zeros(n)
        diag = np.zeros(n)
        g[1:-1] += -2.0 * (c1 + c2) * d2
        g[2:] += 2.0 * c1 * d2
        g[:-2] += 2.0 * c2 * d2
        diag[1:-1] += 2.0 * (c1 + c2) ** 2
        diag[2:] += 2.0 * c1 ** 2
        diag[:-2] += 2.0 * c2 ** 2
        diag = np.maximum(diag, 1e-12)
        yn = y - 0.7 * g / diag
        yn[1:-1] = np.clip(yn[1:-1], lo[1:-1], hi[1:-1])
        yn[0] = lo[0]
        yn[-1] = lo[-1]
        if float(np.max(np.abs(yn - y))) < 2e-5:
            y = yn
            break
        y = yn
    return y


def add_smooth_curb_and_footpath(
    scene, pts_xz, side=+1, foot_w=1.35, curb_w=0.16,
    paver=PAVER_MAT, style="BordsteinGranitDE", clear=0.030, cap=0.035, name="curb",
):
    """Build a wave-free real 3D beveled German Hochbordstein granite kerb +
    warm-grey paver footpath ribbon along pts_xz (MAP-01, MAP-07).

    - Dedicated BordsteinGranitDE PBR texture with strict metric (s_along, z_up) UVs:
      1.0 m stone joints read crisply on riser, 3 cm chamfer bevel and flat 15 cm top.
    - Bounded QP profile: y_top strictly in [raw_fsb+0.030, raw_fsb+0.035]
      (clears .fsb GM_SIDEWALK by +0.030..+0.035 m, eliminating Z-fighting).
    - Road-side buried skirt down to road level -0.25 m; outer footpath skirt
      buried into lower yards so there is never a floating ribbon edge.
    """
    p_xz = np.asarray(pts_xz, dtype=np.float64)
    p_xz[:, 0] = np.clip(p_xz[:, 0], BBOX[0] + 0.15, BBOX[1] - 0.15)
    p_xz[:, 1] = np.clip(p_xz[:, 1], BBOX[2] + 0.15, BBOX[3] - 0.15)
    n = len(p_xz)
    if n < 2:
        raise ValueError(f"Curb {name} requires at least 2 points")

    # Snap dense kerb centerline stations directly onto the live GM_ASPHALT
    # boundary (8 mm outside mat==0) so our single granite Hochbordstein
    # encapsulates the native FSB kerb line with zero parallel second curb.
    snapped, _ = snap_polyline_to_asphalt_edge(
        scene.fsb, [(float(x), float(z)) for x, z in p_xz],
        side=float(side), target_gap=0.008, search_max=2.0, smooth_sigma_m=2.2,
    )
    # Drop near-duplicate consecutive stations so arc-length spacing stays > 5 cm
    dedup = [snapped[0]]
    for q in snapped[1:]:
        if math.hypot(q[0] - dedup[-1][0], q[1] - dedup[-1][1]) > 0.05:
            dedup.append(q)
    if len(dedup) < len(snapped) and math.hypot(snapped[-1][0] - dedup[-1][0], snapped[-1][1] - dedup[-1][1]) > 0.02:
        dedup[-1] = snapped[-1]
    p_xz = np.asarray(dedup, dtype=np.float64)
    n = len(p_xz)

    normals = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = float(p_xz[i1, 0] - p_xz[i0, 0])
        tz = float(p_xz[i1, 1] - p_xz[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        normals.append((-tz / tl, tx / tl, tx / tl, tz / tl))

    sgn = 1.0 if float(side) >= 0.0 else -1.0
    s = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(p_xz[:, 0]), np.diff(p_xz[:, 1])))])
    raw_fsb = np.zeros(n)
    outer_min = np.zeros(n)
    road_near = np.zeros(n)
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz, tx, tz = normals[i]
        nx_s, nz_s = nx * sgn, nz * sgn
        vals = []
        for d in (0.0, 0.04, 0.09, 0.16):
            for st in (-0.15, 0.0, 0.15):
                px = wx + nx_s * d + tx * st
                pz = wz + nz_s * d + tz * st
                vals.append(float(scene.fsb.surface_y(px, pz, mode="max_ground")))
        raw_fsb[i] = max(vals)
        try:
            rx = wx - nx_s * 0.14
            rz = wz - nz_s * 0.14
            road_near[i] = float(scene.fsb.surface_y(rx, rz, mode="road"))
        except Exception:
            road_near[i] = raw_fsb[i]
        ov = []
        for st in (-0.30, 0.0, 0.30):
            px = wx + nx_s * foot_w + tx * st
            pz = wz + nz_s * foot_w + tz * st
            ov.append(float(sample_ground_y(scene.fsb, px, pz)))
        outer_min[i] = min(ov)

    # Strict clearance band above raw FSB sidewalk (zero Z-fighting, bounded <= cap).
    lo = raw_fsb + float(clear)
    hi = raw_fsb + float(cap)
    lo_q = raw_fsb + float(clear) + 0.002
    hi_q = raw_fsb + float(cap) - 0.002
    y_top = _qp_bounded_profile(s, lo_q, hi_q, iters=60000)
    y_top = np.clip(y_top, lo, hi)
    max_curv_fine = float(np.max(np.abs(2.0 * np.diff(np.diff(y_top) / np.maximum(np.diff(s), 1e-4)) / (np.diff(s)[1:] + np.diff(s)[:-1])))) if n >= 3 else 0.0
    nbin = max(2, int(math.ceil(float(s[-1]) / 1.0)))
    bu = np.linspace(0.0, float(s[-1]), nbin)
    by = np.interp(bu, s, y_top)
    bd1 = np.diff(by) / np.maximum(np.diff(bu), 1e-4)
    bd2 = 2.0 * np.diff(bd1) / (np.diff(bu)[1:] + np.diff(bu)[:-1]) if len(bd1) >= 2 else np.array([0.0])
    max_curv_1m = float(np.max(np.abs(bd2)))
    max_step_1m = float(np.max(np.abs(np.diff(by))))
    min_gap = float(np.min(y_top - raw_fsb))
    max_gap = float(np.max(y_top - raw_fsb))

    scene.curb_profiles.append({
        "kind": "curb_sidewalk",
        "max_curv": max_curv_fine,
        "max_curv_allowed": 0.015,
        "pts_xz": p_xz,
        "y_road": road_near,
        "y_top": y_top,
    })
    MZ18_TELEMETRY["kerb_profiles"].append({
        "name": name,
        "n_pts": int(n),
        "length_m": round(float(s[-1]), 2),
        "max_curv_fine": round(max_curv_fine, 5),
        "max_curv_1m": round(max_curv_1m, 5),
        "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4),
        "max_gap_vs_fsb_kerb_m": round(max_gap, 4),
    })

    sgn = 1.0 if float(side) >= 0.0 else -1.0
    assert max_curv_1m <= 0.015 and max_curv_fine <= 0.015, f"Wavy curb {name}: curv={max_curv_1m}"
    assert max_step_1m <= 0.04, f"Wavy curb {name}: step={max_step_1m}"
    assert min_gap >= 0.0295, f"Curb {name} below fsb_sidewalk+0.0295: {min_gap}"
    assert max_gap <= 0.0355, f"Curb {name} above cap: {max_gap}"

    # Real 3D beveled Hochbordstein profile
    bev = min(0.03, float(curb_w) * 0.25)
    n_side = [(normals[i][0] * sgn, normals[i][1] * sgn) for i in range(n)]
    n_road = [(-normals[i][0] * sgn, -normals[i][1] * sgn) for i in range(n)]
    in_top = [(float(p_xz[i, 0]), float(y_top[i]) - bev, float(p_xz[i, 1])) for i in range(n)]
    in_bot = []
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        yb = min(float(road_near[i]) - 0.30, float(y_top[i]) - 0.42)
        in_bot.append((wx, yb, wz))
    bev_top = [(float(p_xz[i, 0]) + n_side[i][0] * bev, float(y_top[i]),
                float(p_xz[i, 1]) + n_side[i][1] * bev) for i in range(n)]
    top_out = [(float(p_xz[i, 0]) + n_side[i][0] * curb_w, float(y_top[i]),
                float(p_xz[i, 1]) + n_side[i][1] * curb_w) for i in range(n)]
    sw_out = [(float(p_xz[i, 0]) + n_side[i][0] * foot_w, float(y_top[i]) + 0.008,
               float(p_xz[i, 1]) + n_side[i][1] * foot_w) for i in range(n)]
    sw_bot = []
    for i in range(n):
        yb = min(float(raw_fsb[i]) - 0.25, float(outer_min[i]) - 0.14)
        sw_bot.append((sw_out[i][0], yb, sw_out[i][2]))

    # Road-side buried skirt + 3 cm 45-deg chamfer bevel + flat 15 cm granite top
    _emit_oriented_curb_strip(scene, in_bot, in_top, style, n_road, uv_s=1.0, v_from_z=True)
    _emit_oriented_curb_strip(scene, in_top, bev_top, style, n_road, uv_s=1.0, v_from_z=True)
    _emit_oriented_curb_strip(scene, bev_top, top_out, style, n_road, uv_s=1.0, v_from_z=False)

    # Footpath paver strip (strictly above FSB) + buried outer skirt
    _emit_oriented_curb_strip(scene, top_out, sw_out, paver, n_side,
                              uv_s=float(scene.mesh.uv_meters), v_from_z=False)
    _emit_oriented_curb_strip(scene, sw_bot, sw_out, paver, n_side,
                              uv_s=float(scene.mesh.uv_meters), v_from_z=True)

    # Closed end caps
    _add_vertical_cap(scene, top_out[0], sw_out[0], in_bot[0], sw_bot[0],
                      (-(p_xz[1, 0] - p_xz[0, 0]), -(p_xz[1, 1] - p_xz[0, 1])), style)
    _add_vertical_cap(scene, top_out[-1], sw_out[-1], in_bot[-1], sw_bot[-1],
                      (p_xz[-1, 0] - p_xz[-2, 0], p_xz[-1, 1] - p_xz[-2, 1]), style)

    return {"pts_xz": p_xz, "y_top": y_top, "normals": normals, "s": s, "raw_fsb": raw_fsb}


# ==============================================================================
# 2. Retaining Wall (sandstone blocks, grounded skirt, collider)
# ==============================================================================

def add_retaining_wall(scene, pts_xz, thickness=0.34, top_offset=0.24, min_height=0.75,
                       mat="stone_wall_de", cap_mat="granite_de", name="retaining_wall",
                       coping_overhang=0.045, coping_t=0.075):
    """Build grounded sandstone retaining wall along world polyline with
    overhanging beveled granite coping slab (zero floating parts)."""
    for i in range(len(pts_xz) - 1):
        x0, z0 = float(pts_xz[i][0]), float(pts_xz[i][1])
        x1, z1 = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.5:
            continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L
        nx, nz = -dz, dx
        hw = 0.5 * thickness
        gmin = 1e9
        gmax = -1e9
        for k in range(7):
            t = k / 6.0
            px = x0 + (x1 - x0) * t
            pz = z0 + (z1 - z0) * t
            for s in (-hw, 0.0, hw):
                g = sample_ground_y(scene.fsb, px + nx * s, pz + nz * s)
                gmin = min(gmin, g)
                gmax = max(gmax, g)
        y_base = gmin - 0.35
        y_top = max(gmax + top_offset, gmin + min_height)
        cap_t = min(float(coping_t), max(0.04, 0.35 * (y_top - y_base)))
        y_shaft = y_top - cap_t
        mid_x, mid_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        corners = [
            (x0 + nx * hw, z0 + nz * hw),
            (x1 + nx * hw, z1 + nz * hw),
            (x1 - nx * hw, z1 - nz * hw),
            (x0 - nx * hw, z0 - nz * hw),
        ]
        if any(is_asphalt(scene.fsb, cx, cz) for cx, cz in corners + [(mid_x, mid_z)]):
            continue
        # clamp corners inside bbox
        corners = [(min(max(cx, BBOX[0] + 0.05), BBOX[1] - 0.05),
                    min(max(cz, BBOX[2] + 0.05), BBOX[3] - 0.05)) for cx, cz in corners]
        uv_m = 2.0
        h_uv = (y_shaft - y_base) / uv_m
        l_uv = L / uv_m
        # sandstone shaft sides (from buried skirt up to underside of coping)
        _emit_poly(scene, [(corners[0][0], y_base, corners[0][1]), (corners[1][0], y_base, corners[1][1]),
                           (corners[1][0], y_shaft, corners[1][1]), (corners[0][0], y_shaft, corners[0][1])],
                   mat, uvs=[(0, 0), (l_uv, 0), (l_uv, h_uv), (0, h_uv)], up=False, out_w=(nx, 0, nz))
        _emit_poly(scene, [(corners[3][0], y_base, corners[3][1]), (corners[2][0], y_base, corners[2][1]),
                           (corners[2][0], y_shaft, corners[2][1]), (corners[3][0], y_shaft, corners[3][1])],
                   mat, uvs=[(0, 0), (l_uv, 0), (l_uv, h_uv), (0, h_uv)], up=False, out_w=(-nx, 0, -nz))
        _emit_poly(scene, [(corners[0][0], y_base, corners[0][1]), (corners[3][0], y_base, corners[3][1]),
                           (corners[3][0], y_shaft, corners[3][1]), (corners[0][0], y_shaft, corners[0][1])],
                   mat, uvs=[(0, 0), (thickness / uv_m, 0), (thickness / uv_m, h_uv), (0, h_uv)],
                   up=False, out_w=(-dx, 0, -dz))
        _emit_poly(scene, [(corners[1][0], y_base, corners[1][1]), (corners[2][0], y_base, corners[2][1]),
                           (corners[2][0], y_shaft, corners[2][1]), (corners[1][0], y_shaft, corners[1][1])],
                   mat, uvs=[(0, 0), (thickness / uv_m, 0), (thickness / uv_m, h_uv), (0, h_uv)],
                   up=False, out_w=(dx, 0, dz))
        # overhanging beveled granite coping slab (4 sides + top)
        ov = float(coping_overhang)
        c_hw = hw + ov
        cc = [
            (x0 + nx * c_hw, z0 + nz * c_hw),
            (x1 + nx * c_hw, z1 + nz * c_hw),
            (x1 - nx * c_hw, z1 - nz * c_hw),
            (x0 - nx * c_hw, z0 - nz * c_hw),
        ]
        cc = [(min(max(cx, BBOX[0] + 0.02), BBOX[1] - 0.02),
               min(max(cz, BBOX[2] + 0.02), BBOX[3] - 0.02)) for cx, cz in cc]
        cap_uv_h = cap_t / uv_m
        cap_uv_w = (thickness + 2.0 * ov) / uv_m
        # coping side faces (mat cap_mat)
        _emit_poly(scene, [(cc[0][0], y_shaft, cc[0][1]), (cc[1][0], y_shaft, cc[1][1]),
                           (cc[1][0], y_top - 0.012, cc[1][1]), (cc[0][0], y_top - 0.012, cc[0][1])],
                   cap_mat, uvs=[(0, 0), (l_uv, 0), (l_uv, cap_uv_h), (0, cap_uv_h)], up=False, out_w=(nx, 0, nz))
        _emit_poly(scene, [(cc[3][0], y_shaft, cc[3][1]), (cc[2][0], y_shaft, cc[2][1]),
                           (cc[2][0], y_top - 0.012, cc[2][1]), (cc[3][0], y_top - 0.012, cc[3][1])],
                   cap_mat, uvs=[(0, 0), (l_uv, 0), (l_uv, cap_uv_h), (0, cap_uv_h)], up=False, out_w=(-nx, 0, -nz))
        _emit_poly(scene, [(cc[0][0], y_shaft, cc[0][1]), (cc[3][0], y_shaft, cc[3][1]),
                           (cc[3][0], y_top - 0.012, cc[3][1]), (cc[0][0], y_top - 0.012, cc[0][1])],
                   cap_mat, uvs=[(0, 0), (cap_uv_w, 0), (cap_uv_w, cap_uv_h), (0, cap_uv_h)],
                   up=False, out_w=(-dx, 0, -dz))
        _emit_poly(scene, [(cc[1][0], y_shaft, cc[1][1]), (cc[2][0], y_shaft, cc[2][1]),
                           (cc[2][0], y_top - 0.012, cc[2][1]), (cc[1][0], y_top - 0.012, cc[1][1])],
                   cap_mat, uvs=[(0, 0), (cap_uv_w, 0), (cap_uv_w, cap_uv_h), (0, cap_uv_h)],
                   up=False, out_w=(dx, 0, dz))
        # top beveled coping cap
        _emit_poly(scene, [(cc[0][0], y_top - 0.012, cc[0][1]), (cc[1][0], y_top - 0.012, cc[1][1]),
                           (cc[2][0], y_top - 0.012, cc[2][1]), (cc[3][0], y_top - 0.012, cc[3][1])],
                   cap_mat, uvs=[(0, 0), (l_uv, 0), (l_uv, cap_uv_w), (0, cap_uv_w)], up=True)
        # collision box if 3x3 grid clear of asphalt
        ok_box = True
        for su in (-0.45, 0.0, 0.45):
            for sv in (-0.45, 0.0, 0.45):
                sx = mid_x + su * L * dx - sv * thickness * dz
                sz = mid_z + su * L * dz + sv * thickness * dx
                if is_asphalt(scene.fsb, sx, sz):
                    ok_box = False
                    break
            if not ok_box:
                break
        if ok_box:
            # OBB yaw convention: yaw=0 runs along +X, yaw=90 along +Z (atan2(dz, dx))
            yaw_deg = math.degrees(math.atan2(dz, dx))
            if yaw_deg < -45.0:
                yaw_deg += 180.0
            scene.register_collision_box(
                f"{scene.name}_{name}_{i:02d}", "wall", mid_x, mid_z, L, thickness,
                yaw_deg, gmin, y_top - gmin,
            )


def add_corner_pillar(scene, cx, cz, size=0.46, height_above=0.98, mat="stone_wall_de",
                      cap_mat="granite_de", name="pillar", register_collider=True):
    """Grounded square sandstone corner pillar with beveled granite cap slab."""
    cx, cz = float(cx), float(cz)
    hs = 0.5 * size
    gmin = 1e9
    gmax = -1e9
    for sx in (-hs, 0.0, hs):
        for sz in (-hs, 0.0, hs):
            px = min(max(cx + sx, BBOX[0] + 0.05), BBOX[1] - 0.05)
            pz = min(max(cz + sz, BBOX[2] + 0.05), BBOX[3] - 0.05)
            if is_asphalt(scene.fsb, px, pz):
                return None
            g = sample_ground_y(scene.fsb, px, pz)
            gmin = min(gmin, g)
            gmax = max(gmax, g)
    y_base = gmin - 0.35
    y_top = max(gmax + float(height_above), gmin + float(height_above) + 0.20)
    cap_t = 0.085
    y_shaft = y_top - cap_t
    # sandstone shaft block
    add_box_world(scene, cx - hs, cx + hs, y_base, y_shaft, cz - hs, cz + hs, side_mat=mat, top_mat=mat)
    # overhanging granite cap slab + beveled frustum crown
    cap_ov = 0.045
    y_cap_bot = y_shaft
    y_cap_top = y_top - 0.018
    cap_x0 = cx - hs - cap_ov
    cap_x1 = cx + hs + cap_ov
    cap_z0 = cz - hs - cap_ov
    cap_z1 = cz + hs + cap_ov
    add_box_world(scene, cap_x0, cap_x1, y_cap_bot, y_cap_top, cap_z0, cap_z1,
                  side_mat=cap_mat, top_mat=cap_mat)
    inx0, inx1 = cap_x0 + 0.020, cap_x1 - 0.020
    inz0, inz1 = cap_z0 + 0.020, cap_z1 - 0.020
    _emit_poly(scene, [(cap_x0, y_cap_top, cap_z0), (cap_x1, y_cap_top, cap_z0),
                       (inx1, y_top, inz0), (inx0, y_top, inz0)],
               cap_mat, up=False, out_w=(0, 0, -1))
    _emit_poly(scene, [(cap_x0, y_cap_top, cap_z1), (cap_x1, y_cap_top, cap_z1),
                       (inx1, y_top, inz1), (inx0, y_top, inz1)],
               cap_mat, up=False, out_w=(0, 0, 1))
    _emit_poly(scene, [(cap_x0, y_cap_top, cap_z0), (cap_x0, y_cap_top, cap_z1),
                       (inx0, y_top, inz1), (inx0, y_top, inz0)],
               cap_mat, up=False, out_w=(-1, 0, 0))
    _emit_poly(scene, [(cap_x1, y_cap_top, cap_z0), (cap_x1, y_cap_top, cap_z1),
                       (inx1, y_top, inz1), (inx1, y_top, inz0)],
               cap_mat, up=False, out_w=(1, 0, 0))
    _emit_poly(scene, [(inx0, y_top, inz0), (inx1, y_top, inz0),
                       (inx1, y_top, inz1), (inx0, y_top, inz1)],
               cap_mat, up=True)
    if register_collider:
        scene.register_collision_box(
            f"{scene.name}_{name}", "wall", cx, cz, size + 2.0 * cap_ov, size + 2.0 * cap_ov,
            0.0, gmin, y_top - gmin,
        )
    return (cx, cz, y_top)


# ==============================================================================
# 3. Flush Cobble / Paver Aprons (strictly <= +0.022 m above FSB, off asphalt)
# ==============================================================================

def add_flush_apron(scene, rect_xz, mat=COBBLE_MAT, grid_step=1.6, name="apron", lift=0.020):
    """Flush subdivided apron clamped strictly to FSB surface + lift (off asphalt)."""
    x0, x1, z0, z1 = [float(v) for v in rect_xz]
    x0, x1 = max(x0, BBOX[0] + 0.05), min(x1, BBOX[1] - 0.05)
    z0, z1 = max(z0, BBOX[2] + 0.05), min(z1, BBOX[3] - 0.05)
    nx = max(2, int(math.ceil((x1 - x0) / grid_step)))
    nz = max(2, int(math.ceil((z1 - z0) / grid_step)))
    pts = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        row = []
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz
            if is_asphalt(scene.fsb, x, z):
                raise RuntimeError(f"Apron {name} overlaps live asphalt at ({x:.2f},{z:.2f})")
            gy = sample_road_or_ground_y_safe(scene.fsb, x, z)
            row.append((x, gy + float(lift), z))
        pts.append(row)

    inv_uv = 1.0 / scene.mesh.uv_meters
    max_above = 0.0
    for i in range(nx):
        for j in range(nz):
            p00, p10 = pts[i][j], pts[i + 1][j]
            p11, p01 = pts[i + 1][j + 1], pts[i][j + 1]
            if is_asphalt(scene.fsb, 0.5 * (p00[0] + p11[0]), 0.5 * (p00[2] + p11[2])):
                raise RuntimeError(f"Apron {name} cell overlaps live asphalt at cell ({i},{j})")
            l00 = scene.to_local(*p00); l10 = scene.to_local(*p10)
            l11 = scene.to_local(*p11); l01 = scene.to_local(*p01)
            uvs = [
                (p00[0] * inv_uv, p00[2] * inv_uv),
                (p10[0] * inv_uv, p10[2] * inv_uv),
                (p11[0] * inv_uv, p11[2] * inv_uv),
                (p01[0] * inv_uv, p01[2] * inv_uv),
            ]
            e1x, e1y = l10[0] - l00[0], l10[1] - l00[1]
            e2x, e2y = l01[0] - l00[0], l01[1] - l00[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l10, l11, l01)], mat, uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l01, l11, l10)], mat,
                                    uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)
            max_above = max(max_above, float(lift))
    scene.parking_surfaces.append({
        "uaabb": [x0, x1, z0, z1],
        "max_above_fsb_m": round(max_above, 4),
        "bays": 0,
        "samples": [],
        "ag_apron": True,
    })
    MZ18_TELEMETRY["walkways"].append({"name": name, "rect": [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)],
                                       "mat": mat, "max_above_fsb_m": round(max_above, 4)})


def add_4bay_courtyard_driveway(scene, name="Drive4Bay_courtyard"):
    """Flush courtyard driveway infill connecting the legacy 4-bay garage
    courtyard pads and the service-lane asphalt edge with a lowered granite
    curb-cut (Absenkung) and zero jagged terrain steps.

    - Warm-grey paver apron fills the ground gap between the legacy courtyard
      polygons/curb line and the service lane, clipped at the west foot of the
      raised FSB sidewalk/bank terrace so the paver grid never samples the
      steep bank jump.
    - Slim cobble_cool_de ramp strip covers the remaining bank transition to
      the curb-cut inner edge along the north section; every vertex strictly
      off live GM_ASPHALT (mat==0) and <= raw FSB ground + 0.022 m.
    - Granite curb-cut top bevel slopes from apron level flush to the road edge
      at <= +0.022 m above local FSB ground with buried -0.26/-0.30 m skirts.
    """
    lift = 0.020
    dz = 0.30
    npaver = 12
    nramp = 5
    z_rows = list(np.arange(-571.40, -553.20 + 1e-6, dz))
    if abs(z_rows[-1] - (-553.20)) > 0.06:
        z_rows.append(-553.20)
    else:
        z_rows[-1] = -553.20
    z_seam = -568.45
    z_rows.append(z_seam)
    z_rows = sorted(set(round(float(z), 4) for z in z_rows))

    # Neighbouring erlenbach pad triangles (world XZ + Y planes) for tuck-under:
    # CourtyardAsphaltDE (2 tris) + CourtyardPaversDE (3 tris).
    erl_tris = [
        ((857.25, 207.03, -566.83), (845.89, 207.09, -571.96), (843.91, 207.06, -567.59)),
        ((857.25, 207.03, -566.83), (843.91, 207.06, -567.59), (855.27, 206.96, -562.46)),
        ((863.00, 206.91, -558.51), (855.75, 206.96, -561.79), (853.66, 206.88, -557.15)),
        ((863.00, 206.91, -558.51), (853.66, 206.88, -557.15), (860.91, 206.84, -553.87)),
        ((837.30, 206.87, -556.55), (842.52, 207.03, -565.66), (838.14, 207.03, -568.17)),
    ]

    def erl_top(x, z):
        best = None
        for a, b, c in erl_tris:
            x0, y0, z0 = a
            x1, y1, z1 = b
            x2, y2, z2 = c
            den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
            if abs(den) < 1e-9:
                continue
            w0 = ((z1 - z2) * (x - x2) + (x2 - x1) * (z - z2)) / den
            w1 = ((z2 - z0) * (x - x2) + (x0 - x2) * (z - z2)) / den
            w2 = 1.0 - w0 - w1
            if w0 >= -0.01 and w1 >= -0.01 and w2 >= -0.01:
                y = w0 * y0 + w1 * y1 + w2 * y2
                if best is None or y > best:
                    best = y
        return best

    def x_left_of(z):
        if z <= -567.30:
            return 843.85 + 0.4508 * (-567.30 - z)
        if z <= -562.23:
            return 843.85 + 2.2169 * (z + 567.30) + 0.03
        if z <= -557.36:
            return 855.09 - 0.4517 * (z + 562.23) + 0.03
        return 852.89 + 0.03

    def xe_of(z):
        # Scan east from x=848 for the first live GM_ASPHALT (mat==0) station
        for k in range(0, 2800):
            x = 848.0 + k * 0.01
            if is_asphalt(scene.fsb, x, z):
                return x
        return None

    def fsb_mats_at(x, z):
        cx = int(math.floor(x / scene.fsb.cell_size))
        cz = int(math.floor(z / scene.fsb.cell_size))
        mats = set()
        for tid in scene.fsb.grid.get((cx, cz), ()):
            ym = scene.fsb._bary_tri_y(scene.fsb.tris[tid], x, z)
            if ym is not None:
                mats.add(int(scene.fsb.tri_mats[tid]))
        return mats

    def x_foot_of(z, xl):
        # First eastward point where FSB ground rises above the yard or hits
        # raised GM_SIDEWALK/GM_KERB (mat 7/8), plus the live asphalt guard.
        yard_g = float(sample_ground_y(scene.fsb, xl + 0.4, z))
        yard_h = float(scene.fsb.hgt_at(xl + 0.4, z))
        xe = xe_of(z) or 866.0
        x = max(xl + 0.5, 848.0)
        while x < xe - 0.10:
            g = float(sample_ground_y(scene.fsb, x, z))
            h = float(scene.fsb.hgt_at(x, z))
            ms = fsb_mats_at(x, z)
            if (is_asphalt(scene.fsb, x, z) or (g - yard_g) > 0.05
                    or (h - yard_h) > 0.035 or (7 in ms) or (8 in ms)):
                return max(xl + 0.25, x - 0.05)
            x += 0.05
        return xe - 0.20

    rows = []
    for z in z_rows:
        z = float(z)
        xe = xe_of(z)
        if xe is None:
            continue
        xl = x_left_of(z)
        xi = xe - 0.185
        xr_road = xe - 0.012
        xf = x_foot_of(z, xl)
        xr_p = max(xl + 0.25, min(xf - 0.04, xi - 0.06))
        if xr_p - xl < 0.3:
            continue
        rows.append((z, xl, xr_p, xi, xr_road, xe))

    if len(rows) < 2:
        return

    grid_p, grid_r = [], []
    max_above = 0.0
    for (z, xl, xr_p, xi, xr_road, xe) in rows:
        row = []
        for j in range(npaver + 1):
            t = j / float(npaver)
            x = xl + (xr_p - xl) * t
            if is_asphalt(scene.fsb, x, z):
                x = xr_p
            gy = float(sample_ground_y(scene.fsb, x, z))
            y = gy + lift
            ey = erl_top(x, z)
            if ey is not None:
                y = min(y, ey - 0.045)
            row.append((x, y, z, gy))
            max_above = max(max_above, y - gy)
        grid_p.append(row)
        if z >= z_seam - 1e-6:
            edge = row[-1]
            # Tucked column 4 cm under the paver edge, then exact paver edge
            # and ramp columns across the FSB bank to the curb-cut inner edge.
            g0 = float(sample_ground_y(scene.fsb, xr_p - 0.04, z))
            y0 = min(g0 + lift - 0.006, float(edge[1]) - 0.006)
            rr = [(xr_p - 0.04, y0, z, g0)]
            for k in range(nramp + 1):
                t = k / float(nramp)
                x = xr_p + (xi - xr_p) * t
                if x > xr_road:
                    x = xr_road
                if is_asphalt(scene.fsb, x, z):
                    x = min(x, xi)
                gy = float(sample_ground_y(scene.fsb, x, z))
                y = gy + lift
                rr.append((x, y, z, gy))
                max_above = max(max_above, y - gy)
            grid_r.append(rr)
        else:
            grid_r.append(None)

    inv_uv = 1.0 / scene.mesh.uv_meters

    def emit_grid(grid, mat):
        for r in range(len(grid) - 1):
            if grid[r] is None or grid[r + 1] is None:
                continue
            n = len(grid[r])
            for j in range(n - 1):
                p00 = grid[r][j]
                p10 = grid[r][j + 1]
                p11 = grid[r + 1][j + 1]
                p01 = grid[r + 1][j]
                cx = 0.25 * (p00[0] + p10[0] + p11[0] + p01[0])
                cz = 0.25 * (p00[2] + p10[2] + p11[2] + p01[2])
                if is_asphalt(scene.fsb, cx, cz):
                    continue
                w_pts = [(p[0], p[1], p[2]) for p in (p00, p10, p11, p01)]
                lpts = [scene.to_local(*p) for p in w_pts]
                uvs = [(p[0] * inv_uv, p[2] * inv_uv) for p in w_pts]
                e1x, e1y = lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1]
                e2x, e2y = lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1]
                if e1x * e2y - e1y * e2x >= 0.0:
                    pl = (lpts[0], lpts[1], lpts[2], lpts[3])
                    uv = [uvs[0], uvs[1], uvs[2], uvs[3]]
                else:
                    pl = (lpts[0], lpts[3], lpts[2], lpts[1])
                    uv = [uvs[0], uvs[3], uvs[2], uvs[1]]
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat, uvs=uv, smooth=True)

    emit_grid(grid_p, PAVER_MAT)
    emit_grid(grid_r, COBBLE_MAT)

    # Lowered granite curb-cut (Absenkung) along xe(z) for the north section.
    cw = 0.185
    c_in_t, c_road_t, c_in_b, c_road_b = [], [], [], []
    curb_rows = [ri for ri, r in enumerate(rows) if r[0] >= z_seam - 1e-6]
    for ri in curb_rows:
        z, xl, xr_p, xi, xr_road, xe = rows[ri]
        y_ap = float(grid_r[ri][-1][1])
        gxr = float(sample_ground_y(scene.fsb, xr_road, z))
        ry = float(scene.fsb.surface_y(xr_road + 0.10, z, mode="road"))
        gy_in = float(sample_ground_y(scene.fsb, xi, z))
        y_in = min(y_ap + 0.001, gy_in + 0.020)
        y_in = max(y_in, gy_in + 0.010)
        y_out = max(ry + 0.017, min(gxr + 0.020, y_ap + 0.002))
        y_out = max(y_out, ry + 0.008)
        y_out = min(y_out, gxr + 0.021)
        max_above = max(max_above, y_in - gy_in)
        max_above = max(max_above, y_out - gxr)
        c_in_t.append((xi, y_in, z))
        c_road_t.append((xr_road, y_out, z))
        c_in_b.append((xi, min(y_ap - 0.26, gy_in - 0.30), z))
        c_road_b.append((xr_road, ry - 0.30, z))
    if len(c_in_t) >= 2:
        _emit_oriented_curb_strip(scene, c_in_t, c_road_t, CURB_MAT,
                                  [(0.0, 0.0)] * len(c_in_t), uv_s=1.0, v_from_z=False)
        _emit_oriented_curb_strip(scene, c_in_b, c_in_t, CURB_MAT,
                                  [(-1.0, 0.0)] * len(c_in_t), uv_s=1.0, v_from_z=True)
        _emit_oriented_curb_strip(scene, c_road_b, c_road_t, CURB_MAT,
                                  [(1.0, 0.0)] * len(c_in_t), uv_s=1.0, v_from_z=True)
        _add_vertical_cap(scene, c_in_t[0], c_road_t[0], c_in_b[0], c_road_b[0],
                          (0.0, -1.0), CURB_MAT)
        _add_vertical_cap(scene, c_in_t[-1], c_road_t[-1], c_in_b[-1], c_road_b[-1],
                          (0.0, 1.0), CURB_MAT)

    xs_all = ([p[0] for row in grid_p for p in row]
              + [p[0] for row in grid_r if row for p in row]
              + [p[0] for p in c_in_t] + [p[0] for p in c_road_t])
    zs_all = [p[2] for row in grid_p for p in row]
    scene.parking_surfaces.append({
        "uaabb": [min(xs_all) - 0.05, max(xs_all) + 0.05, min(zs_all) - 0.1, max(zs_all) + 0.1],
        "max_above_fsb_m": round(max_above, 4),
        "bays": 0,
        "samples": [],
        "ag_apron": True,
    })
    MZ18_TELEMETRY["walkways"].append({
        "name": name,
        "rect": [round(min(xs_all), 2), round(max(xs_all), 2), round(min(zs_all), 2), round(max(zs_all), 2)],
        "mat": PAVER_MAT, "max_above_fsb_m": round(max_above, 4),
    })
    return grid_p


def add_front_stoop(scene, x_outer, z_c, width=1.50, y_upper=207.19, y_lower=206.99, name="stoop"):
    """Two-step grounded entry stoop bridging the raised footpath outer edge
    (x_outer, y_upper) down to the lower yard walkway (y_lower).
    Both steps extend solidly below local terrain (-0.26 m) so zero floating slabs."""
    z0, z1 = z_c - 0.5 * width, z_c + 0.5 * width
    yb = 1e9
    for xx in (x_outer - 0.15, x_outer + 0.25, x_outer + 0.65, x_outer + 1.0, x_outer + 1.25):
        for zz in (z0, z_c, z1):
            yb = min(yb, float(sample_ground_y(scene.fsb, xx, zz)))
    yb -= 0.26
    # Upper step overlaps 10 cm beneath the footpath outer edge (zero gap, no Z-fight)
    add_box_world(scene, x_outer - 0.22, x_outer + 0.48, yb, float(y_upper), z0, z1,
                  side_mat="granite_de", top_mat="granite_de")
    # Lower step continues to the walkway start (which overlaps 20 cm beneath it)
    add_box_world(scene, x_outer + 0.48, x_outer + 1.25, yb, float(y_lower), z0, z1,
                  side_mat="granite_de", top_mat="granite_de")
    MZ18_TELEMETRY["walkways"].append({"name": name, "type": "stoop",
                                       "rect": [round(x_outer - 0.22, 2), round(x_outer + 1.25, 2), round(z0, 2), round(z1, 2)]})


# ==============================================================================
# 4. Hessian Detail Helpers (chimney, gutters, doors, garage, dormer)
# ==============================================================================

def add_chimney(scene, bld, cx, cz, width=0.62, depth=0.50, above_ridge=1.05, mat="brick_red_de"):
    """Tiled-roof ridge chimney with granite cap slab and twin clay flue pots."""
    y_eave = bld.eave_y
    y_ridge = y_eave + bld.roof_h
    y_bot = y_ridge - 0.65
    y_top = y_ridge + above_ridge
    hw, hd = 0.5 * width, 0.5 * depth
    bx0, bx1 = cx - hw, cx + hw
    bz0, bz1 = cz - hd, cz + hd
    # shaft sides
    add_box_world(scene, bx0, bx1, y_bot, y_top, bz0, bz1, side_mat=mat, top_mat=mat)
    # granite cap slab overhanging 6 cm
    cap_t = 0.08
    add_box_world(scene, bx0 - 0.06, bx1 + 0.06, y_top, y_top + cap_t, bz0 - 0.06, bz1 + 0.06,
                  side_mat="granite_de", top_mat="granite_de")
    # twin clay flue pots
    for ox in (-0.14, 0.14):
        c_loc = scene.to_local(cx + ox, y_top + cap_t, cz)
        scene.mesh.add_cylinder_world(c_loc[0], c_loc[1], c_loc[2], c_loc[2] + 0.42, 0.095,
                                      "roof_clay_de", segs=10, cap_top=True)
    MZ18_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney",
                                                  "pos": [round(cx, 1), round(cz, 1)]})


def add_compact_gutter(scene, bld, faces=("S", "N"), mat="GalvSteelDE"):
    """Eave gutter trough + slender 4-sided 3D corner downspouts with bracket clamps
    and clean roof-drainage elbow transitions (grounded -0.30 m below terrain)."""
    y_g = bld.eave_y - 0.16
    over = 0.39
    for fn in faces:
        fr = bld.faces.get(fn)
        if fr is None:
            continue
        L = fr["L"]
        _emit_face_quad(scene, fr, 0.08, L - 0.08, y_g - 0.085, y_g + 0.02, over, mat)
        _emit_hdepth_quad(scene, fr, 0.08, L - 0.08, y_g + 0.02, over - 0.11, over, mat, facing_y_sign=+1.0)
        y_dp_bot = bld.ground_y_min - 0.30
        for frac in (0.035, 0.965):
            u_dp = L * frac
            u_lo = min(max(u_dp - 0.036, 0.055), L - 0.127)
            u_hi = u_lo + 0.072
            # Outlet elbow under gutter trough
            _emit_face_box(scene, fr, u_lo - 0.008, u_hi + 0.008, y_g - 0.155, y_g + 0.025,
                           over - 0.095, over + 0.012, mat)
            # Two galvanized/dark bracket clamps fixing downspout to facade (anchored to wall d=0.0)
            clamp_ys = [yb for yb in (y_g - 1.15, bld.plinth_top_y + 0.32)
                        if y_dp_bot + 0.25 < yb < y_g - 0.25]
            # 4-sided grounded vertical downspout shaft split at clamp rings so clamp
            # vertices share y/u with shaft vertices (welded, zero detached components)
            shaft_ys = [y_dp_bot]
            for yb in clamp_ys:
                shaft_ys.extend((yb - 0.028, yb + 0.028))
            shaft_ys.append(y_g - 0.13)
            for ya, yz in zip(shaft_ys[:-1], shaft_ys[1:]):
                if yz - ya > 0.004:
                    _emit_face_box(scene, fr, u_lo, u_hi, ya, yz, 0.055, 0.115, mat)
            for yb in clamp_ys:
                _emit_face_box(scene, fr, max(0.03, u_lo - 0.014), min(L - 0.03, u_hi + 0.014),
                               yb - 0.028, yb + 0.028, 0.0, 0.125, "DarkMetalFrameDE")


def add_corner_quoins(scene, bld, mat="concrete_conc", w=0.15, proud=0.058):
    """Crisp grounded plinth corner quoin pilasters on all 4 corners of a building."""
    y_bot = bld.ground_y_min - 0.35
    y_top = bld.plinth_top_y + 0.065
    for fn in ("S", "N", "E", "W"):
        fr = bld.faces.get(fn)
        if fr is None:
            continue
        L = fr["L"]
        _emit_face_box(scene, fr, 0.0, min(w, 0.5 * L), y_bot, y_top, 0.0, proud, mat)
        _emit_face_box(scene, fr, max(L - w, 0.5 * L), L, y_bot, y_top, 0.0, proud, mat)


def compact_window_recessed(
    scene, frame, u_center, y_bot, width, height,
    recess=0.10, style="casement_de", frame_mat="WhiteFrameDE",
    glass_mat="THA7WindowAtlasDE", railing=False, wall_mat="plaster_cream_de",
):
    """Compact 3D recessed German window (recessed THA7 pane, reveals, frame, sill, mullions)."""
    if width < 0.15 or height < 0.15:
        return
    u0, u1 = u_center - 0.5 * width, u_center + 0.5 * width
    y0, y1 = y_bot, y_bot + height
    rec = float(recess)
    fw = 0.062
    fd0, fd1 = -0.03, 0.03

    # 1) Recessed dark reflective glass pane (THA7WindowAtlasDE)
    _emit_face_quad(scene, frame, u0 + 0.015, u1 - 0.015, y0 + 0.015, y1 - 0.015, -rec,
                    glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    # 2) 4 inward reveal jambs
    _emit_depth_quad(scene, frame, u0, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(scene, frame, u1, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y1, 0.0, -rec, wall_mat, facing_y_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y0, 0.0, -rec, wall_mat, facing_y_sign=+1.0)
    # 3) Outer 3D frame strips
    _emit_face_quad(scene, frame, u0, u0 + fw, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u1 - fw, u1, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y1 - fw, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0, y0 + fw, fd1, frame_mat)
    # 4) Style mullions / transoms
    if style == "curtain_wall":
        nm = max(2, int(round((width - 2 * fw) / 1.25)))
        for k in range(1, nm):
            um = u0 + fw + (width - 2 * fw) * k / nm
            _emit_face_quad(scene, frame, um - 0.022, um + 0.022, y0 + fw, y1 - fw, fd1, frame_mat)
        for frac in (0.36, 0.68):
            yt = y0 + height * frac
            _emit_face_quad(scene, frame, u0 + fw, u1 - fw, yt - 0.020, yt + 0.020, fd1, frame_mat)
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0 + fw, y0 + min(0.38, height * 0.22), -rec + 0.012, "SpandrelPanelDE")
    elif style == "ribbon":
        nm = max(2, int(round((width - 2 * fw) / 1.45)))
        for k in range(1, nm):
            um = u0 + fw + (width - 2 * fw) * k / nm
            _emit_face_quad(scene, frame, um - 0.022, um + 0.022, y0 + fw, y1 - fw, fd1, frame_mat)
        ym = 0.5 * (y0 + y1)
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, ym - 0.020, ym + 0.020, fd1, frame_mat)
    else:
        _emit_face_quad(scene, frame, u_center - 0.022, u_center + 0.022, y0 + fw, y1 - fw, fd1, frame_mat)
        if height > 1.38:
            y_tr = y0 + height * 0.77
            _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y_tr - 0.018, y_tr + 0.018, fd1, frame_mat)
    # 5) Projecting sill (top shelf + front lip)
    sill_out = 0.13
    p_a = scene.to_local(*_face_pt(frame, u0 - 0.055, y0 + 0.015, 0.0))
    p_b = scene.to_local(*_face_pt(frame, u1 + 0.055, y0 + 0.015, 0.0))
    p_c = scene.to_local(*_face_pt(frame, u1 + 0.055, y0 + 0.015, sill_out))
    p_d = scene.to_local(*_face_pt(frame, u0 - 0.055, y0 + 0.015, sill_out))
    e1x, e1y = p_b[0] - p_a[0], p_b[1] - p_a[1]
    e2x, e2y = p_d[0] - p_a[0], p_d[1] - p_a[1]
    pts_sill = (p_a, p_b, p_c, p_d) if (e1x * e2y - e1y * e2x) >= 0.0 else (p_a, p_d, p_c, p_b)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_sill], frame_mat,
                        uvs=[(0, 0), (width / scene.mesh.uv_meters, 0),
                             (width / scene.mesh.uv_meters, 0.12), (0, 0.12)], smooth=False)
    _emit_face_quad(scene, frame, u0 - 0.055, u1 + 0.055, y0 - 0.04, y0 + 0.015, 0.05, frame_mat)
    if railing:
        _emit_face_quad(scene, frame, u0 + 0.05, u1 - 0.05, y0 + 0.86, y0 + 0.92, 0.04, "GalvSteelDE")
        for frac in (0.25, 0.5, 0.75):
            um = u0 + width * frac
            _emit_face_quad(scene, frame, um - 0.02, um + 0.02, y0, y0 + 0.88, 0.04, "GalvSteelDE")


def compact_emit_stairwell_bay(self, fr, cfg):
    """Compact stairwell glass bay with recessed THA7WindowAtlasDE and slim frames."""
    sc = self.scene
    u0 = max(0.25, cfg["center_u"] - cfg["width"] * 0.5)
    u1 = min(fr["L"] - 0.25, cfg["center_u"] + cfg["width"] * 0.5)
    w = u1 - u0
    uc = 0.5 * (u0 + u1)
    y0 = self.plinth_top_y
    y1 = self.eave_y
    top_y = y1 + self.roof_h * 0.65 if self.roof in ("gable", "hip") else y1 + 0.45
    fmat = cfg["frame_mat"]
    cols, rows = cfg["grid"]
    rec = 0.12

    _emit_face_quad(sc, fr, u0 + 0.04, u1 - 0.04, y0 + 0.05, y1 - 0.04, -rec, "THA7WindowAtlasDE")
    for fl in range(self.floors):
        ly = y0 + fl * self.floor_h
        _emit_face_quad(sc, fr, u0 + 0.06, u1 - 0.06, ly + 0.05, ly + 0.22, -rec + 0.015, "plinth_dark_de")
    _emit_depth_quad(sc, fr, u0, y0, y1, 0.0, -rec, self.wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, u1, y0, y1, 0.0, -rec, self.wall_mat, facing_u_sign=-1.0)
    for c in range(1, cols):
        um = u0 + w * c / cols
        _emit_face_quad(sc, fr, um - 0.035, um + 0.035, y0, y1, 0.03, fmat)
    for r in range(1, rows + 1):
        yr = y0 + (y1 - y0) * r / (rows + 1)
        _emit_face_quad(sc, fr, u0, u1, yr - 0.032, yr + 0.032, 0.03, fmat)
    _emit_face_quad(sc, fr, u0, u0 + 0.07, y0, y1, 0.035, fmat)
    _emit_face_quad(sc, fr, u1 - 0.07, u1, y0, y1, 0.035, fmat)
    if cfg["top"] == "semicircular_arch":
        r_arch = w * 0.5
        n_arc = 8
        for k in range(n_arc):
            a0 = math.pi * k / n_arc
            a1 = math.pi * (k + 1) / n_arc
            p_in0 = sc.to_local(*_face_pt(fr, uc + math.cos(a0) * (r_arch - 0.06), y1 + math.sin(a0) * (r_arch - 0.06), -rec + 0.01))
            p_in1 = sc.to_local(*_face_pt(fr, uc + math.cos(a1) * (r_arch - 0.06), y1 + math.sin(a1) * (r_arch - 0.06), -rec + 0.01))
            p_ctr = sc.to_local(*_face_pt(fr, uc, y1, -rec + 0.01))
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_ctr, p_in1, p_in0)], "THA7WindowAtlasDE",
                             uvs=[(0.5, 0.5), (0.9, 0.5), (0.5, 0.9)], smooth=False)
            _emit_face_quad(sc, fr, uc + math.cos(a1) * r_arch, uc + math.cos(a0) * r_arch,
                            y1 + math.sin(a1) * r_arch, y1 + math.sin(a0) * r_arch, 0.05, fmat)
        if top_y > y1 + r_arch + 0.05:
            _emit_face_quad(sc, fr, u0, u1, y1 + r_arch, top_y, 0.02, self.wall_mat)
    elif cfg["top"] == "gable":
        apex_h = min(1.4, w * 0.42)
        p_l = sc.to_local(*_face_pt(fr, u0, y1, 0.03))
        p_r = sc.to_local(*_face_pt(fr, u1, y1, 0.03))
        p_m = sc.to_local(*_face_pt(fr, uc, y1 + apex_h, 0.03))
        uv_m = float(sc.mesh.uv_meters)
        u_r = w / uv_m
        u_m = 0.5 * u_r
        v_m = apex_h / uv_m
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_l, p_r, p_m)], self.wall_mat,
                         uvs=[(0.0, 0.0), (u_r, 0.0), (u_m, v_m)], smooth=False)
    else:
        _emit_face_quad(sc, fr, u0, u1, y1, top_y, 0.04, fmat)
        _emit_face_quad(sc, fr, u0 - 0.02, u1 + 0.02, top_y, top_y + 0.06, 0.06, "granite_de")


def compact_emit_balcony_door_and_slab(self, fr, uc, dy0, ww, dh, cfg):
    """Realistic German residential balcony: 0.16 m concrete slab + slender picket rail."""
    sc = self.scene
    fmat = cfg["frame_mat"]
    door_w = min(0.92, ww * 0.58)
    compact_window_recessed(sc, fr, uc, dy0, door_w, dh, recess=0.10, style="casement_de",
                            frame_mat=fmat, wall_mat=self.wall_mat)
    flank_w = (ww - door_w) * 0.5 - 0.06
    if flank_w > 0.16:
        compact_window_recessed(sc, fr, uc - door_w * 0.5 - 0.06 - flank_w * 0.5, dy0, flank_w, dh,
                                recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)
        compact_window_recessed(sc, fr, uc + door_w * 0.5 + 0.06 + flank_w * 0.5, dy0, flank_w, dh,
                                recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)

    depth = float(cfg["depth"])
    slab_w = ww + 0.50
    slab_u0 = max(0.06, uc - slab_w * 0.5)
    slab_u1 = min(fr["L"] - 0.06, uc + slab_w * 0.5)
    floor_y = dy0 - 0.04
    slab_mat = "concrete_conc"
    slab_t = 0.16

    # Thin 0.16 m structural balcony slab (closed box)
    _emit_face_box(sc, fr, slab_u0, slab_u1, floor_y - slab_t, floor_y, 0.0, depth, slab_mat)

    ph = float(cfg["parapet_h"])
    y_rb = floor_y
    y_rt = floor_y + ph
    rmat = "GalvSteelDE"
    # Top handrail + bottom rail along outer edge (slender)
    _emit_face_box(sc, fr, slab_u0, slab_u1, y_rt - 0.035, y_rt, depth - 0.04, depth, rmat)
    _emit_face_box(sc, fr, slab_u0, slab_u1, y_rb + 0.10, y_rb + 0.13, depth - 0.03, depth - 0.01, rmat)
    # Vertical pickets (0.026 m wide, 0.17 m spacing)
    nb = max(5, int((slab_u1 - slab_u0) / 0.17))
    for k in range(nb + 1):
        ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
        _emit_face_box(sc, fr, ub - 0.013, ub + 0.013, y_rb, y_rt, depth - 0.03, depth - 0.01, rmat)
    # Side railings (left/right)
    for su in (slab_u0, slab_u1 - 0.028):
        _emit_face_box(sc, fr, su, su + 0.028, y_rt - 0.035, y_rt, 0.0, depth, rmat)
        for frac in (0.33, 0.66, 0.98):
            dd = depth * frac
            _emit_face_box(sc, fr, su, su + 0.028, y_rb, y_rt, dd - 0.013, dd + 0.013, rmat)
    # flowers="none": no floating leaf-card components


def install_compact_architecture():
    import mapkit.architecture as mk_arch
    from mapkit.architecture import BuildingHandle
    mk_arch._emit_window_recessed = compact_window_recessed
    BuildingHandle._emit_stairwell_bay = compact_emit_stairwell_bay
    BuildingHandle._emit_balcony_door_and_slab = compact_emit_balcony_door_and_slab


def add_recessed_entry_door(scene, bld, face, center_u, width=1.05, height=2.22,
                            frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de",
                            with_canopy=True):
    """Proud visible 3D German Haustuer portal (MAP-03): granite surround +0.11 m,
    dark door leaf +0.042 m proud of wall plane, raised panels, aluminum kickplate,
    stainless pull handle, frosted glass sidelight, grounded granite steps & Vordach
    with crisp slate fascia trim / drip edge and clean corbel brackets."""
    _emit_face_entry_portal(
        scene, bld, face, center_u=center_u, width=width, height=height,
        frame_mat=frame_mat, door_mat=door_mat, with_canopy=with_canopy,
        portal_mat="granite_de",
    )
    if with_canopy:
        fr = bld._resolve_face(face)
        u_c = float(center_u)
        u0, u1 = u_c - 0.5 * float(width), u_c + 0.5 * float(width)
        y1 = bld.plinth_top_y + float(height)
        # Clean slate fascia + drip-edge lip wrapping the cantilevered Vordach canopy
        _emit_face_box(scene, fr, u0 - 0.265, u1 + 0.265, y1 + 0.188, y1 + 0.296,
                       0.945, 0.985, "DarkMetalFrameDE")
        _emit_face_box(scene, fr, u0 - 0.265, u0 - 0.238, y1 + 0.188, y1 + 0.296,
                       0.02, 0.95, "DarkMetalFrameDE")
        _emit_face_box(scene, fr, u1 + 0.238, u1 + 0.265, y1 + 0.188, y1 + 0.296,
                       0.02, 0.95, "DarkMetalFrameDE")
        # Crisp granite threshold apron strip bridging step to portal recess
        _emit_face_box(scene, fr, u0 - 0.10, u1 + 0.10, bld.plinth_top_y - 0.10,
                       bld.plinth_top_y + 0.035, 0.26, 0.34, "granite_de")
    MZ18_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "entry_portal",
                                                  "face": face, "u": round(float(center_u), 2)})


def add_garage_door_visible(scene, bld, face, center_u, width=2.55, height=2.15):
    """Visible ribbed steel sectional garage door (GarageDoorSteelDE) with concrete surround."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    # Concrete surround jambs + lintel
    for su0, su1 in ((u0 - 0.14, u0), (u1, u1 + 0.14)):
        _emit_face_box(scene, fr, su0, su1, y0 - 0.05, y1 + 0.14, 0.0, 0.09, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.16, u1 + 0.16, y1, y1 + 0.17, 0.0, 0.10, "concrete_conc")
    # Door panel just proud of wall plane (visible) + 4 steel section ribs
    dw = 0.032
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, y0, y1 - 0.02, dw, "GarageDoorSteelDE")
    for k in range(1, 4):
        yr = y0 + height * k / 4.0
        _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, yr - 0.03, yr + 0.03, dw, dw + 0.024, "GalvSteelDE")
    # Top rail and side tracks
    _emit_face_box(scene, fr, u0 + 0.02, u1 - 0.02, y1 - 0.10, y1 - 0.03, dw, dw + 0.03, "GalvSteelDE")
    MZ18_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "garage_door",
                                                  "face": face, "u": round(u_c, 2)})


def add_dormer(scene, bld, face, u_center, width=1.30, d_in=1.05, wall_h=0.68, roof_rise=0.32,
               roof_mat=None, frame_mat="WhiteFrameDE"):
    """Hessian roof dormer (Gaube) seated on the pitched roof slope of `face`."""
    fr = bld._resolve_face(face)
    roof_mat = roof_mat or bld.roof_mat
    pts = bld.footprint
    nx, nz = fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    # perpendicular depth of footprint measured inward from this wall face
    dvals = -((pts[:, 0] - p0x) * nx + (pts[:, 1] - p0z) * nz)
    depth_perp = float(np.max(dvals))
    overhang = 0.32
    y_e = bld.eave_y - 0.08
    y_r = bld.eave_y + bld.roof_h
    k_slope = (y_r - y_e) / (0.5 * depth_perp + overhang)

    def y_slope(dpos):
        return y_e + k_slope * (dpos + overhang)

    y_at_front = y_slope(d_in)
    y_base = y_at_front - 0.24
    y_top = y_at_front + wall_h
    y_ridge = y_top + roof_rise
    d_meet = max(d_in + 0.25, (y_top - y_e) / k_slope - overhang)
    d_ridge = min(0.5 * depth_perp, (y_ridge - y_e) / k_slope - overhang)
    if d_ridge < d_in + 0.25:
        d_ridge = d_in + 0.25
    w = float(width)
    u0, u1 = u_center - 0.5 * w, u_center + 0.5 * w

    def wp(u, y, dpos):
        """World point at face coord u, height y, inward distance dpos from wall plane."""
        return _face_pt(fr, u, y, -dpos)

    # Mini facade frame for the dormer front wall at inward offset d_in
    p_u0 = wp(u0, 0.0, d_in)
    mini = {
        "p0": (p_u0[0], p_u0[2]),
        "ux": fr["ux"], "uz": fr["uz"],
        "nx": fr["nx"], "nz": fr["nz"],
        "L": w, "y_base": y_base, "y_top": y_top,
    }
    win_w = w * 0.62
    win_h = min(wall_h * 0.80, wall_h - 0.06)
    win_y0 = y_at_front + 0.085
    compact_window_recessed(scene, mini, w * 0.5, win_y0, win_w, win_h, recess=0.09,
                            style="casement_de", frame_mat=frame_mat, wall_mat=bld.wall_mat)
    lw = (w - win_w) * 0.5
    _emit_face_quad(scene, mini, 0.0, lw, y_base, y_top, 0.0, bld.wall_mat)
    _emit_face_quad(scene, mini, w - lw, w, y_base, y_top, 0.0, bld.wall_mat)
    _emit_face_quad(scene, mini, lw, w - lw, y_base, win_y0, 0.0, bld.wall_mat)
    _emit_face_quad(scene, mini, lw, w - lw, win_y0 + win_h, y_top, 0.0, bld.wall_mat)

    out_w = (nx, 0.0, nz)
    # Front gable triangle
    _emit_poly(scene, [wp(u0, y_top, d_in), wp(u1, y_top, d_in), wp(u_center, y_ridge, d_in)],
               bld.wall_mat, up=False, out_w=out_w)
    # Side cheek triangles (both faces visible)
    for us in (u0, u1):
        tri = [wp(us, y_at_front - 0.12, d_in), wp(us, y_top, d_in), wp(us, y_ridge, d_ridge)]
        out_side = (fr["ux"], 0.0, fr["uz"]) if us == u0 else (-fr["ux"], 0.0, -fr["uz"])
        _emit_poly(scene, tri, bld.wall_mat, up=False, out_w=out_side)
        _emit_poly(scene, tri, bld.wall_mat, up=False, out_w=(-out_side[0], 0.0, -out_side[2]))

    # Mini pitched roof (two slopes) with small front overhang
    df = max(-0.10, d_in - 0.22)
    ext = 0.12
    for side in (-1.0, 1.0):
        ue = u0 - ext if side < 0 else u1 + ext
        quad = [
            wp(ue, y_top - 0.035, df),
            wp(u_center, y_ridge, df),
            wp(u_center, y_ridge, d_ridge + 0.06),
            wp(ue, y_top - 0.035, d_meet),
        ]
        _emit_poly(scene, quad, roof_mat, up=True)
    # Front bargeboard fascia strip
    for side in (-1.0, 1.0):
        ue = u0 - ext if side < 0 else u1 + ext
        fas = [wp(ue, y_top - 0.11, df), wp(u_center, y_ridge - 0.07, df),
               wp(u_center, y_ridge, df), wp(ue, y_top - 0.035, df)]
        _emit_poly(scene, fas, "plinth_dark_de", up=False, out_w=(nx, 0.0, nz))
    MZ18_TELEMETRY["bldg_custom_details"].append({
        "building": bld.name, "detail": "dormer", "face": face, "u": round(u_center, 2),
        "d_in": round(d_in, 2), "wall_h": round(wall_h, 2),
    })


# ==============================================================================
# 5. Dense Continuous Grounded Alpha-MASK Hedges (zero floating cards)
# ==============================================================================

def add_dense_hedge(scene, pts_xz, height=1.12, width=0.76, seed=42, spacing=0.52, name="hedge"):
    """Pure leaf-card alpha-MASK privet hedge: ZERO opaque core geometry.
    Compact 3-layer card set per station (2 exterior tangent cards + 1 cross
    blade every second station + sparse horizontal crown strip + end caps),
    every card bottom buried >= 0.10 m below the local minimum ground across
    its footprint so the QA Gate 1 levitation audit never flags a card.
    Materials: 74% BotanicalLeafMaskDE / 26% BotanicalLeafDarkDE.
    """
    rng = random.Random(int(seed))
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    samples = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg_len = math.hypot(x1 - x0, z1 - z0)
        n_st = max(1, int(math.ceil(seg_len / spacing)))
        for k in range(n_st + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n_st)
            wx = min(max(x0 + (x1 - x0) * t, BBOX[0] + 0.65), BBOX[1] - 0.65)
            wz = min(max(z0 + (z1 - z0) * t, BBOX[2] + 0.65), BBOX[3] - 0.30)
            if is_asphalt(scene.fsb, wx, wz):
                raise RuntimeError(f"Hedge {name} on asphalt at ({wx:.2f},{wz:.2f})")
            samples.append((wx, wz))
    if len(samples) < 2:
        return
    n_s = len(samples)

    def local_min_ground(px, pz, r):
        vals = [float(sample_ground_y(scene.fsb, px, pz))]
        for ox, oz in ((r, 0.0), (-r, 0.0), (0.0, r), (0.0, -r),
                       (r, r), (-r, -r), (r, -r), (-r, r)):
            qx = min(max(px + ox, BBOX[0] + 0.15), BBOX[1] - 0.15)
            qz = min(max(pz + oz, BBOX[2] + 0.15), BBOX[3] - 0.10)
            vals.append(float(sample_ground_y(scene.fsb, qx, qz)))
        return min(vals)

    def card_safe(cx, cz, ux, uz, hu):
        for sgn in (-1.0, 0.0, 1.0):
            x = cx + ux * hu * sgn
            z = cz + uz * hu * sgn
            if is_asphalt(scene.fsb, x, z):
                return False
            if not (BBOX[0] + 0.25 <= x <= BBOX[1] - 0.25 and BBOX[2] + 0.25 <= z <= BBOX[3] - 0.20):
                return False
        return True

    def emit_card(cx, cz, y_bot, y_top, ux, uz, hu, mat_name):
        # ux, uz horizontal along card; card plane vertical facing (uz, -ux) ? normal perpendicular
        p0 = (cx - ux * hu, y_bot, cz - uz * hu)
        p1 = (cx + ux * hu, y_bot, cz + uz * hu)
        p2 = (cx + ux * hu, y_top, cz + uz * hu)
        p3 = (cx - ux * hu, y_top, cz - uz * hu)
        loc = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in loc], mat_name,
                            uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)

    def pick_mat():
        return "BotanicalLeafMaskDE" if rng.random() < 0.74 else "BotanicalLeafDarkDE"

    cards = 0
    for idx, (px, pz) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        tx, tz = dx / tl, dz / tl
        nx_, nz_ = -tz, tx
        mg = local_min_ground(px, pz, 0.5 * width + 0.35)
        y_bot = mg - 0.20
        # 2 exterior tangent leaf cards (front/back faces of hedge)
        for side in (-1.0, 1.0):
            lat = side * (0.5 * width * 0.86)
            cx = px + nx_ * lat + tx * rng.uniform(-0.16, 0.16)
            cz = pz + nz_ * lat + tz * rng.uniform(-0.16, 0.16)
            y_top = mg + height * rng.uniform(0.84, 1.03)
            hu = rng.uniform(0.34, 0.46)
            yaw_j = rng.uniform(-0.30, 0.30)
            cj, sj = math.cos(yaw_j), math.sin(yaw_j)
            ux, uz = tx * cj - tz * sj, tx * sj + tz * cj
            if card_safe(cx, cz, ux, uz, hu):
                emit_card(cx, cz, y_bot, y_top, ux, uz, hu, pick_mat())
                cards += 1
        # 1 perpendicular cross-blade every 2nd station (<= 3rd layer)
        if idx % 2 == 0:
            hu2 = width * rng.uniform(0.46, 0.56)
            y_top2 = mg + height * rng.uniform(0.86, 1.00)
            if card_safe(px, pz, nx_, nz_, hu2):
                emit_card(px, pz, y_bot, y_top2, nx_, nz_, hu2, pick_mat())
                cards += 1
                # sparse horizontal crown strip every 4th station (keeps layers <= 4)
                if idx % 4 == 0:
                    c0 = (px - nx_ * hu2, y_top2, pz - nz_ * hu2)
                    c1 = (px + nx_ * hu2, y_top2, pz + nz_ * hu2)
                    c2 = (px + nx_ * hu2 * 0.72, y_top2 + 0.03, pz + nz_ * hu2 * 0.72)
                    c3 = (px - nx_ * hu2 * 0.72, y_top2 + 0.03, pz - nz_ * hu2 * 0.72)
                    loc = [scene.to_local(*p) for p in (c0, c1, c2, c3)]
                    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in loc], pick_mat(),
                                        uvs=[(0.0, 0.0), (1.0, 0.0), (0.9, 1.0), (0.1, 1.0)], smooth=False)
                    cards += 1
    # End caps across hedge width
    for end_idx, sgn_e in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz = samples[end_idx]
        i0 = max(0, end_idx - 1)
        i1 = min(n_s - 1, end_idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        tx, tz = dx / tl, dz / tl
        nx_, nz_ = -tz, tx
        cx = wx + tx * sgn_e * 0.10
        cz = wz + tz * sgn_e * 0.10
        hu = width * 0.50
        mg = local_min_ground(cx, cz, hu)
        if card_safe(cx, cz, nx_, nz_, hu):
            emit_card(cx, cz, mg - 0.20, mg + height * 0.95, nx_, nz_, hu, "BotanicalLeafMaskDE")
            cards += 1
    MZ18_TELEMETRY["hedges"].append({"name": name, "n_stations": n_s, "length_m": round((n_s - 1) * spacing, 1),
                                     "leaf_cards": cards})


# ==============================================================================
# 6. Native Tree Registration with mz18_tree_* Prefix
# ==============================================================================

def add_mz18_tree(scene, idx, pos_xz, species="linden", scale=0.75, yaw_deg=0.0, y_offset=-0.06):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        raise RuntimeError(f"Tree {idx} placed on live asphalt: ({wx}, {wz})")
    if not (BBOX[0] + 1.0 <= wx <= BBOX[1] - 1.0 and BBOX[2] + 1.0 <= wz <= BBOX[3] - 1.0):
        raise RuntimeError(f"Tree {idx} outside bbox: ({wx}, {wz})")
    tid = f"mz18_tree_{idx:02d}_{species}"
    return scene.register_tree(tid, wx, wz, species=species, scale=scale, yaw_deg=yaw_deg, y_offset=y_offset)


# ==============================================================================
# 7. Build Full MZ-18 Scene
# ==============================================================================

def build_scene():
    install_compact_architecture()
    scene = MapScene(
        name="bz_mz18_altenbauna_nw",
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    print(f"  [mz18] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")

    # Warm-grey German paver PBR (#8A8780) from rectangular_paving albedo mean
    # RGB (127.3, 108.2, 85.6) * tint (1.084, 1.248, 1.4953).
    scene.mat_bank._tex_specs["paver_warm_de"] = {
        "diff": "rectangular_paving_diff.jpg",
        "nor": "rectangular_paving_nor.jpg",
        "rough": "rectangular_paving_rough.jpg",
        "tint": (1.084, 1.248, 1.4953),
        "roughness": 0.84,
        "metallic": 0.0,
        "nor_strength": 0.75,
        "max_dim": 512,
    }
    # Warm grey granite kerb stone derived from granite_tile_02 (mean #614f41)
    scene.mat_bank._tex_specs["curb_granite_warm_de"] = {
        "diff": "granite_tile_02_diff.jpg",
        "nor": "granite_tile_02_nor.jpg",
        "rough": "granite_tile_02_rough.jpg",
        "tint": (1.25, 1.40, 1.55),
        "roughness": 0.80,
        "metallic": 0.02,
        "nor_strength": 0.70,
        "max_dim": 512,
    }

    # ------------------------------------------------------------------
    # A) Wave-free warm granite kerbs & warm-grey paver footpaths
    # ------------------------------------------------------------------
    raw_chains = json.load(open(CHAINS_JSON, "r", encoding="utf-8"))
    c0 = np.asarray(raw_chains[0], dtype=np.float64)
    c1 = np.asarray(raw_chains[1], dtype=np.float64)
    c2 = np.asarray(raw_chains[2], dtype=np.float64)
    # Split c2 at the service lane mouth (FSB has no kerb triangles around the
    # dead-end bulb; west and east mouths remain open driveways).
    c2a = c2[:112].copy()
    c2b = c2[164:].copy()
    curb_data = {}
    curb_specs = [
        ("K0_west_62941_62940_62939", c0, +1, 1.35),
        ("K1_east_3671_3670_62941", c1, +1, 1.35),
        ("K2a_east_62939_62940", c2a, +1, 1.35),
        ("K2b_north_3670_3671", c2b, +1, 1.35),
    ]
    for nm, arr, side, fw in curb_specs:
        curb_data[nm] = add_smooth_curb_and_footpath(
            scene, arr, side=side, foot_w=fw, curb_w=0.16,
            paver=PAVER_MAT, style=CURB_MAT, clear=0.030, cap=0.035, name=nm,
        )

    # ------------------------------------------------------------------
    # B) Walkways, driveway aprons and entry stoops (flush <= +0.022 m)
    # ------------------------------------------------------------------
    # H1 / H2 front walkways (flat yard 206.76) + two-step entry stoops bridging
    # the raised footpath outer edge down to the lower yard walkway.
    add_flush_apron(scene, (811.38, 814.85, -533.35, -531.85), mat="granite_de", grid_step=1.2, name="WalkH1")
    add_flush_apron(scene, (810.81, 814.85, -521.55, -520.05), mat="granite_de", grid_step=1.2, name="WalkH2")
    # Snapped footpath outer edge x ~810.33 (z=-532.4) and x ~809.76 (z=-520.7)
    add_front_stoop(scene, 810.33, -532.6, width=1.50, y_upper=207.195, y_lower=206.99, name="StoopH1")
    add_front_stoop(scene, 809.76, -520.8, width=1.50, y_upper=207.165, y_lower=206.97, name="StoopH2")

    # H3 front walkway (cobble, follows sloping yard from door x=842.0 south to boundary)
    add_flush_apron(scene, (841.30, 842.70, -519.0, -515.6), mat=COBBLE_MAT, grid_step=1.0, name="WalkH3")
    # G1 double-garage cobble driveway apron
    add_flush_apron(scene, (836.20, 847.80, -545.50, -542.90), mat=COBBLE_MAT, grid_step=1.4, name="DriveG1")
    # Paved courtyard + driveway infill connecting all 4 garage bays of the eastern
    # courtyard row to the service-lane asphalt edge with a lowered granite
    # curb-cut (Absenkung), zero grass triangles and zero parallel curbs.
    add_4bay_courtyard_driveway(scene, name="Drive4Bay_courtyard")
    # H4 front cobble forecourt apron connected to house S face
    add_flush_apron(scene, (899.20, 911.20, -523.45, -520.90), mat=COBBLE_MAT, grid_step=1.3, name="ApronH4")

    # ------------------------------------------------------------------
    # C) Sandstone Garden Retaining Walls (grounded + colliders)
    # ------------------------------------------------------------------
    # H1/H2 west front garden low walls (split around entry stoops/walkways)
    add_retaining_wall(scene, [(812.15, -536.80), (812.15, -533.65)], thickness=0.32, top_offset=0.22,
                       min_height=0.62, name="wallH1_n")
    add_retaining_wall(scene, [(812.15, -531.55), (812.15, -528.30)], thickness=0.32, top_offset=0.22,
                       min_height=0.62, name="wallH1_s")
    add_retaining_wall(scene, [(812.15, -524.80), (812.15, -522.00)], thickness=0.32, top_offset=0.22,
                       min_height=0.62, name="wallH2_n")
    add_retaining_wall(scene, [(812.15, -519.60), (812.15, -516.70)], thickness=0.32, top_offset=0.22,
                       min_height=0.62, name="wallH2_s")
    # H3 hillside garden terrace walls (N back and W side)
    add_retaining_wall(scene, [(837.10, -527.50), (846.90, -527.50)], thickness=0.42, top_offset=0.26,
                       min_height=0.95, name="wallH3_n")
    add_retaining_wall(scene, [(837.05, -527.30), (837.05, -523.40)], thickness=0.42, top_offset=0.26,
                       min_height=0.95, name="wallH3_w")
    # Corner pillars with overhanging granite cap slabs at garden-wall returns
    for pi, (pname, px, pz) in enumerate([
        ("pilH1_nW", 812.15, -536.80), ("pilH1_sS", 812.15, -533.65),
        ("pilH1_nN", 812.15, -531.55), ("pilH1_sN", 812.15, -528.30),
        ("pilH2_nS", 812.15, -524.80), ("pilH2_sS", 812.15, -522.00),
        ("pilH2_nN", 812.15, -519.60), ("pilH2_sN", 812.15, -516.70),
        ("pilH3_nw", 837.10, -527.50), ("pilH3_ne", 846.90, -527.50),
        ("pilH3_sw", 837.05, -523.40),
    ], start=1):
        add_corner_pillar(scene, px, pz, size=0.44, height_above=0.96, name=f"{pname}_{pi:02d}", register_collider=False)

    # ------------------------------------------------------------------
    # D) Five Detailed Hessian Houses / Garage
    # ------------------------------------------------------------------
    def make_house(
        name, x0, x1, z0, z1, floors, floor_h, roof, roof_mat, wall_mat, plinth_h,
        front_face, front_bays_upper, front_bays_ground, side_bays,
        door_u, chim_xy, gutter_faces=("W", "E"), stair_face=None, stair_u=None,
        stair_top="semicircular_arch", stair_w=2.2, balcony_face=None, balcony_bays=(1,),
        balcony_floors=(1,), door_canopy=True, dormers=None, side_bays_map=None,
        stair_grid=(3, 8),
    ):
        fp = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        bld = scene.add_building(
            fp, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
            wall_mat=wall_mat, plinth_h=plinth_h, mask=True, collider=True, name=name,
        )
        upper_floors = list(range(1, floors))
        if upper_floors:
            bld.add_window_grid(front_face, floors=upper_floors, bays=front_bays_upper,
                                style="casement_de", recess=0.10)
        if front_bays_ground >= 1:
            bld.add_window_grid(front_face, floors=[0], bays=front_bays_ground,
                                style="casement_de", recess=0.10)
        for fn in ("S", "N", "E", "W"):
            if fn == front_face:
                continue
            nb = (side_bays_map or {}).get(fn, side_bays)
            bld.add_window_grid(fn, floors=list(range(floors)), bays=nb,
                                style="casement_de", recess=0.10)
        if stair_face is not None:
            fr_s = bld._resolve_face(stair_face)
            su = fr_s["L"] * 0.5 if stair_u is None else stair_u
            bld.add_stairwell_bay(stair_face, center_u=su, width=stair_w, top=stair_top, grid=stair_grid)
        if balcony_face is not None:
            bld.add_balcony_stack(
                balcony_face, bay_indices=list(balcony_bays), floors=list(balcony_floors),
                depth=1.12, style="metal_picket", parapet_h=1.02, flowers="none",
            )
        add_recessed_entry_door(scene, bld, front_face, center_u=door_u, with_canopy=door_canopy)
        add_compact_gutter(scene, bld, faces=gutter_faces)
        add_corner_quoins(scene, bld, mat=bld.plinth_mat)
        if chim_xy is not None and roof in ("gable", "hip"):
            add_chimney(scene, bld, chim_xy[0], chim_xy[1])
        if dormers:
            for dcfg in dormers:
                d = dict(dcfg)
                dface = d.pop("face", front_face)
                du = d.pop("u")
                add_dormer(scene, bld, dface, du, **d)
        return bld

    # H1: 3-storey cream-plaster Hessian house, clay gable roof facing W street
    h1 = make_house(
        "mz18_h1_wohnhaus", 814.8, 821.2, -537.2, -528.0,
        floors=3, floor_h=2.92, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.78, front_face="W", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=4.6, chim_xy=(818.0, -532.3), gutter_faces=("W", "E"),
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1,),
        dormers=[dict(u=2.4, width=1.25, d_in=1.06, wall_h=0.60, roof_rise=0.30),
                 dict(u=6.9, width=1.25, d_in=1.06, wall_h=0.60, roof_rise=0.30)],
    )
    # H2: 2-storey sandstone-brick house, slate gable roof facing W street
    h2 = make_house(
        "mz18_h2_wohnhaus", 814.8, 821.2, -525.2, -516.4,
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_slate_de", wall_mat="brick_sand_de",
        plinth_h=0.20, front_face="W", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=4.4, chim_xy=(818.0, -520.6), gutter_faces=("W", "E"),
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1,),
        dormers=[dict(u=2.4, width=1.25, d_in=1.06, wall_h=0.60, roof_rise=0.30),
                 dict(u=6.6, width=1.25, d_in=1.06, wall_h=0.60, roof_rise=0.30)],
    )
    # H3: 3-storey hillside grey-plaster house on stone terrace, clay gable roof facing S
    h3 = make_house(
        "mz18_h3_hanghaus", 837.5, 846.5, -527.0, -519.0,
        floors=3, floor_h=2.92, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_grey_de",
        plinth_h=2.30, front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        side_bays_map={"N": 3},
        door_u=4.5, chim_xy=(841.2, -523.0), gutter_faces=("S", "N"),
        stair_face="E", stair_u=4.0, stair_top="flat", stair_w=2.1, stair_grid=(3, 7),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1, 2), door_canopy=True,
        dormers=[dict(face="S", u=4.5, width=1.35, d_in=1.10, wall_h=0.82, roof_rise=0.36)],
    )
    # G1: 1-storey flat-roofed double garage, two ribbed GarageDoorSteelDE doors facing S
    g1 = scene.add_building(
        [(836.0, -548.7), (848.0, -548.7), (848.0, -545.5), (836.0, -545.5)],
        floors=1, floor_h=2.55, roof="flat", roof_mat="roof_metal_de", wall_mat="plaster_grey_de",
        plinth_h=0.14, mask=True, collider=True, name="mz18_g1_garage",
    )
    add_garage_door_visible(scene, g1, "S", center_u=3.1, width=2.55, height=2.15)
    add_garage_door_visible(scene, g1, "S", center_u=8.9, width=2.55, height=2.15)
    add_corner_quoins(scene, g1, mat=g1.plinth_mat, w=0.14)
    g1.add_window_grid("N", floors=[0], bays=1, style="ribbon", recess=0.10)
    g1.add_window_grid("E", floors=[0], bays=1, style="casement_de", recess=0.10)
    g1.add_window_grid("W", floors=[0], bays=1, style="casement_de", recess=0.10)
    # Flat roof drainage / roof light kiosk on top (grounded to roof deck via box)
    add_box_world(scene, 840.0, 842.4, g1.eave_y + 0.16, g1.eave_y + 1.05, -548.2, -546.5,
                  side_mat="roof_metal_de", top_mat="GalvSteelDE")

    # H4: 3-storey warm-plaster Stadtvilla, clay hip roof with S dormers + W arched stairwell bay
    h4 = make_house(
        "mz18_h4_stadthaus", 897.5, 912.8, -533.5, -523.5,
        floors=3, floor_h=2.95, roof="hip", roof_mat="roof_clay_de", wall_mat="plaster_warm_de",
        plinth_h=0.38, front_face="S", front_bays_upper=4, front_bays_ground=4, side_bays=2,
        side_bays_map={"N": 4},
        door_u=7.8, chim_xy=(906.2, -528.5), gutter_faces=("S", "N", "E", "W"),
        stair_face="W", stair_u=5.0, stair_top="semicircular_arch", stair_w=2.2, stair_grid=(3, 8),
        balcony_face="S", balcony_bays=(2,), balcony_floors=(1, 2), door_canopy=True,
        dormers=[dict(face="S", u=5.2, width=1.30, d_in=1.15, wall_h=0.82, roof_rise=0.36),
                 dict(face="S", u=10.2, width=1.30, d_in=1.15, wall_h=0.82, roof_rise=0.36)],
    )

    # ------------------------------------------------------------------
    # E) Dense Continuous Grounded Alpha-MASK Hedges
    # ------------------------------------------------------------------
    add_dense_hedge(scene, [(813.6, -538.15), (821.2, -538.15), (822.1, -537.65)], height=1.15, width=0.76, seed=181, name="hedge_H1_back")
    add_dense_hedge(scene, [(816.4, -526.6), (821.0, -526.6)], height=1.08, width=0.72, seed=182, name="hedge_H1_H2_div")
    add_dense_hedge(scene, [(816.0, -515.95), (821.2, -515.95)], height=1.10, width=0.70, seed=183, name="hedge_H2_south")
    add_dense_hedge(scene, [(836.65, -528.35), (846.2, -528.35)], height=1.16, width=0.78, seed=184, name="hedge_H3_back")
    add_dense_hedge(scene, [(836.15, -523.6), (836.15, -527.85)], height=1.08, width=0.70, seed=185, name="hedge_H3_west")
    add_dense_hedge(scene, [(836.8, -515.98), (840.4, -515.98)], height=1.08, width=0.68, seed=186, name="hedge_H3_front_w")
    add_dense_hedge(scene, [(843.7, -515.98), (847.2, -515.98)], height=1.10, width=0.68, seed=187, name="hedge_H3_front_e")
    add_dense_hedge(scene, [(898.6, -515.98), (902.8, -515.98)], height=1.10, width=0.68, seed=188, name="hedge_H4_front_w")
    add_dense_hedge(scene, [(907.6, -515.98), (911.8, -515.98)], height=1.10, width=0.68, seed=189, name="hedge_H4_front_e")
    add_dense_hedge(scene, [(913.65, -532.8), (913.65, -523.12), (911.55, -523.12)], height=1.16, width=0.72, seed=190, name="hedge_H4_east")
    add_dense_hedge(scene, [(896.55, -532.6), (896.55, -523.12), (898.45, -523.12)], height=1.06, width=0.68, seed=191, name="hedge_H4_west")
    # Courtyard entrance mouth corner wing hedges framing the 4-bay driveway mouth
    add_dense_hedge(scene, [(860.6, -553.35), (860.6, -550.8)], height=1.06, width=0.68, seed=192, name="hedge_mouth_w")
    add_dense_hedge(scene, [(872.4, -553.35), (872.4, -550.8)], height=1.06, width=0.68, seed=193, name="hedge_mouth_e")

    # ------------------------------------------------------------------
    # F) Streetlamps (max spacing, >=11 m dedup) and StVO signs (carriageway verges only)
    # ------------------------------------------------------------------
    def chain_offset_point(chain_arr, idx, d):
        n_c = len(chain_arr)
        i0 = max(0, idx - 1)
        i1 = min(n_c - 1, idx + 1)
        tx = chain_arr[i1, 0] - chain_arr[i0, 0]
        tz = chain_arr[i1, 1] - chain_arr[i0, 1]
        tl = math.hypot(tx, tz) or 1.0
        nx_, nz_ = -tz / tl, tx / tl
        px = float(chain_arr[idx, 0]) + nx_ * d
        pz = float(chain_arr[idx, 1]) + nz_ * d
        return (round(px, 2), round(pz, 2))

    # Streetlamps positioned 2.0 m outward from the snapped kerb centerline so
    # every pole stands clear of the 1.35 m footpath ribbon (no merged ribbon
    # components and clean Gate 4 building/wall collision coverage).
    def snapped_offset_point(chain_arr, idx, d):
        sn, _ = snap_polyline_to_asphalt_edge(
            scene.fsb, [(float(x), float(z)) for x, z in chain_arr],
            side=1.0, target_gap=0.008, search_max=2.0, smooth_sigma_m=2.2,
        )
        dedup = [sn[0]]
        for q in sn[1:]:
            if math.hypot(q[0] - dedup[-1][0], q[1] - dedup[-1][1]) > 0.05:
                dedup.append(q)
        if len(dedup) < len(sn) and math.hypot(sn[-1][0] - dedup[-1][0], sn[-1][1] - dedup[-1][1]) > 0.02:
            dedup[-1] = sn[-1]
        p = np.asarray(dedup, dtype=np.float64)
        i = max(0, min(len(p) - 1, int(idx)))
        i0 = max(0, i - 1)
        i1 = min(len(p) - 1, i + 1)
        tx = float(p[i1, 0] - p[i0, 0])
        tz = float(p[i1, 1] - p[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        nx_, nz_ = -tz / tl, tx / tl
        return (round(float(p[i, 0]) + nx_ * d, 2), round(float(p[i, 1]) + nz_ * d, 2))

    lamp_pts = [
        snapped_offset_point(c2a, 28, 2.0),
        snapped_offset_point(c0, 38, 2.0),
        snapped_offset_point(c0, 120, 2.0),
        snapped_offset_point(c2b, 30, 2.0),
        snapped_offset_point(c2b, 52, 2.0),
    ]
    # verify off asphalt, inside bbox, >=11 m from each other and >9 m from MZ19 lamps
    mz19_lamps = [(866.9, -512.3), (888.4, -512.3), (909.9, -512.3)]
    for lp in lamp_pts:
        if is_asphalt(scene.fsb, lp[0], lp[1]):
            raise RuntimeError(f"Lamp on asphalt: {lp}")
        for ml in mz19_lamps:
            if math.hypot(lp[0] - ml[0], lp[1] - ml[1]) < 9.5:
                raise RuntimeError(f"Lamp too close to MZ19 lamp: {lp} vs {ml}")
        scene.add_lamp_row([lp], spacing=16.0, style="de_galv_led", min_dedup_m=11.0)

    # StVO signs ONLY on carriageway verges (adjacent to kerb/footpath strip)
    sign_specs = [
        (chain_offset_point(c0, 68, 0.55), 200.0, "Z205", 2.35),
        (chain_offset_point(c2b, 8, 0.55), 45.0, "Z283", 2.30),
        (chain_offset_point(c1, 44, 0.55), 150.0, "Z274-30", 2.30),
    ]
    for sp, yaw, code, hgt in sign_specs:
        if is_asphalt(scene.fsb, sp[0], sp[1]):
            raise RuntimeError(f"Sign on asphalt: {sp}")
        scene.add_stvo_sign(sp, yaw=yaw, code=code, height=hgt)

    # ------------------------------------------------------------------
    # G) Native Tree Instances (mz18_tree_* prefix, 0 baked 3D trees)
    # ------------------------------------------------------------------
    tree_specs = [
        ((812.9, -526.6), "linden", 0.78, 20.0),
        ((823.2, -533.5), "linden", 0.72, 110.0),
        ((849.9, -542.0), "birch", 0.78, 200.0),
        ((849.2, -516.6), "oak", 0.70, 310.0),
        ((895.8, -520.5), "linden", 0.75, 50.0),
        ((915.6, -529.5), "linden", 0.80, 160.0),
        ((907.0, -535.1), "oak", 0.86, 245.0),
        ((831.5, -517.5), "birch", 0.74, 80.0),
    ]
    for ti, (pt, sp, sc, yw) in enumerate(tree_specs, start=1):
        add_mz18_tree(scene, ti, pt, species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz18_telemetry"] = MZ18_TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-18 ALTENBAUNA INNER NW STREETS -- BUILD & HARD-GATE REPORT")
    print("=" * 78)
    print(f"  GLB path          : {OUT_GLB}")
    print(f"  Size              : {rep['size_mib']:.3f} MiB (<= 2.50 MiB, raw {rep['raw_size_mib']} MiB)")
    print(f"  Geometry          : {rep['verts']} verts | {rep['faces']} faces | {rep['tris']} tris")
    print(f"  Materials/Images  : {rep['material_count']} mats | {rep['image_count']} imgs | norm_mats={rep['normal_mats']} | alpha_mask={rep['alpha_mask_mats']}")
    print(f"  Hard Gates        : SOF2={rep['sof2_count']} | WebP={rep['webp_count']} | Draco={rep['draco_used']} | Cyrillic={rep['cyrillic']}")
    print(f"  Window/Night Rule : has_THA7={rep['has_tha7']} | THA7_rough={rep['mat_checks'].get('THA7_roughness')} | has_Spandrel={rep['has_spandrel']} | has_Garage={rep['has_garage']}")
    print(f"  Road Hits         : {rep['road_hits']} (details: {rep['road_hit_details'][:4]})")
    print(f"  Levitation        : {rep['max_levitation_m']:.4f} m (<= 0.05 m)")
    print(f"  Wavy Curb Curv    : {rep['wavy_curb_max_curv']:.5f} (pass={rep['wavy_curb_ok']})")
    print(f"  Parking/Walk flush: max_above_fsb={rep['max_parking_above_fsb_m']:.4f} m | wheel_sink={rep['wheel_sink_m']:.4f} m")
    print(f"  Lamps / Dedup     : {rep['lamp_count']} placed | min_sep={rep['min_lamp_sep_m']} m (>= 10.0 m)")
    print(f"  Masks             : {len(rep['masks'])} | Overlaps={rep['mask_overlaps']}")
    print(f"  Collision Boxes   : {len(rep['collision_boxes'])}")
    print(f"  Native Trees      : {len(rep['tree_instances'])} ({[t['id'] for t in rep['tree_instances'][:3]]}...)")
    print(f"  Kerb Profiles     : {json.dumps(MZ18_TELEMETRY['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
