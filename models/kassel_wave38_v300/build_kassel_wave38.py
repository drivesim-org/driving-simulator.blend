#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 38 Modular 3D Architectural Builder (Blender 4.x headless):
  1. neukirchen_knuell_marktplatz.glb           (Neukirchen / Knuell: 1500 Nikolaikirche, Rathaus, Maerchenhaus, Marktplatz)
  2. malsfeld_brauerei_fulda.glb                (Malsfeld / Fulda Valley: Ev. Kirche Malsfeld, Malsfelder Brauerei, Village Core)
  3. kassel_harleshausen_west_jungfernkopf.glb  (Kassel-Harleshausen-West: 45m Church, Grundschule Solar Campus, Wolfhager Str. B 251)

Every GLB <= 3.45 MB, baseline JPEG/PNG only, 0 Draco, 0 WebP, 0 stick-trees, 0 static cars, 0 Cyrillic.
Run under: flock /tmp/drivesim_blender.lock nice -n 15 blender --background --python-exit-code 1 --python build_kassel_wave38.py
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from wave38_common import (
    OBBS_JSON, ANCHORS, MASKS,
    M_CREAM, M_OCHRE, M_BUFF_ST, M_RUBBLE, M_RED_ST, M_BRICK,
    M_FW_CRIM, M_FW_DARK, M_SHINGLE, M_RSLATE, M_RTILE, M_SOLAR,
    M_CLAD, M_COBBLE, M_CONC, M_GLASS, M_DARK, M_GOLD, M_COPPER,
    M_WATER, M_AWN_RED, M_ATLAS,
    clear_scene, make_w38_materials, ArchBuilder, LocalFrame, LocalRot,
    terrain_h, add_recessed_window, add_sign_plate, add_gabled_roof,
    add_hipped_roof, add_fachwerk_house, add_kassel_urban_block, export_w38_glb,
)


with open(OBBS_JSON, "r") as _of:
    ALL_OBBS = json.load(_of)


def in_mask(o, mask):
    return (mask["minX"] <= o["cx"] <= mask["maxX"]
            and mask["minZ"] <= o["cz"] <= mask["maxZ"])


def add_solar_array_on_slope(ab, lr, u0, u1, v_eave, v_ridge, y_eave, y_ridge, frac_lo=0.14, frac_hi=0.86, offset=0.16):
    """Place crisp photovoltaic solar panel strip hovering cleanly above a sloped roof plane."""
    va = v_eave + (v_ridge - v_eave) * frac_lo
    vb = v_eave + (v_ridge - v_eave) * frac_hi
    ya = y_eave + (y_ridge - y_eave) * frac_lo + offset
    yb = y_eave + (y_ridge - y_eave) * frac_hi + offset
    p00 = lr.pt(u0, va, ya); p10 = lr.pt(u1, va, ya)
    p11 = lr.pt(u1, vb, yb); p01 = lr.pt(u0, vb, yb)
    ul = abs(u1 - u0) / 3.2
    sl = math.hypot(vb - va, yb - ya) / 3.2
    if v_eave < v_ridge:
        ab.add_quad(p00, p10, p11, p01, [(0, 0), (ul, 0), (ul, sl), (0, sl)], M_SOLAR)
    else:
        ab.add_quad(p10, p00, p01, p11, [(0, 0), (ul, 0), (ul, sl), (0, sl)], M_SOLAR)


def add_stone_fountain(ab, fr, wx, wz, rad=2.6):
    """Historic octagonal sandstone German market fountain (zero road overlap)."""
    yb = terrain_h(wx, wz, fr.zone)
    c0 = fr.pt(wx, wz, yb - 1.2)
    c1 = fr.pt(wx, wz, yb + 0.18)
    c2 = fr.pt(wx, wz, yb + 1.05)
    # Stepped cobble plinth & octagonal sandstone basin
    ab.add_textured_cyl(c0, c1, rad + 1.1, rad + 0.9, 8, M_COBBLE, M_COBBLE, 2.5, smooth=False)
    ab.add_textured_cyl(fr.pt(wx, wz, yb + 0.15), c2, rad, rad + 0.08, 8, M_BUFF_ST, M_BUFF_ST, 2.2, smooth=False)
    # Water disc inside basin
    ab.add_textured_cyl(fr.pt(wx, wz, yb + 0.80), fr.pt(wx, wz, yb + 0.96), rad - 0.25, rad - 0.25, 8, M_WATER, M_WATER, 2.0, smooth=False)
    # Central carved sandstone column & gilded finial orb
    ab.add_textured_cyl(fr.pt(wx, wz, yb + 0.92), fr.pt(wx, wz, yb + 3.45), 0.42, 0.26, 8, M_RED_ST, M_BUFF_ST, 2.0, smooth=False)
    ab.add_lathe(fr.pt(wx, wz, yb + 3.45), [(0.36, 0.0), (0.42, 0.25), (0.18, 0.55), (0.28, 0.85), (0.04, 1.15)], 10, M_GOLD, 1.2, smooth=True)


def add_ridge_turret(ab, lr, uc, vc, y_base, radius=1.25, height=5.8):
    """Historic Hessian octagonal slate & copper Dachreiter roof turret."""
    p0 = lr.pt(uc, vc, y_base - 0.6)
    p1 = lr.pt(uc, vc, y_base + height * 0.42)
    ab.add_textured_cyl(p0, p1, radius, radius * 0.95, 8, M_RSLATE, M_RSLATE, 2.0, smooth=False)
    # Open lantern ring
    p2 = lr.pt(uc, vc, y_base + height * 0.68)
    ab.add_textured_cyl(p1, p2, radius * 0.72, radius * 0.72, 8, M_DARK, M_RSLATE, 1.8, smooth=False)
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0
        ox, oy = math.cos(ang) * radius * 0.84, math.sin(ang) * radius * 0.84
        ab.add_beam(p1 + Vector((ox, oy, 0.0)), p2 + Vector((ox, oy, 0.0)), 0.14, 0.14, M_BUFF_ST)
    # Baroque onion dome & golden spire finial
    prof = [(radius * 0.96, 0.0), (radius * 1.10, 0.55), (radius * 0.62, 1.30), (radius * 0.22, 2.15), (0.04, 2.95)]
    ab.add_lathe(p2, prof, 10, M_COPPER, 2.0, smooth=True)
    ab.add_cyl(p2 + Vector((0, 0, 2.90)), p2 + Vector((0, 0, 3.85)), 0.05, 0.03, 6, M_GOLD)


# ============================================================================
# 1. NEUKIRCHEN (KNUELL) — 1500 Nikolaikirche + Rathaus + Marktplatz
# ============================================================================
def build_neukirchen():
    stem = "neukirchen_knuell_marktplatz"
    clear_scene()
    mats = make_w38_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    fr = LocalFrame(ax, az, "neukirchen")
    rng = random.Random(38101)

    # --- A. Ev. Stadtkirche St. Nikolai (Nikolaikirche, 1500) ---
    # Real HVBG OBBs: Tower (-3896.0, 42696.7, 10.5x8.6), Nave (-3881.1, 42698.7, 21.6x12.5, deg=5.7)
    lr_ch = LocalRot(fr, -3881.1, 42698.7, 5.7)
    y_min, _, y_ch = lr_ch.min_max_h(-20.0, 17.0, -9.0, 9.0)
    yb = y_ch

    # Churchyard stone terrace plinth (pedestrian footprint tightly around church only)
    lr_ch.box(ab, -21.5, 19.0, -10.0, 12.0, y_min - 5.5, yb + 0.35, M_RUBBLE, M_COBBLE, 4.0)

    # Gothic Hall Nave: u in [-10.8..10.8], v in [-6.4..6.4], eave=13.0m, ridge=22.4m
    lr_ch.box(ab, -10.8, 10.8, -6.4, 6.4, y_min - 5.5, yb + 13.0, M_RUBBLE, M_RSLATE, 4.4)
    # Buff sandstone stringcourse & cornice
    lr_ch.box(ab, -11.0, 11.0, -6.6, 6.6, yb + 12.6, yb + 13.15, M_BUFF_ST, M_BUFF_ST, 3.0)
    add_gabled_roof(ab, lr_ch, 10.8, 6.4, yb + 13.1, 9.4, M_RSLATE, M_RUBBLE, 0.55)

    # 5 pairs of stepped sandstone Gothic buttresses + tall pointed lancet windows along N & S walls
    for k in range(5):
        u_b = -9.6 + k * 4.8
        for sgn in (-1.0, 1.0):
            lr_ch.box(ab, u_b - 0.55, u_b + 0.55, sgn * 6.3, sgn * 7.55, y_min - 5.0, yb + 5.8, M_BUFF_ST, M_BUFF_ST, 3.2)
            lr_ch.box(ab, u_b - 0.48, u_b + 0.48, sgn * 6.3, sgn * 7.20, yb + 5.8, yb + 11.8, M_BUFF_ST, M_BUFF_ST, 3.2)
        if k < 4:
            u_w = u_b + 2.4
            add_recessed_window(ab, lr_ch, "N", u_w, yb + 3.4, yb + 10.8, 1.85, -6.4, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.35, fast=False)
            add_recessed_window(ab, lr_ch, "S", u_w, yb + 3.4, yb + 10.8, 1.85,  6.4, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.35, fast=False)

    # Eastern Polygonal Choir Apse (u in [10.8..17.6]) + South Sacristy
    lr_ch.box(ab, 10.6, 16.8, -4.8, 4.8, y_min - 5.5, yb + 11.6, M_RUBBLE, M_RSLATE, 4.0)
    add_hipped_roof(ab, lr_ch, 3.4, 4.8, yb + 11.6, 6.8, M_RSLATE, 2.4, 0.45, uc=13.8, vc=0.0)
    for u_a in (12.4, 15.2):
        add_recessed_window(ab, lr_ch, "N", u_a, yb + 3.2, yb + 9.8, 1.55, -4.8, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.32, fast=False)
        add_recessed_window(ab, lr_ch, "S", u_a, yb + 3.2, yb + 9.8, 1.55,  4.8, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.32, fast=False)
    add_recessed_window(ab, lr_ch, "E", 0.0, yb + 3.2, yb + 9.8, 1.75, 16.8, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.32, fast=False)
    # South sacristy (-3880.5, 42709.6 -> u~0.6, v~10.9)
    lr_ch.box(ab, -4.0, 4.8, 6.4, 11.4, y_min - 5.5, yb + 7.2, M_RUBBLE, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr_ch, 4.4, 2.5, yb + 7.2, 3.6, M_RSLATE, M_RUBBLE, 0.35, uc=0.4, vc=8.9)

    # Monumental West Tower (u_c = -15.0, v_c = -0.5 -> world (-3896.0, 42696.7))
    tu, tv = -15.0, -0.5
    ht = 4.65
    # Rusticated rubble shaft with sandstone corner quoins up to gallery at h=20.6m
    lr_ch.box(ab, tu - ht, tu + ht, tv - ht, tv + ht, y_min - 5.5, yb + 20.6, M_RUBBLE, M_BUFF_ST, 4.2)
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            lr_ch.box(ab, tu + su * (ht - 0.55), tu + su * (ht + 0.16),
                      tv + sv * (ht - 0.55), tv + sv * (ht + 0.16),
                      y_min - 5.0, yb + 20.6, M_BUFF_ST, M_BUFF_ST, 3.0)
    # Recessed Gothic west sandstone portal facing Marktplatz/west
    lr_ch.box(ab, tu - ht - 0.55, tu - ht + 0.1, tv - 2.35, tv + 2.35, yb, yb + 5.6, M_BUFF_ST, M_BUFF_ST, 2.5)
    add_recessed_window(ab, lr_ch, "W", tv, yb + 0.2, yb + 4.4, 2.4, tu - ht - 0.55, M_BUFF_ST, M_DARK, M_BUFF_ST, 0.35, fast=True)
    # Upper Gothic lancets (cleanly below clock dials!) & belfry gallery parapet
    for h_win in (7.8, 12.6):
        add_recessed_window(ab, lr_ch, "N", tu, yb + h_win, yb + h_win + 3.0, 1.45, tv - ht, M_BUFF_ST, M_DARK, M_BUFF_ST, 0.30, fast=True)
        add_recessed_window(ab, lr_ch, "S", tu, yb + h_win, yb + h_win + 3.0, 1.45, tv + ht, M_BUFF_ST, M_DARK, M_BUFF_ST, 0.30, fast=True)
        add_recessed_window(ab, lr_ch, "W", tv, yb + h_win, yb + h_win + 3.0, 1.45, tu - ht, M_BUFF_ST, M_DARK, M_BUFF_ST, 0.30, fast=True)
    # Sandstone gallery cornice & balustrade
    lr_ch.box(ab, tu - ht - 0.45, tu + ht + 0.45, tv - ht - 0.45, tv + ht + 0.45, yb + 20.4, yb + 21.3, M_BUFF_ST, M_BUFF_ST, 2.8)
    # 4 gilded tower clocks on all 4 upper shaft faces (cleanly centered between lancets & gallery!)
    tc_y = yb + 18.2
    add_sign_plate(ab, lr_ch.pt(tu, tv - ht - 0.06, tc_y), -lr_ch.ev, lr_ch.ez, 2.5, 2.5, "clock_gold", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_ch.pt(tu, tv + ht + 0.06, tc_y),  lr_ch.ev, lr_ch.ez, 2.5, 2.5, "clock_gold", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_ch.pt(tu - ht - 0.06, tv, tc_y), -lr_ch.eu, lr_ch.ez, 2.5, 2.5, "clock_gold", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_ch.pt(tu + ht + 0.06, tv, tc_y),  lr_ch.eu, lr_ch.ez, 2.5, 2.5, "clock_gold", M_ATLAS, M_DARK)

    # Iconic Baroque Octagonal Dark-Slate Welsche Haube + Open Lantern + Upper Cupola (reaching h=37.5m!)
    p_top = lr_ch.pt(tu, tv, yb + 21.2)
    # Transition tapered slate skirt -> octagonal drum
    ab.add_lathe(p_top, [
        (4.65, 0.0), (4.25, 1.8), (3.40, 3.2), (3.75, 4.6), (3.60, 5.8), (2.20, 7.2)
    ], 8, M_RSLATE, 3.0, smooth=False)
    # Open 8-column Baroque belfry lantern (dz=7.2..10.4)
    p_lan0 = p_top + Vector((0, 0, 7.2))
    p_lan1 = p_top + Vector((0, 0, 10.4))
    ab.add_textured_cyl(p_lan0, p_lan1, 1.55, 1.55, 8, M_DARK, M_RSLATE, 2.0, smooth=False)
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0
        ox, oy = math.cos(ang) * 2.05, math.sin(ang) * 2.05
        ab.add_beam(p_lan0 + Vector((ox, oy, 0.0)), p_lan1 + Vector((ox, oy, 0.0)), 0.24, 0.24, M_BUFF_ST)
    # Upper Baroque Welsche Haube onion cupola & gilded spire + weathervane cross
    ab.add_lathe(p_lan1, [
        (2.35, 0.0), (2.55, 0.85), (1.85, 1.95), (0.78, 3.20), (0.28, 4.50), (0.04, 5.60)
    ], 10, M_RSLATE, 2.6, smooth=True)
    ab.add_cyl(p_lan1 + Vector((0, 0, 5.45)), p_lan1 + Vector((0, 0, 7.40)), 0.07, 0.04, 6, M_GOLD)
    ab.add_lathe(p_lan1 + Vector((0, 0, 5.75)), [(0.05, 0.0), (0.34, 0.28), (0.05, 0.56)], 8, M_GOLD, 1.0, smooth=True)
    ab.add_beam(p_lan1 + Vector((-0.65, 0.0, 6.85)), p_lan1 + Vector((0.65, 0.0, 6.85)), 0.09, 0.09, M_GOLD)

    # --- B. Pedestrian Knüll-Brunnen Fountain & Cobble Island (strictly +4.0m off Marktplatz road!) ---
    add_stone_fountain(ab, fr, -3886.0, 42676.0, rad=2.3)

    # --- C. Hero Rathaus Neukirchen (-3887.8, 42638.7) & Maerchenhaus (-3878.9, 42645.8) ---
    # Rathaus Neukirchen: sandstone arcade base + 2 crimson Fachwerk floors + ornate Dachreiter turret
    lr_rh = LocalRot(fr, -3887.8, 42638.7, 140.2)
    ym_r, _, yb_r = lr_rh.min_max_h(-7.8, 7.8, -6.6, 6.6)
    lr_rh.box(ab, -7.8, 7.8, -6.6, 6.6, ym_r - 5.5, yb_r + 3.4, M_RED_ST, M_BUFF_ST, 3.8)
    lr_rh.box(ab, -8.05, 8.05, -6.85, 6.85, yb_r + 3.35, yb_r + 9.6, M_FW_CRIM, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr_rh, 8.05, 6.85, yb_r + 9.6, 5.8, M_RSLATE, M_FW_CRIM, 0.52)
    add_ridge_turret(ab, lr_rh, 0.0, 0.0, yb_r + 15.1, radius=1.28, height=5.8)
    for fl in range(3):
        wz0 = yb_r + (0.85 if fl == 0 else 4.1 + (fl - 1) * 3.0)
        for u_w in (-5.4, -2.7, 0.0, 2.7, 5.4):
            add_recessed_window(ab, lr_rh, "S", u_w, wz0, wz0 + 1.65, 1.25, 6.85 if fl > 0 else 6.6, M_CREAM, M_GLASS, M_DARK, 0.22, fast=False)
            add_recessed_window(ab, lr_rh, "N", u_w, wz0, wz0 + 1.65, 1.25, -(6.85 if fl > 0 else 6.6), M_CREAM, M_GLASS, M_DARK, 0.22, fast=False)
    # Crisp Rathaus sign facing Marktplatz (S & N)
    add_sign_plate(ab, lr_rh.pt(0.0, 6.95, yb_r + 3.65), lr_rh.ev, lr_rh.ez, 6.2, 0.92, "neukirchen_rathaus", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_rh.pt(0.0, -6.95, yb_r + 3.65), -lr_rh.ev, lr_rh.ez, 6.2, 0.92, "neukirchen_rathaus", M_ATLAS, M_DARK)

    # Maerchenhaus (-3878.9, 42645.8)
    lr_mh = LocalRot(fr, -3878.9, 42645.8, 140.7)
    ym_m, _, yb_m = lr_mh.min_max_h(-9.8, 9.8, -4.8, 4.8)
    lr_mh.box(ab, -9.8, 9.8, -4.8, 4.8, ym_m - 5.5, yb_m + 3.1, M_BUFF_ST, M_COBBLE, 3.8)
    lr_mh.box(ab, -10.0, 10.0, -5.0, 5.0, yb_m + 3.05, yb_m + 9.2, M_FW_DARK, M_RTILE, 4.0)
    add_gabled_roof(ab, lr_mh, 10.0, 5.0, yb_m + 9.2, 4.9, M_RTILE, M_FW_DARK, 0.48)
    for fl in range(3):
        wz0 = yb_m + (0.85 if fl == 0 else 3.85 + (fl - 1) * 2.95)
        for u_w in (-7.2, -3.6, 0.0, 3.6, 7.2):
            add_recessed_window(ab, lr_mh, "S", u_w, wz0, wz0 + 1.55, 1.22, 5.0 if fl > 0 else 4.8, M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
            add_recessed_window(ab, lr_mh, "N", u_w, wz0, wz0 + 1.55, 1.22, -(5.0 if fl > 0 else 4.8), M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
    add_sign_plate(ab, lr_mh.pt(0.0, 5.10, yb_m + 3.35), lr_mh.ev, lr_mh.ez, 6.0, 0.88, "neukirchen_maerchen", M_ATLAS, M_DARK)

    # --- D. Surrounding Real HVBG LoD2 Neukirchen Historic Fachwerk & Wood-Shingle Altstadt ---
    hero_pts = [
        (-3896.0, 42696.7, 11.0), (-3881.1, 42698.7, 17.0), (-3868.0, 42701.6, 9.0),
        (-3880.5, 42709.6, 7.0), (-3887.8, 42638.7, 10.5), (-3878.9, 42645.8, 10.0),
    ]
    cands = [o for o in ALL_OBBS["neukirchen"] if in_mask(o, mask) and o["area"] >= 48.0]
    cands.sort(key=lambda x: -x["area"])
    placed = []
    for o in cands:
        if len(placed) >= 66:
            break
        if any(math.hypot(o["cx"] - hx, o["cz"] - hz) < hr for hx, hz, hr in hero_pts):
            continue
        if any(math.hypot(o["cx"] - px, o["cz"] - pz) < 6.5 for px, pz in placed):
            continue
        add_fachwerk_house(ab, fr, o, rng, crimson_prob=0.50, shingle_prob=0.22, max_floors=3, skirt=5.5)
        placed.append((o["cx"], o["cz"]))

    print(f"[BUILD] Neukirchen: Nikolaikirche + Rathaus + Maerchenhaus + fountain + {len(placed)} Altstadt Fachwerk houses")
    return export_w38_glb(ab, mats, "Neukirchen_Knuell_Marktplatz", stem)


# ============================================================================
# 2. MALSFELD — Ev. Kirche Malsfeld + Malsfelder Brauerei + Village Core
# ============================================================================
def build_malsfeld():
    stem = "malsfeld_brauerei_fulda"
    clear_scene()
    mats = make_w38_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    fr = LocalFrame(ax, az, "malsfeld")
    rng = random.Random(38202)

    # --- A. Ev. Kirche Malsfeld (Exact 3-part footprint along deg=-15.5) ---
    # Tower (9837.3, 17874.1, 5.1x5.0, h=29.2), Nave (9844.9, 17871.9, 11.8x10.9), Chancel (9852.4, 17870.0)
    lr_ch = LocalRot(fr, 9844.9, 17871.9, -15.5)
    ym_c, _, yb_c = lr_ch.min_max_h(-11.0, 11.0, -7.0, 7.0)
    # Churchyard stone apron
    lr_ch.box(ab, -12.0, 11.8, -7.8, 7.8, ym_c - 5.5, yb_c + 0.35, M_RUBBLE, M_COBBLE, 4.0)
    # Hall nave (u in [-5.8..5.8], v in [-5.5..5.5])
    lr_ch.box(ab, -5.8, 5.8, -5.5, 5.5, ym_c - 5.5, yb_c + 9.4, M_CREAM, M_RTILE, 4.2)
    lr_ch.box(ab, -6.0, 6.0, -5.7, 5.7, ym_c - 5.5, yb_c + 2.4, M_BUFF_ST, M_BUFF_ST, 3.6)
    add_gabled_roof(ab, lr_ch, 5.8, 5.5, yb_c + 9.4, 5.8, M_RTILE, M_CREAM, 0.48)
    for u_w in (-3.2, 0.0, 3.2):
        add_recessed_window(ab, lr_ch, "N", u_w, yb_c + 3.2, yb_c + 7.8, 1.45, -5.5, M_RED_ST, M_GLASS, M_BUFF_ST, 0.28, fast=False)
        add_recessed_window(ab, lr_ch, "S", u_w, yb_c + 3.2, yb_c + 7.8, 1.45,  5.5, M_RED_ST, M_GLASS, M_BUFF_ST, 0.28, fast=False)
    # Eastern Chancel (u in [5.6..10.2], v in [-3.8..3.8])
    lr_ch.box(ab, 5.6, 10.2, -3.8, 3.8, ym_c - 5.5, yb_c + 8.0, M_BUFF_ST, M_RTILE, 3.8)
    add_hipped_roof(ab, lr_ch, 2.3, 3.8, yb_c + 8.0, 4.4, M_RTILE, 1.6, 0.40, uc=7.9, vc=0.0)
    add_recessed_window(ab, lr_ch, "E", 0.0, yb_c + 2.8, yb_c + 6.8, 1.5, 10.2, M_RED_ST, M_GLASS, M_BUFF_ST, 0.28, fast=False)

    # West Stone Bell Tower (u = -8.2 -> world (9837.3, 17874.1), h=29.4m!)
    tu, tv, ht = -8.2, 0.0, 2.85
    lr_ch.box(ab, tu - ht, tu + ht, tv - ht, tv + ht, ym_c - 5.5, yb_c + 15.8, M_RUBBLE, M_BUFF_ST, 3.8)
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            lr_ch.box(ab, tu + su * (ht - 0.38), tu + su * (ht + 0.12),
                      tv + sv * (ht - 0.38), tv + sv * (ht + 0.12),
                      ym_c - 5.0, yb_c + 15.8, M_RED_ST, M_RED_ST, 2.6)
    lr_ch.box(ab, tu - ht - 0.28, tu + ht + 0.28, tv - ht - 0.28, tv + ht + 0.28, yb_c + 15.5, yb_c + 16.1, M_BUFF_ST, M_BUFF_ST, 2.4)
    # 4 gilded clocks & tall tapered octagonal slate spire
    for face_n, pt_c in [
        (-lr_ch.ev, lr_ch.pt(tu, tv - ht - 0.06, yb_c + 13.6)),
        ( lr_ch.ev, lr_ch.pt(tu, tv + ht + 0.06, yb_c + 13.6)),
        (-lr_ch.eu, lr_ch.pt(tu - ht - 0.06, tv, yb_c + 13.6)),
        ( lr_ch.eu, lr_ch.pt(tu + ht + 0.06, tv, yb_c + 13.6)),
    ]:
        add_sign_plate(ab, pt_c, face_n, lr_ch.ez, 1.85, 1.85, "clock_gold", M_ATLAS, M_DARK)
    p_sp = lr_ch.pt(tu, tv, yb_c + 16.0)
    ab.add_lathe(p_sp, [(3.05, 0.0), (2.70, 2.6), (2.25, 4.2), (1.35, 7.6), (0.45, 11.4), (0.04, 13.6)], 8, M_RSLATE, 2.8, smooth=False)
    ab.add_cyl(p_sp + Vector((0, 0, 13.4)), p_sp + Vector((0, 0, 15.2)), 0.06, 0.03, 6, M_GOLD)
    ab.add_beam(p_sp + Vector((-0.55, 0.0, 14.6)), p_sp + Vector((0.55, 0.0, 14.6)), 0.08, 0.08, M_GOLD)

    # --- B. Historic Gemeinde Malsfeld / Manor Hall (9844.2, 17819.8, 18.1x15.7, deg=-34.8) ---
    lr_gm = LocalRot(fr, 9844.2, 17819.8, -34.8)
    ym_g, _, yb_g = lr_gm.min_max_h(-9.2, 9.2, -7.8, 7.8)
    lr_gm.box(ab, -9.2, 9.2, -7.8, 7.8, ym_g - 5.5, yb_g + 3.4, M_BUFF_ST, M_COBBLE, 4.0)
    lr_gm.box(ab, -9.45, 9.45, -8.05, 8.05, yb_g + 3.35, yb_g + 10.2, M_FW_DARK, M_RTILE, 4.2)
    add_hipped_roof(ab, lr_gm, 9.45, 8.05, yb_g + 10.2, 6.2, M_RTILE, 3.2, 0.55)
    add_ridge_turret(ab, lr_gm, 0.0, 0.0, yb_g + 16.1, radius=1.15, height=4.8)
    for fl in range(3):
        wz0 = yb_g + (0.9 if fl == 0 else 4.2 + (fl - 1) * 3.0)
        for u_w in (-6.4, -3.2, 0.0, 3.2, 6.4):
            add_recessed_window(ab, lr_gm, "S", u_w, wz0, wz0 + 1.60, 1.30, 8.05 if fl > 0 else 7.8, M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
            add_recessed_window(ab, lr_gm, "N", u_w, wz0, wz0 + 1.60, 1.30, -(8.05 if fl > 0 else 7.8), M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
    add_sign_plate(ab, lr_gm.pt(0.0, 8.15, yb_g + 3.65), lr_gm.ev, lr_gm.ez, 6.4, 0.92, "malsfeld_rathaus", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_gm.pt(0.0, -8.15, yb_g + 3.65), -lr_gm.ev, lr_gm.ez, 6.4, 0.92, "malsfeld_rathaus", M_ATLAS, M_DARK)

    # --- C. Iconic Malsfelder Brauerei Complex (deg=40.6, Brauereistrasse 2) ---
    # 1) Historic Red-Brick Brewhouse (Sudhaus) on SW corner facing village & A 7 (9911.8, 17722.5)
    lr_br1 = LocalRot(fr, 9911.8, 17722.5, 40.6)
    ym_b1, _, yb_b1 = lr_br1.min_max_h(-26.0, 26.0, -28.0, 28.0)
    # Main red-brick Sudhaus block (u in [-25..25], v in [-26..26], h=12.4m)
    lr_br1.box(ab, -25.0, 25.0, -26.0, 26.0, ym_b1 - 5.5, yb_b1 + 12.2, M_BRICK, M_CONC, 4.6)
    # Architectural red-brick cornice & stepped parapet gables
    lr_br1.box(ab, -25.3, 25.3, -26.3, 26.3, yb_b1 + 11.8, yb_b1 + 12.8, M_RED_ST, M_CONC, 3.6)
    # Higher copper-kettle Sudhaus brewhouse tower pavilion on south-west face (h=17.5m!)
    lr_br1.box(ab, -25.0, -4.0, 6.0, 26.0, yb_b1 + 12.2, yb_b1 + 17.5, M_BRICK, M_RSLATE, 4.4)
    add_gabled_roof(ab, lr_br1, 10.5, 10.0, yb_b1 + 17.5, 4.2, M_RSLATE, M_BRICK, 0.50, uc=-14.5, vc=16.0)
    # Tall copper-glinting arched brew-kettle panorama windows on S & W walls
    for u_k in (-21.0, -14.5, -8.0):
        add_recessed_window(ab, lr_br1, "S", u_k, yb_b1 + 5.2, yb_b1 + 14.8, 3.6, 26.0, M_BUFF_ST, M_GLASS, M_GOLD, 0.35, fast=False)
    for v_k in (10.5, 16.0, 21.5):
        add_recessed_window(ab, lr_br1, "W", v_k, yb_b1 + 5.2, yb_b1 + 14.8, 3.2, -25.0, M_BUFF_ST, M_GLASS, M_GOLD, 0.35, fast=False)
    # Ground-floor loading bays & industrial windows along south & east walls
    for u_d in (2.0, 10.0, 18.0):
        add_recessed_window(ab, lr_br1, "S", u_d, yb_b1 + 0.2, yb_b1 + 4.4, 3.6, 26.0, M_DARK, M_CLAD, M_CONC, 0.45, fast=True)
        add_recessed_window(ab, lr_br1, "S", u_d, yb_b1 + 6.4, yb_b1 + 10.2, 4.4, 26.0, M_BUFF_ST, M_GLASS, M_CONC, 0.24, fast=True)
    # Iconic 34-meter Tapered Red-Brick Industrial Brewery Chimney (visible from Autobahn A 7!)
    ch_p0 = lr_br1.pt(-22.0, -16.0, ym_b1 - 5.0)
    ch_p1 = lr_br1.pt(-22.0, -16.0, yb_b1 + 34.5)
    lr_br1.box(ab, -25.0, -19.0, -19.0, -13.0, ym_b1 - 5.0, yb_b1 + 7.5, M_BRICK, M_RED_ST, 3.6)
    ab.add_textured_cyl(lr_br1.pt(-22.0, -16.0, yb_b1 + 7.2), ch_p1, 2.35, 1.32, 12, M_BRICK, M_DARK, 3.4, smooth=True)
    for hz in (16.0, 23.0, 30.0, 34.2):
        r_ring = 2.35 + (1.32 - 2.35) * ((hz - 7.2) / (34.5 - 7.2)) + 0.14
        ab.add_textured_cyl(lr_br1.pt(-22.0, -16.0, yb_b1 + hz - 0.35),
                            lr_br1.pt(-22.0, -16.0, yb_b1 + hz + 0.35),
                            r_ring, r_ring, 12, M_RED_ST if hz > 33.0 else M_DARK, M_DARK, 2.0, smooth=False)
    # Huge Royal-Blue & Gold MALSFELDER BRAUEREI banners on Sudhaus S, W & rooftop parapet!
    add_sign_plate(ab, lr_br1.pt(-14.5, 26.15, yb_b1 + 16.4), lr_br1.ev, lr_br1.ez, 14.5, 2.15, "malsfeld_brauerei", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_br1.pt(-25.15, 16.0, yb_b1 + 16.4), -lr_br1.eu, lr_br1.ez, 14.0, 2.05, "malsfeld_brauerei", M_ATLAS, M_DARK)
    # Roof photovoltaic solar panels on main hall roof (matching satellite 02b_sat_malsfeld_core_z18.png!)
    for row_i in range(4):
        vc_s = -21.0 + row_i * 7.2
        add_solar_array_on_slope(ab, lr_br1, -18.0, 22.0, vc_s - 2.6, vc_s + 2.6, yb_b1 + 12.4, yb_b1 + 13.7, 0.0, 1.0, 0.12)

    # 2) Modern Bottling & Logistics Hall (9968.7, 17758.8) & East Distribution Hall (10005.4, 17791.7)
    for hx, hz, hlu, hlv, hh in [
        (9968.7, 17758.8, 66.0, 38.0, 11.2),
        (10005.4, 17791.7, 74.0, 40.0, 10.9),
        (9995.9, 17849.8, 46.0, 10.5, 8.9),
    ]:
        lr_h = LocalRot(fr, hx, hz, 40.6)
        hu, hv = hlu * 0.5, hlv * 0.5
        ym_h, _, yb_h = lr_h.min_max_h(-hu, hu, -hv, hv)
        lr_h.box(ab, -hu, hu, -hv, hv, ym_h - 5.5, yb_h + hh, M_CLAD, M_CONC, 5.2)
        # Signature blue-metal fascia band along roofline
        lr_h.box(ab, -hu - 0.12, hu + 0.12, -hv - 0.12, hv + 0.12, yb_h + hh - 1.1, yb_h + hh + 0.35, M_DARK, M_CONC, 4.0)
        # Clerestory ribbon windows & loading dock bays on south/west facade
        nd = max(2, min(6, int(hlu / 11.0)))
        for k in range(nd):
            ud = -hu * 0.72 + (k / max(1, nd - 1)) * (hu * 1.44)
            add_recessed_window(ab, lr_h, "S", ud, yb_h + 6.8, yb_h + 9.2, 5.5, hv, M_DARK, M_GLASS, M_CONC, 0.22, fast=True)
            if hv >= 12.0:
                add_recessed_window(ab, lr_h, "S", ud, yb_h + 0.15, yb_h + 4.3, 3.4, hv, M_DARK, M_DARK, M_CONC, 0.45, fast=True)
        # Photovoltaic solar arrays across the flat industrial roofs (1:1 satellite match!)
        if hv >= 12.0:
            for r_i in range(4):
                vs = -hv * 0.75 + r_i * (hv * 0.46)
                add_solar_array_on_slope(ab, lr_h, -hu * 0.86, hu * 0.86, vs - 2.6, vs + 2.6, yb_h + hh + 0.15, yb_h + hh + 1.35, 0.0, 1.0, 0.08)
    # Extra banner facing east/A 7 on distribution hall
    lr_e = LocalRot(fr, 10005.4, 17791.7, 40.6)
    _, _, yb_e = lr_e.min_max_h(-20.0, 20.0, -15.0, 15.0)
    add_sign_plate(ab, lr_e.pt(0.0, 20.20, yb_e + 8.8), lr_e.ev, lr_e.ez, 14.0, 2.05, "malsfeld_brauerei", M_ATLAS, M_DARK)

    # --- D. Surrounding Real HVBG LoD2 Malsfeld Village Fachwerk Houses ---
    hero_pts = [
        (9837.3, 17874.1, 8.5), (9844.9, 17871.9, 11.5), (9852.4, 17870.0, 7.5),
        (9844.2, 17819.8, 13.5), (9911.8, 17722.5, 38.0), (9968.7, 17758.8, 42.0),
        (9972.5, 17764.5, 38.0), (10005.4, 17791.7, 48.0), (10034.4, 17783.8, 32.0),
        (9995.9, 17849.8, 28.0),
    ]
    cands = [o for o in ALL_OBBS["malsfeld"] if in_mask(o, mask) and o["area"] >= 24.0]
    cands.sort(key=lambda x: -x["area"])
    placed = []
    for o in cands:
        if any(math.hypot(o["cx"] - hx, o["cz"] - hz) < hr for hx, hz, hr in hero_pts):
            continue
        if any(math.hypot(o["cx"] - px, o["cz"] - pz) < 5.8 for px, pz in placed):
            continue
        add_fachwerk_house(ab, fr, o, rng, crimson_prob=0.38, shingle_prob=0.14, max_floors=3, skirt=5.5)
        placed.append((o["cx"], o["cz"]))

    print(f"[BUILD] Malsfeld: Ev. Kirche + Gemeinde Hall + Malsfelder Brauerei (34m chimney + solar) + {len(placed)} village houses")
    return export_w38_glb(ab, mats, "Malsfeld_Brauerei_Fulda", stem)


# ============================================================================
# 3. KASSEL-HARLESHAUSEN-WEST / JUNGFERNKOPF-NORD — Final NW Kassel Ring!
# ============================================================================
def build_kassel_harleshausen_west():
    stem = "kassel_harleshausen_west_jungfernkopf"
    clear_scene()
    mats = make_w38_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    fr = LocalFrame(ax, az, "kassel_nw")
    rng = random.Random(38303)

    # --- A. Monumental 45.4m Harleshausen Stone Church (Karlshafener Strasse) ---
    # Tower (2519.7, -9248.4, 6.9x6.8, h=45.4), Nave (2511.1, -9257.4, 24.8x13.9, deg=-77.4)
    lr_ch = LocalRot(fr, 2511.1, -9257.4, -77.4)
    ym_c, _, yb_c = lr_ch.min_max_h(-14.0, 14.0, -9.0, 14.0)
    # Church plinth
    lr_ch.box(ab, -13.5, 13.5, -8.2, 13.5, ym_c - 5.5, yb_c + 0.35, M_BUFF_ST, M_COBBLE, 4.0)
    # Main Stone Nave (u in [-12.4..12.4], v in [-7.0..7.0], eave=13.6m, ridge=21.4m)
    lr_ch.box(ab, -12.4, 12.4, -7.0, 7.0, ym_c - 5.5, yb_c + 13.6, M_BUFF_ST, M_RSLATE, 4.4)
    lr_ch.box(ab, -12.6, 12.6, -7.2, 7.2, ym_c - 5.5, yb_c + 2.8, M_RED_ST, M_RED_ST, 3.8)
    add_gabled_roof(ab, lr_ch, 12.4, 7.0, yb_c + 13.6, 8.2, M_RSLATE, M_BUFF_ST, 0.55)
    # Buttresses & tall Gothic lancet windows along both nave flanks
    for k in range(5):
        u_b = -10.8 + k * 5.4
        for sgn in (-1.0, 1.0):
            lr_ch.box(ab, u_b - 0.52, u_b + 0.52, sgn * 6.9, sgn * 8.1, ym_c - 5.0, yb_c + 12.4, M_RED_ST, M_BUFF_ST, 3.2)
        if k < 4:
            u_w = u_b + 2.7
            add_recessed_window(ab, lr_ch, "N", u_w, yb_c + 3.6, yb_c + 11.2, 1.95, -7.0, M_RED_ST, M_GLASS, M_BUFF_ST, 0.34, fast=False)
            add_recessed_window(ab, lr_ch, "S", u_w, yb_c + 3.6, yb_c + 11.2, 1.95,  7.0, M_RED_ST, M_GLASS, M_BUFF_ST, 0.34, fast=False)
    # Both gable ends: Gothic portals & tall lancet/rose windows so neither nave gable is blank!
    add_recessed_window(ab, lr_ch, "W", 0.0, yb_c + 0.2, yb_c + 4.8, 2.8, -12.4, M_RED_ST, M_DARK, M_BUFF_ST, 0.38, fast=True)
    add_recessed_window(ab, lr_ch, "W", 0.0, yb_c + 6.5, yb_c + 11.2, 3.4, -12.4, M_RED_ST, M_GLASS, M_BUFF_ST, 0.32, fast=False)
    add_recessed_window(ab, lr_ch, "E", -2.2, yb_c + 3.6, yb_c + 10.6, 1.8, 12.4, M_RED_ST, M_GLASS, M_BUFF_ST, 0.34, fast=False)
    add_recessed_window(ab, lr_ch, "E",  0.0, yb_c + 3.6, yb_c + 11.8, 2.1, 12.4, M_RED_ST, M_GLASS, M_BUFF_ST, 0.34, fast=False)
    add_recessed_window(ab, lr_ch, "E",  2.2, yb_c + 3.6, yb_c + 10.6, 1.8, 12.4, M_RED_ST, M_GLASS, M_BUFF_ST, 0.34, fast=False)
    add_recessed_window(ab, lr_ch, "E",  0.0, yb_c + 14.0, yb_c + 17.0, 2.4, 12.4, M_RED_ST, M_GLASS, M_BUFF_ST, 0.28, fast=False)

    # Tall 45.4m Stone Bell Tower (exact center (2519.7, -9248.4) -> local offset on east flank)
    lr_tw = LocalRot(fr, 2519.7, -9248.4, 12.6)
    ym_t, _, yb_t = lr_tw.min_max_h(-3.8, 3.8, -3.8, 3.8)
    ht = 3.65
    lr_tw.box(ab, -ht, ht, -ht, ht, ym_t - 5.5, yb_t + 25.5, M_BUFF_ST, M_RSLATE, 4.0)
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            lr_tw.box(ab, su * (ht - 0.55), su * (ht + 0.16), sv * (ht - 0.55), sv * (ht + 0.16),
                      ym_t - 5.0, yb_t + 25.5, M_RED_ST, M_RED_ST, 3.0)
    # Belfry lancet louver openings & 4 gilded tower clocks
    for fn, fc, pos_c in [("N", -ht, 0.0), ("S", ht, 0.0), ("E", ht, 0.0), ("W", -ht, 0.0)]:
        add_recessed_window(ab, lr_tw, fn, pos_c, yb_t + 17.5, yb_t + 22.8, 1.65, fc, M_RED_ST, M_DARK, M_BUFF_ST, 0.32, fast=True)
    for nv, pt_c in [
        (-lr_tw.ev, lr_tw.pt(0.0, -ht - 0.06, yb_t + 15.2)),
        ( lr_tw.ev, lr_tw.pt(0.0,  ht + 0.06, yb_t + 15.2)),
        (-lr_tw.eu, lr_tw.pt(-ht - 0.06, 0.0, yb_t + 15.2)),
        ( lr_tw.eu, lr_tw.pt( ht + 0.06, 0.0, yb_t + 15.2)),
    ]:
        add_sign_plate(ab, pt_c, nv, lr_tw.ez, 2.2, 2.2, "clock_blue", M_ATLAS, M_DARK)
    # 4 corner pinnacle gablets (Ecktürmchen) + 20m steep octagonal slate spire reaching 45.4m!
    lr_tw.box(ab, -ht - 0.35, ht + 0.35, -ht - 0.35, ht + 0.35, yb_t + 25.2, yb_t + 26.0, M_RED_ST, M_RSLATE, 2.8)
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            p_tu = lr_tw.pt(su * (ht - 0.35), sv * (ht - 0.35), yb_t + 25.8)
            ab.add_textured_cyl(p_tu, p_tu + Vector((0, 0, 4.6)), 0.72, 0.04, 6, M_RSLATE, M_RSLATE, 2.0, smooth=False)
    p_sp = lr_tw.pt(0.0, 0.0, yb_t + 25.9)
    ab.add_lathe(p_sp, [(3.55, 0.0), (2.75, 4.5), (1.75, 10.5), (0.75, 16.0), (0.04, 19.6)], 8, M_RSLATE, 3.0, smooth=False)
    ab.add_cyl(p_sp + Vector((0, 0, 19.4)), p_sp + Vector((0, 0, 21.6)), 0.07, 0.04, 6, M_GOLD)
    ab.add_beam(p_sp + Vector((-0.65, 0.0, 20.9)), p_sp + Vector((0.65, 0.0, 20.9)), 0.09, 0.09, M_GOLD)

    # --- B. Grundschule Harleshausen Historic Solar-Roofed Campus (exact satellite wings!) ---
    school_wings = [
        (2452.1, -9243.6, 40.0, 14.0, -172.2, True),   # South main gym/hall with huge PV array
        (2424.5, -9264.7, 34.0, 10.2, -176.8, True),   # Middle classroom wing with PV array
        (2425.5, -9295.6, 34.0, 10.2, -179.4, True),   # North classroom wing with PV array
        (2461.7, -9319.2, 26.0, 11.2,  176.2, False),  # Courtyard entrance hall
    ]
    for sx, sz, slu, slv, sdeg, has_pv in school_wings:
        lr_s = LocalRot(fr, sx, sz, sdeg)
        hu, hv = slu * 0.5, slv * 0.5
        ym_s, _, yb_s = lr_s.min_max_h(-hu, hu, -hv, hv)
        eh = 7.4 if has_pv else 10.2
        lr_s.box(ab, -hu, hu, -hv, hv, ym_s - 5.5, yb_s + 2.2, M_BRICK, M_CONC, 4.0)
        lr_s.box(ab, -hu, hu, -hv, hv, yb_s + 2.15, yb_s + eh, M_CREAM, M_RTILE, 4.2)
        rh = 4.2 if has_pv else 4.8
        add_gabled_roof(ab, lr_s, hu, hv, yb_s + eh, rh, M_RTILE, M_CREAM, 0.48)
        if has_pv:
            add_solar_array_on_slope(ab, lr_s, -hu * 0.78, hu * 0.78, hv, 0.0, yb_s + eh, yb_s + eh + rh, 0.16, 0.84, 0.14)
            add_solar_array_on_slope(ab, lr_s, -hu * 0.78, hu * 0.78, -hv, 0.0, yb_s + eh, yb_s + eh + rh, 0.16, 0.84, 0.14)
        nw = max(4, min(9, int(slu / 4.2)))
        for fl in range(2 if has_pv else 3):
            wz0 = yb_s + 0.95 + fl * 3.1
            for k in range(nw):
                up = -hu * 0.80 + (k / max(1, nw - 1)) * (hu * 1.60)
                add_recessed_window(ab, lr_s, "S", up, wz0, wz0 + 1.85, 1.75, hv, M_CREAM, M_GLASS, M_DARK, 0.22, fast=True)
                add_recessed_window(ab, lr_s, "N", up, wz0, wz0 + 1.85, 1.75, -hv, M_CREAM, M_GLASS, M_DARK, 0.22, fast=True)
    # Grundschule entrance sign on courtyard building
    lr_sc = LocalRot(fr, 2461.7, -9319.2, 176.2)
    _, _, yb_sc = lr_sc.min_max_h(-8.0, 8.0, -5.0, 5.0)
    add_sign_plate(ab, lr_sc.pt(0.0, -5.75, yb_sc + 3.6), -lr_sc.ev, lr_sc.ez, 5.2, 1.15, "harleshausen_schule", M_ATLAS, M_DARK)

    # --- C. Triangular Village Plaza & Sidewalk NVV Bus Shelter (strictly >=6.5m off live roads!) ---
    # Road check verified: Karlshafener Strasse runs (2558.3,-9343.6)->(2552.9,-9319.6)->(2537.6,-9252.5)
    # Wolfhager Strasse runs (2638.3,-9338.2)->(2603.2,-9349.7)->(2579.2,-9357.8)->(2563.3,-9364.1)
    # So east of Karlshafener Strasse around (2568, -9305) is a spacious dry pedestrian apron (+13.3m clear of road!)
    lr_pl = LocalRot(fr, 2566.0, -9306.0, 15.0)
    ym_p, _, yb_p = lr_pl.min_max_h(-5.5, 5.5, -5.5, 5.5)
    lr_pl.box(ab, -5.2, 5.2, -5.2, 5.2, ym_p - 3.0, yb_p + 0.14, M_CONC, M_COBBLE, 3.2)
    # Historic Harleshausen sandstone fountain/obelisk & B 251 district welcome sign
    add_stone_fountain(ab, fr, 2567.0, -9304.0, rad=1.85)
    # Clean NVV Bus Shelter on sidewalk edge (2563.5, -9317.5 -> +9.0m clear of Karlshafener Str & +36m off Wolfhager Str!)
    lr_bus = LocalRot(fr, 2563.5, -9317.5, -77.0)
    ym_bu, _, yb_bu = lr_bus.min_max_h(-2.4, 2.4, -1.2, 1.2)
    lr_bus.box(ab, -2.5, 2.5, -1.2, 1.2, ym_bu - 2.5, yb_bu + 0.14, M_CONC, M_COBBLE, 2.0)
    for pu in (-2.1, 0.0, 2.1):
        ab.add_beam(lr_bus.pt(pu, -0.95, yb_bu + 0.12), lr_bus.pt(pu, -0.95, yb_bu + 2.65), 0.12, 0.12, M_DARK)
    # Rear glass windbreak & cantilevered dark-metal roof canopy
    lr_bus.box(ab, -2.15, 2.15, -1.00, -0.90, yb_bu + 0.45, yb_bu + 2.45, M_GLASS, M_DARK, 2.0)
    lr_bus.box(ab, -2.55, 2.55, -1.25, 1.25, yb_bu + 2.58, yb_bu + 2.84, M_DARK, M_DARK, 2.5)
    # Wooden bench inside shelter
    lr_bus.box(ab, -1.6, 1.6, -0.82, -0.35, yb_bu + 0.48, yb_bu + 0.56, M_FW_DARK, M_FW_DARK, 2.0)
    add_sign_plate(ab, lr_bus.pt(0.0, 1.32, yb_bu + 2.74), lr_bus.ev, lr_bus.ez, 3.6, 0.56, "nvv_bus_harleshausen", M_ATLAS, M_DARK)

    # --- D. Hero Wolfhager Strasse Commercial Corner Blocks (Bakery + Pharmacy + B 251 Sign) ---
    # Exact HVBG buildings framing the Wolfhager Strasse / Karlshafener Strasse junction!
    corner_specs = [
        (2568.8, -9333.6, 18.0, 10.5, 103.1, "shop_baeckerei"),
        (2585.3, -9338.4, 14.8,  9.7,  11.6, "shop_apotheke"),
        (2610.1, -9320.6, 16.0, 12.9,-169.7, "harleshausen_b251"),
    ]
    for cx, cz, lu, lv, deg, sign_k in corner_specs:
        o_stub = {"cx": cx, "cz": cz, "lu": lu, "lv": lv, "deg": deg, "h_med": 10.5, "h_max": 13.5, "area": lu * lv}
        add_kassel_urban_block(ab, fr, o_stub, rng, has_shop=True, has_balcony=True, skirt=5.5)
        lr_c = LocalRot(fr, cx, cz, deg if lu >= lv else deg + 90.0)
        hv = min(lu, lv) * 0.5
        _, _, y_c = lr_c.min_max_h(-5.0, 5.0, -hv, hv)
        add_sign_plate(ab, lr_c.pt(0.0, hv + 0.14, y_c + 3.15), lr_c.ev, lr_c.ez, 5.6, 0.88, sign_k, M_ATLAS, M_DARK)
        add_sign_plate(ab, lr_c.pt(0.0, -hv - 0.14, y_c + 3.15), -lr_c.ev, lr_c.ez, 5.6, 0.88, sign_k, M_ATLAS, M_DARK)

    # --- E. Surrounding Real HVBG LoD2 Kassel-Harleshausen-West Urban Blocks ---
    hero_pts = [
        (2511.1, -9257.4, 16.5), (2519.7, -9248.4, 9.0), (2522.7, -9262.9, 8.0),
        (2452.1, -9243.6, 22.0), (2424.5, -9264.7, 19.0), (2425.5, -9295.6, 19.0),
        (2461.7, -9319.2, 15.0), (2568.8, -9333.6, 11.0), (2585.3, -9338.4, 10.0),
        (2610.1, -9320.6, 11.0), (2566.0, -9306.0, 9.5), (2563.5, -9317.5, 6.5),
    ]
    cands = [o for o in ALL_OBBS["kassel_nw"] if in_mask(o, mask) and o["area"] >= 46.0]
    cands.sort(key=lambda x: -x["area"])
    placed = []
    for o in cands:
        if len(placed) >= 52:
            break
        if any(math.hypot(o["cx"] - hx, o["cz"] - hz) < hr for hx, hz, hr in hero_pts):
            continue
        if any(math.hypot(o["cx"] - px, o["cz"] - pz) < 7.5 for px, pz in placed):
            continue
        add_kassel_urban_block(ab, fr, o, rng, has_shop=(o["cz"] < -9315 and rng.random() < 0.35),
                               has_balcony=(o["area"] >= 95.0), skirt=5.5)
        placed.append((o["cx"], o["cz"]))

    print(f"[BUILD] Kassel-Harleshausen-West: 45.4m Stone Church + Solar Grundschule + NVV Bus & Plaza + {len(placed)} urban blocks")
    return export_w38_glb(ab, mats, "Kassel_Harleshausen_West_Jungfernkopf", stem)


def main():
    r1 = build_neukirchen()
    r2 = build_malsfeld()
    r3 = build_kassel_harleshausen_west()
    print("\n=== WAVE 38 BUILD COMPLETE ===")
    for nm, (tr, kb) in [
        ("neukirchen_knuell_marktplatz", r1),
        ("malsfeld_brauerei_fulda", r2),
        ("kassel_harleshausen_west_jungfernkopf", r3),
    ]:
        print(f"  {nm:42s}: {tr:6d} tris | {kb:7.1f} KB")


if __name__ == "__main__":
    main()
