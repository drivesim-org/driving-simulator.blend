#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 77 Hero Landmark Builder (4 modular GLBs, <= 3.45 MB each, 0 Draco, 0 WebP, 0 Cyrillic):
  1. twistetal_berndorf_waldeck.glb      - 12th-c. Romanesque Basilica Ev. Kirche Berndorf
  2. helsa_wickenrode_kirche.glb         - 1786 Late-Baroque Ev. Kirche Wickenrode + Wehrmauer
  3. niederaula_kerspenhausen_fulda.glb  - 1512/1768 Ev. Kirche Kerspenhausen (33.8m Zwiebelturm)
  4. borken_arnsbach_schwalm.glb         - 1606/1883 Ev. Johanneskirche Arnsbach (4 Wichhaeuschen)
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave77_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_CREAM, M_WHITE, M_LIME, M_BROWNS, M_BUNT, M_REDSAND,
    M_FW_DARK, M_FW_RED, M_RSLATE, M_RCLAY, M_RBROWN,
    M_GLASS, M_DARK, M_TIMBER, M_GOLD, M_CONC, M_ATLAS,
    terrain_h, clear_scene, make_w77_materials, LocalFrame, LocalRot,
    ArchBuilder, add_sign_plate, add_recessed_window,
    add_gabled_roof, add_hipped_roof, add_village_house, export_w77_glb,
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
        u0 = u_edge - lu if su > 0 else u_edge
        u1 = u_edge + 0.08 if su > 0 else u_edge + lu
        if su < 0:
            u0 = u_edge - 0.08
        v0 = v_edge - lv if sv > 0 else v_edge - 0.08
        v1 = v_edge + 0.08 if sv > 0 else v_edge + lv
        lr.box(ab, u0, u1, v0, v1, y, yn - 0.04, m_quoin, m_quoin, 2.5)
        y = yn
        idx += 1


def _add_round_arch_win(ab, lr, face, pos, y0, y1, w, wall_coord, m_frame, m_glass, depth=0.22):
    """Deeply splayed Romanesque/Baroque round-arched window."""
    add_recessed_window(ab, lr, face, pos, y0, y1 - w * 0.32, w, wall_coord, m_frame, m_glass, m_frame, depth=depth, fast=True)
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
    pts = []
    for k in range(segs + 1):
        a = math.pi * k / segs
        pts.append(c + n * 0.035 + r * (hw * math.cos(a)) + u * (hw * 0.92 * math.sin(a)))
    for k in range(segs):
        ab.add_tri(c + n * 0.035, pts[k], pts[k + 1], [(0.5, 0.0), (0.0, 1.0), (1.0, 1.0)], m_glass)
        ab.add_beam(pts[k] + n * 0.09, pts[k + 1] + n * 0.09, 0.11, depth * 0.58, m_frame)


def _add_lancet_win(ab, lr, face, pos, y0, y1, w, wall_coord, m_frame, m_glass, depth=0.24):
    """Pointed Gothic lancet window with recessed jambs, stone frame & pointed arch head."""
    arch_h = w * 0.85
    y_spring = y1 - arch_h
    add_recessed_window(ab, lr, face, pos, y0, y_spring, w, wall_coord, m_frame, m_glass, m_frame, depth=depth, fast=False)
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
        ab.add_beam(a + out, b + out, 0.11, depth * 0.60, m_frame)


def _add_spire_cross(ab, top_pt, h_rod=2.4, m_rod=M_GOLD, weathercock=True):
    ab.add_textured_cyl(top_pt, top_pt + Vector((0, 0, h_rod)), 0.055, 0.032, 8, m_rod, m_rod)
    # Golden orb
    ab.add_lathe(top_pt + Vector((0, 0, h_rod * 0.22)), [
        (0.02, -0.22), (0.22, -0.10), (0.26, 0.0), (0.22, 0.10), (0.02, 0.22)
    ], 10, M_GOLD, 1.0, smooth=True)
    # Cross bar
    cz = h_rod * 0.68
    ab.add_beam(top_pt + Vector((-0.52, 0, cz)), top_pt + Vector((0.52, 0, cz)), 0.07, 0.07, m_rod)
    if weathercock:
        vz = h_rod * 0.94
        ab.add_beam(top_pt + Vector((-0.34, 0, vz)), top_pt + Vector((0.40, 0, vz)), 0.05, 0.26, M_GOLD)
        ab.add_beam(top_pt + Vector((0.28, 0, vz + 0.10)), top_pt + Vector((0.44, 0, vz + 0.22)), 0.05, 0.14, M_GOLD)


def _add_heritage_board(ab, fr, wx, wz, deg, key, zone):
    """Freestanding dark-timber heritage info lectern with twin posts and cap roof."""
    lr = LocalRot(fr, wx, wz, deg)
    y0 = terrain_h(wx, wz, zone)
    lr.box(ab, -1.18, -1.04, -0.09, 0.09, y0 - 1.4, y0 + 2.38, M_TIMBER, M_TIMBER, 2.0)
    lr.box(ab,  1.04,  1.18, -0.09, 0.09, y0 - 1.4, y0 + 2.38, M_TIMBER, M_TIMBER, 2.0)
    add_gabled_roof(ab, lr, 1.32, 0.34, y0 + 2.32, 0.42, M_RSLATE, M_TIMBER, overhang=0.14)
    add_sign_plate(ab, lr.pt(0.0, 0.07, y0 + 1.56), lr.ev, lr.ez, 2.06, 0.96, key, M_ATLAS, M_TIMBER, 0.05)
    add_sign_plate(ab, lr.pt(0.0, -0.07, y0 + 1.56), -lr.ev, lr.ez, 2.06, 0.96, key, M_ATLAS, M_TIMBER, 0.05)


# =============================================================================
# SECTOR 1: TWISTETAL-BERNDORF (12th-c. Romanesque Basilica Ev. Kirche Berndorf)
# =============================================================================
def build_berndorf():
    clear_scene()
    mats = make_w77_materials()
    ab = ArchBuilder()
    zone = "sec1"
    ax, az = ANCHORS["twistetal_berndorf_waldeck"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["twistetal_berndorf_waldeck"]
    rng = random.Random(7701)

    # Exact HVBG footprints:
    # West Tower: (-34705.1, -6307.9), 6.0 x 7.2 m, deg = 0.8
    # Basilica Nave + East Choir: (-34695.1, -6307.6), 14.1 x 8.8 m, deg = 0.8
    lr_t = LocalRot(fr, -34705.1, -6307.9, 0.8)
    lr_n = LocalRot(fr, -34695.1, -6307.6, 0.8)

    y_min_t, _, y_t = lr_t.min_max_h(-3.2, 3.2, -3.8, 3.8)
    y_min_n, _, y_n = lr_n.min_max_h(-7.5, 9.5, -5.4, 5.4)
    yb = min(y_t, y_n)
    y_skirt = min(y_min_t, y_min_n) - 6.0

    # --- 1. Massive Romanesque West Tower (pale Muschelkalk ashlar M_LIME) ---
    thu, thv = 3.10, 3.65
    y_teave = yb + 15.6
    # Base plinth + main tower body
    lr_t.box(ab, -thu - 0.16, thu + 0.16, -thv - 0.16, thv + 0.16, y_skirt, yb + 1.25, M_LIME, M_LIME, 3.4)
    lr_t.box(ab, -thu, thu, -thv, thv, yb + 1.15, y_teave, M_LIME, M_LIME, 3.8)

    # Horizontal stone stringcourses on West Tower
    for sy in (yb + 6.2, yb + 11.0, y_teave - 0.22):
        lr_t.box(ab, -thu - 0.12, thu + 0.12, -thv - 0.12, thv + 0.12, sy, sy + 0.24, M_LIME, M_LIME, 3.0)

    # Paired Romanesque bifora sound windows on South and North faces (as in Wikimedia photo!)
    for face, wc in (("S", thv), ("N", -thv)):
        # Recessed arch recess frame
        _add_round_arch_win(ab, lr_t, face, -0.62, yb + 12.1, yb + 14.4, 0.86, wc, M_LIME, M_DARK, 0.26)
        _add_round_arch_win(ab, lr_t, face,  0.62, yb + 12.1, yb + 14.4, 0.86, wc, M_LIME, M_DARK, 0.26)
        # Central colonnette between paired bifora
        p0 = lr_t.pt(0.0, wc + (0.08 if face == "S" else -0.08), yb + 12.0)
        p1 = lr_t.pt(0.0, wc + (0.08 if face == "S" else -0.08), yb + 14.3)
        ab.add_textured_cyl(p0, p1, 0.11, 0.10, 8, M_LIME, M_LIME)

    # Twin small Romanesque arched openings on East face right under stepped gable & West face!
    for face, wc in (("E", thu), ("W", -thu)):
        _add_round_arch_win(ab, lr_t, face, -0.70, yb + 12.4, yb + 14.3, 0.72, wc, M_LIME, M_DARK, 0.22)
        _add_round_arch_win(ab, lr_t, face,  0.70, yb + 12.4, yb + 14.3, 0.72, wc, M_LIME, M_DARK, 0.22)

    # West entrance portal (recessed round arch)
    _add_round_arch_win(ab, lr_t, "W", 0.0, yb + 0.2, yb + 3.4, 1.85, -thu, M_LIME, M_TIMBER, 0.30)

    # Tower dark clock dials on South & West faces
    add_sign_plate(ab, lr_t.pt(0.0, thv + 0.06, yb + 9.2), lr_t.ev, lr_t.ez, 1.55, 1.55, "clock_dark", M_ATLAS, M_DARK, 0.06)
    add_sign_plate(ab, lr_t.pt(-thu - 0.06, 0.0, yb + 9.2), -lr_t.eu, lr_t.ez, 1.55, 1.55, "clock_dark", M_ATLAS, M_DARK, 0.06)

    # TRUE 3D Stepped Gables (Treppengiebel) on East & West faces of the West Tower (ridge runs E-W!)
    # As verified 1:1 in 05_wiki_berndorf.jpg: 5 clean stone masonry steps on East & West gables,
    # dark-slate saddle roof spanning between them with eaves overhanging N & S faces!
    h_tgable = 4.6
    # Dark-slate saddle roof tucked between the stepped gable walls
    ou_r = thu - 0.36
    ov_r = thv + 0.42
    p_sw = lr_t.pt(-ou_r,  ov_r, y_teave - 0.20)
    p_se = lr_t.pt( ou_r,  ov_r, y_teave - 0.20)
    p_ne = lr_t.pt( ou_r, -ov_r, y_teave - 0.20)
    p_nw = lr_t.pt(-ou_r, -ov_r, y_teave - 0.20)
    r_w  = lr_t.pt(-ou_r, 0.0, y_teave + h_tgable - 0.35)
    r_e  = lr_t.pt( ou_r, 0.0, y_teave + h_tgable - 0.35)
    su_r = (2 * ou_r) / 3.8
    sl_r = math.hypot(ov_r, h_tgable) / 3.8
    ab.add_quad(p_sw, p_se, r_e, r_w, [(0, 0), (su_r, 0), (su_r, sl_r), (0, sl_r)], M_RSLATE)
    ab.add_quad(p_ne, p_nw, r_w, r_e, [(0, 0), (su_r, 0), (su_r, sl_r), (0, sl_r)], M_RSLATE)

    # 5-tier stepped stone gable walls on BOTH East (+thu) and West (-thu) ends!
    steps = [
        (thv + 0.04, 0.00, 1.05),
        (thv * 0.80, 1.00, 2.00),
        (thv * 0.60, 1.95, 2.95),
        (thv * 0.40, 2.90, 3.85),
        (thv * 0.22, 3.80, 4.65),
    ]
    for u0_g, u1_g in ((thu - 0.56, thu + 0.04), (-thu - 0.04, -thu + 0.56)):
        for hv_s, dy0, dy1 in steps:
            lr_t.box(ab, u0_g, u1_g, -hv_s, hv_s, y_teave + dy0, y_teave + dy1, M_LIME, M_LIME, 3.2)
            # Stone coping slab on each step
            lr_t.box(ab, u0_g - 0.05, u1_g + 0.05, -hv_s - 0.06, hv_s + 0.06,
                     y_teave + dy1 - 0.14, y_teave + dy1 + 0.04, M_CONC, M_CONC, 2.5)

    # Slender octagonal dark-slate Dachreiter lantern + needle spire + golden weathercock!
    dach_base = lr_t.pt(0.0, 0.0, y_teave + h_tgable - 0.90)
    ab.add_lathe(dach_base, [
        (1.22, 0.00), (1.22, 2.40), (1.34, 2.55), (1.12, 3.25),
        (0.95, 4.10), (0.64, 7.60), (0.28, 10.60), (0.06, 12.20),
    ], 8, M_RSLATE, 3.2, smooth=False, phase=math.pi / 8.0)
    # Tiny dark louvered slits on octagonal Dachreiter drum
    for k in range(8):
        ang = k * math.pi / 4.0
        n_dir = Vector((math.cos(ang), math.sin(ang), 0.0))
        r_dir = Vector((-math.sin(ang), math.cos(ang), 0.0))
        lc = dach_base + n_dir * 1.18 + Vector((0, 0, 1.55))
        ab.add_quad(lc - r_dir * 0.16 - Vector((0, 0, 0.34)), lc + r_dir * 0.16 - Vector((0, 0, 0.34)),
                    lc + r_dir * 0.16 + Vector((0, 0, 0.34)), lc - r_dir * 0.16 + Vector((0, 0, 0.34)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_DARK)
    _add_spire_cross(ab, dach_base + Vector((0, 0, 12.15)), h_rod=2.1, m_rod=M_GOLD, weathercock=True)

    # --- 2. Three-Aisled Romanesque Basilica Nave + Lean-to Side Aisles ---
    # Central Clerestory Nave: u in [-7.2, +4.2], v in [-2.85, +2.85]
    y_neave = yb + 9.4
    lr_n.box(ab, -7.2, 4.2, -2.85, 2.85, y_skirt, y_neave, M_LIME, M_LIME, 3.8)
    # Steep dark-slate gabled nave roof with slight overhang & East gable chimney-cap (as in photo!)
    add_gabled_roof(ab, lr_n, 5.70, 2.85, y_neave, 5.45, M_RSLATE, M_LIME, overhang=0.35, uc=-1.50, vc=0.0)
    # Tiny slate ridge stone cap at East nave gable peak (characteristic Berndorf detail in photo!)
    lr_n.box(ab, 3.70, 4.30, -0.42, 0.42, y_neave + 4.95, y_neave + 6.05, M_RSLATE, M_RSLATE, 2.0)

    # Deep-splayed round-arched Romanesque clerestory windows (3 bays S & N)
    for pu in (-4.8, -1.5, 1.8):
        _add_round_arch_win(ab, lr_n, "S", pu, yb + 6.7, yb + 8.45, 0.92, 2.85, M_LIME, M_GLASS, 0.28)
        _add_round_arch_win(ab, lr_n, "N", pu, yb + 6.7, yb + 8.45, 0.92, -2.85, M_LIME, M_GLASS, 0.28)

    # South & North Lean-to Side Aisles (u in [-7.1, +4.0], v in [2.85..5.10] and [-5.10..-2.85])
    y_aeave = yb + 4.45
    y_atop = yb + 6.25
    for sign_v in (1.0, -1.0):
        v_in = sign_v * 2.82
        v_out = sign_v * 5.05
        lr_n.box(ab, -7.1, 4.0, min(v_in, v_out), max(v_in, v_out), y_skirt, y_aeave, M_LIME, M_LIME, 3.6)
        # Sloped dark-slate lean-to aisle roof
        v_ov = sign_v * 5.38
        p_w_out = lr_n.pt(-7.25, v_ov, y_aeave - 0.16)
        p_e_out = lr_n.pt( 4.15, v_ov, y_aeave - 0.16)
        p_e_in  = lr_n.pt( 4.15, v_in, y_atop)
        p_w_in  = lr_n.pt(-7.25, v_in, y_atop)
        if sign_v > 0:
            ab.add_quad(p_w_out, p_e_out, p_e_in, p_w_in, [(0, 0), (3.0, 0), (3.0, 0.8), (0, 0.8)], M_RSLATE)
        else:
            ab.add_quad(p_e_out, p_w_out, p_w_in, p_e_in, [(0, 0), (3.0, 0), (3.0, 0.8), (0, 0.8)], M_RSLATE)
        # Side aisle triangular gable end caps
        ab.add_tri(lr_n.pt(4.0, v_in, y_aeave), lr_n.pt(4.0, v_out, y_aeave), lr_n.pt(4.0, v_in, y_atop),
                   [(0, 0), (1, 0), (0, 1)], M_LIME)
        # Heavy stepped stone buttresses along the side aisle wall (as seen prominently in photo!)
        for bu in (-6.6, -3.2, 0.2, 3.5):
            b_v0 = min(v_out, v_out + sign_v * 0.92)
            b_v1 = max(v_out, v_out + sign_v * 0.92)
            lr_n.box(ab, bu - 0.44, bu + 0.44, b_v0, b_v1, y_skirt, y_aeave - 0.15, M_LIME, M_CONC, 3.0)
            b_v0b = min(v_out, v_out + sign_v * 1.18)
            b_v1b = max(v_out, v_out + sign_v * 1.18)
            lr_n.box(ab, bu - 0.50, bu + 0.50, b_v0b, b_v1b, y_skirt, yb + 2.0, M_LIME, M_CONC, 3.0)
        # Small aisle windows between buttresses
        f_side = "S" if sign_v > 0 else "N"
        for wu in (-4.9, -1.5, 1.85):
            _add_round_arch_win(ab, lr_n, f_side, wu, yb + 1.95, yb + 3.45, 0.78, v_out, M_LIME, M_GLASS, 0.24)

    # --- 3. Square Buttressed Romanesque East Choir (u in [4.0, 10.6], v in [-3.45, 3.45]) ---
    y_ceave = yb + 6.95
    lr_n.box(ab, 4.0, 10.6, -3.45, 3.45, y_skirt, y_ceave, M_LIME, M_LIME, 3.8)
    add_gabled_roof(ab, lr_n, 3.35, 3.45, y_ceave, 4.35, M_RSLATE, M_LIME, overhang=0.35, uc=7.30, vc=0.0)
    # Massive East choir corner buttresses (prominently visible on SE corner in photo!)
    for sign_v in (1.0, -1.0):
        v_c = sign_v * 3.45
        b0 = min(v_c, v_c + sign_v * 0.95)
        b1 = max(v_c, v_c + sign_v * 0.95)
        lr_n.box(ab, 9.65, 10.65, b0, b1, y_skirt, y_ceave - 0.4, M_LIME, M_CONC, 3.0)
        b0p = min(v_c, v_c + sign_v * 1.25)
        b1p = max(v_c, v_c + sign_v * 1.25)
        lr_n.box(ab, 9.55, 10.75, b0p, b1p, y_skirt, yb + 2.1, M_LIME, M_CONC, 3.0)
    # Deeply splayed East choir lancet window + South & North choir windows
    _add_round_arch_win(ab, lr_n, "E", 0.0, yb + 3.2, yb + 5.6, 0.95, 10.6, M_LIME, M_GLASS, 0.30)
    _add_round_arch_win(ab, lr_n, "S", 7.3, yb + 3.0, yb + 5.3, 0.92, 3.45, M_LIME, M_GLASS, 0.28)
    _add_round_arch_win(ab, lr_n, "N", 7.3, yb + 3.0, yb + 5.3, 0.92, -3.45, M_LIME, M_GLASS, 0.28)

    # Low stone churchyard retaining apron & heritage board on SE approach
    _add_heritage_board(ab, fr, -34681.0, -6295.5, -28.0, "berndorf", zone)

    # --- 4. Surrounding Berndorf Waldeck Village Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - (-34700.0), o["cz"] - (-6307.7)) < 17.5:
            continue
        cands.append(o)
    picked = _dedup_obbs(cands, 7.0)[:38]
    for o in picked:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w77_glb(ab, mats, "TwistetalBerndorfWaldeck", "twistetal_berndorf_waldeck")


# =============================================================================
# SECTOR 2: HELSA-WICKENRODE (1786 Late-Baroque Ev. Kirche + Wehrmauer)
# =============================================================================
def build_wickenrode():
    clear_scene()
    mats = make_w77_materials()
    ab = ArchBuilder()
    zone = "sec2"
    ax, az = ANCHORS["helsa_wickenrode_kirche"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["helsa_wickenrode_kirche"]
    rng = random.Random(7702)

    # Exact HVBG footprints:
    # West Dachturm Tower: (22937.5, -705.7), 6.2 x 5.7 m, deg = 63.5
    # Late-Baroque Hall Nave: (22942.8, -696.4), 15.7 x 12.9 m, deg = 61.3
    # Vector from Nave center to Tower center = (-5.3, -9.3), angle = atan2(-9.3, -5.3) = -119.7 deg
    # So along deg = 61.3 deg: u_axis = (cos 61.3, sin 61.3) = (0.480, 0.877) -> tower is at u = -10.7 m!
    # Wait: let's center lr on the overall hall+tower axis at (22941.2, -699.2), deg = 61.3 deg!
    lr = LocalRot(fr, 22941.2, -699.2, 61.3)
    y_min, _, yb = lr.min_max_h(-10.0, 10.0, -7.2, 7.2)
    y_skirt = y_min - 6.5

    # --- 1. Historic Fortified Stone Churchyard Wall (Wehrmauer) ---
    # Wraps around the south/west/north edges of the raised churchyard terrace
    for u0, u1, v0, v1 in (
        (-13.8, 12.8,  9.2, 10.1),  # S/SW wall
        (-13.8, -12.9, -9.6, 10.1), # W/NW wall
        (-13.8, 12.8, -10.2, -9.3), # N/NE wall
        ( 12.0, 12.9, -10.2,  3.5), # E wall (leaves SE entrance open)
    ):
        ym, _, ya = lr.min_max_h(u0, u1, v0, v1)
        lr.box(ab, u0, u1, v0, v1, ym - 4.5, max(ya, yb - 0.3) + 1.85, M_BUNT, M_CONC, 3.6)
        lr.box(ab, u0 - 0.08, u1 + 0.08, v0 - 0.08, v1 + 0.08,
               max(ya, yb - 0.3) + 1.82, max(ya, yb - 0.3) + 2.02, M_REDSAND, M_REDSAND, 2.5)

    # --- 2. 1786 Late-Baroque Quarry-Stone Hall Nave (u in [-9.2, +9.2], v in [-6.5, +6.5]) ---
    hu, hv = 9.2, 6.5
    y_eave = yb + 8.6
    # Heavy stone plinth + main quarry-stone hall
    lr.box(ab, -hu - 0.18, hu + 0.18, -hv - 0.18, hv + 0.18, y_skirt, yb + 1.45, M_REDSAND, M_REDSAND, 3.6)
    lr.box(ab, -hu, hu, -hv, hv, yb + 1.35, y_eave, M_BUNT, M_BUNT, 4.0)

    # Dressed red-sandstone corner quoins on all 4 corners + stone cornice
    for su, u_e in ((-1, -hu), (1, hu)):
        for sv, v_e in ((-1, -hv), (1, hv)):
            _add_quoin_column(ab, lr, u_e, v_e, su, sv, yb + 1.4, y_eave - 0.1, M_REDSAND, 0.72)
    lr.box(ab, -hu - 0.22, hu + 0.22, -hv - 0.22, hv + 0.22, y_eave - 0.28, y_eave + 0.08, M_REDSAND, M_REDSAND, 3.0)

    # Tall Late-Baroque red-sandstone framed windows (4 bays along S & N, 2 bays on E, portal on W)
    for pu in (-5.6, -1.9, 1.9, 5.6):
        _add_round_arch_win(ab, lr, "S", pu, yb + 2.4, yb + 7.1, 1.42,  hv, M_REDSAND, M_GLASS, 0.26)
        _add_round_arch_win(ab, lr, "N", pu, yb + 2.4, yb + 7.1, 1.42, -hv, M_REDSAND, M_GLASS, 0.26)
    for pv in (-2.5, 2.5):
        _add_round_arch_win(ab, lr, "E", pv, yb + 2.5, yb + 7.0, 1.38,  hu, M_REDSAND, M_GLASS, 0.26)
    # West Baroque portal with stone pediment & double oak door
    _add_round_arch_win(ab, lr, "W", 0.0, yb + 0.2, yb + 4.1, 2.05, -hu, M_REDSAND, M_TIMBER, 0.32)
    _add_round_arch_win(ab, lr, "W", -3.8, yb + 2.8, yb + 6.8, 1.25, -hu, M_REDSAND, M_GLASS, 0.24)
    _add_round_arch_win(ab, lr, "W",  3.8, yb + 2.8, yb + 6.8, 1.25, -hu, M_REDSAND, M_GLASS, 0.24)

    # Bright terracotta-orange clay hipped roof (1:1 as in 06_wiki_wickenrode.jpg!)
    add_hipped_roof(ab, lr, hu, hv, y_eave, 5.8, M_RCLAY, hip_in=5.2, overhang=0.52)

    # --- 3. Iconic Square-to-Octagonal Dark-Slate Dachturm (Rising out of West roof hip!) ---
    # Centered at u_t = -6.0 (aligns directly over West HVBG tower footprint at (22937.5, -705.7)!)
    u_t = -5.6
    # Square dark-slate belfry shaft emerging cleanly through the hipped clay roof
    tw = 2.65
    y_t0 = y_eave + 1.8
    y_t1 = y_eave + 11.4
    lr.box(ab, u_t - tw, u_t + tw, -tw, tw, y_t0, y_t1, M_RSLATE, M_RSLATE, 3.6)

    # Round dark clocks & twin louvered sound openings on all 4 square tower faces!
    for face, wc in (("W", u_t - tw), ("E", u_t + tw), ("S", tw), ("N", -tw)):
        pos_c = 0.0 if face in ("W", "E") else u_t
        add_recessed_window(ab, lr, face, pos_c, y_eave + 8.3, y_eave + 10.4, 1.15, wc, M_DARK, M_DARK, M_DARK, 0.16, fast=True)
    # Clocks cleanly above hipped roof ridge (+5.8m -> clock center at +6.95m clears ridge by 0.42m!)
    add_sign_plate(ab, lr.pt(u_t - tw - 0.06, 0.0, y_eave + 6.95), -lr.eu, lr.ez, 1.42, 1.42, "clock_dark", M_ATLAS, M_DARK, 0.06)
    add_sign_plate(ab, lr.pt(u_t + tw + 0.06, 0.0, y_eave + 6.95),  lr.eu, lr.ez, 1.42, 1.42, "clock_dark", M_ATLAS, M_DARK, 0.06)
    add_sign_plate(ab, lr.pt(u_t,  tw + 0.06, y_eave + 6.95),       lr.ev, lr.ez, 1.42, 1.42, "clock_dark", M_ATLAS, M_DARK, 0.06)
    add_sign_plate(ab, lr.pt(u_t, -tw - 0.06, y_eave + 6.95),      -lr.ev, lr.ez, 1.42, 1.42, "clock_dark", M_ATLAS, M_DARK, 0.06)

    # Flared dark-slate cornice skirt -> narrower lantern stage -> pointed spire cap + golden weathervane!
    t_top = lr.pt(u_t, 0.0, y_t1)
    # 4-sided flared hip collar (oriented to match square shaft)
    # Square roof cornice transition via box + sloped hip skirt
    lr.box(ab, u_t - tw - 0.34, u_t + tw + 0.34, -tw - 0.34, tw + 0.34, y_t1 - 0.22, y_t1 + 0.16, M_RSLATE, M_RSLATE, 3.0)
    # Tapered dark-slate hip skirt to lantern base
    add_hipped_roof(ab, lr, tw + 0.10, tw + 0.10, y_t1 + 0.10, 2.25, M_RSLATE, hip_in=1.55, overhang=0.22, uc=u_t, vc=0.0)
    # Narrower upper slate lantern stage (as in Wikimedia photo!)
    lw = 1.62
    y_l0 = y_t1 + 1.75
    y_l1 = y_t1 + 5.25
    lr.box(ab, u_t - lw, u_t + lw, -lw, lw, y_l0, y_l1, M_RSLATE, M_RSLATE, 3.0)
    for face, wc in (("W", u_t - lw), ("E", u_t + lw), ("S", lw), ("N", -lw)):
        pos_c = 0.0 if face in ("W", "E") else u_t
        _add_round_arch_win(ab, lr, face, pos_c, y_l0 + 0.65, y_l1 - 0.55, 0.86, wc, M_DARK, M_DARK, 0.16)
    # Overhanging lantern cornice + pointed dark-slate pyramidal/octagonal cap + orb & cross!
    lr.box(ab, u_t - lw - 0.26, u_t + lw + 0.26, -lw - 0.26, lw + 0.26, y_l1 - 0.12, y_l1 + 0.16, M_RSLATE, M_RSLATE, 2.5)
    cap_base = lr.pt(u_t, 0.0, y_l1 + 0.12)
    ab.add_lathe(cap_base, [
        (2.10, 0.00), (1.72, 0.65), (1.18, 1.95), (0.58, 3.55), (0.06, 5.10),
    ], 8, M_RSLATE, 3.0, smooth=False, phase=math.pi / 8.0)
    _add_spire_cross(ab, cap_base + Vector((0, 0, 5.05)), h_rod=2.1, m_rod=M_GOLD, weathercock=True)

    # Heritage board outside the SE churchyard opening
    bx, bz = lr.wxz(11.6, 6.2)
    _add_heritage_board(ab, fr, bx, bz, 25.0, "wickenrode", zone)

    # --- 4. Surrounding Wickenrode Village Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - 22941.2, o["cz"] - (-699.2)) < 21.0:
            continue
        cands.append(o)
    picked = _dedup_obbs(cands, 7.0)[:38]
    for o in picked:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w77_glb(ab, mats, "HelsaWickenrodeKirche", "helsa_wickenrode_kirche")


# =============================================================================
# SECTOR 3: NIEDERAULA-KERSPENHAUSEN (1512/1768 Ev. Kirche + 33.8m Zwiebelturm)
# =============================================================================
def build_kerspenhausen():
    clear_scene()
    mats = make_w77_materials()
    ab = ArchBuilder()
    zone = "sec3"
    ax, az = ANCHORS["niederaula_kerspenhausen_fulda"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["niederaula_kerspenhausen_fulda"]
    rng = random.Random(7703)

    # Exact HVBG footprints:
    # East 33.8m Zwiebelturm Tower: (18125.7, 48757.1), 6.3 x 7.2 m, deg = -10.0
    # Nave: (18115.4, 48759.3), 15.4 x 8.6 m, deg = -13.8
    # Tower is ~10.5 m ENE of nave center along deg = -12.0 deg!
    lr_t = LocalRot(fr, 18125.7, 48757.1, -12.0)
    lr_n = LocalRot(fr, 18115.4, 48759.3, -12.0)

    y_min_t, _, y_t = lr_t.min_max_h(-3.4, 3.4, -3.8, 3.8)
    y_min_n, _, y_n = lr_n.min_max_h(-8.0, 8.0, -4.6, 4.6)
    yb = min(y_t, y_n)
    y_skirt = min(y_min_t, y_min_n) - 6.0

    # --- 1. Massive 1512 Buntsandstein Rubble East Tower (33.8 m total!) ---
    thu, thv = 3.25, 3.65
    y_tshaft = yb + 19.2
    lr_t.box(ab, -thu - 0.16, thu + 0.16, -thv - 0.16, thv + 0.16, y_skirt, yb + 1.25, M_REDSAND, M_REDSAND, 3.4)
    lr_t.box(ab, -thu, thu, -thv, thv, yb + 1.15, y_tshaft, M_BUNT, M_BUNT, 4.0)

    # Bold dressed red-sandstone corner quoins (1:1 as seen prominently in 07_wiki_kerspenhausen.jpg!)
    for su, u_e in ((-1, -thu), (1, thu)):
        for sv, v_e in ((-1, -thv), (1, thv)):
            _add_quoin_column(ab, lr_t, u_e, v_e, su, sv, yb + 1.2, y_tshaft - 0.2, M_REDSAND, 0.72)

    # Red-sandstone horizontal stringcourse around tower at nave-eave level & upper cornice
    for sy in (yb + 6.3, y_tshaft - 0.25):
        lr_t.box(ab, -thu - 0.14, thu + 0.14, -thv - 0.14, thv + 0.14, sy, sy + 0.26, M_REDSAND, M_REDSAND, 3.0)

    # Gothic pointed-arch medieval windows on lower tower ground floor (East, South, North - 1:1 photo!)
    _add_lancet_win(ab, lr_t, "E", 0.0, yb + 2.1, yb + 4.9, 1.02,  thu, M_REDSAND, M_GLASS, 0.26)
    _add_lancet_win(ab, lr_t, "S", 0.0, yb + 2.1, yb + 4.9, 1.02,  thv, M_REDSAND, M_GLASS, 0.26)
    _add_lancet_win(ab, lr_t, "N", 0.0, yb + 2.1, yb + 4.9, 1.02, -thv, M_REDSAND, M_GLASS, 0.26)

    # Small medieval arrow-slit windows & twin upper arched belfry openings on tower shaft
    for face, wc in (("E", thu), ("S", thv), ("N", -thv), ("W", -thu)):
        add_recessed_window(ab, lr_t, face, 0.0, yb + 10.6, yb + 11.7, 0.56, wc, M_REDSAND, M_DARK, M_REDSAND, 0.20, fast=True)
        _add_round_arch_win(ab, lr_t, face, 0.0, yb + 15.2, yb + 18.0, 1.18, wc, M_REDSAND, M_DARK, 0.24)

    # Clocks on East, South & North faces of stone tower right below belfry louvers
    add_sign_plate(ab, lr_t.pt(thu + 0.06, 0.0, yb + 13.6), lr_t.eu, lr_t.ez, 1.50, 1.50, "clock_dark", M_ATLAS, M_DARK, 0.06)
    add_sign_plate(ab, lr_t.pt(0.0, thv + 0.06, yb + 13.6), lr_t.ev, lr_t.ez, 1.50, 1.50, "clock_dark", M_ATLAS, M_DARK, 0.06)
    add_sign_plate(ab, lr_t.pt(0.0, -thv - 0.06, yb + 13.6), -lr_t.ev, lr_t.ez, 1.50, 1.50, "clock_dark", M_ATLAS, M_DARK, 0.06)

    # Soaring Dark-Slate Baroque Zwiebelturm (Onion Spire + Octagonal Lantern + Finial -> ~33.8 m!)
    z_base = lr_t.pt(0.0, 0.0, y_tshaft)
    # 4-sided flared transition collar from square masonry into octagonal onion dome
    add_hipped_roof(ab, lr_t, thu + 0.14, thv + 0.14, y_tshaft, 2.35, M_RSLATE, hip_in=1.55, overhang=0.30)
    # Sweeping Baroque bulbous Zwiebel onion + slender waist + open octagonal lantern + upper pear cap + spire!
    ab.add_lathe(z_base + Vector((0, 0, 1.55)), [
        (2.45, 0.00), (2.78, 0.95), (2.68, 2.05), (2.02, 3.10), (1.34, 4.05),  # Lower Baroque onion bulb
        (1.48, 4.30), (1.42, 6.70), (1.58, 6.95),                              # Octagonal lantern drum + cornice
        (1.68, 7.65), (1.44, 8.45), (0.88, 9.35), (0.38, 10.65), (0.06, 12.10), # Upper onion cap + needle
    ], 8, M_RSLATE, 3.2, smooth=False, phase=math.pi / 8.0)

    # Dark arched lantern windows around the octagonal lantern drum (offset R*0.97 so 0 clipping!)
    for k in range(8):
        ang = k * math.pi / 4.0
        n_dir = Vector((math.cos(ang), math.sin(ang), 0.0))
        r_dir = Vector((-math.sin(ang), math.cos(ang), 0.0))
        lc = z_base + Vector((0, 0, 1.55 + 5.50)) + n_dir * (1.42 * 0.97)
        ab.add_quad(lc - r_dir * 0.28 - Vector((0, 0, 0.82)), lc + r_dir * 0.28 - Vector((0, 0, 0.82)),
                    lc + r_dir * 0.28 + Vector((0, 0, 0.82)), lc - r_dir * 0.28 + Vector((0, 0, 0.82)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_DARK)
    _add_spire_cross(ab, z_base + Vector((0, 0, 13.60)), h_rod=2.4, m_rod=M_GOLD, weathercock=True)

    # --- 2. 1768 Johann Friedrich Jussow Buntsandstein Nave (West of East Tower) ---
    # Distance between lr_n and lr_t = 10.53 m; tower west edge is at u_n = +7.28 m -> nave u in [-7.8, +7.6]
    nhu, nhv = 7.7, 4.5
    y_neave = yb + 6.95
    lr_n.box(ab, -nhu - 0.15, nhu + 0.15, -nhv - 0.15, nhv + 0.15, y_skirt, yb + 1.10, M_REDSAND, M_REDSAND, 3.6)
    lr_n.box(ab, -nhu, nhu, -nhv, nhv, yb + 1.05, y_neave, M_BUNT, M_BUNT, 4.0)
    # Red-sandstone corner quoins on West corners & projecting eave cornice
    for sv, v_e in ((-1, -nhv), (1, nhv)):
        _add_quoin_column(ab, lr_n, -nhu, v_e, -1, sv, yb + 1.1, y_neave - 0.1, M_REDSAND, 0.68)
    lr_n.box(ab, -nhu - 0.20, nhu + 0.15, -nhv - 0.20, nhv + 0.20, y_neave - 0.25, y_neave + 0.08, M_REDSAND, M_REDSAND, 3.0)

    # Tall rectangular Jussow Baroque red-sandstone-framed windows (1:1 as in photo!)
    for pu in (-4.4, -0.5, 3.4):
        add_recessed_window(ab, lr_n, "S", pu, yb + 2.1, yb + 5.7, 1.32,  nhv, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False)
        add_recessed_window(ab, lr_n, "N", pu, yb + 2.1, yb + 5.7, 1.32, -nhv, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False)
    # Smaller rectangular window over red-sandstone side portal on East bay of North/South nave (as in photo!)
    add_recessed_window(ab, lr_n, "S", 5.6, yb + 0.2, yb + 2.45, 1.08,  nhv, M_REDSAND, M_TIMBER, M_REDSAND, 0.26, fast=True)
    add_recessed_window(ab, lr_n, "S", 5.6, yb + 3.6, yb + 5.65, 0.96,  nhv, M_REDSAND, M_GLASS, M_REDSAND, 0.22, fast=True)
    add_recessed_window(ab, lr_n, "N", 5.6, yb + 0.2, yb + 2.45, 1.08, -nhv, M_REDSAND, M_TIMBER, M_REDSAND, 0.26, fast=True)
    add_recessed_window(ab, lr_n, "N", 5.6, yb + 3.6, yb + 5.65, 0.96, -nhv, M_REDSAND, M_GLASS, M_REDSAND, 0.22, fast=True)
    # West portal & upper window
    add_recessed_window(ab, lr_n, "W", 0.0, yb + 0.2, yb + 2.95, 1.55, -nhu, M_REDSAND, M_TIMBER, M_REDSAND, 0.28, fast=True)
    add_recessed_window(ab, lr_n, "W", 0.0, yb + 3.8, yb + 5.75, 1.15, -nhu, M_REDSAND, M_GLASS, M_REDSAND, 0.22, fast=False)

    # Warm terracotta-clay hipped roof on West end joining smoothly against the East Tower!
    add_hipped_roof(ab, lr_n, nhu, nhv, y_neave, 4.95, M_RCLAY, hip_in=3.4, overhang=0.44)

    # --- 3. Iconic Curved Stone Churchyard Retaining Wall (Kirchhofmauer) & Wooden Bench (1:1 photo!) ---
    for seg_i in range(4):
        u0 = -10.5 + seg_i * 5.6
        u1 = u0 + 5.6
        v_wall = -7.6 - (0.9 if seg_i in (1, 2) else 0.0)
        ym_w, _, ya_w = lr_n.min_max_h(u0, u1, v_wall - 0.4, v_wall + 0.4)
        lr_n.box(ab, u0, u1, v_wall - 0.38, v_wall + 0.38, ym_w - 3.5, max(ya_w, yb) + 1.35, M_BUNT, M_CONC, 3.2)
    # Stone gate pillar at east end of churchyard wall
    lr_n.box(ab, 11.7, 12.6, -8.15, -7.15, y_skirt + 2.0, yb + 1.65, M_REDSAND, M_CONC, 2.5)
    # Wooden churchyard bench in front of wall (seen right in center of Wikimedia photo!)
    lr_n.box(ab, 6.2, 8.6, -8.55, -8.05, yb + 0.42, yb + 0.50, M_TIMBER, M_TIMBER, 1.5)
    lr_n.box(ab, 6.2, 8.6, -8.12, -8.02, yb + 0.52, yb + 0.92, M_TIMBER, M_TIMBER, 1.5)
    lr_n.box(ab, 6.45, 6.62, -8.52, -8.08, yb - 0.5, yb + 0.48, M_CONC, M_CONC, 1.0)
    lr_n.box(ab, 8.18, 8.35, -8.52, -8.08, yb - 0.5, yb + 0.48, M_CONC, M_CONC, 1.0)

    # Heritage board on SE Kirchplatz approach
    _add_heritage_board(ab, fr, 18135.5, 48766.5, -24.0, "kerspenhausen", zone)

    # --- 4. Surrounding Kerspenhausen Fulda-Valley Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - 18120.0, o["cz"] - 48758.2) < 18.5:
            continue
        cands.append(o)
    picked = _dedup_obbs(cands, 7.0)[:38]
    for o in picked:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w77_glb(ab, mats, "NiederaulaKerspenhausenFulda", "niederaula_kerspenhausen_fulda")


# =============================================================================
# SECTOR 4: BORKEN-ARNSBACH (1606/1883 Ev. Johanneskirche + 4 Wichhaeuschen!)
# =============================================================================
def build_arnsbach():
    clear_scene()
    mats = make_w77_materials()
    ab = ArchBuilder()
    zone = "sec4"
    ax, az = ANCHORS["borken_arnsbach_schwalm"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["borken_arnsbach_schwalm"]
    rng = random.Random(7704)

    # Exact HVBG footprints:
    # 1606 East Choir Tower: (-10741.5, 22036.6), 9.2 x 5.4 m, deg = -5.6
    # 1883 Neo-Gothic Nave:  (-10751.3, 22036.4), 15.8 x 11.3 m, deg = -5.7
    # Distance = 9.8 m E-W along deg = -5.7 deg!
    lr_t = LocalRot(fr, -10741.5, 22036.6, -5.7)
    lr_n = LocalRot(fr, -10751.3, 22036.4, -5.7)

    y_min_t, _, y_t = lr_t.min_max_h(-3.5, 3.5, -4.6, 4.6)
    y_min_n, _, y_n = lr_n.min_max_h(-8.2, 8.2, -5.8, 5.8)
    yb = min(y_t, y_n)
    y_skirt = min(y_min_t, y_min_n) - 6.0

    # --- 1. 1883 Neo-Gothic Dressed Warm Brown-Red Sandstone Ashlar Nave (M_BROWNS) ---
    nhu, nhv = 7.75, 5.45
    y_neave = yb + 7.25
    # Heavy chamfered plinth + main dressed brown-red sandstone nave
    lr_n.box(ab, -nhu - 0.22, nhu + 0.22, -nhv - 0.22, nhv + 0.22, y_skirt, yb + 1.15, M_BROWNS, M_BROWNS, 3.6)
    lr_n.box(ab, -nhu, nhu, -nhv, nhv, yb + 1.05, y_neave, M_BROWNS, M_BROWNS, 3.8)
    # Stone cornice belt along nave eaves
    lr_n.box(ab, -nhu - 0.16, nhu + 0.16, -nhv - 0.16, nhv + 0.16, y_neave - 0.26, y_neave + 0.06, M_BROWNS, M_CONC, 3.0)

    # Stepped Gothic sandstone buttresses (4 bays along S & N nave walls + diagonal W corner buttresses - 1:1 photo!)
    for bu in (-7.55, -2.55, 2.45, 7.25):
        for sign_v in (1.0, -1.0):
            v_w = sign_v * nhv
            # Lower deeper buttress stage
            lr_n.box(ab, bu - 0.42, bu + 0.42, min(v_w, v_w + sign_v * 0.88), max(v_w, v_w + sign_v * 0.88),
                     y_skirt, yb + 3.85, M_BROWNS, M_CONC, 3.0)
            # Upper narrower buttress stage with drip cap
            lr_n.box(ab, bu - 0.36, bu + 0.36, min(v_w, v_w + sign_v * 0.58), max(v_w, v_w + sign_v * 0.58),
                     yb + 3.75, y_neave - 0.55, M_BROWNS, M_CONC, 3.0)

    # Three tall pointed Gothic lancet windows along South & North nave walls (1:1 as in 08_wiki_arnsbach.jpg!)
    for wu in (-5.05, -0.05, 4.85):
        _add_lancet_win(ab, lr_n, "S", wu, yb + 2.05, yb + 6.25, 1.24,  nhv, M_BROWNS, M_GLASS, 0.28)
        _add_lancet_win(ab, lr_n, "N", wu, yb + 2.05, yb + 6.25, 1.24, -nhv, M_BROWNS, M_GLASS, 0.28)

    # Neo-Gothic West portal + twin pointed lancets & circular rose oculus in West gable
    _add_lancet_win(ab, lr_n, "W", 0.0, yb + 0.2, yb + 3.8, 1.95, -nhu, M_BROWNS, M_TIMBER, 0.32)
    _add_lancet_win(ab, lr_n, "W", -2.8, yb + 2.4, yb + 5.8, 1.05, -nhu, M_BROWNS, M_GLASS, 0.24)
    _add_lancet_win(ab, lr_n, "W",  2.8, yb + 2.4, yb + 5.8, 1.05, -nhu, M_BROWNS, M_GLASS, 0.24)

    # Bright orange-red clay gable roof with pale stone gable coping & stone gable cross on West peak (1:1 photo!)
    h_nridge = 5.45
    add_gabled_roof(ab, lr_n, nhu, nhv, y_neave, h_nridge, M_RCLAY, M_BROWNS, overhang=0.22)
    # Pale stone gable parapet coping strips along West & East gable rakes (distinctive detail in photo!)
    for u_cop in (-nhu - 0.04, nhu + 0.04):
        p_s = lr_n.pt(u_cop,  nhv + 0.24, y_neave - 0.05)
        p_n = lr_n.pt(u_cop, -nhv - 0.24, y_neave - 0.05)
        p_t = lr_n.pt(u_cop,  0.0,        y_neave + h_nridge + 0.30)
        ab.add_beam(p_s, p_t, 0.34, 0.32, M_CONC)
        ab.add_beam(p_n, p_t, 0.34, 0.32, M_CONC)
    # Stone Neo-Gothic cross crowning the West gable peak!
    wc_pt = lr_n.pt(-nhu - 0.04, 0.0, y_neave + h_nridge + 0.25)
    ab.add_beam(wc_pt, wc_pt + Vector((0, 0, 1.42)), 0.18, 0.18, M_CONC)
    ab.add_beam(wc_pt + Vector((0, -0.45, 0.92)), wc_pt + Vector((0, 0.45, 0.92)), 0.16, 0.16, M_CONC)

    # --- 2. Round/Polygonal Sandstone Corner Stair Turret (Treppenturm) in SE Nave-Tower Corner! ---
    # Tucked snugly right where the South nave wall meets the West wall of the East Choir Tower (1:1 photo!)
    st_pt = lr_n.pt(nhu - 0.35, nhv - 0.15, yb - 0.2)
    ab.add_lathe(st_pt, [
        (1.82, -5.5), (1.82, 0.95), (1.72, 1.15), (1.72, 5.95), (1.85, 6.10),
    ], 10, M_BROWNS, 3.2, smooth=False)
    # Dark-slate conical roof on the corner stair turret!
    ab.add_lathe(st_pt + Vector((0, 0, 5.95)), [
        (2.02, 0.00), (1.58, 0.95), (0.92, 2.25), (0.06, 3.80),
    ], 10, M_RSLATE, 2.8, smooth=False)

    # --- 3. Iconic 1606 East Choir Tower with 4 Corner Bartizan Turrets (4 Wichhaeuschen)! ---
    # Rough quarry-stone lower base (M_BUNT) -> flared dark-slate skirt -> tall dark-slate shaft ->
    # soaring 8-sided needle spire flanked by FOUR miniature dark-slate corner bartizan turrets!
    thu, thv = 3.10, 3.35
    y_tstone = yb + 6.45
    y_tslate_top = yb + 16.55
    # Rough quarry-stone ground stage with dressed corner quoins
    lr_t.box(ab, -thu, thu, -thv, thv, y_skirt, y_tstone, M_BUNT, M_BUNT, 3.6)
    for su, u_e in ((-1, -thu), (1, thu)):
        for sv, v_e in ((-1, -thv), (1, thv)):
            _add_quoin_column(ab, lr_t, u_e, v_e, su, sv, yb + 0.5, y_tstone - 0.1, M_BROWNS, 0.65)
    # East pointed window in medieval choir ground floor
    _add_lancet_win(ab, lr_t, "E", 0.0, yb + 1.8, yb + 4.8, 1.08, thu, M_BROWNS, M_GLASS, 0.26)

    # Flared dark-slate transition skirt rising from quarry-stone stage into tall slate upper shaft (1:1 photo!)
    add_hipped_roof(ab, lr_t, thu + 0.18, thv + 0.18, y_tstone - 0.15, 2.35, M_RSLATE, hip_in=0.65, overhang=0.22)
    # Tall square dark-slate upper shaft (u in [-2.68, 2.68], v in [-2.88, 2.88])
    shu, shv = 2.68, 2.88
    lr_t.box(ab, -shu, shu, -shv, shv, y_tstone + 1.65, y_tslate_top, M_RSLATE, M_RSLATE, 3.4)
    # Projecting flared dark-slate eave cornice supporting spire & 4 corner turrets!
    lr_t.box(ab, -shu - 0.34, shu + 0.34, -shv - 0.34, shv + 0.34,
             y_tslate_top - 0.24, y_tslate_top + 0.16, M_RSLATE, M_RSLATE, 2.6)

    # Authentic twin vertical louvered sound slits + upper small louver + lower slit window on S, E, N faces (1:1 photo!)
    for face, wc in (("S", shv), ("N", -shv), ("E", shu)):
        # Twin vertical louvers side-by-side
        add_recessed_window(ab, lr_t, face, -0.52, yb + 11.1, yb + 13.5, 0.58, wc, M_DARK, M_DARK, M_DARK, 0.14, fast=True)
        add_recessed_window(ab, lr_t, face,  0.52, yb + 11.1, yb + 13.5, 0.58, wc, M_DARK, M_DARK, M_DARK, 0.14, fast=True)
        # Small upper horizontal-slatted louver high under cornice
        add_recessed_window(ab, lr_t, face,  0.00, yb + 15.0, yb + 15.85, 0.62, wc, M_DARK, M_DARK, M_DARK, 0.14, fast=True)
        # Small vertical rectangular window below twin louvers
        add_recessed_window(ab, lr_t, face,  0.00, yb + 9.45, yb + 10.35, 0.44, wc, M_CONC, M_DARK, M_CONC, 0.14, fast=True)

    # Clock on East & North faces (West faces nave roof)
    add_sign_plate(ab, lr_t.pt(shu + 0.06, 0.0, yb + 14.3), lr_t.eu, lr_t.ez, 1.15, 1.15, "clock_dark", M_ATLAS, M_DARK, 0.05)

    # Central soaring 8-sided dark-slate needle spire (rising from y_tslate_top to +11.6 m -> ~28.2 m + vane!)
    sp_base = lr_t.pt(0.0, 0.0, y_tslate_top + 0.08)
    ab.add_lathe(sp_base, [
        (2.92, 0.00), (2.42, 0.72), (1.84, 2.25), (1.28, 4.95),
        (0.72, 7.85), (0.28, 10.25), (0.06, 11.65),
    ], 8, M_RSLATE, 3.2, smooth=False, phase=math.pi / 8.0)
    _add_spire_cross(ab, sp_base + Vector((0, 0, 11.60)), h_rod=2.45, m_rod=M_GOLD, weathercock=True)

    # FOUR Miniature Dark-Slate Corner Bartizan Turrets (4 Wichhaeuschen) perched on all 4 corners!
    for cu in (-shu + 0.10, shu - 0.10):
        for cv in (-shv + 0.10, shv - 0.10):
            wb_pt = lr_t.pt(cu, cv, y_tslate_top - 0.10)
            # Bracketed square/octagonal bartizan turret shaft + concave spirelet + orb finial
            ab.add_lathe(wb_pt, [
                (0.55, -0.35), (0.82, 0.12), (0.76, 1.35), (0.86, 1.50),
                (0.62, 2.20), (0.32, 3.25), (0.04, 4.35),
            ], 6, M_RSLATE, 2.2, smooth=False)
            # Miniature finial spike & orb on every corner turret
            fin = wb_pt + Vector((0, 0, 4.30))
            ab.add_textured_cyl(fin, fin + Vector((0, 0, 0.85)), 0.032, 0.018, 6, M_DARK, M_DARK)
            ab.add_lathe(fin + Vector((0, 0, 0.55)), [
                (0.02, -0.10), (0.11, 0.0), (0.02, 0.10)
            ], 8, M_CONC, 1.0, smooth=True)

    # Heritage board on SW church lawn approach
    _add_heritage_board(ab, fr, -10758.5, 22048.5, 22.0, "arnsbach", zone)

    # --- 4. Surrounding Arnsbach Schwalm-Eder Village Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - (-10747.5), o["cz"] - 22036.5) < 19.0:
            continue
        cands.append(o)
    picked = _dedup_obbs(cands, 7.0)[:38]
    for o in picked:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w77_glb(ab, mats, "BorkenArnsbachSchwalm", "borken_arnsbach_schwalm")


if __name__ == "__main__":
    build_berndorf()
    build_wickenrode()
    build_kerspenhausen()
    build_arnsbach()
    print("[WAVE77] All 4 GLBs exported cleanly.")
