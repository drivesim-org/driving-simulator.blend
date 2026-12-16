#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz27_30.py -- High-precision 1:1 Microzone MZ-27 & MZ-30 East Gateway &
Roundabout Approach (wx in [1060, 1250], wz in [-505, -310], anchor 1156.0, -412.0).

Builds the eastern entrance into Baunatal approaching the Hotel Scirocco
roundabout along Heinrich-Nordhoff-Str. / Birkenallee / Lohweg:
  - 19 detailed Hessian residential & commercial buildings (THA7WindowAtlasDE
    recessed windows, pitched clay/slate roofs, chimneys, compact gutters,
    recessed entry doors with stone portals & canopies, recessed steel
    sectional garage doors GarageDoorSteelDE, SpandrelPanelDE glazing,
    thin balconies with galvanized picket / concrete parapet railings,
    PIL shopfronts: APOTHEKE AM SIROCCO, BAECKEREI NORDHOFF, NIMET MARKT,
    PRAXIS AM LOHWEG).
  - 6 wave-free granite curb + paver footpath runs (redzone_curb_smooth +
    strict fsb_kerb clearance >= 0.030 m, curvature <= 0.015 1/m).
  - Flush cobbled entry walkways / driveways (<= +0.022 m over FSB).
  - 6 low sandstone garden walls with granite coping (buried skirt, colliders).
  - 6 dense organic alphaMode=MASK hedges (HedgeCoreDE core + leaf cards).
  - 11 grounded German streetlamps (deduped >= 10 m) and 6 StVO signs.
  - 12 native mz27_30_tree_* manifest tree instances (0 baked 3D trees in GLB).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_27_30_east_gateway/build_mz27_30.py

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
ANCHOR_XZ = (1156.0, -412.0)
RADIUS = 230.0
BBOX = (1060.0, 1250.0, -505.0, -310.0)

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz27_30_east_gateway.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz27_30_manifest.json")

MZ27_30_TELEMETRY = {
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "parking_aprons": [],
    "curbs": [],
    "walls": [],
    "hedges": [],
    "lamps": [],
    "signs": [],
    "trees": [],
}


# ==============================================================================
# 1. Anti-wave Curb + Footpath (13 cm granite curb, strict fsb_kerb clearance)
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
    scene, pts_xz, side=+1, foot_w=1.50, curb_w=0.14, curb_h=0.13,
    paver="concrete_block_de", style="granite_de", kerb_clear=0.034, name="curb",
    road_edge_offset=0.38,
):
    """Build a wave-free German granite curb + paver footpath."""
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
    MZ27_30_TELEMETRY["kerb_profiles"].append({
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
# 2. Low Sandstone Garden Retaining Wall (buried skirt, collider)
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
            print(f"  [mz27_30] skip wall {name}_{i:02d} (asphalt guard)")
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
            MZ27_30_TELEMETRY["walls"].append({"name": f"{name}_{i:02d}", "len": round(L, 2)})


# ==============================================================================
# 3. Flush Cobble Walkway / Driveway / Parking Apron (<= +0.022 m above FSB)
# ==============================================================================

def add_oriented_apron(scene, p0_xz, p1_xz, width=1.35, mat="cobble_cool_de", name="walkway", step=1.5):
    """Oriented rectangular flush cobble apron from p0 to p1 with width `width`."""
    x0, z0 = float(p0_xz[0]), float(p0_xz[1])
    x1, z1 = float(p1_xz[0]), float(p1_xz[1])
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 0.3:
        return
    ux, uz = (x1 - x0) / L, (z1 - z0) / L
    nx, nz = -uz, ux
    hw = 0.5 * width
    nu = max(2, int(math.ceil(L / step)))
    nv = max(1, int(math.ceil(width / step)))
    grid = []
    for i in range(nu + 1):
        t = i / nu
        row = []
        for j in range(nv + 1):
            s = -hw + width * j / nv
            wx = x0 + (x1 - x0) * t + nx * s
            wz = z0 + (z1 - z0) * t + nz * s
            gy = sample_road_or_ground_y_safe(scene.fsb, wx, wz)
            row.append((wx, gy + 0.022, wz))
        grid.append(row)
    inv_uv = 1.0 / scene.mesh.uv_meters
    max_above = 0.0
    for i in range(nu):
        for j in range(nv):
            p00, p10 = grid[i][j], grid[i + 1][j]
            p11, p01 = grid[i + 1][j + 1], grid[i][j + 1]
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
    for row in grid:
        for p in row:
            gy = sample_road_or_ground_y_safe(scene.fsb, p[0], p[2])
            max_above = max(max_above, p[1] - gy)
    xs = [p[0] for row in grid for p in row]
    zs = [p[2] for row in grid for p in row]
    scene.parking_surfaces.append({
        "uaabb": [min(xs), max(xs), min(zs), max(zs)],
        "max_above_fsb_m": round(max_above, 4),
        "bays": 0,
        "samples": [],
    })
    MZ27_30_TELEMETRY["parking_aprons"].append({
        "name": name,
        "rect": [round(min(xs), 2), round(max(xs), 2), round(min(zs), 2), round(max(zs), 2)],
        "max_above_fsb_m": round(max_above, 4),
    })


# ==============================================================================
# 4. Hessian Architectural Detail Helpers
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
        scene.mesh.add_cylinder_world(c_loc[0], c_loc[1], c_loc[2], c_loc[2] + 0.42, 0.095, "roof_clay_de", segs=6, cap_top=True)
    MZ27_30_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})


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
    _emit_face_quad(scene, frame, u0, u0 + fw, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u1 - fw, u1, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y1 - fw, y1, fd1, frame_mat)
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
        if height > 1.74:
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
        n_arc = 6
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
        d_out = depth + 0.015
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt - 0.045, y_rt, d_out, "GalvSteelDE")
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb + 0.10, y_rb + 0.14, d_out, "GalvSteelDE")
        nb = max(4, int(round((slab_u1 - slab_u0) / 0.24)))
        for k in range(nb + 1):
            ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
            _emit_face_quad(sc, fr, ub - 0.011, ub + 0.011, y_rb, y_rt, d_out, "GalvSteelDE")
        for side_u, sgn in ((slab_u0, -1.0), (slab_u1, 1.0)):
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
                pts = (a, b, c, d) if (nx * tx * sgn + ny * ty * sgn >= 0.0) else (a, d, c, b)
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], matn,
                                 uvs=[(0, 0), (0.6, 0), (0.6, 0.6), (0, 0.6)], smooth=False)
            side_quad(0.06, depth, y_rt - 0.045, y_rt)
            side_quad(0.06, depth, y_rb + 0.10, y_rb + 0.14)
            nd = max(3, int(round((depth - 0.06) / 0.26)))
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


def add_recessed_entry_door(scene, bld, face, center_u, width=1.05, height=2.22,
                            frame_mat="DarkMetalFrameDE", door_mat=None,
                            with_canopy=True, timber=False):
    """Crisp German entry portal + stone surround + recessed leaf + canopy."""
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

    for su0, su1 in ((u0 - 0.18, u0), (u1, u1 + 0.18)):
        _emit_face_box(scene, fr, su0, su1, y0, y1 + 0.18, 0.0, d_port, "granite_de")
    _emit_face_box(scene, fr, u0 - 0.20, u1 + 0.20, y1, y1 + 0.20, 0.0, d_port + 0.015, "granite_de")
    _emit_face_box(scene, fr, u0 - 0.05, u1 + 0.05, y0 - 0.05, y0 + 0.045, 0.0, 0.26, "granite_de")

    _emit_face_quad(scene, fr, u0, u1, y0 + 0.03, y1 - 0.01, d_face, portal_mat)

    leaf_u0, leaf_u1 = u0 + 0.045, u1 - 0.045
    _emit_face_quad(scene, fr, leaf_u0, leaf_u1, y0 + 0.145, y1 - 0.045, d_leaf, leaf_mat)
    ins_u0, ins_u1 = u_c - 0.115, u_c + 0.115
    _emit_face_quad(scene, fr, ins_u0, ins_u1, y0 + 1.02, y0 + 2.00, d_leaf + 0.008, "DoorFrostGlassDE")
    for fu0, fu1 in ((ins_u0 - 0.032, ins_u0), (ins_u1, ins_u1 + 0.032)):
        _emit_face_quad(scene, fr, fu0, fu1, y0 + 0.99, y0 + 2.03, d_leaf + 0.012, "DarkMetalFrameDE")
    for fy0, fy1 in ((y0 + 0.99, y0 + 1.02), (y0 + 2.00, y0 + 2.03)):
        _emit_face_quad(scene, fr, ins_u0 - 0.032, ins_u1 + 0.032, fy0, fy1, d_leaf + 0.012, "DarkMetalFrameDE")
    _emit_face_quad(scene, fr, leaf_u0 + 0.035, leaf_u1 - 0.035, y0 + 0.21, y0 + 0.47, d_leaf + 0.010, "BrushedSteelDE")
    h_u = leaf_u1 - 0.165
    _emit_face_box(scene, fr, h_u - 0.022, h_u + 0.022, y0 + 0.88, y0 + 1.34, d_leaf + 0.005, d_leaf + 0.072, "BrushedSteelDE")

    for fu0, fu1 in ((u0, u0 + 0.045), (u1 - 0.045, u1)):
        _emit_face_box(scene, fr, fu0, fu1, y0 + 0.04, y1, d_face, d_trim + 0.015, frame_mat)
    _emit_face_box(scene, fr, u0, u1, y1 - 0.045, y1, d_face, d_trim + 0.015, frame_mat)

    side_u0, side_u1 = leaf_u1 + 0.035, u1 - 0.025
    if side_u1 - side_u0 > 0.11:
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.20, y1 - 0.12, d_leaf, "DoorFrostGlassDE")

    for step_i, (dz0, dz1, dy) in enumerate(((0.24, 0.56, -0.15), (0.56, 0.90, -0.30))):
        _emit_face_box(scene, fr, u0 - 0.22 - 0.10 * step_i, u1 + 0.22 + 0.10 * step_i,
                       bld.ground_y_min - 0.35, y0 + dy, dz0, dz1, "granite_de")

    if with_canopy:
        cw = width * 0.5 + 0.34
        cy0, cy1 = y1 + 0.22, y1 + 0.30
        _emit_face_box(scene, fr, u_c - cw, u_c + cw, cy0, cy1, 0.0, 1.04, "roof_metal_de")
        _emit_face_box(scene, fr, u_c - cw - 0.02, u_c + cw + 0.02, cy1, cy1 + 0.035, 0.0, 1.07, "PortalAnthraciteDE")
        for bu in (u_c - cw + 0.16, u_c + cw - 0.16):
            _emit_face_box(scene, fr, bu - 0.040, bu + 0.040, y1 - 0.26, cy0 + 0.02, 0.04, 0.92, "PortalAnthraciteDE")
    MZ27_30_TELEMETRY["bldg_custom_details"].append({
        "building": bld.name, "detail": "recessed_door", "face": face, "u": round(u_c, 2),
        "style": ("timber" if timber else "anthracite"),
    })


def add_recessed_garage_door(scene, bld, face, center_u, width=2.55, height=2.15):
    """Ribbed steel sectional garage door (GarageDoorSteelDE) in protruding surround."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    d_panel = 0.030
    d_rib = 0.048
    d_port = 0.115
    for su0, su1 in ((u0 - 0.18, u0), (u1, u1 + 0.18)):
        _emit_face_box(scene, fr, su0, su1, y0 - 0.05, y1 + 0.20, 0.0, d_port, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.20, u1 + 0.20, y1, y1 + 0.20, 0.0, d_port + 0.015, "granite_de")
    _emit_face_quad(scene, fr, u0, u1, y0, y1, 0.022, "PortalAnthraciteDE")
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, y0 + 0.02, y1 - 0.02, d_panel, "GarageDoorSteelDE")
    for k in range(1, 5):
        yr = y0 + height * k / 4.0
        _emit_face_quad(scene, fr, u0 + 0.035, u1 - 0.035, yr - 0.035, yr + 0.035, d_rib + 0.008, "GalvSteelDE")
    _emit_face_quad(scene, fr, u0, u1, y0 - 0.035, y0 + 0.06, d_port + 0.012, "granite_de")
    _emit_face_quad(scene, fr, u_c - 0.13, u_c + 0.13, y0 + 0.32, y0 + 0.38, d_rib + 0.020, "BrushedSteelDE")
    MZ27_30_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "garage_door", "face": face, "u": round(u_c, 2)})


def add_compact_hedge(scene, pts_xz, height=0.96, width=0.58, seed=42, spacing=0.58):
    """Dense trimmed German garden hedge with opaque core + alphaMode=MASK leaf cards."""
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
    core_mat = "HedgeCoreDE"
    core_w = width * 0.86
    core_h = height * 0.90
    core_hw = 0.5 * core_w
    frames = []
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        hw_r = core_hw * (1.0 + rng.uniform(-0.04, 0.04))
        h_r = core_h * (1.0 + rng.uniform(-0.03, 0.04))
        frames.append((ux, uz, nx, nz, hw_r, h_r))

    core_rows = []
    for idx, (wx, wz, gy) in enumerate(samples):
        ux, uz, nx, nz, hw_r, h_r = frames[idx]
        yb = gy - 0.30
        yt = gy + h_r
        ts_ = 0.88
        la = scene.to_local(wx + nx * hw_r, yb, wz + nz * hw_r)
        lb = scene.to_local(wx - nx * hw_r, yb, wz - nz * hw_r)
        lc = scene.to_local(wx - nx * hw_r * ts_, yt, wz - nz * hw_r * ts_)
        ld = scene.to_local(wx + nx * hw_r * ts_, yt, wz + nz * hw_r * ts_)
        core_rows.append((la, lb, lc, ld))
    for i in range(n_s - 1):
        a0, b0, c0, d0 = core_rows[i]
        a1, b1, c1, d1 = core_rows[i + 1]
        for pa0, pb0, pa1, pb1 in ((a0, d0, a1, d1), (b0, c0, b1, c1), (d0, c0, d1, c1),
                                   (a0, d0, a1, d1), (c0, b0, c1, b1)):
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (pa0, pa1, pb1, pb0)],
                                core_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=True)
    for idx in (0, n_s - 1):
        la, lb, lc, ld = core_rows[idx]
        for quad in ((la, lb, lc, ld), (la, ld, lc, lb)):
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in quad], core_mat,
                                uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

    def add_card(px, py, pz, yaw_rad, tilt_rad, half_u, half_v, mat_c):
        cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
        ct, st = math.cos(tilt_rad), math.sin(tilt_rad)
        u_vec = (cy * ct, sy * ct, st)
        v_vec = (-sy * 0.10, cy * 0.10, 0.99)
        scene.add_foliage_card(scene.to_local(px, py, pz), u_vec, v_vec, half_u, half_v, mat_name=mat_c)

    for idx, (wx, wz, gy) in enumerate(samples):
        ux, uz, nx, nz, hw_r, h_r = frames[idx]
        yt = gy + h_r
        base_yaw = math.atan2(uz, ux)
        for side in (-1.0, 1.0):
            for tier, frac in enumerate((0.30, 0.76)):
                u_shift = (-0.11 if tier == 0 else 0.11) + rng.uniform(-0.04, 0.04)
                lat = side * (hw_r * 0.93 + 0.035 + rng.uniform(0.0, 0.02))
                px = wx + nx * lat + ux * u_shift
                pz = wz + nz * lat + uz * u_shift
                py = gy + core_h * frac + rng.uniform(-0.025, 0.025)
                tilt = rng.uniform(-0.16, 0.16)
                yaw_c = base_yaw + rng.uniform(-0.20, 0.20)
                mat_c = "BotanicalLeafMaskDE" if ((idx + tier) % 3 != 0) else "BotanicalLeafDarkDE"
                add_card(px, py, pz, yaw_c, tilt, 0.30, 0.26, mat_c)
        for cu_shift, tilt in ((-0.10, rng.uniform(-0.14, 0.14)), (0.12, rng.uniform(-0.14, 0.14))):
            px = wx + ux * cu_shift + nx * rng.uniform(-0.03, 0.03)
            pz = wz + uz * cu_shift + nz * rng.uniform(-0.03, 0.03)
            py = yt + 0.0 + rng.uniform(-0.02, 0.03)
            add_card(px, py, pz, base_yaw + rng.uniform(-0.22, 0.22), tilt,
                     0.28, 0.23,
                     "BotanicalLeafMaskDE" if idx % 2 == 0 else "BotanicalLeafDarkDE")
        yaw_t = rng.uniform(0, math.tau)
        ct, st = math.cos(yaw_t), math.sin(yaw_t)
        scene.add_foliage_card(
            scene.to_local(wx, yt + 0.025 + rng.uniform(-0.01, 0.012), wz),
            (ct, st, 0.08), (-st, ct, 0.03), 0.31, 0.25,
            mat_name="BotanicalLeafMaskDE" if idx % 2 == 0 else "BotanicalLeafDarkDE",
        )
    for idx, sgn in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz, gy = samples[idx]
        ux, uz, nx, nz, hw_r, h_r = frames[idx]
        end_yaw = math.atan2(uz, ux) + math.pi * 0.5
        for dyf in (0.32, 0.78):
            for latf in (-0.40, 0.40):
                ex = wx + ux * sgn * 0.06 + nx * hw_r * latf
                ez = wz + uz * sgn * 0.06 + nz * hw_r * latf
                ey = gy + core_h * dyf + rng.uniform(-0.02, 0.02)
                add_card(ex, ey, ez, end_yaw + rng.uniform(-0.18, 0.18),
                         rng.uniform(-0.12, 0.12), 0.29, 0.26, "BotanicalLeafMaskDE")


# ==============================================================================
# 5. Native Tree Registration with mz27_30_tree_* Prefix
# ==============================================================================

def add_mz27_30_tree(scene, idx, pos_xz, species="linden", scale=0.84, yaw_deg=0.0, y_offset=-0.06):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        raise RuntimeError(f"Tree {idx} placed on live asphalt: ({wx}, {wz})")
    tid = f"mz27_30_tree_{idx:02d}_{species}"
    rec = scene.register_tree(tid, wx, wz, species=species, scale=scale, yaw_deg=yaw_deg, y_offset=y_offset)
    MZ27_30_TELEMETRY["trees"].append({"id": tid, "pos": [round(wx, 2), round(wz, 2)], "species": species})
    return rec


# ==============================================================================
# 6. Build Full MZ-27 & MZ-30 Scene
# ==============================================================================

def footprint_rect(cx, cz, L, W):
    """Physical-CCW world XZ rectangle for yaw=0 house (L along X, W along Z)."""
    hl, hw = 0.5 * L, 0.5 * W
    return [(cx - hl, cz + hw), (cx + hl, cz + hw), (cx + hl, cz - hw), (cx - hl, cz - hw)]


def build_scene():
    install_compact_architecture()
    scene = MapScene(
        name="bz_mz27_30_east_gateway",
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    print(f"  [mz27_30] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")

    scene.mat_bank.register_solid_mat("PortalAnthraciteDE", (0.075, 0.080, 0.092), 0.66, 0.05, 0.26)
    scene.mat_bank.register_solid_mat("DoorAnthraciteDE", (0.028, 0.032, 0.040), 0.40, 0.18, 0.40)
    scene.mat_bank.register_solid_mat("DoorTimberDE", (0.165, 0.078, 0.036), 0.56, 0.0, 0.24)
    scene.mat_bank.register_solid_mat("DoorFrostGlassDE", (0.32, 0.40, 0.44), 0.22, 0.08, 0.58)
    scene.mat_bank.register_solid_mat("BrushedSteelDE", (0.62, 0.64, 0.68), 0.28, 0.82, 0.52)
    scene.mat_bank.register_solid_mat("HedgeCoreDE", (0.022, 0.048, 0.016), 0.92, 0.0, 0.12)

    # ------------------------------------------------------------------
    # A) 6 Wave-Free Granite Curb + Paver Footpath Runs
    #    All chains ordered south->north (z increasing), so left normal
    #    points West (-x): side=-1 for East footpath, side=+1 for West.
    # ------------------------------------------------------------------
    CURB_CHAINS = [
        ("K1_MZ27_East_1105", "E", [
            (1105.66, -443.0), (1105.41, -442.0), (1105.16, -441.0), (1104.96, -440.0),
            (1104.71, -439.0), (1104.46, -438.0), (1104.26, -437.0), (1104.01, -436.0),
            (1103.76, -435.0), (1103.51, -434.0), (1103.31, -433.0), (1103.16, -432.5),
        ]),
        ("K2_MZ27_West_1133", "W", [
            (1131.99, -446.5), (1131.54, -445.5), (1131.04, -444.5), (1130.54, -443.5),
            (1130.04, -442.5), (1129.59, -441.5), (1129.09, -440.5), (1128.59, -439.5),
            (1128.09, -438.5), (1127.64, -437.5), (1127.14, -436.5), (1126.64, -435.5),
            (1126.14, -434.5),
        ]),
        ("K4_MZ27_NEast_1096", "E", [
            (1096.36, -456.0), (1096.26, -455.0), (1096.16, -454.0), (1096.06, -453.0),
            (1095.96, -452.0), (1095.81, -451.0), (1095.71, -450.0), (1095.61, -449.0),
            (1095.51, -448.0), (1095.41, -447.0), (1095.26, -446.0), (1095.16, -445.0),
            (1095.06, -444.0),
        ]),
        ("K7_MZ30_East_1205", "E", [
            (1206.36, -443.0), (1205.86, -442.0), (1205.31, -441.0), (1204.81, -440.0),
            (1204.46, -439.0), (1204.16, -438.0), (1203.91, -437.0), (1203.61, -436.0),
            (1203.31, -435.0), (1203.06, -434.0), (1202.76, -433.0), (1202.51, -432.0),
            (1202.21, -431.0), (1201.96, -430.0), (1201.66, -429.0), (1201.36, -428.0),
            (1201.11, -427.0), (1200.81, -426.0), (1200.51, -425.0), (1200.06, -424.0),
            (1199.61, -423.0), (1199.11, -422.0), (1198.66, -421.0), (1198.21, -420.0),
            (1197.76, -419.0), (1197.61, -418.0), (1197.76, -417.0),
        ]),
        ("K8_MZ30_West_1197", "W", [
            (1196.44, -438.0), (1197.24, -437.0), (1197.74, -436.0), (1197.99, -435.0),
            (1198.04, -434.0), (1197.89, -433.0), (1197.64, -432.0), (1197.39, -431.0),
            (1197.09, -430.0), (1196.84, -429.0), (1196.54, -428.0), (1196.24, -427.0),
            (1195.89, -426.0), (1195.44, -425.0), (1194.94, -424.0), (1194.49, -423.0),
            (1194.04, -422.0), (1193.54, -421.0), (1193.09, -420.0),
        ]),
        ("K10_MZ30_W2_1182", "W", [
            (1182.99, -397.5), (1182.49, -396.5), (1182.04, -395.5), (1181.54, -394.5),
            (1181.09, -393.5), (1180.64, -392.5), (1180.14, -391.5), (1179.69, -390.5),
            (1179.24, -389.5), (1178.74, -388.5), (1178.04, -388.0),
        ]),
    ]
    for cname, side_lbl, pts in CURB_CHAINS:
        side_arg = -1.0 if side_lbl == "E" else +1.0
        add_smooth_curb_and_footpath(
            scene, pts, side=side_arg, foot_w=1.50, curb_w=0.14, curb_h=0.13,
            paver="concrete_block_de", style="granite_de", kerb_clear=0.034,
            name=cname, road_edge_offset=0.38,
        )
        MZ27_30_TELEMETRY["curbs"].append({"name": cname, "side": side_lbl, "points": len(pts)})

    # ------------------------------------------------------------------
    # B) 19 Detailed Hessian Residential & Commercial Buildings
    # ------------------------------------------------------------------
    HOUSES = {
        "m27_s1_ost":     (1119.5, -350.5, 13.5, 8.2),
        "m27_s2_mitte":   (1100.0, -362.5, 11.0, 8.0),
        "m27_w0_round":   (1067.5, -408.0, 12.5, 8.0),
        "m27_w1_garten":  (1081.5, -454.0,  8.5, 8.0),
        "m27_w2_remise":  (1088.0, -470.0,  6.0, 8.0),
        "m27_c1_insel_n": (1114.0, -448.0,  9.5, 6.5),
        "m27_c1_insel_s": (1112.0, -438.0,  9.0, 6.2),
        "m27_c2_sued":    (1109.0, -374.5, 11.0, 6.2),
        "m27_c3_mitte":   (1119.5, -394.3, 11.0, 7.5),
        "m27_c4_ost":     (1134.0, -410.0,  9.5, 7.2),
        "m27_c5_extra":   (1131.5, -418.5, 12.0, 8.0),
        "m27_n1_nord":    (1096.5, -495.5, 12.0, 8.0),
        "m27_n2_alt":     (1123.0, -471.0, 11.0, 7.5),
        "m30_sw1_wohn":   (1158.0, -453.5, 11.0, 4.8),
        "m30_sw2_wohn":   (1191.0, -449.0, 11.0, 5.6),
        "m30_w1_nord":    (1158.0, -387.5,  9.5, 5.0),
        "m30_n_garten":   (1161.5, -367.5,  9.0, 4.8),
        "m30_mid_infill": (1163.0, -439.5, 11.0, 4.8),
        "m30_eck_infill": (1177.5, -437.5,  8.5, 4.8),
    }
    FACE_IDX = {"S": 0, "E": 1, "N": 2, "W": 3}

    def face_point(name, face, u, d=0.0):
        cx, cz, L, W = HOUSES[name]
        fp = footprint_rect(cx, cz, L, W)
        idx = FACE_IDX[face]
        p0, p1 = fp[idx], fp[(idx + 1) % 4]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        Lh = math.hypot(dx, dz)
        ux, uz = dx / Lh, dz / Lh
        nx, nz = -uz, ux
        return (p0[0] + ux * u + nx * d, p0[1] + uz * u + nz * d)

    def make_house(
        key, name, floors, floor_h, roof, roof_mat, wall_mat, plinth_h,
        front_face, front_bays_upper, front_bays_ground, side_bays,
        door_face=None, door_u=None, door_timber=False, door_canopy=True,
        chim_inside=(-1.2, 0.0), gutter_faces=("S", "N"),
        stair_face=None, stair_u=None, stair_top="semicircular_arch", stair_grid=(2, 7),
        balcony_face=None, balcony_bays=(), balcony_floors=(), balcony_depth=0.92,
        balcony_style="chamfered_concrete",
        garage_face=None, garage_u=None,
        shop_face=None, shop_text=None, shop_awning=None, shop_bg=(26, 32, 40),
    ):
        cx, cz, L, W = HOUSES[key]
        fp = footprint_rect(cx, cz, L, W)
        bld = scene.add_building(
            fp, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
            wall_mat=wall_mat, plinth_h=plinth_h, mask=True, collider=True, name=name,
        )
        upper_floors = list(range(1, floors))
        if upper_floors:
            bld.add_window_grid(front_face, floors=upper_floors, bays=front_bays_upper, style="casement_de", recess=0.10)
        if front_bays_ground >= 2:
            bld.add_window_grid(front_face, floors=[0], bays=front_bays_ground, style="casement_de", recess=0.10)
        for fn in ("S", "E", "N", "W"):
            if fn == front_face or fn == shop_face:
                if fn == shop_face and upper_floors and fn != front_face:
                    bld.add_window_grid(fn, floors=upper_floors, bays=front_bays_upper, style="casement_de", recess=0.10)
                continue
            if fn == stair_face:
                if upper_floors:
                    bld.add_window_grid(fn, floors=upper_floors, bays=max(1, side_bays - 1), style="casement_de", recess=0.10)
            elif fn == garage_face:
                if upper_floors:
                    bld.add_window_grid(fn, floors=upper_floors, bays=side_bays, style="casement_de", recess=0.10)
            elif fn == balcony_face:
                # upper floors get windows except balcony bays
                if upper_floors:
                    nb = max(2, side_bays)
                    for fl in upper_floors:
                        for b_i in range(nb):
                            if fl in balcony_floors and b_i in balcony_bays:
                                continue
                            uc = (b_i + 0.5) * bld._resolve_face(fn)["L"] / nb
                            compact_window_recessed(
                                scene, bld._resolve_face(fn), uc,
                                bld.plinth_top_y + fl * bld.floor_h + 0.88,
                                min((bld._resolve_face(fn)["L"] / nb) * 0.56, 1.55),
                                min(1.50, bld.floor_h - 1.15), recess=0.10,
                                style="casement_de", frame_mat="WhiteFrameDE", wall_mat=wall_mat,
                            )
                if 0 < front_bays_ground:
                    pass
            else:
                nb = 2 if fn in ("S", "N") and L >= 9.0 else min(2, max(1, side_bays))
                nb = max(1, side_bays if fn != front_face else front_bays_upper)
                bld.add_window_grid(fn, floors=list(range(floors)), bays=side_bays, style="casement_de", recess=0.10)

        # Ground floor windows also on balcony face if needed
        if balcony_face is not None and balcony_face != front_face:
            fr_b = bld._resolve_face(balcony_face)
            nb = max(2, side_bays)
            for b_i in range(nb):
                if 0 in balcony_floors and b_i in balcony_bays:
                    continue
                uc = (b_i + 0.5) * fr_b["L"] / nb
                compact_window_recessed(
                    scene, fr_b, uc, bld.plinth_top_y + 0.88,
                    min((fr_b["L"] / nb) * 0.56, 1.55), min(1.50, bld.floor_h - 1.15),
                    recess=0.10, style="casement_de", frame_mat="WhiteFrameDE", wall_mat=wall_mat,
                )

        if shop_face is not None:
            sign_key = scene.mat_bank.make_shop_sign_tex(shop_text, bg_rgb=shop_bg, fg_rgb=(246, 244, 238))
            bld.add_shopfront(shop_face, ground_h=3.15, sign_text=shop_text, awning_color=shop_awning,
                              glass_style="reflective_interior", frame_mat="DarkMetalFrameDE", margin_ratio=0.07)

        if stair_face is not None:
            fr_s = bld._resolve_face(stair_face)
            su = fr_s["L"] * 0.5 if stair_u is None else stair_u
            bld.add_stairwell_bay(stair_face, center_u=su, width=2.05, top=stair_top, grid=stair_grid)

        if balcony_face is not None and balcony_bays and balcony_floors:
            bld.add_balcony_stack(
                balcony_face, bay_indices=list(balcony_bays), floors=list(balcony_floors),
                depth=balcony_depth, style=balcony_style, parapet_h=1.00, flowers="normal",
            )

        if garage_face is not None:
            fre = bld.faces[garage_face]
            gu = fre["L"] * 0.5 if garage_u is None else garage_u
            add_recessed_garage_door(scene, bld, garage_face, center_u=gu)

        df = door_face if door_face is not None else front_face
        fre = bld._resolve_face(df)
        du = fre["L"] * 0.5 if door_u is None else door_u
        add_recessed_entry_door(scene, bld, df, center_u=du, with_canopy=door_canopy, timber=door_timber)

        if gutter_faces:
            add_compact_gutter(scene, bld, faces=gutter_faces)

        if roof in ("gable", "hip"):
            mcx = cx + chim_inside[0]
            mcz = cz + chim_inside[1]
            add_chimney(scene, bld, mcx, mcz)
        return bld

    # --- MZ-27 houses (13) ---
    make_house(
        "m27_s1_ost", "mz27_s1_ost_apotheke", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="N", front_bays_upper=4, front_bays_ground=0, side_bays=2,
        shop_face="N", shop_text="APOTHEKE AM SIROCCO", shop_awning=(28, 92, 54), shop_bg=(22, 84, 52),
        door_face="W", door_u=4.10, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1, 2), balcony_depth=0.92,
        balcony_style="metal_picket", chim_inside=(-1.8, 0.0),
    )
    make_house(
        "m27_s2_mitte", "mz27_s2_mitte_baeckerei", floors=2, floor_h=2.95, roof="hip",
        roof_mat="roof_slate_de", wall_mat="plaster_warm_de", plinth_h=0.85,
        front_face="N", front_bays_upper=3, front_bays_ground=0, side_bays=2,
        shop_face="N", shop_text="BAECKEREI NORDHOFF", shop_awning=None, shop_bg=(86, 42, 24),
        door_face="S", door_u=5.50, door_timber=True, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="W", garage_u=4.00, chim_inside=(-1.4, 0.0),
    )
    make_house(
        "m27_w0_round", "mz27_w0_round_nimet_markt", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_warm_de", plinth_h=0.85,
        front_face="E", front_bays_upper=3, front_bays_ground=0, side_bays=2,
        shop_face="E", shop_text="NIMET MARKT", shop_awning=(148, 36, 34), shop_bg=(148, 36, 34),
        door_face="W", door_u=4.00, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1, 2), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=4.00, chim_inside=(-1.8, 0.0),
    )
    make_house(
        "m27_w1_garten", "mz27_w1_gartenhaus", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_grey_de", plinth_h=0.85,
        front_face="E", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_face="E", door_u=4.25, door_timber=True, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(0,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=4.00, chim_inside=(-1.2, 0.0),
    )
    make_house(
        "m27_w2_remise", "mz27_w2_remise", floors=2, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="E", front_bays_upper=2, front_bays_ground=1, side_bays=1,
        door_face="N", door_u=3.00, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(0,), balcony_floors=(1,), balcony_depth=0.88,
        balcony_style="chamfered_concrete", garage_face="E", garage_u=4.00, chim_inside=(-0.8, 0.0),
    )
    make_house(
        "m27_c1_insel_n", "mz27_c1_insel_nord", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="brick_sand_de", plinth_h=0.85,
        front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="W", door_u=3.25, gutter_faces=("S", "N"),
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1, 2), balcony_depth=0.92,
        balcony_style="metal_picket", garage_face="E", garage_u=3.25, chim_inside=(-1.3, 0.0),
    )
    make_house(
        "m27_c1_insel_s", "mz27_c1_insel_sued", floors=2, floor_h=2.95, roof="hip",
        roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="W", door_u=4.50, gutter_faces=("S", "N"),
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="E", garage_u=3.10, chim_inside=(-1.2, 0.0),
    )
    make_house(
        "m27_c2_sued", "mz27_c2_sued", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_clay_de", wall_mat="brick_red_de", plinth_h=0.85,
        front_face="N", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="N", door_u=5.50, gutter_faces=("S", "N"),
        balcony_face="E", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", stair_face="S", stair_u=5.50, stair_top="gable", stair_grid=(2, 6),
        garage_face="W", garage_u=3.10, chim_inside=(-1.4, 0.0),
    )
    make_house(
        "m27_c3_mitte", "mz27_c3_mitte", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_grey_de", plinth_h=0.85,
        front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="W", door_u=3.75, gutter_faces=("S", "N"),
        balcony_face="E", balcony_bays=(1,), balcony_floors=(1, 2), balcony_depth=0.90,
        balcony_style="metal_picket", garage_face="N", garage_u=5.50, chim_inside=(-1.4, 0.0),
    )
    make_house(
        "m27_c4_ost", "mz27_c4_ost", floors=3, floor_h=2.85, roof="hip",
        roof_mat="roof_clay_de", wall_mat="plaster_warm_de", plinth_h=0.85,
        front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="W", door_u=3.60, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1, 2), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=4.75, chim_inside=(-1.2, 0.0),
    )
    make_house(
        "m27_c5_extra", "mz27_c5_extra", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_clay_de", wall_mat="brick_sand_de", plinth_h=0.85,
        front_face="N", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="N", door_u=6.00, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.92,
        balcony_style="metal_picket", garage_face="E", garage_u=4.00, chim_inside=(-1.6, 0.0),
    )
    make_house(
        "m27_n1_nord", "mz27_n1_nord", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="S", door_u=6.00, gutter_faces=("S", "N"),
        balcony_face="N", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=6.00, chim_inside=(-1.5, 0.0),
    )
    make_house(
        "m27_n2_alt", "mz27_n2_alt", floors=2, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_warm_de", plinth_h=0.85,
        front_face="E", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="E", door_u=3.75, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", stair_face="W", stair_u=3.75, stair_top="semicircular_arch", stair_grid=(2, 7),
        garage_face="W", garage_u=3.75, chim_inside=(-1.3, 0.0),
    )

    # --- MZ-30 houses (6) ---
    make_house(
        "m30_sw1_wohn", "mz30_sw1_praxis", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="S", front_bays_upper=4, front_bays_ground=0, side_bays=2,
        shop_face="S", shop_text="PRAXIS AM LOHWEG", shop_awning=None, shop_bg=(26, 64, 108),
        door_face="E", door_u=2.40, gutter_faces=("S", "N"),
        balcony_face="N", balcony_bays=(1,), balcony_floors=(1, 2), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=5.50, chim_inside=(-1.5, 0.0),
    )
    make_house(
        "m30_sw2_wohn", "mz30_sw2_wohn", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_slate_de", wall_mat="brick_red_de", plinth_h=0.85,
        front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="S", door_u=5.50, gutter_faces=("S", "N"),
        balcony_face="N", balcony_bays=(1,), balcony_floors=(1, 2), balcony_depth=0.90,
        balcony_style="chamfered_concrete", stair_face="W", stair_u=2.80, stair_top="semicircular_arch", stair_grid=(2, 8),
        garage_face="E", garage_u=2.80, chim_inside=(-1.5, 0.0),
    )
    make_house(
        "m30_w1_nord", "mz30_w1_nord", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_warm_de", plinth_h=0.85,
        front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="S", door_u=4.75, gutter_faces=("S", "N"),
        balcony_face="N", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="E", garage_u=2.50, chim_inside=(-1.2, 0.0),
    )
    make_house(
        "m30_n_garten", "mz30_n_garten", floors=2, floor_h=2.95, roof="hip",
        roof_mat="roof_clay_de", wall_mat="plaster_grey_de", plinth_h=0.85,
        front_face="N", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="N", door_u=4.50, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="E", garage_u=2.40, chim_inside=(-1.2, 0.0),
    )
    make_house(
        "m30_mid_infill", "mz30_mid_infill", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="S", door_u=5.50, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="E", garage_u=2.40, chim_inside=(-1.4, 0.0),
    )
    make_house(
        "m30_eck_infill", "mz30_eck_infill", floors=2, floor_h=2.95, roof="hip",
        roof_mat="roof_slate_de", wall_mat="plaster_warm_de", plinth_h=0.85,
        front_face="N", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_face="N", door_u=4.25, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="S", garage_u=4.25, chim_inside=(-1.0, 0.0),
    )

    # ------------------------------------------------------------------
    # C) Connected Flush Cobble Walkways & Driveways (<= +0.022 m over FSB)
    # ------------------------------------------------------------------
    def add_face_patch(name, house, face, u0, u1, d0, d1, mat="cobble_cool_de"):
        d_mid = 0.5 * (d0 + d1)
        p0 = face_point(house, face, u0, d_mid)
        p1 = face_point(house, face, u1, d_mid)
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        dx, dz = (p1[0] - p0[0]) / max(L, 1e-6), (p1[1] - p0[1]) / max(L, 1e-6)
        nx, nz = -dz, dx
        wd = d1 - d0
        for k in range(int(L / 0.3) + 1):
            t = k / max(1, int(L / 0.3))
            for s in (-wd * 0.5, 0.0, wd * 0.5):
                px = p0[0] + (p1[0] - p0[0]) * t + nx * s
                pz = p0[1] + (p1[1] - p0[1]) * t + nz * s
                if is_asphalt(scene.fsb, px, pz):
                    print(f"  [mz27_30] skip patch {name} (asphalt guard)")
                    return
        add_oriented_apron(scene, p0, p1, width=wd, mat=mat, name=name, step=1.5)

    # Front door entry walkways (short clean aprons touching portal steps)
    door_walks = [
        ("WK_s1_W", "m27_s1_ost", "W", 3.50, 4.70, 0.08, 2.00),
        ("WK_s2_S", "m27_s2_mitte", "S", 4.90, 6.10, 0.08, 1.50),
        ("WK_w0_W", "m27_w0_round", "W", 3.40, 4.60, 0.08, 1.05),
        ("WK_w1_E", "m27_w1_garten", "E", 3.65, 4.85, 0.08, 1.20),
        ("WK_w2_N", "m27_w2_remise", "N", 2.40, 3.60, 0.08, 1.60),
        ("WK_c1n_W", "m27_c1_insel_n", "W", 2.65, 3.85, 0.08, 1.50),
        ("WK_c1s_W", "m27_c1_insel_s", "W", 3.90, 5.10, 0.08, 1.50),
        ("WK_c2_N", "m27_c2_sued", "N", 4.90, 6.10, 0.08, 1.80),
        ("WK_c3_W", "m27_c3_mitte", "W", 3.15, 4.35, 0.08, 1.00),
        ("WK_c4_W", "m27_c4_ost", "W", 3.00, 4.20, 0.08, 1.80),
        ("WK_c5_N", "m27_c5_extra", "N", 5.40, 6.60, 0.08, 1.40),
        ("WK_n1_S", "m27_n1_nord", "S", 5.40, 6.60, 0.08, 1.10),
        ("WK_n2_E", "m27_n2_alt", "E", 3.15, 4.35, 0.08, 1.50),
        ("WK_sw1_E", "m30_sw1_wohn", "E", 1.80, 3.00, 0.08, 1.80),
        ("WK_sw2_S", "m30_sw2_wohn", "S", 4.90, 6.10, 0.08, 1.20),
        ("WK_w1n_S", "m30_w1_nord", "S", 4.15, 5.35, 0.08, 1.20),
        ("WK_ng_N", "m30_n_garten", "N", 3.90, 5.10, 0.08, 1.20),
        ("WK_mid_S", "m30_mid_infill", "S", 4.90, 6.10, 0.08, 1.20),
        ("WK_eck_N", "m30_eck_infill", "N", 3.65, 4.85, 0.08, 1.00),
    ]
    for nm, hn, fc, u0, u1, d0, d1 in door_walks:
        add_face_patch(nm, hn, fc, u0, u1, d0, d1)

    garage_walks = [
        ("DRV_s2_W", "m27_s2_mitte", "W", 2.70, 5.30, 0.08, 1.05),
        ("DRV_w0_N", "m27_w0_round", "N", 2.70, 5.30, 0.08, 1.00),
        ("DRV_w1_N", "m27_w1_garten", "N", 2.70, 5.30, 0.08, 2.50),
        ("DRV_w2_E", "m27_w2_remise", "E", 2.70, 5.30, 0.08, 1.50),
        ("DRV_c1n_E", "m27_c1_insel_n", "E", 1.95, 4.55, 0.08, 2.00),
        ("DRV_c1s_E", "m27_c1_insel_s", "E", 1.80, 4.40, 0.08, 2.00),
        ("DRV_c2_W", "m27_c2_sued", "W", 1.80, 4.40, 0.08, 1.80),
        ("DRV_c3_N", "m27_c3_mitte", "N", 4.20, 6.80, 0.08, 1.80),
        ("DRV_c4_N", "m27_c4_ost", "N", 3.45, 6.05, 0.08, 2.00),
        ("DRV_c5_E", "m27_c5_extra", "E", 2.70, 5.30, 0.08, 1.80),
        ("DRV_n1_N", "m27_n1_nord", "N", 4.70, 7.30, 0.08, 2.00),
        ("DRV_n2_W", "m27_n2_alt", "W", 2.45, 5.05, 0.08, 0.80),
        ("DRV_sw1_N", "m30_sw1_wohn", "N", 4.20, 6.80, 0.08, 2.00),
        ("DRV_sw2_E", "m30_sw2_wohn", "E", 1.50, 4.10, 0.08, 2.00),
        ("DRV_w1n_E", "m30_w1_nord", "E", 1.20, 3.80, 0.08, 1.10),
        ("DRV_ng_E", "m30_n_garten", "E", 1.10, 3.70, 0.08, 1.90),
        ("DRV_mid_E", "m30_mid_infill", "E", 1.10, 3.70, 0.08, 2.00),
        ("DRV_eck_S", "m30_eck_infill", "S", 2.95, 5.55, 0.08, 2.00),
    ]
    for nm, hn, fc, u0, u1, d0, d1 in garage_walks:
        add_face_patch(nm, hn, fc, u0, u1, d0, d1)

    # ------------------------------------------------------------------
    # D) Low Sandstone Garden Walls (grounded, buried skirt, colliders)
    # ------------------------------------------------------------------
    wall_runs = [
        ("wall_s1_garden", [(1112.75, -344.2), (1126.25, -344.2)]),
        ("wall_s2_front", [(1096.0, -368.2), (1105.5, -368.2)]),
        ("wall_w0_s", [(1062.0, -402.3), (1073.0, -402.3)]),
        ("wall_w1_s", [(1076.8, -447.8), (1085.8, -447.8)]),
        ("wall_w2_w", [(1083.3, -474.5), (1083.3, -466.0)]),
        ("wall_c1n_s", [(1109.25, -442.6), (1118.75, -442.6)]),
        ("wall_c2_s", [(1103.5, -369.2), (1114.5, -369.2)]),
        ("wall_n2_n", [(1117.5, -476.4), (1128.5, -476.4)]),
        ("wall_w1n_s", [(1154.75, -383.3), (1162.75, -383.3)]),
    ]
    for wname, wpts in wall_runs:
        add_retaining_wall(scene, wpts, thickness=0.34, top_offset=0.22, min_height=0.70, name=wname)

    # ------------------------------------------------------------------
    # E) Dense Continuous Organic Alpha-MASK Hedges
    # ------------------------------------------------------------------
    hedge_runs = [
        ("hedge_s1_n", [(1112.75, -356.8), (1126.25, -356.8)], 411),
        ("hedge_s2_e", [(1107.7, -366.5), (1107.7, -358.5)], 412),
        ("hedge_w0_n", [(1062.75, -414.2), (1074.75, -414.2)], 413),
        ("hedge_w1_e", [(1087.5, -458.0), (1087.5, -452.0)], 414),
        ("hedge_w2_e", [(1092.7, -474.0), (1092.7, -467.0)], 415),
        ("hedge_c1n_n", [(1109.25, -453.4), (1118.75, -453.4)], 416),
        ("hedge_c2_e", [(1116.7, -376.6), (1116.7, -371.6)], 417),
        ("hedge_c3_e", [(1127.2, -397.55), (1127.2, -390.55)], 418),
        ("hedge_n2_s", [(1119.5, -465.6), (1128.5, -465.6)], 419),
        ("hedge_ng_s", [(1157.5, -363.4), (1166.0, -363.4)], 420),
        ("hedge_w1n_n", [(1153.25, -392.2), (1159.75, -392.2)], 421),
    ]
    for hname, hpts, hseed in hedge_runs:
        add_compact_hedge(scene, hpts, height=0.96, width=0.56, seed=hseed, spacing=0.76)
        MZ27_30_TELEMETRY["hedges"].append({"name": hname, "len": round(math.hypot(hpts[-1][0] - hpts[0][0], hpts[-1][1] - hpts[0][1]), 1)})

    # ------------------------------------------------------------------
    # F) Grounded German Streetlamps (deduped >= 10.0 m)
    # ------------------------------------------------------------------
    lamp_pts = [
        (1087.5, -494.5), (1096.5, -489.5), (1136.0, -477.0), (1115.5, -471.5),
        (1086.5, -459.5), (1107.5, -454.5), (1162.5, -492.5), (1205.5, -465.5),
        (1221.0, -469.5), (1198.5, -481.5), (1144.5, -494.5),
    ]
    for lp in lamp_pts:
        scene.add_lamp_row([lp], spacing=100.0, style="de_galv_led", min_dedup_m=10.0, height=8.2)
        MZ27_30_TELEMETRY["lamps"].append([lp[0], lp[1]])

    # ------------------------------------------------------------------
    # G) StVO Signs on Free Sidewalk / Verge
    # ------------------------------------------------------------------
    sign_specs = [
        ((1098.5, -446.0), 90.0, "Z205"),
        ((1104.5, -436.0), 90.0, "Z274-30"),
        ((1128.5, -441.5), 270.0, "Z215"),
        ((1200.0, -449.5), 0.0, "Z274-30"),
        ((1193.5, -424.5), 270.0, "Z205"),
        ((1179.5, -392.0), 180.0, "Z283"),
    ]
    for spos, syaw, scode in sign_specs:
        scene.add_stvo_sign(spos, syaw, code=scode, height=2.25)
        MZ27_30_TELEMETRY["signs"].append({"pos": [spos[0], spos[1]], "yaw": syaw, "code": scode})

    # ------------------------------------------------------------------
    # H) Native Tree Instances (mz27_30_tree_* prefix, 0 baked 3D trees)
    # ------------------------------------------------------------------
    tree_specs = [
        ((1170.5, -344.5), "linden", 0.86, 25.0),
        ((1174.5, -357.5), "oak", 0.84, 115.0),
        ((1187.5, -388.5), "broadleaf", 0.84, 210.0),
        ((1183.5, -377.5), "linden", 0.82, 310.0),
        ((1217.5, -449.5), "birch", 0.86, 65.0),
        ((1191.5, -397.5), "oak", 0.82, 160.0),
        ((1149.5, -369.5), "linden", 0.86, 240.0),
        ((1084.5, -460.5), "birch", 0.84, 15.0),
        ((1077.5, -447.5), "oak", 0.82, 95.0),
        ((1072.5, -436.5), "linden", 0.84, 185.0),
        ((1122.5, -342.5), "broadleaf", 0.84, 275.0),
        ((1098.0, -350.0), "linden", 0.84, 345.0),
    ]
    for ti, (pt, sp, sc, yw) in enumerate(tree_specs, start=1):
        add_mz27_30_tree(scene, ti, pt, species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz27_30_telemetry"] = MZ27_30_TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-27 & MZ-30 EAST GATEWAY -- BUILD & HARD-GATE REPORT")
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
    print(f"  Kerb Profiles     : {json.dumps(MZ27_30_TELEMETRY['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
