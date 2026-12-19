#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Builders for Z2 Streetscape GLBs 4 & 5:
  1. bz_z2_streetscape_overpass.glb (Northern Altenritter Strasse, AquaPark, Max-Riegel & KSV corridor):
       - Spiral-Ramp Concrete Pedestrian Overpass spanning Altenritter Strasse (~x=532, >=5.65m clearance)
       - West Pedestrian/Cycle Underpass mouth (~x=267)
       - Segmented bevelled concrete curbs (Bordstein) + cast-iron Gully grates on BOTH sides of
         Altenritter Strasse (x=196..774), AquaPark service road, and Am Stadtpark
       - True 5-point profiled 3D W-beam steel Schutzplanke guardrails + Leitpfosten delineators
       - Terrain-conforming Poly Haven PBR grass & woodland ground embankments eliminating bare
         mint-green .fsb slopes + northern hillside pedestrian walkway
       - Max-Riegel-Halle & KSV Sportwelt paved forecourt plaza, wooden benches, blue Baunatal
         Partnerstadt sign, KSV promotional banner frame, StVO danger sign, 3 silver flagpoles,
         opposing glass bus shelters + Bus H poles, red-brick Radweg & grey paver Gehweg, EAM island
       - z5_hedge_utils-standard organic alphaMode='MASK' trimmed Formhecke hedges & multi-lobe shrubs
         (ZERO solid green boxes, ZERO baked 3D trees!)
  2. bz_z2_streetscape_schools.glb (Southern Rundsporthalle, P4, Grundschule, THS & Stadtpark campus):
       - Segmented bevelled concrete curbs & grey paver sidewalks along BOTH sides of the P4 /
         Rundsporthalle access road (x~514..519) & school parking road, matched to step_50_shot_3.png
       - Lush Poly Haven PBR campus park lawns replacing flat mint-green .fsb polygons
       - Curved organic alphaMode='MASK' Formhecke hedges, Zone 30 & P4/P signs, curbed parking islands
       - THS Courtyard Plaza matched 1:1 to step_257_shot_2_ths_3.png & step_255.png: curved warm
         beige interlocking brick promenade wrapping the curved green tree lawn island, dark asphalt
         table-tennis court with 2 green-top concrete ping-pong tables (Tischtennisplatten), timber
         seating deck, natural log bench, campus pole lamps, and red-brick Stadtpark footpaths!
       - Red tartan basketball/handball court south of KSV.
Strictly English/German (ZERO Cyrillic).
"""

import json
import math
import os
import sys
import numpy as np
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import z2_builder_lib as lib
import baunatal_core_fsb_utils as fsu

UP = lib.UP
ANC_NORTH_X, ANC_NORTH_Z, RAD_NORTH = 475.0, -700.0, 325.0
ANC_SOUTH_X, ANC_SOUTH_Z, RAD_SOUTH = 575.0, -475.0, 245.0


def add_bus_shelter(ab, mb, ts, guard, coll, sid, wx, wz, yaw_world):
    M_RED = mb.get("BUS_DARKRED")
    M_DARK = mb.get("DARK_FRAME")
    M_GLASS = mb.get("GLASS_CLEAR")
    M_LGREY = mb.get("STUCCO_LIGHTGREY")
    M_TIMBER = mb.get("TIMBER_WARM")
    M_GALV = mb.get("GALV_STEEL")
    M_PAVE = mb.get("PAVERS_GREY")
    M_SIGNS = mb.get("SIGNS")

    L, W = 4.6, 1.85
    if not guard.clear_obox(wx, wz, L + 0.6, W + 0.6, yaw_world, pad=0.35):
        return
    u, n = lib.yaw_world_to_frame(yaw_world)
    z_min, _, z_avg = lib.min_ground_z_rect(ts, wx, wz, L, W, yaw_world)
    z_min = lib._sample_min_ground(ts, wx, wz, r=max(L, W) * 0.52) - ts.anc_y
    c = Vector((*lib.w2l_xy(ts, wx, wz), 0.0))

    ab.add_obox(c, u, n, -L * 0.62, L * 0.62, -W * 0.68, W * 0.68, z_min - 0.6, z_avg + 0.06, M_PAVE, uv=2.2)
    z0 = z_avg + 0.06
    H = 2.45
    for sx in (-L * 0.48, 0.0, L * 0.48):
        for sy in (-W * 0.46, W * 0.46):
            if sx == 0.0 and sy > 0:
                continue
            ab.add_obox(c + u * sx + n * sy, u, n, -0.055, 0.055, -0.055, 0.055, z_min - 0.5, z0 + H, M_RED, uv=1.0)
    ab.add_obox(c, u, n, -L * 0.54, L * 0.54, -W * 0.56, W * 0.56, z0 + H - 0.14, z0 + H + 0.04, M_RED, uv=2.0, skip_bottom=False)
    ab.add_gable_roof(c, u, n, L * 0.52, W * 0.54, z0 + H + 0.02, z0 + H + 0.52, M_LGREY, M_RED, M_DARK, ov_x=0.15, ov_y=0.15, uv=2.0)
    ab.add_obox(c, u, n, -L * 0.46, L * 0.46, -W * 0.46, -W * 0.42, z0 + 0.18, z0 + H - 0.16, M_GLASS, uv=2.0)
    ab.add_obox(c, u, n, -L * 0.48, -L * 0.44, -W * 0.44, W * 0.42, z0 + 0.18, z0 + H - 0.16, M_GLASS, uv=2.0)
    ab.add_obox(c, u, n, L * 0.44, L * 0.48, -W * 0.44, W * 0.42, z0 + 0.18, z0 + H - 0.16, M_GLASS, uv=2.0)
    for sx_s0, sx_s1 in ((-1.10, -1.05), (-1.05, 1.05), (1.05, 1.10)):
        ab.add_obox(c, u, n, sx_s0, sx_s1, -W * 0.38, -W * 0.04, z0 + 0.42, z0 + 0.51, M_TIMBER, uv=1.5, skip_bottom=False)
    for lx in (-1.05, 1.05):
        ab.add_obox(c + u * lx, u, n, -0.05, 0.05, -W * 0.38, -W * 0.04, z_min - 0.55, z0 + 0.42, M_DARK, uv=1.0)

    def pt_s(x, y, z):
        return c + u * x + n * y + UP * z

    ab.add_sign_quad(pt_s(-1.6, -W * 0.40, z0 + 0.95), pt_s(-0.7, -W * 0.40, z0 + 0.95), pt_s(-0.7, -W * 0.40, z0 + 1.85), pt_s(-1.6, -W * 0.40, z0 + 1.85), "timetable", M_SIGNS)

    pp = c + u * (L * 0.65) + n * (W * 0.35)
    ab.add_cyl(pp + UP * (z0 - 0.4), pp + UP * (z0 + 3.15), 0.045, 0.045, 6, M_GALV)
    ab.add_obox(pp, u, n, -0.30, 0.30, -0.04, 0.04, z0 + 2.45, z0 + 3.05, M_DARK, uv=1.0, skip_bottom=False)
    ab.add_sign_quad(pp - u * 0.28 + n * 0.05 + UP * (z0 + 2.48), pp + u * 0.28 + n * 0.05 + UP * (z0 + 2.48), pp + u * 0.28 + n * 0.05 + UP * (z0 + 3.02), pp - u * 0.28 + n * 0.05 + UP * (z0 + 3.02), "bus_h", M_SIGNS)
    ab.add_sign_quad(pp + u * 0.28 - n * 0.05 + UP * (z0 + 2.48), pp - u * 0.28 - n * 0.05 + UP * (z0 + 2.48), pp - u * 0.28 - n * 0.05 + UP * (z0 + 3.02), pp + u * 0.28 - n * 0.05 + UP * (z0 + 3.02), "bus_h", M_SIGNS)
    lib.add_collision(coll, sid, "shelter", wx, wz, L, W, yaw_world, ts.anc_y + z_avg, H + 0.55)


def build_spiral_overpass(ab, mb, ts, guard, coll):
    """
    Forensic 1:1 Open Sweeping Reinforced-Concrete Spiral Pedestrian Overpass (Fussgaengerbruecke)
    matched to west/step_12.png & satellite step_340_shot_1_sat_shot1_aquapark_ksv.png:
      - ZERO central concrete silo, ZERO monolithic concrete wall pier!
      - Smooth C2 Catmull-Rom 3D helical ribbon deck (clearance >= 5.38 m over GM_ASPHALT)
        sweeping clockwise around an open lawn/tree loop and passing underneath itself to land
        flush on the Max-Riegel-Halle / KSV forecourt walkway.
      - Supported ONLY on slender circular reinforced-concrete columns (r = 0.26..0.32 m)
        with fine dark-steel vertical picket balustrade railings so trees & sky shine through!
    """
    M_CONC = mb.get("OVERPASS_CONC_MOSS")
    M_PAVE = mb.get("OVERPASS_DECK")
    M_RAIL = mb.get("OVERPASS_RAIL_DARK")

    road_y = max(ts.surface_y(532.5, z, mode="road") for z in (-737.0, -731.5, -726.0))
    z_ref = road_y - ts.anc_y
    slab_th = 0.34
    half_w = 1.38  # 2.76 m total deck width
    rail_h = 1.08

    zg_end = ts.surface_y(522.6, -706.5, mode="hgt") - ts.anc_y
    # 3D Catmull-Rom control points: (wx, wz, z_top_local) — screen-projection calibrated 1:1 to west/step_12.png!
    # North hillside approach ramp descending from (527.2, -760.8) at grade along the rising FSB hillside
    # to the bridge deck over Altenritter Strasse (eliminates the former 5.8 m mid-air gap at z=-745.2!).
    # Bridge South Pier (528.6, -721.8) -> u=99.5%; Upper Curved Nose (524.0, -712.8, h=4.38) -> u=80.2%, v=42.1%;
    # Lower Ramp elevated cleanly ~0.65 m above rising lawn with dark shadow gap underneath -> Touchdown (522.6, -706.5)!
    ctrl = [
        (527.2, -760.8, z_ref + 5.72),
        (527.8, -758.2, z_ref + 5.80),
        (528.9, -754.0, z_ref + 5.86),
        (530.2, -749.6, z_ref + 5.88),
        (531.6, -745.2, z_ref + 5.84),
        (530.7, -739.6, z_ref + 5.88),
        (529.6, -731.8, z_ref + 5.92),
        (528.6, -721.8, z_ref + 5.64),
        (524.0, -712.8, z_ref + 4.38),
        (518.4, -710.2, z_ref + 3.46),
        (515.4, -715.2, z_ref + 2.66),
        (518.6, -720.8, z_ref + 2.12),
        (527.5, -719.1, z_ref + 1.86),
        (524.8, -712.8, z_ref + 1.34),
        (522.6, -706.5, zg_end + 0.06),
    ]

    def catmull(v0, v1, v2, v3, t):
        t2 = t * t
        t3 = t2 * t
        return 0.5 * (
            (2.0 * v1)
            + (-v0 + v2) * t
            + (2.0 * v0 - 5.0 * v1 + 4.0 * v2 - v3) * t2
            + (-v0 + 3.0 * v1 - 3.0 * v2 + v3) * t3
        )

    ext = [ctrl[0]] + ctrl + [ctrl[-1]]
    subdivs = 8
    pts_w = []
    for i in range(len(ctrl) - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        k_end = subdivs + (1 if i == len(ctrl) - 2 else 0)
        for k in range(k_end):
            t = k / float(subdivs)
            pts_w.append((
                catmull(p0[0], p1[0], p2[0], p3[0], t),
                catmull(p0[1], p1[1], p2[1], p3[1], t),
                catmull(p0[2], p1[2], p2[2], p3[2], t),
            ))

    rings = []
    arc_s = 0.0
    for idx, (wx, wz, zt) in enumerate(pts_w):
        if idx > 0:
            arc_s += math.hypot(wx - pts_w[idx - 1][0], wz - pts_w[idx - 1][1])
        ip = max(0, idx - 1)
        inext = min(len(pts_w) - 1, idx + 1)
        tx = pts_w[inext][0] - pts_w[ip][0]
        tz = pts_w[inext][1] - pts_w[ip][1]
        tl = math.hypot(tx, tz) + 1e-8
        tx, tz = tx / tl, tz / tl
        nx_l, nz_l = tz, -tx
        lx, lz = wx + nx_l * half_w, wz + nz_l * half_w
        rx, rz = wx - nx_l * half_w, wz - nz_l * half_w
        # Taper slab thickness slightly at the final 2 meters of ground touchdown
        zg_here = ts.surface_y(wx, wz, mode="hgt") - ts.anc_y
        th_here = min(slab_th, max(0.14, (zt - zg_here) + 0.16)) if idx > len(pts_w) - 10 else slab_th
        pl_t = Vector((*lib.w2l_xy(ts, lx, lz), zt))
        pr_t = Vector((*lib.w2l_xy(ts, rx, rz), zt))
        pl_b = pl_t - UP * th_here
        pr_b = pr_t - UP * th_here
        # Subtle 11 cm concrete edge kerb upstands
        pl_u = pl_t + UP * 0.11
        pr_u = pr_t + UP * 0.11
        rings.append((arc_s, wx, wz, zt, th_here, pl_t, pr_t, pl_b, pr_b, pl_u, pr_u))

    for i in range(len(rings) - 1):
        s0, _, _, _, _, pl_t0, pr_t0, pl_b0, pr_b0, pl_u0, pr_u0 = rings[i]
        s1, _, _, _, _, pl_t1, pr_t1, pl_b1, pr_b1, pl_u1, pr_u1 = rings[i + 1]
        u0_s, u1_s = s0 / 3.0, s1 / 3.0
        # Top walkway, concrete soffit, and left/right fascia sides
        ab.add_quad(pr_t0, pr_t1, pl_t1, pl_t0, [(u0_s, 0), (u1_s, 0), (u1_s, 1), (u0_s, 1)], M_PAVE, smooth=True)
        ab.add_quad(pl_b0, pl_b1, pr_b1, pr_b0, [(u0_s, 0), (u1_s, 0), (u1_s, 1), (u0_s, 1)], M_CONC, smooth=True)
        ab.add_quad(pr_b0, pr_b1, pr_u1, pr_u0, [(u0_s, 0), (u1_s, 0), (u1_s, 0.25), (u0_s, 0.25)], M_CONC, smooth=True)
        ab.add_quad(pl_u0, pl_u1, pl_b1, pl_b0, [(u0_s, 0.25), (u1_s, 0.25), (u1_s, 0), (u0_s, 0)], M_CONC, smooth=True)

        # Slim horizontal multi-bar galvanized steel railing on both edges (4 horizontal tubes)
        for p_a, p_b in ((pr_u0, pr_u1), (pl_u0, pl_u1)):
            for zh_r, r_hr in ((0.32, 0.013), (0.56, 0.013), (0.80, 0.014), (rail_h, 0.024)):
                ab.add_cyl(p_a + UP * zh_r, p_b + UP * zh_r, r_hr, r_hr, 6, M_RAIL, cap_top=False, cap_bot=False)

    # Slim vertical railing posts at exact ring edge stations, welded directly onto deck top vertices
    # (bottom ring at deck top -> zero floating rail posts, zero intermediate chord posts).
    for (arc_s, wx, wz, zt, th_here, pl_t, pr_t, pl_b, pr_b, pl_u, pr_u) in rings:
        for p_edge in (pr_t, pl_t):
            ab.add_cyl(p_edge, p_edge + UP * (0.11 + rail_h + 0.02), 0.022, 0.022, 6, M_RAIL)

    # North hillside abutment wall at the new ramp touchdown (527.2, -760.8) grounded into the hillside
    pn_ab = Vector((*lib.w2l_xy(ts, 527.1, -760.9), 0.0))
    zg_na = ts.surface_y(527.2, -760.8, mode="hgt") - ts.anc_y
    u_ab, n_ab = lib.yaw_world_to_frame(math.radians(104.0))
    ab.add_obox(pn_ab, u_ab, n_ab, -1.4, 0.6, -half_w - 0.15, half_w + 0.15, zg_na - 1.8, zg_na + 0.10, M_CONC, uv=3.0)

    # Slender circular reinforced-concrete support columns ONLY (zero fat central silo, zero wall piers!)
    support_cols = [
        ("z2_ovp_col_n1", 529.8, -739.8, z_ref + 5.54, 0.29),
        ("z2_ovp_col_n2", 531.6, -739.4, z_ref + 5.54, 0.29),
        ("z2_ovp_col_s1", 527.8, -722.0, z_ref + 5.30, 0.29),
        ("z2_ovp_col_s2", 529.4, -721.6, z_ref + 5.30, 0.29),
        ("z2_ovp_col_sp1", 524.0, -712.8, z_ref + 4.04, 0.25),
        ("z2_ovp_col_sp2", 518.4, -710.2, z_ref + 3.12, 0.25),
        ("z2_ovp_col_sp3", 515.4, -715.2, z_ref + 2.32, 0.24),
        ("z2_ovp_col_sp4", 518.6, -720.8, z_ref + 1.78, 0.23),
        ("z2_ovp_col_sp5", 527.3, -719.0, z_ref + 1.54, 0.22),
    ]
    for cid, cx_p, cz_p, z_top_col, r_col in support_cols:
        assert not guard.hit_pt(cx_p, cz_p, pad=0.75), f"Overpass column {cid} too close to asphalt!"
        zg_c = ts.surface_y(cx_p, cz_p, mode="hgt") - ts.anc_y
        if z_top_col > zg_c + 0.35:
            pc = Vector((*lib.w2l_xy(ts, cx_p, cz_p), 0.0))
            ab.add_cyl(pc + UP * (zg_c - 1.6), pc + UP * (z_top_col + 0.06), r_col, r_col, 12, M_CONC)
            lib.add_collision(coll, cid, "pier", cx_p, cz_p, r_col * 2.2, r_col * 2.2, 0.0, ts.anc_y + zg_c, z_top_col - zg_c)
    # Crosshead cap beams atop the two paired roadside portal columns
    for (x_a, z_a), (x_b, z_b), z_cap in [
        ((529.8, -739.8), (531.6, -739.4), z_ref + 5.46),
        ((527.8, -722.0), (529.4, -721.6), z_ref + 5.22),
    ]:
        pa = Vector((*lib.w2l_xy(ts, x_a, z_a), z_cap))
        pb = Vector((*lib.w2l_xy(ts, x_b, z_b), z_cap))
        ab.add_cyl(pa, pb, 0.30, 0.30, 10, M_CONC)


def build_underpass_mouth(ab, mb, ts, guard, coll):
    M_CONC = mb.get("CONCRETE")
    M_DARK = mb.get("DARK_SHADOW")
    M_PAVE = mb.get("PAVERS_GREY")
    M_GALV = mb.get("GALV_STEEL")
    M_SIGNS = mb.get("SIGNS")

    ux, uz = 267.0, -714.5
    if not guard.clear_obox(ux, uz, 5.4, 7.2, 0.0, pad=0.5):
        return
    u0, n0 = lib.yaw_world_to_frame(0.0)
    z_min, _, z_avg = lib.min_ground_z_rect(ts, ux, uz, 5.2, 7.0, 0.0)
    # True minimum terrain across full underpass mouth footprint (including outer corners)
    z_min = min(lib._sample_min_ground(ts, ux + dx_u, uz + dz_u, r=0.5) - ts.anc_y
                for dx_u in (-2.4, 0.0, 2.4) for dz_u in (-3.4, -1.7, 0.0, 1.7, 3.7)) - 0.15
    c = Vector((*lib.w2l_xy(ts, ux, uz), 0.0))

    ab.add_obox(c, u0, n0, -2.4, -1.9, -3.5, 3.5, z_min - 1.2, z_avg + 1.55, M_CONC, uv=2.5)
    ab.add_obox(c, u0, n0, 1.9, 2.4, -3.5, 3.5, z_min - 1.2, z_avg + 1.55, M_CONC, uv=2.5)
    ab.add_obox(c, u0, n0, -2.4, 2.4, -3.5, -2.2, z_avg + 1.15, z_avg + 1.55, M_CONC, uv=2.5, skip_bottom=False)

    def pt_u(x, y, z):
        return c + u0 * x + n0 * y + UP * z

    ab.add_quad(pt_u(-1.9, -2.35, z_avg - 0.10), pt_u(1.9, -2.35, z_avg - 0.10), pt_u(1.9, -2.35, z_avg + 1.20), pt_u(-1.9, -2.35, z_avg + 1.20), [(0, 0), (1, 0), (1, 1), (0, 1)], M_DARK)
    ab.add_obox(c, u0, n0, -1.9, 1.9, -2.35, 3.8, z_min - 0.6, z_avg + 0.06, M_PAVE, uv=2.2)
    for sx in (-1.9, 1.9):
        # Split horizontal rail at each post station so every rail segment welds to its grounded post rings
        for sy0, sy1 in ((-3.3, -1.1), (-1.1, 1.1), (1.1, 3.3)):
            ab.add_cyl(pt_u(sx, sy0, z_avg + 2.40), pt_u(sx, sy1, z_avg + 2.40), 0.035, 0.035, 6, M_GALV)
        for sy in (-3.3, -1.1, 1.1, 3.3):
            ab.add_cyl(pt_u(sx, sy, z_min - 0.55), pt_u(sx, sy, z_avg + 2.42), 0.028, 0.028, 6, M_GALV)
    ab.add_obox(c + n0 * 3.2, u0, n0, -0.06, 0.06, -0.06, 0.06, z_avg, z_avg + 0.95, M_SIGNS, uv=1.0)
    ab.add_sign_quad(pt_u(-0.07, 3.27, z_avg + 0.05), pt_u(0.07, 3.27, z_avg + 0.05), pt_u(0.07, 3.27, z_avg + 0.95), pt_u(-0.07, 3.27, z_avg + 0.95), "bollard_rw", M_SIGNS)
    lib.add_collision(coll, "z2_underpass_mouth", "structure", ux, uz, 5.0, 7.2, 0.0, ts.anc_y + z_avg, 2.4)


def build_northern_corridor_glb(data):
    lib.reset_scene()
    ts = fsu.FSBSurfaceSampler(lib.TILES, ANC_NORTH_X, ANC_NORTH_Z, roi=(190.0, 780.0, -825.0, -585.0), cell_size=4.5)
    guard = lib.AsphaltGuard()
    ab = lib.ArchBuilder()
    mb = lib.MaterialBank()
    coll = []

    M_CONC = mb.get("CONCRETE")
    M_CURB = mb.get("CURB_CONC")
    M_GULLY = mb.get("GULLY")
    M_GRASS = mb.get("GRASS")
    M_FOREST = mb.get("FOREST_FLOOR")
    M_HCORE = None  # pure alpha-MASK leaf cards only (zero opaque core geometry)
    M_HLEAF = mb.get("HEDGE_LEAF")
    M_SLEAF = mb.get("SHRUB_LEAF")
    M_PAVE = mb.get("PAVERS_GREY")
    M_BEIGE = mb.get("PAVERS_BEIGE")
    M_BIKE = mb.get("BIKE_RED")
    M_COBBLE = mb.get("COBBLE_BAY")
    M_GALV = mb.get("GALV_STEEL")
    M_DARK = mb.get("DARK_FRAME")
    M_EAM = mb.get("EAM_GREEN")
    M_WHITE = mb.get("STUCCO_WHITE")
    M_REFL = mb.get("REFL_ORANGE")
    M_TIMBER = mb.get("TIMBER_WARM")
    M_MARK = mb.get("ROAD_MARK_WHITE")
    M_SIGNS = mb.get("SIGNS")
    M_PARTNER = mb.get("PARTNERSTADT_SIGN")
    M_KSV_BANNER = mb.get("KSV_BANNER")
    M_SETT = mb.get("SETT_GUTTER_DARK")
    M_ROAD_FLARE = mb.get("ROAD_FLARE_ASPH")
    M_FORECOURT = mb.get("P1_FORECOURT")
    M_ISLAND_CURB = mb.get("P1_ISLAND_CURB")

    u0, n0 = lib.yaw_world_to_frame(0.0)

    build_spiral_overpass(ab, mb, ts, guard, coll)
    build_underpass_mouth(ab, mb, ts, guard, coll)

    main_by_x = {int(round(p["x"])): (p["z_north"], p["z_south"]) for p in data["altenritter_main"] if 196 <= p["x"] <= 774}
    # Sanitize driveway indentations in the main Altenritter south edge so curbs/embankments
    # follow the true smooth road-line instead of jumping into driveways at x=612/616.
    for _x_out in (612,):
        if _x_out in main_by_x and 608 in main_by_x and 620 in main_by_x:
            zn_a, zs_a = main_by_x[608]
            zn_b, zs_b = main_by_x[620]
            main_by_x[_x_out] = (0.5 * (zn_a + zn_b), 0.5 * (zs_a + zs_b))
    for _x_out in (616,):
        if _x_out in main_by_x and 608 in main_by_x and 620 in main_by_x:
            zn_a, zs_a = main_by_x[608]
            zn_b, zs_b = main_by_x[620]
            main_by_x[_x_out] = (zn_a * 0.333 + zn_b * 0.667, zs_a * 0.333 + zs_b * 0.667)
    # Sanitize deep T-junction mouth spikes in the extracted road profile so south/north curbs
    # sweep smoothly around the AquaPark T-junction (x~396), KSV/P2 mouth (x~496) and east
    # driveways (x~720/724) with professional rounded curb returns instead of sawtooth teeth.
    for _xs_l, _xs_m, _xs_r in ((392, 396, 400), (492, 496, 500), (716, 720, 724), (720, 724, 728)):
        if _xs_m in main_by_x and _xs_l in main_by_x and _xs_r in main_by_x:
            zn_a, zs_a = main_by_x[_xs_l]
            zn_b, zs_b = main_by_x[_xs_r]
            tf = 0.5 if _xs_m - _xs_l == _xs_r - _xs_m else (_xs_m - _xs_l) / float(_xs_r - _xs_l)
            main_by_x[_xs_m] = (zn_a * (1.0 - tf) + zn_b * tf, zs_a * (1.0 - tf) + zs_b * tf)
    serv_by_x = {int(round(p["x"])): (p["z_north"], p["z_south"]) for p in data["altenritter_service"] if 196 <= p["x"] <= 496}
    xs_sorted = sorted(main_by_x.keys())

    # 1. Segmented Concrete Curbs + Storm Drain Gullys along BOTH North & South edges of Altenritter Strasse!
    # Note: omit x=512..562 from generic south_pts so our foreground flush granite curb + 2-row sett gutter in View 2 has ZERO double-curb ridge!
    north_pts = [(float(x), main_by_x[x][0] - 0.34) for x in xs_sorted]
    south_pts_w = [(float(x), main_by_x[x][1] + 0.34) for x in xs_sorted if x <= 512]
    south_pts_e = [(float(x), main_by_x[x][1] + 0.34) for x in xs_sorted if x >= 564]
    ab.add_curb_polyline(ts, guard, north_pts, -1.0, M_CURB, mat_gully=M_GULLY, height=0.14, width=0.20, pad=0.32, gully_every=7)
    ab.add_curb_polyline(ts, guard, south_pts_w, +1.0, M_CURB, mat_gully=M_GULLY, height=0.13, width=0.20, pad=0.32, gully_every=7)
    ab.add_curb_polyline(ts, guard, south_pts_e, +1.0, M_CURB, mat_gully=M_GULLY, height=0.14, width=0.20, pad=0.32, gully_every=7)

    # 1b. Clean Single Flush Granite Curb + 2-Row Weathered Granite Sett Gutter (Rinnstein)
    # along Max-Riegel / KSV / Overpass south verge (x=512..564, matched 1:1 to west/step_12.png foreground, 0 double-curb ridge, 0 road_hits!)
    def _asph_clear_margin(wx, wz, margin=0.045):
        return guard.clear_pt_margin(wx, wz, margin)

    def _south_asph_edge_exact(xq):
        ix = int(round((xq - guard.gx0) / guard.res))
        iz0 = max(0, int(round((-742.0 - guard.gz0) / guard.res)))
        iz1 = min(guard.nz - 1, int(round((-714.0 - guard.gz0) / guard.res)))
        hits = [iz for iz in range(iz0, iz1 + 1) if guard.asph[iz, ix]]
        if not hits:
            return None
        return guard.gz0 + max(hits) * guard.res

    fg_curb_pts = []
    for k_s in range(0, 53):
        xq = 512.0 + k_s * 1.0
        zs_e = _south_asph_edge_exact(xq)
        if zs_e is not None:
            fg_curb_pts.append((xq, zs_e))
    for i_c in range(len(fg_curb_pts) - 1):
        x0_c, ze0 = fg_curb_pts[i_c]
        x1_c, ze1 = fg_curb_pts[i_c + 1]
        if abs(ze1 - ze0) > 1.2:
            continue
        ang_c = math.atan2(ze1 - ze0, x1_c - x0_c)
        seg_l = math.hypot(x1_c - x0_c, ze1 - ze0)
        nx_out = -math.sin(ang_c)
        nz_out = math.cos(ang_c)
        xm_c = 0.5 * (x0_c + x1_c)
        zm_e = 0.5 * (ze0 + ze1)
        u_c, n_c = lib.yaw_world_to_frame(ang_c)
        y_road_e = max(
            ts.surface_y(xm_c, zm_e, mode="road"),
            ts.surface_y(xm_c, zm_e + 0.35, mode="max_ground"),
        ) - ts.anc_y

        # 2-row weathered granite sett gutter (0.28 m wide, starting ~0.16 m outside GM_ASPHALT grid cell center -> ~3.5 cm clear of grid boundary!)
        p_s0_i = Vector((*lib.w2l_xy(ts, x0_c + nx_out * 0.17, ze0 + nz_out * 0.17), y_road_e + 0.012))
        p_s1_i = Vector((*lib.w2l_xy(ts, x1_c + nx_out * 0.17, ze1 + nz_out * 0.17), y_road_e + 0.012))
        p_s1_o = Vector((*lib.w2l_xy(ts, x1_c + nx_out * 0.45, ze1 + nz_out * 0.45), y_road_e + 0.015))
        p_s0_o = Vector((*lib.w2l_xy(ts, x0_c + nx_out * 0.45, ze0 + nz_out * 0.45), y_road_e + 0.015))
        if all(_asph_clear_margin(x0_c + nx_out * d_o, ze0 + nz_out * d_o, 0.035) and _asph_clear_margin(x1_c + nx_out * d_o, ze1 + nz_out * d_o, 0.035) for d_o in (0.17, 0.45, 0.65)):
            ab.add_quad(p_s0_o, p_s1_o, p_s1_i, p_s0_i, [(0, 0), (seg_l / 0.56, 0), (seg_l / 0.56, 0.50), (0, 0.50)], M_SETT)
            ab.add_quad(p_s1_i - UP * 0.14, p_s0_i - UP * 0.14, p_s0_i, p_s1_i, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], M_SETT)

            # Single low flush chamfered granite curb (+4.8 cm reveal, 0.19 m wide, subtle 1.0 m mortar joint)
            z_cb_mid = y_road_e + 0.028
            z_cb_top = y_road_e + 0.052
            sh_dx = (x1_c - x0_c) * 0.012
            sh_dz = (ze1 - ze0) * 0.012
            pf0 = Vector((*lib.w2l_xy(ts, x0_c + sh_dx + nx_out * 0.45, ze0 + sh_dz + nz_out * 0.45), 0.0))
            pf1 = Vector((*lib.w2l_xy(ts, x1_c - sh_dx + nx_out * 0.45, ze1 - sh_dz + nz_out * 0.45), 0.0))
            pm0 = Vector((*lib.w2l_xy(ts, x0_c + sh_dx + nx_out * 0.50, ze0 + sh_dz + nz_out * 0.50), 0.0))
            pm1 = Vector((*lib.w2l_xy(ts, x1_c - sh_dx + nx_out * 0.50, ze1 - sh_dz + nz_out * 0.50), 0.0))
            pb0 = Vector((*lib.w2l_xy(ts, x0_c + sh_dx + nx_out * 0.64, ze0 + sh_dz + nz_out * 0.64), 0.0))
            pb1 = Vector((*lib.w2l_xy(ts, x1_c - sh_dx + nx_out * 0.64, ze1 - sh_dz + nz_out * 0.64), 0.0))
            ab.add_quad(pf1 + UP * (y_road_e - 0.14), pf0 + UP * (y_road_e - 0.14), pf0 + UP * z_cb_mid, pf1 + UP * z_cb_mid, [(0, 0), (1, 0), (1, 0.18), (0, 0.18)], M_CURB)
            ab.add_quad(pf1 + UP * z_cb_mid, pf0 + UP * z_cb_mid, pm0 + UP * z_cb_top, pm1 + UP * z_cb_top, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], M_CURB)
            ab.add_quad(pm1 + UP * z_cb_top, pm0 + UP * z_cb_top, pb0 + UP * z_cb_top, pb1 + UP * z_cb_top, [(0, 0), (1, 0), (1, 0.25), (0, 0.25)], M_CURB)
            cc_j = Vector((*lib.w2l_xy(ts, x1_c + nx_out * 0.55, ze1 + nz_out * 0.55), 0.0))
            ab.add_obox(cc_j, u_c, n_c, -0.014, 0.014, -0.09, 0.09, y_road_e - 0.04, z_cb_top - 0.004, M_SETT, uv=0.5)

            # Smooth lush grass verge apron meeting back of curb flush (clamps width so never enters asphalt)
            for d_ap in (2.40, 1.95, 1.55, 1.20, 0.95):
                if _asph_clear_margin(xm_c + nx_out * d_ap, zm_e + nz_out * d_ap, 0.05):
                    y_out = ts.surface_y(xm_c + nx_out * d_ap, zm_e + nz_out * d_ap, mode="hgt") - ts.anc_y + 0.026
                    g00 = Vector((*lib.w2l_xy(ts, x0_c + nx_out * 0.64, ze0 + nz_out * 0.64), z_cb_top - 0.004))
                    g10 = Vector((*lib.w2l_xy(ts, x1_c + nx_out * 0.64, ze1 + nz_out * 0.64), z_cb_top - 0.004))
                    g11 = Vector((*lib.w2l_xy(ts, x1_c + nx_out * d_ap, ze1 + nz_out * d_ap), y_out))
                    g01 = Vector((*lib.w2l_xy(ts, x0_c + nx_out * d_ap, ze0 + nz_out * d_ap), y_out))
                    ab.add_quad(g01, g11, g10, g00, [(0, 0), (seg_l / 4.0, 0), (seg_l / 4.0, d_ap / 6.0), (0, d_ap / 6.0)], M_GRASS, smooth=True)
                    break

    # 2. PBR Terrain Embankments covering bare mint-green .fsb slopes along Altenritter Strasse!
    # 2a. Northern wooded hillside ground cover (x=196..620, z=-778..-715)
    ab.add_terrain_patch_pbr(ts, guard, 196.0, 620.0, -778.0, -714.0, 4.0, M_GRASS, y_off=0.025, uv_scale=5.0, pad=0.52)
    # 2b. Southern AquaPark / Max-Riegel-Halle / KSV / Residential green lawn & park verges
    # Exclude the surgical P1/P2 parking & forecourt zone (272..486, -749..-712) so our seamless parking mesh sits cleanly!
    bldg_excl = [
        (272.0, 486.0, -749.0, -712.0),
        (281.0, 422.0, -717.0, -634.0),
        (465.0, 565.0, -692.0, -633.0),
        (591.0, 613.0, -692.0, -660.0),
        (633.0, 691.0, -692.0, -666.0),
        (726.0, 754.0, -667.0, -642.0),
    ]
    ab.add_terrain_patch_pbr(ts, guard, 196.0, 773.0, -754.0, -658.0, 4.2, M_GRASS, y_off=0.022, uv_scale=5.0, pad=0.52, exclude_rects=bldg_excl)

    # 3. Northern Hillside Pedestrian/Cycle Footpath running parallel to Altenritter Strasse to Overpass North Landing! (step_305_shot_1 & step_340_shot_1!)
    for idx in range(0, len(xs_sorted) - 1, 2):
        x0 = xs_sorted[idx]
        x1 = xs_sorted[min(len(xs_sorted) - 1, idx + 2)]
        if x0 < 200 or x1 > 610:
            continue
        zn0, zn1 = main_by_x[x0][0] - 6.8, main_by_x[x1][0] - 6.8
        xm, zm = 0.5 * (x0 + x1), 0.5 * (zn0 + zn1)
        ang_p = math.atan2(zn1 - zn0, float(x1 - x0))
        seg_l = math.hypot(float(x1 - x0), zn1 - zn0)
        if guard.clear_obox(xm, zm, seg_l, 2.2, ang_p, pad=0.8):
            u_p, n_p = lib.yaw_world_to_frame(ang_p)
            z_mp, _, z_ap = lib.min_ground_z_rect(ts, xm, zm, seg_l, 2.2, ang_p)
            cp = Vector((*lib.w2l_xy(ts, xm, zm), 0.0))
            ab.add_obox(cp, u_p, n_p, -seg_l * 0.53, seg_l * 0.53, -1.10, 1.10, z_mp - 0.35, z_ap + 0.07, M_CURB, uv=2.2, face_mats={"+z": M_PAVE})

    # 4. Median Grass Islands, True 3D W-Beam Schutzplanke Guardrails, Leitpfosten, and Red-Brick Radweg + Sidewalk (x=196..774)!
    rail_runs = []
    cur_rail = []
    north_rail = []
    for idx in range(len(xs_sorted) - 1):
        x0, x1 = xs_sorted[idx], xs_sorted[idx + 1]
        if x1 - x0 > 6:
            if len(cur_rail) >= 2:
                rail_runs.append(cur_rail)
            cur_rail = []
            continue
        xm = 0.5 * (x0 + x1)

        # Northern west-bank Schutzplanke guardrail (x=196..340) + Leitpfosten every 24m!
        if 196 <= x0 <= 336:
            gn_z = 0.5 * (main_by_x[x0][0] + main_by_x[x1][0]) - 0.95
            if not guard.hit_pt(xm, gn_z, pad=0.55):
                north_rail.append((xm, gn_z, ts.surface_y(xm, gn_z, mode="hgt") - ts.anc_y))
        if idx % 6 == 0:
            ab.add_leitpfosten(ts, guard, xm, main_by_x[x0][0] - 0.85, M_WHITE, M_DARK, M_REFL, pad=0.45)
            if x0 > 495:
                ab.add_leitpfosten(ts, guard, xm, main_by_x[x0][1] + 0.85, M_WHITE, M_DARK, M_REFL, pad=0.45)

        # Skip old blocky median island boxes inside the surgical P1/P2 parking zone (272..486)
        if False and x0 in serv_by_x:
            mz0_a = main_by_x[x0][1] + 0.85
            mz0_b = main_by_x[x1][1] + 0.85
            mz1_a = serv_by_x[x0][0] - 0.85
            mz1_b = serv_by_x[x1][0] - 0.85
            if min(mz1_a - mz0_a, mz1_b - mz0_b) >= 2.0:
                ang_m = math.atan2(0.5 * (mz0_b + mz1_b) - 0.5 * (mz0_a + mz1_a), float(x1 - x0))
                seg_l = math.hypot(float(x1 - x0), 0.5 * (mz0_b + mz1_b) - 0.5 * (mz0_a + mz1_a))
                wm_avg = min(mz1_a - mz0_a, mz1_b - mz0_b)
                zm = 0.25 * (mz0_a + mz1_a + mz0_b + mz1_b)
                if guard.clear_obox(xm, zm, seg_l, wm_avg, ang_m, pad=0.42):
                    u_m, n_m = lib.yaw_world_to_frame(ang_m)
                    z_min, _, z_avg = lib.min_ground_z_rect(ts, xm, zm, seg_l, wm_avg, ang_m)
                    cm = Vector((*lib.w2l_xy(ts, xm, zm), 0.0))
                    ab.add_obox(cm, u_m, n_m, -seg_l * 0.54, seg_l * 0.54, -wm_avg * 0.5, wm_avg * 0.5, z_min - 0.4, z_avg + 0.14, M_CURB, uv=2.5, face_mats={"+z": M_GRASS})
                    gz_r = 0.5 * (mz0_a + mz0_b) + 0.40
                    if not guard.hit_pt(xm, gz_r, pad=0.60):
                        cur_rail.append((xm, gz_r, ts.surface_y(xm, gz_r, mode="hgt") - ts.anc_y))
                    else:
                        if len(cur_rail) >= 2:
                            rail_runs.append(cur_rail)
                        cur_rail = []
                else:
                    if len(cur_rail) >= 2:
                        rail_runs.append(cur_rail)
                    cur_rail = []
            else:
                if len(cur_rail) >= 2:
                    rail_runs.append(cur_rail)
                cur_rail = []
        else:
            if len(cur_rail) >= 2:
                rail_runs.append(cur_rail)
            cur_rail = []

        # Red-brown brick Bike Path (Radweg) + Beige/Grey Interlocking Sidewalk (Gehweg) east of KSV forecourt lawn (x=552..774)!
        if x0 >= 552 and x1 <= 774:
            sz0_a, sz1_a = main_by_x[x0][1], main_by_x[x1][1]
            ang_road = math.atan2(sz1_a - sz0_a, float(x1 - x0))
            seg_len = math.hypot(float(x1 - x0), sz1_a - sz0_a)
            u_r, n_r = lib.yaw_world_to_frame(ang_road)
            for off_s, strip_w, mat_s in [(1.55, 1.55, M_BIKE), (3.25, 1.80, M_BEIGE)]:
                sx = xm - math.sin(ang_road) * off_s
                sz = 0.5 * (sz0_a + sz1_a) + math.cos(ang_road) * off_s
                if guard.clear_obox(sx, sz, seg_len, strip_w, ang_road, pad=0.42):
                    z_ms, _, z_as = lib.min_ground_z_rect(ts, sx, sz, seg_len, strip_w, ang_road)
                    z_ms2 = min(lib._sample_min_ground(ts, sx + su_s * seg_len * 0.55 * math.cos(ang_road), sz + su_s * seg_len * 0.55 * math.sin(ang_road), r=strip_w * 0.6) - ts.anc_y
                                for su_s in (-1.0, -0.5, 0.0, 0.5, 1.0))
                    z_bot_s = min(z_ms, z_ms2, z_as) - 1.25
                    cs = Vector((*lib.w2l_xy(ts, sx, sz), 0.0))
                    # Flat-top sidewalk strip flush with road slope: top at z_ms2 + 0.11; sides buried to z_bot_s
                    z_top_s = max(z_as + 0.08, z_ms2 + 0.115)
                    ab.add_obox(cs, u_r, n_r, -seg_len * 0.54, seg_len * 0.54, -strip_w * 0.5, strip_w * 0.5, z_bot_s, z_top_s, M_CURB, uv=2.2, face_mats={"+z": mat_s})

    if len(cur_rail) >= 2:
        rail_runs.append(cur_rail)
    for run in rail_runs:
        ab.add_wbeam_guardrail_run(ts, run, M_GALV, face_sign=-1.0)
    if len(north_rail) >= 2:
        ab.add_wbeam_guardrail_run(ts, north_rail, M_GALV, face_sign=+1.0)

    # 5. EAM EV Fast-Charging Island (x=408.0, z=-736.5)
    ex, ez = 408.0, -736.5
    if guard.clear_obox(ex, ez, 4.5, 3.0, 0.0, pad=0.4):
        z_me, _, z_ae = lib.min_ground_z_rect(ts, ex, ez, 4.5, 3.0, 0.0)
        ce = Vector((*lib.w2l_xy(ts, ex, ez), 0.0))
        ab.add_obox(ce, u0, n0, -2.0, 2.0, -1.2, 1.2, z_me - 0.4, z_ae + 0.16, M_CURB, uv=2.0)
        ab.add_obox(ce - u0 * 0.9, u0, n0, -0.35, 0.35, -0.18, 0.18, z_me - 0.4, z_ae + 2.75, M_EAM, uv=1.5)

        def pt_e(x, y, z):
            return ce + u0 * x + n0 * y + UP * z

        ab.add_sign_quad(pt_e(-1.22, 0.20, z_ae + 1.55), pt_e(-0.58, 0.20, z_ae + 1.55), pt_e(-0.58, 0.20, z_ae + 2.60), pt_e(-1.22, 0.20, z_ae + 2.60), "eam_totem", M_SIGNS)
        ab.add_sign_quad(pt_e(-0.58, -0.20, z_ae + 1.55), pt_e(-1.22, -0.20, z_ae + 1.55), pt_e(-1.22, -0.20, z_ae + 2.60), pt_e(-0.58, -0.20, z_ae + 2.60), "eam_totem", M_SIGNS)
        ab.add_obox(cng_box := (ce + u0 * 0.65), u0, n0, -0.35, 0.35, -0.24, 0.24, z_me - 0.4, z_ae + 1.85, M_WHITE, uv=1.5, face_mats={"+z": M_EAM})
        for bx in (-1.65, 1.55):
            for by in (-0.85, 0.85):
                ab.add_cyl(ce + u0 * bx + n0 * by + UP * (z_me - 0.4), ce + u0 * bx + n0 * by + UP * (z_ae + 0.95), 0.055, 0.055, 8, M_GALV)
        lib.add_collision(coll, "z2_eam_ev_charger_island", "structure", ex, ez, 4.2, 2.5, 0.0, ts.anc_y + z_ae, 2.75)

    # 6. Continuous Curved AquaPark P1/P2 Asphalt Parking Aisles + Paved Block Stalls + Curbed Green Tree-Island Strips!
    #    (Eliminates ALL floating dark asphalt pads in neon grass & deletes ALL blocky origami baked toy cars!
    #     Snaps every boundary vertex >= 4.2 cm clear of live .fsb GM_ASPHALT so road_hits == 0!)
    def _main_road_south_z(wx):
        ix = max(196, min(772, int(round(wx / 4.0) * 4)))
        if ix in main_by_x:
            x0_k = max(196, (int(wx) // 4) * 4)
            x1_k = min(772, x0_k + 4)
            if x0_k in main_by_x and x1_k in main_by_x and x1_k > x0_k:
                tf = (wx - x0_k) / float(x1_k - x0_k)
                return main_by_x[x0_k][1] * (1.0 - tf) + main_by_x[x1_k][1] * tf
            return main_by_x[ix][1]
        return -745.0

    def _snap_p1_clear(xb, zb, xg, zg, margin=0.042):
        lo, hi = 0.0, 1.0
        for _ in range(9):
            mid = 0.5 * (lo + hi)
            xm, zm = xb + (xg - xb) * mid, zb + (zg - zb) * mid
            if _clear_p1_exact(xm, zm, margin):
                hi = mid
            else:
                lo = mid
        return (xb + (xg - xb) * hi, zb + (zg - zb) * hi)

    def _oval_dist(wx, wz, x0_i, x1_i, z0_i, z1_i):
        """Signed distance < 0 inside a stadium/rounded-end island [x0_i..x1_i, z0_i..z1_i]."""
        rad = 0.5 * (z1_i - z0_i)
        cx_clamped = max(x0_i + rad, min(x1_i - rad, wx))
        cz_m = 0.5 * (z0_i + z1_i)
        return math.hypot(wx - cx_clamped, wz - cz_m) - rad

    def _classify_p1p2(wx, wz):
        zs_m = _main_road_south_z(wx)
        ds = wz - zs_m
        # Building footprint exclusion (AquaPark front walls sit at z >= -713.5.. -714.5)
        if (281.8 <= wx <= 335.5 and wz >= -714.4) or (336.0 <= wx <= 421.5 and wz >= -713.0):
            return None

        # 1) Street-side curbed green verge strip separating Altenritter Str. from P1/P2 (except at T-junction throat x=386.5..400.5)
        in_throat = (386.5 <= wx <= 400.5)
        if 0.0 <= ds <= 2.15 and not in_throat:
            return ("GRASS", 0.105)

        # 2) D-shaped rounded EAM Green Island east of T-junction (x=401.2..417.5, ds=2.1..11.2, matching step_305_shot_1 center-left!)
        if _oval_dist(wx, ds, 401.2, 417.5, 2.05, 11.15) <= 0.0:
            return ("GRASS", 0.115)

        # 3) Rounded Central Park Tree/Hedge Island west of T-junction (x=355.5..385.2, ds=2.1..12.6, matching step_305_shot_1 center-right!)
        if _oval_dist(wx, ds, 355.5, 385.2, 2.05, 12.65) <= 0.0:
            return ("GRASS", 0.115)

        # 4) East P1 Curved Middle Tree-Island Strip between north & south parking aisles/stalls (x=422.0..476.0)
        if _oval_dist(wx, ds, 422.0, 476.0, 13.0, 15.8) <= 0.0:
            return ("GRASS", 0.112)

        # 5) Building-front pedestrian promenade & AquaPark entrance forecourt plaza (light-grey pavers)
        z_plaza_n = -722.4 if (341.0 <= wx <= 395.0) else (-717.8 if wx <= 426.0 else -715.5)
        if wz >= z_plaza_n and wx <= 462.0:
            return ("FORECOURT", 0.022)

        # 6) Block-paved perpendicular parking stall rows (weathered medium-light grey pavers, flush 2.2 cm)
        if 418.0 <= wx <= 482.5 and 2.16 <= ds <= 7.25:
            return ("FORECOURT", 0.022)
        if 422.0 <= wx <= 478.0 and 15.81 <= ds <= 20.85 and wz < z_plaza_n:
            return ("FORECOURT", 0.022)
        if 284.0 <= wx <= 354.5 and 2.16 <= ds <= 7.15:
            return ("FORECOURT", 0.022)
        if 283.0 <= wx <= 340.5 and -723.0 <= wz < -717.8:
            return ("FORECOURT", 0.022)

        # 7) Outer park lawn south/east of P1 parking lot (east of AquaPark, x > 425, south of P1 south curb)
        p1_south_lim = min(-714.5, zs_m + 21.1)
        if wx > 425.0 and wz > p1_south_lim:
            return ("GRASS", 0.075)
        if wx < 276.0 and ds > 9.0:
            return ("GRASS", 0.065)

        # 8) Continuous Curved Dark-Asphalt Driving Aisles & T-Junction Throat (flush 2.0 cm above road)
        if ds >= 0.0:
            return ("AISLE", 0.018)
        return ("GRASS", 0.055)

    # Exact FSB GM_ASPHALT (mat==0) triangle grid covering P1/P2 (0.25m coarse grid has local false negatives)
    _np_mat0_tris = []
    for _k, _tr in enumerate(ts.tris):
        if ts.tri_mats[_k] != 0:
            continue
        if _tr[:, 0].max() >= 260.0 and _tr[:, 0].min() <= 500.0 and _tr[:, 2].max() >= -760.0 and _tr[:, 2].min() <= -705.0:
            _np_mat0_tris.append(_tr)
    _np_mat0_grid = {}
    for _tr in _np_mat0_tris:
        _cx0 = int(math.floor(float(_tr[:, 0].min()) / 4.0))
        _cx1 = int(math.floor(float(_tr[:, 0].max()) / 4.0))
        _cz0 = int(math.floor(float(_tr[:, 2].min()) / 4.0))
        _cz1 = int(math.floor(float(_tr[:, 2].max()) / 4.0))
        for _cx in range(_cx0, _cx1 + 1):
            for _cz in range(_cz0, _cz1 + 1):
                _np_mat0_grid.setdefault((_cx, _cz), []).append(_tr)

    def _np_in_tri(x, z, tri, eps=1e-5):
        x0, z0 = float(tri[0, 0]), float(tri[0, 2])
        x1, z1 = float(tri[1, 0]), float(tri[1, 2])
        x2, z2 = float(tri[2, 0]), float(tri[2, 2])
        den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
        if abs(den) < 1e-10:
            return False
        w0 = ((z1 - z2) * (x - x2) + (x2 - x1) * (z - z2)) / den
        w1 = ((z2 - z0) * (x - x2) + (x0 - x2) * (z - z2)) / den
        w2 = 1.0 - w0 - w1
        return (w0 > eps) and (w1 > eps) and (w2 > eps)

    def _np_in_mat0(x, z):
        for _tr in _np_mat0_grid.get((int(math.floor(x / 4.0)), int(math.floor(z / 4.0))), ()):
            if (x < float(_tr[:, 0].min()) - 1e-4 or x > float(_tr[:, 0].max()) + 1e-4
                    or z < float(_tr[:, 2].min()) - 1e-4 or z > float(_tr[:, 2].max()) + 1e-4):
                continue
            if _np_in_tri(x, z, _tr):
                return True
        return False

    def _np_mat0_box(x, z, margin):
        for dx in (-margin, 0.0, margin):
            for dz in (-margin, 0.0, margin):
                if _np_in_mat0(x + dx, z + dz):
                    return True
        return False

    def _clear_p1_exact(x, z, margin):
        return guard.clear_pt_margin(x, z, margin) and not _np_mat0_box(x, z, margin)

    p_x0, p_x1, p_z0, p_z1 = 271.5, 486.5, -750.0, -711.5
    st_x, st_z = 1.05, 0.78
    nx_p = int(round((p_x1 - p_x0) / st_x)) + 1
    nz_p = int(round((p_z1 - p_z0) / st_z)) + 1
    xs_p = [p_x0 + i * (p_x1 - p_x0) / (nx_p - 1) for i in range(nx_p)]
    zs_p = [p_z0 + j * (p_z1 - p_z0) / (nz_p - 1) for j in range(nz_p)]
    ok_p = [[_clear_p1_exact(xs_p[i], zs_p[j], 0.040) for i in range(nx_p)] for j in range(nz_p)]

    mat_map_p = {
        "AISLE": (M_ROAD_FLARE, 3.6, True),
        "FORECOURT": (M_FORECOURT, 1.9, False),
        "STALL": (M_FORECOURT, 1.9, False),
        "PLAZA": (M_FORECOURT, 2.2, False),
        "CURB": (M_CURB, 1.2, False),
        "GRASS": (M_GRASS, 5.0, True),
    }

    # Shared bmesh vertex cache per (kind_q, jj, ii) for interior un-snapped nodes to keep vertex count compact!
    shared_p_verts = {}

    def _get_p1_vert(kind_v, jj, ii, wx_v, wz_v, h_off_fallback, is_exact_grid):
        key = (kind_v, jj, ii)
        if is_exact_grid and key in shared_p_verts:
            return shared_p_verts[key]
        cls_v = _classify_p1p2(wx_v, wz_v)
        hoff_v = cls_v[1] if cls_v is not None else h_off_fallback
        if _np_in_mat0(wx_v, wz_v):
            base_y = ts.surface_y(wx_v, wz_v, mode="road")
            hoff_v = min(hoff_v, 0.016)
        else:
            base_y = max(
                ts.surface_y(wx_v, wz_v, mode="max_ground"),
                ts.surface_y(wx_v, wz_v, mode="road"),
                ts.surface_y(wx_v, wz_v, mode="hgt"),
            )
        lx, ly = lib.w2l_xy(ts, wx_v, wz_v)
        bv = ab.bm.verts.new((lx, ly, (base_y - ts.anc_y) + hoff_v))
        if is_exact_grid:
            shared_p_verts[key] = bv
        return bv

    for j in range(nz_p - 1):
        for i in range(nx_p - 1):
            cs_ij = [(j + 1, i), (j + 1, i + 1), (j, i + 1), (j, i)]
            good = [(xs_p[ii], zs_p[jj]) for (jj, ii) in cs_ij if ok_p[jj][ii]]
            if not good:
                continue
            gx_a = sum(p[0] for p in good) / len(good)
            gz_a = sum(p[1] for p in good) / len(good)
            if not _clear_p1_exact(gx_a, gz_a, 0.040):
                gx_a, gz_a = good[0]
            snapped = []
            exact_flags = []
            valid_q = True
            for jj, ii in cs_ij:
                if ok_p[jj][ii]:
                    snapped.append((xs_p[ii], zs_p[jj]))
                    exact_flags.append(True)
                else:
                    sp = _snap_p1_clear(xs_p[ii], zs_p[jj], gx_a, gz_a, 0.038)
                    if not _clear_p1_exact(sp[0], sp[1], 0.034):
                        valid_q = False
                        break
                    snapped.append(sp)
                    exact_flags.append(False)
            if not valid_q:
                continue
            area2 = abs(
                (snapped[1][0] - snapped[0][0]) * (snapped[2][1] - snapped[0][1])
                - (snapped[2][0] - snapped[0][0]) * (snapped[1][1] - snapped[0][1])
            ) + abs(
                (snapped[2][0] - snapped[0][0]) * (snapped[3][1] - snapped[0][1])
                - (snapped[3][0] - snapped[0][0]) * (snapped[2][1] - snapped[0][1])
            )
            if area2 < 0.0025:
                continue
            xm_q = 0.25 * sum(p[0] for p in snapped)
            zm_q = 0.25 * sum(p[1] for p in snapped)
            if _np_mat0_box(xm_q, zm_q, 0.015):
                continue
            _mid_hit = False
            for _qk in range(4):
                _pa = snapped[_qk]
                _pb = snapped[(_qk + 1) % 4]
                if _np_in_mat0(0.5 * (_pa[0] + _pb[0]), 0.5 * (_pa[1] + _pb[1])):
                    _mid_hit = True
                    break
            if _mid_hit:
                continue
            cls = _classify_p1p2(xm_q, zm_q)
            if cls is None:
                continue
            kind_q, h_off_q = cls
            m_idx_q, uvs_q, sm_q = mat_map_p[kind_q]
            q_bverts = [
                _get_p1_vert(kind_q, cs_ij[k][0], cs_ij[k][1], snapped[k][0], snapped[k][1], h_off_q, exact_flags[k])
                for k in range(4)
            ]
            try:
                fq = ab.bm.faces.new(q_bverts)
                fq.material_index = int(m_idx_q)
                fq.smooth = sm_q
                for lp in fq.loops:
                    co = lp.vert.co
                    lp[ab.uv].uv = (co.x / uvs_q, co.y / uvs_q)
            except ValueError:
                pass

    # Smooth 3D concrete curb loops around the rounded P1/P2 green tree islands & street-side median (razor-sharp curves, low vertex count!)
    def _add_stadium_island_curb(x0_i, x1_i, ds0, ds1, n_cap=10):
        rad = 0.5 * (ds1 - ds0)
        ds_mid = 0.5 * (ds0 + ds1)
        cx_l, cx_r = x0_i + rad, x1_i - rad
        loop_pts = []
        # Top straight (eastward)
        for k in range(6):
            xq = cx_l + (cx_r - cx_l) * k / 6.0
            loop_pts.append((xq, _main_road_south_z(xq) + ds0))
        # Right semicircle
        for k in range(n_cap):
            a = -0.5 * math.pi + math.pi * k / float(n_cap)
            xq = cx_r + math.cos(a) * rad
            loop_pts.append((xq, _main_road_south_z(xq) + ds_mid + math.sin(a) * rad))
        # Bottom straight (westward)
        for k in range(6):
            xq = cx_r - (cx_r - cx_l) * k / 6.0
            loop_pts.append((xq, _main_road_south_z(xq) + ds1))
        # Left semicircle
        for k in range(n_cap):
            a = 0.5 * math.pi + math.pi * k / float(n_cap)
            xq = cx_l + math.cos(a) * rad
            loop_pts.append((xq, _main_road_south_z(xq) + ds_mid + math.sin(a) * rad))
        loop_pts.append(loop_pts[0])
        ab.add_curb_polyline(ts, guard, loop_pts, +1.0, M_ISLAND_CURB, height=0.11, width=0.18, pad=0.16)

    _add_stadium_island_curb(401.2, 417.5, 2.05, 11.15, n_cap=10)
    _add_stadium_island_curb(355.5, 385.2, 2.05, 12.65, n_cap=10)
    _add_stadium_island_curb(422.0, 476.0, 13.0, 15.8, n_cap=8)
    ab.add_curb_polyline(ts, guard, [(float(x), _main_road_south_z(float(x)) + 2.08) for x in range(274, 386, 4)], +1.0, M_CURB, height=0.10, width=0.18, pad=0.18)
    ab.add_curb_polyline(ts, guard, [(float(x), _main_road_south_z(float(x)) + 2.08) for x in range(402, 486, 4)], +1.0, M_CURB, height=0.10, width=0.18, pad=0.18)

    # Crisp white parking bay divider lines on the curved P1/P2 block-paved stall rows (strictly off GM_ASPHALT, 0 toy box cars!)
    def _add_stall_line(wx_s, wz_s, len_z, yaw_r=0.0):
        if guard.clear_obox(wx_s, wz_s, 0.16, len_z, yaw_r, pad=0.16, steps=5):
            us, ns = lib.yaw_world_to_frame(yaw_r)
            yb = max(ts.surface_y(wx_s, wz_s, mode="max_ground"), ts.surface_y(wx_s, wz_s, mode="road")) - ts.anc_y
            cs_l = Vector((*lib.w2l_xy(ts, wx_s, wz_s), 0.0))
            ab.add_obox(cs_l, us, ns, -0.075, 0.075, -len_z * 0.5, len_z * 0.5, yb + 0.03, yb + 0.074, M_MARK, uv=1.0)

    # East P1 North & South stall divider lines following road curvature
    for k_st in range(25):
        sx = 419.5 + k_st * 2.55
        zs_a = _main_road_south_z(sx)
        zs_b = _main_road_south_z(sx + 1.0)
        ang_st = math.atan2(zs_b - zs_a, 1.0)
        _add_stall_line(sx, zs_a + 4.70, 4.4, ang_st)
        if sx <= 477.0:
            _add_stall_line(sx, zs_a + 18.25, 4.2, ang_st)
    # West P2 North & South stall divider lines
    for k_st in range(27):
        sx = 285.5 + k_st * 2.55
        zs_a = _main_road_south_z(sx)
        zs_b = _main_road_south_z(sx + 1.0)
        ang_st = math.atan2(zs_b - zs_a, 1.0)
        _add_stall_line(sx, zs_a + 4.65, 4.3, ang_st)
        if sx <= 339.5:
            _add_stall_line(sx, -720.4, 4.4, 0.0)

    # Curbed tactile pedestrian crossing approaches flanking Altenritter Str. at x=403.8 (outside GM_ASPHALT, road_hits == 0!)
    zn_ped = main_by_x[404][0] - 0.95
    zs_ped = _main_road_south_z(403.8) + 1.05
    for pz_ped in (zn_ped, zs_ped):
        if guard.clear_obox(403.8, pz_ped, 3.2, 1.5, 0.0, pad=0.20, steps=5):
            yp = max(ts.surface_y(403.8, pz_ped, mode="hgt"), ts.surface_y(403.8, pz_ped, mode="max_ground")) - ts.anc_y
            cp_ped = Vector((*lib.w2l_xy(ts, 403.8, pz_ped), 0.0))
            ab.add_obox(cp_ped, u0, n0, -1.6, 1.6, -0.72, 0.72, yp - 0.15, yp + 0.095, M_CURB, uv=1.2, face_mats={"+z": M_BEIGE})

    for rx in range(364, 378, 2):
        rz = -718.8
        if not guard.hit_pt(float(rx), rz, pad=0.5):
            zg = ts.surface_y(float(rx), rz) - ts.anc_y
            cr = Vector((*lib.w2l_xy(ts, float(rx), rz), 0.0))
            ab.add_cyl(cr - n0 * 0.35 + UP * zg, cr - n0 * 0.35 + UP * (zg + 0.78), 0.025, 0.025, 6, M_GALV)
            ab.add_cyl(cr + n0 * 0.35 + UP * zg, cr + n0 * 0.35 + UP * (zg + 0.78), 0.025, 0.025, 6, M_GALV)
            ab.add_cyl(cr - n0 * 0.35 + UP * (zg + 0.78), cr + n0 * 0.35 + UP * (zg + 0.78), 0.025, 0.025, 6, M_GALV)

    # 7. Max-Riegel-Halle & KSV Sportwelt Forecourt Plaza, Wooden Benches, Partnerstadt Sign, KSV Banner & ORGANIC Formhecke Hedges!
    # (Exact match to Street View west/step_12.png, step_16.png, step_18.png!)
    for px, pz, pL, pW in [
        (514.0, -695.2, 44.0, 9.5),   # Max-Riegel-Halle north entrance forecourt plaza
        (526.0, -703.5, 11.0, 10.0),  # Path connecting spiral ramp landing into forecourt
        (554.5, -695.0, 22.0, 5.5),   # KSV Sportwelt entrance walk
    ]:
        if guard.clear_obox(px, pz, pL, pW, 0.0, pad=0.45):
            z_mp, _, z_ap = lib.min_ground_z_rect(ts, px, pz, pL, pW, 0.0)
            cp = Vector((*lib.w2l_xy(ts, px, pz), 0.0))
            ab.add_obox(cp, u0, n0, -pL * 0.5, pL * 0.5, -pW * 0.5, pW * 0.5, z_mp - 0.35, z_ap + 0.06, M_CURB, uv=2.4, face_mats={"+z": M_PAVE})

    # 2 wooden park benches in front of Max-Riegel-Halle foyer (calibrated to u=42%..46% in west/step_12.png!)
    ab.add_park_bench(ts, guard, 533.8, -693.2, math.radians(180.0), M_TIMBER, M_DARK)
    ab.add_park_bench(ts, guard, 531.4, -693.2, math.radians(180.0), M_TIMBER, M_DARK)

    # Blue 'Stadt Baunatal Partnerstaedte' welcome sign at FULL ~2.68 m height on sleek galvanized post (west/step_12.png!)
    ps_x, ps_z = 542.5, -721.95
    ps_yaw = math.radians(-97.0)
    if guard.clear_obox(ps_x, ps_z, 1.1, 0.35, ps_yaw, pad=0.35, steps=3):
        wy_ps = ts.surface_y(ps_x, ps_z, mode="hgt") - ts.anc_y
        cps = Vector((*lib.w2l_xy(ts, ps_x, ps_z), 0.0))
        ups, nps = lib.yaw_world_to_frame(ps_yaw)
        w_ps, h_ps, zb_ps = 0.94, 1.62, 1.06
        # Sleek galvanized tubular post + rear aluminum channel clamps + double-sided full-height Partnerstadt sign plate
        ab.add_cyl(cps + UP * (wy_ps - 0.25), cps + UP * (wy_ps + zb_ps + h_ps + 0.05), 0.036, 0.036, 8, M_GALV)
        ab.add_obox(cps + nps * 0.048, ups, nps, -w_ps * 0.5, w_ps * 0.5, -0.018, 0.018, wy_ps + zb_ps, wy_ps + zb_ps + h_ps, M_WHITE, uv=1.0, skip_bottom=False)
        for z_cl in (wy_ps + zb_ps + 0.24, wy_ps + zb_ps + h_ps - 0.24):
            ab.add_obox(cps + nps * 0.014, ups, nps, -0.18, 0.18, -0.026, 0.026, z_cl - 0.026, z_cl + 0.026, M_GALV, uv=0.5, skip_bottom=False)
        ab.add_cyl(cps + UP * (wy_ps + zb_ps + h_ps + 0.06), cps + UP * (wy_ps + zb_ps + h_ps + 0.12), 0.058, 0.030, 8, M_GALV)
        p0_f = cps - ups * (w_ps * 0.48) + nps * 0.070 + UP * (wy_ps + zb_ps + 0.015)
        p1_f = cps + ups * (w_ps * 0.48) + nps * 0.070 + UP * (wy_ps + zb_ps + 0.015)
        p2_f = cps + ups * (w_ps * 0.48) + nps * 0.070 + UP * (wy_ps + zb_ps + h_ps - 0.015)
        p3_f = cps - ups * (w_ps * 0.48) + nps * 0.070 + UP * (wy_ps + zb_ps + h_ps - 0.015)
        ab.add_quad(p0_f, p1_f, p2_f, p3_f, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], M_PARTNER)
        p0_b = cps + ups * (w_ps * 0.48) - nps * 0.070 + UP * (wy_ps + zb_ps + 0.015)
        p1_b = cps - ups * (w_ps * 0.48) - nps * 0.070 + UP * (wy_ps + zb_ps + 0.015)
        p2_b = cps - ups * (w_ps * 0.48) - nps * 0.070 + UP * (wy_ps + zb_ps + h_ps - 0.015)
        p3_b = cps + ups * (w_ps * 0.48) - nps * 0.070 + UP * (wy_ps + zb_ps + h_ps - 0.015)
        ab.add_quad(p0_b, p1_b, p2_b, p3_b, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], M_PARTNER)

    # Galvanized Steel Truss Frame + Concrete Ballast Blocks holding realistic KSV Sportwelt gym photo banner (west/step_12.png!)
    bx_k, bz_k = 546.0, -717.2
    yaw_kb = math.radians(-24.0)
    ksv_banner_ok = guard.clear_obox(bx_k, bz_k, 3.7, 0.8, yaw_kb, pad=0.25)
    assert ksv_banner_ok, "KSV photo banner unexpectedly blocked by asphalt guard!"
    if ksv_banner_ok:
        wy_k = lib._sample_min_ground(ts, bx_k, bz_k, r=2.1) - ts.anc_y
        ckb = Vector((*lib.w2l_xy(ts, bx_k, bz_k), 0.0))
        ukb, nkb = lib.yaw_world_to_frame(yaw_kb)
        hw_b = 1.78
        z_b0, z_b1 = wy_k + 0.14, wy_k + 1.94
        # Concrete ballast blocks at base of each frame upright + diagonal rear kicker braces
        for lx in (-hw_b, 0.0, hw_b):
            ab.add_obox(ckb + ukb * lx + nkb * 0.06, ukb, nkb, -0.34, 0.34, -0.24, 0.24, wy_k - 0.10, wy_k + 0.16, M_CONC, uv=1.0, skip_bottom=False)
            ab.add_cyl(ckb + ukb * lx + UP * (wy_k - 0.02), ckb + ukb * lx + UP * (z_b1 + 0.06), 0.026, 0.026, 8, M_GALV)
        for lx in (-hw_b, hw_b):
            ab.add_cyl(ckb + ukb * lx + nkb * 0.10 + UP * (wy_k + 0.08), ckb + ukb * lx + UP * (wy_k + 0.90), 0.020, 0.020, 6, M_GALV)
        # Top/bottom horizontal chords, mid stringer, and galvanized back-truss diagonal X-bracing
        for z_ch in (z_b1 + 0.03, z_b0 - 0.03, 0.5 * (z_b0 + z_b1)):
            ab.add_cyl(ckb - ukb * (hw_b + 0.04) + UP * z_ch, ckb + ukb * (hw_b + 0.04) + UP * z_ch, 0.022, 0.022, 8, M_GALV)
        for x_q in (-hw_b * 0.5, 0.0, hw_b * 0.5):
            ab.add_cyl(ckb + ukb * x_q + nkb * 0.16 + UP * z_b0, ckb + ukb * x_q + nkb * 0.16 + UP * z_b1, 0.018, 0.018, 6, M_GALV)
        for x_a, x_b in ((-hw_b, -hw_b * 0.5), (-hw_b * 0.5, 0.0), (0.0, hw_b * 0.5), (hw_b * 0.5, hw_b)):
            ab.add_cyl(ckb + ukb * x_a + nkb * 0.18 + UP * z_b0, ckb + ukb * x_b + nkb * 0.18 + UP * z_b1, 0.013, 0.013, 5, M_GALV)
            ab.add_cyl(ckb + ukb * x_a + nkb * 0.18 + UP * z_b1, ckb + ukb * x_b + nkb * 0.18 + UP * z_b0, 0.013, 0.013, 5, M_GALV)

        def pt_kb(x, y, z):
            return ckb + ukb * x + nkb * y + UP * z

        # Note: camera at (543.4, -727.4) faces -nkb; left-to-right on screen is +ukb -> -ukb, so u0->u1 runs +hw_b -> -hw_b!
        uv_b = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        ab.add_quad(pt_kb(hw_b - 0.05, -0.018, z_b0 + 0.04), pt_kb(-hw_b + 0.05, -0.018, z_b0 + 0.04), pt_kb(-hw_b + 0.05, -0.018, z_b1 - 0.04), pt_kb(hw_b - 0.05, -0.018, z_b1 - 0.04), uv_b, M_KSV_BANNER)
        ab.add_quad(pt_kb(-hw_b + 0.05, 0.018, z_b0 + 0.04), pt_kb(hw_b - 0.05, 0.018, z_b0 + 0.04), pt_kb(hw_b - 0.05, 0.018, z_b1 - 0.04), pt_kb(-hw_b + 0.05, 0.018, z_b1 - 0.04), uv_b, M_KSV_BANNER)

    # StVO Zeichen 101 (!) danger signs along Altenritter Strasse (west/step_18.png & step_41_shot_1!)
    # Relocated +8.6m east of Partnerstadt sign (542.5,-721.95) to eliminate <10m sign cluster at KSV corner
    ab.add_stvo_sign_pole(ts, guard, 556.8, -714.2, math.radians(-168.0), "z101_danger", M_GALV, M_WHITE, M_SIGNS, w=0.68, h=0.78, z_bot=2.05)
    ab.add_stvo_sign_pole(ts, guard, 312.0, -743.0, math.radians(-172.0), "z101_danger", M_GALV, M_WHITE, M_SIGNS, w=0.68, h=0.78, z_bot=2.05)

    # Opposing Glass Pitched-Roof Bus Shelters
    add_bus_shelter(ab, mb, ts, guard, coll, "z2_bus_shelter_north", 514.0, -745.2, math.radians(11.0))
    add_bus_shelter(ab, mb, ts, guard, coll, "z2_bus_shelter_south", 567.5, -712.8, math.radians(193.0))

    # ORGANIC z5_hedge_utils-standard alphaMode='MASK' Trimmed Formhecke Hedges (ZERO Minecraft green boxes!)
    # KSV Sportwelt entrance flanking hedges (west/step_18.png!)
    ab.add_organic_hedge_world(ts, guard, (536.0, -696.2), (551.2, -696.2), M_HCORE, M_HLEAF, width=0.88, height=1.22, seed=501)
    ab.add_organic_hedge_world(ts, guard, (557.8, -696.2), (571.0, -696.2), M_HCORE, M_HLEAF, width=0.88, height=1.22, seed=502)
    # #29b Laubengang front shrub-hedge border (west/step_27_shot_1.png!)
    ab.add_organic_hedge_world(ts, guard, (635.0, -689.5), (686.0, -677.5), M_HCORE, M_SLEAF, width=0.82, height=1.05, seed=503)
    # #29 AWO wood-clad block front clipped hedges (west/step_42.png & step_44.png!)
    ab.add_organic_hedge_world(ts, guard, (727.0, -668.2), (737.0, -665.8), M_HCORE, M_HLEAF, width=0.85, height=1.15, seed=504)
    ab.add_organic_hedge_world(ts, guard, (742.5, -664.4), (754.5, -661.5), M_HCORE, M_HLEAF, width=0.85, height=1.15, seed=505)

    # Organic Multi-Lobe 3D Shrubs along Northern Hillside Edge, AquaPark Median & Gardens!
    shrub_spots = [
        (215.0, -761.0, 1.4, 1.25), (242.0, -745.0, 1.5, 1.30), (272.0, -749.5, 1.4, 1.20),
        (304.0, -754.5, 1.5, 1.35), (336.0, -758.0, 1.5, 1.30), (368.0, -758.5, 1.4, 1.25),
        (402.0, -759.5, 1.6, 1.35), (434.0, -756.5, 1.5, 1.30), (466.0, -752.5, 1.5, 1.35),
        (496.0, -748.0, 1.6, 1.40), (546.0, -737.5, 1.5, 1.30), (576.0, -728.0, 1.4, 1.25),
        # AquaPark median & entrance garden shrubs
        (295.0, -737.0, 1.1, 0.95), (335.0, -741.0, 1.2, 1.00), (376.0, -739.0, 1.3, 1.10),
        (424.0, -736.0, 1.2, 1.00), (455.0, -729.0, 1.2, 1.05),
        # Max-Riegel / KSV / #31-35 / #29 garden shrubs
        (501.0, -692.0, 1.0, 0.85), (531.0, -692.0, 1.1, 0.95), (586.0, -695.0, 1.3, 1.15),
        (621.0, -684.0, 1.2, 1.05), (718.0, -668.0, 1.4, 1.20), (760.0, -660.0, 1.3, 1.15),
    ]
    for si, (sx, sz, rad_s, h_s) in enumerate(shrub_spots):
        ab.add_organic_shrub_world(ts, guard, sx, sz, M_HCORE, M_SLEAF, radius=rad_s, height=h_s, seed=600 + si)

    # 3 Silver Flagpoles in front of KSV Sportwelt (west/step_18.png!)
    for fx in (550.5, 554.0, 557.5):
        fz = -698.8
        if not guard.hit_pt(fx, fz, pad=0.5):
            zg = ts.surface_y(fx, fz) - ts.anc_y
            cf = Vector((*lib.w2l_xy(ts, fx, fz), 0.0))
            ab.add_cyl(cf + UP * (zg - 0.3), cf + UP * (zg + 7.6), 0.065, 0.038, 8, M_GALV)

    # #29b NW Muellboxen
    for mx, mz in [(631.5, -681.0), (632.8, -680.7), (634.1, -680.4)]:
        if not guard.hit_pt(mx, mz, pad=0.5):
            zg = ts.surface_y(mx, mz) - ts.anc_y
            cm = Vector((*lib.w2l_xy(ts, mx, mz), 0.0))
            ab.add_obox(cm, u0, n0, -0.50, 0.50, -0.45, 0.45, zg - 0.2, zg + 1.18, M_DARK, uv=1.2)

    # Galvanized Streetlights along Altenritter Strasse (x=196..772)
    for idx in range(0, len(xs_sorted), 7):
        x = xs_sorted[idx]
        zn, zs = main_by_x[x]
        side = 1 if (idx // 7) % 2 == 0 else -1
        lz = (zs + 1.35) if side > 0 else (zn - 1.35)
        if not guard.hit_pt(float(x), lz, pad=0.60):
            zg = ts.surface_y(float(x), lz) - ts.anc_y
            cl = Vector((*lib.w2l_xy(ts, float(x), lz), 0.0))
            arm = Vector((0.0, 1.0, 0.0)) if side > 0 else Vector((0.0, -1.0, 0.0))
            ab.add_cyl(cl + UP * (zg - 0.4), cl + UP * (zg + 7.8), 0.085, 0.050, 6, M_GALV)
            ab.add_cyl(cl + UP * (zg + 7.75), cl + arm * 1.45 + UP * (zg + 7.95), 0.042, 0.036, 6, M_GALV)
            ab.add_obox(cl + arm * 1.55 + UP * (zg + 7.92), u0, arm, -0.18, 0.18, -0.34, 0.34, -0.06, 0.06, M_DARK, uv=1.0, skip_bottom=False)

    # ==========================================================================
    # 7b. CORNER POLISH — Rounded Curb Returns (-0.14 m skirts), Overpass Ramp
    #     Touchdown Balustrade, AquaPark T-Junction Pedestrian Railings & Corner Greenery
    # ==========================================================================
    def _add_corner_curb_arc(pts_w, mat_i, height=0.12, width=0.18, skirt=-0.14, pad=0.22):
        """Smooth rounded corner curb return segments with deep buried front skirt (-0.14 m)."""
        for _ia in range(len(pts_w) - 1):
            x0a, z0a = pts_w[_ia]
            x1a, z1a = pts_w[_ia + 1]
            dxa, dza = x1a - x0a, z1a - z0a
            lena = math.hypot(dxa, dza)
            if lena < 0.25:
                continue
            anga = math.atan2(dza, dxa)
            cxa, cza = 0.5 * (x0a + x1a), 0.5 * (z0a + z1a)
            if not guard.clear_obox(cxa, cza, lena + 0.04, width, anga, pad=pad, steps=4):
                continue
            ua, na = lib.yaw_world_to_frame(anga)
            zg_a = max(ts.surface_y(cxa, cza, mode="road"), ts.surface_y(cxa, cza, mode="hgt")) - ts.anc_y
            ca_loc = Vector((*lib.w2l_xy(ts, cxa, cza), 0.0))
            ab.add_obox(ca_loc, ua, na, -lena * 0.52, lena * 0.52, -width * 0.5, width * 0.5, zg_a + skirt, zg_a + height, mat_i, uv=1.2)

    # AquaPark T-junction south mouth rounded corner returns (balanced around spike-free road edges x=390..404)
    _add_corner_curb_arc([(384.0, -745.2), (387.2, -745.4), (389.6, -746.8), (391.0, -748.8)], M_CURB, height=0.13)
    _add_corner_curb_arc([(405.2, -743.6), (402.8, -744.2), (400.4, -745.6), (399.2, -747.4)], M_CURB, height=0.13)
    # KSV / P2 mouth rounded corner returns (balanced around x=492..500)
    _add_corner_curb_arc([(486.2, -733.2), (489.0, -733.8), (491.0, -735.2), (492.2, -737.2)], M_CURB, height=0.13)
    _add_corner_curb_arc([(504.8, -731.2), (502.4, -731.8), (500.4, -733.2), (499.2, -735.0)], M_CURB, height=0.13)

    # Spiral Overpass touchdown corner (522.6, -706.5): clean flush concrete ramp apron + twin galvanized handrails
    _td_x, _td_z = 524.2, -706.2
    if guard.clear_obox(_td_x, _td_z, 3.0, 2.2, math.radians(-24.0), pad=0.24, steps=4):
        u_td, n_td = lib.yaw_world_to_frame(math.radians(-24.0))
        z_mtd, _, z_atd = lib.min_ground_z_rect(ts, _td_x, _td_z, 3.0, 2.2, math.radians(-24.0))
        c_td = Vector((*lib.w2l_xy(ts, _td_x, _td_z), 0.0))
        ab.add_obox(c_td, u_td, n_td, -1.5, 1.5, -1.1, 1.1, z_mtd - 0.24, z_atd + 0.05, M_CONC, uv=2.2, face_mats={"+z": M_PAVE})
        for _sy_td in (-1.02, 1.02):
            for _sx_td in (-1.35, 0.0, 1.35):
                p_p = c_td + u_td * _sx_td + n_td * _sy_td + UP * z_atd
                ab.add_cyl(p_p - UP * 0.18, p_p + UP * 1.02, 0.024, 0.024, 6, M_GALV)
            ab.add_cyl(c_td + u_td * (-1.35) + n_td * _sy_td + UP * (z_atd + 1.00),
                       c_td + u_td * (1.35) + n_td * _sy_td + UP * (z_atd + 1.00), 0.028, 0.028, 6, M_GALV)
            ab.add_cyl(c_td + u_td * (-1.35) + n_td * _sy_td + UP * (z_atd + 0.54),
                       c_td + u_td * (1.35) + n_td * _sy_td + UP * (z_atd + 0.54), 0.018, 0.018, 6, M_GALV)

    # AquaPark T-junction pedestrian guardrails flanking the south sidewalk curb corners
    for _gp0, _gp1 in (
        ((391.6, -743.6), (397.2, -743.0)),
        ((401.2, -743.2), (406.4, -743.8)),
    ):
        _gmx, _gmz = 0.5 * (_gp0[0] + _gp1[0]), 0.5 * (_gp0[1] + _gp1[1])
        if guard.clear_obox(_gmx, _gmz, 5.6, 0.18, 0.0, pad=0.22, steps=4):
            _p0g = Vector((*lib.w2l_xy(ts, _gp0[0], _gp0[1]), 0.0))
            _p1g = Vector((*lib.w2l_xy(ts, _gp1[0], _gp1[1]), 0.0))
            _z0g = ts.surface_y(_gp0[0], _gp0[1], mode="hgt") - ts.anc_y
            _z1g = ts.surface_y(_gp1[0], _gp1[1], mode="hgt") - ts.anc_y
            for _kk in range(4):
                _tt = _kk / 3.0
                _pg = _p0g.lerp(_p1g, _tt)
                _zg = _z0g * (1.0 - _tt) + _z1g * _tt
                ab.add_cyl(Vector((_pg.x, _pg.y, _zg - 0.22)), Vector((_pg.x, _pg.y, _zg + 0.92)), 0.022, 0.022, 6, M_GALV)
            for _zr_h in (0.90, 0.48):
                ab.add_cyl(Vector((_p0g.x, _p0g.y, _z0g + _zr_h)), Vector((_p1g.x, _p1g.y, _z1g + _zr_h)), 0.022, 0.022, 6, M_GALV)

    # Organic corner shrubs (MASK leaf cards only, zero opaque cores, zero floating crown discs)
    north_corner_shrubs = [
        (417.5, -729.5, 1.15, 1.05, 761),
        (520.5, -705.5, 1.05, 1.00, 762),
        (560.5, -699.5, 1.05, 0.98, 763),
        (555.0, -715.6, 0.90, 0.85, 764),
    ]
    for _scx, _scz, _scr, _sch, _scsd in north_corner_shrubs:
        ab.add_organic_shrub_world(ts, guard, _scx, _scz, M_HCORE, M_SLEAF, radius=_scr, height=_sch, seed=_scsd, pad=0.28)

    meta = lib.export_z2_glb("bz_z2_streetscape_overpass", ab, mb.mats, ANC_NORTH_X, ANC_NORTH_Z, RAD_NORTH, collisions=coll)
    print(f"GLB 4 (north streetscape) complete: {meta['size_mib']} MiB, {len(coll)} collision boxes")


def build_southern_schools_streetscape_glb(data):
    lib.reset_scene()
    ts = fsu.FSBSurfaceSampler(lib.TILES, ANC_SOUTH_X, ANC_SOUTH_Z, roi=(360.0, 765.0, -630.0, -312.0), cell_size=4.5)
    guard = lib.AsphaltGuard()
    ab = lib.ArchBuilder()
    mb = lib.MaterialBank()
    coll = []

    M_CONC = mb.get("CONCRETE")
    M_CURB = mb.get("CURB_CONC")
    M_BORD = mb.get("BORDSTEIN_GRANIT")
    M_RESURF = mb.get("ROAD_RESURFACE_ASPH")
    M_GULLY = mb.get("GULLY")
    M_GRASS = mb.get("GRASS")
    M_HCORE = None  # pure alpha-MASK leaf cards only (zero opaque core geometry)
    M_HLEAF = mb.get("HEDGE_LEAF")
    M_SLEAF = mb.get("SHRUB_LEAF")
    M_PAVE = mb.get("PAVERS_GREY")
    M_BEIGE = mb.get("PAVERS_BEIGE")
    M_PROM_BUFF = mb.get("PROMENADE_BUFF")
    M_CORNER_PAVE = mb.get("SIDEWALK_CORNER")
    M_BIKE = mb.get("BIKE_RED")
    M_COBBLE = mb.get("COBBLE_BAY")
    M_ASPH = mb.get("ASPHALT_DARK")
    M_COURT_LG = mb.get("COURTYARD_LIGHT_GREY")
    M_ROAD_FLARE = mb.get("ROAD_FLARE_ASPH")
    M_CYC_RED = mb.get("CYCLE_CROSS_RED")
    M_MARK = mb.get("ROAD_MARK_WHITE")
    M_TARTAN = mb.get("TARTAN_COURT")
    M_PPGREEN = mb.get("PINGPONG_GREEN")
    M_PPSLAB = mb.get("PINGPONG_SLAB_DARK")
    M_TIMBER = mb.get("TIMBER_WARM")
    M_FENCE = mb.get("FENCE_DARK")
    M_GALV = mb.get("GALV_STEEL")
    M_ALUM = mb.get("ALUM_FRAME")
    M_DARK = mb.get("DARK_FRAME")
    M_WHITE = mb.get("STUCCO_WHITE")
    M_SIGNS = mb.get("SIGNS")

    u0, n0 = lib.yaw_world_to_frame(0.0)

    # 1. Lush Poly Haven PBR Campus & Park Lawns covering bare mint-green .fsb polygons!
    # CROSS-ZONE BOUNDARY CLAMP: strictly exclude wx >= 548.5, wz >= -355.5 so ZERO Z2_ParkGrassPBR
    # faces ever overflow into neighbor Z3/UF2 Musikschule Baunatal (wx=552..636, wz=-354..-340)!
    south_excl = [
        (548.5, 646.0, -355.5, -310.0),  # Z3 Musikschule Baunatal front yard strict clamp (wz <= -355.5)!
        (646.0, 730.0, -370.0, -310.0),  # Z3 eastern FEA boundary strict clamp
        (506.0, 548.5, -424.0, -312.0),  # Surgical P4 2-lane access road + dual curbs/sidewalks + east lawn zone
        (546.0, 604.5, -428.0, -370.0),  # Rundsporthalle drum
        (583.0, 644.0, -469.5, -443.0),  # Grundschule wing
        (633.0, 695.5, -548.8, -523.2),  # THS burnt-orange North Wing
        (624.5, 696.8, -523.2, -457.0),  # THS central + 3F South Main Wings (leaves curved pine lawn apex & fg grass covered!)
        (591.5, 616.5, -504.5, -485.8),  # THS West 2F Solar Wing
        (571.5, 585.0, -499.0, -487.5),  # THS West Cottage
        (483.5, 500.0, -497.0, -440.5),  # Johanniter-Kita
        (554.0, 575.0, -625.0, -602.0),  # KSV tartan court
    ]
    ab.add_terrain_patch_pbr(ts, guard, 430.0, 725.0, -565.0, -355.5, 4.2, M_GRASS, y_off=0.022, uv_scale=5.0, pad=0.52, exclude_rects=south_excl)

    # 1b & 2. Full ~6.5 m 2-Lane P4 / Rundsporthalle Access Road Entrance + BOTH Left & Right Granite Curbs
    #         + Grey Concrete-Paver Sidewalks sweeping cleanly into P4 (matched 1:1 to step_50_shot_3.png, road_hits == 0!)
    def _clear_asph_exact(wx, wz, margin=0.04):
        return not _pt_in_mat0_box(wx, wz, margin)

    def _z_rad(xq):
        return -315.45 - (xq - 523.5) * 0.092

    def _driveway_asph_edges(wz):
        """Coarse-grid fallback envelope of GM_ASPHALT near P4 (used by outer shrub placement)."""
        xw_min, xe_max = 9999.0, -9999.0
        ix0 = max(0, int(round((511.0 - guard.gx0) / guard.res)))
        ix1 = min(guard.nx - 1, int(round((531.0 - guard.gx0) / guard.res)))
        for dz_w in (-0.75, -0.38, 0.0, 0.38, 0.75):
            iz = int(round(((wz + dz_w) - guard.gz0) / guard.res))
            if not (0 <= iz < guard.nz):
                continue
            hits = [ix for ix in range(ix0, ix1 + 1) if guard.asph[iz, ix]]
            if hits:
                xw_min = min(xw_min, guard.gx0 + min(hits) * guard.res)
                xe_max = max(xe_max, guard.gx0 + max(hits) * guard.res)
        if xw_min > xe_max:
            xc = 523.2 + (wz - (-320.0)) * 0.088
            return (xc - 2.0, xc + 2.0)
        return (xw_min, xe_max)

    # Exact FSB GM_ASPHALT (mat==0) triangle grid near the P4 / FEA junction & corridor
    _mat0_tris_j = []
    for _k, _tr in enumerate(ts.tris):
        if ts.tri_mats[_k] != 0:
            continue
        if _tr[:, 0].max() >= 504.0 and _tr[:, 0].min() <= 552.0 and _tr[:, 2].max() >= -424.0 and _tr[:, 2].min() <= -306.0:
            _mat0_tris_j.append(_tr)
    _mat0_grid = {}
    for _tr in _mat0_tris_j:
        _cx0 = int(math.floor(float(_tr[:, 0].min()) / 3.0))
        _cx1 = int(math.floor(float(_tr[:, 0].max()) / 3.0))
        _cz0 = int(math.floor(float(_tr[:, 2].min()) / 3.0))
        _cz1 = int(math.floor(float(_tr[:, 2].max()) / 3.0))
        for _cx in range(_cx0, _cx1 + 1):
            for _cz in range(_cz0, _cz1 + 1):
                _mat0_grid.setdefault((_cx, _cz), []).append(_tr)

    def _pt_in_tri_mat0(x, z, tri, eps=1e-5):
        x0, z0 = float(tri[0, 0]), float(tri[0, 2])
        x1, z1 = float(tri[1, 0]), float(tri[1, 2])
        x2, z2 = float(tri[2, 0]), float(tri[2, 2])
        den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
        if abs(den) < 1e-10:
            return False
        w0 = ((z1 - z2) * (x - x2) + (x2 - x1) * (z - z2)) / den
        w1 = ((z2 - z0) * (x - x2) + (x0 - x2) * (z - z2)) / den
        w2 = 1.0 - w0 - w1
        return (w0 > eps) and (w1 > eps) and (w2 > eps)

    def _pt_in_mat0(x, z):
        for _tr in _mat0_grid.get((int(math.floor(x / 3.0)), int(math.floor(z / 3.0))), ()):
            if (x < float(_tr[:, 0].min()) - 1e-4 or x > float(_tr[:, 0].max()) + 1e-4
                    or z < float(_tr[:, 2].min()) - 1e-4 or z > float(_tr[:, 2].max()) + 1e-4):
                continue
            if _pt_in_tri_mat0(x, z, _tr):
                return True
        return False

    def _pt_in_mat0_incl(x, z):
        """Inclusive exact mat0 edge test matching engine/QA barycentric tolerance (-1e-4)."""
        for _tr in _mat0_grid.get((int(math.floor(x / 3.0)), int(math.floor(z / 3.0))), ()):
            if (x < float(_tr[:, 0].min()) - 1e-4 or x > float(_tr[:, 0].max()) + 1e-4
                    or z < float(_tr[:, 2].min()) - 1e-4 or z > float(_tr[:, 2].max()) + 1e-4):
                continue
            if ts._bary_tri_y(_tr, x, z) is not None:
                return True
        return False

    def _pt_in_mat0_box(x, z, margin):
        for dx in (-margin, 0.0, margin):
            for dz in (-margin, 0.0, margin):
                if _pt_in_mat0(x + dx, z + dz):
                    return True
        return False

    def _exact_mat0_runs(z):
        segs = []
        for tri in _mat0_tris_j:
            zmin = float(tri[:, 2].min())
            zmax = float(tri[:, 2].max())
            if z < zmin - 1e-6 or z > zmax + 1e-6:
                continue
            xs = []
            for ii in range(3):
                a = tri[ii]
                b = tri[(ii + 1) % 3]
                az = float(a[2]); bz = float(b[2])
                if abs(az - bz) < 1e-9:
                    if abs(az - z) < 1e-6:
                        xs.append(float(a[0])); xs.append(float(b[0]))
                    continue
                t = (z - az) / (bz - az)
                if -1e-7 <= t <= 1.0 + 1e-7:
                    xs.append(float(a[0]) + t * (float(b[0]) - float(a[0])))
            if len(xs) >= 2:
                lo = min(xs); hi = max(xs)
                if hi - lo > 0.01:
                    segs.append((lo, hi))
        if not segs:
            return []
        segs.sort()
        runs = []
        clo, chi = segs[0]
        for lo, hi in segs[1:]:
            if lo <= chi + 0.10:
                if hi > chi:
                    chi = hi
            else:
                runs.append((clo, chi))
                clo, chi = lo, hi
        runs.append((clo, chi))
        return runs

    def _exact_asph_edges(wz, guess_xc=None):
        runs = _exact_mat0_runs(wz)
        if not runs:
            return None
        guess = (523.15 + (wz - (-320.0)) * 0.085) if guess_xc is None else guess_xc

        def _score(r):
            c = 0.5 * (r[0] + r[1])
            w = r[1] - r[0]
            pen = 0.0 if w <= 11.0 else 8.0 + 0.5 * (w - 11.0)
            return abs(c - guess) + pen - 0.05 * min(w, 8.0)
        sel = min(runs, key=_score)
        lo, hi = sel
        if hi - lo > 4.65:
            half_w = 1.99
            c = min(max(guess, lo + half_w), hi - half_w)
            return (c - half_w, c + half_w)
        return sel

    def _z_radweg_north_edge(wx):
        return _z_rad(wx) - 1.10

    def _mg_world(wx, wz):
        return ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y

    def _tri_top_at(wx, wz):
        cx = int(math.floor(wx / ts.cell_size))
        cz = int(math.floor(wz / ts.cell_size))
        best = None
        for tid in ts.grid.get((cx, cz), ()):
            y = ts._bary_tri_y(ts.tris[tid], wx, wz)
            if y is not None and (best is None or y > best):
                best = float(y)
        return best

    _DENV_OFFS = [
        (0.0, 0.0),
        (0.50, 0.0), (-0.50, 0.0), (0.0, 0.50), (0.0, -0.50),
        (0.85, 0.0), (-0.85, 0.0), (0.0, 0.85), (0.0, -0.85),
        (0.60, 0.60), (0.60, -0.60), (-0.60, 0.60), (-0.60, -0.60),
    ]

    def _drape_env(wx, wz):
        """Local rendered FSB top envelope across tiny legacy holes/steps so overlays never dip into holes."""
        best = None
        for dx, dz in _DENV_OFFS:
            y = _tri_top_at(wx + dx, wz + dz)
            if y is not None and (best is None or y > best):
                best = y
        if best is None:
            best = ts.hgt_at(wx, wz)
        h = ts.hgt_at(wx, wz)
        if h > best:
            best = h
        return best

    def _col_sample_max(x_keys, z_keys):
        mx = -999.0
        for xx, zz in zip(x_keys, z_keys):
            v = _mg_world(xx, zz)
            if v > mx:
                mx = v
        return mx

    def _smooth_profile(arr_y, sv, max_curv=0.006, sigma_m=2.2):
        n_p = len(arr_y)
        if n_p < 5:
            return arr_y.copy()
        ym = arr_y.copy()
        for kk in range(1, n_p - 1):
            ym[kk] = float(np.median(arr_y[kk - 1:kk + 2]))
        inv = 0.5 / (sigma_m * sigma_m)
        ys_s = ym.copy()
        for kk in range(n_p):
            dd = sv - sv[kk]
            kp = np.abs(dd) <= 4.0 * sigma_m
            w = np.exp(-(dd[kp] * dd[kp]) * inv)
            ys_s[kk] = float(np.dot(w, ym[kp]) / max(float(w.sum()), 1e-12))
        dsv = np.maximum(np.diff(sv), 1e-3)
        for _ in range(260):
            d1 = np.diff(ys_s) / dsv
            if len(d1) < 2:
                break
            d2 = 2.0 * (d1[1:] - d1[:-1]) / (dsv[1:] + dsv[:-1])
            excess = d2 - np.clip(d2, -max_curv, max_curv)
            if float(np.max(np.abs(excess))) <= 1e-6:
                break
            a_s = dsv[1:]
            b_s = dsv[:-1]
            resp = -2.0 / (dsv[1:] + dsv[:-1]) * (1.0 / a_s + 1.0 / b_s)
            ys_s[1:-1] += np.clip(-excess / resp * 0.55, -0.03, 0.03)
        # Bounded symmetric slope limiter: enforces |dy/ds| <= 0.036 m/m with zero cumulative
        # drift (preserves local FSB elevation, unlike envelope-average Lipschitz projection).
        lim_s = 0.036 * dsv
        for _ in range(300):
            dy = np.diff(ys_s)
            bad = np.where(np.abs(dy) > lim_s + 1e-7)[0]
            if len(bad) == 0:
                break
            for kk in bad:
                ex = abs(float(dy[kk])) - float(lim_s[kk])
                sg = 1.0 if dy[kk] > 0.0 else -1.0
                ys_s[kk] += sg * ex * 0.5
                ys_s[kk + 1] -= sg * ex * 0.5
        return ys_s

    # Build smooth longitudinal corridor from the Radwegfurt north edge into P4 (z = -417.5) on BOTH West & East sides!
    for is_east in (False, True):
        sgn = 1.0 if is_east else -1.0
        row_specs = []

        def _mk_keys(x_in, x_cf, z_ref):
            x_go = x_cf - sgn * 0.24
            x_mid = 0.5 * (x_in + x_go)
            x_cb = x_cf + sgn * 0.18
            sw_w = 1.95 if is_east else 1.80
            x_sw = x_cb + sgn * sw_w
            # Narrow draped grass edge strip (1.4 m) instead of wide 6.5 m slab crossing the junction mound
            x_lw = x_sw + sgn * 1.4
            return {"p_seal": x_in - sgn * 0.035, "p_in": x_in, "p_mid": x_mid, "p_go": x_go, "p_cf_b": x_cf,
                    "p_cf_t": x_cf + sgn * 0.03, "p_cb": x_cb, "p_sw": x_sw, "p_lw": x_lw}

        # East corridor starts south of the red Radwegfurt band (band south edge reaches z=-318.8 at x=548.4)
        wz_start = -319.05 if is_east else -319.75
        wz_cur = wz_start
        last_x_in = None
        while wz_cur >= -417.5:
            xc_a = 523.15 + (wz_cur + 320.0) * 0.085
            flare = 3.5 * (min(1.0, max(0.0, (wz_cur - (-324.5)) / 6.9)) ** 2)
            ed = _exact_asph_edges(wz_cur)
            if ed is None:
                ed = (xc_a - 2.0, xc_a + 2.0)
            xw_a, xe_a = ed
            x_in_raw = (xe_a + 0.002) if is_east else (xw_a - 0.002)
            # Nudge p_in strictly outside exact mat0 (handles 1 mm boundary-rounding slivers)
            for _nudge in range(14):
                if not _pt_in_mat0_box(x_in_raw, wz_cur, 0.002):
                    break
                x_in_raw += sgn * 0.004
            if last_x_in is None:
                last_x_in = x_in_raw
            else:
                x_in_raw = max(last_x_in - 0.10, min(last_x_in + 0.10, x_in_raw))
                last_x_in = x_in_raw
            x_cf = (xc_a + (3.25 + flare)) if is_east else (xc_a - (3.25 + flare))
            if is_east:
                x_cf = max(x_cf, x_in_raw + 0.48)
            else:
                x_cf = min(x_cf, x_in_raw - 0.48)
            xk = _mk_keys(x_in_raw, x_cf, wz_cur)
            # Reject only when interior corridor keys sit on exact live mat0 (real cross-strip rows)
            _chk_pts = [(xk[k], wz_cur) for k in ("p_mid", "p_go", "p_cf_b", "p_cb", "p_sw")]
            row_specs.append({"wz": round(wz_cur, 4), "xc": xc_a, "xk": xk,
                              "edge_hit": any(_pt_in_mat0_box(xq, zq, 0.002) for xq, zq in _chk_pts)})
            step_z = 0.15 if (-323.0 < wz_cur < -316.0) else (0.30 if wz_cur > -327.0 else 0.55)
            wz_cur = round(wz_cur - step_z, 4)

        def _local_mg_max(x0, z0, rx=0.20, rz=0.24):
            mx = -999.0
            for dx in (-rx, 0.0, rx):
                for dz in (-rz, 0.0, rz):
                    xx, zz = x0 + dx, z0 + dz
                    if _pt_in_mat0(xx, zz):
                        continue
                    v = _mg_world(xx, zz)
                    if v > mx:
                        mx = v
            return mx

        # Every corridor key is draped directly to the local rendered FSB surface + small offset
        # (sidewalks/curbs within +2..+4.5 cm of FSB, road edge flush <= +2.2 cm over GM_ASPHALT).
        key_offsets = {
            "p_seal": 0.010, "p_in": 0.013, "p_mid": 0.020, "p_go": 0.024,
            "p_cf_b": 0.028, "p_cf_t": 0.041, "p_cb": 0.041, "p_sw": 0.034, "p_lw": 0.028,
        }

        def _key_base(kn, xval, zval):
            # Rendered ground elevation (highest FSB triangle and terrain heightfield) so
            # sidewalk/curb keys hug the actual visible ground without dipping into mat9 troughs.
            if _pt_in_mat0_incl(xval, zval):
                return ts.surface_y(xval, zval, mode="road") - ts.anc_y
            t_loc = _tri_top_at(xval, zval)
            h_loc = ts.hgt_at(xval, zval)
            b_loc = h_loc if t_loc is None else max(t_loc, h_loc)
            return b_loc - ts.anc_y

        raw_profs = []
        for spec in row_specs:
            wz = spec["wz"]
            xk = spec["xk"]
            if spec["edge_hit"]:
                continue
            base_m = {}
            raw_m = {}
            for kn, off in key_offsets.items():
                xx = xk[kn]
                b = _key_base(kn, xx, wz)
                base_m[kn] = b
                raw_m[kn] = b + off
            # Natural curb reveal over the adjacent gutter even where local FSB steps slightly
            if raw_m["p_cf_t"] < raw_m["p_go"] + 0.014:
                raw_m["p_cf_t"] = raw_m["p_go"] + 0.014
                raw_m["p_cb"] = raw_m["p_cf_t"]
            if raw_m["p_cf_t"] - base_m["p_cf_t"] > 0.045:
                raw_m["p_cf_t"] = base_m["p_cf_t"] + 0.045
                raw_m["p_cb"] = raw_m["p_cf_t"]
            if raw_m["p_sw"] > raw_m["p_cb"]:
                raw_m["p_sw"] = raw_m["p_cb"] - 0.002
            ok_lw = True
            for f_t in (0.25, 0.5, 0.75, 1.0):
                xq = xk["p_sw"] + (xk["p_lw"] - xk["p_sw"]) * f_t
                if _pt_in_mat0_box(xq, wz, 0.03):
                    ok_lw = False
                    break
            raw_profs.append({
                "wz": wz, "xk": xk, "base": base_m, "raw": raw_m,
                "ok_lw": ok_lw,
            })
        if not raw_profs:
            continue

        # Split rows into contiguous ribbons (gaps > 1.3 m are real cross strips) and trim
        # isolated endpoint spikes caused by single legacy FSB triangles.
        comp_lists = []
        cur_c = [raw_profs[0]]
        for rp_c in raw_profs[1:]:
            if abs(rp_c["wz"] - cur_c[-1]["wz"]) > 1.3:
                comp_lists.append(cur_c)
                cur_c = [rp_c]
            else:
                cur_c.append(rp_c)
        comp_lists.append(cur_c)
        clean_comps = []
        for cl in comp_lists:
            changed_t = True
            while changed_t and len(cl) >= 3:
                changed_t = False
                if abs(cl[-1]["raw"]["p_cf_t"] - cl[-2]["raw"]["p_cf_t"]) > 0.055:
                    cl = cl[:-1]
                    changed_t = True
                elif abs(cl[0]["raw"]["p_cf_t"] - cl[1]["raw"]["p_cf_t"]) > 0.055:
                    cl = cl[1:]
                    changed_t = True
            if len(cl) >= 3:
                clean_comps.append(cl)
        if not clean_comps:
            continue
        raw_profs = [rp for cl in clean_comps for rp in cl]
        n_p = len(raw_profs)
        key_names = ("p_seal", "p_in", "p_mid", "p_go", "p_cf_b", "p_cf_t", "p_cb", "p_sw", "p_lw")

        def _lipschitz_proj(a_arr, sv_c, slope_cap=0.0335):
            """Exact bounded-slope (McShane-Whitney average) projection per contiguous ribbon:
            enforces |dy/ds| <= slope_cap everywhere so 1 m QA bins stay below the 4 cm Gate-2
            step while tracking the local FSB profile with zero cumulative drift."""
            n_c = len(a_arr)
            if n_c < 2:
                return a_arr.copy()
            lim_c = slope_cap * np.diff(sv_c)
            lo_c = a_arr.copy()
            hi_c = a_arr.copy()
            for i_c in range(1, n_c):
                lo_c[i_c] = min(lo_c[i_c], lo_c[i_c - 1] + lim_c[i_c - 1])
            for i_c in range(n_c - 2, -1, -1):
                lo_c[i_c] = min(lo_c[i_c], lo_c[i_c + 1] + lim_c[i_c])
            for i_c in range(1, n_c):
                hi_c[i_c] = max(hi_c[i_c], hi_c[i_c - 1] - lim_c[i_c - 1])
            for i_c in range(n_c - 2, -1, -1):
                hi_c[i_c] = max(hi_c[i_c], hi_c[i_c + 1] - lim_c[i_c])
            return lo_c + 0.15 * (hi_c - lo_c)

        proj_raw = {kn: np.zeros(n_p, dtype=np.float64) for kn in key_names}
        idx_cur = 0
        for cl in clean_comps:
            n_c = len(cl)
            sv_c = np.array([-rp["wz"] for rp in cl], dtype=np.float64)
            cur_k = {}
            for kn in key_names:
                a_arr = np.array([rp["raw"][kn] for rp in cl], dtype=np.float64)
                am = a_arr.copy()
                for kk_m in range(1, n_c - 1):
                    am[kk_m] = float(np.median(a_arr[kk_m - 1:kk_m + 2]))
                dd = sv_c[:, None] - sv_c[None, :]
                ww = np.exp(-(dd * dd) / (2.0 * 1.5 * 1.5))
                ww[np.abs(dd) > 6.0] = 0.0
                ag = (ww @ am) / np.maximum(ww.sum(axis=1), 1e-12)
                cur_k[kn] = _lipschitz_proj(ag, sv_c, 0.0335)
            # Lateral paver cross-fall (smoothed raw cb-sw offset) keeps the sidewalk strip
            # edge parallel to the curb so both Ribbon strips share the same longitudinal grade.
            dsw_arr = np.array([rp["raw"]["p_cb"] - rp["raw"]["p_sw"] for rp in cl], dtype=np.float64)
            dd_r = sv_c[:, None] - sv_c[None, :]
            ww_r = np.exp(-(dd_r * dd_r) / (2.0 * 4.0 * 4.0))
            ww_r[np.abs(dd_r) > 16.0] = 0.0
            dsw_sw = (ww_r @ dsw_arr) / np.maximum(ww_r.sum(axis=1), 1e-12)
            dsw_sw = np.maximum(dsw_sw, 0.005)
            # Alternate minimal cross-section relations + lateral paver tie with the Lipschitz
            # projection (0.032 m/m) so curb and paver ribbons are both strictly <= 4 cm/1 m.
            for _it_rel in range(10):
                cur_k["p_cf_t"] = np.maximum(cur_k["p_cf_t"], cur_k["p_go"] + 0.012)
                cur_k["p_cb"] = np.maximum(cur_k["p_cb"], cur_k["p_cf_t"])
                cur_k["p_cf_b"] = np.minimum(cur_k["p_cf_b"], cur_k["p_cf_t"] - 0.012)
                cur_k["p_sw"] = cur_k["p_cb"] - dsw_sw
                cur_k["p_lw"] = np.minimum(cur_k["p_lw"], cur_k["p_sw"] - 0.002)
                for kn in key_names:
                    cur_k[kn] = _lipschitz_proj(cur_k[kn], sv_c, 0.032)
                cur_k["p_sw"] = cur_k["p_cb"] - dsw_sw
            for kn in key_names:
                proj_raw[kn][idx_cur:idx_cur + n_c] = cur_k[kn]
            idx_cur += n_c

        profs = []
        for rp, kk in zip(raw_profs, range(len(raw_profs))):
            xk = rp["xk"]; wz = rp["wz"]
            vals = {kn: float(proj_raw[kn][kk]) for kn in key_names}
            def _pt(kn, y_val):
                xx, zz = xk[kn], wz
                # Never let any road-edge key sink far below live GM_ASPHALT or exceed +2.2 cm
                if _pt_in_mat0_incl(xx, zz):
                    ry = ts.surface_y(xx, zz, mode="road") - ts.anc_y
                    y_val = min(max(y_val, ry - 0.004), ry + 0.022)
                return Vector((*lib.w2l_xy(ts, xx, zz), y_val))
            profs.append({
                "wz": wz,
                "p_seal": _pt("p_seal", vals["p_seal"]),
                "p_in": _pt("p_in", vals["p_in"]),
                "p_mid": _pt("p_mid", vals["p_mid"]),
                "p_go": _pt("p_go", vals["p_go"]),
                "p_cf_b": _pt("p_cf_b", vals["p_cf_b"]),
                "p_cf_t": _pt("p_cf_t", vals["p_cf_t"]),
                "p_cb": _pt("p_cb", vals["p_cb"]),
                "p_sw": _pt("p_sw", vals["p_sw"]),
                "p_lw": _pt("p_lw", vals["p_lw"]),
                "ok_lw": rp["ok_lw"],
            })

        prev_prof = None
        for idx_r, cur_prof in enumerate(profs):
            if prev_prof is None:
                # Close the north end of the curb start with a vertical granite end cap (-0.14 m).
                cb_a, cb_b = cur_prof["p_cf_b"], cur_prof["p_cf_t"]
                cb_ad, cb_bd = cb_a - UP * 0.14, cb_b - UP * 0.14
                if is_east:
                    cq = (cb_b, cb_a, cb_ad, cb_bd)
                else:
                    cq = (cb_a, cb_b, cb_bd, cb_ad)
                ab.add_quad(
                    cq[0], cq[1], cq[2], cq[3],
                    [(0.0, 0.0), (0.12, 0.0), (0.12, 0.12), (0.0, 0.12)],
                    M_BORD,
                )
            if prev_prof is not None and abs(prev_prof["wz"] - cur_prof["wz"]) < 1.3:
                def _strip(k_in, k_out, mat_s, uvs_s, sm_s=False):
                    a0, b0 = prev_prof[k_in], prev_prof[k_out]
                    a1, b1 = cur_prof[k_in], cur_prof[k_out]
                    if is_east:
                        q = (a0, b0, b1, a1)
                    else:
                        q = (b0, a0, a1, b1)
                    ab.add_quad(
                        q[0], q[1], q[2], q[3],
                        [(q[0].x / uvs_s, q[0].y / uvs_s), (q[1].x / uvs_s, q[1].y / uvs_s),
                         (q[2].x / uvs_s, q[2].y / uvs_s), (q[3].x / uvs_s, q[3].y / uvs_s)],
                        mat_s, smooth=sm_s,
                    )

                _strip("p_seal", "p_in", M_RESURF, 3.4, True)
                _strip("p_in", "p_mid", M_ROAD_FLARE, 3.4, True)
                _strip("p_mid", "p_go", M_ROAD_FLARE, 3.4, True)
                _strip("p_go", "p_cf_b", M_COBBLE, 0.9, False)
                _strip("p_cf_b", "p_cf_t", M_BORD, 1.0, False)
                _strip("p_cf_t", "p_cb", M_BORD, 1.0, False)
                # Vertical granite curb front skirt (-0.14 m into asphalt/cobble) so the curve
                # meets the junction asphalt with a razor-straight edge (zero sawtooth teeth).
                fb0, fb1 = prev_prof["p_cf_b"], cur_prof["p_cf_b"]
                fd0, fd1 = fb0 - UP * 0.14, fb1 - UP * 0.14
                if is_east:
                    sq = (fb0, fb1, fd1, fd0)
                else:
                    sq = (fb1, fb0, fd0, fd1)
                ab.add_quad(
                    sq[0], sq[1], sq[2], sq[3],
                    [(0.0, 0.0), (0.0, 0.5), (0.12, 0.5), (0.12, 0.0)],
                    M_BORD,
                )
                _strip("p_cb", "p_sw", M_PAVE, 2.0, False)
                if idx_r % 2 == 0:
                    cj = 0.5 * (cur_prof["p_cf_t"] + cur_prof["p_cb"])
                    ab.add_obox(Vector((cj.x, cj.y, 0.0)), u0, n0, -0.09, 0.09, -0.012, 0.012, cur_prof["p_go"].z, cur_prof["p_cf_t"].z + 0.002, M_COBBLE, uv=0.5)
                if prev_prof["ok_lw"] and cur_prof["ok_lw"] and cur_prof["wz"] >= -395.0:
                    _strip("p_sw", "p_lw", M_GRASS, 4.8, True)
            prev_prof = cur_prof

    # Grounding apron on the small FSB terrain hole just west of P4 (covers floating curb-strip gap at z=-409..-410)
    _apron_z0, _apron_z1 = -413.5, -408.0
    _apron_x0, _apron_x1 = 505.0, 511.5
    for _iz in range(12):
        za_a = _apron_z0 + (_apron_z1 - _apron_z0) * _iz / 12.0
        zb_a = _apron_z0 + (_apron_z1 - _apron_z0) * (_iz + 1) / 12.0
        for _ix in range(5):
            xa_a = _apron_x0 + (_apron_x1 - _apron_x0) * _ix / 5.0
            xb_a = _apron_x0 + (_apron_x1 - _apron_x0) * (_ix + 1) / 5.0
            _pts_a = []
            for xx_a, zz_a in ((xa_a, za_a), (xb_a, za_a), (xb_a, zb_a), (xa_a, zb_a)):
                if _pt_in_mat0_box(xx_a, zz_a, 0.02):
                    _pts_a = None
                    break
                yy_a = ts.surface_y(xx_a, zz_a, mode="hgt") - ts.anc_y - 0.015
                _pts_a.append(Vector((*lib.w2l_xy(ts, xx_a, zz_a), yy_a)))
            if _pts_a is None:
                continue
            ab.add_quad(_pts_a[0], _pts_a[1], _pts_a[2], _pts_a[3],
                        [(0, 0), (1.5, 0), (1.5, 1.5), (0, 1.5)], M_GRASS, smooth=True)

    # ==========================================================================
    # 1c. Explicit Authorized Radwegfurt Cycle Crossing + White Breitstrich Dashes
    #     + Bicycle Pictograms + Conforming Junction Throat Asphalt Resurfacing
    # ==========================================================================
    def _ov_base_y(wx, wz):
        """Rendered top at (wx, wz): exact highest FSB ground triangle or terrain heightfield
        (never the raw mat9 embankment troughs that sit below hgt_at; overlays must lie at the
        real rendered surface / terrain so no FSB mat9/terrain can poke through)."""
        if _pt_in_mat0_incl(wx, wz):
            return ts.surface_y(wx, wz, mode="road")
        best = ts.hgt_at(wx, wz)
        y_loc = _tri_top_at(wx, wz)
        if y_loc is not None and y_loc > best:
            best = y_loc
        return best

    # Smooth corner height field for overlay sheets across the legacy raised mat2 plateau edge
    # (eliminates vertical sawtooth red/green cliffs along the Radwegfurt at x~527..534).
    _cl_x0, _cl_x1, _cl_dx = 524.5, 536.5, 0.05
    _cl_xs = np.arange(_cl_x0, _cl_x1 + 1e-9, _cl_dx)
    _cl_raw = np.array([
        max(_ov_base_y(float(xx), _z_rad(float(xx)) + float(ss)) for ss in np.linspace(-1.0, 1.85, 48))
        for xx in _cl_xs
    ], dtype=np.float64)
    _cl_k = int(round(1.0 / _cl_dx))
    _cl_dil = np.array([
        float(np.max(_cl_raw[max(0, ii - _cl_k):min(len(_cl_xs), ii + _cl_k + 1)]))
        for ii in range(len(_cl_xs))
    ], dtype=np.float64)
    _cl_sig = 0.8 / _cl_dx
    _cl_half = int(3.0 * _cl_sig) + 1
    _cl_ker = np.exp(-(np.arange(-_cl_half, _cl_half + 1) ** 2) / (2.0 * _cl_sig * _cl_sig))
    _cl_ker /= _cl_ker.sum()
    _cl_prof = np.convolve(_cl_dil, _cl_ker, mode="same")
    _cl_prof = np.maximum(_cl_prof, _cl_raw)

    def _corner_lift_at(wx):
        if wx <= _cl_x0 or wx >= _cl_x1:
            return None
        return float(np.interp(wx, _cl_xs, _cl_prof))

    def _ov_y(wx, wz, mat0_off, off):
        env = _ov_base_y(wx, wz)
        if _pt_in_mat0_incl(wx, wz):
            ry = ts.surface_y(wx, wz, mode="road")
            return min(env + off, ry + mat0_off)
        cl = _corner_lift_at(wx)
        if cl is not None and cl > env:
            return cl + off
        return env + off

    def _patch_base_y(wx, wz):
        return _ov_y(wx, wz, 0.013, 0.013)

    def _red_band_y(wx, wz):
        return _ov_y(wx, wz, 0.018, 0.018)

    def _white_mark_y(wx, wz):
        return _ov_y(wx, wz, 0.021, 0.021)

    def _add_wgrid(xa0, xa1, s0, s1, nx, nz, yfunc, mat_i, uv_s=2.5, smooth=False):
        """Shared-vertex draped grid for junction overlays (fine z rows prevent any FSB poke-through)."""
        cols = []
        for ix in range(nx + 1):
            wx = xa0 + (xa1 - xa0) * ix / float(nx)
            za = _z_rad(wx)
            col = []
            for iz in range(nz + 1):
                s = s0 + (s1 - s0) * iz / float(nz)
                wz = za + s
                wy = yfunc(wx, wz)
                lx, ly = lib.w2l_xy(ts, wx, wz)
                col.append(ab.bm.verts.new(Vector((lx, ly, wy - ts.anc_y))))
            cols.append(col)
        for ix in range(nx):
            for iz in range(nz):
                v00, v10 = cols[ix][iz], cols[ix + 1][iz]
                v11, v01 = cols[ix + 1][iz + 1], cols[ix][iz + 1]
                for vs_tri in ((v00, v10, v11), (v00, v11, v01)):
                    try:
                        f = ab.bm.faces.new(vs_tri)
                        f.material_index = int(mat_i)
                        f.smooth = bool(smooth)
                        for lp in f.loops:
                            co = lp.vert.co
                            lp[ab.uv].uv = (co.x / uv_s, co.y / uv_s)
                        f.normal_update()
                        if f.normal.z < 0.0:
                            f.normal_flip()
                    except ValueError:
                        pass

    def _pt_w(wx, wz, wy):
        return Vector((*lib.w2l_xy(ts, wx, wz), wy - ts.anc_y))

    def _add_wquad(p0, p1, p2, p3, yfunc, mat, uv_s=3.0, smooth=False):
        pts = [_pt_w(p[0], p[1], yfunc(p[0], p[1])) for p in (p0, p1, p2, p3)]
        uvs = [(pts[0].x / uv_s, pts[0].y / uv_s), (pts[1].x / uv_s, pts[1].y / uv_s),
               (pts[2].x / uv_s, pts[2].y / uv_s), (pts[3].x / uv_s, pts[3].y / uv_s)]
        ab.add_quad(pts[0], pts[1], pts[2], pts[3], uvs, mat, smooth=smooth)

    def _add_wrect(cx_r, cz_r, hl, hw, ang_r, yfunc, mat_i):
        ca, sa = math.cos(ang_r), math.sin(ang_r)
        cs = []
        for su, sv in ((-hl, hw), (hl, hw), (hl, -hw), (-hl, -hw)):
            cs.append((cx_r + su * ca - sv * sa, cz_r + su * sa + sv * ca))
        _add_wquad(cs[0], cs[1], cs[2], cs[3], yfunc, mat_i, uv_s=2.0)

    def _add_wseg(cx_r, cz_r, x0_r, z0_r, x1_r, z1_r, thick_r, ang_r, yfunc, mat_i):
        ca, sa = math.cos(ang_r), math.sin(ang_r)
        dxm, dzm = (x1_r - x0_r), (z1_r - z0_r)
        Lm = math.hypot(dxm, dzm) + 1e-8
        nxm, nzm = -dzm / Lm * (thick_r * 0.5), dxm / Lm * (thick_r * 0.5)
        pts_local = [
            (x0_r - nxm, z0_r - nzm), (x1_r - nxm, z1_r - nzm),
            (x1_r + nxm, z1_r + nzm), (x0_r + nxm, z0_r + nzm),
        ]
        cs_w = [(cx_r + xl * ca - zl * sa, cz_r + xl * sa + zl * ca) for xl, zl in pts_local]
        _add_wquad(cs_w[0], cs_w[1], cs_w[2], cs_w[3], yfunc, mat_i, uv_s=2.0)

    def _add_bike_pictogram(cx_r, cz_r, ang_r, mat_i, scale_r=1.0):
        rw = 0.25 * scale_r
        th_w = 0.052 * scale_r
        n_seg = 12
        for wx0 in (-0.48 * scale_r, 0.48 * scale_r):
            for k in range(n_seg):
                a0 = 2.0 * math.pi * k / n_seg
                a1 = 2.0 * math.pi * (k + 1) / n_seg
                _add_wseg(
                    cx_r, cz_r,
                    wx0 + math.cos(a0) * rw, math.sin(a0) * rw,
                    wx0 + math.cos(a1) * rw, math.sin(a1) * rw,
                    th_w, ang_r, _white_mark_y, mat_i,
                )
        th_f = 0.048 * scale_r
        tubes = [
            ((-0.48, 0.0), (-0.14, 0.34)), ((-0.14, 0.34), (-0.04, 0.0)), ((-0.04, 0.0), (-0.48, 0.0)),
            ((-0.14, 0.34), (-0.04, 0.0)),
            ((-0.12, 0.34), (0.32, 0.36)), ((0.32, 0.36), (-0.04, 0.0)),
            ((0.32, 0.36), (0.48, 0.0)), ((0.30, 0.36), (0.28, 0.54)),
            ((0.20, 0.54), (0.40, 0.54)), ((-0.24, 0.40), (-0.04, 0.40)),
        ]
        for (xa, za), (xb, zb) in tubes:
            _add_wseg(cx_r, cz_r, xa * scale_r, za * scale_r, xb * scale_r, zb * scale_r, th_f, ang_r, _white_mark_y, mat_i)

    ang_rad = math.atan2(-0.092, 1.0)
    # Trim overlays to live junction carriageway east of the legacy raised GM_ASPHALT_OLD hump
    # (x <= 522.84), eliminating the impossible mat0-vs-mat10 height conflict and duplicate of
    # the removed UF2_CycleCrossingRed overlap.
    xr0, xr1 = 523.0, 549.2
    # Conforming junction throat asphalt base north & south of the red crossing (never overlaps
    # red band, so zero patch-vs-red depth fighting; fine z rows prevent FSB poke-through).
    _add_wgrid(xr0, xr1, 1.00, 4.40, 100, 68, _patch_base_y, M_RESURF, uv_s=3.2, smooth=True)
    _add_wgrid(xr0, xr1, -1.26, -1.00, 100, 7, _patch_base_y, M_RESURF, uv_s=3.2, smooth=True)
    # Laser-straight, unbroken 2.00 m red-asphalt Radwegfurt (deep brick-red marking material)
    # 0.02 m z-rows resolve the FSB mat2/mat0 cliff cleanly without any poke-through.
    _add_wgrid(xr0, xr1, -1.00, 1.00, 100, 100, _red_band_y, M_CYC_RED, uv_s=2.5, smooth=False)

    def _add_wrect_grid(cx_r, cz_r, hl, hw, ang_r, yfunc, mat_i, nx=4, nz=2):
        ca, sa = math.cos(ang_r), math.sin(ang_r)
        cols = []
        for ix in range(nx + 1):
            su = -hl + 2.0 * hl * ix / float(nx)
            col = []
            for iz in range(nz + 1):
                sv = hw - 2.0 * hw * iz / float(nz)
                wx = cx_r + su * ca - sv * sa
                wz = cz_r + su * sa + sv * ca
                wy = yfunc(wx, wz)
                lx, ly = lib.w2l_xy(ts, wx, wz)
                col.append(ab.bm.verts.new(Vector((lx, ly, wy - ts.anc_y))))
            cols.append(col)
        for ix in range(nx):
            for iz in range(nz):
                v00, v10 = cols[ix][iz], cols[ix + 1][iz]
                v11, v01 = cols[ix + 1][iz + 1], cols[ix][iz + 1]
                for vs_tri in ((v00, v10, v11), (v00, v11, v01)):
                    try:
                        f = ab.bm.faces.new(vs_tri)
                        f.material_index = int(mat_i)
                        f.smooth = False
                        for lp in f.loops:
                            co = lp.vert.co
                            lp[ab.uv].uv = (co.x / 2.0, co.y / 2.0)
                        f.normal_update()
                        if f.normal.z < 0.0:
                            f.normal_flip()
                    except ValueError:
                        pass

    # Thick white Breitstrich dashed border lines (0.52 x 0.24 m, pitch 1.04 m) on BOTH edges
    cur_x = 524.70
    while cur_x <= 548.8:
        zc_cur = _z_rad(cur_x)
        for sgn_b in (-1.0, 1.0):
            _add_wrect_grid(
                cur_x - math.sin(ang_rad) * (sgn_b * 1.12),
                zc_cur + math.cos(ang_rad) * (sgn_b * 1.12),
                0.27, 0.12, ang_rad, _white_mark_y, M_MARK, nx=3, nz=2,
            )
        cur_x += 1.04
    # Foreground FEA carriageway white lane divider dashes south of Radwegfurt
    for lx_d in (525.8, 531.0, 536.2, 541.4):
        _add_wrect_grid(lx_d, _z_rad(lx_d) + 2.15, 0.92, 0.085, ang_rad, _white_mark_y, M_MARK, nx=4, nz=2)
    # Crisp white bicycle pictograms on the red cycle crossing (both fully on flat mat2 asphalt)
    for bx_i in (528.2, 535.0):
        _add_bike_pictogram(bx_i, _z_rad(bx_i), ang_rad, M_MARK, scale_r=1.08)

    # Continuous grey concrete-paver corner sidewalk apron along the north edge of the Radwegfurt
    # on the right foreground (step_50_shot_3.png bottom-right!), now built as a finely subdivided
    # FSB-draped surface at rendered ground +2.8 cm (zero rigid floating slabs or vertical steps).
    # Clean corner border strip parallel to the red cycle lane / white dashed line (constant s 1.26..1.50,
    # x 528.8..531.2), lying flush on the smooth corner base with zero ragged stair-step cells.
    _ap_s0, _ap_s1 = 1.26, 1.50
    _ap_x0, _ap_x1 = 528.8, 531.2
    _ap_nx, _ap_nz = 12, 4
    _ap_cols = []
    for _ix_a in range(_ap_nx + 1):
        xa_s = _ap_x0 + (_ap_x1 - _ap_x0) * _ix_a / float(_ap_nx)
        z_in_a = _z_rad(xa_s) + _ap_s0
        col_a = []
        for _iz_a in range(_ap_nz + 1):
            px_a = xa_s
            pz_a = z_in_a + (_ap_s1 - _ap_s0) * _iz_a / float(_ap_nz)
            if _pt_in_mat0_box(px_a, pz_a, 0.008):
                col_a.append(None)
                continue
            best_a = _ov_base_y(px_a, pz_a)
            cl_a = _corner_lift_at(px_a)
            if cl_a is not None and cl_a > best_a:
                best_a = cl_a
            ys_a = best_a - ts.anc_y + 0.032
            lx_a, ly_a = lib.w2l_xy(ts, px_a, pz_a)
            col_a.append(ab.bm.verts.new(Vector((lx_a, ly_a, ys_a))))
        _ap_cols.append(col_a)
    for _ix_a in range(_ap_nx):
        for _iz_a in range(_ap_nz):
            vs = [_ap_cols[_ix_a][_iz_a], _ap_cols[_ix_a + 1][_iz_a],
                  _ap_cols[_ix_a + 1][_iz_a + 1], _ap_cols[_ix_a][_iz_a + 1]]
            if any(v is None for v in vs):
                continue
            try:
                f_a = ab.bm.faces.new(vs)
                f_a.material_index = int(M_CORNER_PAVE)
                f_a.smooth = True
                for lp in f_a.loops:
                    co = lp.vert.co
                    lp[ab.uv].uv = (co.x / 1.8, co.y / 1.8)
                f_a.normal_update()
                if f_a.normal.z < 0.0:
                    f_a.normal_flip()
            except ValueError:
                pass


    # Tall Slim Galvanized Tapered Streetlamp Pole + Angled LED Luminaire Arm on Right Grass Corner (x_screen ~ 86% in step_50_shot_3!)
    lamp_rx, lamp_rz = 535.0, -321.0
    if _clear_asph_exact(lamp_rx, lamp_rz, 0.65):
        zg_lr = max(213.66, ts.surface_y(lamp_rx, lamp_rz, mode="max_ground")) - ts.anc_y
        clr = Vector((*lib.w2l_xy(ts, lamp_rx, lamp_rz), 0.0))
        ab.add_cyl(clr + UP * (zg_lr - 0.5), clr + UP * (zg_lr + 8.65), 0.092, 0.046, 8, M_GALV)
        arm_dir = Vector((0.68, -0.73, 0.0)).normalized()
        p_top = clr + UP * (zg_lr + 8.60)
        p_tip = p_top + arm_dir * 1.48 + UP * 0.72
        ab.add_cyl(p_top, p_tip, 0.044, 0.032, 6, M_GALV)
        u_led = Vector((arm_dir.x, arm_dir.y, 0.36)).normalized()
        n_led = Vector((-arm_dir.y, arm_dir.x, 0.0)).normalized()
        ab.add_obox(p_tip + arm_dir * 0.18 + UP * 0.06, u_led, n_led, -0.36, 0.36, -0.14, 0.14, -0.045, 0.045, M_DARK, uv=1.0, skip_bottom=False, face_mats={"+z": M_ALUM})

    # Royal-Blue 'P4 Rundsporthalle' Parking Sign on Twin Silver Posts relocated to (544.5, -331.5)
    # -> >=12.3 m from native StVO 205 sign and >=14.5 m from corner streetlamp (eliminates <10 m cluster)
    p4_rx, p4_rz = 544.5, -331.5
    if _clear_asph_exact(p4_rx, p4_rz, 0.80):
        zg_p4 = max(213.62, ts.surface_y(p4_rx, p4_rz, mode="hgt")) - ts.anc_y
        cp4 = Vector((*lib.w2l_xy(ts, p4_rx, p4_rz), 0.0))
        up4, np4 = lib.yaw_world_to_frame(math.radians(-8.0))
        w_p4, h_p4, zb_p4 = 1.12, 1.04, 1.32
        for lx_p in (-w_p4 * 0.38, w_p4 * 0.38):
            ab.add_cyl(cp4 + up4 * lx_p + UP * (zg_p4 - 0.40), cp4 + up4 * lx_p + UP * (zg_p4 + zb_p4 + h_p4 + 0.04), 0.038, 0.038, 8, M_GALV)
        ab.add_obox(cp4, up4, np4, -w_p4 * 0.5, w_p4 * 0.5, -0.028, 0.028, zg_p4 + zb_p4, zg_p4 + zb_p4 + h_p4, M_WHITE, uv=1.0, skip_bottom=False)
        ab.add_sign_quad(
            cp4 - up4 * (w_p4 * 0.48) + np4 * 0.034 + UP * (zg_p4 + zb_p4 + 0.02),
            cp4 + up4 * (w_p4 * 0.48) + np4 * 0.034 + UP * (zg_p4 + zb_p4 + 0.02),
            cp4 + up4 * (w_p4 * 0.48) + np4 * 0.034 + UP * (zg_p4 + zb_p4 + h_p4 - 0.02),
            cp4 - up4 * (w_p4 * 0.48) + np4 * 0.034 + UP * (zg_p4 + zb_p4 + h_p4 - 0.02),
            "p4_sign", M_SIGNS,
        )

    # Slim Galvanized Signpost behind Left Sidewalk (seen at x_screen ~ 28% in step_50_shot_3!)
    if _clear_asph_exact(516.8, -328.5, 0.55):
        ab.add_stvo_sign_pole(ts, guard, 516.8, -328.5, math.radians(82.0), "z314_p", M_GALV, M_WHITE, M_SIGNS, w=0.46, h=0.46, z_bot=1.95, pad=0.45)

    # Continuous Organic Green alphaMode='MASK' Woodland Understory Shrub/Bush Edge behind Left Sidewalk (shifted west of widened 6.5 m road + 1.8 m sidewalk!)
    west_understory_segs = [
        ((515.2, -321.5), (514.6, -329.0), 1.55, 1.28, 710),
        ((514.6, -329.0), (514.0, -339.0), 1.65, 1.52, 711),
        ((514.0, -339.0), (513.2, -352.0), 1.75, 1.38, 712),
        ((513.2, -352.0), (512.2, -368.0), 1.75, 1.60, 713),
        ((512.2, -368.0), (511.4, -390.0), 1.70, 1.45, 714),
        ((511.4, -390.0), (510.6, -424.0), 1.65, 1.50, 715),
    ]
    for p0_u, p1_u, w_u, h_u, sd_u in west_understory_segs:
        ab.add_organic_hedge_world(ts, guard, p0_u, p1_u, M_HCORE, M_SLEAF, width=w_u, height=h_u, seed=sd_u, leaf_card_size=0.64, pad=0.45)
    for ui, uz_s in enumerate([-322.0 - k * 2.6 for k in range(39)]):
        xw_edge, _ = _driveway_asph_edges(float(uz_s))
        r_front = 1.35 + (ui % 3) * 0.22
        h_front = 1.15 + ((ui * 5) % 4) * 0.28
        ab.add_organic_shrub_world(ts, guard, xw_edge - 4.55 - (ui % 2) * 0.45, float(uz_s), M_HCORE, M_SLEAF, radius=r_front, height=h_front, seed=820 + ui, pad=0.35)
        if ui % 2 == 0:
            r_back = 1.75 + (ui % 3) * 0.25
            h_back = 1.75 + ((ui * 3) % 3) * 0.30
            ab.add_organic_shrub_world(ts, guard, xw_edge - 6.30 - (ui % 3) * 0.45, float(uz_s) - 1.2, M_HCORE, M_HLEAF, radius=r_back, height=h_back, seed=940 + ui, pad=0.35)

    # Long curved organic Formhecke hedge hugging the outer edge of the widened east sidewalk right behind Zone 30 sign (step_50_shot_3.png center-right!)
    # Deterministic centerline from carriageway geometry (avoids spurious FSB side-strip at wz=-358..-362 poisoning hedge envelope)
    def _east_hedge_x(wz_h):
        xc_h = 523.15 + (wz_h - (-320.0)) * 0.085
        fl_h = 3.5 * (min(1.0, max(0.0, (wz_h - (-324.5)) / 6.9)) ** 2)
        x_cf_h = xc_h + 3.25 + fl_h
        return x_cf_h + 0.18 + 1.95 + 0.52

    hedge_zs = [round(-338.6 - k * 3.2, 2) for k in range(20)]
    for kh in range(len(hedge_zs) - 1):
        za_h, zb_h = hedge_zs[kh], hedge_zs[kh + 1]
        # Skip the spurious FSB side-strip at wz=-358..-362 that would block the hedge guard
        if -365.0 <= 0.5 * (za_h + zb_h) <= -353.5:
            continue
        ab.add_organic_hedge_world(
            ts, guard,
            (_east_hedge_x(za_h), za_h),
            (_east_hedge_x(zb_h), zb_h),
            M_HCORE, M_HLEAF, width=1.06, height=1.18, seed=700 + kh, leaf_card_size=0.58, pad=0.24,
        )
    ab.add_organic_hedge_world(ts, guard, (544.0, -370.2), (558.5, -370.2), M_HCORE, M_HLEAF, width=0.92, height=1.22, seed=730)

    # StVO 'Zone 30' white square sign pole right behind the widened east sidewalk facing SOUTH (+Z) toward FEA (step_50_shot_3.png center!)
    ab.add_stvo_sign_pole(ts, guard, _east_hedge_x(-338.4) - 0.20, -338.4, math.radians(-8.0), "zone30_sign", M_GALV, M_WHITE, M_SIGNS, w=0.66, h=0.72, z_bot=1.95)

    # Rundsporthalle paved perimeter forecourt apron (south/west/east entrances)
    for ang_d in range(160, 365, 16):
        ar = math.radians(ang_d)
        px = 575.2 + math.cos(ar) * 28.5
        pz = -398.9 - math.sin(ar) * 28.5
        if pz <= -370.2 and guard.clear_obox(px, pz, 8.2, 5.2, -ar, pad=0.45):
            up_a, np_a = lib.yaw_world_to_frame(-ar + math.pi * 0.5)
            z_ma, _, z_aa = lib.min_ground_z_rect(ts, px, pz, 8.2, 5.2, -ar)
            ca = Vector((*lib.w2l_xy(ts, px, pz), 0.0))
            ab.add_obox(ca, up_a, np_a, -4.3, 4.3, -2.6, 2.6, z_ma - 0.35, z_aa + 0.055, M_CURB, uv=2.4, face_mats={"+z": M_PAVE})

    # Streetlights along Rundsporthalle / P4 access road & forecourt (step_50_shot_3.png right!)
    # Relocated north-west lamp from (521.6,-396.0) -> (519.8,-404.0) to clear native FSB lamp (528.6,-393.8, 7.3m)
    for lx, lz, side_x in [(519.8, -404.0, -1.0), (520.8, -422.0, -1.0), (611.5, -396.0, 1.0), (611.5, -424.0, 1.0)]:
        if not guard.hit_pt(lx, lz, pad=0.75) and not guard.hit_pt(lx + side_x * 1.75, lz, pad=0.55):
            zg = ts.surface_y(lx, lz) - ts.anc_y
            cl = Vector((*lib.w2l_xy(ts, lx, lz), 0.0))
            arm = Vector((side_x, 0.0, 0.0))
            ab.add_cyl(cl + UP * (zg - 0.4), cl + UP * (zg + 7.6), 0.08, 0.048, 6, M_GALV)
            ab.add_cyl(cl + UP * (zg + 7.55), cl + arm * 1.25 + UP * (zg + 7.75), 0.04, 0.035, 6, M_GALV)
            ab.add_obox(cl + arm * 1.35 + UP * (zg + 7.72), arm, n0, -0.32, 0.32, -0.16, 0.16, -0.05, 0.05, M_DARK, uv=1.0, skip_bottom=False)

    # 3. P4 & Central School Parking Median Islands, Wheel Stops & P4/P Signs
    yaw_p4 = math.radians(-2.4)
    if guard.clear_obox(471.0, -412.0, 68.0, 6.2, yaw_p4, pad=0.55):
        u_p4, n_p4 = lib.yaw_world_to_frame(yaw_p4)
        z_m, _, z_a = lib.min_ground_z_rect(ts, 471.0, -412.0, 68.0, 6.2, yaw_p4)
        cp = Vector((*lib.w2l_xy(ts, 471.0, -412.0), 0.0))
        ab.add_obox(cp, u_p4, n_p4, -34.0, 34.0, -3.0, 3.0, z_m - 0.35, z_a + 0.14, M_CURB, uv=3.0, face_mats={"+z": M_GRASS})
        for ix in range(-30, 31, 6):
            for sy in (-2.55, 2.55):
                cw_w = cp + u_p4 * ix + n_p4 * sy
                wx_w = ts.anc_wx + cw_w.x
                wz_w = ts.anc_wz - cw_w.y
                zg_w = lib._sample_min_ground(ts, wx_w, wz_w, r=1.95) - ts.anc_y
                ab.add_obox(cw_w, u_p4, n_p4, -1.8, 1.8, -0.11, 0.11, min(z_a + 0.14, zg_w) - 0.30, z_a + 0.28, M_CURB, uv=1.0)

    ab.add_stvo_sign_pole(ts, guard, 508.5, -412.5, math.radians(0.0), "p4_sign", M_GALV, M_DARK, M_SIGNS, w=0.72, h=0.72, z_bot=2.20)
    ab.add_stvo_sign_pole(ts, guard, 635.5, -410.5, math.radians(180.0), "z314_p", M_GALV, M_DARK, M_SIGNS, w=0.68, h=0.68, z_bot=2.20)

    if guard.clear_obox(656.5, -410.5, 42.0, 5.2, 0.0, pad=0.55):
        z_m, _, z_a = lib.min_ground_z_rect(ts, 656.5, -410.5, 42.0, 5.2, 0.0)
        cp = Vector((*lib.w2l_xy(ts, 656.5, -410.5), 0.0))
        ab.add_obox(cp, u0, n0, -21.0, 21.0, -2.55, 2.55, z_m - 0.35, z_a + 0.14, M_CURB, uv=3.0, face_mats={"+z": M_GRASS})
        for ix in range(-18, 19, 6):
            for sy in (-2.15, 2.15):
                cw_w = cp + u0 * ix + n0 * sy
                wx_w = ts.anc_wx + cw_w.x
                wz_w = ts.anc_wz - cw_w.y
                zg_w = lib._sample_min_ground(ts, wx_w, wz_w, r=1.95) - ts.anc_y
                ab.add_obox(cw_w, u0, n0, -1.8, 1.8, -0.11, 0.11, min(z_a + 0.14, zg_w) - 0.30, z_a + 0.28, M_CURB, uv=1.0)

    # 4. THEODOR-HEUSS-SCHULE (THS) WEST COURTYARD PLAZA — FORENSIC 1:1 MATCH TO step_257_shot_2_ths_3.png!
    #   - ONE single unbroken Catmull-Rom spline-extruded warm-cream/buff interlocking-brick curved promenade
    #     (ZERO zig-zag overlapping planks, ZERO internal concrete curb seams!) wrapping rightward around the
    #     curved pine-lawn apex (u=25% at bottom -> rightward lawn apex u=48.7% at (618.2, -522.35) -> curving
    #     back left into 1F connector) AND flaring smoothly on the foreground right (u=80% -> u=100%) with crisp
    #     light-grey concrete Rasenkantenstein lawn edging on BOTH outer edges!
    ths_prom_main = [
        (598.0, -521.9, 2.10, 1.90),
        (603.5, -521.8, 2.15, 1.95),
        (607.5, -521.6, 2.30, 1.85),
        (611.2, -520.9, 2.30, 3.80),
        (614.8, -520.2, 2.35, 7.20),
        (618.4, -520.0, 2.38, 2.45),
        (623.8, -521.8, 2.35, 2.20),
        (630.2, -523.1, 2.15, 2.10),
        (636.8, -522.4, 2.05, 2.10),
    ]
    ab.add_catmull_spline_ribbon(
        ts, guard, ths_prom_main, subdivs_per_seg=14,
        mat_pave=M_PROM_BUFF, mat_edge=M_CURB,
        y_off=0.058, edge_w=0.11, edge_h=0.015,
        left_edge=True, right_edge=True,
        uv_along=1.8, uv_across=1.8,
    )

    # Weathered medium-light warm-grey asphalt/concrete table-tennis court flush with buff promenade (zero floating lip)
    ap_x, ap_z, ap_L, ap_W = 626.8, -513.4, 24.0, 15.6
    if guard.clear_obox(ap_x, ap_z, ap_L, ap_W, 0.0, pad=0.40):
        z_map, _, z_aap = lib.min_ground_z_rect(ts, ap_x, ap_z, ap_L, ap_W, 0.0)
        cap = Vector((*lib.w2l_xy(ts, ap_x, ap_z), 0.0))
        ab.add_obox(cap, u0, n0, -ap_L * 0.5, ap_L * 0.5, -ap_W * 0.5, ap_W * 0.5, z_map - 0.35, z_aap + 0.044, M_CURB, uv=3.2, face_mats={"+z": M_COURT_LG})

    # 2 Authentic German Concrete Ping-Pong Tables (Tischtennisplatten) built with shared BMesh vertices:
    # tabletop grid includes leg edge & net seam vertices so legs, slab and net form one grounded connected component.
    z_court_top = z_aap + 0.044
    for tx, tz in [(621.8, -517.6), (624.1, -514.1)]:
        zb_tt = lib._sample_min_ground(ts, tx, tz, r=0.85) - ts.anc_y - 0.05
        zt_tt = z_court_top + 0.70
        ctt = Vector((*lib.w2l_xy(ts, tx, tz), 0.0))
        u_tt, n_tt = lib.yaw_world_to_frame(math.radians(34.0))
        vcache = {}

        def gv(ex, ey, ez):
            key = (round(ex, 5), round(ey, 5), round(ez, 5))
            v = vcache.get(key)
            if v is None:
                p = ctt + u_tt * ex + n_tt * ey + UP * ez
                v = ab.bm.verts.new(p)
                vcache[key] = v
            return v

        def gf(coords, mat_idx, uvs=None, smooth=False):
            vs = [gv(*c) for c in coords]
            try:
                f = ab.bm.faces.new(vs)
                f.material_index = int(mat_idx)
                f.smooth = smooth
                if uvs is None:
                    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
                for lp, uv in zip(f.loops, uvs):
                    lp[ab.uv].uv = uv
            except ValueError:
                pass

        xs_g = [-0.92, -0.615, -0.505, -0.018, 0.018, 0.505, 0.615, 0.92]
        ys_g = [-0.52, -0.27, 0.27, 0.52]
        z_top = zt_tt + 0.032
        # Top green playing surface + underside slate grid
        for ix in range(len(xs_g) - 1):
            for iy in range(len(ys_g) - 1):
                x0g, x1g = xs_g[ix], xs_g[ix + 1]
                y0g, y1g = ys_g[iy], ys_g[iy + 1]
                gf([(x0g, y0g, z_top), (x1g, y0g, z_top), (x1g, y1g, z_top), (x0g, y1g, z_top)], M_PPGREEN,
                   [(x0g / 1.5, y0g / 1.5), (x1g / 1.5, y0g / 1.5), (x1g / 1.5, y1g / 1.5), (x0g / 1.5, y1g / 1.5)])
                gf([(x0g, y1g, zt_tt), (x1g, y1g, zt_tt), (x1g, y0g, zt_tt), (x0g, y0g, zt_tt)], M_PPSLAB)
        # Perimeter side edges (white slab edge)
        for iy in (0, len(ys_g) - 1):
            yg = ys_g[iy]
            for ix in range(len(xs_g) - 1):
                x0g, x1g = xs_g[ix], xs_g[ix + 1]
                if iy == 0:
                    gf([(x0g, yg, zt_tt), (x1g, yg, zt_tt), (x1g, yg, z_top), (x0g, yg, z_top)], M_WHITE)
                else:
                    gf([(x1g, yg, zt_tt), (x0g, yg, zt_tt), (x0g, yg, z_top), (x1g, yg, z_top)], M_WHITE)
        for ix in (0, len(xs_g) - 1):
            xg = xs_g[ix]
            for iy in range(len(ys_g) - 1):
                y0g, y1g = ys_g[iy], ys_g[iy + 1]
                if ix == 0:
                    gf([(xg, y1g, zt_tt), (xg, y0g, zt_tt), (xg, y0g, z_top), (xg, y1g, z_top)], M_WHITE)
                else:
                    gf([(xg, y0g, zt_tt), (xg, y1g, zt_tt), (xg, y1g, z_top), (xg, y0g, z_top)], M_WHITE)
        # Two recessed concrete pedestal legs (top corners share tabletop underside grid vertices)
        for lx in (-0.56, 0.56):
            lx0, lx1 = lx - 0.055, lx + 0.055
            ly0, ly1 = -0.27, 0.27
            gf([(lx0, ly1, zb_tt), (lx1, ly1, zb_tt), (lx1, ly1, zt_tt), (lx0, ly1, zt_tt)], M_PPSLAB)
            gf([(lx1, ly0, zb_tt), (lx0, ly0, zb_tt), (lx0, ly0, zt_tt), (lx1, ly0, zt_tt)], M_PPSLAB)
            gf([(lx1, ly1, zb_tt), (lx1, ly0, zb_tt), (lx1, ly0, zt_tt), (lx1, ly1, zt_tt)], M_PPSLAB)
            gf([(lx0, ly0, zb_tt), (lx0, ly1, zb_tt), (lx0, ly1, zt_tt), (lx0, ly0, zt_tt)], M_PPSLAB)
            gf([(lx0, ly0, zb_tt), (lx1, ly0, zb_tt), (lx1, ly1, zb_tt), (lx0, ly1, zb_tt)], M_PPSLAB)
        # Galvanized steel net: outer faces share tabletop top grid along x=+-0.018; dark inner band shares net top corners
        z_net_top = zt_tt + 0.185
        z_net_bot = zt_tt + 0.060
        for ex in (-0.018, 0.018):
            gf([(ex, -0.52, z_top), (ex, 0.52, z_top), (ex, 0.52, z_net_top), (ex, -0.52, z_net_top)], M_GALV)
        for ey in (-0.52, 0.52):
            gf([(-0.018, ey, z_top), (0.018, ey, z_top), (0.018, ey, z_net_top), (-0.018, ey, z_net_top)], M_GALV)
        gf([(-0.018, -0.52, z_net_top), (0.018, -0.52, z_net_top), (0.018, 0.52, z_net_top), (-0.018, 0.52, z_net_top)], M_GALV)
        # Dark mesh stripe inset between z_net_bot..z_net_top, welded at net top corners;
        # add lower closing edges at z_net_bot to share bottom line with net? bottom not needed visually.
        for ex in (-0.018, 0.018):
            gf([(ex, -0.52, z_net_bot), (ex, 0.52, z_net_bot), (ex, 0.52, z_net_top), (ex, -0.52, z_net_top)], M_DARK)
        for ey in (-0.52, 0.52):
            gf([(-0.018, ey, z_net_bot), (0.018, ey, z_net_bot), (0.018, ey, z_net_top), (-0.018, ey, z_net_top)], M_DARK)
        gf([(-0.018, -0.52, z_net_bot), (0.018, -0.52, z_net_bot), (0.018, 0.52, z_net_bot), (-0.018, 0.52, z_net_bot)], M_DARK)

    # Raised wooden seating deck along South Main Building north wall (step_257_shot_2 far right!) + lawn stone bench
    wd_x, wd_z = 631.5, -508.8
    z_wd = ts.surface_y(wd_x, wd_z, mode="hgt") - ts.anc_y + 0.06
    z_wdb = min(z_wd - 0.10, lib._sample_min_ground(ts, wd_x, wd_z, r=2.8) - ts.anc_y - 0.12)
    ab.add_obox(Vector((*lib.w2l_xy(ts, wd_x, wd_z), 0.0)), u0, n0, -2.6, 2.6, -1.3, 1.3, z_wdb, z_wd + 0.36, M_TIMBER, uv=1.8)

    sb_x, sb_z = 615.4, -530.8
    z_sb = ts.surface_y(sb_x, sb_z, mode="hgt") - ts.anc_y + 0.02
    z_sbb = min(z_sb - 0.10, lib._sample_min_ground(ts, sb_x, sb_z, r=0.7) - ts.anc_y - 0.12)
    ab.add_obox(Vector((*lib.w2l_xy(ts, sb_x, sb_z), 0.0)), u0, n0, -0.58, 0.58, -0.24, 0.24, z_sbb, z_sb + 0.34, M_PPSLAB, uv=1.2, face_mats={"+z": M_TIMBER})

    # Slender modern post-top pathway lamp right at the curved pine-lawn apex (u_screen = 48.3%, unobstructed right of twin pines!)
    for lx, lz in [(618.2, -522.45), (596.0, -512.0), (704.0, -492.0)]:
        if not guard.hit_pt(lx, lz, pad=0.5):
            zg = ts.surface_y(lx, lz, mode="hgt") - ts.anc_y
            cl = Vector((*lib.w2l_xy(ts, lx, lz), 0.0))
            ab.add_cyl(cl + UP * (zg - 0.3), cl + UP * (zg + 4.35), 0.044, 0.036, 8, M_GALV)
            # Sleek modern open-cage cylindrical post-top lantern head
            ab.add_cyl(cl + UP * (zg + 4.35), cl + UP * (zg + 4.42), 0.055, 0.14, 10, M_ALUM)
            for si_l in range(3):
                al = 2.0 * math.pi * si_l / 3.0
                ps_l = cl + Vector((math.cos(al) * 0.11, math.sin(al) * 0.11, 0.0))
                ab.add_cyl(ps_l + UP * (zg + 4.40), ps_l + UP * (zg + 4.74), 0.010, 0.010, 5, M_GALV)
            ab.add_cyl(cl + UP * (zg + 4.72), cl + UP * (zg + 4.82), 0.17, 0.05, 10, M_ALUM)

    # 5. Red-Brick Stadtpark / Platz am Birnbaum Park Walkways (step_257_shot_4_ths_5.png & step_290_shot_1!)
    park_walks = [
        (706.0, -545.0, 712.0, -512.0),
        (712.0, -512.0, 718.0, -476.0),
        (718.0, -476.0, 712.0, -445.0),
        (562.0, -545.0, 560.0, -500.0),
        (560.0, -500.0, 554.0, -455.0),
    ]
    for xa, za, xb, zb in park_walks:
        xm, zm = 0.5 * (xa + xb), 0.5 * (za + zb)
        ang_w = math.atan2(zb - za, xb - xa)
        seg_l = math.hypot(xb - xa, zb - za)
        n_sub = max(2, int(round(seg_l / 6.0)))
        sub_l = seg_l / n_sub
        uw, nw = lib.yaw_world_to_frame(ang_w)
        for s in range(n_sub):
            tm = (s + 0.5) / n_sub
            sx = xa + (xb - xa) * tm
            sz = za + (zb - za) * tm
            if guard.clear_obox(sx, sz, sub_l, 2.5, ang_w, pad=0.5):
                z_mw, _, z_aw = lib.min_ground_z_rect(ts, sx, sz, sub_l, 2.5, ang_w)
                cw = Vector((*lib.w2l_xy(ts, sx, sz), 0.0))
                ab.add_obox(cw, uw, nw, -sub_l * 0.54, sub_l * 0.54, -1.25, 1.25, z_mw - 0.30, z_aw + 0.06, M_CURB, uv=1.8, face_mats={"+z": M_BIKE})

    # Organic Multi-Lobe Shrubs across Rundsporthalle, P4, Grundschule & THS Campus!
    campus_shrubs = [
        (510.0, -378.0, 1.4, 1.15), (509.5, -395.0, 1.5, 1.25), (509.0, -416.0, 1.4, 1.15),
        (536.0, -382.0, 1.2, 1.00), (542.0, -418.0, 1.3, 1.10), (610.0, -382.0, 1.2, 1.05),
        (580.0, -441.5, 1.2, 1.00), (642.0, -441.5, 1.3, 1.10), (597.5, -528.5, 1.2, 1.05),
        (626.0, -534.0, 1.2, 1.05), (702.0, -518.0, 1.5, 1.35), (705.0, -468.0, 1.4, 1.20),
    ]
    for si, (sx, sz, rs, hs) in enumerate(campus_shrubs):
        ab.add_organic_shrub_world(ts, guard, sx, sz, M_HCORE, M_SLEAF, radius=rs, height=hs, seed=750 + si)

    # 6. Red Tartan Sports Court south of KSV Sportwelt (x=554..574, z=-624..-602)
    tcx, tcz, tcL, tcW = 564.5, -613.5, 19.2, 22.0
    if guard.clear_obox(tcx, tcz, tcL, tcW, 0.0, pad=0.4):
        z_mt, _, z_at = lib.min_ground_z_rect(ts, tcx, tcz, tcL, tcW, 0.0)
        ct = Vector((*lib.w2l_xy(ts, tcx, tcz), 0.0))
        ab.add_obox(ct, u0, n0, -tcL * 0.5, tcL * 0.5, -tcW * 0.5, tcW * 0.5, z_mt - 0.6, z_at + 0.10, M_CONC, uv=3.0, skip_top=True)

        def pt_t(x, y, z):
            return ct + u0 * x + n0 * y + UP * z

        ab.add_quad(pt_t(-tcL * 0.5, tcW * 0.5, z_at + 0.11), pt_t(tcL * 0.5, tcW * 0.5, z_at + 0.11), pt_t(tcL * 0.5, -tcW * 0.5, z_at + 0.11), pt_t(-tcL * 0.5, -tcW * 0.5, z_at + 0.11), [(0, 0), (1, 0), (1, 1), (0, 1)], M_TARTAN)
        z_fb = z_mt - 0.55
        for sy in (-tcW * 0.5, tcW * 0.5):
            for sx in range(-9, 10, 3):
                ab.add_cyl(pt_t(sx, sy, z_fb), pt_t(sx, sy, z_at + 3.10), 0.04, 0.04, 6, M_FENCE)
            for zh in (1.0, 2.0, 3.05):
                ab.add_cyl(pt_t(-tcL * 0.5, sy, z_at + zh), pt_t(tcL * 0.5, sy, z_at + zh), 0.025, 0.025, 6, M_FENCE)
            sgn = -1.0 if sy > 0 else 1.0
            ab.add_cyl(pt_t(0.0, sy + sgn * 0.4, z_fb), pt_t(0.0, sy + sgn * 0.4, z_at + 3.4), 0.075, 0.075, 8, M_GALV)
            ab.add_obox(ct + n0 * (sy + sgn * 0.9), u0, n0, -0.90, 0.90, -0.05, 0.05, z_at + 2.85, z_at + 3.90, M_WHITE, uv=1.0, skip_bottom=False)

    # ==========================================================================
    # 7b. CORNER POLISH — Rounded P4/FEA Curb Returns (-0.14 m skirt), Pedestrian
    #     Corner Ramps & Guardrails, School Plaza Boundaries & Corner Greenery
    # ==========================================================================
    def _add_south_curb_arc(pts_w, mat_i=M_BORD, height=0.11, width=0.18, skirt=-0.14, pad=0.18):
        for _ia in range(len(pts_w) - 1):
            x0a, z0a = pts_w[_ia]
            x1a, z1a = pts_w[_ia + 1]
            dxa, dza = x1a - x0a, z1a - z0a
            lena = math.hypot(dxa, dza)
            if lena < 0.25:
                continue
            anga = math.atan2(dza, dxa)
            cxa, cza = 0.5 * (x0a + x1a), 0.5 * (z0a + z1a)
            if not guard.clear_obox(cxa, cza, lena + 0.04, width, anga, pad=pad, steps=4):
                continue
            if _pt_in_mat0_box(cxa, cza, 0.03):
                continue
            ua, na = lib.yaw_world_to_frame(anga)
            zg_a = max(ts.surface_y(cxa, cza, mode="road"), ts.surface_y(cxa, cza, mode="hgt")) - ts.anc_y
            ca_loc = Vector((*lib.w2l_xy(ts, cxa, cza), 0.0))
            ab.add_obox(ca_loc, ua, na, -lena * 0.52, lena * 0.52, -width * 0.5, width * 0.5, zg_a + skirt, zg_a + height, mat_i, uv=1.2)

    # 1) Rounded curb returns hugging the P4 / FEA junction corners (west & east flank)
    _add_south_curb_arc([(519.2, -323.8), (518.8, -322.0), (517.6, -320.6), (515.8, -319.6), (513.6, -319.2)])
    _add_south_curb_arc([(532.4, -321.6), (535.8, -321.2), (539.0, -321.9), (541.8, -323.9), (543.6, -326.6), (544.4, -329.2)])

    # Flush pedestrian corner ramp stones + slim galvanized corner guardrails at P4/FEA corner
    for _rx_p, _rz_p, _ryaw_p, _mat_top_p in (
        (517.6, -322.2, math.radians(-16.0), M_BEIGE),
        (540.2, -324.6, math.radians(-38.0), M_BEIGE),
    ):
        if guard.clear_obox(_rx_p, _rz_p, 1.8, 1.5, _ryaw_p, pad=0.25, steps=4) and not _pt_in_mat0_box(_rx_p, _rz_p, 0.25):
            _up_r, _np_r = lib.yaw_world_to_frame(_ryaw_p)
            _zm_r, _, _za_r = lib.min_ground_z_rect(ts, _rx_p, _rz_p, 1.8, 1.5, _ryaw_p)
            _cr_p = Vector((*lib.w2l_xy(ts, _rx_p, _rz_p), 0.0))
            ab.add_obox(_cr_p, _up_r, _np_r, -0.90, 0.90, -0.75, 0.75, _zm_r - 0.14, _za_r + 0.085, M_CURB, uv=1.2, face_mats={"+z": _mat_top_p})

    # Galvanized corner guardrail along east P4 corner grass verge
    for _gp0, _gp1 in (
        ((540.8, -326.8), (541.8, -333.2)),
    ):
        _gmx, _gmz = 0.5 * (_gp0[0] + _gp1[0]), 0.5 * (_gp0[1] + _gp1[1])
        if guard.clear_obox(_gmx, _gmz, 6.4, 0.18, math.radians(80.7), pad=0.18, steps=4):
            _p0g = Vector((*lib.w2l_xy(ts, _gp0[0], _gp0[1]), 0.0))
            _p1g = Vector((*lib.w2l_xy(ts, _gp1[0], _gp1[1]), 0.0))
            _z0g = ts.surface_y(_gp0[0], _gp0[1], mode="hgt") - ts.anc_y
            _z1g = ts.surface_y(_gp1[0], _gp1[1], mode="hgt") - ts.anc_y
            for _kk in range(4):
                _tt = _kk / 3.0
                _pg = _p0g.lerp(_p1g, _tt)
                _zg = _z0g * (1.0 - _tt) + _z1g * _tt
                ab.add_cyl(Vector((_pg.x, _pg.y, _zg - 0.24)), Vector((_pg.x, _pg.y, _zg + 0.92)), 0.022, 0.022, 6, M_GALV)
            for _zr_h in (0.90, 0.48):
                ab.add_cyl(Vector((_p0g.x, _p0g.y, _z0g + _zr_h)), Vector((_p1g.x, _p1g.y, _z1g + _zr_h)), 0.022, 0.022, 6, M_GALV)

    # 2) School plaza corner boundaries (Grundschule 4 corners) + THS courtyard corner handrails
    gs_corners = [
        (582.0, -444.2, 1.0, 1.0),
        (647.2, -445.4, -1.0, 1.0),
        (581.4, -470.2, 1.0, -1.0),
        (646.6, -471.6, -1.0, -1.0),
    ]
    for _cgx, _cgz, _sgx, _sgz in gs_corners:
        if guard.clear_obox(_cgx, _cgz, 3.6, 0.20, 0.0, pad=0.22, steps=4) and not _pt_in_mat0_box(_cgx, _cgz, 0.30):
            _zg_c = max(ts.surface_y(_cgx, _cgz, mode="hgt"), ts.surface_y(_cgx, _cgz, mode="road")) - ts.anc_y
            _cc_c = Vector((*lib.w2l_xy(ts, _cgx, _cgz), 0.0))
            # Flush L-shaped Rasenkantenstein corner border (0.18 m wide, -0.14 m buried skirt)
            ab.add_obox(_cc_c, u0, n0, -1.8, 1.8, -0.09, 0.09, _zg_c - 0.14, _zg_c + 0.09, M_CURB, uv=1.4)
            ab.add_obox(_cc_c, u0, n0, _sgx * 1.71 - 0.09, _sgx * 1.71 + 0.09, -1.8, 1.8, _zg_c - 0.14, _zg_c + 0.09, M_CURB, uv=1.4)

    # THS courtyard SW/SE corner ramp steps + galvanized handrails linking buff promenade to lawn
    for _tx_h, _tz_h, _syaw_h in ((596.5, -524.6, math.radians(20.0)), (636.4, -524.8, math.radians(-25.0))):
        if guard.clear_obox(_tx_h, _tz_h, 1.6, 1.2, _syaw_h, pad=0.20, steps=4) and not _pt_in_mat0_box(_tx_h, _tz_h, 0.25):
            _uh_t, _nh_t = lib.yaw_world_to_frame(_syaw_h)
            _zm_t, _, _za_t = lib.min_ground_z_rect(ts, _tx_h, _tz_h, 1.6, 1.2, _syaw_h)
            _ct_h = Vector((*lib.w2l_xy(ts, _tx_h, _tz_h), 0.0))
            ab.add_obox(_ct_h, _uh_t, _nh_t, -0.80, 0.80, -0.60, 0.60, _zm_t - 0.15, _za_t + 0.065, M_CURB, uv=1.2, face_mats={"+z": M_PROM_BUFF})
            for _hr_s in (-0.74, 0.74):
                ab.add_cyl(_ct_h + _uh_t * _hr_s + _nh_t * 0.52 + UP * (_zm_t - 0.20), _ct_h + _uh_t * _hr_s + _nh_t * 0.52 + UP * (_za_t + 0.94), 0.022, 0.022, 6, M_GALV)
            ab.add_cyl(_ct_h - _uh_t * 0.74 + _nh_t * 0.52 + UP * (_za_t + 0.92), _ct_h + _uh_t * 0.74 + _nh_t * 0.52 + UP * (_za_t + 0.92), 0.026, 0.026, 6, M_GALV)

    # 3) Organic corner greenery (MASK leaf cards only, zero opaque cores, zero floating crowns)
    south_corner_shrubs = [
        (538.2, -331.5, 1.12, 1.02, 770),
        (534.8, -337.5, 1.08, 0.98, 771),
        (542.5, -368.5, 1.12, 1.05, 772),
        (538.2, -372.0, 1.05, 0.98, 773),
        (598.2, -526.5, 1.05, 0.98, 774),
        (635.0, -525.8, 1.02, 0.95, 775),
        (580.5, -445.0, 1.05, 0.95, 776),
        (648.5, -446.0, 1.05, 0.98, 777),
        (579.5, -471.0, 1.05, 0.96, 778),
        (648.5, -472.5, 1.05, 0.98, 779),
    ]
    for _scx, _scz, _scr, _sch, _scsd in south_corner_shrubs:
        ab.add_organic_shrub_world(ts, guard, _scx, _scz, M_HCORE, M_SLEAF, radius=_scr, height=_sch, seed=_scsd, pad=0.26)

    meta = lib.export_z2_glb("bz_z2_streetscape_schools", ab, mb.mats, ANC_SOUTH_X, ANC_SOUTH_Z, RAD_SOUTH, collisions=coll)
    print(f"GLB 5 (south schools streetscape) complete: {meta['size_mib']} MiB, {len(coll)} collision boxes")


def main():
    if "--all-z2" in sys.argv:
        import build_z2_aquapark_ksv as b_aq
        import build_z2_schools_rsh as b_sc
        import build_z2_res_stadtpark as b_rs
        b_aq.main()
        b_sc.main()
        if "--skip-res" not in sys.argv:
            b_rs.main()
    with open(os.path.join(BASE_DIR, "z2_data.json"), "r", encoding="utf-8") as f:
        data = json.load(f)
    build_northern_corridor_glb(data)
    build_southern_schools_streetscape_glb(data)
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
