#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 57 Hero Architectural Builder — Werra, Fulda & Eder Historic Valley Corridors:
  1. wehretal_reichensachsen_kirche.glb
       - Towering 58.8 m Ev. Kirche Reichensachsen (medieval sandstone tower + octagonal lantern & soaring slate spire,
         broad Baroque red-clay hipped-roof sandstone/ochre nave, cobbled church square & B 27/B 452 Steinweg Fachwerk)
  2. ludwigsau_friedlos_fuldatal.glb
       - 32.8 m Ev. Kirche Friedlos (stone & ochre hilltop church overlooking B 27 Fulda Valley, octagonal slate belfry
         & steep spire, yellow B 27 Bad Hersfeld/Bebra directional sign, Fulda-valley Fachwerk cluster)
  3. melsungen_roehrenfurth_kirche.glb
       - Ev. Kirche Roehrenfurth (classic stone-and-Fachwerk Fulda-loop church with clay gable roof & octagonal slate
         Dachreiter ridge bell-turret + onion cap, yellow B 83 sign, Fulda-bend Fachwerk farmhouses)
  4. fritzlar_geismar_donareiche_kirche.glb
       - 1:1 Ev. St. Martinskirche Geismar (723 AD Donareiche Site! Massive circular-bastion fortified red-sandstone
         Wehrmauer ring wall, medieval quarry-stone choir tower with white-dial square clock & two-stage curved Baroque
         dark-slate dome, Bonifatius-Donareiche 723 AD commemorative stone monolith & Schwalm-Eder Fachwerk village)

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

from wave57_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_WHITE, M_CREAM, M_OCHRE, M_ROSE, M_REDFORT, M_FIELDST, M_SAND,
    M_FW_DARK, M_FW_CRIM, M_RSLATE, M_RCLAY, M_RBROWN, M_COBBLE,
    M_GLASS, M_DARK, M_TIMBER, M_COPPER, M_GOLD, M_CONC, M_ATLAS,
    clear_scene, make_w57_materials, ArchBuilder, LocalFrame, LocalRot,
    terrain_h, add_recessed_window, add_sign_plate, add_gabled_roof, add_hipped_roof,
    add_hessian_village_house, export_w57_glb,
)

with open(OBBS_JSON, "r") as _of:
    ALL_OBBS = json.load(_of)


def dedup_obbs(obbs, min_dist=6.2):
    out = []
    for o in sorted(obbs, key=lambda x: -x["area"]):
        if all(math.hypot(o["cx"] - p["cx"], o["cz"] - p["cz"]) >= min_dist for p in out):
            out.append(o)
    return out


# =============================================================================
# 1. WEHRETAL-REICHENSACHSEN — 58.8 m EV. KIRCHE REICHENSACHSEN & STEINWEG
# =============================================================================
def build_reichensachsen():
    stem = "wehretal_reichensachsen_kirche"
    clear_scene()
    mats = make_w57_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "reichensachsen")
    mk = MASKS[stem]
    rng = random.Random(5701)

    # Exact HVBG: Tower (41580.3, 10780.2, 8.2x6.7, h=58.8m!), Nave (41592.6, 10781.9, 18.3x14.9, deg=4.3, h=22.7m!)
    lr = LocalRot(fr, 41592.6, 10781.9, 4.3)
    y_min, _, y_avg = lr.min_max_h(-16.0, 12.0, -9.0, 9.0)
    yb = max(y_avg, terrain_h(41580.3, 10780.2, "reichensachsen") - 0.2)

    # Broad Baroque Sandstone & Ochre Nave with steep RED-CLAY HIPPED ROOF (matching 01b_sat_reichensachsen_kirche_z18.png!)
    lr.box(ab, -9.0, 9.6, -7.6, 7.6, y_min - 5.5, yb + 2.2, M_SAND, M_CONC, 3.8)
    lr.box(ab, -9.0, 9.6, -7.6, 7.6, yb + 2.15, yb + 12.6, M_CREAM, M_RCLAY, 4.2)
    # Sandstone corner pilasters + eaves cornice
    for cu in (-9.06, 9.66):
        for cv in (-7.66, 7.66):
            lr.box(ab, cu - 0.35, cu + 0.35, cv - 0.35, cv + 0.35, yb + 2.15, yb + 12.6, M_SAND, M_SAND, 3.0)
    add_hipped_roof(ab, lr, 9.3, 7.6, yb + 12.6, 9.8, M_RCLAY, 4.2, 0.55, uc=0.3, vc=0.0)
    # Tall baroque arched/rectangular nave windows along South & North + East choir
    for wu in (-5.6, -1.2, 3.2, 7.0):
        add_recessed_window(ab, lr, "S", wu, yb + 3.2, yb + 10.2, 1.75, 7.6, M_SAND, M_GLASS, M_SAND, 0.28, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 3.2, yb + 10.2, 1.75, -7.6, M_SAND, M_GLASS, M_SAND, 0.28, fast=False)
    for wv in (-3.2, 3.2):
        add_recessed_window(ab, lr, "E", wv, yb + 3.2, yb + 10.2, 1.65, 9.6, M_SAND, M_GLASS, M_SAND, 0.28, fast=False)

    # TOWERING 58.8 m WEST TOWER (u = -16.2..-9.0, v = -4.2..+4.2)
    tw_u = -12.6
    lr.box(ab, -16.2, -9.0, -4.2, 4.2, y_min - 5.5, yb + 28.5, M_SAND, M_RSLATE, 4.0)
    for cu in (-16.28, -8.92):
        for cv in (-4.28, 4.28):
            lr.box(ab, cu - 0.36, cu + 0.36, cv - 0.36, cv + 0.36, yb, yb + 28.5, M_REDFORT, M_REDFORT, 3.2)
    # Recessed stone West Portal + EV. KIRCHE REICHENSACHSEN plaque
    lr.box(ab, -16.5, -16.2, -1.9, 1.9, yb, yb + 4.4, M_REDFORT, M_REDFORT, 2.8)
    add_recessed_window(ab, lr, "W", 0.0, yb + 0.1, yb + 3.8, 2.4, -16.3, M_REDFORT, M_TIMBER, M_REDFORT, 0.34, fast=False)
    add_sign_plate(ab, lr.pt(-16.55, 0.0, yb + 6.4), -lr.eu, lr.ez, 5.2, 1.9, "reichensachsen", M_ATLAS, M_DARK)

    # Upper sandstone belfry louvers + 4 gilded dark-blue tower clocks (yb+21..27)
    for face, coord, nv in [("S", 4.2, lr.ev), ("N", -4.2, -lr.ev), ("W", -16.2, -lr.eu), ("E", -9.0, lr.eu)]:
        pos_c = tw_u if face in ("S", "N") else 0.0
        add_recessed_window(ab, lr, face, pos_c, yb + 19.5, yb + 23.6, 1.75, coord, M_REDFORT, M_DARK, M_REDFORT, 0.28, fast=True)
        add_sign_plate(ab, lr.pt(tw_u, 0.0, yb + 26.0) + nv * (4.26 if face in ("S", "N") else 3.66), nv, lr.ez, 2.4, 2.4, "clock_dark", M_ATLAS, M_DARK)

    # Soaring Octagonal Slate Lantern + Twin-Stage Welsche Haube + Slender Needle Spire reaching 57.5 m (matching 58.8 m HVBG!)
    lr.box(ab, -16.5, -8.7, -4.5, 4.5, yb + 28.3, yb + 29.0, M_REDFORT, M_RSLATE, 3.0)
    tw_c = lr.pt(tw_u, 0.0, yb + 29.0)
    # Flared slate transition + octagonal lantern + baroque dome + towering slender spire!
    prof = [
        (4.45, 0.0), (3.45, 3.2), (3.15, 7.6), (3.35, 8.4),
        (2.85, 10.6), (1.95, 12.2), (1.65, 16.5), (0.95, 21.5), (0.35, 26.5), (0.05, 28.5)
    ]
    ab.add_lathe(tw_c, prof, 8, M_RSLATE, 3.2, smooth=False, phase=math.pi / 8.0)
    ab.add_lathe(lr.pt(tw_u, 0.0, yb + 57.3), [(0.08, 0.0), (0.42, 0.35), (0.48, 0.70), (0.36, 1.05), (0.06, 1.35)], 10, M_GOLD, 1.2, smooth=True)
    ab.add_textured_cyl(lr.pt(tw_u, 0.0, yb + 58.5), lr.pt(tw_u, 0.0, yb + 60.8), 0.08, 0.04, 8, M_GOLD, M_GOLD)

    # Yellow B 27 / B 452 Reichensachsen sign at the south-east edge of the cobbled Kirchplatz
    sy = terrain_h(41606.0, 10802.0, "reichensachsen")
    ab.add_textured_cyl(fr.pt(41604.5, 10802.0, sy - 1.5), fr.pt(41604.5, 10802.0, sy + 3.0), 0.08, 0.08, 8, M_DARK, M_DARK)
    ab.add_textured_cyl(fr.pt(41607.5, 10802.0, sy - 1.5), fr.pt(41607.5, 10802.0, sy + 3.0), 0.08, 0.08, 8, M_DARK, M_DARK)
    add_sign_plate(ab, fr.pt(41606.0, 10802.0, sy + 2.2), Vector((0, -1, 0)), Vector((0, 0, 1)), 3.2, 1.65, "b452", M_ATLAS, M_DARK)

    # Surrounding Werra-Meissner Fachwerk village core along Steinweg (excluding church)
    cands = []
    for o in ALL_OBBS["reichensachsen"]:
        if not (mk["minX"] + 4 <= o["cx"] <= mk["maxX"] - 4 and mk["minZ"] + 4 <= o["cz"] <= mk["maxZ"] - 4):
            continue
        if o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-18.5 - br < cu < 12.0 + br) and (-10.0 - br < cv < 10.0 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 6.8)[:46]
    for o in cands:
        add_hessian_village_house(ab, fr, o, rng, fw_prob=0.65, max_floors=3, skirt=5.5)

    print(f"[BUILD] {stem}: 58.8m Ev. Kirche Reichensachsen + {len(cands)} Werra Fachwerk buildings")
    return export_w57_glb(ab, mats, "WehretalReichensachsenKirche", stem, jpeg_q=76)


# =============================================================================
# 2. LUDWIGSAU-FRIEDLOS — 32.8 m EV. KIRCHE FRIEDLOS & B 27 FULDATAL
# =============================================================================
def build_friedlos():
    stem = "ludwigsau_friedlos_fuldatal"
    clear_scene()
    mats = make_w57_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "friedlos")
    mk = MASKS[stem]
    rng = random.Random(5702)

    # Exact HVBG: Tower (24312.6, 38948.3, 5.3x5.2, h=32.8m), Nave (24314.7, 38939.4, 13.1x13.4, deg=-74.4)
    lr = LocalRot(fr, 24314.5, 38941.0, -74.4)
    y_min, _, y_avg = lr.min_max_h(-12.0, 12.0, -9.0, 9.0)
    yb = max(y_avg, terrain_h(24312.6, 38948.3, "friedlos") - 0.3)

    # Stone & warm-ochre hilltop Nave (u = -4.0..+10.5, v = -6.8..+6.8, eave=9.4m, steep slate gable roof!)
    lr.box(ab, -4.0, 10.5, -6.8, 6.8, y_min - 8.0, yb + 2.4, M_SAND, M_CONC, 3.8)
    lr.box(ab, -4.0, 10.5, -6.8, 6.8, yb + 2.35, yb + 9.6, M_CREAM, M_RSLATE, 4.2)
    add_gabled_roof(ab, lr, 7.25, 6.8, yb + 9.6, 7.4, M_RSLATE, M_CREAM, 0.50, uc=3.25, vc=0.0)
    # Semicircular choir apse at +u end (visible in 02_sat_friedlos_z18.png!)
    ab.add_textured_cyl(lr.pt(10.5, 0.0, y_min - 6.0), lr.pt(10.5, 0.0, yb + 8.6), 4.6, 4.6, 14, M_CREAM, M_RSLATE, 3.6, smooth=True)
    ab.add_textured_cyl(lr.pt(10.5, 0.0, yb + 8.6), lr.pt(10.5, 0.0, yb + 12.2), 4.9, 0.1, 14, M_RSLATE, M_RSLATE, 3.0, smooth=True)
    for wu in (-1.0, 2.5, 6.0, 9.0):
        add_recessed_window(ab, lr, "S", wu, yb + 3.0, yb + 7.8, 1.45, 6.8, M_SAND, M_GLASS, M_SAND, 0.26, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 3.0, yb + 7.8, 1.45, -6.8, M_SAND, M_GLASS, M_SAND, 0.26, fast=False)

    # 32.8 m Fortified Stone Tower with Hessian Slate Belfry & Steep Octagonal Spire (u = -10.2..-4.0, v = -3.1..+3.1)
    tw_u = -7.1
    lr.box(ab, -10.2, -4.0, -3.1, 3.1, y_min - 8.0, yb + 17.6, M_SAND, M_RSLATE, 3.8)
    for cu in (-10.26, -3.94):
        for cv in (-3.16, 3.16):
            lr.box(ab, cu - 0.28, cu + 0.28, cv - 0.28, cv + 0.28, yb, yb + 17.6, M_REDFORT, M_REDFORT, 2.8)
    add_recessed_window(ab, lr, "W", 0.0, yb + 0.2, yb + 3.6, 2.1, -10.2, M_REDFORT, M_TIMBER, M_REDFORT, 0.34, fast=False)
    add_sign_plate(ab, lr.pt(-10.30, 0.0, yb + 5.6), -lr.eu, lr.ez, 4.4, 1.7, "friedlos", M_ATLAS, M_DARK)

    # Slate-clad upper belfry + louvers + 4 gilded dark-blue tower clocks + steep 32.8 m spire!
    lr.box(ab, -10.0, -4.2, -2.95, 2.95, yb + 17.5, yb + 22.8, M_RSLATE, M_RSLATE, 3.4)
    for face, coord, nv in [("S", 2.95, lr.ev), ("N", -2.95, -lr.ev), ("W", -10.0, -lr.eu), ("E", -4.2, lr.eu)]:
        pos_c = tw_u if face in ("S", "N") else 0.0
        add_recessed_window(ab, lr, face, pos_c, yb + 18.0, yb + 20.6, 1.25, coord, M_DARK, M_TIMBER, M_DARK, 0.22, fast=True)
        add_sign_plate(ab, lr.pt(tw_u, 0.0, yb + 21.6) + nv * 3.04, nv, lr.ez, 1.85, 1.85, "clock_dark", M_ATLAS, M_DARK)
    # Steep octagonal spire + golden cross (yb + 22.8..33.4)
    ab.add_lathe(lr.pt(tw_u, 0.0, yb + 22.8), [(3.25, 0.0), (2.25, 3.2), (1.15, 7.2), (0.06, 10.6)], 8, M_RSLATE, 3.0, smooth=False, phase=math.pi / 8.0)
    ab.add_textured_cyl(lr.pt(tw_u, 0.0, yb + 33.2), lr.pt(tw_u, 0.0, yb + 35.6), 0.08, 0.05, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr.pt(tw_u, -0.55, yb + 34.8), lr.pt(tw_u, 0.55, yb + 34.8), 0.10, 0.12, M_GOLD)

    # Yellow B 27 Bad Hersfeld / Bebra directional sign cleanly inside the church green
    sy = terrain_h(24305.0, 38960.0, "friedlos")
    ab.add_textured_cyl(fr.pt(24303.0, 38960.0, sy - 1.5), fr.pt(24303.0, 38960.0, sy + 3.2), 0.08, 0.08, 8, M_DARK, M_DARK)
    ab.add_textured_cyl(fr.pt(24307.0, 38960.0, sy - 1.5), fr.pt(24307.0, 38960.0, sy + 3.2), 0.08, 0.08, 8, M_DARK, M_DARK)
    add_sign_plate(ab, fr.pt(24305.0, 38960.0, sy + 2.35), Vector((0, -1, 0)), Vector((0, 0, 1)), 4.4, 1.7, "b27", M_ATLAS, M_DARK)

    # Surrounding Fulda-valley timber-framed village cluster
    cands = []
    for o in ALL_OBBS["friedlos"]:
        if not (mk["minX"] + 4 <= o["cx"] <= mk["maxX"] - 4 and mk["minZ"] + 4 <= o["cz"] <= mk["maxZ"] - 4):
            continue
        if o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-12.5 - br < cu < 17.0 + br) and (-9.5 - br < cv < 9.5 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:46]
    for o in cands:
        add_hessian_village_house(ab, fr, o, rng, fw_prob=0.60, max_floors=3, skirt=7.5)

    print(f"[BUILD] {stem}: 32.8m Ev. Kirche Friedlos + B 27 sign + {len(cands)} Fulda-valley buildings")
    return export_w57_glb(ab, mats, "LudwigsauFriedlosFuldatal", stem, jpeg_q=76)


# =============================================================================
# 3. MELSUNGEN-ROEHRENFURTH — EV. KIRCHE ROEHRENFURTH & B 83 FULDA LOOP
# =============================================================================
def build_roehrenfurth():
    stem = "melsungen_roehrenfurth_kirche"
    clear_scene()
    mats = make_w57_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "roehrenfurth")
    mk = MASKS[stem]
    rng = random.Random(5703)

    # Exact HVBG: (10431.0, 10768.3), 13.2 x 8.6 m, deg = 144.2 (stone base + Hessian Fachwerk upper + red-clay gable roof + octagonal slate Dachreiter!)
    lr = LocalRot(fr, 10431.0, 10768.3, -35.8)
    y_min, _, y_avg = lr.min_max_h(-9.0, 9.0, -6.0, 6.0)
    yb = max(y_avg, terrain_h(10431.0, 10768.3, "roehrenfurth") - 0.25)

    # Stone base + classic Hessian dark-oak Fachwerk upper nave + red-clay steep gable roof!
    lr.box(ab, -7.2, 7.2, -4.6, 4.6, y_min - 7.0, yb + 3.6, M_SAND, M_CONC, 3.6)
    lr.box(ab, -7.32, 7.32, -4.72, 4.72, yb + 3.55, yb + 7.4, M_FW_DARK, M_RCLAY, 3.8)
    add_gabled_roof(ab, lr, 7.32, 4.72, yb + 7.4, 6.2, M_RCLAY, M_FW_DARK, 0.50)
    # Recessed tall village church windows on all 4 facades + arched stone entrance + plaque
    for wu in (-4.4, 0.0, 4.4):
        add_recessed_window(ab, lr, "S", wu, yb + 2.4, yb + 6.2, 1.35, 4.72, M_WHITE, M_GLASS, M_SAND, 0.24, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 2.4, yb + 6.2, 1.35, -4.72, M_WHITE, M_GLASS, M_SAND, 0.24, fast=False)
    add_recessed_window(ab, lr, "E", 0.0, yb + 2.4, yb + 6.2, 1.45, 7.32, M_WHITE, M_GLASS, M_SAND, 0.24, fast=False)
    add_recessed_window(ab, lr, "W", 0.0, yb + 0.1, yb + 3.1, 1.9, -7.2, M_SAND, M_TIMBER, M_SAND, 0.30, fast=False)
    add_sign_plate(ab, lr.pt(-7.38, 0.0, yb + 5.0), -lr.eu, lr.ez, 4.8, 1.7, "roehrenfurth", M_ATLAS, M_DARK)

    # Charming Octagonal Slate Ridge Bell-Turret (Dachreiter) rising from West Ridge (yb+12.2..24.6)!
    tu = -3.8
    lr.box(ab, tu - 1.85, tu + 1.85, -1.85, 1.85, yb + 11.2, yb + 15.2, M_RSLATE, M_RSLATE, 3.0)
    # Gilded clocks on Dachreiter base
    for nv in (lr.ev, -lr.ev, -lr.eu, lr.eu):
        add_sign_plate(ab, lr.pt(tu, 0.0, yb + 14.2) + nv * 1.90, nv, lr.ez, 1.45, 1.45, "clock_dark", M_ATLAS, M_DARK, thick=0.05)
    # Octagonal louvered belfry + Baroque slate onion dome (Welsche Haube) + golden orb & weathercock!
    tc = lr.pt(tu, 0.0, yb + 15.2)
    ab.add_lathe(tc, [(1.95, 0.0), (1.75, 3.4), (2.05, 3.7), (2.15, 4.6), (1.75, 5.8), (0.95, 7.0), (0.06, 9.2)], 8, M_RSLATE, 2.5, smooth=True, phase=math.pi / 8.0)
    ab.add_lathe(lr.pt(tu, 0.0, yb + 24.3), [(0.06, 0.0), (0.28, 0.25), (0.32, 0.48), (0.22, 0.72), (0.05, 0.90)], 10, M_GOLD, 1.0, smooth=True)
    ab.add_textured_cyl(lr.pt(tu, 0.0, yb + 25.1), lr.pt(tu, 0.0, yb + 26.8), 0.06, 0.03, 8, M_GOLD, M_GOLD)

    # Yellow B 83 Roehrenfurth village gateway sign cleanly off asphalt
    sy = terrain_h(10418.0, 10779.0, "roehrenfurth")
    ab.add_textured_cyl(fr.pt(10416.8, 10779.0, sy - 1.5), fr.pt(10416.8, 10779.0, sy + 2.8), 0.07, 0.07, 8, M_DARK, M_DARK)
    ab.add_textured_cyl(fr.pt(10419.2, 10779.0, sy - 1.5), fr.pt(10419.2, 10779.0, sy + 2.8), 0.07, 0.07, 8, M_DARK, M_DARK)
    add_sign_plate(ab, fr.pt(10418.0, 10779.0, sy + 2.05), Vector((0, -1, 0)), Vector((0, 0, 1)), 2.7, 1.55, "b83", M_ATLAS, M_DARK)

    # Surrounding B 83 Fulda-loop Hessian Fachwerk farmhouses
    cands = []
    for o in ALL_OBBS["roehrenfurth"]:
        if not (mk["minX"] + 4 <= o["cx"] <= mk["maxX"] - 4 and mk["minZ"] + 4 <= o["cz"] <= mk["maxZ"] - 4):
            continue
        if o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-9.5 - br < cu < 10.5 + br) and (-7.5 - br < cv < 7.5 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 6.8)[:46]
    for o in cands:
        add_hessian_village_house(ab, fr, o, rng, fw_prob=0.68, max_floors=3, skirt=7.5)

    print(f"[BUILD] {stem}: Ev. Kirche Roehrenfurth + Dachreiter + {len(cands)} Fulda-loop Fachwerk farmhouses")
    return export_w57_glb(ab, mats, "MelsungenRoehrenfurthKirche", stem, jpeg_q=76)


# =============================================================================
# 4. FRITZLAR-GEISMAR — 1:1 WEHRKIRCHE ST. MARTIN & 723 AD DONAREICHE SITE
# =============================================================================
def build_geismar_donareiche():
    stem = "fritzlar_geismar_donareiche_kirche"
    clear_scene()
    mats = make_w57_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "geismar")
    mk = MASKS[stem]
    rng = random.Random(5704)

    # Exact HVBG: Choir Tower (-10622.3, 12726.0, 8.2x6.7, h=26.5m), Nave (-10631.6, 12724.6, 13.0x11.4, deg=7.4, h=17.8m)
    # 1:1 from Wikimedia photo 08_wiki_geismar_kirche.jpg & satellite 04b_sat_geismar_kirche_z18.png!
    lr = LocalRot(fr, -10630.0, 12725.0, 7.4)
    y_min, _, y_avg = lr.min_max_h(-14.0, 14.0, -10.0, 10.0)
    yb = max(y_avg, terrain_h(-10622.3, 12726.0, "geismar") - 0.35)

    # MASSIVE MEDIEVAL QUARRY-STONE CHOIR TOWER (East end: u = +4.2..+11.2, v = -4.1..+4.1, 1:1 Wikimedia photo!)
    tw_u = 7.7
    lr.box(ab, 4.2, 11.2, -4.1, 4.1, y_min - 9.0, yb + 17.6, M_FIELDST, M_RSLATE, 3.6)
    # Heavy ashlar sandstone corner quoins
    for cu in (4.14, 11.26):
        for cv in (-4.16, 4.16):
            lr.box(ab, cu - 0.32, cu + 0.32, cv - 0.32, cv + 0.32, yb, yb + 17.6, M_SAND, M_SAND, 2.8)
    # Arched dark-timber belfry louvers + CRISP WHITE-DIAL SQUARE CLOCK directly underneath (1:1 Wikimedia photo!)
    for face, coord, nv in [("S", 4.1, lr.ev), ("N", -4.1, -lr.ev), ("E", 11.2, lr.eu)]:
        pos_c = tw_u if face in ("S", "N") else 0.0
        add_recessed_window(ab, lr, face, pos_c, yb + 13.4, yb + 16.2, 1.45, coord, M_SAND, M_TIMBER, M_SAND, 0.28, fast=True)
        add_sign_plate(ab, lr.pt(tw_u, 0.0, yb + 10.8) + nv * (4.18 if face in ("S", "N") else 3.58), nv, lr.ez, 2.05, 2.05, "clock_white", M_ATLAS, M_SAND, thick=0.06)
        add_recessed_window(ab, lr, face, pos_c, yb + 6.4, yb + 8.8, 1.35, coord, M_SAND, M_GLASS, M_SAND, 0.26, fast=True)

    # TWO-STAGE CURVED BAROQUE DARK-SLATE DOME (Welsche Haube + upper concave spire cone + golden orb & finial — 1:1 photo!)
    # Lower square-to-bell Baroque hood (4-sided curved mansard dome!)
    hd_levels = [
        (4.55, 17.5), (4.15, 18.6), (3.55, 20.1), (2.45, 21.4), (1.75, 22.0),
        (2.05, 22.2), (1.45, 23.4), (0.65, 25.0), (0.12, 26.8), (0.04, 27.6)
    ]
    ab.add_lathe(lr.pt(tw_u, 0.0, yb), hd_levels, 8, M_RSLATE, 2.8, smooth=True, phase=math.pi / 8.0)
    ab.add_lathe(lr.pt(tw_u, 0.0, yb + 27.4), [(0.06, 0.0), (0.28, 0.25), (0.32, 0.48), (0.22, 0.72), (0.05, 0.90)], 10, M_GOLD, 1.0, smooth=True)
    ab.add_textured_cyl(lr.pt(tw_u, 0.0, yb + 28.2), lr.pt(tw_u, 0.0, yb + 30.2), 0.06, 0.03, 8, M_GOLD, M_GOLD)

    # MEDIEVAL RUBBLE-STONE NAVE (u = -9.6..+4.2, v = -5.8..+5.8, dark-brown tile gable roof)
    lr.box(ab, -9.6, 4.2, -5.8, 5.8, y_min - 9.0, yb + 8.2, M_FIELDST, M_RBROWN, 3.8)
    add_gabled_roof(ab, lr, 6.9, 5.8, yb + 8.2, 7.6, M_RBROWN, M_FIELDST, 0.50, uc=-2.7, vc=0.0)
    for wu in (-6.5, -2.7, 1.1):
        add_recessed_window(ab, lr, "S", wu, yb + 2.4, yb + 6.4, 1.45, 5.8, M_SAND, M_GLASS, M_SAND, 0.26, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 2.4, yb + 6.4, 1.45, -5.8, M_SAND, M_GLASS, M_SAND, 0.26, fast=False)
    add_recessed_window(ab, lr, "W", 0.0, yb + 0.2, yb + 3.4, 2.1, -9.6, M_SAND, M_TIMBER, M_SAND, 0.32, fast=False)

    # ICONIC FORTIFIED RED-AND-BUFF SANDSTONE WEHRMAUER RING WALL & CIRCULAR CORNER BASTION (1:1 Wikimedia photo 08_wiki_geismar_kirche.jpg!)
    # Wraps the south and west flanks of the green hilltop churchyard (strictly inside the green lawn, clear of village roads!)
    bast_c = lr.pt(-14.5, 14.5, 0.0)
    bh_sw = terrain_h(*lr.wxz(-14.5, 14.5), "geismar")
    # Semicircular SW corner defense bastion tower (radius 4.6m, height +5.2m above grade, -7m cliff skirt!)
    ab.add_textured_cyl(lr.pt(-14.5, 14.5, bh_sw - 7.0), lr.pt(-14.5, 14.5, bh_sw + 5.2), 4.6, 4.5, 16, M_REDFORT, M_COBBLE, 3.4, smooth=True, cap_top=True)
    # South fortified curtain wall with medieval arrow slits running east from bastion
    for seg in range(5):
        u0 = -11.5 + seg * 5.2
        u1 = u0 + 5.35
        hs = terrain_h(*lr.wxz(0.5 * (u0 + u1), 15.2), "geismar")
        lr.box(ab, u0, u1, 14.2, 15.6, hs - 7.0, hs + 4.4, M_REDFORT, M_SAND, 3.4)
        # Recessed medieval arrow-slit embrasure
        lr.box(ab, 0.5 * (u0 + u1) - 0.14, 0.5 * (u0 + u1) + 0.14, 15.52, 15.68, hs + 1.8, hs + 3.0, M_DARK, M_DARK, 1.0)
    # West fortified curtain wall running north from SW bastion
    for seg in range(4):
        v0 = 11.5 - seg * 5.2
        v1 = v0 - 5.35
        hs = terrain_h(*lr.wxz(-15.2, 0.5 * (v0 + v1)), "geismar")
        lr.box(ab, -15.8, -14.4, v1, v0, hs - 7.0, hs + 4.2, M_REDFORT, M_SAND, 3.4)

    # HISTORIC 723 AD BONIFATIUS-DONAREICHE COMMEMORATIVE MONOLITH & PLAQUE right beside SW bastion!
    mh = terrain_h(*lr.wxz(-4.5, 18.2), "geismar")
    lr.box(ab, -7.8, -1.2, 17.5, 18.8, mh - 2.0, mh + 0.65, M_SAND, M_COBBLE, 2.5)
    lr.box(ab, -7.2, -1.8, 17.8, 18.6, mh + 0.65, mh + 3.25, M_REDFORT, M_SAND, 2.5)
    add_sign_plate(ab, lr.pt(-4.5, 18.68, mh + 2.05), lr.ev, lr.ez, 5.2, 1.85, "donareiche", M_ATLAS, M_DARK)

    # Surrounding Schwalm-Eder Fachwerk village of Geismar (excluding Wehrkirche + fortified lawn!)
    cands = []
    for o in ALL_OBBS["geismar"]:
        if not (mk["minX"] + 4 <= o["cx"] <= mk["maxX"] - 4 and mk["minZ"] + 4 <= o["cz"] <= mk["maxZ"] - 4):
            continue
        if o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-19.5 - br < cu < 16.5 + br) and (-11.0 - br < cv < 21.0 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 6.8)[:46]
    for o in cands:
        add_hessian_village_house(ab, fr, o, rng, fw_prob=0.68, max_floors=3, skirt=8.0)

    print(f"[BUILD] {stem}: 1:1 Wehrkirche St. Martin + Wehrmauer bastion + 723 AD Donareiche monument + {len(cands)} buildings")
    return export_w57_glb(ab, mats, "FritzlarGeismarDonareicheKirche", stem, jpeg_q=76)


if __name__ == "__main__":
    print("=== BUILDING WAVE 57 LANDMARKS ===")
    r1 = build_reichensachsen()
    r2 = build_friedlos()
    r3 = build_roehrenfurth()
    r4 = build_geismar_donareiche()
    print("=== WAVE 57 BUILD SUMMARY ===")
    for nm, (tr, kb) in [
        ("wehretal_reichensachsen_kirche",     r1),
        ("ludwigsau_friedlos_fuldatal",        r2),
        ("melsungen_roehrenfurth_kirche",      r3),
        ("fritzlar_geismar_donareiche_kirche", r4),
    ]:
        print(f"  {nm:38s}: {tr:6d} tris | {kb:7.1f} KB ({kb/1024:.2f} MB)")
