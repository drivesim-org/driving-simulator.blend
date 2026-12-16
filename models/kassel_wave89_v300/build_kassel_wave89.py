#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 89 Hero Landmark Builder (4 modular GLBs, <= 3.45 MB each, 0 Draco, 0 WebP, 0 Cyrillic):
  1. wesertal_arenborn_fachwerkkirche.glb - Ev. Kirche Arenborn (Forest-Green Fachwerk + Apse + Haube)
  2. wolfhagen_altenhasungen_kirche.glb   - 1074/1740 Ev. Kirche Altenhasungen (Wehrturm + 4 Wichhaeuschen)
  3. niederaula_niederjossa_kirche.glb    - 15th-c. Kirchberg Wehrkirche Niederjossa (A 7 / B 62)
  4. wildeck_richelsdorf_dorfkirche.glb   - DOUBLE HERO: 29m Patronatskirche + 1598 Herrenhaus Richelsdorf!
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave89_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_CREAM, M_WHITE, M_OCHRE, M_REDSAND, M_QUARRY, M_BUNT,
    M_FW_GREEN, M_FW_DARK, M_FW_MAHOG, M_FW_RED, M_RSLATE, M_RCLAY, M_RBROWN,
    M_GLASS, M_DARK, M_TIMBER, M_GOLD, M_CONC, M_ATLAS,
    terrain_h, clear_scene, make_w89_materials, LocalFrame, LocalRot,
    ArchBuilder, add_sign_plate, add_recessed_window,
    add_gabled_roof, add_hipped_roof, add_village_house, export_w89_glb,
)

with open(OBBS_JSON, "r") as _f:
    ALL_OBBS = json.load(_f)


def _in_mask(cx, cz, m):
    return m["minX"] + 4.0 <= cx <= m["maxX"] - 4.0 and m["minZ"] + 4.0 <= cz <= m["maxZ"] - 4.0


def _dedup_obbs(obbs, min_dist=7.0):
    out = []
    for o in sorted(obbs, key=lambda d: -d["lu"] * d["lv"]):
        if all(math.hypot(o["cx"] - k["cx"], o["cz"] - k["cz"]) >= min_dist for k in out):
            out.append(o)
    return out


def _add_quoin_column(ab, lr, u_edge, v_edge, su, sv, y0, y1, m_quoin, h_step=0.68):
    y = y0
    idx = 0
    while y < y1 - 0.15:
        yn = min(y1, y + h_step)
        lu = 0.54 if (idx % 2 == 0) else 0.32
        lv = 0.32 if (idx % 2 == 0) else 0.54
        u0 = u_edge - lu if su > 0 else u_edge - 0.08
        u1 = u_edge + 0.08 if su > 0 else u_edge + lu
        v0 = v_edge - lv if sv > 0 else v_edge - 0.08
        v1 = v_edge + 0.08 if sv > 0 else v_edge + lv
        lr.box(ab, u0, u1, v0, v1, y, yn - 0.04, m_quoin, m_quoin, 2.5)
        y = yn
        idx += 1


def _add_round_arch_win(ab, lr, face, pos, y0, y1, w, wall_coord, m_frame, m_glass, depth=0.22, fast=True):
    add_recessed_window(ab, lr, face, pos, y0, y1 - w * 0.32, w, wall_coord, m_frame, m_glass, m_frame, depth=depth, fast=fast)
    hw = w * 0.5
    if face == "S":
        c = lr.pt(pos, wall_coord, y1 - hw * 0.72); n = lr.ev; r = lr.eu
    elif face == "N":
        c = lr.pt(pos, wall_coord, y1 - hw * 0.72); n = -lr.ev; r = -lr.eu
    elif face == "E":
        c = lr.pt(wall_coord, pos, y1 - hw * 0.72); n = lr.eu; r = -lr.ev
    else:
        c = lr.pt(wall_coord, pos, y1 - hw * 0.72); n = -lr.eu; r = lr.ev
    u = lr.ez
    segs = 6
    pts = [c + n * 0.035 + r * (hw * math.cos(math.pi * k / segs)) + u * (hw * 0.92 * math.sin(math.pi * k / segs))
           for k in range(segs + 1)]
    for k in range(segs):
        ab.add_tri(c + n * 0.035, pts[k], pts[k + 1], [(0.5, 0.0), (0.0, 1.0), (1.0, 1.0)], m_glass)
        ab.add_beam(pts[k] + n * 0.09, pts[k + 1] + n * 0.09, 0.11, depth * 0.58, m_frame)


def _add_lancet_win(ab, lr, face, pos, y0, y1, w, wall_coord, m_frame, m_glass, depth=0.24):
    arch_h = w * 0.85
    y_spring = y1 - arch_h
    add_recessed_window(ab, lr, face, pos, y0, y_spring, w, wall_coord, m_frame, m_glass, m_frame, depth=depth, fast=True)
    hw = w * 0.5
    if face == "S":
        c = lr.pt(pos, wall_coord, y_spring); n = lr.ev; r = lr.eu
    elif face == "N":
        c = lr.pt(pos, wall_coord, y_spring); n = -lr.ev; r = -lr.eu
    elif face == "E":
        c = lr.pt(wall_coord, pos, y_spring); n = lr.eu; r = -lr.ev
    else:
        c = lr.pt(wall_coord, pos, y_spring); n = -lr.eu; r = lr.ev
    u = lr.ez
    pL = c + n * 0.035 - r * hw
    pR = c + n * 0.035 + r * hw
    pML = c + n * 0.035 - r * (hw * 0.52) + u * (arch_h * 0.58)
    pMR = c + n * 0.035 + r * (hw * 0.52) + u * (arch_h * 0.58)
    pTop = c + n * 0.035 + u * arch_h
    ab.add_quad(pL, pR, pMR, pML, [(0, 0), (1, 0), (0.8, 0.6), (0.2, 0.6)], m_glass)
    ab.add_tri(pML, pMR, pTop, [(0.2, 0.6), (0.8, 0.6), (0.5, 1.0)], m_glass)
    out = n * (0.06 + depth * 0.35)
    for a, b in ((pL, pML), (pML, pTop), (pTop, pMR), (pMR, pR)):
        ab.add_beam(a + out, b + out, 0.10, depth * 0.58, m_frame)


def _add_spire_cross(ab, top_pt, h_rod=2.4, m_rod=M_GOLD, weathercock=True):
    ab.add_textured_cyl(top_pt, top_pt + Vector((0, 0, h_rod)), 0.055, 0.032, 8, m_rod, m_rod)
    ab.add_lathe(top_pt + Vector((0, 0, h_rod * 0.22)), [
        (0.02, -0.22), (0.22, -0.10), (0.26, 0.0), (0.22, 0.10), (0.02, 0.22)
    ], 10, M_GOLD, 1.0, smooth=True)
    cz = h_rod * 0.68
    ab.add_beam(top_pt + Vector((-0.52, 0, cz)), top_pt + Vector((0.52, 0, cz)), 0.07, 0.07, m_rod)
    if weathercock:
        vz = h_rod * 0.94
        ab.add_beam(top_pt + Vector((-0.34, 0, vz)), top_pt + Vector((0.40, 0, vz)), 0.05, 0.26, M_GOLD)
        ab.add_beam(top_pt + Vector((0.28, 0, vz + 0.10)), top_pt + Vector((0.44, 0, vz + 0.22)), 0.05, 0.14, M_GOLD)


def _add_heritage_board(ab, fr, wx, wz, deg, key, zone):
    lr = LocalRot(fr, wx, wz, deg)
    y0 = terrain_h(wx, wz, zone)
    lr.box(ab, -1.18, -1.04, -0.09, 0.09, y0 - 1.4, y0 + 2.38, M_TIMBER, M_TIMBER, 2.0)
    lr.box(ab,  1.04,  1.18, -0.09, 0.09, y0 - 1.4, y0 + 2.38, M_TIMBER, M_TIMBER, 2.0)
    add_gabled_roof(ab, lr, 1.32, 0.34, y0 + 2.32, 0.42, M_RSLATE, M_TIMBER, overhang=0.14)
    add_sign_plate(ab, lr.pt(0.0, 0.07, y0 + 1.56), lr.ev, lr.ez, 2.06, 0.96, key, M_ATLAS, M_TIMBER, 0.05)
    add_sign_plate(ab, lr.pt(0.0, -0.07, y0 + 1.56), -lr.ev, lr.ez, 2.06, 0.96, key, M_ATLAS, M_TIMBER, 0.05)


# =============================================================================
# SECTOR 1: WESERTAL-ARENBORN (Forest-Green Fachwerk Church + Polygonal Apse!)
# =============================================================================
def build_arenborn():
    clear_scene()
    mats = make_w89_materials()
    ab = ArchBuilder()
    zone = "sec1"
    ax, az = ANCHORS["wesertal_arenborn_fachwerkkirche"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["wesertal_arenborn_fachwerkkirche"]
    rng = random.Random(8901)

    # Exact HVBG footprint:
    # Nave: (16162.7, -38868.4), 14.8 x 10.9 m, deg = 15.3 deg (long axis WSW-ENE), gy=235.0, h=18.6m
    # Tower/porch north-west end: (16165.4, -38874.7), h=19.9m
    lr = LocalRot(fr, 16163.2, -38869.5, 15.3)
    y_min, _, yb = lr.min_max_h(-8.0, 8.5, -5.5, 5.5)
    y_skirt = y_min - 6.0

    # --- 1. Forest-Green Weser-Renaissance Fachwerk Nave + Sandstone Base (1:1 05_wiki_arenborn.jpg!) ---
    hu, hv = 7.35, 4.95
    y_stone = yb + 2.55
    y_eave = yb + 6.45
    # Warm golden-ochre sandstone ashlar ground base
    lr.box(ab, -hu - 0.14, hu + 0.14, -hv - 0.14, hv + 0.14, y_skirt, y_stone, M_OCHRE, M_OCHRE, 3.2)
    # Iconic FOREST-GREEN timber-on-white Fachwerk upper nave with carved green corbel frieze (M_FW_GREEN!)
    whu, whv = hu + 0.10, hv + 0.12
    lr.box(ab, -whu, whu, -whv, whv, y_stone - 0.05, y_eave, M_FW_GREEN, M_FW_GREEN, 3.9)
    # Heavy angled sandstone corner buttress at SW corner (distinctive 1:1 detail in 05_wiki_arenborn.jpg!)
    lr.box(ab, 5.2, 6.3, hv, hv + 1.05, y_skirt, yb + 3.2, M_OCHRE, M_CONC, 2.8)
    lr.box(ab, 5.3, 6.2, hv, hv + 0.72, yb + 3.1, y_eave - 0.15, M_OCHRE, M_CONC, 2.8)

    # TWO TRIPLETS of crisp multi-pane windows along S & N Fachwerk walls (1:1 photo!)
    for grp_u in (-3.2, 2.2):
        for du in (-1.15, 0.0, 1.15):
            add_recessed_window(ab, lr, "S", grp_u + du, y_stone + 0.75, y_eave - 0.95, 0.88,  whv, M_WHITE, M_GLASS, M_TIMBER, 0.18, fast=False)
            add_recessed_window(ab, lr, "N", grp_u + du, y_stone + 0.75, y_eave - 0.95, 0.88, -whv, M_WHITE, M_GLASS, M_TIMBER, 0.18, fast=False)

    # Bright terracotta-orange clay gabled roof with crisp WHITE East gable & ornate stone gable finial (1:1 photo!)
    h_ridge = 5.15
    add_gabled_roof(ab, lr, whu, whv, y_eave, h_ridge, M_RCLAY, M_WHITE, overhang=0.42)
    # Small triple slit window in white East gable & stone finial crest on peak!
    add_recessed_window(ab, lr, "W", 0.0, y_eave + 1.55, y_eave + 2.55, 0.95, -whu, M_DARK, M_DARK, M_DARK, 0.14, fast=True)
    fg = lr.pt(-whu + 0.15, 0.0, y_eave + h_ridge - 0.10)
    lr.box(ab, -whu - 0.10, -whu + 0.65, -0.45, 0.45, y_eave + h_ridge - 0.2, y_eave + h_ridge + 0.85, M_OCHRE, M_CONC, 1.8)
    ab.add_beam(fg + Vector((0, 0, 0.80)), fg + Vector((0, 0, 1.75)), 0.18, 0.18, M_OCHRE)
    ab.add_beam(fg + Vector((0, -0.42, 1.38)), fg + Vector((0, 0.42, 1.38)), 0.14, 0.14, M_OCHRE)

    # --- 2. Polygonal Semi-Octagonal Sandstone Apse with Dark-Slate Conical Cap (1:1 05_wiki photo!) ---
    ap_pt = lr.pt(-hu - 0.25, 0.0, yb)
    ab.add_lathe(ap_pt, [
        (3.45, -5.5), (3.45, 1.15), (3.25, 1.30), (3.25, 5.25), (3.38, 5.38),
    ], 8, M_OCHRE, 3.2, smooth=False, phase=math.pi / 8.0)
    # Conical dark-slate apse cap!
    ab.add_lathe(ap_pt + Vector((0, 0, 5.32)), [
        (3.55, 0.00), (2.35, 0.85), (1.10, 1.75), (0.08, 2.45),
    ], 8, M_RSLATE, 2.8, smooth=False, phase=math.pi / 8.0)

    # --- 3. Iconic Flared Two-Tier Dark-Slate Dachturm + Baroque Bell Welsche Haube (19.9m, 1:1 photo!) ---
    u_t = hu - 2.35
    tw = 2.35
    y_t0 = y_eave + 1.45
    y_t1 = y_eave + 5.65
    # Flared dark-slate lower belfry box emerging through roof
    lr.box(ab, u_t - tw, u_t + tw, -tw, tw, y_t0, y_t1, M_RSLATE, M_RSLATE, 3.0)
    for face, wc in (("S", tw), ("N", -tw), ("E", u_t + tw)):
        pos_c = 0.0 if face == "E" else u_t
        add_recessed_window(ab, lr, face, pos_c, y_eave + 3.4, y_eave + 4.95, 1.35, wc, M_DARK, M_DARK, M_DARK, 0.14, fast=True)
    # Overhanging dark-slate skirt -> narrower upper lantern stage -> Baroque bell dome + orb & weathervane!
    add_hipped_roof(ab, lr, tw + 0.16, tw + 0.16, y_t1 - 0.12, 1.85, M_RSLATE, hip_in=1.1, overhang=0.28, uc=u_t, vc=0.0)
    h_base = lr.pt(u_t, 0.0, y_t1 + 0.95)
    ab.add_lathe(h_base, [
        (1.92, 0.00), (1.84, 2.85), (2.06, 3.05),                              # Octagonal slate upper lantern + eave
        (1.95, 3.75), (1.62, 4.65), (0.95, 5.45), (0.35, 6.15), (0.06, 7.05),  # Bell-shaped Baroque Welsche Haube
    ], 8, M_RSLATE, 2.8, smooth=False, phase=math.pi / 8.0)
    # Louvers & white clock on octagonal lantern (offset R*0.97 -> 0 clipping!)
    for k in range(0, 8, 2):
        ang = k * math.pi / 4.0
        n_dir = Vector((math.cos(ang), math.sin(ang), 0.0))
        r_dir = Vector((-math.sin(ang), math.cos(ang), 0.0))
        lc = h_base + Vector((0, 0, 1.55)) + n_dir * (1.84 * 0.97)
        ab.add_quad(lc - r_dir * 0.42 - Vector((0, 0, 0.65)), lc + r_dir * 0.42 - Vector((0, 0, 0.65)),
                    lc + r_dir * 0.42 + Vector((0, 0, 0.65)), lc - r_dir * 0.42 + Vector((0, 0, 0.65)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_DARK)
    add_sign_plate(ab, h_base + Vector((0, -1.84 * 0.99, 1.55)), Vector((0, -1, 0)), Vector((0, 0, 1)), 1.05, 1.05, "clock_white", M_ATLAS, M_DARK, 0.05)
    _add_spire_cross(ab, h_base + Vector((0, 0, 7.00)), h_rod=2.15, m_rod=M_GOLD, weathercock=True)

    # Heritage board on SE street corner
    bx, bz = lr.wxz(-8.8, 6.2)
    _add_heritage_board(ab, fr, bx, bz, 25.0, "arenborn", zone)

    # --- 4. Surrounding Arenborn Wesertal Village Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - 16163.2, o["cz"] - (-38869.5)) < 16.5:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.0)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w89_glb(ab, mats, "WesertalArenbornFachwerkkirche", "wesertal_arenborn_fachwerkkirche")


# =============================================================================
# SECTOR 2: WOLFHAGEN-ALTENHASUNGEN (1074 Wehrturm + 4 Wichhaeuschen + 1740 Nave)
# =============================================================================
def build_altenhasungen():
    clear_scene()
    mats = make_w89_materials()
    ab = ArchBuilder()
    zone = "sec2"
    ax, az = ANCHORS["wolfhagen_altenhasungen_kirche"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["wolfhagen_altenhasungen_kirche"]
    rng = random.Random(8902)

    # Exact HVBG footprints:
    # 1074 Romanesque West Wehrturm: (-11857.2, -9651.0), 4.6 x 7.2 m, deg = 12.6 deg, gy=281.6, h=25.1m
    # 1740 Giovanni Ghezzi Baroque Nave: (-11847.5, -9647.9), 16.1 x 9.1 m, deg = 12.6 deg, gy=281.9, h=24.9m
    lr_t = LocalRot(fr, -11857.2, -9651.0, 12.6)
    lr_n = LocalRot(fr, -11847.5, -9647.9, 12.6)

    y_min_t, _, y_t = lr_t.min_max_h(-3.0, 3.0, -3.8, 3.8)
    y_min_n, _, y_n = lr_n.min_max_h(-8.5, 8.5, -4.8, 4.8)
    yb = min(y_t, y_n)
    y_skirt = min(y_min_t, y_min_n) - 6.0

    # --- 1. Massive 1074 Romanesque West Wehrturm + Late-Gothic Spitzhelm + 4 Wichhaeuschen (25.1m!) ---
    thu, thv = 2.75, 3.45
    y_tstone = yb + 13.8
    lr_t.box(ab, -thu - 0.16, thu + 0.16, -thv - 0.16, thv + 0.16, y_skirt, yb + 1.25, M_OCHRE, M_OCHRE, 3.4)
    lr_t.box(ab, -thu, thu, -thv, thv, yb + 1.20, y_tstone, M_QUARRY, M_QUARRY, 3.8)
    for su, u_e in ((-1, -thu), (1, thu)):
        for sv, v_e in ((-1, -thv), (1, thv)):
            _add_quoin_column(ab, lr_t, u_e, v_e, su, sv, yb + 1.2, y_tstone - 0.15, M_REDSAND, 0.70)
    # Medieval arrow-slits, West portal & Gothic belfry sound openings
    _add_round_arch_win(ab, lr_t, "W", 0.0, yb + 0.2, yb + 3.4, 1.70, -thu, M_REDSAND, M_TIMBER, 0.30)
    for face, wc in (("W", -thu), ("S", thv), ("N", -thv)):
        add_recessed_window(ab, lr_t, face, 0.0, yb + 6.4, yb + 7.7, 0.42, wc, M_REDSAND, M_DARK, M_REDSAND, 0.20, fast=True)
        _add_lancet_win(ab, lr_t, face, 0.0, yb + 10.6, yb + 13.1, 0.96, wc, M_REDSAND, M_DARK, 0.26)
    add_sign_plate(ab, lr_t.pt(-thu - 0.06, 0.0, yb + 9.2), -lr_t.eu, lr_t.ez, 1.38, 1.38, "clock_dark", M_ATLAS, M_DARK, 0.06)
    add_sign_plate(ab, lr_t.pt(0.0, thv + 0.06, yb + 9.2), lr_t.ev, lr_t.ez, 1.38, 1.38, "clock_dark", M_ATLAS, M_DARK, 0.06)

    # Late-Gothic dark-slate overhanging cornice + soaring 8-sided Spitzhelm + FOUR Corner Wichhaeuschen!
    lr_t.box(ab, -thu - 0.32, thu + 0.32, -thv - 0.32, thv + 0.32, y_tstone - 0.14, y_tstone + 0.18, M_RSLATE, M_RSLATE, 2.8)
    sp_base = lr_t.pt(0.0, 0.0, y_tstone + 0.12)
    ab.add_lathe(sp_base, [
        (2.88, 0.00), (2.34, 0.85), (1.76, 2.55), (1.18, 5.45),
        (0.64, 8.20), (0.24, 10.25), (0.06, 11.45),
    ], 8, M_RSLATE, 3.2, smooth=False, phase=math.pi / 8.0)
    _add_spire_cross(ab, sp_base + Vector((0, 0, 11.40)), h_rod=2.25, m_rod=M_GOLD, weathercock=True)
    # 4 iconic corner Wichhaeuschen bartizan turrets!
    for cu in (-thu + 0.12, thu - 0.12):
        for cv in (-thv + 0.12, thv - 0.12):
            wp = lr_t.pt(cu, cv, y_tstone - 0.12)
            ab.add_lathe(wp, [
                (0.48, -0.30), (0.72, 0.12), (0.68, 1.25), (0.78, 1.40),
                (0.52, 2.15), (0.24, 3.20), (0.04, 4.25),
            ], 6, M_RSLATE, 2.2, smooth=False)
            ab.add_textured_cyl(wp + Vector((0, 0, 4.20)), wp + Vector((0, 0, 4.95)), 0.03, 0.018, 6, M_GOLD, M_GOLD)

    # --- 2. 1740 Giovanni Ghezzi Baroque Hall Nave with Three-Sided East Choir & Dark-Slate Roof! ---
    nhu, nhv = 7.95, 4.65
    y_neave = yb + 7.25
    lr_n.box(ab, -nhu, nhu - 1.5, -nhv, nhv, y_skirt, yb + 1.15, M_OCHRE, M_OCHRE, 3.6)
    lr_n.box(ab, -nhu, nhu - 1.5, -nhv, nhv, yb + 1.10, y_neave, M_WHITE, M_WHITE, 4.0)
    # Three-sided polygonal Baroque East choir closure (documented Ghezzi design!)
    ec_pt = lr_n.pt(nhu - 1.5, 0.0, yb)
    ab.add_lathe(ec_pt, [
        (4.65, -5.5), (4.65, 1.15),
    ], 8, M_OCHRE, 3.4, smooth=False, phase=math.pi / 8.0)
    ab.add_lathe(ec_pt, [
        (4.60, 1.10), (4.60, 7.25),
    ], 8, M_WHITE, 3.8, smooth=False, phase=math.pi / 8.0)
    # 3 bays of tall arched Baroque windows on S & N + East choir window
    for pu in (-4.8, -1.2, 2.4):
        _add_round_arch_win(ab, lr_n, "S", pu, yb + 2.0, yb + 6.0, 1.28,  nhv, M_REDSAND, M_GLASS, 0.24, fast=False)
        _add_round_arch_win(ab, lr_n, "N", pu, yb + 2.0, yb + 6.0, 1.28, -nhv, M_REDSAND, M_GLASS, 0.24, fast=False)
    # Dark-slate hipped roof hugging the three-sided East choir cleanly (0.45m eave!)
    add_hipped_roof(ab, lr_n, nhu + 1.0, nhv, y_neave, 5.15, M_RSLATE, hip_in=3.8, overhang=0.45, uc=0.55, vc=0.0)

    # Heritage board on SW Kirchplatz
    _add_heritage_board(ab, fr, -11863.5, -9638.5, 22.0, "altenhasungen", zone)

    # --- 3. Surrounding Altenhasungen Habichtswald Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - (-11852.0), o["cz"] - (-9649.0)) < 19.0:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.0)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w89_glb(ab, mats, "WolfhagenAltenhasungenKirche", "wolfhagen_altenhasungen_kirche")


# =============================================================================
# SECTOR 3: NIEDERAULA-NIEDERJOSSA (15th-c. Kirchberg Wehrkirche on A 7 / B 62)
# =============================================================================
def build_niederjossa():
    clear_scene()
    mats = make_w89_materials()
    ab = ArchBuilder()
    zone = "sec3"
    ax, az = ANCHORS["niederaula_niederjossa_kirche"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["niederaula_niederjossa_kirche"]
    rng = random.Random(8903)

    # Exact HVBG footprints on Kirchberg hill (gy=232.5m!):
    # 15th-c. Choir Wehrturm: (11948.5, 53114.3), 5.3 x 5.9 m, deg = 0.4 deg, h = 22.1m
    # Nave sitting directly North of tower: (11949.0, 53108.5), 17.5 x 8.2 m, deg = 2.0 deg, h = 15.7m
    lr_t = LocalRot(fr, 11948.5, 53114.3, 1.5)
    lr_n = LocalRot(fr, 11949.0, 53108.5, 1.5)

    y_min_t, _, y_t = lr_t.min_max_h(-3.2, 3.2, -3.2, 3.2)
    y_min_n, _, y_n = lr_n.min_max_h(-9.0, 9.0, -4.5, 4.5)
    yb = min(y_t, y_n)
    y_skirt = min(y_min_t, y_min_n) - 7.5  # Deep hill skirt for steep Kirchberg!

    # --- 1. 15th-c. Fortified Buntsandstein Kirchberg Wehrturm (22.1m!) ---
    thu, thv = 2.85, 3.05
    y_tstone = yb + 10.6
    y_tslate = yb + 14.2
    lr_t.box(ab, -thu - 0.16, thu + 0.16, -thv - 0.16, thv + 0.16, y_skirt, yb + 1.35, M_REDSAND, M_REDSAND, 3.4)
    lr_t.box(ab, -thu, thu, -thv, thv, yb + 1.30, y_tstone, M_BUNT, M_BUNT, 3.8)
    for su, u_e in ((-1, -thu), (1, thu)):
        for sv, v_e in ((-1, -thv), (1, thv)):
            _add_quoin_column(ab, lr_t, u_e, v_e, su, sv, yb + 1.3, y_tstone - 0.1, M_REDSAND, 0.68)
    # Gothic pointed choir window & medieval arrow-slits
    _add_lancet_win(ab, lr_t, "S", 0.0, yb + 2.2, yb + 5.2, 1.05, thv, M_REDSAND, M_GLASS, 0.26)
    _add_lancet_win(ab, lr_t, "E", 0.0, yb + 2.2, yb + 5.2, 1.05, thu, M_REDSAND, M_GLASS, 0.26)
    add_recessed_window(ab, lr_t, "S", 0.0, yb + 7.2, yb + 8.4, 0.44, thv, M_REDSAND, M_DARK, M_REDSAND, 0.20, fast=True)

    # Overhanging dark-slate upper belfry stage with slatted louvers & golden clocks + concave octagonal spire!
    swu, swv = thu + 0.26, thv + 0.26
    lr_t.box(ab, -swu, swu, -swv, swv, y_tstone - 0.06, y_tslate, M_RSLATE, M_RSLATE, 3.2)
    for face, wc in (("S", swv), ("E", swu), ("W", -swu), ("N", -swv)):
        add_recessed_window(ab, lr_t, face, 0.0, y_tstone + 1.45, y_tslate - 0.55, 1.05, wc, M_DARK, M_DARK, M_DARK, 0.14, fast=True)
    add_sign_plate(ab, lr_t.pt(0.0, swv + 0.06, y_tstone + 0.72), lr_t.ev, lr_t.ez, 1.28, 1.28, "clock_dark", M_ATLAS, M_DARK, 0.05)
    add_sign_plate(ab, lr_t.pt(swu + 0.06, 0.0, y_tstone + 0.72), lr_t.eu, lr_t.ez, 1.28, 1.28, "clock_dark", M_ATLAS, M_DARK, 0.05)

    add_hipped_roof(ab, lr_t, swu + 0.14, swv + 0.14, y_tslate - 0.08, 2.05, M_RSLATE, hip_in=1.15, overhang=0.28)
    sp_base = lr_t.pt(0.0, 0.0, y_tslate + 1.05)
    ab.add_lathe(sp_base, [
        (2.25, 0.00), (1.78, 1.15), (1.28, 2.95), (0.76, 5.10), (0.28, 6.75), (0.06, 7.85),
    ], 8, M_RSLATE, 3.0, smooth=False, phase=math.pi / 8.0)
    _add_spire_cross(ab, sp_base + Vector((0, 0, 7.80)), h_rod=2.15, m_rod=M_GOLD, weathercock=True)

    # --- 2. Historic Buntsandstein + Fachwerk Hall Nave on Kirchberg (17.5 x 8.2m) ---
    nhu, nhv = 8.65, 4.15
    y_mid = yb + 4.05
    y_neave = yb + 7.25
    lr_n.box(ab, -nhu, nhu, -nhv, nhv, y_skirt, y_mid, M_BUNT, M_BUNT, 3.8)
    lr_n.box(ab, -nhu - 0.14, nhu + 0.14, -nhv - 0.14, nhv + 0.14, y_mid - 0.05, y_neave, M_FW_DARK, M_FW_DARK, 3.6)
    for pu in (-5.6, -2.0, 2.0, 5.6):
        _add_round_arch_win(ab, lr_n, "N", pu, yb + 2.0, yb + 6.0, 1.22, -nhv - 0.14, M_REDSAND, M_GLASS, 0.22, fast=False)
        if abs(pu) > 3.2:
            _add_round_arch_win(ab, lr_n, "S", pu, yb + 2.0, yb + 6.0, 1.22, nhv + 0.14, M_REDSAND, M_GLASS, 0.22, fast=False)
    add_recessed_window(ab, lr_n, "W", 0.0, yb + 0.2, yb + 2.9, 1.50, -nhu, M_REDSAND, M_TIMBER, M_REDSAND, 0.26, fast=True)
    # Dark red-brown / slate hipped roof matching 03_sat_sec3_z18.png!
    add_hipped_roof(ab, lr_n, nhu + 0.14, nhv + 0.14, y_neave, 4.85, M_RBROWN, hip_in=2.8, overhang=0.42)

    # Heritage board on SE Kirchberg approach
    _add_heritage_board(ab, fr, 11960.5, 53120.5, -24.0, "niederjossa", zone)

    # --- 3. Surrounding Niederjossa A 7 / B 62 Village Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - 11949.0, o["cz"] - 53111.0) < 17.5:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.0)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w89_glb(ab, mats, "NiederaulaNiederjossaKirche", "niederaula_niederjossa_kirche")


# =============================================================================
# SECTOR 4: WILDECK-RICHELSDORF (DOUBLE HERO: 29m Patronatskirche + 1598 Herrenhaus!)
# =============================================================================
def build_richelsdorf():
    clear_scene()
    mats = make_w89_materials()
    ab = ArchBuilder()
    zone = "sec4"
    ax, az = ANCHORS["wildeck_richelsdorf_dorfkirche"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["wildeck_richelsdorf_dorfkirche"]
    rng = random.Random(8904)

    # Exact HVBG footprints (verified 1:1 on 04_sat_sec4_z18.png, 08b & 08c Wikimedia photos!):
    # 1) 29.0m Patronatskirche Tower: (42737.9, 30380.3), 7.9 x 7.7 m, deg = -22.0 deg, gy=254.3, h=29.0m
    #    Patronatskirche Nave:        (42746.0, 30365.0), 18.8 x 12.0 m, deg = -22.0 deg, gy=251.4, h=18.9m
    # 2) 1598 Renaissance Herrenhaus: (42728.5, 30384.0) & (42733.3, 30367.6) -- L-shaped manor right SW/W of church!
    lr_t = LocalRot(fr, 42737.9, 30380.3, -22.0)
    lr_n = LocalRot(fr, 42746.0, 30365.0, -22.0)
    lr_h = LocalRot(fr, 42726.0, 30378.0, -22.0)

    y_min_t, _, y_t = lr_t.min_max_h(-4.2, 4.2, -4.2, 4.2)
    y_min_n, _, y_n = lr_n.min_max_h(-9.5, 9.5, -6.2, 6.2)
    y_min_h, _, y_h = lr_h.min_max_h(-9.0, 9.0, -6.0, 6.0)
    yb_c = min(y_t, y_n)
    yb_h = y_h
    y_skirt = min(y_min_t, y_min_n, y_min_h) - 6.5

    # --- HERO A: 29.0m PATRONATSKIRCHE RICHELSDORF (1:1 match to 08c_wiki_richelsdorf_ext.jpg!) ---
    thu, thv = 3.85, 3.85
    y_tcream = yb_c + 13.8
    y_tslate = yb_c + 17.8
    # Cream-ochre plastered masonry shaft + red-sandstone corner quoins (exact 1:1 08c photo!)
    lr_t.box(ab, -thu - 0.14, thu + 0.14, -thv - 0.14, thv + 0.14, y_skirt, yb_c + 1.25, M_REDSAND, M_REDSAND, 3.4)
    lr_t.box(ab, -thu, thu, -thv, thv, yb_c + 1.20, y_tcream, M_CREAM, M_CREAM, 4.0)
    for su, u_e in ((-1, -thu), (1, thu)):
        for sv, v_e in ((-1, -thv), (1, thv)):
            _add_quoin_column(ab, lr_t, u_e, v_e, su, sv, yb_c + 1.2, y_tcream - 0.1, M_REDSAND, 0.72)

    # Overhanging flared dark-slate belfry box with twin small vertical slatted louvers (1:1 08c photo!)
    swu, swv = thu + 0.28, thv + 0.28
    lr_t.box(ab, -swu, swu, -swv, swv, y_tcream - 0.08, y_tslate, M_RSLATE, M_RSLATE, 3.2)
    for face, wc in (("S", swv), ("N", -swv), ("E", swu), ("W", -swu)):
        add_recessed_window(ab, lr_t, face, -0.45, y_tcream + 2.0, y_tcream + 3.25, 0.56, wc, M_DARK, M_DARK, M_DARK, 0.14, fast=True)
        add_recessed_window(ab, lr_t, face,  0.45, y_tcream + 2.0, y_tcream + 3.25, 0.56, wc, M_DARK, M_DARK, M_DARK, 0.14, fast=True)

    # Flared dark-slate hip -> octagonal slate drum -> Baroque Welsche Haube -> OPEN OCTAGONAL PILLARED LANTERN -> bell cap!
    add_hipped_roof(ab, lr_t, swu + 0.16, swv + 0.16, y_tslate - 0.08, 2.05, M_RSLATE, hip_in=1.65, overhang=0.30)
    d_base = lr_t.pt(0.0, 0.0, y_tslate + 0.95)
    ab.add_lathe(d_base, [
        (2.85, 0.00), (2.75, 2.25), (2.96, 2.45),                          # Octagonal slate drum + cornice
        (2.68, 3.15), (2.22, 4.10), (1.32, 4.95),                          # Bulbous Baroque Welsche Haube
    ], 8, M_RSLATE, 3.2, smooth=False, phase=math.pi / 8.0)
    # Slender OPEN octagonal lantern with 8 dark-slate corner columns (1:1 08b & 08c photos!)
    lan_z0 = 4.90
    lan_z1 = 7.15
    ab.add_lathe(d_base + Vector((0, 0, lan_z0)), [(1.02, 0.0), (1.02, lan_z1 - lan_z0)], 8, M_DARK, 2.0, smooth=False, phase=math.pi / 8.0)
    for k in range(8):
        ang = math.pi / 8.0 + k * math.pi / 4.0
        p0 = d_base + Vector((1.22 * math.cos(ang), 1.22 * math.sin(ang), lan_z0))
        ab.add_textured_cyl(p0, p0 + Vector((0, 0, lan_z1 - lan_z0)), 0.12, 0.11, 6, M_RSLATE, M_RSLATE)
    # Miniature upper bell cap + golden orb & weathervane (~29.0m total!)
    ab.add_lathe(d_base + Vector((0, 0, lan_z1)), [
        (1.42, 0.00), (1.28, 0.35), (0.92, 0.95), (0.38, 1.55), (0.06, 2.25),
    ], 8, M_RSLATE, 2.4, smooth=False, phase=math.pi / 8.0)
    _add_spire_cross(ab, d_base + Vector((0, 0, lan_z1 + 2.20)), h_rod=2.45, m_rod=M_GOLD, weathercock=True)

    # Patronatskirche Hall Nave (18.8 x 12.0m, cream plaster + red-sandstone quoins + bright terracotta clay roof!)
    nhu, nhv = 9.2, 5.8
    y_neave = yb_c + 7.65
    lr_n.box(ab, -nhu, nhu, -nhv, nhv, y_skirt, yb_c + 1.25, M_BUNT, M_REDSAND, 3.6)
    lr_n.box(ab, -nhu, nhu, -nhv, nhv, yb_c + 1.20, y_neave, M_CREAM, M_CREAM, 4.0)
    for pu in (-5.6, -1.8, 1.8, 5.6):
        _add_round_arch_win(ab, lr_n, "S", pu, yb_c + 2.2, yb_c + 6.2, 1.32,  nhv, M_REDSAND, M_GLASS, 0.24, fast=False)
        _add_round_arch_win(ab, lr_n, "N", pu, yb_c + 2.2, yb_c + 6.2, 1.32, -nhv, M_REDSAND, M_GLASS, 0.24, fast=False)
    add_hipped_roof(ab, lr_n, nhu, nhv, y_neave, 5.25, M_RCLAY, hip_in=2.8, overhang=0.45)

    # --- HERO B: 1598 RENAISSANCE HERRENHAUS / SCHLOSS RICHELSDORF (1:1 match to 08b_wiki photo!) ---
    # Heavy red-sandstone rubble stone ground floor + golden-ochre corner quoins + Renaissance arched portal
    # + overhanging mahogany-timber-on-cream Fachwerk upper floor & gable + PROJECTING OCTAGONAL FACHWERK TURRET!
    hhu, hhv = 7.45, 4.85
    y_hmid = yb_h + 4.15
    y_heave = yb_h + 7.65
    lr_h.box(ab, -hhu, hhu, -hhv, hhv, y_skirt, y_hmid, M_BUNT, M_BUNT, 3.6)
    for su, u_e in ((-1, -hhu), (1, hhu)):
        for sv, v_e in ((-1, -hhv), (1, hhv)):
            _add_quoin_column(ab, lr_h, u_e, v_e, su, sv, yb_h + 0.1, y_hmid - 0.08, M_OCHRE, 0.65)
    # Renaissance arched stone portal on South manor wall + paired white ground windows (1:1 08b photo!)
    _add_round_arch_win(ab, lr_h, "S", 3.6, yb_h + 0.15, yb_h + 3.05, 1.55, hhv, M_OCHRE, M_TIMBER, 0.30)
    for pu in (-1.2, -0.1):
        add_recessed_window(ab, lr_h, "S", pu, yb_h + 1.45, yb_h + 2.85, 0.92, hhv, M_WHITE, M_GLASS, M_OCHRE, 0.18, fast=False)
    # Overhanging dark-mahogany-on-cream Fachwerk upper floor (M_FW_MAHOG, 1:1 08b photo!)
    whu, whv = hhu + 0.22, hhv + 0.22
    lr_h.box(ab, -whu, whu, -whv, whv, y_hmid - 0.06, y_heave, M_FW_MAHOG, M_FW_MAHOG, 3.6)
    lr_h.box(ab, -whu - 0.08, whu + 0.08, -whv - 0.08, whv + 0.08, y_hmid - 0.16, y_hmid + 0.08, M_TIMBER, M_TIMBER, 2.5)
    for pu in (-4.4, -1.5, 1.6, 4.4):
        add_recessed_window(ab, lr_h, "S", pu, y_hmid + 0.95, y_heave - 0.55, 1.15,  whv, M_WHITE, M_GLASS, M_TIMBER, 0.18, fast=False)
        add_recessed_window(ab, lr_h, "N", pu, y_hmid + 0.95, y_heave - 0.55, 1.15, -whv, M_WHITE, M_GLASS, M_TIMBER, 0.18, fast=False)
    for pv in (-2.4, -0.8, 0.8, 2.4):
        add_recessed_window(ab, lr_h, "W", pv, y_hmid + 0.95, y_heave - 0.55, 1.05, -whu, M_WHITE, M_GLASS, M_TIMBER, 0.18, fast=False)
    # Steep terracotta-orange clay gabled roof + dark-slate long attic dormer (1:1 08b photo!)
    add_gabled_roof(ab, lr_h, whu, whv, y_heave, 5.15, M_RCLAY, M_FW_MAHOG, overhang=0.42)
    lr_h.box(ab, -3.5, 3.2, 1.8, 4.1, y_heave + 0.85, y_heave + 2.75, M_RSLATE, M_RSLATE, 2.6)
    for pu in (-2.2, -0.8, 0.8, 2.2):
        add_recessed_window(ab, lr_h, "S", pu, y_heave + 1.15, y_heave + 2.35, 0.92, 4.1, M_WHITE, M_GLASS, M_DARK, 0.14, fast=True)

    # ICONIC PROJECTING OCTAGONAL FACHWERK CORNER STAIR TURRET (Erkerturm) with conical clay roof (1:1 08b photo!)
    et_pt = lr_h.pt(hhu - 0.5, hhv + 0.85, yb_h)
    ab.add_lathe(et_pt, [(2.10, -5.5), (2.10, 2.45)], 8, M_BUNT, 3.0, smooth=False, phase=math.pi / 8.0)
    ab.add_lathe(et_pt, [(2.18, 2.40), (2.18, 7.65)], 8, M_FW_MAHOG, 3.2, smooth=False, phase=math.pi / 8.0)
    ab.add_lathe(et_pt + Vector((0, 0, 7.60)), [
        (2.45, 0.00), (1.75, 0.95), (0.95, 2.05), (0.06, 3.25),
    ], 8, M_RCLAY, 2.6, smooth=False, phase=math.pi / 8.0)
    ab.add_textured_cyl(et_pt + Vector((0, 0, 10.80)), et_pt + Vector((0, 0, 11.75)), 0.04, 0.02, 6, M_GOLD, M_GOLD)

    # Heritage board on SE Kirchrain approach showcasing both Patronatskirche & Herrenhaus!
    _add_heritage_board(ab, fr, 42736.0, 30392.5, -18.0, "richelsdorf", zone)

    # --- 3. Surrounding Richelsdorf Copper-Mining Village Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - 42738.0, o["cz"] - 30374.0) < 25.0:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.0)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w89_glb(ab, mats, "WildeckRichelsdorfDorfkirche", "wildeck_richelsdorf_dorfkirche")


if __name__ == "__main__":
    build_arenborn()
    build_altenhasungen()
    build_niederjossa()
    build_richelsdorf()
    print("[WAVE89] All 4 GLBs exported cleanly.")
