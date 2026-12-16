#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 83 Hero Landmark Builder (4 modular GLBs, <= 3.45 MB each, 0 Draco, 0 WebP, 0 Cyrillic):
  1. heringen_herfa_kirche.glb        - 1912 Heimatstil Ev. Kirche Herfa (Werra-Kali)
  2. waldeck_hoeringhausen_kirche.glb - Medieval Ev. Kirche Hoeringhausen (28.8m Knickhelm)
  3. waldeck_netze_klosterkirche.glb  - 1150/1228 Klosterkirche St. Maria Netze (28.2m Laternenhaube)
  4. heli_quentel_schieferkirche.glb  - Ev. Schieferkirche Quentel (Vollverschieferung + East Stone-Fachwerk!)
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave83_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_CREAM, M_WHITE, M_OCHRE, M_REDSAND, M_QUARRY, M_BUNT, M_SLATEW,
    M_FW_DARK, M_FW_RED, M_RSLATE, M_RCLAY, M_RBROWN,
    M_GLASS, M_DARK, M_TIMBER, M_GOLD, M_CONC, M_ATLAS, M_REDBEAM,
    terrain_h, clear_scene, make_w83_materials, LocalFrame, LocalRot,
    ArchBuilder, add_sign_plate, add_recessed_window,
    add_gabled_roof, add_hipped_roof, add_village_house, export_w83_glb,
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
# SECTOR 1: HERINGEN-HERFA (1911-1912 Heimatstil Ev. Kirche Herfa)
# =============================================================================
def build_herfa():
    clear_scene()
    mats = make_w83_materials()
    ab = ArchBuilder()
    zone = "sec1"
    ax, az = ANCHORS["heringen_herfa_kirche"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["heringen_herfa_kirche"]
    rng = random.Random(8301)

    # Exact HVBG footprints:
    # Nave:  (36832.5, 40265.6), 10.3 x 9.7 m, deg = 43.8 deg, gy = 295.2m
    # Tower: (36838.2, 40270.5), 4.8 x 4.6 m, deg = 43.8 deg, h = 19.0m
    # Flanking side bays: (36840.5, 40268.0) & (36835.6, 40273.2)
    lr_n = LocalRot(fr, 36832.5, 40265.6, 43.8)
    lr_t = LocalRot(fr, 36838.2, 40270.5, 43.8)

    y_min_n, _, y_n = lr_n.min_max_h(-5.4, 5.4, -5.2, 5.2)
    y_min_t, _, y_t = lr_t.min_max_h(-2.8, 2.8, -5.2, 5.2)
    yb = min(y_n, y_t)
    y_skirt = min(y_min_n, y_min_t) - 6.0

    # --- 1. 1912 Heimatstil Nave (warm Buntsandstein plinth + cream plaster + red-sandstone quoins) ---
    nhu, nhv = 5.35, 4.85
    y_neave = yb + 6.45
    lr_n.box(ab, -nhu - 0.16, nhu + 0.16, -nhv - 0.16, nhv + 0.16, y_skirt, yb + 1.45, M_BUNT, M_REDSAND, 3.4)
    lr_n.box(ab, -nhu, nhu, -nhv, nhv, yb + 1.40, y_neave, M_CREAM, M_CREAM, 4.0)
    for su, u_e in ((-1, -nhu), (1, nhu)):
        for sv, v_e in ((-1, -nhv), (1, nhv)):
            _add_quoin_column(ab, lr_n, u_e, v_e, su, sv, yb + 1.4, y_neave - 0.1, M_REDSAND, 0.65)
    # Round-arched Heimatstil windows (3 bays S & N, recessed portal on NW gable)
    for pu in (-3.2, 0.0, 3.2):
        _add_round_arch_win(ab, lr_n, "S", pu, yb + 2.15, yb + 5.35, 1.18,  nhv, M_REDSAND, M_GLASS, 0.24, fast=False)
        _add_round_arch_win(ab, lr_n, "N", pu, yb + 2.15, yb + 5.35, 1.18, -nhv, M_REDSAND, M_GLASS, 0.24, fast=False)
    _add_round_arch_win(ab, lr_n, "W", 0.0, yb + 0.2, yb + 3.45, 1.75, -nhu, M_REDSAND, M_TIMBER, 0.28)
    _add_round_arch_win(ab, lr_n, "W", -2.6, yb + 2.4, yb + 5.1, 0.96, -nhu, M_REDSAND, M_GLASS, 0.22)
    _add_round_arch_win(ab, lr_n, "W",  2.6, yb + 2.4, yb + 5.1, 0.96, -nhu, M_REDSAND, M_GLASS, 0.22)
    # Steep terracotta-orange clay hipped/gabled roof (matching 01b_sat_herfa_kirche.png!)
    add_gabled_roof(ab, lr_n, nhu, nhv, y_neave, 4.85, M_RCLAY, M_CREAM, overhang=0.45)

    # --- 2. 1912 SE Choir Bell Tower (h ~ 19.5m) + Twin Flanking Side Annexes ---
    thu, thv = 2.45, 2.45
    y_tstone = yb + 9.2
    y_tslate = yb + 12.6
    lr_t.box(ab, -thu - 0.14, thu + 0.14, -thv - 0.14, thv + 0.14, y_skirt, yb + 1.45, M_BUNT, M_REDSAND, 3.2)
    lr_t.box(ab, -thu, thu, -thv, thv, yb + 1.40, y_tstone, M_BUNT, M_BUNT, 3.6)
    for su, u_e in ((-1, -thu), (1, thu)):
        for sv, v_e in ((-1, -thv), (1, thv)):
            _add_quoin_column(ab, lr_t, u_e, v_e, su, sv, yb + 1.4, y_tstone - 0.1, M_REDSAND, 0.62)
    # Twin flanking low Heimatstil side bays (exact match to HVBG flanking annexes!)
    for sv_b in (-1.0, 1.0):
        v0 = min(sv_b * thv, sv_b * (thv + 2.55))
        v1 = max(sv_b * thv, sv_b * (thv + 2.55))
        lr_t.box(ab, -2.1, 2.1, v0, v1, y_skirt, yb + 4.35, M_CREAM, M_RCLAY, 3.6)
        lr_t.box(ab, -2.18, 2.18, v0, v1, y_skirt, yb + 1.35, M_BUNT, M_REDSAND, 3.2)
        add_gabled_roof(ab, lr_t, 2.15, 1.30, yb + 4.35, 1.65, M_RCLAY, M_CREAM, overhang=0.28, uc=0.0, vc=sv_b * (thv + 1.28))

    # Dark-slate upper belfry stage with slatted louvers & clocks + octagonal dark-slate spire!
    lr_t.box(ab, -thu - 0.12, thu + 0.12, -thv - 0.12, thv + 0.12, y_tstone - 0.05, y_tslate, M_RSLATE, M_RSLATE, 3.2)
    for face, wc in (("E", thu + 0.12), ("S", thv + 0.12), ("N", -thv - 0.12), ("W", -thu - 0.12)):
        _add_round_arch_win(ab, lr_t, face, 0.0, y_tstone + 0.9, y_tslate - 0.55, 0.96, wc, M_DARK, M_DARK, 0.16)
    add_sign_plate(ab, lr_t.pt(thu + 0.08, 0.0, yb + 7.55), lr_t.eu, lr_t.ez, 1.32, 1.32, "clock_dark", M_ATLAS, M_DARK, 0.06)
    add_sign_plate(ab, lr_t.pt(0.0, thv + 0.08, yb + 7.55), lr_t.ev, lr_t.ez, 1.32, 1.32, "clock_dark", M_ATLAS, M_DARK, 0.06)
    add_sign_plate(ab, lr_t.pt(0.0, -thv - 0.08, yb + 7.55), -lr_t.ev, lr_t.ez, 1.32, 1.32, "clock_dark", M_ATLAS, M_DARK, 0.06)

    # Flared dark-slate hip transition -> graceful octagonal Heimatstil spire reaching ~19.6m!
    add_hipped_roof(ab, lr_t, thu + 0.18, thv + 0.18, y_tslate, 1.75, M_RSLATE, hip_in=1.1, overhang=0.26)
    sp_base = lr_t.pt(0.0, 0.0, y_tslate + 0.95)
    ab.add_lathe(sp_base, [
        (2.05, 0.00), (1.72, 0.75), (1.28, 2.05), (0.72, 4.15), (0.28, 5.75), (0.06, 6.75),
    ], 8, M_RSLATE, 3.0, smooth=False, phase=math.pi / 8.0)
    _add_spire_cross(ab, sp_base + Vector((0, 0, 6.70)), h_rod=1.95, m_rod=M_GOLD, weathercock=True)

    # Heritage board on SW church lawn
    _add_heritage_board(ab, fr, 36824.5, 40275.5, 22.0, "herfa", zone)

    # --- 3. Surrounding Herfa Werra-Kali Village Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - 36835.0, o["cz"] - 40268.0) < 16.5:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.0)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w83_glb(ab, mats, "HeringenHerfaKirche", "heringen_herfa_kirche")


# =============================================================================
# SECTOR 2: WALDECK-HOERINGHAUSEN (Medieval Ev. Kirche + 28.8m Knickhelm!)
# =============================================================================
def build_hoeringhausen():
    clear_scene()
    mats = make_w83_materials()
    ab = ArchBuilder()
    zone = "sec2"
    ax, az = ANCHORS["waldeck_hoeringhausen_kirche"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["waldeck_hoeringhausen_kirche"]
    rng = random.Random(8302)

    # Exact HVBG footprints:
    # Massive West Tower: (-29033.1, -2086.8), 6.8 x 5.6 m, deg = -10.5 deg, gy = 343.8m, h = 28.8m
    # White-plastered Nave + East Apse: (-29023.5, -2088.6), 14.5 x 10.2 m, deg = -10.5 deg
    lr_t = LocalRot(fr, -29033.1, -2086.8, -10.5)
    lr_n = LocalRot(fr, -29023.5, -2088.6, -10.5)

    y_min_t, _, y_t = lr_t.min_max_h(-3.2, 3.2, -3.6, 3.6)
    y_min_n, _, y_n = lr_n.min_max_h(-7.5, 8.5, -5.5, 5.5)
    yb = min(y_t, y_n)
    y_skirt = min(y_min_t, y_min_n) - 6.0

    # --- 1. Massive Medieval Quarry-Stone West Tower + 28.8m Concave Knickhelm (1:1 06b_wiki_hoeringhausen.jpg!) ---
    thu, thv = 2.95, 3.35
    y_tstone = yb + 14.6
    lr_t.box(ab, -thu - 0.16, thu + 0.16, -thv - 0.16, thv + 0.16, y_skirt, yb + 1.25, M_QUARRY, M_QUARRY, 3.6)
    lr_t.box(ab, -thu, thu, -thv, thv, yb + 1.20, y_tstone, M_QUARRY, M_QUARRY, 3.8)
    for su, u_e in ((-1, -thu), (1, thu)):
        for sv, v_e in ((-1, -thv), (1, thv)):
            _add_quoin_column(ab, lr_t, u_e, v_e, su, sv, yb + 1.2, y_tstone - 0.15, M_OCHRE, 0.72)

    # Pointed Gothic lancet belfry openings in warm red-sandstone frames high under cornice (1:1 photo!)
    for face, wc in (("S", thv), ("N", -thv), ("W", -thu)):
        _add_lancet_win(ab, lr_t, face, 0.0, yb + 11.4, yb + 13.75, 0.96, wc, M_REDSAND, M_DARK, 0.28)
    # Recessed West entrance portal & small lower light
    _add_round_arch_win(ab, lr_t, "W", 0.0, yb + 0.2, yb + 3.3, 1.65, -thu, M_OCHRE, M_TIMBER, 0.28)
    add_recessed_window(ab, lr_t, "S", -0.8, yb + 5.8, yb + 7.1, 0.56, thv, M_OCHRE, M_DARK, M_OCHRE, 0.20, fast=True)
    # Clocks on South & West faces
    add_sign_plate(ab, lr_t.pt(0.0, thv + 0.06, yb + 9.4), lr_t.ev, lr_t.ez, 1.38, 1.38, "clock_dark", M_ATLAS, M_DARK, 0.06)
    add_sign_plate(ab, lr_t.pt(-thu - 0.06, 0.0, yb + 9.4), -lr_t.eu, lr_t.ez, 1.38, 1.38, "clock_dark", M_ATLAS, M_DARK, 0.06)

    # ICONIC CONCAVE OCTAGONAL DARK-SLATE KNICKHELM SPIRE rising from 4-sided flared hip base to 28.8m (1:1 photo!)
    add_hipped_roof(ab, lr_t, thu + 0.18, thv + 0.18, y_tstone - 0.10, 2.75, M_RSLATE, hip_in=1.25, overhang=0.35)
    sp_base = lr_t.pt(0.0, 0.0, y_tstone + 1.55)
    ab.add_lathe(sp_base, [
        (2.45, 0.00), (2.08, 1.25), (1.68, 3.40), (1.24, 6.20),
        (0.76, 9.10), (0.34, 11.45), (0.06, 12.80),
    ], 8, M_RSLATE, 3.2, smooth=False, phase=math.pi / 8.0)
    _add_spire_cross(ab, sp_base + Vector((0, 0, 12.75)), h_rod=2.40, m_rod=M_GOLD, weathercock=True)

    # --- 2. Crisp White-Plastered Nave with Steep Dark-Slate Roof & Polygonal East Apse (1:1 photo + satellite!) ---
    nhu, nhv = 7.45, 5.05
    y_neave = yb + 6.85
    lr_n.box(ab, -nhu, nhu, -nhv, nhv, y_skirt, yb + 1.05, M_QUARRY, M_CONC, 3.6)
    lr_n.box(ab, -nhu, nhu, -nhv, nhv, yb + 1.00, y_neave, M_WHITE, M_WHITE, 4.0)
    # Tall round-arched nave windows (3 bays S & N)
    for pu in (-4.4, 0.0, 4.4):
        _add_round_arch_win(ab, lr_n, "S", pu, yb + 2.0, yb + 5.6, 1.28,  nhv, M_OCHRE, M_GLASS, 0.24, fast=False)
        _add_round_arch_win(ab, lr_n, "N", pu, yb + 2.0, yb + 5.6, 1.28, -nhv, M_OCHRE, M_GLASS, 0.24, fast=False)
    # Steep DARK-SLATE roof hipped cleanly over the East choir apse (exact match to 06b photo & 02_sat_sec2!)
    h_nridge = 5.45
    add_hipped_roof(ab, lr_n, nhu, nhv, y_neave, h_nridge, M_RSLATE, hip_in=3.0, overhang=0.45)
    # Characteristic tiny shed roof dormers on South & North slate nave roof slopes (1:1 photo!)
    for sign_v, f_dm in ((1.0, "S"), (-1.0, "N")):
        vc_d = sign_v * 2.85
        lr_n.box(ab, -0.75, 0.75, min(vc_d, vc_d + sign_v * 1.15), max(vc_d, vc_d + sign_v * 1.15),
                 y_neave + 1.45, y_neave + 2.65, M_RSLATE, M_RSLATE, 2.0)
        add_recessed_window(ab, lr_n, f_dm, 0.0, y_neave + 1.65, y_neave + 2.45, 0.85,
                            vc_d + sign_v * 1.15, M_DARK, M_GLASS, M_DARK, 0.14, fast=True)

    # Heritage board on SW Kirchplatz
    _add_heritage_board(ab, fr, -29041.0, -2075.5, 18.0, "hoeringhausen", zone)

    # --- 3. Surrounding Hoeringhausen Waldeck Village Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - (-29028.0), o["cz"] - (-2087.5)) < 18.5:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.0)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w83_glb(ab, mats, "WaldeckHoeringhausenKirche", "waldeck_hoeringhausen_kirche")


# =============================================================================
# SECTOR 3: WALDECK-NETZE (1150/1228 Cistercian Klosterkirche St. Maria Netze!)
# =============================================================================
def build_netze():
    clear_scene()
    mats = make_w83_materials()
    ab = ArchBuilder()
    zone = "sec3"
    ax, az = ANCHORS["waldeck_netze_klosterkirche"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["waldeck_netze_klosterkirche"]
    rng = random.Random(8303)

    # Exact HVBG footprints:
    # ~1150 Transverse Romanesque West Tower: (-21456.2, 3181.4), 5.5 x 7.3 m, deg = -7.0 deg, gy=313.1, h=28.2m
    # 1228/1320 Two-Aisled Gothic Hall Church: (-21439.2, 3176.5), 27.5 x 15.5 m, deg = -7.0 deg, h=20.9m
    # South Cloister Wing / Sacristy:         (-21446.3, 3187.9), 12.7 x 7.0 m, deg = -7.0 deg
    lr_t = LocalRot(fr, -21456.2, 3181.4, -7.0)
    lr_n = LocalRot(fr, -21439.2, 3176.5, -7.0)

    y_min_t, _, y_t = lr_t.min_max_h(-3.2, 3.2, -4.0, 4.0)
    y_min_n, _, y_n = lr_n.min_max_h(-14.0, 14.0, -8.0, 8.0)
    yb = min(y_t, y_n)
    y_skirt = min(y_min_t, y_min_n) - 6.5

    # --- 1. Massive ~1150 Romanesque Transverse Sandstone West Tower (28.2m + 1840-45 Laternenhaube!) ---
    thu, thv = 2.95, 3.85
    y_tstone = yb + 16.4
    lr_t.box(ab, -thu - 0.16, thu + 0.16, -thv - 0.16, thv + 0.16, y_skirt, yb + 1.35, M_OCHRE, M_OCHRE, 3.6)
    lr_t.box(ab, -thu, thu, -thv, thv, yb + 1.30, y_tstone, M_QUARRY, M_QUARRY, 4.0)
    for su, u_e in ((-1, -thu), (1, thu)):
        for sv, v_e in ((-1, -thv), (1, thv)):
            _add_quoin_column(ab, lr_t, u_e, v_e, su, sv, yb + 1.3, y_tstone - 0.2, M_OCHRE, 0.72)
    for sy in (yb + 6.5, yb + 11.8, y_tstone - 0.25):
        lr_t.box(ab, -thu - 0.14, thu + 0.14, -thv - 0.14, thv + 0.14, sy, sy + 0.25, M_OCHRE, M_OCHRE, 3.0)

    # Paired Romanesque Doppelarkaden (bifora!) in upper belfry on all 4 faces (Dehio 1:1!)
    for face, wc in (("W", -thu), ("E", thu)):
        _add_round_arch_win(ab, lr_t, face, -0.78, yb + 12.8, yb + 15.3, 0.92, wc, M_OCHRE, M_DARK, 0.26)
        _add_round_arch_win(ab, lr_t, face,  0.78, yb + 12.8, yb + 15.3, 0.92, wc, M_OCHRE, M_DARK, 0.26)
        p0 = lr_t.pt(wc + (0.08 if face == "E" else -0.08), 0.0, yb + 12.7)
        ab.add_textured_cyl(p0, p0 + Vector((0, 0, 2.5)), 0.12, 0.11, 8, M_OCHRE, M_OCHRE)
    for face, wc in (("S", thv), ("N", -thv)):
        _add_round_arch_win(ab, lr_t, face, -0.64, yb + 12.8, yb + 15.3, 0.84, wc, M_OCHRE, M_DARK, 0.26)
        _add_round_arch_win(ab, lr_t, face,  0.64, yb + 12.8, yb + 15.3, 0.84, wc, M_OCHRE, M_DARK, 0.26)
    # Recessed Romanesque West Portal & clocks
    _add_round_arch_win(ab, lr_t, "W", 0.0, yb + 0.2, yb + 3.8, 2.05, -thu, M_OCHRE, M_TIMBER, 0.34)
    add_sign_plate(ab, lr_t.pt(-thu - 0.06, 0.0, yb + 10.0), -lr_t.eu, lr_t.ez, 1.48, 1.48, "clock_dark", M_ATLAS, M_DARK, 0.06)
    add_sign_plate(ab, lr_t.pt(0.0, thv + 0.06, yb + 10.0), lr_t.ev, lr_t.ez, 1.48, 1.48, "clock_dark", M_ATLAS, M_DARK, 0.06)

    # 1840-45 Dark-Slate Baroque Laternenhaube (flared hipped slate roof -> octagonal cupola -> lantern -> spire -> ~28.2m!)
    add_hipped_roof(ab, lr_t, thu + 0.18, thv + 0.18, y_tstone - 0.08, 2.65, M_RSLATE, hip_in=1.55, overhang=0.35)
    lh_base = lr_t.pt(0.0, 0.0, y_tstone + 1.65)
    ab.add_lathe(lh_base, [
        (2.45, 0.00), (2.56, 0.85), (2.32, 1.85), (1.62, 2.85), (1.28, 3.40),  # Lower slate bell cupola
        (1.36, 3.60), (1.26, 6.20), (1.46, 6.40),                              # Open octagonal slate lantern + cornice
        (1.38, 7.15), (0.98, 8.05), (0.45, 9.05), (0.06, 10.15),               # Upper Haube cap & finial cone
    ], 8, M_RSLATE, 3.2, smooth=False, phase=math.pi / 8.0)
    # Dark arched lantern openings (offset R*0.97 -> 0 clipping!)
    for k in range(8):
        ang = k * math.pi / 4.0
        n_dir = Vector((math.cos(ang), math.sin(ang), 0.0))
        r_dir = Vector((-math.sin(ang), math.cos(ang), 0.0))
        lc = lh_base + Vector((0, 0, 4.90)) + n_dir * (1.26 * 0.97)
        ab.add_quad(lc - r_dir * 0.25 - Vector((0, 0, 0.95)), lc + r_dir * 0.25 - Vector((0, 0, 0.95)),
                    lc + r_dir * 0.25 + Vector((0, 0, 0.95)), lc - r_dir * 0.25 + Vector((0, 0, 0.95)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_DARK)
    _add_spire_cross(ab, lh_base + Vector((0, 0, 10.10)), h_rod=2.45, m_rod=M_GOLD, weathercock=True)

    # --- 2. Monumental 1228/1320 Two-Aisled Gothic Sandstone Abbey Hall Church (27.5 x 15.5 m!) ---
    nhu, nhv = 13.75, 7.45
    y_neave = yb + 11.4
    lr_n.box(ab, -nhu - 0.18, nhu + 0.18, -nhv - 0.18, nhv + 0.18, y_skirt, yb + 1.35, M_OCHRE, M_OCHRE, 3.8)
    lr_n.box(ab, -nhu, nhu, -nhv, nhv, yb + 1.30, y_neave, M_QUARRY, M_QUARRY, 4.2)
    lr_n.box(ab, -nhu - 0.22, nhu + 0.22, -nhv - 0.22, nhv + 0.22, y_neave - 0.28, y_neave + 0.08, M_OCHRE, M_OCHRE, 3.0)

    # Massive stepped Gothic sandstone buttresses along South, North & East choir walls!
    for bu in (-13.2, -6.8, -0.4, 6.0, 13.2):
        for sign_v in (1.0, -1.0):
            v_w = sign_v * nhv
            lr_n.box(ab, bu - 0.48, bu + 0.48, min(v_w, v_w + sign_v * 1.15), max(v_w, v_w + sign_v * 1.15),
                     y_skirt, yb + 5.8, M_OCHRE, M_CONC, 3.0)
            lr_n.box(ab, bu - 0.40, bu + 0.40, min(v_w, v_w + sign_v * 0.78), max(v_w, v_w + sign_v * 0.78),
                     yb + 5.7, y_neave - 0.65, M_OCHRE, M_CONC, 3.0)
    # East choir buttresses
    for bv in (-5.6, -2.0, 2.0, 5.6):
        lr_n.box(ab, nhu, nhu + 1.05, bv - 0.44, bv + 0.44, y_skirt, yb + 5.8, M_OCHRE, M_CONC, 3.0)
        lr_n.box(ab, nhu, nhu + 0.72, bv - 0.36, bv + 0.36, yb + 5.7, y_neave - 0.65, M_OCHRE, M_CONC, 3.0)

    # Soaring High-Gothic pointed tracery lancet windows (4 bays along S & N + grand East Altar triplet!)
    for wu in (-10.0, -3.6, 2.8, 9.6):
        _add_lancet_win(ab, lr_n, "S", wu, yb + 3.2, yb + 9.8, 1.85,  nhv, M_OCHRE, M_GLASS, 0.30)
        _add_lancet_win(ab, lr_n, "N", wu, yb + 3.2, yb + 9.8, 1.85, -nhv, M_OCHRE, M_GLASS, 0.30)
    # Grand East High-Gothic choir windows (illuminating the 1370 Netzer Altar!)
    _add_lancet_win(ab, lr_n, "E",  0.0, yb + 3.2, yb + 10.4, 2.45, nhu, M_OCHRE, M_GLASS, 0.32)
    _add_lancet_win(ab, lr_n, "E", -3.8, yb + 3.6, yb +  9.2, 1.45, nhu, M_OCHRE, M_GLASS, 0.28)
    _add_lancet_win(ab, lr_n, "E",  3.8, yb + 3.6, yb +  9.2, 1.45, nhu, M_OCHRE, M_GLASS, 0.28)

    # Steep reconstructed dark brown-tile Abbey gable roof (matching 03_sat_sec3_z18.png, reaching ~20.9m!)
    add_gabled_roof(ab, lr_n, nhu, nhv, y_neave, 8.65, M_RBROWN, M_QUARRY, overhang=0.45)

    # South Cloister Sacristy / Chapter Wing (exact HVBG footprint (-21446.3, 3187.9), 12.7 x 7.0 m!)
    lr_n.box(ab, -13.2, -0.5, nhv - 0.2, nhv + 6.8, y_skirt, yb + 6.45, M_QUARRY, M_RBROWN, 4.0)
    add_gabled_roof(ab, lr_n, 6.40, 3.55, yb + 6.45, 3.45, M_RBROWN, M_QUARRY, overhang=0.36, uc=-6.85, vc=nhv + 3.30)
    for wu in (-10.6, -6.8, -3.0):
        _add_lancet_win(ab, lr_n, "S", wu, yb + 2.2, yb + 5.2, 1.15, nhv + 6.8, M_OCHRE, M_GLASS, 0.24)

    # Heritage board on SE monastery approach
    _add_heritage_board(ab, fr, -21423.5, 3190.0, -24.0, "netze", zone)

    # --- 3. Surrounding Netze Waldeck Village Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - (-21444.0), o["cz"] - 3179.5) < 25.5:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.0)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w83_glb(ab, mats, "WaldeckNetzeKlosterkirche", "waldeck_netze_klosterkirche")


# =============================================================================
# SECTOR 4: HESSISCH LICHTENAU-QUENTEL (Vollverschieferung + East Stone-Fachwerk!)
# =============================================================================
def build_quentel():
    clear_scene()
    mats = make_w83_materials()
    ab = ArchBuilder()
    zone = "sec4"
    ax, az = ANCHORS["heli_quentel_schieferkirche"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["heli_quentel_schieferkirche"]
    rng = random.Random(8304)

    # Exact HVBG footprint (d = 0.6m from Nominatim Ev. Kirche, Pfarrsteg 6, Quentel!):
    # (17119.2, 5879.5), 16.6 x 7.7 m, deg = -12.3 deg, gy = 341.7m
    lr = LocalRot(fr, 17119.2, 5879.5, -12.3)
    y_min, _, yb = lr.min_max_h(-8.5, 8.5, -4.5, 4.5)
    y_skirt = y_min - 6.0

    # --- 1. Iconic Vollverschieferung + Exposed Crimson-Timber Quarry-Stone East Wall (1:1 08b & 08d photos!) ---
    hu, hv = 8.25, 3.95
    y_plinth = yb + 1.35
    y_eave = yb + 6.65

    # Warm ochre/sandstone ashlar plinth wrapping the full base (1:1 08b_wiki_quentel.jpg!)
    lr.box(ab, -hu - 0.08, hu + 0.08, -hv - 0.08, hv + 0.08, y_skirt, y_plinth, M_OCHRE, M_OCHRE, 3.2)
    # Full scalloped dark-slate shingle-clad hall (M_SLATEW, Vollverschieferung on S, N & W walls!)
    lr.box(ab, -hu, hu - 0.06, -hv, hv, y_plinth - 0.04, y_eave, M_SLATEW, M_SLATEW, 3.2)

    # ICONIC EAST END WALL: EXPOSED QUARRY-STONE INFILL + TRUE 3D CRIMSON-RED TIMBER FACHWERK (1:1 08d_wiki_quentel.jpg!)
    lr.box(ab, hu - 0.14, hu + 0.02, -hv + 0.06, hv - 0.06, y_plinth - 0.04, y_eave, M_QUARRY, M_QUARRY, 3.4)
    # 3D crimson-red timber posts, horizontal rails & diagonal braces right across the East face!
    ew = hu + 0.05
    # Horizontal sill, 2 mid-rails & top wall plate
    for hy in (y_plinth + 0.10, y_plinth + 1.78, y_plinth + 3.48, y_eave - 0.14):
        ab.add_beam(lr.pt(ew, -hv + 0.04, hy), lr.pt(ew, hv - 0.04, hy), 0.19, 0.17, M_REDBEAM)
    # 5 vertical crimson timber posts across East facade
    v_posts = [-hv + 0.12, -hv * 0.50, 0.0, hv * 0.50, hv - 0.12]
    for vp in v_posts:
        ab.add_beam(lr.pt(ew, vp, y_plinth + 0.04), lr.pt(ew, vp, y_eave - 0.06), 0.19, 0.17, M_REDBEAM)
    # Authentic diagonal Hessian crimson braces on East wall (exact pattern of 08d_wiki_quentel.jpg!)
    for (v0, v1, ya, yb_d) in [
        (v_posts[0], v_posts[1], y_plinth + 0.12, y_plinth + 3.46),
        (v_posts[2], v_posts[1], y_plinth + 0.12, y_plinth + 3.46),
        (v_posts[3], v_posts[4], y_plinth + 0.12, y_plinth + 3.46),
        (v_posts[2], v_posts[3], y_plinth + 0.12, y_plinth + 1.78),
    ]:
        ab.add_beam(lr.pt(ew, v0, ya), lr.pt(ew, v1, yb_d), 0.17, 0.15, M_REDBEAM)

    # 3 tall crisp WHITE multi-pane round-arched windows + 1 rectangular white staircase window on S & N (1:1 08b photo!)
    for pu in (-1.2, 2.4, 5.8):
        _add_round_arch_win(ab, lr, "S", pu, y_plinth + 0.25, y_eave - 0.72, 1.34,  hv, M_WHITE, M_GLASS, 0.20, fast=False)
        _add_round_arch_win(ab, lr, "N", pu, y_plinth + 0.25, y_eave - 0.72, 1.34, -hv, M_WHITE, M_GLASS, 0.20, fast=False)
    # Rectangular white multi-pane staircase window toward West end (exact 1:1 08b photo!)
    add_recessed_window(ab, lr, "S", -5.2, y_plinth + 0.25, y_plinth + 2.85, 1.25,  hv, M_WHITE, M_GLASS, M_WHITE, 0.18, fast=False)
    add_recessed_window(ab, lr, "N", -5.2, y_plinth + 0.25, y_plinth + 2.85, 1.25, -hv, M_WHITE, M_GLASS, M_WHITE, 0.18, fast=False)
    # West entrance portal & small gallery window
    add_recessed_window(ab, lr, "W", 0.0, yb + 0.2, yb + 2.9, 1.45, -hu, M_WHITE, M_TIMBER, M_OCHRE, 0.24, fast=True)

    # Bright terracotta-orange clay hipped/half-hipped roof (M_RCLAY, exact 1:1 08b, 08d & 04b_sat!)
    add_hipped_roof(ab, lr, hu, hv, y_eave, 4.15, M_RCLAY, hip_in=2.8, overhang=0.42)

    # --- 2. Iconic West Dark-Slate Dachreiter + Octagonal Belfry + Baroque Bell Dome (1:1 08d_wiki_quentel.jpg!) ---
    u_t = -hu + 3.05
    tw = 1.85
    y_t0 = y_eave + 1.25
    y_t1 = y_eave + 4.95
    # Square dark-slate base rising through West roof ridge
    lr.box(ab, u_t - tw, u_t + tw, -tw, tw, y_t0, y_t1, M_SLATEW, M_RSLATE, 2.8)
    # Flared dark-slate transition collar -> octagonal dark-slate belfry drum -> Baroque bulbous bell dome -> spire!
    lr.box(ab, u_t - tw - 0.22, u_t + tw + 0.22, -tw - 0.22, tw + 0.22, y_t1 - 0.12, y_t1 + 0.14, M_RSLATE, M_RSLATE, 2.4)
    d_base = lr.pt(u_t, 0.0, y_t1 + 0.08)
    ab.add_lathe(d_base, [
        (1.85, 0.00), (1.76, 3.05), (1.96, 3.25),                          # Octagonal slate belfry drum + cornice
        (1.90, 3.85), (1.68, 4.65), (1.18, 5.30), (0.48, 5.85), (0.06, 6.65),  # Baroque bell Haube dome
    ], 8, M_RSLATE, 2.8, smooth=False, phase=math.pi / 8.0)
    # Arched dark louvered sound openings around octagonal belfry drum (offset R*0.97 -> 0 clipping!)
    for k in range(0, 8, 2):
        ang = k * math.pi / 4.0
        n_dir = Vector((math.cos(ang), math.sin(ang), 0.0))
        r_dir = Vector((-math.sin(ang), math.cos(ang), 0.0))
        lc = d_base + Vector((0, 0, 1.72)) + n_dir * (1.76 * 0.97)
        ab.add_quad(lc - r_dir * 0.36 - Vector((0, 0, 0.86)), lc + r_dir * 0.36 - Vector((0, 0, 0.86)),
                    lc + r_dir * 0.36 + Vector((0, 0, 0.86)), lc - r_dir * 0.36 + Vector((0, 0, 0.86)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_DARK)
    _add_spire_cross(ab, d_base + Vector((0, 0, 6.60)), h_rod=2.15, m_rod=M_GOLD, weathercock=True)

    # Low stone churchyard retaining terrace along SE & East side (as in 08d_wiki_quentel.jpg!)
    lr.box(ab, -8.5, 11.0, 6.2, 6.85, y_skirt + 2.5, yb + 0.65, M_OCHRE, M_CONC, 3.0)
    lr.box(ab, 10.4, 11.0, -5.5, 6.85, y_skirt + 2.5, yb + 0.65, M_OCHRE, M_CONC, 3.0)

    # Heritage board cleanly outside SE stone retaining wall
    bx, bz = lr.wxz(12.8, 5.8)
    _add_heritage_board(ab, fr, bx, bz, -28.0, "quentel", zone)

    # --- 3. Surrounding Quentel Soehrewald Village Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - 17119.2, o["cz"] - 5879.5) < 17.0:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.0)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w83_glb(ab, mats, "HeliQuentelSchieferkirche", "heli_quentel_schieferkirche")


if __name__ == "__main__":
    build_herfa()
    build_hoeringhausen()
    build_netze()
    build_quentel()
    print("[WAVE83] All 4 GLBs exported cleanly.")
