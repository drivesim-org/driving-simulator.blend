#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 102 — 4 Museum-Grade 1:1 Wikimedia-Referenced Hesse Landmarks (Zero Cyrillic):
  1. soehrewald_wattenbach_kirche.glb            — Gothic Red-Sandstone Wehrturm (25.5m) & 2-Tier Dark-Slate Welsche Haube
  2. grossalmerode_rommerode_kirche.glb          — 1838-1839 Matthei Red-Sandstone Hall, Tall Silver-Slate Tower, Crimson Louvers & Mint Clock
  3. schwalmstadt_trutzhain_wallfahrtskirche.glb — 1964 Josef Bieling Modernist A-Frame Tent Church Maria-Hilf with 3D White Betonmasswerk & Campanile
  4. neukirchen_christerode_kirche.glb           — 1627 Medieval Quarry-Stone Knuell Chapel, Crimson-Timber Fachwerk Gable & 6-Sided Slate Haube

Run under:
  flock /tmp/drivesim_blender.lock nice -n 15 blender --background --python-exit-code 1 --python build_kassel_wave102.py
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

W102_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave102_v300"
sys.path.insert(0, W102_DIR)

from wave102_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_CREAM, M_WHITE, M_OCHRE, M_REDSAND, M_BRICK_GREY, M_QUARRY_BUF, M_QUARRY_RED,
    M_FW_DARK, M_FW_RED, M_RSLATE, M_SLATE_SILV, M_RCLAY, M_RBROWN,
    M_GLASS, M_DARK, M_TIMBER, M_CRIMSON, M_GOLD, M_CONC, M_ATLAS,
    terrain_h, clear_scene, make_w102_materials, LocalFrame, LocalRot, ArchBuilder,
    add_sign_plate, add_recessed_window, add_gabled_roof, add_hipped_roof, add_half_hipped_roof,
    add_village_house, export_w102_glb,
)


def _load_obbs():
    with open(OBBS_JSON, "r") as f:
        return json.load(f)


def _dedup_obbs(cands, min_dist=7.0):
    cands.sort(key=lambda o: o["area"], reverse=True)
    kept = []
    for o in cands:
        if any(math.hypot(o["cx"] - k["cx"], o["cz"] - k["cz"]) < min_dist for k in kept):
            continue
        kept.append(o)
    return kept


def _in_mask(o, mask, margin=5.0):
    return (
        mask["minX"] + margin <= o["cx"] <= mask["maxX"] - margin
        and mask["minZ"] + margin <= o["cz"] <= mask["maxZ"] - margin
    )


def _add_corner_quoins(ab, lr, u_corner, v_corner, su, sv, y0, y1, mat, step_h=0.52):
    y = y0
    idx = 0
    while y + step_h * 0.6 < y1:
        yt = min(y1, y + step_h - 0.04)
        lu = 0.72 if (idx % 2 == 0) else 0.44
        lv = 0.44 if (idx % 2 == 0) else 0.72
        u0 = u_corner - (0.06 if su > 0 else lu)
        u1 = u_corner + (lu if su > 0 else 0.06)
        v0 = v_corner - (0.06 if sv > 0 else lv)
        v1 = v_corner + (lv if sv > 0 else 0.06)
        lr.box(ab, min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1), y, yt, mat, mat, 1.8)
        y += step_h
        idx += 1


def _add_louver_vent(ab, p_center, normal, w, h, m_frame, m_slat, n_slats=6):
    n = normal.normalized()
    u = Vector((0.0, 0.0, 1.0))
    r = u.cross(n).normalized()
    hw, hh = w * 0.5, h * 0.5
    p0 = p_center + n * 0.04 - r * hw - u * hh
    p1 = p_center + n * 0.04 + r * hw - u * hh
    p2 = p_center + n * 0.04 + r * hw + u * hh
    p3 = p_center + n * 0.04 - r * hw + u * hh
    ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M_DARK)
    out = n * 0.08
    ab.add_beam(p0 + out, p3 + out, 0.09, 0.09, m_frame)
    ab.add_beam(p1 + out, p2 + out, 0.09, 0.09, m_frame)
    ab.add_beam(p3 + out, p2 + out, 0.10, 0.10, m_frame)
    ab.add_beam(p0 + out, p1 + out, 0.10, 0.10, m_frame)
    for k in range(n_slats):
        t = (k + 0.5) / n_slats
        zz = -hh + t * h
        ab.add_beam(p_center + n * 0.075 - r * (hw * 0.88) + u * zz,
                    p_center + n * 0.075 + r * (hw * 0.88) + u * zz, 0.052, 0.072, m_slat)


def _add_finial(ab, base_pt, h_rod=1.60, r_orb=0.20, style="weathercock", mat_orb=M_GOLD, mat_rod=M_DARK):
    ab.add_textured_cyl(base_pt, base_pt + Vector((0, 0, h_rod)), 0.055, 0.025, 8, mat_rod)
    ab.add_lathe(base_pt + Vector((0, 0, h_rod * 0.34)),
                 [(0.01, -r_orb), (r_orb * 0.85, -r_orb * 0.5), (r_orb, 0.0), (r_orb * 0.85, r_orb * 0.5), (0.01, r_orb)],
                 10, mat_orb, 1.0, smooth=True)
    if style == "weathercock":
        c_pt = base_pt + Vector((0, 0, h_rod * 0.90))
        ab.add_beam(c_pt + Vector((-0.36, 0, 0)), c_pt + Vector((0.36, 0, 0)), 0.05, 0.14, mat_orb)
        ab.add_beam(c_pt + Vector((0.18, 0, 0.04)), c_pt + Vector((0.34, 0, 0.24)), 0.05, 0.11, mat_orb)
        ab.add_beam(c_pt + Vector((-0.24, 0, 0.02)), c_pt + Vector((-0.44, 0, 0.20)), 0.04, 0.10, mat_orb)
    elif style == "rod":
        pass
    else:
        c_pt = base_pt + Vector((0, 0, h_rod * 0.82))
        ab.add_beam(c_pt + Vector((-0.42, 0, 0)), c_pt + Vector((0.42, 0, 0)), 0.055, 0.055, mat_rod)
        ab.add_beam(c_pt + Vector((0, -0.42, 0)), c_pt + Vector((0, 0.42, 0)), 0.055, 0.055, mat_rod)


def _add_heritage_board(ab, fr, wx, wz, zone, normal, key, w=2.30, h=1.18):
    gy = terrain_h(wx, wz, zone)
    n = normal.normalized()
    up = Vector((0.0, 0.0, 1.0))
    r = up.cross(n).normalized()
    c = fr.pt(wx, wz, gy + 1.55)
    for s in (-0.86, 0.86):
        ab.add_beam(fr.pt(wx, wz, gy - 1.5) + r * s, c + r * s + up * 0.52, 0.09, 0.09, M_DARK)
    add_sign_plate(ab, c, n, up, w, h, key, M_ATLAS, M_DARK, 0.08)


# ==============================================================================
# SECTOR 1: SOEHREWALD-WATTENBACH — GOTHIC SANDSTONE WEHRTURM & 2-TIER SLATE HAUBE
# ==============================================================================
def build_wattenbach(obbs):
    clear_scene()
    mats = make_w102_materials()
    stem = "soehrewald_wattenbach_kirche"
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "sec1")
    ab = ArchBuilder()

    # Exact HVBG footprints: Tower (13269.1, 4684.2, 5.2x6.2m, h=25.5m) + Nave (13278.4, 4684.0, 13.3x9.1m, deg=-5.0!)
    cx, cz, deg = 13275.0, 4684.0, -5.0
    lr = LocalRot(fr, cx, cz, deg)
    y_min, _, y_avg = lr.min_max_h(-9.0, 10.5, -5.0, 5.0)
    y_base = y_min - 8.5

    # 1) Gothic Red-Sandstone Quarry Nave (u=-3.2..+10.2, v=-4.55..+4.55, 13.4x9.1m, 1:1 photo!)
    nu0, nu1, nv = -3.2, 10.2, 4.55
    y_n_eave = y_avg + 6.15
    lr.box(ab, nu0, nu1, -nv, nv, y_base, y_n_eave, M_QUARRY_RED, M_CONC, 3.4)
    _add_corner_quoins(ab, lr, nu1,  nv, -1, -1, y_avg - 0.5, y_n_eave - 0.1, M_REDSAND, 0.54)
    _add_corner_quoins(ab, lr, nu1, -nv, -1,  1, y_avg - 0.5, y_n_eave - 0.1, M_REDSAND, 0.54)
    # Tall arched red-sandstone windows on South, North & East nave walls
    for pu in (0.4, 4.2, 7.8):
        add_recessed_window(ab, lr, "S", pu, y_avg + 1.85, y_avg + 4.95, 1.32, nv, M_REDSAND, M_GLASS, M_OCHRE, 0.24, fast=False, m_mullion=M_WHITE, arched=True)
        add_recessed_window(ab, lr, "N", pu, y_avg + 1.85, y_avg + 4.95, 1.32, -nv, M_REDSAND, M_GLASS, M_OCHRE, 0.24, fast=False, m_mullion=M_WHITE, arched=True)
    add_recessed_window(ab, lr, "E", 0.0, y_avg + 2.05, y_avg + 4.95, 1.32, nu1, M_REDSAND, M_GLASS, M_OCHRE, 0.24, fast=False, m_mullion=M_WHITE, arched=True)
    # Dark reddish-brown clay-tile hipped roof over nave (1:1 photo!)
    add_hipped_roof(ab, lr, 0.5 * (nu1 - nu0), nv, y_n_eave, 5.45, M_RBROWN, hip_in=2.8, overhang=0.48, uc=0.5 * (nu0 + nu1), vc=0.0)

    # 2) FOUR-STOREY MEDIEVAL RED-SANDSTONE WEHRTURM + TWO-TIER OCTAGONAL SLATE WELSCHE HAUBE (h=25.8m, 1:1 photo!)
    tu = -5.9
    thu, thv = 2.75, 3.15
    y_t_eave = y_avg + 12.65
    lr.box(ab, tu - thu, tu + thu, -thv, thv, y_base, y_t_eave, M_QUARRY_RED, M_CONC, 3.4)
    _add_corner_quoins(ab, lr, tu - thu,  thv,  1, -1, y_avg - 0.5, y_t_eave - 0.1, M_REDSAND, 0.56)
    _add_corner_quoins(ab, lr, tu + thu,  thv, -1, -1, y_avg - 0.5, y_t_eave - 0.1, M_REDSAND, 0.56)
    _add_corner_quoins(ab, lr, tu - thu, -thv,  1,  1, y_avg - 0.5, y_t_eave - 0.1, M_REDSAND, 0.56)
    _add_corner_quoins(ab, lr, tu + thu, -thv, -1,  1, y_avg - 0.5, y_t_eave - 0.1, M_REDSAND, 0.56)
    # Medieval arched West tower doorway & slit windows
    lr.box(ab, tu - thu - 0.28, tu - thu + 0.04, -1.05, 1.05, y_avg - 0.2, y_avg + 2.85, M_REDSAND, M_REDSAND, 2.0)
    lr.box(ab, tu - thu - 0.34, tu - thu - 0.06, -0.76, 0.76, y_avg - 0.2, y_avg + 2.55, M_TIMBER, M_TIMBER, 2.0)
    for y_sl in (y_avg + 5.8, y_avg + 9.4):
        add_recessed_window(ab, lr, "S", tu, y_sl, y_sl + 1.45, 0.62, thv, M_REDSAND, M_DARK, M_REDSAND, 0.24, fast=True)
        add_recessed_window(ab, lr, "W", 0.0, y_sl, y_sl + 1.45, 0.62, tu - thu, M_REDSAND, M_DARK, M_REDSAND, 0.24, fast=True)

    # Flared dark-slate transition + Tall Octagonal Dark-Slate Belfry + Bulbous Welsche Haube + Octagonal Lantern (1:1 photo!!)
    tc = lr.pt(tu, 0.0, y_t_eave - 0.10)
    phase_sq = math.radians(-deg) + math.pi / 4.0
    ab.add_lathe(tc, [(4.35, 0.0), (3.60, 0.65), (2.75, 1.45)], 4, M_RSLATE, 2.8, smooth=False, phase=phase_sq)
    phase_oct = math.radians(-deg) + math.pi / 8.0
    ab.add_lathe(
        tc + Vector((0, 0, 1.35)),
        [
            (2.38, 0.0), (2.32, 3.85),    # tall octagonal slate bell drum
            (2.62, 4.05), (2.56, 4.25),   # projecting cornice
            (2.42, 4.60), (2.25, 5.25), (1.85, 5.95), (1.42, 6.45),  # bulbous Welsche Haube belly!
            (1.42, 8.75),                 # upper octagonal slate lantern!
            (1.66, 8.92), (1.62, 9.10),   # upper cornice
            (1.38, 9.45), (0.88, 10.05), (0.38, 10.60), (0.07, 11.05),  # upper bell cap!
        ],
        8, M_RSLATE, 2.8, smooth=False, phase=phase_oct
    )
    # Crisp white-louvered rectangular sound vents on BOTH the lower bell drum AND the upper octagonal lantern (1:1 photo!)
    for ang_deg in (0, 90, 180, 270):
        ar = math.radians(ang_deg)
        dn = (lr.eu * math.cos(ar) + lr.ev * math.sin(ar)).normalized()
        _add_louver_vent(ab, tc + Vector((0, 0, 3.35)) + dn * 2.18, dn, 0.96, 1.85, M_CONC, M_CONC, n_slats=7)
        _add_louver_vent(ab, tc + Vector((0, 0, 8.95)) + dn * 1.32, dn, 0.64, 1.45, M_CONC, M_CONC, n_slats=6)
    _add_finial(ab, tc + Vector((0, 0, 12.38)), h_rod=1.85, r_orb=0.22, style="weathercock", mat_orb=M_GOLD, mat_rod=M_DARK)

    # Rugged dry-stone sandstone Kirchhofmauer retaining wall along South terrace (exact detail in photo!)
    lr.box(ab, -9.2, 11.2, 6.8, 7.6, y_min - 5.5, y_avg + 1.05, M_QUARRY_RED, M_OCHRE, 3.0)

    # Clean EN/DE heritage board on SW Kirchgasse apron
    sx, sz = lr.wxz(-5.0, 9.2)
    _add_heritage_board(ab, fr, sx, sz, "sec1", lr.ev, "wattenbach")

    # Village context: up to 38 HVBG village houses (excluding church < 17m)
    rng = random.Random(10201)
    mask = MASKS[stem]
    cands = [
        o for o in obbs["sec1"]
        if _in_mask(o, mask) and o["area"] >= 26.0
        and math.hypot(o["cx"] - cx, o["cz"] - cz) > 17.5
    ]
    kept = _dedup_obbs(cands, 7.0)[:38]
    for o in kept:
        add_village_house(ab, fr, o, rng)

    print(f"[W102-SEC1] Wattenbach: {len(kept)} HVBG village houses + 25.5m Gothic Wehrturm & 2-Tier Slate Haube")
    return export_w102_glb(ab, mats, "Soehrewald_Wattenbach_Kirche", stem)


# ==============================================================================
# SECTOR 2: GROSSALMERODE-ROMMERODE — 1838-1839 MATTHEI NEOCLASSICAL CHURCH (1:1 PHOTO!)
# ==============================================================================
def build_rommerode(obbs):
    clear_scene()
    mats = make_w102_materials()
    stem = "grossalmerode_rommerode_kirche"
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "sec2")
    ab = ArchBuilder()

    # Exact HVBG footprint from Commons EXIF: (25682.24, 2125.24) 20.3x12.2m, deg=+3.4 (-u=West front facade & tall silver-slate tower!)
    cx, cz, deg = 25682.2, 2125.2, 3.4
    lr = LocalRot(fr, cx, cz, deg)
    y_min, _, y_avg = lr.min_max_h(-10.5, 10.5, -6.5, 6.5)
    y_base = y_min - 7.5
    y_plinth = y_avg + 1.15
    y_eave = y_avg + 6.95
    hu, hv = 10.1, 6.1

    # 1) 1838-1839 Johann Friedrich Matthei Red-Sandstone Ashlar Rectangular Hall (20.2 x 12.2m, 1:1 photo!)
    lr.box(ab, -hu - 0.10, hu + 0.10, -hv - 0.10, hv + 0.10, y_base, y_plinth, M_REDSAND, M_REDSAND, 3.2)
    lr.box(ab, -hu, hu, -hv, hv, y_plinth - 0.04, y_eave, M_REDSAND, M_CONC, 3.2)
    # Molded projecting red-sandstone Classical eave cornice
    lr.box(ab, -hu - 0.20, hu + 0.20, -hv - 0.20, hv + 0.20, y_eave - 0.26, y_eave + 0.04, M_REDSAND, M_REDSAND, 2.8)

    # SYMMETRICAL NEOCLASSICAL WEST FRONT FACADE (u=-hu, 1:1 photo!!):
    # Centered rectangular sandstone portal with Classical lintel + wooden double door + stone steps
    lr.box(ab, -hu - 0.34, -hu + 0.05, -1.45, 1.45, y_avg - 0.2, y_avg + 3.45, M_REDSAND, M_REDSAND, 2.0)
    lr.box(ab, -hu - 0.42, -hu - 0.06, -1.05, 1.05, y_avg - 0.2, y_avg + 3.05, M_TIMBER, M_TIMBER, 2.0)
    lr.box(ab, -hu - 0.56, -hu + 0.05, -1.78, 1.78, y_avg + 3.35, y_avg + 3.72, M_REDSAND, M_REDSAND, 2.0)
    # Stone entrance steps
    for st in range(3):
        lr.box(ab, -hu - 1.35 + st * 0.32, -hu - 0.35, -1.75, 1.75, y_avg - 1.5, y_avg + 0.12 + st * 0.20, M_CONC, M_CONC, 2.0)
    # Half-round arched white-mullioned fanlight window directly above portal + TWO flanking tall round-arched windows!
    add_recessed_window(ab, lr, "W",  0.0, y_avg + 4.05, y_avg + 5.65, 1.38, -hu, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False, m_mullion=M_WHITE, arched=True)
    add_recessed_window(ab, lr, "W", -3.45, y_avg + 1.55, y_avg + 5.65, 1.48, -hu, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False, m_mullion=M_WHITE, arched=True)
    add_recessed_window(ab, lr, "W",  3.45, y_avg + 1.55, y_avg + 5.65, 1.48, -hu, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False, m_mullion=M_WHITE, arched=True)
    # Symmetrical tall round-arched white-mullioned windows along South, North & East sandstone walls!
    for pu in (-6.5, -2.2, 2.2, 6.5):
        add_recessed_window(ab, lr, "S", pu, y_avg + 1.55, y_avg + 5.65, 1.48, hv, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False, m_mullion=M_WHITE, arched=True)
        add_recessed_window(ab, lr, "N", pu, y_avg + 1.55, y_avg + 5.65, 1.48, -hv, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False, m_mullion=M_WHITE, arched=True)
    for pv in (-2.8, 2.8):
        add_recessed_window(ab, lr, "E", pv, y_avg + 1.55, y_avg + 5.65, 1.48, hu, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False, m_mullion=M_WHITE, arched=True)

    # 2) Bright Orange-Red Clay-Tile Hipped Roof (Walmdach, matches both 06_wiki_sec2_2.jpg & z18 sat 1:1!)
    add_hipped_roof(ab, lr, hu, hv, y_eave, 4.45, M_RCLAY, hip_in=4.2, overhang=0.52)

    # 3) ICONIC TALL SQUARE SILVER-GREY SLATE TOWER + CRIMSON LOUVERS + UPPER CLOCK LANTERN (1:1 photo, total h=25.2m!!)
    tu = -5.45
    tw = 2.45
    y_t0 = y_eave + 0.65
    y_t1 = y_eave + 11.45
    # Tall square pale silver-grey slate shaft (4.9 x 4.9m, exact signature in 06_wiki_sec2_2.jpg!)
    lr.box(ab, tu - tw, tu + tw, -tw, tw, y_t0, y_t1, M_SLATE_SILV, M_RSLATE, 3.0)
    # Overhanging dark-slate tower eave cornice
    lr.box(ab, tu - tw - 0.42, tu + tw + 0.42, -tw - 0.42, tw + 0.42, y_t1 - 0.12, y_t1 + 0.22, M_RSLATE, M_RSLATE, 2.6)
    # TWO stacked horizontal crimson-framed slit windows on West face + Tall crimson-louvered belfry vents on all 4 sides!
    for y_sl in (y_t0 + 2.65, y_t0 + 4.35):
        add_recessed_window(ab, lr, "W", 0.0, y_sl, y_sl + 0.56, 1.18, tu - tw, M_CRIMSON, M_GLASS, M_CRIMSON, 0.14, fast=True)
    for ang_deg in (0, 90, 180, 270):
        ar = math.radians(ang_deg)
        dn = (lr.eu * math.cos(ar) + lr.ev * math.sin(ar)).normalized()
        _add_louver_vent(ab, lr.pt(tu, 0.0, y_t1 - 2.35) + dn * tw, dn, 1.18, 2.25, M_CRIMSON, M_CRIMSON, n_slats=8)

    # Narrower square upper clock lantern (3.4 x 3.4m, y_t1+0.2 .. y_t1+4.85) with MINT-WHITE CLOCK DIAL & CRIMSON VENT (1:1 photo!!)
    lw = 1.72
    lr.box(ab, tu - lw, tu + lw, -lw, lw, y_t1 + 0.15, y_t1 + 4.75, M_SLATE_SILV, M_RSLATE, 2.6)
    for ang_deg in (0, 90, 180, 270):
        ar = math.radians(ang_deg)
        dn = (lr.eu * math.cos(ar) + lr.ev * math.sin(ar)).normalized()
        # Crisp mint-white square clock dial on upper half + small crimson louver right underneath!
        add_sign_plate(ab, lr.pt(tu, 0.0, y_t1 + 3.25) + dn * (lw + 0.04), dn, Vector((0, 0, 1)), 1.38, 1.38, "clock_mint", M_ATLAS, M_DARK, 0.06)
        _add_louver_vent(ab, lr.pt(tu, 0.0, y_t1 + 1.55) + dn * lw, dn, 0.96, 1.05, M_CRIMSON, M_CRIMSON, n_slats=5)
    # Dark-slate bell-shaped cupola cap + dark orb & lightning rod
    tc = lr.pt(tu, 0.0, y_t1 + 4.72)
    phase_sq = math.radians(-deg) + math.pi / 4.0
    ab.add_lathe(tc, [(2.82, 0.0), (2.68, 0.45), (2.25, 0.98), (1.42, 1.48), (0.48, 1.85), (0.07, 2.10)],
                 4, M_RSLATE, 2.4, smooth=False, phase=phase_sq)
    _add_finial(ab, tc + Vector((0, 0, 2.08)), h_rod=1.95, r_orb=0.22, style="rod", mat_orb=M_DARK, mat_rod=M_DARK)

    # Low stone churchyard edge & street lantern on West Gerichtslinde square
    lr.box(ab, -hu - 3.5, -hu - 3.0, -7.2, 7.2, y_min - 4.0, y_avg + 0.45, M_REDSAND, M_OCHRE, 2.6)
    sx, sz = lr.wxz(-hu - 4.8, 4.5)
    _add_heritage_board(ab, fr, sx, sz, "sec2", -lr.eu, "rommerode")

    # Village context: up to 38 HVBG village houses (excluding church < 17m)
    rng = random.Random(10202)
    mask = MASKS[stem]
    cands = [
        o for o in obbs["sec2"]
        if _in_mask(o, mask) and o["area"] >= 26.0
        and math.hypot(o["cx"] - cx, o["cz"] - cz) > 17.5
    ]
    kept = _dedup_obbs(cands, 7.0)[:38]
    for o in kept:
        add_village_house(ab, fr, o, rng)

    print(f"[W102-SEC2] Rommerode: {len(kept)} HVBG village houses + 1838 Matthei Sandstone Kirche & Silver-Slate Tower (h=25.6m)")
    return export_w102_glb(ab, mats, "Grossalmerode_Rommerode_Kirche", stem)


# ==============================================================================
# SECTOR 3: SCHWALMSTADT-TRUTZHAIN — 1964 JOSEF BIELING TENT CHURCH MARIA-HILF (1:1 PHOTO!)
# ==============================================================================
def _add_betonmasswerk_rect(ab, p_bl, r_dir, u_dir, n_dir, width, height, cols, rows, mat_rib, mat_glass, thick=0.14):
    """3D white concrete triangular-lattice screen (Betonmasswerk) over dark glass on rectangular bay."""
    r = r_dir.normalized(); u = u_dir.normalized(); n = n_dir.normalized()
    # Backing dark stained glass panel slightly recessed behind concrete lattice
    g0 = p_bl - n * 0.08
    g1 = g0 + r * width
    g2 = g1 + u * height
    g3 = g0 + u * height
    ab.add_quad(g0, g1, g2, g3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_glass)
    cw, ch = width / cols, height / rows
    # Vertical + horizontal + alternating diagonal white concrete ribs (1:1 Trutzhain Campanile!)
    for i in range(cols + 1):
        ab.add_beam(p_bl + r * (i * cw), p_bl + r * (i * cw) + u * height, thick, thick * 1.4, mat_rib)
    for j in range(rows + 1):
        ab.add_beam(p_bl + u * (j * ch), p_bl + u * (j * ch) + r * width, thick, thick * 1.4, mat_rib)
    for i in range(cols):
        for j in range(rows):
            a = p_bl + r * (i * cw) + u * (j * ch)
            b = p_bl + r * ((i + 1) * cw) + u * (j * ch)
            c = p_bl + r * ((i + 1) * cw) + u * ((j + 1) * ch)
            d = p_bl + r * (i * cw) + u * ((j + 1) * ch)
            if (i + j) % 2 == 0:
                ab.add_beam(a, c, thick * 0.85, thick * 1.25, mat_rib)
            else:
                ab.add_beam(b, d, thick * 0.85, thick * 1.25, mat_rib)


def build_trutzhain(obbs):
    clear_scene()
    mats = make_w102_materials()
    stem = "schwalmstadt_trutzhain_wallfahrtskirche"
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "sec3")
    ab = ArchBuilder()

    # Exact HVBG footprints: A-Frame (-8846.07, 38812.52, 12.6x24.1m, deg=114.6 -> +u=ESE at +24.6 deg!) + Campanile at right/NNE (-v)!
    cx, cz, deg = -8846.1, 38812.5, 24.6
    lr = LocalRot(fr, cx, cz, deg)
    y_min, _, y_avg = lr.min_max_h(-13.0, 15.0, -18.0, 8.0)
    y_base = y_min - 6.0
    hu, hv = 12.0, 7.6
    h_apex = 16.2

    # 1) DRAMATIC 1964 A-FRAME TENT CHURCH (ZELTKIRCHE): Steep 60-deg Dark-Slate Roof Slopes to Ground!
    # Concrete base foundation skirt below ground
    lr.box(ab, -hu, hu, -hv, hv, y_base, y_avg + 0.12, M_CONC, M_CONC, 4.0)
    # Steep A-frame roof slopes (dark slate, overhang 0.45m)
    ou = hu + 0.45
    p_sw = lr.pt(-ou,  hv + 0.35, y_avg - 0.25); p_se = lr.pt(ou,  hv + 0.35, y_avg - 0.25)
    p_ne = lr.pt( ou, -hv - 0.35, y_avg - 0.25); p_nw = lr.pt(-ou, -hv - 0.35, y_avg - 0.25)
    r_w  = lr.pt(-ou, 0.0, y_avg + h_apex);      r_e  = lr.pt(ou, 0.0, y_avg + h_apex)
    sl = math.hypot(hv + 0.35, h_apex) / 4.0
    su = (2 * ou) / 4.0
    ab.add_quad(p_sw, p_se, r_e, r_w, [(0, 0), (su, 0), (su, sl), (0, sl)], M_RSLATE)
    ab.add_quad(p_ne, p_nw, r_w, r_e, [(0, 0), (su, 0), (su, sl), (0, sl)], M_RSLATE)

    # BOLD WHITE CONCRETE TRIANGULAR A-FRAME OUTER PORTAL RIBS & FULL 3D BETONMASSWERK TRIANGULAR LATTICE (1:1 photo!!)
    for u_face, n_out, r_dir in ((hu, lr.eu, -lr.ev), (-hu, -lr.eu, lr.ev)):
        p_l = lr.pt(u_face,  hv if u_face > 0 else -hv, y_avg)
        p_r = lr.pt(u_face, -hv if u_face > 0 else  hv, y_avg)
        p_top = lr.pt(u_face, 0.0, y_avg + h_apex)
        # Backing dark stained-glass triangle recessed 0.14m inside concrete ribs
        ab.add_tri(p_l - n_out * 0.14, p_r - n_out * 0.14, p_top - n_out * 0.14, [(0, 0), (1, 0), (0.5, 1)], M_GLASS)
        # Outer white concrete A-frame fascia edges (thick sculptural frame!)
        ab.add_beam(p_l + n_out * 0.12, p_top + n_out * 0.12, 0.58, 0.72, M_WHITE)
        ab.add_beam(p_r + n_out * 0.12, p_top + n_out * 0.12, 0.58, 0.72, M_WHITE)
        ab.add_beam(p_l + n_out * 0.08, p_r + n_out * 0.08, 0.32, 0.38, M_WHITE)
        # 3D White Concrete Triangular-Lattice Betonmasswerk Grid (10 rows x matching columns clipped cleanly to A-frame triangle!)
        rows = 10
        dh = h_apex / rows
        dv = (2.0 * hv) / rows
        for row in range(rows):
            z0 = row * dh
            z1 = (row + 1) * dh
            half0 = hv * (1.0 - z0 / h_apex)
            half1 = hv * (1.0 - z1 / h_apex)
            # Horizontal white concrete bar at z1 (if row < rows - 1)
            if row < rows - 1:
                ab.add_beam(lr.pt(u_face, -half1, y_avg + z1) + n_out * 0.06,
                            lr.pt(u_face,  half1, y_avg + z1) + n_out * 0.06, 0.14, 0.22, M_WHITE)
            # Cells across this row
            ncols = max(1, rows - row)
            for k in range(ncols):
                v0 = -half0 + k * (2.0 * half0 / ncols)
                v1 = -half0 + (k + 1) * (2.0 * half0 / ncols)
                vm = 0.5 * (v0 + v1)
                # Leave clean opening at bottom center for the white-framed dark church portal on front (+u) face!
                if u_face > 0 and row < 2 and abs(vm) < 2.1:
                    continue
                p00 = lr.pt(u_face, v0, y_avg + z0) + n_out * 0.06
                p10 = lr.pt(u_face, v1, y_avg + z0) + n_out * 0.06
                p_up = lr.pt(u_face, vm, y_avg + z1) + n_out * 0.06
                # Alternating vertical + diagonal struts creating Josef Bieling's exact right-triangle Betonmasswerk!
                ab.add_beam(p00, p_up, 0.13, 0.20, M_WHITE)
                ab.add_beam(p10, p_up, 0.13, 0.20, M_WHITE)
                if 0 < k < ncols:
                    p_vtop = lr.pt(u_face, v0, y_avg + min(z1, h_apex * (1.0 - abs(v0) / hv))) + n_out * 0.06
                    ab.add_beam(p00, p_vtop, 0.13, 0.20, M_WHITE)

    # Recessed White-Concrete-Framed Dark Wooden Double Church Portal at Front Base (u=+hu, 1:1 photo!)
    lr.box(ab, hu - 0.15, hu + 0.45, -2.35, 2.35, y_avg - 0.1, y_avg + 3.45, M_WHITE, M_WHITE, 2.0)
    lr.box(ab, hu + 0.05, hu + 0.48, -1.85, 1.85, y_avg - 0.1, y_avg + 3.05, M_DARK, M_DARK, 2.0)

    # 2) LOW WARM GREY-BROWN BRICK CONNECTING WING (Sakristei / Verbindungsgang, 1:1 photo!)
    lr.box(ab, hu - 5.2, hu - 1.2, -16.2, -hv + 1.5, y_base, y_avg + 3.65, M_BRICK_GREY, M_CONC, 3.0)
    # Matching low wing to the left (+v) side (exact detail in 07_wiki_trutzhain_kirche1.jpg!)
    lr.box(ab, hu - 5.2, hu - 1.2, hv - 1.5, hv + 5.5, y_base, y_avg + 3.65, M_BRICK_GREY, M_CONC, 3.0)
    # Small brick heating chimney beside connecting wing (exact detail in photo!)
    lr.box(ab, hu - 4.4, hu - 3.2, -13.6, -12.4, y_avg + 3.5, y_avg + 6.4, M_BRICK_GREY, M_DARK, 1.8)

    # 3) MODERNIST SQUARE CAMPANILE BELL TOWER WITH MATCHING 3D WHITE BETONMASSWERK BELFRY CUBE (1:1 photo!!)
    # Placed at right (-v = -16.8, u = +hu - 0.8) framing the A-frame just like 07_wiki_trutzhain_kirche1.jpg & z18 sat!
    cu, cv = hu - 1.0, -16.4
    cw = 2.15
    y_c_mid = y_avg + 6.65
    y_c_top = y_avg + 12.25
    # Lower half: warm grey-brown clinker brick with twin tiny square slit windows
    lr.box(ab, cu - cw, cu + cw, cv - cw, cv + cw, y_base, y_c_mid, M_BRICK_GREY, M_CONC, 2.8)
    for dv_s in (-0.65, 0.65):
        add_recessed_window(ab, lr, "E", cv + dv_s, y_avg + 2.35, y_avg + 3.05, 0.36, cu + cw, M_DARK, M_DARK, M_DARK, 0.12, fast=True)
    # Upper belfry cube: crisp white concrete corner piers + roof slab + ALL 4 FACES of 3D Betonmasswerk lattice!
    lr.box(ab, cu - cw - 0.14, cu + cw + 0.14, cv - cw - 0.14, cv + cw + 0.14, y_c_mid - 0.12, y_c_mid + 0.18, M_WHITE, M_WHITE, 2.0)
    lr.box(ab, cu - cw - 0.16, cu + cw + 0.16, cv - cw - 0.16, cv + cw + 0.16, y_c_top - 0.18, y_c_top + 0.22, M_WHITE, M_WHITE, 2.0)
    h_cube = y_c_top - y_c_mid - 0.30
    w_cube = 2.0 * cw
    _add_betonmasswerk_rect(ab, lr.pt(cu + cw + 0.04, cv + cw, y_c_mid + 0.15), -lr.ev, lr.ez,  lr.eu, w_cube, h_cube, 4, 4, M_WHITE, M_GLASS, 0.14)
    _add_betonmasswerk_rect(ab, lr.pt(cu - cw - 0.04, cv - cw, y_c_mid + 0.15),  lr.ev, lr.ez, -lr.eu, w_cube, h_cube, 4, 4, M_WHITE, M_GLASS, 0.14)
    _add_betonmasswerk_rect(ab, lr.pt(cu - cw, cv + cw + 0.04, y_c_mid + 0.15),  lr.eu, lr.ez,  lr.ev, w_cube, h_cube, 4, 4, M_WHITE, M_GLASS, 0.14)
    _add_betonmasswerk_rect(ab, lr.pt(cu + cw, cv - cw - 0.04, y_c_mid + 0.15), -lr.eu, lr.ez, -lr.ev, w_cube, h_cube, 4, 4, M_WHITE, M_GLASS, 0.14)
    # Tall slender dark-steel rooftop Latin Cross on Campanile (1:1 photo!)
    cross_b = lr.pt(cu, cv, y_c_top + 0.22)
    ab.add_beam(cross_b, cross_b + Vector((0, 0, 3.85)), 0.12, 0.12, M_DARK)
    ab.add_beam(cross_b - lr.ev * 1.15 + Vector((0, 0, 2.75)), cross_b + lr.ev * 1.15 + Vector((0, 0, 2.75)), 0.12, 0.12, M_DARK)

    # Paved approach walkway + twin round concrete planters + heritage board in front of A-frame (1:1 photo!)
    lr.box(ab, hu + 0.4, hu + 8.5, -2.8, 2.8, y_avg - 0.4, y_avg + 0.08, M_CONC, M_OCHRE, 2.5)
    for vp_c in (-3.6, -6.2):
        ab.add_lathe(lr.pt(hu + 5.8, vp_c, y_avg), [(0.55, 0.0), (0.68, 0.45), (0.62, 0.62), (0.48, 0.62)], 12, M_CONC, 1.5)
    sx, sz = lr.wxz(hu + 5.2, -9.8)
    _add_heritage_board(ab, fr, sx, sz, "sec3", lr.eu, "trutzhain")

    # Village context: up to 38 HVBG Trutzhain post-war village houses (excluding church & campanile < 22m)
    rng = random.Random(10203)
    mask = MASKS[stem]
    cands = [
        o for o in obbs["sec3"]
        if _in_mask(o, mask) and o["area"] >= 26.0
        and math.hypot(o["cx"] - cx, o["cz"] - cz) > 22.0
    ]
    kept = _dedup_obbs(cands, 7.0)[:38]
    for o in kept:
        add_village_house(ab, fr, o, rng, modern_bias=True)

    print(f"[W102-SEC3] Trutzhain: {len(kept)} HVBG village houses + 1964 Maria-Hilf A-Frame Betonmasswerk & Campanile (h=16.2m)")
    return export_w102_glb(ab, mats, "Schwalmstadt_Trutzhain_Wallfahrtskirche", stem)


# ==============================================================================
# SECTOR 4: NEUKIRCHEN-CHRISTERODE — 1627 QUARRY CHAPEL & FACHWERK GABLE (1:1 PHOTO!)
# ==============================================================================
def build_christerode(obbs):
    clear_scene()
    mats = make_w102_materials()
    stem = "neukirchen_christerode_kirche"
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "sec4")
    ab = ArchBuilder()

    # Exact HVBG footprints: (-200.84, 41766.45) 9.7x18.6m, deg=-132.5 + tower (-206.5, 41776.9) -> long axis deg=-42.5 (-u=SW street front!)
    cx, cz, deg = -202.0, 41770.0, -42.5
    lr = LocalRot(fr, cx, cz, deg)
    y_min, _, y_avg = lr.min_max_h(-9.5, 9.5, -5.0, 5.0)
    y_base = y_min - 7.5
    y_eave = y_avg + 5.45
    hu, hv = 8.4, 4.75

    # 1) Medieval Warm Grey-Ochre Quarry-Stone Knuell Chapel Body (16.8 x 9.5m, 1:1 photo!)
    lr.box(ab, -hu, hu, -hv, hv, y_base, y_eave, M_QUARRY_BUF, M_CONC, 3.4)
    _add_corner_quoins(ab, lr, -hu,  hv,  1, -1, y_avg - 0.4, y_eave - 0.1, M_OCHRE, 0.50)
    _add_corner_quoins(ab, lr,  hu,  hv, -1, -1, y_avg - 0.4, y_eave - 0.1, M_OCHRE, 0.50)
    _add_corner_quoins(ab, lr, -hu, -hv,  1,  1, y_avg - 0.4, y_eave - 0.1, M_OCHRE, 0.50)
    _add_corner_quoins(ab, lr,  hu, -hv, -1,  1, y_avg - 0.4, y_eave - 0.1, M_OCHRE, 0.50)

    # Tall round-arched white-mullioned windows along South & North flanks (1:1 photo!)
    for pu in (-4.4, 0.2, 4.8):
        add_recessed_window(ab, lr, "S", pu, y_avg + 1.35, y_avg + 4.45, 1.18, hv, M_OCHRE, M_GLASS, M_OCHRE, 0.22, fast=False, m_mullion=M_WHITE, arched=True)
        add_recessed_window(ab, lr, "N", pu, y_avg + 1.35, y_avg + 4.45, 1.18, -hv, M_OCHRE, M_GLASS, M_OCHRE, 0.22, fast=False, m_mullion=M_WHITE, arched=True)
    # East entrance door + window
    lr.box(ab, hu - 0.04, hu + 0.24, -0.95, 0.95, y_avg - 0.2, y_avg + 2.55, M_OCHRE, M_OCHRE, 2.0)
    lr.box(ab, hu + 0.04, hu + 0.28, -0.68, 0.68, y_avg - 0.2, y_avg + 2.25, M_TIMBER, M_TIMBER, 2.0)

    # THREE SIGNATURE COMMEMORATIVE PALE-SANDSTONE MEMORIAL TABLETS inset symmetrically on front stone wall (u=-hu, 1:1 photo!)
    for pv_m, h_m in ((-2.35, 1.85), (0.0, 2.35), (2.35, 1.85)):
        add_sign_plate(ab, lr.pt(-hu - 0.08, pv_m, y_avg + 1.55), -lr.eu, Vector((0, 0, 1)), 1.25, h_m, "christerode_mem", M_ATLAS, M_OCHRE, 0.08)

    # 2) Dark-Slate Half-Hipped Roof (Krueppelwalmdach) WITH BOLD 3D CRIMSON-BROWN-TIMBER-ON-WHITE FACHWERK FRONT GABLE (1:1 photo!!)
    add_half_hipped_roof(ab, lr, hu, hv, y_eave, 5.25, M_RSLATE, M_WHITE, hip_frac=0.22, hip_in=1.25, overhang=0.46)
    # True 3D crimson-brown timber gable beams + paired wooden loft shutters on front gable (u=-hu, exact detail in 08_wiki_sec4_1.jpg!)
    u_fg = -hu - 0.06
    y_cut = y_eave + 5.25 * 0.78
    # Horizontal sill, mid-beam, upper tie beam
    ab.add_beam(lr.pt(u_fg, -hv, y_eave + 0.08), lr.pt(u_fg, hv, y_eave + 0.08), 0.18, 0.18, M_CRIMSON)
    ab.add_beam(lr.pt(u_fg, -hv * 0.68, y_eave + 1.72), lr.pt(u_fg, hv * 0.68, y_eave + 1.72), 0.16, 0.16, M_CRIMSON)
    ab.add_beam(lr.pt(u_fg, -hv * 0.38, y_eave + 3.25), lr.pt(u_fg, hv * 0.38, y_eave + 3.25), 0.16, 0.16, M_CRIMSON)
    # Vertical studs + diagonal gable braces
    for pv, ht in ((-3.0, 1.72), (-1.2, 3.25), (1.2, 3.25), (3.0, 1.72)):
        ab.add_beam(lr.pt(u_fg, pv, y_eave + 0.08), lr.pt(u_fg, pv, y_eave + ht), 0.15, 0.15, M_CRIMSON)
    ab.add_beam(lr.pt(u_fg, 0.0, y_eave + 3.25), lr.pt(u_fg, 0.0, y_cut), 0.15, 0.15, M_CRIMSON)
    ab.add_beam(lr.pt(u_fg, -3.0, y_eave + 0.10), lr.pt(u_fg, -1.2, y_eave + 1.70), 0.14, 0.14, M_CRIMSON)
    ab.add_beam(lr.pt(u_fg,  3.0, y_eave + 0.10), lr.pt(u_fg,  1.2, y_eave + 1.70), 0.14, 0.14, M_CRIMSON)
    # Paired wooden loft shutters centered in front Fachwerk gable!
    lr.box(ab, -hu - 0.18, -hu + 0.02, -0.95, 0.95, y_eave + 1.78, y_eave + 3.18, M_TIMBER, M_TIMBER, 1.5)
    ab.add_beam(lr.pt(u_fg - 0.12, 0.0, y_eave + 1.78), lr.pt(u_fg - 0.12, 0.0, y_eave + 3.18), 0.06, 0.06, M_DARK)

    # 3) 1627 SIX-SIDED DARK-SLATE DACHREITER WITH WELSCHE HAUBE & WEATHERCOCK (1:1 photo, h=17.4m!)
    tu = -3.4
    tc = lr.pt(tu, 0.0, y_eave + 3.10)
    phase_hex = math.radians(-deg) + math.pi / 6.0
    ab.add_lathe(
        tc,
        [
            (1.62, 0.0), (1.58, 4.45),    # 6-sided dark-slate shaft!
            (1.86, 4.62), (1.82, 4.82),   # projecting cornice
            (1.74, 5.15), (1.52, 5.85), (1.02, 6.55), (0.45, 7.10), (0.07, 7.45),  # bulbous 6-sided Welsche Haube!
        ],
        6, M_RSLATE, 2.6, smooth=False, phase=phase_hex
    )
    for k in range(6):
        a = phase_hex + 2 * math.pi * (k + 0.5) / 6.0
        dn = Vector((math.cos(a), math.sin(a), 0.0)).normalized()
        _add_louver_vent(ab, tc + Vector((0, 0, 3.35)) + dn * (1.58 * math.cos(math.pi / 6.0)), dn, 0.68, 1.25, M_DARK, M_DARK, n_slats=5)
    _add_finial(ab, tc + Vector((0, 0, 7.42)), h_rod=1.65, r_orb=0.17, style="weathercock", mat_orb=M_GOLD, mat_rod=M_DARK)

    # Low dry-stone Kirchhofmauer retaining wall wrapping front & flank (1:1 photo!)
    lr.box(ab, -hu - 4.2, -hu - 3.6, -6.2, 6.8, y_min - 4.5, y_avg + 0.85, M_QUARRY_BUF, M_OCHRE, 2.8)
    lr.box(ab, -hu - 4.2, hu + 2.5, 6.2, 6.8, y_min - 4.5, y_avg + 0.85, M_QUARRY_BUF, M_OCHRE, 2.8)

    # Clean EN/DE heritage board on SW street front
    sx, sz = lr.wxz(-hu - 5.2, 4.8)
    _add_heritage_board(ab, fr, sx, sz, "sec4", (-lr.eu + lr.ev).normalized(), "christerode")

    # Village context: up to 38 HVBG Knuell village houses (excluding church < 17m)
    rng = random.Random(10204)
    mask = MASKS[stem]
    cands = [
        o for o in obbs["sec4"]
        if _in_mask(o, mask) and o["area"] >= 26.0
        and math.hypot(o["cx"] - cx, o["cz"] - cz) > 17.5
    ]
    kept = _dedup_obbs(cands, 7.0)[:38]
    for o in kept:
        add_village_house(ab, fr, o, rng)

    print(f"[W102-SEC4] Christerode: {len(kept)} HVBG village houses + 1627 Quarry Chapel & 6-Sided Slate Haube (h=17.6m)")
    return export_w102_glb(ab, mats, "Neukirchen_Christerode_Kirche", stem)


def main():
    obbs = _load_obbs()
    res = [
        build_wattenbach(obbs),
        build_rommerode(obbs),
        build_trutzhain(obbs),
        build_christerode(obbs),
    ]
    tot_tris = sum(r[0] for r in res)
    max_kb = max(r[1] for r in res)
    print(f"\n[WAVE 102 SUMMARY] 4 GLBs exported | total={tot_tris} tris | max={max_kb:.1f} KB")


if __name__ == "__main__":
    main()
