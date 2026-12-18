#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz08.py -- Clean high-precision 1:1 Microzone MZ-08 (North Altenritter Str.
West curve, wx in [25, 310], wz in [-810, -675], anchor (170, -745)).

Builds authentic Hessian streetscape:
  - wave-free beveled BordsteinGranitDE granite curbs + warm-grey paver footpaths
    along all four extracted FSB tight edges (k1, k2w, k2e, k3) with bounded
    QP profile, buried skirts and terrain-matched outer cross-slope (0 cliffs,
    0 hovering edges, 0 road hits, 0 double/brown curbs);
  - flush paver/cobble walkways, forecourts and garage driveways connected to
    every entry door / garage door, strictly off live GM_ASPHALT (+0.022 m lift);
  - 10 authentic Hessian residential buildings / modern bungalow / garages /
    annex (recessed THA7WindowAtlasDE windows roughness 0.34, proud granite
    entry portals with paneled doors + frosted sidelight + grounded steps +
    canopies, visible ribbed GarageDoorSteelDE garage doors only on driveway
    linked garages, clay/slate/hip/flat roofs, gutters, downspouts, chimneys,
    curtain wall spandrel glazing on bungalow W facade);
  - pure alphaMode=MASK organic leaf-card hedges (ZERO solid HedgeCore box
    geometry, sunlit natural green botanical albedo, buried grounded edges);
  - sandstone garden retaining wall with granite coping, 4 grounded streetlamps,
    2 StVO signs, and 8 native tree_instances (prefix mz08_tree_*).
  - 24 surgical disjoint masks covering every FSB building shard in the bbox.

Strictly ASCII / English identifiers, 0 Cyrillic, 0 baked 3D trees, <= 2.50 MiB
baseline SOF0 JPEG/PNG textures.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_08/build_mz08.py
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

import baunatal_core_fsb_utils as fsu
import mapkit.verify as mk_verify
from mapkit import MapScene
from mapkit.terrain_math import (
    sample_ground_y,
    sample_road_or_ground_y_safe,
    footprint_min_ground_y,
    ground_prop_safely,
    is_asphalt,
)
from mapkit.architecture import (
    _face_pt,
    _emit_face_quad,
    _emit_face_box,
    _emit_face_entry_portal,
)
from mapkit.props import (
    _nudge_off_asphalt_xy,
    _add_oriented_box_world,
    STVO_ATLAS_UV,
)

TILES = [(400, 398)]
ANCHOR_XZ = (170.0, -745.0)
RADIUS = 170.0
BBOX = (25.0, 310.0, -810.0, -675.0)
CENTER_LAT = 51.259237
CENTER_LON = 9.403855

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz08_altenritter_nw.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz08_manifest.json")
DATA_JSON = os.path.join(BASE_DIR, "mz08_data.json")

CURB_MAT = "BordsteinGranitDE"
PAVER_MAT = "paver_warm_de"
COBBLE_MAT = "cobble_cool_de"

MZ08_TELEMETRY = {
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "walkways": [],
    "gullies": [],
    "walls": [],
    "hedges": [],
    "lamps": [],
    "signs": [],
}


# ==============================================================================
# 0. Data + polyline helpers
# ==============================================================================

def load_mz08_data():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        return json.load(f)


def _polyline_normals(pts_xz):
    p = np.asarray(pts_xz, dtype=np.float64)
    n = len(p)
    ns = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = float(p[i1, 0] - p[i0, 0])
        tz = float(p[i1, 1] - p[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        ns.append((-tz / tl, tx / tl))
    return p, ns


def offset_polyline(pts_xz, side, dist):
    p, ns = _polyline_normals(pts_xz)
    out = []
    for i in range(len(p)):
        out.append((float(p[i, 0] + ns[i][0] * side * dist),
                    float(p[i, 1] + ns[i][1] * side * dist)))
    return out


def outer_edge_z_at_pts(pts_xz, side, width_total, xq):
    """Z of offset polyline at world x=xq (sampled on actual offset vertices)."""
    out = offset_polyline(pts_xz, side, width_total)
    out = sorted(out, key=lambda q: q[0])
    if xq <= out[0][0]:
        return out[0][1]
    if xq >= out[-1][0]:
        return out[-1][1]
    for i in range(len(out) - 1):
        if out[i][0] <= xq <= out[i + 1][0]:
            den = out[i + 1][0] - out[i][0]
            t = 0.0 if den < 1e-9 else (xq - out[i][0]) / den
            return out[i][1] * (1.0 - t) + out[i + 1][1] * t
    return out[-1][1]


def rect_overlap(a, b):
    return a[0] < b[1] and a[1] > b[0] and a[2] < b[3] and a[3] > b[2]


def _emit_poly(scene, w_pts, mat, uvs=None, smooth=False, up=True, out_w=None):
    loc = [scene.to_local(*p) for p in w_pts]
    n = len(loc)
    if n < 3:
        return
    e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
    e2 = (loc[2][0] - loc[0][0], loc[2][1] - loc[0][1], loc[2][2] - loc[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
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


def add_box_world(scene, x0, x1, y0, y1, z0, z1, side_mat, top_mat=None):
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
    _emit_poly(scene, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], side_mat,
               uvs=[(0, 0), (w / uv_m, 0), (w / uv_m, h / uv_m), (0, h / uv_m)], up=False, out_w=(0, 0, -1))
    _emit_poly(scene, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], side_mat,
               uvs=[(0, 0), (w / uv_m, 0), (w / uv_m, h / uv_m), (0, h / uv_m)], up=False, out_w=(0, 0, 1))
    _emit_poly(scene, [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], side_mat,
               uvs=[(0, 0), (d / uv_m, 0), (d / uv_m, h / uv_m), (0, h / uv_m)], up=False, out_w=(-1, 0, 0))
    _emit_poly(scene, [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], side_mat,
               uvs=[(0, 0), (d / uv_m, 0), (d / uv_m, h / uv_m), (0, h / uv_m)], up=False, out_w=(1, 0, 0))
    _emit_poly(scene, [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], top_mat,
               uvs=[(0, 0), (w / uv_m, 0), (w / uv_m, d / uv_m), (0, d / uv_m)], up=True)


# ==============================================================================
# 1. Anti-wave Beveled Granite Curb + Terrain-Matched Footpath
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


def _emit_oriented_strip(scene, pts_a, pts_b, mat_name, outward_ref_xz, uv_s=1.0, v_from_z=True):
    """Metric UV strip with exact outward orientation."""
    n = len(pts_a)
    if n < 2:
        return
    sa = [0.0]
    for i in range(1, n):
        sa.append(sa[-1] + math.hypot(pts_a[i][0] - pts_a[i - 1][0], pts_a[i][2] - pts_a[i - 1][2]))
    for i in range(n - 1):
        a0 = scene.to_local(*pts_a[i])
        a1 = scene.to_local(*pts_a[i + 1])
        b0 = scene.to_local(*pts_b[i])
        b1 = scene.to_local(*pts_b[i + 1])
        u0 = sa[i] / float(uv_s)
        u1 = sa[i + 1] / float(uv_s)
        if v_from_z:
            va0 = a0[2] / float(uv_s)
            va1 = a1[2] / float(uv_s)
            vb0 = b0[2] / float(uv_s)
            vb1 = b1[2] / float(uv_s)
        else:
            va0, va1 = 0.0, 0.0
            vb0 = math.hypot(pts_b[i][0] - pts_a[i][0], pts_b[i][2] - pts_a[i][2]) / float(uv_s)
            vb1 = math.hypot(pts_b[i + 1][0] - pts_a[i + 1][0], pts_b[i + 1][2] - pts_a[i + 1][2]) / float(uv_s)
        ox = float(outward_ref_xz[i][0])
        oy = -float(outward_ref_xz[i][1])
        e1 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
        e2 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if not v_from_z:
            # horizontal / sloped top: orient normal upward
            if nz >= 0.0:
                pts = (a0, a1, b1, b0)
                uvs = [(u0, va0), (u1, va1), (u1, vb1), (u0, vb0)]
            else:
                pts = (a0, b0, b1, a1)
                uvs = [(u0, va0), (u0, vb0), (u1, vb1), (u1, va1)]
        else:
            if nx * ox + ny * oy >= 0.0:
                pts = (a0, a1, b1, b0)
                uvs = [(u0, va0), (u1, va1), (u1, vb1), (u0, vb0)]
            else:
                pts = (a0, b0, b1, a1)
                uvs = [(u0, va0), (u0, vb0), (u1, vb1), (u1, va1)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], mat_name, uvs=uvs, smooth=False)


def _emit_cap_poly(scene, poly_w, out_vec, mat_name):
    """Emit a convex cap polygon (list of world points) facing out_vec = (ox, y, oz) world."""
    loc = [scene.to_local(*p) for p in poly_w]
    if len(loc) < 3:
        return
    ox_l, oz_l = float(out_vec[0]), -float(out_vec[2])
    # compute average normal from first 3 verts
    e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
    e2 = (loc[2][0] - loc[0][0], loc[2][1] - loc[0][1], loc[2][2] - loc[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ne = np.zeros(3, dtype=np.float64)
    for k in range(1, len(loc) - 1):
        a = loc[0]
        b = loc[k]
        c = loc[k + 1]
        u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        ne[0] += u[1] * v[2] - u[2] * v[1]
        ne[1] += u[2] * v[0] - u[0] * v[2]
    order = list(range(len(loc)))
    if ne[0] * ox_l + ne[1] * oz_l < 0.0:
        order = [0] + order[:0:-1]
    idxs = [scene.mesh.add_vert(*loc[i]) for i in order]
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)][:len(idxs)]
    if len(uvs) < len(idxs):
        uvs = uvs + [(0.5, 0.5)] * (len(idxs) - len(uvs))
    scene.mesh.add_face(idxs, mat_name, uvs=uvs, smooth=False)


def add_smooth_curb_and_footpath(
    scene, pts_xz, side=+1, foot_w=1.55, curb_w=0.18,
    paver=PAVER_MAT, style=CURB_MAT, name="curb",
    mode="verge", clear=0.036, cap=0.044,
):
    """Wave-free real 3D beveled German Hochbordstein granite curb + paver footpath.

    mode='verge' : FSB verge edge (K1/K2, mat9 slopes down ~0.25 m over 1.6 m).
                   Curb top sits +0.115..+0.135 m above FSB road edge, footpath
                   top slopes smoothly down to 0.018..0.03 m above local terrain
                   at outer edge (ZERO vertical cliff, ZERO hovering edge).
    mode='walk'  : FSB already carries raised mat7 sidewalk (K3). Curb top sits
                   strictly +0.036..+0.044 m above mat7 (QP bounded profile).
    Outer edge buried skirt extends down to min(g_out, raw_fsb) - 0.24 m.
    """
    p_xz = np.asarray(pts_xz, dtype=np.float64).copy()
    # drop duplicate consecutive points
    keep = [0]
    for i in range(1, len(p_xz)):
        if math.hypot(p_xz[i, 0] - p_xz[keep[-1], 0], p_xz[i, 1] - p_xz[keep[-1], 1]) > 0.05:
            keep.append(i)
    p_xz = p_xz[keep]
    p_xz[:, 0] = np.clip(p_xz[:, 0], BBOX[0] + 0.12, BBOX[1] - 0.12)
    p_xz[:, 1] = np.clip(p_xz[:, 1], BBOX[2] + 0.12, BBOX[3] - 0.12)
    n = len(p_xz)
    if n < 2:
        raise ValueError(f"Curb {name} requires >= 2 points")

    normals = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = float(p_xz[i1, 0] - p_xz[i0, 0])
        tz = float(p_xz[i1, 1] - p_xz[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        normals.append((-tz / tl, tx / tl, tx / tl, tz / tl))

    s = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(p_xz[:, 0]), np.diff(p_xz[:, 1])))])
    sgn = 1.0 if float(side) >= 0.0 else -1.0

    raw_fsb = np.zeros(n)
    raw_full = np.zeros(n)
    outer_g = np.zeros(n)
    outer_min = np.zeros(n)
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz, tx, tz = normals[i]
        # explicit asphalt guard on curb line
        if is_asphalt(scene.fsb, wx, wz):
            # nudge outward off asphalt
            push = 0.0
            for k in range(1, 20):
                pd = 0.02 * k
                if not is_asphalt(scene.fsb, wx + nx * sgn * pd, wz + nz * sgn * pd):
                    push = pd + 0.005
                    break
            if push > 0.0:
                p_xz[i, 0] = wx + nx * sgn * push
                p_xz[i, 1] = wz + nz * sgn * push
                wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        vals = []
        # Sample strictly OUTWARD (side * normal), never toward the road!
        nxo, nzo = nx * sgn, nz * sgn
        if mode == "walk":
            # Near-curb strip (curb line..curb width) controls the smooth curb top;
            # full paver band (up to foot_w) controls outer paver edge clearance so
            # ZERO native white GM_SIDEWALK concrete pokes out (defect MAP-06).
            d_top = np.arange(-0.02, float(curb_w) + 0.011, 0.05)
            for d in d_top:
                for st in (-0.35, 0.0, 0.35):
                    vals.append(float(scene.fsb.surface_y(
                        wx + nxo * float(d) + tx * st,
                        wz + nzo * float(d) + tz * st, mode="max_ground")))
            raw_fsb[i] = max(vals)
            vals_full = []
            for d in np.arange(-0.02, float(foot_w) + 0.021, 0.05):
                for st in (-0.35, 0.0, 0.35):
                    vals_full.append(float(scene.fsb.surface_y(
                        wx + nxo * float(d) + tx * st,
                        wz + nzo * float(d) + tz * st, mode="max_ground")))
            raw_full[i] = max(vals_full)
        else:
            d_list = (-0.02, 0.0, 0.05, 0.10, 0.16)
            st_list = (-0.15, 0.0, 0.15)
            for d in d_list:
                for st in st_list:
                    px = wx + nxo * float(d) + tx * st
                    pz = wz + nzo * float(d) + tz * st
                    vals.append(float(scene.fsb.surface_y(px, pz, mode="max_ground")))
            raw_fsb[i] = max(vals)
            raw_full[i] = raw_fsb[i]
        ox = float(np.clip(wx + nxo * foot_w, BBOX[0] + 0.02, BBOX[1] - 0.02))
        oz = float(np.clip(wz + nzo * foot_w, BBOX[2] + 0.02, BBOX[3] - 0.02))
        outer_g[i] = float(sample_ground_y(scene.fsb, ox, oz))
        ov = []
        for st in (-0.25, 0.0, 0.25):
            qx = float(np.clip(ox + tx * st, BBOX[0] + 0.02, BBOX[1] - 0.02))
            qz = float(np.clip(oz + tz * st, BBOX[2] + 0.02, BBOX[3] - 0.02))
            ov.append(float(sample_ground_y(scene.fsb, qx, qz)))
        outer_min[i] = min(ov)

    if mode == "verge":
        # proper German Hochbordstein curb height above road edge (~12.5 cm)
        lo = raw_fsb + 0.114
        hi = raw_fsb + 0.136
    else:
        # K3 raised native mat7 sidewalk: keep a flat smooth paver plane strictly
        # above the ENTIRE native FSB sidewalk band (worst = -0.038 m clearance).
        # A slightly higher curb lift (0.080 m over raw kerb band) lets the QP
        # curvature minimizer bridge local FSB sidewalk ripples -> 1 m step <= 0.04 m.
        lo = np.maximum(raw_fsb + 0.090, raw_full + 0.038)
        hi = lo + 0.040
    y_top = _qp_bounded_profile(s, lo, hi, iters=60000)
    y_top = np.clip(y_top, lo, hi)
    y_sw_prof = None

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
        "y_road": raw_fsb,
        "y_top": y_top,
    })
    MZ08_TELEMETRY["kerb_profiles"].append({
        "name": name,
        "n_pts": int(n),
        "length_m": round(float(s[-1]), 2),
        "max_curv_fine": round(max_curv_fine, 5),
        "max_curv_1m": round(max_curv_1m, 5),
        "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4),
        "max_gap_vs_fsb_kerb_m": round(max_gap, 4),
    })

    assert max_curv_1m <= 0.015 and max_curv_fine <= 0.015, f"Wavy curb {name}: curv={max_curv_1m}/{max_curv_fine}"
    assert max_step_1m <= 0.04, f"Wavy curb {name}: step={max_step_1m}"
    assert min_gap >= 0.035, f"Curb {name} below fsb+0.035: {min_gap}"
    if mode == "walk":
        # Dense guarantee: NO native FSB sidewalk vertex/face may poke above pavers
        # across the full sloped top plane (curb line top_out -> outer edge sw_out).
        worst = -1e9
        cw_i = float(curb_w)
        fw_i = float(foot_w)
        for i in range(n):
            wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
            nx, nz, tx, tz = normals[i]
            nxo, nzo = nx * sgn, nz * sgn
            for dd in np.arange(0.0, fw_i + 0.001, 0.05):
                if dd <= cw_i:
                    yp = float(y_top[i])
                else:
                    tt = (float(dd) - cw_i) / max(1e-6, (fw_i - cw_i))
                    yp = float(y_top[i]) + ((float(y_top[i]) - 0.008) - float(y_top[i])) * tt
                for st in (-0.35, 0.0, 0.35):
                    px = wx + nxo * float(dd) + tx * st
                    pz = wz + nzo * float(dd) + tz * st
                    sy = float(scene.fsb.surface_y(px, pz, mode="max_ground"))
                    if sy - yp > worst:
                        worst = sy - yp
        assert worst <= -0.028, f"{name} FSB sidewalk pokes above pavers: worst={worst:.4f}"

    bev = min(0.03, float(curb_w) * 0.25)
    n_side = [(normals[i][0] * sgn, normals[i][1] * sgn) for i in range(n)]
    n_road = [(-normals[i][0] * sgn, -normals[i][1] * sgn) for i in range(n)]

    in_bot, in_top, bev_top, top_out, sw_out, sw_bot = [], [], [], [], [], []
    y_sw_out_arr = np.zeros(n)
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz = n_side[i]
        yt = float(y_top[i])
        yb = min(float(raw_fsb[i]) - 0.25, float(outer_min[i]) - 0.16)
        in_bot.append((wx, yb, wz))
        in_top.append((wx, yt - bev, wz))
        bev_top.append((wx + nx * bev, yt, wz + nz * bev))
        top_out.append((wx + nx * float(curb_w), yt, wz + nz * float(curb_w)))
        ox = wx + nx * float(foot_w)
        oz = wz + nz * float(foot_w)
        g_o = float(outer_g[i])
        # Smooth planar footpath crossfall (no terrain-noise waviness):
        # 6 cm crown on verge footpaths, 8 mm on raised K3 walkway.
        if mode == "walk":
            y_sw_out = yt - 0.008
        else:
            y_sw_out = yt - 0.060
        y_sw_out_arr[i] = y_sw_out
        sw_out.append((ox, y_sw_out, oz))
        sw_bot.append((ox, min(g_o, float(raw_fsb[i])) - 0.24, oz))

    # 1) Road-side buried riser + 3 cm chamfer bevel + flat granite top
    _emit_oriented_strip(scene, in_bot, in_top, style, n_road, uv_s=1.0, v_from_z=True)
    _emit_oriented_strip(scene, in_top, bev_top, style, n_road, uv_s=1.0, v_from_z=True)
    _emit_oriented_strip(scene, bev_top, top_out, style, n_road, uv_s=1.0, v_from_z=False)
    # 2) Paver footpath top (slopes cleanly to terrain at outer edge) + buried outer skirt
    _emit_oriented_strip(scene, top_out, sw_out, paver, n_side,
                         uv_s=float(scene.mesh.uv_meters), v_from_z=False)
    _emit_oriented_strip(scene, sw_bot, sw_out, paver, n_side,
                         uv_s=float(scene.mesh.uv_meters), v_from_z=True)

    # 3) Closed end caps
    for end_i, tsign in ((0, -1.0), (n - 1, 1.0)):
        tx, tz = normals[end_i][2], normals[end_i][3]
        out_vec = (-tx * tsign, 0.0, -tz * tsign)
        cap_poly = [
            in_top[end_i], bev_top[end_i], top_out[end_i], sw_out[end_i],
            sw_bot[end_i], in_bot[end_i],
        ]
        _emit_cap_poly(scene, cap_poly, out_vec, style)

    return {
        "pts_xz": p_xz, "y_top": y_top, "normals": normals, "s": s,
        "raw_fsb": raw_fsb, "outer_g": outer_g, "y_sw_out": y_sw_out_arr,
        "side": side, "curb_w": float(curb_w), "foot_w": float(foot_w),
        "mode": mode,
    }


# ==============================================================================
# 2. Grounded Gully Grate (on footpath surface)
# ==============================================================================

def add_gully_grate(scene, wx, wz, yaw_deg, y_top_world, length=0.46, width=0.34, name="gully"):
    # Retained for API compatibility; MZ-08 keeps the footpath 100% continuous
    # (no mid-sidewalk dark drain cutouts).
    return None


# ==============================================================================
# 3. Retaining Wall (sandstone, granite coping, grounded, fixed collider yaw)
# ==============================================================================

def add_retaining_wall(scene, pts_xz, thickness=0.34, top_offset=0.24, min_height=0.62,
                       mat="stone_wall_de", cap_mat="granite_de", name="wall"):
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
        wall_h = y_top - y_base
        mid_x, mid_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        corners = [
            (x0 + nx * hw, z0 + nz * hw),
            (x1 + nx * hw, z1 + nz * hw),
            (x1 - nx * hw, z1 - nz * hw),
            (x0 - nx * hw, z0 - nz * hw),
        ]
        if any(is_asphalt(scene.fsb, cx, cz) for cx, cz in corners + [(mid_x, mid_z)]):
            continue
        corners = [(min(max(cx, BBOX[0] + 0.05), BBOX[1] - 0.05),
                    min(max(cz, BBOX[2] + 0.05), BBOX[3] - 0.05)) for cx, cz in corners]
        uv_m = 2.0
        h_uv = wall_h / uv_m
        l_uv = L / uv_m
        _emit_poly(scene, [(corners[0][0], y_base, corners[0][1]), (corners[1][0], y_base, corners[1][1]),
                           (corners[1][0], y_top, corners[1][1]), (corners[0][0], y_top, corners[0][1])],
                   mat, uvs=[(0, 0), (l_uv, 0), (l_uv, h_uv), (0, h_uv)], up=False, out_w=(nx, 0, nz))
        _emit_poly(scene, [(corners[3][0], y_base, corners[3][1]), (corners[2][0], y_base, corners[2][1]),
                           (corners[2][0], y_top, corners[2][1]), (corners[3][0], y_top, corners[3][1])],
                   mat, uvs=[(0, 0), (l_uv, 0), (l_uv, h_uv), (0, h_uv)], up=False, out_w=(-nx, 0, -nz))
        _emit_poly(scene, [(corners[0][0], y_base, corners[0][1]), (corners[3][0], y_base, corners[3][1]),
                           (corners[3][0], y_top, corners[3][1]), (corners[0][0], y_top, corners[0][1])],
                   mat, uvs=[(0, 0), (thickness / uv_m, 0), (thickness / uv_m, h_uv), (0, h_uv)],
                   up=False, out_w=(-dx, 0, -dz))
        _emit_poly(scene, [(corners[1][0], y_base, corners[1][1]), (corners[2][0], y_base, corners[2][1]),
                           (corners[2][0], y_top, corners[2][1]), (corners[1][0], y_top, corners[1][1])],
                   mat, uvs=[(0, 0), (thickness / uv_m, 0), (thickness / uv_m, h_uv), (0, h_uv)],
                   up=False, out_w=(dx, 0, dz))
        _emit_poly(scene, [(corners[0][0], y_top, corners[0][1]), (corners[1][0], y_top, corners[1][1]),
                           (corners[2][0], y_top, corners[2][1]), (corners[3][0], y_top, corners[3][1])],
                   cap_mat, uvs=[(0, 0), (l_uv, 0), (l_uv, thickness / uv_m), (0, thickness / uv_m)], up=True)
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
            # NOTE: yaw = atan2(dz, dx) matches register_collision_box convention
            scene.register_collision_box(
                f"{scene.name}_{name}_{i:02d}", "wall", mid_x, mid_z, L, thickness,
                math.degrees(math.atan2(dz, dx)), gmin, wall_h,
            )
        MZ08_TELEMETRY["walls"].append({"name": name, "len": round(L, 2), "h": round(wall_h, 2)})


# ==============================================================================
# 4. Flush Paver / Cobble Aprons (<= +0.045 m FSB, strictly off live asphalt)
# ==============================================================================

def add_flush_apron(scene, rect_xz, mat=COBBLE_MAT, grid_step=1.4, name="apron", lift=0.022):
    x0, x1, z0, z1 = [float(v) for v in rect_xz]
    if x1 < x0:
        x0, x1 = x1, x0
    if z1 < z0:
        z0, z1 = z1, z0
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
            l00 = scene.to_local(*p00)
            l10 = scene.to_local(*p10)
            l11 = scene.to_local(*p11)
            l01 = scene.to_local(*p01)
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
        "uaabb": [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)],
        "max_above_fsb_m": round(max_above, 4),
        "bays": 0,
        "samples": [],
    })
    MZ08_TELEMETRY["walkways"].append({
        "name": name,
        "rect": [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)],
        "mat": mat,
        "max_above_fsb_m": round(max_above, 4),
    })


# ==============================================================================
# 5. Hessian Detail Helpers (chimney, gutters, windows, portals, garage doors)
# ==============================================================================

def add_chimney(scene, bld, cx, cz, width=0.62, depth=0.50, above_ridge=1.05, mat="brick_red_de"):
    y_eave = bld.eave_y
    y_ridge = y_eave + bld.roof_h
    y_bot = y_ridge - 0.65
    y_top = y_ridge + above_ridge
    hw, hd = 0.5 * width, 0.5 * depth
    bx0, bx1 = cx - hw, cx + hw
    bz0, bz1 = cz - hd, cz + hd
    add_box_world(scene, bx0, bx1, y_bot, y_top, bz0, bz1, side_mat=mat, top_mat=mat)
    cap_t = 0.08
    add_box_world(scene, bx0 - 0.06, bx1 + 0.06, y_top, y_top + cap_t, bz0 - 0.06, bz1 + 0.06,
                  side_mat="granite_de", top_mat="granite_de")
    for ox in (-0.14, 0.14):
        c_loc = scene.to_local(cx + ox, y_top + cap_t, cz)
        scene.mesh.add_cylinder_world(c_loc[0], c_loc[1], c_loc[2], c_loc[2] + 0.42, 0.095,
                                      "roof_clay_de", segs=8, cap_top=True)
    MZ08_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney",
                                                  "pos": [round(cx, 1), round(cz, 1)]})


def add_compact_gutter(scene, bld, faces=("S", "N"), mat="GalvSteelDE"):
    y_g = bld.eave_y - 0.16
    over = 0.39
    for fn in faces:
        fr = bld.faces.get(fn)
        if fr is None:
            continue
        L = fr["L"]
        _emit_face_quad(scene, fr, 0.08, L - 0.08, y_g - 0.085, y_g + 0.02, over, mat)
        _emit_hdepth_quad(scene, fr, 0.08, L - 0.08, y_g + 0.02, over - 0.11, over, mat, facing_y_sign=+1.0)
        for frac in (0.14, 0.84):
            u = L * frac
            _emit_face_quad(scene, fr, u - 0.04, u + 0.04, y_g - 0.13, y_g + 0.02, over + 0.02, mat)
            _emit_face_quad(scene, fr, u - 0.03, u + 0.03, bld.ground_y_min - 0.30, y_g - 0.10, over + 0.005, mat)


def _emit_depth_quad(scene, fr, u_a, y_a, y_b, d_outer, d_inner, mat_name, facing_u_sign=1.0):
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


def _emit_frame_mesh(scene, frame, u_cuts, y_cuts, cells, out_d, mat_name):
    """Emit frame rectangles sharing vertex indices on the cut grid (welded frame)."""
    vmap = {}

    def get_v(i, j):
        k = (i, j)
        if k not in vmap:
            p = scene.to_local(*_face_pt(frame, u_cuts[i], y_cuts[j], out_d))
            vmap[k] = scene.mesh.add_vert(*p)
        return vmap[k]

    onx, ony = frame["nx"], -frame["nz"]
    uv_m = float(scene.mesh.uv_meters)
    verts = scene.mesh.verts
    for i0, i1, j0, j1 in cells:
        ia, ib = get_v(i0, j0), get_v(i1, j0)
        ic, id_ = get_v(i1, j1), get_v(i0, j1)
        pa, pb, pd_ = verts[ia], verts[ib], verts[id_]
        e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
        e2 = (pd_[0] - pa[0], pd_[1] - pa[1], pd_[2] - pa[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        du = abs(u_cuts[i1] - u_cuts[i0]) / uv_m
        dv = abs(y_cuts[j1] - y_cuts[j0]) / uv_m
        uvs = [(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)]
        if nx * onx + ny * ony >= 0.0:
            scene.mesh.add_face([ia, ib, ic, id_], mat_name, uvs=uvs, smooth=False)
        else:
            scene.mesh.add_face([ia, id_, ic, ib], mat_name,
                                uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=False)


def _unique_sorted(vals, eps=0.008):
    out = []
    for v in sorted(float(x) for x in vals):
        if not out or v - out[-1] > eps:
            out.append(v)
    return out


def compact_window_recessed(
    scene, frame, u_center, y_bot, width, height,
    recess=0.10, style="casement_de", frame_mat="WhiteFrameDE",
    glass_mat="THA7WindowAtlasDE", railing=False, wall_mat="plaster_cream_de",
):
    if width < 0.15 or height < 0.15:
        return
    u0, u1 = u_center - 0.5 * width, u_center + 0.5 * width
    y0, y1 = y_bot, y_bot + height
    rec = float(recess)
    fw = 0.062
    fd1 = 0.03
    # 1) Recessed reflective glass pane (THA7WindowAtlasDE)
    _emit_face_quad(scene, frame, u0 + 0.015, u1 - 0.015, y0 + 0.015, y1 - 0.015, -rec,
                    glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    # 2) 4 inward reveal jambs
    _emit_depth_quad(scene, frame, u0, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(scene, frame, u1, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y1, 0.0, -rec, wall_mat, facing_y_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y0, 0.0, -rec, wall_mat, facing_y_sign=+1.0)
    # 3) Shared-vertex outer 3D frame grid: jambs + top/bottom bars + welded
    #    mullions/transoms (ONE connected component, zero floating strips).
    ui0, ui1 = u0 + fw, u1 - fw
    yi0, yi1 = y0 + fw, y1 - fw
    u_vals = [u0, ui0, ui1, u1]
    y_vals = [y0, yi0, yi1, y1]
    mullions = []
    transoms = []
    if style == "curtain_wall":
        nm = max(2, int(round((width - 2 * fw) / 1.25)))
        for k in range(1, nm):
            um = ui0 + (ui1 - ui0) * k / nm
            mullions.append((um - 0.022, um + 0.022))
        for frac in (0.36, 0.68):
            yt = y0 + height * frac
            transoms.append((yt - 0.020, yt + 0.020))
    elif style == "ribbon":
        nm = max(2, int(round((width - 2 * fw) / 1.45)))
        for k in range(1, nm):
            um = ui0 + (ui1 - ui0) * k / nm
            mullions.append((um - 0.022, um + 0.022))
        ym = 0.5 * (y0 + y1)
        transoms.append((ym - 0.020, ym + 0.020))
    else:
        mullions.append((u_center - 0.022, u_center + 0.022))
        if height > 1.38:
            y_tr = y0 + height * 0.77
            transoms.append((y_tr - 0.018, y_tr + 0.018))
    for a, b in mullions:
        if a > ui0 + 0.01 and b < ui1 - 0.01:
            u_vals += [a, b]
    for a, b in transoms:
        if a > yi0 + 0.01 and b < yi1 - 0.01:
            y_vals += [a, b]
    uc = _unique_sorted(u_vals)
    yc = _unique_sorted(y_vals)
    nu, ny = len(uc), len(yc)
    cells = []
    for i in range(nu - 1):
        um_l, um_r = uc[i], uc[i + 1]
        for j in range(ny - 1):
            ym_b, ym_t = yc[j], yc[j + 1]
            is_jamb = (um_l <= u0 + 1e-4 or um_r >= u1 - 1e-4)
            is_bar = (ym_b <= y0 + 1e-4 or ym_t >= y1 - 1e-4) and (um_l >= ui0 - 1e-4 and um_r <= ui1 + 1e-4)
            is_mull = any(um_l >= a - 1e-4 and um_r <= b + 1e-4 for a, b in mullions) and (ym_b >= yi0 - 1e-4 and ym_t <= yi1 + 1e-4)
            is_trans = any(ym_b >= a - 1e-4 and ym_t <= b + 1e-4 for a, b in transoms) and (um_l >= ui0 - 1e-4 and um_r <= ui1 + 1e-4)
            if is_jamb or is_bar or is_mull or is_trans:
                cells.append((i, i + 1, j, j + 1))
    _emit_frame_mesh(scene, frame, uc, yc, cells, fd1, frame_mat)
    if style == "curtain_wall":
        _emit_face_quad(scene, frame, ui0, ui1, y0 + fw, y0 + min(0.38, height * 0.22), -rec + 0.012, "SpandrelPanelDE")
    # 5) Projecting granite sill (top shelf + front lip)
    sill_out = 0.13
    p_a = scene.to_local(*_face_pt(frame, u0 - 0.055, y0 + 0.015, 0.0))
    p_b = scene.to_local(*_face_pt(frame, u1 + 0.055, y0 + 0.015, 0.0))
    p_c = scene.to_local(*_face_pt(frame, u1 + 0.055, y0 + 0.015, sill_out))
    p_d = scene.to_local(*_face_pt(frame, u0 - 0.055, y0 + 0.015, sill_out))
    e1x, e1y = p_b[0] - p_a[0], p_b[1] - p_a[1]
    e2x, e2y = p_d[0] - p_a[0], p_d[1] - p_a[1]
    pts_sill = (p_a, p_b, p_c, p_d) if (e1x * e2y - e1y * e2x) >= 0.0 else (p_a, p_d, p_c, p_b)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_sill], "granite_de",
                        uvs=[(0, 0), (width / scene.mesh.uv_meters, 0),
                             (width / scene.mesh.uv_meters, 0.12), (0, 0.12)], smooth=False)
    _emit_face_quad(scene, frame, u0 - 0.055, u1 + 0.055, y0 - 0.04, y0 + 0.015, 0.05, "granite_de")
    if railing:
        _emit_face_quad(scene, frame, u0 + 0.05, u1 - 0.05, y0 + 0.86, y0 + 0.92, 0.04, "GalvSteelDE")
        for frac in (0.25, 0.5, 0.75):
            um = u0 + width * frac
            _emit_face_quad(scene, frame, um - 0.02, um + 0.02, y0, y0 + 0.88, 0.04, "GalvSteelDE")


def compact_emit_stairwell_bay(self, fr, cfg):
    sc = self.scene
    u0 = max(0.25, cfg["center_u"] - cfg["width"] * 0.5)
    u1 = min(fr["L"] - 0.25, cfg["center_u"] + cfg["width"] * 0.5)
    w = u1 - u0
    uc = 0.5 * (u0 + u1)
    y0 = self.plinth_top_y
    y1 = self.eave_y
    top_y = y1 + 0.45
    fmat = cfg["frame_mat"]
    cols, rows = cfg["grid"]
    rec = 0.12
    _emit_face_quad(sc, fr, u0 + 0.04, u1 - 0.04, y0 + 0.05, y1 - 0.04, -rec, "THA7WindowAtlasDE")
    for fl in range(self.floors):
        ly = y0 + fl * self.floor_h
        _emit_face_quad(sc, fr, u0 + 0.06, u1 - 0.06, ly + 0.05, ly + 0.22, -rec + 0.015, "plinth_dark_de")
        _emit_face_quad(sc, fr, u0 + 0.06, u1 - 0.06, ly + self.floor_h - 0.38, ly + self.floor_h - 0.24,
                        -rec + 0.018, "SpandrelPanelDE")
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
    _emit_face_quad(sc, fr, u0, u1, y1, top_y, 0.04, fmat)
    _emit_face_quad(sc, fr, u0 - 0.02, u1 + 0.02, top_y, top_y + 0.06, 0.06, "granite_de")


def compact_emit_balcony_door_and_slab(self, fr, uc, dy0, ww, dh, cfg):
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
    _emit_face_box(sc, fr, slab_u0, slab_u1, floor_y - slab_t, floor_y, 0.0, depth, slab_mat)
    ph = float(cfg["parapet_h"])
    y_rb = floor_y
    y_rt = floor_y + ph
    rmat = "GalvSteelDE"
    _emit_face_box(sc, fr, slab_u0, slab_u1, y_rt - 0.035, y_rt, depth - 0.04, depth, rmat)
    _emit_face_box(sc, fr, slab_u0, slab_u1, y_rb + 0.10, y_rb + 0.13, depth - 0.03, depth - 0.01, rmat)
    nb = max(5, int((slab_u1 - slab_u0) / 0.17))
    for k in range(nb + 1):
        ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
        _emit_face_box(sc, fr, ub - 0.013, ub + 0.013, y_rb, y_rt, depth - 0.03, depth - 0.01, rmat)
    for su in (slab_u0, slab_u1 - 0.028):
        _emit_face_box(sc, fr, su, su + 0.028, y_rt - 0.035, y_rt, 0.0, depth, rmat)
        for frac in (0.33, 0.66, 0.98):
            dd = depth * frac
            _emit_face_box(sc, fr, su, su + 0.028, y_rb, y_rt, dd - 0.013, dd + 0.013, rmat)


def install_compact_architecture():
    import mapkit.architecture as mk_arch
    from mapkit.architecture import BuildingHandle
    mk_arch._emit_window_recessed = compact_window_recessed
    BuildingHandle._emit_stairwell_bay = compact_emit_stairwell_bay
    BuildingHandle._emit_balcony_door_and_slab = compact_emit_balcony_door_and_slab


def add_recessed_entry_door(scene, bld, face, center_u, width=1.05, height=2.22,
                            frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de",
                            with_canopy=True):
    _emit_face_entry_portal(
        scene, bld, face, center_u=center_u, width=width, height=height,
        frame_mat=frame_mat, door_mat=door_mat, with_canopy=with_canopy,
        portal_mat="granite_de",
    )
    MZ08_TELEMETRY["bldg_custom_details"].append({
        "building": bld.name, "detail": "entry_portal", "face": face,
        "u": round(float(center_u), 2),
    })


def add_garage_door_visible(scene, bld, face, center_u, width=2.45, height=2.15):
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    for su0, su1 in ((u0 - 0.14, u0), (u1, u1 + 0.14)):
        _emit_face_box(scene, fr, su0, su1, y0 - 0.06, y1 + 0.14, 0.0, 0.09, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.16, u1 + 0.16, y1, y1 + 0.17, 0.0, 0.10, "concrete_conc")
    dw = 0.032
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, y0, y1 - 0.02, dw, "GarageDoorSteelDE")
    for k in range(1, 4):
        yr = y0 + height * k / 4.0
        _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, yr - 0.03, yr + 0.03, dw, dw + 0.024, "GalvSteelDE")
    _emit_face_box(scene, fr, u0 + 0.02, u1 - 0.02, y1 - 0.10, y1 - 0.03, dw, dw + 0.03, "GalvSteelDE")
    MZ08_TELEMETRY["bldg_custom_details"].append({
        "building": bld.name, "detail": "garage_door", "face": face,
        "u": round(u_c, 2),
    })


# ==============================================================================
# 6. Pure Leaf-Card alphaMode=MASK Hedge (ZERO solid core geometry)
# ==============================================================================

def add_pure_leaf_hedge(scene, pts_xz, height=1.10, width=0.80, seed=11, spacing=0.42,
                        name="hedge", avoid_rects=None):
    """Organic pure leaf-card hedge with zero solid core / zero box geometry.

    All leaf cards are alphaMode=MASK botanical cards anchored 0.30 m BELOW local
    minimum terrain; corners verified off live asphalt, inside bbox, and outside
    building footprints. Sunlit natural green albedo via BotanicalLeafMaskDE
    (74%) and BotanicalLeafDarkDE (26%).
    """
    rng = random.Random(int(seed))
    avoid_rects = avoid_rects or []
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    stations = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        ns = max(1, int(math.ceil(seg / spacing)))
        for k in range(ns + (1 if i == len(pts) - 2 else 0)):
            t = k / float(ns)
            stations.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    if len(stations) < 2:
        return 0

    def local_min_ground(px, pz, r):
        ys = []
        for dx, dz in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r)):
            ys.append(sample_ground_y(scene.fsb, px + dx, pz + dz))
        return min(ys)

    def card_safe(cx, cz, wx_, wz_, hw):
        for sgns in (-1.0, 0.0, 1.0):
            x = cx + wx_ * hw * sgns
            z = cz + wz_ * hw * sgns
            if is_asphalt(scene.fsb, x, z):
                return False
            if not (BBOX[0] + 0.30 <= x <= BBOX[1] - 0.30 and BBOX[2] + 0.30 <= z <= BBOX[3] - 0.30):
                return False
            for rx0, rx1, rz0, rz1 in avoid_rects:
                if rx0 <= x <= rx1 and rz0 <= z <= rz1:
                    return False
        return True

    def add_quad_world(wpts, mat_name):
        locs = [scene.to_local(*p) for p in wpts]
        idxs = [scene.mesh.add_vert(*p) for p in locs]
        scene.mesh.add_face(idxs, mat_name, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)

    n_s = len(stations)
    cards = 0
    for idx, (px, pz) in enumerate(stations):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = stations[i1][0] - stations[i0][0]
        dz = stations[i1][1] - stations[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        tx, tz = dx / tl, dz / tl
        nx_, nz_ = -tz, tx
        mg = local_min_ground(px, pz, 0.45)
        y_bot = mg - 0.30
        h_here = height * rng.uniform(0.92, 1.07)
        y_top = mg + h_here
        # Card A along tangent (foliage face)
        hu = rng.uniform(0.42, 0.52)
        yaw_j = rng.uniform(-0.22, 0.22)
        cj, sj = math.cos(yaw_j), math.sin(yaw_j)
        txj, tzj = tx * cj - tz * sj, tx * sj + tz * cj
        if card_safe(px, pz, txj, tzj, hu):
            mat_c = "BotanicalLeafMaskDE" if rng.random() < 0.74 else "BotanicalLeafDarkDE"
            p0 = (px - txj * hu, y_bot, pz - tzj * hu)
            p1 = (px + txj * hu, y_bot, pz + tzj * hu)
            p2 = (px + txj * hu, y_top, pz + tzj * hu)
            p3 = (px - txj * hu, y_top, pz - tzj * hu)
            add_quad_world((p0, p1, p2, p3), mat_c)
            cards += 1
        # Card B across width (cross-blade filling the silhouette) + top cap
        hu2 = width * rng.uniform(0.50, 0.62)
        y_top2 = mg + height * rng.uniform(0.88, 1.04)
        if card_safe(px, pz, nx_, nz_, hu2):
            mat_c2 = "BotanicalLeafMaskDE" if rng.random() < 0.74 else "BotanicalLeafDarkDE"
            q0 = (px - nx_ * hu2, y_bot, pz - nz_ * hu2)
            q1 = (px + nx_ * hu2, y_bot, pz + nz_ * hu2)
            q2 = (px + nx_ * hu2, y_top2, pz + nz_ * hu2)
            q3 = (px - nx_ * hu2, y_top2, pz - nz_ * hu2)
            add_quad_world((q0, q1, q2, q3), mat_c2)
            cards += 1
            wcap = width * 0.88
            if idx % 3 == 0 and card_safe(px, pz, nx_, nz_, wcap):
                c0 = (px - nx_ * wcap, y_top2, pz - nz_ * wcap)
                c1 = (px + nx_ * wcap, y_top2, pz + nz_ * wcap)
                add_quad_world((q3, q2, c1, c0), mat_c2)
                cards += 1
    # End caps
    for end_idx, sgn_e in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz = stations[end_idx]
        i0 = max(0, end_idx - 1)
        i1 = min(n_s - 1, end_idx + 1)
        dx = stations[i1][0] - stations[i0][0]
        dz = stations[i1][1] - stations[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        tx, tz = dx / tl, dz / tl
        nx_, nz_ = -tz, tx
        hu = width * 0.52
        if card_safe(wx, wz, nx_, nz_, hu):
            mg = local_min_ground(wx, wz, 0.45)
            yb = mg - 0.30
            yt = mg + height * 0.95
            mat_e = "BotanicalLeafMaskDE"
            e0 = (wx - nx_ * hu, yb, wz - nz_ * hu)
            e1 = (wx + nx_ * hu, yb, wz + nz_ * hu)
            e2 = (wx + nx_ * hu, yt, wz + nz_ * hu)
            e3 = (wx - nx_ * hu, yt, wz - nz_ * hu)
            add_quad_world((e0, e1, e2, e3), mat_e)
            cards += 1
    MZ08_TELEMETRY["hedges"].append({
        "name": name, "n_stations": n_s, "n_cards": cards,
        "length_m": round((n_s - 1) * spacing, 1),
    })
    return cards


# ==============================================================================
# 7. Grounded Connected German Streetlamp (correct arm orientation)
# ==============================================================================

def add_mz08_lamp(scene, wx, wz, height=8.0, arm_dir_deg=-90.0, min_dedup_m=11.0):
    wx, wz = float(wx), float(wz)
    if is_asphalt(scene.fsb, wx, wz):
        raise RuntimeError(f"Lamp on live asphalt at ({wx},{wz})")
    if not scene.register_lamp(wx, wz, min_dedup_m=min_dedup_m):
        return False
    gmin = footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=0.55)
    anchor_y = gmin - 0.30
    lx = wx - scene.anchor_x
    ly = -(wz - scene.anchor_z)
    z_bot = anchor_y - scene.anchor_y
    z_top = (gmin + height) - scene.anchor_y
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_top - 0.18, 0.068, "GalvSteelDE", segs=8, cap_top=False)
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_bot + 0.55, 0.135, "plinth_dark_de", segs=8, cap_top=True)

    rad = math.radians(arm_dir_deg)
    dx_a, dy_a = math.cos(rad), math.sin(rad)
    px_n, py_n = -dy_a, dx_a
    z_arm = z_top - 0.12

    def ring(xs, half_w, z0, z1):
        pts = []
        for lx_i, ly_i, zz in (
            (xs, -half_w, z0), (xs, half_w, z0), (xs, half_w, z1), (xs, -half_w, z1)
        ):
            pts.append((lx + dx_a * lx_i + px_n * ly_i, ly + dy_a * lx_i + py_n * ly_i, zz))
        return pts

    rings = [
        ring(0.0, 0.050, z_arm - 0.04, z_arm + 0.04),
        ring(1.16, 0.050, z_arm - 0.04, z_arm + 0.04),
        ring(1.30, 0.145, z_arm - 0.06, z_arm + 0.05),
        ring(1.84, 0.145, z_arm - 0.06, z_arm + 0.05),
    ]
    for ri in range(len(rings) - 1):
        ra, rb = rings[ri], rings[ri + 1]
        is_head = ri >= 2
        for k in range(4):
            a0, a1 = ra[k], ra[(k + 1) % 4]
            b0, b1 = rb[k], rb[(k + 1) % 4]
            mat = "SpandrelPanelDE" if (k == 0 and is_head) else "GalvSteelDE"
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a0, a1, b1, b0)], mat,
                                uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a0, b0, b1, a1)], mat,
                                uvs=[(0, 0), (0, 1), (1, 1), (1, 0)], smooth=False)
    endr = rings[-1]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (endr[0], endr[1], endr[2], endr[3])], "GalvSteelDE",
                        uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (endr[0], endr[3], endr[2], endr[1])], "GalvSteelDE",
                        uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    scene.prop_anchors.append({
        "kind": "lamp", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3), "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3), "embed_m": 0.30,
    })
    MZ08_TELEMETRY["lamps"].append({"xz": [round(wx, 2), round(wz, 2)], "height": height})
    return True


# ==============================================================================
# 8. Native Tree Registration with mz08_tree_* Prefix
# ==============================================================================

def add_mz08_tree(scene, idx, pos_xz, species="linden", scale=0.78, yaw_deg=0.0, y_offset=-0.06):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        raise RuntimeError(f"Tree {idx} placed on live asphalt: ({wx}, {wz})")
    if not (BBOX[0] + 1.0 <= wx <= BBOX[1] - 1.0 and BBOX[2] + 1.0 <= wz <= BBOX[3] - 1.0):
        raise RuntimeError(f"Tree {idx} outside bbox: ({wx}, {wz})")
    tid = f"mz08_tree_{idx:02d}_{species}"
    return scene.register_tree(tid, wx, wz, species=species, scale=scale, yaw_deg=yaw_deg, y_offset=y_offset)


def add_stvo_sign_shaped(scene, pos_xz, yaw, code="Z205", height=2.30):
    """Real 3D shaped German StVO sign (round disc or inverted triangle plate)
    with ZERO black square background and correctly oriented left-to-right text.
    Front faces use StvoSignsAtlasDE; backs and thin rims use SignBackDE.
    """
    wx, wz = _nudge_off_asphalt_xy(scene, float(pos_xz[0]), float(pos_xz[1]))
    height = float(height)
    gmin = footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=0.45)
    anchor_y = ground_prop_safely(scene.fsb, wx, wz, footprint_r=0.45, embed_m=0.24)
    z_bot = anchor_y - scene.anchor_y
    z_g = gmin - scene.anchor_y
    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]

    uv_rect = STVO_ATLAS_UV.get(code)
    if uv_rect is None:
        raise ValueError(f"Unknown StVO sign code: {code}")
    u0c, v0c, u1c, v1c = uv_rect
    du = u1c - u0c
    dv = v1c - v0c

    def uv_px(px, py):
        return (u0c + (px / 256.0) * du, v1c - (py / 256.0) * dv)

    plate_cy = height - 0.40
    plate_cz = z_g + plate_cy
    # Top extent of the plate in local Z relative to plate center.
    plate_top_b = 0.33 if code != "Z205" else (128.0 - 24.0) * (0.76 / 220.0)
    # Pole stops 5 cm BELOW the top rim of the sign plate (never pokes above).
    pole_top = plate_cy + plate_top_b - 0.05
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_g + pole_top, 0.030, "GalvSteelDE", segs=10, cap_top=True)

    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    # Viewer-right when facing the sign front: (-fy, fx) in local XY plane.
    rx, ry = -fy, fx
    # Plate sits cleanly IN FRONT of the 3 cm radius pole:
    # back face at +0.038 m, front face at +0.050 m (pole surface ends at +0.030).
    front_d = 0.050
    back_d = 0.038

    def P(a, b, d):
        return (lx + rx * a + fx * d, ly + ry * a + fy * d, plate_cz + b)

    def add_tri(p0, p1, p2, uv0, uv1, uv2, mat):
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p0, p1, p2)],
                            mat, uvs=[uv0, uv1, uv2], smooth=False)

    def add_quad_2sided(p0, p1, p2, p3, mat):
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)], mat,
                            uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p0, p3, p2, p1)], mat,
                            uvs=[(0, 0), (0, 1), (1, 1), (1, 0)], smooth=False)

    if code == "Z205":
        # Inverted Yield triangle plate matching atlas triangle pixels TL(18,24) TR(238,24) APEX(128,236)
        s_m = 0.76 / 220.0
        px_tl, py_tl = 18.0, 24.0
        px_tr, py_tr = 238.0, 24.0
        px_ap, py_ap = 128.0, 236.0
        ctr_px, ctr_py = 128.0, 94.6666667
        inset = 0.045

        def ab_px(px, py):
            return ((px - 128.0) * s_m, (128.0 - py) * s_m)

        def uv_px_in(px, py):
            return uv_px(px + (ctr_px - px) * inset, py + (ctr_py - py) * inset)

        a_tl, b_tl = ab_px(px_tl, py_tl)
        a_tr, b_tr = ab_px(px_tr, py_tr)
        a_ap, b_ap = ab_px(px_ap, py_ap)
        uv_tl = uv_px_in(px_tl, py_tl)
        uv_tr = uv_px_in(px_tr, py_tr)
        uv_ap = uv_px_in(px_ap, py_ap)
        # Front face normal +f: order TL -> APEX -> TR
        add_tri(P(a_tl, b_tl, front_d), P(a_ap, b_ap, front_d), P(a_tr, b_tr, front_d),
                uv_tl, uv_ap, uv_tr, "StvoSignsAtlasDE")
        # Back face normal -f
        add_tri(P(a_tl, b_tl, back_d), P(a_tr, b_tr, back_d), P(a_ap, b_ap, back_d),
                (0.0, 0.9), (1.0, 0.9), (0.5, 0.1), "SignBackDE")
        # Thin rim around all 3 edges
        cs = ((a_tl, b_tl), (a_tr, b_tr), (a_ap, b_ap))
        for i in range(3):
            a0, b0 = cs[i]
            a1, b1 = cs[(i + 1) % 3]
            add_quad_2sided(P(a0, b0, front_d), P(a1, b1, front_d),
                            P(a1, b1, back_d), P(a0, b0, back_d), "SignBackDE")
    else:
        # 32-sided circular disc plate matching atlas circle (center 128,128 r_out 114 px)
        r_plate = 0.33
        sides = 32
        r_uv_px = 110.0  # safely inside outer red ring (r_out 114 -> inner 86)
        c_uv = uv_px(128.0, 128.0)
        c_front = P(0.0, 0.0, front_d)
        c_back = P(0.0, 0.0, back_d)
        rim = []
        for i in range(sides):
            th = 2.0 * math.pi * i / sides
            ca, sa = math.cos(th), math.sin(th)
            rim.append((r_plate * ca, r_plate * sa, ca, sa,
                        uv_px(128.0 + r_uv_px * ca, 128.0 - r_uv_px * sa)))
        for i in range(sides):
            a0, b0, ca0, sa0, uv0 = rim[i]
            a1, b1, ca1, sa1, uv1 = rim[(i + 1) % sides]
            # Front triangle normal +f
            add_tri(c_front, P(a0, b0, front_d), P(a1, b1, front_d),
                    c_uv, uv0, uv1, "StvoSignsAtlasDE")
            # Back triangle normal -f
            add_tri(c_back, P(a1, b1, back_d), P(a0, b0, back_d),
                    (0.5, 0.5), (0.5 + 0.5 * ca1, 0.5 + 0.5 * sa1),
                    (0.5 + 0.5 * ca0, 0.5 + 0.5 * sa0), "SignBackDE")
            # Thin metallic rim
            add_quad_2sided(P(a0, b0, front_d), P(a1, b1, front_d),
                            P(a1, b1, back_d), P(a0, b0, back_d), "SignBackDE")

    # Two stainless mounting clamps bridging the pole to the plate back.
    # _add_oriented_box_world expects base_y in WORLD Y and cz relative to it;
    # scene.anchor_y + plate_cz is the exact world Y of the sign plate center.
    for dz in (-0.16, 0.16):
        _add_oriented_box_world(scene, wx, wz, scene.anchor_y, yaw, 0.020, 0.0,
                                plate_cz + dz - 0.02, plate_cz + dz + 0.02,
                                0.070, 0.070, "GalvSteelDE")
    scene.prop_anchors.append({
        "kind": f"stvo_{code}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.24,
    })
    return {"anchor_y": anchor_y, "min_ground_y": gmin}


# ==============================================================================
# 9. Build Full MZ-08 Scene
# ==============================================================================

def build_scene():
    data = load_mz08_data()
    install_compact_architecture()
    scene = MapScene(
        name="bz_mz08_altenritter_nw",
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    print(f"  [mz08] anchor_y={scene.anchor_y:.3f} tiles={TILES}")

    # Paver material: warm grey German rectangular paving (#8A8780)
    paver_spec = {
        "diff": "rectangular_paving_diff.jpg",
        "nor": "rectangular_paving_nor.jpg",
        "rough": "rectangular_paving_rough.jpg",
        "tint": (1.084, 1.248, 1.4953),
        "roughness": 0.84,
        "metallic": 0.0,
        "nor_strength": 0.75,
        "max_dim": 448,
    }
    scene.mat_bank._tex_specs[PAVER_MAT] = dict(paver_spec)
    # Cap all PBR textures to 448 px for compact <= 2.50 MiB GLB
    for k, spec in scene.mat_bank._tex_specs.items():
        if isinstance(spec, dict) and "max_dim" in spec and spec["max_dim"] > 448:
            spec["max_dim"] = 448

    # ------------------------------------------------------------------
    # 0) Surgical masks for all remaining FSB building shards in bbox
    #    (validated disjoint vs all other landmark masks in landmarks.json)
    # ------------------------------------------------------------------
    SURGICAL_MASKS = [
        (25.00, 39.60, -809.98, -794.60, "mz08_mask_w1"),
        (39.65, 49.20, -803.80, -790.40, "mz08_mask_b34"),
        (65.80, 70.20, -785.82, -784.00, "mz08_mask_66"),
        (76.04, 77.20, -789.40, -786.00, "mz08_mask_76"),
        (89.84, 91.00, -771.90, -766.00, "mz08_mask_90"),
        (101.95, 102.90, -775.30, -770.30, "mz08_mask_102"),
        (80.50, 89.00, -809.98, -808.40, "mz08_mask_85"),
        (97.50, 104.50, -809.98, -805.00, "mz08_mask_101"),
        (166.00, 170.80, -809.98, -807.00, "mz08_mask_167"),
        (26.30, 27.30, -750.20, -749.60, "mz08_mask_26"),
        (105.00, 121.40, -809.98, -809.02, "mz08_mask_rear_w"),
        (134.66, 165.99, -809.98, -809.02, "mz08_mask_rear_e1"),
        (170.81, 200.98, -809.98, -809.02, "mz08_mask_rear_e2"),
        (149.80, 165.95, -794.58, -792.50, "mz08_mask_b39_front"),
    ]
    for x0, x1, z0, z1, lbl in SURGICAL_MASKS:
        assert x0 >= BBOX[0] and x1 <= BBOX[1] and z0 >= BBOX[2] and z1 <= BBOX[3], f"Mask OOB {lbl}"
        scene.register_mask(x0, x1, z0, z1, label=lbl)

    # ------------------------------------------------------------------
    # A) Wave-free beveled BordsteinGranitDE curbs + paver footpaths
    # ------------------------------------------------------------------
    k1_full = data["k1_tight_edge"]
    k2w_full = data["k2w_tight_edge"][:107]     # trim junction artifact tail
    k2e_full = data["k2e_tight_edge"][10:209]   # trim junction artifact head/tail
    k3_full = data["k3_tight_edge"]

    K1_FOOT = 1.58
    K2_FOOT = 1.58
    # Native FSB mat7 sidewalk along K3 is 1.80 m wide from curb line:
    # extend warm-grey pavers to 1.92 m (1.80 + 0.12 m margin) so ZERO white
    # native concrete pokes out from underneath (defect MAP-06).
    K3_FOOT = 1.92
    CURB_W = 0.18
    K1_OFF = CURB_W + K1_FOOT
    K2_OFF = CURB_W + K2_FOOT
    K3_OFF = CURB_W + K3_FOOT

    curb_k1 = add_smooth_curb_and_footpath(
        scene, k1_full, side=+1, foot_w=K1_FOOT, curb_w=CURB_W,
        paver=PAVER_MAT, style=CURB_MAT, name="K1_172764_south_footpath",
        mode="verge", clear=0.036, cap=0.044,
    )
    curb_k2w = add_smooth_curb_and_footpath(
        scene, k2w_full, side=+1, foot_w=K2_FOOT, curb_w=CURB_W,
        paver=PAVER_MAT, style=CURB_MAT, name="K2w_L3219_south_footpath",
        mode="verge", clear=0.036, cap=0.044,
    )
    curb_k2e = add_smooth_curb_and_footpath(
        scene, k2e_full, side=+1, foot_w=K2_FOOT, curb_w=CURB_W,
        paver=PAVER_MAT, style=CURB_MAT, name="K2e_L3219_south_footpath",
        mode="verge", clear=0.036, cap=0.044,
    )
    curb_k3 = add_smooth_curb_and_footpath(
        scene, k3_full, side=-1, foot_w=K3_FOOT, curb_w=CURB_W,
        paver=PAVER_MAT, style=CURB_MAT, name="K3_altenbauner_north_footpath",
        mode="walk", clear=0.036, cap=0.062,
    )

    def outer_z_on(prof, xq):
        p = prof["pts_xz"]
        side = prof["side"]
        w = prof["curb_w"] + prof["foot_w"]
        out = offset_polyline(p, side, w)
        out = sorted(out, key=lambda q: q[0])
        if xq <= out[0][0]:
            return out[0][1]
        if xq >= out[-1][0]:
            return out[-1][1]
        for i in range(len(out) - 1):
            if out[i][0] <= xq <= out[i + 1][0]:
                den = out[i + 1][0] - out[i][0]
                t = 0.0 if den < 1e-9 else (xq - out[i][0]) / den
                return out[i][1] * (1.0 - t) + out[i + 1][1] * t
        return out[-1][1]

    def k3_outer_z(xq):
        return outer_z_on(curb_k3, xq)

    def k1_outer_z(xq):
        return outer_z_on(curb_k1, xq)

    def k2e_outer_z(xq):
        return outer_z_on(curb_k2e, xq)

    def k3_ground_at(xq, off=0.0):
        return float(sample_ground_y(scene.fsb, xq, k3_outer_z(xq) - off))

    def point_and_y_on(prof, d_off, xq):
        out = offset_polyline(prof["pts_xz"], prof["side"], d_off)
        yt = prof["y_top"]
        ys = prof["y_sw_out"]
        xs_in = prof["pts_xz"][:, 0]
        order = np.argsort(out[:, 0]) if False else None
        pts = sorted([(out[i][0], out[i][1], float(yt[i]), float(ys[i]), i) for i in range(len(out))], key=lambda q: q[0])
        if xq <= pts[0][0]:
            q = pts[0]
        elif xq >= pts[-1][0]:
            q = pts[-1]
        else:
            q = pts[-1]
            for i in range(len(pts) - 1):
                if pts[i][0] <= xq <= pts[i + 1][0]:
                    den = pts[i + 1][0] - pts[i][0]
                    t = 0.0 if den < 1e-9 else (xq - pts[i][0]) / den
                    return (xq, pts[i][1] * (1 - t) + pts[i + 1][1] * t,
                            pts[i][2] * (1 - t) + pts[i + 1][2] * t,
                            pts[i][3] * (1 - t) + pts[i + 1][3] * t)
        return (xq, q[1], q[2], q[3])

    # Drainage gullies are omitted in MZ-08: footpaths stay 100% continuous (no
    # mid-sidewalk dark drain cutouts; road-gutter basins belong on GM_ASPHALT).

    # ------------------------------------------------------------------
    # B) Detailed Hessian Roadside Buildings
    # ------------------------------------------------------------------
    building_avoid_rects = []

    def make_house(
        name, x0, x1, z0, z1, floors, floor_h, roof, roof_mat, wall_mat, plinth_h,
        front_face, front_upper, front_ground, side_bays,
        door_u=None, chim_xy=None, gutter_faces=("S", "N"), stair_face=None, stair_u=None,
        balcony_face=None, balcony_bays=(1,), balcony_floors=(1,),
        garage_face=None, garage_u=None, garage_w=2.45, garage_h=2.15,
        curtain_face=None, door_canopy=True, frame_mat="WhiteFrameDE",
        door_mat="plinth_dark_de", roof_kiosk=False,
    ):
        fp = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        bld = scene.add_building(
            fp, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
            wall_mat=wall_mat, plinth_h=plinth_h, mask=True, collider=True, name=name,
        )
        building_avoid_rects.append((x0 - 0.05, x1 + 0.05, z0 - 0.05, z1 + 0.05))
        upper_floors = list(range(1, floors))
        if upper_floors and front_upper > 0:
            if curtain_face == front_face:
                bld.add_window_grid(front_face, floors=upper_floors, bays=front_upper,
                                    style="curtain_wall", recess=0.11)
            else:
                bld.add_window_grid(front_face, floors=upper_floors, bays=front_upper,
                                    style="casement_de", recess=0.10, frame_mat=frame_mat)
        if front_ground > 0:
            style_g = "curtain_wall" if curtain_face == front_face else "casement_de"
            bld.add_window_grid(front_face, floors=[0], bays=front_ground,
                                style=style_g, recess=0.10, frame_mat=frame_mat)
        for fn in ("S", "N", "E", "W"):
            if fn == front_face:
                continue
            if curtain_face == fn:
                bld.add_window_grid(fn, floors=list(range(floors)), bays=max(2, side_bays),
                                    style="curtain_wall", recess=0.11)
            elif garage_face == fn:
                continue
            else:
                nb = side_bays if fn in ("E", "W") else min(2, side_bays)
                if floors > 0 and nb > 0 and bld.faces.get(fn) is not None and bld.faces[fn]["L"] > 3.2:
                    bld.add_window_grid(fn, floors=list(range(floors)), bays=nb,
                                        style="casement_de", recess=0.10, frame_mat=frame_mat)
        if stair_face is not None:
            fr_s = bld._resolve_face(stair_face)
            su = fr_s["L"] * 0.5 if stair_u is None else stair_u
            bld.add_stairwell_bay(stair_face, center_u=su, width=2.35, top="flat", grid=(3, 8), frame_mat=frame_mat)
        if balcony_face is not None:
            bld.add_balcony_stack(
                balcony_face, bay_indices=list(balcony_bays), floors=list(balcony_floors),
                depth=0.80, style="metal_railing", parapet_h=1.00, flowers="none", frame_mat=frame_mat,
            )
        if garage_face is not None:
            gu = garage_u if garage_u is not None else bld.faces[garage_face]["L"] * 0.5
            add_garage_door_visible(scene, bld, garage_face, center_u=gu, width=garage_w, height=garage_h)
        if door_u is not None:
            add_recessed_entry_door(scene, bld, front_face, center_u=door_u, with_canopy=door_canopy,
                                    frame_mat="DarkMetalFrameDE", door_mat=door_mat)
        if roof in ("gable", "hip"):
            add_compact_gutter(scene, bld, faces=gutter_faces)
        if chim_xy is not None and roof in ("gable", "hip"):
            add_chimney(scene, bld, chim_xy[0], chim_xy[1])
        if roof_kiosk and roof == "flat":
            cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            y_r = bld.eave_y + 0.16
            # neat small roof hatch / skylight box (1.5 x 1.1 x 0.62 m)
            add_box_world(scene, cx - 0.75, cx + 0.75, y_r, y_r + 0.62, cz - 0.55, cz + 0.55,
                          side_mat=wall_mat, top_mat="concrete_conc")
            add_box_world(scene, cx - 0.82, cx + 0.82, y_r + 0.62, y_r + 0.68, cz - 0.62, cz + 0.62,
                          side_mat="concrete_conc", top_mat="concrete_conc")
        return bld

    # --- North-row Hessian houses (Altenbauner Strasse north side) ---
    # Altenbauner Strasse 33 (FSB x105.2..115.1, z-809..-802.1)
    make_house(
        "mz08_alt_str_33_wohnhaus", 105.20, 115.20, -808.85, -802.15,
        floors=3, floor_h=3.45, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.48, front_face="S", front_upper=3, front_ground=2, side_bays=2,
        door_u=5.0, chim_xy=(110.0, -805.5), gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1, 2),
    )
    # Altenbauner Strasse 37 (FSB x140.55..149.7, z-809..-797)
    make_house(
        "mz08_alt_str_37_wohnhaus", 140.55, 149.70, -808.85, -796.40,
        floors=3, floor_h=2.98, roof="gable", roof_mat="roof_slate_de", wall_mat="plaster_grey_de",
        plinth_h=0.61, front_face="S", front_upper=2, front_ground=2, side_bays=3,
        door_u=4.575, chim_xy=(145.125, -802.4), gutter_faces=("S", "N"),
    )
    # Altenbauner Strasse 39 (FSB x150.0..165.75, z-809..-794.75)
    make_house(
        "mz08_alt_str_39_doppelhaus", 150.01, 165.75, -808.85, -794.75,
        floors=3, floor_h=2.95, roof="hip", roof_mat="roof_clay_de", wall_mat="plaster_warm_de",
        plinth_h=0.59, front_face="S", front_upper=3, front_ground=2, side_bays=3,
        door_u=7.87, chim_xy=(157.88, -801.8), gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1, 2),
    )
    # Altenbauner Strasse 39A modern bungalow (FSB x176.2..190.0, z-808.85..-796.05)
    make_house(
        "mz08_alt_str_39a_bungalow", 176.21, 190.00, -808.85, -796.05,
        floors=1, floor_h=3.30, roof="flat", roof_mat="roof_slate_de", wall_mat="plaster_grey_de",
        plinth_h=0.55, front_face="S", front_upper=0, front_ground=2, side_bays=3,
        door_u=6.895, chim_xy=None, gutter_faces=(),
        curtain_face="W", door_canopy=True, frame_mat="DarkMetalFrameDE",
        roof_kiosk=True,
    )
    # Altenbauner Strasse 39A garage (FSB x171.0..175.9, z-808.85..-804.45)
    make_house(
        "mz08_alt_str_39a_garage", 171.00, 175.35, -808.85, -804.45,
        floors=1, floor_h=2.28, roof="flat", roof_mat="roof_slate_de", wall_mat="concrete_conc",
        plinth_h=0.12, front_face="S", front_upper=0, front_ground=0, side_bays=1,
        door_u=None, chim_xy=None, gutter_faces=(),
        garage_face="S", garage_u=2.175, garage_w=2.55, garage_h=2.15,
    )
    # Altenbauner Strasse 41 garage (FSB x192.3..196.15, z-808.25..-799.75)
    make_house(
        "mz08_alt_str_41_garage", 191.75, 195.60, -808.25, -799.75,
        floors=1, floor_h=3.20, roof="flat", roof_mat="roof_slate_de", wall_mat="concrete_conc",
        plinth_h=0.25, front_face="S", front_upper=0, front_ground=0, side_bays=2,
        door_u=None, chim_xy=None, gutter_faces=(),
        garage_face="S", garage_u=1.925, garage_w=2.45, garage_h=2.35,
    )
    # Altenbauner Strasse 41A annex (FSB shard x196.5..200.8, z-808.85..-799.6)
    make_house(
        "mz08_alt_str_41a_annex", 196.50, 200.80, -808.85, -799.60,
        floors=1, floor_h=2.78, roof="flat", roof_mat="roof_slate_de", wall_mat="brick_sand_de",
        plinth_h=0.54, front_face="S", front_upper=0, front_ground=0, side_bays=2,
        door_u=2.15, chim_xy=None, gutter_faces=(),
        door_canopy=True, frame_mat="WhiteFrameDE",
    )

    # --- Strip roadside residential houses (south of road 172764 / K1) ---
    # S2: traditional warm stucco gable house x145.2..161.8, z-690.6..-680.6
    make_house(
        "mz08_altenritter_strip_haus_02", 145.20, 161.80, -690.60, -680.60,
        floors=2, floor_h=3.15, roof="gable", roof_mat="roof_slate_de", wall_mat="plaster_cream_de",
        plinth_h=0.39, front_face="N", front_upper=3, front_ground=2, side_bays=2,
        door_u=8.30, chim_xy=(153.5, -685.8), gutter_faces=("N", "S"),
        balcony_face="N", balcony_bays=(1,), balcony_floors=(1,),
    )
    # S3: red brick townhouse x163.8..179.8, z-692.8..-681.4
    make_house(
        "mz08_altenritter_strip_haus_03", 163.80, 179.80, -692.80, -681.40,
        floors=2, floor_h=3.05, roof="hip", roof_mat="roof_clay_de", wall_mat="brick_red_de",
        plinth_h=0.40, front_face="N", front_upper=3, front_ground=2, side_bays=2,
        door_u=8.00, chim_xy=(171.8, -687.1), gutter_faces=("N", "S"),
        balcony_face="N", balcony_bays=(1,), balcony_floors=(1,),
    )
    # S4: modern 3-storey stucco + full-height glazed stairwell x181.8..196.4, z-692.6..-681.2
    make_house(
        "mz08_altenritter_strip_haus_04", 181.80, 196.40, -692.60, -681.20,
        floors=3, floor_h=2.92, roof="flat", roof_mat="roof_slate_de", wall_mat="plaster_warm_de",
        plinth_h=0.38, front_face="N", front_upper=3, front_ground=2, side_bays=2,
        door_u=7.30, chim_xy=None, gutter_faces=(),
        stair_face="E", stair_u=5.7,
        door_canopy=True, frame_mat="DarkMetalFrameDE", roof_kiosk=True,
    )

    # ------------------------------------------------------------------
    # C) Entrance walkways, forecourts and garage driveways
    # ------------------------------------------------------------------
    WALK_LIFT = 0.022
    # North row house walkways (face S at z1 -> south to K3 outer edge)
    for wname, xd, z_face, w_half in [
        ("walk_b33", 110.20, -802.15, 1.15),
        ("walk_b37", 145.125, -796.40, 1.15),
        ("walk_b39", 157.88, -794.75, 1.15),
        ("walk_b39a", 183.105, -796.05, 1.15),
        ("walk_b41a", 198.65, -799.60, 0.90),
    ]:
        # Start beyond entry steps/canopy (1.15 m from face) so flush cobble
        # aprons never weld onto facade details in physics QA.
        z0 = z_face + 1.15
        # overlap 5 cm into the paver band measured from the true sw_out edge
        z1 = k3_outer_z(xd) - 0.05
        add_flush_apron(scene, (xd - w_half, xd + w_half, z0, z1),
                        mat=COBBLE_MAT, grid_step=1.2, name=wname, lift=WALK_LIFT)
    # Garage driveways (garage face S -> K3 outer edge, cobble)
    for wname, xd, z_face, w_half in [
        ("drive_b39a_garage", 173.175, -804.45, 1.55),
        ("drive_b41_garage", 193.675, -799.75, 1.445),
    ]:
        z0 = z_face + 1.05
        z1 = k3_outer_z(xd) - 0.05
        add_flush_apron(scene, (xd - w_half, xd + w_half, z0, z1),
                        mat=COBBLE_MAT, grid_step=1.2, name=wname, lift=WALK_LIFT)

    # Strip houses (face N at z0 -> north to K1 outer edge)
    def k1_walk_z0(xc, half_w):
        xs = np.linspace(xc - half_w, xc + half_w, 7)
        return min(k1_outer_z(float(x)) for x in xs) - 0.12

    strip_specs = [
        ("S2", 145.5, 161.5, 153.50, 1.15, -690.60, 150.8, 156.2, -692.60),
        ("S3", 164.1, 179.5, 171.80, 1.15, -692.80, 169.0, 174.6, -695.03),
        ("S4", 182.1, 196.1, 189.10, 1.15, -692.60, 186.3, 191.9, -694.83),
    ]
    for tag, px0, px1, dxc, hw, z_face, qx0, qx1, pad_z0 in strip_specs:
        # entrance pad right at house front
        add_flush_apron(scene, (qx0, qx1, pad_z0, z_face - 0.03),
                        mat=COBBLE_MAT, grid_step=1.4, name=f"pad_{tag.lower()}", lift=WALK_LIFT)
        # continuous walkway from sidewalk outer edge to pad north edge (edge-to-edge, no overlap)
        wz0 = k1_walk_z0(dxc, hw)
        add_flush_apron(scene, (dxc - hw, dxc + hw, wz0, pad_z0),
                        mat=COBBLE_MAT, grid_step=1.3, name=f"walk_{tag.lower()}", lift=WALK_LIFT)

    # ------------------------------------------------------------------
    # D) Grounded sandstone garden wall (fixed collider yaw)
    # ------------------------------------------------------------------
    add_retaining_wall(scene, [(144.10, -690.40), (144.10, -678.40)],
                       thickness=0.32, top_offset=0.24, min_height=0.62,
                       mat="stone_wall_de", cap_mat="granite_de", name="wall_strip_west")

    # ------------------------------------------------------------------
    # E) Pure leaf-card alpha-MASK hedges (ZERO solid cores!)
    # ------------------------------------------------------------------
    hedge_specs = [
        ("hedge_strip_rear", [(144.60, -678.00), (197.20, -678.00)], 1.22, 0.82, 801),
        ("hedge_div_s2_s3", [(162.80, -692.20), (162.80, -681.60)], 1.10, 0.74, 802),
        ("hedge_div_s3_s4", [(180.80, -692.20), (180.80, -681.60)], 1.10, 0.74, 803),
        ("hedge_strip_west", [(143.20, -690.40), (143.20, -678.60)], 1.08, 0.70, 804),
        ("hedge_b37_w", [(136.20, -793.30), (143.45, -793.30)], 1.10, 0.70, 805),
        ("hedge_b37_e", [(146.85, -793.30), (148.60, -793.30)], 1.10, 0.70, 815),
        ("hedge_b39_w", [(150.60, -792.10), (156.20, -792.10)], 1.06, 0.70, 806),
        ("hedge_b39_e", [(159.60, -792.10), (165.40, -792.10)], 1.06, 0.70, 816),
        ("hedge_b33_w", [(105.70, -799.70), (108.60, -799.70)], 1.04, 0.66, 807),
        ("hedge_b33_e", [(111.80, -799.70), (113.80, -799.70)], 1.04, 0.66, 817),
    ]
    avoid = list(building_avoid_rects)
    # add walkway / driveway corridor rects to hedge avoidance
    avoid += [
        (108.9, 111.5, -802.5, -795.5), (143.8, 146.5, -796.8, -790.8),
        (156.5, 159.3, -795.2, -789.5), (171.6, 175.3, -804.8, -787.5),
        (181.7, 184.5, -796.4, -786.9), (197.5, 199.8, -800.0, -785.0),
        (192.5, 196.0, -800.1, -785.2),
    ]
    for hname, hpts, hh, hw, hseed in hedge_specs:
        # verify centerline off asphalt
        ok_line = True
        for i in range(len(hpts) - 1):
            x0, z0 = hpts[i]
            x1, z1 = hpts[i + 1]
            Lh = math.hypot(x1 - x0, z1 - z0)
            ns = max(1, int(ceil_div(Lh, 0.45)))
            for k in range(ns + 1):
                t = k / float(ns)
                x = x0 + (x1 - x0) * t
                z = z0 + (z1 - z0) * t
                if is_asphalt(scene.fsb, x, z):
                    ok_line = False
                    break
            if not ok_line:
                break
        if not ok_line:
            print(f"  [mz08] hedge skip (asphalt): {hname}")
            continue
        nc = add_pure_leaf_hedge(scene, hpts, height=hh, width=hw, seed=hseed,
                                 spacing=0.92, name=hname, avoid_rects=avoid)
        print(f"  [mz08] hedge {hname}: cards={nc}")

    # ------------------------------------------------------------------
    # F) Streetlamps and StVO signs
    # ------------------------------------------------------------------
    l1x = 131.0
    l1z = k3_outer_z(l1x) - 0.40
    add_mz08_lamp(scene, l1x, l1z, height=8.0, arm_dir_deg=-90.0)
    l2x = 164.0
    l2z = k3_outer_z(l2x) - 0.40
    add_mz08_lamp(scene, l2x, l2z, height=8.0, arm_dir_deg=-90.0)
    l3x = 178.0
    l3z = k1_outer_z(l3x) + 0.45
    add_mz08_lamp(scene, l3x, l3z, height=8.0, arm_dir_deg=90.0)
    l4x = 198.0
    l4z = k2e_outer_z(l4x) + 0.45
    add_mz08_lamp(scene, l4x, l4z, height=8.0, arm_dir_deg=90.0)

    s1 = (133.0, k3_outer_z(133.0) - 0.32)
    add_stvo_sign_shaped(scene, s1, yaw=180.0, code="Z274-30", height=2.32)
    MZ08_TELEMETRY["signs"].append({"code": "Z274-30", "xz": [round(s1[0], 2), round(s1[1], 2)]})
    s2 = (190.2, k3_outer_z(190.2) - 0.32)
    add_stvo_sign_shaped(scene, s2, yaw=0.0, code="Z205", height=2.30)
    MZ08_TELEMETRY["signs"].append({"code": "Z205", "xz": [round(s2[0], 2), round(s2[1], 2)]})

    # ------------------------------------------------------------------
    # G) Native Tree Instances (mz08_tree_* prefix, 0 baked 3D trees)
    # ------------------------------------------------------------------
    tree_specs = [
        ((78.0, -680.5), "linden", 0.80, 20.0),
        ((93.0, -679.6), "birch", 0.78, 140.0),
        ((85.0, -687.0), "oak", 0.82, 250.0),
        ((136.5, -684.2), "linden", 0.80, 70.0),
        ((99.5, -801.4), "linden", 0.78, 190.0),
        ((168.2, -801.4), "birch", 0.80, 310.0),
        ((206.0, -690.5), "oak", 0.84, 45.0),
        ((216.5, -691.2), "linden", 0.78, 115.0),
    ]
    for ti, (pt, sp, sc, yw) in enumerate(tree_specs, start=1):
        add_mz08_tree(scene, ti, pt, species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    return scene


def ceil_div(a, b):
    return int(math.ceil(float(a) / float(b)))


# ==============================================================================
# Custom compaction loop (<= 2.50 MiB) hooked into mapkit.verify
# ==============================================================================

def _export_raw_and_compact_custom(scene, out_glb, max_mib=2.50):
    import bpy
    mk_verify._flush_scene(scene)
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
    print(f"  [mz08] {scene.name}: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, {scene.mesh.triangle_count()} tris")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    raw_glb = out_glb + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    final_sz = None
    orig_sz = None
    last_err = None
    for jq, max_op in ((86, 448), (82, 448), (78, 384), (74, 384), (70, 320), (64, 320),
                       (60, 256), (56, 256), (52, 192), (48, 192), (44, 160)):
        try:
            orig_sz, final_sz = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=448, jpeg_quality=jq,
            )
            print(f"  [mz08] compacted with jq={jq} max_opaque={max_op} -> {final_sz/1048576.0:.3f} MiB")
            last_err = None
            break
        except AssertionError as e:
            last_err = e
            print(f"  [mz08] compact retry jq={jq} max_opaque={max_op}: {e}")
            continue
    if last_err is not None:
        raise last_err
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    scene.last_glb_path = out_glb
    return orig_sz, final_sz


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    mk_verify._export_raw_and_compact = _export_raw_and_compact_custom
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz08_telemetry"] = MZ08_TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-08 ALTENRITTER NW -- BUILD & HARD-GATE REPORT")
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
    print(f"  Parking/Wheel Sink: max_above_fsb={rep['max_parking_above_fsb_m']:.4f} m | wheel_sink={rep['wheel_sink_m']:.4f} m")
    print(f"  Lamps / Dedup     : {rep['lamp_count']} placed | min_sep={rep['min_lamp_sep_m']} m (>= 10.0 m)")
    print(f"  Masks             : {len(rep['masks'])} | Overlaps={rep['mask_overlaps']}")
    print(f"  Collision Boxes   : {len(rep['collision_boxes'])}")
    print(f"  Native Trees      : {len(rep['tree_instances'])} ({[t['id'] for t in rep['tree_instances'][:3]]}...)")
    print(f"  Kerb Profiles     : {json.dumps(MZ08_TELEMETRY['kerb_profiles'])}")
    print(f"  Hedges            : {len(MZ08_TELEMETRY['hedges'])} runs | cards={sum(h['n_cards'] for h in MZ08_TELEMETRY['hedges'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
