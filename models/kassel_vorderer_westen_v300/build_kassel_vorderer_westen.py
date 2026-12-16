# -*- coding: utf-8 -*-
"""
Modular 3-GLB 3D Architectural Builder for Wave 8:
  1. kassel_loewenburg_bergpark.glb         (Romantic 1793 neo-Gothic Loewenburg Castle
                                             in UNESCO Bergpark Wilhelmshoehe: crenellated
                                             central Bergfried keep, Gothic Burgkapelle w/
                                             stained glass & white/slate Dachreiter spire,
                                             stepped-gable Rittersaal, 5 corner turrets,
                                             curtain wall, stone bridge & drawbridge,
                                             pleasure garden parterre & Habichtswald woods)
  2. kassel_kongress_palais_wehlheiden.glb  (Monumental 1914 Kongress Palais Kassel /
                                             Stadthalle w/ 6-column portico, copper cupola
                                             dome, clay hipped roof, Holger-Boerner-Platz
                                             fountains, formal Stadtgarten rose-garden mall,
                                             49m travertine high-rise, KVG Tram 4/8 stop w/
                                             blue-yellow KVG tram & flanking Gruenderzeit blocks)
  3. kassel_vorderer_westen_bebelplatz.glb  (Kassel-Vorderer Westen & Bebelplatz: iconic
                                             40m twin-tower Neo-Gothic Friedenskirche w/
                                             copper spires, Bebelplatz cobblestone market
                                             square, stone kiosk pavilion, fountain, German
                                             Litfasssaeule, KVG Tram 4/8 hub & ornate 4-5 story
                                             Gruenderzeit blocks w/ Erker turrets & cafe awnings)

Strictly English/German identifiers and comments (ZERO Cyrillic).
Strictly ZERO blocky placeholder cars.
"""

import os
import sys
import json
import math
import random

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_ROOT = "/home/user/Documents/driving-simulator.blend/models"
sys.path.insert(0, MODELS_ROOT)
sys.path.insert(0, SCRIPT_DIR)

import kvg_dfi_helper as kdfi

from vorderer_westen_common import (
    ANCHORS, MASKS, OBBS_JSON, terrain_h, min_road_dist, ensure_textures,
    LocalFrame, LocalRot, make_vw8_materials, export_vw8_glb,
    add_sign_plate, add_recessed_window, add_vorderer_westen_block, add_kvg_tram,
    add_deciduous_tree, add_conifer_tree, add_streetlamp, clear_scene, ArchBuilder,
    M_CASTLE, M_LIMESTONE, M_CREAM, M_OCHRE, M_TERRA, M_ROSE, M_RCLAY, M_RSLATE,
    M_COPPER, M_STAINED, M_COBBLE, M_GRAVEL, M_CONC, M_ASP, M_GRASS, M_ATLAS,
    M_WHITE, M_DARK, M_STEEL, M_GLASS, M_KVG_BLUE, M_YELLOW, M_WATER, M_WOOD,
    M_BRICK, M_ROSE_BED, M_BARK, M_LEAF1, M_LEAF2, M_PINE, M_LAMP,
)
from mathutils import Vector

with open(OBBS_JSON, "r") as _f:
    _ALL_OBBS = json.load(_f)["obbs"]


# ==============================================================================
# GLB 1: ROMANTIC NEO-GOTHIC LOEWENBURG CASTLE (UNESCO BERGPARK WILHELMSHOEHE)
# ==============================================================================
def build_loewenburg_bergpark():
    clear_scene()
    ensure_textures()
    mats = make_vw8_materials()
    fr = LocalFrame(*ANCHORS["kassel_loewenburg_bergpark"])
    ab = ArchBuilder()
    rng = random.Random(3413181)

    # Exact HVBG LoD2 cluster: X=455..512, Z=-6564..-6517, angled -25.0 deg!
    lr = LocalRot(fr, 486.0, -6542.0, deg=-25.0)
    yc_min, yc_max, yc_avg = lr.min_max_h(-28.0, 28.0, -24.0, 24.0)
    y0 = max(yc_avg + 0.5, terrain_h(486.0, -6542.0))

    # 1. MASSIVE STONE CASTLE PROMONTORY PLATFORM, DRY MOAT & CRENELLATED OUTER CURTAIN WALL (ZINNENMAUER!)
    lr.box(ab, -27.0, 27.0, -23.0, 23.0, yc_min - 9.0, y0, M_CASTLE, M_COBBLE, 5.5)
    # Outer Crenellated Curtain Wall enclosing castle terrace (leaving south-west drawbridge gate open!)
    wall_h = y0 + 4.4
    lr.box(ab, -27.2, 27.2, -23.2, -21.8, y0, wall_h, M_CASTLE, M_CASTLE, 4.0)  # North curtain
    lr.box(ab, 25.8, 27.2, -23.2, 23.2, y0, wall_h, M_CASTLE, M_CASTLE, 4.0)    # East bastion overlooking Kassel!
    lr.box(ab, -27.2, -25.8, -23.2, 23.2, y0, wall_h, M_CASTLE, M_CASTLE, 4.0)  # West curtain
    lr.box(ab, -27.2, -4.5, 21.8, 23.2, y0, wall_h, M_CASTLE, M_CASTLE, 4.0)    # South-west curtain
    lr.box(ab, 4.5, 27.2, 21.8, 23.2, y0, wall_h, M_CASTLE, M_CASTLE, 4.0)      # South-east curtain
    # Authentic medieval stone battlements (Zinnen / merlons!) along curtain wall crown (04_wiki_loewenburg_2.jpg!)
    for um in range(-26, 27, 3):
        lr.box(ab, um - 0.75, um + 0.75, -23.25, -21.75, wall_h, wall_h + 1.15, M_CASTLE, M_CASTLE, 2.0)
        if abs(um) > 4.5:
            lr.box(ab, um - 0.75, um + 0.75, 21.75, 23.25, wall_h, wall_h + 1.15, M_CASTLE, M_CASTLE, 2.0)
    for vm in range(-22, 23, 3):
        lr.box(ab, 25.75, 27.25, vm - 0.75, vm + 0.75, wall_h, wall_h + 1.15, M_CASTLE, M_CASTLE, 2.0)
        lr.box(ab, -27.25, -25.75, vm - 0.75, vm + 0.75, wall_h, wall_h + 1.15, M_CASTLE, M_CASTLE, 2.0)

    # ARCHED STONE GATEHOUSE, STONE MOAT BRIDGE & TIMBER DRAWBRIDGE (South entry, v = +22..+36 m!)
    lr.box(ab, -5.8, 5.8, 18.5, 23.5, y0, y0 + 11.2, M_CASTLE, M_CASTLE, 4.0)
    # Recessed dark medieval gate arch portal + timber drawbridge deck + twin stone bridge piers
    lr.box(ab, -2.4, 2.4, 23.2, 23.65, y0 + 0.1, y0 + 4.8, M_DARK, M_DARK, 2.0)
    lr.box(ab, -2.6, 2.6, 23.0, 35.5, y0 - 0.35, y0 + 0.25, M_WOOD, M_WOOD, 2.5)
    for su_b in (-2.6, 2.6):
        lr.box(ab, su_b - 0.35, su_b + 0.35, 23.0, 35.5, y0 + 0.25, y0 + 1.35, M_CASTLE, M_CASTLE, 2.0)
    for vb_p in (27.0, 33.0):
        ab.add_textured_cyl(lr.pt(0.0, vb_p, yc_min - 5.0), lr.pt(0.0, vb_p, y0 - 0.2), 2.5, 2.2, 10, M_CASTLE, uv_scale=4.0)

    # 2. TOWERING CRENELLATED CENTRAL KEEP (BERGFRIED, exact LoD2 cx=509.7, cz=-6547.3 -> u=+21.5, v=+2.0, h=+29.5 m!)
    ku, kv = 21.5, 2.0
    # Massive battered square medieval stone keep rising 29.5 m above castle terrace!
    lr.box(ab, ku - 5.4, ku + 5.4, kv - 5.4, kv + 5.4, yc_min - 6.0, y0 + 23.5, M_CASTLE, M_CASTLE, 4.5)
    # Corbeled stone machicolation gallery overhanging top + crenellated keep parapet (+23.5..+26.8 m!)
    lr.box(ab, ku - 6.0, ku + 6.0, kv - 6.0, kv + 6.0, y0 + 22.8, y0 + 25.0, M_CASTLE, M_CASTLE, 4.0)
    for dm in (-5.0, -2.5, 0.0, 2.5, 5.0):
        lr.box(ab, ku + dm - 0.68, ku + dm + 0.68, kv - 6.05, kv - 4.9, y0 + 25.0, y0 + 26.5, M_CASTLE, M_CASTLE, 2.0)
        lr.box(ab, ku + dm - 0.68, ku + dm + 0.68, kv + 4.9, kv + 6.05, y0 + 25.0, y0 + 26.5, M_CASTLE, M_CASTLE, 2.0)
        lr.box(ab, ku - 6.05, ku - 4.9, kv + dm - 0.68, kv + dm + 0.68, y0 + 25.0, y0 + 26.5, M_CASTLE, M_CASTLE, 2.0)
        lr.box(ab, ku + 4.9, ku + 6.05, kv + dm - 0.68, kv + dm + 0.68, y0 + 25.0, y0 + 26.5, M_CASTLE, M_CASTLE, 2.0)
    # Recessed narrow Gothic keep windows & octagonal watch turret rising to +32 m!
    for zk in (y0 + 9.0, y0 + 15.5):
        add_recessed_window(ab, lr, "E", kv, zk, zk + 3.0, 1.35, ku + 5.4, M_CASTLE, M_DARK, M_CASTLE, 0.28, proud_box=True)
        add_recessed_window(ab, lr, "S", ku, zk, zk + 3.0, 1.35, kv + 5.4, M_CASTLE, M_DARK, M_CASTLE, 0.28, proud_box=True)
    pk_t = lr.pt(ku - 2.4, kv + 2.4, y0 + 24.5)
    ab.add_textured_cyl(pk_t, pk_t + Vector((0, 0, 5.0)), 2.3, 2.2, 12, M_CASTLE, uv_scale=3.8)
    ab.add_textured_cyl(pk_t + Vector((0, 0, 5.0)), pk_t + Vector((0, 0, 10.6)), 2.6, 0.08, 12, M_RSLATE, uv_scale=3.5)

    # 3. ICONIC NEO-GOTHIC CASTLE CHAPEL (BURGKAPELLE, exact LoD2 north-center u=+7.0, v=-16.0, 04_wiki_loewenburg_1.jpg!)
    cu, cv = 7.0, -16.0
    p_ch = lr.pt(cu, cv, y0)
    ab.add_textured_cyl(p_ch - Vector((0, 0, 4.0)), p_ch + Vector((0, 0, 13.5)), 6.6, 6.4, 8, M_CASTLE, uv_scale=4.5, smooth=False)
    # 6 Protruding Gothic Stone Buttresses with pointed pinnacles around chapel apse (04_wiki_loewenburg_1!)
    for kb in range(6):
        ang = math.radians(kb * 60.0)
        bu, bv = cu + math.cos(ang) * 6.8, cv + math.sin(ang) * 6.8
        pb = lr.pt(bu, bv, y0)
        ab.add_textured_cyl(pb - Vector((0, 0, 2.0)), pb + Vector((0, 0, 12.8)), 0.95, 0.72, 6, M_CASTLE, uv_scale=3.5, smooth=False)
        ab.add_textured_cyl(pb + Vector((0, 0, 12.8)), pb + Vector((0, 0, 16.0)), 0.85, 0.04, 6, M_CASTLE, uv_scale=3.0, smooth=False)
        # Tall Gothic stained-glass lancet windows nestled between buttresses!
        ang_w = ang + math.radians(30.0)
        wu, wv = cu + math.cos(ang_w) * 6.45, cv + math.sin(ang_w) * 6.45
        nv_w = (lr.eu * math.cos(ang_w) + lr.ev * math.sin(ang_w)).normalized()
        tv_w = lr.ez.cross(nv_w).normalized()
        pw0 = lr.pt(wu, wv, y0 + 3.8)
        ab.add_quad(pw0 - tv_w * 1.15 + nv_w * 0.12, pw0 + tv_w * 1.15 + nv_w * 0.12,
                    pw0 + tv_w * 1.15 + lr.ez * 5.8 + nv_w * 0.12, pw0 - tv_w * 1.15 + lr.ez * 5.8 + nv_w * 0.12,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_STAINED)
    # Steep dark-slate hexagonal chapel roof + SIGNATURE WHITE LANTERN & NEEDLE SPIRE (Dachreiter, h=+31.5 m!)
    ab.add_textured_cyl(p_ch + Vector((0, 0, 13.5)), p_ch + Vector((0, 0, 19.2)), 7.2, 1.8, 8, M_RSLATE, uv_scale=4.0, smooth=False)
    ab.add_textured_cyl(p_ch + Vector((0, 0, 18.6)), p_ch + Vector((0, 0, 23.2)), 1.68, 1.62, 8, M_WHITE, uv_scale=3.0, smooth=False)
    ab.add_textured_cyl(p_ch + Vector((0, 0, 23.2)), p_ch + Vector((0, 0, 31.8)), 1.98, 0.04, 8, M_RSLATE, uv_scale=3.0, smooth=False)

    # 4. STEPPED-GABLE KNIGHTS' HALL (RITTERSAAL) & DAMENBAU / HERRENBAU RESIDENTIAL WINGS (04_wiki_loewenburg_2!)
    wings = [
        (-12.5, -13.5, 21.0, 11.5, 13.2, True),   # North Rittersaal w/ stepped medieval gables (Treppengiebel!)
        (-16.5,   3.5, 11.5, 22.0, 11.4, False),  # West Herrenbau wing
        ( 16.0,  14.2, 11.2, 12.6, 11.6, False),  # East Damenbau wing cleanly south of Bergfried!
    ]
    for wu, wv, wl, wd, wh, has_step_gable in wings:
        hl, hd = wl * 0.5, wd * 0.5
        lr.box(ab, wu - hl, wu + hl, wv - hd, wv + hd, y0 - 3.0, y0 + wh, M_CASTLE, M_RSLATE, 4.5)
        # Steep dark-slate gable roof
        if wl >= wd:
            rh = 5.2
            n0, n1 = lr.pt(wu - hl - 0.3, wv - hd - 0.4, y0 + wh), lr.pt(wu + hl + 0.3, wv - hd - 0.4, y0 + wh)
            s0, s1 = lr.pt(wu - hl - 0.3, wv + hd + 0.4, y0 + wh), lr.pt(wu + hl + 0.3, wv + hd + 0.4, y0 + wh)
            r0, r1 = lr.pt(wu - hl - 0.3, wv, y0 + wh + rh), lr.pt(wu + hl + 0.3, wv, y0 + wh + rh)
            ab.add_quad(n1, n0, r0, r1, [(0, 0), (5, 0), (5, 2), (0, 2)], M_RSLATE)
            ab.add_quad(s0, s1, r1, r0, [(0, 0), (5, 0), (5, 2), (0, 2)], M_RSLATE)
            # Signature Stepped Medieval Stone Gables (Treppengiebel!) at both ends!
            if has_step_gable:
                for su_g in (wu - hl, wu + hl):
                    for step_k in range(5):
                        frac = step_k / 5.0
                        sw_k = hd * (1.0 - frac * 0.82)
                        lr.box(ab, su_g - 0.55, su_g + 0.55, wv - sw_k, wv + sw_k, y0 + wh + frac * rh, y0 + wh + (frac + 0.26) * rh, M_CASTLE, M_CASTLE, 2.5)
            # Gothic paired recessed windows
            for uk in range(int(wu - hl + 3), int(wu + hl - 2), 5):
                add_recessed_window(ab, lr, "S", uk, y0 + 2.6, y0 + 5.8, 1.5, wv + hd, M_CASTLE, M_GLASS, M_CASTLE, 0.24, proud_box=True)
                add_recessed_window(ab, lr, "S", uk, y0 + 7.4, y0 + 10.6, 1.5, wv + hd, M_CASTLE, M_GLASS, M_CASTLE, 0.24, proud_box=True)
                add_recessed_window(ab, lr, "N", uk, y0 + 7.4, y0 + 10.6, 1.5, wv - hd, M_CASTLE, M_GLASS, M_CASTLE, 0.24, proud_box=True)
        else:
            rh = 4.6
            w0, w1 = lr.pt(wu - hl - 0.4, wv - hd - 0.3, y0 + wh), lr.pt(wu - hl - 0.4, wv + hd + 0.3, y0 + wh)
            e0, e1 = lr.pt(wu + hl + 0.4, wv - hd - 0.3, y0 + wh), lr.pt(wu + hl + 0.4, wv + hd + 0.3, y0 + wh)
            r0, r1 = lr.pt(wu, wv - hd - 0.3, y0 + wh + rh), lr.pt(wu, wv + hd + 0.3, y0 + wh + rh)
            ab.add_quad(w0, w1, r1, r0, [(0, 0), (5, 0), (5, 2), (0, 2)], M_RSLATE)
            ab.add_quad(e1, e0, r0, r1, [(0, 0), (5, 0), (5, 2), (0, 2)], M_RSLATE)
            ab.add_tri(lr.pt(wu - hl, wv + hd, y0 + wh), lr.pt(wu + hl, wv + hd, y0 + wh), lr.pt(wu, wv + hd, y0 + wh + rh), [(0, 0), (2, 0), (1, 1)], M_CASTLE)
            ab.add_tri(lr.pt(wu + hl, wv - hd, y0 + wh), lr.pt(wu - hl, wv - hd, y0 + wh), lr.pt(wu, wv - hd, y0 + wh + rh), [(0, 0), (2, 0), (1, 1)], M_CASTLE)
            for vk in range(int(wv - hd + 3), int(wv + hd - 2), 5):
                add_recessed_window(ab, lr, "E", vk, y0 + 2.6, y0 + 5.6, 1.4, wu + hl, M_CASTLE, M_GLASS, M_CASTLE, 0.24, proud_box=True)
                add_recessed_window(ab, lr, "E", vk, y0 + 7.2, y0 + 10.0, 1.4, wu + hl, M_CASTLE, M_GLASS, M_CASTLE, 0.24, proud_box=True)
                add_recessed_window(ab, lr, "W", vk, y0 + 7.2, y0 + 10.0, 1.4, wu - hl, M_CASTLE, M_GLASS, M_CASTLE, 0.24, proud_box=True)

    # 5. FIVE ROUND MEDIEVAL CORNER & COURTYARD DEFENSIVE TURRETS (metric masonry UVs!)
    turrets = [
        (-25.5, -21.5, 3.4, 15.8, True),   # NW conical stone turret
        (-25.5,  21.5, 3.8, 12.2, False),  # SW romantic crenellated bastion turret
        ( 25.5,  21.5, 4.2, 13.8, False),  # SE viewing bastion overlooking Kassel
        ( -1.5,  -7.5, 3.1, 18.2, True),   # Inner courtyard stair turret w/ pointed cone spire
        (-10.5,  14.5, 3.2, 15.0, True),   # Gate flank turret
    ]
    for tu, tv, tr, th, has_cone in turrets:
        pt = lr.pt(tu, tv, y0 - 4.0)
        ab.add_textured_cyl(pt, pt + Vector((0, 0, th + 4.0)), tr, tr * 0.96, 14, M_CASTLE, uv_scale=4.2)
        # Corbeled stone turret crown
        ab.add_textured_cyl(pt + Vector((0, 0, th + 3.2)), pt + Vector((0, 0, th + 4.4)), tr * 1.12, tr * 1.15, 14, M_CASTLE, uv_scale=3.8)
        if has_cone:
            ab.add_textured_cyl(pt + Vector((0, 0, th + 4.4)), pt + Vector((0, 0, th + 10.4)), tr * 1.16, 0.05, 14, M_RSLATE, uv_scale=3.8)

    # 6. FORMAL TRIANGULAR BAROQUE CASTLE PLEASURE GARDEN (North of Loewenburg, 01_sat_loewenburg_z18.png!)
    y_gd = terrain_h(484.0, -6490.0)
    lr_gd = LocalRot(fr, 484.0, -6492.0, deg=12.0)
    lr_gd.box(ab, -12.0, 12.0, -18.0, 18.0, y_gd - 3.5, y_gd + 0.16, M_CASTLE, M_GRAVEL, 6.0)
    lr_gd.box(ab, -9.5, -1.5, -15.0, 15.0, y_gd + 0.15, y_gd + 0.35, M_GRASS, M_GRASS, 4.0)
    lr_gd.box(ab,  1.5,  9.5, -15.0, 15.0, y_gd + 0.15, y_gd + 0.35, M_GRASS, M_GRASS, 4.0)
    ab.add_textured_cyl(lr_gd.pt(0.0, 0.0, y_gd + 0.15), lr_gd.pt(0.0, 0.0, y_gd + 0.85), 2.8, 2.7, 12, M_CASTLE, uv_scale=3.0)
    ab.add_textured_cyl(lr_gd.pt(0.0, 0.0, y_gd + 0.78), lr_gd.pt(0.0, 0.0, y_gd + 0.90), 2.3, 2.3, 12, M_WATER, uv_scale=3.0)

    # UNESCO Loewenburg Stele beside drawbridge entrance (ZERO legacy baked trees — DriveSim spawns real instanced PBR trees!)
    p_st = lr.g_pt(8.5, 36.0)
    add_sign_plate(ab, p_st + Vector((0, 0, 2.2)), lr.ev, lr.ez, 1.5, 3.6, "unesco_loewenburg", M_ATLAS, M_DARK, 0.22, double_sided=True)

    return export_vw8_glb(ab, mats, "Kassel_Loewenburg_Bergpark", "kassel_loewenburg_bergpark")


# ==============================================================================
# GLB 2: KONGRESS PALAIS KASSEL (STADTHALLE) + STADTGARTEN + WEHLHEIDEN / KIRCHWEG
# ==============================================================================
def build_kongress_palais_wehlheiden():
    clear_scene()
    ensure_textures()
    mats = make_vw8_materials()
    fr = LocalFrame(*ANCHORS["kassel_kongress_palais_wehlheiden"])
    ab = ArchBuilder()
    rng = random.Random(3413182)

    # 1. MONUMENTAL 1914 KONGRESS PALAIS KASSEL / STADTHALLE (exact LoD2 cx=4115.1, cz=-7159.8, 75.4 x 41.1 m, deg=-0.4!)
    lr_kp = LocalRot(fr, 4115.1, -7159.8, deg=-0.4)
    yk_min, yk_max, yk_avg = lr_kp.min_max_h(-38.0, 38.0, -24.0, 48.0)
    yk0 = max(yk_avg, terrain_h(4115.1, -7145.0))

    # A. Paved Ceremonial Forecourt (Holger-Boerner-Platz, v = +32..+74 m facing Friedrich-Ebert-Strasse!)
    lr_kp.box(ab, -36.0, 36.0, 20.0, 74.0, yk_min - 4.5, yk0 + 0.12, M_LIMESTONE, M_COBBLE, 8.0)
    # Twin symmetrical stone forecourt fountains on Holger-Boerner-Platz
    for uf in (-18.5, 18.5):
        pf = lr_kp.pt(uf, 56.0, yk0 + 0.12)
        ab.add_textured_cyl(pf, pf + Vector((0, 0, 0.85)), 4.6, 4.5, 16, M_LIMESTONE, uv_scale=3.5)
        ab.add_textured_cyl(pf + Vector((0, 0, 0.78)), pf + Vector((0, 0, 0.92)), 4.1, 4.1, 16, M_WATER, uv_scale=3.5)
        ab.add_textured_cyl(pf + Vector((0, 0, 0.80)), pf + Vector((0, 0, 2.35)), 0.75, 0.32, 10, M_LIMESTONE, uv_scale=2.5)

    # B. Main Neoclassical Limestone Ballroom Palace Hall (75.4 m wide x 41.1 m deep x 17.5 m cornice!)
    hu_k, hv_k = 37.7, 20.6
    lr_kp.box(ab, -hu_k - 0.3, hu_k + 0.3, -hv_k - 0.3, hv_k + 0.3, yk_min - 5.0, yk0 + 3.2, M_LIMESTONE, M_LIMESTONE, 5.0)
    lr_kp.box(ab, -hu_k, hu_k, -hv_k, hv_k, yk0 + 3.2, yk0 + 17.4, M_LIMESTONE, M_RCLAY, 5.5)
    lr_kp.box(ab, -hu_k - 0.4, hu_k + 0.4, -hv_k - 0.4, hv_k + 0.4, yk0 + 16.9, yk0 + 17.9, M_LIMESTONE, M_LIMESTONE, 4.5)
    # Steep Warm Red-Clay Hipped Palace Roof (02_sat_kongress_palais_z18.png!)
    e_y, r_y = yk0 + 17.8, yk0 + 25.4
    n0, n1 = lr_kp.pt(-hu_k - 0.8, -hv_k - 0.8, e_y), lr_kp.pt(hu_k + 0.8, -hv_k - 0.8, e_y)
    s0, s1 = lr_kp.pt(-hu_k - 0.8, hv_k + 0.8, e_y), lr_kp.pt(hu_k + 0.8, hv_k + 0.8, e_y)
    r0, r1 = lr_kp.pt(-hu_k + 17.0, 0.0, r_y), lr_kp.pt(hu_k - 17.0, 0.0, r_y)
    ab.add_quad(n1, n0, r0, r1, [(0, 0), (14, 0), (14, 5), (0, 5)], M_RCLAY)
    ab.add_quad(s0, s1, r1, r0, [(0, 0), (14, 0), (14, 5), (0, 5)], M_RCLAY)
    ab.add_tri(n0, s0, r0, [(0, 0), (8, 0), (4, 5)], M_RCLAY)
    ab.add_tri(s1, n1, r1, [(0, 0), (8, 0), (4, 5)], M_RCLAY)
    # Towering Patinated Green-Copper Octagonal Cupola Dome & Lantern crowning the Stadthalle!
    pk_d = lr_kp.pt(0.0, 0.0, r_y - 0.6)
    ab.add_textured_cyl(pk_d, pk_d + Vector((0, 0, 4.6)), 7.2, 7.0, 8, M_LIMESTONE, uv_scale=4.5, smooth=False)
    ab.add_textured_cyl(pk_d + Vector((0, 0, 1.0)), pk_d + Vector((0, 0, 3.8)), 7.25, 7.25, 8, M_GLASS, uv_scale=4.0, smooth=False)
    ab.add_textured_cyl(pk_d + Vector((0, 0, 4.6)), pk_d + Vector((0, 0, 8.8)), 7.3, 4.4, 8, M_COPPER, uv_scale=4.5, smooth=False)
    ab.add_textured_cyl(pk_d + Vector((0, 0, 8.8)), pk_d + Vector((0, 0, 11.4)), 4.4, 1.2, 8, M_COPPER, uv_scale=4.0, smooth=False)
    ab.add_textured_cyl(pk_d + Vector((0, 0, 11.4)), pk_d + Vector((0, 0, 14.8)), 1.25, 0.08, 8, M_COPPER, uv_scale=3.0, smooth=False)

    # Tall Recessed Ballroom Windows on Main Hall Wings (South, North, East, West!)
    for uk in (-30.0, -23.0, 23.0, 30.0):
        add_recessed_window(ab, lr_kp, "S", uk, yk0 + 4.2, yk0 + 10.6, 3.2, hv_k, M_WHITE, M_GLASS, M_LIMESTONE, 0.28, proud_box=True, add_pediment=True)
        add_recessed_window(ab, lr_kp, "S", uk, yk0 + 12.2, yk0 + 15.8, 2.8, hv_k, M_WHITE, M_GLASS, M_LIMESTONE, 0.26, proud_box=True)
    for vk in (-12.0, -4.0, 4.0, 12.0):
        add_recessed_window(ab, lr_kp, "E", vk, yk0 + 4.2, yk0 + 10.6, 3.4, hu_k, M_WHITE, M_GLASS, M_LIMESTONE, 0.28, proud_box=True, add_pediment=True)
        add_recessed_window(ab, lr_kp, "W", vk, yk0 + 4.2, yk0 + 10.6, 3.4, -hu_k, M_WHITE, M_GLASS, M_LIMESTONE, 0.28, proud_box=True, add_pediment=True)

    # C. MONUMENTAL GRAND SOUTH ENTRANCE WING & 6-COLUMN IONIC PORTICO (exact LoD2 cx=4115.3, cz=-7126.1 -> v=+20..+46 m!)
    lr_kp.box(ab, -14.5, 14.5, hv_k - 1.0, 40.5, yk_min - 4.0, yk0 + 16.5, M_LIMESTONE, M_RCLAY, 5.0)
    # Steep red-clay pitched gable roof over projecting south foyer wing
    w0_f, w1_f = lr_kp.pt(-15.0, hv_k - 2.0, yk0 + 16.5), lr_kp.pt(-15.0, 46.8, yk0 + 16.5)
    e0_f, e1_f = lr_kp.pt( 15.0, hv_k - 2.0, yk0 + 16.5), lr_kp.pt( 15.0, 46.8, yk0 + 16.5)
    rf0, rf1 = lr_kp.pt(0.0, hv_k - 2.0, yk0 + 23.0), lr_kp.pt(0.0, 46.8, yk0 + 23.0)
    ab.add_quad(w0_f, w1_f, rf1, rf0, [(0, 0), (8, 0), (8, 4), (0, 4)], M_RCLAY)
    ab.add_quad(e1_f, e0_f, rf0, rf1, [(0, 0), (8, 0), (8, 4), (0, 4)], M_RCLAY)
    # Sweeping ceremonial stone steps + 6 colossal classical columns + 'KONGRESS PALAIS KASSEL' pediment!
    for st in range(6):
        lr_kp.box(ab, -15.5, 15.5, 40.5, 47.0 + (5 - st) * 0.75, yk_min - 2.0, yk0 + 0.35 + st * 0.45, M_LIMESTONE, M_LIMESTONE, 4.0)
    for uc_p in (-11.5, -6.9, -2.3, 2.3, 6.9, 11.5):
        ab.add_textured_cyl(lr_kp.pt(uc_p, 45.4, yk0 + 2.8), lr_kp.pt(uc_p, 45.4, yk0 + 14.4), 0.72, 0.58, 14, M_LIMESTONE, uv_scale=3.8)
        lr_kp.box(ab, uc_p - 0.85, uc_p + 0.85, 44.5, 46.3, yk0 + 14.2, yk0 + 15.0, M_LIMESTONE, M_LIMESTONE, 2.0)
    lr_kp.box(ab, -15.0, 15.0, 40.2, 46.8, yk0 + 14.8, yk0 + 17.4, M_LIMESTONE, M_LIMESTONE, 4.0)
    add_sign_plate(ab, lr_kp.pt(0.0, 46.96, yk0 + 16.1), lr_kp.ev, lr_kp.ez, 13.8, 2.55, "kongress_palais_sign", M_ATLAS, M_LIMESTONE, 0.12)
    ab.add_tri(lr_kp.pt(-15.0, 46.8, yk0 + 17.4), lr_kp.pt(15.0, 46.8, yk0 + 17.4), rf1, [(0, 0), (6, 0), (3, 2)], M_LIMESTONE)
    for ud_f in (-7.0, 0.0, 7.0):
        add_recessed_window(ab, lr_kp, "S", ud_f, yk0 + 3.2, yk0 + 9.2, 3.2, 40.5, M_WHITE, M_GLASS, M_LIMESTONE, 0.28, proud_box=True)

    # 2. ICONIC 49 m WHITE LIMESTONE HIGH-RISE OFFICE TOWER WEST OF STADTHALLE (exact LoD2 cx=4047.5, cz=-7167.9, 04_wiki_kongress_palais_2!)
    lr_hr = LocalRot(fr, 4047.5, -7167.9, deg=-0.5)
    yhr_min, _, yhr_avg = lr_hr.min_max_h(-18.5, 18.5, -7.0, 7.0)
    lr_hr.box(ab, -18.5, 18.5, -7.0, 7.0, yhr_min - 4.0, yhr_avg + 38.0, M_WHITE, M_ASP, 5.0)
    lr_hr.box(ab, -18.7, 18.7, -7.2, 7.2, yhr_avg + 37.6, yhr_avg + 38.6, M_DARK, M_STEEL, 4.0)
    for fl_h in range(9):
        z0_h = yhr_avg + 3.2 + fl_h * 3.7
        for uk_h in range(-15, 16, 6):
            add_recessed_window(ab, lr_hr, "S", uk_h, z0_h, z0_h + 2.2, 4.2, 7.0, M_DARK, M_GLASS, M_WHITE, 0.18, proud_box=True)
            add_recessed_window(ab, lr_hr, "N", uk_h, z0_h, z0_h + 2.2, 4.2, -7.0, M_DARK, M_GLASS, M_WHITE, 0.18, proud_box=True)

    # 3. FORMAL TERRACED ROSE-GARDEN MALL (STADTGARTEN, South across Friedrich-Ebert-Strasse: X=4096..4134, Z=-7065..-6948!)
    for ks in range(7):
        z_a = -7062.0 + ks * 16.0
        z_b = z_a + 16.0
        y_sg = terrain_h(4115.0, 0.5 * (z_a + z_b)) + 0.14
        lr_sg = LocalRot(fr, 4115.0, 0.5 * (z_a + z_b), deg=0.0)
        lr_sg.box(ab, -16.0, 16.0, -8.0, 8.0, y_sg - 2.5, y_sg, M_LIMESTONE, M_GRAVEL, 6.0)
        lr_sg.box(ab, -9.5, 9.5, -6.5, 6.5, y_sg, y_sg + 0.12, M_GRASS, M_GRASS, 5.0)
        # Formal blooming crimson rose beds along center mall (ZERO legacy baked trees)!
        lr_sg.box(ab, -3.2, 3.2, -4.5, 4.5, y_sg + 0.12, y_sg + 0.42, M_ROSE_BED, M_ROSE_BED, 2.5)

    # 4. KVG TRAM 4/8 'KONGRESS PALAIS' BOULEVARD + SKY-BLUE & YELLOW KVG TRAM (Z = -7079, 04_wiki_kongress_palais_2!)
    lr_tr = LocalRot(fr, 4185.0, -7079.0, deg=0.2)
    for ks in range(18):
        u0 = -162.0 + ks * 18.0
        u1 = u0 + 18.0
        y0_t, y1_t = terrain_h(*lr_tr.wxz(u0, 0.0)) + 0.12, terrain_h(*lr_tr.wxz(u1, 0.0)) + 0.12
        ab.add_quad(lr_tr.pt(u0, 2.7, y0_t), lr_tr.pt(u1, 2.7, y1_t), lr_tr.pt(u1, -2.7, y1_t), lr_tr.pt(u0, -2.7, y0_t), [(0, 0), (4, 0), (4, 1.5), (0, 1.5)], M_COBBLE)
        for rv in (-2.05, -0.65, 0.65, 2.05):
            ab.add_beam(lr_tr.pt(u0, rv, y0_t + 0.05), lr_tr.pt(u1, rv, y1_t + 0.05), 0.08, 0.08, M_STEEL)
        for wv in (-1.35, 1.35):
            ab.add_beam(lr_tr.pt(u0, wv, y0_t + 5.85), lr_tr.pt(u1, wv, y1_t + 5.85), 0.04, 0.04, M_DARK)
        if ks % 2 == 0:
            pm = lr_tr.pt(u0, 0.0, y0_t)
            ab.add_cyl(pm - Vector((0, 0, 0.5)), pm + Vector((0, 0, 7.0)), 0.12, 0.08, 7, M_DARK)
            ab.add_beam(pm + Vector((0, 0, 6.1)) - lr_tr.ev * 2.2, pm + Vector((0, 0, 6.1)) + lr_tr.ev * 2.2, 0.08, 0.08, M_DARK)
    # KVG Kongress Palais Tram Stop (NO static tram car — DriveSim spawns live NGT6C trams on active rails!)
    ys_kp = terrain_h(4115.0, -7079.0) + 0.34
    for sv_p in (-4.4, 4.4):
        lr_tr.box(ab, -88.0, -52.0, sv_p - 1.35, sv_p + 1.35, ys_kp - 1.2, ys_kp, M_CONC, M_CONC, 3.0)
        lr_tr.box(ab, -76.0, -64.0, sv_p - 1.0, sv_p + 1.0, ys_kp + 2.55, ys_kp + 2.72, M_DARK, M_STEEL, 2.0)
        # ONE authentic 1.10 x 0.90 m cantilevered silver-post flag-mounted KVG DFI facing ALONG tram boulevard (-lr_tr.eu)!
        kdfi.add_kvg_dfi_pole(
            ab, lr_tr.pt(-56.0, sv_p + (0.82 if sv_p > 0 else -0.82), ys_kp), -lr_tr.eu,
            -lr_tr.ev if sv_p > 0 else lr_tr.ev,
            lambda c, fd, w, h, th: add_sign_plate(ab, c, fd, lr_tr.ez, w, h, "kvg_dfi_vw", M_ATLAS, M_DARK, th, double_sided=True),
            mat_silver=M_STEEL, mat_dark=M_DARK, mat_blue=M_KVG_BLUE, mat_yellow=M_YELLOW,
            mat_white=M_WHITE, cab_w=1.10, cab_h=0.90,
        )

    # 5. FLANKING REAL HVBG LoD2 GRUENDERZEIT BLOCKS INSIDE [4020..4365, -7195..-6940]!
    msk = MASKS["kassel_kongress_palais_wehlheiden"]
    for obb in sorted(_ALL_OBBS, key=lambda x: (round(x["cx"], 1), round(x["cz"], 1))):
        cx, cz = obb["cx"], obb["cz"]
        if not (msk["minX"] <= cx <= msk["maxX"] and msk["minZ"] <= cz <= msk["maxZ"]):
            continue
        if obb["area"] < 75.0:
            continue
        # Exclude hand-crafted Kongress Palais, 49 m high-rise & Stadtgarten center
        if (4030.0 <= cx <= 4165.0 and -7195.0 <= cz <= -7085.0):
            continue
        on_blvd = (-7115.0 <= cz <= -7040.0) or (4075.0 <= cx <= 4155.0)
        add_vorderer_westen_block(ab, fr, obb, rng, on_boulevard=on_blvd)

    return export_vw8_glb(ab, mats, "Kassel_Kongress_Palais_Wehlheiden", "kassel_kongress_palais_wehlheiden")


# ==============================================================================
# GLB 3: KASSEL-VORDERER WESTEN & BEBELPLATZ (FRIEDENSKIRCHE + MARKET SQUARE!)
# ==============================================================================
def build_vorderer_westen_bebelplatz():
    clear_scene()
    ensure_textures()
    mats = make_vw8_materials()
    fr = LocalFrame(*ANCHORS["kassel_vorderer_westen_bebelplatz"])
    ab = ArchBuilder()
    rng = random.Random(3413183)

    # 1. ICONIC NEO-GOTHIC FRIEDENSKIRCHE OVERLOOKING BEBELPLATZ (exact LoD2 nave 4610.7,-7108.3 + twin 40m towers!)
    lr_fk = LocalRot(fr, 4610.7, -7108.3, deg=15.5)
    yf_min, _, yf_avg = lr_fk.min_max_h(-14.0, 14.0, -14.0, 14.0)
    yf0 = max(yf_avg, terrain_h(4610.7, -7108.3))
    # Sandstone Gothic Church Nave (15 m x 23 m x 16.5 m eaves + steep copper-green pitched roof!)
    lr_fk.box(ab, -7.5, 11.5, -11.5, 11.5, yf_min - 4.0, yf0 + 16.5, M_CASTLE, M_COPPER, 5.0)
    n0, n1 = lr_fk.pt(-7.8, -11.9, yf0 + 16.5), lr_fk.pt(11.8, -11.9, yf0 + 16.5)
    s0, s1 = lr_fk.pt(-7.8,  11.9, yf0 + 16.5), lr_fk.pt(11.8,  11.9, yf0 + 16.5)
    r0, r1 = lr_fk.pt(-7.8, 0.0, yf0 + 25.5), lr_fk.pt(11.8, 0.0, yf0 + 25.5)
    ab.add_quad(n1, n0, r0, r1, [(0, 0), (5, 0), (5, 3), (0, 3)], M_COPPER)
    ab.add_quad(s0, s1, r1, r0, [(0, 0), (5, 0), (5, 3), (0, 3)], M_COPPER)
    ab.add_tri(lr_fk.pt(11.5, 11.5, yf0 + 16.5), lr_fk.pt(11.5, -11.5, yf0 + 16.5), lr_fk.pt(11.5, 0.0, yf0 + 25.5), [(0, 0), (4, 0), (2, 3)], M_CASTLE)
    # Tall Gothic stained-glass church windows along South, North AND East choir gable facing Bebelplatz!
    for uk_c in (-3.0, 2.5, 8.0):
        add_recessed_window(ab, lr_fk, "S", uk_c, yf0 + 4.5, yf0 + 13.8, 2.6, 11.5, M_CASTLE, M_STAINED, M_CASTLE, 0.30, proud_box=True)
        add_recessed_window(ab, lr_fk, "N", uk_c, yf0 + 4.5, yf0 + 13.8, 2.6, -11.5, M_CASTLE, M_STAINED, M_CASTLE, 0.30, proud_box=True)
    # Grand Neo-Gothic East Choir Facade (facing Bebelplatz!): stone buttresses, arched entry portal, triple stained-glass lancets & rose window!
    for vb_e in (-10.8, -5.0, 5.0, 10.8):
        lr_fk.box(ab, 11.3, 12.6, vb_e - 0.65, vb_e + 0.65, yf_min - 3.0, yf0 + 16.0, M_CASTLE, M_CASTLE, 3.5)
    add_recessed_window(ab, lr_fk, "E",  0.0, yf0 + 0.6, yf0 + 4.6, 3.0, 11.5, M_CASTLE, M_DARK, M_CASTLE, 0.34, proud_box=True)
    add_recessed_window(ab, lr_fk, "E", -2.8, yf0 + 6.2, yf0 + 13.6, 1.85, 11.5, M_CASTLE, M_STAINED, M_CASTLE, 0.30, proud_box=True)
    add_recessed_window(ab, lr_fk, "E",  0.0, yf0 + 5.8, yf0 + 14.4, 2.35, 11.5, M_CASTLE, M_STAINED, M_CASTLE, 0.30, proud_box=True)
    add_recessed_window(ab, lr_fk, "E",  2.8, yf0 + 6.2, yf0 + 13.6, 1.85, 11.5, M_CASTLE, M_STAINED, M_CASTLE, 0.30, proud_box=True)
    add_recessed_window(ab, lr_fk, "E", -7.8, yf0 + 5.5, yf0 + 12.0, 1.9, 11.5, M_CASTLE, M_STAINED, M_CASTLE, 0.28, proud_box=True)
    add_recessed_window(ab, lr_fk, "E",  7.8, yf0 + 5.5, yf0 + 12.0, 1.9, 11.5, M_CASTLE, M_STAINED, M_CASTLE, 0.28, proud_box=True)
    # Circular Neo-Gothic stained-glass rose window high in East gable!
    p_rw = lr_fk.pt(11.68, 0.0, yf0 + 19.6)
    ab.add_textured_cyl(p_rw - lr_fk.eu * 0.22, p_rw + lr_fk.eu * 0.16, 2.35, 2.35, 16, M_CASTLE, M_STAINED, uv_scale=2.5)
    # TWIN TOWERING 40.2 m NEO-GOTHIC SANDSTONE BELL TOWERS W/ PATINATED COPPER-GREEN SPIRES (04_wiki_bebelplatz_2!)
    for (tx, tz, th) in ((4599.4, -7108.0, 40.2), (4601.1, -7114.3, 39.7)):
        lr_tw = LocalRot(fr, tx, tz, deg=15.2)
        yt = terrain_h(tx, tz)
        lr_tw.box(ab, -3.5, 3.5, -3.4, 3.4, yt - 4.0, yt + 28.5, M_CASTLE, M_COPPER, 4.5)
        lr_tw.box(ab, -3.75, 3.75, -3.65, 3.65, yt + 27.6, yt + 28.8, M_CASTLE, M_CASTLE, 4.0)
        # Louvered Gothic belfry arched openings
        for side_t in ("S", "E", "N", "W"):
            add_recessed_window(ab, lr_tw, side_t, 0.0, yt + 20.0, yt + 26.2, 2.2, 3.4 if side_t in ("S", "E") else -3.4, M_CASTLE, M_DARK, M_CASTLE, 0.28, proud_box=True)
        # Steep octagonal patinated green-copper Gothic pyramid spire rising to 40.2 m!
        pt_s = lr_tw.pt(0.0, 0.0, yt + 28.6)
        ab.add_textured_cyl(pt_s, pt_s + Vector((0, 0, th - 28.4)), 3.7, 0.04, 8, M_COPPER, uv_scale=4.0, smooth=False)

    # 2. GRAND TREE-LINED COBBLESTONE BEBELPLATZ MARKET SQUARE (exact open square X=4650..4682, Z=-7074..-7046!)
    lr_bp = LocalRot(fr, 4666.0, -7061.5, deg=-0.8)
    yb_min, yb_max, yb_avg = lr_bp.min_max_h(-15.5, 15.5, -12.5, 12.5)
    yb0 = max(yb_avg + 0.14, terrain_h(4666.0, -7061.5) + 0.14)
    # Open cobblestone market plaza terrace strictly clear of surrounding LoD2 perimeter blocks!
    lr_bp.box(ab, -15.5, 15.5, -12.5, 12.5, yb_min - 2.5, yb0, M_CASTLE, M_COBBLE, 6.5)
    # Historic Bebelplatz Sandstone Pavilion / Kiosk on south-west rim (04_wiki_bebelplatz_1.jpg!)
    lr_bp.box(ab, -13.5, -6.5, 1.5, 9.5, yb0 - 1.0, yb0 + 4.4, M_LIMESTONE, M_RSLATE, 4.0)
    lr_bp.box(ab, -13.8, -6.2, 1.2, 9.8, yb0 + 4.2, yb0 + 4.8, M_LIMESTONE, M_DARK, 3.0)
    add_recessed_window(ab, lr_bp, "E", 5.5, yb0 + 0.6, yb0 + 3.4, 3.6, -6.5, M_LIMESTONE, M_GLASS, M_LIMESTONE, 0.24, proud_box=True)
    # Historic Bebelplatz Octagonal Stone Market Fountain centered in open square!
    pf_b = lr_bp.pt(3.5, -1.5, yb0)
    ab.add_textured_cyl(pf_b, pf_b + Vector((0, 0, 0.95)), 4.0, 3.9, 8, M_CASTLE, uv_scale=3.0, smooth=False)
    ab.add_textured_cyl(pf_b + Vector((0, 0, 0.85)), pf_b + Vector((0, 0, 1.02)), 3.4, 3.4, 8, M_WATER, uv_scale=3.0)
    ab.add_textured_cyl(pf_b + Vector((0, 0, 0.90)), pf_b + Vector((0, 0, 3.4)), 0.65, 0.35, 8, M_CASTLE, uv_scale=2.5)
    ab.add_textured_cyl(pf_b + Vector((0, 0, 2.2)), pf_b + Vector((0, 0, 2.55)), 1.65, 1.40, 8, M_CASTLE, uv_scale=2.5)
    # Iconic German Cylindrical Litfasssaeule Poster Column at NE boulevard entrance to Bebelplatz (04_wiki_bebelplatz_2!)
    pl_f = lr_bp.pt(13.5, -10.5, yb0)
    ab.add_textured_cyl(pl_f, pl_f + Vector((0, 0, 0.45)), 0.72, 0.70, 12, M_CONC, uv_scale=2.0)
    ab.add_textured_cyl(pl_f + Vector((0, 0, 0.45)), pl_f + Vector((0, 0, 3.45)), 0.66, 0.66, 12, M_WHITE, uv_scale=2.0)
    for pf_dir in (Vector((0.92, -0.38, 0.0)), Vector((0.38, 0.92, 0.0)), Vector((-0.85, 0.52, 0.0))):
        n_pf = pf_dir.normalized()
        add_sign_plate(ab, pl_f + n_pf * 0.68 + Vector((0, 0, 1.95)), n_pf, lr_bp.ez, 1.05, 2.45, "litfass_poster", M_ATLAS, M_DARK, 0.05)
    ab.add_textured_cyl(pl_f + Vector((0, 0, 3.45)), pl_f + Vector((0, 0, 3.95)), 0.80, 0.55, 12, M_COPPER, uv_scale=2.0)

    # 3. Stock Friedrich-Ebert-Strasse KVG cobblestone tram tracks & stops remain 100% unobstructed (NO duplicate tracks or static trams!)

    # Bebelplatz kept clear of legacy baked trees (DriveSim spawns real instanced PBR trees).

    # 4. ALL REAL HVBG LoD2 4-5 STORY GRUENDERZEIT & JUGENDSTIL PERIMETER BLOCKS AROUND BEBELPLATZ!
    msk = MASKS["kassel_vorderer_westen_bebelplatz"]
    for obb in sorted(_ALL_OBBS, key=lambda x: (round(x["cx"], 1), round(x["cz"], 1))):
        cx, cz = obb["cx"], obb["cz"]
        if not (msk["minX"] <= cx <= msk["maxX"] and msk["minZ"] <= cz <= msk["maxZ"]):
            continue
        if obb["area"] < 75.0:
            continue
        # Exclude hand-crafted Friedenskirche nave & towers
        if 4590.0 <= cx <= 4626.0 and -7125.0 <= cz <= -7094.0:
            continue
        on_blvd = (-7115.0 <= cz <= -7025.0)
        add_vorderer_westen_block(ab, fr, obb, rng, on_boulevard=on_blvd)

    return export_vw8_glb(ab, mats, "Kassel_Vorderer_Westen_Bebelplatz", "kassel_vorderer_westen_bebelplatz")


if __name__ == "__main__":
    ensure_textures()
    builders = [
        ("kassel_loewenburg_bergpark",        build_loewenburg_bergpark),
        ("kassel_kongress_palais_wehlheiden", build_kongress_palais_wehlheiden),
        ("kassel_vorderer_westen_bebelplatz", build_vorderer_westen_bebelplatz),
    ]
    only_arg = None
    for a in sys.argv:
        if a.startswith("--only="):
            only_arg = set(a.split("=", 1)[1].split(","))

    print("\n=== BUILDING WAVE 8: LOEWENBURG + KONGRESS PALAIS + BEBELPLATZ / VORDERER WESTEN ===")
    tot_tris, tot_kb = 0, 0.0
    for stem, fn in builders:
        if only_arg and stem not in only_arg:
            continue
        tris, kb = fn()
        tot_tris += tris
        tot_kb += kb
    print(f"=== COMPLETE: {tot_tris} total tris | {tot_kb/1024.0:.2f} MB across exported GLBs ===\n")
