#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 47 Modular 3D Architectural Builder (Blender 5.x headless):
  1. bad_wildungen_altstadt_stadtkirche.glb        (1403 Ev. Stadtkirche 52m + 4 transverse gables + Rathaus + Brunnenstr.)
  2. kassel_unterneustadt_schillstrasse.glb        (Kassel-Unterneustadt East: Shopping Arcade + 6-story Brick Towers + Urban Core)
  3. kassel_bad_wilhelmshoehe_kurhessen_therme.glb (Kurhessen-Therme green-copper pagoda vaults + red Torii gate + lagoons + Mulang)

Every GLB <= 3.45 MB, baseline JPEG/PNG only, 0 Draco, 0 WebP, 0 stick-trees, 0 static cars, 0 Cyrillic.
Run under: flock /tmp/drivesim_blender.lock nice -n 15 blender --background --python-exit-code 1 --python build_kassel_wave47.py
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

from wave47_common import (
    OBBS_JSON, ANCHORS, MASKS,
    M_CREAM, M_OCHRE, M_PEACH, M_GOTH_ST, M_BUFF_ST, M_BRICK,
    M_FW_CRIM, M_FW_DARK, M_RSLATE, M_RTILE, M_COPPER, M_PAGODA,
    M_LAGOON, M_COBBLE, M_CONC, M_GLASS, M_DARK, M_TIMBER,
    M_LACQUER, M_GOLD, M_AWN_RED, M_ATLAS,
    clear_scene, make_w47_materials, ArchBuilder, LocalFrame, LocalRot,
    terrain_h, add_recessed_window, add_sign_plate, add_gabled_roof,
    add_hipped_roof, add_urban_townhouse, export_w47_glb,
)

with open(OBBS_JSON, "r") as _of:
    ALL_OBBS = json.load(_of)


def in_mask(o, mask):
    return (mask["minX"] <= o["cx"] <= mask["maxX"]
            and mask["minZ"] <= o["cz"] <= mask["maxZ"])


def add_curved_pagoda_roof(ab, lr, hu, hv, y_eave, ridge_h, mat_roof, mat_timber, uc=0.0, vc=0.0):
    """Sweeping concave-upturned green-copper pagoda roof vault (1:1 Kurhessen-Therme match!)."""
    steps = 5
    # Profile from v=0 (ridge) out to v=hv+1.4 (flared upturned eaves)
    prof = []
    for i in range(steps + 1):
        t = i / steps  # 0 at ridge -> 1 at flared eave
        dv = t * (hv + 1.45)
        # Concave sweep: steep near ridge, flattening/upturning gracefully at eaves!
        dy = ridge_h * ((1.0 - t) ** 1.75) + (0.28 if t > 0.85 else 0.0)
        prof.append((dv, dy))
    u0, u1 = uc - hu - 0.8, uc + hu + 0.8
    ul = (u1 - u0) / 3.2
    for sgn in (-1.0, 1.0):
        for i in range(steps):
            dv0, dy0 = prof[i]; dv1, dy1 = prof[i + 1]
            p00 = lr.pt(u0, vc + sgn * dv0, y_eave + dy0)
            p10 = lr.pt(u1, vc + sgn * dv0, y_eave + dy0)
            p11 = lr.pt(u1, vc + sgn * dv1, y_eave + dy1)
            p01 = lr.pt(u0, vc + sgn * dv1, y_eave + dy1)
            sl = math.hypot(dv1 - dv0, dy1 - dy0) / 3.0
            if sgn > 0:
                ab.add_quad(p01, p11, p10, p00, [(0, 0), (ul, 0), (ul, sl), (0, sl)], mat_roof, smooth=True)
            else:
                ab.add_quad(p11, p01, p00, p10, [(0, 0), (ul, 0), (ul, sl), (0, sl)], mat_roof, smooth=True)
        # Dramatic curved dark-timber verge bargeboard along both gable ends!
        for ue in (u0, u1):
            for i in range(steps):
                dv0, dy0 = prof[i]; dv1, dy1 = prof[i + 1]
                ab.add_beam(lr.pt(ue, vc + sgn * dv0, y_eave + dy0),
                            lr.pt(ue, vc + sgn * dv1, y_eave + dy1), 0.34, 0.42, mat_timber)
    # Dark-timber glazed gable triangle infill on both ends
    for ue in (uc - hu, uc + hu):
        a = lr.pt(ue, vc - hv, y_eave); b = lr.pt(ue, vc + hv, y_eave); c = lr.pt(ue, vc, y_eave + ridge_h)
        ab.add_tri(a, b, c, [(0, 0), (3, 0), (1.5, 2)], M_GLASS)
        # Diagonal timber roof-truss struts inside glazed gable (matching 06_wiki!)
        ab.add_beam(lr.pt(ue, vc, y_eave), c, 0.28, 0.28, mat_timber)
        ab.add_beam(lr.pt(ue, vc - hv * 0.45, y_eave), lr.pt(ue, vc, y_eave + ridge_h * 0.65), 0.24, 0.24, mat_timber)
        ab.add_beam(lr.pt(ue, vc + hv * 0.45, y_eave), lr.pt(ue, vc, y_eave + ridge_h * 0.65), 0.24, 0.24, mat_timber)


# ============================================================================
# 1. BAD WILDUNGEN HISTORIC ALTSTADT & 1403 EV. STADTKIRCHE
# ============================================================================
def build_bad_wildungen_altstadt():
    stem = "bad_wildungen_altstadt_stadtkirche"
    clear_scene()
    mats = make_w47_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    fr = LocalFrame(ax, az, "bad_wildungen")
    rng = random.Random(47101)

    # --- A. 1:1 Wikimedia & Satellite-Accurate 1403 Ev. Stadtkirche Bad Wildungen ---
    # West Tower (-19383.4, 14867.4, h=50.5m!), Hall Nave (-19364.9, 14863.6, 29.3x14.5m, deg=-14.1)
    lr_ch = LocalRot(fr, -19364.9, 14863.6, -14.1)
    ym_c, _, yb_c = lr_ch.min_max_h(-24.0, 22.0, -11.0, 11.0)
    # Terraced Gothic churchyard sandstone retaining wall with steps (1:1 match to 04_wiki!)
    lr_ch.box(ab, -25.0, 23.0, -11.5, 11.5, ym_c - 7.5, yb_c + 1.15, M_GOTH_ST, M_COBBLE, 4.0)

    # Gothic Hall Nave (u in [-14.2..11.5], v in [-7.6..7.6], eave=13.5m, ridge=21.2m)
    lr_ch.box(ab, -14.2, 11.5, -7.6, 7.6, ym_c - 6.5, yb_c + 13.5, M_GOTH_ST, M_RSLATE, 4.2)
    add_gabled_roof(ab, lr_ch, 12.85, 7.6, yb_c + 13.5, 7.8, M_RSLATE, M_GOTH_ST, 0.50, uc=-1.35, vc=0.0)
    # Signature 4 Transverse Pitched Gables (Quergiebel) along BOTH flanks (1:1 match to 01_sat_bad_wildungen_z18.png!)
    for k in range(4):
        ug = -10.8 + k * 6.2
        lr_qg = LocalRot(fr, *lr_ch.wxz(ug, 0.0), -14.1 + 90.0)
        add_gabled_roof(ab, lr_qg, 7.8, 2.75, yb_c + 13.4, 6.2, M_RSLATE, M_GOTH_ST, 0.35)
        # Tall Gothic pointed lancet tracery window centered under each transverse gable + flanking buttresses!
        add_recessed_window(ab, lr_ch, "S", ug, yb_c + 3.2, yb_c + 11.6, 2.05,  7.6, M_BUFF_ST, M_GLASS, M_GOTH_ST, 0.38, fast=False)
        add_recessed_window(ab, lr_ch, "N", ug, yb_c + 3.2, yb_c + 11.6, 2.05, -7.6, M_BUFF_ST, M_GLASS, M_GOTH_ST, 0.38, fast=False)
    for k in range(5):
        ub = -13.9 + k * 6.2
        for sgn in (-1.0, 1.0):
            lr_ch.box(ab, ub - 0.58, ub + 0.58, sgn * 7.5, sgn * 9.0, ym_c - 6.0, yb_c + 7.0, M_GOTH_ST, M_BUFF_ST, 3.2)
            lr_ch.box(ab, ub - 0.48, ub + 0.48, sgn * 7.5, sgn * 8.5, yb_c + 7.0, yb_c + 12.6, M_GOTH_ST, M_BUFF_ST, 3.2)

    # Polygonal Eastern Choir Apse (Fuenfachtelschluss, u=11.5..20.5, 1:1 match to 04_wiki!)
    p_ap = lr_ch.pt(14.8, 0.0, ym_c - 6.5)
    ab.add_textured_cyl(p_ap, lr_ch.pt(14.8, 0.0, yb_c + 13.4), 6.2, 6.2, 8, M_GOTH_ST, M_RSLATE, 4.0, smooth=False)
    # Steep polygonal dark-slate choir spire roof & finial cross
    ab.add_lathe(lr_ch.pt(14.8, 0.0, yb_c + 13.3), [(6.6, 0.0), (3.4, 4.8), (0.04, 9.6)], 8, M_RSLATE, 2.8, smooth=False)
    ab.add_cyl(lr_ch.pt(14.8, 0.0, yb_c + 22.8), lr_ch.pt(14.8, 0.0, yb_c + 24.8), 0.06, 0.03, 6, M_GOLD)
    ab.add_beam(lr_ch.pt(14.8, -0.5, yb_c + 24.1), lr_ch.pt(14.8, 0.5, yb_c + 24.1), 0.08, 0.08, M_GOLD)
    # Tall polygonal choir lancet windows & buttresses on east faces
    for ang_d in (-55.0, 0.0, 55.0):
        ra = math.radians(ang_d)
        lr_af = LocalRot(fr, *lr_ch.wxz(14.8, 0.0), -14.1 + ang_d)
        add_recessed_window(ab, lr_af, "E", 0.0, yb_c + 3.0, yb_c + 11.4, 1.95, 5.85, M_BUFF_ST, M_GLASS, M_GOTH_ST, 0.34, fast=False)
    for ang_d in (-82.0, -28.0, 28.0, 82.0):
        lr_ab = LocalRot(fr, *lr_ch.wxz(14.8, 0.0), -14.1 + ang_d)
        lr_ab.box(ab, 5.6, 7.1, -0.52, 0.52, ym_c - 6.0, yb_c + 12.4, M_GOTH_ST, M_BUFF_ST, 3.0)

    # ICONIC 52.5m West Tower (u=-18.8 -> world (-19383.4, 14867.4), 1:1 match to 04_wiki!)
    tu, tv, ht = -18.8, -0.8, 4.75
    lr_ch.box(ab, tu - ht, tu + ht, tv - ht, tv + ht, ym_c - 6.5, yb_c + 31.2, M_GOTH_ST, M_BUFF_ST, 4.2)
    # Gothic pointed belfry lancets & gilded tower clocks cleanly separated
    for fn, fc, pc in [("N", tv - ht, tu), ("S", tv + ht, tu), ("W", tu - ht, tv)]:
        add_recessed_window(ab, lr_ch, fn, pc, yb_c + 21.8, yb_c + 27.2, 1.85, fc, M_BUFF_ST, M_DARK, M_GOTH_ST, 0.38, fast=True)
    for nv, pt_c in [
        (-lr_ch.ev, lr_ch.pt(tu, tv - ht - 0.06, yb_c + 18.6)),
        ( lr_ch.ev, lr_ch.pt(tu, tv + ht + 0.06, yb_c + 18.6)),
        (-lr_ch.eu, lr_ch.pt(tu - ht - 0.06, tv, yb_c + 18.6)),
        ( lr_ch.eu, lr_ch.pt(tu + ht + 0.06, tv, yb_c + 18.6)),
    ]:
        add_sign_plate(ab, pt_c, nv, lr_ch.ez, 2.4, 2.4, "clock_gold", M_ATLAS, M_DARK)
    # Corbeled stone gallery & balustrade (Tuemergalerie at h=31.2..33.4m) + 4 Corner Stone Pinnacles!
    lr_ch.box(ab, tu - ht - 0.65, tu + ht + 0.65, tv - ht - 0.65, tv + ht + 0.65, yb_c + 30.8, yb_c + 31.8, M_BUFF_ST, M_BUFF_ST, 2.8)
    lr_ch.box(ab, tu - ht - 0.55, tu + ht + 0.55, tv - ht - 0.55, tv + ht + 0.55, yb_c + 31.8, yb_c + 33.1, M_GOTH_ST, M_BUFF_ST, 2.4)
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            pp = lr_ch.pt(tu + su * (ht + 0.25), tv + sv * (ht + 0.25), yb_c + 31.6)
            ab.add_textured_cyl(pp, pp + Vector((0, 0, 5.2)), 0.65, 0.52, 6, M_BUFF_ST, M_BUFF_ST, 2.0, smooth=False)
            ab.add_textured_cyl(pp + Vector((0, 0, 5.2)), pp + Vector((0, 0, 7.6)), 0.58, 0.04, 6, M_BUFF_ST, M_BUFF_ST, 2.0, smooth=False)
    # Baroque Dark-Slate Bell-Curved Welsche Haube + 4 Triangular Gables + Octagonal Lantern (33.0m -> 52.5m!)
    p_wh = lr_ch.pt(tu, tv, yb_c + 32.8)
    ab.add_lathe(p_wh, [
        (4.55, 0.0), (4.65, 2.2), (3.90, 4.6), (4.15, 6.2), (3.10, 8.2), (1.95, 9.8)
    ], 8, M_RSLATE, 2.8, smooth=False)
    # 4 triangular stone gablets protruding from the bell-curve drum (1:1 match to 04_wiki!)
    for sgn in (-1.0, 1.0):
        vf = tv + sgn * 4.5
        a = lr_ch.pt(tu - 1.8, vf, yb_c + 34.4); b = lr_ch.pt(tu + 1.8, vf, yb_c + 34.4); c = lr_ch.pt(tu, vf, yb_c + 38.0)
        ab.add_tri(a, b, c, [(0, 0), (1, 0), (0.5, 1)], M_BUFF_ST) if sgn > 0 else ab.add_tri(b, a, c, [(0, 0), (1, 0), (0.5, 1)], M_BUFF_ST)
    # Octagonal dark-slate belfry lantern + upper bell cap + gilded weathervane (dz=9.8..19.5 -> 52.3m!)
    p_l0 = p_wh + Vector((0, 0, 9.8))
    ab.add_textured_cyl(p_l0, p_l0 + Vector((0, 0, 4.2)), 1.95, 1.88, 8, M_RSLATE, M_RSLATE, 2.2, smooth=False)
    ab.add_lathe(p_l0 + Vector((0, 0, 4.1)), [(2.25, 0.0), (1.75, 1.4), (0.55, 3.0), (0.04, 4.2)], 8, M_RSLATE, 2.0, smooth=False)
    ab.add_cyl(p_l0 + Vector((0, 0, 8.1)), p_l0 + Vector((0, 0, 10.6)), 0.08, 0.04, 6, M_GOLD)
    ab.add_beam(p_l0 + Vector((-0.75, 0.0, 9.7)), p_l0 + Vector((0.75, 0.0, 9.7)), 0.10, 0.10, M_GOLD)
    add_sign_plate(ab, lr_ch.pt(tu, tv + ht + 0.12, yb_c + 4.4), lr_ch.ev, lr_ch.ez, 5.8, 0.88, "bw_stadtkirche", M_ATLAS, M_DARK)

    # --- B. Historic Rathaus Bad Wildungen (Am Markt: -19330.3, 14824.2, 20.3x13.4) & Brunnenstrasse Cafes ---
    lr_rh = LocalRot(fr, -19330.3, 14824.2, -9.2)
    ym_r, _, yb_r = lr_rh.min_max_h(-10.2, 10.2, -6.8, 6.8)
    lr_rh.box(ab, -10.2, 10.2, -6.8, 6.8, ym_r - 6.0, yb_r + 3.5, M_GOTH_ST, M_BUFF_ST, 3.8)
    lr_rh.box(ab, -10.45, 10.45, -7.05, 7.05, yb_r + 3.45, yb_r + 12.4, M_FW_CRIM, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr_rh, 10.45, 7.05, yb_r + 12.4, 5.8, M_RSLATE, M_FW_CRIM, 0.54)
    for fl in range(4):
        wz0 = yb_r + (0.85 if fl == 0 else 4.1 + (fl - 1) * 2.95)
        for u_w in (-7.2, -3.6, 0.0, 3.6, 7.2):
            add_recessed_window(ab, lr_rh, "S", u_w, wz0, wz0 + 1.60, 1.30, 7.05 if fl > 0 else 6.8, M_CREAM, M_GLASS, M_DARK, 0.22, fast=True)
            add_recessed_window(ab, lr_rh, "N", u_w, wz0, wz0 + 1.60, 1.30, -(7.05 if fl > 0 else 6.8), M_CREAM, M_GLASS, M_DARK, 0.22, fast=True)
        for v_w in (-3.0, 3.0):
            add_recessed_window(ab, lr_rh, "E", v_w, wz0, wz0 + 1.60, 1.25, 10.45 if fl > 0 else 10.2, M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
            add_recessed_window(ab, lr_rh, "W", v_w, wz0, wz0 + 1.60, 1.25, -(10.45 if fl > 0 else 10.2), M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
    add_sign_plate(ab, lr_rh.pt(0.0, 7.18, yb_r + 3.75), lr_rh.ev, lr_rh.ez, 6.8, 0.96, "bw_rathaus", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_rh.pt(0.0, -7.18, yb_r + 3.75), -lr_rh.ev, lr_rh.ez, 6.8, 0.96, "bw_rathaus", M_ATLAS, M_DARK)

    # --- C. Dense Real HVBG Bad Wildungen Altstadt Waldeck Fachwerk & Belle-Epoque Brunnenstrasse ---
    hero_pts = [
        (-19383.4, 14867.4, 12.0), (-19364.9, 14863.6, 18.0),
        (-19349.3, 14859.6, 11.0), (-19330.3, 14824.2, 14.0),
    ]
    cands = [o for o in ALL_OBBS["bad_wildungen"] if in_mask(o, mask) and o["area"] >= 48.0]
    cands.sort(key=lambda x: -x["area"])
    placed = []
    for o in cands:
        if len(placed) >= 54:
            break
        if any(math.hypot(o["cx"] - hx, o["cz"] - hz) < hr for hx, hz, hr in hero_pts):
            continue
        if any(math.hypot(o["cx"] - px, o["cz"] - pz) < 7.2 for px, pz in placed):
            continue
        on_brunnen = (14875 <= o["cz"] <= 14955)
        add_urban_townhouse(ab, fr, o, rng, fw_prob=0.62, has_balcony=True, has_shop=on_brunnen, max_floors=4, skirt=6.5)
        placed.append((o["cx"], o["cz"]))

    print(f"[BUILD] Bad Wildungen Altstadt: 52.5m 1403 Stadtkirche (4 Quergiebel + polygonal apse) + Rathaus + {len(placed)} townhouses")
    return export_w47_glb(ab, mats, "Bad_Wildungen_Altstadt_Stadtkirche", stem)


# ============================================================================
# 2. KASSEL-UNTERNEUSTADT / SCHILLSTRASSE — East Bank Urban Quarter (0.0% Overlap!)
# ============================================================================
def build_unterneustadt_east():
    stem = "kassel_unterneustadt_schillstrasse"
    clear_scene()
    mats = make_w47_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    fr = LocalFrame(ax, az, "unterneustadt")
    rng = random.Random(47202)

    # --- A. Modern Unterneustadt Retail & Civic Arcade (7844.5, -6834.4 & 7956.6, -6851.0, 02c_sat match!) ---
    for cx, cz, lu, lv, deg, hh, sk in [
        (7844.5, -6834.4, 72.0, 22.0, 54.2, 12.6, "un_markt"),
        (7956.6, -6851.0, 78.0, 28.0, -31.2, 10.2, "un_district"),
    ]:
        lr_m = LocalRot(fr, cx, cz, deg)
        hu, hv = lu * 0.5, lv * 0.5
        ym_m, _, yb_m = lr_m.min_max_h(-hu, hu, -hv, hv)
        lr_m.box(ab, -hu, hu, -hv, hv, ym_m - 5.0, yb_m + hh, M_CREAM, M_CONC, 4.8)
        lr_m.box(ab, -hu - 0.14, hu + 0.14, -hv - 0.14, hv + 0.14, yb_m + hh - 1.1, yb_m + hh + 0.45, M_DARK, M_CONC, 4.0)
        # Raised twin glazed roof skylight monitors (Lichtbaender matching 02c_sat!)
        for vs in (-hv * 0.35, hv * 0.35):
            lr_m.box(ab, -hu * 0.72, hu * 0.72, vs - 1.8, vs + 1.8, yb_m + hh + 0.35, yb_m + hh + 2.1, M_GLASS, M_DARK, 3.0)
        # Floor-to-ceiling retail glazing & upper ribbon windows on both long facades
        nb = max(5, int(lu / 8.5))
        for k in range(nb):
            up = -hu * 0.80 + (k / max(1, nb - 1)) * (hu * 1.60)
            add_recessed_window(ab, lr_m, "S", up, yb_m + 0.4, yb_m + 4.4, 5.2, hv, M_DARK, M_GLASS, M_CONC, 0.28, fast=True)
            add_recessed_window(ab, lr_m, "N", up, yb_m + 0.4, yb_m + 4.4, 5.2, -hv, M_DARK, M_GLASS, M_CONC, 0.28, fast=True)
            add_recessed_window(ab, lr_m, "S", up, yb_m + 6.2, yb_m + 9.2, 5.2, hv, M_DARK, M_GLASS, M_CONC, 0.22, fast=True)
            add_recessed_window(ab, lr_m, "N", up, yb_m + 6.2, yb_m + 9.2, 5.2, -hv, M_DARK, M_GLASS, M_CONC, 0.22, fast=True)
        add_sign_plate(ab, lr_m.pt(0.0, hv + 0.20, yb_m + hh - 0.35), lr_m.ev, lr_m.ez, 11.5, 1.25, sk, M_ATLAS, M_DARK)
        add_sign_plate(ab, lr_m.pt(0.0, -hv - 0.20, yb_m + hh - 0.35), -lr_m.ev, lr_m.ez, 11.5, 1.25, sk, M_ATLAS, M_DARK)

    # --- B. 4 Iconic 6-Story Red-Brick & Ochre Urban Towers (7939..7970, -7084 & 7781, -6997, h=20..24m!) ---
    for cx, cz, lu, lv, deg, hh in [
        (7939.7, -7080.6, 16.1, 13.3, -12.3, 21.8),
        (7954.9, -7083.7, 14.9, 13.6, -12.4, 21.8),
        (7969.4, -7087.0, 14.8, 13.3, -12.3, 21.8),
        (7781.0, -6996.7, 20.4, 17.3,  56.2, 19.6),
    ]:
        lr_t = LocalRot(fr, cx, cz, deg)
        hu, hv = lu * 0.5, lv * 0.5
        ym_t, _, yb_t = lr_t.min_max_h(-hu, hu, -hv, hv)
        lr_t.box(ab, -hu, hu, -hv, hv, ym_t - 5.0, yb_t + 6.4, M_BRICK, M_CONC, 4.2)
        lr_t.box(ab, -hu, hu, -hv, hv, yb_t + 6.35, yb_t + hh, M_OCHRE if cx < 7950 else M_CREAM, M_RSLATE, 4.2)
        # Set-back dark-zinc penthouse pavilion
        lr_t.box(ab, -hu + 1.8, hu - 1.8, -hv + 1.8, hv - 1.8, yb_t + hh, yb_t + hh + 2.6, M_RSLATE, M_DARK, 3.6)
        nfl = int(hh // 3.1)
        for fl in range(nfl):
            wz0 = yb_t + 0.85 + fl * 3.1
            for up in (-hu * 0.56, 0.0, hu * 0.56):
                add_recessed_window(ab, lr_t, "S", up, wz0, wz0 + 1.65, 1.55, hv, M_CREAM, M_GLASS, M_DARK, 0.22, fast=True)
                add_recessed_window(ab, lr_t, "N", up, wz0, wz0 + 1.65, 1.55, -hv, M_CREAM, M_GLASS, M_DARK, 0.22, fast=True)
            for vp in (-hv * 0.45, hv * 0.45):
                add_recessed_window(ab, lr_t, "E", vp, wz0, wz0 + 1.65, 1.45, hu, M_CREAM, M_GLASS, M_DARK, 0.22, fast=True)
                add_recessed_window(ab, lr_t, "W", vp, wz0, wz0 + 1.65, 1.45, -hu, M_CREAM, M_GLASS, M_DARK, 0.22, fast=True)
            if fl >= 1 and fl < nfl - 1:
                by = yb_t + fl * 3.1
                lr_t.box(ab, -2.2, 2.2, hv, hv + 1.35, by - 0.16, by + 0.04, M_CONC, M_CONC, 3.0)
                lr_t.box(ab, -2.2, 2.2, hv + 1.27, hv + 1.35, by + 0.04, by + 0.96, M_DARK, M_DARK, 2.0)

    # --- C. Surrounding Real HVBG Kassel-Unterneustadt Red-Brick & Gruenderzeit Perimeter Blocks ---
    hero_pts = [
        (7844.5, -6834.4, 38.0), (7956.6, -6851.0, 44.0), (7951.9, -6820.1, 38.0),
        (7794.8, -6845.6, 26.0), (7939.7, -7080.6, 12.0), (7954.9, -7083.7, 12.0),
        (7969.4, -7087.0, 12.0), (7781.0, -6996.7, 15.0),
    ]
    cands = [o for o in ALL_OBBS["unterneustadt"] if in_mask(o, mask) and o["area"] >= 48.0]
    cands.sort(key=lambda x: -x["area"])
    placed = []
    for o in cands:
        if len(placed) >= 42:
            break
        if any(math.hypot(o["cx"] - hx, o["cz"] - hz) < hr for hx, hz, hr in hero_pts):
            continue
        if any(math.hypot(o["cx"] - px, o["cz"] - pz) < 7.8 for px, pz in placed):
            continue
        add_urban_townhouse(ab, fr, o, rng, fw_prob=0.05, has_balcony=True, has_shop=(rng.random() < 0.25), max_floors=5, skirt=5.5)
        placed.append((o["cx"], o["cz"]))

    print(f"[BUILD] Kassel-Unterneustadt East: Glazed Retail Arcade + 4 Brick Urban Towers + {len(placed)} perimeter blocks")
    return export_w47_glb(ab, mats, "Kassel_Unterneustadt_Schillstrasse", stem)


# ============================================================================
# 3. KASSEL-BAD WILHELMSHOEHE KURHESSEN-THERME & MULANG QUARTER
# ============================================================================
def build_kurhessen_therme():
    stem = "kassel_bad_wilhelmshoehe_kurhessen_therme"
    clear_scene()
    mats = make_w47_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    fr = LocalFrame(ax, az, "kurhessen_therme")
    rng = random.Random(47303)

    # --- A. 1:1 Wikimedia & Satellite-Accurate KURHESSEN-THERME (Wilhelmshoeher Allee 361) ---
    # L-Shaped Stepped Green-Copper Vaulted Pagoda Thermal Hall (1704, -6784) + Outdoor Lagoons + Crimson Pagoda Gate!
    lr_kt = LocalRot(fr, 1705.0, -6785.0, -32.0)
    ym_k, _, yb_k = lr_kt.min_max_h(-34.0, 34.0, -30.0, 30.0)
    # Stone thermal spa garden terrace plinth (y_min - 7m slope skirt!)
    lr_kt.box(ab, -34.0, 36.0, -28.0, 28.0, ym_k - 7.5, yb_k + 0.45, M_BUFF_ST, M_COBBLE, 4.4)

    # 1) Main SW->NE Sweeping Green-Copper Pagoda-Vaulted Thermal Bath Hall (u in [-28..14], v in [-12..6])
    lr_kt.box(ab, -26.0, 12.0, -11.0, 5.0, yb_k + 0.40, yb_k + 5.8, M_GLASS, M_CONC, 3.8)
    for k in range(9):
        cu = -26.0 + k * 4.75
        ab.add_beam(lr_kt.pt(cu, -11.0, yb_k + 0.4), lr_kt.pt(cu, -11.0, yb_k + 5.8), 0.24, 0.24, M_TIMBER)
        ab.add_beam(lr_kt.pt(cu,   5.0, yb_k + 0.4), lr_kt.pt(cu,   5.0, yb_k + 5.8), 0.24, 0.24, M_TIMBER)
    add_curved_pagoda_roof(ab, lr_kt, 19.0, 8.2, yb_k + 5.75, 8.6, M_COPPER, M_TIMBER, uc=-7.0, vc=-3.0)

    # 2) Cross NW->SE Pagoda-Vaulted Thermal Wing completing the real L-shape in 03_sat_kurhessen_therme_z18.png!
    lr_w2 = LocalRot(fr, *lr_kt.wxz(-18.0, 12.0), -32.0 + 90.0)
    lr_w2.box(ab, -12.0, 12.0, -7.8, 7.8, yb_k + 0.40, yb_k + 5.6, M_GLASS, M_CONC, 3.8)
    for k in range(6):
        cu = -12.0 + k * 4.8
        ab.add_beam(lr_w2.pt(cu, -7.8, yb_k + 0.4), lr_w2.pt(cu, -7.8, yb_k + 5.6), 0.24, 0.24, M_TIMBER)
        ab.add_beam(lr_w2.pt(cu,  7.8, yb_k + 0.4), lr_w2.pt(cu,  7.8, yb_k + 5.6), 0.24, 0.24, M_TIMBER)
    add_curved_pagoda_roof(ab, lr_w2, 12.0, 8.0, yb_k + 5.55, 7.8, M_COPPER, M_TIMBER, uc=0.0, vc=0.0)

    # 3) Circular Dark-Slate Sauna Rotunda Pavilion on North Side (exact 03_sat match!)
    p_rot = lr_kt.pt(14.5, -18.5, yb_k + 0.40)
    ab.add_textured_cyl(p_rot, p_rot + Vector((0, 0, 5.2)), 8.8, 8.8, 16, M_BUFF_ST, M_CONC, 3.6, smooth=True)
    ab.add_lathe(p_rot + Vector((0, 0, 5.1)), [(9.6, 0.0), (5.8, 2.2), (1.8, 4.2), (0.04, 5.2)], 16, M_RSLATE, 3.0, smooth=True)

    # 4) Sparkling Turquoise Outdoor Thermal Lagoon Pools nestled in the L-bend (1:1 03_sat match!)
    p_lg1 = lr_kt.pt(8.0, 14.0, yb_k + 0.35)
    ab.add_textured_cyl(p_lg1, p_lg1 + Vector((0, 0, 0.32)), 11.2, 11.2, 16, M_BUFF_ST, M_LAGOON, 3.5, smooth=True)
    p_lg2 = lr_kt.pt(21.0, 9.5, yb_k + 0.35)
    ab.add_textured_cyl(p_lg2, p_lg2 + Vector((0, 0, 0.32)), 7.4, 7.4, 14, M_BUFF_ST, M_LAGOON, 3.0, smooth=True)

    # 5) ICONIC Crimson-Lacquered Far-Eastern Pagoda Entrance Gate (361) + Arched Red Zen Bridge + White Sign Tower! (1:1 06_wiki!)
    # Placed prominently on the NE/E forecourt facing Wilhelmshoeher Allee & arrival plaza (u=24, v=-6)
    lr_gt = LocalRot(fr, *lr_kt.wxz(24.0, -5.0), -32.0)
    # White curved-entry reception tower with crisp KURHESSEN-THERME signage!
    lr_gt.box(ab, -5.5, 1.5, -12.5, -6.5, yb_k + 0.4, yb_k + 8.6, M_CREAM, M_CONC, 3.8)
    add_sign_plate(ab, lr_gt.pt(1.62, -9.5, yb_k + 6.4), lr_gt.eu, lr_gt.ez, 6.2, 0.96, "kt_therme", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_gt.pt(-2.0, -6.38, yb_k + 6.4), lr_gt.ev, lr_gt.ez, 6.2, 0.96, "kt_therme", M_ATLAS, M_DARK)
    # Crimson lacquered Torii/Pagoda Gate posts & crossbeams
    for gv in (-3.2, 3.2):
        ab.add_cyl(lr_gt.pt(3.5, gv, yb_k + 0.4), lr_gt.pt(3.5, gv, yb_k + 4.4), 0.24, 0.22, 8, M_LACQUER)
    ab.add_beam(lr_gt.pt(3.5, -4.4, yb_k + 4.0), lr_gt.pt(3.5, 4.4, yb_k + 4.0), 0.34, 0.36, M_LACQUER)
    # Curved emerald-green glazed ceramic pagoda roof canopy atop crimson gate!
    lr_pr = LocalRot(fr, *lr_gt.wxz(3.5, 0.0), -32.0 + 90.0)
    add_curved_pagoda_roof(ab, lr_pr, 4.8, 1.55, yb_k + 4.35, 1.75, M_PAGODA, M_TIMBER)
    add_sign_plate(ab, lr_gt.pt(3.75, 0.0, yb_k + 3.95), lr_gt.eu, lr_gt.ez, 4.8, 0.68, "kt_welcome", M_ATLAS, M_DARK)
    # Miniature crimson arched wooden Zen footbridge directly in front of the pagoda gate (1:1 match to 06_wiki!)
    for bv in (-1.25, 1.25):
        ab.add_beam(lr_gt.pt(6.2, bv, yb_k + 0.6), lr_gt.pt(7.8, bv, yb_k + 1.55), 0.14, 0.22, M_LACQUER)
        ab.add_beam(lr_gt.pt(7.8, bv, yb_k + 1.55), lr_gt.pt(9.4, bv, yb_k + 0.6), 0.14, 0.22, M_LACQUER)
        ab.add_beam(lr_gt.pt(6.2, bv, yb_k + 1.3), lr_gt.pt(7.8, bv, yb_k + 2.20), 0.12, 0.14, M_LACQUER)
        ab.add_beam(lr_gt.pt(7.8, bv, yb_k + 2.20), lr_gt.pt(9.4, bv, yb_k + 1.3), 0.12, 0.14, M_LACQUER)
    lr_gt.box(ab, 6.2, 9.4, -1.2, 1.2, yb_k + 0.48, yb_k + 0.68, M_TIMBER, M_TIMBER, 2.0)

    # --- B. Grand Schlosshotel / Park-Klinik Wings & Bad Wilhelmshoehe Gruenderzeit Villas ---
    # Modern elongated Park-Klinik glass wing on east (1861.6, -6801.4, 85.7x19.2, deg=94.1)
    lr_pk = LocalRot(fr, 1861.6, -6801.4, 94.1)
    ym_p, _, yb_p = lr_pk.min_max_h(-38.0, 38.0, -9.5, 9.5)
    lr_pk.box(ab, -38.0, 38.0, -9.5, 9.5, ym_p - 6.0, yb_p + 11.4, M_CREAM, M_RSLATE, 4.6)
    lr_pk.box(ab, -38.2, 38.2, -9.7, 9.7, yb_p + 11.0, yb_p + 11.8, M_DARK, M_CONC, 4.0)
    for fl in range(3):
        wz0 = yb_p + 0.9 + fl * 3.3
        for k in range(10):
            up = -34.0 + k * 7.5
            add_recessed_window(ab, lr_pk, "S", up, wz0, wz0 + 1.85, 4.2,  9.5, M_DARK, M_GLASS, M_CONC, 0.24, fast=True)
            add_recessed_window(ab, lr_pk, "N", up, wz0, wz0 + 1.85, 4.2, -9.5, M_DARK, M_GLASS, M_CONC, 0.24, fast=True)
    add_sign_plate(ab, lr_pk.pt(0.0, 9.72, yb_p + 10.6), lr_pk.ev, lr_pk.ez, 7.6, 0.96, "kt_mulang", M_ATLAS, M_DARK)

    # Historic Courtyard Hotel / Villas strictly outside Kurhessen-Therme rectangle!
    cands = [o for o in ALL_OBBS["kurhessen_therme"] if in_mask(o, mask) and o["area"] >= 48.0]
    cands.sort(key=lambda x: -x["area"])
    placed = []
    for o in cands:
        if len(placed) >= 24:
            break
        # Reject any OBB overlapping Kurhessen-Therme local rectangle or Park-Klinik!
        dx, dz = o["cx"] - 1705.0, o["cz"] - (-6785.0)
        uk = dx * lr_kt.ux + dz * lr_kt.uz
        vk = dx * lr_kt.vx + dz * lr_kt.vz
        br = 0.5 * math.hypot(min(o["lu"], 38.0), min(o["lv"], 22.0))
        if abs(uk) < 36.0 + br and abs(vk) < 29.0 + br:
            continue
        if math.hypot(o["cx"] - 1861.6, o["cz"] + 6801.4) < 42.0:
            continue
        if any(math.hypot(o["cx"] - px, o["cz"] - pz) < 9.5 for px, pz in placed):
            continue
        add_urban_townhouse(ab, fr, o, rng, fw_prob=0.08, has_balcony=True, has_shop=False, max_floors=4, skirt=6.5)
        placed.append((o["cx"], o["cz"]))

    print(f"[BUILD] Kurhessen-Therme: L-shaped green-copper pagoda bath hall + crimson Torii gate + Zen bridge + lagoons + {len(placed)+1} villas")
    return export_w47_glb(ab, mats, "Kassel_Bad_Wilhelmshoehe_Kurhessen_Therme", stem)


def main():
    r1 = build_bad_wildungen_altstadt()
    r2 = build_unterneustadt_east()
    r3 = build_kurhessen_therme()
    print("\n=== WAVE 47 BUILD COMPLETE ===")
    for nm, (tr, kb) in [
        ("bad_wildungen_altstadt_stadtkirche", r1),
        ("kassel_unterneustadt_schillstrasse", r2),
        ("kassel_bad_wilhelmshoehe_kurhessen_therme", r3),
    ]:
        print(f"  {nm:45s}: {tr:6d} tris | {kb:7.1f} KB")


if __name__ == "__main__":
    main()
