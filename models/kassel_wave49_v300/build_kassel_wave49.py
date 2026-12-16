#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 49 Hero Architectural Builder — Closing the Last Dense Kassel Inner-City Gaps:
  1. kassel_suedstadt_weinberg_sepulkral.glb
       - 1992 Museum fuer Sepulkralkultur (grey zinc hipped corner pavilions, glazed central pyramid skylight, south rotunda)
       - Stepped limestone Weinbergterrassen & Weinbergbunker hillside retaining walls
       - Suedstadt Frankfurter Strasse Gruenderzeit perimeter blocks & Weinberg villas
  2. kassel_rothenditmold_st_joseph.glb
       - Kath. Kirche St. Joseph (31.5 m bell tower, dark-slate spire, gilded clocks, hall nave)
       - Marienkrankenhaus Kassel (multi-wing hospital + rooftop PV solar arrays)
       - 1929-1931 Otto Haesler Rothenbergsiedlung (Bauhaus white cubist rows with frosted-glass staircase towers!)
  3. kassel_fasanenhof_erloeserkirche.glb
       - 1957 Ev. Erloeserkirche Fasanenhof (crisp white plaster, 31.8 m Zeltdach spire + verdigris orb, louver balcony,
         open golden-skeleton clock, 3 vertical south-slope PV solar strips, Gemeindehaus)
       - Gartenstadt Fasanenhof residential quarter (Chamissostrasse / Moerikestrasse)

Strictly 0% overlap across ALL existing Kassel landmarks, 0 Cyrillic, 0 stick-trees, 0 static vehicles.
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave49_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_WHITE, M_CREAM, M_OCHRE, M_ROSE, M_SAGE, M_LIME, M_SAND, M_BRICK, M_DBRICK,
    M_ZINC, M_RSLATE, M_RCLAY, M_RBROWN, M_SOLAR, M_BGLASS, M_COBBLE, M_GLASS,
    M_DARK, M_CRIMSON, M_COPPER, M_GOLD, M_CONC, M_ATLAS,
    clear_scene, make_w49_materials, ArchBuilder, LocalFrame, LocalRot,
    terrain_h, add_recessed_window, add_sign_plate, add_gabled_roof, add_hipped_roof,
    add_kassel_urban_block, add_bauhaus_zeilenbau, export_w49_glb,
)

with open(OBBS_JSON, "r") as _of:
    ALL_OBBS = json.load(_of)


def dedup_obbs(obbs, min_dist=6.0):
    out = []
    for o in sorted(obbs, key=lambda x: -x["area"]):
        if all(math.hypot(o["cx"] - p["cx"], o["cz"] - p["cz"]) >= min_dist for p in out):
            out.append(o)
    return out


# =============================================================================
# 1. KASSEL-SUEDSTADT / WEINBERG / MUSEUM FUER SEPULKRALKULTUR
# =============================================================================
def build_suedstadt_weinberg():
    stem = "kassel_suedstadt_weinberg_sepulkral"
    clear_scene()
    mats = make_w49_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "grimmwelt")
    mk = MASKS[stem]
    rng = random.Random(4901)

    # --- HERO 1: 1992 Museum fuer Sepulkralkultur (Weinbergstrasse 25-27) ---
    # Exact HVBG footprint: X=5989..6041, Z=-6325..-6293 (center 6014.0, -6310.0, deg=4.0)
    lr_sep = LocalRot(fr, 6014.0, -6310.0, 4.0)
    sy_min, _, sy_avg = lr_sep.min_max_h(-24.0, 26.0, -13.0, 15.0)
    yb = sy_avg

    # Monumental coursed limestone cliff foundation & base story
    lr_sep.box(ab, -24.5, 26.5, -13.5, 13.5, sy_min - 11.0, yb + 3.6, M_LIME, M_CONC, 4.0)
    # West Square Pavilion (u = -24.5..-1.5, v = -13.5..+13.5): grey zinc walls + 4 hipped corner pavilions + glazed pyramid skylight!
    lr_sep.box(ab, -24.5, -1.5, -13.5, 13.5, yb + 3.5, yb + 10.6, M_ZINC, M_ZINC, 3.8)
    # Recessed gallery windows along all 4 sides of West Pavilion
    for fl in range(2):
        wy = yb + 4.4 + fl * 3.1
        for u_p in (-20.0, -15.5, -10.5, -5.5):
            add_recessed_window(ab, lr_sep, "N", u_p, wy, wy + 2.0, 2.3, -13.5, M_DARK, M_GLASS, M_LIME, 0.24, fast=False)
            add_recessed_window(ab, lr_sep, "S", u_p, wy, wy + 2.0, 2.3, 13.5, M_DARK, M_GLASS, M_LIME, 0.24, fast=False)
        for v_p in (-8.5, 0.0, 8.5):
            add_recessed_window(ab, lr_sep, "W", v_p, wy, wy + 2.0, 2.4, -24.5, M_DARK, M_GLASS, M_LIME, 0.24, fast=False)

    # 4 corner hipped grey-zinc roof volumes framing central glazed pyramidal skylight atrium
    for (uc0, uc1, vc0, vc1) in [
        (-24.8, -15.5, -13.8, -4.5), (-10.5, -1.2, -13.8, -4.5),
        (-24.8, -15.5,   4.5, 13.8), (-10.5, -1.2,   4.5, 13.8),
    ]:
        cu, cv = 0.5 * (uc0 + uc1), 0.5 * (vc0 + vc1)
        add_hipped_roof(ab, lr_sep, 0.5 * (uc1 - uc0), 0.5 * (vc1 - vc0), yb + 10.6, 3.8, M_ZINC, 1.4, 0.35, uc=cu, vc=cv)
    # Linking grey-zinc ridges between the 4 corner pavilions
    add_gabled_roof(ab, lr_sep, 3.2, 4.6, yb + 10.6, 3.2, M_ZINC, M_ZINC, 0.2, uc=-13.0, vc=-9.1)
    add_gabled_roof(ab, lr_sep, 3.2, 4.6, yb + 10.6, 3.2, M_ZINC, M_ZINC, 0.2, uc=-13.0, vc=9.1)
    # Central Glazed Pyramidal Skylight Atrium (iconic satellite signature!)
    ax_u, ax_v, a_r, a_y0, a_y1 = -13.0, 0.0, 5.2, yb + 10.6, yb + 15.8
    p_apex = lr_sep.pt(ax_u, ax_v, a_y1)
    c_pts = [lr_sep.pt(ax_u - a_r, ax_v - a_r, a_y0), lr_sep.pt(ax_u + a_r, ax_v - a_r, a_y0),
             lr_sep.pt(ax_u + a_r, ax_v + a_r, a_y0), lr_sep.pt(ax_u - a_r, ax_v + a_r, a_y0)]
    for i in range(4):
        j = (i + 1) % 4
        ab.add_tri(c_pts[i], c_pts[j], p_apex, [(0, 0), (2, 0), (1, 2)], M_GLASS)
        ab.add_beam(c_pts[i], p_apex, 0.18, 0.18, M_DARK)

    # Semicircular South Panorama Rotunda overlooking Weinberg hillside!
    rot_base = lr_sep.pt(-13.0, 14.5, sy_min - 11.0)
    rot_top = lr_sep.pt(-13.0, 14.5, yb + 4.4)
    ab.add_textured_cyl(rot_base, rot_top, 6.6, 6.6, 16, M_LIME, M_COBBLE, 3.5, smooth=True, cap_top=True)
    ab.add_textured_cyl(lr_sep.pt(-13.0, 14.5, yb + 4.4), lr_sep.pt(-13.0, 14.5, yb + 5.5), 6.6, 6.6, 16, M_DARK, M_DARK, 2.0, smooth=True, cap_top=False)
    # Glazed upper conservatory cylinder
    ab.add_textured_cyl(lr_sep.pt(-13.0, 14.5, yb + 4.4), lr_sep.pt(-13.0, 14.5, yb + 10.2), 4.8, 4.8, 16, M_GLASS, M_ZINC, 3.0, smooth=True, cap_top=True)
    ab.add_textured_cyl(lr_sep.pt(-13.0, 14.5, yb + 10.2), lr_sep.pt(-13.0, 14.5, yb + 12.6), 5.2, 0.1, 16, M_ZINC, M_ZINC, 3.0, smooth=True, cap_top=False)

    # East Exhibition Courtyard Wing (u = -1.5..+26.5, v = -11.5..+11.5)
    lr_sep.box(ab, -1.5, 26.5, -11.5, 11.5, yb + 3.5, yb + 9.8, M_ZINC, M_ZINC, 3.8)
    # Perimeter pitched zinc roof bands around central recessed light-court (u=6..20, v=-5..5)
    lr_sep.box(ab, -1.5, 26.5, -11.8, -5.2, yb + 9.8, yb + 11.6, M_ZINC, M_ZINC, 3.6)
    lr_sep.box(ab, -1.5, 26.5,   5.2, 11.8, yb + 9.8, yb + 11.6, M_ZINC, M_ZINC, 3.6)
    lr_sep.box(ab, -1.5,  6.2,  -5.5,  5.5, yb + 9.8, yb + 11.6, M_ZINC, M_ZINC, 3.6)
    lr_sep.box(ab, 19.8, 26.8,  -5.5,  5.5, yb + 9.8, yb + 11.6, M_ZINC, M_ZINC, 3.6)
    lr_sep.box(ab,  6.2, 19.8,  -5.2,  5.2, yb + 9.8, yb + 10.3, M_GLASS, M_GLASS, 3.0)
    for u_p in (3.0, 9.5, 16.0, 22.0):
        add_recessed_window(ab, lr_sep, "N", u_p, yb + 4.4, yb + 8.2, 2.8, -11.5, M_DARK, M_GLASS, M_LIME, 0.24, fast=False)
        add_recessed_window(ab, lr_sep, "S", u_p, yb + 4.4, yb + 8.2, 2.8, 11.5, M_DARK, M_GLASS, M_LIME, 0.24, fast=False)
    for v_p in (-6.0, 0.0, 6.0):
        add_recessed_window(ab, lr_sep, "E", v_p, yb + 4.4, yb + 8.2, 2.4, 26.5, M_DARK, M_GLASS, M_LIME, 0.24, fast=False)
    # Recessed dark-mullioned museum entrance foyer (North side facing Weinbergstrasse)
    add_recessed_window(ab, lr_sep, "N", 4.0, yb + 0.1, yb + 3.4, 7.6, -13.5, M_DARK, M_GLASS, M_CONC, 0.40, fast=False)
    add_sign_plate(ab, lr_sep.pt(-12.5, -13.92, yb + 9.3), -lr_sep.ev, lr_sep.ez, 11.2, 2.2, "sepulkral", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_sep.pt(12.5, 11.92, yb + 9.8), lr_sep.ev, lr_sep.ez, 11.2, 2.2, "sepulkral", M_ATLAS, M_DARK)

    # --- HERO 2: Stepped Limestone Weinbergterrassen & Weinbergbunker Retaining Walls ---
    # Strictly on the steep terraced park hillside south of Weinbergstrasse curve (Z = -6285..-6248, zero road overlap!)
    lr_wt = LocalRot(fr, 5985.0, -6268.0, 12.0)
    for idx, (v_row, wall_h) in enumerate([(-13.5, 6.2), (0.0, 6.5), (13.5, 6.0)]):
        for seg in range(10):
            u0 = -42.0 + seg * 8.4
            u1 = u0 + 8.55
            h_s = terrain_h(*lr_wt.wxz(0.5 * (u0 + u1), v_row), "grimmwelt")
            # Coursed limestone vineyard retaining wall + stone coping parapet + upper walk ledge
            lr_wt.box(ab, u0, u1, v_row - 1.4, v_row + 0.6, h_s - 9.0, h_s + wall_h * 0.42, M_LIME, M_COBBLE, 3.8)
            lr_wt.box(ab, u0, u1, v_row + 0.2, v_row + 0.72, h_s + wall_h * 0.42, h_s + wall_h * 0.42 + 0.92, M_SAND, M_SAND, 3.0)
            if seg % 2 == 0:
                lr_wt.box(ab, u0 - 0.50, u0 + 0.50, v_row + 0.4, v_row + 1.30, h_s - 9.0, h_s + wall_h * 0.42 + 1.02, M_SAND, M_SAND, 3.0)
        # Central axial stone terrace stairway descending Weinberg
        h_c = terrain_h(*lr_wt.wxz(0.0, v_row + 1.8), "grimmwelt")
        for st in range(6):
            lr_wt.box(ab, -2.6, 2.6, v_row + 0.6 + st * 0.85, v_row + 1.5 + st * 0.85, h_c - 6.0, h_c + 2.4 - st * 0.45, M_SAND, M_COBBLE, 2.5)
    # Recessed historic Weinbergbunker stone portal niche & heritage plaque
    h_bp = terrain_h(*lr_wt.wxz(-14.0, 13.5), "grimmwelt")
    lr_wt.box(ab, -17.5, -10.5, 13.8, 14.5, h_bp - 4.0, h_bp + 3.6, M_SAND, M_SAND, 3.0)
    lr_wt.box(ab, -15.6, -12.4, 14.3, 14.7, h_bp - 2.0, h_bp + 2.5, M_DARK, M_DARK, 2.0)
    add_sign_plate(ab, lr_wt.pt(-14.0, 14.75, h_bp + 3.4), lr_wt.ev, lr_wt.ez, 5.2, 1.8, "weinberg", M_ATLAS, M_DARK)

    # --- SURROUNDING SUEDSTADT GRUENDERZEIT & WEINBERG VILLAS ---
    cands = []
    for o in ALL_OBBS["grimmwelt"]:
        if not (mk["minX"] + 4 <= o["cx"] <= mk["maxX"] - 4 and mk["minZ"] + 4 <= o["cz"] <= mk["maxZ"] - 4):
            continue
        if o["area"] < 55.0:
            continue
        # Oriented-rectangle exclusion around Museum fuer Sepulkralkultur & Weinbergterrassen!
        su, sv = lr_sep.inv_uv(o["cx"], o["cz"])
        br = 0.45 * max(o["lu"], o["lv"])
        if abs(su) < 28.0 + br and abs(sv) < 17.5 + br:
            continue
        wu, wv = lr_wt.inv_uv(o["cx"], o["cz"])
        if abs(wu) < 44.0 + br and abs(wv) < 18.0 + br:
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.2)[:48]
    for idx, o in enumerate(cands):
        is_south = o["cz"] > -6255.0
        add_kassel_urban_block(
            ab, fr, o, rng,
            palette=(M_ROSE, M_OCHRE, M_CREAM, M_BRICK, M_WHITE),
            roof_palette=(M_RCLAY, M_RSLATE, M_RBROWN),
            has_balcony=True,
            has_shop=(is_south and idx % 3 == 0),
            max_floors=6 if o["h_max"] >= 20.0 else 4,
            skirt=8.5,
        )
    print(f"[BUILD] {stem}: Museum fuer Sepulkralkultur + Weinbergterrassen + {len(cands)} Suedstadt/Weinberg buildings")
    return export_w49_glb(ab, mats, "KasselSuedstadtWeinbergSepulkral", stem, jpeg_q=76)


# =============================================================================
# 2. KASSEL-ROTHENDITMOLD / ST. JOSEPH / MARIENKRANKENHAUS / ROTHENBERGSIEDLUNG
# =============================================================================
def build_rothenditmold_st_joseph():
    stem = "kassel_rothenditmold_st_joseph"
    clear_scene()
    mats = make_w49_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "rothenditmold")
    mk = MASKS[stem]
    rng = random.Random(4902)

    # --- HERO 1: Kath. Kirche St. Joseph (Marburger Strasse 89) ---
    # Exact HVBG: Tower (5433.6, -8527.8, 7x7, h=31.5), Nave (5437.5, -8544.5, deg=151.1)
    lr_ch = LocalRot(fr, 5437.5, -8544.5, 61.1)  # u along church nave length (NNW-SSE), v perpendicular
    cy_min, _, cy_avg = lr_ch.min_max_h(-20.0, 20.0, -10.0, 10.0)
    yb = cy_avg

    # Main Hall Basilica Nave (u=-17..+15, v=-8.2..+8.2, eave=11.5m, ridge=18.2m)
    lr_ch.box(ab, -17.0, 15.0, -8.2, 8.2, cy_min - 7.0, yb + 2.4, M_SAND, M_CONC, 4.0)
    lr_ch.box(ab, -17.0, 15.0, -8.2, 8.2, yb + 2.35, yb + 11.6, M_CREAM, M_RSLATE, 4.2)
    add_gabled_roof(ab, lr_ch, 16.0, 8.2, yb + 11.6, 6.8, M_RSLATE, M_CREAM, 0.55, uc=-1.0, vc=0.0)
    # Lower side aisle lean-to bays & stepped sandstone buttresses
    for v_s in (-9.6, 9.6):
        v0, v1 = (v_s - 1.4, -8.2) if v_s < 0 else (8.2, v_s + 1.4)
        lr_ch.box(ab, -14.0, 12.0, v0, v1, cy_min - 6.0, yb + 5.8, M_BRICK, M_RSLATE, 4.0)
    for bu in (-12.0, -6.0, 0.0, 6.0, 11.5):
        lr_ch.box(ab, bu - 0.55, bu + 0.55, -8.85, -8.15, cy_min - 5.0, yb + 11.2, M_SAND, M_SAND, 3.0)
        lr_ch.box(ab, bu - 0.55, bu + 0.55,   8.15,  8.85, cy_min - 5.0, yb + 11.2, M_SAND, M_SAND, 3.0)
        add_recessed_window(ab, lr_ch, "N", bu + 2.6, yb + 5.2, yb + 10.2, 1.55, -8.2, M_SAND, M_GLASS, M_SAND, 0.28, fast=False)
        add_recessed_window(ab, lr_ch, "S", bu + 2.6, yb + 5.2, yb + 10.2, 1.55,  8.2, M_SAND, M_GLASS, M_SAND, 0.28, fast=False)
    # Recessed sandstone entrance portal + choir apse
    lr_ch.box(ab, 15.0, 18.8, -5.5, 5.5, cy_min - 6.0, yb + 10.4, M_SAND, M_RSLATE, 3.8)
    add_hipped_roof(ab, lr_ch, 1.9, 5.5, yb + 10.4, 3.4, M_RSLATE, 1.2, 0.35, uc=16.9, vc=0.0)
    lr_ch.box(ab, -17.6, -17.0, -3.2, 3.2, yb, yb + 5.2, M_SAND, M_SAND, 3.0)
    add_recessed_window(ab, lr_ch, "W", 0.0, yb + 0.2, yb + 3.8, 2.8, -17.4, M_DARK, M_GLASS, M_SAND, 0.32, fast=False)
    # West gable architectural relief: triple tall recessed lancet windows + circular rose window!
    for wv in (-3.2, 0.0, 3.2):
        add_recessed_window(ab, lr_ch, "W", wv, yb + 8.0, yb + 12.2, 1.45, -17.0, M_SAND, M_GLASS, M_SAND, 0.28, fast=False)
    rw_c = lr_ch.pt(-17.05, 0.0, yb + 14.6)
    ab.add_textured_cyl(rw_c + lr_ch.eu * 0.12, rw_c - lr_ch.eu * 0.22, 1.55, 1.55, 16, M_SAND, M_GLASS, 2.0, smooth=True, cap_top=True)
    add_sign_plate(ab, lr_ch.pt(-17.65, 0.0, yb + 6.4), -lr_ch.eu, lr_ch.ez, 4.0, 2.2, "st_joseph", M_ATLAS, M_DARK)

    # Tall 31.5 m Bell Tower at exact HVBG tower position (5433.6, -8527.8)
    lr_tw = LocalRot(fr, 5433.6, -8527.8, 61.1)
    ty = terrain_h(5433.6, -8527.8, "rothenditmold")
    lr_tw.box(ab, -3.7, 3.7, -3.7, 3.7, ty - 7.0, ty + 4.5, M_SAND, M_SAND, 3.5)
    lr_tw.box(ab, -3.55, 3.55, -3.55, 3.55, ty + 4.4, ty + 23.8, M_BRICK, M_RSLATE, 3.8)
    # Sandstone corner quoins + cornice
    for cu in (-3.62, 3.62):
        for cv in (-3.62, 3.62):
            lr_tw.box(ab, cu - 0.32, cu + 0.32, cv - 0.32, cv + 0.32, ty + 4.4, ty + 23.8, M_SAND, M_SAND, 3.0)
    lr_tw.box(ab, -3.85, 3.85, -3.85, 3.85, ty + 23.6, ty + 24.3, M_SAND, M_RSLATE, 3.0)
    # Belfry louvers (y=17.0..20.5) & 4 gilded dark-blue tower clocks ABOVE louvers (y=21.0..23.2)!
    for face, coord, nv in [("N", -3.55, -lr_tw.ev), ("S", 3.55, lr_tw.ev), ("E", 3.55, lr_tw.eu), ("W", -3.55, -lr_tw.eu)]:
        add_recessed_window(ab, lr_tw, face, -1.05, ty + 16.8, ty + 20.4, 1.35, coord, M_SAND, M_DARK, M_SAND, 0.26, fast=True)
        add_recessed_window(ab, lr_tw, face,  1.05, ty + 16.8, ty + 20.4, 1.35, coord, M_SAND, M_DARK, M_SAND, 0.26, fast=True)
        add_sign_plate(ab, lr_tw.pt(0.0, 0.0, ty + 22.1) + nv * 3.60, nv, lr_tw.ez, 2.2, 2.2, "clock_blue", M_ATLAS, M_DARK)
    # Steep dark-slate pyramidal spire (y=24.3..33.8) + golden cross finial!
    p_apex = lr_tw.pt(0.0, 0.0, ty + 33.8)
    sp_c = [lr_tw.pt(-3.75, -3.75, ty + 24.3), lr_tw.pt(3.75, -3.75, ty + 24.3),
            lr_tw.pt(3.75, 3.75, ty + 24.3), lr_tw.pt(-3.75, 3.75, ty + 24.3)]
    for i in range(4):
        j = (i + 1) % 4
        ab.add_tri(sp_c[i], sp_c[j], p_apex, [(0, 0), (2.2, 0), (1.1, 3.5)], M_RSLATE)
    ab.add_textured_cyl(lr_tw.pt(0, 0, ty + 33.6), lr_tw.pt(0, 0, ty + 36.2), 0.10, 0.06, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr_tw.pt(-0.65, 0, ty + 35.4), lr_tw.pt(0.65, 0, ty + 35.4), 0.12, 0.14, M_GOLD)

    # --- HERO 2: Marienkrankenhaus Kassel (Marburger Strasse 85) ---
    # Main hospital wings matching exact HVBG (5513.7,-8463.7), (5460.7,-8427.5), (5471.2,-8378.0), deg=77.2
    lr_mk = LocalRot(fr, 5482.0, -8435.0, -12.8)
    my_min, _, my_avg = lr_mk.min_max_h(-35.0, 48.0, -45.0, 62.0)
    myb = my_avg
    # North main clinical wing (u = -24..+38, v = -38..-20, 6 floors + slate hipped roof)
    lr_mk.box(ab, -24.0, 38.0, -38.0, -20.0, my_min - 7.5, myb + 3.0, M_DBRICK, M_CONC, 4.0)
    lr_mk.box(ab, -24.0, 38.0, -38.0, -20.0, myb + 2.95, myb + 19.2, M_CREAM, M_RSLATE, 4.5)
    add_hipped_roof(ab, lr_mk, 31.0, 9.0, myb + 19.2, 4.8, M_RSLATE, 5.5, 0.50, uc=7.0, vc=-29.0)
    # Central connecting pavilion + South-West wing + rooftop PV solar array (visible on satellite!)
    lr_mk.box(ab, -32.0, 12.0, -20.0, 18.0, my_min - 7.5, myb + 2.8, M_DBRICK, M_CONC, 4.0)
    lr_mk.box(ab, -32.0, 12.0, -20.0, 18.0, myb + 2.75, myb + 15.8, M_WHITE, M_RSLATE, 4.5)
    add_hipped_roof(ab, lr_mk, 22.0, 19.0, myb + 15.8, 3.8, M_RSLATE, 7.0, 0.45, uc=-10.0, vc=-1.0)
    # South hospital wing (u = -24..+12, v = 35..60, flat roof with crisp PV solar arrays!)
    lr_mk.box(ab, -24.0, 12.0, 35.0, 60.0, my_min - 7.5, myb + 15.5, M_CREAM, M_CONC, 4.5)
    lr_mk.box(ab, -24.2, 12.2, 34.8, 60.2, myb + 15.5, myb + 16.2, M_ZINC, M_RSLATE, 4.0)
    for pu in (-18.0, -7.0, 4.0):
        lr_mk.box(ab, pu - 4.2, pu + 4.2, 39.0, 56.0, myb + 16.2, myb + 16.55, M_DARK, M_SOLAR, 3.8)
    # Orderly recessed hospital window rows on ALL THREE wings (4-sided!) + glazed entrance canopy
    for fl in range(5):
        wy = myb + 3.8 + fl * 3.0
        for ku in range(9):
            up = -20.0 + ku * 6.8
            add_recessed_window(ab, lr_mk, "N", up, wy, wy + 1.65, 2.2, -38.0, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
            add_recessed_window(ab, lr_mk, "S", up, wy, wy + 1.65, 2.2, -20.0, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
        for vp in (-33.0, -25.0):
            add_recessed_window(ab, lr_mk, "E", vp, wy, wy + 1.65, 2.1, 38.0, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
            add_recessed_window(ab, lr_mk, "W", vp, wy, wy + 1.65, 2.1, -24.0, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
    # Central connecting wing 4-sided hospital windows (4 floors)
    for fl in range(4):
        wy = myb + 3.5 + fl * 3.0
        for ku in range(6):
            up = -27.5 + ku * 7.0
            add_recessed_window(ab, lr_mk, "S", up, wy, wy + 1.60, 2.2, 18.0, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
        for kv in range(5):
            vp = -14.0 + kv * 7.0
            add_recessed_window(ab, lr_mk, "W", vp, wy, wy + 1.60, 2.2, -32.0, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
            add_recessed_window(ab, lr_mk, "E", vp, wy, wy + 1.60, 2.2,  12.0, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
    # South PV hospital wing 4-sided windows (4 floors)
    for fl in range(4):
        wy = myb + 3.4 + fl * 3.0
        for ku in range(5):
            up = -20.0 + ku * 7.0
            add_recessed_window(ab, lr_mk, "S", up, wy, wy + 1.60, 2.2, 60.0, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
            add_recessed_window(ab, lr_mk, "N", up, wy, wy + 1.60, 2.2, 35.0, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
        for kv in range(3):
            vp = 40.0 + kv * 7.5
            add_recessed_window(ab, lr_mk, "W", vp, wy, wy + 1.60, 2.2, -24.0, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
            add_recessed_window(ab, lr_mk, "E", vp, wy, wy + 1.60, 2.2,  12.0, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
    # Modern glazed hospital main entrance portico + crisp MARIENKRANKENHAUS sign (shifted clear of St. Joseph tower!)
    lr_mk.box(ab, -10.0, 10.0, -42.5, -38.0, myb + 3.8, myb + 4.35, M_ZINC, M_ZINC, 3.0)
    for pu in (-9.2, 9.2):
        ab.add_textured_cyl(lr_mk.pt(pu, -41.8, my_min - 2.0), lr_mk.pt(pu, -41.8, myb + 3.8), 0.24, 0.24, 8, M_DARK, M_DARK)
    add_recessed_window(ab, lr_mk, "N", 0.0, myb + 0.1, myb + 3.4, 8.5, -38.0, M_DARK, M_GLASS, M_CONC, 0.30, fast=False)
    add_sign_plate(ab, lr_mk.pt(14.0, -38.18, myb + 17.6), -lr_mk.ev, lr_mk.ez, 13.0, 2.6, "marien", M_ATLAS, M_DARK)

    # --- HERO 3 & SURROUNDING QUARTER: 1929-1931 Otto Haesler Rothenbergsiedlung (Bauhaus!) + Marburger Str. ---
    cands = []
    for o in ALL_OBBS["rothenditmold"]:
        if not (mk["minX"] + 4 <= o["cx"] <= mk["maxX"] - 4 and mk["minZ"] + 4 <= o["cz"] <= mk["maxZ"] - 4):
            continue
        if o["area"] < 48.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        # Exclude St. Joseph church & tower
        cu, cv = lr_ch.inv_uv(o["cx"], o["cz"])
        if abs(cu) < 22.0 + br and abs(cv) < 12.5 + br:
            continue
        if math.hypot(o["cx"] - 5433.6, o["cz"] + 8527.8) < 11.0 + br:
            continue
        # Exclude Marienkrankenhaus multi-wing footprint
        mu, mv = lr_mk.inv_uv(o["cx"], o["cz"])
        if (-36.0 - br < mu < 42.0 + br) and (-42.0 - br < mv < 64.0 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.2)[:44]
    bauhaus_cnt = 0
    for idx, o in enumerate(cands):
        # Elongated Zeilenbau rows in Rothenbergsiedlung -> Bauhaus white cubist with frosted-glass Treppenhaus-Erker!
        aspect = max(o["lu"], o["lv"]) / max(1.0, min(o["lu"], o["lv"]))
        if aspect >= 1.85 and o["area"] >= 110.0 and (idx % 2 == 0 or o["cx"] >= 5500.0):
            add_bauhaus_zeilenbau(ab, fr, o, skirt=6.5)
            bauhaus_cnt += 1
        else:
            add_kassel_urban_block(
                ab, fr, o, rng,
                palette=(M_WHITE, M_CREAM, M_OCHRE, M_BRICK),
                roof_palette=(M_RCLAY, M_RBROWN, M_RSLATE),
                has_balcony=True,
                has_shop=False,
                max_floors=4,
                skirt=6.5,
            )
    # Heritage plaque for Otto Haesler's Rothenbergsiedlung along Am Rothenberg courtyard edge
    ph = terrain_h(5525.0, -8550.0, "rothenditmold")
    ab.add_textured_cyl(fr.pt(5523.4, -8550.0, ph - 1.5), fr.pt(5523.4, -8550.0, ph + 2.8), 0.08, 0.08, 8, M_DARK, M_DARK)
    ab.add_textured_cyl(fr.pt(5526.6, -8550.0, ph - 1.5), fr.pt(5526.6, -8550.0, ph + 2.8), 0.08, 0.08, 8, M_DARK, M_DARK)
    add_sign_plate(ab, fr.pt(5525.0, -8550.0, ph + 2.1), Vector((0, 1, 0)), Vector((0, 0, 1)), 3.6, 1.5, "rothenberg", M_ATLAS, M_DARK)

    print(f"[BUILD] {stem}: St. Joseph + Marienkrankenhaus + {bauhaus_cnt} Bauhaus Zeilenbau + {len(cands)-bauhaus_cnt} blocks")
    return export_w49_glb(ab, mats, "KasselRothenditmoldStJoseph", stem, jpeg_q=76)


# =============================================================================
# 3. KASSEL-FASANENHOF / 1957 EV. ERLOESERKIRCHE & GARTENSTADT
# =============================================================================
def build_fasanenhof_erloeserkirche():
    stem = "kassel_fasanenhof_erloeserkirche"
    clear_scene()
    mats = make_w49_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "fasanenhof")
    mk = MASKS[stem]
    rng = random.Random(4903)

    # --- HERO 1: 1957 Ev. Erloeserkirche Fasanenhof (1:1 Wikimedia photo 06_wiki_fasanenhof_kirche_1.jpg!) ---
    # Exact HVBG: Nave (7620.7, -8821.0, 25.7m E-W x 16.5m N-S, h=21.3m), Tower (7637.2, -8821.5, 7.3x8.8m, h=31.8m)
    lr_ec = LocalRot(fr, 7621.0, -8821.2, -1.5)
    ey_min, _, ey_avg = lr_ec.min_max_h(-15.0, 22.0, -10.0, 10.0)
    yb = ey_avg

    # Dark sandstone plinth + crisp bright-white plastered nave (u = -13.0..+12.8, v = -8.2..+8.2, eave = 9.4m)
    lr_ec.box(ab, -13.0, 12.8, -8.2, 8.2, ey_min - 6.5, yb + 1.15, M_SAND, M_CONC, 3.6)
    lr_ec.box(ab, -13.0, 12.8, -8.2, 8.2, yb + 1.10, yb + 9.4, M_WHITE, M_RSLATE, 4.5)
    # Steep dark-anthracite tiled gable roof (ridge = +21.0m, matching 21.3m HVBG!)
    add_gabled_roof(ab, lr_ec, 12.9, 8.2, yb + 9.4, 11.4, M_RSLATE, M_WHITE, 0.55, uc=-0.1, vc=0.0)

    # ICONIC 3 VERTICAL BLACK PV SOLAR STRIPS ON SOUTH ROOF SLOPE (+v slope, 1:1 from Wikimedia photo & satellite!)
    # South roof slope goes from (v = +8.75, y = yb + 9.4) up to (v = 0.0, y = yb + 20.8)
    s_slope_n = Vector((0.0, -11.4, 8.75)).normalized()  # normal pointing outward in (v, y) -> compute exact 3D points!
    def roof_south_pt(u, t_frac, lift=0.14):
        # t_frac in [0..1] from eave (v=+8.55, y=yb+9.6) to ridge (v=0.0, y=yb+20.8)
        v = 8.55 * (1.0 - t_frac)
        y = (yb + 9.6) + 11.2 * t_frac
        p = lr_ec.pt(u, v, y)
        # Outward normal of south roof slope: (+ev * 11.2 + ez * 8.55).normalized()
        n_out = (lr_ec.ev * 11.2 + lr_ec.ez * 8.55).normalized()
        return p + n_out * lift

    for (su0, su1) in [(-9.8, -4.6), (-3.8, 1.4), (2.2, 7.4)]:
        q00 = roof_south_pt(su0, 0.14); q10 = roof_south_pt(su1, 0.14)
        q11 = roof_south_pt(su1, 0.86); q01 = roof_south_pt(su0, 0.86)
        ab.add_quad(q00, q10, q11, q01, [(0, 0), (1.8, 0), (1.8, 2.8), (0, 2.8)], M_SOLAR)
    # Small brick ridge chimney at west end (visible in Wikimedia photo!)
    lr_ec.box(ab, -12.4, -11.3, 1.2, 2.3, yb + 18.0, yb + 21.8, M_DBRICK, M_CONC, 2.0)

    # 4 Tall narrow recessed arched-top cream-framed nave windows + circular oculus near tower on BOTH flanks!
    for wu in (-9.6, -4.6, 0.4, 5.4):
        add_recessed_window(ab, lr_ec, "S", wu, yb + 2.2, yb + 7.8, 1.35, 8.2, M_WHITE, M_GLASS, M_SAND, 0.24, fast=False)
        add_recessed_window(ab, lr_ec, "N", wu, yb + 2.2, yb + 7.8, 1.35, -8.2, M_WHITE, M_GLASS, M_SAND, 0.24, fast=False)
    # Circular oculus window near East Tower (u = +10.2, y = yb + 6.4)
    for v_sign in (-1.0, 1.0):
        oc = lr_ec.pt(10.2, v_sign * 8.24, yb + 6.4)
        n_v = lr_ec.ev * v_sign
        ab.add_textured_cyl(oc - n_v * 0.12, oc + n_v * 0.14, 0.85, 0.85, 14, M_SAND, M_GLASS, 2.0, smooth=True, cap_top=True)

    # Hipped Western Vestry Annex (visible left side of Wikimedia photo!)
    lr_ec.box(ab, -17.5, -13.0, -4.2, 4.2, ey_min - 5.0, yb + 4.4, M_WHITE, M_RSLATE, 3.6)
    add_hipped_roof(ab, lr_ec, 2.3, 4.2, yb + 4.4, 3.0, M_RSLATE, 0.9, 0.35, uc=-15.25, vc=0.0)

    # Twin Flanking East-Tower Vestibule Wings (exact HVBG: 7636.4,-8815.1 & 7636.1,-8827.8)
    for vc_wing in (-6.4, 6.4):
        lr_ec.box(ab, 12.6, 19.6, vc_wing - 2.3, vc_wing + 2.3, ey_min - 6.0, yb + 9.4, M_WHITE, M_RSLATE, 4.0)
        # Steep lean-to dark-slate roof sloping outward from tower
        v_in = -4.2 if vc_wing < 0 else 4.2
        v_out = -8.8 if vc_wing < 0 else 8.8
        p0 = lr_ec.pt(12.4, v_out, yb + 9.3); p1 = lr_ec.pt(19.9, v_out, yb + 9.3)
        p2 = lr_ec.pt(19.9, v_in, yb + 14.2); p3 = lr_ec.pt(12.4, v_in, yb + 14.2)
        if vc_wing > 0:
            ab.add_quad(p1, p0, p3, p2, [(0, 0), (2.2, 0), (2.2, 1.8), (0, 1.8)], M_RSLATE)
        else:
            ab.add_quad(p0, p1, p2, p3, [(0, 0), (2.2, 0), (2.2, 1.8), (0, 1.8)], M_RSLATE)

    # Square 31.8 m Bright-White East Bell Tower (u = +12.6..+19.8, v = -4.3..+4.3, eave = +22.2m, spire = +33.4m!)
    lr_ec.box(ab, 12.6, 19.8, -4.3, 4.3, ey_min - 6.5, yb + 1.15, M_SAND, M_CONC, 3.6)
    lr_ec.box(ab, 12.6, 19.8, -4.3, 4.3, yb + 1.10, yb + 22.2, M_WHITE, M_RSLATE, 4.2)
    # Recessed East entrance portal on tower front + sign plaque
    add_recessed_window(ab, lr_ec, "E", 0.0, yb + 0.2, yb + 3.6, 2.8, 19.8, M_SAND, M_DARK, M_SAND, 0.34, fast=False)
    add_sign_plate(ab, lr_ec.pt(19.88, 0.0, yb + 5.8), lr_ec.eu, lr_ec.ez, 4.8, 1.8, "erloeser", M_ATLAS, M_DARK)

    # Tall Narrow Louvered Bell Slit + Exterior Cantilevered Steel Balcony + Open Golden-Skeleton Clock (1:1 Wikimedia photo!)
    for face, coord, nv, clk_u in [("S", 4.3, lr_ec.ev, 18.0), ("N", -4.3, -lr_ec.ev, 18.0)]:
        add_recessed_window(ab, lr_ec, face, 15.8, yb + 14.8, yb + 20.4, 1.35, coord, M_SAND, M_RBROWN, M_CONC, 0.28, fast=True)
        # Exterior steel balcony slab + railing right at base of louver (1:1 from photo!)
        sv0, sv1 = (4.3, 5.15) if face == "S" else (-5.15, -4.3)
        lr_ec.box(ab, 14.0, 17.6, sv0, sv1, yb + 14.55, yb + 14.78, M_CONC, M_CONC, 2.0)
        rv = 5.10 if face == "S" else -5.10
        ab.add_beam(lr_ec.pt(14.0, rv, yb + 15.85), lr_ec.pt(17.6, rv, yb + 15.85), 0.06, 0.06, M_DARK)
        for bu in (14.1, 15.0, 15.8, 16.6, 17.5):
            ab.add_beam(lr_ec.pt(bu, rv, yb + 14.78), lr_ec.pt(bu, rv, yb + 15.85), 0.05, 0.05, M_DARK)
        # Open golden-skeleton clock dial mounted beside the louver!
        add_sign_plate(ab, lr_ec.pt(clk_u, coord + (0.06 if face == "S" else -0.06), yb + 19.2), nv, lr_ec.ez, 2.45, 2.45, "clock_open", M_ATLAS, M_WHITE, thick=0.05)
    # East face louver + clock
    add_recessed_window(ab, lr_ec, "E", 0.0, yb + 14.8, yb + 20.4, 1.35, 19.8, M_SAND, M_RBROWN, M_CONC, 0.28, fast=True)
    add_sign_plate(ab, lr_ec.pt(19.86, 2.4, yb + 19.2), lr_ec.eu, lr_ec.ez, 2.3, 2.3, "clock_open", M_ATLAS, M_WHITE, thick=0.05)

    # Steep Dark-Anthracite Pyramidal Zeltdach Spire (y=22.2..33.4) + Verdigris-Copper Orb & Slender Finial!
    t_apex = lr_ec.pt(16.2, 0.0, yb + 33.4)
    tc_pts = [lr_ec.pt(12.2, -4.7, yb + 22.2), lr_ec.pt(20.2, -4.7, yb + 22.2),
              lr_ec.pt(20.2,  4.7, yb + 22.2), lr_ec.pt(12.2,  4.7, yb + 22.2)]
    for i in range(4):
        j = (i + 1) % 4
        ab.add_tri(tc_pts[i], tc_pts[j], t_apex, [(0, 0), (2.4, 0), (1.2, 3.8)], M_RSLATE)
    # Verdigris-copper orb + slender finial rod (visible in Wikimedia photo!)
    ab.add_lathe(lr_ec.pt(16.2, 0.0, yb + 33.2), [(0.08, 0.0), (0.38, 0.35), (0.44, 0.65), (0.36, 0.95), (0.08, 1.25)], 12, M_COPPER, 1.5, smooth=True)
    ab.add_textured_cyl(lr_ec.pt(16.2, 0.0, yb + 34.4), lr_ec.pt(16.2, 0.0, yb + 36.6), 0.06, 0.03, 8, M_COPPER, M_COPPER)

    # Parish Hall (Gemeindehaus) directly North of Nave at exact HVBG (7614.1, -8841.9, 25.5x13.5m, deg=88.4)
    lr_gh = LocalRot(fr, 7614.1, -8841.9, 88.4)
    gy_min, _, gy_avg = lr_gh.min_max_h(-12.8, 12.8, -6.8, 6.8)
    lr_gh.box(ab, -12.8, 12.8, -6.8, 6.8, gy_min - 5.5, gy_avg + 1.2, M_SAND, M_CONC, 3.8)
    lr_gh.box(ab, -12.8, 12.8, -6.8, 6.8, gy_avg + 1.15, gy_avg + 6.8, M_CREAM, M_RBROWN, 4.2)
    add_gabled_roof(ab, lr_gh, 12.8, 6.8, gy_avg + 6.8, 5.2, M_RBROWN, M_CREAM, 0.50)
    for ku in range(5):
        up = -9.6 + ku * 4.8
        add_recessed_window(ab, lr_gh, "S", up, gy_avg + 2.0, gy_avg + 4.8, 2.0, 6.8, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
        add_recessed_window(ab, lr_gh, "N", up, gy_avg + 2.0, gy_avg + 4.8, 2.0, -6.8, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
    add_recessed_window(ab, lr_gh, "E", 0.0, gy_avg + 2.0, gy_avg + 4.8, 2.2, 12.8, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
    add_recessed_window(ab, lr_gh, "W", 0.0, gy_avg + 2.0, gy_avg + 4.8, 2.2, -12.8, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)

    # Fasanenhof Gartenstadt welcome plaque along Chamissostrasse green edge (strictly inside park!)
    fp_y = terrain_h(7646.0, -8806.0, "fasanenhof")
    ab.add_textured_cyl(fr.pt(7644.6, -8806.0, fp_y - 1.5), fr.pt(7644.6, -8806.0, fp_y + 2.6), 0.08, 0.08, 8, M_DARK, M_DARK)
    ab.add_textured_cyl(fr.pt(7647.4, -8806.0, fp_y - 1.5), fr.pt(7647.4, -8806.0, fp_y + 2.6), 0.08, 0.08, 8, M_DARK, M_DARK)
    add_sign_plate(ab, fr.pt(7646.0, -8806.0, fp_y + 1.95), Vector((0, -1, 0)), Vector((0, 0, 1)), 3.0, 1.5, "fasanenhof", M_ATLAS, M_DARK)

    # --- SURROUNDING GARTENSTADT FASANENHOF QUARTER (Chamissostrasse / Moerikestrasse) ---
    cands = []
    for o in ALL_OBBS["fasanenhof"]:
        if not (mk["minX"] + 4 <= o["cx"] <= mk["maxX"] - 4 and mk["minZ"] + 4 <= o["cz"] <= mk["maxZ"] - 4):
            continue
        if o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        # Exclude Erloeserkirche + Tower + Gemeindehaus via oriented-rectangle checks
        eu, ev = lr_ec.inv_uv(o["cx"], o["cz"])
        if (-19.5 - br < eu < 21.5 + br) and (-10.5 - br < ev < 10.5 + br):
            continue
        gu, gv = lr_gh.inv_uv(o["cx"], o["cz"])
        if abs(gu) < 14.5 + br and abs(gv) < 8.5 + br:
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:48]
    for o in cands:
        add_kassel_urban_block(
            ab, fr, o, rng,
            palette=(M_CREAM, M_WHITE, M_OCHRE, M_SAGE, M_ROSE),
            roof_palette=(M_RCLAY, M_RBROWN, M_RSLATE),
            has_balcony=True,
            has_shop=False,
            max_floors=3,
            skirt=6.0,
        )
    print(f"[BUILD] {stem}: 1957 Ev. Erloeserkirche + Gemeindehaus + {len(cands)} Gartenstadt Fasanenhof buildings")
    return export_w49_glb(ab, mats, "KasselFasanenhofErloeserkirche", stem, jpeg_q=76)


if __name__ == "__main__":
    print("=== BUILDING WAVE 49 KASSEL INNER-CITY LANDMARKS ===")
    r1 = build_suedstadt_weinberg()
    r2 = build_rothenditmold_st_joseph()
    r3 = build_fasanenhof_erloeserkirche()
    print("=== WAVE 49 BUILD SUMMARY ===")
    for nm, (tr, kb) in [
        ("kassel_suedstadt_weinberg_sepulkral", r1),
        ("kassel_rothenditmold_st_joseph",      r2),
        ("kassel_fasanenhof_erloeserkirche",    r3),
    ]:
        print(f"  {nm:42s}: {tr:6d} tris | {kb:7.1f} KB ({kb/1024:.2f} MB)")
