#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 92 — 4 Museum-Grade 1:1 Wikimedia-Referenced Hesse Village Landmarks (Zero Cyrillic):
  1. frielendorf_lenderscheid_kirche.glb  — 1735-1740 White Baroque Hall Church (Mansard Roof, Sandstone Quoins, Slate Welsche Haube)
  2. fritzlar_obermoellrich_kirche.glb    — 1388 Quarry-Stone East Choir + 1755 Crimson-Timber Stockwerkfachwerk West Nave & East Slate Haube
  3. voehl_dorfitter_bartholomaeus.glb    — 13th-c./1628 Quarry-Stone East Choir + 1676 Exposed Oak Fachwerk Nave, Slate Roof & Dachreiter
  4. hauneck_unterhaun_kirche.glb         — 1736-1738 Golden-Ochre Baroque Saalkirche, Red Sandstone Portal & Crimson-Louvered Slate/White Dachreiter

Run under:
  flock /tmp/drivesim_blender.lock nice -n 15 blender --background --python-exit-code 1 --python build_kassel_wave92.py
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

W92_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave92_v300"
sys.path.insert(0, W92_DIR)

from wave92_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_CREAM, M_WHITE, M_GOLDPLAST, M_OCHRE, M_REDSAND, M_QUARRY,
    M_FW_DARK, M_FW_RED, M_FW_OAK, M_RSLATE, M_RCLAY, M_RBROWN,
    M_GLASS, M_DARK, M_TIMBER, M_REDBEAM, M_OAKBEAM, M_GOLD, M_CONC, M_ATLAS,
    terrain_h, clear_scene, make_w92_materials, LocalFrame, LocalRot, ArchBuilder,
    add_sign_plate, add_recessed_window, add_gabled_roof, add_half_hipped_roof,
    add_village_house, export_w92_glb,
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
    """Alternating dressed 3D sandstone corner quoins (Eckquaderung)."""
    y = y0
    idx = 0
    while y + step_h * 0.6 < y1:
        yt = min(y1, y + step_h - 0.04)
        lu = 0.68 if (idx % 2 == 0) else 0.42
        lv = 0.42 if (idx % 2 == 0) else 0.68
        u0 = u_corner - (0.06 if su > 0 else lu)
        u1 = u_corner + (lu if su > 0 else 0.06)
        v0 = v_corner - (0.06 if sv > 0 else lv)
        v1 = v_corner + (lv if sv > 0 else 0.06)
        # Ensure proper ordering
        ua, ub = min(u0, u1), max(u0, u1)
        va, vb = min(v0, v1), max(v0, v1)
        lr.box(ab, ua, ub, va, vb, y, yt, mat, mat, 1.8)
        y += step_h
        idx += 1


def _add_arb_window(ab, p_center, normal, right, w, h, m_frame, m_glass, m_sill, m_mullion, depth=0.22):
    """Recessed rectangular window with stone surround and multi-pane mullions on any arbitrary face."""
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
    ab.add_beam(gp[0] + out, gp[3] + out, 0.13, depth * 0.60, m_frame)
    ab.add_beam(gp[1] + out, gp[2] + out, 0.13, depth * 0.60, m_frame)
    ab.add_beam(gp[3] - r * 0.06 + out, gp[2] + r * 0.06 + out, 0.15, depth * 0.66, m_frame)
    ab.add_beam(gp[0] - r * 0.09 + n * (0.07 + depth * 0.44), gp[1] + r * 0.09 + n * (0.07 + depth * 0.44), 0.14, depth * 0.78, m_sill)
    # Multi-pane sash mullions
    ab.add_beam(p_center + n * 0.055 - u * hh, p_center + n * 0.055 + u * hh, 0.055, 0.06, m_mullion)
    for frac in (-0.42, 0.0, 0.42):
        ab.add_beam(p_center + n * 0.055 - r * hw + u * (hh * frac), p_center + n * 0.055 + r * hw + u * (hh * frac), 0.048, 0.055, m_mullion)


def _add_louver_vent(ab, p_center, normal, w, h, m_frame, m_slat, n_slats=6):
    """Arched/rectangular belfry sound louver vent (Schallladen) on tower facet."""
    n = normal.normalized()
    u = Vector((0.0, 0.0, 1.0))
    r = u.cross(n).normalized()
    hw, hh = w * 0.5, h * 0.5
    p0 = p_center + n * 0.04 - r * hw - u * hh
    p1 = p_center + n * 0.04 + r * hw - u * hh
    p2 = p_center + n * 0.04 + r * hw + u * hh
    p3 = p_center + n * 0.04 - r * hw + u * hh
    ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M_DARK)
    # Frame
    out = n * 0.08
    ab.add_beam(p0 + out, p3 + out, 0.09, 0.09, m_frame)
    ab.add_beam(p1 + out, p2 + out, 0.09, 0.09, m_frame)
    ab.add_beam(p3 + out, p2 + out, 0.11, 0.10, m_frame)
    ab.add_beam(p0 + out, p1 + out, 0.10, 0.10, m_frame)
    # Horizontal louver slats
    for k in range(n_slats):
        t = (k + 0.5) / n_slats
        zz = -hh + t * h
        ab.add_beam(p_center + n * 0.075 - r * (hw * 0.88) + u * zz,
                    p_center + n * 0.075 + r * (hw * 0.88) + u * zz, 0.055, 0.075, m_slat)


def _add_finial(ab, base_pt, h_rod=1.55, r_orb=0.22, weathercock=True, mat_orb=M_GOLD, mat_rod=M_DARK):
    """Tower finial rod, golden orb, and cross or weathercock."""
    ab.add_textured_cyl(base_pt, base_pt + Vector((0, 0, h_rod)), 0.055, 0.025, 8, mat_rod)
    ab.add_lathe(base_pt + Vector((0, 0, h_rod * 0.34)),
                 [(0.01, -r_orb), (r_orb * 0.85, -r_orb * 0.5), (r_orb, 0.0), (r_orb * 0.85, r_orb * 0.5), (0.01, r_orb)],
                 10, mat_orb, 1.0, smooth=True)
    if weathercock:
        c_pt = base_pt + Vector((0, 0, h_rod * 0.90))
        ab.add_beam(c_pt + Vector((-0.36, 0, 0)), c_pt + Vector((0.36, 0, 0)), 0.05, 0.14, mat_orb)
        ab.add_beam(c_pt + Vector((0.18, 0, 0.04)), c_pt + Vector((0.34, 0, 0.24)), 0.05, 0.11, mat_orb)
        ab.add_beam(c_pt + Vector((-0.24, 0, 0.02)), c_pt + Vector((-0.44, 0, 0.20)), 0.04, 0.10, mat_orb)
    else:
        c_pt = base_pt + Vector((0, 0, h_rod * 0.82))
        ab.add_beam(c_pt + Vector((-0.42, 0, 0)), c_pt + Vector((0.42, 0, 0)), 0.055, 0.055, mat_rod)
        ab.add_beam(c_pt + Vector((0, -0.42, 0)), c_pt + Vector((0, 0.42, 0)), 0.055, 0.055, mat_rod)


def _add_heritage_board(ab, fr, wx, wz, zone, normal, key, w=2.25, h=1.18):
    gy = terrain_h(wx, wz, zone)
    n = normal.normalized()
    up = Vector((0.0, 0.0, 1.0))
    r = up.cross(n).normalized()
    c = fr.pt(wx, wz, gy + 1.55)
    for s in (-0.84, 0.84):
        ab.add_beam(fr.pt(wx, wz, gy - 1.5) + r * s, c + r * s + up * 0.52, 0.09, 0.09, M_DARK)
    add_sign_plate(ab, c, n, up, w, h, key, M_ATLAS, M_DARK, 0.08)


# ==============================================================================
# SECTOR 1: FRIELENDORF-LENDERSCHEID — 1735-1740 BAROQUE EV. KIRCHE (1:1 PHOTO)
# ==============================================================================
def build_lenderscheid(obbs):
    clear_scene()
    mats = make_w92_materials()
    stem = "frielendorf_lenderscheid_kirche"
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "sec1")
    ab = ArchBuilder()

    # Exact HVBG axis: deg=+49.7 (+u=SE polygonal 3/8 choir, -u=NW tower end, +v=SW street corner!)
    cx, cz, deg = -1824.2, 31722.3, 49.7
    lr = LocalRot(fr, cx, cz, deg)
    y_min, _, y_avg = lr.min_max_h(-7.0, 8.2, -4.6, 4.6)
    y_base = y_min - 7.5
    y_plinth = y_avg + 0.55
    y_eave = y_avg + 5.95

    # 6-vertex polygonal footprint: rectangular NW nave + 3/8 chamfered SE choir apse
    poly = [
        (-6.8, -4.6),   # 0: N-NW corner
        ( 4.1, -4.6),   # 1: N choir bend
        ( 7.9, -2.0),   # 2: NE choir apex
        ( 7.9,  2.0),   # 3: SE choir apex
        ( 4.1,  4.6),   # 4: S choir bend
        (-6.8,  4.6),   # 5: S-NW corner
    ]
    n_p = len(poly)

    # Plinth (warm sandstone) + crisp whitewashed Baroque walls + projecting white cornice
    for i in range(n_p):
        j = (i + 1) % n_p
        u0, v0 = poly[i]
        u1, v1 = poly[j]
        seg_l = math.hypot(u1 - u0, v1 - v0)
        # Note: in Blender LocalRot, (u, v) clockwise/CCW check:
        # eu x ev = (c,-s,0) x (-s,-c,0) = (0,0,-1) -> so going from poly[j] to poly[i] faces outward!
        p0b = lr.pt(u0, v0, y_base);   p1b = lr.pt(u1, v1, y_base)
        p0p = lr.pt(u0, v0, y_plinth); p1p = lr.pt(u1, v1, y_plinth)
        p0t = lr.pt(u0, v0, y_eave);   p1t = lr.pt(u1, v1, y_eave)
        ab.add_quad(p1b, p0b, p0p, p1p, [(0, 0), (seg_l / 3.5, 0), (seg_l / 3.5, (y_plinth - y_base) / 3.5), (0, (y_plinth - y_base) / 3.5)], M_OCHRE)
        ab.add_quad(p1p, p0p, p0t, p1t, [(0, 0), (seg_l / 4.0, 0), (seg_l / 4.0, (y_eave - y_plinth) / 4.0), (0, (y_eave - y_plinth) / 4.0)], M_WHITE)
        # Projecting Baroque eave cornice trim
        ab.add_beam(p0t + Vector((0, 0, -0.08)), p1t + Vector((0, 0, -0.08)), 0.28, 0.24, M_WHITE)

    # Alternating warm sandstone corner quoins (Eckquaderung) on ALL 6 polygonal corners (1:1 photo!)
    for idx_c, (uc, vc) in enumerate(poly):
        y = y_plinth + 0.02
        step_idx = 0
        # Outward radial direction at corner
        rad_len = max(0.1, math.hypot(uc - 0.4, vc))
        ru, rv = (uc - 0.4) / rad_len, vc / rad_len
        while y + 0.35 < y_eave - 0.12:
            yt = min(y_eave - 0.12, y + 0.48)
            sz = 0.56 if (step_idx % 2 == 0) else 0.36
            lr.box(ab, uc - sz * 0.5 + ru * 0.06, uc + sz * 0.5 + ru * 0.06,
                   vc - sz * 0.5 + rv * 0.06, vc + sz * 0.5 + rv * 0.06, y, yt, M_OCHRE, M_OCHRE, 1.8)
            y += 0.52
            step_idx += 1

    # Tall rectangular Baroque windows with warm sandstone surrounds & crisp white sash mullions (1:1 photo!)
    for pu in (-4.4, -1.2, 2.0):
        add_recessed_window(ab, lr, "S", pu, y_avg + 1.45, y_avg + 4.90, 1.25, 4.6, M_OCHRE, M_GLASS, M_OCHRE, 0.22, fast=False, m_mullion=M_WHITE)
        add_recessed_window(ab, lr, "N", pu, y_avg + 1.45, y_avg + 4.90, 1.25, -4.6, M_OCHRE, M_GLASS, M_OCHRE, 0.22, fast=False, m_mullion=M_WHITE)

    # 3 Polygonal SE choir windows (1 centered on each chamfered facet: 1->2, 2->3, 3->4)
    for i in (1, 2, 3):
        u0, v0 = poly[i]
        u1, v1 = poly[(i + 1) % n_p]
        um, vm = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        p0 = lr.pt(u0, v0, y_avg + 3.18)
        p1 = lr.pt(u1, v1, y_avg + 3.18)
        edge = (p0 - p1).normalized()
        out_n = edge.cross(Vector((0, 0, 1))).normalized()
        # Verify outward from church center
        if out_n.dot(lr.pt(um, vm, y_avg + 3.18) - lr.pt(0.0, 0.0, y_avg + 3.18)) < 0:
            out_n = -out_n
            edge = -edge
        _add_arb_window(ab, lr.pt(um, vm, y_avg + 3.18), out_n, edge, 1.25, 3.45, M_OCHRE, M_GLASS, M_OCHRE, M_WHITE, 0.22)

    # NW entrance portal (u=-6.8, v=0) with sandstone surround & dark oak double doors
    lr.box(ab, -7.12, -6.78, -1.22, 1.22, y_avg - 0.1, y_avg + 3.25, M_OCHRE, M_OCHRE, 2.0)
    lr.box(ab, -7.18, -6.92, -0.88, 0.88, y_avg - 0.1, y_avg + 2.85, M_TIMBER, M_TIMBER, 2.0)
    add_recessed_window(ab, lr, "W", 0.0, y_avg + 3.70, y_avg + 5.10, 1.10, -6.8, M_OCHRE, M_GLASS, M_OCHRE, 0.20, fast=False, m_mullion=M_WHITE)

    # Two-tier Baroque clay-tile MANSARDWALMDACH over the full 6-sided polygonal footprint (1:1 photo!)
    eave_ring = [
        (-7.22, -5.02), (4.25, -5.02), (8.32, -2.22),
        ( 8.32,  2.22), (4.25,  5.02), (-7.22,  5.02),
    ]
    break_ring = [
        (-6.25, -4.05), (3.95, -4.05), (7.15, -1.68),
        ( 7.15,  1.68), (3.95,  4.05), (-6.25,  4.05),
    ]
    y_e0 = y_eave - 0.14
    y_brk = y_eave + 2.82
    y_rdg = y_eave + 5.65
    # Lower steep mansard tier
    for i in range(n_p):
        j = (i + 1) % n_p
        ea = lr.pt(*eave_ring[i], y_e0);  eb = lr.pt(*eave_ring[j], y_e0)
        ba = lr.pt(*break_ring[i], y_brk); bb = lr.pt(*break_ring[j], y_brk)
        su = (eb - ea).length / 3.8
        sl = (ba - ea).length / 3.8
        ab.add_quad(eb, ea, ba, bb, [(0, 0), (su, 0), (su, sl), (0, sl)], M_RBROWN)
        # Crisp mansard break molding strip
        ab.add_beam(ba, bb, 0.16, 0.16, M_DARK)

    # Upper shallower hipped tier meeting central ridge r_nw -> r_se
    r_nw = lr.pt(-3.5, 0.0, y_rdg)
    r_se = lr.pt( 4.0, 0.0, y_rdg)
    bpts = [lr.pt(*p, y_brk) for p in break_ring]
    # North upper slope (0->1)
    ab.add_quad(bpts[1], bpts[0], r_nw, r_se, [(0, 0), (2.6, 0), (2.6, 1.4), (0, 1.4)], M_RBROWN)
    # South upper slope (4->5)
    ab.add_quad(bpts[5], bpts[4], r_se, r_nw, [(0, 0), (2.6, 0), (2.6, 1.4), (0, 1.4)], M_RBROWN)
    # West hip triangle (5->0)
    ab.add_tri(bpts[0], bpts[5], r_nw, [(0, 0), (2.2, 0), (1.1, 1.4)], M_RBROWN)
    # Polygonal SE upper hip facets (1->2, 2->3, 3->4) all meeting r_se!
    for i in (1, 2, 3):
        j = (i + 1) % n_p
        ab.add_tri(bpts[j], bpts[i], r_se, [(0, 0), (1.3, 0), (0.65, 1.4)], M_RBROWN)
    # Small metal finial on SE hip apex (exact detail in photo!)
    _add_finial(ab, r_se, h_rod=0.95, r_orb=0.11, weathercock=False, mat_orb=M_CONC, mat_rod=M_DARK)

    # NW Octagonal Dark-Slate Baroque Dachreiter with bulbous Welsche Haube & lantern (1:1 photo, total ~22.3m!)
    tc = lr.pt(-4.35, 0.0, 0.0)
    # Octagonal shaft riding the NW mansard ridge (y_eave + 3.4 .. y_eave + 7.9)
    ab.add_lathe(
        Vector((tc.x, tc.y, y_eave + 3.35 - fr.ay)),
        [
            (1.74, 0.0), (1.72, 4.45),
            (1.98, 4.65), (1.96, 4.88),   # projecting cornice
            (1.94, 5.15), (2.06, 5.85), (1.95, 6.65), (1.58, 7.30), (1.02, 7.75),  # bulbous Welsche Haube!
            (1.06, 7.92), (0.94, 8.05),   # lantern neck
            (0.94, 10.15),                # slender octagonal slate lantern shaft!
            (1.14, 10.30), (1.10, 10.48), # upper lantern cornice
            (1.00, 10.75), (0.72, 11.25), (0.34, 11.75), (0.08, 12.15),  # upper bell cap!
        ],
        8, M_RSLATE, 3.0, smooth=False, phase=math.pi / 8.0
    )
    # Dark arched louver vents around the octagonal drum (facing cardinal directions in church frame)
    for ang_deg in (0, 90, 180, 270):
        ar = math.radians(ang_deg)
        dn = (lr.eu * math.cos(ar) + lr.ev * math.sin(ar)).normalized()
        lp = Vector((tc.x, tc.y, y_eave + 6.15 - fr.ay)) + dn * 1.62
        _add_louver_vent(ab, lp, dn, 0.84, 1.48, M_DARK, M_DARK, n_slats=6)
    # Tiny cute slate dormer hatch on the SE slope of the onion dome (exact detail in photo!)
    dp = Vector((tc.x, tc.y, y_eave + 9.45 - fr.ay)) + lr.eu * 1.92
    ab.add_beam(dp - Vector((0, 0, 0.35)), dp + Vector((0, 0, 0.35)), 0.56, 0.42, M_RSLATE)
    ab.add_beam(dp + lr.eu * 0.22 - Vector((0, 0, 0.22)), dp + lr.eu * 0.22 + Vector((0, 0, 0.22)), 0.28, 0.08, M_DARK)
    # Finial orb & ornate wrought-iron cross (total height ~22.2m matching HVBG 21.1m!)
    _add_finial(ab, Vector((tc.x, tc.y, y_eave + 15.50 - fr.ay)), h_rod=1.65, r_orb=0.18, weathercock=False, mat_orb=M_CONC, mat_rod=M_DARK)

    # Classic yellow Hessian corner road signpost right at the SW-SE street corner (1:1 photo!)
    rx, rz = lr.wxz(3.2, 6.2)
    rgy = terrain_h(rx, rz, "sec1")
    rn = lr.ev.normalized()
    ru = Vector((0, 0, 1))
    rr = ru.cross(rn).normalized()
    for s in (-0.52, 0.52):
        ab.add_beam(fr.pt(rx, rz, rgy - 1.2) + rr * s, fr.pt(rx, rz, rgy + 1.55) + rr * s, 0.07, 0.07, M_CONC)
    add_sign_plate(ab, fr.pt(rx, rz, rgy + 1.18), rn, ru, 1.55, 0.78, "road_sign", M_ATLAS, M_DARK, 0.06)

    # Clean EN/DE heritage board on SW churchyard apron (facing SW)
    sx, sz = lr.wxz(-4.6, 6.6)
    _add_heritage_board(ab, fr, sx, sz, "sec1", lr.ev, "lenderscheid")

    # Village context: up to 38 deduped HVBG houses (excluding church footprint < 16m)
    rng = random.Random(9201)
    mask = MASKS[stem]
    cands = [
        o for o in obbs["sec1"]
        if _in_mask(o, mask) and o["area"] >= 26.0
        and math.hypot(o["cx"] - cx, o["cz"] - cz) > 16.5
    ]
    kept = _dedup_obbs(cands, 7.0)[:38]
    for o in kept:
        add_village_house(ab, fr, o, rng)

    print(f"[W92-SEC1] Lenderscheid: {len(kept)} HVBG village houses + 1735-1740 Baroque Ev. Kirche (h=22.2m)")
    return export_w92_glb(ab, mats, "Frielendorf_Lenderscheid_Kirche", stem)


# ==============================================================================
# SECTOR 2: FRITZLAR-OBERMOELLRICH — 1388 STONE CHOIR + 1755 CRIMSON FACHWERK NAVE
# ==============================================================================
def build_obermoellrich(obbs):
    clear_scene()
    mats = make_w92_materials()
    stem = "fritzlar_obermoellrich_kirche"
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "sec2")
    ab = ArchBuilder()

    # Exact HVBG axis: deg=-2.5 (+u=East 1388 quarry choir & East slate tower, -u=West 1755 crimson Fachwerk nave, +v=South!)
    cx, cz, deg = -5712.2, 14015.4, -2.5
    lr = LocalRot(fr, cx, cz, deg)
    y_min, _, y_avg = lr.min_max_h(-8.6, 8.6, -4.3, 4.3)
    y_base = y_min - 7.5
    y_mid = y_avg + 2.55
    y_eave = y_avg + 5.75
    hu, hv = 8.6, 4.3

    # 1) EAST CHOIR (1388 Teutonic Order Chapel, u=-0.4..+8.6): full-height rough quarry stone!
    lr.box(ab, -0.4, hu, -hv, hv, y_base, y_eave, M_QUARRY, M_CONC, 3.6)
    # Alternating dressed sandstone corner quoins (Eckquaderung) on SE & NE corners (1:1 photo!)
    _add_corner_quoins(ab, lr, hu,  hv, -1, -1, y_avg - 0.3, y_eave - 0.1, M_OCHRE, 0.50)
    _add_corner_quoins(ab, lr, hu, -hv, -1,  1, y_avg - 0.3, y_eave - 0.1, M_OCHRE, 0.50)
    # Large sandstone-framed choir window on South & North choir walls + East choir window
    add_recessed_window(ab, lr, "S", 3.9, y_avg + 1.55, y_avg + 4.55, 1.75, hv, M_OCHRE, M_GLASS, M_OCHRE, 0.24, fast=False, m_mullion=M_DARK)
    add_recessed_window(ab, lr, "N", 3.9, y_avg + 1.55, y_avg + 4.55, 1.75, -hv, M_OCHRE, M_GLASS, M_OCHRE, 0.24, fast=False, m_mullion=M_DARK)
    add_recessed_window(ab, lr, "E", 0.0, y_avg + 1.85, y_avg + 4.45, 1.35, hu, M_OCHRE, M_GLASS, M_OCHRE, 0.24, fast=False, m_mullion=M_DARK)

    # 2) WEST NAVE (1755 Hybrid Quarry Stone Ground + Crimson-Red 3D Stockwerkfachwerk Upper, u=-8.6..-0.4)!
    lr.box(ab, -hu, -0.35, -hv, hv, y_base, y_mid, M_QUARRY, M_CONC, 3.6)
    # Two small square sandstone-framed leaded windows in quarry ground floor (1:1 photo!)
    for pu in (-5.6, -2.5):
        add_recessed_window(ab, lr, "S", pu, y_avg + 1.15, y_avg + 2.25, 1.10, hv, M_OCHRE, M_GLASS, M_OCHRE, 0.20, fast=False, m_mullion=M_DARK)
        add_recessed_window(ab, lr, "N", pu, y_avg + 1.15, y_avg + 2.25, 1.10, -hv, M_OCHRE, M_GLASS, M_OCHRE, 0.20, fast=False, m_mullion=M_DARK)
    # West sandstone entrance doorway
    lr.box(ab, -hu - 0.28, -hu + 0.05, -1.05, 1.05, y_avg - 0.2, y_avg + 2.45, M_OCHRE, M_OCHRE, 2.0)
    lr.box(ab, -hu - 0.34, -hu - 0.08, -0.76, 0.76, y_avg - 0.2, y_avg + 2.20, M_TIMBER, M_TIMBER, 2.0)

    # Upper Fachwerk core: crisp WHITE plaster slightly jettied (+0.08m) + SOLID CRIMSON 3D TIMBER BEAMS (M_REDBEAM)!
    fv = hv + 0.08
    lr.box(ab, -hu - 0.08, -0.35, -fv, fv, y_mid - 0.04, y_eave, M_WHITE, M_CONC, 3.8)
    # True 3D crimson Stockwerkfachwerk grid on South & North flanks + West gable wall!
    y_rail = y_mid + 1.32
    y_topb = y_eave - 0.14
    for v_face, v_out in ((fv, fv + 0.05), (-fv, -fv - 0.05)):
        # Horizontal beams: sill (Schwelle), mid-rail (Brustriegel), wall plate (Raehm)
        for yb in (y_mid + 0.06, y_rail, y_topb):
            ab.add_beam(lr.pt(-hu - 0.08, v_out, yb), lr.pt(-0.38, v_out, yb), 0.17, 0.17, M_REDBEAM)
        # 7 vertical crimson timber posts (Staender)
        posts_u = [-hu - 0.04, -7.25, -5.85, -4.45, -3.05, -1.70, -0.45]
        for pu in posts_u:
            ab.add_beam(lr.pt(pu, v_out, y_mid), lr.pt(pu, v_out, y_eave), 0.16, 0.16, M_REDBEAM)
        # Characteristic diagonal Hessian braces (Streben) in bays!
        for ua, ub in ((-hu - 0.04, -7.25), (-5.85, -4.45), (-1.70, -0.45)):
            ab.add_beam(lr.pt(ua, v_out, y_mid + 0.10), lr.pt(ub, v_out, y_topb - 0.06), 0.14, 0.14, M_REDBEAM)
        ab.add_beam(lr.pt(-4.45, v_out, y_mid + 0.10), lr.pt(-3.05, v_out, y_rail), 0.13, 0.13, M_REDBEAM)
        ab.add_beam(lr.pt(-1.70, v_out, y_mid + 0.10), lr.pt(-3.05, v_out, y_rail), 0.13, 0.13, M_REDBEAM)
    # Paired crimson-framed upper windows right in the Fachwerk bay (1:1 photo!)
    for pu in (-3.95, -3.15):
        add_recessed_window(ab, lr, "S", pu, y_rail + 0.08, y_topb - 0.12, 0.66, fv, M_REDBEAM, M_GLASS, M_REDBEAM, 0.16, fast=False, m_mullion=M_REDBEAM)
        add_recessed_window(ab, lr, "N", pu, y_rail + 0.08, y_topb - 0.12, 0.66, -fv, M_REDBEAM, M_GLASS, M_REDBEAM, 0.16, fast=False, m_mullion=M_REDBEAM)
    # West gable crimson Fachwerk timbers
    u_w = -hu - 0.12
    for yb in (y_mid + 0.06, y_rail, y_topb):
        ab.add_beam(lr.pt(u_w, -fv, yb), lr.pt(u_w, fv, yb), 0.17, 0.17, M_REDBEAM)
    for pv in (-fv, -2.2, 0.0, 2.2, fv):
        ab.add_beam(lr.pt(u_w, pv, y_mid), lr.pt(u_w, pv, y_eave), 0.16, 0.16, M_REDBEAM)

    # 3) Continuous Chocolate-Brown Clay-Tile Half-Hipped Roof (Krueppelwalmdach, 1:1 photo!)
    add_half_hipped_roof(ab, lr, hu + 0.06, fv, y_eave, 4.65, M_RBROWN, M_FW_RED, hip_frac=0.40, hip_in=1.75, overhang=0.44)
    # Metal eaves gutter & vertical rainwater downspout right at u=-0.4 junction (exact detail in photo!)
    ab.add_beam(lr.pt(-hu - 0.45, fv + 0.44, y_eave - 0.18), lr.pt(hu + 0.45, fv + 0.44, y_eave - 0.18), 0.13, 0.13, M_CONC)
    ab.add_beam(lr.pt(-0.40, fv + 0.12, y_avg - 0.2), lr.pt(-0.40, fv + 0.12, y_eave - 0.12), 0.11, 0.11, M_CONC)

    # 4) Iconic East Slate Dachturm Tower: Square Base -> Octagonal Belfry -> Bulbous Welsche Haube (1:1 photo, h=19.8m!)
    tu = 5.65
    # Square dark-slate lower tower shaft riding East roof slope (4.55 x 4.55m)
    lr.box(ab, tu - 2.28, tu + 2.28, -2.28, 2.28, y_eave + 0.6, y_eave + 5.55, M_RSLATE, M_RSLATE, 3.0)
    # Flared square-to-octagonal slate eave cornice belt
    lr.box(ab, tu - 2.52, tu + 2.52, -2.52, 2.52, y_eave + 5.45, y_eave + 5.75, M_RSLATE, M_RSLATE, 2.5)
    tc = lr.pt(tu, 0.0, 0.0)
    # Octagonal dark-slate belfry + bulbous Baroque Welsche Haube + tapered slate cone finial
    ab.add_lathe(
        Vector((tc.x, tc.y, y_eave + 5.65 - fr.ay)),
        [
            (2.28, 0.0), (1.96, 0.45),     # skirt transition
            (1.92, 3.35),                  # octagonal dark-slate belfry drum
            (2.16, 3.55), (2.12, 3.75),    # projecting belfry cornice
            (1.94, 4.05), (1.98, 4.85), (1.76, 5.65), (1.28, 6.25), (0.68, 6.65),  # bulbous dark-slate Welsche Haube!
            (0.45, 7.25), (0.28, 7.85), (0.09, 8.20),  # tapered finial cone
        ],
        8, M_RSLATE, 2.8, smooth=False, phase=math.pi / 8.0
    )
    # Crisp white-louvered arched bell openings on all 4 cardinal octagonal faces (1:1 photo!)
    for ang_deg in (0, 90, 180, 270):
        ar = math.radians(ang_deg)
        dn = (lr.eu * math.cos(ar) + lr.ev * math.sin(ar)).normalized()
        lp = Vector((tc.x, tc.y, y_eave + 7.65 - fr.ay)) + dn * 1.82
        _add_louver_vent(ab, lp, dn, 0.92, 1.55, M_DARK, M_CONC, n_slats=7)
    _add_finial(ab, Vector((tc.x, tc.y, y_eave + 13.85 - fr.ay)), h_rod=1.45, r_orb=0.19, weathercock=False, mat_orb=M_CONC, mat_rod=M_DARK)

    # 5) Terraced South Churchyard Steps, Sandstone Retaining Wall & Wrought-Iron Lamp (1:1 photo!)
    lr.box(ab, -8.5, 8.8, 5.8, 6.5, y_min - 5.5, y_avg + 0.35, M_QUARRY, M_OCHRE, 3.0)
    # Wide stone churchyard steps ascending at u=-7.8..-4.2
    for st in range(5):
        sy = y_avg - 0.95 + st * 0.24
        sv0 = 6.4 + (4 - st) * 0.42
        lr.box(ab, -7.8, -4.4, sv0, sv0 + 0.46, y_min - 4.0, sy, M_OCHRE, M_CONC, 2.0)
    # Classic dark wrought-iron churchyard lamp post on SW steps corner
    lx, lz = lr.wxz(-8.2, 8.4)
    lgy = terrain_h(lx, lz, "sec2")
    ab.add_textured_cyl(fr.pt(lx, lz, lgy - 0.8), fr.pt(lx, lz, lgy + 3.45), 0.08, 0.05, 8, M_DARK)
    ab.add_lathe(fr.pt(lx, lz, lgy + 3.45), [(0.12, 0.0), (0.26, 0.48), (0.30, 0.56), (0.04, 0.78)], 4, M_DARK, 1.0)
    ab.add_lathe(fr.pt(lx, lz, lgy + 3.52), [(0.10, 0.0), (0.21, 0.42)], 4, M_GLASS, 1.0)

    # Clean EN/DE heritage board on SE churchyard apron (facing South)
    sx, sz = lr.wxz(4.6, 8.2)
    _add_heritage_board(ab, fr, sx, sz, "sec2", lr.ev, "obermoellrich")

    # Village context: up to 38 deduped HVBG houses (excluding church footprint < 16m)
    rng = random.Random(9202)
    mask = MASKS[stem]
    cands = [
        o for o in obbs["sec2"]
        if _in_mask(o, mask) and o["area"] >= 26.0
        and math.hypot(o["cx"] - cx, o["cz"] - cz) > 16.5
    ]
    kept = _dedup_obbs(cands, 7.0)[:38]
    for o in kept:
        add_village_house(ab, fr, o, rng)

    print(f"[W92-SEC2] Obermoellrich: {len(kept)} HVBG village houses + 1388/1755 Stone & Crimson Fachwerk Kirche (h=20.0m)")
    return export_w92_glb(ab, mats, "Fritzlar_Obermoellrich_Kirche", stem)


# ==============================================================================
# SECTOR 3: VOEHL-DORFITTER — ST. BARTHOLOMAEUS (13TH-C. CHOIR + 1676 FACHWERK NAVE)
# ==============================================================================
def build_dorfitter(obbs):
    clear_scene()
    mats = make_w92_materials()
    stem = "voehl_dorfitter_bartholomaeus"
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "sec3")
    ab = ArchBuilder()

    # Exact HVBG axis: deg=-23.6 (+u=ENE lower 13th-c. quarry choir, -u=WSW taller 1676 oak Fachwerk nave, +v=SSE!)
    cx, cz, deg = -35713.2, 1919.7, -23.6
    lr = LocalRot(fr, cx, cz, deg)
    y_min, _, y_avg = lr.min_max_h(-6.8, 7.6, -3.6, 3.6)
    y_base = y_min - 7.5

    # 1) WEST NAVE (1676 taller wider exposed warm-oak Fachwerk Kirchenschiff: u=-6.5..+2.3, v=-3.45..+3.45)
    nu0, nu1, nv = -6.5, 2.3, 3.45
    y_mid_n = y_avg + 2.15
    y_eave_n = y_avg + 6.15
    # Quarry-stone lower base
    lr.box(ab, nu0, nu1, -nv, nv, y_base, y_mid_n, M_QUARRY, M_CONC, 3.4)
    # Warm-oak Fachwerk upper body slightly overhanging (+0.10m)
    fnv = nv + 0.10
    lr.box(ab, nu0 - 0.08, nu1 + 0.08, -fnv, fnv, y_mid_n - 0.04, y_eave_n, M_FW_OAK, M_CONC, 3.6)
    # True 3D oak timber frame posts, sill, wall plate & diagonal braces on nave (1:1 photo!)
    for vf, vo in ((fnv, fnv + 0.05), (-fnv, -fnv - 0.05)):
        for yb in (y_mid_n + 0.06, y_mid_n + 1.95, y_eave_n - 0.12):
            ab.add_beam(lr.pt(nu0 - 0.08, vo, yb), lr.pt(nu1 + 0.08, vo, yb), 0.16, 0.16, M_OAKBEAM)
        for pu in (-6.45, -4.65, -2.85, -1.05, 0.70, 2.25):
            ab.add_beam(lr.pt(pu, vo, y_mid_n), lr.pt(pu, vo, y_eave_n), 0.15, 0.15, M_OAKBEAM)
        ab.add_beam(lr.pt(-6.45, vo, y_mid_n + 0.1), lr.pt(-4.65, vo, y_eave_n - 0.1), 0.13, 0.13, M_OAKBEAM)
        ab.add_beam(lr.pt( 2.25, vo, y_mid_n + 0.1), lr.pt( 0.70, vo, y_eave_n - 0.1), 0.13, 0.13, M_OAKBEAM)
    # Leaded casement windows on nave flanks & West wall
    for pu in (-4.0, -0.5):
        add_recessed_window(ab, lr, "S", pu, y_mid_n + 1.15, y_eave_n - 0.55, 1.15, fnv, M_OAKBEAM, M_GLASS, M_OAKBEAM, 0.16, fast=False, m_mullion=M_WHITE)
        add_recessed_window(ab, lr, "N", pu, y_mid_n + 1.15, y_eave_n - 0.55, 1.15, -fnv, M_OAKBEAM, M_GLASS, M_OAKBEAM, 0.16, fast=False, m_mullion=M_WHITE)
    add_recessed_window(ab, lr, "W", 0.0, y_mid_n + 1.15, y_eave_n - 0.55, 1.15, nu0 - 0.08, M_OAKBEAM, M_GLASS, M_OAKBEAM, 0.16, fast=False, m_mullion=M_WHITE)
    # West arched oak church door
    lr.box(ab, nu0 - 0.25, nu0 + 0.04, -0.95, 0.95, y_avg - 0.15, y_avg + 2.35, M_OCHRE, M_OCHRE, 2.0)
    lr.box(ab, nu0 - 0.30, nu0 - 0.06, -0.68, 0.68, y_avg - 0.15, y_avg + 2.10, M_TIMBER, M_TIMBER, 2.0)

    # Steep Dark-Slate Half-Hipped Nave Roof (Krueppelwalmdach, 1:1 photo!)
    add_half_hipped_roof(ab, lr, 0.5 * (nu1 - nu0) + 0.08, fnv, y_eave_n, 4.55, M_RSLATE, M_FW_OAK,
                         hip_frac=0.34, hip_in=1.25, overhang=0.42, uc=0.5 * (nu0 + nu1), vc=0.0)

    # Signature Triple-Arched South Roof Dormer (Schleppgaube, 1:1 photo!)
    du0, du1 = -4.2, -1.6
    lr.box(ab, du0, du1, 1.65, 3.35, y_eave_n + 0.65, y_eave_n + 2.15, M_RSLATE, M_RSLATE, 2.4)
    # Dark-slate sloped dormer roof lid
    p_df0 = lr.pt(du0 - 0.18, 3.55, y_eave_n + 2.05)
    p_df1 = lr.pt(du1 + 0.18, 3.55, y_eave_n + 2.05)
    p_db1 = lr.pt(du1 + 0.18, 1.15, y_eave_n + 2.85)
    p_db0 = lr.pt(du0 - 0.18, 1.15, y_eave_n + 2.85)
    ab.add_quad(p_df0, p_df1, p_db1, p_db0, [(0, 0), (1.2, 0), (1.2, 1.0), (0, 1.0)], M_RSLATE)
    for pu_d in (-3.65, -2.90, -2.15):
        add_recessed_window(ab, lr, "S", pu_d, y_eave_n + 1.05, y_eave_n + 1.92, 0.54, 3.35, M_OAKBEAM, M_GLASS, M_DARK, 0.14, fast=True)

    # Square Dark-Slate Dachreiter Ridge Turret with White Arched Louvers & Concave Pyramid Spire (1:1 photo!)
    tu = -2.15
    lr.box(ab, tu - 1.15, tu + 1.15, -1.15, 1.15, y_eave_n + 3.4, y_eave_n + 6.95, M_RSLATE, M_RSLATE, 2.5)
    # Overhanging flared eaves skirt
    lr.box(ab, tu - 1.38, tu + 1.38, -1.38, 1.38, y_eave_n + 6.85, y_eave_n + 7.12, M_RSLATE, M_RSLATE, 2.5)
    # Crisp white arched louver vents on ALL 4 sides of the square Dachreiter (1:1 photo!)
    for ang_deg in (0, 90, 180, 270):
        ar = math.radians(ang_deg)
        dn = (lr.eu * math.cos(ar) + lr.ev * math.sin(ar)).normalized()
        lp = lr.pt(tu, 0.0, y_eave_n + 5.75) + dn * 1.14
        _add_louver_vent(ab, lp, dn, 0.86, 1.28, M_DARK, M_WHITE, n_slats=6)
    # Concave 4-sided dark-slate pyramid spire (rotated 45 deg so edges align with square turret!)
    tc = lr.pt(tu, 0.0, y_eave_n + 7.08)
    ab.add_lathe(
        tc,
        [(1.88, 0.0), (1.28, 0.85), (0.76, 1.65), (0.34, 2.30), (0.06, 2.85)],
        4, M_RSLATE, 2.4, smooth=False, phase=math.radians(-deg) + math.pi / 4.0
    )
    _add_finial(ab, tc + Vector((0, 0, 2.82)), h_rod=1.35, r_orb=0.14, weathercock=True, mat_orb=M_GOLD, mat_rod=M_DARK)

    # 2) EAST CHOIR (13th-c. / 1628 lower narrower quarry-stone Chor: u=+2.2..+7.4, v=-2.75..+2.75)
    cu0, cu1, cv = 2.2, 7.4, 2.75
    y_eave_c = y_avg + 4.45
    lr.box(ab, cu0, cu1, -cv, cv, y_base, y_eave_c, M_QUARRY, M_CONC, 3.2)
    # Small deep-set medieval quarry-stone windows on South, North & East choir walls (1:1 photo!)
    for pu in (3.7, 5.9):
        add_recessed_window(ab, lr, "S", pu, y_avg + 2.35, y_avg + 3.45, 0.72, cv, M_OCHRE, M_GLASS, M_OCHRE, 0.20, fast=False, m_mullion=M_WHITE)
        add_recessed_window(ab, lr, "N", pu, y_avg + 2.35, y_avg + 3.45, 0.72, -cv, M_OCHRE, M_GLASS, M_OCHRE, 0.20, fast=False, m_mullion=M_WHITE)
    add_recessed_window(ab, lr, "E", 0.0, y_avg + 2.25, y_avg + 3.55, 0.85, cu1, M_OCHRE, M_GLASS, M_OCHRE, 0.20, fast=False, m_mullion=M_WHITE)
    # Steep Dark-Slate Half-Hipped Choir Roof with Exposed Oak Fachwerk East Gable (1:1 photo!)
    add_half_hipped_roof(ab, lr, 0.5 * (cu1 - cu0), cv, y_eave_c, 3.85, M_RSLATE, M_FW_OAK,
                         hip_frac=0.28, hip_in=0.90, overhang=0.38, uc=0.5 * (cu0 + cu1), vc=0.0)
    # 3D Oak Fachwerk beams on exposed East Choir gable trapezoid!
    ab.add_beam(lr.pt(cu1 + 0.04, -cv, y_eave_c + 0.06), lr.pt(cu1 + 0.04, cv, y_eave_c + 0.06), 0.16, 0.16, M_OAKBEAM)
    ab.add_beam(lr.pt(cu1 + 0.04, -cv * 0.60, y_eave_c + 1.55), lr.pt(cu1 + 0.04, cv * 0.60, y_eave_c + 1.55), 0.14, 0.14, M_OAKBEAM)
    for pv, ht in ((-1.6, 1.55), (0.0, 2.75), (1.6, 1.55)):
        ab.add_beam(lr.pt(cu1 + 0.04, pv, y_eave_c), lr.pt(cu1 + 0.04, pv, y_eave_c + ht), 0.14, 0.14, M_OAKBEAM)

    # Low stone churchyard retaining wall + wooden picket fence along South/East churchyard (1:1 photo!)
    lr.box(ab, -7.2, 8.4, 4.9, 5.45, y_min - 4.0, y_avg + 0.65, M_QUARRY, M_OCHRE, 3.0)
    lr.box(ab, 8.0, 8.55, -3.6, 5.45, y_min - 4.0, y_avg + 0.65, M_QUARRY, M_OCHRE, 3.0)
    for pu_f in [x * 0.65 for x in range(-10, 13)]:
        ab.add_beam(lr.pt(pu_f, 5.18, y_avg + 0.62), lr.pt(pu_f, 5.18, y_avg + 1.38), 0.06, 0.06, M_OAKBEAM)
    ab.add_beam(lr.pt(-6.8, 5.18, y_avg + 1.20), lr.pt(8.2, 5.18, y_avg + 1.20), 0.06, 0.07, M_OAKBEAM)

    # Clean EN/DE heritage board on SSE approach
    sx, sz = lr.wxz(1.2, 6.8)
    _add_heritage_board(ab, fr, sx, sz, "sec3", lr.ev, "dorfitter")

    # Village context: up to 38 deduped Waldeck Fachwerk HVBG houses (excluding church < 14m)
    rng = random.Random(9203)
    mask = MASKS[stem]
    cands = [
        o for o in obbs["sec3"]
        if _in_mask(o, mask) and o["area"] >= 26.0
        and math.hypot(o["cx"] - cx, o["cz"] - cz) > 14.5
    ]
    kept = _dedup_obbs(cands, 7.0)[:38]
    for o in kept:
        add_village_house(ab, fr, o, rng, waldeck_bias=True)

    print(f"[W92-SEC3] Dorfitter: {len(kept)} HVBG village houses + 13th-c./1676 St. Bartholomaeus-Kirche (h=16.7m)")
    return export_w92_glb(ab, mats, "Voehl_Dorfitter_Bartholomaeus", stem)


# ==============================================================================
# SECTOR 4: HAUNECK-UNTERHAUN — 1736-1738 GOLDEN-OCHRE BAROQUE EV. KIRCHE (1:1 PHOTO)
# ==============================================================================
def build_unterhaun(obbs):
    clear_scene()
    mats = make_w92_materials()
    stem = "hauneck_unterhaun_kirche"
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "sec4")
    ab = ArchBuilder()

    # Exact HVBG axis: deg=+22.2 (+u=ESE nave length, -u=WNW street end w/ 24m Dachreiter, +v=SSW street flank!)
    cx, cz, deg = 22515.8, 46295.4, 22.2
    lr = LocalRot(fr, cx, cz, deg)
    y_min, _, y_avg = lr.min_max_h(-9.5, 9.5, -5.8, 5.8)
    y_base = y_min - 7.5
    y_plinth = y_avg + 1.05
    y_eave = y_avg + 7.45
    hu, hv = 9.4, 5.7

    # 1) Baroque Saalkirche Body: Red Buntsandstein Plinth + Warm Golden-Ochre Plaster Walls (1:1 photo!)
    lr.box(ab, -hu - 0.08, hu + 0.08, -hv - 0.08, hv + 0.08, y_base, y_plinth, M_REDSAND, M_REDSAND, 3.6)
    lr.box(ab, -hu, hu, -hv, hv, y_plinth - 0.05, y_eave, M_GOLDPLAST, M_CONC, 4.0)
    # Molded red-sandstone eave cornice
    lr.box(ab, -hu - 0.16, hu + 0.16, -hv - 0.16, hv + 0.16, y_eave - 0.24, y_eave + 0.04, M_REDSAND, M_REDSAND, 3.0)

    # Bold alternating Red Buntsandstein Corner Quoins (Eckquaderung) on ALL 4 corners (1:1 photo!)
    _add_corner_quoins(ab, lr, -hu,  hv,  1, -1, y_plinth, y_eave - 0.22, M_REDSAND, 0.56)
    _add_corner_quoins(ab, lr,  hu,  hv, -1, -1, y_plinth, y_eave - 0.22, M_REDSAND, 0.56)
    _add_corner_quoins(ab, lr, -hu, -hv,  1,  1, y_plinth, y_eave - 0.22, M_REDSAND, 0.56)
    _add_corner_quoins(ab, lr,  hu, -hv, -1,  1, y_plinth, y_eave - 0.22, M_REDSAND, 0.56)

    # Sculpted Baroque Red-Sandstone Street Portal with Crowning Stone Urn on SSW Flank (1:1 photo!)
    pu_p = -1.2
    lr.box(ab, pu_p - 1.35, pu_p + 1.35, hv - 0.05, hv + 0.34, y_avg - 0.2, y_avg + 3.65, M_REDSAND, M_REDSAND, 2.0)
    lr.box(ab, pu_p - 0.88, pu_p + 0.88, hv + 0.05, hv + 0.40, y_avg - 0.2, y_avg + 3.15, M_DARK, M_DARK, 2.0)
    # Projecting Baroque entablature cornice + sculpted sandstone urn finial!
    lr.box(ab, pu_p - 1.58, pu_p + 1.58, hv - 0.05, hv + 0.52, y_avg + 3.55, y_avg + 3.92, M_REDSAND, M_REDSAND, 2.0)
    ab.add_lathe(lr.pt(pu_p, hv + 0.24, y_avg + 3.92),
                 [(0.22, 0.0), (0.16, 0.18), (0.36, 0.48), (0.32, 0.78), (0.14, 0.96), (0.22, 1.12), (0.04, 1.28)],
                 10, M_REDSAND, 1.5, smooth=True)
    # Matching WNW street-gable portal (u=-hu)
    lr.box(ab, -hu - 0.32, -hu + 0.05, -1.25, 1.25, y_avg - 0.2, y_avg + 3.50, M_REDSAND, M_REDSAND, 2.0)
    lr.box(ab, -hu - 0.38, -hu - 0.06, -0.82, 0.82, y_avg - 0.2, y_avg + 3.05, M_DARK, M_DARK, 2.0)

    # Tall narrow recessed rectangular Baroque windows with red-sandstone surrounds & dark frames (1:1 photo!)
    for pu in (-6.3, -3.7, 1.8, 5.6):
        add_recessed_window(ab, lr, "S", pu, y_avg + 2.05, y_avg + 6.15, 1.15, hv, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False, m_mullion=M_DARK)
        add_recessed_window(ab, lr, "N", pu, y_avg + 2.05, y_avg + 6.15, 1.15, -hv, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False, m_mullion=M_DARK)
    for pv in (-2.4, 2.4):
        add_recessed_window(ab, lr, "E", pv, y_avg + 2.15, y_avg + 6.05, 1.15, hu, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False, m_mullion=M_DARK)
        add_recessed_window(ab, lr, "W", pv, y_avg + 3.85, y_avg + 6.15, 1.05, -hu, M_REDSAND, M_GLASS, M_REDSAND, 0.22, fast=False, m_mullion=M_DARK)

    # 2) Steep Bright Terracotta-Red Clay-Tile Gable Roof (y_ridge=y_avg+13.85m matching HVBG 14.1m!)
    add_gabled_roof(ab, lr, hu, hv, y_eave, 6.40, M_RCLAY, M_GOLDPLAST, overhang=0.48)

    # 3) Iconic 24.4m Octagonal Baroque Dachreiter: Alternating Slate & White Drum + Crimson Louvers & Crimson Belt (1:1 photo!)
    tu = -5.75
    tc = lr.pt(tu, 0.0, 0.0)
    z0_drum = y_eave + 4.35 - fr.ay
    z1_drum = y_eave + 8.95 - fr.ay
    r_drum = 2.18
    phase_oct = math.radians(-deg) + math.pi / 8.0
    # Build all 8 facets explicitly: cardinal faces (0,2,4,6) = crisp M_WHITE with CRIMSON louvers; diagonal faces = M_RSLATE!
    for i in range(8):
        a0 = phase_oct + 2 * math.pi * i / 8.0
        a1 = phase_oct + 2 * math.pi * (i + 1) / 8.0
        p00 = Vector((tc.x + r_drum * math.cos(a0), tc.y + r_drum * math.sin(a0), z0_drum))
        p10 = Vector((tc.x + r_drum * math.cos(a1), tc.y + r_drum * math.sin(a1), z0_drum))
        p11 = Vector((tc.x + r_drum * math.cos(a1), tc.y + r_drum * math.sin(a1), z1_drum))
        p01 = Vector((tc.x + r_drum * math.cos(a0), tc.y + r_drum * math.sin(a0), z1_drum))
        mat_f = M_WHITE if (i % 2 == 0) else M_RSLATE
        ab.add_quad(p00, p10, p11, p01, [(0, 0), (1.0, 0), (1.0, 1.8), (0, 1.8)], mat_f)
        if i % 2 == 0:
            am = 0.5 * (a0 + a1)
            dn = Vector((math.cos(am), math.sin(am), 0.0)).normalized()
            lp = Vector((tc.x, tc.y, 0.5 * (z0_drum + z1_drum) + 0.35)) + dn * (r_drum * math.cos(math.pi / 8.0))
            _add_louver_vent(ab, lp, dn, 0.92, 1.72, M_REDBEAM, M_REDBEAM, n_slats=7)

    # Bulbous dark-slate Welsche Haube onion dome (y_eave + 8.90 .. y_eave + 11.85)
    ab.add_lathe(
        Vector((tc.x, tc.y, y_eave + 8.90 - fr.ay)),
        [
            (2.48, 0.0), (2.46, 0.24),    # projecting flared eave cornice
            (2.26, 0.45), (2.44, 1.15), (2.30, 1.95), (1.82, 2.55), (1.20, 2.95),  # bulbous Welsche Haube!
        ],
        8, M_RSLATE, 2.8, smooth=False, phase=phase_oct
    )
    # SIGNATURE BRIGHT CRIMSON-RED PAINTED CORNICE BELT below the lantern (exact detail in photo!!)
    ab.add_lathe(
        Vector((tc.x, tc.y, y_eave + 11.82 - fr.ay)),
        [(1.28, 0.0), (1.36, 0.14), (1.34, 0.32), (1.16, 0.40)],
        8, M_REDBEAM, 1.6, smooth=False, phase=phase_oct
    )
    # Octagonal dark-slate lantern (y_eave + 12.20 .. y_eave + 14.25) with CRIMSON arched louvers!
    ab.add_lathe(
        Vector((tc.x, tc.y, y_eave + 12.18 - fr.ay)),
        [
            (1.12, 0.0), (1.12, 1.98),    # lantern shaft
            (1.34, 2.14), (1.32, 2.30),   # upper cornice
            (1.18, 2.55), (0.86, 3.05), (0.40, 3.55), (0.08, 3.92),  # upper dark-slate bell cap!
        ],
        8, M_RSLATE, 2.4, smooth=False, phase=phase_oct
    )
    for i in (0, 2, 4, 6):
        am = phase_oct + 2 * math.pi * (i + 0.5) / 8.0
        dn = Vector((math.cos(am), math.sin(am), 0.0)).normalized()
        lp = Vector((tc.x, tc.y, y_eave + 13.18 - fr.ay)) + dn * (1.12 * math.cos(math.pi / 8.0))
        _add_louver_vent(ab, lp, dn, 0.52, 1.18, M_REDBEAM, M_REDBEAM, n_slats=5)

    # Gleaming golden orb & golden weathercock (Wetterhahn, total height ~24.4m matching HVBG 23.9m!)
    _add_finial(ab, Vector((tc.x, tc.y, y_eave + 16.08 - fr.ay)), h_rod=1.65, r_orb=0.22, weathercock=True, mat_orb=M_GOLD, mat_rod=M_DARK)

    # Clean EN/DE heritage board on SSW approach lawn
    sx, sz = lr.wxz(4.2, 8.8)
    _add_heritage_board(ab, fr, sx, sz, "sec4", lr.ev, "unterhaun")

    # Village context: up to 38 deduped East-Hesse Fachwerk HVBG houses (excluding church < 17m)
    rng = random.Random(9204)
    mask = MASKS[stem]
    cands = [
        o for o in obbs["sec4"]
        if _in_mask(o, mask) and o["area"] >= 26.0
        and math.hypot(o["cx"] - cx, o["cz"] - cz) > 17.5
    ]
    kept = _dedup_obbs(cands, 7.0)[:38]
    for o in kept:
        add_village_house(ab, fr, o, rng)

    print(f"[W92-SEC4] Unterhaun: {len(kept)} HVBG village houses + 1736-1738 Golden Baroque Ev. Kirche (h=24.4m)")
    return export_w92_glb(ab, mats, "Hauneck_Unterhaun_Kirche", stem)


def main():
    obbs = _load_obbs()
    res = [
        build_lenderscheid(obbs),
        build_obermoellrich(obbs),
        build_dorfitter(obbs),
        build_unterhaun(obbs),
    ]
    tot_tris = sum(r[0] for r in res)
    max_kb = max(r[1] for r in res)
    print(f"\n[WAVE 92 SUMMARY] 4 GLBs exported | total={tot_tris} tris | max={max_kb:.1f} KB")


if __name__ == "__main__":
    main()
