#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 35 Architectural 3D Builder (Historic Schwalm-Eder & Diemelsee Crown Jewels):
  1. wabern_jagdschloss_baroque.glb    (1701-1712 Baroque 3-wing Jagdschloss Wabern, clock cupola & courtyard pavilions)
  2. wabern_bahnhof_junction.glb       (Main-Weser Bahnhof Wabern & 1880 Zuckerfabrik brick silos + 48m smokestack)
  3. treysa_totenkirche_marktplatz.glb (1230 Open Gothic Totenkirche Ruin & 34m Butzenturm, 1650 Rathaus Treysa w/ Eckerker & Schwalm Fachwerk)
  4. diemeltalsperre_diemelsee_dam.glb (1912-1923 194m x 42m Curved Stone Arch-Gravity Dam, 12 vaulted buttresses & Kraftwerk)

Zero baked stick-trees, zero static vehicles/trains, baseline JPEG/PNG only, 0 Draco/WebP/SOF2/Cyrillic.
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave35_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_CREAM, M_OCHRE, M_BUFF_ST, M_RED_ST, M_DIABASE, M_BRICK,
    M_FW_CRIM, M_FW_DARK, M_RSLATE, M_RTILE, M_CONC, M_COBBLE,
    M_WATER, M_FOAM, M_GLASS, M_DARK, M_GOLD, M_RED, M_ASPHALT, M_ATLAS,
    ArchBuilder, LocalFrame, LocalRot, clear_scene, terrain_h,
    make_w35_materials, add_recessed_window, add_sign_plate,
    add_gabled_roof, add_hipped_roof, add_fachwerk_house, export_w35_glb,
)

with open(OBBS_JSON, "r") as _of:
    ALL_OBBS = json.load(_of)


def _in_mask(o, mk, margin=2.0):
    return (mk["minX"] + margin <= o["cx"] <= mk["maxX"] - margin and
            mk["minZ"] + margin <= o["cz"] <= mk["maxZ"] - margin)


def _far_from_heroes(o, heroes):
    for hx, hz, hr in heroes:
        if math.hypot(o["cx"] - hx, o["cz"] - hz) < hr:
            return False
    return True


# ============================================================================
# 1. WABERN — BAROQUE JAGDSCHLOSS WABERN (1701-1712)
# ============================================================================
def build_wabern_jagdschloss_baroque():
    stem = "wabern_jagdschloss_baroque"
    zone = "wabern"
    clear_scene()
    mats = make_w35_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1701)
    mk = MASKS[stem]

    # 1A. 1701-1712 BAROQUE JAGDSCHLOSS WABERN CORPS DE LOGIS (1:1 from 04_wiki_wabern_schloss_1.jpg & satellite!)
    # Exact OBB: (-4075.3, 16490.0, lu=35.0, lv=20.4, deg=-83.0)
    lr = LocalRot(fr, -4075.3, 16490.0, -83.0)
    y_min, y_max, y_avg = lr.min_max_h(-18.0, 18.0, -11.0, 11.0)
    yb = y_avg + 0.1  # ~164.6 m
    hu, hv = 17.5, 9.8

    # Main 3-story cream-white Baroque Corps de Logis w/ buff-sandstone plinth, corner pilasters & belt courses
    lr.box(ab, -hu, hu, -hv, hv, y_min - 4.0, yb + 1.2, M_BUFF_ST, M_COBBLE, 4.0)
    lr.box(ab, -hu, hu, -hv, hv, yb + 1.15, yb + 12.6, M_CREAM, M_RSLATE, 4.5)
    for by in (yb + 4.8, yb + 8.9, yb + 12.3):
        lr.box(ab, -hu - 0.18, hu + 0.18, -hv - 0.18, hv + 0.18, by, by + 0.30, M_BUFF_ST, M_BUFF_ST, 3.0)
    for cu in (-hu - 0.15, hu - 0.65):
        for cv in (-hv - 0.15, hv - 0.65):
            lr.box(ab, cu, cu + 0.80, cv, cv + 0.80, yb + 1.1, yb + 12.6, M_BUFF_ST, M_BUFF_ST, 3.0)

    # Projecting 3-bay Baroque Central Pavilion (Mittelrisalit) on BOTH East (Garden) & West (Courtyard) faces!
    for sv in (-1.0, 1.0):
        vc = sv * (hv + 0.85)
        lr.box(ab, -5.8, 5.8, sv * hv, sv * (hv + 1.65), yb + 1.1, yb + 13.0, M_CREAM, M_BUFF_ST, 4.0)
        # Buff-sandstone corner quoins framing Mittelrisalit
        for qu in (-5.95, 5.15):
            lr.box(ab, qu, qu + 0.80, sv * hv, sv * (hv + 1.72), yb + 1.1, yb + 13.0, M_BUFF_ST, M_BUFF_ST, 2.8)
        # Roof stone balustrade crowning Mittelrisalit + triangular pediment behind!
        lr.box(ab, -5.9, 5.9, sv * (hv + 1.45), sv * (hv + 1.75), yb + 13.0, yb + 14.3, M_BUFF_ST, M_BUFF_ST, 2.5)
        # Ground-floor 2-column portico & wrought-iron balcony above entrance!
        lr.box(ab, -2.5, 2.5, sv * (hv + 1.55), sv * (hv + 3.15), yb + 4.45, yb + 4.85, M_BUFF_ST, M_COBBLE, 2.5)
        for cu_p in (-2.0, 2.0):
            ab.add_cyl(lr.pt(cu_p, sv * (hv + 2.85), yb), lr.pt(cu_p, sv * (hv + 2.85), yb + 4.5), 0.28, 0.25, 10, M_BUFF_ST)
        lr.box(ab, -2.4, 2.4, sv * (hv + 3.0), sv * (hv + 3.12), yb + 4.85, yb + 5.75, M_DARK, M_DARK, 2.0)
        # 3 soaring tall arched ballroom windows in Mittelrisalit (2nd-3rd story, exact 04_wiki_wabern_schloss_1.jpg!)
        face_lbl = "S" if sv > 0 else "N"
        for uk in (-3.6, 0.0, 3.6):
            add_recessed_window(ab, lr, face_lbl, uk, yb + 5.3, yb + 10.6, 1.85, sv * (hv + 1.65), M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.26, fast=False)
            add_recessed_window(ab, lr, face_lbl, uk, yb + 1.4, yb + 4.1, 1.75, sv * (hv + 1.65), M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.24, fast=True)
        # 3 rows of rhythmic Baroque mullioned windows flanking the Mittelrisalit
        for uk in (-14.8, -11.4, -8.2, 8.2, 11.4, 14.8):
            for wz0, wh in ((yb + 1.6, 2.5), (yb + 5.6, 2.6), (yb + 9.6, 2.1)):
                add_recessed_window(ab, lr, face_lbl, uk, wz0, wz0 + wh, 1.55, sv * hv, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.20, fast=True)

    # Steep Dark-Slate Baroque Mansard Hipped Roof + 6 Gabled Dormers + Towering Central Clock & Bell Cupola (Dachreiter!)
    add_hipped_roof(ab, lr, hu, hv, yb + 12.6, 6.8, M_RSLATE, hip_inset=5.8, overhang=0.58)
    for du in (-13.6, -10.0, -6.6, 6.6, 10.0, 13.6):
        for sv in (-8.2, 8.2):
            lr.box(ab, du - 1.05, du + 1.05, sv - 1.15, sv + 1.15, yb + 12.6, yb + 15.2, M_BUFF_ST, M_RSLATE, 2.5)
            add_gabled_roof(ab, lr, 1.05, 1.15, yb + 15.2, 1.25, M_RSLATE, M_BUFF_ST, 0.2, uc=du, vc=sv)
            add_recessed_window(ab, lr, "S" if sv > 0 else "N", du, yb + 13.0, yb + 14.6, 1.15, sv + (1.15 if sv > 0 else -1.15), M_CREAM, M_GLASS, M_BUFF_ST, 0.14, fast=True)
    # Central Dark-Slate Clock & Bell Cupola Lantern (matching 04_wiki_wabern_schloss_1.jpg!)
    lr.box(ab, -2.1, 2.1, -2.1, 2.1, yb + 18.8, yb + 24.4, M_RSLATE, M_RSLATE, 2.8)
    add_sign_plate(ab, lr.pt(0.0,  2.22, yb + 20.6),  lr.ev, lr.ez, 2.2, 2.2, "clock_blue", M_ATLAS, M_DARK, 0.08)
    add_sign_plate(ab, lr.pt(0.0, -2.22, yb + 20.6), -lr.ev, lr.ez, 2.2, 2.2, "clock_blue", M_ATLAS, M_DARK, 0.08)
    ab.add_lathe(lr.pt(0.0, 0.0, yb + 24.3), [(2.45, 0.0), (2.2, 0.8), (1.35, 1.8), (0.08, 3.0)], 8, M_RSLATE, 2.4)
    ab.add_beam(lr.pt(0.0, 0.0, yb + 27.2), lr.pt(0.0, 0.0, yb + 29.8), 0.11, 0.11, M_GOLD)
    add_sign_plate(ab, lr.pt(0.0,  hv + 1.85, yb + 11.6),  lr.ev, lr.ez, 8.8, 1.45, "schloss_wabern", M_ATLAS, M_DARK, 0.09)
    add_sign_plate(ab, lr.pt(0.0, -hv - 1.85, yb + 11.6), -lr.ev, lr.ez, 8.8, 1.45, "schloss_wabern", M_ATLAS, M_DARK, 0.09)

    # 1B. Flanking North & South Baroque Courtyard Pavilions (exact satellite positions!) + Courtyard Cobblestone Forecourt
    for px, pz in ((-4084.0, 16455.0), (-4092.0, 16522.0)):
        lr_p = LocalRot(fr, px, pz, 7.0)
        py = terrain_h(px, pz, zone)
        lr_p.box(ab, -9.5, 9.5, -5.8, 5.8, py - 3.5, py + 7.2, M_CREAM, M_RSLATE, 4.2)
        add_hipped_roof(ab, lr_p, 9.5, 5.8, py + 7.2, 4.4, M_RSLATE, 2.8, 0.45)
        for uk in (-6.0, -2.0, 2.0, 6.0):
            add_recessed_window(ab, lr_p, "S", uk, py + 1.4, py + 3.4, 1.35, 5.8, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.18, fast=True)
            add_recessed_window(ab, lr_p, "S", uk, py + 4.4, py + 6.2, 1.35, 5.8, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.18, fast=True)
            add_recessed_window(ab, lr_p, "N", uk, py + 1.4, py + 3.4, 1.35, -5.8, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.18, fast=True)
            add_recessed_window(ab, lr_p, "N", uk, py + 4.4, py + 6.2, 1.35, -5.8, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.18, fast=True)
    # Formal Courtyard Forecourt & Low Garden Retaining Wall (east & west aprons strictly inside palace grounds!)
    lr.box(ab, -22.0, 22.0, -24.0, 20.0, yb - 1.5, yb + 0.08, M_COBBLE, M_COBBLE, 4.5)

    # 1C. Surrounding Schloss-Grounds Historic Outbuildings & Village Houses (~22 real HVBG OBBs)
    heroes = [(-4075.3, 16490.0, 28.0), (-4084.0, 16455.0, 14.0), (-4092.0, 16522.0, 14.0)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, mk, 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 60.0]
    candidates.sort(key=lambda o: o["lu"] * o["lv"], reverse=True)
    for o in candidates[:24]:
        add_fachwerk_house(ab, fr, o, rng, crimson_prob=0.25, max_floors=3, skirt=4.5)

    return export_w35_glb(ab, mats, "Wabern_Jagdschloss_Baroque", stem, jpeg_q=76)


# ============================================================================
# 2. WABERN — MAIN-WESER BAHNHOF WABERN & 1880 ZUCKERFABRIK WABERN
# ============================================================================
def build_wabern_bahnhof_junction():
    stem = "wabern_bahnhof_junction"
    zone = "wabern"
    clear_scene()
    mats = make_w35_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1880)
    mk = MASKS[stem]

    # 2A. HISTORIC BAHNHOF WABERN (-3109.2, 16688.0, 22.5x11.6 m, deg=172 deg, ZERO static trains!)
    lr_bf = LocalRot(fr, -3109.2, 16688.0, 172.0)
    by = terrain_h(-3109.2, 16688.0, zone)
    lr_bf.box(ab, -12.5, 12.5, -6.2, 6.2, by - 4.0, by + 2.4, M_BUFF_ST, M_CONC, 4.0)
    lr_bf.box(ab, -12.5, 12.5, -6.2, 6.2, by + 2.35, by + 10.6, M_BRICK, M_RSLATE, 4.2)
    add_hipped_roof(ab, lr_bf, 12.5, 6.2, by + 10.6, 5.2, M_RSLATE, 3.2, 0.50)
    # Central projecting station pediment pavilion + glazed entrance canopy
    lr_bf.box(ab, -4.5, 4.5, -6.8, 6.8, by + 2.35, by + 12.2, M_BRICK, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr_bf, 4.5, 6.8, by + 12.2, 3.2, M_RSLATE, M_BRICK, 0.35)
    lr_bf.box(ab, -11.0, 11.0, 6.2, 9.4, by + 3.8, by + 4.15, M_DARK, M_GLASS, 3.0)
    for uk in (-9.0, -5.0, 0.0, 5.0, 9.0):
        for wz0 in (by + 2.8, by + 6.6):
            add_recessed_window(ab, lr_bf, "S", uk, wz0, wz0 + 2.2, 1.65, 6.2, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.22, fast=True)
            add_recessed_window(ab, lr_bf, "N", uk, wz0, wz0 + 2.2, 1.65, -6.2, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.22, fast=True)
    add_sign_plate(ab, lr_bf.pt(0.0,  7.02, by + 10.4),  lr_bf.ev, lr_bf.ez, 8.6, 1.55, "bahnhof_wabern", M_ATLAS, M_DARK, 0.09)
    add_sign_plate(ab, lr_bf.pt(0.0, -7.02, by + 10.4), -lr_bf.ev, lr_bf.ez, 8.6, 1.55, "bahnhof_wabern", M_ATLAS, M_DARK, 0.09)
    # Crisp Concrete Station Platform Apron strictly along station building side (zero rail track overlap!)
    lr_bf.box(ab, -46.0, 46.0, 6.2, 10.8, by - 2.0, by + 0.92, M_CONC, M_COBBLE, 4.5)

    # 2B. ICONIC 1880 ZUCKERFABRIK WABERN BRICK MILL, TWIN SUGAR SILOS & 48M INDUSTRIAL SMOKESTACK (-3249.5, 16750.1)!
    lr_zf = LocalRot(fr, -3248.0, 16750.0, -177.2)
    zy = terrain_h(-3248.0, 16750.0, zone)
    # Main monumental 1880 red-brick industrial sugar-beet refinery hall (48m x 16m x 22m!)
    lr_zf.box(ab, -25.0, 25.0, -8.2, 8.2, zy - 4.0, zy + 20.5, M_BRICK, M_RSLATE, 4.6)
    add_gabled_roof(ab, lr_zf, 25.0, 8.2, zy + 20.5, 4.8, M_RSLATE, M_BRICK, 0.45)
    for uk in (-20.0, -13.5, -7.0, 0.0, 7.0, 13.5, 20.0):
        for wz0 in (zy + 3.5, zy + 9.5, zy + 15.0):
            add_recessed_window(ab, lr_zf, "S", uk, wz0, wz0 + 3.2, 2.4, 8.2, M_DARK, M_GLASS, M_CONC, 0.24, fast=True)
            add_recessed_window(ab, lr_zf, "N", uk, wz0, wz0 + 3.2, 2.4, -8.2, M_DARK, M_GLASS, M_CONC, 0.24, fast=True)
    add_sign_plate(ab, lr_zf.pt( 0.0,  8.42, zy + 18.6),  lr_zf.ev, lr_zf.ez, 12.0, 2.2, "zuckerfabrik", M_ATLAS, M_DARK, 0.10)
    add_sign_plate(ab, lr_zf.pt( 9.5, -8.42, zy + 18.6), -lr_zf.ev, lr_zf.ez, 12.0, 2.2, "zuckerfabrik", M_ATLAS, M_DARK, 0.10)
    # Twin 29m Cylindrical Sugar Storage Silos (iconic Wabern landmark!)
    for su in (-18.0, -5.5):
        ab.add_textured_cyl(lr_zf.pt(su, -16.5, zy - 4.0), lr_zf.pt(su, -16.5, zy + 28.5), 6.2, 6.2, 16, M_CONC, M_RSLATE, 4.5)
        ab.add_textured_cyl(lr_zf.pt(su, -16.5, zy + 28.4), lr_zf.pt(su, -16.5, zy + 30.8), 6.4, 0.8, 16, M_RSLATE, M_RSLATE, 3.0)
    # Towering 48m Tapered Red-Brick Industrial Smokestack w/ Dark Iron Tension Bands! (shifted cleanly to u=21.0 so banner is 100% clear!)
    ab.add_textured_cyl(lr_zf.pt(21.0, -16.5, zy - 4.0), lr_zf.pt(21.0, -16.5, zy + 48.0), 2.8, 1.35, 14, M_BRICK, M_DARK, 4.0)
    for hy in (zy + 18.0, zy + 30.0, zy + 42.0, zy + 47.4):
        rr_b = 2.8 - (hy - zy) / 48.0 * 1.45 + 0.14
        ab.add_textured_cyl(lr_zf.pt(21.0, -16.5, hy), lr_zf.pt(21.0, -16.5, hy + 0.55), rr_b, rr_b, 14, M_DARK, M_DARK, 2.0)

    # 2C. Adjacent Station-Quarter Buildings (~28 real HVBG OBBs)
    heroes = [(-3109.2, 16688.0, 24.0), (-3248.0, 16750.0, 34.0)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, mk, 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 60.0]
    candidates.sort(key=lambda o: o["lu"] * o["lv"], reverse=True)
    for o in candidates[:28]:
        add_fachwerk_house(ab, fr, o, rng, crimson_prob=0.22, max_floors=3, skirt=4.5)

    return export_w35_glb(ab, mats, "Wabern_Bahnhof_Junction", stem, jpeg_q=76)


# ============================================================================
# 3. TREYSA — 1230 OPEN GOTHIC TOTENKIRCHE RUIN, BUTZENTURM & 1650 RATHAUS
# ============================================================================
def build_treysa_totenkirche_marktplatz():
    stem = "treysa_totenkirche_marktplatz"
    zone = "treysa"
    clear_scene()
    mats = make_w35_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1230)
    mk = MASKS[stem]

    # 3A. 1230-1300 OPEN ROOFLESS GOTHIC TOTENKIRCHE RUIN & 34M BUTZENTURM (1:1 from 05_wiki_treysa_totenkirche_2.jpg!)
    # Exact OBBs: Ruin (-14694.6, 37821.9, 24.9x20.7, deg=-171.5) + Butzenturm (-14704.7, 37828.3, 6.8x6.8, h=33.8m)
    lr_tk = LocalRot(fr, -14694.6, 37821.9, 8.5)
    ty_min, ty_max, ty_avg = lr_tk.min_max_h(-14.0, 14.0, -11.0, 11.0)
    yt = ty_avg + 0.15  # ~236.7 m

    # Flagstone ruin terrace floor (-7 m hillside skirt on Schwalm cliff!)
    lr_tk.box(ab, -15.0, 15.0, -11.5, 11.5, ty_min - 7.5, yt + 0.15, M_RED_ST, M_COBBLE, 4.2)

    # Tall 34m Sandstone Butzenturm Corner Tower (SW corner of Totenkirche: u=-11.5..-4.5, v=+3.5..+10.5!)
    lr_tk.box(ab, -11.8, -4.6, 3.2, 10.4, ty_min - 7.5, yt + 22.8, M_RED_ST, M_RSLATE, 4.0)
    for by in (yt + 10.5, yt + 16.5, yt + 22.4):
        lr_tk.box(ab, -12.05, -4.35, 2.95, 10.65, by, by + 0.35, M_BUFF_ST, M_BUFF_ST, 3.0)
    for s_lbl, pc, wc in (("W", 6.8, -11.8), ("S", -8.2, 10.4), ("N", -8.2, 3.2)):
        add_recessed_window(ab, lr_tk, s_lbl, pc, yt + 17.5, yt + 21.4, 1.8, wc, M_BUFF_ST, M_DARK, M_BUFF_ST, 0.28, fast=True)
    add_sign_plate(ab, lr_tk.pt(-8.2, 10.55, yt + 14.6), lr_tk.ev, lr_tk.ez, 2.1, 2.1, "clock_gold", M_ATLAS, M_DARK, 0.08)
    add_sign_plate(ab, lr_tk.pt(-11.95, 6.8, yt + 14.6), -lr_tk.eu, lr_tk.ez, 2.1, 2.1, "clock_gold", M_ATLAS, M_DARK, 0.08)
    ab.add_textured_cyl(lr_tk.pt(-8.2, 6.8, yt + 22.7), lr_tk.pt(-8.2, 6.8, yt + 34.8), 3.6, 0.05, 8, M_RSLATE, M_RSLATE, 2.8)
    ab.add_beam(lr_tk.pt(-8.2, 6.8, yt + 34.5), lr_tk.pt(-8.2, 6.8, yt + 37.0), 0.12, 0.12, M_GOLD)

    # OPEN ROOFLESS GOTHIC RUIN WALLS & REAL 3D INTERIOR CLUSTERED-COLUMN POINTED-ARCH ARCADES!!
    # North & South Ruin Perimeter Walls w/ tall open Gothic window openings & stepped buttresses!
    for sv in (-9.6, 9.6):
        u_start = -12.0 if sv < 0 else -4.6
        # Low ruin sill wall + rhythmic full-height stone piers between open sky Gothic lancets!
        lr_tk.box(ab, u_start, 13.5, sv - 0.65, sv + 0.65, yt, yt + 2.6, M_RED_ST, M_BUFF_ST, 3.8)
        pier_us = [u_start + i * 4.2 for i in range(int((13.5 - u_start) / 4.2) + 1)]
        for pu in pier_us:
            h_ruin = yt + 10.8 + (0.9 if int(abs(pu)) % 2 == 0 else -0.4)
            lr_tk.box(ab, pu - 0.75, pu + 0.75, sv - 0.72, sv + 0.72, yt, h_ruin, M_RED_ST, M_RED_ST, 3.4)
            # Exterior stepped Gothic stone buttress!
            bv0, bv1 = (sv - 1.9, sv - 0.6) if sv < 0 else (sv + 0.6, sv + 1.9)
            lr_tk.box(ab, pu - 0.55, pu + 0.55, bv0, bv1, ty_min - 5.0, yt + 9.2, M_RED_ST, M_BUFF_ST, 3.2)
        # Upper ruined masonry spandrel lintel tying the Gothic arches together (open sky above!)
        lr_tk.box(ab, u_start, 13.5, sv - 0.62, sv + 0.62, yt + 9.2, yt + 11.4, M_RED_ST, M_RED_ST, 3.8)

    # Iconic Interior Row of 3D Clustered Red-Sandstone Gothic Arcade Piers & Spandrel Wall (05_wiki_treysa_totenkirche_2.jpg!)
    for av in (-3.6, 3.6):
        for pu in (-7.5, -2.5, 2.5, 7.5):
            # Clustered column base + shaft + capital!
            ab.add_textured_cyl(lr_tk.pt(pu, av, yt), lr_tk.pt(pu, av, yt + 0.9), 0.95, 0.85, 8, M_RED_ST, M_RED_ST, 2.2)
            ab.add_textured_cyl(lr_tk.pt(pu, av, yt + 0.85), lr_tk.pt(pu, av, yt + 6.8), 0.72, 0.70, 10, M_RED_ST, M_RED_ST, 2.8)
            ab.add_textured_cyl(lr_tk.pt(pu, av, yt + 6.7), lr_tk.pt(pu, av, yt + 7.3), 0.92, 0.98, 8, M_BUFF_ST, M_BUFF_ST, 2.0)
        # Pointed-arch arcade spandrel wall spanning over the 4 clustered columns (leaving dramatic open walk-through arches below!)
        lr_tk.box(ab, -7.8, 7.8, av - 0.52, av + 0.52, yt + 7.2, yt + 11.2, M_RED_ST, M_RED_ST, 3.8)
        for au in (-5.0, 0.0, 5.0):
            # Pointed arch voussoir haunches curving down to capitals!
            lr_tk.box(ab, au - 2.3, au - 1.3, av - 0.56, av + 0.56, yt + 6.0, yt + 7.3, M_RED_ST, M_RED_ST, 2.5)
            lr_tk.box(ab, au + 1.3, au + 2.3, av - 0.56, av + 0.56, yt + 6.0, yt + 7.3, M_RED_ST, M_RED_ST, 2.5)

    # Soaring Open-Sky Eastern Ruin Gable Wall (u=+12.8..+14.0) + TOTENKIRCHE ANNO 1230 Plaque!
    lr_tk.box(ab, 12.6, 14.0, -9.8, 9.8, ty_min - 7.0, yt + 11.4, M_RED_ST, M_RED_ST, 3.8)
    ab.add_tri(lr_tk.pt(13.9, -9.8, yt + 11.4), lr_tk.pt(13.9, 9.8, yt + 11.4), lr_tk.pt(13.9, 0.0, yt + 19.2),
               [(0, 0), (4.5, 0), (2.25, 2.2)], M_RED_ST)
    ab.add_tri(lr_tk.pt(12.6, 9.8, yt + 11.4), lr_tk.pt(12.6, -9.8, yt + 11.4), lr_tk.pt(12.6, 0.0, yt + 19.2),
               [(0, 0), (4.5, 0), (2.25, 2.2)], M_RED_ST)
    add_sign_plate(ab, lr_tk.pt(-8.2, 10.62, yt + 4.8), lr_tk.ev, lr_tk.ez, 7.8, 1.50, "totenkirche", M_ATLAS, M_DARK, 0.09)

    # 3B. 1650 RATHAUS TREYSA (1:1 from 05_wiki_treysa_rathaus_1.jpg — Marktplatz 1, -14749.7, 37882.4!)
    # Pure white gable front + red-sandstone side walls + TWIN overhanging hexagonal dark-slate corner turret oriels (Eckerker)
    # + tall central octagonal dark-slate bell cupola (Dachreiter) + black-and-gold gable clock + twin arched portals!
    lr_rt = LocalRot(fr, -14749.7, 37882.4, 94.5)
    ry_min, ry_max, ry_avg = lr_rt.min_max_h(-9.5, 9.5, -5.8, 5.8)
    yr = ry_avg + 0.15  # ~239.0 m
    # Red-sandstone side walls + crisp white Baroque gable front (+u & -u gable ends!)
    lr_rt.box(ab, -9.4, 9.4, -5.6, 5.6, ry_min - 5.5, yr + 10.6, M_RED_ST, M_RSLATE, 4.0)
    # Crisp white plaster front & rear gable facade skins!
    lr_rt.box(ab, -9.58, -9.25, -5.68, 5.68, yr, yr + 10.6, M_CREAM, M_CREAM, 4.0)
    lr_rt.box(ab,  9.25,  9.58, -5.68, 5.68, yr, yr + 10.6, M_CREAM, M_CREAM, 4.0)
    add_gabled_roof(ab, lr_rt, 9.55, 5.68, yr + 10.6, 6.8, M_RSLATE, M_CREAM, 0.45)
    # TWIN Iconic Overhanging Hexagonal Dark-Slate Corner Turret Oriels (Eckerker) on BOTH gable corners!
    for eu_c in (-9.65, 9.65):
        for ev_c in (-5.75, 5.75):
            tp = lr_rt.pt(eu_c, ev_c, yr + 8.4)
            ab.add_textured_cyl(tp - Vector((0, 0, 1.4)), tp, 0.35, 1.32, 6, M_RED_ST, M_RSLATE, 2.0)
            ab.add_textured_cyl(tp, tp + Vector((0, 0, 3.2)), 1.32, 1.28, 6, M_RSLATE, M_RSLATE, 2.2)
            ab.add_textured_cyl(tp + Vector((0, 0, 3.1)), tp + Vector((0, 0, 5.8)), 1.48, 0.05, 6, M_RSLATE, M_RSLATE, 2.2)
            ab.add_beam(tp + Vector((0, 0, 5.7)), tp + Vector((0, 0, 6.9)), 0.08, 0.08, M_GOLD)
    # Towering Central Octagonal Dark-Slate Bell Cupola (Dachreiter) + Open Lantern + Weathervane!
    dc = lr_rt.pt(-2.5, 0.0, yr + 16.0)
    ab.add_textured_cyl(dc, dc + Vector((0, 0, 4.4)), 1.85, 1.75, 8, M_RSLATE, M_RSLATE, 2.4)
    ab.add_textured_cyl(dc + Vector((0, 0, 4.3)), dc + Vector((0, 0, 6.8)), 1.15, 1.10, 8, M_RSLATE, M_RSLATE, 2.0)
    ab.add_textured_cyl(dc + Vector((0, 0, 6.7)), dc + Vector((0, 0, 9.4)), 1.32, 0.05, 8, M_RSLATE, M_RSLATE, 2.0)
    ab.add_beam(dc + Vector((0, 0, 9.2)), dc + Vector((0, 0, 11.4)), 0.10, 0.10, M_GOLD)
    # Twin Arched Dark-Glazed Ground Portals, 2x3 Crisp Windows, Gable Clock & RATHAUS TREYSA Sign on BOTH gable fronts!
    for f_lbl, uc_f, n_dir in (("W", -9.58, -lr_rt.eu), ("E", 9.58, lr_rt.eu)):
        for vp in (-2.0, 2.0):
            add_recessed_window(ab, lr_rt, f_lbl, vp, yr + 0.15, yr + 4.2, 2.7, uc_f, M_DARK, M_GLASS, M_COBBLE, 0.28, fast=True)
        for vp in (-2.7, 0.0, 2.7):
            add_recessed_window(ab, lr_rt, f_lbl, vp, yr + 5.2, yr + 7.4, 1.45, uc_f, M_CREAM, M_GLASS, M_BUFF_ST, 0.20, fast=True)
            add_recessed_window(ab, lr_rt, f_lbl, vp, yr + 8.3, yr + 10.1, 1.35, uc_f, M_CREAM, M_GLASS, M_BUFF_ST, 0.20, fast=True)
        add_sign_plate(ab, lr_rt.pt(uc_f + (0.14 if uc_f > 0 else -0.14), 0.0, yr + 13.5), n_dir, lr_rt.ez, 1.85, 1.85, "clock_gold", M_ATLAS, M_DARK, 0.07)
        add_sign_plate(ab, lr_rt.pt(uc_f + (0.14 if uc_f > 0 else -0.14), 0.0, yr + 4.65), n_dir, lr_rt.ez, 7.4, 1.25, "rathaus_treysa", M_ATLAS, M_DARK, 0.08)

    # Cobblestone Marktplatz Apron (-14732, 37875, strictly inside pedestrian square!) + 38 Crimson/Dark Schwalm Fachwerk Houses!
    lr_mp = LocalRot(fr, -14732.0, 37874.0, 5.0)
    mpy = terrain_h(-14732.0, 37874.0, zone)
    lr_mp.box(ab, -13.0, 13.0, -10.0, 10.0, mpy - 2.0, mpy + 0.07, M_COBBLE, M_COBBLE, 3.8)

    heroes = [(-14694.6, 37821.9, 20.0), (-14704.7, 37828.3, 12.0), (-14749.7, 37882.4, 15.0)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, mk, 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 60.0]
    candidates.sort(key=lambda o: o["lu"] * o["lv"], reverse=True)
    for o in candidates[:38]:
        add_fachwerk_house(ab, fr, o, rng, crimson_prob=0.55, max_floors=3, skirt=6.5)

    return export_w35_glb(ab, mats, "Treysa_Totenkirche_Marktplatz", stem, jpeg_q=76)


# ============================================================================
# 4. DIEMELTALSPERRE (1912-1923) — 194M X 42M CURVED STONE ARCH-GRAVITY DAM
# ============================================================================
def build_diemeltalsperre_diemelsee_dam():
    stem = "diemeltalsperre_diemelsee_dam"
    zone = "diemelsee"
    clear_scene()
    mats = make_w35_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)

    # Exact 194m Circular Arch-Gravity Dam aligned cleanly to the real .fsb 376m->342m cliff drop (z=-13885..-13910)!
    # Bowing convex SOUTH toward the 376m reservoir lake (exact match to 03c_sat_diemeltalsperre_exact_z18.png!)
    y_crest = 381.8   # Seamless match to L 800 & L 912 road elevation (381-383 m)!
    y_bot   = 334.0   # Deep -8 m skirt below 342 m valley floor!
    R_arc   = 265.0
    # Center of curvature north of apex (apex at z=-13886 so downstream toe lands squarely on the 342m valley floor!):
    cx_arc, cz_arc = -46888.0, -13886.0 - R_arc  # (-46888.0, -14151.0)
    # Angles around +Z (south = pi/2): span from West abutment to East abutment (~200 m arc)
    a_start = math.radians(114.0)  # West abutment ~ (-46996, -13909)
    a_end   = math.radians(70.0)   # East abutment ~ (-46797, -13902)
    n_segs  = 24

    def arc_pt(a, r_off, wy):
        r = R_arc + r_off
        return fr.pt(cx_arc + math.cos(a) * r, cz_arc + math.sin(a) * r, wy)

    # 4A. Curved Massive Diabase Quarry-Stone Arch-Gravity Dam Body (trapezoidal cross-section: 7m top -> 31m thick base!)
    for i in range(n_segs):
        t0, t1 = i / n_segs, (i + 1) / n_segs
        a0 = a_start + (a_end - a_start) * t0
        a1 = a_start + (a_end - a_start) * t1
        u0, u1 = t0 * 44.0, t1 * 44.0
        # Upstream (water-facing south, +r_off) nearly vertical batter (+3.5m crest -> +6.5m base)
        # Downstream (north valley face, -r_off) majestic sloping batter (-3.5m crest -> -25.5m base proud of cliff!)
        up_t0, up_t1 = arc_pt(a0,  3.5, y_crest), arc_pt(a1,  3.5, y_crest)
        up_b0, up_b1 = arc_pt(a0,  6.5, y_bot),   arc_pt(a1,  6.5, y_bot)
        dn_t0, dn_t1 = arc_pt(a0, -3.5, y_crest), arc_pt(a1, -3.5, y_crest)
        dn_b0, dn_b1 = arc_pt(a0, -25.5, y_bot),  arc_pt(a1, -25.5, y_bot)

        # Downstream quarry-stone face (faces north, -r)
        ab.add_quad(dn_b0, dn_b1, dn_t1, dn_t0, [(u0, 0), (u1, 0), (u1, 10.5), (u0, 10.5)], M_DIABASE)
        # Upstream water-side quarry-stone face (faces south, +r)
        ab.add_quad(up_b1, up_b0, up_t0, up_t1, [(u0, 0), (u1, 0), (u1, 10.5), (u0, 10.5)], M_DIABASE)
        # Paved Dam Crest Roadway & Sidewalks (y = 381.8 m!)
        ab.add_quad(dn_t0, dn_t1, up_t1, up_t0, [(u0 * 0.5, 0), (u1 * 0.5, 0), (u1 * 0.5, 1.5), (u0 * 0.5, 1.5)], M_ASPHALT)

        # Arched Sandstone Parapet Balustrades along BOTH crest edges (y=381.8..383.1 m, exact 06_wiki_diemeltalsperre_3.jpg!)
        for r_par, s_dir in ((-3.5, -1.0), (3.5, 1.0)):
            r_in = r_par - s_dir * 0.48
            p0a, p1a = arc_pt(a0, r_par, y_crest), arc_pt(a1, r_par, y_crest)
            p0b, p1b = arc_pt(a0, r_par, y_crest + 1.25), arc_pt(a1, r_par, y_crest + 1.25)
            q0a, q1a = arc_pt(a0, r_in, y_crest), arc_pt(a1, r_in, y_crest)
            q0b, q1b = arc_pt(a0, r_in, y_crest + 1.25), arc_pt(a1, r_in, y_crest + 1.25)
            ab.add_quad(p0a, p1a, p1b, p0b, [(u0, 0), (u1, 0), (u1, 0.4), (u0, 0.4)], M_BUFF_ST)
            ab.add_quad(q1a, q0a, q0b, q1b, [(u0, 0), (u1, 0), (u1, 0.4), (u0, 0.4)], M_BUFF_ST)
            ab.add_quad(p0b, p1b, q1b, q0b, [(u0, 0), (u1, 0), (u1, 0.2), (u0, 0.2)], M_BUFF_ST)

        # 12 Monumental Sloping Stone Blind-Arch Pilasters / Buttresses on Downstream Face (proud all the way to valley floor!)
        if i % 2 == 1 and 1 <= i <= n_segs - 2:
            am = 0.5 * (a0 + a1)
            px = cx_arc + math.cos(am) * (R_arc - 4.4)
            pz = cz_arc + math.sin(am) * (R_arc - 4.4)
            deg_tan = math.degrees(am - math.pi * 0.5)
            lr_bu = LocalRot(fr, px, pz, deg_tan)
            # Sloping full-height pilaster proud +2.2 m ahead of the battered downstream face!
            bt_a0, bt_a1 = lr_bu.pt(-1.15, -2.5, y_crest - 1.2), lr_bu.pt(1.15, -2.5, y_crest - 1.2)
            bt_b0, bt_b1 = lr_bu.pt(-1.35, -24.0, y_bot + 2.0),  lr_bu.pt(1.35, -24.0, y_bot + 2.0)
            bt_i0, bt_i1 = lr_bu.pt(-1.15,  1.5, y_crest - 1.2), lr_bu.pt(1.15,  1.5, y_crest - 1.2)
            bt_j0, bt_j1 = lr_bu.pt(-1.35, -18.0, y_bot + 2.0),  lr_bu.pt(1.35, -18.0, y_bot + 2.0)
            ab.add_quad(bt_b0, bt_b1, bt_a1, bt_a0, [(0, 0), (0.8, 0), (0.8, 10.0), (0, 10.0)], M_DIABASE)
            ab.add_quad(bt_j0, bt_b0, bt_a0, bt_i0, [(0, 0), (1.2, 0), (1.2, 10.0), (0, 10.0)], M_DIABASE)
            ab.add_quad(bt_b1, bt_j1, bt_i1, bt_a1, [(0, 0), (1.2, 0), (1.2, 10.0), (0, 10.0)], M_DIABASE)
            lr_bu.box(ab, -4.4, 4.4, -2.8, 1.5, y_crest - 2.6, y_crest - 0.1, M_BUFF_ST, M_BUFF_ST, 3.2)

    # 4B. Twin Projecting Decorative Sandstone Overflow/Valve Balcony Towers at 1/3 & 2/3 Span (03c_sat_diemeltalsperre!)
    for frac in (0.33, 0.67):
        at = a_start + (a_end - a_start) * frac
        tx = cx_arc + math.cos(at) * (R_arc - 5.2)
        tz = cz_arc + math.sin(at) * (R_arc - 5.2)
        lr_tw = LocalRot(fr, tx, tz, math.degrees(at - math.pi * 0.5))
        # Battered full-height stone tower shaft projecting proud of the dam wall down to 338m!
        t_t0, t_t1 = lr_tw.pt(-3.6, -5.0, y_crest + 0.5), lr_tw.pt(3.6, -5.0, y_crest + 0.5)
        t_b0, t_b1 = lr_tw.pt(-4.0, -24.5, y_bot + 2.0),  lr_tw.pt(4.0, -24.5, y_bot + 2.0)
        t_i0, t_i1 = lr_tw.pt(-3.6,  4.5, y_crest + 0.5), lr_tw.pt(3.6,  4.5, y_crest + 0.5)
        t_j0, t_j1 = lr_tw.pt(-4.0, -15.0, y_bot + 2.0),  lr_tw.pt(4.0, -15.0, y_bot + 2.0)
        ab.add_quad(t_b0, t_b1, t_t1, t_t0, [(0, 0), (2.2, 0), (2.2, 10.0), (0, 10.0)], M_DIABASE)
        ab.add_quad(t_j0, t_b0, t_t0, t_i0, [(0, 0), (2.2, 0), (2.2, 10.0), (0, 10.0)], M_DIABASE)
        ab.add_quad(t_b1, t_j1, t_i1, t_t1, [(0, 0), (2.2, 0), (2.2, 10.0), (0, 10.0)], M_DIABASE)
        lr_tw.box(ab, -3.9, 3.9, -5.3, 5.1, y_crest + 0.1, y_crest + 1.75, M_BUFF_ST, M_COBBLE, 3.0)
        # Decorative lantern post on each balcony tower
        ab.add_cyl(lr_tw.pt(0.0, -4.0, y_crest + 1.7), lr_tw.pt(0.0, -4.0, y_crest + 5.2), 0.14, 0.10, 6, M_DARK)
        ab.add_textured_cyl(lr_tw.pt(0.0, -4.0, y_crest + 5.1), lr_tw.pt(0.0, -4.0, y_crest + 5.9), 0.35, 0.25, 6, M_GOLD, M_DARK, 1.5)

    # Central Heritage Plaque on Downstream Crest Wall + Foaming Overflow Chutes & Concrete Stilling Basin (Tosbecken!)
    ac_mid = 0.5 * (a_start + a_end)
    lr_mid = LocalRot(fr, cx_arc + math.cos(ac_mid) * (R_arc - 4.0), cz_arc + math.sin(ac_mid) * (R_arc - 4.0), math.degrees(ac_mid - math.pi * 0.5))
    add_sign_plate(ab, lr_mid.pt(0.0, -3.8, y_crest - 2.2), -lr_mid.ev, lr_mid.ez, 14.0, 2.4, "diemeltalsperre", M_ATLAS, M_DARK, 0.12)
    # 3 White Foaming Spillway Overflow Cascades flowing down central bays into Stilling Basin!
    for su in (-11.0, 0.0, 11.0):
        f_t0 = lr_mid.pt(su - 2.4, -0.6, y_crest - 2.2); f_t1 = lr_mid.pt(su + 2.4, -0.6, y_crest - 2.2)
        f_b0 = lr_mid.pt(su - 3.2, -23.0, 342.4);        f_b1 = lr_mid.pt(su + 3.2, -23.0, 342.4)
        ab.add_quad(f_b0, f_b1, f_t1, f_t0, [(0, 0), (1.5, 0), (1.5, 8.0), (0, 8.0)], M_FOAM)
    # Concrete Stilling Basin (Tosbecken) & Weir Walls at Valley Floor (y = 342.5 m)
    lr_mid.box(ab, -26.0, 26.0, -42.0, -21.0, 338.0, 343.0, M_CONC, M_FOAM, 4.5)
    lr_mid.box(ab, -27.5, 27.5, -43.5, -41.5, 338.0, 345.2, M_DIABASE, M_BUFF_ST, 3.8)
    # Tailwater Basin North of Weir (trimmed strictly to -65..-43 so Z >= -13965, zero tile boundary poke; live Lake Diemelsee reaches dam crest cleanly!)
    lr_mid.box(ab, -26.0, 26.0, -65.0, -43.0, 340.5, 342.8, M_WATER, M_WATER, 6.0)

    # 4C. ICONIC HISTORIC STONE HYDROELECTRIC POWERHOUSE (KRAFTWERK DIEMELTALSPERRE, 1:1 from 06_wiki_diemeltalsperre_1.jpg!)
    # Exact location at NW toe of dam (-46918, -13936, y=342.5 m): dark stone walls, steep hipped dark-slate mansard roof + 4 dormers!
    lr_kw = LocalRot(fr, -46918.0, -13936.0, -16.0)
    yk = 342.8
    lr_kw.box(ab, -12.0, 12.0, -8.5, 8.5, yk - 5.0, yk + 12.5, M_DIABASE, M_RSLATE, 4.0)
    lr_kw.box(ab, -12.25, 12.25, -8.75, 8.75, yk + 6.2, yk + 6.6, M_BUFF_ST, M_BUFF_ST, 3.0)
    add_hipped_roof(ab, lr_kw, 12.0, 8.5, yk + 12.5, 7.6, M_RSLATE, hip_inset=5.2, overhang=0.55)
    for du in (-7.2, -2.4, 2.4, 7.2):
        # 4 rhythmic triangular dormers on north & south mansard roof slopes!
        for sv in (-6.6, 6.6):
            lr_kw.box(ab, du - 1.1, du + 1.1, sv - 1.1, sv + 1.1, yk + 12.5, yk + 14.9, M_DIABASE, M_RSLATE, 2.5)
            add_gabled_roof(ab, lr_kw, 1.1, 1.1, yk + 14.9, 1.3, M_RSLATE, M_DIABASE, 0.2, uc=du, vc=sv)
        for wz0 in (yk + 2.2, yk + 7.4):
            add_recessed_window(ab, lr_kw, "N", du, wz0, wz0 + 3.0, 2.0, -8.5, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.24, fast=True)
            add_recessed_window(ab, lr_kw, "S", du, wz0, wz0 + 3.0, 2.0,  8.5, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.24, fast=True)
    # Lower Gabled Turbine Annex protruding north toward tailrace lake (exact match to 06_wiki_diemeltalsperre_1.jpg!)
    lr_kw.box(ab, -7.5, 7.5, -18.5, -8.5, yk - 5.0, yk + 8.8, M_DIABASE, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr_kw, 7.5, 5.0, yk + 8.8, 4.6, M_RSLATE, M_DIABASE, 0.42, uc=0.0, vc=-13.5)

    # 4D. Charming Red-Roofed Fachwerk Dam Keeper's House at West Abutment (-47018, -13922, matching 06_wiki_diemeltalsperre_3.jpg!)
    lr_dh = LocalRot(fr, -47018.0, -13922.0, 22.0)
    yd = 381.4
    lr_dh.box(ab, -7.5, 7.5, -5.2, 5.2, yd - 8.0, yd + 2.4, M_DIABASE, M_COBBLE, 3.8)
    lr_dh.box(ab, -7.65, 7.65, -5.35, 5.35, yd + 2.35, yd + 6.4, M_FW_DARK, M_RTILE, 3.8)
    add_gabled_roof(ab, lr_dh, 7.65, 5.35, yd + 6.4, 4.8, M_RTILE, M_FW_DARK, 0.45)
    for uk in (-4.2, 0.0, 4.2):
        add_recessed_window(ab, lr_dh, "S", uk, yd + 3.2, yd + 5.0, 1.35, 5.35, M_CREAM, M_GLASS, M_DARK, 0.18, fast=True)
        add_recessed_window(ab, lr_dh, "N", uk, yd + 3.2, yd + 5.0, 1.35, -5.35, M_CREAM, M_GLASS, M_DARK, 0.18, fast=True)

    return export_w35_glb(ab, mats, "Diemeltalsperre_Diemelsee_Dam", stem, jpeg_q=76)


def main():
    r1 = build_wabern_jagdschloss_baroque()
    r2 = build_wabern_bahnhof_junction()
    r3 = build_treysa_totenkirche_marktplatz()
    r4 = build_diemeltalsperre_diemelsee_dam()
    print("\n=== WAVE 35 EXPORT SUMMARY ===")
    for name, (tris, kb) in [
        ("wabern_jagdschloss_baroque.glb", r1),
        ("wabern_bahnhof_junction.glb", r2),
        ("treysa_totenkirche_marktplatz.glb", r3),
        ("diemeltalsperre_diemelsee_dam.glb", r4),
    ]:
        print(f"  {name:40s}: {tris:6d} tris | {kb:7.1f} KB")


if __name__ == "__main__":
    main()
