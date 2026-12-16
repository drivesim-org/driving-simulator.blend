#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 26 Modular Hero Builder for DriveSim (Grimm's Fairy-Tale Route North):
  1. bad_karlshafen_baroque_harbor.glb   (1699 Huguenot White-Baroque Harbor, 1718 Rathaus, Drawbridge & Excursion Boat)
  2. trendelburg_rapunzel_castle.glb     (13th-c. Burg Trendelburg, 40m Rapunzelturm w/ Golden Braid, Church & Fachwerk)
  3. sababurg_sleeping_beauty_castle.glb (1334 Dornroeschenschloss Sababurg Twin Onion-Dome Towers, Ruins & Tierpark)

Strictly English/German identifiers, signage, and comments (ZERO Cyrillic).
Strictly baseline JPEG / PNG textures (0 WebP, 0 Draco, 0 SOF2).
ZERO baked stick-trees; ZERO static cars on roads; deep hill & cliff foundation skirts.
"""

import os
import sys
import json
import math
import random

from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave26_common import (
    ANCHORS, MASKS, OBBS_JSON, W26_ATLAS_UVS,
    ArchBuilder, LocalFrame, LocalRot, clear_scene,
    ensure_textures, make_w26_materials, export_w26_glb,
    terrain_h, add_sign_plate, add_recessed_window, add_baroque_or_fachwerk_house,
    M_REDSTONE, M_SABA_STONE, M_IVY_STONE, M_FACHWERK, M_WHITE_BAR, M_PALE_STONE, M_OCHRE,
    M_RCLAY, M_RSLATE, M_COPPER, M_COBBLE, M_CONC, M_ATLAS,
    M_WHITE, M_DARK, M_STEEL, M_GLASS, M_GOLD, M_WATER, M_WOOD, M_RED, M_BLUE,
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


def _add_hipped_roof(ab, lr, hu, hv, eave_y, ridge_h, mat_roof, hip_inset=3.2, overhang=0.48, uc=0.0, vc=0.0):
    u0, u1 = uc - hu - overhang, uc + hu + overhang
    v0, v1 = vc - hv - overhang, vc + hv + overhang
    ri = max(0.35, (hu + overhang) - hip_inset)
    n0, n1 = lr.pt(u0, v0, eave_y - 0.14), lr.pt(u1, v0, eave_y - 0.14)
    s0, s1 = lr.pt(u0, v1, eave_y - 0.14), lr.pt(u1, v1, eave_y - 0.14)
    r0, r1 = lr.pt(uc - ri, vc, eave_y + ridge_h), lr.pt(uc + ri, vc, eave_y + ridge_h)
    uv_l = max(1.0, (u1 - u0) / 3.2)
    ab.add_quad(n1, n0, r0, r1, [(0, 0), (uv_l, 0), (uv_l, 2.8), (0, 2.8)], mat_roof)
    ab.add_quad(s0, s1, r1, r0, [(0, 0), (uv_l, 0), (uv_l, 2.8), (0, 2.8)], mat_roof)
    ab.add_tri(n0, s0, r0, [(0, 0), (2.5, 0), (1.25, 2.5)], mat_roof)
    ab.add_tri(s1, n1, r1, [(0, 0), (2.5, 0), (1.25, 2.5)], mat_roof)


def _add_gabled_roof(ab, lr, hu, hv, eave_y, ridge_h, mat_roof, mat_gable, overhang=0.46, uc=0.0, vc=0.0):
    u0, u1 = uc - hu - overhang, uc + hu + overhang
    v0, v1 = vc - hv - overhang, vc + hv + overhang
    n0, n1 = lr.pt(u0, v0, eave_y - 0.14), lr.pt(u1, v0, eave_y - 0.14)
    s0, s1 = lr.pt(u0, v1, eave_y - 0.14), lr.pt(u1, v1, eave_y - 0.14)
    r0, r1 = lr.pt(u0, vc, eave_y + ridge_h), lr.pt(u1, vc, eave_y + ridge_h)
    uv_l = max(1.0, (u1 - u0) / 3.2)
    ab.add_quad(n1, n0, r0, r1, [(0, 0), (uv_l, 0), (uv_l, 2.5), (0, 2.5)], mat_roof)
    ab.add_quad(s0, s1, r1, r0, [(0, 0), (uv_l, 0), (uv_l, 2.5), (0, 2.5)], mat_roof)
    ab.add_tri(lr.pt(uc - hu, vc - hv, eave_y), lr.pt(uc - hu, vc + hv, eave_y), lr.pt(uc - hu, vc, eave_y + ridge_h), [(0, 0), (2, 0), (1, 1)], mat_gable)
    ab.add_tri(lr.pt(uc + hu, vc + hv, eave_y), lr.pt(uc + hu, vc - hv, eave_y), lr.pt(uc + hu, vc, eave_y + ridge_h), [(0, 0), (2, 0), (1, 1)], mat_gable)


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


# ============================================================================
# 1. BAD KARLSHAFEN WHITE-BAROQUE HARBOR & 1718 RATHAUS (04_wiki_karlshafen_1!)
# ============================================================================
def build_bad_karlshafen_baroque_harbor():
    stem = "bad_karlshafen_baroque_harbor"
    zone = "karlshafen"
    clear_scene()
    mats = make_w26_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1699)

    # --- Hero 1: Iconic Rectangular + Semicircular Stone Hafenbecken (Baroque Canal Harbor Basin) ---
    # Exact .fsb water depression center: (3278.0, -43330.0, deg=35.0), water y=100.15 m, stone quay deck y=101.25 m!
    lr_hb = LocalRot(fr, 3278.0, -43330.0, 35.0)
    YW = 100.15
    YQ = 101.28
    # Calm emerald-green harbor basin water surface (u=-48..+44, v=-19.5..+19.5) + semicircular SE end!
    lr_hb.box(ab, -48.0, 40.0, -19.5, 19.5, YW - 1.5, YW, M_WATER, M_WATER, 8.0)
    ab.add_textured_cyl(lr_hb.pt(40.0, 0.0, YW - 1.5), lr_hb.pt(40.0, 0.0, YW), 19.5, 19.5, 16, M_WATER, M_WATER, 6.0)
    # Stone quay walls & cobblestone harbor promenade coping around all sides (strictly clear of outer roads!)
    lr_hb.box(ab, -50.0, 42.0, -24.5, -19.5, YW - 2.2, YQ, M_REDSTONE, M_COBBLE, 4.0)
    lr_hb.box(ab, -50.0, 42.0, 19.5, 24.5, YW - 2.2, YQ, M_REDSTONE, M_COBBLE, 4.0)
    lr_hb.box(ab, -53.5, -48.0, -24.5, 24.5, YW - 2.2, YQ, M_REDSTONE, M_COBBLE, 4.0)
    # Curved SE semicircular stone quay promenade ring
    for k in range(12):
        a0 = -math.pi * 0.5 + math.pi * k / 12.0
        a1 = -math.pi * 0.5 + math.pi * (k + 1) / 12.0
        u_in0, v_in0 = 40.0 + math.cos(a0) * 19.5, math.sin(a0) * 19.5
        u_in1, v_in1 = 40.0 + math.cos(a1) * 19.5, math.sin(a1) * 19.5
        u_ot0, v_ot0 = 40.0 + math.cos(a0) * 24.5, math.sin(a0) * 24.5
        u_ot1, v_ot1 = 40.0 + math.cos(a1) * 24.5, math.sin(a1) * 24.5
        ab.add_quad(lr_hb.pt(u_in0, v_in0, YQ), lr_hb.pt(u_in1, v_in1, YQ),
                    lr_hb.pt(u_ot1, v_ot1, YQ), lr_hb.pt(u_ot0, v_ot0, YQ), [(0, 0), (1.5, 0), (1.5, 1.5), (0, 1.5)], M_COBBLE)
        ab.add_quad(lr_hb.pt(u_in1, v_in1, YW - 1.5), lr_hb.pt(u_in0, v_in0, YW - 1.5),
                    lr_hb.pt(u_in0, v_in0, YQ), lr_hb.pt(u_in1, v_in1, YQ), [(0, 0), (1.5, 0), (1.5, 0.8), (0, 0.8)], M_REDSTONE)
    # Iron harbor promenade railings along NE & SW stone quays
    for side_v in (-19.7, 19.7):
        lr_hb.box(ab, -46.0, 38.0, side_v - 0.05, side_v + 0.05, YQ + 0.92, YQ + 1.02, M_DARK, M_DARK, 2.0)
        for pu in range(-44, 39, 6):
            ab.add_cyl(lr_hb.pt(pu, side_v, YQ), lr_hb.pt(pu, side_v, YQ + 1.05), 0.045, 0.045, 6, M_DARK)

    # Historic Canal Lock & Timber Drawbridge at NW Harbor Entrance (u=-50, 04_wiki_karlshafen_1 right!)
    lr_hb.box(ab, -52.5, -47.5, -6.5, 6.5, YQ - 0.1, YQ + 0.35, M_WOOD, M_WOOD, 2.5)
    for bv in (-6.6, 6.6):
        ab.add_cyl(lr_hb.pt(-50.0, bv, YQ), lr_hb.pt(-50.0, bv, YQ + 4.8), 0.18, 0.16, 6, M_WHITE)
    ab.add_beam(lr_hb.pt(-50.0, -6.6, YQ + 4.6), lr_hb.pt(-50.0, 6.6, YQ + 4.6), 0.24, 0.24, M_WHITE)

    # Moored White Weser River Excursion Boat (MS HESSEN · BAD KARLSHAFEN) cleanly moored along NE quay!
    lr_bt = LocalRot(fr, *lr_hb.wxz(-4.0, -13.2), 35.0)
    lr_bt.box(ab, -12.5, 11.5, -2.8, 2.8, YW - 0.4, YW + 1.15, M_WHITE, M_WOOD, 3.0)
    # Pointed sleek bow (+u)
    ab.add_tri(lr_bt.pt(11.5, -2.8, YW + 1.15), lr_bt.pt(11.5, 2.8, YW + 1.15), lr_bt.pt(15.2, 0.0, YW + 1.25), [(0, 0), (1, 0), (0.5, 1)], M_WOOD)
    ab.add_quad(lr_bt.pt(11.5, -2.8, YW - 0.4), lr_bt.pt(15.2, 0.0, YW - 0.2), lr_bt.pt(15.2, 0.0, YW + 1.25), lr_bt.pt(11.5, -2.8, YW + 1.15), [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE)
    ab.add_quad(lr_bt.pt(15.2, 0.0, YW - 0.2), lr_bt.pt(11.5, 2.8, YW - 0.4), lr_bt.pt(11.5, 2.8, YW + 1.15), lr_bt.pt(15.2, 0.0, YW + 1.25), [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE)
    # Navy rub-rail + panoramic glazed passenger cabin + upper sun deck & mast
    lr_bt.box(ab, -12.6, 11.6, -2.92, 2.92, YW + 0.68, YW + 0.96, M_BLUE, M_BLUE, 2.0)
    lr_bt.box(ab, -9.8, 8.6, -2.35, 2.35, YW + 1.15, YW + 3.25, M_GLASS, M_WHITE, 3.0)
    lr_bt.box(ab, -10.0, 9.0, -2.45, 2.45, YW + 3.18, YW + 3.50, M_WHITE, M_WHITE, 3.0)
    lr_bt.box(ab, -6.5, 4.5, -1.75, 1.75, YW + 3.50, YW + 4.45, M_WHITE, M_BLUE, 2.5)
    ab.add_cyl(lr_bt.pt(4.0, 0.0, YW + 4.4), lr_bt.pt(4.0, 0.0, YW + 7.2), 0.08, 0.04, 6, M_WHITE)
    add_sign_plate(ab, lr_bt.pt(0.0, 2.96, YW + 0.60), lr_bt.ev, lr_bt.ez, 7.6, 0.72, "weser_boat_name", M_ATLAS, M_WHITE, 0.04)
    add_sign_plate(ab, lr_bt.pt(0.0, -2.96, YW + 0.60), -lr_bt.ev, lr_bt.ez, 7.6, 0.72, "weser_boat_name", M_ATLAS, M_WHITE, 0.04)

    # --- Hero 2: Monumental 1718 White-Baroque Rathaus Bad Karlshafen (cx=3239.6, cz=-43288.9, deg=35.0!) ---
    # Exact match to 04_wiki_karlshafen_rathaus_1.jpg: pure white plaster, 9 tall dark-recessed stone ground arcades
    # facing NE (-v, straight across Hafenbecken!), rounded central Baroque pediment w/ oculus, red flowerboxes,
    # steep warm terracotta-clay hipped roof + slender dark-slate clock Dachreiter & copper cupola (+22.8 m)!
    lr_rat = LocalRot(fr, 3239.6, -43288.9, 35.0)
    hu, hv = 15.2, 8.6
    ry_min, ry_max, ry_avg = lr_rat.min_max_h(-hu, hu, -hv, hv)
    yb = ry_avg + 0.25
    y_f1 = yb + 4.55
    y_ev = yb + 9.25

    lr_rat.box(ab, -hu - 0.15, hu + 0.15, -hv - 0.15, hv + 0.15, ry_min - 4.0, yb + 0.45, M_PALE_STONE, M_CONC, 4.0)
    lr_rat.box(ab, -hu, hu, -hv, hv, yb + 0.4, y_ev, M_WHITE_BAR, M_RCLAY, 4.6)
    # Pale-sandstone horizontal Baroque belt course & projecting eaves cornice
    lr_rat.box(ab, -hu - 0.22, hu + 0.22, -hv - 0.22, hv + 0.22, y_f1 - 0.18, y_f1 + 0.22, M_PALE_STONE, M_PALE_STONE, 3.5)
    lr_rat.box(ab, -hu - 0.30, hu + 0.30, -hv - 0.30, hv + 0.30, y_ev - 0.24, y_ev + 0.28, M_PALE_STONE, M_PALE_STONE, 3.5)
    # Central projecting 3-bay Baroque Avant-Corps & Rounded Pediment w/ Oculus facing Harbor (-v)!
    lr_rat.box(ab, -5.6, 5.6, -hv - 0.42, -hv + 0.2, yb + 0.4, y_ev + 0.25, M_WHITE_BAR, M_PALE_STONE, 4.0)
    for pu in (-5.55, -1.9, 1.9, 5.55):
        lr_rat.box(ab, pu - 0.24, pu + 0.24, -hv - 0.56, -hv - 0.36, yb + 0.4, y_ev + 0.3, M_PALE_STONE, M_PALE_STONE, 2.5)
    # Curved Baroque lunette pediment above the 3 central bays (04_wiki_karlshafen_rathaus_1.jpg!)
    ped_segs = 10
    for k in range(ped_segs):
        a0 = math.pi * k / ped_segs
        a1 = math.pi * (k + 1) / ped_segs
        u0_p, z0_p = -math.cos(a0) * 5.6, y_ev + 0.25 + math.sin(a0) * 2.45
        u1_p, z1_p = -math.cos(a1) * 5.6, y_ev + 0.25 + math.sin(a1) * 2.45
        ab.add_tri(lr_rat.pt(0.0, -hv - 0.44, y_ev + 0.25), lr_rat.pt(u1_p, -hv - 0.44, z1_p), lr_rat.pt(u0_p, -hv - 0.44, z0_p),
                   [(0.5, 0), (1, 1), (0, 1)], M_WHITE_BAR)
        ab.add_beam(lr_rat.pt(u0_p, -hv - 0.48, z0_p), lr_rat.pt(u1_p, -hv - 0.48, z1_p), 0.28, 0.28, M_PALE_STONE)
    # 9 Ground-floor dark-recessed stone arcade openings + 9 upper white-framed windows w/ red geranium flowerboxes!
    for k in range(9):
        uk = -12.8 + k * 3.2
        is_c = (3 <= k <= 5)
        wc_n = -(hv + (0.42 if is_c else 0.0))
        add_recessed_window(ab, lr_rat, "N", uk, yb + 0.45, y_f1 - 0.45, 2.05, wc_n, M_PALE_STONE, M_DARK, M_PALE_STONE, 0.34, proud_box=True)
        add_recessed_window(ab, lr_rat, "N", uk, y_f1 + 0.85, y_ev - 0.72, 1.48, wc_n, M_WHITE, M_GLASS, M_PALE_STONE, 0.22, proud_box=True)
        add_recessed_window(ab, lr_rat, "S", uk, y_f1 + 0.85, y_ev - 0.72, 1.48, hv, M_WHITE, M_GLASS, M_PALE_STONE, 0.22, proud_box=True)
        lr_rat.box(ab, uk - 0.78, uk + 0.78, wc_n - 0.36, wc_n - 0.06, y_f1 + 0.62, y_f1 + 0.94, M_RED, M_RED, 1.0)

    # Steep Warm Terracotta-Clay Hipped Roof + Octagonal Dark-Slate Clock Dachreiter & Copper Cupola (+22.8 m!)
    _add_hipped_roof(ab, lr_rat, hu, hv, y_ev, 6.6, M_RCLAY, hip_inset=5.2, overhang=0.52)
    tc_k = lr_rat.pt(0.0, -1.8, y_ev + 5.8)
    ab.add_textured_cyl(tc_k, tc_k + Vector((0, 0, 4.4)), 1.65, 1.55, 8, M_RSLATE, M_COPPER, 2.2)
    ab.add_lathe(tc_k + Vector((0, 0, 4.35)), [(1.72, 0.0), (1.82, 0.65), (1.15, 1.55), (0.95, 2.65), (1.10, 3.15), (0.06, 4.35)], 10, M_COPPER, 2.0)
    ab.add_beam(tc_k + Vector((0, 0, 8.6)), tc_k + Vector((0, 0, 10.2)), 0.10, 0.10, M_GOLD)
    add_sign_plate(ab, lr_rat.pt(0.0, -3.45, y_ev + 7.6), -lr_rat.ev, lr_rat.ez, 1.45, 1.45, "clock_gold", M_ATLAS, M_DARK, 0.06)
    # Crisp RATHAUS BAD KARLSHAFEN ANNO 1718 plaque + Landgrafen Crest!
    add_sign_plate(ab, lr_rat.pt(0.0, -hv - 0.54, y_f1 + 0.06), -lr_rat.ev, lr_rat.ez, 6.6, 1.15, "rathaus_karlshafen", M_ATLAS, M_DARK, 0.08)
    add_sign_plate(ab, lr_rat.pt(0.0, -hv - 0.50, y_ev + 1.35), -lr_rat.ev, lr_rat.ez, 1.45, 1.45, "hessen_crest", M_ATLAS, M_DARK, 0.06)

    # --- Hero 3: Ev. Stephanuskirche Baroque Tower (3359.3, -43291.6, h=32.1 m) ---
    lr_sk = LocalRot(fr, 3359.3, -43291.6, 35.0)
    sy_min, sy_max, sy_avg = lr_sk.min_max_h(-5.0, 5.0, -5.0, 5.0)
    sb = sy_avg + 0.3
    lr_sk.box(ab, -3.4, 3.4, -3.4, 3.4, sy_min - 4.0, sb + 19.5, M_WHITE_BAR, M_RSLATE, 4.0)
    ab.add_lathe(lr_sk.pt(0.0, 0.0, sb + 19.4), [(3.6, 0.0), (3.85, 1.8), (2.4, 4.2), (1.35, 6.2), (1.45, 8.6), (0.45, 11.4), (0.06, 13.0)], 10, M_RSLATE, 2.5)
    add_sign_plate(ab, lr_sk.pt(0.0, -3.55, sb + 17.2), -lr_sk.ev, lr_sk.ez, 1.85, 1.85, "clock_gold", M_ATLAS, M_DARK, 0.07)

    # --- Hero 4: Symmetrical White-Baroque Huguenot Ensemble (46 real HVBG LoD2 Pure-White Townhouses!) ---
    heroes = [(3239.6, -43288.9, 17.5), (3278.0, -43330.0, 26.0), (3359.3, -43291.6, 9.0)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, MASKS[stem], 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 90.0]
    candidates.sort(key=lambda o: o["lu"] * o["lv"], reverse=True)
    for o in candidates[:46]:
        sk = None
        if math.hypot(o["cx"] - 3311.4, o["cz"] + 43381.3) < 12.0:
            sk = "hugenotten_museum"
        elif math.hypot(o["cx"] - 3332.8, o["cz"] + 43411.6) < 12.0 or math.hypot(o["cx"] - 3341.1, o["cz"] + 43359.8) < 12.0:
            sk = "hafen_cafe_sign"
        add_baroque_or_fachwerk_house(ab, fr, o, rng, mode="baroque", shop_key=sk, max_floors=4, skirt=4.5)

    return export_w26_glb(ab, mats, "Bad_Karlshafen_Baroque_Harbor", stem, jpeg_q=76)


# ============================================================================
# 2. TRENDELBURG 13TH-C. RAPUNZEL CASTLE & DIEMEL FACHWERK TOWN
# ============================================================================
def build_trendelburg_rapunzel_castle():
    stem = "trendelburg_rapunzel_castle"
    zone = "trendelburg"
    clear_scene()
    mats = make_w26_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1300)

    # --- Hero 1: Legendary 13th-c. Burg Trendelburg ("Rapunzel Castle") on Burgberg Cliff (y=161.5 m!) ---
    yc = 161.8
    # Fortified Weser red-sandstone outer bastion & cliff retaining plateau (-14 m sheer cliff skirt!)
    lr_bg = LocalRot(fr, 1345.0, -35742.0, 5.0)
    lr_bg.box(ab, -26.0, 44.0, -30.0, 34.0, yc - 16.0, yc, M_REDSTONE, M_COBBLE, 4.6)
    lr_bg.box(ab, -26.0, 44.0, -30.0, -28.6, yc - 1.0, yc + 2.6, M_REDSTONE, M_CONC, 3.8)
    lr_bg.box(ab, -26.0, 44.0, 32.6, 34.0, yc - 1.0, yc + 2.6, M_REDSTONE, M_CONC, 3.8)
    lr_bg.box(ab, -26.0, -24.6, -30.0, 34.0, yc - 1.0, yc + 2.6, M_REDSTONE, M_CONC, 3.8)

    # 1A. Iconic 40 m Round Weser Red-Sandstone Rapunzelturm Keep (1333.0, -35732.9, 05_wiki_trendelburg_2.jpg!)
    kt_x, kt_z = 1333.0, -35732.9
    ab.add_textured_cyl(fr.pt(kt_x, kt_z, yc - 14.0), fr.pt(kt_x, kt_z, yc + 32.2), 6.0, 5.8, 16, M_REDSTONE, M_CONC, 4.4)
    # Projecting corbelled stone machicolation bay (Erker) facing WSW toward town & camera (05_wiki_trendelburg_2!)
    lr_kt = LocalRot(fr, kt_x, kt_z, -20.0)
    lr_kt.box(ab, -7.2, -5.5, -1.6, 1.6, yc + 23.5, yc + 27.6, M_REDSTONE, M_RSLATE, 3.0)
    lr_kt.box(ab, -7.4, -5.6, -1.8, 1.8, yc + 22.8, yc + 23.6, M_PALE_STONE, M_PALE_STONE, 2.5)
    # Recessed dark upper Rapunzel tower window inside the corbelled bay!
    add_recessed_window(ab, lr_kt, "W", 0.0, yc + 24.4, yc + 26.8, 1.35, -7.2, M_PALE_STONE, M_DARK, M_PALE_STONE, 0.24, proud_box=True)
    # SHIMMERING GOLDEN RAPUNZEL BRAID cascading 22 m straight down from the upper Rapunzelturm window!!
    for seg_k in range(18):
        y0_b = yc + 24.6 - seg_k * 1.18
        y1_b = y0_b - 1.24
        sway0 = math.sin(seg_k * 0.9) * 0.22
        sway1 = math.sin((seg_k + 1) * 0.9) * 0.22
        ab.add_textured_cyl(lr_kt.pt(-7.35 + (seg_k % 2) * 0.06, sway0, y0_b),
                            lr_kt.pt(-7.35 + ((seg_k + 1) % 2) * 0.06, sway1, y1_b),
                            0.38 if seg_k < 15 else 0.22, 0.34 if seg_k < 15 else 0.08, 6, M_GOLD, M_GOLD, 1.5)
    # Open 12-pillar circular viewing gallery crowning the Rapunzelturm beneath broad octagonal slate umbrella roof!
    for pi in range(12):
        ang = 2.0 * math.pi * pi / 12.0
        pp = fr.pt(kt_x + math.cos(ang) * 5.55, kt_z + math.sin(ang) * 5.55, yc + 32.0)
        ab.add_cyl(pp, pp + Vector((0, 0, 3.2)), 0.16, 0.16, 6, M_WOOD)
    ab.add_textured_cyl(fr.pt(kt_x, kt_z, yc + 34.8), fr.pt(kt_x, kt_z, yc + 40.8), 6.65, 0.10, 12, M_RSLATE, M_RSLATE, 3.2)
    ab.add_beam(fr.pt(kt_x, kt_z, yc + 40.5), fr.pt(kt_x, kt_z, yc + 43.2), 0.15, 0.15, M_GOLD)

    # 1B. Stepped-Gable Medieval Palas Wing (1346.0, -35750.0, lu=26.5, lv=16.5) + Two Round Corner Turrets!
    lr_pl = LocalRot(fr, 1346.5, -35750.5, -85.0)
    pu, pv = 13.5, 8.6
    lr_pl.box(ab, -pu, pu, -pv, pv, yc - 14.0, yc + 13.8, M_REDSTONE, M_RSLATE, 4.4)
    _add_gabled_roof(ab, lr_pl, pu, pv, yc + 13.8, 8.2, M_RSLATE, M_REDSTONE, overhang=0.52)
    # Medieval stepped gable crow-steps on both gable ends!
    for end_u in (-pu - 0.15, pu - 0.55):
        for st_i, (sv, sh0, sh1) in enumerate([(7.2, 13.8, 16.0), (5.0, 16.0, 18.2), (2.8, 18.2, 20.4), (1.1, 20.4, 22.4)]):
            lr_pl.box(ab, end_u, end_u + 0.70, -sv, sv, yc + sh0, yc + sh1, M_REDSTONE, M_CONC, 3.0)
    for fl in range(3):
        wz0 = yc + 2.2 + fl * 3.8
        for uk in (-9.6, -4.8, 0.0, 4.8, 9.6):
            add_recessed_window(ab, lr_pl, "S", uk, wz0, wz0 + 2.0, 1.55, pv, M_WHITE, M_GLASS, M_PALE_STONE, 0.24, proud_box=True)
            add_recessed_window(ab, lr_pl, "N", uk, wz0, wz0 + 2.0, 1.55, -pv, M_WHITE, M_GLASS, M_PALE_STONE, 0.24, proud_box=True)
    # Two Round Corner Turrets ((1333.0, -35769.4) & (1352.5, -35707.8), h=20.5 m)
    for tx, tz in ((1333.0, -35769.4), (1352.5, -35707.8)):
        ab.add_textured_cyl(fr.pt(tx, tz, yc - 14.0), fr.pt(tx, tz, yc + 14.5), 4.35, 4.2, 12, M_REDSTONE, M_RSLATE, 4.0)
        ab.add_textured_cyl(fr.pt(tx, tz, yc + 14.4), fr.pt(tx, tz, yc + 22.8), 4.7, 0.06, 12, M_RSLATE, M_RSLATE, 2.8)
    # Arched Gatehouse & Dry-Moat Stone Bridge (1382, -35743) + BURG TRENDELBURG RAPUNZELTURM plaque + 3 flags!
    lr_gh = LocalRot(fr, 1384.0, -35743.4, 5.0)
    lr_gh.box(ab, -4.8, 4.8, -5.2, 5.2, yc - 12.0, yc + 12.5, M_REDSTONE, M_RSLATE, 4.0)
    _add_hipped_roof(ab, lr_gh, 4.8, 5.2, yc + 12.5, 4.8, M_RSLATE, hip_inset=2.2, overhang=0.45)
    add_sign_plate(ab, lr_bg.pt(-24.8, 8.0, yc + 4.2), -lr_bg.eu, lr_bg.ez, 7.6, 1.65, "burg_trendelburg", M_ATLAS, M_DARK, 0.10)
    _add_flagpole(ab, fr, 1323.0, -35724.0, 9.5, [M_DARK, M_RED, M_GOLD])
    _add_flagpole(ab, fr, 1321.0, -35728.0, 9.5, [M_RED, M_WHITE])
    _add_flagpole(ab, fr, 1319.0, -35732.0, 9.5, [M_BLUE, M_WHITE])

    # --- Hero 2: Historic Gothic Ev. Kirche Trendelburg (1167.4, -35714.3, h=30.9 m) ---
    lr_tk = LocalRot(fr, 1161.8, -35706.3, -2.9)
    ty_min, ty_max, ty_avg = lr_tk.min_max_h(-15.0, 15.0, -7.0, 7.0)
    tb = ty_avg + 0.35
    lr_tk.box(ab, 4.5, 11.2, -3.5, 3.5, ty_min - 5.0, tb + 18.8, M_REDSTONE, M_RSLATE, 4.0)
    ab.add_textured_cyl(lr_tk.pt(7.85, 0.0, tb + 18.7), lr_tk.pt(7.85, 0.0, tb + 31.2), 3.45, 0.05, 8, M_RSLATE, M_RSLATE, 2.8)
    add_sign_plate(ab, lr_tk.pt(7.85, 3.65, tb + 16.4), lr_tk.ev, lr_tk.ez, 1.85, 1.85, "clock_gold", M_ATLAS, M_DARK, 0.07)
    lr_tk.box(ab, -14.5, 4.5, -5.6, 5.6, ty_min - 5.0, tb + 9.8, M_REDSTONE, M_RSLATE, 4.2)
    _add_gabled_roof(ab, lr_tk, 9.5, 5.6, tb + 9.8, 5.6, M_RSLATE, M_REDSTONE, 0.45, uc=-5.0, vc=0.0)

    # --- Hero 3: Rathaus Trendelburg & ~38 Real HVBG LoD2 Diemel Fachwerk Old-Town Houses ---
    heroes = [(1345.0, -35742.0, 42.0), (1384.0, -35743.4, 14.0), (1161.8, -35706.3, 18.0)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, MASKS[stem], 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 70.0]
    candidates.sort(key=lambda o: o["lu"] * o["lv"], reverse=True)
    for idx_o, o in enumerate(candidates[:38]):
        sk = "rathaus_trendelburg" if idx_o == 0 else None
        add_baroque_or_fachwerk_house(ab, fr, o, rng, mode="fachwerk", shop_key=sk, max_floors=3, skirt=6.5)

    return export_w26_glb(ab, mats, "Trendelburg_Rapunzel_Castle", stem, jpeg_q=76)


# ============================================================================
# 3. SABABURG 1334 SLEEPING BEAUTY CASTLE (DORNROESCHENSCHLOSS) & TIERPARK
# ============================================================================
def build_sababurg_sleeping_beauty_castle():
    stem = "sababurg_sleeping_beauty_castle"
    zone = "sababurg"
    clear_scene()
    mats = make_w26_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1334)

    # --- Hero 1: 1334 Dornroeschenschloss Sababurg on Reinhardswald Hilltop (y=338 m!) ---
    ys = 338.2
    # Polygonal volcanic hilltop outer stone ring bastion & promenade terrace (-14 m hill skirts!)
    lr_sb = LocalRot(fr, 9264.0, -32436.0, -48.8)
    ab.add_textured_cyl(fr.pt(9264.0, -32436.0, ys - 14.0), fr.pt(9264.0, -32436.0, ys), 44.0, 42.5, 10, M_IVY_STONE, M_COBBLE, 5.0)
    # Ivy-clad outer curtain wall ring around the sleeping-beauty hill terrace (crisp UV-scaled masonry boxes + stone coping)!
    ring_r = 41.8
    for k in range(10):
        a0 = 2.0 * math.pi * k / 10.0
        a1 = 2.0 * math.pi * (k + 1) / 10.0
        if k == 4:
            continue  # Main western arched castle entrance gap!
        wx0, wz0 = 9264.0 + math.cos(a0) * ring_r, -32436.0 + math.sin(a0) * ring_r
        wx1, wz1 = 9264.0 + math.cos(a1) * ring_r, -32436.0 + math.sin(a1) * ring_r
        mx, mz = 0.5 * (wx0 + wx1), 0.5 * (wz0 + wz1)
        dx, dz = wx1 - wx0, wz1 - wz0
        hl = 0.5 * math.hypot(dx, dz) + 0.55
        lr_w = LocalRot(fr, mx, mz, math.degrees(math.atan2(dz, dx)))
        lr_w.box(ab, -hl, hl, -0.75, 0.75, ys - 1.2, ys + 3.0, M_IVY_STONE, M_PALE_STONE, 4.2)
        lr_w.box(ab, -hl - 0.05, hl + 0.05, -0.88, 0.88, ys + 2.95, ys + 3.30, M_PALE_STONE, M_PALE_STONE, 3.0)

    # 1A. TWIN MASSIVE ROUND SANDSTONE CORNER TOWERS CROWNED BY BAROQUE ONION DOMES (Welsche Hauben!)
    # Exact HVBG LoD2 coordinates: NE Tower (9274.7, -32449.8, r=5.7m, h=28.5m) & SW Tower (9252.6, -32425.2, r=5.4m, h=27.0m)!
    for tx, tz, rad, shaft_h in [
        (9274.7, -32449.8, 5.75, 16.5),
        (9252.6, -32425.2, 5.45, 15.2),
    ]:
        ab.add_textured_cyl(fr.pt(tx, tz, ys - 14.0), fr.pt(tx, tz, ys + shaft_h), rad, rad - 0.15, 16, M_SABA_STONE, M_CONC, 4.4)
        ab.add_textured_cyl(fr.pt(tx, tz, ys + shaft_h - 0.4), fr.pt(tx, tz, ys + shaft_h + 0.35), rad + 0.25, rad + 0.25, 16, M_PALE_STONE, M_PALE_STONE, 3.0)
        # Sculpted 3D Baroque Welsche Haube (Dark-Slate Lower Onion + Open Copper Lantern + Upper Onion Cupola + Golden Finial!)
        db = fr.pt(tx, tz, ys + shaft_h + 0.25)
        ab.add_lathe(db, [(rad + 0.1, 0.0), (rad + 0.35, 2.0), (rad * 0.86, 4.2), (rad * 0.48, 6.0), (rad * 0.32, 7.0)], 16, M_RSLATE, 3.0)
        ab.add_textured_cyl(db + Vector((0, 0, 6.9)), db + Vector((0, 0, 9.6)), rad * 0.30, rad * 0.28, 8, M_GLASS, M_COPPER, 2.0)
        for ci in range(8):
            ang = 2.0 * math.pi * ci / 8.0
            cp_b = db + Vector((math.cos(ang) * (rad * 0.34), math.sin(ang) * (rad * 0.34), 6.9))
            ab.add_cyl(cp_b, cp_b + Vector((0, 0, 2.75)), 0.11, 0.11, 6, M_COPPER)
        ab.add_lathe(db + Vector((0, 0, 9.55)), [(rad * 0.36, 0.0), (rad * 0.40, 1.0), (rad * 0.22, 2.3), (0.06, 3.9)], 12, M_COPPER, 2.0)
        ab.add_beam(db + Vector((0, 0, 13.3)), db + Vector((0, 0, 15.6)), 0.13, 0.13, M_GOLD)
        # Recessed tower windows on outward faces
        lr_tw = LocalRot(fr, tx, tz, -48.8)
        for s_lbl, wc in (("W", -(rad - 0.1)), ("N", -(rad - 0.1)), ("S", rad - 0.1)):
            add_recessed_window(ab, lr_tw, s_lbl, 0.0, ys + shaft_h - 5.2, ys + shaft_h - 2.2, 1.55, wc, M_WHITE, M_GLASS, M_PALE_STONE, 0.24, proud_box=True)

    # 1B. Connecting 29.1 m x 17.8 m Renaissance Palas & Romantic Sleeping-Beauty Ruin Courtyard (9270.1, -32431.6)
    lr_pl = LocalRot(fr, 9270.1, -32431.6, -48.8)
    # Restored Sleeping-Beauty Renaissance Palas (front half facing twin towers & arrival road!)
    lr_pl.box(ab, -14.8, 14.8, -8.8, 1.2, ys - 12.0, ys + 12.2, M_OCHRE, M_RSLATE, 4.5)
    lr_pl.box(ab, -15.0, 15.0, -9.0, 1.4, ys - 12.0, ys + 3.2, M_SABA_STONE, M_CONC, 4.4)
    _add_gabled_roof(ab, lr_pl, 14.8, 5.0, ys + 12.2, 6.6, M_RSLATE, M_OCHRE, 0.50, uc=0.0, vc=-3.8)
    for fl, (wz0, wz1) in enumerate([(ys + 4.4, ys + 7.2), (ys + 8.4, ys + 11.2)]):
        for uk in (-10.4, -5.2, 0.0, 5.2, 10.4):
            add_recessed_window(ab, lr_pl, "N", uk, wz0, wz1, 1.65, -8.8, M_WHITE, M_GLASS, M_PALE_STONE, 0.24, proud_box=True)
            add_recessed_window(ab, lr_pl, "S", uk, wz0, wz1, 1.65, 1.2, M_WHITE, M_GLASS, M_PALE_STONE, 0.24, proud_box=True)
    # Romantic Ivy-Clad Open Medieval Ruin Walls on SE Courtyard Wing (v=+1.2..+10.5, 03_sat_sababurg_castle!)
    lr_pl.box(ab, -14.8, 14.8, 9.2, 10.6, ys - 10.0, ys + 9.4, M_IVY_STONE, M_SABA_STONE, 4.2)
    lr_pl.box(ab, -14.8, -13.4, 1.2, 10.6, ys - 10.0, ys + 10.2, M_IVY_STONE, M_SABA_STONE, 4.2)
    lr_pl.box(ab, 13.4, 14.8, 1.2, 10.6, ys - 10.0, ys + 10.2, M_IVY_STONE, M_SABA_STONE, 4.2)

    # 1C. Arched Medieval Entrance Gatehouse (9226.9, -32425.0) & DORNROESCHENSCHLOSS SABABURG ANNO 1334 Plaque!
    lr_gh = LocalRot(fr, 9227.2, -32425.0, -8.0)
    lr_gh.box(ab, -4.5, 4.5, -6.2, 6.2, ys - 12.0, ys + 10.8, M_SABA_STONE, M_RSLATE, 4.2)
    _add_hipped_roof(ab, lr_gh, 4.5, 6.2, ys + 10.8, 4.6, M_RSLATE, hip_inset=2.2, overhang=0.45)
    add_recessed_window(ab, lr_gh, "W", 0.0, ys + 0.2, ys + 4.6, 3.6, -4.5, M_PALE_STONE, M_DARK, M_CONC, 0.34, proud_box=True)
    add_sign_plate(ab, lr_gh.pt(-4.72, 0.0, ys + 6.4), -lr_gh.eu, lr_gh.ez, 7.2, 1.65, "dornroeschen_sababurg", M_ATLAS, M_DARK, 0.10)
    add_sign_plate(ab, lr_pl.pt(0.0, -9.05, ys + 3.6), -lr_pl.ev, lr_pl.ez, 7.6, 1.65, "dornroeschen_sababurg", M_ATLAS, M_DARK, 0.10)

    # --- Hero 2: Tierpark Sababurg Historic Timber Entrance Pavilion & Forestry Cottages (real HVBG OBBs!) ---
    heroes = [(9264.0, -32436.0, 44.0), (9227.2, -32425.0, 16.0)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, MASKS[stem], 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 60.0]
    candidates.sort(key=lambda o: o["lu"] * o["lv"], reverse=True)
    for idx_o, o in enumerate(candidates[:20]):
        sk = "tierpark_sababurg" if idx_o == 0 else None
        add_baroque_or_fachwerk_house(ab, fr, o, rng, mode="fachwerk", shop_key=sk, max_floors=2, skirt=6.5)

    return export_w26_glb(ab, mats, "Sababurg_Sleeping_Beauty_Castle", stem, jpeg_q=76)


def main():
    ensure_textures()
    r1 = build_bad_karlshafen_baroque_harbor()
    r2 = build_trendelburg_rapunzel_castle()
    r3 = build_sababurg_sleeping_beauty_castle()
    print("\n=== WAVE 26 EXPORT SUMMARY ===")
    for name, (tris, kb) in [
        ("bad_karlshafen_baroque_harbor.glb", r1),
        ("trendelburg_rapunzel_castle.glb", r2),
        ("sababurg_sleeping_beauty_castle.glb", r3),
    ]:
        print(f"  {name:42s}: {tris:6d} tris | {kb:7.1f} KB")


if __name__ == "__main__":
    main()
