#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz09.py -- High-precision 1:1 Microzone MZ-09 (Altenritter Str. north mid,
wx in [310, 560], wz in [-780, -675], center 51.259312, 9.407589).

Builds a rich Hessian streetscape and 7 detailed multi-family / single-family
buildings using the mapkit engine + redzone_curb_smooth.py anti-wave kerb
elevation profiles (strict fsb_kerb + 0.03 m clearance):
  - Wave-free granite curbs + paver footpaths along Altenritter Str. (north & south),
    the central spur lane, the service road, and the KSV south edge.
  - 7 detailed houses (W1..W4 NW residential pocket, C1 central gap, N4/N5 NE row)
    with THA7WindowAtlasDE recessed glazing, pitched tiled roofs, compact eave
    gutters, ridge chimneys, recessed portal doors, steel garage doors, balconies
    and stairwell bays.
  - Flush cobble aprons, bus-stop boarding pad (with H sign), sandstone retaining
    walls, organic alpha-MASK grounded hedges, wooden boundary fences, streetlamps,
    StVO signs and native mz09_tree_* instances (0 baked 3D trees in GLB,
    0 Cyrillic, <= 2.50 MiB).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../microzones/mz_09/build_mz09.py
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
import redzone_curb_smooth as rcs
from mapkit import MapScene
from mapkit.terrain_math import (
    sample_ground_y,
    sample_road_or_ground_y_safe,
    footprint_min_ground_y,
    is_asphalt,
)
from mapkit.architecture import _face_pt, _emit_face_quad, _emit_face_box, _ensure_ccw_xz

TILES = [(400, 398), (401, 398)]
ANCHOR_XZ = (440.6, -740.9)
RADIUS = 170.0
BBOX = (310.0, 560.0, -780.0, -675.0)
CENTER_LAT = 51.259312
CENTER_LON = 9.407589

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz09_altenritter_nmid.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz09_manifest.json")

MZ09_TELEMETRY = {
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "parking_aprons": [],
}


# ==============================================================================
# 1. Anti-wave Curb + Footpath with strict fsb_kerb + 0.03 m clearance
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
    scene, pts_xz, side=+1, foot_w=2.0, curb_w=0.18, curb_h=0.13,
    paver="concrete_block_de", style="granite_de", kerb_clear=0.046, name="curb",
):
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

    # Sample FSB kerb/ground envelope at the curb line and immediate outer verge
    # (outer footpath edge may meet rising embankment terrain without ramping the curb top)
    raw_fsb = np.zeros(n)
    d_samples = [-0.10, 0.0, 0.14, 0.28, 0.42]
    for i, (wx, wz) in enumerate(p_xz):
        nx, nz, tx, tz = normals[i]
        nxs, nzs = nx * sgn, nz * sgn
        vals = []
        for d in d_samples:
            for st in (-0.25, 0.0, 0.25):
                px = float(wx) + nxs * d + tx * st
                pz = float(wz) + nzs * d + tz * st
                vals.append(float(scene.fsb.surface_y(px, pz, mode="max_ground")))
        raw_fsb[i] = max(vals)

    # Ground-truth road reference profile: use prof["y_road"] from redzone_curb_smooth
    # (avoids _sample_road_y fallback picking stray roofs 0.9 m high at truncation ends)
    road_edge = np.asarray(prof["y_road"], dtype=np.float64)
    # y_top = smooth ground-truth road profile + curb_h, plus smooth lift over immediate kerb band
    y_road_s = rcs._gaussian_smooth_arc(s, road_edge, 3.5)
    y_road_s = rcs._savitzky_golay_5(s, y_road_s, passes=2)
    y_top_road = y_road_s + float(curb_h)
    # start near road+curb, allow gentle lift over kerb band to satisfy clearance
    y_top = np.maximum(y_top_road, raw_fsb + 0.036)
    # smooth majorized lift above road+curb so no waves are introduced by single-point terrain bumps
    lift = np.maximum(0.0, raw_fsb + kerb_clear - y_top_road)
    if np.any(lift > 0.0):
        lift_s = rcs._gaussian_smooth_arc(s, lift, 2.5)
        for _ in range(25):
            lift_s = np.maximum(lift_s, lift)
            lift_s = rcs._gaussian_smooth_arc(s, lift_s, 1.6)
        lift_s = rcs._savitzky_golay_5(s, lift_s, passes=2)
        lift_s = np.maximum(lift_s, lift)
        y_top = y_top_road + lift_s
    # Final very mild smoothing while strictly preserving floor raw_fsb + 0.032
    for _ in range(12):
        y_top = np.maximum(y_top, raw_fsb + 0.032)
        y_top = rcs._gaussian_smooth_arc(s, y_top, 1.4)
    y_top = np.maximum(y_top, raw_fsb + 0.032)
    # Keep kerb physically realistic: never exceed road+0.34 m (unless ground requires it)
    y_top = np.minimum(y_top, np.maximum(y_road_s + 0.34, raw_fsb + 0.032))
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
    MZ09_TELEMETRY["kerb_profiles"].append({
        "name": name,
        "max_curv_fine": round(max_curv_fine, 5),
        "max_curv_1m": round(max_curv_1m, 5),
        "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4),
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
        yaw_deg = math.degrees(math.atan2(dz, dx))
        mid_x, mid_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)

        corners = [
            (x0 + nx * hw, z0 + nz * hw),
            (x1 + nx * hw, z1 + nz * hw),
            (x1 - nx * hw, z1 - nz * hw),
            (x0 - nx * hw, z0 - nz * hw),
        ]
        if any(is_asphalt(scene.fsb, cx, cz) for cx, cz in corners + [(mid_x, mid_z)]):
            continue

        lb = [scene.to_local(cx, y_base, cz) for cx, cz in corners]
        lt = [scene.to_local(cx, y_top, cz) for cx, cz in corners]

        def emit_side(a0, b0, a1, b1, out2, mat_name):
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
    MZ09_TELEMETRY["parking_aprons"].append({"name": name, "rect": [x0, x1, z0, z1], "max_above_fsb_m": round(max_above, 4)})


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
    MZ09_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})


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
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    rec = 0.18

    for su0, su1 in ((u0 - 0.16, u0), (u1, u1 + 0.16)):
        _emit_face_box(scene, fr, su0, su1, y0, y1 + 0.14, -0.02, 0.09, "granite_de")
    _emit_face_box(scene, fr, u0 - 0.18, u1 + 0.18, y1, y1 + 0.18, -0.02, 0.11, "granite_de")

    door_w = width * 0.68
    door_u0, door_u1 = u0 + 0.04, u0 + 0.04 + door_w
    _emit_face_quad(scene, fr, door_u0, door_u1, y0 + 0.02, y1 - 0.02, -rec + 0.01, door_mat)
    for fy0, fy1 in ((y0 + 0.18, y0 + 0.98), (y0 + 1.12, y1 - 0.18)):
        _emit_face_box(scene, fr, door_u0 + 0.12, door_u1 - 0.12, fy0, fy1, -rec + 0.01, -rec + 0.045, frame_mat)
    _emit_face_box(scene, fr, door_u1 - 0.16, door_u1 - 0.08, y0 + 0.92, y0 + 1.16, -rec + 0.02, -rec + 0.09, "GalvSteelDE")

    side_u0, side_u1 = door_u1 + 0.05, u1 - 0.04
    if side_u1 - side_u0 > 0.12:
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.02, y1 - 0.02, -rec + 0.015, "THA7WindowAtlasDE")
        _emit_face_box(scene, fr, side_u0 - 0.03, side_u0 + 0.02, y0, y1, -rec, 0.03, frame_mat)
        _emit_face_box(scene, fr, side_u1 - 0.02, side_u1 + 0.03, y0, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u0, u0 + 0.04, y0, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u1 - 0.04, u1, y0, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u0, u1, y1 - 0.05, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.04, y0 + 0.045, -rec - 0.02, 0.24, "granite_de")

    for step_i, (dz0, dz1, dy) in enumerate(((0.05, 0.34, -0.14), (0.34, 0.64, -0.28))):
        _emit_face_box(scene, fr, u0 - 0.16 - 0.12 * step_i, u1 + 0.16 + 0.12 * step_i,
                       bld.ground_y_min - 0.25, y0 + dy, dz0, dz1, "granite_de")

    if with_canopy:
        _emit_face_box(scene, fr, u0 - 0.24, u1 + 0.24, y1 + 0.20, y1 + 0.28, 0.0, 0.95, "roof_metal_de")
        for bu in (u0 - 0.18, u1 + 0.18):
            _emit_face_box(scene, fr, bu - 0.035, bu + 0.035, y1 - 0.12, y1 + 0.22, 0.05, 0.80, frame_mat)
    MZ09_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "recessed_door", "face": face, "u": round(u_c, 2)})


def add_recessed_garage_door(scene, bld, face, center_u, width=2.55, height=2.15):
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    rec = 0.12
    for su0, su1 in ((u0 - 0.14, u0), (u1, u1 + 0.14)):
        _emit_face_box(scene, fr, su0, su1, y0 - 0.05, y1 + 0.14, -0.02, 0.08, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.16, u1 + 0.16, y1, y1 + 0.16, -0.02, 0.09, "concrete_conc")
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, y0, y1 - 0.02, -rec, "GarageDoorSteelDE")
    for k in range(1, 4):
        yr = y0 + height * k / 4.0
        _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, yr - 0.03, yr + 0.03, -rec + 0.01, -rec + 0.035, "GalvSteelDE")
    MZ09_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "garage_door", "face": face, "u": round(u_c, 2)})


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
    u_vals = [u0, u0 + fw, u1 - fw, u1]
    y_vals = [y0, y0 + fw, y1 - fw, y1]
    mullions = []
    transoms = []
    if style == "curtain_wall":
        nm = max(2, int(round((width - 2 * fw) / 1.25)))
        for k in range(1, nm):
            um = u0 + fw + (width - 2 * fw) * k / nm
            mullions.append((um - 0.022, um + 0.022))
        for frac in (0.36, 0.68):
            yt = y0 + height * frac
            transoms.append((yt - 0.020, yt + 0.020))
    elif style == "ribbon":
        nm = max(2, int(round((width - 2 * fw) / 1.45)))
        for k in range(1, nm):
            um = u0 + fw + (width - 2 * fw) * k / nm
            mullions.append((um - 0.022, um + 0.022))
        ym = 0.5 * (y0 + y1)
        transoms.append((ym - 0.020, ym + 0.020))
    else:
        mullions.append((u_center - 0.022, u_center + 0.022))
        if height > 1.38:
            y_tr = y0 + height * 0.77
            transoms.append((y_tr - 0.018, y_tr + 0.018))
    for a, b in mullions:
        if a > u0 + fw + 0.005 and b < u1 - fw - 0.005:
            u_vals += [a, b]
    for a, b in transoms:
        if a > y0 + fw + 0.005 and b < y1 - fw - 0.005:
            y_vals += [a, b]
    def _usort(vals, eps=0.008):
        out = []
        for v in sorted(vals):
            if not out or v - out[-1] > eps:
                out.append(v)
        return out
    uc, yc = _usort(u_vals), _usort(y_vals)
    nu, ny = len(uc), len(yc)
    vmap = {}
    def get_v(i, j):
        k = (i, j)
        if k not in vmap:
            vmap[k] = scene.mesh.add_vert(*scene.to_local(*_face_pt(frame, uc[i], yc[j], fd1)))
        return vmap[k]
    onx, ony = frame["nx"], -frame["nz"]
    uv_m = float(scene.mesh.uv_meters)
    for i in range(nu - 1):
        ul, ur = uc[i], uc[i + 1]
        for j in range(ny - 1):
            yb, yt = yc[j], yc[j + 1]
            is_jamb = (ul <= u0 + 1e-4 or ur >= u1 - 1e-4)
            is_bar = (yb <= y0 + 1e-4 or yt >= y1 - 1e-4)
            is_mull = any(ul >= a - 1e-4 and ur <= b + 1e-4 for a, b in mullions)
            is_trans = any(yb >= a - 1e-4 and yt <= b + 1e-4 for a, b in transoms)
            if not (is_jamb or is_bar or is_mull or is_trans):
                continue
            ia, ib, ic, id_ = get_v(i, j), get_v(i + 1, j), get_v(i + 1, j + 1), get_v(i, j + 1)
            pa, pb, pd_ = scene.mesh.verts[ia], scene.mesh.verts[ib], scene.mesh.verts[id_]
            e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
            e2 = (pd_[0] - pa[0], pd_[1] - pa[1], pd_[2] - pa[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            du = abs(ur - ul) / uv_m
            dv = abs(yt - yb) / uv_m
            uvs_ = [(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)]
            if nx * onx + ny_ * ony >= 0.0:
                scene.mesh.add_face([ia, ib, ic, id_], frame_mat, uvs=uvs_, smooth=False)
            else:
                scene.mesh.add_face([ia, id_, ic, ib], frame_mat, uvs=[uvs_[0], uvs_[3], uvs_[2], uvs_[1]], smooth=False)
    if style == "curtain_wall":
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0 + fw, y0 + min(0.38, height * 0.22), -rec + 0.012, "SpandrelPanelDE")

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

    p00 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, 0.0))
    p10 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, 0.0))
    p11 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, depth))
    p01 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, depth))
    e1x, e1y = p10[0] - p00[0], p10[1] - p00[1]
    e2x, e2y = p01[0] - p00[0], p01[1] - p00[1]
    q = (p00, p10, p11, p01) if (e1x * e2y - e1y * e2x) >= 0 else (p00, p01, p11, p10)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q], slab_mat,
                     uvs=[(0, 0), (1.8, 0), (1.8, 1.1), (0, 1.1)], smooth=False)
    # Thin 0.16 m slab edge + underside
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - 0.16, floor_y, depth, slab_mat)
    _emit_depth_quad(sc, fr, slab_u0, floor_y - 0.16, floor_y, 0.0, depth, slab_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1, floor_y - 0.16, floor_y, 0.0, depth, slab_mat, facing_u_sign=-1.0)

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
        nb = max(5, int((slab_u1 - slab_u0) / 0.32))
        for k in range(nb + 1):
            ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
            _emit_face_quad(sc, fr, ub - 0.015, ub + 0.015, y_rb, y_rt, depth, "GalvSteelDE")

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


# ==============================================================================
# 4c. Grounded Botanical Hedge (every leaf card anchored to ground: 0 levitation)
# ==============================================================================

def add_grounded_hedge(scene, pts_xz, height=1.05, width=0.68, seed=42, spacing=0.95):
    """Organic pure alpha-MASK leaf-card hedge: ZERO solid core geometry.

    Only 2 leaf cards per station (one along tangent + one perpendicular
    cross-blade) with a modest top cap every third station -> <= 3-4 leaf
    layers from any view. Every card is anchored 0.30 m below local terrain.
    """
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
    leaf_mats = ("BotanicalLeafMaskDE", "BotanicalLeafDarkDE")

    def local_min_ground(px, pz, r):
        ys = [float(sample_ground_y(scene.fsb, px, pz))]
        for dx, dz in ((r, 0.0), (-r, 0.0), (0.0, r), (0.0, -r)):
            ys.append(float(sample_ground_y(scene.fsb, px + dx, pz + dz)))
        return min(ys)

    def emit_quad(wpts, mat_c):
        locs = [scene.to_local(*p) for p in wpts]
        idxs = [scene.mesh.add_vert(*p) for p in locs]
        scene.mesh.add_face(idxs, mat_c, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)

    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        mg = local_min_ground(wx, wz, 0.30)
        y_bot = mg - 0.30
        # 1) Tangent foliage card
        hu = rng.uniform(0.50, 0.62)
        yaw_j = rng.uniform(-0.18, 0.18)
        cj, sj = math.cos(yaw_j), math.sin(yaw_j)
        txj, tzj = ux * cj - uz * sj, ux * sj + uz * cj
        top1 = mg + height * rng.uniform(0.92, 1.07)
        mat_c = leaf_mats[idx % 2]
        emit_quad((
            (wx - txj * hu, y_bot, wz - tzj * hu),
            (wx + txj * hu, y_bot, wz + tzj * hu),
            (wx + txj * hu, top1, wz + tzj * hu),
            (wx - txj * hu, top1, wz - tzj * hu),
        ), mat_c)
        # 2) Perpendicular cross-blade across width + optional top cap
        hu2 = width * rng.uniform(0.50, 0.62)
        top2 = mg + height * rng.uniform(0.88, 1.04)
        emit_quad((
            (wx - nx * hu2, y_bot, wz - nz * hu2),
            (wx + nx * hu2, y_bot, wz + nz * hu2),
            (wx + nx * hu2, top2, wz + nz * hu2),
            (wx - nx * hu2, top2, wz - nz * hu2),
        ), leaf_mats[(idx + 1) % 2])
        if idx % 3 == 0:
            wcap = width * 0.86
            c0 = (wx - nx * wcap, top2, wz - nz * wcap)
            c1 = (wx + nx * wcap, top2, wz + nz * wcap)
            q2 = (wx + nx * hu2, top2, wz + nz * hu2)
            q3 = (wx - nx * hu2, top2, wz - nz * hu2)
            emit_quad((q3, q2, c1, c0), leaf_mats[idx % 2])
    # End caps
    for end_idx, sgn_e in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz, gy = samples[end_idx]
        i0 = max(0, end_idx - 1); i1 = min(n_s - 1, end_idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / tl, dx / tl
        hu = width * 0.52
        mg = local_min_ground(wx, wz, 0.30)
        yb = mg - 0.30
        yt = mg + height * 0.95
        emit_quad((
            (wx - nx * hu, yb, wz - nz * hu),
            (wx + nx * hu, yb, wz + nz * hu),
            (wx + nx * hu, yt, wz + nz * hu),
            (wx - nx * hu, yt, wz - nz * hu),
        ), "BotanicalLeafMaskDE")
    MZ09_TELEMETRY.setdefault("hedges", []).append({
        "seed": int(seed), "n_stations": n_s, "length_m": round((n_s - 1) * spacing, 1),
    })


# ==============================================================================
# 4d. Grounded Wooden Boundary Fence
# ==============================================================================

def add_wooden_fence(scene, pts_xz, height=1.05, post_spacing=2.0, name="fence"):
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    stations = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n_st = max(1, int(round(L / post_spacing)))
        for k in range(n_st + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n_st)
            wx = x0 + (x1 - x0) * t
            wz = z0 + (z1 - z0) * t
            gy = sample_ground_y(scene.fsb, wx, wz)
            stations.append((wx, wz, gy))
    if len(stations) < 2:
        return
    post_w = 0.10
    # Vertical posts (buried 0.35 m) - 4 sides + cap
    for wx, wz, gy in stations:
        y_bot = gy - 0.35
        y_top = gy + height + 0.06
        hw = 0.5 * post_w
        corners = [(wx - hw, wz - hw), (wx + hw, wz - hw), (wx + hw, wz + hw), (wx - hw, wz + hw)]
        lb = [scene.to_local(cx, y_bot, cz) for cx, cz in corners]
        lt = [scene.to_local(cx, y_top, cz) for cx, cz in corners]
        for s in range(4):
            s2 = (s + 1) % 4
            ox = corners[s2][0] - corners[s][0]
            oz = corners[s2][1] - corners[s][1]
            # outward normal = perpendicular to edge away from post center
            midx = 0.5 * (corners[s][0] + corners[s2][0])
            midz = 0.5 * (corners[s][1] + corners[s2][1])
            onx, onz = midx - wx, midz - wz
            e1 = (lt[s][0] - lb[s][0], lt[s][1] - lb[s][1], lt[s][2] - lb[s][2])
            e2 = (lb[s2][0] - lb[s][0], lb[s2][1] - lb[s][1], lb[s2][2] - lb[s][2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fny = -fnx * 0 + (e1[2] * e2[0] - e1[0] * e2[2])
            vlen = (y_top - y_bot) / scene.mesh.uv_meters
            ulen = post_w / scene.mesh.uv_meters
            if fnx * onx + fny * (-onz) >= 0.0:
                pl = (lb[s], lt[s], lt[s2], lb[s2])
            else:
                pl = (lb[s], lb[s2], lt[s2], lt[s])
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], "plinth_dark_de",
                                uvs=[(0, 0), (0, vlen), (ulen, vlen), (ulen, 0)], smooth=False)
        top_q = [lt[0], lt[1], lt[2], lt[3]]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in top_q], "plinth_dark_de",
                            uvs=[(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], smooth=False)

    # Two horizontal rails per span, endpoints at post centers (welded into posts)
    for i in range(len(stations) - 1):
        x0, z0, g0 = stations[i]
        x1, z1, g1 = stations[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 0.1:
            continue
        nx, nz = -dz / L, dx / L
        hw = 0.028
        for y_level in (0.42, 0.88):
            # rails use average ground offset clamped to min ground along span for grounding
            gmin = min(g0, g1) - 0.02
            ya0 = g0 + y_level
            ya1 = g1 + y_level
            c0 = (x0, z0); c1 = (x1, z1)
            for sgn_t in (-1.0, 1.0):
                pass
            # Box with 4 corners at each station in XZ
            def bpt(base_x, base_z, y, s_side):
                return (base_x + nx * hw * s_side, y, base_z + nz * hw * s_side)
            # Build a simple rail prism with slightly varied y endpoints, centered at post centers
            a0l = bpt(x0, z0, ya0 + 0.05, 1.0)
            a0r = bpt(x0, z0, ya0 + 0.05, -1.0)
            a1l = bpt(x1, z1, ya1 + 0.05, 1.0)
            a1r = bpt(x1, z1, ya1 + 0.05, -1.0)
            b0l = bpt(x0, z0, ya0 - 0.05, 1.0)
            b0r = bpt(x0, z0, ya0 - 0.05, -1.0)
            b1l = bpt(x1, z1, ya1 - 0.05, 1.0)
            b1r = bpt(x1, z1, ya1 - 0.05, -1.0)
            # top & bottom faces
            for q in ((a0l, a1l, a1r, a0r), (b0l, b0r, b1r, b1l), (a0l, a0r, b0r, b0l), (a1l, b1l, b1r, a1r), (a0l, b0l, b1l, a1l), (a0r, a1r, b1r, b0r)):
                ll = [scene.to_local(*p) for p in q]
                e1 = (ll[1][0] - ll[0][0], ll[1][1] - ll[0][1], ll[1][2] - ll[0][2])
                e2 = (ll[2][0] - ll[0][0], ll[2][1] - ll[0][1], ll[2][2] - ll[0][2])
                nxv = e1[1] * e2[2] - e1[2] * e2[1]
                nyv = e1[2] * e2[0] - e1[0] * e2[2]
                # emit double-sided if needed: skip complex orientation, emit with both windings cheap
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in ll], "plinth_dark_de",
                                    uvs=[(0, 0), (1, 0), (1, 0.1), (0, 0.1)], smooth=False)
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (ll[0], ll[2], ll[1], ll[3])], "plinth_dark_de",
                                    uvs=[(0, 0), (1, 0), (1, 0.1), (0, 0.1)], smooth=False)
    MZ09_TELEMETRY["bldg_custom_details"].append({"detail": "fence", "name": name})


# ==============================================================================
# 5. Native Tree Registration with mz09_tree_* Prefix
# ==============================================================================

def add_mz09_tree(scene, idx, pos_xz, species="linden", scale=0.80, yaw_deg=0.0, y_offset=-0.06):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        raise RuntimeError(f"Tree {idx} placed on live asphalt: ({wx}, {wz})")
    if not (BBOX[0] + 0.5 <= wx <= BBOX[1] - 0.5 and BBOX[2] + 0.5 <= wz <= BBOX[3] - 0.5):
        raise RuntimeError(f"Tree {idx} outside bbox: ({wx}, {wz})")
    tid = f"mz09_tree_{idx:02d}_{species}"
    return scene.register_tree(tid, wx, wz, species=species, scale=scale, yaw_deg=yaw_deg, y_offset=y_offset)


# ==============================================================================
# 6. Build Full MZ-09 Scene
# ==============================================================================

def build_scene():
    install_compact_architecture()
    scene = MapScene(
        name="bz_mz09_altenritter_nmid",
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    print(f"  [mz09] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")

    # ------------------------------------------------------------------
    # A) Wave-free granite kerbs & paver footpaths (strictly off asphalt)
    # ------------------------------------------------------------------
    curb_specs = [
        # North side of Altenritter Str. (L3219), full east-west span
        ("K1_north_main", [
            (311.4, -751.85), (316.0, -752.60), (320.0, -753.10), (324.0, -753.60),
            (330.0, -753.85), (340.0, -754.10), (352.0, -754.10), (364.0, -754.35),
            (376.0, -754.35), (388.0, -754.60), (394.0, -755.15), (400.0, -755.85),
            (404.0, -755.60), (408.0, -755.35), (412.0, -755.00), (418.0, -754.45),
            (424.0, -753.70), (430.0, -753.25), (436.0, -752.35), (442.0, -751.65),
            (448.0, -750.95), (456.0, -750.10), (464.0, -749.10), (472.0, -748.10),
            (480.0, -746.85), (488.0, -745.40), (496.0, -744.25), (504.0, -742.75),
            (512.0, -741.15), (520.0, -739.55), (528.0, -737.40), (536.0, -735.35),
            (544.0, -733.35), (552.0, -731.35), (557.6, -730.05),
        ], -1.0, 2.0),
        # South side of Altenritter Str. west segment (x=311.4..390.4, stops at road connector mouth)
        ("K2a_south_main_west", [
            (311.4, -744.83), (316.0, -745.53), (320.0, -746.13), (324.0, -746.71),
            (330.0, -746.98), (340.0, -747.08), (352.0, -747.21), (360.0, -747.28),
            (364.0, -747.38), (376.0, -747.43), (388.0, -747.58), (390.4, -747.50),
        ], +1.0, 2.0),
        # South side of Altenritter Str. mid segment (x=399..490, east of connector mouth)
        ("K2b_south_main_mid", [
            (399.0, -745.67), (407.0, -745.13), (415.0, -744.48), (423.0, -743.58),
            (431.0, -742.68), (439.0, -741.78), (447.0, -740.83), (455.0, -739.93),
            (463.0, -739.03), (471.0, -737.93), (479.0, -736.63), (487.0, -735.28),
            (490.0, -734.78),
        ], +1.0, 2.0),
        # South side of Altenritter Str. east part (after the open junction x=503..558)
        ("K3_south_main_east", [
            (503.0, -732.45), (508.0, -731.47), (512.0, -730.70), (516.0, -729.86),
            (520.0, -728.89), (528.0, -726.85), (536.0, -724.85), (544.0, -722.85),
            (552.0, -720.85), (557.8, -719.40),
        ], +1.0, 1.8),
        # Spur lane west edge (x~432.5..434.2, z -720..-700; side=+1 -> west outward)
        ("K4_spur_west", [
            (432.55, -720.00), (432.90, -718.00), (433.10, -716.00), (433.35, -714.00),
            (433.55, -712.00), (433.70, -710.00), (433.80, -708.00), (433.90, -706.00),
            (434.00, -704.00), (434.10, -702.00), (434.20, -700.20),
        ], +1.0, 1.6),
        # Spur lane east edge (x~439.1..440.1, z -719.5..-704; side=-1 -> east outward)
        ("K5_spur_east", [
            (439.10, -719.50), (439.30, -716.00), (439.65, -712.00), (439.90, -708.00),
            (440.10, -704.00),
        ], -1.0, 1.6),
        # KSV / Max-Riegel road north edge toward C1 (z north boundary +0.24 m)
        ("K6_ksv_north", [
            (442.5, -693.30), (444.0, -693.38), (446.0, -693.50), (448.0, -693.60),
            (452.0, -693.85), (456.0, -694.04), (464.0, -694.50), (472.0, -694.94),
            (480.0, -695.38), (489.0, -695.88),
        ], +1.0, 1.4),
        # Service road north edge west segment (x=366..388)
        ("K7a_service_north_w", [
            (366.0, -729.85), (372.0, -728.85), (380.0, -728.35), (388.0, -727.85),
        ], -1.0, 1.8),
        # Service road north edge east segment (x=402..488)
        ("K7b_service_north_e", [
            (402.0, -727.70), (410.0, -727.70), (418.0, -727.70), (426.0, -727.70),
            (434.0, -727.70), (442.0, -727.55), (450.0, -727.35), (458.0, -726.95),
            (466.0, -726.35), (474.0, -725.35), (482.0, -724.35), (488.0, -723.50),
        ], -1.0, 1.8),
        # Service road south edge west segment (x=363.5..429.5)
        ("K8a_service_south_w", [
            (363.5, -724.42), (364.5, -723.85), (365.5, -723.42), (366.5, -723.10),
            (368.0, -723.00), (376.0, -722.50), (384.0, -721.98), (392.0, -721.60),
            (400.0, -721.40), (408.0, -721.48), (416.0, -721.55), (424.0, -721.58),
            (429.5, -721.60),
        ], +1.0, 1.7),
        # Service road south edge east segment (x=442..488)
        ("K8b_service_south_e", [
            (442.0, -721.10), (448.0, -721.15), (456.0, -720.85), (464.0, -720.15),
            (472.0, -719.15), (480.0, -718.15), (488.0, -717.15),
        ], +1.0, 1.7),
    ]
    for name, pts, side, fw in curb_specs:
        add_smooth_curb_and_footpath(
            scene, pts, side=side, foot_w=fw, curb_w=0.18, curb_h=0.13,
            paver="concrete_block_de", style="granite_de", kerb_clear=0.046, name=name,
        )

    # ------------------------------------------------------------------
    # B) Flush cobble aprons & bus-stop boarding pad (<= +0.022 m over FSB)
    # ------------------------------------------------------------------
    add_flush_cobble_apron(scene, (322.6, 325.8, -697.0, -677.3), mat="cobble_cool_de", grid_step=1.8, name="W_block_courtyard_lane")
    add_flush_cobble_apron(scene, (434.0, 443.0, -692.1, -689.25), mat="cobble_cool_de", grid_step=1.6, name="C1_forecourt")
    add_flush_cobble_apron(scene, (540.5, 542.9, -700.15, -698.85), mat="cobble_cool_de", grid_step=1.2, name="N4_garden_path")
    add_flush_cobble_apron(scene, (550.4, 553.2, -700.10, -698.20), mat="cobble_cool_de", grid_step=1.4, name="N5_garden_path")
    add_flush_cobble_apron(scene, (517.6, 523.2, -744.6, -739.98), mat="cobble_cool_de", grid_step=1.4, name="bus_stop_boarding_pad")

    # ------------------------------------------------------------------
    # C) Sandstone retaining walls (grounded, buried skirt, colliders)
    # ------------------------------------------------------------------
    add_retaining_wall(scene, [(402.0, -758.3), (430.0, -755.7)], thickness=0.36, top_offset=0.24, min_height=0.70, name="wall_north_bank")
    add_retaining_wall(scene, [(520.8, -746.9), (526.6, -747.2)], thickness=0.34, top_offset=0.22, min_height=0.62, name="wall_bus_bank")

    # ------------------------------------------------------------------
    # D) 7 Detailed Hessian Apartment / Residential Buildings
    # ------------------------------------------------------------------
    def make_windowed_house(
        name, x0, x1, z0, z1, floors, floor_h, roof, roof_mat, wall_mat, plinth_h,
        front_face, front_bays_upper, front_bays_ground, side_bays,
        door_u, chim_xy=None, gutter_faces=("S", "N"), stair_face=None, stair_u=None,
        stair_top="semicircular_arch", balcony_face=None, balcony_bays=(0,), balcony_floors=(1,),
        garage_face=None, garage_u=None, curtain_face=None, door_canopy=True,
        balcony_depth=1.02,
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
                depth=balcony_depth, style="chamfered_concrete", parapet_h=0.96, flowers="lush",
            )
        if garage_face is not None:
            add_recessed_garage_door(scene, bld, garage_face, center_u=garage_u if garage_u is not None else bld.faces[garage_face]["L"] * 0.5)
        add_recessed_entry_door(scene, bld, front_face, center_u=door_u, with_canopy=door_canopy)
        add_compact_gutter(scene, bld, faces=gutter_faces)
        if chim_xy is not None and roof in ("gable", "hip"):
            add_chimney(scene, bld, chim_xy[0], chim_xy[1])
        return bld

    # W-block (NW residential pocket x=312.4..335.4, z=-697.2..-677.2)
    make_windowed_house(
        "mz09_w1_aquapark_villa", 312.4, 322.4, -697.2, -688.2,
        floors=3, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.90, front_face="E", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=4.5, chim_xy=(317.4, -692.7), gutter_faces=("S", "N"),
        balcony_face="E", balcony_bays=(1,), balcony_floors=(1, 2),
        garage_face="W", garage_u=4.5,
    )
    make_windowed_house(
        "mz09_w2_gartenhaus", 312.4, 322.4, -686.4, -677.2,
        floors=2, floor_h=3.00, roof="gable", roof_mat="roof_slate_de", wall_mat="plaster_warm_de",
        plinth_h=0.75, front_face="E", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=4.6, chim_xy=(317.4, -681.8), gutter_faces=("N", "S"),
        balcony_face="E", balcony_bays=(0,), balcony_floors=(1,),
        garage_face="W", garage_u=4.6,
    )
    make_windowed_house(
        "mz09_w3_wohnhaus", 326.0, 335.4, -697.2, -687.6,
        floors=3, floor_h=2.95, roof="hip", roof_mat="roof_clay_de", wall_mat="plaster_grey_de",
        plinth_h=0.85, front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=4.8, chim_xy=(330.7, -692.4), gutter_faces=("S", "N", "E", "W"),
        stair_face="E", stair_u=4.8, stair_top="semicircular_arch",
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1, 2),
    )
    make_windowed_house(
        "mz09_w4_doppelhaus", 326.2, 335.2, -685.8, -677.2,
        floors=2, floor_h=3.00, roof="gable", roof_mat="roof_clay_de", wall_mat="brick_sand_de",
        plinth_h=0.80, front_face="W", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=4.3, chim_xy=(330.7, -681.5), gutter_faces=("S", "N"),
        garage_face="S", garage_u=4.5,
    )
    # Central gap house north of KSV road (x=434..443, z=-689..-678.5)
    make_windowed_house(
        "mz09_c1_maxriegel_haus", 434.0, 443.0, -689.0, -678.5,
        floors=3, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=1.05, front_face="N", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=5.2, chim_xy=(438.5, -683.7), gutter_faces=("E", "W"),
        stair_face="S", stair_u=4.5, stair_top="semicircular_arch",
        balcony_face="N", balcony_bays=(1,), balcony_floors=(1, 2),
    )
    # NE row (east of overpass bridge, north of KSV hedge line) - old GLB retains
    # curbs/grass only at x=531.5..536.0; our N4/N5 fill the free zone x=538..553.
    make_windowed_house(
        "mz09_n4_kristallweg_haus", 537.6, 546.2, -708.6, -699.9,
        floors=2, floor_h=3.00, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_warm_de",
        plinth_h=1.05, front_face="S", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=4.3, chim_xy=(541.9, -704.3), gutter_faces=("E", "W"),
        balcony_face="S", balcony_bays=(0,), balcony_floors=(1,),
        garage_face="N", garage_u=4.3, curtain_face="W",
    )
    make_windowed_house(
        "mz09_n5_mrh_wohnhaus", 547.4, 556.2, -707.0, -699.8,
        floors=3, floor_h=2.95, roof="hip", roof_mat="roof_slate_de", wall_mat="plaster_grey_de",
        plinth_h=0.92, front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=4.4, chim_xy=(551.8, -703.4), gutter_faces=("S", "N", "E", "W"),
        stair_face="W", stair_u=3.6, stair_top="flat",
        balcony_face="S", balcony_bays=(0,), balcony_floors=(1, 2),
    )

    # ------------------------------------------------------------------
    # E) Organic Alpha-MASK Grounded Hedges (buried core + anchored cards)
    # ------------------------------------------------------------------
    add_grounded_hedge(scene, [(312.9, -698.15), (334.8, -698.15)], height=0.92, width=0.58, seed=901)
    add_grounded_hedge(scene, [(312.9, -687.30), (321.4, -687.30)], height=0.90, width=0.56, seed=902)
    add_grounded_hedge(scene, [(326.4, -686.80), (335.0, -686.80)], height=0.90, width=0.56, seed=908)
    add_grounded_hedge(scene, [(434.6, -677.5), (442.4, -677.5)], height=0.96, width=0.64, seed=903)
    add_grounded_hedge(scene, [(536.9, -700.5), (536.9, -708.0)], height=0.95, width=0.64, seed=904)
    add_grounded_hedge(scene, [(546.8, -700.5), (546.8, -708.0)], height=0.95, width=0.64, seed=905)
    add_grounded_hedge(scene, [(521.2, -747.8), (526.2, -748.1)], height=0.92, width=0.60, seed=907)
    add_grounded_hedge(scene, [(322.6, -687.2), (323.8, -686.0)], height=0.86, width=0.5, seed=909)

    # ------------------------------------------------------------------
    # F) Wooden Boundary Fences (grounded posts + rails)
    # ------------------------------------------------------------------
    add_wooden_fence(scene, [(312.8, -698.6), (335.0, -698.6)], height=0.98, post_spacing=2.0, name="W_block_north_fence")
    add_wooden_fence(scene, [(402.5, -759.0), (429.5, -756.5)], height=1.00, post_spacing=2.2, name="north_bank_fence")

    # ------------------------------------------------------------------
    # G) Street Furniture: Bus-stop H Sign, Streetlamps, StVO Signs
    # ------------------------------------------------------------------
    # Bus-stop H sign at the boarding pad / carriageway verge
    scene.add_stvo_sign((523.7, -738.75), yaw=270.0, code="H", height=2.35)
    # Carriageway-verge StVO signs
    scene.add_stvo_sign((414.0, -756.25), yaw=0.0, code="Z274-30", height=2.25)
    scene.add_stvo_sign((441.0, -729.2), yaw=180.0, code="Z205", height=2.30)

    # Streetlamps (spaced far from existing old poles, min dedup 11 m)
    for lp in [(350.0, -756.3), (520.0, -743.4)]:
        scene.add_lamp_row([lp], spacing=100.0, style="de_galv_led", min_dedup_m=11.0)

    # ------------------------------------------------------------------
    # H) Native Tree Instances (mz09_tree_* prefix, 0 baked 3D trees)
    # ------------------------------------------------------------------
    tree_specs = [
        ((318.5, -699.5), "birch", 0.56, 25.0),
        ((324.6, -699.6), "linden", 0.64, 115.0),
        ((426.0, -677.3), "linden", 0.78, 210.0),
        ((460.5, -677.3), "oak", 0.80, 310.0),
        ((380.0, -738.0), "linden", 0.82, 65.0),
        ((414.0, -737.0), "oak", 0.78, 160.0),
        ((440.5, -717.6), "birch", 0.76, 240.0),
        ((537.5, -750.5), "broadleaf", 0.86, 15.0),
        ((555.5, -752.5), "linden", 0.82, 200.0),
        ((515.5, -759.3), "conifer", 0.88, 95.0),
    ]
    for ti, (pt, sp, sc, yw) in enumerate(tree_specs, start=1):
        add_mz09_tree(scene, ti, pt, species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz09_telemetry"] = MZ09_TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-09 ALTENRITTER STR. NORTH MID -- BUILD & HARD-GATE REPORT")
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
    print(f"  Kerb Profiles     : {json.dumps(MZ09_TELEMETRY['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
