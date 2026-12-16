#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 65 Hero Architectural Builder -- Schloss Blumenstein, Frau-Holle-Land Berkatal, Knuell Schwarzenborn & Schloss Mansbach:
  1. wildeck_richelsdorf_schloss_blumenstein.glb
       - Hilltop 1727 Ruine Jagdschloss Blumenstein / Burg Wildeck (354 m summit: iconic Baroque sandstone Torbogen archway,
         romantic stone ruin walls, courtyard well, deep -12 m hillside skirts, clearStruct over stock OSM walls!)
       - Valley Forstamt / Talschloss Blumenstein (1880 palace on 1770 Baroque basement & Freitreppe) + 22 m 1790 Park Obelisk!
  2. berkatal_frankershausen_frau_holle.glb
       - 1:1 Ev. Kirche Frankershausen (1827/28 J. F. Matthei Neoclassical Querkirche with 4-column banded sandstone Doric portico,
         crimson doors, 'Zur Ehre Gottes erbauet Anno 1827' lintel, + Romanesque/Gothic East Chorturm with octagonal slate bell dome!)
       - Frau-Holle-Land Berkatal heritage board + 45 Werra-Meissner Fachwerk houses!
  3. schwarzenborn_knuell_480m.glb
       - 1:1 1305 Ev. Stadtkirche Schwarzenborn (high buttressed Gothic choir, inset nave, 1673 flat-hipped & octagonal slate belfry!)
       - Historic Rathaus Schwarzenborn (Marktplatz 1, stone-base Fachwerk + ridge clock turret) + 46 Knuell highland houses!
  4. hohenroda_mansbach_schloss.glb
       - 1:1 Geyso-Schloss Mansbach (vibrant golden-yellow Baroque manor with red-sandstone surrounds + Baroque curved arched Schlosstor!)
       - 1:1 1577 Oberhof Schloss Mansbach (cream plaster Renaissance manor, arched carriage portal & octagonal stair turret)
       - 1:1 Ev. Kirche Mansbach (quarry-stone nave, fortified round bastion tower, 35 m crimson-accented dark-slate Welsche Haube tower!)
       - + 44 Rhoen-foreland Fachwerk houses!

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

from wave65_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_CREAM, M_GOLD_PL, M_WHITE, M_OCHRE, M_QUARRY, M_REDSAND,
    M_FW_DARK, M_FW_RED, M_RSLATE, M_RCLAY, M_RBROWN,
    M_GLASS, M_DARK, M_TIMBER, M_CRIMSON, M_COPPER, M_GOLD, M_CONC, M_ATLAS,
    clear_scene, make_w65_materials, ArchBuilder, LocalFrame, LocalRot,
    terrain_h, add_recessed_window, add_sign_plate, add_gabled_roof, add_hipped_roof,
    add_village_house, export_w65_glb,
)

with open(OBBS_JSON, "r") as _of:
    ALL_OBBS = json.load(_of)


def dedup_obbs(obbs, min_dist=6.2):
    out = []
    for o in sorted(obbs, key=lambda x: -x["area"]):
        if all(math.hypot(o["cx"] - p["cx"], o["cz"] - p["cz"]) >= min_dist for p in out):
            out.append(o)
    return out


def in_any_mask(cx, cz, masks, pad=4.0):
    if isinstance(masks, dict):
        masks = [masks]
    return any(m["minX"] + pad <= cx <= m["maxX"] - pad and m["minZ"] + pad <= cz <= m["maxZ"] - pad for m in masks)


def add_stone_arch_portal(ab, lr, uc, vc, y0, arch_w, pier_h, arch_r, depth, m_stone, m_trim, m_plaster=None, balls=True):
    """Sculpts a crisp 3D vaulted stone archway (Torbogen / Baroque Schlosstor) with voussoir ring & pediment."""
    hw = arch_w * 0.5
    pw = 1.15
    hd = depth * 0.5
    # Left & right piers + impost capitals
    lr.box(ab, uc - hw - pw, uc - hw, vc - hd, vc + hd, y0 - 2.0, y0 + pier_h, m_stone, m_trim, 2.8)
    lr.box(ab, uc + hw, uc + hw + pw, vc - hd, vc + hd, y0 - 2.0, y0 + pier_h, m_stone, m_trim, 2.8)
    lr.box(ab, uc - hw - pw - 0.14, uc - hw + 0.10, vc - hd - 0.12, vc + hd + 0.12, y0 + pier_h - 0.25, y0 + pier_h + 0.18, m_trim, m_trim, 2.0)
    lr.box(ab, uc + hw - 0.10, uc + hw + pw + 0.14, vc - hd - 0.12, vc + hd + 0.12, y0 + pier_h - 0.25, y0 + pier_h + 0.18, m_trim, m_trim, 2.0)
    # Segmented semicircular stone arch ring + spandrel masonry above piers
    cy = y0 + pier_h
    segs = 10
    r_in = hw
    r_out = hw + 0.65
    top_y = cy + arch_r + 1.15
    sp_mat = m_plaster if m_plaster is not None else m_stone
    for i in range(segs):
        a0 = math.pi * i / segs
        a1 = math.pi * (i + 1) / segs
        u0_in, z0_in = uc - r_in * math.cos(a0), cy + arch_r * math.sin(a0)
        u1_in, z1_in = uc - r_in * math.cos(a1), cy + arch_r * math.sin(a1)
        u0_ou, z0_ou = uc - r_out * math.cos(a0), cy + (arch_r + 0.55) * math.sin(a0)
        u1_ou, z1_ou = uc - r_out * math.cos(a1), cy + (arch_r + 0.55) * math.sin(a1)
        # Front & back voussoirs
        ab.add_quad(lr.pt(u0_in, vc + hd + 0.04, z0_in), lr.pt(u1_in, vc + hd + 0.04, z1_in),
                    lr.pt(u1_ou, vc + hd + 0.04, z1_ou), lr.pt(u0_ou, vc + hd + 0.04, z0_ou),
                    [(0, 0), (0.6, 0), (0.6, 0.5), (0, 0.5)], m_trim)
        ab.add_quad(lr.pt(u1_in, vc - hd - 0.04, z1_in), lr.pt(u0_in, vc - hd - 0.04, z0_in),
                    lr.pt(u0_ou, vc - hd - 0.04, z0_ou), lr.pt(u1_ou, vc - hd - 0.04, z1_ou),
                    [(0, 0), (0.6, 0), (0.6, 0.5), (0, 0.5)], m_trim)
        # Underside soffit
        ab.add_quad(lr.pt(u0_in, vc - hd, z0_in), lr.pt(u1_in, vc - hd, z1_in),
                    lr.pt(u1_in, vc + hd, z1_in), lr.pt(u0_in, vc + hd, z0_in),
                    [(0, 0), (0.6, 0), (0.6, 0.5), (0, 0.5)], m_stone)
        # Spandrel wall fill up to horizontal crown cornice
        ab.add_quad(lr.pt(u0_ou, vc + hd, z0_ou), lr.pt(u1_ou, vc + hd, z1_ou),
                    lr.pt(u1_ou, vc + hd, top_y), lr.pt(u0_ou, vc + hd, top_y),
                    [(0, 0), (0.5, 0), (0.5, 0.5), (0, 0.5)], sp_mat)
        ab.add_quad(lr.pt(u1_ou, vc - hd, z1_ou), lr.pt(u0_ou, vc - hd, z0_ou),
                    lr.pt(u0_ou, vc - hd, top_y), lr.pt(u1_ou, vc - hd, top_y),
                    [(0, 0), (0.5, 0), (0.5, 0.5), (0, 0.5)], sp_mat)
    # Outer spandrel cheek blocks & crowned cornice + keystone + Baroque ball finials
    lr.box(ab, uc - hw - pw, uc - r_out + 0.05, vc - hd, vc + hd, y0 + pier_h, top_y, sp_mat, m_trim, 2.8)
    lr.box(ab, uc + r_out - 0.05, uc + hw + pw, vc - hd, vc + hd, y0 + pier_h, top_y, sp_mat, m_trim, 2.8)
    lr.box(ab, uc - hw - pw - 0.25, uc + hw + pw + 0.25, vc - hd - 0.20, vc + hd + 0.20, top_y, top_y + 0.38, m_trim, m_trim, 2.5)
    # Keystone escutcheon
    lr.box(ab, uc - 0.36, uc + 0.36, vc - hd - 0.14, vc + hd + 0.14, cy + arch_r - 0.15, cy + arch_r + 0.78, m_trim, m_trim, 1.8)
    if balls:
        for bu in (uc - hw * 0.78, uc + hw * 0.78):
            ab.add_lathe(lr.pt(bu, vc, top_y + 0.38),
                         [(0.28, 0.0), (0.14, 0.14), (0.34, 0.42), (0.30, 0.68), (0.04, 0.84)], 10, m_trim, 1.2, smooth=True)


# =============================================================================
# 1. WILDECK-RICHELSDORF -- 1727 JAGDSCHLOSS BLUMENSTEIN & VALLEY TALSCHLOSS
# =============================================================================
def build_blumenstein():
    stem = "wildeck_richelsdorf_schloss_blumenstein"
    clear_scene()
    mats = make_w65_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "richelsdorf")
    mk = MASKS[stem]
    rng = random.Random(6501)

    # --- HERO A: Hilltop 1727 Ruine Jagdschloss Blumenstein / Burg Wildeck (39394.4, 32563.7, gy=354.5 m!) ---
    lr = LocalRot(fr, 39394.4, 32563.7, -38.0)
    y_min, y_max, y_avg = lr.min_max_h(-24.0, 24.0, -24.0, 24.0)
    yb = max(y_max - 0.15, terrain_h(39394.4, 32563.7, "richelsdorf") + 0.35)

    # Fortified hilltop quarry-stone terrace bastions dipping -12 m into the forested mountain spur
    lr.box(ab, -22.0, 22.0, -19.0, 19.0, y_min - 12.0, yb + 0.85, M_QUARRY, M_CONC, 4.2)
    # Courtyard perimeter low stone ruin walls (1:1 from 05c_wiki_blumenstein_ruine.jpg!)
    lr.box(ab, -21.5, -20.1, -18.5, 18.5, yb + 0.7, yb + 3.2, M_QUARRY, M_QUARRY, 3.2)
    lr.box(ab,  20.1,  21.5, -18.5, 18.5, yb + 0.7, yb + 3.8, M_QUARRY, M_QUARRY, 3.2)
    lr.box(ab, -21.5,  21.5, -18.5, -17.1, yb + 0.7, yb + 4.4, M_QUARRY, M_QUARRY, 3.2)
    # Romantic taller ruined Palace Wing on the North-East bastion (1727 Baroque sandstone window openings!)
    lr.box(ab, -16.5, 14.5, -17.5, -15.9, yb + 0.7, yb + 11.2, M_QUARRY, M_QUARRY, 3.4)
    lr.box(ab, -16.5, -14.8, -17.5, -5.0, yb + 0.7, yb + 9.4, M_QUARRY, M_QUARRY, 3.4)
    lr.box(ab,  12.8,  14.5, -17.5, -4.2, yb + 0.7, yb + 8.6, M_QUARRY, M_QUARRY, 3.4)
    # Stepped romantic ruin crest blocks & Baroque sandstone quoins/window frames on the ruin wall
    for wu in (-11.0, -5.5, 0.0, 5.5, 10.2):
        add_recessed_window(ab, lr, "S", wu, yb + 2.4, yb + 5.4, 1.55, -15.9, M_REDSAND, M_DARK, M_REDSAND, 0.28, fast=True)
        add_recessed_window(ab, lr, "S", wu, yb + 6.4, yb + 9.2, 1.55, -15.9, M_REDSAND, M_DARK, M_REDSAND, 0.28, fast=True)
    # Ruined corner stair-turret drum on NE corner (visible landmark from afar!)
    ab.add_textured_cyl(lr.pt(14.0, -16.8, y_min - 10.0), lr.pt(14.0, -16.8, yb + 15.8), 3.4, 3.2, 12, M_QUARRY, M_REDSAND)
    ab.add_textured_cyl(lr.pt(14.0, -16.8, yb + 15.6), lr.pt(14.0, -16.8, yb + 16.4), 3.55, 3.55, 12, M_REDSAND, M_REDSAND)

    # ICONIC 1727 WILDECK EMBLEM: Monumental Vaulted Baroque Sandstone Entrance Archway (Torbogen) on South Curtain!
    lr.box(ab, -21.5, -3.28, 16.8, 18.4, yb + 0.7, yb + 4.8, M_QUARRY, M_QUARRY, 3.2)
    lr.box(ab,   3.28, 21.5, 16.8, 18.4, yb + 0.7, yb + 4.8, M_QUARRY, M_QUARRY, 3.2)
    add_stone_arch_portal(ab, lr, 0.0, 17.6, yb + 0.7, arch_w=4.4, pier_h=4.6, arch_r=2.3, depth=1.8,
                          m_stone=M_QUARRY, m_trim=M_REDSAND, m_plaster=M_QUARRY, balls=True)
    # Stone courtyard wellhead + split-rail cellar pit guard fence (from 05c_wiki_blumenstein_ruine.jpg!)
    ab.add_textured_cyl(lr.pt(-2.5, 2.5, yb + 0.7), lr.pt(-2.5, 2.5, yb + 1.9), 1.05, 1.05, 10, M_QUARRY, M_CONC)
    ab.add_textured_cyl(lr.pt(-2.5, 2.5, yb + 1.8), lr.pt(-2.5, 2.5, yb + 2.05), 1.15, 1.15, 10, M_REDSAND, M_REDSAND)
    # Heritage plaque beside the Torbogen
    add_sign_plate(ab, lr.pt(9.2, 18.55, yb + 3.0), lr.ev, lr.ez, 5.4, 1.85, "blumenstein", M_ATLAS, M_DARK)

    # --- HERO B: Valley Forstamt / Talschloss Blumenstein (39180.7, 32337.2 & 39193.6, 32348.3, gy=288 m!) ---
    lr_ts = LocalRot(fr, 39185.0, 32341.0, 40.4)
    ty_min, _, ty_avg = lr_ts.min_max_h(-18.0, 18.0, -14.0, 14.0)
    tyb = ty_avg
    # Surviving 1770 Baroque rusticated sandstone basement + monumental double-flight stone Freitreppe stairway!
    lr_ts.box(ab, -15.0, 15.0, -7.8, 7.8, ty_min - 8.5, tyb + 2.8, M_REDSAND, M_CONC, 3.6)
    lr_ts.box(ab, -5.2, 5.2, 7.8, 10.6, ty_min - 6.0, tyb + 2.6, M_REDSAND, M_CONC, 3.0)
    for st in range(5):
        lr_ts.box(ab, -5.0 + st * 0.15, 5.0 - st * 0.15, 10.6, 12.6 - st * 0.38, tyb + st * 0.48, tyb + (st + 1) * 0.48, M_CONC, M_CONC, 2.5)
    # Main 1880 Baroque-Revival Forstamt Schloss Wing (warm cream plaster, red-sandstone quoins, mansard slate roof + ridge turret!)
    lr_ts.box(ab, -15.0, 15.0, -7.8, 7.8, tyb + 2.75, tyb + 10.6, M_CREAM, M_RSLATE, 4.0)
    for cu in (-15.06, 15.06):
        for cv in (-7.86, 7.86):
            lr_ts.box(ab, cu - 0.35, cu + 0.35, cv - 0.35, cv + 0.35, tyb + 2.75, tyb + 10.6, M_REDSAND, M_REDSAND, 2.5)
    add_hipped_roof(ab, lr_ts, 15.0, 7.8, tyb + 10.6, 6.2, M_RSLATE, 4.2, 0.50)
    # Central projecting Baroque pedimented entrance pavilion (Risalit)
    lr_ts.box(ab, -4.6, 4.6, 7.6, 8.6, tyb + 2.75, tyb + 11.4, M_OCHRE, M_RSLATE, 3.5)
    ab.add_tri(lr_ts.pt(-4.8, 8.65, tyb + 11.4), lr_ts.pt(4.8, 8.65, tyb + 11.4), lr_ts.pt(0.0, 8.65, tyb + 14.2),
               [(0, 0), (2.4, 0), (1.2, 1.0)], M_REDSAND)
    for fl in range(2):
        wy = tyb + 3.6 + fl * 3.2
        for ku in (-12.0, -8.5, -2.2, 2.2, 8.5, 12.0):
            cw = 8.6 if abs(ku) < 4.0 else 7.8
            add_recessed_window(ab, lr_ts, "S", ku, wy, wy + 1.9, 1.35, cw, M_REDSAND, M_GLASS, M_REDSAND, 0.22, fast=False)
            add_recessed_window(ab, lr_ts, "N", ku, wy, wy + 1.9, 1.35, -7.8, M_REDSAND, M_GLASS, M_REDSAND, 0.22, fast=True)
    # Octagonal Baroque roof lantern cupola on Forstamt Schloss!
    ab.add_lathe(lr_ts.pt(0.0, 0.0, tyb + 16.5),
                 [(1.4, 0.0), (1.35, 2.2), (1.55, 2.4), (1.25, 3.6), (0.6, 4.8), (0.05, 5.8)], 8, M_RSLATE, 2.2, smooth=True)
    ab.add_textured_cyl(lr_ts.pt(0, 0, tyb + 22.1), lr_ts.pt(0, 0, tyb + 23.6), 0.06, 0.03, 8, M_GOLD, M_GOLD)

    # FAMOUS 22-METER 1790 SANDSTONE PARK OBELISK ("Blumensteiner Obelisk") on the valley park terrace!
    ob_x, ob_z = 39154.0, 32368.0
    oy = terrain_h(ob_x, ob_z, "richelsdorf")
    lr_ob = LocalRot(fr, ob_x, ob_z, 40.4)
    lr_ob.box(ab, -2.6, 2.6, -2.6, 2.6, oy - 4.0, oy + 1.2, M_QUARRY, M_REDSAND, 2.8)
    lr_ob.box(ab, -1.8, 1.8, -1.8, 1.8, oy + 1.2, oy + 4.4, M_REDSAND, M_REDSAND, 2.4)
    ab.add_lathe(lr_ob.pt(0.0, 0.0, oy + 4.4),
                 [(1.55, 0.0), (1.15, 7.5), (0.78, 15.0), (0.04, 17.6)], 4, M_QUARRY, 3.5, smooth=False, phase=math.pi / 4.0)
    ab.add_lathe(lr_ob.pt(0.0, 0.0, oy + 21.8), [(0.05, 0.0), (0.28, 0.25), (0.26, 0.50), (0.04, 0.72)], 10, M_GOLD, 1.0, smooth=True)

    # Any additional valley estate buildings inside Mask 2
    cands = []
    for o in ALL_OBBS["richelsdorf"]:
        if not in_any_mask(o["cx"], o["cz"], mk, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if abs(cu) < 25.0 + br and abs(cv) < 22.0 + br:
            continue
        tu, tv = lr_ts.inv_uv(o["cx"], o["cz"])
        if abs(tu) < 18.0 + br and abs(tv) < 13.0 + br:
            continue
        if math.hypot(o["cx"] - ob_x, o["cz"] - ob_z) < 7.0 + br:
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 6.8)[:16]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="fachwerk", max_floors=2, skirt=8.0)

    print(f"[BUILD] {stem}: 1727 Ruine Jagdschloss Blumenstein + Forstamt Talschloss + 22m 1790 Obelisk + {len(cands)} estate bldgs")
    return export_w65_glb(ab, mats, "WildeckSchlossBlumenstein", stem, jpeg_q=76)


# =============================================================================
# 2. BERKATAL-FRANKERSHAUSEN -- 1:1 1827 NEOCLASSICAL QUERKIRCHE & CHORTURM
# =============================================================================
def build_frankershausen():
    stem = "berkatal_frankershausen_frau_holle"
    clear_scene()
    mats = make_w65_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "frankershausen")
    mk = MASKS[stem]
    rng = random.Random(6502)

    # Exact HVBG: Transverse Nave (36379.4, 1344.1, 13.0 E-W x 20.3 N-S, deg=87.4 so u runs N-S, v runs W->E? Check!)
    # Use deg=-2.6 so +u = EAST (+X), +v = SOUTH (+Z): Nave E-W=13.0 (u=-6.5..+6.5), N-S=20.3 (v=-10.2..+10.2)!
    # East Choir Tower at (36388.9, 1342.6) -> dx=+9.5 (+u), dz=-1.5 -> u=+6.5..+13.1, v=-4.2..+4.2!
    lr = LocalRot(fr, 36379.4, 1344.1, -2.6)
    y_min, _, y_avg = lr.min_max_h(-10.0, 14.0, -11.0, 11.0)
    yb = max(y_avg, terrain_h(36379.4, 1344.1, "frankershausen") - 0.25)

    # 1827/28 J. F. Matthei Ashlar Quarry-Stone Neoclassical Querkirche Hall + Belt Course + Hipped Brown-Clay Roof!
    lr.box(ab, -6.6, 6.6, -10.2, 10.2, y_min - 7.5, yb + 9.4, M_QUARRY, M_RBROWN, 3.8)
    # Horizontal dressed-sandstone belt course & eaves cornice (visible in 06_wiki_frankershausen.jpg!)
    lr.box(ab, -6.78, 6.78, -10.38, 10.38, yb + 4.35, yb + 4.82, M_CONC, M_CONC, 3.0)
    lr.box(ab, -6.82, 6.82, -10.42, 10.42, yb + 9.15, yb + 9.55, M_CONC, M_CONC, 3.0)
    # Hipped roof oriented along N-S long axis (rotate local frame 90 deg for N-S ridge!)
    lr_ns = LocalRot(fr, 36379.4, 1344.1, 87.4)
    add_hipped_roof(ab, lr_ns, 10.2, 6.6, yb + 9.5, 5.4, M_RBROWN, 3.8, 0.50)

    # Lower rectangular + upper tall round-arched white multi-pane windows (1:1 from 06_wiki_frankershausen.jpg!)
    for pv in (-7.2, -4.4, 4.4, 7.2):
        add_recessed_window(ab, lr, "W", pv, yb + 1.4, yb + 3.8, 1.35, -6.6, M_WHITE, M_GLASS, M_CONC, 0.24, fast=False)
        add_recessed_window(ab, lr, "W", pv, yb + 5.4, yb + 8.3, 1.35, -6.6, M_WHITE, M_GLASS, M_CONC, 0.24, fast=False)
    for pv in (-7.2, 7.2):
        add_recessed_window(ab, lr, "E", pv, yb + 1.4, yb + 3.8, 1.35, 6.6, M_WHITE, M_GLASS, M_CONC, 0.24, fast=True)
        add_recessed_window(ab, lr, "E", pv, yb + 5.4, yb + 8.3, 1.35, 6.6, M_WHITE, M_GLASS, M_CONC, 0.24, fast=True)
    for pu in (-3.2, 0.0, 3.2):
        add_recessed_window(ab, lr, "S", pu, yb + 1.4, yb + 3.8, 1.35, 10.2, M_WHITE, M_GLASS, M_CONC, 0.24, fast=True)
        add_recessed_window(ab, lr, "S", pu, yb + 5.4, yb + 8.3, 1.35, 10.2, M_WHITE, M_GLASS, M_CONC, 0.24, fast=True)
        add_recessed_window(ab, lr, "N", pu, yb + 1.4, yb + 3.8, 1.35, -10.2, M_WHITE, M_GLASS, M_CONC, 0.24, fast=True)
        add_recessed_window(ab, lr, "N", pu, yb + 5.4, yb + 8.3, 1.35, -10.2, M_WHITE, M_GLASS, M_CONC, 0.24, fast=True)

    # ICONIC 1827 4-COLUMN BANDED SANDSTONE DORIC PORTICO ON WEST FACADE (1:1 from 06_wiki_frankershausen.jpg!)
    # Stone entry terrace + grounded steps (descending deep into slope!) + crimson double portal with white fanlight
    lr.box(ab, -9.2, -6.5, -3.5, 3.5, y_min - 5.0, yb + 0.85, M_QUARRY, M_CONC, 3.0)
    lr.box(ab, -10.55, -9.15, -1.75, 1.75, y_min - 5.0, yb + 0.28, M_QUARRY, M_CONC, 2.5)
    for st in range(3):
        lr.box(ab, -9.2 - (3 - st) * 0.42, -9.2, -1.7, 1.7, yb + st * 0.28, yb + (st + 1) * 0.28, M_CONC, M_CONC, 2.0)
    # Crimson double doors + white gridded fanlight above
    add_recessed_window(ab, lr, "W", 0.0, yb + 0.85, yb + 3.15, 2.0, -6.6, M_TIMBER, M_CRIMSON, M_CONC, 0.30, fast=False)
    add_recessed_window(ab, lr, "W", 0.0, yb + 3.15, yb + 3.95, 2.0, -6.6, M_WHITE, M_GLASS, M_WHITE, 0.24, fast=True)
    # 4 paired Banded Pale/Red-Sandstone Doric Columns (alternating limestone & red-sandstone drums!)
    for cv in (-2.75, -1.70, 1.70, 2.75):
        ab.add_textured_cyl(lr.pt(-8.65, cv, yb + 0.85), lr.pt(-8.65, cv, yb + 2.05), 0.38, 0.36, 12, M_CONC, M_CONC)
        ab.add_textured_cyl(lr.pt(-8.65, cv, yb + 2.05), lr.pt(-8.65, cv, yb + 3.15), 0.36, 0.34, 12, M_REDSAND, M_REDSAND)
        ab.add_textured_cyl(lr.pt(-8.65, cv, yb + 3.15), lr.pt(-8.65, cv, yb + 4.35), 0.34, 0.31, 12, M_CONC, M_CONC)
        lr.box(ab, -9.08, -8.22, cv - 0.44, cv + 0.44, yb + 4.35, yb + 4.58, M_CONC, M_CONC, 2.0)
    # Stepped Neoclassical Architrave + 'Zur Ehre Gottes erbauet Anno 1827' lintel + stone roof slab
    lr.box(ab, -9.25, -6.5, -3.55, 3.55, yb + 4.58, yb + 5.38, M_CONC, M_CONC, 2.8)
    lr.box(ab, -9.45, -6.5, -3.75, 3.75, yb + 5.35, yb + 5.65, M_CONC, M_RSLATE, 2.8)
    add_sign_plate(ab, lr.pt(-9.28, 0.0, yb + 4.98), -lr.eu, lr.ez, 3.4, 0.72, "frank_lintel", M_ATLAS, M_CONC, thick=0.04)

    # MASSIVE ROMANESQUE/GOTHIC EAST CHOIR TOWER (Chorturm, h=26.8m, 1:1 Wikipedia description!)
    tu = 9.7
    lr.box(ab, 6.5, 13.1, -4.1, 4.1, y_min - 7.5, yb + 15.8, M_QUARRY, M_RSLATE, 3.6)
    lr.box(ab, 6.3, 13.3, -4.3, 4.3, yb + 15.5, yb + 16.0, M_RSLATE, M_RSLATE, 3.0)
    # Octagonal dark-slate belfry + curved Baroque bell dome (glockenfoermige Haube) + open clock lantern & finial!
    prof = [
        (3.45, 0.0), (3.35, 3.4), (3.55, 3.65),
        (3.35, 4.8), (2.75, 6.2), (1.75, 7.2),
        (1.38, 7.6), (1.35, 10.0), (1.50, 10.2), (0.95, 11.4), (0.06, 12.6)
    ]
    ab.add_lathe(lr.pt(tu, 0.0, yb + 16.0), prof, 8, M_RSLATE, 2.5, smooth=True, phase=math.pi / 8.0)
    ab.add_lathe(lr.pt(tu, 0.0, yb + 28.5), [(0.06, 0.0), (0.28, 0.25), (0.26, 0.50), (0.04, 0.72)], 10, M_GOLD, 1.0, smooth=True)
    ab.add_textured_cyl(lr.pt(tu, 0.0, yb + 29.1), lr.pt(tu, 0.0, yb + 30.8), 0.06, 0.03, 8, M_GOLD, M_GOLD)
    for nv in (-lr.eu, lr.eu, lr.ev, -lr.ev):
        add_sign_plate(ab, lr.pt(tu, 0.0, yb + 17.8) + nv * 3.25, nv, lr.ez, 1.55, 1.55, "clock_dark", M_ATLAS, M_DARK, thick=0.06)

    # Crisp FRAU-HOLLE-LAND BERKATAL heritage welcome board cleanly on the open west churchyard green
    sy = terrain_h(*lr.wxz(-13.5, 6.5), "frankershausen")
    ab.add_textured_cyl(lr.pt(-13.5, 4.7, sy - 1.5), lr.pt(-13.5, 4.7, sy + 2.9), 0.09, 0.09, 8, M_TIMBER, M_TIMBER)
    ab.add_textured_cyl(lr.pt(-13.5, 8.3, sy - 1.5), lr.pt(-13.5, 8.3, sy + 2.9), 0.09, 0.09, 8, M_TIMBER, M_TIMBER)
    add_sign_plate(ab, lr.pt(-13.5, 6.5, sy + 2.2), -lr.eu, lr.ez, 4.4, 1.55, "berkatal", M_ATLAS, M_DARK)

    # Surrounding Werra-Meissner Fachwerk village
    cands = []
    for o in ALL_OBBS["frankershausen"]:
        if not in_any_mask(o["cx"], o["cz"], mk, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-15.0 - br < cu < 15.5 + br) and (-12.5 - br < cv < 12.5 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 6.8)[:45]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="fachwerk", max_floors=3, skirt=7.5)

    print(f"[BUILD] {stem}: 1:1 1827 Neoclassical Querkirche + Doric Portico + Chorturm + {len(cands)} Berkatal houses")
    return export_w65_glb(ab, mats, "BerkatalFrankershausenFrauHolle", stem, jpeg_q=76)


# =============================================================================
# 3. SCHWARZENBORN (480m KNUELL) -- 1305 EV. STADTKIRCHE & RATHAUS MARKTPLATZ
# =============================================================================
def build_schwarzenborn():
    stem = "schwarzenborn_knuell_480m"
    clear_scene()
    mats = make_w65_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "schwarzenborn")
    mk = MASKS[stem]
    rng = random.Random(6503)

    # --- HERO 1: 1305 Ev. Stadtkirche Schwarzenborn (Tower 3374.7,38060.1; Nave 3382.5,38056.3; Choir 3391.3,38052.9) ---
    lr = LocalRot(fr, 3382.5, 38056.3, -22.4)
    y_min, _, y_avg = lr.min_max_h(-14.0, 16.0, -7.5, 7.5)
    yb = max(y_avg, terrain_h(3374.7, 38060.1, "schwarzenborn") - 0.30)

    # High vaulted Gothic East Choir (u=+5.0..+14.8, v=-5.4..+5.4, taller & wider per architectural history!)
    lr.box(ab, 5.0, 14.8, -5.4, 5.4, y_min - 7.5, yb + 11.4, M_QUARRY, M_RSLATE, 3.8)
    add_hipped_roof(ab, lr, 4.9, 5.4, yb + 11.4, 7.6, M_RSLATE, 2.8, 0.48, uc=9.9, vc=0.0)
    for bu in (7.4, 12.2):
        for sgn in (-1.0, 1.0):
            lr.box(ab, bu - 0.45, bu + 0.45, sgn * 5.3, sgn * 6.3, yb + 0.2, yb + 9.8, M_REDSAND, M_REDSAND, 2.6)
    for wu in (9.8,):
        add_recessed_window(ab, lr, "S", wu, yb + 2.8, yb + 9.2, 1.65, 5.4, M_REDSAND, M_GLASS, M_REDSAND, 0.28, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 2.8, yb + 9.2, 1.65, -5.4, M_REDSAND, M_GLASS, M_REDSAND, 0.28, fast=False)
    add_recessed_window(ab, lr, "E", 0.0, yb + 2.8, yb + 9.2, 1.75, 14.8, M_REDSAND, M_GLASS, M_REDSAND, 0.28, fast=False)

    # Slightly inset cream-plastered 1579/1750 Nave (u=-5.6..+5.2, v=-4.9..+4.9) + red-sandstone corner quoins!
    lr.box(ab, -5.6, 5.2, -4.9, 4.9, y_min - 7.5, yb + 9.8, M_CREAM, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr, 5.4, 4.9, yb + 9.8, 6.8, M_RSLATE, M_CREAM, 0.46, uc=-0.2, vc=0.0)
    for wu in (-2.4, 2.2):
        add_recessed_window(ab, lr, "S", wu, yb + 2.5, yb + 7.6, 1.45, 4.9, M_REDSAND, M_GLASS, M_REDSAND, 0.26, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 2.5, yb + 7.6, 1.45, -4.9, M_REDSAND, M_GLASS, M_REDSAND, 0.26, fast=False)

    # Narrow inset medieval West Tower (u=-12.0..-5.6, v=-3.2..+3.2) + authentic 1673 slate belfry & octagonal flat-hipped cap!
    tw_u = -8.8
    lr.box(ab, -12.0, -5.6, -3.2, 3.2, y_min - 7.5, yb + 18.8, M_QUARRY, M_RSLATE, 3.6)
    lr.box(ab, -12.25, -5.35, -3.45, 3.45, yb + 18.7, yb + 23.2, M_RSLATE, M_RSLATE, 3.2)
    for face, coord, nv in [("S", 3.45, lr.ev), ("N", -3.45, -lr.ev), ("W", -12.25, -lr.eu), ("E", -5.35, lr.eu)]:
        pc = tw_u if face in ("S", "N") else 0.0
        add_recessed_window(ab, lr, face, pc, yb + 20.6, yb + 22.6, 1.15, coord, M_TIMBER, M_DARK, M_TIMBER, 0.22, fast=True)
        add_sign_plate(ab, lr.pt(tw_u, 0.0, yb + 16.5) + nv * 3.26, nv, lr.ez, 1.9, 1.9, "clock_dark", M_ATLAS, M_DARK)
    # 1673 flat-hipped dark-slate belfry roof + octagonal lantern cap & golden weathervane (reaching ~29.8 m!)
    lr.box(ab, -12.45, -5.15, -3.65, 3.65, yb + 23.1, yb + 23.5, M_RSLATE, M_RSLATE, 3.0)
    ab.add_lathe(lr.pt(tw_u, 0.0, yb + 23.5),
                 [(4.35, 0.0), (2.20, 1.8), (1.75, 2.0), (1.70, 4.4), (1.90, 4.6), (1.10, 5.7), (0.06, 6.8)],
                 8, M_RSLATE, 2.5, smooth=True, phase=math.pi / 8.0)
    ab.add_textured_cyl(lr.pt(tw_u, 0.0, yb + 30.1), lr.pt(tw_u, 0.0, yb + 32.2), 0.07, 0.03, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr.pt(tw_u, -0.55, yb + 31.4), lr.pt(tw_u, 0.55, yb + 31.4), 0.08, 0.10, M_GOLD)
    add_recessed_window(ab, lr, "W", 0.0, yb + 0.3, yb + 3.8, 1.9, -12.0, M_REDSAND, M_TIMBER, M_REDSAND, 0.30, fast=False)
    add_sign_plate(ab, lr.pt(-12.08, 0.0, yb + 5.4), -lr.eu, lr.ez, 4.6, 1.65, "schwarz_kirche", M_ATLAS, M_DARK)

    # --- HERO 2: Historic Rathaus Schwarzenborn (Marktplatz 1: 3362.2, 38051.1, 17.1 x 7.8 m, deg=29.7!) ---
    lr_rh = LocalRot(fr, 3362.2, 38051.1, 29.7)
    ry_min, _, ry_avg = lr_rh.min_max_h(-8.5, 8.5, -4.5, 4.5)
    ryb = ry_avg
    lr_rh.box(ab, -8.4, 8.4, -4.0, 4.0, ry_min - 7.0, ryb + 3.2, M_REDSAND, M_CONC, 3.6)
    lr_rh.box(ab, -8.6, 8.6, -4.2, 4.2, ryb + 3.15, ryb + 9.4, M_FW_RED, M_RCLAY, 3.8)
    add_gabled_roof(ab, lr_rh, 8.6, 4.2, ryb + 9.4, 5.2, M_RCLAY, M_FW_RED, 0.48)
    # Slate ridge clock Dachreiter on Rathaus!
    ab.add_lathe(lr_rh.pt(0.0, 0.0, ryb + 13.8),
                 [(1.15, 0.0), (1.10, 2.2), (1.30, 2.4), (0.80, 3.8), (0.04, 5.2)], 8, M_RSLATE, 2.0, smooth=True)
    for fl in range(2):
        wy = ryb + 4.0 + fl * 2.85
        for ku in (-5.8, -2.0, 2.0, 5.8):
            add_recessed_window(ab, lr_rh, "S", ku, wy, wy + 1.45, 1.20, 4.2, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
            add_recessed_window(ab, lr_rh, "N", ku, wy, wy + 1.45, 1.20, -4.2, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
    add_sign_plate(ab, lr_rh.pt(0.0, 4.30, ryb + 3.25), lr_rh.ev, lr_rh.ez, 5.0, 1.55, "schwarz_rath", M_ATLAS, M_DARK)

    # Surrounding 480 m Knuell highland Fachwerk town
    cands = []
    for o in ALL_OBBS["schwarzenborn"]:
        if not in_any_mask(o["cx"], o["cz"], mk, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-14.5 - br < cu < 16.5 + br) and (-7.5 - br < cv < 7.5 + br):
            continue
        ru, rv = lr_rh.inv_uv(o["cx"], o["cz"])
        if abs(ru) < 10.2 + br and abs(rv) < 6.0 + br:
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.2)[:38]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="fachwerk", max_floors=3, skirt=8.0)

    print(f"[BUILD] {stem}: 1305 Ev. Stadtkirche Schwarzenborn + Rathaus Marktplatz + {len(cands)} Knuell houses")
    return export_w65_glb(ab, mats, "SchwarzenbornKnuell480m", stem, jpeg_q=76)


# =============================================================================
# 4. HOHENRODA-MANSBACH -- 1:1 GEYSO-SCHLOSS, 1577 OBERHOF & EV. KIRCHE MANSBACH
# =============================================================================
def build_mansbach():
    stem = "hohenroda_mansbach_schloss"
    clear_scene()
    mats = make_w65_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "mansbach")
    mk = MASKS[stem]
    rng = random.Random(6504)

    # --- HERO 1: 1:1 Geyso-Schloss Mansbach (36447.0, 52044.8, 31.1 x 14.0 m, deg=69.6 -> long axis NNE!) ---
    # 08_wiki_mansbach_schloss.jpg: Vibrant golden-yellow Baroque manor with red-sandstone surrounds + Baroque curved Schlosstor!
    lr_gs = LocalRot(fr, 36447.0, 52044.8, -20.4)
    gy_min, _, gy_avg = lr_gs.min_max_h(-16.0, 16.0, -8.0, 8.0)
    gyb = gy_avg
    lr_gs.box(ab, -15.5, 15.5, -7.0, 7.0, gy_min - 7.5, gyb + 1.1, M_REDSAND, M_CONC, 3.6)
    lr_gs.box(ab, -15.5, 15.5, -7.0, 7.0, gyb + 1.05, gyb + 8.8, M_GOLD_PL, M_RSLATE, 4.0)
    # Crisp red-sandstone horizontal belt course & corner quoins (1:1 photo!)
    lr_gs.box(ab, -15.66, 15.66, -7.16, 7.16, gyb + 4.45, gyb + 4.82, M_REDSAND, M_REDSAND, 3.0)
    add_hipped_roof(ab, lr_gs, 15.5, 7.0, gyb + 8.8, 6.4, M_RSLATE, 3.8, 0.50)
    # Symmetrical Baroque tall brick chimneys & roof dormers
    for chu in (-8.5, 0.0, 8.5):
        lr_gs.box(ab, chu - 0.55, chu + 0.55, -0.55, 0.55, gyb + 12.0, gyb + 16.6, M_REDSAND, M_DARK, 2.2)
    for fl in range(2):
        wy = gyb + 1.7 + fl * 3.55
        for ku in (-12.5, -8.5, -4.5, 0.0, 4.5, 8.5, 12.5):
            add_recessed_window(ab, lr_gs, "S", ku, wy, wy + 1.95, 1.30, 7.0, M_REDSAND, M_GLASS, M_REDSAND, 0.22, fast=False)
            add_recessed_window(ab, lr_gs, "N", ku, wy, wy + 1.95, 1.30, -7.0, M_REDSAND, M_GLASS, M_REDSAND, 0.22, fast=True)
        for kv in (-3.2, 3.2):
            add_recessed_window(ab, lr_gs, "E", kv, wy, wy + 1.95, 1.25, 15.5, M_REDSAND, M_GLASS, M_REDSAND, 0.22, fast=True)
            add_recessed_window(ab, lr_gs, "W", kv, wy, wy + 1.95, 1.25, -15.5, M_REDSAND, M_GLASS, M_REDSAND, 0.22, fast=True)

    # ICONIC 1:1 BAROQUE ARCHED COURTYARD GATEWAY (Schlosstor) FROM 08_wiki_mansbach_schloss.jpg!
    # Placed cleanly along the courtyard road approach on the East/Northeast garden front (u=+14..+22, v=-11)
    gy_gate = terrain_h(*lr_gs.wxz(0.0, -14.5), "mansbach")
    lr_gs.box(ab, -15.0, -4.0, -15.2, -14.0, gy_gate - 3.0, gy_gate + 3.2, M_REDSAND, M_REDSAND, 3.0)
    lr_gs.box(ab,   4.0, 15.0, -15.2, -14.0, gy_gate - 3.0, gy_gate + 3.2, M_REDSAND, M_REDSAND, 3.0)
    add_stone_arch_portal(ab, lr_gs, 0.0, -14.6, gy_gate, arch_w=4.4, pier_h=3.4, arch_r=2.15, depth=1.15,
                          m_stone=M_REDSAND, m_trim=M_REDSAND, m_plaster=M_WHITE, balls=True)
    add_sign_plate(ab, lr_gs.pt(9.5, -15.32, gy_gate + 2.0), -lr_gs.ev, lr_gs.ez, 5.2, 1.65, "mansbach_sch", M_ATLAS, M_DARK)

    # --- HERO 2: 1577 Oberhof Schloss Mansbach (36476.0, 51929.4, 26.8 x 13.8 m, deg=80.3, 08c_wiki_mansbach_oberhof.jpg!) ---
    lr_ob = LocalRot(fr, 36476.0, 51929.4, 80.3)
    oy_min, _, oy_avg = lr_ob.min_max_h(-14.0, 14.0, -7.5, 7.5)
    oyb = oy_avg
    lr_ob.box(ab, -13.4, 13.4, -6.9, 6.9, oy_min - 7.5, oyb + 1.0, M_REDSAND, M_CONC, 3.6)
    lr_ob.box(ab, -13.4, 13.4, -6.9, 6.9, oyb + 0.95, oyb + 8.6, M_CREAM, M_RBROWN, 4.0)
    add_gabled_roof(ab, lr_ob, 13.4, 6.9, oyb + 8.6, 6.4, M_RBROWN, M_CREAM, 0.48)
    # Red-sandstone arched carriage portal (1:1 photo!) + Renaissance red-sandstone windows + slender octagonal Treppenturm!
    add_recessed_window(ab, lr_ob, "W", 0.0, oyb + 0.2, oyb + 4.4, 3.8, -13.4, M_REDSAND, M_TIMBER, M_REDSAND, 0.36, fast=False)
    for fl in range(2):
        wy = oyb + 1.6 + fl * 3.4
        for ku in (-10.0, -6.0, -2.0, 2.0, 6.0, 10.0):
            add_recessed_window(ab, lr_ob, "S", ku, wy, wy + 1.8, 1.25, 6.9, M_REDSAND, M_GLASS, M_REDSAND, 0.20, fast=True)
            add_recessed_window(ab, lr_ob, "N", ku, wy, wy + 1.8, 1.25, -6.9, M_REDSAND, M_GLASS, M_REDSAND, 0.20, fast=True)
    # Octagonal Renaissance stair turret (Treppenturm) on courtyard flank + slate spire!
    ab.add_textured_cyl(lr_ob.pt(0.0, 7.5, oy_min - 6.0), lr_ob.pt(0.0, 7.5, oyb + 12.6), 2.1, 2.05, 8, M_CREAM, M_RSLATE)
    ab.add_lathe(lr_ob.pt(0.0, 7.5, oyb + 12.6), [(2.25, 0.0), (1.75, 1.8), (0.85, 3.8), (0.05, 5.8)], 8, M_RSLATE, 2.2, smooth=True)
    ab.add_textured_cyl(lr_ob.pt(0.0, 7.5, oyb + 18.2), lr_ob.pt(0.0, 7.5, oyb + 19.6), 0.05, 0.03, 8, M_GOLD, M_GOLD)

    # --- HERO 3: 1:1 Ev. Kirche Mansbach (08b_wiki_mansbach_kirche.jpg!) ---
    # Exact HVBG: Nave (36513.2, 51937.5, 15.2x13.6), East Tower (36523.3, 51935.7, 6.4x5.3, h=35.0 m!), deg=-11.5
    lr_mk = LocalRot(fr, 36513.2, 51937.5, -11.5)
    ky_min, _, ky_avg = lr_mk.min_max_h(-10.0, 14.0, -8.0, 8.0)
    kyb = max(ky_avg, terrain_h(36523.3, 51935.7, "mansbach") - 0.30)

    # Rough warm quarry-stone hall nave + orange-red clay hipped roof + white multi-pane windows (1:1 photo!)
    lr_mk.box(ab, -7.8, 7.8, -6.8, 6.8, ky_min - 7.5, kyb + 9.2, M_QUARRY, M_RCLAY, 3.8)
    add_hipped_roof(ab, lr_mk, 7.8, 6.8, kyb + 9.2, 5.6, M_RCLAY, 3.4, 0.48)
    for wu in (-4.4, 0.0, 4.4):
        add_recessed_window(ab, lr_mk, "S", wu, kyb + 2.4, kyb + 5.8, 1.35, 6.8, M_WHITE, M_GLASS, M_CONC, 0.24, fast=False)
        add_recessed_window(ab, lr_mk, "N", wu, kyb + 2.4, kyb + 5.8, 1.35, -6.8, M_WHITE, M_GLASS, M_CONC, 0.24, fast=False)
    for wv in (-3.2, 3.2):
        add_recessed_window(ab, lr_mk, "W", wv, kyb + 5.4, kyb + 7.2, 1.15, -7.8, M_WHITE, M_GLASS, M_CONC, 0.22, fast=True)
    add_recessed_window(ab, lr_mk, "W", 0.0, kyb + 0.2, kyb + 3.4, 1.85, -7.8, M_REDSAND, M_TIMBER, M_REDSAND, 0.28, fast=False)
    add_sign_plate(ab, lr_mk.pt(-7.88, 0.0, kyb + 4.6), -lr_mk.eu, lr_mk.ez, 4.4, 1.55, "mansbach_k", M_ATLAS, M_DARK)

    # Fortified medieval round quarry-stone churchyard bastion (Wehrmauer-Rundturm, foreground left of 08b_wiki_mansbach_kirche.jpg!)
    ab.add_textured_cyl(lr_mk.pt(-11.5, 8.2, ky_min - 6.0), lr_mk.pt(-11.5, 8.2, kyb + 5.4), 3.2, 3.05, 14, M_QUARRY, M_QUARRY)
    ab.add_lathe(lr_mk.pt(-11.5, 8.2, kyb + 5.35), [(3.2, 0.0), (2.4, 0.65), (0.05, 1.35)], 14, M_RSLATE, 2.2, smooth=False)

    # ICONIC 35m CRIMSON-ACCENTED DARK-SLATE BAROQUE WELSCHE HAUBE TOWER (1:1 from 08b_wiki_mansbach_kirche.jpg!)
    tu = 10.2
    lr_mk.box(ab, 7.2, 13.4, -3.1, 3.1, ky_min - 7.5, kyb + 14.5, M_QUARRY, M_RSLATE, 3.6)
    # Octagonal dark-slate belfry drum (kyb+14.5..21.2) with crimson-red slatted louvers, red eaves cornice & WHITE clocks!
    ab.add_lathe(lr_mk.pt(tu, 0.0, kyb + 14.5), [(3.40, 0.0), (3.30, 6.4)], 8, M_RSLATE, 2.4, smooth=False, phase=math.pi / 8.0)
    # Distinctive crimson-red eaves trim band right under the Baroque cupola!
    ab.add_lathe(lr_mk.pt(tu, 0.0, kyb + 20.8), [(3.32, 0.0), (3.58, 0.25), (3.50, 0.55), (3.25, 0.65)], 8, M_CRIMSON, 2.0, smooth=False, phase=math.pi / 8.0)
    for nv in (-lr_mk.eu, lr_mk.eu, lr_mk.ev, -lr_mk.ev):
        add_sign_plate(ab, lr_mk.pt(tu, 0.0, kyb + 18.8) + nv * 3.16, nv, lr_mk.ez, 1.50, 1.50, "clock_white", M_ATLAS, M_DARK, thick=0.05)
        # Crimson-red tall belfry louvers on alternating facets
    for ang_deg in (45, 135, 225, 315):
        ang = math.radians(ang_deg)
        nv = lr_mk.eu * math.cos(ang) + lr_mk.ev * math.sin(ang)
        p_c = lr_mk.pt(tu, 0.0, kyb + 18.6) + nv * 3.12
        ab.add_beam(p_c - lr_mk.ez * 1.15, p_c + lr_mk.ez * 1.15, 0.95, 0.28, M_CRIMSON)
    # Curved dark-slate Baroque cupola + open crimson-red lantern + upper cap & spire (reaching ~35.2 m!)
    ab.add_lathe(lr_mk.pt(tu, 0.0, kyb + 21.4),
                 [(3.30, 0.0), (3.10, 1.4), (2.40, 3.0), (1.35, 4.1)], 8, M_RSLATE, 2.4, smooth=True, phase=math.pi / 8.0)
    ab.add_lathe(lr_mk.pt(tu, 0.0, kyb + 25.4),
                 [(1.42, 0.0), (1.38, 2.5)], 8, M_CRIMSON, 1.8, smooth=False, phase=math.pi / 8.0)
    ab.add_lathe(lr_mk.pt(tu, 0.0, kyb + 27.9),
                 [(1.65, 0.0), (1.50, 0.7), (0.85, 1.8), (0.28, 3.6), (0.05, 5.2)], 8, M_RSLATE, 2.0, smooth=True, phase=math.pi / 8.0)
    ab.add_textured_cyl(lr_mk.pt(tu, 0.0, kyb + 32.9), lr_mk.pt(tu, 0.0, kyb + 35.6), 0.06, 0.03, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr_mk.pt(tu, -0.5, kyb + 34.8), lr_mk.pt(tu, 0.5, kyb + 34.8), 0.07, 0.09, M_GOLD)

    # Surrounding Rhoen-foreland Fachwerk village
    cands = []
    for o in ALL_OBBS["mansbach"]:
        if not in_any_mask(o["cx"], o["cz"], mk, pad=4.0) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        gu, gv = lr_gs.inv_uv(o["cx"], o["cz"])
        if abs(gu) < 17.5 + br and (-17.5 - br < gv < 9.5 + br):
            continue
        ou, ov = lr_ob.inv_uv(o["cx"], o["cz"])
        if abs(ou) < 15.5 + br and abs(ov) < 10.5 + br:
            continue
        ku, kv = lr_mk.inv_uv(o["cx"], o["cz"])
        if (-15.5 - br < ku < 16.0 + br) and (-9.5 - br < kv < 12.5 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 6.8)[:44]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="fachwerk", max_floors=3, skirt=7.5)

    print(f"[BUILD] {stem}: 1:1 Geyso-Schloss + Baroque Schlosstor + 1577 Oberhof + 35m Ev. Kirche + {len(cands)} houses")
    return export_w65_glb(ab, mats, "HohenrodaMansbachSchloss", stem, jpeg_q=76)


if __name__ == "__main__":
    print("=== BUILDING WAVE 65 LANDMARKS ===")
    r1 = build_blumenstein()
    r2 = build_frankershausen()
    r3 = build_schwarzenborn()
    r4 = build_mansbach()
    print("=== WAVE 65 BUILD SUMMARY ===")
    for nm, (tr, kb) in [
        ("wildeck_richelsdorf_schloss_blumenstein", r1),
        ("berkatal_frankershausen_frau_holle",      r2),
        ("schwarzenborn_knuell_480m",               r3),
        ("hohenroda_mansbach_schloss",              r4),
    ]:
        print(f"  {nm:42s}: {tr:6d} tris | {kb:7.1f} KB ({kb/1024:.2f} MB)")
