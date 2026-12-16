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
    # Bridge South Pier (528.6, -721.8) -> u=99.5%; Upper Curved Nose (524.0, -712.8, h=4.38) -> u=80.2%, v=42.1%;
    # Lower Ramp elevated cleanly ~0.65 m above rising lawn with dark shadow gap underneath -> Touchdown (522.6, -706.5)!
    ctrl = [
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

    # Compact north hillside abutment wall (well north of asphalt)
    pn_ab = Vector((*lib.w2l_xy(ts, 531.7, -745.4), 0.0))
    zg_na = ts.surface_y(531.7, -745.4, mode="hgt") - ts.anc_y
    u_ab, n_ab = lib.yaw_world_to_frame(math.radians(99.0))
    ab.add_obox(pn_ab, u_ab, n_ab, -1.2, 0.6, -half_w - 0.15, half_w + 0.15, zg_na - 2.2, z_ref + 5.86, M_CONC, uv=3.0)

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
    M_HCORE = mb.get("HEDGE_CORE")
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
            ab.add_quad(pf1 + UP * (y_road_e - 0.10), pf0 + UP * (y_road_e - 0.10), pf0 + UP * z_cb_mid, pf1 + UP * z_cb_mid, [(0, 0), (1, 0), (1, 0.15), (0, 0.15)], M_CURB)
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
        for _ in range(8):
            mid = 0.5 * (lo + hi)
            xm, zm = xb + (xg - xb) * mid, zb + (zg - zb) * mid
            if guard.clear_pt_margin(xm, zm, margin):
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

    p_x0, p_x1, p_z0, p_z1 = 271.5, 486.5, -750.0, -711.5
    st_x, st_z = 1.05, 0.78
    nx_p = int(round((p_x1 - p_x0) / st_x)) + 1
    nz_p = int(round((p_z1 - p_z0) / st_z)) + 1
    xs_p = [p_x0 + i * (p_x1 - p_x0) / (nx_p - 1) for i in range(nx_p)]
    zs_p = [p_z0 + j * (p_z1 - p_z0) / (nz_p - 1) for j in range(nz_p)]
    ok_p = [[guard.clear_pt_margin(xs_p[i], zs_p[j], 0.036) for i in range(nx_p)] for j in range(nz_p)]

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
            if not guard.clear_pt_margin(gx_a, gz_a, 0.036):
                gx_a, gz_a = good[0]
            snapped = []
            exact_flags = []
            valid_q = True
            for jj, ii in cs_ij:
                if ok_p[jj][ii]:
                    snapped.append((xs_p[ii], zs_p[jj]))
                    exact_flags.append(True)
                else:
                    sp = _snap_p1_clear(xs_p[ii], zs_p[jj], gx_a, gz_a, 0.036)
                    if not guard.clear_pt_margin(sp[0], sp[1], 0.032):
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
    ab.add_stvo_sign_pole(ts, guard, 548.2, -718.5, math.radians(-168.0), "z101_danger", M_GALV, M_WHITE, M_SIGNS, w=0.68, h=0.78, z_bot=2.05)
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
    M_HCORE = mb.get("HEDGE_CORE")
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
        x0, y0, z0 = float(tri[0, 0]), float(tri[0, 2]), float(tri[0, 2])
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
        cx = int(math.floor(x / 3.0))
        cz = int(math.floor(z / 3.0))
        for tri in _mat0_grid.get((cx, cz), ()):
            if (x < float(tri[:, 0].min()) - 1e-4 or x > float(tri[:, 0].max()) + 1e-4
                    or z < float(tri[:, 2].min()) - 1e-4 or z > float(tri[:, 2].max()) + 1e-4):
                continue
            if _pt_in_tri_mat0(x, z, tri):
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
            # FSB cross-strip asphalt merges with P4 asphalt at z ~ -358..-362 / -402..-408:
            # recover the 3.98 m-wide P4 carriageway sub-interval nearest the corridor centerline guess.
            half_w = 1.99
            c = min(max(guess, lo + half_w), hi - half_w)
            return (c - half_w, c + half_w)
        return sel

    def _z_radweg_north_edge(wx):
        return _z_rad(wx) - 1.10

    def _mg_world(wx, wz):
        return ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y

    def _col_sample_max(x_keys, z_keys):
        mx = -999.0
        for xx, zz in zip(x_keys, z_keys):
            v = _mg_world(xx, zz)
            if v > mx:
                mx = v
        return mx

    # Build smooth longitudinal corridor from the Radwegfurt north edge into P4 (z = -417.5) on BOTH West & East sides!
    # - Seals junction wedge up to crossing north edge via diagonal edge cross-section
    # - Uses EXACT FSB mat0 asphalt edges (x_in = road edge +/- 0.022 m) with flush p_in + 1m mid key,
    #   so the asphalt flare ramps smoothly up to cover any old raised FSB kerb/verge with ZERO green slivers.
    for is_east in (False, True):
        sgn = 1.0 if is_east else -1.0
        row_specs = []

        def _mk_keys(x_in, x_cf, z_ref):
            x_go = x_cf - sgn * 0.24
            x_mid = 0.5 * (x_in + x_go)
            x_cb = x_cf + sgn * 0.18
            sw_w = 1.95 if is_east else 1.80
            x_sw = x_cb + sgn * sw_w
            x_lw = 548.4 if is_east else (x_sw - 6.5)
            return {"p_seal": x_in - sgn * 0.035, "p_in": x_in, "p_mid": x_mid, "p_go": x_go, "p_cf_b": x_cf,
                    "p_cf_t": x_cf + sgn * 0.03, "p_cb": x_cb, "p_sw": x_sw, "p_lw": x_lw}

        # --- Diagonal first row hugging the crossing north edge ---
        z_ref_e = -317.0 if is_east else -316.2
        ed = _exact_asph_edges(z_ref_e)
        if ed is None:
            xc_g = 523.15 + (z_ref_e + 320.0) * 0.085
            ed = (xc_g - 2.0, xc_g + 2.0)
        xw_e, xe_e = ed
        xc_e = 523.15 + (z_ref_e + 320.0) * 0.085
        flare_e = 3.5 * (min(1.0, max(0.0, (z_ref_e - (-324.5)) / 6.9)) ** 2)
        x_in_e = (xe_e + 0.002) if is_east else (xw_e - 0.002)
        wz_start = -317.60 if is_east else -316.65
        # Iterate so the diagonal edge-row p_in lies exactly 2 mm outside the live mat0 edge at its ACTUAL z
        for _it in range(3):
            ed_at = _exact_asph_edges(round(_z_rad(x_in_e) - 1.255, 4))
            if ed_at is not None:
                x_in_e = (ed_at[1] + 0.002) if is_east else (ed_at[0] - 0.002)
        cf_e = (xc_e + (3.25 + flare_e)) if is_east else (xc_e - (3.25 + flare_e))
        cf_e = max(cf_e, x_in_e + 0.48) if is_east else min(cf_e, x_in_e - 0.48)
        keys_e = _mk_keys(x_in_e, cf_e, z_ref_e)
        zk_edge = {}
        for kn, xk in keys_e.items():
            if kn == "p_lw":
                zk_edge[kn] = wz_start + 0.08
            else:
                ze = _z_rad(xk) - 1.255
                if ze < wz_start + 0.05:
                    ze = wz_start + 0.05
                zk_edge[kn] = round(ze, 4)
        row_specs.append({
            "is_edge": True, "wz": round(0.5 * (min(zk_edge.values()) + max(zk_edge.values())), 4),
            "zk": zk_edge, "x_keys": keys_e, "xc": xc_e,
        })
        wz_cur = wz_start
        while wz_cur >= -417.5:
            xc_a = 523.15 + (wz_cur + 320.0) * 0.085
            flare = 3.5 * (min(1.0, max(0.0, (wz_cur - (-324.5)) / 6.9)) ** 2)
            ed = _exact_asph_edges(wz_cur)
            if ed is None:
                ed = (xc_a - 2.0, xc_a + 2.0)
            xw_a, xe_a = ed
            x_in_raw = (xe_a + 0.002) if is_east else (xw_a - 0.002)
            x_cf = (xc_a + (3.25 + flare)) if is_east else (xc_a - (3.25 + flare))
            if is_east:
                x_cf = max(x_cf, x_in_raw + 0.48)
            else:
                x_cf = min(x_cf, x_in_raw - 0.48)
            row_specs.append({
                "is_edge": False, "wz": round(wz_cur, 4), "zk": None,
                "x_keys": _mk_keys(x_in_raw, x_cf, wz_cur), "xc": xc_a,
            })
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

        raw_profs = []
        for spec in row_specs:
            wz = spec["wz"]
            zk = spec["zk"]
            xk = spec["x_keys"]

            def _kz(kn):
                return zk[kn] if zk is not None else wz

            # Skip any row whose corridor vertices would overlap exact live GM_ASPHALT
            _chk_pts = [(xk[k], _kz(k)) for k in ("p_in", "p_mid", "p_go", "p_cf_b", "p_cb", "p_sw")]
            if any(_pt_in_mat0_box(xq, zq, 0.0) for xq, zq in _chk_pts):
                continue

            y_rd = ts.surface_y(spec["xc"], wz, mode="road") - ts.anc_y
            z_in = _kz("p_in"); z_mid = _kz("p_mid"); z_go = _kz("p_go"); z_cf = _kz("p_cf_b")
            z_cb = _kz("p_cb"); z_sw = _kz("p_sw"); z_lw = _kz("p_lw")

            # Flush p_in at GM_ASPHALT edge (just above local FSB surface); ramp up smoothly across p_mid/p_go/curb
            y_pin_raw = max(
                y_rd + 0.006,
                ts.surface_y(xk["p_in"], z_in, mode="road") - ts.anc_y + 0.010,
                _local_mg_max(xk["p_in"], z_in, rx=0.10, rz=0.18) + 0.014,
            )
            y_mid_raw = max(y_pin_raw + 0.008, _local_mg_max(xk["p_mid"], z_mid, rx=0.25, rz=0.24) + 0.022)
            y_pgo_raw = max(y_mid_raw + 0.006, _local_mg_max(xk["p_go"], z_go, rx=0.25, rz=0.24) + 0.030)
            y_pcf_raw = max(y_pgo_raw, _local_mg_max(xk["p_cf_b"], z_cf, rx=0.20, rz=0.20) + 0.030)

            kb_pts = []
            for f_t in (0.0, 0.33, 0.66, 1.0):
                kb_pts.append((xk["p_cf_b"] + (xk["p_cb"] - xk["p_cf_b"]) * f_t,
                               z_cf + (z_cb - z_cf) * f_t))
                kb_pts.append((xk["p_cb"] + (xk["p_sw"] - xk["p_cb"]) * f_t,
                               z_cb + (z_sw - z_cb) * f_t))
            mg_kb = max(_mg_world(xx, zz) for xx, zz in kb_pts)
            y_kb = max(y_pcf_raw + 0.08, y_rd + 0.115, mg_kb + 0.032)
            y_sw = max(y_kb + 0.008, _mg_world(xk["p_sw"], z_sw) + 0.030)
            y_lwn = ts.surface_y(xk["p_lw"], z_lw, mode="hgt") - ts.anc_y + 0.028
            ok_lw = True
            for f_t in (0.25, 0.5, 0.75, 1.0):
                xq = xk["p_sw"] + (xk["p_lw"] - xk["p_sw"]) * f_t
                zq = z_sw + (z_lw - z_sw) * f_t
                if _pt_in_mat0_box(xq, zq, 0.03):
                    ok_lw = False
                    break
            raw_profs.append({
                "wz": wz, "wz_ref": wz, "zk": zk, "xk": xk, "y_rd": y_rd,
                "y_pin_raw": y_pin_raw, "y_mid_raw": y_mid_raw, "y_pgo_raw": y_pgo_raw, "y_pcf_raw": y_pcf_raw,
                "y_kb": y_kb, "y_sw": y_sw, "y_lwn": y_lwn, "ok_lw": ok_lw,
            })
        if not raw_profs:
            continue
        n_p = len(raw_profs)
        sv = np.array([-rp["wz_ref"] for rp in raw_profs], dtype=np.float64)
        # Light longitudinal smoothing for visual smoothness, then clamp every vertex >= raw local FSB surface
        for ykey in ("y_rd", "y_lwn"):
            arr_y = np.array([rp[ykey] for rp in raw_profs], dtype=np.float64)
            if n_p >= 5:
                ym = arr_y.copy()
                for kk in range(1, n_p - 1):
                    ym[kk] = float(np.median(arr_y[kk - 1:kk + 2]))
                inv = 0.5 / (1.8 * 1.8)
                ys_s = ym.copy()
                for kk in range(n_p):
                    dd = sv - sv[kk]
                    kp = np.abs(dd) <= 7.2
                    w = np.exp(-(dd[kp] * dd[kp]) * inv)
                    ys_s[kk] = float(np.dot(w, ym[kp]) / max(float(w.sum()), 1e-12))
                dsv = np.maximum(np.diff(sv), 1e-3)
                for _ in range(140):
                    d1 = np.diff(ys_s) / dsv
                    if len(d1) < 2:
                        break
                    d2 = 2.0 * (d1[1:] - d1[:-1]) / (dsv[1:] + dsv[:-1])
                    excess = d2 - np.clip(d2, -0.012, 0.012)
                    if float(np.max(np.abs(excess))) <= 1e-5:
                        break
                    a_s = dsv[1:]; b_s = dsv[:-1]
                    resp = -2.0 / (dsv[1:] + dsv[:-1]) * (1.0 / a_s + 1.0 / b_s)
                    ys_s[1:-1] += np.clip(-excess / resp * 0.55, -0.04, 0.04)
                for kk, rp in enumerate(raw_profs):
                    rp[ykey] = float(ys_s[kk])
            else:
                for kk, rp in enumerate(raw_profs):
                    rp[ykey] = float(arr_y[kk])
        # Derivations with per-vertex raw surface floor and monotonic road-to-curb ramp
        for rp in raw_profs:
            rp["y_pin"] = rp["y_pin_raw"]
            rp["y_mid"] = max(rp["y_mid_raw"], rp["y_pin"] + 0.006)
            rp["y_pgo"] = max(rp["y_pgo_raw"], rp["y_mid"] + 0.004)
            rp["y_pcf"] = max(rp["y_pcf_raw"], rp["y_pgo"])
            rp["y_kb"] = max(rp["y_kb"], rp["y_pcf"] + 0.075, rp["y_rd"] + 0.115)
            rp["y_sw"] = max(rp["y_sw"], rp["y_kb"] + 0.008)

        def _mkprof(rp):
            zk = rp["zk"]; xk = rp["xk"]; wz = rp["wz"]

            def _pt(kn, y_val):
                zkn = zk[kn] if zk is not None else wz
                return Vector((*lib.w2l_xy(ts, xk[kn], zkn), y_val))
            return {
                "wz": wz,
                "p_seal": _pt("p_seal", rp["y_pin"] + 0.004),
                "p_in": _pt("p_in", rp["y_pin"]),
                "p_mid": _pt("p_mid", rp["y_mid"]),
                "p_go": _pt("p_go", rp["y_pgo"]),
                "p_cf_b": _pt("p_cf_b", rp["y_pcf"]),
                "p_cf_t": _pt("p_cf_t", rp["y_kb"]),
                "p_cb": _pt("p_cb", rp["y_kb"]),
                "p_sw": _pt("p_sw", rp["y_sw"]),
                "p_lw": _pt("p_lw", rp["y_lwn"]),
                "ok_lw": rp["ok_lw"],
            }

        prev_prof = None
        for idx_r, rp in enumerate(raw_profs):
            cur_prof = _mkprof(rp)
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

                _strip("p_seal", "p_in", M_RESURF, 3.4, True)       # 3.5 cm authorized asphalt seam seal over FSB edge
                _strip("p_in", "p_mid", M_ROAD_FLARE, 3.4, True)    # Flush asphalt edge ramp
                _strip("p_mid", "p_go", M_ROAD_FLARE, 3.4, True)    # Asphalt widening apron up to gutter
                _strip("p_go", "p_cf_b", M_COBBLE, 0.9, False)      # Sealed 2-row granite sett gutter
                _strip("p_cf_b", "p_cf_t", M_BORD, 1.0, False)      # Clean BordsteinGranitDE curb face
                _strip("p_cf_t", "p_cb", M_BORD, 1.0, False)        # Clean BordsteinGranitDE curb top shelf
                _strip("p_cb", "p_sw", M_PAVE, 2.0, False)          # Continuous grey concrete-paver sidewalk
                if idx_r % 2 == 0:
                    cj = 0.5 * (cur_prof["p_cf_t"] + cur_prof["p_cb"])
                    ab.add_obox(Vector((cj.x, cj.y, 0.0)), u0, n0, -0.09, 0.09, -0.012, 0.012, cur_prof["p_go"].z, cur_prof["p_cf_t"].z + 0.002, M_COBBLE, uv=0.5)
                if prev_prof["ok_lw"] and cur_prof["ok_lw"] and cur_prof["wz"] >= -395.0:
                    _strip("p_sw", "p_lw", M_GRASS, 4.8, True)
            prev_prof = cur_prof

    # ==========================================================================
    # 1c. Explicit Authorized Radwegfurt Cycle Crossing + White Breitstrich Dashes
    #     + Bicycle Pictograms + Conforming Junction Throat Asphalt Resurfacing
    # ==========================================================================
    def _plane_y(wx, wz):
        return -0.00426423533 * wx - 0.00517819181 * wz + 214.082513

    def _patch_base_y(wx, wz):
        mg = ts.surface_y(wx, wz, mode="max_ground")
        return max(_plane_y(wx, wz) + 0.045, mg + 0.062)

    def _red_band_y(wx, wz):
        mg = ts.surface_y(wx, wz, mode="max_ground")
        return max(_plane_y(wx, wz) + 0.055, mg + 0.072)

    def _white_mark_y(wx, wz):
        mg = ts.surface_y(wx, wz, mode="max_ground")
        return max(_plane_y(wx, wz) + 0.065, mg + 0.082)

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
    xr0, xr1 = 504.2, 549.2
    # Conforming junction throat asphalt base (covers FSB broken pre-2023 kerb/pavement/grass patch)
    n_bx = 80
    n_bz = 12
    for ix_b in range(n_bx):
        xa = xr0 + (xr1 - xr0) * ix_b / n_bx
        xb = xr0 + (xr1 - xr0) * (ix_b + 1) / n_bx
        za, zb = _z_rad(xa), _z_rad(xb)
        for iz_b in range(n_bz):
            d0 = 4.4 + (-1.26 - 4.4) * (iz_b / n_bz)
            d1 = 4.4 + (-1.26 - 4.4) * ((iz_b + 1) / n_bz)
            _add_wquad((xa, za + d0), (xb, zb + d0), (xb, zb + d1), (xa, za + d1), _patch_base_y, M_RESURF, uv_s=3.2, smooth=True)
    # Laser-straight, unbroken 2.00 m red-asphalt Radwegfurt (deep brick-red marking material)
    n_rx = 90
    n_rz = 4
    for ix_r in range(n_rx):
        xa = xr0 + (xr1 - xr0) * ix_r / n_rx
        xb = xr0 + (xr1 - xr0) * (ix_r + 1) / n_rx
        za, zb = _z_rad(xa), _z_rad(xb)
        for iz_r in range(n_rz):
            o0 = 1.00 - 2.00 * (iz_r / n_rz)
            o1 = 1.00 - 2.00 * ((iz_r + 1) / n_rz)
            _add_wquad((xa, za + o0), (xb, zb + o0), (xb, zb + o1), (xa, za + o1), _red_band_y, M_CYC_RED, uv_s=2.5)
    # Thick white Breitstrich dashed border lines (0.52 x 0.24 m, pitch 1.04 m) on BOTH edges
    cur_x = 505.5
    while cur_x <= 548.8:
        zc_cur = _z_rad(cur_x)
        for sgn_b in (-1.0, 1.0):
            _add_wrect(
                cur_x - math.sin(ang_rad) * (sgn_b * 1.12),
                zc_cur + math.cos(ang_rad) * (sgn_b * 1.12),
                0.27, 0.12, ang_rad, _white_mark_y, M_MARK,
            )
        cur_x += 1.04
    # Foreground FEA carriageway white lane divider dashes south of Radwegfurt
    for lx_d in (510.2, 515.4, 520.6, 525.8, 531.0, 536.2, 541.4):
        _add_wrect(lx_d, _z_rad(lx_d) + 2.15, 0.92, 0.085, ang_rad, _white_mark_y, M_MARK)
    # Crisp white bicycle pictograms on the red cycle crossing
    for bx_i in (520.6, 528.2):
        _add_bike_pictogram(bx_i, _z_rad(bx_i), ang_rad, M_MARK, scale_r=1.08)

    # Continuous grey concrete-paver corner sidewalk apron along north edge of Radwegfurt on right foreground (step_50_shot_3.png bottom-right!)
    # Uses one smooth longitudinal height profile (Gaussian smoothed) so step <= 0.04 m, zero vertical jumps!
    apron_ys = []
    apron_xs = []
    for ix_sw in range(22):
        xm_s = 528.8 + (ix_sw + 0.5) * 0.88
        zn_s = _z_radweg_north_edge(xm_s) - 0.12
        if guard.clear_obox(xm_s, zn_s - 1.05, 0.92, 2.05, math.atan2(-0.092, 1.0), pad=0.16, steps=5):
            apron_xs.append(xm_s)
            apron_ys.append(max(ts.surface_y(xm_s, zn_s - 1.0, mode="max_ground"), ts.surface_y(xm_s, zn_s, mode="road")) - ts.anc_y)
    if len(apron_xs) >= 3:
        ay = np.array(apron_ys, dtype=np.float64)
        ax = np.array(apron_xs, dtype=np.float64)
        # Fit smooth quadratic to apron top elevation (monotonic gentle slope) -> tiny step/curvature
        coef_a = np.polyfit(ax - ax.mean(), ay, 1)
        ay_sm = np.polyval(coef_a, ax - ax.mean())
        for ix_sw in range(22):
            xa_s = 528.8 + ix_sw * 0.88
            xb_s = xa_s + 0.88
            xm_s = 0.5 * (xa_s + xb_s)
            zn_s = _z_radweg_north_edge(xm_s) - 0.12
            ang_s = math.atan2(-0.092, 1.0)
            if guard.clear_obox(xm_s, zn_s - 1.05, 0.92, 2.05, ang_s, pad=0.16, steps=5):
                us, ns = lib.yaw_world_to_frame(ang_s)
                ys_c = float(np.polyval(coef_a, xm_s - ax.mean()))
                cs_c = Vector((*lib.w2l_xy(ts, xm_s, zn_s - 1.05), 0.0))
                ab.add_obox(cs_c, us, ns, -0.47, 0.47, -1.02, 1.02, ys_c - 0.35, ys_c + 0.048, M_BORD, uv=1.8, face_mats={"+z": M_CORNER_PAVE})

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

    # Royal-Blue 'P4 Rundsporthalle' Parking Sign on Twin Silver Posts on Right Grass Corner (x_screen ~ 96% in step_50_shot_3!)
    p4_rx, p4_rz = 541.3, -325.8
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
    for lx, lz, side_x in [(521.6, -396.0, -1.0), (520.8, -422.0, -1.0), (611.5, -396.0, 1.0), (611.5, -424.0, 1.0)]:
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
