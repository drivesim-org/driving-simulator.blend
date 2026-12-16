#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 109 — 4 Museum-Grade 1:1 Wikimedia-Referenced Hesse Landmarks (Zero Cyrillic):
  1. homberg_cassdorf_kirche.glb          — 14th-c. Basalt Chorturm, Red Quoins, 1824 Flat Silver-Slate Helm & Clay-Red Hipped Nave
  2. ludwigsau_ersrode_kirche.glb         — 1840-1843 Red-Sandstone Rundbogenstil Church & Twin-Arch 24 m Side Tower
  3. borken_grossenenglis_wehrturm.glb    — Triple-Hero 1:1 Ensemble: 14th-c. 24 m Gatehouse Wehrturm + 1608 Old Church + 1686 Linsingen Amtshaus
  4. frankenberg_wangershausen_kirche.glb — 1772/73 Hessian Fachwerk Auferstehungskirche with Dreiseitschluss & Baroque Slate Dachreiter

Run under:
  flock /tmp/drivesim_blender.lock nice -n 15 blender --background --python-exit-code 1 --python build_kassel_wave109.py
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

W109_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave109_v300"
sys.path.insert(0, W109_DIR)

from wave109_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_CREAM, M_WHITE, M_ASHLAR_BUF, M_REDSAND, M_BASALT_RUB, M_QUARRY_MIX, M_QUARRY_GREY,
    M_FW_DARK, M_FW_RED, M_RSLATE, M_SLATE_SILV, M_RCLAY, M_RBROWN,
    M_GLASS, M_DARK, M_TIMBER, M_MINT, M_GOLD, M_CONC, M_ATLAS,
    terrain_h, clear_scene, make_w109_materials, LocalFrame, LocalRot, ArchBuilder,
    add_sign_plate, add_recessed_window, add_gabled_roof, add_hipped_roof, add_half_hipped_roof,
    add_village_house, export_w109_glb,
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


def _add_corner_quoins(ab, lr, u_corner, v_corner, su, sv, y0, y1, mat, step_h=0.54):
    y = y0
    idx = 0
    while y + step_h * 0.6 < y1:
        yt = min(y1, y + step_h - 0.04)
        lu = 0.76 if (idx % 2 == 0) else 0.46
        lv = 0.46 if (idx % 2 == 0) else 0.76
        u0 = u_corner - (0.06 if su > 0 else lu)
        u1 = u_corner + (lu if su > 0 else 0.06)
        v0 = v_corner - (0.06 if sv > 0 else lv)
        v1 = v_corner + (lv if sv > 0 else 0.06)
        lr.box(ab, min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1), y, yt, mat, mat, 1.8)
        y += step_h
        idx += 1


def _add_louver_vent(ab, p_center, normal, w, h, m_frame, m_slat, n_slats=6, arched=False):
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
    ab.add_beam(p0 + out, p3 + out, 0.085, 0.085, m_frame)
    ab.add_beam(p1 + out, p2 + out, 0.085, 0.085, m_frame)
    if arched:
        arch_c = p_center + u * (hh - hw * 0.08)
        for k in range(6):
            a0 = math.pi * k / 6
            a1 = math.pi * (k + 1) / 6
            q0 = arch_c + r * (hw * math.cos(a0)) + u * (hw * 0.58 * math.sin(a0))
            q1 = arch_c + r * (hw * math.cos(a1)) + u * (hw * 0.58 * math.sin(a1))
            ab.add_tri(arch_c + n * 0.04, q0 + n * 0.04, q1 + n * 0.04, [(0.5, 0.5), (1, 0), (1, 1)], M_DARK)
            ab.add_beam(q0 + out, q1 + out, 0.095, 0.09, m_frame)
    else:
        ab.add_beam(p3 + out, p2 + out, 0.095, 0.095, m_frame)
    ab.add_beam(p0 + out, p1 + out, 0.095, 0.095, m_frame)
    for k in range(n_slats):
        t = (k + 0.5) / n_slats
        zz = -hh + t * h
        ab.add_beam(p_center + n * 0.065 - r * (hw - 0.04) + u * zz,
                    p_center + n * 0.065 + r * (hw - 0.04) + u * zz, 0.055, 0.075, m_slat)


def _add_finial_cross(ab, p_base, h_rod=2.1, r_orb=0.22, with_cock=True):
    ab.add_textured_cyl(p_base, p_base + Vector((0, 0, h_rod)), 0.042, 0.022, 8, M_DARK)
    orb_c = p_base + Vector((0, 0, h_rod * 0.40))
    ab.add_lathe(orb_c - Vector((0, 0, r_orb)), [
        (0.02, 0.0), (r_orb * 0.78, r_orb * 0.35), (r_orb, r_orb),
        (r_orb * 0.78, r_orb * 1.65), (0.02, r_orb * 2.0),
    ], 10, M_GOLD, 1.0, smooth=True)
    if with_cock:
        ck_c = p_base + Vector((0, 0, h_rod * 0.88))
        ab.add_beam(ck_c + Vector((-0.36, 0, -0.05)), ck_c + Vector((0.38, 0, 0.05)), 0.08, 0.24, M_GOLD)
        ab.add_beam(ck_c + Vector((0.26, 0, 0.06)), ck_c + Vector((0.42, 0, 0.26)), 0.06, 0.14, M_GOLD)
        ab.add_beam(ck_c + Vector((-0.28, 0, 0.02)), ck_c + Vector((-0.46, 0, 0.22)), 0.06, 0.16, M_GOLD)
    else:
        cr_z = p_base + Vector((0, 0, h_rod * 0.78))
        ab.add_beam(cr_z + Vector((-0.46, 0, 0)), cr_z + Vector((0.46, 0, 0)), 0.07, 0.08, M_GOLD)
        ab.add_beam(p_base + Vector((0, 0, h_rod * 0.56)), p_base + Vector((0, 0, h_rod * 1.08)), 0.07, 0.08, M_GOLD)


def _add_arched_portal(ab, lr, face, pos, wall_coord, y0, w, h, m_frame, m_door=M_TIMBER, depth=0.34, pointed=False, steps=2):
    hw = w * 0.5
    if face == "S":
        c = lr.pt(pos, wall_coord, y0); n = lr.ev; r = lr.eu
    elif face == "N":
        c = lr.pt(pos, wall_coord, y0); n = -lr.ev; r = -lr.eu
    elif face == "E":
        c = lr.pt(wall_coord, pos, y0); n = lr.eu; r = -lr.ev
    else:
        c = lr.pt(wall_coord, pos, y0); n = -lr.eu; r = lr.ev
    u = lr.ez
    h_arch = min(w * 0.52, h * 0.34)
    h_rect = h - h_arch
    p0 = c + n * 0.03 - r * hw
    p1 = c + n * 0.03 + r * hw
    p2 = c + n * 0.03 + r * hw + u * h_rect
    p3 = c + n * 0.03 - r * hw + u * h_rect
    ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], m_door)
    out = n * (0.06 + depth * 0.45)
    ab.add_beam(p0 + out, p3 + out, 0.22, depth * 0.85, m_frame)
    ab.add_beam(p1 + out, p2 + out, 0.22, depth * 0.85, m_frame)
    ab.add_beam(c + n * 0.06, c + n * 0.06 + u * (h - 0.10), 0.05, 0.05, M_DARK)
    c_spr = c + u * h_rect
    segs = 6
    if pointed:
        pts_l, pts_r = [], []
        for k in range(segs + 1):
            t = k / segs
            xl = -hw * ((1 - t) ** 1.32)
            xr = +hw * ((1 - t) ** 1.32)
            z_off = h_arch * math.sin(t * math.pi * 0.5)
            pts_l.append(c_spr + r * xl + u * z_off)
            pts_r.append(c_spr + r * xr + u * z_off)
        for k in range(segs):
            ab.add_tri(c_spr + n * 0.03, pts_l[k] + n * 0.03, pts_l[k + 1] + n * 0.03, [(0.5, 0), (0, 1), (0.5, 1)], m_door)
            ab.add_tri(c_spr + n * 0.03, pts_r[k + 1] + n * 0.03, pts_r[k] + n * 0.03, [(0.5, 0), (0.5, 1), (1, 1)], m_door)
            ab.add_beam(pts_l[k] + out, pts_l[k + 1] + out, 0.24, depth * 0.90, m_frame)
            ab.add_beam(pts_r[k] + out, pts_r[k + 1] + out, 0.24, depth * 0.90, m_frame)
    else:
        for k in range(segs):
            a0 = math.pi * k / segs
            a1 = math.pi * (k + 1) / segs
            q0 = c_spr + r * (hw * math.cos(a0)) + u * (h_arch * math.sin(a0))
            q1 = c_spr + r * (hw * math.cos(a1)) + u * (h_arch * math.sin(a1))
            ab.add_tri(c_spr + n * 0.03, q0 + n * 0.03, q1 + n * 0.03, [(0.5, 0), (0, 1), (1, 1)], m_door)
            ab.add_beam(q0 + out, q1 + out, 0.24, depth * 0.90, m_frame)
    for st in range(steps):
        sd = 0.34 + st * 0.32
        sh = 0.16 * (steps - st)
        ab.add_beam(c + n * (0.12 + sd) - r * (hw + 0.35) + u * (sh * 0.5 - 0.12),
                    c + n * (0.12 + sd) + r * (hw + 0.35) + u * (sh * 0.5 - 0.12), 0.34, sh + 0.24, m_frame)


def _add_square_pyramid_cap(ab, lr, u0, u1, v0, v1, y_base, h_cap, m_roof, overhang=0.38):
    """Exact LocalRot-aligned 4-sided overhanging pyramid roof cap (0.00 deg alignment!)."""
    ou0, ou1 = u0 - overhang, u1 + overhang
    ov0, ov1 = v0 - overhang, v1 + overhang
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    p_sw = lr.pt(ou0, ov1, y_base - 0.10)
    p_se = lr.pt(ou1, ov1, y_base - 0.10)
    p_ne = lr.pt(ou1, ov0, y_base - 0.10)
    p_nw = lr.pt(ou0, ov0, y_base - 0.10)
    apex = lr.pt(uc, vc, y_base + h_cap)
    su = (ou1 - ou0) / 3.4
    sv = (ov1 - ov0) / 3.4
    sh = math.hypot(0.5 * (ov1 - ov0), h_cap) / 3.4
    ab.add_tri(p_sw, p_se, apex, [(0, 0), (su, 0), (su * 0.5, sh)], m_roof)
    ab.add_tri(p_se, p_ne, apex, [(0, 0), (sv, 0), (sv * 0.5, sh)], m_roof)
    ab.add_tri(p_ne, p_nw, apex, [(0, 0), (su, 0), (su * 0.5, sh)], m_roof)
    ab.add_tri(p_nw, p_sw, apex, [(0, 0), (sv, 0), (sv * 0.5, sh)], m_roof)


def _add_polygonal_end(ab, lr, u_start, L_nose, hv, y_bot, y_eave, h_ridge, m_wall, m_roof, m_trim=None, add_win=True, m_win_frame=M_REDSAND, ridge_u=None):
    """Watertight mitered 3-sided polygonal Dreiseitschluss projecting toward +u."""
    u_tip = u_start + L_nose
    v_n = hv * 0.46
    pts2d = [(u_start, +hv), (u_tip, +v_n), (u_tip, -v_n), (u_start, -hv)]
    # Mitered outward roof eaves vertices (zero gaps between hip facets!)
    ov = 0.48
    eave2d = [
        (u_start - 0.05, +(hv + ov)),
        (u_tip + ov * 0.90, +(v_n + ov * 0.55)),
        (u_tip + ov * 0.90, -(v_n + ov * 0.55)),
        (u_start - 0.05, -(hv + ov)),
    ]
    if ridge_u is None:
        ridge_u = u_start
    ridge_pt = lr.pt(ridge_u, 0.0, y_eave + h_ridge)
    # Connect main nave roof ridge cleanly to polygonal apex if ridge_u < u_start
    if ridge_u < u_start - 0.05:
        r_back = lr.pt(ridge_u, 0.0, y_eave + h_ridge)
        r_front = lr.pt(u_start, 0.0, y_eave + h_ridge)
        ab.add_tri(lr.pt(eave2d[0][0], eave2d[0][1], y_eave - 0.18), r_front, r_back, [(0, 0), (1, 1), (0, 1)], m_roof)
        ab.add_tri(r_front, lr.pt(eave2d[3][0], eave2d[3][1], y_eave - 0.18), r_back, [(1, 1), (0, 0), (0, 1)], m_roof)
        ridge_pt = r_front
    for i in range(3):
        u0, v0 = pts2d[i]
        u1, v1 = pts2d[i + 1]
        p00 = lr.pt(u0, v0, y_bot); p10 = lr.pt(u1, v1, y_bot)
        p11 = lr.pt(u1, v1, y_eave); p01 = lr.pt(u0, v0, y_eave)
        seg_l = math.hypot(u1 - u0, v1 - v0)
        ab.add_quad(p00, p10, p11, p01, [(0, 0), (seg_l / 3.8, 0), (seg_l / 3.8, (y_eave - y_bot) / 3.8), (0, (y_eave - y_bot) / 3.8)], m_wall)
        r0 = lr.pt(eave2d[i][0], eave2d[i][1], y_eave - 0.18)
        r1 = lr.pt(eave2d[i + 1][0], eave2d[i + 1][1], y_eave - 0.18)
        ab.add_tri(r0, r1, ridge_pt, [(0, 0), (seg_l / 3.8, 0), (seg_l / 7.6, 2.1)], m_roof)
        if m_trim is not None:
            ab.add_beam(lr.pt(u0, v0, y_bot), lr.pt(u0, v0, y_eave), 0.24, 0.24, m_trim)
        if add_win:
            dx, dv = u1 - u0, v1 - v0
            ln = max(0.01, math.hypot(dx, dv))
            nu_o, nv_o = -dv / ln, dx / ln
            cu, cv = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            wn = (lr.eu * nu_o + lr.ev * nv_o).normalized()
            wr = Vector((0, 0, 1)).cross(wn).normalized()
            wc = lr.pt(cu, cv, y_eave - 2.35)
            hw, hh = min(0.58, seg_l * 0.24), 1.38
            gp = [wc + wn * 0.04 - wr * hw - Vector((0, 0, hh)),
                  wc + wn * 0.04 + wr * hw - Vector((0, 0, hh)),
                  wc + wn * 0.04 + wr * hw + Vector((0, 0, hh)),
                  wc + wn * 0.04 - wr * hw + Vector((0, 0, hh))]
            ab.add_quad(gp[0], gp[1], gp[2], gp[3], [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLASS)
            out = wn * 0.10
            ab.add_beam(gp[0] + out, gp[3] + out, 0.11, 0.13, m_win_frame)
            ab.add_beam(gp[1] + out, gp[2] + out, 0.11, 0.13, m_win_frame)
            ab.add_beam(gp[3] + out, gp[2] + out, 0.12, 0.14, m_win_frame)
            ab.add_beam(gp[0] + out, gp[1] + out, 0.13, 0.16, m_win_frame)
            ab.add_beam(wc + wn * 0.07 - Vector((0, 0, hh)), wc + wn * 0.07 + Vector((0, 0, hh)), 0.05, 0.06, M_WHITE)
            ab.add_beam(wc + wn * 0.07 - wr * hw, wc + wn * 0.07 + wr * hw, 0.05, 0.06, M_WHITE)


# ==============================================================================
# 1. HOMBERG-CASSDORF — 1:1 Wikimedia Ev. Kirche Cassdorf (14th c. / 1824)
# ==============================================================================
def build_cassdorf(obbs_sec1):
    stem = "homberg_cassdorf_kirche"
    zone = "sec1"
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    clear_scene()
    mats = make_w109_materials()
    fr = LocalFrame(ax, az, zone)
    ab = ArchBuilder()

    # Exact 1:1 Wikimedia (05_wiki_sec1_1 & sec1_3) & HVBG footprints:
    #   East Chorturm: (-2248.52, 25571.56)  6.75 x  7.92 m, h = 22.4 m
    #   West Nave:     (-2258.65, 25572.13) 13.62 x 10.74 m, h = 14.3 m, deg = -3.1 (+u = E, +v = S)
    lr = LocalRot(fr, -2253.5, 25571.8, -3.1)
    y_min, _, y0 = lr.min_max_h(-12.5, 9.0, -5.8, 9.5)

    # 1. Massive 14th-c. East Chorturm (u in [+1.6, +8.4], v in [-3.95, +3.95])
    tu0, tu1, tv0, tv1 = 1.6, 8.4, -3.95, 3.95
    tc_u, tc_v = 0.5 * (tu0 + tu1), 0.0
    y_t_stone = y0 + 14.6
    lr.box(ab, tu0, tu1, tv0, tv1, y_min - 6.0, y_t_stone, M_BASALT_RUB, M_RSLATE, 3.6)
    for (uc, vc, su, sv) in ((tu0, tv0, 1, 1), (tu0, tv1, 1, -1), (tu1, tv0, -1, 1), (tu1, tv1, -1, -1)):
        _add_corner_quoins(ab, lr, uc, vc, su, sv, y0 - 0.5, y_t_stone - 0.15, M_REDSAND, 0.56)
    # Horizontal molded stone belt course at mid-height (05_wiki_sec1_1 & sec1_3!)
    lr.box(ab, tu0 - 0.12, tu1 + 0.12, tv0 - 0.12, tv1 + 0.12, y0 + 6.75, y0 + 7.05, M_ASHLAR_BUF, M_ASHLAR_BUF, 2.5)
    # South ground arched window with red-sandstone surround + small medieval slit vents
    add_recessed_window(ab, lr, "S", tc_u, y0 + 1.85, y0 + 4.45, 1.38, tv1, M_REDSAND, M_GLASS, M_REDSAND, 0.24, False, M_WHITE, arched=True)
    for face, wc, pos in (("S", tv1, tc_u), ("E", tu1, 0.0), ("N", tv0, tc_u)):
        add_recessed_window(ab, lr, face, pos, y0 + 9.25, y0 + 10.25, 0.42, wc, M_REDSAND, M_DARK, M_REDSAND, 0.24, True, arched=True)
    # East wall 1756 bricked-up sandstone portal + carved red-sandstone Gothic Crucifixion niche + 2 Baroque gravestones!
    lr.box(ab, tu1 - 0.08, tu1 + 0.22, -1.65, 0.35, y0 - 0.2, y0 + 2.85, M_ASHLAR_BUF, M_REDSAND, 2.2)
    lr.box(ab, tu1 - 0.05, tu1 + 0.28, 0.85, 2.25, y0 + 1.25, y0 + 3.45, M_REDSAND, M_REDSAND, 1.8)
    lr.box(ab, tu1 + 0.24, tu1 + 0.34, 1.15, 1.95, y0 + 1.50, y0 + 3.05, M_DARK, M_DARK, 1.4)
    for gv in (-1.35, 1.55):
        lr.box(ab, tu1 + 0.18, tu1 + 0.46, gv - 0.42, gv + 0.42, y0 - 0.2, y0 + 1.45, M_ASHLAR_BUF, M_ASHLAR_BUF, 1.5)

    # CRISP SQUARE WHITE CLOCK DIALS on S, E, N faces (1:1 from 05_wiki_sec1_1 & sec1_3!)
    add_sign_plate(ab, lr.pt(tc_u, tv1 + 0.02, y0 + 12.25), lr.ev, Vector((0, 0, 1)), 1.65, 1.65, "clock_white", M_ATLAS, M_DARK, 0.08)
    add_sign_plate(ab, lr.pt(tu1 + 0.02, 0.0,  y0 + 12.25), lr.eu, Vector((0, 0, 1)), 1.65, 1.65, "clock_white", M_ATLAS, M_DARK, 0.08)
    add_sign_plate(ab, lr.pt(tc_u, tv0 - 0.02, y0 + 12.25), -lr.ev, Vector((0, 0, 1)), 1.65, 1.65, "clock_white", M_ATLAS, M_DARK, 0.08)

    # 1824 FLAT-TOPPED OCTAGONAL SILVER-GREY SLATE HELM (1:1 from 05_wiki_sec1_1 & sec1_3!)
    lr.box(ab, tu0 - 0.28, tu1 + 0.28, tv0 - 0.28, tv1 + 0.28, y_t_stone - 0.12, y_t_stone + 0.28, M_RSLATE, M_RSLATE, 3.0)
    p_h = lr.pt(tc_u, tc_v, y_t_stone + 0.24)
    # Broad silver-grey octagonal slate belfry (0..3.4 m) + overhanging dark cornice + VERY SHALLOW pyramidal roof (3.4..4.45 m)!
    ab.add_lathe(p_h, [
        (3.05, 0.0), (2.92, 0.20), (2.88, 3.35), (3.18, 3.52),
    ], 8, M_SLATE_SILV, 2.8, smooth=False, phase=math.pi / 8.0)
    ab.add_lathe(p_h + Vector((0, 0, 3.50)), [
        (3.22, 0.0), (1.75, 0.58), (0.14, 1.15),
    ], 8, M_RSLATE, 2.8, smooth=False, phase=math.pi / 8.0)
    r_belf = 2.88 * math.cos(math.pi / 8.0)
    for ang_deg in (90, 0, -90, 180):
        ang = math.radians(ang_deg)
        nv = (lr.eu * math.cos(ang) + lr.ev * math.sin(ang)).normalized()
        _add_louver_vent(ab, p_h + nv * r_belf + Vector((0, 0, 1.78)), nv, 1.08, 1.75, M_DARK, M_DARK, 7, arched=True)
    _add_finial_cross(ab, p_h + Vector((0, 0, 4.55)), h_rod=2.15, r_orb=0.20, with_cock=True)

    # 2. West Dressed Ashlar Nave with BRIGHT ORANGE-RED CLAY-TILE HIPPED ROOF (u in [-12.0, +1.7], v in [-5.35, +5.35])
    nu0, nu1, nv0, nv1 = -12.0, 1.7, -5.35, 5.35
    nc_u = 0.5 * (nu0 + nu1)
    y_eave_n = y0 + 7.2
    h_ridge_n = 5.4
    lr.box(ab, nu0, nu1, nv0, nv1, y_min - 6.0, y_eave_n, M_ASHLAR_BUF, M_RCLAY, 3.8)
    # Bright orange-red clay-tile hipped roof (hipped West end, abutting Chorturm on East!)
    add_hipped_roof(ab, lr, 0.5 * (nu1 - nu0), 5.35, y_eave_n, h_ridge_n, M_RCLAY, hip_in=3.4, overhang=0.46, uc=nc_u, vc=0.0)
    # Tall crisp white-mullioned rectangular windows (05_wiki_sec1_1!) + corner sandstone quoins
    for face, wc in (("S", nv1), ("N", nv0)):
        for wu in (-8.2, -3.2):
            add_recessed_window(ab, lr, face, wu, y0 + 1.85, y0 + 5.85, 1.48, wc, M_ASHLAR_BUF, M_GLASS, M_ASHLAR_BUF, 0.24, False, M_WHITE, arched=False)
    _add_arched_portal(ab, lr, "W", 0.0, nu0, y0 + 0.15, 1.85, 3.05, M_REDSAND, M_TIMBER, 0.34, pointed=False)
    for (uc, vc, su, sv) in ((nu0, nv0, 1, 1), (nu0, nv1, 1, -1)):
        _add_corner_quoins(ab, lr, uc, vc, su, sv, y0 - 0.5, y_eave_n - 0.15, M_ASHLAR_BUF, 0.54)

    # 3. Low Dark-Basalt Churchyard Retaining Wall along South road frontage + Heritage Plaque!
    lr.box(ab, -13.0, 9.5, 9.2, 9.9, y_min - 4.0, y0 + 0.95, M_QUARRY_GREY, M_ASHLAR_BUF, 3.2)
    add_sign_plate(ab, lr.pt(-2.0, 9.94, y0 + 0.72), lr.ev, Vector((0, 0, 1)), 2.55, 1.25, "cassdorf", M_ATLAS, M_DARK, 0.08)

    # 4. Up to 38 deduped Homberg/Schwalm-Eder Fachwerk village houses
    rng = random.Random(10901)
    cands = []
    for o in obbs_sec1:
        if not _in_mask(o, mask) or o["area"] < 26.0:
            continue
        if math.hypot(o["cx"] - (-2253.5), o["cz"] - 25571.8) < 17.5:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.2)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w109_glb(ab, mats, "Homberg_Cassdorf_Kirche", stem)


# ==============================================================================
# 2. LUDWIGSAU-ERSRODE — 1840-1843 Red-Sandstone Rundbogenstil Church & Side Tower
# ==============================================================================
def build_ersrode(obbs_sec2):
    stem = "ludwigsau_ersrode_kirche"
    zone = "sec2"
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    clear_scene()
    mats = make_w109_materials()
    fr = LocalFrame(ax, az, zone)
    ab = ArchBuilder()

    # Exact 1:1 Panorama (06_wiki_ersrode_pano.jpg) & HVBG footprints:
    #   Main Hall:  (13080.01, 30708.17) 21.95 x 11.60 m, deg = -11.8 (+u = ESE, +v = SSW toward Tower!)
    #   S Tower:    (13081.65, 30715.77)  4.70 x  3.97 m, h = 24.1 m (+ low flanking vestibules)
    #   N Bay:      (13078.58, 30701.44)  7.83 x  2.21 m, h = 12.3 m
    lr = LocalRot(fr, 13080.01, 30708.17, -11.8)
    y_min, _, y0 = lr.min_max_h(-11.5, 11.5, -8.5, 11.0)

    # 1. 1840-1843 Red-Sandstone Rundbogenstil Main Hall (u in [-10.9, +10.9], v in [-5.8, +5.8])
    y_eave = y0 + 8.5
    h_ridge = 5.6
    lr.box(ab, -11.05, 11.05, -5.95, 5.95, y_min - 7.5, y0 + 1.35, M_QUARRY_MIX, M_REDSAND, 3.8)
    lr.box(ab, -10.90, 10.90, -5.80, 5.80, y0 + 1.30, y_eave, M_REDSAND, M_RBROWN, 3.8)
    lr.box(ab, -11.08, 11.08, -5.98, 5.98, y_eave - 0.32, y_eave + 0.08, M_ASHLAR_BUF, M_ASHLAR_BUF, 3.0)
    add_hipped_roof(ab, lr, 10.90, 5.80, y_eave, h_ridge, M_RBROWN, hip_in=3.8, overhang=0.48)

    # Rhythmic tall round-arched Rundbogenstil windows along all 4 facades
    for wu in (-8.2, -5.2, 5.2, 8.2):
        add_recessed_window(ab, lr, "S", wu, y0 + 2.35, y0 + 6.95, 1.48, 5.80, M_ASHLAR_BUF, M_GLASS, M_ASHLAR_BUF, 0.24, False, M_WHITE, arched=True)
    for wu in (-8.2, -5.2, 5.2, 8.2):
        add_recessed_window(ab, lr, "N", wu, y0 + 2.35, y0 + 6.95, 1.48, -5.80, M_ASHLAR_BUF, M_GLASS, M_ASHLAR_BUF, 0.24, False, M_WHITE, arched=True)
    for face, wc in (("W", -10.90), ("E", 10.90)):
        for wv in (-2.8, 2.8):
            add_recessed_window(ab, lr, face, wv, y0 + 2.35, y0 + 6.95, 1.42, wc, M_ASHLAR_BUF, M_GLASS, M_ASHLAR_BUF, 0.24, False, M_WHITE, arched=True)
        add_recessed_window(ab, lr, face, 0.0, y0 + 3.40, y0 + 7.15, 1.48, wc, M_ASHLAR_BUF, M_GLASS, M_ASHLAR_BUF, 0.24, False, M_WHITE, arched=True)

    # North Altarorgel Cross-Bay (u in [-3.9, +3.9], v in [-8.0, -5.6])
    lr.box(ab, -3.9, 3.9, -8.0, -5.6, y_min - 6.5, y_eave - 0.5, M_REDSAND, M_RBROWN, 3.6)
    add_gabled_roof(ab, lr, 3.9, 1.4, y_eave - 0.5, 3.6, M_RBROWN, M_REDSAND, 0.38, uc=0.0, vc=-6.8)
    for wu in (-1.6, 1.6):
        add_recessed_window(ab, lr, "N", wu, y0 + 2.55, y0 + 6.65, 1.32, -8.0, M_ASHLAR_BUF, M_GLASS, M_ASHLAR_BUF, 0.22, False, M_WHITE, arched=True)

    # 2. Central Projecting 24.1 m Square Red-Sandstone South Tower (1:1 from 06_wiki_ersrode_pano.jpg!)
    tu0, tu1, tv0, tv1 = -2.65, 2.65, 4.85, 9.85
    tc_u, tc_v = 0.0, 0.5 * (tv0 + tv1)
    y_t_top = y0 + 21.4
    lr.box(ab, tu0 - 0.14, tu1 + 0.14, tv0 - 0.10, tv1 + 0.14, y_min - 7.5, y0 + 1.45, M_QUARRY_MIX, M_REDSAND, 3.6)
    lr.box(ab, tu0, tu1, tv0, tv1, y0 + 1.40, y_t_top, M_REDSAND, M_RSLATE, 3.6)
    # Flanking low neoclassical side stair vestibules matching HVBG (13078.53) & (13084.63)!
    for vu0, vu1 in ((-4.35, -2.55), (2.55, 4.35)):
        lr.box(ab, vu0, vu1, 5.75, 9.45, y_min - 6.5, y0 + 6.2, M_REDSAND, M_RBROWN, 3.4)
        add_hipped_roof(ab, lr, 0.90, 1.85, y0 + 6.2, 1.75, M_RBROWN, 0.5, 0.28, uc=0.5*(vu0+vu1), vc=7.6)
    # Classical sandstone string courses at 9.2 m and 15.8 m
    for cy in (y0 + 9.2, y0 + 15.8, y_t_top - 0.28):
        lr.box(ab, tu0 - 0.18, tu1 + 0.18, tv0 - 0.18, tv1 + 0.18, cy, cy + 0.30, M_ASHLAR_BUF, M_ASHLAR_BUF, 2.6)
    # Grand South Rundbogenstil Entrance Portal + Mid Window + Blue-Gold Clock Dial!
    _add_arched_portal(ab, lr, "S", 0.0, tv1 + 0.04, y0 + 0.15, 2.05, 3.45, M_ASHLAR_BUF, M_TIMBER, 0.38, pointed=False, steps=3)
    add_recessed_window(ab, lr, "S", 0.0, y0 + 5.2, y0 + 7.9, 1.35, tv1, M_ASHLAR_BUF, M_GLASS, M_ASHLAR_BUF, 0.24, False, M_WHITE, arched=True)
    add_sign_plate(ab, lr.pt(0.0, tv1 + 0.04, y0 + 12.8), lr.ev, Vector((0, 0, 1)), 1.75, 1.75, "clock_gold", M_ATLAS, M_DARK, 0.09)
    add_sign_plate(ab, lr.pt(tu1 + 0.04, tc_v, y0 + 12.8), lr.eu, Vector((0, 0, 1)), 1.65, 1.65, "clock_gold", M_ATLAS, M_DARK, 0.09)
    add_sign_plate(ab, lr.pt(tu0 - 0.04, tc_v, y0 + 12.8), -lr.eu, Vector((0, 0, 1)), 1.65, 1.65, "clock_gold", M_ATLAS, M_DARK, 0.09)

    # TWIN TALL ROUND-ARCHED RUNDBOGENSTIL BELFRY OPENINGS SIDE BY SIDE ON ALL 4 FACES (1:1 06_wiki_ersrode_pano.jpg!)
    for face, wc, nv, rv in (
        ("S", tv1, lr.ev, lr.eu),
        ("N", tv0, -lr.ev, -lr.eu),
        ("E", tu1, lr.eu, -lr.ev),
        ("W", tu0, -lr.eu, lr.ev),
    ):
        for off in (-1.02, 1.02):
            if face in ("S", "N"):
                pc = lr.pt(off, wc, y0 + 18.45)
            else:
                pc = lr.pt(wc, tc_v + off, y0 + 18.45)
            _add_louver_vent(ab, pc, nv, 1.05, 3.05, M_ASHLAR_BUF, M_DARK, 10, arched=True)

    # Low overhanging LocalRot-aligned dark-slate pyramid Zeltdach (21.4..24.4 m) + gilded orb & cross!
    _add_square_pyramid_cap(ab, lr, tu0, tu1, tv0, tv1, y_t_top + 0.05, 3.05, M_RSLATE, overhang=0.35)
    _add_finial_cross(ab, lr.pt(tc_u, tc_v, y_t_top + 3.00), h_rod=2.25, r_orb=0.22, with_cock=False)

    # 3. Historic Dressed Red-Sandstone Quader Churchyard Wall (Sandsteinquader!) + Heritage Plaque
    lr.box(ab, -12.0, 12.0, 13.4, 14.2, y_min - 5.0, y0 + 1.25, M_REDSAND, M_ASHLAR_BUF, 3.2)
    add_sign_plate(ab, lr.pt(-5.8, 14.24, y0 + 0.90), lr.ev, Vector((0, 0, 1)), 2.55, 1.25, "ersrode", M_ATLAS, M_DARK, 0.08)

    # 4. Up to 38 deduped Ludwigsau Fachwerk village houses
    rng = random.Random(10902)
    cands = []
    for o in obbs_sec2:
        if not _in_mask(o, mask) or o["area"] < 26.0:
            continue
        if math.hypot(o["cx"] - 13080.5, o["cz"] - 30711.0) < 18.5:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.2)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=8.0)

    return export_w109_glb(ab, mats, "Ludwigsau_Ersrode_Kirche", stem)


# ==============================================================================
# 3. BORKEN-GROSSENENGLIS — TRIPLE-HERO 1:1 ENSEMBLE
#    Hero 1: 14th-c. / 1661 Fortified 24 m Gatehouse Wehrturm (07_wiki_ge_wehrturm.jpg)
#    Hero 2: 1596-1608 Alte Kirche (07_wiki_ge_kirche.jpg)
#    Hero 3: 1686 Amtshaus der Herren von Linsingen (07_wiki_ge_amtshaus.jpg)
# ==============================================================================
def build_grossenenglis(obbs_sec3):
    stem = "borken_grossenenglis_wehrturm"
    zone = "sec3"
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    clear_scene()
    mats = make_w109_materials()
    fr = LocalFrame(ax, az, zone)
    ab = ArchBuilder()

    # --- HERO 1: 14th-c. / 1661 Fortified Gatehouse Wehrturm at (-8922.5, 19663.5) ---
    lrt = LocalRot(fr, -8922.5, 19663.5, 61.5)
    yt_min, _, yt0 = lrt.min_max_h(-4.0, 4.0, -4.0, 4.0)
    tw = 3.35
    y_t_stone = yt0 + 15.2
    # Rugged red-and-grey Bruchstein square shaft with heavy red-sandstone corner quoins (1:1 07_wiki_ge_wehrturm.jpg!)
    lrt.box(ab, -tw, tw, -tw, tw, yt_min - 6.0, y_t_stone, M_QUARRY_MIX, M_SLATE_SILV, 3.6)
    for (uc, vc, su, sv) in ((-tw, -tw, 1, 1), (-tw, tw, 1, -1), (tw, -tw, -1, 1), (tw, tw, -1, -1)):
        _add_corner_quoins(ab, lrt, uc, vc, su, sv, yt0 - 0.5, y_t_stone - 0.2, M_REDSAND, 0.56)

    # Pointed-Arch Gatehouse Passage (Tordurchfahrt) piercing through ground floor (E & W faces)!
    for face, wc in (("E", tw), ("W", -tw)):
        _add_arched_portal(ab, lrt, face, 0.0, wc, yt0 + 0.05, 2.55, 3.85, M_REDSAND, M_DARK, 0.42, pointed=True, steps=0)
    # Stacked medieval sandstone-framed arrow-slit loopholes (07_wiki_ge_wehrturm.jpg!)
    for face, wc in (("S", tw), ("E", tw), ("N", -tw), ("W", -tw)):
        for sy in (yt0 + 6.0, yt0 + 8.6, yt0 + 10.9):
            add_recessed_window(ab, lrt, face, 0.0, sy, sy + 0.92, 0.36, wc, M_REDSAND, M_DARK, M_REDSAND, 0.22, True, arched=True)
    # Stone string course belt at 12.6 m + 4 PROTRUDING CORNER STONE GARGOYLE WATERSPOUTS (Wasserspeier!)
    lrt.box(ab, -tw - 0.14, tw + 0.14, -tw - 0.14, tw + 0.14, yt0 + 12.45, yt0 + 12.75, M_REDSAND, M_REDSAND, 2.5)
    for su in (-1, 1):
        for sv in (-1, 1):
            p0 = lrt.pt(su * tw, sv * tw, yt0 + 12.60)
            out_v = (lrt.eu * su + lrt.ev * sv).normalized()
            ab.add_beam(p0, p0 + out_v * 0.95 - Vector((0, 0, 0.12)), 0.18, 0.22, M_ASHLAR_BUF)

    # 1661 Overhanging Square SILVER-GREY DIAMOND SLATE BELFRY (15.2..20.8 m) — 1:1 07_wiki_ge_wehrturm.jpg!
    sb = tw + 0.16
    y_b_top = yt0 + 20.8
    lrt.box(ab, -sb, sb, -sb, sb, y_t_stone - 0.10, y_b_top, M_SLATE_SILV, M_RSLATE, 3.0)
    # Signature top belfry composition on all 4 faces: [dark louver] (ROUND WHITE CLOCK) [dark louver]!
    for face, wc, nv, rv in (
        ("S", sb, lrt.ev, lrt.eu),
        ("N", -sb, -lrt.ev, -lrt.eu),
        ("E", sb, lrt.eu, -lrt.ev),
        ("W", -sb, -lrt.eu, lrt.ev),
    ):
        pc_c = (lrt.pt(0.0, wc, y_b_top - 1.55) if face in ("S", "N") else lrt.pt(wc, 0.0, y_b_top - 1.55))
        add_sign_plate(ab, pc_c, nv, Vector((0, 0, 1)), 1.52, 1.52, "clock_round", M_ATLAS, M_DARK, 0.07)
        for off_r in (-1.38, 1.38):
            _add_louver_vent(ab, pc_c + rv * off_r, nv, 0.72, 1.48, M_DARK, M_DARK, 7, arched=False)

    # Low overhanging LocalRot-aligned dark-slate pyramid cap (20.8..23.3 m) + gilded ball & ornate weathervane!
    _add_square_pyramid_cap(ab, lrt, -sb, sb, -sb, sb, y_b_top + 0.04, 2.55, M_RSLATE, overhang=0.45)
    _add_finial_cross(ab, lrt.pt(0.0, 0.0, y_b_top + 2.50), h_rod=2.15, r_orb=0.22, with_cock=True)

    # Low stone churchyard wall & double-sided heritage plaque right beside Wehrturm (visible from SE!)
    lrt.box(ab, 3.5, 11.5, 3.4, 3.9, yt_min - 2.0, yt0 + 1.25, M_QUARRY_MIX, M_ASHLAR_BUF, 2.8)
    add_sign_plate(ab, lrt.pt(7.2, 3.36, yt0 + 0.92), -lrt.ev, Vector((0, 0, 1)), 2.55, 1.25, "grossenenglis", M_ATLAS, M_DARK, 0.08)

    # --- HERO 2: 1596-1608 Alte Kirche Grossenenglis (1:1 from 07_wiki_ge_kirche.jpg!) ---
    lrk = LocalRot(fr, -8915.5, 19651.5, 61.1)
    yk_min, _, yk0 = lrk.min_max_h(-7.5, 9.0, -4.5, 4.5)
    y_eave_k = yk0 + 7.4
    lrk.box(ab, -7.2, 5.8, -4.3, 4.3, yk_min - 6.0, y_eave_k, M_QUARRY_MIX, M_RBROWN, 3.6)
    # Main nave roof hipped West, full ridge seamlessly joining watertight polygonal East end at u=+5.7!
    ou_k, ov_k = 6.5 + 0.42, 4.3 + 0.48
    rk_w = lrk.pt(-4.8, 0.0, y_eave_k + 4.4)
    rk_e = lrk.pt(5.7, 0.0, y_eave_k + 4.4)
    pk_sw = lrk.pt(-7.62, +ov_k, y_eave_k - 0.18); pk_se = lrk.pt(5.7, +ov_k, y_eave_k - 0.18)
    pk_ne = lrk.pt(5.7, -ov_k, y_eave_k - 0.18); pk_nw = lrk.pt(-7.62, -ov_k, y_eave_k - 0.18)
    ab.add_quad(pk_sw, pk_se, rk_e, rk_w, [(0, 0), (3.4, 0), (3.4, 1.8), (0, 1.8)], M_RBROWN)
    ab.add_quad(pk_ne, pk_nw, rk_w, rk_e, [(0, 0), (3.4, 0), (3.4, 1.8), (0, 1.8)], M_RBROWN)
    ab.add_tri(pk_nw, pk_sw, rk_w, [(0, 0), (2.2, 0), (1.1, 1.8)], M_RBROWN)
    _add_polygonal_end(ab, lrk, 5.7, 2.6, 4.3, yk_min - 6.0, y_eave_k, 4.4, M_QUARRY_MIX, M_RBROWN, M_REDSAND, True, M_REDSAND, ridge_u=5.7)
    for (uc, vc, su, sv) in ((-7.2, -4.3, 1, 1), (-7.2, 4.3, 1, -1)):
        _add_corner_quoins(ab, lrk, uc, vc, su, sv, yk0 - 0.5, y_eave_k - 0.15, M_REDSAND, 0.54)
    # Tall dramatic red-sandstone-framed white-mullioned windows (07_wiki_ge_kirche.jpg!)
    for face, wc in (("S", 4.3), ("N", -4.3)):
        for wu in (-4.4, -0.4, 3.4):
            add_recessed_window(ab, lrk, face, wu, yk0 + 1.45, yk0 + 6.45, 1.52, wc, M_REDSAND, M_GLASS, M_REDSAND, 0.26, False, M_WHITE, arched=False)

    # --- HERO 3: 1686 Amtshaus der Herren von Linsingen at (-8812.93, 19682.03) (1:1 07_wiki_ge_amtshaus.jpg!) ---
    lra = LocalRot(fr, -8812.93, 19682.03, 44.1)
    ya_min, _, ya0 = lra.min_max_h(-8.2, 8.2, -5.5, 5.5)
    ahu, ahv = 7.9, 5.2
    # Ground floor: weathered buff/mixed rubble stone (0..4.2 m)
    lra.box(ab, -ahu, ahu, -ahv, ahv, ya_min - 6.0, ya0 + 4.2, M_QUARRY_MIX, M_CONC, 3.6)
    # Upper floor: overhanging SILVER-GREY DIAMOND SLATE cladding (4.2..7.6 m)!
    lra.box(ab, -ahu - 0.15, ahu + 0.15, -ahv - 0.15, ahv + 0.15, ya0 + 4.15, ya0 + 7.65, M_SLATE_SILV, M_RSLATE, 3.0)
    add_half_hipped_roof(ab, lra, ahu + 0.15, ahv + 0.15, ya0 + 7.65, 5.8, M_RSLATE, M_SLATE_SILV, 0.36, 1.8, 0.45)
    # Central Silver-Slate Triangular Gabled Zwerchhaus Dormer (07_wiki_ge_amtshaus.jpg!)
    lra.box(ab, -2.55, 2.55, 1.5, ahv + 0.28, ya0 + 7.45, ya0 + 10.35, M_SLATE_SILV, M_RSLATE, 2.8)
    lr_zw = LocalRot(fr, lra.wxz(0.0, ahv - 1.6)[0], lra.wxz(0.0, ahv - 1.6)[1], 44.1 + 90.0)
    add_gabled_roof(ab, lr_zw, 2.0, 2.55, ya0 + 10.35, 2.35, M_RSLATE, M_SLATE_SILV, 0.35)
    for zwu in (-1.05, 1.05):
        add_recessed_window(ab, lra, "S", zwu, ya0 + 8.15, ya0 + 9.95, 1.02, ahv + 0.28, M_MINT, M_GLASS, M_WHITE, 0.16, False, M_WHITE)
    # Ground floor central round-arched red-sandstone portal + double-flight exterior steps + paired mullioned windows!
    _add_arched_portal(ab, lra, "S", 0.0, ahv, ya0 + 0.65, 1.65, 2.75, M_REDSAND, M_TIMBER, 0.30, pointed=False, steps=0)
    lra.box(ab, -2.2, 2.2, ahv, ahv + 1.45, ya_min - 2.0, ya0 + 0.72, M_ASHLAR_BUF, M_ASHLAR_BUF, 2.2)
    for wu in (-5.6, -4.3, -1.9, 1.9, 4.3, 5.6):
        add_recessed_window(ab, lra, "S", wu, ya0 + 1.35, ya0 + 3.15, 0.96, ahv, M_REDSAND, M_GLASS, M_REDSAND, 0.20, False, M_TIMBER)
    for wu in (-5.8, -3.7, -1.5, 3.7, 5.8):
        add_recessed_window(ab, lra, "S", wu, ya0 + 4.85, ya0 + 6.65, 1.05, ahv + 0.15, M_MINT, M_GLASS, M_WHITE, 0.16, False, M_WHITE)
        add_recessed_window(ab, lra, "N", wu, ya0 + 4.85, ya0 + 6.65, 1.05, -ahv - 0.15, M_MINT, M_GLASS, M_WHITE, 0.16, True)

    # Up to 36 deduped Grossenenglis Fachwerk village houses (exclude Wehrturm, Old Church & Amtshaus!)
    rng = random.Random(10903)
    cands = []
    for o in obbs_sec3:
        if not _in_mask(o, mask) or o["area"] < 26.0:
            continue
        if math.hypot(o["cx"] - (-8918.0), o["cz"] - 19657.0) < 18.5:
            continue
        if math.hypot(o["cx"] - (-8812.93), o["cz"] - 19682.03) < 14.5:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.2)[:36]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w109_glb(ab, mats, "Borken_Grossenenglis_Wehrturm", stem)


# ==============================================================================
# 4. FRANKENBERG-WANGERSHAUSEN — 1772/73 Hessian Fachwerk Auferstehungskirche
# ==============================================================================
def build_wangershausen(obbs_sec4):
    stem = "frankenberg_wangershausen_kirche"
    zone = "sec4"
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    clear_scene()
    mats = make_w109_materials()
    fr = LocalFrame(ax, az, zone)
    ab = ArchBuilder()

    # Exact HVBG footprints locked to 04_sat_sec4_z18.png:
    #   Main Hall: (-46733.61, 18289.29) 16.71 x 7.97 m, deg = -28.7, gy = 417.4, h_max = 14.8 m
    #   W Turret:  (-46740.05, 18286.44) h = 14.5 m
    lr = LocalRot(fr, -46733.61, 18289.29, -28.7)
    y_min, _, y0 = lr.min_max_h(-8.5, 9.5, -4.5, 5.5)

    # 1. 1772/73 Hessian Fachwerk Nave (u in [-7.6, +5.6], v in [-4.0, +4.0]) + Polygonal Dreiseitschluss!
    y_eave = y0 + 6.4
    h_ridge = 5.4
    lr.box(ab, -7.75, 5.75, -4.15, 4.15, y_min - 6.5, y0 + 1.25, M_QUARRY_GREY, M_CONC, 3.6)
    lr.box(ab, -7.60, 5.60, -4.00, 4.00, y0 + 1.20, y_eave, M_FW_DARK, M_RSLATE, 3.8)
    # Exposed 3D dark-oak timber corner posts & mid horizontal sill belt
    for pu in (-7.60, -3.20, 1.20, 5.60):
        for sgn in (-1, 1):
            ab.add_beam(lr.pt(pu, sgn * 4.02, y0 + 1.20), lr.pt(pu, sgn * 4.02, y_eave), 0.22, 0.24, M_TIMBER)
    lr.box(ab, -7.72, 5.72, -4.12, 4.12, y0 + 3.65, y0 + 3.92, M_TIMBER, M_TIMBER, 2.5)
    # Steep dark-slate roof: hipped West end, seamless ridge straight into watertight polygonal East Dreiseitschluss at u=+5.55!
    ov_w = 4.00 + 0.48
    rw_w = lr.pt(-5.6, 0.0, y_eave + h_ridge)
    rw_e = lr.pt(5.55, 0.0, y_eave + h_ridge)
    pw_sw = lr.pt(-8.08, +ov_w, y_eave - 0.18); pw_se = lr.pt(5.55, +ov_w, y_eave - 0.18)
    pw_ne = lr.pt(5.55, -ov_w, y_eave - 0.18); pw_nw = lr.pt(-8.08, -ov_w, y_eave - 0.18)
    ab.add_quad(pw_sw, pw_se, rw_e, rw_w, [(0, 0), (3.4, 0), (3.4, 1.9), (0, 1.9)], M_RSLATE)
    ab.add_quad(pw_ne, pw_nw, rw_w, rw_e, [(0, 0), (3.4, 0), (3.4, 1.9), (0, 1.9)], M_RSLATE)
    ab.add_tri(pw_nw, pw_sw, rw_w, [(0, 0), (2.2, 0), (1.1, 1.9)], M_RSLATE)
    _add_polygonal_end(ab, lr, 5.55, 2.75, 4.00, y_min - 6.5, y_eave, h_ridge, M_FW_DARK, M_RSLATE, M_TIMBER, True, M_TIMBER, ridge_u=5.55)

    # Tall Baroque multi-pane windows framed in dark oak with crisp white mullions + molded South/West portals
    for face, wc in (("S", 4.00), ("N", -4.00)):
        for wu in (-5.4, -1.0, 3.4):
            add_recessed_window(ab, lr, face, wu, y0 + 1.95, y0 + 5.45, 1.38, wc, M_TIMBER, M_GLASS, M_TIMBER, 0.20, False, M_WHITE, arched=True)
    _add_arched_portal(ab, lr, "W", 0.0, -7.60, y0 + 0.15, 1.75, 2.95, M_TIMBER, M_TIMBER, 0.30, pointed=False, steps=2)
    _add_arched_portal(ab, lr, "S", -3.20, 4.04, y0 + 0.15, 1.55, 2.75, M_TIMBER, M_TIMBER, 0.26, pointed=False, steps=2)

    # 2. Charming Dark-Slate Baroque Dachreiter Bell Turret rising off West ridge (u_t = -4.2)
    u_t = -4.2
    lr.box(ab, u_t - 1.85, u_t + 1.85, -1.85, 1.85, y_eave + 1.8, y_eave + 6.6, M_RSLATE, M_RSLATE, 2.8)
    p_d = lr.pt(u_t, 0.0, y_eave + 6.55)
    # Flared slate belt -> octagonal belfry (0..2.9 m) -> graceful Baroque Welsche Haube onion cupola (2.9..7.4 m)!
    ab.add_lathe(p_d, [
        (2.35, 0.0), (1.78, 0.55), (1.68, 0.78),
        (1.68, 3.25), (1.92, 3.55),
        (1.98, 4.45), (1.42, 5.45), (0.68, 6.45), (0.06, 7.85),
    ], 8, M_RSLATE, 2.6, smooth=False, phase=math.pi / 8.0)
    r_belf = 1.68 * math.cos(math.pi / 8.0)
    for ang_deg, has_clock in ((90, True), (-90, True), (180, False), (0, False)):
        ang = math.radians(ang_deg)
        nv = (lr.eu * math.cos(ang) + lr.ev * math.sin(ang)).normalized()
        _add_louver_vent(ab, p_d + nv * r_belf + Vector((0, 0, 2.02)), nv, 0.85, 1.42, M_WHITE, M_DARK, 6, arched=True)
        if has_clock:
            add_sign_plate(ab, lr.pt(u_t, 0.0, y_eave + 5.35) + nv * 1.88, nv, Vector((0, 0, 1)), 1.35, 1.35, "clock_gold", M_ATLAS, M_DARK, 0.08)
    _add_finial_cross(ab, p_d + Vector((0, 0, 7.75)), h_rod=2.10, r_orb=0.20, with_cock=True)

    # 3. Historic Totenhof Low Quarry-Stone Churchyard Wall & Proud Heritage Plaque
    lr.box(ab, -9.2, 6.5, 6.8, 7.4, y_min - 3.5, y0 + 1.65, M_QUARRY_GREY, M_ASHLAR_BUF, 3.0)
    add_sign_plate(ab, lr.pt(-1.0, 7.44, y0 + 1.15), lr.ev, Vector((0, 0, 1)), 2.55, 1.25, "wangershausen", M_ATLAS, M_DARK, 0.08)

    # 4. Up to 38 deduped Waldeck / Frankenberg Fachwerk & slate village houses
    rng = random.Random(10904)
    cands = []
    for o in obbs_sec4:
        if not _in_mask(o, mask) or o["area"] < 24.0:
            continue
        if math.hypot(o["cx"] - (-46735.0), o["cz"] - 18288.5) < 16.5:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.2)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5, waldeck_slate=True)

    return export_w109_glb(ab, mats, "Frankenberg_Wangershausen_Kirche", stem)


def main():
    obbs = _load_obbs()
    stats = [
        build_cassdorf(obbs["sec1"]),
        build_ersrode(obbs["sec2"]),
        build_grossenenglis(obbs["sec3"]),
        build_wangershausen(obbs["sec4"]),
    ]
    print("\n=== WAVE 109 BUILD SUMMARY ===")
    for name, (tris, kb) in zip(ANCHORS.keys(), stats):
        print(f"  {name:40s}: {tris:6d} tris | {kb / 1024.0:.2f} MB")


if __name__ == "__main__":
    main()
