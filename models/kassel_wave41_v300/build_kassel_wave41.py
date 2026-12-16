#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 41 Modular 3D Architectural Builder (Blender 5.x headless):
  1. vellmar_niedervellmar_kirche.glb     (Adventskirche green-copper Zeltdach & 28.8m campanile + Dorfkern)
  2. vellmar_niedervellmar_bahnhof.glb    (Bahnhof Vellmar-Niedervellmar RT1/RT4, 0.00m rail-snapped twin platforms)
  3. twistetal_twiste_st_veit.glb         (St. Veit Wehrkirche slate Knickhelm spire + Rathaus Twistetal + Waldeck Fachwerk)
  4. alheim_heinebach_kirche_fachwerk.glb (Baroque Ev. Kirche Heinebach on Kirchberg + B 83 Fulda Fachwerk core)

Every GLB <= 3.45 MB, baseline JPEG/PNG only, 0 Draco, 0 WebP, 0 stick-trees, 0 static cars/trains, 0 Cyrillic.
Run under: flock /tmp/drivesim_blender.lock nice -n 15 blender --background --python-exit-code 1 --python build_kassel_wave41.py
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from wave41_common import (
    OBBS_JSON, ANCHORS, MASKS,
    M_CREAM, M_OCHRE, M_BUFF_ST, M_LIMEST, M_RED_ST, M_BRICK,
    M_FW_CRIM, M_FW_DARK, M_RSLATE, M_RTILE, M_COPPER, M_WOODWALL,
    M_PLATF, M_COBBLE, M_CONC, M_GLASS, M_DARK, M_STEEL, M_GOLD,
    M_WATER, M_YELLOW, M_ATLAS,
    clear_scene, make_w41_materials, ArchBuilder, LocalFrame, LocalRot,
    terrain_h, add_recessed_window, add_sign_plate, add_gabled_roof,
    add_hipped_roof, add_hessian_house, export_w41_glb,
)

with open(OBBS_JSON, "r") as _of:
    ALL_OBBS = json.load(_of)


def in_mask(o, mask):
    return (mask["minX"] <= o["cx"] <= mask["maxX"]
            and mask["minZ"] <= o["cz"] <= mask["maxZ"])


def add_stone_fountain(ab, fr, wx, wz, rad=2.1):
    yb = terrain_h(wx, wz, fr.zone)
    ab.add_textured_cyl(fr.pt(wx, wz, yb - 1.5), fr.pt(wx, wz, yb + 0.16), rad + 0.9, rad + 0.8, 8, M_COBBLE, M_COBBLE, 2.4, smooth=False)
    ab.add_textured_cyl(fr.pt(wx, wz, yb + 0.14), fr.pt(wx, wz, yb + 0.98), rad, rad + 0.06, 8, M_BUFF_ST, M_BUFF_ST, 2.2, smooth=False)
    ab.add_textured_cyl(fr.pt(wx, wz, yb + 0.78), fr.pt(wx, wz, yb + 0.92), rad - 0.22, rad - 0.22, 8, M_WATER, M_WATER, 2.0, smooth=False)
    ab.add_textured_cyl(fr.pt(wx, wz, yb + 0.88), fr.pt(wx, wz, yb + 3.15), 0.36, 0.22, 8, M_RED_ST, M_BUFF_ST, 2.0, smooth=False)
    ab.add_lathe(fr.pt(wx, wz, yb + 3.15), [(0.30, 0.0), (0.36, 0.22), (0.14, 0.48), (0.24, 0.76), (0.04, 1.05)], 10, M_GOLD, 1.2, smooth=True)


# ============================================================================
# 1. VELLMAR-NIEDERVELLMAR KIRCHE — Adventskirche (Green-Copper Zeltdach & 28.8m Campanile)
# ============================================================================
def build_niedervellmar_kirche():
    stem = "vellmar_niedervellmar_kirche"
    clear_scene()
    mats = make_w41_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    fr = LocalFrame(ax, az, "niedervellmar")
    rng = random.Random(41101)

    # --- A. Modernist Ev. Adventskirche Niedervellmar (exact satellite match!) ---
    # Sanctuary OBB (5160.05, -11436.07, 23.1x20.7, deg=5.3), Campanile (5147.14, -11446.93, 4.7x5.0, h=28.8m)
    lr_ch = LocalRot(fr, 5160.05, -11436.07, 5.3)
    ym_c, _, yb_c = lr_ch.min_max_h(-15.0, 14.0, -14.0, 14.0)
    # Churchyard stone plaza apron tightly under sanctuary + campanile
    lr_ch.box(ab, -16.0, 13.5, -15.0, 12.5, ym_c - 5.0, yb_c + 0.28, M_CONC, M_COBBLE, 4.0)

    # Hexagonal / faceted modernist sanctuary hall with patinated green-copper Zeltdach roof!
    # 6 outer polygon vertices in (u, v) matching 01b_sat_niedervellmar_kirche_z18.png
    hex_pts = [
        (-11.2, -5.2), (-2.5, -10.4), (11.0, -7.2),
        ( 11.4,  6.2), ( 1.8,  10.2), (-10.6,  6.8),
    ]
    eave_y = yb_c + 8.6
    apex_pt = lr_ch.pt(0.6, 0.2, yb_c + 16.4)
    n_h = len(hex_pts)
    for i in range(n_h):
        u0, v0 = hex_pts[i]
        u1, v1 = hex_pts[(i + 1) % n_h]
        seg_l = math.hypot(u1 - u0, v1 - v0)
        # Lower brick-and-buff-stone liturgical wall + deep concrete fascia
        p00 = lr_ch.pt(u0, v0, ym_c - 5.0); p10 = lr_ch.pt(u1, v1, ym_c - 5.0)
        p11 = lr_ch.pt(u1, v1, eave_y);     p01 = lr_ch.pt(u0, v0, eave_y)
        ab.add_quad(p00, p10, p11, p01, [(0, 0), (seg_l / 4.2, 0), (seg_l / 4.2, (eave_y - ym_c + 5.0) / 4.2), (0, (eave_y - ym_c + 5.0) / 4.2)], M_BUFF_ST)
        # Tall vertical stained-glass liturgical clerestory slits across each sanctuary face
        du, dv = (u1 - u0) / seg_l, (v1 - v0) / seg_l
        out_n = (lr_ch.eu * dv - lr_ch.ev * du).normalized()
        for frac in (0.28, 0.50, 0.72):
            ug = u0 + (u1 - u0) * frac; vg = v0 + (v1 - v0) * frac
            g0 = lr_ch.pt(ug - du * 0.65, vg - dv * 0.65, yb_c + 2.2) + out_n * 0.08
            g1 = lr_ch.pt(ug + du * 0.65, vg + dv * 0.65, yb_c + 2.2) + out_n * 0.08
            g2 = g1 + Vector((0, 0, 5.4)); g3 = g0 + Vector((0, 0, 5.4))
            ab.add_quad(g0, g1, g2, g3, [(0, 0), (1, 0), (1, 3), (0, 3)], M_GLASS)
        # Faceted green-copper standing-seam tent roof triangle with crisp overhang!
        eo0 = lr_ch.pt(u0 * 1.07, v0 * 1.07, eave_y - 0.15)
        eo1 = lr_ch.pt(u1 * 1.07, v1 * 1.07, eave_y - 0.15)
        ab.add_tri(eo0, eo1, apex_pt, [(0, 0), (seg_l / 3.4, 0), (seg_l / 6.8, 4.2)], M_COPPER)
        # Copper standing rib ridge beam to apex
        ab.add_beam(eo0, apex_pt, 0.22, 0.24, M_DARK)
    # Finial bronze cross on apex
    ab.add_cyl(apex_pt, apex_pt + Vector((0, 0, 2.8)), 0.08, 0.05, 6, M_GOLD)
    ab.add_beam(apex_pt + Vector((-0.7, 0.0, 2.1)), apex_pt + Vector((0.7, 0.0, 2.1)), 0.09, 0.09, M_GOLD)

    # Detached 28.8m Slender Modernist Campanile Bell Tower at exact (5147.14, -11446.93)!
    lr_tw = LocalRot(fr, 5147.14, -11446.93, 5.17)
    ym_t, _, yb_t = lr_tw.min_max_h(-2.8, 2.8, -2.8, 2.8)
    # Lower solid buff-stone & concrete shaft (h=0..18.5m)
    lr_tw.box(ab, -2.4, 2.4, -2.5, 2.5, ym_t - 5.0, yb_t + 18.5, M_CONC, M_CONC, 3.8)
    # 4 vertical stone corner piers rising cleanly to h=28.6m framing open belfry sound louvers!
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            lr_tw.box(ab, su * 1.65, su * 2.48, sv * 1.75, sv * 2.58, ym_t - 5.0, yb_t + 28.6, M_BUFF_ST, M_COPPER, 3.4)
    # Open slatted dark-bronze belfry chamber (h=18.5..26.8m)
    for hz in (19.6, 21.0, 22.4, 23.8, 25.2, 26.6):
        lr_tw.box(ab, -2.1, 2.1, -2.2, 2.2, yb_t + hz, yb_t + hz + 0.32, M_DARK, M_DARK, 2.0)
    # Steep patinated green-copper pyramidal spire cap & golden cross (reaching 31.5m!)
    lr_tw.box(ab, -2.65, 2.65, -2.75, 2.75, yb_t + 28.4, yb_t + 28.9, M_COPPER, M_COPPER, 2.4)
    p_cap = lr_tw.pt(0.0, 0.0, yb_t + 28.8)
    ab.add_lathe(p_cap, [(2.8, 0.0), (0.05, 3.2)], 4, M_COPPER, 2.4, smooth=False)
    ab.add_cyl(p_cap + Vector((0, 0, 3.0)), p_cap + Vector((0, 0, 5.4)), 0.07, 0.04, 6, M_GOLD)
    ab.add_beam(p_cap + Vector((-0.65, 0.0, 4.6)), p_cap + Vector((0.65, 0.0, 4.6)), 0.09, 0.09, M_GOLD)
    # Gilded tower clocks on Campanile N & S faces
    add_sign_plate(ab, lr_tw.pt(0.0, -2.55, yb_t + 16.2), -lr_tw.ev, lr_tw.ez, 2.0, 2.0, "clock_gold", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_tw.pt(0.0,  2.55, yb_t + 16.2),  lr_tw.ev, lr_tw.ez, 2.0, 2.0, "clock_gold", M_ATLAS, M_DARK)
    # Crisp Ev. Adventskirche plaque on tower base facing Kirchweg
    add_sign_plate(ab, lr_tw.pt(0.0, -2.58, yb_t + 3.4), -lr_tw.ev, lr_tw.ez, 4.2, 0.72, "nv_adventskirche", M_ATLAS, M_DARK)

    # Parish Community Hall (Gemeindehaus) immediately north of sanctuary
    lr_gh = LocalRot(fr, 5159.0, -11462.0, 5.3)
    ym_g, _, yb_g = lr_gh.min_max_h(-9.5, 9.5, -5.5, 5.5)
    lr_gh.box(ab, -9.5, 9.5, -5.5, 5.5, ym_g - 5.0, yb_g + 6.4, M_CREAM, M_RSLATE, 4.2)
    lr_gh.box(ab, -9.6, 9.6, -5.6, 5.6, ym_g - 5.0, yb_g + 2.0, M_BRICK, M_CONC, 3.8)
    add_gabled_roof(ab, lr_gh, 9.5, 5.5, yb_g + 6.4, 3.8, M_RSLATE, M_CREAM, 0.45)
    for u_w in (-6.4, -3.2, 0.0, 3.2, 6.4):
        add_recessed_window(ab, lr_gh, "N", u_w, yb_g + 2.4, yb_g + 5.2, 1.8, -5.5, M_DARK, M_GLASS, M_CONC, 0.22, fast=True)
        add_recessed_window(ab, lr_gh, "S", u_w, yb_g + 2.4, yb_g + 5.2, 1.8,  5.5, M_DARK, M_GLASS, M_CONC, 0.22, fast=True)

    # --- B. Surrounding Real HVBG Niedervellmar Dorfkern & Suburban 4-Sided Houses ---
    hero_pts = [
        (5160.05, -11436.07, 16.5), (5147.14, -11446.93, 8.5), (5159.0, -11462.0, 11.5),
    ]
    cands = [o for o in ALL_OBBS["niedervellmar"] if in_mask(o, mask) and o["area"] >= 42.0]
    cands.sort(key=lambda x: -x["area"])
    placed = []
    for o in cands:
        if len(placed) >= 54:
            break
        if any(math.hypot(o["cx"] - hx, o["cz"] - hz) < hr for hx, hz, hr in hero_pts):
            continue
        if any(math.hypot(o["cx"] - px, o["cz"] - pz) < 7.2 for px, pz in placed):
            continue
        add_hessian_house(ab, fr, o, rng, fw_prob=0.38, slate_gable_prob=0.10, max_floors=3, skirt=5.5)
        placed.append((o["cx"], o["cz"]))

    print(f"[BUILD] Niedervellmar Kirche: Adventskirche green-copper Zeltdach + 28.8m campanile + {len(placed)} homes")
    return export_w41_glb(ab, mats, "Vellmar_Niedervellmar_Kirche", stem)


# ============================================================================
# 2. VELLMAR-NIEDERVELLMAR BAHNHOF (RT1 / RT4) — 0.00m Exact Live Rail Snap!
# ============================================================================
def build_niedervellmar_bahnhof():
    stem = "vellmar_niedervellmar_bahnhof"
    clear_scene()
    mats = make_w41_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    fr = LocalFrame(ax, az, "niedervellmar")
    rng = random.Random(41202)

    # Exact live rail alignment at x=5430.50, z=-11165.40, deg=-36.5:
    # TR[7] at v=0.00m, TR[23] at v=+4.77m, TR[10] (RT) at v=+13.47m, TR[26] (RT) at v=+18.05m
    # Rail elevation y_rail = 179.10m cleanly across u in [-44..+44] (+50m NE of Kasseler Str underpass!)
    lr_st = LocalRot(fr, 5430.50, -11165.40, -36.5)
    y_rail = 179.10
    y_plat = y_rail + 0.76  # Authentic DB 76cm boarding platform height!
    y_min, _, _ = lr_st.min_max_h(-46.0, 46.0, -4.0, 26.0)

    # --- A. Platform 1 (Inner RT1/RT4 Platform: v in [+8.85..+12.05], +4.08m clear of TR[23], +1.42m clear of TR[10]!) ---
    # --- B. Platform 2 (Outer SE RT1/RT4 Platform: v in [+19.65..+23.25], +1.60m clear of TR[26]!) ---
    plat_specs = [
        ( 8.85, 12.05, 11.75, "gleis_1", False),
        (19.65, 23.25, 19.95, "gleis_2", True),
    ]
    for v0, v1, v_tact, gl_sign, is_outer in plat_specs:
        # Solid concrete platform deck with deep foundation skirt (zero floating!)
        lr_st.box(ab, -44.0, 44.0, v0, v1, y_min - 5.5, y_plat, M_CONC, M_PLATF, 4.0)
        # Crisp bright yellow tactile safety guide strip along boarding edge
        lr_st.box(ab, -43.5, 43.5, v_tact - 0.16, v_tact + 0.16, y_plat + 0.005, y_plat + 0.025, M_YELLOW, M_YELLOW, 2.0)
        # Modern DB Glass-and-Steel Waiting Shelter (u in [-12..+4])
        vs_c = 0.5 * (v0 + v1) + (0.45 if is_outer else -0.45)
        sh_w = 1.65
        for pu in (-10.0, -6.0, -2.0, 2.0):
            ab.add_beam(lr_st.pt(pu, vs_c, y_plat), lr_st.pt(pu, vs_c, y_plat + 2.85), 0.12, 0.12, M_STEEL)
        lr_st.box(ab, -10.4, 2.4, vs_c - 0.06, vs_c + 0.06, y_plat + 0.35, y_plat + 2.55, M_GLASS, M_STEEL, 2.0)
        lr_st.box(ab, -10.8, 2.8, vs_c - sh_w * 0.55, vs_c + sh_w * 0.55, y_plat + 2.80, y_plat + 3.04, M_DARK, M_STEEL, 2.5)
        # Wooden station bench inside shelter
        lr_st.box(ab, -8.5, -3.5, vs_c - 0.45, vs_c + 0.45, y_plat + 0.45, y_plat + 0.54, M_WOODWALL, M_WOODWALL, 2.0)
        # DB Navy-Blue Station Name Boards ("Vellmar-Niedervellmar") & Gleis 1/2 indicators + Station Clock!
        for su in (-28.0, 18.0):
            ab.add_beam(lr_st.pt(su - 1.1, vs_c, y_plat), lr_st.pt(su - 1.1, vs_c, y_plat + 3.2), 0.10, 0.10, M_STEEL)
            ab.add_beam(lr_st.pt(su + 1.1, vs_c, y_plat), lr_st.pt(su + 1.1, vs_c, y_plat + 3.2), 0.10, 0.10, M_STEEL)
            add_sign_plate(ab, lr_st.pt(su, vs_c - 0.08, y_plat + 2.65), -lr_st.ev, lr_st.ez, 2.8, 0.52, "db_niedervellmar", M_ATLAS, M_DARK)
            add_sign_plate(ab, lr_st.pt(su, vs_c + 0.08, y_plat + 2.65),  lr_st.ev, lr_st.ez, 2.8, 0.52, "db_niedervellmar", M_ATLAS, M_DARK)
        # Gleis 1 / Gleis 2 platform number cube + NVV RegioTram sign
        ab.add_beam(lr_st.pt(8.0, vs_c, y_plat), lr_st.pt(8.0, vs_c, y_plat + 3.3), 0.11, 0.11, M_STEEL)
        add_sign_plate(ab, lr_st.pt(8.0, vs_c - 0.08, y_plat + 2.85), -lr_st.ev, lr_st.ez, 1.8, 0.56, gl_sign, M_ATLAS, M_DARK)
        add_sign_plate(ab, lr_st.pt(8.0, vs_c + 0.08, y_plat + 2.85),  lr_st.ev, lr_st.ez, 1.8, 0.56, gl_sign, M_ATLAS, M_DARK)
        # DB white circular station clock mounted beside shelter
        ab.add_beam(lr_st.pt(-14.0, vs_c, y_plat), lr_st.pt(-14.0, vs_c, y_plat + 3.6), 0.10, 0.10, M_STEEL)
        add_sign_plate(ab, lr_st.pt(-14.0, vs_c - 0.10, y_plat + 3.15), -lr_st.ev, lr_st.ez, 0.95, 0.95, "clock_station", M_ATLAS, M_DARK)
        add_sign_plate(ab, lr_st.pt(-14.0, vs_c + 0.10, y_plat + 3.15),  lr_st.ev, lr_st.ez, 0.95, 0.95, "clock_station", M_ATLAS, M_DARK)
        # Slim platform streetlights every 20m
        for lu in (-36.0, -16.0, 4.0, 24.0, 38.0):
            ab.add_cyl(lr_st.pt(lu, vs_c, y_plat), lr_st.pt(lu, vs_c, y_plat + 5.2), 0.07, 0.05, 6, M_STEEL)
            lr_st.box(ab, lu - 0.12, lu + 0.12, vs_c - 0.55, vs_c + 0.55, y_plat + 5.15, y_plat + 5.30, M_DARK, M_STEEL, 1.0)

    # --- C. Authentic Wooden Acoustic Noise Barrier & White-Concrete Pedestrian Underpass Portal (1:1 Wikimedia!) ---
    # Sits strictly behind Platform 2 (v=23.30..23.60)
    lr_st.box(ab, -44.0, -24.5, 23.30, 23.58, y_min - 4.0, y_plat + 2.65, M_WOODWALL, M_STEEL, 3.6)
    lr_st.box(ab, -16.5,  44.0, 23.30, 23.58, y_min - 4.0, y_plat + 2.65, M_WOODWALL, M_STEEL, 3.6)
    # White-concrete pedestrian underpass entrance hood (u in [-24.5..-16.5], v in [21.4..25.6], matching 04_wiki!)
    lr_st.box(ab, -24.5, -16.5, 21.6, 25.4, y_plat + 2.75, y_plat + 3.25, M_CREAM, M_CONC, 3.0)
    lr_st.box(ab, -24.5, -23.9, 21.6, 25.4, y_min - 4.0, y_plat + 2.80, M_CREAM, M_CONC, 3.0)
    lr_st.box(ab, -17.1, -16.5, 21.6, 25.4, y_min - 4.0, y_plat + 2.80, M_CREAM, M_CONC, 3.0)
    lr_st.box(ab, -23.9, -17.1, 24.8, 25.4, y_min - 4.0, y_plat + 2.80, M_CREAM, M_CONC, 3.0)
    add_sign_plate(ab, lr_st.pt(-20.5, 21.52, y_plat + 3.0), -lr_st.ev, lr_st.ez, 3.6, 0.56, "nvv_rt1", M_ATLAS, M_DARK)

    # --- D. Galvanized DB 15 kV Overhead Catenary Portals (strictly outside tracks at v=-2.5, +7.3, +23.2!) ---
    for mu in (-38.0, -14.0, 12.0, 38.0):
        for mv in (-2.5, 7.3, 23.2):
            ab.add_beam(lr_st.pt(mu, mv, y_min - 3.0), lr_st.pt(mu, mv, y_rail + 7.6), 0.24, 0.24, M_STEEL)
        # Overhead portal cross-truss well above train clearance (y_rail + 6.9m!)
        ab.add_beam(lr_st.pt(mu, -2.5, y_rail + 6.95), lr_st.pt(mu, 23.2, y_rail + 6.95), 0.16, 0.22, M_STEEL)
        ab.add_beam(lr_st.pt(mu, -2.5, y_rail + 7.45), lr_st.pt(mu, 23.2, y_rail + 7.45), 0.14, 0.16, M_STEEL)

    # --- E. Surrounding Real HVBG Houses Inside Surgical Station Mask (strictly outside rail corridor!) ---
    cands = [o for o in ALL_OBBS["niedervellmar"] if in_mask(o, mask) and o["area"] >= 40.0]
    placed = []
    for o in cands:
        # Transform to station local coords to guarantee ZERO house touches rail embankment (v in [-5..+28])
        dx, dz = o["cx"] - 5430.50, o["cz"] - (-11165.40)
        v_loc = dx * lr_st.vx + dz * lr_st.vz
        if -6.0 <= v_loc <= 29.0:
            continue
        add_hessian_house(ab, fr, o, rng, fw_prob=0.18, max_floors=2, skirt=5.5)
        placed.append((o["cx"], o["cz"]))

    print(f"[BUILD] Niedervellmar Bahnhof (RT1/RT4): 88m twin rail-snapped platforms + underpass + noise wall + catenary + {len(placed)} homes")
    return export_w41_glb(ab, mats, "Vellmar_Niedervellmar_Bahnhof", stem)


# ============================================================================
# 3. TWISTETAL-TWISTE — St. Veit Wehrkirche (Slate Knickhelm) + Rathaus Twistetal
# ============================================================================
def build_twiste():
    stem = "twistetal_twiste_st_veit"
    clear_scene()
    mats = make_w41_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    fr = LocalFrame(ax, az, "twiste")
    rng = random.Random(41303)

    # --- A. 1:1 Wikimedia-Accurate Ev. St. Veit Kirche Twiste (Am Knick 6, 05_wiki_twiste_kirche_1.jpg!) ---
    # Tower (-30320.05, -9360.94, 6.3x5.8, h=33.7m), Nave (-30306.3, -9359.1), Choir (-30296.2, -9358.0, deg=7.5)
    lr_ch = LocalRot(fr, -30306.3, -9359.1, 7.5)
    ym_c, _, yb_c = lr_ch.min_max_h(-20.0, 18.0, -10.0, 10.0)
    # Fortified rough-ashlar limestone churchyard retaining wall (Am Knick, matching 05_wiki!)
    lr_ch.box(ab, -21.5, 19.5, -10.8, 10.5, ym_c - 7.5, yb_c + 1.45, M_LIMEST, M_COBBLE, 4.0)
    # Recessed entrance stone stairs + carved sandstone war memorial stele on south churchyard wall
    lr_ch.box(ab, -12.0, -9.8, 9.2, 11.4, ym_c - 6.0, yb_c + 1.30, M_BUFF_ST, M_BUFF_ST, 2.5)
    lr_ch.box(ab, -14.2, -13.1, 9.5, 10.6, yb_c + 1.35, yb_c + 4.4, M_BUFF_ST, M_BUFF_ST, 2.0)

    # Medieval Limestone Hall Nave (u in [-9.0..7.5], v in [-6.4..6.4]) + Eastern Choir (u in [7.5..16.2])
    lr_ch.box(ab, -9.0, 7.5, -6.4, 6.4, ym_c - 6.0, yb_c + 9.4, M_LIMEST, M_RSLATE, 4.2)
    add_gabled_roof(ab, lr_ch, 8.25, 6.4, yb_c + 9.4, 5.8, M_RSLATE, M_LIMEST, 0.48, uc=-0.75, vc=0.0)
    for u_w in (-5.2, -1.0, 3.2):
        add_recessed_window(ab, lr_ch, "S", u_w, yb_c + 3.0, yb_c + 7.6, 1.55,  6.4, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.30, fast=False)
        add_recessed_window(ab, lr_ch, "N", u_w, yb_c + 3.0, yb_c + 7.6, 1.55, -6.4, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.30, fast=False)
    # Choir (u in [7.4..16.2], v in [-4.5..4.5])
    lr_ch.box(ab, 7.4, 16.2, -4.5, 4.5, ym_c - 6.0, yb_c + 8.6, M_LIMEST, M_RSLATE, 4.0)
    add_hipped_roof(ab, lr_ch, 4.4, 4.5, yb_c + 8.6, 4.8, M_RSLATE, 2.2, 0.42, uc=11.8, vc=0.0)
    add_recessed_window(ab, lr_ch, "E", 0.0, yb_c + 2.8, yb_c + 7.2, 1.65, 16.2, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.30, fast=False)

    # Signature West Wehrkirche Tower (u=-13.8, v=-0.3 -> world (-30320.0, -9360.9), h=33.8m!):
    # Massive limestone lower base -> dark-slate shingled upper belfry -> twin arched louvers -> steep concave Knickhelm spire!
    tu, tv, ht = -13.8, -0.3, 3.45
    lr_ch.box(ab, tu - ht, tu + ht, tv - ht, tv + ht, ym_c - 6.0, yb_c + 10.6, M_LIMEST, M_RSLATE, 4.0)
    # Dark-slate clad upper belfry story (1:1 match to 05_wiki_twiste_kirche_1.jpg!)
    lr_ch.box(ab, tu - ht - 0.12, tu + ht + 0.12, tv - ht - 0.12, tv + ht + 0.12, yb_c + 10.5, yb_c + 17.8, M_RSLATE, M_RSLATE, 3.2)
    lr_ch.box(ab, tu - ht - 0.30, tu + ht + 0.30, tv - ht - 0.30, tv + ht + 0.30, yb_c + 17.6, yb_c + 18.1, M_RSLATE, M_RSLATE, 2.4)
    # Twin dark-louvered sound openings on each belfry face!
    for off_l in (-1.2, 1.2):
        add_recessed_window(ab, lr_ch, "S", tu + off_l, yb_c + 14.6, yb_c + 17.0, 0.95, tv + ht + 0.12, M_DARK, M_DARK, M_RSLATE, 0.28, fast=True)
        add_recessed_window(ab, lr_ch, "N", tu + off_l, yb_c + 14.6, yb_c + 17.0, 0.95, tv - ht - 0.12, M_DARK, M_DARK, M_RSLATE, 0.28, fast=True)
        add_recessed_window(ab, lr_ch, "W", tv + off_l, yb_c + 14.6, yb_c + 17.0, 0.95, tu - ht - 0.12, M_DARK, M_DARK, M_RSLATE, 0.28, fast=True)
    # Concave-flared octagonal dark-slate Waldeck Knickhelm spire (18.0m -> 34.2m + weathervane cross!)
    p_sp = lr_ch.pt(tu, tv, yb_c + 18.0)
    ab.add_lathe(p_sp, [
        (4.15, 0.0), (2.75, 2.4), (2.15, 5.2), (1.42, 9.2), (0.68, 13.0), (0.20, 15.6), (0.04, 16.5)
    ], 8, M_RSLATE, 2.8, smooth=False)
    ab.add_cyl(p_sp + Vector((0, 0, 16.2)), p_sp + Vector((0, 0, 18.4)), 0.06, 0.03, 6, M_GOLD)
    ab.add_beam(p_sp + Vector((-0.6, 0.0, 17.6)), p_sp + Vector((0.6, 0.0, 17.6)), 0.08, 0.08, M_GOLD)
    add_sign_plate(ab, lr_ch.pt(tu, tv + ht + 0.10, yb_c + 4.2), lr_ch.ev, lr_ch.ez, 5.2, 0.80, "twiste_st_veit", M_ATLAS, M_DARK)

    # --- B. Rathaus Twistetal / Historic Huefte Waldeck Fachwerk Hall (-30360.1, -9155.4, 16.1x13.1, deg=97.5) ---
    lr_rh = LocalRot(fr, -30360.1, -9155.4, 7.5)
    ym_r, _, yb_r = lr_rh.min_max_h(-8.2, 8.2, -6.6, 6.6)
    lr_rh.box(ab, -8.2, 8.2, -6.6, 6.6, ym_r - 5.5, yb_r + 3.4, M_RED_ST, M_BUFF_ST, 3.8)
    lr_rh.box(ab, -8.4, 8.4, -6.8, 6.8, yb_r + 3.35, yb_r + 10.4, M_FW_DARK, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr_rh, 8.4, 6.8, yb_r + 10.4, 5.2, M_RSLATE, M_RSLATE, 0.50)
    for fl in range(3):
        wz0 = yb_r + (0.85 if fl == 0 else 4.1 + (fl - 1) * 3.0)
        for u_w in (-5.6, -2.8, 0.0, 2.8, 5.6):
            add_recessed_window(ab, lr_rh, "S", u_w, wz0, wz0 + 1.60, 1.25, 6.8 if fl > 0 else 6.6, M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
            add_recessed_window(ab, lr_rh, "N", u_w, wz0, wz0 + 1.60, 1.25, -(6.8 if fl > 0 else 6.6), M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
        for v_w in (-3.2, 3.2):
            add_recessed_window(ab, lr_rh, "E", v_w, wz0, wz0 + 1.60, 1.20, 8.4 if fl > 0 else 8.2, M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
            add_recessed_window(ab, lr_rh, "W", v_w, wz0, wz0 + 1.60, 1.20, -(8.4 if fl > 0 else 8.2), M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
    add_sign_plate(ab, lr_rh.pt(0.0, -6.92, yb_r + 3.7), -lr_rh.ev, lr_rh.ez, 6.4, 0.92, "twiste_b252", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_rh.pt(0.0,  6.92, yb_r + 3.7),  lr_rh.ev, lr_rh.ez, 6.4, 0.92, "twiste_b252", M_ATLAS, M_DARK)

    # --- C. Surrounding Real HVBG Waldeck Wide-Timber Fachwerk & Slate-Gabled Village Houses ---
    hero_pts = [
        (-30320.05, -9360.94, 10.5), (-30306.3, -9359.1, 13.5), (-30296.2, -9358.0, 10.0),
        (-30314.9, -9360.6, 8.0), (-30360.1, -9155.4, 12.5),
    ]
    cands = [o for o in ALL_OBBS["twiste"] if in_mask(o, mask) and o["area"] >= 38.0]
    cands.sort(key=lambda x: -x["area"])
    placed = []
    for o in cands:
        if len(placed) >= 58:
            break
        if any(math.hypot(o["cx"] - hx, o["cz"] - hz) < hr for hx, hz, hr in hero_pts):
            continue
        if any(math.hypot(o["cx"] - px, o["cz"] - pz) < 7.0 for px, pz in placed):
            continue
        add_hessian_house(ab, fr, o, rng, fw_prob=0.66, slate_gable_prob=0.42, max_floors=3, skirt=5.5)
        placed.append((o["cx"], o["cz"]))

    print(f"[BUILD] Twistetal-Twiste: St. Veit Wehrkirche (34.2m Knickhelm) + Rathaus Twistetal + {len(placed)} Waldeck houses")
    return export_w41_glb(ab, mats, "Twistetal_Twiste_St_Veit", stem)


# ============================================================================
# 4. ALHEIM-HEINEBACH — Baroque Ev. Kirche Heinebach (Kirchberg) + B 83 Fulda Fachwerk
# ============================================================================
def build_heinebach():
    stem = "alheim_heinebach_kirche_fachwerk"
    clear_scene()
    mats = make_w41_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    fr = LocalFrame(ax, az, "heinebach")
    rng = random.Random(41404)

    # --- A. 1:1 Wikimedia-Accurate Baroque Ev. Kirche Heinebach (Pfarrain, 06_wiki_heinebach_kirche_1.jpg!) ---
    # Real HVBG OBB: Nave (18775.3, 22558.0, 15.5x11.6, deg=148.1, y=197.5m), West Tower (18766.6, 22563.6, 5.6x5.4, h=23.4m)
    lr_ch = LocalRot(fr, 18775.3, 22558.0, -31.9)
    ym_c, _, yb_c = lr_ch.min_max_h(-13.0, 12.0, -9.0, 9.0)
    # Fortified Kirchberg stone terrace retaining wall overlooking the Fulda valley!
    lr_ch.box(ab, -14.5, 13.5, -10.0, 10.0, ym_c - 7.5, yb_c + 0.65, M_LIMEST, M_COBBLE, 4.0)

    # Baroque Crisp White-Plaster Nave (u in [-8.2..8.2], v in [-5.8..5.8], eave=9.2m)
    lr_ch.box(ab, -8.2, 8.2, -5.8, 5.8, ym_c - 6.0, yb_c + 9.2, M_CREAM, M_RTILE, 4.2)
    # 4 iconic vertical buff-sandstone pilasters on BOTH ends & flanking corners (1:1 06_wiki match!)
    for pv in (-5.75, -2.15, 2.15, 5.75):
        lr_ch.box(ab, -8.38, -8.02, pv - 0.34, pv + 0.34, ym_c - 5.5, yb_c + 9.25, M_BUFF_ST, M_BUFF_ST, 2.8)
        lr_ch.box(ab,  8.02,  8.38, pv - 0.34, pv + 0.34, ym_c - 5.5, yb_c + 9.25, M_BUFF_ST, M_BUFF_ST, 2.8)
    for pu in (-8.15, -2.7, 2.7, 8.15):
        for sgn in (-1.0, 1.0):
            lr_ch.box(ab, pu - 0.34, pu + 0.34, sgn * 5.62, sgn * 5.98, ym_c - 5.5, yb_c + 9.25, M_BUFF_ST, M_BUFF_ST, 2.8)
    # West sandstone portal + recessed circular Baroque oculus window directly above!
    add_recessed_window(ab, lr_ch, "W", 0.0, yb_c + 0.55, yb_c + 3.85, 2.15, -8.2, M_BUFF_ST, M_DARK, M_BUFF_ST, 0.34, fast=True)
    # Circular oculus surround & dark multi-pane glass
    oc_p = lr_ch.pt(-8.24, 0.0, yb_c + 6.45)
    ab.add_textured_cyl(oc_p + lr_ch.eu * 0.10, oc_p - lr_ch.eu * 0.20, 1.25, 1.25, 14, M_BUFF_ST, M_BUFF_ST, 2.0, smooth=False)
    ab.add_textured_cyl(oc_p + lr_ch.eu * 0.04, oc_p - lr_ch.eu * 0.22, 0.96, 0.96, 14, M_GLASS, M_GLASS, 2.0, smooth=False)
    # Tall arched Baroque nave windows along N & S flanks
    for u_w in (-5.4, 0.0, 5.4):
        add_recessed_window(ab, lr_ch, "N", u_w, yb_c + 2.6, yb_c + 7.6, 1.65, -5.8, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.28, fast=False)
        add_recessed_window(ab, lr_ch, "S", u_w, yb_c + 2.6, yb_c + 7.6, 1.65,  5.8, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.28, fast=False)
    add_recessed_window(ab, lr_ch, "E", 0.0, yb_c + 2.8, yb_c + 7.6, 1.85, 8.2, M_BUFF_ST, M_GLASS, M_BUFF_ST, 0.28, fast=False)
    # Steep terracotta clay-tile hipped roof (1:1 06_wiki match!)
    add_hipped_roof(ab, lr_ch, 8.2, 5.8, yb_c + 9.2, 5.4, M_RTILE, 3.6, 0.50)

    # Signature Baroque Multi-Tier Dark-Slate Roof-Rider Tower rising from West End (u=-5.6, h=25.0m!):
    # 1) Square dark-slate lower belfry base (h=9.0..15.2m) with 2 tiny square west windows
    tu, tv, ht = -5.6, 0.0, 2.85
    lr_ch.box(ab, tu - ht, tu + ht, tv - ht, tv + ht, yb_c + 8.8, yb_c + 15.2, M_RSLATE, M_RSLATE, 3.0)
    lr_ch.box(ab, tu - ht - 0.22, tu + ht + 0.22, tv - ht - 0.22, tv + ht + 0.22, yb_c + 15.0, yb_c + 15.4, M_BUFF_ST, M_RSLATE, 2.4)
    for v_s in (-1.1, 1.1):
        add_recessed_window(ab, lr_ch, "W", v_s, yb_c + 11.4, yb_c + 12.6, 0.65, tu - ht, M_CREAM, M_GLASS, M_DARK, 0.16, fast=True)
    # 2) Curved slate transition skirt -> octagonal louvered bell chamber -> slender upper cupola lantern -> gilded orb & weathervane!
    p_t1 = lr_ch.pt(tu, tv, yb_c + 15.3)
    ab.add_lathe(p_t1, [
        (3.40, 0.0), (2.75, 1.0), (2.55, 1.4), (2.55, 4.4), (2.25, 5.1), (1.35, 6.0)
    ], 8, M_RSLATE, 2.6, smooth=False)
    # Upper octagonal louvered cupola lantern (dz=6.0..8.6) + pointed cap + gilded orb & weathervane!
    p_lan = p_t1 + Vector((0, 0, 6.0))
    ab.add_textured_cyl(p_lan, p_lan + Vector((0, 0, 2.4)), 1.08, 1.05, 8, M_RSLATE, M_RSLATE, 2.0, smooth=False)
    ab.add_lathe(p_lan + Vector((0, 0, 2.35)), [(1.22, 0.0), (0.85, 0.65), (0.18, 1.55), (0.04, 2.20)], 8, M_RSLATE, 2.0, smooth=False)
    ab.add_cyl(p_lan + Vector((0, 0, 4.45)), p_lan + Vector((0, 0, 6.30)), 0.06, 0.03, 6, M_GOLD)
    ab.add_lathe(p_lan + Vector((0, 0, 4.65)), [(0.05, 0.0), (0.30, 0.25), (0.05, 0.50)], 8, M_GOLD, 1.0, smooth=True)
    ab.add_beam(p_lan + Vector((-0.55, 0.0, 5.75)), p_lan + Vector((0.55, 0.0, 5.75)), 0.08, 0.08, M_GOLD)
    # Crisp Alheim-Heinebach B 83 heritage sign on Kirchberg retaining wall
    add_sign_plate(ab, lr_ch.pt(0.0, 10.08, yb_c + 0.1), lr_ch.ev, lr_ch.ez, 5.8, 0.86, "heinebach_b83", M_ATLAS, M_DARK)

    # --- B. Historic Buergerhaus / Large Hessian Fachwerk Manor Hall (18793.1, 22497.1, 27.0x10.0) ---
    lr_bh = LocalRot(fr, 18793.1, 22497.1, 146.7)
    ym_b, _, yb_b = lr_bh.min_max_h(-13.5, 13.5, -5.2, 5.2)
    lr_bh.box(ab, -13.5, 13.5, -5.2, 5.2, ym_b - 5.5, yb_b + 3.2, M_RED_ST, M_BUFF_ST, 4.0)
    lr_bh.box(ab, -13.7, 13.7, -5.4, 5.4, yb_b + 3.15, yb_b + 9.4, M_FW_CRIM, M_RTILE, 4.0)
    add_gabled_roof(ab, lr_bh, 13.7, 5.4, yb_b + 9.4, 4.8, M_RTILE, M_FW_CRIM, 0.48)
    for fl in range(3):
        wz0 = yb_b + (0.85 if fl == 0 else 3.9 + (fl - 1) * 2.95)
        for u_w in (-10.0, -6.0, -2.0, 2.0, 6.0, 10.0):
            add_recessed_window(ab, lr_bh, "S", u_w, wz0, wz0 + 1.55, 1.20, 5.4 if fl > 0 else 5.2, M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
            add_recessed_window(ab, lr_bh, "N", u_w, wz0, wz0 + 1.55, 1.20, -(5.4 if fl > 0 else 5.2), M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
        add_recessed_window(ab, lr_bh, "E", 0.0, wz0, wz0 + 1.55, 1.20, 13.7 if fl > 0 else 13.5, M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
        add_recessed_window(ab, lr_bh, "W", 0.0, wz0, wz0 + 1.55, 1.20, -(13.7 if fl > 0 else 13.5), M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
    add_sign_plate(ab, lr_bh.pt(0.0, 5.52, yb_b + 3.45), lr_bh.ev, lr_bh.ez, 6.0, 0.88, "gasthof_shop", M_ATLAS, M_DARK)

    # --- C. Surrounding Real HVBG Fulda-Valley Red-Roofed Fachwerk Farmsteads & Village Houses ---
    hero_pts = [
        (18775.3, 22558.0, 14.0), (18766.6, 22563.6, 9.5), (18793.1, 22497.1, 15.0),
    ]
    cands = [o for o in ALL_OBBS["heinebach"] if in_mask(o, mask) and o["area"] >= 44.0]
    cands.sort(key=lambda x: -x["area"])
    placed = []
    for o in cands:
        if len(placed) >= 60:
            break
        if any(math.hypot(o["cx"] - hx, o["cz"] - hz) < hr for hx, hz, hr in hero_pts):
            continue
        if any(math.hypot(o["cx"] - px, o["cz"] - pz) < 7.0 for px, pz in placed):
            continue
        add_hessian_house(ab, fr, o, rng, fw_prob=0.68, slate_gable_prob=0.08, max_floors=3, skirt=5.5)
        placed.append((o["cx"], o["cz"]))

    print(f"[BUILD] Alheim-Heinebach: Baroque Ev. Kirche (25.0m slate cupola on Kirchberg) + Manor + {len(placed)} Fulda Fachwerk houses")
    return export_w41_glb(ab, mats, "Alheim_Heinebach_Kirche_Fachwerk", stem)


def main():
    r1 = build_niedervellmar_kirche()
    r2 = build_niedervellmar_bahnhof()
    r3 = build_twiste()
    r4 = build_heinebach()
    print("\n=== WAVE 41 BUILD COMPLETE ===")
    for nm, (tr, kb) in [
        ("vellmar_niedervellmar_kirche", r1),
        ("vellmar_niedervellmar_bahnhof", r2),
        ("twistetal_twiste_st_veit", r3),
        ("alheim_heinebach_kirche_fachwerk", r4),
    ]:
        print(f"  {nm:40s}: {tr:6d} tris | {kb:7.1f} KB")


if __name__ == "__main__":
    main()
