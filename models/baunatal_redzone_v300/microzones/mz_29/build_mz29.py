#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz29.py -- High-precision 1:1 Microzone MZ-29 (Altenbauna East Lanes,
wx in [1110, 1255], wz in [-570, -430], center 51.257107, 9.418083).

Builds the East Altenbauna residential streetscape along Bingeweg + the
disjoint West core (blueprint mask_box 1116.0..1146.5 x -551.5..-491.0):
  - 11 detailed Hessian residential buildings (THA7WindowAtlasDE recessed
    windows, pitched clay/slate roofs, chimneys, compact gutters, recessed
    entry doors, recessed steel sectional garage doors GarageDoorSteelDE,
    SpandrelPanelDE stairwell glazing, thin 0.16 m balcony slabs with slender
    galvanized picket railings).
  - Bingeweg west kerb & paver footpath (redzone_curb_smooth + strict
    fsb_kerb clearance, warm-grey paver PBR, realistic 0.13-0.19 m curb
    above the road surface; 0 wavy curbs).
  - Flush cobbled walkways / garage driveways (strictly <= +0.022 m over FSB).
  - Low sandstone garden walls with granite coping (buried skirt, colliders).
  - Dense continuous organic alpha-MASK hedges (no sawtooth gaps).
  - Grounded German streetlamps (deduped >= 10 m) and native mz29_tree_*
    manifest tree instances (0 baked 3D trees in GLB, 0 Cyrillic).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_29/build_mz29.py

Strictly ASCII / English identifiers and output (zero Cyrillic).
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
from mapkit.architecture import _face_pt, _emit_face_quad, _emit_face_box, _ensure_ccw_xz

TILES = [(401, 398), (402, 398), (401, 399), (402, 399)]
ANCHOR_XZ = (1174.2, -499.8)
RADIUS = 165.0
BBOX = (1110.0, 1255.0, -570.0, -430.0)
CENTER_LAT = 51.257107
CENTER_LON = 9.418083

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz29_altenbauna_east.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz29_manifest.json")

MZ29_TELEMETRY = {
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "parking_aprons": [],
    "hedges": [],
}


# ==============================================================================
# 1. Anti-wave Curb + Footpath (realistic 13 cm curb, strict fsb_kerb clearance)
# ==============================================================================

def _smooth_majorized_envelope(s, raw, sigma_m, clearance_floor=0.032):
    y = rcs._gaussian_smooth_arc(s, raw, sigma_m)
    y = rcs._savitzky_golay_5(s, y, passes=2)
    for _ in range(30):
        y = np.maximum(y, raw)
        y = rcs._gaussian_smooth_arc(s, y, 1.4)
    y = rcs._savitzky_golay_5(s, y, passes=2)
    y = np.maximum(y, raw)
    return y


def add_smooth_curb_and_footpath(
    scene, pts_xz, side=+1, foot_w=1.55, curb_w=0.14, curb_h=0.13,
    paver="concrete_block_de", style="granite_de", kerb_clear=0.034, name="curb",
    road_edge_offset=0.38,
):
    """
    Build a wave-free German granite curb + paver footpath.

    The top elevation is derived from the smoothed FSB road (GM_ASPHALT) edge
    profile + curb_h (13 cm realistic German curb) and majorized against the
    max ground envelope on the curb footprint with strict >= fsb_kerb + 0.032 m
    clearance.  Curvature is clamped and verified (<= 0.015 / m).
    """
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    prof = rcs.smooth_curb_profile(scene.fsb, pts, curb_h=curb_h, sigma_m=3.5, max_curv=0.015)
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

    sgn = 1.0 if float(side) >= 0.0 else -1.0

    # 1) Smooth road-edge elevation sampled slightly inside GM_ASPHALT.
    y_road_raw = np.zeros(n)
    for i, (wx, wz) in enumerate(p_xz):
        nx, nz, _, _ = normals[i]
        px = float(wx) - nx * sgn * road_edge_offset
        pz = float(wz) - nz * sgn * road_edge_offset
        y_road_raw[i] = float(rcs._sample_road_y(scene.fsb, px, pz))

    ds = max(0.35, min(1.0, float(s[-1] - s[0]) / 160.0))
    su, yu = rcs._resample_uniform(s, y_road_raw, ds)
    yu = rcs._gaussian_smooth_arc(su, yu, 3.5)
    yu = rcs._savitzky_golay_5(su, yu, passes=2)
    yu = rcs._clamp_curvature(su, yu, max_curv=0.015)
    yu = rcs._gaussian_smooth_arc(su, yu, 1.2)
    yu = rcs._clamp_curvature(su, yu, max_curv=0.015, max_iters=300)
    y_road_sm = np.interp(s, su, yu)

    # 2) Raw FSB max ground under curb footprint + envelope majorization.
    raw_fsb = np.zeros(n)
    for i, (wx, wz) in enumerate(p_xz):
        nx, nz, tx, tz = normals[i]
        vals = []
        for d in (-0.08, 0.0, 0.12, 0.24, 0.36):
            for st in (-0.25, 0.0, 0.25):
                px = float(wx) + nx * d + tx * st
                pz = float(wz) + nz * d + tz * st
                vals.append(float(scene.fsb.surface_y(px, pz, mode="max_ground")))
        raw_fsb[i] = max(vals)

    y_env = _smooth_majorized_envelope(s, raw_fsb + kerb_clear, sigma_m=3.5, clearance_floor=0.032)
    y_top = np.maximum(y_env, y_road_sm + curb_h)
    y_top = np.maximum(y_top, raw_fsb + 0.032)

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

    scene.curb_profiles.append({
        "kind": "curb_sidewalk",
        "max_curv": max_curv_fine,
        "max_curv_allowed": 0.015,
        "pts_xz": p_xz,
        "y_road": y_top - curb_h,
        "y_top": y_top,
    })
    MZ29_TELEMETRY["kerb_profiles"].append({
        "name": name,
        "max_curv_fine": round(max_curv_fine, 5),
        "max_curv_1m": round(max_curv_1m, 5),
        "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4),
        "curb_above_road_m_min": round(float(np.min(y_top - y_road_sm)), 3),
        "curb_above_road_m_max": round(float(np.max(y_top - y_road_sm)), 3),
    })

    assert max_curv_1m <= 0.015 and max_curv_fine <= 0.015, f"Wavy curb {name}: curv={max_curv_1m}/{max_curv_fine}"
    assert max_step_1m <= 0.04, f"Wavy curb {name}: step={max_step_1m}"
    assert min_gap >= 0.030, f"Curb {name} below fsb_kerb+0.03: {min_gap}"

    def emit_strip(pts_a, pts_b, mat_name):
        for i in range(n - 1):
            a0 = scene.to_local(*pts_a[i])
            a1 = scene.to_local(*pts_a[i + 1])
            b0 = scene.to_local(*pts_b[i])
            b1 = scene.to_local(*pts_b[i + 1])
            w_m = math.hypot(pts_b[i][0] - pts_a[i][0], pts_b[i][2] - pts_a[i][2])
            dl = math.hypot(a1[0] - a0[0], a1[1] - a0[1])
            e1x, e1y = a1[0] - a0[0], a1[1] - a0[1]
            e2x, e2y = b0[0] - a0[0], b0[1] - a0[1]
            cross_z = e1x * e2y - e1y * e2x
            if cross_z >= 0.0:
                pl, uv = (a0, a1, b1, b0), [(0, 0), (0, dl / scene.mesh.uv_meters),
                                            (w_m / scene.mesh.uv_meters, dl / scene.mesh.uv_meters),
                                            (w_m / scene.mesh.uv_meters, 0)]
            else:
                pl, uv = (a0, b0, b1, a1), [(0, 0), (w_m / scene.mesh.uv_meters, 0),
                                            (w_m / scene.mesh.uv_meters, dl / scene.mesh.uv_meters),
                                            (0, dl / scene.mesh.uv_meters)]
            idxs = [scene.mesh.add_vert(*p) for p in pl]
            scene.mesh.add_face(idxs, mat_name, uvs=uv, smooth=False)

    curb_out, sw_o1, sw_out, sw_bot = [], [], [], []
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz, _, _ = normals[i]
        nxs, nzs = nx * sgn, nz * sgn
        yt = float(y_top[i])
        yb = float(raw_fsb[i] - 0.24)
        curb_out.append((wx + nxs * curb_w, yt, wz + nzs * curb_w))
        sw_o1.append((wx + nxs * curb_w, yt - 0.012, wz + nzs * curb_w))
        sw_out.append((wx + nxs * foot_w, yt + 0.006, wz + nzs * foot_w))
        sw_bot.append((wx + nxs * foot_w, yb, wz + nzs * foot_w))
    curb_in = [(float(p_xz[i, 0]), float(y_top[i]), float(p_xz[i, 1])) for i in range(n)]

    emit_strip(curb_in, curb_out, style)
    in_bot = [(float(p_xz[i, 0]), float(raw_fsb[i] - 0.20), float(p_xz[i, 1])) for i in range(n)]
    for i in range(n - 1):
        t0 = scene.to_local(*curb_in[i]); t1 = scene.to_local(*curb_in[i + 1])
        b0 = scene.to_local(*in_bot[i]); b1 = scene.to_local(*in_bot[i + 1])
        dl = math.hypot(t1[0] - t0[0], t1[1] - t0[1]) / scene.mesh.uv_meters
        hh = abs(t0[2] - b0[2]) / scene.mesh.uv_meters
        nx, nz, _, _ = normals[i]
        ox, oy = -nx * sgn, nz * sgn
        e1 = (t1[0] - t0[0], t1[1] - t0[1], t1[2] - t0[2])
        e2 = (b0[0] - t0[0], b0[1] - t0[1], b0[2] - t0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        if fnx * ox + fny * oy >= 0.0:
            pts = (t0, t1, b1, b0)
            uvs = [(0, 0), (dl, 0), (dl, hh), (0, hh)]
        else:
            pts = (t0, b0, b1, t1)
            uvs = [(0, 0), (0, hh), (dl, hh), (dl, 0)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], style, uvs=uvs, smooth=False)

    emit_strip(sw_o1, sw_out, paver)
    for i in range(n - 1):
        t0 = scene.to_local(*sw_out[i]); t1 = scene.to_local(*sw_out[i + 1])
        b0 = scene.to_local(*sw_bot[i]); b1 = scene.to_local(*sw_bot[i + 1])
        dl = math.hypot(t1[0] - t0[0], t1[1] - t0[1]) / scene.mesh.uv_meters
        hh = abs(t0[2] - b0[2]) / scene.mesh.uv_meters
        nx, nz, _, _ = normals[i]
        ox, oy = nx * sgn, -nz * sgn
        e1 = (t1[0] - t0[0], t1[1] - t0[1], t1[2] - t0[2])
        e2 = (b0[0] - t0[0], b0[1] - t0[1], b0[2] - t0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        if fnx * ox + fny * oy >= 0.0:
            pts = (t0, t1, b1, b0)
            uvs = [(0, 0), (dl, 0), (dl, hh), (0, hh)]
        else:
            pts = (t0, b0, b1, t1)
            uvs = [(0, 0), (0, hh), (dl, hh), (dl, 0)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], paver, uvs=uvs, smooth=False)

    for end_i, sgn_t in ((0, -1.0), (n - 1, 1.0)):
        nx, nz, tx, tz = normals[end_i]
        ox_w = -tx * sgn_t
        oz_w = -tz * sgn_t
        pts_w = [
            (curb_in[end_i][0], y_top[end_i], curb_in[end_i][2]),
            (curb_out[end_i][0], y_top[end_i], curb_out[end_i][2]),
            (sw_out[end_i][0], y_top[end_i] + 0.006, sw_out[end_i][2]),
            (curb_in[end_i][0], raw_fsb[end_i] - 0.24, curb_in[end_i][2]),
            (sw_out[end_i][0], raw_fsb[end_i] - 0.24, sw_out[end_i][2]),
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
            qpts = ql if (fnx * ox_w + fny * oz_w >= 0.0) else [ql[0], ql[3], ql[2], ql[1]]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in qpts], style,
                                uvs=[(0, 0), (0.2, 0), (0.2, 0.5), (0, 0.5)], smooth=False)

    return prof


# ==============================================================================
# 2. Retaining Wall (sandstone blocks, buried skirt, collider)
# ==============================================================================

def add_retaining_wall(scene, pts_xz, thickness=0.34, top_offset=0.22, min_height=0.70,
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
# 3. Flush Cobble Walkway / Driveway Apron (strictly <= +0.022 m above FSB)
# ==============================================================================

def _emit_apron_grid(scene, pts, mat, name, lift=0.020):
    """Emit a dense terrain-hugging apron grid with perimeter skirts buried below ground.
    pts is a 2D list of (wx, wz); interior vertex heights are exact local max ground + lift
    (clamped <= 0.024 m above ground); edges have downturned skirts to ground - 0.22 m."""
    fsb = scene.fsb
    nu = len(pts) - 1
    nv = len(pts[0]) - 1
    inv_uv = 1.0 / scene.mesh.uv_meters
    ys = [[0.0] * (nv + 1) for _ in range(nu + 1)]
    max_above = 0.0
    for i in range(nu + 1):
        for j in range(nv + 1):
            x, z = pts[i][j]
            base = float(sample_ground_y(fsb, x, z))
            hh = float(fsb.hgt_at(x, z))
            g = base
            # exact ground max from local triangles (guard +-1.2 m)
            cell = float(fsb.cell_size)
            cx = int(math.floor(x / cell)); cz = int(math.floor(z / cell))
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for tid in fsb.grid.get((cx + dx, cz + dz), ()):
                        if fsb.tri_mats[tid] == 0:
                            continue
                        yy = fsb._bary_tri_y(fsb.tris[tid], x, z)
                        if yy is not None:
                            yy = float(yy)
                            if hh - 2.0 <= yy <= hh + 1.2 and yy > g:
                                g = yy
            yv = g + lift
            ys[i][j] = yv
            d = yv - g
            if d > max_above:
                max_above = d
    for i in range(nu):
        for j in range(nv):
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
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l10, l11, l01)], mat, uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l01, l11, l10)], mat,
                                    uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)

    def skirt_edge(x0, yt0, z0, x1, yt1, z1, sacc):
        yb0 = min(yt0 - 0.06, float(sample_ground_y(fsb, x0, z0)) - 0.22)
        yb1 = min(yt1 - 0.06, float(sample_ground_y(fsb, x1, z1)) - 0.22)
        q = [scene.to_local(x0, yt0, z0), scene.to_local(x1, yt1, z1),
             scene.to_local(x1, yb1, z1), scene.to_local(x0, yb0, z0)]
        el = math.hypot(x1 - x0, z1 - z0)
        u0 = sacc * inv_uv; u1 = (sacc + el) * inv_uv
        v1 = max(0.06, (max(yt0, yt1) - min(yb0, yb1)) * inv_uv)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in q], mat,
                            uvs=[(u0, 0.0), (u1, 0.0), (u1, v1), (u0, v1)], smooth=False)
        return sacc + el

    sa = 0.0
    for i in range(nu):
        sa = skirt_edge(pts[i][0][0], ys[i][0], pts[i][0][1], pts[i + 1][0][0], ys[i + 1][0], pts[i + 1][0][1], sa)
    for i in range(nu):
        sa = skirt_edge(pts[i][nv][0], ys[i][nv], pts[i][nv][1], pts[i + 1][nv][0], ys[i + 1][nv], pts[i + 1][nv][1], sa)
    for j in range(nv):
        sa = skirt_edge(pts[0][j][0], ys[0][j], pts[0][j][1], pts[0][j + 1][0], ys[0][j + 1], pts[0][j + 1][1], sa)
    for j in range(nv):
        sa = skirt_edge(pts[nu][j][0], ys[nu][j], pts[nu][j][1], pts[nu][j + 1][0], ys[nu][j + 1], pts[nu][j + 1][1], sa)
    xs = [p[0] for row in pts for p in row]
    zs = [p[1] for row in pts for p in row]
    return max_above, [min(xs), max(xs), min(zs), max(zs)]


def add_flush_cobble_apron(scene, rect_xz, mat="cobble_cool_de", grid_step=0.5, name="apron"):
    """Dense terrain-hugging cobble apron (<= +0.022 m above FSB) with grounded skirts."""
    x0, x1, z0, z1 = [float(v) for v in rect_xz]
    step = min(float(grid_step), 0.5)
    nx = max(2, int(math.ceil((x1 - x0) / step)))
    nz = max(2, int(math.ceil((z1 - z0) / step)))
    pts = [[(x0 + (x1 - x0) * i / nx, z0 + (z1 - z0) * j / nz) for j in range(nz + 1)] for i in range(nx + 1)]
    max_above, uaabb = _emit_apron_grid(scene, pts, mat, name, lift=0.020)
    scene.parking_surfaces.append({
        "uaabb": uaabb,
        "max_above_fsb_m": round(max_above, 4),
        "bays": 0,
        "samples": [],
    })
    MZ29_TELEMETRY["parking_aprons"].append({"name": name, "rect": [round(v, 2) for v in uaabb], "max_above_fsb_m": round(max_above, 4)})


def add_oriented_apron(scene, p0_xz, p1_xz, width=1.35, mat="cobble_cool_de", name="walkway", step=0.5):
    """Oriented rectangular dense terrain-hugging cobble apron from p0 to p1 with width `width`."""
    x0, z0 = float(p0_xz[0]), float(p0_xz[1])
    x1, z1 = float(p1_xz[0]), float(p1_xz[1])
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 0.3:
        return
    ux, uz = (x1 - x0) / L, (z1 - z0) / L
    nx, nz = -uz, ux
    hw = 0.5 * width
    step = min(float(step), 0.5)
    nu = max(2, int(math.ceil(L / step)))
    nv = max(2, int(math.ceil(width / step)))
    grid = []
    for i in range(nu + 1):
        t = i / nu
        row = []
        for j in range(nv + 1):
            s = -hw + width * j / nv
            wx = x0 + (x1 - x0) * t + nx * s
            wz = z0 + (z1 - z0) * t + nz * s
            row.append((wx, wz))
        grid.append(row)
    max_above, uaabb = _emit_apron_grid(scene, grid, mat, name, lift=0.020)
    scene.parking_surfaces.append({
        "uaabb": uaabb,
        "max_above_fsb_m": round(max_above, 4),
        "bays": 0,
        "samples": [],
    })
    MZ29_TELEMETRY["parking_aprons"].append({
        "name": name,
        "rect": [round(v, 2) for v in uaabb],
        "max_above_fsb_m": round(max_above, 4),
    })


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
    for ox in (-0.14, 0.14):
        c_loc = scene.to_local(cx + ox, y_top + 0.08, cz)
        scene.mesh.add_cylinder_world(c_loc[0], c_loc[1], c_loc[2], c_loc[2] + 0.42, 0.095, "roof_clay_de", segs=8, cap_top=True)
    MZ29_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})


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
                            frame_mat="DarkMetalFrameDE", door_mat=None,
                            with_canopy=True, timber=False):
    """
    Crisp German recessed entry portal with ZERO stucco bleed-through.

    All portal/leaf geometry is placed strictly IN FRONT of the solid exterior
    wall plane (out_d >= +0.020 m):
      - Protruding 0.11 m anthracite/granite portal reveal + stone surround
      - Anthracite or warm-timber door leaf with vertical frosted-glass insert,
        brushed aluminum kickplate, stainless pull handle, 4-panel frame
      - Symmetric rain canopy (Vordach) centered exactly on the doorway u_c
      - Stone entry steps descending to local ground
    """
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    d_face = 0.025
    d_leaf = 0.045
    d_trim = 0.065
    d_port = 0.11
    portal_mat = "PortalAnthraciteDE"
    leaf_mat = "DoorTimberDE" if timber else "DoorAnthraciteDE"

    # 1) Protruding stone surround jambs + lintel + threshold (all >= +0.025 m)
    for su0, su1 in ((u0 - 0.18, u0), (u1, u1 + 0.18)):
        _emit_face_box(scene, fr, su0, su1, y0, y1 + 0.18, 0.0, d_port, "granite_de")
    _emit_face_box(scene, fr, u0 - 0.20, u1 + 0.20, y1, y1 + 0.20, 0.0, d_port + 0.015, "granite_de")
    _emit_face_box(scene, fr, u0 - 0.05, u1 + 0.05, y0 - 0.05, y0 + 0.045, 0.0, 0.26, "granite_de")

    # 2) Dark anthracite portal recess panel backing (at +0.026..0.034 in front of wall)
    _emit_face_quad(scene, fr, u0, u1, y0 + 0.03, y1 - 0.01, d_face, portal_mat)

    # 3) Door leaf (anthracite or warm timber) + vertical frosted glass insert + kickplate + pull handle
    leaf_u0, leaf_u1 = u0 + 0.045, u1 - 0.045
    _emit_face_quad(scene, fr, leaf_u0, leaf_u1, y0 + 0.145, y1 - 0.045, d_leaf, leaf_mat)
    # Vertical frosted-glass insert in upper-middle of leaf
    ins_u0, ins_u1 = u_c - 0.115, u_c + 0.115
    _emit_face_quad(scene, fr, ins_u0, ins_u1, y0 + 1.02, y0 + 2.00, d_leaf + 0.008, "DoorFrostGlassDE")
    # Frosted glass frame strips
    for fu0, fu1 in ((ins_u0 - 0.032, ins_u0), (ins_u1, ins_u1 + 0.032)):
        _emit_face_quad(scene, fr, fu0, fu1, y0 + 0.99, y0 + 2.03, d_leaf + 0.012, "DarkMetalFrameDE")
    for fy0, fy1 in ((y0 + 0.99, y0 + 1.02), (y0 + 2.00, y0 + 2.03)):
        _emit_face_quad(scene, fr, ins_u0 - 0.032, ins_u1 + 0.032, fy0, fy1, d_leaf + 0.012, "DarkMetalFrameDE")
    # Brushed aluminum kickplate across bottom of leaf
    _emit_face_quad(scene, fr, leaf_u0 + 0.035, leaf_u1 - 0.035, y0 + 0.21, y0 + 0.47, d_leaf + 0.010, "BrushedSteelDE")
    # Horizontal lower panel grooves
    for gy in (y0 + 0.66, y0 + 0.86):
        _emit_face_box(scene, fr, leaf_u0 + 0.06, leaf_u1 - 0.06, gy - 0.014, gy + 0.014, d_leaf, d_leaf + 0.018, "DarkMetalFrameDE")
    # Stainless steel vertical pull handle on the latch side (right)
    h_u = leaf_u1 - 0.165
    _emit_face_box(scene, fr, h_u - 0.022, h_u + 0.022, y0 + 0.88, y0 + 1.34, d_leaf + 0.005, d_leaf + 0.072, "BrushedSteelDE")
    for hy in (y0 + 0.94, y0 + 1.28):
        _emit_face_box(scene, fr, h_u - 0.018, h_u + 0.018, hy - 0.018, hy + 0.018, d_leaf + 0.002, d_leaf + 0.050, "BrushedSteelDE")

    # 4) Slim anthracite door frame on top of portal backing (+0.055..0.085)
    for fu0, fu1 in ((u0, u0 + 0.045), (u1 - 0.045, u1)):
        _emit_face_box(scene, fr, fu0, fu1, y0 + 0.04, y1, d_face, d_trim + 0.015, frame_mat)
    _emit_face_box(scene, fr, u0, u1, y1 - 0.045, y1, d_face, d_trim + 0.015, frame_mat)

    # 5) Narrow vertical frosted sidelight on door latch side (inside portal)
    side_u0, side_u1 = leaf_u1 + 0.035, u1 - 0.025
    if side_u1 - side_u0 > 0.11:
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.20, y1 - 0.12, d_leaf, "DoorFrostGlassDE")
        _emit_face_box(scene, fr, side_u0 - 0.018, side_u0 + 0.010, y0 + 0.17, y1 - 0.09, d_face, d_trim, frame_mat)
        _emit_face_box(scene, fr, side_u1 - 0.010, side_u1 + 0.018, y0 + 0.17, y1 - 0.09, d_face, d_trim, frame_mat)

    # 6) Stone entry steps descending to local terrain
    for step_i, (dz0, dz1, dy) in enumerate(((0.24, 0.56, -0.15), (0.56, 0.90, -0.30))):
        _emit_face_box(scene, fr, u0 - 0.22 - 0.10 * step_i, u1 + 0.22 + 0.10 * step_i,
                       bld.ground_y_min - 0.35, y0 + dy, dz0, dz1, "granite_de")

    # 7) Rain canopy (Vordach) centered strictly on doorway centerline u_c
    if with_canopy:
        cw = width * 0.5 + 0.34  # symmetric half-width around u_c
        cy0, cy1 = y1 + 0.22, y1 + 0.30
        _emit_face_box(scene, fr, u_c - cw, u_c + cw, cy0, cy1, 0.0, 1.04, "roof_metal_de")
        _emit_face_box(scene, fr, u_c - cw - 0.02, u_c + cw + 0.02, cy1, cy1 + 0.035, 0.0, 1.07, "PortalAnthraciteDE")
        # Two symmetric anthracite brackets
        for bu in (u_c - cw + 0.16, u_c + cw - 0.16):
            _emit_face_box(scene, fr, bu - 0.032, bu + 0.032, y1 - 0.30, cy0 + 0.01, 0.04, 0.86, "PortalAnthraciteDE")
            _emit_face_box(scene, fr, bu - 0.048, bu + 0.048, y1 - 0.02, cy0 + 0.02, 0.04, 0.94, "PortalAnthraciteDE")
    MZ29_TELEMETRY["bldg_custom_details"].append({
        "building": bld.name, "detail": "recessed_door", "face": face, "u": round(u_c, 2),
        "style": ("timber" if timber else "anthracite"),
    })


def add_recessed_garage_door(scene, bld, face, center_u, width=2.55, height=2.15):
    """
    Ribbed steel sectional garage door (GarageDoorSteelDE) strictly IN FRONT of
    the solid exterior wall plane (panel at +0.028..0.045 m) framed by a
    protruding 0.11 m concrete/anthracite portal surround so horizontal ribs are
    100% visible with crisp shadows and zero stucco bleed-through.
    """
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    d_panel = 0.030
    d_rib = 0.048
    d_port = 0.115
    # Protruding portal jambs + lintel (concrete surround)
    _y_port_bot = float(getattr(bld, "ground_y_min", y0 - 0.6)) - 0.35
    for su0, su1 in ((u0 - 0.18, u0), (u1, u1 + 0.18)):
        _emit_face_box(scene, fr, su0, su1, min(y0 - 0.05, _y_port_bot), y1 + 0.20, 0.0, d_port, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.20, u1 + 0.20, y1, y1 + 0.20, 0.0, d_port + 0.015, "granite_de")
    # Anthracite inner reveal linner at +0.022
    _emit_face_quad(scene, fr, u0, u1, y0, y1, 0.022, "PortalAnthraciteDE")
    # Ribbed steel sectional door panel strictly in front of wall
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, y0 + 0.02, y1 - 0.02, d_panel, "GarageDoorSteelDE")
    # Prominent horizontal rib highlight bars + shadow gaps (4 sections)
    for k in range(1, 5):
        yr = y0 + height * k / 4.0
        _emit_face_box(scene, fr, u0 + 0.035, u1 - 0.035, yr - 0.035, yr + 0.035, d_panel + 0.002, d_rib + 0.010, "GalvSteelDE")
        _emit_face_box(scene, fr, u0 + 0.045, u1 - 0.045, yr - 0.075, yr - 0.042, d_panel + 0.002, d_rib, "DarkMetalFrameDE")
    # Bottom rubber seal + ground threshold
    _emit_face_box(scene, fr, u0, u1, y0 - 0.035, y0 + 0.06, 0.0, d_port + 0.02, "granite_de")
    # Small central lift handle
    _emit_face_box(scene, fr, u_c - 0.13, u_c + 0.13, y0 + 0.32, y0 + 0.38, d_panel, d_rib + 0.03, "BrushedSteelDE")
    # Vertical steel stiles welding all horizontal ribs to panel + grounded portal jambs
    y_embed = float(getattr(bld, "ground_y_min", y0 - 0.6)) - 0.35
    for st_u0, st_u1 in ((u0 + 0.035, u0 + 0.11), (u1 - 0.11, u1 - 0.035)):
        _emit_face_box(scene, fr, st_u0, st_u1, min(y0 - 0.05, y_embed), y1 - 0.02, d_panel, d_rib + 0.012, "GalvSteelDE")
    MZ29_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "garage_door", "face": face, "u": round(u_c, 2)})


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
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_l, p_r, p_m)], self.wall_mat,
                         uvs=[(0, 0), (1, 0), (0.5, 0.8)], smooth=False)
    else:
        _emit_face_quad(sc, fr, u0, u1, y1, top_y, 0.04, fmat)
        _emit_face_quad(sc, fr, u0 - 0.02, u1 + 0.02, top_y, top_y + 0.06, 0.06, "granite_de")


def compact_emit_balcony_door_and_slab(self, fr, uc, dy0, ww, dh, cfg):
    sc = self.scene
    fmat = cfg["frame_mat"]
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
    slab_mat = "concrete_conc" if "concrete" in cfg["style"] else "plinth_dark_de"

    # Thin German balcony slab: 0.16 m total thickness (top at floor_y, bottom at floor_y - 0.16)
    slab_thick = 0.16
    p00 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, 0.0))
    p10 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, 0.0))
    p11 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, depth))
    p01 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, depth))
    e1x, e1y = p10[0] - p00[0], p10[1] - p00[1]
    e2x, e2y = p01[0] - p00[0], p01[1] - p00[1]
    q = (p00, p10, p11, p01) if (e1x * e2y - e1y * e2x) >= 0 else (p00, p01, p11, p10)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q], slab_mat,
                     uvs=[(0, 0), (1.8, 0), (1.8, 1.1), (0, 1.1)], smooth=False)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - slab_thick, floor_y, depth, slab_mat)
    _emit_depth_quad(sc, fr, slab_u0, floor_y - slab_thick, floor_y, 0.0, depth, slab_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1, floor_y - slab_thick, floor_y, 0.0, depth, slab_mat, facing_u_sign=-1.0)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - slab_thick - 0.11, floor_y - slab_thick, depth - 0.10, slab_mat)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - slab_thick, floor_y - slab_thick + 0.02, depth + 0.008, "granite_de")

    ph = float(cfg["parapet_h"])
    y_rb = floor_y
    y_rt = floor_y + ph
    if cfg["style"] == "chamfered_concrete":
        pw = 0.12
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb, y_rt, depth - pw, slab_mat)
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt, y_rt + 0.04, depth - pw - 0.015, "granite_de")
        _emit_hdepth_quad(sc, fr, slab_u0, slab_u1, y_rt + 0.04, depth - pw - 0.015, depth, "granite_de", facing_y_sign=+1.0)
        _emit_depth_quad(sc, fr, slab_u0, y_rb, y_rt, 0.0, depth - 0.02, slab_mat, facing_u_sign=+1.0)
        _emit_depth_quad(sc, fr, slab_u1, y_rb, y_rt, 0.0, depth - 0.02, slab_mat, facing_u_sign=-1.0)
    else:
        # Slender galvanized metal picket railing on all 3 sides.
        # Card geometry uses vertical planes: u_vec along facade (horizontal),
        # v_vec purely vertical (+Z) so pickets never lean at 45 degrees.
        d_out = depth + 0.015
        # Outer front picket railing: top & bottom rails + dense vertical pickets (0.14 m spacing)
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt - 0.045, y_rt, d_out, "GalvSteelDE")
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb + 0.10, y_rb + 0.14, d_out, "GalvSteelDE")
        nb = max(6, int(round((slab_u1 - slab_u0) / 0.14)))
        for k in range(nb + 1):
            ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
            _emit_face_quad(sc, fr, ub - 0.011, ub + 0.011, y_rb, y_rt, d_out, "GalvSteelDE")
        # Side picket railings using properly oriented vertical planes (depth axis horizontal, Z vertical)
        for side_u, sgn in ((slab_u0, -1.0), (slab_u1, 1.0)):
            p_top_a = sc.to_local(*_face_pt(fr, side_u, y_rt, 0.06))
            p_top_b = sc.to_local(*_face_pt(fr, side_u, y_rt, depth))
            p_bot_a = sc.to_local(*_face_pt(fr, side_u, y_rt - 0.045, 0.06))
            p_bot_b = sc.to_local(*_face_pt(fr, side_u, y_rt - 0.045, depth))
            # helper for vertical side plane quad (along d, vertical y)
            def side_quad(d0, d1, ya, yb, matn="GalvSteelDE"):
                a = sc.to_local(*_face_pt(fr, side_u, ya, d0))
                b = sc.to_local(*_face_pt(fr, side_u, ya, d1))
                c = sc.to_local(*_face_pt(fr, side_u, yb, d1))
                d = sc.to_local(*_face_pt(fr, side_u, yb, d0))
                e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
                e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
                nx = e1[1] * e2[2] - e1[2] * e2[1]
                ny = e1[2] * e2[0] - e1[0] * e2[2]
                tx, ty = fr["ux"], -fr["uz"]
                if nx * tx * sgn + ny * ty * sgn >= 0.0:
                    pts = (a, b, c, d)
                else:
                    pts = (a, d, c, b)
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], matn,
                                 uvs=[(0, 0), (0.6, 0), (0.6, 0.6), (0, 0.6)], smooth=False)
            # top rail, mid rail, bottom rail
            side_quad(0.06, depth, y_rt - 0.045, y_rt)
            side_quad(0.06, depth, y_rb + 0.55, y_rb + 0.585)
            side_quad(0.06, depth, y_rb + 0.10, y_rb + 0.14)
            nd = max(4, int(round((depth - 0.06) / 0.16)))
            for k in range(nd + 1):
                dd = 0.06 + (depth - 0.06) * k / nd
                side_quad(dd, dd + 0.016, y_rb, y_rt)

    if cfg["flowers"] in ("lush", "normal", "planters"):
        plen = (slab_u1 - slab_u0) * 0.66
        p0 = uc - plen * 0.5
        _emit_face_quad(sc, fr, p0, p0 + plen, y_rt - 0.04, y_rt + 0.10, depth - 0.04, "plinth_dark_de")
        nc = max(3, int(plen / 0.60)) if cfg["flowers"] == "lush" else max(2, int(plen / 0.85))
        for k in range(nc):
            uf = p0 + 0.12 + (plen - 0.24) * k / max(1, nc - 1)
            c_loc = sc.to_local(*_face_pt(fr, uf, y_rt + 0.14, depth - 0.14))
            yaw_c = k * 0.7
            sc.add_foliage_card(c_loc, (math.cos(yaw_c), math.sin(yaw_c), 0.15), (-math.sin(yaw_c) * 0.6, math.cos(yaw_c) * 0.6, 0.95),
                                0.22, 0.20, mat_name="BotanicalLeafMaskDE")


def install_compact_architecture():
    import mapkit.architecture as mk_arch
    from mapkit.architecture import BuildingHandle
    mk_arch._emit_window_recessed = compact_window_recessed
    BuildingHandle._emit_stairwell_bay = compact_emit_stairwell_bay
    BuildingHandle._emit_balcony_door_and_slab = compact_emit_balcony_door_and_slab


def add_compact_hedge(scene, pts_xz, height=0.98, width=0.62, seed=42, spacing=0.44):
    """Compact trimmed German garden hedge built STRICTLY from alphaMode=MASK botanical
    leaf cards: 4 layers per station (2 sides + 1 perpendicular cross + 1 crown),
    zero opaque cores, all card bottoms buried 0.35 m below lowest local ground."""
    import random
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    rng = random.Random(int(seed))
    spacing = min(float(spacing), 0.55)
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
            if is_asphalt(scene.fsb, wx, wz):
                raise RuntimeError(f"Hedge on asphalt ({wx:.2f},{wz:.2f})")
            gy = sample_ground_y(scene.fsb, wx, wz)
            gmin = gy
            for ox in (-0.75, -0.375, 0.0, 0.375, 0.75):
                for oz in (-0.75, -0.375, 0.0, 0.375, 0.75):
                    gmin = min(gmin, float(sample_ground_y(scene.fsb, wx + ox, wz + oz)))
            samples.append((wx, wz, gy, gmin))
    if len(samples) < 2:
        return
    n_s = len(samples)

    def add_vertical_card(px, y_bot, y_top, pz, dir_local, half_u, mat_c):
        py_c = 0.5 * (y_bot + y_top)
        hv = 0.5 * (y_top - y_bot)
        scene.add_foliage_card(scene.to_local(px, py_c, pz),
                               (dir_local[0], dir_local[1], 0.0), (0.0, 0.0, 1.0),
                               half_u, hv, mat_name=mat_c)

    half_u_side = max(0.34, 0.66 * spacing)
    for idx, (wx, wz, gy, gmin) in enumerate(samples):
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        tan_l = (ux, -uz)
        nor_l = (nx, -nz)
        y_bot = gmin - 0.35
        y_top = gy + height + 0.03
        for side in (-1.0, 1.0):
            lat = side * (0.5 * width * 0.86 + rng.uniform(-0.015, 0.02))
            px = wx + nx * lat + ux * rng.uniform(-0.04, 0.04)
            pz = wz + nz * lat + uz * rng.uniform(-0.04, 0.04)
            ang = rng.uniform(-0.14, 0.14)
            ca, sa = math.cos(ang), math.sin(ang)
            dir_l = (tan_l[0] * ca - tan_l[1] * sa, tan_l[0] * sa + tan_l[1] * ca)
            mat_c = "BotanicalLeafMaskDE" if ((idx + int(side)) % 2 == 0) else "BotanicalLeafDarkDE"
            add_vertical_card(px, y_bot, y_top, pz, dir_l, half_u_side, mat_c)
        px = wx + nx * rng.uniform(-0.02, 0.02)
        pz = wz + nz * rng.uniform(-0.02, 0.02)
        ang = rng.uniform(-0.12, 0.12)
        ca, sa = math.cos(ang), math.sin(ang)
        dir_l = (nor_l[0] * ca - nor_l[1] * sa, nor_l[0] * sa + nor_l[1] * ca)
        add_vertical_card(px, y_bot, y_top, pz, dir_l,
                          max(0.28, 0.5 * width * 0.72),
                          "BotanicalLeafMaskDE" if idx % 2 == 0 else "BotanicalLeafDarkDE")
        dg = (tan_l[0] + nor_l[0], tan_l[1] + nor_l[1])
        dl = math.hypot(dg[0], dg[1]) or 1.0
        add_vertical_card(px, y_bot, y_top + 0.02, pz, (dg[0] / dl, dg[1] / dl),
                          max(0.28, 0.5 * width * 0.72),
                          "BotanicalLeafMaskDE" if idx % 2 == 0 else "BotanicalLeafDarkDE")
    for idx, sgn in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz, gy, gmin = samples[idx]
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        ex = wx + ux * sgn * 0.05
        ez = wz + uz * sgn * 0.05
        add_vertical_card(ex, gmin - 0.35, gy + height + 0.03, ez, (nx, -nz),
                          max(0.28, 0.5 * width * 0.72), "BotanicalLeafMaskDE")
    MZ29_TELEMETRY["hedges"].append({"name": "hedge", "height": height, "width": width, "stations": n_s, "card_only": True})


# ==============================================================================
# 5. Native Tree Registration with mz29_tree_* Prefix
# ==============================================================================

def add_mz29_tree(scene, idx, pos_xz, species="linden", scale=0.82, yaw_deg=0.0, y_offset=-0.06):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        raise RuntimeError(f"Tree {idx} placed on live asphalt: ({wx}, {wz})")
    tid = f"mz29_tree_{idx:02d}_{species}"
    return scene.register_tree(tid, wx, wz, species=species, scale=scale, yaw_deg=yaw_deg, y_offset=y_offset)


# ==============================================================================
# 6. Build Full MZ-29 Scene
# ==============================================================================

def footprint_rotated(cx, cz, L, W, yaw_deg):
    """Return world-XZ rectangle footprint in physical CCW order for rotated house."""
    ca, sa = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    hl, hw = 0.5 * L, 0.5 * W
    raw = [(cx + su * ca - sv * sa, cz + su * sa + sv * ca) for su, sv in ((-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw))]
    return raw[::-1]


def build_scene():
    install_compact_architecture()
    scene = MapScene(
        name="bz_mz29_altenbauna_east",
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    print(f"  [mz29] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")

    # Extra opaque PBR-free solid materials for crisp R2 visual details
    scene.mat_bank.register_solid_mat("PortalAnthraciteDE", (0.075, 0.080, 0.092), 0.66, 0.05, 0.26)
    scene.mat_bank.register_solid_mat("DoorAnthraciteDE", (0.028, 0.032, 0.040), 0.40, 0.18, 0.40)
    scene.mat_bank.register_solid_mat("DoorTimberDE", (0.165, 0.078, 0.036), 0.56, 0.0, 0.24)
    scene.mat_bank.register_solid_mat("DoorFrostGlassDE", (0.32, 0.40, 0.44), 0.22, 0.08, 0.58)
    scene.mat_bank.register_solid_mat("BrushedSteelDE", (0.62, 0.64, 0.68), 0.28, 0.82, 0.52)

    # ------------------------------------------------------------------
    # A) Bingeweg west kerb & paver footpath (edge derived from exact FSB
    #    GM_ASPHALT boundary, offset 0.10 m west of asphalt; wave-free)
    # ------------------------------------------------------------------
    bingeweg_edge = [
        (1232.666, -540.0), (1232.401, -538.0), (1232.136, -536.0), (1231.924, -534.0),
        (1232.131, -532.0), (1232.501, -530.0), (1232.870, -528.0), (1232.535, -526.0),
        (1231.503, -524.0), (1230.922, -522.0), (1230.488, -520.0), (1230.045, -518.0),
        (1229.594, -516.0), (1229.156, -514.0), (1228.719, -512.0), (1228.280, -510.0),
        (1227.838, -508.0), (1227.443, -506.0), (1227.050, -504.0), (1226.657, -502.0),
        (1226.264, -500.0), (1225.871, -498.0), (1225.527, -496.0), (1225.190, -494.0),
        (1224.860, -492.0), (1224.520, -490.0), (1224.100, -488.0), (1223.570, -486.0),
        (1223.040, -484.0), (1222.130, -482.0), (1221.040, -480.0), (1219.950, -478.0),
        (1218.850, -476.0), (1217.750, -474.0),
    ]
    curb_pts = []
    for i, (x, z) in enumerate(bingeweg_edge):
        i0, i1 = max(0, i - 1), min(len(bingeweg_edge) - 1, i + 1)
        tx = bingeweg_edge[i1][0] - bingeweg_edge[i0][0]
        tz = bingeweg_edge[i1][1] - bingeweg_edge[i0][1]
        tl = math.hypot(tx, tz)
        nx, nz = -tz / tl, tx / tl
        curb_pts.append((x + nx * 0.10, z + nz * 0.10))
    add_smooth_curb_and_footpath(
        scene, curb_pts, side=+1, foot_w=1.55, curb_w=0.14, curb_h=0.13,
        paver="concrete_block_de", style="granite_de", name="K1_Bingeweg_west",
        road_edge_offset=0.38,
    )

    # ------------------------------------------------------------------
    # B) Oriented Rotated Footprints & 11 Detailed Hessian Houses
    # ------------------------------------------------------------------
    HOUSES = {
        "W1": (1128.6, -511.4, 10.0, 7.2, 114.0),
        "W2": (1122.2, -524.2, 10.0, 7.2, 114.0),
        "W3": (1134.2, -524.2, 10.0, 7.2, 114.0),
        "W4": (1140.6, -507.4, 10.0, 7.2, 114.0),
        "W5": (1138.2, -537.0, 9.2, 6.8, 114.0),
        "W6": (1126.2, -538.6, 10.0, 7.2, 114.0),
        "E1": (1217.0, -490.0, 10.5, 7.8, 108.0),
        "E7": (1212.0, -477.0, 10.0, 7.5, 108.0),
        "E2": (1210.5, -534.0, 10.5, 7.8, 108.0),
        "E4": (1206.0, -514.5, 9.8, 7.4, 108.0),
        "E8": (1194.0, -505.5, 9.5, 7.2, 108.0),
    }
    FACE_INDEX = {"W": 0, "S": 1, "E": 2, "N": 3}

    def face_point(name, face, u, d=0.0):
        cx, cz, L, W, yaw = HOUSES[name]
        fp = footprint_rotated(cx, cz, L, W, yaw)
        idx = FACE_INDEX[face]
        p0, p1 = fp[idx], fp[(idx + 1) % 4]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        Lh = math.hypot(dx, dz)
        ux, uz = dx / Lh, dz / Lh
        nx, nz = -uz, ux
        return (p0[0] + ux * u + nx * d, p0[1] + uz * u + nz * d)

    def make_house(
        key, name, floors, floor_h, roof, roof_mat, wall_mat, plinth_h,
        front_bays_upper, front_bays_ground, side_bays,
        door_u=3.2, chim_uv=(0.5, 0.5), gutter_faces=("E", "W"), stair_face=None,
        stair_u=None, stair_top="semicircular_arch", balcony_bays=(),
        balcony_floors=(), garage_face=None, garage_u=None, curtain_face=None,
        door_canopy=True, balcony_depth=0.95, balcony_style="metal_picket",
        chim_inside=(-1.4, 0.0), door_timber=False, front_face="E",
    ):
        cx, cz, L, W, yaw = HOUSES[key]
        fp = footprint_rotated(cx, cz, L, W, yaw)
        # Ground envelope across rotated footprint: keep plinth clear of highest local FSB ground
        gmin_e = float(footprint_min_ground_y(scene.fsb, cx, cz, footprint_r=1.0))
        gsamp = [(cx, cz)] + list(fp)
        for _i in range(4):
            _a, _b = fp[_i], fp[(_i + 1) % 4]
            gsamp.append((0.5 * (_a[0] + _b[0]), 0.5 * (_a[1] + _b[1])))
        for px, pz in gsamp:
            gmin_e = min(gmin_e, float(footprint_min_ground_y(scene.fsb, px, pz, footprint_r=0.8)))
        gmax_e = max(float(sample_ground_y(scene.fsb, px, pz)) for px, pz in gsamp)
        plinth_h = max(float(plinth_h), round(gmax_e + 0.12 - gmin_e, 2))
        bld = scene.add_building(
            fp, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
            wall_mat=wall_mat, plinth_h=plinth_h, mask=True, collider=True, name=name,
        )
        upper_floors = list(range(1, floors))
        if upper_floors:
            bld.add_window_grid(front_face, floors=upper_floors, bays=front_bays_upper, style="casement_de", recess=0.10)
        if front_bays_ground >= 2:
            bld.add_window_grid(front_face, floors=[0], bays=front_bays_ground, style="casement_de", recess=0.10)
        for fn in ("W", "S", "E", "N"):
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
            elif fn in ("S", "N"):
                nb = 2
                bld.add_window_grid(fn, floors=list(range(floors)), bays=nb, style="casement_de", recess=0.10)
            else:
                bld.add_window_grid(fn, floors=list(range(floors)), bays=side_bays, style="casement_de", recess=0.10)

        if stair_face is not None:
            fr_s = bld._resolve_face(stair_face)
            su = fr_s["L"] * 0.5 if stair_u is None else stair_u
            bld.add_stairwell_bay(stair_face, center_u=su, width=2.05, top=stair_top, grid=(3, 8))
        if balcony_bays and balcony_floors:
            bld.add_balcony_stack(
                front_face, bay_indices=list(balcony_bays), floors=list(balcony_floors),
                depth=balcony_depth, style=balcony_style, parapet_h=1.00, flowers="normal",
            )
        if garage_face is not None:
            gu = bld.faces[garage_face]["L"] * 0.5 if garage_u is None else garage_u
            add_recessed_garage_door(scene, bld, garage_face, center_u=gu)
        add_recessed_entry_door(scene, bld, front_face, center_u=door_u, with_canopy=door_canopy, timber=door_timber)
        add_compact_gutter(scene, bld, faces=gutter_faces)
        if roof in ("gable", "hip"):
            # Compute chimney world XY on ridge (offset along long axis and toward ridge line)
            ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            # In CCW footprint, ridge runs parallel to edges 0/2 (length L along u-axis)
            # u-axis for edge 2 is (p0->p1) = (-sa? ) compute directly from edge2
            fp2 = bld.footprint
            e2x, e2z = float(fp2[3, 0] - fp2[2, 0]), float(fp2[3, 1] - fp2[2, 1])
            el = math.hypot(e2x, e2z) or 1.0
            ux2, uz2 = e2x / el, e2z / el
            # ridge center offset slightly from centroid along u
            mx = cx + ux2 * chim_inside[0]
            mz = cz + uz2 * chim_inside[0]
            add_chimney(scene, bld, mx, mz)
        # Recessed entry steps and walkway connect flush at local ground
        return bld

    # W1: Altenbauna west core single-family gable brick house
    make_house(
        "W1", "mz29_w1_altenbauna_nord", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=5.0, gutter_faces=("E", "W"), balcony_bays=(1,), balcony_floors=(1,),
        garage_face="N", garage_u=3.6, balcony_depth=0.92, door_timber=True,
    )
    # W2: West core gable red-brick multi-family house with stairwell bay
    make_house(
        "W2", "mz29_w2_altenbauna_mitte_w", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_slate_de", wall_mat="brick_red_de", plinth_h=0.85,
        front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=5.0, gutter_faces=("E", "W"), stair_face="W", stair_u=5.0,
        stair_top="semicircular_arch", balcony_bays=(1,), balcony_floors=(1, 2),
        garage_face="S", garage_u=3.6, balcony_depth=0.95,
    )
    # W3: West core hip-roof plaster warm apartment house
    make_house(
        "W3", "mz29_w3_altenbauna_mitte_e", floors=3, floor_h=2.85, roof="hip",
        roof_mat="roof_clay_de", wall_mat="plaster_warm_de", plinth_h=0.85,
        front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=5.0, gutter_faces=("E", "W"), balcony_bays=(1,), balcony_floors=(1, 2),
        garage_face="N", garage_u=3.6, balcony_depth=0.95,
    )
    # W4: West core east corner gable grey plaster house with curtain wall on S
    make_house(
        "W4", "mz29_w4_altenbauna_ost", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_grey_de", plinth_h=1.05,
        front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=5.0, gutter_faces=("E", "W"), balcony_bays=(1,), balcony_floors=(1,),
        garage_face="S", garage_u=3.6, curtain_face="N", balcony_depth=0.92, door_timber=True,
        front_face="W",
    )
    # W5: SW core gable cream house
    make_house(
        "W5", "mz29_w5_altenbauna_sued_w", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=4.6, gutter_faces=("E", "W"), balcony_bays=(0,), balcony_floors=(1,),
        garage_face="S", garage_u=3.3, balcony_depth=0.92,
    )
    # W6: SW core gable sand-brick house on slope
    make_house(
        "W6", "mz29_w6_altenbauna_sued_e", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_clay_de", wall_mat="brick_sand_de", plinth_h=0.95,
        front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=5.0, gutter_faces=("E", "W"), balcony_bays=(1,), balcony_floors=(1,),
        garage_face="N", garage_u=3.6, balcony_depth=0.92,
    )
    # E1: Bingeweg north-west gable warm plaster house
    make_house(
        "E1", "mz29_e1_bingeweg_nord", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_warm_de", plinth_h=0.95,
        front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=5.25, gutter_faces=("E", "W"), balcony_bays=(1,), balcony_floors=(1,),
        garage_face="N", garage_u=3.9, balcony_depth=0.94, door_timber=True,
    )
    # E7: Bingeweg north gable cream house
    make_house(
        "E7", "mz29_e7_bingeweg_nord2", floors=2, floor_h=2.95, roof="hip",
        roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.95,
        front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=5.0, gutter_faces=("E", "W"), balcony_bays=(1,), balcony_floors=(1,),
        garage_face="S", garage_u=3.75, balcony_depth=0.92,
    )
    # E2: Bingeweg south multi-family brick house with stairwell bay
    make_house(
        "E2", "mz29_e2_bingeweg_sued", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="brick_red_de", plinth_h=0.85,
        front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=5.25, gutter_faces=("E", "W"), stair_face="W", stair_u=5.2,
        stair_top="semicircular_arch", balcony_bays=(1,), balcony_floors=(1, 2),
        garage_face="S", garage_u=3.9, balcony_depth=0.95,
    )
    # E4: Bingeweg mid grey plaster gable house
    make_house(
        "E4", "mz29_e4_bingeweg_mitte", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_grey_de", plinth_h=0.95,
        front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=4.9, gutter_faces=("E", "W"), balcony_bays=(1,), balcony_floors=(1,),
        garage_face="S", garage_u=3.7, balcony_depth=0.92, door_timber=True,
    )
    # E8: Bingeweg mid-west plaster warm house
    make_house(
        "E8", "mz29_e8_bingeweg_west", floors=2, floor_h=2.95, roof="hip",
        roof_mat="roof_clay_de", wall_mat="plaster_warm_de", plinth_h=0.95,
        front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=4.75, gutter_faces=("E", "W"), balcony_bays=(1,), balcony_floors=(1,),
        garage_face="N", garage_u=3.6, balcony_depth=0.92,
    )

    # ------------------------------------------------------------------
    # C) Connected Flush Cobble Walkways, Courtyards, Lane & Driveways
    #    (strictly <= +0.022 m over FSB, 0 asphalt hits, touching own houses)
    # ------------------------------------------------------------------
    def add_face_patch(name, house, face, u0, u1, d0, d1, mat="cobble_cool_de"):
        d_mid = 0.5 * (d0 + d1)
        p0 = face_point(house, face, u0, d_mid)
        p1 = face_point(house, face, u1, d_mid)
        add_oriented_apron(scene, p0, p1, width=(d1 - d0), mat=mat, name=name, step=1.5)

    # Courtyards/paving connecting facing W houses (no dead-end doormat mats)
    add_face_patch("COURT_W14", "W1", "E", 1.10, 8.90, 0.05, 5.36)
    add_face_patch("COURT_W23", "W2", "E", 1.30, 8.70, 0.05, 3.68)
    add_face_patch("COURT_W56", "W6", "E", 1.30, 8.70, 0.05, 4.52)
    # Vertical cobble service lane linking W3 + W5 entries
    add_oriented_apron(scene, (1142.65, -514.80), (1143.05, -535.40), width=1.70, mat="cobble_cool_de", name="LANE_W_core", step=1.5)
    # Entry walkways from each front door right into courtyard / lane / footpath
    add_face_patch("WK_W1", "W1", "E", 4.30, 5.70, -0.08, 5.25)
    add_face_patch("WK_W2", "W2", "E", 4.30, 5.70, -0.08, 3.58)
    add_face_patch("WK_W3", "W3", "E", 4.30, 5.70, -0.08, 5.55)
    add_face_patch("WK_W4", "W4", "W", 4.30, 5.70, -0.08, 5.25)
    add_face_patch("WK_W5", "W5", "E", 3.90, 5.30, -0.08, 2.75)
    add_face_patch("WK_W6", "W6", "E", 4.30, 5.70, -0.08, 4.40)
    # East entry walkways extended cleanly to the Bingeweg footpath outer edge
    e1_p0 = face_point("E1", "E", 5.25, 0.0)
    e7_p0 = face_point("E7", "E", 5.00, 0.0)
    e2_p0 = face_point("E2", "E", 5.25, 0.0)
    e4_p0 = face_point("E4", "E", 4.90, 0.0)
    e8_p0 = face_point("E8", "E", 4.75, 0.0)
    # Directions are exact outward normals of each E face
    def _out_pt(nm, u, d):
        cx, cz, L, W, yaw = HOUSES[nm]
        fp = footprint_rotated(cx, cz, L, W, yaw)
        p0, p1 = fp[2], fp[3]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        Lh = math.hypot(dx, dz)
        ux, uz = dx / Lh, dz / Lh
        nx, nz = -uz, ux
        return (p0[0] + ux * u + nx * d, p0[1] + uz * u + nz * d)

    east_walks = [
        ("WK_E1", "E1", 5.25, 2.10, 1.45),
        ("WK_E7", "E7", 5.00, 1.55, 1.45),
        ("WK_E2", "E2", 5.25, 17.75, 1.45),
        ("WK_E4", "E4", 4.90, 2.15, 1.45),
        ("WK_E8", "E8", 4.75, 27.75, 1.45),
    ]
    for nm, hn, hu, d_end, wd in east_walks:
        p0 = _out_pt(hn, hu, -0.08)
        p1 = _out_pt(hn, hu, d_end)
        add_oriented_apron(scene, p0, p1, width=wd, mat="cobble_cool_de", name=nm, step=1.5)

    # Garage driveways (cobbled aprons touching garage faces)
    walkways = [
        ("DRV_W1_N", face_point("W1", "N", 3.6, -0.10), face_point("W1", "N", 3.6, 3.2), 2.85, "cobble_cool_de"),
        ("DRV_W2_S", face_point("W2", "S", 3.6, -0.10), face_point("W2", "S", 3.6, 3.2), 2.85, "cobble_cool_de"),
        ("DRV_W3_N", face_point("W3", "N", 3.6, -0.10), face_point("W3", "N", 3.6, 3.2), 2.85, "cobble_cool_de"),
        ("DRV_W4_S", face_point("W4", "S", 3.6, -0.10), face_point("W4", "S", 3.6, 2.6), 2.85, "cobble_cool_de"),
        ("DRV_W5_S", face_point("W5", "S", 3.3, -0.10), face_point("W5", "S", 3.3, 3.2), 2.80, "cobble_cool_de"),
        ("DRV_W6_N", face_point("W6", "N", 3.6, -0.10), face_point("W6", "N", 3.6, 3.2), 2.85, "cobble_cool_de"),
        ("DRV_E1_N", face_point("E1", "N", 3.9, -0.10), face_point("E1", "N", 3.9, 3.0), 2.85, "cobble_cool_de"),
        ("DRV_E7_S", face_point("E7", "S", 3.75, -0.10), face_point("E7", "S", 3.75, 3.2), 2.85, "cobble_cool_de"),
        ("DRV_E2_S", face_point("E2", "S", 3.9, -0.10), face_point("E2", "S", 3.9, 2.9), 2.85, "cobble_cool_de"),
        ("DRV_E4_S", face_point("E4", "S", 3.7, -0.10), face_point("E4", "S", 3.7, 3.1), 2.80, "cobble_cool_de"),
        ("DRV_E8_N", face_point("E8", "N", 3.6, -0.10), face_point("E8", "N", 3.6, 3.5), 2.80, "cobble_cool_de"),
    ]
    # Filter any segment whose edges hit asphalt or go outside bbox (defensive guard)
    for nm, p0, p1, wd, mat in walkways:
        ok = True
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        dx, dz = (p1[0] - p0[0]) / max(L, 1e-6), (p1[1] - p0[1]) / max(L, 1e-6)
        nx, nz = -dz, dx
        for k in range(int(L / 0.2) + 1):
            t = k / max(1, int(L / 0.2))
            for s in (-wd * 0.5, 0.0, wd * 0.5):
                px = p0[0] + (p1[0] - p0[0]) * t + nx * s
                pz = p0[1] + (p1[1] - p0[1]) * t + nz * s
                if is_asphalt(scene.fsb, px, pz) or not (BBOX[0] <= px <= BBOX[1] and BBOX[2] <= pz <= BBOX[3]):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            add_oriented_apron(scene, p0, p1, width=wd, mat=mat, name=nm)
        else:
            print(f"  [mz29] skipped apron {nm} (asph/bbox guard)")

    # ------------------------------------------------------------------
    # D) Low Sandstone Garden Walls (grounded, buried skirt, colliders)
    # ------------------------------------------------------------------
    add_retaining_wall(scene, [(1117.5, -551.0), (1145.0, -551.0)], thickness=0.34, top_offset=0.22, min_height=0.72, name="wall_S")
    add_retaining_wall(scene, [(1190.0, -512.0), (1198.5, -513.4)], thickness=0.34, top_offset=0.22, min_height=0.68, name="wall_E8")
    add_retaining_wall(scene, [(1119.0, -536.0), (1119.0, -532.5)], thickness=0.34, top_offset=0.22, min_height=0.68, name="wall_W56")
    add_retaining_wall(scene, [(1116.8, -519.0), (1116.8, -511.0)], thickness=0.34, top_offset=0.22, min_height=0.68, name="wall_W12")

    # ------------------------------------------------------------------
    # E) Dense Continuous Organic Alpha-MASK Hedges (grounded buried core)
    # ------------------------------------------------------------------
    add_compact_hedge(scene, [(1118.0, -546.0), (1118.0, -533.0)], height=1.05, width=0.62, seed=291, spacing=0.42)
    add_compact_hedge(scene, [(1122.0, -549.4), (1136.0, -549.4)], height=1.00, width=0.60, seed=292, spacing=0.42)
    add_compact_hedge(scene, [(1121.0, -516.5), (1121.0, -506.5)], height=0.98, width=0.58, seed=293, spacing=0.42)
    add_compact_hedge(scene, [(1222.0, -541.0), (1222.0, -533.0)], height=1.02, width=0.60, seed=294, spacing=0.42)
    add_compact_hedge(scene, [(1191.5, -514.5), (1197.5, -515.5)], height=0.95, width=0.58, seed=295, spacing=0.42)
    add_compact_hedge(scene, [(1208.5, -496.5), (1208.5, -494.0)], height=0.94, width=0.56, seed=296, spacing=0.42)
    add_compact_hedge(scene, [(1201.0, -521.5), (1204.5, -521.0)], height=0.92, width=0.56, seed=297, spacing=0.42)

    # ------------------------------------------------------------------
    # F) Streetlamps (grounded, deduped >= 10 m; carriageway verges only)
    #    No StVO signs in lawns/private lots.
    # ------------------------------------------------------------------
    lamp_pts = [
        (1228.8, -536.0),
        (1216.2, -482.0),
        (1147.5, -548.0),
        (1234.0, -507.0),
        (1147.0, -525.0),
        (1132.0, -545.5),
        (1235.5, -515.0),
    ]
    for lp in lamp_pts:
        scene.add_lamp_row([lp], spacing=100.0, style="de_galv_led", min_dedup_m=10.5)

    # ------------------------------------------------------------------
    # G) Native Tree Instances (mz29_tree_* prefix, 0 baked 3D trees in GLB)
    # ------------------------------------------------------------------
    tree_specs = [
        ((1120.0, -548.5), "linden", 0.84, 25.0),
        ((1132.5, -548.5), "oak", 0.82, 115.0),
        ((1118.3, -508.5), "linden", 0.80, 210.0),
        ((1142.5, -520.5), "birch", 0.84, 310.0),
        ((1144.5, -547.0), "linden", 0.82, 65.0),
        ((1123.5, -495.5), "oak", 0.80, 160.0),
    ]
    for ti, (pt, sp, sc, yw) in enumerate(tree_specs, start=1):
        add_mz29_tree(scene, ti, pt, species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz29_telemetry"] = MZ29_TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-29 ALTENBAUNA EAST LANES -- BUILD & HARD-GATE REPORT")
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
    print(f"  Kerb Profiles     : {json.dumps(MZ29_TELEMETRY['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
