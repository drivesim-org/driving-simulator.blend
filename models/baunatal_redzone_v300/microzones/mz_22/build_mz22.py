#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz22.py -- High-precision 1:1 Microzone MZ-22 (Birkenallee West / Nordhoff Mid,
wx in [945, 1075], wz in [-285, -165], center 51.254614, 9.415668).

Builds a rich Hessian residential streetscape with 10 detailed apartment/single-family
buildings using THA7WindowAtlasDE recessed windows and collision-safe balconies
(outside windows), wave-free granite curbs & paver footpaths via redzone_curb_smooth.py
with strict fsb_kerb + 0.03 m clearance, flush cobble courtyard aprons, sandstone
retaining walls, organic alpha-MASK hedges, recessed entry doors, steel sectional
garage doors, chimneys, compact eave gutters, streetlamps, StVO signs, and native
mz22_tree_* tree instances (0 baked 3D trees in GLB, 0 Cyrillic, <= 2.50 MiB).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_22/build_mz22.py
"""

import json
import math
import os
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
import redzone_curb_smooth as rcs
from mapkit import MapScene
from mapkit.terrain_math import (
    sample_ground_y,
    sample_road_or_ground_y_safe,
    footprint_min_ground_y,
    is_asphalt,
)
from mapkit.architecture import _face_pt, _emit_face_quad, _emit_face_box, _ensure_ccw_xz, _emit_face_entry_portal
from mapkit.streets import _emit_oriented_curb_strip, _add_vertical_cap

TILES = [(401, 399), (402, 399)]
ANCHOR_XZ = (1010.0, -225.0)
RADIUS = 165.0
BBOX = (945.0, 1075.0, -285.0, -165.0)
CENTER_LAT = 51.254614
CENTER_LON = 9.415668

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz22_birkenallee_west.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz22_manifest.json")

MZ22_TELEMETRY = {
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "parking_aprons": [],
}


# ==============================================================================
# 1. Anti-wave Bevelled Granite Curb + Paver Footpath (strict fsb_kerb + 0.03 m)
# ==============================================================================

def _smooth_majorized_envelope(s, raw, sigma_m, clearance_floor=0.032):
    y = rcs._gaussian_smooth_arc(s, raw, sigma_m)
    y = rcs._savitzky_golay_5(s, y, passes=2)
    for _ in range(60):
        y = np.maximum(y, raw)
        y = rcs._gaussian_smooth_arc(s, y, 2.2)
    y = rcs._savitzky_golay_5(s, y, passes=2)
    y = np.maximum(y, raw)
    return y


def _resample_polyline_xz(pts, step_m=2.0):
    """Insert intermediate stations only on long straight spans (> step_m) so
    gentle terrain profile smoothing has enough samples without exploding vertex count."""
    out = [pts[0]]
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 1e-3:
            continue
        n = max(1, int(math.ceil(L / step_m)))
        for k in range(1, n + 1):
            t = k / float(n)
            out.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    return out


def _chaikin_corner_smooth(pts, iters=1, corner_radius_m=2.2):
    """Round only genuine bends (turn > 12 deg) with gentle 3-point arcs, leaving
    straight run vertices untouched to keep mesh compact and edges buttery."""
    if len(pts) < 3 or iters <= 0:
        return pts
    out = [pts[0]]
    n = len(pts)
    for i in range(1, n - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        v1x, v1z = b[0] - a[0], b[1] - a[1]
        v2x, v2z = c[0] - b[0], c[1] - b[1]
        l1 = math.hypot(v1x, v1z) or 1.0
        l2 = math.hypot(v2x, v2z) or 1.0
        cosang = max(-1.0, min(1.0, (v1x * v2x + v1z * v2z) / (l1 * l2)))
        ang = math.acos(cosang)
        if ang < math.radians(12.0):
            out.append(b)
            continue
        r = min(corner_radius_m, 0.38 * l1, 0.38 * l2)
        p_pre = (b[0] - v1x / l1 * r, b[1] - v1z / l1 * r)
        p_post = (b[0] + v2x / l2 * r, b[1] + v2z / l2 * r)
        # quadratic Bezier arc embedded through the corner
        out.append(p_pre)
        for k in (0.25, 0.5, 0.75):
            t = k
            qx = (1 - t) ** 2 * p_pre[0] + 2 * (1 - t) * t * b[0] + t ** 2 * p_post[0]
            qz = (1 - t) ** 2 * p_pre[1] + 2 * (1 - t) * t * b[1] + t ** 2 * p_post[1]
            out.append((qx, qz))
        out.append(p_post)
    out.append(pts[-1])
    # drop near-duplicates
    clean = [out[0]]
    for p in out[1:]:
        if math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 0.12:
            clean.append(p)
    return clean



def _resample_uniform_arc(pts, step_m=1.0):
    """Resample a smoothed polyline at uniform arc-length spacing so curvature
    measurements remain well-conditioned and vertex count stays compact."""
    if len(pts) < 2:
        return pts
    cum = [0.0]
    for i in range(len(pts) - 1):
        cum.append(cum[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
    total = cum[-1]
    if total < 1e-3:
        return pts
    n = max(2, int(round(total / float(step_m))) + 1)
    out = []
    j = 0
    for k in range(n):
        s_t = total * k / float(n - 1)
        while j < len(pts) - 2 and cum[j + 1] < s_t:
            j += 1
        seg = max(1e-6, cum[j + 1] - cum[j])
        t = max(0.0, min(1.0, (s_t - cum[j]) / seg))
        out.append((pts[j][0] + (pts[j + 1][0] - pts[j][0]) * t,
                    pts[j][1] + (pts[j + 1][1] - pts[j][1]) * t))
    out[0] = pts[0]
    out[-1] = pts[-1]
    return out

def _offset_polyline_side(pts, side, dist=0.06):
    """Offset a boundary polyline slightly outward onto the footpath side so no
    curb vertex or profile station ever touches a live GM_ASPHALT triangle."""
    sgn = 1.0 if float(side) >= 0.0 else -1.0
    out = []
    n = len(pts)
    for i, (px, pz) in enumerate(pts):
        i0 = max(0, i - 1); i1 = min(n - 1, i + 1)
        tx = pts[i1][0] - pts[i0][0]; tz = pts[i1][1] - pts[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tl * sgn, tx / tl * sgn
        out.append((px + nx * dist, pz + nz * dist))
    return out


def _local_road_y(fsb, wx, wz, r=2.2):
    """Exact local GM_ASPHALT (mat==0) elevation near a curb boundary station.
    Only searches cells intersecting a small disc (never a far 12 m fallback that
    climbs hills and pushes curb tops 0.5 m above adjacent pavement)."""
    cell = 4.0
    cx0 = int(math.floor((wx - r) / cell))
    cx1 = int(math.floor((wx + r) / cell))
    cz0 = int(math.floor((wz - r) / cell))
    cz1 = int(math.floor((wz + r) / cell))
    ys = []
    for cx in range(cx0, cx1 + 1):
        for cz in range(cz0, cz1 + 1):
            for tid in fsb.grid.get((cx, cz), ()):
                if fsb.tri_mats[tid] != 0:
                    continue
                y = fsb._bary_tri_y(fsb.tris[tid], wx, wz)
                if y is not None:
                    ys.append(float(y))
    if ys:
        return max(ys)
    best = None
    bd = r * r
    for cx in range(cx0, cx1 + 1):
        for cz in range(cz0, cz1 + 1):
            for tid in fsb.grid.get((cx, cz), ()):
                if fsb.tri_mats[tid] != 0:
                    continue
                tri = fsb.tris[tid]
                mx = float(tri[:, 0].mean())
                mz = float(tri[:, 2].mean())
                d2 = (mx - wx) ** 2 + (mz - wz) ** 2
                if d2 <= bd:
                    bd = d2
                    best = float(tri[:, 1].mean())
    if best is not None:
        return best
    return float(fsb.surface_y(wx, wz, mode="max_ground"))


def add_smooth_curb_and_footpath(
    scene, pts_xz, side=+1, foot_w=1.6, curb_w=0.18, curb_h=0.12,
    paver="concrete_block_de", style="BordsteinGranitDE", kerb_clear=0.036, name="curb",
    uv_paver_m=1.00, uv_curb_m=1.00, smooth_corners=0, offset_out=0.025,
):
    """Anti-wave beveled German Hochbordstein granite kerb + interlocking paver
    footpath along pts_xz (MAP-01, MAP-07).
    - BordsteinGranitDE 1.0 m stone texture with strict metric (s_along, z_up) UVs.
    - Curb sits flush at GM_ASPHALT boundary (offset_out=0) with buried road-side
      skirt (-0.25 m) so no green grass strips peek between asphalt and curb.
    - 3 cm chamfer bevel + flat top + buried outer skirt; sidewalk top strictly
      +0.036..+0.044 m above raw FSB sidewalk plane (zero Z-fighting).
    """
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if offset_out > 0.0:
        pts = _offset_polyline_side(pts, side, dist=offset_out)
    pts = _resample_polyline_xz(pts, step_m=3.0)
    if smooth_corners > 0:
        pts = _chaikin_corner_smooth(pts, iters=smooth_corners)
    pts = _resample_uniform_arc(pts, step_m=1.25)
    # Nudge any resampled station that landed on live GM_ASPHALT outward by 5 cm
    # steps so road_hits == 0 while curb stays within 2.5-4.5 cm of asphalt edge.
    sgn_g = 1.0 if float(side) >= 0.0 else -1.0
    pts_fix = []
    target_gap = 0.020
    for i, (px, pz) in enumerate(pts):
        i0 = max(0, i - 1); i1 = min(len(pts) - 1, i + 1)
        tx = pts[i1][0] - pts[i0][0]; tz = pts[i1][1] - pts[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = (-tz / tl) * sgn_g, (tx / tl) * sgn_g
        # Snap directly onto live GM_ASPHALT edge: walk to boundary then 2.0 cm outside
        if is_asphalt(scene.fsb, px, pz):
            k = 0
            while is_asphalt(scene.fsb, px, pz) and k < 80:
                px += nx * 0.03; pz += nz * 0.03; k += 1
            px += nx * target_gap; pz += nz * target_gap
        else:
            d = 0.0
            for k in range(1, 110):
                d = k * 0.03
                if is_asphalt(scene.fsb, px - nx * d, pz - nz * d):
                    break
            else:
                d = -1.0
            if d > 0.10:
                px += nx * (d - target_gap); pz += nz * (d - target_gap)
            elif 0.0 < d < target_gap - 0.006:
                px += nx * (target_gap - d); pz += nz * (target_gap - d)
        pts_fix.append((px, pz))
    pts = pts_fix
    prof = rcs.smooth_curb_profile(scene.fsb, pts, curb_h=curb_h, sigma_m=5.5, max_curv=0.015)
    p_xz = prof["pts_xz"]
    s = prof["s"]
    n = len(p_xz)
    if n < 2:
        raise ValueError(f"Curb {name} requires at least 2 points")

    normals = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = float(p_xz[i1, 0] - p_xz[i0, 0])
        tz = float(p_xz[i1, 1] - p_xz[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        normals.append((-tz / tl, tx / tl, tx / tl, tz / tl))

    # Max FSB ground height across the full curb + footpath cross-section band
    sgn = 1.0 if float(side) >= 0.0 else -1.0
    raw_fsb = np.zeros(n)
    road_near = np.zeros(n)
    for i, (wx, wz) in enumerate(p_xz):
        nx, nz, tx, tz = normals[i]
        wy_here = float(scene.fsb.hgt_at(float(wx), float(wz)))
        vals = []
        for d in (-0.05, 0.0, 0.08, 0.30, 0.65, 1.0, float(foot_w), float(foot_w) + 0.20):
            for stv in (-0.15, 0.0, 0.15):
                px = float(wx) + nx * sgn * d + tx * stv
                pz = float(wz) + nz * sgn * d + tz * stv
                yy = float(scene.fsb.surface_y(px, pz, mode="max_ground"))
                if yy > wy_here + 75.0:
                    yy = wy_here
                vals.append(yy)
        raw_fsb[i] = max(vals)
        road_near[i] = _local_road_y(scene.fsb, float(wx), float(wz))

    # Median-of-5 despike, smooth road/ground profile, curvature clamp, then rigid
    # upward shift so every station is strictly >= raw_fsb + kerb_clear (zero Z-fighting)
    # while keeping curvature <= 0.0125 1/m (never wavy, never oscillating).
    raw_med = raw_fsb.copy()
    if n >= 5:
        for i in range(2, n - 2):
            raw_med[i] = float(np.median(raw_fsb[i - 2 : i + 3]))
    y_prof = rcs._gaussian_smooth_arc(s, raw_med, 2.0)
    y_prof = rcs._savitzky_golay_5(s, y_prof, passes=2)
    y_prof = rcs._clamp_curvature(s, y_prof, max_curv=0.0125, max_iters=800)
    need = raw_fsb + float(kerb_clear)
    shift = float(np.max(need - y_prof))
    if shift > 0.0:
        y_prof = y_prof + shift + 0.0015
    y_top = np.maximum(y_prof, need)
    y_lo = raw_fsb + float(kerb_clear)
    y_hi = y_top.copy()
    y_top = np.clip(y_top, y_lo, y_hi)

    d1 = np.diff(y_top) / np.maximum(np.diff(s), 1e-4)
    if len(d1) >= 2:
        d2 = 2.0 * np.diff(d1) / (np.diff(s)[1:] + np.diff(s)[:-1])
        max_curv_fine = float(np.max(np.abs(d2)))
    else:
        max_curv_fine = 0.0
    nbin = max(2, int(math.ceil(float(s[-1] - s[0]) / 1.0)) + 1)
    bu = np.linspace(float(s[0]), float(s[-1]), nbin)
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
        "y_road": np.minimum(road_near, y_top - 0.08),
        "y_top": y_top,
    })
    MZ22_TELEMETRY["kerb_profiles"].append({
        "name": name,
        "length_m": round(float(s[-1] - s[0]), 2),
        "max_curv_fine": round(max_curv_fine, 5),
        "max_curv_1m": round(max_curv_1m, 5),
        "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4),
        "max_gap_vs_fsb_kerb_m": round(max_gap, 4),
    })

    sgn = 1.0 if float(side) >= 0.0 else -1.0
    assert max_curv_1m <= 0.015 and max_curv_fine <= 0.015, f"Wavy curb {name}: curv={max_curv_1m}/{max_curv_fine}"
    assert max_step_1m <= 0.04, f"Wavy curb {name}: step={max_step_1m}"
    assert min_gap >= 0.034, f"Curb {name} below fsb_sidewalk+0.034: {min_gap}"

    bev = min(0.03, float(curb_w) * 0.25)
    n_side = [(normals[i][0] * sgn, normals[i][1] * sgn) for i in range(n)]
    n_road = [(-normals[i][0] * sgn, -normals[i][1] * sgn) for i in range(n)]

    # Road-side buried skirt at asphalt edge (covers FSB kerb slope down -0.25 m)
    in_bot = [(float(p_xz[i, 0]), min(float(road_near[i]), float(y_top[i]) - float(curb_h)) - 0.25,
               float(p_xz[i, 1])) for i in range(n)]
    in_top = [(float(p_xz[i, 0]), float(y_top[i]) - bev, float(p_xz[i, 1])) for i in range(n)]
    bev_top = [(float(p_xz[i, 0]) + n_side[i][0] * bev, float(y_top[i]),
                float(p_xz[i, 1]) + n_side[i][1] * bev) for i in range(n)]
    curb_out = [(float(p_xz[i, 0]) + n_side[i][0] * curb_w, float(y_top[i]),
                 float(p_xz[i, 1]) + n_side[i][1] * curb_w) for i in range(n)]
    sw_out = [(float(p_xz[i, 0]) + n_side[i][0] * foot_w, float(y_top[i]) + 0.008,
               float(p_xz[i, 1]) + n_side[i][1] * foot_w) for i in range(n)]
    sw_bot = [(sw_out[i][0], min(float(road_near[i]), float(y_top[i]) - float(curb_h)) - 0.25, sw_out[i][2])
              for i in range(n)]

    # Beveled granite curb (riser -> 3 cm chamfer -> flat top) all metric (s, z) UVs
    _emit_oriented_curb_strip(scene, in_bot, in_top, "BordsteinGranitDE", n_road, uv_s=uv_curb_m, v_from_z=True)
    _emit_oriented_curb_strip(scene, in_top, bev_top, "BordsteinGranitDE", n_road, uv_s=uv_curb_m, v_from_z=True)
    _emit_oriented_curb_strip(scene, bev_top, curb_out, "BordsteinGranitDE", n_road, uv_s=uv_curb_m, v_from_z=False)
    # Paver footpath top + buried outer skirt
    _emit_oriented_curb_strip(scene, curb_out, sw_out, paver, n_side, uv_s=float(scene.mesh.uv_meters), v_from_z=False)
    _emit_oriented_curb_strip(scene, sw_bot, sw_out, paver, n_side, uv_s=float(scene.mesh.uv_meters), v_from_z=True)

    # Low closed end caps
    _add_vertical_cap(scene, curb_out[0], sw_out[0], in_bot[0], sw_bot[0],
                      (-(p_xz[1, 0] - p_xz[0, 0]), -(p_xz[1, 1] - p_xz[0, 1])), "BordsteinGranitDE")
    _add_vertical_cap(scene, curb_out[-1], sw_out[-1], in_bot[-1], sw_bot[-1],
                      (p_xz[-1, 0] - p_xz[-2, 0], p_xz[-1, 1] - p_xz[-2, 1]), "BordsteinGranitDE")
    return prof


# ==============================================================================
# 2. Retaining Wall (sandstone blocks, buried skirt, collider)
# ==============================================================================

def add_retaining_wall(scene, pts_xz, thickness=0.36, top_offset=0.24, min_height=0.70,
                       mat="stone_wall_de", cap_mat="granite_de", name="retaining_wall"):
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
        yaw_deg = math.degrees(math.atan2(dx, dz))
        mid_x, mid_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)

        corners = [
            (x0 + nx * hw, z0 + nz * hw),
            (x1 + nx * hw, z1 + nz * hw),
            (x1 - nx * hw, z1 - nz * hw),
            (x0 - nx * hw, z0 - nz * hw),
        ]
        if any(is_asphalt(scene.fsb, cx, cz) for cx, cz in corners + [(mid_x, mid_z)]):
            continue

        b_pts = [(cx, y_base, cz) for cx, cz in corners]
        t_pts = [(cx, y_top, cz) for cx, cz in corners]
        lb = [scene.to_local(*p) for p in b_pts]
        lt = [scene.to_local(*p) for p in t_pts]

        def emit_side(a0, b0, a1, b1, out2, mat_name):
            e1 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
            e2 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fny = e1[2] * e2[0] - e1[0] * e2[2]
            pl = (a0, b0, b1, a1) if (fnx * out2[0] + fny * out2[1] >= 0.0) else (a0, a1, b1, b0)
            u_len = math.hypot(e1[0], e1[1]) / scene.mesh.uv_meters
            v_len = max(0.2, wall_h / scene.mesh.uv_meters)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                                uvs=[(0, 0), (u_len, 0), (u_len, v_len), (0, v_len)], smooth=False)

        lnx, lny = nx, -nz
        emit_side(lb[0], lb[1], lt[0], lt[1], (lnx, lny), mat)
        emit_side(lb[3], lb[2], lt[3], lt[2], (-lnx, -lny), mat)
        ltx, lty = -dx, dz
        emit_side(lb[0], lb[3], lt[0], lt[3], (-ltx, -lty), mat)
        emit_side(lb[1], lb[2], lt[1], lt[2], (ltx, lty), mat)

        top_quad = [lt[0], lt[1], lt[2], lt[3]]
        e1 = (lt[1][0] - lt[0][0], lt[1][1] - lt[0][1], 0.0)
        e2 = (lt[3][0] - lt[0][0], lt[3][1] - lt[0][1], 0.0)
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            top_quad = [lt[0], lt[3], lt[2], lt[1]]
        u_uv = L / scene.mesh.uv_meters
        v_uv = thickness / scene.mesh.uv_meters
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in top_quad], cap_mat,
                            uvs=[(0, 0), (u_uv, 0), (u_uv, v_uv), (0, v_uv)], smooth=False)

        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        ok_box = True
        for su in (-0.45, 0.0, 0.45):
            for sv in (-0.45, 0.0, 0.45):
                sx = mid_x + su * L * ca - sv * thickness * sa
                sz = mid_z + su * L * sa + sv * thickness * ca
                if is_asphalt(scene.fsb, sx, sz):
                    ok_box = False
                    break
            if not ok_box:
                break
        if ok_box:
            scene.register_collision_box(
                f"{scene.name}_{name}_{i:02d}", "wall", mid_x, mid_z, L, thickness,
                yaw_deg, gmin, wall_h,
            )


# ==============================================================================
# 3. Flush Cobble Apron (strictly <= +0.022 m above FSB)
# ==============================================================================

def add_flush_cobble_apron(scene, rect_xz, mat="cobble_cool_de", grid_step=1.8, name="apron"):
    x0, x1, z0, z1 = [float(v) for v in rect_xz]
    nx = max(2, int(math.ceil((x1 - x0) / grid_step)))
    nz = max(2, int(math.ceil((z1 - z0) / grid_step)))
    pts = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        row = []
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz
            gy = sample_road_or_ground_y_safe(scene.fsb, x, z)
            row.append((x, gy + 0.022, z))
        pts.append(row)

    inv_uv = 1.0 / scene.mesh.uv_meters
    max_above = 0.0
    for i in range(nx):
        for j in range(nz):
            p00, p10 = pts[i][j], pts[i + 1][j]
            p11, p01 = pts[i + 1][j + 1], pts[i][j + 1]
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

    for i in range(nx + 1):
        for j in range(nz + 1):
            p = pts[i][j]
            gy = sample_road_or_ground_y_safe(scene.fsb, p[0], p[2])
            max_above = max(max_above, p[1] - gy)
    scene.parking_surfaces.append({
        "uaabb": [x0, x1, z0, z1],
        "max_above_fsb_m": round(max_above, 4),
        "bays": 0,
        "samples": [],
    })
    MZ22_TELEMETRY["parking_aprons"].append({"name": name, "rect": [x0, x1, z0, z1], "max_above_fsb_m": round(max_above, 4)})


# ==============================================================================
# 4. Hessian Detail Helpers: Chimney, Gutter, Recessed Door/Garage
# ==============================================================================

def add_chimney(scene, bld, cx, cz, width=0.62, depth=0.50, above_ridge=1.05, mat="brick_red_de"):
    y_eave = bld.eave_y
    y_ridge = y_eave + bld.roof_h
    y_bot = y_ridge - 0.65
    y_top = y_ridge + above_ridge
    hw, hd = 0.5 * width, 0.5 * depth
    bx0, bx1 = cx - hw, cx + hw
    bz0, bz1 = cz - hd, cz + hd
    corners = [(bx0, bz0), (bx1, bz0), (bx1, bz1), (bx0, bz1)]
    lb = [scene.to_local(x, y_bot, z) for x, z in corners]
    lt = [scene.to_local(x, y_top, z) for x, z in corners]
    h_uv = (y_top - y_bot) / scene.mesh.uv_meters
    w_u = width / scene.mesh.uv_meters
    w_d = depth / scene.mesh.uv_meters
    sides = [
        (lb[0], lb[1], lt[0], lt[1], (0, -1, 0), w_u),
        (lb[1], lb[2], lt[1], lt[2], (1, 0, 0), w_d),
        (lb[2], lb[3], lt[2], lt[3], (0, 1, 0), w_u),
        (lb[3], lb[0], lt[3], lt[0], (-1, 0, 0), w_d),
    ]
    for a0, b0, a1, b1, out_vec, uw in sides:
        e1 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
        e2 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        pl = (a0, b0, b1, a1) if (fnx * out_vec[0] + fny * out_vec[1] + fnz * out_vec[2] >= 0) else (a0, a1, b1, b0)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat,
                            uvs=[(0, 0), (uw, 0), (uw, h_uv), (0, h_uv)], smooth=False)
    cap_pts = [
        scene.to_local(bx0 - 0.06, y_top + 0.08, bz0 - 0.06),
        scene.to_local(bx1 + 0.06, y_top + 0.08, bz0 - 0.06),
        scene.to_local(bx1 + 0.06, y_top + 0.08, bz1 + 0.06),
        scene.to_local(bx0 - 0.06, y_top + 0.08, bz1 + 0.06),
        scene.to_local(bx0 - 0.06, y_top, bz0 - 0.06),
        scene.to_local(bx1 + 0.06, y_top, bz0 - 0.06),
        scene.to_local(bx1 + 0.06, y_top, bz1 + 0.06),
        scene.to_local(bx0 - 0.06, y_top, bz1 + 0.06),
    ]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (cap_pts[0], cap_pts[1], cap_pts[2], cap_pts[3])],
                        "granite_de", uvs=[(0, 0), (0.8, 0), (0.8, 0.6), (0, 0.6)], smooth=False)
    for i in range(4):
        j = (i + 1) % 4
        a, b, c, d = cap_pts[i], cap_pts[j], cap_pts[j + 4], cap_pts[i + 4]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, b, c, d)], "granite_de",
                            uvs=[(0, 0), (1, 0), (1, 0.2), (0, 0.2)], smooth=False)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, d, c, b)], "granite_de",
                            uvs=[(0, 0), (0, 0.2), (1, 0.2), (1, 0)], smooth=False)
    for ox in (-0.14, 0.14):
        c_loc = scene.to_local(cx + ox, y_top + 0.08, cz)
        scene.mesh.add_cylinder_world(c_loc[0], c_loc[1], c_loc[2], c_loc[2] + 0.42, 0.095, "roof_clay_de", segs=10, cap_top=True)
    MZ22_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})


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


def add_recessed_entry_door(scene, bld, face, center_u, width=1.05, height=2.22,
                            frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de",
                            with_canopy=True):
    """Proud visible 3D German Haustuer portal (MAP-03): portal surround +0.11 m,
    proud dark door leaf +0.042 m, raised panels, kickplate, pull handle,
    frosted glass sidelight, grounded steps and Vordach canopy."""
    _emit_face_entry_portal(
        scene, bld, face, center_u=center_u, width=width, height=height,
        frame_mat=frame_mat, door_mat=door_mat, with_canopy=with_canopy,
        portal_mat="granite_de",
    )
    MZ22_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "entry_portal",
                                                  "face": face, "u": round(float(center_u), 2)})


def add_recessed_garage_door(scene, bld, face, center_u, width=2.55, height=2.15):
    """Ribbed steel sectional garage door (GarageDoorSteelDE) sitting proudly
    inside a concrete surround (+0.03 m), never buried behind wall."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    dw = 0.030
    for su0, su1 in ((u0 - 0.14, u0), (u1, u1 + 0.14)):
        _emit_face_box(scene, fr, su0, su1, y0 - 0.05, y1 + 0.14, 0.0, 0.085, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.16, u1 + 0.16, y1, y1 + 0.16, 0.0, 0.095, "concrete_conc")
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, y0, y1 - 0.02, dw, "GarageDoorSteelDE")
    for k in range(1, 4):
        yr = y0 + height * k / 4.0
        _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, yr - 0.03, yr + 0.03, dw, dw + 0.022, "GalvSteelDE")
    MZ22_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "garage_door", "face": face, "u": round(u_c, 2)})


# ==============================================================================
# 4b. Compact Architectural Helpers (geometry budget <= 2.50 MiB)
# ==============================================================================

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
    pl = (pa, pb, pc, pd) if (nx * tx * facing_u_sign + ny * ty * facing_u_sign >= 0.0) else (pa, pd, pc, pb)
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
    pl = (p0, p1, p2, p3) if (nz * facing_y_sign >= 0.0) else (p0, p3, p2, p1)
    w_uv = abs(u_b - u_a) / scene.mesh.uv_meters
    d_uv = abs(d_outer - d_inner) / scene.mesh.uv_meters
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                        uvs=[(0, 0), (w_uv, 0), (w_uv, d_uv), (0, d_uv)], smooth=False)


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

    _emit_face_quad(scene, frame, u0 + 0.015, u1 - 0.015, y0 + 0.015, y1 - 0.015, -rec,
                    glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    _emit_depth_quad(scene, frame, u0, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(scene, frame, u1, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y1, 0.0, -rec, wall_mat, facing_y_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y0, 0.0, -rec, wall_mat, facing_y_sign=+1.0)
    _emit_face_quad(scene, frame, u0, u0 + fw, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u1 - fw, u1, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y1 - fw, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0, y0 + fw, fd1, frame_mat)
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

    sill_out = 0.13
    p_a = scene.to_local(*_face_pt(frame, u0 - 0.055, y0 + 0.015, 0.0))
    p_b = scene.to_local(*_face_pt(frame, u1 + 0.055, y0 + 0.015, 0.0))
    p_c = scene.to_local(*_face_pt(frame, u1 + 0.055, y0 + 0.015, sill_out))
    p_d = scene.to_local(*_face_pt(frame, u0 - 0.055, y0 + 0.015, sill_out))
    e1x, e1y = p_b[0] - p_a[0], p_b[1] - p_a[1]
    e2x, e2y = p_d[0] - p_a[0], p_d[1] - p_a[1]
    pts_sill = (p_a, p_b, p_c, p_d) if (e1x * e2y - e1y * e2x) >= 0.0 else (p_a, p_d, p_c, p_b)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_sill], frame_mat,
                        uvs=[(0, 0), (width / scene.mesh.uv_meters, 0), (width / scene.mesh.uv_meters, 0.12), (0, 0.12)], smooth=False)
    _emit_face_quad(scene, frame, u0 - 0.055, u1 + 0.055, y0 - 0.04, y0 + 0.015, 0.05, frame_mat)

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
            _emit_face_quad(sc, fr, u0, u1, y1 + r_arch, top_y, 0.02, "plaster_cream_de")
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
    """Realistic German residential balcony: thin 0.16 m slab, slender anthracite
    metallic vertical picket railings + handrail (H=1.0 m), crisp recessed patio
    doors with flanking casements, small planter box with botanical cards."""
    sc = self.scene
    fmat = cfg["frame_mat"]
    door_w = min(0.95, ww * 0.56)
    compact_window_recessed(sc, fr, uc, dy0, door_w, dh, recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)
    flank_w = (ww - door_w) * 0.5 - 0.065
    if flank_w > 0.16:
        compact_window_recessed(sc, fr, uc - door_w * 0.5 - 0.065 - flank_w * 0.5, dy0, flank_w, dh, recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)
        compact_window_recessed(sc, fr, uc + door_w * 0.5 + 0.065 + flank_w * 0.5, dy0, flank_w, dh, recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)

    depth = float(cfg["depth"])
    slab_w = ww + 0.34
    slab_u0 = max(0.08, uc - slab_w * 0.5)
    slab_u1 = min(fr["L"] - 0.08, uc + slab_w * 0.5)
    floor_y = dy0 - 0.06
    slab_th = 0.16
    slab_mat = "concrete_conc"
    rail_mat = "DarkMetalFrameDE" if (int(round(abs(uc) * 10)) % 2 == 0) else "WhiteFrameDE"

    def emit_box(u0, u1, y0, y1, d0, d1, mat, uw=None, vh=None):
        _emit_face_box(sc, fr, u0, u1, y0, y1, d0, d1, mat)

    # thin slab (top + bottom + front edge + side edges)
    p00 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, 0.0))
    p10 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, 0.0))
    p11 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, depth))
    p01 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, depth))
    e1x, e1y = p10[0] - p00[0], p10[1] - p00[1]
    e2x, e2y = p01[0] - p00[0], p01[1] - p00[1]
    q = (p00, p10, p11, p01) if (e1x * e2y - e1y * e2x) >= 0 else (p00, p01, p11, p10)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q], slab_mat,
                     uvs=[(0, 0), (1.8, 0), (1.8, 1.1), (0, 1.1)], smooth=False)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - slab_th, floor_y, depth, slab_mat)
    _emit_depth_quad(sc, fr, slab_u0, floor_y - slab_th, floor_y, 0.0, depth, slab_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1, floor_y - slab_th, floor_y, 0.0, depth, slab_mat, facing_u_sign=-1.0)
    # bottom underside
    _emit_hdepth_quad(sc, fr, slab_u0, slab_u1, floor_y - slab_th, 0.0, depth, slab_mat, facing_y_sign=-1.0)

    # slender metallic vertical picket railing H=1.0 m
    ph = 1.00
    y_rb = floor_y + 0.02
    y_rt = floor_y + ph
    y_hr0 = y_rt - 0.064
    y_hr1 = y_rt
    rail_d0 = depth - 0.055
    rail_d1 = depth
    # front handrail + bottom rail
    _emit_face_box(sc, fr, slab_u0 + 0.02, slab_u1 - 0.02, y_hr0, y_hr1, rail_d0, rail_d1, rail_mat)
    _emit_face_box(sc, fr, slab_u0 + 0.02, slab_u1 - 0.02, y_rb + 0.09, y_rb + 0.14, rail_d0 + 0.004, rail_d1, rail_mat)
    # vertical pickets along front
    span_u = slab_u1 - slab_u0 - 0.08
    n_p = max(6, int(round(span_u / 0.115)))
    for k in range(n_p + 1):
        ub = slab_u0 + 0.04 + span_u * k / n_p
        _emit_face_box(sc, fr, ub - 0.011, ub + 0.011, y_rb, y_hr0, rail_d0 + 0.006, rail_d1 - 0.006, rail_mat)
    # side picket rails (left + right) from wall out to depth
    for su, sgn_u in ((slab_u0 + 0.045, +1.0), (slab_u1 - 0.045, -1.0)):
        _emit_depth_box(sc, fr, su, y_hr0, y_hr1, 0.02, depth, rail_mat)
        _emit_depth_box(sc, fr, su, y_rb + 0.09, y_rb + 0.14, 0.02, depth, rail_mat)
        ns = max(3, int(round((depth - 0.06) / 0.115)))
        for k in range(ns + 1):
            dk = 0.03 + (depth - 0.06) * k / ns
            _emit_depth_box(sc, fr, su, y_rb, y_hr0, dk - 0.011, dk + 0.011, rail_mat)

    # small planter box with foliage cards
    if cfg["flowers"] in ("lush", "normal", "planters"):
        plen = (slab_u1 - slab_u0) * 0.62
        p0 = uc - plen * 0.5
        _emit_face_box(sc, fr, p0, p0 + plen, y_rb, y_rb + 0.13, rail_d0 - 0.16, rail_d0 - 0.02, "plinth_dark_de")
        nc = max(2, int(plen / 0.85))
        for k in range(nc):
            uf = p0 + 0.14 + (plen - 0.28) * k / max(1, nc - 1)
            c_loc = sc.to_local(*_face_pt(fr, uf, y_rb + 0.18, rail_d0 - 0.09))
            yaw_c = k * 0.7
            sc.add_foliage_card(c_loc, (math.cos(yaw_c), math.sin(yaw_c), 0.15), (-math.sin(yaw_c) * 0.6, math.cos(yaw_c) * 0.6, 0.95),
                                0.20, 0.18, mat_name="BotanicalLeafMaskDE")


def _emit_depth_box(scene, fr, u_c, y0, y1, d0, d1, mat_name):
    """Emit a vertical box along a face-depth slice (for side balcony rails)."""
    du = 0.011
    _emit_face_box(scene, fr, u_c - du, u_c + du, y0, y1, d0, d1, mat_name)


def add_eave_fascia_and_downspouts(scene, bld, gutter_faces=("S", "N"), corner_spouts=("SW", "NE")):
    """Add crisp white/grey fascia boards under the roof overhang, a slim rain gutter
    along eave faces, and vertical galvanized rainwater downspouts at building corners."""
    eave_y = bld.eave_y
    over = 0.30
    fp_e = bld.footprint
    dx_e = float(fp_e[:, 0].max() - fp_e[:, 0].min())
    dz_e = float(fp_e[:, 1].max() - fp_e[:, 1].min())
    if bld.roof == "gable":
        eave_faces = ("N", "S") if dx_e >= dz_e else ("E", "W")
    else:
        eave_faces = ("S", "N", "E", "W")
    for fn in eave_faces:
        fr = bld.faces.get(fn)
        if fr is None:
            continue
        L = fr["L"]
        # fascia board just below the eave overhang edge (white timber/aluminium)
        _emit_face_box(scene, fr, 0.0, L, eave_y - 0.20, eave_y - 0.02, over - 0.04, over + 0.01, "WhiteFrameDE")
        # soffit underside board closing the overhang gap
        _emit_hdepth_quad(scene, fr, 0.0, L, eave_y - 0.20, 0.0, over - 0.04, "plinth_dark_de", facing_y_sign=-1.0)

    # Vertical galvanized downspouts at select building corners (from ground to eave)
    fp = bld.footprint
    fx0, fx1 = float(fp[:, 0].min()), float(fp[:, 0].max())
    fz0, fz1 = float(fp[:, 1].min()), float(fp[:, 1].max())
    corner_map = {
        "SW": (fx0, fz0), "SE": (fx1, fz0), "NW": (fx0, fz1), "NE": (fx1, fz1),
    }
    for cn in corner_spouts:
        if cn not in corner_map:
            continue
        cwx, cwz = corner_map[cn]
        # inset slightly along both walls so pipe hugs a corner face
        dx_c = 0.10 if cwx == fx0 else -0.10
        dz_c = 0.10 if cwz == fz0 else -0.10
        px = cwx + dx_c
        pz = cwz + dz_c
        py_top = eave_y - 0.16
        py_bot = bld.ground_y_min - 0.35
        loc = scene.to_local(px, py_bot, pz)
        top = scene.to_local(px, py_top, pz)
        scene.mesh.add_cylinder_world(loc[0], loc[1], loc[2], top[2], 0.045, "GalvSteelDE", segs=8, cap_top=True)
        # top elbow connecting into eave gutter
        _emit_face_box(scene, bld._resolve_face("N" if cn.startswith("N") else "S"),
                       0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "GalvSteelDE") if False else None





def compact_build_pitched_roof(self, eave_y, hip=False, overhang=0.30):
    """Clean closed pitched roof (gable or hip) built from footprint bbox with
    guaranteed outward/upward normals for ALL slopes, gable ends, and ridge.
    Replaces the mapkit hip-L0<L1 branch that duplicated long slopes and left
    the short hip ends open (hollow attic)."""
    sc = self.scene
    fp = self.footprint
    fx0, fx1 = float(fp[:, 0].min()), float(fp[:, 0].max())
    fz0, fz1 = float(fp[:, 1].min()), float(fp[:, 1].max())
    x0, x1 = fx0 - overhang, fx1 + overhang
    z0, z1 = fz0 - overhang, fz1 + overhang
    y_e = eave_y - 0.08
    y_r = eave_y + self.roof_h
    xm, zm = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    Lx, Lz = x1 - x0, z1 - z0

    def emit_poly(pts_w, mat, uv_span=1.0):
        """Emit convex 3/4-vert polygon with normal guaranteed upward (z>0)."""
        locs = [sc.to_local(px, py, pz) for px, py, pz in pts_w]
        n = len(locs)
        nx = ny = nz = 0.0
        for k in range(n):
            a = locs[k]; b = locs[(k + 1) % n]
            nx += (a[1] - b[1]) * (a[2] + b[2])
            ny += (a[2] - b[2]) * (a[0] + b[0])
            nz += (a[0] - b[0]) * (a[1] + b[1])
        if nz < 0.0:
            locs = list(reversed(locs))
        uvs = [(0.0, 0.0), (uv_span, 0.0), (uv_span, uv_span * 0.7), (0.0, uv_span * 0.7)][:n]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in locs], mat, uvs=uvs, smooth=False)

    if not hip:
        if Lx >= Lz:
            # ridge along X
            emit_poly([(x0, y_e, z0), (x1, y_e, z0), (x1, y_r, zm), (x0, y_r, zm)], self.roof_mat, 2.0)
            emit_poly([(x0, y_e, z1), (x1, y_e, z1), (x1, y_r, zm), (x0, y_r, zm)], self.roof_mat, 2.0)
            # gable triangles on west/east walls (outward +/-x)
            for fx, sgn_x in ((fx0, -1.0), (fx1, 1.0)):
                pts = [(fx, eave_y, fz0), (fx, eave_y, fz1), (fx, y_r, 0.5 * (fz0 + fz1))]
                locs = [sc.to_local(*p) for p in pts]
                # ensure outward normal +/-x
                e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
                e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
                nxl = e1[1] * e2[2] - e1[2] * e2[1]
                if nxl * sgn_x < 0.0:
                    locs = [locs[0], locs[2], locs[1]]
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in locs], self.wall_mat,
                                 uvs=[(0, 0), (1.0, 0), (0.5, 0.8)], smooth=False)
        else:
            # ridge along Z
            emit_poly([(x0, y_e, z0), (x0, y_e, z1), (xm, y_r, z1), (xm, y_r, z0)], self.roof_mat, 2.0)
            emit_poly([(x1, y_e, z0), (x1, y_e, z1), (xm, y_r, z1), (xm, y_r, z0)], self.roof_mat, 2.0)
            for fz, sgn_z in ((fz0, -1.0), (fz1, 1.0)):
                pts = [(fx0, eave_y, fz), (fx1, eave_y, fz), (0.5 * (fx0 + fx1), y_r, fz)]
                locs = [sc.to_local(*p) for p in pts]
                e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
                e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
                # outward normal in local y = north: wz increases -> local y decreases, so sign = -sgn_z? check z0 is min wz (north) -> outward local y +1
                ny_out = 1.0 if fz == fz0 else -1.0
                nxl = e1[1] * e2[2] - e1[2] * e2[1]
                # in local coords, +y is north = toward smaller wz (fz0 side)
                nyw = e1[2] * e2[0] - e1[0] * e2[2]
                if nyw * ny_out < 0.0:
                    locs = [locs[0], locs[2], locs[1]]
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in locs], self.wall_mat,
                                 uvs=[(0, 0), (1.0, 0), (0.5, 0.8)], smooth=False)
    else:
        # Hip: ridge along longer axis, inset = half short span (45-deg hips);
        # if nearly square, ridge collapses to a single apex.
        if Lx >= Lz:
            ins = 0.5 * Lz
            if Lx - 2.0 * ins < 0.35:
                r0 = r1 = (xm, zm)
            else:
                r0 = (x0 + ins, zm); r1 = (x1 - ins, zm)
            emit_poly([(x0, y_e, z0), (x1, y_e, z0), (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1])], self.roof_mat, 2.0)
            emit_poly([(x0, y_e, z1), (x1, y_e, z1), (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1])], self.roof_mat, 2.0)
            emit_poly([(x0, y_e, z0), (x0, y_e, z1), (r0[0], y_r, r0[1])], self.roof_mat, 1.5)
            emit_poly([(x1, y_e, z0), (x1, y_e, z1), (r1[0], y_r, r1[1])], self.roof_mat, 1.5)
        else:
            ins = 0.5 * Lx
            if Lz - 2.0 * ins < 0.35:
                r0 = r1 = (xm, zm)
            else:
                r0 = (xm, z0 + ins); r1 = (xm, z1 - ins)
            emit_poly([(x0, y_e, z0), (x0, y_e, z1), (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1])], self.roof_mat, 2.0)
            emit_poly([(x1, y_e, z0), (x1, y_e, z1), (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1])], self.roof_mat, 2.0)
            emit_poly([(x0, y_e, z0), (x1, y_e, z0), (r0[0], y_r, r0[1])], self.roof_mat, 1.5)
            emit_poly([(x0, y_e, z1), (x1, y_e, z1), (r1[0], y_r, r1[1])], self.roof_mat, 1.5)


def install_compact_architecture():
    import mapkit.architecture as mk_arch
    from mapkit.architecture import BuildingHandle
    mk_arch._emit_window_recessed = compact_window_recessed
    BuildingHandle._build_pitched_roof = compact_build_pitched_roof
    BuildingHandle._emit_stairwell_bay = compact_emit_stairwell_bay
    BuildingHandle._emit_balcony_door_and_slab = compact_emit_balcony_door_and_slab


def add_compact_hedge(scene, pts_xz, height=1.05, width=0.68, seed=42, spacing=1.05, density="full"):
    import random
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    rng = random.Random(int(seed))
    samples = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg_len = math.hypot(x1 - x0, z1 - z0)
        n_st = max(1, int(math.ceil(seg_len / spacing)))
        for k in range(n_st + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n_st)
            wx = x0 + (x1 - x0) * t
            wz = z0 + (z1 - z0) * t
            gy = sample_ground_y(scene.fsb, wx, wz)
            samples.append((wx, wz, gy))
    if len(samples) < 2:
        return
    n_s = len(samples)
    core_w = width * 0.54
    core_mat = "BotanicalLeafDarkDE"
    core_rows = []
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / tl, dx / tl
        hl = 0.5 * core_w
        yb = gy - 0.18
        yt = gy + height * 0.74
        la = scene.to_local(wx + nx * hl, yb, wz + nz * hl)
        lb = scene.to_local(wx - nx * hl, yb, wz - nz * hl)
        lc = scene.to_local(wx - nx * hl * 0.76, yt, wz - nz * hl * 0.76)
        ld = scene.to_local(wx + nx * hl * 0.76, yt, wz + nz * hl * 0.76)
        core_rows.append((la, lb, lc, ld))
    for i in range(n_s - 1):
        a0, b0, c0, d0 = core_rows[i]
        a1, b1, c1, d1 = core_rows[i + 1]
        for pa0, pb0, pa1, pb1 in ((a0, d0, a1, d1), (b0, c0, b1, c1), (d0, c0, d1, c1)):
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (pa0, pa1, pb1, pb0)],
                                core_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=True)

    card_sz = 0.60
    for idx, (wx, wz, gy) in enumerate(samples):
        if density == "low" and idx % 2 == 1:
            continue
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        yt = gy + height
        for side in (-1.0, 1.0):
            lat = side * (0.5 * width * 0.88 + rng.uniform(-0.04, 0.05))
            px = wx + nx * lat + ux * rng.uniform(-0.10, 0.10)
            pz = wz + nz * lat + uz * rng.uniform(-0.10, 0.10)
            py = gy + height * rng.uniform(0.45, 0.68)
            yaw_c = math.atan2(-nz * side, nx * side) + rng.uniform(-0.45, 0.45)
            cy, sy = math.cos(yaw_c), math.sin(yaw_c)
            u_vec = (cy, sy, rng.uniform(-0.25, 0.25))
            v_vec = (-sy, cy, 0.92)
            mat_c = "BotanicalLeafMaskDE" if ((idx + int(side)) % 2 == 0) else "BotanicalLeafDarkDE"
            scene.add_foliage_card(scene.to_local(px, py, pz), u_vec, v_vec, card_sz * 0.56, card_sz * 0.44, mat_name=mat_c)
        if density != "low" or idx % 2 == 0:
            px = wx + nx * rng.uniform(-0.10, 0.10)
            pz = wz + nz * rng.uniform(-0.10, 0.10)
            py = yt - 0.06 + rng.uniform(-0.04, 0.05)
            yaw_c = rng.uniform(0, math.tau)
            tilt_c = math.pi * 0.5 + rng.uniform(-0.4, 0.4)
            cy, sy = math.cos(yaw_c), math.sin(yaw_c)
            ct, st = math.cos(tilt_c), math.sin(tilt_c)
            u_vec = (cy * ct, sy * ct, st)
            v_vec = (-sy, cy, 0.92)
            scene.add_foliage_card(scene.to_local(px, py, pz), u_vec, v_vec, card_sz * 0.60, card_sz * 0.46, mat_name="BotanicalLeafMaskDE")
    for idx, sgn in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz, gy = samples[idx]
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        for ih in (0.42, 0.82):
            ex = wx + ux * sgn * 0.12
            ez = wz + uz * sgn * 0.12
            ey = gy + height * ih
            yaw_c = math.atan2(-uz * sgn, ux * sgn) + rng.uniform(-0.4, 0.4)
            cy, sy = math.cos(yaw_c), math.sin(yaw_c)
            scene.add_foliage_card(scene.to_local(ex, ey, ez), (cy, sy, 0.12), (-sy, cy, 0.92),
                                   card_sz * 0.54, card_sz * 0.46, mat_name="BotanicalLeafMaskDE")


def add_entry_walkway(scene, pts_xz, width=1.40, paver="concrete_block_de", edge_mat="concrete_conc",
                      uv_paver_m=0.85, name="walkway", add_hedge_side=0, hedge_seed=500):
    """Connected flush-connection entry walkway (1.4 m wide paver strip + low Tiefbord
    concrete edging 0.10 m x 0.06 m on both sides), following FSB ground closely.
    Max above FSB <= 0.026 m."""
    pts = _resample_polyline_xz([tuple(map(float, p[:2])) for p in pts_xz], step_m=1.3)
    n = len(pts)
    normals = []
    for i in range(n):
        i0 = max(0, i - 1); i1 = min(n - 1, i + 1)
        tx = pts[i1][0] - pts[i0][0]; tz = pts[i1][1] - pts[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        normals.append((-tz / tl, tx / tl, tx / tl, tz / tl))
    hw = 0.5 * width
    edge_w = 0.10
    lift = 0.036

    def ground_at(px, pz):
        return float(sample_road_or_ground_y_safe(scene.fsb, px, pz))

    # sample grid along centerline for paver surface (slightly crowned)
    rows = []
    for i in range(n):
        wx, wz = pts[i]
        nx, nz, tx, tz = normals[i]
        gy = ground_at(wx, wz)
        row = []
        for frac in (-1.0, -0.5, 0.0, 0.5, 1.0):
            d = frac * hw
            px, pz = wx + nx * d, wz + nz * d
            g = ground_at(px, pz)
            row.append((px, g + lift, pz, frac))
        rows.append(row)

    u_acc = [0.0]
    for i in range(n - 1):
        u_acc.append(u_acc[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) / uv_paver_m)

    max_above = 0.0
    for i in range(n - 1):
        for j in range(4):
            a0 = rows[i][j]; a1 = rows[i + 1][j]
            b0 = rows[i][j + 1]; b1 = rows[i + 1][j + 1]
            l_a0 = scene.to_local(a0[0], a0[1], a0[2]); l_a1 = scene.to_local(a1[0], a1[1], a1[2])
            l_b0 = scene.to_local(b0[0], b0[1], b0[2]); l_b1 = scene.to_local(b1[0], b1[1], b1[2])
            e1x, e1y = l_a1[0] - l_a0[0], l_a1[1] - l_a0[1]
            e2x, e2y = l_b0[0] - l_a0[0], l_b0[1] - l_a0[1]
            va = (a0[3] + 1.0) * 0.5 * hw / uv_paver_m
            vb = (b0[3] + 1.0) * 0.5 * hw / uv_paver_m
            if e1x * e2y - e1y * e2x >= 0.0:
                pl = (l_a0, l_a1, l_b1, l_b0)
                uv = [(va, u_acc[i]), (va, u_acc[i + 1]), (vb, u_acc[i + 1]), (vb, u_acc[i])]
            else:
                pl = (l_a0, l_b0, l_b1, l_a1)
                uv = [(va, u_acc[i]), (vb, u_acc[i]), (vb, u_acc[i + 1]), (va, u_acc[i + 1])]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], paver, uvs=uv, smooth=True)
            max_above = max(max_above, abs(a0[1] - ground_at(a0[0], a0[2])), abs(b0[1] - ground_at(b0[0], b0[2])))

    # low Tiefbord concrete edging strips both sides (0.10m wide, 0.06m high)
    for side in (-1.0, 1.0):
        in_edge, out_edge = [], []
        for i in range(n):
            wx, wz = pts[i]
            nx, nz, tx, tz = normals[i]
            d_in = side * (hw - 0.005)
            d_out = side * (hw + edge_w)
            px_i, pz_i = wx + nx * d_in, wz + nz * d_in
            px_o, pz_o = wx + nx * d_out, wz + nz * d_out
            gy_i = ground_at(px_i, pz_i) + lift
            gy_o = ground_at(px_o, pz_o) + lift
            in_edge.append((px_i, max(gy_i, gy_o) + 0.0, pz_i))
            out_edge.append((px_o, max(gy_i, gy_o) + 0.0, pz_o))
        # top of edging (0.05 only above walkway? use +0.038 crown so edging stands 4cm proud)
        in_top = [(p[0], p[1] + 0.042, p[2]) for p in in_edge]
        out_top = [(p[0], p[1] + 0.042, p[2]) for p in out_edge]
        for i in range(n - 1):
            # top face
            a0 = scene.to_local(*in_top[i]); a1 = scene.to_local(*in_top[i + 1])
            b0 = scene.to_local(*out_top[i]); b1 = scene.to_local(*out_top[i + 1])
            dl = math.hypot(a1[0] - a0[0], a1[1] - a0[1]) / 1.0
            wm = edge_w / 1.0
            e1x, e1y = a1[0] - a0[0], a1[1] - a0[1]
            e2x, e2y = b0[0] - a0[0], b0[1] - a0[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                pl = (a0, a1, b1, b0); uv = [(0, 0), (0, dl), (wm, dl), (wm, 0)]
            else:
                pl = (a0, b0, b1, a1); uv = [(0, 0), (wm, 0), (wm, dl), (0, dl)]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], edge_mat, uvs=uv, smooth=False)
            # outer vertical face
            nx_i, nz_i, _, _ = normals[i]
            ox, oz = (nx_i * side, nz_i * side)
            tb0 = scene.to_local(out_top[i][0], in_edge[i][1] - 0.10, out_top[i][2])
            tb1 = scene.to_local(out_top[i + 1][0], in_edge[i + 1][1] - 0.10, out_top[i + 1][2])
            e1 = (b1[0] - b0[0], b1[1] - b0[1], b1[2] - b0[2])
            e2 = (tb0[0] - b0[0], tb0[1] - b0[1], tb0[2] - b0[2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fny = e1[2] * e2[0] - e1[0] * e2[2]
            lox, loy = ox, -oz
            if fnx * lox + fny * loy >= 0.0:
                qp = (b0, b1, tb1, tb0)
            else:
                qp = (b0, tb0, tb1, b1)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in qp], edge_mat,
                                uvs=[(0, 0), (dl, 0), (dl, 0.08), (0, 0.08)], smooth=False)

    scene.parking_surfaces.append({
        "uaabb": [min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)],
        "max_above_fsb_m": round(max_above, 4),
        "bays": 0,
        "samples": [],
        "ag_apron": True,
    })
    MZ22_TELEMETRY["parking_aprons"].append({
        "name": name,
        "max_above_fsb_m": round(max_above, 4),
        "points": [(round(p[0], 2), round(p[1], 2)) for p in pts],
    })

    # optional low trimmed hedge alongside one/both edges (outside Tiefbord)
    if add_hedge_side != 0:
        sides = (-1.0, 1.0) if add_hedge_side == 2 else (1.0 if add_hedge_side > 0 else -1.0,)
        for si, side in enumerate(sides):
            hpts = []
            for i in range(n):
                wx, wz = pts[i]
                nx, nz, _, _ = normals[i]
                d = side * (hw + edge_w + 0.36)
                hpts.append((wx + nx * d, wz + nz * d))
            # only place hedge if outside all roads and inside bbox and away from parcel walls?
            ok = True
            for hx, hz in hpts:
                if not (946.0 <= hx <= 1074.0 and -284.0 <= hz <= -206.0):
                    ok = False; break
                if is_asphalt(scene.fsb, hx, hz):
                    ok = False; break
                # reject if too close to any building footprint walls: keep 0.3m from parcel interiors
                if _point_in_any_parcel(hx, hz, pad=-0.25):
                    ok = False; break
            if len(hpts) >= 2 and ok:
                add_compact_hedge(scene, hpts, height=0.72, width=0.48, seed=hedge_seed + si * 13, spacing=1.15, density="low")


# global parcel footprint list populated in build_scene for hedge clearance checks
_MZ22_PARCELS_G = []


def _point_in_any_parcel(x, z, pad=0.0):
    for nm, xa, xb, za, zb in _MZ22_PARCELS_G:
        if xa - pad <= x <= xb + pad and za - pad <= z <= zb + pad:
            return True
    return False




# ==============================================================================
# 5. Native Tree Registration with mz22_tree_* Prefix
# ==============================================================================

def add_mz22_tree(scene, idx, pos_xz, species="linden", scale=0.80, yaw_deg=0.0, y_offset=-0.06):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        raise RuntimeError(f"Tree {idx} placed on live asphalt: ({wx}, {wz})")
    tid = f"mz22_tree_{idx:02d}_{species}"
    return scene.register_tree(tid, wx, wz, species=species, scale=scale, yaw_deg=yaw_deg, y_offset=y_offset)


# ==============================================================================
# 6. Build Full MZ-22 Scene
# ==============================================================================

def build_scene():
    install_compact_architecture()
    scene = MapScene(
        name="bz_mz22_birkenallee_west",
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    print(f"  [mz22] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")

    # Muted warm grey paver (#8B8880) and darker granite curb textures; never pure white.
    scene.mat_bank._tex_specs["concrete_block_de"]["tint"] = (0.98, 1.10, 1.26)
    scene.mat_bank._tex_specs["granite_de"]["tint"] = (1.12, 1.36, 1.62)
    scene.mat_bank.register_solid_mat("TiefbordDE", (0.52, 0.51, 0.48), roughness=0.86, metallic=0.0, spec=0.22)

    # ------------------------------------------------------------------
    # A) Long smooth bevelled granite curbs + interlocking paver footpaths
    #    extracted along true FSB GM_ASPHALT boundaries (11 long clean chains; short angular corner wedges removed)
    # ------------------------------------------------------------------
    curb_specs = [
        ("chain34_a", [(1032.4, -252.16), (1030.9, -248.78), (1029.4, -245.4), (1027.9, -242.04), (1026.4, -238.66), (1024.9, -235.3), (1023.4, -231.92), (1021.9, -228.56), (1020.4, -225.18), (1018.9, -221.82), (1017.4, -218.44), (1015.9, -215.06), (1014.0, -210.82)], +1, 1.6),
        ("chain50_a", [(1047.36, -261.1), (1048.94, -264.46), (1050.54, -267.82), (1052.12, -271.18), (1053.64, -274.34), (1055.14, -277.5), (1056.66, -280.64), (1058.16, -283.8)], +1, 1.6),
        ("chain50_b", [(1040.9, -255.98), (1039.4, -252.86), (1037.9, -249.76), (1036.4, -246.64), (1034.9, -243.54), (1033.38, -240.42), (1031.88, -237.3), (1030.36, -234.2)], +1, 1.6),
        ("chain34_b", [(1041.64, -263.98), (1043.28, -267.26), (1044.94, -270.56), (1046.58, -273.88), (1048.24, -277.2), (1049.9, -280.52), (1051.56, -283.84)], +1, 1.6),
        ("chain34_c", [(1029.7, -237.2), (1031.2, -240.56), (1032.7, -243.94), (1034.2, -247.32), (1035.7, -250.68), (1037.2, -254.04), (1038.62, -257.18)], +1, 1.6),
        ("chain50_c", [(1053.4, -282.2), (1051.9, -279.04), (1050.38, -275.9), (1048.88, -272.74), (1047.28, -269.36), (1045.7, -266.0), (1044.1, -262.64)], +1, 1.6),
        ("chain12", [(989.1, -242.1), (989.48, -241.98), (992.66, -241.04), (995.82, -240.08), (999.0, -239.14), (1002.16, -238.18), (1005.34, -237.24)], +1, 1.6),
        ("chain17", [(989.5, -223.96), (993.24, -222.98), (996.98, -221.98), (1000.72, -220.98), (1004.92, -219.86)], +1, 1.6),
        ("chain50_d", [(1030.6, -226.4), (1032.1, -229.52), (1033.6, -232.62), (1035.1, -235.74), (1036.62, -238.84)], +1, 1.6),
        ("chain28_a", [(975.14, -238.12), (971.5, -225.02)], +1, 1.6),
        ("chain15", [(994.68, -228.38), (990.94, -229.38), (987.2, -230.38), (985.74, -230.76)], +1, 1.6),
        # Foreground Birkenallee west service lane edges in view2 (z -258..-224):
        # both road edges previously showed bare neon-green FSB verge slopes (mat 9).
        # chain_wl_east runs south->north with road on the west (-x), so side=-1 puts
        # the granite curb + paver footpath outward on the east.
        ("chain_wl_east", [(1016.65, -258.0), (1017.40, -256.0), (1018.18, -254.0), (1018.95, -252.0),
                           (1019.73, -250.0), (1020.50, -248.0), (1021.27, -246.0), (1021.75, -244.0),
                           (1020.88, -242.0), (1020.00, -240.0), (1019.12, -238.0), (1018.25, -236.0),
                           (1017.38, -234.0), (1016.50, -232.0), (1015.60, -230.0), (1014.73, -228.0),
                           (1013.85, -226.0), (1013.43, -225.0)], -1, 2.15),
        # chain_wl_west runs west->east around the side-street corner then north along
        # the west edge with road on the east (+x), so side=+1 puts curb + footpath west.
        ("chain_wl_west", [(995.60, -240.80), (996.10, -240.00), (999.48, -239.00), (1002.77, -238.00),
                           (1006.15, -237.00), (1009.20, -236.00), (1010.25, -235.00), (1010.67, -234.00),
                           (1010.70, -233.00), (1010.40, -232.00), (1009.98, -231.00), (1009.52, -230.00),
                           (1009.10, -229.00), (1008.65, -228.00), (1008.23, -227.00), (1007.80, -226.00)], +1, 2.15),
    ]
    for nm, pts, side, fw in curb_specs:
        add_smooth_curb_and_footpath(
            scene, pts, side=side, foot_w=fw, curb_w=0.18, curb_h=0.12,
            paver="concrete_block_de", style="BordsteinGranitDE", name=nm,
        )
    # Central street German curbed median island (replaces raw green divider strips).
    # Built from the exact measured FSB mat9/mat12 verge-island table (mz22_median_table.json):
    # a smooth, straight-free axis covering every z station with a light-grey
    # BordsteinGranitDE chamfered border overlapping the FSB verge by ~16 cm into the
    # asphalt, and top elevation strictly above both the Z4 host median and the adjacent
    # carriageway, so the dark-brown wavy Z4 median and all green FSB slivers are
    # completely encapsulated (MAP-01, MAP-07, wavy median fix).
    _med_tab_path = os.path.join(BASE_DIR, "mz22_median_table.json")
    _med_st = json.load(open(_med_tab_path, "r", encoding="utf-8"))["stations"]
    _med_pts = [(float(s["cx"]), float(s["z"])) for s in _med_st]
    _med_y_top = np.array([float(s["y_top"]) for s in _med_st], dtype=np.float64)
    _med_y_road = np.array([float(s["y_road"]) for s in _med_st], dtype=np.float64)
    _med_w = np.array([float(s["width"]) for s in _med_st], dtype=np.float64)
    scene.add_median(
        _med_pts, width=float(np.median(_med_w)), curb_h=0.11,
        surface="block_warm_de", curb_style="BordsteinGranitDE",
        y_top_override=_med_y_top, y_road_override=_med_y_road,
        width_override=_med_w, curb_w=0.19, bevel=0.035, skirt=0.30,
    )

    # ------------------------------------------------------------------
    # B) Connected 1.4 m house entry walkways (paver + Tiefbord edging),
    #    each paved from front steps straight to the street sidewalk/cycleway
    # ------------------------------------------------------------------
    _MZ22_PARCELS_G[:] = [
        ("P1", 1051.2, 1063.4, -232.6, -225.2), ("P2", 976.2, 989.2, -271.0, -264.6),
        ("P3", 1060.8, 1072.6, -254.2, -247.2), ("P4", 1017.4, 1029.6, -279.7, -273.3),
        ("P5", 995.9, 1007.6, -235.2, -229.3), ("P6", 971.4, 977.9, -259.2, -252.9),
        ("P7", 1046.4, 1052.9, -215.2, -209.4), ("P8", 1066.7, 1073.8, -242.3, -236.7),
        ("P9", 1017.7, 1023.8, -264.8, -258.4), ("P10", 983.4, 989.1, -283.5, -278.0),
    ]
    walkway_specs = [
        ("W1_p1_entry", [(1057.30, -232.72), (1058.62, -233.88), (1062.12, -233.88), (1064.62, -234.12), (1065.45, -234.95)], "concrete_block_de"),
        ("W2_p2_entry", [(982.70, -264.48), (982.70, -260.55)], "concrete_block_de"),
        ("W3_p3_entry", [(1072.72, -250.70), (1073.42, -249.38), (1073.42, -245.88), (1072.12, -245.38), (1060.12, -245.38)], "concrete_block_de"),
        ("W4_p4_entry", [(1017.28, -276.50), (1015.62, -276.38), (1013.88, -276.38), (1012.62, -275.38), (1012.62, -273.38)], "concrete_block_de"),
        ("W5_p5_entry", [(995.28, -232.25), (994.10, -232.10), (985.45, -232.10)], "concrete_block_de"),
        ("W6_p6_entry", [(974.65, -252.78), (974.65, -251.50), (977.00, -251.50)], "concrete_block_de"),
        ("W7_p7_entry", [(1046.28, -212.30), (1045.10, -212.30), (1045.10, -217.00), (1034.10, -217.00)], "concrete_block_de"),
        ("W8_p8_entry", [(1070.25, -242.42), (1068.88, -243.38), (1067.12, -243.38), (1065.38, -242.88), (1061.62, -242.88)], "concrete_block_de"),
        ("W9_p9_entry", [(1020.75, -257.75), (1021.00, -256.50), (1021.90, -255.30), (1027.55, -255.30)], "concrete_block_de"),
        ("W10_p10_entry", [(986.25, -283.70), (986.25, -283.85), (988.80, -283.85), (990.30, -282.60), (990.30, -280.20), (991.70, -278.95)], "concrete_block_de"),
    ]
    for nm, pts, pm in walkway_specs:
        add_entry_walkway(scene, pts, width=1.40, paver=pm, edge_mat="TiefbordDE", name=nm)

    # ------------------------------------------------------------------
    # C) Low stone boundary walls (grounded, buried skirt, colliders) and
    #    neat trimmed green hedges along street edges (alphaMode=MASK)
    # ------------------------------------------------------------------
    add_retaining_wall(scene, [(1050.75, -232.0), (1050.75, -225.8)], thickness=0.32, top_offset=0.26, min_height=0.78, name="wall_p1_west")
    add_retaining_wall(scene, [(989.60, -270.4), (989.60, -265.0)], thickness=0.32, top_offset=0.26, min_height=0.78, name="wall_p2_east")
    add_retaining_wall(scene, [(1060.45, -253.8), (1060.45, -247.6)], thickness=0.30, top_offset=0.24, min_height=0.72, name="wall_p3_west")
    add_retaining_wall(scene, [(1018.0, -272.4), (1028.8, -272.4)], thickness=0.32, top_offset=0.24, min_height=0.72, name="wall_p4_south")
    add_retaining_wall(scene, [(971.8, -260.2), (977.5, -260.2)], thickness=0.30, top_offset=0.24, min_height=0.72, name="wall_p6_north")
    add_retaining_wall(scene, [(1047.0, -215.62), (1052.6, -215.62)], thickness=0.30, top_offset=0.24, min_height=0.72, name="wall_p7_north")
    add_retaining_wall(scene, [(1067.2, -236.28), (1073.4, -236.28)], thickness=0.30, top_offset=0.24, min_height=0.72, name="wall_p8_south")
    add_retaining_wall(scene, [(983.05, -283.2), (983.05, -278.3)], thickness=0.30, top_offset=0.24, min_height=0.72, name="wall_p10_west")
    add_retaining_wall(scene, [(1024.25, -264.2), (1024.25, -258.8)], thickness=0.30, top_offset=0.24, min_height=0.70, name="wall_p9_east")

    add_compact_hedge(scene, [(1049.95, -231.5), (1049.95, -226.1)], height=1.05, width=0.60, seed=221, spacing=1.05)
    add_compact_hedge(scene, [(1059.2, -235.02), (1062.6, -235.12)], height=0.95, width=0.54, seed=231, spacing=1.05)
    add_compact_hedge(scene, [(990.35, -270.2), (990.35, -265.1)], height=1.02, width=0.60, seed=222, spacing=1.05)
    add_compact_hedge(scene, [(1059.80, -253.3), (1059.80, -247.9)], height=1.02, width=0.60, seed=223, spacing=1.05)
    add_compact_hedge(scene, [(1019.1, -271.85), (1028.4, -271.85)], height=0.98, width=0.58, seed=224, spacing=1.10)
    add_compact_hedge(scene, [(971.8, -260.95), (977.4, -260.95)], height=0.98, width=0.58, seed=225, spacing=1.05)
    add_compact_hedge(scene, [(1046.7, -216.20), (1052.5, -216.20)], height=0.96, width=0.58, seed=226, spacing=1.05)
    add_compact_hedge(scene, [(1067.2, -235.65), (1073.3, -235.65)], height=0.96, width=0.58, seed=227, spacing=1.05)
    add_compact_hedge(scene, [(982.35, -282.9), (982.35, -278.6)], height=0.98, width=0.58, seed=228, spacing=1.05)
    add_compact_hedge(scene, [(1017.95, -257.55), (1019.9, -257.55)], height=0.86, width=0.52, seed=229, spacing=1.05)
    add_compact_hedge(scene, [(1021.7, -257.55), (1023.5, -257.55)], height=0.86, width=0.52, seed=230, spacing=1.05)

    # ------------------------------------------------------------------
    # D) 10 Detailed Hessian Apartment / Residential Buildings
    # ------------------------------------------------------------------
    def make_windowed_house(
        name, x0, x1, z0, z1, floors, floor_h, roof, roof_mat, wall_mat, plinth_h,
        front_face, front_bays_upper, front_bays_ground, side_bays,
        door_u, chim_xy=None, gutter_faces=("S", "N"), stair_face=None, stair_u=None,
        stair_top="semicircular_arch", balcony_face=None, balcony_bays=(0,), balcony_floors=(1,),
        garage_face=None, garage_u=None, curtain_face=None, door_canopy=True,
        balcony_depth=1.08, door_width=1.05,
    ):
        fp = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        bld = scene.add_building(
            fp, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
            wall_mat=wall_mat, plinth_h=plinth_h, mask=True, collider=True, name=name,
        )
        upper_floors = list(range(1, floors))
        if upper_floors:
            bld.add_window_grid(front_face, floors=upper_floors, bays=front_bays_upper, style="casement_de", recess=0.10)
        if front_bays_ground >= 2:
            bld.add_window_grid(front_face, floors=[0], bays=front_bays_ground, style="casement_de", recess=0.10)
        for fn in ("S", "N", "E", "W"):
            if fn == front_face:
                continue
            if curtain_face == fn:
                bld.add_window_grid(fn, floors=list(range(floors)), bays=side_bays, style="curtain_wall", recess=0.11)
            elif garage_face == fn:
                if upper_floors:
                    bld.add_window_grid(fn, floors=upper_floors, bays=side_bays, style="casement_de", recess=0.10)
                else:
                    bld.add_window_grid(fn, floors=[0], bays=2, style="casement_de", recess=0.10)
            elif stair_face == fn:
                if upper_floors:
                    bld.add_window_grid(fn, floors=upper_floors, bays=side_bays, style="casement_de", recess=0.10)
            else:
                nb = 2 if fn == "N" else min(2, side_bays)
                bld.add_window_grid(fn, floors=list(range(floors)), bays=nb, style="casement_de", recess=0.10)

        if stair_face is not None:
            fr_s = bld._resolve_face(stair_face)
            su = fr_s["L"] * 0.5 if stair_u is None else stair_u
            bld.add_stairwell_bay(stair_face, center_u=su, width=2.10, top=stair_top, grid=(3, 8))
        if balcony_face is not None:
            bld.add_balcony_stack(
                balcony_face, bay_indices=list(balcony_bays), floors=list(balcony_floors),
                depth=balcony_depth, style="metal_picket", parapet_h=1.00, flowers="planters",
            )
        if garage_face is not None:
            add_recessed_garage_door(scene, bld, garage_face, center_u=garage_u if garage_u is not None else bld.faces[garage_face]["L"] * 0.5)
        add_recessed_entry_door(scene, bld, front_face, center_u=door_u, width=door_width, with_canopy=door_canopy)
        add_compact_gutter(scene, bld, faces=gutter_faces)
        add_eave_fascia_and_downspouts(scene, bld, gutter_faces=gutter_faces, corner_spouts=("SW", "NE"))
        if chim_xy is not None and roof in ("gable", "hip"):
            add_chimney(scene, bld, chim_xy[0], chim_xy[1])
        return bld

    # P1: Friedhof Nord house (east of Kirchbaunaer Str, faces W toward road; 2F + attic)
    make_windowed_house(
        "mz22_p1_friedhof_nord", 1051.2, 1063.4, -232.6, -225.2,
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.85, front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=3.6, chim_xy=(1057.6, -228.6), gutter_faces=("W", "E"),
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1,),
        garage_face="S",
    )
    # P2: Markt West house (west of Kirchbaunaer Str, faces E toward road; light cream stucco, 2F)
    make_windowed_house(
        "mz22_p2_markt_west", 976.2, 989.2, -271.0, -264.6,
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.80, front_face="E", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=3.2, chim_xy=(982.8, -268.0), gutter_faces=("E", "W"),
        balcony_face="E", balcony_bays=(1,), balcony_floors=(1,),
        stair_face="W", stair_u=3.9, stair_top="semicircular_arch",
    )
    # P3: Friedhof Ost house (east of Kirchbaunaer Str, faces W/SW toward road; 2F warm stucco hip)
    make_windowed_house(
        "mz22_p3_friedhof_ost", 1060.8, 1072.6, -254.2, -247.2,
        floors=2, floor_h=2.95, roof="hip", roof_mat="roof_slate_de", wall_mat="plaster_warm_de",
        plinth_h=0.85, front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=3.5, chim_xy=(1066.6, -250.8), gutter_faces=("W", "E"),
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1,),
        garage_face="S",
    )
    # P4: Sued Mitte house (west of Kirchbaunaer Str, faces E toward road; 2F cream stucco gable)
    make_windowed_house(
        "mz22_p4_sued_mitte", 1017.4, 1029.6, -279.7, -273.3,
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_warm_de",
        plinth_h=0.85, front_face="E", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_u=3.2, chim_xy=(1023.6, -276.4), gutter_faces=("E", "W"),
        balcony_face="E", balcony_bays=(1,), balcony_floors=(1,),
        stair_face="W", stair_u=4.4, stair_top="semicircular_arch",
    )
    # P5: Park Mitte house (west of Kirchbaunaer Str, faces E; 2F cream gable)
    make_windowed_house(
        "mz22_p5_park_mitte", 995.9, 1007.6, -235.2, -229.3,
        floors=2, floor_h=3.00, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.85, front_face="E", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=2.95, chim_xy=(1001.8, -232.2), gutter_faces=("E", "W"),
        balcony_face="E", balcony_bays=(0,), balcony_floors=(1,),
    )
    # P6: West residential corner house (faces E/NE; 2F warm hip)
    make_windowed_house(
        "mz22_p6_west_wohn", 971.4, 977.9, -259.2, -252.9,
        floors=2, floor_h=3.00, roof="hip", roof_mat="roof_clay_de", wall_mat="plaster_warm_de",
        plinth_h=0.85, front_face="E", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=3.25, chim_xy=(974.7, -256.0), gutter_faces=("E", "W"),
        balcony_face="E", balcony_bays=(0,), balcony_floors=(1,),
        garage_face="W",
    )
    # P7: Nord Eck town house (east of Kirchbaunaer Str, faces W; 2F warm gable)
    make_windowed_house(
        "mz22_p7_nord_eck", 1046.4, 1052.9, -215.2, -209.4,
        floors=2, floor_h=3.00, roof="gable", roof_mat="roof_slate_de", wall_mat="plaster_warm_de",
        plinth_h=0.70, front_face="W", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=2.9, chim_xy=(1049.6, -212.3), gutter_faces=("W", "E"),
        balcony_face="W", balcony_bays=(0,), balcony_floors=(1,),
        door_width=0.95,
    )
    # P8: East residential house (faces W toward road; 2F cream gable)
    make_windowed_house(
        "mz22_p8_east_wohn", 1066.7, 1073.8, -242.3, -236.7,
        floors=2, floor_h=3.00, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.80, front_face="W", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=2.8, chim_xy=(1070.3, -239.5), gutter_faces=("W", "E"),
        balcony_face="W", balcony_bays=(0,), balcony_floors=(1,),
        garage_face="S", door_width=0.85,
    )
    # P9: Mid residential house (faces E/S; 2F warm hip)
    make_windowed_house(
        "mz22_p9_mid_wohn", 1017.7, 1023.8, -264.8, -258.4,
        floors=2, floor_h=3.00, roof="hip", roof_mat="roof_slate_de", wall_mat="plaster_warm_de",
        plinth_h=0.80, front_face="E", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=3.1, chim_xy=(1020.8, -261.6), gutter_faces=("E", "W"),
        balcony_face="E", balcony_bays=(0,), balcony_floors=(1,),
    )
    # P10: SW residential house (faces E; 2F cream gable, 4.9 x 5.5 m clear of old lane mat 10)
    make_windowed_house(
        "mz22_p10_sw_wohn", 983.4, 988.3, -283.5, -278.0,
        floors=2, floor_h=3.00, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.80, front_face="E", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=2.75, chim_xy=(986.2, -280.8), gutter_faces=("E", "W"),
        door_canopy=True, door_width=0.75,
    )

    # ------------------------------------------------------------------
    # F) Street Furniture: Streetlamps & StVO Signs (signs ONLY on road verge)
    # ------------------------------------------------------------------
    lamp_pts = [
        (971.5, -242.0),
        (1013.5, -244.0),
        (1015.5, -266.0),
        (1028.5, -271.0),
        (1041.5, -243.0),
        (1053.5, -235.0),
        (1063.5, -257.0),
    ]
    for lp in lamp_pts:
        scene.add_lamp_row([lp], spacing=100.0, style="de_galv_led", min_dedup_m=11.0)

    # ONLY on carriageway curb verges 0.5-0.7 m outside live GM_ASPHALT at real
    # junctions, facing approaching traffic, vertical clearance 2.1 m (height 2.35).
    sign_specs = [
        ((1016.50, -260.05), 0.0, "Z350", 2.35),
        ((996.70, -268.30), 90.0, "Z283", 2.35),
        ((1021.55, -246.85), 0.0, "Z205", 2.35),
    ]
    for sp, yaw, code, h in sign_specs:
        scene.add_stvo_sign(sp, yaw=yaw, code=code, height=h)

    # ------------------------------------------------------------------
    # G) Native Tree Instances (mz22_tree_* prefix, 0 baked 3D trees)
    # ------------------------------------------------------------------
    tree_specs = [
        ((972.0, -247.0), "linden", 0.85, 25.0),
        ((996.0, -248.0), "linden", 0.82, 115.0),
        ((1004.0, -245.5), "oak", 0.85, 210.0),
        ((1011.0, -246.5), "birch", 0.80, 310.0),
        ((1015.8, -274.2), "linden", 0.80, 65.0),
        ((1020.5, -251.0), "oak", 0.84, 160.0),
        ((1036.5, -279.0), "linden", 0.80, 240.0),
        ((1042.5, -249.0), "linden", 0.78, 15.0),
        ((1052.5, -242.0), "linden", 0.80, 200.0),
        ((1064.0, -260.0), "linden", 0.78, 95.0),
    ]
    for ti, (pt, sp, sc, yw) in enumerate(tree_specs, start=1):
        add_mz22_tree(scene, ti, pt, species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz22_telemetry"] = MZ22_TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-22 BIRKENALLEE WEST / NORDHOFF MID -- BUILD & HARD-GATE REPORT")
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
    print(f"  Kerb Profiles     : {json.dumps(MZ22_TELEMETRY['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
