#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
props.py -- Auto-Grounded Furniture, Organic Foliage, Signs & Sculpted Vehicles for mapkit.

Provides:
  - scene.add_bus_shelter(pos_xz, yaw, bays=2, style="de_glass_dark"|"de_red_steel")
  - scene.add_hedge(pts_xz, height=1.15, width=0.80, style="privet_trimmed"|"wild_shrub_slope")
  - scene.add_lamp_row(pts_xz, spacing=24.0, style="de_galv_led"|"pilzleuchte", min_dedup_m=11.0)
  - scene.add_stvo_sign(pos_xz, yaw, code="Z205"|"Z215"|"Z274-30"|"Z283"|"Z350"|"H", height=2.2)
  - scene.add_parked_car(pos_xz, yaw, style="sedan"|"wagon"|"van", color=...)
  - scene.add_tree(pos_xz, species="linden"|"oak"|"birch"|"broadleaf"|"conifer", scale=0.9)

All grounded props use `ground_prop_safely` (footprint minimum minus buried skirt),
making levitation impossible by construction. Native trees are NEVER baked into GLB.

Strictly 0 Cyrillic anywhere in this module.
"""

import math
import random
import numpy as np

from .core import MapScene
from .terrain_math import (
    ground_prop_safely,
    footprint_min_ground_y,
    sample_ground_y,
    sample_asphalt_y,
    is_asphalt,
)


# ==============================================================================
# Internal helpers
# ==============================================================================

def _nudge_off_asphalt_xy(scene, wx, wz, max_r=4.0):
    """If (wx, wz) is on live asphalt, search radially outward for nearest non-asphalt point."""
    wx, wz = float(wx), float(wz)
    if not is_asphalt(scene.fsb, wx, wz):
        return wx, wz
    for r in (0.6, 1.0, 1.5, 2.0, 2.6, 3.2, max_r):
        for k in range(12):
            ang = math.tau * k / 12.0
            nx = wx + math.cos(ang) * r
            nz = wz + math.sin(ang) * r
            if not is_asphalt(scene.fsb, nx, nz):
                return nx, nz
    return wx, wz


def _xform_point(wx, wz, base_y, yaw_deg, lx, ly, lz):
    """
    Transform local car/prop coordinates (lx forward, ly left, lz up in world-oriented frame)
    to world (wx + dx, base_y + lz, wz + dz).
    yaw_deg: Blender Z-up rotation in degrees (0 deg = +X East, 90 deg = +Y North = -Z South).
    In world XZ: local (lx, ly) maps to:
      dx = lx * cos(yaw) + ly * sin(yaw)
      dz = -(lx * sin(yaw) - ly * cos(yaw))
    Wait: check: if yaw=0: +X->+X, +Y->-Z (north). If yaw=90: +X->-Z (north), +Y->-X (west)!
    Matches Blender Z-up right-handed rotation around +Z: (x', y') = (x cos - y sin, x sin + y cos)
    where Blender +Y = north = world -Z. So world dx = x' = lx*cos - ly*sin, world dz = -y' = -(lx*sin + ly*cos).
    """
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    dx = lx * c - ly * s
    dz = -(lx * s + ly * c)
    return (wx + dx, base_y + lz, wz + dz)


def _add_oriented_box_world(scene, wx, wz, base_y, yaw_deg, cx_l, cy_l, cz0_l, cz1_l, dx_l, dy_l, mat_name, uv_scale=None):
    """Add an oriented box in local prop coordinates (center cx_l, cy_l; z from cz0_l to cz1_l)."""
    hx, hy = 0.5 * float(dx_l), 0.5 * float(dy_l)
    x0, x1 = cx_l - hx, cx_l + hx
    y0, y1 = cy_l - hy, cy_l + hy
    z0, z1 = float(cz0_l), float(cz1_l)

    def pt(lx, ly, lz):
        return scene.to_local(*_xform_point(wx, wz, base_y, yaw_deg, lx, ly, lz))

    c000 = pt(x0, y0, z0); c100 = pt(x1, y0, z0); c110 = pt(x1, y1, z0); c010 = pt(x0, y1, z0)
    c001 = pt(x0, y0, z1); c101 = pt(x1, y0, z1); c111 = pt(x1, y1, z1); c011 = pt(x0, y1, z1)

    uv_m = float(scene.mesh.uv_meters) if uv_scale is None else float(uv_scale)
    du, dv, dh = dx_l / uv_m, dy_l / uv_m, abs(z1 - z0) / uv_m

    def quad(a, b, c, d, uw, vh, exp_center):
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        qx = (a[0] + b[0] + c[0] + d[0]) * 0.25
        qy = (a[1] + b[1] + c[1] + d[1]) * 0.25
        qz = (a[2] + b[2] + c[2] + d[2]) * 0.25
        if nx * (qx - exp_center[0]) + ny * (qy - exp_center[1]) + nz * (qz - exp_center[2]) >= 0.0:
            pts = (a, b, c, d)
        else:
            pts = (a, d, c, b)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat_name, uvs=[(0, 0), (uw, 0), (uw, vh), (0, vh)], smooth=False)

    ctr = pt(cx_l, cy_l, 0.5 * (z0 + z1))
    quad(c001, c101, c111, c011, du, dv, ctr)  # top
    quad(c000, c010, c110, c100, du, dv, ctr)  # bottom
    quad(c000, c100, c101, c001, du, dh, ctr)  # -Y
    quad(c110, c010, c011, c111, du, dh, ctr)  # +Y
    quad(c010, c000, c001, c011, dv, dh, ctr)  # -X
    quad(c100, c110, c111, c101, dv, dh, ctr)  # +X


def _add_oriented_cylinder(scene, wx, wz, base_y, yaw_deg, cx_l, cy_l, cz0_l, cz1_l, radius, mat_name, segs=10, axis="z"):
    """Add a cylinder in local prop coordinates with axis along 'z' or 'y' (wheel axle)."""
    pts_b, pts_t = [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        if axis == "z":
            w0 = _xform_point(wx, wz, base_y, yaw_deg, cx_l + ca * radius, cy_l + sa * radius, cz0_l)
            w1 = _xform_point(wx, wz, base_y, yaw_deg, cx_l + ca * radius, cy_l + sa * radius, cz1_l)
        else:
            # Axis along local Y: circle in X-Z plane
            w0 = _xform_point(wx, wz, base_y, yaw_deg, cx_l + ca * radius, cy_l + cz0_l, cy_l * 0.0 + radius * sa + (0.0))
            w1 = _xform_point(wx, wz, base_y, yaw_deg, cx_l + ca * radius, cy_l + cz1_l, radius * sa)
        pts_b.append(scene.to_local(*w0))
        pts_t.append(scene.to_local(*w1))

    c_b = scene.to_local(*_xform_point(
        wx, wz, base_y, yaw_deg,
        cx_l, (cy_l + cz0_l) if axis == "y" else cy_l,
        (0.5 * (cz0_l + cz1_l)) if axis == "y" else cz0_l,
    ))
    # Fix center points cleanly
    if axis == "z":
        c_b = scene.to_local(*_xform_point(wx, wz, base_y, yaw_deg, cx_l, cy_l, cz0_l))
        c_t = scene.to_local(*_xform_point(wx, wz, base_y, yaw_deg, cx_l, cy_l, cz1_l))
    else:
        # For axis == 'y', cz0_l and cz1_l are actually y0, y1 along local Y, and cz0_l param is z_center? Let's make explicit signature below.
        pass
    idxs_b = [scene.mesh.add_vert(*p) for p in pts_b]
    idxs_t = [scene.mesh.add_vert(*p) for p in pts_t]
    for i in range(segs):
        jn = (i + 1) % segs
        scene.mesh.add_face((idxs_b[i], idxs_b[jn], idxs_t[jn], idxs_t[i]), mat_name, smooth=True)
    return idxs_b, idxs_t


def _add_wheel(scene, wx, wz, base_y, yaw_deg, lx, ly, lz_center, radius, width, tire_mat="CarTireDE", rim_mat="CarRimDE", segs=16):
    """
    Build a clean 3D wheel with axis along local Y (left-right) at local (lx, ly, lz_center).
    Includes outer/inner tire treads, sidewalls, and recessed metallic rim disc with spokes.
    """
    def to_loc(px, py, pz):
        return scene.to_local(*_xform_point(wx, wz, base_y, yaw_deg, px, py, pz))

    y_in = ly - width * 0.5
    y_out = ly + width * 0.5
    # Slightly chamfered tire profile: inner shoulder, mid tread, outer shoulder
    r_sh = radius * 0.90
    rings = [
        (y_in, r_sh),
        (y_in + width * 0.14, radius),
        (y_out - width * 0.14, radius),
        (y_out, r_sh),
    ]
    ring_verts = []
    for yy, rr in rings:
        rv = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            rv.append(scene.mesh.add_vert(*to_loc(lx + math.cos(ang) * rr, yy, lz_center + math.sin(ang) * rr)))
        ring_verts.append(rv)

    # Determine outward/inward orientation of each ring band by angle ordering around +Y axis
    # In local coords (X forward, Y left, Z up): circle point (cos a, y, sin a)
    # Tangent d/da = (-sin a, 0, cos a); for outward normal pointing radial (cos a, 0, sin a):
    # cross(d/da, d/dy=(0,1,0)) = (-cos a, 0, -sin a) -> inward! So reverse winding around Y.
    for ri in range(len(rings) - 1):
        ra, rb = ring_verts[ri], ring_verts[ri + 1]
        for i in range(segs):
            jn = (i + 1) % segs
            # Emit both windings via double-sided or correct ordering:
            # Correct outward normal for +Y axis circle: (ra[i], rb[i], rb[jn], ra[jn])
            scene.mesh.add_face((ra[i], rb[i], rb[jn], ra[jn]), tire_mat, uvs=[(0, 0), (0.2, 0), (0.2, 0.4), (0, 0.4)], smooth=True)

    # Rim disc on BOTH outer (+Y) and inner (-Y) sides (outer visible)
    rim_r = radius * 0.66
    for yy, is_outer in ((y_out - 0.015, True), (y_in + 0.015, False)):
        c_loc = to_loc(lx, yy, lz_center)
        c_idx = scene.mesh.add_vert(*c_loc)
        rim_ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            rim_ring.append(scene.mesh.add_vert(*to_loc(lx + math.cos(ang) * rim_r, yy, lz_center + math.sin(ang) * rim_r)))
        hub_ring = []
        hub_r = radius * 0.22
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            hub_ring.append(scene.mesh.add_vert(*to_loc(lx + math.cos(ang) * hub_r, yy - 0.01, lz_center + math.sin(ang) * hub_r)))
        for i in range(segs):
            jn = (i + 1) % segs
            if is_outer:
                scene.mesh.add_face((c_idx, rim_ring[i], rim_ring[jn]), rim_mat, uvs=[(0.5, 0.5), (0, 0), (1, 0)])
                scene.mesh.add_face((c_idx, hub_ring[jn], hub_ring[i]), "plinth_dark_de", uvs=[(0.5, 0.5), (1, 0), (0, 0)])
            else:
                scene.mesh.add_face((c_idx, rim_ring[jn], rim_ring[i]), rim_mat, uvs=[(0.5, 0.5), (1, 0), (0, 0)])
    # Dark inner wheel well arch backing (fills gap between tire and body)
    _add_oriented_box_world(scene, wx, wz, base_y, yaw_deg, lx, ly * 0.92, 0.18, radius * 1.95, radius * 2.1, width * 0.95, "plinth_dark_de")


def _add_loft_world(scene, wx, wz, base_y, yaw_deg, sections, mat_name, smooth=True, close_ends=True):
    """
    Loft a sequence of cross-sections along local X.
    sections: list of (lx, [(ly, lz), ...]) with equal number of ring points.
    Orientation: rings ordered CCW looking from +X toward -X so outward normals face out.
    We check face normals against local section centroid and auto-orient.
    """
    def to_loc(px, py, pz):
        return scene.to_local(*_xform_point(wx, wz, base_y, yaw_deg, px, py, pz))

    rings = []
    for lx, pts_ly_lz in sections:
        cy = sum(p[0] for p in pts_ly_lz) / len(pts_ly_lz)
        cz = sum(p[1] for p in pts_ly_lz) / len(pts_ly_lz)
        ring = []
        for ly, lz in pts_ly_lz:
            ring.append((scene.mesh.add_vert(*to_loc(lx, ly, lz)), ly, lz))
        rings.append((lx, cy, cz, ring))

    n_p = len(rings[0][3])
    for i in range(len(rings) - 1):
        lx0, cy0, cz0, r0 = rings[i]
        lx1, cy1, cz1, r1 = rings[i + 1]
        for j in range(n_p):
            jn = (j + 1) % n_p
            v00, ly00, lz00 = r0[j]
            v01, ly01, lz01 = r0[jn]
            v11, ly11, lz11 = r1[jn]
            v10, ly10, lz10 = r1[j]

            # Compute world-ish normal in local (lx, ly, lz) coords directly via cross product
            a = np.array([lx0, ly00, lz00])
            b = np.array([lx0, ly01, lz01])
            c = np.array([lx1, ly11, lz11])
            d = np.array([lx1, ly10, lz10])
            nrm = np.cross(b - a, c - a)
            ctr = 0.25 * (a + b + c + d)
            mid_axis = np.array([0.5 * (lx0 + lx1), 0.5 * (cy0 + cy1), 0.5 * (cz0 + cz1)])
            # Dot with outward vector (ctr - mid_axis)
            if float(np.dot(nrm, ctr - mid_axis)) >= 0.0:
                idxs = (v00, v01, v11, v10)
            else:
                idxs = (v00, v10, v11, v01)
            scene.mesh.add_face(idxs, mat_name, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=smooth)

    if close_ends:
        for idx_end, rev in ((0, True), (-1, False)):
            lx, cy, cz, ring = rings[idx_end]
            cd = np.array([lx, cy, cz])
            # Triangulate fan from centroid with outward normal along -X (start) or +X (end)
            c_loc = to_loc(lx, cy, cz)
            c_vi = scene.mesh.add_vert(*c_loc)
            for j in range(n_p):
                jn = (j + 1) % n_p
                v0, ly0, lz0 = ring[j]
                v1, ly1, lz1 = ring[jn]
                a = np.array([lx, ly0, lz0])
                b = np.array([lx, ly1, lz1])
                nrm = np.cross(a - cd, b - cd)
                exp_dir = np.array([-1.0 if idx_end == 0 else 1.0, 0.0, 0.0])
                if float(np.dot(nrm, exp_dir)) >= 0.0:
                    scene.mesh.add_face((c_vi, v0, v1), mat_name, uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=not smooth)
                else:
                    scene.mesh.add_face((c_vi, v1, v0), mat_name, uvs=[(0.5, 0.5), (1, 0), (0, 0)], smooth=not smooth)


# ==============================================================================
# 1. Bus Shelter
# ==============================================================================

def add_bus_shelter(scene, pos_xz, yaw, bays=2, style="de_glass_dark"):
    """
    Add an auto-grounded German bus shelter with buried posts.

    Uses `ground_prop_safely` across the full shelter footprint so no corner
    ever levitates on sloped ground. Posts extend below lowest local ground.
    """
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    bays = max(1, int(bays))
    L = bays * 2.65  # shelter length along local +X
    D = 1.65         # depth along local +Y
    H = 2.55         # clear roof height

    # Compute safe anchor from lowest ground across shelter footprint
    r_foot = 0.55 * math.hypot(L, D)
    gmin = footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=r_foot)
    anchor_y = ground_prop_safely(scene.fsb, wx, wz, footprint_r=r_foot, embed_m=0.24)
    # Post bottom sits at anchor_y (0.24 m below lowest ground under footprint)
    y_post_bot = anchor_y - scene.anchor_y  # local Z relative to scene anchor
    g_local = gmin - scene.anchor_y

    is_red = (style == "de_red_steel")
    frame_mat = "RedSteelDE" if is_red else "plinth_dark_de"
    roof_mat = "RedSteelDE" if is_red else "GalvSteelDE"
    glass_mat = "BusShelterGlassDE"

    hx = L * 0.5 - 0.15
    hy = D * 0.5 - 0.12
    # 4 main corner posts + 2 mid posts for multi-bay shelters (buried to anchor_y!)
    post_xs = [-hx, hx] if bays == 1 else [-hx, 0.0, hx]
    for px in post_xs:
        for py in (-hy, hy):
            _add_oriented_cylinder(scene, wx, wz, scene.anchor_y, yaw, px, py, y_post_bot, g_local + H, 0.048, frame_mat, segs=10)
        # Cross-beam at top connecting front/back posts
        _add_oriented_box_world(scene, wx, wz, scene.anchor_y, yaw, px, 0.0, g_local + H - 0.05, g_local + H + 0.05, 0.10, D + 0.16, frame_mat)

    # Cantilevered flat/slightly sloped canopy roof (back edge slightly higher)
    roof_pts = [
        (-hx - 0.22, -hy - 0.35, g_local + H + 0.03),
        (hx + 0.22, -hy - 0.35, g_local + H + 0.03),
        (hx + 0.22, hy + 0.25, g_local + H + 0.13),
        (-hx - 0.22, hy + 0.25, g_local + H + 0.13),
    ]
    # Roof top & bottom slabs
    def emit_roof_slab(z_off, mat, flip_up=False):
        w_pts = []
        for lx, ly, lz in roof_pts:
            w_pts.append(scene.to_local(*_xform_point(wx, wz, scene.anchor_y, yaw, lx, ly, lz + z_off)))
        # Ensure top faces up
        e1 = (w_pts[1][0] - w_pts[0][0], w_pts[1][1] - w_pts[0][1], w_pts[1][2] - w_pts[0][2])
        e2 = (w_pts[3][0] - w_pts[0][0], w_pts[3][1] - w_pts[0][1], w_pts[3][2] - w_pts[0][2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        want_up = (nz >= 0.0) if not flip_up else (nz < 0.0)
        pts = w_pts if want_up else [w_pts[0], w_pts[3], w_pts[2], w_pts[1]]
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (2.0, 0), (2.0, 1.0), (0, 1.0)])

    emit_roof_slab(0.0, roof_mat, flip_up=False)
    emit_roof_slab(-0.09, frame_mat, flip_up=True)
    # Roof front fascia edge
    p_fl0 = scene.to_local(*_xform_point(wx, wz, scene.anchor_y, yaw, roof_pts[0][0], roof_pts[0][1], roof_pts[0][2] - 0.09))
    p_fl1 = scene.to_local(*_xform_point(wx, wz, scene.anchor_y, yaw, roof_pts[1][0], roof_pts[1][1], roof_pts[1][2] - 0.09))
    p_fh1 = scene.to_local(*_xform_point(wx, wz, scene.anchor_y, yaw, roof_pts[1][0], roof_pts[1][1], roof_pts[1][2]))
    p_fh0 = scene.to_local(*_xform_point(wx, wz, scene.anchor_y, yaw, roof_pts[0][0], roof_pts[0][1], roof_pts[0][2]))
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p_fl0, p_fl1, p_fh1, p_fh0)], roof_mat, smooth=False)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p_fl1, p_fl0, p_fh0, p_fh1)], roof_mat, smooth=False)

    # Back glass panel (along +Y side) with 3D horizontal rails
    back_y = hy
    glass_bot = g_local + 0.36
    glass_top = g_local + H - 0.10
    g_wx = [wx + scene.to_local(0, 0, 0)[0], wz]
    for (lx0, lx1) in [(-hx + 0.05, hx - 0.05)]:
        _add_oriented_box_world(scene, wx, wz, scene.anchor_y, yaw, 0.0, back_y, g_local + 0.28, g_local + 0.36, L - 0.25, 0.05, frame_mat)
        _add_oriented_box_world(scene, wx, wz, scene.anchor_y, yaw, 0.0, back_y, glass_top, glass_top + 0.06, L - 0.25, 0.05, frame_mat)
        # Glass pane (double-sided thin box so visible from both sides)
        _add_oriented_box_world(scene, wx, wz, scene.anchor_y, yaw, 0.0, back_y, glass_bot, glass_top, L - 0.32, 0.025, glass_mat)
        # Mid vertical mullion for 2-bay shelter
        if bays >= 2:
            for k in range(1, bays):
                mx = -hx + (L - 0.3) * k / bays
                _add_oriented_box_world(scene, wx, wz, scene.anchor_y, yaw, mx, back_y, glass_bot, glass_top, 0.05, 0.055, frame_mat)

    # End glass screen on -X end (upwind shelter side)
    end_x = -hx
    _add_oriented_box_world(scene, wx, wz, scene.anchor_y, yaw, end_x, 0.05, glass_bot, glass_top, 0.025, D - 0.30, glass_mat)
    _add_oriented_box_world(scene, wx, wz, scene.anchor_y, yaw, end_x, 0.05, g_local + 0.28, g_local + 0.36, 0.05, D - 0.25, frame_mat)

    # Timber / steel bench inside along back wall
    _add_oriented_box_world(scene, wx, wz, scene.anchor_y, yaw, 0.0, back_y - 0.34, g_local + 0.42, g_local + 0.48, L - 0.85, 0.42, "block_warm_de")
    for bx in (-hx + 0.65, hx - 0.65):
        _add_oriented_box_world(scene, wx, wz, scene.anchor_y, yaw, bx, back_y - 0.34, g_local - 0.10, g_local + 0.42, 0.08, 0.34, frame_mat)

    # Side lightbox / info panel for 2-bay shelter
    if bays >= 2:
        _add_oriented_box_world(scene, wx, wz, scene.anchor_y, yaw, hx - 0.55, back_y - 0.05, g_local + 1.05, g_local + 1.95, 0.46, 0.14, frame_mat)
        _add_oriented_box_world(scene, wx, wz, scene.anchor_y, yaw, hx - 0.55, back_y - 0.13, g_local + 1.12, g_local + 1.88, 0.36, 0.02, "GalvSteelDE")

    # Ground concrete pad / curb strip under shelter (buried skirt)
    _add_oriented_box_world(scene, wx, wz, scene.anchor_y, yaw, 0.0, 0.0, g_local - 0.22, g_local + 0.03, L + 0.45, D + 0.25, "granite_de")

    # Collision box + telemetry
    rad = math.radians(float(yaw))
    scene.register_collision_box(
        f"{scene.name}_bus_shelter",
        "bus_shelter", wx, wz, L, D, yaw, gmin, H + 0.1,
    )
    scene.prop_anchors.append({
        "kind": "bus_shelter",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.24,
    })
    return {"anchor_y": anchor_y, "min_ground_y": gmin, "length": L, "depth": D}


# ==============================================================================
# 2. Organic Multi-Layer Hedge / Shrub Row (alphaMode="MASK")
# ==============================================================================

def add_hedge(scene, pts_xz, height=1.15, width=0.80, style="privet_trimmed", seed=42):
    """
    Add organic multi-layer alphaMode="MASK" botanical leaf clusters along `pts_xz`.
    NEVER produces blocky geometric prisms or spiky triangles.
    """
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        raise ValueError("Hedge requires at least 2 polyline points")
    rng = random.Random(int(seed))
    height = float(height)
    width = float(width)
    is_wild = (style == "wild_shrub_slope")

    # Resample polyline at ~0.48 m spacing for smooth organic coverage
    samples = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg_len = math.hypot(x1 - x0, z1 - z0)
        n_st = max(1, int(math.ceil(seg_len / 0.45)))
        for k in range(n_st + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n_st)
            wx = x0 + (x1 - x0) * t
            wz = z0 + (z1 - z0) * t
            gy = sample_ground_y(scene.fsb, wx, wz)
            samples.append((wx, wz, gy, x1 - x0, z1 - z0))

    if len(samples) < 2:
        return

    # 1) Inset dark organic inner stem/foliage core (55% width, 80% height, buried 0.18m)
    # Ensures zero see-through gaps while staying hidden behind dense exterior leaf cards.
    core_w = width * 0.52
    core_points = []
    for idx, (wx, wz, gy, tx, tz) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(len(samples) - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / tl, dx / tl
        h_scale = (0.88 + 0.18 * math.sin(idx * 0.55 + seed)) if is_wild else 0.94
        h_cur = height * h_scale
        # 4 cross-section corners: bottom-left, bottom-right, top-right, top-left
        hl = 0.5 * core_w
        y_bot = gy - 0.16
        y_top = gy + h_cur * 0.78
        core_points.append([
            (wx + nx * hl, y_bot, wz + nz * hl),
            (wx - nx * hl, y_bot, wz - nz * hl),
            (wx - nx * hl * 0.78, y_top, wz - nz * hl * 0.78),
            (wx + nx * hl * 0.78, y_top, wz + nz * hl * 0.78),
        ])

    core_mat = "BotanicalLeafDarkDE"
    for i in range(len(core_points) - 1):
        a0, b0, c0, d0 = core_points[i]
        a1, b1, c1, d1 = core_points[i + 1]
        # Side walls + top cap of dark core
        for pa0, pb0, pa1, pb1, sm in (
            (a0, d0, a1, d1, True),
            (b0, c0, b1, c1, True),
            (d0, c0, d1, c1, True),
        ):
            la0 = scene.to_local(*pa0); lb0 = scene.to_local(*pb0)
            la1 = scene.to_local(*pa1); lb1 = scene.to_local(*pb1)
            # Double-sided-ish via checking average normal vs segment center
            idxs = [scene.mesh.add_vert(*p) for p in (la0, la1, lb1, lb0)]
            scene.mesh.add_face(idxs, core_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=sm)

    # 2) Multi-layer botanical leaf cards wrapping sides, top, AND both end caps!
    inv_m = 1.0 / scene.mesh.uv_meters
    n_s = len(samples)
    for idx, (wx, wz, gy, _, _) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl  # tangent along hedge
        nx, nz = -uz, ux           # lateral normal

        h_var = 1.0
        if is_wild:
            h_var = 0.78 + 0.42 * (0.5 + 0.5 * math.sin(idx * 0.62 + seed * 0.3)) + rng.uniform(-0.08, 0.10)
        h_cur = height * max(0.55, h_var)
        w_cur = width * (1.08 if is_wild else 1.0)

        # Exterior perimeter cards: left side (2 rows), right side (2 rows), top crown (3 columns)
        # Each station emits ~7-9 overlapping 3D-angled quads so silhouette is fully organic & rounded
        card_sz = 0.48 if not is_wild else 0.56

        def emit_card(px, py, pz, yaw_rad, tilt_rad, size):
            cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
            ct, st = math.cos(tilt_rad), math.sin(tilt_rad)
            # Card plane normal roughly radial/outward, tilted organically
            u_vec = (cy * ct, sy * ct, st)
            v_vec = (-sy, cy, 0.0)
            # Add slight vertical tilt to v_vec
            v_vec = (v_vec[0], v_vec[1] * 0.92, 0.92)
            c_loc = scene.to_local(px, py, pz)
            mat_c = "BotanicalLeafMaskDE" if ((idx + int(yaw_rad * 10)) % 3 != 0) else "BotanicalLeafDarkDE"
            scene.add_foliage_card(c_loc, u_vec, v_vec, size * 0.55, size * 0.52, mat_name=mat_c)

        # Left & right vertical bush sides + upper rounded shoulder
        for side in (-1.0, 1.0):
            for tier in (0.28, 0.66, 0.94):
                lat = side * (0.5 * w_cur * (1.0 - 0.18 * max(0.0, tier - 0.7) / 0.3) + rng.uniform(-0.06, 0.08))
                y_cur = gy + h_cur * tier + rng.uniform(-0.05, 0.06)
                px = wx + nx * lat + ux * rng.uniform(-0.14, 0.14)
                pz = wz + nz * lat + uz * rng.uniform(-0.14, 0.14)
                # Face outward along normal (+side*n) with organic jitter
                out_yaw = math.atan2(-nz * side, nx * side) + rng.uniform(-0.65, 0.65)
                # Wait: card plane normal is cross(u, v) ~ (sin y, -cos y, ...)
                # Simply pick yaw aligned with lateral axis so card faces outward
                yaw_c = math.atan2(-nz * side, nx * side) + rng.uniform(-0.55, 0.55)
                tilt_c = rng.uniform(-0.36, 0.36)
                emit_card(px, y_cur, pz, yaw_c, tilt_c, card_sz * rng.uniform(0.86, 1.12))

        # Top crown cards (slightly domed top for trimmed privet, rolling for wild)
        n_top = 3 if w_cur >= 0.65 else 2
        for kt in range(n_top):
            frac = -0.32 + 0.64 * kt / max(1, n_top - 1)
            lat = frac * w_cur
            dome = -0.14 * (frac * 2.0) ** 2  # gentle crown rounding
            px = wx + nx * lat + ux * rng.uniform(-0.16, 0.16)
            pz = wz + nz * lat + uz * rng.uniform(-0.16, 0.16)
            y_cur = gy + h_cur + dome + rng.uniform(-0.04, 0.06)
            # Top card nearly horizontal (tilted slightly)
            yaw_c = rng.uniform(0, math.tau)
            tilt_c = math.pi * 0.5 + rng.uniform(-0.55, 0.55)
            emit_card(px, y_cur, pz, yaw_c, tilt_c, card_sz * rng.uniform(0.90, 1.15))

        # End caps at both p0 and p1 (ensure clean rounded ends, zero flat cut!)
        if idx in (0, n_s - 1):
            sgn = -1.0 if idx == 0 else 1.0
            for iw in (-0.28, 0.0, 0.28):
                for ih in (0.30, 0.70, 1.0):
                    ex = wx + ux * sgn * rng.uniform(0.02, 0.16) + nx * iw * w_cur
                    ez = wz + uz * sgn * rng.uniform(0.02, 0.16) + nz * iw * w_cur
                    ey = gy + h_cur * ih + rng.uniform(-0.04, 0.05)
                    yaw_c = math.atan2(-uz * sgn, ux * sgn) + rng.uniform(-0.5, 0.5)
                    emit_card(ex, ey, ez, yaw_c, rng.uniform(-0.35, 0.35), card_sz * rng.uniform(0.85, 1.05))


# ==============================================================================
# 3. Streetlamp Row with Global Spatial Dedup
# ==============================================================================

def add_lamp_row(scene, pts_xz, spacing=24.0, style="de_galv_led", min_dedup_m=11.0, height=8.2):
    """
    Place a row of grounded German streetlamps along `pts_xz` with spacing `spacing`,
    using automatic global spatial dedup (`min_dedup_m`, default 11.0 m) so two lamps
    NEVER spawn close together!
    Returns count of newly placed lamps.
    """
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if not pts:
        return 0
    spacing = max(4.0, float(spacing))
    height = float(height)

    # Resample polyline by arc length at `spacing` intervals
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    if total < 1e-3:
        stations = [pts[0]]
    else:
        n_l = max(1, int(math.floor(total / spacing)))
        stations = []
        # Include start & evenly spaced along span
        for k in range(n_l + 1):
            s_t = k * (total / max(1, n_l)) if n_l > 0 else 0.0
            # find segment
            for i in range(len(pts) - 1):
                if cum[i] <= s_t <= cum[i + 1] or i == len(pts) - 2:
                    seg = max(1e-6, cum[i + 1] - cum[i])
                    t = max(0.0, min(1.0, (s_t - cum[i]) / seg))
                    wx = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
                    wz = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
                    stations.append((wx, wz))
                    break

    placed = 0
    for (wx0, wz0) in stations:
        wx, wz = _nudge_off_asphalt_xy(scene, wx0, wz0)
        if not scene.register_lamp(wx, wz, min_dedup_m=min_dedup_m):
            continue
        placed += 1

        gmin = footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=0.55)
        anchor_y = ground_prop_safely(scene.fsb, wx, wz, footprint_r=0.55, embed_m=0.28)
        z_bot = anchor_y - scene.anchor_y
        z_top = (gmin - scene.anchor_y) + height

        c_loc = scene.to_local(wx, anchor_y, wz)
        lx, ly = c_loc[0], c_loc[1]

        # Base plinth collar + tapered/straight galvanized steel post (buried 0.28 m)
        scene.mesh.add_cylinder_world(lx, ly, z_bot, z_bot + 0.55, 0.135, "plinth_dark_de", segs=10, cap_top=True)
        scene.mesh.add_cylinder_world(lx, ly, z_bot + 0.45, z_top, 0.068, "GalvSteelDE", segs=10, cap_top=False)

        if style == "pilzleuchte":
            # Classic German Pilzleuchte (mushroom head umbrella shade + glass diffuser)
            z_head = z_top
            scene.mesh.add_cylinder_world(lx, ly, z_head - 0.05, z_head + 0.18, 0.32, "plinth_dark_de", segs=16, cap_top=True)
            scene.mesh.add_cylinder_world(lx, ly, z_head - 0.26, z_head - 0.05, 0.24, "SpandrelPanelDE", segs=16, cap_top=False)
            scene.mesh.add_cylinder_world(lx, ly, z_head + 0.18, z_head + 0.32, 0.14, "GalvSteelDE", segs=12, cap_top=True)
        else:
            # Modern German galvanized LED mast with outward arm & compact luminaire head
            arm_len = 1.55
            # Choose arm direction outward away from road center if on road edge; default +X
            ax_w, az_w = 1.0, 0.0
            # Check if nudged; pick direction away from asphalt if arm tip would hit asphalt? Keep above 6m anyway
            arm_end_w = (wx + ax_w * arm_len, gmin + height + 0.12, wz + az_w * arm_len)
            arm_end_l = scene.to_local(*arm_end_w)
            # Arm horizontal tube (approx as box/cylinders along X)
            scene.mesh.add_cylinder_world(lx, ly, z_top - 0.06, z_top + 0.04, 0.048, "GalvSteelDE", segs=8, cap_top=False)
            # Build horizontal arm box using oriented box helper along local X
            _add_oriented_box_world(
                scene, wx, wz, scene.anchor_y, 0.0,
                arm_len * 0.5, 0.0, (gmin - scene.anchor_y) + height + 0.04, (gmin - scene.anchor_y) + height + 0.12,
                arm_len, 0.08, "GalvSteelDE",
            )
            # Luminaire head at arm tip
            _add_oriented_box_world(
                scene, wx, wz, scene.anchor_y, 0.0,
                arm_len + 0.16, 0.0, (gmin - scene.anchor_y) + height + 0.01, (gmin - scene.anchor_y) + height + 0.12,
                0.62, 0.26, "plinth_dark_de",
            )
            # Underside diffuser lens
            _add_oriented_box_world(
                scene, wx, wz, scene.anchor_y, 0.0,
                arm_len + 0.16, 0.0, (gmin - scene.anchor_y) + height - 0.02, (gmin - scene.anchor_y) + height + 0.015,
                0.46, 0.20, "SpandrelPanelDE",
            )

        scene.prop_anchors.append({
            "kind": "lamp",
            "pos_xz": (round(wx, 2), round(wz, 2)),
            "min_ground_y": round(gmin, 3),
            "anchor_y": round(anchor_y, 3),
            "bottom_y": round(anchor_y, 3),
            "embed_m": 0.28,
        })
    return placed


# ==============================================================================
# 4. German StVO Traffic Sign
# ==============================================================================

STVO_ATLAS_UV = {
    # (u0, v0, u1, v1) in bottom-up UV space (matching 4x2 1024x512 RGBA atlas)
    "Z205": (0.00, 0.50, 0.25, 1.00),
    "Z215": (0.25, 0.50, 0.50, 1.00),
    "Z274-30": (0.50, 0.50, 0.75, 1.00),
    "Z283": (0.75, 0.50, 1.00, 1.00),
    "Z350": (0.00, 0.00, 0.25, 0.50),
    "H": (0.25, 0.00, 0.50, 0.50),
    "Z101": (0.50, 0.00, 0.75, 0.50),
    "Z286": (0.75, 0.00, 1.00, 0.50),
}


def add_stvo_sign(scene, pos_xz, yaw, code="Z205", height=2.2):
    """
    Add a real-proportion German StVO traffic sign on a grounded galvanized steel post
    with dark metallic backing plate and crisp PIL atlas face.

    `yaw`: facing direction in degrees (Blender Z-up convention; 0 = facing +X East).
    """
    wx, wz = _nudge_off_asphalt_xy(scene, float(pos_xz[0]), float(pos_xz[1]))
    height = float(height)
    gmin = footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=0.45)
    anchor_y = ground_prop_safely(scene.fsb, wx, wz, footprint_r=0.45, embed_m=0.24)
    z_bot = anchor_y - scene.anchor_y
    z_g = gmin - scene.anchor_y

    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]

    # Galvanized steel post with buried skirt and rounded cap
    pole_top = height + 0.08
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_g + pole_top, 0.032, "GalvSteelDE", segs=10, cap_top=True)

    # Plate dimensions by sign type
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code in ("Z350",):
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66

    uv_rect = STVO_ATLAS_UV.get(code)
    if uv_rect is None:
        raise ValueError(f"Unknown StVO sign code: {code}")

    # Sign plate center (front face 2.2 cm in front of pole along facing normal)
    plate_cy = height - 0.40  # local Z (relative to gmin)
    plate_cz = z_g + plate_cy
    rad = math.radians(float(yaw))
    # Facing direction in Blender local coords: X = cos(yaw), Y = sin(yaw)
    fx, fy = math.cos(rad), math.sin(rad)
    # Tangential right vector (local): (sin yaw, -cos yaw) so looking along -facing, right is +tangent
    rx, ry = fy, -fx

    front_d = 0.025
    back_d = 0.008
    hw_f, hh_f = pw * 0.5, ph * 0.5
    u0, v0, u1, v1 = uv_rect

    # Front sign face (faces +facing = (fx, fy))
    p_f = [
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz + hh_f),
    ]
    # Front UV orientation: at p0 (bottom-left when viewed from front): u0,v0; p1 bottom-right: u1,v0; p2 top-right: u1,v1; p3 top-left: u0,v1
    # Check normal of (p0,p1,p2,p3): (p1-p0) along +r = (fy, -fx), (p3-p0) along +Z. cross(r, Z) = (fy*1, -fx*1, 0) = +(fx, fy) = front!
    # Wait cross((rx,ry,0), (0,0,1)) = (ry*1 - 0, 0 - rx*1, 0) = (ry, -rx, 0) = (-fx, -fy) -> inward!
    # So reverse order for front face to get outward normal +(fx, fy): (p0, p3, p2, p1) or pass pts reversed.
    f_idxs = [scene.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    f_uvs = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
    scene.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=f_uvs, smooth=False)

    # Dark metallic back face (offset by plate thickness + faces -facing = (-fx, -fy))
    p_b = [
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz + hh_f),
    ]
    b_idxs = [scene.mesh.add_vert(*p) for p in p_b]
    scene.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

    # Thin metallic rim connecting front and back
    for a_f, b_f, a_b, b_b in (
        (p_f[0], p_f[1], p_b[0], p_b[1]),
        (p_f[1], p_f[2], p_b[1], p_b[2]),
        (p_f[2], p_f[3], p_b[2], p_b[3]),
        (p_f[3], p_f[0], p_b[3], p_b[0]),
    ):
        scene.mesh.add_face(
            [scene.mesh.add_vert(*p) for p in (a_b, b_b, b_f, a_f)], "SignBackDE", smooth=False
        )
        # Double stitch ensures visible rim from any edge angle
        scene.mesh.add_face(
            [scene.mesh.add_vert(*p) for p in (a_f, b_f, b_b, a_b)], "SignBackDE", smooth=False
        )

    # Two stainless steel mounting clamps connecting plate back to pole
    for dz in (-0.16, 0.16):
        _add_oriented_box_world(scene, wx, wz, anchor_y, 0.0, 0.0, 0.0, plate_cz + dz - 0.02, plate_cz + dz + 0.02, 0.07, 0.07, "GalvSteelDE")

    scene.prop_anchors.append({
        "kind": f"stvo_{code}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.24,
    })
    return {"anchor_y": anchor_y, "min_ground_y": gmin}


# ==============================================================================
# 5. Sculpted Parked German Vehicle
# ==============================================================================

def add_parked_car(scene, pos_xz, yaw, style="sedan", color=(192, 195, 198), base_y_override=None):
    """
    Build a clean sculpted multi-part realistic German passenger vehicle (~4.4-4.9 m)
    integrated into the scene mesh:
      - Smooth lofted body shell with curved hood, sculpted shoulders & bumpers
      - Separate inset cabin greenhouse glass + real A/B/C pillars & side mirrors
      - 4 recessed wheel arches with 3D cylindrical tires & alloy rims seated FLUSH
        on the ground (ZERO origami boxes, ZERO wheel sink, ZERO levitation!)
    """
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    style = str(style).lower()

    if style == "van":
        L, W, H = 4.95, 1.92, 1.96
        wheel_r, wheel_w = 0.34, 0.22
        wheel_x_front, wheel_x_rear = 1.52, -1.52
        wheel_y = W * 0.5 - 0.10
        belt_z = 0.96
        # Van body sections (lx, [(ly, lz), ...]) - boxy but curved Transporter/Touran profile
        def ring(hw_b, hw_m, hw_t, z_bot, z_mid, z_top):
            return [
                (-hw_b, z_bot), (-hw_m, z_mid), (-hw_t, z_top),
                (0.0, z_top + 0.05),
                (hw_t, z_top), (hw_m, z_mid), (hw_b, z_bot),
            ]
        body_secs = [
            (-2.46, ring(0.76, 0.86, 0.72, 0.32, 1.02, 1.68)),
            (-2.28, ring(0.86, 0.93, 0.80, 0.26, 1.06, 1.90)),
            (-0.85, ring(0.90, 0.95, 0.82, 0.24, 1.08, 1.94)),
            (0.55,  ring(0.90, 0.95, 0.82, 0.24, 1.08, 1.94)),
            (1.20,  ring(0.89, 0.94, 0.80, 0.24, 1.05, 1.90)),
            (2.05,  ring(0.85, 0.90, 0.78, 0.26, 0.92, 1.18)),
            (2.42,  ring(0.76, 0.82, 0.70, 0.30, 0.72, 0.96)),
        ]
        glass_secs = [
            (-2.02, [(-0.70, 1.22), (0.70, 1.22), (0.72, 1.72), (-0.72, 1.72)]),
            (-0.85, [(-0.74, 1.22), (0.74, 1.22), (0.74, 1.78), (-0.74, 1.78)]),
            (0.55,  [(-0.74, 1.22), (0.74, 1.22), (0.74, 1.78), (-0.74, 1.78)]),
            (1.16,  [(-0.72, 1.20), (0.72, 1.20), (0.68, 1.32), (-0.68, 1.32)]),
        ]
    elif style == "wagon":
        L, W, H = 4.62, 1.80, 1.49
        wheel_r, wheel_w = 0.32, 0.21
        wheel_x_front, wheel_x_rear = 1.38, -1.32
        wheel_y = W * 0.5 - 0.09
        belt_z = 0.90
        def ring(hw_b, hw_m, hw_t, z_bot, z_mid, z_top):
            return [
                (-hw_b, z_bot), (-hw_m, z_mid), (-hw_t, z_top),
                (0.0, z_top + 0.04),
                (hw_t, z_top), (hw_m, z_mid), (hw_b, z_bot),
            ]
        body_secs = [
            (-2.30, ring(0.70, 0.80, 0.68, 0.26, 0.74, 0.96)),
            (-2.08, ring(0.80, 0.86, 0.74, 0.22, 0.78, 1.04)),
            (-1.18, ring(0.84, 0.89, 0.74, 0.21, 0.80, 1.40)),
            (-0.20, ring(0.84, 0.90, 0.74, 0.21, 0.82, 1.46)),
            (0.58,  ring(0.84, 0.90, 0.74, 0.21, 0.82, 1.44)),
            (1.12,  ring(0.83, 0.88, 0.76, 0.21, 0.78, 0.94)),
            (1.92,  ring(0.80, 0.85, 0.74, 0.22, 0.72, 0.84)),
            (2.30,  ring(0.68, 0.76, 0.66, 0.26, 0.60, 0.74)),
        ]
        glass_secs = [
            (-1.78, ring(0.69, 0.72, 0.64, 0.96, 1.06, 1.34)),
            (-0.25, ring(0.72, 0.74, 0.64, 0.94, 1.12, 1.40)),
            (0.55,  ring(0.72, 0.74, 0.63, 0.94, 1.10, 1.38)),
            (1.05,  ring(0.71, 0.73, 0.65, 0.92, 0.98, 1.04)),
        ]
    else:
        # German compact sedan (Golf/3er proportions)
        L, W, H = 4.46, 1.78, 1.45
        wheel_r, wheel_w = 0.31, 0.21
        wheel_x_front, wheel_x_rear = 1.34, -1.28
        wheel_y = W * 0.5 - 0.09
        belt_z = 0.88
        def ring(hw_b, hw_m, hw_t, z_bot, z_mid, z_top):
            return [
                (-hw_b, z_bot), (-hw_m, z_mid), (-hw_t, z_top),
                (0.0, z_top + 0.04),
                (hw_t, z_top), (hw_m, z_mid), (hw_b, z_bot),
            ]
        body_secs = [
            (-2.22, ring(0.68, 0.78, 0.66, 0.26, 0.72, 0.94)),
            (-1.98, ring(0.79, 0.86, 0.73, 0.22, 0.78, 1.02)),
            (-1.28, ring(0.83, 0.88, 0.73, 0.21, 0.82, 1.34)),
            (-0.35, ring(0.83, 0.89, 0.72, 0.21, 0.84, 1.43)),
            (0.42,  ring(0.83, 0.89, 0.72, 0.21, 0.84, 1.42)),
            (0.98,  ring(0.82, 0.88, 0.75, 0.21, 0.78, 0.92)),
            (1.86,  ring(0.79, 0.84, 0.73, 0.22, 0.70, 0.82)),
            (2.22,  ring(0.67, 0.75, 0.65, 0.26, 0.58, 0.72)),
        ]
        glass_secs = [
            (-1.62, ring(0.66, 0.69, 0.61, 0.94, 1.04, 1.28)),
            (-0.35, ring(0.70, 0.72, 0.62, 0.92, 1.10, 1.38)),
            (0.38,  ring(0.70, 0.72, 0.61, 0.92, 1.08, 1.36)),
            (0.90,  ring(0.69, 0.71, 0.63, 0.90, 0.96, 1.02)),
        ]

    # Ground Y: flush on override or lowest ground under car footprint
    if base_y_override is not None:
        y_ground = float(base_y_override) + 0.002
    else:
        gmin = footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=0.5 * L * 0.75)
        y_ground = gmin + 0.004

    # Material registrations (solid metallic car paint + tire/rim/window)
    paint_rgb = tuple(float(c) / 255.0 for c in color[:3])
    paint_name = scene.mat_bank.register_car_paint(paint_rgb)
    scene.mat_bank.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), roughness=0.84, metallic=0.0)
    scene.mat_bank.register_solid_mat("CarRimDE", (0.70, 0.72, 0.75), roughness=0.28, metallic=0.82)

    # 1) Sculpted body loft (smooth normals, bottom sits >= 0.21 m clearance above wheel centers)
    _add_loft_world(scene, wx, wz, y_ground, yaw, body_secs, paint_name, smooth=True, close_ends=True)

    # 2) Slightly inset greenhouse glass loft (cabin windows)
    _add_loft_world(scene, wx, wz, y_ground, yaw, glass_secs, "THA7WindowAtlasDE", smooth=True, close_ends=True)

    # 3) Real A/B/C pillars & roof rails (body color strips separating windows cleanly)
    hw_win = W * 0.5 - 0.085
    z_belt = belt_z
    z_roof = H - 0.09 if style != "van" else H - 0.06
    if style == "sedan":
        pillar_xs = [(-1.48, -1.38), (-0.34, -0.24), (0.38, 0.48)]
        roof_x0, roof_x1 = -1.22, 0.46
    elif style == "wagon":
        pillar_xs = [(-1.80, -1.70), (-0.45, -0.35), (0.55, 0.65)]
        roof_x0, roof_x1 = -1.85, 0.60
    else:
        pillar_xs = [(-2.02, -1.92), (-0.25, -0.15), (0.56, 0.66)]
        roof_x0, roof_x1 = -2.02, 0.62

    for px0, px1 in pillar_xs:
        for side in (-1.0, 1.0):
            _add_oriented_box_world(
                scene, wx, wz, y_ground, yaw,
                0.5 * (px0 + px1), side * (hw_win - 0.02),
                z_belt, z_roof, px1 - px0, 0.055, paint_name,
            )
    # Roof rail strips along top edges of cabin
    for side in (-1.0, 1.0):
        _add_oriented_box_world(
            scene, wx, wz, y_ground, yaw,
            0.5 * (roof_x0 + roof_x1), side * (hw_win - 0.06),
            z_roof - 0.05, z_roof + 0.02, roof_x1 - roof_x0, 0.09, paint_name,
        )

    # 4) Side mirrors
    mirror_x = 0.68 if style == "sedan" else (0.72 if style == "wagon" else 1.08)
    for side in (-1.0, 1.0):
        _add_oriented_box_world(
            scene, wx, wz, y_ground, yaw,
            mirror_x, side * (W * 0.5 + 0.06),
            z_belt + 0.08, z_belt + 0.19, 0.14, 0.18, paint_name,
        )

    # 5) Front grille, headlights & rear bumper trim
    front_x = L * 0.5 - 0.06
    rear_x = -L * 0.5 + 0.06
    # Grille strip
    _add_oriented_box_world(scene, wx, wz, y_ground, yaw, front_x - 0.01, 0.0, 0.42, 0.62, 0.06, W * 0.48, "plinth_dark_de")
    # Headlights
    for side in (-1.0, 1.0):
        _add_oriented_box_world(scene, wx, wz, y_ground, yaw, front_x - 0.02, side * (W * 0.33), 0.52, 0.66, 0.07, 0.32, "GalvSteelDE")
        # Red taillights
        _add_oriented_box_world(scene, wx, wz, y_ground, yaw, rear_x + 0.02, side * (W * 0.32), 0.64, 0.80, 0.06, 0.34, "RedSteelDE")
    # Rear & front dark bumper valance
    _add_oriented_box_world(scene, wx, wz, y_ground, yaw, front_x - 0.02, 0.0, 0.26, 0.38, 0.08, W * 0.72, "plinth_dark_de")
    _add_oriented_box_world(scene, wx, wz, y_ground, yaw, rear_x + 0.02, 0.0, 0.26, 0.38, 0.08, W * 0.72, "plinth_dark_de")

    # 6) 4 Sculpted wheels + rims seated FLUSH on ground (bottom = y_ground + 0.000)
    z_wheel = wheel_r  # center height = radius -> bottom at 0.000 exactly!
    for wlx in (wheel_x_front, wheel_x_rear):
        for side in (-1.0, 1.0):
            _add_wheel(
                scene, wx, wz, y_ground, yaw,
                wlx, side * wheel_y, z_wheel,
                wheel_r, wheel_w,
            )

    # Telemetry for wheel_sink verification
    scene.prop_anchors.append({
        "kind": f"car_{style}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(y_ground, 3),
        "anchor_y": round(y_ground, 3),
        "bottom_y": round(y_ground, 3),
        "embed_m": 0.0,
        "overridden_base": base_y_override is not None,
    })
    scene.register_collision_box(
        f"{scene.name}_car_{len(scene.collision_boxes) + 1:02d}",
        "vehicle",
        wx, wz, L, W, float(yaw) + 90.0, y_ground, H,
    )
    return {"y_ground": y_ground, "length": L, "width": W, "height": H}


# ==============================================================================
# 6. Native Tree Manifest Registration (0 baked 3D trees in GLB!)
# ==============================================================================

def add_tree(scene, pos_xz, species="linden", scale=0.9, yaw_deg=None, y_offset=-0.06, name=None):
    """
    Register a native `tree_*_lod1.glb` instance in the scene manifest.
    NEVER bakes 3D tree geometry into the exported GLB.
    """
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        wx, wz = _nudge_off_asphalt_xy(scene, wx, wz, max_r=4.0)
    idx = len(scene.tree_instances) + 1
    tid = name or f"{scene.name}_tree_{idx:02d}_{species}"
    # Deterministic yaw if not supplied
    for seed_try in range(360):
        wyaw = float(yaw_deg) if yaw_deg is not None else float((seed_try * 73.0) % 360.0)
        break
    entry = scene.register_tree(
        tree_id=tid, wx=wx, wz=wz, species=species,
        scale=scale, yaw_deg=wyaw, y_offset=y_offset,
    )
    return entry
