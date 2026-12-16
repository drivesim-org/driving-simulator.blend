#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Builder for Z2 GLB 3: bz_z2_altenritter_stadtpark_res.glb
Forensic 1:1 Google Street View models of:
  - Altenritter Str. #29b (AWO Quartier 4F Laubengang block, matched to west/step_27_shot_1.png):
      * 4F crisp white stucco over raised dark charcoal plinth, 3 cantilevered exterior
        walkways (Laubengaenge) with diagonal steel brackets, sloped translucent glass
        top-floor gallery canopy, concrete accessibility ramp with double galvanized handrails,
        3x4 deep 20 cm recessed gable window grid, south glass-railing balconies.
  - Altenritter Str. #29 (AWO Wood-Clad + White 4F Block, matched to west/step_42.png & step_44.png):
      * Crisp white ground floor & full-height white gable wing with red-heart 'AWO' logo,
        cantilevered 3-story warm walnut HPL wood-panel upper volume, two tall floor-to-roof
        glazed stairwell curtain bays, deep 20 cm recessed dark-framed THA7 windows, plus
        3F white sedum-roofed cube villa behind it.
  - Altenritter Str. #31-#35: linked 2F white/cream stucco pitched clay-tile houses with
      3D roof gutters/downspouts + flat-roof double garage (GarageDoorSteelDE).
  - Am Stadtpark Modern Flat-Roof Cube Villas (#26, #24, #22, #18): 3F white cubes, sedum
      green roofs, grey stair penthouses, glass corner balconies, GarageDoorSteelDE portals.
  - AWO-Kinderkrippe "Die Mukuefchen" & U-shaped 3F AWO-Altenzentrum (north of Altenritter Str.)
  - Altenbaunaer Str. #43-#47 northern residential houses opposite AquaPark/Stadtpark.
Strictly English/German (ZERO Cyrillic).
"""

import math
import os
import sys
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import z2_builder_lib as lib
import baunatal_core_fsb_utils as fsu

UP = lib.UP
ANCHOR_X, ANCHOR_Z = 610.0, -700.0
RADIUS = 435.0


def build_29b_awo_quartier(ab, mb, ts, guard, coll):
    M_WHITE = mb.get("STUCCO_WHITE")
    M_CHAR = mb.get("CHARCOAL_PANEL")
    M_GRAV_D = mb.get("ROOF_GRAVEL_DARK")
    M_THA7 = mb.get("THA7")
    M_SPAND = mb.get("SPANDREL")
    M_DARKF = mb.get("DARK_FRAME")
    M_GALV = mb.get("GALV_STEEL")
    M_CONC = mb.get("CONCRETE")
    M_GLASS = mb.get("GLASS_CLEAR")
    M_SIGNS = mb.get("SIGNS")

    cx, cz, L, W = 662.0, -677.8, 56.5, 13.0
    yaw = math.radians(13.2)
    assert guard.clear_obox(cx, cz, L + 1.0, W + 3.2, yaw, pad=0.35, steps=9), "#29b footprint hit asphalt!"
    u, n = lib.yaw_world_to_frame(yaw)
    z_min, _, z_avg = lib.min_ground_z_rect(ts, cx, cz, L, W, yaw)
    c = Vector((*lib.w2l_xy(ts, cx, cz), 0.0))

    H = 12.4
    # Raised dark charcoal ground plinth + crisp white 4F slab
    ab.add_obox(c, u, n, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, z_min - lib.SKIRT_DEPTH, z_avg + 0.55, M_CHAR, uv=3.0, skip_top=True)
    ab.add_obox(c, u, n, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, z_avg + 0.55, z_avg + H, M_WHITE, uv=4.0, skip_top=True)
    ab.add_parapet_roof(c, u, n, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, z_avg + H, M_GRAV_D, M_WHITE, M_GALV, 0.45, 0.35)

    def pt29(x, y, z):
        return c + u * x + n * y + UP * z

    walk_d = 1.65
    for fl in range(4):
        zf = z_avg + fl * 3.05
        ab.add_window_band(c - n * (W * 0.5), -u, -L * 0.46, L * 0.46, zf + 0.88, zf + 2.38, M_THA7, M_DARKF, M_GALV, win_w=1.45, gap=1.40, seed=401, floor_idx=fl, spandrel_mat=M_SPAND, depth=0.20)
        if fl >= 1:
            ab.add_obox(c, u, n, -L * 0.48, L * 0.48, -W * 0.5 - walk_d, -W * 0.5 + 0.05, zf - 0.14, zf + 0.10, M_WHITE, uv=3.0, skip_bottom=False)
            ab.add_obox(c, u, n, -L * 0.48, L * 0.48, -W * 0.5 - walk_d, -W * 0.5 - walk_d + 0.16, zf + 0.10, zf + 1.05, M_WHITE, uv=3.0)
            ab.add_obox(c, u, n, -L * 0.48, L * 0.48, -W * 0.5 - walk_d - 0.02, -W * 0.5 - walk_d + 0.18, zf + 1.05, zf + 1.12, M_GALV, uv=2.0)
            # Diagonal galvanized steel support struts under each gallery slab (exact match to west/step_27_shot_1.png!)
            for bx_s in range(-24, 26, 6):
                ab.add_cyl(pt29(bx_s, -W * 0.5 - 0.05, zf - 0.95), pt29(bx_s, -W * 0.5 - walk_d * 0.72, zf - 0.12), 0.032, 0.032, 6, M_GALV)

    # Sloped translucent polycarbonate/glass roof canopy over 4th-floor gallery (west/step_27_shot_1.png top!)
    z_pg_in = z_avg + H + 0.95
    z_pg_out = z_avg + H + 0.35
    ab.add_quad(
        pt29(L * 0.48, -W * 0.5 - walk_d - 0.15, z_pg_out),
        pt29(-L * 0.48, -W * 0.5 - walk_d - 0.15, z_pg_out),
        pt29(-L * 0.48, -W * 0.5 + 0.10, z_pg_in),
        pt29(L * 0.48, -W * 0.5 + 0.10, z_pg_in),
        [(0, 0), (12, 0), (12, 1), (0, 1)], M_GLASS,
    )
    for px in range(-26, 28, 3):
        ab.add_cyl(pt29(px, -W * 0.5 + 0.05, z_pg_in - 0.04), pt29(px, -W * 0.5 - walk_d - 0.12, z_pg_out - 0.04), 0.035, 0.035, 6, M_GALV)
        if px % 6 == 0:
            ab.add_cyl(pt29(px, -W * 0.5 - walk_d + 0.08, z_avg + 9.15 + 1.10), pt29(px, -W * 0.5 - walk_d + 0.08, z_pg_out), 0.035, 0.035, 6, M_GALV)

    # Concrete accessibility ramp + double galvanized handrails
    ab.add_obox(c, u, n, -L * 0.44, -L * 0.10, -W * 0.5 - 1.55, -W * 0.5 + 0.05, z_min - 1.0, z_avg + 0.44, M_CONC, uv=2.5)
    for rx in (-L * 0.44, -L * 0.27, -L * 0.10):
        ab.add_cyl(pt29(rx, -W * 0.5 - 1.48, z_avg + 0.42), pt29(rx, -W * 0.5 - 1.48, z_avg + 1.38), 0.035, 0.035, 6, M_GALV)
    ab.add_cyl(pt29(-L * 0.44, -W * 0.5 - 1.48, z_avg + 1.35), pt29(-L * 0.10, -W * 0.5 - 1.48, z_avg + 1.08), 0.035, 0.035, 6, M_GALV)
    ab.add_cyl(pt29(-L * 0.44, -W * 0.5 - 1.48, z_avg + 0.98), pt29(-L * 0.10, -W * 0.5 - 1.48, z_avg + 0.72), 0.028, 0.028, 6, M_GALV)

    # East & West 3x4 gable window grid (deep 20 cm reveals!)
    for fl in range(4):
        zf = z_avg + fl * 3.05
        ab.add_window_band(c - u * (L * 0.5), n, -W * 0.42, W * 0.42, zf + 0.88, zf + 2.28, M_THA7, M_DARKF, M_GALV, win_w=1.50, gap=1.75, seed=405, floor_idx=fl, depth=0.20)
        ab.add_window_band(c + u * (L * 0.5), -n, -W * 0.42, W * 0.42, zf + 0.88, zf + 2.28, M_THA7, M_DARKF, M_GALV, win_w=1.50, gap=1.75, seed=406, floor_idx=fl, depth=0.20)

    # South balconies
    for fl in range(4):
        zf = z_avg + fl * 3.05
        ab.add_window_band(c + n * (W * 0.5), u, -L * 0.46, L * 0.46, zf + 0.48, zf + 2.42, M_THA7, M_DARKF, M_GALV, win_w=1.80, gap=1.65, seed=408, floor_idx=fl, kind="balcony", depth=0.20)
        if fl >= 1:
            for bx in (-20.0, -10.0, 0.0, 10.0, 20.0):
                ab.add_obox(c + u * bx, u, n, -2.6, 2.6, W * 0.5 - 0.05, W * 0.5 + 1.45, zf - 0.10, zf + 0.10, M_WHITE, uv=2.0, skip_bottom=False)
                ab.add_obox(c + u * bx, u, n, -2.6, 2.6, W * 0.5 + 1.38, W * 0.5 + 1.44, zf + 0.10, zf + 1.05, M_GLASS, uv=2.0)
                ab.add_obox(c + u * bx, u, n, -2.6, 2.6, W * 0.5 + 1.36, W * 0.5 + 1.46, zf + 1.05, zf + 1.11, M_GALV, uv=2.0)

    ab.add_sign_quad(
        pt29(-L * 0.5 - 0.04, -W * 0.45, z_avg + 1.4), pt29(-L * 0.5 - 0.04, -W * 0.15, z_avg + 1.4),
        pt29(-L * 0.5 - 0.04, -W * 0.15, z_avg + 2.3), pt29(-L * 0.5 - 0.04, -W * 0.45, z_avg + 2.3),
        "awo_quartier", M_SIGNS,
    )
    lib.add_collision(coll, "z2_altenritter_29b_awo", "building", cx, cz, L, W + walk_d, yaw, ts.anc_y + z_avg, H + 0.45)


def build_29_awo_wood_block_and_east_villa(ab, mb, ts, guard, coll):
    """
    Altenritter Strasse #29 (AWO warm walnut HPL wood-panel + white 4F apartment building,
    matched 1:1 to Google Street View west/step_42.png & step_44.png!) + rear cube villa!
    """
    M_WHITE = mb.get("STUCCO_WHITE")
    M_WOOD = mb.get("AWO_WOOD")
    M_CHAR = mb.get("CHARCOAL_PANEL")
    M_SEDUM = mb.get("ROOF_SEDUM")
    M_GRAV_D = mb.get("ROOF_GRAVEL_DARK")
    M_THA7 = mb.get("THA7")
    M_SPAND = mb.get("SPANDREL")
    M_GARAGE = mb.get("GARAGE")
    M_DARKF = mb.get("DARK_FRAME")
    M_GALV = mb.get("GALV_STEEL")
    M_GLASS = mb.get("GLASS_CLEAR")
    M_SIGNS = mb.get("SIGNS")

    cx, cz, L, W, H = 740.2, -655.2, 26.8, 17.5, 12.6
    yaw = math.radians(14.0)
    assert guard.clear_obox(cx, cz, L, W, yaw, pad=0.35), "#29 AWO hits asphalt!"
    u, n = lib.yaw_world_to_frame(yaw)
    z_min, _, z_avg = lib.min_ground_z_rect(ts, cx, cz, L, W, yaw)
    c = Vector((*lib.w2l_xy(ts, cx, cz), 0.0))

    # Dark plinth + crisp white 4F main block
    ab.add_obox(c, u, n, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, z_min - lib.SKIRT_DEPTH, z_avg + 0.50, M_CHAR, uv=3.0, skip_top=True)
    ab.add_obox(c, u, n, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, z_avg + 0.50, z_avg + H, M_WHITE, uv=4.0, skip_top=True)
    # Projecting warm walnut-brown HPL wood-clad upper 3 stories (2F-4F) on central/front bay (west/step_42.png & step_44.png!)
    ab.add_obox(c, u, n, -6.2, 7.2, -W * 0.5 - 0.42, -W * 0.5 + 1.0, z_avg + 3.25, z_avg + H + 0.15, M_WOOD, uv=3.2, skip_bottom=False, skip_top=True)
    ab.add_parapet_roof(c, u, n, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, z_avg + H, M_SEDUM, M_WHITE, M_GALV, 0.44, 0.34)

    def pt_a(x, y, z):
        return c + u * x + n * y + UP * z

    # Red-heart 'AWO' facade logo on upper north-east white stucco wall (west/step_42.png top-left!)
    ab.add_sign_quad(
        pt_a(L * 0.5 - 1.2, -W * 0.5 - 0.04, z_avg + 9.2), pt_a(L * 0.5 - 4.8, -W * 0.5 - 0.04, z_avg + 9.2),
        pt_a(L * 0.5 - 4.8, -W * 0.5 - 0.04, z_avg + 11.6), pt_a(L * 0.5 - 1.2, -W * 0.5 - 0.04, z_avg + 11.6),
        "awo_logo", M_SIGNS,
    )
    # Full-height vertical glazed stairwell curtain slots inside the wood-clad bay (west/step_42.png!)
    ab.add_ribbon_window(c - n * (W * 0.5 + 0.42), -u, -5.2, -1.8, z_avg + 3.45, z_avg + 12.1, M_THA7, M_DARKF, M_SPAND, mullion_step=1.6, seed=412, floor_idx=2, spandrel_h=0.45, depth=0.20)
    for fl in range(4):
        zf = z_avg + 0.45 + fl * 3.0
        z0w, z1w = zf + 0.55, zf + 2.35
        if fl == 0:
            ab.add_window_band(c - n * (W * 0.5), -u, -L * 0.44, L * 0.44, z_min - 1.6, z1w, M_THA7, M_DARKF, M_GALV, win_w=1.65, gap=1.45, seed=413, floor_idx=0, depth=0.20)
        else:
            ab.add_window_band(c - n * (W * 0.5 + 0.42), -u, -1.0, 6.2, z0w, z1w, M_THA7, M_DARKF, M_GALV, win_w=1.75, gap=1.40, seed=414, floor_idx=fl, depth=0.20)
            ab.add_window_band(c - n * (W * 0.5), -u, -L * 0.44, -6.8, z0w, z1w, M_THA7, M_DARKF, M_GALV, win_w=1.65, gap=1.35, seed=415, floor_idx=fl, depth=0.20)
        ab.add_window_band(c + n * (W * 0.5), u, -L * 0.44, L * 0.44, z0w, z1w, M_THA7, M_DARKF, M_GALV, win_w=1.75, gap=1.40, seed=416, floor_idx=fl, kind="balcony", depth=0.20)
        ab.add_window_band(c - u * (L * 0.5), n, -W * 0.40, W * 0.40, z0w, z1w, M_THA7, M_DARKF, M_GALV, win_w=1.65, gap=1.45, seed=417, floor_idx=fl, depth=0.20)
        ab.add_window_band(c + u * (L * 0.5), -n, -W * 0.40, W * 0.40, z0w, z1w, M_THA7, M_DARKF, M_GALV, win_w=1.65, gap=1.45, seed=418, floor_idx=fl, depth=0.20)
    lib.add_collision(coll, "z2_altenritter_29_awo_wood", "building", cx, cz, L, W + 0.8, yaw, ts.anc_y + z_avg, H + 0.45)

    # Modern 3F White Sedum-Roofed Cube Villa south of #29 (734.2, -635.5)
    vx, vz, vL, vW, vH = 734.2, -635.5, 13.8, 9.2, 9.6
    if guard.clear_obox(vx, vz, vL, vW, 0.0, pad=0.30):
        u0, n0 = lib.yaw_world_to_frame(0.0)
        z_mv, _, z_av = lib.min_ground_z_rect(ts, vx, vz, vL, vW, 0.0)
        cv = Vector((*lib.w2l_xy(ts, vx, vz), 0.0))
        ab.add_obox(cv, u0, n0, -vL * 0.5, vL * 0.5, -vW * 0.5, vW * 0.5, z_mv - lib.SKIRT_DEPTH, z_av + 0.50, M_CHAR, uv=3.0, skip_top=True)
        ab.add_obox(cv, u0, n0, -vL * 0.5, vL * 0.5, -vW * 0.5, vW * 0.5, z_av + 0.50, z_av + vH, M_WHITE, uv=3.8, skip_top=True)
        ab.add_parapet_roof(cv, u0, n0, -vL * 0.5, vL * 0.5, -vW * 0.5, vW * 0.5, z_av + vH, M_SEDUM, M_WHITE, M_GALV, 0.42, 0.32)
        for fl in range(3):
            zf = z_av + 0.50 + fl * 3.0
            z0v, z1v = ((z_mv - 1.6) if fl == 0 else (zf + 0.55)), zf + 2.35
            ab.add_window_band(cv + n0 * (vW * 0.5), u0, -vL * 0.42, vL * 0.42, z0v, z1v, M_THA7, M_DARKF, M_GALV, win_w=1.7, gap=1.3, seed=419, floor_idx=fl, depth=0.20)
            ab.add_window_band(cv - n0 * (vW * 0.5), -u0, -vL * 0.42, vL * 0.42, z0v, z1v, M_THA7, M_DARKF, M_GALV, win_w=1.7, gap=1.3, seed=424, floor_idx=fl, depth=0.20)
        lib.add_collision(coll, "z2_am_stadtpark_east_villa", "building", vx, vz, vL, vW, 0.0, ts.anc_y + z_av, vH + 0.42)


def build_31_35_and_garages(ab, mb, ts, guard, coll):
    M_WHITE = mb.get("STUCCO_WHITE")
    M_CREAM = mb.get("STUCCO_CREAM")
    M_CLAY = mb.get("ROOF_CLAY")
    M_GRAV_D = mb.get("ROOF_GRAVEL_DARK")
    M_THA7 = mb.get("THA7")
    M_SPAND = mb.get("SPANDREL")
    M_GARAGE = mb.get("GARAGE")
    M_DARKF = mb.get("DARK_FRAME")
    M_GALV = mb.get("GALV_STEEL")

    houses = [
        ("z2_altenritter_31", 597.5, -686.5, 11.2, 12.0, 5.8, 9.4, M_WHITE, 420),
        ("z2_altenritter_33", 600.8, -675.0, 11.5, 11.0, 5.6, 9.0, M_CREAM, 421),
        ("z2_altenritter_35", 603.2, -665.2, 11.6, 10.2, 5.8, 9.2, M_WHITE, 422),
    ]
    yaw = math.radians(-2.0)
    u, n = lib.yaw_world_to_frame(yaw)
    for hid, hx, hz, L, W, he, hr, wall_m, sd in houses:
        assert guard.clear_obox(hx, hz, L, W, yaw, pad=0.25), f"{hid} hits asphalt!"
        z_min, _, z_avg = lib.min_ground_z_rect(ts, hx, hz, L, W, yaw)
        c = Vector((*lib.w2l_xy(ts, hx, hz), 0.0))
        ab.add_obox(c, u, n, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, z_min - lib.SKIRT_DEPTH, z_avg + he, wall_m, uv=3.5, skip_top=True)
        ab.add_gable_roof(c, u, n, L * 0.5, W * 0.5, z_avg + he, z_avg + hr, M_CLAY, wall_m, M_DARKF, z_ground=z_avg - 0.1, mat_gutter=M_GALV)
        for fl, z0, z1 in ((0, z_avg + 0.95, z_avg + 2.35), (1, z_avg + 3.65, z_avg + 5.05)):
            ab.add_window_band(c - n * (W * 0.5), -u, -L * 0.42, L * 0.42, z0, z1, M_THA7, M_DARKF, M_GALV, win_w=1.35, gap=1.15, seed=sd, floor_idx=fl, spandrel_mat=M_SPAND, depth=0.20)
            ab.add_window_band(c + n * (W * 0.5), u, -L * 0.42, L * 0.42, z0, z1, M_THA7, M_DARKF, M_GALV, win_w=1.35, gap=1.15, seed=sd + 10, floor_idx=fl, depth=0.20)
            ab.add_window_band(c + u * (L * 0.5), -n, -W * 0.36, W * 0.36, z0, z1, M_THA7, M_DARKF, M_GALV, win_w=1.30, gap=1.15, seed=sd + 20, floor_idx=fl, depth=0.20)
            ab.add_window_band(c - u * (L * 0.5), n, -W * 0.36, W * 0.36, z0, z1, M_THA7, M_DARKF, M_GALV, win_w=1.30, gap=1.15, seed=sd + 30, floor_idx=fl, depth=0.20)
        lib.add_collision(coll, hid, "building", hx, hz, L, W, yaw, ts.anc_y + z_avg, hr)

    gx, gz, gL, gW = 609.8, -673.2, 6.2, 6.6
    if guard.clear_obox(gx, gz, gL, gW, yaw, pad=0.25):
        z_mg, _, z_ag = lib.min_ground_z_rect(ts, gx, gz, gL, gW, yaw)
        cg = Vector((*lib.w2l_xy(ts, gx, gz), 0.0))
        ab.add_obox(cg, u, n, -gL * 0.5, gL * 0.5, -gW * 0.5, gW * 0.5, z_mg - 1.5, z_ag + 2.85, M_WHITE, uv=3.0, skip_top=True)
        ab.add_parapet_roof(cg, u, n, -gL * 0.5, gL * 0.5, -gW * 0.5, gW * 0.5, z_ag + 2.85, M_GRAV_D, M_WHITE, M_GALV, 0.25, 0.22)

        def pt_g(x, y, z):
            return cg + u * x + n * y + UP * z

        for dy0, dy1 in ((-2.85, -0.35), (0.35, 2.85)):
            ab.add_quad(
                pt_g(gL * 0.5 + 0.04, dy1, z_mg - 1.6), pt_g(gL * 0.5 + 0.04, dy0, z_mg - 1.6),
                pt_g(gL * 0.5 + 0.04, dy0, z_ag + 2.30), pt_g(gL * 0.5 + 0.04, dy1, z_ag + 2.30),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_GARAGE,
            )
        lib.add_collision(coll, "z2_altenritter_33_garage", "garage", gx, gz, gL, gW, yaw, ts.anc_y + z_ag, 3.1)


def build_stadtpark_cube_villas(ab, mb, ts, guard, coll):
    M_WHITE = mb.get("STUCCO_WHITE")
    M_LGREY = mb.get("STUCCO_LIGHTGREY")
    M_CHAR = mb.get("CHARCOAL_PANEL")
    M_SEDUM = mb.get("ROOF_SEDUM")
    M_GRAV_D = mb.get("ROOF_GRAVEL_DARK")
    M_THA7 = mb.get("THA7")
    M_GARAGE = mb.get("GARAGE")
    M_DARKF = mb.get("DARK_FRAME")
    M_GALV = mb.get("GALV_STEEL")
    M_GLASS = mb.get("GLASS_CLEAR")

    villas = [
        ("z2_am_stadtpark_26", 609.2, -641.6, 24.5, 14.8, 0.0, 9.8, 440),
        ("z2_am_stadtpark_24", 618.4, -619.0, 16.8, 16.8, 0.0, 9.8, 441),
        ("z2_am_stadtpark_22", 658.2, -614.2, 18.0, 18.0, math.radians(10.0), 10.2, 442),
        ("z2_am_stadtpark_18", 688.8, -632.8, 18.0, 15.8, math.radians(14.0), 10.0, 443),
    ]
    for vid, vx, vz, L, W, yaw, H, sd in villas:
        assert guard.clear_obox(vx, vz, L, W, yaw, pad=0.25), f"{vid} hits asphalt!"
        u, n = lib.yaw_world_to_frame(yaw)
        z_min, _, z_avg = lib.min_ground_z_rect(ts, vx, vz, L, W, yaw)
        c = Vector((*lib.w2l_xy(ts, vx, vz), 0.0))

        ab.add_obox(c, u, n, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, z_min - lib.SKIRT_DEPTH, z_avg + 0.55, M_CHAR, uv=3.0, skip_top=True)
        ab.add_obox(c, u, n, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, z_avg + 0.55, z_avg + H, M_WHITE, uv=3.8, skip_top=True)
        ab.add_parapet_roof(c, u, n, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, z_avg + H, M_SEDUM, M_WHITE, M_GALV, 0.45, 0.34)
        ab.add_obox(c + u * (-2.0) + n * (-1.5), u, n, -2.2, 2.2, -2.0, 2.0, z_avg + H, z_avg + H + 1.65, M_LGREY, uv=2.5, face_mats={"+z": M_GRAV_D})

        for fl in range(3):
            zf = z_avg + 0.55 + fl * 3.05
            z0, z1 = ((z_min - 1.6) if fl == 0 else (zf + 0.55)), zf + 2.45
            ab.add_window_band(c + n * (W * 0.5), u, -L * 0.44, L * 0.44, z0, z1, M_THA7, M_DARKF, M_GALV, win_w=1.85, gap=1.35, seed=sd, floor_idx=fl, depth=0.20)
            ab.add_window_band(c - n * (W * 0.5), -u, -L * 0.44, L * 0.44, z0, z1, M_THA7, M_DARKF, M_GALV, win_w=1.85, gap=1.35, seed=sd + 5, floor_idx=fl, depth=0.20)
            ab.add_window_band(c + u * (L * 0.5), -n, -W * 0.42, W * 0.42, z0, z1, M_THA7, M_DARKF, M_GALV, win_w=1.75, gap=1.35, seed=sd + 10, floor_idx=fl, depth=0.20)
            ab.add_window_band(c - u * (L * 0.5), n, -W * 0.42, W * 0.42, z0, z1, M_THA7, M_DARKF, M_GALV, win_w=1.75, gap=1.35, seed=sd + 15, floor_idx=fl, depth=0.20)
            if fl >= 1:
                ab.add_obox(c, u, n, -L * 0.34, L * 0.08, W * 0.5 - 0.05, W * 0.5 + 1.55, zf - 0.08, zf + 0.12, M_WHITE, uv=2.5, skip_bottom=False)
                ab.add_obox(c, u, n, -L * 0.34, L * 0.08, W * 0.5 + 1.48, W * 0.5 + 1.54, zf + 0.12, zf + 1.05, M_GLASS, uv=2.0)
                ab.add_obox(c, u, n, -L * 0.34, L * 0.08, W * 0.5 + 1.46, W * 0.5 + 1.56, zf + 1.05, zf + 1.11, M_DARKF, uv=2.0)

        def pt_v(x, y, z):
            return c + u * x + n * y + UP * z

        ab.add_quad(
            pt_v(2.6, -W * 0.5 - 0.04, z_min - 1.6), pt_v(-2.2, -W * 0.5 - 0.04, z_min - 1.6),
            pt_v(-2.2, -W * 0.5 - 0.04, z_avg + 2.30), pt_v(2.6, -W * 0.5 - 0.04, z_avg + 2.30),
            [(0, 0), (1, 0), (1, 1), (0, 1)], M_GARAGE,
        )
        lib.add_collision(coll, vid, "building", vx, vz, L, W, yaw, ts.anc_y + z_avg, H + 1.65)


def build_awo_north_and_nw_houses(ab, mb, ts, guard, coll):
    M_WHITE = mb.get("STUCCO_WHITE")
    M_CREAM = mb.get("STUCCO_CREAM")
    M_LGREY = mb.get("STUCCO_LIGHTGREY")
    M_SEDUM = mb.get("ROOF_SEDUM")
    M_GRAV_D = mb.get("ROOF_GRAVEL_DARK")
    M_CLAY = mb.get("ROOF_CLAY")
    M_SLATE = mb.get("ROOF_SLATE")
    M_THA7 = mb.get("THA7")
    M_DARKF = mb.get("DARK_FRAME")
    M_GALV = mb.get("GALV_STEEL")

    u0, n0 = lib.yaw_world_to_frame(0.0)

    # 1. AWO-Kinderkrippe "Die Mukuefchen"
    for wid, wx, wz, L, W, H, rmat, sd in [
        ("z2_awo_kinderkrippe_w", 518.5, -815.0, 29.0, 9.0, 4.9, M_SEDUM, 460),
        ("z2_awo_kinderkrippe_c", 544.0, -816.2, 22.0, 6.6, 4.5, M_SEDUM, 461),
    ]:
        z_min, _, z_avg = lib.min_ground_z_rect(ts, wx, wz, L, W, 0.0)
        c = Vector((*lib.w2l_xy(ts, wx, wz), 0.0))
        ab.add_obox(c, u0, n0, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, z_min - 4.4, z_avg + H, M_LGREY, uv=3.5, skip_top=True)
        ab.add_parapet_roof(c, u0, n0, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, z_avg + H, rmat, M_LGREY, M_GALV, 0.35, 0.28)
        ab.add_window_band(c + n0 * (W * 0.5), u0, -L * 0.44, L * 0.44, z_avg + 0.85, z_avg + 3.10, M_THA7, M_DARKF, M_GALV, win_w=1.8, gap=1.0, seed=sd, depth=0.20)
        lib.add_collision(coll, wid, "building", wx, wz, L, W, 0.0, ts.anc_y + z_avg, H + 0.35)

    # 2. AWO-Altenzentrum Baunatal (U-shaped 3F complex)
    awo_wings = [
        ("z2_awo_altenzentrum_n", 584.5, -815.8, 57.0, 7.4, 9.6, 465),
        ("z2_awo_altenzentrum_mid", 580.0, -799.8, 46.5, 14.5, 10.2, 466),
        ("z2_awo_altenzentrum_w", 564.5, -780.0, 15.8, 25.5, 10.2, 467),
        ("z2_awo_altenzentrum_e", 595.5, -780.0, 15.8, 25.5, 10.2, 468),
    ]
    for wid, wx, wz, L, W, H, sd in awo_wings:
        z_min, _, z_avg = lib.min_ground_z_rect(ts, wx, wz, L, W, 0.0)
        c = Vector((*lib.w2l_xy(ts, wx, wz), 0.0))
        ab.add_obox(c, u0, n0, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, z_min - lib.SKIRT_DEPTH, z_avg + H, M_WHITE, uv=4.0, skip_top=True)
        ab.add_parapet_roof(c, u0, n0, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, z_avg + H, M_GRAV_D, M_LGREY, M_GALV, 0.42, 0.34)
        for fl in range(3):
            zf = z_avg + 0.55 + fl * 3.05
            ab.add_window_band(c + n0 * (W * 0.5), u0, -L * 0.44, L * 0.44, zf + 0.5, zf + 2.1, M_THA7, M_DARKF, M_GALV, win_w=1.6, gap=1.3, seed=sd, floor_idx=fl, depth=0.20)
            ab.add_window_band(c - u0 * (L * 0.5), n0, -W * 0.42, W * 0.42, zf + 0.5, zf + 2.1, M_THA7, M_DARKF, M_GALV, win_w=1.6, gap=1.3, seed=sd + 10, floor_idx=fl, depth=0.20)
            ab.add_window_band(c + u0 * (L * 0.5), -n0, -W * 0.42, W * 0.42, zf + 0.5, zf + 2.1, M_THA7, M_DARKF, M_GALV, win_w=1.6, gap=1.3, seed=sd + 20, floor_idx=fl, depth=0.20)
        lib.add_collision(coll, wid, "building", wx, wz, L, W, 0.0, ts.anc_y + z_avg, H + 0.42)

    # 3. Northern Altenbaunaer Str. #43-#47 residential houses opposite AquaPark/Stadtpark (x=201..248)
    for hid, hx, hz, L, W, he, hr, wm, rm, sd in [
        ("z2_altenbaunaer_43", 216.0, -795.2, 10.6, 10.6, 5.8, 9.2, M_CREAM, M_CLAY, 480),
        ("z2_altenbaunaer_45", 234.5, -793.0, 12.8, 10.6, 6.0, 9.5, M_WHITE, M_CLAY, 481),
        ("z2_altenbaunaer_43a", 209.5, -811.5, 11.4, 10.2, 5.6, 8.9, M_WHITE, M_SLATE, 482),
        ("z2_altenbaunaer_47", 243.5, -813.5, 8.2, 8.6, 5.2, 8.2, M_CREAM, M_CLAY, 483),
    ]:
        if not guard.clear_obox(hx, hz, L, W, 0.0, pad=0.30):
            continue
        z_min, _, z_avg = lib.min_ground_z_rect(ts, hx, hz, L, W, 0.0)
        c = Vector((*lib.w2l_xy(ts, hx, hz), 0.0))
        ab.add_obox(c, u0, n0, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, z_min - lib.SKIRT_DEPTH, z_avg + he, wm, uv=3.5, skip_top=True)
        ab.add_gable_roof(c, u0, n0, L * 0.5, W * 0.5, z_avg + he, z_avg + hr, rm, wm, M_DARKF, z_ground=z_avg - 0.1, mat_gutter=M_GALV)
        for fl, z0, z1 in ((0, z_avg + 0.9, z_avg + 2.3), (1, z_avg + 3.6, z_avg + 5.0)):
            ab.add_window_band(c + n0 * (W * 0.5), u0, -L * 0.40, L * 0.40, z0, z1, M_THA7, M_DARKF, M_GALV, win_w=1.35, gap=1.1, seed=sd, floor_idx=fl, depth=0.20)
            ab.add_window_band(c - n0 * (W * 0.5), -u0, -L * 0.40, L * 0.40, z0, z1, M_THA7, M_DARKF, M_GALV, win_w=1.35, gap=1.1, seed=sd + 5, floor_idx=fl, depth=0.20)
        lib.add_collision(coll, hid, "building", hx, hz, L, W, 0.0, ts.anc_y + z_avg, hr)


def main():
    lib.reset_scene()
    ts = fsu.FSBSurfaceSampler(lib.TILES, ANCHOR_X, ANCHOR_Z, roi=(195.0, 765.0, -830.0, -595.0), cell_size=5.0)
    guard = lib.AsphaltGuard()
    ab = lib.ArchBuilder()
    mb = lib.MaterialBank()
    collisions = []

    build_29b_awo_quartier(ab, mb, ts, guard, collisions)
    build_29_awo_wood_block_and_east_villa(ab, mb, ts, guard, collisions)
    build_31_35_and_garages(ab, mb, ts, guard, collisions)
    build_stadtpark_cube_villas(ab, mb, ts, guard, collisions)
    build_awo_north_and_nw_houses(ab, mb, ts, guard, collisions)

    meta = lib.export_z2_glb("bz_z2_altenritter_stadtpark_res", ab, mb.mats, ANCHOR_X, ANCHOR_Z, RADIUS, collisions=collisions)
    print(f"GLB 3 complete: {meta['size_mib']} MiB, {len(collisions)} collision boxes")


if __name__ == "__main__":
    main()
