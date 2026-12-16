#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Master 3D Sector Builder for Baunatal Red-Zone Z1 (bz_west_ring_parkstadion).
Builds 4 high-precision, 1:1 Street View-accurate DriveSim 3.0.0 GLBs:
  1. bz_z1_parkstadion_tennis.glb     - Parkstadion 400m track, pitch, grandstand, terrace,
                                        4 floodlight masts, South Gatehouse & plaza,
                                        SGT Indoor Tennis Hall + clay courts, Kunstrasen, Jugendzentrum.
  2. bz_z1_eks_schools_south.glb      - Erich-Kaestner-Schule (EKS) + silver EKS pylon + PV arrays +
                                        Kunstrasenplatz, Sporthalle + sloped lawn mound, and ALL 117
                                        FEA West #20-#27 rowhouses, garages & inner courtyards.
  3. bz_z1_genohotel_west_houses.glb  - GenoHotel Baunatal (curved rotunda + 2-story SW glass pavilion +
                                        privet hedges) and ALL 150 Glatzer Str / Kieler Str / North
                                        Altenritter houses & garages.
  4. bz_z1_streetscape_roundabouts.glb- NW VW-Beetle Roundabout (portal + 3 Beetle sculptures),
                                        NE Stone-Wall Roundabout, Altenritter West footbridge,
                                        W-beam guardrails + blue Bauna bridge rails + Leitpfosten,
                                        8 terraced fan parking islands + EV chargers, 4-way junction,
                                        ~2.2m ivy concrete/timber noise barrier wall, EKS bus-bay
                                        picket guardrails, and FEA parking bays.

Emits world collision boxes via redzone_common.export_collision_boxes("Z1", boxes).
Strictly 0 Cyrillic, 0 baked 3D trees, 0 Draco/WebP/SOF2, 0 live road covering.
"""

import json
import math
import os
import random
import sys
import numpy as np

import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"

for _p in (SHARED_DIR, V300_DIR, REDZONE_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import tha7_window_kit as twk
import baunatal_core_fsb_utils as fsu
import redzone_common as rc
import z1_builder_lib as zb
from gen_z1_textures import Z1_SIGN_UVS

UP = zb.UP
DATA_JSON = os.path.join(BASE_DIR, "z1_data.json")
ROI_Z1 = (-470.0, 165.0, -830.0, -100.0)


def _add_picket_fence(ab, ts, p_list_xz, h, mat_post, mat_rail, post_step=2.2, picket_step=0.22):
    """Galvanized vertical-picket pedestrian guardrail / fence following terrain."""
    for i in range(len(p_list_xz) - 1):
        x0, z0 = p_list_xz[i]
        x1, z1 = p_list_xz[i + 1]
        seg_l = math.hypot(x1 - x0, z1 - z0)
        if seg_l < 0.25:
            continue
        dx, dz = (x1 - x0) / seg_l, (z1 - z0) / seg_l
        u = Vector((dx, -dz, 0.0)).normalized()
        n = u.cross(UP).normalized()
        n_posts = max(1, int(round(seg_l / post_step)))
        for k in range(n_posts + 1):
            t = k / n_posts
            wx = x0 + (x1 - x0) * t
            wz = z0 + (z1 - z0) * t
            base = zb.world_to_local(ts, wx, wz, dz=-0.12, mode="max_ground")
            ab.add_obox(base, u, n, -0.03, 0.03, -0.03, 0.03, 0.0, h + 0.12, mat_post, uv=1.0)
        # Top & bottom horizontal rails
        b0 = zb.world_to_local(ts, x0, z0, dz=0.0, mode="max_ground")
        b1 = zb.world_to_local(ts, x1, z1, dz=0.0, mode="max_ground")
        for rz in (0.14, h - 0.04):
            ab.add_quad(
                b0 + UP * (rz - 0.025) + n * 0.02, b1 + UP * (rz - 0.025) + n * 0.02,
                b1 + UP * (rz + 0.025) + n * 0.02, b0 + UP * (rz + 0.025) + n * 0.02,
                [(0, 0), (seg_l, 0), (seg_l, 0.1), (0, 0.1)], mat_rail,
            )
            ab.add_quad(
                b1 + UP * (rz - 0.025) - n * 0.02, b0 + UP * (rz - 0.025) - n * 0.02,
                b0 + UP * (rz + 0.025) - n * 0.02, b1 + UP * (rz + 0.025) - n * 0.02,
                [(0, 0), (seg_l, 0), (seg_l, 0.1), (0, 0.1)], mat_rail,
            )
        # Vertical pickets
        n_p = max(2, int(seg_l / picket_step))
        for k in range(1, n_p):
            t = k / n_p
            base = b0.lerp(b1, t)
            ab.add_quad(
                base - u * 0.012 + UP * 0.14 + n * 0.012, base + u * 0.012 + UP * 0.14 + n * 0.012,
                base + u * 0.012 + UP * (h - 0.04) + n * 0.012, base - u * 0.012 + UP * (h - 0.04) + n * 0.012,
                [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], mat_rail,
            )
            ab.add_quad(
                base + u * 0.012 + UP * 0.14 - n * 0.012, base - u * 0.012 + UP * 0.14 - n * 0.012,
                base - u * 0.012 + UP * (h - 0.04) - n * 0.012, base + u * 0.012 + UP * (h - 0.04) - n * 0.012,
                [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], mat_rail,
            )


def _add_terrain_strip(ab, ts, asph, left_pts, right_pts, mat_idx, dz=0.045, uv_scale=4.0, check_asph=True):
    """Terrain-conforming quad strip between left_pts and right_pts (skips any quad touching live asphalt!)."""
    n = min(len(left_pts), len(right_pts))
    acc = 0.0
    for i in range(n - 1):
        lx0, lz0 = left_pts[i]
        lx1, lz1 = left_pts[i + 1]
        rx0, rz0 = right_pts[i]
        rx1, rz1 = right_pts[i + 1]
        if check_asph and asph.quad_hits([(lx0, lz0), (lx1, lz1), (rx1, rz1), (rx0, rz0)], pad_m=0.15):
            continue
        p0 = zb.world_to_local(ts, lx0, lz0, dz=dz, mode="max_ground")
        p1 = zb.world_to_local(ts, lx1, lz1, dz=dz, mode="max_ground")
        p2 = zb.world_to_local(ts, rx1, rz1, dz=dz, mode="max_ground")
        p3 = zb.world_to_local(ts, rx0, rz0, dz=dz, mode="max_ground")
        seg_l = math.hypot(lx1 - lx0, lz1 - lz0)
        seg_w = math.hypot(rx0 - lx0, rz0 - lz0)
        # Ensure +Z upward winding
        if (p1 - p0).cross(p3 - p0).z < 0:
            p0, p1, p2, p3 = p3, p2, p1, p0
        ab.add_quad(
            p0, p1, p2, p3,
            [(acc / uv_scale, 0.0), ((acc + seg_l) / uv_scale, 0.0), ((acc + seg_l) / uv_scale, seg_w / uv_scale), (acc / uv_scale, seg_w / uv_scale)],
            mat_idx,
        )
        acc += seg_l


def _add_hedge_box(ab, ts, asph, cx, cz, L, W, yaw_rad, h, mat_hedge, boxes=None, cid=None):
    """Low clipped privet hedge block seated flush on terrain (0 trees!)."""
    if asph.hits(cx, cz, pad_m=0.4):
        return
    u, n = zb.yaw_axes(yaw_rad)
    y_min, y_max = zb.min_corner_y(ts, cx, cz, L, W, yaw_rad)
    c = Vector((cx - ts.anc_wx, -(cz - ts.anc_wz), 0.0))
    ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, y_min - ts.anc_y - 0.35, y_max - ts.anc_y + h, mat_hedge, uv=1.6)
    if boxes is not None and cid:
        zb.record_collision(boxes, cid, "hedge", cx, cz, L, W, yaw_rad, y_min, h)


def _add_sign_post(ab, ts, asph, wx, wz, face_yaw_rad, sign_key, w, h, M, pole_h=2.55):
    """Galvanized German road sign pole with crisp double-sided sign plate (0 asphalt overlap!)."""
    if asph.hits(wx, wz, pad_m=0.25):
        return
    base = zb.world_to_local(ts, wx, wz, dz=-0.15, mode="max_ground")
    ab.add_cylinder(base, 0.036, 0.036, pole_h + 0.15, 8, M["GALV_STEEL"], cap_top=True, smooth=False)
    u, n = zb.yaw_axes(face_yaw_rad)
    sc = base + UP * (pole_h - 0.5 * h + 0.05) + n * 0.045
    ab.add_sign_plate(sc, u, n, w, h, Z1_SIGN_UVS[sign_key], M["SIGN_ATLAS"], M["GALV_STEEL"])


def _add_leitpfosten(ab, ts, asph, wx, wz, face_yaw_rad, M):
    """Authentic German white/black roadside delineator post (Leitpfosten Z620)."""
    if asph.hits(wx, wz, pad_m=0.25):
        return
    base = zb.world_to_local(ts, wx, wz, dz=-0.10, mode="max_ground")
    u, n = zb.yaw_axes(face_yaw_rad)
    ab.add_obox(base, u, n, -0.055, 0.055, -0.025, 0.025, 0.0, 0.62, M["WHITE_FASCIA"], uv=1.0)
    ab.add_obox(base, u, n, -0.057, 0.057, -0.027, 0.027, 0.62, 0.84, M["CHARCOAL_CLAD"], uv=1.0)
    ab.add_obox(base, u, n, -0.055, 0.055, -0.025, 0.025, 0.84, 1.04, M["WHITE_FASCIA"], uv=1.0)


# ==============================================================================
# SECTOR 1: PARKSTADION + SGT TENNIS HALL + SOUTH GATEHOUSE + JUGENDZENTRUM
# ==============================================================================
def build_sector_1_parkstadion(sec, asph, boxes):
    print("\n=== BUILDING SECTOR 1: bz_z1_parkstadion_tennis ===")
    zb.clear_scene()
    anc_x, anc_z = float(sec["anchor"][0]), float(sec["anchor"][1])
    ts = fsu.FSBSurfaceSampler(rc.ZONES["Z1"]["tiles"], anc_x, anc_z, roi=ROI_Z1)
    mats, M = zb.create_z1_materials()
    ab = zb.ArchBuilder()

    # 1. Parkstadion 400m Red Tartan Track + Green Football Pitch
    # Exact aerial center: (-61.5, -475.5), N-S axis
    pcx, pcz = -61.5, -475.5
    # Determine flat stadium bowl height safely above local ground
    sample_ys = [ts.hgt_at(pcx + dx, pcz + dz) for dx in (-45, 0, 45) for dz in (-80, 0, 80)]
    y_bowl = max(np.percentile(sample_ys, 70), ts.hgt_at(pcx, pcz)) + 0.14
    z_bowl = y_bowl - ts.anc_y
    st_len = 84.4
    r_in = 36.4
    r_out = 46.8
    r_berm = 53.5

    def oval_ring(r, n_arc=20):
        pts = []
        # North semicircle (wz = pcz - st_len/2 - r*sin(a), a in 0..pi)
        for i in range(n_arc + 1):
            a = math.pi * i / n_arc
            pts.append((pcx + r * math.cos(a), pcz - 0.5 * st_len - r * math.sin(a)))
        # South semicircle (wz = pcz + st_len/2 + r*sin(a), a in pi..2pi)
        for i in range(n_arc + 1):
            a = math.pi + math.pi * i / n_arc
            pts.append((pcx + r * math.cos(a), pcz + 0.5 * st_len - r * math.sin(a)))
        return pts

    rin_pts = oval_ring(r_in, 18)
    rout_pts = oval_ring(r_out, 18)
    rberm_pts = oval_ring(r_berm, 18)

    # Outer sloped grass skirt down into terrain so zero floating edges!
    n_o = len(rout_pts)
    for i in range(n_o):
        j = (i + 1) % n_o
        p0 = Vector((rout_pts[i][0] - anc_x, -(rout_pts[i][1] - anc_z), z_bowl))
        p1 = Vector((rout_pts[j][0] - anc_x, -(rout_pts[j][1] - anc_z), z_bowl))
        b1 = Vector((rberm_pts[j][0] - anc_x, -(rberm_pts[j][1] - anc_z), ts.hgt_at(*rberm_pts[j]) - ts.anc_y - 1.2))
        b0 = Vector((rberm_pts[i][0] - anc_x, -(rberm_pts[i][1] - anc_z), ts.hgt_at(*rberm_pts[i]) - ts.anc_y - 1.2))
        ab.add_quad(p0, b0, b1, p1, [(0, 0), (1, 0), (1, 1), (0, 1)], M["LAWN_GREEN"])

    # 8-lane Red Tartan Running Track (400m oval!)
    acc = 0.0
    for i in range(n_o):
        j = (i + 1) % n_o
        seg = math.hypot(rout_pts[j][0] - rout_pts[i][0], rout_pts[j][1] - rout_pts[i][1])
        q0 = Vector((rin_pts[i][0] - anc_x, -(rin_pts[i][1] - anc_z), z_bowl + 0.03))
        q1 = Vector((rout_pts[i][0] - anc_x, -(rout_pts[i][1] - anc_z), z_bowl + 0.03))
        q2 = Vector((rout_pts[j][0] - anc_x, -(rout_pts[j][1] - anc_z), z_bowl + 0.03))
        q3 = Vector((rin_pts[j][0] - anc_x, -(rin_pts[j][1] - anc_z), z_bowl + 0.03))
        # Ensure +Z normal
        if (q1 - q0).cross(q3 - q0).z < 0:
            q0, q1, q2, q3 = q3, q2, q1, q0
        ab.add_quad(q0, q1, q2, q3, [(0.0, acc / 14.0), (1.0, acc / 14.0), (1.0, (acc + seg) / 14.0), (0.0, (acc + seg) / 14.0)], M["TARTAN_TRACK"])
        acc += seg

    # Inner mowed green stadium turf oval + crisp white football pitch markings!
    c_oval = Vector((pcx - anc_x, -(pcz - anc_z), z_bowl + 0.02))
    for i in range(n_o):
        j = (i + 1) % n_o
        v1 = Vector((rin_pts[i][0] - anc_x, -(rin_pts[i][1] - anc_z), z_bowl + 0.02))
        v2 = Vector((rin_pts[j][0] - anc_x, -(rin_pts[j][1] - anc_z), z_bowl + 0.02))
        if (v1 - c_oval).cross(v2 - c_oval).z < 0:
            v1, v2 = v2, v1
        ab.add_tri(
            c_oval, v1, v2,
            [(0.5, 0.5), (0.5 + (v1.x - c_oval.x) / 36.0, 0.5 + (v1.y - c_oval.y) / 36.0), (0.5 + (v2.x - c_oval.x) / 36.0, 0.5 + (v2.y - c_oval.y) / 36.0)],
            M["TURF_PITCH"],
        )

    # Football pitch lines (104m x 66m) + 2 goals
    pw_h, pl_h = 33.0, 52.0
    z_ln = z_bowl + 0.055
    u_x, u_y = Vector((1, 0, 0)), Vector((0, 1, 0))

    def add_pitch_line(x0, z0, x1, z1, th=0.18):
        p0 = Vector((x0 - anc_x, -(z0 - anc_z), z_ln))
        p1 = Vector((x1 - anc_x, -(z1 - anc_z), z_ln))
        d = (p1 - p0)
        if d.length < 1e-4:
            return
        d.normalize()
        perp = Vector((-d.y, d.x, 0.0)) * (0.5 * th)
        ab.add_quad(p0 - perp, p1 - perp, p1 + perp, p0 + perp, [(0, 0), (1, 0), (1, 1), (0, 1)], M["STRIPE_WHITE"])

    add_pitch_line(pcx - pw_h, pcz - pl_h, pcx + pw_h, pcz - pl_h)
    add_pitch_line(pcx - pw_h, pcz + pl_h, pcx + pw_h, pcz + pl_h)
    add_pitch_line(pcx - pw_h, pcz - pl_h, pcx - pw_h, pcz + pl_h)
    add_pitch_line(pcx + pw_h, pcz - pl_h, pcx + pw_h, pcz + pl_h)
    add_pitch_line(pcx - pw_h, pcz, pcx + pw_h, pcz)
    # Penalty boxes & goal frames
    for sgn in (-1.0, 1.0):
        gz = pcz + sgn * pl_h
        gz_pen = pcz + sgn * (pl_h - 16.5)
        add_pitch_line(pcx - 20.1, gz_pen, pcx + 20.1, gz_pen)
        add_pitch_line(pcx - 20.1, gz, pcx - 20.1, gz_pen)
        add_pitch_line(pcx + 20.1, gz, pcx + 20.1, gz_pen)
        # Goal frame (7.32m wide x 2.44m tall)
        gc = Vector((pcx - anc_x, -(gz - anc_z), z_bowl + 0.04))
        ab.add_obox(gc, u_x, u_y, -3.72, -3.60, -0.06, 0.06, 0.0, 2.44, M["WHITE_FASCIA"], uv=1.0)
        ab.add_obox(gc, u_x, u_y, 3.60, 3.72, -0.06, 0.06, 0.0, 2.44, M["WHITE_FASCIA"], uv=1.0)
        ab.add_obox(gc, u_x, u_y, -3.72, 3.72, -0.06, 0.06, 2.38, 2.50, M["WHITE_FASCIA"], uv=1.0)
    # Center circle
    for k in range(24):
        a0 = 2.0 * math.pi * k / 24
        a1 = 2.0 * math.pi * (k + 1) / 24
        add_pitch_line(pcx + 9.15 * math.cos(a0), pcz + 9.15 * math.sin(a0), pcx + 9.15 * math.cos(a1), pcz + 9.15 * math.sin(a1))

    # 2. Covered West Grandstand (Haupttribuene, x=[-143..-115], z=[-520..-426], facing East +X!)
    gs_cx, gs_cz = -129.0, -473.0
    gs_L, gs_W = 94.0, 22.0
    gs_yaw = math.pi * 0.5  # u points south (+Z world -> -Y blender), n = u x UP points EAST (+X)!
    gs_u, gs_n = zb.yaw_axes(gs_yaw)
    # Verify gs_n points East (+X)
    if gs_n.x < 0:
        gs_u, gs_n = -gs_u, -gs_n
    gs_ymin, gs_ymax = zb.min_corner_y(ts, gs_cx, gs_cz, gs_W, gs_L, 0.0)
    gs_c = Vector((gs_cx - anc_x, -(gs_cz - anc_z), 0.0))
    gs_z0 = min(gs_ymin, y_bowl) - ts.anc_y - 1.85
    gs_zg = y_bowl - ts.anc_y

    # Concrete rear concourse podium (rear 9m of grandstand)
    ab.add_obox(gs_c, gs_u, gs_n, -47.0, 47.0, -11.0, -2.0, gs_z0, gs_zg + 7.4, M["CONC_LIGHT"], uv=4.0)
    # Front base apron wall
    ab.add_obox(gs_c, gs_u, gs_n, -47.0, 47.0, -2.0, 11.0, gs_z0, gs_zg + 1.4, M["CONC_DARK"], uv=4.0)
    # 10 stepped concrete seating tiers with vibrant Parkstadion orange seat bands!
    for tier in range(10):
        ty0 = 10.6 - (tier + 1) * 1.15
        ty1 = 10.6 - tier * 1.15
        tz_top = gs_zg + 1.4 + (tier + 1) * 0.54
        ab.add_obox(gs_c, gs_u, gs_n, -46.2, 46.2, ty0, ty1, gs_zg + 1.2, tz_top, M["CONC_LIGHT"], uv=3.0)
        seat_m = M["STAD_ORANGE"] if (tier % 3 != 1) else M["CHARCOAL_CLAD"]
        ab.add_obox(gs_c, gs_u, gs_n, -45.5, 45.5, ty0 + 0.15, ty1 - 0.15, tz_top, tz_top + 0.34, seat_m, uv=2.0)

    # Rear VIP / Press glazed box & service doors on West facade (using THA7WindowAtlasDE + SpandrelPanelDE + GarageDoorSteelDE!)
    # Upper east-facing press box above seating
    ab.add_obox(gs_c, gs_u, gs_n, -22.0, 22.0, -10.5, -5.0, gs_zg + 7.4, gs_zg + 10.6, M["CHARCOAL_CLAD"], uv=3.0)
    twk.add_tha7_recessed_window(
        ab, gs_c + gs_n * (-4.98) + UP * (gs_zg + 7.4), gs_u, -20.5, 20.5, 0.55, 2.75,
        M["WIN_THA7"], M["CHARCOAL_CLAD"], M["GALV_STEEL"], seed=701, kind="office", mode="surface",
        spandrel_mat=M["SPANDREL"], frame_mat=M["CHARCOAL_CLAD"], n_bays_x=12,
    )
    # West rear facade windows & service roller doors (GarageDoorSteelDE!)
    west_orig = gs_c - gs_n * 11.02 + UP * gs_zg
    for bi in range(10):
        bx0 = -40.0 + bi * 8.0
        twk.add_tha7_recessed_window(
            ab, west_orig, -gs_u, bx0, bx0 + 5.2, 3.8, 6.2,
            M["WIN_THA7"], M["WHITE_FASCIA"], M["GALV_STEEL"], seed=710 + bi, kind="office", mode="surface",
            spandrel_mat=M["SPANDREL"], frame_mat=M["CHARCOAL_CLAD"], n_bays_x=2,
        )
    # 2 Rear service garage doors + opaque spandrel stairwell panel
    for gd_x in (-32.0, 32.0):
        p0 = west_orig + (-gs_u) * (gd_x - 1.8) + (-gs_n) * 0.03 + UP * 0.05
        p1 = west_orig + (-gs_u) * (gd_x + 1.8) + (-gs_n) * 0.03 + UP * 0.05
        ab.add_quad(p0, p1, p1 + UP * 2.8, p0 + UP * 2.8, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"])
    ab.add_obox(gs_c, gs_u, gs_n, -3.5, 3.5, -11.12, -10.95, gs_zg + 0.5, gs_zg + 7.2, M["SPANDREL"], uv=2.0)

    # Sweeping Cantilevered Grandstand Roof Canopy + Structural Steel Columns + "PARKSTADION BAUNATAL" fascia!
    for col_x in np.linspace(-44.0, 44.0, 11):
        ab.add_obox(gs_c, gs_u, gs_n, col_x - 0.28, col_x + 0.28, -10.2, -9.4, gs_zg + 7.2, gs_zg + 12.2, M["GALV_STEEL"], uv=2.0)
        # Diagonal roof cantilever truss beam
        ab.add_obox(gs_c, gs_u, gs_n, col_x - 0.16, col_x + 0.16, -10.5, 11.2, gs_zg + 11.4, gs_zg + 12.0, M["GALV_STEEL"], uv=2.0)
    # Sloped canopy roof deck + fascia
    ab.add_obox(gs_c, gs_u, gs_n, -47.8, 47.8, -11.4, 11.8, gs_zg + 12.0, gs_zg + 12.85, M["CHARCOAL_CLAD"], uv=4.0)
    ab.add_obox(gs_c, gs_u, gs_n, -47.8, 47.8, 11.55, 11.95, gs_zg + 11.8, gs_zg + 12.95, M["STAD_ORANGE"], uv=4.0)
    # Crisp "PARKSTADION BAUNATAL" banner on East & West fascia
    ab.add_sign_plate(gs_c + gs_n * 12.02 + UP * (gs_zg + 12.4), gs_u, gs_n, 16.0, 2.2, Z1_SIGN_UVS["parkstadion_bn"], M["SIGN_ATLAS"], M["WHITE_FASCIA"])
    ab.add_sign_plate(gs_c - gs_n * 11.48 + UP * (gs_zg + 12.4), -gs_u, -gs_n, 16.0, 2.2, Z1_SIGN_UVS["parkstadion_bn"], M["SIGN_ATLAS"], M["WHITE_FASCIA"])
    zb.record_collision(boxes, "parkstadion_west_grandstand", "grandstand", gs_cx, gs_cz, 95.0, 23.0, math.pi * 0.5, gs_ymin, 13.0)

    # 3. Stepped East Concrete Standing Terrace (x=[-13..-1], z=[-522..-428])
    et_cx, et_cz = -7.0, -475.0
    et_c = Vector((et_cx - anc_x, -(et_cz - anc_z), 0.0))
    for tier in range(7):
        tx0 = -5.8 + tier * 1.45
        tx1 = tx0 + 1.45
        tz_top = gs_zg + 0.45 + (tier + 1) * 0.42
        ab.add_obox(et_c, gs_u, gs_n, -46.0, 46.0, tx0, tx1, gs_z0, tz_top, M["CONC_LIGHT"], uv=3.0)
    ab.add_obox(et_c, gs_u, gs_n, -46.2, 46.2, 4.35, 5.2, gs_z0, gs_zg + 4.4, M["CONC_DARK"], uv=3.0)
    zb.record_collision(boxes, "parkstadion_east_terrace", "terrace", et_cx, et_cz, 92.0, 11.0, math.pi * 0.5, y_bowl, 4.5)

    # 4. Four Tall Tapered White Cylindrical Floodlight Masts (36m tall, tilted rectangular lamp banks! step_93_shot_1.png!)
    flood_coords = [
        (-118.0, -552.0, 0.72),
        (-5.5,   -552.0, 2.42),
        (-118.0, -398.0, -0.72),
        (-5.5,   -398.0, -2.42),
    ]
    for fi, (fx, fz, fyaw) in enumerate(flood_coords):
        f_base = zb.world_to_local(ts, fx, fz, dz=-1.4, mode="hgt")
        # Concrete plinth base
        ab.add_cylinder(f_base, 1.05, 0.85, 2.2, 12, M["CONC_DARK"], cap_top=True, smooth=False)
        # Tall tapered white painted cylindrical steel mast (36 m!)
        ab.add_cylinder(f_base + UP * 1.6, 0.58, 0.28, 35.5, 14, M["WHITE_FASCIA"], cap_top=True, smooth=True)
        # Tilted rectangular steel lamp bank frame aimed toward pitch center (-61.5, -475.5)
        to_pitch = Vector((pcx - fx, -(pcz - fz), 0.0)).normalized()
        side_v = UP.cross(to_pitch).normalized()
        tilt_up = (UP * 0.88 + to_pitch * 0.47).normalized()
        head_c = f_base + UP * 37.2 + to_pitch * 0.55
        # Structural steel frame box & metallic lamp reflector matrix (0.0 baked emissive!)
        bw, bh = 3.2, 1.9
        # Rear housing panel
        p0 = head_c - side_v * bw - tilt_up * bh - to_pitch * 0.35
        p1 = head_c + side_v * bw - tilt_up * bh - to_pitch * 0.35
        p2 = head_c + side_v * bw + tilt_up * bh - to_pitch * 0.35
        p3 = head_c - side_v * bw + tilt_up * bh - to_pitch * 0.35
        ab.add_quad(p1, p0, p3, p2, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GALV_STEEL"])
        # Front reflector matrix face
        f0 = head_c - side_v * bw - tilt_up * bh + to_pitch * 0.10
        f1 = head_c + side_v * bw - tilt_up * bh + to_pitch * 0.10
        f2 = head_c + side_v * bw + tilt_up * bh + to_pitch * 0.10
        f3 = head_c - side_v * bw + tilt_up * bh + to_pitch * 0.10
        ab.add_quad(f0, f1, f2, f3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["REFLECTOR_MET"])
        # Top/bottom/side shrouds
        ab.add_quad(p3, p2, f2, f3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GALV_STEEL"])
        ab.add_quad(f0, f1, p1, p0, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GALV_STEEL"])
        ab.add_quad(p0, f0, f3, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GALV_STEEL"])
        ab.add_quad(f1, p1, p2, f2, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GALV_STEEL"])
        zb.record_collision(boxes, f"parkstadion_floodlight_{fi+1}", "floodlight_mast", fx, fz, 2.2, 2.2, 0.0, ts.hgt_at(fx, fz), 38.0)

    # 5. Parkstadion South Gatehouse & Forecourt Plaza (FEA #22, 1:1 step_93_shot_1.png!)
    gh_cx, gh_cz = 19.5, -386.5
    gh_L, gh_W = 24.0, 14.5
    gh_ymin, gh_ymax = zb.min_corner_y(ts, gh_cx, gh_cz, gh_L, gh_W, 0.0)
    gh_c = Vector((gh_cx - anc_x, -(gh_cz - anc_z), 0.0))
    gh_zg = gh_ymax - ts.anc_y
    gh_zsk = gh_ymin - ts.anc_y - 1.85
    u0, n0 = zb.yaw_axes(0.0)  # u0=+X, n0=-Y (south in world!)
    # 1-story warm red-brick gatehouse
    ab.add_obox(gh_c, u0, n0, -12.0, 12.0, -7.25, 7.25, gh_zsk, gh_zg + 3.85, M["RED_BRICK"], uv=3.0)
    # North clubhouse extension wing (x=[18..32], z=[-443..-394])
    cb_c = Vector((25.0 - anc_x, -(-418.0 - anc_z), 0.0))
    cb_ymin, cb_ymax = zb.min_corner_y(ts, 25.0, -418.0, 14.0, 48.0, 0.0)
    ab.add_obox(cb_c, u0, n0, -7.0, 7.0, -24.0, 24.0, cb_ymin - ts.anc_y - 1.85, cb_ymax - ts.anc_y + 4.4, M["RED_BRICK"], uv=3.2)
    ab.add_obox(cb_c, u0, n0, -7.5, 7.5, -24.5, 24.5, cb_ymax - ts.anc_y + 4.4, cb_ymax - ts.anc_y + 5.0, M["WHITE_FASCIA"], uv=2.5)
    # Signature WIDE FLAT WHITE FASCIA OVERHANG ROOF over south gatehouse! (step_93_shot_1.png)
    ab.add_obox(gh_c, u0, n0, -14.2, 13.6, -8.2, 9.6, gh_zg + 3.85, gh_zg + 4.55, M["WHITE_FASCIA"], uv=3.0)
    ab.add_obox(gh_c, u0, n0, -14.0, 13.4, -8.0, 9.4, gh_zg + 4.55, gh_zg + 4.70, M["ROOF_GRAVEL"], uv=4.0)
    # White steel canopy support posts on south facade
    for px in (-13.0, -6.5, 0.0, 6.5, 12.6):
        ab.add_obox(gh_c, u0, n0, px - 0.12, px + 0.12, 8.6, 8.85, gh_zg - 0.2, gh_zg + 3.88, M["WHITE_FASCIA"], uv=1.0)
    # White-framed horizontal windows on south gatehouse facade (THA7WindowAtlasDE!)
    s_orig = gh_c + n0 * 7.26 + UP * gh_zg
    for wx0, wx1 in [(-10.2, -7.0), (-5.2, -1.6), (1.8, 5.6), (7.0, 10.6)]:
        twk.add_tha7_recessed_window(
            ab, s_orig, u0, wx0, wx1, 1.15, 2.75,
            M["WIN_THA7"], M["WHITE_FASCIA"], M["GALV_STEEL"], seed=730 + int(wx0 * 10),
            kind="office", mode="surface", frame_mat=M["WHITE_FASCIA"], n_bays_x=2,
        )
    # Galvanized stadium perimeter turnstile fence extending west of gatehouse (x=[-12..+8], z=-381)
    _add_picket_fence(ab, ts, [(-12.0, -381.0), (7.5, -381.0)], 2.15, M["GALV_STEEL"], M["GALV_STEEL"], post_step=2.5, picket_step=0.20)
    zb.record_collision(boxes, "parkstadion_south_gatehouse", "gatehouse", gh_cx, gh_cz, gh_L, gh_W, 0.0, gh_ymin, 4.8)
    zb.record_collision(boxes, "parkstadion_east_clubhouse", "clubhouse", 25.0, -418.0, 14.0, 48.0, 0.0, cb_ymin, 5.2)

    # South Forecourt Paver Plaza (x=[-10..+36], z=[-379..-361], strictly clear of live FEA asphalt!)
    plaza_xs = np.linspace(-10.0, 36.0, 12)
    plaza_n = [(x, -379.0) for x in plaza_xs]
    plaza_s = [(x, -361.5) for x in plaza_xs]
    _add_terrain_strip(ab, ts, asph, plaza_n, plaza_s, M["PAVER_COURT"], dz=0.04, uv_scale=3.5, check_asph=True)

    # 4 Hexagonal Precast Concrete Planters with low clipped shrubs (step_93_shot_1.png — 0 trees!)
    for px in (6.5, 14.5, 22.5, 30.5):
        pz = -367.5
        if not asph.hits(px, pz, pad_m=1.2):
            pc = zb.world_to_local(ts, px, pz, dz=-0.12, mode="max_ground")
            ab.add_cylinder(pc, 1.45, 1.28, 0.72, 6, M["CONC_LIGHT"], cap_top=True, smooth=False)
            ab.add_cylinder(pc + UP * 0.70, 1.15, 0.95, 0.35, 6, M["HEDGE_IVY"], cap_top=True, smooth=False)
    # 3 Tall Silver Flagpoles + 2 Dark Basalt Boulders on West Forecourt Lawn
    for fx, fz in [(-14.0, -369.0), (-9.5, -369.5), (-5.0, -370.0)]:
        if not asph.hits(fx, fz, pad_m=0.8):
            fc = zb.world_to_local(ts, fx, fz, dz=-0.15, mode="max_ground")
            ab.add_cylinder(fc, 0.08, 0.045, 9.5, 10, M["PYLON_SILVER"], cap_top=True, smooth=True)
    for bx, bz in [(-12.5, -363.5), (-6.2, -363.5)]:
        if not asph.hits(bx, bz, pad_m=0.8):
            bc = zb.world_to_local(ts, bx, bz, dz=-0.10, mode="max_ground")
            ab.add_cylinder(bc, 0.65, 0.42, 0.58, 7, M["BOULDER_DARK"], cap_top=True, smooth=False)
    # 2 Red/White Striped Entry Bollards
    for bx in (0.2, 3.0):
        bz = -368.0
        if not asph.hits(bx, bz, pad_m=0.5):
            bc = zb.world_to_local(ts, bx, bz, dz=-0.08, mode="max_ground")
            ab.add_cylinder(bc, 0.06, 0.06, 0.55, 8, M["WHITE_FASCIA"], cap_top=False, smooth=False)
            ab.add_cylinder(bc + UP * 0.55, 0.062, 0.062, 0.25, 8, M["SAFETY_RED"], cap_top=False, smooth=False)
            ab.add_cylinder(bc + UP * 0.80, 0.06, 0.06, 0.22, 8, M["WHITE_FASCIA"], cap_top=True, smooth=False)
    # 3 Retro Mushroom Globe Path Lights on East side
    for lx in (25.5, 29.5, 33.5):
        lz = -370.5
        if not asph.hits(lx, lz, pad_m=0.5):
            lc = zb.world_to_local(ts, lx, lz, dz=-0.10, mode="max_ground")
            ab.add_cylinder(lc, 0.05, 0.04, 2.75, 8, M["PYLON_SILVER"], cap_top=True, smooth=False)
            ab.add_cylinder(lc + UP * 2.65, 0.34, 0.16, 0.22, 10, M["CONC_LIGHT"], cap_top=True, smooth=True)

    # 6. SGT Indoor Tennis Hall (Altenritter Str. #49, 1:1 step_33.png & step_41_shot_2.png!)
    th_cx, th_cz = -3.0, -644.5
    th_L, th_W, th_yaw = 74.0, 38.0, -0.145
    th_u, th_n = zb.yaw_axes(th_yaw)
    th_ymin, th_ymax = zb.min_corner_y(ts, th_cx, th_cz, th_L, th_W, th_yaw)
    th_c = Vector((th_cx - anc_x, -(th_cz - anc_z), 0.0))
    th_zg = th_ymax - ts.anc_y
    th_zsk = th_ymin - ts.anc_y - 1.85
    # Lower hall wall (charcoal/klinker base + bold dark-red upper fascia band!)
    ab.add_obox(th_c, th_u, th_n, -37.0, 37.0, -19.0, 19.0, th_zsk, th_zg + 4.4, M["CHARCOAL_CLAD"], uv=4.0)
    ab.add_obox(th_c, th_u, th_n, -37.2, 37.2, -19.2, 19.2, th_zg + 4.4, th_zg + 6.4, M["DARK_RED_FASCIA"], uv=3.5)
    # Shallow pitched Reddish-Brown Ribbed Metal Roof (z1_sgt_ribbed_roof.jpg!)
    zb.add_pitched_gable_roof(ab, th_c, th_u, th_n, th_L, th_W, th_zg + 6.4, th_zg + 10.6, M["SGT_ROOF"], M["DARK_RED_FASCIA"], M["CHARCOAL_CLAD"], ov_l=0.65, ov_w=0.75)
    # Signature WHITE RAISED CLERESTORY ROOF MONITOR with rhythmic square dark windows! (step_33.png!)
    ab.add_obox(th_c, th_u, th_n, -28.0, 28.0, -4.6, 4.6, th_zg + 9.4, th_zg + 12.1, M["WHITE_FASCIA"], uv=3.0)
    ab.add_obox(th_c, th_u, th_n, -28.3, 28.3, -4.9, 4.9, th_zg + 12.1, th_zg + 12.45, M["CHARCOAL_CLAD"], uv=3.0)
    for sgn, fu, fn in [(1.0, th_u, th_n), (-1.0, -th_u, -th_n)]:
        m_orig = th_c + fn * 4.62 + UP * (th_zg + 9.6)
        for ci in range(14):
            wx0 = -25.0 + ci * 3.7
            twk.add_tha7_recessed_window(
                ab, m_orig, fu, wx0, wx0 + 1.45, 0.75, 1.95,
                M["WIN_THA7"], M["CHARCOAL_CLAD"], M["GALV_STEEL"], seed=750 + ci, kind="office",
                mode="surface", frame_mat=M["CHARCOAL_CLAD"],
            )
    # "SGT BAUNATAL TENNISHALLE" sign facing Altenritter Str. (North = -th_n)
    ab.add_sign_plate(th_c - th_n * 19.3 + UP * (th_zg + 5.4), -th_u, -th_n, 10.0, 1.8, Z1_SIGN_UVS["sgt_tennis"], M["SIGN_ATLAS"], M["CHARCOAL_CLAD"])
    # East SGT Clubhouse Annex & small shed
    an_c = Vector((36.5 - anc_x, -(-648.0 - anc_z), 0.0))
    an_ymin, an_ymax = zb.min_corner_y(ts, 36.5, -648.0, 14.0, 32.0, th_yaw)
    ab.add_obox(an_c, th_u, th_n, -7.0, 7.0, -16.0, 16.0, an_ymin - ts.anc_y - 1.85, an_ymax - ts.anc_y + 4.8, M["STUCCO_WHITE"], uv=3.5)
    ab.add_obox(an_c, th_u, th_n, -7.3, 7.3, -16.3, 16.3, an_ymax - ts.anc_y + 4.8, an_ymax - ts.anc_y + 5.3, M["DARK_RED_FASCIA"], uv=3.0)
    zb.record_collision(boxes, "sgt_indoor_tennis_hall", "sports_hall", th_cx, th_cz, th_L, th_W, th_yaw, th_ymin, 12.5)
    zb.record_collision(boxes, "sgt_tennis_annex", "clubhouse", 36.5, -648.0, 14.0, 32.0, th_yaw, an_ymin, 5.4)

    # 4 Outdoor Red Clay Tennis Courts directly south of SGT Tennis Hall (x=[-28..+54], z=[-614..-576])
    for ci in range(4):
        ccx = -18.0 + ci * 20.5
        ccz = -596.0
        if asph.hits(ccx, ccz, pad_m=6.0):
            continue
        cy_base = ts.hgt_at(ccx, ccz) - ts.anc_y + 0.06
        cc = Vector((ccx - anc_x, -(ccz - anc_z), cy_base))
        # Red clay surface (17.5m x 34.0m) + skirt
        ab.add_obox(cc, u0, n0, -8.8, 8.8, -17.0, 17.0, -1.2, 0.0, M["CLAY_COURT"], uv=4.0)
        # White singles/doubles lines + center net!
        ab.add_quad(cc + Vector((-5.5, -11.9, 0.03)), cc + Vector((5.5, -11.9, 0.03)), cc + Vector((5.5, -11.75, 0.03)), cc + Vector((-5.5, -11.75, 0.03)), [(0, 0), (1, 0), (1, 1), (0, 1)], M["STRIPE_WHITE"])
        ab.add_quad(cc + Vector((-5.5, 11.75, 0.03)), cc + Vector((5.5, 11.75, 0.03)), cc + Vector((5.5, 11.9, 0.03)), cc + Vector((-5.5, 11.9, 0.03)), [(0, 0), (1, 0), (1, 1), (0, 1)], M["STRIPE_WHITE"])
        ab.add_obox(cc, u0, n0, -6.2, 6.2, -0.04, 0.04, 0.0, 0.98, M["CHARCOAL_CLAD"], uv=2.0)
        ab.add_obox(cc, u0, n0, -6.2, 6.2, -0.05, 0.05, 0.95, 1.05, M["WHITE_FASCIA"], uv=2.0)

    # 7. East Kunstrasen Artificial Turf Pitch (x=[50..118], z=[-528..-422])
    kx, kz = 84.0, -475.0
    ky = max(ts.hgt_at(kx, kz), ts.hgt_at(52, -475), ts.hgt_at(116, -475)) + 0.12
    kc = Vector((kx - anc_x, -(kz - anc_z), ky - ts.anc_y))
    ab.add_obox(kc, u0, n0, -33.5, 33.5, -52.5, 52.5, -1.6, 0.0, M["TURF_PITCH"], uv=18.0)
    # Crisp white perimeter & halfway markings + 2 goals
    for dx0, dz0, dx1, dz1 in [(-31, -49, 31, -49), (-31, 49, 31, 49), (-31, -49, -31, 49), (31, -49, 31, 49), (-31, 0, 31, 0)]:
        ab.add_obox(kc, u0, n0, min(dx0, dx1) - 0.10, max(dx0, dx1) + 0.10, min(dz0, dz1) - 0.10, max(dz0, dz1) + 0.10, 0.0, 0.04, M["STRIPE_WHITE"], uv=1.0)
    for gsgn in (-49.0, 49.0):
        ab.add_obox(kc, u0, n0, -3.7, -3.58, gsgn - 0.06, gsgn + 0.06, 0.0, 2.44, M["WHITE_FASCIA"], uv=1.0)
        ab.add_obox(kc, u0, n0, 3.58, 3.7, gsgn - 0.06, gsgn + 0.06, 0.0, 2.44, M["WHITE_FASCIA"], uv=1.0)
        ab.add_obox(kc, u0, n0, -3.7, 3.7, gsgn - 0.06, gsgn + 0.06, 2.38, 2.50, M["WHITE_FASCIA"], uv=1.0)

    # 8. Jugendzentrum (x=[58..88], z=[-390..-376], 1:1 step_93_shot_2.png!)
    jz_cx, jz_cz = 73.0, -384.0
    jz_L, jz_W = 28.0, 11.2
    jz_ymin, jz_ymax = zb.min_corner_y(ts, jz_cx, jz_cz, jz_L, jz_W, 0.0)
    jz_c = Vector((jz_cx - anc_x, -(jz_cz - anc_z), 0.0))
    jz_zg = jz_ymax - ts.anc_y
    jz_zsk = jz_ymin - ts.anc_y - 1.85
    ab.add_obox(jz_c, u0, n0, -14.0, 14.0, -5.6, 5.6, jz_zsk, jz_zg + 3.45, M["RED_BRICK"], uv=3.0)
    zb.add_pitched_gable_roof(ab, jz_c, u0, n0, jz_L, jz_W, jz_zg + 3.45, jz_zg + 5.55, M["ROOF_DARK"], M["RED_BRICK"], M["CHARCOAL_CLAD"])
    # Rhythmic white-framed multi-pane windows along south facade (step_93_shot_2.png!)
    jz_orig = jz_c + n0 * 5.62 + UP * jz_zg
    for ci in range(7):
        wx0 = -11.5 + ci * 3.5
        twk.add_tha7_recessed_window(
            ab, jz_orig, u0, wx0, wx0 + 2.2, 0.95, 2.45,
            M["WIN_THA7"], M["WHITE_FASCIA"], M["GALV_STEEL"], seed=790 + ci, kind="office",
            mode="surface", frame_mat=M["WHITE_FASCIA"],
        )
    # Front paved parking court (x=[56..90], z=[-378..-359], strictly clear of live FEA asphalt!)
    jp_xs = np.linspace(56.0, 90.0, 9)
    _add_terrain_strip(ab, ts, asph, [(x, -378.0) for x in jp_xs], [(x, -359.0) for x in jp_xs], M["PAVER_COURT"], dz=0.04, uv_scale=3.5, check_asph=True)
    # Crisp white "Jugendzentrum" directional sign on two white posts (step_93_shot_2.png!)
    if not asph.hits(86.0, -365.0, pad_m=0.8):
        sc_b = zb.world_to_local(ts, 86.0, -365.0, dz=-0.12, mode="max_ground")
        ab.add_cylinder(sc_b + Vector((-0.85, 0, 0)), 0.035, 0.035, 1.45, 8, M["WHITE_FASCIA"])
        ab.add_cylinder(sc_b + Vector((0.85, 0, 0)), 0.035, 0.035, 1.45, 8, M["WHITE_FASCIA"])
        ab.add_sign_plate(sc_b + UP * 1.15, u0, n0, 2.0, 0.45, Z1_SIGN_UVS["jugendzentrum"], M["SIGN_ATLAS"], M["WHITE_FASCIA"])
    zb.record_collision(boxes, "baunatal_jugendzentrum", "civic_building", jz_cx, jz_cz, jz_L, jz_W, 0.0, jz_ymin, 5.6)

    ab.to_object("bz_z1_parkstadion_tennis", mats)
    return zb.export_and_validate_sector_glb("bz_z1_parkstadion_tennis")


# ==============================================================================
# SECTOR 2: ERICH-KAESTNER-SCHULE (EKS) + SPORTHALLE + ALL 117 FEA WEST BUILDINGS
# ==============================================================================
def build_sector_2_eks_fea(sec, asph, boxes):
    print("\n=== BUILDING SECTOR 2: bz_z1_eks_schools_south ===")
    zb.clear_scene()
    anc_x, anc_z = float(sec["anchor"][0]), float(sec["anchor"][1])
    ts = fsu.FSBSurfaceSampler(rc.ZONES["Z1"]["tiles"], anc_x, anc_z, roi=ROI_Z1)
    mats, M = zb.create_z1_materials()
    ab = zb.ArchBuilder()
    u0, n0 = zb.yaw_axes(0.0)  # u0=+X, n0=-Y (world South)

    # 1. Erich-Kaestner-Schule (EKS) Multi-Wing Complex (1:1 step_13_shot_1, step_82_shot_1, step_82.png!)
    eks_wings = [
        ("eks_wing_ne",    -154.5, -260.0, 51.0, 46.0, 8.8, True),
        ("eks_wing_west",  -199.0, -238.0, 46.0, 50.0, 8.8, True),
        ("eks_wing_se",    -159.0, -194.0, 42.0, 42.0, 8.6, True),
        ("eks_pavilion_n", -206.0, -299.5, 24.0, 11.0, 4.6, False),
        ("eks_util_sw",    -239.0, -198.0, 12.0, 10.0, 4.2, False),
    ]
    for wid, cx, cz, L, W, h_tot, is_two_story in eks_wings:
        ymin, ymax = zb.min_corner_y(ts, cx, cz, L, W, 0.0)
        c = Vector((cx - anc_x, -(cz - anc_z), 0.0))
        zg = ymax - ts.anc_y
        zsk = ymin - ts.anc_y - 1.85
        if is_two_story:
            # Ground floor: dark charcoal-grey architectural panel cladding
            ab.add_obox(c, u0, n0, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, zsk, zg + 4.1, M["CHARCOAL_CLAD"], uv=4.0)
            # Upper floor & parapet: BOLD RED-ORANGE architectural cladding (step_82.png!)
            ab.add_obox(c, u0, n0, -0.5 * L - 0.05, 0.5 * L + 0.05, -0.5 * W - 0.05, 0.5 * W + 0.05, zg + 4.1, zg + h_tot, M["EKS_RED_ORANGE"], uv=4.0)
            # Roof gravel deck & dark coping rim
            ab.add_obox(c, u0, n0, -0.5 * L + 0.35, 0.5 * L - 0.35, -0.5 * W + 0.35, 0.5 * W - 0.35, zg + h_tot - 0.15, zg + h_tot + 0.05, M["ROOF_GRAVEL"], uv=5.0)
            ab.add_obox(c, u0, n0, -0.5 * L - 0.12, 0.5 * L + 0.12, -0.5 * W - 0.12, 0.5 * W + 0.12, zg + h_tot, zg + h_tot + 0.22, M["CHARCOAL_CLAD"], uv=3.0)
            # Rooftop Solar PV Panel Rows (step_13_shot_1.png!)
            n_rows = max(2, int((W - 6.0) / 5.5))
            for ri in range(n_rows):
                ry = -0.5 * W + 3.5 + ri * ((W - 7.0) / max(1, n_rows - 1))
                p0 = c + u0 * (-0.5 * L + 3.0) + n0 * (ry + 1.4) + UP * (zg + h_tot + 0.16)
                p1 = c + u0 * (0.5 * L - 3.0) + n0 * (ry + 1.4) + UP * (zg + h_tot + 0.16)
                p2 = c + u0 * (0.5 * L - 3.0) + n0 * (ry - 1.4) + UP * (zg + h_tot + 0.72)
                p3 = c + u0 * (-0.5 * L + 3.0) + n0 * (ry - 1.4) + UP * (zg + h_tot + 0.72)
                ab.add_quad(p0, p1, p2, p3, [(0, 0), ((L - 6.0) / 4.0, 0), ((L - 6.0) / 4.0, 1.0), (0, 1.0)], M["SOLAR_PV"])
            # Horizontal grey window ribbons on all 4 facades (THA7WindowAtlasDE + SpandrelPanelDE!)
            for fu, fn, flen, fdep in [(u0, n0, L, W), (-u0, -n0, L, W), (-n0, u0, W, L), (n0, -u0, W, L)]:
                orig = c + fn * (0.5 * fdep + 0.06) + UP * zg
                n_b = max(3, int(round((flen - 3.0) / 6.5)))
                bw = (flen - 3.0) / n_b
                for fi, (wz0, wz1) in enumerate([(1.05, 3.25), (4.85, 7.25)]):
                    for bi in range(n_b):
                        bx0 = -0.5 * flen + 1.5 + bi * bw + 0.35
                        bx1 = bx0 + bw - 0.70
                        if bx1 - bx0 < 1.2:
                            continue
                        twk.add_tha7_recessed_window(
                            ab, orig, fu, bx0, bx1, wz0, wz1,
                            M["WIN_THA7"], M["CHARCOAL_CLAD"], M["GALV_STEEL"], seed=810 + bi + fi * 31,
                            kind="office", mode="surface", spandrel_mat=M["SPANDREL"], frame_mat=M["CHARCOAL_CLAD"],
                            n_bays_x=max(2, int(round((bx1 - bx0) / 1.8))),
                        )
                # Horizontal opaque charcoal spandrel band between ground & upper ribbons
                ab.add_obox(c, fu, fn, -0.5 * flen + 1.4, 0.5 * flen - 1.4, 0.5 * fdep + 0.04, 0.5 * fdep + 0.12, zg + 3.35, zg + 4.05, M["SPANDREL"], uv=2.0)
        else:
            # 1-story charcoal north pavilion / SW utility building
            ab.add_obox(c, u0, n0, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, zsk, zg + h_tot, M["CHARCOAL_CLAD"], uv=3.5)
            ab.add_obox(c, u0, n0, -0.5 * L - 0.2, 0.5 * L + 0.2, -0.5 * W - 0.2, 0.5 * W + 0.2, zg + h_tot, zg + h_tot + 0.35, M["EKS_RED_ORANGE"], uv=3.0)
            # Glazed entrance ribbon on north face (-n0)
            n_orig = c - n0 * (0.5 * W + 0.02) + UP * zg
            twk.add_tha7_recessed_window(
                ab, n_orig, -u0, -0.5 * L + 1.4, 0.5 * L - 1.4, 0.65, h_tot - 0.65,
                M["WIN_THA7"], M["CHARCOAL_CLAD"], M["GALV_STEEL"], seed=840, kind="office", mode="surface",
                frame_mat=M["CHARCOAL_CLAD"], n_bays_x=max(2, int(L / 3.0)),
            )
            if wid == "eks_util_sw":
                # Service garage door (GarageDoorSteelDE)
                dp0 = c + n0 * (0.5 * W + 0.03) + u0 * (-1.6) + UP * (zg + 0.05)
                dp1 = c + n0 * (0.5 * W + 0.03) + u0 * (1.6) + UP * (zg + 0.05)
                ab.add_quad(dp0, dp1, dp1 + UP * 2.4, dp0 + UP * 2.4, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"])
        zb.record_collision(boxes, wid, "school_building", cx, cz, L, W, 0.0, ymin, h_tot)

    # Central white atrium skylight box on EKS roof (step_13_shot_1.png!)
    sky_c = Vector((-166.0 - anc_x, -(-244.0 - anc_z), ts.hgt_at(-166.0, -244.0) - ts.anc_y + 8.8))
    ab.add_obox(sky_c, u0, n0, -5.5, 5.5, -5.5, 5.5, 0.0, 2.2, M["WHITE_FASCIA"], uv=2.5)

    # SIGNATURE SILVER CYLINDRICAL "EKS" PYLON TOWER at (-221.5, -301.0) (1:1 step_82_shot_1.png!)
    py_x, py_z = -221.5, -301.0
    if not asph.hits(py_x, py_z, pad_m=0.8):
        py_base = zb.world_to_local(ts, py_x, py_z, dz=-0.6, mode="max_ground")
        # Elliptical / cylindrical silver metal tower (h=11.4m, r=1.45m)
        ab.add_cylinder(py_base, 1.48, 1.48, 1.6, 20, M["CONC_LIGHT"], cap_top=True, smooth=True)
        ab.add_cylinder(py_base + UP * 1.55, 1.42, 1.42, 10.2, 20, M["PYLON_SILVER"], cap_top=True, smooth=True)
        # Crisp non-overlapping "EKS" header plaques on cardinal faces (North, West, South, East)!
        for pang in (0.0, math.pi * 0.5, math.pi, -math.pi * 0.5):
            pn = Vector((math.cos(pang), math.sin(pang), 0.0)).normalized()
            pu = UP.cross(pn).normalized()
            ab.add_sign_plate(py_base + UP * 10.1 + pn * 1.46, pu, pn, 1.48, 1.65, Z1_SIGN_UVS["eks_pylon"], M["SIGN_ATLAS"], M["PYLON_SILVER"])
        zb.record_collision(boxes, "eks_entrance_pylon", "pylon", py_x, py_z, 3.0, 3.0, 0.0, ts.hgt_at(py_x, py_z), 11.8)

    # EKS Entrance Forecourt Pavers, Bicycle Rack Rows & West Staff Parking Lot (strictly 0 road hits!)
    ep_xs = np.linspace(-228.0, -184.0, 10)
    _add_terrain_strip(ab, ts, asph, [(x, -342.0) for x in ep_xs], [(x, -306.0) for x in ep_xs], M["PAVER_COURT"], dz=0.04, uv_scale=3.5, check_asph=True)
    # 2 rows of galvanized bicycle racks behind the bus bay guardrails (step_82_shot_1.png!)
    for r_idx, rx in enumerate((-225.5, -219.5)):
        for rz in np.arange(-336.0, -310.0, 1.6):
            if asph.hits(rx, rz, pad_m=0.5):
                continue
            bc = zb.world_to_local(ts, rx, rz, dz=0.02, mode="max_ground")
            ab.add_obox(bc, u0, n0, -0.75, 0.75, -0.04, 0.04, 0.0, 0.72, M["GALV_STEEL"], uv=1.0)
            ab.add_obox(bc, u0, n0, -0.75, 0.75, -0.05, 0.05, 0.66, 0.74, M["GALV_STEEL"], uv=1.0)
    # West staff asphalt parking lot (x=[-254..-226], z=[-274..-226], clear of live FSB parking lanes!)
    wp_xs = np.linspace(-254.0, -226.0, 8)
    _add_terrain_strip(ab, ts, asph, [(x, -274.0) for x in wp_xs], [(x, -226.0) for x in wp_xs], M["ASPH_PARK"], dz=0.035, uv_scale=5.0, check_asph=True)
    # East school sports lawn & emerald Kunstrasenplatz mini-pitch (step_13_shot_1.png!)
    kp_c = zb.world_to_local(ts, -104.0, -242.0, dz=0.05, mode="hgt")
    ab.add_obox(kp_c, u0, n0, -8.5, 8.5, -17.0, 17.0, -1.0, 0.0, M["TURF_PITCH"], uv=8.0)
    _add_picket_fence(ab, ts, [(-112.5, -259.0), (-95.5, -259.0), (-95.5, -225.0), (-112.5, -225.0), (-112.5, -259.0)], 2.2, M["CHARCOAL_CLAD"], M["CHARCOAL_CLAD"], post_step=3.5, picket_step=0.45)

    # 2. EKS Sporthalle (33 Friedrich-Ebert-Allee, 1:1 step_82.png & step_88_shot_2.png!)
    # Ground podium: x=[-110.4..-59.9], z=[-331.1..-290.7] -> cx=-85.15, cz=-310.9, L=50.5, W=40.4
    sp_cx, sp_cz = -85.15, -310.9
    sp_ymin, sp_ymax = zb.min_corner_y(ts, sp_cx, sp_cz, 50.5, 40.4, 0.0)
    sp_c = Vector((sp_cx - anc_x, -(sp_cz - anc_z), 0.0))
    sp_zg = sp_ymax - ts.anc_y
    sp_zsk = sp_ymin - ts.anc_y - 1.85
    # Dark charcoal-grey ground podium (h=4.6m)
    ab.add_obox(sp_c, u0, n0, -25.25, 25.25, -20.2, 20.2, sp_zsk, sp_zg + 4.6, M["CHARCOAL_CLAD"], uv=4.0)
    # Tall crisp WHITE upper hall box (offset slightly north: x=[-104.8..-59.7], z=[-331.0..-301.8])
    uh_c = Vector((-82.25 - anc_x, -(-316.4 - anc_z), 0.0))
    ab.add_obox(uh_c, u0, n0, -22.55, 22.55, -14.6, 14.6, sp_zg + 4.55, sp_zg + 11.2, M["STUCCO_WHITE"], uv=4.0)
    ab.add_obox(uh_c, u0, n0, -22.7, 22.7, -14.75, 14.75, sp_zg + 11.2, sp_zg + 11.45, M["CHARCOAL_CLAD"], uv=3.0)
    ab.add_obox(uh_c, u0, n0, -22.3, 22.3, -14.3, 14.3, sp_zg + 11.15, sp_zg + 11.30, M["ROOF_GRAVEL"], uv=5.0)
    # North facade of dark podium facing FEA (-n0): small square recessed windows + recessed central glass doors! (step_82.png!)
    sp_n_orig = sp_c - n0 * 20.22 + UP * sp_zg
    for wx0 in (-22.0, -19.8, -17.6, -15.4, -13.2, 7.2, 10.4, 13.6, 16.8, 20.0):
        twk.add_tha7_recessed_window(
            ab, sp_n_orig, -u0, wx0, wx0 + 0.95, 2.05, 3.00,
            M["WIN_THA7"], M["CHARCOAL_CLAD"], M["GALV_STEEL"], seed=860 + int(wx0 * 3),
            kind="bath", mode="surface", frame_mat=M["CHARCOAL_CLAD"],
        )
    # West facade of dark podium (-u0): rhythmic square windows so approach from EKS shows rich architectural detail!
    sp_w_orig = sp_c - u0 * 25.27 + UP * sp_zg
    for wy0 in (-16.0, -11.5, -7.0, -2.5, 2.0, 6.5, 11.0):
        twk.add_tha7_recessed_window(
            ab, sp_w_orig, n0, wy0, wy0 + 1.05, 2.05, 3.05,
            M["WIN_THA7"], M["CHARCOAL_CLAD"], M["GALV_STEEL"], seed=870 + int(wy0 * 2),
            kind="bath", mode="surface", frame_mat=M["CHARCOAL_CLAD"],
        )
    # Recessed glazed foyer entrance doors on north podium face
    twk.add_tha7_recessed_window(
        ab, sp_n_orig, -u0, -4.5, 4.5, 0.12, 3.35,
        M["WIN_THA7"], M["GALV_STEEL"], None, seed=877, kind="office", mode="surface",
        frame_mat=M["GALV_STEEL"], n_bays_x=4,
    )
    # Continuous north & south clerestory window band on upper white box! (step_88_shot_2.png!)
    uh_n_orig = uh_c - n0 * 14.62 + UP * sp_zg
    twk.add_tha7_recessed_window(
        ab, uh_n_orig, -u0, -20.5, 20.5, 7.4, 10.1,
        M["WIN_THA7"], M["CHARCOAL_CLAD"], M["GALV_STEEL"], seed=881, kind="office", mode="surface",
        spandrel_mat=M["SPANDREL"], frame_mat=M["CHARCOAL_CLAD"], n_bays_x=14,
    )
    uh_s_orig = uh_c + n0 * 14.62 + UP * sp_zg
    twk.add_tha7_recessed_window(
        ab, uh_s_orig, u0, -20.5, 20.5, 7.4, 10.1,
        M["WIN_THA7"], M["CHARCOAL_CLAD"], M["GALV_STEEL"], seed=882, kind="office", mode="surface",
        spandrel_mat=M["SPANDREL"], frame_mat=M["CHARCOAL_CLAD"], n_bays_x=14,
    )
    zb.record_collision(boxes, "eks_sporthalle_33_fea", "sports_hall", sp_cx, sp_cz, 50.5, 40.4, 0.0, sp_ymin, 11.4)

    # Sloped Smooth Green Lawn Mound fronting Sporthalle along FEA (x=[-114..-54], z=[-349..-332], 1:1 step_82.png!)
    mx_vals = np.linspace(-114.0, -54.0, 14)
    mz_vals = np.linspace(-348.5, -332.0, 6)
    m_grid = {}
    for iz_m, wz in enumerate(mz_vals):
        v_t = iz_m / (len(mz_vals) - 1)
        for ix_m, wx in enumerate(mx_vals):
            u_t = ix_m / (len(mx_vals) - 1)
            # Smooth cosine dome peaking +1.45 m in middle, 0.0 at edges!
            bump = 1.45 * math.sin(math.pi * u_t) * math.sin(math.pi * v_t)
            m_grid[(ix_m, iz_m)] = zb.world_to_local(ts, wx, wz, dz=bump + 0.04, mode="max_ground")
    for iz_m in range(len(mz_vals) - 1):
        for ix_m in range(len(mx_vals) - 1):
            wxs = [mx_vals[ix_m], mx_vals[ix_m + 1], mx_vals[ix_m + 1], mx_vals[ix_m]]
            wzs = [mz_vals[iz_m], mz_vals[iz_m], mz_vals[iz_m + 1], mz_vals[iz_m + 1]]
            if asph.quad_hits(list(zip(wxs, wzs)), pad_m=0.25):
                continue
            p0 = m_grid[(ix_m, iz_m)]
            p1 = m_grid[(ix_m + 1, iz_m)]
            p2 = m_grid[(ix_m + 1, iz_m + 1)]
            p3 = m_grid[(ix_m, iz_m + 1)]
            if (p1 - p0).cross(p3 - p0).z < 0:
                p0, p1, p2, p3 = p3, p2, p1, p0
            ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["LAWN_GREEN"], smooth=True)

    # 3. ALL 117 FEA West Residential Rowhouses (#20-#27), Courtyards & Garages!
    fea_bldgs = sec["fea_buildings"]
    r27_idx = 0
    for idx, b in enumerate(fea_bldgs):
        seed = 2000 + idx * 17
        zb.add_german_building(ab, ts, M, b, seed, boxes, idx_in_group=r27_idx)
        if b["style"] == "fea_27_rowhouse":
            r27_idx += 1
            # Authentic clipped front privet hedge & grey slatted fence fronting FEA #21-#31 (step_88_shot_3.png!)
            hx, hz = b["cx"], b["cz"] - 6.8
            if not asph.hits(hx, hz, pad_m=0.8):
                if r27_idx % 3 == 0:
                    _add_hedge_box(ab, ts, asph, hx, hz, min(7.2, b["wings"][0]["L"]), 0.75, 0.0, 1.05, M["HEDGE_IVY"])
                else:
                    # Grey horizontal slatted front fence (step_88_shot_3.png!)
                    fc = zb.world_to_local(ts, hx, hz, dz=-0.10, mode="max_ground")
                    fl = min(6.8, b["wings"][0]["L"])
                    ab.add_obox(fc, u0, n0, -0.5 * fl, 0.5 * fl, -0.06, 0.06, 0.0, 0.95, M["FENCE_GREY"], uv=2.0)
        elif b["style"] == "fea_20_redwood":
            # Low green planted front berm along FEA #20 rowhouses (step_93_shot_3.png!)
            hx, hz = b["cx"], b["cz"] - 7.0
            if not asph.hits(hx, hz, pad_m=1.2):
                _add_hedge_box(ab, ts, asph, hx, hz, min(7.5, b["wings"][0]["L"]), 1.8, 0.0, 0.85, M["HEDGE_IVY"])

    # Courtyard paved access courts & parking stripes inside Albert-Einstein / Otto-Hahn / Wernher-von-Braun blocks
    courtyard_pads = [
        (-8.0, 26.0, -298.0, -284.0),
        (58.0, 96.0, -288.0, -274.0),
        (-16.0, 24.0, -248.0, -234.0),
        (64.0, 102.0, -242.0, -228.0),
    ]
    for cx0, cx1, cz0, cz1 in courtyard_pads:
        xs = np.linspace(cx0, cx1, 6)
        _add_terrain_strip(ab, ts, asph, [(x, cz0) for x in xs], [(x, cz1) for x in xs], M["PAVER_COURT"], dz=0.03, uv_scale=3.5, check_asph=True)

    print(f"  Built EKS + Sporthalle + {len(fea_bldgs)} FEA West individual buildings.")
    ab.to_object("bz_z1_eks_schools_south", mats)
    return zb.export_and_validate_sector_glb("bz_z1_eks_schools_south")


# ==============================================================================
# SECTOR 3: GENOHOTEL BAUNATAL + ALL 150 WEST-SIDE & NORTH-SIDE HOUSES
# ==============================================================================
def build_sector_3_genohotel_west(sec, asph, boxes):
    print("\n=== BUILDING SECTOR 3: bz_z1_genohotel_west_houses ===")
    zb.clear_scene()
    anc_x, anc_z = float(sec["anchor"][0]), float(sec["anchor"][1])
    ts = fsu.FSBSurfaceSampler(rc.ZONES["Z1"]["tiles"], anc_x, anc_z, roi=ROI_Z1)
    mats, M = zb.create_z1_materials()
    ab = zb.ArchBuilder()
    u0, n0 = zb.yaw_axes(0.0)

    # 1. GenoHotel Baunatal (1:1 step_53_shot_1.png & step_58_shot_1.png!)
    # A. Iconic Curved White-Stucco Rotunda at (-408.0, -474.0)
    rot_x, rot_z = -408.0, -474.0
    rot_ymin, rot_ymax = zb.min_corner_y(ts, rot_x, rot_z, 33.0, 33.0, 0.0)
    rot_zg = rot_ymax - ts.anc_y
    rot_zsk = rot_ymin - ts.anc_y - 1.85
    rot_c = Vector((rot_x - anc_x, -(rot_z - anc_z), 0.0))
    # 1-story smooth white stucco drum (R=16.4m, h=4.7m)
    ab.add_cylinder(rot_c + UP * rot_zsk, 16.4, 16.4, (rot_zg + 4.7) - rot_zsk, 32, M["STUCCO_WHITE"], uv_u=4.0, uv_v=4.0, cap_top=True, smooth=True)
    # Dark roof parapet coping ring on 1st-story drum
    ab.add_cylinder(rot_c + UP * (rot_zg + 4.68), 16.52, 16.52, 0.22, 32, M["CHARCOAL_CLAD"], cap_top=True, smooth=True)
    # Signature east-facing horizontal ribbon slit + tall vertical narrow windows on 1st-story drum! (step_53_shot_1.png!)
    for idx_a, ang_deg in enumerate([-42, -32, -22, -12, -2]):
        ang = math.radians(ang_deg)  # facing East-South toward Schulze-Delitzsch-Str!
        fn = Vector((math.cos(ang), math.sin(ang), 0.0)).normalized()
        fu = UP.cross(fn).normalized()
        orig = rot_c + fn * 16.45 + UP * rot_zg
        twk.add_tha7_recessed_window(
            ab, orig, fu, -1.35, 1.35, 1.85, 2.55,
            M["WIN_THA7"], M["CHARCOAL_CLAD"], M["GALV_STEEL"], seed=910 + idx_a,
            kind="office", mode="surface", frame_mat=M["CHARCOAL_CLAD"],
        )
    for idx_a, ang_deg in enumerate([12, 22, 32, 42, 52, 62]):
        ang = math.radians(ang_deg)  # East-North arc: tall narrow vertical windows (step_53_shot_1.png!)
        fn = Vector((math.cos(ang), math.sin(ang), 0.0)).normalized()
        fu = UP.cross(fn).normalized()
        orig = rot_c + fn * 16.45 + UP * rot_zg
        twk.add_tha7_recessed_window(
            ab, orig, fu, -0.45, 0.45, 0.45, 3.55,
            M["WIN_THA7"], M["CHARCOAL_CLAD"], None, seed=920 + idx_a,
            kind="office", mode="surface", frame_mat=M["CHARCOAL_CLAD"],
        )
    # Recessed Glazed 2nd-Story Rotunda Cylinder (R=12.4m, h=4.7..8.8m) + cantilevered dark roof disc (R=14.4m)!
    ab.add_cylinder(rot_c + UP * (rot_zg + 4.7), 12.2, 12.2, 4.0, 28, M["SPANDREL"], cap_top=True, smooth=True)
    for seg_i in range(24):
        ang = 2.0 * math.pi * seg_i / 24
        fn = Vector((math.cos(ang), math.sin(ang), 0.0)).normalized()
        fu = UP.cross(fn).normalized()
        orig = rot_c + fn * 12.28 + UP * (rot_zg + 4.7)
        twk.add_tha7_recessed_window(
            ab, orig, fu, -1.42, 1.42, 0.75, 3.35,
            M["WIN_THA7"], M["CHARCOAL_CLAD"], M["GALV_STEEL"], seed=940 + seg_i,
            kind="office", mode="surface", frame_mat=M["CHARCOAL_CLAD"],
        )
    # Overhanging dark-metal circular roof canopy + solid underside soffit ring (visible from eye level!)
    ab.add_cylinder(rot_c + UP * (rot_zg + 8.65), 14.3, 14.3, 0.48, 32, M["CHARCOAL_CLAD"], cap_top=True, smooth=True)
    ab.add_cylinder(rot_c + UP * (rot_zg + 9.10), 13.8, 13.8, 0.12, 32, M["ROOF_GRAVEL"], cap_top=True, smooth=True)
    for seg_i in range(32):
        a0 = 2.0 * math.pi * seg_i / 32
        a1 = 2.0 * math.pi * (seg_i + 1) / 32
        z_sof = rot_zg + 8.65
        i0 = rot_c + Vector((12.0 * math.cos(a0), 12.0 * math.sin(a0), z_sof))
        i1 = rot_c + Vector((12.0 * math.cos(a1), 12.0 * math.sin(a1), z_sof))
        o1 = rot_c + Vector((14.3 * math.cos(a1), 14.3 * math.sin(a1), z_sof))
        o0 = rot_c + Vector((14.3 * math.cos(a0), 14.3 * math.sin(a0), z_sof))
        ab.add_quad(o0, o1, i1, i0, [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_LIGHT"])
    zb.record_collision(boxes, "genohotel_rotunda", "hotel", rot_x, rot_z, 33.0, 33.0, 0.0, rot_ymin, 9.2)

    # B. 2-Story Crisp White Main Wing extending South from Rotunda ((-392, -414), L=82m, W=14.5m, yaw=1.45 rad)
    mw_cx, mw_cz, mw_L, mw_W, mw_yaw = -393.0, -414.0, 82.0, 14.5, 1.45
    mw_u, mw_n = zb.yaw_axes(mw_yaw)
    mw_ymin, mw_ymax = zb.min_corner_y(ts, mw_cx, mw_cz, mw_L, mw_W, mw_yaw)
    mw_c = Vector((mw_cx - anc_x, -(mw_cz - anc_z), 0.0))
    mw_zg = mw_ymax - ts.anc_y
    mw_zsk = mw_ymin - ts.anc_y - 1.85
    ab.add_obox(mw_c, mw_u, mw_n, -41.0, 41.0, -7.25, 7.25, mw_zsk, mw_zg + 8.6, M["STUCCO_WHITE"], uv=4.0)
    ab.add_obox(mw_c, mw_u, mw_n, -41.2, 41.2, -7.45, 7.45, mw_zg + 8.6, mw_zg + 8.92, M["CHARCOAL_CLAD"], uv=3.0)
    for fu, fn in [(mw_u, mw_n), (-mw_u, -mw_n)]:
        orig = mw_c + fn * 7.27 + UP * mw_zg
        for fi, (wz0, wz1) in enumerate([(1.05, 3.30), (4.65, 6.95)]):
            for bi in range(11):
                bx0 = -38.0 + bi * 6.9
                twk.add_tha7_recessed_window(
                    ab, orig, fu, bx0, bx0 + 5.1, wz0, wz1,
                    M["WIN_THA7"], M["CHARCOAL_CLAD"], M["GALV_STEEL"], seed=960 + bi + fi * 19,
                    kind="office", mode="surface", spandrel_mat=M["SPANDREL"], frame_mat=M["CHARCOAL_CLAD"], n_bays_x=3,
                )
    # Crisp "GenoHotel BAUNATAL" corner logo on the SE wall facing 4-way junction (step_58_shot_1.png!)
    ab.add_sign_plate(mw_c + mw_u * 35.0 + mw_n * 7.36 + UP * (mw_zg + 6.4), mw_u, mw_n, 6.4, 2.2, Z1_SIGN_UVS["genohotel_logo"], M["SIGN_ATLAS"], M["WHITE_FASCIA"])
    zb.record_collision(boxes, "genohotel_main_wing", "hotel", mw_cx, mw_cz, mw_L, mw_W, mw_yaw, mw_ymin, 8.9)

    # C. 2-Story Full Glass Curtain-Wall SW Pavilion along Bahnhofstrasse (1:1 step_58_shot_1.png!)
    # Runs from (-386, -372) WSW to (-444, -356): center (-415, -364), L=56m, W=13.5m, yaw=-0.27 rad
    pv_cx, pv_cz, pv_L, pv_W, pv_yaw = -415.0, -364.5, 55.0, 13.0, -0.27
    pv_u, pv_n = zb.yaw_axes(pv_yaw)
    if pv_n.y > 0:  # ensure +pv_n faces South (toward Bahnhofstrasse!)
        pv_u, pv_n = -pv_u, -pv_n
    pv_ymin, pv_ymax = zb.min_corner_y(ts, pv_cx, pv_cz, pv_L, pv_W, pv_yaw)
    pv_c = Vector((pv_cx - anc_x, -(pv_cz - anc_z), 0.0))
    pv_zg = pv_ymax - ts.anc_y
    pv_zsk = pv_ymin - ts.anc_y - 1.85
    # Core dark glass/spandrel pavilion volume + full-height THA-7 curtain-wall glazing on Bahnhofstrasse facade!
    ab.add_obox(pv_c, pv_u, pv_n, -27.5, 27.5, -6.5, 6.5, pv_zsk, pv_zg + 7.6, M["STUCCO_WHITE"], uv=4.0)
    # South Bahnhofstrasse curtain-wall facade (eastern 34m is full glass curtain wall, western 21m is white wing per step_58_shot_1.png!)
    s_orig = pv_c + pv_n * 6.52 + UP * pv_zg
    # Ground & upper continuous glass curtain walls with dark spandrel floor slab band!
    twk.add_tha7_recessed_window(
        ab, s_orig, pv_u, -6.0, 26.5, 0.35, 3.65,
        M["WIN_THA7"], M["CHARCOAL_CLAD"], None, seed=980, kind="office", mode="surface",
        frame_mat=M["CHARCOAL_CLAD"], n_bays_x=14,
    )
    ab.add_obox(pv_c, pv_u, pv_n, -6.2, 26.8, 6.45, 6.68, pv_zg + 3.65, pv_zg + 4.45, M["SPANDREL"], uv=2.0)
    twk.add_tha7_recessed_window(
        ab, s_orig, pv_u, -6.0, 26.5, 4.45, 7.65,
        M["WIN_THA7"], M["CHARCOAL_CLAD"], None, seed=985, kind="office", mode="surface",
        frame_mat=M["CHARCOAL_CLAD"], n_bays_x=14,
    )
    # Proud dark-grey vertical structural curtain-wall mullions every 2.5m (step_58_shot_1.png!)
    for mx in np.arange(-6.0, 27.0, 2.5):
        ab.add_obox(pv_c, pv_u, pv_n, mx - 0.09, mx + 0.09, 6.50, 6.82, pv_zg + 0.1, pv_zg + 7.9, M["CHARCOAL_CLAD"], uv=1.0)
    # Western white Bahnhofstrasse wing horizontal windows
    twk.add_tha7_recessed_window(
        ab, s_orig, pv_u, -25.5, -8.0, 4.65, 6.55,
        M["WIN_THA7"], M["CHARCOAL_CLAD"], M["GALV_STEEL"], seed=991, kind="office", mode="surface",
        frame_mat=M["CHARCOAL_CLAD"], n_bays_x=7,
    )
    # Signature CANTILEVERED MONO-PITCH GREY OVERHANG ROOF over SW Glass Pavilion! (step_58_shot_1.png!)
    # Gently rises from west (h=7.9m) to east corner (h=9.3m) and overhangs +2.3m toward Bahnhofstrasse!
    def pv_pt(x, y, z):
        return pv_c + pv_u * x + pv_n * y + UP * z
    z_rw = pv_zg + 7.9
    z_re = pv_zg + 9.2
    th_r = 0.52
    # Sloped mono-pitch top & airtight soffit over glass pavilion (x in -7..+28.5, y in -7.2..+8.8)
    ab.add_quad(pv_pt(-7.0, 8.8, z_rw + th_r), pv_pt(28.5, 8.8, z_re + th_r), pv_pt(28.5, -7.2, z_re + th_r), pv_pt(-7.0, -7.2, z_rw + th_r), [(0, 0), (8, 0), (8, 4), (0, 4)], M["ROOF_GRAVEL"])
    ab.add_quad(pv_pt(28.5, 8.8, z_re), pv_pt(-7.0, 8.8, z_rw), pv_pt(-7.0, -7.2, z_rw), pv_pt(28.5, -7.2, z_re), [(0, 0), (8, 0), (8, 4), (0, 4)], M["CONC_LIGHT"])
    # Bold light-grey cantilever fascia edges (+n south, +u east, -u west, -n north)
    ab.add_quad(pv_pt(-7.0, 8.8, z_rw), pv_pt(28.5, 8.8, z_re), pv_pt(28.5, 8.8, z_re + th_r), pv_pt(-7.0, 8.8, z_rw + th_r), [(0, 0), (10, 0), (10, 0.3), (0, 0.3)], M["CONC_LIGHT"])
    ab.add_quad(pv_pt(28.5, 8.8, z_re), pv_pt(28.5, -7.2, z_re), pv_pt(28.5, -7.2, z_re + th_r), pv_pt(28.5, 8.8, z_re + th_r), [(0, 0), (5, 0), (5, 0.3), (0, 0.3)], M["CONC_LIGHT"])
    ab.add_quad(pv_pt(-7.0, -7.2, z_rw), pv_pt(-7.0, 8.8, z_rw), pv_pt(-7.0, 8.8, z_rw + th_r), pv_pt(-7.0, -7.2, z_rw + th_r), [(0, 0), (5, 0), (5, 0.3), (0, 0.3)], M["CONC_LIGHT"])
    # Exterior galvanized steel stair on west transition (step_58_shot_1.png!)
    ab.add_obox(pv_c, pv_u, pv_n, -8.2, -6.6, 6.5, 8.2, pv_zg, pv_zg + 4.4, M["GALV_STEEL"], uv=2.0)
    # Street-facing "GenoHotel BAUNATAL" sign facing Bahnhofstrasse
    ab.add_sign_plate(pv_c + pv_u * 23.0 + pv_n * 6.95 + UP * (pv_zg + 5.8), pv_u, pv_n, 4.4, 1.5, Z1_SIGN_UVS["genohotel_logo"], M["SIGN_ATLAS"], M["WHITE_FASCIA"])
    zb.record_collision(boxes, "genohotel_sw_glass_pavilion", "hotel", pv_cx, pv_cz, pv_L, pv_W, pv_yaw, pv_ymin, 9.5)

    # D. Western GenoHotel Annex Buildings inside Z1 (x in [-456..-422], z in [-460..-395])
    for ai, (ax, az, aL, aW, ayaw) in enumerate([(-441.5, -439.0, 36.0, 14.0, 0.62), (-447.0, -408.0, 30.0, 13.5, 0.62)]):
        au, an = zb.yaw_axes(ayaw)
        aymin, aymax = zb.min_corner_y(ts, ax, az, aL, aW, ayaw)
        ac = Vector((ax - anc_x, -(az - anc_z), 0.0))
        ab.add_obox(ac, au, an, -0.5 * aL, 0.5 * aL, -0.5 * aW, 0.5 * aW, aymin - ts.anc_y - 1.85, aymax - ts.anc_y + 8.4, M["STUCCO_WHITE"], uv=4.0)
        zb.add_pitched_gable_roof(ab, ac, au, an, aL, aW, aymax - ts.anc_y + 8.4, aymax - ts.anc_y + 10.6, M["ROOF_DARK"], M["STUCCO_WHITE"], M["CHARCOAL_CLAD"])
        orig = ac + an * (0.5 * aW + 0.02) + UP * (aymax - ts.anc_y)
        for fi, (wz0, wz1) in enumerate([(1.0, 2.6), (4.0, 5.6), (6.6, 8.0)]):
            for bi in range(6):
                bx0 = -0.5 * aL + 2.0 + bi * ((aL - 4.0) / 6.0)
                twk.add_tha7_recessed_window(ab, orig, au, bx0, bx0 + 2.4, wz0, wz1, M["WIN_THA7"], M["WHITE_FASCIA"], M["GALV_STEEL"], seed=995 + ai * 30 + bi, kind="residential", mode="surface", frame_mat=M["WHITE_FASCIA"])
        zb.record_collision(boxes, f"genohotel_west_annex_{ai+1}", "hotel", ax, az, aL, aW, ayaw, aymin, 10.6)

    # E. GenoHotel 1.3m Clipped Privet Hedges along Schulze-Delitzsch-Strasse frontage (1:1 step_53_shot_1.png!)
    for h_cx, h_cz, h_L, h_yaw in [
        (-378.0, -492.0, 24.0, 1.48),
        (-374.5, -456.0, 28.0, 1.48),
        (-369.5, -418.0, 28.0, 1.44),
        (-365.5, -384.0, 20.0, 1.44),
    ]:
        _add_hedge_box(ab, ts, asph, h_cx, h_cz, h_L, 1.05, h_yaw, 1.32, M["HEDGE_IVY"])

    # 2. ALL 150 Unmodeled West-Side (Glatzer Str / Kieler Str) & North-Side (Altenritter / Krauthoefe / Im Kamp) Houses!
    wn_bldgs = sec["west_north_buildings"]
    for idx, b in enumerate(wn_bldgs):
        seed = 3000 + idx * 19
        zb.add_german_building(ab, ts, M, b, seed, boxes, idx_in_group=idx)
        # Glatzer Strasse front driveways & galvanized/white fences (step_63_shot_1/2.png!)
        if b["style"] in ("glatzer_house", "glatzer_wood_gable") and idx % 2 == 0:
            hx, hz = b["cx"] + 5.5, b["cz"]
            if not asph.hits(hx, hz, pad_m=1.0):
                _add_hedge_box(ab, ts, asph, hx, hz, 4.5, 0.65, 0.0, 0.95, M["HEDGE_IVY"])

    print(f"  Built GenoHotel Baunatal + {len(wn_bldgs)} West/North individual buildings.")
    ab.to_object("bz_z1_genohotel_west_houses", mats)
    return zb.export_and_validate_sector_glb("bz_z1_genohotel_west_houses")


# ==============================================================================
# SECTOR 4: ROUNDABOUTS + OVERPASS + FAN PARKING + NOISE WALL + ROAD VERGES
# ==============================================================================
def _add_vw_beetle_sculpture(ab, center, yaw_rad, mat_paint, mat_dark, scale=1.0):
    """
    Sleek curved half-buried VW Beetle sculpture for NW Roundabout (1:1 step_21_shot_1.png!).
    Clean rounded arched Beetle silhouette with flush tinted window strip & curved fenders.
    """
    u, n = zb.yaw_axes(yaw_rad)
    # 13-point smooth Beetle dome profile (x along length, z height, w_frac half-width taper)
    prof = [
        (-1.85, -0.15, 0.84), (-1.78, 0.36, 0.96), (-1.45, 0.60, 0.98),
        (-1.02, 0.72, 0.96), (-0.68, 1.18, 0.80), (-0.22, 1.38, 0.74),
        ( 0.28, 1.36, 0.74), ( 0.78, 1.16, 0.80), ( 1.24, 0.74, 0.94),
        ( 1.62, 0.56, 0.96), ( 1.84, 0.24, 0.90), ( 1.85, -0.15, 0.82),
    ]
    prof = [(x * scale, z * scale, wf) for x, z, wf in prof]
    hw = 0.82 * scale
    for i in range(len(prof) - 1):
        x0, z0, wf0 = prof[i]
        x1, z1, wf1 = prof[i + 1]
        w0, w1 = hw * wf0, hw * wf1
        p00 = center + u * x0 - n * w0 + UP * z0
        p01 = center + u * x0 + n * w0 + UP * z0
        p10 = center + u * x1 - n * w1 + UP * z1
        p11 = center + u * x1 + n * w1 + UP * z1
        # Windshield (seg 3) and rear glass (seg 7) use dark matte glazing flush on the slope!
        seg_mat = mat_dark if i in (3, 7) else mat_paint
        ab.add_quad(p00, p10, p11, p01, [(0, 0), (1, 0), (1, 1), (0, 1)], seg_mat, smooth=True)
        # Side curved hull down to base (-0.15m embedded cleanly into grass dome!)
        b01 = center + u * x0 + n * hw - UP * (0.15 * scale)
        b11 = center + u * x1 + n * hw - UP * (0.15 * scale)
        b00 = center + u * x0 - n * hw - UP * (0.15 * scale)
        b10 = center + u * x1 - n * hw - UP * (0.15 * scale)
        side_mat = mat_dark if i in (4, 5, 6) else mat_paint
        if i in (4, 5, 6):
            # Lower door painted, upper side window dark flush!
            m01 = center + u * x0 + n * (hw * 0.94) + UP * (0.72 * scale)
            m11 = center + u * x1 + n * (hw * 0.94) + UP * (0.72 * scale)
            m00 = center + u * x0 - n * (hw * 0.94) + UP * (0.72 * scale)
            m10 = center + u * x1 - n * (hw * 0.94) + UP * (0.72 * scale)
            ab.add_quad(b01, b11, m11, m01, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_paint, smooth=True)
            ab.add_quad(m01, m11, p11, p01, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_dark, smooth=True)
            ab.add_quad(b10, b00, m00, m10, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_paint, smooth=True)
            ab.add_quad(m10, m00, p00, p10, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_dark, smooth=True)
        else:
            ab.add_quad(b01, b11, p11, p01, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_paint, smooth=True)
            ab.add_quad(b10, b00, p00, p10, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_paint, smooth=True)
    # Rounded front & rear Beetle wheel-arch fender bulges
    for fx in (-1.18 * scale, 1.12 * scale):
        ab.add_obox(center, u, n, fx - 0.42 * scale, fx + 0.42 * scale, -hw * 1.06, hw * 1.06, -0.10 * scale, 0.44 * scale, mat_paint, uv=1.0)


def build_sector_4_streetscape(sec, asph, boxes):
    print("\n=== BUILDING SECTOR 4: bz_z1_streetscape_roundabouts ===")
    zb.clear_scene()
    anc_x, anc_z = float(sec["anchor"][0]), float(sec["anchor"][1])
    ts = fsu.FSBSurfaceSampler(rc.ZONES["Z1"]["tiles"], anc_x, anc_z, roi=ROI_Z1)
    mats, M = zb.create_z1_materials()
    ab = zb.ArchBuilder()
    u0, n0 = zb.yaw_axes(0.0)

    # 1. NW VW-BEETLE ROUNDABOUT ((-359.11, -707.47), 1:1 step_21_shot_1.png!)
    rb1 = sec["roundabouts"]["nw_vw_beetle"]
    r1x, r1z, r1_ap, r1_wl = rb1["cx"], rb1["cz"], rb1["r_apron"], rb1["r_wall"]
    # Sloped dark cobblestone apron (r=r1_wl .. r1_ap) strictly inside live asphalt!
    n_seg = 36
    for i in range(n_seg):
        a0 = 2.0 * math.pi * i / n_seg
        a1 = 2.0 * math.pi * (i + 1) / n_seg
        ox0, oz0 = r1x + r1_ap * math.cos(a0), r1z + r1_ap * math.sin(a0)
        ox1, oz1 = r1x + r1_ap * math.cos(a1), r1z + r1_ap * math.sin(a1)
        ix0, iz0 = r1x + r1_wl * math.cos(a0), r1z + r1_wl * math.sin(a0)
        ix1, iz1 = r1x + r1_wl * math.cos(a1), r1z + r1_wl * math.sin(a1)
        p_o0 = zb.world_to_local(ts, ox0, oz0, dz=0.04, mode="max_ground")
        p_o1 = zb.world_to_local(ts, ox1, oz1, dz=0.04, mode="max_ground")
        p_i0 = zb.world_to_local(ts, ix0, iz0, dz=0.22, mode="max_ground")
        p_i1 = zb.world_to_local(ts, ix1, iz1, dz=0.22, mode="max_ground")
        if (p_o1 - p_o0).cross(p_i0 - p_o0).z < 0:
            ab.add_quad(p_o0, p_i0, p_i1, p_o1, [(0, 0), (1, 0), (1, 1), (0, 1)], M["COBBLE"])
        else:
            ab.add_quad(p_o0, p_o1, p_i1, p_i0, [(0, 0), (1, 0), (1, 1), (0, 1)], M["COBBLE"])
        # Curved warm stone block retaining wall ring (h=+0.62m above apron; strictly OUTWARD radial normal!)
        w_t0 = p_i0 + UP * 0.58
        w_t1 = p_i1 + UP * 0.58
        ab.add_quad(p_i1, p_i0, w_t0, w_t1, [(i * 0.6, 0), ((i + 1) * 0.6, 0), ((i + 1) * 0.6, 0.35), (i * 0.6, 0.35)], M["STONE_WALL"])
    # Domed bright green grass central mound (3 radial rings smoothly rising to +1.65m at center!)
    r1_c = zb.world_to_local(ts, r1x, r1z, dz=1.65, mode="max_ground")
    rings = [(r1_wl, 0.78), (r1_wl * 0.66, 1.32), (r1_wl * 0.32, 1.58)]
    ring_verts = []
    for rad, h_off in rings:
        rv = []
        for i in range(n_seg):
            a = 2.0 * math.pi * i / n_seg
            rv.append(zb.world_to_local(ts, r1x + rad * math.cos(a), r1z + rad * math.sin(a), dz=h_off, mode="max_ground"))
        ring_verts.append(rv)
    for ri in range(len(rings) - 1):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            q0, q1, q2, q3 = ring_verts[ri][i], ring_verts[ri][j], ring_verts[ri + 1][j], ring_verts[ri + 1][i]
            if (q1 - q0).cross(q3 - q0).z < 0:
                q0, q1, q2, q3 = q3, q2, q1, q0
            ab.add_quad(q0, q1, q2, q3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["LAWN_GREEN"], smooth=True)
    for i in range(n_seg):
        j = (i + 1) % n_seg
        v1, v2 = ring_verts[-1][i], ring_verts[-1][j]
        if (v1 - r1_c).cross(v2 - r1_c).z < 0:
            v1, v2 = v2, v1
        ab.add_tri(r1_c, v1, v2, [(0.5, 0.5), (1, 0.5), (0.5, 1)], M["LAWN_GREEN"], smooth=True)

    # Iconic Rectangular Open-Frame Concrete Portal Monolith centered on VW Roundabout! (step_21_shot_1.png!)
    pu, pn = zb.yaw_axes(0.35)
    ab.add_obox(r1_c - UP * 0.35, pu, pn, -1.65, -0.95, -0.42, 0.42, 0.0, 3.15, M["CONC_DARK"], uv=2.0)  # Left pillar
    ab.add_obox(r1_c - UP * 0.35, pu, pn, 0.95, 1.65, -0.42, 0.42, 0.0, 3.15, M["CONC_DARK"], uv=2.0)   # Right pillar
    ab.add_obox(r1_c - UP * 0.35, pu, pn, -1.65, 1.65, -0.42, 0.42, 2.45, 3.15, M["CONC_DARK"], uv=2.0)  # Top lintel
    ab.add_obox(r1_c - UP * 0.35, pu, pn, -1.65, 1.65, -0.42, 0.42, 0.0, 0.45, M["CONC_DARK"], uv=2.0)   # Base sill
    # 3 Stylized Painted Half-Buried VW Beetle Sculptures (Cream-Yellow, Silver-White, Sky-Blue — step_21_shot_1.png!)
    beetle_specs = [
        (-4.2,  1.2, 0.55, M["BEETLE_YELLOW"]),
        ( 0.2,  4.4, 1.45, M["BEETLE_SILVER"]),
        ( 4.3,  1.8, 2.35, M["BEETLE_BLUE"]),
    ]
    for dx, dz, byaw, bmat in beetle_specs:
        bc = zb.world_to_local(ts, r1x + dx, r1z + dz, dz=1.08, mode="max_ground")
        _add_vw_beetle_sculpture(ab, bc, byaw, bmat, M["CHARCOAL_CLAD"], scale=0.88)
    zb.record_collision(boxes, "nw_vw_beetle_roundabout", "roundabout_island", r1x, r1z, r1_wl * 2.0, r1_wl * 2.0, 0.0, ts.hgt_at(r1x, r1z), 4.8)

    # 2. NE STONE-WALL ROUNDABOUT ((-115.83, -676.78), 1:1 step_28_shot_1.png & step_33_shot_1.png!)
    rb2 = sec["roundabouts"]["ne_stone_wall"]
    r2x, r2z, r2_ap, r2_wl = rb2["cx"], rb2["cz"], rb2["r_apron"], rb2["r_wall"]
    for i in range(n_seg):
        a0 = 2.0 * math.pi * i / n_seg
        a1 = 2.0 * math.pi * (i + 1) / n_seg
        ox0, oz0 = r2x + r2_ap * math.cos(a0), r2z + r2_ap * math.sin(a0)
        ox1, oz1 = r2x + r2_ap * math.cos(a1), r2z + r2_ap * math.sin(a1)
        ix0, iz0 = r2x + r2_wl * math.cos(a0), r2z + r2_wl * math.sin(a0)
        ix1, iz1 = r2x + r2_wl * math.cos(a1), r2z + r2_wl * math.sin(a1)
        p_o0 = zb.world_to_local(ts, ox0, oz0, dz=0.04, mode="max_ground")
        p_o1 = zb.world_to_local(ts, ox1, oz1, dz=0.04, mode="max_ground")
        p_i0 = zb.world_to_local(ts, ix0, iz0, dz=0.20, mode="max_ground")
        p_i1 = zb.world_to_local(ts, ix1, iz1, dz=0.20, mode="max_ground")
        if (p_o1 - p_o0).cross(p_i0 - p_o0).z < 0:
            ab.add_quad(p_o0, p_i0, p_i1, p_o1, [(0, 0), (1, 0), (1, 1), (0, 1)], M["COBBLE"])
        else:
            ab.add_quad(p_o0, p_o1, p_i1, p_i0, [(0, 0), (1, 0), (1, 1), (0, 1)], M["COBBLE"])
        # Curved dry-laid stone retaining wall (h=+0.82m; strictly OUTWARD radial normal!)
        w_t0 = p_i0 + UP * 0.82
        w_t1 = p_i1 + UP * 0.82
        ab.add_quad(p_i1, p_i0, w_t0, w_t1, [(i * 0.65, 0), ((i + 1) * 0.65, 0), ((i + 1) * 0.65, 0.50), (i * 0.65, 0.50)], M["STONE_WALL"])
    # Clean mulch/soil bed inside dry-stone wall + low clipped shrub cushions & basalt boulders (ZERO trees!)
    r2_c = zb.world_to_local(ts, r2x, r2z, dz=1.22, mode="max_ground")
    r2_ring = [zb.world_to_local(ts, r2x + r2_wl * math.cos(2 * math.pi * i / n_seg), r2z + r2_wl * math.sin(2 * math.pi * i / n_seg), dz=0.98, mode="max_ground") for i in range(n_seg)]
    for i in range(n_seg):
        j = (i + 1) % n_seg
        v1, v2 = r2_ring[i], r2_ring[j]
        if (v1 - r2_c).cross(v2 - r2_c).z < 0:
            v1, v2 = v2, v1
        ab.add_tri(r2_c, v1, v2, [(0.5, 0.5), (1, 0.5), (0.5, 1)], M["MULCH_SOIL"])
    # Low sculptural clipped shrub mounds (h <= 1.35m, 0 trunks, 0 trees!) + dark boulders
    for sx, sz, sr, sh in [(0.0, 0.0, 3.6, 1.25), (-3.8, -2.4, 2.2, 0.95), (3.8, -2.2, 2.3, 1.0), (-3.2, 3.2, 2.1, 0.85), (3.4, 2.9, 2.2, 0.95)]:
        sc = zb.world_to_local(ts, r2x + sx, r2z + sz, dz=0.95, mode="max_ground")
        ab.add_cylinder(sc, sr, sr * 0.68, sh, 10, M["HEDGE_IVY"], cap_top=True, smooth=True)
    for bx, bz in [(-5.8, 0.5), (5.6, -0.8), (0.5, 5.5), (-1.2, -5.8)]:
        bc = zb.world_to_local(ts, r2x + bx, r2z + bz, dz=0.90, mode="max_ground")
        ab.add_cylinder(bc, 0.72, 0.45, 0.52, 7, M["BOULDER_DARK"], cap_top=True, smooth=False)
    # Roadside dark boulders near NE roundabout approach verges (step_28_shot_1.png!)
    for bx, bz in [(-132.0, -668.0), (-99.0, -668.5), (-102.0, -687.0)]:
        if not asph.hits(bx, bz, pad_m=0.8):
            bc = zb.world_to_local(ts, bx, bz, dz=-0.10, mode="max_ground")
            ab.add_cylinder(bc, 0.70, 0.48, 0.55, 7, M["BOULDER_DARK"], cap_top=True, smooth=False)
    zb.record_collision(boxes, "ne_stone_wall_roundabout", "roundabout_island", r2x, r2z, r2_wl * 2.0, r2_wl * 2.0, 0.0, ts.hgt_at(r2x, r2z), 2.4)

    # 3. ALTENRITTER STRASSE WEST PEDESTRIAN OVERPASS (x=-218.0, clearance >= 5.6m! step_23_shot_2.png!)
    # Find road edges at x=-218.0
    ov_x = -218.0
    ov_edges = [e for e in sec["alt_west_edges"] if abs(e["x"] - ov_x) < 6.0]
    if ov_edges:
        zn_ov = min(e["zn"] for e in ov_edges)
        zs_ov = max(e["zs"] for e in ov_edges)
    else:
        zn_ov, zs_ov = -683.5, -676.5
    z_mid_ov = 0.5 * (zn_ov + zs_ov)
    y_road_ov = ts.surface_y(ov_x, z_mid_ov, mode="road")
    z_deck = (y_road_ov - ts.anc_y) + 5.75  # 5.75 m clear headroom above asphalt!
    span_n = zn_ov - 4.2
    span_s = zs_ov + 4.2
    span_l = span_s - span_n
    ov_c = Vector((ov_x - anc_x, -(z_mid_ov - anc_z), 0.0))
    # Concrete abutment piers strictly >= 3.2 m outside live asphalt!
    for pz in (span_n + 0.6, span_s - 0.6):
        if not asph.hits(ov_x, pz, pad_m=1.2):
            pc = zb.world_to_local(ts, ov_x, pz, dz=-1.4, mode="hgt")
            h_pier = z_deck - pc.z + 0.10
            ab.add_obox(pc, u0, n0, -1.65, 1.65, -0.70, 0.70, 0.0, h_pier, M["CONC_LIGHT"], uv=2.5)
            zb.record_collision(boxes, f"altenritter_overpass_pier_{int(abs(pz))}", "bridge_pier", ov_x, pz, 3.3, 1.4, 0.0, ts.hgt_at(ov_x, pz), h_pier)
    # Sleek concrete/steel pedestrian deck beam & galvanized side railings (at z_deck = +5.75m!)
    ab.add_obox(ov_c, u0, n0, -1.75, 1.75, -0.5 * span_l, 0.5 * span_l, z_deck, z_deck + 0.55, M["CONC_LIGHT"], uv=3.0, skip_bottom=False)
    ab.add_obox(ov_c, u0, n0, -1.82, -1.68, -0.5 * span_l, 0.5 * span_l, z_deck + 0.55, z_deck + 1.68, M["GALV_STEEL"], uv=2.0)
    ab.add_obox(ov_c, u0, n0, 1.68, 1.82, -0.5 * span_l, 0.5 * span_l, z_deck + 0.55, z_deck + 1.68, M["GALV_STEEL"], uv=2.0)
    # Approach ramp embankments sloping gently into north & south hill banks
    for sgn, pz_start in [(-1.0, span_n), (1.0, span_s)]:
        pz_end = pz_start + sgn * 14.0
        p0 = Vector((ov_x - anc_x, -(pz_start - anc_z), z_deck))
        p1 = zb.world_to_local(ts, ov_x, pz_end, dz=0.1, mode="hgt")
        ab.add_quad(p0 - u0 * 1.65 + UP * 0.55, p0 + u0 * 1.65 + UP * 0.55, p1 + u0 * 1.65 + UP * 0.25, p1 - u0 * 1.65 + UP * 0.25, [(0, 0), (1, 0), (1, 4), (0, 4)], M["ASPH_PARK"])

    # 4. ALTENRITTER STRASSE WEST VERGES (NO fake curbs/sidewalks — Leitpfosten + 60 sign! step_19_shot_1.png!)
    aw = sec["alt_west_edges"]
    for idx, e in enumerate(aw):
        if idx % 4 == 0:
            _add_leitpfosten(ab, ts, asph, e["x"], e["zn"] - 1.35, 0.0, M)
            _add_leitpfosten(ab, ts, asph, e["x"], e["zs"] + 1.35, math.pi, M)
    if aw:
        _add_sign_post(ab, ts, asph, aw[1]["x"], aw[1]["zn"] - 1.8, -math.pi * 0.5, "speed_60", 0.65, 0.65, M)

    # 5. ALTENRITTER STRASSE EAST GUARDRAILS & BLUE BAUNA BRIDGE PARAPET (1:1 step_33.png & step_41_shot_2.png!)
    ae = sec["alt_east_edges"]
    for side_key, dz_off in [("zn", -1.25), ("zs", 1.25)]:
        pts = [(e["x"], e[side_key] + dz_off) for e in ae]
        for i in range(len(pts) - 1):
            x0, z0 = pts[i]
            x1, z1 = pts[i + 1]
            if asph.hits(x0, z0, pad_m=0.35) or asph.hits(x1, z1, pad_m=0.35):
                continue
            seg_l = math.hypot(x1 - x0, z1 - z0)
            if seg_l < 0.5 or seg_l > 16.0:
                continue
            u_g = Vector(((x1 - x0) / seg_l, -(z1 - z0) / seg_l, 0.0)).normalized()
            n_g = u_g.cross(UP).normalized()
            b0 = zb.world_to_local(ts, x0, z0, dz=0.0, mode="max_ground")
            b1 = zb.world_to_local(ts, x1, z1, dz=0.0, mode="max_ground")
            mid_x = 0.5 * (x0 + x1)
            is_bridge = (-12.0 <= mid_x <= 32.0)  # Blue-grey steel bridge parapet over Bauna crossing (step_41_shot_2.png!)
            if is_bridge:
                ab.add_obox(0.5 * (b0 + b1), u_g, n_g, -0.5 * seg_l, 0.5 * seg_l, -0.06, 0.06, 0.0, 1.12, M["BRIDGE_BLUE"], uv=2.0)
                ab.add_obox(0.5 * (b0 + b1), u_g, n_g, -0.5 * seg_l, 0.5 * seg_l, -0.09, 0.09, 1.08, 1.18, M["BRIDGE_BLUE"], uv=2.0)
            else:
                # Galvanized W-beam steel guardrail + C-posts!
                ab.add_obox(b0 - UP * 0.12, u_g, n_g, -0.04, 0.04, -0.05, 0.05, 0.0, 0.82, M["GALV_STEEL"], uv=1.0)
                ab.add_quad(
                    b0 + UP * 0.42 + n_g * 0.07, b1 + UP * 0.42 + n_g * 0.07,
                    b1 + UP * 0.74 + n_g * 0.07, b0 + UP * 0.74 + n_g * 0.07,
                    [(0, 0), (seg_l / 2.0, 0), (seg_l / 2.0, 0.4), (0, 0.4)], M["GALV_STEEL"],
                )
                ab.add_quad(
                    b1 + UP * 0.42 - n_g * 0.07, b0 + UP * 0.42 - n_g * 0.07,
                    b0 + UP * 0.74 - n_g * 0.07, b1 + UP * 0.74 - n_g * 0.07,
                    [(0, 0), (seg_l / 2.0, 0), (seg_l / 2.0, 0.4), (0, 0.4)], M["GALV_STEEL"],
                )
                ab.add_quad(
                    b0 + UP * 0.74 - n_g * 0.07, b1 + UP * 0.74 - n_g * 0.07,
                    b1 + UP * 0.74 + n_g * 0.07, b0 + UP * 0.74 + n_g * 0.07,
                    [(0, 0), (seg_l / 2.0, 0), (seg_l / 2.0, 0.2), (0, 0.2)], M["GALV_STEEL"],
                )
    # Caution "Strassenschaeden" sign on south verge east of NE roundabout (step_41_shot_2.png!)
    for e in ae:
        if -55.0 <= e["x"] <= -45.0:
            _add_sign_post(ab, ts, asph, e["x"], e["zs"] + 2.2, math.pi * 0.5, "caution_road", 0.72, 0.85, M)
            break

    # 6. FAN-SHAPED PARKSTADION PARKING (8 enclosed non-asphalt terrace islands, 0 road hits! step_53_shot_2.png!)
    for isl_idx, isl in enumerate(sec["fan_islands"]):
        sl = isl["slices"]
        if len(sl) < 3:
            continue
        # Each terrace slice: [wx, zn, zs]. North bay (zn..zn+4.8m), center grass divider strip, south bay (zs-4.8m..zs)!
        n_edge = [(s[0], s[1]) for s in sl]
        s_edge = [(s[0], s[2]) for s in sl]
        m_n = [(s[0], min(s[2] - 0.5, s[1] + min(4.6, 0.40 * (s[2] - s[1])))) for s in sl]
        m_s = [(s[0], max(s[1] + 0.5, s[2] - min(4.6, 0.40 * (s[2] - s[1])))) for s in sl]
        # North & south parking bay strips (asphalt/pavers) + center grass divider strip (0 trees!)
        _add_terrain_strip(ab, ts, asph, n_edge, m_n, M["ASPH_PARK"], dz=0.04, uv_scale=4.5, check_asph=True)
        _add_terrain_strip(ab, ts, asph, m_n, m_s, M["LAWN_GREEN"], dz=0.14, uv_scale=4.0, check_asph=True)
        _add_terrain_strip(ab, ts, asph, m_s, s_edge, M["ASPH_PARK"], dz=0.04, uv_scale=4.5, check_asph=True)
        # Perimeter granite curbs + perpendicular white parking stall lines (2.5m spacing!)
        for i in range(len(sl) - 1):
            wx0, zn0, zs0 = sl[i]
            wx1, zn1, zs1 = sl[i + 1]
            # Curbs along grass divider edges
            for c_pts in [(m_n[i], m_n[i + 1]), (m_s[i], m_s[i + 1])]:
                if asph.quad_hits([c_pts[0], c_pts[1]], pad_m=0.35):
                    continue
                p0 = zb.world_to_local(ts, c_pts[0][0], c_pts[0][1], dz=0.04, mode="max_ground")
                p1 = zb.world_to_local(ts, c_pts[1][0], c_pts[1][1], dz=0.04, mode="max_ground")
                d = p1 - p0
                if d.length > 0.3:
                    ug = d.normalized()
                    ng = ug.cross(UP).normalized()
                    ab.add_obox(0.5 * (p0 + p1), ug, ng, -0.5 * d.length, 0.5 * d.length, -0.10, 0.10, 0.0, 0.14, M["CURB_GRANITE"], uv=1.5)
            # Crisp white perpendicular parking stall stripes
            if i % 1 == 0 and (zs0 - zn0) >= 6.0:
                for p_a, p_b in [((wx0, zn0 + 0.3), (wx0, m_n[i][1] - 0.2)), ((wx0, m_s[i][1] + 0.2), (wx0, zs0 - 0.3))]:
                    if asph.quad_hits([p_a, p_b], pad_m=0.25):
                        continue
                    va = zb.world_to_local(ts, p_a[0], p_a[1], dz=0.06, mode="max_ground")
                    vb = zb.world_to_local(ts, p_b[0], p_b[1], dz=0.06, mode="max_ground")
                    ab.add_quad(va - u0 * 0.06, va + u0 * 0.06, vb + u0 * 0.06, vb - u0 * 0.06, [(0, 0), (1, 0), (1, 1), (0, 1)], M["STRIPE_WHITE"])
    # 4 Sleek White/Green EV Charging Station Bollards near Parkstadion fan parking south entrance
    for ev_i, (ex, ez) in enumerate([(-210.0, -392.0), (-205.5, -392.0), (-201.0, -392.0), (-196.5, -392.0)]):
        if not asph.hits(ex, ez, pad_m=0.6):
            ec = zb.world_to_local(ts, ex, ez, dz=-0.10, mode="max_ground")
            ab.add_obox(ec, u0, n0, -0.22, 0.22, -0.16, 0.16, 0.0, 1.55, M["WHITE_FASCIA"], uv=1.0)
            ab.add_obox(ec, u0, n0, -0.23, 0.23, -0.17, 0.17, 1.28, 1.50, M["EV_GREEN"], uv=1.0)
    # Parkstadion South Driveway Concrete Splitter Island & Signs (step_88_shot_1.png!)
    sp_ix, sp_iz = -149.5, -369.5
    if not asph.hits(sp_ix, sp_iz, pad_m=0.4):
        sc = zb.world_to_local(ts, sp_ix, sp_iz, dz=0.0, mode="max_ground")
        ab.add_obox(sc, u0, n0, -0.95, 0.95, -4.2, 4.2, -0.15, 0.16, M["CURB_GRANITE"], uv=2.0)
        _add_sign_post(ab, ts, asph, sp_ix, sp_iz + 3.2, 0.0, "z222_right", 0.58, 0.58, M, pole_h=2.1)
        _add_sign_post(ab, ts, asph, sp_ix, sp_iz - 2.6, math.pi, "z205_yield", 0.70, 0.65, M, pole_h=2.5)

    # 7. SCHULZE-DELITZSCH-STRASSE VERGES, BIKE PATH, 4-WAY JUNCTION & 2.2m IVY NOISE BARRIER WALL!
    # North section (z in -685..-370): NW paver sidewalk + Leitpfosten; NE Leitpfosten + parallel dark asphalt bike path!
    sn = sec["sds_north_edges"]
    nw_l = [(e["xw"] - 3.6, e["z"]) for e in sn]
    nw_r = [(e["xw"] - 1.3, e["z"]) for e in sn]
    _add_terrain_strip(ab, ts, asph, nw_l, nw_r, M["PAVER_COURT"], dz=0.04, uv_scale=3.0, check_asph=True)
    ne_l = [(e["xe"] + 2.8, e["z"]) for e in sn]
    ne_r = [(e["xe"] + 5.0, e["z"]) for e in sn]
    _add_terrain_strip(ab, ts, asph, ne_l, ne_r, M["ASPH_PARK"], dz=0.04, uv_scale=4.0, check_asph=True)
    for idx, e in enumerate(sn):
        if idx % 4 == 0:
            _add_leitpfosten(ab, ts, asph, e["xw"] - 1.0, e["z"], math.pi * 0.5, M)
            _add_leitpfosten(ab, ts, asph, e["xe"] + 1.1, e["z"], -math.pi * 0.5, M)

    # 4-Way Signalized Junction (Bahnhofstr / Schulze-Delitzsch-Str / FEA, step_58_shot_1/2.png!)
    junc_poles = [(-350.0, -345.0), (-320.0, -345.0), (-352.0, -370.0), (-318.0, -370.0)]
    for jx, jz in junc_poles:
        if not asph.hits(jx, jz, pad_m=0.6):
            jc = zb.world_to_local(ts, jx, jz, dz=-0.15, mode="max_ground")
            ab.add_cylinder(jc, 0.08, 0.06, 5.2, 8, M["GALV_STEEL"], cap_top=True, smooth=False)
            # 3-lens vertical traffic signal box (matte dark charcoal, 0 baked emissive!)
            ab.add_obox(jc, u0, n0, -0.18, 0.18, -0.18, 0.18, 2.55, 3.60, M["CHARCOAL_CLAD"], uv=1.0)
    # 2 German Schaltkasten utility cabinets (step_58_shot_1/2.png!)
    for kx, kz in [(-356.0, -346.0), (-314.0, -344.0)]:
        if not asph.hits(kx, kz, pad_m=0.6):
            kc = zb.world_to_local(ts, kx, kz, dz=-0.12, mode="max_ground")
            ab.add_obox(kc, u0, n0, -0.68, 0.68, -0.26, 0.26, 0.0, 1.32, M["CONC_LIGHT"], uv=1.5)
    _add_sign_post(ab, ts, asph, -348.0, -372.0, 0.0, "st_bahnhof", 1.15, 0.28, M, pole_h=2.9)
    _add_sign_post(ab, ts, asph, -315.0, -347.0, 0.0, "st_fea", 1.25, 0.28, M, pole_h=2.9)

    # South-West Noise Barrier Wall (Laermschutzwand) along Glatzer Strasse (1:1 step_68_shot_2.png!)
    # ~2.2 m tall ribbed precast concrete bottom + weathered vertical timber top + draped green ivy clusters!
    ss = sec["sds_south_edges"]
    wall_pts = []
    for e in ss:
        wx = e["xw"] - 2.35
        wz = e["z"]
        if not asph.hits(wx, wz, pad_m=0.55) and wz <= -184.0:
            wall_pts.append((wx, wz))
    for i in range(len(wall_pts) - 1):
        x0, z0 = wall_pts[i]
        x1, z1 = wall_pts[i + 1]
        seg_l = math.hypot(x1 - x0, z1 - z0)
        if seg_l < 0.8 or seg_l > 14.0:
            continue
        uw = Vector(((x1 - x0) / seg_l, -(z1 - z0) / seg_l, 0.0)).normalized()
        nw = uw.cross(UP).normalized()
        b0 = zb.world_to_local(ts, x0, z0, dz=-0.35, mode="max_ground")
        b1 = zb.world_to_local(ts, x1, z1, dz=-0.35, mode="max_ground")
        # 2.25m high two-tier noise barrier panel (v=0..1 maps concrete bottom -> timber top!)
        h_w = 2.55  # 0.35m embedded + 2.20m exposed
        ab.add_quad(b0 + nw * 0.14, b1 + nw * 0.14, b1 + nw * 0.14 + UP * h_w, b0 + nw * 0.14 + UP * h_w, [(0, 0), (seg_l / 2.2, 0), (seg_l / 2.2, 1.0), (0, 1.0)], M["NOISE_WALL"])
        ab.add_quad(b1 - nw * 0.14, b0 - nw * 0.14, b0 - nw * 0.14 + UP * h_w, b1 - nw * 0.14 + UP * h_w, [(0, 0), (seg_l / 2.2, 0), (seg_l / 2.2, 1.0), (0, 1.0)], M["NOISE_WALL"])
        ab.add_quad(b0 - nw * 0.14 + UP * h_w, b1 - nw * 0.14 + UP * h_w, b1 + nw * 0.14 + UP * h_w, b0 + nw * 0.14 + UP * h_w, [(0, 0), (seg_l, 0), (seg_l, 0.2), (0, 0.2)], M["CONC_LIGHT"])
        # Precast concrete H-post at panel seam
        ab.add_obox(b0, uw, nw, -0.14, 0.14, -0.20, 0.20, 0.0, h_w + 0.05, M["CONC_LIGHT"], uv=1.5)
        # Lush sculpted green ivy drapes clinging over ~65% of the noise barrier (step_68_shot_2.png!)
        if i % 3 != 1:
            ivy_h = 1.95 if (i % 2 == 0) else 2.28
            ab.add_obox(0.5 * (b0 + b1), uw, nw, -0.46 * seg_l, 0.46 * seg_l, -0.34, 0.36, 0.20, ivy_h + 0.35, M["HEDGE_IVY"], uv=1.8)
        # Emit collision segment for noise barrier wall
        mid_x, mid_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        zb.record_collision(boxes, f"sds_noise_wall_{i:02d}", "noise_wall", mid_x, mid_z, seg_l, 0.55, math.atan2(z1 - z0, x1 - x0), ts.hgt_at(mid_x, mid_z), 2.25)
    # SE Schulze-Delitzsch-Strasse Leitpfosten
    for idx, e in enumerate(ss):
        if idx % 4 == 0:
            _add_leitpfosten(ab, ts, asph, e["xe"] + 1.25, e["z"], -math.pi * 0.5, M)

    # 8. FRIEDRICH-EBERT-ALLEE WEST VERGES, EKS BUS BAY GUARDRAILS & PARKING BAYS!
    # A. EKS School Bus Bay Galvanized Vertical-Picket Pedestrian Guardrails (1:1 step_82_shot_1.png!)
    bus_rail_pts = []
    for wz in np.arange(-347.0, -296.0, 4.0):
        # Scan eastward from x=-236 to find east edge of EKS bus bay asphalt
        found_x = None
        for wx in np.arange(-235.0, -222.0, 0.5):
            if not asph.hits(wx, wz, pad_m=0.45) and asph.hits(wx - 2.0, wz, pad_m=0.0):
                found_x = wx + 0.45
                break
        if found_x is not None and not asph.hits(found_x, wz, pad_m=0.35):
            bus_rail_pts.append((found_x, wz))
    if len(bus_rail_pts) >= 2:
        _add_picket_fence(ab, ts, bus_rail_pts, 1.12, M["GALV_STEEL"], M["GALV_STEEL"], post_step=2.2, picket_step=0.22)
        # Yellow/green German Bus Stop "H" sign inside guardrail line (step_82_shot_1.png!)
        bx, bz = bus_rail_pts[min(3, len(bus_rail_pts) - 1)]
        _add_sign_post(ab, ts, asph, bx + 0.35, bz, math.pi * 0.5, "bus_h", 0.55, 0.55, M, pole_h=2.75)
    # Z283 No Stopping sign at EKS bus turnaround grass island (step_82_shot_1.png!)
    _add_sign_post(ab, ts, asph, -242.0, -346.0, 0.0, "z283_nostop", 0.62, 0.62, M, pole_h=2.45)

    # B. Subtle flush Red Two-Way Cycle Path accents on verges right next to EKS bus mouth & Parkstadion drive
    # Strictly outside live asphalt so road_hits == 0!
    for cy_x0, cy_x1, cy_z0, cy_z1 in [
        (-258.0, -242.0, -352.0, -349.8),  # West of EKS bus mouth
        (-226.0, -206.0, -352.0, -349.8),  # East of EKS bus mouth
        (-182.0, -162.0, -361.8, -359.6),  # West of Parkstadion south drive
        (-138.0, -118.0, -361.8, -359.6),  # East of Parkstadion south drive
    ]:
        xs = np.linspace(cy_x0, cy_x1, 6)
        _add_terrain_strip(ab, ts, asph, [(x, cy_z0) for x in xs], [(x, cy_z1) for x in xs], M["CYCLE_RED"], dz=0.045, uv_scale=3.0, check_asph=True)

    # C. Friedrich-Ebert-Allee #20-#27 Perpendicular & Parallel Parking Bays + Granite Curbs + Stall Lines!
    fea_e = sec["fea_edges"]
    # Perpendicular parking bays along #27-#21 (x in [-42..+40]) & parallel bays along #20 (x in [+58..+135])
    bay_27 = [e for e in fea_e if -42.0 <= e["x"] <= 40.0]
    if len(bay_27) >= 2:
        _add_terrain_strip(ab, ts, asph, [(e["x"], e["zs"] + 0.45) for e in bay_27], [(e["x"], e["zs"] + 5.1) for e in bay_27], M["ASPH_PARK"], dz=0.035, uv_scale=4.0, check_asph=True)
        # White perpendicular parking stall stripes & curb tree pits (0 trees!)
        for e in bay_27:
            for ox in (0.0, 2.5):
                sx = e["x"] + ox
                z_a, z_b = e["zs"] + 0.65, e["zs"] + 4.85
                if not asph.quad_hits([(sx, z_a), (sx, z_b)], pad_m=0.25):
                    va = zb.world_to_local(ts, sx, z_a, dz=0.055, mode="max_ground")
                    vb = zb.world_to_local(ts, sx, z_b, dz=0.055, mode="max_ground")
                    ab.add_quad(va - u0 * 0.06, va + u0 * 0.06, vb + u0 * 0.06, vb - u0 * 0.06, [(0, 0), (1, 0), (1, 1), (0, 1)], M["STRIPE_WHITE"])
    bay_20 = [e for e in fea_e if 58.0 <= e["x"] <= 134.0]
    if len(bay_20) >= 2:
        _add_terrain_strip(ab, ts, asph, [(e["x"], e["zs"] + 0.45) for e in bay_20], [(e["x"], e["zs"] + 2.85) for e in bay_20], M["ASPH_PARK"], dz=0.035, uv_scale=4.0, check_asph=True)
        # Triangular/rectangular grass curb pits between parallel parking bays (step_93_shot_2/3.png — 0 trees!)
        for idx, e in enumerate(bay_20):
            if idx % 3 == 1:
                px, pz = e["x"], e["zs"] + 1.75
                if not asph.hits(px, pz, pad_m=0.8):
                    pc = zb.world_to_local(ts, px, pz, dz=-0.05, mode="max_ground")
                    ab.add_obox(pc, u0, n0, -1.2, 1.2, -0.95, 0.95, 0.0, 0.16, M["CURB_GRANITE"], uv=1.5)
                    ab.add_obox(pc, u0, n0, -1.05, 1.05, -0.80, 0.80, 0.0, 0.18, M["LAWN_GREEN"], uv=1.5)
    # 30 speed sign fronting Sporthalle (step_82.png!)
    _add_sign_post(ab, ts, asph, -98.0, -349.5, -math.pi * 0.5, "speed_30", 0.62, 0.62, M, pole_h=2.55)

    ab.to_object("bz_z1_streetscape_roundabouts", mats)
    return zb.export_and_validate_sector_glb("bz_z1_streetscape_roundabouts")


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    secs = data["sectors"]
    asph = zb.AsphaltGuard()
    boxes = []
    reports = {}

    _, reports["bz_z1_parkstadion_tennis"] = build_sector_1_parkstadion(secs["bz_z1_parkstadion_tennis"], asph, boxes)
    _, reports["bz_z1_eks_schools_south"] = build_sector_2_eks_fea(secs["bz_z1_eks_schools_south"], asph, boxes)
    _, reports["bz_z1_genohotel_west_houses"] = build_sector_3_genohotel_west(secs["bz_z1_genohotel_west_houses"], asph, boxes)
    _, reports["bz_z1_streetscape_roundabouts"] = build_sector_4_streetscape(secs["bz_z1_streetscape_roundabouts"], asph, boxes)

    coll_path = rc.export_collision_boxes("Z1", boxes)
    print(f"\n=== EXPORTED {len(boxes)} COLLISION BOXES -> {coll_path} ===")
    summary_path = os.path.join(BASE_DIR, "z1_build_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump({"collision_boxes": len(boxes), "collision_path": coll_path, "reports": reports}, f, indent=2, ensure_ascii=True)
    print(f"Wrote build summary: {summary_path}")


if __name__ == "__main__":
    main()
