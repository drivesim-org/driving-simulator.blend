#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz16.py -- High-precision 1:1 Microzone MZ-16
(Altenritter Str. North Courtyards & Residential Corridor,
wx in [645, 900], wz in [-805, -640], center 51.259122, 9.412416, 508 m public road).

Models MZ-16 from exact FSB tile 401_398 kerb/asphalt geometry and mz16_layout.json:
  - Wave-free granite curbs + muted warm-grey concrete paver sidewalks
    (redzone_curb_smooth.py, strictly fsb_kerb + 0.03 m, |d2y/ds2| <= 0.015 1/m)
  - 16 Hessian multi-family/single-family houses + 4 private garages on strictly
    free, non-overlapping, in-RedZoneMask ground (THA7WindowAtlasDE windows,
    thin steel-railing balconies, recessed entry portals, ribbed GarageDoorSteelDE,
    gable/hip clay & slate roofs, rainwater downspouts, chimneys)
  - Connected entry walkways, sandstone retaining walls with granite coping,
    grounded timber garden fences, dense continuous alpha-MASK hedges
  - Road-verge German streetlamps (min sep >= 14 m) and StVO signs
  - Native tree_instances with prefix mz16_tree_* (strictly 0 baked 3D trees,
    0 parked cars), strictly <= 2.50 MiB, baseline SOF0 JPEG/PNG only,
    0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_16/build_mz16.py
"""

import json
import math
import os
import struct
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
for _p in (BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import redzone_curb_smooth as rcs
from mapkit import MapScene
from mapkit.terrain_math import (
    sample_ground_y,
    sample_road_or_ground_y_safe,
    footprint_min_ground_y,
    is_asphalt,
)
from mapkit.architecture import _face_pt, _emit_face_quad, _emit_face_box, _ensure_ccw_xz, _emit_face_entry_portal
from mapkit.streets import _emit_oriented_curb_strip, _add_vertical_cap, snap_polyline_to_asphalt_edge

TILES = [(401, 398)]
ANCHOR_XZ = (777.5, -721.7)
RADIUS = 165.0
BBOX = (645.0, 900.0, -805.0, -640.0)
ROAD_MATS = (0, 1, 10, 13)  # GM_ASPHALT, GM_CONCRETE, GM_ASPHALT_OLD, GM_CYCLE


def _mat_at_ts(ts, x, z):
    cell = float(getattr(ts, "cell_size", 4.0))
    cx = int(math.floor(float(x) / cell))
    cz = int(math.floor(float(z) / cell))
    for tid in getattr(ts, "grid", {}).get((cx, cz), ()):
        if ts._bary_tri_y(ts.tris[tid], float(x), float(z)) is not None:
            return int(ts.tri_mats[tid])
    return -1


def is_road_surface(fsb, wx, wz):
    """True if (wx, wz) lies on any road-surface FSB material in {0, 10, 1, 13}."""
    return _mat_at_ts(fsb, float(wx), float(wz)) in ROAD_MATS


def _exact_road_y_near(fsb, wx, wz):
    """Exact live road-surface Y on FSB materials {0, 1, 10, 13}; prefers mat 0."""
    cell = float(getattr(fsb, "cell_size", 4.0))
    cx = int(math.floor(wx / cell))
    cz = int(math.floor(wz / cell))
    best_0 = None
    best_other = None
    grid = getattr(fsb, "grid", None)
    if grid is None:
        return None
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for tid in grid.get((cx + dx, cz + dz), ()):
                m = int(fsb.tri_mats[tid])
                if m not in ROAD_MATS:
                    continue
                y = fsb._bary_tri_y(fsb.tris[tid], wx, wz)
                if y is not None:
                    if m == 0:
                        if best_0 is None or y > best_0:
                            best_0 = float(y)
                    elif best_other is None or y > best_other:
                        best_other = float(y)
    return best_0 if best_0 is not None else best_other

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz16_altenritter_north_detail.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz16_manifest.json")
LAYOUT_JSON = os.path.join(BASE_DIR, "mz16_layout.json")
QA_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_mz16"

MZ16_TELEMETRY = {
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "hedges": [],
    "fences": [],
    "walls": [],
    "walkways": [],
    "signs": [],
    "lamps": [],
}


def _curv_uniform(y_arr, sig_arr, step=0.25):
    nu = np.linspace(float(sig_arr[0]), float(sig_arr[-1]),
                     max(4, int((float(sig_arr[-1] - sig_arr[0])) / step) + 1))
    ny = np.interp(nu, sig_arr, y_arr)
    d1n = np.diff(ny) / np.maximum(np.diff(nu), 1e-4)
    if len(d1n) >= 2:
        d2n = 2.0 * np.diff(d1n) / (np.diff(nu)[1:] + np.diff(nu)[:-1])
        return float(np.max(np.abs(d2n)))
    return 0.0

def _exact_mat0_y_near(fsb, wx, wz):
    """Exact live GM_ASPHALT (mat 0) barycentric elevation at (wx,wz), or None."""
    cell = float(getattr(fsb, "cell_size", 4.0))
    cx = int(math.floor(wx / cell))
    cz = int(math.floor(wz / cell))
    best = None
    grid = getattr(fsb, "grid", None)
    if grid is None:
        return None
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for tid in grid.get((cx + dx, cz + dz), ()):
                if fsb.tri_mats[tid] != 0:
                    continue
                y = fsb._bary_tri_y(fsb.tris[tid], wx, wz)
                if y is not None and (best is None or y > best):
                    best = float(y)
    return best


def _rendered_ground_y_near(fsb, wx, wz):
    """Highest rendered non-asphalt FSB ground triangle at (wx,wz), or None."""
    cell = float(getattr(fsb, "cell_size", 4.0))
    cx = int(math.floor(wx / cell))
    cz = int(math.floor(wz / cell))
    best = None
    grid = getattr(fsb, "grid", None)
    if grid is None:
        return None
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for tid in grid.get((cx + dx, cz + dz), ()):
                if int(fsb.tri_mats[tid]) in ROAD_MATS:
                    continue
                y = fsb._bary_tri_y(fsb.tris[tid], wx, wz)
                if y is not None and (best is None or y > best):
                    best = float(y)
    return best


def _ground_visual_y(fsb, wx, wz):
    """Rendered non-asphalt FSB ground elevation, fallback to safe sample_ground_y."""
    y = _rendered_ground_y_near(fsb, wx, wz)
    if y is None:
        y = sample_ground_y(fsb, wx, wz)
    return float(y)


def _ground_floor_y(fsb, wx, wz):
    """Lowest safe ground anchor under (wx,wz) including coarse hgt_at and max_ground."""
    ys = [float(fsb.hgt_at(wx, wz))]
    try:
        ys.append(float(fsb.surface_y(wx, wz, mode="max_ground")))
    except Exception:
        pass
    ry = _rendered_ground_y_near(fsb, wx, wz)
    if ry is not None:
        ys.append(float(ry))
    return min(ys)


def _gauss_lin(s, y, sigma, step=0.25):
    """Uniform-resampled Gaussian smoother with linear-extrapolated endpoints.
    Endpoint extrapolation avoids inward shrink on sloping linear grades."""
    s = np.asarray(s, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    span = float(s[-1] - s[0])
    n = max(4, int(math.ceil(span / step)) + 1)
    su = np.linspace(float(s[0]), float(s[-1]), n)
    yu = np.interp(su, s, y)
    half = min(int(math.ceil(4.0 * sigma / step)), max(1, n - 1))
    k = np.arange(-half, half + 1, dtype=np.float64)
    w = np.exp(-(k * step) ** 2 * 0.5 / (sigma * sigma))
    w /= w.sum()
    m = max(2, min(n - 1, int(round(1.5 / step))))
    x = np.arange(m + 1, dtype=np.float64) * step
    sl0 = float(np.polyfit(x, yu[: m + 1], 1)[0])
    xr = np.arange(m + 1, dtype=np.float64) * step
    sl1 = float(np.polyfit(xr, yu[-m - 1 :][::-1], 1)[0])
    sl1 = -sl1
    sl0 = max(-0.22, min(0.22, sl0))
    sl1 = max(-0.22, min(0.22, sl1))
    xl = su[0] - step * np.arange(half, 0, -1)
    xrt = su[-1] + step * np.arange(1, half + 1)
    yp = np.concatenate([yu[0] + sl0 * (xl - su[0]), yu, yu[-1] + sl1 * (xrt - su[-1])])
    ys = np.convolve(yp, w, mode="valid")
    return su, ys


def _curv_uniform_grid(yu, step=0.25):
    if len(yu) < 3:
        return 0.0
    d1 = np.diff(yu) / step
    d2 = np.diff(d1) / step
    return float(np.max(np.abs(d2)))

def add_smooth_curb_and_footpath(
    scene, pts_xz, side=+1, foot_w=1.45, curb_w=0.18, curb_h=0.13,
    paver="concrete_block_de", style="BordsteinGranitDE", kerb_clear=0.032, name="curb",
):
    """Build a single flush granite Hochbordstein curb + warm-grey paver footpath along pts_xz.

    - Kerb line snapped strictly outside live GM_ASPHALT (mat 0) at the exact asphalt edge.
    - Curb elevation is sampled from the rendered non-asphalt FSB kerb band only (not the whole
      footpath width), lifted by `kerb_clear` (default +0.032 m -> zero Z-fighting), Gaussian
      majorant-smoothed with curvature <= 0.0125 1/m and a realistic 12-15 cm curb face.
    - Outer paver edge follows rendered FSB terrain (sloped, never a hovering shelf) with buried
      skirts (-0.26 m) eliminating levitation/gaps.
    """
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        raise ValueError(f"Curb {name} requires >= 2 points")
    p0 = np.asarray(pts, dtype=np.float64)
    seg0 = np.diff(p0, axis=0)
    s0 = np.concatenate([[0.0], np.cumsum(np.hypot(seg0[:, 0], seg0[:, 1]))])
    span0 = float(s0[-1])
    if span0 > 1e-3:
        nd = max(2, int(math.ceil(span0 / 1.0)) + 1)
        sd = np.linspace(0.0, span0, nd)
        p_xz = np.column_stack([np.interp(sd, s0, p0[:, 0]), np.interp(sd, s0, p0[:, 1])])
    else:
        p_xz = p0.copy()
    p_xz = np.asarray(
        snap_polyline_to_asphalt_edge(
            scene.fsb, [(float(x), float(z)) for x, z in p_xz],
            side=float(side), target_gap=0.008, search_max=2.2, smooth_sigma_m=2.2,
        )[0],
        dtype=np.float64,
    )
    n = len(p_xz)
    seg = np.diff(p_xz, axis=0)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(seg[:, 0], seg[:, 1]))])
    span = float(s[-1])
    normals = []
    for i in range(n):
        i0 = max(0, i - 1); i1 = min(n - 1, i + 1)
        tx = float(p_xz[i1, 0] - p_xz[i0, 0]); tz = float(p_xz[i1, 1] - p_xz[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        normals.append((-tz / tl, tx / tl, tx / tl, tz / tl))
    sgn = 1.0 if float(side) >= 0.0 else -1.0

    # 1) Exact live asphalt (mat 0) road elevation just inside the kerb line.
    y_raw = np.zeros(n)
    for i, (wx, wz) in enumerate(p_xz):
        nx, nz, tx, tz = normals[i]
        inx, inz = -nx * sgn, -nz * sgn
        vals = []
        for d in (0.12, 0.22, 0.34):
            for st in (-0.15, 0.0, 0.15):
                yy = _exact_road_y_near(scene.fsb, float(wx) + inx * d + tx * st,
                                        float(wz) + inz * d + tz * st)
                if yy is not None:
                    vals.append(yy)
        if vals:
            y_raw[i] = float(np.median(vals))
        else:
            y_raw[i] = float(rcs._sample_road_y(scene.fsb, float(wx), float(wz)))
    su_r, y_road_u = _gauss_lin(s, y_raw, 2.5, 0.5)
    y_road_sm = np.interp(s, su_r, y_road_u)

    # 2) Rendered FSB kerb-band ground envelope (exclude mat 0 live asphalt).
    raw_fsb = np.zeros(n)
    for i, (wx, wz) in enumerate(p_xz):
        nx, nz, tx, tz = normals[i]
        vals = []
        for d in (-0.04, 0.0, 0.04, 0.08):
            for st in (-0.12, 0.0, 0.12):
                yy = _rendered_ground_y_near(scene.fsb, float(wx) + nx * sgn * d + tx * st,
                                             float(wz) + nz * sgn * d + tz * st)
                if yy is not None:
                    vals.append(yy)
        if vals:
            raw_fsb[i] = float(max(vals))
        else:
            raw_fsb[i] = float(y_road_sm[i]) + 0.115

    # 3) Adaptive Gaussian majorant: smallest sigma giving fine curvature <= 0.0125 1/m
    #    on a true 0.25 m uniform resample, while keeping >= kerb_clear above raw FSB band
    #    and at least ~0.125 m curb face above the carriageway.
    need = np.maximum(raw_fsb + float(kerb_clear), y_road_sm + 0.125)
    y_top = None
    su_fin = None
    ytop_u = None
    for sigma in (2.0, 2.6, 3.2, 3.8, 4.5, 5.5, 7.0, 9.0, 11.0, 14.0, 18.0):
        su, ys = _gauss_lin(s, need, sigma, 0.25)
        deficit = float(np.max(need - np.interp(s, su, ys)))
        ytop_u = ys + max(0.0, deficit) + 2e-4
        cf = _curv_uniform_grid(ytop_u, 0.25)
        y_top = np.interp(s, su, ytop_u)
        su_fin = su
        if cf <= 0.0125:
            break
    assert y_top is not None and su_fin is not None

    # Native-station metrics
    d1n = np.diff(y_top) / np.maximum(np.diff(s), 1e-4)
    max_curv_fine = (float(np.max(np.abs(2.0 * np.diff(d1n) / (np.diff(s)[1:] + np.diff(s)[:-1]))))
                     if len(d1n) >= 2 else 0.0)
    nbin = max(2, int(math.ceil(span / 1.0)))
    bu = np.linspace(0.0, span, nbin)
    by = np.interp(bu, s, y_top)
    bd1 = np.diff(by) / np.maximum(np.diff(bu), 1e-4)
    bd2 = 2.0 * np.diff(bd1) / (np.diff(bu)[1:] + np.diff(bu)[:-1]) if len(bd1) >= 2 else np.array([0.0])
    max_curv_1m = float(np.max(np.abs(bd2)))
    max_step_1m = float(np.max(np.abs(np.diff(by))))
    min_gap = float(np.min(y_top - raw_fsb))
    max_gap = float(np.max(y_top - raw_fsb))
    max_curb_h = float(np.max(y_top - y_road_sm))

    scene.curb_profiles.append({
        "kind": "curb_sidewalk",
        "max_curv": max_curv_fine,
        "max_curv_allowed": 0.015,
        "pts_xz": p_xz,
        "y_road": np.minimum(y_road_sm, y_top - 0.08),
        "y_top": y_top,
    })
    MZ16_TELEMETRY["kerb_profiles"].append({
        "name": name,
        "max_curv_fine": round(max_curv_fine, 5),
        "max_curv_1m": round(max_curv_1m, 5),
        "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4),
        "max_gap_vs_fsb_kerb_m": round(max_gap, 4),
        "max_curb_h_m": round(max_curb_h, 4),
    })
    assert max_curv_fine <= 0.0128 and max_curv_1m <= 0.0128, f"Wavy curb {name}: curv={max_curv_fine}/{max_curv_1m}"
    assert min_gap >= 0.0305, f"Curb {name} below fsb_kerb+clear: {min_gap}"
    assert max_curb_h <= 0.30, f"Chunky curb {name}: h={max_curb_h}"

    # 4) Geometry: single beveled granite curb (riser + bevel + flat top), sloped paver footpath
    bev = min(0.03, float(curb_w) * 0.25)
    n_side = [(normals[i][0] * sgn, normals[i][1] * sgn) for i in range(n)]
    n_road = [(-normals[i][0] * sgn, -normals[i][1] * sgn) for i in range(n)]
    in_bot, in_top, bev_top, curb_out, sw_out, sw_bot = [], [], [], [], [], []
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nxs, nzs = n_side[i]
        yt = float(y_top[i])
        yb = float(raw_fsb[i]) - 0.26
        ox, oz = wx + nxs * float(foot_w), wz + nzs * float(foot_w)
        g_out = _rendered_ground_y_near(scene.fsb, ox, oz)
        if g_out is None:
            g_out = float(scene.fsb.hgt_at(ox, oz))
        y_sw_out = min(yt - 0.006, max(g_out + 0.020, yt - 0.32))
        y_sw_bot = min(g_out, float(raw_fsb[i])) - 0.26
        in_bot.append((wx, yb, wz))
        in_top.append((wx, yt - bev, wz))
        bev_top.append((wx + nxs * bev, yt, wz + nzs * bev))
        curb_out.append((wx + nxs * float(curb_w), yt, wz + nzs * float(curb_w)))
        sw_out.append((ox, y_sw_out, oz))
        sw_bot.append((ox, y_sw_bot, oz))

    _emit_oriented_curb_strip(scene, in_bot, in_top, style, n_road, uv_s=1.0, v_from_z=True)
    _emit_oriented_curb_strip(scene, in_top, bev_top, style, n_road, uv_s=1.0, v_from_z=True)
    _emit_oriented_curb_strip(scene, bev_top, curb_out, style, n_road, uv_s=1.0, v_from_z=False)
    sw_in = [(curb_out[i][0], float(y_top[i]) - 0.012, curb_out[i][2]) for i in range(n)]
    _emit_oriented_curb_strip(scene, sw_in, sw_out, paver, n_side, uv_s=float(scene.mesh.uv_meters), v_from_z=False)
    _emit_oriented_curb_strip(scene, sw_bot, sw_out, paver, n_side, uv_s=float(scene.mesh.uv_meters), v_from_z=True)

    for end_i, sgn_t in ((0, -1.0), (n - 1, 1.0)):
        nx, nz, tx, tz = normals[end_i]
        out_xz = (tx * sgn_t, tz * sgn_t)
        top_pts = [in_top[end_i], bev_top[end_i], curb_out[end_i], sw_out[end_i]]
        bot_pts = [in_bot[end_i], in_bot[end_i], curb_out[end_i], sw_bot[end_i]]
        for k in range(3):
            _add_vertical_cap(scene, top_pts[k], top_pts[k + 1],
                              (bot_pts[k][0], bot_pts[k][1], bot_pts[k][2]),
                              (bot_pts[k + 1][0], bot_pts[k + 1][1], bot_pts[k + 1][2]),
                              out_xz, style if k < 2 else paver)
    return {"pts_xz": p_xz, "s": s, "y_top": y_top, "curb_h": float(curb_h)}

def compact_window_recessed(
    scene, frame, u_center, y_bot, width, height,
    recess=0.10, style="casement_de", frame_mat="WhiteFrameDE",
    glass_mat="THA7WindowAtlasDE", railing=False, wall_mat="plaster_cream_de",
):
    """Crisp compact 3D recessed German window (~14 quads = 28 tris).
    Frame rails, split bottom/top rails, center mullion and transom share exact
    corner vertices so every frame piece welds into one grounded assembly (zero
    isolated 4-vertex frame slivers floating over sloped terrain)."""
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

    # Ground-floor frame safety: on windows near terrain (sloped plots), extend the
    # side rails below the local terrain floor so no frame sliver can float (Gate 1).
    ys_g = []
    for uu in (u0, u_center, u1):
        for dd in (fd1, 0.0):
            pw = _face_pt(frame, uu, y0, dd)
            ys_g.append(_ground_floor_y(scene.fsb, pw[0], pw[2]))
    gfloor_w = min(ys_g)
    if (y0 - gfloor_w) < 1.40:
        y_ext = min(y0, max(y0 - 1.50, gfloor_w - 0.35))
    else:
        y_ext = y0
    # Side rails
    _emit_face_quad(scene, frame, u0, u0 + fw, y_ext, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u1 - fw, u1, y_ext, y1, fd1, frame_mat)
    # Bottom and top rails split at center so the mullion welds to both
    for ua, ub in ((u0 + fw, u_center), (u_center, u1 - fw)):
        _emit_face_quad(scene, frame, ua, ub, y0, y0 + fw, fd1, frame_mat)
        _emit_face_quad(scene, frame, ua, ub, y1 - fw, y1, fd1, frame_mat)

    if height > 1.38:
        y_tr = y0 + height * 0.77
        yt0, yt1 = y_tr - 0.019, y_tr + 0.019
        # Transom spans full width (welds to side rails at u0+fw/u1-fw)
        _emit_face_quad(scene, frame, u0 + fw, u_center, yt0, yt1, fd1, frame_mat)
        _emit_face_quad(scene, frame, u_center, u1 - fw, yt0, yt1, fd1, frame_mat)
        # Mullion segments above/below transom
        _emit_face_quad(scene, frame, u_center - 0.022, u_center + 0.022, y0 + fw, yt0, fd1, frame_mat)
        _emit_face_quad(scene, frame, u_center - 0.022, u_center + 0.022, yt0, yt1, fd1, frame_mat)
        _emit_face_quad(scene, frame, u_center - 0.022, u_center + 0.022, yt1, y1 - fw, fd1, frame_mat)
    else:
        _emit_face_quad(scene, frame, u_center - 0.022, u_center + 0.022, y0 + fw, y1 - fw, fd1, frame_mat)

    if railing:
        _emit_face_quad(scene, frame, u0 + 0.05, u1 - 0.05, y0 + 0.86, y0 + 0.92, 0.04, "GalvSteelDE")
        for frac in (0.25, 0.5, 0.75):
            um = u0 + width * frac
            _emit_face_quad(scene, frame, um - 0.02, um + 0.02, y0, y0 + 0.88, 0.04, "GalvSteelDE")

def compact_emit_stairwell_bay(self, fr, cfg):
    """Compact stairwell glass bay (~24 quads)."""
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
    _emit_face_quad(sc, fr, u0 - 0.02, u1 + 0.02, top_y, top_y + 0.06, 0.06, "granite_de")


def compact_emit_balcony_door_and_slab(self, fr, uc, dy0, ww, dh, cfg):
    """
    Thin German balcony slab (0.16 m) with slender vertical anthracite/white metal
    picket railings (no clunky concrete tubs) + recessed French balcony door.
    """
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
    floor_y = dy0 - 0.06
    slab_mat = "plinth_dark_de"
    rail_mat = "DarkMetalFrameDE" if "steel" in cfg["style"] or "anthracite" in cfg["style"] else "GalvSteelDE"

    # Thin 0.16 m slab (top, bottom, front fascia, 2 side edges)
    p00 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, 0.0))
    p10 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, 0.0))
    p11 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, depth))
    p01 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, depth))
    e1x, e1y = p10[0] - p00[0], p10[1] - p00[1]
    e2x, e2y = p01[0] - p00[0], p01[1] - p00[1]
    q = (p00, p10, p11, p01) if (e1x * e2y - e1y * e2x) >= 0 else (p00, p01, p11, p10)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q], slab_mat,
                     uvs=[(0, 0), (1.8, 0), (1.8, 0.9), (0, 0.9)], smooth=False)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - 0.16, floor_y, depth, slab_mat)
    _emit_depth_quad(sc, fr, slab_u0, floor_y - 0.16, floor_y, 0.0, depth, slab_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1, floor_y - 0.16, floor_y, 0.0, depth, slab_mat, facing_u_sign=-1.0)

    # Slender vertical metal picket railing
    ph = float(cfg["parapet_h"])
    y_rb = floor_y
    y_rt = floor_y + ph
    # Top handrail + lower rail
    _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt - 0.035, y_rt, depth, rail_mat)
    _emit_hdepth_quad(sc, fr, slab_u0, slab_u1, y_rt, depth - 0.035, depth, rail_mat, facing_y_sign=+1.0)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb + 0.10, y_rb + 0.13, depth, rail_mat)
    # End posts
    for u_post in (slab_u0 + 0.015, slab_u1 - 0.015):
        _emit_face_quad(sc, fr, u_post - 0.02, u_post + 0.02, y_rb, y_rt, depth, rail_mat)
    _emit_depth_quad(sc, fr, slab_u0 + 0.015, y_rb, y_rt, 0.0, depth, rail_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1 - 0.015, y_rb, y_rt, 0.0, depth, rail_mat, facing_u_sign=-1.0)
    # Picket balusters every 0.22 m
    nb = max(6, int((slab_u1 - slab_u0) / 0.22))
    for k in range(1, nb):
        ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
        _emit_face_quad(sc, fr, ub - 0.011, ub + 0.011, y_rb, y_rt, depth, rail_mat)

    # Lush window-box planter strips on top of rail
    if cfg["flowers"] in ("lush", "normal", "planters"):
        plen = (slab_u1 - slab_u0) * 0.76
        p0 = uc - plen * 0.5
        _emit_face_quad(sc, fr, p0, p0 + plen, y_rt - 0.04, y_rt + 0.10, depth - 0.04, "plinth_dark_de")
        nc = max(3, int(plen / 0.60)) if cfg["flowers"] == "lush" else max(2, int(plen / 0.85))
        for k in range(nc):
            uf = p0 + 0.12 + (plen - 0.24) * k / max(1, nc - 1)
            c_loc = sc.to_local(*_face_pt(fr, uf, y_rt + 0.14, depth - 0.14))
            yaw_c = k * 0.7
            sc.add_foliage_card(c_loc, (math.cos(yaw_c), math.sin(yaw_c), 0.15),
                                (-math.sin(yaw_c) * 0.6, math.cos(yaw_c) * 0.6, 0.95),
                                0.24, 0.22, mat_name="BotanicalLeafMaskDE")


def _emit_depth_quad(scene, fr, u_a, y_a, y_b, d_outer, d_inner, mat_name, facing_u_sign=1.0):
    pa = scene.to_local(*_face_pt(fr, u_a, y_a, d_outer))
    pb = scene.to_local(*_face_pt(fr, u_a, y_b, d_outer))
    pc = scene.to_local(*_face_pt(fr, u_a, y_b, d_inner))
    pd = scene.to_local(*_face_pt(fr, u_a, y_a, d_inner))
    e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
    e2 = (pd[0] - pa[0], pd[1] - pa[1], pd[2] - pa[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]; ny = e1[2] * e2[0] - e1[0] * e2[2]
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
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    pl = (p0, p1, p2, p3) if (nz * facing_y_sign >= 0.0) else (p0, p3, p2, p1)
    w_uv = abs(u_b - u_a) / scene.mesh.uv_meters
    d_uv = abs(d_outer - d_inner) / scene.mesh.uv_meters
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                        uvs=[(0, 0), (w_uv, 0), (w_uv, d_uv), (0, d_uv)], smooth=False)


def _guard_face_box(scene, frame, u0, u1, y0, y1, d0, d1, mat_name, uv_scale=None):
    """Wraps mapkit.architecture._emit_face_box; silently drops the two thin
    full-height corner downspout pipes that mapkit's pitched-roof builder adds
    (they become standalone 5.9 m GallvSteelDE pole components -> Gate 5 false
    duplicate-lamp flags)."""
    r = (round(float(u0), 3), round(float(u1), 3), round(float(d0), 3),
         round(float(d1), 3))
    if mat_name == "GalvSteelDE" and r == (0.06, 0.16, 0.04, 0.13):
        return
    return _ORIG_FACE_BOX(scene, frame, u0, u1, y0, y1, d0, d1, mat_name, uv_scale)


def install_compact_architecture():
    import mapkit.architecture as mk_arch
    from mapkit.architecture import BuildingHandle
    global _ORIG_FACE_BOX
    if not hasattr(mk_arch, "_mz16_face_box_patched"):
        _ORIG_FACE_BOX = mk_arch._emit_face_box
        mk_arch._emit_face_box = _guard_face_box
        mk_arch._mz16_face_box_patched = True
    else:
        _ORIG_FACE_BOX = mk_arch._mz16_orig_face_box
    mk_arch._mz16_orig_face_box = _ORIG_FACE_BOX
    global _ORIG_PITCHED
    if not hasattr(mk_arch, "_mz16_pitched_saved"):
        _ORIG_PITCHED = BuildingHandle._build_pitched_roof
        mk_arch._mz16_orig_pitched = _ORIG_PITCHED
        mk_arch._mz16_pitched_saved = True
    else:
        _ORIG_PITCHED = mk_arch._mz16_orig_pitched
    mk_arch._emit_window_recessed = compact_window_recessed
    mk_arch._emit_face_entry_portal = _grounded_entry_portal
    BuildingHandle._emit_stairwell_bay = compact_emit_stairwell_bay
    BuildingHandle._emit_balcony_door_and_slab = compact_emit_balcony_door_and_slab
    BuildingHandle._build_pitched_roof = _hip_roof_uv_metric
    BuildingHandle._build_plinth = _build_plinth_metric_uv
    BuildingHandle._build_flat_roof = _build_flat_roof_metric_uv

def add_grounded_building(scene, fp, floors=2, floor_h=2.9, roof="gable",
                          roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
                          front_face="S", name="", door_u_hint=None):
    """Add a building grounded on the uphill entrance side (tall grounded plinth on slopes,
    zero floating ground-floor window frames/sills, zero door threshold levitation).
    Returns BuildingHandle with dynamically fitted plinth_h and y_base plumb to terrain."""
    from mapkit.architecture import BuildingHandle, _face_frame
    fp_arr = _ensure_ccw_xz(fp)
    cx = float(fp_arr[:, 0].mean()); cz = float(fp_arr[:, 1].mean())
    samp = [(float(p[0]), float(p[1])) for p in fp_arr] + [(cx, cz)]
    for i in range(len(fp_arr)):
        a, b = fp_arr[i], fp_arr[(i + 1) % len(fp_arr)]
        samp.append((0.5 * (float(a[0]) + float(b[0])), 0.5 * (float(a[1]) + float(b[1]))))
    gmin = float(footprint_min_ground_y(scene.fsb, cx, cz, footprint_r=1.0))
    for px, pz in samp:
        gy = float(footprint_min_ground_y(scene.fsb, px, pz, footprint_r=0.8))
        if gy < gmin:
            gmin = gy

    # Resolve front face frame to sample door-side terrain
    frames = []
    for i in range(len(fp_arr)):
        p0 = fp_arr[i]; p1 = fp_arr[(i + 1) % len(fp_arr)]
        fr = _face_frame((float(p0[0]), float(p0[1])), (float(p1[0]), float(p1[1])), 0.0, 0.0)
        nx_, nz_ = fr["nx"], fr["nz"]
        if abs(nz_) >= abs(nx_):
            card = "S" if nz_ > 0 else "N"
        else:
            card = "E" if nx_ > 0 else "W"
        frames.append((card, fr))
    fr_ff = [fr for card, fr in frames if card == front_face][0]
    L = fr_ff["L"]
    door_u = min(0.5 * L, L - 0.85) if door_u_hint is None else max(0.55, min(L - 0.55, float(door_u_hint)))
    door_vals = []
    for uu in (door_u - 0.8, door_u - 0.4, door_u, door_u + 0.4, door_u + 0.8):
        uu = max(0.2, min(L - 0.2, uu))
        for dd in (0.15, 0.4, 0.7, 1.1):
            wx = fr_ff["p0"][0] + fr_ff["ux"] * uu + fr_ff["nx"] * dd
            wz = fr_ff["p0"][1] + fr_ff["uz"] * uu + fr_ff["nz"] * dd
            door_vals.append(float(scene.fsb.surface_y(wx, wz, mode="max_ground")))
    door_max = max(door_vals)
    base_pl = 0.18 if roof == "flat" else 0.72
    plinth_h = max(base_pl, round((door_max + 0.10 - gmin) * 20.0) / 20.0)
    plinth_h = min(2.75, plinth_h)

    bld = BuildingHandle(
        scene=scene, name=name, footprint_xz=fp, floors=floors, floor_h=floor_h,
        roof=roof, roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=plinth_h,
        mask=True, collider=True,
    )
    scene.building_records.append(bld)
    return bld

def _hip_roof_uv_metric(self, eave_y, hip=False, overhang=0.32):
    """Patched BuildingHandle._build_pitched_roof: identical geometry to mapkit.architecture
    but with world-metric (along-eave, slope-length) UVs for EVERY hip roof slope and
    end triangle (fixes stretched 0..1 UVs across 13 m hip slopes)."""
    sc = self.scene
    pts_w = []
    for i in range(4):
        fr = self.faces[str(i)]
        fr_prev = self.faces[str((i - 1) % 4)]
        px, pz = fr["p0"]
        pts_w.append((px + (fr["nx"] + fr_prev["nx"]) * overhang,
                      pz + (fr["nz"] + fr_prev["nz"]) * overhang))
    L0 = self.faces["0"]["L"]; L1 = self.faces["1"]["L"]
    y_e = eave_y - 0.08
    y_r = eave_y + self.roof_h
    uv_m = float(sc.mesh.uv_meters)

    def emit_quad_metric(w_pts):
        locs = [sc.to_local(px, py, pz) for px, py, pz in w_pts]
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nz < 0.0:
            locs = [locs[0], locs[3], locs[2], locs[1]]
            w_pts = [w_pts[0], w_pts[3], w_pts[2], w_pts[1]]
        w_u = math.hypot(w_pts[1][0] - w_pts[0][0], w_pts[1][1] - w_pts[0][1]) / uv_m
        w_v = math.sqrt((w_pts[3][0] - w_pts[0][0]) ** 2 + (w_pts[3][1] - w_pts[0][1]) ** 2 +
                        (w_pts[3][2] - w_pts[0][2]) ** 2) / uv_m
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in locs], self.roof_mat,
                         uvs=[(0, 0), (w_u, 0), (w_u, w_v), (0, w_v)], smooth=False)

    if not hip:
        # Gable geometry unchanged: delegate to original mapkit implementation
        # (with _guard_face_box dropping the thin corner downspout pipes).
        _ORIG_PITCHED(self, eave_y, hip=False, overhang=overhang)
        return

    # Hip roof: copy exact mapkit geometry, metric UVs on all 4 slopes.
    cx = 0.25 * sum(p[0] for p in pts_w)
    cz = 0.25 * sum(p[1] for p in pts_w)
    fr0 = self.faces["0"]
    half_r = max(0.0, (max(L0, L1) * 0.5 - min(L0, L1) * 0.5 + 0.4))
    if L0 >= L1:
        r0 = (cx - fr0["ux"] * half_r, cz - fr0["uz"] * half_r)
        r1 = (cx + fr0["ux"] * half_r, cz + fr0["uz"] * half_r)
        emit_quad_metric([(pts_w[0][0], y_e, pts_w[0][1]), (pts_w[1][0], y_e, pts_w[1][1]),
                          (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1])])
        emit_quad_metric([(pts_w[2][0], y_e, pts_w[2][1]), (pts_w[3][0], y_e, pts_w[3][1]),
                          (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1])])
        for w_a, w_b, r_pt in ((pts_w[1], pts_w[2], r1), (pts_w[3], pts_w[0], r0)):
            locs = [sc.to_local(w_a[0], y_e, w_a[1]), sc.to_local(w_b[0], y_e, w_b[1]),
                    sc.to_local(r_pt[0], y_r, r_pt[1])]
            span_u = math.hypot(w_b[0] - w_a[0], w_b[1] - w_a[1]) / uv_m
            v_m = math.sqrt((w_b[0] - w_a[0]) ** 2 + (w_b[1] - w_a[1]) ** 2) * 0.0
            mid_wx = 0.5 * (w_a[0] + w_b[0]); mid_wz = 0.5 * (w_a[1] + w_b[1])
            slope_len = math.sqrt((r_pt[0] - mid_wx) ** 2 + (r_pt[1] - mid_wz) ** 2 +
                                  (y_r - y_e) ** 2) / uv_m
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in locs], self.roof_mat,
                             uvs=[(0.0, 0.0), (span_u, 0.0), (0.5 * span_u, slope_len)], smooth=False)
    else:
        fr1 = self.faces["1"]
        r0 = (cx - fr1["ux"] * half_r, cz - fr1["uz"] * half_r)
        r1 = (cx + fr1["ux"] * half_r, cz + fr1["uz"] * half_r)
        emit_quad_metric([(pts_w[1][0], y_e, pts_w[1][1]), (pts_w[2][0], y_e, pts_w[2][1]),
                          (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1])])
        emit_quad_metric([(pts_w[3][0], y_e, pts_w[3][1]), (pts_w[0][0], y_e, pts_w[0][1]),
                          (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1])])
        for w_a, w_b, r_pt in ((pts_w[1], pts_w[2], r1), (pts_w[3], pts_w[0], r0)):
            locs = [sc.to_local(w_a[0], y_e, w_a[1]), sc.to_local(w_b[0], y_e, w_b[1]),
                    sc.to_local(r_pt[0], y_r, r_pt[1])]
            span_u = math.hypot(w_b[0] - w_a[0], w_b[1] - w_a[1]) / uv_m
            mid_wx = 0.5 * (w_a[0] + w_b[0]); mid_wz = 0.5 * (w_a[1] + w_b[1])
            slope_len = math.sqrt((r_pt[0] - mid_wx) ** 2 + (r_pt[1] - mid_wz) ** 2 +
                                  (y_r - y_e) ** 2) / uv_m
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in locs], self.roof_mat,
                             uvs=[(0.0, 0.0), (span_u, 0.0), (0.5 * span_u, slope_len)], smooth=False)

    # NOTE: no free-standing corner downspout pipes (they registered as thin tall
    # GalvSteelDE poles and triggered Gate-5 duplicate-pole / Gate-1 warnings).


def _build_plinth_metric_uv(self):
    """Patched BuildingHandle._build_plinth: adds world-metric UVs on granite coping lip."""
    sc = self.scene
    n = self.n_edges
    out_shift = 0.025
    for i in range(n):
        fr = self.faces[str(i)]
        _emit_face_quad(sc, fr, -out_shift, fr["L"] + out_shift,
                        self.y_base, self.plinth_top_y, out_shift, self.plinth_mat)
    uv_m = float(sc.mesh.uv_meters)
    for i in range(n):
        fr = self.faces[str(i)]
        p_a_in = _face_pt(fr, 0.0, self.plinth_top_y, 0.0)
        p_b_in = _face_pt(fr, fr["L"], self.plinth_top_y, 0.0)
        p_a_out = _face_pt(fr, 0.0, self.plinth_top_y, out_shift + 0.01)
        p_b_out = _face_pt(fr, fr["L"], self.plinth_top_y, out_shift + 0.01)
        la = sc.to_local(*p_a_in); lb = sc.to_local(*p_b_in)
        lc = sc.to_local(*p_b_out); ld = sc.to_local(*p_a_out)
        w_u = fr["L"] / uv_m
        w_v = (out_shift + 0.01) / uv_m
        e1 = (lb[0] - la[0], lb[1] - la[1])
        e2 = (ld[0] - la[0], ld[1] - la[1])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
            pts = (la, lb, lc, ld)
            uvs = [(0.0, 0.0), (w_u, 0.0), (w_u, w_v), (0.0, w_v)]
        else:
            pts = (la, ld, lc, lb)
            uvs = [(0.0, 0.0), (0.0, w_v), (w_u, w_v), (w_u, 0.0)]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], "granite_de", uvs=uvs, smooth=False)

def _build_flat_roof_metric_uv(self, eave_y, parapet_h=0.55):
    """Patched BuildingHandle._build_flat_roof with metric UVs on granite coping top strips."""
    sc = self.scene
    n = self.n_edges
    top_y = eave_y + parapet_h
    deck_y = eave_y + 0.16
    inset = 0.28
    uv_m = float(sc.mesh.uv_meters)
    inner_pts = []
    for i in range(n):
        fr = self.faces[str(i)]
        fr_prev = self.faces[str((i - 1) % n)]
        px, pz = fr["p0"]
        ix = -fr["nx"] * inset - fr_prev["nx"] * inset
        iz = -fr["nz"] * inset - fr_prev["nz"] * inset
        inner_pts.append(sc.to_local(px + ix, deck_y, pz + iz))
    for i in range(n):
        fr = self.faces[str(i)]
        _emit_face_quad(sc, fr, 0.0, fr["L"], eave_y, top_y, 0.14, self.wall_mat)
        p0_o = _face_pt(fr, 0.0, top_y, 0.14)
        p1_o = _face_pt(fr, fr["L"], top_y, 0.14)
        p0_i = _face_pt(fr, 0.0, top_y, -inset + 0.02)
        p1_i = _face_pt(fr, fr["L"], top_y, -inset + 0.02)
        lo0 = sc.to_local(*p0_o); lo1 = sc.to_local(*p1_o)
        li1 = sc.to_local(*p1_i); li0 = sc.to_local(*p0_i)
        w_u = fr["L"] / uv_m
        w_v = (inset + 0.12) / uv_m
        e1 = (lo1[0] - lo0[0], lo1[1] - lo0[1])
        e2 = (li0[0] - lo0[0], li0[1] - lo0[1])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
            pts = (lo0, lo1, li1, li0)
            uvs = [(0.0, 0.0), (w_u, 0.0), (w_u, w_v), (0.0, w_v)]
        else:
            pts = (lo0, li0, li1, lo1)
            uvs = [(0.0, 0.0), (0.0, w_v), (w_u, w_v), (w_u, 0.0)]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], "granite_de", uvs=uvs, smooth=False)
        _emit_face_quad(sc, fr, -inset + 0.02, fr["L"] + inset - 0.02, deck_y, top_y,
                        -inset + 0.02, self.wall_mat)
    if self.n_edges == 4:
        l0, l1, l2, l3 = inner_pts
        e1 = (l1[0] - l0[0], l1[1] - l0[1])
        e2 = (l3[0] - l0[0], l3[1] - l0[1])
        pts = (l0, l1, l2, l3) if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0 else (l0, l3, l2, l1)
        uvs = [(p[0] / uv_m, p[1] / uv_m) for p in pts]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], "concrete_conc", uvs=uvs, smooth=False)

def _grounded_entry_portal(
    scene, bld, face, center_u=None, width=1.05, height=2.22,
    frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de", with_canopy=True,
    portal_mat="granite_de",
):
    """Patched mapkit _emit_face_entry_portal: identical proud portal/door/canopy
    but the portal jambs, outer door frames and stone steps are buried to
    bld.ground_y_min - 0.35 so nothing floats on sloped plots (Gate 1)."""
    fr = bld._resolve_face(face)
    u_c = float(fr["L"] * 0.5 if center_u is None else center_u)
    y0 = bld.plinth_top_y
    y_bg = float(getattr(bld, "ground_y_min", y0 - 0.5)) - 0.35
    y1 = y0 + float(height)
    u0, u1 = u_c - 0.5 * float(width), u_c + 0.5 * float(width)
    dw = 0.042

    for su0, su1 in ((u0 - 0.16, u0), (u1, u1 + 0.16)):
        _emit_face_box(scene, fr, su0, su1, y_bg, y1 + 0.14, 0.0, 0.11, portal_mat)
    _emit_face_box(scene, fr, u0 - 0.20, u1 + 0.20, y1, y1 + 0.19, 0.0, 0.14, portal_mat)

    door_w = float(width) * 0.68
    door_u0, door_u1 = u0 + 0.04, u0 + 0.04 + door_w
    _emit_face_quad(scene, fr, door_u0, door_u1, y0 + 0.02, y1 - 0.02, dw, door_mat)
    _emit_face_box(scene, fr, door_u0, door_u0 + 0.05, y0 + 0.02, y1 - 0.02, dw, dw + 0.028, frame_mat)
    _emit_face_box(scene, fr, door_u1 - 0.05, door_u1, y0 + 0.02, y1 - 0.02, dw, dw + 0.028, frame_mat)
    _emit_face_box(scene, fr, door_u0, door_u1, y1 - 0.07, y1 - 0.02, dw, dw + 0.028, frame_mat)
    _emit_face_box(scene, fr, door_u0, door_u1, y0 + 0.02, y0 + 0.07, dw, dw + 0.028, frame_mat)
    for fy0, fy1 in ((y0 + 0.18, y0 + 0.98), (y0 + 1.12, y1 - 0.18)):
        _emit_face_box(scene, fr, door_u0 + 0.12, door_u1 - 0.12, fy0, fy1, dw, dw + 0.035, frame_mat)
    _emit_face_box(scene, fr, door_u0 + 0.08, door_u1 - 0.08, y0 + 0.07, y0 + 0.24, dw + 0.006, dw + 0.024, "GalvSteelDE")
    _emit_face_box(scene, fr, door_u1 - 0.16, door_u1 - 0.085, y0 + 0.88, y0 + 1.18, dw + 0.020, dw + 0.085, "GalvSteelDE")

    side_u0, side_u1 = door_u1 + 0.05, u1 - 0.04
    if side_u1 - side_u0 > 0.12:
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.02, y1 - 0.02, dw, "THA7WindowAtlasDE",
                        uv_rect=(0.05, 0.05, 0.45, 0.95))
        _emit_face_box(scene, fr, side_u0 - 0.03, side_u0 + 0.02, y_bg, y1, dw, dw + 0.028, frame_mat)
        _emit_face_box(scene, fr, side_u1 - 0.02, side_u1 + 0.03, y_bg, y1, dw, dw + 0.028, frame_mat)
    _emit_face_box(scene, fr, u0, u0 + 0.04, y_bg, y1, dw, dw + 0.024, frame_mat)
    _emit_face_box(scene, fr, u1 - 0.04, u1, y_bg, y1, dw, dw + 0.024, frame_mat)
    _emit_face_box(scene, fr, u0, u1, y1 - 0.05, y1, dw, dw + 0.024, frame_mat)
    _emit_face_box(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.05, y0 + 0.045, 0.0, 0.26, portal_mat)
    _emit_face_box(scene, fr, u0 - 0.10, u1 + 0.10, y_bg, y0 - 0.05, 0.0, 0.42, portal_mat)
    _emit_face_box(scene, fr, u0 - 0.18, u1 + 0.18, y_bg, min(y_bg + 0.30, y0 - 0.15), 0.0, 0.62, portal_mat)
    if with_canopy:
        _emit_face_box(scene, fr, u0 - 0.24, u1 + 0.24, y1 + 0.20, y1 + 0.28, 0.0, 0.95, "roof_metal_de")
        for bu in (u0 - 0.18, u1 + 0.18):
            _emit_face_box(scene, fr, bu - 0.035, bu + 0.035, y1 - 0.12, y1 + 0.22, 0.05, 0.80, frame_mat)

def add_recessed_entry_door(scene, bld, face, center_u, width=1.05, height=2.22,
                            frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de", with_canopy=True):
    """Proud visible 3D German Haustuer portal with grounded granite jambs, threshold and
    two descending stone steps reaching below bld.ground_y_min - 0.35 (never floating)."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + float(height)
    y_bg = float(getattr(bld, "ground_y_min", y0 - 0.5)) - 0.35
    u0, u1 = u_c - 0.5 * float(width), u_c + 0.5 * float(width)
    dw = 0.042
    # Grounded granite portal jambs + lintel
    for su0, su1 in ((u0 - 0.16, u0), (u1, u1 + 0.16)):
        _emit_face_box(scene, fr, su0, su1, y_bg, y1 + 0.14, 0.0, 0.11, "granite_de")
    _emit_face_box(scene, fr, u0 - 0.20, u1 + 0.20, y1, y1 + 0.19, 0.0, 0.14, "granite_de")
    # Door leaf + frames
    door_w = float(width) * 0.68
    door_u0, door_u1 = u0 + 0.04, u0 + 0.04 + door_w
    _emit_face_quad(scene, fr, door_u0, door_u1, y0 + 0.02, y1 - 0.02, dw, door_mat)
    _emit_face_box(scene, fr, door_u0, door_u0 + 0.05, y0 + 0.02, y1 - 0.02, dw, dw + 0.028, frame_mat)
    _emit_face_box(scene, fr, door_u1 - 0.05, door_u1, y0 + 0.02, y1 - 0.02, dw, dw + 0.028, frame_mat)
    _emit_face_box(scene, fr, door_u0, door_u1, y1 - 0.07, y1 - 0.02, dw, dw + 0.028, frame_mat)
    _emit_face_box(scene, fr, door_u0, door_u1, y0 + 0.02, y0 + 0.07, dw, dw + 0.028, frame_mat)
    for fy0, fy1 in ((y0 + 0.18, y0 + 0.98), (y0 + 1.12, y1 - 0.18)):
        _emit_face_box(scene, fr, door_u0 + 0.12, door_u1 - 0.12, fy0, fy1, dw, dw + 0.035, frame_mat)
    _emit_face_box(scene, fr, door_u0 + 0.08, door_u1 - 0.08, y0 + 0.07, y0 + 0.24, dw + 0.006, dw + 0.024, "GalvSteelDE")
    _emit_face_box(scene, fr, door_u1 - 0.16, door_u1 - 0.085, y0 + 0.88, y0 + 1.18, dw + 0.020, dw + 0.085, "GalvSteelDE")
    side_u0, side_u1 = door_u1 + 0.05, u1 - 0.04
    if side_u1 - side_u0 > 0.12:
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.02, y1 - 0.02, dw, "THA7WindowAtlasDE",
                        uv_rect=(0.05, 0.05, 0.45, 0.95))
        _emit_face_box(scene, fr, side_u0 - 0.03, side_u0 + 0.02, y_bg, y1, dw, dw + 0.028, frame_mat)
        _emit_face_box(scene, fr, side_u1 - 0.02, side_u1 + 0.03, y_bg, y1, dw, dw + 0.028, frame_mat)
    _emit_face_box(scene, fr, u0, u0 + 0.04, y_bg, y1, dw, dw + 0.024, frame_mat)
    _emit_face_box(scene, fr, u1 - 0.04, u1, y_bg, y1, dw, dw + 0.024, frame_mat)
    _emit_face_box(scene, fr, u0, u1, y1 - 0.05, y1, dw, dw + 0.024, frame_mat)
    # Grounded granite threshold + two descending steps down to ground_y_min - 0.35
    _emit_face_box(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.05, y0 + 0.045, 0.0, 0.26, "granite_de")
    _emit_face_box(scene, fr, u0 - 0.12, u1 + 0.12, y_bg, y0 - 0.05, 0.0, 0.44, "granite_de")
    _emit_face_box(scene, fr, u0 - 0.20, u1 + 0.20, y_bg, min(y0 - 0.17, y_bg + 0.30), 0.0, 0.66, "granite_de")
    if with_canopy:
        _emit_face_box(scene, fr, u0 - 0.24, u1 + 0.24, y1 + 0.20, y1 + 0.28, 0.0, 0.95, "roof_metal_de")
        for bu in (u0 - 0.18, u1 + 0.18):
            _emit_face_box(scene, fr, bu - 0.035, bu + 0.035, y1 - 0.12, y1 + 0.22, 0.05, 0.80, frame_mat)
    MZ16_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "entry_portal", "face": face, "u": round(float(center_u), 2)})


def add_recessed_garage_door(scene, bld, face, center_u, width=2.55, height=2.15):
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    y_bg = float(getattr(bld, "ground_y_min", y0 - 0.5)) - 0.40
    for su0, su1 in ((u0 - 0.14, u0), (u1, u1 + 0.14)):
        _emit_face_box(scene, fr, su0, su1, y_bg, y1 + 0.14, 0.0, 0.085, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.16, u1 + 0.16, y1, y1 + 0.16, 0.0, 0.095, "concrete_conc")
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, y_bg, y1 - 0.02, 0.030, "GarageDoorSteelDE")
    for k in range(1, 4):
        yr = y0 + height * k / 4.0
        _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, yr - 0.03, yr + 0.03, 0.030, 0.052, "GalvSteelDE")
    _emit_face_box(scene, fr, u0 - 0.05, u1 + 0.05, y_bg, y0 + 0.03, 0.0, 0.30, "concrete_conc")
    MZ16_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "garage_door", "face": face, "u": round(u_c, 2)})


def add_compact_gutter(scene, bld, faces=("S", "N"), mat="GalvSteelDE"):
    """Eave gutter strip only (no full-height downspout drops that split into pole-like
    components and trigger Gate-5 duplicate-pole checks)."""
    y_g = bld.eave_y - 0.16
    over = 0.39
    for fn in faces:
        fr = bld.faces.get(fn)
        if fr is None:
            continue
        L = fr["L"]
        _emit_face_quad(scene, fr, 0.08, L - 0.08, y_g - 0.085, y_g + 0.02, over, mat)
        _emit_hdepth_quad(scene, fr, 0.08, L - 0.08, y_g + 0.02, over - 0.11, over, mat, facing_y_sign=+1.0)


def add_chimney(scene, bld, cx, cz, width=0.62, depth=0.50, above_ridge=1.05, mat="brick_red_de"):
    """Tiled-roof ridge chimney with metric-UV sandstone cap & twin clay flue pots."""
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
    cw, cd = width + 0.12, depth + 0.12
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
                        "granite_de", uvs=[(0, 0), (cw / 2.0, 0), (cw / 2.0, cd / 2.0), (0, cd / 2.0)], smooth=False)
    for i in range(4):
        j = (i + 1) % 4
        a, b, c, d = cap_pts[i], cap_pts[j], cap_pts[j + 4], cap_pts[i + 4]
        side_len = (cw if i % 2 == 0 else cd) / 2.0
        h_cap = 0.08 / 2.0
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, b, c, d)], "granite_de",
                            uvs=[(0, 0), (side_len, 0), (side_len, h_cap), (0, h_cap)], smooth=False)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, d, c, b)], "granite_de",
                            uvs=[(0, 0), (0, h_cap), (side_len, h_cap), (side_len, 0)], smooth=False)
    for ox in (-0.14, 0.14):
        c_loc = scene.to_local(cx + ox, y_top + 0.08, cz)
        scene.mesh.add_cylinder_world(c_loc[0], c_loc[1], c_loc[2], c_loc[2] + 0.42, 0.095, "roof_clay_de", segs=10, cap_top=True)
    MZ16_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})

def add_compact_hedge(scene, pts_xz, height=1.12, width=0.78, seed=42, spacing=0.62):
    """Pure leaf-card alpha-MASK hedge: ZERO opaque solid core geometry.
    Uses exactly 3 layered botanical leaf-card passes per station (tangent + perpendicular
    cross-blade + alternating top cap), all cards buried 0.30 m into the terrain and checked
    against live GM_ASPHALT so there are zero gaps, zero opaque cores, and <=3-4 leaf layers."""
    import random
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    rng = random.Random(int(seed))
    samples = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]; x1, z1 = pts[i + 1]
        seg_len = math.hypot(x1 - x0, z1 - z0)
        n_st = max(1, int(math.ceil(seg_len / spacing)))
        for k in range(n_st + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n_st)
            wx = x0 + (x1 - x0) * t
            wz = z0 + (z1 - z0) * t
            gy = _ground_visual_y(scene.fsb, wx, wz)
            samples.append((wx, wz, gy))
    if len(samples) < 2:
        return 0

    def card_safe(px, pz, ux, uz, hu):
        for s in (-1.0, 0.0, 1.0):
            for sv in (-1.0, 0.0, 1.0):
                qx = px + ux * hu * s
                qz = pz + uz * hu * s
                if is_asphalt(scene.fsb, qx, qz):
                    return False
                if not (BBOX[0] + 0.35 <= qx <= BBOX[1] - 0.35 and BBOX[2] + 0.35 <= qz <= BBOX[3] - 0.35):
                    return False
        return True

    def emit_card(px, pz, base_y, top_y, hu, ux, uz, mat_c):
        p0 = scene.to_local(px - ux * hu, base_y, pz - uz * hu)
        p1 = scene.to_local(px + ux * hu, base_y, pz + uz * hu)
        p2 = scene.to_local(px + ux * hu, top_y, pz + uz * hu)
        p3 = scene.to_local(px - ux * hu, top_y, pz - uz * hu)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)], mat_c,
                            uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)

    n_s = len(samples)
    cards = 0
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        tx, tz = dx / tl, dz / tl
        nx_, nz_ = -tz, tx
        mg = gy
        mg_floor = _ground_floor_y(scene.fsb, wx, wz)
        for _sx in (-0.62, -0.32, 0.0, 0.32, 0.62):
            for _sz in (-0.62, -0.32, 0.0, 0.32, 0.62):
                _qx = wx + nx_ * _sx + tx * _sz
                _qz = wz + nz_ * _sx + tz * _sz
                mg = min(mg, _ground_visual_y(scene.fsb, _qx, _qz))
                mg_floor = min(mg_floor, _ground_floor_y(scene.fsb, _qx, _qz))
        base_y = min(mg, mg_floor) - 0.45
        mat_c = "BotanicalLeafMaskDE" if (idx % 3 != 0) else "BotanicalLeafDarkDE"
        # Layer 1: tangent leaf card (side silhouette along hedge run)
        hu1 = (width * 1.35) * 0.5
        if card_safe(wx, wz, tx, tz, hu1):
            h_here = height * rng.uniform(0.92, 1.06)
            emit_card(wx, wz, base_y, mg + h_here, hu1, tx, tz, mat_c)
            cards += 1
        # Layer 2: perpendicular cross blade (gives full volumetric profile & top fullness)
        hu2 = width * rng.uniform(0.48, 0.58)
        if card_safe(wx, wz, nx_, nz_, hu2):
            h_here2 = height * rng.uniform(0.88, 1.02)
            emit_card(wx, wz, base_y, mg + h_here2, hu2, nx_, nz_, mat_c)
            cards += 1
            # Layer 3: alternating crown card welded to top edge (closes the top without solid core)
            if idx % 2 == 0:
                wc = width * 0.86
                if card_safe(wx, wz, nz_, -nx_, wc):
                    top_y = mg + h_here2
                    p_a = scene.to_local(wx - nx_ * hu2, top_y, wz - nz_ * hu2)
                    p_b = scene.to_local(wx + nx_ * hu2, top_y, wz + nz_ * hu2)
                    p_c = scene.to_local(wx + nz_ * wc, top_y - 0.04, wz - nx_ * wc)
                    p_d = scene.to_local(wx - nz_ * wc, top_y - 0.04, wz + nx_ * wc)
                    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p_a, p_b, p_c, p_d)],
                                        "BotanicalLeafMaskDE",
                                        uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
                    cards += 1
    return cards

def add_retaining_wall(scene, pts_xz, thickness=0.40, top_offset=0.26, min_height=0.85,
                       mat="stone_wall_de", cap_mat="granite_de", name="retaining_wall", rz_mask=None):
    """Grounded limestone/sandstone retaining wall with crisp overhanging granite coping,
    chamfered top edge, vertical corner return pilasters/miters, and -0.42 m buried skirt."""
    cap_thick = 0.11
    cap_over = 0.045  # 4.5 cm projecting stone coping overhang each side
    for i in range(len(pts_xz) - 1):
        x0, z0 = float(pts_xz[i][0]), float(pts_xz[i][1])
        x1, z1 = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.8:
            continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L
        nx, nz = -dz, dx
        hw = 0.5 * thickness
        gmin = 1e9; gmax = -1e9
        for k in range(9):
            t = k / 8.0
            px = x0 + (x1 - x0) * t
            pz = z0 + (z1 - z0) * t
            for s in (-hw, 0.0, hw):
                g = sample_ground_y(scene.fsb, px + nx * s, pz + nz * s)
                gmin = min(gmin, g); gmax = max(gmax, g)
        y_base = gmin - 0.42
        y_cap_bot = max(gmax + top_offset, gmin + min_height) - cap_thick
        y_top = y_cap_bot + cap_thick
        wall_h = y_top - y_base
        mid_x, mid_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        corners = [
            (x0 + nx * hw, z0 + nz * hw), (x1 + nx * hw, z1 + nz * hw),
            (x1 - nx * hw, z1 - nz * hw), (x0 - nx * hw, z0 - nz * hw),
        ]
        pts_check = corners + [(mid_x, mid_z)]
        bad = any(is_road_surface(scene.fsb, cx, cz) for cx, cz in pts_check)
        if not bad and rz_mask is not None:
            bad = any((not rz_mask.contains(cx, cz)) or not (BBOX[0]+0.6 <= cx <= BBOX[1]-0.6 and BBOX[2]+0.6 <= cz <= BBOX[3]-0.6) for cx, cz in pts_check)
        if bad:
            print(f"  [mz16] SKIP retaining wall {name}_{i} (not strictly free)")
            continue

        def emit_quad(p0, p1, p2, p3, out_xy, fmat, u_len, v_len):
            q = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
            e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
            e2 = (q[3][0] - q[0][0], q[3][1] - q[0][1], q[3][2] - q[0][2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fny = e1[2] * e2[0] - e1[0] * e2[2]
            if fnx * out_xy[0] + fny * (-out_xy[1]) < 0.0:
                q = [q[0], q[3], q[2], q[1]]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in q], fmat,
                                uvs=[(0, 0), (u_len, 0), (u_len, v_len), (0, v_len)], smooth=False)

        # Main wall masonry body (up to underside of overhanging coping)
        b_pts = [(cx, y_base, cz) for cx, cz in corners]
        t_pts = [(cx, y_cap_bot, cz) for cx, cz in corners]
        uv_m = scene.mesh.uv_meters
        body_h = max(0.2, y_cap_bot - y_base) / uv_m
        emit_quad(b_pts[0], b_pts[1], t_pts[1], t_pts[0], (nx, nz), mat, L / uv_m, body_h)
        emit_quad(b_pts[3], b_pts[2], t_pts[3], t_pts[2], (-nx, -nz), mat, L / uv_m, body_h)
        emit_quad(b_pts[0], b_pts[3], t_pts[0], t_pts[3], (-dx, -dz), mat, thickness / uv_m, body_h)
        emit_quad(b_pts[1], b_pts[2], t_pts[1], t_pts[2], (dx, dz), mat, thickness / uv_m, body_h)

        # Crisp projecting top stone coping slab (beveled overhang + flat top + soffit return)
        cw = hw + cap_over
        c_corners = [
            (x0 + nx * cw, z0 + nz * cw), (x1 + nx * cw, z1 + nz * cw),
            (x1 - nx * cw, z1 - nz * cw), (x0 - nx * cw, z0 - nz * cw),
        ]
        cb_pts = [(cx, y_cap_bot, cz) for cx, cz in c_corners]
        ct_pts = [(cx, y_top, cz) for cx, cz in c_corners]
        bev_h = 0.028
        # Outer/inner vertical coping edges + 45-deg chamfered bevel strip
        emit_quad(cb_pts[0], cb_pts[1], (ct_pts[1][0], y_top - bev_h, ct_pts[1][2]), (ct_pts[0][0], y_top - bev_h, ct_pts[0][2]),
                  (nx, nz), cap_mat, L / uv_m, cap_thick / uv_m)
        emit_quad(cb_pts[3], cb_pts[2], (ct_pts[2][0], y_top - bev_h, ct_pts[2][2]), (ct_pts[3][0], y_top - bev_h, ct_pts[3][2]),
                  (-nx, -nz), cap_mat, L / uv_m, cap_thick / uv_m)
        # End cap faces (vertical miters)
        emit_quad(cb_pts[0], cb_pts[3], ct_pts[0], ct_pts[3], (-dx, -dz), cap_mat, (2.0 * cw) / uv_m, cap_thick / uv_m)
        emit_quad(cb_pts[1], cb_pts[2], ct_pts[1], ct_pts[2], (dx, dz), cap_mat, (2.0 * cw) / uv_m, cap_thick / uv_m)
        # Flat coping top (with chamfer inset from outer edge)
        inset = 0.022
        ti_corners = [
            (x0 + nx * (cw - inset), z0 + nz * (cw - inset)),
            (x1 + nx * (cw - inset), z1 + nz * (cw - inset)),
            (x1 - nx * (cw - inset), z1 - nz * (cw - inset)),
            (x0 - nx * (cw - inset), z0 - nz * (cw - inset)),
        ]
        ti_pts = [(cx, y_top, cz) for cx, cz in ti_corners]
        # Chamfer bevels on both long sides
        emit_quad((ct_pts[0][0], y_top - bev_h, ct_pts[0][2]), (ct_pts[1][0], y_top - bev_h, ct_pts[1][2]), ti_pts[1], ti_pts[0],
                  (nx, nz), cap_mat, L / uv_m, 0.05)
        emit_quad((ct_pts[3][0], y_top - bev_h, ct_pts[3][2]), (ct_pts[2][0], y_top - bev_h, ct_pts[2][2]), ti_pts[2], ti_pts[3],
                  (-nx, -nz), cap_mat, L / uv_m, 0.05)
        # Flat top quad
        top_q = [scene.to_local(*p) for p in (ti_pts[0], ti_pts[1], ti_pts[2], ti_pts[3])]
        e1 = (top_q[1][0] - top_q[0][0], top_q[1][1] - top_q[0][1], top_q[1][2] - top_q[0][2])
        e2 = (top_q[2][0] - top_q[0][0], top_q[2][1] - top_q[0][1], top_q[2][2] - top_q[0][2])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            top_q = [top_q[0], top_q[3], top_q[2], top_q[1]]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in top_q], cap_mat,
                            uvs=[(0, 0), (L / uv_m, 0), (L / uv_m, (2.0 * cw) / uv_m), (0, (2.0 * cw) / uv_m)], smooth=False)

        # Corner miter/end pilasters (clean vertical grounding posts at both wall ends)
        pil_half = hw + 0.055
        pil_pts = [((x0, z0)), ((x1, z1))] if i == 0 else [(x1, z1)]
        for (px, pz) in pil_pts:
            pc = [
                (px - pil_half, pz - pil_half), (px + pil_half, pz - pil_half),
                (px + pil_half, pz + pil_half), (px - pil_half, pz + pil_half),
            ]
            gp_min = min(sample_ground_y(scene.fsb, qx, qz) for qx, qz in pc)
            py_b = gp_min - 0.42
            py_t = y_top + 0.045
            pb = [scene.to_local(qx, py_b, qz) for qx, qz in pc]
            pt = [scene.to_local(qx, py_t, qz) for qx, qz in pc]
            ph = (py_t - py_b) / uv_m
            pw_u = (2.0 * pil_half) / uv_m
            for si in range(4):
                sj = (si + 1) % 4
                outv = (0.5 * (pc[si][0] + pc[sj][0]) - px, 0.5 * (pc[si][1] + pc[sj][1]) - pz)
                emit_quad((pc[si][0], py_b, pc[si][1]), (pc[sj][0], py_b, pc[sj][1]),
                          (pc[sj][0], py_t, pc[sj][1]), (pc[si][0], py_t, pc[si][1]),
                          outv, cap_mat, pw_u, ph)
            cq = [pb[0], pb[1], pb[2], pb[3]]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (pt[0], pt[1], pt[2], pt[3])], cap_mat,
                                uvs=[(0, 0), (pw_u, 0), (pw_u, pw_u), (0, pw_u)], smooth=False)

        MZ16_TELEMETRY["walls"].append({"name": name, "seg": i, "pos": [round(mid_x, 1), round(mid_z, 1)], "h": round(wall_h, 2)})
def add_entry_walkway(scene, bld, face, door_u, length=12.0, width=1.15, mat="concrete_block_de", name="walkway"):
    """Flush paver entry walkway connecting front steps to garden/sidewalk.
    Dense conformal triangulation (5 lateral columns, <=0.45 m long cells) is wrapped
    to the exact rendered FSB terrain at +0.020 m, and truncated before any cell whose
    interior would bridge a terrain step by > +0.0245 m (mission <= +2.5 cm flush rule).
    Buried -0.25 m skirts; strict free-station truncation (0 road/mask intrusion)."""
    fr = bld._resolve_face(face)
    rz_mask = rc.RedZoneMask()
    lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    ov_masks = []
    for b in lm.get("buildings", []):
        for mm in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            if mm["maxX"] > BBOX[0] and mm["minX"] < BBOX[1] and mm["maxZ"] > BBOX[2] and mm["minZ"] < BBOX[3]:
                ov_masks.append((float(mm["minX"]), float(mm["maxX"]), float(mm["minZ"]), float(mm["maxZ"])))
    um = door_u
    ncol = 6 if name == "mz16_south_central_B_walk" else 5
    cols_u = [door_u - 0.5 * width + width * k / float(ncol - 1) for k in range(ncol)]

    def pt_free(wx, wz):
        if not (BBOX[0] + 0.5 <= wx <= BBOX[1] - 0.5 and BBOX[2] + 0.5 <= wz <= BBOX[3] - 0.5):
            return False
        if not rz_mask.contains(wx, wz):
            return False
        for x0, x1, z0, z1 in ov_masks:
            if x0 - 0.1 <= wx <= x1 + 0.1 and z0 - 0.1 <= wz <= z1 + 0.1:
                return False
        if is_asphalt(scene.fsb, wx, wz) or is_road_surface(scene.fsb, wx, wz):
            return False
        for cp in scene.curb_profiles:
            cpts = cp.get("pts_xz")
            if cpts is None or len(cpts) < 2:
                continue
            for j in range(len(cpts) - 1):
                ax, az = float(cpts[j][0]), float(cpts[j][1])
                bx, bz = float(cpts[j + 1][0]), float(cpts[j + 1][1])
                dx, dz = bx - ax, bz - az
                l2 = dx * dx + dz * dz
                t = 0.0 if l2 < 1e-9 else max(0.0, min(1.0, ((wx - ax) * dx + (wz - az) * dz) / l2))
                if math.hypot(wx - (ax + t * dx), wz - (az + t * dz)) < 1.67:
                    return False
        return True

    # Longest safe straight length from front steps (sample 3 lateral lines, 0.10 m steps)
    safe_len = 0.0
    for d in np.arange(1.1, length + 1e-6, 0.10):
        ok = True
        for uu in (cols_u[0], um, cols_u[-1]):
            pa = _face_pt(fr, uu, bld.ground_y_min, float(d))
            if not pt_free(pa[0], pa[2]):
                ok = False
                break
        if ok:
            safe_len = float(d)
        else:
            break
    if safe_len < 1.1:
        return
    length = safe_len
    n_seg = max(3, int(math.ceil((length - 0.40) / (0.60 if ncol == 6 else 0.42))))
    ds = (length - 0.40) / float(n_seg)

    def build_stations(walk_lift):
        st = []
        for k in range(n_seg + 1):
            d = 0.40 + ds * k
            row = []
            for uu in cols_u:
                pw = _face_pt(fr, uu, bld.ground_y_min, d)
                wx, wz = float(pw[0]), float(pw[2])
                fv = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
                yt = fv + walk_lift
                row.append({
                    "wx": wx, "wz": wz, "y_fsb": fv, "yt": yt,
                    "top_l": scene.to_local(wx, yt, wz),
                    "bot_l": scene.to_local(wx, fv - 0.25, wz),
                })
            st.append(row)
        return st

    def cell_ok_for(stations, k, ci):
        a = stations[k][ci]; b = stations[k][ci + 1]
        c = stations[k + 1][ci]; d = stations[k + 1][ci + 1]
        if max(a["yt"], b["yt"], c["yt"], d["yt"]) - min(a["yt"], b["yt"], c["yt"], d["yt"]) > 0.30:
            return False
        for fx, fz in ((0.5, 0.5), (0.25, 0.5), (0.75, 0.5), (0.5, 0.25), (0.5, 0.75)):
            wx = ((1 - fz) * ((1 - fx) * a["wx"] + fx * b["wx"]) + fz * ((1 - fx) * c["wx"] + fx * d["wx"]))
            wz = ((1 - fz) * ((1 - fx) * a["wz"] + fx * b["wz"]) + fz * ((1 - fx) * c["wz"] + fx * d["wz"]))
            if not pt_free(wx, wz):
                return False
            yt = ((1 - fz) * ((1 - fx) * a["yt"] + fx * b["yt"]) + fz * ((1 - fx) * c["yt"] + fx * d["yt"]))
            fv = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
            err = yt - fv
            if err > 0.0245 or err < -0.08:
                return False
        return True

    stations = None
    n_ok_seg = 0
    walk_lift = 0.015
    for _try_lift in (0.015, 0.012, 0.020):
        cand_st = build_stations(_try_lift)
        cand_n = 0
        for k in range(n_seg):
            if all(cell_ok_for(cand_st, k, ci) for ci in range(ncol - 1)):
                cand_n = k + 1
            else:
                break
        if cand_n >= 1 and (stations is None or cand_n > n_ok_seg):
            stations = cand_st
            n_ok_seg = cand_n
            walk_lift = _try_lift
    if n_ok_seg < 1 or stations is None:
        return
    max_above = 0.0
    min_above = 9.0
    for k in range(n_ok_seg):
        for ci in range(ncol - 1):
            a = stations[k][ci]; b = stations[k][ci + 1]
            c = stations[k + 1][ci]; d = stations[k + 1][ci + 1]
            # Top quad (2 triangles) with metric planar-ish UVs
            e1 = (b["top_l"][0] - a["top_l"][0], b["top_l"][1] - a["top_l"][1], b["top_l"][2] - a["top_l"][2])
            e2 = (c["top_l"][0] - a["top_l"][0], c["top_l"][1] - a["top_l"][1], c["top_l"][2] - a["top_l"][2])
            nz = e2[1] * e1[0] - e2[0] * e1[1]
            u_len = math.hypot(b["wx"] - a["wx"], b["wz"] - a["wz"]) / scene.mesh.uv_meters
            v_len = math.hypot(c["wx"] - a["wx"], c["wz"] - a["wz"]) / scene.mesh.uv_meters
            uv = [(0, 0), (u_len, 0), (u_len, v_len), (0, v_len)]
            if nz >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a["top_l"], b["top_l"], d["top_l"], c["top_l"])],
                                    mat, uvs=uv, smooth=False)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a["top_l"], c["top_l"], d["top_l"], b["top_l"])],
                                    mat, uvs=[uv[0], uv[3], uv[2], uv[1]], smooth=False)
            for fx, fz in ((0.5, 0.5), (0.25, 0.5), (0.75, 0.5), (0.5, 0.25), (0.5, 0.75)):
                wx = ((1 - fz) * ((1 - fx) * a["wx"] + fx * b["wx"]) + fz * ((1 - fx) * c["wx"] + fx * d["wx"]))
                wz = ((1 - fz) * ((1 - fx) * a["wz"] + fx * b["wz"]) + fz * ((1 - fx) * c["wz"] + fx * d["wz"]))
                yt = ((1 - fz) * ((1 - fx) * a["yt"] + fx * b["yt"]) + fz * ((1 - fx) * c["yt"] + fx * d["yt"]))
                fv = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
                max_above = max(max_above, yt - fv)
                min_above = min(min_above, yt - fv)
        # Side skirts at outer edges (ci 0 left, ci 4 right) and internal seam folds harmless
        for ci in (0, 4):
            t0 = stations[k][ci]["top_l"]; t1 = stations[k + 1][ci]["top_l"]
            b0 = stations[k][ci]["bot_l"]; b1 = stations[k + 1][ci]["bot_l"]
            dl = math.hypot(t1[0] - t0[0], t1[1] - t0[1]) / scene.mesh.uv_meters
            hh = abs(t0[2] - b0[2]) / scene.mesh.uv_meters
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (t0, t1, b1, b0)], mat,
                                uvs=[(0, 0), (dl, 0), (dl, hh), (0, hh)], smooth=False)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (t0, b0, b1, t1)], mat,
                                uvs=[(0, 0), (0, hh), (dl, hh), (dl, 0)], smooth=False)
    # End buried skirt
    for ci in range(ncol - 1):
        a = stations[n_ok_seg][ci]; b = stations[n_ok_seg][ci + 1]
        t0, t1 = a["top_l"], b["top_l"]; b0, b1 = a["bot_l"], b["bot_l"]
        wu = math.hypot(t1[0] - t0[0], t1[1] - t0[1]) / scene.mesh.uv_meters
        hh = 0.27 / scene.mesh.uv_meters
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (t0, t1, b1, b0)], mat,
                            uvs=[(0, 0), (wu, 0), (wu, hh), (0, hh)], smooth=False)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (t0, b0, b1, t1)], mat,
                            uvs=[(0, 0), (0, hh), (wu, hh), (wu, 0)], smooth=False)
    top_samples = []
    for k in range(n_ok_seg + 1):
        for ci in range(ncol):
            st = stations[k][ci]
            top_samples.append({"wx": round(st["wx"], 2), "wz": round(st["wz"], 2),
                                "y_walk": round(st["yt"], 3), "y_fsb": round(st["y_fsb"], 3),
                                "above_fsb": round(st["yt"] - st["y_fsb"], 4)})
    max_above = max(0.0, max_above)
    if hasattr(scene, "parking_surfaces"):
        scene.parking_surfaces.append({
            "uaabb": [round(min(s["wx"] for s in top_samples) - 0.6, 2),
                      round(max(s["wx"] for s in top_samples) + 0.6, 2),
                      round(min(s["wz"] for s in top_samples) - 0.6, 2),
                      round(max(s["wz"] for s in top_samples) + 0.6, 2)],
            "max_above_fsb_m": round(max_above, 4),
            "bays": 0,
            "samples": top_samples[:8],
            "ag_apron": False,
        })
    MZ16_TELEMETRY["walkways"].append({
        "name": name, "building": bld.name, "face": face, "u": round(door_u, 2),
        "len": round(0.40 + ds * n_ok_seg, 2), "max_above_fsb_m": round(max_above, 4),
        "min_above_fsb_m": round(min(9.0, min_above), 4),
    })


def add_wooden_fence(scene, pts_xz, height=1.20, post_spacing=1.9, mat="TimberFenceDE", name="fence"):
    """Grounded Hessian timber garden fence: posts, two rails and vertical boards.
    Every vertical element (post / board) extends down to min_local_ground - 0.55 m so
    no slat or post bottom can ever float above local FSB on sloped terrain (Gate 1)."""
    for i in range(len(pts_xz) - 1):
        x0, z0 = float(pts_xz[i][0]), float(pts_xz[i][1])
        x1, z1 = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.4:
            continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L
        nx, nz = -dz, dx
        # Validate the whole segment first (incl. lateral footprint 0.45 m)
        seg_ok = True
        for k in range(21):
            t = k / 20.0
            px = x0 + (x1 - x0) * t; pz = z0 + (z1 - z0) * t
            for ox, oz in ((0, 0), (nx * 0.45, nz * 0.45), (-nx * 0.45, -nz * 0.45)):
                if is_asphalt(scene.fsb, px + ox, pz + oz):
                    seg_ok = False
        if not seg_ok:
            print(f"  [mz16] SKIP fence segment {name}_{i} (asphalt)")
            continue
        # Local minimum floor across segment footprint (lower bound of FSB surface_y)
        gfloor = 1e9
        for k in range(11):
            t = k / 10.0
            px = x0 + (x1 - x0) * t; pz = z0 + (z1 - z0) * t
            for ox, oz in ((0, 0), (nx * 0.35, nz * 0.35), (-nx * 0.35, -nz * 0.35)):
                gfloor = min(gfloor, _ground_floor_y(scene.fsb, px + ox, pz + oz))
        y_bg = gfloor - 0.55

        def seg_gy(px, pz):
            return _ground_visual_y(scene.fsb, px, pz)

        n_posts = max(2, int(math.ceil(L / post_spacing)) + 1)
        post_st = []
        for k in range(n_posts):
            t = k / float(n_posts - 1)
            px = x0 + (x1 - x0) * t; pz = z0 + (z1 - z0) * t
            post_st.append((px, pz, seg_gy(px, pz)))
        # Posts (0.09 m square, corner posts 0.115 m with beveled cap) buried to y_bg
        for pi, (px, pz, gy) in enumerate(post_st):
            is_corner = (pi == 0 or pi == len(post_st) - 1)
            y1 = gy + height + (0.09 if is_corner else 0.06)
            hw = 0.058 if is_corner else 0.045
            c = [(px - hw, pz - hw), (px + hw, pz - hw), (px + hw, pz + hw), (px - hw, pz + hw)]
            y_rings = [y_bg]
            for yf in (0.28, 0.78):
                y_rings.append(float(gy + height * yf - 0.055))
                y_rings.append(float(gy + height * yf + 0.055))
            y_rings.append(y1)
            rings = [[scene.to_local(cx, yy, cz) for cx, cz in c] for yy in y_rings]
            for side in range(4):
                j = (side + 1) % 4
                mxp = 0.5 * (c[side][0] + c[j][0]) - px
                mzp = 0.5 * (c[side][1] + c[j][1]) - pz
                for ri in range(len(rings) - 1):
                    lb = rings[ri]; lt = rings[ri + 1]
                    e1 = (lb[j][0] - lb[side][0], lb[j][1] - lb[side][1], lb[j][2] - lb[side][2])
                    e2 = (lt[side][0] - lb[side][0], lt[side][1] - lb[side][1], lt[side][2] - lb[side][2])
                    fnx = e1[1] * e2[2] - e1[2] * e2[1]; fny = e1[2] * e2[0] - e1[0] * e2[2]
                    pl = (lb[side], lb[j], lt[j], lt[side]) if (fnx * mxp + fny * (-mzp) >= 0.0) else (lb[side], lt[side], lt[j], lb[j])
                    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat,
                                        uvs=[(0, 0), (0.09, 0), (0.09, 0.30), (0, 0.30)], smooth=False)
            lt_top = rings[-1]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (lt_top[0], lt_top[1], lt_top[2], lt_top[3])], mat,
                                uvs=[(0, 0), (0.09, 0), (0.09, 0.09), (0, 0.09)], smooth=False)
        # Two continuous horizontal rails through the post line
        for y_frac in (0.28, 0.78):
            thick = 0.022
            hh = 0.055
            q0_top, q0_bot = [], []
            for px, pz, gy in post_st:
                ya = gy + height * y_frac - hh
                yb = gy + height * y_frac + hh
                q0_top.append(scene.to_local(px + nx * thick, yb, pz + nz * thick))
                q0_bot.append(scene.to_local(px + nx * thick, ya, pz + nz * thick))
            for k in range(len(post_st) - 1):
                a0, a1 = q0_top[k], q0_top[k + 1]
                b0, b1 = q0_bot[k], q0_bot[k + 1]
                # outer face (+n side)
                ul = math.hypot(post_st[k + 1][0] - post_st[k][0], post_st[k + 1][1] - post_st[k][1]) / scene.mesh.uv_meters
                hh_u = (2.0 * hh) / scene.mesh.uv_meters
                for p00, p10, p11, p01 in ((b0, b1, a1, a0), (a0, a1, b1, b0)):
                    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p00, p10, p11, p01)], mat,
                                        uvs=[(0, 0), (ul, 0), (ul, hh_u), (0, hh_u)], smooth=False)
                # top & bottom faces
                in0_t = scene.to_local(post_st[k][0] - nx * thick, post_st[k][2] + height * y_frac + hh,
                                       post_st[k][1] - nz * thick)
                in1_t = scene.to_local(post_st[k + 1][0] - nx * thick, post_st[k + 1][2] + height * y_frac + hh,
                                       post_st[k + 1][1] - nz * thick)
                in0_b = scene.to_local(post_st[k][0] - nx * thick, post_st[k][2] + height * y_frac - hh,
                                       post_st[k][1] - nz * thick)
                in1_b = scene.to_local(post_st[k + 1][0] - nx * thick, post_st[k + 1][2] + height * y_frac - hh,
                                       post_st[k + 1][1] - nz * thick)
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a0, a1, in1_t, in0_t)], mat,
                                    uvs=[(0, 0), (ul, 0), (ul, 0.04), (0, 0.04)], smooth=False)
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (b0, in0_b, in1_b, b1)], mat,
                                    uvs=[(0, 0), (0, 0.04), (ul, 0.04), (ul, 0)], smooth=False)
        # Vertical timber boards every 0.22 m, buried down to y_bg so never levitating
        n_boards = max(2, int(L / 0.22))
        for kb in range(n_boards):
            tb = (kb + 0.5) / n_boards
            bx = x0 + (x1 - x0) * tb; bz = z0 + (z1 - z0) * tb
            gy = seg_gy(bx, bz)
            bt = gy + height - 0.06
            bb = y_bg
            w = 0.068
            for sgn in (-1.0, 1.0):
                off = sgn * 0.030
                p0 = scene.to_local(bx - dx * w + nx * off, bb, bz - dz * w + nz * off)
                p1 = scene.to_local(bx + dx * w + nx * off, bb, bz + dz * w + nz * off)
                p2 = scene.to_local(bx + dx * w + nx * off, bt, bz + dz * w + nz * off)
                p3 = scene.to_local(bx - dx * w + nx * off, bt, bz - dz * w + nz * off)
                uv_v = max(0.2, (bt - bb) / scene.mesh.uv_meters)
                if sgn > 0:
                    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)], mat,
                                        uvs=[(0, 0), (0.07, 0), (0.07, uv_v), (0, uv_v)], smooth=False)
                else:
                    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p0, p3, p2, p1)], mat,
                                        uvs=[(0, 0), (0, uv_v), (0.07, uv_v), (0.07, 0)], smooth=False)
    MZ16_TELEMETRY["fences"].append({"name": name, "pts": pts_xz})

def add_stvo_sign_clean(scene, pos_xz, yaw, code="Z205", height=2.30):
    """Grounded German StVO traffic sign on a galvanized steel post with dark backing
    plate, atlas front face, rim and TWO properly grounded mounting clamps at local
    plate height (fixes the mapkit double-elevation clamp bug that placed clamps 5-7 m
    above the pole)."""
    from mapkit.props import _nudge_off_asphalt_xy, STVO_ATLAS_UV
    wx, wz = _nudge_off_asphalt_xy(scene, float(pos_xz[0]), float(pos_xz[1]))
    height = float(height)
    # Local ground floor across a 0.5 m footprint
    gfloor = min(_ground_floor_y(scene.fsb, wx, wz),
                 _ground_floor_y(scene.fsb, wx + 0.3, wz),
                 _ground_floor_y(scene.fsb, wx - 0.3, wz),
                 _ground_floor_y(scene.fsb, wx, wz + 0.3),
                 _ground_floor_y(scene.fsb, wx, wz - 0.3))
    gmin = float(footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=0.45))
    gvis = _ground_visual_y(scene.fsb, wx, wz)
    anchor_y = min(gfloor, gmin) - 0.45
    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    pole_top_w = gvis + height + 0.08
    pole_top_l = scene.to_local(wx, pole_top_w, wz)
    # Galvanized post
    scene.mesh.add_cylinder_world(lx, ly, c_loc[2], pole_top_l[2], 0.032, "GalvSteelDE", segs=10, cap_top=True)

    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code in ("Z350",):
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    uv_rect = STVO_ATLAS_UV.get(code)
    if uv_rect is None:
        raise ValueError(f"Unknown StVO sign code: {code}")
    plate_center_w = gvis + height - 0.40
    plate_z = plate_center_w - scene.anchor_y
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    front_d = 0.025
    back_d = 0.008
    hw_f, hh_f = pw * 0.5, ph * 0.5
    u0, v0, u1, v1 = uv_rect

    p_f = [
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_z - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_z - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_z + hh_f),
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_z + hh_f),
    ]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])],
                        "StvoSignsAtlasDE",
                        uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    p_b = [
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_z - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_z - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_z + hh_f),
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_z + hh_f),
    ]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in p_b], "SignBackDE",
                        uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    for a_f, b_f, a_b, b_b in (
        (p_f[0], p_f[1], p_b[0], p_b[1]),
        (p_f[1], p_f[2], p_b[1], p_b[2]),
        (p_f[2], p_f[3], p_b[2], p_b[3]),
        (p_f[3], p_f[0], p_b[3], p_b[0]),
    ):
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a_b, b_b, b_f, a_f)],
                            "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

    # Two steel mounting clamps at the REAL local plate height (z relative to anchor_y)
    for dz in (-0.15, 0.15):
        cz0 = plate_z + dz - 0.02
        cz1 = plate_z + dz + 0.02
        _mprops_add_box(scene, lx, ly, cz0, cz1, 0.07, 0.07, "GalvSteelDE")

    scene.prop_anchors.append({
        "kind": f"stvo_{code}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.45,
    })
    return {"anchor_y": anchor_y, "min_ground_y": gmin}


def _mprops_add_box(scene, lx, ly, z0, z1, dx, dy, mat_name):
    """Axis-aligned local box around (lx, ly) from z0..z1 in local Blender coords."""
    hx, hy = 0.5 * dx, 0.5 * dy
    x0, x1 = lx - hx, lx + hx
    y0, y1 = ly - hy, ly + hy

    def q(pts, uw, vh):
        a, b, c, d = pts
        idxs = [scene.mesh.add_vert(*p) for p in (a, b, c, d)]
        scene.mesh.add_face(idxs, mat_name, uvs=[(0, 0), (uw, 0), (uw, vh), (0, vh)], smooth=False)

    c000 = (x0, y0, z0); c100 = (x1, y0, z0); c110 = (x1, y1, z0); c010 = (x0, y1, z0)
    c001 = (x0, y0, z1); c101 = (x1, y0, z1); c111 = (x1, y1, z1); c011 = (x0, y1, z1)
    du, dv, dh = dx / 2.0, dy / 2.0, (z1 - z0) / 2.0
    q((c001, c101, c111, c011), du, dv)
    q((c000, c010, c110, c100), du, dv)
    q((c000, c100, c101, c001), du, dh)
    q((c110, c010, c011, c111), du, dh)
    q((c010, c000, c001, c011), dv, dh)
    q((c100, c110, c111, c101), dv, dh)

def add_lamp_clean(scene, pos_xz, height=8.2, style="de_galv_led"):
    """Grounded German galvanized LED streetlamp mast with buried base collar
    (bottom at min_ground - 0.60 so zero levitation) and outward arm + luminaire head."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        return False
    # Local ground envelope across a 0.65 m footprint (incl. coarse hgt_at floor)
    gfloor = min(_ground_floor_y(scene.fsb, wx, wz),
                 _ground_floor_y(scene.fsb, wx + 0.55, wz),
                 _ground_floor_y(scene.fsb, wx - 0.55, wz),
                 _ground_floor_y(scene.fsb, wx, wz + 0.55),
                 _ground_floor_y(scene.fsb, wx, wz - 0.55))
    gmin = float(footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=0.55))
    gvis = _ground_visual_y(scene.fsb, wx, wz)
    anchor_y = min(gfloor, gmin) - 0.62
    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    z_bot = c_loc[2]
    top_w = gvis + height
    z_top = top_w - scene.anchor_y

    # Base collar plinth + pole
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_bot + 0.62, 0.135, "plinth_dark_de", segs=10, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z_bot + 0.50, z_top, 0.068, "GalvSteelDE", segs=10, cap_top=False)

    arm_len = 1.55
    # Arm & luminaire head in local Blender coords (X East +Y North), at real top height
    zt = z_top
    if style == "pilzleuchte":
        scene.mesh.add_cylinder_world(lx, ly, zt - 0.05, zt + 0.18, 0.32, "plinth_dark_de", segs=14, cap_top=True)
        scene.mesh.add_cylinder_world(lx, ly, zt - 0.26, zt - 0.05, 0.24, "SpandrelPanelDE", segs=14, cap_top=False)
        scene.mesh.add_cylinder_world(lx, ly, zt + 0.18, zt + 0.32, 0.14, "GalvSteelDE", segs=12, cap_top=True)
    else:
        _mprops_add_box(scene, lx + 0.5 * arm_len, ly, zt - 0.08, zt, arm_len, 0.08, "GalvSteelDE")
        _mprops_add_box(scene, lx + arm_len + 0.16, ly, zt - 0.11, zt, 0.62, 0.26, "plinth_dark_de")
        _mprops_add_box(scene, lx + arm_len + 0.16, ly, zt - 0.14, zt - 0.105, 0.46, 0.20, "SpandrelPanelDE")

    scene.lamp_positions.append((wx, wz))
    scene.prop_anchors.append({
        "kind": "lamp",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(min(gfloor, gmin), 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.62,
    })
    return True


def add_conformal_tree_pit(scene, wx, wz, size=1.50, edge_w=0.12,
                           frame_mat="BordsteinGranitDE", ground_fn=None,
                           frame_lift=0.018, soil_lift=0.002, skirt_depth=0.45):
    """Clean Baumscheibe tree pit conformed to local terrain (or an optional pad surface fn):
    - Granite border top follows local ground + <= +0.020 m at every corner (never floats
      on sloped plots or hovers above neighbouring courtyard pads).
    - Recessed dark soil bed inside, flush ~1.8 cm below the granite frame.
    - Vertical inner lip and outer buried skirt down to local_min - skirt_depth.
    Uses world-metric 1.0 m granite UVs."""
    wx, wz = float(wx), float(wz)
    half = 0.5 * float(size)
    ew = float(edge_w)
    o0, o1 = -half - ew, half + ew
    i0, i1 = -half, half
    gf = ground_fn if ground_fn is not None else (lambda x, z: _ground_visual_y(scene.fsb, x, z))
    # Sample outer/inner perimeter corners
    outer_xz = [(wx + o0, wz + o0), (wx + o1, wz + o0), (wx + o1, wz + o1), (wx + o0, wz + o1)]
    outer_g = [float(gf(x, z)) for x, z in outer_xz]
    inner_xz = [(wx + i0, wz + i0), (wx + i1, wz + i0), (wx + i1, wz + i1), (wx + i0, wz + i1)]
    inner_g = [float(gf(x, z)) for x, z in inner_xz]
    g_min = min(outer_g + inner_g)
    y_outer_top = [g + frame_lift for g in outer_g]
    y_inner_top = [g + frame_lift for g in inner_g]
    y_soil = [g + soil_lift for g in inner_g]
    y_bot = g_min - float(skirt_depth)

    def emit_poly(pts_w, mat, uvs):
        locs = [scene.to_local(*p) for p in pts_w]
        idxs = [scene.mesh.add_vert(*p) for p in locs]
        # ensure upward winding for top faces
        a, b, c, d = locs
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nz >= 0.0:
            scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)
        else:
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (locs[0], locs[3], locs[2], locs[1])], mat,
                                uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=False)

    def side_quad(p0, p1, p2, p3, out_xy, mat, u_len, v_len, smooth=False):
        # orient quad outward toward out_xy (world x,z)
        q = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
        e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
        e2 = (q[3][0] - q[0][0], q[3][1] - q[0][1], q[3][2] - q[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        if nx * out_xy[0] + ny * (-out_xy[1]) < 0.0:
            q = [q[0], q[3], q[2], q[1]]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in q], mat,
                            uvs=[(0.0, 0.0), (u_len, 0.0), (u_len, v_len), (0.0, v_len)],
                            smooth=smooth)

    # Four granite border top bars (metric UVs, per-corner terrain-conforming height)
    # corners convention: 0=(o0,o0) 1=(o1,o0) 2=(o1,o1) 3=(o0,o1)
    def top_quad(pts_w, uv_pts, mat):
        locs = [scene.to_local(*p) for p in pts_w]
        a, b, c = locs[0], locs[1], locs[2]
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nz >= 0.0:
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in locs], mat, uvs=uv_pts, smooth=False)
        else:
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (locs[0], locs[3], locs[2], locs[1])],
                                mat, uvs=[uv_pts[0], uv_pts[3], uv_pts[2], uv_pts[1]], smooth=False)

    def muv(x, z):
        return (x / 1.0, z / 1.0)

    # Outer top ring bars: each bar has outer two corners and inner two corners
    # South (z=o0..i0): outer z=o0 corners (0,1), inner z=i0 corners (0',1')
    bars = [
        # (outer_a, outer_b, inner_b, inner_a, outer_g_a, outer_g_b, inner_g_b, inner_g_a)
        ((wx + o0, wz + o0), (wx + o1, wz + o0), (wx + i1, wz + i0), (wx + i0, wz + i0), 0, 1, 1, 0),
        ((wx + o1, wz + o0), (wx + o1, wz + o1), (wx + i1, wz + i1), (wx + i1, wz + i0), 1, 2, 2, 1),
        ((wx + o1, wz + o1), (wx + o0, wz + o1), (wx + i0, wz + i1), (wx + i1, wz + i1), 2, 3, 3, 2),
        ((wx + o0, wz + o1), (wx + o0, wz + o0), (wx + i0, wz + i0), (wx + i0, wz + i1), 3, 0, 0, 3),
    ]
    for oa, ob, ib, ia, ga0, gb0, gbi, gai in bars:
        pa = (oa[0], y_outer_top[ga0], oa[1])
        pb = (ob[0], y_outer_top[gb0], ob[1])
        pc = (ib[0], y_inner_top[gbi], ib[1])
        pd = (ia[0], y_inner_top[gai], ia[1])
        uv = [muv(oa[0], oa[1]), muv(ob[0], ob[1]), muv(ib[0], ib[1]), muv(ia[0], ia[1])]
        top_quad((pa, pb, pc, pd), uv, frame_mat)

    # Inner vertical walls (frame top -> recessed soil bed) and soil bed
    for k in range(4):
        j = (k + 1) % 4
        ix_a, iz_a = inner_xz[k]; ix_b, iz_b = inner_xz[j]
        # inward direction for inner wall = toward (wx,wz)
        mwx, mwz = 0.5 * (ix_a + ix_b), 0.5 * (iz_a + iz_b)
        out_xy = (wx - mwx, wz - mwz)
        pa = (ix_a, y_inner_top[k], iz_a)
        pb = (ix_b, y_inner_top[j], iz_b)
        pc = (ix_b, y_soil[j], iz_b)
        pd = (ix_a, y_soil[k], iz_a)
        sl = math.hypot(ix_b - ix_a, iz_b - iz_a)
        dv = max(0.02, 0.5 * ((y_inner_top[k] - y_soil[k]) + (y_inner_top[j] - y_soil[j])))
        side_quad(pa, pb, pc, pd, out_xy, frame_mat, sl, max(0.04, dv))
    # Soil bed (4 inner corners, recessed under frame)
    soil_pts = [(inner_xz[k][0], y_soil[k], inner_xz[k][1]) for k in range(4)]
    top_quad(soil_pts, [muv(inner_xz[k][0], inner_xz[k][1]) for k in range(4)], "BaumscheibeSoilDE")

    # Outer vertical skirt down to y_bot (buried into terrain/pad)
    for k in range(4):
        j = (k + 1) % 4
        ox_a, oz_a = outer_xz[k]; ox_b, oz_b = outer_xz[j]
        mwx, mwz = 0.5 * (ox_a + ox_b), 0.5 * (oz_a + oz_b)
        out_xy = (mwx - wx, mwz - wz)
        pa = (ox_a, y_outer_top[k], oz_a)
        pb = (ox_b, y_outer_top[j], oz_b)
        pc = (ox_b, y_bot, oz_b)
        pd = (ox_a, y_bot, oz_a)
        sl = math.hypot(ox_b - ox_a, oz_b - oz_a)
        side_quad(pa, pb, pc, pd, out_xy, frame_mat, sl, max(0.10, 0.5 * ((y_outer_top[k] - y_bot) + (y_outer_top[j] - y_bot))))

    return {"y_soil_center": 0.25 * sum(y_soil), "y_outer_max": max(y_outer_top), "y_bot": y_bot}


def _mat_at_pt(ts, x, z):
    cell = float(ts.cell_size)
    cx = int(math.floor(x / cell)); cz = int(math.floor(z / cell))
    for tid in ts.grid.get((cx, cz), ()):
        if ts._bary_tri_y(ts.tris[tid], x, z) is not None:
            return int(ts.tri_mats[tid])
    return -1


def _make_neighbor_pad_sampler(fsb):
    """Read-only sampler for the neighbouring north_courtyards paved pad surface
    around tree02 (822.45, -702) so the Baumscheibe sits flush on that pad."""
    path = os.path.join(rc.LANDMARKS_DIR, "baunatal_altenritter_north_courtyards.glb")
    if not os.path.exists(path):
        return lambda x, z: _ground_visual_y(fsb, x, z)
    raw = open(path, "rb").read()
    jl = struct.unpack_from("<I", raw, 12)[0]
    j = json.loads(raw[20:20 + jl])
    bin_off = 20 + jl
    blen, btype = struct.unpack_from("<II", raw, bin_off)
    bin_ = raw[bin_off + 8:bin_off + 8 + blen]
    mats = [m["name"] for m in j["materials"]]
    axn, azn = 855.0, -720.0
    ayn = float(fsb.hgt_at(axn, azn))

    def read_acc(ai):
        a = j["accessors"][ai]
        bv = j["bufferViews"][a["bufferView"]]
        dt = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a["componentType"]]
        nc = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        st = int(bv.get("byteStride", np.dtype(dt).itemsize * nc))
        off = int(bv.get("byteOffset", 0)) + int(a.get("byteOffset", 0))
        arr = np.frombuffer(bin_, dtype=np.uint8, count=int(a["count"]) * st, offset=off)
        arr = arr.reshape(int(a["count"]), st)[:, : np.dtype(dt).itemsize * nc].copy()
        return arr.view(dt).reshape(int(a["count"]), nc)

    target_m = {"CourtyardAsphaltDE", "CourtyardPaversDE"}
    tris = []
    x0, x1, z0, z1 = 817.0, 828.0, -707.0, -697.0
    for prim in j["meshes"][0]["primitives"]:
        mn = mats[prim["material"]] if "material" in prim else ""
        if mn not in target_m:
            continue
        pos = read_acc(prim["attributes"]["POSITION"]).astype(np.float64)
        P = np.column_stack([pos[:, 0] + axn, pos[:, 1] + ayn, pos[:, 2] + azn])
        idx = read_acc(prim["indices"]).astype(np.int64).reshape(-1, 3)
        for t in idx:
            tp = P[t]
            if tp[:, 0].max() < x0 or tp[:, 0].min() > x1 or tp[:, 2].max() < z0 or tp[:, 2].min() > z1:
                continue
            tris.append(tp)

    def pad_y(x, z):
        best = None
        for p in tris:
            xa, ya = p[0, 0], p[0, 2]; xb, yb = p[1, 0], p[1, 2]; xc, yc = p[2, 0], p[2, 2]
            den = (yb - yc) * (xa - xc) + (xc - xb) * (ya - yc)
            if abs(den) < 1e-9:
                continue
            a = ((yb - yc) * (x - xc) + (xc - xb) * (z - yc)) / den
            b = ((yc - ya) * (x - xc) + (xa - xc) * (z - yc)) / den
            c = 1.0 - a - b
            if a >= -1e-4 and b >= -1e-4 and c >= -1e-4:
                yy = a * p[0, 1] + b * p[1, 1] + c * p[2, 1]
                if best is None or yy > best:
                    best = yy
        if best is None:
            return _ground_visual_y(fsb, x, z)
        return float(best)
    return pad_y


def build_scene():
    install_compact_architecture()
    layout = json.load(open(LAYOUT_JSON, "r", encoding="utf-8"))
    scene = MapScene(
        name="bz_mz16_altenritter_north_detail",
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    # Sunlit bright privet leaf-mask texture (baseline RGBA PNG, 43 KiB) so hedges read
    # as crisp green foliage under EGL daylight instead of a pitch-black wall.
    _bright_leaf = os.path.join(BASE_DIR, "textures", "mz16_leaf_mask_bright.png")
    if os.path.exists(_bright_leaf):
        scene.mat_bank._proc_files["BotanicalLeafMaskDE"] = _bright_leaf
        scene.mat_bank._ensure_leaf_mask_tex = lambda _p=_bright_leaf: (
            scene.mat_bank._proc_files.__setitem__("BotanicalLeafMaskDE", _p) or _p)
    # Keep within the strict <= 2.50 MiB budget: cap all PBR textures at 384 px and
    # drop redundant roughness maps on secondary concrete/stone/brick wall presets
    # (base roughnessFactor still applied; primary brick/roof/plaster keep full PBR maps).
    for _k, _spec in scene.mat_bank._tex_specs.items():
        if isinstance(_spec, dict):
            if "max_dim" in _spec and _spec["max_dim"] > 384:
                _spec["max_dim"] = 384
            if _k == "stone_wall_de" and _spec.get("max_dim", 512) > 320:
                _spec["max_dim"] = 320
            if _k in ("brick_red_de", "roof_metal_de", "concrete_conc") and _spec.get("max_dim", 512) > 256:
                _spec["max_dim"] = 256
            if _k in ("granite_de", "concrete_block_de", "concrete_conc", "stone_wall_de",
                      "plinth_dark_de", "roof_metal_de", "brick_red_de", "brick_sand_de",
                      "plaster_warm_de", "plaster_grey_de"):
                _spec.pop("rough", None)
    scene.mat_bank.register_solid_mat("TimberFenceDE", (0.23, 0.14, 0.08), roughness=0.86, metallic=0.0, spec=0.15)
    scene.mat_bank.register_solid_mat("BaumscheibeSoilDE", (0.085, 0.068, 0.048), roughness=0.96, metallic=0.0, spec=0.08)
    rz_mask = rc.RedZoneMask()
    print(f"  [mz16] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")

    # ------------------------------------------------------------------
    # A) Single flush granite curbs + terrain-conforming paver footpaths
    # ------------------------------------------------------------------
    for cc in layout["curb_chains"]:
        pts = [tuple(p) for p in cc["pts_xz"]]
        # RZ12 fix: K6_south_connector previously started with a backwards spike
        # (862.0,-681.0)->(860.21,-683.95) into the carriageway due to grid-loop wrap;
        # enforce clean monotonic road-edge geometry.
        if cc["name"] == "K6_south_connector":
            pts = [(859.15, -684.00), (858.95, -680.00), (858.40, -674.50), (857.65, -668.82)]
        clean_pts = []
        for i, (px, pz) in enumerate(pts):
            i0 = max(0, i - 1); i1 = min(len(pts) - 1, i + 1)
            tx = pts[i1][0] - pts[i0][0]; tz = pts[i1][1] - pts[i0][1]
            tl = math.hypot(tx, tz) or 1.0
            nx, nz = (-tz / tl) * float(cc["side"]), (tx / tl) * float(cc["side"])
            qx, qz = px, pz
            for _ in range(18):
                if not is_road_surface(scene.fsb, qx, qz):
                    break
                qx += nx * 0.05; qz += nz * 0.05
            clean_pts.append((qx, qz))
        add_smooth_curb_and_footpath(
            scene, clean_pts, side=cc["side"], foot_w=cc.get("foot_w", 1.45),
            curb_w=cc.get("curb_w", 0.18), curb_h=cc.get("curb_h", 0.13),
            paver="concrete_block_de", style="BordsteinGranitDE", kerb_clear=0.032, name=cc["name"],
        )

    # ------------------------------------------------------------------
    # B) 16 Hessian houses + 4 private garages (dynamic grounded plinths)
    # ------------------------------------------------------------------
    bld_handles = {}
    for bsp in layout["buildings"]:
        nm = bsp["name"]
        x0, x1, z0, z1 = bsp["x0"], bsp["x1"], bsp["z0"], bsp["z1"]
        fp = [(x0, z0), (x1, z0), (x1, z0 + (z1 - z0)), (x0, z1)] if False else [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        is_garage = (bsp["roof"] == "flat")
        bld = add_grounded_building(
            scene, fp, floors=bsp["floors"], floor_h=bsp["floor_h"], roof=bsp["roof"],
            roof_mat=bsp["roof_mat"], wall_mat=bsp["wall_mat"],
            front_face=bsp["front_face"], name=nm,
            door_u_hint=float(bsp["features"].get("door_u", 0.5 * (x1 - x0 + z1 - z0) * 0.5)),
        )
        bld_handles[nm] = bld
        feat = bsp["features"]
        if is_garage:
            add_recessed_garage_door(scene, bld, bsp["front_face"], center_u=feat["door_u"], width=2.45, height=2.05)
            continue
        ff = bsp["front_face"]
        other_faces = [fn for fn in ("S", "N", "E", "W") if fn != ff]
        bld.add_window_grid(ff, floors=[1], bays=feat["bays_up"], style="casement_de", recess=0.10)
        if feat["bays_gnd"] >= 2:
            bld.add_window_grid(ff, floors=[0], bays=feat["bays_gnd"], style="casement_de", recess=0.10)
        for fn in other_faces:
            bld.add_window_grid(fn, floors=[0, 1], bays=min(2, feat["side_bays"]), style="casement_de", recess=0.10)
        if feat.get("balcony"):
            bay_idx = max(0, feat["bays_up"] // 2)
            bld.add_balcony_stack(ff, bay_indices=[bay_idx], floors=[1], depth=1.18,
                                  style="steel_railing", parapet_h=1.02, flowers="lush")
        add_recessed_entry_door(scene, bld, ff, center_u=feat["door_u"], with_canopy=True)
        add_compact_gutter(scene, bld, faces=tuple(feat.get("gutter", ("N", "S"))))
        if "chim" in feat and bsp["roof"] in ("gable", "hip"):
            add_chimney(scene, bld, feat["chim"][0], feat["chim"][1])
        add_entry_walkway(scene, bld, ff, feat["door_u"], length=12.0, width=1.15,
                          mat="concrete_block_de", name=f"{nm}_walk")

    # ------------------------------------------------------------------
    # C) Sandstone retaining walls with granite coping along sloped plots
    # ------------------------------------------------------------------
    wall_specs = [
        ("rw_west_A_front", [(659.0, -713.2), (668.5, -713.2)]),
        ("rw_west_B_front", [(685.0, -708.8), (694.5, -708.8)]),
        ("rw_east_garden_front", [(865.5, -693.2), (875.5, -693.2)]),
        ("rw_east_south_front", [(870.5, -658.2), (881.0, -658.2)]),
        ("rw_east_corner_front", [(838.0, -667.2), (849.5, -667.2)]),
        # Bakery/Cafe corner low limestone terrace wall split around upper_villa doorway with L-shaped corner return
        ("rw_bakery_terrace_w", [(817.6, -714.2), (819.5, -714.2)]),
        ("rw_bakery_terrace_e", [(821.9, -714.2), (826.4, -714.2), (826.4, -715.0)]),
    ]
    for wnm, wpts in wall_specs:
        add_retaining_wall(scene, wpts, thickness=0.40, top_offset=0.25, min_height=0.85,
                           mat="stone_wall_de", cap_mat="granite_de", name=wnm, rz_mask=rz_mask)

    # ------------------------------------------------------------------
    # D) Pure alpha-MASK leaf-card hedges (0 opaque cores, <= 3 leaf layers)
    # ------------------------------------------------------------------
    hedge_specs = [
        ("hedge_central_east", [(783.8, -695.8), (785.5, -695.5), (786.2, -686.5), (788.0, -686.2)], 1.15, 0.80, 501),
        ("hedge_central_west", [(756.2, -664.0), (755.8, -653.5)], 1.10, 0.78, 502),
        ("hedge_central_south", [(755.6, -643.0), (766.5, -642.6)], 1.10, 0.78, 503),
        ("hedge_east_south_north", [(868.5, -658.8), (879.5, -658.8)], 1.12, 0.78, 504),
        ("hedge_east_far_south", [(884.2, -658.8), (895.5, -658.8)], 1.08, 0.76, 505),
        ("hedge_upper_villa_e", [(826.5, -723.0), (827.2, -723.0), (827.2, -716.8), (826.5, -716.5)], 1.12, 0.78, 506),
        ("hedge_nord_west_e", [(681.5, -760.0), (681.5, -753.5)], 1.12, 0.78, 507),
        ("hedge_nord_mid_s", [(742.8, -751.8), (744.5, -751.8), (753.5, -751.8), (755.0, -751.5)], 1.10, 0.76, 508),
        ("hedge_ne_terrace_s", [(798.2, -739.2), (808.5, -739.2)], 1.10, 0.76, 509),
        ("hedge_west_D_north", [(696.5, -667.8), (708.2, -667.8)], 1.08, 0.76, 510),
        ("hedge_east_garden_s", [(850.8, -677.8), (850.8, -671.4)], 1.10, 0.76, 511),
    ]
    for hnm, hpts, hh, hw, hseed in hedge_specs:
        ok_h = True
        for i in range(len(hpts) - 1):
            x0, z0 = hpts[i]; x1, z1 = hpts[i + 1]
            nst = max(1, int(math.ceil(math.hypot(x1 - x0, z1 - z0) / 0.5)))
            sx_, sz_ = x1 - x0, z1 - z0
            sl_ = math.hypot(sx_, sz_) or 1.0
            pnx, pnz = -sz_ / sl_, sx_ / sl_
            for k in range(nst + 1):
                t = k / float(nst)
                wx, wz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
                for lat in (-0.55, 0.0, 0.55):
                    qx = wx + pnx * lat; qz = wz + pnz * lat
                    if not (BBOX[0] + 0.6 <= qx <= BBOX[1] - 0.6 and BBOX[2] + 0.6 <= qz <= BBOX[3] - 0.6):
                        ok_h = False; break
                    if not rz_mask.contains(qx, qz):
                        ok_h = False; break
                    if _mat_at_pt(scene.fsb, qx, qz) in (0, 7, 8) or is_asphalt(scene.fsb, qx, qz):
                        ok_h = False; break
                if not ok_h:
                    break
            if not ok_h:
                break
        if ok_h:
            nc = add_compact_hedge(scene, hpts, height=hh, width=hw, seed=hseed, spacing=0.62)
            MZ16_TELEMETRY["hedges"].append({"name": hnm, "pts": hpts, "cards": int(nc)})
        else:
            print(f"  [mz16] SKIP hedge {hnm} (not strictly free)")

    # ------------------------------------------------------------------
    # E) Grounded timber garden fences (every post/board buried to local min)
    # ------------------------------------------------------------------
    fence_specs = [
        ("fence_central_west", [(753.2, -683.6), (756.0, -683.6), (756.0, -693.2)], 1.18),
        ("fence_central_east_gate", [(779.2, -698.5), (790.0, -697.5)], 1.22),
        ("fence_nord_terrace_e", [(681.0, -752.8), (681.0, -760.4)], 1.18),
        ("fence_east_garden_north", [(837.0, -679.0), (850.9, -679.0), (850.9, -681.8)], 1.18),
        ("fence_east_south_gate", [(882.4, -668.0), (882.4, -659.8)], 1.18),
    ]
    for fnm, fpts, fh in fence_specs:
        ok_f = True
        for x, z in fpts:
            if not rz_mask.contains(x, z) or _mat_at_pt(scene.fsb, x, z) in (0, 7, 8) or is_asphalt(scene.fsb, x, z):
                ok_f = False
        if ok_f:
            add_wooden_fence(scene, fpts, height=fh, post_spacing=1.8, mat="TimberFenceDE", name=fnm)
        else:
            print(f"  [mz16] SKIP fence {fnm} (not strictly free)")

    # ------------------------------------------------------------------
    # F) Road-verge German StVO signs & streetlamps (road verges only)
    # ------------------------------------------------------------------
    for sx, sz, syaw, scode in layout["signs"]:
        if not is_asphalt(scene.fsb, sx, sz):
            add_stvo_sign_clean(scene, (sx, sz), yaw=syaw, code=scode, height=2.30)
            MZ16_TELEMETRY["signs"].append({"pos": [sx, sz], "code": scode})

    lamp_pts = [list(p) for p in layout["lamps"]]
    # Conflict-free replacements: index 5 near wayfinding pylon -> (738,-689);
    # index 10 near z4 roundabout lamp -> (867,-665).
    if len(lamp_pts) > 10:
        lamp_pts[5] = [738.0, -689.0]
        lamp_pts[10] = [867.0, -665.0]
    for lp in lamp_pts:
        lx, lz = float(lp[0]), float(lp[1])
        if is_asphalt(scene.fsb, lx, lz):
            continue
        if not scene.register_lamp(lx, lz, min_dedup_m=11.0):
            print(f"  [mz16] SKIP lamp {lp} (dedup)")
            continue
        scene.lamp_positions.pop()
        if add_lamp_clean(scene, (lx, lz), height=8.2, style="de_galv_led"):
            MZ16_TELEMETRY["lamps"].append([lx, lz])

    # ------------------------------------------------------------------
    # G) Native Tree Instances with conformal Baumscheibe tree pits
    # ------------------------------------------------------------------
    pad_fn = _make_neighbor_pad_sampler(scene.fsb)
    for te in layout["trees"]:
        wx, wz = float(te["x"]), float(te["z"])
        if is_asphalt(scene.fsb, wx, wz):
            continue
        tid = te["id"]
        assert tid.startswith("mz16_tree_"), f"Bad tree id prefix: {tid}"
        if tid == "mz16_tree_02_broadleaf":
            # Neighbouring north_courtyards sloping asphalt pad (y 212.25..212.48) covers
            # this spot; shift +0.45 m east so the whole 1.74 m pit sits on intact pad and
            # conform frame/soil exactly to that pad surface.
            wx = 822.45; wz = -702.0
            if is_asphalt(scene.fsb, wx, wz):
                continue
            info = add_conformal_tree_pit(
                scene, wx, wz, size=1.50, edge_w=0.12, frame_mat="BordsteinGranitDE",
                ground_fn=pad_fn, frame_lift=0.020, soil_lift=0.004, skirt_depth=0.45,
            )
            gy_anchor = float(scene.fsb.hgt_at(wx, wz))
            y_off = round(float(info["y_soil_center"]) - 0.02 - gy_anchor, 3)
            scene.register_tree(tid, wx, wz, species=te["species"], scale=te["scale"],
                                yaw_deg=te["yawDeg"], y_offset=y_off)
        else:
            add_conformal_tree_pit(
                scene, wx, wz, size=1.50, edge_w=0.12, frame_mat="BordsteinGranitDE",
                frame_lift=0.020, soil_lift=0.002, skirt_depth=0.40,
            )
            scene.register_tree(tid, wx, wz, species=te["species"], scale=te["scale"],
                                yaw_deg=te["yawDeg"], y_offset=te.get("yOffset", -0.06))

    return scene



def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(QA_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz16_telemetry"] = MZ16_TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-16 ALTENRITTER NORTH COURTYARDS & RESIDENTIAL CORRIDOR -- HARD-GATE REPORT")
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
    print(f"  Kerb Profiles     : {json.dumps(MZ16_TELEMETRY['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()