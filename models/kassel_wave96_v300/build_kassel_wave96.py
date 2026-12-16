#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 96 — 4 Museum-Grade 1:1 Wikimedia-Referenced Hesse Village Landmarks (Zero Cyrillic):
  1. neuenstein_muehlbach_kirche.glb     — Medieval Quarry-Stone Church, Buttress, Twin Bronze Bells & Slate Dachreiter
  2. gudensberg_dissen_kirche.glb        — 15th-c. 30.9m Dark Basalt Wehrturm + 1739 Pale-Limestone Octagonal Nave & XP Crown Portal
  3. frankenberg_rengershausen_kirche.glb — 1800 Upper-Eder Slate & Quarry Church with Massive 24.6m Steilpyramide Tower
  4. eschwege_oberduenzebach_kirche.glb  — 1732 Charles du Ry Baroque Stone Saalkirche with 3D Fachwerk Dachreiter

Run under:
  flock /tmp/drivesim_blender.lock nice -n 15 blender --background --python-exit-code 1 --python build_kassel_wave96.py
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

W96_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave96_v300"
sys.path.insert(0, W96_DIR)

from wave96_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_CREAM, M_WHITE, M_LIMESTONE, M_OCHRE, M_REDSAND, M_QUARRY, M_BASALT,
    M_FW_DARK, M_FW_RED, M_RSLATE, M_RCHARCOAL, M_RCLAY, M_RBROWN,
    M_GLASS, M_DARK, M_TIMBER, M_REDBEAM, M_BRONZE, M_GOLD, M_CONC, M_ATLAS,
    terrain_h, clear_scene, make_w96_materials, LocalFrame, LocalRot, ArchBuilder,
    add_sign_plate, add_recessed_window, add_gabled_roof, add_half_hipped_roof,
    add_village_house, export_w96_glb,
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


def _add_corner_quoins(ab, lr, u_corner, v_corner, su, sv, y0, y1, mat, step_h=0.52, alt_mat=None):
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
        ua, ub = min(u0, u1), max(u0, u1)
        va, vb = min(v0, v1), max(v0, v1)
        m = alt_mat if (alt_mat is not None and idx % 2 == 1) else mat
        lr.box(ab, ua, ub, va, vb, y, yt, m, m, 1.8)
        y += step_h
        idx += 1


def _add_arb_window(ab, p_center, normal, right, w, h, m_frame, m_glass, m_sill, m_mullion, depth=0.22):
    n = normal.normalized()
    r = right.normalized()
    u = Vector((0.0, 0.0, 1.0))
    hw, hh = w * 0.5, h * 0.5
    gp = [
        p_center + n * 0.03 - r * hw - u * hh,
        p_center + n * 0.03 + r * hw - u * hh,
        p_center + n * 0.03 + r * hw + u * hh,
        p_center + n * 0.03 - r * hw + u * hh,
    ]
    ab.add_quad(gp[0], gp[1], gp[2], gp[3], [(0, 0), (1, 0), (1, 1), (0, 1)], m_glass)
    out = n * (0.05 + depth * 0.36)
    ab.add_beam(gp[0] + out, gp[3] + out, 0.14, depth * 0.60, m_frame)
    ab.add_beam(gp[1] + out, gp[2] + out, 0.14, depth * 0.60, m_frame)
    ab.add_beam(gp[3] - r * 0.06 + out, gp[2] + r * 0.06 + out, 0.16, depth * 0.66, m_frame)
    ab.add_beam(gp[0] - r * 0.09 + n * (0.07 + depth * 0.44), gp[1] + r * 0.09 + n * (0.07 + depth * 0.44), 0.14, depth * 0.78, m_sill)
    ab.add_beam(p_center + n * 0.055 - u * hh, p_center + n * 0.055 + u * hh, 0.06, 0.06, m_mullion)
    for frac in (-0.38, 0.0, 0.38):
        ab.add_beam(p_center + n * 0.055 - r * hw + u * (hh * frac), p_center + n * 0.055 + r * hw + u * (hh * frac), 0.05, 0.055, m_mullion)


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
                    p_center + n * 0.075 + r * (hw * 0.88) + u * zz, 0.05, 0.07, m_slat)


def _add_finial(ab, base_pt, h_rod=1.60, r_orb=0.20, style="cross", mat_orb=M_GOLD, mat_rod=M_DARK):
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
# SECTOR 1: NEUENSTEIN-MUEHLBACH — MEDIEVAL QUARRY-STONE EV. KIRCHE (1:1 PHOTO)
# ==============================================================================
def build_muehlbach(obbs):
    clear_scene()
    mats = make_w96_materials()
    stem = "neuenstein_muehlbach_kirche"
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "sec1")
    ab = ArchBuilder()

    # Exact HVBG footprints: main nave (11175.4, 35693.0) + east annex (11184.6, 35696.1), axis deg=+1.0
    cx, cz, deg = 11175.8, 35693.2, 1.0
    lr = LocalRot(fr, cx, cz, deg)
    y_min, _, y_avg = lr.min_max_h(-7.5, 11.5, -6.5, 6.5)
    y_base = y_min - 7.5
    y_eave = y_avg + 5.75
    hu, hv = 7.4, 5.4

    # 1) Main Medieval Multicolor Quarry-Stone Hall (u=-7.4..+7.4, v=-5.4..+5.4)
    lr.box(ab, -hu, hu, -hv, hv, y_base, y_eave, M_QUARRY, M_CONC, 3.4)
    # Alternating red & buff sandstone corner quoins (1:1 photo!)
    _add_corner_quoins(ab, lr, -hu,  hv,  1, -1, y_avg - 0.3, y_eave - 0.1, M_REDSAND, 0.52, M_OCHRE)
    _add_corner_quoins(ab, lr,  hu,  hv, -1, -1, y_avg - 0.3, y_eave - 0.1, M_REDSAND, 0.52, M_OCHRE)
    _add_corner_quoins(ab, lr, -hu, -hv,  1,  1, y_avg - 0.3, y_eave - 0.1, M_REDSAND, 0.52, M_OCHRE)
    _add_corner_quoins(ab, lr,  hu, -hv, -1,  1, y_avg - 0.3, y_eave - 0.1, M_REDSAND, 0.52, M_OCHRE)
    # Horizontal sandstone stringcourse belt on South flank (1:1 photo!)
    lr.box(ab, -hu - 0.08, 1.6, hv - 0.04, hv + 0.14, y_avg + 2.25, y_avg + 2.48, M_OCHRE, M_OCHRE, 2.0)

    # Massive stepped medieval sandstone buttress (Strebepfeiler) on South flank (exact signature in 01..03 photos!)
    bu = -1.6
    lr.box(ab, bu - 0.68, bu + 0.68, hv - 0.08, hv + 1.05, y_base, y_avg + 2.45, M_OCHRE, M_OCHRE, 2.2)
    lr.box(ab, bu - 0.54, bu + 0.54, hv - 0.08, hv + 0.82, y_avg + 2.40, y_avg + 4.35, M_REDSAND, M_REDSAND, 2.2)
    # Sloped stone buttress gable cap
    ab.add_quad(lr.pt(bu - 0.58, hv + 0.86, y_avg + 4.32), lr.pt(bu + 0.58, hv + 0.86, y_avg + 4.32),
                lr.pt(bu + 0.58, hv - 0.04, y_avg + 4.95), lr.pt(bu - 0.58, hv - 0.04, y_avg + 4.95),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_OCHRE)

    # Bricked-up Gothic pointed-arch doorway right beside the buttress + two deep-set square sandstone windows!
    lr.box(ab, 0.25, 1.95, hv - 0.04, hv + 0.16, y_avg - 0.1, y_avg + 1.85, M_OCHRE, M_OCHRE, 2.0)
    lr.box(ab, 0.48, 1.72, hv + 0.02, hv + 0.18, y_avg - 0.1, y_avg + 1.65, M_QUARRY, M_QUARRY, 2.0)
    for pu in (-4.1, 0.65):
        add_recessed_window(ab, lr, "S", pu, y_avg + 2.55, y_avg + 3.95, 1.15, hv, M_OCHRE, M_GLASS, M_OCHRE, 0.22, fast=False, m_mullion=M_WHITE)
    for pu in (-3.6, 1.2, 4.4):
        add_recessed_window(ab, lr, "N", pu, y_avg + 2.45, y_avg + 4.05, 1.15, -hv, M_OCHRE, M_GLASS, M_OCHRE, 0.22, fast=False, m_mullion=M_WHITE)

    # 2) Narrower Lower Quarry-Stone East Annex / Choir (u=+7.4..+11.6, v=-3.4..+3.4, exact HVBG 11184.6, 35696.1!)
    lr.box(ab, hu - 0.1, hu + 4.2, -3.4, 3.4, y_base, y_avg + 4.35, M_QUARRY, M_CONC, 3.2)
    _add_corner_quoins(ab, lr, hu + 4.2,  3.4, -1, -1, y_avg - 0.3, y_avg + 4.25, M_REDSAND, 0.50, M_OCHRE)
    _add_corner_quoins(ab, lr, hu + 4.2, -3.4, -1,  1, y_avg - 0.3, y_avg + 4.25, M_REDSAND, 0.50, M_OCHRE)
    add_recessed_window(ab, lr, "E", 0.0, y_avg + 1.75, y_avg + 3.25, 1.05, hu + 4.2, M_OCHRE, M_GLASS, M_OCHRE, 0.20, fast=False, m_mullion=M_WHITE)
    add_gabled_roof(ab, lr, 2.2, 3.4, y_avg + 4.35, 2.55, M_RCHARCOAL, M_QUARRY, overhang=0.36, uc=hu + 2.0, vc=0.0)

    # 3) West Entrance Portal with Timber Canopy (Vordach) + TWO HISTORIC BRONZE BELLS ON STONE PLINTH (1:1 03.jpg!)
    lr.box(ab, -hu - 0.28, -hu + 0.05, -1.15, 1.15, y_avg - 0.2, y_avg + 2.65, M_REDSAND, M_REDSAND, 2.0)
    lr.box(ab, -hu - 0.34, -hu - 0.06, -0.82, 0.82, y_avg - 0.2, y_avg + 2.38, M_TIMBER, M_TIMBER, 2.0)
    # Sloped wooden entrance canopy (Vordach) on brackets
    p_c0 = lr.pt(-hu - 1.35, -1.55, y_avg + 2.65); p_c1 = lr.pt(-hu - 1.35, 1.55, y_avg + 2.65)
    p_c2 = lr.pt(-hu + 0.05, 1.55, y_avg + 3.45);  p_c3 = lr.pt(-hu + 0.05, -1.55, y_avg + 3.45)
    ab.add_quad(p_c0, p_c1, p_c2, p_c3, [(0, 0), (1.4, 0), (1.4, 1.0), (0, 1.0)], M_RCHARCOAL)
    for pv in (-1.25, 1.25):
        ab.add_beam(lr.pt(-hu, pv, y_avg + 1.85), lr.pt(-hu - 1.15, pv, y_avg + 2.70), 0.14, 0.14, M_TIMBER)
    # Two historic cast-bronze bells sitting outdoors on a low stone plinth beside the West door (exact detail in 03.jpg!)
    lr.box(ab, -hu - 1.45, -hu - 0.25, -3.55, -1.65, y_avg - 1.2, y_avg + 0.42, M_OCHRE, M_CONC, 2.0)
    for pv_b, sc_b in ((-2.18, 1.0), (-3.05, 0.84)):
        bp = lr.pt(-hu - 0.85, pv_b, y_avg + 0.42)
        ab.add_lathe(bp, [(0.42 * sc_b, 0.0), (0.34 * sc_b, 0.16), (0.26 * sc_b, 0.52), (0.22 * sc_b, 0.78), (0.06 * sc_b, 0.88)],
                     12, M_BRONZE, 1.2, smooth=True)

    # 4) Dark Charcoal-Tile Gable Roof with Dark-Slate Clad Gables (Schiefergiebel, 1:1 photo!)
    add_gabled_roof(ab, lr, hu, hv, y_eave, 4.95, M_RCHARCOAL, M_RSLATE, overhang=0.44)
    # Metal eaves gutter & vertical rainwater downspout on SW corner
    ab.add_beam(lr.pt(-hu - 0.45, hv + 0.44, y_eave - 0.18), lr.pt(hu + 0.45, hv + 0.44, y_eave - 0.18), 0.12, 0.12, M_CONC)
    ab.add_beam(lr.pt(-hu + 0.18, hv + 0.14, y_avg - 0.2), lr.pt(-hu + 0.18, hv + 0.14, y_eave - 0.12), 0.10, 0.10, M_CONC)

    # 5) Square Blue-Grey Slate Dachreiter with Paired Dark Louvers, Crimson Trim Belt & Steep Pyramid Spire (1:1 photo!)
    tu = -2.2
    lr.box(ab, tu - 1.38, tu + 1.38, -1.38, 1.38, y_eave + 2.8, y_eave + 6.95, M_RSLATE, M_RSLATE, 2.6)
    # Signature thin crimson-red cornice trim right under the pyramid spire (exact detail in 01..03 photos!)
    lr.box(ab, tu - 1.50, tu + 1.50, -1.50, 1.50, y_eave + 6.86, y_eave + 7.12, M_REDBEAM, M_REDBEAM, 2.0)
    # Paired dark louvered belfry vents on all 4 cardinal sides
    for ang_deg in (0, 90, 180, 270):
        ar = math.radians(ang_deg)
        dn = (lr.eu * math.cos(ar) + lr.ev * math.sin(ar)).normalized()
        side = Vector((0, 0, 1)).cross(dn).normalized()
        for off in (-0.36, 0.36):
            lp = lr.pt(tu, 0.0, y_eave + 5.95) + dn * 1.37 + side * off
            _add_louver_vent(ab, lp, dn, 0.52, 1.15, M_DARK, M_TIMBER, n_slats=6)
    # Steep 4-sided dark-slate pyramidal spire
    tc = lr.pt(tu, 0.0, y_eave + 7.10)
    ab.add_lathe(tc, [(2.12, 0.0), (1.35, 1.65), (0.68, 3.25), (0.06, 4.65)],
                 4, M_RSLATE, 2.6, smooth=False, phase=math.radians(-deg) + math.pi / 4.0)
    _add_finial(ab, tc + Vector((0, 0, 4.62)), h_rod=1.45, r_orb=0.16, style="cross", mat_orb=M_DARK, mat_rod=M_DARK)

    # 6) Low Dry-Stone Churchyard Retaining Wall & Weathered Wooden Picket Fence (1:1 photo!)
    lr.box(ab, -9.8, 11.8, 7.6, 8.2, y_min - 4.5, y_avg + 0.45, M_QUARRY, M_OCHRE, 2.8)
    for pu_f in [x * 0.55 for x in range(-17, 21)]:
        ab.add_beam(lr.pt(pu_f, 7.90, y_avg + 0.42), lr.pt(pu_f, 7.90, y_avg + 1.38), 0.06, 0.06, M_TIMBER)
    ab.add_beam(lr.pt(-9.5, 7.90, y_avg + 1.18), lr.pt(11.4, 7.90, y_avg + 1.18), 0.06, 0.07, M_TIMBER)

    # Clean EN/DE heritage board on SW street front
    sx, sz = lr.wxz(-5.2, 9.4)
    _add_heritage_board(ab, fr, sx, sz, "sec1", lr.ev, "muehlbach")

    # Village context: up to 38 HVBG village houses (excluding church < 17m)
    rng = random.Random(9601)
    mask = MASKS[stem]
    cands = [
        o for o in obbs["sec1"]
        if _in_mask(o, mask) and o["area"] >= 26.0
        and math.hypot(o["cx"] - cx, o["cz"] - cz) > 17.5
    ]
    kept = _dedup_obbs(cands, 7.0)[:38]
    for o in kept:
        add_village_house(ab, fr, o, rng)

    print(f"[W96-SEC1] Muehlbach: {len(kept)} HVBG village houses + Medieval Quarry Ev. Kirche & Twin Bells (h=18.9m)")
    return export_w96_glb(ab, mats, "Neuenstein_Muehlbach_Kirche", stem)


# ==============================================================================
# SECTOR 2: GUDENSBERG-DISSEN — 15TH-C. 30.9M BASALT WEHRTURM + 1739 OCTAGONAL NAVE
# ==============================================================================
def build_dissen(obbs):
    clear_scene()
    mats = make_w96_materials()
    stem = "gudensberg_dissen_kirche"
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "sec2")
    ab = ArchBuilder()

    # Exact HVBG footprints: Tower (338.25, 6535.73, 6.5x6.4m, h=30.9m) + Octagonal Nave (345.47, 6532.05) along deg=-27.0!
    cx, cz, deg = 342.5, 6533.5, -27.0
    lr = LocalRot(fr, cx, cz, deg)
    y_min, _, y_avg = lr.min_max_h(-8.5, 10.5, -7.2, 7.2)
    y_base = y_min - 8.0

    # 1) 15TH-CENTURY 30.9M RUGGED DARK BASALT WEST WEHRTURM (u=-4.8, 6.5 x 6.5m, 1:1 01..03 photos!)
    tu = -4.8
    th = 3.25
    y_t_eave = y_avg + 14.35
    lr.box(ab, tu - th, tu + th, -th, th, y_base, y_t_eave, M_BASALT, M_CONC, 3.4)
    # Sandstone corner quoins on all 4 tower corners
    _add_corner_quoins(ab, lr, tu - th,  th,  1, -1, y_avg - 0.5, y_t_eave - 0.2, M_OCHRE, 0.62)
    _add_corner_quoins(ab, lr, tu + th,  th, -1, -1, y_avg - 0.5, y_t_eave - 0.2, M_OCHRE, 0.62)
    _add_corner_quoins(ab, lr, tu - th, -th,  1,  1, y_avg - 0.5, y_t_eave - 0.2, M_OCHRE, 0.62)
    _add_corner_quoins(ab, lr, tu + th, -th, -1,  1, y_avg - 0.5, y_t_eave - 0.2, M_OCHRE, 0.62)
    # Pointed Gothic lancet belfry openings near top of dark basalt tower shaft (1:1 photo!)
    for face, wc in (("S", th), ("N", -th), ("W", tu - th), ("E", tu + th)):
        pos_w = tu if face in ("S", "N") else 0.0
        add_recessed_window(ab, lr, face, pos_w, y_t_eave - 3.35, y_t_eave - 1.15, 0.92, wc, M_OCHRE, M_DARK, M_OCHRE, 0.26, fast=True)
    # Wooden-canopied arched West tower entrance (Vordach, exact detail in 02.jpg!)
    lr.box(ab, tu - th - 0.25, tu - th + 0.05, -1.0, 1.0, y_avg - 0.2, y_avg + 2.55, M_OCHRE, M_OCHRE, 2.0)
    lr.box(ab, tu - th - 0.30, tu - th - 0.06, -0.72, 0.72, y_avg - 0.2, y_avg + 2.25, M_TIMBER, M_TIMBER, 2.0)
    ab.add_quad(lr.pt(tu - th - 1.45, -1.50, y_avg + 2.55), lr.pt(tu - th - 1.45, 1.50, y_avg + 2.55),
                lr.pt(tu - th + 0.05, 1.50, y_avg + 3.65), lr.pt(tu - th + 0.05, -1.50, y_avg + 3.65),
                [(0, 0), (1.3, 0), (1.3, 1.0), (0, 1.0)], M_RSLATE)

    # ICONIC 1740 CURVED SWEEPING CONCAVE DARK-SLATE SPIRE (gebauchter Spitzhelm, y_t_eave .. y_avg+30.9m!!)
    tc = lr.pt(tu, 0.0, y_t_eave - 0.20)
    # Flared square dark-slate skirt transitioning gracefully into sweeping concave octagonal spire (1:1 01..03 photos!)
    phase_sq = math.radians(-deg) + math.pi / 4.0
    ab.add_lathe(
        tc,
        [(4.92, 0.0), (4.55, 0.65), (4.18, 1.65), (3.65, 2.65), (2.82, 3.60)],
        4, M_RSLATE, 3.2, smooth=False, phase=phase_sq
    )
    # Sweeping concave octagonal upper needle spire (total top y_avg + 30.9m matching HVBG 30.9m!)
    ab.add_lathe(
        tc + Vector((0, 0, 2.45)),
        [
            (3.15, 0.0), (2.52, 1.45), (1.92, 3.10), (1.42, 5.10),
            (1.02, 7.35), (0.68, 9.75), (0.38, 12.10), (0.07, 14.30),
        ],
        8, M_RSLATE, 3.0, smooth=False, phase=math.radians(-deg) + math.pi / 8.0
    )
    # Tiny cute slate spire hatch (Gaube) on South/SE belly of the helm (exact detail in 03.jpg!)
    gp_h = tc + lr.ev * 3.10 + Vector((0, 0, 2.35))
    ab.add_beam(gp_h - Vector((0, 0, 0.36)), gp_h + Vector((0, 0, 0.36)), 0.56, 0.44, M_RSLATE)
    ab.add_beam(gp_h + lr.ev * 0.22 - Vector((0, 0, 0.22)), gp_h + lr.ev * 0.22 + Vector((0, 0, 0.22)), 0.26, 0.08, M_DARK)
    _add_finial(ab, tc + Vector((0, 0, 16.72)), h_rod=1.65, r_orb=0.22, style="vane", mat_orb=M_DARK, mat_rod=M_DARK)

    # 2) 1739 PALE-LIMESTONE OCTAGONAL BAROQUE QUERBAU NAVE (u=+3.2, radius=6.6m, 1:1 01 & 03 photos!!)
    nc = (3.1, 0.0)
    r_oct = 6.65
    y_n_eave = y_avg + 6.45
    oct_pts = []
    for i in range(8):
        ang = math.pi / 8.0 + 2 * math.pi * i / 8.0
        oct_pts.append((nc[0] + r_oct * math.cos(ang), nc[1] + r_oct * math.sin(ang)))
    # Pale-grey dressed limestone octagonal walls + classical pale sandstone eave cornice
    for i in range(8):
        j = (i + 1) % 8
        u0, v0 = oct_pts[i]; u1, v1 = oct_pts[j]
        seg_l = math.hypot(u1 - u0, v1 - v0)
        p0b = lr.pt(u0, v0, y_base);   p1b = lr.pt(u1, v1, y_base)
        p0t = lr.pt(u0, v0, y_n_eave); p1t = lr.pt(u1, v1, y_n_eave)
        ab.add_quad(p1b, p0b, p0t, p1t, [(0, 0), (seg_l / 3.6, 0), (seg_l / 3.6, (y_n_eave - y_base) / 3.6), (0, (y_n_eave - y_base) / 3.6)], M_LIMESTONE)
        ab.add_beam(p0t + Vector((0, 0, -0.10)), p1t + Vector((0, 0, -0.10)), 0.30, 0.26, M_CONC)

    # Tall white-mullioned windows on exposed octagonal facets + MONUMENTAL 1739 XP-CROWN PORTAL on SE facet (i=1)!
    for i in range(8):
        j = (i + 1) % 8
        u0, v0 = oct_pts[i]; u1, v1 = oct_pts[j]
        um, vm = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        # Skip West facet (i=4) where nave joins the 15th-c. tower!
        if um < nc[0] - 4.5:
            continue
        p0 = lr.pt(u0, v0, y_avg + 3.45); p1 = lr.pt(u1, v1, y_avg + 3.45)
        edge = (p0 - p1).normalized()
        out_n = edge.cross(Vector((0, 0, 1))).normalized()
        if out_n.dot(lr.pt(um, vm, y_avg + 3.45) - lr.pt(nc[0], nc[1], y_avg + 3.45)) < 0:
            out_n = -out_n
            edge = -edge
        if i == 1:
            # ICONIC 1739 PORTAL WITH CROWNED CHI-RHO (XP) MONOGRAM PLAQUE (1:1 01 & 03 photos!!)
            c_dr = lr.pt(um, vm, y_avg + 2.85)
            # Outer dressed pale-sandstone portal frame (2.35m wide x 5.2m tall)
            for s in (-1.08, 1.08):
                ab.add_beam(c_dr + out_n * 0.12 + edge * s - Vector((0, 0, 2.75)),
                            c_dr + out_n * 0.12 + edge * s + Vector((0, 0, 2.55)), 0.24, 0.24, M_CONC)
            ab.add_beam(c_dr + out_n * 0.12 - edge * 1.18 + Vector((0, 0, 2.55)),
                        c_dr + out_n * 0.12 + edge * 1.18 + Vector((0, 0, 2.55)), 0.26, 0.26, M_CONC)
            # Dark oak double portal door (lower half)
            dp = [
                lr.pt(um, vm, y_avg + 0.05) + out_n * 0.05 - edge * 0.86,
                lr.pt(um, vm, y_avg + 0.05) + out_n * 0.05 + edge * 0.86,
                lr.pt(um, vm, y_avg + 2.55) + out_n * 0.05 + edge * 0.86,
                lr.pt(um, vm, y_avg + 2.55) + out_n * 0.05 - edge * 0.86,
            ]
            ab.add_quad(dp[0], dp[1], dp[2], dp[3], [(0, 0), (1, 0), (1, 1), (0, 1)], M_TIMBER)
            # Crisp 1739 Crown + Chi-Rho (XP) stone relief plaque directly above the door!
            add_sign_plate(ab, lr.pt(um, vm, y_avg + 3.92) + out_n * 0.06, out_n, Vector((0, 0, 1)), 1.68, 2.18, "dissen_xp", M_ATLAS, M_CONC, 0.06)
        else:
            _add_arb_window(ab, lr.pt(um, vm, y_avg + 3.45), out_n, edge, 1.65, 3.15, M_CONC, M_GLASS, M_CONC, M_WHITE, 0.22)

    # Black/Charcoal Glazed-Tile Octagonal Hipped Roof over the 1739 Nave (1:1 01 & 03 photos!)
    y_n_apex = y_n_eave + 5.65
    apex_pt = lr.pt(nc[0], nc[1], y_n_apex)
    r_ov = r_oct + 0.48
    eave_oct = [lr.pt(nc[0] + r_ov * math.cos(math.pi / 8.0 + 2 * math.pi * i / 8.0),
                      nc[1] + r_ov * math.sin(math.pi / 8.0 + 2 * math.pi * i / 8.0), y_n_eave - 0.14) for i in range(8)]
    for i in range(8):
        j = (i + 1) % 8
        ab.add_tri(eave_oct[j], eave_oct[i], apex_pt, [(0, 0), (1.8, 0), (0.9, 2.4)], M_RCHARCOAL)
    # Red-brick side chimney visible on South roof edge (exact detail in 03.jpg!)
    lr.box(ab, nc[0] + 1.2, nc[0] + 2.1, 4.4, 5.2, y_n_eave - 0.2, y_n_eave + 2.4, M_REDSAND, M_DARK, 1.5)

    # Terraced stone churchyard retaining wall in front of the 1739 portal (1:1 03.jpg!)
    lr.box(ab, -3.5, 11.2, 7.6, 8.3, y_min - 5.5, y_avg + 0.75, M_QUARRY, M_OCHRE, 3.0)

    # Clean EN/DE heritage board on SE approach
    sx, sz = lr.wxz(6.2, 9.6)
    _add_heritage_board(ab, fr, sx, sz, "sec2", lr.ev, "dissen")

    # Village context: up to 38 HVBG Chattengau village houses (excluding church < 18m)
    rng = random.Random(9602)
    mask = MASKS[stem]
    cands = [
        o for o in obbs["sec2"]
        if _in_mask(o, mask) and o["area"] >= 26.0
        and math.hypot(o["cx"] - cx, o["cz"] - cz) > 18.0
    ]
    kept = _dedup_obbs(cands, 7.0)[:38]
    for o in kept:
        add_village_house(ab, fr, o, rng)

    print(f"[W96-SEC2] Dissen: {len(kept)} HVBG village houses + 30.9m Basalt Wehrturm & 1739 Octagonal Nave")
    return export_w96_glb(ab, mats, "Gudensberg_Dissen_Kirche", stem)


# ==============================================================================
# SECTOR 3: FRANKENBERG-RENGERSHAUSEN — 1800 SLATE KIRCHE & 24.6M STEILPYRAMIDE
# ==============================================================================
def build_rengershausen(obbs):
    clear_scene()
    mats = make_w96_materials()
    stem = "frankenberg_rengershausen_kirche"
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "sec3")
    ab = ArchBuilder()

    # Exact HVBG footprints: Tower (-48907.2, 16343.9, 6.2x7.0m, h=24.6m) + Nave (-48895.6, 16342.4, 17.3x8.1m) along deg=-8.6!
    cx, cz, deg = -48899.5, 16343.0, -8.6
    lr = LocalRot(fr, cx, cz, deg)
    y_min, _, y_avg = lr.min_max_h(-12.0, 13.0, -4.6, 4.6)
    y_base = y_min - 8.5

    # 1) MASSIVE 24.6M WEST TOWER WITH GIANT STEEP 4-SIDED SLATE STEILPYRAMIDE (u=-7.8, 6.4x7.0m, 1:1 Lufo photo!)
    tu = -7.8
    thu, thv = 3.25, 3.55
    y_t_eave = y_avg + 11.45
    lr.box(ab, tu - thu, tu + thu, -thv, thv, y_base, y_t_eave, M_BASALT, M_CONC, 3.6)
    # Dressed stone corner quoins on tower
    _add_corner_quoins(ab, lr, tu - thu,  thv,  1, -1, y_avg - 0.5, y_t_eave - 0.2, M_OCHRE, 0.58)
    _add_corner_quoins(ab, lr, tu + thu,  thv, -1, -1, y_avg - 0.5, y_t_eave - 0.2, M_OCHRE, 0.58)
    _add_corner_quoins(ab, lr, tu - thu, -thv,  1,  1, y_avg - 0.5, y_t_eave - 0.2, M_OCHRE, 0.58)
    _add_corner_quoins(ab, lr, tu + thu, -thv, -1,  1, y_avg - 0.5, y_t_eave - 0.2, M_OCHRE, 0.58)
    # Sloped dark-slate entrance porch (Vordach) on West face of tower (clearly visible in Lufo photo!)
    lr.box(ab, tu - thu - 2.0, tu - thu + 0.1, -1.45, 1.45, y_base, y_avg + 3.15, M_BASALT, M_RSLATE, 3.0)
    ab.add_quad(lr.pt(tu - thu - 2.25, -1.65, y_avg + 3.05), lr.pt(tu - thu - 2.25, 1.65, y_avg + 3.05),
                lr.pt(tu - thu + 0.10, 1.65, y_avg + 5.15), lr.pt(tu - thu + 0.10, -1.65, y_avg + 5.15),
                [(0, 0), (1.5, 0), (1.5, 1.2), (0, 1.2)], M_RSLATE)
    lr.box(ab, tu - thu - 2.08, tu - thu - 1.85, -0.82, 0.82, y_avg - 0.2, y_avg + 2.35, M_TIMBER, M_TIMBER, 2.0)

    # Projecting dark-slate tower eave cornice + MASSIVE STEEP 4-SIDED SLATE STEILPYRAMIDE (y_t_eave .. y_avg+24.4m!!)
    lr.box(ab, tu - thu - 0.35, tu + thu + 0.35, -thv - 0.35, thv + 0.35, y_t_eave - 0.15, y_t_eave + 0.20, M_RSLATE, M_RSLATE, 2.8)
    p_sw = lr.pt(tu - thu - 0.45,  thv + 0.45, y_t_eave)
    p_se = lr.pt(tu + thu + 0.45,  thv + 0.45, y_t_eave)
    p_ne = lr.pt(tu + thu + 0.45, -thv - 0.45, y_t_eave)
    p_nw = lr.pt(tu - thu - 0.45, -thv - 0.45, y_t_eave)
    apex_t = lr.pt(tu, 0.0, y_t_eave + 12.85)
    ab.add_tri(p_sw, p_se, apex_t, [(0, 0), (2.8, 0), (1.4, 4.4)], M_RSLATE)
    ab.add_tri(p_se, p_ne, apex_t, [(0, 0), (2.8, 0), (1.4, 4.4)], M_RSLATE)
    ab.add_tri(p_ne, p_nw, apex_t, [(0, 0), (2.8, 0), (1.4, 4.4)], M_RSLATE)
    ab.add_tri(p_nw, p_sw, apex_t, [(0, 0), (2.8, 0), (1.4, 4.4)], M_RSLATE)

    # Signature projecting 3D triangular slate dormers (Dreieckgauben) on the broad pyramid slopes (1:1 Lufo photo!)
    for d_vec, r_vec, half_w in (
        (-lr.eu,  lr.ev, thu),
        ( lr.ev,  lr.eu, thv),
        (-lr.ev, -lr.eu, thv),
    ):
        # Slope surface at h_off=2.6m has radius ~ half_w * (1 - 2.6/12.85) ~ 0.80 * half_w
        r_surf = (half_w + 0.45) * (1.0 - 2.60 / 12.85)
        dp_front = lr.pt(tu, 0.0, y_t_eave + 2.75) + d_vec * (r_surf + 0.48)
        dp_back  = lr.pt(tu, 0.0, y_t_eave + 2.75) + d_vec * (r_surf - 0.55)
        # Dormer side cheeks & base recessed into pyramid
        hw_d, hh_d = 0.68, 0.82
        p_fl = dp_front - r_vec * hw_d - Vector((0, 0, hh_d))
        p_fr = dp_front + r_vec * hw_d - Vector((0, 0, hh_d))
        p_tl = dp_front - r_vec * hw_d + Vector((0, 0, hh_d * 0.45))
        p_tr = dp_front + r_vec * hw_d + Vector((0, 0, hh_d * 0.45))
        p_pk = dp_front + Vector((0, 0, hh_d + 0.65))
        p_bl = dp_back - r_vec * hw_d - Vector((0, 0, hh_d))
        p_br = dp_back + r_vec * hw_d - Vector((0, 0, hh_d))
        p_btl = dp_back - r_vec * hw_d + Vector((0, 0, hh_d * 0.45))
        p_btr = dp_back + r_vec * hw_d + Vector((0, 0, hh_d * 0.45))
        p_bpk = dp_back + Vector((0, 0, hh_d + 0.65))
        ab.add_quad(p_bl, p_fl, p_tl, p_btl, [(0, 0), (1, 0), (1, 1), (0, 1)], M_RSLATE)
        ab.add_quad(p_fr, p_br, p_btr, p_tr, [(0, 0), (1, 0), (1, 1), (0, 1)], M_RSLATE)
        ab.add_quad(p_btl, p_tl, p_pk, p_bpk, [(0, 0), (1, 0), (1, 1), (0, 1)], M_RSLATE)
        ab.add_quad(p_tr, p_btr, p_bpk, p_pk, [(0, 0), (1, 0), (1, 1), (0, 1)], M_RSLATE)
        ab.add_tri(p_tl, p_tr, p_pk, [(0, 0), (1, 0), (0.5, 1)], M_RSLATE)
        ab.add_quad(p_fl, p_fr, p_tr, p_tl, [(0, 0), (1, 0), (1, 1), (0, 1)], M_DARK)
        _add_louver_vent(ab, dp_front - Vector((0, 0, 0.16)), d_vec, 1.08, 1.12, M_DARK, M_TIMBER, n_slats=5)
    _add_finial(ab, apex_t, h_rod=1.55, r_orb=0.20, style="weathercock", mat_orb=M_GOLD, mat_rod=M_DARK)

    # 2) 1800 UPPER-EDER SLATE & QUARRY-STONE NAVE (u=-4.6..+12.4, v=-4.1..+4.1, 17.0x8.2m, 1:1 Lufo photo!)
    nu0, nu1, nv = -4.6, 12.4, 4.15
    y_n_mid = y_avg + 2.85
    y_n_eave = y_avg + 6.45
    lr.box(ab, nu0, nu1, -nv, nv, y_base, y_n_mid, M_BASALT, M_CONC, 3.6)
    lr.box(ab, nu0, nu1, -nv - 0.06, nv + 0.06, y_n_mid - 0.04, y_n_eave, M_RSLATE, M_CONC, 3.4)
    # Horizontal timber/slate stringcourse molding separating lower stone & upper slate cladding
    lr.box(ab, nu0 - 0.05, nu1 + 0.05, -nv - 0.14, nv + 0.14, y_n_mid - 0.08, y_n_mid + 0.12, M_OCHRE, M_OCHRE, 2.5)
    # Two tiers of recessed rectangular windows along South & North nave flanks (1:1 Lufo photo!)
    for pu in (-1.8, 1.6, 5.0, 8.4):
        add_recessed_window(ab, lr, "S", pu, y_avg + 1.05, y_avg + 2.35, 1.05, nv, M_OCHRE, M_GLASS, M_OCHRE, 0.18, fast=False, m_mullion=M_WHITE)
        add_recessed_window(ab, lr, "S", pu, y_avg + 3.55, y_avg + 5.55, 1.12, nv + 0.06, M_WHITE, M_GLASS, M_DARK, 0.18, fast=False, m_mullion=M_WHITE)
        add_recessed_window(ab, lr, "N", pu, y_avg + 1.05, y_avg + 2.35, 1.05, -nv, M_OCHRE, M_GLASS, M_OCHRE, 0.18, fast=False, m_mullion=M_WHITE)
        add_recessed_window(ab, lr, "N", pu, y_avg + 3.55, y_avg + 5.55, 1.12, -nv - 0.06, M_WHITE, M_GLASS, M_DARK, 0.18, fast=False, m_mullion=M_WHITE)
    # East gable windows
    for pv in (-1.7, 1.7):
        add_recessed_window(ab, lr, "E", pv, y_avg + 3.55, y_avg + 5.55, 1.05, nu1, M_WHITE, M_GLASS, M_DARK, 0.18, fast=False, m_mullion=M_WHITE)

    # Steep Dark-Slate Gable Roof over Nave (y_ridge=y_avg+12.85m matching HVBG 13.2m!)
    add_gabled_roof(ab, lr, 0.5 * (nu1 - nu0), nv + 0.06, y_n_eave, 6.35, M_RSLATE, M_RSLATE, overhang=0.45, uc=0.5 * (nu0 + nu1), vc=0.0)

    # Stone churchyard wall along South churchyard slope
    lr.box(ab, -11.5, 13.5, 6.8, 7.4, y_min - 5.0, y_avg + 0.55, M_BASALT, M_OCHRE, 3.0)

    # Clean EN/DE heritage board on SW churchyard apron
    sx, sz = lr.wxz(-2.0, 9.0)
    _add_heritage_board(ab, fr, sx, sz, "sec3", lr.ev, "rengershausen")

    # Village context: up to 38 HVBG Upper-Eder slate & Fachwerk village houses (excluding church < 17m)
    rng = random.Random(9603)
    mask = MASKS[stem]
    cands = [
        o for o in obbs["sec3"]
        if _in_mask(o, mask) and o["area"] >= 26.0
        and math.hypot(o["cx"] - cx, o["cz"] - cz) > 17.5
    ]
    kept = _dedup_obbs(cands, 7.0)[:38]
    for o in kept:
        add_village_house(ab, fr, o, rng, slate_bias=True)

    print(f"[W96-SEC3] Rengershausen: {len(kept)} HVBG village houses + 24.6m Steilpyramide Slate Kirche")
    return export_w96_glb(ab, mats, "Frankenberg_Rengershausen_Kirche", stem)


# ==============================================================================
# SECTOR 4: ESCHWEGE-OBERDUENZEBACH — 1732 CHARLES DU RY BAROQUE KIRCHE
# ==============================================================================
def build_oberduenzebach(obbs):
    clear_scene()
    mats = make_w96_materials()
    stem = "eschwege_oberduenzebach_kirche"
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "sec4")
    ab = ArchBuilder()

    # Exact HVBG footprint: (47159.21, 9401.52) 9.0x15.4m, deg=106.5 -> long 15.4m axis at deg=+16.5 (+u=ESE, -u=WNW, +v=SSW!)
    cx, cz, deg = 47159.2, 9401.5, 16.5
    lr = LocalRot(fr, cx, cz, deg)
    y_min, _, y_avg = lr.min_max_h(-8.0, 8.0, -4.8, 4.8)
    y_base = y_min - 7.5
    y_plinth = y_avg + 1.05
    y_eave = y_avg + 6.55
    hu, hv = 7.7, 4.55

    # 1) 1732 Charles du Ry Baroque Stone Saalkirche (15.4 x 9.1m)
    lr.box(ab, -hu - 0.08, hu + 0.08, -hv - 0.08, hv + 0.08, y_base, y_plinth, M_REDSAND, M_REDSAND, 3.4)
    lr.box(ab, -hu, hu, -hv, hv, y_plinth - 0.05, y_eave, M_CREAM, M_CONC, 4.0)
    # Molded red-sandstone Baroque eave cornice
    lr.box(ab, -hu - 0.16, hu + 0.16, -hv - 0.16, hv + 0.16, y_eave - 0.24, y_eave + 0.04, M_REDSAND, M_REDSAND, 3.0)
    # Bold alternating Red Buntsandstein corner quoins on all 4 corners
    _add_corner_quoins(ab, lr, -hu,  hv,  1, -1, y_plinth, y_eave - 0.22, M_REDSAND, 0.54)
    _add_corner_quoins(ab, lr,  hu,  hv, -1, -1, y_plinth, y_eave - 0.22, M_REDSAND, 0.54)
    _add_corner_quoins(ab, lr, -hu, -hv,  1,  1, y_plinth, y_eave - 0.22, M_REDSAND, 0.54)
    _add_corner_quoins(ab, lr,  hu, -hv, -1,  1, y_plinth, y_eave - 0.22, M_REDSAND, 0.54)

    # Classical Charles du Ry Red-Sandstone Street Portal on SSW Borngasse Flank with ANNO 1732 Inscription Plaque!
    lr.box(ab, -1.42, 1.42, hv - 0.05, hv + 0.32, y_avg - 0.2, y_avg + 4.35, M_REDSAND, M_REDSAND, 2.0)
    lr.box(ab, -0.92, 0.92, hv + 0.05, hv + 0.38, y_avg - 0.2, y_avg + 2.85, M_TIMBER, M_TIMBER, 2.0)
    # Sculpted sandstone pediment cornice + ANNO 1732 CHARLES DU RY plaque right above portal lintel!
    lr.box(ab, -1.65, 1.65, hv - 0.05, hv + 0.48, y_avg + 4.25, y_avg + 4.62, M_REDSAND, M_REDSAND, 2.0)
    add_sign_plate(ab, lr.pt(0.0, hv + 0.35, y_avg + 3.55), lr.ev, Vector((0, 0, 1)), 1.95, 1.15, "du_ry_plaque", M_ATLAS, M_REDSAND, 0.06)

    # Tall arched/rectangular Charles du Ry Baroque windows with red-sandstone surrounds & crisp white sash mullions
    for pu in (-5.2, -2.8, 2.8, 5.2):
        add_recessed_window(ab, lr, "S", pu, y_avg + 1.85, y_avg + 5.45, 1.22, hv, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False, m_mullion=M_WHITE)
    for pu in (-5.0, -1.7, 1.7, 5.0):
        add_recessed_window(ab, lr, "N", pu, y_avg + 1.85, y_avg + 5.45, 1.22, -hv, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False, m_mullion=M_WHITE)
    for pv in (-1.8, 1.8):
        add_recessed_window(ab, lr, "E", pv, y_avg + 1.95, y_avg + 5.35, 1.15, hu, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False, m_mullion=M_WHITE)
        add_recessed_window(ab, lr, "W", pv, y_avg + 1.95, y_avg + 5.35, 1.15, -hu, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False, m_mullion=M_WHITE)

    # 2) Bright Terracotta-Red Clay-Tile Krueppelwalmdach (matches 04_sat_oberduenzebach_church_z18.png 1:1!)
    add_half_hipped_roof(ab, lr, hu, hv, y_eave, 5.45, M_RCLAY, M_CREAM, hip_frac=0.42, hip_in=1.85, overhang=0.46)

    # 3) Signature Exposed 3D Fachwerk West Bell Tower / Dachreiter (u=-4.4, total h=21.8m!)
    tu = -4.4
    tw = 1.65
    y_fw0 = y_eave + 3.45
    y_fw1 = y_eave + 8.15
    # Crisp white plaster tower core + TRUE 3D DARK-OAK FACHWERK FRAMING on all 4 sides!
    lr.box(ab, tu - tw, tu + tw, -tw, tw, y_fw0 - 0.6, y_fw1, M_WHITE, M_CONC, 3.0)
    for vf, vo in ((tw, tw + 0.06), (-tw, -tw - 0.06)):
        for yb in (y_fw0 + 0.15, y_fw0 + 2.35, y_fw1 - 0.12):
            ab.add_beam(lr.pt(tu - tw, vo, yb), lr.pt(tu + tw, vo, yb), 0.16, 0.16, M_TIMBER)
        for pu in (tu - tw + 0.08, tu + tw - 0.08):
            ab.add_beam(lr.pt(pu, vo, y_fw0), lr.pt(pu, vo, y_fw1), 0.16, 0.16, M_TIMBER)
        # Center post only on lower tier so upper belfry louver sits cleanly framed!
        ab.add_beam(lr.pt(tu, vo, y_fw0), lr.pt(tu, vo, y_fw0 + 2.35), 0.16, 0.16, M_TIMBER)
        ab.add_beam(lr.pt(tu - tw + 0.1, vo, y_fw0 + 0.2), lr.pt(tu, vo, y_fw0 + 2.3), 0.14, 0.14, M_TIMBER)
        ab.add_beam(lr.pt(tu + tw - 0.1, vo, y_fw0 + 0.2), lr.pt(tu, vo, y_fw0 + 2.3), 0.14, 0.14, M_TIMBER)
    for uf, uo in ((tu - tw, tu - tw - 0.06), (tu + tw, tu + tw + 0.06)):
        for yb in (y_fw0 + 0.15, y_fw0 + 2.35, y_fw1 - 0.12):
            ab.add_beam(lr.pt(uo, -tw, yb), lr.pt(uo, tw, yb), 0.16, 0.16, M_TIMBER)
        for pv in (-tw + 0.08, tw - 0.08):
            ab.add_beam(lr.pt(uo, pv, y_fw0), lr.pt(uo, pv, y_fw1), 0.16, 0.16, M_TIMBER)
        ab.add_beam(lr.pt(uo, 0.0, y_fw0), lr.pt(uo, 0.0, y_fw0 + 2.35), 0.16, 0.16, M_TIMBER)
        ab.add_beam(lr.pt(uo, -tw + 0.1, y_fw0 + 0.2), lr.pt(uo, 0.0, y_fw0 + 2.3), 0.14, 0.14, M_TIMBER)
        ab.add_beam(lr.pt(uo,  tw - 0.1, y_fw0 + 0.2), lr.pt(uo, 0.0, y_fw0 + 2.3), 0.14, 0.14, M_TIMBER)
    # Dark louvered belfry vents on upper Fachwerk stage
    for ang_deg in (0, 90, 180, 270):
        ar = math.radians(ang_deg)
        dn = (lr.eu * math.cos(ar) + lr.ev * math.sin(ar)).normalized()
        lp = lr.pt(tu, 0.0, y_fw0 + 3.55) + dn * (tw + 0.04)
        _add_louver_vent(ab, lp, dn, 1.02, 1.38, M_TIMBER, M_DARK, n_slats=6)

    # Flared dark-slate cornice + Baroque dark-slate Welsche Haube onion dome & lantern!
    lr.box(ab, tu - tw - 0.25, tu + tw + 0.25, -tw - 0.25, tw + 0.25, y_fw1 - 0.05, y_fw1 + 0.22, M_RSLATE, M_RSLATE, 2.4)
    tc = lr.pt(tu, 0.0, y_fw1 + 0.18)
    phase_oct = math.radians(-deg) + math.pi / 8.0
    ab.add_lathe(
        tc,
        [
            (2.08, 0.0), (2.18, 0.72), (1.96, 1.55), (1.42, 2.25), (0.94, 2.65),
            (0.96, 4.15), (1.14, 4.30), (0.88, 4.85), (0.42, 5.45), (0.07, 5.85),
        ],
        8, M_RSLATE, 2.6, smooth=False, phase=phase_oct
    )
    _add_finial(ab, tc + Vector((0, 0, 5.82)), h_rod=1.55, r_orb=0.20, style="weathercock", mat_orb=M_GOLD, mat_rod=M_DARK)

    # Clean EN/DE heritage board on SSW Borngasse apron
    sx, sz = lr.wxz(4.4, 7.2)
    _add_heritage_board(ab, fr, sx, sz, "sec4", lr.ev, "oberduenzebach")

    # Village context: up to 38 HVBG Werra-Meissner Fachwerk village houses (excluding church < 14.5m)
    rng = random.Random(9604)
    mask = MASKS[stem]
    cands = [
        o for o in obbs["sec4"]
        if _in_mask(o, mask) and o["area"] >= 26.0
        and math.hypot(o["cx"] - cx, o["cz"] - cz) > 14.5
    ]
    kept = _dedup_obbs(cands, 7.0)[:38]
    for o in kept:
        add_village_house(ab, fr, o, rng)

    print(f"[W96-SEC4] Oberduenzebach: {len(kept)} HVBG village houses + 1732 Charles du Ry Baroque Kirche & Fachwerk Tower (h=22.1m)")
    return export_w96_glb(ab, mats, "Eschwege_Oberduenzebach_Kirche", stem)


def main():
    obbs = _load_obbs()
    res = [
        build_muehlbach(obbs),
        build_dissen(obbs),
        build_rengershausen(obbs),
        build_oberduenzebach(obbs),
    ]
    tot_tris = sum(r[0] for r in res)
    max_kb = max(r[1] for r in res)
    print(f"\n[WAVE 96 SUMMARY] 4 GLBs exported | total={tot_tris} tris | max={max_kb:.1f} KB")


if __name__ == "__main__":
    main()
