#!/usr/bin/env python3
"""KS-024 -- Herkules / Oktogon / Kaskaden (Tier 1 UNESCO World Heritage, Bad Wilhelmshoehe).

Cycle 3: Broad steep 4-sided stone pyramid with horizontal tuff-stone ashlar stringcourses,
recessed dark arched windows on all 4 faces & carved Baroque cartouches/corner hip reliefs;
compact square carved pedestal; removed stray SE cylinder & extended Oktogon retaining
skirt to -12m; stone-curbed stepped cascade basins with dark reflective shallow water &
foam ONLY at drop lips; crisp Artischockenbecken with carved artichoke sculpture & jets +
separated curved Vexierwassergrotte with shadowed vaulted niches & urn cadence; rich
Besucherzentrum/museum facade & summit paths; residential garden walls & streetlamps;
dense Habichtswald woodland canopy (~105 new native trees, spacing >= 7m) framing West,
North & South slopes while keeping the grand East vista open.

Exports 4 sub-block GLBs (<= 3.45 MiB each) into docs/game_assets/landmarks/ks024_*.glb
and registers all sector entries atomically via ksh/kbk superseding
['kassel_herkules_oktogon_kaskaden'].

All geometry heights (`z_rel`) are meters ABOVE MapScene.anchor_y.
"""

import math
import os
import random
import sys

for p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
):
    if p not in sys.path:
        sys.path.insert(0, p)

import mapkit
from mapkit import MapScene, w2b, b2w, furniture_de
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh

SECTOR_ID = "KS-024"
SDIR = f"/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/{SECTOR_ID}"
ASSETS_DIR = ksh.ASSETS_DIR
ALL_TILES = [[398, 385], [398, 386], [398, 387], [399, 385], [399, 386], [399, 387]]


def to_l(sc, wx, z_rel, wz):
    """World XZ + height relative to anchor_y -> Blender local (lx, ly, lz)."""
    return (float(wx) - sc.anchor_x, sc.anchor_z - float(wz), float(z_rel))


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _norm(a):
    l = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    if l < 1e-9:
        return (0.0, 0.0, 1.0)
    return (a[0] / l, a[1] / l, a[2] / l)


# ---------------------------------------------------------------------------
# Shared material registration & geometry helpers (Blender local = lx E, ly N, lz Up)
# ---------------------------------------------------------------------------
def register_hero_materials(sc):
    mb = sc.mat_bank
    # Oxidized green-patina copper (Farnese Hercules statue) -- richer verdigris contrast
    mb.register_solid_mat("copper_patina", (0.15, 0.44, 0.34), roughness=0.58, metallic=0.48, spec=0.38)
    mb.register_solid_mat("copper_patina_dark", (0.085, 0.28, 0.22), roughness=0.66, metallic=0.42, spec=0.32)
    mb.register_solid_mat("copper_highlight", (0.28, 0.60, 0.47), roughness=0.50, metallic=0.52, spec=0.42)
    mb.register_solid_mat("copper_verdigris_pale", (0.42, 0.73, 0.59), roughness=0.46, metallic=0.55, spec=0.46)
    # Authentic weathered warm Habichtswald volcanic tuffstone palette (linear RGB)
    mb.register_solid_mat("tuffstone_monument", (0.41, 0.29, 0.17), roughness=0.86, metallic=0.0, spec=0.18)
    mb.register_solid_mat("tuffstone_warm", (0.49, 0.35, 0.205), roughness=0.85, metallic=0.0, spec=0.19)
    mb.register_solid_mat("tuffstone_dark", (0.21, 0.155, 0.095), roughness=0.89, metallic=0.0, spec=0.14)
    mb.register_solid_mat("tuffstone_weathered", (0.145, 0.115, 0.075), roughness=0.92, metallic=0.0, spec=0.12)
    mb.register_solid_mat("tuffstone_recess", (0.032, 0.024, 0.015), roughness=0.94, metallic=0.0, spec=0.08)
    mb.register_solid_mat("tuffstone_basin", (0.40, 0.295, 0.18), roughness=0.83, metallic=0.0, spec=0.22)
    mb.register_solid_mat("tuffstone_step", (0.53, 0.395, 0.24), roughness=0.82, metallic=0.0, spec=0.22)
    mb.register_solid_mat("tuffstone_balustrade", (0.57, 0.435, 0.27), roughness=0.80, metallic=0.0, spec=0.23)
    # Cycle 5/6: lift wet-stone albedo & specular contrast so shaded east-facing cascade risers read as wet
    # warm brown-grey rock with crisp sheen even under midday sun (no black faces, zero emissive overflow)
    mb.register_solid_mat("tuffstone_wet", (0.315, 0.265, 0.200), roughness=0.24, metallic=0.08, spec=0.68)
    mb.register_solid_mat("tuffstone_wet_lip", (0.375, 0.315, 0.240), roughness=0.20, metallic=0.10, spec=0.74)
    mb.register_solid_mat("moss_stone", (0.11, 0.16, 0.065), roughness=0.95, metallic=0.0, spec=0.10)
    # High-contrast luminous cascading water & foam (Cycle 6: slightly brighter sky-blue crest & sheen for midday depth)
    mb.register_solid_mat("cascade_water", (0.50, 0.76, 0.91), roughness=0.10, metallic=0.15, spec=0.88)
    mb.register_solid_mat("cascade_foam", (0.75, 0.90, 0.97), roughness=0.20, metallic=0.05, spec=0.80)
    mb.register_solid_mat("cascade_water_shallow", (0.12, 0.25, 0.30), roughness=0.055, metallic=0.28, spec=0.92)
    mb.register_solid_mat("cascade_water_sheen", (0.32, 0.52, 0.64), roughness=0.075, metallic=0.20, spec=0.90)
    mb.register_solid_mat("cascade_shimmer", (0.58, 0.75, 0.84), roughness=0.08, metallic=0.18, spec=0.92)
    mb.register_solid_mat("cascade_foam_bright", (0.86, 0.94, 0.98), roughness=0.28, metallic=0.0, spec=0.68)
    mb.register_solid_mat("basin_water_deep", (0.055, 0.205, 0.245), roughness=0.06, metallic=0.15, spec=0.90)
    # Cycle 5: distinct oxidized bronze / verdigris patina / warm bronze-gold highlight for Neptune statue
    # Cycle 8: lifted bronze & verdigris albedo + crisper specular so the figure separates cleanly
    # from the deeply shadowed tuffstone grotto niches under high midday sun.
    mb.register_solid_mat("neptune_bronze", (0.075, 0.180, 0.160), roughness=0.38, metallic=0.62, spec=0.58)
    mb.register_solid_mat("neptune_bronze_mid", (0.135, 0.310, 0.262), roughness=0.34, metallic=0.60, spec=0.60)
    mb.register_solid_mat("neptune_patina", (0.300, 0.610, 0.512), roughness=0.31, metallic=0.58, spec=0.62)
    mb.register_solid_mat("neptune_gold_highlight", (0.820, 0.665, 0.285), roughness=0.23, metallic=0.80, spec=0.72)
    # Cycle 5: residential front-garden planting beds (stone edge, soil, clipped low shrubs, flowers)
    mb.register_solid_mat("garden_soil", (0.13, 0.095, 0.065), roughness=0.95, metallic=0.0, spec=0.08)
    mb.register_solid_mat("garden_shrub", (0.10, 0.24, 0.085), roughness=0.88, metallic=0.0, spec=0.12)
    mb.register_solid_mat("garden_flower_red", (0.58, 0.14, 0.10), roughness=0.82, metallic=0.0, spec=0.15)
    mb.register_solid_mat("garden_flower_yellow", (0.76, 0.62, 0.16), roughness=0.82, metallic=0.0, spec=0.15)
    # Cycle 7: Bad Wilhelmshoehe villa facade variety — painted timber shutters & black wrought-iron balconettes
    mb.register_solid_mat("timber_shutter_green", (0.035, 0.115, 0.055), roughness=0.78, metallic=0.0, spec=0.24)
    mb.register_solid_mat("timber_shutter_green_trim", (0.062, 0.175, 0.090), roughness=0.74, metallic=0.0, spec=0.26)
    mb.register_solid_mat("timber_shutter_brown", (0.13, 0.065, 0.032), roughness=0.80, metallic=0.0, spec=0.22)
    mb.register_solid_mat("timber_shutter_brown_trim", (0.20, 0.105, 0.052), roughness=0.76, metallic=0.0, spec=0.24)
    mb.register_solid_mat("wrought_iron", (0.025, 0.026, 0.030), roughness=0.42, metallic=0.72, spec=0.55)
    # Terrace bistro, chimneys & signage accents
    mb.register_solid_mat("bistro_umbrella_cream", (0.74, 0.68, 0.55), roughness=0.78, metallic=0.0, spec=0.20)
    mb.register_solid_mat("bistro_umbrella_red", (0.58, 0.22, 0.11), roughness=0.78, metallic=0.0, spec=0.20)
    mb.register_solid_mat("chimney_brick", (0.42, 0.19, 0.13), roughness=0.88, metallic=0.0, spec=0.15)
    mb.register_solid_mat("chimney_cap", (0.30, 0.29, 0.27), roughness=0.85, metallic=0.0, spec=0.18)
    # Pyramid ashlar / carved relief / signage / garden walls
    mb.register_solid_mat("tuffstone_course", (0.36, 0.255, 0.15), roughness=0.87, metallic=0.0, spec=0.17)
    mb.register_solid_mat("tuffstone_cartouche", (0.58, 0.45, 0.27), roughness=0.78, metallic=0.0, spec=0.25)
    mb.register_solid_mat("garden_wall_stone", (0.34, 0.32, 0.29), roughness=0.89, metallic=0.0, spec=0.15)
    mb.register_solid_mat("sign_panel_dark", (0.06, 0.07, 0.08), roughness=0.45, metallic=0.15, spec=0.35)
    mb.register_solid_mat("sign_text_white", (0.86, 0.87, 0.85), roughness=0.38, metallic=0.0, spec=0.30)
    # Visitor center / modern pavilion
    mb.register_solid_mat("sandstone_paver", (0.56, 0.50, 0.41), roughness=0.82, metallic=0.0, spec=0.20)
    mb.register_solid_mat("roof_copper_dark", (0.16, 0.25, 0.21), roughness=0.56, metallic=0.38, spec=0.32)
    mb.register_solid_mat("glass_dark_plaza", (0.10, 0.16, 0.20), roughness=0.16, metallic=0.22, spec=0.72)


def _ccw_local(sc, pts_world_xz):
    loc = [to_l(sc, wx, 0.0, wz) for wx, wz in pts_world_xz]
    area = 0.0
    n = len(loc)
    for i in range(n):
        x0, y0 = loc[i][0], loc[i][1]
        x1, y1 = loc[(i + 1) % n][0], loc[(i + 1) % n][1]
        area += x0 * y1 - x1 * y0
    if area < 0.0:
        pts_world_xz = list(reversed(pts_world_xz))
    return list(pts_world_xz)


def add_poly_prism(sc, pts_world_xz, z0_rel, z1_rel, mat_side, mat_cap=None, uv_scale=6.0, open_top=False, cap_bottom=False):
    pts = _ccw_local(sc, pts_world_xz)
    n = len(pts)
    mat_cap = mat_cap or mat_side
    for i in range(n):
        wx0, wz0 = pts[i]
        wx1, wz1 = pts[(i + 1) % n]
        p0 = to_l(sc, wx0, z0_rel, wz0)
        p1 = to_l(sc, wx1, z0_rel, wz1)
        p2 = to_l(sc, wx1, z1_rel, wz1)
        p3 = to_l(sc, wx0, z1_rel, wz0)
        sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat_side, uv_scale=uv_scale)
    if n == 4:
        vlist = [to_l(sc, wx, z1_rel, wz) for wx, wz in pts]
        if not open_top:
            # Compact single-quad cap (4 verts vs 12-vert triangle fan; visually identical flat cap)
            sc.mesh.add_quad_auto_uv(vlist[0], vlist[1], vlist[2], vlist[3], mat_cap, force_up=True, uv_scale=uv_scale)
        if cap_bottom:
            vlist0 = [to_l(sc, wx, z0_rel, wz) for wx, wz in pts]
            sc.mesh.add_quad_auto_uv(vlist0[3], vlist0[2], vlist0[1], vlist0[0], mat_cap, uv_scale=uv_scale)
    else:
        if not open_top:
            cx = sum(p[0] for p in pts) / n
            cz = sum(p[1] for p in pts) / n
            cl = to_l(sc, cx, z1_rel, cz)
            vlist = [to_l(sc, wx, z1_rel, wz) for wx, wz in pts]
            for i in range(n):
                sc.mesh.add_tri_world(cl, vlist[i], vlist[(i + 1) % n], mat_cap)
        if cap_bottom:
            cx = sum(p[0] for p in pts) / n
            cz = sum(p[1] for p in pts) / n
            cb = to_l(sc, cx, z0_rel, cz)
            vlist = [to_l(sc, wx, z0_rel, wz) for wx, wz in pts]
            for i in range(n):
                sc.mesh.add_tri_world(cb, vlist[(i + 1) % n], vlist[i], mat_cap)
    return pts


def add_oriented_block(sc, cx, cz, yaw_rad, length, width, z0_rel, z1_rel, mat, uv_scale=6.0, skip_top=False, cap_bottom=False):
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    ux, uz = c, s
    vx, vz = -s, c
    hl, hw = 0.5 * length, 0.5 * width
    corners = [
        (cx + hl * ux + hw * vx, cz + hl * uz + hw * vz),
        (cx - hl * ux + hw * vx, cz - hl * uz + hw * vz),
        (cx - hl * ux - hw * vx, cz - hl * uz - hw * vz),
        (cx + hl * ux - hw * vx, cz + hl * uz - hw * vz),
    ]
    return add_poly_prism(sc, corners, z0_rel, z1_rel, mat, mat_cap=mat, uv_scale=uv_scale, open_top=skip_top, cap_bottom=cap_bottom)


def add_box_between(sc, p0_l, p1_l, thickness, depth, mat, roll=0.0):
    x0, y0, z0 = p0_l
    x1, y1, z1 = p1_l
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-4:
        return
    fx, fy, fz = dx / L, dy / L, dz / L
    if abs(fz) < 0.92:
        rx, ry, rz = fy, -fx, 0.0
        rl = math.hypot(rx, ry)
        rx, ry, rz = (rx / rl, ry / rl, rz / rl) if rl > 1e-5 else (1.0, 0.0, 0.0)
    else:
        rx, ry, rz = 1.0, 0.0, 0.0
    ux = ry * fz - rz * fy
    uy = rz * fx - rx * fz
    uz = rx * fy - ry * fx
    cr, sr = math.cos(roll), math.sin(roll)
    ur_x = rx * cr + ux * sr
    ur_y = ry * cr + uy * sr
    ur_z = rz * cr + uz * sr
    rr_x = rx * cr - ux * sr
    rr_y = ry * cr - uy * sr
    rr_z = rz * cr - uz * sr
    ht, hd = 0.5 * thickness, 0.5 * depth

    def corner(base, sr_s, sd_s):
        return (
            base[0] + sr_s * ht * rr_x + sd_s * hd * ur_x,
            base[1] + sr_s * ht * rr_y + sd_s * hd * ur_y,
            base[2] + sr_s * ht * rr_z + sd_s * hd * ur_z,
        )

    a0 = (x0, y0, z0)
    b0 = (x1, y1, z1)
    a = [a0, corner(a0, 1, 1), corner(a0, -1, 1), corner(a0, -1, -1), corner(a0, 1, -1)]
    b = [b0, corner(b0, 1, 1), corner(b0, -1, 1), corner(b0, -1, -1), corner(b0, 1, -1)]
    for i in range(4):
        j = (i + 1) % 4
        sc.mesh.add_quad_auto_uv(a[1 + j], a[1 + i], b[1 + i], b[1 + j], mat)
        sc.mesh.add_tri_world(a[0], a[1 + i], a[1 + j], mat)
        sc.mesh.add_tri_world(b[0], b[1 + j], b[1 + i], mat)


def add_obox(sc, center, u_ax, v_ax, w_ax, hu, hv, hw, mat, uv_scale=4.0, skip_top=False, skip_bottom=False, skip_back=False):
    """Orthonormal oriented box; (u_ax, v_ax, w_ax) right-handed."""
    cx, cy, cz = center

    def pt(su, sv, sw):
        return (
            cx + su * hu * u_ax[0] + sv * hv * v_ax[0] + sw * hw * w_ax[0],
            cy + su * hu * u_ax[1] + sv * hv * v_ax[1] + sw * hw * w_ax[1],
            cz + su * hu * u_ax[2] + sv * hv * v_ax[2] + sw * hw * w_ax[2],
        )

    c000 = pt(-1, -1, -1); c100 = pt(1, -1, -1); c110 = pt(1, 1, -1); c010 = pt(-1, 1, -1)
    c001 = pt(-1, -1, 1);  c101 = pt(1, -1, 1);  c111 = pt(1, 1, 1);  c011 = pt(-1, 1, 1)
    sc.mesh.add_quad_auto_uv(c100, c110, c111, c101, mat, uv_scale=uv_scale)  # +u
    sc.mesh.add_quad_auto_uv(c010, c000, c001, c011, mat, uv_scale=uv_scale)  # -u
    sc.mesh.add_quad_auto_uv(c110, c010, c011, c111, mat, uv_scale=uv_scale)  # +v
    sc.mesh.add_quad_auto_uv(c000, c100, c101, c001, mat, uv_scale=uv_scale)  # -v
    if not skip_top:
        sc.mesh.add_quad_auto_uv(c001, c101, c111, c011, mat, uv_scale=uv_scale)  # +w front
    if not skip_bottom and not skip_back:
        sc.mesh.add_quad_auto_uv(c010, c110, c100, c000, mat, uv_scale=uv_scale)  # -w back (hidden against wall)


def add_ellipsoid(sc, center_l, rx, ry, rz, mat, rings=5, segs=8):
    cx, cy, cz = center_l
    verts = []
    for i in range(rings + 1):
        lat = -math.pi * 0.5 + math.pi * (i / rings)
        cl = math.cos(lat)
        sl = math.sin(lat)
        ring = []
        for j in range(segs):
            lon = 2.0 * math.pi * (j / segs)
            ring.append((cx + rx * cl * math.cos(lon),
                         cy + ry * cl * math.sin(lon),
                         cz + rz * sl))
        verts.append(ring)
    for i in range(rings):
        for j in range(segs):
            jn = (j + 1) % segs
            p00 = verts[i][j]
            p10 = verts[i][jn]
            p11 = verts[i + 1][jn]
            p01 = verts[i + 1][j]
            if i == 0:
                sc.mesh.add_tri_world(p00, p11, p01, mat)
            elif i == rings - 1:
                sc.mesh.add_tri_world(p00, p01, p10, mat)
            else:
                sc.mesh.add_quad_auto_uv(p00, p10, p11, p01, mat, smooth=True)


def add_quad_outward(sc, p0, p1, p2, p3, mat, out_hint_l, uv_scale=6.0, smooth=False, force_up=False):
    """Add a quad guaranteed to face along out_hint_l (CCW outward winding)."""
    n = _cross(_sub(p1, p0), _sub(p3, p0))
    if _dot(n, out_hint_l) < 0.0:
        p1, p3 = p3, p1
    sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, uv_scale=uv_scale, smooth=smooth, force_up=force_up)


def add_tube_loft(sc, nodes, mat, segs=10, smooth=True):
    """Sweep a smooth elliptical cross-section along a 3D spine.
    nodes: list of (center_l, r_depth_x, r_width_y) — r1 along side/cross1, r2 along front/cross2.
    """
    rings = []
    n = len(nodes)
    for i, (c, r1, r2) in enumerate(nodes):
        if i == 0:
            t = _sub(nodes[1][0], nodes[0][0])
        elif i == n - 1:
            t = _sub(nodes[-1][0], nodes[-2][0])
        else:
            t = _sub(nodes[i + 1][0], nodes[i - 1][0])
        t = _norm(t)
        ref = (0.0, 1.0, 0.0) if abs(t[1]) < 0.85 else (1.0, 0.0, 0.0)
        side = _norm(_cross(ref, t))
        front = _norm(_cross(t, side))
        ring = []
        for j in range(segs):
            ang = 2.0 * math.pi * (j / segs)
            ca, sa = math.cos(ang), math.sin(ang)
            ring.append((
                c[0] + r1 * ca * side[0] + r2 * sa * front[0],
                c[1] + r1 * ca * side[1] + r2 * sa * front[1],
                c[2] + r1 * ca * side[2] + r2 * sa * front[2],
            ))
        rings.append(ring)
    for i in range(n - 1):
        for j in range(segs):
            jn = (j + 1) % segs
            sc.mesh.add_quad_auto_uv(rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j], mat, smooth=smooth)
    # End caps
    c0 = nodes[0][0]
    c1 = nodes[-1][0]
    for j in range(segs):
        jn = (j + 1) % segs
        sc.mesh.add_tri_world(c0, rings[0][jn], rings[0][j], mat)
        sc.mesh.add_tri_world(c1, rings[-1][j], rings[-1][jn], mat)


# ---------------------------------------------------------------------------
# Semicircular vaulted archway & carved voussoir helpers
# ---------------------------------------------------------------------------
def _fpt(mid_l, n3, t3, u, z, dn):
    return (
        mid_l[0] + t3[0] * u + n3[0] * dn,
        mid_l[1] + t3[1] * u + n3[1] * dn,
        z,
    )


def add_voussoir_ring(sc, mid_l, n3, t3, u_c, z_s, R, dn0, dn_out, mat, keystone_mat, n_v=9, uv_scale=3.0):
    """Radiating carved stone voussoirs along semicircular arch + proud keystone at crown."""
    seg_ang = math.pi / n_v
    gap = 0.09  # mortar joint shadow gap
    for j in range(n_v):
        th_c = (j + 0.5) * seg_ang
        a0 = th_c - 0.5 * seg_ang * (1.0 - gap)
        a1 = th_c + 0.5 * seg_ang * (1.0 - gap)
        is_key = (j == n_v // 2)
        R_in = R - 0.03
        R_out = R + (0.98 if is_key else 0.58)
        dn1 = dn_out + (0.18 if is_key else 0.0)
        m_use = keystone_mat if is_key else mat

        def P(rad, ang, dn):
            return _fpt(mid_l, n3, t3, u_c + rad * math.cos(ang), z_s + rad * math.sin(ang), dn)

        in_a0 = P(R_in, a0, dn0);  out_a0 = P(R_out, a0, dn0)
        in_a1 = P(R_in, a1, dn0);  out_a1 = P(R_out, a1, dn0)
        in_a0f = P(R_in, a0, dn1); out_a0f = P(R_out, a0, dn1)
        in_a1f = P(R_in, a1, dn1); out_a1f = P(R_out, a1, dn1)

        # Front face (+n outward)
        sc.mesh.add_quad_auto_uv(in_a0f, out_a0f, out_a1f, in_a1f, m_use, uv_scale=uv_scale)
        # Outer radial edge
        sc.mesh.add_quad_auto_uv(out_a0, out_a1, out_a1f, out_a0f, m_use, uv_scale=uv_scale)
        # Inner radial edge (arch soffit trim)
        sc.mesh.add_quad_auto_uv(in_a1, in_a0, in_a0f, in_a1f, m_use, uv_scale=uv_scale)
        # Side edges
        sc.mesh.add_quad_auto_uv(out_a0, out_a0f, in_a0f, in_a0, m_use, uv_scale=uv_scale)
        sc.mesh.add_quad_auto_uv(in_a1, in_a1f, out_a1f, out_a1, m_use, uv_scale=uv_scale)

    # Impost / springer blocks at θ=0 and θ=π
    for sgn in (-1.0, 1.0):
        u_imp = u_c + sgn * (R + 0.08)
        c = _fpt(mid_l, n3, t3, u_imp, z_s - 0.12, 0.5 * (dn0 + dn_out + 0.22))
        add_obox(sc, c, t3, (0.0, 0.0, 1.0), n3,
                 hu=0.42, hv=0.30, hw=0.5 * abs((dn_out + 0.22) - dn0) + 0.14,
                 mat=keystone_mat, uv_scale=uv_scale)


def add_arch_bay(sc, mid_l, n3, t3, u_c, width, z0, z1, z_sill, z_s_spring,
                 recess_depth=1.75, dn_face=0.06, mat_wall="tuffstone_monument",
                 mat_trim="tuffstone_step", mat_recess="tuffstone_recess",
                 mat_voussoir="tuffstone_warm", mat_keystone="tuffstone_balustrade",
                 n_arc=8, n_v=9, grain=None):
    """Build one genuine deep semicircular vaulted arched bay on an octagon facet.
    u_c: tangent offset from facet center; dn=0 is outer wall face plane; +dn protrudes outward.
    """
    R = 0.5 * width
    u_lo, u_hi = u_c - R, u_c + R
    dn_wall = dn_face  # outer face of spandrel/pier masonry

    # 1. Semicircular vaulted intrados (deep shadowed soffit) from dn_face inward to -recess_depth
    pts_out = []
    pts_in = []
    for i in range(n_arc + 1):
        th = math.pi * (i / n_arc)
        uu = u_c + R * math.cos(th)
        zz = z_s_spring + R * math.sin(th)
        pts_out.append(_fpt(mid_l, n3, t3, uu, zz, dn_wall))
        pts_in.append(_fpt(mid_l, n3, t3, uu, zz, -recess_depth))
    for i in range(n_arc):
        # Inward-facing vault ceiling
        sc.mesh.add_quad_auto_uv(pts_out[i], pts_out[i + 1], pts_in[i + 1], pts_in[i],
                                 mat_recess, uv_scale=4.0)

    # 2. Jamb side walls inside the opening (from sill to spring line)
    p_r0 = _fpt(mid_l, n3, t3, u_lo, z_sill, dn_wall)
    p_r1 = _fpt(mid_l, n3, t3, u_lo, z_s_spring, dn_wall)
    p_r2 = _fpt(mid_l, n3, t3, u_lo, z_s_spring, -recess_depth)
    p_r3 = _fpt(mid_l, n3, t3, u_lo, z_sill, -recess_depth)
    sc.mesh.add_quad_auto_uv(p_r0, p_r3, p_r2, p_r1, mat_recess, uv_scale=4.0)

    p_l0 = _fpt(mid_l, n3, t3, u_hi, z_sill, dn_wall)
    p_l1 = _fpt(mid_l, n3, t3, u_hi, z_s_spring, dn_wall)
    p_l2 = _fpt(mid_l, n3, t3, u_hi, z_s_spring, -recess_depth)
    p_l3 = _fpt(mid_l, n3, t3, u_hi, z_sill, -recess_depth)
    sc.mesh.add_quad_auto_uv(p_l0, p_l1, p_l2, p_l3, mat_recess, uv_scale=4.0)

    # 3. Deep dark backing wall at dn = -recess_depth + 0.04 (faces outward +n)
    dn_bk = -recess_depth + 0.04
    b0 = _fpt(mid_l, n3, t3, u_lo - 0.15, z_sill - 0.15, dn_bk)
    b1 = _fpt(mid_l, n3, t3, u_hi + 0.15, z_sill - 0.15, dn_bk)
    b2 = _fpt(mid_l, n3, t3, u_hi + 0.15, z_s_spring + R + 0.15, dn_bk)
    b3 = _fpt(mid_l, n3, t3, u_lo - 0.15, z_s_spring + R + 0.15, dn_bk)
    sc.mesh.add_quad_auto_uv(b0, b1, b2, b3, mat_recess, uv_scale=5.0)

    # Subtle inner deep-gallery mullions/balustrade strip inside recess for depth cue
    if grain is None:
        grain = 0.0
    m_u = u_c + (0.36 if (grain % 2.0) < 1.0 else -0.36)
    add_obox(sc, _fpt(mid_l, n3, t3, m_u, 0.5 * (z_sill + z_s_spring + R * 0.4), dn_bk + 0.14),
             t3, (0.0, 0.0, 1.0), n3, hu=0.14, hv=0.42 * (z_s_spring - z_sill), hw=0.10,
             mat="tuffstone_weathered", uv_scale=3.0)
    add_obox(sc, _fpt(mid_l, n3, t3, u_c, 0.5 * (z_sill + z_s_spring) + 0.10, dn_bk + 0.14),
             t3, (0.0, 0.0, 1.0), n3, hu=R - 0.15, hv=0.11, hw=0.10,
             mat="tuffstone_dark", uv_scale=3.0)

    # 4. Sill masonry panel (below opening down to z0)
    if z_sill > z0 + 0.05:
        s0 = _fpt(mid_l, n3, t3, u_lo, z0, dn_wall)
        s1 = _fpt(mid_l, n3, t3, u_hi, z0, dn_wall)
        s2 = _fpt(mid_l, n3, t3, u_hi, z_sill, dn_wall)
        s3 = _fpt(mid_l, n3, t3, u_lo, z_sill, dn_wall)
        sc.mesh.add_quad_auto_uv(s0, s1, s2, s3, mat_wall, uv_scale=5.0)

    # 5. Semicircular arch spandrel fan above the arch curve up to z1
    for i in range(n_arc):
        th_a = math.pi * (i / n_arc)
        th_b = math.pi * ((i + 1) / n_arc)
        ua = u_c + R * math.cos(th_a)
        ub = u_c + R * math.cos(th_b)
        za = z_s_spring + R * math.sin(th_a)
        zb = z_s_spring + R * math.sin(th_b)
        pa = _fpt(mid_l, n3, t3, ua, za, dn_wall)
        pb = _fpt(mid_l, n3, t3, ub, zb, dn_wall)
        pt_a = _fpt(mid_l, n3, t3, ua, z1, dn_wall)
        pt_b = _fpt(mid_l, n3, t3, ub, z1, dn_wall)
        # Order pb (ub) -> pa (ua) gives +t then +z -> outward +n
        sc.mesh.add_quad_auto_uv(pb, pa, pt_a, pt_b, mat_wall, uv_scale=5.0)

    # 6. Molded projecting sill ledge under opening
    add_obox(sc, _fpt(mid_l, n3, t3, u_c, z_sill - 0.14, dn_wall + 0.18),
             t3, (0.0, 0.0, 1.0), n3, hu=R + 0.34, hv=0.17, hw=0.24,
             mat=mat_trim, uv_scale=4.0)

    # 7. Carved radiating stone voussoir ring + proud keystone
    add_voussoir_ring(sc, mid_l, n3, t3, u_c, z_s_spring, R,
                      dn0=dn_wall - 0.02, dn_out=dn_wall + 0.34,
                      mat=mat_voussoir, keystone_mat=mat_keystone, n_v=n_v)


# ---------------------------------------------------------------------------
# SUB-BLOCK 1: HERKULES MONUMENT -- OKTOGON + PYRAMID + FARNESE HERCULES
# Exact LoD2 apex: 596.63 - 527.08 = 69.55m above anchor_y
# ---------------------------------------------------------------------------
def build_oktogon(sc, base_y):
    cx, cz = -597.0, -7049.5
    # local origin at (-597.0, -7049.5) equals sc_a anchor, so local (0,0) = center

    # Flat octagonal summit plateau plinth (deep buried skirt -12m to +0.85m — zero gaps on slopes!)
    R_plinth = 41.0
    pts_plinth = [
        (cx + R_plinth * math.cos(math.radians(22.5 + 45 * k)),
         cz + R_plinth * math.sin(math.radians(22.5 + 45 * k)))
        for k in range(8)
    ]
    add_poly_prism(sc, pts_plinth, -12.0, 0.85, "tuffstone_dark", mat_cap="sandstone_paver", uv_scale=8.0)

    # Stepped octagonal base plinth (R_okt + 1.35) & lower podium
    R_okt = 35.2
    pts_base = [
        (cx + (R_okt + 1.45) * math.cos(math.radians(22.5 + 45 * k)),
         cz + (R_okt + 1.45) * math.sin(math.radians(22.5 + 45 * k)))
        for k in range(8)
    ]
    add_poly_prism(sc, pts_base, 0.85, 2.15, "tuffstone_dark", mat_cap="tuffstone_step", uv_scale=6.0)
    pts_base2 = [
        (cx + (R_okt + 0.75) * math.cos(math.radians(22.5 + 45 * k)),
         cz + (R_okt + 0.75) * math.sin(math.radians(22.5 + 45 * k)))
        for k in range(8)
    ]
    add_poly_prism(sc, pts_base2, 2.15, 2.65, "tuffstone_warm", mat_cap="tuffstone_step", uv_scale=6.0)

    # Main Oktogon solid core drum inset by 2.25m so exterior arcades have real 2m vaulted depth!
    R_core = R_okt - 2.25
    pts_core = [
        (cx + R_core * math.cos(math.radians(22.5 + 45 * k)),
         cz + R_core * math.sin(math.radians(22.5 + 45 * k)))
        for k in range(8)
    ]
    # Core extends deep buried -12.0m to +31.0m (grounded connected structure for FSB levitation audit)
    add_poly_prism(sc, pts_core, -12.0, 31.0, "tuffstone_monument", mat_cap="tuffstone_monument", uv_scale=6.5)

    # Horizontal baroque cornice bands (extend from core outward past R_okt to seal story gaps)
    # Story heights: ground 2.6..9.6, middle 10.55..18.6, upper 19.55..27.8
    def make_oct_band(r_outer, z0, z1, mat, mat_cap=None):
        pts = [
            (cx + r_outer * math.cos(math.radians(22.5 + 45 * k)),
             cz + r_outer * math.sin(math.radians(22.5 + 45 * k)))
            for k in range(8)
        ]
        add_poly_prism(sc, pts, z0, z1, mat, mat_cap=mat_cap or mat, uv_scale=6.0)

    # Two-story separating cornices (3 molded tiers each: architrave, frieze, overhanging corona)
    for band_base in (9.6, 18.6):
        # Dark weathering shadow fascia right under cornice
        make_oct_band(R_okt - 2.3, band_base - 0.15, band_base + 0.06, "tuffstone_dark")
        # Architrave / lower dentil tier
        make_oct_band(R_okt + 0.22, band_base, band_base + 0.34, "tuffstone_warm")
        # Corbel/dentil dark shadow recess strip
        make_oct_band(R_okt + 0.28, band_base + 0.34, band_base + 0.50, "tuffstone_weathered")
        # Projecting corona cornice
        make_oct_band(R_okt + 0.78, band_base + 0.48, band_base + 0.74, "tuffstone_step")
        # Top fillet / weathering cap back to wall plane
        make_oct_band(R_okt + 0.45, band_base + 0.74, band_base + 0.95, "tuffstone_balustrade")

    # Massive crown cornice at top of 3rd story (27.8..29.4)
    make_oct_band(R_okt - 2.3, 27.75, 28.05, "tuffstone_weathered")
    make_oct_band(R_okt + 0.35, 27.95, 28.42, "tuffstone_warm")
    make_oct_band(R_okt + 0.55, 28.42, 28.68, "tuffstone_dark")
    make_oct_band(R_okt + 1.45, 28.62, 29.08, "tuffstone_step")
    make_oct_band(R_okt + 1.95, 29.02, 29.32, "tuffstone_balustrade")

    # Terrace parapet / stone balustrade ring (+29.3 to +30.7m)
    pts_outer = [
        (cx + (R_okt + 1.85) * math.cos(math.radians(22.5 + 45 * k)),
         cz + (R_okt + 1.85) * math.sin(math.radians(22.5 + 45 * k)))
        for k in range(8)
    ]
    pts_inner = [
        (cx + (R_okt - 0.65) * math.cos(math.radians(22.5 + 45 * k)),
         cz + (R_okt - 0.65) * math.sin(math.radians(22.5 + 45 * k)))
        for k in range(8)
    ]
    for i in range(8):
        j = (i + 1) % 8
        a, b = pts_outer[i], pts_outer[j]
        c_pt, d_pt = pts_inner[j], pts_inner[i]
        p0 = to_l(sc, a[0], 29.3, a[1]); p1 = to_l(sc, b[0], 29.3, b[1])
        p2 = to_l(sc, b[0], 30.7, b[1]); p3 = to_l(sc, a[0], 30.7, a[1])
        sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "tuffstone_balustrade", uv_scale=4.0)
        q0 = to_l(sc, c_pt[0], 29.3, c_pt[1]); q1 = to_l(sc, d_pt[0], 29.3, d_pt[1])
        q2 = to_l(sc, d_pt[0], 30.7, d_pt[1]); q3 = to_l(sc, c_pt[0], 30.7, c_pt[1])
        sc.mesh.add_quad_auto_uv(q0, q1, q2, q3, "tuffstone_balustrade", uv_scale=4.0)
        t0 = p3; t1 = p2
        t2 = to_l(sc, c_pt[0], 30.7, c_pt[1]); t3 = to_l(sc, d_pt[0], 30.7, d_pt[1])
        sc.mesh.add_quad_auto_uv(t0, t1, t2, t3, "tuffstone_balustrade", force_up=True, uv_scale=4.0)

    # --- Octagon facets: true semicircular vaulted arcades + carved voussoirs + Tuscan pilasters ---
    facet_half_w = R_okt * math.sin(math.radians(22.5))
    r_mid = R_okt * math.cos(math.radians(22.5))

    stories = [
        # (z0, z1, z_sill, z_spring, bay_w)
        (2.65, 9.60, 3.25, 5.35, 4.55),
        (10.55, 18.60, 11.25, 13.85, 4.55),
        (19.55, 27.75, 20.25, 22.85, 4.45),
    ]
    bay_fracs = (-0.60, 0.0, 0.60)
    pilaster_fracs = (-0.88, -0.32, 0.32, 0.88)

    for k in range(8):
        ang = math.radians(45.0 * k)
        nx, nz = math.cos(ang), math.sin(ang)
        # Local (lx=East, ly=North): n_l = (nx, -nz), tangent t_l = (-n_l_y, n_l_x) = (nz, nx)
        n_l = (nx, -nz)
        t_l = (nz, nx)
        n3 = (n_l[0], n_l[1], 0.0)
        t3 = (t_l[0], t_l[1], 0.0)
        mid_l = (r_mid * n_l[0], r_mid * n_l[1], 0.0)

        # Corner piers / rusticated quoins sealing octagon corners from core to +0.55 proud
        for c_idx, corner_sign in enumerate((-1.0, 1.0)):
            u_corner = corner_sign * facet_half_w
            c_corner = _fpt(mid_l, n3, t3, u_corner, 0.0, 0.0)
            # Main corner pier body (seals core gap)
            add_obox(sc, (c_corner[0], c_corner[1], 15.2), t3, (0.0, 0.0, 1.0), n3,
                     hu=1.35, hv=12.6, hw=1.60, mat="tuffstone_warm", uv_scale=4.0)
            # Rusticated alternating quoin blocks along full height for strong baroque corner texture
            for qi in range(16):
                qz = 3.0 + qi * 1.55
                p_out = 0.62 if (qi % 2 == 0) else 0.42
                w_q = 1.45 if (qi % 2 == 0) else 1.18
                add_obox(sc, _fpt(mid_l, n3, t3, u_corner, qz, 0.40 + 0.5 * p_out),
                         t3, (0.0, 0.0, 1.0), n3,
                         hu=w_q, hv=0.64, hw=0.5 * p_out + 0.12,
                         mat="tuffstone_step" if (qi % 3 == 0) else "tuffstone_monument",
                         uv_scale=4.0)

        # Rotate through stories & bays
        for s_idx, (z0, z1, z_sill, z_s, bay_w) in enumerate(stories):
            for b_idx, bf in enumerate(bay_fracs):
                u_c = bf * facet_half_w
                grain = float((k * 3 + s_idx * 2 + b_idx) % 5)

                # Grand East portal (k==0, ground story, center bay) facing Große Kaskaden
                if k == 0 and s_idx == 0 and b_idx == 1:
                    # Deep monumental arched portal (width 5.8m -> R=2.9, spring 6.1, arch top 9.0)
                    add_arch_bay(sc, mid_l, n3, t3, u_c, width=5.8,
                                 z0=2.65, z1=9.60, z_sill=0.85, z_s_spring=6.00,
                                 recess_depth=2.40, dn_face=0.14,
                                 mat_wall="tuffstone_warm",
                                 mat_trim="tuffstone_step",
                                 mat_recess="tuffstone_recess",
                                 mat_voussoir="tuffstone_warm",
                                 mat_keystone="tuffstone_balustrade",
                                 n_arc=10, n_v=9, grain=grain)
                    # Flanking monumental portal columns/pilasters
                    for ps in (-1.0, 1.0):
                        u_j = u_c + ps * 3.85
                        add_obox(sc, _fpt(mid_l, n3, t3, u_j, 0.5 * (2.65 + 8.6), 0.45),
                                 t3, (0.0, 0.0, 1.0), n3, hu=0.68, hv=3.05, hw=0.85,
                                 mat="tuffstone_step", uv_scale=4.0)
                        add_obox(sc, _fpt(mid_l, n3, t3, u_j, 8.95, 0.55),
                                 t3, (0.0, 0.0, 1.0), n3, hu=0.82, hv=0.36, hw=1.00,
                                 mat="tuffstone_balustrade", uv_scale=4.0)
                        add_obox(sc, _fpt(mid_l, n3, t3, u_j, 2.65, 0.50),
                                 t3, (0.0, 0.0, 1.0), n3, hu=0.88, hv=0.34, hw=1.05,
                                 mat="tuffstone_balustrade", uv_scale=4.0)
                    # Portal pediment / entablature above arch
                    add_obox(sc, _fpt(mid_l, n3, t3, u_c, 9.95, 0.55),
                             t3, (0.0, 0.0, 1.0), n3, hu=4.65, hv=0.42, hw=0.62,
                             mat="tuffstone_step", uv_scale=4.0)
                    add_obox(sc, _fpt(mid_l, n3, t3, u_c, 10.55, 0.40),
                             t3, (0.0, 0.0, 1.0), n3, hu=4.10, hv=0.25, hw=0.50,
                             mat="tuffstone_warm", uv_scale=4.0)
                else:
                    add_arch_bay(sc, mid_l, n3, t3, u_c, width=bay_w,
                                 z0=z0, z1=z1, z_sill=z_sill, z_s_spring=z_s,
                                 recess_depth=1.75, dn_face=0.06,
                                 mat_wall="tuffstone_monument" if (k % 2 == 0) else "tuffstone_warm",
                                 mat_trim="tuffstone_step",
                                 mat_recess="tuffstone_recess",
                                 mat_voussoir="tuffstone_step" if (s_idx == 2) else "tuffstone_warm",
                                 mat_keystone="tuffstone_balustrade",
                                 n_arc=8, n_v=9, grain=grain)

        # Molded Tuscan/Doric pilasters (4 per facet) with bases, fluted shafts, capitals
        for pf in pilaster_fracs:
            u_p = pf * facet_half_w
            # Continuous masonry pier backing between core and outer face
            add_obox(sc, _fpt(mid_l, n3, t3, u_p, 15.2, -0.85),
                     t3, (0.0, 0.0, 1.0), n3, hu=0.72, hv=12.65, hw=1.45,
                     mat="tuffstone_monument", uv_scale=5.0)
            for s_idx, (z0, z1, _, _, _) in enumerate(stories):
                # Plinth base + torus base
                add_obox(sc, _fpt(mid_l, n3, t3, u_p, z0 + 0.28, 0.38),
                         t3, (0.0, 0.0, 1.0), n3, hu=0.82, hv=0.28, hw=0.98,
                         mat="tuffstone_step", uv_scale=4.0)
                add_obox(sc, _fpt(mid_l, n3, t3, u_p, z0 + 0.68, 0.34),
                         t3, (0.0, 0.0, 1.0), n3, hu=0.74, hv=0.16, hw=0.90,
                         mat="tuffstone_balustrade", uv_scale=4.0)
                # Fluted shaft: central body + 3 vertical flute ribs projecting slightly for crisp fluting rhythm
                sh_z0 = z0 + 0.84
                sh_z1 = z1 - 1.12
                sh_h = 0.5 * (sh_z1 - sh_z0)
                sh_c = 0.5 * (sh_z0 + sh_z1)
                add_obox(sc, _fpt(mid_l, n3, t3, u_p, sh_c, 0.24),
                         t3, (0.0, 0.0, 1.0), n3, hu=0.62, hv=sh_h, hw=0.62,
                         mat="tuffstone_warm", uv_scale=4.0)
                for fl_u in (-0.34, 0.0, 0.34):
                    add_obox(sc, _fpt(mid_l, n3, t3, u_p + fl_u, sh_c, 0.66),
                             t3, (0.0, 0.0, 1.0), n3, hu=0.10, hv=sh_h, hw=0.24,
                             mat="tuffstone_step", uv_scale=4.0)
                # Doric/Tuscan capital: necking astragal + echinus + square abacus
                add_obox(sc, _fpt(mid_l, n3, t3, u_p, z1 - 1.08, 0.34),
                         t3, (0.0, 0.0, 1.0), n3, hu=0.70, hv=0.14, hw=0.80,
                         mat="tuffstone_balustrade", uv_scale=4.0)
                add_obox(sc, _fpt(mid_l, n3, t3, u_p, z1 - 0.76, 0.50),
                         t3, (0.0, 0.0, 1.0), n3, hu=0.78, hv=0.20, hw=0.94,
                         mat="tuffstone_step", uv_scale=4.0)
                add_obox(sc, _fpt(mid_l, n3, t3, u_p, z1 - 0.42, 0.56),
                         t3, (0.0, 0.0, 1.0), n3, hu=0.88, hv=0.18, hw=1.04,
                         mat="tuffstone_balustrade", uv_scale=4.0)

    # Upper terrace floor (+28.0 to +29.4m)
    pts_terrace = [
        (cx + (R_okt - 1.0) * math.cos(math.radians(22.5 + 45 * k)),
         cz + (R_okt - 1.0) * math.sin(math.radians(22.5 + 45 * k)))
        for k in range(8)
    ]
    add_poly_prism(sc, pts_terrace, 28.0, 29.4, "tuffstone_monument", mat_cap="sandstone_paver", uv_scale=5.0)

    # =========================================================================
    # CYCLE 3/5: AUTHENTIC BROAD STEEP 4-SIDED STONE PYRAMID ON EAST ROOF DECK
    # =========================================================================
    # Real Herkules (Wikipedia / Guerniero): the square stele pyramid (26 m shaft)
    # stands on the EAST side of the Oktogon roof deck (Tal-/Kaskadenseite), so it
    # rises directly above the east cornice instead of being hidden behind 23 m of
    # bare terrace.  Shift east by +16 m; keep total apex at 69.55 m rel (= 596.63 ASL,
    # exact LoD2 elevation_max: 70.5 m above the monument foot platform).
    EX_PYR = 16.0
    px, pz = cx + EX_PYR, cz

    def add_sq_block(hw, z0, z1, mat, mat_cap=None, mid_z=None, x_center=None):
        xc = px if x_center is None else x_center
        x0 = xc - hw
        x1 = xc + hw
        z_s = pz - hw
        z_n = pz + hw
        add_poly_prism(sc, [(x0, z_s), (x1, z_s), (x1, z_n), (x0, z_n)],
                       z0, z1, mat, mat_cap=mat_cap or mat, uv_scale=5.5)

    # Stepped square pyramid base podium (broad 26.6m -> 23.9m footprint, inset on east terrace)
    add_sq_block(13.30, 29.35, 30.15, "tuffstone_warm", mat_cap="tuffstone_step")
    add_sq_block(12.60, 30.15, 30.75, "tuffstone_step", mat_cap="tuffstone_step")
    add_sq_block(11.95, 30.75, 31.05, "tuffstone_monument", mat_cap="tuffstone_monument")

    # 4-SIDED SQUARE-PLAN STEEP STONE PYRAMID: 31.05 -> 55.10 m (24.05 m shaft)
    # Broad 22.8 m square base tapering steeply (~71.3 deg) to 6.5 m square crown!
    hw0, hw1 = 11.40, 3.25
    z_p0, z_p1 = 31.05, 55.10
    dv = z_p1 - z_p0
    dh = hw0 - hw1
    slope_len = math.hypot(dh, dv)
    cs_s, ss_s = dv / slope_len, dh / slope_len  # cos/sin of slope from vertical

    # Solid interior pyramid masonry core (grounded deep -16m for zero levitation)
    add_poly_prism(sc, [(px - hw1 * 0.8, pz - hw1 * 0.8), (px + hw1 * 0.8, pz - hw1 * 0.8),
                        (px + hw1 * 0.8, pz + hw1 * 0.8), (px - hw1 * 0.8, pz + hw1 * 0.8)],
                   -16.0, z_p0 + 2.0, "tuffstone_dark", mat_cap="tuffstone_dark", uv_scale=6.0)
    # Internal grounding column from base through apex & pedestal (at shifted pyramid center)
    c_loc = to_l(sc, px, 0.0, pz)
    sc.mesh.add_cylinder_world(c_loc[0], c_loc[1], -16.0, 59.3, 1.15,
                               "tuffstone_monument", segs=12, cap_top=True, cap_bottom=False)

    def hw_at(z):
        return hw0 + (hw1 - hw0) * ((z - z_p0) / dv)

    def face_frame(ang_deg):
        """Return (nx, nz, C_fn, u_ax, v_ax, w_ax) for square pyramid face at world angle ang_deg (0=E,90=S,180=W,270=N)."""
        ang = math.radians(ang_deg)
        nx, nz = math.cos(ang), math.sin(ang)
        n_l = (nx, -nz)
        # Horizontal tangent along face pointing North-ish, making (u, v, w) right-handed
        u_ax = (nz, nx, 0.0)
        w_ax = (n_l[0] * cs_s, n_l[1] * cs_s, ss_s)
        v_ax = (-n_l[0] * ss_s, -n_l[1] * ss_s, cs_s)

        def C_fn(z):
            r = hw_at(z)
            return (px + r * nx - sc.anchor_x, sc.anchor_z - (pz + r * nz), z)

        return nx, nz, C_fn, u_ax, v_ax, w_ax

    def f_pt(C_fn, u_ax, v_ax, w_ax, z, u_s=0.0, v_s=0.0, dn=0.0):
        c = C_fn(z)
        return (
            c[0] + u_s * u_ax[0] + v_s * v_ax[0] + dn * w_ax[0],
            c[1] + u_s * u_ax[1] + v_s * v_ax[1] + dn * w_ax[1],
            c[2] + u_s * u_ax[2] + v_s * v_ax[2] + dn * w_ax[2],
        )

    def face_mortar_strip(C_fn, u_ax, v_ax, w_ax, z, u_s, hu_v, hv_v, dn=0.12, mat="tuffstone_dark"):
        """Cycle 6: physically deep dark mortar-joint / carved ashlar seam rib (0.144 m proud, real raking shadows)."""
        add_obox(sc, f_pt(C_fn, u_ax, v_ax, w_ax, z, u_s=u_s, dn=dn),
                 u_ax, v_ax, w_ax, hu=hu_v, hv=hv_v, hw=0.072, mat=mat, uv_scale=4.0, skip_back=True)

    def face_arch(C_fn, u_ax, v_ax, w_ax, z_s, R, dn=0.10, n_v=7, mat_v="tuffstone_step",
                  mat_key="tuffstone_balustrade"):
        """Carved semicircular radiating voussoir arch & keystone on a tilted pyramid face."""
        for vi in range(n_v):
            th = math.pi * ((vi + 0.5) / n_v)
            is_key = (vi == n_v // 2)
            r_v = R + (0.42 if is_key else 0.22)
            rad_ax = tuple(math.cos(th) * u_ax[j] + math.sin(th) * v_ax[j] for j in range(3))
            tan_ax = tuple(-math.sin(th) * u_ax[j] + math.cos(th) * v_ax[j] for j in range(3))
            pos = f_pt(C_fn, u_ax, v_ax, w_ax, z_s + r_v * math.sin(th),
                       u_s=r_v * math.cos(th), dn=dn + (0.10 if is_key else 0.0))
            add_obox(sc, pos, rad_ax, tan_ax, w_ax,
                     hu=0.42 if is_key else 0.24,
                     hv=0.34 if is_key else 0.23,
                     hw=0.32 if is_key else 0.22,
                     mat=mat_key if is_key else mat_v, uv_scale=3.0, skip_back=True)

    def face_recessed_niche(C_fn, u_ax, v_ax, w_ax, z_sill, z_spring, R, dn_wall=0.26,
                            dn_bk=0.02, n_arc=8, n_v=7,
                            mat_spandrel="tuffstone_warm", mat_trim="tuffstone_step",
                            mat_v="tuffstone_step", mat_key="tuffstone_balustrade"):
        """True deep semicircular vaulted arched niche recessed 0.26m into proud spandrel masonry."""
        # 1. Dark backing plane on pyramid face
        b0 = f_pt(C_fn, u_ax, v_ax, w_ax, z_sill - 0.10, u_s=-R - 0.08, dn=dn_bk)
        b1 = f_pt(C_fn, u_ax, v_ax, w_ax, z_sill - 0.10, u_s=R + 0.08, dn=dn_bk)
        b2 = f_pt(C_fn, u_ax, v_ax, w_ax, z_sill - 0.10 + (z_spring + R - z_sill + 0.15),
                  u_s=R + 0.08, dn=dn_bk)
        b3 = f_pt(C_fn, u_ax, v_ax, w_ax, z_sill - 0.10 + (z_spring + R - z_sill + 0.15),
                  u_s=-R - 0.08, dn=dn_bk)
        add_quad_outward(sc, b0, b1, b2, b3, "tuffstone_recess", w_ax, uv_scale=4.0)

        # 2. Curved semicircular vault intrados receding from proud face (dn_wall) to backing
        def arc_pt(th, dn):
            z_a = z_spring + R * math.sin(th)
            return f_pt(C_fn, u_ax, v_ax, w_ax, z_a, u_s=R * math.cos(th), dn=dn)
        for i in range(n_arc):
            ta = math.pi * (i / n_arc)
            tb = math.pi * ((i + 1) / n_arc)
            p_af = arc_pt(ta, dn_wall)
            p_bf = arc_pt(tb, dn_wall)
            p_ab = arc_pt(ta, dn_bk)
            p_bb = arc_pt(tb, dn_bk)
            add_quad_outward(sc, p_af, p_bf, p_bb, p_ab, "tuffstone_weathered", w_ax, uv_scale=4.0)

        # 3. Vertical jamb reveals receding from dn_wall to dn_bk
        for sgn in (-1.0, 1.0):
            uj = sgn * R
            jf_b = f_pt(C_fn, u_ax, v_ax, w_ax, z_sill, u_s=uj, dn=dn_wall)
            jf_t = f_pt(C_fn, u_ax, v_ax, w_ax, z_spring, u_s=uj, dn=dn_wall)
            jb_t = f_pt(C_fn, u_ax, v_ax, w_ax, z_spring, u_s=uj, dn=dn_bk)
            jb_b = f_pt(C_fn, u_ax, v_ax, w_ax, z_sill, u_s=uj, dn=dn_bk)
            hint = tuple(sgn * u_ax[k] for k in range(3))
            add_quad_outward(sc, jf_b, jf_t, jb_t, jb_b, "tuffstone_dark", hint, uv_scale=4.0)

        # 4. Proud carved spandrel masonry frame filling corners around semicircular arch
        sp_w = R + 0.62
        sp_top = z_spring + R + 0.62
        # Left & right rectangular spandrel blocks up to spring line
        for sgn in (-1.0, 1.0):
            u_in = sgn * R
            u_out = sgn * sp_w
            u_corner = 0.5 * (u_in + u_out)
            hw_sp = 0.5 * abs(u_out - u_in)
            z_c = 0.5 * (z_sill + z_spring)
            hv_sp = 0.5 * (z_spring - z_sill)
            c_sp = f_pt(C_fn, u_ax, v_ax, w_ax, z_c, u_s=u_corner, dn=0.5 * (dn_bk + dn_wall))
            add_obox(sc, c_sp, u_ax, v_ax, w_ax, hu=hw_sp, hv=hv_sp,
                     hw=0.5 * (dn_wall - dn_bk), mat=mat_spandrel, uv_scale=4.0, skip_back=True)
        # Corner spandrel fill blocks above spring line flanking arch curve
        for sgn in (-1.0, 1.0):
            u_corner = sgn * (R + 0.42)
            z_c = z_spring + R * 0.52
            c_sp = f_pt(C_fn, u_ax, v_ax, w_ax, z_c, u_s=u_corner, dn=0.5 * (dn_bk + dn_wall))
            add_obox(sc, c_sp, u_ax, v_ax, w_ax, hu=0.24, hv=R * 0.46,
                     hw=0.5 * (dn_wall - dn_bk), mat=mat_spandrel, uv_scale=4.0, skip_back=True)
        # Top horizontal lintel/hood molding over the arch
        c_hood = f_pt(C_fn, u_ax, v_ax, w_ax, sp_top - 0.10, dn=dn_wall + 0.06)
        add_obox(sc, c_hood, u_ax, v_ax, w_ax, hu=sp_w + 0.18, hv=0.20, hw=0.18,
                 mat=mat_trim, uv_scale=4.0, skip_back=True)
        # Molded sill ledge at base of niche
        c_sill = f_pt(C_fn, u_ax, v_ax, w_ax, z_sill - 0.12, dn=dn_wall + 0.06)
        add_obox(sc, c_sill, u_ax, v_ax, w_ax, hu=R + 0.42, hv=0.16, hw=0.26,
                 mat=mat_trim, uv_scale=4.0, skip_back=True)
        # Flanking carved jambs
        for sgn in (-1.0, 1.0):
            c_jp = f_pt(C_fn, u_ax, v_ax, w_ax, 0.5 * (z_sill + z_spring),
                        u_s=sgn * (R + 0.22), dn=dn_wall + 0.04)
            add_obox(sc, c_jp, u_ax, v_ax, w_ax, hu=0.24, hv=0.5 * (z_spring - z_sill) + 0.05,
                     hw=0.14, mat=mat_trim, uv_scale=4.0, skip_back=True)
        # 5. Radiating stone voussoir ring + proud keystone centered on proud frame
        face_arch(C_fn, u_ax, v_ax, w_ax, z_spring, R, dn=dn_wall - 0.02, n_v=n_v,
                  mat_v=mat_v, mat_key=mat_key)

    def face_scrolled_pediment(C_fn, u_ax, v_ax, w_ax, z_ped, w_ped=3.35, h_ped=1.55):
        """Carved Baroque scrolled/segmental pediment with true curved crown & recessed niche."""
        # Base molding cornice (broken entablature)
        add_obox(sc, f_pt(C_fn, u_ax, v_ax, w_ax, z_ped - h_ped * 0.55, dn=0.30),
                 u_ax, v_ax, w_ax, hu=w_ped + 0.42, hv=0.22, hw=0.36,
                 mat="tuffstone_balustrade", uv_scale=4.0)
        # Left/right scrolled volute pedestals
        for sgn in (-1.0, 1.0):
            add_obox(sc, f_pt(C_fn, u_ax, v_ax, w_ax, z_ped + 0.08, u_s=sgn * (w_ped * 0.78), dn=0.26),
                     u_ax, v_ax, w_ax, hu=0.62, hv=h_ped * 0.86, hw=0.34,
                     mat="tuffstone_step", uv_scale=4.0)
            # Carved volute scroll curl
            add_ellipsoid(sc, f_pt(C_fn, u_ax, v_ax, w_ax, z_ped + h_ped * 0.68,
                                   u_s=sgn * (w_ped * 0.84), dn=0.44),
                          0.48, 0.42, 0.46, "tuffstone_cartouche", rings=4, segs=8)
            add_ellipsoid(sc, f_pt(C_fn, u_ax, v_ax, w_ax, z_ped - h_ped * 0.18,
                                   u_s=sgn * (w_ped * 0.96), dn=0.38),
                          0.34, 0.32, 0.34, "tuffstone_balustrade", rings=3, segs=7)
        # Curved segmental arch crown (7 radial voussoirs) rising over pediment niche
        R_p = w_ped * 0.62
        z_ps = z_ped - 0.12
        for vi in range(7):
            th = math.pi * ((vi + 0.5) / 7.0) * 0.92 + 0.04 * math.pi
            is_k = (vi == 3)
            rv = R_p + (0.44 if is_k else 0.22)
            rad_ax = tuple(math.cos(th) * u_ax[j] + math.sin(th) * v_ax[j] for j in range(3))
            tan_ax = tuple(-math.sin(th) * u_ax[j] + math.cos(th) * v_ax[j] for j in range(3))
            pos = f_pt(C_fn, u_ax, v_ax, w_ax, z_ps + rv * math.sin(th),
                       u_s=rv * math.cos(th), dn=0.36 + (0.12 if is_k else 0.0))
            add_obox(sc, pos, rad_ax, tan_ax, w_ax, hu=0.44 if is_k else 0.25,
                     hv=0.32 if is_k else 0.24, hw=0.34 if is_k else 0.24,
                     mat="tuffstone_balustrade" if is_k else "tuffstone_step", uv_scale=3.0, skip_back=True)
        # Spandrel corner wedges under curved crown
        for sgn in (-1.0, 1.0):
            add_obox(sc, f_pt(C_fn, u_ax, v_ax, w_ax, z_ped + 0.78, u_s=sgn * (w_ped * 0.50), dn=0.24),
                     u_ax, v_ax, w_ax, hu=0.48, hv=0.52, hw=0.28,
                     mat="tuffstone_warm", uv_scale=4.0, skip_back=True)
        # Deep recessed arched niche in center of pediment (true vault intrados!)
        face_recessed_niche(C_fn, u_ax, v_ax, w_ax, z_sill=z_ped - 0.72, z_spring=z_ped + 0.28, R=1.18,
                            dn_wall=0.34, dn_bk=0.02, n_arc=8, n_v=7,
                            mat_spandrel="tuffstone_warm", mat_trim="tuffstone_balustrade",
                            mat_v="tuffstone_step", mat_key="tuffstone_cartouche")
        # Central carved crest cartouche above arch
        add_ellipsoid(sc, f_pt(C_fn, u_ax, v_ax, w_ax, z_ped + 1.98, dn=0.42),
                      0.56, 0.46, 0.52, "tuffstone_cartouche", rings=4, segs=8)
        add_obox(sc, f_pt(C_fn, u_ax, v_ax, w_ax, z_ped + 1.48, dn=0.36),
                 u_ax, v_ax, w_ax, hu=0.44, hv=0.36, hw=0.38,
                 mat="tuffstone_balustrade", uv_scale=3.0)


    course_mats = ("tuffstone_warm", "tuffstone_monument", "tuffstone_course", "tuffstone_warm",
                   "tuffstone_monument", "tuffstone_course", "tuffstone_warm", "tuffstone_monument")
    n_courses = 8

    for ang_deg in (0.0, 90.0, 180.0, 270.0):
        nx, nz, C_fn, u_ax, v_ax, w_ax = face_frame(ang_deg)

        # 1. Pyramid faces: Cycle 6 physical proud ashlar masonry blocks with 4.2 cm deep recessed mortar joints!
        # Dark mortar bed behind the proud blocks (shows through 0.04m horizontal & vertical grooves)
        for ci in range(n_courses):
            za = z_p0 + dv * (ci / n_courses)
            zb = z_p0 + dv * ((ci + 1) / n_courses)
            ra, rb = hw_at(za), hw_at(zb)

            def pwc(z, r, sgn):
                tx_w, tz_w = -nz, nx
                wx = px + r * nx + sgn * r * tx_w
                wz = pz + r * nz + sgn * r * tz_w
                return to_l(sc, wx, z, wz)

            p_aL = pwc(za, ra, -1.0); p_aR = pwc(za, ra, 1.0)
            p_bL = pwc(zb, rb, -1.0); p_bR = pwc(zb, rb, 1.0)
            # Base mortar bed quad slightly recessed (dn = -0.012)
            q_aL = f_pt(C_fn, u_ax, v_ax, w_ax, za, u_s=-ra, dn=-0.018)
            q_aR = f_pt(C_fn, u_ax, v_ax, w_ax, za, u_s=ra, dn=-0.018)
            q_bR = f_pt(C_fn, u_ax, v_ax, w_ax, zb, u_s=rb, dn=-0.018)
            q_bL = f_pt(C_fn, u_ax, v_ax, w_ax, zb, u_s=-rb, dn=-0.018)
            add_quad_outward(sc, q_aL, q_aR, q_bR, q_bL, "tuffstone_weathered", w_ax, uv_scale=6.0)
            # 5 proud hand-dressed ashlar blocks per course with running-bond stagger (4.2 cm proud relief -> deep grooves)
            n_blk = 5
            stagger = (0.5 / n_blk) if (ci % 2 == 1) else 0.0
            zc_blk = 0.5 * (za + zb)
            hv_blk = 0.5 * (zb - za) - 0.024  # 0.048 m horizontal bed joint gap
            for bi in range(n_blk):
                f0 = max(0.0, bi / n_blk - stagger)
                f1 = min(1.0, (bi + 1) / n_blk - stagger)
                if f1 - f0 < 0.04:
                    continue
                u0 = -1.0 + 2.0 * f0
                u1 = -1.0 + 2.0 * f1
                uc_f = 0.5 * (u0 + u1)
                hw_u = 0.5 * (u1 - u0) * hw_at(zc_blk) - 0.022  # 0.044 m vertical head joint gap
                dn_b = 0.016 + 0.006 * ((ci * 7 + bi * 3) % 3)   # subtle proud variance 0.032..0.044 m
                bm = course_mats[(ci + (1 if (bi == 0 or bi == n_blk - 1) else 0)) % len(course_mats)]
                if (ci * 5 + bi) % 7 == 0:
                    bm = "tuffstone_step" if (ci % 3 == 0) else "tuffstone_warm"
                add_obox(sc, f_pt(C_fn, u_ax, v_ax, w_ax, zc_blk, u_s=uc_f * hw_at(zc_blk), dn=dn_b),
                         u_ax, v_ax, w_ax, hu=hw_u, hv=hv_blk, hw=0.024,
                         mat=bm, uv_scale=6.0, skip_back=True)

        # 2. Protruding weathered horizontal stone stringcourses between courses
        for ci in range(1, n_courses + 1):
            zb = z_p0 + dv * (ci / n_courses)
            if ci == n_courses:
                continue
            hw_b = hw_at(zb)
            sc_mat = "tuffstone_step" if (ci % 2 == 1) else "tuffstone_course"
            add_obox(sc, f_pt(C_fn, u_ax, v_ax, w_ax, zb, dn=0.09),
                     u_ax, v_ax, w_ax, hu=hw_b - 0.16, hv=0.17, hw=0.15,
                     mat=sc_mat, uv_scale=4.0)
            # Darker mortar shadow fillet under every stringcourse
            add_obox(sc, f_pt(C_fn, u_ax, v_ax, w_ax, zb - 0.36, dn=0.03),
                     u_ax, v_ax, w_ax, hu=hw_b - 0.30, hv=0.10, hw=0.10,
                     mat="tuffstone_dark", uv_scale=4.0)

        # Base weathered plinth stringcourse at z=31.45
        add_obox(sc, f_pt(C_fn, u_ax, v_ax, w_ax, z_p0 + 0.45, dn=0.10),
                 u_ax, v_ax, w_ax, hu=hw0 - 0.18, hv=0.26, hw=0.20,
                 mat="tuffstone_step", uv_scale=4.0)

        # 3. Baroque scrolled pediment with curved segmental crown & deep recessed niche (z ≈ 33.6m)
        z_ped = z_p0 + 2.70
        face_scrolled_pediment(C_fn, u_ax, v_ax, w_ax, z_ped, w_ped=3.35, h_ped=1.55)
        # Cycle 5: subtle dark mortar-joint relief on pediment spandrels, volute joints & cornice seams
        # (spandrel wedge blocks front face at dn = 0.24 + 0.28 = 0.52; volute pedestals at 0.60)
        for sgn in (-1.0, 1.0):
            # horizontal + vertical ashlar mortar joints across each pediment spandrel wing
            for mj_z in (34.14, 34.42, 34.70, 34.94):
                face_mortar_strip(C_fn, u_ax, v_ax, w_ax, mj_z, sgn * 1.66, 0.30, 0.032, dn=0.535)
            for mj_u in (1.42, 1.72, 1.95):
                face_mortar_strip(C_fn, u_ax, v_ax, w_ax, 34.50, sgn * mj_u, 0.032, 0.40, dn=0.535)
        # broken entablature cornice seam line under pediment base (cornice front at dn=0.66)
        face_mortar_strip(C_fn, u_ax, v_ax, w_ax, z_ped - 1.55 * 0.55 - 0.02, 0.0, 4.35, 0.035, dn=0.675)

        # 4. Tier 1 deep recessed semicircular arched niche/window with vaulted soffit (z ≈ 39.85m)
        z_w1 = 39.72
        R_w1 = 1.24
        z_s1 = z_w1 - 0.52
        face_recessed_niche(C_fn, u_ax, v_ax, w_ax, z_sill=z_w1 - 2.30, z_spring=z_s1, R=R_w1,
                            dn_wall=0.28, dn_bk=0.02, n_arc=8, n_v=7,
                            mat_spandrel="tuffstone_monument", mat_trim="tuffstone_step",
                            mat_v="tuffstone_step", mat_key="tuffstone_balustrade")
        # Cycle 5: spandrel ashlar mortar-joint relief flanking tier-1 niche (proud of dn_wall=0.28)
        for sgn in (-1.0, 1.0):
            for mj_z in (z_w1 - 2.05, z_w1 - 1.25, z_w1 - 0.45):
                face_mortar_strip(C_fn, u_ax, v_ax, w_ax, mj_z, sgn * 1.92, 0.24, 0.032, dn=0.30)
            face_mortar_strip(C_fn, u_ax, v_ax, w_ax, z_w1 - 0.95, sgn * 1.92, 0.032, 1.06, dn=0.30)

        # 5. Tier 2 deep recessed arched niche/window (z ≈ 45.70m)
        z_w2 = 45.72
        R_w2 = 0.88
        z_s2 = z_w2 - 0.34
        face_recessed_niche(C_fn, u_ax, v_ax, w_ax, z_sill=z_w2 - 1.65, z_spring=z_s2, R=R_w2,
                            dn_wall=0.25, dn_bk=0.02, n_arc=7, n_v=5,
                            mat_spandrel="tuffstone_course", mat_trim="tuffstone_warm",
                            mat_v="tuffstone_warm", mat_key="tuffstone_balustrade")

        # 6. Upper carved Baroque scrolled cartouche / relief medallion (z ≈ 50.80m)
        z_car = 50.85
        # Outer scrolled frame (4 volute corner curls + crown + base scroll)
        add_obox(sc, f_pt(C_fn, u_ax, v_ax, w_ax, z_car, dn=0.22),
                 u_ax, v_ax, w_ax, hu=1.36, hv=1.26, hw=0.24,
                 mat="tuffstone_cartouche", uv_scale=4.0)
        add_obox(sc, f_pt(C_fn, u_ax, v_ax, w_ax, z_car, dn=0.10),
                 u_ax, v_ax, w_ax, hu=0.84, hv=0.92, hw=0.12,
                 mat="tuffstone_recess", uv_scale=4.0)
        add_obox(sc, f_pt(C_fn, u_ax, v_ax, w_ax, z_car + 1.46, dn=0.30),
                 u_ax, v_ax, w_ax, hu=1.58, hv=0.20, hw=0.30,
                 mat="tuffstone_balustrade", uv_scale=4.0)
        # Cycle 5: dark mortar-joint voussoir / panel seams around the upper cartouche border frame
        # (frame face sits at dn=0.46; inner recess is 0.84 x 0.92, so border band spans 0.84..1.36)
        for sgn in (-1.0, 1.0):
            face_mortar_strip(C_fn, u_ax, v_ax, w_ax, z_car + 1.10, sgn * 0.95, 0.38, 0.034, dn=0.475)  # top/bottom frame band
            face_mortar_strip(C_fn, u_ax, v_ax, w_ax, z_car - 1.10, sgn * 0.95, 0.38, 0.034, dn=0.475)
            face_mortar_strip(C_fn, u_ax, v_ax, w_ax, z_car, sgn * 1.11, 0.22, 0.034, dn=0.475)          # left/right frame band joints
            face_mortar_strip(C_fn, u_ax, v_ax, w_ax, z_car + 0.48, sgn * 1.11, 0.034, 0.22, dn=0.475)
            face_mortar_strip(C_fn, u_ax, v_ax, w_ax, z_car - 0.48, sgn * 1.11, 0.034, 0.22, dn=0.475)
            # radiating scroll joint lines near the 4 volute corner curls
            face_mortar_strip(C_fn, u_ax, v_ax, w_ax, z_car + 0.90, sgn * 1.16, 0.28, 0.034, dn=0.50)
            face_mortar_strip(C_fn, u_ax, v_ax, w_ax, z_car - 0.90, sgn * 1.16, 0.28, 0.034, dn=0.50)
        # crown frieze horizontal joint (proud of crown block front at dn=0.60)
        face_mortar_strip(C_fn, u_ax, v_ax, w_ax, z_car + 1.34, 0.0, 1.46, 0.034, dn=0.615)
        for sgn in (-1.0, 1.0):
            for sz_v in (-0.92, 0.92):
                add_ellipsoid(sc, f_pt(C_fn, u_ax, v_ax, w_ax, z_car + sz_v,
                                       u_s=sgn * 1.18, dn=0.36),
                              0.32, 0.28, 0.32, "tuffstone_cartouche", rings=4, segs=7)
        add_ellipsoid(sc, f_pt(C_fn, u_ax, v_ax, w_ax, z_car, dn=0.38),
                      0.58, 0.46, 0.66, "tuffstone_balustrade", rings=5, segs=9)

        # Top frieze/cornice strip under pyramid cap
        add_obox(sc, f_pt(C_fn, u_ax, v_ax, w_ax, z_p1 - 0.35, dn=0.20),
                 u_ax, v_ax, w_ax, hu=hw1 + 0.12, hv=0.34, hw=0.34,
                 mat="tuffstone_dark", uv_scale=4.0)

    # Corner hip quoins along the 4 pyramid diagonal edges (crisp alternating tuff blocks)
    for ci in range(1, n_courses + 1):
        zb = z_p0 + dv * (ci / n_courses)
        rb = hw_at(zb)
        for sx in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                q_wx = px + sx * rb
                q_wz = pz + sz * rb
                q_mat = "tuffstone_step" if (ci % 2 == 0) else "tuffstone_balustrade"
                add_oriented_block(sc, q_wx, q_wz, math.radians(45.0 * (1 if sx * sz > 0 else -1)),
                                   length=1.05, width=1.05,
                                   z0_rel=zb - 0.72, z1_rel=zb + 0.10,
                                   mat=q_mat, uv_scale=4.0)

    # Stepped square crown cornice at top of pyramid (55.10 -> 55.88m)
    add_sq_block(3.66, 55.10, 55.38, "tuffstone_dark", mat_cap="tuffstone_weathered")
    add_sq_block(4.00, 55.38, 55.66, "tuffstone_step", mat_cap="tuffstone_step")
    add_sq_block(3.74, 55.66, 55.88, "tuffstone_balustrade", mat_cap="tuffstone_balustrade")

    # --- COMPACT CARVED SQUARE STONE PEDESTAL (55.88 .. 60.60m) ---
    add_sq_block(2.82, 55.88, 56.38, "tuffstone_step", mat_cap="tuffstone_step")
    add_sq_block(2.54, 56.38, 56.68, "tuffstone_balustrade", mat_cap="tuffstone_step")
    add_sq_block(2.16, 56.68, 59.22, "tuffstone_warm", mat_cap="tuffstone_warm")
    # Corner pedestal pilasters + recessed dark/bronze inscription tablets on all 4 faces
    for psx in (-1.0, 1.0):
        for psz in (-1.0, 1.0):
            add_oriented_block(sc, px + psx * 2.00, pz + psz * 2.00, 0.0,
                               length=0.52, width=0.52, z0_rel=56.65, z1_rel=59.25,
                               mat="tuffstone_step", uv_scale=3.5)
    for ang_deg in (0.0, 90.0, 180.0, 270.0):
        a = math.radians(ang_deg)
        fx, fz = math.cos(a), math.sin(a)
        add_oriented_block(sc, px + 2.17 * fx, pz + 2.17 * fz, a,
                           length=0.18, width=2.45, z0_rel=57.15, z1_rel=58.95,
                           mat="tuffstone_dark", uv_scale=3.0)
        add_oriented_block(sc, px + 2.30 * fx, pz + 2.30 * fz, a,
                           length=0.10, width=1.95, z0_rel=57.40, z1_rel=58.70,
                           mat="copper_patina_dark", uv_scale=3.0)
    # Pedestal frieze, overhanging cornice & top plinth cap
    add_sq_block(2.38, 59.22, 59.56, "tuffstone_dark", mat_cap="tuffstone_dark")
    add_sq_block(2.74, 59.56, 60.06, "tuffstone_step", mat_cap="tuffstone_step")
    add_sq_block(2.54, 60.06, 60.60, "tuffstone_balustrade", mat_cap="tuffstone_balustrade")

    # Note: stray NW & SE exterior cylinders removed in Cycle 3 for clean authentic octagon+pyramid silhouette.

    # --- SCULPTURAL FARNESE HERCULES STATUE (ped_top = 60.60 -> apex ≈ 69.58m rel = 596.66 ASL) ---
    # Orientation: statue faces EAST (+lx) toward Große Kaskaden; local +ly = North (statue's LEFT / club side)
    ped_top = 60.60

    def SL(dx_east, dy_north, dz_up):
        """Statue local coordinates relative to pedestal center (East, North, Up above ped_top)."""
        return (EX_PYR + dx_east, dy_north, ped_top + dz_up)

    # 1. Feet & planted stance
    add_obox(sc, SL(0.55, -0.86, 0.26), (1, 0, 0), (0, 1, 0), (0, 0, 1),
             hu=0.78, hv=0.42, hw=0.26, mat="copper_patina", uv_scale=2.5)
    add_obox(sc, SL(-0.12, 0.92, 0.26), (1, 0, 0), (0, 1, 0), (0, 0, 1),
             hu=0.76, hv=0.42, hw=0.26, mat="copper_patina_dark", uv_scale=2.5)

    # 2. Muscular legs (smooth lofted anatomy)
    # Left leg (South, ly=-0.85, weight-bearing forward)
    add_tube_loft(sc, [
        (SL(0.20, -0.85, 0.42), 0.42, 0.40),
        (SL(0.18, -0.90, 1.65), 0.56, 0.52),
        (SL(0.26, -0.84, 2.45), 0.44, 0.43),
        (SL(-0.06, -0.72, 3.25), 0.68, 0.63),
        (SL(-0.18, -0.56, 4.05), 0.82, 0.72),
    ], "copper_patina", segs=10)
    # Right leg (North, ly=+0.85, stepped slightly back & bent)
    add_tube_loft(sc, [
        (SL(-0.52, 0.92, 0.42), 0.42, 0.40),
        (SL(-0.56, 0.90, 1.65), 0.54, 0.50),
        (SL(-0.28, 0.84, 2.42), 0.44, 0.43),
        (SL(-0.04, 0.70, 3.25), 0.68, 0.63),
        (SL(-0.16, 0.54, 4.05), 0.80, 0.70),
    ], "copper_patina", segs=10)

    # 3. Pelvis & Heroic V-Taper Torso (narrow waist -> broad chest & shoulders)
    add_tube_loft(sc, [
        (SL(0.00, 0.00, 3.98), 1.04, 1.40),
        (SL(0.05, 0.00, 4.52), 1.04, 1.44),
        (SL(0.12, 0.00, 5.02), 0.86, 1.02),   # tighter athletic waist
        (SL(0.18, 0.00, 5.72), 1.14, 1.52),   # ribcage expansion
        (SL(0.24, 0.00, 6.42), 1.32, 1.98),   # broad chest / V-taper
        (SL(0.12, 0.00, 7.04), 1.16, 2.16),   # heroic shoulder girdle
        (SL(0.20, 0.00, 7.40), 0.68, 0.74),   # trapezius / neck base
    ], "copper_patina", segs=14)
    # Pectoral bulges on chest (+East) with verdigris highlight
    add_ellipsoid(sc, SL(1.14, -0.66, 6.44), 0.38, 0.74, 0.54, "copper_verdigris_pale", rings=4, segs=8)
    add_ellipsoid(sc, SL(1.14, 0.66, 6.44), 0.38, 0.74, 0.54, "copper_verdigris_pale", rings=4, segs=8)
    # Abdominal relief + back lats + deltoids
    add_ellipsoid(sc, SL(0.96, 0.0, 5.45), 0.24, 0.54, 0.56, "copper_patina_dark", rings=4, segs=8)
    add_ellipsoid(sc, SL(-0.80, 0.0, 6.18), 0.42, 1.42, 1.04, "copper_patina_dark", rings=4, segs=8)
    add_ellipsoid(sc, SL(0.10, -1.94, 6.92), 0.82, 0.76, 0.80, "copper_patina", rings=4, segs=8)
    add_ellipsoid(sc, SL(0.10, 1.94, 6.92), 0.82, 0.76, 0.80, "copper_patina", rings=4, segs=8)

    # 4. Bowed Bearded Head + Nemean Lion mane hood
    add_tube_loft(sc, [
        (SL(0.20, 0.00, 7.32), 0.62, 0.64),
        (SL(0.52, -0.06, 7.80), 0.52, 0.54),
        (SL(0.78, -0.14, 8.04), 0.50, 0.52),
    ], "copper_patina", segs=12)
    # Cranium tilted downward toward East
    add_ellipsoid(sc, SL(0.98, -0.16, 8.06), 0.68, 0.62, 0.74, "copper_patina", rings=6, segs=10)
    # Prominent bearded jaw/chin bowed forward & down
    add_ellipsoid(sc, SL(1.20, -0.18, 7.64), 0.54, 0.56, 0.52, "copper_patina_dark", rings=4, segs=8)
    # Curly beard lock texture
    add_ellipsoid(sc, SL(1.36, -0.34, 7.50), 0.32, 0.30, 0.32, "copper_patina", rings=3, segs=7)
    add_ellipsoid(sc, SL(1.36, 0.02, 7.48), 0.32, 0.30, 0.32, "copper_patina", rings=3, segs=7)
    # Bowed brow ridge & nose hint
    add_ellipsoid(sc, SL(1.46, -0.14, 8.14), 0.24, 0.40, 0.22, "copper_verdigris_pale", rings=4, segs=8)
    # Nemean lion pelt hood & curly mane locks over head/shoulders
    add_ellipsoid(sc, SL(0.74, -0.10, 8.56), 0.76, 0.80, 0.42, "copper_patina_dark", rings=4, segs=9)
    add_ellipsoid(sc, SL(0.44, -0.44, 8.36), 0.50, 0.44, 0.50, "copper_verdigris_pale", rings=4, segs=8)
    add_ellipsoid(sc, SL(0.46, 0.24, 8.34), 0.50, 0.46, 0.50, "copper_patina_dark", rings=4, segs=8)
    add_ellipsoid(sc, SL(0.34, 0.74, 7.66), 0.72, 0.74, 0.62, "copper_patina_dark", rings=4, segs=8)
    add_ellipsoid(sc, SL(0.30, 1.24, 7.28), 0.64, 0.68, 0.58, "copper_verdigris_pale", rings=4, segs=8)

    # 5. Statue's LEFT arm (North, +ly) resting down on the great club
    add_tube_loft(sc, [
        (SL(0.10, 1.92, 6.92), 0.72, 0.70),
        (SL(0.46, 2.12, 6.02), 0.62, 0.60),
        (SL(0.74, 2.04, 5.32), 0.52, 0.50),
        (SL(0.78, 1.74, 4.72), 0.46, 0.44),
    ], "copper_patina", segs=10)
    add_ellipsoid(sc, SL(0.80, 1.64, 4.55), 0.44, 0.42, 0.46, "copper_patina_dark", rings=3, segs=7)

    # 6. Statue's RIGHT arm (South, -ly) curved behind back to rest on buttock holding apples
    add_tube_loft(sc, [
        (SL(0.06, -1.92, 6.90), 0.72, 0.70),
        (SL(-0.34, -2.08, 5.90), 0.62, 0.60),
        (SL(-0.64, -1.62, 5.18), 0.54, 0.52),
        (SL(-0.80, -0.68, 4.58), 0.48, 0.46),
    ], "copper_patina", segs=10)
    add_ellipsoid(sc, SL(-0.72, -0.32, 4.34), 0.48, 0.46, 0.44, "copper_highlight", rings=3, segs=7)

    # 7. Giant Club leaning under left arm + draped Nemean lion skin
    add_tube_loft(sc, [
        (SL(0.68, 2.26, 0.0), 0.50, 0.50),
        (SL(0.80, 2.22, 2.40), 0.54, 0.54),
        (SL(0.90, 2.14, 4.90), 0.68, 0.68),
        (SL(0.98, 2.04, 6.45), 0.90, 0.90),
        (SL(1.02, 1.94, 7.18), 0.82, 0.82),
        (SL(1.00, 1.88, 7.55), 0.58, 0.58),
    ], "copper_patina_dark", segs=10)
    # Lion skin drape flowing over club crown & cascading down back
    add_ellipsoid(sc, SL(1.08, 2.08, 6.68), 1.04, 0.94, 0.86, "copper_patina_dark", rings=5, segs=10)
    add_ellipsoid(sc, SL(1.30, 2.16, 5.96), 0.68, 0.64, 0.72, "copper_verdigris_pale", rings=4, segs=8)
    add_ellipsoid(sc, SL(1.40, 2.12, 5.20), 0.58, 0.56, 0.68, "copper_patina_dark", rings=4, segs=8)
    add_ellipsoid(sc, SL(1.30, 2.04, 4.44), 0.46, 0.46, 0.62, "copper_highlight", rings=4, segs=8)
    add_ellipsoid(sc, SL(0.64, 1.36, 7.86), 0.72, 0.76, 0.54, "copper_patina_dark", rings=4, segs=8)
    # Club top knob & lion paw
    add_ellipsoid(sc, SL(0.98, 1.90, 7.64), 0.64, 0.62, 0.48, "copper_verdigris_pale", rings=4, segs=9)

    # --- Winding summit park walkways & stone retaining terrace walls ---
    # Upper octagonal stone promenade ring around plinth (R=41.4..46.0)
    ring_pts_out = [
        (cx + 46.2 * math.cos(math.radians(22.5 + 45 * k)),
         cz + 46.2 * math.sin(math.radians(22.5 + 45 * k)))
        for k in range(8)
    ]
    ring_pts_in = [
        (cx + 41.2 * math.cos(math.radians(22.5 + 45 * k)),
         cz + 41.2 * math.sin(math.radians(22.5 + 45 * k)))
        for k in range(8)
    ]
    for i in range(8):
        j = (i + 1) % 8
        a, b = ring_pts_out[i], ring_pts_out[j]
        c_pt, d_pt = ring_pts_in[j], ring_pts_in[i]
        # Top promenade paving
        p0 = to_l(sc, a[0], 0.95, a[1]); p1 = to_l(sc, b[0], 0.95, b[1])
        p2 = to_l(sc, c_pt[0], 0.95, c_pt[1]); p3 = to_l(sc, d_pt[0], 0.95, d_pt[1])
        sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "cobble_cool_de", force_up=True, uv_scale=4.0)
        # Low rustic stone retaining parapet along outer slope rim (buried -15m — zero gaps on steep drop!)
        a2 = (cx + 47.1 * math.cos(math.radians(22.5 + 45 * k)),
              cz + 47.1 * math.sin(math.radians(22.5 + 45 * k)))
        b2 = (cx + 47.1 * math.cos(math.radians(22.5 + 45 * (k + 1))),
              cz + 47.1 * math.sin(math.radians(22.5 + 45 * (k + 1))))
        # Outer face of low wall (buried deep -15m)
        o0 = to_l(sc, a2[0], -15.0, a2[1]); o1 = to_l(sc, b2[0], -15.0, b2[1])
        o2 = to_l(sc, b2[0], 1.55, b2[1]); o3 = to_l(sc, a2[0], 1.55, a2[1])
        sc.mesh.add_quad_auto_uv(o0, o1, o2, o3, "tuffstone_basin", uv_scale=5.0)
        # Horizontal dressed masonry stringcourse / weathered bevel along outer retaining wall
        for z_band, mat_b in ((-2.4, "tuffstone_course"), (-7.5, "tuffstone_course"), (0.15, "moss_stone")):
            band_a = (cx + 47.35 * math.cos(math.radians(22.5 + 45 * k)),
                      cz + 47.35 * math.sin(math.radians(22.5 + 45 * k)))
            band_b = (cx + 47.35 * math.cos(math.radians(22.5 + 45 * (k + 1))),
                      cz + 47.35 * math.sin(math.radians(22.5 + 45 * (k + 1))))
            q0 = to_l(sc, a2[0], z_band, a2[1]); q1 = to_l(sc, b2[0], z_band, b2[1])
            q2 = to_l(sc, band_b[0], z_band + 0.55, band_b[1]); q3 = to_l(sc, band_a[0], z_band + 0.55, band_a[1])
            sc.mesh.add_quad_auto_uv(q0, q1, q2, q3, mat_b, uv_scale=5.0)
        # Top coping of low wall
        t0 = to_l(sc, a[0], 1.55, a[1]); t1 = to_l(sc, b[0], 1.55, b[1])
        t2 = to_l(sc, b2[0], 1.55, b2[1]); t3 = to_l(sc, a2[0], 1.55, a2[1])
        sc.mesh.add_quad_auto_uv(t0, t1, t2, t3, "tuffstone_step", force_up=True, uv_scale=4.0)
        # Inner face of low wall
        o4 = to_l(sc, a[0], 0.85, a[1]); o5 = to_l(sc, b[0], 0.85, b[1])
        o6 = to_l(sc, b[0], 1.55, b[1]); o7 = to_l(sc, a[0], 1.55, a[1])
        sc.mesh.add_quad_auto_uv(o4, o7, o6, o5, "tuffstone_warm", uv_scale=5.0)

    # Cycle 5: winding park trails are kept on the steep forest flanks; the two summit promenade trails
    # are trimmed into clean, shorter switchback stubs so no buried skirt quad ever twists across the
    # steep south-flank ridge (eliminated the 2 dark triangular skirt spikes seen on C4 left flank).
    summit_trail_1 = [
        (-551.0, -7048.0), (-553.0, -7034.0), (-562.0, -7012.0),
        (-585.0, -6997.0), (-618.0, -6995.0), (-644.0, -7008.0), (-652.0, -7032.0),
    ]
    summit_trail_2 = [
        (-551.0, -7052.0), (-558.0, -7070.0), (-580.0, -7092.0),
        (-610.0, -7099.0), (-640.0, -7090.0), (-652.0, -7066.0),
    ]
    add_terrain_path(sc, summit_trail_1, width=3.4, surface_mat="sandstone_paver",
                     wall_side=1, wall_h=0.95, skirt=10.0, base_y=base_y)
    add_terrain_path(sc, summit_trail_2, width=3.4, surface_mat="sandstone_paver",
                     wall_side=-1, wall_h=0.95, skirt=10.0, base_y=base_y)

    # Upper summit park promenade benches, bollards & railings (safely outside R=48.5 ring)
    for deg in (15, 60, 105, 150, 195, 240, 285, 330):
        ang = math.radians(deg)
        bx = cx + 48.8 * math.cos(ang)
        bz = cz + 48.8 * math.sin(ang)
        if not sc.is_asphalt(bx, bz):
            try:
                y_b0 = sc.ground_y(bx, bz)
                p_b = to_l(sc, bx, y_b0 - 0.3, bz)
                # Rustic stone park bench (2.1m slab on 2 stone legs)
                add_oriented_block(sc, bx, bz, ang + math.pi * 0.5, length=2.1, width=0.62,
                                   z0_rel=y_b0 - base_y + 0.42, z1_rel=y_b0 - base_y + 0.56,
                                   mat="tuffstone_balustrade", uv_scale=4.0)
                for off_b in (-0.82, 0.82):
                    lx_b = bx + off_b * math.cos(ang + math.pi * 0.5)
                    lz_b = bz + off_b * math.sin(ang + math.pi * 0.5)
                    add_oriented_block(sc, lx_b, lz_b, ang + math.pi * 0.5, length=0.36, width=0.60,
                                       z0_rel=y_b0 - base_y - 2.5, z1_rel=y_b0 - base_y + 0.42,
                                       mat="tuffstone_basin", uv_scale=3.0)
            except Exception:
                pass
        # Low carved baluster posts along outer promenade rim every 45 deg
        px = cx + 47.15 * math.cos(math.radians(deg + 22.5))
        pz = cz + 47.15 * math.sin(math.radians(deg + 22.5))
        add_oriented_block(sc, px, pz, math.radians(deg + 22.5), length=0.95, width=0.95,
                           z0_rel=-3.0, z1_rel=2.35, mat="tuffstone_balustrade", uv_scale=4.0)
        add_oriented_block(sc, px, pz, math.radians(deg + 22.5), length=1.18, width=1.18,
                           z0_rel=2.35, z1_rel=2.65, mat="tuffstone_step", uv_scale=4.0)
        add_ellipsoid(sc, to_l(sc, px, 2.92, pz), 0.34, 0.34, 0.34, "tuffstone_step", rings=3, segs=6)

    # East summit flight/steps down toward Artischockenbecken
    y_ostep = sc.ground_y(-556.0, -7049.0) - base_y
    for st_i in range(5):
        add_oriented_block(sc, -556.0 + st_i * 1.1, -7049.0, 0.0,
                           length=1.25, width=9.6,
                           z0_rel=y_ostep - 4.5, z1_rel=y_ostep + 0.85 - st_i * 0.34,
                           mat="tuffstone_step", uv_scale=4.0)


def add_terrain_path(sc, pts_world_xz, width=3.2, surface_mat="sandstone_paver",
                     wall_side=1, wall_h=1.0, skirt=4.5, base_y=0.0, wall_mat="tuffstone_basin"):
    """Terrain-conforming stone park trail ribbon with optional downhill retaining wall."""
    n = len(pts_world_xz)
    if n < 2:
        return
    # Compute left/right edge points along polyline
    left_pts, right_pts, y_list = [], [], []
    for i, (wx, wz) in enumerate(pts_world_xz):
        if i == 0:
            dx, dz = pts_world_xz[1][0] - wx, pts_world_xz[1][1] - wz
        elif i == n - 1:
            dx, dz = wx - pts_world_xz[i - 1][0], wz - pts_world_xz[i - 1][1]
        else:
            dx = pts_world_xz[i + 1][0] - pts_world_xz[i - 1][0]
            dz = pts_world_xz[i + 1][1] - pts_world_xz[i - 1][1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        px, pz = -dz / L, dx / L  # perpendicular in world xz
        hw = 0.5 * width
        left_pts.append((wx + hw * px, wz + hw * pz))
        right_pts.append((wx - hw * px, wz - hw * pz))
        gy = sc.ground_y(wx, wz)
        y_list.append(gy - base_y if base_y > 100.0 else gy)
    m = len(left_pts)
    for i in range(m - 1):
        aL, bL = left_pts[i], left_pts[i + 1]
        aR, bR = right_pts[i], right_pts[i + 1]
        ya, yb = y_list[i], y_list[i + 1]
        # Skip segments crossing asphalt
        midx = 0.5 * (pts_world_xz[i][0] + pts_world_xz[i + 1][0])
        midz = 0.5 * (pts_world_xz[i][1] + pts_world_xz[i + 1][1])
        if sc.is_asphalt(midx, midz):
            continue
        # Top paving quad (terrain conforming)
        p0 = to_l(sc, aL[0], ya + 0.12, aL[1])
        p1 = to_l(sc, bL[0], yb + 0.12, bL[1])
        p2 = to_l(sc, bR[0], yb + 0.12, bR[1])
        p3 = to_l(sc, aR[0], ya + 0.12, aR[1])
        sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, surface_mat, force_up=True, uv_scale=4.0)
        # Buried skirt side walls along both edges so nothing floats on slopes.
        # Cycle 5 fix: pair each edge endpoint with ITS OWN terrain height (bR uses
        # yb, aR uses ya) and orient outward — the old forward-mapped (bR, aR) loop
        # swapped ya/yb between stations and produced twisted diagonal spike triangles.
        for (eA, yA, eB, yB, hint) in (
            (aL, ya, bL, yb, (px, 0.0, -pz)),
            (bR, yb, aR, ya, (-px, 0.0, pz)),
        ):
            q0 = to_l(sc, eA[0], yA - skirt, eA[1])
            q1 = to_l(sc, eB[0], yB - skirt, eB[1])
            q2 = to_l(sc, eB[0], yB + 0.12, eB[1])
            q3 = to_l(sc, eA[0], yA + 0.12, eA[1])
            add_quad_outward(sc, q0, q1, q2, q3, wall_mat, hint, uv_scale=5.0)
    # Low stone retaining wall along one edge, buried deep (-skirt)
    if wall_side != 0 and wall_h > 0.1:
        edge_pts = left_pts if wall_side > 0 else right_pts
        wt = 0.55
        for i in range(m - 1):
            a, b = edge_pts[i], edge_pts[i + 1]
            ya, yb = y_list[i], y_list[i + 1]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz)
            if L < 1e-4:
                continue
            nx, nz = -dz / L * wt, dx / L * wt
            a_in = (a[0] - nx, a[1] - nz); b_in = (b[0] - nx, b[1] - nz)
            a_out = (a[0] + nx, a[1] + nz); b_out = (b[0] + nx, b[1] + nz)
            # Build 4-sided sloping box buried to y - skirt
            # Outer side
            o0 = to_l(sc, a_out[0], ya - skirt, a_out[1])
            o1 = to_l(sc, b_out[0], yb - skirt, b_out[1])
            o2 = to_l(sc, b_out[0], yb + wall_h, b_out[1])
            o3 = to_l(sc, a_out[0], ya + wall_h, a_out[1])
            sc.mesh.add_quad_auto_uv(o0, o1, o2, o3, wall_mat, uv_scale=5.0)
            # Inner side
            i0 = to_l(sc, a_in[0], ya - skirt, a_in[1])
            i1 = to_l(sc, b_in[0], yb - skirt, b_in[1])
            i2 = to_l(sc, b_in[0], yb + wall_h, b_in[1])
            i3 = to_l(sc, a_in[0], ya + wall_h, a_in[1])
            sc.mesh.add_quad_auto_uv(i0, i3, i2, i1, wall_mat, uv_scale=5.0)
            # Top coping
            t0 = to_l(sc, a_in[0], ya + wall_h, a_in[1])
            t1 = to_l(sc, b_in[0], yb + wall_h, b_in[1])
            t2 = to_l(sc, b_out[0], yb + wall_h, b_out[1])
            t3 = to_l(sc, a_out[0], ya + wall_h, a_out[1])
            sc.mesh.add_quad_auto_uv(t0, t1, t2, t3, "tuffstone_step", force_up=True, uv_scale=4.0)


# ---------------------------------------------------------------------------
# SUB-BLOCK 2: GROSSE KASKADEN (smooth sloping cheeks, high-contrast water)
# ---------------------------------------------------------------------------
def add_wall_seg_x(sc, xa, xb, wz0, wz1, ztop_a, ztop_b, zbot, mat_side, mat_cap, uv_scale=5.0):
    """Smooth sloping wall segment along world +x from xa to xb, thickness wz0..wz1, buried to zbot."""
    A0 = to_l(sc, xa, zbot, wz0); T_a0 = to_l(sc, xa, ztop_a, wz0)
    B0 = to_l(sc, xb, zbot, wz0); T_b0 = to_l(sc, xb, ztop_b, wz0)
    A1 = to_l(sc, xa, zbot, wz1); T_a1 = to_l(sc, xa, ztop_a, wz1)
    B1 = to_l(sc, xb, zbot, wz1); T_b1 = to_l(sc, xb, ztop_b, wz1)
    # North face (wz0, outward +Y): (A0, T_a0, T_b0, B0)
    sc.mesh.add_quad_auto_uv(A0, T_a0, T_b0, B0, mat_side, uv_scale=uv_scale)
    # South face (wz1, outward -Y): (A1, B1, T_b1, T_a1)
    sc.mesh.add_quad_auto_uv(A1, B1, T_b1, T_a1, mat_side, uv_scale=uv_scale)
    # Top sloping cap (+Z): (T_a1, T_a0, T_b0, T_b1)
    sc.mesh.add_quad_auto_uv(T_a1, T_a0, T_b0, T_b1, mat_cap, force_up=True, uv_scale=uv_scale)


def add_sloped_rail_x(sc, xa, xb, wz, z_a, z_b, half_h=0.14, half_w=0.28, mat="tuffstone_step", uv_scale=4.0):
    """Sloping stone coping / handrail following terrain along +x at fixed world z."""
    # Build as sloped 4-sided prism with burial skirt -0.35m so no float
    A0 = to_l(sc, xa, z_a - half_h - 0.35, wz - half_w); T_a0 = to_l(sc, xa, z_a + half_h, wz - half_w)
    B0 = to_l(sc, xb, z_b - half_h - 0.35, wz - half_w); T_b0 = to_l(sc, xb, z_b + half_h, wz - half_w)
    A1 = to_l(sc, xa, z_a - half_h - 0.35, wz + half_w); T_a1 = to_l(sc, xa, z_a + half_h, wz + half_w)
    B1 = to_l(sc, xb, z_b - half_h - 0.35, wz + half_w); T_b1 = to_l(sc, xb, z_b + half_h, wz + half_w)
    sc.mesh.add_quad_auto_uv(A0, T_a0, T_b0, B0, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(A1, B1, T_b1, T_a1, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(T_a1, T_a0, T_b0, T_b1, mat, force_up=True, uv_scale=uv_scale)


def add_baluster_x(sc, wx, wz, z_base, height=1.05, mat="tuffstone_balustrade"):
    """Carved vase-shaped stone baluster with cap (compact 5-seg 2-tier profile = crisp & ~60% lighter)."""
    p0 = to_l(sc, wx, z_base, wz)
    sc.mesh.add_cylinder_world(p0[0], p0[1], z_base - 0.25, z_base + height * 0.56, 0.16, mat, segs=5, cap_top=False)
    sc.mesh.add_cylinder_world(p0[0], p0[1], z_base + height * 0.56, z_base + height * 0.86, 0.20, mat, segs=6, cap_top=True)


def build_grosse_kaskaden(sc, base_y):
    zc = -7050.0
    n_flights = 9
    x_top = -522.0
    x_bot = -288.0
    total_dx = x_bot - x_top

    # Pre-sample terrain along cascade centerline to get smooth flight heights
    flight_bounds = []
    for fi in range(n_flights):
        t0 = fi / n_flights
        t1 = (fi + 1) / n_flights
        xa = x_top + total_dx * t0
        xb = x_top + total_dx * t1
        ya = sc.ground_y(xa, zc) - base_y
        yb = sc.ground_y(xb, zc) - base_y
        flight_bounds.append((xa, xb, ya, yb))

    # 1. CONTINUOUS SMOOTH SLOPING OUTER RETAINING CHEEK WALLS & INNER CHANNEL WALLS
    # Sampled every ~4.3m along x from x_top - 1 to x_bot + 2 to follow slope continuously
    n_wall = 54
    xs_wall = [x_top - 1.0 + total_dx * (i / n_wall) for i in range(n_wall + 1)]
    # Terrain height along cascade axis at each station
    y_axis = [sc.ground_y(x, zc) - base_y for x in xs_wall]
    for i in range(n_wall):
        xa, xb = xs_wall[i], xs_wall[i + 1]
        ya, yb = y_axis[i], y_axis[i + 1]
        zbot = min(ya, yb) - 8.0
        for side_sign in (-1.0, 1.0):
            s = side_sign
            # A) Outer continuous sloping retaining cheek wall (z = zc ± 15.6..18.5, thick 2.9m)
            wz_in = zc + s * 15.6
            wz_out = zc + s * 18.5
            z0w, z1w = (wz_in, wz_out) if wz_in < wz_out else (wz_out, wz_in)
            add_wall_seg_x(sc, xa, xb, z0w, z1w, ya + 1.55, yb + 1.55, zbot,
                           "tuffstone_basin", "tuffstone_step", uv_scale=5.0)
            # Outer protruding stone coping lip (proud by 0.22m)
            cop_in = zc + s * 18.35
            cop_out = zc + s * 18.95
            c0, c1 = (cop_in, cop_out) if cop_in < cop_out else (cop_out, cop_in)
            add_sloped_rail_x(sc, xa, xb, 0.5 * (c0 + c1), ya + 1.72, yb + 1.72,
                              half_h=0.14, half_w=0.32, mat="tuffstone_balustrade")
            # Subtle dark wet-moss base band along lower cheek where terrain meets wall
            add_wall_seg_x(sc, xa, xb, z0w - 0.04, z0w + 0.02, ya - 0.25, yb - 0.25, zbot,
                           "moss_stone", "moss_stone")
            # Inner face coping ledge
            add_sloped_rail_x(sc, xa, xb, zc + s * 15.65, ya + 1.62, yb + 1.62,
                              half_h=0.12, half_w=0.25, mat="tuffstone_step")

            # B) Continuous sloping inner cascade balustrade wall (z = zc ± 8.65..9.55)
            wz_i0 = zc + s * 8.65
            wz_i1 = zc + s * 9.55
            b0, b1 = (wz_i0, wz_i1) if wz_i0 < wz_i1 else (wz_i1, wz_i0)
            add_wall_seg_x(sc, xa, xb, b0, b1, ya + 1.28, yb + 1.28, zbot,
                           "tuffstone_basin", "tuffstone_step", uv_scale=5.0)
            # Sloping handrail cap on inner balustrade
            add_sloped_rail_x(sc, xa, xb, 0.5 * (b0 + b1), ya + 1.45, yb + 1.45,
                              half_h=0.14, half_w=0.44, mat="tuffstone_balustrade")
            # Cycle 4: sculpted ashlar pilaster rhythm & mid-height stringcourse molding on cascade-facing
            # inner balustrade face so close-up foreground reads as layered tuffstone masonry (not flat slab)
            if i % 2 == 0:
                ym_seg = 0.5 * (ya + yb)
                pz_in = wz_i0 - s * 0.10
                pz_face = wz_i0 - s * 0.04  # cascade-facing plane of inner balustrade wall
                add_oriented_block(sc, 0.5 * (xa + xb), pz_in, 0.0, length=0.54, width=0.26,
                                   z0_rel=ym_seg - 3.4, z1_rel=ym_seg + 1.22,
                                   mat="tuffstone_step" if ((i // 2) % 2 == 0) else "tuffstone_warm",
                                   uv_scale=4.0)
                # Carved pilaster base & capital collar blocks
                add_oriented_block(sc, 0.5 * (xa + xb), pz_in, 0.0, length=0.66, width=0.32,
                                   z0_rel=ym_seg + 0.90, z1_rel=ym_seg + 1.14,
                                   mat="tuffstone_balustrade", uv_scale=4.0)
                # Cycle 5: bright sun-catching ashlar quoin blocks flanking each pilaster for bounce contrast
                for qb_off in (-0.50, 0.50):
                    add_oriented_block(sc, 0.5 * (xa + xb) + qb_off,
                                       pz_face - s * 0.075, 0.0, length=0.40, width=0.15,
                                       z0_rel=ym_seg - 1.6, z1_rel=ym_seg + 0.82,
                                       mat="tuffstone_balustrade" if ((i // 2) % 2 == 0) else "tuffstone_step",
                                       uv_scale=4.0)
            else:
                # Cycle 5: recessed ashlar panel + dark mortar joint strips between pilasters on the
                # cascade-facing inner balustrade face, lifting tonal contrast in back-lit foreground views
                ym_seg = 0.5 * (ya + yb)
                pz_face = wz_i0 - s * 0.04
                add_oriented_block(sc, 0.5 * (xa + xb), pz_face - s * 0.055, 0.0, length=max(0.5, (xb - xa) - 0.72),
                                   width=0.13, z0_rel=ym_seg - 1.2, z1_rel=ym_seg + 0.62,
                                   mat="tuffstone_monument" if ((i // 2) % 2 == 0) else "tuffstone_warm",
                                   uv_scale=4.0)
                for jz_off in (-0.68, 0.10):
                    add_oriented_block(sc, 0.5 * (xa + xb), pz_face - s * 0.135, 0.0,
                                       length=max(0.4, (xb - xa) - 0.86), width=0.075,
                                       z0_rel=ym_seg + jz_off, z1_rel=ym_seg + jz_off + 0.085,
                                       mat="tuffstone_dark", uv_scale=4.0)
            add_sloped_rail_x(sc, xa, xb, wz_i0 - s * 0.07, ya + 0.56, yb + 0.56,
                              half_h=0.09, half_w=0.10, mat="tuffstone_balustrade")

            # C) Inner cascade channel stone curbing along water basin edge (z = zc ± 6.35..6.85)
            cur_z = zc + s * 6.60
            add_sloped_rail_x(sc, xa, xb, cur_z, ya + 0.62, yb + 0.62,
                              half_h=0.16, half_w=0.28, mat="tuffstone_step")

    # 2. PER-FLIGHT STONE-CURBED STEPPED CASCADE BASINS
    for fi, (xa, xb, y_hi, y_lo) in enumerate(flight_bounds):
        dx_f = xb - xa
        xm = 0.5 * (xa + xb)
        # Deep-buried foundation retaining basin slab under flight (conforms terrain)
        add_oriented_block(sc, xm, zc, 0.0, length=dx_f + 0.5, width=18.4,
                           z0_rel=min(y_hi, y_lo) - 7.5, z1_rel=min(y_hi, y_lo) + 0.35,
                           mat="tuffstone_basin", uv_scale=6.0)

        # 10 crisp stone-curbed cascade steps with dark reflective shallow water + foam ONLY at drop lips
        steps_per_flight = 10
        for si in range(steps_per_flight):
            f0 = si / steps_per_flight
            f1 = (si + 1) / steps_per_flight
            sxa = xa + dx_f * f0
            sxb = xa + dx_f * f1
            step_dx = sxb - sxa
            sxm = 0.5 * (sxa + sxb)
            z_high = y_hi + (y_lo - y_hi) * f0 + 0.16
            z_low = y_hi + (y_lo - y_hi) * f1 + 0.16

            # 1) Cold-laid warm tuffstone basin walls (N & S side curbs of each step, width 12.6m)
            slab_mat = "tuffstone_warm" if (si % 2 == 0) else "tuffstone_monument"
            for z_side in (zc - 6.25, zc + 6.25):
                add_oriented_block(sc, sxm, z_side, 0.0, length=step_dx + 0.08, width=0.72,
                                   z0_rel=z_low - 2.8, z1_rel=z_low + 0.44,
                                   mat=slab_mat, uv_scale=4.0)
                # Molded stone basin curb cap
                add_oriented_block(sc, sxm, z_side, 0.0, length=step_dx + 0.12, width=0.82,
                                   z0_rel=z_low + 0.44, z1_rel=z_low + 0.56,
                                   mat="tuffstone_step", uv_scale=4.0)
            # 2) Recessed dark wet stone pool bed (floor of the shallow pool step)
            add_oriented_block(sc, sxm, zc, 0.0, length=step_dx + 0.04, width=11.55,
                               z0_rel=z_low - 2.6, z1_rel=z_low + 0.12,
                               mat="tuffstone_wet", uv_scale=4.0)
            # 3) Stone overflow drop lip / weir curb at leading (east) edge of step
            add_oriented_block(sc, sxb - 0.22, zc, 0.0, length=0.44, width=11.85,
                               z0_rel=z_low - 0.85, z1_rel=z_low + 0.32,
                               mat="tuffstone_step" if (si % 2 == 0) else "tuffstone_balustrade",
                               uv_scale=4.0)
            # Dark wet stained lip face right under overflow edge (Cycle 5: lighter wet-stone albedo
            # + water curtain set 0.16 m PROUD of this face so risers are never black or occluded)
            add_oriented_block(sc, sxb - 0.02, zc, 0.0, length=0.16, width=11.55,
                               z0_rel=z_low - 0.65, z1_rel=z_low + 0.24,
                               mat="tuffstone_wet_lip" if (si % 2 == 0) else "tuffstone_wet", uv_scale=3.0)
            # 4) Subtle glossy shallow basin water sheet (dark reflective slate-blue)
            w_y0 = zc - 5.82
            w_y1 = zc + 5.82
            p0 = to_l(sc, sxa + 0.10, z_low + 0.24, w_y0)
            p1 = to_l(sc, sxb - 0.14, z_low + 0.22, w_y0)
            p2 = to_l(sc, sxb - 0.14, z_low + 0.22, w_y1)
            p3 = to_l(sc, sxa + 0.10, z_low + 0.24, w_y1)
            # force_up=True fixes inverted downward normals so sunlight & sky reflect off the shallow water!
            sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "cascade_water_shallow", force_up=True, uv_scale=3.0)
            # Glossy flowing water sheen ribbons (2 soft longitudinal specular bands, not white stripes!)
            # Cycle 10: lower flights (fi <= 4) get an extra broken-sheen streamlet with slight
            # lateral meander + step-to-step width variation so the broad basin reads as living water.
            for f_streak in (-2.4, 2.4):
                r0 = to_l(sc, sxa + 0.16, z_low + 0.26, zc + f_streak - 0.95)
                r1 = to_l(sc, sxb - 0.22, z_low + 0.24, zc + f_streak - 0.85)
                r2 = to_l(sc, sxb - 0.22, z_low + 0.24, zc + f_streak + 0.85)
                r3 = to_l(sc, sxa + 0.16, z_low + 0.26, zc + f_streak + 0.95)
                sc.mesh.add_quad_auto_uv(r0, r1, r2, r3, "cascade_water_sheen", force_up=True, uv_scale=3.0)
            if fi >= 4:
                rng_sheen = random.Random(3319 + fi * 97 + si * 41)
                n_extra = 2 if (si % 2 == 0) else 1
                for ke in range(n_extra):
                    off_e = rng_sheen.uniform(-4.4, 4.4)
                    hw_e0 = rng_sheen.uniform(0.30, 0.62)
                    hw_e1 = rng_sheen.uniform(0.45, 0.92)
                    meander = rng_sheen.uniform(-0.55, 0.55)
                    xa_e = sxa + rng_sheen.uniform(0.10, 0.34) * step_dx
                    xb_e = sxb - rng_sheen.uniform(0.18, 0.44) * step_dx
                    if xb_e - xa_e < 0.45:
                        continue
                    qe0 = to_l(sc, xa_e, z_low + 0.272, zc + off_e - hw_e0)
                    qe1 = to_l(sc, xb_e, z_low + 0.254, zc + off_e + meander - hw_e1)
                    qe2 = to_l(sc, xb_e, z_low + 0.254, zc + off_e + meander + hw_e1)
                    qe3 = to_l(sc, xa_e, z_low + 0.272, zc + off_e + hw_e0)
                    sc.mesh.add_quad_auto_uv(qe0, qe1, qe2, qe3,
                                             "cascade_water_sheen" if ke == 0 else "cascade_shimmer",
                                             force_up=True, uv_scale=3.0)
            # 5) Cycle 5: bright layered whitewater curtains tumbling over the drop lip into next step.
            # Set PROUD of the wet-stone lip face (lip outer face at x = sxb + 0.06) at x = sxb + 0.18..0.24
            # with outward +x winding, so the drop face reads as cascading whitewater (not pitch black rock).
            d_z_lo = z_low - 0.62
            # 5a) Backing aerated water curtain spanning the full drop height
            c0 = to_l(sc, sxb + 0.16, z_low + 0.24, zc - 5.60)
            c1 = to_l(sc, sxb + 0.20, d_z_lo, zc - 5.60)
            c2 = to_l(sc, sxb + 0.20, d_z_lo, zc + 5.60)
            c3 = to_l(sc, sxb + 0.16, z_low + 0.24, zc + 5.60)
            add_quad_outward(sc, c0, c1, c2, c3, "cascade_water", (1.0, 0.0, 0.35), uv_scale=3.0)
            # 5b) Bright aerated foam streaks cascading down the drop face (deterministic per-step stream bands)
            rng_w = random.Random(20240517 + fi * 101 + si * 17)
            # Cycle 14: seeded density + width variation on upper flights 0-2 to match the lower-flight micro-variety
            if fi <= 2:
                n_stream = 3 + (1 if rng_w.random() < 0.62 else 0) + (1 if (rng_w.random() < 0.35 and si % 2 == 0) else 0)
            else:
                n_stream = 4 + (si % 2)
            for k_st in range(n_stream):
                if fi <= 2:
                    # Seeded irregular spacing & width instead of the uniform grid used on upper flights
                    z_lo_s = zc - 5.15 + (k_st + rng_w.uniform(0.0, 0.55)) * (10.3 / max(1, n_stream))
                    hw_s = rng_w.uniform(0.30, 0.72) if (k_st % 2 == 1) else rng_w.uniform(0.42, 0.82)
                else:
                    z_lo_s = zc - 5.15 + (k_st + (0.0 if si % 2 == 0 else 0.35)) * (10.3 / n_stream)
                    hw_s = 0.42 + rng_w.random() * 0.34
                x_s = sxb + 0.185 + 0.045 * rng_w.random()
                z_lo_s = max(zc - 5.35, min(zc + 5.35 - 2.0 * hw_s, z_lo_s))
                z_hi_s = z_lo_s + 2.0 * hw_s
                w0 = to_l(sc, x_s, z_low + 0.22, z_lo_s + 0.22 * rng_w.random())
                w1 = to_l(sc, x_s + 0.035, d_z_lo + 0.06 * rng_w.random(), z_lo_s + 0.22 * rng_w.random())
                w2 = to_l(sc, x_s + 0.035, d_z_lo + 0.06 * rng_w.random(), z_hi_s - 0.22 * rng_w.random())
                w3 = to_l(sc, x_s, z_low + 0.22, z_hi_s - 0.22 * rng_w.random())
                add_quad_outward(sc, w0, w1, w2, w3,
                                 "cascade_foam_bright" if (k_st % 2 == 0) else "cascade_foam",
                                 (1.0, 0.0, 0.35), uv_scale=3.0)
            # Cycle 14: occasional extra thin bright-white riffle band on upper flights 0-2
            if fi <= 2 and rng_w.random() < 0.55:
                fz_x0 = zc - 4.6 + rng_w.random() * 7.6
                hw_ex = rng_w.uniform(0.14, 0.30)
                fz_x0 = max(zc - 5.1, min(zc + 5.1 - 2.0 * hw_ex, fz_x0))
                u0 = to_l(sc, sxb + 0.20, z_low + 0.14, fz_x0)
                u1 = to_l(sc, sxb + 0.23, d_z_lo + 0.05, fz_x0 + 0.06)
                u2 = to_l(sc, sxb + 0.23, d_z_lo + 0.05, fz_x0 + 2.0 * hw_ex)
                u3 = to_l(sc, sxb + 0.20, z_low + 0.14, fz_x0 + 2.0 * hw_ex)
                add_quad_outward(sc, u0, u1, u2, u3, "cascade_foam_bright", (1.0, 0.0, 0.35), uv_scale=3.0)
            # 5c) Thin translucent sheen veil across the wet stone face between stream bands (adds depth/glint)
            vx = sxb + 0.115
            v0 = to_l(sc, vx, z_low + 0.16, zc - 5.45)
            v1 = to_l(sc, vx + 0.03, d_z_lo + 0.10, zc - 5.45)
            v2 = to_l(sc, vx + 0.03, d_z_lo + 0.10, zc + 5.45)
            v3 = to_l(sc, vx, z_low + 0.16, zc + 5.45)
            add_quad_outward(sc, v0, v1, v2, v3, "cascade_water_sheen", (1.0, 0.0, 0.35), uv_scale=3.0)
            # 6) Aerated white foam ONLY along the drop-lip crest & plunge foam strip
            lip_x0 = sxb - 0.42
            lip_x1 = sxb + 0.10
            f0l = to_l(sc, lip_x0, z_low + 0.36, zc - 5.65)
            f1l = to_l(sc, lip_x1, z_low + 0.34, zc - 5.65)
            f2l = to_l(sc, lip_x1, z_low + 0.34, zc + 5.65)
            f3l = to_l(sc, lip_x0, z_low + 0.36, zc + 5.65)
            sc.mesh.add_quad_auto_uv(f0l, f1l, f2l, f3l, "cascade_foam_bright", force_up=True, uv_scale=3.0)
            # Soft plunge-foam churn strip just below drop lip at bottom of step
            pl0 = to_l(sc, sxb + 0.10, z_low + 0.28, zc - 4.9)
            pl1 = to_l(sc, sxb + 0.52, z_low + 0.16, zc - 4.2)
            pl2 = to_l(sc, sxb + 0.52, z_low + 0.16, zc + 4.2)
            pl3 = to_l(sc, sxb + 0.10, z_low + 0.28, zc + 4.9)
            sc.mesh.add_quad_auto_uv(pl0, pl1, pl2, pl3, "cascade_foam", force_up=True, uv_scale=3.0)
            # 7) Cycle 5: seeded, varied sunlit shimmer ribbons across shallow step pools (no drone repetition)
            rng_sh = random.Random(7919 + fi * 131 + si * 29)
            if fi >= 1 and (si % 2 == 0 or rng_sh.random() < 0.45):
                n_sh = 2 + (1 if rng_sh.random() < 0.55 else 0)
                offs_base = [-3.4, 3.3] if n_sh == 2 else [-3.6, 0.2, 3.5]
                for k_sh in range(n_sh):
                    off_sh = offs_base[k_sh] + rng_sh.uniform(-0.9, 0.9)
                    hw_sh = rng_sh.uniform(0.14, 0.36)
                    sl_sh = rng_sh.uniform(0.45, 1.15) * (1.0 if (k_sh % 2 == 0) else -1.0)
                    x_a_sh = sxa + rng_sh.uniform(0.14, 0.55) * step_dx
                    x_b_sh = sxb - rng_sh.uniform(0.10, 0.45) * step_dx
                    if x_b_sh - x_a_sh < 0.35:
                        continue
                    za = zc + off_sh - hw_sh
                    zb = zc + off_sh + hw_sh
                    sa0 = to_l(sc, x_a_sh, z_low + 0.275, za)
                    sa1 = to_l(sc, x_b_sh, z_low + 0.255, za + sl_sh)
                    sa2 = to_l(sc, x_b_sh, z_low + 0.255, zb + sl_sh)
                    sa3 = to_l(sc, x_a_sh, z_low + 0.275, zb)
                    sc.mesh.add_quad_auto_uv(sa0, sa1, sa2, sa3,
                                             "cascade_shimmer" if rng_sh.random() < 0.72 else "cascade_water_sheen",
                                             force_up=True, uv_scale=3.0)
            # 8) Extra aerated foam riffles on steep mid-slope flights (fi 3..5), varied per step
            if fi in (3, 4, 5) and rng_sh.random() < 0.62:
                fz0 = zc - 3.9 + rng_sh.uniform(0.0, 5.9)
                fw_r = rng_sh.uniform(1.1, 2.15)
                fz0 = max(zc - 4.9, min(zc + 4.9 - fw_r, fz0))
                e1a = to_l(sc, sxb + 0.12, z_low + 0.29, fz0)
                e2a = to_l(sc, sxb + 0.50, z_low + 0.17, fz0 + 0.42)
                e3a = to_l(sc, sxb + 0.50, z_low + 0.17, fz0 + 0.42 + fw_r)
                e4a = to_l(sc, sxb + 0.12, z_low + 0.29, fz0 + fw_r)
                sc.mesh.add_quad_auto_uv(e1a, e2a, e3a, e4a, "cascade_foam_bright", force_up=True, uv_scale=3.0)

        # Flanking staircases (between inner balustrade 9.5 and outer cheek wall 15.6 -> center ±12.5)
        for side_sign in (-1.0, 1.0):
            stair_z = zc + side_sign * 12.45
            # 10 stone stair treads per flight (crisp stepped granite/tuff steps)
            for st in range(steps_per_flight):
                sf0 = st / steps_per_flight
                sf1 = (st + 1) / steps_per_flight
                st_xa = xa + dx_f * sf0
                st_xb = xa + dx_f * sf1
                st_xm = 0.5 * (st_xa + st_xb)
                st_z_hi = y_hi + (y_lo - y_hi) * sf0
                st_z_lo = y_hi + (y_lo - y_hi) * sf1
                add_oriented_block(sc, st_xm, stair_z, 0.0, length=(st_xb - st_xa) + 0.05, width=4.9,
                                   z0_rel=st_z_lo - 2.2, z1_rel=st_z_lo + 0.52,
                                   mat="tuffstone_step" if (st % 2 == 0) else "tuffstone_balustrade",
                                   uv_scale=4.0)
                # Darker wet inner stair riser nosing
                add_oriented_block(sc, st_xb - 0.09, stair_z, 0.0, length=0.18, width=4.85,
                                   z0_rel=st_z_lo + 0.05, z1_rel=st_z_lo + 0.54,
                                   mat="tuffstone_wet", uv_scale=3.0)

        # Cross-basin cascade weir & aerated plunge pool at bottom of each flight
        add_oriented_block(sc, xb, zc, 0.0, length=1.45, width=13.1,
                           z0_rel=y_lo - 3.5, z1_rel=y_lo + 0.74,
                           mat="tuffstone_balustrade", uv_scale=4.0)
        add_oriented_block(sc, xb + 0.05, zc, 0.0, length=1.75, width=13.35,
                           z0_rel=y_lo + 0.74, z1_rel=y_lo + 0.98,
                           mat="tuffstone_step", uv_scale=4.0)
        # Bright white aerated foam line spilling over weir lip + dark wet face below
        add_oriented_block(sc, xb + 0.55, zc, 0.0, length=1.35, width=11.4,
                           z0_rel=y_lo + 0.50, z1_rel=y_lo + 0.66,
                           mat="basin_water_deep", uv_scale=3.0)
        add_oriented_block(sc, xb - 0.32, zc, 0.0, length=0.44, width=11.4,
                           z0_rel=y_lo + 0.58, z1_rel=y_lo + 0.90,
                           mat="cascade_foam_bright", uv_scale=3.0)

        # Rhythmic stone balustrade piers at flight endpoints + carved balusters along slope
        for side_sign in (-1.0, 1.0):
            for pf, px in ((0.0, xa), (1.0, xb)):
                pz_h = y_hi + (y_lo - y_hi) * pf
                # Outer rim pier (at z = zc ± 17.0)
                for z_pier, h_pier in ((zc + side_sign * 17.0, 2.45), (zc + side_sign * 9.1, 2.05)):
                    add_oriented_block(sc, px, z_pier, 0.0, length=1.85, width=1.85,
                                       z0_rel=pz_h - 4.0, z1_rel=pz_h + h_pier,
                                       mat="tuffstone_balustrade", uv_scale=4.0)
                    # Molded pier cap
                    add_oriented_block(sc, px, z_pier, 0.0, length=2.15, width=2.15,
                                       z0_rel=pz_h + h_pier, z1_rel=pz_h + h_pier + 0.28,
                                       mat="tuffstone_step", uv_scale=4.0)
                    # Pier finial orb
                    add_ellipsoid(sc, to_l(sc, px, pz_h + h_pier + 0.62, z_pier),
                                  0.42, 0.42, 0.42, "tuffstone_step", rings=3, segs=7)
            # Carved vase balusters along inner balustrade (spaced every ~2.5m along slope)
            n_bal = 8
            for bi in range(1, n_bal):
                bf = bi / n_bal
                bx = xa + dx_f * bf
                bz_h = y_hi + (y_lo - y_hi) * bf
                add_baluster_x(sc, bx, zc + side_sign * 9.10, bz_h + 0.82, height=0.78,
                               mat="tuffstone_balustrade")

    # 3. UPPER PLATEAU: ARTISCHOCKENBECKEN + SEPARATED HORSESHOE VEXIERWASSERGROTTE
    a_wx, a_wz = -534.5, -7047.0
    y_top = sc.ground_y(a_wx, a_wz) - base_y
    a_loc = to_l(sc, a_wx, 0.0, a_wz)
    # Crisp terraced stone plateau apron (deep buried -14m skirt so west slopes stay closed!)
    apron_pts = [
        (a_wx - 11.5, a_wz - 9.2), (a_wx + 11.5, a_wz - 9.2),
        (a_wx + 11.5, a_wz + 9.2), (a_wx - 11.5, a_wz + 9.2),
    ]
    add_poly_prism(sc, apron_pts, y_top - 14.0, y_top + 0.35, "tuffstone_basin",
                   mat_cap="sandstone_paver", uv_scale=6.0)
    # East spillway lip connecting Artischockenbecken basin rim to top of Große Kaskaden
    add_oriented_block(sc, -522.8, zc, 0.0, length=1.6, width=12.6,
                       z0_rel=y_top - 6.0, z1_rel=y_top + 0.55, mat="tuffstone_step", uv_scale=4.0)
    # Thin foaming spillway sheet over east lip
    sp0 = to_l(sc, -524.2, y_top + 0.25, zc - 5.3)
    sp1 = to_l(sc, -521.8, y_top - 0.55, zc - 5.3)
    sp2 = to_l(sc, -521.8, y_top - 0.55, zc + 5.3)
    sp3 = to_l(sc, -524.2, y_top + 0.25, zc + 5.3)
    add_quad_outward(sc, sp0, sp1, sp2, sp3, "cascade_water", (1.0, 0.0, 0.5), uv_scale=3.0)
    fp0 = to_l(sc, -524.0, y_top + 0.30, zc - 4.9)
    fp1 = to_l(sc, -522.3, y_top + 0.18, zc - 4.9)
    fp2 = to_l(sc, -522.3, y_top + 0.18, zc + 4.9)
    fp3 = to_l(sc, -524.0, y_top + 0.30, zc + 4.9)
    sc.mesh.add_quad_auto_uv(fp0, fp1, fp2, fp3, "cascade_foam_bright", force_up=True, uv_scale=3.0)

    # Circular stepped Artischockenbecken walls (R=9.2 terrace, R=7.7 water)
    sc.mesh.add_cylinder_world(a_loc[0], a_loc[1], y_top + 0.35, y_top + 0.95, 9.25,
                               "tuffstone_basin", segs=28, cap_top=True)
    sc.mesh.add_cylinder_world(a_loc[0], a_loc[1], y_top + 0.95, y_top + 1.32, 8.85,
                               "tuffstone_step", segs=28, cap_top=True)
    sc.mesh.add_cylinder_world(a_loc[0], a_loc[1], y_top + 0.95, y_top + 1.16, 7.85,
                               "tuffstone_balustrade", segs=28, cap_top=True)
    sc.mesh.add_cylinder_world(a_loc[0], a_loc[1], y_top + 1.16, y_top + 1.36, 7.70,
                               "basin_water_deep", segs=28, cap_top=True)
    # Dark deep center recess ring around pedestal
    sc.mesh.add_cylinder_world(a_loc[0], a_loc[1], y_top + 0.55, y_top + 1.18, 3.1,
                               "tuffstone_dark", segs=16, cap_top=True)
    # Central carved Artischocke (layered stone artichoke petals + dome + water jets)
    sc.mesh.add_cylinder_world(a_loc[0], a_loc[1], y_top + 0.50, y_top + 1.72, 2.45,
                               "tuffstone_balustrade", segs=16, cap_top=True)
    sc.mesh.add_cylinder_world(a_loc[0], a_loc[1], y_top + 1.72, y_top + 2.55, 1.85,
                               "tuffstone_step", segs=14, cap_top=True)
    # Layered artichoke scale petals (3 overlapping rings of carved stone leaves)
    for ring_i, (rad_p, z_p, tilt_r) in enumerate(((1.72, 2.85, 0.68), (1.42, 3.45, 0.56), (1.02, 4.02, 0.44))):
        for pj in range(8):
            pa = 2.0 * math.pi * (pj + 0.5 * ring_i) / 8.0
            px = a_wx + rad_p * math.cos(pa)
            pz = a_wz + rad_p * math.sin(pa)
            add_ellipsoid(sc, to_l(sc, px, y_top + z_p, pz), 0.56, 0.42, tilt_r,
                          "tuffstone_balustrade" if ((pj + ring_i) % 2 == 0) else "tuffstone_cartouche",
                          rings=3, segs=6)
    # Artichoke dome crown
    add_ellipsoid(sc, to_l(sc, a_wx, y_top + 4.45, a_wz), 1.28, 1.28, 1.15,
                  "tuffstone_step", rings=4, segs=10)
    # Central fountain plume + 6 radial low water jets arcing into the basin
    sc.mesh.add_cylinder_world(a_loc[0], a_loc[1], y_top + 5.1, y_top + 6.5, 0.36,
                               "cascade_foam_bright", segs=8, cap_top=True)
    add_ellipsoid(sc, to_l(sc, a_wx, y_top + 6.65, a_wz), 0.58, 0.58, 0.72,
                  "cascade_foam_bright", rings=3, segs=7)
    for jt in range(6):
        ja = 2.0 * math.pi * jt / 6.0
        jx0, jz0 = a_wx + 1.75 * math.cos(ja), a_wz + 1.75 * math.sin(ja)
        jx1, jz1 = a_wx + 5.55 * math.cos(ja), a_wz + 5.55 * math.sin(ja)
        add_box_between(sc,
                        to_l(sc, jx0, y_top + 3.45, jz0),
                        to_l(sc, (jx0 + jx1) * 0.5, y_top + 4.35, (jz0 + jz1) * 0.5),
                        0.16, 0.16, "cascade_foam_bright")
        add_box_between(sc,
                        to_l(sc, (jx0 + jx1) * 0.5, y_top + 4.35, (jz0 + jz1) * 0.5),
                        to_l(sc, jx1, y_top + 1.42, jz1),
                        0.16, 0.16, "cascade_foam")
    # Refined stone balustrade urn cadence around outer basin terrace rim (10 carved urns)
    for ui in range(10):
        ua = 2.0 * math.pi * (ui + 1.5) / 10.0
        ux = a_wx + 10.35 * math.cos(ua)
        uz = a_wz + 10.35 * math.sin(ua)
        ul = to_l(sc, ux, 0.0, uz)
        sc.mesh.add_cylinder_world(ul[0], ul[1], y_top - 3.0, y_top + 1.05, 0.46,
                                   "tuffstone_step", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(ul[0], ul[1], y_top + 1.05, y_top + 1.32, 0.32,
                                   "tuffstone_balustrade", segs=8, cap_top=True)
        add_ellipsoid(sc, to_l(sc, ux, y_top + 1.72, uz), 0.40, 0.40, 0.44,
                      "tuffstone_balustrade", rings=3, segs=7)

    # Vexierwassergrotte: SEPARATED HORSESHOE CURVED RUSTICATED GROTTO ARC wrapping WEST side of basin!
    # Center (-534.0, -7047.0), radius 13.6..16.8m, arc from 112 deg to 248 deg (matching OSM footprint x≈-550..-538)
    vcx, vcz = -534.0, -7047.0
    r_grot_in, r_grot_out = 13.5, 16.6
    h_grot = 10.2
    n_arc_g = 16
    ang_start, ang_end = math.radians(112.0), math.radians(248.0)
    # Outer & inner curved masonry wall faces + top walk terrace
    for gi in range(n_arc_g):
        ag0 = ang_start + (ang_end - ang_start) * (gi / n_arc_g)
        ag1 = ang_start + (ang_end - ang_start) * ((gi + 1) / n_arc_g)
        # Inner & outer world points
        in0 = (vcx + r_grot_in * math.cos(ag0), vcz + r_grot_in * math.sin(ag0))
        in1 = (vcx + r_grot_in * math.cos(ag1), vcz + r_grot_in * math.sin(ag1))
        out0 = (vcx + r_grot_out * math.cos(ag0), vcz + r_grot_out * math.sin(ag0))
        out1 = (vcx + r_grot_out * math.cos(ag1), vcz + r_grot_out * math.sin(ag1))
        # Inner face (faces east toward basin): outward normal points toward center (-cos, -sin)
        p_in = [
            to_l(sc, in0[0], y_top - 14.0, in0[1]),
            to_l(sc, in1[0], y_top - 14.0, in1[1]),
            to_l(sc, in1[0], y_top + h_grot, in1[1]),
            to_l(sc, in0[0], y_top + h_grot, in0[1]),
        ]
        add_quad_outward(sc, p_in[0], p_in[1], p_in[2], p_in[3], "tuffstone_warm",
                         (-math.cos(0.5 * (ag0 + ag1)), math.sin(0.5 * (ag0 + ag1)), 0.0), uv_scale=5.0)
        # Outer face (faces outward radially)
        p_out = [
            to_l(sc, out0[0], y_top - 14.0, out0[1]),
            to_l(sc, out1[0], y_top - 14.0, out1[1]),
            to_l(sc, out1[0], y_top + h_grot, out1[1]),
            to_l(sc, out0[0], y_top + h_grot, out0[1]),
        ]
        add_quad_outward(sc, p_out[0], p_out[1], p_out[2], p_out[3], "tuffstone_monument",
                         (math.cos(0.5 * (ag0 + ag1)), -math.sin(0.5 * (ag0 + ag1)), 0.0), uv_scale=5.0)
        # Top roof terrace of grotto arc
        p_top = [
            to_l(sc, in0[0], y_top + h_grot, in0[1]),
            to_l(sc, in1[0], y_top + h_grot, in1[1]),
            to_l(sc, out1[0], y_top + h_grot, out1[1]),
            to_l(sc, out0[0], y_top + h_grot, out0[1]),
        ]
        sc.mesh.add_quad_auto_uv(p_top[0], p_top[1], p_top[2], p_top[3], "sandstone_paver",
                                 force_up=True, uv_scale=5.0)

    # 5 deeply shadowed arched grotto niches facing EAST into the basin + rusticated piers + urns
    for ni in range(5):
        an = ang_start + (ang_end - ang_start) * ((ni + 0.5) / 5.0)
        # Inward-facing tangent / normal at niche
        rnx, rnz = -math.cos(an), -math.sin(an)   # normal pointing inward toward basin center
        rtx, rtz = math.sin(an), -math.cos(an)    # tangent along wall
        yaw_in = math.atan2(rnz, rnx)
        nx_c = vcx + (r_grot_in - 0.65) * math.cos(an)
        nz_c = vcz + (r_grot_in - 0.65) * math.sin(an)
        # Deep dark shadow vault (very dark recessed niche box)
        add_oriented_block(sc, nx_c + 0.40 * rnx, nz_c + 0.40 * rnz, yaw_in, length=3.05, width=1.85,
                           z0_rel=y_top + 0.35, z1_rel=y_top + 5.45, mat="tuffstone_recess", uv_scale=4.0)
        # Arched upper vault semicircle (recessed dark arch cap)
        add_oriented_block(sc, nx_c + 0.48 * rnx, nz_c + 0.48 * rnz, yaw_in, length=2.35, width=1.55,
                           z0_rel=y_top + 5.40, z1_rel=y_top + 6.55, mat="tuffstone_recess", uv_scale=4.0)
        # Molded stone niche sill & architrave frame
        add_oriented_block(sc, nx_c + 0.55 * rnx, nz_c + 0.55 * rnz, yaw_in, length=3.65, width=0.75,
                           z0_rel=y_top + 0.15, z1_rel=y_top + 0.58, mat="tuffstone_step", uv_scale=4.0)
        add_oriented_block(sc, nx_c + 0.55 * rnx, nz_c + 0.55 * rnz, yaw_in, length=3.85, width=0.95,
                           z0_rel=y_top + 6.45, z1_rel=y_top + 7.25, mat="tuffstone_step", uv_scale=4.0)
        # Carved keystone over niche arch
        add_oriented_block(sc, nx_c + 0.82 * rnx, nz_c + 0.82 * rnz, yaw_in, length=0.62, width=0.85,
                           z0_rel=y_top + 5.55, z1_rel=y_top + 7.15, mat="tuffstone_balustrade", uv_scale=3.0)
        # Rusticated flanking piers between niches
        for ps in (-1.0, 1.0):
            ap_p = an + ps * 0.24
            px_p = vcx + (r_grot_in - 0.15) * math.cos(ap_p)
            pz_p = vcz + (r_grot_in - 0.15) * math.sin(ap_p)
            for bi in range(4):
                bz0 = y_top + 0.45 + bi * 1.55
                add_oriented_block(sc, px_p, pz_p, yaw_in, length=1.25, width=1.15,
                                   z0_rel=bz0, z1_rel=bz0 + 1.40,
                                   mat="tuffstone_warm" if bi % 2 == 0 else "tuffstone_course", uv_scale=4.0)

    # Continuous curved projecting cornice + attic parapet + carved urns along Vexiergrotte arc top
    for gi in range(n_arc_g):
        ag0 = ang_start + (ang_end - ang_start) * (gi / n_arc_g)
        ag1 = ang_start + (ang_end - ang_start) * ((gi + 1) / n_arc_g)
        for (r_in_c, r_out_c, zb, zt, m_c) in (
            (r_grot_in - 0.55, r_grot_out + 0.45, y_top + h_grot - 0.35, y_top + h_grot + 0.45, "tuffstone_step"),
            (r_grot_in - 0.30, r_grot_out + 0.20, y_top + h_grot + 0.45, y_top + h_grot + 1.45, "tuffstone_balustrade"),
        ):
            i0 = (vcx + r_in_c * math.cos(ag0), vcz + r_in_c * math.sin(ag0))
            i1 = (vcx + r_in_c * math.cos(ag1), vcz + r_in_c * math.sin(ag1))
            o0 = (vcx + r_out_c * math.cos(ag0), vcz + r_out_c * math.sin(ag0))
            o1 = (vcx + r_out_c * math.cos(ag1), vcz + r_out_c * math.sin(ag1))
            # Inner & outer rim faces
            add_quad_outward(sc, to_l(sc, i0[0], zb, i0[1]), to_l(sc, i1[0], zb, i1[1]),
                             to_l(sc, i1[0], zt, i1[1]), to_l(sc, i0[0], zt, i0[1]), m_c,
                             (-math.cos(0.5 * (ag0 + ag1)), math.sin(0.5 * (ag0 + ag1)), 0.0), uv_scale=4.0)
            add_quad_outward(sc, to_l(sc, o0[0], zb, o0[1]), to_l(sc, o1[0], zb, o1[1]),
                             to_l(sc, o1[0], zt, o1[1]), to_l(sc, o0[0], zt, o0[1]), m_c,
                             (math.cos(0.5 * (ag0 + ag1)), -math.sin(0.5 * (ag0 + ag1)), 0.0), uv_scale=4.0)
            sc.mesh.add_quad_auto_uv(to_l(sc, i0[0], zt, i0[1]), to_l(sc, i1[0], zt, i1[1]),
                                     to_l(sc, o1[0], zt, o1[1]), to_l(sc, o0[0], zt, o0[1]),
                                     "tuffstone_step", force_up=True, uv_scale=4.0)
    # 7 carved stone finial urns along Vexiergrotte attic parapet
    for ui in range(7):
        ua = ang_start + 0.16 + (ang_end - ang_start - 0.32) * (ui / 6.0)
        ux = vcx + 14.2 * math.cos(ua)
        uz = vcz + 14.2 * math.sin(ua)
        ul = to_l(sc, ux, 0.0, uz)
        sc.mesh.add_cylinder_world(ul[0], ul[1], y_top + h_grot + 1.35, y_top + h_grot + 2.15, 0.44,
                                   "tuffstone_step", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(ul[0], ul[1], y_top + h_grot + 2.15, y_top + h_grot + 2.48, 0.30,
                                   "tuffstone_balustrade", segs=8, cap_top=True)
        add_ellipsoid(sc, to_l(sc, ux, y_top + h_grot + 2.88, uz), 0.42, 0.42, 0.48,
                      "tuffstone_balustrade", rings=3, segs=7)

    # 4. RIESENKOPFBEECKEN CONNECTOR BASIN (x ≈ -300, z = -7050)
    y_ries = sc.ground_y(-300.0, -7050.0) - base_y
    r_loc = to_l(sc, -300.0, 0.0, -7050.0)
    sc.mesh.add_cylinder_world(r_loc[0], r_loc[1], y_ries - 6.0, y_ries + 0.55, 14.2,
                               "tuffstone_basin", segs=24, cap_top=True)
    sc.mesh.add_cylinder_world(r_loc[0], r_loc[1], y_ries + 0.55, y_ries + 0.92, 13.0,
                               "tuffstone_step", segs=24, cap_top=True)
    sc.mesh.add_cylinder_world(r_loc[0], r_loc[1], y_ries + 0.72, y_ries + 0.96, 12.0,
                               "basin_water_deep", segs=24, cap_top=True)
    # Riesenkopf stone head pedestal + sculpted giant head
    add_oriented_block(sc, -284.0, -7050.0, 0.0, length=3.6, width=5.4,
                       z0_rel=y_ries - 5.0, z1_rel=y_ries + 2.1, mat="tuffstone_step", uv_scale=4.0)
    add_ellipsoid(sc, to_l(sc, -286.5, y_ries + 2.9, -7050.0), 2.35, 1.85, 1.75,
                  "tuffstone_monument", rings=5, segs=10)
    add_ellipsoid(sc, to_l(sc, -288.2, y_ries + 2.15, -7050.0), 1.15, 1.25, 0.72,
                  "tuffstone_dark", rings=3, segs=8)

    # 5. CASCADE FLANK PARK TRAILS & STONE RETAINING WALLS (winding slope paths, well off asphalt)
    for side_sign in (-1.0, 1.0):
        rim_z = zc + side_sign * 22.5
        # Overlook lamp posts along cascade rim (buried -5m)
        for px in range(-516, -280, 36):
            ry = sc.ground_y(px, rim_z) - base_y
            p_l = to_l(sc, px, ry - 5.0, rim_z)
            sc.mesh.add_cylinder_world(p_l[0], p_l[1], ry - 5.0, ry + 3.4, 0.17,
                                       "DarkMetalFrameDE", segs=6, cap_top=True)
            sc.mesh.add_cylinder_world(p_l[0], p_l[1], ry + 3.4, ry + 3.85, 0.36,
                                       "DarkMetalFrameDE", segs=8, cap_top=True)
            # Warm lantern glow cap
            sc.mesh.add_cylinder_world(p_l[0], p_l[1], ry + 3.2, ry + 3.45, 0.27,
                                       "tuffstone_balustrade", segs=8, cap_top=True)

        # Terrain-conforming winding flank park trail descending along cascade
        flank_pts = [
            (-516.0, rim_z),
            (-492.0, rim_z + side_sign * 2.6),
            (-462.0, rim_z + side_sign * 4.2),
            (-430.0, rim_z + side_sign * 3.0),
            (-398.0, rim_z + side_sign * 4.8),
            (-366.0, rim_z + side_sign * 3.4),
            (-334.0, rim_z + side_sign * 5.2),
            (-304.0, rim_z + side_sign * 3.8),
            (-290.0, rim_z + side_sign * 2.0),
        ]
        add_terrain_path(sc, flank_pts, width=3.1, surface_mat="sandstone_paver",
                         wall_side=side_sign, wall_h=1.05, skirt=8.0, base_y=base_y,
                         wall_mat="tuffstone_basin")


# ---------------------------------------------------------------------------
# SUB-BLOCK 3: NEPTUNBECKEN + BESUCHERZENTRUM + AUFSEHERHAUS + PARKING + TREES
# ---------------------------------------------------------------------------
def build_neptun_and_visitor(sc, base_y):
    # --- 1. Neptunbecken (x = -280..-215, z = -7128..-7062) ---
    ncx, ncz = -250.0, -7095.0
    y_rel = sc.ground_y(ncx, ncz) - base_y
    # Ground apron around Neptunbecken (well clear of FSB asphalt; deep buried skirt -8m)
    if not sc.is_asphalt(ncx + 4.0, ncz - 2.0):
        add_oriented_block(sc, ncx + 2.0, ncz - 2.0, 0.0, length=46.0, width=40.0,
                           z0_rel=y_rel - 8.0, z1_rel=y_rel + 0.25, mat="cobble_cool_de", uv_scale=6.0)

    # 24-segment concentric stepped shell tiers (4 tiers descending gracefully to pool)
    segs = 24
    a0, a1 = math.radians(-24.0), math.radians(216.0)
    # Continuous pool water surface disc (horseshoe water sheet)
    water_z = y_rel + 0.82
    for s in range(segs):
        ap0 = a0 + (a1 - a0) * (s / segs)
        ap1 = a0 + (a1 - a0) * ((s + 1) / segs)
        r_outer_w = 41.5
        p0 = to_l(sc, ncx + r_outer_w * math.cos(ap0), water_z, ncz + r_outer_w * math.sin(ap0))
        p1 = to_l(sc, ncx + r_outer_w * math.cos(ap1), water_z, ncz + r_outer_w * math.sin(ap1))
        p2 = to_l(sc, ncx + 4.0 * math.cos(ap1), water_z, ncz + 4.0 * math.sin(ap1))
        p3 = to_l(sc, ncx + 4.0 * math.cos(ap0), water_z, ncz + 4.0 * math.sin(ap0))
        sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "basin_water_deep", force_up=True, uv_scale=5.0)
        # Cycle 4: glossy concentric water ripple sheen arcs + central plunge foam ring
        if s % 2 == 0:
            for r_sh0, r_sh1, w_sh, sh_mat in (
                (10.6, 14.2, 0.85, "cascade_water_sheen"),
                (16.0, 21.8, 1.05, "cascade_water_sheen"),
                (27.0, 32.5, 0.95, "cascade_shimmer"),
            ):
                q0 = to_l(sc, ncx + r_sh0 * math.cos(ap0), water_z + 0.015, ncz + r_sh0 * math.sin(ap0))
                q1 = to_l(sc, ncx + r_sh0 * math.cos(ap1), water_z + 0.015, ncz + r_sh0 * math.sin(ap1))
                q2 = to_l(sc, ncx + r_sh1 * math.cos(ap1), water_z + 0.015, ncz + r_sh1 * math.sin(ap1))
                q3 = to_l(sc, ncx + r_sh1 * math.cos(ap0), water_z + 0.015, ncz + r_sh1 * math.sin(ap0))
                sc.mesh.add_quad_auto_uv(q0, q1, q2, q3, sh_mat, force_up=True, uv_scale=4.0)
            # Gentle aerated foam crescent hugging the central Neptune pedestal
            fm0 = to_l(sc, ncx + 4.8 * math.cos(ap0), water_z + 0.03, ncz + 4.8 * math.sin(ap0))
            fm1 = to_l(sc, ncx + 4.8 * math.cos(ap1), water_z + 0.03, ncz + 4.8 * math.sin(ap1))
            fm2 = to_l(sc, ncx + 6.4 * math.cos(ap1), water_z + 0.03, ncz + 6.4 * math.sin(ap1))
            fm3 = to_l(sc, ncx + 6.4 * math.cos(ap0), water_z + 0.03, ncz + 6.4 * math.sin(ap0))
            sc.mesh.add_quad_auto_uv(fm0, fm1, fm2, fm3, "cascade_foam" if s % 4 else "cascade_foam_bright",
                                     force_up=True, uv_scale=4.0)

    # 4 concentric stepped shell retaining tiers
    tier_specs = [
        # (radius_outer, height_above_y, width_band, mat_outer, mat_cap)
        (41.2, 0.42, 5.4, "tuffstone_basin", "tuffstone_step"),
        (34.4, 0.58, 4.8, "tuffstone_monument", "tuffstone_balustrade"),
        (27.6, 0.68, 4.2, "tuffstone_warm", "tuffstone_step"),
        (21.2, 0.54, 3.6, "tuffstone_basin", "tuffstone_balustrade"),
    ]
    for ti, (rad, dz, width_band, mat_outer, mat_cap) in enumerate(tier_specs):
        for s in range(segs):
            ap0 = a0 + (a1 - a0) * (s / segs)
            ap1 = a0 + (a1 - a0) * ((s + 1) / segs)
            a_w0 = (ncx + rad * math.cos(ap0), ncz + rad * math.sin(ap0))
            a_w1 = (ncx + rad * math.cos(ap1), ncz + rad * math.sin(ap1))
            r_in = rad - width_band
            a_in0 = (ncx + r_in * math.cos(ap0), ncz + r_in * math.sin(ap0))
            a_in1 = (ncx + r_in * math.cos(ap1), ncz + r_in * math.sin(ap1))
            # Subtle scalloped shell lip height wave
            wave0 = 0.14 * math.sin(ap0 * 8.0)
            wave1 = 0.14 * math.sin(ap1 * 8.0)
            z_top0 = y_rel + dz + 1.10 + wave0
            z_top1 = y_rel + dz + 1.10 + wave1
            z_cap0 = z_top0 + 0.22
            z_cap1 = z_top1 + 0.22
            # Outer retaining face (deep buried -6m)
            p0 = to_l(sc, a_w0[0], y_rel - 6.0, a_w0[1])
            p1 = to_l(sc, a_w1[0], y_rel - 6.0, a_w1[1])
            p2 = to_l(sc, a_w1[0], z_top1, a_w1[1])
            p3 = to_l(sc, a_w0[0], z_top0, a_w0[1])
            sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat_outer, uv_scale=5.0)
            # Molded coping band
            c0 = to_l(sc, a_w0[0], z_top0, a_w0[1])
            c1 = to_l(sc, a_w1[0], z_top1, a_w1[1])
            c2 = to_l(sc, a_w1[0], z_cap1, a_w1[1])
            c3 = to_l(sc, a_w0[0], z_cap0, a_w0[1])
            sc.mesh.add_quad_auto_uv(c0, c1, c2, c3, mat_cap, uv_scale=4.0)
            # Top walk step (sloping terraced shell step toward pool)
            t0 = to_l(sc, a_w0[0], z_cap0, a_w0[1])
            t1 = to_l(sc, a_w1[0], z_cap1, a_w1[1])
            t2 = to_l(sc, a_in1[0], y_rel + dz + 0.22, a_in1[1])
            t3 = to_l(sc, a_in0[0], y_rel + dz + 0.22, a_in0[1])
            sc.mesh.add_quad_auto_uv(t0, t1, t2, t3, mat_cap, force_up=True, uv_scale=4.0)
            # Inner drop face down into water
            q0 = to_l(sc, a_in1[0], y_rel + dz + 0.22, a_in1[1])
            q1 = to_l(sc, a_in0[0], y_rel + dz + 0.22, a_in0[1])
            q2 = to_l(sc, a_in0[0], y_rel + 0.10, a_in0[1])
            q3 = to_l(sc, a_in1[0], y_rel + 0.10, a_in1[1])
            sc.mesh.add_quad_auto_uv(q0, q1, q2, q3, "tuffstone_dark", uv_scale=4.0)
            # Carved shell-rib buttress piers every 3rd segment on outer rim
            if s % 3 == 0:
                # Cycle 11 FIX: axes in Blender local space (local y = -world z) so pier aligns radially.
                u_tg0 = (-math.sin(ap0), -math.cos(ap0), 0.0)
                v_up = (0.0, 0.0, 1.0)
                w_rd0 = (-math.cos(ap0), math.sin(ap0), 0.0)
                add_obox(sc, to_l(sc, a_w0[0], y_rel + 0.85, a_w0[1]),
                         u_tg0, v_up, w_rd0,
                         hu=0.55, hv=1.15, hw=0.72, mat="tuffstone_step", uv_scale=4.0)
            # Cycle 4: scalloped shell-flute ribs on alternating bays (catch sunlight around curved tiers)
            if s % 2 == 1:
                ap_m = 0.5 * (ap0 + ap1)
                rmid_out = rad + 0.16
                rmid_in = r_in + 0.55
                # Outer face flute rib (proud of curved retaining wall)
                rfl0 = rad + 0.17
                u_tgm = (-math.sin(ap_m), -math.cos(ap_m), 0.0)
                w_rdm = (-math.cos(ap_m), math.sin(ap_m), 0.0)
                add_obox(sc, to_l(sc, ncx + rfl0 * math.cos(ap_m), y_rel + dz * 0.5 + 0.42, ncz + rfl0 * math.sin(ap_m)),
                         u_tgm, v_up, w_rdm,
                         hu=0.34, hv=0.72, hw=0.22, mat=mat_cap, uv_scale=4.0)
                # Inner step flute rib descending toward pool
                rmid = 0.5 * (rmid_in + rad - 0.45)
                lx_f, ly_f, _ = to_l(sc, ncx + rmid * math.cos(ap_m), 0.0, ncz + rmid * math.sin(ap_m))
                add_obox(sc, (lx_f, ly_f, y_rel + dz + 0.62),
                         u_tgm, v_up, w_rdm,
                         hu=0.32, hv=0.38, hw=0.26, mat="tuffstone_step" if ti % 2 == 0 else "tuffstone_warm",
                         uv_scale=4.0)
            # Crisp wet stone waterline lip at inner tier foot
            wl0 = to_l(sc, a_in0[0], y_rel + 0.40, a_in0[1])
            wl1 = to_l(sc, a_in1[0], y_rel + 0.40, a_in1[1])
            wl2 = to_l(sc, a_in1[0], y_rel + 0.56, a_in1[1])
            wl3 = to_l(sc, a_in0[0], y_rel + 0.56, a_in0[1])
            sc.mesh.add_quad_auto_uv(wl0, wl1, wl2, wl3, "tuffstone_wet", uv_scale=3.0)

    # --- 2. RUSTICATED NEPTUNGROTTE & FOUNTAIN PLUME (west/NW head of basin) ---
    grot_x, grot_z = -278.0, -7109.0
    y_g = sc.ground_y(grot_x, grot_z) - base_y
    # Orientation: faces toward basin center (-250,-7095) -> vector (+28,+14), angle ~26.6 deg in world xz
    yaw_face = math.atan2(14.0, 28.0)  # radians from +x toward +z
    # Local facade tangent / normal vectors in world xz (outward normal points toward basin center)
    fnx, fnz = math.cos(yaw_face), math.sin(yaw_face)     # outward normal (+toward basin)
    ftx, ftz = -fnz, fnx                                  # tangent along facade wall
    # add_oriented_block(length along (cos yaw, sin yaw)) -> yaw_wall runs length along tangent ft
    yaw_wall = yaw_face + math.pi * 0.5
    # Thick rusticated retaining core wall (deep buried -6m to +8.8m), 34.5m along facade tangent
    add_oriented_block(sc, grot_x, grot_z, yaw_wall, length=34.5, width=6.6,
                       z0_rel=y_g - 6.0, z1_rel=y_g + 8.8, mat="tuffstone_monument", uv_scale=5.0)
    # Heavy rusticated stone ashlar block overlay (staggered courses across entire facade)
    n_rows = 11
    for ri in range(n_rows):
        rz = y_g + 0.25 + ri * 0.74
        row_len = 34.0
        block_w = 2.35
        n_blk = int(row_len / block_w)
        stagger = 0.5 * block_w if (ri % 2 == 1) else 0.0
        for bi in range(n_blk):
            off = -0.5 * row_len + bi * block_w + stagger + 0.5 * block_w
            if abs(off) > 0.5 * row_len - 0.3 and stagger > 0:
                continue
            bx = grot_x + off * ftx + 3.15 * fnx
            bz = grot_z + off * ftz + 3.15 * fnz
            # Cycle 12: actually SKIP ashlar blocks overlapping the 5 recessed arch openings
            # (the 5 niches are at off = ai*5.6, half-width 1.5 side / 2.2 central) so the arched
            # rusticated bays read as true recessed vaults framed by carved piers, not solid boxes.
            skip_niche = False
            for ai_skip in range(-2, 3):
                ar_s = 2.2 if ai_skip == 0 else 1.5
                z_top_s = y_g + (5.45 + 2.2 + 0.25 if ai_skip == 0 else 4.55 + 1.5 + 0.25)
                if abs((off + 0.5 * 0.0) - ai_skip * 5.6) < ar_s + 1.05 and (rz + 0.67) > y_g + 0.35 and rz < z_top_s:
                    skip_niche = True
                    break
            if skip_niche:
                continue
            blk_mat = "tuffstone_warm" if ((ri + bi) % 3 == 0) else ("tuffstone_dark" if ((ri + bi) % 5 == 0) else "tuffstone_monument")
            proj = 0.36 if ((ri + bi) % 2 == 0) else 0.24
            add_oriented_block(sc, bx + 0.5 * proj * fnx, bz + 0.5 * proj * fnz, yaw_wall,
                               length=block_w - 0.10, width=proj + 0.24,
                               z0_rel=rz, z1_rel=rz + 0.67, mat=blk_mat, uv_scale=4.0)
    # 5 deeply recessed semicircular arched grotto niches with carved vault soffits, voussoirs & keystones
    for ai in range(-2, 3):
        is_central = (ai == 0)
        off = ai * 5.6
        arch_w = 4.4 if is_central else 3.0
        arch_R = 0.5 * arch_w
        z_sill = y_g + 0.55
        z_spring = y_g + (5.45 if is_central else 4.55)
        # Cycle 12: true deep vaulted niche — dark backing plane at dn_b just in front of the core
        # wall (dn=3.30), curved semicircular soffit intrados & vertical jamb reveals receding to it
        # from the proud carved arch face at dn_f=4.16 (~0.80 m real coffered depth, reads from rim).
        niche_w = (grot_x + off * ftx, grot_z + off * ftz)
        dn_b, dn_f = 3.35, 4.16
        # Dark shadow back plane of the recessed vault
        bk_pad = 0.06
        b_a0 = to_l(sc, niche_w[0] + (-arch_R - bk_pad) * ftx + dn_b * fnx, z_sill - 0.05,
                    niche_w[1] + (-arch_R - bk_pad) * ftz + dn_b * fnz)
        b_a1 = to_l(sc, niche_w[0] + (arch_R + bk_pad) * ftx + dn_b * fnx, z_sill - 0.05,
                    niche_w[1] + (arch_R + bk_pad) * ftz + dn_b * fnz)
        b_a2 = to_l(sc, niche_w[0] + (arch_R + bk_pad) * ftx + dn_b * fnx, z_spring + arch_R + 0.10,
                    niche_w[1] + (arch_R + bk_pad) * ftz + dn_b * fnz)
        b_a3 = to_l(sc, niche_w[0] + (-arch_R - bk_pad) * ftx + dn_b * fnx, z_spring + arch_R + 0.10,
                    niche_w[1] + (-arch_R - bk_pad) * ftz + dn_b * fnz)
        add_quad_outward(sc, b_a0, b_a1, b_a2, b_a3, "tuffstone_recess",
                         (fnx, -fnz, 0.0), uv_scale=4.0)
        # Curved semicircular vault intrados receding from proud arch face (dn_f) to dark back (dn_b)
        n_sof = 8
        for si_ in range(n_sof):
            ta = math.pi * (si_ / n_sof)
            tb = math.pi * ((si_ + 1) / n_sof)
            tm = 0.5 * (ta + tb)
            ua, ub = arch_R * math.cos(ta), arch_R * math.cos(tb)
            za, zb = z_spring + arch_R * math.sin(ta), z_spring + arch_R * math.sin(tb)
            fa0 = to_l(sc, niche_w[0] + ua * ftx + dn_f * fnx, za, niche_w[1] + ua * ftz + dn_f * fnz)
            fb0 = to_l(sc, niche_w[0] + ub * ftx + dn_f * fnx, zb, niche_w[1] + ub * ftz + dn_f * fnz)
            fa1 = to_l(sc, niche_w[0] + ua * ftx + dn_b * fnx, za, niche_w[1] + ua * ftz + dn_b * fnz)
            fb1 = to_l(sc, niche_w[0] + ub * ftx + dn_b * fnx, zb, niche_w[1] + ub * ftz + dn_b * fnz)
            # Inward radial soffit normal in Blender local
            hint_l = (-math.cos(tm) * ftx, math.cos(tm) * ftz, -math.sin(tm))
            add_quad_outward(sc, fa0, fb0, fb1, fa1, "tuffstone_weathered", hint_l, uv_scale=4.0)
        # Vertical jamb reveals inside the niche opening (sill -> spring line)
        for sgn_j, hint_u in ((-1.0, 1.0), (1.0, -1.0)):
            uj = sgn_j * arch_R
            wx_j = niche_w[0] + uj * ftx
            wz_j = niche_w[1] + uj * ftz
            j_fb = to_l(sc, wx_j + dn_f * fnx, z_sill, wz_j + dn_f * fnz)
            j_ft = to_l(sc, wx_j + dn_f * fnx, z_spring, wz_j + dn_f * fnz)
            j_bt = to_l(sc, wx_j + dn_b * fnx, z_spring, wz_j + dn_b * fnz)
            j_bb = to_l(sc, wx_j + dn_b * fnx, z_sill, wz_j + dn_b * fnz)
            add_quad_outward(sc, j_fb, j_ft, j_bt, j_bb, "tuffstone_dark",
                             (hint_u * ftx, -hint_u * ftz, 0.0), uv_scale=4.0)
        # Niche sill ledge + carved impost capitals at spring line on the proud arch face
        face_c = (grot_x + off * ftx + 3.38 * fnx, grot_z + off * ftz + 3.38 * fnz)
        u_loc = (-ftx, ftz, 0.0)
        v_loc = (0.0, 0.0, 1.0)
        w_loc = _norm(_cross(u_loc, v_loc))
        add_obox(sc, to_l(sc, niche_w[0] + (dn_f + 0.05) * fnx, z_sill - 0.10,
                          niche_w[1] + (dn_f + 0.05) * fnz),
                 u_loc, v_loc, w_loc,
                 hu=arch_R + 0.36, hv=0.16, hw=0.24, mat="tuffstone_step", uv_scale=3.5)
        for ps_imp in (-1.0, 1.0):
            ix_imp = face_c[0] + ps_imp * (arch_R + 0.28) * ftx
            iz_imp = face_c[1] + ps_imp * (arch_R + 0.28) * ftz
            add_obox(sc, to_l(sc, ix_imp, z_spring - 0.14, iz_imp),
                     u_loc, v_loc, w_loc,
                     hu=0.46, hv=0.20, hw=0.80, mat="tuffstone_balustrade", uv_scale=3.0)
        # Radiating carved arch voussoirs around the semicircle on proud arch face
        n_v = 7 if not is_central else 9
        for vi in range(n_v):
            th = math.pi * ((vi + 0.5) / n_v)
            r_v = arch_R + 0.28
            vu = face_c[0] + r_v * math.cos(th) * ftx
            vz = face_c[1] + r_v * math.cos(th) * ftz
            add_obox(sc, to_l(sc, vu, z_spring + r_v * math.sin(th), vz),
                     u_loc, v_loc, w_loc,
                     hu=0.42, hv=0.30, hw=0.58,
                     mat="tuffstone_balustrade" if vi == n_v // 2 else "tuffstone_step",
                     uv_scale=3.0)
        # Cycle 13: carved springer wedges closing the join between the first/last voussoirs
        # and the impost capitals at θ≈0 / θ≈π on both sides of the semicircular arch.
        for ps_spr in (1.0, -1.0):
            th_s = (0.045 if ps_spr > 0 else math.pi - 0.045)
            r_s = arch_R + 0.28
            su = face_c[0] + r_s * math.cos(th_s) * ftx
            sz = face_c[1] + r_s * math.cos(th_s) * ftz
            rad_ax = tuple(math.cos(th_s) * u_loc[j] + math.sin(th_s) * v_loc[j] for j in range(3))
            tan_ax = tuple(-math.sin(th_s) * u_loc[j] + math.cos(th_s) * v_loc[j] for j in range(3))
            add_obox(sc, to_l(sc, su, z_spring + r_s * math.sin(th_s), sz),
                     rad_ax, tan_ax, w_loc,
                     hu=0.40, hv=0.26, hw=0.62,
                     mat="tuffstone_balustrade", uv_scale=3.0)
        # Flanking rustic piers + projecting keystone with carved crest block
        for ps in (-1.0, 1.0):
            px = face_c[0] + ps * (arch_R + 0.62) * ftx
            pz = face_c[1] + ps * (arch_R + 0.62) * ftz
            add_obox(sc, to_l(sc, px, 0.5 * (z_sill + z_spring), pz),
                     u_loc, v_loc, w_loc,
                     hu=0.52, hv=0.5 * (z_spring - z_sill) + 0.2, hw=0.72,
                     mat="tuffstone_step", uv_scale=3.5)
        add_obox(sc, to_l(sc, face_c[0], z_spring + arch_R + 0.42, face_c[1]),
                 u_loc, v_loc, w_loc,
                 hu=0.58, hv=0.64, hw=0.84, mat="tuffstone_balustrade", uv_scale=3.0)
        add_obox(sc, to_l(sc, face_c[0] + 0.06 * fnx, z_spring + arch_R + 1.12, face_c[1] + 0.06 * fnz),
                 u_loc, v_loc, w_loc,
                 hu=0.34, hv=0.20, hw=0.30, mat="tuffstone_cartouche", uv_scale=3.0)
        # Central grotto bright fountain jet/water curtain spilling into basin
        if is_central:
            jet_x = face_c[0] + 0.8 * fnx
            jet_z = face_c[1] + 0.8 * fnz
            jl = to_l(sc, jet_x, 0.0, jet_z)
            # Cycle 14: tapered multi-stage cascading jet plume (broad billowing foot -> narrower
            # upper column -> tapering foam neck -> aerated crown) replacing the uniform cylinder.
            jet_nodes = [
                (to_l(sc, jet_x, y_g + 0.70, jet_z), 1.18, 1.12),
                (to_l(sc, jet_x + 0.04, y_g + 1.45, jet_z - 0.02), 1.24, 1.16),
                (to_l(sc, jet_x + 0.02, y_g + 2.45, jet_z), 0.98, 0.92),
                (to_l(sc, jet_x - 0.03, y_g + 3.60, jet_z + 0.02), 0.78, 0.74),
                (to_l(sc, jet_x, y_g + 4.70, jet_z), 0.60, 0.58),
                (to_l(sc, jet_x + 0.02, y_g + 5.65, jet_z), 0.44, 0.43),
                (to_l(sc, jet_x, y_g + 6.45, jet_z), 0.36, 0.36),
            ]
            add_tube_loft(sc, jet_nodes, "cascade_water", segs=10)
            # Bright aerated inner foam core rising through the plume + breaking crown
            core_nodes = [
                (to_l(sc, jet_x + 0.02, y_g + 0.85, jet_z - 0.03), 0.66, 0.62),
                (to_l(sc, jet_x - 0.02, y_g + 2.60, jet_z + 0.02), 0.52, 0.50),
                (to_l(sc, jet_x + 0.03, y_g + 4.40, jet_z), 0.34, 0.33),
                (to_l(sc, jet_x, y_g + 5.95, jet_z), 0.26, 0.26),
                (to_l(sc, jet_x, y_g + 7.05, jet_z), 0.20, 0.20),
            ]
            add_tube_loft(sc, core_nodes, "cascade_foam", segs=8)
            # Vertical sheet cascade ribs down the front face of the plume (render whitewater flow)
            rng_jet = random.Random(24014)
            for jr in range(7):
                jr_u = -0.78 + jr * (1.56 / 6.0) + rng_jet.uniform(-0.07, 0.07)
                jr_w = rng_jet.uniform(0.10, 0.18)
                jr_h0 = y_g + rng_jet.uniform(0.85, 1.35)
                jr_h1 = y_g + rng_jet.uniform(5.1, 6.2)
                # Offset along facade tangent ft, lifted ~0.88 m proud along outward normal fn
                cx_r = jet_x + jr_u * 0.86 * ftx + 0.86 * fnx
                cz_r = jet_z + jr_u * 0.86 * ftz + 0.86 * fnz
                pa = to_l(sc, cx_r - jr_w * ftx, jr_h0, cz_r - jr_w * ftz)
                pb = to_l(sc, cx_r + jr_w * ftx, jr_h0, cz_r + jr_w * ftz)
                pc = to_l(sc, cx_r + jr_w * ftx, jr_h1, cz_r + jr_w * ftz)
                pd = to_l(sc, cx_r - jr_w * ftx, jr_h1, cz_r - jr_w * ftz)
                add_quad_outward(sc, pa, pb, pc, pd,
                                 "cascade_foam_bright" if jr % 2 == 0 else "cascade_foam",
                                 (fnx, -fnz, 0.0), uv_scale=3.0)
            # Foaming crown & falling lateral spray lobes at the jet crest
            add_ellipsoid(sc, to_l(sc, jet_x, y_g + 7.18, jet_z), 0.72, 0.72, 0.62,
                          "cascade_foam", rings=4, segs=9)
            add_ellipsoid(sc, to_l(sc, jet_x + 0.42 * fnx, y_g + 7.42, jet_z + 0.42 * fnz), 0.40, 0.40, 0.54,
                          "cascade_foam_bright", rings=3, segs=7)
            for sj in range(4):
                sja = math.radians(38.0 + sj * 34.0)
                sx_s = jet_x + 0.85 * math.cos(sja) * fnx - 0.85 * math.sin(sja) * ftx
                sz_s = jet_z + 0.85 * math.cos(sja) * fnz - 0.85 * math.sin(sja) * ftz
                add_ellipsoid(sc, to_l(sc, sx_s, y_g + 6.85 - 0.10 * sj, sz_s),
                              0.30, 0.30, 0.44, "cascade_water", rings=3, segs=6)
            # Wide billowing splash collar where the plume plunges into the pool
            for sb_j in range(10):
                sba = 2.0 * math.pi * sb_j / 10.0
                bx_s = jet_x + 1.55 * math.cos(sba)
                bz_s = jet_z + 1.55 * math.sin(sba)
                add_ellipsoid(sc, to_l(sc, bx_s, y_g + 0.98 + 0.08 * (sb_j % 2), bz_s),
                              0.48, 0.46, 0.24,
                              "cascade_foam_bright" if sb_j % 3 == 0 else "cascade_foam",
                              rings=3, segs=6)

    # Heavy projecting rusticated cornice & attic parapet on top of Neptungrotte (aligned yaw_wall!)
    add_oriented_block(sc, grot_x + 0.35 * fnx, grot_z + 0.35 * fnz, yaw_wall,
                       length=36.2, width=7.4, z0_rel=y_g + 8.65, z1_rel=y_g + 9.45,
                       mat="tuffstone_step", uv_scale=4.0)
    add_oriented_block(sc, grot_x + 0.25 * fnx, grot_z + 0.25 * fnz, yaw_wall,
                       length=36.8, width=7.8, z0_rel=y_g + 9.45, z1_rel=y_g + 9.85,
                       mat="tuffstone_balustrade", uv_scale=4.0)
    # Attic parapet wall + stone finial urns along top
    add_oriented_block(sc, grot_x - 0.4 * fnx, grot_z - 0.4 * fnz, yaw_wall,
                       length=35.2, width=6.0, z0_rel=y_g + 9.85, z1_rel=y_g + 11.55,
                       mat="tuffstone_warm", uv_scale=4.0)
    for u_fin in (-14.5, -9.5, -4.5, 0.0, 4.5, 9.5, 14.5):
        # Place urns along facade tangent ft on top of attic parapet
        fx = grot_x - 0.4 * fnx + u_fin * ftx
        fz = grot_z - 0.4 * fnz + u_fin * ftz
        fl = to_l(sc, fx, 0.0, fz)
        # Extend urn pedestal stem down inside attic parapet wall (guaranteed grounded connection)
        sc.mesh.add_cylinder_world(fl[0], fl[1], y_g + 10.30, y_g + 12.15, 0.45,
                                   "tuffstone_step", segs=8, cap_top=True)
        add_ellipsoid(sc, to_l(sc, fx, y_g + 12.32, fz), 0.48, 0.48, 0.55,
                      "tuffstone_balustrade", rings=3, segs=7)

    # Neptune fountain statue pedestal + sculpted trident-bearing Neptune figure in pool.
    # Cycle 5: pedestal shaft re-toned to darker weathered tuffstone (with pale volutes & capital only)
    # so the oxidized bronze / verdigris / gilded-highlight Neptune figure pops cleanly off it.
    nc_loc = to_l(sc, ncx, 0.0, ncz)
    sc.mesh.add_cylinder_world(nc_loc[0], nc_loc[1], y_rel - 1.0, y_rel + 1.4, 4.6,
                               "tuffstone_basin", segs=20, cap_top=True)
    sc.mesh.add_cylinder_world(nc_loc[0], nc_loc[1], y_rel + 1.4, y_rel + 2.5, 3.6,
                               "tuffstone_step", segs=20, cap_top=True)
    sc.mesh.add_cylinder_world(nc_loc[0], nc_loc[1], y_rel + 2.5, y_rel + 5.6, 1.05,
                               "tuffstone_weathered", segs=12, cap_top=True)
    sc.mesh.add_cylinder_world(nc_loc[0], nc_loc[1], y_rel + 5.42, y_rel + 5.66, 1.30,
                               "tuffstone_step", segs=12, cap_top=True)
    sc.mesh.add_cylinder_world(nc_loc[0], nc_loc[1], y_rel + 4.10, y_rel + 4.30, 1.22,
                               "tuffstone_balustrade", segs=12, cap_top=True)
    # Carved shell-scroll volute brackets around pedestal collar
    for vi_b in range(8):
        vb_a = 2.0 * math.pi * vi_b / 8.0
        vbx, vbz = ncx + 2.15 * math.cos(vb_a), ncz + 2.15 * math.sin(vb_a)
        add_ellipsoid(sc, to_l(sc, vbx, y_rel + 2.05, vbz), 0.55, 0.55, 0.46,
                      "tuffstone_step" if vi_b % 2 == 0 else "tuffstone_balustrade", rings=3, segs=7)
    # Sculpted Neptune statue (contrapposto legs, muscular twisted torso, raised trident arm, sea-crown)
    # Cycle 5: oxidized bronze body, mid-bronze torso, luminous verdigris patina highlights & warm
    # gilded-bronze accents on shoulders, crown, trident prongs & sweeping hand.
    # Sculpted feet planted on pedestal capital + higher-segment planted/forward legs (bronze)
    add_ellipsoid(sc, to_l(sc, ncx - 0.34, y_rel + 5.70, ncz - 0.24), 0.32, 0.40, 0.24,
                  "neptune_bronze", rings=3, segs=9)
    add_ellipsoid(sc, to_l(sc, ncx + 0.38, y_rel + 5.70, ncz + 0.26), 0.32, 0.40, 0.24,
                  "neptune_bronze", rings=3, segs=9)
    add_tube_loft(sc, [
        (to_l(sc, ncx - 0.34, y_rel + 5.62, ncz - 0.22), 0.28, 0.28),
        (to_l(sc, ncx - 0.40, y_rel + 5.98, ncz - 0.20), 0.34, 0.33),
        (to_l(sc, ncx - 0.42, y_rel + 6.35, ncz - 0.17), 0.40, 0.38),
        (to_l(sc, ncx - 0.28, y_rel + 6.78, ncz - 0.10), 0.44, 0.42),
    ], "neptune_bronze", segs=10)
    add_tube_loft(sc, [
        (to_l(sc, ncx + 0.38, y_rel + 5.62, ncz + 0.24), 0.28, 0.28),
        (to_l(sc, ncx + 0.44, y_rel + 5.98, ncz + 0.26), 0.35, 0.34),
        (to_l(sc, ncx + 0.46, y_rel + 6.35, ncz + 0.26), 0.42, 0.40),
        (to_l(sc, ncx + 0.26, y_rel + 6.78, ncz + 0.10), 0.44, 0.42),
    ], "neptune_bronze", segs=10)
    # Hip/waist block + muscular twisted V-taper torso (broad shoulders, narrower athletic waist)
    add_ellipsoid(sc, to_l(sc, ncx, y_rel + 6.96, ncz), 0.74, 0.62, 0.52,
                  "neptune_bronze_mid", rings=5, segs=12)
    add_tube_loft(sc, [
        (to_l(sc, ncx + 0.02, y_rel + 6.88, ncz), 0.68, 0.58),
        (to_l(sc, ncx + 0.08, y_rel + 7.28, ncz), 0.63, 0.53),
        (to_l(sc, ncx + 0.14, y_rel + 7.62, ncz), 0.57, 0.47),
        (to_l(sc, ncx + 0.24, y_rel + 8.05, ncz), 0.86, 0.64),
        (to_l(sc, ncx + 0.36, y_rel + 8.50, ncz), 1.00, 0.68),
        (to_l(sc, ncx + 0.44, y_rel + 8.86, ncz), 1.06, 0.62),
        (to_l(sc, ncx + 0.48, y_rel + 9.14, ncz), 0.52, 0.44),
    ], "neptune_bronze_mid", segs=14)
    # Broad deltoid shoulders (luminous patina) + sculpted pectoral / clavicle highlights
    add_ellipsoid(sc, to_l(sc, ncx + 0.44, y_rel + 8.88, ncz - 0.98), 0.52, 0.50, 0.48,
                  "neptune_patina", rings=4, segs=10)
    add_ellipsoid(sc, to_l(sc, ncx + 0.44, y_rel + 8.88, ncz + 0.98), 0.52, 0.50, 0.48,
                  "neptune_patina", rings=4, segs=10)
    add_ellipsoid(sc, to_l(sc, ncx + 0.86, y_rel + 8.46, ncz - 0.30), 0.38, 0.45, 0.42,
                  "neptune_patina", rings=4, segs=9)
    add_ellipsoid(sc, to_l(sc, ncx + 0.86, y_rel + 8.46, ncz + 0.30), 0.38, 0.45, 0.42,
                  "neptune_patina", rings=4, segs=9)
    # Neck column + head with brow/nose ridge
    add_tube_loft(sc, [
        (to_l(sc, ncx + 0.48, y_rel + 9.10, ncz), 0.36, 0.34),
        (to_l(sc, ncx + 0.50, y_rel + 9.46, ncz), 0.33, 0.31),
    ], "neptune_patina", segs=10)
    add_ellipsoid(sc, to_l(sc, ncx + 0.54, y_rel + 9.82, ncz), 0.54, 0.47, 0.58,
                  "neptune_patina", rings=6, segs=12)
    add_ellipsoid(sc, to_l(sc, ncx + 0.96, y_rel + 9.84, ncz), 0.20, 0.15, 0.30,
                  "neptune_bronze_mid", rings=3, segs=8)
    # Draped beard & braided chin locks (3 flowing bronze lofts down onto chest)
    add_ellipsoid(sc, to_l(sc, ncx + 0.86, y_rel + 9.54, ncz), 0.30, 0.40, 0.42,
                  "neptune_bronze", rings=4, segs=9)
    add_tube_loft(sc, [
        (to_l(sc, ncx + 0.96, y_rel + 9.52, ncz), 0.23, 0.23),
        (to_l(sc, ncx + 1.02, y_rel + 9.24, ncz), 0.16, 0.16),
        (to_l(sc, ncx + 1.04, y_rel + 8.98, ncz), 0.08, 0.08),
    ], "neptune_patina", segs=8)
    for bz_s in (-1.0, 1.0):
        add_tube_loft(sc, [
            (to_l(sc, ncx + 0.90, y_rel + 9.48, ncz + bz_s * 0.28), 0.17, 0.17),
            (to_l(sc, ncx + 0.94, y_rel + 9.24, ncz + bz_s * 0.33), 0.12, 0.12),
            (to_l(sc, ncx + 0.98, y_rel + 9.04, ncz + bz_s * 0.36), 0.06, 0.06),
        ], "neptune_patina", segs=7)
    # Flowing mane of hair locks down back & temples (sculpted silhouette)
    add_tube_loft(sc, [
        (to_l(sc, ncx + 0.34, y_rel + 9.98, ncz), 0.30, 0.30),
        (to_l(sc, ncx + 0.18, y_rel + 9.55, ncz), 0.22, 0.22),
        (to_l(sc, ncx + 0.12, y_rel + 9.05, ncz), 0.13, 0.13),
    ], "neptune_bronze", segs=9)
    for hz_s in (-1.0, 1.0):
        add_tube_loft(sc, [
            (to_l(sc, ncx + 0.40, y_rel + 9.92, ncz + hz_s * 0.36), 0.24, 0.24),
            (to_l(sc, ncx + 0.18, y_rel + 9.50, ncz + hz_s * 0.58), 0.18, 0.18),
            (to_l(sc, ncx + 0.14, y_rel + 9.04, ncz + hz_s * 0.68), 0.09, 0.09),
        ], "neptune_patina", segs=8)
    # Right arm raised high gripping trident shaft (deltoid -> bicep -> elbow -> forearm -> fist)
    add_tube_loft(sc, [
        (to_l(sc, ncx + 0.44, y_rel + 8.84, ncz - 0.94), 0.36, 0.34),
        (to_l(sc, ncx + 0.70, y_rel + 9.22, ncz - 1.16), 0.32, 0.31),
        (to_l(sc, ncx + 0.92, y_rel + 9.64, ncz - 1.22), 0.27, 0.27),
        (to_l(sc, ncx + 1.04, y_rel + 10.04, ncz - 1.18), 0.25, 0.25),
        (to_l(sc, ncx + 1.13, y_rel + 10.42, ncz - 1.14), 0.22, 0.22),
    ], "neptune_patina", segs=10)
    add_ellipsoid(sc, to_l(sc, ncx + 1.18, y_rel + 10.58, ncz - 1.11), 0.29, 0.27, 0.30,
                  "neptune_gold_highlight", rings=4, segs=9)
    # Left arm sweeping outward & down with gilded hand & spread fingers
    add_tube_loft(sc, [
        (to_l(sc, ncx + 0.44, y_rel + 8.82, ncz + 0.96), 0.36, 0.34),
        (to_l(sc, ncx + 0.66, y_rel + 8.48, ncz + 1.30), 0.31, 0.30),
        (to_l(sc, ncx + 0.82, y_rel + 8.12, ncz + 1.54), 0.27, 0.26),
        (to_l(sc, ncx + 0.96, y_rel + 7.72, ncz + 1.74), 0.24, 0.23),
        (to_l(sc, ncx + 1.02, y_rel + 7.48, ncz + 1.84), 0.22, 0.22),
    ], "neptune_patina", segs=10)
    add_ellipsoid(sc, to_l(sc, ncx + 1.06, y_rel + 7.38, ncz + 1.90), 0.27, 0.25, 0.30,
                  "neptune_gold_highlight", rings=4, segs=9)
    add_tube_loft(sc, [
        (to_l(sc, ncx + 1.10, y_rel + 7.30, ncz + 1.96), 0.16, 0.16),
        (to_l(sc, ncx + 1.18, y_rel + 7.12, ncz + 2.08), 0.10, 0.10),
    ], "neptune_gold_highlight", segs=7)
    # Crown of sea-reeds / coral crest with gilded centre & swept side horns
    for cr_i, cr_dz, cr_r in ((-0.32, 0.28, 0.17), (0.0, 0.40, 0.20), (0.32, 0.28, 0.17)):
        add_ellipsoid(sc, to_l(sc, ncx + 0.40, y_rel + 10.40 + cr_dz * 0.18, ncz + cr_dz), cr_r, cr_r, 0.32,
                      "neptune_gold_highlight" if cr_i == 1 else "neptune_patina", rings=3, segs=8)
    for hz_s in (-1.0, 1.0):
        add_tube_loft(sc, [
            (to_l(sc, ncx + 0.44, y_rel + 10.14, ncz + hz_s * 0.46), 0.17, 0.17),
            (to_l(sc, ncx + 0.38, y_rel + 10.36, ncz + hz_s * 0.62), 0.12, 0.12),
            (to_l(sc, ncx + 0.42, y_rel + 10.58, ncz + hz_s * 0.74), 0.06, 0.06),
        ], "neptune_patina", segs=7)
    # Dramatic hippocampus / sea-horse tail curling behind statue on left side (clear silhouette from rim!)
    add_tube_loft(sc, [
        (to_l(sc, ncx - 0.30, y_rel + 6.70, ncz + 0.40), 0.44, 0.42),
        (to_l(sc, ncx - 0.75, y_rel + 6.52, ncz + 0.95), 0.40, 0.36),
        (to_l(sc, ncx - 1.12, y_rel + 6.72, ncz + 1.42), 0.34, 0.30),
        (to_l(sc, ncx - 1.32, y_rel + 7.25, ncz + 1.70), 0.28, 0.25),
        (to_l(sc, ncx - 1.24, y_rel + 7.85, ncz + 1.72), 0.23, 0.21),
        (to_l(sc, ncx - 1.00, y_rel + 8.35, ncz + 1.55), 0.19, 0.17),
        (to_l(sc, ncx - 0.78, y_rel + 8.72, ncz + 1.30), 0.15, 0.14),
    ], "neptune_bronze_mid", segs=10)
    # Flared hippocamp fluke lobes + gilded tip (broad N-S/Up silhouette from east rim)
    add_ellipsoid(sc, to_l(sc, ncx - 0.68, y_rel + 9.08, ncz + 1.16), 0.14, 0.42, 0.62,
                  "neptune_patina", rings=4, segs=9)
    add_ellipsoid(sc, to_l(sc, ncx - 0.72, y_rel + 9.52, ncz + 1.22), 0.10, 0.24, 0.30,
                  "neptune_gold_highlight", rings=3, segs=8)
    add_ellipsoid(sc, to_l(sc, ncx - 0.88, y_rel + 8.80, ncz + 0.98), 0.12, 0.32, 0.42,
                  "neptune_bronze", rings=3, segs=8)
    # Dorsal fin ridge spines along outer curl of tail
    for (fx_t, fy_t, fz_t, fsz) in ((-0.86, 6.84, 1.10, 0.32), (-1.15, 7.18, 1.52, 0.34),
                                   (-1.22, 7.68, 1.72, 0.32), (-1.06, 8.16, 1.60, 0.28)):
        add_ellipsoid(sc, to_l(sc, ncx + fx_t, y_rel + fy_t, ncz + fz_t), 0.15, 0.19, fsz,
                      "neptune_patina", rings=3, segs=7)
    # Secondary coiled sea-tail on right/rear flank balancing the silhouette
    add_tube_loft(sc, [
        (to_l(sc, ncx - 0.25, y_rel + 6.62, ncz - 0.52), 0.36, 0.34),
        (to_l(sc, ncx - 0.62, y_rel + 6.30, ncz - 1.02), 0.32, 0.30),
        (to_l(sc, ncx - 0.98, y_rel + 6.40, ncz - 1.38), 0.27, 0.25),
        (to_l(sc, ncx - 1.14, y_rel + 6.85, ncz - 1.50), 0.22, 0.20),
        (to_l(sc, ncx - 1.04, y_rel + 7.35, ncz - 1.44), 0.18, 0.16),
        (to_l(sc, ncx - 0.88, y_rel + 7.66, ncz - 1.28), 0.14, 0.13),
    ], "neptune_bronze_mid", segs=10)
    add_ellipsoid(sc, to_l(sc, ncx - 0.78, y_rel + 7.90, ncz - 1.14), 0.12, 0.34, 0.42,
                  "neptune_patina", rings=3, segs=8)
    add_ellipsoid(sc, to_l(sc, ncx - 0.76, y_rel + 8.24, ncz - 1.12), 0.09, 0.20, 0.24,
                  "neptune_gold_highlight", rings=3, segs=7)
    # Trident shaft, ferrule rings, cross-bar & crisp three-prong crown (gilded highlights)
    # Cycle 9: thickened shaft/prongs, raised crown + taller side prongs and gilded bracers
    # so the trident silhouette punches cleanly against the shadowed grotto from rim distance.
    add_box_between(sc, to_l(sc, ncx + 1.06, y_rel + 4.85, ncz - 1.20),
                    to_l(sc, ncx + 1.26, y_rel + 12.02, ncz - 1.05), 0.30, 0.30, "neptune_bronze")
    for ferr_y, ferr_x, ferr_z in ((6.15, 1.11, -1.19), (10.86, 1.25, -1.06), (11.86, 1.26, -1.05)):
        add_ellipsoid(sc, to_l(sc, ncx + ferr_x, y_rel + ferr_y, ncz + ferr_z), 0.24, 0.24, 0.19,
                      "neptune_gold_highlight", rings=3, segs=8)
    # Horizontal cross-bar under prongs
    add_box_between(sc, to_l(sc, ncx + 1.20, y_rel + 11.02, ncz - 1.74),
                    to_l(sc, ncx + 1.28, y_rel + 11.16, ncz - 0.36), 0.27, 0.27, "neptune_gold_highlight")
    # Central taller prong + curved side prongs with gilded barbed tips
    add_box_between(sc, to_l(sc, ncx + 1.24, y_rel + 11.04, ncz - 1.05),
                    to_l(sc, ncx + 1.29, y_rel + 12.70, ncz - 1.05), 0.25, 0.25, "neptune_gold_highlight")
    add_ellipsoid(sc, to_l(sc, ncx + 1.30, y_rel + 12.78, ncz - 1.05), 0.17, 0.17, 0.28,
                  "neptune_gold_highlight", rings=3, segs=8)
    for pr_off in (-0.62, 0.62):
        add_box_between(sc, to_l(sc, ncx + 1.24, y_rel + 11.06, ncz - 1.05 + pr_off),
                        to_l(sc, ncx + 1.30, y_rel + 12.06, ncz - 1.05 + pr_off * 1.22), 0.23, 0.23,
                        "neptune_patina")
        add_box_between(sc, to_l(sc, ncx + 1.30, y_rel + 12.06, ncz - 1.05 + pr_off * 1.22),
                        to_l(sc, ncx + 1.33, y_rel + 12.36, ncz - 1.05 + pr_off * 1.16), 0.21, 0.21,
                        "neptune_gold_highlight")
        add_ellipsoid(sc, to_l(sc, ncx + 1.34, y_rel + 12.46, ncz - 1.05 + pr_off * 1.16), 0.15, 0.15, 0.26,
                      "neptune_gold_highlight", rings=3, segs=7)
    # Gilded bracer bands on the raised trident forearm + gilt pauldron edge (sun-catching accent)
    for (br_y, br_x, br_z) in ((9.84, 0.99, -1.20), (10.24, 1.09, -1.16)):
        add_ellipsoid(sc, to_l(sc, ncx + br_x, y_rel + br_y, ncz + br_z), 0.27, 0.27, 0.14,
                      "neptune_gold_highlight", rings=3, segs=8)
    add_ellipsoid(sc, to_l(sc, ncx + 0.44, y_rel + 9.26, ncz - 0.98), 0.38, 0.30, 0.22,
                  "neptune_gold_highlight", rings=3, segs=8)
    # Cycle 5: replace 4 straight 2-segment box jets with graceful parabolic multi-stream water spray arcs.
    # 8 radial main arcs (alternating reach/height) + 8 shorter accent streams, each sampled along a true
    # parabola with tapering stream thickness and bright aerated foam tips splashing into the pool.
    def add_spray_arc(sc_obj, ncx_w, ncz_w, y0_abs, ja, r0, r1, h_peak, width0, mat_a, mat_b, n_seg=7):
        pts = []
        for k in range(n_seg + 1):
            t = k / n_seg
            # launch slightly upward then accelerate down under gravity
            rr = r0 + (r1 - r0) * t
            yy = y0_abs + (0.88 + (h_peak - 0.88) * math.sin(math.pi * t) * (1.0 - 0.18 * t))
            if k == n_seg:
                yy = y0_abs + 0.86
            pts.append((ncx_w + rr * math.cos(ja), yy, ncz_w + rr * math.sin(ja)))
        for k in range(n_seg):
            p0_l = to_l(sc_obj, pts[k][0], pts[k][1], pts[k][2])
            p1_l = to_l(sc_obj, pts[k + 1][0], pts[k + 1][1], pts[k + 1][2])
            t_mid = (k + 0.5) / n_seg
            th = width0 * (1.0 - 0.42 * t_mid)
            add_box_between(sc_obj, p0_l, p1_l, th, th,
                            mat_a if (k < n_seg // 2) else mat_b)
        # Splash droplets / foam crown where arc plunges into the pool
        ex, ez = pts[-1][0], pts[-1][2]
        add_ellipsoid(sc_obj, to_l(sc_obj, ex, y0_abs + 0.94, ez), 0.34, 0.30, 0.26, "cascade_foam_bright", rings=3, segs=6)
        add_ellipsoid(sc_obj, to_l(sc_obj, ex + 0.22 * math.cos(ja), y0_abs + 1.10, ez + 0.22 * math.sin(ja)),
                      0.18, 0.16, 0.20, "cascade_foam", rings=3, segs=5)

    for jt_n in range(8):
        ja = math.radians(12.0 + jt_n * 45.0)
        if jt_n % 2 == 0:
            r0_j, r1_j, hpk_j, w_j = 2.05, 9.4, 3.35, 0.085
            add_spray_arc(sc, ncx, ncz, y_rel, ja, r0_j, r1_j, hpk_j, w_j, "cascade_foam_bright", "cascade_foam", n_seg=7)
            # companion inner stream slightly offset and higher for multi-stream richness
            ja2 = ja + math.radians(7.5)
            add_spray_arc(sc, ncx, ncz, y_rel, ja2, 2.25, 6.8, 2.85, 0.065, "cascade_foam_bright", "cascade_water", n_seg=6)
        else:
            ja2 = ja + math.radians(22.5)
            add_spray_arc(sc, ncx, ncz, y_rel, ja2, 2.15, 7.9, 2.55, 0.070, "cascade_foam", "cascade_water", n_seg=6)
    # Low bubbling foam collar of splash crowns all around the pedestal collar (grounds the arcs)
    for sb in range(12):
        sb_a = 2.0 * math.pi * sb / 12.0
        sx_, sz_ = ncx + 3.55 * math.cos(sb_a), ncz + 3.55 * math.sin(sb_a)
        add_ellipsoid(sc, to_l(sc, sx_, y_rel + 1.18, sz_), 0.44, 0.36, 0.20,
                      "cascade_foam_bright" if sb % 3 == 0 else "cascade_foam", rings=3, segs=6)

    # --- 3. Besucherzentrum Herkules (x = -795.8..-736.2, z = -7175.9..-7156.1, h = 11.97m) ---
    bz_x, bz_z = -761.7, -7166.5
    y_b = sc.ground_y(bz_x, bz_z) - base_y
    bz_yaw = math.radians(8.0)
    add_oriented_block(sc, bz_x - 4.0, bz_z + 0.5, bz_yaw, length=54.0, width=16.5,
                       z0_rel=y_b - 5.0, z1_rel=y_b + 8.6, mat="sandstone_paver", uv_scale=5.0)
    # Stone masonry plinth & architectural stone entrance piers (inset on NE/plaza side clear of SW road!)
    add_oriented_block(sc, bz_x + 5.0, bz_z + 3.0, bz_yaw, length=42.0, width=9.8,
                       z0_rel=y_b - 5.0, z1_rel=y_b + 0.55, mat="tuffstone_basin", uv_scale=5.0)
    # Full-width glazed curtain wall with crisp vertical stone/metal mullions
    add_oriented_block(sc, bz_x - 3.0, bz_z - 4.2, bz_yaw, length=42.0, width=1.4,
                       z0_rel=y_b + 0.4, z1_rel=y_b + 7.6, mat="glass_dark_plaza", uv_scale=4.0)
    add_oriented_block(sc, bz_x - 2.2, bz_z + 4.6, bz_yaw, length=38.0, width=1.1,
                       z0_rel=y_b + 0.5, z1_rel=y_b + 7.4, mat="glass_dark_plaza", uv_scale=4.0)
    # Vertical glazing mullions across south curtain wall
    for m_i in range(-9, 10):
        mx, mz = bz_x - 3.0 + m_i * 2.35, bz_z - 4.9
        add_oriented_block(sc, mx, mz, bz_yaw, length=0.24, width=0.30,
                           z0_rel=y_b + 0.4, z1_rel=y_b + 7.6, mat="DarkMetalFrameDE", uv_scale=3.0)
    # Horizontal transom band mid-height on glass wall
    add_oriented_block(sc, bz_x - 3.0, bz_z - 4.85, bz_yaw, length=42.2, width=0.26,
                       z0_rel=y_b + 4.10, z1_rel=y_b + 4.32, mat="DarkMetalFrameDE", uv_scale=3.0)
    # Entrance canopy + bronze/copper fascia sign band ("BESUCHERZENTRUM HERKULES")
    add_oriented_block(sc, bz_x - 2.0, bz_z - 7.2, bz_yaw, length=16.5, width=5.2,
                       z0_rel=y_b + 4.45, z1_rel=y_b + 4.85, mat="roof_copper_dark", uv_scale=4.0)
    add_oriented_block(sc, bz_x - 2.0, bz_z - 9.65, bz_yaw, length=17.8, width=0.62,
                       z0_rel=y_b + 4.50, z1_rel=y_b + 5.35, mat="sign_panel_dark", uv_scale=3.0)
    # Crisp white museum lettering blocks on signage fascia
    for ch_i in range(11):
        cx_ch = bz_x - 2.0 + (ch_i - 5.0) * 1.28
        add_oriented_block(sc, cx_ch - 0.35, bz_z - 9.82, bz_yaw, length=0.72, width=0.12,
                           z0_rel=y_b + 4.68, z1_rel=y_b + 5.18, mat="sign_text_white", uv_scale=3.0)
    for ch_i in range(7):
        cx_ch = bz_x - 2.0 + (ch_i - 3.0) * 1.05
        add_oriented_block(sc, cx_ch - 0.15, bz_z - 5.42, bz_yaw, length=0.42, width=0.10,
                           z0_rel=y_b + 7.75, z1_rel=y_b + 8.18, mat="sign_text_white", uv_scale=3.0)
    # Sweeping dark oxidized-copper roof + clerestory lantern monitor with skylights
    add_oriented_block(sc, bz_x - 3.5, bz_z - 0.2, bz_yaw, length=58.5, width=21.0,
                       z0_rel=y_b + 8.6, z1_rel=y_b + 10.6, mat="roof_copper_dark", uv_scale=6.0)
    add_oriented_block(sc, bz_x - 8.0, bz_z + 0.8, bz_yaw, length=34.0, width=12.5,
                       z0_rel=y_b + 10.6, z1_rel=y_b + 12.2, mat="roof_copper_dark", uv_scale=5.0)
    # Roof clerestory skylight strip
    add_oriented_block(sc, bz_x - 6.5, bz_z - 4.3, bz_yaw, length=24.0, width=1.8,
                       z0_rel=y_b + 10.65, z1_rel=y_b + 11.15, mat="glass_dark_plaza", uv_scale=4.0)
    # Roof standing-seam ribs
    for rb_i in range(-10, 11):
        rx_r, rz_r = bz_x - 3.5 + rb_i * 2.7 * 0.99, bz_z - 0.2 + rb_i * 2.7 * 0.14
        add_oriented_block(sc, rx_r, rz_r, bz_yaw, length=0.18, width=21.1,
                           z0_rel=y_b + 10.58, z1_rel=y_b + 10.74, mat="DarkMetalFrameDE", uv_scale=3.0)
    # Flagpoles beside summit plaza (3 tall stainless flagpoles)
    for fp_x, fp_z in ((-706.0, -7176.0), (-701.0, -7176.5), (-696.0, -7177.0)):
        if not sc.is_asphalt(fp_x, fp_z):
            fy = sc.ground_y(fp_x, fp_z) - base_y
            fl = to_l(sc, fp_x, 0.0, fp_z)
            sc.mesh.add_cylinder_world(fl[0], fl[1], fy - 2.0, fy + 9.5, 0.10, "WhiteFrameDE", segs=6, cap_top=True)
            sc.mesh.add_cylinder_world(fl[0], fl[1], fy - 2.0, fy + 0.35, 0.32, "tuffstone_step", segs=8, cap_top=True)
    # Summit paved terrace plaza & steps in front of Besucherzentrum
    add_oriented_block(sc, bz_x + 12.0, bz_z - 12.0, math.radians(15.0), length=28.0, width=16.0,
                       z0_rel=y_b - 5.5, z1_rel=y_b + 0.85, mat="sandstone_paver", uv_scale=5.0)
    for st_i in range(4):
        y_st = y_b - 0.1 - st_i * 0.34
        add_oriented_block(sc, bz_x + 26.5 + st_i * 0.9, bz_z - 15.5, math.radians(15.0),
                           length=1.0, width=12.0, z0_rel=y_st - 4.0, z1_rel=y_st + 0.15,
                           mat="tuffstone_step", uv_scale=4.0)
    # Summit park handrail posts descending along NW path toward cascade overlook (buried -2m)
    for px, pz in ((-735, -7152), (-732, -7145), (-728, -7138), (-725, -7131)):
        if not sc.is_asphalt(px, pz):
            gy_p = sc.ground_y(px, pz) - base_y
            pl = to_l(sc, px, 0.0, pz)
            sc.mesh.add_cylinder_world(pl[0], pl[1], gy_p - 2.0, gy_p + 1.05, 0.11,
                                       "DarkMetalFrameDE", segs=6, cap_top=True)
            add_ellipsoid(sc, to_l(sc, px, gy_p + 1.12, pz), 0.16, 0.16, 0.16,
                          "tuffstone_step", rings=3, segs=6)
    # Summit parking lot guardrail posts along east parking rim (buried -2m)
    for gr_x in range(-725, -670, 6):
        gy_r = sc.ground_y(gr_x, -7192.0) - base_y
        if not sc.is_asphalt(gr_x, -7192.0):
            gl = to_l(sc, gr_x, 0.0, -7192.0)
            sc.mesh.add_cylinder_world(gl[0], gl[1], gy_r - 2.0, gy_r + 1.0, 0.12,
                                       "DarkMetalFrameDE", segs=6, cap_top=True)

    # --- 3b. Besucherzentrum terrace bistro (tables, chairs & parasols on asphalt-free summit plaza) ---
    slab_top = y_b + 0.85
    scx, scz = bz_x + 12.0, bz_z - 12.0
    syaw = math.radians(15.0)

    def _terrace_pt(u, v):
        return (scx + u * math.cos(syaw) - v * math.sin(syaw),
                scz + u * math.sin(syaw) + v * math.cos(syaw))

    terrace_tables = [
        (-9.4, 5.6, 15.0, "bistro_umbrella_cream"),
        (-6.0, 5.6, 50.0, "bistro_umbrella_red"),
        (-8.5, 3.3, 35.0, "bistro_umbrella_red"),
        (-5.9, 3.0, 75.0, "bistro_umbrella_cream"),
        # Cycle 10: second terrace bistro cluster east of the main seating group
        (-4.2, 4.8, 20.0, "bistro_umbrella_cream"),
        (-1.4, 4.6, 65.0, "bistro_umbrella_red"),
        (-4.0, 2.2, 40.0, "bistro_umbrella_red"),
        (-1.2, 2.0, 85.0, "bistro_umbrella_cream"),
    ]
    for (tu, tv, t_yaw_deg, umb_mat) in terrace_tables:
        tx, tz = _terrace_pt(tu, tv)
        gy_t = sc.ground_y(tx, tz) - base_y
        deck_y = min(slab_top, gy_t + 0.12) if (slab_top - gy_t) > 0.05 else (slab_top + 0.06)
        # Prefer sitting cleanly on slab top when slab is within 0.7m below terrace grade
        if 0.05 <= (slab_top - gy_t) <= 0.75:
            deck_y = slab_top + 0.02
        if sc.is_asphalt(tx, tz):
            continue
        tl_ = to_l(sc, tx, 0.0, tz)
        # Pedestal base, central column & round bistro table top (deeply grounded to slab/ground)
        sc.mesh.add_cylinder_world(tl_[0], tl_[1], deck_y - 1.2, deck_y + 0.04, 0.34,
                                   "DarkMetalFrameDE", segs=10, cap_top=True)
        sc.mesh.add_cylinder_world(tl_[0], tl_[1], deck_y + 0.04, deck_y + 0.72, 0.055,
                                   "DarkMetalFrameDE", segs=6, cap_top=True)
        sc.mesh.add_cylinder_world(tl_[0], tl_[1], deck_y + 0.72, deck_y + 0.78, 0.44,
                                   "tuffstone_balustrade" if ((int(abs(tu) * 10)) % 2 == 0) else "DarkMetalFrameDE",
                                   segs=14, cap_top=True)
        # Parasol pole rising through table center + tiered octagonal canopy + top finial
        sc.mesh.add_cylinder_world(tl_[0], tl_[1], deck_y - 0.1, deck_y + 2.72, 0.038,
                                   "DarkMetalFrameDE", segs=6, cap_top=True)
        # Canopy underside rim (flat octagonal ring skirt visual) & sculpted sloped umbrella roof cone
        sc.mesh.add_cylinder_world(tl_[0], tl_[1], deck_y + 2.24, deck_y + 2.30, 1.42,
                                   umb_mat, segs=8, cap_top=False)
        sc.mesh.add_cylinder_world(tl_[0], tl_[1], deck_y + 2.30, deck_y + 2.66, 1.08,
                                   umb_mat, segs=8, cap_top=False)
        sc.mesh.add_cylinder_world(tl_[0], tl_[1], deck_y + 2.66, deck_y + 2.92, 0.56,
                                   umb_mat, segs=8, cap_top=True)
        add_ellipsoid(sc, to_l(sc, tx, deck_y + 2.99, tz), 0.07, 0.07, 0.10,
                      "DarkMetalFrameDE", rings=3, segs=6)
        # 2-3 bistro chairs arranged around each table (skipped if a chair would touch asphalt)
        for ck in range(3):
            ca = math.radians(t_yaw_deg) + 2.0 * math.pi * ck / 3.0
            cx_c, cz_c = tx + 0.90 * math.cos(ca), tz + 0.90 * math.sin(ca)
            if sc.is_asphalt(cx_c, cz_c):
                continue
            cl_ = to_l(sc, cx_c, 0.0, cz_c)
            # Chair seat disc + 4 slender steel legs + curved backrest post/rail (oriented toward table)
            sc.mesh.add_cylinder_world(cl_[0], cl_[1], deck_y - 0.6, deck_y + 0.44, 0.21,
                                       "bistro_umbrella_cream" if umb_mat == "bistro_umbrella_red" else "bistro_umbrella_red",
                                       segs=8, cap_top=True)
            for lgk in range(4):
                la = ca + math.radians(45.0 + lgk * 90.0)
                lx_l, lz_l = cx_c + 0.15 * math.cos(la), cz_c + 0.15 * math.sin(la)
                lgl = to_l(sc, lx_l, 0.0, lz_l)
                sc.mesh.add_cylinder_world(lgl[0], lgl[1], deck_y - 0.6, deck_y + 0.44, 0.022,
                                           "DarkMetalFrameDE", segs=5, cap_top=False)
            # Backrest (behind seat, away from table)
            bk_x, bk_z = cx_c + 0.19 * math.cos(ca), cz_c + 0.19 * math.sin(ca)
            bkl = to_l(sc, bk_x, 0.0, bk_z)
            sc.mesh.add_cylinder_world(bkl[0], bkl[1], deck_y + 0.44, deck_y + 0.86, 0.026,
                                       "DarkMetalFrameDE", segs=5, cap_top=True)
            sc.mesh.add_cylinder_world(bkl[0], bkl[1], deck_y + 0.62, deck_y + 0.84, 0.19,
                                       "bistro_umbrella_cream" if umb_mat == "bistro_umbrella_red" else "bistro_umbrella_red",
                                       segs=6, cap_top=True)

    # Two directional visitor signage pylons (dark steel double-post + panel + white lettering bars)
    for (px_s, pz_s, p_yaw) in ((-763.5, -7176.8, math.radians(195.0)), (-733.5, -7161.5, math.radians(15.0))):
        if sc.is_asphalt(px_s, pz_s):
            continue
        gy_s = sc.ground_y(px_s, pz_s) - base_y
        pl_ = to_l(sc, px_s, 0.0, pz_s)
        # Twin steel legs buried -1.8m
        for sgn_l in (-0.38, 0.38):
            lx_s = px_s + sgn_l * math.cos(p_yaw)
            lz_s = pz_s + sgn_l * math.sin(p_yaw)
            lsl = to_l(sc, lx_s, 0.0, lz_s)
            sc.mesh.add_cylinder_world(lsl[0], lsl[1], gy_s - 1.8, gy_s + 1.35, 0.055,
                                       "DarkMetalFrameDE", segs=6, cap_top=True)
        # Horizontal base foot bar + main dark sign panel + bronze top cap
        add_oriented_block(sc, px_s, pz_s, p_yaw, length=1.18, width=0.16,
                           z0_rel=gy_s + 1.18, z1_rel=gy_s + 2.92, mat="sign_panel_dark", uv_scale=3.0)
        add_oriented_block(sc, px_s, pz_s, p_yaw, length=1.24, width=0.22,
                           z0_rel=gy_s + 2.92, z1_rel=gy_s + 3.02, mat="roof_copper_dark", uv_scale=3.0)
        # White route/arrow & title bars on both faces (offset along panel normal)
        for face_sgn in (-1.0, 1.0):
            for bi_s, (bz_off, bw_s, bl_s) in enumerate(((2.58, 0.14, 0.92), (2.24, 0.10, 0.76),
                                                          (1.90, 0.10, 0.62), (1.46, 0.08, 0.36))):
                px_b = px_s - face_sgn * math.sin(p_yaw) * 0.09
                pz_b = pz_s + face_sgn * math.cos(p_yaw) * 0.09
                add_oriented_block(sc, px_b, pz_b, p_yaw, length=bl_s, width=0.035,
                                   z0_rel=gy_s + bz_off - bw_s * 0.5, z1_rel=gy_s + bz_off + bw_s * 0.5,
                                   mat="sign_text_white", uv_scale=3.0)

    # Summit parking lot edge curb stones & timber/metal rim guard markers (strictly clear of asphalt)
    for (cx_p, cz_p, c_len, c_yaw) in (
        (-707.2, -7188.6, 2.4, math.radians(84.0)),
        (-703.0, -7195.2, 5.0, math.radians(12.0)),
        (-682.0, -7193.5, 2.6, math.radians(60.0)),
    ):
        if sc.is_asphalt(cx_p, cz_p):
            continue
        gy_c = sc.ground_y(cx_p, cz_p) - base_y
        # Low granite curbstone rim (0.26m high, buried -1.2m) with alternating standing parking marker posts
        add_oriented_block(sc, cx_p, cz_p, c_yaw, length=c_len, width=0.24,
                           z0_rel=gy_c - 1.2, z1_rel=gy_c + 0.26, mat="tuffstone_step", uv_scale=4.0)
        for m_sgn in (-0.36, 0.36):
            mx_p = cx_p + m_sgn * c_len * math.cos(c_yaw)
            mz_p = cz_p + m_sgn * c_len * math.sin(c_yaw)
            if sc.is_asphalt(mx_p, mz_p):
                continue
            gy_m = sc.ground_y(mx_p, mz_p) - base_y
            ml_p = to_l(sc, mx_p, 0.0, mz_p)
            sc.mesh.add_cylinder_world(ml_p[0], ml_p[1], gy_m - 1.2, gy_m + 0.88, 0.07,
                                       "DarkMetalFrameDE", segs=6, cap_top=True)
            sc.mesh.add_cylinder_world(ml_p[0], ml_p[1], gy_m + 0.88, gy_m + 0.98, 0.085,
                                       "sign_text_white", segs=6, cap_top=True)

    # Cycle 9: summit parking median planting island — terrain-conforming stone kerb,
    # dark soil bed, 5 precast hex concrete planters with shrubs and 2 Parkscheinautomaten.
    # Axis follows the FSB median strip between the two parking aisles (yaw -23.5 deg),
    # probed clear of GM_ASPHALT across the full footprint (0 hits).
    med_yaw = math.radians(-23.5)
    med_ux, med_uz = math.cos(med_yaw), math.sin(med_yaw)
    med_nx, med_nz = -med_uz, med_ux
    med_p0 = (-691.0, -7190.0)
    med_s = 2.0

    def _med_pt(t_along, s_off):
        return (med_p0[0] + med_ux * t_along + med_nx * s_off,
                med_p0[1] + med_uz * t_along + med_nz * s_off)

    # 6 overlapping terrain-following kerb + planting-bed modules along t = 2..32
    n_med = 6
    seg_len = 5.0
    for mi in range(n_med):
        t_c = 2.6 + mi * (28.8 - 2.6) / (n_med - 1)
        mx_p, mz_p = _med_pt(t_c, med_s)
        if sc.is_asphalt(mx_p, mz_p):
            continue
        gy_m_seg = sc.ground_y(mx_p, mz_p) - base_y
        # Low tuffstone kerb wall (buried -1.8 m, 0.24 m proud)
        add_oriented_block(sc, mx_p, mz_p, med_yaw, length=seg_len + 0.35, width=2.66,
                           z0_rel=gy_m_seg - 1.8, z1_rel=gy_m_seg + 0.24,
                           mat="garden_wall_stone", uv_scale=4.0)
        # Molded granite coping cap
        add_oriented_block(sc, mx_p, mz_p, med_yaw, length=seg_len + 0.45, width=2.80,
                           z0_rel=gy_m_seg + 0.24, z1_rel=gy_m_seg + 0.34,
                           mat="tuffstone_step", uv_scale=4.0)
        # Dark soil planting bed inset
        add_oriented_block(sc, mx_p, mz_p, med_yaw, length=seg_len, width=2.26,
                           z0_rel=gy_m_seg + 0.20, z1_rel=gy_m_seg + 0.40,
                           mat="garden_soil", uv_scale=4.0)
        # Low clipped box-shrub ribbon tufts along both bed shoulders
        for su in (-1.55, 0.0, 1.55):
            sx_m, sz_m = _med_pt(t_c + su, med_s)
            if sc.is_asphalt(sx_m, sz_m):
                continue
            gy_s = sc.ground_y(sx_m, sz_m) - base_y
            add_ellipsoid(sc, to_l(sc, sx_m, gy_s + 0.62, sz_m), 0.34, 0.30, 0.30,
                          "garden_shrub", rings=3, segs=7)
    # 5 precast hex concrete planters with shrubs spaced along the median bed
    for pi_m, t_p in enumerate((5.0, 11.0, 17.0, 23.0, 29.0)):
        px_m, pz_m = _med_pt(t_p, med_s)
        if any(sc.is_asphalt(px_m + dx, pz_m + dz) for dx, dz in ((0, 0), (0.9, 0), (-0.9, 0), (0, 0.9), (0, -0.9))):
            continue
        try:
            furniture_de.add_hex_concrete_planter(
                sc, (px_m, pz_m), yaw=math.degrees(med_yaw) + pi_m * 31.0,
                radius=0.66, height=0.56, with_shrub=True, seed=70 + pi_m * 7,
                add_collider=False, name=f"ks024_park_planter_{pi_m+1}")
        except Exception as exc:
            print(f"[KS-024] planter {pi_m} skipped: {exc}")
    # 2 Parkscheinautomaten at the aisle entrance beside the median nose
    for mi_m, (mx_t, mz_t, myaw) in enumerate(((-706.4, -7171.6, 45.0), (-701.8, -7171.4, 45.0))):
        if any(sc.is_asphalt(mx_t + dx, mz_t + dz) for dx, dz in ((0, 0), (0.45, 0.45), (-0.45, -0.45), (0.45, -0.45), (-0.45, 0.45))):
            continue
        try:
            furniture_de.add_parking_meter_de(
                sc, (mx_t, mz_t), yaw=myaw, with_solar=True, add_collider=False,
                name=f"ks024_park_meter_{mi_m+1}")
        except Exception as exc:
            print(f"[KS-024] parking meter {mi_m} skipped: {exc}")


    # --- 4. Park benches & bollards (skip road-edge parking bays) ---
    bench_pts = [
        (-705.0, -7138.0), (-725.0, -7138.0), (-255.0, -7052.0), (-265.0, -7132.0),
    ]
    for idx, (bx, bz) in enumerate(bench_pts):
        if not sc.is_asphalt(bx, bz):
            furniture_de.add_german_park_bench(sc, (bx, bz), yaw=(idx * 45.0) % 180.0, length=1.8)

    for bx, bz in [(-710, -7168), (-702, -7168), (-694, -7168), (-686, -7168), (-678, -7168)]:
        if not sc.is_asphalt(bx, bz):
            furniture_de.add_stvo_bollard(sc, (bx, bz), yaw=0.0, style="drop_post")

    # --- 5. Native tree_*_lod1.glb park forest ---
    for wx, wz, sp, scl in [
        (-230, -7055, "oak", 1.35), (-215, -7068, "linden", 1.20), (-205, -7105, "oak", 1.30),
        (-222, -7142, "linden", 1.25), (-265, -7148, "conifer", 1.15), (-305, -7140, "oak", 1.30),
        (-335, -7125, "linden", 1.15), (-185, -7085, "birch", 1.05), (-190, -7125, "oak", 1.25),
        (-490, -7145, "oak", 1.25), (-450, -7165, "linden", 1.20), (-405, -7140, "oak", 1.30),
        (-360, -7160, "linden", 1.15), (-315, -7180, "oak", 1.20),
        (-790, -7145, "oak", 1.25), (-735, -7135, "linden", 1.20), (-705, -7125, "oak", 1.30),
        (-718, -7198, "linden", 1.15), (-760, -7200, "oak", 1.20), (-695, -7075, "linden", 1.25),
    ]:
        sc.add_tree((wx, wz), species=sp, scale=scl, yaw_deg=(wx * 37 + wz * 13) % 360.0)


def _add_lod2_building_clean(scene, bld, bbox, idx=0, wall_mat=None, roof=None, roof_mat=None,
                             win_style=None, with_shopfront=None, with_balconies=None, detail_tier="standard"):
    """Cycle 6: canonical-face copy of kbk.add_lod2_building (iterates canonical edge keys 0..n-1 once;
    the shared kit's bh.faces.keys() also yields int/cardinal aliases, which emitted duplicate windows)."""
    corners_raw, metrics = kbk.oriented_rect_from_poly(bld["polygon_world"])
    corners = kbk.shrink_rect_clear_of_asphalt(scene, corners_raw, bbox, margin_m=0.8)
    if corners is None:
        return None
    w_mat, r_type, r_mat, w_sty = kbk.pick_kassel_materials(bld, idx)
    wall_mat = wall_mat or w_mat
    roof = roof or r_type
    roof_mat = roof_mat or r_mat
    win_style = win_style or w_sty
    h_total = float(bld.get("height_m") or 10.0)
    roof_allowance = 2.6 if roof in ("gable", "hip") else 0.4
    wall_h = max(3.2, h_total - roof_allowance)
    floors = max(1, min(12, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.85, wall_h / floors))
    bname = kbk._ascii_clean(bld.get("name") or bld.get("id") or f"b_{idx}", 28).replace(" ", "_")
    bh = scene.add_building(
        corners, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
        wall_mat=wall_mat, plinth_h=0.65, mask=False, collider=True,
        name=f"b_{idx:03d}_{bname}",
    )
    cur_tris = scene.mesh.triangle_count()
    use_deep_primary = (cur_tris < (13000 if detail_tier == "hero" else 7500))
    canon = [str(i) for i in range(bh.n_edges)]
    longest_face = max(canon, key=lambda fk: bh.faces[fk]["L"]) if canon else None
    has_shop = with_shopfront if with_shopfront is not None else (
        bool(bld.get("shop_name")) or bld.get("building_type") in ("commercial", "retail", "mixed"))
    has_balc = with_balconies if with_balconies is not None else (
        use_deep_primary and floors >= 3 and bld.get("building_type") in ("apartments", "residential", "yes")
        and (idx % 4 == 0))
    for fk in canon:
        L = float(bh.faces[fk]["L"])
        if L < 3.6:
            continue
        is_prim = (fk == longest_face)
        bays = max(1, min(6 if is_prim else 4, int(round(L / (3.8 if is_prim else 4.8)))))
        win_floors = min(floors, 6)
        did_shop = False
        if is_prim and use_deep_primary:
            bh.add_window_grid(fk, floors=min(floors, 4), bays=min(bays, 5), style="casement_de", recess=0.10)
            if has_shop and floors >= 2 and L >= 6.8 and cur_tris < 10000:
                sign = kbk._ascii_clean(bld.get("shop_name") or bld.get("name") or "", 22)
                awning = [(152, 34, 34), (28, 68, 128), (34, 96, 54), (168, 112, 28), None][idx % 5]
                bh.add_shopfront(fk, ground_h=min(floor_h + 0.35, 3.65), sign_text=sign or None, awning_color=awning)
                did_shop = True
            if has_balc and bays >= 3 and floors >= 3:
                bh.add_balcony_stack(fk, bay_indices=[min(bays, 5) // 2], floors=[1, 2], depth=1.10,
                                     style="metal_railing", parapet_h=1.02, flowers="none")
        else:
            if is_prim and has_shop and floors >= 2 and L >= 6.8 and cur_tris < 14000:
                sign = kbk._ascii_clean(bld.get("shop_name") or bld.get("name") or "", 22)
                awning = [(152, 34, 34), (28, 68, 128), (34, 96, 54), (168, 112, 28), None][idx % 5]
                bh.add_shopfront(fk, ground_h=min(floor_h + 0.35, 3.65), sign_text=sign or None, awning_color=awning)
                did_shop = True
            kbk._emit_compact_facade_windows(scene, bh, fk, floors=win_floors, bays=bays, with_shop_ground=did_shop)
    bh._used_deep_primary = bool(use_deep_primary)
    bh._longest_face = longest_face
    return bh


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    base_y = gt["fsb"]["elevation"]["anchor_y"]

    bld_a, bld_b, bld_c, bld_d = [], [], [], []
    seen_centers = []
    seen_polys = set()
    for b in gt["buildings"]:
        cid = str(b["id"])
        if "t9I4" in cid or b["height_m"] > 50.0:
            continue  # Herkules bespoke
        if cid.startswith("relation/") or "499181969" in cid:
            continue  # duplicates
        if "t9HR" in cid or "010fhF" in cid:
            continue  # Vexiergrotte & Besucherzentrum bespoke
        if b.get("area_m2", 0) < 25.0:
            continue  # skip tiny garden sheds/garages < 25 m2
        cx, cz = b["cx"], b["cz"]
        if any(math.hypot(cx - sx, cz - sz) < 6.0 for sx, sz in seen_centers):
            continue
        # Exact duplicate-polygon dedupe (e.g. t9HY/t9I1 and t9HV/t9HQ share identical footprints)
        p_raw = b.get("polygon_world") or []
        p_sig = tuple(sorted((round(p[0], 1), round(p[1], 1)) for p in p_raw))
        if p_sig and p_sig in seen_polys:
            continue
        if p_sig:
            seen_polys.add(p_sig)
        seen_centers.append((cx, cz))
        if -660.0 <= cx <= -551.0 and -7100.0 <= cz <= -7000.0:
            bld_a.append(b)
        elif -551.0 <= cx <= -200.0 and -7090.0 <= cz <= -7000.0:
            bld_b.append(b)
        elif -820.0 <= cx <= -200.0 and -7220.0 <= cz <= -7090.0:
            bld_c.append(b)
        elif -820.0 <= cx <= -590.0 and -6500.0 <= cz <= -6400.0:
            bld_d.append(b)

    print(f"[KS-024] Partition: A={len(bld_a)} B={len(bld_b)} C={len(bld_c)} D={len(bld_d)}")

    # =======================================================================
    # GLB 1: ks024_oktogon_herkules
    # =======================================================================
    # Cycle 11 FIX: engine loads landmark GLBs when distance <= radius * radiusScale
    # (radiusScale = 1.15 on High/Simplified, 1.50 on Ultra). Previously radius=155 m -> effR=178 m,
    # so ks024_oktogon_herkules was CULLED from hero_kaskaden_to_herkules (197 m), hero_kaskaden_bottom_pano
    # (347 m), hero_neptunbecken (400 m), sv_commons_09 (366 m) and diag_overview_45deg (629 m)!
    # Raised radii so the full UNESCO monument + cascade + basin load from every hero / SV / overview camera.
    sc_a = MapScene(name="ks024_oktogon_herkules", tiles=ALL_TILES,
                    anchor_xz=(-597.0, -7049.5), radius=640.0)
    register_hero_materials(sc_a)
    build_oktogon(sc_a, sc_a.anchor_y)
    for idx, b in enumerate(bld_a):
        if math.hypot(b["cx"] + 597.0, b["cz"] + 7049.5) < 46.5:
            continue
        _add_lod2_building_clean(sc_a, b, gt["bbox"], idx=idx, with_balconies=False, with_shopfront=False)

    # Dense Habichtswald woodland canopy on West/North/South slopes around the Oktogon plateau
    # (keeping the East vista down Große Kaskaden completely open!).
    _all_tree_xz = []  # global separation guard across all 4 scenes (>= 6.4m apart)

    def _try_tree(scene_obj, wx, wz, sp, scl, min_sep=6.8):
        if wx < -815.0 or wx > -205.0 or wz < -7340.0 or wz > -6405.0:
            return False
        if scene_obj.is_asphalt(wx, wz):
            return False
        # Keep clear of Oktogon plateau ring & cascade corridor & interior buildings
        if math.hypot(wx + 597.0, wz + 7049.5) < 51.0:
            return False
        if -555.0 <= wx <= -285.0 and -7068.0 <= wz <= -7032.0:
            return False
        if -555.0 <= wx <= -518.0 and -7072.0 <= wz <= -7026.0:
            return False
        if -292.0 <= wx <= -204.0 and -7135.0 <= wz <= -7055.0:
            return False
        if -800.0 <= wx <= -700.0 and -7185.0 <= wz <= -7140.0:
            return False
        if wz > -6520.0:  # residential handled separately (avoid duplicate/close trees)
            pass
        for ox, oz in _all_tree_xz:
            if math.hypot(wx - ox, wz - oz) < min_sep:
                return False
        _all_tree_xz.append((wx, wz))
        scene_obj.add_tree((wx, wz), species=sp, scale=scl, yaw_deg=(wx * 29 + wz * 17) % 360.0)
        return True

    # Seed global guard with Cycle 2 existing trees first so new woodland trees never collide
    _existing_trees = [
        (-648, -7065), (-648, -7032), (-592, -7092), (-604, -7005),
        (-430, -7018), (-402, -7022), (-375, -7020), (-345, -7020), (-318, -7024),
        (-472, -7024), (-498, -7018), (-520, -7022), (-455, -7015),
        (-445, -7082), (-410, -7078), (-380, -7080), (-350, -7082), (-322, -7078),
        (-485, -7084), (-512, -7082), (-470, -7076),
        (-230, -7055), (-215, -7068), (-205, -7105), (-222, -7142), (-265, -7148),
        (-305, -7140), (-335, -7125), (-185, -7085), (-190, -7125), (-490, -7145),
        (-450, -7165), (-405, -7140), (-360, -7160), (-315, -7180), (-790, -7145),
        (-735, -7135), (-705, -7125), (-718, -7198), (-760, -7200), (-695, -7075),
        (-720, -6445), (-735, -6468), (-680, -6472), (-650, -6445), (-775, -6455),
        (-620, -6440), (-755, -6492), (-640, -6484),
    ]
    for tx, tz in _existing_trees:
        _all_tree_xz.append((tx, tz))

    # A) Dense woodland belt framing W/NW/SW/SW slopes around the Oktogon plateau (R=55..122m)
    w_species = ("conifer", "oak", "linden", "conifer", "oak", "birch", "linden", "oak")
    ang_idx = 0
    for deg in (75, 95, 112, 130, 148, 166, 184, 202, 220, 238, 256, 274, 292, 308):
        for rad, sp_pick, scl_base in ((56.0, "conifer", 1.12), (67.0, "oak", 1.24),
                                        (79.0, "linden", 1.16), (92.0, "conifer", 1.08),
                                        (106.0, "oak", 1.20)):
            ang = math.radians(deg + 3.5 * math.sin(rad * 0.09))
            wx = -597.0 + rad * math.cos(ang)
            wz = -7049.5 + rad * math.sin(ang)
            sp = sp_pick if ((ang_idx + int(rad)) % 4 != 0) else w_species[ang_idx % len(w_species)]
            scl = scl_base + 0.06 * ((ang_idx % 5) - 2)
            _try_tree(sc_a, wx, wz, sp, scl)
            ang_idx += 1
    # Extra lower West/NW/SW forest belt behind the upper plateau (x=-665..-758, z=-7110..-6995)
    for idx_w, (wx, wz, sp, scl) in enumerate([
        (-668, -7088, "conifer", 1.15), (-676, -7065, "oak", 1.28), (-670, -7040, "linden", 1.20),
        (-678, -7018, "conifer", 1.14), (-688, -7098, "oak", 1.25), (-696, -7072, "conifer", 1.10),
        (-692, -7048, "oak", 1.22), (-698, -7026, "linden", 1.18), (-712, -7092, "oak", 1.30),
        (-715, -7066, "linden", 1.20), (-710, -7042, "conifer", 1.16), (-716, -7018, "oak", 1.24),
        (-732, -7078, "oak", 1.26), (-736, -7052, "conifer", 1.12), (-730, -7028, "linden", 1.18),
        (-752, -7062, "oak", 1.22), (-748, -7036, "conifer", 1.10),
        (-636, -7116, "conifer", 1.16), (-612, -7118, "oak", 1.24), (-586, -7114, "linden", 1.18),
        (-560, -7112, "conifer", 1.14), (-662, -7114, "oak", 1.22),
        (-682, -6988, "conifer", 1.12), (-652, -6990, "oak", 1.20), (-622, -6988, "linden", 1.16),
        (-590, -6982, "oak", 1.22), (-566, -7004, "conifer", 1.14), (-566, -7024, "oak", 1.20),
        (-632, -7034, "linden", 1.10), (-662, -7048, "oak", 1.18),
    ]):
        _try_tree(sc_a, wx, wz, sp, scl)

    sc_a.register_collision_box("ks024_oktogon_col", "building", -597.0, -7049.5,
                                length=64.0, width=64.0, yaw_deg=0.0,
                                base_y=base_y, height=72.0)
    sc_a.register_mask(-660.0, -551.0, -7100.0, -7000.0, label="ks024_oktogon")

    # =======================================================================
    # GLB 2: ks024_grosse_kaskaden
    # =======================================================================
    sc_b = MapScene(name="ks024_grosse_kaskaden", tiles=ALL_TILES,
                    anchor_xz=(-430.0, -7048.0), radius=660.0)
    register_hero_materials(sc_b)
    build_grosse_kaskaden(sc_b, sc_b.anchor_y)
    for idx, b in enumerate(bld_b):
        b_copy = dict(b)
        _add_lod2_building_clean(sc_b, b_copy, gt["bbox"], idx=idx, with_balconies=False, with_shopfront=False)
    # Dense woodland forests flanking North & South slopes of Große Kaskaden (East vista down cascade remains open!)
    b_forest = []
    # North flank forest (z = -7076 .. -7132, x = -520 .. -295)
    for wx in range(-518, -294, 14):
        for wz_base, sp_a, scl_a in ((-7074, "conifer", 1.12), (-7090, "oak", 1.26),
                                      (-7107, "linden", 1.18), (-7124, "conifer", 1.08)):
            if -538 <= wx <= -508 and wz_base > -7080:
                continue  # keep Vexierwassergrotte horseshoe grotto clear
            wx_j = wx + 3.2 * math.sin(wz_base * 0.13 + wx * 0.07)
            wz_j = wz_base + 2.6 * math.cos(wx * 0.11)
            b_forest.append((wx_j, wz_j, sp_a, scl_a + 0.05 * ((int(abs(wx)) % 3) - 1)))
    # South flank forest (z = -7026 .. -6982, x = -518 .. -305) — offset to avoid flank trail
    for wx in range(-514, -304, 15):
        for wz_base, sp_a, scl_a in ((-7022, "linden", 1.18), (-7007, "oak", 1.24),
                                      (-6993, "conifer", 1.12)):
            wx_j = wx + 3.0 * math.cos(wx * 0.09 + wz_base * 0.1)
            wz_j = wz_base + 2.2 * math.sin(wx * 0.08)
            b_forest.append((wx_j, wz_j, sp_a, scl_a))
    for wx, wz, sp, scl in b_forest:
        _try_tree(sc_b, wx, wz, sp, scl)
    sc_b.register_mask(-551.0, -200.0, -7090.0, -7000.0, label="ks024_kaskaden")

    # =======================================================================
    # GLB 3: ks024_neptunbecken_zentrum
    # =======================================================================
    sc_c = MapScene(name="ks024_neptunbecken_zentrum", tiles=ALL_TILES,
                    anchor_xz=(-540.0, -7140.0), radius=665.0)
    register_hero_materials(sc_c)
    build_neptun_and_visitor(sc_c, sc_c.anchor_y)
    for idx, b in enumerate(bld_c):
        b_copy = dict(b)
        # Clip Herkules Terrassen SW corner away from diagonal road asphalt (-582,-7194)
        if "t9HV" in str(b_copy["id"]) or "t9HQ" in str(b_copy["id"]):
            b_copy["polygon_world"] = [(px, max(pz, -7183.5)) for px, pz in b_copy.get("polygon_world", [])]
        _add_lod2_building_clean(sc_c, b_copy, gt["bbox"], idx=idx, detail_tier="hero",
                                 with_balconies=False, with_shopfront=False)
    # Extra woodland trees on NW/N lower slopes behind the Oktogon & upper cascade + Neptun basin flanks
    for wx, wz, sp, scl in [
        (-672, -7092, "conifer", 1.12), (-684, -7112, "oak", 1.22), (-654, -7112, "linden", 1.16),
        (-634, -7128, "conifer", 1.10), (-604, -7134, "oak", 1.20), (-574, -7138, "linden", 1.16),
        (-696, -7118, "conifer", 1.10), (-718, -7114, "oak", 1.20), (-742, -7108, "linden", 1.18),
        (-764, -7116, "conifer", 1.12), (-788, -7122, "oak", 1.20), (-808, -7130, "linden", 1.14),
        (-774, -7138, "conifer", 1.10), (-750, -7148, "oak", 1.18), (-774, -7176, "oak", 1.18),
        (-738, -7182, "linden", 1.16), (-702, -7190, "conifer", 1.10), (-674, -7198, "oak", 1.18),
        (-382, -7188, "oak", 1.22), (-412, -7194, "conifer", 1.12), (-438, -7192, "linden", 1.16),
    ]:
        _try_tree(sc_c, wx, wz, sp, scl)
    sc_c.register_collision_box(
        "ks024_visitor_center_col", "building", -761.7, -7166.5,
        length=54.0, width=18.0, yaw_deg=8.0,
        base_y=sc_c.ground_y(-761.7, -7166.5) - 2.0, height=12.5,
    )
    sc_c.register_mask(-820.0, -200.0, -7220.0, -7100.0, label="ks024_neptun_zentrum")

    # =======================================================================
    # GLB 4: ks024_wilhelmshoehe_residential
    # =======================================================================
    sc_d = MapScene(name="ks024_wilhelmshoehe_residential", tiles=ALL_TILES,
                    anchor_xz=(-705.0, -6450.0), radius=580.0)
    register_hero_materials(sc_d)

    def _add_chimney(sc, wx, wz, gy_world, y_bot_w, y_top_w, brick_mat="chimney_brick", n_pots=2):
        """Brick chimney stalk rising from inside the roof + stone cap + terracotta flue pots."""
        rel = lambda wy: wy - sc.anchor_y
        add_oriented_block(sc, wx, wz, 0.0, length=0.86, width=0.76,
                           z0_rel=rel(y_bot_w), z1_rel=rel(y_top_w), mat=brick_mat, uv_scale=3.0)
        # Projecting molded stone/concrete cap
        add_oriented_block(sc, wx, wz, 0.0, length=1.02, width=0.92,
                           z0_rel=rel(y_top_w), z1_rel=rel(y_top_w + 0.16), mat="chimney_cap", uv_scale=3.0)
        # Flue pots on cap
        offs = [0.0] if n_pots == 1 else [-0.20, 0.20]
        for po in offs:
            pl_ = to_l(sc, wx + po, 0.0, wz)
            sc.mesh.add_cylinder_world(pl_[0], pl_[1], rel(y_top_w + 0.14), rel(y_top_w + 0.44), 0.115,
                                       "chimney_brick", segs=7, cap_top=True)
            sc.mesh.add_cylinder_world(pl_[0], pl_[1], rel(y_top_w + 0.44), rel(y_top_w + 0.50), 0.14,
                                       "chimney_cap", segs=7, cap_top=True)

    def _add_dormer(sc, bh, fk, u_c, s_c, half_w, dw=1.52):
        """Gabled roof dormer with dark glazing, frame/sill & pitched cap on a 4-sided pitched house."""
        fr = bh.faces[fk]
        p0x, p0z = fr["p0"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        yaw_d = math.atan2(uz, ux)
        eave_y = float(bh.eave_y)
        roof_h = float(bh.roof_h)
        y_e = eave_y - 0.08
        y_r = eave_y + roof_h

        def y_roof_at(s_in):
            return y_e + (y_r - y_e) * ((s_in + 0.32) / (half_w + 0.32))

        def wpt(u, s_in):
            # out_d = -s_in (inward from wall face)
            return (p0x + ux * u - nx * s_in, p0z + uz * u - nz * s_in)

        s_front = s_c - 0.55
        s_back = s_c + 1.05
        y_base = y_roof_at(s_front)
        y_spring = max(y_base + 0.62, eave_y + 0.78)
        # Clamp so apex stays gracefully below main ridge
        y_spring = min(y_spring, y_r - 0.72)
        y_apex = y_spring + 0.52
        y_bot = eave_y - 0.55
        rel = lambda wy: wy - sc.anchor_y

        mx, mz = wpt(u_c, 0.5 * (s_front + s_back))
        # Check non-asphalt & inside footprint
        if sc.is_asphalt(mx, mz):
            return
        # Dormer masonry body (bottom embedded deep into attic below roof line)
        add_oriented_block(sc, mx, mz, yaw_d, length=dw + 0.14, width=(s_back - s_front),
                           z0_rel=rel(y_bot), z1_rel=rel(y_spring), mat=bh.wall_mat, uv_scale=4.0)
        # Front window frame, dark glass & projecting stone sill
        s_f0 = s_front - 0.08
        fx, fz = wpt(u_c, s_f0)
        add_oriented_block(sc, fx, fz, yaw_d, length=0.98, width=0.12,
                           z0_rel=rel(max(y_bot + 0.5, y_spring - 1.38)),
                           z1_rel=rel(y_spring - 0.10), mat="WhiteFrameDE", uv_scale=3.0)
        gx, gz = wpt(u_c, s_f0 - 0.04)
        add_oriented_block(sc, gx, gz, yaw_d, length=0.80, width=0.08,
                           z0_rel=rel(max(y_bot + 0.62, y_spring - 1.26)),
                           z1_rel=rel(y_spring - 0.20), mat="glass_dark_plaza", uv_scale=3.0)
        sx, sz_ = wpt(u_c, s_f0 - 0.05)
        add_oriented_block(sc, sx, sz_, yaw_d, length=1.10, width=0.24,
                           z0_rel=rel(y_spring - 1.46), z1_rel=rel(y_spring - 1.36),
                           mat="tuffstone_step", uv_scale=3.0)
        # Two pitched roof slopes on dormer gable
        zf = wpt(u_c - 0.5 * dw - 0.08, s_f0)
        zf_r = wpt(u_c + 0.5 * dw + 0.08, s_f0)
        zb = wpt(u_c - 0.5 * dw - 0.08, s_back)
        zb_r = wpt(u_c + 0.5 * dw + 0.08, s_back)
        rf = wpt(u_c, s_f0 - 0.06)
        rb = wpt(u_c, s_back)
        y_rel_spring = rel(y_spring)
        y_rel_apex = rel(y_apex)
        for (a_w, b_w) in ((zf, zf_r), (zb_r, zb)):
            pass
        # Left slope (u < u_c)
        sc.mesh.add_quad_auto_uv(to_l(sc, zf[0], y_rel_spring, zf[1]),
                                 to_l(sc, rf[0], y_rel_apex, rf[1]),
                                 to_l(sc, rb[0], y_rel_apex, rb[1]),
                                 to_l(sc, zb[0], y_rel_spring, zb[1]),
                                 bh.roof_mat, force_up=True, uv_scale=4.0)
        # Right slope (u > u_c)
        sc.mesh.add_quad_auto_uv(to_l(sc, rf[0], y_rel_apex, rf[1]),
                                 to_l(sc, zf_r[0], y_rel_spring, zf_r[1]),
                                 to_l(sc, zb_r[0], y_rel_spring, zb_r[1]),
                                 to_l(sc, rb[0], y_rel_apex, rb[1]),
                                 bh.roof_mat, force_up=True, uv_scale=4.0)
        # Small triangular front pediment under slopes
        sc.mesh.add_tri_world(to_l(sc, zf[0], y_rel_spring, zf[1]),
                              to_l(sc, zf_r[0], y_rel_spring, zf_r[1]),
                              to_l(sc, rf[0], y_rel_apex, rf[1]), bh.wall_mat)

    def _add_door_canopy(sc, bh, fk):
        """Projecting residential front-door surround, dark timber door, stone step & steel-post canopy."""
        fr = bh.faces[fk]
        L = float(fr["L"])
        if L < 7.5:
            return False
        p0x, p0z = fr["p0"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        yaw_d = math.atan2(uz, ux)
        u_c = 0.5 * L
        # Check 3 points around doorway for asphalt
        for ou in (-1.1, 0.0, 1.1):
            wx_t = p0x + ux * (u_c + ou) + nx * 0.9
            wz_t = p0z + uz * (u_c + ou) + nz * 0.9
            if sc.is_asphalt(wx_t, wz_t):
                return False
        gy_w = sc.ground_y(p0x + ux * u_c + nx * 0.85, p0z + uz * u_c + nz * 0.85)
        rel = lambda wy: wy - sc.anchor_y
        # Door surround at wall face (out_d=0.07), dark panelled entrance door, lintel & side lights
        dx0 = p0x + ux * u_c + nx * 0.08
        dz0 = p0z + uz * u_c + nz * 0.08
        add_oriented_block(sc, dx0, dz0, yaw_d, length=1.26, width=0.16,
                           z0_rel=rel(gy_w + 0.08), z1_rel=rel(gy_w + 2.28), mat="tuffstone_step", uv_scale=4.0)
        dx1 = p0x + ux * u_c + nx * 0.15
        dz1 = p0z + uz * u_c + nz * 0.15
        add_oriented_block(sc, dx1, dz1, yaw_d, length=0.98, width=0.09,
                           z0_rel=rel(gy_w + 0.16), z1_rel=rel(gy_w + 2.16), mat="plinth_dark_de", uv_scale=3.0)
        # Warm door transom bar / brass grip
        add_oriented_block(sc, dx1, dz1, yaw_d, length=0.98, width=0.12,
                           z0_rel=rel(gy_w + 1.72), z1_rel=rel(gy_w + 1.78), mat="tuffstone_balustrade", uv_scale=3.0)
        # Low stone entry step grounded deep into slope
        stx, stz = p0x + ux * u_c + nx * 0.78, p0z + uz * u_c + nz * 0.78
        add_oriented_block(sc, stx, stz, yaw_d, length=2.05, width=1.35,
                           z0_rel=rel(gy_w - 1.6), z1_rel=rel(gy_w + 0.10), mat="tuffstone_step", uv_scale=4.0)
        # Projecting canopy slab (oxidized copper / dark timber fascia) + front beam
        cax, caz = p0x + ux * u_c + nx * 0.72, p0z + uz * u_c + nz * 0.72
        add_oriented_block(sc, cax, caz, yaw_d, length=2.55, width=1.42,
                           z0_rel=rel(gy_w + 2.48), z1_rel=rel(gy_w + 2.66), mat="roof_copper_dark", uv_scale=4.0)
        add_oriented_block(sc, cax, caz, yaw_d, length=2.68, width=0.14,
                           z0_rel=rel(gy_w + 2.40), z1_rel=rel(gy_w + 2.50), mat="DarkMetalFrameDE", uv_scale=3.0)
        # Two slender dark steel posts supporting outer canopy corners, buried -1.8m
        for sgn_u in (-1.03, 1.03):
            px = p0x + ux * (u_c + sgn_u) + nx * 1.34
            pz = p0z + uz * (u_c + sgn_u) + nz * 1.34
            pl_ = to_l(sc, px, 0.0, pz)
            sc.mesh.add_cylinder_world(pl_[0], pl_[1], rel(gy_w - 1.8), rel(gy_w + 2.48), 0.055,
                                       "DarkMetalFrameDE", segs=6, cap_top=True)
        # Cycle 7: carved tuffstone entrance surround — flanking pilasters with molded base/capital
        # blocks and a projecting hood lintel framing the timber door.
        for sgn_p in (-1.0, 1.0):
            pux = p0x + ux * (u_c + sgn_p * 0.88) + nx * 0.13
            puz = p0z + uz * (u_c + sgn_p * 0.88) + nz * 0.13
            add_oriented_block(sc, pux, puz, yaw_d, length=0.30, width=0.30,
                               z0_rel=rel(gy_w - 0.30), z1_rel=rel(gy_w + 2.44),
                               mat="tuffstone_step", uv_scale=3.0)
            add_oriented_block(sc, pux, puz, yaw_d, length=0.40, width=0.38,
                               z0_rel=rel(gy_w - 0.05), z1_rel=rel(gy_w + 0.34),
                               mat="tuffstone_balustrade", uv_scale=3.0)
            add_oriented_block(sc, pux, puz, yaw_d, length=0.38, width=0.36,
                               z0_rel=rel(gy_w + 2.14), z1_rel=rel(gy_w + 2.42),
                               mat="tuffstone_balustrade", uv_scale=3.0)
        lx = p0x + ux * u_c + nx * 0.14
        lz = p0z + uz * u_c + nz * 0.14
        add_oriented_block(sc, lx, lz, yaw_d, length=2.06, width=0.34,
                           z0_rel=rel(gy_w + 2.28), z1_rel=rel(gy_w + 2.48),
                           mat="tuffstone_step", uv_scale=3.0)
        return True

    def _add_front_garden(sc, bh, fk):
        """Cycle 5: low stone-edged front-garden beds, clipped box shrubs & flower tufts flanking the entrance."""
        fr = bh.faces[fk]
        L = float(fr["L"])
        if L < 7.5:
            return
        p0x, p0z = fr["p0"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        yaw_d = math.atan2(uz, ux)
        u_c = 0.5 * L
        rel = lambda wy: wy - sc.anchor_y
        # Two symmetric planting pockets left/right of the front door (offset outward ~1.55 m)
        for side_g, half_len_g in ((-1.0, 1.75), (1.0, 1.75)):
            u_g = u_c + side_g * 2.55
            wx_g = p0x + ux * u_g + nx * 1.42
            wz_g = p0z + uz * u_g + nz * 1.42
            # verify all corners clear of live asphalt
            bad = False
            for ou in (-1.0, 0.0, 1.0):
                for os_ in (-1.0, 0.0, 1.0):
                    px_c = wx_g + ux * ou * half_len_g + nx * os_ * 0.56
                    pz_c = wz_g + uz * ou * half_len_g + nz * os_ * 0.56
                    if sc.is_asphalt(px_c, pz_c):
                        bad = True
                        break
                if bad:
                    break
            if bad:
                continue
            gy_g = sc.ground_y(wx_g, wz_g)
            # Low stone garden edging (buried -1.2 m) + dark soil planting bed 0.14 m proud
            add_oriented_block(sc, wx_g, wz_g, yaw_d, length=2.0 * half_len_g, width=1.04,
                               z0_rel=rel(gy_g - 1.2), z1_rel=rel(gy_g + 0.17), mat="garden_wall_stone", uv_scale=4.0)
            add_oriented_block(sc, wx_g, wz_g, yaw_d, length=2.0 * half_len_g - 0.22, width=0.84,
                               z0_rel=rel(gy_g + 0.05), z1_rel=rel(gy_g + 0.21), mat="garden_soil", uv_scale=4.0)
            # Clipped low box shrubs (3 per bed) + flower tufts between them
            for s_idx, su in enumerate((-0.52, 0.0, 0.52)):
                sx_g = wx_g + ux * su + nx * 0.04
                sz_g = wz_g + uz * su + nz * 0.04
                add_ellipsoid(sc, to_l(sc, sx_g, rel(gy_g + 0.44 + 0.05 * (s_idx % 2)), sz_g),
                              0.30, 0.27, 0.28 if s_idx != 1 else 0.34, "garden_shrub", rings=3, segs=7)
            for f_idx, fu in enumerate((-0.78, -0.26, 0.26, 0.78)):
                fx_g = wx_g + ux * fu + nx * 0.16
                fz_g = wz_g + uz * fu + nz * 0.16
                add_ellipsoid(sc, to_l(sc, fx_g, rel(gy_g + 0.30), fz_g),
                              0.15, 0.15, 0.13,
                              "garden_flower_red" if (f_idx + int(abs(wx_g))) % 2 == 0 else "garden_flower_yellow",
                              rings=2, segs=6)

    def _add_residential_variety(sc, bh, cid):
        """Cycle 7: Bad Wilhelmshoehe villa facade variety — painted timber shutters flanking
        upper/ground windows, black wrought-iron Juliet balconettes on hero-facing villas.
        Window positions mirror the exact deep-primary / compact-secondary layout so fronts
        never cover glass."""
        n_edges = int(bh.n_edges)
        if n_edges < 4:
            return
        rel = lambda wy: wy - sc.anchor_y
        if ("z5so" in cid) or ("z5v4" in cid) or ("z5vi" in cid) or ("z5vA" in cid):
            sh_mat, sh_trim = "timber_shutter_green", "timber_shutter_green_trim"
        else:
            sh_mat, sh_trim = "timber_shutter_brown", "timber_shutter_brown_trim"
        prim_fk = getattr(bh, "_longest_face", None)
        used_deep = bool(getattr(bh, "_used_deep_primary", False))
        is_flat = (n_edges != 4)
        n_floors_tot = int(bh.floors)
        if n_floors_tot < 2:
            return

        def _window_layout(fk, L, y_base, y_top):
            """Return (bays, floors_n, fl_h, win_w, win_h, mode, margin, bay_w)."""
            if is_flat:
                bays = max(1, min(6, int(round(L / 4.4))))
                floors_n = 3
                fl_h = (y_top - y_base) / max(1, floors_n)
                margin = min(0.85, L * 0.10)
                bay_w = max(0.5, L - 2.0 * margin) / max(1, bays)
                return bays, floors_n, fl_h, min(1.55, bay_w * 0.56), min(1.55, fl_h * 0.54), "compact", margin, bay_w
            is_prim = (fk == str(prim_fk))
            raw_bays = int(round(L / (3.8 if is_prim else 4.8)))
            bays = max(1, min(6 if is_prim else 4, raw_bays))
            if is_prim and used_deep:
                bays = min(bays, 5)
                floors_n = min(n_floors_tot, 4)
                fl_h = float(bh.floor_h)
                bay_w = L / float(max(1, bays))
                win_w = min(bay_w * 0.56, 1.55)
                win_h = min(1.50, fl_h - 1.15)
                return bays, floors_n, fl_h, win_w, win_h, "deep", 0.0, bay_w
            floors_n = min(n_floors_tot, 6)
            fl_h = (y_top - y_base) / max(1, floors_n)
            margin = min(0.85, L * 0.10)
            bay_w = max(0.5, L - 2.0 * margin) / max(1, bays)
            return bays, floors_n, fl_h, min(1.55, bay_w * 0.56), min(1.55, fl_h * 0.54), "compact", margin, bay_w

        def _window_rects(fk, L, y_base, y_top):
            bays, floors_n, fl_h, win_w, win_h, mode, margin, bay_w = _window_layout(fk, L, y_base, y_top)
            pts = []
            for fl in range(floors_n):
                for b in range(bays):
                    if mode == "deep":
                        cu = (b + 0.5) * bay_w
                        fl_y0 = y_base + fl * fl_h
                        y0 = fl_y0 + 0.88
                        y1 = y0 + win_h
                        if y1 > y_top - 0.30:
                            y0 = max(fl_y0 + 0.2, y_top - 0.30 - win_h)
                            y1 = y0 + win_h
                    else:
                        cu = margin + (b + 0.5) * bay_w
                        cy = y_base + fl * fl_h + fl_h * 0.54
                        y0 = max(y_base + 0.35, cy - win_h * 0.5)
                        y1 = min(y_top - 0.28, cy + win_h * 0.5)
                    if y1 - y0 < 0.45:
                        continue
                    pts.append((cu, win_w if mode == "deep" else win_w, y0, y1, fl, b, bays))
            return pts

        def _juliet_balconette(fr, cu, win_w, y0):
            p0x, p0z = fr["p0"]
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            yaw_d = math.atan2(uz, ux)

            def wpt(u, out_d):
                return (p0x + ux * u + nx * out_d, p0z + uz * u + nz * out_d)

            slab_len = win_w + 0.24
            slab_top = y0 - 0.055
            slab_bot = y0 - 0.155
            sx, sz_ = wpt(cu, 0.09)
            add_oriented_block(sc, sx, sz_, yaw_d, length=slab_len, width=0.48,
                               z0_rel=rel(slab_bot), z1_rel=rel(slab_top),
                               mat="tuffstone_step", uv_scale=3.0)
            # Slab supporting scroll corbels tucked into wall
            for su in (-0.5 * slab_len + 0.24, 0.5 * slab_len - 0.24):
                cx_, cz_ = wpt(cu + su, 0.14)
                add_oriented_block(sc, cx_, cz_, yaw_d, length=0.18, width=0.26,
                                   z0_rel=rel(slab_bot - 0.22), z1_rel=rel(slab_bot),
                                   mat="tuffstone_balustrade", uv_scale=3.0)
            # Wrought-iron guard rail (top/mid/bottom rails + vertical bars + side returns)
            rail_len = slab_len - 0.04
            rail_out = 0.30
            rail_top_y = slab_top + 0.92
            for (ry0, ry1, rw) in ((rail_top_y - 0.045, rail_top_y, 0.045),
                                   (slab_top + 0.34, slab_top + 0.385, 0.035),
                                   (slab_top + 0.02, slab_top + 0.065, 0.035)):
                rx_, rz_ = wpt(cu, rail_out)
                add_oriented_block(sc, rx_, rz_, yaw_d, length=rail_len, width=rw,
                                   z0_rel=rel(ry0), z1_rel=rel(ry1),
                                   mat="wrought_iron", uv_scale=2.0)
            n_bars = 7
            for kb_ in range(n_bars):
                ub = cu - 0.5 * rail_len + 0.035 + (rail_len - 0.07) * (kb_ / float(n_bars - 1))
                bx_, bz_ = wpt(ub, rail_out)
                add_oriented_block(sc, bx_, bz_, yaw_d, length=0.028, width=0.028,
                                   z0_rel=rel(slab_top + 0.02), z1_rel=rel(rail_top_y - 0.04),
                                   mat="wrought_iron", uv_scale=2.0)
            for su in (-0.5 * rail_len + 0.02, 0.5 * rail_len - 0.02):
                ex, ez = wpt(cu + su, 0.165)
                add_oriented_block(sc, ex, ez, yaw_d, length=0.036, width=0.34,
                                   z0_rel=rel(slab_top + 0.02), z1_rel=rel(rail_top_y - 0.04),
                                   mat="wrought_iron", uv_scale=2.0)

        for i_f in range(n_edges):
            fk = str(i_f)
            fr = bh.faces[fk]
            L = float(fr["L"])
            if L < 3.6:
                continue
            # Cycle 7 budget guard: dress only facades that face the Bad Wilhelmshoehe hero
            # sightline (and the visible junction sides of the corner villas), keeping the
            # added shutter/balconette geometry targeted and the residential GLB inside budget.
            fmx = fr["p0"][0] + fr["ux"] * L * 0.5
            fmz = fr["p0"][1] + fr["uz"] * L * 0.5
            hvx, hvz = -793.0 - fmx, -6456.0 - fmz
            hvl = math.hypot(hvx, hvz)
            if hvl < 0.5 or (fr["nx"] * hvx + fr["nz"] * hvz) / hvl < 0.25:
                continue
            y_base = float(fr["y_base"])
            y_top = float(fr["y_top"])
            p0x, p0z = fr["p0"]
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            yaw_d = math.atan2(uz, ux)

            def wpt(u, out_d):
                return (p0x + ux * u + nx * out_d, p0z + uz * u + nz * out_d)

            rects = _window_rects(fk, L, y_base, y_top)
            if not rects:
                continue
            # Which face gets Juliet balconettes: hero-facing south fk0 of z5so, west fk1 of z5sQ
            juliet_bays = None
            if "z5so" in cid and fk == "0":
                juliet_bays = (0, 2, 4)
            elif "z5sQ" in cid and fk == "1":
                juliet_bays = (1, 4)
            for (cu, win_w, y0, y1, fl, b, bays) in rects:
                # Preserve ground-floor centre entrance bay of the two hero villas
                if fl == 0 and (("z5so" in cid and fk == "0") or ("z5sQ" in cid and fk == "1")):
                    if abs(cu - 0.5 * L) < 2.1:
                        continue
                # Timber shutters: paired panelled leaves flanking the window opening
                sh_len = min(0.44, max(0.28, win_w * 0.27))
                out_c = 0.062
                out_w = 0.072
                z0 = y0 - 0.05
                z1 = y1 + 0.05
                for sgn in (-1.0, 1.0):
                    u_sh = cu + sgn * (0.5 * win_w + 0.13 + 0.5 * sh_len)
                    px_, pz_ = wpt(u_sh, out_c)
                    add_oriented_block(sc, px_, pz_, yaw_d, length=sh_len, width=out_w,
                                       z0_rel=rel(z0), z1_rel=rel(z1), mat=sh_mat, uv_scale=2.0)
                    # Raised slat rail near top & bottom + centre batten to read as framed louvred leaf
                    for fz in (0.18, 0.50, 0.82):
                        cz_ = z0 + (z1 - z0) * fz
                        tx_, tz_ = wpt(u_sh, out_c + 0.5 * out_w + 0.011)
                        add_oriented_block(sc, tx_, tz_, yaw_d, length=sh_len * 0.86, width=0.022,
                                           z0_rel=rel(cz_ - 0.035), z1_rel=rel(cz_ + 0.035),
                                           mat=sh_trim, uv_scale=2.0)
                # Juliet balconette on selected upper-floor bays
                if juliet_bays is not None and fl >= 1 and b in juliet_bays:
                    _juliet_balconette(fr, cu, win_w, y0)

    bh_d_records = []
    for idx, b in enumerate(bld_d):
        b_copy = dict(b)
        cid = str(b["id"])
        if "z5v4" in cid:
            raw_poly = b["polygon_world"]
            poly = []
            for pt in raw_poly:
                if not poly or math.hypot(pt[0] - poly[-1][0], pt[1] - poly[-1][1]) > 0.25:
                    poly.append(pt)
            if len(poly) > 1 and math.hypot(poly[0][0] - poly[-1][0], poly[0][1] - poly[-1][1]) < 0.25:
                poly.pop()
            bh = sc_d.add_building(
                poly, floors=3, floor_h=3.25, roof="hip",
                roof_mat="roof_slate_de", wall_mat="plaster_cream_de",
                plinth_h=0.65, mask=False, collider=True, name="b_gaestehaus_sonnenhof",
            )
            for i_f in range(bh.n_edges):
                fk = str(i_f)
                L = float(bh.faces[fk]["L"])
                if L < 3.6:
                    continue
                bays = max(1, min(6, int(round(L / 4.4))))
                kbk._emit_compact_facade_windows(sc_d, bh, fk, floors=3, bays=bays, with_shop_ground=False)
            bh._used_deep_primary = False
            bh._longest_face = None
            bh_d_records.append((cid, bh))
            continue
        bh = _add_lod2_building_clean(sc_d, b_copy, gt["bbox"], idx=idx, detail_tier="standard",
                                      with_balconies=False, with_shopfront=False)
        if bh is not None:
            bh_d_records.append((cid, bh))

    # Cycle 4: Bad Wilhelmshoehe residential architectural micro-detail — chimneys, roof dormers & door canopies
    for cid, bh in bh_d_records:
        eave_w = float(bh.eave_y)
        rh = float(bh.roof_h)
        gy_min_w = float(bh.ground_y_min)
        roof_top_w = eave_w + rh
        is_flat_13 = (bh.n_edges != 4)
        # Cycle 7: painted timber shutters + wrought-iron Juliet balconettes + carved stone entrance surrounds
        _add_residential_variety(sc_d, bh, cid)
        if is_flat_13:
            # Gästehaus Sonnenhof (flat parapet roof, 13-edge footprint + 2 chimneys + roof skylight monitor)
            parapet_top_w = eave_w + 0.55
            for (cwx, cwz, ch_top, n_pots) in (
                (-686.5, -6445.5, parapet_top_w + 1.55, 2),
                (-697.5, -6454.5, parapet_top_w + 1.25, 2),
            ):
                _add_chimney(sc_d, cwx, cwz, gy_min_w, eave_w - 0.8, ch_top, n_pots=n_pots)
            # Rooftop stairwell/skylight monitor box + glazing strip
            box_top_w = eave_w + 2.15
            add_oriented_block(sc_d, -689.5, -6450.0, math.radians(12.0), length=7.6, width=3.4,
                               z0_rel=eave_w - sc_d.anchor_y, z1_rel=box_top_w - sc_d.anchor_y,
                               mat="plaster_cream_de", uv_scale=4.0)
            add_oriented_block(sc_d, -689.5, -6450.0, math.radians(12.0), length=8.1, width=3.9,
                               z0_rel=box_top_w - sc_d.anchor_y, z1_rel=box_top_w + 0.18 - sc_d.anchor_y,
                               mat="roof_copper_dark", uv_scale=4.0)
            for side_g in (-1.25, 1.25):
                add_oriented_block(sc_d, -689.5 + side_g * 0.21, -6450.0 + side_g * 0.98, math.radians(12.0),
                                   length=5.2, width=0.16,
                                   z0_rel=eave_w + 0.95 - sc_d.anchor_y, z1_rel=box_top_w - 0.22 - sc_d.anchor_y,
                                   mat="glass_dark_plaza", uv_scale=4.0)
            # Entrance canopies on south-facing longest face (face 0)
            _add_door_canopy(sc_d, bh, "0")
            continue

        # 4-sided pitched-roof houses: ridge orientation
        L0 = float(bh.faces["0"]["L"])
        L1 = float(bh.faces["1"]["L"])
        long_along_0 = (L0 >= L1)
        fr_long = bh.faces["0"] if long_along_0 else bh.faces["1"]
        rux, ruz = float(fr_long["ux"]), float(fr_long["uz"])
        fp = bh.footprint
        cx_b = float(fp[:, 0].mean())
        cz_b = float(fp[:, 1].mean())
        # Ridge midpoint (matches mapkit hip/gable ridge endpoints in architecture.py)
        if bh.roof == "hip":
            mx01 = (0.5 * (fp[0, 0] + fp[1, 0]), 0.5 * (fp[0, 1] + fp[1, 1]))
            mx23 = (0.5 * (fp[2, 0] + fp[3, 0]), 0.5 * (fp[2, 1] + fp[3, 1]))
            mx12 = (0.5 * (fp[1, 0] + fp[2, 0]), 0.5 * (fp[1, 1] + fp[2, 1]))
            mx30 = (0.5 * (fp[3, 0] + fp[0, 0]), 0.5 * (fp[3, 1] + fp[0, 1]))
            if long_along_0:
                rm = (0.5 * (mx30[0] + mx12[0]), 0.5 * (mx30[1] + mx12[1]))
            else:
                rm = (0.5 * (mx01[0] + mx23[0]), 0.5 * (mx01[1] + mx23[1]))
        else:
            rm = (cx_b, cz_b)

        # Chimneys along the roof ridge (deeply embedded down through roof structure into building core)
        if L0 >= 13.0 or L1 >= 13.0:
            if "z5so" in cid:
                chim_offs = (-8.5, 0.4, 8.2)
            elif "z5sQ" in cid:
                chim_offs = (-7.2, -0.6, 6.8)
            elif "z5vA" in cid:
                chim_offs = (-4.8, 4.4)
            elif "z5vi" in cid:
                chim_offs = (-3.6, 3.8)
            else:
                chim_offs = (-3.4, 3.2)
        elif roof_top_w - eave_w > 2.2 and "9278" not in cid:
            chim_offs = (0.9,)
        else:
            chim_offs = ()
        for ci, coff in enumerate(chim_offs):
            cwx = rm[0] + rux * coff
            cwz = rm[1] + ruz * coff
            # Slight stagger across ridge so chimneys break silhouette nicely
            if not sc_d.is_asphalt(cwx, cwz):
                _add_chimney(sc_d, cwx, cwz, gy_min_w, eave_w - 1.2, roof_top_w + (0.88 if ci % 2 == 0 else 0.62),
                             n_pots=2 if L0 > 12.0 else 1)

        # Roof dormers on the two main sloping roof faces (only when roof slope span is adequate)
        # For gable roof, dormers must be on the two roof-slope faces (not gable triangles); hip slopes on all 4,
        # but main slopes align with long faces (0/2 if L0>=L1 else 1/3).
        if long_along_0:
            slope_faces = ("0", "2")
            half_w_slope = 0.5 * L1
        else:
            slope_faces = ("1", "3")
            half_w_slope = 0.5 * L0
        if half_w_slope >= 4.2 and rh >= 1.5:
            # Pick 1 or 2 dormers per primary slope depending on roof length
            L_sl = L0 if long_along_0 else L1
            if L_sl >= 20.0:
                u_fracs = (0.30, 0.70)
            elif L_sl >= 13.0:
                u_fracs = (0.36, 0.68) if "z5vi" not in cid else (0.50,)
            elif L_sl >= 9.5:
                u_fracs = (0.50,)
            else:
                u_fracs = ()
            # Alternate which slope face gets dormers to match street-facing character
            chosen_faces = (slope_faces[0],) if (L_sl < 16.0) else slope_faces
            s_c_d = 0.44 * half_w_slope
            for sfk in chosen_faces:
                for uf in u_fracs:
                    _add_dormer(sc_d, bh, sfk,
                                u_c=uf * float(bh.faces[sfk]["L"]),
                                s_c=s_c_d, half_w=half_w_slope)

        # Front-door entrance canopy on the longest face (fallback to opposite face if blocked)
        _add_door_canopy(sc_d, bh, "0")
        _add_front_garden(sc_d, bh, "0")
        if L0 < 12.0 or "z5so" in cid or "z5sQ" in cid:
            _add_door_canopy(sc_d, bh, "1" if L1 >= 7.5 else "2")
            _add_front_garden(sc_d, bh, "1" if L1 >= 7.5 else "2")
    # Subtle curbside street trees (spaced >= 6.8m)
    for tx, tz, sp, scl in [
        (-720, -6445, "linden", 1.05), (-735, -6468, "oak", 1.15),
        (-680, -6472, "linden", 1.0), (-650, -6445, "oak", 1.05),
        (-775, -6455, "linden", 1.0), (-620, -6440, "birch", 0.95),
        (-755, -6492, "linden", 0.95), (-640, -6484, "oak", 1.05),
        (-668, -6434, "linden", 1.00), (-762, -6478, "oak", 1.08),
        (-806, -6438, "linden", 1.02), (-632, -6416, "oak", 1.02),
        (-744, -6418, "linden", 1.00), (-704, -6490, "oak", 1.06),
    ]:
        _try_tree(sc_d, tx, tz, sp, scl, min_sep=6.4)

    # Low stone residential garden walls & streetlamps between Bad Wilhelmshoehe houses (0 asphalt hits!)
    garden_walls = [
        ((-786, -6442), (-772, -6442), 1.05),
        ((-726, -6458), (-712, -6458), 0.95),
        ((-695, -6482), (-678, -6482), 1.10),
        ((-662, -6458), (-646, -6458), 1.00),
        ((-762, -6440), (-748, -6440), 0.95),
        ((-642, -6464), (-628, -6464), 1.05),
    ]
    for (ax_w, az_w), (bx_w, bz_w), wh in garden_walls:
        mx_w, mz_w = 0.5 * (ax_w + bx_w), 0.5 * (az_w + bz_w)
        yaw_w = math.atan2(bz_w - az_w, bx_w - ax_w)
        L_w = math.hypot(bx_w - ax_w, bz_w - az_w)
        if sc_d.is_asphalt(mx_w, mz_w) or sc_d.is_asphalt(ax_w, az_w) or sc_d.is_asphalt(bx_w, bz_w):
            continue
        gy_w = 0.5 * (sc_d.ground_y(ax_w, az_w) + sc_d.ground_y(bx_w, bz_w)) - sc_d.anchor_y
        # Main low garden wall body (buried -2.4m for slopes)
        add_oriented_block(sc_d, mx_w, mz_w, yaw_w, length=L_w, width=0.42,
                           z0_rel=gy_w - 2.4, z1_rel=gy_w + wh, mat="garden_wall_stone", uv_scale=4.0)
        # Molded stone coping cap
        add_oriented_block(sc_d, mx_w, mz_w, yaw_w, length=L_w + 0.12, width=0.54,
                           z0_rel=gy_w + wh, z1_rel=gy_w + wh + 0.14, mat="tuffstone_step", uv_scale=4.0)
        # Stone wall end piers
        for sgn_p in (-1.0, 1.0):
            px_w = mx_w + sgn_p * 0.5 * L_w * math.cos(yaw_w)
            pz_w = mz_w + sgn_p * 0.5 * L_w * math.sin(yaw_w)
            add_oriented_block(sc_d, px_w, pz_w, yaw_w, length=0.56, width=0.56,
                               z0_rel=gy_w - 2.4, z1_rel=gy_w + wh + 0.26, mat="tuffstone_step", uv_scale=4.0)

    # Residential decorative streetlamps (dark iron pole + glowing lantern head, buried -2.5m)
    for lx_s, lz_s in [(-742, -6452), (-694, -6438), (-658, -6478), (-780, -6466), (-626, -6452), (-714, -6480)]:
        if sc_d.is_asphalt(lx_s, lz_s):
            continue
        gy_l = sc_d.ground_y(lx_s, lz_s) - sc_d.anchor_y
        ll = to_l(sc_d, lx_s, 0.0, lz_s)
        # Base pedestal, slender pole, decorative collar, lantern housing & cap
        sc_d.mesh.add_cylinder_world(ll[0], ll[1], gy_l - 2.5, gy_l + 0.55, 0.22,
                                     "DarkMetalFrameDE", segs=8, cap_top=True)
        sc_d.mesh.add_cylinder_world(ll[0], ll[1], gy_l + 0.55, gy_l + 3.85, 0.09,
                                     "DarkMetalFrameDE", segs=6, cap_top=True)
        sc_d.mesh.add_cylinder_world(ll[0], ll[1], gy_l + 3.85, gy_l + 4.55, 0.28,
                                     "tuffstone_balustrade", segs=6, cap_top=True)
        sc_d.mesh.add_cylinder_world(ll[0], ll[1], gy_l + 4.55, gy_l + 4.82, 0.36,
                                     "DarkMetalFrameDE", segs=8, cap_top=True)
    sc_d.register_mask(-820.0, -590.0, -6500.0, -6400.0, label="ks024_residential")

    specs = [
        ("ks024_oktogon_herkules", "KS-024 Herkules Oktogon & Monument",
         sc_a, [{"minX": -660.0, "maxX": -551.0, "minZ": -7100.0, "maxZ": -7000.0}], 3.45),
        ("ks024_grosse_kaskaden", "KS-024 Grosse Kaskaden",
         sc_b, [{"minX": -551.0, "maxX": -200.0, "minZ": -7090.0, "maxZ": -7000.0}], 3.45),
        ("ks024_neptunbecken_zentrum", "KS-024 Neptunbecken & Besucherzentrum",
         sc_c, [{"minX": -820.0, "maxX": -200.0, "minZ": -7220.0, "maxZ": -7100.0}], 3.45),
        ("ks024_wilhelmshoehe_residential", "KS-024 Bad Wilhelmshoehe Residential",
         sc_d, [{"minX": -820.0, "maxX": -590.0, "minZ": -6500.0, "maxZ": -6400.0}], 3.45),
    ]

    scene_specs = []
    for eid, ename, sc, masks, max_mib in specs:
        glb_path = os.path.join(ASSETS_DIR, "landmarks", f"{eid}.glb")
        os.makedirs(os.path.dirname(glb_path), exist_ok=True)
        ok, rep = sc.build_and_verify(glb_path, max_mib=max_mib, raise_on_fail=False)
        print(f"[KS-024] Built {eid}: ok={ok} size={rep.get('size_mib', 0):.2f} MiB "
              f"verts={rep.get('verts', 0)} trees={len(sc.tree_instances)} "
              f"errs={str(rep.get('errors', []))[:160]}")
        scene_specs.append((eid, ename, sc, glb_path, rep, masks))

    entries = []
    coll_by_id = {}
    tree_idx = 0
    for eid, ename, sc, glb_path, rep, masks in scene_specs:
        glb_rel = os.path.relpath(glb_path, ASSETS_DIR).replace("\\", "/")
        entry = {
            "id": eid,
            "name": ename,
            "glb": glb_rel,
            "x": round(float(sc.anchor_x), 3),
            "z": round(float(sc.anchor_z), 3),
            "y": round(float(sc.anchor_y), 3),
            "rotY": 0.0,
            "scale": 1.0,
            "radius": round(float(sc.radius), 1),
            "sectorId": SECTOR_ID,
            "masks": masks,
        }
        # Cycle 6: engine `clearTrees` suppression box so stock FSB ambient trees around the
        # Bad Wilhelmshoehe residential block / hero sightline do not screen the villa facades,
        # copper canopies, dormers, chimneys & front-garden beds (native ks024_tree_* untouched).
        if eid == "ks024_wilhelmshoehe_residential":
            entry["clearTrees"] = [
                {"minX": -1160.0, "maxX": -650.0, "minZ": -6760.0, "maxZ": -6430.0},
            ]
        # Cycle 13 NOTE: tested a temporary clearTrees box on ks024_grosse_kaskaden for the lower
        # north cascade flank, but it stripped natural woodland visibly framing hero_neptunbecken
        # and the SV01/03/05/06/07 views (DOP20 shows dense forest on the flank), and shifting the
        # bottom_pano camera 3 m north put near flank crowns in front of the monument. Reverted:
        # keep the stock flank woods intact; bottom_pano stays at z=-7049.5 (monument clear at center).
        entries.append(entry)
        cboxes = list(rep.get("collision_boxes") or getattr(sc, "collision_boxes", []) or [])
        if cboxes:
            coll_by_id[eid] = cboxes
        for t in (rep.get("tree_instances") or getattr(sc, "tree_instances", []) or []):
            wx = float(t.get("x", t.get("wx", 0.0)))
            wz = float(t.get("z", t.get("wz", 0.0)))
            if sc.is_asphalt(wx, wz):
                continue
            sp = str(t.get("species", "")).lower()
            glb_raw = str(t.get("glb", ""))
            if not sp and glb_raw.startswith("tree_"):
                sp = glb_raw[5:].replace("_lod1.glb", "").replace(".glb", "").lower()
            if not sp:
                sp = "linden"
            glb_tree = f"tree_{sp}_lod1.glb"
            ty = float(t.get("y", sc.ground_y(wx, wz) + float(t.get("y_offset", -0.06))))
            yaw_deg_t = float(t.get("yawDeg", t.get("yaw_deg", 0.0)))
            tree_idx += 1
            entries.append({
                "id": f"ks024_tree_{tree_idx:03d}",
                "name": f"KS-024 Tree {sp}",
                "glb": glb_tree,
                "x": round(wx, 2),
                "z": round(wz, 2),
                "y": round(ty, 2),
                "rotY": round(yaw_deg_t * math.pi / 180.0, 3),
                "scale": round(float(t.get("scale", 0.85)), 3),
                "radius": 14.0,
                "sectorId": SECTOR_ID,
            })
    reg = ksh.register_sector_entries(SECTOR_ID, entries, collision_boxes=coll_by_id,
                                      supersedes=gt["sector"]["existing_landmark_ids"])
    print(f"[KS-024] Registered {len(entries)} entries: removed={reg.get('removed_legacy_superseded')} sacred={reg.get('sacred_tha_intact')}")


if __name__ == "__main__":
    main()
