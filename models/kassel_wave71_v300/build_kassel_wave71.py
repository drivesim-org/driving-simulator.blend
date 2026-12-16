#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 71 Hero Architectural Builder -- Upper Eder, Bebra Corridor, Edersee West & 1331 Wallfahrtskirche Gottsbueren:
  1. battenberg_dodenau_eder.glb
       - 1:1 Ev. Martinskirche Dodenau (white plaster hall, Romanesque semicircular apse + conical slate cap,
         attached crimson-timber Fachwerk annex wing, slate gable roof & tall Knickhelm Dachreiter with white clocks!)
       - + 38 Upper-Eder slate & Fachwerk houses!
  2. bebra_weiterode_kirche.glb
       - 1:1 Ev. Kirche Weiterode (13th-c. fortified quarry-stone Chorturm with 1619 red-sandstone portal,
         square slate belfry & curved Baroque geschweifte Haube + Bauernbarock nave!) + 38 East Hesse Fachwerk houses!
  3. voehl_herzhausen_edersee_west.glb
       - Historic Alte Dorfmuehle & Gasthof am Edersee-West + Alte Schule & Spritzenhaus with village clock turret,
         emerald 'EDERSEE-WEST - NATIONALPARK KELLERWALD' gateway board + B 252 sign + 36 Waldeck Fachwerk houses!
  4. trendelburg_gottsbueren_wallfahrtskirche.glb
       - 1:1 1331 Gothic Wallfahrtskirche Gottsbueren (golden Reinhardswald quarry stone, 3-stage stepped ashlar buttresses
         with Fialen pinnacles, tall Gothic lancets, Wesersandstein slate roofs, north round stair turret, AND 38 m transverse
         West Tower with twin crimson-banded dark-slate belfry tiers, golden clocks & octagonal Gothic needle spire!) + 38 houses!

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

from wave71_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_CREAM, M_WHITE, M_OCHRE, M_QUARRY, M_GOTTST, M_REDSAND,
    M_FW_DARK, M_FW_RED, M_RSLATE, M_RCLAY, M_RBROWN,
    M_GLASS, M_DARK, M_TIMBER, M_CRIMSON, M_GOLD, M_CONC, M_ATLAS,
    clear_scene, make_w71_materials, ArchBuilder, LocalFrame, LocalRot,
    terrain_h, add_recessed_window, add_sign_plate, add_gabled_roof, add_hipped_roof,
    add_village_house, export_w71_glb,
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


def add_stepped_buttress(ab, lr, uc, v_wall, v_sign, y0, h, m_stone):
    """3-stage stepped dressed-ashlar Gothic buttress with miniature pinnacle finial (1:1 Gottsbueren!)."""
    tiers = [(0.0, h * 0.36, 1.45), (h * 0.36, h * 0.72, 1.10), (h * 0.72, h, 0.76)]
    for z0, z1, proj in tiers:
        v_a = v_wall - v_sign * 0.12
        v_b = v_wall + v_sign * proj
        lr.box(ab, uc - 0.52, uc + 0.52, min(v_a, v_b), max(v_a, v_b), y0 + z0, y0 + z1, m_stone, m_stone, 2.5)
        # Weathering ledge cap
        lr.box(ab, uc - 0.58, uc + 0.58, min(v_a, v_b) - 0.05, max(v_a, v_b) + 0.05, y0 + z1 - 0.14, y0 + z1 + 0.06, m_stone, m_stone, 2.0)
    # Miniature Gothic Fiale pinnacle on top
    ab.add_lathe(lr.pt(uc, v_wall + v_sign * 0.42, y0 + h + 0.04),
                 [(0.38, 0.0), (0.30, 0.45), (0.04, 1.45)], 4, m_stone, 1.5, smooth=False, phase=math.pi / 4.0)


# =============================================================================
# 1. BATTENBERG-DODENAU -- 1:1 EV. MARTINSKIRCHE DODENAU (05_wiki_dodenau.jpg)
# =============================================================================
def build_dodenau():
    stem = "battenberg_dodenau_eder"
    clear_scene()
    mats = make_w71_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "dodenau")
    mk = MASKS[stem]
    rng = random.Random(7101)

    # Exact HVBG: Main white hall (-56529.9, 25335.4, 14.0x11.2, deg=8.8) + Fachwerk annex (-56519.2, 25337.1, 11.0x7.7)
    lr = LocalRot(fr, -56529.9, 25335.4, 8.8)
    y_min, _, y_avg = lr.min_max_h(-10.0, 16.0, -7.5, 7.5)
    yb = max(y_avg, terrain_h(-56529.9, 25335.4, "dodenau") - 0.30)

    # Low red-sandstone churchyard retaining wall (bottom of 05_wiki_dodenau.jpg!)
    lr.box(ab, -10.5, 16.5, 6.8, 7.6, y_min - 5.0, yb + 1.15, M_REDSAND, M_REDSAND, 3.0)
    # White plastered 12th/17th-c. Hall Nave + dark-slate gable roof
    lr.box(ab, -7.2, 7.2, -5.6, 5.6, y_min - 8.5, yb + 6.4, M_WHITE, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr, 7.2, 5.6, yb + 6.4, 5.8, M_RSLATE, M_WHITE, 0.45)
    # Romanesque semicircular white apse on West/South gable with conical dark-slate roof (left of painting!)
    ab.add_textured_cyl(lr.pt(-7.2, 1.0, y_min - 7.5), lr.pt(-7.2, 1.0, yb + 4.4), 2.8, 2.75, 12, M_WHITE, M_RSLATE)
    ab.add_lathe(lr.pt(-7.2, 1.0, yb + 4.4), [(2.95, 0.0), (1.7, 1.25), (0.04, 2.55)], 12, M_RSLATE, 2.0, smooth=False)
    add_recessed_window(ab, lr, "W", 1.0, yb + 1.4, yb + 3.4, 1.05, -9.95, M_CONC, M_GLASS, M_CONC, 0.18, fast=True)
    # Attached Crimson-Beam Fachwerk Annex Wing (right side of painting, exact HVBG at u=+7.2..+15.2!)
    lr.box(ab, 7.0, 15.2, -4.0, 4.0, y_min - 8.5, yb + 2.2, M_WHITE, M_CONC, 3.4)
    lr.box(ab, 6.9, 15.3, -4.1, 4.1, yb + 2.15, yb + 6.2, M_FW_RED, M_RSLATE, 3.6)
    add_gabled_roof(ab, lr, 4.2, 4.1, yb + 6.2, 4.4, M_RSLATE, M_FW_RED, 0.42, uc=11.1, vc=0.0)
    # Red-sandstone entry steps & timber portals + multi-pane windows
    for sx in (-3.2, 5.4):
        for st in range(4):
            lr.box(ab, sx - 1.1, sx + 1.1, 5.6, 5.6 + (4 - st) * 0.40, y_min - 4.0, yb + (st + 1) * 0.34, M_REDSAND, M_REDSAND, 2.2)
    add_recessed_window(ab, lr, "S", -3.2, yb + 1.35, yb + 3.6, 1.25, 5.6, M_REDSAND, M_TIMBER, M_REDSAND, 0.24, fast=False)
    for wu in (0.4, 3.4):
        add_recessed_window(ab, lr, "S", wu, yb + 3.4, yb + 5.2, 1.35, 5.6, M_WHITE, M_GLASS, M_CONC, 0.20, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 3.4, yb + 5.2, 1.35, -5.6, M_WHITE, M_GLASS, M_CONC, 0.20, fast=True)
    add_sign_plate(ab, lr.pt(15.38, 0.0, yb + 3.2), lr.eu, lr.ez, 4.4, 1.45, "dodenau", M_ATLAS, M_DARK)

    # ICONIC CENTRAL DARK-SLATE RIDGE DACHREITER WITH PAIRED LOUVERS, WHITE CLOCKS & CONCAVE KNICKHELM NEEDLE SPIRE (1:1 painting!)
    du = -1.4
    lr.box(ab, du - 2.1, du + 2.1, -2.1, 2.1, yb + 10.6, yb + 16.4, M_RSLATE, M_RSLATE, 2.8)
    for face, coord, nv in [("S", 2.1, lr.ev), ("N", -2.1, -lr.ev), ("W", du - 2.1, -lr.eu), ("E", du + 2.1, lr.eu)]:
        pc = du if face in ("S", "N") else 0.0
        add_recessed_window(ab, lr, face, pc - 0.65, yb + 12.2, yb + 14.0, 0.65, coord, M_TIMBER, M_DARK, M_TIMBER, 0.16, fast=True)
        add_recessed_window(ab, lr, face, pc + 0.65, yb + 12.2, yb + 14.0, 0.65, coord, M_TIMBER, M_DARK, M_TIMBER, 0.16, fast=True)
        add_sign_plate(ab, lr.pt(du, 0.0, yb + 15.2) + nv * 2.16, nv, lr.ez, 1.45, 1.45, "clock_white", M_ATLAS, M_DARK, thick=0.05)
    # Concave flared octagonal dark-slate Knickhelm needle spire + gilded orb & cross!
    prof = [(3.15, 0.0), (2.15, 1.6), (1.35, 4.4), (0.68, 8.0), (0.05, 11.4)]
    ab.add_lathe(lr.pt(du, 0.0, yb + 16.4), prof, 8, M_RSLATE, 2.4, smooth=False, phase=math.pi / 8.0)
    ab.add_lathe(lr.pt(du, 0.0, yb + 27.6), [(0.06, 0.0), (0.30, 0.25), (0.28, 0.50), (0.04, 0.72)], 10, M_GOLD, 1.0, smooth=True)
    ab.add_textured_cyl(lr.pt(du, 0.0, yb + 28.2), lr.pt(du, 0.0, yb + 30.2), 0.06, 0.03, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr.pt(du, -0.55, yb + 29.4), lr.pt(du, 0.55, yb + 29.4), 0.07, 0.09, M_GOLD)

    # Surrounding Upper-Eder slate & Fachwerk village
    cands = []
    for o in ALL_OBBS["dodenau"]:
        if not in_mask(o["cx"], o["cz"], mk, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-11.5 - br < cu < 17.5 + br) and (-7.5 - br < cv < 9.0 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:38]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="eder_slate", max_floors=3, skirt=8.5)

    print(f"[BUILD] {stem}: 1:1 Ev. Martinskirche Dodenau + Fachwerk annex + Knickhelm + {len(cands)} houses")
    return export_w71_glb(ab, mats, "BattenbergDodenauEder", stem, jpeg_q=76)


# =============================================================================
# 2. BEBRA-WEITERODE -- 13th-c. FORTIFIED CHORTURM & BAUERNBAROCK KIRCHE
# =============================================================================
def build_weiterode():
    stem = "bebra_weiterode_kirche"
    clear_scene()
    mats = make_w71_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "weiterode")
    mk = MASKS[stem]
    rng = random.Random(7102)

    # Exact HVBG: Nave (28857.1, 33187.3, 16.5x9.3, h=14.4), East Chorturm (28868.6, 33188.2, 8.1x6.7, h=22.4), deg=1.8
    lr = LocalRot(fr, 28862.0, 33187.6, 1.8)
    y_min, _, y_avg = lr.min_max_h(-15.0, 13.0, -6.5, 6.5)
    yb = max(y_avg, terrain_h(28868.6, 33188.2, "weiterode") - 0.30)

    # Raised sandstone churchyard retaining wall (historic hilltop Wehrkirche!)
    lr.box(ab, -15.0, 13.0, -6.5, 6.5, y_min - 7.5, yb + 1.0, M_QUARRY, M_CONC, 3.8)
    # Cream-plastered Bauernbarock Nave (u=-13.2..+2.8, v=-4.8..+4.8) with red-sandstone corner quoins & clay gable roof
    lr.box(ab, -13.2, 2.8, -4.8, 4.8, yb + 0.5, yb + 7.4, M_CREAM, M_RCLAY, 4.0)
    for cu in (-13.26,):
        for cv in (-4.86, 4.86):
            lr.box(ab, cu - 0.30, cu + 0.30, cv - 0.30, cv + 0.30, yb + 0.5, yb + 7.4, M_REDSAND, M_REDSAND, 2.5)
    add_gabled_roof(ab, lr, 8.0, 4.8, yb + 7.4, 6.4, M_RCLAY, M_CREAM, 0.48, uc=-5.2, vc=0.0)
    for wu in (-9.6, -5.2, -0.8):
        add_recessed_window(ab, lr, "S", wu, yb + 2.0, yb + 5.8, 1.50, 4.8, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 2.0, yb + 5.8, 1.50, -4.8, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=True)
    add_sign_plate(ab, lr.pt(-13.28, 0.0, yb + 5.2), -lr.eu, lr.ez, 4.8, 1.65, "weiterode", M_ATLAS, M_DARK)

    # 13th-c. FORTIFIED QUARRY-STONE CHORTURM (u=+2.8..+10.8, v=-3.6..+3.6) + 1619 PORTAL + BAROQUE GESCHWEIFTE HAUBE!
    tu = 6.8
    lr.box(ab, 2.8, 10.8, -3.6, 3.6, yb + 0.5, yb + 14.8, M_QUARRY, M_RSLATE, 3.6)
    for cu in (2.74, 10.86):
        for cv in (-3.66, 3.66):
            lr.box(ab, cu - 0.32, cu + 0.32, cv - 0.32, cv + 0.32, yb + 0.5, yb + 14.8, M_REDSAND, M_REDSAND, 2.6)
    # 1619 East/South carved red-sandstone arched entrance portal into the tower!
    add_recessed_window(ab, lr, "E", 0.0, yb + 1.0, yb + 4.4, 1.95, 10.8, M_REDSAND, M_TIMBER, M_REDSAND, 0.32, fast=False)
    # Square dark-slate belfry + golden clocks + curved Baroque geschweifte Haube & open octagonal lantern (h ~ 25.5 m!)
    lr.box(ab, tu - 3.3, tu + 3.3, -3.3, 3.3, yb + 14.8, yb + 18.6, M_RSLATE, M_RSLATE, 3.0)
    lr.box(ab, tu - 3.55, tu + 3.55, -3.55, 3.55, yb + 18.45, yb + 18.85, M_RSLATE, M_RSLATE, 2.8)
    for face, coord, nv in [("S", 3.3, lr.ev), ("N", -3.3, -lr.ev), ("E", tu + 3.3, lr.eu), ("W", tu - 3.3, -lr.eu)]:
        pc = tu if face in ("S", "N") else 0.0
        add_recessed_window(ab, lr, face, pc, yb + 16.6, yb + 18.2, 1.15, coord, M_TIMBER, M_DARK, M_TIMBER, 0.20, fast=True)
        add_sign_plate(ab, lr.pt(tu, 0.0, yb + 13.0) + nv * 3.66, nv, lr.ez, 1.9, 1.9, "clock_dark", M_ATLAS, M_DARK, thick=0.05)
    prof = [(4.40, 0.0), (4.10, 1.2), (3.15, 2.5), (1.45, 3.7), (1.35, 5.8), (1.50, 6.0), (0.85, 7.1), (0.05, 8.2)]
    ab.add_lathe(lr.pt(tu, 0.0, yb + 18.85), prof, 8, M_RSLATE, 2.4, smooth=True, phase=math.pi / 8.0)
    ab.add_textured_cyl(lr.pt(tu, 0.0, yb + 26.8), lr.pt(tu, 0.0, yb + 29.0), 0.07, 0.03, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr.pt(tu, -0.55, yb + 28.2), lr.pt(tu, 0.55, yb + 28.2), 0.08, 0.10, M_GOLD)

    # Surrounding Bebra-Weiterode Fachwerk village
    cands = []
    for o in ALL_OBBS["weiterode"]:
        if not in_mask(o["cx"], o["cz"], mk, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-16.5 - br < cu < 14.5 + br) and (-8.0 - br < cv < 8.0 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:38]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="fachwerk", max_floors=3, skirt=7.5)

    print(f"[BUILD] {stem}: 13th-c. Ev. Kirche Weiterode + Baroque Haube + {len(cands)} Fachwerk houses")
    return export_w71_glb(ab, mats, "BebraWeiterodeKirche", stem, jpeg_q=76)


# =============================================================================
# 3. VOEHL-HERZHAUSEN -- EDERSEE-WEST GATEWAY, ALTE DORFMUEHLE & ALTE SCHULE
# =============================================================================
def build_herzhausen():
    stem = "voehl_herzhausen_edersee_west"
    clear_scene()
    mats = make_w71_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "herzhausen")
    mk = MASKS[stem]
    rng = random.Random(7103)

    # --- HERO 1: Historic Alte Dorfmuehle & Gasthof am Edersee-West (-35437.2, 7659.5, 29.4x10.8m, deg=38.7!) ---
    lr_dm = LocalRot(fr, -35437.2, 7659.5, 38.7)
    dy_min, _, dy_avg = lr_dm.min_max_h(-15.0, 15.0, -6.0, 6.0)
    dyb = dy_avg
    lr_dm.box(ab, -14.2, 14.2, -5.3, 5.3, dy_min - 7.5, dyb + 3.2, M_QUARRY, M_CONC, 3.6)
    lr_dm.box(ab, -14.4, 14.4, -5.5, 5.5, dyb + 3.15, dyb + 9.4, M_FW_DARK, M_RCLAY, 3.8)
    add_gabled_roof(ab, lr_dm, 14.4, 5.5, dyb + 9.4, 5.4, M_RCLAY, M_FW_DARK, 0.48)
    # Cross-gabled lakeside guesthouse wing at West end (-35450.2, 7662.3)
    lr_dm.box(ab, -14.8, -6.5, 5.3, 11.2, dy_min - 7.5, dyb + 3.2, M_REDSAND, M_CONC, 3.4)
    lr_dm.box(ab, -15.0, -6.3, 5.2, 11.4, dyb + 3.15, dyb + 9.2, M_FW_RED, M_RSLATE, 3.6)
    add_hipped_roof(ab, lr_dm, 4.35, 3.1, dyb + 9.2, 4.4, M_RSLATE, 1.5, 0.44, uc=-10.65, vc=8.3)
    # Lakeside timber veranda deck & pillars overlooking Edersee inflow!
    lr_dm.box(ab, -5.5, 13.0, 5.3, 8.2, dy_min - 5.0, dyb + 0.5, M_QUARRY, M_TIMBER, 3.2)
    lr_dm.box(ab, -5.5, 13.0, 5.3, 8.2, dyb + 3.25, dyb + 3.55, M_TIMBER, M_RCLAY, 3.2)
    for pu in (-5.0, -0.5, 4.0, 8.5, 12.5):
        ab.add_textured_cyl(lr_dm.pt(pu, 8.0, dyb + 0.4), lr_dm.pt(pu, 8.0, dyb + 3.3), 0.14, 0.14, 8, M_TIMBER, M_TIMBER)
    for fl in range(2):
        wy = dyb + 3.9 + fl * 2.8
        for ku in (-11.0, -7.0, -2.5, 1.5, 5.5, 9.5, 12.6):
            add_recessed_window(ab, lr_dm, "S", ku, wy, wy + 1.45, 1.25, 5.5 if ku > -6.3 else 11.4, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
            add_recessed_window(ab, lr_dm, "N", ku, wy, wy + 1.45, 1.25, -5.5, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
    add_sign_plate(ab, lr_dm.pt(3.5, 8.32, dyb + 3.85), lr_dm.ev, lr_dm.ez, 5.8, 1.15, "herzhausen", M_ATLAS, M_DARK, thick=0.06)

    # --- HERO 2: Historic Alte Schule & Spritzenhaus Herzhausen (-35399.0, 7702.9, 12x9m, h=15.9m!) ---
    lr_sc = LocalRot(fr, -35399.0, 7702.9, -26.6)
    sy_min, _, sy_avg = lr_sc.min_max_h(-7.0, 7.0, -5.5, 5.5)
    syb = sy_avg
    lr_sc.box(ab, -6.2, 6.2, -4.8, 4.8, sy_min - 7.5, syb + 3.4, M_REDSAND, M_CONC, 3.4)
    lr_sc.box(ab, -6.4, 6.4, -5.0, 5.0, syb + 3.35, syb + 8.6, M_FW_DARK, M_RSLATE, 3.6)
    add_gabled_roof(ab, lr_sc, 6.4, 5.0, syb + 8.6, 5.0, M_RSLATE, M_FW_DARK, 0.45)
    # Arched red firehouse engine bays on ground floor + Waldeck slate bell/clock ridge Dachreiter!
    for ku in (-2.6, 2.6):
        add_recessed_window(ab, lr_sc, "S", ku, syb + 0.15, syb + 3.0, 2.8, 4.8, M_WHITE, M_CRIMSON, M_CONC, 0.28, fast=False)
        add_recessed_window(ab, lr_sc, "S", ku, syb + 4.4, syb + 6.2, 1.35, 5.0, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
        add_recessed_window(ab, lr_sc, "N", ku, syb + 4.4, syb + 6.2, 1.35, -5.0, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
    # Charming slate village clock & bell Dachreiter!
    lr_sc.box(ab, -1.65, 1.65, -1.65, 1.65, syb + 12.2, syb + 15.8, M_RSLATE, M_RSLATE, 2.6)
    for nv in (lr_sc.ev, -lr_sc.ev, lr_sc.eu, -lr_sc.eu):
        add_sign_plate(ab, lr_sc.pt(0.0, 0.0, syb + 14.6) + nv * 1.72, nv, lr_sc.ez, 1.30, 1.30, "clock_white", M_ATLAS, M_DARK, thick=0.05)
    ab.add_lathe(lr_sc.pt(0.0, 0.0, syb + 15.8), [(2.1, 0.0), (1.3, 2.2), (0.04, 6.4)], 8, M_RSLATE, 2.2, smooth=False, phase=math.pi / 8.0)
    ab.add_textured_cyl(lr_sc.pt(0, 0, syb + 22.0), lr_sc.pt(0, 0, syb + 23.6), 0.05, 0.03, 8, M_GOLD, M_GOLD)

    # ICONIC EMERALD EDERSEE-WEST / NATIONALPARK KELLERWALD GATEWAY PORTAL SIGN cleanly on open verge (off live B 252!)
    gx, gz = -35425.0, 7696.0
    gy = terrain_h(gx, gz, "herzhausen")
    lr_sg = LocalRot(fr, gx, gz, 38.7)
    for pu in (-2.6, 2.6):
        ab.add_textured_cyl(lr_sg.pt(pu, 0.0, gy - 1.5), lr_sg.pt(pu, 0.0, gy + 3.6), 0.12, 0.12, 8, M_TIMBER, M_TIMBER)
    add_gabled_roof(ab, lr_sg, 3.1, 0.75, gy + 3.55, 0.75, M_RSLATE, M_TIMBER, 0.20)
    add_sign_plate(ab, lr_sg.pt(0.0, 0.08, gy + 2.45),  lr_sg.ev, lr_sg.ez, 5.4, 1.85, "edersee_w", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_sg.pt(0.0, -0.08, gy + 2.45), -lr_sg.ev, lr_sg.ez, 5.4, 1.85, "b252_herz", M_ATLAS, M_DARK)

    # Surrounding Waldeck lakeside Fachwerk village
    cands = []
    for o in ALL_OBBS["herzhausen"]:
        if not in_mask(o["cx"], o["cz"], mk, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        du, dv = lr_dm.inv_uv(o["cx"], o["cz"])
        if abs(du) < 16.5 + br and (-7.5 - br < dv < 13.5 + br):
            continue
        su, sv = lr_sc.inv_uv(o["cx"], o["cz"])
        if abs(su) < 8.5 + br and abs(sv) < 7.0 + br:
            continue
        if math.hypot(o["cx"] - gx, o["cz"] - gz) < 7.5 + br:
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:36]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="fachwerk", max_floors=3, skirt=8.0)

    print(f"[BUILD] {stem}: Edersee-West Alte Dorfmuehle + Alte Schule/Spritzenhaus + Nationalpark sign + {len(cands)} houses")
    return export_w71_glb(ab, mats, "VoehlHerzhausenEderseeWest", stem, jpeg_q=76)


# =============================================================================
# 4. TRENDELBURG-GOTTSBUEREN -- 1:1 1331 GOTHIC WALLFAHRTSKIRCHE (08_wiki_gottsbueren.jpg!)
# =============================================================================
def build_gottsbueren():
    stem = "trendelburg_gottsbueren_wallfahrtskirche"
    clear_scene()
    mats = make_w71_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "gottsbueren")
    mk = MASKS[stem]
    rng = random.Random(7104)

    # Exact HVBG: West Tower (6680.4, -36299.2, 8.8x4.7, h=37.8m!), Wide Stepped Hall Nave (6690.4, -36298.3, 15.5x18.6!),
    # Tall Gothic Choir (6704.8, -36296.8, 10.1x13.6!), deg=-6.0, gy=197.1m!
    lr = LocalRot(fr, 6692.0, -36298.0, -6.0)
    y_min, _, y_avg = lr.min_max_h(-16.0, 20.0, -11.5, 11.5)
    yb = max(y_avg, terrain_h(6690.4, -36298.3, "gottsbueren") - 0.30)

    # Dry-laid golden sandstone churchyard retaining terrace wall (foreground of 08_wiki_gottsbueren.jpg!)
    lr.box(ab, -17.5, 20.5, -11.8, 11.8, y_min - 8.5, yb + 1.25, M_GOTTST, M_CONC, 4.0)

    # WIDE 1331 GOTHIC STEPPED-HALL NAVE (u=-9.0..+6.8, v=-9.2..+9.2, Staffelhalle!) + Wesersandstein stone-slab hipped roof!
    lr.box(ab, -9.0, 6.8, -9.2, 9.2, yb + 0.5, yb + 12.2, M_GOTTST, M_RSLATE, 4.0)
    add_hipped_roof(ab, lr, 7.9, 9.2, yb + 12.2, 9.4, M_RSLATE, 3.2, 0.52, uc=-1.1, vc=0.0)
    # TALL STRAIGHT-ENDED GOTHIC EAST CHOIR (u=+6.8..+17.5, v=-6.6..+6.6, taller wall per Dehio!)
    lr.box(ab, 6.8, 17.5, -6.6, 6.6, yb + 0.5, yb + 13.0, M_GOTTST, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr, 5.35, 6.6, yb + 13.0, 8.2, M_RSLATE, M_GOTTST, 0.50, uc=12.15, vc=0.0)
    # 1899 Round Gothic Stair Turret tucked in north nave-choir corner (per Dehio!)
    ab.add_textured_cyl(lr.pt(7.2, -7.8, yb + 0.5), lr.pt(7.2, -7.8, yb + 12.4), 2.1, 2.05, 12, M_GOTTST, M_RSLATE)
    ab.add_lathe(lr.pt(7.2, -7.8, yb + 12.4), [(2.25, 0.0), (1.2, 2.0), (0.04, 4.2)], 12, M_RSLATE, 2.2, smooth=False)

    # MASSIVE 3-STAGE STEPPED ASHLAR GOTHIC BUTTRESSES WITH FIALEN PINNACLES (1:1 from 08_wiki_gottsbueren.jpg!)
    for bu in (-8.2, -1.2, 5.8):
        add_stepped_buttress(ab, lr, bu,  9.2,  1.0, yb + 1.0, 10.8, M_CONC)
        add_stepped_buttress(ab, lr, bu, -9.2, -1.0, yb + 1.0, 10.8, M_CONC)
    for bu in (11.2, 16.8):
        add_stepped_buttress(ab, lr, bu,  6.6,  1.0, yb + 1.0, 11.4, M_CONC)
        add_stepped_buttress(ab, lr, bu, -6.6, -1.0, yb + 1.0, 11.4, M_CONC)
    # Soaring Gothic pointed lancet windows + carved south stone portal with gilded oak doors!
    for wu in (-4.7, 2.3):
        add_recessed_window(ab, lr, "S", wu, yb + 4.4, yb + 10.8, 1.95, 9.2, M_CONC, M_GLASS, M_CONC, 0.34, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 4.4, yb + 10.8, 1.95, -9.2, M_CONC, M_GLASS, M_CONC, 0.34, fast=True)
    for wu in (9.0, 14.0):
        add_recessed_window(ab, lr, "S", wu, yb + 4.4, yb + 11.4, 1.85, 6.6, M_CONC, M_GLASS, M_CONC, 0.34, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 4.4, yb + 11.4, 1.85, -6.6, M_CONC, M_GLASS, M_CONC, 0.34, fast=True)
    add_recessed_window(ab, lr, "E", 0.0, yb + 4.2, yb + 11.6, 2.8, 17.5, M_CONC, M_GLASS, M_CONC, 0.36, fast=False)
    add_recessed_window(ab, lr, "S", 2.3, yb + 1.2, yb + 4.0, 2.2, 9.2, M_CONC, M_TIMBER, M_CONC, 0.36, fast=False)

    # ICONIC 38m TRANSVERSE RECTANGULAR WEST TOWER WITH TWO CRIMSON-BANDED DARK-SLATE BELFRY TIERS (1:1 photo!)
    tu = -11.6
    # Stone lower shaft (u=-14.2..-9.0, v=-4.6..+4.6)
    lr.box(ab, -14.2, -9.0, -4.6, 4.6, yb + 0.5, yb + 16.5, M_GOTTST, M_RSLATE, 3.8)
    lr.box(ab, -14.4, -8.8, -4.8, 4.8, yb + 8.4, yb + 8.75, M_CONC, M_CONC, 3.0)
    # Tier 1 overhanging dark-slate belfry framed by bold CRIMSON-RED horizontal fascia bands (yb+16.5..22.4)!
    lr.box(ab, -14.55, -8.65, -4.95, 4.95, yb + 16.35, yb + 16.78, M_CRIMSON, M_CRIMSON, 2.6)
    lr.box(ab, -14.45, -8.75, -4.85, 4.85, yb + 16.75, yb + 22.0, M_RSLATE, M_RSLATE, 3.2)
    # Tier 2 upper dark-slate clock story with bold CRIMSON-RED base band (yb+22.0..26.8)!
    lr.box(ab, -14.60, -8.60, -5.00, 5.00, yb + 21.95, yb + 22.42, M_CRIMSON, M_CRIMSON, 2.6)
    lr.box(ab, -14.35, -8.85, -4.75, 4.75, yb + 22.40, yb + 26.8, M_RSLATE, M_RSLATE, 3.0)
    lr.box(ab, -14.65, -8.55, -5.05, 5.05, yb + 26.70, yb + 27.10, M_CRIMSON, M_RSLATE, 2.8)
    # Gilded tower clocks on upper slate tier (1:1 photo!)
    add_sign_plate(ab, lr.pt(tu,  4.82, yb + 24.8),  lr.ev, lr.ez, 2.1, 2.1, "clock_dark", M_ATLAS, M_DARK, thick=0.05)
    add_sign_plate(ab, lr.pt(tu, -4.82, yb + 24.8), -lr.ev, lr.ez, 2.1, 2.1, "clock_dark", M_ATLAS, M_DARK, thick=0.05)
    add_sign_plate(ab, lr.pt(-14.42, 0.0, yb + 24.8), -lr.eu, lr.ez, 2.1, 2.1, "clock_dark", M_ATLAS, M_DARK, thick=0.05)
    # Octagonal dark-slate lantern + tall Gothic needle spire reaching 38.8 m!
    prof = [(3.45, 0.0), (2.45, 1.4), (2.20, 4.2), (2.40, 4.5), (1.35, 7.2), (0.55, 9.8), (0.04, 11.8)]
    ab.add_lathe(lr.pt(tu, 0.0, yb + 27.1), prof, 8, M_RSLATE, 2.6, smooth=False, phase=math.pi / 8.0)
    ab.add_textured_cyl(lr.pt(tu, 0.0, yb + 38.7), lr.pt(tu, 0.0, yb + 41.2), 0.07, 0.03, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr.pt(tu, -0.70, yb + 40.2), lr.pt(tu, 0.70, yb + 40.2), 0.08, 0.10, M_GOLD)
    add_sign_plate(ab, lr.pt(-14.30, 0.0, yb + 4.8), -lr.eu, lr.ez, 5.2, 1.70, "gottsbueren", M_ATLAS, M_DARK)

    # Surrounding Reinhardswald Fachwerk village
    cands = []
    for o in ALL_OBBS["gottsbueren"]:
        if not in_mask(o["cx"], o["cz"], mk, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-19.0 - br < cu < 22.0 + br) and (-13.0 - br < cv < 13.0 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:38]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="fachwerk", max_floors=3, skirt=7.5)

    print(f"[BUILD] {stem}: 1:1 1331 Wallfahrtskirche Gottsbueren (38.8m + crimson slate tiers + Fialen) + {len(cands)} houses")
    return export_w71_glb(ab, mats, "TrendelburgGottsbuerenWallfahrtskirche", stem, jpeg_q=76)


if __name__ == "__main__":
    print("=== BUILDING WAVE 71 LANDMARKS ===")
    r1 = build_dodenau()
    r2 = build_weiterode()
    r3 = build_herzhausen()
    r4 = build_gottsbueren()
    print("=== WAVE 71 BUILD SUMMARY ===")
    for nm, (tr, kb) in [
        ("battenberg_dodenau_eder",                  r1),
        ("bebra_weiterode_kirche",                   r2),
        ("voehl_herzhausen_edersee_west",            r3),
        ("trendelburg_gottsbueren_wallfahrtskirche", r4),
    ]:
        print(f"  {nm:42s}: {tr:6d} tris | {kb:7.1f} KB ({kb/1024:.2f} MB)")
