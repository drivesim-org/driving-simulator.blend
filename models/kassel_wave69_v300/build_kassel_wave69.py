#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 69 Hero Architectural Builder -- Upper Eder, Upper Weser, Knuell & Richelsdorfer Gebirge:
  1. ronshausen_kirche_fachwerk.glb
       - 1:1 Ev. Kirche Ronshausen (1240 Buntsandstein East Chorturm with bifora openings & Baroque slate hood,
         bright orange-red clay nave roof with 2 gabled slate dormers, dark-slate west gable) + 38 Fachwerk houses!
  2. oberweser_oedelsheim_weser.glb
       - 1:1 1826-30 Martinskirche Oedelsheim (Daniel Engelhard Neoclassical fieldstone hall with tall arched white windows,
         semicircular slate-roofed East apse, transverse rectangular slate West Tower with triple louvers & low clay roof) + 38 houses!
  3. hatzfeld_eder_altstadt_burg.glb
       - 1:1 14th-c. Ev. Stadtkirche Hatzfeld (dark-slate shingled Gothic Fachwerkkirche with crimson horizontal beams & trims,
         white red-cornered clock dial & soaring octagonal dark-slate Knickhelm needle spire!)
       - 1:1 1213 Burgruine Hatzfeld (431.7 m summit: semi-circular clay-capped bastion, stone ruin Palas, pitched shelter wing,
         Brunnenhaus well roof, ring walls & flagpole + clearStruct!) + 36 Eder slate/Fachwerk houses!
  4. ludwigsau_tann_rohrbach.glb
       - 1:1 Ev. Fachwerkkirche Tann (pure-white plaster + bold Ochsenblutrot burgundy timber beams, Mansard dark-brown clay roof,
         two-stage square-to-octagonal dark-slate Baroque Dachreiter!) + 38 Knuell-Fulda Fachwerk houses!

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

from wave69_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_CREAM, M_WHITE, M_OCHRE, M_QUARRY, M_BUNT, M_REDSAND,
    M_FW_DARK, M_FW_BURG, M_RSLATE, M_RCLAY, M_RBROWN,
    M_GLASS, M_DARK, M_TIMBER, M_CRIMSON, M_GOLD, M_CONC, M_ATLAS,
    clear_scene, make_w69_materials, ArchBuilder, LocalFrame, LocalRot,
    terrain_h, add_recessed_window, add_sign_plate, add_gabled_roof, add_hipped_roof,
    add_mansard_roof, add_village_house, export_w69_glb,
)

with open(OBBS_JSON, "r") as _of:
    ALL_OBBS = json.load(_of)


def dedup_obbs(obbs, min_dist=6.6):
    out = []
    for o in sorted(obbs, key=lambda x: -x["area"]):
        if all(math.hypot(o["cx"] - p["cx"], o["cz"] - p["cz"]) >= min_dist for p in out):
            out.append(o)
    return out


def in_any_mask(cx, cz, masks, pad=4.0):
    if isinstance(masks, dict):
        masks = [masks]
    return any(m["minX"] + pad <= cx <= m["maxX"] - pad and m["minZ"] + pad <= cz <= m["maxZ"] - pad for m in masks)


def add_dormer(ab, lr, uc, vc_sign, y_base, w, h, d, m_cheek, m_roof, m_frame):
    """3D gabled slate roof dormer (Gaube) protruding cleanly from pitched clay roof (1:1 Ronshausen!)."""
    hw = w * 0.5
    v_in = vc_sign * (abs(vc_sign) * 1.4)
    v_out = vc_sign * (abs(vc_sign) * 1.4 + d)
    # Wait: pass explicit v_face instead of signing tricks
    pass


def add_roof_dormer(ab, lr, uc, v_in, v_out, y0, w, h, m_cheek, m_roof, m_frame):
    hw = w * 0.5
    v0, v1 = min(v_in, v_out), max(v_in, v_out)
    lr.box(ab, uc - hw, uc + hw, v0, v1, y0, y0 + h, m_cheek, m_roof, 2.5)
    # Small gable roof over dormer
    p_l = lr.pt(uc - hw - 0.16, v_out, y0 + h - 0.05)
    p_r = lr.pt(uc + hw + 0.16, v_out, y0 + h - 0.05)
    p_t = lr.pt(uc, v_out, y0 + h + 0.85)
    b_l = lr.pt(uc - hw - 0.16, v_in, y0 + h - 0.05)
    b_r = lr.pt(uc + hw + 0.16, v_in, y0 + h - 0.05)
    b_t = lr.pt(uc, v_in, y0 + h + 0.85)
    ab.add_quad(p_l, b_l, b_t, p_t, [(0, 0), (1, 0), (1, 1), (0, 1)], m_roof)
    ab.add_quad(b_r, p_r, p_t, b_t, [(0, 0), (1, 0), (1, 1), (0, 1)], m_roof)
    face = "S" if v_out > v_in else "N"
    if face == "S":
        ab.add_tri(p_l, p_r, p_t, [(0, 0), (1, 0), (0.5, 1)], m_cheek)
    else:
        ab.add_tri(p_r, p_l, p_t, [(0, 0), (1, 0), (0.5, 1)], m_cheek)
    add_recessed_window(ab, lr, face, uc, y0 + 0.18, y0 + h - 0.12, w * 0.68, v_out, m_frame, M_GLASS, m_frame, 0.14, fast=False)


# =============================================================================
# 1. RONSHAUSEN -- 1:1 1240 WEHRKIRCHE & BAUERNBAROCK (05_wiki_ronshausen.jpg)
# =============================================================================
def build_ronshausen():
    stem = "ronshausen_kirche_fachwerk"
    clear_scene()
    mats = make_w69_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "ronshausen")
    mk = MASKS[stem]
    rng = random.Random(6901)

    # Exact HVBG: Nave (32375.7, 33516.6, 13.6x9.1, h=15.2), East Chorturm (32387.3, 33516.2, 9.7x9.0, h=23.3), deg=-2.1
    lr = LocalRot(fr, 32380.0, 33516.4, -2.1)
    y_min, _, y_avg = lr.min_max_h(-13.0, 14.0, -6.0, 6.0)
    yb = max(y_avg, terrain_h(32387.3, 33516.2, "ronshausen") - 0.25)

    # Compact 1430/1714 Buntsandstein Rubble Nave (u=-11.2..+2.8, v=-4.6..+4.6) + bright orange-red clay roof + slate West gable!
    lr.box(ab, -11.2, 2.8, -4.6, 4.6, y_min - 7.5, yb + 6.8, M_BUNT, M_RCLAY, 3.8)
    for cu in (-11.26,):
        for cv in (-4.66, 4.66):
            lr.box(ab, cu - 0.28, cu + 0.28, cv - 0.28, cv + 0.28, yb, yb + 6.8, M_REDSAND, M_REDSAND, 2.5)
    add_gabled_roof(ab, lr, 7.0, 4.6, yb + 6.8, 6.4, M_RCLAY, M_RSLATE, 0.45, uc=-4.2, vc=0.0)
    # Two iconic gabled dark-slate dormers with white 9-pane windows (1:1 from 05_wiki_ronshausen.jpg!)
    for du in (-7.2, -2.0):
        add_roof_dormer(ab, lr, du, 1.4, 3.8, yb + 8.1, 1.85, 1.65, M_RSLATE, M_RSLATE, M_WHITE)
        add_roof_dormer(ab, lr, du, -1.4, -3.8, yb + 8.1, 1.85, 1.65, M_RSLATE, M_RSLATE, M_WHITE)
    # Tall leaded nave windows with pale sandstone surrounds
    for wu in (-8.4, -4.4, -0.4):
        add_recessed_window(ab, lr, "S", wu, yb + 1.5, yb + 5.6, 1.45, 4.6, M_CONC, M_GLASS, M_CONC, 0.26, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 1.5, yb + 5.6, 1.45, -4.6, M_CONC, M_GLASS, M_CONC, 0.26, fast=True)
    add_recessed_window(ab, lr, "W", 0.0, yb + 0.3, yb + 3.4, 1.85, -11.2, M_REDSAND, M_TIMBER, M_REDSAND, 0.30, fast=False)
    add_sign_plate(ab, lr.pt(-11.28, 0.0, yb + 4.9), -lr.eu, lr.ez, 4.8, 1.65, "ronshausen", M_ATLAS, M_DARK)

    # MASSIVE 1240 ROMANESQUE SQUARE EAST CHORTURM (u=+2.8..+12.2, v=-4.6..+4.6, h=24.2 m — 1:1 photo!)
    tu = 7.5
    lr.box(ab, 2.8, 12.2, -4.6, 4.6, y_min - 7.5, yb + 15.8, M_BUNT, M_RSLATE, 3.8)
    for cu in (2.74, 12.26):
        for cv in (-4.66, 4.66):
            lr.box(ab, cu - 0.32, cu + 0.32, cv - 0.32, cv + 0.32, yb, yb + 15.8, M_REDSAND, M_REDSAND, 2.6)
    # Romanesque paired bifora twin sound windows on tower flank + semicircular East apse
    add_recessed_window(ab, lr, "S", tu - 0.55, yb + 11.4, yb + 13.8, 0.72, 4.6, M_REDSAND, M_DARK, M_REDSAND, 0.24, fast=True)
    add_recessed_window(ab, lr, "S", tu + 0.55, yb + 11.4, yb + 13.8, 0.72, 4.6, M_REDSAND, M_DARK, M_REDSAND, 0.24, fast=True)
    ab.add_textured_cyl(lr.pt(12.2, 0.0, y_min - 6.0), lr.pt(12.2, 0.0, yb + 5.8), 3.1, 3.05, 12, M_BUNT, M_RCLAY)
    ab.add_lathe(lr.pt(12.2, 0.0, yb + 5.8), [(3.2, 0.0), (1.8, 1.6), (0.05, 3.2)], 12, M_RCLAY, 2.2, smooth=False)

    # Inset square dark-slate upper belfry + gilded skeleton clocks + curved Baroque Welsche Haube hood (1:1 photo!)
    lr.box(ab, 2.5, 12.5, -4.9, 4.9, yb + 15.6, yb + 16.0, M_RSLATE, M_RSLATE, 3.0)
    lr.box(ab, tu - 3.3, tu + 3.3, -3.3, 3.3, yb + 15.9, yb + 19.6, M_RSLATE, M_RSLATE, 3.0)
    lr.box(ab, tu - 3.55, tu + 3.55, -3.55, 3.55, yb + 19.5, yb + 19.85, M_RSLATE, M_RSLATE, 2.8)
    for nv in (lr.ev, -lr.ev, lr.eu, -lr.eu):
        add_sign_plate(ab, lr.pt(tu, 0.0, yb + 17.8) + nv * 3.36, nv, lr.ez, 2.0, 2.0, "clock_dark", M_ATLAS, M_DARK, thick=0.05)
    # 4-sided curved Baroque slate bell hood + golden finial
    ab.add_lathe(lr.pt(tu, 0.0, yb + 19.85),
                 [(4.85, 0.0), (4.45, 0.8), (3.45, 1.8), (1.65, 2.9), (0.35, 3.8), (0.05, 4.4)],
                 4, M_RSLATE, 2.4, smooth=False, phase=math.pi / 4.0)
    ab.add_textured_cyl(lr.pt(tu, 0.0, yb + 24.1), lr.pt(tu, 0.0, yb + 26.6), 0.07, 0.03, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr.pt(tu, -0.55, yb + 25.8), lr.pt(tu, 0.55, yb + 25.8), 0.07, 0.09, M_GOLD)

    # Surrounding Richelsdorfer Gebirge Fachwerk village
    cands = []
    for o in ALL_OBBS["ronshausen"]:
        if not in_any_mask(o["cx"], o["cz"], mk, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-13.5 - br < cu < 16.5 + br) and (-7.0 - br < cv < 7.0 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:38]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="fachwerk", max_floors=3, skirt=7.5)

    print(f"[BUILD] {stem}: 1:1 1240 Buntsandstein Wehrkirche Ronshausen + dormers + {len(cands)} Fachwerk houses")
    return export_w69_glb(ab, mats, "RonshausenKircheFachwerk", stem, jpeg_q=76)


# =============================================================================
# 2. WESERTAL-OEDELSHEIM -- 1:1 1826-30 MARTINSKIRCHE (06_wiki_oedelsheim.jpg)
# =============================================================================
def build_oedelsheim():
    stem = "oberweser_oedelsheim_weser"
    clear_scene()
    mats = make_w69_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "oedelsheim")
    mk = MASKS[stem]
    rng = random.Random(6902)

    # Exact HVBG: Martinskirche (13187.9, -37667.0, 22.1x16.6, deg=10.0, gy=114.0, h=22.2) + East Apse (13200.4, -37664.8)
    lr = LocalRot(fr, 13187.9, -37667.0, 10.0)
    y_min, _, y_avg = lr.min_max_h(-12.5, 16.0, -9.0, 9.0)
    yb = max(y_avg, terrain_h(13187.9, -37667.0, "oedelsheim") - 0.25)

    # 1826-30 Daniel Engelhard Neoclassical Fieldstone Hall (u=-11.2..+11.2, v=-7.8..+7.8) + dressed pale sandstone corner quoins!
    lr.box(ab, -11.2, 11.2, -7.8, 7.8, y_min - 7.0, yb + 7.4, M_BUNT, M_RBROWN, 4.0)
    for cu in (-11.26, 11.26):
        for cv in (-7.86, 7.86):
            lr.box(ab, cu - 0.36, cu + 0.36, cv - 0.36, cv + 0.36, yb, yb + 7.4, M_CONC, M_CONC, 2.6)
    add_gabled_roof(ab, lr, 11.2, 7.8, yb + 7.4, 6.2, M_RBROWN, M_BUNT, 0.48)
    # 4 tall white multi-pane Neoclassical windows on each flank (1:1 from 06_wiki_oedelsheim.jpg!)
    for wu in (-7.8, -2.6, 2.6, 7.8):
        add_recessed_window(ab, lr, "S", wu, yb + 1.5, yb + 6.0, 1.70, 7.8, M_WHITE, M_GLASS, M_CONC, 0.26, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 1.5, yb + 6.0, 1.70, -7.8, M_WHITE, M_GLASS, M_CONC, 0.26, fast=True)
    # Semicircular East Apse with conical dark-slate cap (visible left side of 06_wiki_oedelsheim.jpg!)
    ab.add_textured_cyl(lr.pt(11.2, 0.0, y_min - 6.0), lr.pt(11.2, 0.0, yb + 5.6), 3.6, 3.55, 12, M_BUNT, M_RSLATE)
    ab.add_lathe(lr.pt(11.2, 0.0, yb + 5.6), [(3.75, 0.0), (2.2, 1.4), (0.05, 2.8)], 12, M_RSLATE, 2.4, smooth=False)
    add_recessed_window(ab, lr, "E", 0.0, yb + 8.6, yb + 11.4, 1.15, 11.2, M_CONC, M_DARK, M_CONC, 0.20, fast=True)
    add_recessed_window(ab, lr, "W", 0.0, yb + 0.2, yb + 3.8, 2.2, -11.2, M_CONC, M_TIMBER, M_CONC, 0.30, fast=False)
    add_sign_plate(ab, lr.pt(-11.28, 0.0, yb + 5.2), -lr.eu, lr.ez, 5.2, 1.70, "oedelsheim", M_ATLAS, M_DARK)

    # ICONIC TRANSVERSE RECTANGULAR (QUERRECHTECKIG) WEST TOWER SET INTO ROOF (1:1 photo!)
    # Dressed pale sandstone lower shaft + dark-slate upper belfry with triple louvers, clocks & low brown-clay pyramidal roof!
    tu = -8.6
    lr.box(ab, tu - 2.3, tu + 2.3, -3.7, 3.7, yb + 7.2, yb + 16.4, M_CONC, M_RSLATE, 3.2)
    lr.box(ab, tu - 2.42, tu + 2.42, -3.82, 3.82, yb + 16.4, yb + 20.6, M_RSLATE, M_RBROWN, 3.0)
    # Triple arched dark louvers on wide West/East faces + single louver on North/South + golden clocks on all 4 sides!
    for lv in (-2.1, 0.0, 2.1):
        add_recessed_window(ab, lr, "W", lv, yb + 17.0, yb + 19.6, 1.15, tu - 2.42, M_TIMBER, M_DARK, M_TIMBER, 0.20, fast=True)
        add_recessed_window(ab, lr, "E", lv, yb + 17.0, yb + 19.6, 1.15, tu + 2.42, M_TIMBER, M_DARK, M_TIMBER, 0.20, fast=True)
    add_recessed_window(ab, lr, "S", tu, yb + 17.0, yb + 19.2, 1.40, 3.82, M_TIMBER, M_DARK, M_TIMBER, 0.20, fast=True)
    add_recessed_window(ab, lr, "N", tu, yb + 17.0, yb + 19.2, 1.40, -3.82, M_TIMBER, M_DARK, M_TIMBER, 0.20, fast=True)
    add_sign_plate(ab, lr.pt(tu - 2.48, 0.0, yb + 19.4), -lr.eu, lr.ez, 1.55, 1.55, "clock_dark", M_ATLAS, M_DARK, thick=0.05)
    add_sign_plate(ab, lr.pt(tu + 2.48, 0.0, yb + 19.4),  lr.eu, lr.ez, 1.55, 1.55, "clock_dark", M_ATLAS, M_DARK, thick=0.05)
    add_sign_plate(ab, lr.pt(tu,  3.88, yb + 19.6),  lr.ev, lr.ez, 1.50, 1.50, "clock_dark", M_ATLAS, M_DARK, thick=0.05)
    add_sign_plate(ab, lr.pt(tu, -3.88, yb + 19.6), -lr.ev, lr.ez, 1.50, 1.50, "clock_dark", M_ATLAS, M_DARK, thick=0.05)
    # Low brown-clay hipped pyramidal tower roof + ornate gilded weathervane!
    add_hipped_roof(ab, lr, 2.55, 3.95, yb + 20.6, 2.35, M_RBROWN, 1.5, 0.45, uc=tu, vc=0.0)
    ab.add_textured_cyl(lr.pt(tu, 0.0, yb + 22.8), lr.pt(tu, 0.0, yb + 25.4), 0.07, 0.03, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr.pt(tu, -0.75, yb + 24.7), lr.pt(tu, 0.75, yb + 24.7), 0.08, 0.10, M_GOLD)

    # Crisp WESERTAL - OEDELSHEIM heritage board cleanly in churchyard front
    sy = terrain_h(*lr.wxz(-14.5, 8.0), "oedelsheim")
    ab.add_textured_cyl(lr.pt(-14.5, 6.2, sy - 1.5), lr.pt(-14.5, 6.2, sy + 2.9), 0.08, 0.08, 8, M_TIMBER, M_TIMBER)
    ab.add_textured_cyl(lr.pt(-14.5, 9.8, sy - 1.5), lr.pt(-14.5, 9.8, sy + 2.9), 0.08, 0.08, 8, M_TIMBER, M_TIMBER)
    add_sign_plate(ab, lr.pt(-14.5, 8.0, sy + 2.15), lr.ev, lr.ez, 4.4, 1.55, "wesertal", M_ATLAS, M_DARK)

    # Surrounding Upper Weser Fachwerk village
    cands = []
    for o in ALL_OBBS["oedelsheim"]:
        if not in_any_mask(o["cx"], o["cz"], mk, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-16.0 - br < cu < 17.0 + br) and (-10.5 - br < cv < 12.0 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:38]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="fachwerk", max_floors=3, skirt=7.5)

    print(f"[BUILD] {stem}: 1:1 1826-30 Daniel Engelhard Martinskirche Oedelsheim + {len(cands)} Weser houses")
    return export_w69_glb(ab, mats, "OberweserOedelsheimWeser", stem, jpeg_q=76)


# =============================================================================
# 3. HATZFELD (EDER) -- 1:1 14th-c. SLATE STADTKIRCHE & 1213 BURGRUINE HATZFELD
# =============================================================================
def build_hatzfeld():
    stem = "hatzfeld_eder_altstadt_burg"
    clear_scene()
    mats = make_w69_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "hatzfeld")
    mk = MASKS[stem]
    rng = random.Random(6903)

    # --- HERO 1: 1:1 14th-c. Ev. Stadtkirche Hatzfeld (07b_wiki_hatzfeld_kirche.jpg!) ---
    # Exact HVBG: (-59646.5, 28810.0), 19.5 x 8.8 m, deg = -126.5 -> rotate so West tower faces NW/SW down Obergasse (-36.5 deg!)
    lr = LocalRot(fr, -59646.5, 28810.0, 52.0)
    y_min, _, y_avg = lr.min_max_h(-11.0, 11.0, -6.0, 6.0)
    yb = max(y_avg, terrain_h(-59646.5, 28810.0, "hatzfeld") - 0.35)

    # Dark-slate shingled Gothic timber-framed church with iconic CRIMSON-RED horizontal string rails & beam ends!
    lr.box(ab, -9.8, 9.8, -4.6, 4.6, y_min - 9.0, yb + 0.9, M_QUARRY, M_CONC, 3.6)
    lr.box(ab, -9.8, 9.8, -4.6, 4.6, yb + 0.85, yb + 6.4, M_RSLATE, M_RSLATE, 3.6)
    # Distinctive crimson-red horizontal fascia rails & beam brackets (1:1 from 07b_wiki_hatzfeld_kirche.jpg!)
    lr.box(ab, -9.98, 9.98, -4.78, 4.78, yb + 3.40, yb + 3.66, M_CRIMSON, M_CRIMSON, 2.5)
    lr.box(ab, -9.98, 9.98, -4.78, 4.78, yb + 6.20, yb + 6.48, M_CRIMSON, M_CRIMSON, 2.5)
    # Steep dark-slate half-hipped gable roof
    add_hipped_roof(ab, lr, 9.8, 4.6, yb + 6.4, 7.6, M_RSLATE, 2.2, 0.55)
    # White framed casement windows with crimson sills + red shutter + glazed entry door
    for wu in (-5.5, -1.5, 2.5, 6.2):
        add_recessed_window(ab, lr, "S", wu, yb + 1.5, yb + 3.1, 1.35, 4.6, M_WHITE, M_GLASS, M_CRIMSON, 0.20, fast=False)
        add_recessed_window(ab, lr, "S", wu, yb + 4.1, yb + 5.7, 1.35, 4.6, M_WHITE, M_GLASS, M_CRIMSON, 0.20, fast=True)
        add_recessed_window(ab, lr, "N", wu, yb + 1.5, yb + 3.1, 1.35, -4.6, M_WHITE, M_GLASS, M_CRIMSON, 0.20, fast=True)
    for wv in (-2.2, 2.2):
        add_recessed_window(ab, lr, "W", wv, yb + 1.7, yb + 2.9, 1.25, -9.8, M_WHITE, M_GLASS, M_CRIMSON, 0.20, fast=False)
    add_recessed_window(ab, lr, "W", -2.4, yb + 4.2, yb + 5.5, 1.15, -9.8, M_CRIMSON, M_CRIMSON, M_CRIMSON, 0.16, fast=True)
    add_sign_plate(ab, lr.pt(-9.88, 0.0, yb + 4.9), -lr.eu, lr.ez, 4.4, 1.45, "hatz_kirche", M_ATLAS, M_DARK)

    # ICONIC SQUARE DARK-SLATE WEST DACHTURM + WHITE RED-CORNERED CLOCK + SOARING OCTAGONAL KNICKHELM NEEDLE SPIRE (1:1 photo!)
    du = -6.2
    lr.box(ab, du - 2.45, du + 2.45, -2.45, 2.45, yb + 10.0, yb + 16.4, M_RSLATE, M_RSLATE, 3.0)
    lr.box(ab, du - 2.65, du + 2.65, -2.65, 2.65, yb + 16.25, yb + 16.55, M_CRIMSON, M_RSLATE, 2.8)
    for nv in (-lr.eu, lr.eu, lr.ev, -lr.ev):
        add_sign_plate(ab, lr.pt(du, 0.0, yb + 14.3) + nv * 2.52, nv, lr.ez, 1.85, 1.85, "clock_hatz", M_ATLAS, M_DARK, thick=0.05)
    # Soaring faceted concave octagonal dark-slate Knickhelm needle spire (yb+16.55..30.6!) + ornate gilded cross finial!
    prof = [(3.45, 0.0), (2.25, 2.2), (1.45, 5.2), (0.85, 9.2), (0.35, 12.2), (0.04, 14.2)]
    ab.add_lathe(lr.pt(du, 0.0, yb + 16.55), prof, 8, M_RSLATE, 2.6, smooth=False, phase=math.pi / 8.0)
    ab.add_textured_cyl(lr.pt(du, 0.0, yb + 30.5), lr.pt(du, 0.0, yb + 33.4), 0.06, 0.03, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr.pt(du, -0.70, yb + 32.3), lr.pt(du, 0.70, yb + 32.3), 0.08, 0.10, M_GOLD)

    # --- HERO 2: 1:1 1213 Burgruine Hatzfeld on 431.7 m Summit (-59535.0, 28735.0, 07_wiki_hatzfeld_burg.jpg!) ---
    lr_bg = LocalRot(fr, -59535.0, 28735.0, -28.0)
    by_min, by_max, by_avg = lr_bg.min_max_h(-24.0, 24.0, -14.0, 14.0)
    byb = max(by_max - 0.5, terrain_h(-59535.0, 28735.0, "hatzfeld") + 0.25)

    # Massive hilltop quarry-stone fortification terrace & ring wall (-12 m skirts!)
    lr_bg.box(ab, -22.0, 22.0, -12.0, 12.0, by_min - 12.0, byb + 0.8, M_QUARRY, M_CONC, 4.2)
    # Outer medieval Ringmauer curtain walls
    lr_bg.box(ab, -22.0, 22.0, -12.0, -10.5, byb + 0.7, byb + 4.4, M_QUARRY, M_QUARRY, 3.4)
    lr_bg.box(ab, -22.0, -20.5, -12.0, 12.0, byb + 0.7, byb + 4.2, M_QUARRY, M_QUARRY, 3.4)
    lr_bg.box(ab,  20.5,  22.0, -12.0, 12.0, byb + 0.7, byb + 4.8, M_QUARRY, M_QUARRY, 3.4)
    lr_bg.box(ab, -22.0, -4.0, 10.5, 12.0, byb + 0.7, byb + 4.0, M_QUARRY, M_QUARRY, 3.4)
    lr_bg.box(ab,   4.0, 22.0, 10.5, 12.0, byb + 0.7, byb + 4.0, M_QUARRY, M_QUARRY, 3.4)
    # Restored iconic semi-circular corner bastion tower capped with brown-clay conical roof + ruined Palas & shelter wing (1:1 photo!)
    lr_bg.box(ab, -12.0, -3.5, 3.0, 11.2, byb + 0.7, byb + 9.2, M_QUARRY, M_RSLATE, 3.4)
    ab.add_textured_cyl(lr_bg.pt(-12.5, 9.8, by_min - 8.0), lr_bg.pt(-12.5, 9.8, byb + 6.4), 3.4, 3.25, 14, M_QUARRY, M_RBROWN)
    ab.add_lathe(lr_bg.pt(-12.5, 9.8, byb + 6.4), [(3.55, 0.0), (2.2, 1.4), (0.05, 2.8)], 14, M_RBROWN, 2.2, smooth=False)
    # Adjacent long stone curtain gallery with pitched dark-brown clay roof (center of 07_wiki_hatzfeld_burg.jpg!)
    lr_bg.box(ab, -3.5, 12.5, 4.5, 10.8, byb + 0.7, byb + 4.6, M_QUARRY, M_RBROWN, 3.4)
    add_gabled_roof(ab, lr_bg, 8.0, 3.2, byb + 4.6, 2.6, M_RBROWN, M_QUARRY, 0.35, uc=4.5, vc=7.65)
    # Timber-roofed medieval Brunnenhaus cistern canopy & tall flagpole with Hessian red-white pennant!
    for cu in (4.8, 7.6):
        for cv in (-5.2, -2.4):
            ab.add_textured_cyl(lr_bg.pt(cu, cv, byb + 0.7), lr_bg.pt(cu, cv, byb + 3.1), 0.14, 0.14, 8, M_TIMBER, M_TIMBER)
    add_gabled_roof(ab, lr_bg, 1.7, 1.6, byb + 3.1, 1.6, M_RCLAY, M_TIMBER, 0.25, uc=6.2, vc=-3.8)
    ab.add_textured_cyl(lr_bg.pt(16.0, -5.0, byb + 0.7), lr_bg.pt(16.0, -5.0, byb + 13.5), 0.10, 0.06, 8, M_WHITE, M_GOLD)
    ab.add_quad(lr_bg.pt(16.0, -5.0, byb + 12.2), lr_bg.pt(18.6, -5.0, byb + 12.2),
                lr_bg.pt(18.6, -5.0, byb + 13.3), lr_bg.pt(16.0, -5.0, byb + 13.3), [(0, 0), (1, 0), (1, 1), (0, 1)], M_CRIMSON)
    ab.add_quad(lr_bg.pt(16.0, -5.0, byb + 11.2), lr_bg.pt(18.6, -5.0, byb + 11.2),
                lr_bg.pt(18.6, -5.0, byb + 12.2), lr_bg.pt(16.0, -5.0, byb + 12.2), [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE)
    add_sign_plate(ab, lr_bg.pt(-12.0, 12.15, byb + 2.5), lr_bg.ev, lr_bg.ez, 5.2, 1.65, "hatz_burg", M_ATLAS, M_DARK)

    # Surrounding Upper-Eder slate & Fachwerk Altstadt houses (Mask 1 only!)
    cands = []
    for o in ALL_OBBS["hatzfeld"]:
        if not in_any_mask(o["cx"], o["cz"], mk, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if abs(cu) < 12.0 + br and abs(cv) < 7.0 + br:
            continue
        bu, bv = lr_bg.inv_uv(o["cx"], o["cz"])
        if abs(bu) < 25.0 + br and abs(bv) < 16.0 + br:
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:36]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="eder_slate", max_floors=3, skirt=9.5)

    print(f"[BUILD] {stem}: 1:1 14th-c. Slate Stadtkirche Hatzfeld + 1213 Burgruine (431.7m) + {len(cands)} Altstadt houses")
    return export_w69_glb(ab, mats, "HatzfeldEderAltstadtBurg", stem, jpeg_q=76)


# =============================================================================
# 4. LUDWIGSAU-TANN -- 1:1 OCHSENBLUTROT FACHWERKKIRCHE (08_wiki_tann.jpg)
# =============================================================================
def build_tann():
    stem = "ludwigsau_tann_rohrbach"
    clear_scene()
    mats = make_w69_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "tann")
    mk = MASKS[stem]
    rng = random.Random(6904)

    # Exact HVBG: Ev. Fachwerkkirche Tann (21276.8, 36886.3, 13.0 x 8.8 m, deg=-9.0, gy=229.5, h=16.8 m!)
    lr = LocalRot(fr, 21276.8, 36886.3, -9.0)
    y_min, _, y_avg = lr.min_max_h(-8.0, 8.0, -5.5, 5.5)
    yb = max(y_avg, terrain_h(21276.8, 36886.3, "tann") - 0.25)

    # Rough red-sandstone rubble plinth + PURE-WHITE PLASTER WITH BOLD OCHSENBLUTROT BURGUNDY TIMBER BEAMS (1:1 photo!)
    lr.box(ab, -6.6, 6.6, -4.5, 4.5, y_min - 7.5, yb + 1.05, M_REDSAND, M_CONC, 3.4)
    lr.box(ab, -6.6, 6.6, -4.5, 4.5, yb + 1.00, yb + 6.8, M_FW_BURG, M_RBROWN, 3.5)
    # Authentic two-pitch German Mansard dark-brown clay roof (1:1 from 08_wiki_tann.jpg!)
    add_mansard_roof(ab, lr, 6.6, 4.5, yb + 6.8, 2.35, 2.45, M_RBROWN, M_FW_BURG, 0.42)
    # Two-tier crisp white 6-pane rectangular windows (3 bays per flank!) + West entrance
    for wu in (-4.0, 0.0, 4.0):
        add_recessed_window(ab, lr, "S", wu, yb + 1.5, yb + 3.2, 1.30, 4.5, M_WHITE, M_GLASS, M_WHITE, 0.18, fast=False)
        add_recessed_window(ab, lr, "S", wu, yb + 4.4, yb + 6.1, 1.30, 4.5, M_WHITE, M_GLASS, M_WHITE, 0.18, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 1.5, yb + 3.2, 1.30, -4.5, M_WHITE, M_GLASS, M_WHITE, 0.18, fast=True)
        add_recessed_window(ab, lr, "N", wu, yb + 4.4, yb + 6.1, 1.30, -4.5, M_WHITE, M_GLASS, M_WHITE, 0.18, fast=True)
    add_recessed_window(ab, lr, "W", 0.0, yb + 0.2, yb + 3.0, 1.65, -6.6, M_TIMBER, M_TIMBER, M_CONC, 0.26, fast=False)
    add_recessed_window(ab, lr, "W", 0.0, yb + 4.4, yb + 6.0, 1.25, -6.6, M_WHITE, M_GLASS, M_WHITE, 0.18, fast=True)
    add_sign_plate(ab, lr.pt(-6.68, 0.0, yb + 3.65), -lr.eu, lr.ez, 4.6, 1.15, "tann_kirche", M_ATLAS, M_DARK, thick=0.05)

    # ICONIC TWO-STAGE DARK-SLATE BAROQUE DACHREITER ON WEST RIDGE (1:1 from 08_wiki_tann.jpg!)
    du = -4.2
    # Stage 1: Square dark-slate lower belfry base with louver vents
    lr.box(ab, du - 2.0, du + 2.0, -2.0, 2.0, yb + 9.2, yb + 12.6, M_RSLATE, M_RSLATE, 2.8)
    for face, coord in [("S", 2.0), ("N", -2.0), ("W", du - 2.0), ("E", du + 2.0)]:
        pc = du if face in ("S", "N") else 0.0
        add_recessed_window(ab, lr, face, pc, yb + 10.6, yb + 12.2, 0.95, coord, M_TIMBER, M_DARK, M_TIMBER, 0.16, fast=True)
    # Curved hipped transition skirt + Stage 2 octagonal slate lantern + Baroque bell cap & finial (reaching ~18.6 m!)
    ab.add_lathe(lr.pt(du, 0.0, yb + 12.6),
                 [(2.85, 0.0), (2.25, 0.55), (1.35, 1.15), (1.32, 3.35), (1.50, 3.55), (1.10, 4.55), (0.42, 5.45), (0.04, 6.2)],
                 8, M_RSLATE, 2.2, smooth=True, phase=math.pi / 8.0)
    for nv in (lr.ev, -lr.ev, -lr.eu, lr.eu):
        add_sign_plate(ab, lr.pt(du, 0.0, yb + 14.8) + nv * 1.28, nv, lr.ez, 0.95, 0.95, "clock_dark", M_ATLAS, M_DARK, thick=0.04)
    ab.add_textured_cyl(lr.pt(du, 0.0, yb + 18.6), lr.pt(du, 0.0, yb + 20.4), 0.05, 0.03, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr.pt(du, -0.45, yb + 19.7), lr.pt(du, 0.45, yb + 19.7), 0.06, 0.08, M_GOLD)

    # Surrounding Knuell-Fulda Fachwerk village
    cands = []
    for o in ALL_OBBS["tann"]:
        if not in_any_mask(o["cx"], o["cz"], mk, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if abs(cu) < 9.0 + br and abs(cv) < 6.8 + br:
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:38]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="fachwerk", max_floors=3, skirt=7.5)

    print(f"[BUILD] {stem}: 1:1 Ochsenblutrot Fachwerkkirche Tann + Mansard roof + {len(cands)} Knuell-Fulda houses")
    return export_w69_glb(ab, mats, "LudwigsauTannRohrbach", stem, jpeg_q=76)


if __name__ == "__main__":
    print("=== BUILDING WAVE 69 LANDMARKS ===")
    r1 = build_ronshausen()
    r2 = build_oedelsheim()
    r3 = build_hatzfeld()
    r4 = build_tann()
    print("=== WAVE 69 BUILD SUMMARY ===")
    for nm, (tr, kb) in [
        ("ronshausen_kirche_fachwerk",  r1),
        ("oberweser_oedelsheim_weser",  r2),
        ("hatzfeld_eder_altstadt_burg", r3),
        ("ludwigsau_tann_rohrbach",     r4),
    ]:
        print(f"  {nm:40s}: {tr:6d} tris | {kb:7.1f} KB ({kb/1024:.2f} MB)")
