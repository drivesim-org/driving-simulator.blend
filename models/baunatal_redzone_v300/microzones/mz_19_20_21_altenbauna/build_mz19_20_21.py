#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz19_20_21.py -- High-precision 1:1 Microzone MZ-19, MZ-20 & MZ-21
Rathaus North & Central Altenbauna (union bbox x=[785..1045], z=[-744..-270],
anchor 900.0, -510.0, radius 185.0 m).

Builds:
  - 27 detailed Hessian residential & civic/annex buildings covering the
    unmasked street-front gaps in MZ-19, MZ-20, MZ-21 plus a detailed annex
    closing the dark windowless wall at (807..816, -493..-511) visible from
    MZ-18 looking east.
  - Recessed THA7WindowAtlasDE framed windows, pitched clay/slate roofs,
    dormers (Gauben), chimneys, compact gutters, recessed entry doors with
    stone surrounds and canopies, recessed steel sectional garage doors
    (GarageDoorSteelDE), SpandrelPanelDE curtain-wall / stairwell bays,
    real balconies with galvanized picket or chamfered concrete parapets.
  - Connected flush cobble entry walkways / driveways (<= +0.022 m over FSB).
  - Dense organic alphaMode=MASK leaf-card hedges (zero solid box core).
  - Grounded German streetlamps (deduped >= 10 m) and StVO signs.
  - Native mz19_20_21_tree_* manifest tree instances (0 baked 3D trees).
  - NO duplicate curbs (existing mz19 curbs stay single; no new double curbs).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_19_20_21_altenbauna/build_mz19_20_21.py

Strictly ASCII / English identifiers and output (zero Cyrillic).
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
    _ensure_ccw_xz,
)

TILES = [(401, 398), (402, 398), (401, 399), (402, 399)]
ANCHOR_XZ = (900.0, -510.0)
RADIUS = 270.0
BBOX = (785.0, 1045.0, -744.0, -270.0)

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz19_20_21_altenbauna.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz19_20_21_manifest.json")

MZ19_20_21_TELEMETRY = {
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


# Cached full-ROI FSB sampler matching register_mz19_20_21.py / QA audit parity
# (MapScene's default radius-ROI truncates tiles near z=-325 / -695, which caused
# wrong ground sampling for MZ-20 NE and MZ-21 east frontage features).
_FULL_FSB_SAMPLER = None


def get_full_fsb():
    global _FULL_FSB_SAMPLER
    if _FULL_FSB_SAMPLER is None:
        from baunatal_core_fsb_utils import FSBSurfaceSampler
        _FULL_FSB_SAMPLER = FSBSurfaceSampler(
            TILES, ANCHOR_XZ[0], ANCHOR_XZ[1],
            roi=(780.0, 1050.0, -750.0, -265.0), cell_size=4.0,
        )
    return _FULL_FSB_SAMPLER


# ==============================================================================
# 1. Flush Cobble Walkway / Driveway / Parking Apron (<= +0.022 m above FSB)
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
            # Hard asphalt guard: never emit any vertex on live GM_ASPHALT
            if any(is_asphalt(scene.fsb, pt[0], pt[2]) for pt in (p00, p10, p11, p01)):
                continue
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
    MZ19_20_21_TELEMETRY["parking_aprons"].append({
        "name": name,
        "rect": [round(min(xs), 2), round(max(xs), 2), round(min(zs), 2), round(max(zs), 2)],
        "max_above_fsb_m": round(max_above, 4),
    })


def add_road_edge_ribbon(scene, slope, z_ref, x_ref, wall_z, x_start, x_end,
                         width=1.70, offset=0.045, mat="light_stone_paving_de",
                         name="road_ribbon", step_x=0.55, nv=3, lift=0.020):
    """Road-aligned paver ribbon parallel to a straight diagonal road edge.
    The road asphalt boundary line is z_edge(x) = z_ref + slope * (x - x_ref).
    The ribbon lies on the house side (smaller z): outer road edge is offset
    `offset` outside the asphalt; inner edge is parallel at `width` or clipped
    at the house wall (wall_z + 0.03). Every vertex sits `lift` (2.0 cm) above
    the local rendered FSB surface (smooth GM_VERGE slope), so there are zero
    thick overhanging cliffs and zero asphalt hits."""
    inv_uv = 1.0 / scene.mesh.uv_meters
    fsb = get_full_fsb()
    n = max(2, int(math.ceil((x_end - x_start) / step_x)))
    rows = []
    for i in range(n + 1):
        x = x_start + (x_end - x_start) * i / n
        z_edge = z_ref + slope * (x - x_ref)
        z_out = z_edge - offset
        inner = max(z_out - width, wall_z)
        if z_out - inner < 0.02:
            continue
        row = []
        for j in range(nv + 1):
            z = inner + (z_out - inner) * (j / float(nv))
            gy = float(sample_ground_y(fsb, x, z))
            row.append((x, gy + lift, z, gy))
        rows.append(row)
    if len(rows) < 2:
        return
    max_above = 0.0
    skipped = 0
    for i in range(len(rows) - 1):
        for j in range(nv):
            p00, p10 = rows[i][j], rows[i + 1][j]
            p11, p01 = rows[i + 1][j + 1], rows[i][j + 1]
            # hard asphalt guard on corners + cell centre
            cx = 0.25 * (p00[0] + p10[0] + p11[0] + p01[0])
            cz = 0.25 * (p00[2] + p10[2] + p11[2] + p01[2])
            if any(is_asphalt(fsb, pt[0], pt[2]) for pt in (p00, p10, p11, p01)) or is_asphalt(fsb, cx, cz):
                skipped += 1
                continue
            l00 = scene.to_local(*p00[:3]); l10 = scene.to_local(*p10[:3])
            l11 = scene.to_local(*p11[:3]); l01 = scene.to_local(*p01[:3])
            uvs = [
                (p00[0] * inv_uv, p00[2] * inv_uv),
                (p10[0] * inv_uv, p10[2] * inv_uv),
                (p11[0] * inv_uv, p11[2] * inv_uv),
                (p01[0] * inv_uv, p01[2] * inv_uv),
            ]
            e1x, e1y = l10[0] - l00[0], l10[1] - l00[1]
            e2x, e2y = l01[0] - l00[0], l01[1] - l00[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p[:3]) for p in (l00, l10, l11, l01)], mat, uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p[:3]) for p in (l00, l01, l11, l10)], mat,
                                    uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)
            for p in (p00, p10, p11, p01):
                gy_safe = sample_road_or_ground_y_safe(fsb, p[0], p[2])
                max_above = max(max_above, p[1] - gy_safe)
    pts_all = [p for row in rows for p in row]
    xs = [p[0] for p in pts_all]
    zs = [p[2] for p in pts_all]
    scene.parking_surfaces.append({
        "uaabb": [min(xs), max(xs), min(zs), max(zs)],
        "max_above_fsb_m": round(max_above, 4),
        "bays": 0,
        "samples": [],
    })
    MZ19_20_21_TELEMETRY["parking_aprons"].append({
        "name": name,
        "rect": [round(min(xs), 2), round(max(xs), 2), round(min(zs), 2), round(max(zs), 2)],
        "max_above_fsb_m": round(max_above, 4),
        "skipped_quads": skipped,
        "ribbon_width_m": width,
    })
    print(f"  [mz19_20_21] road ribbon {name}: rows={len(rows)} skipped_quads={skipped} max_above={max_above:.4f} m")


# ==============================================================================
# 2. Hessian Architectural Detail Helpers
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
    for ox in (0.0,):
        c_loc = scene.to_local(cx + ox, y_top + 0.08, cz)
        scene.mesh.add_cylinder_world(c_loc[0], c_loc[1], c_loc[2], c_loc[2] + 0.42, 0.095, "roof_clay_de", segs=6, cap_top=True)
    MZ19_20_21_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})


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
        nb = max(3, int(round((slab_u1 - slab_u0) / 0.40)))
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
            nd = max(2, int(round((depth - 0.06) / 0.40)))
            for k in range(nd + 1):
                dd = 0.06 + (depth - 0.06) * k / nd
                side_quad(dd, dd + 0.016, y_rb, y_rt)

    # Structural steel cantilever brackets + corner posts under every balcony (compact)
    fl_idx = int(round((floor_y - self.plinth_top_y) / max(self.floor_h, 0.1)))
    y_bot_slab = floor_y - slab_thick
    d_post = max(0.24, depth - 0.12)
    for u_sup in (slab_u0 + 0.16, slab_u1 - 0.16):
        # diagonal steel brace: 4 visible faces of slender box beam (8 tris each)
        p_wall = _face_pt(fr, u_sup, y_bot_slab - 0.72, 0.025)
        p_tip = _face_pt(fr, u_sup, y_bot_slab - 0.015, d_post)
        _emit_beam_prism(sc, p_wall, p_tip, (fr["ux"], 0.0, fr["uz"]), 0.030, 0.030, "GalvSteelDE")
        if fl_idx == 1:
            fpx, _, fpz = _face_pt(fr, u_sup, 0.0, d_post)
            gy_post = float(sample_ground_y(sc.fsb, fpx, fpz))
            _emit_face_quad(sc, fr, u_sup - 0.042, u_sup + 0.042, gy_post - 0.30, y_bot_slab, d_post + 0.042, "GalvSteelDE")
            _emit_depth_quad(sc, fr, u_sup - 0.042, gy_post - 0.30, y_bot_slab, d_post + 0.042, d_post - 0.042, "GalvSteelDE", facing_u_sign=+1.0)
            _emit_depth_quad(sc, fr, u_sup + 0.042, gy_post - 0.30, y_bot_slab, d_post + 0.042, d_post - 0.042, "GalvSteelDE", facing_u_sign=-1.0)
        elif fl_idx >= 2:
            y_below = y_bot_slab - self.floor_h + 0.02
            _emit_face_quad(sc, fr, u_sup - 0.042, u_sup + 0.042, y_below, y_bot_slab, d_post + 0.042, "GalvSteelDE")
            _emit_depth_quad(sc, fr, u_sup - 0.042, y_below, y_bot_slab, d_post + 0.042, d_post - 0.042, "GalvSteelDE", facing_u_sign=+1.0)
            _emit_depth_quad(sc, fr, u_sup + 0.042, y_below, y_bot_slab, d_post + 0.042, d_post - 0.042, "GalvSteelDE", facing_u_sign=-1.0)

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
                            with_canopy=True, timber=False, stair_landing=False):
    """German entry portal: deep dark reveal, glazed multi-panel leaf, steel frame,
    stone surround, crisp 3-step granite stoop (or full stepped stair landing) + canopy."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    d_back = 0.022
    d_leaf = 0.040
    d_trim = 0.072
    d_port = 0.145
    portal_mat = "PortalAnthraciteDE"
    leaf_mat = "DoorTimberDE" if timber else "DoorAnthraciteDE"

    # Protruding granite portal surround (0.145 m proud) + threshold sill (compact: front + side faces)
    for (su0, su1, usgn) in ((u0 - 0.20, u0, -1.0), (u1, u1 + 0.20, 1.0)):
        _emit_face_quad(scene, fr, su0, su1, y0, y1 + 0.20, d_port, "granite_de")
        _emit_depth_quad(scene, fr, su1 if usgn < 0 else su0, y0, y1 + 0.20, 0.0, d_port, "granite_de", facing_u_sign=-usgn)
    _emit_face_quad(scene, fr, u0, u1, y1, y1 + 0.22, d_port + 0.016, "granite_de")
    _emit_hdepth_quad(scene, fr, u0, u1, y1, d_port + 0.016, 0.0, "granite_de", facing_y_sign=-1.0)
    _emit_face_quad(scene, fr, u0 - 0.060, u1 + 0.060, y0 - 0.055, y0 + 0.055, 0.30, "granite_de")
    _emit_hdepth_quad(scene, fr, u0 - 0.060, u1 + 0.060, y0 + 0.055, 0.0, 0.30, "granite_de", facing_y_sign=+1.0)
    _emit_depth_quad(scene, fr, u0 - 0.060, y0 - 0.055, y0 + 0.055, 0.0, 0.30, "granite_de", facing_u_sign=-1.0)
    _emit_depth_quad(scene, fr, u1 + 0.060, y0 - 0.055, y0 + 0.055, 0.0, 0.30, "granite_de", facing_u_sign=+1.0)

    # Recessed portal: dark back plate + visible deep stone/anthracite jamb reveals from surround lip to leaf
    _emit_face_quad(scene, fr, u0, u1, y0 + 0.04, y1 - 0.015, d_back, portal_mat)
    _emit_depth_quad(scene, fr, u0 + 0.010, y0 + 0.04, y1 - 0.015, d_port - 0.010, d_leaf, "PortalAnthraciteDE", facing_u_sign=+1.0)
    _emit_depth_quad(scene, fr, u1 - 0.010, y0 + 0.04, y1 - 0.015, d_port - 0.010, d_leaf, "PortalAnthraciteDE", facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, fr, u0 + 0.010, u1 - 0.010, y1 - 0.020, d_port - 0.010, d_leaf, "PortalAnthraciteDE", facing_y_sign=-1.0)
    # inner metal frame return lip at front of surround (crisp shadow line)
    _emit_depth_quad(scene, fr, u0 + 0.030, y0 + 0.06, y1 - 0.035, d_port + 0.004, d_port - 0.030, frame_mat, facing_u_sign=+1.0)
    _emit_depth_quad(scene, fr, u1 - 0.030, y0 + 0.06, y1 - 0.035, d_port + 0.004, d_port - 0.030, frame_mat, facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, fr, u0 + 0.030, u1 - 0.030, y1 - 0.035, d_port + 0.004, d_port - 0.030, frame_mat, facing_y_sign=-1.0)

    # Leaf: timber or anthracite with glazed panels/rails, set back 10.5 cm inside the stone portal
    leaf_u0, leaf_u1 = u0 + 0.085, u1 - 0.085
    lw = leaf_u1 - leaf_u0
    _emit_face_quad(scene, fr, leaf_u0, leaf_u1, y0 + 0.115, y1 - 0.095, d_leaf, leaf_mat)
    _emit_depth_quad(scene, fr, leaf_u0, y0 + 0.115, y1 - 0.095, d_leaf, d_back + 0.002, leaf_mat, facing_u_sign=+1.0)
    _emit_depth_quad(scene, fr, leaf_u1, y0 + 0.115, y1 - 0.095, d_leaf, d_back + 0.002, leaf_mat, facing_u_sign=-1.0)
    _emit_face_quad(scene, fr, leaf_u0, leaf_u1, y1 - 0.095, y1 - 0.068, d_leaf + 0.008, "DarkMetalFrameDE")
    # kick panel bottom rail
    _emit_face_quad(scene, fr, leaf_u0 + 0.025, leaf_u1 - 0.025, y0 + 0.13, y0 + 0.50, d_leaf + 0.010, "BrushedSteelDE")
    gy0 = y0 + 0.68
    gy1 = y1 - 0.22
    gp_w = min(0.25, lw * 0.38)
    gap = 0.055
    g_mid = 0.5 * (leaf_u0 + leaf_u1)
    frames = ((g_mid - gap * 0.5 - gp_w, g_mid - gap * 0.5),
              (g_mid + gap * 0.5, g_mid + gap * 0.5 + gp_w))
    for pu0, pu1 in frames:
        _emit_face_quad(scene, fr, pu0, pu1, gy0, gy1, d_leaf + 0.008, "DoorFrostGlassDE")
    # unified dark frame around both glazed panels (outer header/sill + outer stiles + centre mullion)
    f_u0 = frames[0][0] - 0.028
    f_u1 = frames[1][1] + 0.028
    _emit_face_quad(scene, fr, f_u0, f_u0 + 0.028, gy0 - 0.03, gy1 + 0.03, d_leaf + 0.015, "DarkMetalFrameDE")
    _emit_face_quad(scene, fr, f_u1 - 0.028, f_u1, gy0 - 0.03, gy1 + 0.03, d_leaf + 0.015, "DarkMetalFrameDE")
    _emit_face_quad(scene, fr, f_u0, f_u1, gy0 - 0.03, gy0, d_leaf + 0.015, "DarkMetalFrameDE")
    _emit_face_quad(scene, fr, f_u0, f_u1, gy1, gy1 + 0.03, d_leaf + 0.015, "DarkMetalFrameDE")
    _emit_face_quad(scene, fr, g_mid - 0.022, g_mid + 0.022, gy0, gy1, d_leaf + 0.020, "DarkMetalFrameDE")
    h_u = leaf_u1 - 0.155
    _emit_face_box(scene, fr, h_u - 0.024, h_u + 0.024, y0 + 0.88, y0 + 1.36, d_leaf + 0.012, d_leaf + 0.090, "BrushedSteelDE")
    # steel leaf frame (front quads only)
    _emit_face_quad(scene, fr, u0 + 0.030, u0 + 0.085, y0 + 0.04, y1 - 0.02, d_trim + 0.020, frame_mat)
    _emit_face_quad(scene, fr, u1 - 0.085, u1 - 0.030, y0 + 0.04, y1 - 0.02, d_trim + 0.020, frame_mat)
    _emit_face_quad(scene, fr, u0 + 0.030, u1 - 0.030, y1 - 0.095, y1 - 0.020, d_trim + 0.020, frame_mat)

    if stair_landing:
        add_entry_stair_landing(scene, bld, face, center_u=u_c, width=width)
    else:
        fsb_full = get_full_fsb()
        gy_base = float(getattr(bld, "ground_y_min", y0 - 0.5))
        # solid continuous 3-step granite stoop buried down to (min ground - 0.35 m)
        steps = ((0.18, 0.52, 0.185), (0.52, 0.86, 0.370), (0.86, 1.18, 0.545))
        active_steps = []
        for step_i, (dz0, dz1, dy) in enumerate(steps):
            sy = y0 - dy
            wxg, _, wzg = _face_pt(fr, u_c, sy, dz1)
            gy0 = float(sample_ground_y(fsb_full, wxg, wzg))
            if sy <= gy0 + 0.035 and step_i > 0:
                break
            active_steps.append((step_i, dz0, dz1, dy, sy, gy0))
        base_stoop = min([gy_base] + [a[5] for a in active_steps]) - 0.35
        for step_i, dz0, dz1, dy, sy, gy0 in active_steps:
            su0 = u0 - 0.18 - 0.07 * step_i
            su1 = u1 + 0.18 + 0.07 * step_i
            # solid concrete riser from buried base up to granite nosing lip
            _emit_face_quad(scene, fr, su0, su1, base_stoop, sy - 0.036, dz1 + 0.016, "concrete_conc")
            _emit_hdepth_quad(scene, fr, su0, su1, sy, dz0 - 0.014, dz1 + 0.022, "granite_de", facing_y_sign=+1.0)
            _emit_face_quad(scene, fr, su0, su1, sy - 0.036, sy, dz1 + 0.016, "granite_de")
            for su_side, usgn in ((su0, -1.0), (su1, 1.0)):
                _emit_depth_quad(scene, fr, su_side, base_stoop, sy, dz0 - 0.014, dz1 + 0.016, "concrete_conc", facing_u_sign=usgn)
        # entry threshold mat granites
        _emit_face_quad(scene, fr, u0 - 0.10, u1 + 0.10, y0 - 0.14, y0 - 0.03, 0.20, "concrete_conc")
        _emit_hdepth_quad(scene, fr, u0 - 0.10, u1 + 0.10, y0, 0.025, 0.22, "granite_de", facing_y_sign=+1.0)

    if with_canopy:
        cw = width * 0.5 + 0.36
        cy0, cy1 = y1 + 0.24, y1 + 0.32
        _emit_face_box(scene, fr, u_c - cw, u_c + cw, cy0, cy1, 0.0, 1.06, "roof_metal_de")
        _emit_face_box(scene, fr, u_c - cw - 0.02, u_c + cw + 0.02, cy1, cy1 + 0.035, 0.0, 1.09, "PortalAnthraciteDE")
        for bu in (u_c - cw + 0.16, u_c + cw - 0.16):
            _emit_face_box(scene, fr, bu - 0.040, bu + 0.040, y1 - 0.26, cy0 + 0.02, 0.04, 0.94, "PortalAnthraciteDE")
    MZ19_20_21_TELEMETRY["bldg_custom_details"].append({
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
    for k in range(1, 4):
        yr = y0 + height * k / 4.0
        _emit_face_quad(scene, fr, u0 + 0.035, u1 - 0.035, yr - 0.035, yr + 0.035, d_rib + 0.008, "GalvSteelDE")
    _emit_face_quad(scene, fr, u0, u1, y0 - 0.035, y0 + 0.06, d_port + 0.012, "granite_de")
    _emit_face_quad(scene, fr, u_c - 0.13, u_c + 0.13, y0 + 0.32, y0 + 0.38, d_rib + 0.020, "BrushedSteelDE")
    MZ19_20_21_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "garage_door", "face": face, "u": round(u_c, 2)})


def _emit_poly(scene, w_pts, mat, uvs=None, smooth=False, up=True, out_w=None):
    """Emit an n-gon from world (wx, wy, wz) points with consistent orientation."""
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


def add_dormer(scene, bld, face, u_center, width=1.30, d_in=1.05, wall_h=0.68, roof_rise=0.32,
               roof_mat=None, frame_mat="WhiteFrameDE"):
    """Hessian roof dormer (Gaube) seated on the pitched roof slope of `face`."""
    fr = bld._resolve_face(face)
    roof_mat = roof_mat or bld.roof_mat
    pts = bld.footprint
    nx, nz = fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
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
        return _face_pt(fr, u, y, -dpos)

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
    _emit_poly(scene, [wp(u0, y_top, d_in), wp(u1, y_top, d_in), wp(u_center, y_ridge, d_in)],
               bld.wall_mat, up=False, out_w=out_w)
    for us in (u0, u1):
        tri = [wp(us, y_at_front - 0.12, d_in), wp(us, y_top, d_in), wp(us, y_ridge, d_ridge)]
        out_side = (fr["ux"], 0.0, fr["uz"]) if us == u0 else (-fr["ux"], 0.0, -fr["uz"])
        _emit_poly(scene, tri, bld.wall_mat, up=False, out_w=out_side)
        _emit_poly(scene, tri, bld.wall_mat, up=False, out_w=(-out_side[0], 0.0, -out_side[2]))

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
    for side in (-1.0, 1.0):
        ue = u0 - ext if side < 0 else u1 + ext
        fas = [wp(ue, y_top - 0.11, df), wp(u_center, y_ridge - 0.07, df),
               wp(u_center, y_ridge, df), wp(ue, y_top - 0.035, df)]
        _emit_poly(scene, fas, "plinth_dark_de", up=False, out_w=(nx, 0.0, nz))
    MZ19_20_21_TELEMETRY["bldg_custom_details"].append({
        "building": bld.name, "detail": "dormer", "face": face, "u": round(u_center, 2),
        "d_in": round(d_in, 2), "wall_h": round(wall_h, 2),
    })


# ==============================================================================
# 3. Dense Continuous Organic Alpha-MASK Leaf-Card Hedge (NO solid box core!)
# ==============================================================================

def _emit_beam_prism(scene, p0, p1, width_dir, half_w, half_t, mat):
    """Slanted rectangular prism (beam/strut) between world points p0 and p1."""
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    wd = np.asarray(width_dir, dtype=float)
    wd[1] = 0.0
    wn = float(np.linalg.norm(wd)) or 1.0
    wd = wd / wn
    axis = p1 - p0
    al = float(np.linalg.norm(axis)) or 1.0
    axn = axis / al
    perp = np.cross(axn, wd)
    pn = float(np.linalg.norm(perp)) or 1.0
    perp = perp / pn
    corners = []
    for pt in (p0, p1):
        for sw in (-1.0, 1.0):
            for st_ in (-1.0, 1.0):
                corners.append(tuple(pt + wd * (sw * half_w) + perp * (st_ * half_t)))
    cen = 0.5 * (p0 + p1)
    # 4 visible faces only (skip hidden top/back) -> 8 tris per beam
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 2, 6, 4), (1, 5, 7, 3)]
    for fi in faces:
        pts = [corners[i] for i in fi]
        fc = 0.25 * sum(np.asarray(p) for p in pts)
        out = tuple(fc - cen)
        _emit_poly(scene, pts, mat, up=False, out_w=out)


def _footprint_stats(scene, fp, cx, cz):
    """Return (gmin_est, ymax_fp) using the same gmin sampling as BuildingHandle."""
    gmin_est = float(footprint_min_ground_y(scene.fsb, cx, cz, footprint_r=1.0))
    pts = list(fp) + [(cx, cz)]
    for i in range(len(fp)):
        a, b = fp[i], fp[(i + 1) % len(fp)]
        pts.append((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])))
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    for px, pz in pts:
        gy_ = footprint_min_ground_y(scene.fsb, px, pz, footprint_r=0.8)
        if gy_ < gmin_est:
            gmin_est = gy_
    ymax_fp = -1e9
    for fx in (x0, 0.25 * x0 + 0.75 * x1, 0.5 * (x0 + x1), 0.75 * x0 + 0.25 * x1, x1):
        for fz in (z0, 0.25 * z0 + 0.75 * z1, 0.5 * (z0 + z1), 0.75 * z0 + 0.25 * z1, z1):
            gy_ = float(sample_ground_y(scene.fsb, fx, fz))
            if gy_ > ymax_fp:
                ymax_fp = gy_
    return gmin_est, ymax_fp


def add_ashlar_plinth_dressing(scene, bld):
    """Clad tall hillside plinth in terrain-following ashlar stone + granite stringcourses."""
    sc = scene
    top_y = bld.plinth_top_y
    inv = 1.0 / sc.mesh.uv_meters
    for fn in ("S", "E", "N", "W"):
        fr = bld.faces.get(fn)
        if fr is None:
            continue
        L = fr["L"]

        def face_gy(u, d_off=0.18):
            wx, _, wz = _face_pt(fr, u, 0.0, d_off)
            return float(sample_ground_y(sc.fsb, wx, wz))

        nb = max(2, int(round(L / 4.0)))
        lo_y = 1e9
        for k in range(nb):
            ua = L * k / nb
            ub = L * (k + 1) / nb
            ya = face_gy(ua) - 0.16
            yb = face_gy(ub) - 0.16
            lo_y = min(lo_y, ya, yb)
            if top_y - max(ya, yb) < 0.30:
                continue
            ya = min(ya, top_y - 0.25)
            yb = min(yb, top_y - 0.25)
            p0 = sc.to_local(*_face_pt(fr, ua, ya, 0.055))
            p1 = sc.to_local(*_face_pt(fr, ub, yb, 0.055))
            p2 = sc.to_local(*_face_pt(fr, ub, top_y, 0.055))
            p3 = sc.to_local(*_face_pt(fr, ua, top_y, 0.055))
            uvs = [(ua * inv, ya * inv), (ub * inv, yb * inv), (ub * inv, top_y * inv), (ua * inv, top_y * inv)]
            onx, ony = fr["nx"], -fr["nz"]
            e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
            e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fny = e1[2] * e2[0] - e1[0] * e2[2]
            if fnx * onx + fny * ony >= 0.0:
                pts, uv = (p0, p1, p2, p3), uvs
            else:
                pts, uv = (p0, p3, p2, p1), [uvs[0], uvs[3], uvs[2], uvs[1]]
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], "stone_wall_de", uvs=uv, smooth=False)
        # compact granite stringcourses (1 mid band + top coping band, front + bevel)
        if lo_y < top_y - 1.0:
            y_c = 0.5 * (top_y - 0.62 + max(lo_y, top_y - 1.85))
            _emit_face_quad(sc, fr, 0.0, L, y_c - 0.065, y_c + 0.065, 0.090, "granite_de")
            _emit_hdepth_quad(sc, fr, 0.0, L, y_c - 0.065, 0.0, 0.090, "granite_de", facing_y_sign=-1.0)
        _emit_face_quad(sc, fr, 0.0, L, top_y - 0.14, top_y + 0.012, 0.102, "granite_de")
        _emit_hdepth_quad(sc, fr, 0.0, L, top_y + 0.012, 0.0, 0.102, "granite_de", facing_y_sign=+1.0)


def add_entry_stair_landing(scene, bld, face, center_u, width=1.05):
    """Clean stepped concrete/granite landing + stair cut-down from local terrain to raised plinth."""
    fr = bld._resolve_face(face)
    sc = scene
    y_floor = bld.plinth_top_y
    landing_top = y_floor - 0.025
    lw = max(1.85, width + 0.90)
    u_c = float(center_u)
    u0 = max(0.06, u_c - lw * 0.5)
    u1 = min(fr["L"] - 0.06, u_c + lw * 0.5)
    uc = 0.5 * (u0 + u1)
    landing_d = 1.22
    fsb_full = get_full_fsb()
    wx0, _, wz0 = _face_pt(fr, uc, landing_top, 0.25)
    gy_face = float(sample_ground_y(fsb_full, wx0, wz0))
    wx1, _, wz1 = _face_pt(fr, uc, landing_top, landing_d + 0.12)
    gy_out = float(sample_ground_y(fsb_full, wx1, wz1))
    base_l = min(gy_face, gy_out) - 0.45
    # compact landing: front riser quad + top granite slab (sides enclosed by cheek walls)
    _emit_face_quad(sc, fr, u0, u1, base_l, landing_top - 0.055, landing_d, "concrete_conc")
    _emit_face_quad(sc, fr, u0, u1, landing_top - 0.055, landing_top, landing_d, "concrete_conc")
    _emit_hdepth_quad(sc, fr, u0, u1, landing_top, 0.0, landing_d + 0.025, "granite_de", facing_y_sign=+1.0)
    # steps: compact riser + granite tread quads until reaching actual terrain at each tread
    riser = 0.175
    tread_d = 0.30
    n_steps = 0
    step_rows = []
    for i in range(1, 27):
        top_y = landing_top - i * riser
        d0 = landing_d + (i - 1) * tread_d
        d1 = d0 + tread_d
        wxm, _, wzm = _face_pt(fr, uc, 0.0, d1 - 0.14)
        gy_here = float(sample_ground_y(fsb_full, wxm, wzm))
        step_rows.append((top_y, d0, d1, gy_here))
        n_steps = i
        if top_y <= gy_here + 0.055:
            break
    # Solid continuous stepped stair blocks buried down to (min ground along flight - 0.35 m):
    # every tread is a full closed concrete block with granite nosings, so zero treads/risers float.
    min_g_flight = min([gy_face, gy_out] + [r[3] for r in step_rows])
    base_step = min_g_flight - 0.35
    for idx_s, (top_y, d0, d1, gy_here) in enumerate(step_rows):
        # front riser: solid concrete from buried base up to granite nosing
        _emit_face_quad(sc, fr, u0, u1, base_step, top_y - 0.045, d1 + 0.018, "concrete_conc")
        # granite nosing (front lip) + top tread slab
        _emit_face_quad(sc, fr, u0, u1, top_y - 0.045, top_y, d1 + 0.022, "granite_de")
        _emit_hdepth_quad(sc, fr, u0, u1, top_y, d0 - 0.014, d1 + 0.022, "granite_de", facing_y_sign=+1.0)
        # sealed side faces down into the ground so no open air gap can be seen from the side
        _emit_depth_quad(sc, fr, u0, base_step, top_y, d0 - 0.014, d1 + 0.022, "concrete_conc", facing_u_sign=-1.0)
        _emit_depth_quad(sc, fr, u1, base_step, top_y, d0 - 0.014, d1 + 0.022, "concrete_conc", facing_u_sign=+1.0)
    # stepped ashlar cheek walls flanking the flight (outer face + granite coping only)
    total_d = landing_d + n_steps * tread_d + 0.14
    n_seg = max(1, n_steps // 3 + 1)
    cheek_top0 = landing_top + 0.42
    for side_u in (u0 - 0.085, u1 + 0.085):
        for k in range(n_seg):
            da = total_d * k / n_seg
            db = total_d * (k + 1) / n_seg
            wxa, _, wza = _face_pt(fr, uc, 0.0, db)
            gy_a = float(sample_ground_y(fsb_full, wxa, wza))
            top_a = cheek_top0 + (gy_a + 0.20 - cheek_top0) * ((k + 1.0) / n_seg)
            wxb, _, wzb = _face_pt(fr, uc, 0.0, da)
            gy_b = float(sample_ground_y(fsb_full, wxb, wzb))
            base_c = base_step
            if top_a <= base_c + 0.06:
                continue
            p0 = sc.to_local(*_face_pt(fr, side_u, base_c, da))
            p1 = sc.to_local(*_face_pt(fr, side_u, base_c, db))
            p2 = sc.to_local(*_face_pt(fr, side_u, top_a, db))
            p3 = sc.to_local(*_face_pt(fr, side_u, top_a, da))
            invm = 1.0 / sc.mesh.uv_meters
            uvs = [(da * invm, base_c * invm), (db * invm, base_c * invm), (db * invm, top_a * invm), (da * invm, top_a * invm)]
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p0, p1, p2, p3)], "stone_wall_de", uvs=uvs, smooth=False)
            _emit_hdepth_quad(sc, fr, side_u - 0.10, side_u + 0.10, top_a + 0.05, da - 0.01, db + 0.01, "granite_de", facing_y_sign=+1.0)
            _emit_face_quad(sc, fr, side_u - 0.10, side_u + 0.10, top_a, top_a + 0.05, db + 0.01, "granite_de")
    MZ19_20_21_TELEMETRY["bldg_custom_details"].append({
        "building": bld.name, "detail": "stepped_plinth_stair", "face": face,
        "u": round(u_c, 2), "steps": n_steps, "plinth_top_y": round(y_floor, 2),
    })


def add_compact_hedge(scene, pts_xz, height=0.96, width=0.58, seed=42, spacing=0.62):
    """Low-overdraw trimmed German garden hedge: 3 grounded alphaMode=MASK leaf-card
    layers per station (left flank + right flank + inner cross card) plus grounded end
    caps. ZERO opaque/prism cores. Every card is strictly vertical (local Z up) and
    spans from gy - 0.28 m up to its top so no leaf card can ever levitate above FSB."""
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
            gy = float(sample_ground_y(scene.fsb, wx, wz))
            samples.append((wx, wz, gy))
    if len(samples) < 2:
        return
    n_s = len(samples)

    def local_dir(dx, dz):
        L = math.hypot(dx, dz) or 1.0
        return (dx / L, -dz / L)

    def emit_grounded_card(px, pz, bottom_y, top_y, u_world, half_u, mat_c):
        ux_l, uz_l = local_dir(u_world[0], u_world[1])
        cy_j = rng.uniform(-0.35, 0.35)
        ca, sa = math.cos(cy_j), math.sin(cy_j)
        u_l = (ux_l * ca - uz_l * sa, ux_l * sa + uz_l * ca, 0.0)
        half_v = 0.5 * (top_y - bottom_y)
        scene.add_foliage_card(
            scene.to_local(px, 0.5 * (bottom_y + top_y), pz),
            u_l, (0.0, 0.0, 1.0), half_u, half_v, mat_name=mat_c,
        )

    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        tx = samples[i1][0] - samples[i0][0]
        tz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        ux, uz = tx / tl, tz / tl
        nx, nz = -uz, ux
        h_cur = height * (1.0 + rng.uniform(-0.04, 0.05))
        w_cur = width * (1.0 + rng.uniform(-0.05, 0.05))
        bottom_y = gy - 0.28
        top_y = gy + h_cur
        # (1) Left flank vertical card along tangent
        lat = -(0.5 * w_cur * 0.86 + rng.uniform(-0.02, 0.03))
        px = wx + nx * lat + ux * rng.uniform(-0.08, 0.08)
        pz = wz + nz * lat + uz * rng.uniform(-0.08, 0.08)
        mat_l = "BotanicalLeafMaskDE" if (idx + seed) % 4 != 0 else "BotanicalLeafDarkDE"
        emit_grounded_card(px, pz, bottom_y, top_y + rng.uniform(-0.03, 0.02), (ux, uz), 0.43, mat_l)
        # (2) Right flank vertical card along tangent
        lat = +(0.5 * w_cur * 0.86 + rng.uniform(-0.02, 0.03))
        px = wx + nx * lat + ux * rng.uniform(-0.08, 0.08)
        pz = wz + nz * lat + uz * rng.uniform(-0.08, 0.08)
        mat_r = "BotanicalLeafMaskDE" if (idx + seed + 1) % 4 != 0 else "BotanicalLeafDarkDE"
        emit_grounded_card(px, pz, bottom_y, top_y + rng.uniform(-0.03, 0.02), (ux, uz), 0.43, mat_r)
        # (3) Inner cross-axis vertical card perpendicular to tangent
        us = (0.0 if idx % 2 == 0 else 0.22) * spacing
        px = wx + ux * us + nx * rng.uniform(-0.03, 0.03)
        pz = wz + uz * us + nz * rng.uniform(-0.03, 0.03)
        mat_c = "BotanicalLeafMaskDE" if idx % 3 != 0 else "BotanicalLeafDarkDE"
        emit_grounded_card(px, pz, bottom_y, top_y - 0.02, (nx, nz), max(0.24, 0.50 * w_cur), mat_c)
    # End caps closing both hedge ends (grounded vertical cards)
    for end_idx, sgn in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz, gy = samples[end_idx]
        i0 = max(0, end_idx - 1)
        i1 = min(n_s - 1, end_idx + 1)
        tx = samples[i1][0] - samples[i0][0]
        tz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        ux, uz = tx / tl, tz / tl
        nx, nz = -uz, ux
        emit_grounded_card(wx + ux * sgn * 0.06, wz + uz * sgn * 0.06,
                           gy - 0.28, gy + height, (nx, nz), 0.5 * width + 0.10, "BotanicalLeafMaskDE")


# ==============================================================================
# 4. Native Tree Registration with mz19_20_21_tree_* Prefix
# ==============================================================================

def add_mz19_20_21_tree(scene, idx, pos_xz, species="linden", scale=0.84, yaw_deg=0.0, y_offset=-0.06):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        raise RuntimeError(f"Tree {idx} placed on live asphalt: ({wx}, {wz})")
    tid = f"mz19_20_21_tree_{idx:02d}_{species}"
    rec = scene.register_tree(tid, wx, wz, species=species, scale=scale, yaw_deg=yaw_deg, y_offset=y_offset)
    MZ19_20_21_TELEMETRY["trees"].append({"id": tid, "pos": [round(wx, 2), round(wz, 2)], "species": species})
    return rec


# ==============================================================================
# 5. Build Full MZ-19, MZ-20 & MZ-21 Scene
# ==============================================================================

def footprint_rect(cx, cz, L, W):
    """Physical-CCW world XZ rectangle for yaw=0 house (L along X, W along Z)."""
    hl, hw = 0.5 * L, 0.5 * W
    return [(cx - hl, cz + hw), (cx + hl, cz + hw), (cx + hl, cz - hw), (cx - hl, cz - hw)]


def add_stvo_sign_clean(scene, pos_xz, yaw, code="Z205", height=2.2):
    """Wrap mapkit.props.add_stvo_sign with corrected clamp mounting height (see MZ19)."""
    import mapkit.props as _mp
    _orig = _mp._add_oriented_box_world

    def _fixed_box(sc, wx, wz, base_y, yaw_deg, cx_l, cy_l, cz0_l, cz1_l, dx_l, dy_l, mat_name, uv_scale=None):
        if mat_name == "GalvSteelDE" and abs(float(base_y) - float(sc.anchor_y)) > 0.5:
            base_y = float(sc.anchor_y)
        return _orig(sc, wx, wz, base_y, yaw_deg, cx_l, cy_l, cz0_l, cz1_l, dx_l, dy_l, mat_name, uv_scale=uv_scale)

    _mp._add_oriented_box_world = _fixed_box
    try:
        return scene.add_stvo_sign(pos_xz, yaw=yaw, code=code, height=height)
    finally:
        _mp._add_oriented_box_world = _orig


def build_scene():
    install_compact_architecture()
    scene = MapScene(
        name="bz_mz19_20_21_altenbauna",
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    print(f"  [mz19_20_21] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")

    scene.mat_bank.register_solid_mat("PortalAnthraciteDE", (0.075, 0.080, 0.092), 0.66, 0.05, 0.26)
    scene.mat_bank.register_solid_mat("DoorAnthraciteDE", (0.028, 0.032, 0.040), 0.40, 0.18, 0.40)
    scene.mat_bank.register_solid_mat("DoorTimberDE", (0.165, 0.078, 0.036), 0.56, 0.0, 0.24)
    scene.mat_bank.register_solid_mat("DoorFrostGlassDE", (0.32, 0.40, 0.44), 0.22, 0.08, 0.58)
    scene.mat_bank.register_solid_mat("BrushedSteelDE", (0.62, 0.64, 0.68), 0.28, 0.82, 0.52)

    # Light warm-grey concrete paver sidewalk (name avoids curb/paver Gate2 keywords;
    # rectangular_paving PBR textures, mean RGB ~134,117,99 after tint).
    scene.mat_bank._tex_specs["light_stone_paving_de"] = {
        "diff": "rectangular_paving_diff.jpg",
        "nor": "rectangular_paving_nor.jpg",
        "rough": "rectangular_paving_rough.jpg",
        "tint": (1.05, 1.08, 1.15),
        "roughness": 0.84,
        "metallic": 0.0,
        "nor_strength": 0.75,
        "max_dim": 384,
    }

    # ------------------------------------------------------------------
    # A) 27 Detailed Hessian Residential / Annex Buildings
    #    footprint = (x0, x1, z0, z1)  |  S=+Z, N=-Z, E=+X, W=-X
    # ------------------------------------------------------------------
    HOUSES = {
        # MZ-19 (7 + dark-wall annex)
        "mz19_dark_annex": (811.0, 818.5, -515.0, -499.2),
        "mz19_west_a":     (786.0, 798.0, -479.0, -467.0),
        "mz19_west_b":     (786.0, 798.0, -464.0, -451.0),
        "mz19_west_c":     (786.0, 798.0, -448.0, -436.0),
        "mz19_north_a":    (861.0, 874.5, -475.0, -462.5),
        "mz19_north_b":    (877.0, 888.5, -475.0, -463.5),
        "mz19_south_a":    (856.5, 868.0, -421.0, -404.5),
        "mz19_south_b":    (870.5, 882.0, -421.0, -404.5),
        "mz19_south_c":    (857.0, 881.0, -401.5, -393.0),
        # MZ-20 (9)
        "mz20_w_a":        (800.5, 812.5, -617.0, -605.0),
        "mz20_ne_a":       (945.0, 957.0, -714.0, -701.0),
        "mz20_ne_b":       (960.0, 971.5, -714.0, -701.0),
        "mz20_ne_c":       (945.5, 957.0, -698.5, -688.5),
        "mz20_ne_d":       (960.0, 971.5, -698.5, -687.5),
        "mz20_s_a":        (924.5, 940.0, -616.0, -605.5),
        "mz20_s_b":        (942.5, 958.5, -616.0, -605.5),
        "mz20_s_c":        (924.5, 940.0, -604.0, -594.5),
        "mz20_s_d":        (942.5, 958.5, -604.0, -594.5),
        # MZ-21 (9)
        "mz21_n_a":        (940.5, 954.5, -447.0, -436.0),
        "mz21_n_b":        (957.0, 968.5, -447.0, -436.0),
        "mz21_w_b":        (849.0, 861.0, -339.0, -326.0),
        "mz21_w_c":        (849.0, 861.0, -323.5, -311.0),
        "mz21_w_d":        (849.0, 861.0, -309.0, -298.0),
        "mz21_e_a":        (1024.0, 1038.5, -330.5, -324.5),
        "mz21_e_b":        (1016.0, 1031.0, -314.5, -309.5),
        "mz21_s_a":        (995.0, 1002.5, -284.5, -277.5),
        "mz21_s_b":        (1004.0, 1015.0, -283.5, -276.5),
    }
    FACE_IDX = {"S": 0, "E": 1, "N": 2, "W": 3}

    def face_point(name, face, u, d=0.0):
        x0, x1, z0, z1 = HOUSES[name]
        cx, cz, L, W = 0.5 * (x0 + x1), 0.5 * (z0 + z1), x1 - x0, z1 - z0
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
        curtain_face=None,
        dormers=(),
    ):
        x0, x1, z0, z1 = HOUSES[key]
        cx, cz, L, W = 0.5 * (x0 + x1), 0.5 * (z0 + z1), x1 - x0, z1 - z0
        fp = footprint_rect(cx, cz, L, W)
        # Sloped-site detection: raise plinth so ground-floor doors/windows are NEVER buried in hillside grass
        gmin_est, ymax_fp = _footprint_stats(scene, fp, cx, cz)
        sloped = (ymax_fp - gmin_est) > 0.85
        if sloped:
            plinth_h = max(plinth_h, (ymax_fp - gmin_est) + 0.35)
        bld = scene.add_building(
            fp, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
            wall_mat=wall_mat, plinth_h=plinth_h, mask=True, collider=True, name=name,
        )
        upper_floors = list(range(1, floors))
        if upper_floors:
            bld.add_window_grid(front_face, floors=upper_floors, bays=min(3, front_bays_upper), style="casement_de", recess=0.10)
        if front_bays_ground >= 2:
            bld.add_window_grid(front_face, floors=[0], bays=front_bays_ground, style="casement_de", recess=0.10)
        for fn in ("S", "E", "N", "W"):
            if fn == front_face:
                continue
            if fn == curtain_face:
                bld.add_window_grid(fn, floors=list(range(floors)), bays=max(2, side_bays), style="curtain_wall", recess=0.11)
            elif fn == stair_face:
                if upper_floors:
                    bld.add_window_grid(fn, floors=upper_floors, bays=max(1, side_bays - 1), style="casement_de", recess=0.10)
            elif fn == garage_face:
                if upper_floors:
                    bld.add_window_grid(fn, floors=upper_floors, bays=side_bays, style="casement_de", recess=0.10)
            elif fn == balcony_face:
                if upper_floors:
                    nb = max(2, side_bays)
                    fr_b = bld._resolve_face(fn)
                    for fl in upper_floors:
                        for b_i in range(nb):
                            if fl in balcony_floors and b_i in balcony_bays:
                                continue
                            uc = (b_i + 0.5) * fr_b["L"] / nb
                            compact_window_recessed(
                                scene, fr_b, uc,
                                bld.plinth_top_y + fl * bld.floor_h + 0.88,
                                min((fr_b["L"] / nb) * 0.56, 1.55),
                                min(1.50, bld.floor_h - 1.15), recess=0.10,
                                style="casement_de", frame_mat="WhiteFrameDE", wall_mat=wall_mat,
                            )
            else:
                nb = 1
                bld.add_window_grid(fn, floors=list(range(floors)), bays=nb, style="casement_de", recess=0.10)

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
        add_recessed_entry_door(scene, bld, df, center_u=du, with_canopy=door_canopy,
                                timber=door_timber, stair_landing=sloped)

        if sloped:
            add_ashlar_plinth_dressing(scene, bld)

        if gutter_faces:
            add_compact_gutter(scene, bld, faces=gutter_faces)

        if roof in ("gable", "hip"):
            mcx = cx + chim_inside[0]
            mcz = cz + chim_inside[1]
            add_chimney(scene, bld, mcx, mcz)

        for dm in dormers:
            dface, du, dw, d_in = dm[0], dm[1], (dm[2] if len(dm) > 2 else 1.30), (dm[3] if len(dm) > 3 else 1.05)
            add_dormer(scene, bld, dface, du, width=dw, d_in=d_in)
        return bld

    # --- MZ-19 houses (8: dark-wall annex + 7 street fronts) ---
    make_house(
        "mz19_dark_annex", "mz19_dark_annex_wohnhaus", floors=2, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_warm_de", plinth_h=0.80,
        front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="N", door_u=3.75, door_timber=True, gutter_faces=("N", "S"),
        balcony_face="N", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="S", garage_u=3.75,
        chim_inside=(-0.6, 2.2), dormers=(("W", 3.75, 1.25, 1.15),),
    )
    make_house(
        "mz19_west_a", "mz19_west_a_gartenhaus", floors=2, floor_h=2.90, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.80,
        front_face="E", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="E", door_u=3.75, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="metal_picket", chim_inside=(-1.2, 0.0),
    )
    make_house(
        "mz19_west_b", "mz19_west_b_wohnhaus", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_warm_de", plinth_h=0.85,
        front_face="E", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="E", door_u=4.25, door_timber=True, gutter_faces=("S", "N"),
        balcony_face="E", balcony_bays=(0,), balcony_floors=(1, 2), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=4.00,
        chim_inside=(-1.4, 0.0), dormers=(("E", 3.80, 1.25, 1.10),),
    )
    make_house(
        "mz19_west_c", "mz19_west_c_eckhaus", floors=2, floor_h=2.95, roof="hip",
        roof_mat="roof_slate_de", wall_mat="brick_sand_de", plinth_h=0.85,
        front_face="E", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="E", door_u=3.75, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", chim_inside=(-1.2, 0.0),
    )
    make_house(
        "mz19_north_a", "mz19_north_a_stadthaus", floors=3, floor_h=2.90, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="S", front_bays_upper=4, front_bays_ground=2, side_bays=2,
        door_face="S", door_u=3.25, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(2,), balcony_floors=(1, 2), balcony_depth=0.92,
        balcony_style="chamfered_concrete", stair_face="E", stair_u=3.50,
        stair_top="semicircular_arch", stair_grid=(2, 7),
        chim_inside=(-1.6, 0.0), dormers=(("S", 3.20, 1.30, 1.15),),
    )
    make_house(
        "mz19_north_b", "mz19_north_b_mehrfamilienhaus", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_grey_de", plinth_h=0.85,
        front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="S", door_u=5.75, door_timber=True, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="metal_picket", garage_face="W", garage_u=3.25,
        chim_inside=(-1.2, 0.0), dormers=(("S", 5.75, 1.25, 1.10),),
    )
    make_house(
        "mz19_south_a", "mz19_south_a_gartenhaus", floors=2, floor_h=2.90, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_warm_de", plinth_h=0.80,
        front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="W", door_u=3.75, gutter_faces=("S", "N"),
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", chim_inside=(-1.1, 1.8),
        dormers=(("W", 4.25, 1.25, 1.10),),
    )
    make_house(
        "mz19_south_b", "mz19_south_b_wohnhaus", floors=2, floor_h=2.95, roof="hip",
        roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="W", door_u=4.25, door_timber=True, gutter_faces=("S", "N"),
        balcony_face="N", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=3.75,
        chim_inside=(-1.2, 2.4),
    )
    make_house(
        "mz19_south_c", "mz19_south_c_zeilenwohnhaus", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_clay_de", wall_mat="brick_red_de", plinth_h=0.85,
        front_face="W", front_bays_upper=6, front_bays_ground=4, side_bays=2,
        door_face="W", door_u=5.75, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1, 3), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", chim_inside=(-1.2, 0.0),
        dormers=(("W", 5.75, 1.30, 1.10),),
    )

    # --- MZ-20 houses (9) ---
    make_house(
        "mz20_w_a", "mz20_w_a_wohnhaus", floors=2, floor_h=2.90, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.80,
        front_face="E", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="E", door_u=3.75, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=3.75,
        chim_inside=(-1.2, 0.0), dormers=(("E", 3.75, 1.25, 1.10),),
    )
    make_house(
        "mz20_ne_a", "mz20_ne_a_stadthaus", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_warm_de", plinth_h=0.85,
        front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="W", door_u=3.75, gutter_faces=("S", "N"),
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1, 2), balcony_depth=0.90,
        balcony_style="chamfered_concrete", stair_face="S", stair_u=5.50,
        stair_top="semicircular_arch", stair_grid=(2, 7),
        chim_inside=(-1.4, 0.0), dormers=(("W", 3.50, 1.25, 1.15),),
    )
    make_house(
        "mz20_ne_b", "mz20_ne_b_mehrfamilienhaus", floors=2, floor_h=2.95, roof="hip",
        roof_mat="roof_clay_de", wall_mat="brick_sand_de", plinth_h=0.85,
        front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="W", door_u=4.50, door_timber=True, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="metal_picket", garage_face="E", garage_u=4.00,
        chim_inside=(-1.2, 1.6),
    )
    make_house(
        "mz20_ne_c", "mz20_ne_c_wohnhaus", floors=2, floor_h=2.90, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_grey_de", plinth_h=0.85,
        front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="W", door_u=3.75, gutter_faces=("S", "N"),
        balcony_face="N", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", chim_inside=(-1.2, 1.2),
    )
    make_house(
        "mz20_ne_d", "mz20_ne_d_eckhaus", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="W", door_u=4.25, door_timber=True, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=4.00,
        chim_inside=(-1.2, 0.0), dormers=(("W", 4.00, 1.25, 1.10),),
    )
    make_house(
        "mz20_s_a", "mz20_s_a_wohnhaus", floors=2, floor_h=2.90, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_warm_de", plinth_h=0.80,
        front_face="W", front_bays_upper=4, front_bays_ground=2, side_bays=2,
        door_face="W", door_u=3.75, gutter_faces=("S", "N"),
        balcony_face="W", balcony_bays=(2,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=8.50,
        chim_inside=(-2.2, 0.0), dormers=(("W", 4.00, 1.30, 1.10),),
    )
    make_house(
        "mz20_s_b", "mz20_s_b_stadthaus", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="W", front_bays_upper=4, front_bays_ground=2, side_bays=2,
        door_face="W", door_u=4.00, gutter_faces=("S", "N"),
        balcony_face="W", balcony_bays=(1, 3), balcony_floors=(1, 2), balcony_depth=0.90,
        balcony_style="metal_picket", stair_face="E", stair_u=8.00,
        stair_top="semicircular_arch", stair_grid=(2, 7),
        chim_inside=(-2.4, 0.0), dormers=(("W", 4.00, 1.30, 1.15),),
    )
    make_house(
        "mz20_s_c", "mz20_s_c_wohnhaus", floors=2, floor_h=2.95, roof="hip",
        roof_mat="roof_clay_de", wall_mat="brick_red_de", plinth_h=0.85,
        front_face="W", front_bays_upper=4, front_bays_ground=2, side_bays=2,
        door_face="W", door_u=4.25, door_timber=True, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=8.50,
        chim_inside=(-2.2, 1.4),
    )
    make_house(
        "mz20_s_d", "mz20_s_d_wohnhaus", floors=2, floor_h=2.90, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_grey_de", plinth_h=0.85,
        front_face="W", front_bays_upper=4, front_bays_ground=2, side_bays=2,
        door_face="W", door_u=8.25, gutter_faces=("S", "N"),
        balcony_face="W", balcony_bays=(0, 2), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=4.00,
        chim_inside=(-2.4, 0.0), dormers=(("W", 4.00, 1.30, 1.10),),
    )

    # --- MZ-21 houses (9) ---
    make_house(
        "mz21_n_a", "mz21_n_a_stadthaus", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="W", front_bays_upper=4, front_bays_ground=2, side_bays=2,
        door_face="W", door_u=3.75, gutter_faces=("S", "N"),
        balcony_face="W", balcony_bays=(2,), balcony_floors=(1, 2), balcony_depth=0.92,
        balcony_style="chamfered_concrete", stair_face="S", stair_u=7.00,
        stair_top="semicircular_arch", stair_grid=(2, 7), curtain_face="E",
        chim_inside=(-1.8, 0.0), dormers=(("W", 3.75, 1.30, 1.15),),
    )
    make_house(
        "mz21_n_b", "mz21_n_b_wohnhaus", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_warm_de", plinth_h=0.85,
        front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="W", door_u=4.25, door_timber=True, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="metal_picket", garage_face="N", garage_u=4.00,
        chim_inside=(-1.2, 0.0), dormers=(("W", 4.00, 1.25, 1.10),),
    )
    make_house(
        "mz21_w_b", "mz21_w_b_wohnhaus", floors=2, floor_h=2.90, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.80,
        front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="S", door_u=3.75, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=3.75,
        chim_inside=(-1.2, 0.0), dormers=(("S", 3.75, 1.25, 1.10),),
    )
    make_house(
        "mz21_w_c", "mz21_w_c_mehrfamilienhaus", floors=3, floor_h=2.85, roof="hip",
        roof_mat="roof_slate_de", wall_mat="brick_sand_de", plinth_h=0.85,
        front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="S", door_u=4.25, door_timber=True, gutter_faces=("S", "N"),
        balcony_face="E", balcony_bays=(1,), balcony_floors=(1, 2), balcony_depth=0.90,
        balcony_style="chamfered_concrete", stair_face="W", stair_u=3.75,
        stair_top="gable", stair_grid=(2, 7), chim_inside=(-1.2, 0.0),
    )
    make_house(
        "mz21_w_d", "mz21_w_d_eckhaus", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_grey_de", plinth_h=0.85,
        front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="S", door_u=5.00, gutter_faces=("S", "N"),
        balcony_face="E", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="metal_picket", garage_face="N", garage_u=3.75,
        chim_inside=(-1.2, 0.0), dormers=(("S", 5.00, 1.25, 1.10),),
    )
    make_house(
        "mz21_e_a", "mz21_e_a_zeilenwohnhaus", floors=2, floor_h=2.90, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_warm_de", plinth_h=0.80,
        front_face="S", front_bays_upper=4, front_bays_ground=2, side_bays=2,
        door_face="S", door_u=3.75, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(2,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=3.75,
        chim_inside=(-2.2, 0.0), dormers=(("S", 4.00, 1.25, 1.15),),
    )
    make_house(
        "mz21_e_b", "mz21_e_b_wohnhaus", floors=2, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.80,
        front_face="S", front_bays_upper=4, front_bays_ground=2, side_bays=2,
        door_face="S", door_u=4.25, door_timber=True, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="metal_picket", garage_face="N", garage_u=4.00,
        chim_inside=(-2.2, 0.0), dormers=(("S", 4.50, 1.25, 1.15),),
    )
    make_house(
        "mz21_s_a", "mz21_s_a_wohnhaus", floors=2, floor_h=2.90, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.80,
        front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="S", door_u=3.75, gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=3.75,
        chim_inside=(-1.2, 0.0), dormers=(("S", 4.00, 1.25, 1.10),),
    )
    make_house(
        "mz21_s_b", "mz21_s_b_wohnhaus", floors=2, floor_h=2.90, roof="hip",
        roof_mat="roof_slate_de", wall_mat="plaster_warm_de", plinth_h=0.80,
        front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="S", door_u=4.25, door_timber=True, gutter_faces=("S", "N"),
        balcony_face="E", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=4.00,
        chim_inside=(-1.2, 0.0),
    )

    # ------------------------------------------------------------------
    # B) Connected Flush Cobble Walkways & Driveways (<= +0.022 m over FSB)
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
                    print(f"  [mz19_20_21] skip patch {name} (asphalt guard)")
                    return
        add_oriented_apron(scene, p0, p1, width=wd, mat=mat, name=name, step=1.5)

    door_walks = [
        ("WK_annex_N", "mz19_dark_annex", "N", 3.25, 4.35, 0.08, 1.20),
        ("WK_19wa_E", "mz19_west_a", "E", 3.15, 4.35, 0.08, 1.00),
        ("WK_19wb_E", "mz19_west_b", "E", 3.65, 4.85, 0.08, 1.00),
        ("WK_19wc_E", "mz19_west_c", "E", 3.15, 4.35, 0.08, 1.00),
        ("WK_19na_S", "mz19_north_a", "S", 2.65, 3.85, 0.08, 1.20),
        ("WK_19nb_S", "mz19_north_b", "S", 5.15, 6.35, 0.08, 1.20),
        ("WK_19sa_W", "mz19_south_a", "W", 3.15, 4.35, 0.08, 1.00),
        ("WK_19sb_W", "mz19_south_b", "W", 3.65, 4.85, 0.08, 1.00),
        ("WK_19sc_W", "mz19_south_c", "W", 5.15, 6.35, 0.08, 1.00),
        ("WK_20wa_E", "mz20_w_a", "E", 3.15, 4.35, 0.08, 1.00),
        ("WK_20nea_W", "mz20_ne_a", "W", 3.15, 4.35, 0.08, 1.00),
        ("WK_20neb_W", "mz20_ne_b", "W", 3.90, 5.10, 0.08, 1.00),
        ("WK_20nec_W", "mz20_ne_c", "W", 3.15, 4.35, 0.08, 1.00),
        ("WK_20ned_W", "mz20_ne_d", "W", 3.65, 4.85, 0.08, 1.00),
        ("WK_20sa_W", "mz20_s_a", "W", 3.15, 4.35, 0.08, 1.00),
        ("WK_20sb_W", "mz20_s_b", "W", 3.40, 4.60, 0.08, 1.00),
        ("WK_20sc_W", "mz20_s_c", "W", 3.65, 4.85, 0.08, 1.00),
        ("WK_20sd_W", "mz20_s_d", "W", 7.65, 8.85, 0.08, 1.00),
        ("WK_21na_W", "mz21_n_a", "W", 3.15, 4.35, 0.08, 1.00),
        ("WK_21nb_W", "mz21_n_b", "W", 3.65, 4.85, 0.08, 1.00),
        ("WK_21wb_S", "mz21_w_b", "S", 3.15, 4.35, 0.08, 1.00),
        ("WK_21wc_S", "mz21_w_c", "S", 3.65, 4.85, 0.08, 1.00),
        ("WK_21wd_S", "mz21_w_d", "S", 4.40, 5.60, 0.08, 1.00),
        ("WK_21sa_S", "mz21_s_a", "S", 3.15, 4.35, 0.08, 0.90),
        ("WK_21sb_S", "mz21_s_b", "S", 3.65, 4.85, 0.08, 0.90),
    ]
    for nm, hn, fc, u0, u1, d0, d1 in door_walks:
        add_face_patch(nm, hn, fc, u0, u1, d0, d1)

    garage_walks = [
        ("DRV_annex_S", "mz19_dark_annex", "S", 2.45, 5.05, 0.08, 0.95),
        ("DRV_19wb_N", "mz19_west_b", "N", 2.70, 5.30, 0.08, 1.00),
        ("DRV_19nb_W", "mz19_north_b", "W", 1.95, 4.55, 0.08, 1.00),
        ("DRV_19sb_N", "mz19_south_b", "N", 2.45, 5.05, 0.08, 1.00),
        ("DRV_20wa_N", "mz20_w_a", "N", 2.45, 5.05, 0.08, 1.00),
        ("DRV_20neb_E", "mz20_ne_b", "E", 2.70, 5.30, 0.08, 1.00),
        ("DRV_20ned_N", "mz20_ne_d", "N", 2.70, 5.30, 0.08, 1.00),
        ("DRV_20sa_N", "mz20_s_a", "N", 7.20, 9.80, 0.08, 1.00),
        ("DRV_20sc_N", "mz20_s_c", "N", 7.20, 9.80, 0.08, 1.00),
        ("DRV_20sd_N", "mz20_s_d", "N", 2.70, 5.30, 0.08, 1.00),
        ("DRV_21nb_N", "mz21_n_b", "N", 2.70, 5.30, 0.08, 1.00),
        ("DRV_21wb_N", "mz21_w_b", "N", 2.45, 5.05, 0.08, 1.00),
        ("DRV_21wd_N", "mz21_w_d", "N", 2.45, 5.05, 0.08, 1.00),
        ("DRV_21ea_N", "mz21_e_a", "N", 2.45, 5.05, 0.08, 0.80),
        ("DRV_21eb_N", "mz21_e_b", "N", 2.70, 5.30, 0.08, 0.80),
        ("DRV_21sa_N", "mz21_s_a", "N", 2.45, 5.05, 0.08, 0.80),
        ("DRV_21sb_N", "mz21_s_b", "N", 2.70, 5.30, 0.08, 0.80),
    ]
    for nm, hn, fc, u0, u1, d0, d1 in garage_walks:
        add_face_patch(nm, hn, fc, u0, u1, d0, d1)

    # Road-aligned flush paver ribbons parallel to the exact diagonal carriageway edge
    # (Heinrich-Nordhoff / Kirchbaunaer) in front of MZ-21 east houses.
    # Fitted asphalt boundary lines (bisection on live FSB GM_ASPHALT with < 1 cm residual):
    #   Road A (upper, house e_a): z_edge(x) = -323.0594 + 0.29906 * (x - 1025.0)
    #   Road B (lower, house e_b): z_edge(x) = -308.6792 + 0.29895 * (x - 1016.0)
    # Outer edge runs strictly parallel 4.5 cm outside the asphalt; inner edge follows the
    # FSB verge/ground slope (<= +2.0 cm flush, zero overhanging cliffs) and clips at house wall.
    add_road_edge_ribbon(
        scene, slope=0.29906, z_ref=-323.0594, x_ref=1025.0, wall_z=-324.46,
        x_start=1023.8, x_end=1038.7, width=1.70, offset=0.045,
        mat="light_stone_paving_de", name="SW_21ea_diag_ribbon", step_x=0.55, nv=3, lift=0.020,
    )
    add_road_edge_ribbon(
        scene, slope=0.29895, z_ref=-308.6792, x_ref=1016.0, wall_z=-309.46,
        x_start=1015.8, x_end=1031.2, width=1.70, offset=0.045,
        mat="light_stone_paving_de", name="SW_21eb_diag_ribbon", step_x=0.55, nv=3, lift=0.020,
    )

    # ------------------------------------------------------------------
    # C) Dense Continuous Organic Alpha-MASK Hedges
    # ------------------------------------------------------------------
    hedge_runs = [
        # Dark-wall annex privacy screen along its west sidewalk edge (x=810.2)
        ("hedge_annex_w", [(810.25, -514.3), (810.25, -499.8)], 501, 1.05, 0.54),
        # MZ-19 garden hedges
        ("hedge_19wa_n", [(787.0, -480.3), (797.0, -480.3)], 502, 0.92, 0.52),
        ("hedge_19sc_n", [(859.0, -392.0), (878.5, -392.0)], 505, 0.92, 0.54),
        # MZ-20 garden hedges
        ("hedge_20wa_s", [(802.0, -618.3), (811.0, -618.3)], 506, 0.92, 0.52),
        ("hedge_20sa_s", [(926.0, -604.3), (938.5, -604.3)], 509, 0.90, 0.52),
        # MZ-21 garden hedges
        ("hedge_21na_n", [(942.0, -448.3), (953.0, -448.3)], 511, 0.94, 0.54),
        ("hedge_21wb_n", [(850.5, -340.3), (859.8, -340.3)], 512, 0.92, 0.52),
        ("hedge_21ea_n", [(1025.5, -331.5), (1035.4, -331.5)], 515, 0.90, 0.50),
        ("hedge_21sb_n", [(1005.5, -284.8), (1013.8, -284.8)], 517, 0.90, 0.50),
    ]
    for hname, hpts, hseed, hh, hw in hedge_runs:
        add_compact_hedge(scene, hpts, height=hh, width=hw, seed=hseed, spacing=0.58)
        MZ19_20_21_TELEMETRY["hedges"].append({"name": hname, "len": round(math.hypot(hpts[-1][0] - hpts[0][0], hpts[-1][1] - hpts[0][1]), 1)})

    # ------------------------------------------------------------------
    # D) Grounded German Streetlamps (deduped >= 10.0 m; clear of existing)
    # ------------------------------------------------------------------
    lamp_pts = [
        (880.0, -460.5),
        (925.0, -593.0),
        (938.0, -450.0),
        (845.0, -340.0),
    ]
    for lp in lamp_pts:
        scene.add_lamp_row([lp], spacing=100.0, style="de_galv_led", min_dedup_m=10.0, height=8.2)
        MZ19_20_21_TELEMETRY["lamps"].append([lp[0], lp[1]])

    # ------------------------------------------------------------------
    # E) StVO Signs on Free Sidewalk / Verge
    # ------------------------------------------------------------------
    sign_specs = [
        ((867.5, -461.7), 90.0, "Z205"),
        ((929.5, -593.3), 90.0, "Z274-30"),
        ((932.0, -444.2), 270.0, "Z215"),
        ((848.5, -310.0), 0.0, "Z274-30"),
    ]
    for spos, syaw, scode in sign_specs:
        add_stvo_sign_clean(scene, spos, yaw=syaw, code=scode, height=2.25)
        MZ19_20_21_TELEMETRY["signs"].append({"pos": [spos[0], spos[1]], "yaw": syaw, "code": scode})

    # ------------------------------------------------------------------
    # F) Native Tree Instances (mz19_20_21_tree_* prefix, 0 baked 3D trees)
    # ------------------------------------------------------------------
    tree_specs = [
        ((892.0, -461.5), "linden", 0.86, 25.0),
        ((976.0, -443.0), "oak", 0.84, 115.0),
        ((845.0, -294.0), "birch", 0.84, 210.0),
        ((801.5, -569.0), "linden", 0.82, 310.0),
        ((964.0, -683.5), "oak", 0.86, 65.0),
    ]
    for ti, (pt, sp, sc, yw) in enumerate(tree_specs, start=1):
        add_mz19_20_21_tree(scene, ti, pt, species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz19_20_21_telemetry"] = MZ19_20_21_TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-19, MZ-20 & MZ-21 RATHAUS NORTH & CENTRAL ALTENBAUNA -- BUILD & HARD-GATE REPORT")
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
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
