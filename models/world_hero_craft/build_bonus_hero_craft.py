#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AAA Bonus Nordhessen World Hero Craft Standalone Builders:
  1. reinhardshagen_weser_ferry_boat.glb  — Weserfaehre Veckerhagen-Hemeln (29 m Cable Car Ferry)
  2. kassel_fulda_excursion_ship.glb      — MS Hessen (26 m 2-Deck Fulda-Schifffahrt Excursion Ship)
  3. kassel_christoph7_h135.glb           — Christoph 7 / D-HZSI (Airbus H135 Zivilschutz Helicopter)

All exported with Poly Haven PBR maps, crisp baseline JPEG textures (0 SOF2, 0 WebP,
0 Draco, <= 3.45 MiB), welded smooth curved normals, and strictly English/German strings!
"""

import os
import sys
import math
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from craft_geom import (
    CraftFrame,
    CraftBuilder,
    make_pbr_image_mat,
    make_pbr_solid_mat,
    export_craft_glb,
    verify_glb_quality,
)
from build_barge_ms_fulda import add_lifebuoy

TEX_DIR = os.path.join(BASE_DIR, "textures")
EXP_DIR = os.path.join(BASE_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"


# ==============================================================================
# 1. WESERFAEHRE VECKERHAGEN-HEMELN (GERMAN CABLE CAR FERRY / GIERSEILFAEHRE)
# ==============================================================================
def build_weser_ferry():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t = lambda fn: os.path.join(TEX_DIR, fn)

    mats = [
        make_pbr_image_mat("Ferry_Atlas", t("weser_ferry_atlas.jpg"),
                           nor_path=t("weser_ferry_nor.jpg"),
                           roughness=0.58, metallic=0.22, spec=0.44, normal_strength=0.90),
        make_pbr_solid_mat("Ferry_White",  (0.93, 0.94, 0.95), roughness=0.34, metallic=0.08, spec=0.54),
        make_pbr_solid_mat("Ferry_Blue",   (0.08, 0.28, 0.58), roughness=0.36, metallic=0.14, spec=0.52),
        make_pbr_solid_mat("Ferry_Steel",  (0.24, 0.27, 0.30), roughness=0.52, metallic=0.64, spec=0.44),
        make_pbr_solid_mat("Ferry_Galv",   (0.66, 0.69, 0.72), roughness=0.34, metallic=0.80, spec=0.58),
        make_pbr_solid_mat("Ferry_Glass",  (0.06, 0.14, 0.22), roughness=0.08, metallic=0.18, spec=0.90, alpha=0.60),
        make_pbr_solid_mat("Ferry_Yellow", (0.94, 0.72, 0.08), roughness=0.40, metallic=0.10, spec=0.45),
        make_pbr_solid_mat("Ferry_Org",    (0.92, 0.28, 0.06), roughness=0.38, metallic=0.05, spec=0.46),
        make_pbr_solid_mat("Ferry_NavRed", (0.94, 0.08, 0.08), roughness=0.16, metallic=0.0, spec=0.78,
                           emission=(0.95, 0.10, 0.08), emission_strength=1.2),
        make_pbr_solid_mat("Ferry_NavGrn", (0.08, 0.88, 0.24), roughness=0.16, metallic=0.0, spec=0.78,
                           emission=(0.10, 0.92, 0.26), emission_strength=1.2),
    ]
    M_ATL, M_WHT, M_BLU, M_STL, M_GALV, M_GLS, M_YEL, M_ORG, M_NRED, M_NGRN = range(len(mats))

    cb = CraftBuilder()
    fr = CraftFrame(Vector((0.0, 0.0, 0.0)), heading_deg=0.0)

    DECK_UV = (0.01, 0.51, 0.49, 0.99)
    RAMP_UV = (0.51, 0.51, 0.99, 0.99)
    SIGN_UV = (0.01, 0.01, 0.49, 0.49)
    WOOD_UV = (0.51, 0.26, 0.99, 0.49)
    REDB_UV = (0.51, 0.01, 0.99, 0.24)

    # A. Double-Ended Flat-Bottom Pontoon Hull (22.0 m main deck x 8.4 m beam, z = -0.95 .. +1.05 m)
    hull_st = [
        (-11.4, 3.65, 3.90, -0.25, 1.05),
        ( -9.4, 3.92, 4.18, -0.88, 1.05),
        (  0.0, 3.96, 4.20, -0.95, 1.05),
        (  9.4, 3.92, 4.18, -0.88, 1.05),
        ( 11.4, 3.65, 3.90, -0.25, 1.05),
    ]
    for sy in (-1.0, 1.0):
        rp_l, ru_l, ct = [], [], []
        for fx, hb, ht, zb, zt in hull_st:
            ct.append(fr.pt(fx, 0.0, 0.10))
            u = (fx + 11.4) / 22.8
            rp_l.append([fr.pt(fx, 0.0, zb), fr.pt(fx, sy * hb, zb + 0.14),
                         fr.pt(fx, sy * ht, 0.05), fr.pt(fx, sy * ht, zt)])
            ru_l.append([(0.52 + 0.46 * u, 0.02), (0.52 + 0.46 * u, 0.16),
                         (0.52 + 0.46 * u, 0.22), (0.52 + 0.46 * u, 0.24)])
        cb.add_loft_welded(rp_l, ru_l, M_ATL, smooth=False, close_loop=False, centers=ct)

    # White & Weser-Blue upper hull side coaming + Heavy Oak Timber Rubbing Strakes (Poly Haven moss_wood)
    for sy in (-1.0, 1.0):
        cb.add_box_uv(fr, -11.2, 11.2, sy * 4.10, sy * 4.24, 0.42, 1.08, M_BLU)
        cb.add_box_uv(fr, -11.3, 11.3, sy * 4.18, sy * 4.38, 0.72, 0.96, M_ATL, uv_box=WOOD_UV)
        # Side raised vehicle safety curbs + crisp white steel guardrails (z = 1.08 .. 2.15 m)
        cb.add_box_uv(fr, -11.0, 11.0, sy * 3.45, sy * 4.18, 1.05, 1.32, M_WHT)
        for rx_p in range(-10, 12, 2):
            cb.add_smooth_cyl(fr.pt(rx_p, sy * 4.05, 1.30), fr.pt(rx_p, sy * 4.05, 2.22), 0.036, 0.036, 6, M_WHT)
        cb.add_smooth_cyl(fr.pt(-10.6, sy * 4.05, 2.22), fr.pt(10.6, sy * 4.05, 2.22), 0.044, 0.044, 6, M_WHT)
        cb.add_smooth_cyl(fr.pt(-10.6, sy * 4.05, 1.78), fr.pt(10.6, sy * 4.05, 1.78), 0.030, 0.030, 6, M_WHT)
        # Crisp "WESERFAEHRE VECKERHAGEN - HEMELN" side banners mounted on both outer hull guardrails!
        cb.add_box_uv(fr, -3.6, 3.6, sy * 4.06, sy * 4.18, 1.34, 2.16, M_ATL, uv_box=SIGN_UV)
        # 3D Orange/White Lifebuoys mounted on railings!
        for lx_b in (-7.2, 7.2):
            add_lifebuoy(cb, fr.pt(lx_b, sy * 4.16, 1.76), fr.rt * sy, fr.up, 0.34, 0.082, M_ORG, M_WHT)

    # Wide Non-Slip Vehicle Carriageway Deck (22.4 x 7.0 m, mapped to Poly Haven asphalt_04 + painted white lanes!)
    cb.add_box_uv(fr, -11.3, 11.3, -3.50, 3.50, 0.85, 1.08, M_ATL, uv_box=DECK_UV)

    # B. Hinged Yellow/Black Striped Bow & Stern Vehicle Loading Ramps (each 3.6 m long x 6.6 m wide!)
    for sx in (-1.0, 1.0):
        x_hinge = sx * 11.35
        x_tip = sx * 14.95
        z_hinge = 1.04
        z_tip = 1.62  # Slightly raised travel angle so vehicles stay safely aboard!
        # Sloped ramp slab mapped to yellow/black hazard chevron texture!
        p0 = fr.pt(x_hinge, -3.35, z_hinge)
        p1 = fr.pt(x_tip,   -3.35, z_tip)
        p2 = fr.pt(x_tip,    3.35, z_tip)
        p3 = fr.pt(x_hinge,  3.35, z_hinge)
        th = fr.up * 0.16
        cb.add_quad_outward(p0 + th, p1 + th, p2 + th, p3 + th, fr.up,
                            [(RAMP_UV[0], RAMP_UV[1]), (RAMP_UV[0], RAMP_UV[3]),
                             (RAMP_UV[2], RAMP_UV[3]), (RAMP_UV[2], RAMP_UV[1])], M_ATL)
        cb.add_quad_outward(p0, p3, p2, p1, -fr.up, [(0, 0), (1, 0), (1, 1), (0, 1)], M_STL)
        cb.add_quad_outward(p1, p2, p2 + th, p1 + th, fr.fwd * sx,
                            [(RAMP_UV[0], RAMP_UV[3] - 0.14), (RAMP_UV[2], RAMP_UV[3] - 0.14),
                             (RAMP_UV[2], RAMP_UV[3]), (RAMP_UV[0], RAMP_UV[3])], M_ATL)
        # Side ramp lifting hydraulic posts & steel chains + folding yellow/black barrier arms!
        for sy in (-1.0, 1.0):
            cb.add_smooth_cyl(fr.pt(x_hinge - sx * 0.4, sy * 3.68, 1.25),
                              fr.pt(x_hinge - sx * 0.4, sy * 3.68, 3.65), 0.11, 0.09, 10, M_BLU)
            cb.add_smooth_cyl(fr.pt(x_hinge - sx * 0.4, sy * 3.68, 3.45),
                              fr.pt(x_tip - sx * 0.4, sy * 3.45, z_tip + 0.18), 0.028, 0.028, 6, M_GALV)
        # Safety chain / barrier bar across ramp entry
        cb.add_smooth_cyl(fr.pt(x_hinge - sx * 0.6, -3.55, 1.88),
                          fr.pt(x_hinge - sx * 0.6,  3.55, 1.88), 0.042, 0.042, 8, M_YEL)

    # C. Side-Mounted Ferryman Operator Cabin (Faehrhaus, y = +3.35 .. +5.15 m, fx = -2.8 .. +2.8 m)
    cb.add_box_uv(fr, -2.8, 2.8, 3.32, 5.15, 1.08, 2.25, M_WHT)
    cb.add_box_uv(fr, -2.85, 2.85, 3.30, 5.20, 1.08, 1.48, M_BLU)
    # Panoramic 360-deg cabin windows + white corner mullions + overhanging roof visor
    cb.add_box_uv(fr, -2.72, 2.72, 3.38, 5.08, 2.25, 3.45, M_GLS)
    for cx_m in (-2.76, -0.9, 0.9, 2.76):
        for cy_m in (3.34, 5.12):
            cb.add_smooth_cyl(fr.pt(cx_m, cy_m, 2.22), fr.pt(cx_m, cy_m, 3.50), 0.048, 0.048, 6, M_WHT)
    # Interior helm desk & captain seat inside ferryman cabin
    cb.add_box_uv(fr, -1.2, 1.2, 3.65, 4.35, 1.65, 2.38, M_STL)
    cb.add_box_uv(fr, -3.08, 3.08, 3.16, 5.38, 3.45, 3.72, M_WHT)
    cb.add_box_uv(fr, -3.02, 3.02, 3.22, 5.32, 3.70, 3.82, M_BLU)
    # Prominent illuminated "WESERFAEHRE" roof board + navigation lights
    cb.add_box_uv(fr, -2.4, 2.4, 3.12, 3.26, 3.72, 4.48, M_ATL, uv_box=SIGN_UV)
    cb.add_smooth_cyl(fr.pt(-2.8, 5.25, 3.60), fr.pt(-2.8, 5.25, 3.92), 0.08, 0.08, 8, M_NRED)
    cb.add_smooth_cyl(fr.pt( 2.8, 5.25, 3.60), fr.pt( 2.8, 5.25, 3.92), 0.08, 0.08, 8, M_NGRN)

    # D. Iconic Overhead Reaction-Cable Gantry Mast (Gierseilmast, z = 3.75 -> 9.85 m) & Guide Wires!
    cb.add_smooth_cyl(fr.pt(-0.85, 4.25, 3.75), fr.pt(0.0, 4.25, 9.75), 0.11, 0.075, 10, M_GALV)
    cb.add_smooth_cyl(fr.pt( 0.85, 4.25, 3.75), fr.pt(0.0, 4.25, 9.75), 0.11, 0.075, 10, M_GALV)
    cb.add_smooth_cyl(fr.pt( 0.00, 3.45, 3.75), fr.pt(0.0, 4.25, 9.75), 0.09, 0.070, 10, M_GALV)
    # Top pulley sheave block + diagonal steel reaction guide cables (Gierseil) down to bow & stern winches!
    cb.add_box_uv(fr, -0.28, 0.28, 4.02, 4.48, 9.52, 10.05, M_YEL)
    cb.add_smooth_cyl(fr.pt(0.0, 4.25, 9.85), fr.pt(-9.6, 3.85, 1.55), 0.026, 0.026, 6, M_STL)
    cb.add_smooth_cyl(fr.pt(0.0, 4.25, 9.85), fr.pt( 9.6, 3.85, 1.55), 0.026, 0.026, 6, M_STL)
    # Taut steel cable rising upstream (+Y) toward overhead Weser reaction cable!
    cb.add_smooth_cyl(fr.pt(0.0, 4.25, 9.85), fr.pt(0.0, 14.50, 12.20), 0.030, 0.030, 6, M_STL)

    glb_path = os.path.join(OUT_GAME, "reinhardshagen_weser_ferry_boat.glb")
    blend_path = os.path.join(EXP_DIR, "reinhardshagen_weser_ferry_boat.blend")
    tris, n_mats = export_craft_glb(cb, mats, "Weserfaehre_Veckerhagen_Hemeln", glb_path, blend_path)
    print(f"[EXPORT-FERRY] reinhardshagen_weser_ferry_boat.glb: {tris} tris | {n_mats} mats")
    verify_glb_quality(glb_path)


# ==============================================================================
# 2. MS HESSEN — FULDA-SCHIFFFAHRT 2-DECK GERMAN RIVER EXCURSION VESSEL
# ==============================================================================
def build_ms_hessen_excursion_ship():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t = lambda fn: os.path.join(TEX_DIR, fn)

    mats = [
        make_pbr_image_mat("Hessen_Atlas", t("ms_hessen_atlas.jpg"),
                           roughness=0.36, metallic=0.14, spec=0.56),
        make_pbr_solid_mat("Hessen_White", (0.95, 0.96, 0.97), roughness=0.28, metallic=0.06, spec=0.62),
        make_pbr_solid_mat("Hessen_Navy",  (0.06, 0.18, 0.38), roughness=0.30, metallic=0.14, spec=0.58),
        make_pbr_solid_mat("Hessen_Gold",  (0.86, 0.68, 0.18), roughness=0.26, metallic=0.82, spec=0.72),
        make_pbr_solid_mat("Hessen_Glass", (0.06, 0.14, 0.22), roughness=0.06, metallic=0.18, spec=0.92, alpha=0.56),
        make_pbr_solid_mat("Hessen_Teak",  (0.52, 0.33, 0.17), roughness=0.52, metallic=0.04, spec=0.38),
        make_pbr_solid_mat("Hessen_Galv",  (0.76, 0.79, 0.82), roughness=0.22, metallic=0.88, spec=0.72),
        make_pbr_solid_mat("Hessen_Dark",  (0.14, 0.16, 0.18), roughness=0.55, metallic=0.35, spec=0.38),
        make_pbr_solid_mat("Hessen_Org",   (0.92, 0.28, 0.06), roughness=0.36, metallic=0.05, spec=0.46),
        make_pbr_solid_mat("Hessen_NavR",  (0.94, 0.08, 0.08), roughness=0.16, metallic=0.0, spec=0.78,
                           emission=(0.95, 0.10, 0.08), emission_strength=1.2),
        make_pbr_solid_mat("Hessen_NavG",  (0.08, 0.88, 0.24), roughness=0.16, metallic=0.0, spec=0.78,
                           emission=(0.10, 0.92, 0.26), emission_strength=1.2),
    ]
    M_ATL, M_WHT, M_NAV, M_GLD, M_GLS, M_TEK, M_GALV, M_DK, M_ORG, M_NR, M_NG = range(len(mats))

    cb = CraftBuilder()
    fr = CraftFrame(Vector((0.0, 0.0, 0.0)), heading_deg=0.0)

    HULL_UV = (0.01, 0.51, 0.49, 0.99)
    TEAK_UV = (0.51, 0.51, 0.99, 0.99)
    AWN_UV  = (0.01, 0.26, 0.49, 0.49)

    # A. Graceful 26 m Flared White/Navy/Gold Passenger Hull (z = -1.05 .. +1.45 m)
    hull_st = [
        ( 13.4, 0.06, 0.14, 0.28, -0.20, 1.72),
        ( 11.8, 0.65, 1.15, 1.48, -0.82, 1.62),
        (  9.2, 1.55, 2.08, 2.38, -1.02, 1.48),
        (  5.5, 2.22, 2.66, 2.86, -1.05, 1.38),
        (  0.0, 2.36, 2.78, 2.92, -1.05, 1.34),
        ( -6.5, 2.30, 2.74, 2.88, -1.05, 1.36),
        (-10.5, 1.98, 2.48, 2.68, -0.88, 1.42),
        (-12.8, 1.52, 2.06, 2.38, -0.58, 1.46),
    ]
    for sy in (-1.0, 1.0):
        rp_l, ru_l, ct = [], [], []
        for fx, hb, hw, ht, zb, zt in hull_st:
            ct.append(fr.pt(fx, 0.0, 0.25))
            u = (13.4 - fx) / 26.2 if sy < 0 else (fx + 12.8) / 26.2
            u_m = HULL_UV[0] + (HULL_UV[2] - HULL_UV[0]) * max(0.01, min(0.99, u))
            rp_l.append([fr.pt(fx, 0.0, zb), fr.pt(fx, sy * hb, zb + 0.18),
                         fr.pt(fx, sy * hw, 0.05), fr.pt(fx, sy * ht, zt)])
            ru_l.append([(u_m, 0.515), (u_m, 0.585), (u_m, 0.655), (u_m, 0.985)])
        cb.add_loft_welded(rp_l, ru_l, M_ATL, smooth=True, close_loop=False, centers=ct)

    # Stern transom & main teakwood promenade deck
    sl = hull_st[-1]
    cb.add_quad_outward(fr.pt(sl[0], -sl[3], sl[5]), fr.pt(sl[0], sl[3], sl[5]),
                        fr.pt(sl[0], sl[1], sl[4]), fr.pt(sl[0], -sl[1], sl[4]), -fr.fwd,
                        [(0.02, 0.96), (0.48, 0.96), (0.48, 0.62), (0.02, 0.62)], M_ATL)
    for si in range(len(hull_st) - 1):
        x0, _, _, w0, _, z0 = hull_st[si]
        x1, _, _, w1, _, z1 = hull_st[si + 1]
        cb.add_quad_outward(fr.pt(x0, -w0, z0), fr.pt(x0, w0, z0), fr.pt(x1, w1, z1), fr.pt(x1, -w1, z1),
                            fr.up, [(TEAK_UV[0], TEAK_UV[1]), (TEAK_UV[2], TEAK_UV[1]),
                                    (TEAK_UV[2], TEAK_UV[3]), (TEAK_UV[0], TEAK_UV[3])], M_ATL)

    # Bow flagstaff, brass bell & stainless bow pulpit railing
    cb.add_smooth_cyl(fr.pt(12.6, 0.0, 1.66), fr.pt(12.6, 0.0, 3.85), 0.045, 0.030, 8, M_WHT)
    cb.add_box_uv(fr, 11.9, 12.6, -0.02, 0.02, 3.25, 3.72, M_NAV)
    for sy in (-1.0, 1.0):
        for si in range(3):
            x0, _, _, w0, _, z0 = hull_st[si]
            x1, _, _, w1, _, z1 = hull_st[si + 1]
            cb.add_smooth_cyl(fr.pt(x0, sy * (w0 - 0.10), z0 + 0.88), fr.pt(x1, sy * (w1 - 0.10), z1 + 0.88), 0.026, 0.026, 6, M_GALV)
            cb.add_smooth_cyl(fr.pt(x0, sy * (w0 - 0.10), z0), fr.pt(x0, sy * (w0 - 0.10), z0 + 0.88), 0.022, 0.022, 6, M_GALV)

    # B. Lower Panoramic Glass Passenger Salon Deck (fx = -10.5 .. +8.4, y = +/- 2.52 m, z = 1.34 .. 3.48 m)
    cb.add_box_uv(fr, -10.5, 8.4, -2.52, 2.52, 1.34, 2.15, M_WHT)
    cb.add_box_uv(fr, -10.4, 8.3, -2.48, 2.48, 2.15, 3.36, M_GLS)
    # Crisp white structural panoramic window mullions + interior passenger dining tables visible inside!
    for mx_w in (-10.4, -8.2, -6.0, -3.8, -1.6, 0.6, 2.8, 5.0, 7.2, 8.35):
        for sy in (-1.0, 1.0):
            cb.add_box_uv(fr, mx_w - 0.06, mx_w + 0.06, sy * 2.44, sy * 2.54, 2.12, 3.40, M_WHT)
    for tx_i in (-7.2, -3.8, -0.4, 3.0, 6.0):
        for sy in (-1.0, 1.0):
            cb.add_box_uv(fr, tx_i - 0.55, tx_i + 0.55, sy * 1.15, sy * 2.15, 1.98, 2.06, M_TEK)
            cb.add_box_uv(fr, tx_i - 0.92, tx_i + 0.92, sy * 1.18, sy * 2.12, 1.65, 2.25, M_NAV)

    # C. Open Upper Teakwood Sun Deck (z = 3.38 .. 3.56 m) + 12 Teak Passenger Benches + Striped Canopy!
    cb.add_box_uv(fr, -11.4, 8.8, -2.68, 2.68, 3.36, 3.56, M_ATL, uv_box=TEAK_UV)
    cb.add_box_uv(fr, -11.45, 8.85, -2.72, 2.72, 3.34, 3.52, M_NAV, skip_faces=("top", "bottom"))
    # Stainless safety railing wrapping the entire upper sun deck + 4 orange/white lifebuoys!
    for sy in (-1.0, 1.0):
        cb.add_smooth_cyl(fr.pt(-11.3, sy * 2.62, 4.52), fr.pt(8.6, sy * 2.62, 4.52), 0.030, 0.030, 6, M_GALV)
        cb.add_smooth_cyl(fr.pt(-11.3, sy * 2.62, 4.04), fr.pt(8.6, sy * 2.62, 4.04), 0.022, 0.022, 6, M_GALV)
        for px_r in range(-11, 10, 2):
            cb.add_smooth_cyl(fr.pt(px_r, sy * 2.62, 3.54), fr.pt(px_r, sy * 2.62, 4.52), 0.024, 0.024, 6, M_GALV)
        for lx_b in (-8.5, 1.5):
            add_lifebuoy(cb, fr.pt(lx_b, sy * 2.70, 4.02), fr.rt * sy, fr.up, 0.32, 0.075, M_ORG, M_WHT)
    cb.add_smooth_cyl(fr.pt(-11.3, -2.62, 4.52), fr.pt(-11.3, 2.62, 4.52), 0.030, 0.030, 6, M_GALV)

    # 12 Detailed Teak & Steel Passenger Sun-Deck Benches (6 port + 6 starboard)
    for bx_s in (-9.6, -7.6, -5.6, -3.6, -1.6, 0.4):
        for sy in (-1.0, 1.0):
            y_in, y_out = (0.55, 2.15) if sy > 0 else (-2.15, -0.55)
            cb.add_box_uv(fr, bx_s - 0.24, bx_s + 0.24, y_in, y_out, 3.96, 4.04, M_TEK)
            cb.add_box_uv(fr, bx_s - 0.28, bx_s - 0.20, y_in, y_out, 4.04, 4.42, M_TEK)
            for y_lg in (y_in + 0.14, y_out - 0.14):
                cb.add_smooth_cyl(fr.pt(bx_s, y_lg, 3.55), fr.pt(bx_s, y_lg, 4.00), 0.028, 0.028, 6, M_DK)

    # Striped Navy/White Sun-Deck Canopy Awning over Aft Terrace (fx = -10.2 .. -2.6, z = 5.75 m)
    for px_c in (-10.0, -6.4, -2.8):
        for sy in (-1.0, 1.0):
            cb.add_smooth_cyl(fr.pt(px_c, sy * 2.52, 3.55), fr.pt(px_c, sy * 2.52, 5.72), 0.035, 0.035, 8, M_GALV)
    cb.add_box_uv(fr, -10.3, -2.5, -2.62, 2.62, 5.70, 5.84, M_ATL, uv_box=AWN_UV)

    # D. Elevated Forward Wheelhouse (fx = +4.2 .. +7.8, z = 3.55 .. 5.52 m) + Folding Mast & Gangplank!
    cb.add_box_uv(fr, 4.2, 7.6, -1.65, 1.65, 3.55, 4.35, M_WHT)
    cb.add_box_uv(fr, 4.25, 7.55, -1.60, 1.60, 4.35, 5.38, M_GLS)
    for cx_m in (4.22, 5.90, 7.58):
        for sy in (-1.0, 1.0):
            cb.add_smooth_cyl(fr.pt(cx_m, sy * 1.62, 4.32), fr.pt(cx_m, sy * 1.62, 5.42), 0.04, 0.04, 6, M_WHT)
    cb.add_box_uv(fr, 3.95, 8.05, -1.85, 1.85, 5.38, 5.62, M_WHT)
    cb.add_box_uv(fr, 4.00, 8.00, -1.80, 1.80, 5.58, 5.68, M_NAV)
    # Interior wheelhouse helm & red/green navigation lights + folding mast
    cb.add_box_uv(fr, 6.2, 7.1, -0.95, 0.95, 4.05, 4.58, M_TEK)
    cb.add_box_uv(fr, 6.2, 6.5, -1.96, -1.78, 5.34, 5.60, M_NR)
    cb.add_box_uv(fr, 6.2, 6.5,  1.78,  1.96, 5.34, 5.60, M_NG)
    cb.add_smooth_cyl(fr.pt(5.8, 0.0, 5.66), fr.pt(5.2, 0.0, 8.25), 0.07, 0.04, 8, M_WHT)
    cb.add_box_uv(fr, 5.05, 5.35, -0.75, 0.75, 7.95, 8.12, M_WHT)  # Radar scanner
    # Boarding gangplank extending from starboard midship toward the Schlagd floating pier!
    cb.add_box_uv(fr, 2.2, 3.6, 2.55, 5.40, 1.38, 1.52, M_TEK)
    for gx_r in (2.25, 3.55):
        cb.add_smooth_cyl(fr.pt(gx_r, 2.65, 2.32), fr.pt(gx_r, 5.35, 2.32), 0.026, 0.026, 6, M_GALV)
        cb.add_smooth_cyl(fr.pt(gx_r, 2.65, 1.50), fr.pt(gx_r, 2.65, 2.32), 0.024, 0.024, 6, M_GALV)
        cb.add_smooth_cyl(fr.pt(gx_r, 5.35, 1.50), fr.pt(gx_r, 5.35, 2.32), 0.024, 0.024, 6, M_GALV)

    glb_path = os.path.join(OUT_GAME, "kassel_fulda_excursion_ship.glb")
    blend_path = os.path.join(EXP_DIR, "kassel_fulda_excursion_ship.blend")
    tris, n_mats = export_craft_glb(cb, mats, "MS_Hessen_Fulda_Excursion", glb_path, blend_path)
    print(f"[EXPORT-HESSEN] kassel_fulda_excursion_ship.glb: {tris} tris | {n_mats} mats")
    verify_glb_quality(glb_path)


# ==============================================================================
# 3. CHRISTOPH 7 (D-HZSI) — AIRBUS H135 / EC135 GERMAN ZIVILSCHUTZ RESCUE HELI
# ==============================================================================
def build_christoph7_h135():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t = lambda fn: os.path.join(TEX_DIR, fn)

    mats = [
        make_pbr_image_mat("H135_Fuse", t("christoph7_h135_diff.jpg"),
                           nor_path=t("christoph7_h135_nor.jpg"),
                           roughness=0.24, metallic=0.14, spec=0.68, normal_strength=0.65),
        make_pbr_solid_mat("H135_Orange",  (0.95, 0.27, 0.07), roughness=0.24, metallic=0.12, spec=0.68),
        make_pbr_solid_mat("H135_Navy",    (0.07, 0.14, 0.30), roughness=0.28, metallic=0.14, spec=0.60),
        make_pbr_solid_mat("H135_Glass",   (0.03, 0.07, 0.12), roughness=0.05, metallic=0.22, spec=0.95, alpha=0.94),
        make_pbr_solid_mat("H135_Carbon",  (0.10, 0.11, 0.13), roughness=0.38, metallic=0.22, spec=0.52, double_sided=True),
        make_pbr_solid_mat("H135_Chrome",  (0.84, 0.87, 0.90), roughness=0.14, metallic=0.92, spec=0.80),
        make_pbr_solid_mat("H135_Exhaust", (0.28, 0.29, 0.32), roughness=0.40, metallic=0.82, spec=0.56),
        make_pbr_solid_mat("H135_Yellow",  (0.96, 0.78, 0.08), roughness=0.32, metallic=0.06, spec=0.50),
        make_pbr_solid_mat("H135_White",   (0.94, 0.95, 0.96), roughness=0.32, metallic=0.06, spec=0.54),
        make_pbr_solid_mat("H135_Int",     (0.18, 0.20, 0.24), roughness=0.76, metallic=0.06, spec=0.22),
        make_pbr_solid_mat("H135_Beacon",  (0.98, 0.10, 0.08), roughness=0.14, metallic=0.0, spec=0.82,
                           emission=(1.0, 0.14, 0.08), emission_strength=1.5),
    ]
    M_FUSE, M_ORG, M_NAV, M_GLS, M_CRB, M_CHR, M_EXH, M_YEL, M_WHT, M_INT, M_BCN = range(len(mats))

    cb = CraftBuilder()
    # Local origin z = 0.0 = helipad deck surface!
    fr = CraftFrame(Vector((0.0, 0.0, 0.0)), heading_deg=0.0)

    # A. 24-Segment Smooth Sculpted Teardrop Airbus H135 Fuselage + Tail Boom (fx = +3.55 -> -6.45 m)
    #    Split cleanly into PORT (top UV half) & STARBOARD (bottom UV half) so CHRISTOPH 7 & D-HZSI read cleanly!
    h135_st = [
        # (fx, zc, rw, rht, rhb)
        ( 3.55, 1.10, 0.05, 0.05, 0.05),
        ( 3.35, 1.12, 0.36, 0.26, 0.24),
        ( 2.95, 1.18, 0.64, 0.44, 0.36),
        ( 2.35, 1.38, 0.84, 0.68, 0.50),
        ( 1.55, 1.56, 0.95, 0.88, 0.66),
        ( 0.55, 1.62, 0.98, 0.94, 0.72),
        (-0.55, 1.62, 0.96, 0.94, 0.72),
        (-1.55, 1.64, 0.84, 0.88, 0.64),
        (-2.35, 1.78, 0.54, 0.56, 0.46),
        (-3.10, 1.98, 0.30, 0.32, 0.28),
        (-4.50, 2.10, 0.22, 0.24, 0.20),
        (-6.20, 2.18, 0.16, 0.18, 0.15),
    ]
    n_side = 12
    for sy, is_stbd in [(-1.0, False), (1.0, True)]:
        r_pts, r_uvs, ctrs = [], [], []
        for fx, zc, rw, rht, rhb in h135_st:
            ctrs.append(fr.pt(fx, 0.0, zc))
            u = (3.60 - fx) / 10.40
            if is_stbd:
                u = 1.0 - u
            u = max(0.002, min(0.998, u))
            rp, ru = [], []
            for k in range(n_side + 1):
                deg = -90.0 + 180.0 * (k / n_side)
                ang = math.radians(deg)
                s_a = math.sin(ang)
                rh = rht if s_a >= 0 else rhb
                rp.append(fr.pt(fx, sy * math.cos(ang) * rw, zc + s_a * rh))
                v_base = 0.0 if is_stbd else 0.5
                ru.append((u, v_base + 0.004 + 0.492 * (k / n_side)))
            r_pts.append(rp)
            r_uvs.append(ru)
        cb.add_loft_welded(r_pts, r_uvs, M_FUSE, smooth=True, close_loop=False, centers=ctrs)

    # B. Wrap-Around Glazed Bubble Cockpit Canopy + Interior Twin Pilot Seats & Medical Stretcher!
    # Interior cockpit glare-shield, twin pilot seats & orange/white patient stretcher visible through glass!
    cb.add_box_uv(fr, 1.55, 2.45, -0.68, 0.68, 1.15, 1.56, M_INT)
    for sy in (-0.36, 0.36):
        cb.add_box_uv(fr, 0.95, 1.42, sy - 0.22, sy + 0.22, 1.05, 1.88, M_INT)
    # Medical stretcher (Trage) in aft cabin bay
    cb.add_box_uv(fr, -1.25, 0.45, -0.55, 0.12, 1.15, 1.36, M_WHT)
    cb.add_box_uv(fr, -1.18, 0.38, -0.50, 0.08, 1.36, 1.48, M_ORG)
    # Smooth wrap-around dark-tinted cockpit windshield bubble hugging nose brow cleanly proud of orange skin
    cb_st = [
        (2.92, 1.24, 0.64, 0.43),
        (2.42, 1.44, 0.86, 0.66),
        (1.75, 1.60, 0.97, 0.85),
        (1.22, 1.66, 0.99, 0.89),
    ]
    g_r, g_u, g_c = [], [], []
    for fx, zc, rw, rh in cb_st:
        g_c.append(fr.pt(fx, 0.0, zc))
        rp = []
        for k in range(13):
            ang = math.radians(-78.0 + 156.0 * (k / 12.0))
            rp.append(fr.pt(fx, math.sin(ang) * (rw + 0.045), zc + math.cos(ang) * (rh + 0.045)))
        g_r.append(rp)
        g_u.append([(0.5, 0.5)] * 13)
    cb.add_loft_welded(g_r, g_u, M_GLS, smooth=True, close_loop=False, centers=g_c)
    # Crisp dark carbon center windshield post + flanking door A-pillars + top brow arch
    cb.add_smooth_cyl(fr.pt(2.96, 0.0, 1.66), fr.pt(1.24, 0.0, 2.58), 0.030, 0.030, 8, M_CRB)
    for sy in (-1.0, 1.0):
        cb.add_smooth_cyl(fr.pt(2.48, sy * 0.72, 1.72), fr.pt(1.24, sy * 0.78, 2.30), 0.026, 0.026, 6, M_CRB)

    # C. Sculpted Twin-Turbine Doghouse Cowling + Dual Screened Intakes + Twin Metallic Exhaust Nozzles!
    dh_st = [
        ( 1.25, 2.40, 0.22, 0.10),
        ( 0.75, 2.46, 0.54, 0.34),
        (-0.20, 2.52, 0.60, 0.42),
        (-1.25, 2.48, 0.56, 0.38),
        (-2.15, 2.34, 0.34, 0.24),
    ]
    d_r, d_u, d_c = [], [], []
    for fx, zc, rw, rh in dh_st:
        d_c.append(fr.pt(fx, 0.0, zc - 0.10))
        d_r.append([fr.pt(fx, math.cos(math.pi * k / 12.0) * rw, zc + math.sin(math.pi * k / 12.0) * rh) for k in range(13)])
        d_u.append([(0.5, 0.5)] * 13)
    cb.add_loft_welded(d_r, d_u, M_ORG, smooth=True, close_loop=False, centers=d_c)
    for sy in (-0.28, 0.28):
        # Forward intake ducts & twin rear metallic turbine exhaust pipes
        cb.add_smooth_cyl(fr.pt(0.65, sy, 2.66), fr.pt(0.95, sy, 2.64), 0.15, 0.14, 10, M_CRB)
        cb.add_smooth_cyl(fr.pt(-1.75, sy, 2.54), fr.pt(-2.32, sy * 1.15, 2.46), 0.14, 0.12, 12, M_EXH)

    # D. ICONIC AIRBUS H135 SHROUDED FENESTRON TAIL ROTOR + SWEPT FIN + HORIZONTAL STABILIZER!
    # True 3D Annular Fenestron Shroud Ring centered at (fx = -6.35, y = 0, z = 2.22), R_in=0.46, R_out=0.64!
    f_cx, f_cz = -6.38, 2.22
    r_in, r_out, hw_f = 0.46, 0.65, 0.14
    n_fen = 20
    # Outer shroud ring, inner shroud duct, and port/stbd ring faces
    p_in_L, p_in_R, p_out_L, p_out_R = [], [], [], []
    for k in range(n_fen):
        a = 2.0 * math.pi * k / n_fen
        dx, dz = math.cos(a), math.sin(a)
        p_in_L.append(fr.pt(f_cx + dx * r_in, -hw_f, f_cz + dz * r_in))
        p_in_R.append(fr.pt(f_cx + dx * r_in,  hw_f, f_cz + dz * r_in))
        p_out_L.append(fr.pt(f_cx + dx * r_out, -hw_f, f_cz + dz * r_out))
        p_out_R.append(fr.pt(f_cx + dx * r_out,  hw_f, f_cz + dz * r_out))
    u_zero = [(0.5, 0.5)] * n_fen
    cb.add_loft_welded([p_out_L, p_out_R], [u_zero, u_zero], M_ORG, smooth=True, close_loop=True,
                       centers=[fr.pt(f_cx, -hw_f, f_cz), fr.pt(f_cx, hw_f, f_cz)])
    cb.add_loft_welded([p_in_L, p_in_R], [u_zero, u_zero], M_CRB, smooth=True, close_loop=True,
                       centers=[fr.pt(f_cx, -hw_f, f_cz), fr.pt(f_cx, hw_f, f_cz)], flip_winding=True)
    for k in range(n_fen):
        k1 = (k + 1) % n_fen
        cb.add_quad_outward(p_in_L[k], p_out_L[k], p_out_L[k1], p_in_L[k1], -fr.rt, [(0, 0), (1, 0), (1, 1), (0, 1)], M_ORG)
        cb.add_quad_outward(p_in_R[k], p_out_R[k], p_out_R[k1], p_in_R[k1],  fr.rt, [(0, 0), (1, 0), (1, 1), (0, 1)], M_ORG)
    # Fenestron central gearbox hub + 10 internal angled black fan blades!
    cb.add_smooth_cyl(fr.pt(f_cx, -0.11, f_cz), fr.pt(f_cx, 0.11, f_cz), 0.13, 0.13, 12, M_CRB)
    for bi in range(10):
        ang = 2.0 * math.pi * bi / 10.0 + (0.08 if bi % 2 else -0.05)  # Asymmetric phase spacing like real H135!
        d_rad = fr.fwd * math.cos(ang) + fr.up * math.sin(ang)
        d_tan = (-fr.fwd * math.sin(ang) + fr.up * math.cos(ang)) * 0.042
        c0 = fr.pt(f_cx, 0.0, f_cz) + d_rad * 0.12
        c1 = fr.pt(f_cx, 0.0, f_cz) + d_rad * 0.44
        cb.add_quad_outward(c0 - d_tan - fr.rt * 0.03, c1 - d_tan - fr.rt * 0.03,
                            c1 + d_tan + fr.rt * 0.03, c0 + d_tan + fr.rt * 0.03,
                            fr.rt, [(0, 0), (1, 0), (1, 1), (0, 1)], M_CRB)
    # Upper swept orange vertical fin rising above Fenestron + lower ventral bumper fin!
    v_fin = [
        {"le": fr.pt(-5.88, 0.0, 2.75), "chord": 1.15, "thick_scale": 1.0, "thick_dir": fr.rt, "span_t": 0.0},
        {"le": fr.pt(-6.62, 0.0, 3.82), "chord": 0.68, "thick_scale": 0.85, "thick_dir": fr.rt, "span_t": 1.0},
    ]
    cb.add_airfoil_wing(fr, v_fin, M_ORG, uv_box=(0, 0, 1, 1), n_half=6, thickness=0.14, camber=0.0, cap_tip=True)
    # Lower tail-skid guard fin + horizontal stabilizer with sleek aerodynamic swept navy endplates!
    cb.add_box_uv(fr, -6.48, -6.02, -0.035, 0.035, 1.52, 1.74, M_NAV)
    for sy in (-1.0, 1.0):
        hs_st = [
            {"le": fr.pt(-4.62, sy * 0.16, 2.15), "chord": 0.64, "thick_scale": 0.9, "span_t": 0.0},
            {"le": fr.pt(-4.68, sy * 1.24, 2.16), "chord": 0.54, "thick_scale": 0.85, "span_t": 1.0},
        ]
        cb.add_airfoil_wing(fr, hs_st, M_ORG, uv_box=(0, 0, 1, 1), n_half=6, thickness=0.12, camber=0.0, cap_tip=True)
        # Sleek thin swept vertical stabilizer endplate winglet
        ep_st = [
            {"le": fr.pt(-4.66, sy * 1.25, 1.94), "chord": 0.44, "thick_scale": 0.85, "thick_dir": fr.rt, "span_t": 0.0},
            {"le": fr.pt(-4.72, sy * 1.26, 2.16), "chord": 0.54, "thick_scale": 0.90, "thick_dir": fr.rt, "span_t": 0.5},
            {"le": fr.pt(-4.84, sy * 1.25, 2.40), "chord": 0.36, "thick_scale": 0.80, "thick_dir": fr.rt, "span_t": 1.0},
        ]
        cb.add_airfoil_wing(fr, ep_st, M_NAV, uv_box=(0, 0, 1, 1), n_half=5, thickness=0.08, camber=0.0, cap_tip=True)

    # E. 4-BLADE BEARINGLESS MAIN ROTOR HEAD (10.2 m DIAMETER) + NACA CARBON BLADES + YELLOW TIPS!
    hub = fr.pt(0.08, 0.0, 3.38)
    cb.add_smooth_cyl(fr.pt(0.08, 0.0, 2.86), hub + fr.up * 0.14, 0.11, 0.12, 14, M_CHR)
    cb.add_smooth_cyl(hub - fr.up * 0.24, hub - fr.up * 0.10, 0.24, 0.22, 14, M_CRB)  # Swashplate
    cb.add_smooth_cyl(hub + fr.up * 0.06, hub + fr.up * 0.28, 0.34, 0.18, 16, M_ORG)  # Aerodynamic rotor cap
    for bi in range(4):
        ang_b = math.radians(34.0 + bi * 90.0)
        b_fr = CraftFrame.from_axes(hub + fr.up * 0.10,
                                    fr.fwd * math.cos(ang_b) + fr.rt * math.sin(ang_b),
                                    -fr.fwd * math.sin(ang_b) + fr.rt * math.cos(ang_b),
                                    fr.up)
        # Pitch control link rod
        cb.add_smooth_cyl(b_fr.pt(0.18, 0.0, -0.22), b_fr.pt(0.24, 0.0, 0.02), 0.022, 0.022, 6, M_CHR)
        # Tapered carbon-black NACA airfoil main rotor blade (length 5.10 m, subtle realistic static droop!)
        bl_st = [
            {"le": b_fr.pt(0.26,  0.14,  0.00), "chord": 0.26, "chord_dir": -b_fr.rt, "thick_scale": 1.0, "span_t": 0.0},
            {"le": b_fr.pt(2.60,  0.15, -0.05), "chord": 0.29, "chord_dir": -b_fr.rt, "thick_scale": 0.9, "span_t": 0.5},
            {"le": b_fr.pt(4.78,  0.14, -0.14), "chord": 0.28, "chord_dir": -b_fr.rt, "thick_scale": 0.85, "span_t": 0.94},
        ]
        cb.add_airfoil_wing(b_fr, bl_st, M_CRB, uv_box=(0, 0, 1, 1), n_half=6, thickness=0.12, camber=0.015, cap_tip=False)
        # High-visibility yellow safety rotor tip cap (4.78 .. 5.12 m)
        tip_st = [
            {"le": b_fr.pt(4.78, 0.14, -0.14), "chord": 0.28, "chord_dir": -b_fr.rt, "thick_scale": 0.85, "span_t": 0.0},
            {"le": b_fr.pt(5.12, 0.12, -0.16), "chord": 0.22, "chord_dir": -b_fr.rt, "thick_scale": 0.78, "span_t": 1.0},
        ]
        cb.add_airfoil_wing(b_fr, tip_st, M_YEL, uv_box=(0, 0, 1, 1), n_half=5, thickness=0.11, camber=0.01, cap_tip=True)

    # F. TUBULAR SKID LANDING GEAR + BOARDING STEPS + RESCUE HOIST + SEARCHLIGHT + WIRE CUTTERS!
    for sy in (-1.0, 1.0):
        # Main black skid tube flush on z=0.065 + curved front upturned toe + rear wear shoe
        cb.add_smooth_cyl(fr.pt(-1.65, sy * 1.08, 0.065), fr.pt(2.10, sy * 1.08, 0.065), 0.062, 0.062, 12, M_CRB)
        cb.add_smooth_cyl(fr.pt(2.10, sy * 1.08, 0.065), fr.pt(2.58, sy * 1.08, 0.36), 0.060, 0.044, 10, M_CRB)
        # Non-slip boarding step running outboard of skid
        cb.add_box_uv(fr, -0.65, 1.25, sy * 1.08, sy * 1.26, 0.18, 0.24, M_CRB)
        # Forward & aft cross-tubes arching cleanly into fuselage belly!
        for sx_t in (-0.98, 0.92):
            cb.add_smooth_cyl(fr.pt(sx_t, sy * 1.08, 0.08), fr.pt(sx_t + 0.06, sy * 0.62, 0.96), 0.048, 0.048, 10, M_CRB)
    # External Rescue Winch Hoist mounted above starboard sliding door (+rt)!
    cb.add_smooth_cyl(fr.pt(0.05, 0.85, 2.22), fr.pt(0.05, 1.42, 2.28), 0.042, 0.042, 8, M_CHR)
    cb.add_smooth_cyl(fr.pt(-0.22, 1.42, 2.26), fr.pt(0.32, 1.42, 2.26), 0.14, 0.14, 12, M_CRB)
    # Under-nose SX-16 Nightsun Searchlight + sleek compact swept wire-strike cutters + red beacons!
    cb.add_smooth_cyl(fr.pt(2.72, 0.0, 0.72), fr.pt(3.12, 0.0, 0.70), 0.12, 0.14, 12, M_CRB)
    cb.add_smooth_cyl(fr.pt(3.10, 0.0, 0.70), fr.pt(3.15, 0.0, 0.70), 0.12, 0.12, 12, M_WHT)
    # Compact swept roof & chin wire-strike deflector blades (anchored flush to cockpit brow/chin!)
    cb.add_smooth_cyl(fr.pt(1.38, 0.0, 2.50), fr.pt(1.18, 0.0, 2.74), 0.018, 0.010, 6, M_CRB)
    cb.add_smooth_cyl(fr.pt(2.42, 0.0, 0.92), fr.pt(2.26, 0.0, 0.72), 0.018, 0.010, 6, M_CRB)
    cb.add_smooth_cyl(fr.pt(-0.40, 0.0, 0.88), fr.pt(-0.40, 0.0, 0.74), 0.06, 0.05, 10, M_BCN)
    cb.add_smooth_cyl(fr.pt(-6.35, 0.0, 3.80), fr.pt(-6.35, 0.0, 3.96), 0.05, 0.04, 10, M_BCN)

    glb_path = os.path.join(OUT_GAME, "kassel_christoph7_h135.glb")
    blend_path = os.path.join(EXP_DIR, "kassel_christoph7_h135.blend")
    tris, n_mats = export_craft_glb(cb, mats, "Christoph7_H135_DHZSI", glb_path, blend_path)
    print(f"[EXPORT-HELI] kassel_christoph7_h135.glb: {tris} tris | {n_mats} mats")
    verify_glb_quality(glb_path)


if __name__ == "__main__":
    only = [a for a in sys.argv if a.startswith("--only=")]
    target = only[0].split("=", 1)[1] if only else "all"
    if target in ("all", "ferry"):
        build_weser_ferry()
    if target in ("all", "hessen"):
        build_ms_hessen_excursion_ship()
    if target in ("all", "heli"):
        build_christoph7_h135()
    print("=== Bonus Hero Craft build complete ===")
