#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 99 — 4 Museum-Grade 1:1 Wikimedia-Referenced Hesse Village Landmarks (Zero Cyrillic):
  1. wesertal_vernawahlshausen_margarethen.glb — St. Margarethen: Buff Quarry Nave, 2-Tier 3D Fachwerk West Tower, Crimson Louvers & Double Slate Helm
  2. ronshausen_machtlos_fachwerkkirche.glb    — 1851 Neoclassical Quarry-Infill Fachwerkkirche, Arched White Lattice Windows & Slate Octagonal Dachreiter
  3. bsa_dudenrode_kirche.glb                  — 1788 Two-Tier White Baroque Saalkirche, Orange Hipped Roof & Slate Welsche Haube West Tower
  4. hatzfeld_holzhausen_kirche.glb            — 13th-c. (1274) Romanesque Quarry-Stone Church with Recessed Rectangular Choir & Slate Dachreiter

Run under:
  flock /tmp/drivesim_blender.lock nice -n 15 blender --background --python-exit-code 1 --python build_kassel_wave99.py
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

W99_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave99_v300"
sys.path.insert(0, W99_DIR)

from wave99_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_CREAM, M_WHITE, M_OCHRE, M_REDSAND, M_QUARRY_BUF, M_QUARRY_RED, M_BASALT,
    M_FW_DARK, M_FW_RED, M_RSLATE, M_RCLAY, M_RBROWN,
    M_GLASS, M_DARK, M_TIMBER, M_DARKWOOD, M_CRIMSON, M_GOLD, M_CONC, M_ATLAS,
    terrain_h, clear_scene, make_w99_materials, LocalFrame, LocalRot, ArchBuilder,
    add_sign_plate, add_recessed_window, add_gabled_roof, add_hipped_roof,
    add_village_house, export_w99_glb,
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


def _add_finial(ab, base_pt, h_rod=1.60, r_orb=0.20, style="vane", mat_orb=M_GOLD, mat_rod=M_DARK):
    ab.add_textured_cyl(base_pt, base_pt + Vector((0, 0, h_rod)), 0.055, 0.025, 8, mat_rod)
    ab.add_lathe(base_pt + Vector((0, 0, h_rod * 0.34)),
                 [(0.01, -r_orb), (r_orb * 0.85, -r_orb * 0.5), (r_orb, 0.0), (r_orb * 0.85, r_orb * 0.5), (0.01, r_orb)],
                 10, mat_orb, 1.0, smooth=True)
    if style == "weathercock":
        c_pt = base_pt + Vector((0, 0, h_rod * 0.90))
        ab.add_beam(c_pt + Vector((-0.36, 0, 0)), c_pt + Vector((0.36, 0, 0)), 0.05, 0.14, mat_orb)
        ab.add_beam(c_pt + Vector((0.18, 0, 0.04)), c_pt + Vector((0.34, 0, 0.24)), 0.05, 0.11, mat_orb)
        ab.add_beam(c_pt + Vector((-0.24, 0, 0.02)), c_pt + Vector((-0.44, 0, 0.20)), 0.04, 0.10, mat_orb)
    elif style == "vane":
        c_pt = base_pt + Vector((0, 0, h_rod * 0.86))
        ab.add_beam(c_pt + Vector((-0.10, 0, 0)), c_pt + Vector((0.55, 0, 0)), 0.04, 0.22, mat_rod)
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
# SECTOR 1: WESERTAL-VERNAWAHLSHAUSEN — ST.-MARGARETHEN-KIRCHE (1:1 PHOTO!)
# ==============================================================================
def build_vernawahlshausen(obbs):
    clear_scene()
    mats = make_w99_materials()
    stem = "wesertal_vernawahlshausen_margarethen"
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "sec1")
    ab = ArchBuilder()

    # Exact HVBG footprints: Tower (14916.6, -41634.9, 6.2x4.7m, h=24.6m) + Nave (14927.4, -41635.1, 17.2x8.5m, deg=-1.1!)
    cx, cz, deg = 14923.0, -41635.0, -1.1
    lr = LocalRot(fr, cx, cz, deg)
    y_min, _, y_avg = lr.min_max_h(-9.5, 13.5, -4.6, 4.6)
    y_base = y_min - 7.5

    # 1) MEDIEVAL BUFF QUARRY-STONE NAVE (u=-4.0..+13.0, v=-4.25..+4.25, 17.0x8.5m, 1:1 photo!)
    nu0, nu1, nv = -4.0, 13.0, 4.25
    y_n_eave = y_avg + 5.75
    lr.box(ab, nu0, nu1, -nv, nv, y_base, y_n_eave, M_QUARRY_BUF, M_CONC, 3.6)
    # Bold red Buntsandstein corner quoins on nave corners (1:1 photo!)
    _add_corner_quoins(ab, lr, nu0,  nv,  1, -1, y_avg - 0.3, y_n_eave - 0.1, M_REDSAND, 0.50)
    _add_corner_quoins(ab, lr, nu1,  nv, -1, -1, y_avg - 0.3, y_n_eave - 0.1, M_REDSAND, 0.50)
    _add_corner_quoins(ab, lr, nu1, -nv, -1,  1, y_avg - 0.3, y_n_eave - 0.1, M_REDSAND, 0.50)
    # 3 Tall round-arched windows with red-sandstone surrounds & dark grid glass on South & North flanks (1:1 photo!)
    for pu in (0.6, 4.6, 9.6):
        add_recessed_window(ab, lr, "S", pu, y_avg + 1.55, y_avg + 4.25, 1.38, nv, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False, m_mullion=M_DARK, arched=True)
        add_recessed_window(ab, lr, "N", pu, y_avg + 1.55, y_avg + 4.25, 1.38, -nv, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False, m_mullion=M_DARK, arched=True)
    # Segmental-arch red-sandstone South entrance portal right beside the tower seam (u=-2.4, 1:1 photo!)
    lr.box(ab, -3.28, -1.52, nv - 0.04, nv + 0.24, y_avg - 0.2, y_avg + 2.55, M_REDSAND, M_REDSAND, 2.0)
    lr.box(ab, -2.96, -1.84, nv + 0.04, nv + 0.28, y_avg - 0.2, y_avg + 2.25, M_DARK, M_DARK, 2.0)
    # Vibrant orange-red terracotta clay-tile gable roof over nave (1:1 photo!)
    add_gabled_roof(ab, lr, 0.5 * (nu1 - nu0), nv, y_n_eave, 5.25, M_RCLAY, M_QUARRY_BUF, overhang=0.44, uc=0.5 * (nu0 + nu1), vc=0.0)

    # 2) ICONIC WEST TOWER: STONE BASE + 2-TIER 3D FACHWERK + CRIMSON SHUTTER & CRIMSON LOUVERS + DOUBLE SLATE HELM (h=24.2m!)
    tu = -6.4
    thu, thv = 2.65, 3.15
    y_t_stone = y_avg + 5.55
    y_t_mid   = y_avg + 9.25
    y_t_eave  = y_avg + 12.65
    # Rough buff quarry-stone lower tower stage with 1 red-sandstone arched window (1:1 photo!)
    lr.box(ab, tu - thu, tu + thu, -thv, thv, y_base, y_t_stone, M_QUARRY_BUF, M_CONC, 3.4)
    add_recessed_window(ab, lr, "S", tu, y_avg + 1.65, y_avg + 4.05, 1.25, thv, M_REDSAND, M_GLASS, M_REDSAND, 0.22, fast=False, m_mullion=M_DARK, arched=True)
    add_recessed_window(ab, lr, "N", tu, y_avg + 1.65, y_avg + 4.05, 1.25, -thv, M_REDSAND, M_GLASS, M_REDSAND, 0.22, fast=False, m_mullion=M_DARK, arched=True)

    # Two-storey crisp WHITE-PLASTER core + TRUE 3D DARK-OAK FACHWERK FRAME with V-braces (1:1 photo!)
    lr.box(ab, tu - thu, tu + thu, -thv, thv, y_t_stone - 0.05, y_t_eave, M_WHITE, M_CONC, 3.4)
    for vf, vo in ((thv, thv + 0.06), (-thv, -thv - 0.06)):
        for yb in (y_t_stone + 0.10, y_t_stone + 1.85, y_t_mid, y_t_mid + 1.65, y_t_eave - 0.14):
            ab.add_beam(lr.pt(tu - thu, vo, yb), lr.pt(tu + thu, vo, yb), 0.16, 0.16, M_DARKWOOD)
        posts_u = [tu - thu + 0.08, tu - 1.35, tu, tu + 1.35, tu + thu - 0.08]
        for pu in posts_u:
            ab.add_beam(lr.pt(pu, vo, y_t_stone), lr.pt(pu, vo, y_t_eave), 0.15, 0.15, M_DARKWOOD)
        # Signature V-braces (Streben) in center & flank bays (exact detail in photo!)
        for y0_b, y1_b in ((y_t_stone + 0.12, y_t_mid - 0.05), (y_t_mid + 0.08, y_t_eave - 0.12)):
            ab.add_beam(lr.pt(tu - 1.35, vo, y0_b), lr.pt(tu, vo, y1_b), 0.13, 0.13, M_DARKWOOD)
            ab.add_beam(lr.pt(tu + 1.35, vo, y0_b), lr.pt(tu, vo, y1_b), 0.13, 0.13, M_DARKWOOD)
    # West tower face is weatherboarded/slate-clad on upper edge & Fachwerk
    for uf, uo in ((tu - thu, tu - thu - 0.06), (tu + thu, tu + thu + 0.06)):
        for yb in (y_t_stone + 0.10, y_t_mid, y_t_eave - 0.14):
            ab.add_beam(lr.pt(uo, -thv, yb), lr.pt(uo, thv, yb), 0.16, 0.16, M_DARKWOOD)
        for pv in (-thv + 0.08, -1.1, 1.1, thv - 0.08):
            ab.add_beam(lr.pt(uo, pv, y_t_stone), lr.pt(uo, pv, y_t_eave), 0.15, 0.15, M_DARKWOOD)

    # SIGNATURE BRIGHT CRIMSON-RED SHUTTER on lower Fachwerk floor + TWIN CRIMSON-LOUVERED BELFRY VENTS on upper floor (1:1 photo!!)
    lr.box(ab, tu + 0.18, tu + 1.22, thv - 0.02, thv + 0.14, y_t_stone + 1.88, y_t_mid - 0.08, M_CRIMSON, M_CRIMSON, 1.5)
    for pu_l in (tu - 1.95, tu + 0.68):
        _add_louver_vent(ab, lr.pt(pu_l, thv + 0.02, y_t_mid + 2.42), lr.ev, 0.92, 1.26, M_DARKWOOD, M_CRIMSON, n_slats=6)
        _add_louver_vent(ab, lr.pt(pu_l, -thv - 0.02, y_t_mid + 2.42), -lr.ev, 0.92, 1.26, M_DARKWOOD, M_CRIMSON, n_slats=6)
    _add_louver_vent(ab, lr.pt(tu - thu - 0.02, 0.0, y_t_mid + 2.42), -lr.eu, 1.05, 1.26, M_DARKWOOD, M_CRIMSON, n_slats=6)

    # Crimson-painted overhanging eaves soffit + TWO-TIER DARK-SLATE BAROQUE HELM (1:1 photo, total h=24.2m!)
    lr.box(ab, tu - thu - 0.55, tu + thu + 0.55, -thv - 0.55, thv + 0.55, y_t_eave - 0.25, y_t_eave + 0.10, M_CRIMSON, M_RSLATE, 2.5)
    tc = lr.pt(tu, 0.0, y_t_eave + 0.08)
    phase_sq = math.radians(-deg) + math.pi / 4.0
    # Lower bulbous 4-sided dark-slate mansard/bell tier + crimson recessed shadow neck + concave 4-sided upper peak!
    ab.add_lathe(
        tc,
        [
            (4.65, 0.0), (4.20, 0.45), (3.85, 1.45), (3.45, 2.55), (2.75, 3.45), (2.35, 3.85),
        ],
        4, M_RSLATE, 2.8, smooth=False, phase=phase_sq
    )
    # Recessed crimson soffit collar between the two helm tiers (exact detail in photo!)
    ab.add_lathe(tc + Vector((0, 0, 3.82)), [(2.55, 0.0), (2.55, 0.42), (2.95, 0.52)], 4, M_CRIMSON, 1.8, smooth=False, phase=phase_sq)
    # Upper concave 4-sided dark-slate peak
    ab.add_lathe(
        tc + Vector((0, 0, 4.32)),
        [(3.05, 0.0), (2.15, 0.95), (1.35, 2.20), (0.68, 3.65), (0.08, 5.20)],
        4, M_RSLATE, 2.6, smooth=False, phase=phase_sq
    )
    _add_finial(ab, tc + Vector((0, 0, 9.50)), h_rod=1.95, r_orb=0.22, style="weathercock", mat_orb=M_GOLD, mat_rod=M_DARK)

    # Weathered wooden picket churchyard fence along South front (1:1 photo!)
    lr.box(ab, -9.8, 13.5, 6.4, 6.8, y_min - 4.0, y_avg + 0.35, M_QUARRY_BUF, M_OCHRE, 2.8)
    for pu_f in [x * 0.48 for x in range(-20, 28)]:
        if -3.6 < pu_f < -1.4:
            continue  # Open gate in front of South portal!
        ab.add_beam(lr.pt(pu_f, 6.60, y_avg + 0.30), lr.pt(pu_f, 6.60, y_avg + 1.55), 0.07, 0.06, M_TIMBER)
    ab.add_beam(lr.pt(-9.6, 6.60, y_avg + 1.25), lr.pt(-3.6, 6.60, y_avg + 1.25), 0.06, 0.07, M_TIMBER)
    ab.add_beam(lr.pt(-1.4, 6.60, y_avg + 1.25), lr.pt(13.2, 6.60, y_avg + 1.25), 0.06, 0.07, M_TIMBER)

    # Clean EN/DE heritage board on SE apron
    sx, sz = lr.wxz(6.2, 8.2)
    _add_heritage_board(ab, fr, sx, sz, "sec1", lr.ev, "vernawahlshausen")

    # Village context: up to 38 HVBG Upper-Weser Fachwerk village houses (excluding church < 17m)
    rng = random.Random(9901)
    mask = MASKS[stem]
    cands = [
        o for o in obbs["sec1"]
        if _in_mask(o, mask) and o["area"] >= 26.0
        and math.hypot(o["cx"] - cx, o["cz"] - cz) > 17.5
    ]
    kept = _dedup_obbs(cands, 7.0)[:38]
    for o in kept:
        add_village_house(ab, fr, o, rng)

    print(f"[W99-SEC1] Vernawahlshausen: {len(kept)} HVBG village houses + St. Margarethen-Kirche (h=24.2m)")
    return export_w99_glb(ab, mats, "Wesertal_Vernawahlshausen_Margarethen", stem)


# ==============================================================================
# SECTOR 2: RONSHAUSEN-MACHTLOS — 1851 QUARRY-INFILL FACHWERKKIRCHE (1:1 PHOTO!)
# ==============================================================================
def build_machtlos(obbs):
    clear_scene()
    mats = make_w99_materials()
    stem = "ronshausen_machtlos_fachwerkkirche"
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "sec2")
    ab = ArchBuilder()

    # Exact HVBG footprints: (36224.6, 31303.4) 10.0x7.4m + (36221.4, 31297.6) deg=65.4 -> long axis ~13.8m at deg=+65.4!
    cx, cz, deg = 36223.0, 31301.0, 65.4
    lr = LocalRot(fr, cx, cz, deg)
    y_min, _, y_avg = lr.min_max_h(-7.2, 7.2, -4.0, 4.0)
    y_base = y_min - 7.5
    y_plinth = y_avg + 0.85
    y_eave = y_avg + 5.75
    hu, hv = 6.9, 3.85

    # 1) Pale stone plinth + WARM RED-AND-CREAM QUARRY-STONE-INFILL WALL CORE (M_QUARRY_RED, 1:1 photo!)
    lr.box(ab, -hu - 0.06, hu + 0.06, -hv - 0.06, hv + 0.06, y_base, y_plinth, M_QUARRY_BUF, M_CONC, 3.2)
    lr.box(ab, -hu, hu, -hv, hv, y_plinth - 0.04, y_eave, M_QUARRY_RED, M_CONC, 3.0)

    # TRUE 3D HEAVY DARK-BROWN TIMBER FACHWERK GRID OVER QUARRY-STONE INFILL ON ALL 4 WALLS (1:1 photo!!)
    for vf, vo in ((hv, hv + 0.06), (-hv, -hv - 0.06)):
        for yb in (y_plinth + 0.08, y_plinth + 1.65, y_plinth + 3.25, y_eave - 0.12):
            ab.add_beam(lr.pt(-hu, vo, yb), lr.pt(hu, vo, yb), 0.18, 0.18, M_DARKWOOD)
        for pu in (-hu + 0.08, -5.2, -3.5, -1.75, 0.0, 1.75, 3.5, 5.2, hu - 0.08):
            ab.add_beam(lr.pt(pu, vo, y_plinth), lr.pt(pu, vo, y_eave), 0.17, 0.17, M_DARKWOOD)
        # Heavy corner diagonal braces (Streben)
        ab.add_beam(lr.pt(-hu + 0.10, vo, y_plinth + 0.10), lr.pt(-5.2, vo, y_eave - 0.12), 0.15, 0.15, M_DARKWOOD)
        ab.add_beam(lr.pt( hu - 0.10, vo, y_plinth + 0.10), lr.pt( 5.2, vo, y_eave - 0.12), 0.15, 0.15, M_DARKWOOD)
    for uf, uo in ((-hu, -hu - 0.06), (hu, hu + 0.06)):
        for yb in (y_plinth + 0.08, y_plinth + 1.65, y_plinth + 3.25, y_eave - 0.12):
            ab.add_beam(lr.pt(uo, -hv, yb), lr.pt(uo, hv, yb), 0.18, 0.18, M_DARKWOOD)
        for pv in (-hv + 0.08, -2.15, -1.05, 1.05, 2.15, hv - 0.08):
            ab.add_beam(lr.pt(uo, pv, y_plinth), lr.pt(uo, pv, y_eave), 0.17, 0.17, M_DARKWOOD)
        ab.add_beam(lr.pt(uo, -hv + 0.10, y_plinth + 0.10), lr.pt(uo, -2.15, y_eave - 0.12), 0.15, 0.15, M_DARKWOOD)
        ab.add_beam(lr.pt(uo,  hv - 0.10, y_plinth + 0.10), lr.pt(uo,  2.15, y_eave - 0.12), 0.15, 0.15, M_DARKWOOD)

    # THREE TALL WHITE-FRAMED ROUND-ARCHED NEOCLASSICAL LATTICE WINDOWS ALONG EACH FLANK (1:1 photo!!)
    for pu in (-4.35, -0.85, 2.65):
        add_recessed_window(ab, lr, "S", pu, y_plinth + 0.35, y_eave - 0.55, 1.12, hv + 0.04, M_WHITE, M_GLASS, M_WHITE, 0.18, fast=False, m_mullion=M_WHITE, arched=True)
        add_recessed_window(ab, lr, "N", pu, y_plinth + 0.35, y_eave - 0.55, 1.12, -hv - 0.04, M_WHITE, M_GLASS, M_WHITE, 0.18, fast=False, m_mullion=M_WHITE, arched=True)

    # ICONIC CLASSICAL FRONT GABLE (u=-hu): Portal Door + Wide Arched White Fanlight + Flanking Slim Arched Windows + Gable Window!
    lr.box(ab, -hu - 0.24, -hu + 0.04, -0.92, 0.92, y_avg - 0.15, y_plinth + 2.15, M_DARKWOOD, M_DARKWOOD, 2.0)
    add_recessed_window(ab, lr, "W",  0.0, y_plinth + 2.35, y_eave - 0.70, 1.48, -hu - 0.04, M_WHITE, M_GLASS, M_WHITE, 0.18, fast=False, m_mullion=M_WHITE, arched=True)
    add_recessed_window(ab, lr, "W", -2.35, y_plinth + 0.35, y_eave - 0.55, 0.95, -hu - 0.04, M_WHITE, M_GLASS, M_WHITE, 0.18, fast=False, m_mullion=M_WHITE, arched=True)
    add_recessed_window(ab, lr, "W",  2.35, y_plinth + 0.35, y_eave - 0.55, 0.95, -hu - 0.04, M_WHITE, M_GLASS, M_WHITE, 0.18, fast=False, m_mullion=M_WHITE, arched=True)
    add_recessed_window(ab, lr, "W",  0.0, y_eave + 0.65, y_eave + 2.05, 0.95, -hu - 0.04, M_WHITE, M_GLASS, M_WHITE, 0.16, fast=False, m_mullion=M_WHITE, arched=False)

    # 2) Terracotta-Orange Clay-Tile Gable Roof with Quarry-Infill & 3D Timber Gable Triangles (1:1 photo!)
    add_gabled_roof(ab, lr, hu, hv, y_eave, 3.65, M_RCLAY, M_QUARRY_RED, overhang=0.44)
    # 3D Dark timber gable framing on front gable triangle
    ab.add_beam(lr.pt(-hu - 0.05, -hv, y_eave + 0.05), lr.pt(-hu - 0.05, 0.0, y_eave + 3.65), 0.18, 0.18, M_DARKWOOD)
    ab.add_beam(lr.pt(-hu - 0.05,  hv, y_eave + 0.05), lr.pt(-hu - 0.05, 0.0, y_eave + 3.65), 0.18, 0.18, M_DARKWOOD)
    ab.add_beam(lr.pt(-hu - 0.05, -hv * 0.60, y_eave + 1.45), lr.pt(-hu - 0.05, hv * 0.60, y_eave + 1.45), 0.16, 0.16, M_DARKWOOD)
    for pv_g in (-0.95, 0.95):
        ab.add_beam(lr.pt(-hu - 0.05, pv_g, y_eave), lr.pt(-hu - 0.05, pv_g, y_eave + 2.65), 0.15, 0.15, M_DARKWOOD)

    # 3) Square-Base-to-Octagonal Dark-Slate Dachreiter Ridge Turret (1:1 photo, total h=15.6m matching HVBG 14.9m!)
    tu = -4.25
    lr.box(ab, tu - 1.55, tu + 1.55, -1.55, 1.55, y_eave + 1.85, y_eave + 4.45, M_RSLATE, M_RSLATE, 2.5)
    lr.box(ab, tu - 1.72, tu + 1.72, -1.72, 1.72, y_eave + 4.35, y_eave + 4.62, M_RSLATE, M_RSLATE, 2.5)
    tc = lr.pt(tu, 0.0, y_eave + 4.58)
    phase_oct = math.radians(-deg) + math.pi / 8.0
    ab.add_lathe(
        tc,
        [
            (1.38, 0.0), (1.36, 3.05),    # octagonal dark-slate drum
            (1.62, 3.20), (1.58, 3.36),   # overhanging octagonal eave
            (1.18, 3.85), (0.58, 4.40), (0.06, 4.88),  # low octagonal dark-slate pyramid cap!
        ],
        8, M_RSLATE, 2.5, smooth=False, phase=phase_oct
    )
    # Dark horizontal sound louvers on octagonal drum faces
    for ang_deg in (0, 90, 180, 270):
        ar = math.radians(ang_deg)
        dn = (lr.eu * math.cos(ar) + lr.ev * math.sin(ar)).normalized()
        lp = tc + Vector((0, 0, 1.55)) + dn * 1.28
        _add_louver_vent(ab, lp, dn, 0.66, 0.92, M_DARK, M_DARK, n_slats=4)
    _add_finial(ab, tc + Vector((0, 0, 4.86)), h_rod=1.45, r_orb=0.16, style="vane", mat_orb=M_CONC, mat_rod=M_DARK)

    # Wooden picket churchyard fence along front & flank
    lr.box(ab, -8.5, 6.8, 5.2, 5.65, y_min - 4.0, y_avg + 0.35, M_QUARRY_BUF, M_OCHRE, 2.6)
    for pu_f in [x * 0.45 for x in range(-18, 15)]:
        ab.add_beam(lr.pt(pu_f, 5.42, y_avg + 0.30), lr.pt(pu_f, 5.42, y_avg + 1.38), 0.06, 0.06, M_TIMBER)
    ab.add_beam(lr.pt(-8.2, 5.42, y_avg + 1.15), lr.pt(6.5, 5.42, y_avg + 1.15), 0.06, 0.07, M_TIMBER)

    # Clean EN/DE heritage board on SW front apron
    sx, sz = lr.wxz(-8.8, 5.8)
    _add_heritage_board(ab, fr, sx, sz, "sec2", (-lr.eu + lr.ev).normalized(), "machtlos")

    # Village context: up to 38 HVBG village houses (excluding church < 16m)
    rng = random.Random(9902)
    mask = MASKS[stem]
    cands = [
        o for o in obbs["sec2"]
        if _in_mask(o, mask) and o["area"] >= 26.0
        and math.hypot(o["cx"] - cx, o["cz"] - cz) > 16.0
    ]
    kept = _dedup_obbs(cands, 7.0)[:38]
    for o in kept:
        add_village_house(ab, fr, o, rng)

    print(f"[W99-SEC2] Machtlos: {len(kept)} HVBG village houses + 1851 Quarry-Infill Fachwerkkirche (h=16.6m)")
    return export_w99_glb(ab, mats, "Ronshausen_Machtlos_Fachwerkkirche", stem)


# ==============================================================================
# SECTOR 3: BAD SOODEN-ALLENDORF DUDENRODE — 1788 WHITE BAROQUE KIRCHE (1:1 PHOTO!)
# ==============================================================================
def build_dudenrode(obbs):
    clear_scene()
    mats = make_w99_materials()
    stem = "bsa_dudenrode_kirche"
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "sec3")
    ab = ArchBuilder()

    # Exact HVBG footprints: West Tower (32703.0, -384.0, 5.2x5.0m, h=22.1m) + Nave (32710.7, -385.4, 9.9x10.6m, deg=-8.6!)
    cx, cz, deg = 32708.0, -385.0, -8.6
    lr = LocalRot(fr, cx, cz, deg)
    y_min, _, y_avg = lr.min_max_h(-8.0, 8.0, -5.5, 5.5)
    y_base = y_min - 8.5
    y_plinth = y_avg + 0.85
    y_eave = y_avg + 7.25
    hu, hv = 7.6, 5.25

    # 1) Crisp WHITEWASHED TWO-STOREY 1788 BAROQUE SAALBAU (15.2 x 10.5m, 1:1 photo!)
    lr.box(ab, -hu - 0.06, hu + 0.06, -hv - 0.06, hv + 0.06, y_base, y_plinth, M_BASALT, M_CONC, 3.4)
    lr.box(ab, -hu, hu, -hv, hv, y_plinth - 0.04, y_eave, M_WHITE, M_CONC, 4.0)
    # Pale-grey/sandstone corner quoins (Eckquaderung) on all 4 vertical corners (exact detail in photo!)
    _add_corner_quoins(ab, lr, -hu,  hv,  1, -1, y_plinth, y_eave - 0.15, M_OCHRE, 0.54)
    _add_corner_quoins(ab, lr,  hu,  hv, -1, -1, y_plinth, y_eave - 0.15, M_OCHRE, 0.54)
    _add_corner_quoins(ab, lr, -hu, -hv,  1,  1, y_plinth, y_eave - 0.15, M_OCHRE, 0.54)
    _add_corner_quoins(ab, lr,  hu, -hv, -1,  1, y_plinth, y_eave - 0.15, M_OCHRE, 0.54)

    # TWO DISTINCT TIERS OF 3x2 SEGMENTAL-ARCHED SANDSTONE-FRAMED WINDOWS WITH CRISP WHITE SASHES (1:1 photo!!)
    for pu in (-4.4, 0.0, 4.4):
        # Lower floor + upper gallery floor on South & North flanks
        add_recessed_window(ab, lr, "S", pu, y_avg + 1.55, y_avg + 3.45, 1.18, hv, M_OCHRE, M_GLASS, M_OCHRE, 0.20, fast=False, m_mullion=M_WHITE)
        add_recessed_window(ab, lr, "S", pu, y_avg + 4.35, y_avg + 6.25, 1.18, hv, M_OCHRE, M_GLASS, M_OCHRE, 0.20, fast=False, m_mullion=M_WHITE)
        add_recessed_window(ab, lr, "N", pu, y_avg + 1.55, y_avg + 3.45, 1.18, -hv, M_OCHRE, M_GLASS, M_OCHRE, 0.20, fast=False, m_mullion=M_WHITE)
        add_recessed_window(ab, lr, "N", pu, y_avg + 4.35, y_avg + 6.25, 1.18, -hv, M_OCHRE, M_GLASS, M_OCHRE, 0.20, fast=False, m_mullion=M_WHITE)
    # 2 Window axes on East wall (two tiers matching 07_wiki_sec3_1.jpg 1:1!)
    for pv in (-2.05, 2.05):
        add_recessed_window(ab, lr, "E", pv, y_avg + 1.55, y_avg + 3.45, 1.18, hu, M_OCHRE, M_GLASS, M_OCHRE, 0.20, fast=False, m_mullion=M_WHITE)
        add_recessed_window(ab, lr, "E", pv, y_avg + 4.35, y_avg + 6.25, 1.18, hu, M_OCHRE, M_GLASS, M_OCHRE, 0.20, fast=False, m_mullion=M_WHITE)
    # West sandstone entrance doorway under the inset West tower
    lr.box(ab, -hu - 0.28, -hu + 0.04, -1.15, 1.15, y_avg - 0.2, y_avg + 3.15, M_OCHRE, M_OCHRE, 2.0)
    lr.box(ab, -hu - 0.34, -hu - 0.06, -0.82, 0.82, y_avg - 0.2, y_avg + 2.75, M_DARKWOOD, M_DARKWOOD, 2.0)

    # 2) Bright Orange-Terracotta Clay-Tile Hipped Roof (Walmdach, 1:1 photo!)
    add_hipped_roof(ab, lr, hu, hv, y_eave, 5.35, M_RCLAY, hip_in=3.8, overhang=0.48)

    # 3) INSET WEST DARK-SLATE TOWER: BROAD SQUARE SHAFT -> FLARED SKIRT -> OCTAGONAL LANTERN -> WELSCHE HAUBE (h=22.4m!)
    tu = -4.75
    tw = 2.65
    y_sq0 = y_eave + 2.45
    y_sq1 = y_eave + 7.25
    # Broad square dark-slate lower tower block rising from orange roof (5.3 x 5.3m, 1:1 photo!)
    lr.box(ab, tu - tw, tu + tw, -tw, tw, y_sq0, y_sq1, M_RSLATE, M_RSLATE, 3.0)
    # Small centered dark-framed window on South & North faces of square slate tower block (exact detail in photo!)
    add_recessed_window(ab, lr, "S", tu, y_sq1 - 2.35, y_sq1 - 0.85, 0.78, tw, M_DARK, M_GLASS, M_DARK, 0.14, fast=True)
    add_recessed_window(ab, lr, "N", tu, y_sq1 - 2.35, y_sq1 - 0.85, 0.78, -tw, M_DARK, M_GLASS, M_DARK, 0.14, fast=True)
    # Sweeping flared square-to-octagonal dark-slate transition skirt + tall octagonal lantern + bulbous Welsche Haube!
    tc = lr.pt(tu, 0.0, y_sq1 - 0.05)
    phase_sq = math.radians(-deg) + math.pi / 4.0
    ab.add_lathe(tc, [(4.15, 0.0), (3.15, 0.65), (2.25, 1.35)], 4, M_RSLATE, 2.8, smooth=False, phase=phase_sq)
    phase_oct = math.radians(-deg) + math.pi / 8.0
    ab.add_lathe(
        tc + Vector((0, 0, 1.25)),
        [
            (1.92, 0.0), (1.88, 3.25),    # tall octagonal slate lantern/belfry!
            (2.14, 3.42), (2.10, 3.60),   # cornice
            (1.98, 3.92), (2.06, 4.65), (1.82, 5.45), (1.28, 6.10), (0.64, 6.65), (0.08, 7.25),  # bulbous Welsche Haube!
        ],
        8, M_RSLATE, 2.8, smooth=False, phase=phase_oct
    )
    # Tall dark-framed rectangular lantern windows/louvers on cardinal facets (1:1 photo!)
    for ang_deg in (0, 90, 180, 270):
        ar = math.radians(ang_deg)
        dn = (lr.eu * math.cos(ar) + lr.ev * math.sin(ar)).normalized()
        lp = tc + Vector((0, 0, 2.95)) + dn * 1.78
        _add_louver_vent(ab, lp, dn, 0.88, 2.15, M_DARK, M_DARK, n_slats=7)
    _add_finial(ab, tc + Vector((0, 0, 8.48)), h_rod=1.55, r_orb=0.18, style="vane", mat_orb=M_GOLD, mat_rod=M_DARK)

    # Clean EN/DE heritage board on SE churchyard lawn
    sx, sz = lr.wxz(4.8, 7.8)
    _add_heritage_board(ab, fr, sx, sz, "sec3", lr.ev, "dudenrode")

    # Village context: up to 38 HVBG Meissner Fachwerk village houses (excluding church < 17m)
    rng = random.Random(9903)
    mask = MASKS[stem]
    cands = [
        o for o in obbs["sec3"]
        if _in_mask(o, mask) and o["area"] >= 26.0
        and math.hypot(o["cx"] - cx, o["cz"] - cz) > 17.5
    ]
    kept = _dedup_obbs(cands, 7.0)[:38]
    for o in kept:
        add_village_house(ab, fr, o, rng)

    print(f"[W99-SEC3] Dudenrode: {len(kept)} HVBG village houses + 1788 White Baroque Ev. Kirche (h=24.4m)")
    return export_w99_glb(ab, mats, "BSA_Dudenrode_Kirche", stem)


# ==============================================================================
# SECTOR 4: HATZFELD-HOLZHAUSEN — 1274 ROMANESQUE QUARRY-STONE KIRCHE
# ==============================================================================
def build_holzhausen(obbs):
    clear_scene()
    mats = make_w99_materials()
    stem = "hatzfeld_holzhausen_kirche"
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "sec4")
    ab = ArchBuilder()

    # Exact HVBG footprints: Main nave (-56022.6, 29333.9) 14.8x7.8m, deg=-29.8 + recessed East choir (-56012.9, 29331.0) 5.3x5.9m!
    cx, cz, deg = -56020.0, 29334.0, -29.8
    lr = LocalRot(fr, cx, cz, deg)
    y_min, _, y_avg = lr.min_max_h(-9.5, 11.5, -4.5, 4.5)
    y_base = y_min - 8.5

    # 1) Massive Thick-Walled 13th-c. / Expanded Quarry-Stone Nave (u=-8.5..+5.9, v=-3.9..+3.9, 14.4x7.8m)
    nu0, nu1, nv = -8.5, 5.9, 3.9
    y_n_eave = y_avg + 5.75
    lr.box(ab, nu0, nu1, -nv, nv, y_base, y_n_eave, M_BASALT, M_CONC, 3.4)
    _add_corner_quoins(ab, lr, nu0,  nv,  1, -1, y_avg - 0.5, y_n_eave - 0.1, M_OCHRE, 0.52)
    _add_corner_quoins(ab, lr, nu1,  nv, -1, -1, y_avg - 0.5, y_n_eave - 0.1, M_OCHRE, 0.52)
    _add_corner_quoins(ab, lr, nu0, -nv,  1,  1, y_avg - 0.5, y_n_eave - 0.1, M_OCHRE, 0.52)
    _add_corner_quoins(ab, lr, nu1, -nv, -1,  1, y_avg - 0.5, y_n_eave - 0.1, M_OCHRE, 0.52)

    # Deep-set round-arched windows on South & North flanks + historic North street portal with slate canopy!
    for pu in (-5.4, -1.5, 2.4):
        add_recessed_window(ab, lr, "S", pu, y_avg + 1.85, y_avg + 4.35, 1.15, nv, M_OCHRE, M_GLASS, M_OCHRE, 0.26, fast=False, m_mullion=M_WHITE, arched=True)
    for pu in (-5.4, 2.4):
        add_recessed_window(ab, lr, "N", pu, y_avg + 1.85, y_avg + 4.35, 1.15, -nv, M_OCHRE, M_GLASS, M_OCHRE, 0.26, fast=False, m_mullion=M_WHITE, arched=True)
    # Historic North portal (Albert-Wagner-Strasse) with sandstone arch & slate Vordach
    lr.box(ab, -2.55, -0.45, -nv - 0.28, -nv + 0.04, y_avg - 0.2, y_avg + 2.75, M_OCHRE, M_OCHRE, 2.0)
    lr.box(ab, -2.22, -0.78, -nv - 0.34, -nv - 0.06, y_avg - 0.2, y_avg + 2.45, M_DARKWOOD, M_DARKWOOD, 2.0)
    ab.add_quad(lr.pt(-2.85, -nv - 1.35, y_avg + 2.65), lr.pt(-0.15, -nv - 1.35, y_avg + 2.65),
                lr.pt(-0.15, -nv + 0.05, y_avg + 3.55), lr.pt(-2.85, -nv + 0.05, y_avg + 3.55),
                [(0, 0), (1.3, 0), (1.3, 1.0), (0, 1.0)], M_RSLATE)
    # Steep Dark-Slate Gable Roof over Nave (matching dark slate roof in 04_sat_sec4_z18.png!)
    add_gabled_roof(ab, lr, 0.5 * (nu1 - nu0), nv, y_n_eave, 5.25, M_RSLATE, M_RSLATE, overhang=0.44, uc=0.5 * (nu0 + nu1), vc=0.0)

    # 2) Slightly Narrower Recessed 1274 Romanesque Rectangular East Choir (u=+5.8..+11.4, v=-2.9..+2.9, exact HVBG!)
    cu0, cu1, cv = 5.8, 11.4, 2.95
    y_c_eave = y_avg + 4.65
    lr.box(ab, cu0, cu1, -cv, cv, y_base, y_c_eave, M_BASALT, M_CONC, 3.2)
    _add_corner_quoins(ab, lr, cu1,  cv, -1, -1, y_avg - 0.5, y_c_eave - 0.1, M_OCHRE, 0.48)
    _add_corner_quoins(ab, lr, cu1, -cv, -1,  1, y_avg - 0.5, y_c_eave - 0.1, M_OCHRE, 0.48)
    # Small deep-set Romanesque East choir lancet window (denkmalpflege-hessen.de!) + South choir window
    add_recessed_window(ab, lr, "E", 0.0, y_avg + 2.15, y_avg + 3.65, 0.72, cu1, M_OCHRE, M_GLASS, M_OCHRE, 0.28, fast=False, m_mullion=M_DARK, arched=True)
    add_recessed_window(ab, lr, "S", 8.6, y_avg + 2.05, y_avg + 3.55, 0.85, cv, M_OCHRE, M_GLASS, M_OCHRE, 0.24, fast=False, m_mullion=M_WHITE, arched=True)
    add_gabled_roof(ab, lr, 0.5 * (cu1 - cu0), cv, y_c_eave, 3.85, M_RSLATE, M_BASALT, overhang=0.38, uc=0.5 * (cu0 + cu1), vc=0.0)

    # 3) Slender Upper-Eder Octagonal Dark-Slate Dachreiter Ridge Turret (u=-4.6, total h=18.6m matching HVBG 17.9m!)
    tu = -4.6
    lr.box(ab, tu - 1.35, tu + 1.35, -1.35, 1.35, y_n_eave + 3.2, y_n_eave + 5.65, M_RSLATE, M_RSLATE, 2.6)
    tc = lr.pt(tu, 0.0, y_n_eave + 5.60)
    phase_oct = math.radians(-deg) + math.pi / 8.0
    ab.add_lathe(
        tc,
        [
            (1.38, 0.0), (1.36, 2.85),     # octagonal dark-slate belfry
            (1.62, 3.02), (1.58, 3.20),    # flared cornice
            (1.22, 3.95), (0.76, 5.15), (0.38, 6.45), (0.06, 7.65),  # slender concave dark-slate needle spire!
        ],
        8, M_RSLATE, 2.6, smooth=False, phase=phase_oct
    )
    for ang_deg in (0, 90, 180, 270):
        ar = math.radians(ang_deg)
        dn = (lr.eu * math.cos(ar) + lr.ev * math.sin(ar)).normalized()
        lp = tc + Vector((0, 0, 1.45)) + dn * 1.28
        _add_louver_vent(ab, lp, dn, 0.68, 1.25, M_DARK, M_CONC, n_slats=6)
    _add_finial(ab, tc + Vector((0, 0, 7.62)), h_rod=1.45, r_orb=0.16, style="weathercock", mat_orb=M_GOLD, mat_rod=M_DARK)

    # Low quarry-stone churchyard retaining wall along South/East terrace
    lr.box(ab, -9.8, 12.6, 5.6, 6.2, y_min - 5.0, y_avg + 0.65, M_BASALT, M_OCHRE, 3.0)

    # Clean EN/DE heritage board on SE churchyard apron
    sx, sz = lr.wxz(4.2, 7.8)
    _add_heritage_board(ab, fr, sx, sz, "sec4", lr.ev, "holzhausen")

    # Village context: up to 38 HVBG Upper-Eder dark-slate & Fachwerk houses (excluding church < 16m)
    rng = random.Random(9904)
    mask = MASKS[stem]
    cands = [
        o for o in obbs["sec4"]
        if _in_mask(o, mask) and o["area"] >= 26.0
        and math.hypot(o["cx"] - cx, o["cz"] - cz) > 16.0
    ]
    kept = _dedup_obbs(cands, 7.0)[:38]
    for o in kept:
        add_village_house(ab, fr, o, rng, slate_bias=True)

    print(f"[W99-SEC4] Holzhausen: {len(kept)} HVBG village houses + 1274 Romanesque Quarry-Stone Kirche (h=19.4m)")
    return export_w99_glb(ab, mats, "Hatzfeld_Holzhausen_Kirche", stem)


def main():
    obbs = _load_obbs()
    res = [
        build_vernawahlshausen(obbs),
        build_machtlos(obbs),
        build_dudenrode(obbs),
        build_holzhausen(obbs),
    ]
    tot_tris = sum(r[0] for r in res)
    max_kb = max(r[1] for r in res)
    print(f"\n[WAVE 99 SUMMARY] 4 GLBs exported | total={tot_tris} tris | max={max_kb:.1f} KB")


if __name__ == "__main__":
    main()
