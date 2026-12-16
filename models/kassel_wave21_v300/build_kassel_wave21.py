#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 21 Modular Hero Builder for DriveSim (Historic North Hesse Fairy-Tale Towns & East Kassel Gateway):
  1. hofgeismar_altstadt_marktplatz.glb (Altstaedter Kirche St. Marien, 1595 Rathaus, Marktplatz, Apothekenmuseum)
  2. wolfhagen_altstadt_rathaus.glb     (1657 Renaissance Rathaus, Gothic St. Anna, Maerchenbrunnen, Fachwerk Altstadt)
  3. niestetal_sandershausen_fulda.glb  (Ev. Kirche Sandershausen Welsche Haube, Rathaus Niestetal, NVV Bus 30/32/52)

Strictly English/German identifiers, signage, and comments (ZERO Cyrillic).
Strictly baseline JPEG / PNG textures (0 WebP, 0 Draco, 0 SOF2).
ZERO static vehicles or trams on live roads/rails.
"""

import os
import sys
import json
import math
import random

from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave21_common import (
    ANCHORS, MASKS, OBBS_JSON, W21_ATLAS_UVS,
    ArchBuilder, LocalFrame, LocalRot, clear_scene,
    ensure_textures, make_w21_materials, export_w21_glb,
    terrain_h, min_road_dist, add_sign_plate, add_recessed_window,
    add_hessian_fachwerk_house, add_nvv_bus_shelter,
    add_deciduous_tree, add_conifer_tree,
    M_FW_BURG, M_FW_DARK, M_GOTHIC, M_REDSTONE, M_HOF_OCHRE, M_BAROQUE, M_CREAM, M_SAGE,
    M_RCLAY, M_RSLATE, M_COPPER, M_COBBLE, M_CONC, M_GRASS, M_ATLAS,
    M_WHITE, M_DARK, M_STEEL, M_GLASS, M_GOLD, M_WATER, M_WOOD, M_RED,
    M_BLUE, M_YELLOW, M_BARK, M_LEAF1, M_LEAF2, M_PINE,
)


with open(OBBS_JSON, "r") as _f:
    ALL_OBBS = json.load(_f)


def _in_mask(o, mask, margin=0.0):
    return (mask["minX"] + margin <= o["cx"] <= mask["maxX"] - margin and
            mask["minZ"] + margin <= o["cz"] <= mask["maxZ"] - margin)


def _far_from_heroes(o, hero_circles):
    for hx, hz, hr in hero_circles:
        if math.hypot(o["cx"] - hx, o["cz"] - hz) < hr:
            return False
    return True


def _add_gabled_roof(ab, lr, hu, hv, eave_y, ridge_h, mat_roof, mat_gable, overhang=0.45):
    ru, rv = hu + overhang, hv + overhang
    n0, n1 = lr.pt(-ru, -rv, eave_y - 0.14), lr.pt(ru, -rv, eave_y - 0.14)
    s0, s1 = lr.pt(-ru, rv, eave_y - 0.14), lr.pt(ru, rv, eave_y - 0.14)
    r0, r1 = lr.pt(-ru, 0.0, eave_y + ridge_h), lr.pt(ru, 0.0, eave_y + ridge_h)
    uv_l = max(1.0, (2.0 * ru) / 3.2)
    ab.add_quad(n1, n0, r0, r1, [(0, 0), (uv_l, 0), (uv_l, 2.5), (0, 2.5)], mat_roof)
    ab.add_quad(s0, s1, r1, r0, [(0, 0), (uv_l, 0), (uv_l, 2.5), (0, 2.5)], mat_roof)
    ab.add_tri(lr.pt(-hu, -hv, eave_y), lr.pt(-hu, hv, eave_y), lr.pt(-hu, 0.0, eave_y + ridge_h), [(0, 0), (2, 0), (1, 1)], mat_gable)
    ab.add_tri(lr.pt(hu, hv, eave_y), lr.pt(hu, -hv, eave_y), lr.pt(hu, 0.0, eave_y + ridge_h), [(0, 0), (2, 0), (1, 1)], mat_gable)


def _add_hipped_roof(ab, lr, hu, hv, eave_y, ridge_h, mat_roof, hip_inset=3.2, overhang=0.48, uc=0.0, vc=0.0):
    u0, u1 = uc - hu - overhang, uc + hu + overhang
    v0, v1 = vc - hv - overhang, vc + hv + overhang
    ri = max(0.4, (hu + overhang) - hip_inset)
    n0, n1 = lr.pt(u0, v0, eave_y - 0.14), lr.pt(u1, v0, eave_y - 0.14)
    s0, s1 = lr.pt(u0, v1, eave_y - 0.14), lr.pt(u1, v1, eave_y - 0.14)
    r0, r1 = lr.pt(uc - ri, vc, eave_y + ridge_h), lr.pt(uc + ri, vc, eave_y + ridge_h)
    uv_l = max(1.0, (u1 - u0) / 3.0)
    ab.add_quad(n1, n0, r0, r1, [(0, 0), (uv_l, 0), (uv_l, 2.8), (0, 2.8)], mat_roof)
    ab.add_quad(s0, s1, r1, r0, [(0, 0), (uv_l, 0), (uv_l, 2.8), (0, 2.8)], mat_roof)
    ab.add_tri(n0, s0, r0, [(0, 0), (2.5, 0), (1.25, 2.5)], mat_roof)
    ab.add_tri(s1, n1, r1, [(0, 0), (2.5, 0), (1.25, 2.5)], mat_roof)


def _add_flagpole(ab, fr, wx, wz, height, stripe_mats):
    y0 = terrain_h(wx, wz, fr.zone)
    ab.add_cyl(fr.pt(wx, wz, y0 - 0.6), fr.pt(wx, wz, y0 + height), 0.085, 0.048, 8, M_STEEL)
    ab.add_cyl(fr.pt(wx, wz, y0 + height), fr.pt(wx, wz, y0 + height + 0.22), 0.13, 0.04, 8, M_GOLD)
    n = len(stripe_mats)
    fh, fw = 1.60, 2.55
    sh = fh / float(n)
    for idx, sm in enumerate(stripe_mats):
        z_hi = y0 + height - 0.25 - idx * sh
        z_lo = z_hi - sh
        f0, f1 = fr.pt(wx + 0.08, wz, z_lo), fr.pt(wx + 0.08 + fw, wz - 0.42, z_lo - 0.10)
        f2, f3 = fr.pt(wx + 0.08 + fw, wz - 0.42, z_hi - 0.10), fr.pt(wx + 0.08, wz, z_hi)
        ab.add_quad(f0, f1, f2, f3, [(0, 0), (1, 0), (1, 1), (0, 1)], sm)
        ab.add_quad(f1, f0, f3, f2, [(0, 0), (1, 0), (1, 1), (0, 1)], sm)


def _add_street_trees(ab, fr, tree_spots, rng):
    for wx, wz, h, r, kind in tree_spots:
        if min_road_dist(wx, wz, fr.zone) < 1.8:
            continue
        bp = fr.terrain_pt(wx, wz, 0.0)
        if kind == "pine":
            add_conifer_tree(ab, bp, h, r, rng, M_PINE)
        else:
            add_deciduous_tree(ab, bp, h, r, rng, M_LEAF1 if rng.random() < 0.55 else M_LEAF2, n_cards=10)


# ============================================================================
# 1. HOFGEISMAR HISTORIC OLD TOWN (St. Marien 49m, 1595 Rathaus, Marktplatz)
# ============================================================================
def build_hofgeismar_altstadt_marktplatz():
    stem = "hofgeismar_altstadt_marktplatz"
    zone = "hofgeismar"
    clear_scene()
    mats = make_w21_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1595)

    # --- Hero 1: 1595 Rathaus Hofgeismar (cx=-1630.3, cz=-27001.7, deg=-10.3, 34.1m x 15.8m) ---
    # Exact architecture matching 04_wiki_hofgeismar_1.jpg: apricot-ochre plaster, white stepped gable,
    # symmetrical double stone staircase, slender slate roof turret w/ golden clock facing North (-v) Marktplatz!
    lr_rat = LocalRot(fr, -1630.3, -27001.7, -10.3)
    hu, hv = 16.9, 7.8
    ry_min, ry_max, ry_avg = lr_rat.min_max_h(-hu, hu, -hv, hv)
    r_pl = ry_max + 0.85
    r_ev = ry_avg + 12.6

    # Red-sandstone cellar plinth + warm apricot-ochre civic hall body
    lr_rat.box(ab, -hu - 0.18, hu + 0.18, -hv - 0.18, hv + 0.18, ry_min - 4.4, r_pl, M_REDSTONE, M_CONC, 4.2)
    lr_rat.box(ab, -hu, hu, -hv, hv, r_pl, r_ev, M_HOF_OCHRE, M_RSLATE, 4.6)
    # White corner & central vertical pilasters + neo-Gothic white corbelled frieze cornice (04_wiki_hofgeismar_1!)
    for pu in (-hu - 0.08, -7.4, 7.4, hu - 0.52):
        lr_rat.box(ab, pu, pu + 0.62, -hv - 0.18, hv + 0.18, r_pl, r_ev + 0.3, M_WHITE, M_WHITE, 3.0)
    lr_rat.box(ab, -hu - 0.25, hu + 0.25, -hv - 0.28, hv + 0.28, r_ev - 0.45, r_ev + 0.35, M_WHITE, M_WHITE, 3.5)

    # Signature White Neo-Gothic Crow-Stepped Gable (Treppengiebel) facing Marktplatz (-v)!
    for step_i, (sw, sh0, sh1) in enumerate([
        (7.4, r_ev, r_ev + 2.2),
        (5.5, r_ev + 2.2, r_ev + 4.1),
        (3.6, r_ev + 4.1, r_ev + 5.9),
        (1.7, r_ev + 5.9, r_ev + 7.5),
    ]):
        lr_rat.box(ab, -sw, sw, -hv - 0.26, -hv + 0.85, sh0, sh1, M_HOF_OCHRE, M_WHITE, 3.8)
        lr_rat.box(ab, -sw - 0.16, sw + 0.16, -hv - 0.34, -hv + 0.92, sh1 - 0.28, sh1 + 0.16, M_WHITE, M_WHITE, 3.0)
    # Recessed gothic bifora window & golden clock set inside the stepped gable!
    add_recessed_window(ab, lr_rat, "N", 0.0, r_ev + 0.5, r_ev + 3.2, 2.2, -hv - 0.26, M_WHITE, M_GLASS, M_WHITE, 0.24, proud_box=True)
    add_sign_plate(ab, lr_rat.pt(0.0, -hv - 0.38, r_ev + 5.0), -lr_rat.ev, lr_rat.ez, 1.85, 1.85, "clock_gold", M_ATLAS, M_DARK, 0.08)

    # Grand Symmetrical Double Exterior Stone Staircase on Marktplatz (-v) facade!
    lr_rat.box(ab, -4.4, 4.4, -hv - 2.6, -hv + 0.1, ry_min - 3.5, r_pl + 1.85, M_WHITE, M_CONC, 3.0)
    lr_rat.box(ab, -7.8, -4.4, -hv - 2.4, -hv - 0.1, ry_min - 3.5, r_pl + 0.95, M_WHITE, M_CONC, 3.0)
    lr_rat.box(ab, 4.4, 7.8, -hv - 2.4, -hv - 0.1, ry_min - 3.5, r_pl + 0.95, M_WHITE, M_CONC, 3.0)
    # Dark portal archway & white stone portal surround
    lr_rat.box(ab, -2.0, 2.0, -hv - 0.28, -hv + 0.05, r_pl + 1.85, r_pl + 4.95, M_WHITE, M_WHITE, 2.5)
    lr_rat.box(ab, -1.45, 1.45, -hv - 0.32, -hv + 0.05, r_pl + 1.85, r_pl + 4.45, M_WOOD, M_DARK, 2.0)

    # 3 Stories of deep 22 cm recessed windows across both N (Marktplatz) & S facades
    for fl in range(3):
        wz0 = r_pl + 0.72 + fl * 3.75
        wz1 = wz0 + 2.05
        for uk in (-14.2, -11.0, -4.6, 0.0, 4.6, 11.0, 14.2):
            if fl == 0 and abs(uk) < 3.0:
                continue
            add_recessed_window(ab, lr_rat, "N", uk, wz0, wz1, 1.65, -hv, M_WHITE, M_GLASS, M_WHITE, 0.22, proud_box=True)
            add_recessed_window(ab, lr_rat, "S", uk, wz0, wz1, 1.65, hv, M_WHITE, M_GLASS, M_WHITE, 0.22, proud_box=True)

    # Steep Dark-Slate Pitched Roof + Slender Octagonal Slate Roof Turret (Dachreiter) rising to +28.5 m!
    _add_gabled_roof(ab, lr_rat, hu, hv, r_ev, 5.8, M_RSLATE, M_HOF_OCHRE, overhang=0.50)
    tc_r = lr_rat.pt(0.0, 0.0, r_ev + 5.2)
    ab.add_textured_cyl(tc_r, tc_r + Vector((0, 0, 5.2)), 1.65, 1.55, 8, M_RSLATE, M_COPPER, 2.5)
    ab.add_textured_cyl(tc_r + Vector((0, 0, 5.1)), tc_r + Vector((0, 0, 7.2)), 1.75, 1.15, 8, M_COPPER, M_COPPER, 2.0)
    ab.add_textured_cyl(tc_r + Vector((0, 0, 7.1)), tc_r + Vector((0, 0, 11.4)), 1.15, 0.04, 8, M_RSLATE, M_RSLATE, 2.0)
    ab.add_beam(tc_r + Vector((0, 0, 11.2)), tc_r + Vector((0, 0, 13.0)), 0.11, 0.11, M_GOLD)

    # Crisp RATHAUS HOFGEISMAR ANNO 1595 civic plaque above the grand double staircase!
    add_sign_plate(ab, lr_rat.pt(0.0, -hv - 0.36, r_pl + 5.65), -lr_rat.ev, lr_rat.ez, 6.8, 1.55, "rathaus_hofgeismar", M_ATLAS, M_DARK, 0.10)

    # --- Hero 2: Historic Cobblestone Marktplatz, Sandstone Marktbrunnen & Striped Maibaum ---
    # Open plaza verified: (-1636, -27026) road_d=39.8m, obb_d=7.3m!
    lr_mp = LocalRot(fr, -1636.0, -27034.0, -10.3)
    mp_min, mp_max, mp_avg = lr_mp.min_max_h(-14.0, 14.0, -22.0, 16.0)
    lr_mp.box(ab, -13.5, 13.5, -22.0, 16.0, mp_min - 2.2, mp_avg + 0.14, M_COBBLE, M_COBBLE, 3.0)
    # Ornate octagonal stone Marktbrunnen fountain (-1636, -27026)
    fc_h = fr.terrain_pt(-1636.0, -27026.0, 0.14)
    ab.add_textured_cyl(fc_h - Vector((0, 0, 0.4)), fc_h + Vector((0, 0, 1.05)), 2.85, 2.95, 8, M_GOTHIC, M_CONC, 2.2)
    ab.add_textured_cyl(fc_h + Vector((0, 0, 0.80)), fc_h + Vector((0, 0, 0.94)), 2.48, 2.48, 8, M_WATER, M_WATER, 2.0)
    ab.add_textured_cyl(fc_h + Vector((0, 0, 0.85)), fc_h + Vector((0, 0, 4.4)), 0.56, 0.38, 8, M_GOTHIC, M_GOTHIC, 2.0)
    ab.add_textured_cyl(fc_h + Vector((0, 0, 4.35)), fc_h + Vector((0, 0, 5.45)), 0.42, 0.14, 8, M_GOLD, M_GOLD, 1.5)
    # Signature Red-and-White Striped Maibaum pole (-1632, -27035, 04_wiki_hofgeismar_1.jpg!)
    mb_b = fr.terrain_pt(-1632.0, -27035.0, 0.10)
    for seg_i in range(12):
        z0_m, z1_m = seg_i * 1.05, (seg_i + 1) * 1.05
        ab.add_cyl(mb_b + Vector((0, 0, z0_m)), mb_b + Vector((0, 0, z1_m)), 0.16, 0.14, 8, M_RED if seg_i % 2 == 0 else M_WHITE)
    # Guild wreath & crossbars near Maibaum top
    ab.add_textured_cyl(mb_b + Vector((0, 0, 9.8)), mb_b + Vector((0, 0, 10.35)), 1.15, 1.15, 12, M_GRASS, M_GRASS, 1.5)
    ab.add_beam(mb_b + Vector((-1.6, 0, 10.1)), mb_b + Vector((1.6, 0, 10.1)), 0.14, 0.14, M_GOLD)
    # Wooden market benches
    for bx, bz in ((-1644.0, -27024.0), (-1625.0, -27024.0), (-1644.0, -27042.0), (-1625.0, -27042.0)):
        lr_b = LocalRot(fr, bx, bz, -10.3)
        by0 = terrain_h(bx, bz, zone) + 0.14
        lr_b.box(ab, -1.1, 1.1, -0.34, 0.34, by0 + 0.42, by0 + 0.56, M_WOOD, M_WOOD, 1.5)
        lr_b.box(ab, -0.9, -0.76, -0.30, 0.30, by0, by0 + 0.44, M_DARK, M_DARK, 1.0)
        lr_b.box(ab, 0.76, 0.9, -0.30, 0.30, by0, by0 + 0.44, M_DARK, M_DARK, 1.0)

    # --- Hero 3: Monumental 49m Gothic Altstaedter Kirche St. Marien (-1766.4, -26999.4 & nave -1747.0, -27002.0) ---
    lr_ch = LocalRot(fr, -1749.0, -27001.8, -7.3)
    cy_min, cy_max, cy_avg = lr_ch.min_max_h(-22.0, 22.0, -10.0, 10.0)
    yb = cy_avg + 0.35
    # Massive square Gothic sandstone West Tower (u=-21.5..-12.5, v=-4.6..+4.6, masonry to +27.5m + spire to +49.0m!)
    tu0, tu1, tv0, tv1 = -21.8, -12.8, -4.7, 4.7
    uc_t = 0.5 * (tu0 + tu1)
    lr_ch.box(ab, tu0, tu1, tv0, tv1, cy_min - 4.8, yb + 27.5, M_GOTHIC, M_RSLATE, 4.4)
    # Red-sandstone corner quoins & Gothic horizontal belt stringcourses
    for cu in (tu0 - 0.14, tu1 - 0.52):
        for cv in (tv0 - 0.14, tv1 - 0.52):
            lr_ch.box(ab, cu, cu + 0.66, cv, cv + 0.66, cy_min - 4.0, yb + 27.5, M_REDSTONE, M_REDSTONE, 3.0)
    for by in (yb + 12.5, yb + 19.5, yb + 27.0):
        lr_ch.box(ab, tu0 - 0.25, tu1 + 0.25, tv0 - 0.25, tv1 + 0.25, by, by + 0.38, M_REDSTONE, M_CONC, 3.5)
    # Gothic arched belfry openings & dedicated gold-on-black tower clocks (+24.6 m, zero overlap!)
    for s_lbl, pos_c, w_c in (("W", 0.0, tu0), ("E", 0.0, tu1), ("N", uc_t, tv0), ("S", uc_t, tv1)):
        for off in (-1.5, 1.5):
            add_recessed_window(ab, lr_ch, s_lbl, pos_c + off, yb + 14.0, yb + 18.6, 1.35, w_c, M_REDSTONE, M_DARK, M_CONC, 0.28, proud_box=True)
            add_recessed_window(ab, lr_ch, s_lbl, pos_c + off, yb + 20.2, yb + 22.8, 1.30, w_c, M_REDSTONE, M_DARK, M_CONC, 0.28, proud_box=True)
    add_sign_plate(ab, lr_ch.pt(tu0 - 0.16, 0.0, yb + 25.0), -lr_ch.eu, lr_ch.ez, 2.35, 2.35, "clock_gold", M_ATLAS, M_DARK, 0.08)
    add_sign_plate(ab, lr_ch.pt(uc_t, tv0 - 0.16, yb + 25.0), -lr_ch.ev, lr_ch.ez, 2.35, 2.35, "clock_gold", M_ATLAS, M_DARK, 0.08)
    add_sign_plate(ab, lr_ch.pt(uc_t, tv1 + 0.16, yb + 25.0), lr_ch.ev, lr_ch.ez, 2.35, 2.35, "clock_gold", M_ATLAS, M_DARK, 0.08)
    # Twin turret gablets & soaring octagonal dark-slate Gothic spire rising to +49.0 m + gilded cross (+51.8 m)!
    ab.add_textured_cyl(lr_ch.pt(uc_t, 0.0, yb + 27.3), lr_ch.pt(uc_t, 0.0, yb + 33.5), 4.65, 2.95, 8, M_RSLATE, M_COPPER, 3.2)
    ab.add_textured_cyl(lr_ch.pt(uc_t, 0.0, yb + 33.4), lr_ch.pt(uc_t, 0.0, yb + 49.0), 2.95, 0.06, 8, M_RSLATE, M_RSLATE, 3.2)
    ab.add_beam(lr_ch.pt(uc_t, 0.0, yb + 48.8), lr_ch.pt(uc_t, 0.0, yb + 51.8), 0.16, 0.16, M_GOLD)
    ab.add_beam(lr_ch.pt(uc_t - 0.9, 0.0, yb + 50.8), lr_ch.pt(uc_t + 0.9, 0.0, yb + 50.8), 0.14, 0.14, M_GOLD)

    # Tall Gothic triple-aisle hall nave (u=-12.8..+15.2, v=-8.2..+8.2) & polygonal choir apse!
    lr_ch.box(ab, -12.8, 15.2, -8.2, 8.2, cy_min - 4.4, yb + 14.5, M_GOTHIC, M_RSLATE, 4.4)
    _add_gabled_roof(ab, lr_ch, 14.0, 8.2, yb + 14.5, 8.4, M_RCLAY, M_GOTHIC, overhang=0.52)
    for sgn, s_lbl in ((-1.0, "N"), (1.0, "S")):
        for uk in (-9.2, -4.4, 0.4, 5.2, 10.0):
            add_recessed_window(ab, lr_ch, s_lbl, uk, yb + 3.8, yb + 12.6, 1.85, sgn * 8.2, M_REDSTONE, M_GLASS, M_CONC, 0.30, proud_box=True)
            bv0, bv1 = (sgn * 8.2 - 0.95, sgn * 8.2 + 0.1) if sgn < 0 else (sgn * 8.2 - 0.1, sgn * 8.2 + 0.95)
            lr_ch.box(ab, uk + 2.0, uk + 2.95, bv0, bv1, cy_min - 3.0, yb + 13.5, M_GOTHIC, M_COPPER, 3.0)
    # Polygonal Gothic Eastern Choir Apse (u=+15.2..+22.5)
    ab.add_textured_cyl(lr_ch.pt(15.6, 0.0, cy_min - 4.0), lr_ch.pt(15.6, 0.0, yb + 13.8), 6.2, 6.2, 8, M_GOTHIC, M_CONC, 4.0)
    ab.add_textured_cyl(lr_ch.pt(15.6, 0.0, yb + 13.7), lr_ch.pt(15.6, 0.0, yb + 20.6), 6.55, 0.04, 8, M_RSLATE, M_RSLATE, 3.5)

    # --- Hero 4: Apothekenmuseum, Ratskeller & Medieval Stone-Base 3D Fachwerk Altstadt (~50 HVBG OBBs) ---
    heroes = [(-1630.3, -27001.7, 17.5), (-1749.0, -27001.8, 25.0), (-1766.4, -26999.4, 15.0)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, MASKS[stem], 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 90.0]
    candidates.sort(key=lambda o: o["lu"] * o["lv"], reverse=True)
    for o in candidates[:50]:
        sk = None
        if math.hypot(o["cx"] + 1619.7, o["cz"] + 27094.7) < 12.0 or math.hypot(o["cx"] + 1618.9, o["cz"] + 27111.1) < 12.0:
            sk = "apothekenmuseum"
        elif math.hypot(o["cx"] + 1665.4, o["cz"] + 26998.4) < 12.0 or math.hypot(o["cx"] + 1666.0, o["cz"] + 27146.4) < 12.0:
            sk = "hof_gasthof_sign"
        add_hessian_fachwerk_house(ab, fr, o, rng, fachwerk_prob=0.80, burgundy_prob=0.42, shop_key=sk, max_floors=4)

    # Zero baked stick-trees (DriveSim spawns rich procedural foliage outside clearTrees!)
    return export_w21_glb(ab, mats, "Hofgeismar_Altstadt_Marktplatz", stem, jpeg_q=76)


# ============================================================================
# 2. WOLFHAGEN HISTORIC HALF-TIMBERED TOWN (1657 Rathaus, St. Anna, Maerchenbrunnen)
# ============================================================================
def build_wolfhagen_altstadt_rathaus():
    stem = "wolfhagen_altstadt_rathaus"
    zone = "wolfhagen"
    clear_scene()
    mats = make_w21_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1657)

    # --- Hero 1: 1657 Renaissance Rathaus Wolfhagen (-16288.7, -7995.5, deg=-47.0, 26.4m x 11.2m) ---
    # Exact architecture matching 05_wiki_wolfhagen_rathaus.jpg: sandstone ground story, TWO overhanging
    # burgundy-red-timber-on-white Fachwerk stories w/ crimson flowerboxes, steep terracotta half-hipped roof
    # w/ dormers & octagonal copper-and-slate roof lantern w/ golden clock! (+v faces SE across Marktplatz!)
    lr_rat = LocalRot(fr, -16288.7, -7995.5, -47.0)
    hu, hv = 13.2, 5.5
    ry_min, ry_max, ry_avg = lr_rat.min_max_h(-hu, hu, -hv, hv)
    r_pl = ry_max + 0.72
    y_f1 = r_pl + 3.25
    y_f2 = y_f1 + 3.20
    y_ev = y_f2 + 3.20

    # Pale sandstone ground story + overhanging cantilevered timber jetty floors 1 & 2!
    lr_rat.box(ab, -hu, hu, -hv, hv, ry_min - 4.4, y_f1, M_GOTHIC, M_CONC, 4.2)
    # 1st overhanging Fachwerk story (+0.28 m jetty)
    lr_rat.box(ab, -hu - 0.34, hu + 0.34, -hv - 0.34, hv + 0.34, y_f1 - 0.14, y_f1 + 0.24, M_WOOD, M_WOOD, 3.0)
    lr_rat.box(ab, -hu - 0.26, hu + 0.26, -hv - 0.26, hv + 0.26, y_f1 + 0.18, y_f2, M_FW_BURG, M_RCLAY, 3.8)
    # 2nd overhanging Fachwerk story (+0.52 m jetty)
    lr_rat.box(ab, -hu - 0.58, hu + 0.58, -hv - 0.58, hv + 0.58, y_f2 - 0.14, y_f2 + 0.24, M_WOOD, M_WOOD, 3.0)
    lr_rat.box(ab, -hu - 0.50, hu + 0.50, -hv - 0.50, hv + 0.50, y_f2 + 0.18, y_ev, M_FW_BURG, M_RCLAY, 3.8)

    # Recessed white-framed Rathaus windows + crimson geranium flowerboxes on both upper Fachwerk stories!
    for fl, (wz0, wz1, ov) in enumerate([(r_pl + 0.75, y_f1 - 0.65, 0.0), (y_f1 + 0.75, y_f2 - 0.48, 0.26), (y_f2 + 0.75, y_ev - 0.48, 0.50)]):
        for uk in (-10.6, -7.2, -3.8, 0.0, 3.8, 7.2, 10.6):
            if fl == 0 and abs(uk) < 1.8:
                # Grand carved stone civic entrance portal facing Marktplatz (+v)
                lr_rat.box(ab, -1.35, 1.35, hv - 0.1, hv + 0.22, r_pl - 0.3, y_f1 - 0.2, M_REDSTONE, M_REDSTONE, 2.5)
                lr_rat.box(ab, -0.95, 0.95, hv - 0.08, hv + 0.26, r_pl - 0.3, y_f1 - 0.55, M_WOOD, M_DARK, 2.0)
                continue
            add_recessed_window(ab, lr_rat, "S", uk, wz0, wz1, 1.85, hv + ov, M_WHITE, M_GLASS, M_CONC, 0.20, proud_box=True)
            add_recessed_window(ab, lr_rat, "N", uk, wz0, wz1, 1.85, -(hv + ov), M_WHITE, M_GLASS, M_CONC, 0.20, proud_box=True)
            if fl >= 1:
                # Blooming red geranium window flowerboxes (05_wiki_wolfhagen_rathaus.jpg!)
                lr_rat.box(ab, uk - 0.95, uk + 0.95, hv + ov + 0.10, hv + ov + 0.44, wz0 - 0.22, wz0 + 0.14, M_RED, M_RED, 1.2)
    # Crisp RATHAUS WOLFHAGEN ANNO 1657 civic plaque cleanly between ground portal & 1st-floor sill (zero window overlap!)
    add_sign_plate(ab, lr_rat.pt(0.0, hv + 0.36, y_f1 + 0.04), lr_rat.ev, lr_rat.ez, 5.4, 1.02, "rathaus_wolfhagen", M_ATLAS, M_DARK, 0.09)

    # Massive Steep Bright-Terracotta-Clay Half-Hipped (Krueppelwalm) Roof + Dormers + Octagonal Copper Lantern!
    _add_hipped_roof(ab, lr_rat, hu + 0.52, hv + 0.52, y_ev, 7.8, M_RCLAY, hip_inset=3.8, overhang=0.52)
    # 5 classic clay-cheeked dormers facing Marktplatz (+v)
    for du in (-8.4, -4.2, 0.0, 4.2, 8.4):
        lr_rat.box(ab, du - 0.85, du + 0.85, 1.6, 3.8, y_ev + 2.2, y_ev + 4.1, M_DARK, M_RCLAY, 2.0)
        add_recessed_window(ab, lr_rat, "S", du, y_ev + 2.4, y_ev + 3.8, 1.15, 3.8, M_WHITE, M_GLASS, M_DARK, 0.16, proud_box=True)
    # Octagonal Copper-and-Slate Roof Lantern + Golden Clock & Twin Wrought-Iron Weathervanes!
    lc_w = lr_rat.pt(0.0, 0.0, y_ev + 7.4)
    ab.add_textured_cyl(lc_w, lc_w + Vector((0, 0, 3.2)), 1.55, 1.48, 8, M_RSLATE, M_COPPER, 2.2)
    ab.add_lathe(lc_w + Vector((0, 0, 3.15)), [(1.62, 0.0), (1.82, 0.75), (1.15, 1.85), (0.38, 2.95), (0.04, 4.25)], 10, M_COPPER, 2.0)
    ab.add_beam(lc_w + Vector((0, 0, 7.2)), lc_w + Vector((0, 0, 8.8)), 0.10, 0.10, M_GOLD)
    add_sign_plate(ab, lr_rat.pt(0.0, 1.52, y_ev + 9.0), lr_rat.ev, lr_rat.ez, 1.35, 1.35, "clock_gold", M_ATLAS, M_DARK, 0.06)
    for vu in (-9.6, 9.6):
        ab.add_beam(lr_rat.pt(vu, 0.0, y_ev + 7.6), lr_rat.pt(vu, 0.0, y_ev + 9.8), 0.09, 0.09, M_GOLD)

    # --- Hero 2: Cobblestone Marktplatz & Red-Sandstone Maerchenbrunnen (-16272, -7979) ---
    lr_mp = LocalRot(fr, -16268.0, -7976.0, -47.0)
    mp_min, mp_max, mp_avg = lr_mp.min_max_h(-15.0, 15.0, -10.0, 12.0)
    lr_mp.box(ab, -14.5, 14.5, -10.0, 11.5, mp_min - 2.4, mp_avg + 0.14, M_COBBLE, M_COBBLE, 3.0)
    # Iconic Octagonal Red-Sandstone Maerchenbrunnen (Brothers Grimm Fountain, 05_wiki_wolfhagen_rathaus.jpg!)
    fc_w = fr.terrain_pt(-16272.0, -7979.0, 0.14)
    ab.add_textured_cyl(fc_w - Vector((0, 0, 0.4)), fc_w + Vector((0, 0, 1.02)), 2.75, 2.88, 8, M_REDSTONE, M_REDSTONE, 2.2)
    ab.add_textured_cyl(fc_w + Vector((0, 0, 0.78)), fc_w + Vector((0, 0, 0.92)), 2.38, 2.38, 8, M_WATER, M_WATER, 2.0)
    ab.add_textured_cyl(fc_w + Vector((0, 0, 0.85)), fc_w + Vector((0, 0, 2.95)), 0.48, 0.34, 8, M_REDSTONE, M_REDSTONE, 1.8)
    # Blooming crimson flower bowl crowning the fountain column (05_wiki_wolfhagen_rathaus!)
    ab.add_textured_cyl(fc_w + Vector((0, 0, 2.85)), fc_w + Vector((0, 0, 3.45)), 0.65, 1.08, 10, M_RED, M_RED, 1.5)
    # Crisp MAERCHENBRUNNEN heritage stele beside fountain
    add_sign_plate(ab, fr.terrain_pt(-16264.5, -7974.5, 1.55), Vector((0.7, -0.7, 0.0)), Vector((0, 0, 1)), 2.6, 0.85, "maerchen_sign", M_ATLAS, M_DARK, 0.08, double_sided=True)
    ab.add_cyl(fr.terrain_pt(-16264.5, -7974.5, -0.3), fr.terrain_pt(-16264.5, -7974.5, 1.2), 0.07, 0.07, 6, M_DARK)
    # Charming white octagonal market cafe parasols on the cobblestone terrace (05_wiki_wolfhagen_rathaus!)
    for px, pz in ((-16279.0, -7972.0), (-16274.5, -7967.5), (-16262.0, -7985.5)):
        pp = fr.terrain_pt(px, pz, 0.14)
        ab.add_cyl(pp, pp + Vector((0, 0, 2.45)), 0.055, 0.055, 6, M_DARK)
        ab.add_textured_cyl(pp + Vector((0, 0, 2.15)), pp + Vector((0, 0, 2.68)), 2.15, 0.08, 8, M_WHITE, M_WHITE, 2.0)

    # --- Hero 3: Monumental 14th-c. Gothic Ev. Stadtkirche St. Anna (-16300.4,-7929.8 & nave -16284.7,-7937.7) ---
    # Exact architecture matching 05_wiki_wolfhagen_2.jpg: ashlar sandstone 51.5m tower w/ white-dial clock,
    # stone balustrade gallery, flared dark-slate Glockenhaube bell dome + 4 corner gablets + golden weathervane,
    # buttressed Gothic hall nave w/ copper buttress caps & soaring pointed-arch lancet tracery!
    lr_an = LocalRot(fr, -16284.7, -7937.7, -26.6)
    ay_min, ay_max, ay_avg = lr_an.min_max_h(-24.0, 24.0, -14.0, 14.0)
    yb = ay_avg + 0.35

    # Massive Square Gothic Ashlar West Tower (u=-23.2..-12.0, v=-5.8..+5.8 -> masonry to +32.5 m!)
    tu0, tu1, tv0, tv1 = -23.2, -12.0, -5.8, 5.8
    uc_t = 0.5 * (tu0 + tu1)
    lr_an.box(ab, tu0, tu1, tv0, tv1, ay_min - 5.0, yb + 32.2, M_GOTHIC, M_RSLATE, 4.4)
    # Stone horizontal belt courses & iconic carved stone balustrade gallery at +30.6..32.6 m (05_wiki_wolfhagen_2!)
    for by in (yb + 13.5, yb + 21.8, yb + 29.8):
        lr_an.box(ab, tu0 - 0.32, tu1 + 0.32, tv0 - 0.32, tv1 + 0.32, by, by + 0.45, M_GOTHIC, M_CONC, 3.5)
    # Stone balustrade parapet + recessed belfry attic above gallery
    lr_an.box(ab, tu0 - 0.48, tu1 + 0.48, tv0 - 0.48, tv1 + 0.48, yb + 30.2, yb + 31.6, M_GOTHIC, M_CONC, 3.0)
    lr_an.box(ab, tu0 + 0.65, tu1 - 0.65, tv0 + 0.65, tv1 - 0.65, yb + 31.5, yb + 34.8, M_GOTHIC, M_RSLATE, 3.5)
    # Tall Gothic arched belfry windows + authentic WHITE-DIAL church clock (05_wiki_wolfhagen_2.jpg!)
    for s_lbl, pos_c, w_c in (("W", 0.0, tu0), ("E", 0.0, tu1), ("N", uc_t, tv0), ("S", uc_t, tv1)):
        add_recessed_window(ab, lr_an, s_lbl, pos_c, yb + 22.8, yb + 28.4, 2.25, w_c, M_GOTHIC, M_DARK, M_CONC, 0.34, proud_box=True)
        for off in (-1.2, 1.2):
            add_recessed_window(ab, lr_an, s_lbl, pos_c + off, yb + 32.0, yb + 34.1, 0.95, w_c + (0.65 if s_lbl in ("W", "N") else -0.65), M_GOTHIC, M_DARK, M_CONC, 0.20, proud_box=True)
    # White-dial Gothic clocks mounted cleanly on W, N (Marktplatz-facing!), S faces at +25.2 m
    add_sign_plate(ab, lr_an.pt(tu0 - 0.36, 0.0, yb + 25.0), -lr_an.eu, lr_an.ez, 2.45, 2.45, "clock_white", M_ATLAS, M_DARK, 0.08)
    add_sign_plate(ab, lr_an.pt(uc_t, tv0 - 0.36, yb + 25.0), -lr_an.ev, lr_an.ez, 2.45, 2.45, "clock_white", M_ATLAS, M_DARK, 0.08)
    add_sign_plate(ab, lr_an.pt(uc_t, tv1 + 0.36, yb + 25.0), lr_an.ev, lr_an.ez, 2.45, 2.45, "clock_white", M_ATLAS, M_DARK, 0.08)
    # Iconic Flared Octagonal Dark-Slate Bell Dome (Glockenhaube) + 4 Corner Gablets + Golden Weathervane (+51.5 m!)
    ab.add_lathe(
        lr_an.pt(uc_t, 0.0, yb + 34.7),
        [(5.25, 0.0), (4.85, 2.4), (3.85, 5.4), (2.45, 8.6), (1.15, 11.4), (0.45, 13.6), (0.06, 15.2)],
        10, M_RSLATE, 3.0,
    )
    # 4 corner dark-slate turret gablets around the Glockenhaube base
    for gu, gv in ((tu0 + 0.8, tv0 + 0.8), (tu1 - 0.8, tv0 + 0.8), (tu0 + 0.8, tv1 - 0.8), (tu1 - 0.8, tv1 - 0.8)):
        ab.add_textured_cyl(lr_an.pt(gu, gv, yb + 34.5), lr_an.pt(gu, gv, yb + 38.4), 1.45, 0.05, 6, M_RSLATE, M_RSLATE, 2.0)
    ab.add_beam(lr_an.pt(uc_t, 0.0, yb + 49.5), lr_an.pt(uc_t, 0.0, yb + 52.8), 0.16, 0.16, M_GOLD)
    ab.add_quad(lr_an.pt(uc_t, 0.0, yb + 51.6), lr_an.pt(uc_t + 1.4, 0.0, yb + 51.9),
                lr_an.pt(uc_t + 1.4, 0.0, yb + 52.7), lr_an.pt(uc_t, 0.0, yb + 52.5), [(0, 0), (1, 0), (1, 1), (0, 1)], M_GOLD)

    # Wide Triple-Aisle Gothic Hall Nave (u=-12.0..+14.5, v=-11.4..+11.4) + Stepped Buttresses & Copper Caps!
    lr_an.box(ab, -12.0, 14.5, -11.4, 11.4, ay_min - 4.6, yb + 15.2, M_GOTHIC, M_RSLATE, 4.4)
    _add_gabled_roof(ab, lr_an, 13.25, 11.4, yb + 15.2, 11.2, M_RSLATE, M_GOTHIC, overhang=0.55)
    for sgn, s_lbl in ((-1.0, "N"), (1.0, "S")):
        for uk in (-8.5, -3.5, 1.5, 6.5, 11.5):
            add_recessed_window(ab, lr_an, s_lbl, uk, yb + 3.4, yb + 13.4, 2.15, sgn * 11.4, M_GOTHIC, M_GLASS, M_CONC, 0.34, proud_box=True)
            bv0, bv1 = (sgn * 11.4 - 1.35, sgn * 11.4 + 0.1) if sgn < 0 else (sgn * 11.4 - 0.1, sgn * 11.4 + 1.35)
            lr_an.box(ab, uk + 2.0, uk + 3.15, bv0, bv1, ay_min - 3.5, yb + 14.2, M_GOTHIC, M_COPPER, 3.0)
            lr_an.box(ab, uk + 1.9, uk + 3.25, bv0, bv1, yb + 14.1, yb + 14.6, M_COPPER, M_COPPER, 2.0)
    # Polygonal Gothic Eastern Choir (u=+14.5..+22.8)
    ab.add_textured_cyl(lr_an.pt(15.2, 0.0, ay_min - 4.2), lr_an.pt(15.2, 0.0, yb + 14.8), 6.8, 6.8, 8, M_GOTHIC, M_CONC, 4.0)
    ab.add_textured_cyl(lr_an.pt(15.2, 0.0, yb + 14.7), lr_an.pt(15.2, 0.0, yb + 22.4), 7.2, 0.04, 8, M_RSLATE, M_RSLATE, 3.5)

    # --- Hero 4: Medieval Stone-Base 3D Fachwerk Merchant Row & Altstadt (~50 real HVBG OBBs) ---
    heroes = [(-16288.7, -7995.5, 15.0), (-16284.7, -7937.7, 25.0), (-16300.4, -7929.8, 16.0), (-16268.1, -7946.0, 12.0)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, MASKS[stem], 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 85.0]
    candidates.sort(key=lambda o: o["lu"] * o["lv"], reverse=True)
    for o in candidates[:50]:
        sk = None
        if math.hypot(o["cx"] + 16220.8, o["cz"] + 7973.4) < 12.0 or math.hypot(o["cx"] + 16307.5, o["cz"] + 8011.4) < 12.0:
            sk = "wolfs_cafe_sign"
        add_hessian_fachwerk_house(ab, fr, o, rng, fachwerk_prob=0.84, burgundy_prob=0.46, shop_key=sk, max_floors=4)

    # Zero baked stick-trees (DriveSim spawns rich procedural foliage outside clearTrees!)
    return export_w21_glb(ab, mats, "Wolfhagen_Altstadt_Rathaus", stem, jpeg_q=76)


# ============================================================================
# 3. NIESTETAL-SANDERSHAUSEN (Ev. Kirche Welsche Haube, Rathaus Niestetal, NVV Bus)
# ============================================================================
def build_niestetal_sandershausen_fulda():
    stem = "niestetal_sandershausen_fulda"
    zone = "sandershausen"
    clear_scene()
    mats = make_w21_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(2103)

    # --- Hero 1: Historic Baroque Ev. Kirche Sandershausen (tower 10383.5,-7737.8 & nave 10395.3,-7736.5) ---
    # Warm Baroque yellow-ochre hall nave, sandstone quoins, tall Baroque tower w/ golden clocks &
    # revolved 3D Welsche Haube onion dome + open copper lantern + finial (+30.5 m) + stone churchyard wall!
    lr_sk = LocalRot(fr, 10392.0, -7736.8, 6.3)
    ky_min, ky_max, ky_avg = lr_sk.min_max_h(-14.0, 14.0, -9.0, 9.0)
    yb = ky_avg + 0.35

    # Fortified low sandstone churchyard retaining wall & terrace
    lr_sk.box(ab, -15.5, 16.5, -9.5, 9.5, ky_min - 4.4, yb, M_GOTHIC, M_COBBLE, 4.2)
    for wall_u0, wall_u1, wall_v0, wall_v1 in [
        (-15.5, 16.5, -9.5, -8.8), (-15.5, 16.5, 8.8, 9.5),
        (-15.5, -14.8, -9.5, -2.5), (-15.5, -14.8, 2.5, 9.5),
        (15.8, 16.5, -9.5, 9.5),
    ]:
        lr_sk.box(ab, wall_u0, wall_u1, wall_v0, wall_v1, yb - 0.5, yb + 1.35, M_GOTHIC, M_CONC, 3.2)

    # Baroque Yellow-Ochre Hall Nave (u=-6.0..+12.8, v=-4.6..+4.6) + Sandstone Corner Quoins & Red-Clay Hipped Roof
    lr_sk.box(ab, -6.0, 12.8, -4.6, 4.6, ky_min - 3.8, yb + 9.4, M_BAROQUE, M_RCLAY, 4.4)
    for cu in (-6.12, 12.22):
        for cv in (-4.72, 4.12):
            lr_sk.box(ab, cu, cu + 0.68, cv, cv + 0.68, yb, yb + 9.4, M_GOTHIC, M_GOTHIC, 2.8)
    _add_hipped_roof(ab, lr_sk, 9.4, 4.6, yb + 9.4, 5.6, M_RCLAY, hip_inset=2.6, overhang=0.46, uc=3.4, vc=0.0)
    # Recessed tall Baroque arched nave windows on N & S walls
    for sgn, s_lbl in ((-1.0, "N"), (1.0, "S")):
        for uk in (-2.5, 1.5, 5.5, 9.5):
            add_recessed_window(ab, lr_sk, s_lbl, uk, yb + 2.8, yb + 7.8, 1.55, sgn * 4.6, M_WHITE, M_GLASS, M_GOTHIC, 0.24, proud_box=True)

    # Baroque West Tower (u=-12.2..-6.0, v=-3.2..+3.2, masonry to +18.2 m + Welsche Haube & lantern to +30.8 m!)
    tu0, tu1, tv0, tv1 = -12.2, -6.0, -3.2, 3.2
    uc_t = 0.5 * (tu0 + tu1)
    lr_sk.box(ab, tu0, tu1, tv0, tv1, ky_min - 4.4, yb + 18.2, M_BAROQUE, M_RSLATE, 4.2)
    for cu in (tu0 - 0.12, tu1 - 0.46):
        for cv in (tv0 - 0.12, tv1 - 0.46):
            lr_sk.box(ab, cu, cu + 0.58, cv, cv + 0.58, ky_min - 3.5, yb + 18.2, M_GOTHIC, M_GOTHIC, 2.6)
    for by in (yb + 9.8, yb + 14.4, yb + 17.9):
        lr_sk.box(ab, tu0 - 0.22, tu1 + 0.22, tv0 - 0.22, tv1 + 0.22, by, by + 0.34, M_GOTHIC, M_CONC, 3.0)
    # Belfry windows strictly below the +16.2 m clock band (zero overlap!)
    for s_lbl, pos_c, w_c in (("W", 0.0, tu0), ("E", 0.0, tu1), ("N", uc_t, tv0), ("S", uc_t, tv1)):
        add_recessed_window(ab, lr_sk, s_lbl, pos_c, yb + 10.6, yb + 13.8, 1.45, w_c, M_GOTHIC, M_DARK, M_CONC, 0.26, proud_box=True)
    for face_pt, f_dir in [
        (lr_sk.pt(tu0 - 0.16, 0.0, yb + 16.25), -lr_sk.eu),
        (lr_sk.pt(uc_t, tv0 - 0.16, yb + 16.25), -lr_sk.ev),
        (lr_sk.pt(uc_t, tv1 + 0.16, yb + 16.25), lr_sk.ev),
    ]:
        add_sign_plate(ab, face_pt, f_dir, lr_sk.ez, 2.05, 2.05, "clock_gold", M_ATLAS, M_DARK, 0.08)
    # Sculpted 3D Baroque Welsche Haube (Slate Lower Onion + Open Copper Lantern + Upper Onion Cupola + Gold Cross!)
    wh_base = lr_sk.pt(uc_t, 0.0, yb + 18.1)
    ab.add_lathe(wh_base, [(3.55, 0.0), (3.85, 1.4), (3.40, 2.9), (2.15, 4.3), (1.35, 5.2)], 12, M_RSLATE, 2.6)
    # Open 8-column copper-and-glass Baroque lantern (+5.1..+7.6 m)
    ab.add_textured_cyl(wh_base + Vector((0, 0, 5.1)), wh_base + Vector((0, 0, 7.6)), 1.25, 1.25, 8, M_GLASS, M_COPPER, 2.0)
    for ci in range(8):
        ang = 2.0 * math.pi * ci / 8.0
        cp_b = wh_base + Vector((math.cos(ang) * 1.42, math.sin(ang) * 1.42, 5.1))
        ab.add_cyl(cp_b, cp_b + Vector((0, 0, 2.55)), 0.10, 0.10, 6, M_COPPER)
    # Upper patinated-copper Baroque onion bulb & tall golden finial cross (+30.8 m!)
    ab.add_lathe(wh_base + Vector((0, 0, 7.55)), [(1.55, 0.0), (1.72, 0.85), (1.10, 1.95), (0.35, 3.15), (0.04, 4.35)], 12, M_COPPER, 2.0)
    ab.add_beam(wh_base + Vector((0, 0, 11.7)), wh_base + Vector((0, 0, 13.8)), 0.12, 0.12, M_GOLD)
    ab.add_beam(wh_base + Vector((-0.65, 0, 13.0)), wh_base + Vector((0.65, 0, 13.0)), 0.11, 0.11, M_GOLD)

    # --- Hero 2: Tight Hannoversche Strasse & Kirchgasse 3D Fachwerk Church-Square Core (zero stray lawn shelter!) ---
    heroes = [(10383.5, -7737.8, 12.0), (10395.3, -7736.5, 16.5)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, MASKS[stem], 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 85.0]
    candidates.sort(key=lambda o: o["lu"] * o["lv"], reverse=True)
    for o in candidates[:38]:
        sk = None
        if math.hypot(o["cx"] - 10345.0, o["cz"] + 7775.4) < 12.0 or math.hypot(o["cx"] - 10331.0, o["cz"] + 7682.1) < 12.0:
            sk = "sandershausen_rewe"
        add_hessian_fachwerk_house(ab, fr, o, rng, fachwerk_prob=0.58, burgundy_prob=0.30, shop_key=sk, max_floors=4)

    return export_w21_glb(ab, mats, "Niestetal_Sandershausen_Fulda", stem, jpeg_q=76)


def build_niestetal_rathaus_plaza():
    stem = "niestetal_rathaus_plaza"
    zone = "sandershausen"
    clear_scene()
    mats = make_w21_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(2104)

    # --- Hero 1: Rathaus Niestetal (10127.6, -7528.4) cleanly on dry plateau west of Nieste stream! ---
    lr_ni = LocalRot(fr, 10127.6, -7528.4, 41.5)
    nu, nv = 26.0, 12.2
    ny_min, ny_max, ny_avg = lr_ni.min_max_h(-nu, nu, -nv, nv)
    n_pl = ny_max + 0.60
    n_ev = ny_avg + 9.8
    lr_ni.box(ab, -nu - 0.2, nu + 0.2, -nv - 0.2, nv + 0.2, ny_min - 4.2, n_pl, M_GOTHIC, M_CONC, 4.4)
    lr_ni.box(ab, -nu, nu, -nv, nv, n_pl, n_ev, M_CREAM, M_RCLAY, 4.6)
    _add_hipped_roof(ab, lr_ni, nu, nv, n_ev, 4.8, M_RCLAY, hip_inset=4.5, overhang=0.52)
    lr_ni.box(ab, -8.2, 8.2, nv - 0.2, nv + 2.2, n_pl, n_ev + 0.6, M_GLASS, M_COPPER, 3.5)
    for mu in (-8.0, -5.3, -2.6, 0.0, 2.6, 5.3, 8.0):
        lr_ni.box(ab, mu - 0.11, mu + 0.11, nv + 2.08, nv + 2.32, n_pl, n_ev + 0.65, M_DARK, M_DARK, 2.0)
    for fl in range(2):
        wz0 = n_pl + 0.72 + fl * 4.05
        for uk in (-21.0, -15.5, -11.0, 11.0, 15.5, 21.0):
            add_recessed_window(ab, lr_ni, "S", uk, wz0, wz0 + 2.05, 2.8, nv, M_DARK, M_GLASS, M_CONC, 0.22, proud_box=True)
            add_recessed_window(ab, lr_ni, "N", uk, wz0, wz0 + 2.05, 2.8, -nv, M_DARK, M_GLASS, M_CONC, 0.22, proud_box=True)
    add_sign_plate(ab, lr_ni.pt(0.0, nv + 2.42, n_ev - 0.55), lr_ni.ev, lr_ni.ez, 9.8, 2.1, "rathaus_niestetal", M_ATLAS, M_DARK, 0.12)
    add_sign_plate(ab, lr_ni.pt(0.0, -nv - 0.26, n_ev - 0.65), -lr_ni.ev, lr_ni.ez, 9.4, 2.0, "sandershausen_rewe", M_ATLAS, M_DARK, 0.12)

    # Cobblestone Niestetal Civic Plaza, Fountain & 3 Flagpoles shifted cleanly west onto dry apron (10112, -7542, zero stream overlap!)
    lr_pl = LocalRot(fr, 10112.0, -7542.0, 41.5)
    pl_min, pl_max, pl_avg = lr_pl.min_max_h(-7.5, 7.5, -5.5, 5.5)
    lr_pl.box(ab, -7.5, 7.5, -5.5, 5.5, pl_min - 2.0, pl_avg + 0.12, M_COBBLE, M_COBBLE, 3.0)
    fc_n = fr.terrain_pt(10112.0, -7542.0, 0.12)
    ab.add_textured_cyl(fc_n - Vector((0, 0, 0.3)), fc_n + Vector((0, 0, 0.72)), 2.25, 2.35, 10, M_GOTHIC, M_WATER, 2.0)
    ab.add_textured_cyl(fc_n + Vector((0, 0, 0.65)), fc_n + Vector((0, 0, 2.15)), 0.34, 0.14, 8, M_GOTHIC, M_WATER, 1.5)
    _add_flagpole(ab, fr, 10105.0, -7540.0, 9.2, [M_DARK, M_RED, M_YELLOW])
    _add_flagpole(ab, fr, 10107.8, -7542.8, 9.2, [M_RED, M_WHITE])
    _add_flagpole(ab, fr, 10110.6, -7545.6, 9.2, [M_BLUE, M_WHITE, M_YELLOW])

    # Tight Rathaus-block neighbor buildings strictly inside [10065..10162, -7578..-7482]
    heroes = [(10127.6, -7528.4, 28.0), (10112.0, -7542.0, 12.0)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, MASKS[stem], 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 80.0]
    candidates.sort(key=lambda o: o["lu"] * o["lv"], reverse=True)
    for o in candidates[:20]:
        add_hessian_fachwerk_house(ab, fr, o, rng, fachwerk_prob=0.45, burgundy_prob=0.25, shop_key=None, max_floors=3)

    return export_w21_glb(ab, mats, "Niestetal_Rathaus_Plaza", stem, jpeg_q=76)


def main():
    ensure_textures()
    if "--niestetal-only" in sys.argv:
        r3 = build_niestetal_sandershausen_fulda()
        r4 = build_niestetal_rathaus_plaza()
        print(f"  niestetal_sandershausen_fulda.glb: {r3[0]} tris | {r3[1]:.1f} KB")
        print(f"  niestetal_rathaus_plaza.glb      : {r4[0]} tris | {r4[1]:.1f} KB")
        return
    r1 = build_hofgeismar_altstadt_marktplatz()
    r2 = build_wolfhagen_altstadt_rathaus()
    r3 = build_niestetal_sandershausen_fulda()
    r4 = build_niestetal_rathaus_plaza()
    print("\n=== WAVE 21 EXPORT SUMMARY ===")
    for name, (tris, kb) in [
        ("hofgeismar_altstadt_marktplatz.glb", r1),
        ("wolfhagen_altstadt_rathaus.glb", r2),
        ("niestetal_sandershausen_fulda.glb", r3),
        ("niestetal_rathaus_plaza.glb", r4),
    ]:
        print(f"  {name:42s}: {tris:6d} tris | {kb:7.1f} KB")


if __name__ == "__main__":
    main()
