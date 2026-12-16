#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 59 Hero Architectural Builder — Upland & Waldeck Architectural Showstoppers (smashing past 300 landmarks!):
  1. willingen_viadukt_center.glb
       - 1:1 1917 Willinger Eisenbahnviadukt (294 m x 33 m high 11-arch pale-grey hammered stone railway viaduct,
         TRUE 3D semicircular arches, iconic TRIPLE narrow vertical spandrel relief arches Sparboegen over every pier,
         dressed-stone Gruppenpfeiler group piers with parapet balconies, steel deck railings, wooden sleepers & twin rails,
         wide 24 m clear open span over Waldecker Strasse!) + Upland slate resort chalets in 2 surgical masks
  2. waldeck_sachsenhausen_stadtturm.glb
       - 1:1 13th-c. Gothic St. Nikolaus Stadtkirche (38.7 m warm buff-red sandstone west tower, 4 corner slate Ecktuerme,
         steep octagonal Knickhelm spire, 3-bay cross-gabled Querdaecher nave, Gothic south portal + oculus, elevated polygonal choir)
       - Historic Rathaus Sachsenhausen + 46 Waldeck Fachwerk Altstadt buildings
  3. edertal_schloss_bergheim_1786.glb
       - 1:1 1786 Late-Baroque Schloss Bergheim (butter-yellow 3-wing palace with 3D dark-green louvered shutters,
         pedimented central risalit, weathered clay hipped roof & garden terrace) + 26.1 m Ev. Martinskirche + 44 village buildings
  4. bad_arolsen_landau_altstadt.glb
       - 1290 Gothic Ev. Stadtkirche Landau (38.7 m summit tower) + 1555 Wasserkunst (26.2 m medieval water tower)
       - 1300 Schloss Landau hilltop palace (steep mansard slate roof & twin dormer rows) in 2 surgical masks + 42 buildings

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

from wave59_common import (
    ANCHORS, MULTI_MASKS, OBBS_JSON,
    M_VIADUCT, M_VTRIM, M_BALLAST, M_BUTTER, M_WHITE, M_CREAM, M_OCHRE,
    M_WSAND, M_LSTONE, M_FW_DARK, M_FW_CRIM, M_RSLATE, M_RCLAY, M_RBROWN,
    M_SHUTTER, M_GLASS, M_DARK, M_TIMBER, M_GOLD, M_CONC, M_ATLAS,
    clear_scene, make_w59_materials, ArchBuilder, LocalFrame, LocalRot,
    terrain_h, add_recessed_window, add_sign_plate, add_gabled_roof, add_hipped_roof,
    add_waldeck_house, export_w59_glb,
)

with open(OBBS_JSON, "r") as _of:
    ALL_OBBS = json.load(_of)


def dedup_obbs(obbs, min_dist=6.2):
    out = []
    for o in sorted(obbs, key=lambda x: -x["area"]):
        if all(math.hypot(o["cx"] - p["cx"], o["cz"] - p["cz"]) >= min_dist for p in out):
            out.append(o)
    return out


def in_any_mask(cx, cz, mlist, pad=4.0):
    return any(m["minX"] + pad <= cx <= m["maxX"] - pad and m["minZ"] + pad <= cz <= m["maxZ"] - pad for m in mlist)


# =============================================================================
# 1. WILLINGEN (UPLAND) — 1:1 1917 WILLINGER EISENBAHNVIADUKT & ALPINE CHALETS
# =============================================================================
def build_willingen_viadukt():
    stem = "willingen_viadukt_center"
    clear_scene()
    mats = make_w59_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "willingen")
    mlist = MULTI_MASKS[stem]
    rng = random.Random(5901)

    # EXACT 1917 Willinger Eisenbahnviadukt alignment from tile 290_391 struct_pos:
    # Runs 294 m from NW abutment (-54862, -4234.5, deckY=587.0) through center (-54729, -4166.8, deckY=588.0)
    # to SE abutment (-54596, -4099.0, deckY=589.0) -> heading = atan2(135.5, 266.0) = +27.0 deg!
    lr = LocalRot(fr, -54729.0, -4166.8, 27.0)
    n_arches = 11
    span = 26.4  # 11 * 26.4 = 290.4 m spanning u = -145.2 .. +145.2!
    u_start = -0.5 * n_arches * span
    hw = 3.55    # 7.1 m deck width

    def deck_y(u):
        # Smooth upward rail gradient from 587.0 (NW, u=-145.2) to 589.0 (SE, u=+145.2)
        return 588.0 + (u / 145.2) * 1.0

    # --- 1A. CONTINUOUS VIADUCT RAIL DECK, CORNICE, BALLAST TRACKS & DARK STEEL RAILINGS ---
    n_deck = 22
    du_d = (n_arches * span + 14.0) / n_deck
    u0_d = u_start - 7.0
    for i in range(n_deck):
        ua = u0_d + i * du_d
        ub = ua + du_d
        ya, yb = deck_y(ua), deck_y(ub)
        ym = 0.5 * (ya + yb)
        # Main concrete/stone deck slab + projecting cornice lip
        lr.box(ab, ua, ub, -hw - 0.35, hw + 0.35, ym - 1.15, ym + 0.15, M_VTRIM, M_CONC, 4.0)
        # Ballast + wooden sleepers + twin steel rails on top!
        p0 = lr.pt(ua, -hw + 0.35, ya + 0.16); p1 = lr.pt(ub, -hw + 0.35, yb + 0.16)
        p2 = lr.pt(ub,  hw - 0.35, yb + 0.16); p3 = lr.pt(ua,  hw - 0.35, ya + 0.16)
        ab.add_quad(p0, p1, p2, p3, [(0, 0), (0, du_d / 3.2), (1, du_d / 3.2), (1, 0)], M_BALLAST)
        # Dark steel safety railings on both sides
        for sgn in (-1.0, 1.0):
            vr = sgn * (hw + 0.22)
            ab.add_beam(lr.pt(ua, vr, ya + 1.25), lr.pt(ub, vr, yb + 1.25), 0.10, 0.10, M_DARK)
            ab.add_beam(lr.pt(ua, vr, ya + 0.68), lr.pt(ub, vr, yb + 0.68), 0.07, 0.07, M_DARK)
            ab.add_beam(lr.pt(ua, vr, ya + 0.15), lr.pt(ua, vr, ya + 1.28), 0.08, 0.08, M_DARK)

    # --- 1B. 12 TAPERED VALLEY PIERS (including 3 MASSIVE GRUPPENPFEILER + ABUTMENTS) ---
    # Pier positions u_p[k] for k=0..11; notice Arch #7 (between k=7 u=+39.6 and k=8 u=+66.0) straddles Waldecker Strasse CLEANLY!
    for k in range(n_arches + 1):
        up = u_start + k * span
        yd = deck_y(up)
        yg = terrain_h(*lr.wxz(up, 0.0), "willingen")
        is_end = (k == 0 or k == n_arches)
        is_group = (k in (3, 7))  # Iconic thick Gruppenpfeiler group piers every 3rd-4th arch (matching Wikimedia photo!)
        pw_top = 4.6 if is_end else (2.85 if is_group else 1.75)
        pw_bot = 5.6 if is_end else (3.70 if is_group else 2.55)
        vh_top = hw + (0.65 if is_group else 0.10)
        vh_bot = hw + (1.45 if is_group else 0.85)
        y_spring = yd - 12.2  # Arch springing line (12.2 m below deck)
        y_base = yg - 8.5

        # Tapered pier shaft from y_base up to y_spring (constructed as crisp tapered frustum!)
        if y_spring > y_base + 0.5:
            b_pts = [lr.pt(up - pw_bot, -vh_bot, y_base), lr.pt(up + pw_bot, -vh_bot, y_base),
                     lr.pt(up + pw_bot,  vh_bot, y_base), lr.pt(up - pw_bot,  vh_bot, y_base)]
            t_pts = [lr.pt(up - pw_top, -vh_top, y_spring), lr.pt(up + pw_top, -vh_top, y_spring),
                     lr.pt(up + pw_top,  vh_top, y_spring), lr.pt(up - pw_top,  vh_top, y_spring)]
            dh = (y_spring - y_base) / 4.5
            for s in range(4):
                sn = (s + 1) % 4
                w_s = (b_pts[sn] - b_pts[s]).length / 4.5
                ab.add_quad(b_pts[s], b_pts[sn], t_pts[sn], t_pts[s], [(0, 0), (w_s, 0), (w_s, dh), (0, dh)], M_VIADUCT)
        # Upper spandrel pier block from y_spring to deck
        lr.box(ab, up - pw_top, up + pw_top, -vh_top, vh_top, y_spring, yd - 1.10, M_VIADUCT, M_VTRIM, 4.2)

        # Gruppenpfeiler projecting ashlar pilaster & raised stone observation balcony (Austritt) — 1:1 Wikimedia photo!
        if is_group:
            lr.box(ab, up - pw_top - 0.35, up + pw_top + 0.35, -vh_top - 0.35, vh_top + 0.35, yd - 1.45, yd + 1.35, M_VTRIM, M_CONC, 3.2)
            # Small recessed vertical niche on Gruppenpfeiler
            for sgn in (-1.0, 1.0):
                lr.box(ab, up - 0.7, up + 0.7, sgn * (vh_top - 0.15), sgn * (vh_top + 0.12), yd - 8.2, yd - 2.6, M_DARK, M_VTRIM, 2.0)
        elif not is_end:
            # ICONIC 1917 WILLINGER VIADUKT TRIPLE NARROW VERTICAL SPANDREL RELIEF ARCHES (SPARBOEGEN) OVER EVERY PIER!!
            # 3 tall narrow recessed dark-shadowed vertical slits directly over each regular pier (1:1 from Wikimedia photo!)
            for su in (-2.55, 0.0, 2.55):
                slit_h = 5.4 if su == 0.0 else 4.2
                for sgn in (-1.0, 1.0):
                    # Back shadow recess + protruding stone dividers on both valley facades!
                    v0, v1 = (hw - 0.12, hw + 0.22) if sgn > 0 else (-hw - 0.22, -hw + 0.12)
                    lr.box(ab, up + su - 0.58, up + su + 0.58, v0, v1, yd - 1.9 - slit_h, yd - 1.9, M_DARK, M_VTRIM, 2.0)
                    # Curved arch top keystone cap over each Sparbogen
                    lr.box(ab, up + su - 0.68, up + su + 0.68, v0, v1 + sgn * 0.08, yd - 2.0, yd - 1.55, M_VTRIM, M_VTRIM, 2.0)

        # Heritage monument plaque on Pier #7 beside Waldecker Strasse (cleanly above road verge!)
        if k == 7:
            add_sign_plate(ab, lr.pt(up, vh_bot + 0.15, yg + 5.2), lr.ev, lr.ez, 7.6, 2.1, "viadukt", M_ATLAS, M_DARK)

    # --- 1C. 11 TRUE 3D SEMICIRCULAR ARCH BARRELS & SPANDREL WALLS ---
    n_seg = 12
    for a in range(n_arches):
        u_mid = u_start + (a + 0.5) * span
        yd = deck_y(u_mid)
        r_arch = span * 0.5 - 1.70  # 11.5 m inner clear arch radius (23.0 m clear opening!)
        y_sp = yd - 12.2
        y_top = yd - 1.12
        for s in range(n_seg):
            ang0 = math.pi * (1.0 - s / n_seg)
            ang1 = math.pi * (1.0 - (s + 1) / n_seg)
            ua = u_mid + math.cos(ang0) * r_arch
            ub = u_mid + math.cos(ang1) * r_arch
            ya = y_sp + math.sin(ang0) * r_arch
            yb = y_sp + math.sin(ang1) * r_arch
            # Underside intrados barrel vault quad
            p0 = lr.pt(ua, -hw, ya); p1 = lr.pt(ub, -hw, yb)
            p2 = lr.pt(ub,  hw, yb); p3 = lr.pt(ua,  hw, ya)
            ab.add_quad(p0, p3, p2, p1, [(0, 0), (2.0, 0), (2.0, 0.8), (0, 0.8)], M_VTRIM, smooth=True)
            # Both outer spandrel wall quads (from arch intrados curve up to deck cornice!)
            du_s = abs(ub - ua) / 4.0
            for sgn in (-1.0, 1.0):
                vs = sgn * hw
                q0 = lr.pt(ua, vs, ya); q1 = lr.pt(ub, vs, yb)
                q2 = lr.pt(ub, vs, y_top); q3 = lr.pt(ua, vs, y_top)
                if sgn > 0:
                    ab.add_quad(q0, q1, q2, q3, [(0, 0), (du_s, 0), (du_s, (y_top - yb) / 4.0), (0, (y_top - ya) / 4.0)], M_VIADUCT)
                else:
                    ab.add_quad(q1, q0, q3, q2, [(0, 0), (du_s, 0), (du_s, (y_top - ya) / 4.0), (0, (y_top - yb) / 4.0)], M_VIADUCT)

    # Yellow Willingen (Upland) welcome board cleanly on green verge near Pier #6
    ws_y = terrain_h(*lr.wxz(24.0, 12.0), "willingen")
    ab.add_textured_cyl(lr.pt(22.4, 12.0, ws_y - 1.5), lr.pt(22.4, 12.0, ws_y + 3.0), 0.08, 0.08, 8, M_DARK, M_DARK)
    ab.add_textured_cyl(lr.pt(25.6, 12.0, ws_y - 1.5), lr.pt(25.6, 12.0, ws_y + 3.0), 0.08, 0.08, 8, M_DARK, M_DARK)
    add_sign_plate(ab, lr.pt(24.0, 12.0, ws_y + 2.2), lr.ev, lr.ez, 3.6, 1.6, "will_sign", M_ATLAS, M_DARK)

    # --- 1D. UPLAND WHITE-AND-SLATE ALPINE CHALETS IN THE 2 SURGICAL MASKS ---
    cands = []
    for o in ALL_OBBS["willingen"]:
        if not in_any_mask(o["cx"], o["cz"], mlist, pad=4.0):
            continue
        if o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        vu, vv = lr.inv_uv(o["cx"], o["cz"])
        if abs(vu) < 154.0 + br and abs(vv) < 9.5 + br:
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:32]
    for o in cands:
        add_waldeck_house(ab, fr, o, rng, style="upland", max_floors=3, skirt=9.0)

    print(f"[BUILD] {stem}: 1:1 1917 Willinger Viadukt (294 m, 11 arches + Sparboegen) + {len(cands)} Upland chalets")
    return export_w59_glb(ab, mats, "WillingenViaduktCenter", stem, jpeg_q=76)


# =============================================================================
# 2. WALDECK-SACHSENHAUSEN — 1:1 13th-c. ST. NIKOLAUS & RATHAUS SACHSENHAUSEN
# =============================================================================
def build_sachsenhausen():
    stem = "waldeck_sachsenhausen_stadtturm"
    clear_scene()
    mats = make_w59_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "sachsenhausen")
    mlist = MULTI_MASKS[stem]
    rng = random.Random(5902)

    # --- HERO 1: 1:1 13th-c. Gothic St. Nikolaus Stadtkirche (06_wiki_sachsenhausen_kirche.jpg!) ---
    # Exact HVBG: Tower (-27594.0, 959.5, 8.3x8.5, h=38.7m), Nave (-27585..-27576, 959.5, h=21.6m), Choir (-27565, 959.5, h=21.3m)
    lr = LocalRot(fr, -27580.0, 959.5, -1.2)
    y_min, _, y_avg = lr.min_max_h(-20.0, 22.0, -11.0, 11.0)
    yb = max(y_avg, terrain_h(-27594.0, 959.5, "sachsenhausen") - 0.3)

    # 3-BAY CROSS-GABLED HALL NAVE (u = -10.0..+9.5, v = -9.6..+9.6, warm buff-red quarry sandstone!)
    lr.box(ab, -10.0, 9.5, -9.6, 9.6, y_min - 6.5, yb + 9.2, M_WSAND, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr, 9.75, 5.2, yb + 9.2, 8.2, M_RSLATE, M_WSAND, 0.45, uc=-0.25, vc=0.0)
    # 3 Distinctive Transverse Side-Aisle Cross Roofs (Querdaecher) along BOTH South & North flanks — 1:1 Wikimedia photo!
    lr_cross = LocalRot(fr, -27580.0, 959.5, 88.8)
    for uc_b in (-6.5, 0.0, 6.5):
        for sgn in (1.0, -1.0):
            # Transverse hipped slate roof bay over each aisle bay
            add_hipped_roof(ab, lr_cross, 2.5, 3.2, yb + 9.2, 4.6, M_RSLATE, 1.0, 0.30, uc=sgn * 7.2, vc=-uc_b)
    # Iconic Pointed Gothic South Portal with Circular Oculus directly above it (u=0.0, v=+9.6 — 1:1 photo!)
    lr.box(ab, -2.0, 2.0, 9.5, 10.05, yb, yb + 4.4, M_WSAND, M_WSAND, 2.5)
    add_recessed_window(ab, lr, "S", 0.0, yb + 0.1, yb + 3.6, 2.1, 9.85, M_WSAND, M_TIMBER, M_WSAND, 0.34, fast=False)
    oc = lr.pt(0.0, 9.72, yb + 6.2)
    ab.add_textured_cyl(oc - lr.ev * 0.14, oc + lr.ev * 0.18, 1.05, 1.05, 14, M_WSAND, M_GLASS, 2.0, smooth=True, cap_top=True)
    for wu in (-6.5, 6.5):
        add_recessed_window(ab, lr, "S", wu, yb + 2.4, yb + 7.4, 1.45, 9.6, M_WSAND, M_GLASS, M_WSAND, 0.28, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 2.4, yb + 7.4, 1.45, -9.6, M_WSAND, M_GLASS, M_WSAND, 0.28, fast=False)
    add_recessed_window(ab, lr, "N", 0.0, yb + 2.4, yb + 7.4, 1.45, -9.6, M_WSAND, M_GLASS, M_WSAND, 0.28, fast=False)

    # ELEVATED POLYGONAL GOTHIC CHOIR (u = +9.5..+20.5, v = -6.0..+6.0, taller hipped slate roof + stepped buttresses!)
    lr.box(ab, 9.5, 20.5, -6.0, 6.0, y_min - 6.5, yb + 11.4, M_WSAND, M_RSLATE, 3.8)
    add_hipped_roof(ab, lr, 5.5, 6.0, yb + 11.4, 9.6, M_RSLATE, 3.8, 0.50, uc=15.0, vc=0.0)
    ab.add_textured_cyl(lr.pt(16.6, 0.0, yb + 20.8), lr.pt(16.6, 0.0, yb + 23.4), 0.07, 0.04, 8, M_GOLD, M_GOLD)
    for bu in (11.2, 15.2, 19.2):
        for sgn in (-1.0, 1.0):
            lr.box(ab, bu - 0.52, bu + 0.52, sgn * 5.9, sgn * 6.95, y_min - 4.0, yb + 10.6, M_WSAND, M_WSAND, 3.0)
    for wu in (13.2, 17.2):
        add_recessed_window(ab, lr, "S", wu, yb + 2.4, yb + 9.8, 1.85, 6.0, M_WSAND, M_GLASS, M_WSAND, 0.30, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 2.4, yb + 9.8, 1.85, -6.0, M_WSAND, M_GLASS, M_WSAND, 0.30, fast=False)
    add_recessed_window(ab, lr, "E", 0.0, yb + 2.4, yb + 9.8, 1.95, 20.5, M_WSAND, M_GLASS, M_WSAND, 0.30, fast=False)

    # MASSIVE 38.7 m FORTIFIED WEST TOWER WITH 4 SLATE CORNER ECKTUERME & OCTAGONAL KNICKHELM SPIRE (1:1 photo!)
    tw_u = -14.2
    lr.box(ab, -18.5, -9.9, -4.3, 4.3, y_min - 6.5, yb + 21.8, M_WSAND, M_RSLATE, 3.8)
    for face, coord, nv in [("S", 4.3, lr.ev), ("N", -4.3, -lr.ev), ("W", -18.5, -lr.eu)]:
        pos_c = tw_u if face in ("S", "N") else 0.0
        add_recessed_window(ab, lr, face, pos_c - 0.8, yb + 16.5, yb + 19.6, 1.05, coord, M_WSAND, M_DARK, M_WSAND, 0.26, fast=True)
        add_recessed_window(ab, lr, face, pos_c + 0.8, yb + 16.5, yb + 19.6, 1.05, coord, M_WSAND, M_DARK, M_WSAND, 0.26, fast=True)
        add_sign_plate(ab, lr.pt(tw_u, 0.0, yb + 14.0) + nv * 4.36, nv, lr.ez, 2.2, 2.2, "clock_dark", M_ATLAS, M_DARK)
    # 4 Sharp Slate Corner Turrets (Ecktuerme) at tower roof corners (visible in 06_wiki_sachsenhausen_kirche.jpg!)
    for cu in (-17.6, -10.8):
        for cv in (-3.4, 3.4):
            ab.add_textured_cyl(lr.pt(cu, cv, yb + 21.6), lr.pt(cu, cv, yb + 25.4), 0.95, 0.05, 6, M_RSLATE, M_RSLATE, 2.2, smooth=False)
    # Soaring Steep Octagonal Knickhelm Spire (yb+21.8..39.2) + Golden Cross!
    ab.add_lathe(lr.pt(tw_u, 0.0, yb + 21.8), [(4.65, 0.0), (3.15, 3.2), (1.75, 9.8), (0.06, 17.4)], 8, M_RSLATE, 3.0, smooth=False, phase=math.pi / 8.0)
    ab.add_textured_cyl(lr.pt(tw_u, 0.0, yb + 39.0), lr.pt(tw_u, 0.0, yb + 41.8), 0.09, 0.05, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr.pt(tw_u, -0.7, yb + 40.9), lr.pt(tw_u, 0.7, yb + 40.9), 0.10, 0.12, M_GOLD)
    add_sign_plate(ab, lr.pt(-18.58, 0.0, yb + 6.2), -lr.eu, lr.ez, 4.8, 1.8, "nikolaus", M_ATLAS, M_DARK)

    # --- HERO 2: Historic Rathaus Sachsenhausen (-27538.7, 985.4, 28.0x13.4m, deg=125.2, h=16.1m) ---
    lr_rh = LocalRot(fr, -27538.7, 985.4, 35.2)
    ry_min, _, ry_avg = lr_rh.min_max_h(-14.0, 14.0, -6.7, 6.7)
    ryb = ry_avg
    lr_rh.box(ab, -13.8, 13.8, -6.6, 6.6, ry_min - 6.0, ryb + 3.4, M_WSAND, M_CONC, 3.8)
    lr_rh.box(ab, -14.0, 14.0, -6.8, 6.8, ryb + 3.35, ryb + 10.0, M_FW_CRIM, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr_rh, 14.0, 6.8, ryb + 10.0, 6.2, M_RSLATE, M_FW_CRIM, 0.50)
    # Clock Dachreiter on Rathaus ridge
    ab.add_lathe(lr_rh.pt(0.0, 0.0, ryb + 15.6), [(1.45, 0.0), (1.30, 2.8), (1.55, 3.2), (0.06, 6.4)], 8, M_RSLATE, 2.2, smooth=False)
    for fl in range(2):
        wy = ryb + 4.3 + fl * 3.0
        for ku in range(6):
            up = -10.5 + ku * 4.2
            add_recessed_window(ab, lr_rh, "S", up, wy, wy + 1.55, 1.30, 6.8, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
            add_recessed_window(ab, lr_rh, "N", up, wy, wy + 1.55, 1.30, -6.8, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
    add_sign_plate(ab, lr_rh.pt(0.0, 6.90, ryb + 3.4), lr_rh.ev, lr_rh.ez, 5.8, 1.7, "sachs_rathaus", M_ATLAS, M_DARK)

    # Surrounding Waldeck Altstadt
    cands = []
    for o in ALL_OBBS["sachsenhausen"]:
        if not in_any_mask(o["cx"], o["cz"], mlist, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-21.0 - br < cu < 23.0 + br) and (-12.5 - br < cv < 12.5 + br):
            continue
        ru, rv = lr_rh.inv_uv(o["cx"], o["cz"])
        if abs(ru) < 16.0 + br and abs(rv) < 9.0 + br:
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 6.8)[:46]
    for o in cands:
        add_waldeck_house(ab, fr, o, rng, style="waldeck", max_floors=3, skirt=7.0)

    print(f"[BUILD] {stem}: 1:1 St. Nikolaus (38.7 m) + Rathaus Sachsenhausen + {len(cands)} Waldeck Altstadt buildings")
    return export_w59_glb(ab, mats, "WaldeckSachsenhausenStadtturm", stem, jpeg_q=76)


# =============================================================================
# 3. EDERTAL-BERGHEIM — 1:1 1786 LATE-BAROQUE SCHLOSS BERGHEIM & MARTINSKIRCHE
# =============================================================================
def build_bergheim():
    stem = "edertal_schloss_bergheim_1786"
    clear_scene()
    mats = make_w59_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "bergheim")
    mlist = MULTI_MASKS[stem]
    rng = random.Random(5903)

    # --- HERO 1: 1:1 1786 Late-Baroque Schloss Bergheim (07_wiki_schloss_bergheim.jpg!) ---
    # Exact HVBG: Main wing (-18582.7, 9551.7, 15.7x25.7, deg=28.8) + Side wings (-18571.8, 9532.0) & (-18593.3, 9514.6)
    lr_sb = LocalRot(fr, -18582.0, 9542.0, -61.2)
    sy_min, _, sy_avg = lr_sb.min_max_h(-24.0, 24.0, -14.0, 14.0)
    yb = sy_avg

    # Main 1786 Butter-Yellow Corps de Logis (u=-21..+21, v=-7.5..+7.5, 2 grand floors + weathered clay hipped mansard roof!)
    lr_sb.box(ab, -21.0, 21.0, -7.5, 7.5, sy_min - 7.0, yb + 1.4, M_WSAND, M_CONC, 4.0)
    lr_sb.box(ab, -21.0, 21.0, -7.5, 7.5, yb + 1.35, yb + 9.6, M_BUTTER, M_RBROWN, 4.5)
    # Projecting central 3-bay triangular pedimented risalit (1:1 Wikimedia photo!)
    lr_sb.box(ab, -5.8, 5.8, -8.3, 8.3, yb + 1.35, yb + 9.8, M_BUTTER, M_RBROWN, 4.2)
    add_gabled_roof(ab, lr_sb, 5.8, 8.4, yb + 9.8, 3.2, M_RBROWN, M_BUTTER, 0.25)
    add_hipped_roof(ab, lr_sb, 21.0, 7.5, yb + 9.6, 5.2, M_RBROWN, 5.8, 0.55)
    # 11 symmetrical bays of crisp white multi-pane French windows with 3D DARK-GREEN LOUVERED SHUTTERS on BOTH floors!
    for fl in range(2):
        wy = yb + 2.2 + fl * 3.7
        for k in range(11):
            up = -18.0 + k * 3.6
            if fl == 0 and abs(up) < 1.5:
                continue  # Central entry portal
            vw = 8.3 if abs(up) < 5.5 else 7.5
            add_recessed_window(ab, lr_sb, "S", up, wy, wy + 2.25, 1.35,  vw, M_WHITE, M_GLASS, M_CONC, 0.20, fast=False, shutters_mat=M_SHUTTER)
            add_recessed_window(ab, lr_sb, "N", up, wy, wy + 2.25, 1.35, -vw, M_WHITE, M_GLASS, M_CONC, 0.20, fast=False, shutters_mat=M_SHUTTER)
        for vp in (-3.2, 3.2):
            add_recessed_window(ab, lr_sb, "E", vp, wy, wy + 2.25, 1.30,  21.0, M_WHITE, M_GLASS, M_CONC, 0.20, fast=True, shutters_mat=M_SHUTTER)
            add_recessed_window(ab, lr_sb, "W", vp, wy, wy + 2.25, 1.30, -21.0, M_WHITE, M_GLASS, M_CONC, 0.20, fast=True, shutters_mat=M_SHUTTER)
    # Central stone Baroque portal + SCHLOSS BERGHEIM 1786 plaques
    add_recessed_window(ab, lr_sb, "S", 0.0, yb + 0.3, yb + 3.6, 2.4, 8.3, M_WSAND, M_TIMBER, M_WSAND, 0.34, fast=False)
    add_recessed_window(ab, lr_sb, "N", 0.0, yb + 0.3, yb + 3.6, 2.4, -8.3, M_WSAND, M_TIMBER, M_WSAND, 0.34, fast=False)
    add_sign_plate(ab, lr_sb.pt(0.0,  8.42, yb + 10.6),  lr_sb.ev, lr_sb.ez, 7.2, 1.8, "bergheim", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_sb.pt(0.0, -8.42, yb + 10.6), -lr_sb.ev, lr_sb.ez, 7.2, 1.8, "bergheim", M_ATLAS, M_DARK)
    # Two symmetrical Courtyard Cavalieri Wings extending north-west (forming the classic Dreifluegelanlage!)
    for su in (-16.0, 16.0):
        lr_sb.box(ab, su - 5.2, su + 5.2, -23.0, -7.5, sy_min - 7.0, yb + 8.0, M_BUTTER, M_RBROWN, 4.2)
        add_hipped_roof(ab, lr_sb, 5.2, 7.75, yb + 8.0, 3.8, M_RBROWN, 2.2, 0.45, uc=su, vc=-15.25)
        for fl in range(2):
            wy = yb + 2.0 + fl * 3.3
            for vp in (-19.5, -15.2, -11.0):
                add_recessed_window(ab, lr_sb, "E", vp, wy, wy + 1.85, 1.25, su + 5.2, M_WHITE, M_GLASS, M_CONC, 0.18, fast=True, shutters_mat=M_SHUTTER)
                add_recessed_window(ab, lr_sb, "W", vp, wy, wy + 1.85, 1.25, su - 5.2, M_WHITE, M_GLASS, M_CONC, 0.18, fast=True, shutters_mat=M_SHUTTER)

    # --- HERO 2: Ev. Martinskirche Bergheim (-18448.0, 9479.9, 26.1m tower + nave -18460.8, 9480.6) ---
    lr_mk = LocalRot(fr, -18456.0, 9480.2, 5.5)
    ky_min, _, ky_avg = lr_mk.min_max_h(-14.0, 14.0, -8.0, 8.0)
    kyb = max(ky_avg, terrain_h(-18448.0, 9479.9, "bergheim") - 0.3)
    lr_mk.box(ab, -12.5, 4.5, -5.6, 5.6, ky_min - 7.0, kyb + 8.6, M_WSAND, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr_mk, 8.5, 5.6, kyb + 8.6, 6.5, M_RSLATE, M_WSAND, 0.48, uc=-4.0, vc=0.0)
    for wu in (-9.2, -4.5, 0.2):
        add_recessed_window(ab, lr_mk, "S", wu, kyb + 2.4, kyb + 6.8, 1.45, 5.6, M_WHITE, M_GLASS, M_WSAND, 0.26, fast=False)
        add_recessed_window(ab, lr_mk, "N", wu, kyb + 2.4, kyb + 6.8, 1.45, -5.6, M_WHITE, M_GLASS, M_WSAND, 0.26, fast=False)
    # 26.1 m Choir Tower
    lr_mk.box(ab, 4.5, 12.0, -4.2, 4.2, ky_min - 7.0, kyb + 16.5, M_WSAND, M_RSLATE, 3.8)
    for nv in (lr_mk.ev, -lr_mk.ev, lr_mk.eu):
        add_sign_plate(ab, lr_mk.pt(8.25, 0.0, kyb + 13.8) + nv * 4.26, nv, lr_mk.ez, 2.0, 2.0, "clock_dark", M_ATLAS, M_DARK)
    ab.add_lathe(lr_mk.pt(8.25, 0.0, kyb + 16.5), [(4.4, 0.0), (2.8, 3.2), (1.3, 7.2), (0.06, 10.6)], 8, M_RSLATE, 2.8, smooth=False, phase=math.pi / 8.0)
    ab.add_textured_cyl(lr_mk.pt(8.25, 0.0, kyb + 26.9), lr_mk.pt(8.25, 0.0, kyb + 29.2), 0.08, 0.04, 8, M_GOLD, M_GOLD)

    # Surrounding Eder-valley Bergheim village
    cands = []
    for o in ALL_OBBS["bergheim"]:
        if not in_any_mask(o["cx"], o["cz"], mlist, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        su, sv = lr_sb.inv_uv(o["cx"], o["cz"])
        if (-24.5 - br < su < 24.5 + br) and (-25.5 - br < sv < 11.5 + br):
            continue
        ku, kv = lr_mk.inv_uv(o["cx"], o["cz"])
        if (-14.5 - br < ku < 14.5 + br) and (-8.0 - br < kv < 8.0 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:44]
    for o in cands:
        add_waldeck_house(ab, fr, o, rng, style="waldeck", max_floors=3, skirt=7.5)

    print(f"[BUILD] {stem}: 1:1 1786 Schloss Bergheim + Ev. Martinskirche + {len(cands)} village buildings")
    return export_w59_glb(ab, mats, "EdertalSchlossBergheim1786", stem, jpeg_q=76)


# =============================================================================
# 4. BAD AROLSEN-LANDAU — 1290 STADTKIRCHE, 1555 WASSERKUNST & 1300 SCHLOSS LANDAU
# =============================================================================
def build_landau():
    stem = "bad_arolsen_landau_altstadt"
    clear_scene()
    mats = make_w59_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "landau")
    mlist = MULTI_MASKS[stem]
    rng = random.Random(5904)

    # --- HERO 1: 1290 Gothic Ev. Stadtkirche Landau (38.7 m summit tower at -22296.6, -9794.2!) ---
    lr_lk = LocalRot(fr, -22284.0, -9797.5, -12.6)
    ky_min, _, ky_avg = lr_lk.min_max_h(-18.0, 22.0, -9.0, 9.0)
    kyb = max(ky_avg, terrain_h(-22296.6, -9794.2, "landau") - 0.3)
    # Buttressed Gothic stone hall nave (u=-8..+14, v=-6.8..+6.8) + polygonal choir (+14..+21)
    lr_lk.box(ab, -8.0, 14.0, -6.8, 6.8, ky_min - 9.0, kyb + 10.6, M_LSTONE, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr_lk, 11.0, 6.8, kyb + 10.6, 8.4, M_RSLATE, M_LSTONE, 0.50, uc=3.0, vc=0.0)
    lr_lk.box(ab, 14.0, 21.0, -4.8, 4.8, ky_min - 9.0, kyb + 10.2, M_LSTONE, M_RSLATE, 3.8)
    add_hipped_roof(ab, lr_lk, 3.5, 4.8, kyb + 10.2, 7.0, M_RSLATE, 2.2, 0.45, uc=17.5, vc=0.0)
    for bu in (-4.0, 2.0, 8.0, 13.5):
        for sgn in (-1.0, 1.0):
            lr_lk.box(ab, bu - 0.50, bu + 0.50, sgn * 6.7, sgn * 7.7, ky_min - 6.0, kyb + 9.8, M_WSAND, M_WSAND, 3.0)
    for wu in (-1.0, 5.0, 10.8):
        add_recessed_window(ab, lr_lk, "S", wu, kyb + 2.6, kyb + 8.6, 1.65, 6.8, M_WSAND, M_GLASS, M_WSAND, 0.28, fast=False)
        add_recessed_window(ab, lr_lk, "N", wu, kyb + 2.6, kyb + 8.6, 1.65, -6.8, M_WSAND, M_GLASS, M_WSAND, 0.28, fast=False)
    # Massive 38.7 m West Tower (u=-16.8..-8.0, v=-4.6..+4.6) + Octagonal Slate Lantern Cupola & Spire!
    tw_u = -12.4
    lr_lk.box(ab, -16.8, -8.0, -4.6, 4.6, ky_min - 9.0, kyb + 22.8, M_LSTONE, M_RSLATE, 3.8)
    add_recessed_window(ab, lr_lk, "W", 0.0, kyb + 0.2, kyb + 3.8, 2.3, -16.8, M_WSAND, M_TIMBER, M_WSAND, 0.34, fast=False)
    add_sign_plate(ab, lr_lk.pt(-16.88, 0.0, kyb + 6.0), -lr_lk.eu, lr_lk.ez, 5.2, 1.85, "landau_kirche", M_ATLAS, M_DARK)
    for face, coord, nv in [("S", 4.6, lr_lk.ev), ("N", -4.6, -lr_lk.ev), ("W", -16.8, -lr_lk.eu)]:
        pos_c = tw_u if face in ("S", "N") else 0.0
        add_recessed_window(ab, lr_lk, face, pos_c, kyb + 17.5, kyb + 20.8, 1.65, coord, M_WSAND, M_DARK, M_WSAND, 0.28, fast=True)
        add_sign_plate(ab, lr_lk.pt(tw_u, 0.0, kyb + 14.5) + nv * 4.66, nv, lr_lk.ez, 2.2, 2.2, "clock_dark", M_ATLAS, M_DARK)
    ab.add_lathe(lr_lk.pt(tw_u, 0.0, kyb + 22.8), [(4.9, 0.0), (3.4, 3.6), (3.1, 7.6), (3.3, 8.2), (2.4, 10.6), (0.06, 16.4)], 8, M_RSLATE, 3.0, smooth=False, phase=math.pi / 8.0)
    ab.add_textured_cyl(lr_lk.pt(tw_u, 0.0, kyb + 39.0), lr_lk.pt(tw_u, 0.0, kyb + 41.6), 0.09, 0.05, 8, M_GOLD, M_GOLD)

    # --- HERO 2: 1555 Historic Wasserkunst Medieval Water Tower (-22341.2, -9724.2, h=26.2m!) ---
    lr_wk = LocalRot(fr, -22341.2, -9724.2, -12.4)
    wy_min, _, wy_avg = lr_wk.min_max_h(-6.0, 6.0, -6.0, 6.0)
    wyb = wy_avg
    lr_wk.box(ab, -5.0, 5.0, -5.0, 5.0, wy_min - 9.0, wyb + 17.8, M_LSTONE, M_RSLATE, 3.8)
    for face, coord in [("S", 5.0), ("N", -5.0), ("E", 5.0), ("W", -5.0)]:
        add_recessed_window(ab, lr_wk, face, 0.0, wyb + 12.2, wyb + 15.2, 1.4, coord, M_WSAND, M_GLASS, M_WSAND, 0.26, fast=True)
    ab.add_lathe(lr_wk.pt(0.0, 0.0, wyb + 17.8), [(5.3, 0.0), (3.2, 3.2), (1.4, 6.4), (0.06, 8.8)], 8, M_RSLATE, 2.8, smooth=False, phase=math.pi / 8.0)

    # --- HERO 3: 1300 Schloss Landau Cliffside Palace (-22393.2, -10114.9, matching 04_sat_landau_z18.png!) ---
    lr_sl = LocalRot(fr, -22393.0, -10114.5, 6.4)
    sy_min, _, sy_avg = lr_sl.min_max_h(-16.0, 16.0, -10.0, 10.0)
    syb = sy_avg
    # Massive cliff foundation retaining terrace (-14 m into steep forest slope!)
    lr_sl.box(ab, -16.5, 16.5, -8.5, 8.5, sy_min - 14.0, syb + 2.8, M_LSTONE, M_CONC, 4.0)
    lr_sl.box(ab, -15.5, 15.5, -7.2, 7.2, syb + 2.75, syb + 11.4, M_CREAM, M_RSLATE, 4.2)
    # Steep dark-slate mansard hipped roof + 5 crisp white dormers on both long slopes (matching 04_sat_landau_z18.png!)
    add_hipped_roof(ab, lr_sl, 15.5, 7.2, syb + 11.4, 7.6, M_RSLATE, 5.2, 0.55)
    for du in (-10.0, -5.0, 0.0, 5.0, 10.0):
        for sgn, face in [(1.0, "S"), (-1.0, "N")]:
            vc_d = sgn * 5.9
            lr_sl.box(ab, du - 0.85, du + 0.85, vc_d - 0.85, vc_d + 0.85, syb + 11.4, syb + 13.4, M_WHITE, M_RSLATE, 2.5)
            add_gabled_roof(ab, lr_sl, 0.9, 0.9, syb + 13.4, 0.9, M_RSLATE, M_WHITE, 0.14, uc=du, vc=vc_d)
            add_recessed_window(ab, lr_sl, face, du, syb + 11.7, syb + 13.1, 0.95, vc_d + sgn * 0.85, M_WHITE, M_GLASS, M_DARK, 0.14, fast=True)
    for fl in range(2):
        wy = syb + 3.6 + fl * 3.5
        for ku in range(7):
            up = -12.0 + ku * 4.0
            add_recessed_window(ab, lr_sl, "S", up, wy, wy + 2.0, 1.30,  7.2, M_WHITE, M_GLASS, M_WSAND, 0.20, fast=True)
            add_recessed_window(ab, lr_sl, "N", up, wy, wy + 2.0, 1.30, -7.2, M_WHITE, M_GLASS, M_WSAND, 0.20, fast=True)
    add_sign_plate(ab, lr_sl.pt(0.0, 7.30, syb + 10.5), lr_sl.ev, lr_sl.ez, 7.6, 1.85, "landau_schloss", M_ATLAS, M_DARK)

    # Surrounding Hilltop Waldeck Fachwerk town across BOTH surgical masks
    cands = []
    for o in ALL_OBBS["landau"]:
        if not in_any_mask(o["cx"], o["cz"], mlist, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        ku, kv = lr_lk.inv_uv(o["cx"], o["cz"])
        if (-19.0 - br < ku < 23.0 + br) and (-9.5 - br < kv < 9.5 + br):
            continue
        wu, wv = lr_wk.inv_uv(o["cx"], o["cz"])
        if abs(wu) < 7.5 + br and abs(wv) < 7.5 + br:
            continue
        su, sv = lr_sl.inv_uv(o["cx"], o["cz"])
        if abs(su) < 18.5 + br and abs(sv) < 11.0 + br:
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 6.8)[:42]
    for o in cands:
        add_waldeck_house(ab, fr, o, rng, style="waldeck", max_floors=3, skirt=9.5)

    print(f"[BUILD] {stem}: 1290 Stadtkirche (38.7m) + 1555 Wasserkunst + 1300 Schloss Landau + {len(cands)} hilltop buildings")
    return export_w59_glb(ab, mats, "BadArolsenLandauAltstadt", stem, jpeg_q=76)


if __name__ == "__main__":
    print("=== BUILDING WAVE 59 SHOWSTOPPER LANDMARKS ===")
    r1 = build_willingen_viadukt()
    r2 = build_sachsenhausen()
    r3 = build_bergheim()
    r4 = build_landau()
    print("=== WAVE 59 BUILD SUMMARY ===")
    for nm, (tr, kb) in [
        ("willingen_viadukt_center",        r1),
        ("waldeck_sachsenhausen_stadtturm", r2),
        ("edertal_schloss_bergheim_1786",   r3),
        ("bad_arolsen_landau_altstadt",     r4),
    ]:
        print(f"  {nm:38s}: {tr:6d} tris | {kb:7.1f} KB ({kb/1024:.2f} MB)")
