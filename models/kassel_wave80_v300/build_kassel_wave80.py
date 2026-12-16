#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 80 Hero Landmark Builder (4 modular GLBs, <= 3.45 MB each, 0 Draco, 0 WebP, 0 Cyrillic):
  1. neuenstein_obergeis_wehrkirche.glb  - 1350/1858 Ev. Kirche Obergeis (39.1m Wehrturm + 4 Ecktuerme)
  2. haina_loehlbach_fachwerkkirche.glb  - Historic Ev. Fachwerkkirche Loehlbach (477m, slate gable)
  3. weissenborn_werra_kirche.glb        - Ev. Kirche Weissenborn (Fachwerk + Welsche Haube)
  4. bad_emstal_balhorn_kirche.glb       - 1743/1906 Cruciform Neo-Baroque Ev. Kirche Balhorn
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave80_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_CREAM, M_WHITE, M_GREYST, M_REDSAND, M_QUARRY, M_BUNT,
    M_FW_DARK, M_FW_X, M_FW_RED, M_RSLATE, M_RCLAY, M_RBROWN,
    M_GLASS, M_DARK, M_TIMBER, M_GOLD, M_CONC, M_CRIMSON, M_ATLAS,
    terrain_h, clear_scene, make_w80_materials, LocalFrame, LocalRot,
    ArchBuilder, add_sign_plate, add_recessed_window,
    add_gabled_roof, add_hipped_roof, add_village_house, export_w80_glb,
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


def _add_round_arch_win(ab, lr, face, pos, y0, y1, w, wall_coord, m_frame, m_glass, depth=0.22):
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


def _add_pyramid_roof(ab, lr, hu, hv, y0, h, m_roof, uc=0.0, vc=0.0):
    p_sw = lr.pt(uc - hu, vc + hv, y0)
    p_se = lr.pt(uc + hu, vc + hv, y0)
    p_ne = lr.pt(uc + hu, vc - hv, y0)
    p_nw = lr.pt(uc - hu, vc - hv, y0)
    apex = lr.pt(uc, vc, y0 + h)
    sl = math.hypot(max(hu, hv), h) / 3.8
    su, sv = (2 * hu) / 3.8, (2 * hv) / 3.8
    ab.add_tri(p_sw, p_se, apex, [(0, 0), (su, 0), (su * 0.5, sl)], m_roof)
    ab.add_tri(p_se, p_ne, apex, [(0, 0), (sv, 0), (sv * 0.5, sl)], m_roof)
    ab.add_tri(p_ne, p_nw, apex, [(0, 0), (su, 0), (su * 0.5, sl)], m_roof)
    ab.add_tri(p_nw, p_sw, apex, [(0, 0), (sv, 0), (sv * 0.5, sl)], m_roof)


# =============================================================================
# SECTOR 1: NEUENSTEIN-OBERGEIS (1350 Wehrturm 39.1m + 1858 Landgrebe Saalbau)
# =============================================================================
def build_obergeis():
    clear_scene()
    mats = make_w80_materials()
    ab = ArchBuilder()
    zone = "sec1"
    ax, az = ANCHORS["neuenstein_obergeis_wehrkirche"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["neuenstein_obergeis_wehrkirche"]
    rng = random.Random(8001)

    # Exact HVBG footprints:
    # ~1350 East Wehrturm: (13814.4, 38685.3), 5.7 x 4.8 m, h=39.1m
    # 1858 Landgrebe Nave: (13801.7, 38684.2), 20.8m long E-W x 13.2m wide N-S, deg = 5.4 deg
    lr_t = LocalRot(fr, 13814.4, 38685.3, 5.4)
    lr_n = LocalRot(fr, 13801.7, 38684.2, 5.4)

    y_min_t, _, y_t = lr_t.min_max_h(-3.2, 3.2, -3.4, 3.4)
    y_min_n, _, y_n = lr_n.min_max_h(-10.5, 10.5, -6.6, 6.6)
    yb = min(y_t, y_n)
    y_skirt = min(y_min_t, y_min_n) - 6.5

    # --- 1. Massive ~1350 Late-Gothic Fortified East Wehrturm (39.1m total!) ---
    thu, thv = 2.95, 3.15
    y_tstone = yb + 21.6
    lr_t.box(ab, -thu - 0.18, thu + 0.18, -thv - 0.18, thv + 0.18, y_skirt, yb + 1.45, M_REDSAND, M_REDSAND, 3.4)
    lr_t.box(ab, -thu, thu, -thv, thv, yb + 1.35, y_tstone, M_BUNT, M_BUNT, 4.0)

    # Dressed red-sandstone corner quoins & defensive stringcourses
    for su, u_e in ((-1, -thu), (1, thu)):
        for sv, v_e in ((-1, -thv), (1, thv)):
            _add_quoin_column(ab, lr_t, u_e, v_e, su, sv, yb + 1.4, y_tstone - 0.2, M_REDSAND, 0.72)
    for sy in (yb + 7.2, yb + 14.2, y_tstone - 0.28):
        lr_t.box(ab, -thu - 0.16, thu + 0.16, -thv - 0.16, thv + 0.16, sy, sy + 0.28, M_REDSAND, M_REDSAND, 3.0)

    # Fortified medieval Schiessscharten (arrow-slits) + former east arch outline + Gothic belfry louvers
    for face, wc in (("E", thu), ("S", thv), ("N", -thv)):
        add_recessed_window(ab, lr_t, face, 0.0, yb + 8.6, yb + 10.1, 0.36, wc, M_REDSAND, M_DARK, M_REDSAND, 0.22, fast=True)
        add_recessed_window(ab, lr_t, face, 0.0, yb + 11.4, yb + 12.8, 0.36, wc, M_REDSAND, M_DARK, M_REDSAND, 0.22, fast=True)
    # Former medieval arched opening into vanished eastern choir (documented historical detail!)
    _add_round_arch_win(ab, lr_t, "E", 0.0, yb + 1.4, yb + 5.2, 2.1, thu, M_REDSAND, M_QUARRY, 0.20)
    # Twin pointed belfry louvers on all 4 faces
    for face, wc in (("E", thu), ("S", thv), ("N", -thv), ("W", -thu)):
        _add_lancet_win(ab, lr_t, face, -0.78, yb + 17.5, yb + 20.4, 0.88, wc, M_REDSAND, M_DARK, 0.24)
        _add_lancet_win(ab, lr_t, face,  0.78, yb + 17.5, yb + 20.4, 0.88, wc, M_REDSAND, M_DARK, 0.24)
    # Clocks on E, S, N tower faces
    add_sign_plate(ab, lr_t.pt(thu + 0.06, 0.0, yb + 15.8), lr_t.eu, lr_t.ez, 1.55, 1.55, "clock_dark", M_ATLAS, M_DARK, 0.06)
    add_sign_plate(ab, lr_t.pt(0.0, thv + 0.06, yb + 15.8), lr_t.ev, lr_t.ez, 1.55, 1.55, "clock_dark", M_ATLAS, M_DARK, 0.06)
    add_sign_plate(ab, lr_t.pt(0.0, -thv - 0.06, yb + 15.8), -lr_t.ev, lr_t.ez, 1.55, 1.55, "clock_dark", M_ATLAS, M_DARK, 0.06)

    # 19th-c. Soaring Dark-Slate 8-Sided Spitzhelm Spire + 4 Corner Ecktuerme (reaches ~39.1m!)
    lr_t.box(ab, -thu - 0.30, thu + 0.30, -thv - 0.30, thv + 0.30, y_tstone - 0.10, y_tstone + 0.24, M_RSLATE, M_RSLATE, 2.8)
    sp_base = lr_t.pt(0.0, 0.0, y_tstone + 0.16)
    ab.add_lathe(sp_base, [
        (3.10, 0.00), (2.52, 1.05), (1.92, 3.20), (1.34, 6.80),
        (0.82, 10.60), (0.34, 13.80), (0.06, 15.40),
    ], 8, M_RSLATE, 3.4, smooth=False, phase=math.pi / 8.0)
    _add_spire_cross(ab, sp_base + Vector((0, 0, 15.35)), h_rod=2.45, m_rod=M_GOLD, weathercock=True)

    # 4 corner Ecktuerme spirelets flanking the tall Spitzhelm (historically documented Obergeis design!)
    for cu in (-thu + 0.18, thu - 0.18):
        for cv in (-thv + 0.18, thv - 0.18):
            ep = lr_t.pt(cu, cv, y_tstone - 0.15)
            ab.add_lathe(ep, [
                (0.54, -0.35), (0.78, 0.15), (0.72, 1.45), (0.82, 1.62),
                (0.56, 2.45), (0.26, 3.70), (0.04, 4.95),
            ], 6, M_RSLATE, 2.2, smooth=False)
            ab.add_textured_cyl(ep + Vector((0, 0, 4.90)), ep + Vector((0, 0, 5.75)), 0.03, 0.018, 6, M_GOLD, M_GOLD)

    # --- 2. 1858 Heinrich Wilhelm Landgrebe Romanizing Hall Nave (Rundbogenstil!) ---
    # Nave center (13801.7, 38684.2) is 12.75m W of tower center (13814.4, 38685.3); tower west edge is at u=+9.8m!
    nhu, nhv = 10.1, 6.45
    y_neave = yb + 9.2
    lr_n.box(ab, -nhu - 0.18, nhu + 0.18, -nhv - 0.18, nhv + 0.18, y_skirt, yb + 1.35, M_REDSAND, M_REDSAND, 3.6)
    lr_n.box(ab, -nhu, nhu, -nhv, nhv, yb + 1.25, y_neave, M_CREAM, M_CREAM, 4.2)

    # Red-sandstone corner quoins, pilaster Lisenen strips & Rundbogenstil cornice
    for sv, v_e in ((-1, -nhv), (1, nhv)):
        _add_quoin_column(ab, lr_n, -nhu, v_e, -1, sv, yb + 1.3, y_neave - 0.1, M_REDSAND, 0.68)
    lr_n.box(ab, -nhu - 0.22, nhu + 0.10, -nhv - 0.22, nhv + 0.22, y_neave - 0.28, y_neave + 0.08, M_REDSAND, M_REDSAND, 3.0)

    # 5 bays of tall classicist round-arched Rundbogenstil windows separated by sandstone Lisenen!
    for pu in (-7.2, -3.6, 0.0, 3.6, 7.2):
        _add_round_arch_win(ab, lr_n, "S", pu, yb + 2.3, yb + 7.5, 1.38,  nhv, M_REDSAND, M_GLASS, 0.26)
        _add_round_arch_win(ab, lr_n, "N", pu, yb + 2.3, yb + 7.5, 1.38, -nhv, M_REDSAND, M_GLASS, 0.26)
    for lu in (-9.0, -5.4, -1.8, 1.8, 5.4, 9.0):
        lr_n.box(ab, lu - 0.24, lu + 0.24,  nhv - 0.04,  nhv + 0.20, yb + 1.3, y_neave - 0.2, M_REDSAND, M_REDSAND, 3.0)
        lr_n.box(ab, lu - 0.24, lu + 0.24, -nhv - 0.20, -nhv + 0.04, yb + 1.3, y_neave - 0.2, M_REDSAND, M_REDSAND, 3.0)

    # Classicist West gable facade with recessed round-arched portal, twin round windows & gable cross
    _add_round_arch_win(ab, lr_n, "W", 0.0, yb + 0.2, yb + 4.3, 2.20, -nhu, M_REDSAND, M_TIMBER, 0.34)
    _add_round_arch_win(ab, lr_n, "W", -3.6, yb + 2.8, yb + 7.1, 1.25, -nhu, M_REDSAND, M_GLASS, 0.24)
    _add_round_arch_win(ab, lr_n, "W",  3.6, yb + 2.8, yb + 7.1, 1.25, -nhu, M_REDSAND, M_GLASS, 0.24)
    _add_round_arch_win(ab, lr_n, "W",  0.0, yb + 5.6, yb + 8.3, 1.35, -nhu, M_REDSAND, M_GLASS, 0.24)

    # Bright terracotta-orange clay gabled roof (1:1 match to 01_sat_sec1_z18.png!)
    add_gabled_roof(ab, lr_n, nhu, nhv, y_neave, 5.65, M_RCLAY, M_CREAM, overhang=0.45)

    # Heritage board on SE approach
    _add_heritage_board(ab, fr, 13824.5, 38697.5, -24.0, "obergeis", zone)

    # --- 3. Surrounding Obergeis Knüll Village Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - 13805.0, o["cz"] - 38684.5) < 20.0:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.0)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w80_glb(ab, mats, "NeuensteinObergeisWehrkirche", "neuenstein_obergeis_wehrkirche")


# =============================================================================
# SECTOR 2: HAINA-LOEHLBACH (Historic Ev. Fachwerkkirche Loehlbach, 477m!)
# =============================================================================
def build_loehlbach():
    clear_scene()
    mats = make_w80_materials()
    ab = ArchBuilder()
    zone = "sec2"
    ax, az = ANCHORS["haina_loehlbach_fachwerkkirche"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["haina_loehlbach_fachwerkkirche"]
    rng = random.Random(8002)

    # Exact HVBG footprints:
    # Main Fachwerk Church: (-29246.1, 20917.6), 17.8 x 12.2m, deg = -18.5 deg, gy=477.4m, h=22.1m
    # West Dachreiter Tower: (-29257.0, 20918.4)
    lr = LocalRot(fr, -29248.5, 20918.0, -18.5)
    y_min, _, yb = lr.min_max_h(-9.5, 9.5, -6.5, 6.5)
    y_skirt = y_min - 6.5

    # --- 1. Two-Story Hessian Fachwerkkirche (1:1 match to 06_wiki_loehlbach.jpg!) ---
    hu, hv = 8.9, 5.85
    y_mid = yb + 3.85
    y_eave = yb + 7.45

    # Red-sandstone plinth + crisp white-plastered lower story
    lr.box(ab, -hu - 0.14, hu + 0.14, -hv - 0.14, hv + 0.14, y_skirt, yb + 0.95, M_REDSAND, M_REDSAND, 3.6)
    lr.box(ab, -hu, hu, -hv, hv, yb + 0.90, y_mid, M_WHITE, M_WHITE, 4.0)

    # Overhanging upper story in crisp dark-timber-on-white Hessian Fachwerk (1:1 photo!)
    whu, whv = hu + 0.18, hv + 0.18
    lr.box(ab, -whu, whu, -whv, whv, y_mid - 0.06, y_eave, M_FW_DARK, M_FW_DARK, 3.8)
    # Dark timber cornice sill belt at overhang & eave
    lr.box(ab, -whu - 0.08, whu + 0.08, -whv - 0.08, whv + 0.08, y_mid - 0.16, y_mid + 0.08, M_TIMBER, M_TIMBER, 3.0)
    lr.box(ab, -whu - 0.08, whu + 0.08, -whv - 0.08, whv + 0.08, y_eave - 0.18, y_eave + 0.04, M_TIMBER, M_TIMBER, 3.0)

    # Small slate-roofed wooden entrance porch (Vordach) on West gable facade (1:1 photo!)
    lr.box(ab, -hu - 1.55, -hu + 0.10, -1.65, 1.65, y_skirt, yb + 0.35, M_REDSAND, M_CONC, 2.5)
    add_recessed_window(ab, lr, "W", 0.0, yb + 0.35, yb + 2.85, 1.55, -hu, M_TIMBER, M_TIMBER, M_CONC, 0.24, fast=True)
    # Two timber porch posts + pitched slate canopy over West entrance
    lr.box(ab, -hu - 1.45, -hu - 1.25, -1.45, -1.25, yb + 0.30, yb + 2.85, M_TIMBER, M_TIMBER, 2.0)
    lr.box(ab, -hu - 1.45, -hu - 1.25,  1.25,  1.45, yb + 0.30, yb + 2.85, M_TIMBER, M_TIMBER, 2.0)
    add_gabled_roof(ab, lr, 0.90, 1.75, yb + 2.80, 0.95, M_RSLATE, M_RSLATE, overhang=0.18, uc=-hu - 0.72, vc=0.0)

    # Tall multi-pane white-framed church windows along S & N nave walls + small ground windows
    for pu in (-5.5, -1.8, 1.8, 5.5):
        add_recessed_window(ab, lr, "S", pu, yb + 1.55, yb + 3.25, 1.15,  hv, M_WHITE, M_GLASS, M_DARK, 0.18, fast=False)
        add_recessed_window(ab, lr, "S", pu, yb + 4.45, yb + 6.75, 1.32, whv, M_WHITE, M_GLASS, M_DARK, 0.18, fast=False)
        add_recessed_window(ab, lr, "N", pu, yb + 1.55, yb + 3.25, 1.15, -hv, M_WHITE, M_GLASS, M_DARK, 0.18, fast=False)
        add_recessed_window(ab, lr, "N", pu, yb + 4.45, yb + 6.75, 1.32, -whv, M_WHITE, M_GLASS, M_DARK, 0.18, fast=False)
    for pv in (-2.4, 2.4):
        add_recessed_window(ab, lr, "E", pv, yb + 4.45, yb + 6.75, 1.28, whu, M_WHITE, M_GLASS, M_DARK, 0.18, fast=False)

    # Steep terracotta-orange clay pitched roof (gabled on West with DARK-SLATE gable Verschieferung, hipped on East!)
    h_ridge = 5.45
    ou, ov = whu + 0.44, whv + 0.44
    hi_e = 3.2  # East hip matching 02_sat_sec2_z18.png!
    p_sw = lr.pt(-ou,  ov, y_eave - 0.18)
    p_se = lr.pt( ou,  ov, y_eave - 0.18)
    p_ne = lr.pt( ou, -ov, y_eave - 0.18)
    p_nw = lr.pt(-ou, -ov, y_eave - 0.18)
    r_w  = lr.pt(-ou, 0.0, y_eave + h_ridge)
    r_e  = lr.pt(whu - hi_e, 0.0, y_eave + h_ridge)
    su = (2 * ou) / 4.0
    sl = math.hypot(ov, h_ridge) / 4.0
    ab.add_quad(p_sw, p_se, r_e, r_w, [(0, 0), (su, 0), (su, sl), (0, sl)], M_RCLAY)
    ab.add_quad(p_ne, p_nw, r_w, r_e, [(0, 0), (su, 0), (su, sl), (0, sl)], M_RCLAY)
    ab.add_tri(p_se, p_ne, r_e, [(0, 0), ((2 * ov) / 4.0, 0), (ov / 4.0, sl)], M_RCLAY)
    # ICONIC Dark-Slate clad West Gable Triangle (M_RSLATE) with 3 crisp small white-framed windows (1:1 photo!)
    gw, gh = (2 * whv) / 3.4, h_ridge / 3.4
    ab.add_tri(lr.pt(-whu, -whv, y_eave), lr.pt(-whu, whv, y_eave), lr.pt(-whu, 0.0, y_eave + h_ridge),
               [(0, 0), (gw, 0), (gw * 0.5, gh)], M_RSLATE)
    add_recessed_window(ab, lr, "W", -2.35, y_eave + 1.05, y_eave + 2.05, 0.72, -whu, M_WHITE, M_GLASS, M_WHITE, 0.14, fast=True)
    add_recessed_window(ab, lr, "W",  0.00, y_eave + 1.15, y_eave + 1.95, 0.44, -whu, M_WHITE, M_GLASS, M_WHITE, 0.14, fast=True)
    add_recessed_window(ab, lr, "W",  2.35, y_eave + 1.05, y_eave + 2.05, 0.72, -whu, M_WHITE, M_GLASS, M_WHITE, 0.14, fast=True)

    # --- 2. Iconic Square Dark-Slate West Dachreiter Belfry & Tall Pyramidal Spire (1:1 photo!) ---
    u_t = -whu + 2.35
    tw = 2.05
    y_t0 = y_eave + 2.45
    y_t1 = y_eave + 8.95
    lr.box(ab, u_t - tw, u_t + tw, -tw, tw, y_t0, y_t1, M_RSLATE, M_RSLATE, 3.2)
    # Horizontal slatted louvers on all 4 faces of square slate Dachreiter
    for face, wc in (("W", u_t - tw), ("E", u_t + tw), ("S", tw), ("N", -tw)):
        pos_c = 0.0 if face in ("W", "E") else u_t
        add_recessed_window(ab, lr, face, pos_c, y_eave + 6.1, y_eave + 8.15, 1.08, wc, M_DARK, M_DARK, M_DARK, 0.16, fast=True)
    # Overhanging dark-slate cornice skirt + tall 4-sided pyramidal dark-slate spire aligned flush with square tower!
    lr.box(ab, u_t - tw - 0.28, u_t + tw + 0.28, -tw - 0.28, tw + 0.28, y_t1 - 0.18, y_t1 + 0.12, M_RSLATE, M_RSLATE, 2.5)
    _add_pyramid_roof(ab, lr, tw + 0.26, tw + 0.26, y_t1 + 0.08, 6.25, M_RSLATE, uc=u_t, vc=0.0)
    _add_spire_cross(ab, lr.pt(u_t, 0.0, y_t1 + 6.28), h_rod=2.15, m_rod=M_GOLD, weathercock=True)

    # Heritage board on SW Kirchplatz corner
    bx, bz = lr.wxz(-10.8, 7.2)
    _add_heritage_board(ab, fr, bx, bz, 15.0, "loehlbach", zone)

    # --- 3. Surrounding Loehlbach Kellerwald Village Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - (-29248.5), o["cz"] - 20918.0) < 18.5:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.0)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w80_glb(ab, mats, "HainaLoehlbachFachwerkkirche", "haina_loehlbach_fachwerkkirche")


# =============================================================================
# SECTOR 3: WEISSENBORN / WERRA-MEISSNER (Fachwerk Nave + Baroque Welsche Haube!)
# =============================================================================
def build_weissenborn():
    clear_scene()
    mats = make_w80_materials()
    ab = ArchBuilder()
    zone = "sec3"
    ax, az = ANCHORS["weissenborn_werra_kirche"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["weissenborn_werra_kirche"]
    rng = random.Random(8003)

    # Exact HVBG footprints:
    # East Choir Tower: (49985.1, 13798.1), 8.1 x 7.6 m, deg = -8.0 deg, h=23.3m
    # Nave:             (49974.4, 13798.6), 14.3 x 11.3 m, deg = -8.0 deg, h=14.9m
    lr_t = LocalRot(fr, 49985.1, 13798.1, -8.0)
    lr_n = LocalRot(fr, 49974.4, 13798.6, -8.0)

    y_min_t, _, y_t = lr_t.min_max_h(-4.0, 4.0, -4.0, 4.0)
    y_min_n, _, y_n = lr_n.min_max_h(-7.5, 7.5, -5.5, 5.5)
    yb = min(y_t, y_n)
    y_skirt = min(y_min_t, y_min_n) - 6.0

    # --- 1. Massive Medieval Red-Sandstone + Baroque Dark-Slate Welsche Haube East Tower (1:1 photo!) ---
    thu, thv = 3.75, 3.75
    y_tstone = yb + 9.2
    y_tslate = yb + 13.8
    # Red-sandstone rubble ground & middle tower shaft + dressed quoins + sandstone cornice belt
    lr_t.box(ab, -thu - 0.14, thu + 0.14, -thv - 0.14, thv + 0.14, y_skirt, yb + 1.15, M_REDSAND, M_REDSAND, 3.4)
    lr_t.box(ab, -thu, thu, -thv, thv, yb + 1.10, y_tstone, M_BUNT, M_BUNT, 3.8)
    for su, u_e in ((-1, -thu), (1, thu)):
        for sv, v_e in ((-1, -thv), (1, thv)):
            _add_quoin_column(ab, lr_t, u_e, v_e, su, sv, yb + 1.1, y_tstone - 0.1, M_REDSAND, 0.68)
    lr_t.box(ab, -thu - 0.16, thu + 0.16, -thv - 0.16, thv + 0.16, y_tstone - 0.25, y_tstone + 0.08, M_REDSAND, M_REDSAND, 3.0)
    # Medieval arrow-slit & doorway on South & East stone tower faces
    add_recessed_window(ab, lr_t, "S", 0.0, yb + 0.2, yb + 2.8, 1.18, thv, M_REDSAND, M_GLASS, M_REDSAND, 0.22, fast=True)
    add_recessed_window(ab, lr_t, "S", 0.0, yb + 5.2, yb + 6.5, 0.44, thv, M_REDSAND, M_DARK, M_REDSAND, 0.20, fast=True)
    add_recessed_window(ab, lr_t, "E", 0.0, yb + 3.2, yb + 5.6, 0.88, thu, M_REDSAND, M_GLASS, M_REDSAND, 0.22, fast=True)

    # Square dark-slate belfry stage with horizontal dark louvers (1:1 photo!)
    lr_t.box(ab, -thu - 0.08, thu + 0.08, -thv - 0.08, thv + 0.08, y_tstone + 0.02, y_tslate, M_RSLATE, M_RSLATE, 3.2)
    for face, wc in (("S", thv + 0.08), ("N", -thv - 0.08), ("E", thu + 0.08)):
        add_recessed_window(ab, lr_t, face, 0.0, y_tstone + 1.45, y_tstone + 3.35, 0.92, wc, M_DARK, M_DARK, M_DARK, 0.15, fast=True)

    # Stepped dark-slate cornice + 4 corner triangular hip-spurs transitioning into octagonal Welsche Haube dome (1:1 photo!)
    lr_t.box(ab, -thu - 0.34, thu + 0.34, -thv - 0.34, thv + 0.34, y_tslate - 0.16, y_tslate + 0.16, M_RSLATE, M_RSLATE, 2.8)
    add_hipped_roof(ab, lr_t, thu + 0.18, thv + 0.18, y_tslate + 0.08, 2.15, M_RSLATE, hip_in=1.55, overhang=0.22)
    # Octagonal dark-slate upper drum + graceful bell-shaped Baroque Welsche Haube cupola + slender needle spire!
    h_base = lr_t.pt(0.0, 0.0, y_tslate + 0.85)
    ab.add_lathe(h_base, [
        (3.15, 0.00), (3.12, 2.25), (3.32, 2.45),                              # Octagonal slate drum + cornice
        (3.15, 3.05), (2.82, 4.15), (2.05, 5.20), (1.15, 6.05),                # Bulbous Welsche Haube bell dome
        (0.55, 6.85), (0.24, 8.20), (0.06, 9.65),                              # Concave tapered spirelet
    ], 8, M_RSLATE, 3.2, smooth=False, phase=math.pi / 8.0)
    _add_spire_cross(ab, h_base + Vector((0, 0, 9.60)), h_rod=2.1, m_rod=M_GOLD, weathercock=True)

    # --- 2. Iconic Two-Story Red-Sandstone + St. Andrew's Cross Fachwerk Nave (1:1 match to 07_wiki_weissenborn.jpg!) ---
    # Tower west edge is ~7.0m E of lr_n center -> nave u in [-7.2, +7.3], v in [-4.8, +4.8]
    nhu, nhv = 7.25, 4.80
    y_mid = yb + 3.15
    y_neave = yb + 6.35
    # Red-sandstone ground floor (M_BUNT) with pairs of small white-framed square windows (1:1 photo!)
    lr_n.box(ab, -nhu, nhu, -nhv, nhv, y_skirt, y_mid, M_BUNT, M_BUNT, 3.8)
    for pu in (-4.4, -3.1, 0.5, 1.8, 4.8):
        add_recessed_window(ab, lr_n, "S", pu, yb + 1.05, yb + 2.35, 0.82,  nhv, M_WHITE, M_GLASS, M_REDSAND, 0.16, fast=True)
        add_recessed_window(ab, lr_n, "N", pu, yb + 1.05, yb + 2.35, 0.82, -nhv, M_WHITE, M_GLASS, M_REDSAND, 0.16, fast=True)

    # Overhanging dark-timber Fachwerk upper story with decorative St. Andrew's crosses (M_FW_X) & paired white windows!
    whu, whv = nhu + 0.16, nhv + 0.18
    lr_n.box(ab, -whu, whu, -whv, whv, y_mid - 0.05, y_neave, M_FW_X, M_FW_X, 3.2)
    lr_n.box(ab, -whu - 0.08, whu + 0.08, -whv - 0.08, whv + 0.08, y_mid - 0.14, y_mid + 0.08, M_TIMBER, M_TIMBER, 2.5)
    lr_n.box(ab, -whu - 0.08, whu + 0.08, -whv - 0.08, whv + 0.08, y_neave - 0.16, y_neave + 0.04, M_TIMBER, M_TIMBER, 2.5)
    # Paired crisp white multi-pane upper windows (3 pairs along S & N, exact match to 07_wiki_weissenborn.jpg!)
    for grp_u in (-3.8, 1.0, 5.0):
        for du in (-0.68, 0.68):
            add_recessed_window(ab, lr_n, "S", grp_u + du, y_mid + 0.95, y_neave - 0.45, 1.05,  whv, M_WHITE, M_GLASS, M_TIMBER, 0.16, fast=False)
            add_recessed_window(ab, lr_n, "N", grp_u + du, y_mid + 0.95, y_neave - 0.45, 1.05, -whv, M_WHITE, M_GLASS, M_TIMBER, 0.16, fast=False)

    # West entrance porch canopy
    add_recessed_window(ab, lr_n, "W", 0.0, yb + 0.2, yb + 2.75, 1.45, -nhu, M_TIMBER, M_TIMBER, M_REDSAND, 0.24, fast=True)
    add_gabled_roof(ab, lr_n, 0.95, 1.55, yb + 2.85, 0.95, M_RBROWN, M_TIMBER, overhang=0.16, uc=-nhu - 0.75, vc=0.0)

    # Steep dark charcoal-brown tiled roof (M_RBROWN, exact match to 07_wiki_weissenborn.jpg & satellite!)
    add_hipped_roof(ab, lr_n, whu, whv, y_neave, 5.45, M_RBROWN, hip_in=1.6, overhang=0.45)

    # Characteristic dark timber courtyard pergola frame (Laubengang) on SE churchyard apron (visible in photo!)
    for px in (4.2, 7.6, 11.0):
        lr_n.box(ab, px - 0.12, px + 0.12, 6.2, 6.44, y_skirt + 3.0, yb + 3.05, M_TIMBER, M_TIMBER, 2.0)
        lr_n.box(ab, px - 0.12, px + 0.12, 8.6, 8.84, y_skirt + 3.0, yb + 3.05, M_TIMBER, M_TIMBER, 2.0)
        lr_n.box(ab, px - 0.10, px + 0.10, 6.1, 8.95, yb + 2.95, yb + 3.16, M_TIMBER, M_TIMBER, 2.0)
    lr_n.box(ab, 4.0, 11.2, 6.22, 6.42, yb + 2.82, yb + 3.02, M_TIMBER, M_TIMBER, 2.0)
    lr_n.box(ab, 4.0, 11.2, 8.62, 8.82, yb + 2.82, yb + 3.02, M_TIMBER, M_TIMBER, 2.0)

    # Heritage board on SW Kirchplatz corner
    _add_heritage_board(ab, fr, 49965.5, 13808.5, 22.0, "weissenborn", zone)

    # --- 3. Surrounding Weissenborn Werra-Meissner Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - 49979.0, o["cz"] - 13798.3) < 18.5:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.0)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w80_glb(ab, mats, "WeissenbornWerraKirche", "weissenborn_werra_kirche")


# =============================================================================
# SECTOR 4: BAD EMSTAL-BALHORN (1743/1906 Neo-Baroque Cruciform Ev. Kirche!)
# =============================================================================
def build_balhorn():
    clear_scene()
    mats = make_w80_materials()
    ab = ArchBuilder()
    zone = "sec4"
    ax, az = ANCHORS["bad_emstal_balhorn_kirche"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["bad_emstal_balhorn_kirche"]
    rng = random.Random(8004)

    # Exact HVBG footprints:
    # 1743 Medieval/Baroque East Choir Tower: (-11505.5, -2287.5), 7.2 x 8.0 m, deg = 3.8 deg, h=24.8m
    # 1906 Cruciform Neo-Baroque Nave:        (-11516.5, -2288.3), 20.1 x 14.8 m, deg = 3.8 deg, h=23.1m
    lr_t = LocalRot(fr, -11505.5, -2287.5, 3.8)
    lr_n = LocalRot(fr, -11516.5, -2288.3, 3.8)

    y_min_t, _, y_t = lr_t.min_max_h(-3.8, 3.8, -4.2, 4.2)
    y_min_n, _, y_n = lr_n.min_max_h(-10.0, 8.5, -8.2, 8.2)
    yb = min(y_t, y_n)
    y_skirt = min(y_min_t, y_min_n) - 6.0

    # --- 1. Massive Medieval Quarry-Stone + 1743 Crimson-Trimmed Baroque East Tower (1:1 08a_wiki_balhorn.jpg!) ---
    thu, thv = 3.65, 3.95
    y_tstone = yb + 12.6
    lr_t.box(ab, -thu - 0.16, thu + 0.16, -thv - 0.16, thv + 0.16, y_skirt, yb + 1.15, M_QUARRY, M_QUARRY, 3.6)
    lr_t.box(ab, -thu, thu, -thv, thv, yb + 1.10, y_tstone, M_QUARRY, M_QUARRY, 3.8)

    # Dressed brown-red corner quoins & upper horizontal quarry stone stringcourse
    for su, u_e in ((-1, -thu), (1, thu)):
        for sv, v_e in ((-1, -thv), (1, thv)):
            _add_quoin_column(ab, lr_t, u_e, v_e, su, sv, yb + 1.1, y_tstone - 0.2, M_REDSAND, 0.72)
    lr_t.box(ab, -thu - 0.12, thu + 0.12, -thv - 0.12, thv + 0.12, yb + 10.7, yb + 10.95, M_REDSAND, M_REDSAND, 3.0)

    # Paired Gothic twin pointed lancet sound windows on S, E, N stone tower walls (1:1 photo!)
    for face, wc in (("S", thv), ("E", thu), ("N", -thv)):
        _add_lancet_win(ab, lr_t, face, -0.34, yb + 8.3, yb + 10.35, 0.54, wc, M_REDSAND, M_DARK, 0.24)
        _add_lancet_win(ab, lr_t, face,  0.34, yb + 8.3, yb + 10.35, 0.54, wc, M_REDSAND, M_DARK, 0.24)
    # Lower square mullioned window & arched side window on tower base
    add_recessed_window(ab, lr_t, "S", -0.6, yb + 1.2, yb + 2.9, 1.35, thv, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False)
    _add_round_arch_win(ab, lr_t, "E", 0.0, yb + 1.4, yb + 4.0, 1.05, thu, M_REDSAND, M_GLASS, 0.24)

    # ICONIC CRIMSON-RED EAVE CORNICE BELT (1:1 detail in 08a_wiki_balhorn.jpg!)
    lr_t.box(ab, -thu - 0.44, thu + 0.44, -thv - 0.44, thv + 0.44, y_tstone - 0.12, y_tstone + 0.24, M_CRIMSON, M_CRIMSON, 3.0)

    # Flared dark-slate Baroque mansard skirt + 4 curved-top louvered dormer gables trimmed in crimson!
    add_hipped_roof(ab, lr_t, thu + 0.28, thv + 0.28, y_tstone + 0.18, 2.75, M_RSLATE, hip_in=1.25, overhang=0.26)
    # 4 crimson-trimmed dormer hoods on S, N, E, W of mansard skirt (exact 1:1 detail in photo!)
    for (du, dv, f_d, wc_d) in ((0.0, thv - 0.65, "S", thv - 0.25), (0.0, -thv + 0.65, "N", -thv + 0.25),
                                (thu - 0.65, 0.0, "E", thu - 0.25), (-thu + 0.65, 0.0, "W", -thu + 0.25)):
        lr_t.box(ab, du - 0.85, du + 0.85, dv - 0.85, dv + 0.85, y_tstone + 0.45, y_tstone + 2.15, M_RSLATE, M_CRIMSON, 2.4)
        lr_t.box(ab, du - 0.96, du + 0.96, dv - 0.96, dv + 0.96, y_tstone + 2.08, y_tstone + 2.34, M_CRIMSON, M_RSLATE, 2.4)
        _add_round_arch_win(ab, lr_t, f_d, 0.0, y_tstone + 0.65, y_tstone + 1.92, 0.82,
                            (dv + 0.85 if f_d == "S" else (dv - 0.85 if f_d == "N" else (du + 0.85 if f_d == "E" else du - 0.85))),
                            M_DARK, M_DARK, 0.14)

    # Second crimson cornice ring -> bulbous octagonal dark-slate Baroque Welsche Haube -> octagonal lantern -> bell cap & 1743 vane!
    b_base = lr_t.pt(0.0, 0.0, y_tstone + 2.40)
    ab.add_lathe(b_base, [(3.18, 0.00), (3.18, 0.24)], 8, M_CRIMSON, 3.0, smooth=False, phase=math.pi / 8.0)
    ab.add_lathe(b_base + Vector((0, 0, 0.22)), [
        (3.08, 0.00), (3.14, 0.95), (2.94, 2.15), (2.22, 3.35), (1.42, 4.15),  # Bulbous Baroque Welsche Haube
        (1.48, 4.35), (1.38, 6.75), (1.58, 6.95),                              # Octagonal slate lantern + cornice
        (1.48, 7.55), (1.12, 8.20), (0.58, 8.75), (0.06, 9.45),                # Bell-shaped lantern cap
    ], 8, M_RSLATE, 3.2, smooth=False, phase=math.pi / 8.0)
    # Crimson collar under lantern eaves
    ab.add_lathe(b_base + Vector((0, 0, 6.98)), [(1.60, 0.0), (1.60, 0.20)], 8, M_CRIMSON, 2.0, smooth=False, phase=math.pi / 8.0)
    # Dark slatted louvers on octagonal lantern (offset R*0.97 -> 0 clipping!)
    for k in range(8):
        ang = k * math.pi / 4.0
        n_dir = Vector((math.cos(ang), math.sin(ang), 0.0))
        r_dir = Vector((-math.sin(ang), math.cos(ang), 0.0))
        lc = b_base + Vector((0, 0, 5.75)) + n_dir * (1.38 * 0.97)
        ab.add_quad(lc - r_dir * 0.28 - Vector((0, 0, 0.85)), lc + r_dir * 0.28 - Vector((0, 0, 0.85)),
                    lc + r_dir * 0.28 + Vector((0, 0, 0.85)), lc - r_dir * 0.28 + Vector((0, 0, 0.85)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_DARK)
    _add_spire_cross(ab, b_base + Vector((0, 0, 9.65)), h_rod=2.45, m_rod=M_GOLD, weathercock=True)

    # --- 2. 1906 Neo-Baroque Cruciform Pale-Grey Sandstone Ashlar Nave (1:1 08a/08b_wiki_balhorn.jpg + 04_sat_sec4!) ---
    # Main E-W nave arm: u in [-9.2, +7.6] (joins East Tower seamlessly!), v in [-5.2, +5.2]
    # Projecting N-S transept arms: u in [-5.4, +3.4], v in [-8.4, +8.4]
    y_neave = yb + 7.95
    # E-W arm
    lr_n.box(ab, -9.2, 7.6, -5.2, 5.2, y_skirt, y_neave, M_GREYST, M_GREYST, 3.8)
    # N-S projecting transept cross-arm
    lr_n.box(ab, -5.4, 3.4, -8.4, 8.4, y_skirt, y_neave, M_GREYST, M_GREYST, 3.8)
    # Grey-stone eave cornice belt around cruciform perimeter
    lr_n.box(ab, -9.36, 7.6, -5.36, 5.36, y_neave - 0.24, y_neave + 0.08, M_CONC, M_CONC, 3.0)
    lr_n.box(ab, -5.56, 3.56, -8.56, 8.56, y_neave - 0.24, y_neave + 0.08, M_CONC, M_CONC, 3.0)

    # DRAMATIC CRUCIFORM ORANGE-RED CLAY ROOF (1:1 match to satellite 04_sat_sec4_z18.png & photo!)
    h_cridge = 5.45
    # Main E-W hipped orange-clay roof
    add_hipped_roof(ab, lr_n, 8.45, 5.25, y_neave, h_cridge, M_RCLAY, hip_in=2.8, overhang=0.42, uc=-0.80, vc=0.0)
    # Transverse N-S hipped orange-clay roof crossing at u=-1.0 (rotated 90 deg around lr_n center!)
    lr_tr = LocalRot(fr, *lr_n.wxz(-1.0, 0.0), 3.8 + 90.0)
    add_hipped_roof(ab, lr_tr, 8.45, 4.45, y_neave, h_cridge, M_RCLAY, hip_in=2.6, overhang=0.42)
    # Crossing finial on top of cruciform roof intersection
    cross_top = lr_n.pt(-1.0, 0.0, y_neave + h_cridge)
    ab.add_textured_cyl(cross_top, cross_top + Vector((0, 0, 2.35)), 0.06, 0.03, 8, M_DARK, M_DARK)
    ab.add_lathe(cross_top + Vector((0, 0, 1.35)), [(0.03, -0.18), (0.20, 0.0), (0.03, 0.18)], 8, M_DARK, 1.0, smooth=True)

    # Ornate Neo-Baroque stone scrolled gable dormers (Volutengiebel) on South & North transept roofs (1:1 photo!)
    for sign_v in (1.0, -1.0):
        vc_d = sign_v * 6.8
        lr_n.box(ab, -2.15, 0.15, min(vc_d, vc_d + sign_v * 1.35), max(vc_d, vc_d + sign_v * 1.35),
                 y_neave - 0.10, y_neave + 2.85, M_GREYST, M_RSLATE, 2.6)
        lr_n.box(ab, -1.75, -0.25, min(vc_d + sign_v * 0.95, vc_d + sign_v * 1.45), max(vc_d + sign_v * 0.95, vc_d + sign_v * 1.45),
                 y_neave + 2.75, y_neave + 3.65, M_CONC, M_CONC, 2.0)
        f_d = "S" if sign_v > 0 else "N"
        add_recessed_window(ab, lr_n, f_d, -1.0, y_neave + 0.55, y_neave + 2.35, 0.92,
                            vc_d + sign_v * 1.35, M_CONC, M_DARK, M_CONC, 0.18, fast=True)

    # Tall triple Neo-Baroque arched windows with lower twin crypt-style lights on South & North transepts (1:1 08b photo!)
    for sign_v, f_tr in ((1.0, "S"), (-1.0, "N")):
        v_tr = sign_v * 8.4
        for wu in (-3.3, -1.0, 1.3):
            add_recessed_window(ab, lr_n, f_tr, wu, yb + 3.45, yb + 6.75, 1.12, v_tr, M_CONC, M_GLASS, M_CONC, 0.24, fast=False)
            add_recessed_window(ab, lr_n, f_tr, wu - 0.32, yb + 1.55, yb + 2.65, 0.42, v_tr, M_CONC, M_GLASS, M_CONC, 0.18, fast=True)
            add_recessed_window(ab, lr_n, f_tr, wu + 0.32, yb + 1.55, yb + 2.65, 0.42, v_tr, M_CONC, M_GLASS, M_CONC, 0.18, fast=True)
    # West facade arched windows
    for pv in (-2.2, 0.0, 2.2):
        _add_round_arch_win(ab, lr_n, "W", pv, yb + 2.4, yb + 6.6, 1.18, -9.2, M_CONC, M_GLASS, 0.24)

    # ICONIC CARVED NEO-BAROQUE SOUTH ENTRANCE PORTAL tucked in SE corner (1:1 08b_wiki_balhorn.jpg!)
    # Sits right at u=5.4, v=+5.2 facing South!
    lr_n.box(ab, 3.65, 7.15, 5.15, 5.85, y_skirt, yb + 4.85, M_CONC, M_CONC, 2.6)
    lr_n.box(ab, 3.45, 7.35, 5.15, 6.05, yb + 4.75, yb + 5.15, M_CONC, M_CONC, 2.4)
    # Scrolled baroque pediment + stone cross crowning portal
    lr_n.box(ab, 4.15, 6.65, 5.20, 5.82, yb + 5.10, yb + 6.55, M_CONC, M_CONC, 2.4)
    lr_n.box(ab, 4.65, 6.15, 5.25, 5.75, yb + 6.50, yb + 7.25, M_CONC, M_CONC, 2.0)
    pc_pt = lr_n.pt(5.40, 5.50, yb + 7.20)
    ab.add_beam(pc_pt, pc_pt + Vector((0, 0, 1.35)), 0.16, 0.16, M_CONC)
    ab.add_beam(pc_pt + Vector((-0.42, 0, 0.88)), pc_pt + Vector((0.42, 0, 0.88)), 0.14, 0.14, M_CONC)
    _add_round_arch_win(ab, lr_n, "S", 5.40, yb + 0.15, yb + 3.95, 2.15, 5.85, M_CONC, M_TIMBER, 0.34)

    # Low dressed grey-stone churchyard wall & stone gate pillar on SE tower courtyard (clear of west stock wall!)
    lr_t.box(ab, -2.5, 6.2, 6.4, 7.05, y_skirt + 2.5, yb + 1.55, M_GREYST, M_CONC, 3.0)
    lr_t.box(ab, -2.85, -2.15, 6.25, 7.20, y_skirt + 2.5, yb + 1.95, M_CONC, M_CONC, 2.2)

    # Heritage board outside SE churchyard corner
    _add_heritage_board(ab, fr, -11497.5, -2275.5, -20.0, "balhorn", zone)

    # --- 3. Surrounding Balhorn Habichtswald Village Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - (-11513.5), o["cz"] - (-2288.0)) < 21.5:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.0)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w80_glb(ab, mats, "BadEmstalBalhornKirche", "bad_emstal_balhorn_kirche")


if __name__ == "__main__":
    build_obergeis()
    build_loehlbach()
    build_weissenborn()
    build_balhorn()
    print("[WAVE80] All 4 GLBs exported cleanly.")
