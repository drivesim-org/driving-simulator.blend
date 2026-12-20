#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
streets.py -- Continuous Seam-Free Streetscape API for mapkit.

Provides declarative builders:
  - scene.add_curb_ribbon(...)
  - scene.add_sidewalk(...)
  - scene.add_roundabout(...)
  - scene.add_parking_bay(...)
  - scene.add_crosswalk(...)
  - scene.add_median(...)

All vertical street ribbons use `smooth_road_edge_y` (arc-length Gaussian +
curvature clamp on exact GM_ASPHALT / ground), buried skirts (-0.25 m), and
asphalt clearance guards so curbs never wave and GM_ASPHALT never bleeds.

Strictly 0 Cyrillic anywhere in this module.
"""

import math
import numpy as np

from .core import MapScene, w2b
from .terrain_math import (
    smooth_road_edge_y,
    sample_road_or_ground_y_safe,
    asphalt_clearance_guard,
    nudge_points_off_asphalt,
    is_asphalt,
)


# ==============================================================================
# Internal geometry helpers
# ==============================================================================

def _polyline_normals(pts_xz):
    """Return unit left-hand horizontal normals (nx, nz) at each polyline station."""
    arr = np.asarray(pts_xz, dtype=np.float64)
    n = len(arr)
    normals = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = arr[i1, 0] - arr[i0, 0]
        tz = arr[i1, 1] - arr[i0, 1]
        tl = math.hypot(tx, tz)
        if tl < 1e-6:
            normals.append((0.0, 1.0))
        else:
            # Left normal of tangent (tx, tz) in XZ plane: (-tz, tx)
            normals.append((-tz / tl, tx / tl))
    return normals


def _add_ribbon_strip(scene, left_world, right_world, mat_name, uv_meters=None,
                      add_left_riser=False, add_right_riser=False, riser_bottom_world=None,
                      add_left_skirt=False, add_right_skirt=False, skirt_world=None):
    """
    Add a quad strip between parallel polylines `left_world` and `right_world`.
    Each element is (wx, wy, wz). Emits upward-facing quads with meter-scaled UVs.
    """
    n = len(left_world)
    if n < 2:
        return
    uv_m = float(uv_meters) if uv_meters is not None else scene.mesh.uv_meters
    inv_uv = 1.0 / uv_m

    # Cumulative arc length for longitudinal V coordinate
    s_acc = [0.0]
    for i in range(1, n):
        dx = left_world[i][0] - left_world[i - 1][0]
        dz = left_world[i][2] - left_world[i - 1][2]
        s_acc.append(s_acc[-1] + math.hypot(dx, dz))

    # Top surface
    for i in range(n - 1):
        l0 = scene.to_local(*left_world[i])
        l1 = scene.to_local(*left_world[i + 1])
        r0 = scene.to_local(*right_world[i])
        r1 = scene.to_local(*right_world[i + 1])
        # Width along cross-section
        w_m = math.hypot(right_world[i][0] - left_world[i][0], right_world[i][2] - left_world[i][2]) * inv_uv
        v0 = s_acc[i] * inv_uv
        v1 = s_acc[i + 1] * inv_uv
        # Ensure upward normal (+Z in Blender local = +Y world up)
        e1 = (l1[0] - l0[0], l1[1] - l0[1])
        e2 = (r0[0] - l0[0], r0[1] - l0[1])
        cross_z = e1[0] * e2[1] - e1[1] * e2[0]
        if cross_z >= 0.0:
            pts = (l0, l1, r1, r0)
            uvs = [(0.0, v0), (0.0, v1), (w_m, v1), (w_m, v0)]
        else:
            pts = (l0, r0, r1, l1)
            uvs = [(0.0, v0), (w_m, v0), (w_m, v1), (0.0, v1)]
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat_name, uvs=uvs, smooth=True)

    # Optional risers / skirts
    if add_left_riser and riser_bottom_world is not None and skirt_world is not None:
        # Left vertical face using skirt_world as bottom
        for i in range(n - 1):
            t0 = scene.to_local(*left_world[i])
            t1 = scene.to_local(*left_world[i + 1])
            b0 = scene.to_local(*skirt_world[i])
            b1 = scene.to_local(*skirt_world[i + 1])
            len_uv = math.hypot(b0[0] - t0[0], b0[1] - t0[1]) * inv_uv
            v0 = s_acc[i] * inv_uv
            v1 = s_acc[i + 1] * inv_uv
            # Determine outward direction (away from ribbon interior)
            l0 = scene.to_local(*right_world[i])
            out_x = t0[0] - l0[0]
            out_y = t0[1] - l0[1]
            # Try winding (t0, t1, b1, b0) and check normal vs outward
            e1 = (t1[0] - t0[0], t1[1] - t0[1], t1[2] - t0[2])
            e2 = (b0[0] - t0[0], b0[1] - t0[1], b0[2] - t0[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            if nx * out_x + ny * out_y >= 0.0:
                pts = (t0, t1, b1, b0)
                uvs = [(0.0, v0), (0.0, v1), (len_uv, v1), (len_uv, v0)]
            else:
                pts = (t0, b0, b1, t1)
                uvs = [(0.0, v0), (len_uv, v0), (len_uv, v1), (0.0, v1)]
            idxs = [scene.mesh.add_vert(*p) for p in pts]
            scene.mesh.add_face(idxs, mat_name, uvs=uvs, smooth=False)

    if add_right_riser and riser_bottom_world is not None and skirt_world is not None:
        for i in range(n - 1):
            t0 = scene.to_local(*right_world[i])
            t1 = scene.to_local(*right_world[i + 1])
            b0 = scene.to_local(*skirt_world[i])
            b1 = scene.to_local(*skirt_world[i + 1])
            len_uv = math.hypot(b0[0] - t0[0], b0[1] - t0[1]) * inv_uv
            v0 = s_acc[i] * inv_uv
            v1 = s_acc[i + 1] * inv_uv
            l0 = scene.to_local(*left_world[i])
            out_x = t0[0] - l0[0]
            out_y = t0[1] - l0[1]
            e1 = (t1[0] - t0[0], t1[1] - t0[1], t1[2] - t0[2])
            e2 = (b0[0] - t0[0], b0[1] - t0[1], b0[2] - t0[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            if nx * out_x + ny * out_y >= 0.0:
                pts = (t0, t1, b1, b0)
                uvs = [(0.0, v0), (0.0, v1), (len_uv, v1), (len_uv, v0)]
            else:
                pts = (t0, b0, b1, t1)
                uvs = [(0.0, v0), (len_uv, v0), (len_uv, v1), (0.0, v1)]
            idxs = [scene.mesh.add_vert(*p) for p in pts]
            scene.mesh.add_face(idxs, mat_name, uvs=uvs, smooth=False)


def _curb_material(style):
    """Resolve granite curb style tokens to the dedicated beveled BordsteinGranitDE PBR material."""
    if style in ("granite_de", "BordsteinGranitDE", "curb_granite_warm_de", None):
        return "BordsteinGranitDE"
    return str(style)


def _emit_metric_curb_strip(scene, pts_a, pts_b, mat_name, uv_s=1.0, v_from_z=True, flip_v=False):
    """Emit a curb/sidewalk quad strip with strict metric (s_along, z_or_w) UV mapping.
    s_along is cumulative world arc length in metres; v is vertical z (riser/bevel) or
    lateral width (top) in metres, so 1.0 m curbstones tile cleanly with zero stretching.
    """
    n = len(pts_a)
    if n < 2:
        return
    s_acc = [0.0]
    for i in range(1, n):
        s_acc.append(s_acc[-1] + math.hypot(pts_b[i][0] - pts_b[i - 1][0], pts_b[i][2] - pts_b[i - 1][2]))
    # Use pts_a arc length as primary longitudinal axis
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
            # Vertical runner/bevel: z coordinate in metres, paired with u_along
            v0 = a0[2] / float(uv_s)
            v1 = a1[2] / float(uv_s)
            vb0 = b0[2] / float(uv_s)
            vb1 = b1[2] / float(uv_s)
        else:
            # Horizontal top strip: lateral width w0..w1 in metres
            v0 = 0.0
            v1 = 0.0
            vb0 = math.hypot(pts_b[i][0] - pts_a[i][0], pts_b[i][2] - pts_a[i][2]) / float(uv_s)
            vb1 = math.hypot(pts_b[i + 1][0] - pts_a[i + 1][0], pts_b[i + 1][2] - pts_a[i + 1][2]) / float(uv_s)
        if flip_v:
            v0, vb0 = -v0, -vb0
            v1, vb1 = -v1, -vb1

        # Determine winding from reference outward hint provided by midpoint normal
        e1 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
        e2 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]

        # Assign based on caller-supplied winding in strip order; we check average dot with strip normal
        # Caller passes pts_a/pts_b such that desired outward is cross((a1-a0), (b0-a0))
        pts = (a0, a1, b1, b0)
        uvs = [(u0, v0), (u1, v1), (u1, vb1), (u0, vb0)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], mat_name, uvs=uvs, smooth=False)


def _emit_oriented_curb_strip(scene, pts_a, pts_b, mat_name, outward_ref_xz, uv_s=1.0, v_from_z=True):
    """Emit metric curb strip with exact outward normal orientation."""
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

        # Outward reference in local coords: (ref_x, -ref_z, 0)
        ox = float(outward_ref_xz[i][0])
        oy = -float(outward_ref_xz[i][1])
        e1 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
        e2 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        # Also handle horizontal top (v_from_z=False): check +Z local (up) when normal mostly vertical
        if not v_from_z:
            nz = e1[0] * e2[1] - e1[1] * e2[0]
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


def add_curb_ribbon(scene, pts_xz, curb_h=0.12, width=0.18, skirt_depth=0.25, style="granite_de", guard_asphalt=True, bevel=0.03, gutter_w=0.0, uv_s=1.0):
    """
    Add a real 3D beveled German Hochbordstein granite curb ribbon along `pts_xz`:
      [optional 2-row cobble gutter Gosse 22 cm flush at road edge] ->
      chamfered vertical riser (curb_h height, 3 cm bevel taper, buried -skirt_depth) ->
      flat 15 cm granite top -> outer bevel & buried skirt.
    Every riser/bevel/top quad uses clean metric (s_along, z_or_w) UVs with
    BordsteinGranitDE (1.0 m stone joints), zero duplicate overlapping risers.
    """
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    total_w = float(width) + float(gutter_w) if float(gutter_w) > 1e-4 else float(width)
    if guard_asphalt and pts:
        half_w = 0.5 * float(total_w)
        res = asphalt_clearance_guard(scene.fsb, pts, pad_m=0.0, sample_step=0.8)
        if not res["ok"]:
            pts_np = nudge_points_off_asphalt(
                scene.fsb, pts, outward_hint=None, pad_m=half_w + 0.06, max_push_m=6.0, step_m=0.15
            )
            pts = [(float(x), float(z)) for x, z in pts_np]

    prof = smooth_road_edge_y(scene.fsb, pts, sigma_m=3.5, max_curv=0.015, curb_h=curb_h)
    scene.curb_profiles.append({
        "kind": "curb_ribbon",
        "max_curv": prof["max_curv"],
        "max_curv_allowed": prof["max_curv_allowed"],
        "pts_xz": prof["pts_xz"],
        "y_road": prof["y_road"],
        "y_top": prof["y_top"],
    })

    p_xz = prof["pts_xz"]
    normals = _polyline_normals(p_xz)
    hw = 0.5 * float(total_w)
    y_road = prof["y_road"]
    y_top = prof["y_top"]
    skirt = float(skirt_depth)
    bev = min(float(bevel), float(width) * 0.35, float(curb_h) * 0.4)
    curb_mat = _curb_material(style)
    n = len(p_xz)

    # Profile stations from +normal side (road-facing / left) to -normal side (outer / right)
    # For gutter_w > 0, the gutter sits on the +normal side (between d=+hw and d=+hw-gutter_w)
    # and the curb top is from d=+hw-gutter_w to d=-hw.
    gut_in, gut_out = [], []
    left_base, left_bev_bot, left_top_in, right_top_out, right_bev_bot, right_base = [], [], [], [], [], []
    left_skirt, right_skirt = [], []
    n_left_out, n_right_out = [], []
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz = normals[i]
        yt = float(y_top[i])
        yr = float(y_road[i])
        if float(gutter_w) > 1e-4:
            # Gutter on +normal strip
            gut_in.append((wx + nx * hw, yr + 0.012, wz + nz * hw))
            gut_out.append((wx + nx * (hw - float(gutter_w)), yr + 0.015, wz + nz * (hw - float(gutter_w))))
        c_left_d = hw - float(gutter_w) if float(gutter_w) > 1e-4 else hw
        c_right_d = -hw
        # Outer/road-facing left edge of curb
        left_base.append((wx + nx * c_left_d, yr - skirt, wz + nz * c_left_d))
        left_bev_bot.append((wx + nx * c_left_d, yt - bev, wz + nz * c_left_d))
        left_top_in.append((wx + nx * (c_left_d - bev), yt, wz + nz * (c_left_d - bev)))
        # Right edge of curb top
        right_top_out.append((wx + nx * (c_right_d + bev), yt, wz + nz * (c_right_d + bev)))
        right_bev_bot.append((wx + nx * c_right_d, yt - bev, wz + nz * c_right_d))
        right_base.append((wx + nx * c_right_d, yr - skirt, wz + nz * c_right_d))
        left_skirt.append((wx + nx * c_left_d, yr - skirt, wz + nz * c_left_d))
        right_skirt.append((wx + nx * c_right_d, yr - skirt, wz + nz * c_right_d))
        n_left_out.append((nx, nz))
        n_right_out.append((-nx, -nz))

    # 1) Optional flush 2-row granite cobble gutter (Gosse)
    if float(gutter_w) > 1e-4:
        _emit_oriented_curb_strip(scene, gut_in, gut_out, "cobble_cool_de", n_left_out, uv_s=uv_s, v_from_z=False)

    # 2) Left (road-facing if no gutter) vertical riser down to buried skirt -> bevel -> top -> right bevel -> right skirt
    # Left riser (faces left_out)
    _emit_oriented_curb_strip(scene, left_base, left_bev_bot, curb_mat, n_left_out, uv_s=uv_s, v_from_z=True)
    # Left chamfer bevel (3 cm taper, faces up-left)
    _emit_oriented_curb_strip(scene, left_bev_bot, left_top_in, curb_mat, n_left_out, uv_s=uv_s, v_from_z=True)
    # Flat granite top
    _emit_oriented_curb_strip(scene, left_top_in, right_top_out, curb_mat, n_left_out, uv_s=uv_s, v_from_z=False)
    # Right chamfer bevel
    _emit_oriented_curb_strip(scene, right_top_out, right_bev_bot, curb_mat, n_right_out, uv_s=uv_s, v_from_z=True)
    # Right vertical skirt down to buried base
    _emit_oriented_curb_strip(scene, right_bev_bot, right_base, curb_mat, n_right_out, uv_s=uv_s, v_from_z=True)

    # 3) Clean end caps only (metal covers)
    if n >= 2:
        e0_out_x = left_base[0][0] - left_base[1][0]
        e0_out_z = left_base[0][2] - left_base[1][2]
        _add_vertical_cap(scene, left_top_in[0], right_top_out[0], left_base[0], right_base[0], (e0_out_x, e0_out_z), curb_mat)
        ee_out_x = left_base[-1][0] - left_base[-2][0]
        ee_out_z = left_base[-1][2] - left_base[-2][2]
        _add_vertical_cap(scene, left_top_in[-1], right_top_out[-1], left_base[-1], right_base[-1], (ee_out_x, ee_out_z), curb_mat)

    return prof


def _add_vertical_cap(scene, tl_w, tr_w, bl_w, br_w, outward_xz, mat_name):
    """Add a vertical end-cap quad oriented toward outward_xz."""
    tl = scene.to_local(*tl_w)
    tr = scene.to_local(*tr_w)
    bl = scene.to_local(*bl_w)
    br = scene.to_local(*br_w)
    h_uv = abs(tl[2] - bl[2]) / scene.mesh.uv_meters
    w_uv = math.hypot(tr[0] - tl[0], tr[1] - tl[1]) / scene.mesh.uv_meters
    e1 = (tr[0] - tl[0], tr[1] - tl[1], tr[2] - tl[2])
    e2 = (bl[0] - tl[0], bl[1] - tl[1], bl[2] - tl[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    if nx * outward_xz[0] + ny * outward_xz[1] >= 0.0:
        pts = (tl, tr, br, bl)
        uvs = [(0.0, 0.0), (w_uv, 0.0), (w_uv, h_uv), (0.0, h_uv)]
    else:
        pts = (tl, bl, br, tr)
        uvs = [(0.0, 0.0), (0.0, h_uv), (w_uv, h_uv), (w_uv, 0.0)]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], mat_name, uvs=uvs, smooth=False)


def add_sidewalk(
    scene,
    edge_pts_xz,
    side=+1,
    width=2.2,
    curb_h=0.12,
    paver="concrete_block_de",
    sett_gutter=0.25,
    curb_style="granite_de",
    guard_asphalt=True,
):
    """
    Add a flush granite curb + optional sett gutter + smooth paver sidewalk
    along `edge_pts_xz`, all locked to one anti-wave longitudinal profile.
    """
    pts = [tuple(map(float, p[:2])) for p in edge_pts_xz]
    curb_w = 0.16
    bev = min(0.03, curb_w * 0.25, float(curb_h) * 0.35)
    curb_mat = _curb_material(curb_style)
    if guard_asphalt and pts:
        res = asphalt_clearance_guard(scene.fsb, pts, pad_m=0.0, sample_step=0.8)
        if not res["ok"]:
            pts_np = nudge_points_off_asphalt(
                scene.fsb, pts, outward_hint=None, pad_m=0.12, max_push_m=6.0, step_m=0.15
            )
            pts = [(float(x), float(z)) for x, z in pts_np]

    # Sample road + FSB ground band so sidewalk is strictly +0.035..0.045 m above max_ground
    prof = smooth_road_edge_y(scene.fsb, pts, sigma_m=3.5, max_curv=0.015, curb_h=curb_h)
    p_xz = prof["pts_xz"]
    normals = _polyline_normals(p_xz)
    sgn = 1.0 if float(side) >= 0.0 else -1.0
    y_road = prof["y_road"].copy()
    y_top = prof["y_top"].copy()
    n = len(p_xz)
    # Ensure curb top stays strictly >= fsb max_ground + 0.036 (no Z-fighting with .fsb sidewalk)
    g_band = np.zeros(n, dtype=np.float64)
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz = normals[i]
        nx *= sgn; nz *= sgn
        vals = []
        for d in (0.0, 0.08, 0.16, 0.30):
            px = wx + nx * d; pz = wz + nz * d
            try:
                vals.append(float(scene.fsb.surface_y(px, pz, mode="max_ground")))
            except Exception:
                vals.append(float(scene.fsb.hgt_at(px, pz)))
        g_band[i] = max(vals)
    # Only bump y_top if below g_band+0.036; keep longitudinal smoothness via Gaussian
    y_target = np.maximum(y_top, g_band + 0.036)
    if float(np.max(y_target - y_top)) > 1e-4:
        # Smooth bump along arc length
        s_arr = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(p_xz[:, 0]), np.diff(p_xz[:, 1])))])
        ys = np.interp(s_arr, s_arr, y_target)
        y_sm = ys.copy()
        for _ in range(3):
            y_sm = 0.25 * np.roll(y_sm, 1) + 0.5 * y_sm + 0.25 * np.roll(y_sm, -1)
            y_sm[0] = y_target[0]; y_sm[-1] = y_target[-1]
            y_sm = np.maximum(y_sm, g_band + 0.035)
        y_top = y_sm

    scene.curb_profiles.append({
        "kind": "sidewalk",
        "max_curv": prof["max_curv"],
        "max_curv_allowed": prof["max_curv_allowed"],
        "pts_xz": p_xz,
        "y_road": y_road,
        "y_top": y_top,
    })

    skirt = 0.25
    n_left_out = [(normals[i][0] * sgn, normals[i][1] * sgn) for i in range(n)]
    n_right_out = [(-normals[i][0] * sgn, -normals[i][1] * sgn) for i in range(n)]

    def make_band(d_in, d_out, y_in_off=0.0, y_out_off=0.0, use_y_top=True):
        w_in, w_out = [], []
        for i in range(n):
            wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
            nx, nz = normals[i]
            nx *= sgn; nz *= sgn
            base_y = float(y_top[i]) if use_y_top else float(y_road[i])
            w_in.append((wx + nx * d_in, base_y + y_in_off, wz + nz * d_in))
            w_out.append((wx + nx * d_out, base_y + y_out_off, wz + nz * d_out))
        return w_in, w_out

    # 1) Real 3D beveled Hochbordstein curb:
    #    buried road-side skirt -> vertical riser -> 3 cm 45-deg bevel -> flat 15 cm top
    n_road_out = [(-normals[i][0] * sgn, -normals[i][1] * sgn) for i in range(n)]
    c_riser_bot = [(float(p[0]), float(y_road[i]) - skirt, float(p[1])) for i, p in enumerate(p_xz)]
    c_riser_top = [(p_xz[i][0], float(y_top[i]) - bev, p_xz[i][1]) for i in range(n)]
    c_bev_bot = c_riser_top
    c_bev_top = [(p_xz[i, 0] + normals[i][0] * sgn * bev, float(y_top[i]), p_xz[i, 1] + normals[i][1] * sgn * bev) for i in range(n)]
    c_top_out = [(p_xz[i, 0] + normals[i][0] * sgn * curb_w, float(y_top[i]), p_xz[i, 1] + normals[i][1] * sgn * curb_w) for i in range(n)]

    # Road-facing vertical riser (metric s, z UVs)
    _emit_oriented_curb_strip(scene, c_riser_bot, c_riser_top, curb_mat, n_road_out, uv_s=1.0, v_from_z=True)
    # Chamfer bevel
    _emit_oriented_curb_strip(scene, c_bev_bot, c_bev_top, curb_mat, n_road_out, uv_s=1.0, v_from_z=True)
    # Flat 15 cm granite top
    _emit_oriented_curb_strip(scene, c_bev_top, c_top_out, curb_mat, n_road_out, uv_s=1.0, v_from_z=False)

    cur_off = curb_w

    # 2) Optional 2-row granite cobble gutter (Gosse), flush beside curb top
    if sett_gutter and float(sett_gutter) > 1e-3:
        g_in, g_out = make_band(cur_off, cur_off + float(sett_gutter), -0.002, -0.004, use_y_top=True)
        _emit_oriented_curb_strip(scene, g_in, g_out, "cobble_cool_de", n_left_out, uv_s=2.0, v_from_z=False)
        cur_off += float(sett_gutter)

    # 3) Main sidewalk paver strip strictly above FSB max_ground (Z-fighting free)
    sb_in, sb_out = make_band(cur_off, float(width), 0.0, 0.008, use_y_top=True)
    _emit_oriented_curb_strip(scene, sb_in, sb_out, paver, n_left_out, uv_s=float(scene.mesh.uv_meters), v_from_z=False)

    # Outer buried skirt for sidewalk
    sb_out_bot = [(sb_out[i][0], float(y_road[i]) - skirt, sb_out[i][2]) for i in range(n)]
    _emit_oriented_curb_strip(scene, sb_out_bot, sb_out, paver, n_left_out, uv_s=1.0, v_from_z=True)
    _add_vertical_cap(scene, c_top_out[0], sb_out[0], c_riser_bot[0], sb_out_bot[0], (c_riser_bot[0][0] - c_riser_bot[1][0], c_riser_bot[0][2] - c_riser_bot[1][2]), curb_mat)
    _add_vertical_cap(scene, c_top_out[-1], sb_out[-1], c_riser_bot[-1], sb_out_bot[-1], (c_riser_bot[-1][0] - c_riser_bot[-2][0], c_riser_bot[-1][2] - c_riser_bot[-2][2]), curb_mat)

    return prof


def snap_polyline_to_asphalt_edge(fsb, pts_xz, side, target_gap=0.025, search_max=2.2,
                                  step_m=0.02, smooth_sigma_m=2.2):
    """Snap a kerb centerline polyline so that every station lies exactly
    `target_gap` metres outside the live FSB GM_ASPHALT (mat == 0) boundary.

    `side` follows the mapkit convention: the outward (sidewalk) normal is
    (-tz, tx) / |t| * sign(side), i.e. the road lies on the -n_side side.
    A Gauss-smoothed longitudinal offset is applied first and then each station
    is verified/clamped so: (a) no station sits on asphalt, and
    (b) distance from the asphalt edge stays in [target_gap-0.015, target_gap+0.03].
    Returns (snapped_pts_xz, snapped_mask)."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    n = len(pts)
    if n < 2:
        return pts, [False] * n
    sgn = 1.0 if float(side) >= 0.0 else -1.0
    out = [list(p) for p in pts]

    def normals_of(cur):
        nrm = []
        m = len(cur)
        for i in range(m):
            i0 = max(0, i - 1); i1 = min(m - 1, i + 1)
            tx = cur[i1][0] - cur[i0][0]; tz = cur[i1][1] - cur[i0][1]
            tl = math.hypot(tx, tz) or 1.0
            nrm.append((-tz / tl * sgn, tx / tl * sgn, tx / tl, tz / tl))
        return nrm

    # 1) Measure current offset to edge along outward normal
    nrm = normals_of(out)
    deltas = [0.0] * n
    valid = [False] * n
    for i, (wx, wz) in enumerate(out):
        nx, nz = nrm[i][0], nrm[i][1]
        if is_asphalt(fsb, wx, wz):
            # push outward until leaving asphalt
            d = 0.0
            for _ in range(int(search_max / step_m) + 1):
                d += step_m
                if not is_asphalt(fsb, wx + nx * d, wz + nz * d):
                    break
            else:
                continue
            deltas[i] = d + float(target_gap)
            valid[i] = True
        else:
            d = 0.0
            found = False
            for k in range(1, int(search_max / step_m) + 1):
                d = k * step_m
                if is_asphalt(fsb, wx - nx * d, wz - nz * d):
                    found = True
                    break
            if found:
                deltas[i] = float(target_gap) - d
                valid[i] = True
            else:
                deltas[i] = 0.0
                valid[i] = False

    # 2) Smooth longitudinal offset (Gaussian on arc length) for wave-free kerb line
    if any(valid):
        s_acc = [0.0]
        for i in range(1, n):
            s_acc.append(s_acc[-1] + math.hypot(out[i][0] - out[i - 1][0], out[i][1] - out[i - 1][1]))
        sm = list(deltas)
        if smooth_sigma_m > 1e-3:
            for i in range(n):
                if not valid[i]:
                    continue
                wsum = 0.0; dsum = 0.0
                for j in range(n):
                    if not valid[j]:
                        continue
                    ds = s_acc[j] - s_acc[i]
                    if abs(ds) > 4.0 * smooth_sigma_m:
                        continue
                    w = math.exp(-0.5 * (ds / smooth_sigma_m) ** 2)
                    wsum += w; dsum += w * deltas[j]
                if wsum > 1e-9:
                    sm[i] = dsum / wsum
        for i in range(n):
            if valid[i]:
                out[i][0] = pts[i][0] + nrm[i][0] * sm[i]
                out[i][1] = pts[i][1] + nrm[i][1] * sm[i]

    # 3) Per-station exact verification / clamp
    for it in range(8):
        nrm = normals_of(out)
        changed = False
        for i in range(n):
            wx, wz = out[i]
            nx, nz = nrm[i][0], nrm[i][1]
            if is_asphalt(fsb, wx, wz):
                # step outward 0.03 until clear
                for _ in range(14):
                    if not is_asphalt(fsb, wx, wz):
                        break
                    wx += nx * 0.03; wz += nz * 0.03
                out[i][0] = wx + nx * float(target_gap)
                out[i][1] = wz + nz * float(target_gap)
                changed = True
                continue
            d = 0.0; found = False
            for k in range(1, int((search_max + 0.5) / 0.015) + 1):
                d = k * 0.015
                if is_asphalt(fsb, wx - nx * d, wz - nz * d):
                    found = True
                    break
            if found:
                if d > float(target_gap) + 0.025:
                    shift = d - float(target_gap)
                    out[i][0] = wx - nx * shift
                    out[i][1] = wz - nz * shift
                    changed = True
                elif d < max(0.008, float(target_gap) - 0.018):
                    shift = float(target_gap) - d
                    out[i][0] = wx + nx * shift
                    out[i][1] = wz + nz * shift
                    changed = True
        if not changed:
            break
    # final safety: any remaining asphalt station nudged outward
    nrm = normals_of(out)
    for i in range(n):
        wx, wz = out[i]
        nx, nz = nrm[i][0], nrm[i][1]
        if is_asphalt(fsb, wx, wz):
            for _ in range(16):
                if not is_asphalt(fsb, wx, wz):
                    break
                wx += nx * 0.03; wz += nz * 0.03
            out[i][0] = wx + nx * float(target_gap)
            out[i][1] = wz + nz * float(target_gap)
    return [(float(p[0]), float(p[1])) for p in out], valid


def add_tree_pit_baumscheibe(scene, wx, wz, size=1.4, depth=0.04, edge_w=0.10,
                             frame_mat="BordsteinGranitDE", soil_mat=None,
                             base_y=None, pad_lift=0.036, soil_lift=None, skirt_depth=0.25):
    """Add a recessed dark soil/mulch tree pit (Baumscheibe) with flush granite edge curb
    around an urban street tree at (wx, wz), so no trunk ever sticks out of flat concrete.
    Optional `base_y` pins the local paved pad elevation (e.g. when a neighbour pad sits
    higher than FSB) and `pad_lift` / `soil_lift` keep the granite border and soil bed
    visibly proud of that pad; outer vertical skirts bury into the ground.
    """
    wx, wz = float(wx), float(wz)
    half = 0.5 * float(size)
    ew = float(edge_w)
    try:
        gy = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
    except Exception:
        gy = float(scene.fsb.hgt_at(wx, wz))
    pad_y = float(base_y) if base_y is not None else gy
    y_pave = pad_y + float(pad_lift)
    if soil_lift is not None:
        y_soil = pad_y + float(soil_lift)
    else:
        y_soil = y_pave - float(depth)
    # Outer granite curb frame (top face + inner lip + outer skirt)
    o0, o1 = -half - ew, half + ew
    i0, i1 = -half, half
    # Top ring: 4 granite border strips
    def quad_top(xa, za, xb, zb, xc, zc, xd, zd, y):
        pts = [scene.to_local(wx + x, y, wz + z) for x, z in ((xa, za), (xb, zb), (xc, zc), (xd, zd))]
        uvs = [((wx + xa) / 1.0, (wz + za) / 1.0), ((wx + xb) / 1.0, (wz + zb) / 1.0),
               ((wx + xc) / 1.0, (wz + zc) / 1.0), ((wx + xd) / 1.0, (wz + zd) / 1.0)]
        e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
        e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            pts = [pts[0], pts[3], pts[2], pts[1]]
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], frame_mat, uvs=uvs, smooth=False)

    # 4 frame top bars (left, right, bottom, top)
    for (xa, xb, za, zb) in ((o0, i0, o0, o1), (i1, o1, o0, o1), (i0, i1, o0, i0), (i0, i1, i1, o1)):
        quad_top(xa, za, xb, za, xb, zb, xa, zb, y_pave)
    # 4 inner vertical faces dropping to soil bed
    c = [(wx + dx, wz + dz) for dx, dz in ((i0, i0), (i1, i0), (i1, i1), (i0, i1))]
    sc = scene.to_local(wx, y_soil, wz)
    for k in range(4):
        ax, az = c[k]; bx, bz = c[(k + 1) % 4]
        t0 = scene.to_local(ax, y_pave, az); t1 = scene.to_local(bx, y_pave, bz)
        b0 = scene.to_local(ax, y_soil, az); b1 = scene.to_local(bx, y_soil, bz)
        e1 = (t1[0] - t0[0], t1[1] - t0[1], t1[2] - t0[2])
        e2 = (b0[0] - t0[0], b0[1] - t0[1], b0[2] - t0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]; ny = e1[2] * e2[0] - e1[0] * e2[2]
        # orient inward toward (sc - midpoint)
        mx = 0.25 * (t0[0] + t1[0] + b0[0] + b1[0])
        my = 0.25 * (t0[1] + t1[1] + b0[1] + b1[1])
        pts = (t0, t1, b1, b0) if (nx * (sc[0] - mx) + ny * (sc[1] - my) >= 0.0) else (t0, b0, b1, t1)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], frame_mat,
                            uvs=[(0, 0), (1.0, 0), (1.0, depth), (0, depth)], smooth=False)
    # 4 outer vertical skirt faces buried into the surrounding ground/pad
    y_bot = min(gy, pad_y) - float(skirt_depth)
    oc = [(wx + dx, wz + dz) for dx, dz in ((o0, o0), (o1, o0), (o1, o1), (o0, o1))]
    for k in range(4):
        ax, az = oc[k]; bx, bz = oc[(k + 1) % 4]
        mx_w, mz_w = 0.5 * (ax + bx), 0.5 * (az + bz)
        # outward direction from pit centre
        ox, oz = mx_w - wx, mz_w - wz
        t0 = scene.to_local(ax, y_pave, az); t1 = scene.to_local(bx, y_pave, bz)
        b0 = scene.to_local(ax, y_bot, az); b1 = scene.to_local(bx, y_bot, bz)
        e1 = (t1[0] - t0[0], t1[1] - t0[1], t1[2] - t0[2])
        e2 = (b0[0] - t0[0], b0[1] - t0[1], b0[2] - t0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]; ny = e1[2] * e2[0] - e1[0] * e2[2]
        # local x = world x, local y = -world z (MapScene convention: to_local flips z)
        lox, loy = ox, -oz
        pts = (t0, t1, b1, b0) if (nx * lox + ny * loy >= 0.0) else (t0, b0, b1, t1)
        sl = math.hypot(bx - ax, bz - az)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], frame_mat,
                            uvs=[(0, 0), (sl, 0), (sl, y_pave - y_bot), (0, y_pave - y_bot)], smooth=False)
    # Dark recessed soil/mulch bed (custom dark earth material or plinth_dark_de)
    smat = soil_mat
    if smat is None:
        scene.mat_bank.register_solid_mat("BaumscheibeSoilDE", (0.085, 0.068, 0.048), roughness=0.96, metallic=0.0, spec=0.08)
        smat = "BaumscheibeSoilDE"
    p = [scene.to_local(wx + dx, y_soil, wz + dz) for dx, dz in ((i0, i0), (i1, i0), (i1, i1), (i0, i1))]
    e1 = (p[1][0] - p[0][0], p[1][1] - p[0][1])
    e2 = (p[3][0] - p[0][0], p[3][1] - p[0][1])
    if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
        pts = p
    else:
        pts = [p[0], p[3], p[2], p[1]]
    scene.mesh.add_face([scene.mesh.add_vert(*q) for q in pts], smat,
                        uvs=[(0, 0), (size, 0), (size, size), (0, size)], smooth=False)
    return {"y_pave": y_pave, "y_soil": y_soil, "size": size}


def add_driveway_curbcut(scene, pad_edge_pts, road_edge_pts, width=3.2, mat="concrete_block_de", curb_h=0.04, name="curbcut"):
    """Connect a garage pad / courtyard apron cleanly across lawns & sidewalk to the road
    with a lowered German curb-cut (Absenkung) and grounded buried skirts.
    """
    p0 = np.asarray(pad_edge_pts, dtype=np.float64)[:, :2]
    p1 = np.asarray(road_edge_pts, dtype=np.float64)[:, :2]
    if len(p0) < 2 or len(p1) < 2:
        return None
    n = max(len(p0), len(p1))
    def interp_arr(arr, k):
        if len(arr) == n:
            return arr[k]
        t = k / float(max(1, n - 1)) * (len(arr) - 1)
        i = min(len(arr) - 2, int(math.floor(t))) if len(arr) > 1 else 0
        f = t - i
        a = arr[i]; b = arr[min(len(arr) - 1, i + 1)]
        return a * (1.0 - f) + b * f
    A, B = [], []
    for k in range(n):
        A.append(interp_arr(p0, k))
        B.append(interp_arr(p1, k))
    # Compute perpendiculars along path from pad (A) to road (B)
    left, right = [], []
    s_acc = [0.0]
    hw = 0.5 * float(width)
    A_world, B_world = [], []
    for k in range(n):
        ax, az = float(A[k][0]), float(A[k][1])
        bx, bz = float(B[k][0]), float(B[k][1])
        dx, dz = bx - ax, bz - az
        dl = math.hypot(dx, dz) or 1.0
        # Tangent along A->B; lateral perpendicular
        px, pz = -dz / dl, dx / dl
        # Distance:
        if k > 0:
            s_acc.append(s_acc[-1] + dl)
        ga = float(sample_road_or_ground_y_safe(scene.fsb, ax, az)) + 0.026
        # Lower toward road level at B
        try:
            asph_b = float(scene.fsb.surface_y(bx, bz, mode="road"))
            gb = 0.5 * (asph_b + float(scene.fsb.hgt_at(bx, bz))) + 0.018
        except Exception:
            gb = float(sample_road_or_ground_y_safe(scene.fsb, bx, bz)) + 0.018
        A_world.append((ax, ga, az))
        B_world.append((bx, gb, bz))
        left.append((ax + px * hw, ga, az + pz * hw))
        right.append((ax - px * hw, ga, az - pz * hw))
        left[k] = (ax + px * hw, ga, az + pz * hw)
        right[k] = (ax - px * hw, ga, az - pz * hw)

    # Emit driveway surface quads subdivided laterally into 3 columns following terrain
    n_lat = 3
    inv_uv = 1.0 / float(scene.mesh.uv_meters)
    for k in range(n - 1):
        ax, az = A[k]; bx, bz = B[k]
        ax2, az2 = A[k + 1]; bx2, bz2 = B[k + 1]
        dx, dz = bx - ax, bz - az
        dl = math.hypot(dx, dz) or 1.0
        px, pz = -dz / dl, dx / dl
        dl2 = math.hypot(bx2 - ax2, bz2 - az2) or 1.0
        px2, pz2 = -(bz2 - az2) / dl2, (bx2 - ax2) / dl2
        for j in range(n_lat):
            f0 = -hw + width * j / n_lat
            f1 = -hw + width * (j + 1) / n_lat
            p00 = (ax + px * f0, az + pz * f0)
            p01 = (ax + px * f1, az + pz * f1)
            p10 = (ax2 + px2 * f0, az2 + pz2 * f0)
            p11 = (ax2 + px2 * f1, az2 + pz2 * f1)
            q00 = (p00[0], float(sample_road_or_ground_y_safe(scene.fsb, p00[0], p00[1])) + 0.024, p00[1])
            q01 = (p01[0], float(sample_road_or_ground_y_safe(scene.fsb, p01[0], p01[1])) + 0.024, p01[1])
            q10 = (p10[0], float(sample_road_or_ground_y_safe(scene.fsb, p10[0], p10[1])) + 0.024, p10[1])
            q11 = (p11[0], float(sample_road_or_ground_y_safe(scene.fsb, p11[0], p11[1])) + 0.024, p11[1])
            l00 = scene.to_local(*q00); l01 = scene.to_local(*q01)
            l10 = scene.to_local(*q10); l11 = scene.to_local(*q11)
            e1x, e1y = l10[0] - l00[0], l10[1] - l00[1]
            e2x, e2y = l01[0] - l00[0], l01[1] - l00[1]
            uvs = [
                (p00[0] * inv_uv, p00[1] * inv_uv), (p01[0] * inv_uv, p01[1] * inv_uv),
                (p11[0] * inv_uv, p11[1] * inv_uv), (p10[0] * inv_uv, p10[1] * inv_uv),
            ]
            if e1x * e2y - e1y * e2x >= 0.0:
                pts = (l00, l01, l11, l10)
            else:
                pts = (l00, l10, l11, l01)
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], mat, uvs=uvs, smooth=True)

    # Low curb-cut Absenkung edge kerbs on both lateral sides (flush ~4cm)
    for side in (-1.0, 1.0):
        edge_top_a, edge_top_b = [], []
        edge_bot_a, edge_bot_b = [], []
        nrm = []
        for k in range(n):
            ax, az = float(A[k][0]), float(A[k][1])
            bx, bz = float(B[k][0]), float(B[k][1])
            dx, dz = bx - ax, bz - az
            dl = math.hypot(dx, dz) or 1.0
            px, pz = (-dz / dl) * side, (dx / dl) * side
            ex, ez = ax + px * (hw + 0.08), az + pz * (hw + 0.08)
            ex2, ez2 = bx + px * (hw + 0.08), bz + pz * (hw + 0.08)
            gy_e = float(sample_road_or_ground_y_safe(scene.fsb, ex, ez))
            gy_e2 = float(sample_road_or_ground_y_safe(scene.fsb, ex2, ez2))
            edge_top_a.append((ex, gy_e + float(curb_h), ez))
            edge_top_b.append((ex2, gy_e2 + float(curb_h) * 0.5, ez2))
            edge_bot_a.append((ex, gy_e - 0.25, ez))
            edge_bot_b.append((ex2, gy_e2 - 0.25, ez2))
            nrm.append((px, pz))
        mat_c = _curb_material("granite_de")
        _emit_oriented_curb_strip(scene, edge_bot_a, edge_top_a, mat_c, nrm, uv_s=1.0, v_from_z=True)
        _emit_oriented_curb_strip(scene, edge_bot_b, edge_top_b, mat_c, nrm, uv_s=1.0, v_from_z=True)

    # Register flush parking/annual telemetry if scene has parking_surfaces
    all_x = [float(p[0][0]) for p in [A, B]] + [float(p[-1][0]) for p in [A, B]]
    xs = [float(A[k][0]) for k in range(n)] + [float(B[k][0]) for k in range(n)]
    zs = [float(A[k][1]) for k in range(n)] + [float(B[k][1]) for k in range(n)]
    if hasattr(scene, "parking_surfaces"):
        scene.parking_surfaces.append({
            "uaabb": [min(xs), max(xs), min(zs), max(zs)],
            "max_above_fsb_m": 0.026,
            "bays": 0,
            "samples": [],
        })
    return {"name": name, "width": float(width), "max_above_fsb_m": 0.026}


def add_roundabout(
    scene,
    center_xz,
    outer_r,
    apron_w=2.4,
    inner_curb_h=0.15,
    island_height=0.95,
    island_style="mound_shrubs",
    segs=48,
    tree_species=None,
):
    """
    Build a realistic German roundabout (Kreisel):
      - Gently sloped concentric granite cobble truck apron
      - Low 15 cm beveled inner curb (NEVER a 65 cm fortress wall)
      - Gently domed central grass/shrub island with buried skirt
      - Optional native tree instance registration (never baked)
    """
    cx, cz = float(center_xz[0]), float(center_xz[1])
    outer_r = float(outer_r)
    apron_w = float(apron_w)
    inner_r = max(1.8, outer_r - apron_w)
    inner_curb_h = min(float(inner_curb_h), 0.18)  # hard cap at low 18 cm curb
    island_height = float(island_height)

    # Ground elevation reference around roundabout road ring
    ref_ys = []
    for k in range(12):
        ang = math.tau * k / 12.0
        rx = cx + math.cos(ang) * (outer_r - 0.5)
        rz = cz + math.sin(ang) * (outer_r - 0.5)
        ref_ys.append(sample_road_or_ground_y_safe(scene.fsb, rx, rz))
    base_y = float(min(ref_ys))
    center_y = float(sample_road_or_ground_y_safe(scene.fsb, cx, cz))
    # Clamp center elevation within +-0.06m of ring base for clean apron
    island_base_y = max(base_y, min(center_y, base_y + 0.06))

    # 1) Outer truck apron annulus (granite cobble), slightly raised inward: +0.025 -> +0.045
    apron_mat = "cobble_cool_de"
    r_apron_in = inner_r
    r_apron_out = outer_r
    apron_in_ring = []
    apron_out_ring = []
    for i in range(segs):
        ang = math.tau * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        wx_o, wz_o = cx + ca * r_apron_out, cz + sa * r_apron_out
        wx_i, wz_i = cx + ca * r_apron_in, cz + sa * r_apron_in
        # Local road height clamped gently
        y_o = min(sample_road_or_ground_y_safe(scene.fsb, wx_o, wz_o), island_base_y + 0.04)
        y_i = island_base_y + 0.045
        apron_out_ring.append((wx_o, y_o + 0.012, wz_o))
        apron_in_ring.append((wx_i, y_i, wz_i))

    inv_uv = 1.0 / scene.mesh.uv_meters
    for i in range(segs):
        jn = (i + 1) % segs
        p0 = scene.to_local(*apron_out_ring[i])
        p1 = scene.to_local(*apron_out_ring[jn])
        p2 = scene.to_local(*apron_in_ring[jn])
        p3 = scene.to_local(*apron_in_ring[i])
        u0 = (math.tau * r_apron_out * i / segs) * inv_uv
        u1 = (math.tau * r_apron_out * (i + 1) / segs) * inv_uv
        v_span = (r_apron_out - r_apron_in) * inv_uv
        # Ensure upward normal
        e1 = (p1[0] - p0[0], p1[1] - p0[1])
        e2 = (p3[0] - p0[0], p3[1] - p0[1])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
            idxs = [scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
            uvs = [(u0, 0.0), (u1, 0.0), (u1, v_span), (u0, v_span)]
        else:
            idxs = [scene.mesh.add_vert(*p) for p in (p0, p3, p2, p1)]
            uvs = [(u0, 0.0), (u0, v_span), (u1, v_span), (u1, 0.0)]
        scene.mesh.add_face(idxs, apron_mat, uvs=uvs, smooth=True)

    # 2) Low beveled inner curb (15 cm angled granite ring, buried skirt -0.25 m)
    curb_w = 0.22
    bevel_w = 0.08
    y_apron_edge = island_base_y + 0.045
    y_curb_top = island_base_y + inner_curb_h
    r_curb_out = r_apron_in
    r_curb_mid = r_apron_in - bevel_w
    r_curb_in = r_apron_in - curb_w
    r_curb_bot = r_curb_in - 0.05
    y_skirt = y_apron_edge - 0.26

    rings = [
        (r_curb_out, y_apron_edge - 0.005),       # ring 0: outer foot
        (r_curb_out, y_curb_top),                 # ring 1: outer top edge
        (r_curb_mid, y_curb_top),                 # ring 2: beveled inner top
        (r_curb_in, y_apron_edge - 0.01),         # ring 3: inner foot (buried into island)
    ]
    ring_locals = [[scene.to_local(cx + math.cos(math.tau * i / segs) * r, y, cz + math.sin(math.tau * i / segs) * r) for i in range(segs)] for r, y in rings]

    def _stitch_ring(ra, rb, mat, smooth=False):
        for i in range(segs):
            jn = (i + 1) % segs
            p0, p1 = ra[i], ra[jn]
            p2, p3 = rb[jn], rb[i]
            u0 = (math.tau * r_curb_out * i / segs) * inv_uv
            u1 = (math.tau * r_curb_out * (i + 1) / segs) * inv_uv
            idxs = [scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
            scene.mesh.add_face(idxs, mat, uvs=[(u0, 0.0), (u1, 0.0), (u1, 0.2), (u0, 0.2)], smooth=smooth)

    _stitch_ring(ring_locals[0], ring_locals[1], "granite_de", smooth=False)
    _stitch_ring(ring_locals[1], ring_locals[2], "granite_de", smooth=False)
    _stitch_ring(ring_locals[2], ring_locals[3], "granite_de", smooth=False)

    # 3) Domed central island (concentric smooth rings rising to island_height)
    n_rad = 6
    dome_rings = []
    for k in range(n_rad + 1):
        frac = k / float(n_rad)  # 0 at curb-in, 1 at center
        rr = max(0.05, r_curb_in * (1.0 - frac) + 0.05 * frac)
        # Smooth cosine dome profile
        h_frac = 0.5 * (1.0 + math.cos(math.pi * frac))  # 1 at center, 0 at edge
        h_val = (island_height - inner_curb_h) * h_frac
        yy = (island_base_y + inner_curb_h - 0.02) + h_val
        ring_pts = []
        n_seg_k = segs if k < n_rad else 1
        for i in range(n_seg_k):
            ang = math.tau * i / segs
            ring_pts.append(scene.to_local(cx + math.cos(ang) * rr, yy, cz + math.sin(ang) * rr))
        dome_rings.append(ring_pts)

    island_mat = "grass"
    for k in range(n_rad - 1):
        ra, rb = dome_rings[k], dome_rings[k + 1]
        for i in range(segs):
            jn = (i + 1) % segs
            p0, p1 = ra[i], ra[jn]
            p2, p3 = rb[jn], rb[i]
            # UV planar in meters
            idxs = [scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
            uvs = [
                (p0[0] * inv_uv, p0[1] * inv_uv),
                (p1[0] * inv_uv, p1[1] * inv_uv),
                (p2[0] * inv_uv, p2[1] * inv_uv),
                (p3[0] * inv_uv, p3[1] * inv_uv),
            ]
            # Check upward normal
            e1 = (p1[0] - p0[0], p1[1] - p0[1])
            e2 = (p3[0] - p0[0], p3[1] - p0[1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                scene.mesh.add_face(idxs, island_mat, uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([idxs[0], idxs[3], idxs[2], idxs[1]], island_mat, uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)
    # Top cap triangles
    ra = dome_rings[n_rad - 1]
    top_pt = dome_rings[n_rad][0]
    for i in range(segs):
        jn = (i + 1) % segs
        p0, p1, pc = ra[i], ra[jn], top_pt
        e1 = (p1[0] - p0[0], p1[1] - p0[1])
        e2 = (pc[0] - p0[0], pc[1] - p0[1])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p0, p1, pc)], island_mat, smooth=True)
        else:
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p0, pc, p1)], island_mat, smooth=True)

    # 4) Optional organic shrubs on central mound
    if island_style in ("mound_shrubs", "shrubs", "grass_shrubs") and r_curb_in > 1.4:
        import random
        rng = random.Random(int(abs(cx * 13 + cz * 7)) % 10000)
        # Ring of organic leaf clusters on the mound slope & crown
        n_rings = 2 if r_curb_in < 2.6 else 3
        for ri in range(n_rings):
            frac = 0.35 + 0.22 * ri
            if frac >= 0.96:
                frac = 0.92
            rr = r_curb_in * (1.0 - frac)
            h_frac = 0.5 * (1.0 + math.cos(math.pi * frac))
            yy_top = (island_base_y + inner_curb_h) + (island_height - inner_curb_h) * h_frac
            n_pts = max(6, int(math.tau * rr / 0.9))
            for k in range(n_pts):
                ang = math.tau * (k + rng.uniform(-0.2, 0.2)) / n_pts
                px = cx + math.cos(ang) * rr * rng.uniform(0.92, 1.05)
                pz = cz + math.sin(ang) * rr * rng.uniform(0.92, 1.05)
                # Slightly embedded base
                card_r = 0.46 if ri < n_rings - 1 else 0.50
                for _ in range(2):
                    yaw = rng.uniform(0, math.tau)
                    tilt_x = rng.uniform(-0.45, 0.45)
                    tilt_z = rng.uniform(-0.45, 0.45)
                    u_vec = (math.cos(yaw), math.sin(yaw), tilt_z)
                    v_vec = (-math.sin(yaw) * math.cos(tilt_x), math.cos(yaw) * math.cos(tilt_x), 0.85 + tilt_x * 0.2)
                    yc = yy_top + rng.uniform(0.05, 0.35)
                    c_loc = scene.to_local(px, yc, pz)
                    scene.add_foliage_card(
                        c_loc, u_vec, v_vec, card_r, card_r,
                        mat_name="BotanicalLeafMaskDE" if ri % 2 == 0 else "BotanicalLeafDarkDE",
                    )

    # Optional native tree at center (never baked into GLB)
    if tree_species:
        scene.register_tree(
            f"{scene.name}_roundabout_tree",
            cx, cz,
            species=tree_species,
            scale=min(0.95, max(0.55, r_curb_in / 4.2)),
            yaw_deg=round((cx * 17.0) % 360.0, 1),
            y_offset=round((island_base_y + inner_curb_h + island_height - 0.06) - scene.anchor_y, 2),
        )

    scene.roundabouts.append({
        "center_xz": [round(cx, 2), round(cz, 2)],
        "outer_r": round(outer_r, 2),
        "inner_r": round(inner_r, 2),
        "inner_curb_h": round(inner_curb_h, 3),
        "island_height": round(island_height, 2),
    })
    return {"center_xz": (cx, cz), "outer_r": outer_r, "inner_r": inner_r, "base_y": island_base_y}


# ==============================================================================
# Parking Bay (clamped strictly <= +0.025 m above .fsb; zero wheel sink!)
# ==============================================================================

def add_parking_bay(
    scene,
    pts_xz,
    bays=5,
    angle_deg=0,
    surface="cobble_cool_de",
    with_cars=False,
    depth=5.2,
    car_colors=None,
):
    """
    Add a parking bay / angled parking apron clamped strictly <= +0.025 m above
    the live FSB ground surface so wheel sink == 0.

    `pts_xz` accepts:
      - 4 world (x, z) corners (any convex quad/oriented rectangle), OR
      - 2 world (x, z) points `[p0, p1]` defining a curb-side baseline of length L,
        extending `depth` meters to the right of p0->p1.

    `angle_deg`: 0 (parallel), 45 (angled), or 90 (perpendicular bays).
    """
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        raise ValueError("pts_xz must contain at least 2 points")

    if len(pts) == 2:
        p0, p1 = pts[0], pts[1]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        ux, uz = dx / L, dz / L
        # Right normal in XZ plane (pointing south for eastward baseline)
        rx, rz = -uz, ux
        corners = [
            p0,
            p1,
            (p1[0] + rx * float(depth), p1[1] + rz * float(depth)),
            (p0[0] + rx * float(depth), p0[1] + rz * float(depth)),
        ]
        long_axis = 0
    else:
        corners = pts[:4]
        # Determine longest edge as primary axis
        e_len = [
            (math.hypot(corners[(i + 1) % 4][0] - corners[i][0], corners[(i + 1) % 4][1] - corners[i][1]), i)
            for i in range(4)
        ]
        e_len.sort(reverse=True)
        long_axis = e_len[0][1]

    # Determine local axes (u along long axis, v along short axis)
    a0 = corners[long_axis]
    a1 = corners[(long_axis + 1) % 4]
    b0 = corners[(long_axis + 3) % 4]
    L_u = math.hypot(a1[0] - a0[0], a1[1] - a0[1])
    L_v = math.hypot(b0[0] - a0[0], b0[1] - a0[1])
    if L_u < 1e-3 or L_v < 1e-3:
        raise ValueError("Degenerate parking bay rectangle")

    ux, uz = (a1[0] - a0[0]) / L_u, (a1[1] - a0[1]) / L_u
    vx, vz = (b0[0] - a0[0]) / L_v, (b0[1] - a0[1]) / L_v
    origin_x, origin_z = a0

    def uv_to_xz(u, v):
        return (origin_x + ux * u + vx * v, origin_z + uz * u + vz * v)

    # Subdivide into grid and clamp height strictly within [fsb_y - 0.015, fsb_y + 0.025]
    nu = max(4, int(math.ceil(L_u / 2.5)))
    nv = max(2, int(math.ceil(L_v / 2.5)))

    # Compute exact bay surface height at any (wx, wz): <= +0.025 above FSB surface
    def bay_y_at(wx, wz):
        gy = sample_road_or_ground_y_safe(scene.fsb, wx, wz)
        # Smoothly clamp strictly <= +0.025 m above FSB and >= -0.012 m (never sink wheels)
        return gy + 0.020

    grid_pts = []
    for iu in range(nu + 1):
        row = []
        u = L_u * iu / nu
        for iv in range(nv + 1):
            v = L_v * iv / nv
            wx, wz = uv_to_xz(u, v)
            wy = bay_y_at(wx, wz)
            row.append((wx, wy, wz))
        grid_pts.append(row)

    # Emit surface grid with upward normals
    inv_uv = 1.0 / scene.mesh.uv_meters
    for iu in range(nu):
        for iv in range(nv):
            p00 = grid_pts[iu][iv]
            p10 = grid_pts[iu + 1][iv]
            p11 = grid_pts[iu + 1][iv + 1]
            p01 = grid_pts[iu][iv + 1]
            locs = [scene.to_local(*p) for p in (p00, p10, p11, p01)]
            uvs = [
                (p00[0] * inv_uv, p00[2] * inv_uv),
                (p10[0] * inv_uv, p10[2] * inv_uv),
                (p11[0] * inv_uv, p11[2] * inv_uv),
                (p01[0] * inv_uv, p01[2] * inv_uv),
            ]
            e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
            e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in locs], surface, uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*locs[k]) for k in (0, 3, 2, 1)], surface, uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)

    # Painted crisp white stall stripes on top (+0.006 m above bay surface)
    bays = max(1, int(bays))
    stripe_w = 0.10
    stripe_lift = 0.007

    def emit_stripe(u0, v0, u1, v1):
        wx0, wz0 = uv_to_xz(u0, v0)
        wx1, wz1 = uv_to_xz(u1, v1)
        y0 = bay_y_at(wx0, wz0) + stripe_lift
        y1 = bay_y_at(wx1, wz1) + stripe_lift
        l0 = scene.to_local(wx0, y0, wz0)
        l1 = scene.to_local(wx1, y1, wz1)
        # Build quad with thickness stripe_w perpendicular
        du = u1 - u0
        dv = v1 - v0
        dl = math.hypot(du, dv)
        if dl < 1e-4:
            return
        pu, pv = -dv / dl * (stripe_w * 0.5), du / dl * (stripe_w * 0.5)
        c_uv = [((u0 - pu), (v0 - pv)), ((u1 - pu), (v1 - pv)), ((u1 + pu), (v1 + pv)), ((u0 + pu), (v0 + pv))]
        ql = []
        for (uq, vq) in c_uv:
            wx, wz = uv_to_xz(uq, vq)
            y = bay_y_at(wx, wz) + stripe_lift
            ql.append(scene.to_local(wx, y, wz))
        e1 = (ql[1][0] - ql[0][0], ql[1][1] - ql[0][1])
        e2 = (ql[3][0] - ql[0][0], ql[3][1] - ql[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            ql = [ql[0], ql[3], ql[2], ql[1]]
        idxs = [scene.mesh.add_vert(*p) for p in ql]
        scene.mesh.add_face(idxs, "WhiteStripeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

    bay_len = L_u / bays
    for b in range(bays + 1):
        u_div = min(L_u, max(0.0, b * bay_len))
        # Divider line perpendicular to long axis (along v)
        emit_stripe(u_div, 0.08, u_div, L_v - 0.08)
    # Front back line along long axis
    emit_stripe(0.0, 0.06, L_u, 0.06)

    # Parking surface sample grid for verification telemetry
    sample_y_max_err = 0.0
    sample_pts = []
    for iu in range(0, nu + 1, max(1, nu // 4)):
        for iv in range(0, nv + 1, max(1, nv // 2)):
            p = grid_pts[iu][iv]
            gy = sample_road_or_ground_y_safe(scene.fsb, p[0], p[2])
            err = p[1] - gy
            sample_y_max_err = max(sample_y_max_err, err)
            sample_pts.append({"wx": round(p[0], 2), "wz": round(p[2], 2), "y_bay": round(p[1], 3), "y_fsb": round(gy, 3)})

    scene.parking_surfaces.append({
        "uaabb": [round(min(c[0] for c in corners), 2), round(max(c[0] for c in corners), 2),
                  round(min(c[1] for c in corners), 2), round(max(c[1] for c in corners), 2)],
        "max_above_fsb_m": round(sample_y_max_err, 4),
        "bays": bays,
        "samples": sample_pts,
        "y_fn": bay_y_at,
    })

    # Optional parked cars seated flush on the bay surface (ZERO wheel sink)
    if with_cars:
        colors_default = [(192, 195, 198), (34, 38, 44), (134, 36, 34), (36, 68, 122), (212, 208, 196)]
        cols = car_colors or colors_default
        # Car dimensions per style, all ~1.8m wide x 4.4m long
        vehicle_styles = ("sedan", "wagon", "sedan", "van", "wagon")
        base_dir = math.atan2(uz, ux)
        # In local/Blender XZ, vehicle nose points along +X rotated by yaw.
        # Note world Z is south, Blender Y is north (-Z), so world angle atan2(uz, ux) maps to Blender yaw = -atan2(uz, ux)
        for b in range(bays):
            u_mid = (b + 0.5) * bay_len
            v_mid = 0.5 * L_v
            wx, wz = uv_to_xz(u_mid, v_mid)
            wy = bay_y_at(wx, wz)
            style = vehicle_styles[b % len(vehicle_styles)]
            col = cols[b % len(cols)]
            if int(angle_deg) == 90:
                # Perpendicular parking: car nose points along +v (depth direction)
                yaw_world = math.atan2(vz, vx)
            elif int(angle_deg) == 45:
                # Angled parking: blend u and v directions
                ax = ux * 0.707 + vx * 0.707
                az = uz * 0.707 + vz * 0.707
                yaw_world = math.atan2(az, ax)
            else:
                yaw_world = math.atan2(uz, ux)
            # In Blender Z-up local frame, +X=east=+wx, +Y=north=-wz
            # World direction (dx=cos, dz=sin) -> Blender (dx, -dz)
            yaw_blender_deg = math.degrees(math.atan2(-math.sin(yaw_world), math.cos(yaw_world)))
            scene.add_parked_car((wx, wz), yaw_blender_deg, style=style, color=col, base_y_override=wy)

    return corners


# ==============================================================================
# Crosswalk (Zebra & German Red Cycle Crossing)
# ==============================================================================

def add_crosswalk(scene, p0, p1, width=3.2, style="zebra"):
    """
    Add a crisp German pedestrian zebra crossing OR authentic brick-red cycle
    crossing with white bicycle pictogram lying flush on GM_ASPHALT (+0.018 m).

    p0 -> p1 defines the pedestrian/cyclist walk span across the road.
    `width` is the crossing band width along the traffic direction.
    """
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 0.5:
        raise ValueError("Crosswalk span p0->p1 too short")
    ux, uz = dx / L, dz / L
    # Perpendicular along traffic direction
    vx, vz = -uz, ux
    W = float(width)

    def road_lift(wx, wz):
        # Place flush at +0.018 m above live asphalt
        ry = sample_road_or_ground_y_safe(scene.fsb, wx, wz)
        return ry + 0.018

    def add_flat_quad(xa, za, xb, zb, xc, zc, xd, zd, mat_name, uvs=((0, 0), (1, 0), (1, 1), (0, 1)), lift=0.0):
        w_pts = [(xa, za), (xb, zb), (xc, zc), (xd, zd)]
        l_pts = []
        for (wx, wz) in w_pts:
            y = road_lift(wx, wz) + lift
            l_pts.append(scene.to_local(wx, y, wz))
        # Ensure upward normal
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            l_pts = [l_pts[0], l_pts[3], l_pts[2], l_pts[1]]
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        idxs = [scene.mesh.add_vert(*p) for p in l_pts]
        scene.mesh.add_face(idxs, mat_name, uvs=list(uvs), smooth=False)

    if style == "zebra":
        # Crisp German white stripes parallel to traffic flow (along v), stepped along u
        # Each stripe is 0.50 m wide along road traffic (v), 0.50 m along u, gap 0.50 m along v
        stripe_len_u = 0.55
        stripe_w_v = min(0.50, max(0.30, (W * 0.72) / 4.0))
        gap_v = stripe_w_v * 0.85
        n_stripes = max(3, int((W + gap_v) / (stripe_w_v + gap_v)))
        total_span_v = n_stripes * stripe_w_v + (n_stripes - 1) * gap_v
        start_v = -0.5 * total_span_v
        # Place 2 stripes along walk direction u if road is wide, or 1 continuous row?
        # German zebra (Fussgaengerueberweg): stripes are long across the road (along u) and spaced along v!
        # Correct orientation: stripes run PARALLEL to road (along v, traffic direction), repeated along u (pedestrian walk)?
        # NO: in Germany, zebra stripes are parallel to the ROAD axis (so drivers drive along stripes),
        # arranged side-by-side across the road width (along pedestrian walk direction u)!
        # Wait: drivers drive along v, pedestrians walk along u.
        # Zebra bars are long along v (e.g. 3.5-4.0 m = crossing width W), width 0.5 m along u, gap 0.5 m along u!
        # Let's check total length along u L: if L ~ 7-10 m, stripes across the full crossing width W along v:
        # Each zebra bar: extends from v=-W/2 to v=+W/2 (length W along road traffic), width 0.50 m along u, gap 0.50 m!
        bar_w_u = 0.50
        gap_u = 0.50
        margin_u = max(0.3, (L - 5.0) * 0.2)
        usable_u = L - 2.0 * margin_u
        n_bars = max(3, int(usable_u / (bar_w_u + gap_u)))
        pitch_u = usable_u / n_bars
        for b in range(n_bars):
            u_c = margin_u + (b + 0.5) * pitch_u
            u_a = max(0.02, u_c - bar_w_u * 0.5)
            u_b = min(L - 0.02, u_c + bar_w_u * 0.5)
            v_a, v_b = -W * 0.5, W * 0.5
            pa = (x0 + ux * u_a + vx * v_a, z0 + uz * u_a + vz * v_a)
            pb = (x0 + ux * u_a + vx * v_b, z0 + uz * u_a + vz * v_b)
            pc = (x0 + ux * u_b + vx * v_b, z0 + uz * u_b + vz * v_b)
            pd = (x0 + ux * u_b + vx * v_a, z0 + uz * u_b + vz * v_a)
            add_flat_quad(pa[0], pa[1], pb[0], pb[1], pc[0], pc[1], pd[0], pd[1], "WhiteStripeDE")
    elif style == "cycle_red_bike":
        # Authentic German brick-red cycle crossing with white bicycle pictogram!
        cw_w = min(W, 2.4)
        # Subdivide along u (walk span) so it hugs road elevation smoothly, and along v (traffic width)
        nu = max(3, int(math.ceil(L / 1.5)))
        nv = 2
        for iu in range(nu):
            u_a, u_b = L * iu / nu, L * (iu + 1) / nu
            u0_uv, u1_uv = iu / nu, (iu + 1) / nu
            for iv in range(nv):
                v_a = -cw_w * 0.5 + cw_w * iv / nv
                v_b = -cw_w * 0.5 + cw_w * (iv + 1) / nv
                v0_uv, v1_uv = iv / nv, (iv + 1) / nv
                pa = (x0 + ux * u_a + vx * v_a, z0 + uz * u_a + vz * v_a)
                pb = (x0 + ux * u_a + vx * v_b, z0 + uz * u_a + vz * v_b)
                pc = (x0 + ux * u_b + vx * v_b, z0 + uz * u_b + vz * v_b)
                pd = (x0 + ux * u_b + vx * v_a, z0 + uz * u_b + vz * v_a)
                add_flat_quad(
                    pa[0], pa[1], pb[0], pb[1], pc[0], pc[1], pd[0], pd[1],
                    "CycleCrossingRedDE",
                    uvs=((u0_uv, v0_uv), (u0_uv, v1_uv), (u1_uv, v1_uv), (u1_uv, v0_uv)),
                    lift=0.002,
                )
        # Note: CycleCrossingRedDE texture already contains the white border & bicycle pictogram.
    else:
        raise ValueError(f"Unsupported crosswalk style: {style}")

    return {"p0": (x0, z0), "p1": (x1, z1), "width": W, "style": style}


# ==============================================================================
# Central Median
# ==============================================================================

def add_median(scene, pts_xz, width=1.8, curb_h=0.12, surface="block_warm_de", curb_style="granite_de",
               y_top_override=None, y_road_override=None, width_override=None,
               curb_w=0.18, bevel=0.035, skirt=0.30, record_profile=True):
    """
    Add a smooth continuous raised central traffic median / divider island along `pts_xz`.

    Optional overrides allow an external host median (e.g. Z4) to be cleanly
    encapsulated: `y_top_override` / `y_road_override` are per-station world Y arrays,
    `width_override` is a scalar or per-station total width array (already including
    any overlap into neighbouring GM_ASPHALT), and `curb_w` / `bevel` / `skirt`
    control the beveled BordsteinGranitDE profile.
    """
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        raise ValueError("Median requires at least 2 polyline points")

    if y_top_override is not None or y_road_override is not None:
        arr = np.asarray(pts, dtype=np.float64)
        p_xz = arr[:, :2].copy()
        segd = np.hypot(np.diff(p_xz[:, 0]), np.diff(p_xz[:, 1]))
        s_med = np.concatenate([[0.0], np.cumsum(segd)])
        if y_top_override is None:
            yr = np.asarray(y_road_override, dtype=np.float64)
            y_top = yr + float(curb_h)
        else:
            y_top = np.asarray(y_top_override, dtype=np.float64)
        if y_road_override is None:
            y_road = y_top - float(curb_h)
        else:
            y_road = np.asarray(y_road_override, dtype=np.float64)
        if len(y_top) != len(p_xz) or len(y_road) != len(p_xz):
            raise ValueError("Median override arrays must match pts_xz length")
        prof = {
            "pts_xz": p_xz,
            "s": s_med,
            "y_road": y_road,
            "y_top": y_top,
            "max_curv": 0.0,
            "max_curv_allowed": 0.015,
        }
    else:
        prof = smooth_road_edge_y(scene.fsb, pts, sigma_m=3.5, max_curv=0.015, curb_h=curb_h)

    if record_profile:
        scene.curb_profiles.append({
            "kind": "median",
            "max_curv": prof["max_curv"],
            "max_curv_allowed": prof["max_curv_allowed"],
            "pts_xz": prof["pts_xz"],
            "y_road": prof["y_road"],
            "y_top": prof["y_top"],
        })

    p_xz = prof["pts_xz"]
    normals = _polyline_normals(p_xz)
    n_st = len(p_xz)
    if width_override is not None:
        if np.isscalar(width_override):
            hw_arr = np.full(n_st, 0.5 * float(width_override), dtype=np.float64)
        else:
            wa = np.asarray(width_override, dtype=np.float64)
            if len(wa) != n_st:
                raise ValueError("width_override array must match pts_xz length")
            hw_arr = 0.5 * wa
    else:
        hw_arr = np.full(n_st, 0.5 * float(width), dtype=np.float64)
    y_road = prof["y_road"]
    y_top = prof["y_top"]
    curb_w = float(curb_w)
    skirt = float(skirt)
    bevel = float(bevel)
    cmat = _curb_material(curb_style)
    n_l_out = [(normals[i][0], normals[i][1]) for i in range(n_st)]
    n_r_out = [(-normals[i][0], -normals[i][1]) for i in range(n_st)]

    # Build beveled median: outer riser/skirt -> bevel -> flat granite border -> inner surface
    l_out, l_mid, r_mid, r_out, l_sk, r_sk = [], [], [], [], [], []
    in_l, in_r = [], []
    for i in range(n_st):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz = normals[i]
        yt = float(y_top[i])
        yr = float(y_road[i])
        hw = float(hw_arr[i])
        hw_c = max(hw - bevel, 0.08)
        hw_in = max(hw - curb_w, 0.05)
        l_out.append((wx + nx * hw, yt - max(0.015, bevel * 0.45), wz + nz * hw))
        l_mid.append((wx + nx * hw_c, yt, wz + nz * hw_c))
        in_l.append((wx + nx * hw_in, yt + 0.003, wz + nz * hw_in))
        in_r.append((wx - nx * hw_in, yt + 0.003, wz - nz * hw_in))
        r_mid.append((wx - nx * hw_c, yt, wz - nz * hw_c))
        r_out.append((wx - nx * hw, yt - max(0.015, bevel * 0.45), wz - nz * hw))
        l_sk.append((wx + nx * hw, yr - skirt, wz + nz * hw))
        r_sk.append((wx - nx * hw, yr - skirt, wz - nz * hw))

    # Outer vertical risers/skirts down into the carriageway (metric s, z UVs)
    _emit_oriented_curb_strip(scene, l_sk, l_out, cmat, n_l_out, uv_s=1.0, v_from_z=True)
    _emit_oriented_curb_strip(scene, r_sk, r_out, cmat, n_r_out, uv_s=1.0, v_from_z=True)
    # Beveled granite edges (metric UVs)
    _emit_oriented_curb_strip(scene, l_out, l_mid, cmat, n_l_out, uv_s=1.0, v_from_z=True)
    _emit_oriented_curb_strip(scene, r_mid, r_out, cmat, n_r_out, uv_s=1.0, v_from_z=True)
    # Flat granite border tops between bevel and inner surface (no gaps)
    _emit_oriented_curb_strip(scene, l_mid, in_l, cmat, n_l_out, uv_s=1.0, v_from_z=False)
    _emit_oriented_curb_strip(scene, in_r, r_mid, cmat, n_r_out, uv_s=1.0, v_from_z=False)
    # Inner median surface (warm block or grass), strictly flush with granite border
    _emit_oriented_curb_strip(scene, in_l, in_r, surface, n_l_out, uv_s=2.0, v_from_z=False)

    # End caps (vertical closure at both ends)
    _add_vertical_cap(scene, l_out[0], r_out[0], l_sk[0], r_sk[0],
                      (l_out[0][0] - l_out[1][0], l_out[0][2] - l_out[1][2]), cmat)
    _add_vertical_cap(scene, l_out[-1], r_out[-1], l_sk[-1], r_sk[-1],
                      (l_out[-1][0] - l_out[-2][0], l_out[-1][2] - l_out[-2][2]), cmat)

    prof["pts_xz"] = p_xz
    return prof
