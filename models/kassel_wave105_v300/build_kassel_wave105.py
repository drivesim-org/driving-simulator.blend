#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 105 — 4 Museum-Grade 1:1 Wikimedia & HVBG-Referenced Hesse Landmarks (Zero Cyrillic):
  1. rosenthal_roda_kirche.glb                    — 1782 West Tower & 1897-1898 Neo-Gothic Burgwald Red-Sandstone Church
  2. waldkappel_schemmern_kirche.glb              — 14th-c. Fortified Wehrkirche, 1590 Two-Tier Welsche Haube & 1789 Langhaus
  3. frankenberg_haubern_kirche.glb               — 1963/64 Post-War Modernist Church with Betonglas & 19.4 m Freestanding Campanile
  4. lichtenfels_fuerstenberg_michaeliskirche.glb — 1:1 Wikimedia St. Michaeliskirche (Grey Bruchstein, Pale Quoins, Red Tracery, Onion Dome)

Run under:
  flock /tmp/drivesim_blender.lock nice -n 15 blender --background --python-exit-code 1 --python build_kassel_wave105.py
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

W105_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave105_v300"
sys.path.insert(0, W105_DIR)

from wave105_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_CREAM, M_WHITE, M_LIMESTONE, M_REDSAND, M_QUARRY_GREY, M_QUARRY_BUF, M_QUARRY_RED,
    M_FW_DARK, M_FW_RED, M_RSLATE, M_RCHARCOAL, M_RCLAY, M_RBROWN,
    M_GLASS, M_STAINED, M_DARK, M_TIMBER, M_BRONZE, M_GOLD, M_CONC, M_ATLAS,
    terrain_h, clear_scene, make_w105_materials, LocalFrame, LocalRot, ArchBuilder,
    add_sign_plate, add_recessed_window, add_gothic_tracery_window,
    add_gabled_roof, add_hipped_roof, add_village_house, export_w105_glb,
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
    orb_c = p_base + Vector((0, 0, h_rod * 0.42))
    ab.add_lathe(orb_c - Vector((0, 0, r_orb)), [
        (0.02, 0.0), (r_orb * 0.78, r_orb * 0.35), (r_orb, r_orb),
        (r_orb * 0.78, r_orb * 1.65), (0.02, r_orb * 2.0),
    ], 10, M_GOLD, 1.0, smooth=True)
    if with_cock:
        ck_c = p_base + Vector((0, 0, h_rod * 0.88))
        ab.add_beam(ck_c + Vector((-0.34, 0, -0.05)), ck_c + Vector((0.36, 0, 0.05)), 0.08, 0.24, M_GOLD)
        ab.add_beam(ck_c + Vector((0.24, 0, 0.06)), ck_c + Vector((0.40, 0, 0.26)), 0.06, 0.14, M_GOLD)
        ab.add_beam(ck_c + Vector((-0.26, 0, 0.02)), ck_c + Vector((-0.44, 0, 0.22)), 0.06, 0.16, M_GOLD)
    else:
        cr_z = p_base + Vector((0, 0, h_rod * 0.78))
        ab.add_beam(cr_z + Vector((-0.46, 0, 0)), cr_z + Vector((0.46, 0, 0)), 0.07, 0.08, M_GOLD)
        ab.add_beam(p_base + Vector((0, 0, h_rod * 0.56)), p_base + Vector((0, 0, h_rod * 1.08)), 0.07, 0.08, M_GOLD)


def _add_pointed_portal(ab, lr, face, pos, wall_coord, y0, w, h, m_frame, m_door=M_TIMBER, depth=0.34):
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
    h_arch = min(w * 0.55, h * 0.32)
    h_rect = h - h_arch
    p0 = c + n * 0.03 - r * hw
    p1 = c + n * 0.03 + r * hw
    p2 = c + n * 0.03 + r * hw + u * h_rect
    p3 = c + n * 0.03 - r * hw + u * h_rect
    ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], m_door)
    out = n * (0.06 + depth * 0.45)
    ab.add_beam(p0 + out, p3 + out, 0.22, depth * 0.85, m_frame)
    ab.add_beam(p1 + out, p2 + out, 0.22, depth * 0.85, m_frame)
    # Center door seam & wrought-iron strap hinges
    ab.add_beam(c + n * 0.06, c + n * 0.06 + u * (h - 0.12), 0.05, 0.05, M_DARK)
    for hz in (0.65, 1.55):
        ab.add_beam(c + n * 0.06 - r * (hw * 0.92) + u * hz, c + n * 0.06 - r * (hw * 0.25) + u * hz, 0.05, 0.04, M_DARK)
        ab.add_beam(c + n * 0.06 + r * (hw * 0.25) + u * hz, c + n * 0.06 + r * (hw * 0.92) + u * hz, 0.05, 0.04, M_DARK)
    # Pointed arch tympanum & stone voussoirs
    c_spr = c + u * h_rect
    segs = 5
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
    # Stone entry steps
    for st in range(2):
        sd = 0.35 + st * 0.32
        sh = 0.16 * (2 - st)
        ab.add_beam(c + n * (0.12 + sd) - r * (hw + 0.35) + u * (sh * 0.5 - 0.12),
                    c + n * (0.12 + sd) + r * (hw + 0.35) + u * (sh * 0.5 - 0.12), 0.34, sh + 0.24, m_frame)


def _add_stepped_buttress(ab, lr, face, pos, wall_coord, y_bot, y_top, w=0.72, proj=0.95, m_stone=M_REDSAND, m_cap=M_RSLATE):
    hw = w * 0.5
    y_mid = y_bot + (y_top - y_bot) * 0.58
    if face == "S":
        lr.box(ab, pos - hw, pos + hw, wall_coord - 0.15, wall_coord + proj, y_bot, y_mid, m_stone, m_cap, 2.5)
        lr.box(ab, pos - hw * 0.86, pos + hw * 0.86, wall_coord - 0.15, wall_coord + proj * 0.66, y_mid - 0.05, y_top, m_stone, m_cap, 2.5)
    elif face == "N":
        lr.box(ab, pos - hw, pos + hw, wall_coord - proj, wall_coord + 0.15, y_bot, y_mid, m_stone, m_cap, 2.5)
        lr.box(ab, pos - hw * 0.86, pos + hw * 0.86, wall_coord - proj * 0.66, wall_coord + 0.15, y_mid - 0.05, y_top, m_stone, m_cap, 2.5)
    elif face == "E":
        lr.box(ab, wall_coord - 0.15, wall_coord + proj, pos - hw, pos + hw, y_bot, y_mid, m_stone, m_cap, 2.5)
        lr.box(ab, wall_coord - 0.15, wall_coord + proj * 0.66, pos - hw * 0.86, pos + hw * 0.86, y_mid - 0.05, y_top, m_stone, m_cap, 2.5)
    else:
        lr.box(ab, wall_coord - proj, wall_coord + 0.15, pos - hw, pos + hw, y_bot, y_mid, m_stone, m_cap, 2.5)
        lr.box(ab, wall_coord - proj * 0.66, wall_coord + 0.15, pos - hw * 0.86, pos + hw * 0.86, y_mid - 0.05, y_top, m_stone, m_cap, 2.5)


def _add_polygonal_choir(ab, lr, u_start, L_straight, L_nose, hv, y_bot, y_eave, h_ridge, m_wall, m_roof, m_trim, with_tracery=True):
    """3-sided polygonal Gothic choir projecting toward +u with buttresses & tracery lancets."""
    u_mid = u_start + L_straight
    u_tip = u_mid + L_nose
    v_n = hv * 0.48
    # 5 ground perimeter points: (u_start, +hv) -> (u_mid, +hv) -> (u_tip, +v_n) -> (u_tip, -v_n) -> (u_mid, -hv) -> (u_start, -hv)
    pts2d = [
        (u_start, +hv),
        (u_mid,   +hv),
        (u_tip,   +v_n),
        (u_tip,   -v_n),
        (u_mid,   -hv),
        (u_start, -hv),
    ]
    ridge_start = lr.pt(u_start - 0.3, 0.0, y_eave + h_ridge)
    ridge_apex  = lr.pt(u_mid + L_nose * 0.20, 0.0, y_eave + h_ridge)
    for i in range(len(pts2d) - 1):
        u0, v0 = pts2d[i]
        u1, v1 = pts2d[i + 1]
        p00 = lr.pt(u0, v0, y_bot); p10 = lr.pt(u1, v1, y_bot)
        p11 = lr.pt(u1, v1, y_eave); p01 = lr.pt(u0, v0, y_eave)
        seg_l = math.hypot(u1 - u0, v1 - v0)
        ab.add_quad(p00, p10, p11, p01, [(0, 0), (seg_l / 3.8, 0), (seg_l / 3.8, (y_eave - y_bot) / 3.8), (0, (y_eave - y_bot) / 3.8)], m_wall)
        # Roof facet with overhang
        dx, dv = u1 - u0, v1 - v0
        ln = max(0.01, math.hypot(dx, dv))
        # Outward normal in (u, v): (+dv/ln, -dx/ln) -> check for (u_start, +hv) to (u_mid, +hv): dx>0, dv=0 -> (0, +1) -> wait: (-dv, +dx) is (0, +1)!
        # Let's check: from (u_mid, +hv) to (u_tip, +v_n): dx>0, dv<0 -> (-dv, +dx) = (+, +) OUTWARD!
        nu_o, nv_o = -dv / ln, dx / ln
        ov = 0.42
        r0 = lr.pt(u0 + nu_o * ov, v0 + nv_o * ov, y_eave - 0.18)
        r1 = lr.pt(u1 + nu_o * ov, v1 + nv_o * ov, y_eave - 0.18)
        if i == 0:
            ab.add_quad(r0, r1, ridge_apex, ridge_start, [(0, 0), (seg_l / 4.0, 0), (seg_l / 4.0, 2.0), (0, 2.0)], m_roof)
        elif i == 4:
            ab.add_quad(r0, r1, ridge_start, ridge_apex, [(0, 0), (seg_l / 4.0, 0), (seg_l / 4.0, 2.0), (0, 2.0)], m_roof)
        else:
            ab.add_tri(r0, r1, ridge_apex, [(0, 0), (seg_l / 4.0, 0), (seg_l / 8.0, 2.0)], m_roof)
        # Stepped corner buttress at vertices 1, 2, 3, 4
        if i in (1, 2, 3):
            # Buttress at (u0, v0)
            p_b = lr.pt(u0, v0, y_bot)
            bn = (lr.eu * nu_o + lr.ev * nv_o).normalized()
            ab.add_beam(p_b + bn * 0.30, lr.pt(u0, v0, y_eave - 1.2) + bn * 0.30, 0.68, 0.88, m_trim)
            ab.add_beam(lr.pt(u0, v0, y_eave - 1.2) + bn * 0.20, lr.pt(u0, v0, y_eave - 0.25) + bn * 0.20, 0.56, 0.64, m_trim)
            if with_tracery:
                # Pointed window on each facet
                cu, cv = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
                wn = (lr.eu * nu_o + lr.ev * nv_o).normalized()
                wr = Vector((0, 0, 1)).cross(wn).normalized()
                wc = lr.pt(cu, cv, y_eave - 2.35)
                hw = min(0.68, seg_l * 0.26)
                hh = 1.45
                gp = [wc + wn * 0.04 - wr * hw - Vector((0, 0, hh)),
                      wc + wn * 0.04 + wr * hw - Vector((0, 0, hh)),
                      wc + wn * 0.04 + wr * hw + Vector((0, 0, hh * 0.62)),
                      wc + wn * 0.04 - wr * hw + Vector((0, 0, hh * 0.62))]
                ab.add_quad(gp[0], gp[1], gp[2], gp[3], [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLASS)
                apex = wc + wn * 0.04 + Vector((0, 0, hh + 0.45))
                ab.add_tri(gp[3], gp[2], apex, [(0, 0), (1, 0), (0.5, 1)], M_GLASS)
                out = wn * 0.12
                ab.add_beam(gp[0] + out, gp[3] + out, 0.14, 0.16, m_trim)
                ab.add_beam(gp[1] + out, gp[2] + out, 0.14, 0.16, m_trim)
                ab.add_beam(gp[3] + out, apex + out, 0.15, 0.17, m_trim)
                ab.add_beam(gp[2] + out, apex + out, 0.15, 0.17, m_trim)
                ab.add_beam(gp[0] + out, gp[1] + out, 0.16, 0.20, m_trim)
                ab.add_beam(wc + wn * 0.08 - Vector((0, 0, hh)), apex - Vector((0, 0, 0.35)) + wn * 0.08, 0.075, 0.09, m_trim)
    # 4th corner buttress at (u_mid, -hv)
    u0, v0 = pts2d[4]
    ab.add_beam(lr.pt(u0, v0, y_bot) + (lr.eu * 0.5 - lr.ev * 0.86) * 0.30,
                lr.pt(u0, v0, y_eave - 0.4) + (lr.eu * 0.5 - lr.ev * 0.86) * 0.25, 0.62, 0.78, m_trim)


# ==============================================================================
# 1. ROSENTHAL-RODA — 1782 West Tower & 1897-1898 Neo-Gothic Burgwald Church
# ==============================================================================
def build_roda(obbs_sec1):
    stem = "rosenthal_roda_kirche"
    zone = "sec1"
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    clear_scene()
    mats = make_w105_materials()
    fr = LocalFrame(ax, az, zone)
    ab = ArchBuilder()

    # Exact HVBG footprints:
    #   Main Nave:  (-43402.45, 30524.12) 12.53 x 9.35 m, deg=-2.8, h_max=13.5 m
    #   West Tower: (-43410.36, 30524.54) 7.05 x 3.32 m, h_max=18.6 m
    #   East Choir: (-43393.69, 30524.15) 5.08 x 8.41 m, h_max=13.6 m
    #   S Sakristei:(-43394.00, 30531.90) 7.09 x 6.67 m, h_max=8.2 m
    lr = LocalRot(fr, -43402.45, 30524.12, -2.8)
    y_min, _, y0 = lr.min_max_h(-12.0, 13.0, -5.5, 9.0)

    # 1. 1897-1898 Neo-Gothic Burgwald Red-Sandstone Main Nave (u in [-6.25, +6.25], v in [-4.65, +4.65])
    y_eave = y0 + 7.2
    h_ridge = 6.5
    lr.box(ab, -6.40, 6.40, -4.80, 4.80, y_min - 6.0, y0 + 1.15, M_QUARRY_RED, M_REDSAND, 3.6)
    lr.box(ab, -6.25, 6.25, -4.65, 4.65, y0 + 1.10, y_eave, M_REDSAND, M_RSLATE, 3.8)
    add_gabled_roof(ab, lr, 6.25, 4.65, y_eave, h_ridge, M_RSLATE, M_REDSAND, 0.50)

    # Stepped corner & bay buttresses + 3 bays of tall Neo-Gothic pointed tracery windows on N & S
    for face, wc in (("S", 4.65), ("N", -4.65)):
        for bu in (-6.0, -2.1, 2.1, 6.0):
            _add_stepped_buttress(ab, lr, face, bu, wc, y_min - 5.0, y_eave - 0.45, 0.64, 0.85, M_QUARRY_RED, M_RSLATE)
        for wu in (-4.05, 0.0, 4.05):
            add_gothic_tracery_window(ab, lr, face, wu, y0 + 1.95, y0 + 6.15, 1.55, wc, M_LIMESTONE, M_GLASS, M_LIMESTONE, 0.28, True)
    # Decorative sandstone cornice eaves belt
    lr.box(ab, -6.38, 6.38, -4.82, 4.82, y_eave - 0.30, y_eave + 0.06, M_LIMESTONE, M_LIMESTONE, 2.8)

    # 2. 1782 Preserved West Tower (u in [-11.4, -6.0], v in [-2.85, +2.85], square base + slate octagon + Knickhelm)
    tu0, tu1, tv0, tv1 = -11.4, -6.0, -2.85, 2.85
    tc_u, tc_v = 0.5 * (tu0 + tu1), 0.0
    y_t_stone = y0 + 11.4
    lr.box(ab, tu0 - 0.14, tu1 + 0.10, tv0 - 0.14, tv1 + 0.14, y_min - 6.0, y0 + 1.25, M_QUARRY_RED, M_REDSAND, 3.4)
    lr.box(ab, tu0, tu1, tv0, tv1, y0 + 1.20, y_t_stone, M_QUARRY_RED, M_RSLATE, 3.6)
    for (uc, vc, su, sv) in ((tu0, tv0, 1, 1), (tu0, tv1, 1, -1), (tu1, tv0, -1, 1), (tu1, tv1, -1, -1)):
        _add_corner_quoins(ab, lr, uc, vc, su, sv, y0 + 1.2, y_t_stone - 0.2, M_LIMESTONE, 0.55)
    # West pointed entrance portal & circular rose oculus above
    _add_pointed_portal(ab, lr, "W", 0.0, tu0, y0 + 0.15, 1.95, 3.25, M_LIMESTONE, M_TIMBER, 0.38)
    add_recessed_window(ab, lr, "W", 0.0, y0 + 5.2, y0 + 7.2, 1.15, tu0, M_LIMESTONE, M_GLASS, M_LIMESTONE, 0.22, False, M_DARK, arched=True)
    for face, wc in (("S", tv1), ("N", tv0)):
        add_recessed_window(ab, lr, face, tc_u, y0 + 6.4, y0 + 8.4, 0.95, wc, M_LIMESTONE, M_GLASS, M_LIMESTONE, 0.20, False, M_DARK, arched=True)

    # Flared dark-slate eaves skirt -> octagonal slate belfry (11.4 .. 15.6 m) -> steep Knickhelm spire (15.6 .. 22.8 m)
    lr.box(ab, tu0 - 0.25, tu1 + 0.25, tv0 - 0.25, tv1 + 0.25, y_t_stone - 0.15, y_t_stone + 0.25, M_RSLATE, M_RSLATE, 3.0)
    p_t = lr.pt(tc_u, tc_v, y_t_stone + 0.20)
    ab.add_lathe(p_t, [
        (3.55, 0.0), (2.75, 0.75), (2.55, 1.05),
        (2.55, 4.15), (2.75, 4.45),
        (2.40, 4.65), (1.45, 7.20), (0.68, 9.80), (0.06, 11.45),
    ], 8, M_RSLATE, 3.2, smooth=False, phase=math.pi / 8.0)

    # Twin arched dark louvers on 4 cardinal faces of the octagonal belfry + gold clock dials on W, S, N
    r_belf = 2.55 * math.cos(math.pi / 8.0)
    for ang_deg, has_clock in ((180, True), (90, True), (-90, True), (0, False)):
        ang = math.radians(ang_deg)
        nv = (lr.eu * math.cos(ang) + lr.ev * math.sin(ang)).normalized()
        pc_b = p_t + nv * r_belf + Vector((0, 0, 2.55))
        _add_louver_vent(ab, pc_b, nv, 1.12, 1.65, M_LIMESTONE, M_DARK, 7, arched=True)
        if has_clock:
            pc_c = lr.pt(tc_u, tc_v, y_t_stone - 1.35) + nv * (2.72 if ang_deg in (180, 0) else 2.86)
            add_sign_plate(ab, pc_c, nv, Vector((0, 0, 1)), 1.45, 1.45, "clock_gold", M_ATLAS, M_DARK, 0.09)
    _add_finial_cross(ab, p_t + Vector((0, 0, 11.35)), h_rod=2.25, r_orb=0.22, with_cock=True)

    # 3. Polygonal East Choir & South Sakristei Annex
    _add_polygonal_choir(ab, lr, 6.15, 3.4, 2.8, 3.95, y_min - 6.0, y_eave - 0.55, 5.4, M_REDSAND, M_RSLATE, M_LIMESTONE, True)
    # South Sakristei matching HVBG (-43394.00, 30531.90)
    lr.box(ab, 5.5, 11.0, 3.6, 8.2, y_min - 5.5, y0 + 3.8, M_REDSAND, M_RSLATE, 3.6)
    add_gabled_roof(ab, lr, 2.75, 2.30, y0 + 3.8, 2.7, M_RSLATE, M_REDSAND, 0.35, uc=8.25, vc=5.90)
    add_recessed_window(ab, lr, "S", 8.25, y0 + 1.4, y0 + 3.0, 1.15, 8.2, M_LIMESTONE, M_GLASS, M_LIMESTONE, 0.18, False, M_DARK, arched=True)

    # 4. Low Sandstone Churchyard Wall & Heritage Plaque facing Kirchweg (South)
    lr.box(ab, -14.2, -5.0, 7.6, 8.2, y_min - 3.0, y0 + 1.05, M_QUARRY_RED, M_LIMESTONE, 3.0)
    lr.box(ab, -14.3, -13.5, 7.4, 8.4, y_min - 3.0, y0 + 1.45, M_LIMESTONE, M_LIMESTONE, 2.0)
    lr.box(ab, -5.5, -4.7, 7.4, 8.4, y_min - 3.0, y0 + 1.45, M_LIMESTONE, M_LIMESTONE, 2.0)
    add_sign_plate(ab, lr.pt(-9.5, 8.22, y0 + 0.92), lr.ev, Vector((0, 0, 1)), 2.55, 1.25, "roda", M_ATLAS, M_DARK, 0.08)

    # 5. Up to 38 deduped Burgwald village houses inside mask
    rng = random.Random(10501)
    cands = []
    for o in obbs_sec1:
        if not _in_mask(o, mask) or o["area"] < 26.0:
            continue
        dx, dz = o["cx"] - (-43402.45), o["cz"] - 30524.12
        if math.hypot(dx, dz) < 16.5:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.2)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w105_glb(ab, mats, "Rosenthal_Roda_Kirche", stem)


# ==============================================================================
# 2. WALDKAPPEL-SCHEMMERN — 14th-c. Fortified Wehrkirche, 1590 Haube & 1789 Nave
# ==============================================================================
def build_schemmern(obbs_sec2):
    stem = "waldkappel_schemmern_kirche"
    zone = "sec2"
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    clear_scene()
    mats = make_w105_materials()
    fr = LocalFrame(ax, az, zone)
    ab = ArchBuilder()

    # Exact HVBG footprints on hilltop Bergsporn:
    #   Langhaus: (29216.96, 15353.16) 14.47 x 9.18 m, deg=-10.1, y_gnd=303.4, h_max=20.6 m
    #   W Tower:  (29207.12, 15354.90)  8.36 x 5.68 m, y_gnd=305.1, h_max=18.9 m
    #   E Choir:  (29226.98, 15351.30)  6.05 x 7.53 m, y_gnd=298.9, h_max=18.0 m (steep east slope!)
    lr = LocalRot(fr, 29216.96, 15353.16, -10.1)
    y_min, _, _ = lr.min_max_h(-13.5, 14.5, -5.5, 5.5)
    y0 = terrain_h(29216.96, 15353.16, zone)

    # 1. 1789 Late-Baroque Langhaus (u in [-7.2, +7.2], v in [-4.6, +4.6])
    y_eave = y0 + 8.6
    h_ridge = 7.4
    lr.box(ab, -7.35, 7.35, -4.75, 4.75, y_min - 7.5, y0 + 1.75, M_QUARRY_BUF, M_REDSAND, 3.8)
    lr.box(ab, -7.20, 7.20, -4.60, 4.60, y0 + 1.70, y_eave, M_CREAM, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr, 7.20, 4.60, y_eave, h_ridge, M_RSLATE, M_CREAM, 0.52)
    for (uc, vc, su, sv) in ((-7.20, -4.60, 1, 1), (-7.20, 4.60, 1, -1), (7.20, -4.60, -1, 1), (7.20, 4.60, -1, -1)):
        _add_corner_quoins(ab, lr, uc, vc, su, sv, y0 + 1.7, y_eave - 0.15, M_REDSAND, 0.54)

    # Tall Baroque segment-arched windows with red-sandstone frames + South molded portal (flush on outer plinth!)
    for face, wc in (("S", 4.60), ("N", -4.60)):
        for wu in (-4.4, -0.3, 3.9):
            add_recessed_window(ab, lr, face, wu, y0 + 2.75, y0 + 6.85, 1.48, wc, M_REDSAND, M_GLASS, M_REDSAND, 0.24, False, M_WHITE, arched=True)
    _add_pointed_portal(ab, lr, "S", -2.35, 4.76, y0 + 0.15, 1.85, 3.05, M_REDSAND, M_TIMBER, 0.36)
    # 3 charming dark-slate Baroque roof dormers per slope
    for sgn in (-1, 1):
        for du in (-4.2, 0.0, 4.2):
            v_d = sgn * 3.15
            y_d = y_eave + 1.95
            lr.box(ab, du - 0.65, du + 0.65, v_d - 0.65, v_d + 0.65, y_d, y_d + 1.45, M_RSLATE, M_RSLATE, 2.5)
            add_recessed_window(ab, lr, "S" if sgn > 0 else "N", du, y_d + 0.25, y_d + 1.20, 0.85, v_d + sgn * 0.65, M_WHITE, M_GLASS, M_DARK, 0.10, True)

    # 2. 14th-Century Fortified Wehrturm (u in [-13.2, -7.0], v in [-4.0, +3.6]) + 1590 Two-Tier Welsche Haube
    tu0, tu1, tv0, tv1 = -13.2, -7.0, -4.0, 3.6
    tc_u, tc_v = 0.5 * (tu0 + tu1), 0.5 * (tv0 + tv1)
    y_t_top = y0 + 16.4
    lr.box(ab, tu0 - 0.18, tu1 + 0.15, tv0 - 0.18, tv1 + 0.18, y_min - 7.5, y0 + 2.4, M_QUARRY_BUF, M_REDSAND, 3.6)
    lr.box(ab, tu0, tu1, tv0, tv1, y0 + 2.35, y_t_top, M_QUARRY_BUF, M_RSLATE, 3.8)
    for (uc, vc, su, sv) in ((tu0, tv0, 1, 1), (tu0, tv1, 1, -1), (tu1, tv0, -1, 1), (tu1, tv1, -1, -1)):
        _add_corner_quoins(ab, lr, uc, vc, su, sv, y0 + 2.3, y_t_top - 0.3, M_REDSAND, 0.58)
    # Medieval defensive arrow-slit loopholes (Schiessscharten) & upper belfry openings well below clock dial
    for face, wc, pos in (("W", tu0, tc_v), ("S", tv1, tc_u), ("N", tv0, tc_u)):
        for sy in (y0 + 4.8, y0 + 8.2):
            add_recessed_window(ab, lr, face, pos, sy, sy + 1.25, 0.36, wc, M_REDSAND, M_DARK, M_REDSAND, 0.26, True)
        add_recessed_window(ab, lr, face, pos, y0 + 11.2, y0 + 13.1, 1.05, wc, M_REDSAND, M_DARK, M_REDSAND, 0.24, False, M_DARK, arched=True)
    # Gilded church clock dials on W, S, N tower faces (1.1 m clear above belfry window!)
    for ang_deg, dist_c in ((180, 3.12), (90, 3.82), (-90, 3.82)):
        ang = math.radians(ang_deg)
        nv = (lr.eu * math.cos(ang) + lr.ev * math.sin(ang)).normalized()
        add_sign_plate(ab, lr.pt(tc_u, tc_v, y_t_top - 1.35) + nv * dist_c, nv, Vector((0, 0, 1)), 1.55, 1.55, "clock_gold", M_ATLAS, M_DARK, 0.09)

    # 1590 Two-Tier Renaissance Dark-Slate Welsche Haube + 8-Pillared Open Lantern + Spire!
    lr.box(ab, tu0 - 0.30, tu1 + 0.30, tv0 - 0.30, tv1 + 0.30, y_t_top - 0.15, y_t_top + 0.32, M_RSLATE, M_RSLATE, 3.2)
    p_h = lr.pt(tc_u, tc_v, y_t_top + 0.28)
    # Lower bulbous baroque Welsche Haube (0..4.8 m)
    ab.add_lathe(p_h, [
        (3.85, 0.0), (3.45, 0.65), (2.70, 1.55), (2.92, 2.65), (2.35, 3.85), (1.58, 4.75),
    ], 8, M_RSLATE, 3.2, smooth=False, phase=math.pi / 8.0)
    # Open 8-pillared lantern (4.75..7.55 m) with inner bell silhouette
    r_lan = 1.46
    for i in range(8):
        a = math.pi / 8.0 + 2 * math.pi * i / 8
        off = Vector((r_lan * math.cos(a), r_lan * math.sin(a), 0.0))
        ab.add_beam(p_h + off + Vector((0, 0, 4.65)), p_h + off + Vector((0, 0, 7.55)), 0.18, 0.18, M_RSLATE)
    # Inner bronze bell inside lantern
    ab.add_lathe(p_h + Vector((0, 0, 5.4)), [(0.62, 0.0), (0.50, 0.35), (0.42, 0.95), (0.18, 1.25)], 10, M_BRONZE, 1.5, True)
    # Upper onion cupola + slender spire (7.45..11.8 m)
    ab.add_lathe(p_h + Vector((0, 0, 7.45)), [
        (1.66, 0.0), (1.72, 0.72), (1.28, 1.55), (0.62, 2.55), (0.06, 4.35),
    ], 8, M_RSLATE, 2.6, smooth=False, phase=math.pi / 8.0)
    _add_finial_cross(ab, p_h + Vector((0, 0, 11.75)), h_rod=2.15, r_orb=0.22, with_cock=True)

    # 3. Late-14th-Century Polygonal Gothic Choir (steep east slope down to y_gnd=298.9 -> deep -8.5 m skirt!)
    _add_polygonal_choir(ab, lr, 7.10, 3.4, 3.2, 3.75, y_min - 8.5, y_eave - 0.60, 6.2, M_QUARRY_BUF, M_RSLATE, M_REDSAND, True)

    # 4. Hilltop Fortified Wehrmauer Parapet & Heritage Plaque on South Bergsporn Terrace
    lr.box(ab, -12.5, 8.5, 7.6, 8.4, y_min - 6.0, y0 + 1.55, M_QUARRY_BUF, M_REDSAND, 3.5)
    add_sign_plate(ab, lr.pt(-2.5, 8.44, y0 + 1.15), lr.ev, Vector((0, 0, 1)), 2.55, 1.25, "schemmern", M_ATLAS, M_DARK, 0.08)

    # 5. Up to 38 deduped Werra-Meissner Fachwerk village houses
    rng = random.Random(10502)
    cands = []
    for o in obbs_sec2:
        if not _in_mask(o, mask) or o["area"] < 26.0:
            continue
        if math.hypot(o["cx"] - 29216.96, o["cz"] - 15353.16) < 17.5:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.2)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=8.0)

    return export_w105_glb(ab, mats, "Waldkappel_Schemmern_Kirche", stem)


# ==============================================================================
# 3. FRANKENBERG-HAUBERN — 1963/64 Modernist Church & Freestanding 19.4 m Campanile
# ==============================================================================
def build_haubern(obbs_sec3):
    stem = "frankenberg_haubern_kirche"
    zone = "sec3"
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    clear_scene()
    mats = make_w105_materials()
    fr = LocalFrame(ax, az, zone)
    ab = ArchBuilder()

    # Exact HVBG footprints locked to 03c_sat_haubern_friedhof_z18.png:
    #   Main Hall:  (-35243.33, 22410.41) 12.96 x 12.40 m, deg=+93.3 (+u = SOUTH toward Kirchstrasse, -u = NORTH toward Friedhof!)
    #   N Sakristei:(-35245.16, 22401.70)  4.25 x  3.69 m, h=3.4 m
    #   Campanile:  (-35260.46, 22422.96)  3.67 x  3.16 m, deg=-176.9, h=19.4 m (freestanding at SW road corner!)
    lr = LocalRot(fr, -35243.33, 22410.41, 93.3)
    y_min, _, y0 = lr.min_max_h(-10.5, 7.0, -6.5, 6.5)

    # 1. 1963/64 Modernist Church Hall (wide steep dark-slate roof descending low over white plaster & quarry plinth)
    hu, hv = 6.45, 6.15
    y_eave = y0 + 3.75
    h_ridge = 6.75
    lr.box(ab, -hu - 0.14, hu + 0.14, -hv - 0.14, hv + 0.14, y_min - 6.0, y0 + 1.15, M_QUARRY_GREY, M_CONC, 3.6)
    lr.box(ab, -hu, hu, -hv, hv, y0 + 1.10, y_eave, M_WHITE, M_RSLATE, 4.0)
    add_gabled_roof(ab, lr, hu, hv, y_eave, h_ridge, M_RSLATE, M_WHITE, overhang=0.68)

    # Exposed concrete gable edge beams framing the sweeping triangular South & North gables
    for u_g, sgn in ((hu, 1), (-hu, -1)):
        p_l = lr.pt(u_g + sgn * 0.14, -hv - 0.45, y_eave - 0.12)
        p_r = lr.pt(u_g + sgn * 0.14, +hv + 0.45, y_eave - 0.12)
        p_t = lr.pt(u_g + sgn * 0.14, 0.0, y_eave + h_ridge + 0.12)
        ab.add_beam(p_l, p_t, 0.24, 0.28, M_CONC)
        ab.add_beam(p_r, p_t, 0.24, 0.28, M_CONC)

    # SOUTH STREET-FACING ENTRANCE GABLE (+u = hu):
    #   Cantilevered concrete entrance canopy + recessed dark-oak double portal + full-height Betonglas window band!
    lr.box(ab, hu - 0.1, hu + 1.55, -2.6, 2.6, y0 + 3.15, y0 + 3.48, M_CONC, M_DARK, 3.0)
    lr.box(ab, hu - 0.05, hu + 0.35, -1.65, 1.65, y0 + 0.10, y0 + 3.15, M_TIMBER, M_CONC, 2.5)
    # Recessed door mullions & 4 ascending modernist concrete steps matching south slope!
    for vp in (-1.55, -0.55, 0.55, 1.55):
        ab.add_beam(lr.pt(hu + 0.38, vp, y0 + 0.10), lr.pt(hu + 0.38, vp, y0 + 3.15), 0.10, 0.12, M_DARK)
    wx_f, wz_f = lr.wxz(hu + 2.2, 0.0)
    y_front = terrain_h(wx_f, wz_f, zone)
    n_steps = 4
    for st in range(n_steps):
        u_st0 = hu + 0.25 + st * 0.42
        u_st1 = u_st0 + 0.46
        y_st = y0 + 0.18 - st * max(0.18, (y0 + 0.18 - y_front) / n_steps)
        lr.box(ab, u_st0, u_st1, -2.35, 2.35, y_min - 2.0, y_st, M_CONC, M_CONC, 2.8)
    # Sleek dark steel handrails flanking entrance steps
    for sgn in (-1, 1):
        ab.add_beam(lr.pt(hu + 0.35, sgn * 2.25, y0 + 1.05), lr.pt(hu + 2.05, sgn * 2.25, y_front + 0.95), 0.06, 0.06, M_DARK)
        ab.add_beam(lr.pt(hu + 2.05, sgn * 2.25, y_front - 0.3), lr.pt(hu + 2.05, sgn * 2.25, y_front + 0.95), 0.06, 0.06, M_DARK)
    # Full-height vertical stained Betonglas window strip rising from canopy to gable apex!
    for v_col in (-1.10, 0.0, 1.10):
        h_max_col = y_eave + h_ridge * (1.0 - abs(v_col) / hv) - 0.55
        add_recessed_window(ab, lr, "E", v_col, y0 + 3.65, h_max_col, 0.88, hu, M_CONC, M_STAINED, M_CONC, 0.20, False, M_CONC, arched=False)
    # Crisp heritage sign beside South entrance
    add_sign_plate(ab, lr.pt(hu + 0.14, 3.85, y0 + 2.05), lr.eu, Vector((0, 0, 1)), 2.50, 1.22, "haubern", M_ATLAS, M_DARK, 0.08)

    # EAST & WEST SIDE WALLS (v = +-hv): 5 rhythmic modernist vertical stained-glass slits & concrete pilasters!
    for face, wc in (("S", hv), ("N", -hv)):
        for pu in (-4.4, -2.2, 0.0, 2.2, 4.4):
            add_recessed_window(ab, lr, face, pu, y0 + 1.35, y_eave - 0.22, 1.05, wc, M_CONC, M_STAINED, M_CONC, 0.18, False, M_DARK, arched=False)
        for pil_u in (-5.5, -3.3, -1.1, 1.1, 3.3, 5.5):
            lr.box(ab, pil_u - 0.16, pil_u + 0.16, wc - 0.10, wc + 0.22 if face == "S" else wc - 0.22, y0 + 1.10, y_eave, M_CONC, M_CONC, 2.2)

    # North Sakristei/Vestry Annex (u in [-10.5, -6.3], v in [-2.2, +2.2]) matching HVBG (-35245.16, 22401.70)
    lr.box(ab, -10.5, -6.3, -2.2, 2.2, y_min - 5.0, y0 + 3.45, M_WHITE, M_DARK, 3.6)
    lr.box(ab, -10.65, -6.2, -2.35, 2.35, y0 + 3.40, y0 + 3.72, M_CONC, M_DARK, 3.0)
    add_recessed_window(ab, lr, "S", -8.4, y0 + 1.55, y0 + 2.85, 2.20, 2.2, M_CONC, M_GLASS, M_CONC, 0.16, False, M_DARK)

    # 2. Iconic Freestanding 19.4 m Modernist Campanile at (-35260.46, 22422.96)
    lrt = LocalRot(fr, -35260.46, 22422.96, 3.1)
    yt_min, _, yt0 = lrt.min_max_h(-2.2, 2.2, -2.0, 2.0)
    twu, twv = 1.78, 1.58
    # Exposed light architectural concrete & grey-stone lower tower shaft (0..11.2 m)
    lrt.box(ab, -twu - 0.15, twu + 0.15, -twv - 0.15, twv + 0.15, yt_min - 6.0, yt0 + 2.2, M_QUARRY_GREY, M_CONC, 3.2)
    lrt.box(ab, -twu, twu, -twv, twv, yt0 + 2.15, yt0 + 11.4, M_CONC, M_CONC, 3.6)
    # Vertical recessed modernist shadow slits on all 4 shaft faces
    for face, wc in (("S", twv), ("N", -twv), ("E", twu), ("W", -twu)):
        add_recessed_window(ab, lrt, face, 0.0, yt0 + 3.2, yt0 + 10.6, 0.42, wc, M_WHITE, M_DARK, M_CONC, 0.16, True)
    # Horizontal concrete belfry floor cornice
    lrt.box(ab, -twu - 0.16, twu + 0.16, -twv - 0.16, twv + 0.16, yt0 + 11.30, yt0 + 11.75, M_WHITE, M_CONC, 2.5)

    # Open 4-pillar concrete belfry chamber (11.7..18.0 m) + lower slate louvers + 2 hanging bronze bells!
    for su in (-1, 1):
        for sv in (-1, 1):
            lrt.box(ab, su * (twu - 0.48), su * twu, sv * (twv - 0.48), sv * twv, yt0 + 11.7, yt0 + 18.0, M_CONC, M_CONC, 2.6)
    # Lower horizontal acoustic slats (11.8..13.8 m) leaving upper bell cage visibly open (13.8..17.8 m)!
    for k in range(5):
        ys = yt0 + 12.0 + k * 0.36
        lrt.box(ab, -twu + 0.38, twu - 0.38, twv - 0.18, twv - 0.04, ys, ys + 0.14, M_DARK, M_DARK, 2.0)
        lrt.box(ab, -twu + 0.38, twu - 0.38, -twv + 0.04, -twv + 0.18, ys, ys + 0.14, M_DARK, M_DARK, 2.0)
        lrt.box(ab, twu - 0.18, twu - 0.04, -twv + 0.38, twv - 0.38, ys, ys + 0.14, M_DARK, M_DARK, 2.0)
        lrt.box(ab, -twu + 0.04, -twu + 0.18, -twv + 0.38, twv - 0.38, ys, ys + 0.14, M_DARK, M_DARK, 2.0)
    # Dark-oak bell yoke beam seated flush inside corner pillars & 2 gleaming 3D bronze church bells!
    ab.add_beam(lrt.pt(-twu + 0.45, 0.0, yt0 + 16.4), lrt.pt(twu - 0.45, 0.0, yt0 + 16.4), 0.24, 0.28, M_TIMBER)
    for bu, br in ((-0.62, 0.56), (0.62, 0.46)):
        ab.add_lathe(lrt.pt(bu, 0.0, yt0 + 14.85), [
            (br, 0.0), (br * 0.78, 0.32), (br * 0.64, 0.88), (br * 0.38, 1.25), (0.12, 1.45),
        ], 12, M_BRONZE, 1.5, smooth=True)
    # Belfry cornice & sleek overhanging dark-slate pyramid cap (18.0..20.2 m) + tall minimalist Latin cross (20.2..23.2 m)!
    lrt.box(ab, -twu - 0.18, twu + 0.18, -twv - 0.18, twv + 0.18, yt0 + 17.85, yt0 + 18.25, M_CONC, M_RSLATE, 2.5)
    p_cap = lrt.pt(0.0, 0.0, yt0 + 18.22)
    ab.add_lathe(p_cap, [(2.55, 0.0), (1.35, 1.05), (0.08, 2.05)], 4, M_RSLATE, 3.0, smooth=False, phase=math.pi / 4.0)
    # Tall modernist dark-steel/gold Latin cross
    ab.add_beam(p_cap + Vector((0, 0, 1.85)), p_cap + Vector((0, 0, 4.95)), 0.11, 0.11, M_DARK)
    ab.add_beam(p_cap + Vector((-0.88, 0, 3.95)), p_cap + Vector((0.88, 0, 3.95)), 0.11, 0.11, M_DARK)

    # Low stone cemetery boundary wall along north terrace behind vestry (leaving road & lawns completely clear!)
    lr.box(ab, -12.2, -11.5, -7.8, 7.8, y_min - 3.0, y0 + 1.05, M_QUARRY_GREY, M_CONC, 3.4)

    # 3. Up to 38 deduped Burgwald village houses inside mask (exclude hall, north annex & campanile!)
    rng = random.Random(10503)
    cands = []
    for o in obbs_sec3:
        if not _in_mask(o, mask) or o["area"] < 24.0:
            continue
        if math.hypot(o["cx"] - (-35243.33), o["cz"] - 22410.41) < 15.0:
            continue
        if math.hypot(o["cx"] - (-35260.46), o["cz"] - 22422.96) < 8.0:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.2)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5)

    return export_w105_glb(ab, mats, "Frankenberg_Haubern_Kirche", stem)


# ==============================================================================
# 4. LICHTENFELS-FUERSTENBERG — 1:1 Wikimedia St. Michaeliskirche
# ==============================================================================
def build_fuerstenberg(obbs_sec4):
    stem = "lichtenfels_fuerstenberg_michaeliskirche"
    zone = "sec4"
    ax, az = ANCHORS[stem]
    mask = MASKS[stem]
    clear_scene()
    mats = make_w105_materials()
    fr = LocalFrame(ax, az, zone)
    ab = ArchBuilder()

    # Exact 1:1 Wikimedia (08_wiki_fuerstenberg_a/c, sec4_1/2) & HVBG footprints:
    #   Axis deg = -37.4 (+u = NE toward Choir & East Tower, +v = SSE = South Photo Elevation!)
    #   West Main Nave:   (-39829.23, 9467.37) 15.20 x 12.37 m, h=14.5 m
    #   Middle Choir Bay: (-39820.65, 9460.60)  8.05 x  7.08 m, h=11.4 m
    #   East Stone Tower: (-39815.57, 9457.22)  5.37 x  5.64 m, h=20.8 m (23.8 m w/ finial!)
    lr = LocalRot(fr, -39823.0, 9463.0, -37.4)
    y_min, _, y0 = lr.min_max_h(-14.5, 13.0, -6.5, 9.5)

    # 1. West Main Nave (u in [-14.2, +0.4], v in [-5.8, +5.8]) — Rugged Grey Bruchstein + Pale Limestone Quoins + Charcoal Roof!
    nu0, nu1, nv0, nv1 = -14.2, 0.4, -5.8, 5.8
    nc_u = 0.5 * (nu0 + nu1)
    y_eave_n = y0 + 6.2
    h_ridge_n = 7.9
    lr.box(ab, nu0, nu1, nv0, nv1, y_min - 7.5, y_eave_n, M_QUARRY_GREY, M_RCHARCOAL, 3.6)
    add_gabled_roof(ab, lr, 0.5 * (nu1 - nu0), 5.8, y_eave_n, h_ridge_n, M_RCHARCOAL, M_QUARRY_GREY, overhang=0.42, uc=nc_u, vc=0.0)
    for (uc, vc, su, sv) in ((nu0, nv0, 1, 1), (nu0, nv1, 1, -1), (nu1, nv0, -1, 1), (nu1, nv1, -1, -1)):
        _add_corner_quoins(ab, lr, uc, vc, su, sv, y0 - 0.6, y_eave_n - 0.1, M_LIMESTONE, 0.54)

    # 1:1 South Nave Facade (08_wiki_fuerstenberg_a.jpg):
    #   Left large round-arched multi-pane window, small middle segmental window, center pointed Gothic portal, high narrow arched window!
    add_recessed_window(ab, lr, "S", -11.4, y0 + 1.85, y0 + 4.95, 1.68, nv1, M_LIMESTONE, M_GLASS, M_LIMESTONE, 0.24, False, M_TIMBER, arched=True)
    add_recessed_window(ab, lr, "S", -7.7,  y0 + 2.35, y0 + 4.35, 1.12, nv1, M_LIMESTONE, M_GLASS, M_LIMESTONE, 0.22, False, M_TIMBER, arched=False)
    _add_pointed_portal(ab, lr, "S", -4.7, nv1, y0 + 0.08, 1.92, 3.15, M_LIMESTONE, M_TIMBER, 0.34)
    add_recessed_window(ab, lr, "S", -2.3,  y0 + 2.85, y0 + 4.95, 0.96, nv1, M_LIMESTONE, M_GLASS, M_LIMESTONE, 0.22, False, M_TIMBER, arched=True)
    # Dark paved walkway approaching South portal (08_wiki_fuerstenberg_a.jpg)
    lr.box(ab, -5.85, -3.55, nv1 + 0.15, nv1 + 5.6, y0 - 0.35, y0 + 0.08, M_RCHARCOAL, M_RCHARCOAL, 2.5)
    # Wooden dark churchyard notice box (Schaukasten) right of portal
    lr.box(ab, -1.65, -0.75, nv1 + 0.02, nv1 + 0.24, y0 + 1.45, y0 + 2.25, M_TIMBER, M_TIMBER, 1.5)

    # 1:1 West Gable (08_wiki_fuerstenberg_c.jpg): Twin tall narrow arched windows + high attic arched window!
    for wv in (-2.05, 2.05):
        add_recessed_window(ab, lr, "W", wv, y0 + 1.75, y0 + 4.85, 1.05, nu0, M_LIMESTONE, M_GLASS, M_LIMESTONE, 0.22, False, M_TIMBER, arched=True)
    add_recessed_window(ab, lr, "W", 0.0, y0 + 7.25, y0 + 9.25, 0.90, nu0, M_LIMESTONE, M_GLASS, M_LIMESTONE, 0.20, False, M_TIMBER, arched=True)

    # 1:1 North Nave Facade (08_wiki_sec4_2.jpg): 3 rhythmic arched windows + pale limestone surrounds
    for wu in (-11.2, -7.2, -3.2):
        add_recessed_window(ab, lr, "N", wu, y0 + 2.15, y0 + 4.90, 1.25, nv0, M_LIMESTONE, M_GLASS, M_LIMESTONE, 0.22, False, M_TIMBER, arched=True)

    # 2. Middle Lower Choir Bay (u in [+0.2, +6.6], v in [-4.4, +4.4]) — Lower Charcoal Roof!
    cu0, cu1, cv0, cv1 = 0.2, 6.6, -4.4, 4.4
    cc_u = 0.5 * (cu0 + cu1)
    y_eave_c = y0 + 5.65
    h_ridge_c = 5.55
    lr.box(ab, cu0, cu1, cv0, cv1, y_min - 7.5, y_eave_c, M_QUARRY_GREY, M_RCHARCOAL, 3.6)
    add_gabled_roof(ab, lr, 0.5 * (cu1 - cu0), 4.4, y_eave_c, h_ridge_c, M_RCHARCOAL, M_QUARRY_GREY, overhang=0.38, uc=cc_u, vc=0.0)
    _add_corner_quoins(ab, lr, cu1, cv1, -1, -1, y0 - 0.5, y_eave_c - 0.1, M_LIMESTONE, 0.52)
    _add_corner_quoins(ab, lr, cu1, cv0, -1, 1, y0 - 0.5, y_eave_c - 0.1, M_LIMESTONE, 0.52)

    # 1:1 South Choir Highlight (08_wiki_fuerstenberg_a.jpg): VIVID RED-SANDSTONE Gothic Tracery Lancet Window!
    add_gothic_tracery_window(ab, lr, "S", 3.25, y0 + 1.45, y0 + 5.15, 1.82, cv1, M_REDSAND, M_GLASS, M_REDSAND, 0.30, with_oculus=True)
    # 1:1 North Choir Highlight (08_wiki_sec4_1 & sec4_2): Massive stepped pale-limestone buttress + splayed Romanesque lancet!
    _add_stepped_buttress(ab, lr, "N", 0.95, cv0, y_min - 6.0, y_eave_c - 0.45, 0.92, 1.25, M_LIMESTONE, M_RSLATE)
    add_recessed_window(ab, lr, "N", 3.65, y0 + 1.95, y0 + 4.35, 1.05, cv0, M_LIMESTONE, M_GLASS, M_LIMESTONE, 0.30, False, M_DARK, arched=True)

    # 3. East Square Chancel Tower (u in [+6.4, +12.4], v in [-3.1, +3.1]) — 1:1 Bulbous Dark-Slate Welsche Haube!
    tu0, tu1, tv0, tv1 = 6.4, 12.4, -3.1, 3.1
    tc_u, tc_v = 0.5 * (tu0 + tu1), 0.0
    y_t_stone = y0 + 10.6
    lr.box(ab, tu0, tu1, tv0, tv1, y_min - 7.5, y_t_stone, M_QUARRY_GREY, M_RSLATE, 3.6)
    for (uc, vc, su, sv) in ((tu0, tv0, 1, 1), (tu0, tv1, 1, -1), (tu1, tv0, -1, 1), (tu1, tv1, -1, -1)):
        _add_corner_quoins(ab, lr, uc, vc, su, sv, y0 - 0.5, y_t_stone - 0.15, M_LIMESTONE, 0.52)
    # Horizontal limestone string course cornice + South arched wooden side door + small semicircular lunette window!
    lr.box(ab, tu0 - 0.12, tu1 + 0.12, tv0 - 0.12, tv1 + 0.12, y0 + 6.30, y0 + 6.56, M_LIMESTONE, M_LIMESTONE, 2.4)
    _add_pointed_portal(ab, lr, "S", tc_u, tv1, y0 + 0.10, 1.30, 2.55, M_LIMESTONE, M_TIMBER, 0.28)
    add_recessed_window(ab, lr, "S", tc_u, y0 + 7.25, y0 + 8.15, 0.95, tv1, M_LIMESTONE, M_DARK, M_LIMESTONE, 0.22, True, arched=True)
    add_recessed_window(ab, lr, "N", tc_u, y0 + 7.25, y0 + 8.15, 0.95, tv0, M_LIMESTONE, M_DARK, M_LIMESTONE, 0.22, True, arched=True)
    add_recessed_window(ab, lr, "E", 0.0,  y0 + 3.20, y0 + 5.20, 0.95, tu1, M_LIMESTONE, M_GLASS, M_LIMESTONE, 0.24, False, M_TIMBER, arched=True)

    # Flared dark-slate hip eaves -> octagonal dark-slate shingled belfry -> bulbous Baroque Welsche Haube onion dome!
    lr.box(ab, tu0 - 0.30, tu1 + 0.30, tv0 - 0.30, tv1 + 0.30, y_t_stone - 0.15, y_t_stone + 0.25, M_RSLATE, M_RSLATE, 3.0)
    p_t = lr.pt(tc_u, tc_v, y_t_stone + 0.20)
    ab.add_lathe(p_t, [
        (3.85, 0.0), (2.82, 0.95), (2.68, 1.25),
        (2.68, 4.95), (2.92, 5.25),
        (2.98, 6.20), (2.60, 7.45), (1.85, 8.75), (0.95, 9.85), (0.06, 11.15),
    ], 8, M_RSLATE, 3.0, smooth=False, phase=math.pi / 8.0)

    # Paired dark-louvered arched belfry openings (08_wiki_fuerstenberg_c.jpg & sec4_2.jpg) on cardinal faces!
    r_belf = 2.68 * math.cos(math.pi / 8.0)
    for ang_deg in (90, -90, 0, 180):
        ang = math.radians(ang_deg)
        nv = (lr.eu * math.cos(ang) + lr.ev * math.sin(ang)).normalized()
        rv = Vector((0, 0, 1)).cross(nv).normalized()
        for off_r in (-0.48, 0.48):
            pc_b = p_t + nv * r_belf + rv * off_r + Vector((0, 0, 3.05))
            _add_louver_vent(ab, pc_b, nv, 0.68, 1.48, M_RSLATE, M_DARK, 7, arched=True)
    _add_finial_cross(ab, p_t + Vector((0, 0, 11.05)), h_rod=2.15, r_orb=0.20, with_cock=False)

    # 4. 1:1 Pale-Ashlar Churchyard Retaining Wall & War Memorial Cross (08_wiki_fuerstenberg_c.jpg!)
    lr.box(ab, -16.8, -6.2, 8.6, 9.3, y_min - 4.0, y0 + 1.25, M_LIMESTONE, M_LIMESTONE, 3.0)
    lr.box(ab, -16.9, -6.1, 8.5, 9.4, y0 + 1.22, y0 + 1.40, M_CONC, M_CONC, 2.5)
    # Tall carved stone memorial cross (Ehrenmal) inside retaining wall corner
    lr.box(ab, -11.4, -9.8, 7.2, 8.4, y0 - 0.8, y0 + 1.65, M_LIMESTONE, M_LIMESTONE, 2.0)
    lr.box(ab, -10.95, -10.25, 7.50, 8.10, y0 + 1.60, y0 + 4.35, M_LIMESTONE, M_LIMESTONE, 2.0)
    lr.box(ab, -11.65, -9.55, 7.52, 8.08, y0 + 3.05, y0 + 3.68, M_LIMESTONE, M_LIMESTONE, 2.0)
    add_sign_plate(ab, lr.pt(-10.6, 8.44, y0 + 1.25), lr.ev, Vector((0, 0, 1)), 0.95, 0.95, "fuerstenberg_mem", M_ATLAS, M_LIMESTONE, 0.06)
    # Heritage plaque mounted on SW retaining wall facing road
    add_sign_plate(ab, lr.pt(-14.2, 9.36, y0 + 0.88), lr.ev, Vector((0, 0, 1)), 2.55, 1.22, "fuerstenberg", M_ATLAS, M_DARK, 0.08)

    # 5. Up to 38 deduped Waldeck half-timbered & slate-clad hilltop town houses
    rng = random.Random(10504)
    cands = []
    for o in obbs_sec4:
        if not _in_mask(o, mask) or o["area"] < 24.0:
            continue
        if math.hypot(o["cx"] - (-39823.0), o["cz"] - 9463.0) < 17.5:
            continue
        cands.append(o)
    for o in _dedup_obbs(cands, 7.2)[:38]:
        add_village_house(ab, fr, o, rng, max_floors=3, skirt=8.0, waldeck_slate=True)

    return export_w105_glb(ab, mats, "Lichtenfels_Fuerstenberg_Michaeliskirche", stem)


def main():
    obbs = _load_obbs()
    stats = [
        build_roda(obbs["sec1"]),
        build_schemmern(obbs["sec2"]),
        build_haubern(obbs["sec3"]),
        build_fuerstenberg(obbs["sec4"]),
    ]
    print("\n=== WAVE 105 BUILD SUMMARY ===")
    for name, (tris, kb) in zip(ANCHORS.keys(), stats):
        print(f"  {name:44s}: {tris:6d} tris | {kb / 1024.0:.2f} MB")


if __name__ == "__main__":
    main()
