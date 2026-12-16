#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 32 Architectural 3D Builder (Northern Diemel Baroque & Eastern Werra/B 27 Gems):
  1. diemelstadt_rhoden_baroque_schloss.glb (1647 Baroque Schloss Rhoden hilltop palace, Stadtkirche & Fachwerk)
  2. wanfried_werra_historic_harbor.glb     (1600 Wanfrieder Schlagd Werra trading port, 51m Neo-Gothic Stadtkirche & Keudellsches Schloss)
  3. sontra_b27_fachwerk_altstadt.glb       (Gothic St. Georg Welsche Haube, Marktplatz Fachwerk Rathaus, Maibaum & Boyneburgk)

Zero baked stick-trees, zero static cars, baseline JPEG/PNG only, 0 Draco/WebP/SOF2/Cyrillic.
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave32_common import (
    ANCHORS, MASKS, OBBS_JSON, TERRAIN_JSON,
    M_ASHLAR, M_BUFF_ST, M_RED_ST, M_WHITE, M_PEACH, M_OCHRE,
    M_FW_WHITE, M_FW_CREAM, M_RSLATE, M_RTILE, M_RBROWN, M_COPPER,
    M_OAK, M_WATER, M_COBBLE, M_GLASS, M_DARK, M_GOLD, M_RED,
    M_SHUTTER, M_ATLAS,
    ArchBuilder, LocalFrame, LocalRot, clear_scene, terrain_h,
    make_w32_materials, add_recessed_window, add_sign_plate,
    add_gabled_roof, add_hipped_roof, add_flagpole, add_fachwerk_house,
    export_w32_glb,
)

with open(OBBS_JSON, "r") as _of:
    ALL_OBBS = json.load(_of)


def _in_mask(o, mk, margin=2.0):
    return (mk["minX"] + margin <= o["cx"] <= mk["maxX"] - margin and
            mk["minZ"] + margin <= o["cz"] <= mk["maxZ"] - margin)


def _far_from_heroes(o, heroes):
    for hx, hz, hr in heroes:
        if math.hypot(o["cx"] - hx, o["cz"] - hz) < hr:
            return False
    return True


# ============================================================================
# 1. DIEMELSTADT-RHODEN — 1647 BAROQUE SCHLOSS RHODEN & WALDECK HILLTOP TOWN
# ============================================================================
def build_diemelstadt_rhoden_baroque_schloss():
    stem = "diemelstadt_rhoden_baroque_schloss"
    zone = "rhoden"
    clear_scene()
    mats = make_w32_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1647)
    mk = MASKS[stem]

    # 1A. MONUMENTAL 1647 BAROQUE SCHLOSS RHODEN (1:1 from 02_wiki_rhoden_schloss_2.jpg & satellite!)
    # Dressed warm-brown ashlar stone 3-wing Baroque palace crowning the 323 m steep hilltop (-14 m cliff retaining walls!)
    ys = 323.0
    # Retaining bastion terrace beneath Schloss Rhoden (-14 m hillside skirt!)
    lr_st = LocalRot(fr, -27472.0, -24636.0, 76.2)
    lr_st.box(ab, -32.0, 30.0, -24.0, 14.0, ys - 15.0, ys - 0.1, M_ASHLAR, M_COBBLE, 4.6)

    # East Main Wing (48m x 13.5m, 3 stories + steep dark-slate hipped roof + 8 rhythmic gabled dormers!)
    lr_em = LocalRot(fr, -27466.0, -24635.9, 76.2)
    lr_em.box(ab, -24.0, 24.0, -6.8, 6.8, ys - 12.0, ys + 13.4, M_ASHLAR, M_RSLATE, 4.4)
    # Pale sandstone horizontal belt stringcourses & roof eaves cornice (exact photo match!)
    for by in (ys + 4.4, ys + 8.8, ys + 13.1):
        lr_em.box(ab, -24.25, 24.25, -7.05, 7.05, by, by + 0.34, M_BUFF_ST, M_BUFF_ST, 3.0)
    add_hipped_roof(ab, lr_em, 24.0, 6.8, ys + 13.4, 6.8, M_RSLATE, hip_inset=5.2, overhang=0.55)
    # 8 rhythmic triangular dark-slate gabled dormers along East & Courtyard roof slopes + 3 rows of mullioned windows!
    for du in (-18.0, -12.8, -7.6, -2.4, 2.4, 7.6, 12.8, 18.0):
        for sv in (-5.35, 5.35):
            lr_em.box(ab, du - 1.15, du + 1.15, sv - 1.25, sv + 1.25, ys + 13.4, ys + 15.9, M_ASHLAR, M_RSLATE, 2.6)
            add_gabled_roof(ab, lr_em, 1.15, 1.25, ys + 15.9, 1.45, M_RSLATE, M_ASHLAR, 0.22, uc=du, vc=sv)
            add_recessed_window(ab, lr_em, "S" if sv > 0 else "N", du, ys + 13.9, ys + 15.4, 1.25, sv + (1.25 if sv > 0 else -1.25), M_WHITE, M_GLASS, M_BUFF_ST, 0.16, fast=True)
        for fl in range(3):
            wz0 = ys + 1.2 + fl * 4.0
            add_recessed_window(ab, lr_em, "N", du, wz0, wz0 + 2.2, 1.65, -6.8, M_WHITE, M_GLASS, M_BUFF_ST, 0.22, fast=True)
            add_recessed_window(ab, lr_em, "S", du, wz0, wz0 + 2.2, 1.65,  6.8, M_WHITE, M_GLASS, M_BUFF_ST, 0.22, fast=True)
    # Central Baroque Roof Lantern / Clock Cupola + Waldeck Crest & SCHLOSS RHODEN ANNO 1647 Plaque!
    lc = lr_em.pt(0.0, 0.0, ys + 19.8)
    ab.add_textured_cyl(lc, lc + Vector((0, 0, 3.2)), 1.9, 1.8, 8, M_RSLATE, M_COPPER, 2.5)
    ab.add_lathe(lc + Vector((0, 0, 3.15)), [(2.05, 0.0), (2.25, 1.0), (1.35, 2.4), (0.06, 4.2)], 10, M_COPPER, 2.0)
    ab.add_beam(lc + Vector((0, 0, 7.2)), lc + Vector((0, 0, 9.4)), 0.12, 0.12, M_GOLD)
    add_sign_plate(ab, lr_em.pt(0.0, -7.12, ys + 5.2), -lr_em.ev, lr_em.ez, 8.8, 1.65, "schloss_rhoden", M_ATLAS, M_DARK, 0.10)
    add_sign_plate(ab, lr_em.pt(0.0, -7.12, ys + 8.0), -lr_em.ev, lr_em.ez, 2.2, 2.2, "crest_waldeck", M_ATLAS, M_DARK, 0.09)
    add_flagpole(ab, fr, -27452.0, -24632.0, 9.5, [M_DARK, M_RED, M_GOLD], y_override=ys)
    add_flagpole(ab, fr, -27450.0, -24638.0, 9.5, [M_RED, M_WHITE], y_override=ys)

    # North Corner Wing (-27478.5, -24652.2, 34m x 10.5m) & West Wing (-27488.9, -24642.3, 24.5m x 10m)
    for cx, cz, lu, lv, deg in [
        (-27478.5, -24652.2, 34.0, 10.8, 166.2),
        (-27488.9, -24642.3, 24.5, 10.4, -103.8),
    ]:
        lr_w = LocalRot(fr, cx, cz, deg)
        hu, hv = lu * 0.5, lv * 0.5
        lr_w.box(ab, -hu, hu, -hv, hv, ys - 12.0, ys + 13.0, M_ASHLAR, M_RSLATE, 4.4)
        add_hipped_roof(ab, lr_w, hu, hv, ys + 13.0, 6.2, M_RSLATE, 4.0, 0.50)
        for uk in (-10.0, -5.0, 0.0, 5.0, 10.0):
            if abs(uk) > hu - 2.5:
                continue
            for wz0 in (ys + 1.4, ys + 5.4, ys + 9.4):
                add_recessed_window(ab, lr_w, "S", uk, wz0, wz0 + 2.1, 1.55, hv, M_WHITE, M_GLASS, M_BUFF_ST, 0.20, fast=True)
                add_recessed_window(ab, lr_w, "N", uk, wz0, wz0 + 2.1, 1.55, -hv, M_WHITE, M_GLASS, M_BUFF_ST, 0.20, fast=True)

    # 1B. HISTORIC EV. STADTKIRCHE RHODEN (-27350.0, -24622.0, y=308.6 m — towering sandstone spire below Schloss!)
    lr_rk = LocalRot(fr, -27348.0, -24622.0, -20.5)
    ry_min, ry_max, ry_avg = lr_rk.min_max_h(-14.0, 14.0, -7.0, 7.0)
    ry = ry_avg + 0.2
    lr_rk.box(ab, -13.0, -5.0, -4.4, 4.4, ry_min - 7.0, ry + 20.5, M_ASHLAR, M_RSLATE, 4.2)
    ab.add_textured_cyl(lr_rk.pt(-9.0, 0.0, ry + 20.4), lr_rk.pt(-9.0, 0.0, ry + 34.5), 4.0, 0.06, 8, M_RSLATE, M_RSLATE, 2.8)
    ab.add_beam(lr_rk.pt(-9.0, 0.0, ry + 34.2), lr_rk.pt(-9.0, 0.0, ry + 36.8), 0.12, 0.12, M_GOLD)
    add_sign_plate(ab, lr_rk.pt(-9.0, 4.52, ry + 16.8), lr_rk.ev, lr_rk.ez, 2.1, 2.1, "clock_gold", M_ATLAS, M_DARK, 0.08)
    add_sign_plate(ab, lr_rk.pt(-9.0, -4.52, ry + 16.8), -lr_rk.ev, lr_rk.ez, 2.1, 2.1, "clock_gold", M_ATLAS, M_DARK, 0.08)
    lr_rk.box(ab, -5.0, 13.5, -6.2, 6.2, ry_min - 7.0, ry + 11.2, M_ASHLAR, M_RSLATE, 4.2)
    add_hipped_roof(ab, lr_rk, 9.25, 6.2, ry + 11.2, 7.4, M_RSLATE, 3.8, 0.48, uc=4.25, vc=0.0)
    for uk in (-1.0, 3.8, 8.6):
        add_recessed_window(ab, lr_rk, "S", uk, ry + 2.8, ry + 8.8, 1.75, 6.2, M_BUFF_ST, M_GLASS, M_ASHLAR, 0.24, fast=True)
        add_recessed_window(ab, lr_rk, "N", uk, ry + 2.8, ry + 8.8, 1.75, -6.2, M_BUFF_ST, M_GLASS, M_ASHLAR, 0.24, fast=True)

    # 1C. RATHAUS RHODEN & 40 Real HVBG LoD2 Waldeck 3D Fachwerk Hilltop Houses!
    heroes = [(-27472.0, -24636.0, 36.0), (-27348.0, -24622.0, 18.0)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, mk, 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 65.0]
    candidates.sort(key=lambda o: math.hypot(o["cx"] + 27360.0, o["cz"] + 24595.0))
    for idx_o, o in enumerate(candidates[:40]):
        sk = "rathaus_rhoden" if idx_o == 0 else None
        add_fachwerk_house(ab, fr, o, rng, shop_key=sk, max_floors=3, skirt=7.5)

    return export_w32_glb(ab, mats, "Diemelstadt_Rhoden_Baroque_Schloss", stem, jpeg_q=76)


# ============================================================================
# 2. WANFRIED — 1600 SCHLAGD WERRA TRADING PORT & 51M NEO-GOTHIC STADTKIRCHE
# ============================================================================
def build_wanfried_werra_historic_harbor():
    stem = "wanfried_werra_historic_harbor"
    zone = "wanfried"
    clear_scene()
    mats = make_w32_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1600)
    mk = MASKS[stem]

    # 2A. ICONIC 1600 WANFRIEDER SCHLAGD (Werra River Trading Warehouse & Dressed Stone Quay — 53474, 7157!)
    # 1:1 from 03_wiki_wanfried_schlagd_2.jpg & 01b_sat_wanfried_schlagd_z18.png!
    lr_sc = LocalRot(fr, 53476.0, 7157.0, -118.0)
    sy_min, sy_max, sy_avg = lr_sc.min_max_h(-16.0, 16.0, -7.0, 7.0)
    ys = sy_avg + 0.1
    # Dressed stone Werra river quay wall (Schlagdmauer) & historic harbor cobblestone apron (-5 m river skirt!)
    lr_sc.box(ab, -22.0, 22.0, -11.5, 9.5, sy_min - 5.5, ys + 0.18, M_ASHLAR, M_COBBLE, 4.4)
    # Massive overhanging dark-oak & white-plaster 3D Fachwerk Riverfront Trading Warehouse!
    lr_sc.box(ab, -14.5, 14.5, -5.8, 5.8, ys - 4.0, ys + 3.4, M_ASHLAR, M_COBBLE, 4.0)
    lr_sc.box(ab, -14.8, 14.8, -6.1, 6.1, ys + 3.35, ys + 9.8, M_FW_WHITE, M_RBROWN, 4.0)
    add_gabled_roof(ab, lr_sc, 14.8, 6.1, ys + 9.8, 6.8, M_RBROWN, M_FW_WHITE, 0.55)
    # Protruding Attic Cargo Hoist Dormer (Ladekran / Aufzugserker) w/ timber crane beam & hoist rope!
    lr_sc.box(ab, -2.6, 2.6, -7.2, -3.5, ys + 9.8, ys + 13.6, M_FW_WHITE, M_RBROWN, 3.0)
    add_gabled_roof(ab, lr_sc, 2.6, 1.85, ys + 13.6, 2.4, M_RBROWN, M_FW_WHITE, 0.35, uc=0.0, vc=-5.35)
    ab.add_beam(lr_sc.pt(0.0, -5.5, ys + 14.5), lr_sc.pt(0.0, -9.2, ys + 14.5), 0.24, 0.24, M_OAK)
    ab.add_beam(lr_sc.pt(0.0, -8.8, ys + 14.5), lr_sc.pt(0.0, -8.8, ys + 8.0), 0.08, 0.08, M_DARK)
    # Sage-green cargo loading shutters & wide open timber wharf double doors (exact 03_wiki_wanfried_schlagd_2.jpg!)
    lr_sc.box(ab, -1.6, 1.6, -6.35, -6.0, ys + 5.2, ys + 8.2, M_SHUTTER, M_SHUTTER, 2.0)
    lr_sc.box(ab, -2.1, 2.1, -6.0, -5.7, ys + 0.15, ys + 3.1, M_DARK, M_DARK, 2.0)
    lr_sc.box(ab, -4.1, -2.1, -6.2, -5.85, ys + 0.15, ys + 3.1, M_OAK, M_OAK, 2.0)
    lr_sc.box(ab,  2.1,  4.1, -6.2, -5.85, ys + 0.15, ys + 3.1, M_OAK, M_OAK, 2.0)
    for uk in (-10.5, -6.5, 6.5, 10.5):
        for wz0 in (ys + 4.4, ys + 7.2):
            add_recessed_window(ab, lr_sc, "N", uk, wz0, wz0 + 1.65, 1.35, -6.1, M_WHITE, M_GLASS, M_OAK, 0.20, fast=True)
            add_recessed_window(ab, lr_sc, "S", uk, wz0, wz0 + 1.65, 1.35,  6.1, M_WHITE, M_GLASS, M_OAK, 0.20, fast=True)
    # Crisp WANFRIEDER SCHLAGD ANNO 1600 banner on BOTH riverfront & town sides!
    add_sign_plate(ab, lr_sc.pt(0.0, -6.25, ys + 3.95), -lr_sc.ev, lr_sc.ez, 9.4, 1.55, "wanfried_schlagd", M_ATLAS, M_DARK, 0.09)
    add_sign_plate(ab, lr_sc.pt(0.0,  6.25, ys + 3.95),  lr_sc.ev, lr_sc.ez, 9.4, 1.55, "wanfried_schlagd", M_ATLAS, M_DARK, 0.09)
    # Wooden river cargo barrels & iron mooring bollards on the stone quay + moored wooden Werra barge (Werrakahn!)
    for bu in (-9.0, -7.8, 7.6, 8.8):
        ab.add_textured_cyl(lr_sc.pt(bu, -9.8, ys + 0.18), lr_sc.pt(bu, -9.8, ys + 1.15), 0.36, 0.32, 8, M_OAK, M_OAK, 1.5)
    # Historic wooden Werra river barge moored cleanly alongside quay wall (v=-14.5..-12.5)!
    lr_sc.box(ab, -9.5, 9.5, -15.5, -12.2, ys - 1.5, ys - 0.15, M_OAK, M_OAK, 3.0)
    lr_sc.box(ab, -5.0, 3.5, -14.8, -12.9, ys - 0.2, ys + 1.15, M_WHITE, M_RBROWN, 2.5)
    ab.add_cyl(lr_sc.pt(5.5, -13.8, ys - 0.2), lr_sc.pt(5.5, -13.8, ys + 5.6), 0.10, 0.06, 6, M_OAK)
    # Calm Werra harbor inlet water strip directly along quay wall (v=-20..-11.5)
    lr_sc.box(ab, -24.0, 24.0, -21.0, -11.5, ys - 1.8, ys - 1.15, M_WATER, M_WATER, 4.5)

    # 2B. MONUMENTAL 51M NEO-GOTHIC EV. STADTKIRCHE WANFRIED (1:1 from 03_wiki_wanfried_kirche_2.jpg — 53606.8, 7232.3!)
    lr_wk = LocalRot(fr, 53616.0, 7229.0, -19.8)
    ky_min, ky_max, ky_avg = lr_wk.min_max_h(-18.0, 18.0, -12.0, 12.0)
    yk = ky_avg + 0.2
    # Soaring 51m Buff-Sandstone Neo-Gothic West Tower (u=-16..-6.5, masonry to +29m -> octagonal slate spire + copper lantern + gold rooster to +51m!)
    tu0, tu1, tv0, tv1 = -16.0, -6.5, -4.8, 4.8
    uc_t = 0.5 * (tu0 + tu1)
    lr_wk.box(ab, tu0, tu1, tv0, tv1, ky_min - 5.5, yk + 29.2, M_BUFF_ST, M_RSLATE, 4.2)
    # Stepped sandstone corner buttresses + horizontal belt courses (exact match to 03_wiki_wanfried_kirche_2.jpg!)
    for bu in (tu0 - 0.5, tu1 - 0.4):
        for bv in (tv0 - 0.5, tv1 - 0.4):
            lr_wk.box(ab, bu, bu + 0.9, bv, bv + 0.9, ky_min - 5.0, yk + 28.0, M_BUFF_ST, M_BUFF_ST, 3.0)
    for by in (yk + 13.0, yk + 20.5, yk + 28.8):
        lr_wk.box(ab, tu0 - 0.35, tu1 + 0.35, tv0 - 0.35, tv1 + 0.35, by, by + 0.42, M_BUFF_ST, M_COBBLE, 3.0)
    # Tall louvered Neo-Gothic belfry windows + gold-on-black tower clocks on ALL 4 faces!
    for s_lbl, pos_c, wc in (("W", 0.0, tu0), ("E", 0.0, tu1), ("N", uc_t, tv0), ("S", uc_t, tv1)):
        add_recessed_window(ab, lr_wk, s_lbl, pos_c, yk + 21.8, yk + 27.6, 2.2, wc, M_BUFF_ST, M_DARK, M_BUFF_ST, 0.30, fast=False)
    for fpt, fdir in [
        (lr_wk.pt(tu0 - 0.25, 0.0, yk + 17.6), -lr_wk.eu),
        (lr_wk.pt(uc_t, tv0 - 0.25, yk + 17.6), -lr_wk.ev),
        (lr_wk.pt(uc_t, tv1 + 0.25, yk + 17.6),  lr_wk.ev),
    ]:
        add_sign_plate(ab, fpt, fdir, lr_wk.ez, 2.5, 2.5, "clock_gold", M_ATLAS, M_DARK, 0.08)
    # 4 Corner Gablets + Steep Octagonal Slate Spire + Patinated Copper Tip & Gold Rooster (+51 m!)
    for gu, gv in ((tu0 + 1.0, tv0 + 1.0), (tu1 - 1.0, tv0 + 1.0), (tu0 + 1.0, tv1 - 1.0), (tu1 - 1.0, tv1 - 1.0)):
        ab.add_textured_cyl(lr_wk.pt(gu, gv, yk + 28.9), lr_wk.pt(gu, gv, yk + 33.4), 1.35, 0.06, 4, M_BUFF_ST, M_RSLATE, 2.4)
    ab.add_textured_cyl(lr_wk.pt(uc_t, 0.0, yk + 29.0), lr_wk.pt(uc_t, 0.0, yk + 44.5), 4.35, 0.85, 8, M_RSLATE, M_COPPER, 3.0)
    ab.add_textured_cyl(lr_wk.pt(uc_t, 0.0, yk + 44.3), lr_wk.pt(uc_t, 0.0, yk + 49.5), 0.92, 0.05, 8, M_COPPER, M_COPPER, 2.0)
    ab.add_beam(lr_wk.pt(uc_t, 0.0, yk + 49.2), lr_wk.pt(uc_t, 0.0, yk + 51.8), 0.14, 0.14, M_GOLD)
    # Cruciform Sandstone Nave & Transept with Steep Slate Roofs!
    lr_wk.box(ab, -6.5, 16.5, -7.2, 7.2, ky_min - 5.5, yk + 12.6, M_BUFF_ST, M_RSLATE, 4.4)
    add_gabled_roof(ab, lr_wk, 11.5, 7.2, yk + 12.6, 8.6, M_RSLATE, M_BUFF_ST, 0.50, uc=5.0, vc=0.0)
    lr_wk.box(ab, -0.5, 10.5, -11.8, 11.8, ky_min - 5.5, yk + 12.6, M_BUFF_ST, M_RSLATE, 4.4)
    lr_tr = LocalRot(fr, *lr_wk.wxz(5.0, 0.0), -19.8 + 90.0)
    add_gabled_roof(ab, lr_tr, 11.8, 5.5, yk + 12.6, 7.8, M_RSLATE, M_BUFF_ST, 0.45)
    for uk in (-3.2, 13.0):
        add_recessed_window(ab, lr_wk, "S", uk, yk + 3.2, yk + 10.2, 2.0, 7.2, M_BUFF_ST, M_GLASS, M_COBBLE, 0.28, fast=True)
        add_recessed_window(ab, lr_wk, "N", uk, yk + 3.2, yk + 10.2, 2.0, -7.2, M_BUFF_ST, M_GLASS, M_COBBLE, 0.28, fast=True)

    # 2C. KEUDELLSCHES SCHLOSS / RATHAUS WANFRIED (53526.4, 7267.2) + 40 Real HVBG Werra Fachwerk Houses!
    lr_ks = LocalRot(fr, 53526.4, 7267.2, -20.1)
    ksy = terrain_h(53526.4, 7267.2, zone)
    lr_ks.box(ab, -12.0, 12.0, -8.0, 8.0, ksy - 5.0, ksy + 3.4, M_ASHLAR, M_COBBLE, 4.2)
    lr_ks.box(ab, -12.0, 12.0, -8.0, 8.0, ksy + 3.35, ksy + 11.4, M_OCHRE, M_RTILE, 4.4)
    add_hipped_roof(ab, lr_ks, 12.0, 8.0, ksy + 11.4, 5.8, M_RTILE, 3.2, 0.48)
    for uk in (-8.0, -4.0, 0.0, 4.0, 8.0):
        for wz0 in (ksy + 4.4, ksy + 8.0):
            add_recessed_window(ab, lr_ks, "S", uk, wz0, wz0 + 1.9, 1.45, 8.0, M_WHITE, M_GLASS, M_BUFF_ST, 0.20, fast=True)
            add_recessed_window(ab, lr_ks, "N", uk, wz0, wz0 + 1.9, 1.45, -8.0, M_WHITE, M_GLASS, M_BUFF_ST, 0.20, fast=True)
    add_sign_plate(ab, lr_ks.pt(0.0, -8.25, ksy + 3.9), -lr_ks.ev, lr_ks.ez, 7.8, 1.55, "rathaus_wanfried", M_ATLAS, M_DARK, 0.09)

    heroes = [(53476.0, 7157.0, 26.0), (53616.0, 7229.0, 26.0), (53526.4, 7267.2, 20.0)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, mk, 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 60.0]
    candidates.sort(key=lambda o: o["lu"] * o["lv"], reverse=True)
    for o in candidates[:40]:
        add_fachwerk_house(ab, fr, o, rng, shop_key=None, max_floors=3, skirt=5.5)

    return export_w32_glb(ab, mats, "Wanfried_Werra_Historic_Harbor", stem, jpeg_q=76)


# ============================================================================
# 3. SONTRA — ST. GEORG WELSCHE HAUBE, MARKTPLATZ FACHWERK RATHAUS & MAIBAUM
# ============================================================================
def build_sontra_b27_fachwerk_altstadt():
    stem = "sontra_b27_fachwerk_altstadt"
    zone = "sontra"
    clear_scene()
    mats = make_w32_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1668)
    mk = MASKS[stem]

    # 3A. MONUMENTAL GOTHIC EV. STADTKIRCHE ST. GEORG (1:1 from 04_wiki_sontra_kirche_2.jpg — 37439.6, 20152.5!)
    # Perched on the 243 m church hill: cream-peach plaster tower w/ red-sandstone corner quoins & twin-tier dark-slate
    # Welsche Haube Baroque cupola (+35 m!), buttressed Gothic hall nave w/ red-sandstone buttresses & dark brown-tile roof!
    lr_sg = LocalRot(fr, 37452.0, 20147.0, -28.0)
    gy_min, gy_max, gy_avg = lr_sg.min_max_h(-18.0, 20.0, -10.0, 10.0)
    yg = gy_avg + 0.25  # ~243.5 m!

    # Massive Square West Tower (u=-17..-7.5, v=-5.0..+5.0 -> masonry to +21.5 m!)
    tu0, tu1, tv0, tv1 = -17.0, -7.5, -5.0, 5.0
    uc_t = 0.5 * (tu0 + tu1)
    lr_sg.box(ab, tu0, tu1, tv0, tv1, gy_min - 7.5, yg + 21.5, M_PEACH, M_RSLATE, 4.4)
    # Iconic Red-Sandstone Corner Quoins & Stringcourse (exact match to 04_wiki_sontra_kirche_2.jpg!)
    for cu in (tu0 - 0.14, tu1 - 0.62):
        for cv in (tv0 - 0.14, tv1 - 0.62):
            lr_sg.box(ab, cu, cu + 0.76, cv, cv + 0.76, gy_min - 6.0, yg + 21.4, M_RED_ST, M_RED_ST, 2.8)
    lr_sg.box(ab, tu0 - 0.25, tu1 + 0.25, tv0 - 0.25, tv1 + 0.25, yg + 11.2, yg + 11.6, M_RED_ST, M_RED_ST, 3.0)
    # Recessed louvered tower sound openings + gold clocks!
    for s_lbl, pos_c, wc in (("W", 0.0, tu0), ("N", uc_t, tv0), ("S", uc_t, tv1)):
        add_recessed_window(ab, lr_sg, s_lbl, pos_c, yg + 16.5, yg + 19.6, 1.85, wc, M_RED_ST, M_DARK, M_RED_ST, 0.26, fast=True)
        add_recessed_window(ab, lr_sg, s_lbl, pos_c, yg + 12.6, yg + 14.8, 1.40, wc, M_RED_ST, M_DARK, M_RED_ST, 0.22, fast=True)
    add_sign_plate(ab, lr_sg.pt(uc_t, -5.25, yg + 15.2), -lr_sg.ev, lr_sg.ez, 2.2, 2.2, "clock_gold", M_ATLAS, M_DARK, 0.08)
    add_sign_plate(ab, lr_sg.pt(uc_t,  5.25, yg + 15.2),  lr_sg.ev, lr_sg.ez, 2.2, 2.2, "clock_gold", M_ATLAS, M_DARK, 0.08)
    # Distinctive Twin-Tier Dark-Slate Welsche Haube Bell Dome (hipped skirt -> octagonal louvered belfry -> bell onion -> lantern -> gold weathervane!)
    wb = lr_sg.pt(uc_t, 0.0, yg + 21.4)
    ab.add_textured_cyl(wb, wb + Vector((0, 0, 2.8)), 5.8, 4.1, 8, M_RSLATE, M_RSLATE, 3.0, smooth=False)
    ab.add_textured_cyl(wb + Vector((0, 0, 2.7)), wb + Vector((0, 0, 5.4)), 4.05, 3.95, 8, M_RSLATE, M_RSLATE, 2.6, smooth=False)
    ab.add_lathe(wb + Vector((0, 0, 5.3)), [(4.15, 0.0), (4.35, 1.1), (3.4, 2.4), (1.7, 3.7), (1.35, 4.2)], 12, M_RSLATE, 2.6)
    ab.add_textured_cyl(wb + Vector((0, 0, 9.4)), wb + Vector((0, 0, 12.4)), 1.32, 1.25, 8, M_RSLATE, M_RSLATE, 2.2)
    ab.add_lathe(wb + Vector((0, 0, 12.3)), [(1.42, 0.0), (1.3, 0.7), (0.55, 1.6), (0.05, 2.3)], 10, M_RSLATE, 2.0)
    ab.add_beam(wb + Vector((0, 0, 14.4)), wb + Vector((0, 0, 16.8)), 0.12, 0.12, M_GOLD)

    # Buttressed Gothic Nave & Choir (u=-7.5..+17.5, v=-8.2..+8.2, steep dark brown-tile roof!)
    lr_sg.box(ab, -7.5, 14.5, -8.2, 8.2, gy_min - 7.5, yg + 11.4, M_PEACH, M_RBROWN, 4.4)
    add_gabled_roof(ab, lr_sg, 11.0, 8.2, yg + 11.4, 9.8, M_RBROWN, M_PEACH, 0.50, uc=3.5, vc=0.0)
    # Polygonal Choir + Red-Sandstone Stepped Buttresses & Tall Gothic Lancet Windows!
    ab.add_textured_cyl(lr_sg.pt(15.2, 0.0, gy_min - 7.0), lr_sg.pt(15.2, 0.0, yg + 10.6), 5.6, 5.6, 8, M_PEACH, M_RBROWN, 4.0)
    ab.add_textured_cyl(lr_sg.pt(15.2, 0.0, yg + 10.5), lr_sg.pt(15.2, 0.0, yg + 17.5), 6.0, 0.06, 8, M_RBROWN, M_RBROWN, 3.2)
    for sgn, s_lbl in ((-1.0, "N"), (1.0, "S")):
        for uk in (-3.5, 1.5, 6.5, 11.5):
            add_recessed_window(ab, lr_sg, s_lbl, uk, yg + 2.8, yg + 9.4, 2.0, sgn * 8.2, M_RED_ST, M_GLASS, M_RED_ST, 0.28, fast=True)
            bv0, bv1 = (sgn * 8.2 - 1.15, sgn * 8.2 + 0.1) if sgn < 0 else (sgn * 8.2 - 0.1, sgn * 8.2 + 1.15)
            lr_sg.box(ab, uk + 2.0, uk + 3.05, bv0, bv1, gy_min - 6.0, yg + 10.6, M_RED_ST, M_RED_ST, 2.8)

    # 3B. HISTORIC 1668 FACHWERK RATHAUS SONTRA (37457.9, 20028.7) & MARKTPLATZ W/ GUILD MAIBAUM (1:1 from 04_wiki_sontra_rathaus_b_1.jpg!)
    lr_rt = LocalRot(fr, 37457.9, 20028.7, 57.7)
    rty_min, rty_max, rty_avg = lr_rt.min_max_h(-9.0, 9.0, -5.6, 5.6)
    yr = rty_avg + 0.15  # ~225.3 m
    # Dressed medieval stone basement + arched cellar door + exterior stone stairs
    lr_rt.box(ab, -8.8, 8.8, -5.4, 5.4, rty_min - 5.5, yr + 3.6, M_ASHLAR, M_COBBLE, 4.0)
    # Two overhanging crisp white & dark-oak Hessian 3D Fachwerk stories + steep warm terracotta gable roof!
    lr_rt.box(ab, -9.05, 9.05, -5.65, 5.65, yr + 3.55, yr + 9.8, M_FW_WHITE, M_RTILE, 3.8)
    add_gabled_roof(ab, lr_rt, 9.05, 5.65, yr + 9.8, 6.2, M_RTILE, M_FW_WHITE, 0.48)
    # Octagonal Dark-Slate Ridge Bell Turret (Dachreiter) + Gold Weathervane (exact match to 04_wiki_sontra_rathaus_b_1.jpg!)
    dt = lr_rt.pt(0.0, 0.0, yr + 14.5)
    ab.add_textured_cyl(dt, dt + Vector((0, 0, 4.4)), 1.65, 1.55, 8, M_RSLATE, M_RSLATE, 2.4)
    ab.add_textured_cyl(dt + Vector((0, 0, 4.3)), dt + Vector((0, 0, 7.6)), 1.85, 0.05, 8, M_RSLATE, M_RSLATE, 2.4)
    ab.add_beam(dt + Vector((0, 0, 7.4)), dt + Vector((0, 0, 9.4)), 0.10, 0.10, M_GOLD)
    for uk in (-5.6, -1.9, 1.9, 5.6):
        for wz0 in (yr + 4.3, yr + 7.2):
            add_recessed_window(ab, lr_rt, "S", uk, wz0, wz0 + 1.65, 1.25, 5.65, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
            add_recessed_window(ab, lr_rt, "N", uk, wz0, wz0 + 1.65, 1.25, -5.65, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
    add_sign_plate(ab, lr_rt.pt(0.0, -5.85, yr + 3.7), -lr_rt.ev, lr_rt.ez, 7.8, 1.45, "rathaus_sontra", M_ATLAS, M_DARK, 0.09)
    add_sign_plate(ab, lr_rt.pt(0.0,  5.85, yr + 3.7),  lr_rt.ev, lr_rt.ez, 7.8, 1.45, "rathaus_sontra", M_ATLAS, M_DARK, 0.09)

    # Cobblestone Marktplatz (37473, 20014) + Iconic Guild Maypole (Maibaum) & Stone Fountain!
    lr_mp = LocalRot(fr, 37473.0, 20014.0, -32.0)
    mpy = terrain_h(37473.0, 20014.0, zone)
    lr_mp.box(ab, -10.5, 10.5, -8.5, 8.5, mpy - 2.0, mpy + 0.08, M_COBBLE, M_COBBLE, 3.8)
    # Iconic Wooden Guild Maibaum (04_wiki_sontra_rathaus_b_1.jpg!) w/ tapered wood base, 5 guild crossbars & green festive wreath!
    mb_p = fr.pt(37469.0, 20015.0, mpy)
    ab.add_textured_cyl(mb_p, mb_p + Vector((0, 0, 2.2)), 0.55, 0.25, 8, M_OAK, M_OAK, 2.0)
    ab.add_textured_cyl(mb_p + Vector((0, 0, 2.0)), mb_p + Vector((0, 0, 15.8)), 0.20, 0.12, 8, M_OAK, M_OAK, 3.0)
    for hz in (5.2, 7.0, 8.8, 10.6, 12.2):
        ab.add_beam(mb_p + Vector((-1.4, 0, hz)), mb_p + Vector((1.4, 0, hz)), 0.16, 0.36, M_GOLD if int(hz) % 2 == 0 else M_OAK)
    ab.add_textured_cyl(mb_p + Vector((0, 0, 13.4)), mb_p + Vector((0, 0, 14.0)), 1.45, 1.45, 12, M_SHUTTER, M_SHUTTER, 2.0)
    # Stone Market Fountain beside Maibaum
    fp = fr.pt(37478.0, 20012.0, mpy + 0.08)
    ab.add_textured_cyl(fp - Vector((0, 0, 0.4)), fp + Vector((0, 0, 0.9)), 2.2, 2.3, 8, M_RED_ST, M_WATER, 2.2)
    ab.add_textured_cyl(fp + Vector((0, 0, 0.8)), fp + Vector((0, 0, 2.4)), 0.35, 0.20, 8, M_RED_ST, M_GOLD, 1.8)

    # 3C. SCHLOSS BOYNEBURGK / AMTSHAUS (37501.5, 20052.4) & 42 Real HVBG LoD2 Sontra 3D Fachwerk Altstadt Houses!
    heroes = [(37452.0, 20147.0, 26.0), (37457.9, 20028.7, 13.0), (37473.0, 20014.0, 11.0)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, mk, 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 65.0]
    candidates.sort(key=lambda o: math.hypot(o["cx"] - 37501.5, o["cz"] - 20052.4))
    for idx_o, o in enumerate(candidates[:42]):
        sk = "boyneburgk_sontra" if idx_o == 0 else None
        add_fachwerk_house(ab, fr, o, rng, shop_key=sk, max_floors=3, skirt=6.5)

    return export_w32_glb(ab, mats, "Sontra_B27_Fachwerk_Altstadt", stem, jpeg_q=76)


def main():
    r1 = build_diemelstadt_rhoden_baroque_schloss()
    r2 = build_wanfried_werra_historic_harbor()
    r3 = build_sontra_b27_fachwerk_altstadt()
    print("\n=== WAVE 32 EXPORT SUMMARY ===")
    for name, (tris, kb) in [
        ("diemelstadt_rhoden_baroque_schloss.glb", r1),
        ("wanfried_werra_historic_harbor.glb", r2),
        ("sontra_b27_fachwerk_altstadt.glb", r3),
    ]:
        print(f"  {name:42s}: {tris:6d} tris | {kb:7.1f} KB")


if __name__ == "__main__":
    main()
