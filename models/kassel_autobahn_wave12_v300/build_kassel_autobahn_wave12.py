# -*- coding: utf-8 -*-
"""
Modular 3-GLB 3D Architectural Builder for Wave 12:
  1. kassel_fuldatalbruecke_a44.glb     (Autobahn A 44 Fuldatalbruecke Bergshausen:
                                         755m long, 55m tall valley viaduct w/ 6 tapered
                                         twin-shaft concrete piers, full-length dark-steel
                                         Warren truss superstructure strictly underneath deck_y,
                                         cantilevered walkways & glass acoustic barriers strictly
                                         outside lanes, 2 overhead blue A 44 gantry portals, plus
                                         Fuldabrueck-Bergshausen riverside village & church!)
  2. kassel_lohfeldener_ruessel_a7.glb  (Autobahn A 7 / A 49 Autohof Lohfeldener Ruessel:
                                         185m crimson-red Autohof complex w/ sweeping sawtooth
                                         photovoltaic solar roofs, dual high-clearance PKW & LKW
                                         fuel canopies, drive-in burger/cafe pavilion, iconic
                                         36m illuminated stacked-cube Autobahn pylon totem,
                                         truck wash & logistics halls, 22m LKW high-mast lights
                                         & overhead blue A 7 Autobahn gantry portal!)
  3. kassel_wehlheiden_goethestern.glb  (Kassel-Wehlheiden & Goethestern: iconic Adventskirche
                                         w/ 34.5m sandstone tower & diamond-lattice Betonglas nave,
                                         exact rails.json.gz KVG Tram 4/8 tracks/catenary/shelters
                                         w/ ZERO static trams, Goethestern tree-lined boulevard &
                                         real HVBG LoD2 4-5 story Gruenderzeit blocks!)

Strictly English/German identifiers and comments (ZERO Cyrillic).
Strictly ZERO static vehicles/trams on roads or rails.
"""

import os
import sys
import json
import math
import random

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave12_common import (
    ANCHORS, MASKS, OBBS_JSON, ROADS_RAILS_JSON, terrain_h, min_road_dist,
    ensure_textures, LocalFrame, LocalRot, make_w12_materials, export_w12_glb,
    add_sign_plate, add_recessed_window, add_gruenderzeit_block,
    add_hessian_village_house, add_deciduous_tree, add_conifer_tree,
    clear_scene, ArchBuilder,
    M_BRIDGE_CONC, M_TRUSS_STEEL, M_AUTOHOF_RED, M_IND_SILVER, M_SOLAR_PV,
    M_CHURCH_STONE, M_ADVENT_LATTICE, M_CREAM, M_OCHRE, M_TERRA, M_SAGE,
    M_RCLAY, M_RSLATE, M_COPPER, M_COBBLE, M_CONC, M_ASP, M_GRASS, M_ATLAS,
    M_WHITE, M_DARK, M_STEEL, M_GLASS, M_BLUE, M_YELLOW, M_RED_SOLID,
    M_BRICK, M_BARK, M_LEAF1, M_LEAF2, M_PINE, M_LAMP,
)
from mathutils import Vector

with open(OBBS_JSON, "r") as _f:
    _OBBS_ALL = json.load(_f)
with open(ROADS_RAILS_JSON, "r") as _f:
    _RR_ALL = json.load(_f)


# ==============================================================================
# GLB 1: AUTOBAHN A 44 FULDATALBRUECKE BERGSHAUSEN + BERGSHAUSEN RIVERSIDE VILLAGE
# ==============================================================================
def build_fuldatalbruecke_a44():
    clear_scene()
    ensure_textures()
    mats = make_w12_materials()
    fr = LocalFrame(*ANCHORS["kassel_fuldatalbruecke_a44"], zone="fuldatalbruecke")
    ab = ArchBuilder()
    rng = random.Random(3427701)

    # Exact A 44 bridge endpoints from DriveSim w/*.json.gz (eid=10756 & eid=42444):
    # West abutment: (6423.5, -818.3), deck_y=191.65 -> East abutment: (7170.3, -930.4), deck_y=197.20
    wx0, wz0, y_w = 6423.5, -818.3, 191.65
    wx1, wz1, y_e = 7170.3, -930.4, 197.20
    cx_b, cz_b = 0.5 * (wx0 + wx1), 0.5 * (wz0 + wz1)
    L_br = math.hypot(wx1 - wx0, wz1 - wz0)  # 755.14 m
    half_L = L_br * 0.5
    deg_b = math.degrees(math.atan2(wz1 - wz0, wx1 - wx0))  # -8.53 deg
    lr = LocalRot(fr, cx_b, cz_b, deg=deg_b)

    def deck_y(u):
        t = max(0.0, min(1.0, (u + half_L) / L_br))
        return y_w + t * (y_e - y_w)

    # 1. FULL-LENGTH 755m STEEL WARREN TRUSS SUPERSTRUCTURE (strictly BELOW deck_y - 0.35 m!)
    #    Matches 05_wiki_fuldatalbruecke_1.jpg: 5.8 m deep dark slate-blue steel Warren truss!
    n_bays = 60  # 12.58 m per bay
    truss_depth = 5.85
    truss_vs = (-9.6, 9.6)
    for k in range(n_bays):
        u0 = -half_L + k * (L_br / n_bays)
        u1 = -half_L + (k + 1) * (L_br / n_bays)
        um = 0.5 * (u0 + u1)
        y0_top, y1_top = deck_y(u0) - 0.42, deck_y(u1) - 0.42
        y0_bot, y1_bot = y0_top - truss_depth, y1_top - truss_depth
        ym_top = deck_y(um) - 0.42

        # Underside structural concrete-and-steel soffit apron (strictly underneath live deck at -0.35 m!)
        ab.add_quad(lr.pt(u0, 14.5, y0_top), lr.pt(u1, 14.5, y1_top),
                    lr.pt(u1, -14.5, y1_top), lr.pt(u0, -14.5, y0_top),
                    [(0, 0), (2, 0), (2, 4), (0, 4)], M_BRIDGE_CONC)
        # Outer cantilevered concrete fascia beams & silver safety guardrails strictly OUTSIDE |v| >= 13.8 m!
        for sgn in (-1.0, 1.0):
            v_in, v_out = sgn * 13.8, sgn * 15.1
            ya0, ya1 = deck_y(u0), deck_y(u1)
            # Outer cantilever slab + concrete edge fascia (-0.85 .. +0.35 m outside crash lane)
            ab.add_quad(lr.pt(u0, v_out, ya0 - 0.90), lr.pt(u1, v_out, ya1 - 0.90),
                        lr.pt(u1, v_out, ya1 + 0.35), lr.pt(u0, v_out, ya0 + 0.35),
                        [(0, 0), (2, 0), (2, 0.5), (0, 0.5)], M_BRIDGE_CONC)
            # Maintenance catwalk top deck
            if sgn > 0:
                ab.add_quad(lr.pt(u0, v_in, ya0 + 0.32), lr.pt(u1, v_in, ya1 + 0.32),
                            lr.pt(u1, v_out, ya1 + 0.32), lr.pt(u0, v_out, ya0 + 0.32),
                            [(0, 0), (2, 0), (2, 0.5), (0, 0.5)], M_CONC)
            else:
                ab.add_quad(lr.pt(u0, v_out, ya0 + 0.32), lr.pt(u1, v_out, ya1 + 0.32),
                            lr.pt(u1, v_in, ya1 + 0.32), lr.pt(u0, v_in, ya0 + 0.32),
                            [(0, 0), (2, 0), (2, 0.5), (0, 0.5)], M_CONC)
            # Steel bridge parapet handrail along outer edge (|v| = 14.95 m!)
            ab.add_beam(lr.pt(u0, sgn * 14.95, ya0 + 1.35), lr.pt(u1, sgn * 14.95, ya1 + 1.35), 0.14, 0.14, M_STEEL)
            ab.add_beam(lr.pt(u0, sgn * 14.95, ya0 + 0.82), lr.pt(u1, sgn * 14.95, ya1 + 0.82), 0.08, 0.08, M_STEEL)
            if k % 2 == 0:
                ab.add_beam(lr.pt(u0, sgn * 14.95, ya0 + 0.30), lr.pt(u0, sgn * 14.95, ya0 + 1.38), 0.12, 0.12, M_STEEL)
            # Translucent acoustic noise barrier glazing on the north (Bergshausen village) side (v = -14.8 m, u=-180..+240)
            if sgn < 0 and -180.0 <= u0 <= 240.0:
                ab.add_quad(lr.pt(u0, -14.82, ya0 + 0.35), lr.pt(u1, -14.82, ya1 + 0.35),
                            lr.pt(u1, -14.82, ya1 + 2.85), lr.pt(u0, -14.82, ya0 + 2.85),
                            [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLASS)
                ab.add_beam(lr.pt(u0, -14.82, ya0 + 2.88), lr.pt(u1, -14.82, ya1 + 2.88), 0.12, 0.12, M_STEEL)
                ab.add_beam(lr.pt(u0, -14.82, ya0 + 0.35), lr.pt(u0, -14.82, ya0 + 2.88), 0.14, 0.14, M_STEEL)

        # Twin Steel Warren Trusses (top chord, bottom chord & bold V-diagonals!)
        for vt in truss_vs:
            ab.add_beam(lr.pt(u0, vt, y0_top - 0.25), lr.pt(u1, vt, y1_top - 0.25), 0.72, 0.65, M_TRUSS_STEEL)
            ab.add_beam(lr.pt(u0, vt, y0_bot), lr.pt(u1, vt, y1_bot), 0.78, 0.72, M_TRUSS_STEEL)
            # Iconic Warren V-diagonals (u0_bot -> um_top -> u1_bot!)
            ab.add_beam(lr.pt(u0, vt, y0_bot), lr.pt(um, vt, ym_top - 0.25), 0.46, 0.46, M_TRUSS_STEEL)
            ab.add_beam(lr.pt(um, vt, ym_top - 0.25), lr.pt(u1, vt, y1_bot), 0.46, 0.46, M_TRUSS_STEEL)
            if k % 2 == 0:
                ab.add_beam(lr.pt(u0, vt, y0_bot), lr.pt(u0, vt, y0_top - 0.25), 0.38, 0.38, M_TRUSS_STEEL)
        # Transverse floor beams & bottom wind cross-bracing between twin trusses every 2 bays!
        if k % 2 == 0:
            ab.add_beam(lr.pt(u0, -14.2, y0_top - 0.35), lr.pt(u0, 14.2, y0_top - 0.35), 0.55, 0.55, M_TRUSS_STEEL)
            ab.add_beam(lr.pt(u0, -9.6, y0_bot), lr.pt(u0, 9.6, y0_bot), 0.48, 0.48, M_TRUSS_STEEL)

    # 2. SIX MONUMENTAL TAPERED REINFORCED-CONCRETE VALLEY PIERS + WEST & EAST ABUTMENTS!
    #    Pier positions stand 100% dry on the Fulda riverbanks (u=-85 & u=+70 -> clear 155 m span over Fulda water!)
    pier_us = (-295.0, -190.0, -85.0, 70.0, 170.0, 270.0)
    for up in pier_us:
        y_cap_top = deck_y(up) - truss_depth - 0.35
        y_cap_bot = y_cap_top - 2.6
        # Massive pier head cross-beam supporting both Warren trusses
        lr.box(ab, up - 2.6, up + 2.6, -12.0, 12.0, y_cap_bot, y_cap_top, M_BRIDGE_CONC, M_BRIDGE_CONC, 6.0)
        # Twin tapered rectangular/chamfered concrete valley shafts descending -9.0 m into valley floor!
        for vp in (-7.4, 7.4):
            wx_p, wz_p = lr.wxz(up, vp)
            g_p = terrain_h(wx_p, wz_p, "fuldatalbruecke")
            y_base = g_p - 9.0
            # Tapered pier column (wider at base for monumental engineering presence!)
            h_shaft = max(2.0, y_cap_bot - y_base)
            p_b = lr.pt(up, vp, y_base)
            p_t = lr.pt(up, vp, y_cap_bot + 0.3)
            # Rectangular tapered pier via 2 stacked slightly stepped concrete boxes + bevel plinth
            lr.box(ab, up - 2.35, up + 2.35, vp - 2.95, vp + 2.95, y_base, g_p + min(12.0, h_shaft * 0.35), M_BRIDGE_CONC, M_BRIDGE_CONC, 6.5)
            lr.box(ab, up - 1.95, up + 1.95, vp - 2.50, vp + 2.50, g_p + min(11.5, h_shaft * 0.35), y_cap_bot + 0.3, M_BRIDGE_CONC, M_BRIDGE_CONC, 6.5)
            # Heavy steel bridge rocker bearing atop pier cap
            lr.box(ab, up - 1.4, up + 1.4, vp - 1.6, vp + 1.6, y_cap_top, y_cap_top + 0.55, M_TRUSS_STEEL, M_TRUSS_STEEL, 2.0)

    # Massive West & East Reinforced-Concrete Embankment Abutments (Widerlager, u=-382..-368 & +368..+382!)
    for su_ab in (-1.0, 1.0):
        ua0 = su_ab * half_L - (8.0 if su_ab < 0 else 10.0)
        ua1 = su_ab * half_L + (10.0 if su_ab < 0 else 8.0)
        y_ab_t = deck_y(su_ab * half_L) - 0.38
        g_ab_min, _, _ = lr.min_max_h(ua0, ua1, -16.0, 16.0)
        lr.box(ab, ua0, ua1, -15.5, 15.5, g_ab_min - 9.0, y_ab_t, M_BRIDGE_CONC, M_BRIDGE_CONC, 6.0)
        # Concrete wing walls flanking abutment
        for sv_w in (-1.0, 1.0):
            lr.box(ab, ua0, ua1, sv_w * 15.2 - 0.9, sv_w * 15.2 + 0.9, g_ab_min - 6.0, y_ab_t + 1.2, M_BRIDGE_CONC, M_BRIDGE_CONC, 5.0)

    # 3. TWO GERMAN BLUE AUTOBAHN OVERHEAD GANTRY PORTALS (u=-335 & u=+335, >= 6.1 m clear headroom!)
    for ug, fdir in ((-335.0, -lr.eu), (335.0, lr.eu)):
        yg = deck_y(ug)
        # Galvanized steel gantry legs strictly OUTSIDE bridge parapet (|v| = 15.6 m!)
        for sv_g in (-15.6, 15.6):
            ab.add_beam(lr.pt(ug, sv_g, yg - 0.8), lr.pt(ug, sv_g, yg + 8.6), 0.55, 0.55, M_STEEL)
        # Overhead tubular steel portal truss strictly above +6.4 m!
        ab.add_beam(lr.pt(ug, -15.8, yg + 6.45), lr.pt(ug, 15.8, yg + 6.45), 0.36, 0.36, M_STEEL)
        ab.add_beam(lr.pt(ug, -15.8, yg + 8.45), lr.pt(ug, 15.8, yg + 8.45), 0.36, 0.36, M_STEEL)
        for vg_b in range(-14, 15, 4):
            ab.add_beam(lr.pt(ug, vg_b, yg + 6.45), lr.pt(ug, vg_b + 2.0, yg + 8.45), 0.14, 0.14, M_STEEL)
            ab.add_beam(lr.pt(ug, vg_b + 2.0, yg + 8.45), lr.pt(ug, vg_b + 4.0, yg + 6.45), 0.14, 0.14, M_STEEL)
        # Double-sided German Blue A 44 Autobahn overhead sign boards (12.0 x 3.2 m over each carriageway!)
        add_sign_plate(ab, lr.pt(ug, -5.8, yg + 7.45), fdir, lr.ez, 11.2, 3.1, "gantry_a44", M_ATLAS, M_STEEL, 0.14, double_sided=True)
        add_sign_plate(ab, lr.pt(ug,  5.8, yg + 7.45), fdir, lr.ez, 11.2, 3.1, "gantry_a44", M_ATLAS, M_STEEL, 0.14, double_sided=True)

    # 4. PICTURESQUE FULDABRUECK-BERGSHAUSEN RIVERSIDE VILLAGE & CHURCH SPIRE BELOW NORTH PIERS!
    #    Charming Hessian village church overlooking Fulda riverbank at (6858, -1068)
    lr_ch = LocalRot(fr, 6858.0, -1068.0, deg=-18.0)
    ych_min, _, ych_avg = lr_ch.min_max_h(-10.0, 10.0, -6.0, 6.0)
    lr_ch.box(ab, -9.0, 5.0, -5.2, 5.2, ych_min - 3.5, ych_avg + 8.2, M_CHURCH_STONE, M_RCLAY, 4.5)
    ab.add_quad(lr_ch.pt(5.3, -5.5, ych_avg + 8.2), lr_ch.pt(-9.3, -5.5, ych_avg + 8.2),
                lr_ch.pt(-9.3, 0.0, ych_avg + 13.0), lr_ch.pt(5.3, 0.0, ych_avg + 13.0), [(0, 0), (4, 0), (4, 2), (0, 2)], M_RCLAY)
    ab.add_quad(lr_ch.pt(-9.3, 5.5, ych_avg + 8.2), lr_ch.pt(5.3, 5.5, ych_avg + 8.2),
                lr_ch.pt(5.3, 0.0, ych_avg + 13.0), lr_ch.pt(-9.3, 0.0, ych_avg + 13.0), [(0, 0), (4, 0), (4, 2), (0, 2)], M_RCLAY)
    lr_ch.box(ab, 4.5, 10.5, -3.0, 3.0, ych_min - 3.5, ych_avg + 21.5, M_CHURCH_STONE, M_COPPER, 4.0)
    ab.add_textured_cyl(lr_ch.pt(7.5, 0.0, ych_avg + 21.5), lr_ch.pt(7.5, 0.0, ych_avg + 34.5), 3.1, 0.06, 8, M_COPPER, uv_scale=3.5, smooth=False)

    msk = MASKS["kassel_fuldatalbruecke_a44"]
    b_cnt = 0
    for obb in sorted(_OBBS_ALL["fuldatalbruecke"], key=lambda x: (round(x["cx"], 1), round(x["cz"], 1))):
        cx, cz = obb["cx"], obb["cz"]
        if not (msk["minX"] <= cx <= msk["maxX"] and msk["minZ"] <= cz <= msk["maxZ"]):
            continue
        if obb["area"] < 42.0 or obb["h_max"] > 17.0:
            continue  # Skip tiny sheds & stock bridge-pier artifacts!
        # Keep bridge corridor (+/-24 m from A 44 centerline) & Bergshausen church footprint clear!
        dv_br = abs(-(cx - cx_b) * lr.ux * 0.0 + (-(cx - cx_b) * math.sin(math.radians(deg_b)) + (cz - cz_b) * math.cos(math.radians(deg_b))))
        if dv_br < 24.0:
            continue
        if math.hypot(cx - 6858.0, cz - (-1068.0)) < 18.0:
            continue
        add_hessian_village_house(ab, fr, obb, rng)
        b_cnt += 1
    print(f"  [FULDATALBRUECKE] Built 755m Warren truss viaduct + 6 piers + Bergshausen church + {b_cnt} riverside village houses")

    # Lush Fulda Valley & Riverbank Oaks/Willows/Conifers (strictly outside bridge lanes & river water!)
    for kt in range(46):
        ut = -320.0 + kt * 14.5 + rng.uniform(-3.0, 3.0)
        for sv_t in (-1.0, 1.0):
            vt = sv_t * rng.uniform(22.0, 68.0)
            wx_t, wz_t = lr.wxz(ut, vt)
            if not (6450.0 <= wx_t <= 7180.0 and -1080.0 <= wz_t <= -720.0):
                continue
            gt = terrain_h(wx_t, wz_t, "fuldatalbruecke")
            if gt < 140.2:
                continue  # Don't put trees inside the Fulda River water!
            if min_road_dist(wx_t, wz_t, "fuldatalbruecke") < 5.5:
                continue
            # Fulda banks kept clear of legacy baked trees (DriveSim spawns real instanced PBR trees).
            pass

    return export_w12_glb(ab, mats, "Kassel_Fuldatalbruecke_A44", "kassel_fuldatalbruecke_a44")


# ==============================================================================
# GLB 2: AUTOBAHN A 7 / A 49 AUTOHOF LOHFELDENER RUESSEL & LOGISTICS GATEWAY
# ==============================================================================
def build_lohfeldener_ruessel_a7():
    clear_scene()
    ensure_textures()
    mats = make_w12_materials()
    fr = LocalFrame(*ANCHORS["kassel_lohfeldener_ruessel_a7"], zone="lohfeldener_ruessel")
    ab = ArchBuilder()
    rng = random.Random(3425302)

    # 1. ICONIC 182m CRIMSON-RED AUTOHOF LOHFELDENER RUESSEL MAIN COMPLEX (exact LoD2 cx=8688, cz=-2235.3, deg=-5.2!)
    #    Matches 06_wiki_autohof_kassel_1.jpg: bold crimson-red corrugated body + sweeping sawtooth solar-panel roofs!
    lr_ah = LocalRot(fr, 8688.0, -2235.3, deg=-5.2)
    yah_min, yah_max, yah_avg = lr_ah.min_max_h(-88.0, 88.0, -11.5, 11.5)
    y0 = max(yah_avg, terrain_h(8688.0, -2235.3, "lohfeldener_ruessel"))
    # Grounded concrete apron beneath main building
    lr_ah.box(ab, -90.0, 90.0, -12.0, 12.0, yah_min - 4.0, y0 + 0.12, M_CONC, M_CONC, 8.0)
    # Crimson-red corrugated main Autohof body (180 m x 21 m x 7.6 m!)
    lr_ah.box(ab, -88.0, 88.0, -10.5, 10.5, y0, y0 + 7.6, M_AUTOHOF_RED, M_DARK, 5.5)
    # Full-height recessed glazed restaurant/shop/trucker lounge bays along South (forecourt) & North (LKW park) fronts!
    for uk in range(-78, 82, 12):
        add_recessed_window(ab, lr_ah, "S", uk, y0 + 0.6, y0 + 5.2, 7.6, 10.5, M_DARK, M_GLASS, M_CONC, 0.28, proud_box=True)
        add_recessed_window(ab, lr_ah, "N", uk, y0 + 1.8, y0 + 5.2, 6.4, -10.5, M_DARK, M_GLASS, M_CONC, 0.24, proud_box=True)
    # Bold yellow-trimmed illuminated 'AUTOHOF LOHFELDENER RUESSEL' fascia banners on South & West facades!
    for uf_s in (-46.0, 0.0, 46.0):
        add_sign_plate(ab, lr_ah.pt(uf_s, 10.68, y0 + 6.45), lr_ah.ev, lr_ah.ez, 24.0, 2.0, "autohof_fascia", M_ATLAS, M_RED_SOLID, 0.12)
        add_sign_plate(ab, lr_ah.pt(uf_s, -10.68, y0 + 6.45), -lr_ah.ev, lr_ah.ez, 24.0, 2.0, "autohof_fascia", M_ATLAS, M_RED_SOLID, 0.12)
    add_sign_plate(ab, lr_ah.pt(-88.20, 0.0, y0 + 5.8), -lr_ah.eu, lr_ah.ez, 16.0, 2.2, "autohof_fascia", M_ATLAS, M_RED_SOLID, 0.12)

    # SIGNATURE SWEEPING SAWTOOTH PHOTOVOLTAIC SOLAR PULTDAECHERS (06_wiki_autohof_kassel_1.jpg!)
    # Three monumental wedge-shaped solar-clad roof bays rising to +14.6 m on the north ridge, sloping south!
    for (u0_r, u1_r) in ((-88.5, -34.0), (-29.0, 26.0), (31.0, 88.5)):
        y_lo, y_hi = y0 + 7.6, y0 + 14.8
        # Sweeping sloped PV solar roof deck facing South-Southeast!
        ab.add_quad(lr_ah.pt(u0_r, 10.9, y_lo), lr_ah.pt(u1_r, 10.9, y_lo),
                    lr_ah.pt(u1_r, -10.9, y_hi), lr_ah.pt(u0_r, -10.9, y_hi),
                    [(0, 0), (14, 0), (14, 6), (0, 6)], M_SOLAR_PV)
        # Tall dark-glazed north clerestory wall beneath high ridge
        ab.add_quad(lr_ah.pt(u1_r, -10.5, y_lo), lr_ah.pt(u0_r, -10.5, y_lo),
                    lr_ah.pt(u0_r, -10.5, y_hi), lr_ah.pt(u1_r, -10.5, y_hi),
                    [(0, 0), (12, 0), (12, 2), (0, 2)], M_GLASS)
        # End wedge gable triangles (dark steel + glass)
        ab.add_tri(lr_ah.pt(u0_r, -10.5, y_lo), lr_ah.pt(u0_r, 10.5, y_lo), lr_ah.pt(u0_r, -10.5, y_hi), [(0, 0), (4, 0), (0, 2)], M_DARK)
        ab.add_tri(lr_ah.pt(u1_r, 10.5, y_lo), lr_ah.pt(u1_r, -10.5, y_lo), lr_ah.pt(u1_r, -10.5, y_hi), [(0, 0), (4, 0), (0, 2)], M_DARK)

    # 2. DUAL HIGH-CLEARANCE GERMAN AUTOBAHN FUEL STATION CANOPIES (PKW + ACTROS LKW! cx=8787, cz=-2221)
    #    Generous wide 9.5 m drive-through truck bays & 6.2 m vertical clearance for semi-trucks!
    lr_fl = LocalRot(fr, 8787.1, -2216.0, deg=-5.1)
    yfl = terrain_h(8787.1, -2216.0, "lohfeldener_ruessel")
    # Concrete service-station forecourt slab flush with ground
    lr_fl.box(ab, -26.0, 26.0, -18.0, 18.0, yfl - 3.0, yfl + 0.08, M_CONC, M_CONC, 8.0)
    # High-clearance LKW / PKW Main Fuel Canopy (44 m x 19 m, underside at +6.2 m!)
    lr_fl.box(ab, -22.0, 22.0, -9.5, 9.5, yfl + 6.2, yfl + 7.65, M_YELLOW, M_WHITE, 6.0)
    lr_fl.box(ab, -22.2, 22.2, -9.7, 9.7, yfl + 6.15, yfl + 6.55, M_RED_SOLID, M_RED_SOLID, 6.0)
    # Illuminated Fuel Fascia Banners on all 4 canopy sides!
    add_sign_plate(ab, lr_fl.pt(0.0,  9.72, yfl + 7.05),  lr_fl.ev, lr_fl.ez, 24.0, 1.35, "fuel_fascia", M_ATLAS, M_YELLOW, 0.08)
    add_sign_plate(ab, lr_fl.pt(0.0, -9.72, yfl + 7.05), -lr_fl.ev, lr_fl.ez, 24.0, 1.35, "fuel_fascia", M_ATLAS, M_YELLOW, 0.08)
    add_sign_plate(ab, lr_fl.pt(-22.22, 0.0, yfl + 7.05), -lr_fl.eu, lr_fl.ez, 14.0, 1.35, "fuel_fascia", M_ATLAS, M_YELLOW, 0.08)
    add_sign_plate(ab, lr_fl.pt( 22.22, 0.0, yfl + 7.05),  lr_fl.eu, lr_fl.ez, 14.0, 1.35, "fuel_fascia", M_ATLAS, M_YELLOW, 0.08)
    # 4 Widely Spaced Fuel Dispenser Islands (9.5 m center-to-center -> huge clearance for Actros trucks!)
    for ui in (-14.25, -4.75, 4.75, 14.25):
        # Concrete raised island + steel yellow bollards at both ends
        lr_fl.box(ab, ui - 0.75, ui + 0.75, -6.5, 6.5, yfl, yfl + 0.24, M_CONC, M_CONC, 2.0)
        # Twin structural steel canopy columns + 3D fuel pump housings + glowing soffit strip
        for vp_c in (-4.8, 4.8):
            ab.add_textured_cyl(lr_fl.pt(ui, vp_c, yfl + 0.2), lr_fl.pt(ui, vp_c, yfl + 6.25), 0.34, 0.32, 10, M_WHITE, uv_scale=2.5)
        for vp_p in (-2.0, 2.0):
            lr_fl.box(ab, ui - 0.45, ui + 0.45, vp_p - 0.65, vp_p + 0.65, yfl + 0.24, yfl + 2.15, M_WHITE, M_RED_SOLID, 2.0)
            lr_fl.box(ab, ui - 0.48, ui + 0.48, vp_p - 0.45, vp_p + 0.45, yfl + 1.25, yfl + 1.80, M_DARK, M_DARK, 1.0)
        lr_fl.box(ab, ui - 0.30, ui + 0.30, -7.2, 7.2, yfl + 6.10, yfl + 6.22, M_LAMP, M_LAMP, 2.0)
    # Illuminated 24H Fuel Price Totem standing cleanly at forecourt entrance!
    pt_pr = lr_fl.pt(-27.5, 13.5, yfl)
    lr_fl.box(ab, -28.8, -26.2, 13.1, 13.9, yfl - 1.0, yfl + 7.2, M_DARK, M_YELLOW, 2.0)
    add_sign_plate(ab, pt_pr + Vector((0, 0, 4.2)), lr_fl.ev, lr_fl.ez, 2.4, 4.6, "price_totem", M_ATLAS, M_DARK, 0.48, double_sided=True)

    # 3. STANDALONE DRIVE-IN BURGER & CAFE PAVILION (exact LoD2 cx=8631.0, cz=-2178.5, deg=33.9, 06_wiki_autohof_kassel_1!)
    lr_bg = LocalRot(fr, 8631.0, -2178.5, deg=33.9)
    ybg_min, _, ybg_avg = lr_bg.min_max_h(-18.0, 18.0, -8.0, 8.0)
    lr_bg.box(ab, -17.5, 17.5, -7.8, 7.8, ybg_min - 3.5, ybg_avg + 5.2, M_DARK, M_ASP, 5.0)
    lr_bg.box(ab, -18.2, 18.2, -8.5, 8.5, ybg_avg + 4.4, ybg_avg + 5.5, M_RED_SOLID, M_ASP, 4.0)
    lr_bg.box(ab, -18.3, 18.3, -8.6, 8.6, ybg_avg + 5.38, ybg_avg + 5.58, M_YELLOW, M_ASP, 4.0)
    for uk_b in (-12.0, -4.0, 4.0, 12.0):
        add_recessed_window(ab, lr_bg, "S", uk_b, ybg_avg + 0.5, ybg_avg + 3.8, 5.2, 7.8, M_DARK, M_GLASS, M_CONC, 0.24, proud_box=True)
        add_recessed_window(ab, lr_bg, "N", uk_b, ybg_avg + 0.5, ybg_avg + 3.8, 5.2, -7.8, M_DARK, M_GLASS, M_CONC, 0.24, proud_box=True)
    add_sign_plate(ab, lr_bg.pt(0.0,  8.62, ybg_avg + 4.95),  lr_bg.ev, lr_bg.ez, 14.0, 1.3, "burger_drivein", M_ATLAS, M_RED_SOLID, 0.10)
    add_sign_plate(ab, lr_bg.pt(0.0, -8.62, ybg_avg + 4.95), -lr_bg.ev, lr_bg.ez, 14.0, 1.3, "burger_drivein", M_ATLAS, M_RED_SOLID, 0.10)

    # 4. ICONIC 36-METER ILLUMINATED AUTOBAHN PYLON TOTEM (exact LoD2 cx=8727.8, cz=-2165.2, 06_wiki_autohof_kassel_1!)
    lr_py = LocalRot(fr, 8727.8, -2165.2, deg=-5.2)
    ypy = terrain_h(8727.8, -2165.2, "lohfeldener_ruessel")
    # Heavy concrete pedestal + twin steel pylon core columns rising 34 m!
    lr_py.box(ab, -2.4, 2.4, -2.4, 2.4, ypy - 4.0, ypy + 2.2, M_CONC, M_CONC, 3.0)
    for up_c in (-1.15, 1.15):
        ab.add_textured_cyl(lr_py.pt(up_c, 0.0, ypy + 1.5), lr_py.pt(up_c, 0.0, ypy + 34.5), 0.52, 0.44, 10, M_STEEL, uv_scale=3.0)
    # 3 Giant 4-Sided Stacked Illuminated Autobahn Sign Cubes visible for kilometers down A 7 & A 49!
    cubes = [
        (13.5, 18.8, 5.0, "pylon_rest", M_BLUE),
        (20.0, 25.3, 5.0, "pylon_fuel", M_WHITE),
        (26.5, 32.5, 5.2, "pylon_top",  M_RED_SOLID),
    ]
    for zc0, zc1, cw, key_c, mat_c in cubes:
        hc = cw * 0.5
        zc_m = 0.5 * (zc0 + zc1)
        ch = zc1 - zc0
        lr_py.box(ab, -hc, hc, -hc, hc, ypy + zc0, ypy + zc1, mat_c, mat_c, 3.0)
        add_sign_plate(ab, lr_py.pt(0.0,  hc + 0.08, ypy + zc_m),  lr_py.ev, lr_py.ez, cw - 0.12, ch - 0.12, key_c, M_ATLAS, mat_c, 0.06)
        add_sign_plate(ab, lr_py.pt(0.0, -hc - 0.08, ypy + zc_m), -lr_py.ev, lr_py.ez, cw - 0.12, ch - 0.12, key_c, M_ATLAS, mat_c, 0.06)
        add_sign_plate(ab, lr_py.pt( hc + 0.08, 0.0, ypy + zc_m),  lr_py.eu, lr_py.ez, cw - 0.12, ch - 0.12, key_c, M_ATLAS, mat_c, 0.06)
        add_sign_plate(ab, lr_py.pt(-hc - 0.08, 0.0, ypy + zc_m), -lr_py.eu, lr_py.ez, cw - 0.12, ch - 0.12, key_c, M_ATLAS, mat_c, 0.06)
    # Iconic glowing golden twin arches crowning the 36.5 m pylon top!
    for ua_p in (-1.3, 1.3):
        ab.add_beam(lr_py.pt(ua_p - 0.9, 0.0, ypy + 32.5), lr_py.pt(ua_p, 0.0, ypy + 36.8), 0.55, 0.55, M_YELLOW)
        ab.add_beam(lr_py.pt(ua_p, 0.0, ypy + 36.8), lr_py.pt(ua_p + 0.9, 0.0, ypy + 32.5), 0.55, 0.55, M_YELLOW)

    # 5. EAST TRUCK WASH & SERVICE HALL (cx=8839.7, cz=-2234.9) + COMMERCIAL TRUCK CENTER (cx=8881.4, cz=-2064.2)!
    lr_tw = LocalRot(fr, 8839.7, -2234.9, deg=-5.2)
    ytw_min, _, ytw_avg = lr_tw.min_max_h(-21.0, 21.0, -15.0, 15.0)
    lr_tw.box(ab, -21.0, 21.0, -15.0, 15.0, ytw_min - 3.5, ytw_avg + 9.2, M_IND_SILVER, M_ASP, 5.5)
    lr_tw.box(ab, -21.2, 21.2, -15.2, 15.2, ytw_avg + 8.1, ytw_avg + 9.4, M_BLUE, M_DARK, 5.0)
    for uk_d in (-12.0, -4.0, 4.0, 12.0):
        add_recessed_window(ab, lr_tw, "S", uk_d, ytw_avg + 0.1, ytw_avg + 5.2, 4.4, 15.0, M_DARK, M_STEEL, M_CONC, 0.35, proud_box=True)
        add_recessed_window(ab, lr_tw, "N", uk_d, ytw_avg + 0.1, ytw_avg + 5.2, 4.4, -15.0, M_DARK, M_STEEL, M_CONC, 0.35, proud_box=True)

    # Modern Commercial Truck & Logistics Center south-east of A 49 loop (exact LoD2 cx=8881.4, cz=-2064.2, deg=-26.6!)
    lr_lg = LocalRot(fr, 8881.4, -2064.2, deg=-26.6)
    ylg_min, _, ylg_avg = lr_lg.min_max_h(-70.0, 70.0, -24.0, 24.0)
    lr_lg.box(ab, -68.0, 68.0, -20.0, 20.0, ylg_min - 4.0, ylg_avg + 11.4, M_IND_SILVER, M_ASP, 6.5)
    lr_lg.box(ab, -68.4, 68.4, -20.4, 20.4, ylg_avg + 10.2, ylg_avg + 11.7, M_DARK, M_DARK, 5.5)
    lr_lg.box(ab, -68.4, 68.4, -20.4, 20.4, ylg_avg + 9.5, ylg_avg + 10.2, M_BLUE, M_BLUE, 5.5)
    # Recessed truck loading bays + clerestory ribbon windows along logistics hall
    for uk_l in range(-56, 60, 14):
        add_recessed_window(ab, lr_lg, "N", uk_l, ylg_avg + 0.1, ylg_avg + 4.8, 4.2, -20.0, M_DARK, M_STEEL, M_CONC, 0.35, proud_box=True)
        add_recessed_window(ab, lr_lg, "N", uk_l, ylg_avg + 6.2, ylg_avg + 8.6, 8.5, -20.0, M_DARK, M_GLASS, M_CONC, 0.22, proud_box=True)
        add_recessed_window(ab, lr_lg, "S", uk_l, ylg_avg + 6.2, ylg_avg + 8.6, 8.5, 20.0, M_DARK, M_GLASS, M_CONC, 0.22, proud_box=True)
    # Rooftop PV solar array strips on logistics center
    for us_l in (-40.0, 0.0, 40.0):
        lr_lg.box(ab, us_l - 16.0, us_l + 16.0, -14.0, 14.0, ylg_avg + 11.6, ylg_avg + 12.1, M_DARK, M_SOLAR_PV, 6.0)

    # 6. OVERHEAD BLUE GERMAN AUTOBAHN GANTRY OVER A 7 (exact A 7 axis (8441.7,-2229.4)->(8879.6,-2607.4), deg=-40.8!)
    #    Portal columns strictly OUTSIDE A 7 carriageways (|v| = 21.5 m!), truss strictly >= 6.6 m clear above road!
    lr_a7 = LocalRot(fr, 8640.0, -2400.0, deg=-40.8)
    ya7 = max(terrain_h(*lr_a7.wxz(0.0, -8.0), "lohfeldener_ruessel"),
              terrain_h(*lr_a7.wxz(0.0,  8.0), "lohfeldener_ruessel"))
    for sv_a7 in (-21.5, 21.5):
        ab.add_beam(lr_a7.pt(0.0, sv_a7, ya7 - 2.5), lr_a7.pt(0.0, sv_a7, ya7 + 9.2), 0.60, 0.60, M_STEEL)
    ab.add_beam(lr_a7.pt(0.0, -21.8, ya7 + 6.8), lr_a7.pt(0.0, 21.8, ya7 + 6.8), 0.38, 0.38, M_STEEL)
    ab.add_beam(lr_a7.pt(0.0, -21.8, ya7 + 8.9), lr_a7.pt(0.0, 21.8, ya7 + 8.9), 0.38, 0.38, M_STEEL)
    for vg in range(-20, 20, 4):
        ab.add_beam(lr_a7.pt(0.0, vg, ya7 + 6.8), lr_a7.pt(0.0, vg + 2.0, ya7 + 8.9), 0.14, 0.14, M_STEEL)
        ab.add_beam(lr_a7.pt(0.0, vg + 2.0, ya7 + 8.9), lr_a7.pt(0.0, vg + 4.0, ya7 + 6.8), 0.14, 0.14, M_STEEL)
    add_sign_plate(ab, lr_a7.pt(0.0, -9.0, ya7 + 7.85), -lr_a7.eu, lr_a7.ez, 13.0, 3.4, "gantry_a7", M_ATLAS, M_STEEL, 0.16, double_sided=True)
    add_sign_plate(ab, lr_a7.pt(0.0,  9.0, ya7 + 7.85),  lr_a7.eu, lr_a7.ez, 13.0, 3.4, "gantry_a7", M_ATLAS, M_STEEL, 0.16, double_sided=True)

    # 7. TALL 22m GALVANIZED HIGH-MAST LKW PARKING FLOODLIGHT TOWERS & PERIMETER GREENBELT TREES!
    for u_hm in (-72.0, -36.0, 0.0, 36.0, 72.0):
        for v_hm in (-42.0, -88.0):
            wx_m, wz_m = lr_ah.wxz(u_hm, v_hm)
            if min_road_dist(wx_m, wz_m, "lohfeldener_ruessel") < 5.0:
                continue
            pm = fr.terrain_pt(wx_m, wz_m)
            ab.add_textured_cyl(pm - Vector((0, 0, 1.0)), pm + Vector((0, 0, 22.0)), 0.32, 0.14, 8, M_STEEL, uv_scale=4.0)
            ab.add_beam(pm + Vector((-2.0, 0, 21.8)), pm + Vector((2.0, 0, 21.8)), 0.25, 0.25, M_DARK)
            ab.add_beam(pm + Vector((-1.8, 0, 21.55)), pm + Vector((1.8, 0, 21.55)), 0.35, 0.12, M_LAMP)
    # Highway embankments kept clear of legacy baked trees (DriveSim spawns real instanced PBR trees).

    return export_w12_glb(ab, mats, "Kassel_Lohfeldener_Ruessel_A7", "kassel_lohfeldener_ruessel_a7")


# ==============================================================================
# GLB 3: KASSEL-WEHLHEIDEN / GOETHESTERN & ADVENTSKIRCHE / FRIEDRICH-EBERT-STRASSE
# ==============================================================================
def build_wehlheiden_goethestern():
    clear_scene()
    ensure_textures()
    mats = make_w12_materials()
    fr = LocalFrame(*ANCHORS["kassel_wehlheiden_goethestern"], zone="goethestern")
    ab = ArchBuilder()
    rng = random.Random(3411903)

    # 1. ICONIC ADVENTSKIRCHE KASSEL (exact LoD2 cx=5019.4, cz=-6869.9, 07_wiki_goethestern_1.jpg!)
    #    Massive 34.5 m weathered-sandstone square bell tower + postwar diamond-lattice Betonglas nave!
    lr_ak = LocalRot(fr, 5019.4, -6869.9, deg=-8.5)
    yak_min, _, yak_avg = lr_ak.min_max_h(-18.0, 18.0, -10.0, 10.0)
    y0_ak = max(yak_avg, terrain_h(5019.4, -6869.9, "goethestern"))
    # A. Weathered-Sandstone Neo-Gothic Square Bell Tower (West end, u=-14.5..-4.5, h=34.5 m!)
    lr_ak.box(ab, -15.0, -4.6, -5.4, 5.4, yak_min - 4.0, y0_ak + 17.5, M_CHURCH_STONE, M_RSLATE, 4.5)
    # Pitched dark-slate stone shoulder taper at +17.5..+20.5 m (clearly visible in 07_wiki_goethestern_1.jpg!)
    lr_ak.box(ab, -14.1, -5.5, -4.6, 4.6, y0_ak + 17.4, y0_ak + 32.8, M_CHURCH_STONE, M_CHURCH_STONE, 4.2)
    # Crisp flat limestone crown balustrade parapet (+32.6..+34.6 m, exact postwar flat-top silhouette!)
    lr_ak.box(ab, -14.4, -5.2, -4.9, 4.9, y0_ak + 32.6, y0_ak + 34.6, M_CREAM, M_CONC, 3.5)
    # Corner stepped sandstone buttresses on tower + tall louvered Gothic belfry lancets on all 4 faces!
    for su_b in (-15.1, -4.5):
        for sv_b in (-5.5, 5.5):
            lr_ak.box(ab, su_b - 0.65, su_b + 0.65, sv_b - 0.65, sv_b + 0.65, yak_min - 3.5, y0_ak + 18.0, M_CHURCH_STONE, M_CHURCH_STONE, 3.5)
    for side_t, wc in (("N", -4.6), ("S", 4.6), ("W", -14.1), ("E", -5.5)):
        along = -9.8 if side_t in ("N", "S") else 0.0
        add_recessed_window(ab, lr_ak, side_t, along - 1.3, y0_ak + 22.5, y0_ak + 30.8, 1.55, wc, M_CHURCH_STONE, M_DARK, M_CHURCH_STONE, 0.34, proud_box=True)
        add_recessed_window(ab, lr_ak, side_t, along + 1.3, y0_ak + 22.5, y0_ak + 30.8, 1.55, wc, M_CHURCH_STONE, M_DARK, M_CHURCH_STONE, 0.34, proud_box=True)
    # B. Iconic Postwar Modernist Diamond-Lattice Betonglas Nave (u=-4.6..+18.5, v=-8.8..+8.8, h=14.2 m!)
    lr_ak.box(ab, -4.6, 18.5, -8.8, 8.8, yak_min - 4.0, y0_ak + 12.6, M_ADVENT_LATTICE, M_COPPER, 4.0)
    # Stone sanctuary end pilasters & high clerestory ribbon under patinated copper nave roof!
    lr_ak.box(ab, -4.8, -2.2, -9.1, 9.1, yak_min - 3.5, y0_ak + 13.0, M_CHURCH_STONE, M_CHURCH_STONE, 4.2)
    lr_ak.box(ab, 16.5, 18.8, -9.1, 9.1, yak_min - 3.5, y0_ak + 13.0, M_CHURCH_STONE, M_CHURCH_STONE, 4.2)
    # Raised clerestory gallery + low-pitched patinated copper nave roof
    lr_ak.box(ab, -4.4, 18.2, -6.2, 6.2, y0_ak + 12.6, y0_ak + 15.2, M_GLASS, M_COPPER, 4.0)
    n0_a, n1_a = lr_ak.pt(-4.8, -9.4, y0_ak + 12.6), lr_ak.pt(19.0, -9.4, y0_ak + 12.6)
    s0_a, s1_a = lr_ak.pt(-4.8,  9.4, y0_ak + 12.6), lr_ak.pt(19.0,  9.4, y0_ak + 12.6)
    r0_a, r1_a = lr_ak.pt(-4.8,  0.0, y0_ak + 16.8), lr_ak.pt(19.0,  0.0, y0_ak + 16.8)
    ab.add_quad(n1_a, n0_a, r0_a, r1_a, [(0, 0), (6, 0), (6, 3), (0, 3)], M_COPPER)
    ab.add_quad(s0_a, s1_a, r1_a, r0_a, [(0, 0), (6, 0), (6, 3), (0, 3)], M_COPPER)
    ab.add_tri(lr_ak.pt(18.8, 9.1, y0_ak + 12.6), lr_ak.pt(18.8, -9.1, y0_ak + 12.6), lr_ak.pt(18.8, 0.0, y0_ak + 16.8), [(0, 0), (4, 0), (2, 2)], M_CHURCH_STONE)

    # 2. EXACT RAILS.JSON.GZ KVG TRAM 4/8 COBBLESTONE TRACKBED, RAILS & CATENARY (STRICTLY ZERO STATIC TRAMS!)
    msk = MASKS["kassel_wehlheiden_goethestern"]
    mast_pts = []
    for tr in _RR_ALL.get("rails_goethestern", []):
        pts = [p for p in tr["pts"] if msk["minX"] - 8.0 <= p[0] <= msk["maxX"] + 8.0 and msk["minZ"] - 8.0 <= p[2] <= msk["maxZ"] + 8.0]
        if len(pts) < 2:
            continue
        # Subsample every ~14 m along exact real tram curve for lean, super-smooth rail ribbons!
        sampled = [pts[0]]
        acc = 0.0
        for p in pts[1:]:
            d = math.hypot(p[0] - sampled[-1][0], p[2] - sampled[-1][2])
            acc += d
            if acc >= 14.0:
                sampled.append(p)
                acc = 0.0
        if math.hypot(pts[-1][0] - sampled[-1][0], pts[-1][2] - sampled[-1][2]) > 2.0:
            sampled.append(pts[-1])
        for k in range(len(sampled) - 1):
            x0r, y0r, z0r = sampled[k]
            x1r, y1r, z1r = sampled[k + 1]
            dx, dz = x1r - x0r, z1r - z0r
            dl = math.hypot(dx, dz)
            if dl < 0.5:
                continue
            nx, nz = -dz / dl, dx / dl
            g0 = terrain_h(x0r, z0r, "goethestern") + 0.14
            g1 = terrain_h(x1r, z1r, "goethestern") + 0.14
            # Cobblestone tram track strip (1.1 m half-width per single track) + 2 steel rails + overhead wire!
            ab.add_quad(fr.pt(x0r + nx * 1.05, z0r + nz * 1.05, g0), fr.pt(x1r + nx * 1.05, z1r + nz * 1.05, g1),
                        fr.pt(x1r - nx * 1.05, z1r - nz * 1.05, g1), fr.pt(x0r - nx * 1.05, z0r - nz * 1.05, g0),
                        [(0, 0), (dl / 4.0, 0), (dl / 4.0, 0.8), (0, 0.8)], M_COBBLE)
            for rv in (-0.72, 0.72):
                ab.add_beam(fr.pt(x0r + nx * rv, z0r + nz * rv, g0 + 0.04),
                            fr.pt(x1r + nx * rv, z1r + nz * rv, g1 + 0.04), 0.07, 0.07, M_STEEL)
            ab.add_beam(fr.pt(x0r, z0r, g0 + 5.85), fr.pt(x1r, z1r, g1 + 5.85), 0.04, 0.04, M_DARK)
            # Place catenary mast on outer curb clear of roadway every ~38 m!
            if k % 3 == 0:
                mx, mz = x0r + nx * 3.8, z0r + nz * 3.8
                if all(math.hypot(mx - ox, mz - oz) > 28.0 for ox, oz in mast_pts) and min_road_dist(mx, mz, "goethestern") >= 2.6:
                    mast_pts.append((mx, mz))
                    pm = fr.terrain_pt(mx, mz)
                    ab.add_cyl(pm - Vector((0, 0, 0.5)), pm + Vector((0, 0, 6.8)), 0.11, 0.08, 7, M_DARK)
                    ab.add_beam(pm + Vector((0, 0, 6.0)), fr.pt(x0r, z0r, g0 + 5.95), 0.06, 0.06, M_DARK)

    # KVG Tram 4/8 Shelters + H Signs + LED DFI Boards at Querallee/Goethestern & Goethestrasse (strictly outside lanes!)
    for (sx, sz, sdeg) in ((4966.0, -7066.5, -8.0), (4972.0, -6913.5, 1.0)):
        lr_sh = LocalRot(fr, sx, sz, deg=sdeg)
        ysh = terrain_h(sx, sz, "goethestern") + 0.14
        lr_sh.box(ab, -6.5, 6.5, -1.2, 1.2, ysh - 1.0, ysh + 0.18, M_CONC, M_CONC, 3.0)
        lr_sh.box(ab, -5.5, 5.5, -0.95, 0.95, ysh + 2.55, ysh + 2.74, M_DARK, M_STEEL, 2.0)
        lr_sh.box(ab, -5.2, 5.2, 0.72, 0.86, ysh + 0.20, ysh + 2.55, M_GLASS, M_DARK, 2.0)
        for ux_s in (-5.0, 0.0, 5.0):
            ab.add_cyl(lr_sh.pt(ux_s, 0.75, ysh), lr_sh.pt(ux_s, 0.75, ysh + 2.6), 0.06, 0.06, 6, M_DARK)
        ab.add_cyl(lr_sh.pt(7.8, 0.0, ysh), lr_sh.pt(7.8, 0.0, ysh + 3.2), 0.05, 0.05, 6, M_STEEL)
        add_sign_plate(ab, lr_sh.pt(7.8, 0.0, ysh + 2.85), -lr_sh.eu, lr_sh.ez, 0.62, 0.62, "bus_stop_h", M_ATLAS, M_ATLAS, 0.04, double_sided=True)
        add_sign_plate(ab, lr_sh.pt(-7.8, 0.0, ysh + 2.85), -lr_sh.eu, lr_sh.ez, 2.8, 1.4, "kvg_dfi_w12", M_ATLAS, M_DARK, 0.14, double_sided=True)

    # 3. REAL INDIVIDUAL HVBG LoD2 4-5 STORY GRUENDERZEIT PERIMETER HOUSES ALONG GOETHESTERN & FRIEDRICH-EBERT-STRASSE!
    built_g = 0
    for obb in sorted(_OBBS_ALL["goethestern"], key=lambda x: (round(x["cx"], 1), round(x["cz"], 1))):
        cx, cz = obb["cx"], obb["cz"]
        if not (msk["minX"] <= cx <= msk["maxX"] and msk["minZ"] <= cz <= msk["maxZ"]):
            continue
        if obb["area"] < 120.0 or obb["h_med"] < 5.5:
            continue
        # Exclude hand-crafted Adventskirche footprint & immediate churchyard forecourt!
        if 4994.0 <= cx <= 5060.0 and -6894.0 <= cz <= -6846.0:
            continue
        on_blvd = (-7095.0 <= cz <= -6880.0)
        add_gruenderzeit_block(ab, fr, obb, rng, on_boulevard=on_blvd, lean_windows=True)
        built_g += 1
    print(f"  [GOETHESTERN] Built Adventskirche + exact rails.json.gz KVG tracks + {built_g} Gruenderzeit blocks")

    # 4. LUSH BOULEVARD TREES ALONG FRIEDRICH-EBERT-STRASSE, GOETHESTERN & ADVENTSKIRCHE PLAZA (strictly clear of roads!)
    tree_candidates = []
    # Friedrich-Ebert-Strasse twin boulevard tree rows
    for xt in range(4835, 5075, 24):
        zt_c = -7082.0 + (xt - 4820.0) / 515.0 * 72.0
        tree_candidates.extend([(xt, zt_c - 9.5), (xt, zt_c + 9.5)])
    # Goethestern plaza corners & Adventskirche churchyard
    tree_candidates.extend([
        (4928, -6890), (4964, -6890), (4928, -6928), (4966, -6928),
        (4998, -6890), (5040, -6890), (5042, -6854), (4996, -6854),
        (5060, -6922), (5015, -6922), (4890, -6895), (4890, -6925),
    ])
    # Goethestern kept clear of legacy baked trees (DriveSim spawns real instanced PBR trees).

    return export_w12_glb(ab, mats, "Kassel_Wehlheiden_Goethestern", "kassel_wehlheiden_goethestern")


if __name__ == "__main__":
    ensure_textures()
    builders = [
        ("kassel_fuldatalbruecke_a44",    build_fuldatalbruecke_a44),
        ("kassel_lohfeldener_ruessel_a7", build_lohfeldener_ruessel_a7),
        ("kassel_wehlheiden_goethestern", build_wehlheiden_goethestern),
    ]
    only_arg = None
    for a in sys.argv:
        if a.startswith("--only="):
            only_arg = set(a.split("=", 1)[1].split(","))

    print("\n=== BUILDING WAVE 12: FULDATALBRUECKE A44 + AUTOHOF LOHFELDENER RUESSEL + GOETHESTERN ===")
    tot_tris, tot_kb = 0, 0.0
    for stem, fn in builders:
        if only_arg and stem not in only_arg:
            continue
        tris, kb = fn()
        tot_tris += tris
        tot_kb += kb
    print(f"=== COMPLETE: {tot_tris} total tris | {tot_kb/1024.0:.2f} MB across exported GLBs ===\n")
