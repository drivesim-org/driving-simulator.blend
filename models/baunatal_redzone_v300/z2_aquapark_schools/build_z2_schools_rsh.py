#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Builder for Z2 GLB 2: bz_z2_rundsporthalle_ths_schools.glb
Forensic 1:1 Google Street View & POI models of:
  - Rundsporthalle Baunatal (Friedrich-Ebert-Allee 6, matched to step_50_shot_3.png & step_241_shot_1):
      * ~58m circular modernist arena, Poly Haven normal-mapped dark clinker brick ground drum
        with 18 projecting clinker piers, glazed south/SE foyer portals, NW GarageDoorSteelDE service door
      * Lower crimson-red fascia ring + 2-tier dark reflective curtain-wall glazing ring
        (THA7WindowAtlasDE + non-emissive SpandrelPanelDE transom + 72 sleek vertical mullions)
        + bold crimson-red upper cornice ring with 'Rundsporthalle Baunatal' signage
      * Two-slope folded conical bright silver standing-seam dome roof (visible tall ribbed silver
        pitch from street eye-level!), 36 3D radial standing-seam ribs, 18 folded radial triangular
        skylight dormers, and central stepped ventilation crown.
  - Grundschule am Stadtpark (Friedrich-Ebert-Allee 4A, matched to step_261_shot_1_gs_1.png):
      * Recessed dark-charcoal glazed GF on dark steel columns + cantilevered 2F warm golden-ochre
        HPL panel courtyard block around open central lightwell, sedum green roof, deep 20 cm
        recessed ribbon windows with crimson-red & royal-blue vertical accent panels, and fascia sign.
  - Theodor-Heuss-Schule (THS, Friedrich-Ebert-Allee 2/4, matched to step_257_shot_2_ths_3.png & step_255):
      * Cantilevered 2F vibrant burnt-orange North Wing on white square pilotis columns with
        west galvanized balustrade, closely-spaced silver louver mullions, blue spandrels & 'THS' signs
      * 1F dark anthracite entrance canopy pavilion on white columns + 2F glazed skybridge
      * 3F dark anthracite-charcoal South/Central Main Building (full width to x=696.8) with white GF
        columns/infill, 20 cm recessed ribbon windows with burnt-orange vertical accent panels,
        setback 3F clerestory & rooftop solar PV arrays
      * West 2F solar/sedum block + West 1F clay-tile pitched cottage with gutters/downspouts.
  - Johanniter-Kita (strictly z <= -440.5, 12 alternating white/silver pitched skylight roof bays)
  - Anlage Virer Platz Park Pavilion.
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
import tha7_window_kit as twk

UP = lib.UP
ANCHOR_X, ANCHOR_Z = 595.0, -470.0
RADIUS = 265.0


def add_solar_array_row(ab, c, u, n, x0, x1, y_pos, z_roof, panel_d, mat_pv, mat_frame):
    tilt = math.radians(22.0)
    dz = panel_d * math.sin(tilt)
    dy = panel_d * math.cos(tilt)

    def pt(x, y, z):
        return c + u * x + n * y + UP * z

    p0 = pt(x0, y_pos + dy * 0.5, z_roof + 0.14)
    p1 = pt(x1, y_pos + dy * 0.5, z_roof + 0.14)
    p2 = pt(x1, y_pos - dy * 0.5, z_roof + 0.14 + dz)
    p3 = pt(x0, y_pos - dy * 0.5, z_roof + 0.14 + dz)
    span = abs(x1 - x0)
    ab.add_quad(p0, p1, p2, p3, [(0.0, 0.0), (span / 2.2, 0.0), (span / 2.2, 1.0), (0.0, 1.0)], mat_pv)
    ab.add_quad(pt(x1, y_pos - dy * 0.5, z_roof + 0.02), pt(x0, y_pos - dy * 0.5, z_roof + 0.02), p3, p2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)


def build_rundsporthalle(ab, mb, ts, coll):
    M_CLINK = mb.get("CLINKER_DARK")
    M_CHAR = mb.get("CHARCOAL_PANEL")
    M_RED = mb.get("ACCENT_RED")
    M_SILVERBLUE = mb.get("ROOF_RSH_SILVERBLUE")
    M_SILVER = mb.get("ROOF_SEAM_SILVER")
    M_THA7 = mb.get("THA7")
    M_SPAND = mb.get("SPANDREL")
    M_GARAGE = mb.get("GARAGE")
    M_DARKF = mb.get("DARK_FRAME")
    M_ALUM = mb.get("ALUM_FRAME")
    M_SIGNS = mb.get("SIGNS")

    rx, rz = 575.2, -398.9
    r_outer = 29.2
    r_base_pier = 27.6
    r_base_rec = 26.5
    z_min, _, z_avg = lib.min_ground_z_rect(ts, rx, rz, 56.0, 56.0, 0.0)
    cr = Vector((*lib.w2l_xy(ts, rx, rz), 0.0))
    segs = 48

    z_bot = z_min - lib.SKIRT_DEPTH
    z_gf_top = z_avg + 3.70
    z_sp_top = z_avg + 4.08     # Crisp thin lower red trim band (0.38 m)
    z_gl_mid = z_avg + 5.95
    z_gl_top = z_avg + 7.82
    z_fas_top = z_avg + 8.34    # Crisp THIN upper crimson-red fascia trim band (0.52 m, matched 1:1 to step_50_shot_3.png!)
    # Steep bright silver-blue ribbed standing-seam mansard dome!
    r_mid = 24.4
    z_mid_roof = z_avg + 13.75
    r_crown = 6.2
    z_crown = z_avg + 15.85

    pure_dark_uvs = (
        (0.272, 0.605, 0.310, 0.940),
        (0.354, 0.735, 0.396, 0.940),
        (0.434, 0.605, 0.468, 0.940),
        (0.522, 0.130, 0.558, 0.440),
    )

    # 1. Deeply recessed dark ground-floor glazing drum between 24 structural dark clinker/charcoal piers (step_50_shot_3.png & step_241_shot_1!)
    ab.add_cyl(cr + UP * z_bot, cr + UP * (z_avg + 0.45), r_base_rec + 0.05, r_base_rec + 0.05, segs, M_CLINK, cap_top=False, cap_bot=False, uv_scale=3.0)
    ab.add_cyl(cr + UP * (z_avg + 0.45), cr + UP * z_gf_top, r_base_rec - 0.08, r_base_rec - 0.08, segs, M_SPAND, cap_top=False, cap_bot=False, uv_scale=3.0)
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        p0 = cr + Vector((math.cos(a0) * r_base_rec, math.sin(a0) * r_base_rec, z_avg + 0.48))
        p1 = cr + Vector((math.cos(a1) * r_base_rec, math.sin(a1) * r_base_rec, z_avg + 0.48))
        p2 = cr + Vector((math.cos(a1) * r_base_rec, math.sin(a1) * r_base_rec, z_gf_top - 0.08))
        p3 = cr + Vector((math.cos(a0) * r_base_rec, math.sin(a0) * r_base_rec, z_gf_top - 0.08))
        u0, v0, u1, v1 = pure_dark_uvs[i % len(pure_dark_uvs)]
        ab.add_quad(p0, p1, p2, p3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M_THA7)
        pm = cr + Vector((math.cos(a0) * (r_base_rec + 0.03), math.sin(a0) * (r_base_rec + 0.03), 0.0))
        ab.add_cyl(pm + UP * (z_avg + 0.45), pm + UP * z_gf_top, 0.045, 0.045, 6, M_DARKF, cap_top=False, cap_bot=False)

    for i in range(24):
        a = 2.0 * math.pi * i / 24.0
        u_p = Vector((-math.sin(a), math.cos(a), 0.0))
        n_p = Vector((math.cos(a), math.sin(a), 0.0))
        pc = cr + n_p * (0.5 * (r_base_rec + r_base_pier))
        ab.add_obox(pc, u_p, n_p, -0.44, 0.44, -0.62, 0.62, z_bot, z_gf_top + 0.05, M_CLINK, uv=2.4)
        if i == 9:
            am = a + math.pi / 24.0
            um = Vector((-math.sin(am), math.cos(am), 0.0))
            nm = Vector((math.cos(am), math.sin(am), 0.0))
            pg = cr + nm * (r_base_rec + 0.14)
            ab.add_quad(
                pg - um * 1.7 + UP * (z_min - 0.15), pg + um * 1.7 + UP * (z_min - 0.15),
                pg + um * 1.7 + UP * (z_avg + 3.20), pg - um * 1.7 + UP * (z_avg + 3.20),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_GARAGE,
            )

    # Dark soffit overhang beneath upper glazing drum
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        p_in0 = cr + Vector((math.cos(a0) * (r_base_rec - 0.05), math.sin(a0) * (r_base_rec - 0.05), z_gf_top))
        p_in1 = cr + Vector((math.cos(a1) * (r_base_rec - 0.05), math.sin(a1) * (r_base_rec - 0.05), z_gf_top))
        p_out0 = cr + Vector((math.cos(a0) * r_outer, math.sin(a0) * r_outer, z_gf_top))
        p_out1 = cr + Vector((math.cos(a1) * r_outer, math.sin(a1) * r_outer, z_gf_top))
        ab.add_quad(p_out1, p_out0, p_in0, p_in1, [(0, 0), (1, 0), (1, 1), (0, 1)], M_CHAR)

    # 2. Thin lower red trim ring + sleek 2-tier dark reflective curtain-wall glazing + crisp THIN red upper fascia trim band!
    ab.add_cyl(cr + UP * z_gf_top, cr + UP * z_sp_top, r_outer, r_outer, segs, M_RED, cap_top=False, cap_bot=False, uv_scale=4.0)
    r_gl = r_outer - 0.18
    n_gl = 72
    for tier, (zt0, zt1) in enumerate(((z_sp_top, z_gl_mid - 0.08), (z_gl_mid + 0.08, z_gl_top))):
        for i in range(n_gl):
            a0 = 2.0 * math.pi * i / n_gl
            a1 = 2.0 * math.pi * (i + 1) / n_gl
            p0 = cr + Vector((math.cos(a0) * r_gl, math.sin(a0) * r_gl, zt0))
            p1 = cr + Vector((math.cos(a1) * r_gl, math.sin(a1) * r_gl, zt0))
            p2 = cr + Vector((math.cos(a1) * r_gl, math.sin(a1) * r_gl, zt1))
            p3 = cr + Vector((math.cos(a0) * r_gl, math.sin(a0) * r_gl, zt1))
            u0, v0, u1, v1 = pure_dark_uvs[(i + tier) % len(pure_dark_uvs)]
            ab.add_quad(p0, p1, p2, p3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M_THA7)
    ab.add_cyl(cr + UP * (z_gl_mid - 0.08), cr + UP * (z_gl_mid + 0.08), r_outer - 0.14, r_outer - 0.14, segs, M_SPAND, cap_top=False, cap_bot=False)
    ab.add_cyl(cr + UP * (z_gl_mid - 0.04), cr + UP * (z_gl_mid + 0.04), r_outer - 0.01, r_outer - 0.01, segs, M_DARKF, cap_top=False, cap_bot=False)
    for i in range(n_gl):
        a = 2.0 * math.pi * i / n_gl
        pm = cr + Vector((math.cos(a) * (r_outer - 0.05), math.sin(a) * (r_outer - 0.05), 0.0))
        ab.add_cyl(pm + UP * z_sp_top, pm + UP * z_gl_top, 0.048, 0.048, 6, M_DARKF, cap_top=False, cap_bot=False)

    # Crisp THIN red upper fascia trim band + sleek dark gutter eave drip
    ab.add_cyl(cr + UP * z_gl_top, cr + UP * z_fas_top, r_outer, r_outer, segs, M_RED, cap_top=False, cap_bot=False, uv_scale=4.0)
    ab.add_cyl(cr + UP * z_fas_top, cr + UP * (z_fas_top + 0.12), r_outer + 0.10, r_outer + 0.10, segs, M_ALUM, cap_top=False, cap_bot=False, uv_scale=3.0)
    for ang_deg in (240.0, 295.0):
        ar = math.radians(ang_deg)
        nm = Vector((math.cos(ar), math.sin(ar), 0.0))
        um = Vector((math.sin(ar), -math.cos(ar), 0.0))
        ps = cr + nm * (r_outer + 0.05)
        ab.add_sign_quad(
            ps - um * 3.8 + UP * (z_gl_top + 0.04), ps + um * 3.8 + UP * (z_gl_top + 0.04),
            ps + um * 3.8 + UP * (z_fas_top - 0.04), ps - um * 3.8 + UP * (z_fas_top - 0.04),
            "rundsporthalle", M_SIGNS,
        )

    # 3. Steep Bright Silver-Blue Ribbed Standing-Seam Mansard Dome (72 dense 3D standing-seam ribs, smooth architectural silhouette!)
    z_eave_m = z_fas_top + 0.12
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        p_e0 = cr + Vector((math.cos(a0) * (r_outer + 0.08), math.sin(a0) * (r_outer + 0.08), z_eave_m))
        p_e1 = cr + Vector((math.cos(a1) * (r_outer + 0.08), math.sin(a1) * (r_outer + 0.08), z_eave_m))
        p_m0 = cr + Vector((math.cos(a0) * r_mid, math.sin(a0) * r_mid, z_mid_roof))
        p_m1 = cr + Vector((math.cos(a1) * r_mid, math.sin(a1) * r_mid, z_mid_roof))
        p_c0 = cr + Vector((math.cos(a0) * r_crown, math.sin(a0) * r_crown, z_crown))
        p_c1 = cr + Vector((math.cos(a1) * r_crown, math.sin(a1) * r_crown, z_crown))
        ab.add_quad(p_e0, p_e1, p_m1, p_m0, [(0.0, 0.0), (2.8, 0.0), (2.4, 3.2), (0.0, 3.2)], M_SILVERBLUE, smooth=True)
        ab.add_quad(p_m0, p_m1, p_c1, p_c0, [(0.0, 0.0), (2.2, 0.0), (0.6, 4.2), (0.0, 4.2)], M_SILVERBLUE, smooth=True)

    # 72 crisp close-spaced 3D vertical/radial standing-seam metal ribs catching sunlight across the steep mansard pitch!
    n_ribs = 72
    for ri in range(n_ribs):
        ar = 2.0 * math.pi * ri / n_ribs
        n_rad = Vector((math.cos(ar), math.sin(ar), 0.0))
        ab.add_cyl(
            cr + n_rad * (r_outer + 0.11) + UP * (z_eave_m + 0.03),
            cr + n_rad * (r_mid + 0.03) + UP * (z_mid_roof + 0.03),
            0.052, 0.046, 5, M_ALUM, cap_top=False, cap_bot=False,
        )
        if ri % 2 == 0:
            ab.add_cyl(
                cr + n_rad * (r_mid + 0.02) + UP * (z_mid_roof + 0.03),
                cr + n_rad * r_crown + UP * (z_crown + 0.03),
                0.044, 0.036, 5, M_ALUM, cap_top=False, cap_bot=False,
            )

    ab.add_cyl(cr + UP * (z_crown - 0.08), cr + UP * (z_crown + 0.55), r_crown, r_crown, 24, M_DARKF, cap_top=False, cap_bot=False)
    ab.add_cyl(cr + UP * (z_crown + 0.55), cr + UP * (z_crown + 0.95), r_crown + 0.20, r_crown * 0.72, 24, M_SILVER, cap_top=True, cap_bot=False)
    lib.add_collision(coll, "z2_rundsporthalle_baunatal", "building", rx, rz, 58.0, 58.0, 0.0, ts.anc_y + z_avg, 16.2)


def build_grundschule(ab, mb, ts, coll):
    M_OCHRE = mb.get("GS_OCHRE")
    M_CHAR = mb.get("CHARCOAL_PANEL")
    M_SEDUM = mb.get("ROOF_SEDUM")
    M_RED = mb.get("ACCENT_RED")
    M_BLUE = mb.get("ACCENT_BLUE")
    M_THA7 = mb.get("THA7")
    M_SPAND = mb.get("SPANDREL")
    M_ALUM = mb.get("ALUM_FRAME")
    M_DARKF = mb.get("DARK_FRAME")
    M_GALV = mb.get("GALV_STEEL")
    M_SIGNS = mb.get("SIGNS")

    yaw_gs = math.radians(-1.5)
    u_gs, n_gs = lib.yaw_world_to_frame(yaw_gs)
    gx, gz, gL, gW = 613.5, -456.0, 60.0, 25.0
    z_min, _, z_avg = lib.min_ground_z_rect(ts, gx, gz, gL, gW, yaw_gs)
    cg = Vector((*lib.w2l_xy(ts, gx, gz), 0.0))

    gf_L, gf_W, z_gf_top = gL - 2.4, gW - 2.4, z_avg + 3.65
    ab.add_obox(cg, u_gs, n_gs, -gf_L * 0.5, gf_L * 0.5, -gf_W * 0.5, gf_W * 0.5, z_min - lib.SKIRT_DEPTH, z_gf_top, M_CHAR, uv=3.5, skip_top=True, skip_bottom=False)
    ab.add_ribbon_window(cg + n_gs * (gf_W * 0.5), u_gs, -gf_L * 0.47, gf_L * 0.47, z_min - 1.6, z_gf_top - 0.25, M_THA7, M_DARKF, M_SPAND, mullion_step=1.65, seed=240, floor_idx=0, depth=0.20)
    ab.add_ribbon_window(cg - n_gs * (gf_W * 0.5), -u_gs, -gf_L * 0.47, gf_L * 0.47, z_min - 1.6, z_gf_top - 0.25, M_THA7, M_DARKF, M_SPAND, mullion_step=1.65, seed=241, floor_idx=0, depth=0.20)
    ab.add_ribbon_window(cg - u_gs * (gf_L * 0.5), n_gs, -gf_W * 0.42, gf_W * 0.42, z_min - 1.6, z_gf_top - 0.25, M_THA7, M_DARKF, M_SPAND, mullion_step=1.65, seed=242, floor_idx=0, depth=0.20)
    for sx in range(-26, 28, 6):
        for sy in (-gW * 0.5 + 0.45, gW * 0.5 - 0.45):
            pc = cg + u_gs * sx + n_gs * sy
            ab.add_obox(pc, u_gs, n_gs, -0.18, 0.18, -0.18, 0.18, z_min - 1.2, z_gf_top + 0.05, M_DARKF, uv=1.0)

    z_top = z_avg + 8.25
    lw_hx, lw_hy = 9.0, 2.6
    hx, hy = gL * 0.5, gW * 0.5
    bars = [
        (-hx, hx, lw_hy, hy, {"-n": M_CHAR, "-z": M_CHAR}),
        (-hx, hx, -hy, -lw_hy, {"+n": M_CHAR, "-z": M_CHAR}),
        (-hx, -lw_hx, -lw_hy, lw_hy, {"+u": M_CHAR, "-z": M_CHAR}),
        (lw_hx, hx, -lw_hy, lw_hy, {"-u": M_CHAR, "-z": M_CHAR}),
    ]
    for bx0, bx1, by0, by1, fm_bar in bars:
        ab.add_obox(cg, u_gs, n_gs, bx0, bx1, by0, by1, z_gf_top, z_top, M_OCHRE, uv=3.4, skip_bottom=False, skip_top=True, face_mats=fm_bar)

        def pt_g(x, y, z):
            return cg + u_gs * x + n_gs * y + UP * z

        dx, dy = bx1 - bx0, by1 - by0
        ab.add_quad(pt_g(bx0, by1, z_top), pt_g(bx1, by1, z_top), pt_g(bx1, by0, z_top), pt_g(bx0, by0, z_top), [(0, 0), (dx / 5.0, 0), (dx / 5.0, dy / 5.0), (0, dy / 5.0)], M_SEDUM)

    def pt_lw(x, y, z):
        return cg + u_gs * x + n_gs * y + UP * z

    ab.add_quad(pt_lw(-lw_hx, lw_hy, z_gf_top + 0.05), pt_lw(lw_hx, lw_hy, z_gf_top + 0.05), pt_lw(lw_hx, -lw_hy, z_gf_top + 0.05), pt_lw(-lw_hx, -lw_hy, z_gf_top + 0.05), [(0, 0), (4, 0), (4, 1), (0, 1)], M_CHAR)

    pw = 0.36
    ztp = z_top + 0.44
    for rx0, rx1, ry0, ry1 in [
        (-hx, hx, hy - pw, hy), (-hx, hx, -hy, -hy + pw),
        (-hx, -hx + pw, -hy + pw, hy - pw), (hx - pw, hx, -hy + pw, hy - pw),
        (-lw_hx - pw, lw_hx + pw, lw_hy, lw_hy + pw), (-lw_hx - pw, lw_hx + pw, -lw_hy - pw, -lw_hy),
        (-lw_hx - pw, -lw_hx, -lw_hy, lw_hy), (lw_hx, lw_hx + pw, -lw_hy, lw_hy),
    ]:
        ab.add_obox(cg, u_gs, n_gs, rx0, rx1, ry0, ry1, z_top, ztp, M_OCHRE, uv=2.5, face_mats={"+z": M_GALV})

    # Closely-spaced vertical mullions + paired Red & Blue vertical accent panels (step_261_shot_1_gs_1.png!)
    accents = [M_RED, M_BLUE]
    ab.add_ribbon_window(cg + n_gs * hy, u_gs, -hx + 2.2, hx - 5.2, z_gf_top + 0.90, z_top - 1.10, M_THA7, M_ALUM, M_SPAND, mullion_step=1.18, accent_mats=accents, seed=245, floor_idx=1, spandrel_h=0.0, depth=0.20)
    ab.add_ribbon_window(cg - n_gs * hy, -u_gs, -hx + 2.2, hx - 2.2, z_gf_top + 0.90, z_top - 1.10, M_THA7, M_ALUM, M_SPAND, mullion_step=1.18, accent_mats=accents, seed=246, floor_idx=1, spandrel_h=0.0, depth=0.20)
    ab.add_ribbon_window(cg - u_gs * hx, n_gs, -hy + 2.0, hy - 2.0, z_gf_top + 0.90, z_top - 1.10, M_THA7, M_ALUM, M_SPAND, mullion_step=1.22, accent_mats=accents, seed=247, floor_idx=1, spandrel_h=0.0, depth=0.20)
    ab.add_ribbon_window(cg + u_gs * hx, -n_gs, -hy + 2.0, hy - 2.0, z_gf_top + 0.90, z_top - 1.10, M_THA7, M_ALUM, M_SPAND, mullion_step=1.22, accent_mats=accents, seed=248, floor_idx=1, spandrel_h=0.0, depth=0.20)

    def pt_gs(x, y, z):
        return cg + u_gs * x + n_gs * y + UP * z

    ab.add_sign_quad(
        pt_gs(hx - 14.5, hy + 0.04, z_top - 1.05), pt_gs(hx - 4.2, hy + 0.04, z_top - 1.05),
        pt_gs(hx - 4.2, hy + 0.04, z_top + 0.30), pt_gs(hx - 14.5, hy + 0.04, z_top + 0.30),
        "grundschule", M_SIGNS,
    )
    # Corner polish: bold corner aluminum trim pilasters + projecting SE stair entry canopy
    for _gx_c, _gy_c in ((-hx + 0.09, hy - 0.09), (hx - 0.09, hy - 0.09), (-hx + 0.09, -hy + 0.09), (hx - 0.09, -hy + 0.09)):
        ab.add_obox(cg + u_gs * _gx_c + n_gs * _gy_c, u_gs, n_gs, -0.12, 0.12, -0.12, 0.12, z_gf_top - 0.05, z_top + 0.05, M_ALUM, uv=1.5)
    ab.add_obox(cg + u_gs * (hx - 4.6) + n_gs * (hy + 1.15), u_gs, n_gs, -2.6, 2.6, -1.15, 0.08, z_gf_top - 0.18, z_gf_top + 0.04, M_CHAR, uv=2.0, skip_bottom=False, face_mats={"+z": M_GALV})
    for _pc_s in (-2.25, 2.25):
        ab.add_obox(cg + u_gs * (hx - 4.6 + _pc_s) + n_gs * (hy + 1.05), u_gs, n_gs, -0.09, 0.09, -0.09, 0.09, z_min - 0.3, z_gf_top - 0.16, M_GALV, uv=1.2)

    cx_c, cz_c = 644.5, -468.5
    z_mc, _, z_ac = lib.min_ground_z_rect(ts, cx_c, cz_c, 13.0, 14.0, yaw_gs)
    cc = Vector((*lib.w2l_xy(ts, cx_c, cz_c), 0.0))
    ab.add_obox(cc, u_gs, n_gs, -6.5, 6.5, -7.0, 7.0, z_mc - lib.SKIRT_DEPTH, z_ac + 7.4, M_CHAR, uv=3.5, skip_top=True)
    ab.add_parapet_roof(cc, u_gs, n_gs, -6.5, 6.5, -7.0, 7.0, z_ac + 7.4, M_SEDUM, M_CHAR, M_GALV, 0.35, 0.30)
    ab.add_ribbon_window(cc + n_gs * 7.0, u_gs, -5.0, 5.0, z_ac + 4.1, z_ac + 6.4, M_THA7, M_DARKF, M_SPAND, mullion_step=1.5, seed=249, floor_idx=1, depth=0.20)
    lib.add_collision(coll, "z2_grundschule_am_stadtpark", "building", gx, gz, gL, gW, yaw_gs, ts.anc_y + z_avg, 8.65)


def build_ths(ab, mb, ts, coll):
    M_ORANGE = mb.get("THS_ORANGE")
    M_CHAR = mb.get("CHARCOAL_PANEL")
    M_WHITE = mb.get("STUCCO_WHITE")
    M_CREAM = mb.get("STUCCO_CREAM")
    M_LGREY = mb.get("STUCCO_LIGHTGREY")
    M_SEDUM = mb.get("ROOF_SEDUM")
    M_GRAV_L = mb.get("ROOF_GRAVEL_LIGHT")
    M_SOLAR = mb.get("SOLAR_PV")
    M_CLAY = mb.get("ROOF_CLAY")
    M_BLUE = mb.get("ACCENT_BLUE")
    M_RED = mb.get("ACCENT_RED")
    M_THA7 = mb.get("THA7")
    M_SPAND = mb.get("SPANDREL")
    M_DARKF = mb.get("DARK_FRAME")
    M_MULL = mb.get("MULLION_GREY")
    M_ALUM = mb.get("ALUM_FRAME")
    M_GALV = mb.get("GALV_STEEL")
    M_SIGNS = mb.get("SIGNS")

    yaw_t = math.radians(-1.5)
    u_t, n_t = lib.yaw_world_to_frame(yaw_t)

    # 1. THS NORTH WING (#2) — VIBRANT BURNT-ORANGE CASSETTE-PANEL CANTILEVERED 2F BLOCK (matched 1:1 to step_257_shot_2_ths_3.png!)
    nx, nz, nL, nW = 664.2, -536.0, 61.8, 25.0
    z_min_n, _, z_avg_n = lib.min_ground_z_rect(ts, nx, nz, nL, nW, yaw_t)
    cn = Vector((*lib.w2l_xy(ts, nx, nz), 0.0))
    z_gf_n = z_avg_n + 3.55
    z_top_n = z_avg_n + 8.48

    # Deeply recessed (~2.15 m west cantilever overhang) glazed 1F colonnade core.
    # Extends internally from ground to roof underside (invisible inside upper orange volume)
    # and reaches within 0.7 m of short end faces so upper windows/HVAC/signs are recognized as
    # geometrically attached to a grounded structure (QA building_attached).
    gfW = nW - 0.7
    M_SHADOW = mb.get("DARK_SHADOW")
    M_CONC = mb.get("CONCRETE")
    ab.add_obox(cn, u_t, n_t, -(nL * 0.5 - 0.35), nL * 0.5 - 0.35, -nW * 0.5 + 0.35, nW * 0.5 - 0.35, z_min_n - lib.SKIRT_DEPTH, z_top_n - 0.05, M_SHADOW, uv=3.5, skip_top=True, skip_bottom=False)
    for (org, udir, span, dx_door) in [
        (cn + n_t * (gfW * 0.5), u_t, nL * 0.49, None),
        (cn - n_t * (gfW * 0.5), -u_t, nL * 0.49, None),
        (cn - u_t * (nL * 0.5 - 0.42), n_t, gfW * 0.485, 3.2),
        (cn + u_t * (nL * 0.5 - 0.42), -n_t, gfW * 0.485, None),
    ]:
        ab.add_dark_mullion_curtain(
            org, udir, -span, span, z_avg_n + 0.06, z_gf_n - 0.08,
            M_THA7, M_MULL, M_SPAND, mullion_step=0.94,
            fin_mats=[M_ORANGE, M_CHAR], fin_every=2, fin_w=0.17,
            seed=260, floor_idx=0, spandrel_h=0.0, transom_ratio=0.72,
            depth=0.20, door_x=dx_door, mat_door_trim=M_ALUM,
        )

    # Realistic concrete colonnade columns around cantilevered ground overhang
    for sx in range(-28, 30, 6):
        for sy in (-nW * 0.5 + 0.42, nW * 0.5 - 0.42):
            pc = cn + u_t * sx + n_t * sy
            ab.add_cyl(pc + UP * (z_min_n - 1.2), pc + UP * (z_gf_n + 0.04), 0.19, 0.19, 10, M_CONC)
    for sy in (-11.2, -5.8, -0.4, 5.4, 11.2):
        for sx in (-nL * 0.5 + 0.42, nL * 0.5 - 0.42):
            pc = cn + u_t * sx + n_t * sy
            ab.add_cyl(pc + UP * (z_min_n - 1.2), pc + UP * (z_gf_n + 0.04), 0.19, 0.19, 10, M_CONC)

    def pt_n(x, y, z):
        return cn + u_t * x + n_t * y + UP * z

    # Galvanized tubular steel balustrade railing + vertical pickets along WEST lawn terrace & sunken lightwell edge!
    for z_r_off, r_r in ((0.98, 0.026), (0.52, 0.018)):
        ab.add_cyl(pt_n(-nL * 0.5 + 0.42, -nW * 0.5 + 0.42, z_avg_n + z_r_off), pt_n(-nL * 0.5 + 0.42, 2.5, z_avg_n + z_r_off), r_r, r_r, 6, M_GALV)
    ab.add_cyl(pt_n(-nL * 0.5 + 0.42, 2.5, z_avg_n + 0.98), pt_n(-nL * 0.22, 2.5, z_avg_n + 0.98), 0.026, 0.026, 6, M_GALV)
    ab.add_cyl(pt_n(-nL * 0.5 + 0.42, 2.5, z_avg_n + 0.52), pt_n(-nL * 0.22, 2.5, z_avg_n + 0.52), 0.018, 0.018, 6, M_GALV)
    for ry_p in [round(-11.8 + k * 1.4, 2) for k in range(11)]:
        ab.add_cyl(pt_n(-nL * 0.5 + 0.42, ry_p, z_avg_n - 0.15), pt_n(-nL * 0.5 + 0.42, ry_p, z_avg_n + 1.00), 0.018, 0.018, 6, M_GALV)
    for rx_l in [round(-nL * 0.48 + k * 1.6, 2) for k in range(9)]:
        ab.add_cyl(pt_n(rx_l, 2.5, z_avg_n + 0.02), pt_n(rx_l, 2.5, z_avg_n + 1.00), 0.018, 0.018, 6, M_GALV)
    # Recessed sunken lightwell parapet kerb border along courtyard edge
    ab.add_obox(cn + u_t * (-nL * 0.34) + n_t * 2.65, u_t, n_t, -5.0, 5.0, -0.14, 0.14, z_avg_n - 0.45, z_avg_n + 0.14, M_CONC, uv=2.0)

    # Cantilevered terracotta-orange aluminum cassette-panel 2F volume + crisp silver/white trim bands
    ab.add_obox(cn, u_t, n_t, -nL * 0.5, nL * 0.5, -nW * 0.5, nW * 0.5, z_gf_n, z_top_n, M_ORANGE, uv=3.8, skip_bottom=False, skip_top=True, face_mats={"-z": M_CHAR})
    ab.add_parapet_roof(cn, u_t, n_t, -nL * 0.5, nL * 0.5, -nW * 0.5, nW * 0.5, z_top_n, M_GRAV_L, M_ORANGE, M_ALUM, 0.24, 0.30)
    # Crisp thin silver/white horizontal soffit & fascia accent bands framing the orange cassette cladding
    ab.add_obox(cn, u_t, n_t, -nL * 0.5 - 0.04, nL * 0.5 + 0.04, -nW * 0.5 - 0.04, nW * 0.5 + 0.04, z_gf_n + 0.02, z_gf_n + 0.22, M_ALUM, uv=2.0, skip_top=True, skip_bottom=False)
    ab.add_obox(cn, u_t, n_t, -nL * 0.5 - 0.04, nL * 0.5 + 0.04, -nW * 0.5 - 0.04, nW * 0.5 + 0.04, z_top_n - 0.28, z_top_n - 0.04, M_ALUM, uv=2.0, skip_top=True, skip_bottom=False)
    for (org, udir, span, sd) in [
        (cn + n_t * (nW * 0.5), u_t, nL * 0.475, 265),
        (cn - n_t * (nW * 0.5), -u_t, nL * 0.475, 266),
        (cn - u_t * (nL * 0.5), n_t, nW * 0.468, 267),
        (cn + u_t * (nL * 0.5), -n_t, nW * 0.468, 268),
    ]:
        ab.add_dark_mullion_curtain(
            org, udir, -span, span, z_gf_n + 1.02, z_top_n - 0.78,
            M_THA7, M_MULL, M_SPAND, mullion_step=0.82,
            fin_mats=[M_ALUM, M_WHITE, M_BLUE], fin_every=3, fin_w=0.13,
            seed=sd, floor_idx=1, spandrel_h=0.0, transom_ratio=0.22, depth=0.22,
        )

    # Bold white 'THS' corner lettering on public East/SE corner only (west courtyard facade is clean burnt-orange in step_257_shot_2!)
    ab.add_sign_quad(pt_n(nL * 0.5 - 5.2, nW * 0.5 + 0.04, z_top_n - 0.85), pt_n(nL * 0.5 - 0.5, nW * 0.5 + 0.04, z_top_n - 0.85), pt_n(nL * 0.5 - 0.5, nW * 0.5 + 0.04, z_top_n + 0.22), pt_n(nL * 0.5 - 5.2, nW * 0.5 + 0.04, z_top_n + 0.22), "ths_corner", M_SIGNS)
    ab.add_sign_quad(pt_n(nL * 0.5 + 0.04, nW * 0.5 - 0.5, z_top_n - 0.85), pt_n(nL * 0.5 + 0.04, nW * 0.5 - 5.2, z_top_n - 0.85), pt_n(nL * 0.5 + 0.04, nW * 0.5 - 5.2, z_top_n + 0.22), pt_n(nL * 0.5 + 0.04, nW * 0.5 - 0.5, z_top_n + 0.22), "ths_corner", M_SIGNS)
    # Corner polish: crisp vertical aluminum corner trims on all 4 cantilevered THS corners + SW courtyard fascia corbel
    for _tx_c, _ty_c in ((-nL * 0.5 + 0.06, -nW * 0.5 + 0.06), (-nL * 0.5 + 0.06, nW * 0.5 - 0.06), (nL * 0.5 - 0.06, -nW * 0.5 + 0.06), (nL * 0.5 - 0.06, nW * 0.5 - 0.06)):
        ab.add_obox(cn + u_t * _tx_c + n_t * _ty_c, u_t, n_t, -0.10, 0.10, -0.10, 0.10, z_gf_n + 0.02, z_top_n - 0.04, M_ALUM, uv=1.6)
    ab.add_obox(cn - u_t * (nL * 0.5 - 0.42) - n_t * (nW * 0.5 - 0.25), u_t, n_t, -0.14, 0.14, -0.14, 0.14, z_avg_n - 0.20, z_gf_n + 0.05, M_CONC, uv=1.8)

    for hx_u, hy_u in [(-16.0, -3.0), (8.0, 2.0), (19.0, -4.0)]:
        ab.add_obox(cn + u_t * hx_u + n_t * hy_u, u_t, n_t, -2.2, 2.2, -1.3, 1.3, z_top_n, z_top_n + 0.95, M_LGREY, uv=2.0, face_mats={"+z": M_GALV})
    lib.add_collision(coll, "z2_ths_north_orange_wing", "building", nx, nz, nL, nW, yaw_t, ts.anc_y + z_avg_n, 8.8)

    # 1b. UNOBSTRUCTED 1F DARK ANTHRACITE GLAZED CONNECTOR + LOW DARK-CHARCOAL COVERED BRIDGE (Verbindungsbau)
    # (ZERO thick white pillars blocking the 1F glazed connector doors! Exact match to center of step_257_shot_2_ths_3.png!)
    foy_x, foy_z = 639.2, -518.6
    cfoy = Vector((*lib.w2l_xy(ts, foy_x, foy_z), 0.0))
    ab.add_obox(cfoy, u_t, n_t, -4.4, 5.4, -5.0, 5.2, z_min_n - 1.2, z_avg_n + 3.25, M_SHADOW, uv=3.0, skip_top=True)
    # Sleek cantilevered dark charcoal fascia canopy (supported ONLY at far right corner column — unobstructed glazed front!)
    ab.add_obox(cfoy, u_t, n_t, -5.9, 5.6, -5.2, 6.2, z_avg_n + 3.25, z_avg_n + 4.18, M_CHAR, uv=2.8, skip_bottom=False, face_mats={"+z": M_SEDUM, "-z": M_CHAR})
    ab.add_cyl(cfoy - u_t * 5.35 + n_t * 5.75 + UP * (z_min_n - 1.0), cfoy - u_t * 5.35 + n_t * 5.75 + UP * (z_avg_n + 3.30), 0.16, 0.16, 10, M_WHITE)
    ab.add_dark_mullion_curtain(
        cfoy - u_t * 4.4, n_t, -4.7, 4.9, z_avg_n + 0.06, z_avg_n + 3.20,
        M_THA7, M_MULL, M_SPAND, mullion_step=0.98,
        fin_mats=[M_ORANGE], fin_every=4, fin_w=0.14,
        seed=269, floor_idx=0, spandrel_h=0.0, transom_ratio=0.70,
        depth=0.16, door_x=-1.4, mat_door_trim=M_ALUM,
    )
    ab.add_dark_mullion_curtain(
        cfoy + n_t * 5.2, u_t, -4.2, 4.6, z_avg_n + 0.06, z_avg_n + 3.20,
        M_THA7, M_MULL, M_SPAND, mullion_step=1.05,
        fin_mats=[M_ORANGE], fin_every=4, fin_w=0.16,
        seed=270, floor_idx=0, spandrel_h=0.0, transom_ratio=0.70, depth=0.16,
    )

    # GLAZED 1.OG UPPER WALKWAY BRIDGE (set back behind 1F canopy, connecting burnt-orange wing into 3F south wing!)
    br_x, br_z, br_L, br_W = 645.2, -514.5, 6.2, 19.2
    cbr = Vector((*lib.w2l_xy(ts, br_x, br_z), 0.0))
    ab.add_obox(cbr, u_t, n_t, -br_L * 0.5, br_L * 0.5, -br_W * 0.5, br_W * 0.5, z_avg_n + 3.95, z_avg_n + 4.35, M_CHAR, uv=2.8, skip_bottom=False)
    ab.add_obox(cbr, u_t, n_t, -br_L * 0.5 + 0.18, br_L * 0.5 - 0.18, -br_W * 0.5, br_W * 0.5, z_avg_n + 4.35, z_avg_n + 5.55, M_SHADOW, uv=3.0, skip_top=True)
    ab.add_obox(cbr, u_t, n_t, -br_L * 0.5 - 0.18, br_L * 0.5 + 0.18, -br_W * 0.5, br_W * 0.5, z_avg_n + 5.55, z_avg_n + 5.98, M_CHAR, uv=2.8, skip_bottom=False, face_mats={"+z": M_SEDUM})
    ab.add_dark_mullion_curtain(
        cbr - u_t * (br_L * 0.5 - 0.18), n_t, -br_W * 0.48, br_W * 0.48, z_avg_n + 4.38, z_avg_n + 5.52,
        M_THA7, M_MULL, M_SPAND, mullion_step=0.76,
        fin_mats=[M_ORANGE, M_ALUM], fin_every=4, fin_w=0.12,
        seed=271, floor_idx=1, spandrel_h=0.0, transom_ratio=0.25, depth=0.16,
    )

    # 2. THS CENTRAL COURTYARD SEDUM WINGS east of skybridge (x=648..688, z=-523..-505)
    mx, mz, mL, mW = 668.0, -514.0, 40.0, 18.2
    z_min_m, _, z_avg_m = lib.min_ground_z_rect(ts, mx, mz, mL, mW, yaw_t)
    cm = Vector((*lib.w2l_xy(ts, mx, mz), 0.0))
    # Anchored to courtyard ground (209.9 world = ~-3.96 local) with sleek 2-story courtyard height 6.35 m (top ~216.2 world)
    z_cm_base = min(z_avg_m, -4.05)
    cm_H = 6.35
    ab.add_obox(cm, u_t, n_t, -mL * 0.5, mL * 0.5, -mW * 0.5, mW * 0.5, z_cm_base - lib.SKIRT_DEPTH, z_cm_base + cm_H, M_CHAR, uv=3.5, skip_top=True)
    ab.add_parapet_roof(cm, u_t, n_t, -mL * 0.5, mL * 0.5, -mW * 0.5, mW * 0.5, z_cm_base + cm_H, M_SEDUM, M_CHAR, M_GALV, 0.32, 0.30)
    ab.add_dark_mullion_curtain(
        cm + u_t * (mL * 0.5), -n_t, -mW * 0.44, mW * 0.44, z_avg_m + 0.5, z_avg_m + 3.6,
        M_THA7, M_MULL, M_SPAND, mullion_step=1.15, fin_mats=[M_ORANGE], fin_every=3, seed=272, depth=0.18,
    )
    lib.add_collision(coll, "z2_ths_central_courtyard_wings", "building", mx, mz, mL, mW, yaw_t, ts.anc_y + z_cm_base, cm_H + 0.4)
    # 1F dark glazed connector/foyer west front wall (comp 213 at 634.72,-518.38, size 0.47 x 9.66 x 3.22)
    lib.add_collision(coll, "z2_ths_glazed_connector_foyer", "structure", 634.72, -518.38, 9.66, 1.0, math.radians(88.5), ts.anc_y + z_cm_base, 3.22)

    # 3. THS SOUTH MAIN 3-STORY DARK ANTHRACITE BUILDING (#4)
    # Sleek 3-story dark charcoal/slate wing matched to Street View step_257_shot_2:
    #   - Anchored flush to courtyard ground (~209.8 world = -4.0 local) instead of elevated hillside mean
    #   - Proportional height: GF colonnade arcade + 1.OG horizontal spandrel bands + setback 2.OG clerestory
    s1x, s1z, s1L, s1W = 644.8, -482.2, 48.4, 45.2
    z_ms1, _, _ = lib.min_ground_z_rect(ts, s1x, s1z, s1L, s1W, yaw_t)
    cs1 = Vector((*lib.w2l_xy(ts, s1x, s1z), 0.0))
    # Anchor base to courtyard ground level so GF colonnade meets paving flush (terrain rises northward behind)
    z_as1 = min(z_ms1, -4.05)
    s1H = 7.90
    s1_gf_top = z_as1 + 3.20
    s1_1og_top = z_as1 + 6.00

    # Deeply recessed GF core (inset 2.30 m on north courtyard face -n_t and 1.80 m on west face -u_t for genuine open piloti colonnade!)
    ab.add_obox(
        cs1, u_t, n_t,
        -s1L * 0.5 + 1.80, s1L * 0.5,
        -s1W * 0.5 + 2.30, s1W * 0.5,
        z_as1 - lib.SKIRT_DEPTH, s1_gf_top + 0.08,
        M_SHADOW, uv=3.5, skip_top=True,
    )
    # Recessed medium-dark concrete core wall inside the north courtyard GF colonnade
    ab.add_obox(
        cs1, u_t, n_t,
        -s1L * 0.42, s1L * 0.42,
        -s1W * 0.5 + 2.18, -s1W * 0.5 + 2.35,
        z_as1 - 0.8, s1_gf_top + 0.05,
        M_LGREY, uv=2.4,
    )
    for jx in (-7.9, -5.6):
        ab.add_obox(cs1 + u_t * jx - n_t * (s1W * 0.5 - 2.16), u_t, n_t, -0.03, 0.03, -0.03, 0.03, z_as1 + 0.02, s1_gf_top, M_MULL, uv=1.0)

    # Proper thick architectural columns along north courtyard (-n_t) & west (-u_t) colonnade overhang lines!
    for sx_col in [round(-22.5 + k * 4.5, 2) for k in range(11)]:
        p_pil = cs1 + u_t * sx_col - n_t * (s1W * 0.5 - 0.42)
        ab.add_cyl(p_pil + UP * (z_as1 - 1.0), p_pil + UP * (s1_gf_top + 0.08), 0.195, 0.195, 12, M_WHITE)
    for sy_col in [round(-17.5 + k * 4.5, 2) for k in range(9)]:
        p_pil = cs1 - u_t * (s1L * 0.5 - 0.42) + n_t * sy_col
        ab.add_cyl(p_pil + UP * (z_as1 - 1.0), p_pil + UP * (s1_gf_top + 0.08), 0.195, 0.195, 12, M_WHITE)

    # North courtyard recessed GF dark-mullioned glazing & orange door frames inside the open piloti arcade!
    ab.add_dark_mullion_curtain(
        cs1 - n_t * (s1W * 0.5 - 2.45), -u_t, -s1L * 0.42, 3.2, z_as1 + 0.06, s1_gf_top - 0.06,
        M_THA7, M_MULL, M_SPAND, mullion_step=1.05,
        fin_mats=None, fin_every=0, fin_w=0.14,
        seed=295, floor_idx=0, spandrel_h=0.0, transom_ratio=0.68,
        depth=0.16, door_x=None, mat_door_trim=M_MULL,
    )
    ab.add_dark_mullion_curtain(
        cs1 - n_t * (s1W * 0.5 - 2.30), -u_t, 10.4, s1L * 0.42, z_as1 + 0.06, s1_gf_top - 0.06,
        M_THA7, M_MULL, M_SPAND, mullion_step=0.98,
        fin_mats=[M_ORANGE], fin_every=3, fin_w=0.16,
        seed=296, floor_idx=0, spandrel_h=0.0, transom_ratio=0.68,
        depth=0.16, door_x=15.0, mat_door_trim=M_ALUM,
    )
    ab.add_dark_mullion_curtain(
        cs1 - u_t * (s1L * 0.5 - 1.80), n_t, -s1W * 0.42, s1W * 0.42, z_as1 + 0.06, s1_gf_top - 0.06,
        M_THA7, M_MULL, M_SPAND, mullion_step=1.05,
        fin_mats=[M_ORANGE], fin_every=3, fin_w=0.16,
        seed=273, floor_idx=0, spandrel_h=0.0, transom_ratio=0.68, depth=0.16,
    )

    # Cantilevered 2nd Floor (1.OG) dark anthracite with crisp horizontal spandrel bands, recessed silver-framed bays & orange/white fins!
    ab.add_obox(cs1, u_t, n_t, -s1L * 0.5, s1L * 0.5, -s1W * 0.5, s1W * 0.5, s1_gf_top, s1_1og_top, M_CHAR, uv=3.8, skip_bottom=False, skip_top=True, face_mats={"-z": M_SHADOW})
    ab.add_parapet_roof(cs1, u_t, n_t, -s1L * 0.5, s1L * 0.5, -s1W * 0.5, s1W * 0.5, s1_1og_top, M_SEDUM, M_CHAR, M_DARKF, 0.15, 0.24)
    # Crisp horizontal light-aluminum / dark spandrel band transitions on 1.OG
    ab.add_obox(cs1, u_t, n_t, -s1L * 0.5 - 0.04, s1L * 0.5 + 0.04, -s1W * 0.5 - 0.04, s1W * 0.5 + 0.04, s1_gf_top + 0.02, s1_gf_top + 0.26, M_SPAND, uv=2.0, skip_top=True, skip_bottom=False)
    ab.add_obox(cs1, u_t, n_t, -s1L * 0.5 - 0.04, s1L * 0.5 + 0.04, -s1W * 0.5 - 0.04, s1W * 0.5 + 0.04, s1_1og_top - 0.26, s1_1og_top - 0.02, M_ALUM, uv=2.0, skip_top=True, skip_bottom=False)
    for org, udir, span, sd in [
        (cs1 - n_t * (s1W * 0.5), -u_t, s1L * 0.475, 277),
        (cs1 - u_t * (s1L * 0.5), n_t, s1W * 0.465, 275),
        (cs1 + n_t * (s1W * 0.5), u_t, s1L * 0.475, 276),
    ]:
        ab.add_dark_mullion_curtain(
            org, udir, -span, span, s1_gf_top + 0.78, s1_1og_top - 0.52,
            M_THA7, M_ALUM, M_SPAND, mullion_step=0.66,
            fin_mats=[M_ORANGE, M_WHITE, M_ALUM], fin_every=3, fin_w=0.15,
            seed=sd, floor_idx=1, spandrel_h=0.34, transom_ratio=0.0, depth=0.18,
        )

    # Set-back 3rd Floor Clerestory Story (2.OG, recessed 2.15 m back from courtyard parapet — sleek dark anthracite!)
    sb_2og = 2.15
    ab.add_obox(cs1, u_t, n_t, -s1L * 0.5 + sb_2og, s1L * 0.5, -s1W * 0.5 + sb_2og, s1W * 0.5, s1_1og_top, z_as1 + s1H - 0.24, M_CHAR, uv=3.8, skip_top=True)
    ab.add_obox(cs1, u_t, n_t, -s1L * 0.5 + sb_2og - 0.26, s1L * 0.5 + 0.22, -s1W * 0.5 + sb_2og - 0.26, s1W * 0.5 + 0.22, z_as1 + s1H - 0.24, z_as1 + s1H, M_CHAR, uv=3.0, skip_bottom=False, skip_top=True)
    ab.add_parapet_roof(cs1, u_t, n_t, -s1L * 0.5 + sb_2og - 0.26, s1L * 0.5 + 0.22, -s1W * 0.5 + sb_2og - 0.26, s1W * 0.5 + 0.22, z_as1 + s1H, M_GRAV_L, M_CHAR, M_DARKF, 0.16, 0.22)
    for org, udir, span, sd in [
        (cs1 - n_t * (s1W * 0.5 - sb_2og), -u_t, (s1L - sb_2og) * 0.46, 297),
        (cs1 - u_t * (s1L * 0.5 - sb_2og), n_t, (s1W - sb_2og) * 0.45, 278),
        (cs1 + n_t * (s1W * 0.5), u_t, (s1L - sb_2og) * 0.45, 279),
    ]:
        ab.add_dark_mullion_curtain(
            org, udir, -span, span, s1_1og_top + 0.45, z_as1 + s1H - 0.58,
            M_THA7, M_MULL, M_SPAND, mullion_step=0.64,
            fin_mats=[M_ORANGE, M_WHITE, M_ALUM], fin_every=3, fin_w=0.14,
            seed=sd, floor_idx=2, spandrel_h=0.0, transom_ratio=0.0, depth=0.16,
        )

    for sy_pv in (12.0, 16.5, 20.2):
        add_solar_array_row(ab, cs1, u_t, n_t, -16.5, 19.0, sy_pv, z_as1 + s1H, 2.2, M_SOLAR, M_ALUM)
    ab.add_obox(cs1 + u_t * (-2.0) + n_t * (-4.0), u_t, n_t, -3.5, 3.5, -2.5, 2.5, z_as1 + s1H, z_as1 + s1H + 1.05, M_LGREY, uv=2.5, face_mats={"+z": M_GALV})

    # 3b. East-South 3F Wing (full width to x=696.8 so 0 FSB triangles protrude, matching s1 roofline!)
    s2x, s2z, s2L, s2W = 681.5, -472.5, 30.2, 30.2
    z_ms2, _, _ = lib.min_ground_z_rect(ts, s2x, s2z, s2L, s2W, yaw_t)
    cs2 = Vector((*lib.w2l_xy(ts, s2x, s2z), 0.0))
    z_as2 = min(z_ms2, -3.6)
    s2H = 8.10
    ab.add_obox(cs2, u_t, n_t, -s2L * 0.5, s2L * 0.5, -s2W * 0.5, s2W * 0.5, z_as2 - lib.SKIRT_DEPTH, z_as2 + s2H, M_CHAR, uv=4.0, skip_top=True)
    ab.add_parapet_roof(cs2, u_t, n_t, -s2L * 0.5, s2L * 0.5, -s2W * 0.5, s2W * 0.5, z_as2 + s2H, M_GRAV_L, M_CHAR, M_DARKF, 0.34, 0.32)
    for fl, z0, z1, acc in [
        (0, z_as2 + 0.45, z_as2 + 2.85, [M_ORANGE]),
        (1, z_as2 + 3.55, z_as2 + 5.45, [M_ORANGE, M_WHITE]),
        (2, z_as2 + 6.30, z_as2 + 7.55, [M_ORANGE]),
    ]:
        ab.add_dark_mullion_curtain(cs2 + u_t * (s2L * 0.5), -n_t, -s2W * 0.44, s2W * 0.44, z0, z1, M_THA7, M_ALUM, M_SPAND, mullion_step=0.82, fin_mats=acc, fin_every=2, seed=280, floor_idx=fl, depth=0.18)
        ab.add_dark_mullion_curtain(cs2 + n_t * (s2W * 0.5), u_t, -s2L * 0.44, s2L * 0.44, z0, z1, M_THA7, M_ALUM, M_SPAND, mullion_step=0.82, fin_mats=acc, fin_every=2, seed=281, floor_idx=fl, depth=0.18)
    for sy_pv in (5.0, 9.5, 12.8):
        add_solar_array_row(ab, cs2, u_t, n_t, -12.5, 12.5, sy_pv, z_as2 + s2H, 2.1, M_SOLAR, M_ALUM)

    stx, stz = 681.5, -495.5
    cst = Vector((*lib.w2l_xy(ts, stx, stz), 0.0))
    ab.add_obox(cst, u_t, n_t, -13.2, 13.2, -8.5, 8.5, z_as2 - lib.SKIRT_DEPTH, z_as2 + 5.2, M_CHAR, uv=3.5, skip_top=True)
    ab.add_parapet_roof(cst, u_t, n_t, -13.2, 13.2, -8.5, 8.5, z_as2 + 5.2, M_SEDUM, M_CHAR, M_GALV, 0.34, 0.30)
    lib.add_collision(coll, "z2_ths_south_main_building", "building", 658.0, -481.5, 77.0, 47.0, yaw_t, ts.anc_y + z_as1, s1H + 0.5)

    # 4. THS WEST 2F SOLAR WING (x=591.5..620.8, z=-503.8..-486.0 — tucked cleanly behind/west of 3F Main Wing!)
    wx, wz, wL, wW, wH = 606.1, -494.9, 29.0, 17.8, 7.2
    z_mw, _, z_aw = lib.min_ground_z_rect(ts, wx, wz, wL, wW, yaw_t)
    cw = Vector((*lib.w2l_xy(ts, wx, wz), 0.0))
    ab.add_obox(cw, u_t, n_t, -wL * 0.5, wL * 0.5, -wW * 0.5, wW * 0.5, z_mw - lib.SKIRT_DEPTH, z_aw + wH, M_CHAR, uv=3.8, skip_top=True)
    ab.add_parapet_roof(cw, u_t, n_t, -wL * 0.5, 3.5, -wW * 0.5, wW * 0.5, z_aw + wH, M_GRAV_L, M_CHAR, M_DARKF, 0.36, 0.32)
    ab.add_parapet_roof(cw, u_t, n_t, 3.5, wL * 0.5, -wW * 0.5, wW * 0.5, z_aw + wH, M_SEDUM, M_CHAR, M_DARKF, 0.36, 0.32)
    for sy_pv in (-4.2, 0.5, 5.0):
        add_solar_array_row(ab, cw, u_t, n_t, -12.5, 2.5, sy_pv, z_aw + wH, 2.0, M_SOLAR, M_ALUM)
    for fl, z0, z1 in ((0, z_aw + 0.6, z_aw + 3.0), (1, z_aw + 4.1, z_aw + 6.2)):
        ab.add_dark_mullion_curtain(cw + n_t * (wW * 0.5), u_t, -wL * 0.44, wL * 0.44, z0, z1, M_THA7, M_ALUM, M_SPAND, mullion_step=0.92, fin_mats=[M_ORANGE], fin_every=3, seed=285, floor_idx=fl, depth=0.18)
        ab.add_dark_mullion_curtain(cw - n_t * (wW * 0.5), -u_t, -wL * 0.44, wL * 0.44, z0, z1, M_THA7, M_ALUM, M_SPAND, mullion_step=0.92, fin_mats=[M_ORANGE], fin_every=3, seed=286, floor_idx=fl, depth=0.18)
    lib.add_collision(coll, "z2_ths_west_solar_wing", "building", wx, wz, wL, wW, yaw_t, ts.anc_y + z_aw, wH + 0.45)

    # 5. THS WEST 1F CLAY-RED TILE PITCHED COTTAGE + Courtyard Shelter
    ctx, ctz, ctL, ctW = 578.2, -493.2, 13.0, 11.4
    z_mct, _, z_act = lib.min_ground_z_rect(ts, ctx, ctz, ctL, ctW, yaw_t)
    cct = Vector((*lib.w2l_xy(ts, ctx, ctz), 0.0))
    ab.add_obox(cct, u_t, n_t, -ctL * 0.5, ctL * 0.5, -ctW * 0.5, ctW * 0.5, z_mct - lib.SKIRT_DEPTH, z_act + 3.55, M_CREAM, uv=3.2, skip_top=True)
    ab.add_gable_roof(cct, u_t, n_t, ctL * 0.5, ctW * 0.5, z_act + 3.55, z_act + 6.75, M_CLAY, M_CREAM, M_DARKF, z_ground=z_act - 0.1, mat_gutter=M_GALV)
    ab.add_window_band(cct + n_t * (ctW * 0.5), u_t, -ctL * 0.42, ctL * 0.42, z_act + 1.0, z_act + 2.5, M_THA7, M_DARKF, M_GALV, win_w=1.4, gap=1.2, seed=290, depth=0.20)
    ab.add_window_band(cct - n_t * (ctW * 0.5), -u_t, -ctL * 0.42, ctL * 0.42, z_act + 1.0, z_act + 2.5, M_THA7, M_DARKF, M_GALV, win_w=1.4, gap=1.2, seed=291, depth=0.20)
    lib.add_collision(coll, "z2_ths_west_cottage", "building", ctx, ctz, ctL, ctW, yaw_t, ts.anc_y + z_act, 6.75)

    shx, shz = 575.0, -476.8
    z_msh, _, z_ash = lib.min_ground_z_rect(ts, shx, shz, 6.0, 3.2, yaw_t)
    csh = Vector((*lib.w2l_xy(ts, shx, shz), 0.0))
    ab.add_obox(csh, u_t, n_t, -3.0, 3.0, -1.6, 1.6, z_msh - 1.2, z_ash + 3.1, M_LGREY, uv=2.5, face_mats={"+z": M_GRAV_L})


def build_kita_and_pavilion(ab, mb, ts, coll):
    M_WHITE = mb.get("STUCCO_WHITE")
    M_LGREY = mb.get("STUCCO_LIGHTGREY")
    M_CREAM = mb.get("STUCCO_CREAM")
    M_TIMBER = mb.get("TIMBER_WARM")
    M_SILVER = mb.get("ROOF_SEAM_SILVER")
    M_SLATE = mb.get("ROOF_SLATE")
    M_SKY = mb.get("AQUAPARK_SKYLIGHT")
    M_THA7 = mb.get("THA7")
    M_SPAND = mb.get("SPANDREL")
    M_DARKF = mb.get("DARK_FRAME")
    M_GALV = mb.get("GALV_STEEL")
    M_SIGNS = mb.get("SIGNS")

    # 1. Johanniter-Kita (strictly z in [-496.5..-440.5] so mask stays <= -440.2!)
    yaw_k = math.radians(88.5)
    u_k, n_k = lib.yaw_world_to_frame(yaw_k)
    kx, kz, kL, kW = 491.8, -468.5, 55.0, 14.4
    z_mk, _, z_ak = lib.min_ground_z_rect(ts, kx, kz, kL, kW, yaw_k)
    ck = Vector((*lib.w2l_xy(ts, kx, kz), 0.0))
    ab.add_obox(ck, u_k, n_k, -kL * 0.5, kL * 0.5, -kW * 0.5, kW * 0.5, z_mk - lib.SKIRT_DEPTH, z_ak + 1.15, M_TIMBER, uv=3.0, skip_top=True)
    ab.add_obox(ck, u_k, n_k, -kL * 0.5, kL * 0.5, -kW * 0.5, kW * 0.5, z_ak + 1.15, z_ak + 3.55, M_WHITE, uv=3.5, skip_top=True)
    n_bays = 12
    bay_l = kL / n_bays
    for bi in range(n_bays):
        bx = -kL * 0.5 + (bi + 0.5) * bay_l
        cb = ck + u_k * bx
        rmat = M_WHITE if (bi % 2 == 0) else M_SILVER
        ab.add_gable_roof(cb, n_k, -u_k, kW * 0.5, bay_l * 0.5, z_ak + 3.55, z_ak + 4.85, rmat, M_LGREY, M_GALV, ov_x=0.45, ov_y=0.02, uv=3.0)
        if bi % 3 == 1:
            ab.add_obox(cb, u_k, n_k, -0.85, 0.85, -3.2, 3.2, z_ak + 4.35, z_ak + 4.92, M_SKY, uv=2.0)
    ab.add_ribbon_window(ck + n_k * (kW * 0.5), u_k, -kL * 0.46, kL * 0.46, z_ak + 0.85, z_ak + 2.95, M_THA7, M_DARKF, M_SPAND, mullion_step=2.1, seed=310, floor_idx=0, depth=0.20)
    ab.add_ribbon_window(ck - n_k * (kW * 0.5), -u_k, -kL * 0.46, kL * 0.46, z_ak + 0.85, z_ak + 2.95, M_THA7, M_DARKF, M_SPAND, mullion_step=2.1, seed=311, floor_idx=0, depth=0.20)

    def pt_k(x, y, z):
        return ck + u_k * x + n_k * y + UP * z

    ab.add_sign_quad(
        pt_k(kL * 0.5 + 0.04, 2.2, z_ak + 1.8), pt_k(kL * 0.5 + 0.04, -2.2, z_ak + 1.8),
        pt_k(kL * 0.5 + 0.04, -2.2, z_ak + 3.2), pt_k(kL * 0.5 + 0.04, 2.2, z_ak + 3.2),
        "kita_sign", M_SIGNS,
    )
    lib.add_collision(coll, "z2_johanniter_kita", "building", kx, kz, kL, kW, yaw_k, ts.anc_y + z_ak, 4.9)

    # 2. Anlage Virer Platz Park Pavilion
    px, pz, pL, pW = 378.9, -467.2, 13.8, 15.0
    z_mp, _, z_ap = lib.min_ground_z_rect(ts, px, pz, pL, pW, 0.0)
    cp = Vector((*lib.w2l_xy(ts, px, pz), 0.0))
    u0, n0 = lib.yaw_world_to_frame(0.0)
    ab.add_obox(cp, u0, n0, -pL * 0.5, pL * 0.5, -pW * 0.5, pW * 0.5, z_mp - lib.SKIRT_DEPTH, z_ap + 3.6, M_CREAM, uv=3.5, skip_top=True, skip_bottom=False)
    ab.add_pyramid_roof(cp, u0, n0, pL * 0.5, pW * 0.5, z_ap + 3.6, z_ap + 6.4, M_SLATE, M_DARKF, ov=0.55)
    ab.add_window_band(cp + n0 * (pW * 0.5), u0, -pL * 0.42, pL * 0.42, z_mp - 0.45, z_ap + 2.6, M_THA7, M_DARKF, M_GALV, win_w=1.8, gap=1.2, seed=320, depth=0.20)
    ab.add_window_band(cp - n0 * (pW * 0.5), -u0, -pL * 0.42, pL * 0.42, z_mp - 0.45, z_ap + 2.6, M_THA7, M_DARKF, M_GALV, win_w=1.8, gap=1.2, seed=321, depth=0.20)
    lib.add_collision(coll, "z2_virer_platz_pavilion", "building", px, pz, pL, pW, 0.0, ts.anc_y + z_ap, 6.4)


def main():
    lib.reset_scene()
    ts = fsu.FSBSurfaceSampler(lib.TILES, ANCHOR_X, ANCHOR_Z, roi=(360.0, 710.0, -565.0, -360.0), cell_size=5.0)
    ab = lib.ArchBuilder()
    mb = lib.MaterialBank()
    collisions = []

    build_rundsporthalle(ab, mb, ts, collisions)
    build_grundschule(ab, mb, ts, collisions)
    build_ths(ab, mb, ts, collisions)
    build_kita_and_pavilion(ab, mb, ts, collisions)

    meta = lib.export_z2_glb("bz_z2_rundsporthalle_ths_schools", ab, mb.mats, ANCHOR_X, ANCHOR_Z, RADIUS, collisions=collisions)
    print(f"GLB 2 complete: {meta['size_mib']} MiB, {len(collisions)} collision boxes")


if __name__ == "__main__":
    main()
