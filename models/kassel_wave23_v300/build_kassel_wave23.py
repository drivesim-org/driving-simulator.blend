#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 23 Modular Hero Builder for DriveSim (Lake Edersee Dam & North Hesse Hilltop Castles):
  1. edersee_edertalsperre_dam.glb            (1914 Curved Greywacke Gravity Dam, Twin Towers, 39 Spillway Bays, Kraftwerk Hemfurth)
  2. edersee_schloss_waldeck.glb              (12th-c. Hilltop Fortress Schloss Waldeck, Waldecker Bergbahn, Stadtkirche & Town)
  3. bad_wildungen_schloss_friedrichstein.glb (17th-c. Baroque Palace Schloss Friedrichstein, Alt-Wildungen Kirche & Fachwerk)

Strictly English/German identifiers, signage, and comments (ZERO Cyrillic).
Strictly baseline JPEG / PNG textures (0 WebP, 0 Draco, 0 SOF2).
ZERO baked stick-trees; ZERO static vehicles; deep cliff & valley foundation skirts.
"""

import os
import sys
import json
import math
import random

from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave23_common import (
    ANCHORS, MASKS, OBBS_JSON, W23_ATLAS_UVS,
    ArchBuilder, LocalFrame, LocalRot, clear_scene,
    ensure_textures, make_w23_materials, export_w23_glb,
    terrain_h, add_sign_plate, add_recessed_window, add_hillside_house,
    M_DAM_STONE, M_CASTLE, M_FACHWERK, M_BAROQUE, M_OCHRE, M_CREAM, M_TERRA,
    M_RSLATE, M_RCLAY, M_COPPER, M_FOAM, M_COBBLE, M_CONC, M_ATLAS,
    M_WHITE, M_DARK, M_STEEL, M_GLASS, M_GOLD, M_WATER, M_WOOD, M_RED, M_BLUE,
)


with open(OBBS_JSON, "r") as _f:
    ALL_OBBS = json.load(_f)


def _in_mask(o, mask, margin=0.0):
    return (mask["minX"] + margin <= o["cx"] <= mask["maxX"] - margin and
            mask["minZ"] + margin <= o["cz"] <= mask["maxZ"] - margin)


def _far_from_heroes(o, hero_circles):
    for hx, hz, hr in hero_circles:
        if math.hypot(o["cx"] - hx, o["cz"] - hz) < hr:
            return False
    return True


def _add_hipped_roof(ab, lr, hu, hv, eave_y, ridge_h, mat_roof, hip_inset=3.2, overhang=0.48, uc=0.0, vc=0.0):
    u0, u1 = uc - hu - overhang, uc + hu + overhang
    v0, v1 = vc - hv - overhang, vc + hv + overhang
    ri = max(0.35, (hu + overhang) - hip_inset)
    n0, n1 = lr.pt(u0, v0, eave_y - 0.14), lr.pt(u1, v0, eave_y - 0.14)
    s0, s1 = lr.pt(u0, v1, eave_y - 0.14), lr.pt(u1, v1, eave_y - 0.14)
    r0, r1 = lr.pt(uc - ri, vc, eave_y + ridge_h), lr.pt(uc + ri, vc, eave_y + ridge_h)
    uv_l = max(1.0, (u1 - u0) / 3.2)
    ab.add_quad(n1, n0, r0, r1, [(0, 0), (uv_l, 0), (uv_l, 2.8), (0, 2.8)], mat_roof)
    ab.add_quad(s0, s1, r1, r0, [(0, 0), (uv_l, 0), (uv_l, 2.8), (0, 2.8)], mat_roof)
    ab.add_tri(n0, s0, r0, [(0, 0), (2.5, 0), (1.25, 2.5)], mat_roof)
    ab.add_tri(s1, n1, r1, [(0, 0), (2.5, 0), (1.25, 2.5)], mat_roof)


def _add_gabled_roof(ab, lr, hu, hv, eave_y, ridge_h, mat_roof, mat_gable, overhang=0.46, uc=0.0, vc=0.0):
    u0, u1 = uc - hu - overhang, uc + hu + overhang
    v0, v1 = vc - hv - overhang, vc + hv + overhang
    n0, n1 = lr.pt(u0, v0, eave_y - 0.14), lr.pt(u1, v0, eave_y - 0.14)
    s0, s1 = lr.pt(u0, v1, eave_y - 0.14), lr.pt(u1, v1, eave_y - 0.14)
    r0, r1 = lr.pt(u0, vc, eave_y + ridge_h), lr.pt(u1, vc, eave_y + ridge_h)
    uv_l = max(1.0, (u1 - u0) / 3.2)
    ab.add_quad(n1, n0, r0, r1, [(0, 0), (uv_l, 0), (uv_l, 2.5), (0, 2.5)], mat_roof)
    ab.add_quad(s0, s1, r1, r0, [(0, 0), (uv_l, 0), (uv_l, 2.5), (0, 2.5)], mat_roof)
    ab.add_tri(lr.pt(uc - hu, vc - hv, eave_y), lr.pt(uc - hu, vc + hv, eave_y), lr.pt(uc - hu, vc, eave_y + ridge_h), [(0, 0), (2, 0), (1, 1)], mat_gable)
    ab.add_tri(lr.pt(uc + hu, vc + hv, eave_y), lr.pt(uc + hu, vc - hv, eave_y), lr.pt(uc + hu, vc, eave_y + ridge_h), [(0, 0), (2, 0), (1, 1)], mat_gable)


def _add_flagpole(ab, fr, wx, wz, height, stripe_mats):
    y0 = terrain_h(wx, wz, fr.zone)
    ab.add_cyl(fr.pt(wx, wz, y0 - 0.6), fr.pt(wx, wz, y0 + height), 0.085, 0.048, 8, M_STEEL)
    ab.add_cyl(fr.pt(wx, wz, y0 + height), fr.pt(wx, wz, y0 + height + 0.22), 0.13, 0.04, 8, M_GOLD)
    n = len(stripe_mats)
    fh, fw = 1.65, 2.65
    sh = fh / float(n)
    for idx, sm in enumerate(stripe_mats):
        z_hi = y0 + height - 0.25 - idx * sh
        z_lo = z_hi - sh
        f0, f1 = fr.pt(wx + 0.08, wz, z_lo), fr.pt(wx + 0.08 + fw, wz - 0.42, z_lo - 0.10)
        f2, f3 = fr.pt(wx + 0.08 + fw, wz - 0.42, z_hi - 0.10), fr.pt(wx + 0.08, wz, z_hi)
        ab.add_quad(f0, f1, f2, f3, [(0, 0), (1, 0), (1, 1), (0, 1)], sm)
        ab.add_quad(f1, f0, f3, f2, [(0, 0), (1, 0), (1, 1), (0, 1)], sm)


# ============================================================================
# 1. 1914 EDERTALSPERRE MONUMENTAL MASONRY GRAVITY DAM & KRAFTWERK HEMFURTH
# ============================================================================
def build_edersee_edertalsperre_dam():
    stem = "edersee_edertalsperre_dam"
    zone = "edertalsperre"
    clear_scene()
    mats = make_w23_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)

    # Exact circular arc fitted directly to both real HVBG Gatehouse Towers (-23837.8,7684.4) & (-23962.7,7889.3):
    # Arc center (-23640.0, 7950.0), crest radius R=334.0m, sweeping NE abutment (-111 deg) to SW abutment (-177 deg)!
    ARC_CX, ARC_CZ = -23640.0, 7950.0
    Y_CREST = 248.4   # ~1.5 m above Lake Edersee surface (244.8 m) & flush with Randstrasse (246.7 m)!
    Y_BASE = 197.0    # -8 m valley skirt deep into Eder riverbed (204.5 m)!
    Y_UP_BOT = 230.0  # Upstream wall extending deep below lake water level!
    R_UP = 337.2      # Upstream lake face radius
    R_DN_TOP = 330.6  # Downstream face top (6.6 m crest thickness)
    R_DN_MID = 319.5  # Mid-height curved gravity batter (y=226 m)
    R_DN_BOT = 301.0  # Massive flared gravity dam toe (36 m thick base at y=197 m!)

    def arc_pt(r, ang_deg, wy):
        a = math.radians(ang_deg)
        return fr.pt(ARC_CX + r * math.cos(a), ARC_CZ + r * math.sin(a), wy)

    # 1A. Sweeping Curved 385 m x 47 m Greywacke Quarry-Stone Gravity Dam Wall (56 curved segments!)
    A0, A1 = -111.0, -177.0
    N_SEG = 56
    for i in range(N_SEG):
        a_i = A0 + (A1 - A0) * (i / float(N_SEG))
        a_j = A0 + (A1 - A0) * ((i + 1) / float(N_SEG))
        # Upper battered downstream face (y=226..248.4 m)
        p_t0, p_t1 = arc_pt(R_DN_TOP, a_i, Y_CREST), arc_pt(R_DN_TOP, a_j, Y_CREST)
        p_m0, p_m1 = arc_pt(R_DN_MID, a_i, 226.0), arc_pt(R_DN_MID, a_j, 226.0)
        p_b0, p_b1 = arc_pt(R_DN_BOT, a_i, Y_BASE), arc_pt(R_DN_BOT, a_j, Y_BASE)
        ab.add_quad(p_m0, p_m1, p_t1, p_t0, [(0, 0), (1.3, 0), (1.3, 4.5), (0, 4.5)], M_DAM_STONE)
        # Lower flared gravity batter toe (y=197..226 m)
        ab.add_quad(p_b0, p_b1, p_m1, p_m0, [(0, 0), (1.3, 0), (1.3, 6.2), (0, 6.2)], M_DAM_STONE)
        # Upstream lake-facing quarry-stone wall
        u_t0, u_t1 = arc_pt(R_UP, a_i, Y_CREST), arc_pt(R_UP, a_j, Y_CREST)
        u_b0, u_b1 = arc_pt(R_UP + 2.5, a_i, Y_UP_BOT), arc_pt(R_UP + 2.5, a_j, Y_UP_BOT)
        ab.add_quad(u_b1, u_b0, u_t0, u_t1, [(0, 0), (1.3, 0), (1.3, 3.8), (0, 3.8)], M_DAM_STONE)
        # Curved cobblestone Sperrmauer crest promenade deck
        ab.add_quad(p_t0, p_t1, u_t1, u_t0, [(0, 0), (1.5, 0), (1.5, 1.5), (0, 1.5)], M_COBBLE)
        # Downstream & upstream dressed-stone crest parapet walls (1.15 m tall!)
        for r_in, r_out in ((R_DN_TOP, R_DN_TOP + 0.62), (R_UP - 0.62, R_UP)):
            q0, q1 = arc_pt(r_in, a_i, Y_CREST), arc_pt(r_in, a_j, Y_CREST)
            q2, q3 = arc_pt(r_in, a_j, Y_CREST + 1.15), arc_pt(r_in, a_i, Y_CREST + 1.15)
            r0, r1 = arc_pt(r_out, a_i, Y_CREST), arc_pt(r_out, a_j, Y_CREST)
            r2, r3 = arc_pt(r_out, a_j, Y_CREST + 1.15), arc_pt(r_out, a_i, Y_CREST + 1.15)
            ab.add_quad(q0, q1, q2, q3, [(0, 0), (1.2, 0), (1.2, 0.35), (0, 0.35)], M_DAM_STONE)
            ab.add_quad(r1, r0, r3, r2, [(0, 0), (1.2, 0), (1.2, 0.35), (0, 0.35)], M_DAM_STONE)
            ab.add_quad(q3, q2, r2, r3, [(0, 0), (1.2, 0), (1.2, 0.25), (0, 0.25)], M_CONC)

    # 1B. 39 Iconic Recessed Dark-Arched Spillway Crest Bays (Hochwasserueberlauf) + Buttress Piers (05_wiki_waldeck_2!)
    SP_A0, SP_A1 = -129.0, -167.0
    N_BAYS = 39
    for b in range(N_BAYS):
        ang_c = SP_A0 + (SP_A1 - SP_A0) * ((b + 0.5) / float(N_BAYS))
        ang_l = SP_A0 + (SP_A1 - SP_A0) * (b / float(N_BAYS))
        ang_r = SP_A0 + (SP_A1 - SP_A0) * ((b + 1.0) / float(N_BAYS))
        # Dark recessed arched spillway opening cleanly flush in front of the battered downstream stone face!
        a_in0 = ang_l + (ang_r - ang_l) * 0.22
        a_in1 = ang_l + (ang_r - ang_l) * 0.78
        s_b0, s_b1 = arc_pt(R_DN_TOP - 3.35, a_in0, 242.4), arc_pt(R_DN_TOP - 3.35, a_in1, 242.4)
        s_t0, s_t1 = arc_pt(R_DN_TOP - 1.15, a_in0, 246.8), arc_pt(R_DN_TOP - 1.15, a_in1, 246.8)
        ab.add_quad(s_b0, s_b1, s_t1, s_t0, [(0, 0), (1, 0), (1, 1), (0, 1)], M_DARK)
        # Projecting dressed-stone pilaster buttress rib between every spillway bay!
        p_ang = ang_l
        pl_m0, pl_m1 = arc_pt(R_DN_TOP - 3.85, p_ang - 0.14, 241.0), arc_pt(R_DN_TOP - 3.85, p_ang + 0.14, 241.0)
        pl_t0, pl_t1 = arc_pt(R_DN_TOP - 0.75, p_ang - 0.14, 247.8), arc_pt(R_DN_TOP - 0.75, p_ang + 0.14, 247.8)
        ab.add_quad(pl_m0, pl_m1, pl_t1, pl_t0, [(0, 0), (0.3, 0), (0.3, 1.8), (0, 1.8)], M_CONC)
        # 7 Dramatic Foaming White Waterfall Spillway Chutes pouring continuously straight out of the crest arches!
        if 14 <= b <= 20:
            w_t0, w_t1 = arc_pt(R_DN_TOP - 3.60, a_in0, 242.4), arc_pt(R_DN_TOP - 3.60, a_in1, 242.4)
            w_m0, w_m1 = arc_pt(R_DN_MID - 0.75, a_in0, 226.0), arc_pt(R_DN_MID - 0.75, a_in1, 226.0)
            w_b0, w_b1 = arc_pt(R_DN_BOT - 0.85, a_in0, 203.2), arc_pt(R_DN_BOT - 0.85, a_in1, 203.2)
            ab.add_quad(w_m0, w_m1, w_t1, w_t0, [(0, 0), (1, 0), (1, 3), (0, 3)], M_FOAM)
            ab.add_quad(w_b0, w_b1, w_m1, w_m0, [(0, 0), (1, 0), (1, 3.5), (0, 3.5)], M_FOAM)

    # Lower Stilling Basin (Ausgleichsbecken) Emerald Water Pool & Concrete Training Wall (clear of valley road!)
    for i in range(16):
        a_i = -134.0 + (-167.0 - (-134.0)) * (i / 16.0)
        a_j = -134.0 + (-167.0 - (-134.0)) * ((i + 1) / 16.0)
        ab.add_quad(arc_pt(276.0, a_i, 204.2), arc_pt(276.0, a_j, 204.2),
                    arc_pt(304.0, a_j, 204.2), arc_pt(304.0, a_i, 204.2), [(0, 0), (2, 0), (2, 3), (0, 3)], M_WATER)
        ab.add_quad(arc_pt(274.5, a_i, 204.9), arc_pt(274.5, a_j, 204.9),
                    arc_pt(276.8, a_j, 204.9), arc_pt(276.8, a_i, 204.9), [(0, 0), (2, 0), (2, 0.5), (0, 0.5)], M_CONC)
        ab.add_quad(arc_pt(274.5, a_i, 201.0), arc_pt(274.5, a_j, 201.0),
                    arc_pt(274.5, a_j, 204.9), arc_pt(274.5, a_i, 204.9), [(0, 0), (2, 0), (2, 0.8), (0, 0.8)], M_CONC)

    # Historic iron crest promenade lamp posts every 18 m
    for lp in range(1, 20):
        a_lp = A0 + (A1 - A0) * (lp / 20.0)
        if abs(a_lp - (-126.7)) < 3.0 or abs(a_lp - (-169.3)) < 3.0:
            continue
        p_lp = arc_pt(R_DN_TOP + 0.32, a_lp, Y_CREST + 1.10)
        ab.add_cyl(p_lp, p_lp + Vector((0, 0, 3.6)), 0.08, 0.05, 6, M_DARK)
        ab.add_textured_cyl(p_lp + Vector((0, 0, 3.55)), p_lp + Vector((0, 0, 4.15)), 0.24, 0.20, 6, M_WHITE, M_DARK, 1.0)

    # 1C. Twin Monumental Neo-Baroque Quarry-Stone Gatehouse Towers & Covered Crest Galleries (05_wiki_waldeck_2!)
    # NE Tower (-23837.8, 7684.4, ang=-126.7) & SW Tower (-23962.7, 7889.3, ang=-169.3)
    for t_ang, wing_dir in ((-126.7, 1.0), (-169.3, -1.0)):
        a_rad = math.radians(t_ang)
        tx = ARC_CX + (R_DN_TOP - 1.8) * math.cos(a_rad)
        tz = ARC_CZ + (R_DN_TOP - 1.8) * math.sin(a_rad)
        # Local frame: +v points radially INWARD (downstream toward SE valley!), +u points tangent along dam!
        lr_tw = LocalRot(fr, tx, tz, t_ang + 90.0)
        # Massive projecting stone bastion pier descending all the way into the valley floor (y=198..257.5 m!)
        lr_tw.box(ab, -5.4, 5.4, -4.6, 5.8, Y_BASE, Y_CREST + 9.4, M_DAM_STONE, M_RSLATE, 4.2)
        lr_tw.box(ab, -5.7, 5.7, -4.9, 6.1, Y_CREST + 8.8, Y_CREST + 9.6, M_CONC, M_CONC, 3.5)
        # Steep Neo-Baroque hipped dark-slate tower roof (+264.0 m) + copper finial!
        _add_hipped_roof(ab, lr_tw, 5.6, 5.4, Y_CREST + 9.4, 6.4, M_RSLATE, hip_inset=3.8, overhang=0.52, uc=0.0, vc=0.6)
        ab.add_beam(lr_tw.pt(0.0, 0.6, Y_CREST + 15.6), lr_tw.pt(0.0, 0.6, Y_CREST + 18.2), 0.14, 0.14, M_COPPER)
        # Recessed Neo-Baroque tower windows + carved sandstone ANNO 1914 relief tablet on downstream face (-v)!
        # Check radial inward direction: at t_ang=-126.7, u=(sin,-cos)? Wait: deg=t_ang+90 -> vx=-sin(t_ang+90)=-cos(t_ang), vz=cos(t_ang+90)=-sin(t_ang)!
        # So +v points radially INWARD (downstream toward the valley center (-23640, 7950))!!
        add_recessed_window(ab, lr_tw, "S", 0.0, Y_CREST + 3.2, Y_CREST + 6.4, 3.2, 5.8, M_CONC, M_GLASS, M_CONC, 0.28, proud_box=True)
        add_sign_plate(ab, lr_tw.pt(0.0, 5.95, Y_CREST - 4.2), lr_tw.ev, lr_tw.ez, 4.4, 4.4, "prussian_crest_1914", M_ATLAS, M_DAM_STONE, 0.14)
        # Flanking covered stone crest gallery wing (22 m long w/ pillared viewing loggia, matching 05_wiki_waldeck_2!)
        gu0, gu1 = (5.2, 26.5) if wing_dir > 0 else (-26.5, -5.2)
        guc = 0.5 * (gu0 + gu1)
        lr_tw.box(ab, gu0, gu1, -2.6, 4.4, Y_CREST - 14.0, Y_CREST + 5.2, M_DAM_STONE, M_RSLATE, 4.2)
        _add_hipped_roof(ab, lr_tw, 10.6, 3.5, Y_CREST + 5.2, 3.4, M_RSLATE, hip_inset=2.2, overhang=0.45, uc=guc, vc=0.9)
        for lu_w in range(5):
            uw = gu0 + 2.2 + lu_w * 4.2
            add_recessed_window(ab, lr_tw, "S", uw, Y_CREST + 1.8, Y_CREST + 4.2, 2.2, 4.4, M_CONC, M_DARK, M_CONC, 0.24, proud_box=True)

    # 1D. Twin Lower Hydro-Electric Kraftwerk Hemfurth Powerhouses (exact real HVBG OBBs at valley base!)
    for cx, cz, lu, lv, deg, sign_k in [
        (-23816.0, 7736.0, 34.0, 22.0, -32.8, "kraftwerk_hemfurth"),  # NE Main Hydro Powerhouse
        (-23814.8, 7698.3, 30.0, 12.0, -32.7, None),                  # NE Upper Turbine Wing
        (-23937.2, 7905.4, 34.0, 17.0, -84.4, "edertalsperre_plaque"),# SW Hydro Powerhouse (05_wiki_waldeck_2 foreground!)
    ]:
        lr_kw = LocalRot(fr, cx, cz, deg)
        hu, hv = lu * 0.5, lv * 0.5
        ky_min, ky_max, ky_avg = lr_kw.min_max_h(-hu, hu, -hv, hv)
        kp = ky_avg + 0.5
        ke = kp + 12.2
        lr_kw.box(ab, -hu, hu, -hv, hv, ky_min - 6.0, ke, M_DAM_STONE, M_RSLATE, 4.2)
        lr_kw.box(ab, -hu - 0.18, hu + 0.18, -hv - 0.18, hv + 0.18, ke - 0.35, ke + 0.35, M_CONC, M_CONC, 3.5)
        _add_hipped_roof(ab, lr_kw, hu, hv, ke, 6.2, M_RSLATE, hip_inset=4.2, overhang=0.52)
        # Tall industrial turbine-hall arched windows & tiny triangular slate dormers (05_wiki_waldeck_2!)
        n_w = max(3, int(lu / 5.4))
        for k in range(n_w):
            uk = -hu + 2.6 + (k + 0.5) * ((lu - 5.2) / n_w)
            add_recessed_window(ab, lr_kw, "S", uk, kp + 2.4, ke - 1.6, 2.35, hv, M_WHITE, M_GLASS, M_CONC, 0.26, proud_box=True)
            add_recessed_window(ab, lr_kw, "N", uk, kp + 2.4, ke - 1.6, 2.35, -hv, M_WHITE, M_GLASS, M_CONC, 0.26, proud_box=True)
        if sign_k:
            add_sign_plate(ab, lr_kw.pt(0.0, hv + 0.24, ke - 0.65), lr_kw.ev, lr_kw.ez, 8.8, 1.9, sign_k, M_ATLAS, M_DARK, 0.10)

    # NE Sperrmauer Promenade Info Pavilion & Heritage Board (cleanly clear of Randstrasse!)
    lr_pv = LocalRot(fr, -23780.8, 7591.9, -10.0)
    py_min, py_max, py_avg = lr_pv.min_max_h(-7.0, 7.0, -3.5, 3.5)
    lr_pv.box(ab, -6.8, 6.8, -3.2, 3.2, py_min - 4.0, py_avg + 4.4, M_DAM_STONE, M_RSLATE, 3.8)
    _add_hipped_roof(ab, lr_pv, 6.8, 3.2, py_avg + 4.4, 2.6, M_RSLATE, hip_inset=1.8, overhang=0.45)
    add_sign_plate(ab, lr_pv.pt(0.0, 3.32, py_avg + 3.2), lr_pv.ev, lr_pv.ez, 5.4, 1.25, "edertalsperre_plaque", M_ATLAS, M_DARK, 0.08)
    add_sign_plate(ab, lr_pv.pt(0.0, -3.32, py_avg + 2.4), -lr_pv.ev, lr_pv.ez, 3.8, 1.95, "edersee_info_sign", M_ATLAS, M_DARK, 0.08)

    # 3 lakeside flagpoles at the NE hydro terrace (exact match to 05_wiki_waldeck_2!)
    _add_flagpole(ab, fr, -23846.0, 7736.0, 9.5, [M_DARK, M_RED, M_GOLD])
    _add_flagpole(ab, fr, -23842.0, 7740.0, 9.5, [M_RED, M_WHITE])
    _add_flagpole(ab, fr, -23838.0, 7744.0, 9.5, [M_BLUE, M_WHITE])

    return export_w23_glb(ab, mats, "Edersee_Edertalsperre_Dam", stem, jpeg_q=76)


# ============================================================================
# 2. 12TH-C. SCHLOSS WALDECK & CLIFFSIDE TOWN HIGH ABOVE LAKE EDERSEE
# ============================================================================
def build_edersee_schloss_waldeck():
    stem = "edersee_schloss_waldeck"
    zone = "waldeck"
    clear_scene()
    mats = make_w23_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1120)

    # --- Hero 1: 12th-c. Hilltop Fortress Schloss Waldeck (y=404..413 m, 165 m above Edersee!) ---
    # 1A. Massive Fortified Basalt/Greywacke Outer Cliff Bastion & Retaining Terrace (-15 m cliff skirt!)
    lr_ct = LocalRot(fr, -24108.0, 5514.0, 26.4)
    cy_min, cy_max, cy_avg = lr_ct.min_max_h(-32.0, 32.0, -24.0, 24.0)
    yc = 407.5  # Castle courtyard terrace elevation!
    lr_ct.box(ab, -34.0, 32.0, -20.0, 22.0, yc - 18.0, yc, M_CASTLE, M_COBBLE, 4.8)
    # Battlement outer curtain parapet walls overlooking Lake Edersee (south +v cliff edge!)
    lr_ct.box(ab, -34.0, 32.0, 20.6, 22.0, yc - 1.0, yc + 2.4, M_CASTLE, M_CONC, 3.8)
    lr_ct.box(ab, -34.0, -32.6, -20.0, 22.0, yc - 1.0, yc + 2.4, M_CASTLE, M_CONC, 3.8)
    lr_ct.box(ab, 30.6, 32.0, -20.0, 22.0, yc - 1.0, yc + 2.4, M_CASTLE, M_CONC, 3.8)

    # 1B. Monumental 40.5 m NE Palas Wing (-24106.7, 5501.5, deg=26.4, lu=40.5, lv=14.6)
    lr_pal = LocalRot(fr, -24106.7, 5501.5, 26.4)
    hu, hv = 20.2, 7.2
    lr_pal.box(ab, -hu, hu, -hv, hv, yc - 15.0, yc + 5.2, M_CASTLE, M_CONC, 4.4)
    lr_pal.box(ab, -hu + 0.1, hu - 0.1, -hv + 0.1, hv - 0.1, yc + 5.1, yc + 13.8, M_OCHRE, M_RSLATE, 4.5)
    _add_hipped_roof(ab, lr_pal, hu, hv, yc + 13.8, 7.2, M_RSLATE, hip_inset=3.8, overhang=0.52)
    # Recessed castle windows across 3 stories + 2 rows of dark-slate dormers on the steep roof (02_sat_waldeck!)
    for fl in range(3):
        wz0 = yc + 1.4 + fl * 3.9
        for uk in (-16.0, -12.0, -8.0, -4.0, 0.0, 4.0, 8.0, 12.0, 16.0):
            add_recessed_window(ab, lr_pal, "S", uk, wz0, wz0 + 2.1, 1.55, hv, M_WHITE, M_GLASS, M_CONC, 0.24, proud_box=True)
            add_recessed_window(ab, lr_pal, "N", uk, wz0, wz0 + 2.1, 1.55, -hv, M_WHITE, M_GLASS, M_CONC, 0.24, proud_box=True)
    for du in (-13.5, -8.0, -2.5, 3.0, 8.5, 14.0):
        lr_pal.box(ab, du - 0.85, du + 0.85, 2.2, 5.2, yc + 15.2, yc + 17.5, M_DARK, M_RSLATE, 2.0)
        add_recessed_window(ab, lr_pal, "S", du, yc + 15.4, yc + 17.1, 1.1, 5.2, M_WHITE, M_GLASS, M_DARK, 0.16, proud_box=True)
    # Crisp SCHLOSS WALDECK ANNO 1120 plaque & Waldeck Star Crest above Palas courtyard entrance!
    add_sign_plate(ab, lr_pal.pt(0.0, hv + 0.26, yc + 5.6), lr_pal.ev, lr_pal.ez, 7.6, 1.65, "schloss_waldeck", M_ATLAS, M_DARK, 0.10)
    add_sign_plate(ab, lr_pal.pt(0.0, -hv - 0.26, yc + 10.6), -lr_pal.ev, lr_pal.ez, 3.4, 3.4, "waldeck_crest", M_ATLAS, M_DARK, 0.10)

    # 1C. Iconic Massive Round Medieval Keep / Uhrturm (-24088.3, 5521.3, h=39.6 m!) & SE Round Corner Bastion!
    kp_b = fr.pt(-24088.3, 5521.3, yc - 14.0)
    ab.add_textured_cyl(kp_b, fr.pt(-24088.3, 5521.3, yc + 24.5), 6.2, 5.9, 14, M_CASTLE, M_RSLATE, 4.4)
    # Corbelled stone ring + conical dark-slate spire rising to +39.6 m (+42.5 m golden finial!)
    ab.add_textured_cyl(fr.pt(-24088.3, 5521.3, yc + 23.8), fr.pt(-24088.3, 5521.3, yc + 24.8), 6.45, 6.45, 14, M_CONC, M_CONC, 3.0)
    ab.add_textured_cyl(fr.pt(-24088.3, 5521.3, yc + 24.7), fr.pt(-24088.3, 5521.3, yc + 39.6), 6.6, 0.08, 14, M_RSLATE, M_RSLATE, 3.2)
    ab.add_beam(fr.pt(-24088.3, 5521.3, yc + 39.4), fr.pt(-24088.3, 5521.3, yc + 42.6), 0.16, 0.16, M_GOLD)
    # White-dial tower clocks facing Lake Edersee (south) & Waldeck town (east)
    add_sign_plate(ab, fr.pt(-24088.3, 5527.4, yc + 20.5), Vector((0.0, -1.0, 0.0)), Vector((0, 0, 1)), 2.5, 2.5, "clock_white", M_ATLAS, M_DARK, 0.08)
    add_sign_plate(ab, fr.pt(-24082.2, 5521.3, yc + 20.5), Vector((1.0, 0.0, 0.0)), Vector((0, 0, 1)), 2.5, 2.5, "clock_white", M_ATLAS, M_DARK, 0.08)
    # SE Round Corner Bastion Tower (-24071.0, 5510.0)
    ab.add_textured_cyl(fr.pt(-24071.0, 5510.0, yc - 15.0), fr.pt(-24071.0, 5510.0, yc + 16.5), 5.2, 5.0, 12, M_CASTLE, M_RSLATE, 4.2)
    ab.add_textured_cyl(fr.pt(-24071.0, 5510.0, yc + 16.4), fr.pt(-24071.0, 5510.0, yc + 25.8), 5.5, 0.06, 12, M_RSLATE, M_RSLATE, 3.0)

    # 1D. West Medieval Wing (-24140.0, 5473.8) & South Gatehouse Wing (-24089.8, 5536.9)
    for cx, cz, lu, lv, deg, hh in [
        (-24140.0, 5473.8, 29.6, 12.4, 11.7, 13.5),
        (-24092.0, 5536.5, 20.0, 10.6, -1.4, 12.2),
    ]:
        lr_w = LocalRot(fr, cx, cz, deg)
        lr_w.box(ab, -lu * 0.5, lu * 0.5, -lv * 0.5, lv * 0.5, yc - 15.0, yc + hh, M_CASTLE, M_RSLATE, 4.4)
        _add_hipped_roof(ab, lr_w, lu * 0.5, lv * 0.5, yc + hh, 5.8, M_RSLATE, hip_inset=3.0, overhang=0.46)
        for uk in (-lu * 0.34, 0.0, lu * 0.34):
            add_recessed_window(ab, lr_w, "S", uk, yc + 4.5, yc + 7.2, 1.6, lv * 0.5, M_WHITE, M_GLASS, M_CONC, 0.24, proud_box=True)
            add_recessed_window(ab, lr_w, "N", uk, yc + 4.5, yc + 7.2, 1.6, -lv * 0.5, M_WHITE, M_GLASS, M_CONC, 0.24, proud_box=True)

    # --- Hero 2: Waldecker Bergbahn Upper Cable-Car Station Terrace (-23925.0, 5402.0) ---
    lr_bb = LocalRot(fr, -23925.0, 5402.0, 4.0)
    by_min, by_max, by_avg = lr_bb.min_max_h(-8.0, 8.0, -5.0, 5.0)
    lr_bb.box(ab, -7.8, 7.8, -4.8, 4.8, by_min - 8.0, by_avg + 5.8, M_CASTLE, M_RSLATE, 4.0)
    lr_bb.box(ab, -6.5, 6.5, -5.0, -4.7, by_avg + 1.2, by_avg + 4.8, M_GLASS, M_DARK, 3.0)
    _add_hipped_roof(ab, lr_bb, 8.2, 5.2, by_avg + 5.8, 2.6, M_RSLATE, hip_inset=2.0, overhang=0.55)
    add_sign_plate(ab, lr_bb.pt(0.0, 4.95, by_avg + 4.6), lr_bb.ev, lr_bb.ez, 7.6, 1.55, "waldecker_bergbahn", M_ATLAS, M_DARK, 0.10)

    # --- Hero 3: Historic Ev. Stadtkirche Waldeck (-23686.2, 5220.4, h=31.9 m) ---
    lr_wk = LocalRot(fr, -23678.0, 5220.4, -6.1)
    wy_min, wy_max, wy_avg = lr_wk.min_max_h(-14.0, 14.0, -8.0, 8.0)
    w_b = wy_avg + 0.35
    lr_wk.box(ab, -12.0, -5.5, -3.4, 3.4, wy_min - 6.0, w_b + 19.5, M_CASTLE, M_RSLATE, 4.2)
    ab.add_textured_cyl(lr_wk.pt(-8.75, 0.0, w_b + 19.4), lr_wk.pt(-8.75, 0.0, w_b + 31.9), 3.45, 0.05, 8, M_RSLATE, M_RSLATE, 2.8)
    add_sign_plate(ab, lr_wk.pt(-12.16, 0.0, w_b + 16.8), -lr_wk.eu, lr_wk.ez, 1.9, 1.9, "clock_gold", M_ATLAS, M_DARK, 0.07)
    lr_wk.box(ab, -5.5, 11.5, -5.4, 5.4, wy_min - 6.0, w_b + 9.6, M_OCHRE, M_RSLATE, 4.2)
    _add_gabled_roof(ab, lr_wk, 8.5, 5.4, w_b + 9.6, 5.4, M_RSLATE, M_OCHRE, 0.45, uc=3.0, vc=0.0)

    # --- Hero 4: ~38 Real HVBG LoD2 Waldeck Hillside Fachwerk & Pitched-Roof Town Blocks ---
    heroes = [(-24108.0, 5510.0, 56.0), (-24140.0, 5473.8, 36.0),
              (-23925.0, 5402.0, 16.0), (-23686.2, 5220.4, 18.0)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, MASKS[stem], 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 90.0]
    candidates.sort(key=lambda o: o["lu"] * o["lv"], reverse=True)
    for o in candidates[:38]:
        add_hillside_house(ab, fr, o, rng, fachwerk_prob=0.62, max_floors=3, skirt=7.5)

    return export_w23_glb(ab, mats, "Edersee_Schloss_Waldeck", stem, jpeg_q=76)


# ============================================================================
# 3. BAD WILDUNGEN BAROQUE SCHLOSS FRIEDRICHSTEIN & ALT-WILDUNGEN
# ============================================================================
def build_bad_wildungen_schloss_friedrichstein():
    stem = "bad_wildungen_schloss_friedrichstein"
    zone = "friedrichstein"
    clear_scene()
    mats = make_w23_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1660)

    # --- Hero 1: 17th-c. Baroque Palace Schloss Friedrichstein (faithful to 06_wiki_friedrichstein_2 & 3!) ---
    # Exact HVBG LoD2 main Corps de Logis: cx=-19049.9, cz=14350.2, lu=42.4, lv=11.4, deg=60.3, y=304.4 m!
    # Note: deg=60.3 -> +u points SSE, -u points NNW toward Round Tower (-19069.5, 14326.2);
    # +v points WSW (dramatic valley cliff front shown in 06_wiki_friedrichstein_2.jpg!!), -v points ENE (courtyard)!
    lr_sf = LocalRot(fr, -19049.9, 14350.2, 60.3)
    hu, hv = 21.2, 5.8
    sy_min, sy_max, sy_avg = lr_sf.min_max_h(-hu, hu, -hv, hv)
    yb = 303.6
    y_ev = yb + 13.8

    # Deep cliffside masonry foundation (-14 m!) + vibrant golden-yellow Baroque Corps de Logis!
    lr_sf.box(ab, -hu - 0.15, hu + 0.15, -hv - 0.15, hv + 0.15, yb - 14.0, yb + 1.2, M_CASTLE, M_CONC, 4.4)
    lr_sf.box(ab, -hu, hu, -hv, hv, yb + 1.1, y_ev, M_BAROQUE, M_RSLATE, 4.6)
    # Sandstone corner quoins & crisp horizontal Baroque belt stringcourse + cornice!
    for cu in (-hu - 0.12, hu - 0.56):
        for cv in (-hv - 0.12, hv - 0.56):
            lr_sf.box(ab, cu, cu + 0.68, cv, cv + 0.68, yb + 1.1, y_ev, M_CASTLE, M_CASTLE, 2.8)
    for by in (yb + 7.2, y_ev - 0.35):
        lr_sf.box(ab, -hu - 0.22, hu + 0.22, -hv - 0.22, hv + 0.22, by, by + 0.36, M_CASTLE, M_CONC, 3.5)

    # 11 Symmetrical Bays of Tall White-Framed Multi-Pane Baroque Windows across 2 grand stories (06_wiki_friedrichstein_2!)
    for fl, (wz0, wz1) in enumerate([(yb + 2.6, yb + 6.3), (yb + 8.3, yb + 12.1)]):
        for k in range(11):
            uk = -hu + 2.4 + k * ((2.0 * hu - 4.8) / 10.0)
            add_recessed_window(ab, lr_sf, "S", uk, wz0, wz1, 1.55, hv, M_WHITE, M_GLASS, M_CONC, 0.22, proud_box=True)
            add_recessed_window(ab, lr_sf, "N", uk, wz0, wz1, 1.55, -hv, M_WHITE, M_GLASS, M_CONC, 0.22, proud_box=True)
    for vk in (-2.4, 2.4):
        add_recessed_window(ab, lr_sf, "E", vk, yb + 8.3, yb + 12.1, 1.55, hu, M_WHITE, M_GLASS, M_CONC, 0.22, proud_box=True)

    # Steep Dark-Slate Hipped Palace Roof + 11 Pedimented Baroque Dormers + 6 Terracotta Brick Chimneys!
    _add_hipped_roof(ab, lr_sf, hu, hv, y_ev, 6.2, M_RSLATE, hip_inset=3.8, overhang=0.50)
    for k in range(11):
        du = -hu + 2.4 + k * ((2.0 * hu - 4.8) / 10.0)
        for sgn_v, s_lbl in ((1.0, "S"), (-1.0, "N")):
            v_in, v_out = sgn_v * 3.0, sgn_v * 5.65
            lr_sf.box(ab, du - 0.85, du + 0.85, min(v_in, v_out), max(v_in, v_out), y_ev + 0.15, y_ev + 2.25, M_BAROQUE, M_RSLATE, 2.0)
            add_recessed_window(ab, lr_sf, s_lbl, du, y_ev + 0.45, y_ev + 1.95, 1.15, v_out, M_WHITE, M_GLASS, M_CONC, 0.16, proud_box=True)
            # Triangular dormer pediment cap
            ab.add_tri(lr_sf.pt(du - 0.95, v_out + sgn_v * 0.12, y_ev + 2.22),
                       lr_sf.pt(du + 0.95, v_out + sgn_v * 0.12, y_ev + 2.22),
                       lr_sf.pt(du, v_out + sgn_v * 0.12, y_ev + 3.05), [(0, 0), (1, 0), (0.5, 1)], M_CASTLE)
    for k in range(6):
        cu = -hu + 5.0 + k * ((2.0 * hu - 10.0) / 5.0)
        lr_sf.box(ab, cu - 0.55, cu + 0.55, -0.55, 0.55, y_ev + 5.2, y_ev + 8.4, M_TERRA, M_CONC, 2.0)

    # Signature Monumental Round Corner Tower (-19069.5, 14326.2, r=5.4 m, h=34.7 m, 06_wiki_friedrichstein_2!)
    tc_wx, tc_wz = -19065.5, 14328.8
    ab.add_textured_cyl(fr.pt(tc_wx, tc_wz, yb - 14.0), fr.pt(tc_wx, tc_wz, yb + 14.6), 5.6, 5.45, 16, M_BAROQUE, M_RSLATE, 4.4)
    # Stone stringcourse + Revolved Dark-Slate Baroque Onion Dome (Welsche Haube) + Octagonal Lantern + Copper Finial!
    ab.add_textured_cyl(fr.pt(tc_wx, tc_wz, yb + 14.2), fr.pt(tc_wx, tc_wz, yb + 14.9), 5.75, 5.75, 16, M_CONC, M_CONC, 3.0)
    # Prominent Baroque round-tower windows facing cliff valley (-X/+Z)
    lr_tw = LocalRot(fr, tc_wx, tc_wz, 60.3)
    add_recessed_window(ab, lr_tw, "S", 0.0, yb + 8.4, yb + 12.0, 1.85, 5.45, M_WHITE, M_GLASS, M_CONC, 0.22, proud_box=True)
    add_recessed_window(ab, lr_tw, "W", 0.0, yb + 8.4, yb + 12.0, 1.85, -5.45, M_WHITE, M_GLASS, M_CONC, 0.22, proud_box=True)
    dom_b = fr.pt(tc_wx, tc_wz, yb + 14.8)
    ab.add_lathe(dom_b, [(5.65, 0.0), (5.85, 2.2), (5.10, 4.5), (3.45, 6.4), (2.25, 7.6)], 16, M_RSLATE, 3.0)
    # Octagonal dark-slate Baroque lantern (+7.5..+12.2 m) + upper onion cupola + copper weathervane (+34.8 m!)
    ab.add_textured_cyl(dom_b + Vector((0, 0, 7.4)), dom_b + Vector((0, 0, 12.2)), 2.25, 2.15, 8, M_RSLATE, M_COPPER, 2.5)
    ab.add_lathe(dom_b + Vector((0, 0, 12.1)), [(2.35, 0.0), (2.48, 1.2), (1.45, 2.9), (0.65, 4.8), (0.08, 6.4)], 12, M_RSLATE, 2.2)
    ab.add_beam(dom_b + Vector((0, 0, 18.2)), dom_b + Vector((0, 0, 20.6)), 0.14, 0.14, M_COPPER)

    # Perpendicular NE Courtyard Wing (-19048.5, 14320.2) & SE Cliffside Stone Castle Garden Bastion Terrace!
    lr_nw = LocalRot(fr, -19048.5, 14320.2, -29.8)
    lr_nw.box(ab, -10.4, 10.4, -5.6, 5.6, yb - 12.0, y_ev - 0.6, M_BAROQUE, M_RSLATE, 4.6)
    _add_hipped_roof(ab, lr_nw, 10.4, 5.6, y_ev - 0.6, 5.6, M_RSLATE, hip_inset=3.0, overhang=0.48)
    for uk in (-6.6, -2.2, 2.2, 6.6):
        add_recessed_window(ab, lr_nw, "S", uk, yb + 8.0, yb + 11.6, 1.5, 5.6, M_WHITE, M_GLASS, M_CONC, 0.22, proud_box=True)
        add_recessed_window(ab, lr_nw, "N", uk, yb + 8.0, yb + 11.6, 1.5, -5.6, M_WHITE, M_GLASS, M_CONC, 0.22, proud_box=True)
    # SE Stone Castle Garden Bastion Terrace (-19026.0, 14354.9, matching 06_wiki_friedrichstein_2 right!)
    lr_bt = LocalRot(fr, -19026.0, 14354.9, 60.3)
    lr_bt.box(ab, -8.5, 12.5, -9.5, 10.5, yb - 14.0, yb + 4.8, M_CASTLE, M_COBBLE, 4.4)
    lr_bt.box(ab, -8.5, 12.5, 9.6, 10.5, yb + 4.6, yb + 6.0, M_CASTLE, M_CONC, 3.0)
    lr_bt.box(ab, 11.6, 12.5, -9.5, 10.5, yb + 4.6, yb + 6.0, M_CASTLE, M_CONC, 3.0)
    # White Baroque stone garden obelisks on the terrace (06_wiki_friedrichstein_2 right!)
    for ou, ov in ((-2.0, 5.5), (3.5, 5.5), (8.5, 5.5), (8.5, -2.0)):
        ob_p = lr_bt.pt(ou, ov, yb + 4.8)
        ab.add_textured_cyl(ob_p, ob_p + Vector((0, 0, 3.8)), 0.42, 0.16, 4, M_WHITE, M_WHITE, 1.5)
    add_sign_plate(ab, lr_bt.pt(2.0, 10.65, yb + 3.6), lr_bt.ev, lr_bt.ez, 8.4, 1.85, "schloss_friedrich", M_ATLAS, M_DARK, 0.10)

    # --- Hero 2: Historic Baroque Ev. Kirche Alt-Wildungen (-19090.1, 14213.1, h=30.0 m, 06_wiki_friedrichstein_3!) ---
    lr_ak = LocalRot(fr, -19082.0, 14213.6, 5.4)
    ay_min, ay_max, ay_avg = lr_ak.min_max_h(-12.0, 12.0, -7.0, 7.0)
    ab_y = ay_avg + 0.35
    lr_ak.box(ab, -10.8, -5.2, -3.0, 3.0, ay_min - 6.0, ab_y + 18.2, M_OCHRE, M_RSLATE, 4.2)
    ab.add_lathe(lr_ak.pt(-8.0, 0.0, ab_y + 18.1), [(3.2, 0.0), (3.45, 1.6), (2.4, 3.6), (1.3, 5.2), (1.35, 7.2), (0.55, 9.8), (0.06, 11.8)], 10, M_RSLATE, 2.5)
    ab.add_beam(lr_ak.pt(-8.0, 0.0, ab_y + 29.6), lr_ak.pt(-8.0, 0.0, ab_y + 32.0), 0.12, 0.12, M_GOLD)
    add_sign_plate(ab, lr_ak.pt(-10.96, 0.0, ab_y + 16.0), -lr_ak.eu, lr_ak.ez, 1.8, 1.8, "clock_gold", M_ATLAS, M_DARK, 0.07)
    lr_ak.box(ab, -5.2, 10.5, -5.2, 5.2, ay_min - 6.0, ab_y + 9.4, M_OCHRE, M_RSLATE, 4.2)
    _add_hipped_roof(ab, lr_ak, 7.85, 5.2, ab_y + 9.4, 5.2, M_RSLATE, hip_inset=2.2, overhang=0.45, uc=2.65, vc=0.0)

    # --- Hero 3: ~42 Real HVBG LoD2 Alt-Wildungen Hillside 3D Fachwerk & Spa Town Blocks ---
    heroes = [(-19049.9, 14350.2, 32.0), (-19069.5, 14326.2, 22.0), (-19048.5, 14320.2, 22.0),
              (-19026.0, 14354.9, 20.0), (-19090.1, 14213.1, 18.0)]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, MASKS[stem], 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 80.0]
    candidates.sort(key=lambda o: o["lu"] * o["lv"], reverse=True)
    for o in candidates[:42]:
        sk = "alt_wildungen_cafe" if math.hypot(o["cx"] + 19079.1, o["cz"] - 14298.9) < 12.0 else None
        add_hillside_house(ab, fr, o, rng, fachwerk_prob=0.64, shop_key=sk, max_floors=4, skirt=7.5)

    return export_w23_glb(ab, mats, "Bad_Wildungen_Schloss_Friedrichstein", stem, jpeg_q=76)


def main():
    ensure_textures()
    r1 = build_edersee_edertalsperre_dam()
    r2 = build_edersee_schloss_waldeck()
    r3 = build_bad_wildungen_schloss_friedrichstein()
    print("\n=== WAVE 23 EXPORT SUMMARY ===")
    for name, (tris, kb) in [
        ("edersee_edertalsperre_dam.glb", r1),
        ("edersee_schloss_waldeck.glb", r2),
        ("bad_wildungen_schloss_friedrichstein.glb", r3),
    ]:
        print(f"  {name:44s}: {tris:6d} tris | {kb:7.1f} KB")


if __name__ == "__main__":
    main()
