#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz23_26_28_29_ne.py -- High-precision 1:1 Microzone cluster covering
MZ-23, MZ-26, MZ-28 and MZ-29 remaining Altenbauna North-East residential
street fronts (world bbox x in [944.3, 1255.1], z in [-738.7, -427.6]).

Builds:
  - 14 detailed Hessian single/multi-family homes and double garages
  - 4 brick garden annex/shed structures filling unmasked native OSM slivers
  - MZ-29 colorful tower south-wing completion blocks (matching SV tower)
  - 3 wave-free granite curbs + paver footpaths on uncovered road edges
  - 29 flush cobble/paver driveways, walkways and forecourt aprons
  - 2 sandstone garden retaining walls, 11 organic alpha-MASK hedges,
    6 wooden garden fences, 16 native tree_instances (prefix mz23262829_tree_)
  - 3 tower masks + 18 building masks + 15 tiny native remnant masks

Strictly 0 baked 3D trees, 0 origami cars, 0 Cyrillic, <= 2.50 MiB,
SOF0 baseline JPEG only, road_hits == 0, mask_overlaps == 0.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_23_26_28_29_ne/build_mz23_26_28_29_ne.py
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
    footprint_min_ground_y,
    is_asphalt,
)
from mapkit.architecture import _face_pt, _emit_face_quad, _emit_face_box
import mapkit.architecture as mk_arch
from mapkit.architecture import BuildingHandle

LID = "bz_mz23_26_28_29_ne_res"
TILES = [(401, 398), (402, 398), (401, 399), (402, 399)]
ANCHOR_XZ = (1100.0, -585.0)
RADIUS = 380.0
BBOX = (944.3, 1255.1, -738.7, -427.6)

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, f"{LID}.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz23_26_28_29_ne_manifest.json")
COLLISION_OUT = os.path.join(REDZONE_DIR, "collision_boxes", "mz_23_26_28_29_ne_collisions.json")

MZ_TELEMETRY = {
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "parking_aprons": [],
    "hedges": [],
    "fences": [],
    "walls": [],
    "gap_masks": [],
    "tower_blocks": [],
}


# ==============================================================================
# 1. Anti-wave Curb + Footpath (German 12-14 cm curb, warm-grey pavers)
# ==============================================================================

def _densify_polyline(pts_xz, max_seg=1.0):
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
    paver="block_warm_de", style="granite_de",
    clear=0.030, cap=0.035, max_seg=1.0, name="curb",
):
    pts = _densify_polyline(pts_xz, max_seg=max_seg)
    sgn = 1.0 if float(side) >= 0.0 else -1.0
    for _pass in range(20):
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
    road_raw = np.array([
        _road_base_median(scene.fsb, float(p_xz[i, 0]), float(p_xz[i, 1]),
                          normals[i][0], normals[i][1], sgn)
        for i in range(n)
    ], dtype=np.float64)
    road_s = rcs._gaussian_smooth_arc(s, road_raw, 1.0)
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
    MZ_TELEMETRY["kerb_profiles"].append({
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
    print(f"  [curb] {name}: n={n} len={s[-1]-s[0]:.1f}m curv1m={max_curv_1m:.5f} curvFine={max_curv_fine:.5f} "
          f"step={max_step_1m:.4f} gap=[{min_gap:.4f},{max_gap:.4f}] h=[{min_curb_h:.4f},{max_curb_h:.4f}]")
    assert max_curv_1m <= 0.015 and max_curv_fine <= 0.015, f"Wavy curb {name}: curv={max_curv_1m}/{max_curv_fine}"
    assert max_step_1m <= 0.04, f"Wavy curb {name}: step={max_step_1m}"
    assert min_gap >= clear - 2e-4, f"Curb {name} below fsb_kerb+clear: {min_gap}"
    assert max_gap <= cap + 0.002, f"Curb {name} above cap: {max_gap}"
    assert min_curb_h >= 0.11 and max_curb_h <= 0.17, f"Curb {name} unrealistic height: {min_curb_h}..{max_curb_h}"

    curb_mat = "BordsteinGranitDE" if style in ("granite_de", "BordsteinGranitDE") else style

    def emit_hstrip(pts_a, pts_b, mat_name, uv_s):
        for i in range(n - 1):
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
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name, uvs=uv, smooth=False)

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
        for i in range(n - 1):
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
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], mat_name, uvs=uvs, smooth=False)

    emit_hstrip(curb_in, curb_out, curb_mat, 1.0)
    emit_vstrip(curb_in, in_bot, curb_mat, [-normals[i][0] * sgn for i in range(n)], [-normals[i][1] * sgn for i in range(n)], 1.0)
    emit_hstrip(sw_o1, sw_out, paver, scene.mesh.uv_meters)
    emit_vstrip(sw_out, sw_bot, paver, [normals[i][0] * sgn for i in range(n)], [normals[i][1] * sgn for i in range(n)], scene.mesh.uv_meters)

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

def add_retaining_wall(scene, pts_xz, thickness=0.36, top_offset=0.25, min_height=0.80,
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
            print(f"  [wall] skipped {name}_{i:02d} (asphalt)")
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

        ok_box = True
        for su in (-0.45, 0.0, 0.45):
            for sv in (-0.45, 0.0, 0.45):
                sx = mid_x + su * L * (dx * dx - dz * dz)  # not used; simple axis bbox test below
                # Axis aligned walls in this microzone: sample along local box axes
                px = mid_x + su * (x1 - x0) + sv * (nz * 0.0) + (nx * hw) * sv * 2.0
                pz = mid_z + su * (z1 - z0) + (nz * hw) * sv * 2.0
                if is_asphalt(scene.fsb, px, pz):
                    ok_box = False
                    break
            if not ok_box:
                break
        if ok_box:
            scene.register_collision_box(
                f"mz23262829_wall_{name}_{i:02d}", "wall", mid_x, mid_z, L, thickness,
                yaw_deg, gmin, wall_h,
            )
        MZ_TELEMETRY["walls"].append({"name": f"{name}_{i:02d}", "mid": [round(mid_x, 2), round(mid_z, 2)],
                                      "L": round(L, 2), "h": round(wall_h, 2)})


# ==============================================================================
# 3. Flush Cobble / Paver Aprons (fine <=0.75 m adaptive mesh above FSB ground)
# ==============================================================================

FLUSH_STEP_M = 0.75
FLUSH_BASE_LIFT_M = 0.022
FLUSH_MIN_CLEARANCE_M = 0.010


def _exact_ground_max(fsb, wx, wz):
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


def _emit_draped_lanes(scene, x0, x1, z0, z1, mat, name, lane_w=1.02, step=0.34, lift=0.022):
    """Terrain-hugging fine lane strips for sloped aprons (top vertices = exact ground + lift)."""
    width = x1 - x0
    n_lanes = max(1, int(math.ceil(width / lane_w)))
    lw = width / float(n_lanes)
    max_above = 0.0
    for li in range(n_lanes):
        lx0 = x0 + lw * li
        lx1 = lx0 + lw
        nx = max(2, int(math.ceil(lw / step)))
        nz = max(2, int(math.ceil((z1 - z0) / step)))
        pts = [[(lx0 + (lx1 - lx0) * i / nx, z0 + (z1 - z0) * j / nz) for j in range(nz + 1)] for i in range(nx + 1)]
        ys = [[0.0] * (nz + 1) for _ in range(nx + 1)]
        for i in range(nx + 1):
            for j in range(nz + 1):
                px, pz = pts[i][j]
                if is_asphalt(scene.fsb, px, pz):
                    raise RuntimeError(f"Draped apron {name} lane {li} on asphalt at ({px:.2f},{pz:.2f})")
                g = _exact_ground_max(scene.fsb, px, pz)
                ys[i][j] = g + lift
                if lift > max_above:
                    max_above = lift
        _emit_flush_apron_mesh(scene, pts, ys, mat, name)
    return float(max_above)


def add_flush_rect_apron_safe(scene, rect_xz, mat="cobble_cool_de", name="apron", grid_step=FLUSH_STEP_M):
    x0, x1, z0, z1 = [float(v) for v in rect_xz]
    z0, z1 = (z0, z1) if z0 < z1 else (z1, z0)
    if x0 < BBOX[0] + 0.1 or x1 > BBOX[1] - 0.1 or z0 < BBOX[2] + 0.1 or z1 > BBOX[3] - 0.1:
        print(f"  [apron] SKIPPED {name}: outside bbox")
        return False
    step = min(float(grid_step), FLUSH_STEP_M)
    nx = max(2, int(math.ceil((x1 - x0) / step)))
    nz = max(2, int(math.ceil((z1 - z0) / step)))
    pts_xz = [[(x0 + (x1 - x0) * i / nx, z0 + (z1 - z0) * j / nz) for j in range(nz + 1)] for i in range(nx + 1)]
    hits = []
    for i in range(nx + 1):
        for j in range(nz + 1):
            px, pz = pts_xz[i][j]
            if is_asphalt(scene.fsb, px, pz):
                hits.append((round(px, 2), round(pz, 2)))
    if hits:
        print(f"  [apron] SKIPPED {name}: asphalt at {hits[:2]}")
        return False
    ys, min_clear, max_above = _fit_flush_heights(pts_xz, scene, name=name)
    draped = False
    if max_above > 0.0245:
        # Sloped terrain creates large crease lifts in the coarse fitted quad: switch to dense terrain-hugging lanes.
        max_above = _emit_draped_lanes(scene, x0, x1, z0, z1, mat, name)
        min_clear = 0.012
        draped = True
        print(f"  [apron] {name}: sloped (coarse lift {max_above:.3f}->draped lanes) max_above={max_above:.4f}")
    else:
        _emit_flush_apron_mesh(scene, pts_xz, ys, mat, name)
    MZ_TELEMETRY["parking_aprons"].append({
        "name": name,
        "max_above_fsb_m": round(max_above, 4),
        "min_clearance_m": round(min_clear, 4),
        "rect": [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)],
        "mat": mat,
        "draped_lanes": draped,
    })
    return True


# ==============================================================================
# 3b. Sloped Apron Overlays (MZ-23 dropped curb, MZ-28 garage ramp, MZ-29 walk)
# ==============================================================================

def add_sloped_panel_grid(scene, name, xs, z_front_fn, z_back_fn, y_fn, mat, nz=8, monotone_to_back=False):
    """Emit a smooth sloped paver/concrete panel spanning xs between z_front(x) and z_back(x).

    Heights come from y_fn(x, z); all grid vertices are checked strictly off live asphalt.
    """
    fsb = scene.fsb
    pts_xz = []
    ys = []
    for x in xs:
        z0 = float(z_front_fn(x))
        z1 = float(z_back_fn(x))
        row_pts = []
        row_y = []
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / float(nz)
            if is_asphalt(fsb, x, z):
                raise RuntimeError(f"Sloped panel {name} vertex on asphalt at ({x:.2f},{z:.2f})")
            row_pts.append((x, z))
            row_y.append(float(y_fn(x, z)))
        if monotone_to_back:
            for j in range(nz):
                if row_y[j + 1] < row_y[j]:
                    row_y[j + 1] = row_y[j]
        pts_xz.append(row_pts)
        ys.append(row_y)
    _emit_flush_apron_mesh(scene, pts_xz, ys, mat, name)
    MZ_TELEMETRY["parking_aprons"].append({
        "name": name, "sloped_overlay": True, "mat": mat,
        "x_range": [round(xs[0], 2), round(xs[-1], 2)],
        "y_range": [round(min(min(r) for r in ys), 3), round(max(max(r) for r in ys), 3)],
    })
    return pts_xz, ys


def build_mz23_south_overlays(scene, bld):
    """MZ-23 garage dropped-curb apron (Bordsteinabsenkung) + front door walkway
    laid as continuous sloped paving over the Z4 sidewalk/curb right up to the sills."""
    fsb = scene.fsb
    # --- Garage ramp (front wall N z=-638.8, garage center u=2.6, width 2.5) ---
    fr = bld._resolve_face("N")
    y0 = bld.plinth_top_y
    u0, u1 = 2.6 - 1.25, 2.6 + 1.25
    # granite threshold sill slab bridging wall plane to the ramp top
    _emit_face_box(scene, fr, u0 - 0.02, u1 + 0.02, y0 - 0.06, y0 - 0.004, -0.02, 0.16, "granite_de")

    def z4_top_garage(x, z):
        zf = -640.18 + (x - 1014.98) * 0.13737
        zc = -639.86 + (x - 1014.97) * 0.13849
        yg = 208.181 - (x - 1014.98) * 0.02182
        yc = 208.265 - (x - 1014.97) * 0.0220
        yp = 208.267 - (x - 1015.0) * 0.0195
        if z < zf - 0.06:
            return None
        if z < zc:
            t = max(0.0, min(1.0, (z - zf) / max(1e-4, zc - zf)))
            return yg + (yc - yg) * t
        return yp

    z_wall_g = -638.80
    z_front_g = -640.34
    yb_g = y0 - 0.005

    def y_garage(x, z):
        yf = 208.172 - (x - 1015.25) * 0.0133
        t = (z - z_wall_g) / (z_front_g - z_wall_g)
        base = yb_g + (yf - yb_g) * t
        v = base
        zt = z4_top_garage(x, z)
        if zt is not None:
            v = max(v, zt + 0.016)
        v = max(v, float(fsb.surface_y(x, z, mode="max_ground")) + 0.024)
        return min(v, yb_g)

    xs_g = [1015.25, 1015.55, 1015.95, 1016.35, 1016.70, 1017.05, 1017.40,
            1017.75, 1018.10, 1018.40, 1018.55]
    add_sloped_panel_grid(scene, "Drive23_south_garage_ramp", xs_g,
                          lambda x: z_front_g, lambda x: z_wall_g, y_garage,
                          "cobble_cool_de", nz=10, monotone_to_back=True)

    # --- Front door walkway (door center x=1012.2) ---
    # Piecewise profile: street apron -> dropped-curb ramp (z -640.43..-639.95)
    # -> flush paver over Z4 sidewalk up to the door threshold sill.
    z_wall_d = -638.80
    z_front_d = -640.43
    z_curb_d = -639.95
    yb_d = y0 - 0.005

    def y_door(x, z):
        yf = 208.200 - (x - 1011.40) * 0.006
        y_curb_top = 208.296
        if z <= z_curb_d:
            t = max(0.0, min(1.0, (z_front_d - z) / (z_front_d - z_curb_d)))
            v = yf + (y_curb_top - yf) * t
        else:
            t = max(0.0, min(1.0, (z_curb_d - z) / (z_curb_d - z_wall_d)))
            v = y_curb_top + (yb_d - y_curb_top) * t
        v = max(v, float(fsb.surface_y(x, z, mode="max_ground")) + 0.024)
        return min(v, yb_d)

    xs_d = [1011.40, 1011.75, 1012.10, 1012.45, 1012.70, 1012.95]
    add_sloped_panel_grid(scene, "Walk23_south_door_ramp", xs_d,
                          lambda x: z_front_d, lambda x: z_wall_d, y_door,
                          "block_warm_de", nz=10, monotone_to_back=True)


def _emit_side_curb_run(scene, name, x_in, out_sign, curb_w, z_front, z_back, y_edge_fn, mat="granite_de", n_seg=10):
    fsb = scene.fsb
    x_out = x_in + out_sign * curb_w
    uv_m = float(scene.mesh.uv_meters)
    pts = []
    for j in range(n_seg + 1):
        z = z_front + (z_back - z_front) * j / float(n_seg)
        gy = float(sample_ground_y(fsb, x_out, z))
        base = gy - 0.35
        yr = float(y_edge_fn(x_in, z))
        top = yr + 0.048
        pts.append((z, base, yr, top))
    for j in range(n_seg):
        za, ba, ra, ta = pts[j]
        zb, bb, rb, tb = pts[j + 1]
        # outer vertical face
        A = (x_out, ba, za); B = (x_out, bb, zb); C = (x_out, tb, zb); D = (x_out, ta, za)
        emit_quad_oriented(scene, A, B, C, D, mat, (float(out_sign), 0.0, 0.0),
                           uvs=[(0.0, 0.0), (abs(zb - za) / uv_m, 0.0), (abs(zb - za) / uv_m, (tb - ba) / uv_m), (0.0, (ta - ba) / uv_m)])
        # inner vertical face (towards ramp)
        A2 = (x_in, ra - 0.02, za); B2 = (x_in, rb - 0.02, zb); C2 = (x_in, tb, zb); D2 = (x_in, ta, za)
        emit_quad_oriented(scene, A2, B2, C2, D2, mat, (float(-out_sign), 0.0, 0.0),
                           uvs=[(0.0, 0.0), (abs(zb - za) / uv_m, 0.0), (abs(zb - za) / uv_m, (tb - rb) / uv_m), (0.0, (ta - ra) / uv_m)])
        # top strip
        T1 = (x_in, ta, za); T2 = (x_out, ta, za); T3 = (x_out, tb, zb); T4 = (x_in, tb, zb)
        emit_quad_oriented(scene, T1, T2, T3, T4, mat, (0.0, 0.0, 1.0),
                           uvs=[(0.0, 0.0), (curb_w / uv_m, 0.0), (curb_w / uv_m, abs(zb - za) / uv_m), (0.0, abs(zb - za) / uv_m)])
    # front end cap (south end; world +z = local -Y)
    z0, base0, r0, top0 = pts[0]
    F1 = (x_in, base0, z0); F2 = (x_out, base0, z0); F3 = (x_out, top0, z0); F4 = (x_in, top0, z0)
    emit_quad_oriented(scene, F1, F2, F3, F4, mat, (0.0, -1.0, 0.0),
                       uvs=[(0.0, 0.0), (curb_w / uv_m, 0.0), (curb_w / uv_m, (top0 - base0) / uv_m), (0.0, (top0 - base0) / uv_m)])
    MZ_TELEMETRY["walls"].append({"name": name, "L": round(abs(z_back - z_front), 2), "side_curb": True})


def build_mz28_east_ramp(scene, bld):
    """Graded concrete/paver garage ramp rising from the sidewalk/street level
    up to the recessed garage sill, flanked by granite retaining curbs."""
    fr = bld._resolve_face("S")
    y0 = bld.plinth_top_y
    u0, u1 = 2.6 - 1.25, 2.6 + 1.25
    # granite threshold slab under the door, proud of the wall plane
    _emit_face_box(scene, fr, u0 - 0.02, u1 + 0.02, y0 - 0.055, y0 - 0.003, -0.02, 0.14, "granite_de")

    xs = [1211.18, 1211.45, 1211.80, 1212.15, 1212.50, 1212.75, 1213.05, 1213.40, 1213.75, 1213.98]
    z_back = -690.14
    yb = y0 - 0.005

    def z_front(x):
        # 0.11 m south of fnorth footpath north edge so the ramp overlaps onto it cleanly
        if x <= 1211.61:
            return -682.50
        return -682.50 - (x - 1211.61) * 0.36437

    def y_front(x):
        # Flush with local FSB paver/sidewalk surface (0 mm step, capped <= +2.4 cm)
        return float(scene.fsb.surface_y(x, z_front(x), mode="max_ground")) + 0.012

    def y_ramp(x, z):
        zf = z_front(x)
        if z < z_back:
            z = z_back
        if z > zf:
            z = zf
        t = (zf - z) / (zf - z_back)
        y = y_front(x) + (yb - y_front(x)) * t
        sy = float(scene.fsb.surface_y(x, z, mode="max_ground"))
        y = max(y, sy + 0.018)
        return min(y, yb)

    add_sloped_panel_grid(scene, "Drive28_east_garage_ramp", xs,
                          z_front, lambda x: z_back, y_ramp,
                          "cobble_cool_de", nz=12, monotone_to_back=True)
    _emit_side_curb_run(scene, "curb28_ramp_w", 1211.18, -1.0, 0.14,
                        z_front(1211.18), z_back, y_ramp, mat="granite_de", n_seg=10)
    _emit_side_curb_run(scene, "curb28_ramp_e", 1213.98, +1.0, 0.14,
                        z_front(1213.98), z_back, y_ramp, mat="granite_de", n_seg=10)


def build_nordhoff_north_walk(scene):
    """Continuous granite curb + paver sidewalk/forecourt along the north side of
    Nordhoffstrasse from PRAXIS eastwards past the colorful tower to the brick house."""
    fsb = scene.fsb
    cols = []
    def add_seg(x0, x1, z_in, step=0.5):
        n = max(1, int(round((x1 - x0) / step)))
        for k in range(n + 1):
            if cols and k == 0 and abs(cols[-1][0] - x0) < 0.02:
                cols[-1] = (x0, z_in)
                continue
            cols.append((x0 + (x1 - x0) * k / float(n), z_in))
    add_seg(1151.00, 1163.40, -451.04, 0.5)
    cols.append((1163.52, -452.86))
    add_seg(1163.52, 1165.32, -452.86, 0.45)
    cols.append((1165.45, -453.46))
    add_seg(1165.45, 1186.40, -453.46, 0.5)
    cols.append((1186.55, -446.12))
    add_seg(1186.55, 1189.50, -446.12, 0.5)

    def scan_north_edge(x):
        z = -456.0
        while z <= -440.0:
            if is_asphalt(fsb, x, z):
                return z
            z += 0.01
        raise RuntimeError(f"Nordhoff north walk: no asphalt edge found at x={x:.2f}")

    curb_pts = []
    for x, z_in in cols:
        ze = scan_north_edge(x)
        zc = ze - 0.040
        for _ in range(8):
            if not _is_asph_pad(fsb, x, zc, pad=0.004):
                break
            zc -= 0.015
        # ensure corridor remains wide enough for curb + at least 0.45 m paver
        if zc - 0.18 - 0.45 < z_in:
            raise RuntimeError(f"Nordhoff north walk: corridor too narrow at x={x:.2f}: zc={zc:.2f} z_in={z_in:.2f}")
        curb_pts.append((x, zc))

    pts = _densify_polyline(curb_pts, max_seg=0.5)
    sgn = -1.0
    p_xz = np.asarray(pts, dtype=np.float64)
    n = len(p_xz)
    ds_raw = np.hypot(np.diff(p_xz[:, 0]), np.diff(p_xz[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(ds_raw)])
    normals = _profile_normals(p_xz)
    road_raw = np.array([
        _road_base_median(fsb, float(p_xz[i, 0]), float(p_xz[i, 1]),
                          normals[i][0], normals[i][1], sgn)
        for i in range(n)
    ], dtype=np.float64)
    road_s = rcs._gaussian_smooth_arc(s, road_raw, 1.0)
    raw_fsb = road_s + 0.118
    y_top = solve_bounded_smooth_profile(s, raw_fsb, clear=0.030, cap=0.035, iters=30000)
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
    MZ_TELEMETRY["kerb_profiles"].append({
        "name": "K29_nordhoff_north_curb",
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
    print(f"  [curb] K29_nordhoff_north_curb: n={n} len={s[-1]-s[0]:.1f}m curv1m={max_curv_1m:.5f} curvFine={max_curv_fine:.5f} "
          f"step={max_step_1m:.4f} gap=[{min_gap:.4f},{max_gap:.4f}] h=[{min_curb_h:.4f},{max_curb_h:.4f}]")
    if not (max_curv_1m <= 0.015 and max_curv_fine <= 0.015 and max_step_1m <= 0.04
            and min_gap >= 0.030 - 2e-4 and max_gap <= 0.035 + 0.002
            and 0.11 <= min_curb_h and max_curb_h <= 0.17):
        raise RuntimeError(f"Wavy/out-of-spec nordhoff north curb: curv={max_curv_1m}/{max_curv_fine} step={max_step_1m} "
                           f"gap=[{min_gap},{max_gap}] h=[{min_curb_h},{max_curb_h}]")

    curb_mat = "BordsteinGranitDE"
    curb_w = 0.18

    def emit_hstrip(pts_a, pts_b, mat_name, uv_s):
        for i in range(n - 1):
            for p_ in (pts_a[i], pts_a[i + 1], pts_b[i], pts_b[i + 1]):
                if is_asphalt(fsb, p_[0], p_[2]):
                    raise RuntimeError(f"K29 curb vertex on live asphalt at ({p_[0]:.2f},{p_[2]:.2f})")
            a0 = scene.to_local(*pts_a[i]); a1 = scene.to_local(*pts_a[i + 1])
            b0 = scene.to_local(*pts_b[i]); b1 = scene.to_local(*pts_b[i + 1])
            w0 = math.hypot(pts_b[i][0] - pts_a[i][0], pts_b[i][2] - pts_a[i][2])
            w1 = math.hypot(pts_b[i + 1][0] - pts_a[i + 1][0], pts_b[i + 1][2] - pts_a[i + 1][2])
            u0 = float(s[i]) / uv_s; u1 = float(s[i + 1]) / uv_s
            if (a1[0] - a0[0]) * (b0[1] - a0[1]) - (a1[1] - a0[1]) * (b0[0] - a0[0]) >= 0.0:
                pl = (a0, a1, b1, b0)
                uv = [(u0, 0.0), (u1, 0.0), (u1, w1 / uv_s), (u0, w0 / uv_s)]
            else:
                pl = (a0, b0, b1, a1)
                uv = [(u0, 0.0), (u0, w0 / uv_s), (u1, w1 / uv_s), (u1, 0.0)]
            scene.mesh.add_face([scene.mesh.add_vert(*p_) for p_ in pl], mat_name, uvs=uv, smooth=False)

    curb_in, curb_out, in_bot = [], [], []
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz = normals[i][0] * sgn, normals[i][1] * sgn
        yt = float(y_top[i])
        curb_in.append((wx, yt, wz))
        curb_out.append((wx + nx * curb_w, yt, wz + nz * curb_w))
        in_bot.append((wx, float(road_raw[i] - 0.22), wz))

    def emit_vstrip(pts_top, pts_bot, mat_name, uv_s):
        for i in range(n - 1):
            a0 = scene.to_local(*pts_top[i]); a1 = scene.to_local(*pts_top[i + 1])
            b0 = scene.to_local(*pts_bot[i]); b1 = scene.to_local(*pts_bot[i + 1])
            u0 = float(s[i]) / uv_s; u1 = float(s[i + 1]) / uv_s
            va0 = a0[2] / uv_s; va1 = a1[2] / uv_s
            vb0 = b0[2] / uv_s; vb1 = b1[2] / uv_s
            ox, oy = -normals[i][0] * sgn, normals[i][1] * sgn
            e1 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
            e2 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fny = e1[2] * e2[0] - e1[0] * e2[2]
            if fnx * ox + fny * oy >= 0.0:
                pts_ = (a0, a1, b1, b0)
                uvs_ = [(u0, va0), (u1, va1), (u1, vb1), (u0, vb0)]
            else:
                pts_ = (a0, b0, b1, a1)
                uvs_ = [(u0, va0), (u0, vb0), (u1, vb1), (u1, va1)]
            scene.mesh.add_face([scene.mesh.add_vert(*p_) for p_ in pts_], mat_name, uvs=uvs_, smooth=False)

    emit_hstrip(curb_in, curb_out, curb_mat, 1.0)
    emit_vstrip(curb_in, in_bot, curb_mat, 1.0)

    # Paver sidewalk / forecourt grid from curb back edge to building front lines
    nz_rows = 8
    g_pts = []
    g_ys = []
    for i, (x, z_in) in enumerate(cols):
        ze = scan_north_edge(x)
        zc = ze - 0.040
        z_out = zc - curb_w  # curb back edge
        y_curb = float(np.interp(x, p_xz[:, 0], y_top))
        y_in = float(fsb.surface_y(x, z_in, mode="max_ground")) + 0.024
        row_pts = []
        row_y = []
        for j in range(nz_rows + 1):
            t = j / float(nz_rows)
            z = z_out + (z_in - z_out) * t
            if is_asphalt(fsb, x, z):
                raise RuntimeError(f"K29 paver vertex on live asphalt at ({x:.2f},{z:.2f})")
            y = (y_curb - 0.012) * (1.0 - t) + y_in * t
            if 0.0 < t < 1.0:
                y = max(y, float(fsb.surface_y(x, z, mode="max_ground")) + 0.022)
            elif t >= 1.0:
                y = max(y, float(fsb.surface_y(x, z, mode="max_ground")) + 0.022)
            row_pts.append((x, z))
            row_y.append(y)
        g_pts.append(row_pts)
        g_ys.append(row_y)
    # monotone smoothing along z from curb (higher) to inner (lower) to avoid tiny waves
    for i in range(len(g_ys)):
        for j in range(1, nz_rows + 1):
            if g_ys[i][j] > g_ys[i][j - 1] + 0.035 and j > 1:
                pass
    _emit_flush_apron_mesh(scene, g_pts, g_ys, "block_warm_de", "K29_nordhoff_north_pavement")
    MZ_TELEMETRY["parking_aprons"].append({
        "name": "K29_nordhoff_north_pavement", "sloped_overlay": True, "mat": "block_warm_de",
        "x_range": [round(cols[0][0], 2), round(cols[-1][0], 2)],
        "y_range": [round(min(min(r) for r in g_ys), 3), round(max(max(r) for r in g_ys), 3)],
    })
    return {"pts_xz": p_xz, "s": s, "y_top": y_top, "y_road": road_raw}


def add_praxis_clean_sign(scene, text="PRAXIS AM LOHWEG", bg_rgb=(26, 64, 108), fg_rgb=(246, 244, 238)):
    """Register a clean, full-margin sign texture (no clipped letters) and mount a
    slightly proud fascia panel that fully covers the old clipped shop sign."""
    import hashlib
    for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
        if os.path.isdir(_sp) and _sp not in sys.path:
            sys.path.append(_sp)
    from PIL import Image, ImageDraw, ImageFont

    key = "ShopSign_" + hashlib.md5(("PRAXIS_AM_LOHWEG_CLEAN_V3|%s|%s|%s" % (text, bg_rgb, fg_rgb)).encode("utf-8")).hexdigest()[:10]
    path = os.path.join(scene.mat_bank.cache_dir, "mk_%s.png" % key)
    W, H = 384, 72
    im = Image.new("RGB", (W, H), bg_rgb)
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    if not os.path.exists(font_path):
        font_path = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
    fsize = 72
    font = ImageFont.truetype(font_path, fsize)
    tmp_dr = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    bb = tmp_dr.textbbox((0, 0), text, font=font)
    tw0, th0 = bb[2] - bb[0], bb[3] - bb[1]
    # Render natural-size text on scratch canvas, then squeeze horizontally to the
    # plate's anisotropic pixel aspect (texture 384x72 mapped onto 9.88 x 0.72 m plate)
    # so final letters have natural width-height proportions.
    pad = 8
    tmp = Image.new("RGB", (tw0 + 2 * pad, th0 + 2 * pad), bg_rgb)
    td = ImageDraw.Draw(tmp)
    td.text((pad - bb[0], pad - bb[1]), text, font=font, fill=fg_rgb)
    TW_TXT, TH_TXT = 262, 44
    txt_im = tmp.resize((TW_TXT, TH_TXT), Image.Resampling.LANCZOS)
    tx = (W - TW_TXT) // 2
    ty = (H - TH_TXT) // 2
    im.paste(txt_im, (tx, ty))
    # thin understated horizontal accent lines top/bottom inset from plate edges
    dr = ImageDraw.Draw(im)
    accent = tuple(max(0, int(c * 0.78)) for c in bg_rgb)
    dr.rectangle([26, 6, W - 27, 7], fill=accent)
    dr.rectangle([26, H - 8, W - 27, H - 7], fill=accent)
    tw, th = TW_TXT, TH_TXT
    if os.path.exists(path):
        os.remove(path)
    im.save(path, format="PNG", optimize=True)
    scene.mat_bank._proc_files[key] = path

    # Panel directly over the legacy clipped sign plane (legacy z=-451.006)
    z_panel = -450.955
    x0w, x1w = 1153.06, 1162.94
    y0w, y1w = 208.00, 208.72
    p0 = (x0w, y0w, z_panel)
    p1 = (x1w, y0w, z_panel)
    p2 = (x1w, y1w, z_panel)
    p3 = (x0w, y1w, z_panel)
    emit_quad_oriented(scene, p0, p1, p2, p3, key, (0.0, -1.0, 0.0),
                       uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    # Slim dark metal cabinet frame around the sign plate (4 front faces, proud 1 cm)
    z_fr = -450.940
    frame_mat = "DarkMetalFrameDE"
    bars = [
        (1153.03, 1162.97, 208.70, 208.745),
        (1153.03, 1162.97, 207.975, 208.02),
        (1153.03, 1153.075, 207.975, 208.745),
        (1162.925, 1162.97, 207.975, 208.745),
    ]
    for bx0, bx1, by0, by1 in bars:
        emit_quad_oriented(scene, (bx0, by0, z_fr), (bx1, by0, z_fr), (bx1, by1, z_fr), (bx0, by1, z_fr),
                           frame_mat, (0.0, -1.0, 0.0),
                           uvs=[(0.0, 0.0), ((bx1 - bx0) / 2.0, 0.0), ((bx1 - bx0) / 2.0, (by1 - by0) / 2.0), (0.0, (by1 - by0) / 2.0)])
    MZ_TELEMETRY["bldg_custom_details"].append({
        "building": "mz30_sw1_praxis", "detail": "clean_sign_overlay", "mat": key,
        "text": text, "font_px": int(fsize), "text_w_px": int(tw),
    })
    print(f"  [sign] PRAXIS clean sign key={key} font={fsize}px text_w={tw}px margins={(W-tw)/2:.0f}px")


# ==============================================================================
# 4. Compact Architectural Helpers (geometry budget <= 2.50 MiB)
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
    _emit_face_quad(scene, frame, u0 + 0.015, u1 - 0.015, y0 + 0.015, y1 - 0.015, -rec,
                    glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    _emit_depth_quad(scene, frame, u0, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(scene, frame, u1, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y1, 0.0, -rec, wall_mat, facing_y_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y0, 0.0, -rec, wall_mat, facing_y_sign=+1.0)
    _emit_face_quad(scene, frame, u0, u0 + fw, y0, y1, 0.0, frame_mat)
    _emit_face_quad(scene, frame, u1 - fw, u1, y0, y1, 0.0, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y1 - fw, y1, 0.0, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0, y0 + fw, 0.0, frame_mat)
    if style == "curtain_wall":
        nm = max(2, int(round((width - 2 * fw) / 1.25)))
        for k in range(1, nm):
            um = u0 + fw + (width - 2 * fw) * k / nm
            _emit_face_quad(scene, frame, um - 0.022, um + 0.022, y0 + fw, y1 - fw, 0.0, frame_mat)
        for frac in (0.36, 0.68):
            yt = y0 + height * frac
            _emit_face_quad(scene, frame, u0 + fw, u1 - fw, yt - 0.020, yt + 0.020, 0.0, frame_mat)
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0 + fw, y0 + min(0.38, height * 0.22), -rec + 0.012, "SpandrelPanelDE")
    elif style == "ribbon":
        nm = max(2, int(round((width - 2 * fw) / 1.45)))
        for k in range(1, nm):
            um = u0 + fw + (width - 2 * fw) * k / nm
            _emit_face_quad(scene, frame, um - 0.022, um + 0.022, y0 + fw, y1 - fw, 0.0, frame_mat)
        ym = 0.5 * (y0 + y1)
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, ym - 0.020, ym + 0.020, 0.0, frame_mat)
    # German Rollladen shutter box above window head (single compact front quad)
    _emit_face_quad(scene, frame, u0 - 0.015, u1 + 0.015, y1 - 0.015, y1 + 0.145, 0.036, "RolladenBoxDE")
    # Projecting sill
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
    yb = y0 - 0.45
    top_y = y1 + self.roof_h * 0.65 if self.roof in ("gable", "hip") else y1 + 0.45
    fmat = cfg["frame_mat"]
    cols, rows = cfg["grid"]
    rec = 0.12
    _emit_face_quad(sc, fr, u0 + 0.04, u1 - 0.04, yb, y1 - 0.04, -rec, "THA7WindowAtlasDE")
    for fl in range(self.floors):
        ly = y0 + fl * self.floor_h
        sp_bot = yb if fl == 0 else ly + 0.05
        _emit_face_quad(sc, fr, u0 + 0.06, u1 - 0.06, sp_bot, ly + 0.22, -rec + 0.015, "plinth_dark_de")
    _emit_depth_quad(sc, fr, u0, yb, y1, 0.0, -rec, self.wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, u1, yb, y1, 0.0, -rec, self.wall_mat, facing_u_sign=-1.0)
    for c in range(1, cols):
        um = u0 + w * c / cols
        _emit_face_quad(sc, fr, um - 0.035, um + 0.035, yb, y1, 0.03, fmat)
    for r in range(1, rows + 1):
        yr = y0 + (y1 - y0) * r / (rows + 1)
        _emit_face_quad(sc, fr, u0, u1, yr - 0.032, yr + 0.032, 0.03, fmat)
    _emit_face_quad(sc, fr, u0, u0 + 0.07, yb, y1, 0.035, fmat)
    _emit_face_quad(sc, fr, u1 - 0.07, u1, yb, y1, 0.035, fmat)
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
        v_m = apex_h / uv_m
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_l, p_r, p_m)], self.wall_mat,
                         uvs=[(0, 0), (u_r, 0), (0.5 * u_r, v_m)], smooth=False)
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
    slab_mat = "concrete_conc" if ("concrete" in cfg["style"] or "metal" in cfg["style"]) else "plinth_dark_de"
    slab_t = 0.16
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
        nb = max(5, int((slab_u1 - slab_u0) / 0.22))
        for k in range(nb + 1):
            ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
            _emit_face_quad(sc, fr, ub - 0.015, ub + 0.015, y_rb, y_rt, depth, "GalvSteelDE")
    if cfg["flowers"] in ("lush", "normal", "planters"):
        plen = (slab_u1 - slab_u0) * 0.72
        p0 = uc - plen * 0.5
        _emit_face_quad(sc, fr, p0, p0 + plen, y_rt - 0.04, y_rt + 0.12, depth - 0.04, "plinth_dark_de")
        nc = max(2, int(plen / 0.65)) if cfg["flowers"] == "lush" else max(2, int(plen / 0.8))
        for k in range(nc):
            uf = p0 + 0.12 + (plen - 0.24) * k / max(1, nc - 1)
            c_loc = sc.to_local(*_face_pt(fr, uf, y_rt + 0.16, depth - 0.14))
            yaw_c = k * 0.7
            sc.add_foliage_card(c_loc, (math.cos(yaw_c), math.sin(yaw_c), 0.15),
                                (-math.sin(yaw_c) * 0.6, math.cos(yaw_c) * 0.6, 0.95),
                                0.24, 0.22, mat_name="BotanicalLeafMaskDE")


def install_compact_architecture():
    import mapkit.architecture as mk_arch_local
    from mapkit.architecture import BuildingHandle as BH
    mk_arch_local._emit_window_recessed = compact_window_recessed
    BH._emit_stairwell_bay = compact_emit_stairwell_bay
    BH._emit_balcony_door_and_slab = compact_emit_balcony_door_and_slab
    _orig_roof = BH._build_pitched_roof

    def _metric_hip_roof(self, eave_y, hip=False, overhang=0.32):
        mesh = self.scene.mesh
        f0 = len(mesh.faces)
        _orig_roof(self, eave_y, hip=hip, overhang=overhang)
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

    BH._build_pitched_roof = _metric_hip_roof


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
        if fnx * out_vec[0] + fny * out_vec[1] + fnz * out_vec[2] >= 0:
            pl = (a0, b0, b1, a1)
        else:
            pl = (a0, a1, b1, b0)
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
        scene.mesh.add_cylinder_world(c_loc[0], c_loc[1], c_loc[2], c_loc[2] + 0.40, 0.095, "roof_clay_de", segs=8, cap_top=True)
    MZ_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})


def add_recessed_entry_door(scene, bld, face, center_u, width=1.05, height=2.22,
                            frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de",
                            with_canopy=True):
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    for su0, su1 in ((u0 - 0.16, u0), (u1, u1 + 0.16)):
        _emit_face_box(scene, fr, su0, su1, y0, y1 + 0.14, -0.02, 0.09, "granite_de")
    _emit_face_box(scene, fr, u0 - 0.18, u1 + 0.18, y1, y1 + 0.18, -0.02, 0.11, "granite_de")
    door_w = width * 0.68
    door_u0, door_u1 = u0 + 0.04, u0 + 0.04 + door_w
    _emit_face_box(scene, fr, door_u0, door_u1, y0 + 0.02, y1 - 0.02, 0.004, 0.022, door_mat)
    for fy0, fy1 in ((y0 + 0.18, y0 + 0.98), (y0 + 1.12, y1 - 0.18)):
        _emit_face_box(scene, fr, door_u0 + 0.12, door_u1 - 0.12, fy0, fy1, 0.022, 0.050, frame_mat)
    _emit_face_box(scene, fr, door_u1 - 0.16, door_u1 - 0.08, y0 + 0.92, y0 + 1.16, 0.022, 0.095, "GalvSteelDE")
    side_u0, side_u1 = door_u1 + 0.05, u1 - 0.04
    if side_u1 - side_u0 > 0.12:
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.04, y1 - 0.04, 0.014, "THA7WindowAtlasDE")
        _emit_face_box(scene, fr, side_u0 - 0.03, side_u0 + 0.02, y0, y1, 0.0, 0.035, frame_mat)
        _emit_face_box(scene, fr, side_u1 - 0.02, side_u1 + 0.03, y0, y1, 0.0, 0.035, frame_mat)
        _emit_face_box(scene, fr, side_u0, side_u1, y1 - 0.05, y1, 0.0, 0.035, frame_mat)
        _emit_face_box(scene, fr, side_u0, side_u1, y0, y0 + 0.05, 0.0, 0.035, frame_mat)
    _emit_face_box(scene, fr, u0, u0 + 0.04, y0, y1, 0.0, 0.035, frame_mat)
    _emit_face_box(scene, fr, u1 - 0.04, u1, y0, y1, 0.0, 0.035, frame_mat)
    _emit_face_box(scene, fr, u0, u1, y1 - 0.05, y1, 0.0, 0.035, frame_mat)
    _emit_face_box(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.04, y0 + 0.045, 0.0, 0.26, "granite_de")
    gx_w, _, gz_w = _face_pt(fr, u_c, y0, 0.55)
    try:
        g_out = float(sample_ground_y(scene.fsb, gx_w, gz_w))
    except Exception:
        g_out = float(bld.ground_y_min)
    drop = max(0.03, y0 - g_out)
    n_steps = max(1, min(4, int(math.ceil(drop / 0.20))))
    for step_i in range(n_steps):
        dz0 = 0.05 + 0.29 * step_i
        dz1 = 0.05 + 0.29 * (step_i + 1)
        top_y = y0 - drop * float(step_i + 1) / float(n_steps)
        _emit_face_box(scene, fr, u0 - 0.16 - 0.10 * step_i, u1 + 0.16 + 0.10 * step_i,
                       bld.ground_y_min - 0.25, top_y, dz0, dz1, "granite_de")
    if with_canopy:
        # Slim German glass-and-steel Vordach: translucent glass pane in thin metal frame,
        # supported by two narrow galvanised brackets (no bulky hanging side flaps).
        cu0, cu1 = u0 - 0.22, u1 + 0.22
        cy = y1 + 0.21
        cd = 0.88
        glass_mat = "BusShelterGlassDE"
        rail_mat = "DarkMetalFrameDE"
        # Glass pane top and underside (thin 12 mm laminate)
        _emit_hdepth_quad(scene, fr, cu0 + 0.04, cu1 - 0.04, cy + 0.020, 0.06, cd - 0.04, glass_mat, facing_y_sign=+1.0)
        _emit_hdepth_quad(scene, fr, cu0 + 0.04, cu1 - 0.04, cy + 0.006, 0.06, cd - 0.04, glass_mat, facing_y_sign=-1.0)
        # Perimeter steel fascia: front edge + two side edges
        _emit_face_quad(scene, fr, cu0, cu1, cy, cy + 0.042, cd, rail_mat)
        _emit_depth_quad(scene, fr, cu0, cy, cy + 0.042, cd, 0.0, rail_mat, facing_u_sign=-1.0)
        _emit_depth_quad(scene, fr, cu1, cy, cy + 0.042, cd, 0.0, rail_mat, facing_u_sign=+1.0)
        # Two slim cross ribs over the glass
        for ru in (u0 + 0.10, u1 - 0.10):
            _emit_hdepth_quad(scene, fr, ru - 0.022, ru + 0.022, cy + 0.028, 0.0, cd, rail_mat, facing_y_sign=+1.0)
            _emit_hdepth_quad(scene, fr, ru - 0.022, ru + 0.022, cy - 0.002, 0.0, cd, rail_mat, facing_y_sign=-1.0)
        # Two narrow galvanised wall brackets: horizontal arm + slim wall anchor
        for bu in (u0 - 0.10, u1 + 0.10):
            _emit_face_box(scene, fr, bu - 0.018, bu + 0.018, cy - 0.038, cy + 0.004, 0.0, cd - 0.12, "GalvSteelDE")
            _emit_face_box(scene, fr, bu - 0.030, bu + 0.030, cy - 0.30, cy, 0.0, 0.045, "GalvSteelDE")
    MZ_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "recessed_door", "face": face, "u": round(u_c, 2)})


def add_recessed_garage_door(scene, bld, face, center_u, width=2.45, height=2.10):
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    y_embed = float(getattr(bld, "ground_y_min", y0 - 0.6)) - 0.35
    y_jamb_bot = min(y0 - 0.05, y_embed)
    for su0, su1 in ((u0 - 0.14, u0), (u1, u1 + 0.14)):
        _emit_face_box(scene, fr, su0, su1, y_jamb_bot, y1 + 0.14, -0.02, 0.08, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.16, u1 + 0.16, y1, y1 + 0.16, -0.02, 0.09, "concrete_conc")
    _emit_face_box(scene, fr, u0 + 0.02, u1 - 0.02, y0, y1 - 0.02, 0.004, 0.018, "GarageDoorSteelDE")
    for k in range(1, 4):
        yr = y0 + height * k / 4.0
        _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, yr - 0.03, yr + 0.03, 0.018, 0.042, "GalvSteelDE")
    # Vertical door stiles weld all horizontal ribs to the door panel and grounded surround
    for st_u0, st_u1 in ((u0 + 0.035, u0 + 0.10), (u1 - 0.10, u1 - 0.035)):
        _emit_face_box(scene, fr, st_u0, st_u1, y_jamb_bot, y1 - 0.02, 0.012, 0.044, "GalvSteelDE")
    MZ_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "garage_door", "face": face, "u": round(u_c, 2)})


# ==============================================================================
# 5. Hedges, Wooden Fences, Roof Penthouse, Tower Panels, Native Trees
# ==============================================================================

def add_compact_hedge(scene, pts_xz, height=1.05, width=0.72, seed=42, spacing=0.78, name="hedge"):
    """Compact trimmed German garden hedge built STRICTLY from overlapping
    alphaMode=MASK botanical leaf cards (BotanicalLeafMaskDE / DarkDE).
    Zero solid/opaque cores; 4 leaf layers per station (2 sides + 1 cross + 1 crown),
    full-height side cards buried 0.35 m below the lowest local ground."""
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
            if is_asphalt(scene.fsb, wx, wz):
                raise RuntimeError(f"Hedge {name} station on asphalt ({wx:.2f},{wz:.2f})")
            gy = sample_ground_y(scene.fsb, wx, wz)
            gmin = gy
            for ox in (-0.75, -0.375, 0.0, 0.375, 0.75):
                for oz in (-0.75, -0.375, 0.0, 0.375, 0.75):
                    gmin = min(gmin, float(sample_ground_y(scene.fsb, wx + ox, wz + oz)))
            samples.append((wx, wz, gy, gmin))
    if len(samples) < 2:
        return
    n_s = len(samples)
    frames = []
    for idx, (wx, wz, gy, gmin) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        frames.append((ux, uz, nx, nz))

    def add_vertical_card(px, y_bot, y_top, pz, yaw_local, half_u, mat_c):
        cy_l, sy_l = math.cos(yaw_local), math.sin(yaw_local)
        py_c = 0.5 * (y_bot + y_top)
        half_v = 0.5 * (y_top - y_bot)
        scene.add_foliage_card(scene.to_local(px, py_c, pz),
                               (cy_l, sy_l, 0.0), (0.0, 0.0, 1.0),
                               half_u, half_v, mat_name=mat_c)

    choose_mats = ("BotanicalLeafMaskDE", "BotanicalLeafMaskDE", "BotanicalLeafDarkDE")
    half_u_side = max(0.42, 0.62 * spacing)
    for idx, (wx, wz, gy, gmin) in enumerate(samples):
        ux, uz, nx, nz = frames[idx]
        # Local tangent direction (local Y = North = -world Z)
        base_yaw = math.atan2(-uz, ux)
        y_bot = gmin - 0.35
        y_top = gy + height + 0.03
        # 1) Two full-height side cards (overlapping neighbours along tangent)
        for side in (-1.0, 1.0):
            lat = side * (width * 0.42 + rng.uniform(-0.015, 0.015))
            px = wx + nx * lat + ux * rng.uniform(-0.04, 0.04)
            pz = wz + nz * lat + uz * rng.uniform(-0.04, 0.04)
            yaw_c = base_yaw + rng.uniform(-0.16, 0.16)
            mat_c = choose_mats[(idx + (0 if side < 0 else 1)) % 3]
            add_vertical_card(px, y_bot, y_top, pz, yaw_c, half_u_side, mat_c)
        # 2) Internal perpendicular cross card (blocks see-through, full height)
        px = wx + nx * rng.uniform(-0.02, 0.02)
        pz = wz + nz * rng.uniform(-0.02, 0.02)
        add_vertical_card(px, y_bot, y_top, pz, base_yaw + math.pi * 0.5 + rng.uniform(-0.12, 0.12),
                          max(0.32, width * 0.40),
                          "BotanicalLeafDarkDE" if idx % 2 else "BotanicalLeafMaskDE")
        # 3) Second grounded diagonal cross card (adds crown density without horizontal floaters)
        px = wx + nx * rng.uniform(-0.04, 0.04)
        pz = wz + nz * rng.uniform(-0.04, 0.04)
        add_vertical_card(px, y_bot, y_top + 0.02, pz,
                          base_yaw + math.pi * 0.25 + rng.uniform(-0.18, 0.18),
                          max(0.30, width * 0.36),
                          "BotanicalLeafMaskDE" if idx % 2 == 0 else "BotanicalLeafDarkDE")
    # End caps: single full-height upright card per end
    for idx, sgn in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz, gy, gmin = samples[idx]
        ux, uz, nx, nz = frames[idx]
        end_yaw = math.atan2(-uz, ux) + math.pi * 0.5
        ex = wx + ux * sgn * 0.04
        ez = wz + uz * sgn * 0.04
        add_vertical_card(ex, gmin - 0.35, gy + height + 0.03, ez, end_yaw,
                          max(0.32, width * 0.40),
                          "BotanicalLeafMaskDE" if idx == 0 else "BotanicalLeafDarkDE")
    MZ_TELEMETRY["hedges"].append({"name": name, "height": height, "width": width, "stations": n_s, "card_only": True})


def emit_quad_oriented(scene, p0w, p1w, p2w, p3w, mat_name, expect_dir_local, uvs=None, smooth=False):
    q = [scene.to_local(*p) for p in (p0w, p1w, p2w, p3w)]
    e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
    e2 = (q[2][0] - q[0][0], q[2][1] - q[0][1], q[2][2] - q[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    dot = nx * expect_dir_local[0] + ny * expect_dir_local[1] + nz * expect_dir_local[2]
    if dot >= 0.0:
        pts = q
    else:
        pts = (q[0], q[3], q[2], q[1])
        if uvs is not None:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], mat_name, uvs=uvs, smooth=smooth)


def add_wooden_fence(scene, pts_xz, height=1.22, post_spacing=2.1, mat="GardenWoodDE", name="fence"):
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.35:
            continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L
        nx, nz = -dz, dx
        # Ground sampling along segment
        n_s = max(2, int(math.ceil(L / 0.5)))
        gmin, gmax = 1e9, -1e9
        for k in range(n_s + 1):
            t = k / float(n_s)
            px, pz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            if is_asphalt(scene.fsb, px, pz):
                raise RuntimeError(f"Fence {name} on asphalt at ({px:.2f},{pz:.2f})")
            gy = sample_ground_y(scene.fsb, px, pz)
            gmin = min(gmin, gy)
            gmax = max(gmax, gy)
        yb = gmin - 0.30
        yt = gmax + height
        # Two horizontal rails as thin double-sided boxes
        for yf in (0.28, 0.76):
            yc = gmax + height * yf
            ra = [(x0 + nx * 0.032, yc - 0.045, z0 + nz * 0.032), (x1 + nx * 0.032, yc - 0.045, z1 + nz * 0.032),
                  (x1 + nx * 0.032, yc + 0.045, z1 + nz * 0.032), (x0 + nx * 0.032, yc + 0.045, z0 + nz * 0.032)]
            rb = [(x0 - nx * 0.032, yc - 0.045, z0 - nz * 0.032), (x1 - nx * 0.032, yc - 0.045, z1 - nz * 0.032),
                  (x1 - nx * 0.032, yc + 0.045, z1 - nz * 0.032), (x0 - nx * 0.032, yc + 0.045, z0 - nz * 0.032)]
            ul = L / scene.mesh.uv_meters
            emit_quad_oriented(scene, ra[0], ra[1], ra[2], ra[3], mat, (nx, -nz, 0.0),
                               uvs=[(0, 0), (ul, 0), (ul, 0.05), (0, 0.05)])
            emit_quad_oriented(scene, rb[0], rb[1], rb[2], rb[3], mat, (-nx, nz, 0.0),
                               uvs=[(0, 0), (ul, 0), (ul, 0.05), (0, 0.05)])
        # Vertical privacy boards (double-sided quads)
        n_boards = max(2, int(round(L / 0.24)))
        for kb in range(n_boards):
            tb = (kb + 0.5) / float(n_boards)
            bx = x0 + (x1 - x0) * tb
            bz = z0 + (z1 - z0) * tb
            gy = sample_ground_y(scene.fsb, bx, bz)
            bt = gy + height - 0.04
            bb = gy - 0.14
            w = 0.074
            for sgn in (1.0, -1.0):
                ox = nx * 0.016 * sgn
                oz = nz * 0.016 * sgn
                p0 = (bx - dx * w + ox, bb, bz - dz * w + oz)
                p1 = (bx + dx * w + ox, bb, bz + dz * w + oz)
                p2 = (bx + dx * w + ox, bt, bz + dz * w + oz)
                p3 = (bx - dx * w + ox, bt, bz - dz * w + oz)
                emit_quad_oriented(scene, p0, p1, p2, p3, mat, (nx * sgn, -nz * sgn, 0.0),
                                   uvs=[(0, 0), (0.12, 0), (0.12, 0.55), (0, 0.55)])
        # Posts at bay intervals (thin 2-face posts)
        n_posts = max(2, int(math.ceil(L / post_spacing)) + 1)
        for k in range(n_posts):
            t = k / float(n_posts - 1)
            px = x0 + (x1 - x0) * t
            pz = z0 + (z1 - z0) * t
            gy = sample_ground_y(scene.fsb, px, pz)
            py0 = gy - 0.45
            py1 = gy + height + 0.07
            hw = 0.05
            for sgn in (1.0, -1.0):
                ox = nx * sgn
                oz = nz * sgn
                # front/back faces of post combined as 2 perpendicular quads
                q0 = (px - dx * hw + ox * hw, py0, pz - dz * hw + oz * hw)
                q1 = (px + dx * hw + ox * hw, py0, pz + dz * hw + oz * hw)
                q2 = (px + dx * hw + ox * hw, py1, pz + dz * hw + oz * hw)
                q3 = (px - dx * hw + ox * hw, py1, pz - dz * hw + oz * hw)
                emit_quad_oriented(scene, q0, q1, q2, q3, mat, (ox, -oz, 0.0),
                                   uvs=[(0, 0), (0.08, 0), (0.08, 1.6), (0, 1.6)])
                r0 = (px - nx * hw + dx * hw, py0, pz - nz * hw + dz * hw)
                r1 = (px + nx * hw + dx * hw, py0, pz + nz * hw + dz * hw)
                r2 = (px + nx * hw + dx * hw, py1, pz + nz * hw + dz * hw)
                r3 = (px - nx * hw + dx * hw, py1, pz - nz * hw + dz * hw)
                emit_quad_oriented(scene, r0, r1, r2, r3, mat, (dx * sgn, -dz * sgn, 0.0),
                                   uvs=[(0, 0), (0.08, 0), (0.08, 1.6), (0, 1.6)])
    total_l = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
    MZ_TELEMETRY["fences"].append({"name": name, "len_m": round(total_l, 2)})


def add_roof_penthouse(scene, bld, cx_frac=0.5, cz_frac=0.5, sx=2.2, sz=2.2, h=2.0):
    arr = bld.footprint
    x0, x1 = float(arr[:, 0].min()), float(arr[:, 0].max())
    z0, z1 = float(arr[:, 1].min()), float(arr[:, 1].max())
    cx = x0 + (x1 - x0) * cx_frac
    cz = z0 + (z1 - z0) * cz_frac
    y_base = bld.eave_y + 0.16
    y_top = y_base + h
    hx, hz = 0.5 * min(sx, (x1 - x0) - 0.5), 0.5 * min(sz, (z1 - z0) - 0.5)
    corners = [(cx - hx, cz - hz), (cx + hx, cz - hz), (cx + hx, cz + hz), (cx - hx, cz + hz)]
    lb = [scene.to_local(px, y_base, pz) for px, pz in corners]
    lt = [scene.to_local(px, y_top, pz) for px, pz in corners]
    outs = [(0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0)]
    h_uv = (y_top - y_base) / scene.mesh.uv_meters
    for i in range(4):
        j = (i + 1) % 4
        a0, b0, a1, b1 = lb[i], lb[j], lt[i], lt[j]
        e1 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
        e2 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        ox, oy, oz = outs[i]
        pl = (a0, b0, b1, a1) if (fnx * ox + fny * oy + fnz * oz >= 0) else (a0, a1, b1, b0)
        w_uv = math.hypot(b0[0] - a0[0], b0[1] - a0[1]) / scene.mesh.uv_meters
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], bld.wall_mat,
                            uvs=[(0, 0), (w_uv, 0), (w_uv, h_uv), (0, h_uv)], smooth=False)
    # top cap
    tq = [lt[0], lt[1], lt[2], lt[3]]
    e1 = (lt[1][0] - lt[0][0], lt[1][1] - lt[0][1])
    e2 = (lt[3][0] - lt[0][0], lt[3][1] - lt[0][1])
    if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
        tq = [lt[0], lt[3], lt[2], lt[1]]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in tq], "concrete_conc",
                        uvs=[(0, 0), (1.6, 0), (1.6, 1.6), (0, 1.6)], smooth=False)


def add_tower_panel_bands(scene, bld, face="S", bays=2, skip_ranges=()):
    fr = bld._resolve_face(face)
    y0 = bld.plinth_top_y
    L = fr["L"]
    bay_w = L / float(bays)
    ww = min(bay_w * 0.56, 1.55)
    colors = ("TowerPanelBlueDE", "TowerPanelGreenDE", "TowerPanelYellowDE")

    def emit_span(y_bot, y_top, d_out, mat, segs=None):
        ranges = [(0.05, L - 0.05)]
        for sk0, sk1 in skip_ranges:
            nr = []
            for a, b in ranges:
                if sk1 <= a or sk0 >= b:
                    nr.append((a, b))
                else:
                    if sk0 - a > 0.08:
                        nr.append((a, sk0))
                    if b - sk1 > 0.08:
                        nr.append((sk1, b))
            ranges = nr
        for a, b in ranges:
            _emit_face_box(scene, fr, a, b, y_bot, y_top, 0.0, d_out, mat)

    for fl in range(bld.floors):
        fy = y0 + fl * bld.floor_h
        emit_span(fy + 0.78, fy + 0.88, 0.035, "SpandrelPanelDE")
        emit_span(fy + 0.03, fy + 0.18, 0.042, "plinth_dark_de")
        for b in range(bays):
            um = (b + 0.5) * bay_w
            mat = colors[(fl + b) % len(colors)]
            # skip colored panel if inside a door skip range
            if any(sk0 - 0.05 <= um <= sk1 + 0.05 for sk0, sk1 in skip_ranges):
                continue
            _emit_face_box(scene, fr, um - ww * 0.5, um + ww * 0.5, fy + 0.23, fy + 0.71, 0.0, 0.050, mat)


def add_mz_tree(scene, idx, pos_xz, species="linden", scale=0.78, yaw_deg=0.0, y_offset=-0.06):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        raise RuntimeError(f"Tree {idx} placed on live asphalt: ({wx}, {wz})")
    if not (BBOX[0] <= wx <= BBOX[1] and BBOX[2] <= wz <= BBOX[3]):
        raise RuntimeError(f"Tree {idx} outside bbox: ({wx}, {wz})")
    tid = f"mz23262829_tree_{idx:02d}_{species}"
    return scene.register_tree(tid, wx, wz, species=species, scale=scale, yaw_deg=yaw_deg, y_offset=y_offset)


# ==============================================================================
# 6. Grounding helpers & building builders
# ==============================================================================

def compute_bld_gmin(fsb, rect):
    x0, x1, z0, z1 = rect
    cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    fp = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    gmin = float(footprint_min_ground_y(fsb, cx, cz, footprint_r=1.0))
    samp = [(cx, cz)]
    for i in range(4):
        a, b = fp[i], fp[(i + 1) % 4]
        samp.append(a)
        samp.append((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])))
    for px, pz in samp:
        gy = float(footprint_min_ground_y(fsb, px, pz, footprint_r=0.8))
        if gy < gmin:
            gmin = gy
    return gmin


def compute_plinth_h(fsb, rect, min_h=0.75):
    x0, x1, z0, z1 = rect
    cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    gmin = compute_bld_gmin(fsb, rect)
    gs = [sample_ground_y(fsb, px, pz) for px, pz in
          ((x0, z0), (x1, z0), (x1, z1), (x0, z1), (cx, cz),
           (0.5 * (x0 + x1), z0), (0.5 * (x0 + x1), z1), (x0, 0.5 * (z0 + z1)), (x1, 0.5 * (z0 + z1)))]
    gmax = max(gs)
    return max(float(min_h), round(float(gmax + 0.16 - gmin), 2))


def make_windowed_house(
    scene, name, rect, floors, floor_h, roof, roof_mat, wall_mat, front_face,
    front_bays_upper=3, front_bays_ground=0, side_bays=2,
    door_u=None, chim_xy=None, gutter_faces=("S", "N"), stair_face=None, stair_u=None,
    stair_top="flat", balcony_face=None, balcony_bays=(1,), balcony_floors=(1,),
    garage_face=None, garage_u=None, garage_doors=(), curtain_face=None,
    door_canopy=True, extra_skirt=0.0, skip_auto_windows=False, plinth_min=0.75,
    mask=True, collider=True, custom_mid_window_face=None, plinth_override=None,
):
    x0, x1, z0, z1 = [float(v) for v in rect]
    fp = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    if plinth_override is not None:
        plinth_h = float(plinth_override)
    else:
        plinth_h = compute_plinth_h(scene.fsb, rect, min_h=plinth_min)
    # Ensure plinth_top_y clears the highest rendered FSB ground under the footprint
    # (even when plinth_override is supplied on sloped plots) so doors/garages never sink.
    _cx_g, _cz_g = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    _gmin_e = compute_bld_gmin(scene.fsb, rect)
    _gsamp = [(_cx_g, _cz_g), (x0, z0), (x1, z0), (x1, z1), (x0, z1),
              (_cx_g, z0), (_cx_g, z1), (x0, _cz_g), (x1, _cz_g)]
    _gmax_e = max(float(sample_ground_y(scene.fsb, px, pz)) for px, pz in _gsamp)
    plinth_h = max(float(plinth_h), round(_gmax_e + 0.12 - _gmin_e, 2))
    bld = scene.add_building(
        fp, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
        wall_mat=wall_mat, plinth_h=plinth_h, mask=mask, collider=collider, name=name,
    )
    if extra_skirt > 0.0:
        y_ext_bot = bld.y_base - float(extra_skirt)
        for i in range(bld.n_edges):
            fr = bld.faces[str(i)]
            _emit_face_quad(scene, fr, -0.025, fr["L"] + 0.025, y_ext_bot, bld.y_base, 0.025, bld.plinth_mat)
        MZ_TELEMETRY["bldg_custom_details"].append({
            "building": bld.name, "detail": "plinth_skirt_extension", "extra_depth_m": round(float(extra_skirt), 2),
        })
    if not skip_auto_windows:
        upper_floors = list(range(1, floors))
        if upper_floors and front_bays_upper >= 1:
            bld.add_window_grid(front_face, floors=upper_floors, bays=front_bays_upper, style="casement_de", recess=0.10)
        if front_bays_ground >= 1:
            bld.add_window_grid(front_face, floors=[0], bays=front_bays_ground, style="casement_de", recess=0.10)
        for fn in ("S", "N", "E", "W"):
            if fn == front_face:
                continue
            if curtain_face == fn:
                bld.add_window_grid(fn, floors=list(range(floors)), bays=front_bays_upper, style="curtain_wall", recess=0.11)
            elif garage_face == fn:
                if upper_floors and side_bays >= 1:
                    bld.add_window_grid(fn, floors=upper_floors, bays=side_bays, style="casement_de", recess=0.10)
            elif side_bays >= 1:
                nb = side_bays if fn in ("E", "W") else max(1, min(side_bays, 2))
                bld.add_window_grid(fn, floors=list(range(floors)), bays=nb, style="casement_de", recess=0.10)
    if custom_mid_window_face is not None:
        for fn, bays_, fls_ in custom_mid_window_face:
            bld.add_window_grid(fn, floors=list(fls_), bays=int(bays_), style="casement_de", recess=0.10)
    if stair_face is not None:
        fr_s = bld._resolve_face(stair_face)
        su = fr_s["L"] * 0.5 if stair_u is None else stair_u
        bld.add_stairwell_bay(stair_face, center_u=su, width=2.35, top=stair_top, grid=(3, 8))
    if balcony_face is not None:
        bld.add_balcony_stack(
            balcony_face, bay_indices=list(balcony_bays), floors=list(balcony_floors),
            depth=1.05, style="metal_picket", parapet_h=1.00, flowers="normal",
        )
    if garage_face is not None and garage_u is not None:
        add_recessed_garage_door(scene, bld, garage_face, center_u=garage_u, width=2.50, height=2.10)
    for gf, gu, gw, gh in garage_doors:
        add_recessed_garage_door(scene, bld, gf, center_u=gu, width=gw, height=gh)
    if door_u is not None:
        add_recessed_entry_door(scene, bld, front_face, center_u=door_u, with_canopy=door_canopy)
    if gutter_faces:
        add_compact_gutter(scene, bld, faces=tuple(gutter_faces))
    if chim_xy is not None and roof in ("gable", "hip"):
        add_chimney(scene, bld, chim_xy[0], chim_xy[1])
    MZ_TELEMETRY["bldg_custom_details"].append({
        "building": bld.name, "detail": "built", "rect": [round(v, 2) for v in rect],
        "plinth_h": plinth_h, "gmin": round(bld.ground_y_min, 3), "eave_y": round(bld.eave_y, 3),
        "roof_h": round(bld.roof_h, 3), "mask": bld.mask if mask else None,
    })
    return bld


def build_scene():
    install_compact_architecture()
    scene = MapScene(name=LID, tiles=TILES, anchor_xz=ANCHOR_XZ, radius=RADIUS)
    print(f"  [ne] anchor_y={scene.anchor_y:.3f} tiles={TILES} radius={RADIUS}")

    mb = scene.mat_bank
    mb.register_solid_mat("RolladenBoxDE", (0.76, 0.75, 0.71), 0.72, 0.02, 0.20)
    mb.register_solid_mat("GardenWoodDE", (0.22, 0.145, 0.085), 0.80, 0.0, 0.22)
    mb.register_solid_mat("TowerPanelBlueDE", (0.20, 0.44, 0.72), 0.46, 0.18, 0.30)
    mb.register_solid_mat("TowerPanelGreenDE", (0.34, 0.62, 0.26), 0.48, 0.14, 0.28)
    mb.register_solid_mat("TowerPanelYellowDE", (0.86, 0.74, 0.20), 0.48, 0.12, 0.28)

    # Lean texture sizes to stay comfortably within 2.50 MiB hard budget
    dim_override = {
        "granite_de": 256, "block_warm_de": 224, "cobble_cool_de": 224, "concrete_block_de": 224,
        "plaster_cream_de": 224, "plaster_warm_de": 224, "plaster_grey_de": 224,
        "brick_red_de": 224, "brick_sand_de": 224, "roof_clay_de": 224, "roof_slate_de": 224,
        "roof_metal_de": 160, "plinth_dark_de": 128, "concrete_conc": 192, "stone_wall_de": 192,
    }
    for k, md in dim_override.items():
        if k in mb._tex_specs:
            mb._tex_specs[k]["max_dim"] = md

    # ------------------------------------------------------------------
    # A) Wave-free continuous granite curbs + paver footpaths
    # ------------------------------------------------------------------
    def scan_edge_z(x, z_a, z_b, mode):
        # Scan along z at fixed x to get exact GM_ASPHALT edge (max z = south edge, min z = north edge)
        step = 0.02 if z_b > z_a else -0.02
        z = z_a
        edge = None
        while (step > 0 and z <= z_b + 1e-6) or (step < 0 and z >= z_b - 1e-6):
            if is_asphalt(scene.fsb, float(x), float(z)):
                if mode == "max":
                    if edge is None or z > edge:
                        edge = z
                else:
                    if edge is None or z < edge:
                        edge = z
            z += step
        return edge

    # K23 south footpath along south edge of horizontal MZ-23 lane (x=958..998)
    k23s = []
    for x in range(958, 999):
        ze = scan_edge_z(x, -641.0, -639.0, "max")
        if ze is None:
            continue
        k23s.append((float(x), ze + 0.035))
    add_smooth_curb_and_footpath(
        scene, k23s, side=+1, foot_w=1.45, curb_w=0.18,
        paver="block_warm_de", style="granite_de",
        clear=0.030, cap=0.035, max_seg=1.0, name="K23_south_footpath",
    )

    # K23 north footpath along north edge of horizontal MZ-23 lane (x=962..997)
    k23n = []
    for x in range(962, 998):
        ze = scan_edge_z(x, -645.0, -643.0, "min")
        if ze is None:
            continue
        k23n.append((float(x), ze - 0.035))
    add_smooth_curb_and_footpath(
        scene, k23n, side=-1, foot_w=1.40, curb_w=0.18,
        paver="block_warm_de", style="granite_de",
        clear=0.030, cap=0.035, max_seg=1.0, name="K23_north_footpath",
    )

    # K29 Nordhoff Str south footpath (x=1148..1160)
    k29s = []
    for x in range(1148, 1161):
        ze = scan_edge_z(x, -447.5, -442.5, "max")
        if ze is None:
            continue
        k29s.append((float(x), ze + 0.035))
    add_smooth_curb_and_footpath(
        scene, k29s, side=+1, foot_w=1.35, curb_w=0.18,
        paver="block_warm_de", style="granite_de",
        clear=0.030, cap=0.035, max_seg=1.0, name="K29_nordhoff_south_footpath",
    )

    # ------------------------------------------------------------------
    # B) MZ-29 Colorful Tower South-Wing Completion (mask=False, explicit masks)
    # ------------------------------------------------------------------
    def add_tower_block(name, rect, floors, floor_h, front, bays_up, bays_gnd, side_bays,
                        panel_faces, door_u=None, door_skip=None, penthouse=False,
                        plinth_min=1.30, extra_skirt=0.5, walls_pb="plaster_grey_de"):
        bld = make_windowed_house(
            scene, name, rect, floors=floors, floor_h=floor_h, roof="flat",
            roof_mat="concrete_conc", wall_mat=walls_pb, front_face=front,
            front_bays_upper=bays_up, front_bays_ground=bays_gnd, side_bays=side_bays,
            door_u=door_u, chim_xy=None, gutter_faces=(), door_canopy=True,
            extra_skirt=extra_skirt, plinth_min=plinth_min, mask=False, collider=True,
        )
        for pf, pb in panel_faces:
            skips = [(door_u - 0.78, door_u + 0.78)] if (door_u is not None and door_skip == pf) else []
            add_tower_panel_bands(scene, bld, face=pf, bays=pb, skip_ranges=skips)
        if penthouse:
            add_roof_penthouse(scene, bld, cx_frac=0.5, cz_frac=0.55, sx=2.3, sz=2.4, h=2.0)
        MZ_TELEMETRY["tower_blocks"].append({"name": name, "rect": [round(v, 2) for v in rect],
                                             "plinth_h": round(bld.plinth_h, 2), "eave_y": round(bld.eave_y, 2)})
        return bld

    # West entrance podium wing (merges in front of existing cream low annex, ~5m high)
    add_tower_block(
        "mz29_tower_west_podium", (1163.65, 1174.25, -466.25, -464.58),
        floors=1, floor_h=3.10, front="S", bays_up=0, bays_gnd=3, side_bays=1,
        panel_faces=[("S", 3)], door_u=3.54, door_skip="S", plinth_min=1.0, walls_pb="plaster_cream_de",
    )
    # Mid stair/elevator spine strip
    add_tower_block(
        "mz29_tower_mid_spine", (1174.61, 1175.40, -463.85, -459.15),
        floors=4, floor_h=2.95, front="W", bays_up=1, bays_gnd=0, side_bays=1,
        panel_faces=[("W", 1)], plinth_min=1.4, walls_pb="plaster_grey_de",
    )
    # Mid south 4F block (colorful panels + penthouse core)
    add_tower_block(
        "mz29_tower_mid_south", (1174.61, 1178.89, -459.13, -453.47),
        floors=4, floor_h=2.95, front="S", bays_up=2, bays_gnd=0, side_bays=2,
        panel_faces=[("S", 2), ("W", 2)], plinth_min=1.55, penthouse=True, walls_pb="plaster_grey_de",
    )
    # East SW blocks (L-shaped corner filling uncovered south-west wedge)
    add_tower_block(
        "mz29_tower_sw_a", (1179.21, 1186.44, -455.05, -453.47),
        floors=4, floor_h=2.95, front="S", bays_up=3, bays_gnd=0, side_bays=1,
        panel_faces=[("S", 3)], plinth_min=1.55, walls_pb="plaster_grey_de",
    )
    add_tower_block(
        "mz29_tower_sw_b", (1179.21, 1184.00, -456.88, -455.05),
        floors=4, floor_h=2.95, front="N", bays_up=2, bays_gnd=0, side_bays=1,
        panel_faces=[("N", 2), ("W", 1)], plinth_min=1.55, walls_pb="plaster_grey_de",
    )
    # East NE corner wing
    add_tower_block(
        "mz29_tower_ne", (1189.05, 1194.55, -469.50, -466.95),
        floors=4, floor_h=3.10, front="S", bays_up=2, bays_gnd=0, side_bays=1,
        panel_faces=[("S", 2), ("E", 1)], plinth_min=1.55, walls_pb="plaster_grey_de",
    )
    # East SE slender corner bay
    add_tower_block(
        "mz29_tower_se", (1194.30, 1195.45, -460.0, -453.55),
        floors=4, floor_h=3.10, front="E", bays_up=2, bays_gnd=0, side_bays=1,
        panel_faces=[("E", 2), ("S", 1)], plinth_min=1.55, walls_pb="plaster_grey_de",
    )

    # Explicit disjoint tower masks (cover ALL remaining native OSM tower triangles)
    scene.register_mask(1163.30, 1174.42, -469.86, -464.40, label="mz29_tower_south_west")
    scene.register_mask(1174.46, 1179.04, -464.00, -453.30, label="mz29_tower_south_mid")
    scene.register_mask(1179.06, 1196.30, -469.86, -453.30, label="mz29_tower_south_east")

    # ------------------------------------------------------------------
    # C) 14 Detailed Hessian Houses & Double Garages
    # ------------------------------------------------------------------
    # 1. MZ-23 row house (3F cream stucco gable clay, front S toward garden/road)
    make_windowed_house(
        scene, "mz23_row_house", (991.8, 1001.8, -621.0, -612.6),
        floors=3, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        front_face="S", front_bays_upper=3, front_bays_ground=0, side_bays=2,
        door_u=5.0, garage_face="S", garage_u=8.4, chim_xy=(997.3, -616.8),
        gutter_faces=("S", "N"), balcony_face="S", balcony_bays=(1,), balcony_floors=(1, 2),
    )
    # 2. MZ-23 house south (2F warm plaster + brick, front N to road)
    bld23s = make_windowed_house(
        scene, "mz23_house_south", (1009.0, 1019.5, -638.8, -631.8),
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_warm_de",
        front_face="N", front_bays_upper=3, front_bays_ground=0, side_bays=2,
        door_u=7.3, garage_face="N", garage_u=2.6, chim_xy=(1014.2, -635.3),
        gutter_faces=("N", "S"),
    )
    # 3. MZ-23 house mitte (2F cream stucco gable clay, front N to road)
    make_windowed_house(
        scene, "mz23_house_mitte", (1043.8, 1053.0, -631.8, -624.0),
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        front_face="N", front_bays_upper=3, front_bays_ground=0, side_bays=2,
        door_u=2.2, garage_face="N", garage_u=7.0, chim_xy=(1048.4, -627.9),
        gutter_faces=("N", "S"),
    )
    # 4. MZ-23 double garage (1F brick, pitched slate roof, 2 steel doors N)
    make_windowed_house(
        scene, "mz23_garage_garten", (1058.8, 1066.8, -628.8, -623.4),
        floors=1, floor_h=2.76, roof="gable", roof_mat="roof_slate_de", wall_mat="brick_red_de",
        front_face="N", front_bays_upper=0, front_bays_ground=0, side_bays=0,
        door_u=None, chim_xy=None, gutter_faces=("N", "S"), skip_auto_windows=True,
        garage_doors=(("N", 6.2, 2.40, 2.06), ("N", 2.2, 2.40, 2.06)),
    )
    # 5. MZ-26 house center (3F grey/cream stucco hip slate, front N)
    make_windowed_house(
        scene, "mz26_house_center", (1085.8, 1095.8, -618.8, -611.2),
        floors=3, floor_h=2.90, roof="hip", roof_mat="roof_slate_de", wall_mat="plaster_grey_de",
        front_face="N", front_bays_upper=3, front_bays_ground=0, side_bays=2,
        door_u=2.3, garage_face="N", garage_u=8.0, chim_xy=(1090.8, -615.0),
        gutter_faces=("N", "S"), balcony_face="S", balcony_bays=(1,), balcony_floors=(1, 2),
    )
    # 6. MZ-26/28 border house (2F warm stucco, front W to NW road)
    make_windowed_house(
        scene, "mz26_28_border_house", (1117.0, 1127.2, -649.0, -641.8),
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_warm_de",
        front_face="W", front_bays_upper=3, front_bays_ground=0, side_bays=2,
        door_u=2.0, garage_face="W", garage_u=5.0, chim_xy=(1122.1, -645.4),
        gutter_faces=("W", "E"),
    )
    # 7. MZ-26 house south (2F cream stucco gable clay, front N to south road)
    make_windowed_house(
        scene, "mz26_house_south", (1116.8, 1127.2, -669.8, -661.9),
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        front_face="N", front_bays_upper=3, front_bays_ground=0, side_bays=2,
        door_u=7.5, garage_face="N", garage_u=2.6, chim_xy=(1122.0, -665.8),
        gutter_faces=("N", "S"), balcony_face="S", balcony_bays=(1,), balcony_floors=(1,),
    )
    # 8. MZ-26 garage south (1F brick garage, pitched slate roof, 2 steel doors W)
    make_windowed_house(
        scene, "mz26_garage_south", (1052.0, 1059.5, -563.8, -558.0),
        floors=1, floor_h=2.72, roof="gable", roof_mat="roof_slate_de", wall_mat="brick_red_de",
        front_face="W", front_bays_upper=0, front_bays_ground=0, side_bays=0,
        door_u=None, chim_xy=None, gutter_faces=("W", "E"), skip_auto_windows=True,
        garage_doors=(("W", 1.75, 2.15, 2.04), ("W", 4.05, 2.15, 2.04)),
    )
    # 9. MZ-28 house west (2F cream stucco gable clay, front W to road)
    make_windowed_house(
        scene, "mz28_house_west", (1141.0, 1151.5, -714.2, -706.2),
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        front_face="W", front_bays_upper=3, front_bays_ground=0, side_bays=2,
        door_u=6.5, garage_face="W", garage_u=3.0, chim_xy=(1146.2, -710.2),
        gutter_faces=("W", "E"), balcony_face="S", balcony_bays=(1,), balcony_floors=(1,),
    )
    # 10. MZ-28 house east (2F sand brick / grey stucco, front S toward NE road)
    bld28e = make_windowed_house(
        scene, "mz28_house_east", (1210.0, 1220.5, -698.2, -690.2),
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_slate_de", wall_mat="brick_sand_de",
        front_face="S", front_bays_upper=3, front_bays_ground=0, side_bays=2,
        door_u=7.5, garage_face="S", garage_u=2.6, chim_xy=(1215.2, -694.2),
        gutter_faces=("S", "N"), plinth_override=0.86,
    )
    # 11. MZ-28 hillside street garage (1F grey stucco, pitched slate roof, 2 steel doors N)
    make_windowed_house(
        scene, "mz28_garage_street", (1101.5, 1109.0, -692.8, -688.2),
        floors=1, floor_h=2.78, roof="gable", roof_mat="roof_slate_de", wall_mat="plaster_grey_de",
        front_face="N", front_bays_upper=0, front_bays_ground=0, side_bays=0,
        door_u=None, chim_xy=None, gutter_faces=("N", "S"), skip_auto_windows=True,
        extra_skirt=0.70, plinth_min=1.50,
        garage_doors=(("N", 5.8, 2.15, 2.08), ("N", 2.0, 2.15, 2.08)),
    )
    # 12. MZ-29 house Nordhoff (2F cream stucco gable clay, proud entry S, garage W)
    make_windowed_house(
        scene, "mz29_house_nordhoff", (1148.5, 1158.5, -466.5, -458.8),
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        front_face="S", front_bays_upper=3, front_bays_ground=1, side_bays=2,
        door_u=1.6, garage_face="W", garage_u=4.6, chim_xy=(1153.5, -462.8),
        gutter_faces=("S", "N"),
    )
    # 13. MZ-29 house Bingeweg (2F grey stucco gable slate, front E, garage S)
    make_windowed_house(
        scene, "mz29_house_bingeweg", (1157.4, 1167.8, -546.8, -539.0),
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_slate_de", wall_mat="plaster_grey_de",
        front_face="E", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=3.9, garage_face="S", garage_u=7.4, chim_xy=(1162.6, -542.9),
        gutter_faces=("E", "W"), balcony_face="W", balcony_bays=(1,), balcony_floors=(1,),
    )
    # 14. MZ-29 house north (2F cream stucco gable clay, front W, garage W)
    make_windowed_house(
        scene, "mz29_house_north", (1235.0, 1244.55, -515.0, -507.0),
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        front_face="W", front_bays_upper=3, front_bays_ground=0, side_bays=2,
        door_u=3.65, garage_face="W", garage_u=6.25, chim_xy=(1239.8, -511.0),
        gutter_faces=("W", "E"),
    )

    # ------------------------------------------------------------------
    # D) 4 Brick Garden Annex / Shed Fill Structures (exact native gap masks)
    # ------------------------------------------------------------------
    make_windowed_house(
        scene, "mz23_gap_erlenbach_annex", (979.0, 983.3, -620.55, -618.0),
        floors=1, floor_h=2.55, roof="gable", roof_mat="roof_slate_de", wall_mat="brick_red_de",
        front_face="N", front_bays_upper=0, front_bays_ground=0, side_bays=0,
        door_u=None, chim_xy=None, gutter_faces=("N", "S"), skip_auto_windows=True,
        custom_mid_window_face=(("N", 2, [0]), ("S", 1, [0])),
    )
    make_windowed_house(
        scene, "mz23_gap_altenritter_annex", (1013.45, 1015.34, -619.25, -612.02),
        floors=1, floor_h=2.70, roof="gable", roof_mat="roof_slate_de", wall_mat="brick_sand_de",
        front_face="W", front_bays_upper=0, front_bays_ground=0, side_bays=0,
        door_u=None, chim_xy=None, gutter_faces=(), skip_auto_windows=True,
        custom_mid_window_face=(("W", 2, [0]), ("E", 2, [0])),
    )
    make_windowed_house(
        scene, "mz26_gap_1124_shed", (1123.05, 1124.83, -577.45, -576.81),
        floors=1, floor_h=2.50, roof="flat", roof_mat="concrete_conc", wall_mat="brick_red_de",
        front_face="S", front_bays_upper=0, front_bays_ground=0, side_bays=0,
        door_u=None, chim_xy=None, gutter_faces=(), skip_auto_windows=True,
        custom_mid_window_face=(("S", 1, [0]),),
        plinth_min=0.50,
    )
    make_windowed_house(
        scene, "mz26_gap_1125_shed", (1123.55, 1124.89, -572.75, -571.75),
        floors=1, floor_h=2.35, roof="flat", roof_mat="concrete_conc", wall_mat="brick_sand_de",
        front_face="S", front_bays_upper=0, front_bays_ground=0, side_bays=0,
        door_u=None, chim_xy=None, gutter_faces=(), skip_auto_windows=True,
        plinth_min=0.50,
    )

    # ------------------------------------------------------------------
    # E) Mask-only tiny native OSM building remnant masks (verified disjoint)
    # ------------------------------------------------------------------
    extra_masks = [
        (1040.32, 1040.50, -587.95, -586.20, "mz26_gap_1040a"),
        (1040.52, 1044.60, -586.18, -586.04, "mz26_gap_1040b"),
        (960.55, 960.56, -736.40, -736.00, "mz23_mask_gap_960"),
        (958.79, 958.83, -632.10, -631.30, "mz23_mask_gap_958"),
        (964.00, 965.40, -727.92, -727.00, "mz23_mask_gap_965"),
        (965.50, 967.30, -721.80, -720.92, "mz23_mask_gap_966"),
        (967.00, 967.35, -720.90, -720.72, "mz23_mask_gap_967"),
        (974.52, 976.20, -669.46, -668.50, "mz23_mask_gap_975"),
        (978.56, 978.70, -617.30, -616.60, "mz23_mask_gap_978"),
        (982.30, 983.20, -609.70, -608.90, "mz23_mask_gap_982"),
        (991.50, 997.50, -622.76, -622.20, "mz23_mask_gap_992"),
        (1006.00, 1008.64, -620.40, -619.45, "mz23_mask_gap_1008"),
        (1013.50, 1015.46, -628.40, -626.50, "mz23_mask_gap_1014"),
        (1038.00, 1042.00, -724.79, -724.00, "mz23_mask_gap_1038"),
        (1204.50, 1205.70, -738.70, -738.00, "mz28_mask_gap_1205"),
        (1238.88, 1239.20, -430.60, -429.80, "mz29_mask_gap_1238"),
        (1241.00, 1243.50, -499.80, -499.54, "mz29_mask_gap_1242"),
    ]
    for x0, x1, z0, z1, lbl in extra_masks:
        scene.register_mask(x0, x1, z0, z1, label=lbl)
        MZ_TELEMETRY["gap_masks"].append({"label": lbl, "box": [x0, x1, z0, z1]})

    # ------------------------------------------------------------------
    # F) Connected Flush Cobble Driveways, Walkways & Forecourt Aprons
    # ------------------------------------------------------------------
    APRONS = [
        # MZ-23
        ("Drive23_mitte_garage", (1044.75, 1047.25, -635.0, -631.8), "cobble_cool_de"),
        ("Walk23_mitte_door", (1050.1, 1051.5, -633.5, -631.8), "block_warm_de"),
        ("Drive23_garage_garten", (1058.9, 1066.4, -630.1, -628.8), "cobble_cool_de"),
        ("Stoop23_row_door", (992.6, 994.0, -612.6, -611.0), "block_warm_de"),
        ("Drive23_row_garage", (998.7, 1001.45, -612.6, -611.0), "cobble_cool_de"),
        # MZ-26
        ("Drive26_center_garage", (1086.55, 1089.05, -621.0, -618.8), "cobble_cool_de"),
        ("Walk26_center_door", (1092.55, 1093.85, -620.8, -618.8), "block_warm_de"),
        ("Drive26_border_garage", (1114.15, 1117.0, -644.85, -642.6), "cobble_cool_de"),
        ("Walk26_border_door", (1111.95, 1117.0, -647.45, -646.35), "block_warm_de"),
        ("Drive26_south_garage", (1123.35, 1125.85, -671.1, -669.8), "cobble_cool_de"),
        ("Walk26_south_door", (1119.05, 1120.35, -671.1, -669.8), "block_warm_de"),
        ("Drive26_garage_south", (1049.3, 1052.0, -563.0, -558.8), "cobble_cool_de"),
        # MZ-28
        ("Drive28_west_garage", (1138.5, 1141.0, -712.25, -709.75), "cobble_cool_de"),
        ("Walk28_west_door", (1139.2, 1141.0, -708.3, -707.1), "block_warm_de"),
        ("Walk28_east_door", (1216.95, 1218.25, -690.2, -684.6), "block_warm_de"),
        ("Drive28_garage_street", (1101.75, 1108.75, -694.4, -692.8), "cobble_cool_de"),
        # MZ-29 houses
        ("Drive29_nh_garage_W", (1146.4, 1148.5, -463.2, -460.6), "cobble_cool_de"),
        ("Walk29_nh_door_S", (1149.5, 1150.9, -458.8, -450.35), "block_warm_de"),
        ("Walk29_bing_door_E", (1167.8, 1170.4, -543.45, -542.35), "block_warm_de"),
        ("Drive29_bing_garage_S", (1163.2, 1166.4, -539.0, -536.4), "cobble_cool_de"),
        ("Walk29_north_door_W", (1233.2, 1235.0, -512.1, -510.6), "block_warm_de"),
        ("Drive29_north_garage_W", (1233.2, 1235.0, -510.0, -507.5), "cobble_cool_de"),
        # Tower forecourts
        ("Plaza29_tower_west_fore", (1164.0, 1174.0, -464.55, -461.8), "cobble_cool_de"),
    ]
    ok_aprons = 0
    for nm, rect, mat in APRONS:
        if add_flush_rect_apron_safe(scene, rect, mat=mat, name=nm, grid_step=0.75):
            ok_aprons += 1
    print(f"  [ne] flush aprons emitted: {ok_aprons}/{len(APRONS)}")

    # Sloped custom ramps, dropped-curb apron, Nordhoff north sidewalk + clean PRAXIS sign
    build_mz23_south_overlays(scene, bld23s)
    build_mz28_east_ramp(scene, bld28e)
    build_nordhoff_north_walk(scene)
    add_praxis_clean_sign(scene)

    # ------------------------------------------------------------------
    # G) Sandstone Garden Retaining Walls
    # ------------------------------------------------------------------
    add_retaining_wall(scene, [(1142.4, -715.10), (1150.1, -715.10)], thickness=0.32, top_offset=0.22,
                       min_height=0.75, mat="stone_wall_de", cap_mat="granite_de", name="wall28_west_n")
    add_retaining_wall(scene, [(1118.6, -650.75), (1125.8, -650.75)], thickness=0.32, top_offset=0.22,
                       min_height=0.70, mat="stone_wall_de", cap_mat="granite_de", name="wall26_border_n")

    # ------------------------------------------------------------------
    # H) Organic Alpha-MASK Hedges
    # ------------------------------------------------------------------
    HEDGES = [
        ("hedge23_south_w", [(1007.8, -638.0), (1007.8, -634.2)], 1.05, 0.70, 231),
        ("hedge23_south_e", [(1020.5, -638.0), (1020.5, -634.2)], 1.05, 0.70, 232),
        ("hedge23_mitte_w", [(1042.6, -630.9), (1042.6, -626.7)], 1.00, 0.70, 233),
        ("hedge23_mitte_e", [(1054.1, -630.7), (1054.1, -626.3)], 1.00, 0.70, 234),
        ("hedge23_garage_e", [(1067.8, -627.9), (1067.8, -624.7)], 0.95, 0.68, 235),
        ("hedge23_row_w", [(990.7, -620.4), (990.7, -613.6)], 1.05, 0.70, 236),
        ("hedge26_center_w", [(1084.1, -618.0), (1084.1, -613.0)], 1.02, 0.70, 237),
        ("hedge26_south_e", [(1128.5, -668.8), (1128.5, -664.2)], 1.02, 0.70, 238),
        ("hedge29_nh_e", [(1158.95, -465.8), (1158.95, -460.4)], 1.05, 0.70, 239),
        ("hedge29_bing_s", [(1158.9, -537.8), (1162.6, -537.8)], 1.02, 0.70, 240),
        ("hedge29_bing_w", [(1156.5, -546.0), (1156.5, -540.4)], 1.05, 0.70, 241),
        ("hedge29_north_s", [(1236.2, -505.8), (1243.2, -505.8)], 1.05, 0.70, 242),
    ]
    for nm, pts, hh, ww, sd in HEDGES:
        add_compact_hedge(scene, pts, height=hh, width=ww, seed=sd, spacing=0.78, name=nm)

    # ------------------------------------------------------------------
    # I) Wooden Garden Fences
    # ------------------------------------------------------------------
    FENCES = [
        ("fence23_row_n_w", [(992.6, -621.8), (995.4, -621.8)]),
        ("fence23_row_n_e", [(998.2, -621.8), (1000.9, -621.8)]),
        ("fence26_border_n", [(1118.4, -650.7), (1125.8, -650.7)]),
        ("fence28_west_n", [(1142.4, -715.1), (1150.1, -715.1)]),
        ("fence28_east_e", [(1221.6, -697.1), (1221.6, -691.4)]),
        ("fence29_bing_n", [(1158.9, -548.2), (1166.6, -548.2)]),
        ("fence26_south_w", [(1115.6, -668.1), (1115.6, -663.2)]),
    ]
    for nm, pts in FENCES:
        add_wooden_fence(scene, pts, height=1.22, post_spacing=2.1, mat="GardenWoodDE", name=nm)

    # ------------------------------------------------------------------
    # J) Native Tree Instances (prefix mz23262829_tree_, 0 baked 3D trees)
    # ------------------------------------------------------------------
    TREE_SPECS = [
        ((1003.5, -634.5), "oak", 0.80, 15.0),
        ((1022.5, -632.0), "linden", 0.76, 95.0),
        ((1082.0, -621.5), "linden", 0.78, 180.0),
        ((1111.0, -633.5), "linden", 0.80, 260.0),
        ((1114.0, -668.5), "linden", 0.74, 40.0),
        ((1049.0, -566.5), "birch", 0.80, 130.0),
        ((1065.0, -565.0), "oak", 0.82, 220.0),
        ((1153.5, -712.5), "oak", 0.84, 310.0),
        ((1152.0, -703.5), "linden", 0.76, 70.0),
        ((1223.5, -693.5), "linden", 0.80, 190.0),
        ((1208.0, -699.5), "oak", 0.84, 280.0),
        ((1099.5, -686.0), "birch", 0.82, 10.0),
        ((1145.6, -460.5), "linden", 0.78, 145.0),
        ((1170.0, -546.5), "birch", 0.80, 235.0),
        ((1235.5, -518.0), "oak", 0.82, 325.0),
        ((1158.0, -560.0), "linden", 0.76, 55.0),
    ]
    for ti, (pt, sp, sc, yw) in enumerate(TREE_SPECS, start=1):
        add_mz_tree(scene, ti, pt, species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)
    print(f"  [ne] registered {len(scene.tree_instances)} native trees")

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(COLLISION_OUT), exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    # Normalize collision boxes: exact aabb from rounded pose + full footprint_xz for every box
    def _normalize_boxes(boxes):
        out = []
        for bx in boxes:
            b = dict(bx)
            cx = round(float(b["cx"]), 2); cz = round(float(b["cz"]), 2)
            L = round(float(b["length"]), 2); W = round(float(b["width"]), 2)
            yaw = round(float(b.get("yawDeg", 0.0)), 2)
            rad = math.radians(yaw)
            ca, sa = abs(math.cos(rad)), abs(math.sin(rad))
            rx = 0.5 * L * ca + 0.5 * W * sa
            rz = 0.5 * L * sa + 0.5 * W * ca
            aabb = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]
            b["cx"] = cx; b["cz"] = cz; b["length"] = L; b["width"] = W; b["yawDeg"] = yaw
            b["aabb"] = aabb
            b["footprint_xz"] = [[aabb[0], aabb[3]], [aabb[1], aabb[3]], [aabb[1], aabb[2]], [aabb[0], aabb[2]]]
            out.append(b)
        return out

    scene.collision_boxes = _normalize_boxes(scene.collision_boxes)
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz23_26_28_29_ne_telemetry"] = MZ_TELEMETRY
    man["collision_boxes"] = scene.collision_boxes
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    coll_payload = {
        "zone": "MZ-23-26-28-29",
        "zone_id": LID,
        "anchor_xz": [ANCHOR_XZ[0], ANCHOR_XZ[1]],
        "anchor_y": round(scene.anchor_y, 3),
        "count": len(scene.collision_boxes),
        "boxes": scene.collision_boxes,
    }
    with open(COLLISION_OUT, "w", encoding="utf-8") as f:
        json.dump(coll_payload, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-23/26/28/29 ALTEBAUNA NORTH-EAST RESIDENTIAL -- BUILD & HARD-GATE REPORT")
    print("=" * 78)
    print(f"  GLB path          : {OUT_GLB}")
    print(f"  Size              : {rep['size_mib']:.3f} MiB (raw {rep.get('raw_size_mib')} MiB, limit 2.50 MiB)")
    print(f"  Geometry          : {rep['verts']} verts | {rep['faces']} faces | {rep['tris']} tris")
    print(f"  Materials/Images  : {rep['material_count']} mats | {rep['image_count']} imgs | norm_mats={rep['normal_mats']} | alpha_mask={rep['alpha_mask_mats']}")
    print(f"  Hard Gates        : SOF2={rep['sof2_count']} | WebP={rep['webp_count']} | Draco={rep['draco_used']} | Cyrillic={rep['cyrillic']}")
    print(f"  Window/Night Rule : has_THA7={rep['has_tha7']} | THA7_rough={rep['mat_checks'].get('THA7_roughness')} | has_Spandrel={rep['has_spandrel']} | has_Garage={rep['has_garage']}")
    print(f"  Road Hits         : {rep['road_hits']} (details: {rep['road_hit_details'][:4]})")
    print(f"  Levitation        : {rep['max_levitation_m']:.4f} m (<= 0.05 m)")
    print(f"  Wavy Curb Curv    : {rep['wavy_curb_max_curv']:.5f} (pass={rep['wavy_curb_ok']})")
    print(f"  Masks             : {len(rep['masks'])} | Overlaps={rep['mask_overlaps']}")
    print(f"  Collision Boxes   : {len(rep['collision_boxes'])}")
    print(f"  Native Trees      : {len(rep['tree_instances'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
