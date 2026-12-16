#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
High-detail sculpted PBR builder for DriveSim v3.0.0 `kastenwagen`:
  Mercedes-Benz Sprinter W903 / VW LT2 High-Roof 3.5t Commercial Cargo Van (1998-2006).

Exact physics/model dimensions matching `carmodels.cpp`:
  length = 5.35 m, width = 2.02 m, height = 2.48 m,
  wheelbase = 3.30 m, track = 1.70 m, wheelRadius = 0.355 m,
  tyreWidth = 0.225 m, frontOverhang = 0.96 m.

Preserves 100% exact ExpVehicleRig pivot names & world coordinates:
  Wheel_FL_Steer_Pivot / Wheel_FL_Spin_Pivot
  Wheel_FR_Steer_Pivot / Wheel_FR_Spin_Pivot
  Wheel_RL_Spin_Pivot, Wheel_RR_Spin_Pivot
  Door_FL_Pivot, Door_FR_Pivot, Door_RR_Pivot (sliding right side cargo door)
  Hood_Pivot, Trunk_Pivot (containing RearDoor_L_Pivot & RearDoor_R_Pivot)
  SteeringColumn_Root -> SteeringWheel_Pivot, Stalk_Turn_Pivot, Stalk_Cruise_Pivot
  Headlight_L, Headlight_R, NavScreen, Sprinter_Cockpit_Upgrade_Root
"""

import io
import json
import math
import os
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from common_pbr import (
    BASE_DIR,
    add_bolstered_seat,
    add_box,
    add_curved_arch_flare,
    add_cyl,
    add_decal_quad,
    add_extruded_profile_x,
    add_tube_path,
    apply_all_modifiers,
    apply_box_uvs,
    build_common_palette,
    build_steering_wheel_detailed,
    clear_scene,
    finish_mesh_obj,
    is_pivot_obj,
    join_mesh_list,
    load_image,
    make_empty,
    make_pbr_mat,
    make_plate_mat,
    resize_images,
    strip_textures,
    tex_path,
    total_triangles,
)

# =============================================================================
# EXACT SPRINTER W903 / LT2 3.5t DIMENSIONS (matching carmodels.cpp)
# Blender coordinates: +Y = forward, -Y = rear, +X = right, -X = left, +Z = up
# =============================================================================
L = 5.350
W = 2.020
HW = W * 0.5             # 1.010
H_ROOF = 2.480
WB = 3.300
TRACK = 1.700
HX_WHEEL = TRACK * 0.5   # 0.850
WR = 0.355
TYRE_W = 0.225
FRONT_OVERHANG = 0.960

Y_FA = +WB * 0.5         # +1.650
Y_RA = -WB * 0.5         # -1.650
Y_FRONT = Y_FA + FRONT_OVERHANG       # +2.610
Y_REAR = Y_FRONT - L                  # -2.740

Y_B_PILLAR = 0.060       # B-pillar / bulkhead plane
Y_DOOR_FRONT = 1.175     # front door leading edge (clear behind front wheel arch!)
Y_SLIDE_REAR = -1.180    # sliding door rear edge (clear ahead of rear wheel arch!)
Z_FLOOR = 0.585          # cargo floor center height (top ~0.622)
Z_SILL = 0.420           # lower body sill edge
R_ARCH = 0.415           # body wheel-arch cutout radius (WR 0.355 + 6cm clearance)

# =============================================================================
# SCULPTED BODY PROFILE FUNCTIONS (shared by every exterior panel for seamless joins)
# =============================================================================
_RAW_SIDE_PROFILE = [
    (0.400, 0.955),
    (0.480, 0.985),
    (0.580, 1.002),
    (0.700, 1.008),
    (0.780, 1.010),   # beltline/rub-strip widest point (exact W = 2.02m)
    (0.950, 1.010),
    (1.120, 1.006),
    (1.300, 0.998),
    (1.550, 0.982),
    (1.800, 0.960),
    (2.000, 0.932),
    (2.160, 0.916),
    (2.235, 0.905),   # cantrail / roof shoulder (matches flat-crown shoulder x=0.905)
    (2.265, 0.902),
]


def side_x(z):
    """Smooth compound-curved tumblehome half-width x(z) for the Sprinter W903 body."""
    pts = _RAW_SIDE_PROFILE
    if z <= pts[0][0]:
        return pts[0][1]
    if z >= pts[-1][0]:
        return pts[-1][1]
    for i in range(len(pts) - 1):
        z0, x0 = pts[i]
        z1, x1 = pts[i + 1]
        if z0 <= z <= z1:
            t = (z - z0) / (z1 - z0)
            # Catmull-Rom-like smoothstep on inner segments for silky smooth shading
            ts = t * t * (3.0 - 2.0 * t)
            # Blend linear & smoothstep so silhouette stays faithful to control points
            tb = 0.35 * t + 0.65 * ts
            return x0 + (x1 - x0) * tb
    return pts[-1][1]


def inner_wall_x(z, thickness=0.068):
    """Inner cargo wall surface half-width x(z) strictly inside outer body skin."""
    return side_x(z) - thickness


def hood_top_z(y, x):
    """Shared hood / fender-crown top surface height so bonnet meets fenders seamlessly (zero dark slit)."""
    t = max(0.0, min(1.0, (y - 1.32) / (2.42 - 1.32)))
    z_center = 1.308 - 0.138 * t + 0.014 * math.sin(t * math.pi)
    xn = min(1.0, abs(x) / 0.845)
    crown = 0.030 * (1.0 - xn ** 1.8)
    return z_center + crown - 0.010 * (t ** 2)


def front_fascia_y(x, z):
    """Smooth rounded Sprinter W903 front corner fascia plan-view curve y(x, z)."""
    sx = side_x(z)
    y_flank = 2.238
    y_nose = 2.455
    ax = min(abs(x), sx)
    ratio = max(0.0, min(1.0, ax / max(sx, 1e-4)))
    # Superellipse wraps smoothly from flat nose (x=0) to vertical-tangent flank (x=sx)
    return y_flank + (y_nose - y_flank) * (max(0.0, 1.0 - ratio ** 2.6) ** 0.58)


# Roof high-cap arch cross-section: 13 stations from u=-1 (right edge) to u=+1 (left edge)
# Wait: define ordered from left (-1) to right (+1).
def _roof_profile_full():
    # Flat-topped Mercedes Sprinter W903 high roof:
    #   - gentle flat crown ~1.44m wide (x -0.72..+0.72) with only ~0.04m crown rise (2.440..2.480)
    #   - crisp ~0.19m shoulder radius down to near-vertical cargo side walls (x=0.905, z=2.235)
    pts = []
    n = 25
    x_sh = 0.905
    x_cr = 0.685   # crisp 0.22m shoulder radius on each side (1.37m flat crown)
    r_sh = x_sh - x_cr
    z_edge = 2.235
    z_cr_edge = 2.440
    z_peak = 2.480
    for i in range(n):
        u = -1.0 + 2.0 * (i / (n - 1))
        ax = abs(u) * x_sh
        if ax <= x_cr:
            frac = ax / x_cr
            z = z_peak - (z_peak - z_cr_edge) * (frac ** 2.2)
        else:
            dx = min(r_sh, ax - x_cr)
            dz = math.sqrt(max(0.0, r_sh * r_sh - dx * dx))
            z = z_edge + dz * (z_cr_edge - z_edge) / r_sh
        pts.append((u * x_sh, z))
    return pts


def _roof_profile_header():
    pts = []
    n = 25
    x_sh = 0.930   # matches body tumblehome side_x(2.00)=0.932 so roof shoulder meets cab sides seamlessly
    for i in range(n):
        u = -1.0 + 2.0 * (i / (n - 1))
        ax = abs(u) * x_sh
        frac = ax / x_sh
        z = 2.032 - 0.032 * (frac ** 2.0)
        pts.append((u * x_sh, z))
    return pts


_ROOF_FULL = _roof_profile_full()
_ROOF_HDR = _roof_profile_header()


def cap_smoothstep(y):
    """0 = full high-roof cargo profile, 1 = windshield header profile."""
    y0, y1 = 0.30, 0.94
    t = max(0.0, min(1.0, (y - y0) / (y1 - y0)))
    return t * t * (3.0 - 2.0 * t)


def rear_rolloff(y):
    """Subtle smooth rear roof crown roll-down over the last 26 cm (keeps rear edge clean)."""
    t = max(0.0, min(1.0, (-2.40 - y) / 0.26))
    return 0.006 * (t * t * (3.0 - 2.0 * t))


def roof_profile_at(y):
    """Return list of (x, z) outer roof arch points from left (-x) to right (+x) at station y."""
    s = cap_smoothstep(y)
    rear_drop = rear_rolloff(y)
    pts = []
    for (xf, zf), (xh, zh) in zip(_ROOF_FULL, _ROOF_HDR):
        x = xf * (1.0 - s) + xh * s
        z = zf * (1.0 - s) + zh * s - rear_drop
        pts.append((x, z))
    return pts


def roof_edge_z(y):
    """Outer roof cantrail shoulder height at station y (matches roof_profile_at(y)[0][1])."""
    return roof_profile_at(y)[0][1]


def roof_edge_x(y):
    """Outer roof cantrail shoulder half-width at station y."""
    return abs(roof_profile_at(y)[0][0])


def roof_outer_z(y, x):
    """Evaluate outer vaulted roof height z(y, x) cleanly for interior bow placement."""
    prof = roof_profile_at(y)
    ax = abs(x)
    mid = len(prof) // 2
    half = [(abs(px), pz) for (px, pz) in prof[mid:]]
    if ax >= half[-1][0]:
        return half[-1][1]
    for i in range(len(half) - 1):
        x0, z0 = half[i]
        x1, z1 = half[i + 1]
        if x0 <= ax <= x1:
            t = (ax - x0) / max(1e-6, x1 - x0)
            return z0 + (z1 - z0) * t
    return half[0][1]


def body_top_z_at_y(y):
    """
    Exact top edge height of the outer side wall / door panel at station y,
    so every side panel meets the vaulted roof edge seamlessly with ZERO step or fin!
    """
    if y <= 0.22:
        return roof_edge_z(y)
    # From B-pillar (y=0.22) forward to A-pillar base (y=0.96), side beltline curves smoothly down
    # along the window frame; front doors/fenders stop at window header height ~1.99
    if y <= 0.96:
        s = (y - 0.22) / (0.96 - 0.22)
        return roof_edge_z(0.22) * (1.0 - s) + 2.015 * s
    return 2.015


# =============================================================================
# CUSTOM GEOMETRY & MATERIAL HELPERS
# =============================================================================
def make_transparent_decal_mat(name, albedo_tex, base_color=(0.96, 0.97, 0.98)):
    """Create a glTF-clean BLEND transparent decal material with RGBA PNG alpha wired."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (base_color[0], base_color[1], base_color[2], 0.9)
    mat.metallic = 0.02
    mat.roughness = 0.28
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (base_color[0], base_color[1], base_color[2], 1.0)
    bsdf.inputs["Metallic"].default_value = 0.02
    bsdf.inputs["Roughness"].default_value = 0.28
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.35
    img = load_image(albedo_tex, non_color=False)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    try:
        mat.blend_method = "BLEND"
    except Exception:
        pass
    return mat


def add_parabolic_reflector(name, center, r_open, depth, mat, parent=None, segs=24, rot=(0, 0, 0)):
    """Watertight concave parabolic chrome reflector bowl opening toward +Y."""
    bm = bmesh.new()
    steps = [
        (0.16, -depth),
        (0.46, -depth * 0.78),
        (0.74, -depth * 0.46),
        (0.93, -depth * 0.15),
        (1.00, 0.000),
        (1.04, 0.005),
        (1.04, -0.013),
        (0.82, -depth * 0.54),
        (0.24, -depth - 0.008),
    ]
    rings = []
    for frac, dy in steps:
        r = r_open * frac
        rings.append([
            bm.verts.new((r * math.cos(2.0 * math.pi * k / segs), dy, r * math.sin(2.0 * math.pi * k / segs)))
            for k in range(segs)
        ])
    for i in range(len(rings) - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    return finish_mesh_obj(name, bm, center, mat, parent, rot=rot, smooth=True, edge_split_deg=50.0, uv_scale=2.0)


def add_side_panel_with_arch(
    name, side_sign, y_start, y_end, z_bot, z_top, thickness, mat,
    arch_y=None, arch_z=WR, arch_r=R_ARCH, arch_segs=34, parent=None,
    edge_split_deg=52.0, z_levels=None,
):
    """
    Build a smooth contoured outer+inner side body panel following side_x(z),
    with an optional true circular wheel-arch cutout (zero tire clipping!).
    y_start > y_end (front to rear). Outer skin at x = side_sign * side_x(z).
    """
    bm = bmesh.new()
    # Build dense smooth Y stations
    ys = []
    n_y = 28
    for k in range(n_y + 1):
        ys.append(y_start + (y_end - y_start) * (k / n_y))
    if arch_y is not None and arch_r > 0.0:
        for k in range(arch_segs + 1):
            a = math.pi * k / arch_segs
            yy = arch_y + arch_r * math.cos(a)
            if y_end + 0.015 < yy < y_start - 0.015:
                ys.append(yy)
        # Also add tangent blends just outside arch edges for clean shading
        for eps in (0.012, 0.028):
            for yy in (arch_y - arch_r - eps, arch_y + arch_r + eps):
                if y_end + 0.015 < yy < y_start - 0.015:
                    ys.append(yy)
    # Deduplicate & sort front-to-rear (descending Y)
    ys = sorted(set(round(v, 4) for v in ys), reverse=True)
    # Remove near-duplicate stations (< 3 mm apart)
    ys_clean = []
    for v in ys:
        if not ys_clean or abs(ys_clean[-1] - v) > 0.004:
            ys_clean.append(v)
    if abs(ys_clean[-1] - y_end) > 0.002:
        ys_clean.append(y_end)
    ys = ys_clean

    if z_levels is None:
        z_levels = [0.0, 0.08, 0.18, 0.30, 0.44, 0.58, 0.72, 0.86, 0.95, 1.0]

    outer_g, inner_g = [], []
    for yy in ys:
        zb_local = z_bot
        if arch_y is not None and arch_r > 0.0:
            dy = abs(yy - arch_y)
            if dy < arch_r:
                arch_h = arch_z + math.sqrt(max(0.0, arch_r * arch_r - dy * dy))
                zb_local = max(zb_local, arch_h)
        # Allow callable z_top(yy) so side wall tops hug the vaulted roof shoulder seamlessly
        zt_val = z_top(yy) if callable(z_top) else z_top
        # Keep at least tiny vertical margin so grid never collapses
        z_hi = max(zt_val, zb_local + 0.012)
        col_o, col_i = [], []
        for f in z_levels:
            zz = zb_local + (z_hi - zb_local) * f
            xo = side_sign * side_x(zz)
            # Subtle swage depression in lower rub strip channel
            if 0.67 <= zz <= 0.79:
                xo -= side_sign * 0.006
            # Slight inward tuck at very bottom sill edge
            if zz <= 0.46:
                xo -= side_sign * 0.014 * ((0.46 - zz) / 0.06)
            xi = xo - side_sign * thickness
            col_o.append(bm.verts.new((xo, yy, zz)))
            col_i.append(bm.verts.new((xi, yy, zz)))
        outer_g.append(col_o)
        inner_g.append(col_i)

    ny = len(ys)
    nz = len(z_levels)
    for i in range(ny - 1):
        for j in range(nz - 1):
            bm.faces.new((outer_g[i][j], outer_g[i + 1][j], outer_g[i + 1][j + 1], outer_g[i][j + 1]))
            bm.faces.new((inner_g[i][j], inner_g[i][j + 1], inner_g[i + 1][j + 1], inner_g[i + 1][j]))
        bm.faces.new((outer_g[i][0], inner_g[i][0], inner_g[i + 1][0], outer_g[i + 1][0]))
        bm.faces.new((outer_g[i][-1], outer_g[i + 1][-1], inner_g[i + 1][-1], inner_g[i][-1]))
    for j in range(nz - 1):
        bm.faces.new((outer_g[0][j], outer_g[0][j + 1], inner_g[0][j + 1], inner_g[0][j]))
        bm.faces.new((outer_g[-1][j], inner_g[-1][j], inner_g[-1][j + 1], outer_g[-1][j + 1]))

    ctr = sum((v.co for v in bm.verts), Vector((0, 0, 0))) / max(len(bm.verts), 1)
    for v in bm.verts:
        v.co -= ctr
    return finish_mesh_obj(name, bm, ctr, mat, parent, smooth=True, edge_split_deg=edge_split_deg, uv_scale=0.65)


def add_curved_door_skin(name, side_sign, y_front, y_rear, z_bot, z_top, thickness, mat, parent=None, edge_split_deg=55.0):
    """Build a smooth curved door outer+inner skin matching side_x(z), with subtle curvature."""
    bm = bmesh.new()
    ny, nz = 12, 12
    outer_g, inner_g = [], []
    for i in range(ny + 1):
        yy = y_front + (y_rear - y_front) * (i / ny)
        co_l, ci_l = [], []
        for j in range(nz + 1):
            zz = z_bot + (z_top - z_bot) * (j / nz)
            xo = side_sign * side_x(zz)
            if 0.67 <= zz <= 0.79:
                xo -= side_sign * 0.006
            if zz <= 0.47:
                xo -= side_sign * 0.012 * ((0.47 - zz) / 0.05)
            # Slight edge round-in at door perimeter (1.5 mm) for crisp shutline
            co_l.append(bm.verts.new((xo, yy, zz)))
            ci_l.append(bm.verts.new((xo - side_sign * thickness, yy, zz)))
        outer_g.append(co_l)
        inner_g.append(ci_l)
    for i in range(ny):
        for j in range(nz):
            bm.faces.new((outer_g[i][j], outer_g[i + 1][j], outer_g[i + 1][j + 1], outer_g[i][j + 1]))
            bm.faces.new((inner_g[i][j], inner_g[i][j + 1], inner_g[i + 1][j + 1], inner_g[i + 1][j]))
        bm.faces.new((outer_g[i][0], inner_g[i][0], inner_g[i + 1][0], outer_g[i + 1][0]))
        bm.faces.new((outer_g[i][-1], outer_g[i + 1][-1], inner_g[i + 1][-1], inner_g[i][-1]))
    for j in range(nz):
        bm.faces.new((outer_g[0][j], outer_g[0][j + 1], inner_g[0][j + 1], inner_g[0][j]))
        bm.faces.new((outer_g[-1][j], inner_g[-1][j], inner_g[-1][j + 1], outer_g[-1][j + 1]))
    ctr = sum((v.co for v in bm.verts), Vector((0, 0, 0))) / len(bm.verts)
    for v in bm.verts:
        v.co -= ctr
    return finish_mesh_obj(name, bm, ctr, mat, parent, smooth=True, edge_split_deg=edge_split_deg, uv_scale=0.65)


def add_curved_rub_strip(name, side_sign, y_front, y_rear, z_mid=0.725, height=0.105, thickness=0.022, mat=None, parent=None):
    """Build a smooth black protective side rub strip that hugs the curved side_x(z) contour."""
    bm = bmesh.new()
    ny = max(8, int(abs(y_front - y_rear) * 10))
    prof = [
        (0.000,  0.000),
        (0.014, -0.008),
        (0.024, -0.020),
        (0.024, +0.020),
        (0.014, +0.008),
        (0.000,  0.000),
    ]
    # Build simple 3-height beveled strip (top, mid, bottom) extruded along Y
    z0 = z_mid - height * 0.5
    z1 = z_mid
    z2 = z_mid + height * 0.5
    rings = []
    for i in range(ny + 1):
        yy = y_front + (y_rear - y_front) * (i / ny)
        x_bot = side_sign * (side_x(z0) + 0.003)
        x_mid = side_sign * (side_x(z1) + 0.014)
        x_top = side_sign * (side_x(z2) + 0.003)
        x_in  = side_sign * (side_x(z1) - 0.010)
        ring = [
            bm.verts.new((x_bot, yy, z0)),
            bm.verts.new((x_bot - side_sign * 0.010, yy, z0)),
            bm.verts.new((x_in, yy, z1)),
            bm.verts.new((x_top - side_sign * 0.010, yy, z2)),
            bm.verts.new((x_top, yy, z2)),
            bm.verts.new((x_mid, yy, z1 + height * 0.34)),
            bm.verts.new((x_mid + side_sign * 0.008, yy, z1)),
            bm.verts.new((x_mid, yy, z1 - height * 0.34)),
        ]
        rings.append(ring)
    nr = len(rings[0])
    for i in range(ny):
        for j in range(nr):
            j2 = (j + 1) % nr
            bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j2], rings[i][j2]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    ctr = sum((v.co for v in bm.verts), Vector((0, 0, 0))) / len(bm.verts)
    for v in bm.verts:
        v.co -= ctr
    return finish_mesh_obj(name, bm, ctr, mat, parent, smooth=True, edge_split_deg=42.0, uv_scale=1.0)


def body_outer_x_at_z(z):
    """Exact outer side surface half-width including lower sill tuck and rub channel recess."""
    x = side_x(z)
    if 0.67 <= z <= 0.79:
        x -= 0.006
    if z <= 0.46:
        x -= 0.014 * ((0.46 - z) / 0.06)
    return x


def add_wheel_well_arch_shell(name, side_sign, arch_y, inner_x=0.64, outer_x=0.985, radius=R_ARCH, thickness=0.014, mat=None, parent=None):
    """
    Build a semi-cylindrical wheelhouse inner arch tunnel (open below, never clipping tire!).
    Sits at radius R_ARCH + 0.002 .. R_ARCH + 0.030, cleanly under fender cutout & flare,
    with outer rim tucked just inside body outer skin and vertical inner wall at |x|=inner_x.
    """
    bm = bmesh.new()
    segs = 30
    r_in = radius + 0.002
    r_out = radius + 0.034
    # Limit arch span to above the lower sill (Z >= Z_SILL) so liner never hangs below body
    sin_min = max(-1.0, min(1.0, (Z_SILL - WR) / max(r_out, 1e-4)))
    a0 = math.asin(sin_min) + 0.015
    a1 = math.pi - a0
    x_in = side_sign * inner_x
    rings = []
    for k in range(segs + 1):
        a = a0 + (a1 - a0) * (k / segs)
        # Outer liner follows body outer curvature inset slightly (never pokes outboard or below sill)
        z_top_ring = WR + r_out * math.sin(a)
        x_out_here = side_sign * max(inner_x + 0.01, body_outer_x_at_z(z_top_ring) - 0.014)
        rings.append([
            bm.verts.new((x_in, arch_y + (r_in + 0.003) * math.cos(a), WR + (r_in + 0.003) * math.sin(a))),
            bm.verts.new((x_out_here, arch_y + r_out * math.cos(a), WR + r_out * math.sin(a))),
            bm.verts.new((x_out_here - side_sign * 0.008, arch_y + (r_out + 0.006) * math.cos(a), WR + (r_out + 0.006) * math.sin(a))),
            bm.verts.new((x_in, arch_y + (r_in - 0.002) * math.cos(a), WR + (r_in - 0.002) * math.sin(a))),
        ])
    for k in range(segs):
        r0, r1 = rings[k], rings[k + 1]
        for j in range(4):
            j2 = (j + 1) % 4
            bm.faces.new((r0[j], r1[j], r1[j2], r0[j2]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    ctr = sum((v.co for v in bm.verts), Vector((0, 0, 0))) / len(bm.verts)
    for v in bm.verts:
        v.co -= ctr
    finish_mesh_obj(name, bm, ctr, mat, parent, smooth=True, edge_split_deg=46.0, uv_scale=1.0)

    # Inner vertical wheelhouse wall enclosing arch side (prevents see-through gaps)
    bm_w = bmesh.new()
    pts = []
    for k in range(25):
        a = math.pi * k / 24.0
        pts.append((arch_y + (radius + 0.015) * math.cos(a), max(Z_SILL - 0.015, WR + (radius + 0.015) * math.sin(a))))
    pts.append((arch_y - (radius + 0.015), Z_SILL - 0.015))
    pts.append((arch_y + (radius + 0.015), Z_SILL - 0.015))
    # Build two-sided thin plate at x = inner_x - 0.012 .. inner_x
    xw0 = side_sign * (inner_x - 0.014)
    xw1 = side_sign * inner_x
    v0 = [bm_w.verts.new((xw0, py, pz)) for py, pz in pts]
    v1 = [bm_w.verts.new((xw1, py, pz)) for py, pz in pts]
    n = len(pts)
    bm_w.faces.new(v0)
    bm_w.faces.new(list(reversed(v1)))
    for i in range(n):
        j = (i + 1) % n
        bm_w.faces.new((v0[i], v0[j], v1[j], v1[i]))
    ctr_w = sum((v.co for v in bm_w.verts), Vector((0, 0, 0))) / len(bm_w.verts)
    for v in bm_w.verts:
        v.co -= ctr_w
    finish_mesh_obj(f"{name}_InnerWall", bm_w, ctr_w, mat, parent, smooth=True, edge_split_deg=40.0, uv_scale=0.8)


def add_roof_shell(mats):
    """
    Build the single continuous sculpted high-roof + aerodynamic front cap shell
    with true outer skin and inner ceiling skin (gives >= 3.2cm shell thickness),
    running seamlessly from rear (Y=-2.66) to windshield header (Y=+0.95).
    """
    y_stations = [
        -2.70, -2.62, -2.50, -2.32, -2.05, -1.75, -1.45, -1.15, -0.85, -0.55,
        -0.25, 0.05, 0.22, 0.34, 0.46, 0.58, 0.70, 0.80, 0.88, 0.94, 0.98, 1.01,
    ]
    bm = bmesh.new()
    outer_rings = []
    inner_rings = []
    shell_t = 0.034
    for y in y_stations:
        prof = roof_profile_at(y)
        ring_o = [bm.verts.new((px, y, pz)) for (px, pz) in prof]
        ring_i = []
        for idx, (px, pz) in enumerate(prof):
            if idx == 0 or idx == len(prof) - 1:
                # Side edges curve inward horizontally
                px_in = px - math.copysign(shell_t, px)
                pz_in = pz - 0.028
            else:
                px_in = px
                pz_in = pz - shell_t
            ring_i.append(bm.verts.new((px_in, y, pz_in)))
        outer_rings.append(ring_o)
        inner_rings.append(ring_i)

    n_y = len(y_stations)
    n_p = len(_ROOF_FULL)
    # Outer top surface, inner ceiling surface, side skirts, front/rear caps
    for i in range(n_y - 1):
        for j in range(n_p - 1):
            bm.faces.new((outer_rings[i][j], outer_rings[i + 1][j], outer_rings[i + 1][j + 1], outer_rings[i][j + 1]))
            bm.faces.new((inner_rings[i][j], inner_rings[i][j + 1], inner_rings[i + 1][j + 1], inner_rings[i + 1][j]))
        # Left & right cantrail edge closures
        bm.faces.new((outer_rings[i][0], inner_rings[i][0], inner_rings[i + 1][0], outer_rings[i + 1][0]))
        bm.faces.new((outer_rings[i][-1], outer_rings[i + 1][-1], inner_rings[i + 1][-1], inner_rings[i][-1]))
    # Rear end cap (closes roof thickness at rear header) & front header cap
    for j in range(n_p - 1):
        bm.faces.new((outer_rings[0][j], outer_rings[0][j + 1], inner_rings[0][j + 1], inner_rings[0][j]))
        bm.faces.new((outer_rings[-1][j], inner_rings[-1][j], inner_rings[-1][j + 1], outer_rings[-1][j + 1]))

    ctr = sum((v.co for v in bm.verts), Vector((0, 0, 0))) / len(bm.verts)
    for v in bm.verts:
        v.co -= ctr
    return finish_mesh_obj("Body_HighRoof_Sculpted", bm, ctr, mats["paint"], smooth=True, edge_split_deg=58.0, uv_scale=0.55)


def add_swept_bumper(name, path_pts, z_bot, z_top, depth_in, mat, parent=None, edge_split_deg=45.0):
    """
    Build a smooth wrap-around bumper along a 3D horizontal XY path (left -> front center -> right).
    Each path point is (x, y, z_bot_offset, z_top_offset, nx, ny) where (nx, ny) is outward normal.
    Ends are smoothly tapered inside the wheel arch edge so zero hanging corner strips appear.
    """
    bm = bmesh.new()
    rings = []
    n_pts = len(path_pts)
    for pi, (x, y, zb, zt, nx, ny) in enumerate(path_pts):
        end_dist = min(pi, n_pts - 1 - pi)
        taper = 1.0 if end_dist >= 3 else (0.42 + 0.19 * end_dist)
        zb_i = zb + (1.0 - taper) * 0.025
        zt_i = zt - (1.0 - taper) * 0.025
        depth_i = depth_in * (0.65 + 0.35 * taper)
        xin = x - nx * depth_i
        yin = y - ny * depth_i
        zm = 0.5 * (zb_i + zt_i)
        # 8-point smooth rounded cross-section (front face bulged slightly outward)
        z_low = zb_i + 0.025
        z_hi = zt_i - 0.022
        ring = [
            bm.verts.new((xin, yin, zb_i)),
            bm.verts.new((x - nx * 0.010, y - ny * 0.010, zb_i)),
            bm.verts.new((x + nx * 0.008, y + ny * 0.008, z_low)),
            bm.verts.new((x + nx * 0.016, y + ny * 0.016, zm)),
            bm.verts.new((x + nx * 0.006, y + ny * 0.006, z_hi)),
            bm.verts.new((x - nx * 0.018, y - ny * 0.018, zt_i)),
            bm.verts.new((xin, yin, zt_i)),
            bm.verts.new((xin - nx * 0.006, yin - ny * 0.006, zm)),
        ]
        rings.append(ring)
    nr = len(rings[0])
    for i in range(len(rings) - 1):
        for j in range(nr):
            j2 = (j + 1) % nr
            bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j2], rings[i][j2]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    ctr = sum((v.co for v in bm.verts), Vector((0, 0, 0))) / len(bm.verts)
    for v in bm.verts:
        v.co -= ctr
    return finish_mesh_obj(name, bm, ctr, mat, parent, smooth=True, edge_split_deg=edge_split_deg, uv_scale=0.85)


def add_curved_windscreen(mats):
    """
    Build a smooth compound-curved W903 windscreen with outer glass, inner edge frit,
    rubber seal frame, and twin articulated wipers.
    """
    # Windscreen geometry: bottom center (0, 1.34, 1.285), top center (0, 0.965, 2.035)
    # Slight horizontal bow forward at center (+0.045m in Y) and gentle tumblehome in X.
    z_bot, z_top = 1.295, 1.990
    y_bot, y_top = 1.325, 0.955
    hw_bot, hw_top = 0.855, 0.815
    bow_y = 0.055  # center curves forward (+Y)

    def ws_point(u, v, offset_y=0.0):
        # u in [-1, 1] left->right, v in [0, 1] bottom->top
        z = z_bot + (z_top - z_bot) * v
        hw = hw_bot + (hw_top - hw_bot) * v
        x = hw * u
        # Slight inward wrap at edges + forward bow in center
        y_c = y_bot + (y_top - y_bot) * v
        y = y_c + bow_y * (1.0 - u * u) * 0.65 + 0.035 * math.sin(v * math.pi) + offset_y
        # Tumblehome curve toward roof
        x *= (1.0 - 0.02 * (u * u))
        return Vector((x, y, z))

    nu, nv = 16, 8
    def build_sheet(name, u_pad, v_pad, thickness, mat, offset_y=0.0, frit=False):
        bm = bmesh.new()
        grid_o, grid_i = [], []
        for iv in range(nv + 1):
            v = v_pad + (1.0 - 2.0 * v_pad) * (iv / nv)
            row_o, row_i = [], []
            for iu in range(nu + 1):
                u = -u_pad + 2.0 * u_pad * (iu / nu)
                p = ws_point(u, v, offset_y)
                # Normal approx (slightly angled back)
                nrm = Vector((u * 0.18, 0.93, 0.36)).normalized()
                row_o.append(bm.verts.new(p + nrm * thickness * 0.5))
                row_i.append(bm.verts.new(p - nrm * thickness * 0.5))
            grid_o.append(row_o)
            grid_i.append(row_i)
        for iv in range(nv):
            for iu in range(nu):
                bm.faces.new((grid_o[iv][iu], grid_o[iv][iu + 1], grid_o[iv + 1][iu + 1], grid_o[iv + 1][iu]))
                bm.faces.new((grid_i[iv][iu], grid_i[iv + 1][iu], grid_i[iv + 1][iu + 1], grid_i[iv][iu + 1]))
        for iu in range(nu):
            bm.faces.new((grid_o[0][iu], grid_i[0][iu], grid_i[0][iu + 1], grid_o[0][iu + 1]))
            bm.faces.new((grid_o[nv][iu], grid_o[nv][iu + 1], grid_i[nv][iu + 1], grid_i[nv][iu]))
        for iv in range(nv):
            bm.faces.new((grid_o[iv][0], grid_o[iv + 1][0], grid_i[iv + 1][0], grid_i[iv][0]))
            bm.faces.new((grid_o[iv][nu], grid_i[iv][nu], grid_i[iv + 1][nu], grid_o[iv + 1][nu]))
        ctr = sum((v.co for v in bm.verts), Vector((0, 0, 0))) / len(bm.verts)
        for v in bm.verts:
            v.co -= ctr
        return finish_mesh_obj(name, bm, ctr, mat, smooth=True, edge_split_deg=52.0, uv_scale=0.8)

    # Thick black rubber outer gasket (with slight forward offset)
    build_sheet("Windscreen_SealFrame", 1.015, -0.018, 0.018, mats["rubber_seal"], offset_y=0.006)
    # Black ceramic frit border just inside glass perimeter
    build_sheet("Windscreen_FritBorder", 0.975, 0.015, 0.006, mats["dark_trim"], offset_y=0.003)
    # Tinted compound-curved windshield glass
    build_sheet("Windscreen_Glass", 0.950, 0.045, 0.010, mats["glass"], offset_y=0.001)

    # Twin articulated wipers resting on bottom of windscreen
    for wk, wx in enumerate((-0.40, 0.16)):
        st = "L" if wx < 0 else "R"
        p0 = ws_point((wx + 0.10) / 0.85, 0.03, 0.020)
        p1 = ws_point((wx + 0.26) / 0.80, 0.12, 0.020)
        p2 = ws_point((wx + 0.45) / 0.80, 0.16, 0.018)
        add_tube_path(f"Wiper_Arm_{st}", [tuple(p0), tuple(p1), tuple(p2)], 0.009, mats["dark_trim"], segs=8)
        # Blade rubber resting along lower sweep
        b0 = ws_point((wx + 0.14) / 0.80, 0.09, 0.015)
        b1 = ws_point((wx + 0.58) / 0.80, 0.145, 0.015)
        add_tube_path(f"Wiper_Blade_{st}", [tuple(b0), tuple(b1)], 0.007, mats["rubber_seal"], segs=6)
        add_cyl(f"Wiper_Pivot_{st}", tuple(p0), 0.016, 0.025, mats["dark_trim"], segs=12, axis="Y")


# =============================================================================
# DETAILED SPRINTER W903 COMMERCIAL STEEL WHEEL BUILDER
# =============================================================================
def build_sprinter_wheel(prefix, cx, cy, cz, steer, mats):
    """
    Build authentic Mercedes Sprinter W903 16" stamped-steel 6-lug commercial wheel:
      - exact tire outer radius WR = 0.355 m, width TYRE_W = 0.225 m (sits flush on Z = 0)
      - dished steel rim with 10 TRUE circular cooling holes (see rotor behind!)
      - 6 lug bolts, steel hub cap, tire valve stem, brake rotor/caliper/dust shield
      - preserves exact ExpVehicleRig pivots: Wheel_<prefix>_Steer_Pivot / _Spin_Pivot
    """
    side = 1.0 if cx >= 0 else -1.0
    if steer:
        steer_p = make_empty(f"Wheel_{prefix}_Steer_Pivot", (cx, cy, cz))
        spin_p = make_empty(f"Wheel_{prefix}_Spin_Pivot", (cx, cy, cz), parent=steer_p)
        brake_p = steer_p
    else:
        steer_p = None
        spin_p = make_empty(f"Wheel_{prefix}_Spin_Pivot", (cx, cy, cz))
        brake_p = None  # static root for rear (non-steering, non-spinning caliper/rotor mount)

    # 1. Brake rotor, dust shield & red caliper visible through cooling holes
    rot_x = cx - side * TYRE_W * 0.24
    add_cyl(f"Wheel_{prefix}_BrakeRotor", (rot_x, cy, cz), WR * 0.46, 0.028, mats["brake_rotor"], brake_p, segs=24, axis="X")
    add_cyl(f"Wheel_{prefix}_DustShield", (rot_x - side * 0.024, cy, cz), WR * 0.49, 0.012, mats["steel"], brake_p, segs=20, axis="X")
    add_box(f"Wheel_{prefix}_Caliper", (rot_x + side * 0.004, cy - WR * 0.27, cz + WR * 0.13), (0.072, 0.135, 0.115), mats["red_accent"], brake_p, bevel=0.014)

    # 2. Revolved Smooth Commercial Road Tire (radius exactly WR = 0.355, width = TYRE_W = 0.225)
    rim_r = WR * 0.56   # ~0.1988m (16" rim flange)
    hw = TYRE_W * 0.5   # 0.1125m
    # Profile (local_x, radial_r, u_coord from inner bead -> tread -> outer bead)
    profile = [
        (-hw * 0.80, rim_r * 0.99, 0.00),
        (-hw * 0.94, rim_r + (WR - rim_r) * 0.22, 0.07),
        (-hw * 1.02, rim_r + (WR - rim_r) * 0.58, 0.15),
        (-hw * 0.96, WR * 0.985, 0.24),
        (-hw * 0.78, WR * 0.999, 0.33),
        (-hw * 0.42, WR * 1.000, 0.42),
        (0.0,        WR * 1.000, 0.50),
        (+hw * 0.42, WR * 1.000, 0.58),
        (+hw * 0.78, WR * 0.999, 0.67),
        (+hw * 0.96, WR * 0.985, 0.76),
        (+hw * 1.02, rim_r + (WR - rim_r) * 0.58, 0.85),
        (+hw * 0.94, rim_r + (WR - rim_r) * 0.22, 0.93),
        (+hw * 0.80, rim_r * 0.99, 1.00),
    ]
    n_seg = 36
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    rings = []
    for i in range(n_seg):
        ang = 2.0 * math.pi * i / n_seg
        ca, sa = math.cos(ang), math.sin(ang)
        rings.append([bm.verts.new((px, ca * pr, sa * pr)) for (px, pr, _u) in profile])
    n_prof = len(profile)
    for i in range(n_seg):
        i2 = (i + 1) % n_seg
        v0_u = (i / n_seg) * 2.4
        v1_u = ((i + 1) / n_seg) * 2.4
        for j in range(n_prof - 1):
            f = bm.faces.new((rings[i][j], rings[i2][j], rings[i2][j + 1], rings[i][j + 1]))
            u0, u1 = profile[j][2], profile[j + 1][2]
            for lp, uv in zip(f.loops, [(u0, v0_u), (u0, v1_u), (u1, v1_u), (u1, v0_u)]):
                lp[uv_layer].uv = uv
    # Mirror UV on inner half if not mirrored? Fine for symmetric tread.
    finish_mesh_obj(f"Wheel_{prefix}_Tire", bm, (cx, cy, cz), mats["tire_van"], spin_p, smooth=True, edge_split_deg=55.0, skip_auto_uv=True)

    # 3. Stamped Commercial Steel Rim (Barrel + Dished Face with 10 TRUE Circular Cooling Holes)
    m_rim_steel = mats["wheel_van"]
    m_rim_dark = mats["wheel_dark"]
    bm_r = bmesh.new()
    s = side

    # 3a. Inner & outer rim barrel (revolved thin shell to look solid & clean)
    barrel_prof = [
        (-s * hw * 0.80, rim_r * 0.99),
        (-s * hw * 0.74, rim_r * 0.89),
        (+s * hw * 0.42, rim_r * 0.89),
        (+s * hw * 0.48, rim_r * 0.96),
        (+s * hw * 0.60, rim_r * 0.96),
        (+s * hw * 0.66, rim_r * 1.025),
        (+s * hw * 0.68, rim_r * 0.99),
    ]
    n_bseg = 36
    br = []
    for i in range(n_bseg):
        ang = 2.0 * math.pi * i / n_bseg
        ca, sa = math.cos(ang), math.sin(ang)
        br.append([bm_r.verts.new((px, ca * pr, sa * pr)) for (px, pr) in barrel_prof])
    for i in range(n_bseg):
        i2 = (i + 1) % n_bseg
        for j in range(len(barrel_prof) - 1):
            bm_r.faces.new((br[i][j], br[i2][j], br[i2][j + 1], br[i][j + 1]))
    finish_mesh_obj(f"Wheel_{prefix}_RimBarrel", bm_r, (cx, cy, cz), m_rim_dark, spin_p, smooth=True, edge_split_deg=38.0)

    # 3b. Dished Steel Wheel Face with 10 REAL Circular Cooling Holes!
    #   4 concentric rings: inner hub rim (r=0.070), hole inner edge (r_hole - rad_h), hole outer edge, rim lip (r=rim_r*0.86)
    #   Construct using polar grid + hole rings per sector.
    bm_f = bmesh.new()
    x_face = s * hw * 0.38       # dish center plane
    x_lip = s * hw * 0.58        # outer lip plane
    r_outer = rim_r * 0.88       # 0.175 m
    r_inner = 0.072              # hub center dish
    n_holes = 10
    hole_r_center = 0.126
    hole_rad = 0.0225
    arc_per_hole = 6             # vertices around each circular hole
    # For each sector angle, build quad strips connecting outer ring -> hole rings -> inner ring
    # Create outer ring & inner ring vertices (N = n_holes * arc_per_hole)
    n_ring = n_holes * arc_per_hole
    ring_out, ring_in = [], []
    for k in range(n_ring):
        a = 2.0 * math.pi * k / n_ring
        # Outer ring slightly stepped inward toward lip
        ro = r_outer
        xo = x_lip if k % 2 == 0 else x_lip - s * 0.004
        ring_out.append(bm_f.verts.new((x_lip, math.cos(a) * ro, math.sin(a) * ro)))
        ring_in.append(bm_f.verts.new((x_face - s * 0.012, math.cos(a) * r_inner, math.sin(a) * r_inner)))

    # Create hole circle rings
    hole_rings = []
    for hk in range(n_holes):
        ha = 2.0 * math.pi * (hk + 0.5) / n_holes  # centered between sector splits
        hcx, hcy, hcz = s * (x_face + 0.004), math.cos(ha) * hole_r_center, math.sin(ha) * hole_r_center
        hr = []
        for j in range(arc_per_hole):
            # Angle around the circular hole in YZ plane
            ta = 2.0 * math.pi * (j + 0.5) / arc_per_hole
            hy = hcy + math.cos(ta) * hole_rad
            hz = hcz + math.sin(ta) * hole_rad
            hr.append(bm_f.verts.new((hcx, hy, hz)))
        hole_rings.append(hr)

    # Connect outer ring and inner ring to the 10 hole rings by splitting each sector of arc_per_hole verts
    # For each hole hk, the outer arc is at angles between (hk+0.5)/n_holes and (hk+1.5)/n_holes,
    # approximated by 6 boundary vertices: outer sector uses vertices [hk*arc_per_hole .. hk*arc_per_hole+arc_per_hole]
    # Wait: since hole centers are at (hk+0.5)*2pi/n_holes, the 6 vertices around each hole are:
    # outer vertex k_index = (hk * arc_per_hole + j) % n_ring
    for hk in range(n_holes):
        hr = hole_rings[hk]
        m = arc_per_hole  # 6
        # We connect around the hole clockwise: outer ring -> hole ring -> inner ring
        for j in range(m):
            k0 = (hk * m + j) % n_ring
            k1 = (hk * m + j + 1) % n_ring
            h0 = hr[j]
            h1 = hr[(j + 1) % m]
            # Outer strip: ring_out[k0], ring_out[k1], h1, h0
            bm_f.faces.new((ring_out[k0], ring_out[k1], h1, h0))
            # Inner strip: h0, h1, ring_in[k1], ring_in[k0]
            bm_f.faces.new((h0, h1, ring_in[k1], ring_in[k0]))
    # Add hole flange depth (short inward cylinder wall around each hole for realistic stamped steel thickness)
    for hk in range(n_holes):
        hr = hole_rings[hk]
        ha = 2.0 * math.pi * (hk + 0.5) / n_holes
        hcx = s * (x_face + 0.004)
        back = []
        for j in range(arc_per_hole):
            ta = 2.0 * math.pi * (j + 0.5) / arc_per_hole
            hy = math.cos(ha) * hole_r_center + math.cos(ta) * hole_rad
            hz = math.sin(ha) * hole_r_center + math.sin(ta) * hole_rad
            back.append(bm_f.verts.new((hcx - s * 0.018, hy, hz)))
        for j in range(arc_per_hole):
            j2 = (j + 1) % arc_per_hole
            bm_f.faces.new((hr[j], back[j], back[j2], hr[j2]))
    # Close inner hub back plate and outer rim lip back cylinder
    ctr_f = bm_f.verts.new((s * (x_face - 0.010), 0.0, 0.0))
    for k in range(n_ring):
        k2 = (k + 1) % n_ring
        bm_f.faces.new((ctr_f, ring_in[k], ring_in[k2]))
    # outer vertical lip wall from ring_out back to barrel outer edge
    lip_back = [bm_f.verts.new((s * hw * 0.42, math.cos(2 * math.pi * k / n_ring) * r_outer,
                                math.sin(2 * math.pi * k / n_ring) * r_outer)) for k in range(n_ring)]
    for k in range(n_ring):
        k2 = (k + 1) % n_ring
        bm_f.faces.new((ring_out[k], lip_back[k], lip_back[k2], ring_out[k2]))
    finish_mesh_obj(f"Wheel_{prefix}_Rim", bm_f, (cx, cy, cz), m_rim_steel, spin_p, smooth=True, edge_split_deg=36.0, uv_scale=1.2)

    # 4. Central Steel Hub Dome & 6 Lug Bolts + Tire Valve Stem
    add_cyl(f"Wheel_{prefix}_Hub", (cx + s * hw * 0.47, cy, cz), 0.068, 0.085, m_rim_steel, spin_p, segs=20, axis="X", bevel=0.012)
    add_cyl(f"Wheel_{prefix}_HubCap", (cx + s * hw * 0.56, cy, cz), 0.036, 0.028, mats["dark_trim"], spin_p, segs=18, axis="X", bevel=0.008)

    bm_b = bmesh.new()
    n_lug = 6
    lug_r_ring = 0.078
    for k in range(n_lug):
        a = k * (2.0 * math.pi / n_lug) + 0.26
        res = bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=6, radius1=0.0115, radius2=0.0115, depth=0.036)
        bmesh.ops.rotate(bm_b, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=res["verts"])
        bmesh.ops.translate(bm_b, vec=Vector((s * hw * 0.49, math.cos(a) * lug_r_ring, math.sin(a) * lug_r_ring)), verts=res["verts"])
    # Tire valve stem on outer rim lip
    res_v = bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=8, radius1=0.0055, radius2=0.0045, depth=0.030)
    bmesh.ops.rotate(bm_b, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=res_v["verts"])
    bmesh.ops.translate(bm_b, vec=Vector((s * hw * 0.64, rim_r * 0.86, 0.0)), verts=res_v["verts"])
    finish_mesh_obj(f"Wheel_{prefix}_Bolts", bm_b, (cx, cy, cz), mats["steel_bright"], spin_p, smooth=False, edge_split_deg=None)


# =============================================================================
# 1. CHASSIS, SUSPENSION, EXHAUST, FUEL TANK & CDI ENGINE BAY
# =============================================================================
def build_chassis_and_engine(mats):
    # Ladder frame chassis rails (safely inside wheel track)
    for sx in (-0.40, 0.40):
        st = "R" if sx > 0 else "L"
        add_box(f"Chassis_Rail_{st}", (sx, -0.10, 0.35), (0.095, 4.88, 0.135), mats["steel"], bevel=0.01)
        # Rear parabolic leaf spring pack + shock absorber
        pts_leaf = [(sx * 1.15, Y_RA + 0.58, 0.39), (sx * 1.15, Y_RA, 0.30), (sx * 1.15, Y_RA - 0.58, 0.39)]
        add_tube_path(f"Rear_LeafSpring_{st}", pts_leaf, 0.026, mats["steel"], segs=8)
        add_cyl(f"Rear_Shock_{st}", (sx * 1.28, Y_RA - 0.10, 0.45), 0.025, 0.34, mats["dark_trim"], segs=12, axis="Z", rot=(0.14, 0, 0))
    for cy in (-2.36, -1.65, -0.82, 0.0, 0.72, 1.65, 2.32):
        add_box(f"Chassis_Cross_{int((cy+4)*10)}", (0.0, cy, 0.34), (0.86, 0.085, 0.09), mats["steel"], bevel=0.008)

    # Live rear axle tube, differential pumpkin & driveshaft
    add_cyl("Rear_Axle_Tube", (0.0, Y_RA, WR), 0.058, 1.48, mats["steel"], segs=16, axis="X")
    add_cyl("Rear_Diff_Housing", (0.0, Y_RA, WR), 0.14, 0.24, mats["steel"], segs=18, axis="Y", bevel=0.03)
    add_cyl("Driveshaft_Main", (0.0, 0.0, 0.385), 0.036, 3.12, mats["steel"], segs=12, axis="Y")
    # Exhaust pipe, muffler & tailpipe (kept inside chassis width)
    offs = [(-0.46, 1.38, 0.31), (-0.54, 0.40, 0.28), (-0.54, -1.55, 0.28), (-0.62, -2.56, 0.27)]
    add_tube_path("Exhaust_Pipe", offs, 0.030, mats["exhaust"], segs=10)
    add_cyl("Exhaust_Muffler", (-0.54, -0.92, 0.30), 0.095, 0.74, mats["exhaust"], segs=16, axis="Y", bevel=0.02)
    add_box("Fuel_Tank_Diesel", (0.52, -0.18, 0.35), (0.32, 1.06, 0.23), mats["dark_trim"], bevel=0.025)

    # Engine Bay (under articulated Hood_Pivot: Y 1.40..2.34, Z 0.48..1.10 — zero hood clipping!)
    add_box("Engine_Block_CDI", (0.0, 1.86, 0.70), (0.42, 0.62, 0.42), mats["engine_alu"], bevel=0.025, segs=3)
    add_box("Engine_ValveCover_CDI", (0.0, 1.86, 0.93), (0.32, 0.56, 0.085), mats["dark_trim"], bevel=0.02, segs=3)
    for k in range(5):
        iy = 1.63 + k * 0.11
        add_cyl(f"Engine_InjectorPipe_{k}", (-0.15, iy, 0.91), 0.010, 0.14, mats["chrome"], segs=10, axis="X")
        add_tube_path(f"Engine_IntakeRunner_{k}", [(0.17, iy, 0.89), (0.26, iy, 0.86), (0.28, iy, 0.78)], 0.020, mats["engine_alu"], segs=10)
    add_cyl("Engine_TurboCompressor", (-0.27, 1.80, 0.76), 0.068, 0.065, mats["engine_alu"], segs=20, axis="Y", bevel=0.012)
    add_cyl("Engine_TurboTurbine", (-0.27, 1.72, 0.76), 0.062, 0.060, mats["exhaust"], segs=20, axis="Y", bevel=0.012)
    add_cyl("Engine_Alternator", (0.24, 2.12, 0.78), 0.064, 0.10, mats["engine_alu"], segs=18, axis="Y", bevel=0.012)
    for px, pz, pr in [(0.0, 0.60, 0.078), (0.0, 0.79, 0.058), (0.24, 0.78, 0.034), (-0.19, 0.70, 0.045)]:
        add_cyl(f"Engine_Pulley_{int((px+1)*100)}_{int(pz*100)}", (px, 2.20, pz), pr, 0.025, mats["steel"], segs=18, axis="Y", bevel=0.005)
    add_box("Radiator_FrontCore", (0.0, 2.34, 0.75), (0.88, 0.075, 0.48), mats["radiator"], bevel=0.01)
    add_cyl("Radiator_FanShroud", (0.0, 2.27, 0.75), 0.21, 0.052, mats["dark_trim"], segs=24, axis="Y", bevel=0.008)
    for k in range(7):
        a = k * (2.0 * math.pi / 7.0)
        add_box(f"Radiator_FanBlade_{k}", (math.cos(a) * 0.10, 2.26, 0.75 + math.sin(a) * 0.10), (0.15, 0.011, 0.042), mats["dark_trim"], rot=(0.35, a, 0), bevel=0.003)
    add_box("Battery_12V", (-0.54, 1.98, 0.78), (0.23, 0.28, 0.20), mats["dark_trim"], bevel=0.015, segs=3)
    for bx, bmat in [(-0.48, mats["red_accent"]), (-0.60, mats["steel_bright"])]:
        add_cyl(f"Battery_Post_{int((bx+1)*100)}", (bx, 2.04, 0.89), 0.011, 0.030, bmat, segs=10, axis="Z")
    add_box("Airbox_Filter", (0.52, 2.04, 0.82), (0.24, 0.32, 0.20), mats["dark_trim"], bevel=0.018, segs=3)
    add_tube_path("AirIntake_Hose", [(0.42, 2.04, 0.86), (0.26, 2.00, 0.92), (0.13, 1.92, 0.90)], 0.034, mats["rubber_seal"], segs=12)
    add_cyl("Coolant_Bottle", (-0.50, 1.76, 0.92), 0.070, 0.14, mats["reverse"], segs=18, axis="Z", bevel=0.022)
    add_cyl("Coolant_Cap", (-0.50, 1.76, 1.00), 0.030, 0.024, mats["dark_trim"], segs=14, axis="Z", bevel=0.005)
    add_cyl("Engine_BrakeBooster", (-0.40, 1.56, 0.94), 0.108, 0.080, mats["dark_trim"], segs=18, axis="Y", bevel=0.016)
    add_tube_path("Engine_CoolantHose_Top", [(0.05, 1.96, 0.89), (0.13, 2.14, 0.91), (0.26, 2.28, 0.89)], 0.022, mats["rubber_seal"], segs=10)
    add_tube_path("Engine_IntercoolerPipe", [(-0.21, 1.90, 0.81), (-0.34, 2.12, 0.76), (-0.40, 2.30, 0.63)], 0.030, mats["steel_bright"], segs=10)
    for sx in (-0.68, 0.68):
        add_cyl(f"Engine_HoodStrut_{'R' if sx > 0 else 'L'}", (sx, 1.96, 1.08), 0.010, 0.48, mats["steel"], segs=8, axis="Y", rot=(-0.22, 0, 0))


# =============================================================================
# 2. WALKABLE CARGO BAY (100% STRICTLY INSIDE OUTER SHELL — ZERO POKE-THROUGH!)
# =============================================================================
def build_cargo_bay(mats):
    # Anti-slip phenolic plywood floor (top at Z ~ 0.610; matches placedveh y=0.62 anchor)
    add_box("Cargo_Floor_Plywood", (0.0, -1.28, Z_FLOOR), (W - 0.175, 2.72, 0.060), mats["cargo_floor"], bevel=0.008, uv_scale=0.65)
    add_box("Cargo_RearThreshold_Alu", (0.0, Y_REAR + 0.145, Z_FLOOR + 0.032), (1.62, 0.085, 0.016), mats["diamond_plate"])
    # Subtle corrugated galvanized anti-slip floor ribs (top at Z=0.625)
    for rx in (-0.76, -0.62, -0.48, -0.34, -0.20, -0.06, 0.06, 0.20, 0.34, 0.48, 0.62, 0.76):
        add_box(f"Cargo_Rib_Floor_{int((rx+1)*100)}", (rx, -1.30, Z_FLOOR + 0.036), (0.026, 2.44, 0.012), mats["cargo_wall"], bevel=0.003)
    # 8 recessed steel tie-down D-ring cups with 3D hinged shackle loops
    for ty in (-2.32, -1.18, -0.38, 0.28):
        for sx in (-0.82, 0.82):
            tag_r = f"{int((ty+3)*10)}_{'R' if sx > 0 else 'L'}"
            add_box(f"Cargo_TieCup_{tag_r}", (sx, ty, Z_FLOOR + 0.036), (0.072, 0.082, 0.014), mats["steel"], bevel=0.004)
            add_tube_path(
                f"Cargo_TieRing_{tag_r}",
                [(sx - 0.021, ty - 0.021, Z_FLOOR + 0.044), (sx - 0.021, ty + 0.023, Z_FLOOR + 0.047),
                 (sx + 0.021, ty + 0.023, Z_FLOOR + 0.047), (sx + 0.021, ty - 0.021, Z_FLOOR + 0.044)],
                0.006, mats["steel_bright"], segs=8,
            )

    # Interior rear wheelhouse boxes (smooth arched tubs, strictly inside inner wall!)
    for sx in (-1, 1):
        st = "R" if sx > 0 else "L"
        arch_pts = []
        # Smooth arch profile over rear wheel (Y_RA=-1.65, WR=0.355, R_TUB=0.38)
        arch_pts.append((Y_RA - 0.355, Z_FLOOR + 0.03))
        for k in range(13):
            a = math.pi * k / 12.0
            arch_pts.append((Y_RA + 0.355 * math.cos(a), Z_FLOOR + 0.03 + 0.235 * math.sin(a)))
        arch_pts.append((Y_RA + 0.355, Z_FLOOR + 0.03))
        # Recessed into wall only to |x|=0.895 (outer wall inner face is at ~0.942 -> 4.7cm clearance!)
        x0 = (0.65 if sx > 0 else -0.895)
        x1 = (0.895 if sx > 0 else -0.65)
        add_extruded_profile_x(f"Cargo_ArchTub_{st}", arch_pts, x0, x1, mats["cargo_wall"], bevel=0.014)
        # Removed floating plywood ArchTubCap (defect #5 Round 3: clean white wheel-arch housing)

    # Interior birch plywood + galvanized wall lining following exact inner_wall_x(z) - 0.012
    def build_inner_wall(name, side_sign, y_front, y_rear, z_bot, z_top, mat, thickness=0.014, inset=0.072, uv_s=1.4):
        bm = bmesh.new()
        ny, nz = 10, 7
        g_o, g_i = [], []
        for iy in range(ny + 1):
            yy = y_front + (y_rear - y_front) * (iy / ny)
            ro, ri = [], []
            for iz in range(nz + 1):
                zz = z_bot + (z_top - z_bot) * (iz / nz)
                xi_surf = side_sign * (side_x(zz) - inset - thickness)
                xo_back = side_sign * (side_x(zz) - inset)
                ro.append(bm.verts.new((xi_surf, yy, zz)))
                ri.append(bm.verts.new((xo_back, yy, zz)))
            g_o.append(ro)
            g_i.append(ri)
        for iy in range(ny):
            for iz in range(nz):
                bm.faces.new((g_o[iy][iz], g_o[iy + 1][iz], g_o[iy + 1][iz + 1], g_o[iy][iz + 1]))
                bm.faces.new((g_i[iy][iz], g_i[iy][iz + 1], g_i[iy + 1][iz + 1], g_i[iy + 1][iz]))
            bm.faces.new((g_o[iy][0], g_i[iy][0], g_i[iy + 1][0], g_o[iy + 1][0]))
            bm.faces.new((g_o[iy][-1], g_o[iy + 1][-1], g_i[iy + 1][-1], g_i[iy][-1]))
        for iz in range(nz):
            bm.faces.new((g_o[0][iz], g_o[0][iz + 1], g_i[0][iz + 1], g_i[0][iz]))
            bm.faces.new((g_o[-1][iz], g_i[-1][iz], g_i[-1][iz + 1], g_o[-1][iz + 1]))
        ctr = sum((v.co for v in bm.verts), Vector((0, 0, 0))) / len(bm.verts)
        for v in bm.verts:
            v.co -= ctr
        return finish_mesh_obj(name, bm, ctr, mat, smooth=True, edge_split_deg=44.0, uv_scale=uv_s)

    build_inner_wall("Cargo_BirchLiner_L", -1.0, -0.05, -2.56, 0.64, 2.06, mats["cargo_birch"], inset=0.074)
    build_inner_wall("Cargo_BirchLiner_R", +1.0, -1.22, -2.56, 0.64, 2.06, mats["cargo_birch"], inset=0.074)
    # Upper white/galvanized ceiling-side panels (above 2.02m follows roof)
    build_inner_wall("Cargo_GalvUpper_L", -1.0, -0.05, -2.56, 2.04, 2.20, mats["cargo_wall"], inset=0.074)
    build_inner_wall("Cargo_GalvUpper_R", +1.0, -1.22, -2.56, 2.04, 2.20, mats["cargo_wall"], inset=0.074)

    # Vertical galvanized structural wall ribs: curved profiles strictly hugging inner_wall_x(z) with >= 5cm clearance!
    def add_curved_wall_rib(name, side_sign, ry, z_bot=0.64, z_top=2.08, width_y=0.055, depth_x=0.030, inset=0.076, mat=None):
        bm = bmesh.new()
        nz = 8
        rings = []
        for iz in range(nz + 1):
            zz = z_bot + (z_top - z_bot) * (iz / nz)
            x_out = side_sign * (side_x(zz) - inset - 0.002)
            x_in = side_sign * (side_x(zz) - inset - depth_x)
            # 4-vertex rounded rectangular cross-section at station z
            y0, y1 = ry - width_y * 0.5, ry + width_y * 0.5
            rings.append([
                bm.verts.new((x_out, y0, zz)),
                bm.verts.new((x_out, y1, zz)),
                bm.verts.new((x_in, y1 + 0.008, zz)),
                bm.verts.new((x_in, y0 - 0.008, zz)),
            ])
        for iz in range(nz):
            for j in range(4):
                j2 = (j + 1) % 4
                bm.faces.new((rings[iz][j], rings[iz + 1][j], rings[iz + 1][j2], rings[iz][j2]))
        bm.faces.new(rings[0])
        bm.faces.new(list(reversed(rings[-1])))
        ctr = sum((v.co for v in bm.verts), Vector((0, 0, 0))) / len(bm.verts)
        for v in bm.verts:
            v.co -= ctr
        return finish_mesh_obj(name, bm, ctr, mat, smooth=True, edge_split_deg=40.0, uv_scale=0.9)

    for ry in (-2.50, -2.16, -1.82, -1.48, -1.10, -0.76, -0.42, -0.10):
        add_curved_wall_rib(f"Cargo_WallRib_L_{int((ry+3)*100)}", -1.0, ry, mat=mats["cargo_wall"])
    for ry in (-2.50, -2.16, -1.82, -1.48):
        add_curved_wall_rib(f"Cargo_WallRib_R_{int((ry+3)*100)}", +1.0, ry, mat=mats["cargo_wall"])

    # Airline lashing rails along left & right inner walls (strictly inside)
    add_box("Cargo_LashRail_L", (-(side_x(1.32) - 0.112), -1.30, 1.32), (0.022, 2.36, 0.058), mats["steel_bright"], bevel=0.005)
    add_box("Cargo_LashRail_R", (+(side_x(1.32) - 0.112), -1.88, 1.32), (0.022, 1.26, 0.058), mats["steel_bright"], bevel=0.005)
    for bi in range(9):
        add_cyl(f"Cargo_LashBolt_L_{bi}", (-(side_x(1.32) - 0.126), -2.36 + bi * 0.265, 1.32), 0.007, 0.011, mats["steel"], segs=8, axis="X")
    for bi in range(5):
        add_cyl(f"Cargo_LashBolt_R_{bi}", (+(side_x(1.32) - 0.126), -2.36 + bi * 0.24, 1.32), 0.007, 0.011, mats["steel"], segs=8, axis="X")

    # 8 Curved Interior Roof Bows strictly >= 5.5cm inside outer roof skin!
    for ry in (-2.42, -2.08, -1.72, -1.34, -0.96, -0.58, -0.22, 0.02):
        bm_bow = bmesh.new()
        nx = 12
        half_w = 0.78
        rings = []
        for ix in range(nx + 1):
            xf = -half_w + 2.0 * half_w * (ix / nx)
            z_top_bow = roof_outer_z(ry, xf) - 0.062   # >= 6.2cm clearance from outer roof skin!
            z_bot_bow = z_top_bow - 0.032
            y0, y1 = ry - 0.024, ry + 0.024
            rings.append([
                bm_bow.verts.new((xf, y0, z_top_bow)),
                bm_bow.verts.new((xf, y1, z_top_bow)),
                bm_bow.verts.new((xf, y1, z_bot_bow)),
                bm_bow.verts.new((xf, y0, z_bot_bow)),
            ])
        for ix in range(nx):
            for j in range(4):
                j2 = (j + 1) % 4
                bm_bow.faces.new((rings[ix][j], rings[ix + 1][j], rings[ix + 1][j2], rings[ix][j2]))
        bm_bow.faces.new(rings[0])
        bm_bow.faces.new(list(reversed(rings[-1])))
        ctr_bow = sum((v.co for v in bm_bow.verts), Vector((0, 0, 0))) / len(bm_bow.verts)
        for v in bm_bow.verts:
            v.co -= ctr_bow
        finish_mesh_obj(f"Cargo_RoofBow_{int((ry+3)*100)}", bm_bow, ctr_bow, mats["cargo_wall"], smooth=True, edge_split_deg=42.0, uv_scale=0.9)

    # Twin LED cargo dome lights mounted safely under interior roof crown
    for dy in (-1.82, -0.45):
        z_dom = roof_outer_z(dy, 0.0) - 0.095
        add_box(f"Cargo_Dome_Light_{int((dy+3)*10)}", (0.0, dy, z_dom), (0.26, 0.11, 0.024), mats["headlight_led"], bevel=0.005)

    # Steel partition bulkhead behind cab at Y = 0.01 with glazed pass-through window & 3 guard bars
    by_bh = 0.01
    bh_hw = side_x(1.35) - 0.080   # ~0.917 (fits strictly inside inner walls)
    add_box("Bulkhead_Lower", (0.0, by_bh, 0.97), (2.0 * bh_hw, 0.055, 0.72), mats["cargo_wall"], bevel=0.008)
    add_box("Bulkhead_Left", (-0.63, by_bh, 1.66), (0.50, 0.055, 0.66), mats["cargo_wall"], bevel=0.008)
    add_box("Bulkhead_Right", (0.63, by_bh, 1.66), (0.50, 0.055, 0.66), mats["cargo_wall"], bevel=0.008)
    # Bulkhead top spans Z 1.97..2.18 (strictly under curved roof crown & inner ceiling) instead of poking through roof at Z=2.43
    add_box("Bulkhead_Top", (0.0, by_bh, 2.075), (1.74, 0.055, 0.210), mats["cargo_wall"], bevel=0.008)
    add_box("Bulkhead_Glass", (0.0, by_bh, 1.66), (0.74, 0.014, 0.62), mats["glass"])
    for gz in (1.52, 1.66, 1.80):
        add_cyl(f"Bulkhead_GuardBar_{int(gz*100)}", (0.0, by_bh - 0.034, gz), 0.008, 0.74, mats["steel"], segs=8, axis="X")


# =============================================================================
# 3. SCULPTED CARGO BODY SHELL, VAULTED HIGH ROOF, SLIDING TRACK & RUB STRIPS
# =============================================================================
def build_cargo_body_shell(mats):
    # Full vaulted high-roof + aerodynamic front cap
    add_roof_shell(mats)

    # Left cargo side wall with true circular rear wheel-arch cutout (terminates at rear corner arc y=-2.60)
    # Callable z_top hugs roof_edge_z(y) continuously at the cantrail shoulder (zero overhang/step!)
    add_side_panel_with_arch(
        "Body_Left_CargoWall", -1.0, Y_B_PILLAR + 0.005, Y_REAR + 0.140, Z_SILL, lambda yy: roof_edge_z(yy) - 0.004,
        thickness=0.068, mat=mats["paint"], arch_y=Y_RA, arch_z=WR, arch_r=R_ARCH,
    )
    # Right cargo rear quarter behind sliding door with true circular rear wheel-arch cutout
    add_side_panel_with_arch(
        "Body_Right_RearWall", +1.0, Y_SLIDE_REAR - 0.005, Y_REAR + 0.140, Z_SILL, lambda yy: roof_edge_z(yy) - 0.004,
        thickness=0.068, mat=mats["paint"], arch_y=Y_RA, arch_z=WR, arch_r=R_ARCH,
    )
    # Right sliding door sill & upper cantrail header (follows roof shoulder seamlessly)
    add_side_panel_with_arch(
        "Body_Right_SlideSill", +1.0, Y_B_PILLAR - 0.005, Y_SLIDE_REAR + 0.005, Z_SILL, 0.585,
        thickness=0.068, mat=mats["paint"], arch_y=None,
    )
    add_side_panel_with_arch(
        "Body_Right_SlideHeader", +1.0, Y_B_PILLAR - 0.005, Y_SLIDE_REAR - 0.005, 2.045, lambda yy: roof_edge_z(yy) - 0.004,
        thickness=0.068, mat=mats["paint"], arch_y=None,
    )

    # Rounded rear corner pillars (R~0.095m) flush with rear barn door plane & taillights — zero protruding tail fins!
    y_rear_face = Y_REAR + 0.045  # -2.695
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        bm_rc = bmesh.new()
        z_sts_rc = [Z_SILL, 0.54, 0.72, 0.94, 1.18, 1.44, 1.70, 1.92, 2.08, 2.18, 2.229]
        t_rc = 0.055
        n_arc = 5
        rc_rings = []
        for zz in z_sts_rc:
            xw = side_x(zz)
            # Corner arc radius (smooth ~0.095m rounded Sprinter rear corner)
            r_c = min(0.095, max(0.02, xw - 0.812))
            xc = xw - r_c
            outer_pts = [(0.800, y_rear_face)]
            inner_pts = [(0.800, y_rear_face + t_rc)]
            for k in range(n_arc + 1):
                th = (math.pi * 0.5) * (k / n_arc)
                ox = xc + r_c * math.sin(th)
                oy = y_rear_face + r_c * (1.0 - math.cos(th))
                outer_pts.append((ox, oy))
                # Inset inner skin along inward normal
                ix = ox - t_rc * math.sin(th)
                iy = oy + t_rc * math.cos(th)
                inner_pts.append((ix, iy))
            # Close ring: outer front->corner then inner corner->door edge
            ring_pts2 = outer_pts + list(reversed(inner_pts))
            rc_rings.append([bm_rc.verts.new((sx * px, py, zz)) for (px, py) in ring_pts2])
        n_r = len(rc_rings[0])
        for i in range(len(rc_rings) - 1):
            for j in range(n_r):
                j2 = (j + 1) % n_r
                bm_rc.faces.new((rc_rings[i][j], rc_rings[i][j2], rc_rings[i + 1][j2], rc_rings[i + 1][j]))
        bm_rc.faces.new(list(reversed(rc_rings[0])))
        bm_rc.faces.new(rc_rings[-1])
        ctr_rc = sum((v.co for v in bm_rc.verts), Vector((0, 0, 0))) / len(bm_rc.verts)
        for v in bm_rc.verts:
            v.co -= ctr_rc
        finish_mesh_obj(f"Body_RearCorner_{st}", bm_rc, ctr_rc, mats["paint"], smooth=True, edge_split_deg=44.0, uv_scale=0.75)

    # Rear header lofted across flat-top roof crown arch underside, flush with rear doors & rounded corners
    bm_rh = bmesh.new()
    ny_rh, nx_rh = 4, 20
    g_rh = []
    for iy in range(ny_rh + 1):
        yy = y_rear_face - 0.012 + 0.105 * (iy / ny_rh)
        row = []
        for ix in range(nx_rh + 1):
            xx = -0.806 + 1.612 * (ix / nx_rh)
            z_top = roof_outer_z(yy, xx) - 0.032
            z_bot = 2.195
            row.append(bm_rh.verts.new((xx, yy, max(z_top, z_bot + 0.010))))
        g_rh.append(row)
    g_rh_b = [[bm_rh.verts.new((v.co.x, v.co.y, z_bot)) for v in row] for row in g_rh]
    for iy in range(ny_rh):
        for ix in range(nx_rh):
            bm_rh.faces.new((g_rh[iy][ix], g_rh[iy][ix + 1], g_rh[iy + 1][ix + 1], g_rh[iy + 1][ix]))
            bm_rh.faces.new((g_rh_b[iy][ix], g_rh_b[iy + 1][ix], g_rh_b[iy + 1][ix + 1], g_rh_b[iy][ix + 1]))
        bm_rh.faces.new((g_rh[iy][0], g_rh[iy + 1][0], g_rh_b[iy + 1][0], g_rh_b[iy][0]))
        bm_rh.faces.new((g_rh[iy][-1], g_rh_b[iy][-1], g_rh_b[iy + 1][-1], g_rh[iy + 1][-1]))
    for ix in range(nx_rh):
        bm_rh.faces.new((g_rh[0][ix], g_rh_b[0][ix], g_rh_b[0][ix + 1], g_rh[0][ix + 1]))
        bm_rh.faces.new((g_rh[-1][ix], g_rh[-1][ix + 1], g_rh_b[-1][ix + 1], g_rh_b[-1][ix]))
    ctr_rh = sum((v.co for v in bm_rh.verts), Vector((0, 0, 0))) / len(bm_rh.verts)
    for v in bm_rh.verts:
        v.co -= ctr_rh
    finish_mesh_obj("Body_RearHeader", bm_rh, ctr_rh, mats["paint"], smooth=True, edge_split_deg=46.0, uv_scale=0.7)
    # Clean rear sill frame below barn door threshold, flush with rounded corner pillars
    add_box("Body_RearSillLower", (0.0, y_rear_face + 0.032, 0.500), (1.60, 0.080, 0.165), mats["paint"], bevel=0.012)

    # High-mounted 3rd brake light (CHMSL) recessed flush into rear roof header face under crown
    add_box("Rear_CHMSL_Housing", (0.0, y_rear_face - 0.018, 2.305), (0.34, 0.042, 0.056), mats["dark_trim"], bevel=0.008)
    add_box("Rear_CHMSL_Lens", (0.0, y_rear_face - 0.038, 2.305), (0.28, 0.016, 0.034), mats["taillight_chmsl"], bevel=0.004)

    # NOTE: Removed protruding black roof drip rails (defect #5: dark rail bar along side roof line)

    # Signature black protective lower rubbing strips along cargo flanks + front fender strips (end before rounded rear corner)
    add_curved_rub_strip("RubStrip_LeftCargo", -1.0, Y_B_PILLAR, Y_REAR + 0.155, mat=mats["dark_trim"])
    add_curved_rub_strip("RubStrip_RightRear", +1.0, Y_SLIDE_REAR, Y_REAR + 0.155, mat=mats["dark_trim"])

    # Subtle stamped horizontal waist crease along cargo flanks (z=1.24)
    for sx, y0, y1, tag in [(-1.0, Y_B_PILLAR - 0.02, Y_REAR + 0.165, "L"), (+1.0, Y_SLIDE_REAR - 0.02, Y_REAR + 0.165, "R")]:
        add_curved_body_crease(f"Body_WaistCrease_{tag}", sx, y0, y1, 1.255, 0.036, 0.009, mats["paint"])

    # Right sliding door recessed external guide rail channel & chrome/galvanized runner above rear wheel arch!
    # Sliding door rear edge at Y=-1.18; when opened, Door_RR slides 1.15m rearward along this rail (Y -1.14 -> -2.30)
    rail_y_center = -1.74
    rail_len = 1.24
    x_rail = side_x(1.31)
    add_box("SlideDoor_TrackRecess_R", (+(x_rail - 0.002), rail_y_center, 1.315), (0.022, rail_len + 0.08, 0.072), mats["dark_trim"], bevel=0.006)
    add_box("SlideDoor_GuideRail_R", (+(x_rail + 0.013), rail_y_center, 1.315), (0.018, rail_len, 0.036), mats["chrome"], bevel=0.005)

    # Fuel filler door on left rear quarter behind rear wheel arch
    add_cyl("Body_FuelFillerCap_L", (-(side_x(0.92) + 0.002), -2.22, 0.92), 0.068, 0.012, mats["paint"], segs=20, axis="X", bevel=0.003)
    add_tube_path(
        "Body_FuelFillerSeam_L",
        [(-(side_x(0.92) + 0.007), -2.22 + 0.062 * math.cos(2 * math.pi * k / 20), 0.92 + 0.062 * math.sin(2 * math.pi * k / 20)) for k in range(20)],
        0.0035, mats["dark_trim"], segs=6, closed=True,
    )


def add_curved_body_crease(name, side_sign, y_front, y_rear, z_mid, height, depth, mat, parent=None):
    """Subtle stamped waist line crease hugging side_x(z)."""
    bm = bmesh.new()
    ny = 16
    z0, z1, z2 = z_mid - height * 0.5, z_mid, z_mid + height * 0.5
    rings = []
    for i in range(ny + 1):
        yy = y_front + (y_rear - y_front) * (i / ny)
        xb = side_sign * (side_x(z0) - 0.003)
        xm = side_sign * (side_x(z1) + depth)
        xt = side_sign * (side_x(z2) - 0.003)
        xi = side_sign * (side_x(z1) - 0.012)
        rings.append([
            bm.verts.new((xb, yy, z0)), bm.verts.new((xi, yy, z1)),
            bm.verts.new((xt, yy, z2)), bm.verts.new((xm, yy, z1)),
        ])
    for i in range(ny):
        for j in range(4):
            j2 = (j + 1) % 4
            bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j2], rings[i][j2]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    ctr = sum((v.co for v in bm.verts), Vector((0, 0, 0))) / len(bm.verts)
    for v in bm.verts:
        v.co -= ctr
    return finish_mesh_obj(name, bm, ctr, mat, parent, smooth=True, edge_split_deg=50.0, uv_scale=0.8)


# =============================================================================
# 4. SCULPTED FRONT NOSE, FENDERS, GRILLE, CRYSTAL HEADLIGHTS, BUMPER & COWL
# =============================================================================
def build_front_fenders_and_nose(mats):
    """
    Build a unified, watertight Mercedes Sprinter W903 front cab fascia:
      - Rounded front corner plan curve (front_fascia_y) wrapping smoothly from side_x(z) into nose
      - Sculpted fender crowns matching hood_top_z(y, x) with ZERO step/slit at the hood seam
      - Flush A-pillars hugging the curved windshield rubber seal + roof header + closed cantrail
      - Wrap-around crystal headlights and amber corner turn signals set flush on curved corners
      - NO protruding vertical white cardboard flaps; fender side panels terminate at Y=2.245
    """
    # 1b. Continuous painted white cab upper side cantrail closing B-pillar -> roof -> A-pillar (watertight!)
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        add_side_panel_with_arch(
            f"Body_CabSideCantrail_{tag}", sx, 0.955, 0.055, 1.970, lambda yy: roof_edge_z(yy) + 0.004,
            thickness=0.066, mat=mats["paint"], arch_y=None, edge_split_deg=50.0,
        )

    # 2. Front fenders, crowns & unified rounded Sprinter nose fascia
    def fascia_x_samples():
        # Dense X stations from center to outer flank for smooth rounded front fascia loft
        return [0.0, 0.18, 0.36, 0.50, 0.62, 0.72, 0.79, 0.84, 0.875, 0.902, 0.922, 0.938, 0.950, 0.960, 0.967]

    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        # Front fender side skin with circular wheel arch, terminating at Y=2.245 where rounded nose begins
        add_side_panel_with_arch(
            f"Body_FrontFender_{st}", sx, 2.245, Y_DOOR_FRONT, Z_SILL, 1.045,
            thickness=0.072, mat=mats["paint"], arch_y=Y_FA, arch_z=WR, arch_r=R_ARCH,
        )
        # Smooth upper fender crown seamlessly meeting hood edge at x=hw_y with ZERO gap/slit
        bm = bmesh.new()
        # Terminate at Y=2.238 where rounded front fascia wraps seamlessly around corner
        y_sts = [2.238, 2.16, 2.04, 1.86, 1.64, 1.42, 1.175]
        rings = []
        for yy in y_sts:
            t_y = max(0.0, min(1.0, (yy - 1.32) / (2.42 - 1.32)))
            hw_y = 0.845 - 0.032 * t_y
            z_hood_edge = hood_top_z(min(yy, 2.42), hw_y)
            x_out_flank = side_x(1.00)
            if yy > 2.18:
                # Subtle front corner rounding while still mating with nose fascia at Y=2.238
                x_out_flank -= 0.010 * ((yy - 2.18) / 0.10)
            x_mid = hw_y + (x_out_flank - hw_y) * 0.48
            pts = [
                (sx * x_out_flank, yy, 0.955),
                (sx * (x_out_flank - 0.006), yy, 1.025),
                (sx * (x_out_flank - 0.018), yy, 1.085 - 0.095 * t_y),
                (sx * x_mid, yy, z_hood_edge - 0.012),
                (sx * (hw_y + 0.018), yy, z_hood_edge - 0.003),
                (sx * hw_y, yy, z_hood_edge),                 # EXACT match with Hood_Outer_Skin edge!
                (sx * hw_y, yy, z_hood_edge - 0.032),
                (sx * (x_out_flank - 0.045), yy, 0.955),
            ]
            rings.append([bm.verts.new(p) for p in pts])
        nr = len(rings[0])
        for i in range(len(rings) - 1):
            for j in range(nr):
                j2 = (j + 1) % nr
                bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j2], rings[i][j2]))
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
        ctr = sum((v.co for v in bm.verts), Vector((0, 0, 0))) / len(bm.verts)
        for v in bm.verts:
            v.co -= ctr
        finish_mesh_obj(f"Body_FrontFenderCrown_{st}", bm, ctr, mats["paint"], smooth=True, edge_split_deg=52.0, uv_scale=0.75)

        # Wheelhouse arch tunnels & flares (preserved from R2 — verified clean)
        add_wheel_well_arch_shell(f"WheelWell_F{st}", sx, Y_FA, inner_x=0.65, outer_x=0.985, radius=R_ARCH, mat=mats["dark_trim"])
        add_wheel_well_arch_shell(f"WheelWell_R{st}", sx, Y_RA, inner_x=0.66, outer_x=0.985, radius=R_ARCH, mat=mats["dark_trim"])
        add_curved_arch_flare(
            f"WheelArch_Flare_F{st}", sx * (side_x(0.72) - 0.012), Y_FA, WR,
            0.392, 0.448, 0.028, sx, mats["bumper_anthracite"], segs=28, start_deg=4.0, end_deg=176.0,
        )
        add_curved_arch_flare(
            f"WheelArch_Flare_R{st}", sx * (side_x(0.72) - 0.012), Y_RA, WR,
            0.392, 0.448, 0.028, sx, mats["bumper_anthracite"], segs=28, start_deg=4.0, end_deg=176.0,
        )
        add_box(f"Mudflap_F{st}", (sx * HX_WHEEL, Y_FA - R_ARCH - 0.025, 0.265), (0.225, 0.016, 0.24), mats["bumper_anthracite"], bevel=0.005)
        add_box(f"Mudflap_R{st}", (sx * HX_WHEEL, Y_RA - R_ARCH - 0.025, 0.265), (0.235, 0.016, 0.24), mats["bumper_anthracite"], bevel=0.005)
        # Rear-quarter inner wheelhouse wall (symmetric copy safely inside inner wall)
        # Front fender black rub strip segment (ends before rounded nose corner)
        add_curved_rub_strip(f"RubStrip_FrontFender_{st}", sx, 2.235, Y_FA + R_ARCH + 0.055, mat=mats["dark_trim"])
        add_box(f"SideRepeater_{st}", (sx * (side_x(1.06) + 0.008), 1.225, 1.045), (0.016, 0.056, 0.026), mats["side_repeater_amber"], bevel=0.005)

    # Unified rounded Sprinter front nose fascia wrapping seamlessly from fender flanks (Y=2.238) to nose
    # Each horizontal row scales u across the exact outer body width side_x(z) so the rounded corner meets
    # Body_FrontFender and Body_FrontFenderCrown with ZERO gaps or protruding white flaps.
    bm_n = bmesh.new()
    n_u = 22
    n_v = 8
    grid_f = []
    grid_uv = []
    z_cap_edge = hood_top_z(2.238, 0.818)   # 1.195 exact hood-edge corner top matching Body_FrontFenderCrown
    for iv in range(n_v + 1):
        fv = iv / n_v
        row = []
        row_uv = []
        for iu in range(n_u + 1):
            u = -1.0 + 2.0 * (iu / n_u)
            # Top edge follows the exact fender-crown quarter-ellipse from hood edge (u_cap, z=1.195) down to flank (u=1, z=0.955)
            u_cap = 0.814
            if abs(u) <= u_cap:
                x_probe = abs(u) * 1.005
                z_top_here = hood_top_z(2.360, min(x_probe, 0.818))
            else:
                q = (abs(u) - u_cap) / (1.0 - u_cap)
                z_top_here = z_cap_edge - (z_cap_edge - 0.955) * (1.0 - math.cos(q * math.pi * 0.5))
            zz = 0.665 + (z_top_here - 0.665) * fv
            sx_here = side_x(zz)
            xx = u * sx_here
            yy = front_fascia_y(xx, zz)
            # Subtle vertical bow: mid-nose bows 1.2 cm forward of lower valance/upper brow
            yy += 0.012 * math.sin(fv * math.pi) * max(0.0, 1.0 - abs(u) ** 2.2)
            row.append(bm_n.verts.new((xx, yy, zz)))
            row_uv.append((u, fv))
        grid_f.append(row)
        grid_uv.append(row_uv)
    # Inner backing skin 2.5 cm behind for solid watertight shell
    grid_fb = [[bm_n.verts.new((v.co.x, v.co.y - 0.025, v.co.z)) for v in row] for row in grid_f]
    for iu in range(n_u):
        for iv in range(n_v):
            bm_n.faces.new((grid_f[iv][iu], grid_f[iv][iu + 1], grid_f[iv + 1][iu + 1], grid_f[iv + 1][iu]))
            bm_n.faces.new((grid_fb[iv][iu], grid_fb[iv + 1][iu], grid_fb[iv + 1][iu + 1], grid_fb[iv][iu + 1]))
        for iv_edge in (0, n_v):
            bm_n.faces.new((grid_f[iv_edge][iu], grid_f[iv_edge][iu + 1], grid_fb[iv_edge][iu + 1], grid_fb[iv_edge][iu]))
    for iu_edge in (0, n_u):
        for iv in range(n_v):
            bm_n.faces.new((grid_f[iv][iu_edge], grid_fb[iv][iu_edge], grid_fb[iv + 1][iu_edge], grid_f[iv + 1][iu_edge]))
    ctr_n = sum((v.co for v in bm_n.verts), Vector((0, 0, 0))) / len(bm_n.verts)
    for v in bm_n.verts:
        v.co -= ctr_n
    finish_mesh_obj("Body_FrontNose", bm_n, ctr_n, mats["paint"], smooth=True, edge_split_deg=48.0, uv_scale=0.8)

    # Under-hood cowl panel tucked flush below wind shield base
    add_box("Cowl_Panel", (0.0, 1.330, 1.250), (1.74, 0.120, 0.082), mats["dark_trim"], bevel=0.010)
    for ci in range(9):
        cx_c = -0.56 + ci * 0.14
        add_box(f"Cowl_VentSlot_{ci}", (cx_c, 1.382, 1.318), (0.095, 0.026, 0.006), mats["radiator"], rot=(0.22, 0, 0))

    # Compound-curved windshield + frit + rubber gasket + wipers
    add_curved_windscreen(mats)

    # Flush sculpted A-pillars: span from curved windshield seal edge (<= 2mm gap) out to body tumblehome
    # and back to the front door window frame so the entire slanted cab corner is watertight and sleek.
    z_bot_w, z_top_w = 1.295, 1.990
    y_bot_w, y_top_w = 1.325, 0.955
    hw_bot_w, hw_top_w = 0.855, 0.815
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        bm_ap = bmesh.new()
        n_ap = 8
        ap_rings = []
        for ia in range(n_ap + 1):
            v = ia / n_ap
            zz = z_bot_w + (z_top_w - z_bot_w) * v
            hw = hw_bot_w + (hw_top_w - hw_bot_w) * v
            u_seal = 1.015
            x_s = hw * u_seal * (1.0 - 0.02 * (u_seal * u_seal))
            y_s = (y_bot_w + (y_top_w - y_bot_w) * v + 0.055 * (1.0 - u_seal * u_seal) * 0.65
                   + 0.035 * math.sin(v * math.pi) + 0.006)
            # Outer body flank & rear door window frame edge at this height
            x_d = side_x(zz) - 0.006
            y_d = 1.162 + (0.915 - 1.162) * v
            x_in = x_s - 0.003        # 3mm overlap with rubber windshield seal -> gap 0mm!
            y_f = y_s + 0.014         # outer front lip of seal
            y_bf = y_s - 0.032        # curved bevel behind seal
            y_r_out = y_d - 0.006
            x_r_in = max(x_in + 0.045, x_d - 0.054)
            # 6-point cross-section wrapping smoothly from seal edge to body flank & door frame
            ap_rings.append([
                bm_ap.verts.new((sx * x_in, y_f, zz)),
                bm_ap.verts.new((sx * (x_in + 0.042), y_bf + 0.006, zz)),
                bm_ap.verts.new((sx * (x_d - 0.022), y_d + 0.048, zz)),
                bm_ap.verts.new((sx * x_d, y_r_out, zz)),
                bm_ap.verts.new((sx * x_r_in, y_r_out, zz)),
                bm_ap.verts.new((sx * (x_in + 0.018), y_s - 0.068, zz)),
            ])
        nr_ap = len(ap_rings[0])
        for ia in range(n_ap):
            for j in range(nr_ap):
                j2 = (j + 1) % nr_ap
                if sx > 0:
                    bm_ap.faces.new((ap_rings[ia][j], ap_rings[ia + 1][j], ap_rings[ia + 1][j2], ap_rings[ia][j2]))
                else:
                    bm_ap.faces.new((ap_rings[ia][j], ap_rings[ia][j2], ap_rings[ia + 1][j2], ap_rings[ia + 1][j]))
        bm_ap.faces.new(list(reversed(ap_rings[0])))
        bm_ap.faces.new(ap_rings[-1])
        ctr_ap = sum((v.co for v in bm_ap.verts), Vector((0, 0, 0))) / len(bm_ap.verts)
        for v in bm_ap.verts:
            v.co -= ctr_ap
        finish_mesh_obj(f"Body_APillar_{st}", bm_ap, ctr_ap, mats["paint"], smooth=True, edge_split_deg=46.0, uv_scale=0.8)

    # =========================================================================
    # SCULPTED W903 SPRINTER FRONT GRILLE & CHROME 3-POINTED STAR (flush on nose bow)
    # =========================================================================
    y_grille_c = 2.458
    add_box("Grille_Surround", (0.0, y_grille_c, 0.938), (0.88, 0.045, 0.270), mats["dark_trim"], bevel=0.016, segs=3)
    add_box("Grille_BackMesh", (0.0, y_grille_c - 0.016, 0.938), (0.82, 0.022, 0.232), mats["radiator"])
    for gs in range(3):
        gz = 0.842 + gs * 0.088
        add_box(f"Grille_Slat_{gs}", (0.0, y_grille_c + 0.020, gz), (0.84, 0.022, 0.026), mats["dark_trim"], bevel=0.006)
        add_box(f"Grille_ChromeTrim_{gs}", (0.0, y_grille_c + 0.030, gz), (0.82, 0.007, 0.011), mats["chrome"], bevel=0.003)
    add_box("Grille_CenterSpine", (0.0, y_grille_c + 0.016, 0.938), (0.034, 0.028, 0.235), mats["dark_trim"], bevel=0.005)
    add_cyl("Grille_EmblemBack", (0.0, y_grille_c + 0.038, 0.938), 0.064, 0.012, mats["dark_trim"], segs=28, axis="Y")
    ring_pts = [
        (0.068 * math.cos(2.0 * math.pi * k / 28.0), y_grille_c + 0.045, 0.938 + 0.068 * math.sin(2.0 * math.pi * k / 28.0))
        for k in range(28)
    ]
    add_tube_path("Grille_EmblemRing", ring_pts, 0.007, mats["chrome"], segs=10, closed=True)
    add_cyl("Grille_StarHub", (0.0, y_grille_c + 0.047, 0.938), 0.012, 0.012, mats["chrome"], segs=16, axis="Y")
    for k in range(3):
        a = math.radians(90.0 + k * 120.0)
        ex = math.cos(a) * 0.033
        ez = math.sin(a) * 0.033
        add_box(f"Grille_StarArm_{k}", (ex, y_grille_c + 0.047, 0.938 + ez), (0.009, 0.010, 0.064), mats["chrome"], rot=(0.0, math.pi * 0.5 - a, 0.0))

    # =========================================================================
    # FLUSH WRAP-AROUND W903 CRYSTAL HEADLAMPS + AMBER CORNER SIGNALS
    # =========================================================================
    mat_hl_glass = make_pbr_mat(
        "Glass_Headlight", (0.78, 0.86, 0.94), metallic=0.02, roughness=0.03, coat=0.98, alpha=0.16,
        bump_tex="headlight_flute_bump.png", bump_strength=0.05, bump_distance=0.001,
    )
    mat_bulb = make_pbr_mat(
        "Headlight_Bulb_H4", (0.98, 0.96, 0.88), metallic=0.05, roughness=0.08,
        emission=(1.0, 0.95, 0.80), emission_strength=0.85,
    )
    mat_amber_glass = make_pbr_mat(
        "Glass_Turn_Amber_Sprinter", (0.96, 0.40, 0.02), metallic=0.02, roughness=0.08, coat=0.92, alpha=0.72,
        emission=(1.0, 0.44, 0.02), emission_strength=0.25,
        bump_tex="headlight_flute_bump.png", bump_strength=0.10, bump_distance=0.002,
    )
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        # Headlamp center x=0.675 (spans x 0.515..0.835), flush on the rounded front fascia slope
        hx = sx * 0.675
        hz = 0.995
        hy = front_fascia_y(abs(hx), hz) + 0.008
        # Local tangent slope rotation so lamp face sits completely flush on curved corner
        dy_dx = (front_fascia_y(abs(hx) + 0.015, hz) - front_fascia_y(abs(hx) - 0.015, hz)) / 0.030
        rot_yaw = math.atan2(sx * dy_dx, 1.0)
        # Fluted outer crystal lens (exact Headlight_L / Headlight_R names!)
        add_box(f"Headlight_{st}", (hx, hy, hz), (0.310, 0.014, 0.228), mat_hl_glass, rot=(0, 0, rot_yaw), bevel=0.008, segs=2)
        # Dark bezel frame flush behind lens
        add_box(f"Headlight_TopBezel_{st}", (hx, hy - 0.012, hz + 0.118), (0.322, 0.045, 0.016), mats["dark_trim"], rot=(0, 0, rot_yaw), bevel=0.004)
        add_box(f"Headlight_BotBezel_{st}", (hx, hy - 0.012, hz - 0.118), (0.322, 0.045, 0.016), mats["dark_trim"], rot=(0, 0, rot_yaw), bevel=0.004)
        add_box(f"Headlight_InBezel_{st}",  (hx - sx * 0.152, hy - 0.012, hz), (0.018, 0.045, 0.252), mats["dark_trim"], rot=(0, 0, rot_yaw), bevel=0.004)
        add_box(f"Headlight_OutBezel_{st}", (hx + sx * 0.152, hy - 0.012, hz), (0.018, 0.045, 0.252), mats["dark_trim"], rot=(0, 0, rot_yaw), bevel=0.004)
        add_box(f"Headlight_BackWall_{st}", (hx, hy - 0.024, hz), (0.310, 0.014, 0.232), mats["dark_trim"], rot=(0, 0, rot_yaw))
        # Twin concave chrome parabolic reflectors + halogen bulbs
        add_parabolic_reflector(f"Headlight_BowlMain_{st}", (hx - sx * 0.068, hy - 0.010, hz), 0.078, 0.070, mats["chrome"], rot=(0, 0, rot_yaw), segs=22)
        add_cyl(f"Headlight_BulbMain_{st}", (hx - sx * 0.068, hy - 0.022, hz), 0.020, 0.046, mat_bulb, rot=(0, 0, rot_yaw), segs=14, axis="Y", bevel=0.006)
        add_parabolic_reflector(f"Headlight_BowlHigh_{st}", (hx + sx * 0.074, hy - 0.010, hz), 0.060, 0.060, mats["chrome"], rot=(0, 0, rot_yaw), segs=18)
        add_cyl(f"Headlight_BulbHigh_{st}", (hx + sx * 0.074, hy - 0.020, hz), 0.016, 0.040, mat_bulb, rot=(0, 0, rot_yaw), segs=14, axis="Y", bevel=0.005)
        add_box(f"Headlight_Divider_{st}", (hx + sx * 0.006, hy - 0.012, hz), (0.010, 0.034, 0.215), mats["dark_trim"], rot=(0, 0, rot_yaw), bevel=0.003)
        # Wrap-around amber corner turn signal hugging the outer rounded corner (flush, zero protruding flap)
        tx_c = sx * 0.900
        ty_c = front_fascia_y(0.900, hz) + 0.004
        dy_t = (front_fascia_y(0.918, hz) - front_fascia_y(0.882, hz)) / 0.036
        rot_yaw_t = math.atan2(sx * dy_t, 1.0)
        add_box(f"TurnLamp_CornerGasket_{st}", (tx_c, ty_c - 0.008, hz), (0.068, 0.042, 0.238), mats["dark_trim"], rot=(0, 0, rot_yaw_t), bevel=0.010)
        add_box(f"TurnLamp_CornerBase_{st}", (tx_c, ty_c, hz), (0.054, 0.032, 0.208), mats["chrome"], rot=(0, 0, rot_yaw_t), bevel=0.007)
        add_cyl(f"TurnLamp_CornerBulb_{st}", (tx_c, ty_c + 0.008, hz), 0.018, 0.026, mats["amber"], rot=(0, 0, rot_yaw_t), segs=12, axis="Y", bevel=0.006)
        add_box(f"TurnLamp_Corner_{st}", (tx_c, ty_c + 0.007, hz), (0.064, 0.032, 0.228), mat_amber_glass, rot=(0, 0, rot_yaw_t), bevel=0.018, segs=3)

    # =========================================================================
    # SCULPTED WRAP-AROUND SPRINTER W903 FRONT BUMPER (smooth dark-anthracite)
    # Follows the exact rounded front corner plan curve & wraps seamlessly into wheel arches!
    # =========================================================================
    def bumper_path(zb, zt, scale_x=1.0, y_shift=0.0):
        pts = []
        # Smooth U-path starting right at the front wheel arch flare edge (Y=2.095) and wrapping around
        # the rounded Sprinter corner into the exact +2.610 front nose.
        ctrl = [
            (-0.978, 2.095),
            (-0.986, 2.155),
            (-0.988, 2.210),
            (-0.978, 2.262),
            (-0.950, 2.315),
            (-0.910, 2.365),
            (-0.845, 2.408),
            (-0.745, 2.440),
            (-0.610, 2.466),
            (-0.430, 2.486),
            (-0.220, 2.497),
            ( 0.000, 2.501),
        ]
        right_half = [(-xx, yy) for (xx, yy) in reversed(ctrl[:-1])]
        ctrl = ctrl + right_half
        # Now ctrl runs left flank (-0.985, 2.140) -> nose (0, 2.50) -> right flank (+0.985, 2.140).
        # Reverse order so sweep goes left -> right? Existing order left -> right is fine; compute outward normals
        # Ensure smooth Catmull-Rom subdivision along ctrl
        dense = []
        for i in range(len(ctrl) - 1):
            p0 = ctrl[max(0, i - 1)]
            p1 = ctrl[i]
            p2 = ctrl[i + 1]
            p3 = ctrl[min(len(ctrl) - 1, i + 2)]
            for k in range(2):
                t = k / 2.0
                t2, t3 = t * t, t * t * t
                def cr(a, b, c, d):
                    return 0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3)
                px = cr(p0[0], p1[0], p2[0], p3[0])
                py = cr(p0[1], p1[1], p2[1], p3[1])
                dense.append((px, py))
        dense.append(ctrl[-1])
        for i, (px, py) in enumerate(dense):
            p_prev = dense[max(0, i - 1)]
            p_next = dense[min(len(dense) - 1, i + 1)]
            tx, ty = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
            tl = max(1e-5, math.hypot(tx, ty))
            # Outward normal for left->right sweep around front is (ty, -tx) rotated appropriately
            nx, ny = -ty / tl, tx / tl
            # Ensure ny points generally forward (+Y) on front face or outward (+X/-X) on flanks
            if ny < -0.1:
                nx, ny = -nx, -ny
            pts.append((px * scale_x, py + y_shift, zb, zt, nx, ny))
        return pts

    bp = bumper_path(0.315, 0.665, scale_x=1.000)
    max_by = max(p[1] + p[5] * 0.016 for p in bp)
    dy_norm = Y_FRONT - max_by
    bp = [(p[0], p[1] + dy_norm, p[2], p[3], p[4], p[5]) for p in bp]
    add_swept_bumper("Bumper_Front_Wrap", bp, 0.315, 0.665, 0.14, mats["bumper_anthracite"], edge_split_deg=46.0)

    front_y = Y_FRONT
    # Lower central bumper cooling intake + horizontal louvers
    add_box("Bumper_LowerIntake", (0.0, front_y - 0.008, 0.405), (0.76, 0.028, 0.095), mats["radiator"], bevel=0.005)
    for k in range(3):
        add_box(f"Bumper_IntakeLouver_{k}", (0.0, front_y + 0.002, 0.375 + k * 0.030), (0.74, 0.014, 0.010), mats["dark_trim"], bevel=0.003)
    add_cyl("Bumper_TowEyeCap", (0.41, front_y - 0.004, 0.525), 0.024, 0.010, mats["dark_trim"], segs=16, axis="Y", bevel=0.003)

    # Sprinter bumper corner footsteps (Trittstufe) + angled clear fog lamps + flank reflectors
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        add_box(f"Bumper_FootStepRecess_{st}", (sx * 0.53, front_y - 0.058, 0.455), (0.20, 0.044, 0.098), mats["dark_trim"], rot=(0, 0, -sx * 0.22), bevel=0.010)
        add_box(f"Bumper_FootStepPad_{st}", (sx * 0.53, front_y - 0.036, 0.412), (0.175, 0.038, 0.014), mats["diamond_plate"], rot=(0, 0, -sx * 0.22), bevel=0.004)
        add_box(f"FogLamp_Bezel_{st}", (sx * 0.770, front_y - 0.128, 0.475), (0.155, 0.052, 0.088), mats["dark_trim"], rot=(0, 0, -sx * 0.62), bevel=0.010)
        add_box(f"FogLamp_{st}", (sx * 0.775, front_y - 0.112, 0.475), (0.128, 0.018, 0.062), mats["headlight_led"], rot=(0, 0, -sx * 0.62), bevel=0.006)
        add_box(f"Bumper_SideReflector_{st}", (sx * 1.012, 2.180, 0.500), (0.012, 0.056, 0.024), mats["amber"], bevel=0.004)

    # Front German Euro license plate KS DS 901 flush on exact +2.610 nose
    add_box("Plate_Holder_Front", (0.0, front_y + 0.002, 0.515), (0.532, 0.018, 0.120), mats["dark_trim"], bevel=0.004)
    add_decal_quad("Plate_Front_KSDS901", (0.0, front_y + 0.013, 0.515), 0.518, 0.108, (0, 1, 0), make_plate_mat("ks_ds_901"))


# =============================================================================
# 5. ARTICULATED HOOD (Hood_Pivot — smooth curved Sprinter bonnet + heater vent)
# =============================================================================
def build_hood(mats):
    hood_p = make_empty("Hood_Pivot", (0.0, 1.340, 1.270))

    def hood_z(y, x):
        return hood_top_z(y, x)

    # Sculpted smooth hood outer + inner skin with front edge wrapping smoothly along rounded Sprinter nose
    bm = bmesh.new()
    y_sts_base = [1.32, 1.42, 1.54, 1.68, 1.82, 1.96, 2.10, 2.22, 2.32]
    x_fracs = [-1.0, -0.82, -0.55, -0.25, 0.0, 0.25, 0.55, 0.82, 1.0]
    g_top, g_bot = [], []
    for iy_s, yy_b in enumerate(y_sts_base):
        t = max(0.0, min(1.0, (yy_b - 1.32) / 1.10))
        hw_y = 0.845 - 0.032 * t
        rt, rb = [], []
        for xf in x_fracs:
            xx = hw_y * xf
            # Blend last station smoothly to the rounded nose fascia curve y=front_fascia_y(x, z_top)
            if iy_s == len(y_sts_base) - 1:
                z_tmp = hood_z(2.40, xx)
                y_front_target = front_fascia_y(xx, z_tmp)
                yy = y_front_target - 0.006
                zt = hood_z(yy, xx)
            elif iy_s == len(y_sts_base) - 2:
                z_tmp = hood_z(2.32, xx)
                y_target = 0.5 * (2.22 + front_fascia_y(xx, z_tmp))
                yy = y_target
                zt = hood_z(yy, xx)
            else:
                yy = yy_b
                zt = hood_z(yy, xx)
            rt.append(bm.verts.new((xx, yy, zt)))
            rb.append(bm.verts.new((xx, yy, zt - 0.030)))
        g_top.append(rt)
        g_bot.append(rb)

    ny, nx = len(y_sts_base), len(x_fracs)
    for i in range(ny - 1):
        for j in range(nx - 1):
            bm.faces.new((g_top[i][j], g_top[i + 1][j], g_top[i + 1][j + 1], g_top[i][j + 1]))
            bm.faces.new((g_bot[i][j], g_bot[i][j + 1], g_bot[i + 1][j + 1], g_bot[i + 1][j]))
        bm.faces.new((g_top[i][0], g_bot[i][0], g_bot[i + 1][0], g_top[i + 1][0]))
        bm.faces.new((g_top[i][-1], g_top[i + 1][-1], g_bot[i + 1][-1], g_bot[i][-1]))
    for j in range(nx - 1):
        bm.faces.new((g_top[0][j], g_bot[0][j], g_bot[0][j + 1], g_top[0][j + 1]))
        bm.faces.new((g_top[-1][j], g_top[-1][j + 1], g_bot[-1][j + 1], g_bot[-1][j]))

    ctr = sum((v.co for v in bm.verts), Vector((0, 0, 0))) / len(bm.verts)
    for v in bm.verts:
        v.co -= ctr
    finish_mesh_obj("Hood_Outer_Skin", bm, ctr, mats["paint"], hood_p, smooth=True, edge_split_deg=54.0, uv_scale=0.75)

    # Subtle stamped hood center crease lines (two gentle longitudinal ridges)
    for sx in (-0.40, 0.40):
        pts = [(sx, yy, hood_z(yy, sx) + 0.004) for yy in (1.42, 1.68, 1.96, 2.24, 2.38)]
        add_tube_path(f"Hood_Crease_{'R' if sx > 0 else 'L'}", pts, 0.010, mats["paint"], hood_p, segs=8)

    # Signature W903 Sprinter right-side recessed hood heater air-intake grille!
    # Positive X rotation tilts +Y side down to match hood descent (lies flat & flush on hood)
    slope_ang = math.atan2(hood_z(1.70, 0.46) - hood_z(2.00, 0.46), 0.30)  # ~ +0.11 rad
    y_vent = 1.85
    z_vent = hood_z(y_vent, 0.46)
    add_box("Hood_IntakeRecess", (0.46, y_vent, z_vent - 0.002), (0.33, 0.25, 0.010), mats["dark_trim"], hood_p, rot=(slope_ang, 0, 0), bevel=0.003)
    for k in range(6):
        yk = y_vent - 0.095 + k * 0.038
        zk = hood_z(yk, 0.46) + 0.005
        add_box(f"Hood_IntakeSlat_{k}", (0.46, yk, zk), (0.295, 0.014, 0.007), mats["interior_slate"], hood_p, rot=(slope_ang, 0, 0))

    # DriveSim.org hood decal aligned to hood slope at center
    yd = 1.94
    zd = hood_z(yd, 0.0) + 0.008
    add_decal_quad("Hood_Decal_DriveSim", (0.0, yd, zd), 0.68, 0.212, (0.0, 0.13, 0.991), mats["decal_drivesim"], hood_p, up_hint=(0, -1, 0))


# =============================================================================
# 6. ARTICULATED FRONT CAB DOORS + DUAL-ARM SPRINTER WING MIRRORS
# =============================================================================
def build_front_doors(mats):
    # Front door geometry:
    #   Lower panel: Y from 1.175 to Y_B_PILLAR (0.06), Z from 0.435 to 1.285
    #   Upper window frame: Z from 1.285 to 1.985; front edge raked back along A-pillar
    #   from (Y=1.155, Z=1.285) to (Y=0.900, Z=1.985); rear edge at Y_B_PILLAR (0.06)
    for tag, sx in (("FL", -1.0), ("FR", 1.0)):
        dp = make_empty(f"Door_{tag}_Pivot", (sx * 0.985, Y_DOOR_FRONT, 1.020))

        # Outer lower curved door skin
        add_curved_door_skin(f"Door_{tag}_Outer_Skin", sx, Y_DOOR_FRONT - 0.006, Y_B_PILLAR + 0.006, 0.435, 1.290, 0.062, mats["paint"], dp)

        # Inner sculpted door trim card + armrest + map pocket + speaker grille
        add_box(f"Door_{tag}_InnerCard", (sx * 0.918, 0.615, 0.960), (0.038, 0.96, 0.62), mats["interior_slate"], dp, bevel=0.014)
        add_box(f"Door_{tag}_Armrest", (sx * 0.885, 0.560, 0.995), (0.062, 0.42, 0.055), mats["interior"], dp, bevel=0.015)
        add_box(f"Door_{tag}_Pocket", (sx * 0.895, 0.640, 0.720), (0.040, 0.56, 0.14), mats["dark_trim"], dp, bevel=0.010)
        add_cyl(f"Door_{tag}_Speaker", (sx * 0.942, 0.850, 0.760), 0.072, 0.015, mats["dark_trim"], dp, segs=18, axis="X", bevel=0.004)

        # External hinges, key cylinder & rubber wiring boot
        for hz in (0.74, 1.14):
            add_box(f"Door_{tag}_Hinge_{int(hz*100)}", (sx * 0.972, Y_DOOR_FRONT+0.004, hz), (0.038, 0.050, 0.040), mats["steel"], dp, bevel=0.006)
            add_cyl(f"Door_{tag}_HingePin_{int(hz*100)}", (sx * 0.982, Y_DOOR_FRONT+0.012, hz), 0.008, 0.064, mats["steel_bright"], dp, segs=10, axis="Z")
        add_cyl(f"Door_{tag}_KeyCyl", (sx * 1.010, 0.205, 0.965), 0.011, 0.014, mats["chrome"], dp, segs=12, axis="X", bevel=0.002)
        add_cyl(f"Door_{tag}_WiringBoot", (sx * 0.935, Y_DOOR_FRONT-0.026, 0.920), 0.017, 0.070, mats["rubber_seal"], dp, segs=10, axis="Y")

        # Lower black rub strip + vertical recessed Sprinter handle + crisp DriveSim decal
        add_curved_rub_strip(f"Door_{tag}_RubStrip", sx, Y_DOOR_FRONT - 0.012, Y_B_PILLAR + 0.012, mat=mats["dark_trim"], parent=dp)
        add_box(f"Door_{tag}_HandlePocket", (sx * 1.004, 0.205, 1.085), (0.022, 0.075, 0.190), mats["dark_trim"], dp, bevel=0.006)
        add_box(f"Door_{tag}_HandleGrip", (sx * 1.024, 0.205, 1.085), (0.026, 0.030, 0.145), mats["dark_trim"], dp, bevel=0.006)
        add_decal_quad(f"Door_{tag}_Decal_DriveSim", (sx * 1.016, 0.665, 1.025), 0.72, 0.225, (sx, 0, 0), mats["decal_drivesim"], dp)

        # Beltline window seal
        add_box(f"Door_{tag}_BeltSeal", (sx * 0.995, 0.610, 1.292), (0.032, 1.095, 0.028), mats["rubber_seal"], dp)

        # Painted upper door window frame (rear pillar, top rail, raked front A-frame) matching body curve!
        # Rear window frame (B-pillar edge) from Z=1.29 to 1.99 at Y~0.085
        for z_lo, z_hi, mat_frame in [(1.29, 1.99, mats["paint"])]:
            add_box(f"Door_{tag}_WindowFrame_Rear", (sx * (side_x(1.640) - 0.022), 0.088, 1.640), (0.046, 0.054, 0.700), mat_frame, dp, rot=(0, -sx * 0.13, 0), bevel=0.010)
        # Top horizontal window frame rail at Z~1.985 flush with body cantrail
        add_box(f"Door_{tag}_WindowFrame_Top", (sx * (side_x(1.988) - 0.024), 0.430, 1.988), (0.048, 0.660, 0.052), mats["paint"], dp, rot=(0, -sx * 0.13, 0), bevel=0.010)
        # Raked front window frame pillar (following A-pillar slope flush with side tumblehome!)
        add_tube_path(
            f"Door_{tag}_WindowFrame_Front",
            [(sx * (side_x(1.290) - 0.026), 1.155, 1.290), (sx * (side_x(1.640) - 0.024), 1.035, 1.640), (sx * (side_x(1.988) - 0.024), 0.905, 1.988)],
            0.025, mats["paint"], dp, segs=12,
        )
        # Smooth slightly curved door window glass (4-corner quad matching raked front edge!)
        bm_gl = bmesh.new()
        # Corners: (rear-bot, front-bot, front-top, rear-top)
        p_rb = Vector((sx * 0.962, 0.115, 1.310))
        p_fb = Vector((sx * 0.962, 1.130, 1.310))
        p_ft = Vector((sx * 0.916, 0.915, 1.960))
        p_rt = Vector((sx * 0.916, 0.115, 1.960))
        # Subdivide horizontally for tumblehome curve
        nu_g, nv_g = 6, 4
        grid_g = []
        for iv in range(nv_g + 1):
            v = iv / nv_g
            row = []
            for iu in range(nu_g + 1):
                u = iu / nu_g
                pb = p_rb.lerp(p_fb, u)
                pt = p_rt.lerp(p_ft, u)
                p = pb.lerp(pt, v)
                zz = p.z
                p.x = sx * (side_x(zz) - 0.026)
                row.append(bm_gl.verts.new(p))
            grid_g.append(row)
        for iv in range(nv_g):
            for iu in range(nu_g):
                bm_gl.faces.new((grid_g[iv][iu], grid_g[iv][iu + 1], grid_g[iv + 1][iu + 1], grid_g[iv + 1][iu]))
        ctr_g = sum((v.co for v in bm_gl.verts), Vector((0, 0, 0))) / len(bm_gl.verts)
        for v in bm_gl.verts:
            v.co -= ctr_g
        finish_mesh_obj(f"Door_{tag}_WindowGlass", bm_gl, ctr_g, mats["glass"], dp, smooth=True, edge_split_deg=55.0)

        # Iconic Sprinter commercial twin-arm wing mirror + tall main mirror + lower convex spotter mirror!
        # Base triangular sail mount at A-pillar corner
        add_box(f"Door_{tag}_MirrorBase", (sx * 0.985, 1.135, 1.390), (0.058, 0.075, 0.145), mats["dark_trim"], dp, rot=(0.35, 0, 0), bevel=0.012)
        add_tube_path(
            f"Door_{tag}_MirrorArm_Top",
            [(sx * 0.990, 1.140, 1.560), (sx * 1.100, 1.140, 1.610), (sx * 1.155, 1.125, 1.585)],
            0.014, mats["dark_trim"], dp, segs=10,
        )
        add_tube_path(
            f"Door_{tag}_MirrorArm_Bot",
            [(sx * 0.990, 1.140, 1.275), (sx * 1.100, 1.140, 1.255), (sx * 1.155, 1.125, 1.285)],
            0.014, mats["dark_trim"], dp, segs=10,
        )
        # Tall vertical main mirror housing + glass + lower wide-angle spotter mirror glass!
        add_box(f"Door_{tag}_MirrorHousing", (sx * 1.168, 1.120, 1.475), (0.076, 0.085, 0.395), mats["dark_trim"], dp, bevel=0.018, segs=3)
        add_box(f"Door_{tag}_MirrorGlass_Main", (sx * 1.168, 1.076, 1.525), (0.064, 0.010, 0.265), mats["mirror"], dp)
        add_box(f"Door_{tag}_MirrorGlass_Spotter", (sx * 1.168, 1.076, 1.320), (0.064, 0.010, 0.082), mats["mirror"], dp)
        # Subtle divider bezel between main & spotter mirror
        add_box(f"Door_{tag}_MirrorDivider", (sx * 1.168, 1.075, 1.405), (0.068, 0.012, 0.012), mats["dark_trim"], dp)


# =============================================================================
# 7. ARTICULATED SLIDING RIGHT CARGO DOOR (Door_RR_Pivot)
# =============================================================================
def build_sliding_door(mats):
    slide_y = (Y_B_PILLAR + Y_SLIDE_REAR) * 0.5   # -0.56
    slide_len = Y_B_PILLAR - Y_SLIDE_REAR - 0.02  # 1.22
    dp_rr = make_empty("Door_RR_Pivot", (0.985, slide_y, 1.420))

    # Curved outer skin matching cargo body side_x(z), spanning Y +0.045 .. -1.165, Z 0.58 .. 2.05
    add_curved_door_skin("Door_RR_Outer_Skin", +1.0, Y_B_PILLAR - 0.012, Y_SLIDE_REAR + 0.012, 0.580, 2.052, 0.060, mats["paint"], dp_rr)

    # Inner galvanized frame & birch plywood lining
    add_box("Door_RR_InnerFrame", (side_x(1.38) - 0.088, slide_y, 1.315), (0.022, slide_len - 0.06, 1.430), mats["cargo_wall"], dp_rr)
    add_box("Door_RR_InnerBirch", (side_x(1.10) - 0.102, slide_y, 0.960), (0.015, slide_len - 0.16, 0.720), mats["cargo_birch"], dp_rr)

    # Smooth curved black lower rub strip + vertical recessed sliding door handle + DriveSim decal
    add_curved_rub_strip("Door_RR_RubStrip", +1.0, Y_B_PILLAR - 0.010, Y_SLIDE_REAR + 0.010, mat=mats["dark_trim"], parent=dp_rr)
    add_box("Door_RR_HandlePocket", (side_x(1.085) + 0.003, Y_B_PILLAR - 0.135, 1.085), (0.022, 0.075, 0.200), mats["dark_trim"], dp_rr, bevel=0.006)
    add_box("Door_RR_Handle", (side_x(1.085) + 0.024, Y_B_PILLAR - 0.135, 1.085), (0.026, 0.030, 0.150), mats["dark_trim"], dp_rr, bevel=0.006)
    add_decal_quad("Door_RR_Decal_DriveSim", (side_x(1.025) + 0.010, -0.56, 1.025), 0.78, 0.24, (1, 0, 0), mats["decal_drivesim"], dp_rr)

    # Heavy rear roller bracket arm engaging the external chrome guide rail!
    x_rail = side_x(1.315)
    add_box("Door_RR_RollerBracket", (x_rail + 0.005, Y_SLIDE_REAR + 0.055, 1.315), (0.044, 0.105, 0.058), mats["steel"], dp_rr, bevel=0.008)
    add_cyl("Door_RR_RollerWheel", (x_rail + 0.022, Y_SLIDE_REAR + 0.025, 1.315), 0.020, 0.020, mats["chrome"], dp_rr, segs=12, axis="Z")

    # Rubber perimeter door seal around sliding door portal
    sx_seal = side_x(1.32) - 0.045
    add_tube_path(
        "SlideDoor_PortalSeal_R",
        [(sx_seal, Y_B_PILLAR - 0.004, 0.595), (sx_seal, Y_B_PILLAR - 0.004, 2.040),
         (sx_seal, Y_SLIDE_REAR + 0.004, 2.040), (sx_seal, Y_SLIDE_REAR + 0.004, 0.595)],
        0.014, mats["rubber_seal"], segs=8, closed=True,
    )
    # Diamond-plate entry step under sliding door sill
    add_box("SlideDoor_EntryStep_R", (0.905, slide_y, 0.485), (0.17, slide_len - 0.08, 0.030), mats["diamond_plate"], bevel=0.006)


# =============================================================================
# 8. REAR END: VERTICAL 4-CHAMBER TAILLIGHTS, BUMPER & TWIN BARN DOORS
# =============================================================================
def build_rear_end(mats):
    y_rear_door = Y_REAR + 0.045  # outer rear door surface plane (-2.695)

    # Sculpted curved commercial wrap-around rear bumper contoured smoothly to rear corner curvature (compact, flush)
    def build_rear_bumper():
        bm = bmesh.new()
        xs_ctrl = [
            (-0.960, -2.520, -0.93, -0.37),
            (-0.938, -2.580, -0.96, -0.28),
            (-0.865, -2.662, -0.94, -0.34),
            (-0.720, -2.706, -0.82, -0.57),
            (-0.450, -2.727, -0.26, -0.96),
            ( 0.000, -2.733,  0.00, -1.00),
            ( 0.450, -2.727,  0.26, -0.96),
            ( 0.720, -2.706,  0.82, -0.57),
            ( 0.865, -2.662,  0.94, -0.34),
            ( 0.938, -2.580,  0.96, -0.28),
            ( 0.960, -2.520,  0.93, -0.37),
        ]
        rings = []
        n_c = len(xs_ctrl)
        for idx, (x, y, nx, ny) in enumerate(xs_ctrl):
            end_d = min(idx, n_c - 1 - idx)
            taper = 1.0 if end_d >= 2 else 0.64
            zb = 0.335 + (1.0 - taper) * 0.018
            zt = 0.548 - (1.0 - taper) * 0.018
            zm = 0.5 * (zb + zt)
            depth = 0.078
            xin, yin = x - nx * depth, y - ny * depth
            ring = [
                bm.verts.new((xin, yin, zb)),
                bm.verts.new((x - nx * 0.005, y - ny * 0.005, zb)),
                bm.verts.new((x + nx * 0.010, y + ny * 0.010, zb + 0.022)),
                bm.verts.new((x + nx * 0.016, y + ny * 0.016, zm)),
                bm.verts.new((x + nx * 0.008, y + ny * 0.008, zt - 0.020)),
                bm.verts.new((x - nx * 0.012, y - ny * 0.012, zt)),
                bm.verts.new((xin, yin, zt)),
                bm.verts.new((xin - nx * 0.006, yin - ny * 0.006, zm)),
            ]
            rings.append(ring)
        nr = len(rings[0])
        for i in range(len(rings) - 1):
            for j in range(nr):
                j2 = (j + 1) % nr
                bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j2], rings[i][j2]))
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
        ctr = sum((v.co for v in bm.verts), Vector((0, 0, 0))) / len(bm.verts)
        for v in bm.verts:
            v.co -= ctr
        finish_mesh_obj("Bumper_Rear_Center", bm, ctr, mats["bumper_anthracite"], smooth=True, edge_split_deg=46.0, uv_scale=0.85)

    build_rear_bumper()
    add_box("Bumper_Rear_Step", (0.0, Y_REAR + 0.048, 0.540), (1.24, 0.062, 0.024), mats["diamond_plate"], bevel=0.006)
    # Rear under-run tow hitch eye & exhaust stub
    add_cyl("Rear_ExhaustTip", (-0.60, Y_REAR + 0.12, 0.285), 0.026, 0.18, mats["chrome"], segs=14, axis="Y", bevel=0.004)

    # Twin vertical 4-chamber Sprinter W903 taillights flanking barn doors
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        tx = sx * 0.875
        ty = Y_REAR + 0.080
        add_box(f"Taillight_Housing_{st}", (tx, ty, 0.985), (0.130, 0.085, 0.555), mats["dark_trim"], bevel=0.016, segs=3)
        add_box(f"Taillight_BackRefl_{st}", (tx, ty - 0.024, 0.985), (0.104, 0.020, 0.510), mats["chrome"])
        # 4 stacked chambers: brake (upper red), amber turn, white reverse, tail (lower red)
        add_box(f"Taillight_Brake_{st}", (tx, ty - 0.044, 1.180), (0.104, 0.024, 0.130), mats["taillight"], bevel=0.008)
        add_box(f"Taillight_Amber_{st}", (tx, ty - 0.044, 1.030), (0.104, 0.024, 0.112), mats["amber"], bevel=0.008)
        add_box(f"Taillight_Rev_{st}",   (tx, ty - 0.050, 0.905), (0.104, 0.024, 0.092), mats["reverse"], bevel=0.008)
        add_box(f"Taillight_Tail_{st}",  (tx, ty - 0.050, 0.780), (0.104, 0.024, 0.112), mats["taillight"], bevel=0.008)
        # Rear corner white/red reflector small marker
        add_box(f"Rear_SideMarker_{st}", (sx * (side_x(0.75) + 0.004), Y_REAR + 0.24, 0.725), (0.016, 0.075, 0.032), mats["amber"], bevel=0.005)

    # Articulated Twin Rear Barn Doors (Trunk_Pivot -> RearDoor_L_Pivot & RearDoor_R_Pivot)
    tp = make_empty("Trunk_Pivot", (0.0, Y_REAR + 0.12, 2.320))
    for st, sx in (("L", -1.0), ("R", 1.0)):
        rd_p = make_empty(f"RearDoor_{st}_Pivot", (sx * 0.810, y_rear_door, 1.425), parent=tp)
        cx_d = sx * 0.400  # door spans from x=0.005 to x=0.805
        # Clean outer door skin with subtle horizontal curvature (top flush under rear roof header)
        add_box(f"RearDoor_{st}_Outer", (cx_d, y_rear_door, 1.402), (0.795, 0.058, 1.610), mats["paint"], rd_p, bevel=0.016, segs=2)
        # Subtle pressed horizontal panel emboss
        add_box(f"RearDoor_{st}_PanelEmboss", (cx_d, y_rear_door - 0.030, 1.402), (0.66, 0.012, 1.320), mats["paint"], rd_p, bevel=0.008)
        # Interior birch plywood lining + galvanized ribs
        add_box(f"RearDoor_{st}_InnerBirch", (cx_d, y_rear_door + 0.042, 0.985), (0.72, 0.015, 0.72), mats["cargo_birch"], rd_p)
        # Lower black rub strip
        add_box(f"RearDoor_{st}_RubStrip", (cx_d, y_rear_door - 0.036, 0.725), (0.785, 0.022, 0.105), mats["dark_trim"], rd_p, bevel=0.005)
        # Heavy 270-deg barrel hinges on outer edge
        for hz in (0.84, 1.98):
            add_box(f"RearDoor_{st}_HingeStrap_{int(hz*10)}", (sx * 0.785, y_rear_door - 0.036, hz), (0.095, 0.024, 0.044), mats["paint"], rd_p, bevel=0.005)
            add_cyl(f"RearDoor_{st}_HingePin_{int(hz*10)}", (sx * 0.822, y_rear_door - 0.044, hz), 0.015, 0.090, mats["steel"], rd_p, segs=10, axis="Z")

        if st == "L":
            # Rear Euro license plate KS DS 901 recessed on left barn door + plate lamp hood
            add_box("RearDoor_L_PlateHolder", (-0.41, y_rear_door - 0.036, 0.955), (0.535, 0.018, 0.122), mats["dark_trim"], rd_p, bevel=0.004)
            add_decal_quad("RearDoor_L_Plate", (-0.41, y_rear_door - 0.048, 0.955), 0.520, 0.110, (0, -1, 0), make_plate_mat("ks_ds_901"), rd_p)
            add_box("RearDoor_L_PlateLight", (-0.41, y_rear_door - 0.040, 1.038), (0.40, 0.028, 0.026), mats["dark_trim"], rd_p, bevel=0.005)
            add_decal_quad("RearDoor_L_Decal_DriveSim", (-0.405, y_rear_door - 0.041, 1.680), 0.62, 0.194, (0, -1, 0), mats["decal_drivesim"], rd_p)
        else:
            # Center rubber seal + vertical right door latch handle
            add_box("RearDoor_R_CenterSeal", (0.008, y_rear_door - 0.002, 1.392), (0.022, 0.024, 1.580), mats["rubber_seal"], rd_p)
            add_box("RearDoor_R_HandleHousing", (0.135, y_rear_door - 0.032, 1.060), (0.056, 0.026, 0.185), mats["dark_trim"], rd_p, bevel=0.007)
            add_box("RearDoor_R_Handle", (0.135, y_rear_door - 0.048, 1.060), (0.034, 0.022, 0.135), mats["dark_trim"], rd_p, bevel=0.006)
            add_decal_quad("RearDoor_R_Decal_DriveSim", (0.405, y_rear_door - 0.041, 1.680), 0.62, 0.194, (0, -1, 0), mats["decal_drivesim"], rd_p)

    # Rubber perimeter seal around rear barn door portal
    add_tube_path(
        "RearDoor_PortalSeal",
        [(-0.822, y_rear_door + 0.038, 0.600), (-0.822, y_rear_door + 0.038, 2.175),
         (+0.822, y_rear_door + 0.038, 2.175), (+0.822, y_rear_door + 0.038, 0.600)],
        0.014, mats["rubber_seal"], segs=8, closed=True,
    )


# =============================================================================
# 9. CAB INTERIOR, DASHBOARD, CLUSTER, RADIO, NAVSCREEN & STEERING WHEEL
# =============================================================================
def build_cab_interior(mats):
    root = make_empty("Sprinter_Cockpit_Upgrade_Root", (0.0, 0.0, 0.0))
    m_cluster = make_pbr_mat(
        "Instrument_Cluster_Sprinter_CDI", (0.9, 0.9, 0.9), roughness=0.18,
        albedo_tex="sprinter_cluster_cdi.png", emit_from_albedo=True, emission_strength=0.65,
    )
    m_radio = make_pbr_mat(
        "Sprinter_Sound30_Radio", (0.9, 0.9, 0.9), roughness=0.22,
        albedo_tex="sprinter_sound30_radio.png", emit_from_albedo=True, emission_strength=0.45,
    )

    # Cab floor base & firewall bulkhead
    add_box("Cab_FloorBase", (0.0, 0.68, 0.455), (1.78, 1.32, 0.065), mats["interior"], root, bevel=0.01)

    x_drv = -0.465
    # Sculpted two-tone Sprinter W903 dashboard (positioned just behind cowl Y~1.30)
    add_box("Dash_UpperCharcoal", (0.0, 1.145, 1.355), (1.76, 0.36, 0.115), mats["interior"], root, bevel=0.025, segs=3)
    add_box("Dash_LowerSlate", (0.0, 1.135, 1.195), (1.72, 0.33, 0.215), mats["interior_slate"], root, bevel=0.018, segs=2)
    add_box("Dash_Glovebox", (0.54, 1.00, 1.155), (0.52, 0.13, 0.185), mats["interior_slate"], root, bevel=0.014)
    add_box("Dash_GloveboxHandle", (0.54, 0.928, 1.215), (0.11, 0.018, 0.028), mats["dark_trim"], root, bevel=0.005)
    add_box("Dash_ClipboardTray", (0.28, 1.16, 1.428), (0.68, 0.21, 0.032), mats["dark_trim"], root, bevel=0.008)

    # Arched instrument cluster binnacle hood + crisp CDI cluster screen
    bm_h = bmesh.new()
    n_arch = 14
    rings = []
    for yy, sc in [(0.90, 1.00), (0.96, 1.02), (1.18, 0.96)]:
        ring = []
        for k in range(n_arch + 1):
            a = math.pi * k / n_arch
            ring.append(Vector((x_drv + 0.235 * sc * math.cos(a), yy, 1.335 + 0.138 * sc * math.sin(a))))
        for k in range(n_arch, -1, -1):
            a = math.pi * k / n_arch
            ring.append(Vector((x_drv + 0.215 * sc * math.cos(a), yy, 1.335 + 0.118 * sc * math.sin(a))))
        rings.append([bm_h.verts.new(p) for p in ring])
    nv = len(rings[0])
    for i in range(len(rings) - 1):
        for j in range(nv):
            j2 = (j + 1) % nv
            bm_h.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j2], rings[i][j2]))
    ctr_h = sum((v.co for v in bm_h.verts), Vector((0, 0, 0))) / len(bm_h.verts)
    for v in bm_h.verts:
        v.co -= ctr_h
    finish_mesh_obj("Dash_ClusterHood", bm_h, ctr_h, mats["interior"], root, smooth=True, edge_split_deg=38.0)
    add_decal_quad("Sprinter_Cluster_CDI_Screen", (x_drv, 0.935, 1.375), 0.40, 0.150, (0.0, -0.99, 0.14), m_cluster, root)

    # Center console stack + Sound 30 radio + 4 vents + 3 rotary HVAC dials + switches
    xc = -0.02
    add_box("Dash_CenterBezel", (xc, 0.955, 1.255), (0.32, 0.045, 0.355), mats["dark_trim"], root, bevel=0.012)
    add_decal_quad("Sprinter_Sound30_Screen", (xc, 0.928, 1.330), 0.27, 0.085, (0, -1, 0), m_radio, root)
    for vx, vz, vw in [(-0.76, 1.365, 0.105), (-0.08, 1.405, 0.115), (0.06, 1.405, 0.115), (0.76, 1.365, 0.105)]:
        add_box(f"Dash_VentFrame_{int((vx+1)*100)}", (vx, 0.955, vz), (vw, 0.028, 0.072), mats["dark_trim"], root, bevel=0.006)
        for s in range(3):
            add_box(f"Dash_VentSlat_{int((vx+1)*100)}_{s}", (vx, 0.942, vz - 0.019 + s * 0.019), (vw - 0.014, 0.011, 0.005), mats["interior_slate"], root)
    for k in range(3):
        dx = xc - 0.082 + k * 0.082
        add_cyl(f"Dash_HVAC_Dial_{k}", (dx, 0.930, 1.185), 0.021, 0.023, mats["dark_trim"], root, segs=14, axis="Y", bevel=0.005)
        add_box(f"Dash_HVAC_Grip_{k}", (dx, 0.917, 1.185), (0.008, 0.013, 0.030), mats["interior_slate"], root, rot=(0, 0.35 * (k - 1), 0))
    add_box("Dash_HazardSwitch", (xc, 0.932, 1.258), (0.034, 0.017, 0.023), mats["red_accent"], root, bevel=0.004)
    for k in (-2, -1, 1, 2):
        add_box(f"Dash_Switch_{k+2}", (xc + k * 0.046, 0.932, 1.258), (0.032, 0.015, 0.023), mats["interior"], root, bevel=0.003)

    # Signature Sprinter dash-mounted 5-speed gear shifter pod
    add_box("Dash_ShifterPod", (xc - 0.04, 0.905, 1.040), (0.145, 0.115, 0.115), mats["dark_trim"], root, rot=(0.32, 0, 0), bevel=0.02)
    add_cyl("Dash_ShifterBoot", (xc - 0.04, 0.845, 1.095), 0.036, 0.095, mats["rubber_seal"], root, segs=14, axis="Z", rot=(0.55, 0, 0), r2=0.018)
    add_cyl("Dash_ShifterKnob", (xc - 0.04, 0.805, 1.150), 0.026, 0.050, mats["dark_trim"], root, segs=16, axis="Z", rot=(0.55, 0, 0), bevel=0.012)

    # Top-mounted compact GPS NavScreen (exact DriveSim name & NavScreen material!)
    add_box("NavScreen_Housing", (0.02, 1.000, 1.470), (0.205, 0.034, 0.130), mats["dark_trim"], root, bevel=0.008)
    add_decal_quad("NavScreen", (0.02, 0.981, 1.470), 0.180, 0.108, (0, -1, 0), mats["navscreen"], root)

    # Pedals & handbrake lever
    for px, py, pz, pw, ph in [(-0.56, 1.16, 0.690, 0.058, 0.072), (-0.45, 1.16, 0.690, 0.068, 0.072), (-0.34, 1.18, 0.670, 0.050, 0.105)]:
        add_box(f"Pedal_{int((px+1)*100)}", (px, py, pz), (pw, 0.02, ph), mats["rubber_seal"], root, rot=(-0.36, 0, 0), bevel=0.004)
    add_cyl("Handbrake_Lever", (-0.16, 0.56, 0.690), 0.015, 0.27, mats["dark_trim"], root, segs=10, axis="Y", rot=(0.42, 0, 0))

    # Overhead cab storage gallery shelf, sun visors, A-pillar grab handles & interior rearview mirror
    for sx in (-0.44, 0.44):
        add_box(f"SunVisor_{'R' if sx > 0 else 'L'}", (sx, 1.02, 2.015), (0.42, 0.15, 0.020), mats["interior_slate"], root, rot=(0.35, 0, 0), bevel=0.008)
        add_tube_path(
            f"Cab_GrabHandle_{'R' if sx > 0 else 'L'}",
            [(sx * 1.98, 1.240, 1.380), (sx * 1.90, 1.140, 1.545), (sx * 1.96, 1.025, 1.720)],
            0.014, mats["dark_trim"], root, segs=10,
        )
    # Compact overhead cab shelf tucked safely below front roof cap curvature (zero roof poke-through)
    add_box("Cab_OverheadShelf", (0.0, 0.40, 2.065), (1.42, 0.40, 0.038), mats["interior_slate"], root, bevel=0.012)
    add_box("Cab_OverheadShelf_Lip", (0.0, 0.205, 2.095), (1.40, 0.026, 0.072), mats["interior"], root, bevel=0.008)
    add_box("Interior_RearviewMirror", (0.0, 1.025, 1.940), (0.215, 0.036, 0.062), mats["dark_trim"], root, bevel=0.008)
    add_box("Interior_Mirror_Glass", (0.0, 1.005, 1.940), (0.188, 0.008, 0.048), mats["mirror"], root)
    add_cyl("Interior_RearviewStem", (0.0, 1.055, 2.005), 0.008, 0.12, mats["dark_trim"], root, segs=8, axis="Z", rot=(0.38, 0, 0))

    # Steering column & 4-spoke Sprinter steering wheel (exact ExpVehicleRig pivots!)
    build_steering_wheel_detailed(
        (-0.465, 0.955, 1.275), tilt_rad=-0.38, mats=mats, radius=0.192, spokes=4, include_column_root=True
    )

    # Bolstered driver & passenger seats + armrests + B-pillar seatbelts
    add_bolstered_seat("FL", -0.47, 0.62, 0.490, mats, width=0.50)
    add_bolstered_seat("FR", +0.47, 0.62, 0.490, mats, width=0.50)
    for sx, st in ((-1.0, "FL"), (1.0, "FR")):
        add_box(f"Seat_{st}_Armrest", (sx * 0.19, 0.58, 1.060), (0.066, 0.33, 0.060), mats["seat"], root, bevel=0.018, segs=3)
        add_tube_path(
            f"Seatbelt_{st}",
            [(sx * 0.89, Y_B_PILLAR + 0.04, 0.70), (sx * 0.89, Y_B_PILLAR + 0.04, 1.72), (sx * 0.68, 0.28, 1.42)],
            0.012, mats["dark_trim"], root, segs=8,
        )


# =============================================================================
# MAIN BUILDER + CUSTOM LOD EXPORT (BASELINE SOF0 JPEG + RGBA PNG DECALS)
# =============================================================================
def check_jpeg_markers(raw: bytes):
    if len(raw) < 4 or raw[:2] != b"\xff\xd8":
        return False, False
    pos, n = 2, len(raw)
    sof0 = sof2 = False
    while pos < n - 1:
        if raw[pos] != 0xFF:
            pos += 1
            continue
        while pos < n and raw[pos] == 0xFF:
            pos += 1
        if pos >= n:
            break
        marker = raw[pos]
        pos += 1
        if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
            continue
        if marker == 0xC0:
            sof0 = True
        elif marker == 0xC2:
            sof2 = True
        elif marker == 0xDA:
            break
        if pos + 2 > n:
            break
        seg_len = struct.unpack_from(">H", raw, pos)[0]
        pos += max(seg_len, 2)
    return sof0, sof2


_REPACK_SCRIPT = r'''
import io, json, os, struct, sys
from PIL import Image

def check_jpeg_markers(raw):
    if len(raw) < 4 or raw[:2] != b"\xff\xd8":
        return False, False
    pos, n = 2, len(raw)
    sof0 = sof2 = False
    while pos < n - 1:
        if raw[pos] != 0xFF:
            pos += 1
            continue
        while pos < n and raw[pos] == 0xFF:
            pos += 1
        if pos >= n:
            break
        marker = raw[pos]
        pos += 1
        if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
            continue
        if marker == 0xC0:
            sof0 = True
        elif marker == 0xC2:
            sof2 = True
        elif marker == 0xDA:
            break
        if pos + 2 > n:
            break
        seg_len = struct.unpack_from(">H", raw, pos)[0]
        pos += max(seg_len, 2)
    return sof0, sof2

src_path, dst_path, max_dim, default_quality = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
data = open(src_path, "rb").read()
magic, version, _total = struct.unpack_from("<III", data, 0)
assert magic == 0x46546C67 and version == 2
jlen, _ = struct.unpack_from("<II", data, 12)
j = json.loads(data[20:20 + jlen].decode("utf-8"))
blen, _ = struct.unpack_from("<II", data, 20 + jlen)
bdata = data[20 + jlen + 8:20 + jlen + 8 + blen]
bvs = j.get("bufferViews", [])
images = j.get("images", [])
new_img, new_mime = {}, {}
for idx, img in enumerate(images):
    bv_idx = img.get("bufferView")
    if bv_idx is None:
        continue
    bv = bvs[bv_idx]
    raw = bdata[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
    im = Image.open(io.BytesIO(raw))
    has_alpha = False
    raw_l = (img.get("name", "") + " " + img.get("mimeType", "")).lower()
    if im.mode in ("RGBA", "LA") or ("transparency" in im.info):
        rgba = im.convert("RGBA")
        amin, _amax = rgba.getextrema()[3]
        if amin < 250:
            has_alpha = True
    keep_png = has_alpha or ("decal" in raw_l and im.mode in ("RGBA", "LA"))
    w, h = im.size
    if max_dim and max(w, h) > max_dim:
        sc = max_dim / float(max(w, h))
        im = im.resize((max(16, int(round(w * sc))), max(16, int(round(h * sc)))), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    if keep_png:
        if im.mode not in ("RGBA", "RGB", "L"):
            im = im.convert("RGBA" if has_alpha else "RGB")
        im.save(buf, format="PNG", optimize=True)
        out_raw, mime = buf.getvalue(), "image/png"
    else:
        if im.mode not in ("RGB", "L"):
            im = im.convert("RGB")
        im.save(buf, format="JPEG", quality=default_quality, progressive=False, optimize=True, subsampling="4:2:0")
        out_raw = buf.getvalue()
        _, has_sof2 = check_jpeg_markers(out_raw)
        assert not has_sof2
        mime = "image/jpeg"
    new_img[bv_idx] = out_raw
    new_mime[idx] = mime
out_chunks = bytearray()
for bv_idx, bv in enumerate(bvs):
    pad = (-len(out_chunks)) % 4
    if pad:
        out_chunks.extend(b"\x00" * pad)
    new_off = len(out_chunks)
    chunk = new_img[bv_idx] if bv_idx in new_img else bdata[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
    out_chunks.extend(chunk)
    bv["byteOffset"] = new_off
    bv["byteLength"] = len(chunk)
for idx, mime in new_mime.items():
    images[idx]["mimeType"] = mime
for k in ("extensionsUsed", "extensionsRequired"):
    if k in j:
        j[k] = [e for e in j[k] if "webp" not in e.lower()]
        if not j[k]:
            del j[k]
pad_bin = (-len(out_chunks)) % 4
if pad_bin:
    out_chunks.extend(b"\x00" * pad_bin)
j["buffers"][0]["byteLength"] = len(out_chunks)
j_out = json.dumps(j, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
pad_json = (-len(j_out)) % 4
if pad_json:
    j_out += b" " * pad_json
total = 12 + 8 + len(j_out) + 8 + len(out_chunks)
with open(dst_path, "wb") as f:
    f.write(struct.pack("<III", 0x46546C67, 2, total))
    f.write(struct.pack("<II", len(j_out), 0x4E4F534A))
    f.write(j_out)
    f.write(struct.pack("<II", len(out_chunks), 0x004E4942))
    f.write(out_chunks)
'''


def repack_glb_baseline(src_path: str, dst_path: str, max_dim=1024, default_quality=84):
    """Repack GLB images via system Python (baseline SOF0 JPEG + lossless RGBA PNG decals)."""
    import subprocess
    subprocess.check_call(["python3", "-c", _REPACK_SCRIPT, src_path, dst_path, str(max_dim), str(default_quality)])


def audit_glb(path: str):
    data = open(path, "rb").read()
    jlen = struct.unpack_from("<I", data, 12)[0]
    j = json.loads(data[20:20 + jlen].decode("utf-8"))
    bdata = data[20 + jlen + 8:]
    sof2 = webp = 0
    for img in j.get("images", []):
        bv_idx = img.get("bufferView")
        if bv_idx is None:
            continue
        bv = j["bufferViews"][bv_idx]
        raw = bdata[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
        mime = (img.get("mimeType") or "").lower()
        if mime == "image/webp" or (len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP"):
            webp += 1
        if raw[:2] == b"\xff\xd8":
            _, has_sof2 = check_jpeg_markers(raw)
            if has_sof2:
                sof2 += 1
    draco = any("draco" in (e.lower()) for e in j.get("extensionsUsed", []) + j.get("extensionsRequired", []))
    tris = 0
    for m in j.get("meshes", []):
        for pr in m.get("primitives", []):
            acc = j["accessors"]
            tris += (acc[pr["indices"]]["count"] if "indices" in pr else acc[pr["attributes"]["POSITION"]]["count"]) // 3
    return {"tris": tris, "bytes": len(data), "mib": len(data) / 1048576.0, "images": len(j.get("images", [])), "sof2": sof2, "webp": webp, "draco": draco}


def export_glb_custom(filepath, export_texcoords=True):
    kwargs = dict(
        filepath=filepath,
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_texcoords=export_texcoords,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_draco_mesh_compression_enable=False,
    )
    valid = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
    bpy.ops.export_scene.gltf(**{k: v for k, v in kwargs.items() if k in valid})


def join_static_by_parent_keep_named(keep_prefixes=("headlight_", "taillight_", "rear_chmsl", "interior_mirror", "doorglass")):
    """Join static non-pivot meshes sharing a parent, keeping functional named lamp/mirror meshes distinct."""
    apply_all_modifiers()
    groups = {}
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or not obj.data or len(obj.data.polygons) == 0:
            continue
        if obj.children or is_pivot_obj(obj):
            continue
        lo = obj.name.lower()
        if any(lo.startswith(px) for px in keep_prefixes) or "mirrorglass" in lo or "mirror_glass" in lo or "navscreen" in lo:
            continue
        if obj.name in ("Headlight_L", "Headlight_R"):
            continue
        pkey = obj.parent.name if obj.parent else "__ROOT__"
        groups.setdefault(pkey, []).append(obj)
    for pkey, meshes in groups.items():
        if len(meshes) > 1:
            join_mesh_list(meshes, target_name=f"Merged_{pkey}")


def collapse_to_single_mesh():
    apply_all_modifiers()
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.data and len(o.data.polygons) > 0]
    if not meshes:
        return
    for o in meshes:
        mat = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mat
    merged = join_mesh_list(meshes, target_name="LOD2_Silhouette")
    for o in list(bpy.data.objects):
        if o != merged:
            try:
                bpy.data.objects.remove(o, do_unlink=True)
            except Exception:
                pass


def apply_decimate(target_tris):
    cur = total_triangles()
    if cur <= target_tris or cur <= 0:
        return
    ratio = max(0.02, min(0.96, float(target_tris) / float(cur)))
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or not obj.data or len(obj.data.polygons) < 16:
            continue
        mod = obj.modifiers.new(name="LOD_Decimate", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True


def save_and_export_lods():
    from common_pbr import purge_unused_materials_and_images
    purge_unused_materials_and_images()
    bpy.ops.file.pack_all()
    blend_path = os.path.join(BASE_DIR, "kastenwagen.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    raw_tris = total_triangles()
    print(f"[BLEND] kastenwagen.blend saved ({raw_tris} raw tris)")

    docs_dir = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
    os.makedirs(docs_dir, exist_ok=True)

    # (lod_idx, tri_cap, img_max, jpg_q, strip_interior, keep_base, strip_all)
    specs = [
        (0, 74000, 1024, 84, False, False, False),
        (1, 18000,  512, 78, True,  True,  False),
        (2,  4200,  128, 70, False, False, True),
    ]
    for lod_idx, tri_cap, img_max, jpg_q, keep_int, keep_base, strip_all in specs:
        bpy.ops.wm.open_mainfile(filepath=blend_path)
        if lod_idx >= 1 and not keep_int:
            pass
        if keep_int:
            # Strip interior & engine bay details on LOD1 to save polys
            to_del = []
            for obj in list(bpy.data.objects):
                if obj.type != "MESH":
                    continue
                lo = obj.name.lower()
                if any(p in lo for p in (
                    "engine_", "radiator", "battery", "airbox", "coolant", "exhaust_", "driveshaft",
                    "chassis_", "pedal_", "handbrake_", "seat_", "dash_", "interior_", "console",
                    "sunvisor", "dome_light", "door_fl_armrest", "door_fr_armrest", "door_fl_innercard",
                    "door_fr_innercard", "door_fl_pocket", "door_fr_pocket", "door_fl_speaker", "door_fr_speaker",
                    "door_rr_innerbirch", "door_rr_innerframe", "reardoor_l_innerbirch", "reardoor_r_innerbirch",
                    "cargo_wallrib", "cargo_lash", "cargo_tie", "cargo_archtub", "bulkhead_", "cab_overhead",
                    "steeringcolumn_shroud", "stalk_", "wheel_fl_dustshield", "wheel_fr_dustshield",
                    "wheel_rl_dustshield", "wheel_rr_dustshield", "wheel_fl_caliper", "wheel_fr_caliper",
                    "wheel_rl_caliper", "wheel_rr_caliper", "headlight_bowl", "headlight_backwall",
                    "headlight_bulbcap", "headlight_divider", "headlight_topbezel", "headlight_botbezel",
                    "headlight_inbezel", "headlight_outbezel", "turnlamp_cornerbase", "turnlamp_cornerbulb",
                    "turnlamp_cornergasket", "taillight_housing", "taillight_backrefl", "wheelwell_",
                    "mudflap_", "hood_intakeslat", "cowl_ventslot", "cab_floorbase", "door_fl_hinge",
                    "door_fr_hinge", "door_fl_wiringboot", "door_fr_wiringboot", "door_fl_keycyl", "door_fr_keycyl",
                )):
                    to_del.append(obj)
            for obj in to_del:
                try:
                    bpy.data.objects.remove(obj, do_unlink=True)
                except Exception:
                    pass
        if keep_base or strip_all:
            strip_textures(keep_base_only=keep_base, strip_all=strip_all)
        if lod_idx == 0:
            join_static_by_parent_keep_named()
        elif lod_idx == 1:
            join_static_by_parent_keep_named()
        else:
            collapse_to_single_mesh()
        if img_max > 0 and not strip_all:
            resize_images(img_max)
        apply_decimate(tri_cap)

        tmp_glb = os.path.join(BASE_DIR, f"kastenwagen_lod{lod_idx}.glb")
        export_glb_custom(tmp_glb, export_texcoords=(not strip_all))
        # Repack images cleanly (baseline SOF0 JPEG + lossless RGBA PNG decals)
        repack_glb_baseline(tmp_glb, tmp_glb, max_dim=img_max, default_quality=jpg_q)
        # Copy to docs/game_assets (strict output location)
        dst_docs = os.path.join(docs_dir, f"kastenwagen_lod{lod_idx}.glb")
        shutil.copy2(tmp_glb, dst_docs)
        rep = audit_glb(dst_docs)
        print(f"  [LOD{lod_idx}] {os.path.basename(dst_docs):24s} {rep['tris']:6d} tris | {rep['bytes']//1024:4d} KB ({rep['mib']:.2f} MiB) | imgs={rep['images']} SOF2={rep['sof2']} WebP={rep['webp']} Draco={rep['draco']}")


def build_kastenwagen():
    clear_scene()
    mats = build_common_palette(
        (0.92, 0.93, 0.94),  # Authentic German Arctic White (Arktikweiss 9147)
        paint_metallic=0.14,
        paint_roughness=0.22,
        paint_coat=0.78,
    )
    # Transparent crisp DriveSim.org decal using our dedicated RGBA PNG texture
    mats["decal_drivesim"] = make_transparent_decal_mat("Decal_DriveSim", "kastenwagen_decal_drivesim.png")
    # Anthracite textured commercial bumper / arch flare trim (smooth satin polymer, zero checkerboard noise)
    mats["bumper_anthracite"] = make_pbr_mat(
        "Trim_Anthracite_Bumper", (0.055, 0.058, 0.064), metallic=0.04, roughness=0.62, coat=0.08,
        bump_tex=None, bump_strength=0.0, bump_distance=0.0,
    )
    # Dedicated Sprinter stamped steel wheel & detail materials
    mats["wheel_van"] = make_pbr_mat("Wheel_Steel_Commercial", (0.66, 0.68, 0.71), metallic=0.82, roughness=0.30)
    mats["cargo_plywood_top"] = make_pbr_mat("Cargo_Plywood_Deck", (0.46, 0.36, 0.24), metallic=0.0, roughness=0.72, albedo_tex="cargo_plywood_albedo.png", tex_scale=(1.2, 1.2))
    mats["side_repeater_amber"] = make_pbr_mat(
        "Side_Repeater_Amber", (0.92, 0.42, 0.02), metallic=0.04, roughness=0.14, coat=0.80,
        emission=(0.98, 0.46, 0.02), emission_strength=0.55,
    )
    mats["taillight_chmsl"] = make_pbr_mat(
        "Taillight_CHMSL_Red", (0.75, 0.04, 0.03), metallic=0.05, roughness=0.14, coat=0.8,
        emission=(0.90, 0.05, 0.03), emission_strength=0.50,
    )

    # 1. Chassis, suspension, exhaust, fuel tank & engine bay
    build_chassis_and_engine(mats)
    # 2. Walkable ribbed/lined cargo bay strictly inside outer shell
    build_cargo_bay(mats)
    # 3. Sculpted cargo walls, vaulted high-roof cap, sliding track & rub strips
    build_cargo_body_shell(mats)
    # 4. Sculpted front fenders, nose, grille, crystal headlamps, wrap-around bumper & windscreen
    build_front_fenders_and_nose(mats)
    # 5. Articulated smooth hood (Hood_Pivot)
    build_hood(mats)
    # 6. Articulated front cab doors + dual-arm Sprinter wing mirrors
    build_front_doors(mats)
    # 7. Articulated right sliding cargo door (Door_RR_Pivot)
    build_sliding_door(mats)
    # 8. Rear end: 4-chamber taillights, stepped bumper & twin barn doors
    build_rear_end(mats)
    # 9. Cab interior: dashboard, cluster, radio, NavScreen, steering wheel & seats
    build_cab_interior(mats)

    # 10. Four detailed commercial steel van wheels at exact track=1.70, wheelbase=3.30, WR=0.355
    build_sprinter_wheel("FL", -HX_WHEEL, Y_FA, WR, steer=True,  mats=mats)
    build_sprinter_wheel("FR", +HX_WHEEL, Y_FA, WR, steer=True,  mats=mats)
    build_sprinter_wheel("RL", -HX_WHEEL, Y_RA, WR, steer=False, mats=mats)
    build_sprinter_wheel("RR", +HX_WHEEL, Y_RA, WR, steer=False, mats=mats)

    save_and_export_lods()


if __name__ == "__main__":
    build_kastenwagen()
