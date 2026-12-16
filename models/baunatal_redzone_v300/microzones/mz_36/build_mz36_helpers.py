#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz36_helpers.py -- Reusable mapkit geometry helpers adapted from MZ-24
for Microzone MZ-36 (Heinrich-Nordhoff-Str. / Birkenallee SE junctions).

Provides:
  - Anti-wave smooth curb & footpath with strict fsb_kerb + 0.03 m clearance
  - Grounded sandstone retaining walls with granite coping
  - Flush cobble apron <= +0.022 m above FSB
  - Compact recessed windows / stairwells / balconies (THA7WindowAtlasDE)
  - Recessed entry doors, sectional GarageDoorSteelDE doors, chimneys, gutters
  - Compact organic alpha-MASK hedges
  - Native tree manifest registration (mz36_tree_* prefix)

Strictly ASCII / English identifiers and output (zero Cyrillic).
"""

import math
import random
import numpy as np

from mapkit.architecture import _face_pt, _emit_face_quad, _emit_face_box
from mapkit.terrain_math import sample_ground_y, sample_road_or_ground_y_safe, is_asphalt
import redzone_curb_smooth as rcs


MZ36_TELEMETRY = {
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "parking_aprons": [],
}


# ==============================================================================
# 1. Anti-wave Curb + Footpath with strict fsb_kerb + 0.03 m clearance
# ==============================================================================

def _smooth_majorized_envelope(s, raw, sigma_m, clearance_floor=0.032):
    """
    Smooth a lower-bound elevation array while keeping y >= raw + clearance_floor.
    Uses arc-length Gaussian + Savitzky-Golay passes (redzone_curb_smooth.py).
    """
    y = rcs._gaussian_smooth_arc(s, raw, sigma_m)
    y = rcs._savitzky_golay_5(s, y, passes=2)
    for _ in range(30):
        y = np.maximum(y, raw)
        y = rcs._gaussian_smooth_arc(s, y, 1.4)
    y = rcs._savitzky_golay_5(s, y, passes=2)
    # Final hard floor guarantee without gentle smoothing overshoot
    y = np.maximum(y, raw)
    return y


def add_smooth_curb_and_footpath(
    scene, pts_xz, side=+1, foot_w=2.0, curb_w=0.18, curb_h=0.125,
    paver="block_warm_grey_de", style="granite_de", kerb_clear=0.030, name="curb",
    taper_ends=True, taper_len=6.0,
):
    """
    Crisp low-profile German granite Bordstein (12.5 cm above asphalt edge, capped near
    FSB kerb + 0.03 m) + warm-grey interlocking paver footpath (Pflaster) ribbon.

    Anti-wave / anti-cliff pipeline (Round 2):
      1) Sample exact road mat0 elevation ~0.12..0.34 m inward along the road edge
         (median across lateral offsets), then apply arc-length Gaussian + Savitzky-Golay
         + curvature clamp (<= 0.015 1/m), identical smoothing family to redzone_curb_smooth.
      2) Sample exact FSB kerb/sidewalk ground envelope only in the kerb band; lift top
         to at least fsb_kerb + 0.031 m (never below FSB sidewalk), cap above road edge
         and at blueprint recommended curb top max 204.305 m.
      3) Smoothly taper both ribbon ends over `taper_len` (cosine ease) down to flush
         doorway/corner height (~3 cm above local ground/road) so no 90-degree cliff ends.
      4) Outer footpath edge follows real FSB terrain (`hgt_at`) with gentle cross-fall
         (max 0.14 m drop across foot_w) — NO bunker outer walls on falling lawns.
      5) Emit buried skirts (-0.22 m below local ground) to prevent gap/levitation gaps.
    """
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    arr = np.asarray(pts, dtype=np.float64)
    keep = [0]
    for i in range(1, len(arr)):
        if math.hypot(arr[i, 0] - arr[keep[-1], 0], arr[i, 1] - arr[keep[-1], 1]) > 0.05:
            keep.append(i)
    arr = arr[keep]
    n = len(arr)
    if n < 2:
        raise ValueError(f"Curb {name} requires at least 2 points")
    # Uniformly resample the smoothed polyline at ~0.65 m arc-length stations so
    # both geometry and curvature metrics are uniform and clean.
    s_acc = [0.0]
    for i in range(1, n):
        s_acc.append(s_acc[-1] + math.hypot(arr[i, 0] - arr[i - 1, 0], arr[i, 1] - arr[i - 1, 1]))
    total_s = s_acc[-1]
    if total_s > 0.5:
        n_u = max(4, int(round(total_s / 0.65)) + 1)
        su_arr = np.linspace(0.0, total_s, n_u)
        x_u = np.interp(su_arr, s_acc, arr[:, 0])
        z_u = np.interp(su_arr, s_acc, arr[:, 1])
        arr = np.column_stack([x_u, z_u])
        n = len(arr)
    sgn = 1.0 if float(side) >= 0.0 else -1.0

    # Station tangents & left-hand normals (-tz, tx)
    normals = []
    for i in range(n):
        i0 = max(0, i - 1); i1 = min(n - 1, i + 1)
        tx = float(arr[i1, 0] - arr[i0, 0]); tz = float(arr[i1, 1] - arr[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        tx /= tl; tz /= tl
        normals.append((-tz, tx, tx, tz))

    # 1) Accurate road-edge elevation from inward asphalt samples 0.12/0.22/0.34 m
    y_raw = np.zeros(n)
    for i, (wx, wz) in enumerate(arr):
        nx, nz, tx, tz = normals[i]
        inx, inz = -nx * sgn, -nz * sgn
        vals = []
        for d in (0.12, 0.22, 0.34):
            for st in (-0.15, 0.0, 0.15):
                px = float(wx) + inx * d + tx * st
                pz = float(wz) + inz * d + tz * st
                vals.append(rcs._sample_road_y(scene.fsb, px, pz))
        y_raw[i] = float(np.median(vals))

    dx = np.diff(arr[:, 0]); dz = np.diff(arr[:, 1]); seg = np.hypot(dx, dz)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    span = float(s[-1])
    ds = max(0.35, min(1.0, span / 160.0))
    su, yu = rcs._resample_uniform(s, y_raw, ds)
    yu = rcs._gaussian_smooth_arc(su, yu, 3.5)
    yu = rcs._savitzky_golay_5(su, yu, passes=2)
    yu = rcs._clamp_curvature(su, yu, max_curv=0.015)
    yu = rcs._gaussian_smooth_arc(su, yu, max(0.75, min(1.5, 3.5 * 0.35)))
    yu = rcs._clamp_curvature(su, yu, max_curv=0.015, max_iters=300)
    road = np.interp(s, su, yu)

    # 2) FSB kerb/sidewalk band elevation (small outward band)
    raw_fsb = np.zeros(n)
    for i, (wx, wz) in enumerate(arr):
        nx, nz, tx, tz = normals[i]
        vals = []
        for d in (-0.04, 0.02, 0.08, 0.14):
            for st in (-0.15, 0.0, 0.15):
                px = float(wx) + nx * sgn * d + tx * st
                pz = float(wz) + nz * sgn * d + tz * st
                vals.append(float(scene.fsb.surface_y(px, pz, mode="max_ground")))
        raw_fsb[i] = max(vals)

    # 3) Smooth majorized envelope keeping y >= raw_fsb + kerb_clear
    y_env = rcs._gaussian_smooth_arc(s, raw_fsb + kerb_clear, 3.5)
    y_env = rcs._savitzky_golay_5(s, y_env, passes=2)
    for _ in range(30):
        y_env = np.maximum(y_env, raw_fsb + kerb_clear)
        y_env = rcs._gaussian_smooth_arc(s, y_env, 1.4)
    y_env = rcs._savitzky_golay_5(s, y_env, passes=2)
    y_env = np.maximum(y_env, raw_fsb + kerb_clear)

    y_abs_max = 204.305
    # Use the SMOOTH majorized envelope as the clearance floor (it guarantees
    # y_env >= raw_fsb + kerb_clear everywhere without inheriting raw vertex kinks).
    y_floor = np.minimum(np.minimum(y_env, y_abs_max), road + 0.150)
    y_base = np.maximum(road + float(curb_h), y_env)
    y_base = np.maximum(y_base, y_floor)
    y_base = np.minimum(y_base, y_abs_max)
    y_base = np.minimum(y_base, road + 0.150)

    # Bounded iterative smoothing keeps base profile wave-free while respecting floor/cap.
    y_sm = np.clip(y_base, y_floor, y_abs_max)
    for it in range(60):
        y_sm = rcs._savitzky_golay_5(s, y_sm, passes=1)
        y_sm = rcs._gaussian_smooth_arc(s, y_sm, 1.6)
        y_sm = np.maximum(y_sm, y_floor)
        y_sm = np.minimum(y_sm, y_abs_max)
        y_sm = np.minimum(y_sm, road + 0.150)
        if it % 10 == 9:
            y_sm = rcs._clamp_curvature(s, y_sm, max_curv=0.012, max_iters=150)
            y_sm = np.maximum(y_sm, y_floor)
            y_sm = np.minimum(y_sm, y_abs_max)

    # 4) Smooth cosine taper at both ends AFTER smoothing: y_out = y_tgt + (y_sm - y_tgt)*w
    if taper_ends and n >= 2:
        y_tgt = np.maximum(road + 0.032, y_floor)
        T = min(float(taper_len), max(1.5, 0.35 * span))
        y_top = y_sm.copy()
        for i in range(n):
            d_end = min(float(s[i] - s[0]), float(s[-1] - s[i]))
            if d_end < T:
                u = d_end / T
                w = 0.5 - 0.5 * math.cos(math.pi * u)
                y_top[i] = y_tgt[i] + (y_sm[i] - y_tgt[i]) * w
        y_top = np.maximum(y_top, y_floor)
        y_top = np.minimum(y_top, y_abs_max)
        y_top = np.minimum(y_top, road + 0.150)
    else:
        y_top = y_sm

    # Final light curvature clamp after taper with floor/cap restoration
    for _ in range(2):
        y_top = rcs._clamp_curvature(s, y_top, max_curv=0.0130, max_iters=200)
        y_top = np.maximum(y_top, y_floor)
        y_top = np.minimum(y_top, y_abs_max)
        y_top = np.minimum(y_top, road + 0.150)

    # Metrics: 1 m binned curvature (matches register_mz36.py gate max_curv_1m)
    # plus fine curvature diagnostic.
    fd1 = np.diff(y_top) / np.maximum(np.diff(s), 1e-4)
    if len(fd1) >= 2:
        fd2 = 2.0 * np.diff(fd1) / (np.diff(s)[1:] + np.diff(s)[:-1])
        max_curv_fine = float(np.max(np.abs(fd2)))
    else:
        max_curv_fine = 0.0
    nbin = max(2, int(math.ceil(span)))
    bu = np.linspace(float(s[0]), float(s[-1]), nbin)
    by = np.interp(bu, s, y_top)
    bd1 = np.diff(by) / np.maximum(np.diff(bu), 1e-4)
    bd2 = 2.0 * np.diff(bd1) / (np.diff(bu)[1:] + np.diff(bu)[:-1]) if len(bd1) >= 2 else np.array([0.0])
    max_curv_1m = float(np.max(np.abs(bd2)))
    max_step_1m = float(np.max(np.abs(np.diff(by))))
    min_gap = float(np.min(y_top - raw_fsb))

    scene.curb_profiles.append({
        "kind": "curb_sidewalk",
        "max_curv": max_curv_1m,
        "max_curv_allowed": 0.015,
        "pts_xz": arr,
        "y_road": road,
        "y_top": y_top,
    })
    MZ36_TELEMETRY["kerb_profiles"].append({
        "name": name,
        "max_curv_fine": round(max_curv_fine, 5),
        "max_curv_1m": round(max_curv_1m, 5),
        "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4),
        "curb_top_above_road_max_m": round(float(np.max(y_top - road)), 4),
        "curb_top_max_y_m": round(float(np.max(y_top)), 3),
    })

    assert max_curv_1m <= 0.015, f"Wavy curb {name}: curv_1m={max_curv_1m} (fine={max_curv_fine})"
    assert max_step_1m <= 0.06, f"Wavy curb {name}: step={max_step_1m}"
    assert min_gap >= 0.0295, f"Curb {name} below fsb_kerb+0.03: {min_gap}"

    # Cross-section per station (shared vertices for compact geometry):
    #   P0 = curb_in top (road edge), P1 = curb_out top, P2 = footpath outer edge,
    #   P3 = shoulder outer edge, B0 = road-side buried bottom, B1 = outer buried bottom
    inv_uv = 1.0 / scene.mesh.uv_meters
    shoulder_w = 0.62
    V_P0, V_P1, V_P2, V_P3, V_B0, V_B1 = [], [], [], [], [], []
    P_pts, P0w, P1w, P2w, P3w, B0w, B1w = [], [], [], [], [], [], []
    for i in range(n):
        wx, wz = float(arr[i, 0]), float(arr[i, 1])
        nx, nz, _, _ = normals[i]
        nxs, nzs = nx * sgn, nz * sgn
        yt = float(y_top[i])
        ox3, oz3 = wx + nxs * (foot_w + shoulder_w), wz + nzs * (foot_w + shoulder_w)
        g_outer = max(float(scene.fsb.hgt_at(ox3, oz3)),
                      float(scene.fsb.surface_y(ox3, oz3, mode="max_ground")))
        y_sh = min(yt - 0.022, max(g_outer + 0.022, yt - 0.55))
        p0 = (wx, yt, wz)
        p1 = (wx + nxs * curb_w, yt, wz + nzs * curb_w)
        p2 = (wx + nxs * foot_w, yt - 0.012, wz + nzs * foot_w)
        p3 = (ox3, y_sh, oz3)
        b0 = (wx, float(min(raw_fsb[i], yt) - 0.22), wz)
        b1 = (ox3, float(min(y_sh, raw_fsb[i], g_outer) - 0.24), oz3)
        P_pts.append((p0, p1, p2, p3, b0, b1))
        P0w.append(p0); P1w.append(p1); P2w.append(p2); P3w.append(p3); B0w.append(b0); B1w.append(b1)
        V_P0.append(scene.mesh.add_vert(*scene.to_local(*p0)))
        V_P1.append(scene.mesh.add_vert(*scene.to_local(*p1)))
        V_P2.append(scene.mesh.add_vert(*scene.to_local(*p2)))
        V_P3.append(scene.mesh.add_vert(*scene.to_local(*p3)))
        V_B0.append(scene.mesh.add_vert(*scene.to_local(*b0)))
        V_B1.append(scene.mesh.add_vert(*scene.to_local(*b1)))

    def add_quad(i, j, quad_w, va, vb, vc, vd, mat_name, expect_up=None):
        # quad_w: list of 4 world pts [a,b,c,d] matching va..vd (indices)
        # compute normal in local for winding
        la = scene.to_local(*quad_w[0]); lb = scene.to_local(*quad_w[1])
        lc = scene.to_local(*quad_w[2]); ld = scene.to_local(*quad_w[3])
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        flip = False
        if expect_up is not None:
            flip = (fnz * expect_up) < 0.0
        else:
            nx, nz, _, _ = normals[i]
            # outward from ribbon = sgn * normal
            ox, oy = nx * sgn, -nz * sgn
            flip = (fnx * ox + fny * oy) < 0.0
        # approximate UVs from world meters along quad edges
        w_ab = math.hypot(quad_w[1][0] - quad_w[0][0], quad_w[1][2] - quad_w[0][2]) * inv_uv
        w_ad = math.hypot(quad_w[3][0] - quad_w[0][0], quad_w[3][2] - quad_w[0][2]) * inv_uv
        dl = w_ab
        uvs = [(0.0, 0.0), (dl, 0.0), (dl, w_ad), (0.0, w_ad)]
        if flip:
            scene.mesh.add_face([va, vd, vc, vb], mat_name, uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=False)
        else:
            scene.mesh.add_face([va, vb, vc, vd], mat_name, uvs=uvs, smooth=False)

    for i in range(n - 1):
        # 1) Curb top (granite) P0-P1
        add_quad(i, i + 1, [P0w[i], P1w[i], P1w[i + 1], P0w[i + 1]],
                 V_P0[i], V_P1[i], V_P1[i + 1], V_P0[i + 1], style, expect_up=1.0)
        # 2) Road-side riser P0-B0 (vertical)
        add_quad(i, i + 1, [P0w[i], P0w[i + 1], B0w[i + 1], B0w[i]],
                 V_P0[i], V_P0[i + 1], V_B0[i + 1], V_B0[i], style)
        # 3) Footpath paver strip P1-P2
        add_quad(i, i + 1, [P1w[i], P2w[i], P2w[i + 1], P1w[i + 1]],
                 V_P1[i], V_P2[i], V_P2[i + 1], V_P1[i + 1], paver, expect_up=1.0)
        # 4) Sloped stone shoulder P2-P3
        add_quad(i, i + 1, [P2w[i], P3w[i], P3w[i + 1], P2w[i + 1]],
                 V_P2[i], V_P3[i], V_P3[i + 1], V_P2[i + 1], "cobble_cool_de", expect_up=1.0)
        # 5) Outer buried skirt P3-B1
        add_quad(i, i + 1, [P3w[i], P3w[i + 1], B1w[i + 1], B1w[i]],
                 V_P3[i], V_P3[i + 1], V_B1[i + 1], V_B1[i], "cobble_cool_de")

    # Low flush end caps at both ends (shared verts, height ~10 cm)
    for end_i, sgn_t in ((0, -1.0), (n - 1, 1.0)):
        nx, nz, tx, tz = normals[end_i]
        p0, p1, p2, p3, b0, b1 = P_pts[end_i]
        # Emit two small quads closing curb+footpath top edges downward 10 cm
        ox_w = -tx * sgn_t
        oz_w = -tz * sgn_t
        cap_pts = [
            (p0, p1, (p1[0], p0[1] - 0.10, p1[2]), (p0[0], p0[1] - 0.10, p0[2])),
            (p1, p2, (p2[0], p2[1] - 0.10, p2[2]), (p1[0], p1[1] - 0.10, p1[2])),
            (p2, p3, (p3[0], p2[1] - 0.12, p3[2]), (p2[0], p2[1] - 0.10, p2[2])),
        ]
        for qw in cap_pts:
            ql = [scene.to_local(*p) for p in qw]
            e1 = (ql[1][0] - ql[0][0], ql[1][1] - ql[0][1], ql[1][2] - ql[0][2])
            e2 = (ql[3][0] - ql[0][0], ql[3][1] - ql[0][1], ql[3][2] - ql[0][2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fny = e1[2] * e2[0] - e1[0] * e2[2]
            if fnx * ox_w + fny * oz_w >= 0.0:
                qpts = ql
            else:
                qpts = [ql[0], ql[3], ql[2], ql[1]]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in qpts], style,
                                uvs=[(0, 0), (0.2, 0), (0.2, 0.5), (0, 0.5)], smooth=False)

    return {"s": s, "pts_xz": arr, "y_road": road, "y_top": y_top, "curb_h": curb_h}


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
# 3. Flush Cobble Apron (strictly <= +0.022 m above FSB)
# ==============================================================================

def add_flush_cobble_apron(scene, rect_xz, mat="cobble_cool_de", grid_step=1.8, name="apron"):
    """Add a flush subdivided cobble apron clamped strictly to FSB surface + 0.022 m."""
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

    # Sample telemetry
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
    MZ36_TELEMETRY["parking_aprons"].append({"name": name, "rect": [x0, x1, z0, z1], "max_above_fsb_m": round(max_above, 4)})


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
    MZ36_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})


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
    MZ36_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "eave_gutters"})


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

    # Recessed door leaf (d = -rec + 0.02) split into two unequal panels/sidelight
    door_w = width * 0.68
    door_u0, door_u1 = u0 + 0.04, u0 + 0.04 + door_w
    _emit_face_quad(scene, fr, door_u0, door_u1, y0 + 0.02, y1 - 0.02, -rec + 0.01, door_mat)
    # Recessed door panels & vertical mullions (3D trim boxes at recessed depth)
    for fy0, fy1 in ((y0 + 0.18, y0 + 0.98), (y0 + 1.12, y1 - 0.18)):
        _emit_face_box(scene, fr, door_u0 + 0.12, door_u1 - 0.12, fy0, fy1, -rec + 0.01, -rec + 0.045, frame_mat)
    # Door handle
    _emit_face_box(scene, fr, door_u1 - 0.16, door_u1 - 0.08, y0 + 0.92, y0 + 1.16, -rec + 0.02, -rec + 0.09, "GalvSteelDE")

    # Sidelight glazing with THA7WindowAtlasDE
    side_u0, side_u1 = door_u1 + 0.05, u1 - 0.04
    if side_u1 - side_u0 > 0.12:
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.02, y1 - 0.02, -rec + 0.015, "THA7WindowAtlasDE")
        _emit_face_box(scene, fr, side_u0 - 0.03, side_u0 + 0.02, y0, y1, -rec, 0.03, frame_mat)
        _emit_face_box(scene, fr, side_u1 - 0.02, side_u1 + 0.03, y0, y1, -rec, 0.03, frame_mat)
    # Outer frame reveal & threshold
    _emit_face_box(scene, fr, u0, u0 + 0.04, y0, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u1 - 0.04, u1, y0, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u0, u1, y1 - 0.05, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.04, y0 + 0.045, -rec - 0.02, 0.24, "granite_de")

    # Two granite entry steps projecting outward & grounded
    for step_i, (dz0, dz1, dy) in enumerate(((0.05, 0.34, -0.14), (0.34, 0.64, -0.28))):
        _emit_face_box(scene, fr, u0 - 0.16 - 0.12 * step_i, u1 + 0.16 + 0.12 * step_i,
                       bld.ground_y_min - 0.25, y0 + dy, dz0, dz1, "granite_de")

    # Flat zinc porch canopy on two slender brackets
    if with_canopy:
        _emit_face_box(scene, fr, u0 - 0.24, u1 + 0.24, y1 + 0.20, y1 + 0.28, 0.0, 0.95, "roof_metal_de")
        for bu in (u0 - 0.18, u1 + 0.18):
            _emit_face_box(scene, fr, bu - 0.035, bu + 0.035, y1 - 0.12, y1 + 0.22, 0.05, 0.80, frame_mat)
    MZ36_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "recessed_door", "face": face, "u": round(u_c, 2)})


def add_recessed_garage_door(scene, bld, face, center_u, width=2.55, height=2.15):
    """Add a ribbed steel sectional garage door (GarageDoorSteelDE) with concrete reveal."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    rec = 0.12
    # Concrete surround
    for su0, su1 in ((u0 - 0.14, u0), (u1, u1 + 0.14)):
        _emit_face_box(scene, fr, su0, su1, y0 - 0.05, y1 + 0.14, -0.02, 0.08, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.16, u1 + 0.16, y1, y1 + 0.16, -0.02, 0.09, "concrete_conc")
    # Recessed ribbed steel garage door panel
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, y0, y1 - 0.02, -rec, "GarageDoorSteelDE")
    # 4 horizontal steel section ribs
    for k in range(1, 4):
        yr = y0 + height * k / 4.0
        _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, yr - 0.03, yr + 0.03, -rec + 0.01, -rec + 0.035, "GalvSteelDE")
    MZ36_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "garage_door", "face": face, "u": round(u_c, 2)})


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
    fd0, fd1 = -0.03, 0.03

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
    top_y = y1 + self.roof_h * 0.65 if self.roof in ("gable", "hip") else y1 + 0.45
    fmat = cfg["frame_mat"]
    cols, rows = cfg["grid"]
    rec = 0.12

    # Glass backdrop (THA7WindowAtlasDE)
    _emit_face_quad(sc, fr, u0 + 0.04, u1 - 0.04, y0 + 0.05, y1 - 0.04, -rec, "THA7WindowAtlasDE")
    # Floor spandrel bands
    for fl in range(self.floors):
        ly = y0 + fl * self.floor_h
        _emit_face_quad(sc, fr, u0 + 0.06, u1 - 0.06, ly + 0.05, ly + 0.22, -rec + 0.015, "plinth_dark_de")
    # Side reveals
    _emit_depth_quad(sc, fr, u0, y0, y1, 0.0, -rec, self.wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, u1, y0, y1, 0.0, -rec, self.wall_mat, facing_u_sign=-1.0)
    # Mullions & transoms (front strips)
    for c in range(1, cols):
        um = u0 + w * c / cols
        _emit_face_quad(sc, fr, um - 0.035, um + 0.035, y0, y1, 0.03, fmat)
    for r in range(1, rows + 1):
        yr = y0 + (y1 - y0) * r / (rows + 1)
        _emit_face_quad(sc, fr, u0, u1, yr - 0.032, yr + 0.032, 0.03, fmat)
    _emit_face_quad(sc, fr, u0, u0 + 0.07, y0, y1, 0.035, fmat)
    _emit_face_quad(sc, fr, u1 - 0.07, u1, y0, y1, 0.035, fmat)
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
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_l, p_r, p_m)], self.wall_mat,
                         uvs=[(0, 0), (1, 0), (0.5, 0.8)], smooth=False)
    else:
        _emit_face_quad(sc, fr, u0, u1, y1, top_y, 0.04, fmat)
        _emit_face_quad(sc, fr, u0 - 0.02, u1 + 0.02, top_y, top_y + 0.06, 0.06, "granite_de")


def compact_emit_balcony_door_and_slab(self, fr, uc, dy0, ww, dh, cfg):
    """Compact collision-safe German apartment balcony: French door + thin 0.16 m
    slab + slender anthracite/white vertical metal picket railings (H = 1.0 m)
    + flower boxes. Never heavy solid concrete parapet boxes."""
    sc = self.scene
    fmat = cfg.get("frame_mat", "WhiteFrameDE")
    # 1) Full-height recessed French balcony door + flanking glazing
    door_w = min(0.92, ww * 0.58)
    compact_window_recessed(sc, fr, uc, dy0, door_w, dh, recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)
    flank_w = (ww - door_w) * 0.5 - 0.06
    if flank_w > 0.16:
        compact_window_recessed(sc, fr, uc - door_w * 0.5 - 0.06 - flank_w * 0.5, dy0, flank_w, dh,
                                recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)
        compact_window_recessed(sc, fr, uc + door_w * 0.5 + 0.06 + flank_w * 0.5, dy0, flank_w, dh,
                                recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)

    depth = float(cfg["depth"])
    slab_w = ww + 0.42
    slab_u0 = max(0.06, uc - slab_w * 0.5)
    slab_u1 = min(fr["L"] - 0.06, uc + slab_w * 0.5)
    floor_y = dy0 - 0.04
    slab_t = 0.16
    slab_mat = "concrete_conc" if "concrete" in cfg["style"] else "plinth_dark_de"

    # 2) Thin 0.16 m slab (top + underside + front fascia + side edges)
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
    # Underside soffit
    _emit_hdepth_quad(sc, fr, slab_u0, slab_u1, floor_y - slab_t, 0.0, depth, slab_mat, facing_y_sign=-1.0)

    # 3) Slender vertical metal picket railing on 3 sides (front + both sides), H ~ 1.0 m
    ph = max(0.92, min(1.05, float(cfg.get("parapet_h", 1.0))))
    y_rb = floor_y
    y_rt = floor_y + ph
    rmat = "DarkMetalFrameDE"
    rail_r = 0.024          # vertical baluster half-width
    top_rail_h = 0.045      # handrail height
    d_rail = depth - 0.035  # front rail inset 3.5 cm from slab edge

    # Top & bottom horizontal rails on front
    _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt - top_rail_h, y_rt, d_rail, rmat)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb + 0.06, y_rb + 0.10, d_rail, rmat)
    # Vertical pickets on front (spacing ~0.14 m, slender)
    nb = max(6, int(round((slab_u1 - slab_u0) / 0.145)))
    for k in range(nb + 1):
        ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
        _emit_face_quad(sc, fr, ub - rail_r, ub + rail_r, y_rb, y_rt, d_rail, rmat)
    # Side railings (left/right) — top rail + pickets
    for side_u0, side_u1, face_sign in ((slab_u0, slab_u0 + 0.04, +1.0), (slab_u1 - 0.04, slab_u1, -1.0)):
        # top rail as thin horizontal slab-depth strip along depth (use depth quad approximation)
        _emit_depth_quad(sc, fr, 0.5 * (side_u0 + side_u1), y_rt - top_rail_h, y_rt, 0.0, d_rail, rmat, facing_u_sign=face_sign)
        _emit_depth_quad(sc, fr, 0.5 * (side_u0 + side_u1), y_rb + 0.06, y_rb + 0.10, 0.0, d_rail, rmat, facing_u_sign=face_sign)
        nsb = max(3, int(round(depth / 0.16)))
        for k in range(1, nsb):
            dd = depth * k / nsb
            # picket at depth dd on side (thin quad along depth)
            _emit_face_quad(sc, fr, side_u0, side_u1, y_rb, y_rt, dd - 0.02, rmat)
            _emit_face_quad(sc, fr, side_u0, side_u1, y_rb, y_rt, dd + 0.02, rmat)

    # 4) Flower boxes / botanical leaf cards (subtle, outside window band)
    if cfg.get("flowers") in ("lush", "normal", "planters"):
        plen = (slab_u1 - slab_u0) * 0.68
        p0 = uc - plen * 0.5
        _emit_face_quad(sc, fr, p0, p0 + plen, y_rt - 0.16, y_rt - 0.04, d_rail - 0.03, "plinth_dark_de")
        nc = max(3, int(plen / 0.55)) if cfg["flowers"] == "lush" else max(2, int(plen / 0.8))
        for k in range(nc):
            uf = p0 + 0.12 + (plen - 0.24) * k / max(1, nc - 1)
            c_loc = sc.to_local(*_face_pt(fr, uf, y_rt + 0.02, d_rail - 0.10))
            yaw_c = k * 0.7
            sc.add_foliage_card(c_loc, (math.cos(yaw_c), math.sin(yaw_c), 0.15),
                                (-math.sin(yaw_c) * 0.6, math.cos(yaw_c) * 0.6, 0.95),
                                0.20, 0.18, mat_name="BotanicalLeafMaskDE")


def install_compact_architecture():
    import mapkit.architecture as mk_arch
    from mapkit.architecture import BuildingHandle
    mk_arch._emit_window_recessed = compact_window_recessed
    BuildingHandle._emit_stairwell_bay = compact_emit_stairwell_bay
    BuildingHandle._emit_balcony_door_and_slab = compact_emit_balcony_door_and_slab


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


def add_compact_hedge(scene, pts_xz, height=1.15, width=0.80, seed=42, spacing=0.55):
    """
    Dense continuous trimmed German hedge (Formhecke):
      - tight recessed dark leafy core (`BotanicalLeafDarkDE`) covering ~68% width and
        88% height so no background gaps ever show through
      - closely overlapping alpha-MASK botanical leaf clusters (`BotanicalLeafMaskDE`)
        on both sides (3 vertical tiers) and crown (2 tiers), spaced ~0.42 m along length
        with phased jitter so silhouette reads as a continuous clipped hedge,
        NEVER sparse sawtooth leaf cards with gaps.
    Grounded buried core guarantees zero levitation.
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
    core_w = width * 0.68
    core_mat = "BotanicalLeafDarkDE"
    core_rows = []
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / tl, dx / tl
        hl = 0.5 * core_w
        yb = gy - 0.18
        yt = gy + height * 0.90
        la = scene.to_local(wx + nx * hl, yb, wz + nz * hl)
        lb = scene.to_local(wx - nx * hl, yb, wz - nz * hl)
        lc = scene.to_local(wx - nx * hl * 0.90, yt, wz - nz * hl * 0.90)
        ld = scene.to_local(wx + nx * hl * 0.90, yt, wz + nz * hl * 0.90)
        core_rows.append((la, lb, lc, ld))
    for i in range(n_s - 1):
        a0, b0, c0, d0 = core_rows[i]
        a1, b1, c1, d1 = core_rows[i + 1]
        for pa0, pb0, pa1, pb1 in ((a0, d0, a1, d1), (b0, c0, b1, c1), (d0, c0, d1, c1)):
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (pa0, pa1, pb1, pb0)],
                                core_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=True)
    # End caps for core
    for idx_e, rev in ((0, True), (n_s - 1, False)):
        a, b, c, d = core_rows[idx_e]
        pl = (a, d, c, b) if rev else (a, b, c, d)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], core_mat,
                            uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

    card_sz = 0.74
    rng_c = random.Random(int(seed) + 17)
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        # side cards: 2 overlapping vertical tiers on both sides, densely spaced along length
        for side in (-1.0, 1.0):
            for tier_i, tier_y in enumerate((0.33, 0.72)):
                lat = side * (0.5 * width * 0.88 + rng.uniform(-0.03, 0.03))
                s_off = rng.uniform(-0.16, 0.16) + (0.18 if (tier_i % 2) else -0.18)
                px = wx + nx * lat + ux * s_off
                pz = wz + nz * lat + uz * s_off
                py = gy + height * tier_y + rng.uniform(-0.03, 0.03)
                yaw_c = math.atan2(-nz * side, nx * side) + rng.uniform(-0.22, 0.22)
                cy, sy = math.cos(yaw_c), math.sin(yaw_c)
                u_vec = (cy, sy, rng.uniform(-0.10, 0.10))
                v_vec = (-sy, cy, 0.97)
                mat_c = "BotanicalLeafMaskDE" if ((idx + tier_i) % 4 != 0) else "BotanicalLeafDarkDE"
                scene.add_foliage_card(scene.to_local(px, py, pz), u_vec, v_vec,
                                       card_sz * 0.50, card_sz * 0.44, mat_name=mat_c)
        # top crown card (alternating yaw) covering full hedge width
        px = wx + nx * rng.uniform(-0.06, 0.06)
        pz = wz + nz * rng.uniform(-0.06, 0.06)
        py = gy + height * rng.uniform(0.97, 1.02)
        yaw_c = (idx % 2) * (math.pi * 0.5) + rng.uniform(-0.35, 0.35)
        tilt_c = math.pi * 0.5 + rng.uniform(-0.16, 0.16)
        cy, sy = math.cos(yaw_c), math.sin(yaw_c)
        ct, st = math.cos(tilt_c), math.sin(tilt_c)
        u_vec = (cy * ct, sy * ct, st)
        v_vec = (-sy, cy, 0.97)
        scene.add_foliage_card(scene.to_local(px, py, pz), u_vec, v_vec,
                               card_sz * 0.52, card_sz * 0.46, mat_name="BotanicalLeafMaskDE")
    # Rounded dense end caps (3 cards each end)
    for idx, sgn in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz, gy = samples[idx]
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        for ih, lat_off in ((0.28, -0.22), (0.62, 0.22), (0.92, 0.0)):
            ex = wx + ux * sgn * 0.12 + nx * lat_off
            ez = wz + uz * sgn * 0.12 + nz * lat_off
            ey = gy + height * ih
            yaw_c = math.atan2(-uz * sgn, ux * sgn) + rng_c.uniform(-0.35, 0.35)
            cy, sy = math.cos(yaw_c), math.sin(yaw_c)
            scene.add_foliage_card(scene.to_local(ex, ey, ez), (cy, sy, 0.10), (-sy, cy, 0.94),
                                   card_sz * 0.48, card_sz * 0.44, mat_name="BotanicalLeafMaskDE")


# ==============================================================================
# 5. Native Tree Registration with mz36_tree_* Prefix
# ==============================================================================

def add_mz36_tree(scene, idx, pos_xz, species="linden", scale=0.75, yaw_deg=0.0, y_offset=-0.06):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        raise RuntimeError(f"Tree {idx} placed on live asphalt: ({wx}, {wz})")
    tid = f"mz36_tree_{idx:02d}_{species}"
    return scene.register_tree(tid, wx, wz, species=species, scale=scale, yaw_deg=yaw_deg, y_offset=y_offset)

