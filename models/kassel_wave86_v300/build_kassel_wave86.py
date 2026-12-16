#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 86 Hero Landmark Builder (4 modular GLBs, <= 3.45 MB each, 0 Draco, 0 WebP, 0 Cyrillic):
  1. korbach_meineringhausen_kirche.glb        - 12th-c. Romanesque Ev. Kirche (slate saddle-roof tower)
  2. sontra_wichmannshausen_martinskirche.glb  - 15th-c. St. Martinskirche (crimson Fachwerk belfry & clay roof)
  3. liebenau_niedermeiser_kirche.glb          - 36.8m Ev. Kirche Niedermeiser (white plaster, red quoins, spire)
  4. volkmarsen_kuelte_kirche.glb              - 12th-c. Ev. Kirche Kuelte (32.1m transverse saddle tower + spire)
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave86_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_CREAM, M_WHITE, M_OCHRE, M_REDSAND, M_QUARRY, M_BUNT,
    M_FW_DARK, M_FW_RED, M_RSLATE, M_RCLAY, M_RBROWN,
    M_GLASS, M_DARK, M_TIMBER, M_REDBEAM, M_GOLD, M_CONC, M_ATLAS,
    terrain_h, clear_scene, make_w86_materials, LocalFrame, LocalRot,
    ArchBuilder, add_sign_plate, add_recessed_window,
    add_gabled_roof, add_hipped_roof, add_village_house, export_w86_glb,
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


def _add_half_hipped_roof(ab, lr, hu, hv, y_eave, h_ridge, m_roof, m_gable, hip_h=0.45, hip_in=2.1, overhang=0.42):
    """Authentic German Kruegerwalm (half-hipped roof) with trapezoidal lower gable + hipped upper cap."""
    ou, ov = hu + overhang, hv + overhang
    y_hip = y_eave + h_ridge * (1.0 - hip_h)
    hv_hip = hv * hip_h
    ov_hip = ov * hip_h
    hi = min(hip_in, hu * 0.45)

    p_sw = lr.pt(-ou,  ov, y_eave - 0.18)
    p_se = lr.pt( ou,  ov, y_eave - 0.18)
    p_ne = lr.pt( ou, -ov, y_eave - 0.18)
    p_nw = lr.pt(-ou, -ov, y_eave - 0.18)
    m_sw = lr.pt(-ou,  ov_hip, y_hip)
    m_se = lr.pt( ou,  ov_hip, y_hip)
    m_ne = lr.pt( ou, -ov_hip, y_hip)
    m_nw = lr.pt(-ou, -ov_hip, y_hip)
    r_w  = lr.pt(-hu + hi, 0.0, y_eave + h_ridge)
    r_e  = lr.pt( hu - hi, 0.0, y_eave + h_ridge)

    su = (2 * ou) / 4.0
    sl1 = math.hypot(ov - ov_hip, y_hip - y_eave) / 4.0
    sl2 = math.hypot(ov_hip, h_ridge * hip_h) / 4.0
    # Lower & upper side roof slopes
    ab.add_quad(p_sw, p_se, m_se, m_sw, [(0, 0), (su, 0), (su, sl1), (0, sl1)], m_roof)
    ab.add_quad(m_sw, m_se, r_e, r_w, [(0, 0), (su, 0), (su * 0.85, sl2), (su * 0.15, sl2)], m_roof)
    ab.add_quad(p_ne, p_nw, m_nw, m_ne, [(0, 0), (su, 0), (su, sl1), (0, sl1)], m_roof)
    ab.add_quad(m_ne, m_nw, r_w, r_e, [(0, 0), (su, 0), (su * 0.85, sl2), (su * 0.15, sl2)], m_roof)
    # Upper triangular hip caps on West & East ends
    svh = (2 * ov_hip) / 4.0
    ab.add_tri(m_nw, m_sw, r_w, [(0, 0), (svh, 0), (svh * 0.5, sl2)], m_roof)
    ab.add_tri(m_se, m_ne, r_e, [(0, 0), (svh, 0), (svh * 0.5, sl2)], m_roof)
    # Trapezoidal West & East lower gable walls
    gw = (2 * hv) / 3.8
    gh = (y_hip - y_eave) / 3.8
    ab.add_quad(lr.pt(-hu, -hv, y_eave), lr.pt(-hu, hv, y_eave),
                lr.pt(-hu, hv_hip, y_hip), lr.pt(-hu, -hv_hip, y_hip),
                [(0, 0), (gw, 0), (gw * 0.78, gh), (gw * 0.22, gh)], m_gable)
    ab.add_quad(lr.pt( hu, hv, y_eave), lr.pt( hu, -hv, y_eave),
                lr.pt( hu, -hv_hip, y_hip), lr.pt( hu, hv_hip, y_hip),
                [(0, 0), (gw, 0), (gw * 0.78, gh), (gw * 0.22, gh)], m_gable)


def _add_heritage_board(ab, fr, wx, wz, deg, key, zone):
    lr = LocalRot(fr, wx, wz, deg)
    y0 = terrain_h(wx, wz, zone)
    lr.box(ab, -1.18, -1.04, -0.09, 0.09, y0 - 1.4, y0 + 2.38, M_TIMBER, M_TIMBER, 2.0)
    lr.box(ab,  1.04,  1.18, -0.09, 0.09, y0 - 1.4, y0 + 2.38, M_TIMBER, M_TIMBER, 2.0)
    add_gabled_roof(ab, lr, 1.32, 0.34, y0 + 2.32, 0.42, M_RSLATE, M_TIMBER, overhang=0.14)
    add_sign_plate(ab, lr.pt(0.0, 0.07, y0 + 1.56), lr.ev, lr.ez, 2.06, 0.96, key, M_ATLAS, M_TIMBER, 0.05)
    add_sign_plate(ab, lr.pt(0.0, -0.07, y0 + 1.56), -lr.ev, lr.ez, 2.06, 0.96, key, M_ATLAS, M_TIMBER, 0.05)


# =============================================================================
# SECTOR 1: KORBACH-MEINERINGHAUSEN (12th-c. Romanesque Ev. Kirche + Saddle Tower)
# =============================================================================
def build_meineringhausen():
    clear_scene()
    mats = make_w86_materials()
    ab = ArchBuilder()
    zone = "sec1"
    ax, az = ANCHORS["korbach_meineringhausen_kirche"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["korbach_meineringhausen_kirche"]
    rng = random.Random(8601)

    # Exact HVBG footprints:
    # West Tower: (-31731.8, -87.8), 5.1 x 6.7 m, deg = -14.0 deg, gy=326.5m, h=17.9m
    # Nave:       (-31720.6, -90.8), 18.6 x 11.6 m, deg = -14.0 deg, gy=328.1m, h=16.3m
    lr_t = LocalRot(fr, -31731.8, -87.8, -14.0)
    lr_n = LocalRot(fr, -31720.6, -90.8, -14.0)

    y_min_t, _, y_t = lr_t.min_max_h(-3.2, 3.2, -3.6, 3.6)
    y_min_n, _, y_n = lr_n.min_max_h(-9.5, 9.5, -6.0, 6.0)
    yb = min(y_t, y_n)
    y_skirt = min(y_min_t, y_min_n) - 6.0

    # --- 1. Iconic Romanesque Golden-Ochre Quarry-Stone West Tower + Slate Saddle Roof (1:1 05_wiki photo!) ---
    thu, thv = 2.95, 3.35
    y_teave = yb + 12.8
    lr_t.box(ab, -thu, thu, -thv, thv, y_skirt, y_teave, M_QUARRY, M_QUARRY, 3.8)
    for su, u_e in ((-1, -thu), (1, thu)):
        for sv, v_e in ((-1, -thv), (1, thv)):
            _add_quoin_column(ab, lr_t, u_e, v_e, su, sv, yb + 0.5, y_teave - 0.1, M_OCHRE, 0.72)

    # Paired Romanesque round-arched sound openings high under cornice on W, S & N faces (1:1 photo!)
    for face, wc in (("W", -thu), ("S", thv), ("N", -thv)):
        _add_round_arch_win(ab, lr_t, face, -0.76, yb + 9.85, yb + 12.05, 0.88, wc, M_OCHRE, M_DARK, 0.28)
        _add_round_arch_win(ab, lr_t, face,  0.76, yb + 9.85, yb + 12.05, 0.88, wc, M_OCHRE, M_DARK, 0.28)
    # Medieval arrow-slit windows lower on tower shaft (1:1 photo!)
    add_recessed_window(ab, lr_t, "W", -0.9, yb + 2.2, yb + 3.4, 0.34, -thu, M_OCHRE, M_DARK, M_OCHRE, 0.22, fast=True)
    add_recessed_window(ab, lr_t, "S",  0.8, yb + 5.2, yb + 6.3, 0.34,  thv, M_OCHRE, M_DARK, M_OCHRE, 0.22, fast=True)

    # ICONIC STEEP DARK-SLATE SADDLE ROOF (ridge runs E-W!) with slate-clad gables & attic louver (1:1 photo!)
    h_tsad = 4.65
    add_gabled_roof(ab, lr_t, thu + 0.05, thv + 0.05, y_teave, h_tsad, M_RSLATE, M_RSLATE, overhang=0.32)
    # Rectangular slatted louver centered in West slate gable triangle!
    add_recessed_window(ab, lr_t, "W", 0.0, y_teave + 1.45, y_teave + 2.55, 1.25, -thu - 0.05, M_DARK, M_DARK, M_DARK, 0.14, fast=True)
    # Orb & gilded weathercock crowning the West gable peak (1:1 photo!)
    _add_spire_cross(ab, lr_t.pt(-thu, 0.0, y_teave + h_tsad), h_rod=2.15, m_rod=M_GOLD, weathercock=True)

    # --- 2. Buttressed Golden-Ochre Stone Nave + Terracotta-Orange Clay Roof (1:1 05_wiki photo!) ---
    nhu, nhv = 9.25, 5.65
    y_neave = yb + 7.25
    lr_n.box(ab, -nhu, nhu, -nhv, nhv, y_skirt, y_neave, M_QUARRY, M_QUARRY, 4.0)
    lr_n.box(ab, -nhu - 0.14, nhu + 0.14, -nhv - 0.14, nhv + 0.14, y_neave - 0.24, y_neave + 0.06, M_OCHRE, M_OCHRE, 3.0)

    # Stepped diagonal/side stone buttresses along S & N nave walls (1:1 photo!)
    for bu in (-8.4, -2.8, 2.8, 8.4):
        for sign_v in (1.0, -1.0):
            vw = sign_v * nhv
            lr_n.box(ab, bu - 0.44, bu + 0.44, min(vw, vw + sign_v * 0.95), max(vw, vw + sign_v * 0.95),
                     y_skirt, yb + 3.9, M_OCHRE, M_CONC, 3.0)
            lr_n.box(ab, bu - 0.36, bu + 0.36, min(vw, vw + sign_v * 0.65), max(vw, vw + sign_v * 0.65),
                     yb + 3.8, y_neave - 0.65, M_OCHRE, M_CONC, 3.0)
    # Tall arched nave windows (3 bays S & N + East choir window)
    for pu in (-5.6, 0.0, 5.6):
        _add_round_arch_win(ab, lr_n, "S", pu, yb + 2.2, yb + 5.8, 1.32,  nhv, M_OCHRE, M_GLASS, 0.24, fast=False)
        _add_round_arch_win(ab, lr_n, "N", pu, yb + 2.2, yb + 5.8, 1.32, -nhv, M_OCHRE, M_GLASS, 0.24, fast=False)
    _add_round_arch_win(ab, lr_n, "E", 0.0, yb + 2.4, yb + 6.0, 1.55, nhu, M_OCHRE, M_GLASS, 0.26, fast=False)

    # Bright terracotta-orange clay hipped/gabled roof + dark-slate vertical chimney stack on South slope (1:1 photo!)
    add_hipped_roof(ab, lr_n, nhu, nhv, y_neave, 5.45, M_RCLAY, hip_in=2.8, overhang=0.44)
    lr_n.box(ab, -1.4, -0.35, 3.1, 4.1, y_neave + 1.2, y_neave + 4.45, M_RSLATE, M_DARK, 2.2)

    # Dressed sandstone churchyard retaining terrace & entrance stairs wrapping SW front (1:1 photo!)
    lr_t.box(ab, -5.8, 16.5, 5.6, 6.45, y_skirt + 2.5, yb + 1.15, M_OCHRE, M_CONC, 3.2)
    lr_t.box(ab, -5.8, -5.0, -4.5, 6.45, y_skirt + 2.5, yb + 1.15, M_OCHRE, M_CONC, 3.2)
    for st in range(4):
        lr_t.box(ab, -2.5 + st * 0.45, -2.0 + st * 0.45, 5.8, 7.6, y_skirt + 3.0, yb + 0.25 + st * 0.25, M_CONC, M_CONC, 2.0)

    # Heritage board on SW corner beside churchyard steps
    _add_heritage_board(ab, fr, -31738.5, -77.5, 22.0, "meineringhausen", zone)

    # --- 3. Surrounding Meineringhausen Waldeck Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - (-31724.0), o["cz"] - (-89.5)) < 19.5:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.0)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w86_glb(ab, mats, "KorbachMeineringhausenKirche", "korbach_meineringhausen_kirche")


# =============================================================================
# SECTOR 2: SONTRA-WICHMANNSHAUSEN (15th-c. St. Martinskirche, Crimson Fachwerk!)
# =============================================================================
def build_wichmannshausen():
    clear_scene()
    mats = make_w86_materials()
    ab = ArchBuilder()
    zone = "sec2"
    ax, az = ANCHORS["sontra_wichmannshausen_martinskirche"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["sontra_wichmannshausen_martinskirche"]
    rng = random.Random(8602)

    # Exact HVBG footprints:
    # East Choir Tower: (39902.3, 15781.1), 6.6 x 6.4 m, deg = 9.6 deg, gy=206.3, h=23.3m
    # Nave:             (39891.2, 15779.4), 16.2 x 11.8 m, deg = 9.6 deg, gy=205.4, h=24.1m
    lr_t = LocalRot(fr, 39902.3, 15781.1, 9.6)
    lr_n = LocalRot(fr, 39891.2, 15779.4, 9.6)

    y_min_t, _, y_t = lr_t.min_max_h(-3.5, 3.5, -3.5, 3.5)
    y_min_n, _, y_n = lr_n.min_max_h(-8.5, 8.5, -6.2, 6.2)
    yb = min(y_t, y_n)
    y_skirt = min(y_min_t, y_min_n) - 6.0

    # --- 1. 15th-c. Buntsandstein Nave + Crimson Stone-Fachwerk West Gable + 1580 Portal (1:1 06b photo!) ---
    nhu, nhv = 8.15, 5.75
    y_neave = yb + 7.65
    lr_n.box(ab, -nhu, nhu, -nhv, nhv, y_skirt, y_neave, M_BUNT, M_BUNT, 3.8)
    # Tall slender white multi-pane round-arched windows on West, South & North facades (1:1 photo!)
    for pv in (-2.9, 2.9):
        _add_round_arch_win(ab, lr_n, "W", pv, yb + 3.25, yb + 6.95, 1.15, -nhu, M_WHITE, M_GLASS, 0.24, fast=False)
    for pu in (-4.8, -1.6, 1.6, 4.8):
        _add_round_arch_win(ab, lr_n, "S", pu, yb + 2.85, yb + 6.85, 1.18,  nhv, M_WHITE, M_GLASS, 0.24, fast=False)
        _add_round_arch_win(ab, lr_n, "N", pu, yb + 2.85, yb + 6.85, 1.18, -nhv, M_WHITE, M_GLASS, 0.24, fast=False)
    # Small low arched window left of West portal
    _add_round_arch_win(ab, lr_n, "W", -2.9, yb + 0.95, yb + 2.25, 0.85, -nhu, M_WHITE, M_GLASS, 0.20, fast=True)

    # Ornate 1580 Renaissance Carved Red-Sandstone West Portal (1:1 06b photo!)
    lr_n.box(ab, -nhu - 0.36, -nhu + 0.06, -0.55, 1.85, y_skirt + 2.0, yb + 2.95, M_REDSAND, M_REDSAND, 2.4)
    lr_n.box(ab, -nhu - 0.44, -nhu + 0.06, -0.75, 2.05, yb + 2.88, yb + 3.22, M_REDSAND, M_REDSAND, 2.2)
    lr_n.box(ab, -nhu - 0.32, -nhu + 0.06, -0.15, 1.45, yb + 3.18, yb + 3.95, M_REDSAND, M_REDSAND, 2.0)
    add_recessed_window(ab, lr_n, "W", 0.65, yb + 0.10, yb + 2.75, 1.35, -nhu - 0.36, M_REDSAND, M_TIMBER, M_CONC, 0.26, fast=True)

    # Bright terracotta-orange clay HALF-HIPPED (Krueppelwalm) ROOF with stone-infill lower West gable!
    h_nridge = 6.25
    _add_half_hipped_roof(ab, lr_n, nhu, nhv, y_neave, h_nridge, M_RCLAY, M_QUARRY, hip_h=0.42, hip_in=2.4, overhang=0.45)

    # TRUE 3D CRIMSON-RED TIMBER FACHWERK across the trapezoidal West stone gable + 4 white square attic windows!
    wg = -nhu - 0.06
    y_hip = y_neave + h_nridge * (1.0 - 0.42)
    hv_hip = nhv * 0.42
    # Horizontal crimson timber sill, mid-rail & top collar beam
    ab.add_beam(lr_n.pt(wg, -nhv + 0.05, y_neave + 0.08), lr_n.pt(wg, nhv - 0.05, y_neave + 0.08), 0.20, 0.18, M_REDBEAM)
    ab.add_beam(lr_n.pt(wg, -nhv * 0.72, y_neave + 1.85), lr_n.pt(wg, nhv * 0.72, y_neave + 1.85), 0.18, 0.16, M_REDBEAM)
    ab.add_beam(lr_n.pt(wg, -hv_hip, y_hip - 0.08), lr_n.pt(wg, hv_hip, y_hip - 0.08), 0.20, 0.18, M_REDBEAM)
    # Raking crimson edge timbers + vertical posts & diagonal A-frame braces (exact 1:1 06b photo!)
    ab.add_beam(lr_n.pt(wg, -nhv, y_neave), lr_n.pt(wg, -hv_hip, y_hip), 0.20, 0.18, M_REDBEAM)
    ab.add_beam(lr_n.pt(wg,  nhv, y_neave), lr_n.pt(wg,  hv_hip, y_hip), 0.20, 0.18, M_REDBEAM)
    for vp in (-2.6, 0.0, 2.6):
        ab.add_beam(lr_n.pt(wg, vp, y_neave + 0.05), lr_n.pt(wg, vp, y_hip - 0.08), 0.18, 0.16, M_REDBEAM)
    ab.add_beam(lr_n.pt(wg, -4.4, y_neave + 0.08), lr_n.pt(wg, -2.6, y_neave + 1.85), 0.17, 0.15, M_REDBEAM)
    ab.add_beam(lr_n.pt(wg,  4.4, y_neave + 0.08), lr_n.pt(wg,  2.6, y_neave + 1.85), 0.17, 0.15, M_REDBEAM)
    ab.add_beam(lr_n.pt(wg, -1.3, y_neave + 0.08), lr_n.pt(wg,  0.0, y_neave + 1.85), 0.17, 0.15, M_REDBEAM)
    ab.add_beam(lr_n.pt(wg,  1.3, y_neave + 0.08), lr_n.pt(wg,  0.0, y_neave + 1.85), 0.17, 0.15, M_REDBEAM)
    # 4 crisp white square attic windows in West Fachwerk gable (1:1 06b photo!)
    add_recessed_window(ab, lr_n, "W", -1.9, y_neave + 0.45, y_neave + 1.55, 1.05, -nhu, M_WHITE, M_GLASS, M_WHITE, 0.15, fast=False)
    add_recessed_window(ab, lr_n, "W",  1.9, y_neave + 0.45, y_neave + 1.55, 1.05, -nhu, M_WHITE, M_GLASS, M_WHITE, 0.15, fast=False)
    add_recessed_window(ab, lr_n, "W", -0.68, y_neave + 2.05, y_neave + 3.05, 1.02, -nhu, M_WHITE, M_GLASS, M_WHITE, 0.15, fast=False)
    add_recessed_window(ab, lr_n, "W",  0.68, y_neave + 2.05, y_neave + 3.05, 1.02, -nhu, M_WHITE, M_GLASS, M_WHITE, 0.15, fast=False)

    # --- 2. ICONIC Two-Tier Crimson-Red-on-White Fachwerk Belfry East Choir Tower + Clay Roof (1:1 06b photo!) ---
    thu, thv = 3.25, 3.25
    y_tstone = yb + 12.6
    y_tfw1 = yb + 16.4
    y_tfw2 = yb + 18.6
    # Red-sandstone rubble stone lower fortified choir tower
    lr_t.box(ab, -thu, thu, -thv, thv, y_skirt, y_tstone, M_BUNT, M_BUNT, 3.8)
    for su, u_e in ((-1, -thu), (1, thu)):
        for sv, v_e in ((-1, -thv), (1, thv)):
            _add_quoin_column(ab, lr_t, u_e, v_e, su, sv, yb + 0.5, y_tstone - 0.1, M_REDSAND, 0.72)
    # Overhanging Tier 1 & Tier 2 bright crimson-red-on-white Fachwerk belfry (1:1 photo!)
    fwu, fwv = thu + 0.34, thv + 0.34
    lr_t.box(ab, -fwu, fwu, -fwv, fwv, y_tstone - 0.08, y_tfw1, M_FW_RED, M_FW_RED, 3.4)
    # Projecting timber sill & cornice belt in crimson red
    lr_t.box(ab, -fwu - 0.10, fwu + 0.10, -fwv - 0.10, fwv + 0.10, y_tstone - 0.22, y_tstone + 0.08, M_REDBEAM, M_REDBEAM, 2.5)
    lr_t.box(ab, -fwu - 0.10, fwu + 0.10, -fwv - 0.10, fwv + 0.10, y_tfw1 - 0.18, y_tfw1 + 0.08, M_REDBEAM, M_REDBEAM, 2.5)
    # Dark slatted belfry louvers centered in each crimson Fachwerk tower wall
    for face, wc in (("W", -fwu), ("E", fwu), ("S", fwv), ("N", -fwv)):
        add_recessed_window(ab, lr_t, face, 0.0, y_tstone + 1.05, y_tfw1 - 0.75, 1.25, wc, M_REDBEAM, M_DARK, M_REDBEAM, 0.16, fast=True)
    # Steep terracotta-orange clay HALF-HIPPED / PYRAMIDAL tower roof (with upper crimson Fachwerk attic gable, 1:1 photo!)
    _add_half_hipped_roof(ab, lr_t, fwu, fwv, y_tfw1, 6.25, M_RCLAY, M_FW_RED, hip_h=0.58, hip_in=2.1, overhang=0.40)
    _add_spire_cross(ab, lr_t.pt(0.0, 0.0, y_tfw1 + 6.20), h_rod=2.15, m_rod=M_GOLD, weathercock=True)

    # Heritage board on SW corner by West portal
    _add_heritage_board(ab, fr, 39878.5, 15789.5, 24.0, "wichmannshausen", zone)

    # --- 3. Surrounding Wichmannshausen B 27 Village Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - 39895.0, o["cz"] - 15780.0) < 18.5:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.0)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w86_glb(ab, mats, "SontraWichmannshausenMartinskirche", "sontra_wichmannshausen_martinskirche")


# =============================================================================
# SECTOR 3: LIEBENAU-NIEDERMEISER (36.8m Ev. Kirche Niedermeiser, White + Spire!)
# =============================================================================
def build_niedermeiser():
    clear_scene()
    mats = make_w86_materials()
    ab = ArchBuilder()
    zone = "sec3"
    ax, az = ANCHORS["liebenau_niedermeiser_kirche"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["liebenau_niedermeiser_kirche"]
    rng = random.Random(8603)

    # Exact HVBG footprints:
    # Massive 36.8m West Tower: (-6742.2, -22931.9), 7.2 x 8.0 m, deg = -30.6 deg, gy=178.3m, h=36.3m
    # White Baroque Hall Nave:  (-6730.2, -22938.8), 20.9 x 11.6 m, deg = -30.6 deg, gy=177.8m, h=36.8m
    lr_t = LocalRot(fr, -6742.2, -22931.9, -30.6)
    lr_n = LocalRot(fr, -6730.2, -22938.8, -30.6)

    y_min_t, _, y_t = lr_t.min_max_h(-4.0, 4.0, -4.2, 4.2)
    y_min_n, _, y_n = lr_n.min_max_h(-10.5, 10.5, -6.0, 6.0)
    yb = min(y_t, y_n)
    y_skirt = min(y_min_t, y_min_n) - 6.5

    # --- 1. Towering 36.8m White-Plastered West Tower with Red Quoins & Slate Belfry (1:1 07b photo!) ---
    thu, thv = 3.65, 3.95
    y_twhite = yb + 15.8
    y_tslate = yb + 19.6
    lr_t.box(ab, -thu - 0.14, thu + 0.14, -thv - 0.14, thv + 0.14, y_skirt, yb + 1.25, M_REDSAND, M_REDSAND, 3.4)
    lr_t.box(ab, -thu, thu, -thv, thv, yb + 1.20, y_twhite, M_WHITE, M_WHITE, 4.0)
    # Bold red-sandstone alternating corner quoins (1:1 signature of 07b_wiki_niedermeiser.jpg!)
    for su, u_e in ((-1, -thu), (1, thu)):
        for sv, v_e in ((-1, -thv), (1, thv)):
            _add_quoin_column(ab, lr_t, u_e, v_e, su, sv, yb + 1.2, y_twhite - 0.1, M_REDSAND, 0.72)
    # Recessed West portal & arched upper window below slate overhang (1:1 photo!)
    _add_round_arch_win(ab, lr_t, "W", 0.0, yb + 0.2, yb + 3.6, 1.85, -thu, M_REDSAND, M_TIMBER, 0.30)
    _add_round_arch_win(ab, lr_t, "S", 0.0, yb + 13.0, yb + 15.2, 1.15,  thv, M_REDSAND, M_GLASS, 0.24)
    _add_round_arch_win(ab, lr_t, "N", 0.0, yb + 13.0, yb + 15.2, 1.15, -thv, M_REDSAND, M_GLASS, 0.24)

    # Overhanging dark-slate upper belfry box with CRISP WHITE-FRAMED SQUARE CLOCK DIALS (1:1 07b photo!)
    swu, swv = thu + 0.30, thv + 0.30
    lr_t.box(ab, -swu, swu, -swv, swv, y_twhite - 0.06, y_tslate, M_RSLATE, M_RSLATE, 3.2)
    for face, wc in (("S", swv), ("N", -swv), ("W", -swu)):
        add_recessed_window(ab, lr_t, face, 0.0, y_twhite + 2.35, y_tslate - 0.30, 0.88, wc, M_DARK, M_DARK, M_DARK, 0.14, fast=True)
    add_sign_plate(ab, lr_t.pt(0.0,  swv + 0.06, y_twhite + 1.45),  lr_t.ev, lr_t.ez, 1.52, 1.52, "clock_white", M_ATLAS, M_DARK, 0.06)
    add_sign_plate(ab, lr_t.pt(0.0, -swv - 0.06, y_twhite + 1.45), -lr_t.ev, lr_t.ez, 1.52, 1.52, "clock_white", M_ATLAS, M_DARK, 0.06)
    add_sign_plate(ab, lr_t.pt(-swu - 0.06, 0.0, y_twhite + 1.45), -lr_t.eu, lr_t.ez, 1.52, 1.52, "clock_white", M_ATLAS, M_DARK, 0.06)

    # SOARING CONCAVE OCTAGONAL DARK-SLATE NEEDLE SPIRE rising to ~36.8m (1:1 07b photo!)
    add_hipped_roof(ab, lr_t, swu + 0.16, swv + 0.16, y_tslate - 0.08, 2.85, M_RSLATE, hip_in=1.45, overhang=0.32)
    sp_base = lr_t.pt(0.0, 0.0, y_tslate + 1.45)
    ab.add_lathe(sp_base, [
        (3.15, 0.00), (2.45, 1.55), (1.85, 4.10), (1.32, 7.20),
        (0.82, 10.60), (0.36, 13.45), (0.06, 15.20),
    ], 8, M_RSLATE, 3.4, smooth=False, phase=math.pi / 8.0)
    _add_spire_cross(ab, sp_base + Vector((0, 0, 15.15)), h_rod=2.45, m_rod=M_GOLD, weathercock=True)

    # --- 2. Crisp White-Plastered Baroque Hall Nave with Red-Sandstone Quoins & Hipped Roof (1:1 07b photo!) ---
    nhu, nhv = 10.25, 5.75
    y_neave = yb + 7.95
    lr_n.box(ab, -nhu - 0.14, nhu + 0.14, -nhv - 0.14, nhv + 0.14, y_skirt, yb + 1.15, M_REDSAND, M_REDSAND, 3.6)
    lr_n.box(ab, -nhu, nhu, -nhv, nhv, yb + 1.10, y_neave, M_WHITE, M_WHITE, 4.0)
    # Red-sandstone corner quoins on East corners
    for sv, v_e in ((-1, -nhv), (1, nhv)):
        _add_quoin_column(ab, lr_n, nhu, v_e, 1, sv, yb + 1.1, y_neave - 0.1, M_REDSAND, 0.68)
    # 4 bays of tall round-arched windows on S & N (with side portal under center bay) + 2 tall arched East windows (1:1 photo!)
    for pu in (-6.4, -2.4, 1.6, 5.8):
        if abs(pu - (-2.4)) < 0.5:
            add_recessed_window(ab, lr_n, "S", pu, yb + 0.2, yb + 3.0, 1.35, nhv, M_REDSAND, M_TIMBER, M_REDSAND, 0.28, fast=True)
            _add_round_arch_win(ab, lr_n, "S", pu, yb + 4.1, yb + 6.8, 1.15, nhv, M_REDSAND, M_GLASS, 0.24, fast=False)
        else:
            _add_round_arch_win(ab, lr_n, "S", pu, yb + 2.1, yb + 6.8, 1.32, nhv, M_REDSAND, M_GLASS, 0.24, fast=False)
        _add_round_arch_win(ab, lr_n, "N", pu, yb + 2.1, yb + 6.8, 1.32, -nhv, M_REDSAND, M_GLASS, 0.24, fast=False)
    for pv in (-2.4, 2.4):
        _add_round_arch_win(ab, lr_n, "E", pv, yb + 2.2, yb + 6.8, 1.38, nhu, M_REDSAND, M_GLASS, 0.24, fast=False)

    # Warm red-brown hipped roof (Walmdach, 1:1 07b photo!)
    add_hipped_roof(ab, lr_n, nhu, nhv, y_neave, 5.45, M_RBROWN, hip_in=3.8, overhang=0.45)

    # Heritage board on SE churchyard approach (clear of stock retaining wall!)
    _add_heritage_board(ab, fr, -6718.5, -22931.5, -35.0, "niedermeiser", zone)

    # --- 3. Surrounding Niedermeiser Diemel Village Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - (-6735.0), o["cz"] - (-22936.0)) < 21.0:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.0)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w86_glb(ab, mats, "LiebenauNiedermeiserKirche", "liebenau_niedermeiser_kirche")


# =============================================================================
# SECTOR 4: VOLKMARSEN-KUELTE (12th-c. Ev. Kirche Kuelte, 32.1m Transverse Tower!)
# =============================================================================
def build_kuelte():
    clear_scene()
    mats = make_w86_materials()
    ab = ArchBuilder()
    zone = "sec4"
    ax, az = ANCHORS["volkmarsen_kuelte_kirche"]
    fr = LocalFrame(ax, az, zone)
    mask = MASKS["volkmarsen_kuelte_kirche"]
    rng = random.Random(8604)

    # Exact HVBG footprints:
    # Massive 32.1m Transverse West Tower: (-22811.1, -16532.1), 4.7 (E-W) x 7.6 (N-S) m, deg = -6.4 deg, gy=196.9m, h=32.1m
    # Long 12th-c. Romanesque Stone Nave:  (-22794.3, -16533.3), 23.9 x 10.3 m, deg = -6.4 deg, gy=195.8m, h=24.9m
    lr_t = LocalRot(fr, -22811.1, -16532.1, -6.4)
    lr_n = LocalRot(fr, -22794.3, -16533.3, -6.4)

    y_min_t, _, y_t = lr_t.min_max_h(-3.0, 3.0, -4.4, 4.4)
    y_min_n, _, y_n = lr_n.min_max_h(-12.5, 12.5, -5.5, 5.5)
    yb = min(y_t, y_n)
    y_skirt = min(y_min_t, y_min_n) - 6.5

    # --- 1. Massive 12th-c. Pale-Ochre Romanesque Stone Nave (23.9 x 10.3 m, 1:1 08_wiki_kuelte.jpg!) ---
    nhu, nhv = 11.95, 5.25
    y_neave = yb + 8.65
    # Heavy cut-stone churchyard retaining terrace wall directly under the south nave (1:1 photo!)
    lr_n.box(ab, -nhu - 4.5, nhu + 2.5, nhv + 0.8, nhv + 2.2, y_skirt, yb + 1.85, M_OCHRE, M_CONC, 3.4)
    lr_n.box(ab, -nhu, nhu, -nhv, nhv, y_skirt, y_neave, M_OCHRE, M_OCHRE, 4.0)

    # 3 tall round-arched Romanesque white-mullioned windows alternating with blind recessed stone arches (1:1 08 photo!)
    for pu in (-7.2, 0.0, 7.2):
        _add_round_arch_win(ab, lr_n, "S", pu, yb + 4.45, yb + 7.65, 1.32,  nhv, M_WHITE, M_GLASS, 0.26, fast=False)
        _add_round_arch_win(ab, lr_n, "N", pu, yb + 4.45, yb + 7.65, 1.32, -nhv, M_WHITE, M_GLASS, 0.26, fast=False)
    for pu_b in (-3.6, 3.6):
        _add_round_arch_win(ab, lr_n, "S", pu_b, yb + 4.45, yb + 7.65, 1.25,  nhv, M_OCHRE, M_QUARRY, 0.18, fast=True)
        _add_round_arch_win(ab, lr_n, "N", pu_b, yb + 4.45, yb + 7.65, 1.25, -nhv, M_OCHRE, M_QUARRY, 0.18, fast=True)
    # Small lower square ground windows
    for pu_s in (-5.5, 0.8):
        add_recessed_window(ab, lr_n, "S", pu_s, yb + 2.15, yb + 3.25, 0.92, nhv, M_WHITE, M_GLASS, M_OCHRE, 0.18, fast=False)
    # East choir window
    _add_round_arch_win(ab, lr_n, "E", 0.0, yb + 3.6, yb + 7.2, 1.55, nhu, M_WHITE, M_GLASS, 0.26, fast=False)

    # Steep DARK-SLATE gabled nave roof with EXPOSED DARK-TIMBER FACHWERK EAST GABLE (1:1 08_wiki_kuelte.jpg!)
    add_gabled_roof(ab, lr_n, nhu, nhv, y_neave, 6.25, M_RSLATE, M_FW_DARK, overhang=0.42)
    # Tiny dark-slate ridge chimney cap near center-east of nave ridge (exact detail in photo!)
    lr_n.box(ab, 3.8, 4.5, -0.35, 0.35, y_neave + 5.8, y_neave + 6.9, M_RSLATE, M_DARK, 2.0)

    # --- 2. ONE-OF-A-KIND 32.1m TRANSVERSE SLATE-SADDLE WEST TOWER + DACHREITER SPIRE (1:1 08 photo!) ---
    # Transverse stone lower shaft (narrower E-W = 5.4m, wider N-S = 8.4m!)
    thu, thv = 2.75, 4.25
    y_tstone = yb + 12.6
    y_tslate_eave = yb + 15.8
    lr_t.box(ab, -thu, thu, -thv, thv, y_skirt, y_tstone, M_QUARRY, M_QUARRY, 3.8)
    for su, u_e in ((-1, -thu), (1, thu)):
        for sv, v_e in ((-1, -thv), (1, thv)):
            _add_quoin_column(ab, lr_t, u_e, v_e, su, sv, yb + 0.5, y_tstone - 0.1, M_OCHRE, 0.72)
    _add_round_arch_win(ab, lr_t, "W", 0.0, yb + 0.2, yb + 3.4, 1.75, -thu, M_OCHRE, M_TIMBER, 0.30)

    # Overhanging dark-slate upper chamber + STEEP TRANSVERSE DARK-SLATE SADDLE ROOF (ridge runs N-S!)
    swu, swv = thu + 0.35, thv + 0.35
    lr_t.box(ab, -swu, swu, -swv, swv, y_tstone - 0.08, y_tslate_eave, M_RSLATE, M_RSLATE, 3.2)
    # Small attic windows in overhanging slate chamber
    add_recessed_window(ab, lr_t, "S", -0.8, y_tstone + 1.2, y_tstone + 2.1, 0.65, swv, M_DARK, M_DARK, M_DARK, 0.14, fast=True)
    add_recessed_window(ab, lr_t, "S",  0.8, y_tstone + 1.2, y_tstone + 2.1, 0.65, swv, M_DARK, M_DARK, M_DARK, 0.14, fast=True)
    # Transverse dark-slate saddle roof (rotated 90 deg so ridge runs N-S across the wide 8.4m axis, 1:1 08 photo!)
    lr_t90 = LocalRot(fr, -22811.1, -16532.1, -6.4 + 90.0)
    h_tsad = 4.65
    add_gabled_roof(ab, lr_t90, swv + 0.05, swu + 0.05, y_tslate_eave, h_tsad, M_RSLATE, M_RSLATE, overhang=0.30)

    # ICONIC SQUARE DARK-SLATE DACHREITER BELFRY rising off the South-Center ridge of the transverse saddle roof!
    # Centered slightly South (v = +1.4m along N-S ridge, exactly as in 08_wiki_kuelte.jpg!)
    vc_dr = 1.45
    dw = 1.85
    y_dr0 = y_tslate_eave + 1.85
    y_dr1 = y_tslate_eave + 6.65
    lr_t.box(ab, -dw, dw, vc_dr - dw, vc_dr + dw, y_dr0, y_dr1, M_RSLATE, M_RSLATE, 2.8)
    for face, wc in (("S", vc_dr + dw), ("N", vc_dr - dw), ("E", dw), ("W", -dw)):
        pos_c = 0.0 if face in ("S", "N") else vc_dr
        add_recessed_window(ab, lr_t, face, pos_c, y_dr1 - 2.35, y_dr1 - 0.85, 0.92, wc, M_DARK, M_DARK, M_DARK, 0.14, fast=True)
    # Flared skirt + SOARING CONCAVE OCTAGONAL DARK-SLATE NEEDLE SPIRE reaching ~32.1m + weathercock!
    add_hipped_roof(ab, lr_t, dw + 0.15, dw + 0.15, y_dr1 - 0.08, 1.85, M_RSLATE, hip_in=0.95, overhang=0.25, uc=0.0, vc=vc_dr)
    sp_base = lr_t.pt(0.0, vc_dr, y_dr1 + 0.95)
    ab.add_lathe(sp_base, [
        (1.92, 0.00), (1.45, 1.25), (1.02, 3.20), (0.64, 5.60),
        (0.28, 7.65), (0.05, 8.95),
    ], 8, M_RSLATE, 3.0, smooth=False, phase=math.pi / 8.0)
    _add_spire_cross(ab, sp_base + Vector((0, 0, 8.90)), h_rod=2.45, m_rod=M_GOLD, weathercock=True)

    # Heritage board on SE street corner
    _add_heritage_board(ab, fr, -22784.0, -16521.5, -20.0, "kuelte", zone)

    # --- 3. Surrounding Kuelte Volkmarsen Village Houses (HVBG OBBs, <= 38) ---
    cands = []
    for o in ALL_OBBS[zone]:
        if not _in_mask(o["cx"], o["cz"], mask):
            continue
        if math.hypot(o["cx"] - (-22798.0), o["cz"] - (-16533.0)) < 22.0:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.0)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w86_glb(ab, mats, "VolkmarsenKuelteKirche", "volkmarsen_kuelte_kirche")


if __name__ == "__main__":
    build_meineringhausen()
    build_wichmannshausen()
    build_niedermeiser()
    build_kuelte()
    print("[WAVE86] All 4 GLBs exported cleanly.")
