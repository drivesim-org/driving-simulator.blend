#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 44 Modular 3D Architectural Builder (Blender 5.x headless):
  1. voehl_martinskirche_synagoge.glb          (Voehl / Edersee: Martinskirche, 1827 Synagoge, Rathaus Voehl)
  2. bad_arolsen_mengeringhausen_st_georg.glb  (Mengeringhausen: 48.5m St. Georg Rhenish Helm + Altes Rathaus)
  3. bad_wildungen_reinhardshausen_kurpark.glb (Reinhardshausen Kurpark: Wandelhalle copper dome + tensile pavilion + Jugendstil villas)

Every GLB <= 3.45 MB, baseline JPEG/PNG only, 0 Draco, 0 WebP, 0 stick-trees, 0 static cars, 0 Cyrillic.
Run under: flock /tmp/drivesim_blender.lock nice -n 15 blender --background --python-exit-code 1 --python build_kassel_wave44.py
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

from wave44_common import (
    OBBS_JSON, ANCHORS, MASKS,
    M_CREAM, M_OCHRE, M_PEACH, M_GOLD_ST, M_BUFF_ST, M_RED_ST,
    M_FW_CRIM, M_FW_DARK, M_RSLATE, M_RTILE, M_COPPER, M_COBBLE,
    M_CONC, M_TENSILE, M_GLASS, M_DARK, M_GOLD, M_WATER, M_GARDEN, M_ATLAS,
    clear_scene, make_w44_materials, ArchBuilder, LocalFrame, LocalRot,
    terrain_h, add_recessed_window, add_sign_plate, add_gabled_roof,
    add_hipped_roof, add_waldeck_house, add_jugendstil_spa_villa, export_w44_glb,
)

with open(OBBS_JSON, "r") as _of:
    ALL_OBBS = json.load(_of)


def in_mask(o, mask):
    return (mask["minX"] <= o["cx"] <= mask["maxX"]
            and mask["minZ"] <= o["cz"] <= mask["maxZ"])


def add_ridge_turret(ab, lr, uc, vc, y_base, radius=1.20, height=5.4):
    p0 = lr.pt(uc, vc, y_base - 0.6)
    p1 = lr.pt(uc, vc, y_base + height * 0.42)
    ab.add_textured_cyl(p0, p1, radius, radius * 0.94, 8, M_RSLATE, M_RSLATE, 2.0, smooth=False)
    p2 = lr.pt(uc, vc, y_base + height * 0.68)
    ab.add_textured_cyl(p1, p2, radius * 0.72, radius * 0.72, 8, M_DARK, M_RSLATE, 1.8, smooth=False)
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0
        ox, oy = math.cos(ang) * radius * 0.84, math.sin(ang) * radius * 0.84
        ab.add_beam(p1 + Vector((ox, oy, 0.0)), p2 + Vector((ox, oy, 0.0)), 0.14, 0.14, M_BUFF_ST)
    prof = [(radius * 0.96, 0.0), (radius * 1.08, 0.55), (radius * 0.58, 1.25), (radius * 0.20, 2.05), (0.04, 2.75)]
    ab.add_lathe(p2, prof, 10, M_COPPER, 2.0, smooth=True)
    ab.add_cyl(p2 + Vector((0, 0, 2.70)), p2 + Vector((0, 0, 3.65)), 0.05, 0.03, 6, M_GOLD)


# ============================================================================
# 1. VOEHL (EDERSEE / B 252) — Ev. Martinskirche + 1827 Synagoge + Rathaus Voehl
# ============================================================================
def build_voehl():
    stem = "voehl_martinskirche_synagoge"
    clear_scene()
    mats = make_w44_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    fr = LocalFrame(ax, az, "voehl")
    rng = random.Random(44101)

    # --- A. Hilltop Ev. Martinskirche Voehl (Kirchweg 8, y=309.3m!) ---
    # Tower (-31863.7, 5233.9, 8.0x6.6, h=23.8m), Nave (-31847.9, 5230.5, 23.6x17.5, deg=-12.0)
    lr_ch = LocalRot(fr, -31847.9, 5230.5, -12.0)
    ym_c, _, yb_c = lr_ch.min_max_h(-21.0, 14.0, -10.5, 10.5)
    # Stone churchyard terrace overlooking town (-8m hillside skirt!)
    lr_ch.box(ab, -22.0, 14.5, -11.5, 11.5, ym_c - 8.0, yb_c + 0.55, M_BUFF_ST, M_COBBLE, 4.2)

    # Stone Hall Nave (u in [-11.5..11.5], v in [-7.6..7.6], eave=9.4m, ridge=16.0m)
    lr_ch.box(ab, -11.5, 11.5, -7.6, 7.6, ym_c - 7.0, yb_c + 9.4, M_BUFF_ST, M_RSLATE, 4.2)
    lr_ch.box(ab, -11.7, 11.7, -7.8, 7.8, ym_c - 7.0, yb_c + 2.4, M_RED_ST, M_RED_ST, 3.8)
    add_gabled_roof(ab, lr_ch, 11.5, 7.6, yb_c + 9.4, 6.6, M_RSLATE, M_BUFF_ST, 0.52)
    for k in range(5):
        u_b = -9.6 + k * 4.8
        for sgn in (-1.0, 1.0):
            lr_ch.box(ab, u_b - 0.45, u_b + 0.45, sgn * 7.5, sgn * 8.4, ym_c - 6.0, yb_c + 8.6, M_RED_ST, M_BUFF_ST, 3.0)
        if k < 4:
            u_w = u_b + 2.4
            add_recessed_window(ab, lr_ch, "S", u_w, yb_c + 2.8, yb_c + 7.8, 1.65,  7.6, M_RED_ST, M_GLASS, M_BUFF_ST, 0.30, fast=False)
            add_recessed_window(ab, lr_ch, "N", u_w, yb_c + 2.8, yb_c + 7.8, 1.65, -7.6, M_RED_ST, M_GLASS, M_BUFF_ST, 0.30, fast=False)
    add_recessed_window(ab, lr_ch, "E", -2.2, yb_c + 2.8, yb_c + 7.8, 1.6, 11.5, M_RED_ST, M_GLASS, M_BUFF_ST, 0.30, fast=False)
    add_recessed_window(ab, lr_ch, "E",  2.2, yb_c + 2.8, yb_c + 7.8, 1.6, 11.5, M_RED_ST, M_GLASS, M_BUFF_ST, 0.30, fast=False)

    # West Stone Bell Tower (u = -15.6 -> world (-31863.7, 5233.9), h=25.8m!)
    tu, tv, ht = -15.6, 0.2, 3.65
    lr_ch.box(ab, tu - ht, tu + ht, tv - ht, tv + ht, ym_c - 7.5, yb_c + 15.8, M_BUFF_ST, M_RSLATE, 4.0)
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            lr_ch.box(ab, tu + su * (ht - 0.48), tu + su * (ht + 0.14),
                      tv + sv * (ht - 0.48), tv + sv * (ht + 0.14),
                      ym_c - 7.0, yb_c + 15.8, M_RED_ST, M_RED_ST, 2.8)
    for fn, fc, pc in [("N", tv - ht, tu), ("S", tv + ht, tu), ("W", tu - ht, tv)]:
        add_recessed_window(ab, lr_ch, fn, pc, yb_c + 9.2, yb_c + 12.2, 1.35, fc, M_RED_ST, M_DARK, M_BUFF_ST, 0.28, fast=True)
    # 4 gilded clocks cleanly above belfry windows
    for nv, pt_c in [
        (-lr_ch.ev, lr_ch.pt(tu, tv - ht - 0.06, yb_c + 14.0)),
        ( lr_ch.ev, lr_ch.pt(tu, tv + ht + 0.06, yb_c + 14.0)),
        (-lr_ch.eu, lr_ch.pt(tu - ht - 0.06, tv, yb_c + 14.0)),
        ( lr_ch.eu, lr_ch.pt(tu + ht + 0.06, tv, yb_c + 14.0)),
    ]:
        add_sign_plate(ab, pt_c, nv, lr_ch.ez, 2.0, 2.0, "clock_gold", M_ATLAS, M_DARK)
    # Steep octagonal dark-slate Waldeck spire reaching h=26.8m + golden cross!
    p_sp = lr_ch.pt(tu, tv, yb_c + 15.7)
    ab.add_lathe(p_sp, [(3.95, 0.0), (2.85, 2.4), (1.75, 6.2), (0.65, 9.6), (0.04, 11.4)], 8, M_RSLATE, 2.8, smooth=False)
    ab.add_cyl(p_sp + Vector((0, 0, 11.2)), p_sp + Vector((0, 0, 13.0)), 0.06, 0.03, 6, M_GOLD)
    ab.add_beam(p_sp + Vector((-0.55, 0.0, 12.4)), p_sp + Vector((0.55, 0.0, 12.4)), 0.08, 0.08, M_GOLD)

    # --- B. Restored Neoclassical 1827 Synagoge Voehl (Mittelgasse 9: -31794.3, 5165.9, 15.8x9.6, deg=49.5) ---
    lr_sy = LocalRot(fr, -31794.3, 5165.9, 49.5)
    ym_s, _, yb_s = lr_sy.min_max_h(-8.0, 8.0, -5.0, 5.0)
    lr_sy.box(ab, -8.0, 8.0, -5.0, 5.0, ym_s - 5.5, yb_s + 2.2, M_BUFF_ST, M_COBBLE, 3.8)
    lr_sy.box(ab, -8.0, 8.0, -5.0, 5.0, yb_s + 2.15, yb_s + 8.6, M_CREAM, M_RTILE, 4.0)
    # Neoclassical timber pilasters along both long sanctuary walls
    for pu in (-7.9, -4.0, 0.0, 4.0, 7.9):
        for sgn in (-1.0, 1.0):
            lr_sy.box(ab, pu - 0.22, pu + 0.22, sgn * 4.92, sgn * 5.14, yb_s + 2.1, yb_s + 8.65, M_FW_DARK, M_FW_DARK, 2.4)
    add_hipped_roof(ab, lr_sy, 8.0, 5.0, yb_s + 8.6, 4.4, M_RTILE, 2.8, 0.48)
    for u_w in (-5.8, -2.0, 2.0, 5.8):
        add_recessed_window(ab, lr_sy, "S", u_w, yb_s + 3.2, yb_s + 7.2, 1.35,  5.0, M_BUFF_ST, M_GLASS, M_DARK, 0.24, fast=False)
        add_recessed_window(ab, lr_sy, "N", u_w, yb_s + 3.2, yb_s + 7.2, 1.35, -5.0, M_BUFF_ST, M_GLASS, M_DARK, 0.24, fast=False)
    add_recessed_window(ab, lr_sy, "W", 0.0, yb_s + 0.5, yb_s + 3.8, 1.85, -8.0, M_BUFF_ST, M_DARK, M_BUFF_ST, 0.28, fast=True)
    add_recessed_window(ab, lr_sy, "W", 0.0, yb_s + 4.8, yb_s + 7.4, 1.85, -8.0, M_BUFF_ST, M_GLASS, M_DARK, 0.24, fast=False)
    add_recessed_window(ab, lr_sy, "E", 0.0, yb_s + 3.4, yb_s + 7.2, 1.70,  8.0, M_BUFF_ST, M_GLASS, M_DARK, 0.24, fast=False)
    add_sign_plate(ab, lr_sy.pt(0.0, 5.18, yb_s + 2.45), lr_sy.ev, lr_sy.ez, 5.6, 0.84, "voehl_synagoge", M_ATLAS, M_DARK)

    # --- C. Rathaus Voehl (-31899.3, 5205.3, 17.5x10.3, deg=8.8, hM=18.2m) ---
    lr_rh = LocalRot(fr, -31899.3, 5205.3, 8.8)
    ym_r, _, yb_r = lr_rh.min_max_h(-8.8, 8.8, -5.4, 5.4)
    lr_rh.box(ab, -8.8, 8.8, -5.4, 5.4, ym_r - 6.0, yb_r + 3.4, M_RED_ST, M_BUFF_ST, 4.0)
    lr_rh.box(ab, -9.0, 9.0, -5.6, 5.6, yb_r + 3.35, yb_r + 10.6, M_FW_CRIM, M_RTILE, 4.0)
    add_gabled_roof(ab, lr_rh, 9.0, 5.6, yb_r + 10.6, 5.2, M_RTILE, M_FW_CRIM, 0.50)
    add_ridge_turret(ab, lr_rh, 0.0, 0.0, yb_r + 15.5, radius=1.18, height=5.2)
    for fl in range(3):
        wz0 = yb_r + (0.85 if fl == 0 else 4.1 + (fl - 1) * 3.0)
        for u_w in (-6.4, -3.2, 0.0, 3.2, 6.4):
            add_recessed_window(ab, lr_rh, "S", u_w, wz0, wz0 + 1.60, 1.25, 5.6 if fl > 0 else 5.4, M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
            add_recessed_window(ab, lr_rh, "N", u_w, wz0, wz0 + 1.60, 1.25, -(5.6 if fl > 0 else 5.4), M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
        add_recessed_window(ab, lr_rh, "E", 0.0, wz0, wz0 + 1.60, 1.25, 9.0 if fl > 0 else 8.8, M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
        add_recessed_window(ab, lr_rh, "W", 0.0, wz0, wz0 + 1.60, 1.25, -(9.0 if fl > 0 else 8.8), M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
    add_sign_plate(ab, lr_rh.pt(0.0, 5.72, yb_r + 3.65), lr_rh.ev, lr_rh.ez, 6.4, 0.92, "voehl_rathaus", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_rh.pt(0.0, -5.72, yb_r + 3.65), -lr_rh.ev, lr_rh.ez, 6.4, 0.92, "voehl_rathaus", M_ATLAS, M_DARK)

    # --- D. Surrounding Real HVBG Waldeck Village Fachwerk Houses ---
    hero_pts = [
        (-31863.7, 5233.9, 10.5), (-31847.9, 5230.5, 15.5),
        (-31794.3, 5165.9, 11.0), (-31899.3, 5205.3, 12.5),
    ]
    cands = [o for o in ALL_OBBS["voehl"] if in_mask(o, mask) and o["area"] >= 42.0]
    cands.sort(key=lambda x: -x["area"])
    placed = []
    for o in cands:
        if len(placed) >= 56:
            break
        if any(math.hypot(o["cx"] - hx, o["cz"] - hz) < hr for hx, hz, hr in hero_pts):
            continue
        if any(math.hypot(o["cx"] - px, o["cz"] - pz) < 7.0 for px, pz in placed):
            continue
        add_waldeck_house(ab, fr, o, rng, fw_prob=0.68, slate_gable_prob=0.22, max_floors=3, skirt=6.0)
        placed.append((o["cx"], o["cz"]))

    print(f"[BUILD] Voehl: Martinskirche (26.8m) + 1827 Synagoge + Rathaus Voehl + {len(placed)} Waldeck houses")
    return export_w44_glb(ab, mats, "Voehl_Martinskirche_Synagoge", stem)


# ============================================================================
# 2. BAD AROLSEN-MENGERINGHAUSEN — 48.5m St. Georg (Rhenish Helm!) + Altes Rathaus
# ============================================================================
def build_mengeringhausen():
    stem = "bad_arolsen_mengeringhausen_st_georg"
    clear_scene()
    mats = make_w44_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    fr = LocalFrame(ax, az, "mengeringhausen")
    rng = random.Random(44202)

    # --- A. 1:1 Wikimedia-Accurate 48.5m 13th-c. Ev. Stadtkirche St. Georg (05_wiki_meng_kirche_1.jpg!) ---
    # West Tower (-28807.6, -12471.0, h=48.5m!), Hall Nave (-28794.5, -12472.8, h=29.6m), Choir (-28780.9, -12474.0)
    lr_ch = LocalRot(fr, -28794.5, -12472.8, -7.5)
    ym_c, _, yb_c = lr_ch.min_max_h(-20.0, 22.0, -11.0, 11.0)
    lr_ch.box(ab, -21.0, 22.0, -11.5, 11.5, ym_c - 6.0, yb_c + 0.35, M_GOLD_ST, M_COBBLE, 4.2)

    # Massive Gothic Hall Nave (u in [-9.2..9.2], v in [-8.4..8.4], eave=13.5m, steep dark-slate roof to 25.5m!)
    lr_ch.box(ab, -9.2, 9.2, -8.4, 8.4, ym_c - 6.0, yb_c + 13.5, M_GOLD_ST, M_RSLATE, 4.4)
    add_gabled_roof(ab, lr_ch, 9.2, 8.4, yb_c + 13.5, 11.5, M_RSLATE, M_GOLD_ST, 0.55)
    for k in range(4):
        u_b = -7.8 + k * 5.2
        for sgn in (-1.0, 1.0):
            lr_ch.box(ab, u_b - 0.55, u_b + 0.55, sgn * 8.3, sgn * 9.5, ym_c - 5.5, yb_c + 12.6, M_GOLD_ST, M_BUFF_ST, 3.2)
        if k < 3:
            u_w = u_b + 2.6
            add_recessed_window(ab, lr_ch, "S", u_w, yb_c + 3.4, yb_c + 11.4, 2.05,  8.4, M_BUFF_ST, M_GLASS, M_GOLD_ST, 0.36, fast=False)
            add_recessed_window(ab, lr_ch, "N", u_w, yb_c + 3.4, yb_c + 11.4, 2.05, -8.4, M_BUFF_ST, M_GLASS, M_GOLD_ST, 0.36, fast=False)
    # Eastern Gothic Choir (u in [9.0..19.5], v in [-5.8..5.8])
    lr_ch.box(ab, 9.0, 19.5, -5.8, 5.8, ym_c - 6.0, yb_c + 12.2, M_GOLD_ST, M_RSLATE, 4.2)
    add_hipped_roof(ab, lr_ch, 5.25, 5.8, yb_c + 12.2, 8.2, M_RSLATE, 3.2, 0.48, uc=14.25, vc=0.0)
    for u_c in (12.2, 16.4):
        add_recessed_window(ab, lr_ch, "S", u_c, yb_c + 3.2, yb_c + 10.4, 1.75,  5.8, M_BUFF_ST, M_GLASS, M_GOLD_ST, 0.34, fast=False)
        add_recessed_window(ab, lr_ch, "N", u_c, yb_c + 3.2, yb_c + 10.4, 1.75, -5.8, M_BUFF_ST, M_GLASS, M_GOLD_ST, 0.34, fast=False)
    add_recessed_window(ab, lr_ch, "E", 0.0, yb_c + 3.2, yb_c + 10.4, 2.0, 19.5, M_BUFF_ST, M_GLASS, M_GOLD_ST, 0.34, fast=False)

    # ICONIC 48.5m Golden-Sandstone West Tower with 4 Triangular Gables (Rheinischer Helm!) + Verdigris Clock Dials!
    tu, tv, ht = -13.4, 0.0, 5.15
    y_g0 = yb_c + 23.2  # Base of the 4 triangular sandstone gables
    y_g1 = yb_c + 28.8  # Apex of the 4 triangular sandstone gables
    lr_ch.box(ab, tu - ht, tu + ht, tv - ht, tv + ht, ym_c - 6.0, y_g0, M_GOLD_ST, M_RSLATE, 4.2)
    # Gothic pointed belfry sound openings directly below the 4 gables (1:1 match to 05_wiki!)
    for fn, fc, pc in [("S", tv + ht, tu), ("N", tv - ht, tu), ("W", tu - ht, tv)]:
        add_recessed_window(ab, lr_ch, fn, pc, yb_c + 18.0, yb_c + 22.0, 1.65, fc, M_BUFF_ST, M_DARK, M_GOLD_ST, 0.38, fast=True)
    # West recessed sandstone portal
    add_recessed_window(ab, lr_ch, "W", tv, yb_c + 0.3, yb_c + 4.8, 2.5, tu - ht, M_BUFF_ST, M_DARK, M_GOLD_ST, 0.38, fast=True)

    # 4 True 3D Triangular Sandstone Gables (Rhenish Helm!) on N, S, E, W tower faces!
    gt = 0.45
    # S gable (+v) & N gable (-v)
    for sgn in (-1.0, 1.0):
        vf = tv + sgn * ht
        vb = tv + sgn * (ht - gt)
        a = lr_ch.pt(tu - ht, vf, y_g0); b = lr_ch.pt(tu + ht, vf, y_g0); c = lr_ch.pt(tu, vf, y_g1)
        if sgn > 0:
            ab.add_tri(a, b, c, [(0, 0), (2.4, 0), (1.2, 1.4)], M_GOLD_ST)
        else:
            ab.add_tri(b, a, c, [(0, 0), (2.4, 0), (1.2, 1.4)], M_GOLD_ST)
        # Verge trim coping stone along gable slopes
        ab.add_beam(a, c, 0.38, 0.32, M_BUFF_ST)
        ab.add_beam(b, c, 0.38, 0.32, M_BUFF_ST)
    # W gable (-u) & E gable (+u)
    for sgn in (-1.0, 1.0):
        uf = tu + sgn * ht
        a = lr_ch.pt(uf, tv - ht, y_g0); b = lr_ch.pt(uf, tv + ht, y_g0); c = lr_ch.pt(uf, tv, y_g1)
        if sgn < 0:
            ab.add_tri(b, a, c, [(0, 0), (2.4, 0), (1.2, 1.4)], M_GOLD_ST)
        else:
            ab.add_tri(a, b, c, [(0, 0), (2.4, 0), (1.2, 1.4)], M_GOLD_ST)
        ab.add_beam(a, c, 0.38, 0.32, M_BUFF_ST)
        ab.add_beam(b, c, 0.38, 0.32, M_BUFF_ST)

    # Circular verdigris-green gilded clocks centered RIGHT INSIDE the 4 triangular gables (1:1 match to 05_wiki!)
    yc = yb_c + 25.4
    add_sign_plate(ab, lr_ch.pt(tu, tv + ht + 0.08, yc),  lr_ch.ev, lr_ch.ez, 2.2, 2.2, "clock_verdigris", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_ch.pt(tu, tv - ht - 0.08, yc), -lr_ch.ev, lr_ch.ez, 2.2, 2.2, "clock_verdigris", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_ch.pt(tu - ht - 0.08, tv, yc), -lr_ch.eu, lr_ch.ez, 2.2, 2.2, "clock_verdigris", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_ch.pt(tu + ht + 0.08, tv, yc),  lr_ch.eu, lr_ch.ez, 2.2, 2.2, "clock_verdigris", M_ATLAS, M_DARK)

    # Towering Concave-Flared 8-Sided Dark-Slate Rhenish Helm Spire (starting cleanly from y_g0 -> 48.5m!)
    p_rh = lr_ch.pt(tu, tv, y_g0)
    # 4 diagonal slate valleys + tall concave-tapered octagonal needle spire
    ab.add_lathe(p_rh, [
        (5.50, 0.0), (4.20, 4.8), (3.15, 8.8), (2.10, 14.5), (1.10, 20.0), (0.35, 24.0), (0.04, 25.6)
    ], 8, M_RSLATE, 3.0, smooth=False)
    # Gilded cross & weathervane rooster at 48.8m..51.6m!
    ab.add_cyl(p_rh + Vector((0, 0, 25.3)), p_rh + Vector((0, 0, 28.4)), 0.08, 0.04, 6, M_GOLD)
    ab.add_beam(p_rh + Vector((-0.85, 0.0, 27.3)), p_rh + Vector((0.85, 0.0, 27.3)), 0.11, 0.11, M_GOLD)
    add_sign_plate(ab, lr_ch.pt(tu, tv + ht + 0.10, yb_c + 4.0), lr_ch.ev, lr_ch.ez, 5.8, 0.86, "meng_st_georg", M_ATLAS, M_DARK)

    # --- B. 16th-c. Altes Rathaus Mengeringhausen (-28747.7, -12473.1, 20.2x12.1, deg=-0.5, h=17.5m) ---
    lr_rh = LocalRot(fr, -28747.7, -12473.1, -0.5)
    ym_r, _, yb_r = lr_rh.min_max_h(-10.2, 10.2, -6.2, 6.2)
    lr_rh.box(ab, -10.2, 10.2, -6.2, 6.2, ym_r - 5.5, yb_r + 3.5, M_RED_ST, M_BUFF_ST, 3.8)
    lr_rh.box(ab, -10.45, 10.45, -6.45, 6.45, yb_r + 3.45, yb_r + 10.6, M_FW_CRIM, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr_rh, 10.45, 6.45, yb_r + 10.6, 5.8, M_RSLATE, M_FW_CRIM, 0.54)
    add_ridge_turret(ab, lr_rh, 0.0, 0.0, yb_r + 16.1, radius=1.28, height=5.8)
    for fl in range(3):
        wz0 = yb_r + (0.85 if fl == 0 else 4.15 + (fl - 1) * 3.05)
        for u_w in (-7.2, -3.6, 0.0, 3.6, 7.2):
            add_recessed_window(ab, lr_rh, "S", u_w, wz0, wz0 + 1.65, 1.30, 6.45 if fl > 0 else 6.2, M_CREAM, M_GLASS, M_DARK, 0.22, fast=False)
            add_recessed_window(ab, lr_rh, "N", u_w, wz0, wz0 + 1.65, 1.30, -(6.45 if fl > 0 else 6.2), M_CREAM, M_GLASS, M_DARK, 0.22, fast=False)
        for v_w in (-2.8, 2.8):
            add_recessed_window(ab, lr_rh, "E", v_w, wz0, wz0 + 1.65, 1.25, 10.45 if fl > 0 else 10.2, M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
            add_recessed_window(ab, lr_rh, "W", v_w, wz0, wz0 + 1.65, 1.25, -(10.45 if fl > 0 else 10.2), M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
    add_sign_plate(ab, lr_rh.pt(0.0, 6.58, yb_r + 3.75), lr_rh.ev, lr_rh.ez, 6.8, 0.96, "meng_rathaus", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_rh.pt(0.0, -6.58, yb_r + 3.75), -lr_rh.ev, lr_rh.ez, 6.8, 0.96, "meng_rathaus", M_ATLAS, M_DARK)

    # --- C. Surrounding Real HVBG Walled-Altstadt Waldeck 3D Fachwerk Townhouses ---
    hero_pts = [
        (-28807.6, -12471.0, 12.0), (-28794.5, -12472.8, 15.0),
        (-28780.9, -12474.0, 11.5), (-28775.5, -12473.1, 8.0),
        (-28747.7, -12473.1, 14.0),
    ]
    cands = [o for o in ALL_OBBS["mengeringhausen"] if in_mask(o, mask) and o["area"] >= 46.0]
    cands.sort(key=lambda x: -x["area"])
    placed = []
    for o in cands:
        if len(placed) >= 58:
            break
        if any(math.hypot(o["cx"] - hx, o["cz"] - hz) < hr for hx, hz, hr in hero_pts):
            continue
        if any(math.hypot(o["cx"] - px, o["cz"] - pz) < 6.8 for px, pz in placed):
            continue
        add_waldeck_house(ab, fr, o, rng, fw_prob=0.72, slate_gable_prob=0.38, max_floors=3, skirt=5.5)
        placed.append((o["cx"], o["cz"]))

    print(f"[BUILD] Mengeringhausen: 48.5m St. Georg (Rhenish Helm) + 16th-c. Altes Rathaus + {len(placed)} Altstadt Fachwerk houses")
    return export_w44_glb(ab, mats, "Bad_Arolsen_Mengeringhausen_St_Georg", stem)


# ============================================================================
# 3. BAD WILDUNGEN-REINHARDSHAUSEN — Kurpark Wandelhalle (Copper Rotunda + Tensile Tent) & Jugendstil Spa
# ============================================================================
def build_reinhardshausen():
    stem = "bad_wildungen_reinhardshausen_kurpark"
    clear_scene()
    mats = make_w44_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    fr = LocalFrame(ax, az, "reinhardshausen")
    rng = random.Random(44303)

    # --- A. 1:1 Wikimedia & Satellite-Matched Wandelhalle & Quellenhaus Reinhardshausen (Quellenstr. 43) ---
    # Exact OBB: (-22318.3, 15847.0, 78.2x71.1, deg=-40.1, y=321.7m) — matching 06_wiki & 03_sat!
    lr_wh = LocalRot(fr, -22318.3, 15847.0, -40.1)
    ym_w, _, yb_w = lr_wh.min_max_h(-32.0, 32.0, -28.0, 28.0)
    # Curved stone spa promenade terrace plinth
    lr_wh.box(ab, -32.0, 32.0, -24.0, 24.0, ym_w - 6.0, yb_w + 0.45, M_BUFF_ST, M_COBBLE, 4.4)
    # Lush sunken oval inner Kurpark courtyard garden + central mineral spring fountain (visible in 03_sat!)
    lr_wh.box(ab, -10.5, 11.5, -9.5, 9.5, yb_w + 0.40, yb_w + 0.56, M_GARDEN, M_GARDEN, 3.0)
    p_ft = lr_wh.pt(1.0, 0.0, yb_w + 0.50)
    ab.add_textured_cyl(p_ft, p_ft + Vector((0, 0, 0.72)), 3.8, 3.9, 14, M_BUFF_ST, M_WATER, 2.5, smooth=True)
    ab.add_textured_cyl(p_ft + Vector((0, 0, 0.65)), p_ft + Vector((0, 0, 2.45)), 0.48, 0.28, 10, M_BUFF_ST, M_GOLD, 2.0, smooth=True)
    ab.add_lathe(p_ft + Vector((0, 0, 2.40)), [(0.35, 0.0), (0.85, 0.30), (0.18, 0.65), (0.04, 1.0)], 10, M_COPPER, 1.5, smooth=True)

    # Glass-and-Dark-Slate Wandelhalle Colonnade Wings framing the inner garden courtyard (h=5.2m!)
    colonnade_wings = [
        (-28.0, 28.0, -21.0, -11.5),  # North-West glazed promenade gallery
        (-28.0, -12.0, -11.5, 20.0),  # West rotunda promenade wing
        ( 12.5,  28.0, -11.5, 20.0),  # East tensile-pavilion & mineral-spring hall wing
        (-12.0,  12.5,  11.0, 20.0),  # South Kurpark entrance loggia facing lawn!
    ]
    for u0, u1, v0, v1 in colonnade_wings:
        # Floor-to-ceiling tinted glass promenade walls recessed slightly behind dark-metal slender columns
        lr_wh.box(ab, u0 + 0.4, u1 - 0.4, v0 + 0.4, v1 - 0.4, yb_w + 0.42, yb_w + 4.35, M_GLASS, M_CONC, 3.6)
        # Signature broad dark-slate cantilevered architectural roof fascia (1:1 match to 06_wiki!)
        lr_wh.box(ab, u0 - 0.5, u1 + 0.5, v0 - 0.5, v1 + 0.5, yb_w + 4.30, yb_w + 5.35, M_DARK, M_CONC, 4.0)
        # Rhythmic architectural perimeter columns & crisp vertical curtain-wall mullions (matching 06_wiki!)
        n_col = max(4, int((u1 - u0) / 3.2))
        for k in range(n_col + 1):
            cu = u0 + (u1 - u0) * (k / n_col)
            ab.add_beam(lr_wh.pt(cu, v0 + 0.15, yb_w + 0.42), lr_wh.pt(cu, v0 + 0.15, yb_w + 4.35), 0.18, 0.18, M_DARK)
            ab.add_beam(lr_wh.pt(cu, v1 - 0.15, yb_w + 0.42), lr_wh.pt(cu, v1 - 0.15, yb_w + 4.35), 0.18, 0.18, M_DARK)
        n_side = max(3, int((v1 - v0) / 3.2))
        for k in range(n_side + 1):
            cv = v0 + (v1 - v0) * (k / n_side)
            ab.add_beam(lr_wh.pt(u0 + 0.15, cv, yb_w + 0.42), lr_wh.pt(u0 + 0.15, cv, yb_w + 4.35), 0.18, 0.18, M_DARK)
            ab.add_beam(lr_wh.pt(u1 - 0.15, cv, yb_w + 0.42), lr_wh.pt(u1 - 0.15, cv, yb_w + 4.35), 0.18, 0.18, M_DARK)
        # Horizontal mid-transom glazing bar
        lr_wh.box(ab, u0 + 0.30, u1 - 0.30, v0 + 0.30, v1 - 0.30, yb_w + 2.65, yb_w + 2.78, M_DARK, M_DARK, 3.0)

    # 1) SIGNATURE WEST CONICAL PATINATED GREEN-COPPER RADIAL-SEAM ROTUNDA DOME (1:1 match to 06_wiki!)
    p_dome = lr_wh.pt(-19.5, 4.0, yb_w + 5.30)
    ab.add_lathe(p_dome, [(12.6, 0.0), (8.2, 2.3), (3.8, 4.4), (1.35, 5.45)], 20, M_COPPER, 3.2, smooth=True)
    # 16 crisp radial standing-seam copper ribs meeting the skylight oculus crown!
    for k in range(16):
        ang = 2.0 * math.pi * k / 16.0
        p_rim = p_dome + Vector((math.cos(ang) * 12.6, math.sin(ang) * 12.6, 0.05))
        p_cap = p_dome + Vector((math.cos(ang) * 1.35, math.sin(ang) * 1.35, 5.48))
        ab.add_beam(p_rim, p_cap, 0.14, 0.18, M_DARK)
    # Elevated glazed lantern oculus crown & copper dome button
    ab.add_textured_cyl(p_dome + Vector((0, 0, 5.40)), p_dome + Vector((0, 0, 6.25)), 1.45, 1.45, 16, M_GLASS, M_COPPER, 2.0, smooth=True)
    ab.add_lathe(p_dome + Vector((0, 0, 6.20)), [(1.60, 0.0), (1.10, 0.45), (0.04, 0.85)], 16, M_COPPER, 2.0, smooth=True)

    # 2) SIGNATURE EAST WHITE TENSILE-MEMBRANE CONICAL PAVILION CANOPY (1:1 match to 03_sat & 06_wiki!)
    p_tent = lr_wh.pt(19.5, 6.0, yb_w + 5.30)
    ab.add_lathe(p_tent, [(9.2, 0.0), (5.8, 1.4), (2.8, 3.4), (0.95, 5.6), (0.06, 7.2)], 16, M_TENSILE, 3.0, smooth=True)
    # Dark structural steel tension A-frame masts around tensile peak
    for k in range(4):
        ang = 2.0 * math.pi * k / 4.0 + math.pi * 0.25
        ab.add_beam(p_tent + Vector((math.cos(ang) * 9.0, math.sin(ang) * 9.0, 0.0)),
                    p_tent + Vector((0, 0, 7.6)), 0.18, 0.18, M_DARK)

    # Crisp Kurpark & Wandelhalle signage on S & W roof fascia facing the Kurpark lawn!
    add_sign_plate(ab, lr_wh.pt(-14.0, 20.62, yb_w + 4.82), lr_wh.ev, lr_wh.ez, 10.5, 1.05, "reinh_kurpark", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_wh.pt(-28.62, 4.0, yb_w + 4.82), -lr_wh.eu, lr_wh.ez, 9.6, 1.00, "reinh_wandel", M_ATLAS, M_DARK)

    # --- B. Historic Red-Tiled Quellenhaus / Kurpark Villa (cleanly outside Wandelhalle rotunda!) ---
    o_qv = {"cx": -22292.0, "cz": 15898.0, "lu": 24.1, "lv": 12.1, "deg": -175.8, "h_med": 9.5, "h_max": 12.2, "area": 292.0}
    add_jugendstil_spa_villa(ab, fr, o_qv, rng, skirt=6.5)

    # --- C. Grand Bad Wildungen Jugendstil Spa Hotels & Clinics along Quellenstrasse ---
    hero_pts = [(-22318.3, 15847.0, 42.0), (-22292.0, 15898.0, 16.0)]
    cands = [o for o in ALL_OBBS["reinhardshausen"] if in_mask(o, mask) and o["area"] >= 45.0]
    cands.sort(key=lambda x: -x["area"])
    placed = []
    for o in cands:
        if len(placed) >= 28:
            break
        # Transform building center + bounding radius into Wandelhalle local frame -> guarantee ZERO overlap with Wandelhalle or copper dome!
        dx, dz = o["cx"] - (-22318.3), o["cz"] - 15847.0
        u_wh = dx * lr_wh.ux + dz * lr_wh.uz
        v_wh = dx * lr_wh.vx + dz * lr_wh.vz
        br = 0.5 * math.hypot(min(o["lu"], 48.0), min(o["lv"], 23.0))
        if abs(u_wh) < 33.5 + br and abs(v_wh) < 25.5 + br:
            continue
        if any(math.hypot(o["cx"] - hx, o["cz"] - hz) < hr for hx, hz, hr in hero_pts):
            continue
        if any(math.hypot(o["cx"] - px, o["cz"] - pz) < 9.5 for px, pz in placed):
            continue
        add_jugendstil_spa_villa(ab, fr, o, rng, skirt=6.5)
        placed.append((o["cx"], o["cz"]))

    # Add Kurhotel sign on the grandest Quellenstrasse spa hotel (-22472.8, 15884.7)
    lr_kh = LocalRot(fr, -22472.8, 15884.7, -45.3)
    _, _, yb_kh = lr_kh.min_max_h(-10.0, 10.0, -8.0, 8.0)
    add_sign_plate(ab, lr_kh.pt(0.0, 8.35, yb_kh + 3.2), lr_kh.ev, lr_kh.ez, 6.4, 0.92, "reinh_kurhotel", M_ATLAS, M_DARK)

    print(f"[BUILD] Bad Wildungen-Reinhardshausen: Wandelhalle (copper rotunda + tensile tent + courtyard) + {len(placed)+1} Jugendstil spa villas")
    return export_w44_glb(ab, mats, "Bad_Wildungen_Reinhardshausen_Kurpark", stem)


def main():
    r1 = build_voehl()
    r2 = build_mengeringhausen()
    r3 = build_reinhardshausen()
    print("\n=== WAVE 44 BUILD COMPLETE ===")
    for nm, (tr, kb) in [
        ("voehl_martinskirche_synagoge", r1),
        ("bad_arolsen_mengeringhausen_st_georg", r2),
        ("bad_wildungen_reinhardshausen_kurpark", r3),
    ]:
        print(f"  {nm:42s}: {tr:6d} tris | {kb:7.1f} KB")


if __name__ == "__main__":
    main()
