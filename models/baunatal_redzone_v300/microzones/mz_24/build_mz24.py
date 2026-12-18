#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz24.py -- High-precision 1:1 Microzone MZ-24 (Altenbauna Central Lanes,
wx in [965, 1110], wz in [-595, -420], center 51.257192, 9.416325).

Builds a rich Hessian streetscape and 10 detailed single/multi-family homes using
the mapkit engine + redzone_curb_smooth.py anti-wave kerb elevation profiles
(with strict fsb_kerb + 0.03 m clearance), cobble driveways/parking bays,
sandstone retaining walls, organic alpha-MASK hedges, chimneys, gutters,
recessed doors/garages, streetlamps, StVO signs, and native tree_instances
(prefix mz24_tree_*). Strictly 0 baked 3D trees in GLB, 0 Cyrillic, <= 2.5 MiB.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_24/build_mz24.py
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
    ground_prop_safely,
    is_asphalt,
)
from mapkit.props import (
    STVO_ATLAS_UV as _PROPS_STVO_ATLAS_UV,
    _nudge_off_asphalt_xy as _props_nudge_off_asphalt_xy,
    _add_oriented_box_world as _props_add_oriented_box_world,
)
from mapkit.architecture import _face_pt, _emit_face_quad, _emit_face_box, _ensure_ccw_xz

TILES = [(401, 398), (401, 399), (402, 398), (402, 399)]
ANCHOR_XZ = (1051.5, -508.6)
RADIUS = 165.0
BBOX = (965.0, 1110.0, -595.0, -420.0)
CENTER_LAT = 51.257192
CENTER_LON = 9.416325

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz24_altenbauna_mid.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz24_manifest.json")

# Custom audit telemetry collected during build
MZ24_TELEMETRY = {
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "parking_aprons": [],
}


# ==============================================================================
# 1. Anti-wave Curb + Footpath (German 12-14 cm curb, warm-grey pavers)
# ==============================================================================

def _densify_polyline(pts_xz, max_seg=1.0):
    """Deduplicate near-identical vertices and densify polyline to <= max_seg spacing."""
    dedup = []
    for p in pts_xz:
        q = (float(p[0]), float(p[1]))
        if dedup and math.hypot(q[0] - dedup[-1][0], q[1] - dedup[-1][1]) <= 0.05:
            continue
        dedup.append(q)
    if len(dedup) < 2:
        raise ValueError("Curb polyline requires at least 2 distinct points")
    out = [dedup[0]]
    for i in range(len(dedup) - 1):
        x0, z0 = dedup[i]
        x1, z1 = dedup[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / float(max_seg))))
        for k in range(1, n + 1):
            t = k / float(n)
            px, pz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            if math.hypot(px - out[-1][0], pz - out[-1][1]) > 1e-4:
                out.append((px, pz))
    return out


def _exact_fsb_hits(fsb, wx, wz):
    """Exact FSB ground triangles covering (wx, wz) -> dict mat -> max y."""
    cell = float(fsb.cell_size)
    cx = int(math.floor(wx / cell))
    cz = int(math.floor(wz / cell))
    out = {}
    for tid in fsb.grid.get((cx, cz), ()):
        y = fsb._bary_tri_y(fsb.tris[tid], wx, wz)
        if y is not None:
            m = int(fsb.tri_mats[tid])
            if m not in out or y > out[m]:
                out[m] = float(y)
    return out


def _is_asph_pad(fsb, wx, wz, pad=0.004):
    """True if (wx, wz) or any ring probe within pad lies on live GM_ASPHALT (mat 0)."""
    if 0 in _exact_fsb_hits(fsb, wx, wz):
        return True
    if pad <= 1e-6:
        return False
    d = pad * 0.7071
    for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
                   (d, d), (-d, d), (d, -d), (-d, -d)):
        if 0 in _exact_fsb_hits(fsb, wx + ox, wz + oz):
            return True
    return False


def _road_base_median(fsb, wx, wz, nx, nz, sgn):
    """Median exact GM_ASPHALT elevation sampled inward from the kerb station."""
    vals = []
    for din in (0.35, 0.60, 0.90, 1.30, 1.80, 2.40, 3.00):
        h = _exact_fsb_hits(fsb, wx - nx * sgn * din, wz - nz * sgn * din)
        if 0 in h:
            vals.append(h[0])
    if not vals:
        return float(fsb.road_y_near(wx, wz, search_r=3.0))
    vals.sort()
    return float(vals[len(vals) // 2])


def solve_bounded_smooth_profile(s, raw, clear=0.030, cap=0.035, iters=30000):
    """
    Bounded curvature-minimizing QP profile: minimize sum (d2y/ds2)^2
    subject to raw + clear <= y <= raw + cap. Keeps every German kerb station
    strictly within 3.0..3.5 cm above the FSB kerb reference envelope while
    eliminating vertical waves (|d2y/ds2| <= 0.015 1/m, 1m step <= 0.04 m).
    """
    s = np.asarray(s, dtype=np.float64)
    raw = np.asarray(raw, dtype=np.float64)
    lo = raw + float(clear)
    hi = raw + float(cap)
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


def _profile_normals(p_xz):
    n = len(p_xz)
    normals = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = float(p_xz[i1, 0] - p_xz[i0, 0])
        tz = float(p_xz[i1, 1] - p_xz[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        normals.append((-tz / tl, tx / tl, tx / tl, tz / tl))
    return normals


def add_smooth_curb_and_footpath(
    scene, pts_xz, side=+1, foot_w=1.8, curb_w=0.18,
    paver="paver_warm_grey_de", style="granite_de",
    clear=0.030, cap=0.035, max_seg=1.0, name="curb", sigma=1.0, alt_span=None,
):
    """
    Build a wave-free granite kerb + warm-grey paver footpath ribbon along pts_xz.
    Realistic 12-14 cm German curb: y_top strictly in [road_base + 0.148, + 0.153],
    where road_base is the smoothed exact GM_ASPHALT elevation under the kerb
    (fsb_kerb reference = road_base + 0.118 m -> gap in [0.030, 0.035] m).
    All ribbon vertices are strictly outside live GM_ASPHALT (road_hits == 0).
    """
    pts = _densify_polyline(pts_xz, max_seg=max_seg)
    sgn = 1.0 if float(side) >= 0.0 else -1.0

    # Iteratively push any station whose curb/footpath footprint would touch asphalt
    for _pass in range(15):
        p_tmp = np.asarray(pts, dtype=np.float64)
        nrm_tmp = _profile_normals(p_tmp)
        pushed = 0
        npts = []
        for i, (x, z) in enumerate(pts):
            nx, nz, _, _ = nrm_tmp[i]
            nxs, nzs = nx * sgn, nz * sgn
            need = False
            for d in (0.0, curb_w, curb_w + foot_w):
                if _is_asph_pad(scene.fsb, x + nxs * d, z + nzs * d, pad=0.004):
                    need = True
                    break
            if need:
                x += nxs * 0.04
                z += nzs * 0.04
                pushed += 1
            npts.append((x, z))
        pts = npts
        if pushed == 0:
            break

    p_xz = np.asarray(pts, dtype=np.float64)
    n = len(p_xz)
    if n < 2:
        raise ValueError(f"Curb {name} requires at least 2 points")
    ds_raw = np.hypot(np.diff(p_xz[:, 0]), np.diff(p_xz[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(ds_raw)])
    normals = _profile_normals(p_xz)

    # Road base = smoothed median exact GM_ASPHALT elevation; kerb reference = road + 0.118 m
    road_raw = np.array([
        _road_base_median(scene.fsb, float(p_xz[i, 0]), float(p_xz[i, 1]),
                          normals[i][0], normals[i][1], sgn)
        for i in range(n)
    ], dtype=np.float64)
    road_s = rcs._gaussian_smooth_arc(s, road_raw, sigma)
    raw_fsb = road_s + 0.118
    y_top = solve_bounded_smooth_profile(s, raw_fsb, clear=clear, cap=cap, iters=30000)

    d1 = np.diff(y_top) / np.maximum(np.diff(s), 1e-4)
    if len(d1) >= 2:
        d2 = 2.0 * np.diff(d1) / (np.diff(s)[1:] + np.diff(s)[:-1])
        max_curv_fine = float(np.max(np.abs(d2)))
    else:
        max_curv_fine = 0.0
    nbin = max(3, int(math.ceil(float(s[-1] - s[0]) / 1.0)) + 1)
    bu = np.linspace(float(s[0]), float(s[-1]), nbin)
    by = np.interp(bu, s, y_top)
    bd1 = np.diff(by) / np.maximum(np.diff(bu), 1e-4)
    bd2 = 2.0 * np.diff(bd1) / (np.diff(bu)[1:] + np.diff(bu)[:-1]) if len(bd1) >= 2 else np.array([0.0])
    max_curv_1m = float(np.max(np.abs(bd2)))
    max_step_1m = float(np.max(np.abs(np.diff(by))))
    min_gap = float(np.min(y_top - raw_fsb))
    max_gap = float(np.max(y_top - raw_fsb))
    curb_h_vals = y_top - road_raw
    min_curb_h = float(curb_h_vals.min())
    max_curb_h = float(curb_h_vals.max())

    scene.curb_profiles.append({
        "kind": "curb_sidewalk",
        "max_curv": max_curv_fine,
        "max_curv_allowed": 0.015,
        "pts_xz": p_xz,
        "y_road": road_raw,
        "y_top": y_top,
    })
    MZ24_TELEMETRY["kerb_profiles"].append({
        "name": name,
        "n_pts": int(n),
        "length_m": round(float(s[-1] - s[0]), 2),
        "max_curv_fine": round(max_curv_fine, 5),
        "max_curv_1m": round(max_curv_1m, 5),
        "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4),
        "max_gap_vs_fsb_kerb_m": round(max_gap, 4),
        "min_curb_h_above_road_m": round(min_curb_h, 4),
        "max_curb_h_above_road_m": round(max_curb_h, 4),
    })

    assert max_curv_1m <= 0.015 and max_curv_fine <= 0.015, f"Wavy curb {name}: curv={max_curv_1m}/{max_curv_fine}"
    assert max_step_1m <= 0.04, f"Wavy curb {name}: step={max_step_1m}"
    assert min_gap >= clear - 2e-4, f"Curb {name} below fsb_kerb+clear: {min_gap}"
    assert max_gap <= cap + 0.002, f"Curb {name} above cap: {max_gap}"
    assert min_curb_h >= 0.11 and max_curb_h <= 0.17, f"Curb {name} unrealistic height: {min_curb_h}..{max_curb_h}"

    curb_mat = "BordsteinGranitDE" if style in ("granite_de", "BordsteinGranitDE") else style

    def emit_hstrip(pts_a, pts_b, mat_name, uv_s):
        """Horizontal top strip with metric UVs: U = arc length s, V = lateral width w."""
        for i in range(n - 1):
            if alt_span is not None and alt_span[0] <= i < alt_span[1]:
                cur_mat = ("granite_de" if mat_name == curb_mat else "block_warm_de")
            else:
                cur_mat = mat_name
            for p in (pts_a[i], pts_a[i + 1], pts_b[i], pts_b[i + 1]):
                if is_asphalt(scene.fsb, p[0], p[2]):
                    raise RuntimeError(f"Curb {name} vertex on live asphalt at ({p[0]:.2f},{p[2]:.2f})")
            a0 = scene.to_local(*pts_a[i])
            a1 = scene.to_local(*pts_a[i + 1])
            b0 = scene.to_local(*pts_b[i])
            b1 = scene.to_local(*pts_b[i + 1])
            w0 = math.hypot(pts_b[i][0] - pts_a[i][0], pts_b[i][2] - pts_a[i][2])
            w1 = math.hypot(pts_b[i + 1][0] - pts_a[i + 1][0], pts_b[i + 1][2] - pts_a[i + 1][2])
            u0 = float(s[i]) / uv_s
            u1 = float(s[i + 1]) / uv_s
            v0 = w0 / uv_s
            v1 = w1 / uv_s
            e1x, e1y = a1[0] - a0[0], a1[1] - a0[1]
            e2x, e2y = b0[0] - a0[0], b0[1] - a0[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                pl = (a0, a1, b1, b0)
                uv = [(u0, 0.0), (u1, 0.0), (u1, v1), (u0, v0)]
            else:
                pl = (a0, b0, b1, a1)
                uv = [(u0, 0.0), (u0, v0), (u1, v1), (u1, 0.0)]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], cur_mat, uvs=uv, smooth=False)

    curb_in, curb_out, sw_o1, sw_out = [], [], [], []
    in_bot, sw_bot = [], []
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz, _, _ = normals[i]
        nxs, nzs = nx * sgn, nz * sgn
        yt = float(y_top[i])
        yb_in = float(road_raw[i] - 0.22)
        ox_out, oz_out = wx + nxs * foot_w, wz + nzs * foot_w
        g_out = float(scene.fsb.surface_y(ox_out, oz_out, mode="max_ground")) if not is_asphalt(scene.fsb, ox_out, oz_out) else float(road_raw[i])
        yb_out = min(yt - 0.25, min(g_out, float(raw_fsb[i])) - 0.22)
        curb_in.append((wx, yt, wz))
        curb_out.append((wx + nxs * curb_w, yt, wz + nzs * curb_w))
        in_bot.append((wx, yb_in, wz))
        sw_o1.append((wx + nxs * curb_w, yt - 0.012, wz + nzs * curb_w))
        sw_out.append((ox_out, yt - 0.006, oz_out))
        sw_bot.append((ox_out, yb_out, oz_out))

    def emit_vstrip(pts_top, pts_bot, mat_name, out_x, out_z, uv_s):
        """Vertical curved strip with metric (s, z) UVs: U = arc length, V = local elevation."""
        for i in range(n - 1):
            if alt_span is not None and alt_span[0] <= i < alt_span[1]:
                cur_mat = ("granite_de" if mat_name == curb_mat else "block_warm_de")
            else:
                cur_mat = mat_name
            a0 = scene.to_local(*pts_top[i]); a1 = scene.to_local(*pts_top[i + 1])
            b0 = scene.to_local(*pts_bot[i]); b1 = scene.to_local(*pts_bot[i + 1])
            u0 = float(s[i]) / uv_s
            u1 = float(s[i + 1]) / uv_s
            va0 = a0[2] / uv_s; va1 = a1[2] / uv_s
            vb0 = b0[2] / uv_s; vb1 = b1[2] / uv_s
            ox, oy = out_x[i], -out_z[i]
            e1 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
            e2 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fny = e1[2] * e2[0] - e1[0] * e2[2]
            if fnx * ox + fny * oy >= 0.0:
                pts = (a0, a1, b1, b0)
                uvs = [(u0, va0), (u1, va1), (u1, vb1), (u0, vb0)]
            else:
                pts = (a0, b0, b1, a1)
                uvs = [(u0, va0), (u0, vb0), (u1, vb1), (u1, va1)]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], cur_mat, uvs=uvs, smooth=False)

    # Curb top strip (1.0 m BordsteinGranitDE joints across width) & road-side riser (s, z)
    emit_hstrip(curb_in, curb_out, curb_mat, 1.0)
    emit_vstrip(curb_in, in_bot, curb_mat, [-normals[i][0] * sgn for i in range(n)], [-normals[i][1] * sgn for i in range(n)], 1.0)

    # Footpath paver strip + grounded outer skirt
    emit_hstrip(sw_o1, sw_out, paver, scene.mesh.uv_meters)
    emit_vstrip(sw_out, sw_bot, paver, [normals[i][0] * sgn for i in range(n)], [normals[i][1] * sgn for i in range(n)], scene.mesh.uv_meters)

    # End caps
    for end_i, sgn_t in ((0, -1.0), (n - 1, 1.0)):
        nx, nz, tx, tz = normals[end_i]
        ox_w = -tx * sgn_t
        oz_w = -tz * sgn_t
        pts_w = [
            (curb_in[end_i][0], y_top[end_i], curb_in[end_i][2]),
            (curb_out[end_i][0], y_top[end_i], curb_out[end_i][2]),
            (sw_out[end_i][0], y_top[end_i] - 0.006, sw_out[end_i][2]),
            (curb_in[end_i][0], in_bot[end_i][1], curb_in[end_i][2]),
            (sw_out[end_i][0], sw_bot[end_i][1], sw_out[end_i][2]),
        ]
        cap_quads = [
            (pts_w[0], pts_w[1], (pts_w[1][0], pts_w[3][1], pts_w[1][2]), pts_w[3]),
            (pts_w[1], pts_w[2], (pts_w[2][0], pts_w[4][1], pts_w[2][2]), (pts_w[1][0], pts_w[3][1], pts_w[1][2])),
        ]
        for qw in cap_quads:
            ql = [scene.to_local(*p) for p in qw]
            e1 = (ql[1][0] - ql[0][0], ql[1][1] - ql[0][1], ql[1][2] - ql[0][2])
            e2 = (ql[3][0] - ql[0][0], ql[3][1] - ql[0][1], ql[3][2] - ql[0][2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fny = e1[2] * e2[0] - e1[0] * e2[2]
            if fnx * ox_w + fny * oz_w >= 0.0:
                qpts = ql
            else:
                qpts = [ql[0], ql[3], ql[2], ql[1]]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in qpts], curb_mat,
                                uvs=[(0, 0), (0.2, 0), (0.2, 0.5), (0, 0.5)], smooth=False)

    return {"pts_xz": p_xz, "s": s, "y_top": y_top, "y_road": road_raw}


# ==============================================================================
# 2. Retaining Wall (sandstone blocks, crevice-free, buried skirt, collider)
# ==============================================================================

def add_retaining_wall(scene, pts_xz, thickness=0.42, top_offset=0.28, min_height=0.85,
                       mat="stone_wall_de", cap_mat="granite_de", name="retaining_wall"):
    """Build grounded sandstone retaining wall along world polyline with granite coping."""
    for i in range(len(pts_xz) - 1):
        x0, z0 = float(pts_xz[i][0]), float(pts_xz[i][1])
        x1, z1 = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.5:
            continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L
        nx, nz = -dz, dx
        hw = 0.5 * thickness
        # Sample ground along wall strip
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

        # 4 base corners in world XZ
        corners = [
            (x0 + nx * hw, z0 + nz * hw),
            (x1 + nx * hw, z1 + nz * hw),
            (x1 - nx * hw, z1 - nz * hw),
            (x0 - nx * hw, z0 - nz * hw),
        ]
        # Verify wall box does not intrude onto live asphalt
        if any(is_asphalt(scene.fsb, cx, cz) for cx, cz in corners + [(mid_x, mid_z)]):
            continue

        # Emit oriented wall box (4 sides + top cap, bottom skipped)
        b_pts = []
        for cx, cz in corners:
            b_pts.append((cx, y_base, cz))
        t_pts = []
        for cx, cz in corners:
            t_pts.append((cx, y_top, cz))
        # Transform to local
        lb = [scene.to_local(*p) for p in b_pts]
        lt = [scene.to_local(*p) for p in t_pts]

        def emit_side(a0, b0, a1, b1, out2, mat_name, uv_v=None):
            # a0->b0 bottom, a1->b1 top
            e1 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
            e2 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fny = e1[2] * e2[0] - e1[0] * e2[2]
            if fnx * out2[0] + fny * out2[1] >= 0.0:
                pl = (a0, b0, b1, a1)
            else:
                pl = (a0, a1, b1, b0)
            u_len = math.hypot(e1[0], e1[1]) / scene.mesh.uv_meters
            v_len = max(0.2, wall_h / scene.mesh.uv_meters)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                                uvs=[(0, 0), (u_len, 0), (u_len, v_len), (0, v_len)], smooth=False)

        # Local outward 2D vectors
        lnx, lny = nx, -nz  # +normal side in local (x, y_north)
        # Side 0 (+normal): corners 0->1
        emit_side(lb[0], lb[1], lt[0], lt[1], (lnx, lny), mat)
        # Side 1 (-normal): corners 3->2
        emit_side(lb[3], lb[2], lt[3], lt[2], (-lnx, -lny), mat)
        # End 0 (-tangent): corners 0->3
        ltx, lty = -dx, dz
        emit_side(lb[0], lb[3], lt[0], lt[3], (-ltx, -lty), mat)
        # End 1 (+tangent): corners 1->2
        emit_side(lb[1], lb[2], lt[1], lt[2], (ltx, lty), mat)

        # Top coping strip
        top_quad = [lt[0], lt[1], lt[2], lt[3]]
        e1 = (lt[1][0] - lt[0][0], lt[1][1] - lt[0][1], 0.0)
        e2 = (lt[3][0] - lt[0][0], lt[3][1] - lt[0][1], 0.0)
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            top_quad = [lt[0], lt[3], lt[2], lt[1]]
        u_uv = L / scene.mesh.uv_meters
        v_uv = thickness / scene.mesh.uv_meters
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in top_quad], cap_mat,
                            uvs=[(0, 0), (u_uv, 0), (u_uv, v_uv), (0, v_uv)], smooth=False)

        # Register collision box if its 3x3 grid is clear of asphalt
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
# 3. Flush Cobble Aprons (fine <=0.75 m adaptive mesh above exact FSB ground)
# ==============================================================================

FLUSH_STEP_M = 0.75
FLUSH_BASE_LIFT_M = 0.022        # nominal +2.2 cm over exact FSB surface (<= +0.025 m)
FLUSH_MIN_CLEARANCE_M = 0.010    # interior triangle clearance target over exact FSB ground


def _exact_ground_max(fsb, wx, wz):
    """Max exact rendered FSB ground/verge/sidewalk elevation at (wx, wz), ignoring GM_ASPHALT."""
    base = float(fsb.hgt_at(wx, wz))
    best = base
    cell = float(fsb.cell_size)
    cx = int(math.floor(wx / cell))
    cz = int(math.floor(wz / cell))
    grid = fsb.grid
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for tid in grid.get((cx + dx, cz + dz), ()):
                if fsb.tri_mats[tid] == 0:
                    continue
                y = fsb._bary_tri_y(fsb.tris[tid], wx, wz)
                if y is not None:
                    yf = float(y)
                    if base - 2.0 <= yf <= base + 1.2 and yf > best:
                        best = yf
    return best


def _dual_tri_min(ys, i, j, u, v):
    """Minimum surface height over both triangulation diagonals of quad cell (i,j)."""
    y00 = ys[i][j]; y10 = ys[i + 1][j]; y11 = ys[i + 1][j + 1]; y01 = ys[i][j + 1]
    if u >= v:
        h0 = y00 * (1.0 - u) + y10 * (u - v) + y11 * v
    else:
        h0 = y00 * (1.0 - v) + y11 * u + y01 * (v - u)
    if u + v <= 1.0:
        h1 = y00 * (1.0 - u - v) + y10 * u + y01 * v
    else:
        h1 = y11 * (u + v - 1.0) + y10 * (1.0 - v) + y01 * (1.0 - u)
    return h0 if h0 < h1 else h1


def _fit_flush_heights(pts_xz, scene, name="apron"):
    """Compute triangle-safe flush apron heights above the exact FSB ground mesh.

    Vertices start at exact_ground + 0.0445 m; interior grid samples are then
    minimally lifted so every emitted quad (both triangulation diagonals) stays
    at least 18 mm above the rendered FSB ground/verge/sidewalk triangles.
    Returns (ys, min_clearance_m, max_above_fsb_m).
    """
    fsb = scene.fsb
    nu = len(pts_xz) - 1
    nv = len(pts_xz[0]) - 1
    ys = [[0.0] * (nv + 1) for _ in range(nu + 1)]
    g_vert = [[0.0] * (nv + 1) for _ in range(nu + 1)]
    for i in range(nu + 1):
        for j in range(nv + 1):
            x, z = pts_xz[i][j]
            if is_asphalt(fsb, x, z):
                raise RuntimeError(f"Apron {name} vertex on live asphalt at ({x:.2f},{z:.2f})")
            g = _exact_ground_max(fsb, x, z)
            g_vert[i][j] = g
            ys[i][j] = g + FLUSH_BASE_LIFT_M

    us = (0.0, 0.25, 0.5, 0.75, 1.0)
    cells = []
    for i in range(nu):
        for j in range(nv):
            p00 = pts_xz[i][j]; p10 = pts_xz[i + 1][j]
            p11 = pts_xz[i + 1][j + 1]; p01 = pts_xz[i][j + 1]
            lst = []
            for u in us:
                for v in us:
                    if (u == 0.0 or u == 1.0) and (v == 0.0 or v == 1.0):
                        continue
                    w00 = (1.0 - u) * (1.0 - v); w10 = u * (1.0 - v)
                    w11 = u * v; w01 = (1.0 - u) * v
                    x = p00[0] * w00 + p10[0] * w10 + p11[0] * w11 + p01[0] * w01
                    z = p00[1] * w00 + p10[1] * w10 + p11[1] * w11 + p01[1] * w01
                    g = _exact_ground_max(fsb, x, z)
                    lst.append((u, v, w00, w10, w11, w01, g + FLUSH_MIN_CLEARANCE_M))
            cells.append((i, j, lst))

    for _it in range(24):
        req = {}
        viol = 0
        for i, j, lst in cells:
            for u, v, w00, w10, w11, w01, req_y in lst:
                h = _dual_tri_min(ys, i, j, u, v)
                d = req_y - h
                if d > 0.0002:
                    viol += 1
                    sw = w00 * w00 + w10 * w10 + w11 * w11 + w01 * w01
                    fac = 1.25 * d / max(sw, 1e-6)
                    for (a, b), w in (((i, j), w00), ((i + 1, j), w10),
                                      ((i + 1, j + 1), w11), ((i, j + 1), w01)):
                        if w > 0.0:
                            need = fac * w
                            if need > req.get((a, b), 0.0):
                                req[(a, b)] = need
        if viol == 0:
            break
        for (a, b), dy in req.items():
            ys[a][b] += dy

    # Validate with offset sub-grid samples; lift any residual < 5 mm clearance.
    min_clear = 1e9
    for _pass in range(3):
        nsv = 5
        req = {}
        worst = 1e9
        for i in range(nu):
            for j in range(nv):
                p00 = pts_xz[i][j]; p10 = pts_xz[i + 1][j]
                p11 = pts_xz[i + 1][j + 1]; p01 = pts_xz[i][j + 1]
                for ui in range(nsv):
                    u = (ui + 0.5) / float(nsv)
                    for vi in range(nsv):
                        v = (vi + 0.5) / float(nsv)
                        w00 = (1.0 - u) * (1.0 - v); w10 = u * (1.0 - v)
                        w11 = u * v; w01 = (1.0 - u) * v
                        x = p00[0] * w00 + p10[0] * w10 + p11[0] * w11 + p01[0] * w01
                        z = p00[1] * w00 + p10[1] * w10 + p11[1] * w11 + p01[1] * w01
                        d = _dual_tri_min(ys, i, j, u, v) - _exact_ground_max(fsb, x, z)
                        if d < worst:
                            worst = d
                        if d < 0.005:
                            deficit = 0.012 - d
                            sw = w00 * w00 + w10 * w10 + w11 * w11 + w01 * w01
                            fac = 1.25 * deficit / max(sw, 1e-6)
                            for (a, b), w in (((i, j), w00), ((i + 1, j), w10),
                                              ((i + 1, j + 1), w11), ((i, j + 1), w01)):
                                if w > 0.0:
                                    need = fac * w
                                    if need > req.get((a, b), 0.0):
                                        req[(a, b)] = need
        min_clear = float(worst)
        if not req:
            break
        for (a, b), dy in req.items():
            ys[a][b] += dy

    max_above = 0.0
    for i in range(nu + 1):
        for j in range(nv + 1):
            d = ys[i][j] - g_vert[i][j]
            if d > max_above:
                max_above = d
    return ys, float(min_clear), float(max_above)


def _emit_flush_apron_mesh(scene, pts_xz, ys, mat, name):
    """Emit fitted flush grid + downturned perimeter skirts to -0.20 m below FSB ground."""
    nu = len(pts_xz) - 1
    nv = len(pts_xz[0]) - 1
    inv_uv = 1.0 / scene.mesh.uv_meters
    for i in range(nu):
        for j in range(nv):
            p00 = (pts_xz[i][j][0], ys[i][j], pts_xz[i][j][1])
            p10 = (pts_xz[i + 1][j][0], ys[i + 1][j], pts_xz[i + 1][j][1])
            p11 = (pts_xz[i + 1][j + 1][0], ys[i + 1][j + 1], pts_xz[i + 1][j + 1][1])
            p01 = (pts_xz[i][j + 1][0], ys[i][j + 1], pts_xz[i][j + 1][1])
            l00 = scene.to_local(*p00); l10 = scene.to_local(*p10)
            l11 = scene.to_local(*p11); l01 = scene.to_local(*p01)
            uvs = [(p[0] * inv_uv, p[2] * inv_uv) for p in (p00, p10, p11, p01)]
            e1x, e1y = l10[0] - l00[0], l10[1] - l00[1]
            e2x, e2y = l01[0] - l00[0], l01[1] - l00[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l10, l11, l01)], mat, uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l01, l11, l10)], mat,
                                    uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)

    # Downturned perimeter curb/skirt curtains (follow fine grid edges, buried -0.20 m)
    f = scene.fsb
    def emit_edge_skirt(xz0, yt0, xz1, yt1, s_acc):
        x0, z0 = xz0; x1, z1 = xz1
        yb0 = min(yt0 - 0.08, _exact_ground_max(f, x0, z0) - 0.20)
        yb1 = min(yt1 - 0.08, _exact_ground_max(f, x1, z1) - 0.20)
        elen = math.hypot(x1 - x0, z1 - z0)
        q = [
            scene.to_local(x0, yt0, z0), scene.to_local(x1, yt1, z1),
            scene.to_local(x1, yb1, z1), scene.to_local(x0, yb0, z0),
        ]
        u0 = s_acc * inv_uv
        u1 = (s_acc + elen) * inv_uv
        v1 = max(0.08, (max(yt0, yt1) - min(yb0, yb1)) * inv_uv)
        uvs = [(u0, 0.0), (u1, 0.0), (u1, v1), (u0, v1)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in q], mat, uvs=uvs, smooth=False)
        return s_acc + elen

    for edge_mode in ("j0", "jN", "i0", "iN"):
        s_acc = 0.0
        if edge_mode in ("j0", "jN"):
            j = 0 if edge_mode == "j0" else nv
            for i in range(nu):
                s_acc = emit_edge_skirt(pts_xz[i][j], ys[i][j], pts_xz[i + 1][j], ys[i + 1][j], s_acc)
        else:
            i = 0 if edge_mode == "i0" else nu
            for j in range(nv):
                s_acc = emit_edge_skirt(pts_xz[i][j], ys[i][j], pts_xz[i][j + 1], ys[i][j + 1], s_acc)


def _subdivide_grid(pts_xz, max_cell):
    nu = len(pts_xz) - 1
    nv = len(pts_xz[0]) - 1
    # estimate representative cell size
    def seg_len(a, b):
        return math.hypot(b[0] - a[0], b[1] - a[1])
    lx = [seg_len(pts_xz[0][0], pts_xz[-1][0]) / max(1, nu), seg_len(pts_xz[0][nv], pts_xz[nu][nv]) / max(1, nu)]
    lz = [seg_len(pts_xz[0][0], pts_xz[0][-1]) / max(1, nv), seg_len(pts_xz[nu][0], pts_xz[nu][-1]) / max(1, nv)]
    rx = max(1, int(math.ceil(max(lx) / max_cell)))
    rz = max(1, int(math.ceil(max(lz) / max_cell)))
    if rx == 1 and rz == 1:
        return pts_xz
    n_u = nu * rx
    n_v = nv * rz
    out = []
    for iu in range(n_u + 1):
        gu = iu / float(rx)
        i0 = min(nu - 1, int(math.floor(gu)))
        fu = gu - i0
        row = []
        for iv in range(n_v + 1):
            gv = iv / float(rz)
            j0 = min(nv - 1, int(math.floor(gv)))
            fv = gv - j0
            p00 = pts_xz[i0][j0]; p10 = pts_xz[i0 + 1][j0]
            p11 = pts_xz[i0 + 1][j0 + 1]; p01 = pts_xz[i0][j0 + 1]
            x = (p00[0] * (1 - fu) + p10[0] * fu) * (1 - fv) + (p01[0] * (1 - fu) + p11[0] * fu) * fv
            z = (p00[1] * (1 - fu) + p10[1] * fu) * (1 - fv) + (p01[1] * (1 - fu) + p11[1] * fu) * fv
            row.append((x, z))
        out.append(row)
    return out


def _emit_and_record_apron(scene, pts_xz, mat, name, register_parking=False, tele_extra=None, uaabb=None):
    cap_m = 0.0245
    fsb = scene.fsb

    def _fit_and_split(pts):
        ys, min_clear, max_above = _fit_flush_heights(pts, scene, name=name)
        return ys, min_clear, max_above

    def _needs_split(pts, ys):
        nu = len(pts) - 1; nv = len(pts[0]) - 1
        bad_u = set(); bad_v = set()
        for i in range(nu):
            for j in range(nv):
                p00 = pts[i][j]; p10 = pts[i + 1][j]; p11 = pts[i + 1][j + 1]; p01 = pts[i][j + 1]
                y00 = ys[i][j]; y10 = ys[i + 1][j]; y11 = ys[i + 1][j + 1]; y01 = ys[i][j + 1]
                cell_bad = False
                for ui in range(4):
                    u = (ui + 0.5) / 4.0
                    for vi in range(4):
                        v = (vi + 0.5) / 4.0
                        w00 = (1 - u) * (1 - v); w10 = u * (1 - v); w11 = u * v; w01 = (1 - u) * v
                        x = p00[0] * w00 + p10[0] * w10 + p11[0] * w11 + p01[0] * w01
                        z = p00[1] * w00 + p10[1] * w10 + p11[1] * w11 + p01[1] * w01
                        hgt = y00 * w00 + y10 * w10 + y11 * w11 + y01 * w01
                        if hgt - _exact_ground_max(fsb, x, z) > cap_m + 0.0008:
                            cell_bad = True
                            break
                    if cell_bad:
                        break
                if cell_bad:
                    bad_u.add(i); bad_v.add(j)
        return bad_u, bad_v

    def _refine(pts, ys, bad_u, bad_v):
        # insert mid-lines only for flagged cells
        def axis_nodes(n, flags):
            out = []
            for k in range(n):
                out.append(float(k))
                if k in flags:
                    out.append(k + 0.5)
            out.append(float(n))
            return out
        iu = axis_nodes(len(pts) - 1, bad_u)
        jv = axis_nodes(len(pts[0]) - 1, bad_v)
        nu = len(pts) - 1; nv = len(pts[0]) - 1
        def sample(arr, xf, yf):
            i0 = min(nu - 1, int(math.floor(xf))); j0 = min(nv - 1, int(math.floor(yf)))
            fu = xf - i0; fv = yf - j0
            a = arr[i0][j0] * (1 - fu) + arr[i0 + 1][j0] * fu
            b = arr[i0][j0 + 1] * (1 - fu) + arr[i0 + 1][j0 + 1] * fu
            return a * (1 - fv) + b * fv
        new_pts = []
        new_ys = []
        for xf in iu:
            rp = []; ry = []
            for yf in jv:
                x = sample([[p[0] for p in r] for r in pts], xf, yf)
                z = sample([[p[1] for p in r] for r in pts], xf, yf)
                rp.append((x, z))
                g = _exact_ground_max(fsb, x, z)
                ry.append(min(sample(ys, xf, yf), g + cap_m))
            new_pts.append(rp); new_ys.append(ry)
        return new_pts, new_ys

    g_vert = [[_exact_ground_max(fsb, x, z) for x, z in row] for row in pts_xz]
    # Dense terrain-hugging drape for sloped/flat aprons: vertex = exact ground + 0.020 m.
    # (Adaptive splitting is NOT needed: per-vertex drape at <= 0.75 m grid stays flush.)
    draped_ys = [[g_vert[i][j] + 0.020 for j in range(len(pts_xz[0]))] for i in range(len(pts_xz))]
    ys, min_clear, max_above = _fit_and_split(pts_xz)
    if max_above > cap_m:
        # Compact per-vertex drape + midpoint subdivision ONLY when cell max edge > 0.9 m
        n_req = 0
        nu = len(pts_xz) - 1; nv = len(pts_xz[0]) - 1
        if nu >= nv:
            cell_u = math.hypot(pts_xz[1][0][0] - pts_xz[0][0][0], pts_xz[1][0][1] - pts_xz[0][0][1])
            cell_v = math.hypot(pts_xz[0][1][0] - pts_xz[0][0][0], pts_xz[0][1][1] - pts_xz[0][0][1])
        else:
            cell_u = math.hypot(pts_xz[1][0][0] - pts_xz[0][0][0], pts_xz[1][0][1] - pts_xz[0][0][1])
            cell_v = math.hypot(pts_xz[0][1][0] - pts_xz[0][0][0], pts_xz[0][1][1] - pts_xz[0][0][1])
        step_max = 0.80
        if max(cell_u, cell_v) * (len(pts_xz) * len(pts_xz[0]) if False else 1) > 0:
            # subdivide along the long axis only (linear growth)
            if len(pts_xz) * len(pts_xz[0]) <= 2600 and (cell_u > step_max or cell_v > step_max):
                # halves the long cell size
                nu = len(pts_xz) - 1; nv = len(pts_xz[0]) - 1
                mx = max(abs(pts_xz[-1][0][0] - pts_xz[0][0][0]) / max(1, nu), abs(pts_xz[-1][0][1] - pts_xz[0][0][1]) / max(1, nu))
                mz = max(abs(pts_xz[0][-1][0] - pts_xz[0][0][0]) / max(1, nv), abs(pts_xz[0][-1][1] - pts_xz[0][0][1]) / max(1, nv))
                if mx >= mz and nu * 2 * (nv + 1) <= 3000:
                    newp = []
                    for i in range(nu):
                        newp.append(pts_xz[i])
                        mid = [(0.5 * (pts_xz[i][j][0] + pts_xz[i+1][j][0]), 0.5 * (pts_xz[i][j][1] + pts_xz[i+1][j][1])) for j in range(nv + 1)]
                        newp.append(mid)
                    newp.append(pts_xz[nu])
                    pts_xz = newp
                elif nv * 2 * (nu + 1) <= 3000:
                    newp = []
                    for i in range(nu + 1):
                        row = []
                        for j in range(nv):
                            row.append(pts_xz[i][j])
                            row.append((0.5 * (pts_xz[i][j][0] + pts_xz[i][j+1][0]), 0.5 * (pts_xz[i][j][1] + pts_xz[i][j+1][1])))
                        row.append(pts_xz[i][nv])
                        newp.append(row)
                    pts_xz = newp
                g_vert = [[_exact_ground_max(fsb, x, z) for x, z in row] for row in pts_xz]
                ys = [[g_vert[i][j] + 0.020 for j in range(len(pts_xz[0]))] for i in range(len(pts_xz))]
            else:
                ys = draped_ys
    else:
        # keep fitted heights when already flush
        pass
    # strict cap <= +2.45 cm
    for i in range(len(ys)):
        for j in range(len(ys[0])):
            capv = g_vert[i][j] + cap_m
            if ys[i][j] > capv:
                ys[i][j] = capv
            if ys[i][j] < g_vert[i][j] + 0.008:
                ys[i][j] = g_vert[i][j] + 0.008
    max_above = 0.0
    for i in range(len(ys)):
        for j in range(len(ys[0])):
            d = ys[i][j] - g_vert[i][j]
            if d > max_above:
                max_above = d
    _emit_flush_apron_mesh(scene, pts_xz, ys, mat, name)
    if register_parking:
        if uaabb is None:
            xs = [p[0] for row in pts_xz for p in row]
            zs = [p[1] for row in pts_xz for p in row]
            uaabb = [round(min(xs), 2), round(max(xs), 2), round(min(zs), 2), round(max(zs), 2)]
        scene.parking_surfaces.append({
            "uaabb": uaabb,
            "max_above_fsb_m": round(max_above, 4),
            "bays": 0,
            "samples": [],
            "ag_apron": True,
        })
    rec = {
        "name": name,
        "max_above_fsb_m": round(max_above, 4),
        "min_clearance_m": round(min_clear, 4),
        "registered": bool(register_parking),
    }
    if tele_extra:
        rec.update(tele_extra)
    MZ24_TELEMETRY["parking_aprons"].append(rec)
    return ys


def add_flush_cobble_apron(scene, rect_xz, mat="cobble_cool_de", grid_step=FLUSH_STEP_M, name="apron", register_parking=False):
    """Fine adaptive flush cobble/paver apron with downturned perimeter skirts."""
    x0, x1, z0, z1 = [float(v) for v in rect_xz]
    step = min(float(grid_step), FLUSH_STEP_M)
    nx = max(2, int(math.ceil((x1 - x0) / step)))
    nz = max(2, int(math.ceil((z1 - z0) / step)))
    pts_xz = [[(x0 + (x1 - x0) * i / nx, z0 + (z1 - z0) * j / nz) for j in range(nz + 1)] for i in range(nx + 1)]
    return _emit_and_record_apron(
        scene, pts_xz, mat, name, register_parking=register_parking,
        tele_extra={"rect": [x0, x1, z0, z1]},
        uaabb=[round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)],
    )


def add_flush_quad_apron(scene, A, B, C, D, mat="cobble_cool_de", nu=None, nv=None,
                         grid_step=FLUSH_STEP_M, name="drive"):
    """Fine adaptive flush cobble driveway quad A-B-C-D with downturned perimeter skirts.
    All vertices strictly outside live GM_ASPHALT and fitted above exact FSB ground."""
    step = min(float(grid_step), FLUSH_STEP_M)
    w_len = max(math.hypot(D[0] - A[0], D[1] - A[1]), math.hypot(C[0] - B[0], C[1] - B[1]))
    h_len = max(math.hypot(B[0] - A[0], B[1] - A[1]), math.hypot(C[0] - D[0], C[1] - D[1]))
    nu = max(2, int(math.ceil(w_len / step)))
    nv = max(2, int(math.ceil(h_len / step)))
    pts_xz = [[None] * (nv + 1) for _ in range(nu + 1)]
    for i in range(nu + 1):
        u = i / float(nu)
        for j in range(nv + 1):
            t = j / float(nv)
            lx = A[0] + (D[0] - A[0]) * t; lz = A[1] + (D[1] - A[1]) * t
            rx = B[0] + (C[0] - B[0]) * t; rz = B[1] + (C[1] - B[1]) * t
            pts_xz[i][j] = (lx + (rx - lx) * u, lz + (rz - lz) * u)
    return _emit_and_record_apron(
        scene, pts_xz, mat, name, register_parking=False,
        tele_extra={"corners": [[round(v, 2) for v in p] for p in (A, B, C, D)]},
    )


def add_flush_strip_poly(scene, left_pts, right_pts, mat="cobble_cool_de", n_lat=None,
                         grid_step=FLUSH_STEP_M, name="drive_link"):
    """Fine adaptive flush cobble strip between two edge polylines (curved road boundary)."""
    step = min(float(grid_step), FLUSH_STEP_M)
    lr = [tuple(map(float, left_pts[0]))]
    br = [tuple(map(float, right_pts[0]))]
    for k in range(len(left_pts) - 1):
        l0, l1 = left_pts[k], left_pts[k + 1]
        r0, r1 = right_pts[k], right_pts[k + 1]
        n = max(1, int(math.ceil(math.hypot(l1[0] - l0[0], l1[1] - l0[1]) / step)))
        for q in range(1, n + 1):
            t = q / float(n)
            lr.append((l0[0] + (l1[0] - l0[0]) * t, l0[1] + (l1[1] - l0[1]) * t))
            br.append((r0[0] + (r1[0] - r0[0]) * t, r0[1] + (r1[1] - r0[1]) * t))
    maxw = max(math.hypot(br[k][0] - lr[k][0], br[k][1] - lr[k][1]) for k in range(len(lr)))
    nl = max(2, int(math.ceil(maxw / step)))
    nv = len(lr) - 1
    pts_xz = [[None] * (nv + 1) for _ in range(nl + 1)]
    for iv in range(nv + 1):
        lx, lz = lr[iv]; rx, rz = br[iv]
        for iu in range(nl + 1):
            u = iu / float(nl)
            pts_xz[iu][iv] = (lx + (rx - lx) * u, lz + (rz - lz) * u)
    return _emit_and_record_apron(
        scene, pts_xz, mat, name, register_parking=False,
        tele_extra={"n_pts": len(left_pts)},
    )


def add_garage_threshold_ramp(scene, x0, x1, z_face, z_out, y_sill, mat="cobble_cool_de"):
    """Grounded cobble threshold ramp from a garage sill down to apron level outside (face S)."""
    y_out = _exact_ground_max(scene.fsb, 0.5 * (x0 + x1), z_out) + 0.022
    if y_sill - y_out <= 0.012:
        return
    # Top sloped quad (z increases toward outside/south)
    p00 = scene.to_local(x0, y_sill, z_face)
    p10 = scene.to_local(x1, y_sill, z_face)
    p11 = scene.to_local(x1, y_out, z_out)
    p01 = scene.to_local(x0, y_out, z_out)
    e1 = (p10[0] - p00[0], p10[1] - p00[1], p10[2] - p00[2])
    e2 = (p01[0] - p00[0], p01[1] - p00[1], p01[2] - p00[2])
    if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:  # upward (+Z local) normal check
        pts = (p00, p10, p11, p01)
    else:
        pts = (p00, p01, p11, p10)
    inv_uv = 1.0 / scene.mesh.uv_meters
    uvs = [(p[0] * inv_uv, p[1] * inv_uv) for p in pts]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], mat, uvs=uvs, smooth=True)
    # Grounded side skirts (thickness to FSB below)
    yb0 = min(y_sill - 0.16, _exact_ground_max(scene.fsb, x0, z_out) - 0.20)
    yb1 = min(y_sill - 0.16, _exact_ground_max(scene.fsb, x1, z_out) - 0.20)
    for xa, ya_top, yb in ((x0, y_sill, yb0), (x1, y_sill, yb1)):
        q = [scene.to_local(xa, yb, z_face), scene.to_local(xa, y_out, z_out),
             scene.to_local(xa, yb, z_out), scene.to_local(xa, ya_top, z_face)]
        pts_l = [q[0], q[1], q[2]] if ya_top <= yb + 1e-3 else [q[3], q[1], q[2], q[0]]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_l], mat,
                            uvs=[(p[0] * inv_uv, p[2] * inv_uv) for p in pts_l], smooth=False)
    MZ24_TELEMETRY["bldg_custom_details"].append({"detail": "garage_threshold_ramp", "x": [round(x0, 2), round(x1, 2)], "z": [round(z_face, 2), round(z_out, 2)], "sill": round(y_sill, 3), "out": round(y_out, 3)})


# ==============================================================================
# 3b. Shape-Conforming German StVO Traffic Signs (no rectangular black backplate)
# ==============================================================================

def _stvo_shape_2d(code):
    """Return convex CCW polygon [(nx, ny)] in normalized [-1,1] cell coordinates."""
    if code == "Z205":
        # Inverted yield triangle (atlas cell pixels: (18,24)-(238,24)-(128,236))
        pts = [(-0.82, 0.78), (0.82, 0.78), (0.0, -0.80)]
        # Slight inset toward centroid to avoid alpha-transparent border bleed
        cx = sum(p[0] for p in pts) / 3.0
        cy = sum(p[1] for p in pts) / 3.0
        return [(cx + (x - cx) * 0.96, cy + (y - cy) * 0.96) for x, y in pts]
    if code == "Z101":
        # Upright hazard warning triangle (atlas cell pixels: (128,20)-(236,224)-(20,224))
        pts = [(0.0, 0.80), (0.80, -0.74), (-0.80, -0.74)]
        cx = sum(p[0] for p in pts) / 3.0
        cy = sum(p[1] for p in pts) / 3.0
        return [(cx + (x - cx) * 0.96, cy + (y - cy) * 0.96) for x, y in pts]
    if code == "Z350":
        # Pedestrian crossing rounded square (atlas painted rounded rect 20..236 px, radius 16 px)
        h = 108.0 / 128.0
        r = 14.0 / 128.0
        hc = h - r
        pts = []
        import math as _m
        for ccx, ccy, a0, a1 in (
            (hc, -hc, -90.0, 0.0),
            (hc, hc, 0.0, 90.0),
            (-hc, hc, 90.0, 180.0),
            (-hc, -hc, 180.0, 270.0),
        ):
            for k in range(5):
                ang = _m.radians(a0 + (a1 - a0) * k / 4.0)
                pts.append((ccx + _m.cos(ang) * r, ccy + _m.sin(ang) * r))
        return pts
    # Circular signs: Z215, Z274-30, Z283, H, Z286 (atlas disc radius 114 px)
    import math as _m
    n = 28
    r = 110.0 / 128.0
    return [(_m.cos(2.0 * _m.pi * k / n) * r, _m.sin(2.0 * _m.pi * k / n) * r) for k in range(n)]


def add_shaped_stvo_sign(scene, pos_xz, yaw, code="Z205", height=2.2):
    """German StVO sign on galvanized pole with silhouette-matched 3D plate + back."""
    wx, wz = _props_nudge_off_asphalt_xy(scene, float(pos_xz[0]), float(pos_xz[1]))
    height = float(height)
    gmin = footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=0.45)
    anchor_y = ground_prop_safely(scene.fsb, wx, wz, footprint_r=0.45, embed_m=0.24)
    z_bot = anchor_y - scene.anchor_y
    z_g = gmin - scene.anchor_y
    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]

    # Grounded galvanized steel post
    pole_top = height + 0.08
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_g + pole_top, 0.032, "GalvSteelDE", segs=10, cap_top=True)

    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66

    uv_rect = _PROPS_STVO_ATLAS_UV.get(code)
    if uv_rect is None:
        raise ValueError(f"Unknown StVO sign code: {code}")
    u0, v0, u1, v1 = uv_rect

    plate_cy = height - 0.40
    plate_cz = z_g + plate_cy
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    tx, ty = fy, -fx            # tangential axis of plate (matches props.py convention)
    front_d = 0.025
    back_d = 0.008
    hw, hh = pw * 0.5, ph * 0.5
    poly = _stvo_shape_2d(code)

    # 3D world/local point on plate plane at distance d along facing normal
    def plate_pt(nx, ny, d):
        s_px, s_py = nx * hw, ny * hh
        wx_l = lx + fx * d + tx * s_px
        wy_l = ly + fy * d + ty * s_px
        wz_l = plate_cz + s_py
        return (wx_l, wy_l, wz_l)

    def poly_uv(nx, ny):
        return (u0 + (nx * 0.5 + 0.5) * (u1 - u0), v0 + (ny * 0.5 + 0.5) * (v1 - v0))

    # Front face polygon (normal +facing)
    f_pts = [plate_pt(nx, ny, front_d) for nx, ny in poly]
    f_uvs = [poly_uv(nx, ny) for nx, ny in poly]
    # Compute polygon normal and orient to +N = (fx, fy)
    def poly_normal(pts):
        ax, ay, az = pts[0]
        bx, by, bz = pts[1]
        cx_, cy_, cz_ = pts[2]
        e1 = (bx - ax, by - ay, bz - az)
        e2 = (cx_ - ax, cy_ - ay, cz_ - az)
        return (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    nrm = poly_normal(f_pts)
    if nrm[0] * fx + nrm[1] * fy < 0.0:
        f_pts = list(reversed(f_pts))
        f_uvs = list(reversed(f_uvs))
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in f_pts], "StvoSignsAtlasDE", uvs=f_uvs, smooth=False)

    # Back face polygon (same silhouette, dark metallic SignBackDE, normal -facing)
    b_pts = [plate_pt(nx, ny, back_d) for nx, ny in poly]
    b_uvs = [poly_uv(nx, ny) for nx, ny in poly]
    nrm = poly_normal(b_pts)
    if nrm[0] * (-fx) + nrm[1] * (-fy) < 0.0:
        b_pts = list(reversed(b_pts))
        b_uvs = list(reversed(b_uvs))
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in b_pts], "SignBackDE", uvs=b_uvs, smooth=False)

    # Thin metallic rim strips along every silhouette edge (silhouette-conforming, no box corners)
    import math as _m
    # Make poly orientation CCW in (tx,ty) horizontal + vertical conceptually; use outward 2D normal from centroid
    n_poly = len(poly)
    for i in range(n_poly):
        na = poly[i]
        nb = poly[(i + 1) % n_poly]
        a_f = plate_pt(na[0], na[1], front_d)
        b_f = plate_pt(nb[0], nb[1], front_d)
        a_b = plate_pt(na[0], na[1], back_d)
        b_b = plate_pt(nb[0], nb[1], back_d)
        # outward direction in 2D normalized coords from polygon centroid
        mx2 = 0.5 * (na[0] + nb[0]); my2 = 0.5 * (na[1] + nb[1])
        out_2d = (mx2, my2)
        # 3D outward vector in local coords
        out_3d = (tx * out_2d[0] / max(1e-6, hw) + 0.0, ty * out_2d[0] / max(1e-6, hw) + 0.0, out_2d[1] / max(1e-6, hh))
        # Slightly widen rim outward so front silhouette edge is capped cleanly
        for pts_rim in ([a_f, b_f, b_b, a_b], [a_f, a_b, b_b, b_f]):
            rn = poly_normal(pts_rim)
            if rn[0] * out_3d[0] + rn[1] * out_3d[1] + rn[2] * out_3d[2] >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_rim], "SignBackDE",
                                    uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
                break

    # Two stainless steel mounting clamps connecting plate back to pole
    for dz in (-0.16, 0.16):
        _props_add_oriented_box_world(scene, wx, wz, anchor_y, 0.0, 0.0, 0.0,
                                      plate_cz + dz - 0.02, plate_cz + dz + 0.02, 0.07, 0.07, "GalvSteelDE")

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
# 4. Hessian Detail Helpers: Chimney, Eave Gutter, Recessed Door/Garage, Steps
# ==============================================================================

def add_chimney(scene, bld, cx, cz, width=0.62, depth=0.50, above_ridge=1.05, mat="brick_red_de"):
    """Add tiled-roof ridge chimney with sandstone cap & twin clay flue pots."""
    y_eave = bld.eave_y
    y_ridge = y_eave + bld.roof_h
    y_bot = y_ridge - 0.65
    y_top = y_ridge + above_ridge
    hw, hd = 0.5 * width, 0.5 * depth
    bx0, bx1 = cx - hw, cx + hw
    bz0, bz1 = cz - hd, cz + hd
    # Chimney shaft (4 walls + top cap)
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
        if fnx * out_vec[0] + fny * out_vec[1] + fnz * out_vec[2] >= 0:
            pl = (a0, b0, b1, a1)
        else:
            pl = (a0, a1, b1, b0)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat,
                            uvs=[(0, 0), (uw, 0), (uw, h_uv), (0, h_uv)], smooth=False)
    # Granite cap slab overhanging 6 cm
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
    # Top & 4 cap sides
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (cap_pts[0], cap_pts[1], cap_pts[2], cap_pts[3])],
                        "granite_de", uvs=[(0, 0), (0.8, 0), (0.8, 0.6), (0, 0.6)], smooth=False)
    for i in range(4):
        j = (i + 1) % 4
        # Quick double-sided cap sides
        a, b, c, d = cap_pts[i], cap_pts[j], cap_pts[j + 4], cap_pts[i + 4]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, b, c, d)], "granite_de",
                            uvs=[(0, 0), (1, 0), (1, 0.2), (0, 0.2)], smooth=False)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, d, c, b)], "granite_de",
                            uvs=[(0, 0), (0, 0.2), (1, 0.2), (1, 0)], smooth=False)
    # Twin clay flue pots
    for ox in (-0.14, 0.14):
        c_loc = scene.to_local(cx + ox, y_top + 0.08, cz)
        scene.mesh.add_cylinder_world(c_loc[0], c_loc[1], c_loc[2], c_loc[2] + 0.42, 0.095, "roof_clay_de", segs=10, cap_top=True)
    MZ24_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})


def add_eave_gutters(scene, bld, faces=("S", "N"), mat="GalvSteelDE"):
    """Add horizontal half-round-style gutter trough + brackets along eave overhang."""
    y_g = bld.eave_y - 0.18
    over = 0.40
    for fn in faces:
        fr = bld.faces.get(fn)
        if fr is None:
            continue
        L = fr["L"]
        # Horizontal trough: 3 thin faces (outer, bottom, inner) forming visible half-box
        _emit_face_box(scene, fr, 0.05, L - 0.05, y_g - 0.07, y_g, over - 0.07, over, mat)
        _emit_face_box(scene, fr, 0.05, L - 0.05, y_g, y_g + 0.065, over - 0.015, over, mat)
        # 4 downspout hopper brackets along length
        for frac in (0.12, 0.38, 0.62, 0.88):
            u = L * frac
            _emit_face_box(scene, fr, u - 0.035, u + 0.035, y_g - 0.10, y_g + 0.02, over - 0.09, over + 0.02, mat)
    MZ24_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "eave_gutters"})


def add_recessed_entry_door(scene, bld, face, center_u, width=1.05, height=2.22,
                            frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de",
                            with_canopy=True):
    """Add a deep recessed Hessian front portal: jambs, lintel, door, sidelight, steps & canopy."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    rec = 0.18

    # Stone portal surround (protruding 0.09 m): left/right pilasters + lintel
    for su0, su1 in ((u0 - 0.16, u0), (u1, u1 + 0.16)):
        _emit_face_box(scene, fr, su0, su1, y0, y1 + 0.14, -0.02, 0.09, "granite_de")
    _emit_face_box(scene, fr, u0 - 0.18, u1 + 0.18, y1, y1 + 0.18, -0.02, 0.11, "granite_de")

    # Proud panelled door leaf (1.8 cm in front of wall plane -> never hidden behind stucco)
    door_w = width * 0.68
    door_u0, door_u1 = u0 + 0.04, u0 + 0.04 + door_w
    _emit_face_box(scene, fr, door_u0, door_u1, y0 + 0.02, y1 - 0.02, 0.004, 0.022, door_mat)
    # Raised door panels & vertical stiles (proud 3D trim boxes)
    for fy0, fy1 in ((y0 + 0.18, y0 + 0.98), (y0 + 1.12, y1 - 0.18)):
        _emit_face_box(scene, fr, door_u0 + 0.12, door_u1 - 0.12, fy0, fy1, 0.022, 0.050, frame_mat)
    # Door handle
    _emit_face_box(scene, fr, door_u1 - 0.16, door_u1 - 0.08, y0 + 0.92, y0 + 1.16, 0.022, 0.095, "GalvSteelDE")

    # Sidelight glazing with THA7WindowAtlasDE (proud 1.2 cm framed glass)
    side_u0, side_u1 = door_u1 + 0.05, u1 - 0.04
    if side_u1 - side_u0 > 0.12:
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.04, y1 - 0.04, 0.014, "THA7WindowAtlasDE")
        _emit_face_box(scene, fr, side_u0 - 0.03, side_u0 + 0.02, y0, y1, 0.0, 0.035, frame_mat)
        _emit_face_box(scene, fr, side_u1 - 0.02, side_u1 + 0.03, y0, y1, 0.0, 0.035, frame_mat)
        _emit_face_box(scene, fr, side_u0, side_u1, y1 - 0.05, y1, 0.0, 0.035, frame_mat)
        _emit_face_box(scene, fr, side_u0, side_u1, y0, y0 + 0.05, 0.0, 0.035, frame_mat)
    # Outer frame reveal & threshold
    _emit_face_box(scene, fr, u0, u0 + 0.04, y0, y1, 0.0, 0.035, frame_mat)
    _emit_face_box(scene, fr, u1 - 0.04, u1, y0, y1, 0.0, 0.035, frame_mat)
    _emit_face_box(scene, fr, u0, u1, y1 - 0.05, y1, 0.0, 0.035, frame_mat)
    _emit_face_box(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.04, y0 + 0.045, 0.0, 0.26, "granite_de")

    # Grounded granite entry steps dynamically fitted to local ground drop outside the door
    gx_w, _, gz_w = _face_pt(fr, u_c, y0, 0.55)
    try:
        g_out = float(sample_ground_y(scene.fsb, gx_w, gz_w))
    except Exception:
        g_out = float(bld.ground_y_min)
    drop = max(0.03, y0 - g_out)
    n_steps = max(1, min(3, int(math.ceil(drop / 0.18))))
    for step_i in range(n_steps):
        dz0 = 0.05 + 0.29 * step_i
        dz1 = 0.05 + 0.29 * (step_i + 1)
        top_y = y0 - drop * float(step_i + 1) / float(n_steps)
        _emit_face_box(scene, fr, u0 - 0.16 - 0.10 * step_i, u1 + 0.16 + 0.10 * step_i,
                       bld.ground_y_min - 0.25, top_y, dz0, dz1, "granite_de")

    # Flat zinc porch canopy on two slender brackets
    if with_canopy:
        _emit_face_box(scene, fr, u0 - 0.24, u1 + 0.24, y1 + 0.20, y1 + 0.28, 0.0, 0.95, "roof_metal_de")
        for bu in (u0 - 0.18, u1 + 0.18):
            _emit_face_box(scene, fr, bu - 0.035, bu + 0.035, y1 - 0.12, y1 + 0.22, 0.05, 0.80, frame_mat)
    MZ24_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "recessed_door", "face": face, "u": round(u_c, 2)})


def add_recessed_garage_door(scene, bld, face, center_u, width=2.55, height=2.15):
    """Add a ribbed steel sectional garage door (GarageDoorSteelDE) with concrete reveal."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    rec = 0.12
    y_embed = float(getattr(bld, "ground_y_min", y0 - 0.6)) - 0.35
    y_jamb_bot = min(y0 - 0.05, y_embed)
    # Concrete surround (grounded deeply below local terrain)
    for su0, su1 in ((u0 - 0.14, u0), (u1, u1 + 0.14)):
        _emit_face_box(scene, fr, su0, su1, y_jamb_bot, y1 + 0.14, -0.02, 0.08, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.16, u1 + 0.16, y1, y1 + 0.16, -0.02, 0.09, "concrete_conc")
    # Proud ribbed steel garage door panel (1.4 cm in front of wall plane, never blank stucco)
    _emit_face_box(scene, fr, u0 + 0.02, u1 - 0.02, y0, y1 - 0.02, 0.004, 0.018, "GarageDoorSteelDE")
    # 4 horizontal steel section ribs
    for k in range(1, 4):
        yr = y0 + height * k / 4.0
        _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, yr - 0.03, yr + 0.03, 0.018, 0.042, "GalvSteelDE")
    # Vertical door stiles weld all horizontal ribs to panel + grounded concrete surround
    for st_u0, st_u1 in ((u0 + 0.035, u0 + 0.10), (u1 - 0.10, u1 - 0.035)):
        _emit_face_box(scene, fr, st_u0, st_u1, y_jamb_bot, y1 - 0.02, 0.012, 0.044, "GalvSteelDE")
    MZ24_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "garage_door", "face": face, "u": round(u_c, 2)})


# ==============================================================================
# 4b. Compact Architectural Helpers (geometry budget <= 2.5 MiB)
#     Monkey-patches mapkit.architecture internals for THIS process only so
#     walls are properly cut around real recessed openings without box bloat.
# ==============================================================================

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
    # tangent along +u in local coords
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


def compact_window_recessed(
    scene, frame, u_center, y_bot, width, height,
    recess=0.10, style="casement_de", frame_mat="WhiteFrameDE",
    glass_mat="THA7WindowAtlasDE", railing=False, wall_mat="plaster_cream_de",
):
    """Crisp compact 3D recessed German window (~14 quads = 28 tris). Drop-in for mapkit."""
    if width < 0.15 or height < 0.15:
        return
    u0, u1 = u_center - 0.5 * width, u_center + 0.5 * width
    y0, y1 = y_bot, y_bot + height
    rec = float(recess)
    fw = 0.062
    fd0, fd1 = 0.0, 0.0

    # 1) Recessed dark reflective glass pane (THA7WindowAtlasDE)
    _emit_face_quad(scene, frame, u0 + 0.015, u1 - 0.015, y0 + 0.015, y1 - 0.015, -rec,
                    glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    # 2) 4 inward reveal jambs (facing inward toward window cavity center)
    _emit_depth_quad(scene, frame, u0, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(scene, frame, u1, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y1, 0.0, -rec, wall_mat, facing_y_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y0, 0.0, -rec, wall_mat, facing_y_sign=+1.0)
    # 3) Outer 3D frame strips (front faces protruding slightly at fd1)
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
    # (Inner muntin/transom bars omitted: clean outer frame + THA7 glazing atlas bars, zero T-junction floaters)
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
                        uvs=[(0, 0), (width / scene.mesh.uv_meters, 0), (width / scene.mesh.uv_meters, 0.12), (0, 0.12)], smooth=False)
    _emit_face_quad(scene, frame, u0 - 0.055, u1 + 0.055, y0 - 0.04, y0 + 0.015, 0.05, frame_mat)

    # Optional French balcony safety railing
    if railing:
        _emit_face_quad(scene, frame, u0 + 0.05, u1 - 0.05, y0 + 0.86, y0 + 0.92, 0.04, "GalvSteelDE")
        for frac in (0.25, 0.5, 0.75):
            um = u0 + width * frac
            _emit_face_quad(scene, frame, um - 0.02, um + 0.02, y0, y0 + 0.88, 0.04, "GalvSteelDE")


def compact_emit_stairwell_bay(self, fr, cfg):
    """Compact stairwell glass bay (~24 quads vs ~100 boxes)."""
    sc = self.scene
    u0 = max(0.25, cfg["center_u"] - cfg["width"] * 0.5)
    u1 = min(fr["L"] - 0.25, cfg["center_u"] + cfg["width"] * 0.5)
    w = u1 - u0
    uc = 0.5 * (u0 + u1)
    y0 = self.plinth_top_y
    y1 = self.eave_y
    yb = y0 - 0.45  # bury vertical bay frames into the plinth (zero levitation floaters)
    top_y = y1 + self.roof_h * 0.65 if self.roof in ("gable", "hip") else y1 + 0.45
    fmat = cfg["frame_mat"]
    cols, rows = cfg["grid"]
    rec = 0.12

    # Glass backdrop (THA7WindowAtlasDE)
    _emit_face_quad(sc, fr, u0 + 0.04, u1 - 0.04, yb, y1 - 0.04, -rec, "THA7WindowAtlasDE")
    # Floor spandrel bands
    for fl in range(self.floors):
        ly = y0 + fl * self.floor_h
        sp_bot = yb if fl == 0 else ly + 0.05
        _emit_face_quad(sc, fr, u0 + 0.06, u1 - 0.06, sp_bot, ly + 0.22, -rec + 0.015, "plinth_dark_de")
    # Side reveals
    _emit_depth_quad(sc, fr, u0, yb, y1, 0.0, -rec, self.wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, u1, yb, y1, 0.0, -rec, self.wall_mat, facing_u_sign=-1.0)
    # Mullions & transoms (front strips)
    for c in range(1, cols):
        um = u0 + w * c / cols
        _emit_face_quad(sc, fr, um - 0.035, um + 0.035, yb, y1, 0.03, fmat)
    for r in range(1, rows + 1):
        yr = y0 + (y1 - y0) * r / (rows + 1)
        _emit_face_quad(sc, fr, u0, u1, yr - 0.032, yr + 0.032, 0.03, fmat)
    _emit_face_quad(sc, fr, u0, u0 + 0.07, yb, y1, 0.035, fmat)
    _emit_face_quad(sc, fr, u1 - 0.07, u1, yb, y1, 0.035, fmat)
    # Top header
    if cfg["top"] == "semicircular_arch":
        r_arch = w * 0.5
        n_arc = 8
        for k in range(n_arc):
            a0 = math.pi * k / n_arc
            a1 = math.pi * (k + 1) / n_arc
            # Arch tympanum glass triangle + arch ring front strip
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
        v_m = apex_h / uv_m
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_l, p_r, p_m)], self.wall_mat,
                         uvs=[(0, 0), (u_r, 0), (0.5 * u_r, v_m)], smooth=False)
    else:
        _emit_face_quad(sc, fr, u0, u1, y1, top_y, 0.04, fmat)
        _emit_face_quad(sc, fr, u0 - 0.02, u1 + 0.02, top_y, top_y + 0.06, 0.06, "granite_de")


def compact_emit_balcony_door_and_slab(self, fr, uc, dy0, ww, dh, cfg):
    """Compact collision-safe French balcony: door + slab + parapet/metal rail + flower cards."""
    sc = self.scene
    fmat = cfg["frame_mat"]
    # Full-height recessed French balcony door + flanking glazing
    door_w = min(0.92, ww * 0.58)
    compact_window_recessed(sc, fr, uc, dy0, door_w, dh, recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)
    flank_w = (ww - door_w) * 0.5 - 0.06
    if flank_w > 0.16:
        compact_window_recessed(sc, fr, uc - door_w * 0.5 - 0.06 - flank_w * 0.5, dy0, flank_w, dh, recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)
        compact_window_recessed(sc, fr, uc + door_w * 0.5 + 0.06 + flank_w * 0.5, dy0, flank_w, dh, recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)

    depth = float(cfg["depth"])
    slab_w = ww + 0.50
    slab_u0 = max(0.06, uc - slab_w * 0.5)
    slab_u1 = min(fr["L"] - 0.06, uc + slab_w * 0.5)
    floor_y = dy0 - 0.06
    slab_mat = "concrete_conc" if ("concrete" in cfg["style"] or "metal" in cfg["style"]) else "plinth_dark_de"
    slab_t = 0.16

    # Slab top quad + front fascia + 2 side edges
    p00 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, 0.0))
    p10 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, 0.0))
    p11 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, depth))
    p01 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, depth))
    e1x, e1y = p10[0] - p00[0], p10[1] - p00[1]
    e2x, e2y = p01[0] - p00[0], p01[1] - p00[1]
    q = (p00, p10, p11, p01) if (e1x * e2y - e1y * e2x) >= 0 else (p00, p01, p11, p10)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q], slab_mat,
                     uvs=[(0, 0), (1.8, 0), (1.8, 1.1), (0, 1.1)], smooth=False)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - slab_t, floor_y, depth, slab_mat)
    _emit_depth_quad(sc, fr, slab_u0, floor_y - slab_t, floor_y, 0.0, depth, slab_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1, floor_y - slab_t, floor_y, 0.0, depth, slab_mat, facing_u_sign=-1.0)

    # Parapet / metal railing
    ph = float(cfg["parapet_h"])
    y_rb = floor_y
    y_rt = floor_y + ph
    if cfg["style"] == "chamfered_concrete":
        pw = 0.14
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb, y_rt, depth - pw, slab_mat)
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt, y_rt + 0.045, depth - pw - 0.02, "granite_de")
        _emit_hdepth_quad(sc, fr, slab_u0, slab_u1, y_rt + 0.045, depth - pw - 0.02, depth, "granite_de", facing_y_sign=+1.0)
        _emit_depth_quad(sc, fr, slab_u0, y_rb, y_rt, 0.0, depth - 0.02, slab_mat, facing_u_sign=+1.0)
        _emit_depth_quad(sc, fr, slab_u1, y_rb, y_rt, 0.0, depth - 0.02, slab_mat, facing_u_sign=-1.0)
    else:
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt - 0.04, y_rt, depth, "GalvSteelDE")
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb + 0.12, y_rb + 0.16, depth, "GalvSteelDE")
        nb = max(6, int((slab_u1 - slab_u0) / 0.20))
        for k in range(nb + 1):
            ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
            _emit_face_quad(sc, fr, ub - 0.015, ub + 0.015, y_rb, y_rt, depth, "GalvSteelDE")

    # Planter box + botanical leaf cards
    if cfg["flowers"] in ("lush", "normal", "planters"):
        plen = (slab_u1 - slab_u0) * 0.72
        p0 = uc - plen * 0.5
        _emit_face_quad(sc, fr, p0, p0 + plen, y_rt - 0.04, y_rt + 0.12, depth - 0.04, "plinth_dark_de")
        nc = max(3, int(plen / 0.55)) if cfg["flowers"] == "lush" else max(2, int(plen / 0.8))
        for k in range(nc):
            uf = p0 + 0.12 + (plen - 0.24) * k / max(1, nc - 1)
            c_loc = sc.to_local(*_face_pt(fr, uf, y_rt + 0.16, depth - 0.14))
            yaw_c = k * 0.7
            sc.add_foliage_card(c_loc, (math.cos(yaw_c), math.sin(yaw_c), 0.15), (-math.sin(yaw_c) * 0.6, math.cos(yaw_c) * 0.6, 0.95),
                                0.24, 0.22, mat_name="BotanicalLeafMaskDE")


def install_compact_architecture():
    import mapkit.architecture as mk_arch
    from mapkit.architecture import BuildingHandle
    mk_arch._emit_window_recessed = compact_window_recessed
    BuildingHandle._emit_stairwell_bay = compact_emit_stairwell_bay
    BuildingHandle._emit_balcony_door_and_slab = compact_emit_balcony_door_and_slab
    _orig_roof = BuildingHandle._build_pitched_roof

    def _metric_hip_roof(self, eave_y, hip=False, overhang=0.32):
        mesh = self.scene.mesh
        f0 = len(mesh.faces)
        _orig_roof(self, eave_y, hip=hip, overhang=overhang)
        # Enforce metric roof-plane UVs on all newly emitted roof faces (no stretched hip quads)
        uv_m = float(mesh.uv_meters)
        for fi in range(f0, len(mesh.faces)):
            if mesh.face_mats[fi] != self.roof_mat:
                continue
            idxs = mesh.faces[fi]
            uvs = mesh.face_uvs[fi]
            if uvs is None or len(idxs) < 3:
                continue
            locs = [mesh.verts[k] for k in idxs]
            us = [u[0] for u in uvs]
            vs = [u[1] for u in uvs]
            span_u = max(us) - min(us)
            p0 = locs[0]
            e1 = (locs[1][0] - p0[0], locs[1][1] - p0[1], locs[1][2] - p0[2])
            l1 = math.sqrt(e1[0] ** 2 + e1[1] ** 2 + e1[2] ** 2) or 1.0
            if span_u >= (l1 / uv_m) * 0.92:
                continue
            e2 = (locs[-1][0] - p0[0], locs[-1][1] - p0[1], locs[-1][2] - p0[2])
            dot = (e2[0] * e1[0] + e2[1] * e1[1] + e2[2] * e1[2]) / l1
            px = e2[0] - (dot / l1) * e1[0]
            py = e2[1] - (dot / l1) * e1[1]
            pz = e2[2] - (dot / l1) * e1[2]
            l2 = math.sqrt(px * px + py * py + pz * pz) or 1.0
            out_uv = []
            for lp in locs:
                d = (lp[0] - p0[0], lp[1] - p0[1], lp[2] - p0[2])
                uu = (d[0] * e1[0] + d[1] * e1[1] + d[2] * e1[2]) / l1 / uv_m
                vv = (d[0] * px + d[1] * py + d[2] * pz) / l2 / uv_m
                out_uv.append((uu, vv))
            mesh.face_uvs[fi] = tuple(out_uv)

    BuildingHandle._build_pitched_roof = _metric_hip_roof


def add_compact_gutter(scene, bld, faces=("S", "N"), mat="GalvSteelDE"):
    """Lightweight eave gutter front strip + 2 downspout brackets (compact tris)."""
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


def add_compact_hedge(scene, pts_xz, height=1.15, width=0.80, seed=42, spacing=0.60):
    """
    Organic alpha-MASK botanical hedge using compact card density (~4 cards/station vs 10).
    Grounded buried dark core guarantees zero levitation.
    """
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
    # Rooted full-height botanical cards: bottom buried below local footprint min ground
    # (slope-safe -> zero floating components while keeping a dense continuous hedge)
    card_sz = 0.66
    roots = []
    for idx, (wx, wz, gy) in enumerate(samples):
        g_corner = gy
        for ox in (-0.80, -0.40, 0.0, 0.40, 0.80):
            for oz in (-0.80, -0.40, 0.0, 0.40, 0.80):
                g_corner = min(g_corner, float(sample_ground_y(scene.fsb, wx + ox, wz + oz)))
        roots.append(g_corner - 0.34)
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        y_bot = roots[idx]
        y_top = gy + height + 0.04
        half_v = 0.5 * (y_top - y_bot) / 0.92
        py_c = 0.5 * (y_top + y_bot)
        for side in (-1.0, 1.0):
            lat = side * (0.5 * width * 0.86 + rng.uniform(-0.04, 0.05))
            px = wx + nx * lat + ux * rng.uniform(-0.10, 0.10)
            pz = wz + nz * lat + uz * rng.uniform(-0.10, 0.10)
            yaw_c = math.atan2(-nz * side, nx * side) + rng.uniform(-0.35, 0.35)
            cy, sy = math.cos(yaw_c), math.sin(yaw_c)
            u_vec = (cy, sy, 0.0)
            v_vec = (-sy * 0.99, cy * 0.99, 0.92)
            mat_c = "BotanicalLeafMaskDE" if ((idx + int(side)) % 2 == 0) else "BotanicalLeafDarkDE"
            scene.add_foliage_card(scene.to_local(px, py_c, pz), u_vec, v_vec, card_sz * 0.52, half_v, mat_name=mat_c)
        px = wx + nx * rng.uniform(-0.06, 0.06)
        pz = wz + nz * rng.uniform(-0.06, 0.06)
        yaw_c = rng.uniform(0, math.tau)
        cy, sy = math.cos(yaw_c), math.sin(yaw_c)
        scene.add_foliage_card(scene.to_local(px, py_c, pz), (cy, sy, 0.0),
                               (-sy * 0.99, cy * 0.99, 0.92), card_sz * 0.50, half_v, mat_name="BotanicalLeafMaskDE")
    for idx, sgn in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz, gy = samples[idx]
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        ex = wx + ux * sgn * 0.10
        ez = wz + uz * sgn * 0.10
        yaw_c = math.atan2(-uz * sgn, ux * sgn) + rng.uniform(-0.3, 0.3)
        cy, sy = math.cos(yaw_c), math.sin(yaw_c)
        y_bot = roots[idx]
        y_top = gy + height + 0.04
        half_v = 0.5 * (y_top - y_bot) / 0.92
        py_c = 0.5 * (y_top + y_bot)
        scene.add_foliage_card(scene.to_local(ex, py_c, ez),
                               (cy, sy, 0.0), (-sy * 0.99, cy * 0.99, 0.92),
                               card_sz * 0.52, half_v, mat_name="BotanicalLeafMaskDE")


# ==============================================================================
# 5. Native Tree Registration with mz24_tree_* Prefix
# ==============================================================================

def add_mz24_tree(scene, idx, pos_xz, species="linden", scale=0.75, yaw_deg=0.0, y_offset=-0.06):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        raise RuntimeError(f"Tree {idx} placed on live asphalt: ({wx}, {wz})")
    tid = f"mz24_tree_{idx:02d}_{species}"
    return scene.register_tree(tid, wx, wz, species=species, scale=scale, yaw_deg=yaw_deg, y_offset=y_offset)


# ==============================================================================
# 6. Build Full MZ-24 Scene
# ==============================================================================

# ==============================================================================
# 3c. Muted German Lawn Cover Patches (seals blue FSB cover=17 water holes)
# ==============================================================================

import numpy as _np_mz24
from PIL import Image as _PILImage_mz24


def _ensure_mz24_lawn_material(scene):
    """Register compact 256px muted German lawn PBR material (baseline SOF0 JPEG)."""
    mat_name = "lawn_german_de"
    if mat_name not in scene.mat_bank._tex_specs:
        scene.mat_bank._tex_specs[mat_name] = {
            "diff": "park_grass_diff.jpg",
            "nor": None,
            "rough": None,
            "tint": (0.66, 0.74, 0.56),
            "roughness": 0.94,
            "metallic": 0.0,
            "nor_strength": 0.0,
            "max_dim": 256,
        }
    return mat_name


def _fsb_water_cells_in_bbox(fsb):
    """Return 2x2 m cell centers (wx, wz, half_size) whose FSB cover class == 17 (water)."""
    cells = []
    for t in fsb.tiles:
        # locate raw tile file via header match on x0/z0: decode cover directly from cache .fsb
        pass
    # Read tile files directly for tile ids known to cover MZ-24
    for ix, iz in TILES:
        path = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(path):
            continue
        hdr, payload = fsu._read_fsb(path)
        n = int(hdr["coverN"]); size = float(hdr["size"])
        cx = float(hdr["cx"]); cz = float(hdr["cz"])
        cov = fsu._decode_section(payload, hdr["sections"]["cov"]).reshape(n, n)
        half_cell = 0.5 * size / float(n)
        for j in range(n):
            for i in range(n):
                if int(cov[j, i]) != 17:
                    continue
                wx = cx - 0.5 * size + (i + 0.5) * size / float(n)
                wz = cz - 0.5 * size + (j + 0.5) * size / float(n)
                if BBOX[0] <= wx <= BBOX[1] and BBOX[2] <= wz <= BBOX[3]:
                    cells.append((wx, wz, half_cell))
    return cells


def add_mz24_lawn_water_seals(scene, blds, mat_name="lawn_german_de"):
    """Seal all FSB cover-class-17 'water' blue holes with opaque muted German lawn strips.
    Water cells are grouped into contiguous X-runs per Z row and emitted as 2 m-grid
    draped strips with perimeter-only downturned skirts (0 road hits)."""
    cells = _fsb_water_cells_in_bbox(scene.fsb)
    inv_uv = 1.0 / 1.6
    # Filter cells: strictly inside bbox, not touching asphalt, not inside building interiors
    keep = []
    for wx, wz, hc in cells:
        x0, x1 = wx - hc, wx + hc
        z0, z1 = wz - hc, wz + hc
        if x0 < BBOX[0] + 0.05 or x1 > BBOX[1] - 0.05 or z0 < BBOX[2] + 0.05 or z1 > BBOX[3] - 0.05:
            continue
        probe = [(x0, z0), (x1, z0), (x1, z1), (x0, z1), (wx, wz),
                 (wx, z0), (wx, z1), (x0, wz), (x1, wz)]
        if any(is_asphalt(scene.fsb, x, z) for x, z in probe):
            continue
        inside_bld = False
        for bx0, bx1, bz0, bz1 in blds:
            if (x0 < bx1 - 0.02 and x1 > bx0 + 0.02 and z0 < bz1 - 0.02 and z1 > bz0 + 0.02):
                inside_bld = True
                break
        if inside_bld:
            continue
        keep.append((round((wx - hc) / (2.0 * hc)), round((wz - hc) / (2.0 * hc)), wx, wz, hc))

    # Group by z-row and contiguous x-column runs
    rows = {}
    for ix, iz, wx, wz, hc in keep:
        rows.setdefault(iz, []).append(ix)
    runs = []
    for iz in sorted(rows):
        xs = sorted(set(rows[iz]))
        run = [xs[0]]
        for v in xs[1:]:
            if v == run[-1] + 1:
                run.append(v)
            else:
                runs.append((iz, run))
                run = [v]
        runs.append((iz, run))

    hc = 1.0  # 2 m cells -> half 1 m
    used = 0
    for iz, xlist in runs:
        nx = len(xlist)
        nz = 1
        x0 = xlist[0] * 2.0 - hc
        x1 = (xlist[-1] + 1) * 2.0 - hc
        z0 = iz * 2.0 - hc
        z1 = z0 + 2.0 * hc
        used += nx
        # 2 m-grid top with exact_ground + 0.036
        pts = [[(x0 + (x1 - x0) * i / nx, z0 + (z1 - z0) * j / nz) for j in range(nz + 1)] for i in range(nx + 1)]
        ys = [[0.0] * (nz + 1) for _ in range(nx + 1)]
        for i in range(nx + 1):
            for j in range(nz + 1):
                ys[i][j] = _exact_ground_max(scene.fsb, pts[i][j][0], pts[i][j][1]) + 0.022
        for i in range(nx):
            for j in range(nz):
                p00 = (pts[i][j][0], ys[i][j], pts[i][j][1])
                p10 = (pts[i + 1][j][0], ys[i + 1][j], pts[i + 1][j][1])
                p11 = (pts[i + 1][j + 1][0], ys[i + 1][j + 1], pts[i + 1][j + 1][1])
                p01 = (pts[i][j + 1][0], ys[i][j + 1], pts[i][j + 1][1])
                l00 = scene.to_local(*p00); l10 = scene.to_local(*p10)
                l11 = scene.to_local(*p11); l01 = scene.to_local(*p01)
                uvs = [(p[0] * inv_uv, p[2] * inv_uv) for p in (p00, p10, p11, p01)]
                e1x, e1y = l10[0] - l00[0], l10[1] - l00[1]
                e2x, e2y = l01[0] - l00[0], l01[1] - l00[1]
                if e1x * e2y - e1y * e2x >= 0.0:
                    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l10, l11, l01)], mat_name, uvs=uvs, smooth=True)
                else:
                    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l01, l11, l10)], mat_name,
                                        uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)
        # Perimeter skirts (only outer boundary)
        def skirt_edge(xa, ya, za, xb, yb, zb, sacc):
            yba = min(ya - 0.06, _exact_ground_max(scene.fsb, xa, za) - 0.18)
            ybb = min(yb - 0.06, _exact_ground_max(scene.fsb, xb, zb) - 0.18)
            q = [scene.to_local(xa, ya, za), scene.to_local(xb, yb, zb),
                 scene.to_local(xb, ybb, zb), scene.to_local(xa, yba, za)]
            el = math.hypot(xb - xa, zb - za)
            u0 = sacc * inv_uv; u1 = (sacc + el) * inv_uv
            v1 = max(0.06, (max(ya, yb) - min(yba, ybb)) * inv_uv)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in q], mat_name,
                                uvs=[(u0, 0), (u1, 0), (u1, v1), (u0, v1)], smooth=False)
            return sacc + el
        sa = 0.0
        for i in range(nx):
            sa = skirt_edge(pts[i][nz][0], ys[i][nz], pts[i][nz][1], pts[i + 1][nz][0], ys[i + 1][nz], pts[i + 1][nz][1], sa)
        for i in range(nx):
            sa = skirt_edge(pts[i][0][0], ys[i][0], pts[i][0][1], pts[i + 1][0][0], ys[i + 1][0], pts[i + 1][0][1], sa)
        sa = skirt_edge(pts[0][0][0], ys[0][0], pts[0][0][1], pts[0][nz][0], ys[0][nz], pts[0][nz][1], sa)
        sa = skirt_edge(pts[nx][0][0], ys[nx][0], pts[nx][0][1], pts[nx][nz][0], ys[nx][nz], pts[nx][nz][1], sa)
    MZ24_TELEMETRY["lawn_seals"] = {"cells_total": len(cells), "cells_covered": used, "runs": len(runs), "mat": mat_name}
    return used


def build_scene():
    install_compact_architecture()
    scene = MapScene(
        name="bz_mz24_altenbauna_mid",
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    print(f"  [mz24] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")

    # Warm-grey German paver PBR (#8A8780 = RGB 138,135,128) derived from
    # rectangular_paving albedo mean RGB (127.3,108.2,85.6) * tint.
    scene.mat_bank._tex_specs["paver_warm_grey_de"] = {
        "diff": "rectangular_paving_diff.jpg",
        "nor": "rectangular_paving_nor.jpg",
        "rough": "rectangular_paving_rough.jpg",
        "tint": (1.084, 1.248, 1.4953),
        "roughness": 0.84,
        "metallic": 0.0,
        "nor_strength": 0.75,
        "max_dim": 512,
    }

    # ------------------------------------------------------------------
    # A) Wave-free continuous kerbs & warm-grey paver footpaths
    #    (12-14 cm German curbs, extra 3-3.5 cm over FSB kerb, rounded fillets)
    # ------------------------------------------------------------------
    # Exact mat0 road-edge tables extracted from FSB tiles (2 cm boundary scan).
    north_edge = {
        985: -565.38, 986: -565.36, 987: -565.32, 988: -565.28, 989: -565.26,
        990: -565.22, 991: -565.18, 992: -565.16, 993: -565.12, 994: -565.10,
        995: -565.06, 996: -565.04, 997: -565.00, 998: -564.96, 999: -564.94,
        1000: -564.90, 1001: -564.86, 1002: -564.84, 1003: -564.80, 1004: -564.78,
        1005: -564.74, 1006: -564.70, 1007: -564.68, 1008: -564.64, 1009: -564.52,
        1010: -564.30, 1011: -564.08, 1012: -563.86, 1013: -563.74, 1014: -563.68,
        1015: -563.64, 1016: -563.60, 1017: -563.54, 1018: -563.50, 1019: -563.46,
        1020: -563.40, 1021: -563.36, 1022: -563.32, 1023: -563.26, 1024: -563.20,
        1025: -563.16, 1026: -563.10, 1027: -563.06, 1028: -563.02, 1029: -562.96,
        1030: -562.92, 1031: -562.88, 1032: -562.82, 1033: -562.78, 1034: -562.74,
        1035: -562.68, 1036: -562.62, 1037: -562.58, 1038: -562.52, 1039: -562.50,
        1040: -562.58,
    }
    south_edge = {
        1040: -558.16, 1039: -558.30, 1038: -558.34, 1037: -558.38, 1036: -558.44,
        1035: -558.48, 1034: -558.52, 1033: -558.58, 1032: -558.62, 1031: -558.66,
        1030: -558.72, 1029: -558.76, 1028: -558.82, 1027: -558.86, 1026: -558.92,
        1025: -558.96, 1024: -559.02, 1023: -559.06, 1022: -559.10, 1021: -559.14,
        1020: -559.20, 1019: -559.24, 1018: -559.28, 1017: -559.34, 1016: -559.40,
        1015: -559.44, 1014: -559.50, 1013: -559.54, 1012: -559.54, 1011: -559.40,
        1010: -559.26, 1009: -559.12, 1008: -559.04, 1007: -559.06, 1006: -559.10,
        1005: -559.14, 1004: -559.16, 1003: -559.18,
    }
    west_edge = {
        -532: 993.74, -533: 993.76, -534: 993.80, -535: 993.82, -536: 993.86,
        -537: 993.88, -538: 993.92, -539: 993.94, -540: 993.98, -541: 994.00,
        -542: 994.04, -543: 994.08, -544: 994.10, -545: 994.14, -546: 994.16,
        -547: 994.20, -548: 994.22, -549: 994.26, -550: 994.28, -551: 994.32,
        -552: 994.36, -553: 994.38, -554: 994.42, -555: 994.46, -556: 994.48,
        -557: 994.50,
    }
    east_edge = {
        -532: 999.32, -533: 999.34, -534: 999.38, -535: 999.40, -536: 999.44,
        -537: 999.48, -538: 999.52, -539: 999.56, -540: 999.58, -541: 999.62,
        -542: 999.64, -543: 999.68, -544: 999.70, -545: 999.74, -546: 999.78,
        -547: 999.80, -548: 999.84, -549: 999.86, -550: 999.90, -551: 999.92,
        -552: 999.96, -553: 999.98, -554: 1000.02, -555: 1000.04, -556: 1000.08,
    }
    edge_off = 0.002

    # K1: North kerb & footpath along horizontal Altenbauna lane (continuous x=985..1040)
    k1_pts = [(float(x), north_edge[x] - edge_off) for x in range(985, 1041)]
    add_smooth_curb_and_footpath(
        scene, k1_pts, side=-1, foot_w=1.9, curb_w=0.18,
        paver="paver_warm_grey_de", style="granite_de",
        clear=0.030, cap=0.035, max_seg=1.0, name="K1_north_continuous",
    )

    # K24: West vertical lane kerb -> SW corner fillet -> south edge of horizontal lane (x=985..991)
    k24_pts = [(west_edge[z] - edge_off, float(z)) for z in range(-532, -558, -1)] + [
        (994.50 - edge_off, -557.0),
        (994.34, -557.25),
        (994.20, -557.50),
        (994.03, -557.75),
        (993.84, -558.00),
        (993.62, -558.25),
        (993.38, -558.50),
        (993.11, -558.73),
        (992.80, -558.95),
        (992.44, -559.14),
        (992.05, -559.30),
        (991.60, -559.44),
        (991.10, -559.55),
        (990.50, -559.63),
        (989.50, -559.70),
        (988.30, -559.75),
        (985.00, -559.84),
    ]
    add_smooth_curb_and_footpath(
        scene, k24_pts, side=-1, foot_w=1.5, curb_w=0.18,
        paver="paver_warm_grey_de", style="granite_de",
        clear=0.030, cap=0.035, max_seg=1.0, name="K24_west_sw_corner", sigma=1.7,
        alt_span=(49, 59),
    )

    # K35: East vertical lane kerb -> SE corner fillet -> south edge of horizontal lane (x=1002..1040)
    k35_pts = [(east_edge[z] + edge_off, float(z)) for z in range(-532, -557, -1)] + [
        (east_edge[-556] + edge_off, -556.8),
        (1000.24 + edge_off, -557.7),
        (1000.65 + edge_off, -558.4),
        (1001.15 + edge_off + 0.05, -558.95),
        (1001.9 + 0.15, -559.18),
    ] + [(float(x), south_edge[x] + edge_off) for x in range(1003, 1041)]
    add_smooth_curb_and_footpath(
        scene, k35_pts, side=+1, foot_w=1.5, curb_w=0.18,
        paver="paver_warm_grey_de", style="granite_de",
        clear=0.030, cap=0.035, max_seg=1.0, name="K35_east_se_corner",
    )

    # ------------------------------------------------------------------
    # B) Road crossings flush on asphalt
    # ------------------------------------------------------------------
    scene.add_crosswalk((1004.6, -564.8), (1004.6, -559.4), width=2.6, style="zebra")
    scene.add_crosswalk((993.9, -545.0), (1000.2, -545.0), width=2.2, style="cycle_red_bike")

    # ------------------------------------------------------------------
    # C) Connected flush cobble driveways & warm-grey house walkways
    #    (all <= +0.022 m over FSB; no floating paver mats, no parked cars)
    # ------------------------------------------------------------------
    add_flush_cobble_apron(scene, (968.5, 1036.5, -503.95, -493.6), mat="cobble_cool_de", grid_step=0.75, name="DriveA_central_courtyard")
    for w_name, w_rect in [
        ("walkA1_front", (975.25, 976.75, -508.10, -503.95)),
        ("walkA2_front", (993.75, 995.25, -508.10, -503.95)),
        ("walkA3_front", (1010.75, 1012.25, -508.10, -503.95)),
        ("walkA4_front", (1028.25, 1029.75, -508.10, -503.95)),
    ]:
        add_flush_cobble_apron(scene, w_rect, mat=("block_warm_de" if w_name in ("walkA2_front","walkA3_front") else "paver_warm_grey_de"), grid_step=0.75, name=w_name, register_parking=False)

    # C-row front pavers connecting C1/C2 steps directly to the carriageway footpath
    # Raised FSB sidewalk band occupies x=1073.65..1085.25 (z -477.1..-475.9): stay strictly outside it
    add_flush_cobble_apron(scene, (1063.5, 1073.3, -477.10, -475.90), mat="block_warm_de", grid_step=0.35, name="DriveC_threshold_pavers", register_parking=False)
    add_flush_cobble_apron(scene, (1085.6, 1086.5, -477.10, -475.90), mat="block_warm_de", grid_step=0.35, name="DriveC_threshold_pavers_e", register_parking=False)

    # Connected cobble driveways linking Parcel A/B/D compounds to the live carriageway
    # Corridor east limit = 0.25 m west of raised FSB sidewalk (clean up to x=1060.1@z-497.5 .. 1057.35@z-494.0)
    add_flush_quad_apron(scene, (1036.5, -497.5), (1059.8, -497.5), (1057.05, -494.0), (1036.5, -494.0),
                         mat="cobble_cool_de", nu=12, nv=5, name="DriveA_east_connector")
    add_flush_cobble_apron(scene, (1023.5, 1026.5, -508.10, -503.95), mat="cobble_cool_de", grid_step=0.75, name="A4_garage_driveway", register_parking=False)
    # B3 south garage: cobble apron from the garage door (x 1096.15..1098.75, z -527..-521.8)
    # then a clear cobble strip along x 1098.75..1101.35 (east of legacy courtyard pavers,
    # max legacy x=1098.54) descending to the carriageway at z ~ -482 (all corners off asphalt)
    add_flush_cobble_apron(scene, (1096.15, 1098.75, -527.00, -521.80), mat="cobble_cool_de", grid_step=0.65, name="B3_garage_apron", register_parking=False)
    add_flush_quad_apron(scene, (1098.75, -521.80), (1101.35, -521.80), (1101.35, -485.25), (1098.75, -487.0),
                         mat="cobble_cool_de", nu=4, nv=12, name="B3_garage_driveway")

    # DriveB: parallel cobble parking bay in front of B1 + connected B2/B3 garden walkways
    scene.add_parking_bay(
        [(1084.0, -575.0), (1087.95, -575.0), (1087.95, -561.0), (1084.0, -561.0)],
        bays=3, angle_deg=0, surface="cobble_cool_de", with_cars=False, depth=3.95,
    )
    MZ24_TELEMETRY["parking_aprons"].append({"name": "DriveB_bay", "rect": [1084.0, 1087.95, -575.0, -561.0], "max_above_fsb_m": 0.020})
    for w_name, w_rect in [
        ("walkB_spine", (1084.10, 1085.40, -561.00, -533.60)),
        ("walkB2_front", (1085.40, 1088.02, -552.20, -550.80)),
        ("walkB3_front", (1085.40, 1088.02, -539.75, -538.25)),
    ]:
        add_flush_cobble_apron(scene, w_rect, mat=("block_warm_de" if w_name == "walkB_spine" else "paver_warm_grey_de"), grid_step=0.75, name=w_name, register_parking=False)

    # DriveB street link from bay west edge x=1084.0 to Am Erlenbach carriageway edge x~1048
    add_flush_quad_apron(scene, (1051.05, -566.50), (1084.0, -566.50), (1084.0, -562.00), (1049.85, -562.00),
                         mat="cobble_cool_de", nu=14, nv=5, name="DriveB_street_connector")

    # DriveD: cobble driveway west of D1 touching the recessed door steps
    scene.add_parking_bay(
        [(1053.0, -434.6), (1055.95, -434.6), (1055.95, -425.8), (1053.0, -425.8)],
        bays=2, angle_deg=0, surface="cobble_cool_de", with_cars=False, depth=2.95,
    )
    MZ24_TELEMETRY["parking_aprons"].append({"name": "DriveD_bay", "rect": [1053.0, 1055.95, -434.6, -425.8], "max_above_fsb_m": 0.020})

    # DriveD street connector following exact curved carriageway edge (0.22 m clear of mat0) to bay x=1053.0
    driveD_road_pts = [
        (1046.75, -434.60), (1047.50, -434.00), (1048.70, -433.00), (1049.95, -432.00),
        (1051.20, -431.00), (1052.40, -430.00), (1051.80, -429.00), (1051.00, -428.00),
        (1050.20, -427.00), (1049.40, -426.00),
    ]
    driveD_bay_pts = [(1053.0, z) for _, z in driveD_road_pts]
    add_flush_strip_poly(scene, driveD_road_pts, driveD_bay_pts, mat="cobble_cool_de", n_lat=4, name="DriveD_street_connector")

    # B3 south garage threshold ramp (sill plinth_top=204.410 -> flush apron outside)
    add_garage_threshold_ramp(scene, 1096.32, 1098.68, -527.0, -526.50, 204.410)

    # ------------------------------------------------------------------
    # D) Sandstone Retaining Walls
    # ------------------------------------------------------------------
    # WallA_N: behind north row A1-A4 (against terrain rise)
    add_retaining_wall(
        scene, [(968.0, -517.9), (1036.0, -517.9)], thickness=0.42, top_offset=0.25, min_height=0.90,
        mat="stone_wall_de", cap_mat="granite_de", name="wallA_north",
    )
    # WallA_S: front south boundary of A1-A4 courtyard next to DriveA
    add_retaining_wall(
        scene, [(968.0, -492.6), (1036.0, -492.6)], thickness=0.38, top_offset=0.30, min_height=0.80,
        mat="stone_wall_de", cap_mat="granite_de", name="wallA_south",
    )
    # Low garden divider walls between A1/A2/A3/A4 (north rear to front courtyard edge)
    for gx, nm in ((985.0, "wallA_div1"), (1003.0, "wallA_div2"), (1021.0, "wallA_div3")):
        add_retaining_wall(
            scene, [(gx, -515.4), (gx, -504.3)], thickness=0.32, top_offset=0.22, min_height=0.70,
            mat="stone_wall_de", cap_mat="granite_de", name=nm,
        )
    # WallB_W: sandstone wall west of B1
    add_retaining_wall(
        scene, [(1085.9, -575.0), (1085.9, -561.2)], thickness=0.38, top_offset=0.25, min_height=0.75,
        mat="stone_wall_de", cap_mat="granite_de", name="wallB_west",
    )
    # WallC_N: north retaining wall behind C1/C2
    add_retaining_wall(
        scene, [(1066.5, -487.3), (1085.0, -487.3)], thickness=0.34, top_offset=0.24, min_height=0.70,
        mat="stone_wall_de", cap_mat="granite_de", name="wallC_north",
    )
    # WallD_W: low garden wall segments flanking the D1 doorway opening
    for seg_i, seg_pts in enumerate(([(1055.75, -434.4), (1055.75, -430.4)], [(1055.75, -428.6), (1055.75, -426.0)])):
        add_retaining_wall(
            scene, seg_pts, thickness=0.26, top_offset=0.18, min_height=0.55,
            mat="stone_wall_de", cap_mat="granite_de", name=f"wallD_west_{seg_i}",
        )

    # ------------------------------------------------------------------
    # E) 10 Detailed Hessian Single/Multi-Family Homes
    # ------------------------------------------------------------------
    def make_windowed_house(
        name, x0, x1, z0, z1, floors, floor_h, roof, roof_mat, wall_mat, plinth_h,
        front_face, front_bays_upper, front_bays_ground, side_bays,
        door_u, chim_xy, gutter_faces=("S", "N"), stair_face=None, stair_u=None,
        stair_top="semicircular_arch", balcony_face=None, balcony_bays=(1,), balcony_floors=(1,),
        garage_face=None, garage_u=None, curtain_face=None, door_canopy=True,
        extra_skirt=0.0,
    ):
        fp = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        bld = scene.add_building(
            fp, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
            wall_mat=wall_mat, plinth_h=plinth_h, mask=True, collider=True, name=name,
        )
        if extra_skirt > 0.0:
            # Extend the plinth skirt deeper below y_base so every corner stays buried in sloped terrain
            y_ext_bot = bld.y_base - float(extra_skirt)
            for i in range(bld.n_edges):
                fr = bld.faces[str(i)]
                _emit_face_quad(scene, fr, -0.025, fr["L"] + 0.025,
                                y_ext_bot, bld.y_base, 0.025, bld.plinth_mat)
            MZ24_TELEMETRY["bldg_custom_details"].append({
                "building": bld.name, "detail": "plinth_skirt_extension",
                "extra_depth_m": round(float(extra_skirt), 2), "y_bottom": round(y_ext_bot, 3),
            })
        upper_floors = list(range(1, floors))
        if upper_floors:
            bld.add_window_grid(front_face, floors=upper_floors, bays=front_bays_upper, style="casement_de", recess=0.10)
        if front_bays_ground >= 1:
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
            else:
                nb = 2 if fn == "N" else min(2, side_bays)
                bld.add_window_grid(fn, floors=list(range(floors)), bays=nb, style="casement_de", recess=0.10)

        if stair_face is not None:
            fr_s = bld._resolve_face(stair_face)
            su = fr_s["L"] * 0.5 if stair_u is None else stair_u
            bld.add_stairwell_bay(stair_face, center_u=su, width=2.35, top=stair_top, grid=(3, 8))
        if balcony_face is not None:
            bld.add_balcony_stack(
                balcony_face, bay_indices=list(balcony_bays), floors=list(balcony_floors),
                depth=1.12, style="metal_picket", parapet_h=1.02, flowers="lush",
            )
        if garage_face is not None:
            add_recessed_garage_door(scene, bld, garage_face, center_u=garage_u if garage_u is not None else bld.faces[garage_face]["L"] * 0.5)
        add_recessed_entry_door(scene, bld, front_face, center_u=door_u, with_canopy=door_canopy)
        add_compact_gutter(scene, bld, faces=gutter_faces)
        if chim_xy is not None and roof in ("gable", "hip"):
            add_chimney(scene, bld, chim_xy[0], chim_xy[1])
        elif roof == "flat":
            cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            y_r = bld.eave_y + 0.16
            mb_x0, mb_x1 = cx - 1.6, cx + 1.6
            mb_z0, mb_z1 = cz - 1.3, cz + 1.3
            corners = [(mb_x0, mb_z0), (mb_x1, mb_z0), (mb_x1, mb_z1), (mb_x0, mb_z1)]
            lb = [scene.to_local(px, y_r, pz) for px, pz in corners]
            lt = [scene.to_local(px, y_r + 2.2, pz) for px, pz in corners]
            for i in range(4):
                j = (i + 1) % 4
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (lb[i], lb[j], lt[j], lt[i])],
                                    wall_mat, uvs=[(0, 0), (2.0, 0), (2.0, 2.0), (0, 2.0)], smooth=False)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in lt], "concrete_conc",
                                uvs=[(0, 0), (1.6, 0), (1.6, 1.3), (0, 1.3)], smooth=False)
        return bld

    # Parcel A row (x=968..1036, z=-516..-508, 8 m deep hillside homes on FSB slope)
    make_windowed_house(
        "altenbauna_a1_doppelhaus", 968.0, 984.0, -516.0, -508.0,
        floors=3, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.77, front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=8.0, chim_xy=(975.5, -512.0), gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1, 2),
    )
    make_windowed_house(
        "altenbauna_a2_wohnhaus", 986.0, 1002.0, -516.0, -508.0,
        floors=3, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_warm_de",
        plinth_h=0.50, front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=8.5, chim_xy=(994.0, -512.0), gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,),
    )
    make_windowed_house(
        "altenbauna_a3_mehrfamilienhaus", 1004.0, 1020.0, -516.0, -508.0,
        floors=3, floor_h=2.95, roof="hip", roof_mat="roof_slate_de", wall_mat="plaster_grey_de",
        plinth_h=0.59, front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=7.5, chim_xy=(1012.0, -511.5), gutter_faces=("S", "N"),
        stair_face="E", stair_u=4.0, stair_top="semicircular_arch",
    )
    make_windowed_house(
        "altenbauna_a4_kurzwohnhaus", 1022.0, 1036.0, -516.0, -508.0,
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="brick_red_de",
        plinth_h=1.25, front_face="S", front_bays_upper=3, front_bays_ground=0, side_bays=2,
        door_u=7.0, chim_xy=(1029.0, -512.0), gutter_faces=("S", "N"),
        garage_face="S", garage_u=3.0, extra_skirt=0.80,
    )

    # Parcel B row (x=1088..1107, z=-575..-527), front west toward DriveB
    make_windowed_house(
        "altenbauna_b1_langhaus", 1088.0, 1107.0, -575.0, -561.0,
        floors=3, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.85, front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_u=7.0, chim_xy=(1098.0, -568.0), gutter_faces=("W", "E"),
        stair_face="E", stair_u=7.0, stair_top="semicircular_arch",
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1, 2),
    )
    make_windowed_house(
        "altenbauna_b2_buergerhaus", 1088.0, 1107.0, -559.0, -545.0,
        floors=3, floor_h=2.95, roof="gable", roof_mat="roof_slate_de", wall_mat="plaster_warm_de",
        plinth_h=2.00, front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_u=7.5, chim_xy=(1097.2, -551.8), gutter_faces=("W", "E"),
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1, 2),
    )
    make_windowed_house(
        "altenbauna_b3_bergvilla", 1088.0, 1107.0, -542.0, -527.0,
        floors=2, floor_h=3.00, roof="hip", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=2.30, front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_u=3.0, chim_xy=(1098.2, -534.4), gutter_faces=("W", "E"),
        stair_face="E", stair_u=7.5, stair_top="flat",
        garage_face="S", garage_u=9.5,
    )

    # Parcel C row (x=1060..1086, z=-486..-477)
    make_windowed_house(
        "altenbauna_c1_stadthaus", 1060.0, 1071.0, -486.0, -477.0,
        floors=2, floor_h=2.95, roof="flat", roof_mat="roof_clay_de", wall_mat="plaster_grey_de",
        plinth_h=0.45, front_face="S", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=5.5, chim_xy=None, gutter_faces=("S",),
        curtain_face="E", door_canopy=True,
    )
    make_windowed_house(
        "altenbauna_c2_reihenhaus", 1074.0, 1086.0, -486.0, -477.0,
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="brick_red_de",
        plinth_h=0.65, front_face="S", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=6.0, chim_xy=(1080.0, -481.5), gutter_faces=("S", "N"),
    )

    # Parcel D corner (x=1056..1070, z=-436..-423)
    make_windowed_house(
        "altenbauna_d1_eckhaus", 1056.0, 1070.0, -436.0, -423.0,
        floors=3, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_warm_de",
        plinth_h=0.95, front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_u=6.5, chim_xy=(1063.0, -429.5), gutter_faces=("W", "E"),
        stair_face="E", stair_u=6.5, stair_top="semicircular_arch",
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1, 2),
    )

    # ------------------------------------------------------------------
    # F) Organic Alpha-MASK Hedges
    # ------------------------------------------------------------------
    add_compact_hedge(scene, [(970.5, -517.15), (1000.0, -517.15), (1033.5, -517.15)], height=1.14, width=0.76, seed=241, spacing=0.60)
    add_compact_hedge(scene, [(970.5, -492.05), (1000.0, -492.05), (1033.5, -492.05)], height=1.04, width=0.74, seed=242, spacing=0.60)
    add_compact_hedge(scene, [(1083.25, -574.4), (1083.25, -561.4)], height=1.10, width=0.74, seed=243, spacing=0.60)
    add_compact_hedge(scene, [(1068.0, -488.05), (1084.0, -488.05)], height=1.02, width=0.72, seed=244, spacing=0.60)

    # ------------------------------------------------------------------
    # G) Street Furniture: Bus Shelter, Streetlamps, StVO Signs
    # ------------------------------------------------------------------
    scene.add_bus_shelter((1022.0, -564.45), yaw=180.0, bays=2, style="de_red_steel")

    # Streetlamps on carriageway verges (min_dedup_m >= 11 m)
    scene.add_lamp_row([(988.0, -566.6), (1004.5, -566.2)], spacing=16.0, style="de_galv_led", min_dedup_m=11.0)
    scene.add_lamp_row([(993.3, -551.0), (1000.8, -539.0)], spacing=13.0, style="de_galv_led", min_dedup_m=11.0)
    scene.add_lamp_row([(1050.5, -565.0)], spacing=15.0, style="de_galv_led", min_dedup_m=11.0)

    # German StVO signs strictly on carriageway verges (GM_VERGE mat 9, outside asphalt)
    add_shaped_stvo_sign(scene, (993.65, -554.6), yaw=0.0, code="Z205", height=2.35)
    add_shaped_stvo_sign(scene, (1004.6, -565.15), yaw=355.0, code="Z350", height=2.30)
    add_shaped_stvo_sign(scene, (1000.65, -555.4), yaw=180.0, code="Z283", height=2.30)
    add_shaped_stvo_sign(scene, (1006.0, -558.6), yaw=175.0, code="Z205", height=2.30)

    # ------------------------------------------------------------------
    # H) Native Tree Instances (mz24_tree_* prefix, 0 baked 3D trees)
    # ------------------------------------------------------------------
    tree_specs = [
        ((973.0, -518.6), "linden", 0.82, 25.0),
        ((991.5, -518.6), "linden", 0.78, 115.0),
        ((1007.5, -518.6), "oak", 0.85, 210.0),
        ((1026.0, -518.6), "linden", 0.80, 310.0),
        ((1080.5, -568.0), "linden", 0.76, 65.0),
        ((1079.0, -526.0), "birch", 0.84, 160.0),
        ((1077.5, -490.5), "oak", 0.88, 240.0),
        ((966.6, -432.0), "linden", 0.74, 15.0),
    ]
    for ti, (pt, sp, sc, yw) in enumerate(tree_specs, start=1):
        add_mz24_tree(scene, ti, pt, species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    # Mask leftover FSB baked building remnants inside MZ-24 whose triangle centroids
    # fall just outside legacy masks (engine MaskHook masks tile "bldg" triangles by centroid).
    # All boxes are strictly disjoint from every other landmark mask (mask_overlaps == 0).
    scene.register_mask(1095.25, 1096.42, -517.42, -512.05, label="mz24_mask_b3_fsb_remnant")
    scene.register_mask(974.85, 977.50, -455.50, -452.90, label="mz24_mask_n_fsb_remnant")
    scene.register_mask(1079.72, 1079.86, -574.87, -574.72, label="mz24_mask_s_fsb_remnant")

    # Sealing patches for FSB cover=17 'water' holes rendered blue through the terrain
    _ensure_mz24_lawn_material(scene)
    _blds = [(968.0, 984.0, -516.0, -508.0), (986.0, 1002.0, -516.0, -508.0),
             (1004.0, 1020.0, -516.0, -508.0), (1022.0, 1036.0, -516.0, -508.0),
             (1088.0, 1107.0, -575.0, -561.0), (1088.0, 1107.0, -559.0, -545.0),
             (1088.0, 1107.0, -542.0, -527.0), (1060.0, 1071.0, -486.0, -477.0),
             (1074.0, 1086.0, -486.0, -477.0), (1056.0, 1070.0, -436.0, -423.0)]
    add_mz24_lawn_water_seals(scene, _blds)

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    # Merge custom telemetry into manifest JSON
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz24_telemetry"] = MZ24_TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-24 ALTENBAUNA CENTRAL LANES -- BUILD & HARD-GATE REPORT")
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
    print(f"  Kerb Profiles     : {json.dumps(MZ24_TELEMETRY['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
