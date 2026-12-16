# -*- coding: utf-8 -*-
"""
Modular 3-GLB 3D Architectural Builder for Wave 14:
  1. kassel_waldau_historic_village.glb     (Historic 1756 Ev. Kirche Waldau w/ dark quarry-stone
                                             Wehrturm, gold-on-navy clock & red-clay pyramid spire,
                                             timber-framed Rathaus Waldau, authentic Hessian 3D
                                             Fachwerk village core, Gewerbegebiet gateway sign &
                                             KVG bus stop along Bergshaeuser Strasse!)
  2. lohfelden_town_center.glb              (Modern civic Rathaus Lohfelden & glazed Buergerhaus
                                             w/ cobblestone Rathausplatz fountain & civic flags,
                                             historic Ev. Kirche Crumbach w/ slate spire, Hauptstr.
                                             REWE / Sparkasse / Apotheke strip, KVG bus hub &
                                             real HVBG LoD2 Hessian homes!)
  3. kassel_harleshausen_erloeserkirche.glb (Iconic Reform-style Ev. Erloeserkirche Harleshausen
                                             w/ cream-white stucco & sandstone-quoin tower, 44m
                                             dark-slate needle spire w/ white Roman-numeral clocks
                                             & golden weathercock, twin side gables w/ stained-glass
                                             rose windows, Fachwerk foothill core & Harleshaeuser Str.!)

Strictly English/German identifiers and comments (ZERO Cyrillic).
Strictly ZERO static vehicles or duplicate tram tracks.
"""

import os
import sys
import json
import math
import random

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave14_common import (
    ANCHORS, MASKS, OBBS_JSON, terrain_h, min_road_dist, ensure_textures,
    LocalFrame, LocalRot, make_w14_materials, export_w14_glb,
    add_sign_plate, add_recessed_window, add_hessian_fachwerk_or_stucco_house,
    add_kvg_bus_shelter, add_deciduous_tree, add_conifer_tree,
    clear_scene, ArchBuilder,
    M_FACHWERK, M_QUARRY, M_SANDSTONE, M_CREAM, M_OCHRE, M_TERRA, M_SAGE,
    M_RCLAY, M_RSLATE, M_COPPER, M_COBBLE, M_CONC, M_GRASS, M_ATLAS,
    M_WHITE, M_DARK, M_STEEL, M_GLASS, M_GOLD, M_WATER, M_BRICK, M_RED,
    M_BLUE, M_YELLOW, M_BARK, M_LEAF1, M_LEAF2, M_PINE,
)
from mathutils import Vector

with open(OBBS_JSON, "r") as _f:
    _OBBS_ALL = json.load(_f)


# ==============================================================================
# GLB 1: KASSEL-WALDAU HISTORIC VILLAGE (EV. KIRCHE WALDAU + FACHWERK CORE!)
# ==============================================================================
def build_waldau_historic_village():
    clear_scene()
    ensure_textures()
    mats = make_w14_materials()
    fr = LocalFrame(*ANCHORS["kassel_waldau_historic_village"], zone="waldau")
    ab = ArchBuilder()
    rng = random.Random(3412314)

    # 1. HISTORIC 1756 EV. KIRCHE WALDAU (exact LoD2 tower 7793.9,-4203.1 + nave 7807.1,-4206.3, deg=-8.6!)
    #    100% faithful to 04_wiki_waldau_1.jpg: rugged brown-ochre quarry-stone Wehrturm + steep red-clay pyramid roof!
    lr_wk = LocalRot(fr, 7800.5, -4204.7, deg=-8.6)
    yw_min, _, yw_avg = lr_wk.min_max_h(-14.0, 20.0, -7.0, 7.0)
    y0 = max(yw_avg, terrain_h(7800.5, -4204.7, "waldau"))

    # A. Rugged Quarry-Stone Fortified Bell Tower (Wehrturm, u=-11.2..-3.4, 7.8 x 7.8 m, h=+21.5 m!)
    lr_wk.box(ab, -11.2, -3.4, -3.9, 3.9, yw_min - 4.0, y0 + 21.5, M_QUARRY, M_RCLAY, 4.5)
    # Stone stringcourse cornice ledge around tower at +16.2 m (clearly visible in 04_wiki_waldau_1.jpg!)
    lr_wk.box(ab, -11.45, -3.15, -4.15, 4.15, y0 + 16.0, y0 + 16.55, M_SANDSTONE, M_SANDSTONE, 3.0)
    # Twin Gothic louvered belfry openings on all 4 sides + gold-on-navy round tower clocks!
    for side_t, wc, pos_a in (("W", -11.2, 0.0), ("E", -3.4, 0.0), ("S", 3.9, -7.3), ("N", -3.9, -7.3)):
        add_recessed_window(ab, lr_wk, side_t, pos_a - 0.85, y0 + 17.5, y0 + 20.2, 1.05, wc, M_SANDSTONE, M_DARK, M_SANDSTONE, 0.30, proud_box=True)
        add_recessed_window(ab, lr_wk, side_t, pos_a + 0.85, y0 + 17.5, y0 + 20.2, 1.05, wc, M_SANDSTONE, M_DARK, M_SANDSTONE, 0.30, proud_box=True)
        add_recessed_window(ab, lr_wk, side_t, pos_a, y0 + 11.8, y0 + 14.8, 1.30, wc, M_SANDSTONE, M_DARK, M_SANDSTONE, 0.28, proud_box=True)
    # Iconic Gold-on-Navy Round Tower Clocks on South, North & West tower walls (04_wiki_waldau_1.jpg!)
    add_sign_plate(ab, lr_wk.pt(-9.2,  4.06, y0 + 18.8),  lr_wk.ev, lr_wk.ez, 1.95, 1.95, "clock_waldau", M_ATLAS, M_QUARRY, 0.12)
    add_sign_plate(ab, lr_wk.pt(-9.2, -4.06, y0 + 18.8), -lr_wk.ev, lr_wk.ez, 1.95, 1.95, "clock_waldau", M_ATLAS, M_QUARRY, 0.12)
    add_sign_plate(ab, lr_wk.pt(-11.36, 0.0, y0 + 18.8), -lr_wk.eu, lr_wk.ez, 1.95, 1.95, "clock_waldau", M_ATLAS, M_QUARRY, 0.12)
    # Steep Red-Clay Tiled Pyramid/Hipped Tower Roof (+21.4..+29.4 m) + Golden Orb & Wrought-Iron Cross (+31.8 m!)
    t0, t1, t2, t3 = (lr_wk.pt(-11.8, -4.5, y0 + 21.4), lr_wk.pt(-2.8, -4.5, y0 + 21.4),
                      lr_wk.pt(-2.8,  4.5, y0 + 21.4), lr_wk.pt(-11.8,  4.5, y0 + 21.4))
    tr0, tr1 = lr_wk.pt(-7.3, -1.2, y0 + 29.4), lr_wk.pt(-7.3, 1.2, y0 + 29.4)
    ab.add_quad(t1, t0, tr0, tr1, [(0, 0), (3, 0), (1, 3), (0, 3)], M_RCLAY)
    ab.add_quad(t3, t2, tr1, tr0, [(0, 0), (3, 0), (1, 3), (0, 3)], M_RCLAY)
    ab.add_tri(t0, t3, tr0, [(0, 0), (3, 0), (1.5, 3)], M_RCLAY)
    ab.add_tri(t2, t1, tr1, [(0, 0), (3, 0), (1.5, 3)], M_RCLAY)
    pt_cr = lr_wk.pt(-7.3, 0.0, y0 + 29.3)
    ab.add_textured_cyl(pt_cr, pt_cr + Vector((0, 0, 0.55)), 0.30, 0.30, 8, M_GOLD, uv_scale=1.0)
    ab.add_beam(pt_cr + Vector((0, 0, 0.5)), pt_cr + Vector((0, 0, 2.75)), 0.10, 0.10, M_DARK)
    ab.add_beam(pt_cr + Vector((0, 0, 2.1)) - lr_wk.ev * 0.65, pt_cr + Vector((0, 0, 2.1)) + lr_wk.ev * 0.65, 0.10, 0.10, M_DARK)

    # B. Weathered Quarry-Stone Church Nave (u=-3.6..+18.2, v=-6.0..+6.0, h=+9.6 m + steep red-clay gable roof!)
    lr_wk.box(ab, -3.6, 18.2, -6.0, 6.0, yw_min - 4.0, y0 + 9.6, M_QUARRY, M_RCLAY, 4.8)
    n0, n1 = lr_wk.pt(-3.8, -6.5, y0 + 9.5), lr_wk.pt(18.7, -6.5, y0 + 9.5)
    s0, s1 = lr_wk.pt(-3.8,  6.5, y0 + 9.5), lr_wk.pt(18.7,  6.5, y0 + 9.5)
    r0, r1 = lr_wk.pt(-3.8,  0.0, y0 + 16.2), lr_wk.pt(18.7,  0.0, y0 + 16.2)
    ab.add_quad(n1, n0, r0, r1, [(0, 0), (7, 0), (7, 3), (0, 3)], M_RCLAY)
    ab.add_quad(s0, s1, r1, r0, [(0, 0), (7, 0), (7, 3), (0, 3)], M_RCLAY)
    ab.add_tri(lr_wk.pt(18.2, 6.0, y0 + 9.6), lr_wk.pt(18.2, -6.0, y0 + 9.6), lr_wk.pt(18.2, 0.0, y0 + 16.2), [(0, 0), (4, 0), (2, 2)], M_QUARRY)
    for uk_n in (0.5, 5.5, 10.5, 15.0):
        add_recessed_window(ab, lr_wk, "S", uk_n, y0 + 2.4, y0 + 7.2, 1.85, 6.0, M_SANDSTONE, M_GLASS, M_SANDSTONE, 0.28, proud_box=True)
        add_recessed_window(ab, lr_wk, "N", uk_n, y0 + 2.4, y0 + 7.2, 1.85, -6.0, M_SANDSTONE, M_GLASS, M_SANDSTONE, 0.28, proud_box=True)
    # Churchyard low stone retaining wall & cobblestone apron (strictly inside churchyard, clear of road!)
    lr_wk.box(ab, -13.5, 20.5, -8.5, 8.5, yw_min - 2.5, y0 + 0.10, M_QUARRY, M_COBBLE, 6.0)

    # 2. HISTORIC TIMBER-FRAMED 'RATHAUS WALDAU' + AUTHENTIC HESSIAN 3D FACHWERK VILLAGE HOMES!
    msk = MASKS["kassel_waldau_historic_village"]
    built_w = 0
    rathaus_done = False
    for obb in sorted(_OBBS_ALL["waldau"], key=lambda x: -x["area"]):
        cx, cz = obb["cx"], obb["cz"]
        if not (msk["minX"] <= cx <= msk["maxX"] and msk["minZ"] <= cz <= msk["maxZ"]):
            continue
        if obb["area"] < 65.0:
            continue
        # Exclude hand-crafted Ev. Kirche Waldau footprint!
        if 7782.0 <= cx <= 7824.0 and -4218.0 <= cz <= -4190.0:
            continue
        # Dress the prime historic civic building near church as timber-framed 'Rathaus Waldau'!
        if not rathaus_done and 7700.0 <= cx <= 7880.0 and -4240.0 <= cz <= -4130.0 and obb["area"] >= 140.0:
            add_hessian_fachwerk_or_stucco_house(ab, fr, obb, rng, fachwerk_prob=1.0, shop_key="rathaus_waldau")
            rathaus_done = True
        else:
            add_hessian_fachwerk_or_stucco_house(ab, fr, obb, rng, fachwerk_prob=0.62)
        built_w += 1
        if built_w >= 62:
            break
    print(f"  [WALDAU] Built Ev. Kirche Waldau (1756) + Rathaus Waldau + {built_w} Hessian Fachwerk/village homes")

    # 3. WALDAU VILLAGE STREETSCAPE: KVG Bus Stop + 'Kassel-Waldau / Gewerbegebiet' Gateway Sign + Linden Trees!
    if min_road_dist(7764.0, -4222.0, "waldau") >= 1.5:
        add_kvg_bus_shelter(ab, fr, 7764.0, -4222.0, deg=-8.0)
    # Iconic German yellow/blue town & Gewerbegebiet gateway sign on Bergshaeuser Strasse west entry!
    p_gw = fr.terrain_pt(7684.0, -4218.0)
    ab.add_cyl(p_gw - Vector((0, 0, 0.5)), p_gw + Vector((0, 0, 3.6)), 0.07, 0.07, 6, M_STEEL)
    ab.add_cyl(p_gw + Vector((2.6, 0, -0.5)), p_gw + Vector((2.6, 0, 3.6)), 0.07, 0.07, 6, M_STEEL)
    add_sign_plate(ab, p_gw + Vector((1.3, 0, 2.85)), Vector((0, -1, 0)), Vector((0, 0, 1)), 3.2, 1.65, "waldau_gewerbe", M_ATLAS, M_STEEL, 0.08, double_sided=True)
    # Waldau churchyard & village kept clear of legacy baked trees (DriveSim spawns real instanced PBR trees).

    return export_w14_glb(ab, mats, "Kassel_Waldau_Historic_Village", "kassel_waldau_historic_village")


# ==============================================================================
# GLB 2: LOHFELDEN TOWN CENTER (RATHAUS + BUERGERHAUS + KIRCHE CRUMBACH + HAUPTSTR.)
# ==============================================================================
def build_lohfelden_town_center():
    clear_scene()
    ensure_textures()
    mats = make_w14_materials()
    fr = LocalFrame(*ANCHORS["lohfelden_town_center"], zone="lohfelden")
    ab = ArchBuilder()
    rng = random.Random(3425314)

    # 1. MODERN CIVIC RATHAUS LOHFELDEN & BUERGERHAUS COMPLEX (exact LoD2 cx=9847.6,-2751.7 & 9829.3,-2736.3, deg=-40.0!)
    lr_rh = LocalRot(fr, 9842.0, -2746.0, deg=-40.0)
    yr_min, _, yr_avg = lr_rh.min_max_h(-24.0, 24.0, -26.0, 26.0)
    y0 = max(yr_avg, terrain_h(9842.0, -2746.0, "lohfelden"))

    # Paved cobblestone Rathausplatz civic forecourt facing Hauptstrasse (v = +18..+32 m, clear of road!)
    lr_rh.box(ab, -22.0, 22.0, 12.0, 28.0, yr_min - 3.0, y0 + 0.12, M_SANDSTONE, M_COBBLE, 6.5)
    # Octagonal sandstone town plaza fountain centered on Rathausplatz!
    pf = lr_rh.pt(0.0, 21.5, y0 + 0.12)
    ab.add_textured_cyl(pf, pf + Vector((0, 0, 0.85)), 3.6, 3.5, 8, M_SANDSTONE, uv_scale=3.0, smooth=False)
    ab.add_textured_cyl(pf + Vector((0, 0, 0.78)), pf + Vector((0, 0, 0.92)), 3.1, 3.1, 8, M_WATER, uv_scale=3.0)
    ab.add_textured_cyl(pf + Vector((0, 0, 0.85)), pf + Vector((0, 0, 2.85)), 0.55, 0.28, 8, M_SANDSTONE, uv_scale=2.0)
    # 3 Civic Flagpoles (Germany / Hesse / Lohfelden) flanking Rathaus entrance!
    for uf_f, m_fl in ((-15.0, M_RED), (-12.5, M_BLUE), (-10.0, M_YELLOW)):
        p_fp = lr_rh.pt(uf_f, 22.0, y0 + 0.12)
        ab.add_cyl(p_fp - Vector((0, 0, 0.5)), p_fp + Vector((0, 0, 9.2)), 0.08, 0.05, 6, M_STEEL)
        lr_rh.box(ab, uf_f + 0.08, uf_f + 1.85, 21.94, 22.06, y0 + 7.4, y0 + 8.95, m_fl, m_fl, 2.0)

    # A. Stately 3-Story Modern Civic 'Rathaus Lohfelden' Wing (u=-20..+18, v=-4..+12, h=+11.2 m!)
    lr_rh.box(ab, -20.0, 18.0, -4.0, 12.0, yr_min - 4.0, y0 + 11.0, M_CREAM, M_RSLATE, 5.0)
    lr_rh.box(ab, -20.2, 18.2, -4.2, 12.2, yr_min - 4.0, y0 + 2.8, M_SANDSTONE, M_SANDSTONE, 4.5)
    # Glazed Civic Atrium Entrance Pavilion projecting onto Rathausplatz + 'RATHAUS LOHFELDEN' sign!
    lr_rh.box(ab, -6.5, 6.5, 11.8, 15.8, y0, y0 + 9.2, M_GLASS, M_COPPER, 4.0)
    lr_rh.box(ab, -7.2, 7.2, 11.6, 16.5, y0 + 4.4, y0 + 4.9, M_DARK, M_STEEL, 3.0)
    add_sign_plate(ab, lr_rh.pt(0.0, 16.0, y0 + 8.2), lr_rh.ev, lr_rh.ez, 11.5, 2.2, "rathaus_lohfelden", M_ATLAS, M_DARK, 0.12)
    for uk_r in (-15.0, -10.5, 10.5, 15.0):
        add_recessed_window(ab, lr_rh, "S", uk_r, y0 + 3.6, y0 + 6.4, 3.0, 12.0, M_DARK, M_GLASS, M_SANDSTONE, 0.24, proud_box=True)
        add_recessed_window(ab, lr_rh, "S", uk_r, y0 + 7.4, y0 + 9.8, 3.0, 12.0, M_DARK, M_GLASS, M_SANDSTONE, 0.24, proud_box=True)
    # Steep slate hipped civic roof over Rathaus!
    n0, n1 = lr_rh.pt(-20.6, -4.6, y0 + 11.0), lr_rh.pt(18.6, -4.6, y0 + 11.0)
    s0, s1 = lr_rh.pt(-20.6, 12.6, y0 + 11.0), lr_rh.pt(18.6, 12.6, y0 + 11.0)
    r0, r1 = lr_rh.pt(-14.0, 4.0, y0 + 16.2), lr_rh.pt(12.0, 4.0, y0 + 16.2)
    ab.add_quad(n1, n0, r0, r1, [(0, 0), (10, 0), (10, 3), (0, 3)], M_RSLATE)
    ab.add_quad(s0, s1, r1, r0, [(0, 0), (10, 0), (10, 3), (0, 3)], M_RSLATE)
    ab.add_tri(n0, s0, r0, [(0, 0), (5, 0), (2.5, 3)], M_RSLATE)
    ab.add_tri(s1, n1, r1, [(0, 0), (5, 0), (2.5, 3)], M_RSLATE)

    # B. Connected Modern Glazed 'Buergerhaus Lohfelden' Cultural Hall (u=-18..+18, v=-24..-4, h=+8.4 m!)
    lr_rh.box(ab, -18.0, 18.0, -24.0, -4.0, yr_min - 4.0, y0 + 8.4, M_BRICK, M_RSLATE, 5.0)
    lr_rh.box(ab, -14.0, 14.0, -20.0, -8.0, y0 + 8.4, y0 + 10.8, M_GLASS, M_COPPER, 4.0)  # Copper-crowned skylight hall lantern!
    add_sign_plate(ab, lr_rh.pt(18.18, -14.0, y0 + 6.8), lr_rh.eu, lr_rh.ez, 13.5, 2.3, "buergerhaus_sign", M_ATLAS, M_DARK, 0.12)
    for vk_b in (-19.0, -14.0, -9.0):
        add_recessed_window(ab, lr_rh, "E", vk_b, y0 + 1.2, y0 + 5.2, 3.6, 18.0, M_DARK, M_GLASS, M_SANDSTONE, 0.24, proud_box=True)
        add_recessed_window(ab, lr_rh, "W", vk_b, y0 + 1.2, y0 + 5.2, 3.6, -18.0, M_DARK, M_GLASS, M_SANDSTONE, 0.24, proud_box=True)

    # 2. HISTORIC EV. KIRCHE CRUMBACH (exact LoD2 cx=9779.0, cz=-2707.4, deg=-40.1 along Hauptstrasse!)
    lr_kc = LocalRot(fr, 9779.0, -2707.4, deg=-40.1)
    yk_min, _, yk_avg = lr_kc.min_max_h(-14.0, 14.0, -7.0, 7.0)
    yk0 = max(yk_avg, terrain_h(9779.0, -2707.4, "lohfelden"))
    # Stone-and-stucco parish nave (u=-6..+13, v=-6.2..+6.2, h=+9.4 m) + steep dark-slate roof!
    lr_kc.box(ab, -6.0, 13.0, -6.2, 6.2, yk_min - 4.0, yk0 + 9.4, M_CREAM, M_RSLATE, 4.8)
    lr_kc.box(ab, -6.15, 13.15, -6.35, 6.35, yk_min - 4.0, yk0 + 2.2, M_SANDSTONE, M_SANDSTONE, 4.2)
    ab.add_quad(lr_kc.pt(13.4, -6.7, yk0 + 9.3), lr_kc.pt(-6.2, -6.7, yk0 + 9.3),
                lr_kc.pt(-6.2, 0.0, yk0 + 15.8), lr_kc.pt(13.4, 0.0, yk0 + 15.8), [(0, 0), (6, 0), (6, 3), (0, 3)], M_RSLATE)
    ab.add_quad(lr_kc.pt(-6.2, 6.7, yk0 + 9.3), lr_kc.pt(13.4, 6.7, yk0 + 9.3),
                lr_kc.pt(13.4, 0.0, yk0 + 15.8), lr_kc.pt(-6.2, 0.0, yk0 + 15.8), [(0, 0), (6, 0), (6, 3), (0, 3)], M_RSLATE)
    ab.add_tri(lr_kc.pt(13.0, 6.2, yk0 + 9.4), lr_kc.pt(13.0, -6.2, yk0 + 9.4), lr_kc.pt(13.0, 0.0, yk0 + 15.8), [(0, 0), (4, 0), (2, 2)], M_CREAM)
    for uk_c in (-1.5, 3.5, 8.5):
        add_recessed_window(ab, lr_kc, "S", uk_c, yk0 + 2.6, yk0 + 7.4, 1.85, 6.2, M_SANDSTONE, M_GLASS, M_SANDSTONE, 0.28, proud_box=True)
        add_recessed_window(ab, lr_kc, "N", uk_c, yk0 + 2.6, yk0 + 7.4, 1.85, -6.2, M_SANDSTONE, M_GLASS, M_SANDSTONE, 0.28, proud_box=True)
    # Tall 33m Stone-Quoin Bell Tower + Octagonal Dark-Slate Needle Spire + White Tower Clock!
    lr_kc.box(ab, -12.6, -5.8, -3.5, 3.5, yk_min - 4.0, yk0 + 19.8, M_SANDSTONE, M_RSLATE, 4.2)
    ab.add_textured_cyl(lr_kc.pt(-9.2, 0.0, yk0 + 19.6), lr_kc.pt(-9.2, 0.0, yk0 + 34.0), 3.6, 0.06, 8, M_RSLATE, uv_scale=4.0, smooth=False)
    add_sign_plate(ab, lr_kc.pt(-9.2,  3.62, yk0 + 17.5),  lr_kc.ev, lr_kc.ez, 1.85, 1.85, "clock_harleshausen", M_ATLAS, M_SANDSTONE, 0.10)
    add_sign_plate(ab, lr_kc.pt(-9.2, -3.62, yk0 + 17.5), -lr_kc.ev, lr_kc.ez, 1.85, 1.85, "clock_harleshausen", M_ATLAS, M_SANDSTONE, 0.10)

    # 3. HAUPTSTRASSE RETAIL STRIP (REWE / SPARKASSE / APOTHEKE) & SURROUNDING REAL HVBG LoD2 LOHFELDEN HOMES!
    msk = MASKS["lohfelden_town_center"]
    built_l = 0
    shop_idx = 0
    shop_keys = ["rewe_markt", "sparkasse_apo", "rewe_markt", "sparkasse_apo"]
    for obb in sorted(_OBBS_ALL["lohfelden"], key=lambda x: -x["area"]):
        cx, cz = obb["cx"], obb["cz"]
        if not (msk["minX"] <= cx <= msk["maxX"] and msk["minZ"] <= cz <= msk["maxZ"]):
            continue
        if obb["area"] < 85.0:
            continue
        # Exclude hand-crafted Rathaus/Buergerhaus & Ev. Kirche Crumbach footprints!
        if (9812.0 <= cx <= 9874.0 and -2778.0 <= cz <= -2718.0) or (9762.0 <= cx <= 9798.0 and -2726.0 <= cz <= -2688.0):
            continue
        on_haupt = (abs((cx - 9800.0) * 0.65 - (cz + 2670.0) * 0.76) < 42.0)
        skey = None
        if on_haupt and obb["area"] >= 220.0 and shop_idx < len(shop_keys):
            skey = shop_keys[shop_idx]
            shop_idx += 1
        add_hessian_fachwerk_or_stucco_house(ab, fr, obb, rng, fachwerk_prob=0.28, shop_key=skey)
        built_l += 1
        if built_l >= 56:
            break
    print(f"  [LOHFELDEN] Built Rathaus + Buergerhaus + Ev. Kirche Crumbach + {built_l} Hauptstr./town buildings")

    # 4. KVG BUS HUB 'RATHAUS / KIRCHE CRUMBACH' (05_wiki_lohfelden_1.jpg!) & TOWN-CENTER LINDEN TREES!
    for (bx, bz, bd) in ((9806.0, -2692.0, -40.0), (9882.0, -2756.0, -40.0)):
        if min_road_dist(bx, bz, "lohfelden") >= 1.2:
            add_kvg_bus_shelter(ab, fr, bx, bz, deg=bd)
    # Lohfelden town center kept clear of legacy baked trees (DriveSim spawns real instanced PBR trees).

    return export_w14_glb(ab, mats, "Lohfelden_Town_Center", "lohfelden_town_center")


# ==============================================================================
# GLB 3: KASSEL-HARLESHAUSEN (EV. ERLOESERKIRCHE + FACHWERK FOOTHILL VILLAGE!)
# ==============================================================================
def build_harleshausen_erloeserkirche():
    clear_scene()
    ensure_textures()
    mats = make_w14_materials()
    fr = LocalFrame(*ANCHORS["kassel_harleshausen_erloeserkirche"], zone="harleshausen")
    ab = ArchBuilder()
    rng = random.Random(3412814)

    # 1. ICONIC REFORM-STYLE EV. ERLOESERKIRCHE HARLESHAUSEN (exact LoD2 cx=2692.0, cz=-8940.0, deg=68.0!)
    #    100% faithful to 06_wiki_harleshausen_1.jpg: cream-white stucco + sandstone corner quoins + 43m dark-slate needle spire!
    lr_ek = LocalRot(fr, 2692.0, -8940.0, deg=68.0)
    ye_min, _, ye_avg = lr_ek.min_max_h(-16.0, 18.0, -10.0, 10.0)
    y0 = max(ye_avg, terrain_h(2692.0, -8940.0, "harleshausen"))

    # A. Cream-White Stucco Square Bell Tower w/ Rough-Cut Grey Sandstone Corner Quoins (Eckquaderung!)
    lr_ek.box(ab, -13.4, -5.0, -4.2, 4.2, ye_min - 4.5, y0 + 21.8, M_CREAM, M_RSLATE, 4.8)
    lr_ek.box(ab, -13.6, -4.8, -4.4, 4.4, ye_min - 4.5, y0 + 3.0, M_SANDSTONE, M_SANDSTONE, 4.2)
    # Iconic Sandstone Corner Quoin Pilasters rising all 4 vertical tower corners (06_wiki_harleshausen_1.jpg!)
    for su_q in (-13.5, -4.9):
        for sv_q in (-4.3, 4.3):
            lr_ek.box(ab, su_q - 0.55, su_q + 0.55, sv_q - 0.55, sv_q + 0.55, y0 + 2.8, y0 + 21.9, M_SANDSTONE, M_SANDSTONE, 3.0)
    # Sandstone belfry belt course & twin pointed-arch Gothic louvered belfry openings on all 4 sides!
    lr_ek.box(ab, -13.6, -4.8, -4.4, 4.4, y0 + 16.5, y0 + 17.0, M_SANDSTONE, M_SANDSTONE, 3.5)
    for side_t, wc, pos_a in (("W", -13.4, 0.0), ("E", -5.0, 0.0), ("S", 4.2, -9.2), ("N", -4.2, -9.2)):
        add_recessed_window(ab, lr_ek, side_t, pos_a - 1.35, y0 + 17.2, y0 + 20.8, 1.50, wc, M_SANDSTONE, M_DARK, M_SANDSTONE, 0.32, proud_box=True)
        add_recessed_window(ab, lr_ek, side_t, pos_a + 1.35, y0 + 17.2, y0 + 20.8, 1.50, wc, M_SANDSTONE, M_DARK, M_SANDSTONE, 0.32, proud_box=True)
    # Towering Steep Octagonal Dark-Slate Needle Spire (Spitzhelm, +21.6..+42.8 m!) + White Roman-Numeral Clocks + Golden Weathercock!
    pt_sp = lr_ek.pt(-9.2, 0.0, y0 + 21.6)
    ab.add_textured_cyl(pt_sp, pt_sp + Vector((0, 0, 5.2)), 4.65, 3.55, 8, M_RSLATE, uv_scale=4.0, smooth=False)
    ab.add_textured_cyl(pt_sp + Vector((0, 0, 5.0)), pt_sp + Vector((0, 0, 21.4)), 3.60, 0.05, 8, M_RSLATE, uv_scale=4.0, smooth=False)
    # Crisp White Roman-Numeral Clocks set cleanly into the dark-slate spire base on all 4 sides (06_wiki_harleshausen_1!)
    add_sign_plate(ab, lr_ek.pt(-9.2,  4.12, y0 + 24.0),  lr_ek.ev, lr_ek.ez, 2.35, 2.35, "clock_harleshausen", M_ATLAS, M_RSLATE, 0.14)
    add_sign_plate(ab, lr_ek.pt(-9.2, -4.12, y0 + 24.0), -lr_ek.ev, lr_ek.ez, 2.35, 2.35, "clock_harleshausen", M_ATLAS, M_RSLATE, 0.14)
    add_sign_plate(ab, lr_ek.pt(-13.32, 0.0, y0 + 24.0), -lr_ek.eu, lr_ek.ez, 2.35, 2.35, "clock_harleshausen", M_ATLAS, M_RSLATE, 0.14)
    add_sign_plate(ab, lr_ek.pt( -5.08, 0.0, y0 + 24.0),  lr_ek.eu, lr_ek.ez, 2.35, 2.35, "clock_harleshausen", M_ATLAS, M_RSLATE, 0.14)
    # Golden Finial & Weathercock (Wetterhahn) at +44.8 m!
    p_tip = pt_sp + Vector((0, 0, 21.2))
    ab.add_beam(p_tip, p_tip + Vector((0, 0, 2.4)), 0.10, 0.10, M_GOLD)
    ab.add_textured_cyl(p_tip + Vector((0, 0, 1.0)), p_tip + Vector((0, 0, 1.5)), 0.28, 0.28, 8, M_GOLD, uv_scale=1.0)
    ab.add_beam(p_tip + Vector((0, 0, 2.1)) - lr_ek.eu * 0.55, p_tip + Vector((0, 0, 2.1)) + lr_ek.eu * 0.65, 0.12, 0.45, M_GOLD)

    # B. Dramatic Twin-Gabled White-Stucco Nave w/ Circular Stained-Glass Rose Windows (06_wiki_harleshausen_1 right!)
    lr_ek.box(ab, -5.2, 16.5, -8.5, 8.5, ye_min - 4.5, y0 + 11.4, M_CREAM, M_RSLATE, 4.8)
    lr_ek.box(ab, -5.35, 16.65, -8.65, 8.65, ye_min - 4.5, y0 + 2.6, M_SANDSTONE, M_SANDSTONE, 4.2)
    # Steep dark-slate main gable roof over nave
    ab.add_quad(lr_ek.pt(16.9, -9.0, y0 + 11.3), lr_ek.pt(-5.4, -9.0, y0 + 11.3),
                lr_ek.pt(-5.4, 0.0, y0 + 18.8), lr_ek.pt(16.9, 0.0, y0 + 18.8), [(0, 0), (7, 0), (7, 3.5), (0, 3.5)], M_RSLATE)
    ab.add_quad(lr_ek.pt(-5.4, 9.0, y0 + 11.3), lr_ek.pt(16.9, 9.0, y0 + 11.3),
                lr_ek.pt(16.9, 0.0, y0 + 18.8), lr_ek.pt(-5.4, 0.0, y0 + 18.8), [(0, 0), (7, 0), (7, 3.5), (0, 3.5)], M_RSLATE)
    ab.add_tri(lr_ek.pt(16.5, 8.5, y0 + 11.4), lr_ek.pt(16.5, -8.5, y0 + 11.4), lr_ek.pt(16.5, 0.0, y0 + 18.8), [(0, 0), (4, 0), (2, 2.5)], M_CREAM)
    # Twin Signature Transverse Side Gables w/ 3D Slate Cheek Roofs + Circular Stained-Glass Rose Windows (06_wiki_harleshausen_1!)
    for ug_r in (0.5, 10.0):
        for sv_g in (-1.0, 1.0):
            vg = sv_g * 8.5
            vg_out = sv_g * 9.0
            # Transverse gable triangle + solid 3D dark-slate dormer cheek roofs meeting main roof ridge!
            p_peak = lr_ek.pt(ug_r, vg_out, y0 + 17.6)
            p_in   = lr_ek.pt(ug_r, sv_g * 1.2, y0 + 17.6)
            p_l    = lr_ek.pt(ug_r - 4.3, vg_out, y0 + 11.3)
            p_r    = lr_ek.pt(ug_r + 4.3, vg_out, y0 + 11.3)
            p_li   = lr_ek.pt(ug_r - 4.3, sv_g * 1.2, y0 + 11.3)
            p_ri   = lr_ek.pt(ug_r + 4.3, sv_g * 1.2, y0 + 11.3)
            if sv_g > 0:
                ab.add_tri(lr_ek.pt(ug_r - 4.2, vg + 0.08, y0 + 11.3), lr_ek.pt(ug_r + 4.2, vg + 0.08, y0 + 11.3),
                           lr_ek.pt(ug_r, vg + 0.08, y0 + 17.5), [(0, 0), (2, 0), (1, 1.5)], M_CREAM)
                ab.add_quad(p_li, p_l, p_peak, p_in, [(0, 0), (2, 0), (2, 2), (0, 2)], M_RSLATE)
                ab.add_quad(p_r, p_ri, p_in, p_peak, [(0, 0), (2, 0), (2, 2), (0, 2)], M_RSLATE)
                add_sign_plate(ab, lr_ek.pt(ug_r, vg + 0.16, y0 + 8.6), lr_ek.ev, lr_ek.ez, 3.6, 3.6, "rose_window", M_ATLAS, M_SANDSTONE, 0.14)
            else:
                ab.add_tri(lr_ek.pt(ug_r + 4.2, vg - 0.08, y0 + 11.3), lr_ek.pt(ug_r - 4.2, vg - 0.08, y0 + 11.3),
                           lr_ek.pt(ug_r, vg - 0.08, y0 + 17.5), [(0, 0), (2, 0), (1, 1.5)], M_CREAM)
                ab.add_quad(p_l, p_li, p_in, p_peak, [(0, 0), (2, 0), (2, 2), (0, 2)], M_RSLATE)
                ab.add_quad(p_ri, p_r, p_peak, p_in, [(0, 0), (2, 0), (2, 2), (0, 2)], M_RSLATE)
                add_sign_plate(ab, lr_ek.pt(ug_r, vg - 0.16, y0 + 8.6), -lr_ek.ev, lr_ek.ez, 3.6, 3.6, "rose_window", M_ATLAS, M_SANDSTONE, 0.14)
    # Arched stone entrance porch + churchyard cobblestone terrace
    lr_ek.box(ab, -2.5, 3.5, 8.4, 11.6, ye_min - 2.0, y0 + 5.2, M_SANDSTONE, M_RSLATE, 3.5)
    lr_ek.box(ab, -15.0, 18.0, -10.5, 12.0, ye_min - 2.5, y0 + 0.10, M_SANDSTONE, M_COBBLE, 6.0)

    # 2. HARLESHAEUSER STRASSE HISTORIC FOOTHILL VILLAGE CORE (FACHWERK + BAKERIES + FOOTHILL HOMES!)
    msk = MASKS["kassel_harleshausen_erloeserkirche"]
    built_h = 0
    shop_cnt = 0
    for obb in sorted(_OBBS_ALL["harleshausen"], key=lambda x: -x["area"]):
        cx, cz = obb["cx"], obb["cz"]
        if not (msk["minX"] <= cx <= msk["maxX"] and msk["minZ"] <= cz <= msk["maxZ"]):
            continue
        if obb["area"] < 90.0:
            continue
        # Exclude hand-crafted Ev. Erloeserkirche footprint!
        if 2668.0 <= cx <= 2714.0 and -8960.0 <= cz <= -8920.0:
            continue
        on_main = (2715.0 <= cx <= 2785.0)
        skey = None
        if on_main and shop_cnt < 3 and obb["area"] >= 140.0:
            skey = "harles_cafe" if shop_cnt % 2 == 0 else "sparkasse_apo"
            shop_cnt += 1
        add_hessian_fachwerk_or_stucco_house(ab, fr, obb, rng, fachwerk_prob=0.42 if on_main else 0.25, shop_key=skey)
        built_h += 1
        if built_h >= 58:
            break
    print(f"  [HARLESHAUSEN] Built Ev. Erloeserkirche (44m spire) + {built_h} foothill village/Fachwerk homes")

    # 3. KVG BUS STOP 'HARLESHAUSEN MITTE' & LUSH CHURCHYARD / FOOTHILL TREES!
    if min_road_dist(2734.0, -8920.0, "harleshausen") >= 1.2:
        add_kvg_bus_shelter(ab, fr, 2734.0, -8920.0, deg=78.0)
    # Harleshausen village kept clear of legacy baked trees (DriveSim spawns real instanced PBR trees).

    return export_w14_glb(ab, mats, "Kassel_Harleshausen_Erloeserkirche", "kassel_harleshausen_erloeserkirche")


if __name__ == "__main__":
    ensure_textures()
    builders = [
        ("kassel_waldau_historic_village",     build_waldau_historic_village),
        ("lohfelden_town_center",              build_lohfelden_town_center),
        ("kassel_harleshausen_erloeserkirche", build_harleshausen_erloeserkirche),
    ]
    only_arg = None
    for a in sys.argv:
        if a.startswith("--only="):
            only_arg = set(a.split("=", 1)[1].split(","))

    print("\n=== BUILDING WAVE 14: WALDAU + LOHFELDEN TOWN CENTER + HARLESHAUSEN ===")
    tot_tris, tot_kb = 0, 0.0
    for stem, fn in builders:
        if only_arg and stem not in only_arg:
            continue
        tris, kb = fn()
        tot_tris += tris
        tot_kb += kb
    print(f"=== COMPLETE: {tot_tris} total tris | {tot_kb/1024.0:.2f} MB across exported GLBs ===\n")
