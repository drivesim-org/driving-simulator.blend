#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 54 Hero Architectural Builder — Western Eder, Upland Resort & Vellmar Ring:
  1. battenberg_schloss_neuburg.glb
       - 1:1 1732 Jagdschloss Neuburg (Rathaus Battenberg, canary-ochre Baroque palace with forest-green shutters,
         5 white pedimented roof dormers, red-sandstone west wing, half-timbered east wing & dramatic Eder cliff bastions)
       - 13th-c. Ev. Stadtkirche Battenberg (slate-clad hilltop tower + Gothic nave) + 46 Upper-Eder slate/Fachwerk homes
  2. willingen_usseln_kilianskirche.glb
       - 1:1 12th-c. Ev. Kilianskirche Usseln (Upland rubble-stone lower tower & basilica nave, horizontal grey-slate
         upper tower cladding, louver, open golden-skeleton corner clock, steep spire + copper weathercock, 2-tier slate roof dormers)
       - Upland alpine slate-and-timber resort chalets, Milchmuhseum & yellow B 251 highway directional sign
  3. vellmar_obervellmar_kirche.glb
       - 1:1 1616 Ev. Kirche Obervellmar (medieval fieldstone tower, Gothic arched west portal, flared dark-slate
         square-to-octagon skirt, octagonal slate belfry with louvers + golden clocks, curved Baroque onion dome Welsche Haube
         & wrought-iron weathervane flag, stone nave with clay-tile roof) + 48 historic Obervellmar Dorfkern Fachwerk homes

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

from wave54_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_YELLOW, M_WHITE, M_CREAM, M_OCHRE, M_REDSAND, M_UPLAND, M_FIELDST,
    M_SLATECL, M_FW_WHT, M_FW_CRM, M_RSLATE, M_RCLAY, M_RBROWN, M_TIMBER,
    M_SHUTTER, M_GLASS, M_DARK, M_COPPER, M_GOLD, M_CONC, M_ATLAS,
    clear_scene, make_w54_materials, ArchBuilder, LocalFrame, LocalRot,
    terrain_h, add_recessed_window, add_sign_plate, add_gabled_roof, add_hipped_roof,
    add_regional_house, export_w54_glb,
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
# 1. BATTENBERG (EDER) — 1732 JAGDSCHLOSS NEUBURG & 13th-c. EV. STADTKIRCHE
# =============================================================================
def build_battenberg_neuburg():
    stem = "battenberg_schloss_neuburg"
    clear_scene()
    mats = make_w54_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "battenberg")
    mk = MASKS[stem]
    rng = random.Random(5401)

    # --- HERO 1: 1:1 1732 Jagdschloss Neuburg (Rathaus Battenberg) ---
    # Exact HVBG: (-52894.9, 26071.4), 26.1 x 12.8 m, deg = -26.6 (u along cliff ridge, +v facing SSE over Eder valley!)
    lr_nb = LocalRot(fr, -52894.9, 26071.4, -26.6)
    ny_min, _, ny_avg = lr_nb.min_max_h(-26.0, 26.0, -8.0, 10.0)
    yb = ny_avg

    # Monumental Eder-cliff retaining bastion terrace wall below all 3 wings (-18 m into cliff!)
    lr_nb.box(ab, -27.5, 25.5, 5.5, 9.2, ny_min - 18.0, yb + 0.8, M_REDSAND, M_CONC, 4.0)
    lr_nb.box(ab, -27.5, 25.5, 8.6, 9.3, yb + 0.8, yb + 1.85, M_UPLAND, M_UPLAND, 3.2)

    # MAIN BAROQUE PALACE (u=-13.2..+13.2, v=-6.6..+6.6, canary-ochre plaster, 3 stories + steep hipped slate roof)
    lr_nb.box(ab, -13.2, 13.2, -6.6, 6.6, ny_min - 16.0, yb + 1.0, M_REDSAND, M_CONC, 4.0)
    lr_nb.box(ab, -13.2, 13.2, -6.6, 6.6, yb + 0.95, yb + 11.4, M_YELLOW, M_RSLATE, 4.5)
    # Steep hipped dark-slate Baroque roof (ridge +6.4m -> total 17.8m matching 17.2m HVBG!)
    add_hipped_roof(ab, lr_nb, 13.2, 6.6, yb + 11.4, 6.4, M_RSLATE, 5.4, 0.55)
    # 5 crisp white pedimented dormers along BOTH valley (+v) and courtyard (-v) slopes + 1 on each hip end!
    for du in (-8.4, -4.2, 0.0, 4.2, 8.4):
        for sgn, face in [(1.0, "S"), (-1.0, "N")]:
            vc_d = sgn * 5.6
            lr_nb.box(ab, du - 0.82, du + 0.82, vc_d - 0.85, vc_d + 0.85, yb + 11.4, yb + 13.45, M_WHITE, M_RSLATE, 2.5)
            add_gabled_roof(ab, lr_nb, 0.85, 0.88, yb + 13.45, 0.90, M_RSLATE, M_WHITE, 0.16, uc=du, vc=vc_d)
            add_recessed_window(ab, lr_nb, face, du, yb + 11.75, yb + 13.15, 0.95, vc_d + sgn * 0.85, M_WHITE, M_GLASS, M_DARK, 0.14, fast=True)
    # 3 slender metallic lightning finials along the main ridge (visible in Wikimedia photo!)
    for ru in (-5.0, 0.0, 5.0):
        ab.add_textured_cyl(lr_nb.pt(ru, 0.0, yb + 17.6), lr_nb.pt(ru, 0.0, yb + 20.6), 0.06, 0.03, 6, M_DARK, M_GOLD)

    # 9 symmetrical bays of crisp white windows flanked by FOREST-GREEN louvered shutters on BOTH upper floors!
    for fl in range(2):
        wy = yb + 4.3 + fl * 3.35
        for k in range(9):
            up = -10.8 + k * 2.70
            add_recessed_window(ab, lr_nb, "S", up, wy, wy + 1.95, 1.08, 6.6, M_WHITE, M_GLASS, M_CONC, 0.18, fast=True, shutters_mat=M_SHUTTER)
            add_recessed_window(ab, lr_nb, "N", up, wy, wy + 1.95, 1.08, -6.6, M_WHITE, M_GLASS, M_CONC, 0.18, fast=True, shutters_mat=M_SHUTTER)
        for vp in (-2.5, 2.5):
            add_recessed_window(ab, lr_nb, "E", vp, wy, wy + 1.95, 1.08, 13.2, M_WHITE, M_GLASS, M_CONC, 0.18, fast=True, shutters_mat=M_SHUTTER)
            add_recessed_window(ab, lr_nb, "W", vp, wy, wy + 1.95, 1.08, -13.2, M_WHITE, M_GLASS, M_CONC, 0.18, fast=True, shutters_mat=M_SHUTTER)
    # Ground-floor tall windows + main entrance portal + SCHLOSS NEUBURG plaque
    for up in (-8.1, -2.7, 2.7, 8.1):
        add_recessed_window(ab, lr_nb, "S", up, yb + 1.3, yb + 3.2, 1.05, 6.6, M_WHITE, M_GLASS, M_CONC, 0.18, fast=True)
    add_recessed_window(ab, lr_nb, "N", 0.0, yb + 0.4, yb + 3.4, 2.4, -6.6, M_REDSAND, M_DARK, M_REDSAND, 0.30, fast=False)
    add_sign_plate(ab, lr_nb.pt(0.0, 6.72, yb + 10.65), lr_nb.ev, lr_nb.ez, 10.8, 1.9, "neuburg", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_nb.pt(0.0, -6.72, yb + 4.1), -lr_nb.ev, lr_nb.ez, 8.8, 1.6, "neuburg", M_ATLAS, M_DARK)

    # FLANKING WEST BAROQUE WING (u = -25.2..-13.2, red-sandstone ground + yellow upper + triangular slate dormers — 1:1 photo!)
    lr_nb.box(ab, -25.2, -13.2, -5.4, 6.4, ny_min - 16.0, yb + 3.6, M_REDSAND, M_CONC, 3.8)
    lr_nb.box(ab, -25.2, -13.2, -5.4, 6.4, yb + 3.55, yb + 7.6, M_YELLOW, M_RSLATE, 4.2)
    add_hipped_roof(ab, lr_nb, 6.0, 5.9, yb + 7.6, 3.6, M_RSLATE, 2.6, 0.45, uc=-19.2, vc=0.5)
    for du in (-22.2, -19.2, -16.2):
        add_recessed_window(ab, lr_nb, "S", du, yb + 4.5, yb + 6.4, 1.35, 6.4, M_WHITE, M_GLASS, M_CONC, 0.18, fast=True)
        add_recessed_window(ab, lr_nb, "N", du, yb + 4.5, yb + 6.4, 1.35, -5.4, M_WHITE, M_GLASS, M_CONC, 0.18, fast=True)
        # Triangular eyebrow dormer on slate roof
        add_gabled_roof(ab, lr_nb, 0.72, 0.8, yb + 8.6, 0.75, M_RSLATE, M_WHITE, 0.08, uc=du, vc=4.4)

    # FLANKING EAST MEDIEVAL FACHWERK WING (u = +13.2..+24.6, stone bastion + white-and-dark-oak Fachwerk + slate gable — 1:1 photo!)
    lr_nb.box(ab, 13.2, 24.6, -5.2, 6.0, ny_min - 16.0, yb + 3.0, M_UPLAND, M_CONC, 3.8)
    lr_nb.box(ab, 13.2, 24.6, -5.2, 6.0, yb + 2.95, yb + 7.0, M_FW_WHT, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr_nb, 5.7, 5.6, yb + 7.0, 4.2, M_RSLATE, M_FW_WHT, 0.45, uc=18.9, vc=0.4)
    for du in (15.8, 19.0, 22.0):
        add_recessed_window(ab, lr_nb, "S", du, yb + 3.9, yb + 5.7, 1.15, 6.0, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
        add_recessed_window(ab, lr_nb, "N", du, yb + 3.9, yb + 5.7, 1.15, -5.2, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
        add_gabled_roof(ab, lr_nb, 0.65, 0.7, yb + 8.1, 0.70, M_RSLATE, M_WHITE, 0.08, uc=du, vc=4.1)

    # --- HERO 2: 13th-c. Ev. Stadtkirche Battenberg (-53042, 26032, deg=-38) ---
    lr_bk = LocalRot(fr, -53042.0, 26032.0, -38.0)
    ky_min, _, ky_avg = lr_bk.min_max_h(-16.0, 16.0, -8.0, 8.0)
    kyb = ky_avg
    # Stone & slate Gothic hall nave (u=-6..+15, v=-6.0..+6.0)
    lr_bk.box(ab, -6.0, 15.0, -6.0, 6.0, ky_min - 9.0, kyb + 9.2, M_UPLAND, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr_bk, 10.5, 6.0, kyb + 9.2, 7.2, M_RSLATE, M_SLATECL, 0.50, uc=4.5, vc=0.0)
    for wu in (-2.0, 2.5, 7.0, 11.5):
        add_recessed_window(ab, lr_bk, "S", wu, kyb + 2.8, kyb + 7.4, 1.35, 6.0, M_REDSAND, M_GLASS, M_REDSAND, 0.26, fast=False)
        add_recessed_window(ab, lr_bk, "N", wu, kyb + 2.8, kyb + 7.4, 1.35, -6.0, M_REDSAND, M_GLASS, M_REDSAND, 0.26, fast=False)
    # Massive medieval square west tower + slate upper belfry + gilded clocks + octagonal slate spire!
    lr_bk.box(ab, -13.6, -6.0, -4.0, 4.0, ky_min - 9.0, kyb + 14.5, M_UPLAND, M_RSLATE, 3.8)
    lr_bk.box(ab, -13.4, -6.2, -3.8, 3.8, kyb + 14.4, kyb + 20.4, M_SLATECL, M_RSLATE, 3.6)
    for face, coord, nv in [("S", 3.8, lr_bk.ev), ("N", -3.8, -lr_bk.ev), ("W", -13.4, -lr_bk.eu)]:
        add_sign_plate(ab, lr_bk.pt(-9.8, 0.0, kyb + 18.0) + nv * 3.86, nv, lr_bk.ez, 2.1, 2.1, "clock_dark", M_ATLAS, M_DARK)
    # Steep slate spire + golden cross
    t_ap = lr_bk.pt(-9.8, 0.0, kyb + 32.8)
    tc = [lr_bk.pt(-13.7, -4.1, kyb + 20.4), lr_bk.pt(-5.9, -4.1, kyb + 20.4),
          lr_bk.pt(-5.9,  4.1, kyb + 20.4), lr_bk.pt(-13.7,  4.1, kyb + 20.4)]
    for i in range(4):
        j = (i + 1) % 4
        ab.add_tri(tc[i], tc[j], t_ap, [(0, 0), (2.2, 0), (1.1, 3.8)], M_RSLATE)
    ab.add_textured_cyl(lr_bk.pt(-9.8, 0.0, kyb + 32.6), lr_bk.pt(-9.8, 0.0, kyb + 35.0), 0.09, 0.05, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr_bk.pt(-9.8, -0.6, kyb + 34.3), lr_bk.pt(-9.8, 0.6, kyb + 34.3), 0.10, 0.12, M_GOLD)

    # --- SURROUNDING BATTENBERG HILLTOP ALTSTADT ---
    cands = []
    for o in ALL_OBBS["battenberg"]:
        if not (mk["minX"] + 4 <= o["cx"] <= mk["maxX"] - 4 and mk["minZ"] + 4 <= o["cz"] <= mk["maxZ"] - 4):
            continue
        if o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        nu, nv = lr_nb.inv_uv(o["cx"], o["cz"])
        if (-27.5 - br < nu < 26.5 + br) and (-9.0 - br < nv < 11.0 + br):
            continue
        ku, kv = lr_bk.inv_uv(o["cx"], o["cz"])
        if (-15.5 - br < ku < 17.0 + br) and (-8.0 - br < kv < 8.0 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 6.8)[:46]
    for o in cands:
        add_regional_house(ab, fr, o, rng, style="battenberg", max_floors=3, skirt=12.0)

    print(f"[BUILD] {stem}: 1732 Schloss Neuburg + Ev. Stadtkirche + {len(cands)} Battenberg hilltop buildings")
    return export_w54_glb(ab, mats, "BattenbergSchlossNeuburg", stem, jpeg_q=76)


# =============================================================================
# 2. WILLINGEN-USSELN — 12th-c. EV. KILIANSKIRCHE & UPLAND ALPINE RESORT CORE
# =============================================================================
def build_usseln_kilianskirche():
    stem = "willingen_usseln_kilianskirche"
    clear_scene()
    mats = make_w54_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "usseln")
    mk = MASKS[stem]
    rng = random.Random(5402)

    # --- HERO 1: 1:1 12th-c. Ev. Kilianskirche Usseln (06_wiki_usseln_kilianskirche.jpg!) ---
    # Exact HVBG: Tower (-51455.3, -3465.3, 7.2x9.3, h=28.7), Nave (-51445.3, -3464.9, 16.5x12.9, deg=2.2, h=19.9)
    lr_ki = LocalRot(fr, -51447.0, -3465.0, 2.2)
    ky_min, _, ky_avg = lr_ki.min_max_h(-14.0, 16.0, -9.0, 9.0)
    yb = max(ky_avg, terrain_h(-51455.3, -3465.3, "usseln") - 0.35)

    # ROMANESQUE BASILICAN NAVE (u=-4.5..+11.5, v=-6.6..+6.6)
    # Coarse grey-brown Upland quarry-stone walls with stepped stone buttresses + paired Romanesque windows!
    lr_ki.box(ab, -4.5, 11.5, -6.6, 6.6, ky_min - 8.0, yb + 5.8, M_UPLAND, M_RSLATE, 3.8)
    # Two-tier dark-slate roof (lower aisle roof + upper main gable roof — 1:1 Wikimedia photo!)
    lr_ki.box(ab, -4.5, 11.5, -4.4, 4.4, yb + 5.6, yb + 9.4, M_UPLAND, M_RSLATE, 3.8)
    # Sloped aisle roof strips on South (+v) and North (-v)
    for sgn in (1.0, -1.0):
        a0 = lr_ki.pt(-4.8, sgn * 7.1, yb + 5.6); a1 = lr_ki.pt(11.8, sgn * 7.1, yb + 5.6)
        b0 = lr_ki.pt(-4.8, sgn * 4.3, yb + 9.4); b1 = lr_ki.pt(11.8, sgn * 4.3, yb + 9.4)
        if sgn > 0:
            ab.add_quad(a1, a0, b0, b1, [(0, 0), (4.5, 0), (4.5, 1.4), (0, 1.4)], M_RSLATE)
        else:
            ab.add_quad(a0, a1, b1, b0, [(0, 0), (4.5, 0), (4.5, 1.4), (0, 1.4)], M_RSLATE)
    # Main upper steep dark-slate gable roof (ridge = +17.8m!)
    add_gabled_roof(ab, lr_ki, 8.0, 4.4, yb + 9.4, 8.4, M_RSLATE, M_SLATECL, 0.45, uc=3.5, vc=0.0)
    # 2 steep gabled slate dormers on aisle roof + 2 tiny attic dormers on upper roof (1:1 photo!)
    for du in (0.5, 7.0):
        for sgn, face in [(1.0, "S"), (-1.0, "N")]:
            vc_d = sgn * 5.65
            lr_ki.box(ab, du - 0.85, du + 0.85, vc_d - 0.75, vc_d + 0.75, yb + 6.4, yb + 8.3, M_SLATECL, M_RSLATE, 2.5)
            add_gabled_roof(ab, lr_ki, 0.90, 0.80, yb + 8.3, 1.15, M_RSLATE, M_SLATECL, 0.14, uc=du, vc=vc_d)
            add_recessed_window(ab, lr_ki, face, du, yb + 6.7, yb + 8.0, 0.95, vc_d + sgn * 0.75, M_TIMBER, M_GLASS, M_DARK, 0.16, fast=True)
            # Tiny triangular attic dormer higher up
            add_gabled_roof(ab, lr_ki, 0.55, 0.65, yb + 11.4, 0.85, M_RSLATE, M_DARK, 0.08, uc=du - 1.2, vc=sgn * 3.0)
    # Projecting stone buttresses & paired Romanesque round-arched windows with pale-stone surrounds
    for bu in (3.5, 11.2):
        lr_ki.box(ab, bu - 0.45, bu + 0.45,  6.5,  7.25, ky_min - 5.0, yb + 5.6, M_UPLAND, M_UPLAND, 2.8)
        lr_ki.box(ab, bu - 0.45, bu + 0.45, -7.25, -6.5, ky_min - 5.0, yb + 5.6, M_UPLAND, M_UPLAND, 2.8)
    for wu in (-1.2, 1.4, 5.6, 8.2):
        add_recessed_window(ab, lr_ki, "S", wu, yb + 1.5, yb + 4.3, 1.05, 6.6, M_CREAM, M_GLASS, M_CREAM, 0.26, fast=True)
        add_recessed_window(ab, lr_ki, "N", wu, yb + 1.5, yb + 4.3, 1.05, -6.6, M_CREAM, M_GLASS, M_CREAM, 0.26, fast=True)
    # Eastern rectangular Romanesque Choir Apse (u = 11.5..15.8, v = -4.2..+4.2)
    lr_ki.box(ab, 11.5, 15.8, -4.2, 4.2, ky_min - 7.0, yb + 7.2, M_UPLAND, M_RSLATE, 3.6)
    add_gabled_roof(ab, lr_ki, 2.2, 4.2, yb + 7.2, 4.6, M_RSLATE, M_UPLAND, 0.35, uc=13.65, vc=0.0)

    # MASSIVE SQUARE WEST WEHRTURM TOWER (u = -12.0..-4.5, v = -4.4..+4.4, height = 30.2 m!)
    # Lower half: Upland grey-brown rubble stone + arched west portal & flanking oculus windows
    lr_ki.box(ab, -12.0, -4.5, -4.4, 4.4, ky_min - 8.0, yb + 11.2, M_UPLAND, M_RSLATE, 3.8)
    add_recessed_window(ab, lr_ki, "W", 0.0, yb + 0.2, yb + 3.6, 2.2, -12.0, M_CREAM, M_TIMBER, M_CREAM, 0.34, fast=False)
    for ov in (-2.6, 2.6):
        oc = lr_ki.pt(-12.05, ov, yb + 5.8)
        ab.add_textured_cyl(oc + lr_ki.eu * 0.12, oc - lr_ki.eu * 0.16, 0.65, 0.65, 12, M_CREAM, M_GLASS, 2.0, smooth=True, cap_top=True)
    # Upper half: HORIZONTAL DARK-GREY UPLAND SLATE SHINGLE CLADDING (Verschieferung, yb+11.2..20.4!)
    lr_ki.box(ab, -11.8, -4.7, -4.2, 4.2, yb + 11.1, yb + 20.4, M_SLATECL, M_RSLATE, 3.5)
    # Tall louvered dark-timber bell windows + open golden-skeleton clock tucked in upper corner (1:1 Wikimedia photo!)
    for face, coord, nv, clk_off in [("S", 4.2, lr_ki.ev, -6.1), ("N", -4.2, -lr_ki.ev, -6.1)]:
        add_recessed_window(ab, lr_ki, face, -8.5, yb + 14.5, yb + 19.0, 1.65, coord, M_DARK, M_RBROWN, M_DARK, 0.24, fast=True)
        add_sign_plate(ab, lr_ki.pt(clk_off, coord + (0.06 if face == "S" else -0.06), yb + 18.6), nv, lr_ki.ez, 1.95, 1.95, "clock_slate", M_ATLAS, M_SLATECL, thick=0.05)
    add_recessed_window(ab, lr_ki, "W", 0.0, yb + 14.5, yb + 19.0, 1.65, -11.8, M_DARK, M_RBROWN, M_DARK, 0.24, fast=True)
    add_sign_plate(ab, lr_ki.pt(-11.86, 2.3, yb + 18.6), -lr_ki.eu, lr_ki.ez, 1.90, 1.90, "clock_slate", M_ATLAS, M_SLATECL, thick=0.05)

    # Steep Grey-Slate Pyramidal Spire (yb+20.4..30.2) + Verdigris-Copper Weathercock Finial!
    t_ap = lr_ki.pt(-8.25, 0.0, yb + 30.2)
    tc = [lr_ki.pt(-12.1, -4.5, yb + 20.4), lr_ki.pt(-4.4, -4.5, yb + 20.4),
          lr_ki.pt(-4.4,  4.5, yb + 20.4), lr_ki.pt(-12.1,  4.5, yb + 20.4)]
    for i in range(4):
        j = (i + 1) % 4
        ab.add_tri(tc[i], tc[j], t_ap, [(0, 0), (2.4, 0), (1.2, 3.6)], M_SLATECL)
    ab.add_textured_cyl(lr_ki.pt(-8.25, 0.0, yb + 30.0), lr_ki.pt(-8.25, 0.0, yb + 32.6), 0.08, 0.05, 8, M_COPPER, M_COPPER)
    ab.add_beam(lr_ki.pt(-8.8, 0.0, yb + 32.1), lr_ki.pt(-7.7, 0.0, yb + 32.3), 0.10, 0.42, M_COPPER)

    # Heritage plaque + Yellow B 251 Willingen / Korbach directional sign on green church apron (strictly off live asphalt!)
    add_sign_plate(ab, lr_ki.pt(-12.08, 0.0, yb + 7.8), -lr_ki.eu, lr_ki.ez, 4.4, 1.7, "kilians", M_ATLAS, M_DARK)
    sy_b = terrain_h(-51452.0, -3448.0, "usseln")
    ab.add_textured_cyl(fr.pt(-51453.8, -3448.0, sy_b - 1.5), fr.pt(-51453.8, -3448.0, sy_b + 3.4), 0.08, 0.08, 8, M_DARK, M_DARK)
    ab.add_textured_cyl(fr.pt(-51450.2, -3448.0, sy_b - 1.5), fr.pt(-51450.2, -3448.0, sy_b + 3.4), 0.08, 0.08, 8, M_DARK, M_DARK)
    add_sign_plate(ab, fr.pt(-51452.0, -3448.0, sy_b + 2.55), Vector((0, -1, 0)), Vector((0, 0, 1)), 4.0, 1.65, "b251", M_ATLAS, M_DARK)

    # --- SURROUNDING UPLAND ALPINE RESORT VILLAGE (Usseln Slate Chalets + Milchmuhseum) ---
    cands = []
    for o in ALL_OBBS["usseln"]:
        if not (mk["minX"] + 4 <= o["cx"] <= mk["maxX"] - 4 and mk["minZ"] + 4 <= o["cz"] <= mk["maxZ"] - 4):
            continue
        if o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        ku, kv = lr_ki.inv_uv(o["cx"], o["cz"])
        if (-14.5 - br < ku < 18.0 + br) and (-9.5 - br < kv < 9.5 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:48]
    for idx, o in enumerate(cands):
        add_regional_house(ab, fr, o, rng, style="upland", max_floors=3, skirt=8.0)
        if idx == 0:
            # Place Milchmuhseum / Upland sign on largest nearby village chalet
            mh = terrain_h(o["cx"], o["cz"], "usseln")
            add_sign_plate(ab, fr.pt(o["cx"], o["cz"] + 7.2, mh + 4.8), Vector((0, -1, 0)), Vector((0, 0, 1)), 4.6, 1.6, "milchmuh", M_ATLAS, M_DARK)

    print(f"[BUILD] {stem}: 12th-c. Kilianskirche Usseln + B 251 sign + {len(cands)} Upland slate chalets")
    return export_w54_glb(ab, mats, "WillingenUsselnKilianskirche", stem, jpeg_q=76)


# =============================================================================
# 3. VELLMAR-OBERVELLMAR — 1:1 1616 EV. KIRCHE OBERVELLMAR & HISTORIC DORFKERN
# =============================================================================
def build_obervellmar_kirche():
    stem = "vellmar_obervellmar_kirche"
    clear_scene()
    mats = make_w54_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "obervellmar")
    mk = MASKS[stem]
    rng = random.Random(5403)

    # --- HERO 1: 1:1 1616 Ev. Kirche Obervellmar (07_wiki_obervellmar_kirche.jpg!) ---
    # Exact HVBG: Tower (3832.7, -12593.9, 5.1x6.4, h=25.1), Nave (3844.9, -12594.2, 19.6x9.3, deg=-1.7, h=16.2)
    lr_ov = LocalRot(fr, 3844.9, -12594.2, -1.7)
    oy_min, _, oy_avg = lr_ov.min_max_h(-16.0, 12.0, -7.0, 7.0)
    yb = oy_avg

    # MEDIEVAL RUBBLE-STONE NAVE (u = -9.6..+10.2, v = -4.9..+4.9, eave = +7.4m, ridge = +15.8m)
    lr_ov.box(ab, -9.6, 10.2, -4.9, 4.9, oy_min - 7.0, yb + 7.4, M_FIELDST, M_RBROWN, 3.8)
    add_gabled_roof(ab, lr_ov, 9.9, 4.9, yb + 7.4, 8.4, M_RBROWN, M_FIELDST, 0.50, uc=0.3, vc=0.0)
    # Tall rectangular white multi-pane baroque nave windows on South & North flanks (1:1 photo!)
    for wu in (-5.6, -1.2, 3.2, 7.2):
        add_recessed_window(ab, lr_ov, "S", wu, yb + 1.8, yb + 5.8, 1.45, 4.9, M_WHITE, M_GLASS, M_REDSAND, 0.26, fast=False)
        add_recessed_window(ab, lr_ov, "N", wu, yb + 1.8, yb + 5.8, 1.45, -4.9, M_WHITE, M_GLASS, M_REDSAND, 0.26, fast=False)

    # WEST FIELDSTONE TOWER (u = -15.4..-9.4, v = -3.3..+3.3, shaft = 14.6m, total = 28.4m — 1:1 Wikimedia photo!)
    tw_u = -12.4
    lr_ov.box(ab, -15.4, -9.4, -3.3, 3.3, oy_min - 7.0, yb + 14.6, M_FIELDST, M_RSLATE, 3.6)
    # Heavy ashlar sandstone corner quoins
    for cu in (-15.46, -9.34):
        for cv in (-3.36, 3.36):
            lr_ov.box(ab, cu - 0.30, cu + 0.30, cv - 0.30, cv + 0.30, yb, yb + 14.6, M_CREAM, M_CREAM, 2.8)
    # Pointed Gothic arched West Portal with red-sandstone surround & panelled dark-brown double doors!
    lr_ov.box(ab, -15.65, -15.35, -1.55, 1.55, yb, yb + 3.65, M_REDSAND, M_REDSAND, 2.5)
    add_recessed_window(ab, lr_ov, "W", 0.0, yb + 0.1, yb + 3.2, 2.0, -15.4, M_REDSAND, M_RBROWN, M_REDSAND, 0.36, fast=False)
    # Narrow Gothic arched belfry openings on West, South & North faces of stone shaft (yb + 10.6..13.4)
    add_recessed_window(ab, lr_ov, "W", 0.0, yb + 10.6, yb + 13.4, 1.05, -15.4, M_CREAM, M_DARK, M_CREAM, 0.28, fast=True)
    add_recessed_window(ab, lr_ov, "S", tw_u, yb + 10.6, yb + 13.4, 1.05,  3.3, M_CREAM, M_DARK, M_CREAM, 0.28, fast=True)
    add_recessed_window(ab, lr_ov, "N", tw_u, yb + 10.6, yb + 13.4, 1.05, -3.3, M_CREAM, M_DARK, M_CREAM, 0.28, fast=True)

    # FLARED CURVED DARK-SLATE SQUARE-TO-OCTAGON TRANSITION SKIRT (yb+14.6..17.6 — 1:1 Wikimedia photo!)
    sk0 = [lr_ov.pt(-15.9, -3.8, yb + 14.5), lr_ov.pt(-8.9, -3.8, yb + 14.5),
           lr_ov.pt(-8.9,  3.8, yb + 14.5), lr_ov.pt(-15.9,  3.8, yb + 14.5)]
    sk1 = [lr_ov.pt(-14.6, -2.5, yb + 17.6), lr_ov.pt(-10.2, -2.5, yb + 17.6),
           lr_ov.pt(-10.2,  2.5, yb + 17.6), lr_ov.pt(-14.6,  2.5, yb + 17.6)]
    for i in range(4):
        j = (i + 1) % 4
        ab.add_quad(sk0[i], sk0[j], sk1[j], sk1[i], [(0, 0), (2.2, 0), (1.6, 1.2), (0.6, 1.2)], M_SLATECL)

    # OCTAGONAL DARK-SLATE BELFRY LANTERN DRUM (yb+17.6..22.2) + BAROQUE WELSCHE HAUBE ONION DOME (22.2..26.0)!
    tw_center = lr_ov.pt(tw_u, 0.0, yb + 17.5)
    # Octagonal vertical drum (r=2.45m, flat facets aligned to cardinal directions with phase=pi/8!)
    ab.add_lathe(tw_center, [(2.50, 0.0), (2.35, 4.6), (2.68, 4.9)], 8, M_SLATECL, 3.0, smooth=False, phase=math.pi / 8.0)
    # Curved Baroque Onion Dome (Welsche Haube, 1:1 from photo!)
    dome_prof = [
        (2.45, 4.9), (2.58, 5.7), (2.35, 6.7), (1.65, 7.6), (0.85, 8.2), (0.28, 8.65), (0.04, 8.95)
    ]
    ab.add_lathe(tw_center, dome_prof, 8, M_RSLATE, 2.5, smooth=True, phase=math.pi / 8.0)
    # Verdigris orb + wrought-iron weathervane flag at summit (yb + 26.5..28.8)!
    ab.add_lathe(lr_ov.pt(tw_u, 0.0, yb + 26.4), [(0.08, 0.0), (0.32, 0.28), (0.36, 0.52), (0.28, 0.76), (0.06, 0.96)], 10, M_COPPER, 1.2, smooth=True)
    ab.add_textured_cyl(lr_ov.pt(tw_u, 0.0, yb + 27.3), lr_ov.pt(tw_u, 0.0, yb + 29.4), 0.06, 0.04, 8, M_DARK, M_GOLD)
    ab.add_beam(lr_ov.pt(tw_u, 0.0, yb + 28.6), lr_ov.pt(tw_u + 0.95, 0.0, yb + 28.6), 0.06, 0.48, M_DARK)

    # Golden-rimmed dark-blue tower clocks + arched brown-timber louvers on cardinal faces of octagonal belfry!
    for nv in (-lr_ov.eu, lr_ov.ev, -lr_ov.ev, lr_ov.eu):
        # Clock right below louver (yb + 18.85) + louvered opening above (yb + 20.6)
        add_sign_plate(ab, lr_ov.pt(tw_u, 0.0, yb + 18.85) + nv * 2.30, nv, lr_ov.ez, 1.65, 1.65, "clock_dark", M_ATLAS, M_SLATECL, thick=0.06)
        # Small dark-timber louver plate above clock
        lv_c = lr_ov.pt(tw_u, 0.0, yb + 20.65) + nv * 2.28
        u_t = lr_ov.ez.cross(nv).normalized()
        ab.add_quad(lv_c - u_t * 0.55 - lr_ov.ez * 0.85, lv_c + u_t * 0.55 - lr_ov.ez * 0.85,
                    lv_c + u_t * 0.55 + lr_ov.ez * 0.85, lv_c - u_t * 0.55 + lr_ov.ez * 0.85,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_RBROWN)

    # Heritage plaques on West tower & Kirchberg park edge
    add_sign_plate(ab, lr_ov.pt(-15.52, 0.0, yb + 5.2), -lr_ov.eu, lr_ov.ez, 4.2, 1.6, "obervellmar", M_ATLAS, M_DARK)
    op_y = terrain_h(3825.0, -12582.0, "obervellmar")
    ab.add_textured_cyl(fr.pt(3823.7, -12582.0, op_y - 1.5), fr.pt(3823.7, -12582.0, op_y + 2.5), 0.08, 0.08, 8, M_DARK, M_DARK)
    ab.add_textured_cyl(fr.pt(3826.3, -12582.0, op_y - 1.5), fr.pt(3826.3, -12582.0, op_y + 2.5), 0.08, 0.08, 8, M_DARK, M_DARK)
    add_sign_plate(ab, fr.pt(3825.0, -12582.0, op_y + 1.85), Vector((0, -1, 0)), Vector((0, 0, 1)), 2.9, 1.45, "oberv_plq", M_ATLAS, M_DARK)

    # --- SURROUNDING HISTORIC OBERVELLMAR DORFKERN ---
    cands = []
    for o in ALL_OBBS["obervellmar"]:
        if not (mk["minX"] + 4 <= o["cx"] <= mk["maxX"] - 4 and mk["minZ"] + 4 <= o["cz"] <= mk["maxZ"] - 4):
            continue
        if o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        ou, ov = lr_ov.inv_uv(o["cx"], o["cz"])
        if (-17.5 - br < ou < 12.5 + br) and (-7.5 - br < ov < 7.5 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 6.8)[:48]
    for o in cands:
        add_regional_house(ab, fr, o, rng, style="obervellmar", max_floors=3, skirt=7.0)

    print(f"[BUILD] {stem}: 1616 Ev. Kirche Obervellmar + {len(cands)} Obervellmar Dorfkern buildings")
    return export_w54_glb(ab, mats, "VellmarObervellmarKirche", stem, jpeg_q=76)


if __name__ == "__main__":
    print("=== BUILDING WAVE 54 LANDMARKS ===")
    r1 = build_battenberg_neuburg()
    r2 = build_usseln_kilianskirche()
    r3 = build_obervellmar_kirche()
    print("=== WAVE 54 BUILD SUMMARY ===")
    for nm, (tr, kb) in [
        ("battenberg_schloss_neuburg",     r1),
        ("willingen_usseln_kilianskirche", r2),
        ("vellmar_obervellmar_kirche",     r3),
    ]:
        print(f"  {nm:38s}: {tr:6d} tris | {kb:7.1f} KB ({kb/1024:.2f} MB)")
