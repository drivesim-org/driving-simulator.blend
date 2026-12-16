#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 74 Hero Architectural Builder -- Lossetal/Hessisch Lichtenau, Eastern Ringgau, Burgwald B 252 & Diemel Valley:
  1. heli_fuerstenhagen_lossetal.glb
       - 1:1 1489/1791 Ev. Kirche Fuerstenhagen (two-material orange-clay nave roof + dark-slate 5/8 choir roof,
         massive stone West Tower with 1791 two-stage octagonal dark-slate Baroque belfry & bulbous Haube!) + B 7 sign + 38 houses!
  2. ringgau_roehrda_werra_meissner.glb
       - 1:1 1328/1600 Ev. Kirche Roehrda (medieval pointed-arch stone Kirchhoftor archway with hanging lantern,
         quarry-stone West Tower crowned by terracotta-red clay skirt -> dark-slate octagonal belfry -> terracotta-red Baroque
         bell cupola & terracotta lantern!) + historic Gutshof Roehrda manor + 36 Ringgau houses!
  3. burgwald_ernsthausen_b252.glb
       - 1:1 1912-13 Neo-Renaissance Ev.-Luth. Kirche Ernsthausen (crisp pure-white plaster, alternating oversized rusticated
         red-sandstone corner quoins, red-sandstone oculus & arched surrounds, dark-slate half-hipped roof, 4-story North-Choir
         tower with dark-slate belfry, octagonal white-clock story & soaring 8-sided needle spire!) + 38 Burgwald houses!
  4. trendelburg_deisel_diemel.glb
       - 1:1 1512/1736 Rosenapfelkirche Deisel (pale cream plaster, bold red-sandstone corner quoins, 5/8 Gothic choir,
         Wesersandstein stone-slab Mansard roofs, AND 1736 Baroque West Tower with three-tiered Haubenlaterne!) + B 83 sign + 38 houses!

Zero overlaps, zero Cyrillic, zero stick-trees, zero static vehicles.
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave74_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_CREAM, M_WHITE, M_OCHRE, M_QUARRY, M_REDSAND,
    M_FW_DARK, M_FW_RED, M_RSLATE, M_RCLAY, M_RBROWN,
    M_GLASS, M_DARK, M_TIMBER, M_COPPER, M_GOLD, M_CONC, M_ATLAS,
    clear_scene, make_w74_materials, ArchBuilder, LocalFrame, LocalRot,
    terrain_h, add_recessed_window, add_sign_plate, add_gabled_roof, add_hipped_roof,
    add_mansard_hip_roof, add_village_house, export_w74_glb,
)

with open(OBBS_JSON, "r") as _of:
    ALL_OBBS = json.load(_of)


def dedup_obbs(obbs, min_dist=6.6):
    out = []
    for o in sorted(obbs, key=lambda x: -x["area"]):
        if all(math.hypot(o["cx"] - p["cx"], o["cz"] - p["cz"]) >= min_dist for p in out):
            out.append(o)
    return out


def in_mask(cx, cz, m, pad=4.0):
    return m["minX"] + pad <= cx <= m["maxX"] - pad and m["minZ"] + pad <= cz <= m["maxZ"] - pad


def add_alternating_quoins(ab, lr, uc, vc, y0, y1, m_quoin, w_long=0.62, w_short=0.34, step=0.68):
    """Sculpts crisp 3D alternating rusticated sandstone corner quoins (Eckquaderung — 1:1 Ernsthausen/Deisel!)."""
    y = y0
    idx = 0
    while y + step <= y1 + 0.05:
        du = w_long if (idx % 2 == 0) else w_short
        dv = w_short if (idx % 2 == 0) else w_long
        lr.box(ab, uc - du * 0.5, uc + du * 0.5, vc - dv * 0.5, vc + dv * 0.5, y, min(y1, y + step - 0.05), m_quoin, m_quoin, 2.0)
        y += step
        idx += 1


def add_pointed_stone_arch(ab, lr, uc, vc, y0, arch_w, pier_h, arch_h, depth, m_stone, m_trim):
    """Medieval pointed-arch stone Kirchhoftor gateway with hanging black iron lantern (1:1 Roehrda!)."""
    hw = arch_w * 0.5
    pw = 1.2
    hd = depth * 0.5
    lr.box(ab, uc - hw - pw, uc - hw, vc - hd, vc + hd, y0 - 2.5, y0 + pier_h, m_stone, m_stone, 3.0)
    lr.box(ab, uc + hw, uc + hw + pw, vc - hd, vc + hd, y0 - 2.5, y0 + pier_h, m_stone, m_stone, 3.0)
    cy = y0 + pier_h
    top_y = cy + arch_h + 0.95
    segs = 8
    for i in range(segs):
        t0, t1 = i / segs, (i + 1) / segs
        a0, a1 = math.pi * t0, math.pi * t1
        # Pointed gothic arch profile (slightly peaked at center)
        u0_in = uc - hw * math.cos(a0); z0_in = cy + arch_h * (math.sin(a0) ** 0.78)
        u1_in = uc - hw * math.cos(a1); z1_in = cy + arch_h * (math.sin(a1) ** 0.78)
        u0_ou = uc - (hw + 0.65) * math.cos(a0); z0_ou = cy + (arch_h + 0.55) * (math.sin(a0) ** 0.78)
        u1_ou = uc - (hw + 0.65) * math.cos(a1); z1_ou = cy + (arch_h + 0.55) * (math.sin(a1) ** 0.78)
        ab.add_quad(lr.pt(u0_in, vc + hd + 0.03, z0_in), lr.pt(u1_in, vc + hd + 0.03, z1_in),
                    lr.pt(u1_ou, vc + hd + 0.03, z1_ou), lr.pt(u0_ou, vc + hd + 0.03, z0_ou), [(0, 0), (1, 0), (1, 1), (0, 1)], m_trim)
        ab.add_quad(lr.pt(u1_in, vc - hd - 0.03, z1_in), lr.pt(u0_in, vc - hd - 0.03, z0_in),
                    lr.pt(u0_ou, vc - hd - 0.03, z0_ou), lr.pt(u1_ou, vc - hd - 0.03, z1_ou), [(0, 0), (1, 0), (1, 1), (0, 1)], m_trim)
        ab.add_quad(lr.pt(u0_in, vc - hd, z0_in), lr.pt(u1_in, vc - hd, z1_in),
                    lr.pt(u1_in, vc + hd, z1_in), lr.pt(u0_in, vc + hd, z0_in), [(0, 0), (1, 0), (1, 1), (0, 1)], m_stone)
        ab.add_quad(lr.pt(u0_ou, vc + hd, z0_ou), lr.pt(u1_ou, vc + hd, z1_ou),
                    lr.pt(u1_ou, vc + hd, top_y), lr.pt(u0_ou, vc + hd, top_y), [(0, 0), (1, 0), (1, 1), (0, 1)], m_stone)
        ab.add_quad(lr.pt(u1_ou, vc - hd, z1_ou), lr.pt(u0_ou, vc - hd, z0_ou),
                    lr.pt(u0_ou, vc - hd, top_y), lr.pt(u1_ou, vc - hd, top_y), [(0, 0), (1, 0), (1, 1), (0, 1)], m_stone)
    lr.box(ab, uc - hw - pw, uc - hw - 0.6, vc - hd, vc + hd, cy, top_y, m_stone, m_stone, 2.8)
    lr.box(ab, uc + hw + 0.6, uc + hw + pw, vc - hd, vc + hd, cy, top_y, m_stone, m_stone, 2.8)
    # Hanging black wrought-iron lantern from apex of pointed arch (1:1 from 06_wiki_roehrda.jpg!)
    ab.add_textured_cyl(lr.pt(uc, vc, cy + arch_h), lr.pt(uc, vc, cy + arch_h - 0.85), 0.03, 0.03, 6, M_DARK, M_DARK)
    lr.box(ab, uc - 0.22, uc + 0.22, vc - 0.22, vc + 0.22, cy + arch_h - 1.35, cy + arch_h - 0.85, M_DARK, M_DARK, 1.0)


# =============================================================================
# 1. HESSISCH LICHTENAU-FUERSTENHAGEN -- 1:1 1489/1791 EV. KIRCHE (05b_wiki!)
# =============================================================================
def build_fuerstenhagen():
    stem = "heli_fuerstenhagen_lossetal"
    clear_scene()
    mats = make_w74_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "fuerstenhagen")
    mk = MASKS[stem]
    rng = random.Random(7401)

    # Exact HVBG: West Tower (20197.0, 4448.2, 6.8x6.4, h=29.8m), Nave (20207.7, 4450.8, 15.5x8.1), deg=8.9, gy=340.2
    lr = LocalRot(fr, 20205.5, 4450.0, 8.9)
    y_min, _, y_avg = lr.min_max_h(-13.0, 16.0, -7.0, 7.0)
    yb = max(y_avg, terrain_h(20207.7, 4450.8, "fuerstenhagen") - 0.25)

    # Red-sandstone churchyard retaining wall (foreground of 05b_wiki_fuerstenhagen_kirche.jpg!)
    lr.box(ab, -13.5, 16.0, -7.0, 7.0, y_min - 7.5, yb + 1.25, M_REDSAND, M_CONC, 3.6)

    # Warm ochre-brown quarry-stone Nave + 5/8 Polygonal East Choir + TWO-MATERIAL ROOF (clay nave + dark-slate East choir hip!)
    lr.box(ab, -5.8, 11.2, -4.3, 4.3, yb + 0.5, yb + 7.2, M_QUARRY, M_RCLAY, 3.8)
    # Polygonal 5/8 East choir nose (u=+11.2..+14.2, tapered!)
    ab.add_quad(lr.pt(11.2,  4.3, yb + 0.5), lr.pt(13.8,  2.2, yb + 0.5), lr.pt(13.8,  2.2, yb + 7.2), lr.pt(11.2,  4.3, yb + 7.2), [(0, 0), (1, 0), (1, 2), (0, 2)], M_QUARRY)
    ab.add_quad(lr.pt(13.8,  2.2, yb + 0.5), lr.pt(13.8, -2.2, yb + 0.5), lr.pt(13.8, -2.2, yb + 7.2), lr.pt(13.8,  2.2, yb + 7.2), [(0, 0), (1.2, 0), (1.2, 2), (0, 2)], M_QUARRY)
    ab.add_quad(lr.pt(13.8, -2.2, yb + 0.5), lr.pt(11.2, -4.3, yb + 0.5), lr.pt(11.2, -4.3, yb + 7.2), lr.pt(13.8, -2.2, yb + 7.2), [(0, 0), (1, 0), (1, 2), (0, 2)], M_QUARRY)
    # SIGNATURE TWO-MATERIAL ROOF (1:1 from 05b_wiki_fuerstenhagen_kirche.jpg!): Bright clay on nave, DARK SLATE on East 5/8 choir!
    add_hipped_roof(ab, lr, 9.8, 4.4, yb + 7.2, 6.2, M_RCLAY, 3.8, 0.45, uc=3.9, vc=0.0, m_hip=M_RSLATE)
    # Slate polygonal cap facets over East choir nose!
    pk = lr.pt(10.0, 0.0, yb + 13.4)
    c_se, c_e1, c_e2, c_ne = lr.pt(11.4, 4.7, yb + 7.05), lr.pt(14.2, 2.4, yb + 7.05), lr.pt(14.2, -2.4, yb + 7.05), lr.pt(11.4, -4.7, yb + 7.05)
    ab.add_tri(c_se, c_e1, pk, [(0, 0), (1.2, 0), (0.6, 2.2)], M_RSLATE)
    ab.add_tri(c_e1, c_e2, pk, [(0, 0), (1.4, 0), (0.7, 2.2)], M_RSLATE)
    ab.add_tri(c_e2, c_ne, pk, [(0, 0), (1.2, 0), (0.6, 2.2)], M_RSLATE)
    # Sandstone quoins + rectangular nave windows + pointed choir windows!
    for wu in (-3.2, 1.0, 5.2, 9.0):
        add_recessed_window(ab, lr, "S", wu, yb + 2.0, yb + 5.6, 1.35, 4.3, M_CONC, M_GLASS, M_CONC, 0.24, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 2.0, yb + 5.6, 1.35, -4.3, M_CONC, M_GLASS, M_CONC, 0.24, fast=True)
    add_recessed_window(ab, lr, "E", 0.0, yb + 2.2, yb + 5.6, 1.40, 13.8, M_CONC, M_GLASS, M_CONC, 0.24, fast=False)

    # MASSIVE QUARRY-STONE WEST TOWER + 1791 TWO-STAGE OCTAGONAL DARK-SLATE BAROQUE BELFRY & BULBOUS HAUBE (1:1 photo!)
    tu = -9.0
    lr.box(ab, -12.3, -5.7, -3.4, 3.4, yb + 0.5, yb + 15.2, M_QUARRY, M_RSLATE, 3.6)
    add_alternating_quoins(ab, lr, -12.3,  3.4, yb + 1.0, yb + 15.0, M_CONC, 0.65, 0.35, 0.85)
    add_alternating_quoins(ab, lr, -12.3, -3.4, yb + 1.0, yb + 15.0, M_CONC, 0.65, 0.35, 0.85)
    # 1791 Two-stage octagonal dark-slate superstructure (curved base skirt -> Stage 1 belfry -> curved waist -> Stage 2 clock story -> bulbous dome!)
    prof = [
        (4.65, 0.0), (3.45, 1.4), (3.25, 5.0), (3.42, 5.25),
        (2.55, 6.5), (2.45, 9.8), (2.60, 10.1),
        (2.35, 11.4), (1.70, 12.6), (0.65, 13.6), (0.06, 14.6)
    ]
    ab.add_lathe(lr.pt(tu, 0.0, yb + 15.2), prof, 8, M_RSLATE, 2.5, smooth=True, phase=math.pi / 8.0)
    # Louvers on Stage 1 & Stage 2 + gilded clocks on Stage 2!
    for nv in (lr.ev, -lr.ev, -lr.eu, lr.eu):
        add_sign_plate(ab, lr.pt(tu, 0.0, yb + 23.2) + nv * 2.38, nv, lr.ez, 1.45, 1.45, "clock_dark", M_ATLAS, M_DARK, thick=0.05)
    ab.add_lathe(lr.pt(tu, 0.0, yb + 29.7), [(0.06, 0.0), (0.30, 0.25), (0.28, 0.50), (0.04, 0.72)], 10, M_COPPER, 1.0, smooth=True)
    ab.add_textured_cyl(lr.pt(tu, 0.0, yb + 30.3), lr.pt(tu, 0.0, yb + 32.4), 0.06, 0.03, 8, M_GOLD, M_GOLD)
    add_sign_plate(ab, lr.pt(-12.38, 0.0, yb + 4.8), -lr.eu, lr.ez, 4.8, 1.65, "fuerstenhagen", M_ATLAS, M_DARK)

    # Surrounding Lossetal Fachwerk village
    cands = []
    for o in ALL_OBBS["fuerstenhagen"]:
        if not in_mask(o["cx"], o["cz"], mk, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-15.0 - br < cu < 17.5 + br) and (-8.5 - br < cv < 8.5 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:38]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="fachwerk", max_floors=3, skirt=7.5)

    print(f"[BUILD] {stem}: 1:1 1489/1791 Ev. Kirche Fuerstenhagen (2-material roof + 2-stage slate tower) + {len(cands)} houses")
    return export_w74_glb(ab, mats, "HeliFuerstenhagenLossetal", stem, jpeg_q=76)


# =============================================================================
# 2. RINGGAU-ROEHRDA -- 1:1 1328 KIRCHE (TERRACOTTA CUPOLA + ARCHED KIRCHHOFTOR!)
# =============================================================================
def build_roehrda():
    stem = "ringgau_roehrda_werra_meissner"
    clear_scene()
    mats = make_w74_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "roehrda")
    mk = MASKS[stem]
    rng = random.Random(7402)

    # Exact HVBG: Tower (45741.6, 16306.1, 8.7x8.9, h=32.1m!), Nave (45749.7, 16311.1, 9.3x10.5), deg=32.3, gy=303.6
    lr = LocalRot(fr, 45748.0, 16310.0, 32.3)
    y_min, _, y_avg = lr.min_max_h(-14.0, 15.0, -8.0, 13.0)
    yb = max(y_avg, terrain_h(45741.6, 16306.1, "roehrda") - 0.25)

    # Quarry-stone Gothic Nave & polygonal East choir + bright terracotta clay hipped roof (1:1 photo!)
    lr.box(ab, -3.5, 11.8, -5.2, 5.2, y_min - 8.0, yb + 7.8, M_QUARRY, M_RCLAY, 3.8)
    add_hipped_roof(ab, lr, 7.65, 5.2, yb + 7.8, 6.2, M_RCLAY, 3.0, 0.48, uc=4.15, vc=0.0)
    for wu in (-0.5, 4.2, 8.8):
        add_recessed_window(ab, lr, "S", wu, yb + 2.2, yb + 6.2, 1.45, 5.2, M_REDSAND, M_GLASS, M_REDSAND, 0.26, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 2.2, yb + 6.2, 1.45, -5.2, M_REDSAND, M_GLASS, M_REDSAND, 0.26, fast=True)

    # MASSIVE WEST TOWER WITH UNIQUE TERRACOTTA-TILED BAROQUE BELL CUPOLA ABOVE DARK-SLATE OCTAGONAL BELFRY (1:1 photo!)
    tu = -7.8
    lr.box(ab, -12.0, -3.5, -4.3, 4.3, y_min - 8.0, yb + 17.5, M_QUARRY, M_RCLAY, 3.8)
    add_alternating_quoins(ab, lr, -12.0,  4.3, yb + 0.5, yb + 17.3, M_REDSAND, 0.72, 0.40, 0.90)
    add_alternating_quoins(ab, lr, -12.0, -4.3, yb + 0.5, yb + 17.3, M_REDSAND, 0.72, 0.40, 0.90)
    add_alternating_quoins(ab, lr,  -3.5,  4.3, yb + 7.8, yb + 17.3, M_REDSAND, 0.72, 0.40, 0.90)
    add_recessed_window(ab, lr, "S", tu, yb + 11.8, yb + 15.6, 1.35, 4.3, M_REDSAND, M_DARK, M_REDSAND, 0.28, fast=False)
    add_recessed_window(ab, lr, "W", 0.0, yb + 11.8, yb + 15.6, 1.35, -12.0, M_REDSAND, M_DARK, M_REDSAND, 0.28, fast=True)
    # 1. Terracotta-red clay transitional skirt!
    ab.add_lathe(lr.pt(tu, 0.0, yb + 17.5), [(5.85, 0.0), (3.85, 1.45)], 8, M_RCLAY, 2.6, smooth=False, phase=math.pi / 8.0)
    # 2. Dark-slate octagonal belfry drum with dark louvers!
    ab.add_lathe(lr.pt(tu, 0.0, yb + 18.95), [(3.85, 0.0), (3.75, 4.10)], 8, M_RSLATE, 2.4, smooth=False, phase=math.pi / 8.0)
    for nv in (lr.ev, -lr.ev, -lr.eu, lr.eu):
        add_sign_plate(ab, lr.pt(tu, 0.0, yb + 21.0) + nv * 3.68, nv, lr.ez, 1.48, 1.48, "clock_dark", M_ATLAS, M_DARK, thick=0.05)
    # 3. UNIQUE TERRACOTTA-RED CLAY-TILED BAROQUE BELL CUPOLA + TERRACOTTA OCTAGONAL LANTERN & RED CAP (1:1 photo!)
    prof_clay = [
        (3.95, 0.0), (3.65, 1.1), (2.95, 2.5), (1.75, 3.8),
        (1.65, 6.4), (1.85, 6.65), (1.15, 7.8), (0.06, 9.0)
    ]
    ab.add_lathe(lr.pt(tu, 0.0, yb + 23.05), prof_clay, 8, M_RCLAY, 2.2, smooth=True, phase=math.pi / 8.0)
    ab.add_textured_cyl(lr.pt(tu, 0.0, yb + 31.8), lr.pt(tu, 0.0, yb + 34.4), 0.07, 0.03, 8, M_GOLD, M_GOLD)

    # ICONIC MEDIEVAL POINTED-ARCH QUARRY-STONE KIRCHHOFTOR GATEWAY WITH HANGING LANTERN (foreground of 06_wiki_roehrda.jpg!)
    gy_t = terrain_h(*lr.wxz(-5.5, 10.5), "roehrda")
    lr.box(ab, -15.5, -8.5, 9.9, 11.1, gy_t - 3.5, gy_t + 3.0, M_QUARRY, M_RCLAY, 3.0)
    lr.box(ab,  -2.5,  5.5, 9.9, 11.1, gy_t - 3.5, gy_t + 3.0, M_QUARRY, M_RCLAY, 3.0)
    add_pointed_stone_arch(ab, lr, -5.5, 10.5, gy_t, arch_w=3.8, pier_h=2.2, arch_h=2.45, depth=1.25, m_stone=M_QUARRY, m_trim=M_REDSAND)
    add_sign_plate(ab, lr.pt(1.5, 11.20, gy_t + 1.8), lr.ev, lr.ez, 4.8, 1.55, "roehrda", M_ATLAS, M_DARK)

    # Historic Rittergut / Gutshof Roehrda Manor right beside church (45755.6, 16339.5, 18.8x12.7m, deg=43.9)
    lr_gt = LocalRot(fr, 45755.6, 16339.5, 43.9)
    my_min, _, my_avg = lr_gt.min_max_h(-9.5, 9.5, -6.5, 6.5)
    lr_gt.box(ab, -9.4, 9.4, -6.2, 6.2, my_min - 7.5, my_avg + 3.4, M_QUARRY, M_CONC, 3.6)
    lr_gt.box(ab, -9.6, 9.6, -6.4, 6.4, my_avg + 3.35, my_avg + 9.4, M_FW_DARK, M_RCLAY, 3.8)
    add_hipped_roof(ab, lr_gt, 9.6, 6.4, my_avg + 9.4, 5.4, M_RCLAY, 3.0, 0.45)
    for fl in range(2):
        wy = my_avg + 4.1 + fl * 2.8
        for ku in (-6.6, -2.2, 2.2, 6.6):
            add_recessed_window(ab, lr_gt, "S", ku, wy, wy + 1.45, 1.25, 6.4, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
            add_recessed_window(ab, lr_gt, "N", ku, wy, wy + 1.45, 1.25, -6.4, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)

    # Surrounding Ringgau Fachwerk village
    cands = []
    for o in ALL_OBBS["roehrda"]:
        if not in_mask(o["cx"], o["cz"], mk, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-17.0 - br < cu < 14.5 + br) and (-7.5 - br < cv < 13.5 + br):
            continue
        gu, gv = lr_gt.inv_uv(o["cx"], o["cz"])
        if abs(gu) < 11.5 + br and abs(gv) < 8.5 + br:
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:36]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="fachwerk", max_floors=3, skirt=8.0)

    print(f"[BUILD] {stem}: 1:1 1328 Ev. Kirche Roehrda (terracotta cupola + Kirchhoftor) + Gutshof + {len(cands)} houses")
    return export_w74_glb(ab, mats, "RinggauRoehrdaWerraMeissner", stem, jpeg_q=76)


# =============================================================================
# 3. BURGWALD-ERNSTHAUSEN -- 1:1 1912-13 NEO-RENAISSANCE KIRCHE (07_wiki!)
# =============================================================================
def build_ernsthausen():
    stem = "burgwald_ernsthausen_b252"
    clear_scene()
    mats = make_w74_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "ernsthausen")
    mk = MASKS[stem]
    rng = random.Random(7403)

    # Exact HVBG: Nave (-46690.1, 29857.0, 15.8x11.4), North-Choir Tower (-46684.2, 29847.7, 5.0x5.9, h=31.7m!),
    # East Choir (-46675.7, 29856.0), deg=-9.9, gy=248.0m!
    lr = LocalRot(fr, -46690.1, 29857.0, -9.9)
    y_min, _, y_avg = lr.min_max_h(-11.0, 18.0, -14.0, 9.0)
    yb = max(y_avg, terrain_h(-46690.1, 29857.0, "ernsthausen") - 0.25)

    # Raised sandstone churchyard retaining wall (foreground of 07_wiki_ernsthausen.jpg!)
    lr.box(ab, -12.0, 18.0, -14.5, 9.0, y_min - 7.5, yb + 1.15, M_QUARRY, M_CONC, 3.8)

    # CRISP PURE-WHITE PLASTERED NEO-RENAISSANCE HALL + OVERSIZED RUSTICATED RED-SANDSTONE CORNER QUOINS (1:1 photo!)
    lr.box(ab, -8.2, 8.2, -5.8, 5.8, yb + 0.5, yb + 8.6, M_WHITE, M_RSLATE, 4.0)
    for cu in (-8.2, 8.2):
        for cv in (-5.8, 5.8):
            add_alternating_quoins(ab, lr, cu, cv, yb + 0.8, yb + 8.5, M_REDSAND, 0.72, 0.42, 0.72)
    # Steep dark-slate half-hipped roof (Krueppelwalmdach — 1:1 photo!) with slate gables
    add_gabled_roof(ab, lr, 8.2, 5.8, yb + 8.6, 8.4, M_RSLATE, M_RSLATE, 0.50)
    # Red-sandstone arched windows along flanks + iconic RED-SANDSTONE CIRCULAR OCULUS (Ochsenauge) on West gable!
    for wu in (-4.4, 0.0, 4.4):
        add_recessed_window(ab, lr, "S", wu, yb + 2.4, yb + 7.2, 1.55, 5.8, M_REDSAND, M_GLASS, M_REDSAND, 0.28, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 2.4, yb + 7.2, 1.55, -5.8, M_REDSAND, M_GLASS, M_REDSAND, 0.28, fast=True)
    # West gable oculus & arched window + East polygonal choir!
    add_recessed_window(ab, lr, "W", 2.8, yb + 5.8, yb + 7.2, 1.35, -8.2, M_REDSAND, M_GLASS, M_REDSAND, 0.26, fast=True)
    add_recessed_window(ab, lr, "W", -0.8, yb + 3.2, yb + 5.6, 1.55, -8.2, M_REDSAND, M_GLASS, M_REDSAND, 0.26, fast=False)
    lr.box(ab, 8.2, 14.8, -4.4, 4.4, yb + 0.5, yb + 7.8, M_WHITE, M_RSLATE, 3.8)
    add_hipped_roof(ab, lr, 3.3, 4.4, yb + 7.8, 6.2, M_RSLATE, 2.2, 0.45, uc=11.5, vc=0.0)
    add_recessed_window(ab, lr, "E", 0.0, yb + 2.4, yb + 6.4, 1.65, 14.8, M_REDSAND, M_GLASS, M_REDSAND, 0.28, fast=False)
    add_sign_plate(ab, lr.pt(0.0, 5.88, yb + 1.45), lr.ev, lr.ez, 5.2, 1.45, "ernsthausen", M_ATLAS, M_DARK)

    # 31.7m 4-STORY SQUARE NORTH-CHOIR TOWER WITH ALTERNATING RED-SANDSTONE QUOINS, SLATE BELFRY, WHITE CLOCKS & NEEDLE SPIRE (1:1 photo!)
    tu, tv = 6.2, -8.8
    lr.box(ab, tu - 2.9, tu + 2.9, tv - 2.9, tv + 2.9, yb + 0.5, yb + 15.2, M_WHITE, M_RSLATE, 3.6)
    for cu in (tu - 2.9, tu + 2.9):
        for cv in (tv - 2.9, tv + 2.9):
            add_alternating_quoins(ab, lr, cu, cv, yb + 0.8, yb + 15.1, M_REDSAND, 0.68, 0.38, 0.72)
    # Dark-slate louvered belfry story (yb+15.2..19.6)
    lr.box(ab, tu - 3.05, tu + 3.05, tv - 3.05, tv + 3.05, yb + 15.2, yb + 19.6, M_RSLATE, M_RSLATE, 3.0)
    for face, coord in [("S", tv + 3.05), ("N", tv - 3.05), ("E", tu + 3.05), ("W", tu - 3.05)]:
        pc = tu if face in ("S", "N") else tv
        add_recessed_window(ab, lr, face, pc, yb + 16.4, yb + 18.8, 1.15, coord, M_TIMBER, M_DARK, M_TIMBER, 0.20, fast=True)
    # Inset octagonal dark-slate clock turret with crisp WHITE square clock dials + slender 8-sided needle spire (yb+19.6..32.2!)
    ab.add_lathe(lr.pt(tu, tv, yb + 19.6),
                 [(4.15, 0.0), (2.65, 1.15), (2.55, 4.15), (2.75, 4.45), (1.60, 7.6), (0.65, 10.6), (0.05, 12.8)],
                 8, M_RSLATE, 2.5, smooth=False, phase=math.pi / 8.0)
    for nv in (lr.ev, -lr.ev, lr.eu, -lr.eu):
        add_sign_plate(ab, lr.pt(tu, tv, yb + 22.3) + nv * 2.48, nv, lr.ez, 1.65, 1.65, "clock_white", M_ATLAS, M_DARK, thick=0.05)
    ab.add_textured_cyl(lr.pt(tu, tv, yb + 32.2), lr.pt(tu, tv, yb + 35.0), 0.06, 0.03, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr.pt(tu, tv - 0.65, yb + 34.0), lr.pt(tu, tv + 0.65, yb + 34.0), 0.07, 0.09, M_GOLD)

    # Surrounding Burgwald Fachwerk village
    cands = []
    for o in ALL_OBBS["ernsthausen"]:
        if not in_mask(o["cx"], o["cz"], mk, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-13.0 - br < cu < 19.0 + br) and (-15.5 - br < cv < 10.0 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:38]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="fachwerk", max_floors=3, skirt=7.5)

    print(f"[BUILD] {stem}: 1:1 1913 Neo-Renaissance Kirche Ernsthausen (red-sandstone quoins + 32m tower) + {len(cands)} houses")
    return export_w74_glb(ab, mats, "BurgwaldErnsthausenB252", stem, jpeg_q=76)


# =============================================================================
# 4. TRENDELBURG-DEISEL -- 1:1 1512/1736 ROSENAPFELKIRCHE (08_wiki_deisel.jpg!)
# =============================================================================
def build_deisel():
    stem = "trendelburg_deisel_diemel"
    clear_scene()
    mats = make_w74_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "deisel")
    mk = MASKS[stem]
    rng = random.Random(7404)

    # Exact HVBG: West Tower (294.2, -37803.5, 5.8x4.6, h=27.9m!), Nave (304.7, -37804.8, 16.5x12.0),
    # 5/8 Choir (316.2, -37805.8, 9.3x6.7), deg=-6.5, gy=119.5m!
    lr = LocalRot(fr, 304.7, -37804.8, -6.5)
    y_min, _, y_avg = lr.min_max_h(-15.0, 17.5, -8.0, 8.0)
    yb = max(y_avg, terrain_h(304.7, -37804.8, "deisel") - 0.25)

    # Low stone churchyard wall
    lr.box(ab, -15.5, 17.5, 7.4, 8.2, y_min - 5.0, yb + 1.15, M_QUARRY, M_QUARRY, 3.0)

    # Pale cream-white plastered Late-Gothic Nave + Wesersandstein stone-slab Mansard roof (1:1 photo!)
    lr.box(ab, -8.2, 8.2, -6.0, 6.0, y_min - 7.5, yb + 7.4, M_CREAM, M_RSLATE, 4.0)
    add_alternating_quoins(ab, lr, -8.2,  6.0, yb, yb + 7.3, M_REDSAND, 0.68, 0.36, 0.72)
    add_alternating_quoins(ab, lr,  8.2,  6.0, yb, yb + 7.3, M_REDSAND, 0.68, 0.36, 0.72)
    add_alternating_quoins(ab, lr,  8.2, -6.0, yb, yb + 7.3, M_REDSAND, 0.68, 0.36, 0.72)
    add_mansard_hip_roof(ab, lr, 8.2, 6.0, yb + 7.4, 3.8, 3.2, M_RSLATE, 0.45)

    # Narrow 5/8 Polygonal Gothic East Choir (u=+8.2..+15.6) with bold red-sandstone quoins & Wesersandstein Mansard cap!
    lr.box(ab, 8.2, 13.0, -4.4, 4.4, y_min - 7.5, yb + 7.0, M_CREAM, M_RSLATE, 3.8)
    ab.add_quad(lr.pt(13.0,  4.4, y_min - 7.0), lr.pt(15.6,  2.2, y_min - 7.0), lr.pt(15.6,  2.2, yb + 7.0), lr.pt(13.0,  4.4, yb + 7.0), [(0, 0), (1, 0), (1, 2), (0, 2)], M_CREAM)
    ab.add_quad(lr.pt(15.6,  2.2, y_min - 7.0), lr.pt(15.6, -2.2, y_min - 7.0), lr.pt(15.6, -2.2, yb + 7.0), lr.pt(15.6,  2.2, yb + 7.0), [(0, 0), (1.2, 0), (1.2, 2), (0, 2)], M_CREAM)
    ab.add_quad(lr.pt(15.6, -2.2, y_min - 7.0), lr.pt(13.0, -4.4, y_min - 7.0), lr.pt(13.0, -4.4, yb + 7.0), lr.pt(15.6, -2.2, yb + 7.0), [(0, 0), (1, 0), (1, 2), (0, 2)], M_CREAM)
    add_alternating_quoins(ab, lr, 13.0,  4.4, yb, yb + 6.9, M_REDSAND, 0.62, 0.34, 0.70)
    add_alternating_quoins(ab, lr, 15.6,  2.2, yb, yb + 6.9, M_REDSAND, 0.62, 0.34, 0.70)
    add_alternating_quoins(ab, lr, 15.6, -2.2, yb, yb + 6.9, M_REDSAND, 0.62, 0.34, 0.70)
    add_mansard_hip_roof(ab, lr, 3.7, 4.4, yb + 7.0, 3.0, 2.5, M_RSLATE, 0.40, uc=11.9, vc=0.0)
    for wu in (-4.4, 0.0, 4.4):
        add_recessed_window(ab, lr, "S", wu, yb + 1.8, yb + 6.0, 1.45, 6.0, M_REDSAND, M_GLASS, M_REDSAND, 0.26, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 1.8, yb + 6.0, 1.45, -6.0, M_REDSAND, M_GLASS, M_REDSAND, 0.26, fast=True)
    add_recessed_window(ab, lr, "S", 10.6, yb + 2.0, yb + 5.8, 1.50, 4.4, M_REDSAND, M_GLASS, M_REDSAND, 0.26, fast=False)
    add_recessed_window(ab, lr, "E", 0.0, yb + 2.0, yb + 5.8, 1.50, 15.6, M_REDSAND, M_GLASS, M_REDSAND, 0.26, fast=False)

    # ICONIC 1736 BAROQUE WEST TOWER WITH THREE-TIERED HAUBENLATERNE (1:1 from 08_wiki_deisel.jpg!)
    tu = -10.8
    lr.box(ab, -13.4, -8.2, -3.0, 3.0, y_min - 7.5, yb + 14.5, M_CREAM, M_RSLATE, 3.6)
    add_alternating_quoins(ab, lr, -13.4,  3.0, yb, yb + 14.4, M_REDSAND, 0.65, 0.36, 0.75)
    add_alternating_quoins(ab, lr, -13.4, -3.0, yb, yb + 14.4, M_REDSAND, 0.65, 0.36, 0.75)
    # 3-Tier Baroque Haubenlaterne (yb+14.5..29.6!):
    # Tier 1 curved bell dome -> Tier 1 octagonal louvered lantern -> Tier 2 curved bell dome -> Tier 2 open lantern -> Tier 3 bulbous onion cap!
    prof = [
        (3.85, 0.0), (3.65, 1.4), (2.75, 2.9),
        (2.40, 3.2), (2.35, 6.2), (2.55, 6.45),
        (2.15, 7.6), (1.35, 8.7),
        (1.25, 8.9), (1.20, 11.2), (1.38, 11.45),
        (1.48, 12.4), (1.15, 13.4), (0.45, 14.3), (0.05, 15.1)
    ]
    ab.add_lathe(lr.pt(tu, 0.0, yb + 14.5), prof, 8, M_RSLATE, 2.4, smooth=True, phase=math.pi / 8.0)
    for nv in (lr.ev, -lr.ev, -lr.eu, lr.eu):
        add_sign_plate(ab, lr.pt(tu, 0.0, yb + 12.6) + nv * 3.06, nv, lr.ez, 1.75, 1.75, "clock_dark", M_ATLAS, M_DARK, thick=0.05)
    ab.add_textured_cyl(lr.pt(tu, 0.0, yb + 29.4), lr.pt(tu, 0.0, yb + 32.0), 0.06, 0.03, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr.pt(tu, -0.55, yb + 31.1), lr.pt(tu, 0.55, yb + 31.1), 0.07, 0.09, M_GOLD)
    add_sign_plate(ab, lr.pt(-13.48, 0.0, yb + 4.8), -lr.eu, lr.ez, 4.8, 1.65, "deisel", M_ATLAS, M_DARK)

    # Crisp yellow B 83 Trendelburg / Bad Karlshafen highway sign cleanly on churchyard verge
    sy = terrain_h(*lr.wxz(11.0, 11.5), "deisel")
    ab.add_textured_cyl(lr.pt(9.0, 11.5, sy - 1.5), lr.pt(9.0, 11.5, sy + 2.9), 0.08, 0.08, 8, M_DARK, M_DARK)
    ab.add_textured_cyl(lr.pt(13.0, 11.5, sy - 1.5), lr.pt(13.0, 11.5, sy + 2.9), 0.08, 0.08, 8, M_DARK, M_DARK)
    add_sign_plate(ab, lr.pt(11.0, 11.5, sy + 2.15), lr.ev, lr.ez, 4.6, 1.55, "b83_deisel", M_ATLAS, M_DARK)

    # Surrounding Diemel Valley Fachwerk village
    cands = []
    for o in ALL_OBBS["deisel"]:
        if not in_mask(o["cx"], o["cz"], mk, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-16.0 - br < cu < 18.5 + br) and (-8.5 - br < cv < 13.5 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:38]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="fachwerk", max_floors=3, skirt=7.5)

    print(f"[BUILD] {stem}: 1:1 1512/1736 Rosenapfelkirche Deisel (3-tier Haubenlaterne + Mansard) + {len(cands)} houses")
    return export_w74_glb(ab, mats, "TrendelburgDeiselDiemel", stem, jpeg_q=76)


if __name__ == "__main__":
    print("=== BUILDING WAVE 74 LANDMARKS ===")
    r1 = build_fuerstenhagen()
    r2 = build_roehrda()
    r3 = build_ernsthausen()
    r4 = build_deisel()
    print("=== WAVE 74 BUILD SUMMARY ===")
    for nm, (tr, kb) in [
        ("heli_fuerstenhagen_lossetal",    r1),
        ("ringgau_roehrda_werra_meissner", r2),
        ("burgwald_ernsthausen_b252",      r3),
        ("trendelburg_deisel_diemel",      r4),
    ]:
        print(f"  {nm:40s}: {tr:6d} tris | {kb:7.1f} KB ({kb/1024:.2f} MB)")
