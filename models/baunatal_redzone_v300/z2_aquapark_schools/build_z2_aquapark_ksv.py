#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Builder for Z2 GLB 1: bz_z2_aquapark_ksv_riegel.glb
Forensic 1:1 Google Street View & 3D Aerial models of:
  - AquaPark Baunatal (Altenritter Str. 43):
      * West 1F wing with 5 circular 3D-ringed aquatic porthole logos & corrugated fascia
      * Circular Radial Dome with standing-seam conical roof, 12 3D radial ribs, NW skylight
        cutout, diagonal ridge vent, AND curved 1F northern crescent wrap-around wing
      * 3F white entrance block + normal-mapped crimson-red bubble NW tower + overhanging
        canopy with blue 'AquaPark BAUNATAL' fascia sign + concrete steps/ADA ramp/handrails
      * Stepped 1.5F terracotta-brick north gallery bar + Main & East pool halls with twin
        giant vaulted translucent barrel skylights + SE raised skylight bay
      * Slide tower + interlocking orange & yellow spiral waterslides (Wasserrutschen) with
        steel support collars, pyramid pavilion, turquoise kidney outdoor pool, wooden sun
        decks, and beach-volleyball sand court
  - Schwimmbad Kletterwand service wing (with GarageDoorSteelDE)
  - Max-Riegel-Halle (Altenritter Str. 39, matched 1:1 to Street View west/step_12.png):
      * 2F main sports hall with dark charcoal-anthracite upper fascia above bright-framed
        multi-pane clerestory curtain wall (THA7WindowAtlasDE + SpandrelPanelDE)
      * Projecting 1F exposed-concrete & dark-framed glass entrance foyer with wide mid-grey
        horizontal canopy overhang + tall white west stair/foyer tower
  - KSV Baunatal Sportwelt (Altenritter Str. 37, matched 1:1 to Street View west/step_18.png):
      * 2F white stucco fitness block with mid-grey band, projecting 1F floor-to-ceiling
        silver-framed glass entrance vestibule & canopy, glazed connector to Max-Riegel-Halle,
        and south gym wing.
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
ANCHOR_X, ANCHOR_Z = 420.0, -670.0
RADIUS = 215.0


def _add_rooftop_hvac_assembly(ab, c_base, u, n, z_roof, L, W, H, mat_galv, mat_alum, mat_dark, n_fans=2, duct_len=0.0, duct_dir_y=1.0):
    """Builds a realistic 3D galvanized rooftop AHU/HVAC unit with dark intake louvers, fan shrouds & ductwork."""
    # Dark steel mounting skid rails
    for sy in (-W * 0.40, W * 0.40):
        ab.add_obox(c_base + n * sy, u, n, -L * 0.48, L * 0.48, -0.07, 0.07, z_roof, z_roof + 0.14, mat_dark, uv=1.0)
    # Main galvanized sheet-metal AHU cabinet + dark louver side panels
    zb = z_roof + 0.14
    zt = zb + H
    ab.add_obox(c_base, u, n, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, zb, zt, mat_galv, uv=2.0, skip_bottom=False, face_mats={"+z": mat_alum})
    ab.add_obox(c_base, u, n, -L * 0.38, L * 0.38, -W * 0.5 - 0.02, W * 0.5 + 0.02, zb + H * 0.18, zb + H * 0.80, mat_dark, uv=1.0)
    # Top circular exhaust fan shrouds
    if n_fans > 0:
        r_fan = min(W * 0.32, (L / max(1, n_fans)) * 0.30)
        for fi in range(n_fans):
            fx = -L * 0.5 + (fi + 0.5) * (L / n_fans)
            pf = c_base + u * fx
            ab.add_cyl(pf + UP * zt, pf + UP * (zt + 0.24), r_fan, r_fan * 1.04, 10, mat_galv, cap_top=False)
            ab.add_cyl(pf + UP * zt, pf + UP * (zt + 0.20), r_fan * 0.82, r_fan * 0.82, 10, mat_dark, cap_top=True)
    # Optional rectangular galvanized supply/return duct run on steel support legs
    if duct_len > 0.5:
        dw = min(0.85, W * 0.42)
        dh = min(0.68, H * 0.55)
        y_s = (W * 0.5) * duct_dir_y
        y_e = y_s + duct_len * duct_dir_y
        ym0, ym1 = min(y_s, y_e), max(y_s, y_e)
        ab.add_obox(c_base, u, n, -dw * 0.5, dw * 0.5, ym0, ym1, zb + 0.22, zb + 0.22 + dh, mat_galv, uv=2.0, skip_bottom=False)
        n_legs = max(1, int(round(duct_len / 2.6)))
        for li in range(1, n_legs + 1):
            yl = y_s + (duct_len * li / (n_legs + 0.3)) * duct_dir_y
            ab.add_obox(c_base + n * yl, u, n, -dw * 0.55, dw * 0.55, -0.05, 0.05, z_roof, zb + 0.22, mat_dark, uv=1.0)


def _add_flat_multipanel_skylight(ab, c, u, n, half_len, half_w, z_base, rise, mat_glass, mat_frame, n_cols=8, n_rows=2):
    """Wide low-sloped multi-panel architectural glass skylight grid (AquaPark Central Main Pool Hall!)."""
    def pt(x, y, z):
        return c + u * x + n * y + UP * z

    # Perimeter curb upstand
    z_eave = z_base + 0.30
    z_ridge = z_eave + rise
    ab.add_obox(c, u, n, -half_len, half_len, -half_w, half_w, z_base - 0.08, z_eave, mat_frame, uv=2.5, skip_top=True)

    # Dual low-pitched glazed slopes (+n and -n) + gable ends
    ab.add_quad(
        pt(-half_len, half_w, z_eave), pt(half_len, half_w, z_eave),
        pt(half_len, 0.0, z_ridge), pt(-half_len, 0.0, z_ridge),
        [(0.0, 0.0), (half_len / 1.8, 0.0), (half_len / 1.8, 1.0), (0.0, 1.0)], mat_glass,
    )
    ab.add_quad(
        pt(half_len, -half_w, z_eave), pt(-half_len, -half_w, z_eave),
        pt(-half_len, 0.0, z_ridge), pt(half_len, 0.0, z_ridge),
        [(0.0, 0.0), (half_len / 1.8, 0.0), (half_len / 1.8, 1.0), (0.0, 1.0)], mat_glass,
    )
    ab.add_tri(pt(half_len, half_w, z_eave), pt(half_len, -half_w, z_eave), pt(half_len, 0.0, z_ridge), [(0, 0), (1, 0), (0.5, 0.4)], mat_frame)
    ab.add_tri(pt(-half_len, -half_w, z_eave), pt(-half_len, half_w, z_eave), pt(-half_len, 0.0, z_ridge), [(0, 0), (1, 0), (0.5, 0.4)], mat_frame)

    # Crisp 3D aluminum rafter & purlin grid
    ab.add_cyl(pt(-half_len, 0.0, z_ridge + 0.04), pt(half_len, 0.0, z_ridge + 0.04), 0.075, 0.075, 6, mat_frame, cap_top=False, cap_bot=False)
    for ci in range(n_cols + 1):
        rx = -half_len + (2.0 * half_len) * ci / max(1, n_cols)
        ab.add_cyl(pt(rx, half_w, z_eave + 0.03), pt(rx, 0.0, z_ridge + 0.04), 0.055, 0.055, 6, mat_frame, cap_top=False, cap_bot=False)
        ab.add_cyl(pt(rx, -half_w, z_eave + 0.03), pt(rx, 0.0, z_ridge + 0.04), 0.055, 0.055, 6, mat_frame, cap_top=False, cap_bot=False)
    for ri in range(1, n_rows):
        tf = ri / float(n_rows)
        py = half_w * (1.0 - tf)
        pz = z_eave + rise * tf + 0.03
        ab.add_cyl(pt(-half_len, py, pz), pt(half_len, py, pz), 0.042, 0.042, 6, mat_frame, cap_top=False, cap_bot=False)
        ab.add_cyl(pt(-half_len, -py, pz), pt(half_len, -py, pz), 0.042, 0.042, 6, mat_frame, cap_top=False, cap_bot=False)


def build_aquapark(ab, mb, ts, coll):
    M_WHITE = mb.get("STUCCO_WHITE")
    M_CREAM = mb.get("STUCCO_CREAM")
    M_LGREY = mb.get("STUCCO_LIGHTGREY")
    M_TERRA = mb.get("STUCCO_TERRACOTTA")
    M_CHAR = mb.get("CHARCOAL_PANEL")
    M_RED_BUB = mb.get("AQUAPARK_RED_BUBBLE")
    M_MURAL_W = mb.get("AQUAPARK_MURAL_W")
    M_SKY = mb.get("AQUAPARK_SKYLIGHT")
    M_DOME_SLATE = mb.get("AQUAPARK_DOME_SLATE")
    M_BITUMEN = mb.get("ROOF_BITUMEN")
    M_POOL = mb.get("POOL_WATER")
    M_SLIDE_O = mb.get("SLIDE_ORANGE")
    M_SLIDE_Y = mb.get("SLIDE_YELLOW")
    M_SEAM_D = mb.get("ROOF_SEAM_DARK")
    M_DOME_ANTH = mb.get("ROOF_DOME_ANTHRACITE")
    M_GRAV_D = mb.get("ROOF_GRAVEL_DARK")
    M_GRAV_L = mb.get("ROOF_GRAVEL_LIGHT")
    M_THA7 = mb.get("THA7")
    M_SPAND = mb.get("SPANDREL")
    M_DARKF = mb.get("DARK_FRAME")
    M_ALUM = mb.get("ALUM_FRAME")
    M_GALV = mb.get("GALV_STEEL")
    M_CONC = mb.get("CONCRETE")
    M_PAVE = mb.get("PAVERS_BEIGE")
    M_POOL_TAN = mb.get("PAVERS_POOL_TAN")
    M_GRASS = mb.get("GRASS")
    M_TIMBER = mb.get("TIMBER_WARM")
    M_SAND = mb.get("SAND_COURT")
    M_SIGNS = mb.get("SIGNS")
    M_WHITE_SOL = M_WHITE

    yaw_aq = math.radians(-1.4)
    u_aq, n_aq = lib.yaw_world_to_frame(yaw_aq)
    u0, n0 = lib.yaw_world_to_frame(0.0)

    # 1. West Utility Kiosk (x=249..253, z=-707..-703)
    kx, kz = 251.1, -705.0
    z_min, _, z_avg = lib.min_ground_z_rect(ts, kx, kz, 4.6, 4.6, 0.0)
    ck = Vector((*lib.w2l_xy(ts, kx, kz), 0.0))
    ab.add_obox(ck, u0, n0, -2.3, 2.3, -2.3, 2.3, z_min - 1.5, z_avg + 3.2, M_LGREY, uv=3.0, skip_top=True)
    ab.add_parapet_roof(ck, u0, n0, -2.3, 2.3, -2.3, 2.3, z_avg + 3.2, M_GRAV_D, M_LGREY, M_GALV, 0.25, 0.22)
    lib.add_collision(coll, "z2_aquapark_west_kiosk", "building", kx, kz, 4.6, 4.6, 0.0, ts.anc_y + z_avg, 3.45)

    # 2. West 1F Flat-Roof Wing with 5 Circular Aquatic Porthole Logos (x=282..335, z=-715..-703)
    wx, wz, L, W, H = 308.5, -709.0, 53.0, 11.4, 4.85
    z_min, _, z_avg = lib.min_ground_z_rect(ts, wx, wz, L, W, yaw_aq)
    cw = Vector((*lib.w2l_xy(ts, wx, wz), 0.0))
    ab.add_obox(cw, u_aq, n_aq, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, z_min - lib.SKIRT_DEPTH, z_avg + H, M_WHITE, uv=4.0, skip_top=True)

    def pt_w(x, y, z):
        return cw + u_aq * x + n_aq * y + UP * z

    ab.add_quad(
        pt_w(L * 0.5, -W * 0.5 - 0.03, z_avg - 0.35),
        pt_w(-L * 0.5, -W * 0.5 - 0.03, z_avg - 0.35),
        pt_w(-L * 0.5, -W * 0.5 - 0.03, z_avg + H + 0.35),
        pt_w(L * 0.5, -W * 0.5 - 0.03, z_avg + H + 0.35),
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        M_MURAL_W,
    )
    # 3D projecting corrugated top cornice & 5 circular aluminum porthole relief rings on north face!
    ab.add_obox(cw, u_aq, n_aq, -L * 0.505, L * 0.505, -W * 0.5 - 0.16, -W * 0.5 + 0.02, z_avg + H - 0.32, z_avg + H + 0.38, M_ALUM, uv=2.5, skip_bottom=False)
    for i in range(5):
        u_norm = (104.0 + i * 204.0) / 1024.0
        px_loc = L * 0.5 - u_norm * L
        p_ring = pt_w(px_loc, -W * 0.5 - 0.05, z_avg + 1.85)
        ab.add_cyl(p_ring, p_ring - n_aq * 0.06, 1.24, 1.24, 16, M_ALUM, cap_top=False, cap_bot=False)

    ab.add_ribbon_window(
        cw + n_aq * (W * 0.5), u_aq, -L * 0.44, L * 0.44, z_avg + 1.15, z_avg + 3.45,
        M_THA7, M_DARKF, M_SPAND, mullion_step=2.1, seed=101, floor_idx=0, spandrel_h=0.45, depth=0.20,
    )
    ab.add_parapet_roof(cw, u_aq, n_aq, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, z_avg + H, M_GRAV_D, M_LGREY, M_GALV, 0.42, 0.35)
    # Rooftop skylight hatches visible in step_305_shot_1 bottom-right!
    for sx in (-18.0, -6.0, 6.0, 18.0):
        ab.add_obox(cw + u_aq * sx, u_aq, n_aq, -1.8, 1.8, -1.4, 1.4, z_avg + H, z_avg + H + 0.48, M_LGREY, uv=1.5, face_mats={"+z": M_SKY})
    lib.add_collision(coll, "z2_aquapark_west_wing", "building", wx, wz, L, W, yaw_aq, ts.anc_y + z_avg, H + 0.42)

    # Narrow 1F connector between West Wing and 3F Entrance Block
    cx_c, cz_c = 336.5, -708.5
    z_min, _, z_avg = lib.min_ground_z_rect(ts, cx_c, cz_c, 7.0, 8.2, yaw_aq)
    cc = Vector((*lib.w2l_xy(ts, cx_c, cz_c), 0.0))
    ab.add_obox(cc, u_aq, n_aq, -3.5, 3.5, -4.1, 4.1, z_min - lib.SKIRT_DEPTH, z_avg + 4.4, M_WHITE, uv=3.5, skip_top=True)
    ab.add_parapet_roof(cc, u_aq, n_aq, -3.5, 3.5, -4.1, 4.1, z_avg + 4.4, M_GRAV_D, M_LGREY, M_GALV, 0.35, 0.30)

    # 3. Circular Radial Dome (Sauna / Erlebnisbad, center (298.0, -644.0), r=25.0m)
    #    + Weathered Slate-Grey / Blue-Grey Standing-Seam Conical Metal Roof (subtle fine radial ribs)
    #    + Slim Skylight Ridge Spine + Smooth Sloped NE/NW Clerestory Sector Wings
    #    + White Curved Lower Annex Crescent Wall with Dark Recessed Porthole / Strip Windows
    dx, dz = 298.0, -644.0
    z_min_d, _, z_avg_d = lib.min_ground_z_rect(ts, dx, dz, 50.0, 50.0, 0.0)
    cd = Vector((*lib.w2l_xy(ts, dx, dz), 0.0))
    r_drum = 24.4
    r_roof = 25.8
    h_drum = 5.6
    h_apex = 11.9
    segs = 36
    z0_d = z_min_d - lib.SKIRT_DEPTH
    z_eave = z_avg_d + h_drum
    z_top = z_avg_d + h_apex

    ab.add_cyl(cd + UP * z0_d, cd + UP * (z_avg_d + 3.15), r_drum, r_drum, segs, M_WHITE, cap_top=False, cap_bot=False, uv_scale=4.0)
    ab.add_cyl(cd + UP * (z_avg_d + 3.15), cd + UP * (z_avg_d + 4.95), r_drum - 0.22, r_drum - 0.22, segs, M_THA7, cap_top=False, cap_bot=False, uv_scale=2.2)
    ab.add_cyl(cd + UP * (z_avg_d + 4.95), cd + UP * z_eave, r_drum + 0.14, r_drum + 0.14, segs, M_WHITE, cap_top=False, cap_bot=False, uv_scale=3.0)
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        pm = cd + Vector((math.cos(a) * (r_drum - 0.02), math.sin(a) * (r_drum - 0.02), 0.0))
        ab.add_cyl(pm + UP * (z_avg_d + 3.10), pm + UP * (z_avg_d + 5.02), 0.075, 0.075, 6, M_ALUM, cap_top=False, cap_bot=False)
        # Crisp dark recessed porthole / vertical window strip around drum
        if i % 2 == 0:
            am = 2.0 * math.pi * (i + 0.5) / segs
            nm_p = Vector((math.cos(am), math.sin(am), 0.0))
            pm_w = cd + nm_p * (r_drum - 0.18)
            ab.add_cyl(pm_w + UP * (z_avg_d + 4.05), pm_w + nm_p * 0.06 + UP * (z_avg_d + 4.05), 0.52, 0.52, 10, M_ALUM, cap_top=False, cap_bot=False)
            ab.add_cyl(pm_w + nm_p * 0.07 + UP * (z_avg_d + 4.05), pm_w + nm_p * 0.10 + UP * (z_avg_d + 4.05), 0.40, 0.40, 10, M_DARKF, cap_top=True, cap_bot=False)

    apex_pt = cd + UP * z_top
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        p0 = cd + Vector((math.cos(a0) * r_roof, math.sin(a0) * r_roof, z_eave))
        p1 = cd + Vector((math.cos(a1) * r_roof, math.sin(a1) * r_roof, z_eave))
        ab.add_tri(p0, p1, apex_pt, [(0.0, 0.0), (1.8, 0.0), (0.9, 4.8)], M_DOME_SLATE)
        pi0 = cd + Vector((math.cos(a0) * r_drum, math.sin(a0) * r_drum, z_eave - 0.04))
        pi1 = cd + Vector((math.cos(a1) * r_drum, math.sin(a1) * r_drum, z_eave - 0.04))
        ab.add_quad(p1, p0, pi0, pi1, [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE)
        # Subtle fine radial standing-seam ribs along the weathered slate conical roof
        r_rib = 0.040 if (i % 3 == 0) else 0.024
        mat_rib = M_ALUM if (i % 9 != 3) else M_LGREY
        ab.add_cyl(p0 + UP * 0.04, apex_pt + UP * 0.05, r_rib, r_rib * 0.85, 5, mat_rib, cap_top=False, cap_bot=False)

    # Slim Continuous Sloped White & Glazed Architectural Ridge Skylight Spine across the Slate Conical Dome
    u_rd, n_rd = lib.yaw_world_to_frame(math.radians(46.0))
    hw_sp = 0.72
    for sgn_sp in (-1.0, 1.0):
        p_in_c = cd + u_rd * (sgn_sp * 1.6)
        p_out_c = cd + u_rd * (sgn_sp * 24.6)
        z_in_b, z_in_t = z_top - 0.25, z_top + 1.05
        z_out_b, z_out_t = z_eave - 0.08, z_eave + 0.65
        for sy_s, n_vec_s in ((hw_sp, n_rd), (-hw_sp, -n_rd)):
            q0 = p_in_c + n_rd * sy_s + UP * z_in_b
            q1 = p_out_c + n_rd * sy_s + UP * z_out_b
            q2 = p_out_c + n_rd * sy_s + UP * z_out_t
            q3 = p_in_c + n_rd * sy_s + UP * z_in_t
            if (sgn_sp > 0 and sy_s > 0) or (sgn_sp < 0 and sy_s < 0):
                ab.add_quad(q1, q0, q3, q2, [(0, 0), (4, 0), (4, 1), (0, 1)], M_WHITE)
            else:
                ab.add_quad(q0, q1, q2, q3, [(0, 0), (4, 0), (4, 1), (0, 1)], M_WHITE)
        z_in_pk, z_out_pk = z_in_t + 0.34, z_out_t + 0.28
        if sgn_sp > 0:
            ab.add_quad(
                p_in_c + n_rd * hw_sp + UP * z_in_t, p_out_c + n_rd * hw_sp + UP * z_out_t,
                p_out_c + UP * z_out_pk, p_in_c + UP * z_in_pk,
                [(0, 0), (5, 0), (5, 1), (0, 1)], M_SKY,
            )
            ab.add_quad(
                p_out_c - n_rd * hw_sp + UP * z_out_t, p_in_c - n_rd * hw_sp + UP * z_in_t,
                p_in_c + UP * z_in_pk, p_out_c + UP * z_out_pk,
                [(0, 0), (5, 0), (5, 1), (0, 1)], M_SKY,
            )
            ab.add_quad(
                p_out_c + n_rd * hw_sp + UP * z_out_b, p_out_c - n_rd * hw_sp + UP * z_out_b,
                p_out_c - n_rd * hw_sp + UP * z_out_t, p_out_c + n_rd * hw_sp + UP * z_out_t,
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE,
            )
        else:
            ab.add_quad(
                p_out_c + n_rd * hw_sp + UP * z_out_t, p_in_c + n_rd * hw_sp + UP * z_in_t,
                p_in_c + UP * z_in_pk, p_out_c + UP * z_out_pk,
                [(0, 0), (5, 0), (5, 1), (0, 1)], M_SKY,
            )
            ab.add_quad(
                p_in_c - n_rd * hw_sp + UP * z_in_t, p_out_c - n_rd * hw_sp + UP * z_out_t,
                p_out_c + UP * z_out_pk, p_in_c + UP * z_in_pk,
                [(0, 0), (5, 0), (5, 1), (0, 1)], M_SKY,
            )
            ab.add_quad(
                p_out_c - n_rd * hw_sp + UP * z_out_b, p_out_c + n_rd * hw_sp + UP * z_out_b,
                p_out_c + n_rd * hw_sp + UP * z_out_t, p_out_c - n_rd * hw_sp + UP * z_out_t,
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE,
            )
        ab.add_cyl(p_in_c + UP * (z_in_pk + 0.03), p_out_c + UP * (z_out_pk + 0.03), 0.065, 0.055, 6, M_ALUM)

    # Smooth Sloped NE & NW Clerestory Sector Wings (slate conical standing-seam roof wedges + white cheeks)
    for yaw_w_deg, hw_ne, dh_in, dh_out in ((-46.0, 2.4, 1.05, 0.95), (146.0, 2.8, 1.20, 1.15)):
        u_ne, n_ne = lib.yaw_world_to_frame(math.radians(yaw_w_deg))
        p_ne_in = cd + u_ne * 2.0
        p_ne_out = cd + u_ne * 25.0
        ab.add_quad(
            p_ne_in + n_ne * hw_ne + UP * (z_top + dh_in), p_ne_out + n_ne * hw_ne + UP * (z_eave + dh_out),
            p_ne_out - n_ne * hw_ne + UP * (z_eave + dh_out), p_ne_in - n_ne * hw_ne + UP * (z_top + dh_in),
            [(0, 0), (4, 0), (4, 1), (0, 1)], M_DOME_SLATE,
        )
        ab.add_quad(
            p_ne_out + n_ne * hw_ne + UP * (z_eave - 0.2), p_ne_in + n_ne * hw_ne + UP * (z_top - 0.3),
            p_ne_in + n_ne * hw_ne + UP * (z_top + dh_in), p_ne_out + n_ne * hw_ne + UP * (z_eave + dh_out),
            [(0, 0), (4, 0), (4, 1), (0, 1)], M_WHITE,
        )
        ab.add_quad(
            p_ne_in - n_ne * hw_ne + UP * (z_top - 0.3), p_ne_out - n_ne * hw_ne + UP * (z_eave - 0.2),
            p_ne_out - n_ne * hw_ne + UP * (z_eave + dh_out), p_ne_in - n_ne * hw_ne + UP * (z_top + dh_in),
            [(0, 0), (4, 0), (4, 1), (0, 1)], M_WHITE,
        )
        ab.add_quad(
            p_ne_out + n_ne * hw_ne + UP * (z_eave - 0.2), p_ne_out + n_ne * hw_ne + UP * (z_eave + dh_out),
            p_ne_out - n_ne * hw_ne + UP * (z_eave + dh_out), p_ne_out - n_ne * hw_ne + UP * (z_eave - 0.2),
            [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE,
        )
    ab.add_cyl(cd + UP * (z_top - 0.3), cd + UP * (z_top + 1.45), 1.45, 1.15, 12, M_WHITE, cap_top=True)
    ab.add_cyl(cd + UP * (z_top + 1.42), cd + UP * (z_top + 1.76), 1.28, 0.26, 12, M_SKY, cap_top=True)

    # Curved 1F White Architectural Crescent Wrap-Around Annex Wall with projecting white cornice, slate roof & dark recessed porthole/strip windows
    n_arc = 16
    r_c_in, r_c_out = 23.6, 31.6
    r_c_corn = r_c_out + 0.20
    zc_top = z_avg_d + 4.45
    for k in range(n_arc):
        a0 = math.radians(52.0 + k * (116.0 / n_arc))
        a1 = math.radians(52.0 + (k + 1) * (116.0 / n_arc))
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        pi0 = cd + Vector((c0 * r_c_in, s0 * r_c_in, 0.0))
        po0 = cd + Vector((c0 * r_c_out, s0 * r_c_out, 0.0))
        po1 = cd + Vector((c1 * r_c_out, s1 * r_c_out, 0.0))
        pi1 = cd + Vector((c1 * r_c_in, s1 * r_c_in, 0.0))
        pc_out0 = cd + Vector((c0 * r_c_corn, s0 * r_c_corn, 0.0))
        pc_out1 = cd + Vector((c1 * r_c_corn, s1 * r_c_corn, 0.0))
        # Outer curved white stucco annex wall + projecting crisp white cornice fascia + slate roof
        ab.add_quad(po0 + UP * z0_d, po1 + UP * z0_d, po1 + UP * zc_top, po0 + UP * zc_top, [(0, 0), (1.2, 0), (1.2, 1.4), (0, 1.4)], M_WHITE, smooth=True)
        ab.add_quad(pc_out0 + UP * (zc_top - 0.06), pc_out1 + UP * (zc_top - 0.06), pc_out1 + UP * (zc_top + 0.38), pc_out0 + UP * (zc_top + 0.38), [(0, 0), (1.2, 0), (1.2, 0.25), (0, 0.25)], M_WHITE, smooth=True)
        ab.add_quad(po0 + UP * zc_top, po1 + UP * zc_top, pi1 + UP * zc_top, pi0 + UP * zc_top, [(0, 0), (1, 0), (1, 1), (0, 1)], M_DOME_SLATE)
        pco0 = cd + Vector((c0 * (r_c_out - 0.32), s0 * (r_c_out - 0.32), zc_top + 0.38))
        pco1 = cd + Vector((c1 * (r_c_out - 0.32), s1 * (r_c_out - 0.32), zc_top + 0.38))
        ab.add_quad(pc_out0 + UP * (zc_top + 0.38), pc_out1 + UP * (zc_top + 0.38), pco1, pco0, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], M_WHITE)
        # Dark recessed strip windows + aluminum frames along white curved annex wall
        am = 0.5 * (a0 + a1)
        nm_c = Vector((math.cos(am), math.sin(am), 0.0))
        um_c = Vector((-math.sin(am), math.cos(am), 0.0))
        pw_c = cd + nm_c * (r_c_out + 0.03)
        if k % 2 == 0:
            ab.add_quad(
                pw_c - um_c * 0.78 + UP * (z_avg_d + 1.15), pw_c + um_c * 0.78 + UP * (z_avg_d + 1.15),
                pw_c + um_c * 0.78 + UP * (z_avg_d + 2.95), pw_c - um_c * 0.78 + UP * (z_avg_d + 2.95),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_THA7,
            )
            # Warm timber vertical fin mullion + aluminum sill
            ab.add_obox(pw_c + nm_c * 0.03, um_c, nm_c, -0.04, 0.04, -0.04, 0.04, z_avg_d + 1.12, z_avg_d + 2.98, M_ALUM, uv=0.5)
            ab.add_obox(pw_c + nm_c * 0.02, um_c, nm_c, -0.85, 0.85, -0.05, 0.05, z_avg_d + 1.06, z_avg_d + 1.14, M_ALUM, uv=0.5)
        else:
            # Recessed dark porthole window
            ab.add_cyl(pw_c, pw_c + nm_c * 0.04, 0.62, 0.62, 12, M_DARKF, cap_top=True, cap_bot=False)
            ab.add_cyl(pw_c + nm_c * 0.045, pw_c + nm_c * 0.06, 0.48, 0.48, 12, M_THA7, cap_top=True, cap_bot=False)
        if k == 0:
            ab.add_quad(pi0 + UP * z0_d, po0 + UP * z0_d, po0 + UP * (zc_top + 0.38), pi0 + UP * (zc_top + 0.38), [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE)
        if k == n_arc - 1:
            ab.add_quad(po1 + UP * z0_d, pi1 + UP * z0_d, pi1 + UP * (zc_top + 0.38), po1 + UP * (zc_top + 0.38), [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE)
        if k in (2, 6, 10, 13):
            pm = (pi0 + po0 + pi1 + po1) * 0.25
            ab.add_obox(pm, u0, n0, -0.80, 0.80, -0.80, 0.80, zc_top, zc_top + 0.42, M_WHITE, uv=1.0, face_mats={"+z": M_SKY})

    lib.add_collision(coll, "z2_aquapark_radial_dome", "building", dx, dz, 52.0, 52.0, 0.0, ts.anc_y + z_avg_d, h_apex + 1.4)

    # 4. 3F Warm Cream/White Central Entrance Block + Crimson-Red Bubble NW Tower + Canopy & Ramps
    ex, ez, eL, eW, eH = 349.0, -706.5, 21.6, 16.0, 10.3
    z_min_e, _, z_avg_e = lib.min_ground_z_rect(ts, ex, ez, eL, eW, yaw_aq)
    ce = Vector((*lib.w2l_xy(ts, ex, ez), 0.0))
    ab.add_obox(ce, u_aq, n_aq, -eL * 0.5, eL * 0.5, -eW * 0.5, eW * 0.5, z_min_e - lib.SKIRT_DEPTH, z_avg_e + 3.85, M_TERRA, uv=3.4, skip_top=True)
    ab.add_obox(ce, u_aq, n_aq, -eL * 0.5, eL * 0.5, -eW * 0.5, eW * 0.5, z_avg_e + 3.85, z_avg_e + eH, M_CREAM, uv=4.0, skip_top=True)
    ab.add_parapet_roof(ce, u_aq, n_aq, -eL * 0.5, eL * 0.5, -eW * 0.5, eW * 0.5, z_avg_e + eH, M_GRAV_D, M_CREAM, M_GALV, 0.45, 0.35)
    for fl, zf0, zf1 in ((1, z_avg_e + 4.75, z_avg_e + 6.45), (2, z_avg_e + 7.55, z_avg_e + 9.25)):
        ab.add_window_band(ce - n_aq * (eW * 0.5), -u_aq, -eL * 0.40, eL * 0.22, zf0, zf1, M_THA7, M_DARKF, M_GALV, win_w=1.8, gap=1.1, seed=112, floor_idx=fl, kind="office", spandrel_mat=M_SPAND, depth=0.20)
        ab.add_window_band(ce - u_aq * (eL * 0.5), n_aq, -eW * 0.36, eW * 0.36, zf0, zf1, M_THA7, M_DARKF, M_GALV, win_w=1.7, gap=1.1, seed=113, floor_idx=fl, kind="office", spandrel_mat=M_SPAND, depth=0.20)
    ab.add_ribbon_window(ce - n_aq * (eW * 0.5), -u_aq, -eL * 0.44, eL * 0.20, z_min_e - 1.6, z_avg_e + 3.45, M_THA7, M_DARKF, M_SPAND, mullion_step=1.7, seed=114, floor_idx=0, spandrel_h=0.30, depth=0.20)
    lib.add_collision(coll, "z2_aquapark_entrance_block", "building", ex, ez, eL, eW, yaw_aq, ts.anc_y + z_avg_e, eH + 0.45)
    # Crimson-red NW corner tower box (comp 31 / 336.5,-708.5) and projecting entrance stair/ramp canopy apron
    lib.add_collision(coll, "z2_aquapark_nw_red_tower", "building", 342.2, -714.8, 8.3, 8.3, yaw_aq, ts.anc_y + z_avg_e, 11.98)
    lib.add_collision(coll, "z2_aquapark_entrance_stair_canopy", "structure", 346.5, -718.0, 18.0, 7.4, yaw_aq, ts.anc_y + z_min_e, 4.20)

    # ICONIC Crimson-Red Bubble-Dimpled NW Corner Tower!
    tx, tz, tL, tW, tH = 342.2, -714.8, 6.3, 6.3, 11.6
    ct = Vector((*lib.w2l_xy(ts, tx, tz), 0.0))
    ab.add_obox(ct, u_aq, n_aq, -tL * 0.5, tL * 0.5, -tW * 0.5, tW * 0.5, z_min_e - lib.SKIRT_DEPTH, z_avg_e + tH, M_RED_BUB, uv=3.1, skip_top=True)
    ab.add_parapet_roof(ct, u_aq, n_aq, -tL * 0.5, tL * 0.5, -tW * 0.5, tW * 0.5, z_avg_e + tH, M_GRAV_D, M_RED_BUB, M_GALV, 0.38, 0.28)
    # Corner polish: crisp galvanized vertical corner guard pilasters + dark aluminum horizontal trims on street-facing NW corners
    for _cx_s, _cy_s in ((-tL * 0.5 + 0.08, -tW * 0.5 + 0.08), (-tL * 0.5 + 0.08, tW * 0.5 - 0.08), (tL * 0.5 - 0.08, -tW * 0.5 + 0.08)):
        ab.add_obox(ct + u_aq * _cx_s + n_aq * _cy_s, u_aq, n_aq, -0.11, 0.11, -0.11, 0.11, z_avg_e + 0.15, z_avg_e + tH - 0.05, M_GALV, uv=1.5)
    for _zl_b in (z_avg_e + 3.85, z_avg_e + 7.40):
        ab.add_obox(ct, u_aq, n_aq, -tL * 0.5 - 0.03, tL * 0.5 + 0.03, -tW * 0.5 - 0.03, tW * 0.5 + 0.03, _zl_b - 0.08, _zl_b + 0.08, M_ALUM, uv=2.0, skip_top=False, skip_bottom=False)
    lib.add_collision(coll, "z2_aquapark_red_tower", "building", tx, tz, tL, tW, yaw_aq, ts.anc_y + z_avg_e, tH + 0.38)

    # Projecting 'AquaPark Baunatal' Entrance Canopy + Concrete Steps & ADA Ramp
    can_c = ce + u_aq * 3.8 - n_aq * (eW * 0.5 + 2.4)
    ab.add_obox(can_c, u_aq, n_aq, -8.6, 8.6, -2.6, 2.6, z_avg_e + 3.55, z_avg_e + 4.38, M_LGREY, uv=2.5, skip_bottom=False, face_mats={"+z": M_GRAV_D, "-z": M_WHITE})

    def pt_can(x, y, z):
        return can_c + u_aq * x + n_aq * y + UP * z

    ab.add_sign_quad(
        pt_can(4.6, -2.64, z_avg_e + 3.60), pt_can(-4.6, -2.64, z_avg_e + 3.60),
        pt_can(-4.6, -2.64, z_avg_e + 4.34), pt_can(4.6, -2.64, z_avg_e + 4.34),
        "aquapark_fascia", M_SIGNS,
    )
    for sx in (-7.2, 0.0, 7.2):
        pcol = can_c + u_aq * sx - n_aq * 2.0
        ab.add_cyl(pcol + UP * (z_avg_e - 0.5), pcol + UP * (z_avg_e + 3.58), 0.14, 0.14, 8, M_DARKF)
    for step_i in range(4):
        z_s = z_avg_e + 0.44 - step_i * 0.15
        y_f = -2.6 - step_i * 0.42
        ab.add_obox(can_c, u_aq, n_aq, -6.5, 4.0, y_f - 0.42, 2.4, z_min_e - 1.0, z_s, M_CONC, uv=2.5)
    # Double handrails on stairs & ADA ramp with intermediate baluster pickets
    for rx_s in (-6.3, 3.9):
        ab.add_cyl(pt_can(rx_s, -2.6, z_avg_e + 0.44), pt_can(rx_s, -2.6, z_avg_e + 1.38), 0.035, 0.035, 6, M_GALV)
        ab.add_cyl(pt_can(rx_s, -4.2, z_avg_e - 0.05), pt_can(rx_s, -4.2, z_avg_e + 0.90), 0.035, 0.035, 6, M_GALV)
        ab.add_cyl(pt_can(rx_s, -2.6, z_avg_e + 1.35), pt_can(rx_s, -4.2, z_avg_e + 0.88), 0.032, 0.032, 6, M_GALV)
        for _bf in (0.33, 0.67):
            _yb = -2.6 + (-4.2 + 2.6) * _bf
            _zb_b = z_avg_e + 0.40 * (1.0 - _bf) + 0.02 * _bf
            _zt_b = z_avg_e + 1.35 * (1.0 - _bf) + 0.88 * _bf
            ab.add_cyl(pt_can(rx_s, _yb, _zb_b), pt_can(rx_s, _yb, _zt_b), 0.020, 0.020, 6, M_GALV)
    ab.add_obox(can_c, u_aq, n_aq, 4.0, 10.6, -4.1, -2.5, z_min_e - 1.0, z_avg_e + 0.26, M_CONC, uv=2.5)
    for ry_r in (-4.05, -2.55):
        ab.add_cyl(pt_can(4.1, ry_r, z_avg_e + 0.26), pt_can(4.1, ry_r, z_avg_e + 1.22), 0.035, 0.035, 6, M_GALV)
        ab.add_cyl(pt_can(10.5, ry_r, z_avg_e - 0.10), pt_can(10.5, ry_r, z_avg_e + 0.88), 0.035, 0.035, 6, M_GALV)
        ab.add_cyl(pt_can(4.1, ry_r, z_avg_e + 1.20), pt_can(10.5, ry_r, z_avg_e + 0.86), 0.032, 0.032, 6, M_GALV)

    # 5. Stepped 1.5F Warm Architectural Clinker/Terracotta North Gallery Wing + Main & East Pool Halls (matched 1:1 to step_305_shot_1!)
    # 5a. Lower North Front Bar facing Altenritter Strasse parking (x=360..421, z=-713..-701, H=5.5m)
    nfx, nfz, nfL, nfW, nfH = 390.5, -707.2, 61.0, 11.8, 5.5
    z_min_nf, _, z_avg_nf = lib.min_ground_z_rect(ts, nfx, nfz, nfL, nfW, yaw_aq)
    cnf = Vector((*lib.w2l_xy(ts, nfx, nfz), 0.0))
    ab.add_obox(cnf, u_aq, n_aq, -nfL * 0.5, nfL * 0.5, -nfW * 0.5, nfW * 0.5, z_min_nf - lib.SKIRT_DEPTH, z_avg_nf + 3.45, M_TERRA, uv=3.2, skip_top=True)
    ab.add_obox(cnf, u_aq, n_aq, -nfL * 0.5, nfL * 0.5, -nfW * 0.5, nfW * 0.5, z_avg_nf + 3.45, z_avg_nf + nfH, M_CREAM, uv=3.5, skip_top=True)
    ab.add_parapet_roof(cnf, u_aq, n_aq, -nfL * 0.5, nfL * 0.5, -nfW * 0.5, nfW * 0.5, z_avg_nf + nfH, M_BITUMEN, M_CREAM, M_ALUM, 0.36, 0.30)
    ab.add_ribbon_window(cnf - n_aq * (nfW * 0.5), -u_aq, -nfL * 0.46, nfL * 0.46, z_avg_nf + 3.55, z_avg_nf + 5.05, M_THA7, M_DARKF, M_SPAND, mullion_step=1.85, seed=118, floor_idx=1, spandrel_h=0.18, depth=0.20)
    ab.add_ribbon_window(cnf - n_aq * (nfW * 0.5), -u_aq, -nfL * 0.42, nfL * 0.42, z_min_nf - 1.6, z_avg_nf + 2.95, M_THA7, M_DARKF, M_SPAND, mullion_step=2.40, seed=119, floor_idx=0, spandrel_h=0.28, depth=0.20)
    # Rooftop HVAC equipment, ventilation louvers & intake vents along North Gallery roof
    _add_rooftop_hvac_assembly(ab, cnf + u_aq * (-18.0) + n_aq * (3.2), u_aq, n_aq, z_avg_nf + nfH, 5.2, 2.0, 1.05, M_GALV, M_ALUM, M_DARKF, n_fans=2, duct_len=4.0, duct_dir_y=1.0)
    _add_rooftop_hvac_assembly(ab, cnf + u_aq * (14.0) + n_aq * (2.8), u_aq, n_aq, z_avg_nf + nfH, 4.8, 1.9, 0.95, M_GALV, M_ALUM, M_DARKF, n_fans=2, duct_len=0.0)
    for lx_l in (-8.0, 4.0, 23.0):
        ab.add_obox(cnf + u_aq * lx_l + n_aq * (-2.5), u_aq, n_aq, -1.5, 1.5, -0.8, 0.8, z_avg_nf + nfH, z_avg_nf + nfH + 0.62, M_GALV, uv=1.5, face_mats={"+z": M_DARKF})

    # 5b. North-East Administration/Changing 2F Block behind front bar (x=377..421, z=-702..-686)
    nex, nez, neL, neW, neH = 398.8, -694.2, 43.6, 16.5, 7.6
    z_min_ne, _, z_avg_ne = lib.min_ground_z_rect(ts, nex, nez, neL, neW, yaw_aq)
    cne = Vector((*lib.w2l_xy(ts, nex, nez), 0.0))
    ab.add_obox(cne, u_aq, n_aq, -neL * 0.5, neL * 0.5, -neW * 0.5, neW * 0.5, z_min_ne - lib.SKIRT_DEPTH, z_avg_ne + 3.6, M_TERRA, uv=3.5, skip_top=True)
    ab.add_obox(cne, u_aq, n_aq, -neL * 0.5, neL * 0.5, -neW * 0.5, neW * 0.5, z_avg_ne + 3.6, z_avg_ne + neH, M_CREAM, uv=4.0, skip_top=True)
    ab.add_parapet_roof(cne, u_aq, n_aq, -neL * 0.5, neL * 0.5, -neW * 0.5, neW * 0.5, z_avg_ne + neH, M_BITUMEN, M_CREAM, M_ALUM, 0.42, 0.34)
    ab.add_ribbon_window(cne - n_aq * (neW * 0.5), -u_aq, -neL * 0.45, neL * 0.45, z_avg_ne + 5.7, z_avg_ne + 7.1, M_THA7, M_DARKF, M_SPAND, mullion_step=2.0, seed=120, floor_idx=1, spandrel_h=0.0, depth=0.20)
    ab.add_ribbon_window(cne + u_aq * (neL * 0.5), -n_aq, -neW * 0.40, neW * 0.40, z_avg_ne + 4.0, z_avg_ne + 5.9, M_THA7, M_DARKF, M_SPAND, mullion_step=2.0, seed=121, floor_idx=1, spandrel_h=0.25, depth=0.20)
    lib.add_collision(coll, "z2_aquapark_ne_wing", "building", nex, nez, neL, neW + 10.0, yaw_aq, ts.anc_y + z_avg_ne, neH + 0.45)

    # 5c. Central-West Main Pool Hall + WIDE FLAT/LOW-SLOPED MULTI-PANEL GLASS SKYLIGHT ROOF (step_305_shot_1 center-right!)
    mhx, mhz, mhL, mhW, mhH = 371.5, -680.5, 29.5, 51.0, 8.4
    z_min_m, _, z_avg_m = lib.min_ground_z_rect(ts, mhx, mhz, mhL, mhW, yaw_aq)
    cmh = Vector((*lib.w2l_xy(ts, mhx, mhz), 0.0))
    ab.add_obox(cmh, u_aq, n_aq, -mhL * 0.5, mhL * 0.5, -mhW * 0.5, mhW * 0.5, z_min_m - lib.SKIRT_DEPTH, z_avg_m + mhH, M_CREAM, uv=4.0, skip_top=True)
    ab.add_parapet_roof(cmh, u_aq, n_aq, -mhL * 0.5, mhL * 0.5, -mhW * 0.5, mhW * 0.5, z_avg_m + mhH, M_BITUMEN, M_LGREY, M_ALUM, 0.44, 0.35)
    ab.add_ribbon_window(cmh - n_aq * (mhW * 0.5), -u_aq, -mhL * 0.44, mhL * 0.44, z_avg_m + 5.8, z_avg_m + 7.6, M_THA7, M_DARKF, M_SPAND, mullion_step=2.0, seed=124, floor_idx=1, spandrel_h=0.0, depth=0.20)
    ab.add_ribbon_window(cmh - u_aq * (mhL * 0.5), n_aq, -2.0, mhW * 0.45, z_min_m - 1.6, z_avg_m + 5.8, M_THA7, M_DARKF, M_SPAND, mullion_step=2.3, seed=125, floor_idx=0, spandrel_h=0.35, depth=0.20)
    ab.add_ribbon_window(cmh + n_aq * (mhW * 0.5), u_aq, -mhL * 0.42, mhL * 0.42, z_min_m - 1.6, z_avg_m + 5.2, M_THA7, M_DARKF, M_SPAND, mullion_step=2.3, seed=126, floor_idx=0, spandrel_h=0.35, depth=0.20)
    c_sky_w = Vector((*lib.w2l_xy(ts, 370.0, -670.5), 0.0))
    _add_flat_multipanel_skylight(ab, c_sky_w, n_aq, -u_aq, half_len=14.2, half_w=8.4, z_base=z_avg_m + mhH, rise=0.82, mat_glass=M_SKY, mat_frame=M_ALUM, n_cols=9, n_rows=3)
    _add_rooftop_hvac_assembly(ab, cmh + u_aq * (-8.5) + n_aq * (-17.5), u_aq, n_aq, z_avg_m + mhH, 5.5, 2.2, 1.1, M_GALV, M_ALUM, M_DARKF, n_fans=2, duct_len=5.0, duct_dir_y=1.0)
    _add_rooftop_hvac_assembly(ab, cmh + u_aq * (10.5) + n_aq * (18.0), u_aq, n_aq, z_avg_m + mhH, 4.8, 2.0, 1.0, M_GALV, M_ALUM, M_DARKF, n_fans=2)
    lib.add_collision(coll, "z2_aquapark_main_hall", "building", mhx, mhz, mhL, mhW, yaw_aq, ts.anc_y + z_avg_m, mhH + 1.8)

    # 5d. East Sport Pool Hall + 3-BAY VAULTED BARREL SKYLIGHT + Raised SE Skylight Bay (step_305_shot_1 center-left!)
    ehx, ehz, ehL, ehW, ehH = 400.0, -672.5, 27.0, 32.5, 9.4
    z_min_eh, _, z_avg_eh = lib.min_ground_z_rect(ts, ehx, ehz, ehL, ehW, yaw_aq)
    ceh = Vector((*lib.w2l_xy(ts, ehx, ehz), 0.0))
    ab.add_obox(ceh, u_aq, n_aq, -ehL * 0.5, ehL * 0.5, -ehW * 0.5, ehW * 0.5, z_min_eh - lib.SKIRT_DEPTH, z_avg_eh + ehH, M_CREAM, uv=4.0, skip_top=True)
    ab.add_parapet_roof(ceh, u_aq, n_aq, -ehL * 0.5, ehL * 0.5, -ehW * 0.5, ehW * 0.5, z_avg_eh + ehH, M_BITUMEN, M_LGREY, M_ALUM, 0.46, 0.35)
    ab.add_ribbon_window(ceh + u_aq * (ehL * 0.5), -n_aq, -ehW * 0.44, ehW * 0.44, z_avg_eh + 4.4, z_avg_eh + 7.2, M_THA7, M_DARKF, M_SPAND, mullion_step=2.1, seed=130, floor_idx=1, depth=0.20)
    ab.add_ribbon_window(ceh + n_aq * (ehW * 0.5), u_aq, -ehL * 0.44, ehL * 0.44, z_avg_eh + 4.4, z_avg_eh + 7.2, M_THA7, M_DARKF, M_SPAND, mullion_step=2.1, seed=131, floor_idx=1, depth=0.20)
    # 3 side-by-side vaulted barrel skylights spanning east-west across the sport pool hall!
    for bay_dx in (-7.2, 0.0, 7.2):
        c_bay = Vector((*lib.w2l_xy(ts, 400.0 + bay_dx, -678.2), 0.0))
        ab.add_barrel_skylight(c_bay, n_aq, -u_aq, half_len=8.4, half_w=3.45, z_base=z_avg_eh + ehH, rise=1.32, mat_glass=M_SKY, mat_frame=M_ALUM, segs=8, ribs=5)
    c_se = Vector((*lib.w2l_xy(ts, 402.0, -660.5), 0.0))
    ab.add_obox(c_se, u_aq, n_aq, -11.2, 11.2, -7.8, 7.8, z_avg_eh + ehH - 0.5, z_avg_eh + 10.6, M_CREAM, uv=3.5, skip_top=True)
    ab.add_parapet_roof(c_se, u_aq, n_aq, -11.2, 11.2, -7.8, 7.8, z_avg_eh + 10.6, M_BITUMEN, M_LGREY, M_ALUM, 0.38, 0.32)
    _add_flat_multipanel_skylight(ab, c_se + u_aq * 1.4, n_aq, -u_aq, half_len=6.2, half_w=3.2, z_base=z_avg_eh + 10.6, rise=0.55, mat_glass=M_SKY, mat_frame=M_ALUM, n_cols=5, n_rows=2)
    # Compact weathered mechanical enclosures & louver banks tucked cleanly in the recessed mid-roof pocket (step_305_shot_1!)
    _add_rooftop_hvac_assembly(ab, Vector((*lib.w2l_xy(ts, 399.5, -690.5), 0.0)), u_aq, n_aq, z_avg_eh + neH, 9.6, 2.4, 1.15, M_GALV, M_ALUM, M_DARKF, n_fans=0)
    _add_rooftop_hvac_assembly(ab, Vector((*lib.w2l_xy(ts, 390.5, -690.8), 0.0)), u_aq, n_aq, z_avg_eh + neH, 4.4, 1.8, 0.95, M_GALV, M_ALUM, M_DARKF, n_fans=2)
    lib.add_collision(coll, "z2_aquapark_east_hall", "building", ehx, ehz, ehL, ehW, yaw_aq, ts.anc_y + z_avg_eh, 11.4)

    # 5e. West Cafeteria / Glass Conservatory Annex overlooking outdoor pool
    cfx, cfz = 355.0, -686.0
    z_mc, _, z_ac = lib.min_ground_z_rect(ts, cfx, cfz, 13.5, 22.0, yaw_aq)
    ccf = Vector((*lib.w2l_xy(ts, cfx, cfz), 0.0))
    ab.add_obox(ccf, u_aq, n_aq, -6.75, 6.75, -11.0, 11.0, z_mc - lib.SKIRT_DEPTH, z_ac + 5.2, M_WHITE, uv=3.5, skip_top=True)
    ab.add_parapet_roof(ccf, u_aq, n_aq, -6.75, 6.75, -11.0, 11.0, z_ac + 5.2, M_BITUMEN, M_LGREY, M_GALV, 0.35, 0.30)
    _add_rooftop_hvac_assembly(ab, ccf + n_aq * 2.5, n_aq, -u_aq, z_ac + 5.2, 4.4, 2.2, 1.10, M_GALV, M_ALUM, M_DARKF, n_fans=2, duct_len=4.5, duct_dir_y=-1.0)
    ab.add_ribbon_window(ccf - u_aq * 6.75, n_aq, -9.5, 9.5, z_mc - 1.6, z_ac + 4.1, M_THA7, M_DARKF, M_SPAND, mullion_step=1.9, seed=135, floor_idx=0, depth=0.20)
    lib.add_collision(coll, "z2_aquapark_cafeteria_annex", "building", cfx, cfz, 13.8, 22.4, yaw_aq, ts.anc_y + z_ac, 5.8)

    # 6. Pyramid Pavilion + Tall Slide Tower + INTERLOCKING ORANGE & YELLOW SPIRAL WATERSLIDES!
    px, pz = 376.0, -650.0
    z_mp, _, z_ap = lib.min_ground_z_rect(ts, px, pz, 11.5, 11.5, math.radians(45.0))
    cpv = Vector((*lib.w2l_xy(ts, px, pz), 0.0))
    u45, n45 = lib.yaw_world_to_frame(math.radians(45.0))
    ab.add_obox(cpv, u45, n45, -5.6, 5.6, -5.6, 5.6, z_mp - lib.SKIRT_DEPTH, z_ap + 4.4, M_LGREY, uv=3.0, skip_top=True, skip_bottom=False)
    ab.add_ribbon_window(cpv + n45 * 5.6, u45, -4.8, 4.8, z_mp - 2.2, z_ap + 3.7, M_THA7, M_DARKF, M_SPAND, mullion_step=1.8, seed=140, depth=0.20)
    ab.add_ribbon_window(cpv - u45 * 5.6, n45, -4.8, 4.8, z_mp - 2.2, z_ap + 3.7, M_THA7, M_DARKF, M_SPAND, mullion_step=1.8, seed=141, depth=0.20)
    ab.add_pyramid_roof(cpv, u45, n45, 5.6, 5.6, z_ap + 4.4, z_ap + 8.6, M_SEAM_D, M_DARKF, ov=0.55)
    lib.add_collision(coll, "z2_aquapark_pyramid_pavilion", "building", px, pz, 11.5, 11.5, math.radians(45.0), ts.anc_y + z_ap, 8.6)

    stx, stz = 384.5, -646.5
    z_mst, _, z_ast = lib.min_ground_z_rect(ts, stx, stz, 6.8, 6.8, math.radians(38.0))
    cst = Vector((*lib.w2l_xy(ts, stx, stz), 0.0))
    ab.add_obox(cst, u45, n45, -3.4, 3.4, -3.4, 3.4, z_mst - lib.SKIRT_DEPTH, z_ast + 15.2, M_WHITE, uv=3.5, skip_top=True)
    ab.add_pyramid_roof(cst, u45, n45, 3.4, 3.4, z_ast + 15.2, z_ast + 17.4, M_DOME_ANTH, M_WHITE, ov=0.35)
    ab.add_ribbon_window(cst + n45 * 3.4, u45, -1.3, 1.3, z_ast + 2.0, z_ast + 13.6, M_THA7, M_DARKF, M_SPAND, mullion_step=1.2, seed=145, floor_idx=2, spandrel_h=0.0, depth=0.20)
    ab.add_ribbon_window(cst - u45 * 3.4, n45, -1.3, 1.3, z_ast + 2.0, z_ast + 13.6, M_THA7, M_DARKF, M_SPAND, mullion_step=1.2, seed=146, floor_idx=2, spandrel_h=0.0, depth=0.20)
    lib.add_collision(coll, "z2_aquapark_slide_tower", "building", stx, stz, 7.0, 7.0, math.radians(38.0), ts.anc_y + z_ast, 17.0)

    # Multi-turn twisting yellow-orange enclosed water slide tubes emerging from north/east tower platform,
    # compact intertwined spirals next to the slide tower, supported on slender steel columns anchored solidly to the ground!
    c_loop = Vector((*lib.w2l_xy(ts, 386.8, -636.5), 0.0))
    pts_orange = []
    n_o = 64
    for i in range(n_o):
        t = i / (n_o - 1)
        if t < 0.12:
            k = t / 0.12
            pts_orange.append((cst + Vector((1.2, 1.8, z_ast + 14.4))).lerp(c_loop + Vector((4.8, 2.6, z_ast + 13.4)), k))
        elif t < 0.88:
            k = (t - 0.12) / 0.76
            ang = 0.40 - k * (2.0 * math.pi * 2.10)
            rad = 6.4 - 0.85 * math.sin(k * math.pi)
            y_shift = -2.5 * math.sin(k * math.pi * 2.0)
            h_cur = z_ast + 13.4 * (1.0 - k) + 2.3 * k
            pts_orange.append(c_loop + Vector((math.cos(ang) * rad, math.sin(ang) * rad + y_shift, h_cur)))
        else:
            k = (t - 0.88) / 0.12
            pts_orange.append(pts_orange[-1].lerp(cst + Vector((-4.8, 3.2, z_ast + 1.8)), k))
    ab.add_tube_path(pts_orange, 0.72, 12, M_SLIDE_O)

    pts_yellow = []
    n_y = 58
    for i in range(n_y):
        t = i / (n_y - 1)
        if t < 0.14:
            k = t / 0.14
            pts_yellow.append((cst + Vector((1.8, 0.8, z_ast + 11.8))).lerp(c_loop + Vector((-4.2, -2.2, z_ast + 10.9)), k))
        elif t < 0.86:
            k = (t - 0.14) / 0.72
            ang = 2.15 + k * (2.0 * math.pi * 1.85)
            rad = 5.2 - 0.55 * k
            y_shift = 1.9 * math.sin(k * math.pi * 1.5)
            h_cur = z_ast + 10.9 * (1.0 - k) + 2.0 * k
            pts_yellow.append(c_loop + Vector((math.cos(ang) * rad, math.sin(ang) * rad + y_shift, h_cur)))
        else:
            k = (t - 0.86) / 0.14
            pts_yellow.append(pts_yellow[-1].lerp(cst + Vector((-4.2, 4.0, z_ast + 1.7)), k))
    ab.add_tube_path(pts_yellow, 0.64, 12, M_SLIDE_Y)

    # Slender steel support columns + flange collars & concrete footings anchored to ground
    for idx_s in (7, 15, 23, 31, 39, 47, 54):
        ps = pts_orange[idx_s]
        p_bot = Vector((ps.x, ps.y, z_mst - 1.2))
        ab.add_cyl(p_bot, ps - UP * 0.65, 0.20, 0.17, 8, M_GALV)
        ab.add_cyl(Vector((ps.x, ps.y, z_mst - 0.2)), Vector((ps.x, ps.y, z_mst + 0.35)), 0.58, 0.52, 8, M_CONC)
        ab.add_cyl(ps - UP * 0.14, ps + UP * 0.14, 1.02, 1.02, 10, M_GALV, cap_top=False, cap_bot=False)
        if idx_s in (15, 31, 47):
            ab.add_cyl(cst + UP * (z_ast + 0.6), ps - UP * 0.95, 0.09, 0.09, 6, M_GALV)
    for idx_s in (9, 19, 29, 39):
        ps = pts_yellow[idx_s]
        ab.add_cyl(Vector((ps.x, ps.y, z_mst - 1.2)), ps - UP * 0.55, 0.17, 0.14, 8, M_GALV)
        ab.add_cyl(Vector((ps.x, ps.y, z_mst - 0.2)), Vector((ps.x, ps.y, z_mst + 0.32)), 0.48, 0.44, 8, M_CONC)
        ab.add_cyl(ps - UP * 0.12, ps + UP * 0.12, 0.90, 0.90, 10, M_GALV, cap_top=False, cap_bot=False)
    lib.add_collision(coll, "z2_aquapark_slides", "structure", 386.8, -633.2, 19.5, 19.5, 0.0, ts.anc_y + z_ast, 14.5)

    # 7. Kidney-Shaped Rich Turquoise Outdoor Leisure Pool, Crisp White Concrete Coping Rim,
    #    Central Walk-Through Channel/Footbridge, Lazy-River Island, Sun Deck Pavers & Green Sunbathing Lawn!
    plx, plz = 349.0, -657.0
    z_mpl, _, z_apl = lib.min_ground_z_rect(ts, plx, plz, 25.0, 31.0, 0.0)
    cpl = Vector((*lib.w2l_xy(ts, plx, plz), 0.0))
    z_terr = z_apl + 0.16
    # Crisp light-grey concrete/pavers sun deck base + green sunbathing lawn border strips
    ab.add_obox(cpl, u0, n0, -12.6, 12.6, -15.6, 15.6, z_mpl - 1.2, z_terr - 0.015, M_CONC, uv=3.0)
    ab.add_obox(cpl, u0, n0, -11.8, 11.8, -14.8, 14.8, z_mpl - 1.0, z_terr, M_CONC, uv=2.8, face_mats={"+z": M_PAVE})
    # Sunbathing lawn & sand strips flanking west/south edges of pool deck
    ab.add_obox(cpl - u0 * 10.6, u0, n0, -1.8, 0.6, -12.4, 12.4, z_terr - 0.01, z_terr + 0.045, M_GRASS, uv=3.0)
    ab.add_obox(cpl + n0 * 14.1, u0, n0, -9.8, 9.8, -0.65, 0.95, z_terr - 0.01, z_terr + 0.045, M_GRASS, uv=3.0)
    # Warm timber sun-lounger deck flanking the west & south pool terrace (step_305_shot_1!)
    ab.add_obox(cpl - u0 * 9.2, u0, n0, -1.4, 1.2, -10.6, 10.6, z_terr - 0.02, z_terr + 0.085, M_TIMBER, uv=2.0)
    # Beach sand pit beside south-west sun deck
    ab.add_obox(cpl + u0 * 9.8 + n0 * 8.4, u0, n0, -1.8, 1.8, -3.2, 3.2, z_terr - 0.01, z_terr + 0.06, M_SAND, uv=2.4)

    # Smooth C-infinity non-overlapping figure-8 / kidney leisure pool contour (72 segments)
    # Note: in Blender local XY around cpl, +x=East, -x=West, +y=North (down in compare_01), -y=South (up in compare_01)
    n_k = 72
    z_water = z_terr + 0.04
    z_rim = z_terr + 0.18
    rim_w = 0.78
    k_in = []
    for i in range(n_k):
        t = 2.0 * math.pi * i / n_k
        lobe_amp = 6.0 if math.cos(t) >= 0.0 else 5.2
        hw_t = 2.35 + lobe_amp * (math.sin(2.0 * t) ** 2)
        xk = -1.35 * math.cos(t) + hw_t * math.sin(t)
        yk = -11.0 * math.cos(t)
        k_in.append(Vector((cpl.x + xk, cpl.y + yk, 0.0)))

    # Compute outward 2D normals for the CCW loop (verified CCW in XY!)
    area2 = sum(k_in[i].x * k_in[(i + 1) % n_k].y - k_in[(i + 1) % n_k].x * k_in[i].y for i in range(n_k))
    if area2 < 0.0:
        k_in.reverse()
    k_out = []
    for i in range(n_k):
        prev_p = k_in[(i - 1) % n_k]
        next_p = k_in[(i + 1) % n_k]
        tang = (next_p - prev_p).normalized()
        n_out_2d = Vector((tang.y, -tang.x, 0.0)).normalized()
        k_out.append(k_in[i] + n_out_2d * rim_w)

    # Triangulate the two lobes + waist water surface cleanly to nearest lobe centerline anchor so 0 tris leave contour!
    for i in range(n_k):
        j = (i + 1) % n_k
        pi, pj = k_in[i], k_in[j]
        ym = 0.5 * (pi.y + pj.y) - cpl.y
        if ym < -2.2:
            c_fan = Vector((cpl.x - 1.0, cpl.y - 6.0, z_water))
        elif ym > 2.2:
            c_fan = Vector((cpl.x + 1.0, cpl.y + 6.0, z_water))
        else:
            c_fan = Vector((cpl.x, cpl.y, z_water))
        p0w = Vector((pi.x, pi.y, z_water))
        p1w = Vector((pj.x, pj.y, z_water))
        ab.add_tri(
            c_fan, p0w, p1w,
            [((c_fan.x - cpl.x) / 14.0 + 0.5, (c_fan.y - cpl.y) / 14.0 + 0.5),
             ((pi.x - cpl.x) / 14.0 + 0.5, (pi.y - cpl.y) / 14.0 + 0.5),
             ((pj.x - cpl.x) / 14.0 + 0.5, (pj.y - cpl.y) / 14.0 + 0.5)],
            M_POOL,
        )
        # Crisp raised 3D white concrete coping rim (top shelf + inner vertical pool wall + outer vertical kerb!)
        qi0, qi1 = Vector((pi.x, pi.y, z_rim)), Vector((pj.x, pj.y, z_rim))
        qo0, qo1 = Vector((k_out[i].x, k_out[i].y, z_rim)), Vector((k_out[j].x, k_out[j].y, z_rim))
        bo0, bo1 = Vector((k_out[i].x, k_out[i].y, z_terr - 0.02)), Vector((k_out[j].x, k_out[j].y, z_terr - 0.02))
        ab.add_quad(qi0, qo0, qo1, qi1, [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE)
        ab.add_quad(p1w, p0w, qi0, qi1, [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], M_WHITE)
        ab.add_quad(bo0, bo1, qo1, qo0, [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], M_WHITE)

    # Lazy-river circular central island with white concrete coping rim inside the south lobe (step_305_shot_1!)
    c_isl = Vector((cpl.x - 1.05, cpl.y - 6.0, 0.0))
    ab.add_cyl(c_isl + UP * z_water, c_isl + UP * (z_rim + 0.02), 2.15, 2.15, 20, M_WHITE, cap_top=True)
    ab.add_cyl(c_isl + UP * (z_rim + 0.01), c_isl + UP * (z_rim + 0.04), 1.55, 1.55, 18, M_POOL_TAN, cap_top=True)

    # Indoor-to-outdoor swim-out channel with crisp white coping walls extending east toward Main Pool Hall
    c_chan = Vector((cpl.x + 7.2, cpl.y + 5.2, 0.0))
    ab.add_obox(c_chan, u0, n0, -3.6, 3.6, -1.65, 1.65, z_terr - 0.02, z_rim, M_WHITE, uv=1.5)
    ab.add_obox(c_chan, u0, n0, -3.8, 3.6, -1.10, 1.10, z_terr - 0.01, z_water + 0.015, M_POOL, uv=2.0)

    # Central Walk-Through Footbridge spanning the pinched waist of the kidney leisure pool!
    c_pbr = Vector((cpl.x, cpl.y, 0.0))
    br_span = 6.9
    br_hw = 0.92
    n_arch = 8
    for bi in range(n_arch):
        s0, s1 = -0.5 + bi / n_arch, -0.5 + (bi + 1) / n_arch
        xb0, xb1 = s0 * br_span, s1 * br_span
        zb0 = z_rim + 0.06 + 0.28 * math.cos(s0 * math.pi)
        zb1 = z_rim + 0.06 + 0.28 * math.cos(s1 * math.pi)
        q0 = c_pbr + Vector((xb0, br_hw, zb0))
        q1 = c_pbr + Vector((xb1, br_hw, zb1))
        q2 = c_pbr + Vector((xb1, -br_hw, zb1))
        q3 = c_pbr + Vector((xb0, -br_hw, zb0))
        ab.add_quad(q0, q1, q2, q3, [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE)
        ab.add_quad(q3 - UP * 0.14, q2 - UP * 0.14, q2, q3, [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], M_WHITE)
        ab.add_quad(q1 - UP * 0.14, q0 - UP * 0.14, q0, q1, [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], M_WHITE)
        for sy_r in (-br_hw + 0.07, br_hw - 0.07):
            pr0 = c_pbr + Vector((xb0, sy_r, zb0))
            pr1 = c_pbr + Vector((xb1, sy_r, zb1))
            ab.add_cyl(pr0 + UP * 0.96, pr1 + UP * 0.96, 0.035, 0.035, 6, M_GALV, cap_top=False, cap_bot=False)
            ab.add_cyl(pr0 + UP * 0.50, pr1 + UP * 0.50, 0.024, 0.024, 6, M_GALV, cap_top=False, cap_bot=False)
            if bi % 2 == 0:
                ab.add_cyl(pr0, pr0 + UP * 0.98, 0.028, 0.028, 6, M_GALV)

    # Connecting reddish-tan paver promenades & patio terraces between outdoor pool, west wing & radial dome (step_305_shot_1!)
    for px_t, pz_t, l_t, w_t in [
        (334.0, -686.0, 20.0, 26.0),
        (331.0, -664.0, 22.0, 18.0),
    ]:
        z_mt, _, z_at = lib.min_ground_z_rect(ts, px_t, pz_t, l_t, w_t, 0.0)
        ct_p = Vector((*lib.w2l_xy(ts, px_t, pz_t), 0.0))
        ab.add_obox(ct_p, u0, n0, -l_t * 0.5, l_t * 0.5, -w_t * 0.5, w_t * 0.5, z_mt - 0.8, z_at + 0.11, M_CONC, uv=2.5, face_mats={"+z": M_POOL_TAN})

    # Beach-volleyball sand court east of slides (step_305_shot_1 top-left & step_340_shot_1!)
    bvx, bvz = 420.0, -636.5
    z_mbv, _, z_abv = lib.min_ground_z_rect(ts, bvx, bvz, 22.0, 14.0, math.radians(-14.0))
    cbv = Vector((*lib.w2l_xy(ts, bvx, bvz), 0.0))
    u_bv, n_bv = lib.yaw_world_to_frame(math.radians(-14.0))
    ab.add_obox(cbv, u_bv, n_bv, -11.2, 11.2, -7.2, 7.2, z_mbv - 0.8, z_abv + 0.16, M_CONC, uv=2.5, face_mats={"+z": M_SAND})
    for sy_n in (-6.0, 6.0):
        ab.add_cyl(cbv + n_bv * sy_n + UP * z_abv, cbv + n_bv * sy_n + UP * (z_abv + 2.55), 0.05, 0.05, 6, M_GALV)
    ab.add_obox(cbv, u_bv, n_bv, -0.02, 0.02, -5.95, 5.95, z_abv + 1.55, z_abv + 2.45, M_WHITE, uv=1.0)


def build_max_riegel_and_ksv(ab, mb, ts, coll):
    M_WHITE = mb.get("STUCCO_WHITE")
    M_CREAM = mb.get("STUCCO_CREAM")
    M_LGREY = mb.get("STUCCO_LIGHTGREY")
    M_GREY = mb.get("STUCCO_GREY")
    M_CHAR = mb.get("CHARCOAL_PANEL")
    M_PLINTH = mb.get("PLINTH_GREY")
    M_MURAL = mb.get("RIEGEL_MURAL")
    M_BITUMEN = mb.get("ROOF_BITUMEN")
    M_GRAV_D = mb.get("ROOF_GRAVEL_DARK")
    M_GRAV_L = mb.get("ROOF_GRAVEL_LIGHT")
    M_SHADOW = mb.get("DARK_SHADOW")
    M_SKY = mb.get("AQUAPARK_SKYLIGHT")
    M_THA7 = mb.get("THA7")
    M_SPAND = mb.get("SPANDREL")
    M_GARAGE = mb.get("GARAGE")
    M_DARKF = mb.get("DARK_FRAME")
    M_WHITEF = mb.get("WHITE_FRAME")
    M_ALUM = mb.get("ALUM_FRAME")
    M_GALV = mb.get("GALV_STEEL")
    M_SIGNS = mb.get("SIGNS")

    yaw_mr = math.radians(-1.5)
    u_mr, n_mr = lib.yaw_world_to_frame(yaw_mr)

    # 1. Schwimmbad Kletterwand / NW Service Sub-block (x=464.5..484.5, z=-693.5..-682.5, matched to step_305_shot_1 far-left!)
    kwx, kwz, kwL, kwW, kwH = 474.5, -688.0, 19.6, 10.8, 4.9
    z_min, _, z_avg = lib.min_ground_z_rect(ts, kwx, kwz, kwL, kwW, yaw_mr)
    ckw = Vector((*lib.w2l_xy(ts, kwx, kwz), 0.0))
    ab.add_obox(ckw, u_mr, n_mr, -kwL * 0.5, kwL * 0.5, -kwW * 0.5, kwW * 0.5, z_min - lib.SKIRT_DEPTH, z_avg + kwH, M_PLINTH, uv=3.5, skip_top=True)
    ab.add_parapet_roof(ckw, u_mr, n_mr, -kwL * 0.5, kwL * 0.5, -kwW * 0.5, kwW * 0.5, z_avg + kwH, M_BITUMEN, M_CHAR, M_GALV, 0.35, 0.28)

    def pt_kw(x, y, z):
        return ckw + u_mr * x + n_mr * y + UP * z

    ab.add_quad(
        pt_kw(4.0, -kwW * 0.5 - 0.04, z_min - 0.45), pt_kw(0.8, -kwW * 0.5 - 0.04, z_min - 0.45),
        pt_kw(0.8, -kwW * 0.5 - 0.04, z_avg + 2.85), pt_kw(4.0, -kwW * 0.5 - 0.04, z_avg + 2.85),
        [(0, 0), (1, 0), (1, 1), (0, 1)], M_GARAGE,
    )
    lib.add_collision(coll, "z2_schwimmbad_kletterwand", "building", kwx, kwz, kwL, kwW, yaw_mr, ts.anc_y + z_avg, kwH + 0.35)

    # 2. Max-Riegel-Halle West Foyer + Prominent Tall White Stair/Sign Tower (x=475..484, z=-686..-674, visible on far left of step_305_shot_1!)
    fx, fz, fL, fW, fH = 478.8, -668.0, 17.5, 34.0, 5.0
    z_min_f, _, z_avg_f = lib.min_ground_z_rect(ts, fx, fz, fL, fW, yaw_mr)
    cf = Vector((*lib.w2l_xy(ts, fx, fz), 0.0))
    ab.add_obox(cf, u_mr, n_mr, -fL * 0.5, fL * 0.5, -fW * 0.5, fW * 0.5, z_min_f - lib.SKIRT_DEPTH, z_avg_f + fH, M_PLINTH, uv=3.5, skip_top=True)
    ab.add_parapet_roof(cf, u_mr, n_mr, -fL * 0.5, fL * 0.5, -fW * 0.5, fW * 0.5, z_avg_f + fH, M_BITUMEN, M_CHAR, M_GALV, 0.38, 0.30)
    ab.add_ribbon_window(cf - u_mr * (fL * 0.5), n_mr, -fW * 0.42, fW * 0.42, z_min_f - 1.6, z_avg_f + 3.6, M_THA7, M_DARKF, M_SPAND, mullion_step=2.0, seed=150, depth=0.20)

    twx, twz, twL, twW, twH = 477.5, -680.5, 3.4, 10.6, 13.6
    ctw = Vector((*lib.w2l_xy(ts, twx, twz), 0.0))
    ab.add_obox(ctw, u_mr, n_mr, -twL * 0.5, twL * 0.5, -twW * 0.5, twW * 0.5, z_min_f - lib.SKIRT_DEPTH, z_avg_f + twH, M_WHITE, uv=3.5, skip_top=True)
    ab.add_parapet_roof(ctw, u_mr, n_mr, -twL * 0.5, twL * 0.5, -twW * 0.5, twW * 0.5, z_avg_f + twH, M_WHITE, M_WHITE, M_WHITE, 0.30, 0.25)
    lib.add_collision(coll, "z2_max_riegel_foyer_tower", "building", fx, fz, fL, fW, yaw_mr, ts.anc_y + z_avg_f, twH + 0.35)

    # 3. Max-Riegel-Halle Main 2F Sports Hall — EXACT 1:1 MATCH TO STREET VIEW west/step_12.png & step_305_shot_1 left edge!
    # Smooth weathered architectural precast concrete lower hall + DARK CHARCOAL-ANTHRACITE upper fascia + weathered bitumen roof!
    mx, mz, mL, mW, mH = 508.0, -664.5, 51.0, 35.5, 9.8
    z_min_m, _, z_avg_m = lib.min_ground_z_rect(ts, mx, mz, mL, mW, yaw_mr)
    cm = Vector((*lib.w2l_xy(ts, mx, mz), 0.0))
    ab.add_obox(cm, u_mr, n_mr, -mL * 0.5, mL * 0.5, -mW * 0.5, mW * 0.5, z_min_m - lib.SKIRT_DEPTH, z_avg_m + 4.4, M_PLINTH, uv=3.5, skip_top=True)
    ab.add_obox(cm, u_mr, n_mr, -mL * 0.5, mL * 0.5, -mW * 0.5, mW * 0.5, z_avg_m + 4.4, z_avg_m + mH, M_CHAR, uv=4.0, skip_top=True)
    ab.add_parapet_roof(cm, u_mr, n_mr, -mL * 0.5, mL * 0.5, -mW * 0.5, mW * 0.5, z_avg_m + mH, M_BITUMEN, M_CHAR, M_DARKF, 0.52, 0.45)

    # Tall bright-framed clerestory curtain wall under dark charcoal upper fascia (west/step_12.png center!)
    ab.add_ribbon_window(cm - n_mr * (mW * 0.5), -u_mr, -mL * 0.46, mL * 0.46, z_avg_m + 4.65, z_avg_m + 7.75, M_THA7, M_WHITEF, M_SPAND, mullion_step=1.95, seed=160, floor_idx=1, spandrel_h=0.35, depth=0.20)
    ab.add_ribbon_window(cm + n_mr * (mW * 0.5), u_mr, -mL * 0.46, mL * 0.46, z_avg_m + 4.65, z_avg_m + 7.75, M_THA7, M_WHITEF, M_SPAND, mullion_step=1.95, seed=161, floor_idx=1, spandrel_h=0.35, depth=0.20)
    ab.add_ribbon_window(cm - u_mr * (mL * 0.5), n_mr, -mW * 0.44, mW * 0.44, z_avg_m + 5.40, z_avg_m + 7.75, M_THA7, M_WHITEF, M_SPAND, mullion_step=2.1, seed=162, floor_idx=1, spandrel_h=0.25, depth=0.20)
    ab.add_ribbon_window(cm + u_mr * (mL * 0.5), -n_mr, -mW * 0.44, mW * 0.44, z_avg_m + 5.40, z_avg_m + 7.75, M_THA7, M_WHITEF, M_SPAND, mullion_step=2.1, seed=163, floor_idx=1, spandrel_h=0.25, depth=0.20)

    # Projecting 1F North Entrance Foyer (x=487..531, z=-685.5): deeply recessed dark charcoal glazed entrance arcade
    # with heavy concrete flank piers + overhanging mid-grey fascia canopy + red/white KSV Baunatal / Sportwelt fascia signage!
    ngx, ngz, ngL, ngW, ngH = 509.0, -684.8, 43.0, 9.4, 4.15
    cng = Vector((*lib.w2l_xy(ts, ngx, ngz), 0.0))
    # Deep recessed dark entrance arcade core set 1.65 m back under grey canopy overhang
    ab.add_obox(cng + n_mr * 1.55, u_mr, n_mr, -ngL * 0.5 + 1.2, ngL * 0.5 - 1.2, -ngW * 0.5, ngW * 0.5, z_min_m - lib.SKIRT_DEPTH, z_avg_m + 3.40, M_SHADOW, uv=3.5, skip_top=True)
    # Heavy weathered concrete flank piers framing the recessed arcade portal
    for px_p in (-ngL * 0.5 + 0.85, -6.4, 6.4, ngL * 0.5 - 0.85):
        ab.add_obox(cng + u_mr * px_p, u_mr, n_mr, -0.85, 0.85, -ngW * 0.5, -ngW * 0.5 + 1.75, z_min_m - lib.SKIRT_DEPTH, z_avg_m + 3.45, M_MURAL, uv=3.0)
    # Overhanging mid-grey horizontal fascia canopy projecting 1.15m forward over entrance doors (west/step_12.png!)
    ab.add_obox(cng, u_mr, n_mr, -ngL * 0.5 - 0.35, ngL * 0.5 + 0.35, -ngW * 0.5 - 1.15, ngW * 0.5 + 0.10, z_avg_m + 3.45, z_avg_m + ngH, M_GREY, uv=2.8, skip_bottom=False, face_mats={"+z": M_BITUMEN, "-z": M_SHADOW})
    # Wide dark-framed glazed entrance portals deeply inset inside arcade behind concrete piers
    ab.add_ribbon_window(cng + n_mr * 1.42 - n_mr * (ngW * 0.5), -u_mr, -16.5, -7.2, z_min_m - 1.6, z_avg_m + 3.35, M_THA7, M_DARKF, M_SPAND, mullion_step=1.32, seed=165, floor_idx=0, spandrel_h=0.0, depth=0.20)
    ab.add_ribbon_window(cng + n_mr * 1.42 - n_mr * (ngW * 0.5), -u_mr, -5.5, 5.5, z_min_m - 1.6, z_avg_m + 3.35, M_THA7, M_DARKF, M_SPAND, mullion_step=1.32, seed=166, floor_idx=0, spandrel_h=0.0, depth=0.20)
    ab.add_ribbon_window(cng + n_mr * 1.42 - n_mr * (ngW * 0.5), -u_mr, 7.2, 16.5, z_min_m - 1.6, z_avg_m + 3.35, M_THA7, M_DARKF, M_SPAND, mullion_step=1.32, seed=167, floor_idx=0, spandrel_h=0.0, depth=0.20)

    def pt_m(x, y, z):
        return cm + u_mr * x + n_mr * y + UP * z

    ab.add_sign_quad(
        pt_m(6.2, -mW * 0.5 - 0.05, z_avg_m + 8.05), pt_m(-6.2, -mW * 0.5 - 0.05, z_avg_m + 8.05),
        pt_m(-6.2, -mW * 0.5 - 0.05, z_avg_m + 9.40), pt_m(6.2, -mW * 0.5 - 0.05, z_avg_m + 9.40),
        "max_riegel_fascia", M_SIGNS,
    )
    # Red/white KSV Baunatal / Sportwelt fascia banner on Max-Riegel-Halle east-west upper fascia (west/step_12.png)
    ab.add_sign_quad(
        pt_m(-23.5, -mW * 0.5 - 0.05, z_avg_m + 8.25), pt_m(-13.5, -mW * 0.5 - 0.05, z_avg_m + 8.25),
        pt_m(-13.5, -mW * 0.5 - 0.05, z_avg_m + 9.35), pt_m(-23.5, -mW * 0.5 - 0.05, z_avg_m + 9.35),
        "ksv_fascia", M_SIGNS,
    )
    for sx in (-14.0, 0.0, 14.0):
        for sy in (-7.5, 7.5):
            ab.add_obox(cm + u_mr * sx + n_mr * sy, u_mr, n_mr, -4.2, 4.2, -1.8, 1.8, z_avg_m + mH - 0.05, z_avg_m + mH + 0.72, M_WHITE, uv=2.0, face_mats={"+z": M_SKY})
    ab.add_obox(cm + u_mr * (-6.0), u_mr, n_mr, -3.0, 3.0, -2.0, 2.0, z_avg_m + mH, z_avg_m + mH + 1.5, M_LGREY, uv=2.0, face_mats={"+z": M_GALV})
    lib.add_collision(coll, "z2_max_riegel_halle", "building", mx, mz, mL, mW + 7.5, yaw_mr, ts.anc_y + z_avg_m, mH + 0.50)
    # Projecting 1F north entrance glazed arcade & fascia canopy (comps 108/109/110 at z ~ -688.3)
    lib.add_collision(coll, "z2_max_riegel_entrance_arcade", "structure", 507.0, -684.8, 44.0, 10.0, yaw_mr, ts.anc_y + z_avg_m, 4.35)

    # 4. KSV Sportwelt (Altenritter Str. 37, x=534..565, z=-692..-632 — matched 1:1 to west/step_18.png!)
    # 4a. Low 1F glazed connector wing linking Max-Riegel-Halle to KSV (west/step_18.png right!)
    cnx, cnz = 538.5, -668.0
    z_mcn, _, z_acn = lib.min_ground_z_rect(ts, cnx, cnz, 11.5, 34.0, yaw_mr)
    ccn = Vector((*lib.w2l_xy(ts, cnx, cnz), 0.0))
    ab.add_obox(ccn, u_mr, n_mr, -5.75, 5.75, -17.0, 17.0, z_mcn - lib.SKIRT_DEPTH, z_acn + 3.60, M_WHITE, uv=3.5, skip_top=True)
    ab.add_obox(ccn, u_mr, n_mr, -5.95, 5.95, -17.6, 17.2, z_acn + 3.60, z_acn + 4.35, M_GREY, uv=2.8, skip_bottom=False, face_mats={"+z": M_GRAV_D})
    ab.add_ribbon_window(ccn - n_mr * 17.0, -u_mr, -4.6, 4.6, z_mcn - 1.6, z_acn + 3.45, M_THA7, M_ALUM, M_SPAND, mullion_step=1.5, seed=168, floor_idx=0, spandrel_h=0.0, depth=0.20)

    # 4b. KSV Main 2F White Stucco Fitness Block (x=543..562, z=-687..-645)
    kx, kz, kL, kW, kH = 552.5, -666.0, 19.0, 42.0, 8.2
    z_mk, _, z_ak = lib.min_ground_z_rect(ts, kx, kz, kL, kW, yaw_mr)
    ck = Vector((*lib.w2l_xy(ts, kx, kz), 0.0))
    ab.add_obox(ck, u_mr, n_mr, -kL * 0.5, kL * 0.5, -kW * 0.5, kW * 0.5, z_mk - lib.SKIRT_DEPTH, z_ak + kH, M_WHITE, uv=4.0, skip_top=True)
    ab.add_obox(ck, u_mr, n_mr, -kL * 0.5 - 0.06, kL * 0.5 + 0.06, -kW * 0.5 - 0.06, kW * 0.5 + 0.06, z_ak + 3.65, z_ak + 4.45, M_LGREY, uv=3.0, skip_top=True, skip_bottom=False)
    ab.add_parapet_roof(ck, u_mr, n_mr, -kL * 0.5, kL * 0.5, -kW * 0.5, kW * 0.5, z_ak + kH, M_GRAV_D, M_WHITE, M_GALV, 0.42, 0.35)
    for fl, zf0, zf1 in ((0, z_ak + 0.85, z_ak + 3.25), (1, z_ak + 4.80, z_ak + 7.10)):
        ab.add_ribbon_window(ck + u_mr * (kL * 0.5), -n_mr, -kW * 0.44, kW * 0.44, (z_mk - 1.6 if fl == 0 else zf0), zf1, M_THA7, M_ALUM, M_SPAND, mullion_step=2.1, seed=170, floor_idx=fl, depth=0.20)
    ab.add_ribbon_window(ck - n_mr * (kW * 0.5), -u_mr, -kL * 0.44, kL * 0.44, z_ak + 4.80, z_ak + 7.10, M_THA7, M_ALUM, M_SPAND, mullion_step=1.9, seed=171, floor_idx=1, depth=0.20)

    # 4c. Projecting 1F Glazed Aluminum Entrance Vestibule facing Altenritter Strasse (west/step_18.png center!)
    vx, vz, vL, vW, vH = 554.5, -689.5, 21.4, 5.8, 4.38
    cv = Vector((*lib.w2l_xy(ts, vx, vz), 0.0))
    ab.add_obox(cv, u_mr, n_mr, -vL * 0.5, vL * 0.5, -vW * 0.5, vW * 0.5, z_mk - lib.SKIRT_DEPTH, z_ak + 3.60, M_WHITE, uv=3.0, skip_top=True)
    ab.add_obox(cv, u_mr, n_mr, -vL * 0.5 - 0.45, vL * 0.5 + 0.45, -vW * 0.5 - 0.55, vW * 0.5 + 0.1, z_ak + 3.60, z_ak + vH, M_LGREY, uv=2.5, skip_bottom=False, face_mats={"+z": M_GRAV_D, "-z": M_WHITE})
    ab.add_ribbon_window(cv - n_mr * (vW * 0.5), -u_mr, -vL * 0.46, vL * 0.46, z_mk - 1.6, z_ak + 3.48, M_THA7, M_ALUM, M_SPAND, mullion_step=1.70, seed=175, floor_idx=0, spandrel_h=0.0, depth=0.20)
    # Corner trim fins & threshold plinth on KSV entrance vestibule corners
    for _vx_c in (-vL * 0.5 - 0.42, vL * 0.5 + 0.42):
        ab.add_obox(cv + u_mr * _vx_c, u_mr, n_mr, -0.09, 0.09, -vW * 0.5 - 0.56, -vW * 0.5 - 0.42, z_mk - 0.4, z_ak + vH + 0.02, M_GALV, uv=1.5)
    ab.add_obox(cv - n_mr * (vW * 0.5 + 0.58), u_mr, n_mr, -vL * 0.5 - 0.42, vL * 0.5 + 0.42, -0.22, 0.22, z_mk - 0.20, z_ak + 0.16, M_PLINTH, uv=1.8)

    def pt_v(x, y, z):
        return cv + u_mr * x + n_mr * y + UP * z

    ab.add_sign_quad(
        pt_v(3.8, -vW * 0.5 - 0.58, z_ak + 3.64), pt_v(-3.8, -vW * 0.5 - 0.58, z_ak + 3.64),
        pt_v(-3.8, -vW * 0.5 - 0.58, z_ak + 4.34), pt_v(3.8, -vW * 0.5 - 0.58, z_ak + 4.34),
        "ksv_fascia", M_SIGNS,
    )

    # 4d. KSV South Gym Extension overlooking red tartan court
    sgx, sgz, sgL, sgW, sgH = 554.5, -638.8, 18.4, 13.0, 8.9
    z_msg, _, z_asg = lib.min_ground_z_rect(ts, sgx, sgz, sgL, sgW, yaw_mr)
    csg = Vector((*lib.w2l_xy(ts, sgx, sgz), 0.0))
    ab.add_obox(csg, u_mr, n_mr, -sgL * 0.5, sgL * 0.5, -sgW * 0.5, sgW * 0.5, z_msg - lib.SKIRT_DEPTH, z_asg + sgH, M_WHITE, uv=4.0, skip_top=True)
    ab.add_parapet_roof(csg, u_mr, n_mr, -sgL * 0.5, sgL * 0.5, -sgW * 0.5, sgW * 0.5, z_asg + sgH, M_CREAM, M_WHITE, M_GALV, 0.45, 0.35)
    ab.add_ribbon_window(csg + n_mr * (sgW * 0.5), u_mr, -sgL * 0.42, sgL * 0.42, z_asg + 5.2, z_asg + 7.4, M_THA7, M_DARKF, M_SPAND, mullion_step=2.0, seed=178, floor_idx=1, depth=0.20)
    ab.add_ribbon_window(csg + u_mr * (sgL * 0.5), -n_mr, -sgW * 0.40, sgW * 0.40, z_asg + 5.2, z_asg + 7.4, M_THA7, M_DARKF, M_SPAND, mullion_step=2.0, seed=179, floor_idx=1, depth=0.20)
    # 4e. Corrected per-wing KSV Sportwelt collision boxes matching the exact geometry footprints:
    # - Main 2F fitness block (comp 23 actual center 552.5,-666.0, size 20.1 x 42.5 x 11.5)
    # - South gym extension (comp 25 at 554.5,-638.8, 18.7 x 13.5 x 12.5)
    # - Low 1F glazed link wing & projecting entrance vestibule
    lib.add_collision(coll, "z2_ksv_sportwelt", "building", kx, kz, kL, kW, yaw_mr, ts.anc_y + z_ak, kH + 0.95)
    lib.add_collision(coll, "z2_ksv_south_gym_extension", "building", sgx, sgz, sgL, sgW, yaw_mr, ts.anc_y + z_asg, sgH + 0.95)
    lib.add_collision(coll, "z2_ksv_link_wing", "building", cnx, cnz, 11.6, 34.0, yaw_mr, ts.anc_y + z_acn, 4.4)
    lib.add_collision(coll, "z2_ksv_entrance_vestibule", "structure", vx, vz, vL, vW, yaw_mr, ts.anc_y + z_ak, 4.4)


def main():
    lib.reset_scene()
    ts = fsu.FSBSurfaceSampler(lib.TILES, ANCHOR_X, ANCHOR_Z, roi=(235.0, 580.0, -730.0, -595.0), cell_size=5.0)
    ab = lib.ArchBuilder()
    mb = lib.MaterialBank()
    collisions = []

    build_aquapark(ab, mb, ts, collisions)
    build_max_riegel_and_ksv(ab, mb, ts, collisions)

    meta = lib.export_z2_glb("bz_z2_aquapark_ksv_riegel", ab, mb.mats, ANCHOR_X, ANCHOR_Z, RADIUS, collisions=collisions)
    print(f"GLB 1 complete: {meta['size_mib']} MiB, {len(collisions)} collision boxes")


if __name__ == "__main__":
    main()
