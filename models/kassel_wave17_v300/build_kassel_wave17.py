#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 17 Modular Hero Builder for DriveSim (Kassel North & East Twin Towns):
  1. vellmar_rathausplatz_ahnepark.glb        (Vellmar Rathaus, Kulturhalle Piazza, Ahnepark, KVG Tram 1)
  2. kaufungen_stiftskirche_oberkaufungen.glb (1017 Romanesque Imperial Abbey Stiftskirche Oberkaufungen & Fachwerk)
  3. kassel_fasanenhof_ihringshausen.glb      (B 3 Ihringshaeuser Str., KVG Tram 3/6/7 Terminus, Versoehnungskirche)

Strictly English/German identifiers, signage, and comments (ZERO Cyrillic).
Strictly baseline JPEG / PNG textures (0 WebP, 0 Draco, 0 SOF2).
ZERO static vehicles or trams on live roads/rails; ZERO duplicate tram tracks.
"""

import os
import sys
import json
import math
import random

from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave17_common import (
    ANCHORS, MASKS, OBBS_JSON, W17_ATLAS_UVS,
    ArchBuilder, LocalFrame, LocalRot, clear_scene,
    ensure_textures, make_w17_materials, export_w17_glb,
    terrain_h, min_road_dist, add_sign_plate, add_recessed_window,
    add_town_or_fachwerk_house, add_kvg_shelter,
    add_deciduous_tree, add_conifer_tree,
    M_CIVIC_BRICK, M_ROMANESQUE, M_FACHWERK, M_CREAM, M_OCHRE, M_TERRA, M_SAGE,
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
    uv_l = max(1.0, (2.0 * ru) / 3.4)
    ab.add_quad(n1, n0, r0, r1, [(0, 0), (uv_l, 0), (uv_l, 2.5), (0, 2.5)], mat_roof)
    ab.add_quad(s0, s1, r1, r0, [(0, 0), (uv_l, 0), (uv_l, 2.5), (0, 2.5)], mat_roof)
    ab.add_tri(lr.pt(-hu, -hv, eave_y), lr.pt(-hu, hv, eave_y), lr.pt(-hu, 0.0, eave_y + ridge_h), [(0, 0), (2, 0), (1, 1)], mat_gable)
    ab.add_tri(lr.pt(hu, hv, eave_y), lr.pt(hu, -hv, eave_y), lr.pt(hu, 0.0, eave_y + ridge_h), [(0, 0), (2, 0), (1, 1)], mat_gable)


def _add_pyramid_spire(ab, lr, uc, vc, half_w, y_base, y_tip, mat_roof, mat_trim=M_COPPER):
    p00 = lr.pt(uc - half_w, vc - half_w, y_base)
    p10 = lr.pt(uc + half_w, vc - half_w, y_base)
    p11 = lr.pt(uc + half_w, vc + half_w, y_base)
    p01 = lr.pt(uc - half_w, vc + half_w, y_base)
    ptip = lr.pt(uc, vc, y_tip)
    uvs = [(0.0, 0.0), (2.2, 0.0), (1.1, 4.2)]
    ab.add_tri(p10, p00, ptip, uvs, mat_roof)
    ab.add_tri(p01, p11, ptip, uvs, mat_roof)
    ab.add_tri(p11, p10, ptip, uvs, mat_roof)
    ab.add_tri(p00, p01, ptip, uvs, mat_roof)
    # Copper hip ribs along the 4 spire ridges
    for pc in (p00, p10, p11, p01):
        ab.add_beam(pc, ptip, 0.16, 0.16, mat_trim)
    # Finial orb and gilded wrought-iron cross
    ab.add_textured_cyl(lr.pt(uc, vc, y_tip - 0.15), lr.pt(uc, vc, y_tip + 0.45), 0.24, 0.24, 8, M_GOLD)
    ab.add_beam(lr.pt(uc, vc, y_tip + 0.2), lr.pt(uc, vc, y_tip + 2.4), 0.13, 0.13, M_GOLD)
    ab.add_beam(lr.pt(uc - 0.68, vc, y_tip + 1.65), lr.pt(uc + 0.68, vc, y_tip + 1.65), 0.12, 0.12, M_GOLD)


def _add_flagpole(ab, fr, wx, wz, height, stripe_mats):
    y0 = terrain_h(wx, wz, fr.zone)
    p_bot = fr.pt(wx, wz, y0 - 0.6)
    p_top = fr.pt(wx, wz, y0 + height)
    ab.add_cyl(p_bot, p_top, 0.09, 0.05, 8, M_STEEL)
    ab.add_cyl(fr.pt(wx, wz, y0 + height), fr.pt(wx, wz, y0 + height + 0.22), 0.14, 0.04, 8, M_GOLD)
    n = len(stripe_mats)
    fh = 1.65
    fw = 2.65
    sh = fh / float(n)
    for idx, sm in enumerate(stripe_mats):
        z_hi = y0 + height - 0.28 - idx * sh
        z_lo = z_hi - sh
        f0 = fr.pt(wx + 0.08, wz, z_lo)
        f1 = fr.pt(wx + 0.08 + fw, wz - 0.45, z_lo - 0.12)
        f2 = fr.pt(wx + 0.08 + fw, wz - 0.45, z_hi - 0.12)
        f3 = fr.pt(wx + 0.08, wz, z_hi)
        ab.add_quad(f0, f1, f2, f3, [(0, 0), (1, 0), (1, 1), (0, 1)], sm)
        ab.add_quad(f1, f0, f3, f2, [(0, 0), (1, 0), (1, 1), (0, 1)], sm)


def _add_street_trees(ab, fr, tree_spots, rng):
    # Legacy baked geometric trees disabled (DriveSim 3.0.0 spawns real instanced PBR trees).
    return


# ============================================================================
# 1. VELLMAR TOWN CENTER (Rathausplatz, Kulturhalle Piazza, Ahnepark, Tram 1)
# ============================================================================
def build_vellmar_rathausplatz_ahnepark():
    stem = "vellmar_rathausplatz_ahnepark"
    zone = "vellmar"
    clear_scene()
    mats = make_w17_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1701)

    # --- Hero 1: Rathaus Vellmar (cx=4580.5, cz=-12077.5, long axis deg=7.4, 50.2m x 25.7m) ---
    # Note: -v points NORTH toward Rathausplatz (4585, -12118) & Street-View camera (4616, -12136)!
    lr_rat = LocalRot(fr, 4580.5, -12077.5, 7.4)
    hu, hv = 25.0, 12.6
    y_min, y_max, y_avg = lr_rat.min_max_h(-hu, hu, -hv, hv)
    plinth = y_max + 0.65
    eave = y_avg + 11.4

    # Deep terrain skirt + warm terracotta civic brick volume
    lr_rat.box(ab, -hu - 0.25, hu + 0.25, -hv - 0.25, hv + 0.25, y_min - 4.2, plinth, M_CONC, M_CONC, 4.5)
    lr_rat.box(ab, -hu, hu, -hv, hv, plinth, eave, M_CIVIC_BRICK, M_CONC, 4.5)
    # Horizontal limestone belt courses & overhanging copper-trimmed cornice
    for by in (plinth + 3.45, plinth + 7.15):
        lr_rat.box(ab, -hu - 0.16, hu + 0.16, -hv - 0.16, hv + 0.16, by, by + 0.34, M_CONC, M_CONC, 4.0)
    lr_rat.box(ab, -hu - 0.55, hu + 0.55, -hv - 0.55, hv + 0.55, eave - 0.22, eave + 0.45, M_DARK, M_CONC, 4.0)
    lr_rat.box(ab, -hu - 0.62, hu + 0.62, -hv - 0.62, hv + 0.62, eave + 0.35, eave + 0.62, M_COPPER, M_COPPER, 3.5)

    # Recessed 3D civic ribbon windows on all 4 facades (3 stories)
    for fl in range(3):
        wz0 = plinth + 0.68 + fl * 3.55
        wz1 = wz0 + 2.05
        for k in range(8):
            uk = -hu + 3.1 + k * 6.25
            if abs(uk) < 6.8 and fl == 0:
                continue  # Main entrance glass atrium on N facade
            add_recessed_window(ab, lr_rat, "N", uk, wz0, wz1, 3.2, -hv, M_DARK, M_GLASS, M_CONC, 0.24, proud_box=True)
            add_recessed_window(ab, lr_rat, "S", uk, wz0, wz1, 3.2, hv, M_DARK, M_GLASS, M_CONC, 0.24, proud_box=True)
        for k in range(3):
            vk = -hv + 3.8 + k * 8.6
            add_recessed_window(ab, lr_rat, "W", vk, wz0, wz1, 3.0, -hu, M_DARK, M_GLASS, M_CONC, 0.24, proud_box=True)
            add_recessed_window(ab, lr_rat, "E", vk, wz0, wz1, 3.0, hu, M_DARK, M_GLASS, M_CONC, 0.24, proud_box=True)

    # Projecting glazed Civic Entrance Atrium & cantilevered steel canopy on Rathausplatz (-v) facade
    lr_rat.box(ab, -7.8, 7.8, -hv - 3.6, -hv + 0.2, y_min - 3.5, plinth + 0.15, M_COBBLE, M_COBBLE, 3.5)
    lr_rat.box(ab, -6.8, 6.8, -hv - 2.6, -hv + 0.1, plinth, eave + 2.8, M_GLASS, M_CONC, 3.5)
    # Aluminum curtain-wall vertical mullions & transoms on the projecting civic foyer
    for mu in (-6.6, -4.4, -2.2, 0.0, 2.2, 4.4, 6.6):
        lr_rat.box(ab, mu - 0.11, mu + 0.11, -hv - 2.75, -hv - 2.52, plinth, eave + 2.85, M_DARK, M_DARK, 2.0)
    for my in (plinth + 3.4, plinth + 7.0, eave, eave + 2.7):
        lr_rat.box(ab, -6.9, 6.9, -hv - 2.78, -hv + 0.15, my, my + 0.26, M_DARK, M_STEEL, 3.0)
    # Deep overhanging glass-and-steel entrance canopy + colonnade piers
    lr_rat.box(ab, -8.4, 8.4, -hv - 5.4, -hv - 2.5, plinth + 3.85, plinth + 4.30, M_DARK, M_STEEL, 3.0)
    for px in (-7.6, -3.8, 3.8, 7.6):
        ab.add_cyl(lr_rat.pt(px, -hv - 4.9, plinth - 0.4), lr_rat.pt(px, -hv - 4.9, plinth + 3.9), 0.18, 0.18, 8, M_STEEL)
    # Council chamber clerestory lantern on roof (+14.8 m)
    lr_rat.box(ab, -12.5, 12.5, -5.2, 5.2, eave + 0.4, eave + 3.1, M_GLASS, M_CONC, 4.0)
    lr_rat.box(ab, -13.0, 13.0, -5.7, 5.7, eave + 2.9, eave + 3.45, M_COPPER, M_COPPER, 4.0)
    for cu in range(-12, 13, 3):
        lr_rat.box(ab, cu - 0.09, cu + 0.09, -5.32, 5.32, eave + 0.4, eave + 3.0, M_DARK, M_DARK, 2.0)
    # Crisp RATHAUS VELLMAR civic signage facing Rathausplatz (-v) and south (+v)
    add_sign_plate(ab, lr_rat.pt(0.0, -hv - 5.48, plinth + 4.95), -lr_rat.ev, lr_rat.ez, 10.4, 2.3, "rathaus_vellmar", M_ATLAS, M_DARK, 0.14)
    add_sign_plate(ab, lr_rat.pt(0.0, hv + 0.22, eave - 1.35), lr_rat.ev, lr_rat.ez, 9.6, 2.1, "rathaus_vellmar", M_ATLAS, M_DARK, 0.12)

    # --- Hero 2: Kulturhalle Piazza / Festplatz (cx=4625.2, cz=-12063.4, deg=7.5, 42.0m x 25.1m) ---
    lr_piz = LocalRot(fr, 4625.2, -12063.4, 7.5)
    pu, pv = 20.8, 12.2
    py_min, py_max, py_avg = lr_piz.min_max_h(-pu, pu, -pv, pv)
    p_pl = py_max + 0.55
    p_ev = py_avg + 11.2
    lr_piz.box(ab, -pu - 0.2, pu + 0.2, -pv - 0.2, pv + 0.2, py_min - 4.2, p_pl, M_CONC, M_CONC, 4.5)
    lr_piz.box(ab, -pu, pu, -pv, pv, p_pl, p_ev, M_CIVIC_BRICK, M_CONC, 4.5)
    lr_piz.box(ab, -pu - 0.45, pu + 0.45, -pv - 0.45, pv + 0.45, p_ev - 0.2, p_ev + 0.55, M_DARK, M_COPPER, 4.0)
    # Glazed event foyer along North (-v) & East (+u, Tram-1-facing) facades
    lr_piz.box(ab, -13.5, 13.5, -pv - 0.35, -pv + 0.1, p_pl + 0.1, p_ev - 1.5, M_GLASS, M_DARK, 3.5)
    for mu in range(-12, 13, 3):
        lr_piz.box(ab, mu - 0.10, mu + 0.10, -pv - 0.45, -pv - 0.28, p_pl, p_ev - 1.4, M_STEEL, M_STEEL, 2.0)
    lr_piz.box(ab, pu - 0.1, pu + 0.40, -7.8, 7.8, p_pl + 0.1, p_ev - 1.8, M_GLASS, M_DARK, 3.5)
    for mv in (-7.5, -5.0, -2.5, 0.0, 2.5, 5.0, 7.5):
        lr_piz.box(ab, pu + 0.25, pu + 0.48, mv - 0.10, mv + 0.10, p_pl, p_ev - 1.7, M_STEEL, M_STEEL, 2.0)
    # Arched copper-ribbed rooftop skylight barrel lantern (+14.4 m)
    for k in range(5):
        a0 = math.pi * k / 5.0
        a1 = math.pi * (k + 1) / 5.0
        r_arc = 5.4
        v0, z0 = -math.cos(a0) * r_arc, p_ev + 0.45 + math.sin(a0) * 3.1
        v1, z1 = -math.cos(a1) * r_arc, p_ev + 0.45 + math.sin(a1) * 3.1
        m_seg = M_GLASS if (1 <= k <= 3) else M_COPPER
        ab.add_quad(lr_piz.pt(-14.5, v0, z0), lr_piz.pt(14.5, v0, z0),
                    lr_piz.pt(14.5, v1, z1), lr_piz.pt(-14.5, v1, z1), [(0, 0), (5, 0), (5, 1), (0, 1)], m_seg)
    for ru in (-14.5, -7.25, 0.0, 7.25, 14.5):
        lr_piz.box(ab, ru - 0.22, ru + 0.22, -5.5, 5.5, p_ev + 0.35, p_ev + 3.65, M_COPPER, M_COPPER, 2.5)
    # PIAZZA KULTURHALLE AHNEPARK signs on both plaza (-v) and Tram-1 (+u) facades
    add_sign_plate(ab, lr_piz.pt(0.0, -pv - 0.55, p_ev - 0.75), -lr_piz.ev, lr_piz.ez, 10.2, 2.15, "piazza_vellmar", M_ATLAS, M_DARK, 0.12)
    add_sign_plate(ab, lr_piz.pt(pu + 0.55, 0.0, p_ev - 0.85), lr_piz.eu, lr_piz.ez, 9.6, 2.05, "piazza_vellmar", M_ATLAS, M_DARK, 0.12)

    # --- Hero 3: Rathausplatz Cobblestone Square, Multi-Tier Fountain & 3 Civic Flagpoles ---
    lr_sq = LocalRot(fr, 4586.0, -12113.5, 7.4)
    sq_min, sq_max, sq_avg = lr_sq.min_max_h(-10.5, 10.5, -7.5, 7.5)
    # Terrain-following cobblestone terrace pad (strictly clear of roads: road_d >= 5.3 m!)
    lr_sq.box(ab, -10.5, 10.5, -7.5, 7.5, sq_min - 2.0, sq_avg + 0.16, M_COBBLE, M_COBBLE, 3.0)
    # Octagonal stone civic fountain + sparkling blue basin & upper water tier
    f_c = lr_sq.pt(0.0, 0.0, sq_avg + 0.16)
    ab.add_textured_cyl(f_c - Vector((0, 0, 0.4)), f_c + Vector((0, 0, 0.65)), 3.65, 3.65, 12, M_CONC, M_CONC, 2.5)
    ab.add_textured_cyl(f_c + Vector((0, 0, 0.42)), f_c + Vector((0, 0, 0.54)), 3.22, 3.22, 12, M_WATER, M_WATER, 2.0)
    ab.add_textured_cyl(f_c + Vector((0, 0, 0.45)), f_c + Vector((0, 0, 1.85)), 0.52, 0.42, 10, M_CONC, M_CONC, 2.0)
    ab.add_textured_cyl(f_c + Vector((0, 0, 1.72)), f_c + Vector((0, 0, 1.98)), 1.48, 1.58, 12, M_CONC, M_WATER, 2.0)
    ab.add_textured_cyl(f_c + Vector((0, 0, 1.90)), f_c + Vector((0, 0, 3.15)), 0.14, 0.05, 8, M_WATER, M_WATER, 1.5)
    # Wooden civic benches around fountain
    for bu, bv in ((-7.2, -3.5), (-7.2, 3.5), (7.2, -3.5), (7.2, 3.5)):
        lr_sq.box(ab, bu - 1.1, bu + 1.1, bv - 0.35, bv + 0.35, sq_avg + 0.52, sq_avg + 0.65, M_WOOD, M_WOOD, 1.5)
        lr_sq.box(ab, bu - 0.9, bu - 0.75, bv - 0.3, bv + 0.3, sq_avg + 0.14, sq_avg + 0.54, M_DARK, M_DARK, 1.0)
        lr_sq.box(ab, bu + 0.75, bu + 0.9, bv - 0.3, bv + 0.3, sq_avg + 0.14, sq_avg + 0.54, M_DARK, M_DARK, 1.0)
    # 3 Tall civic flagpoles (Germany, Hesse, Vellmar)
    _add_flagpole(ab, fr, 4573.5, -12106.5, 9.8, [M_DARK, M_RED, M_YELLOW])
    _add_flagpole(ab, fr, 4577.5, -12107.0, 9.8, [M_RED, M_WHITE])
    _add_flagpole(ab, fr, 4581.5, -12107.5, 9.8, [M_BLUE, M_WHITE, M_YELLOW])

    # --- Hero 4: KVG Tram 1 Stop Vellmar Rathaus / Vellmar-Nord (strictly outside live tracks & roads!) ---
    add_kvg_shelter(ab, fr, 4656.5, -12095.0, -82.0, dfi_key="kvg_dfi_tram1")
    add_kvg_shelter(ab, fr, 4652.5, -12128.0, -78.0, dfi_key="kvg_dfi_tram1")

    # --- Hero 5: Ahnepark Lakeside Pond, Timber Deck & Pavilion (NW open park corner, 04_wiki_vellmar_2!) ---
    lr_ah = LocalRot(fr, 4476.0, -12038.0, 12.0)
    ah_min, ah_max, ah_avg = lr_ah.min_max_h(-15.0, 15.0, -10.0, 10.0)
    # Stone-rimmed lake basin + serene reflective water surface
    lr_ah.box(ab, -14.5, 14.5, -9.5, 9.5, ah_min - 2.2, ah_avg + 0.08, M_CONC, M_CONC, 4.0)
    lr_ah.box(ab, -13.6, 13.6, -8.6, 8.6, ah_avg + 0.02, ah_avg + 0.16, M_WATER, M_WATER, 6.0)
    # Cantilevered lakeside wooden boardwalk terrace + timber pergola pavilion
    lr_ah.box(ab, 8.2, 16.5, -6.5, 6.5, ah_min - 2.0, ah_avg + 0.42, M_WOOD, M_WOOD, 2.5)
    for pu_p in (9.2, 15.6):
        for pv_p in (-5.6, 0.0, 5.6):
            ab.add_cyl(lr_ah.pt(pu_p, pv_p, ah_avg + 0.35), lr_ah.pt(pu_p, pv_p, ah_avg + 3.65), 0.14, 0.14, 6, M_WOOD)
    lr_ah.box(ab, 8.6, 16.2, -6.2, 6.2, ah_avg + 3.55, ah_avg + 3.85, M_WOOD, M_COPPER, 3.0)
    _add_gabled_roof(ab, lr_ah, 3.8, 6.0, ah_avg + 3.8, 1.4, M_COPPER, M_WOOD, overhang=0.35)
    # Dark-steel safety rail along water edge
    lr_ah.box(ab, 8.2, 8.38, -6.4, 6.4, ah_avg + 1.32, ah_avg + 1.44, M_DARK, M_DARK, 2.0)

    # --- Hero 6: Town Center Retail (REWE & Sparkasse/Apotheke) + ~50 Real HVBG LoD2 Vellmar Blocks ---
    heroes = [(4580.5, -12077.5, 22.0), (4625.2, -12063.4, 18.0)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, MASKS[stem], 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 115.0]
    candidates.sort(key=lambda o: o["lu"] * o["lv"], reverse=True)
    for o in candidates[:52]:
        sk = None
        if math.hypot(o["cx"] - 4514.1, o["cz"] + 12095.5) < 12.0:
            sk = "rewe_markt"
        elif math.hypot(o["cx"] - 4586.9, o["cz"] + 12204.1) < 12.0:
            sk = "sparkasse_apo"
        max_fl = 7 if o["h_max"] >= 19.0 else 5
        add_town_or_fachwerk_house(ab, fr, o, rng, fachwerk_prob=0.14, shop_key=sk, max_floors=max_fl)

    # Lush park & plaza trees (Ahnepark lakeside + Rathausplatz border — clear of Rathaus & Piazza signage!)
    _add_street_trees(ab, fr, [
        (4458, -12026, 12.5, 4.8, "dec"), (4468, -12018, 11.2, 4.4, "dec"),
        (4488, -12022, 13.0, 4.9, "dec"), (4496, -12046, 11.8, 4.5, "dec"),
        (4460, -12054, 13.5, 3.6, "pine"), (4476, -12058, 12.0, 4.4, "dec"),
        (4554, -12116, 10.2, 3.8, "dec"), (4564, -12126, 9.6, 3.6, "dec"),
        (4638, -12098, 10.2, 3.9, "dec"), (4644, -12064, 10.5, 3.8, "dec"),
        (4548, -12068, 11.0, 4.0, "dec"), (4592, -12152, 10.0, 3.8, "dec"),
    ], rng)

    return export_w17_glb(ab, mats, "Vellmar_Rathausplatz_Ahnepark", stem, jpeg_q=78)


# ============================================================================
# 2. OBERKAUFUNGEN (1017 Romanesque Imperial Abbey Stiftskirche & Fachwerk)
# ============================================================================
def build_kaufungen_stiftskirche_oberkaufungen():
    stem = "kaufungen_stiftskirche_oberkaufungen"
    zone = "kaufungen"
    clear_scene()
    mats = make_w17_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1017)

    # --- Hero 1: 1017 Romanesque Imperial Abbey Stiftskirche Oberkaufungen ---
    # Exact HVBG LoD2 footprint axis: cx=16236.0, cz=-3160.0, deg=-27.8 (Westwerk at u=-18, Choir Apse at u=+22)
    lr = LocalRot(fr, 16236.0, -3160.0, -27.8)
    y_min, y_max, y_avg = lr.min_max_h(-24.0, 24.0, -14.0, 14.0)
    yb = y_avg + 0.35

    # Fortified medieval sandstone plinth terrace (Stiftsfreiheit plateau)
    lr.box(ab, -25.5, 25.5, -15.0, 15.0, y_min - 5.2, yb, M_ROMANESQUE, M_COBBLE, 4.5)

    # 1A. Massive Twin-Tower Romanesque Westwerk (u=-22.8..-13.5, v=-8.2..+8.2)
    # Solid stone lower Westwerk bastion (+11.8 m)
    lr.box(ab, -22.8, -13.5, -8.2, 8.2, yb - 2.0, yb + 11.8, M_ROMANESQUE, M_RSLATE, 4.2)
    # Recessed Romanesque West Portal (arch frame + timber abbey double doors)
    lr.box(ab, -23.15, -22.65, -2.55, 2.55, yb, yb + 4.85, M_ROMANESQUE, M_CONC, 3.0)
    lr.box(ab, -22.95, -22.70, -1.75, 1.75, yb, yb + 3.85, M_WOOD, M_DARK, 2.5)
    lr.box(ab, -23.22, -22.65, -2.8, 2.8, yb + 4.75, yb + 5.25, M_CONC, M_CONC, 3.0)
    # Central Westwerk rose/arched window above portal
    add_recessed_window(ab, lr, "W", 0.0, yb + 6.4, yb + 9.8, 2.2, -22.8, M_CONC, M_GLASS, M_CONC, 0.28, proud_box=True)

    # Twin Pale-Plastered Romanesque Square Towers (05_wiki_kaufungen_2.jpg!)
    # North Tower (v=-7.8..-1.8) & South Tower (v=+1.8..+7.8), rising to +23.5 m + twin 36.8 m pyramidal spires!
    for tc_v in (-4.8, 4.8):
        u0_t, u1_t = -22.0, -14.4
        v0_t, v1_t = tc_v - 3.1, tc_v + 3.1
        uc_t = 0.5 * (u0_t + u1_t)
        # Plastered upper tower shaft (M_CREAM) w/ sandstone corner quoins & stone belt courses
        lr.box(ab, u0_t, u1_t, v0_t, v1_t, yb + 11.6, yb + 23.6, M_CREAM, M_RSLATE, 4.2)
        for cu in (u0_t - 0.12, u1_t - 0.48):
            for cv in (v0_t - 0.12, v1_t - 0.48):
                lr.box(ab, cu, cu + 0.60, cv, cv + 0.60, yb + 11.6, yb + 23.6, M_ROMANESQUE, M_ROMANESQUE, 3.0)
        for by in (yb + 14.2, yb + 17.4, yb + 20.4, yb + 23.3):
            lr.box(ab, u0_t - 0.22, u1_t + 0.22, v0_t - 0.22, v1_t + 0.22, by, by + 0.32, M_CONC, M_CONC, 3.5)
        # Paired Romanesque arched belfry openings on all 4 faces (strictly below the +21.9 m clock band!)
        for side_lbl, pos_c, w_c in (("W", tc_v, u0_t), ("E", tc_v, u1_t), ("N", uc_t, v0_t), ("S", uc_t, v1_t)):
            for off in (-1.2, 1.2):
                add_recessed_window(ab, lr, side_lbl, pos_c + off, yb + 14.8, yb + 17.0, 1.15, w_c, M_CONC, M_DARK, M_CONC, 0.26, proud_box=True)
                add_recessed_window(ab, lr, side_lbl, pos_c + off, yb + 17.9, yb + 20.1, 1.25, w_c, M_CONC, M_DARK, M_CONC, 0.26, proud_box=True)
        # Authentic Gold-on-Black Romanesque Tower Clocks centered cleanly in dedicated upper band (+21.95 m!)
        add_sign_plate(ab, lr.pt(u0_t - 0.14, tc_v, yb + 21.95), -lr.eu, lr.ez, 2.25, 2.25, "clock_stiftskirche", M_ATLAS, M_DARK, 0.08)
        if tc_v < 0:
            add_sign_plate(ab, lr.pt(uc_t, v0_t - 0.14, yb + 21.95), -lr.ev, lr.ez, 2.25, 2.25, "clock_stiftskirche", M_ATLAS, M_DARK, 0.08)
        else:
            add_sign_plate(ab, lr.pt(uc_t, v1_t + 0.14, yb + 21.95), lr.ev, lr.ez, 2.25, 2.25, "clock_stiftskirche", M_ATLAS, M_DARK, 0.08)
        # Steep Pyramidal Twin Spires rising from +23.5 m up to +36.8 m (+ gilded crosses at +39.2 m!)
        _add_pyramid_spire(ab, lr, uc_t, tc_v, 3.45, yb + 23.5, yb + 36.8, M_RSLATE, M_COPPER)

    # Central Westwerk bridge gable connecting the two towers
    lr.box(ab, -21.2, -14.8, -1.9, 1.9, yb + 11.6, yb + 17.8, M_CREAM, M_RSLATE, 4.0)
    add_recessed_window(ab, lr, "W", 0.0, yb + 12.6, yb + 16.2, 1.85, -21.2, M_CONC, M_GLASS, M_CONC, 0.24, proud_box=True)

    # 1B. Monumental Romanesque Basilica Nave & Lower Side Aisles (u=-13.5..+14.0)
    lr.box(ab, -13.5, 14.0, -5.6, 5.6, yb, yb + 15.2, M_ROMANESQUE, M_RSLATE, 4.2)
    _add_gabled_roof(ab, lr, 13.75, 5.6, yb + 15.2, 7.6, M_RSLATE, M_ROMANESQUE, overhang=0.55)
    # Lower North & South side aisles with sloped lean-to slate roofs & stone buttresses
    for sgn in (-1.0, 1.0):
        v_in, v_out = sgn * 5.5, sgn * 10.2
        v0a, v1a = min(v_in, v_out), max(v_in, v_out)
        lr.box(ab, -13.5, 5.5, v0a, v1a, yb, yb + 8.6, M_ROMANESQUE, M_RSLATE, 4.2)
        # Lean-to roof sloping from nave wall (+11.0 m) down to aisle eave (+8.5 m)
        p_in0, p_in1 = lr.pt(-13.8, v_in, yb + 11.0), lr.pt(5.8, v_in, yb + 11.0)
        p_out0, p_out1 = lr.pt(-13.8, v_out + sgn * 0.45, yb + 8.45), lr.pt(5.8, v_out + sgn * 0.45, yb + 8.45)
        if sgn < 0:
            ab.add_quad(p_out1, p_out0, p_in0, p_in1, [(0, 0), (6, 0), (6, 2), (0, 2)], M_RSLATE)
        else:
            ab.add_quad(p_out0, p_out1, p_in1, p_in0, [(0, 0), (6, 0), (6, 2), (0, 2)], M_RSLATE)
        # Buttresses + Romanesque arched aisle & upper clerestory windows
        side_lbl = "N" if sgn < 0 else "S"
        for uk in (-10.5, -6.5, -2.5, 1.5):
            add_recessed_window(ab, lr, side_lbl, uk, yb + 3.2, yb + 6.8, 1.55, v_out, M_CONC, M_GLASS, M_CONC, 0.26, proud_box=True)
            add_recessed_window(ab, lr, side_lbl, uk, yb + 11.6, yb + 14.2, 1.45, sgn * 5.6, M_CONC, M_GLASS, M_CONC, 0.26, proud_box=True)
            bu0, bu1 = uk + 1.8, uk + 2.5
            bv0, bv1 = (v_out - 0.85, v_out + 0.1) if sgn < 0 else (v_out - 0.1, v_out + 0.85)
            lr.box(ab, bu0, bu1, bv0, bv1, yb, yb + 8.2, M_ROMANESQUE, M_CONC, 3.0)

    # 1C. Cruciform Romanesque Transept (u=+5.5..+13.8, v=-13.8..+13.8)
    lr.box(ab, 5.5, 13.8, -13.8, 13.8, yb, yb + 15.0, M_ROMANESQUE, M_RSLATE, 4.2)
    # Cross-gable roof running along V axis
    tr_u0, tr_u1, tr_u_c = 5.1, 14.2, 9.65
    tr_v0, tr_v1 = -14.2, 14.2
    ab.add_quad(lr.pt(tr_u0, tr_v0, yb + 14.85), lr.pt(tr_u0, tr_v1, yb + 14.85),
                lr.pt(tr_u_c, tr_v1, yb + 22.3), lr.pt(tr_u_c, tr_v0, yb + 22.3), [(0, 0), (8, 0), (8, 2.5), (0, 2.5)], M_RSLATE)
    ab.add_quad(lr.pt(tr_u1, tr_v1, yb + 14.85), lr.pt(tr_u1, tr_v0, yb + 14.85),
                lr.pt(tr_u_c, tr_v0, yb + 22.3), lr.pt(tr_u_c, tr_v1, yb + 22.3), [(0, 0), (8, 0), (8, 2.5), (0, 2.5)], M_RSLATE)
    ab.add_tri(lr.pt(5.5, -13.8, yb + 15.0), lr.pt(13.8, -13.8, yb + 15.0), lr.pt(tr_u_c, -13.8, yb + 22.3), [(0, 0), (2, 0), (1, 1)], M_ROMANESQUE)
    ab.add_tri(lr.pt(13.8, 13.8, yb + 15.0), lr.pt(5.5, 13.8, yb + 15.0), lr.pt(tr_u_c, 13.8, yb + 22.3), [(0, 0), (2, 0), (1, 1)], M_ROMANESQUE)
    for sgn, s_lbl in ((-1.0, "N"), (1.0, "S")):
        for uk in (7.4, 9.65, 11.9):
            add_recessed_window(ab, lr, s_lbl, uk, yb + 5.5, yb + 12.2, 1.45, sgn * 13.8, M_CONC, M_GLASS, M_CONC, 0.28, proud_box=True)
    # Central crossing copper ridge turret (Dachreiter)
    ab.add_textured_cyl(lr.pt(tr_u_c, 0.0, yb + 21.8), lr.pt(tr_u_c, 0.0, yb + 25.2), 1.35, 1.25, 8, M_COPPER, M_COPPER, 2.5)
    ab.add_textured_cyl(lr.pt(tr_u_c, 0.0, yb + 25.1), lr.pt(tr_u_c, 0.0, yb + 29.8), 1.35, 0.02, 8, M_COPPER, M_COPPER, 2.5)

    # 1D. Romanesque Eastern Choir & Semicircular Apse (u=+13.8..+24.2)
    lr.box(ab, 13.8, 21.5, -5.4, 5.4, yb, yb + 14.2, M_ROMANESQUE, M_RSLATE, 4.2)
    ab.add_quad(lr.pt(21.8, -5.8, yb + 14.0), lr.pt(13.6, -5.8, yb + 14.0),
                lr.pt(13.6, 0.0, yb + 20.6), lr.pt(21.8, 0.0, yb + 20.6), [(0, 0), (3, 0), (3, 2), (0, 2)], M_RSLATE)
    ab.add_quad(lr.pt(13.6, 5.8, yb + 14.0), lr.pt(21.8, 5.8, yb + 14.0),
                lr.pt(21.8, 0.0, yb + 20.6), lr.pt(13.6, 0.0, yb + 20.6), [(0, 0), (3, 0), (3, 2), (0, 2)], M_RSLATE)
    # Semicircular eastern apse drum + conical slate roof
    ab.add_textured_cyl(lr.pt(21.2, 0.0, yb - 2.0), lr.pt(21.2, 0.0, yb + 11.4), 5.1, 5.1, 14, M_ROMANESQUE, M_CONC, 4.0)
    ab.add_textured_cyl(lr.pt(21.2, 0.0, yb + 11.3), lr.pt(21.2, 0.0, yb + 15.8), 5.45, 0.02, 14, M_RSLATE, M_RSLATE, 3.5)

    # 1E. Formal Cloister Stiftsgarten Parterre (south +v side, matching 02_sat_kaufungen_z18.png!)
    g_min, g_max, g_avg = lr.min_max_h(-8.0, 16.0, 15.5, 29.5)
    lr.box(ab, -8.5, 16.5, 15.5, 29.5, g_min - 3.5, g_avg + 0.18, M_CONC, M_CONC, 4.0)
    for qu0, qu1 in ((-7.4, 2.6), (5.4, 15.4)):
        for qv0, qv1 in ((16.5, 21.4), (23.6, 28.5)):
            lr.box(ab, qu0, qu1, qv0, qv1, g_avg + 0.14, g_avg + 0.30, M_GRASS, M_GRASS, 3.0)
    # Central stone cloister fountain
    fc_k = lr.pt(4.0, 22.5, g_avg + 0.18)
    ab.add_textured_cyl(fc_k, fc_k + Vector((0, 0, 0.72)), 1.65, 1.65, 8, M_ROMANESQUE, M_WATER, 2.0)
    ab.add_textured_cyl(fc_k + Vector((0, 0, 0.65)), fc_k + Vector((0, 0, 2.1)), 0.25, 0.16, 6, M_ROMANESQUE, M_CONC, 1.5)

    # Fortified Stiftsfreiheit stone perimeter retaining wall & ANNO 1017 heritage stele
    lr.box(ab, -27.2, -26.4, -14.5, -5.5, y_min - 3.5, yb + 1.55, M_ROMANESQUE, M_CONC, 3.5)
    lr.box(ab, -27.2, -26.4, 5.5, 14.5, y_min - 3.5, yb + 1.55, M_ROMANESQUE, M_CONC, 3.5)
    add_sign_plate(ab, lr.pt(-26.8, -5.2, yb + 1.95), -lr.eu, lr.ez, 2.15, 2.15, "stiftskirche_stele", M_ATLAS, M_DARK, 0.14, double_sided=True)

    # --- Hero 2: Authentic Medieval Hessian Fachwerk Canons' Houses & Village Core (~50 HVBG LoD2 blocks) ---
    heroes = [(16236.0, -3160.0, 28.5), (16218.0, -3150.0, 14.0), (16256.3, -3170.2, 14.0)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, MASKS[stem], 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 75.0]
    candidates.sort(key=lambda o: o["lu"] * o["lv"], reverse=True)
    for o in candidates[:54]:
        sk = None
        if math.hypot(o["cx"] - 16203.7, o["cz"] + 3091.6) < 12.0 or math.hypot(o["cx"] - 16229.7, o["cz"] + 3125.3) < 10.0:
            sk = "oberkauf_rathaus"
        add_town_or_fachwerk_house(ab, fr, o, rng, fachwerk_prob=0.74, shop_key=sk, max_floors=4)

    # Clean KVG Bus / Tram 4 sidewalk shelter near Oberkaufungen Kirchplatz/Leipziger Strasse
    add_kvg_shelter(ab, fr, 16180.0, -3224.0, 28.0, dfi_key="kvg_dfi_tram1")

    # Abbey churchyard linden & conifer trees framing Stiftskirche & Stiftsgarten (keeping NW nave view 100% open!)
    _add_street_trees(ab, fr, [
        (16188, -3134, 11.8, 4.2, "dec"), (16236, -3196, 11.5, 4.2, "dec"),
        (16268, -3198, 13.0, 4.5, "dec"), (16280, -3162, 12.5, 4.4, "dec"),
        (16254, -3122, 11.0, 4.0, "dec"), (16216, -3112, 11.8, 4.2, "dec"),
        (16170, -3146, 13.2, 3.6, "pine"), (16288, -3138, 12.8, 3.5, "pine"),
    ], rng)

    return export_w17_glb(ab, mats, "Kaufungen_Stiftskirche_Oberkaufungen", stem, jpeg_q=78)


# ============================================================================
# 3. KASSEL-FASANENHOF & FULDATAL-IHRINGSHAUSEN (B 3, Tram 3/6/7, Church)
# ============================================================================
def build_fasanenhof_ihringshausen():
    stem = "kassel_fasanenhof_ihringshausen"
    zone = "fasanenhof"
    clear_scene()
    mats = make_w17_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1703)

    # --- Hero 1: Iconic Modern Ev. Versoehnungskirche / Erloeserkirche & 31.5m Campanile ---
    # Anchored on the exact real 28.7 m HVBG landmark tower footprints (8201.1, -9663.0) & (8205.2, -9673.8)
    lr_ch = LocalRot(fr, 8201.1, -9663.0, -163.2)
    cy_min, cy_max, cy_avg = lr_ch.min_max_h(-12.0, 12.0, -12.0, 12.0)
    cp = cy_max + 0.55

    # Modern glazed brick-and-concrete sanctuary hall with dramatic soaring asymmetrical roof
    lr_ch.box(ab, -10.5, 10.5, -6.2, 6.2, cy_min - 4.2, cp, M_CONC, M_CONC, 4.0)
    lr_ch.box(ab, -10.2, 10.2, -5.8, 5.8, cp, cp + 11.5, M_CIVIC_BRICK, M_RSLATE, 4.2)
    # Tall vertical stained-glass nave curtain wall facing B 3 / Fasanenhof
    lr_ch.box(ab, -7.8, 7.8, -6.02, -5.75, cp + 1.2, cp + 10.6, M_GLASS, M_DARK, 3.0)
    lr_ch.box(ab, -7.8, 7.8, 5.75, 6.02, cp + 1.2, cp + 10.6, M_GLASS, M_DARK, 3.0)
    for mu in (-7.2, -4.8, -2.4, 0.0, 2.4, 4.8, 7.2):
        lr_ch.box(ab, mu - 0.14, mu + 0.14, -6.12, 6.12, cp + 1.0, cp + 10.8, M_CONC, M_CONC, 2.0)
    # Sloped copper-clad asymmetrical modern church roof
    ab.add_quad(lr_ch.pt(-10.8, -6.4, cp + 11.2), lr_ch.pt(10.8, -6.4, cp + 11.2),
                lr_ch.pt(10.8, 6.4, cp + 15.8), lr_ch.pt(-10.8, 6.4, cp + 15.8), [(0, 0), (5, 0), (5, 3), (0, 3)], M_COPPER)
    ab.add_tri(lr_ch.pt(-10.2, -5.8, cp + 11.5), lr_ch.pt(-10.2, 5.8, cp + 11.5), lr_ch.pt(-10.2, 5.8, cp + 15.6), [(0, 0), (3, 0), (3, 1.2)], M_GLASS)
    ab.add_tri(lr_ch.pt(10.2, 5.8, cp + 11.5), lr_ch.pt(10.2, -5.8, cp + 11.5), lr_ch.pt(10.2, 5.8, cp + 15.6), [(0, 0), (3, 0), (3, 1.2)], M_GLASS)
    # Soaring 31.5m Freestanding Concrete-and-Copper Campanile Bell Tower + Gilded Cross (visible from B 3!)
    tu0, tu1, tv0, tv1 = 10.8, 15.4, -3.2, 3.2
    lr_ch.box(ab, tu0, tu1, tv0, tv1, cy_min - 4.2, cp + 31.5, M_CONC, M_COPPER, 4.5)
    # Tall louvered belfry recesses on all 4 campanile faces
    for s_lbl, pos_c, w_c in (("W", 0.0, tu0), ("E", 0.0, tu1), ("N", 13.1, tv0), ("S", 13.1, tv1)):
        add_recessed_window(ab, lr_ch, s_lbl, pos_c, cp + 19.5, cp + 29.2, 2.4, w_c, M_COPPER, M_DARK, M_CONC, 0.30, proud_box=True)
    # Slanted copper belfry crown + glowing 5.2 m gilded cross soaring to +37.5 m!
    lr_ch.box(ab, tu0 - 0.3, tu1 + 0.3, tv0 - 0.3, tv1 + 0.3, cp + 31.3, cp + 32.4, M_COPPER, M_COPPER, 3.0)
    ab.add_beam(lr_ch.pt(13.1, 0.0, cp + 32.2), lr_ch.pt(13.1, 0.0, cp + 37.8), 0.24, 0.24, M_GOLD)
    ab.add_beam(lr_ch.pt(13.1, -1.65, cp + 35.8), lr_ch.pt(13.1, 1.65, cp + 35.8), 0.22, 0.22, M_GOLD)

    # Adjacent Parish Center Hall (cx=8205.2, cz=-9673.8)
    lr_ph = LocalRot(fr, 8205.2, -9673.8, 107.1)
    p_min, p_max, p_avg = lr_ph.min_max_h(-8.0, 8.0, -5.0, 5.0)
    lr_ph.box(ab, -8.0, 8.0, -4.9, 4.9, p_min - 4.0, p_avg + 8.6, M_CREAM, M_RSLATE, 4.2)
    _add_gabled_roof(ab, lr_ph, 8.0, 4.9, p_avg + 8.6, 3.2, M_RSLATE, M_CREAM, 0.45)

    # --- Hero 2: KVG Tram 3/6/7 Terminus Ihringshaeuser Strasse (strictly outside live tracks & roads!) ---
    # Verified open spots: (8048.0, -9706.0) has road_d=8.4m, rail_d=8.9m, obb_d=16.4m! Open side & LED DFI face B 3!
    add_kvg_shelter(ab, fr, 8048.0, -9706.0, -28.0, dfi_key="kvg_dfi_tram367")
    add_kvg_shelter(ab, fr, 8044.0, -9652.0, 155.0, dfi_key="kvg_dfi_tram367")

    # --- Hero 3: Crisp Yellow German Bundesstrasse B 3 Highway Signage (strictly on sidewalk verge!) ---
    # Posts placed cleanly at outer side frame edges (+-2.36 m) so zero metal clips through either sign face!
    for sx, sz, sdeg in ((8052.0, -9744.0, -32.0), (8082.0, -9810.0, 148.0)):
        if min_road_dist(sx, sz, zone) < 1.8:
            continue
        lr_s = LocalRot(fr, sx, sz, sdeg)
        sy0 = terrain_h(sx, sz, zone)
        for po in (-2.38, 2.38):
            ab.add_cyl(lr_s.pt(po, 0.0, sy0 - 0.6), lr_s.pt(po, 0.0, sy0 + 4.88), 0.085, 0.085, 8, M_STEEL)
        add_sign_plate(ab, lr_s.pt(0.0, 0.0, sy0 + 3.65), -lr_s.ev, lr_s.ez, 4.6, 2.35, "b3_fuldatal_sign", M_ATLAS, M_STEEL, 0.10, double_sided=True)

    # --- Hero 4: Neighborhood Commercial Hub (REWE / Baeckerei / Sparkasse) & ~50 HVBG LoD2 Fasanenhof Blocks ---
    # Real REWE & retail OBBs directly NW across B 3: (7997.4, -9830.4) & (7949.3, -9792.9)
    heroes = [(8201.1, -9663.0, 16.0), (8205.2, -9673.8, 12.0)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, MASKS[stem], 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 95.0]
    candidates.sort(key=lambda o: o["lu"] * o["lv"], reverse=True)
    for o in candidates[:54]:
        sk = None
        if math.hypot(o["cx"] - 7997.4, o["cz"] + 9830.4) < 12.0:
            sk = "rewe_markt"
        elif math.hypot(o["cx"] - 7949.3, o["cz"] + 9792.9) < 12.0:
            sk = "sparkasse_apo"
        elif math.hypot(o["cx"] - 8027.9, o["cz"] + 9637.4) < 12.0 or math.hypot(o["cx"] - 8008.1, o["cz"] + 9600.8) < 12.0:
            sk = "fasan_baeckerei"
        add_town_or_fachwerk_house(ab, fr, o, rng, fachwerk_prob=0.08, shop_key=sk, max_floors=5)

    # Boulevard & Tram-loop greenery (strictly clear of B 3 lanes & rails!)
    _add_street_trees(ab, fr, [
        (8034, -9718, 10.5, 4.0, "dec"), (8066, -9726, 11.2, 4.2, "dec"),
        (8076, -9682, 10.8, 4.0, "dec"), (8018, -9648, 11.5, 4.2, "dec"),
        (8172, -9668, 13.0, 4.4, "dec"), (8182, -9646, 13.5, 3.6, "pine"),
        (8190, -9688, 12.0, 4.2, "dec"), (7982, -9756, 10.4, 3.8, "dec"),
    ], rng)

    return export_w17_glb(ab, mats, "Kassel_Fasanenhof_Ihringshausen", stem, jpeg_q=78)


def main():
    ensure_textures()
    r1 = build_vellmar_rathausplatz_ahnepark()
    r2 = build_kaufungen_stiftskirche_oberkaufungen()
    r3 = build_fasanenhof_ihringshausen()
    print("\n=== WAVE 17 EXPORT SUMMARY ===")
    for name, (tris, kb) in [
        ("vellmar_rathausplatz_ahnepark.glb", r1),
        ("kaufungen_stiftskirche_oberkaufungen.glb", r2),
        ("kassel_fasanenhof_ihringshausen.glb", r3),
    ]:
        print(f"  {name:42s}: {tris:6d} tris | {kb:7.1f} KB")


if __name__ == "__main__":
    main()
