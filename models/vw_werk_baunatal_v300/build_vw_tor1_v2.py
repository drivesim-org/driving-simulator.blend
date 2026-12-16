#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Volkswagen Werk Kassel (Baunatal) — Tor 1 / Haupteingang & Dr.-Rudolf-Leiding-Platz v2 Remaster.

1:1 multi-source ground-truth build aligned to exact UTM32 OSM nodes/ways,
live DriveSim .fsb road centerlines, Street View (11_sv, 12_sv) & 3D satellite (09_3d):
  - Exact Tor 1 Gatehouse / KPP complex straddling Dr.-Rudolf-Leiding-Platz at u=621..672, v=-91..-79:
      * 51 m cantilevered white/silver architectural canopy roof w/ LED soffit strips & VW fascia
      * Central concrete security island + glazed Pfoertnerhaus booth w/ visible lit CCTV interior
      * Exact OSM dual automated security barriers (Schranken) at (642.6,-85.8) & (649.7,-85.8)
        (raised ~68 deg for smooth DriveSim vehicle pass-through, w/ orange cabinets, RFID pedestals & LED lane signs)
      * West Besucher/Werksicherheit & East Turnstile glazed pavilions w/ visible lit lobby interiors
        + exact OSM Volkswagen Bank ATM (630.7,-89.5) + Werkplan visitor totem
      * Exact OSM dual full-height stainless steel rotor turnstiles (Drehkreuze) at (633.8,-72.9) & (658.6,-72.9)
      * Exact OSM covered bicycle parking hall (Fahrradhaus, u=593..619, v=-92..-71.5) + yellow Deutsche Post mailbox
  - Upgraded Sektor 11 twin-flanked wide drive-through underpass tunnel in red-brick Nordrandbau (u=631.5..661.5)
    w/ recessed LED tunnel ceiling lights & unobstructed 11.6 m x 6.4 m clearance over Strasse 2 (u=646.3)
  - Full Dr.-Rudolf-Leiding-Platz road details (100% clear of live road asphalt, zero Z-fighting):
      * 3D granite curbs & concrete Verbundpflaster sidewalks/plazas, 6-car visitor parking bay (WAY 209081715)
      * Roadside Nordstrasse parking bays w/ 6 vivid green EV charging bays + VW Elli wallbox pedestals
      * Crisp zebra crosswalks, stop lines, directional road arrows & lane markings around Tor 1
      * All 5 exact OSM traffic lights (Ampeln), complete StVO sign ensembles from 11_sv & 12_sv
      * Concrete retaining wall + twin-rail galvanized guardrails (12_sv), tiered trimmed hedges (11_sv)
      * NVV Bus Stop "VW-Haupttor" (761.2,-186.6), orange bin (730.9,-168.1), perimeter fence (WAY 209397262)
  - Exact OSM Pedestrian Skybridge along u=624.5, v=-101..-188 curving to (605.6,-205.3)
    w/ bright concrete deck, dense light-grey vertical picket railings & bridge lamps
  - Zero flat alpha-card PNG trees, baseline JPEG only (0 Draco, 0 WebP, 0 SOF2, <= 3.2 MB, 0 Cyrillic).
"""

import os
import sys
import math
import random

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
from mathutils import Vector

from gen_vw_tor1_v2_textures import TOR1_UVS
from vw_werk_common import (
    ANCHORS, MAIN_UX, MAIN_UZ, MAIN_VX, MAIN_VZ,
    main_wxz, terrain_h, min_max_terrain_uv, ensure_textures,
    LocalFrame, make_shared_materials, make_pbr_mat, make_solid_mat,
    export_modular_glb, uv_frame_vecs, add_uv_box, add_sign_plate,
    add_3d_vw_medallion, add_3d_rooftop_volkswagen, add_flat_hall,
    add_brick_admin_wing, add_streetlamp, clear_scene, ArchBuilder,
    M_BRICK, M_TRAP_L, M_TRAP_D, M_TRAP_W, M_ROOF_F,
    M_CONC, M_ASP, M_GRASS, M_ATLAS, M_VWBLUE, M_GLASS, M_SKYGL,
    M_WHITE, M_STEEL, M_DARK, M_ORANGE, M_YELLOW, M_RED, M_WATER,
)


def add_tor1_plate(ab, center, face_dir, up_dir, w, h, key, mat_idx, mat_frame=M_DARK, thick=0.08, double_sided=False):
    """Places a crisp UV-mapped plate from vw_tor1_kpp_atlas.jpg with slim metallic backing frame."""
    u0, v0, u1, v1 = TOR1_UVS[key]
    f = face_dir.normalized()
    u = up_dir.normalized()
    r = u.cross(f).normalized()  # viewer's right when looking at front face
    hw, hh = w * 0.5, h * 0.5
    off = f * (thick * 0.5 + 0.006)
    p0 = center - r * hw - u * hh + off
    p1 = center + r * hw - u * hh + off
    p2 = center + r * hw + u * hh + off
    p3 = center - r * hw + u * hh + off
    ab.add_quad(p0, p1, p2, p3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_idx)
    if double_sided:
        ob = -off
        q0 = center + r * hw - u * hh + ob
        q1 = center - r * hw - u * hh + ob
        q2 = center - r * hw + u * hh + ob
        q3 = center + r * hw + u * hh + ob
        ab.add_quad(q0, q1, q2, q3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_idx)
    if thick > 0.015:
        b0 = center - r * (hw + 0.03) - u * (hh + 0.03) - f * (thick * 0.5)
        b1 = center + r * (hw + 0.03) - u * (hh + 0.03) - f * (thick * 0.5)
        b2 = center + r * (hw + 0.03) + u * (hh + 0.03) - f * (thick * 0.5)
        b3 = center - r * (hw + 0.03) + u * (hh + 0.03) - f * (thick * 0.5)
        f0 = b0 + f * thick
        f1 = b1 + f * thick
        f2 = b2 + f * thick
        f3 = b3 + f * thick
        uv4 = [(0, 0), (1, 0), (1, 1), (0, 1)]
        if not double_sided:
            ab.add_quad(b1, b0, b3, b2, uv4, mat_frame)
        ab.add_quad(b0, b1, f1, f0, uv4, mat_frame)
        ab.add_quad(b1, b2, f2, f1, uv4, mat_frame)
        ab.add_quad(b2, b3, f3, f2, uv4, mat_frame)
        ab.add_quad(b3, b0, f0, f3, uv4, mat_frame)


def add_uv_surface_patch(ab, fr, u0, u1, v0, v1, mat_top, uv_tile=3.0, step=4.0,
                         z_lift=0.06, skirt=-0.35, kerb_mat=None):
    """Terrain-conforming quadrilateral surface patch in plant (u, v) space with optional concrete kerb rim."""
    nu = max(1, int(round((u1 - u0) / step)))
    nv = max(1, int(round((v1 - v0) / step)))
    du = (u1 - u0) / nu
    dv = (v1 - v0) / nv
    grid = []
    for iv in range(nv + 1):
        row = []
        v = v0 + iv * dv
        for iu in range(nu + 1):
            u = u0 + iu * du
            row.append(fr.uv_ground(u, v, z_lift))
        grid.append(row)
    for iv in range(nv):
        for iu in range(nu):
            p00 = grid[iv][iu]
            p10 = grid[iv][iu + 1]
            p11 = grid[iv + 1][iu + 1]
            p01 = grid[iv + 1][iu]
            u_a, u_b = (iu * du) / uv_tile, ((iu + 1) * du) / uv_tile
            v_a, v_b = (iv * dv) / uv_tile, ((iv + 1) * dv) / uv_tile
            # +u x (-v) = +up -> in (u,v) where +v is SSW (right-handed? eu x ev = -ez!), so reverse order for +Z normal:
            ab.add_quad(p01, p11, p10, p00, [(u_a, v_b), (u_b, v_b), (u_b, v_a), (u_a, v_a)], mat_top)
    if kerb_mat is not None and skirt is not None:
        drop = Vector((0.0, 0.0, skirt - z_lift))
        # Perimeter edge skirts
        for iu in range(nu):
            # North edge (iv=0, facing -v)
            a, b = grid[0][iu], grid[0][iu + 1]
            ab.add_quad(b + drop, a + drop, a, b, [(0, 0), (1, 0), (1, 0.25), (0, 0.25)], kerb_mat)
            # South edge (iv=nv, facing +v)
            c, d_p = grid[nv][iu], grid[nv][iu + 1]
            ab.add_quad(c + drop, d_p + drop, d_p, c, [(0, 0), (1, 0), (1, 0.25), (0, 0.25)], kerb_mat)
        for iv in range(nv):
            # West edge (iu=0, facing -u)
            a, b = grid[iv][0], grid[iv + 1][0]
            ab.add_quad(a + drop, b + drop, b, a, [(0, 0), (1, 0), (1, 0.25), (0, 0.25)], kerb_mat)
            # East edge (iu=nu, facing +u)
            c, d_p = grid[iv][nu], grid[iv + 1][nu]
            ab.add_quad(d_p + drop, c + drop, c, d_p, [(0, 0), (1, 0), (1, 0.25), (0, 0.25)], kerb_mat)


def add_uv_decal_quad(ab, fr, u0, u1, v0, v1, mat_idx, z_lift=0.055):
    """Crisp thin road-marking decal quad conforming cleanly above road surface."""
    p00 = fr.uv_ground(u0, v0, z_lift)
    p10 = fr.uv_ground(u1, v0, z_lift)
    p11 = fr.uv_ground(u1, v1, z_lift)
    p01 = fr.uv_ground(u0, v1, z_lift)
    ab.add_quad(p01, p11, p10, p00, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_idx)


def add_road_arrow(ab, fr, u_c, v_c, dir_v=1.0, mat_idx=M_WHITE, z_lift=0.058):
    """Crisp German white road-surface lane direction arrow (12_sv_skybridge_plaza.png!)."""
    # Shaft + triangular arrowhead pointing along dir_v * ev
    s = dir_v
    # Shaft
    add_uv_decal_quad(ab, fr, u_c - 0.18, u_c + 0.18, min(v_c - 1.8 * s, v_c + 0.6 * s), max(v_c - 1.8 * s, v_c + 0.6 * s), mat_idx, z_lift)
    # Arrowhead triangle
    p_tip = fr.uv_ground(u_c, v_c + 2.2 * s, z_lift)
    p_l   = fr.uv_ground(u_c - 0.68, v_c + 0.45 * s, z_lift)
    p_r   = fr.uv_ground(u_c + 0.68, v_c + 0.45 * s, z_lift)
    if s > 0:
        ab.add_tri(p_tip, p_r, p_l, [(0.5, 1), (1, 0), (0, 0)], mat_idx)
    else:
        ab.add_tri(p_tip, p_l, p_r, [(0.5, 1), (1, 0), (0, 0)], mat_idx)


def add_traffic_signal(ab, fr, eu, ev, ez, u, v, face_dir, m_red_led, m_amb_led, m_grn_led,
                       mast_arm_dir=None, green_on=False):
    """Detailed German 3-aspect StVO traffic light (Ampel) w/ galvanized pole, sun visors & glowing lenses."""
    base = fr.uv_ground(u, v)
    f = face_dir.normalized()
    r = ez.cross(f).normalized()
    h_pole = 5.4 if mast_arm_dir is not None else 3.85
    # Galvanized mast + base flange
    ab.add_cyl(base - ez * 0.45, base + ez * h_pole, 0.085, 0.070, 8, M_STEEL)
    ab.add_cyl(base - ez * 0.10, base + ez * 0.16, 0.18, 0.16, 8, M_DARK)

    def _add_head(hc, scale=1.0):
        hw, hh, hd = 0.18 * scale, 0.48 * scale, 0.22 * scale
        # Black signal housing box
        for s_off in (-hd * 0.5,):
            ab.add_beam(hc - ez * hh, hc + ez * hh, hw * 2.0, hd, M_DARK)
        # White backing contrast frame border (German StVO Kontrastblende)
        ab.add_beam(hc - f * (hd * 0.42) - ez * (hh + 0.05), hc - f * (hd * 0.42) + ez * (hh + 0.05),
                    hw * 2.35, 0.04, M_WHITE)
        # 3 lenses (Red top, Amber mid, Green bottom) + angled sun hoods
        lens_specs = [
            ( 0.29 * scale, m_red_led if not green_on else M_DARK),
            ( 0.00 * scale, M_DARK),
            (-0.29 * scale, m_grn_led if green_on else M_DARK),
        ]
        for dz_l, m_l in lens_specs:
            lc = hc + ez * dz_l + f * (hd * 0.50)
            ab.add_cyl(lc - f * 0.02, lc + f * 0.04, 0.105 * scale, 0.105 * scale, 10, m_l)
            # Top cylindrical sun visor hood
            ab.add_beam(lc + ez * (0.115 * scale) + f * 0.02, lc + ez * (0.115 * scale) + f * (0.22 * scale),
                        0.21 * scale, 0.03, M_DARK)

    # Secondary low head on pole (always present on German Ampeln!)
    _add_head(base + ez * 2.85 + f * 0.16, scale=0.88)
    # Yellow pedestrian push-button box at 1.15 m height
    pb = base + ez * 1.18 + r * 0.10
    ab.add_beam(pb - ez * 0.12, pb + ez * 0.12, 0.12, 0.12, M_YELLOW)
    # Optional overhead cantilever mast-arm over carriageway
    if mast_arm_dir is not None:
        md = mast_arm_dir.normalized()
        p_top = base + ez * (h_pole - 0.12)
        p_end = p_top + md * 2.85
        ab.add_cyl(p_top, p_end, 0.068, 0.052, 8, M_STEEL)
        _add_head(p_top + md * 2.35 - ez * 0.42 + f * 0.08, scale=1.0)


def add_sculpted_hedge_uv(ab, fr, u0, v0, u1, v1, m_dark, m_lit, h=1.05, w=0.82, seed=1):
    """Low-tri sculpted 3D trimmed German boxwood hedge in plant (u, v) coords (ZERO flat alpha cards!)."""
    rng = random.Random(seed)
    du, dv = u1 - u0, v1 - v0
    L = math.hypot(du, dv)
    segs = max(2, int(round(L / 2.4)))
    for i in range(segs):
        t0, t1 = i / segs, (i + 1) / segs
        tm = 0.5 * (t0 + t1)
        um, vm = u0 + du * tm, v0 + dv * tm
        sh = h + rng.uniform(-0.06, 0.08)
        sl = (L / segs) * 1.03
        p0 = fr.uv_ground(u0 + du * t0, v0 + dv * t0, sh * 0.42 - 0.25)
        p1 = fr.uv_ground(u0 + du * t1, v0 + dv * t1, sh * 0.42 - 0.25)
        ab.add_beam(p0, p1, w, sh + 0.50, m_dark)
        q0 = fr.uv_ground(u0 + du * (t0 + 0.03 / segs), v0 + dv * (t0 + 0.03 / segs), sh * 0.90)
        q1 = fr.uv_ground(u0 + du * (t1 - 0.03 / segs), v0 + dv * (t1 - 0.03 / segs), sh * 0.90)
        ab.add_beam(q0, q1, w * 0.78, 0.26, m_lit)


def add_sculpted_shrub_cluster(ab, fr, u_c, v_c, rad, h, m_dark, m_lit, seed=1):
    """Clean 2-tier sculpted 3D park shrub cluster (0 alpha-card PNG bloat!)."""
    rng = random.Random(seed)
    p = fr.uv_ground(u_c, v_c)
    ab.add_cyl(p - Vector((0, 0, 0.35)), p + Vector((0, 0, h * 0.65)), rad, rad * 0.82, 8, m_dark)
    ab.add_cyl(p + Vector((0, 0, h * 0.60)), p + Vector((0, 0, h)), rad * 0.78, rad * 0.38, 8, m_lit)
    for k in range(3):
        ang = rng.uniform(0, 2 * math.pi)
        r_off = rad * 0.55
        ps = fr.uv_ground(u_c + math.cos(ang) * r_off, v_c + math.sin(ang) * r_off)
        ab.add_cyl(ps - Vector((0, 0, 0.3)), ps + Vector((0, 0, h * 0.55)), rad * 0.52, rad * 0.32, 7, m_dark)


def add_turnstile_wing(ab, fr, eu, ev, ez, u_c, v_c, m_led_grn, m_tor1):
    """Exact OSM full-height stainless-steel pedestrian rotor turnstile station (Drehkreuze) w/ solid weather canopy."""
    y0 = terrain_h(*main_wxz(u_c, v_c))
    # Dark steel weather shelter canopy (6.4 m x 3.6 m, h=3.2 m, solid underside soffit!)
    add_uv_box(ab, fr, u_c - 3.2, u_c + 3.2, v_c - 1.8, v_c + 1.8, y0 + 2.95, y0 + 3.28, M_DARK, M_STEEL, 3.0, skip_bot=False)
    # 4 structural posts
    for du in (-3.0, 3.0):
        for dv in (-1.6, 1.6):
            p = fr.uv_pt(u_c + du, v_c + dv, y0)
            ab.add_cyl(p - ez * 0.4, p + ez * 3.0, 0.09, 0.09, 6, M_DARK)
    # 3 full-height stainless steel revolving rotor turnstiles (Drehkreuze) side by side!
    for du_t in (-1.9, 0.0, 1.9):
        pt = fr.uv_pt(u_c + du_t, v_c, y0)
        ab.add_cyl(pt - ez * 0.1, pt + ez * 2.25, 0.085, 0.085, 6, M_STEEL)
        for ai in range(4):
            ang = math.radians(-65 + ai * 43)
            pc = pt + eu * (math.sin(ang) * 0.80) + ev * (math.cos(ang) * 0.70)
            ab.add_cyl(pc, pc + ez * 2.25, 0.030, 0.030, 5, M_STEEL)
        for hz in (0.45, 0.98, 1.50, 2.02):
            for rot_deg in (0, 120, 240):
                ra = math.radians(rot_deg + 25)
                arm_end = pt + ez * hz + eu * (math.cos(ra) * 0.70) + ev * (math.sin(ra) * 0.70)
                ab.add_beam(pt + ez * hz, arm_end, 0.035, 0.035, M_STEEL)
        ab.add_beam(pt + ez * 2.38 - eu * 0.85, pt + ez * 2.38 + eu * 0.85, 0.42, 0.28, M_DARK)
        ab.add_beam(pt + ez * 2.38 - ev * 0.24 - eu * 0.12, pt + ez * 2.38 - ev * 0.24 + eu * 0.12, 0.08, 0.12, m_led_grn)
    pr = fr.uv_pt(u_c - 2.6, v_c - 1.5, y0)
    ab.add_cyl(pr - ez * 0.2, pr + ez * 1.18, 0.06, 0.06, 6, M_STEEL)
    add_tor1_plate(ab, pr + ez * 1.24 - ev * 0.04, -ev, ez, 0.28, 0.36, "rfid_reader", m_tor1, M_DARK, 0.06)


def add_automated_barrier(ab, fr, eu, ev, ez, u_cab, v_cab, arm_dir_u, u_fork, m_tor1, m_led_grn, raise_deg=48.0):
    """Detailed German industrial security barrier (Schranke): orange cabinet, crisp 3.45 m raised arm clear of overhead LED signs, fork post."""
    p_cab = fr.uv_ground(u_cab, v_cab)
    ab.add_beam(p_cab - ez * 0.35, p_cab + ez * 0.12, 0.56, 0.52, M_CONC)
    ab.add_beam(p_cab + ez * 0.12, p_cab + ez * 1.18, 0.42, 0.38, M_ORANGE)
    ab.add_beam(p_cab + ez * 1.18, p_cab + ez * 1.26, 0.46, 0.42, M_DARK)
    piv = p_cab + ez * 0.96 + eu * (arm_dir_u * 0.22)
    ra = math.radians(raise_deg)
    arm_dir = (eu * (arm_dir_u * math.cos(ra)) + ez * math.sin(ra)).normalized()
    arm_len = min(3.45, abs(u_fork - u_cab) - 0.35)
    n_seg = 6
    seg_l = arm_len / n_seg
    for k in range(n_seg):
        a0 = piv + arm_dir * (k * seg_l)
        a1 = piv + arm_dir * ((k + 1) * seg_l)
        ab.add_beam(a0, a1, 0.075, 0.105, M_RED if k % 2 == 0 else M_WHITE)
    ab.add_beam(piv, piv - arm_dir * 0.48, 0.11, 0.14, M_DARK)
    ab.add_cyl(p_cab + ez * 1.26, p_cab + ez * 1.40, 0.065, 0.055, 6, M_YELLOW)
    p_fk = fr.uv_ground(u_fork, v_cab)
    ab.add_cyl(p_fk - ez * 0.30, p_fk + ez * 0.96, 0.055, 0.055, 6, M_WHITE)
    ab.add_beam(p_fk + ez * 0.96 - ev * 0.14, p_fk + ez * 0.96 + ev * 0.14, 0.06, 0.08, M_RED)


def add_ev_charging_pillar(ab, fr, eu, ev, ez, u, v, m_tor1, m_ev_grn):
    """Sleek Volkswagen Elli EV dual-port charging pedestal with glowing green status bar & sign."""
    p = fr.uv_ground(u, v)
    ab.add_beam(p - ez * 0.3, p + ez * 0.10, 0.52, 0.42, M_CONC)
    ab.add_beam(p + ez * 0.10, p + ez * 1.62, 0.38, 0.24, M_WHITE)
    ab.add_beam(p + ez * 0.12, p + ez * 1.60, 0.40, 0.10, M_DARK)
    ab.add_beam(p + ez * 1.48, p + ez * 1.56, 0.41, 0.26, m_ev_grn)
    # Protective stainless steel U-hoop crash guard
    for du_g in (-0.36, 0.36):
        ab.add_cyl(p + eu * du_g - ez * 0.2, p + eu * du_g + ez * 0.65, 0.032, 0.032, 6, M_STEEL)
    ab.add_cyl(p - eu * 0.36 + ez * 0.65, p + eu * 0.36 + ez * 0.65, 0.032, 0.032, 6, M_STEEL)


def add_brick_admin_wing_v2(ab, fr, u0, u1, v0, v1, h_total, floors=4, open_portal_u=None,
                            m_led_ceil=None, m_conc_lt=M_CONC, bay_pitch=5.6):
    """
    Upgraded 4-story Hessian red Klinker brick Nordrandbau wing (compact & crisp!).
    When open_portal_u=(pu0, pu1) is set (Sektor 11 Tor 1 underpass!), creates an authentic
    3-bay architectural drive-through underpass w/ solid white soffit lintel & LED ceiling lights!
    """
    y_min, y_max, y_avg = min_max_terrain_uv(u0, u1, v0, v1, main_wxz)
    y_bot = y_min - 3.5
    y_top = y_avg + h_total
    y_clear = y_max + 6.45  # Generous 6.45 m clear height over Strasse 2 (u=646.3)!

    if open_portal_u is None:
        add_uv_box(ab, fr, u0, u1, v0, v1, y_bot, y_top, M_BRICK, M_ROOF_F, 4.2)
    else:
        pu0, pu1 = open_portal_u
        if pu0 > u0 + 1.0:
            add_uv_box(ab, fr, u0, pu0, v0, v1, y_bot, y_top, M_BRICK, M_ROOF_F, 4.2)
        if u1 > pu1 + 1.0:
            add_uv_box(ab, fr, pu1, u1, v0, v1, y_bot, y_top, M_BRICK, M_ROOF_F, 4.2)
        # Solid white concrete soffit & structural lintel (skip_bot=False so underside ceiling is solid!)
        add_uv_box(ab, fr, pu0 - 0.5, pu1 + 0.5, v0 - 0.28, v1 + 0.28, y_clear - 0.72, y_clear + 0.18, M_WHITE, M_WHITE, 4.0, skip_bot=False)
        add_uv_box(ab, fr, pu0 - 0.2, pu1 + 0.2, v0, v1, y_clear + 0.18, y_top, M_BRICK, M_ROOF_F, 4.2)
        # Two architectural piers cleanly OUTSIDE Strasse 2 (u=639.0..640.6 & 652.0..653.6) w/ crisp light-concrete plinths!
        for up0, up1 in ((639.0, 640.6), (652.0, 653.6)):
            add_uv_box(ab, fr, up0, up1, v0 + 0.4, v1 - 0.4, y_bot, y_clear - 0.70, M_BRICK, m_conc_lt, 3.8)
            add_uv_box(ab, fr, up0 - 0.08, up1 + 0.08, v0 + 0.25, v1 - 0.25, y_bot, y_max + 1.35, m_conc_lt, m_conc_lt, 3.0)
        if m_led_ceil is not None:
            for ul_t in (635.5, 643.6, 649.0, 657.0):
                add_uv_box(ab, fr, ul_t - 0.30, ul_t + 0.30, v0 + 1.2, v1 - 1.2,
                           y_clear - 0.80, y_clear - 0.70, m_led_ceil, m_led_ceil, 2.0, skip_bot=False)

    add_uv_box(ab, fr, u0 - 0.15, u1 + 0.15, v0 - 0.22, v1 + 0.22, y_top - 0.35, y_top + 0.55, M_DARK, M_STEEL, 4.0)

    # Regular 4-story punched window rows (compact crisp front glazing + white sill ledge!)
    fl_h = h_total / float(floors)
    span_u = u1 - u0 - 4.0
    n_bays = max(4, int(span_u / bay_pitch))
    du_bay = span_u / n_bays
    for fl in range(floors):
        fy0 = y_avg + fl * fl_h + fl_h * 0.28
        fy1 = y_avg + fl * fl_h + fl_h * 0.78
        for b in range(n_bays):
            ub0 = u0 + 2.0 + b * du_bay + 0.65
            ub1 = u0 + 2.0 + (b + 1) * du_bay - 0.65
            if open_portal_u is not None and fl < 2 and ub1 > open_portal_u[0] - 1.0 and ub0 < open_portal_u[1] + 1.0:
                continue
            # Single clean recessed window box + crisp white sill (cuts 1/3 of Nordrandbau tris w/ identical crisp look!)
            add_uv_box(ab, fr, ub0, ub1, v0 - 0.14, v0 + 0.04, fy0, fy1, M_GLASS, M_DARK, 3.0)
            add_uv_box(ab, fr, ub0 - 0.10, ub1 + 0.10, v0 - 0.22, v0 + 0.02, fy0 - 0.16, fy0, M_WHITE, M_WHITE, 3.0)

    # Glazed stairwells & rooftop penthouses
    n_stairs = max(1, int((u1 - u0) / 76.0))
    for k in range(1, n_stairs + 1):
        us = u0 + (u1 - u0) * (k / (n_stairs + 1))
        if open_portal_u is not None and open_portal_u[0] - 8 <= us <= open_portal_u[1] + 8:
            continue
        add_uv_box(ab, fr, us - 2.6, us + 2.6, v0 - 0.30, v0 + 0.15, y_avg + 1.5, y_top - 0.8, M_SKYGL, M_WHITE, 3.0)
        for du_m in (-2.65, 0.0, 2.65):
            add_uv_box(ab, fr, us + du_m - 0.14, us + du_m + 0.14, v0 - 0.38, v0 - 0.24, y_avg + 1.5, y_top - 0.8, M_WHITE, M_WHITE, 3.0)
        for fl_m in range(floors + 1):
            zm = y_avg + 1.5 + (y_top - 0.8 - (y_avg + 1.5)) * (fl_m / float(floors))
            add_uv_box(ab, fr, us - 2.75, us + 2.75, v0 - 0.38, v0 - 0.24, zm - 0.12, zm + 0.12, M_WHITE, M_WHITE, 3.0)
    n_ph = max(1, int((u1 - u0) / 95.0))
    for k in range(n_ph):
        up_p = u0 + (u1 - u0) * ((k + 0.5) / n_ph)
        add_uv_box(ab, fr, up_p - 10.0, up_p + 10.0, v0 + 3.0, v1 - 2.5, y_top, y_top + 2.6, M_TRAP_D, M_ROOF_F, 5.0)
    return y_avg, y_top, y_clear


def build_tor1_verwaltung_v2():
    clear_scene()
    ensure_textures()
    mats = make_shared_materials()

    # Extend material palette with dedicated v2 KPP, sidewalk paving, bright architectural concrete, LEDs & hedges
    M_TOR1     = len(mats); mats.append(make_pbr_mat("VW_Tor1_KPP_Atlas", "vw_tor1_kpp_atlas.jpg", None, rough_val=0.34, spec=0.45))
    M_PAVE     = len(mats); mats.append(make_pbr_mat("VW_Verbundpflaster", "vw_paver_curb.jpg", None, rough_val=0.84, spec=0.18))
    M_CONC_LT  = len(mats); mats.append(make_solid_mat("VW_ArchConcrete_Light", (0.74, 0.75, 0.74), roughness=0.82, spec=0.18))
    M_MARK_W   = len(mats); mats.append(make_solid_mat("VW_RoadMark_White", (0.94, 0.95, 0.95), roughness=0.58, spec=0.22))
    M_EV_GRN   = len(mats); mats.append(make_solid_mat("VW_EV_ParkGreen", (0.10, 0.54, 0.24), roughness=0.62, spec=0.24))
    M_LED_WHT  = len(mats); mats.append(make_pbr_mat("VW_LED_WarmWhite", None, None, tint=(0.98, 0.96, 0.88), rough_val=0.20, emissive=(1.0, 0.96, 0.86, 1.8)))
    M_LED_RED  = len(mats); mats.append(make_pbr_mat("VW_Signal_Red", None, None, tint=(0.95, 0.08, 0.06), rough_val=0.15, emissive=(1.0, 0.08, 0.05, 3.2)))
    M_LED_AMB  = len(mats); mats.append(make_pbr_mat("VW_Signal_Amber", None, None, tint=(0.98, 0.65, 0.04), rough_val=0.15, emissive=(1.0, 0.62, 0.04, 2.4)))
    M_LED_GRN  = len(mats); mats.append(make_pbr_mat("VW_Signal_Green", None, None, tint=(0.08, 0.92, 0.28), rough_val=0.15, emissive=(0.10, 0.95, 0.30, 3.0)))
    M_HEDGE_D  = len(mats); mats.append(make_solid_mat("VW_Hedge_Dark", (0.06, 0.16, 0.05), roughness=0.92, spec=0.06))
    M_HEDGE_L  = len(mats); mats.append(make_solid_mat("VW_Hedge_Lit", (0.11, 0.25, 0.08), roughness=0.88, spec=0.08))
    M_POST_YEL = len(mats); mats.append(make_solid_mat("VW_DeutschePost_Yel", (0.96, 0.78, 0.04), roughness=0.32, spec=0.45))

    fr = LocalFrame(*ANCHORS["vw_werk_tor1_verwaltung"])
    ab = ArchBuilder()
    eu, ev, ez = uv_frame_vecs(fr, main_wxz)
    rng = random.Random(3422509)

    # ==========================================================================
    # 1. ~1,000 m RED-BRICK NORDRANDBAU + UPGRADED SEKTOR 11 UNDERPASS TUNNEL
    # ==========================================================================
    add_brick_admin_wing_v2(ab, fr, 46.0, 334.0, -29.5, -12.5, h_total=16.4, floors=4, bay_pitch=8.2)
    y_cw, ytop_cw, _ = add_brick_admin_wing_v2(ab, fr, 334.0, 631.5, -29.5, -12.5, h_total=19.4, floors=4, bay_pitch=6.0)
    add_flat_hall(ab, fr, 334.0, 631.5, -12.5, -4.8, h_eave=10.4, mat_wall=M_BRICK, mat_roof=M_ROOF_F, parapet_h=0.6)

    # Sektor 11 Underpass + Center-East Nordrandbau (u=631.5..898.5, open_portal_u=(631.8, 660.8))
    y_ce, ytop_ce, y_clear_s11 = add_brick_admin_wing_v2(
        ab, fr, 631.5, 898.5, -29.5, -12.5, h_total=20.4, floors=4,
        open_portal_u=(631.8, 660.8), m_led_ceil=M_LED_WHT, m_conc_lt=M_CONC_LT, bay_pitch=6.0,
    )
    add_flat_hall(ab, fr, 663.0, 898.5, -12.5, -4.8, h_eave=13.5, mat_wall=M_BRICK, mat_roof=M_ROOF_F, parapet_h=0.6)
    add_brick_admin_wing_v2(ab, fr, 898.5, 1151.0, -29.5, -12.5, h_total=16.0, floors=4, bay_pitch=8.2)
    add_flat_hall(ab, fr, 898.5, 1143.0, -12.5, -4.8, h_eave=11.3, mat_wall=M_BRICK, mat_roof=M_ROOF_F, parapet_h=0.6)

    # Iconic Giant 3D Blue Rooftop 'VOLKSWAGEN' Letters & Giant 3D Circular 'VW' Emblem
    add_3d_rooftop_volkswagen(ab, fr, 415.0, 595.0, -27.2, ytop_cw + 0.55, letter_h=7.2, depth=0.95)
    med_base = fr.uv_pt(615.0, -26.5, ytop_cw + 0.4)
    for du_m in (-2.4, 2.4):
        pb = fr.uv_pt(615.0 + du_m, -26.5, ytop_cw)
        pt = fr.uv_pt(615.0 + du_m, -26.5, ytop_cw + 5.8)
        ab.add_beam(pb, pt, 0.30, 0.30, M_STEEL)
        ab.add_beam(fr.uv_pt(615.0 + du_m, -21.5, ytop_cw), pt, 0.24, 0.24, M_STEEL)
    add_3d_vw_medallion(ab, med_base + ez * 5.2, -ev, radius=4.8, depth=0.75, double_sided=True)

    # Nordrandbau facade corporate signage (positioned cleanly ABOVE the white Sektor 11 lintel -> 100% open tunnel!)
    y_nr = terrain_h(*main_wxz(646.3, -29.5))
    add_sign_plate(ab, fr.uv_pt(704.0, -29.85, y_nr + 9.4), -ev, ez, 13.0, 5.6, "vw_wordmark", M_ATLAS, M_DARK, 0.14)
    add_tor1_plate(ab, fr.uv_pt(646.3, -29.85, y_clear_s11 + 1.55), -ev, ez, 11.4, 2.4, "tor1_fascia", M_TOR1, M_DARK, 0.12)

    # ==========================================================================
    # 2. 1:1 REAL TOR 1 GATEHOUSE / KPP COMPLEX AT EXACT OSM LOCATION (u=621..672, v=-91..-79)
    # ==========================================================================
    y_kpp_min, y_kpp_max, y_kpp = min_max_terrain_uv(620.0, 673.0, -92.0, -78.0)
    y_can_bot = y_kpp_max + 5.15   # 5.15 m clear height over entry/exit lanes!
    y_can_top = y_can_bot + 1.25   # Crisp 1.25 m thick white/silver architectural canopy fascia

    # 2A. 53 m x 14.4 m Cantilevered White/Silver Canopy Roof (skip_bot=False -> 100% SOLID white soffit ceiling!)
    add_uv_box(ab, fr, 620.0, 673.0, -92.4, -78.0, y_can_bot, y_can_top, M_WHITE, M_ROOF_F, 6.0, skip_bot=False)
    add_uv_box(ab, fr, 619.8, 673.2, -92.6, -77.8, y_can_top - 0.24, y_can_top + 0.12, M_DARK, M_STEEL, 4.0)
    # Recessed glowing white LED ceiling light strips flush on the solid canopy soffit!
    for u_led in (642.6, 649.7):
        add_uv_box(ab, fr, u_led - 0.34, u_led + 0.34, -90.8, -79.6, y_can_bot - 0.08, y_can_bot + 0.02, M_LED_WHT, M_LED_WHT, 2.0, skip_bot=False)

    # Prominent Illuminated Canopy Fascia Signage (BOTH North arriving & South departing sides!)
    for v_f, f_dir in ((-92.45, -ev), (-77.95, ev)):
        add_tor1_plate(ab, fr.uv_pt(646.2, v_f, y_can_bot + 0.64), f_dir, ez, 11.4, 1.12, "tor1_fascia", M_TOR1, M_DARK, 0.10)
        add_tor1_plate(ab, fr.uv_pt(629.0, v_f, y_can_bot + 0.64), f_dir, ez, 9.6, 1.05, "werksicherheit", M_TOR1, M_DARK, 0.10)
        add_tor1_plate(ab, fr.uv_pt(663.5, v_f, y_can_bot + 0.64), f_dir, ez, 9.6, 1.05, "werksicherheit", M_TOR1, M_DARK, 0.10)
    # Overhead glowing lane LED signs suspended cleanly from canopy soffit w/ twin steel hanger rods!
    for u_lg, v_lg, f_lg, k_lg in (
        (642.6, -91.4, -ev, "einfahrt_led"),
        (649.7, -91.4, -ev, "ausfahrt_led"),
        (649.7, -79.0,  ev, "ausfahrt_led"),
        (642.6, -79.0,  ev, "einfahrt_led"),
    ):
        add_tor1_plate(ab, fr.uv_pt(u_lg, v_lg, y_can_bot - 0.56), f_lg, ez, 2.35, 0.85, k_lg, M_TOR1, M_DARK, 0.10)
        for du_r in (-0.85, 0.85):
            ab.add_cyl(fr.uv_pt(u_lg + du_r, v_lg, y_can_bot - 0.15), fr.uv_pt(u_lg + du_r, v_lg, y_can_bot + 0.04), 0.03, 0.03, 5, M_STEEL)

    # Sleek White Cylindrical Structural Canopy Columns (100% clear of vehicle lanes!)
    for uc_c in (621.4, 637.6, 654.8, 671.6):
        for vc_c in (-91.4, -79.0):
            pc = fr.uv_ground(uc_c, vc_c)
            ab.add_cyl(pc - ez * 1.0, fr.uv_pt(uc_c, vc_c, y_can_bot + 0.05), 0.28, 0.26, 10, M_WHITE)

    # 2B. West Besucher-Empfang / Werksicherheit Pavilion (u=621.2..637.2) + East Pavilion (u=655.2..671.4)
    for u_a, u_b in ((621.2, 637.2), (655.2, 671.4)):
        add_uv_box(ab, fr, u_a, u_b, -90.4, -79.8, y_kpp_min - 2.2, y_kpp_max + 0.85, M_BRICK, M_CONC, 3.6)
        for up_c in (u_a, u_b - 1.3):
            add_uv_box(ab, fr, up_c, up_c + 1.3, -90.4, -79.8, y_kpp_max + 0.85, y_can_bot + 0.05, M_BRICK, M_DARK, 3.6)
        add_uv_box(ab, fr, u_a + 1.2, u_b - 1.2, -90.35, -79.85, y_kpp_max + 0.85, y_can_bot + 0.05, M_DARK, M_DARK, 3.0)
        u_mid = 0.5 * (u_a + u_b)
        w_gl = (u_b - u_a) - 2.8
        add_tor1_plate(ab, fr.uv_pt(u_mid, -90.42, y_kpp_max + 2.75), -ev, ez, w_gl, 3.45, "lobby_interior", M_TOR1, M_DARK, 0.04)
        add_tor1_plate(ab, fr.uv_pt(u_mid, -79.78, y_kpp_max + 2.75),  ev, ez, w_gl, 3.45, "lobby_interior", M_TOR1, M_DARK, 0.04)
        for km in range(5):
            um = u_a + 1.4 + w_gl * (km / 4.0)
            for vm in (-90.46, -79.74):
                ab.add_beam(fr.uv_pt(um, vm, y_kpp_max + 0.85), fr.uv_pt(um, vm, y_can_bot), 0.11, 0.12, M_STEEL)
    # Exact OSM Volkswagen Bank ATM kiosk recessed into North facade of West Pavilion (u=630.7, v=-90.5)
    add_uv_box(ab, fr, 629.5, 631.9, -90.75, -90.2, y_kpp_max + 0.1, y_kpp_max + 2.45, M_VWBLUE, M_DARK, 2.0)
    add_tor1_plate(ab, fr.uv_pt(630.7, -90.78, y_kpp_max + 1.55), -ev, ez, 2.15, 1.10, "vw_bank_atm", M_TOR1, M_DARK, 0.04)
    # Crisp dark-framed glazed double entrance doors neatly integrated into curtain walls (NO floating grey slabs!)
    for u_ent, v_ent in ((634.0, -90.48), (634.0, -79.72), (658.4, -90.48), (658.4, -79.72)):
        add_uv_box(ab, fr, u_ent - 1.15, u_ent + 1.15, v_ent - 0.08, v_ent + 0.08, y_kpp_max + 0.02, y_kpp_max + 2.55, M_DARK, M_DARK, 2.0)
        add_uv_box(ab, fr, u_ent - 1.02, u_ent + 1.02, v_ent - 0.10, v_ent + 0.10, y_kpp_max + 0.14, y_kpp_max + 2.42, M_GLASS, M_DARK, 2.0)
        add_uv_box(ab, fr, u_ent - 0.04, u_ent + 0.04, v_ent - 0.12, v_ent + 0.12, y_kpp_max + 0.10, y_kpp_max + 2.45, M_STEEL, M_STEEL, 1.0)

    # 2C. Central Concrete Security Island (u=644.8..647.5, v=-91.6..-79.0) + Glazed Pfoertnerhaus Guardhouse!
    add_uv_box(ab, fr, 644.8, 647.5, -91.6, -79.0, y_kpp_min - 1.8, y_kpp_max + 0.22, M_CONC_LT, M_CONC_LT, 3.0)
    for vb_i in (-91.1, -79.5):
        for ub_i in (645.2, 646.15, 647.1):
            pb = fr.uv_pt(ub_i, vb_i, y_kpp_max + 0.20)
            ab.add_cyl(pb - ez * 0.2, pb + ez * 0.95, 0.09, 0.09, 6, M_YELLOW)
            ab.add_cyl(pb + ez * 0.65, pb + ez * 0.82, 0.094, 0.094, 6, M_DARK)
            ab.add_cyl(pb + ez * 0.30, pb + ez * 0.46, 0.094, 0.094, 6, M_DARK)
    add_uv_box(ab, fr, 645.05, 647.25, -89.2, -82.0, y_kpp_max + 0.20, y_kpp_max + 1.12, M_DARK, M_DARK, 2.5)
    add_uv_box(ab, fr, 645.10, 647.20, -89.15, -82.05, y_kpp_max + 1.12, y_kpp_max + 3.05, M_GLASS, M_DARK, 2.5)
    add_uv_box(ab, fr, 644.95, 647.35, -89.35, -81.85, y_kpp_max + 3.05, y_kpp_max + 3.45, M_DARK, M_STEEL, 2.5, skip_bot=False)
    add_tor1_plate(ab, fr.uv_pt(645.04, -85.6, y_kpp_max + 2.08), -eu, ez, 6.75, 1.82, "guard_interior", M_TOR1, M_DARK, 0.04)
    add_tor1_plate(ab, fr.uv_pt(647.26, -85.6, y_kpp_max + 2.08),  eu, ez, 6.75, 1.82, "guard_interior", M_TOR1, M_DARK, 0.04)
    add_tor1_plate(ab, fr.uv_pt(646.15, -89.22, y_kpp_max + 2.08), -ev, ez, 1.95, 1.82, "guard_interior", M_TOR1, M_DARK, 0.04)
    add_tor1_plate(ab, fr.uv_pt(646.15, -81.98, y_kpp_max + 2.08),  ev, ez, 1.95, 1.82, "guard_interior", M_TOR1, M_DARK, 0.04)
    add_uv_box(ab, fr, 644.82, 645.10, -86.6, -84.6, y_kpp_max + 1.06, y_kpp_max + 1.15, M_STEEL, M_STEEL, 1.5)
    add_uv_box(ab, fr, 647.20, 647.48, -86.6, -84.6, y_kpp_max + 1.06, y_kpp_max + 1.15, M_STEEL, M_STEEL, 1.5)

    # 2D. EXACT OSM DUAL AUTOMATED BARRIER ARMS (Schranken) raised cleanly 46/48 deg BELOW overhead LED signs!
    add_automated_barrier(ab, fr, eu, ev, ez, 645.05, -85.8, -1.0, 639.4, M_TOR1, M_LED_GRN, raise_deg=46.0)
    add_automated_barrier(ab, fr, eu, ev, ez, 647.25, -85.8, +1.0, 653.0, M_TOR1, M_LED_GRN, raise_deg=48.0)
    for u_rf, v_rf, f_rf in ((645.05, -89.8, -ev), (647.25, -81.2, ev)):
        prf = fr.uv_ground(u_rf, v_rf)
        ab.add_cyl(prf - ez * 0.2, prf + ez * 1.25, 0.065, 0.065, 6, M_STEEL)
        add_tor1_plate(ab, prf + ez * 1.28 + f_rf * 0.06, f_rf, ez, 0.30, 0.42, "rfid_reader", M_TOR1, M_DARK, 0.06)

    # 2E. EXACT OSM FULL-HEIGHT PEDESTRIAN TURNSTILES (Drehkreuze) at (633.8, -72.9) & (658.6, -72.9)!
    add_turnstile_wing(ab, fr, eu, ev, ez, 633.8, -72.9, M_LED_GRN, M_TOR1)
    add_turnstile_wing(ab, fr, eu, ev, ez, 658.6, -72.9, M_LED_GRN, M_TOR1)

    # 2F. EXACT OSM COVERED BICYCLE PARKING BUILDING (Fahrradhaus, u=593..619, v=-92..-71.5 — solid roof & lean racks!)
    y_bk_min, y_bk_max, y_bk = min_max_terrain_uv(593.0, 619.0, -92.0, -71.5)
    add_uv_surface_patch(ab, fr, 593.0, 619.0, -92.0, -71.5, M_PAVE, uv_tile=3.0, step=4.0, z_lift=0.11, skirt=-0.38, kerb_mat=M_CONC_LT)
    add_uv_box(ab, fr, 593.5, 618.5, -91.5, -72.0, y_bk_max + 2.75, y_bk_max + 3.05, M_DARK, M_STEEL, 4.0, skip_bot=False)
    for ub_p in (594.0, 602.0, 610.0, 618.0):
        for vb_p in (-91.2, -72.3):
            pb = fr.uv_ground(ub_p, vb_p)
            ab.add_cyl(pb - ez * 0.3, fr.uv_pt(ub_p, vb_p, y_bk_max + 2.85), 0.08, 0.08, 6, M_STEEL)
    add_uv_box(ab, fr, 593.6, 594.0, -91.2, -72.2, y_bk_min - 0.5, y_bk_max + 2.75, M_TRAP_D, M_DARK, 3.0)
    add_uv_box(ab, fr, 594.0, 618.0, -72.4, -72.0, y_bk_min - 0.5, y_bk_max + 2.75, M_TRAP_D, M_DARK, 3.0)
    for v_rk in (-87.5, -81.0, -75.0):
        for u_rk in range(596, 616, 3):
            y_rk = terrain_h(*main_wxz(float(u_rk), v_rk)) + 0.11
            add_uv_box(ab, fr, u_rk - 0.04, u_rk + 0.04, v_rk - 0.35, v_rk + 0.35, y_rk, y_rk + 0.72, M_STEEL, M_STEEL, 1.0)

    # 2G. EXACT OSM YELLOW DEUTSCHE POST MAILBOX (u=627.3, v=-99.6) & WERKPLAN TOTEM (u=633.6, v=-95.2)
    #     Seated cleanly ON TOP of the flat architectural West Tor 1 terrace (y_terrace = y_kpp_max + 0.08 -> ZERO uneven slope!)
    y_terrace = y_kpp_max + 0.08
    ab.add_cyl(fr.uv_pt(627.3, -99.6, y_terrace - 0.15), fr.uv_pt(627.3, -99.6, y_terrace + 1.05), 0.048, 0.048, 6, M_STEEL)
    add_uv_box(ab, fr, 627.08, 627.52, -99.78, -99.42, y_terrace + 1.00, y_terrace + 1.56, M_POST_YEL, M_POST_YEL, 1.0, skip_bot=False)
    add_tor1_plate(ab, fr.uv_pt(627.3, -99.80, y_terrace + 1.28), -ev, ez, 0.40, 0.50, "postbox_face", M_TOR1, M_POST_YEL, 0.02)

    add_uv_box(ab, fr, 632.94, 634.26, -95.32, -95.08, y_terrace - 0.15, y_terrace + 2.38, M_VWBLUE, M_DARK, 2.0)
    add_tor1_plate(ab, fr.uv_pt(633.6, -95.34, y_terrace + 1.48), -ev, ez, 1.18, 1.55, "besucher_info", M_TOR1, M_DARK, 0.03)
    add_tor1_plate(ab, fr.uv_pt(633.6, -95.06, y_terrace + 1.48),  ev, ez, 1.18, 1.55, "besucher_info", M_TOR1, M_DARK, 0.03)

    # ==========================================================================
    # 3. 1:1 DR.-RUDOLF-LEIDING-PLATZ FLAT LEVEL FORECOURT TERRACES + VERTICAL CONCRETE CURBS!
    #    Eliminates bumpy terrain folding in front of ATM / Werkplan / Deutsche Post mailbox!
    # ==========================================================================
    add_uv_box(ab, fr, 620.0, 639.4, -101.2, -67.0, y_kpp_min - 2.2, y_terrace, M_CONC_LT, M_PAVE, uv_scale=2.8)
    add_uv_box(ab, fr, 653.2, 673.5, -101.0, -67.0, y_kpp_min - 2.2, y_terrace, M_CONC_LT, M_PAVE, uv_scale=2.8)
    add_uv_surface_patch(ab, fr, 626.0, 643.0, -49.0, -29.8, M_PAVE, uv_tile=2.8, step=3.0, z_lift=0.12, skirt=-0.40, kerb_mat=M_CONC_LT)
    add_uv_surface_patch(ab, fr, 649.6, 676.0, -49.0, -29.8, M_PAVE, uv_tile=2.8, step=3.0, z_lift=0.12, skirt=-0.40, kerb_mat=M_CONC_LT)

    # 3B. Exact OSM 6-Car Visitor Short-Stay Parking Pocket (WAY 209081715, u=631.5..639.5, v=-127.5..-105.0)
    add_uv_surface_patch(ab, fr, 631.5, 639.5, -127.5, -105.0, M_ASP, uv_tile=3.5, step=2.5, z_lift=0.09, skirt=-0.40, kerb_mat=M_CONC_LT)
    for iv_p in range(7):
        vp = -126.5 + iv_p * 3.25
        add_uv_decal_quad(ab, fr, 632.0, 638.8, vp - 0.07, vp + 0.07, M_MARK_W, z_lift=0.115)
        if iv_p < 6:
            p_ws = fr.uv_ground(632.6, vp + 1.62, 0.09)
            ab.add_beam(p_ws - ev * 0.95, p_ws + ev * 0.95, 0.22, 0.16, M_CONC_LT)
    add_uv_surface_patch(ab, fr, 629.5, 631.5, -129.0, -103.5, M_PAVE, uv_tile=2.4, step=2.5, z_lift=0.14, skirt=-0.40, kerb_mat=M_CONC_LT)

    # 3C. Roadside Nordstrasse Parking Bays & 6 VIVID GREEN EV CHARGING SPOTS + VW ELLI WALLBOXES
    add_uv_surface_patch(ab, fr, 596.0, 630.0, -64.5, -57.2, M_ASP, uv_tile=3.5, step=3.5, z_lift=0.09, skirt=-0.40, kerb_mat=M_CONC_LT)
    add_uv_surface_patch(ab, fr, 662.0, 710.0, -64.5, -57.2, M_ASP, uv_tile=3.5, step=3.5, z_lift=0.09, skirt=-0.40, kerb_mat=M_CONC_LT)
    for bay_u0, bay_u1, ev_u_start in ((597.0, 629.0, 614.0), (663.0, 709.0, 663.0)):
        u_cur = bay_u0
        idx_ev = 0
        while u_cur + 2.7 <= bay_u1:
            is_ev = (ev_u_start <= u_cur < ev_u_start + 8.5)
            if is_ev:
                add_uv_decal_quad(ab, fr, u_cur + 0.14, u_cur + 2.56, -64.1, -57.6, M_EV_GRN, z_lift=0.105)
                if idx_ev % 2 == 0:
                    add_ev_charging_pillar(ab, fr, eu, ev, ez, u_cur + 2.7, -64.8, M_TOR1, M_EV_GRN)
                idx_ev += 1
            add_uv_decal_quad(ab, fr, u_cur - 0.06, u_cur + 0.06, -64.2, -57.4, M_MARK_W, z_lift=0.112)
            u_cur += 2.7
        add_uv_decal_quad(ab, fr, u_cur - 0.06, u_cur + 0.06, -64.2, -57.4, M_MARK_W, z_lift=0.112)
    for u_evs in (618.0, 667.0):
        pe = fr.uv_ground(u_evs, -65.2)
        ab.add_cyl(pe - ez * 0.3, pe + ez * 2.55, 0.038, 0.038, 6, M_STEEL)
        add_tor1_plate(ab, pe + ez * 2.30 + ev * 0.04, ev, ez, 0.86, 0.42, "ev_charge_sign", M_TOR1, M_STEEL, 0.025, double_sided=True)

    # 3D. Crisp Raised Road Markings: Zebra Crosswalks, Stop Lines & Lane Arrows (NO diagonal median overlap!)
    for iz in range(12):
        uz0 = 640.2 + iz * 1.02
        add_uv_decal_quad(ab, fr, uz0, uz0 + 0.52, -96.4, -93.0, M_MARK_W, z_lift=0.062)
    for iz in range(6):
        uz0 = 643.6 + iz * 0.92
        add_uv_decal_quad(ab, fr, uz0, uz0 + 0.46, -66.5, -63.8, M_MARK_W, z_lift=0.062)
    add_uv_decal_quad(ab, fr, 640.5, 644.5, -90.9, -90.4, M_MARK_W, z_lift=0.064)
    add_uv_decal_quad(ab, fr, 647.8, 651.8, -80.4, -79.9, M_MARK_W, z_lift=0.064)
    add_road_arrow(ab, fr, 642.8, -104.0, dir_v=+1.0, mat_idx=M_MARK_W, z_lift=0.064)
    add_road_arrow(ab, fr, 649.8, -104.0, dir_v=-1.0, mat_idx=M_MARK_W, z_lift=0.064)
    add_road_arrow(ab, fr, 644.4, -118.0, dir_v=+1.0, mat_idx=M_MARK_W, z_lift=0.064)
    add_road_arrow(ab, fr, 651.5, -118.0, dir_v=-1.0, mat_idx=M_MARK_W, z_lift=0.064)
    add_road_arrow(ab, fr, 646.3, -42.0,  dir_v=+1.0, mat_idx=M_MARK_W, z_lift=0.064)

    # 3E. ALL 5 EXACT OSM TRAFFIC LIGHTS (Ampeln) AT DR.-RUDOLF-LEIDING-PLATZ JUNCTION!
    add_traffic_signal(ab, fr, eu, ev, ez, 659.2, -135.5, -ev, M_LED_RED, M_LED_AMB, M_LED_GRN, mast_arm_dir=-eu, green_on=True)
    add_traffic_signal(ab, fr, eu, ev, ez, 637.5, -137.5,  eu, M_LED_RED, M_LED_AMB, M_LED_GRN, mast_arm_dir=None, green_on=False)
    add_traffic_signal(ab, fr, eu, ev, ez, 650.2, -151.8, -ev, M_LED_RED, M_LED_AMB, M_LED_GRN, mast_arm_dir=eu,  green_on=True)
    add_traffic_signal(ab, fr, eu, ev, ez, 678.5, -184.5, -ev, M_LED_RED, M_LED_AMB, M_LED_GRN, mast_arm_dir=-eu, green_on=False)
    add_traffic_signal(ab, fr, eu, ev, ez, 648.5, -189.5,  ev, M_LED_RED, M_LED_AMB, M_LED_GRN, mast_arm_dir=eu,  green_on=True)

    # 3F. COMPLETE STVO SIGN ENSEMBLES DIRECTLY FROM STREET VIEW 11_sv & 12_sv!
    #     1) Grassy Triangle Island Post (u=641.2, v=-132.5 — exact 12_sv hero foreground!):
    #        Zeichen 272 (Wendeverbot) + Zusatzzeichen "Werksverkehr frei" + Zeichen 253 (LKW-Verbot)!
    sp1 = fr.uv_ground(641.2, -132.5)
    ab.add_cyl(sp1 - ez * 0.4, sp1 + ez * 3.55, 0.044, 0.044, 8, M_STEEL)
    add_sign_plate(ab, sp1 + ez * 3.18 - ev * 0.05, -ev, ez, 0.68, 0.68, "stvo_no_uturn",  M_ATLAS, M_STEEL, 0.025)
    add_sign_plate(ab, sp1 + ez * 2.52 - ev * 0.05, -ev, ez, 0.74, 0.42, "stvo_werk_frei", M_ATLAS, M_STEEL, 0.025)
    add_sign_plate(ab, sp1 + ez * 1.88 - ev * 0.05, -ev, ez, 0.68, 0.68, "stvo_no_truck",  M_ATLAS, M_STEEL, 0.025)

    #     2) Approach Ramp Left Verge Post (u=655.4, v=-118.5 — exact 11_sv left verge!):
    #        Zeichen 267 (Einfahrt verboten) facing approaching drivers + Tempo 30!
    sp2 = fr.uv_ground(655.4, -118.5)
    ab.add_cyl(sp2 - ez * 0.4, sp2 + ez * 2.95, 0.042, 0.042, 8, M_STEEL)
    add_tor1_plate(ab, sp2 + ez * 2.60 - ev * 0.05, -ev, ez, 0.64, 0.64, "stvo_einfahrt", M_TOR1, M_STEEL, 0.025)
    add_tor1_plate(ab, sp2 + ez * 1.92 - ev * 0.05, -ev, ez, 0.64, 0.64, "stvo_tempo30",  M_TOR1, M_STEEL, 0.025)

    #     3) Approach Ramp Right Verge Post (u=640.0, v=-116.5 — exact 11_sv right verge stack!):
    #        Einfahrt verboten + "Parken nur auf gekennzeichneten Flaechen" + LKW-Verbot + blue Rechts vorbei!
    sp3 = fr.uv_ground(640.0, -116.5)
    ab.add_cyl(sp3 - ez * 0.4, sp3 + ez * 3.85, 0.044, 0.044, 8, M_STEEL)
    add_tor1_plate(ab, sp3 + ez * 3.52 - ev * 0.05, -ev, ez, 0.62, 0.62, "stvo_einfahrt",   M_TOR1, M_STEEL, 0.025)
    add_tor1_plate(ab, sp3 + ez * 2.92 - ev * 0.05, -ev, ez, 0.72, 0.38, "stvo_parken_txt", M_TOR1, M_STEEL, 0.025)
    add_sign_plate(ab, sp3 + ez * 2.34 - ev * 0.05, -ev, ez, 0.62, 0.62, "stvo_no_truck",   M_ATLAS, M_STEEL, 0.025)
    add_tor1_plate(ab, sp3 + ez * 1.66 - ev * 0.05, -ev, ez, 0.62, 0.62, "stvo_rechts",     M_TOR1, M_STEEL, 0.025)

    #     4) Zebra Crosswalk Z 350 Signs flanking Tor 1 crosswalk (v=-95.0)
    for u_zb in (639.2, 653.4):
        pz = fr.uv_ground(u_zb, -95.0)
        ab.add_cyl(pz - ez * 0.35, pz + ez * 2.85, 0.040, 0.040, 8, M_STEEL)
        add_tor1_plate(ab, pz + ez * 2.52 - ev * 0.04, -ev, ez, 0.62, 0.62, "stvo_zebra", M_TOR1, M_STEEL, 0.025, double_sided=True)

    # 3G. Low Concrete Retaining Wall + Twin-Rail Galvanized Guardrails along Sunken Ramp under Skybridge (12_sv right!)
    def add_retaining_wall_rail(u_a, v_a, u_b, v_b):
        L = math.hypot(u_b - u_a, v_b - v_a)
        segs = max(2, int(round(L / 2.2)))
        for k in range(segs):
            t0, t1 = k / segs, (k + 1) / segs
            p0 = fr.uv_ground(u_a + (u_b - u_a) * t0, v_a + (v_b - v_a) * t0)
            p1 = fr.uv_ground(u_a + (u_b - u_a) * t1, v_a + (v_b - v_a) * t1)
            ab.add_beam(p0 + ez * 0.20, p1 + ez * 0.20, 0.32, 0.95, M_CONC_LT)
            ab.add_beam(p0 + ez * 1.25, p1 + ez * 1.25, 0.05, 0.05, M_STEEL)
            ab.add_beam(p0 + ez * 0.92, p1 + ez * 0.92, 0.04, 0.04, M_STEEL)
            ab.add_cyl(p0 + ez * 0.65, p0 + ez * 1.28, 0.032, 0.032, 6, M_STEEL)
        p_end = fr.uv_ground(u_b, v_b)
        ab.add_cyl(p_end + ez * 0.65, p_end + ez * 1.28, 0.032, 0.032, 6, M_STEEL)

    add_retaining_wall_rail(626.8, -145.0, 643.5, -145.0)
    add_retaining_wall_rail(626.8, -145.0, 626.8, -166.0)

    # 3H. Tiered Trimmed Evergreen Boxwood Hedges stepping along East Approach Curve Verge (exact 11_sv left!)
    add_sculpted_hedge_uv(ab, fr, 656.8, -131.0, 654.4, -104.0, M_HEDGE_D, M_HEDGE_L, h=0.92, w=1.25, seed=111)
    add_sculpted_hedge_uv(ab, fr, 659.2, -130.0, 657.0, -104.0, M_HEDGE_D, M_HEDGE_L, h=1.35, w=1.40, seed=112)
    # Neat clipped hedges framing the grassy sign triangle & bicycle house
    add_sculpted_hedge_uv(ab, fr, 639.0, -135.5, 629.5, -135.5, M_HEDGE_D, M_HEDGE_L, h=0.72, w=0.80, seed=113)
    add_sculpted_hedge_uv(ab, fr, 593.0, -93.5,  619.0, -93.5,  M_HEDGE_D, M_HEDGE_L, h=0.85, w=0.75, seed=114)

    # 3I. Exact OSM NVV Bus Stop "VW-Haupttor" (PLACE 629 at 2572.9,-949.9 = u=761.2,v=-186.6):
    #     Keep paved boarding platform & orange bins, omit duplicate sign pole so live C++ NVV pole + DFI never double-stacks!
    add_uv_surface_patch(ab, fr, 750.0, 774.0, -190.5, -183.5, M_PAVE, uv_tile=2.4, step=4.0, z_lift=0.11, skirt=-0.35, kerb_mat=M_CONC_LT)
    for ub_w, vb_w in ((763.5, -186.8), (730.9, -168.1), (636.2, -94.0)):
        pw = fr.uv_ground(ub_w, vb_w)
        if ub_w == 636.2:
            pw = fr.uv_pt(ub_w, vb_w, y_terrace)
        ab.add_cyl(pw - ez * 0.2, pw + ez * 0.95, 0.035, 0.035, 6, M_STEEL)
        ab.add_cyl(pw + ez * 0.35, pw + ez * 0.88, 0.21, 0.23, 8, M_ORANGE)

    # 3J. Exact OSM Perimeter Security Fence (WAY 209397262 wrapping east of Tor 1 around pond!)
    fence_pts = [(672.0, -85.0), (688.0, -85.0), (688.0, -132.0), (748.0, -140.0), (826.0, -122.0)]
    for fi in range(len(fence_pts) - 1):
        fa_u, fa_v = fence_pts[fi]
        fb_u, fb_v = fence_pts[fi + 1]
        fl = math.hypot(fb_u - fa_u, fb_v - fa_v)
        np_f = max(2, int(round(fl / 5.5)))
        for k in range(np_f):
            t0, t1 = k / np_f, (k + 1) / np_f
            p0 = fr.uv_ground(fa_u + (fb_u - fa_u) * t0, fa_v + (fb_v - fa_v) * t0)
            p1 = fr.uv_ground(fa_u + (fb_u - fa_u) * t1, fa_v + (fb_v - fa_v) * t1)
            ab.add_cyl(p0 - ez * 0.3, p0 + ez * 2.25, 0.036, 0.036, 5, M_DARK)
            for hz_f in (0.35, 1.25, 2.05):
                ab.add_beam(p0 + ez * hz_f, p1 + ez * hz_f, 0.03, 0.035, M_DARK)

    # 5 Iconic VW Corporate Flagpoles flanking East side of inner plaza (visible between Tor 1 & Nordrandbau!)
    for k in range(5):
        uf = 668.0 + k * 5.2
        pf = fr.uv_ground(uf, -42.5)
        ab.add_cyl(pf - ez * 0.5, pf + ez * 11.5, 0.10, 0.06, 8, M_STEEL)
        add_sign_plate(ab, pf + ez * 9.2 + eu * 0.95, -ev, ez, 1.75, 3.4, "vw_flag", M_ATLAS, M_ATLAS, 0.03, double_sided=True)

    # ==========================================================================
    # 4. 1:1 EXACT OSM PEDESTRIAN SKYBRIDGE (u=624.5, v=-101..-188 -> 605.6,-205.3!)
    #    Bright architectural concrete deck, dense crisp vertical picket railings & bridge lamps (12_sv!)
    # ==========================================================================
    def add_skybridge_span(u_a, v_a, y_a, u_b, v_b, y_b, width=3.8, pier_fracs=()):
        pa = fr.uv_pt(u_a, v_a, y_a)
        pb = fr.uv_pt(u_b, v_b, y_b)
        d = pb - pa
        dlen = d.length
        if dlen < 0.4:
            return
        t = d / dlen
        right = Vector((t.y, -t.x, 0.0)).normalized() * (width * 0.5)
        bot_h = Vector((0, 0, -0.78))
        t0, t1, t2, t3 = pa - right, pb - right, pb + right, pa + right
        b0, b1, b2, b3 = t0 + bot_h, t1 + bot_h, t2 + bot_h, t3 + bot_h
        uv_l = [(0, 0), (dlen / 4.0, 0), (dlen / 4.0, 1.0), (0, 1.0)]
        # Deck asphalt/paver top + bright architectural concrete fascia & underside soffit!
        ab.add_quad(t0, t1, t2, t3, uv_l, M_ASP)
        ab.add_quad(b3, b2, b1, b0, uv_l, M_CONC_LT)
        ab.add_quad(b0, b1, t1, t0, uv_l, M_CONC_LT)
        ab.add_quad(b2, b3, t3, t2, uv_l, M_CONC_LT)
        # Dense bright galvanized vertical-picket railings matching 12_sv_skybridge_plaza.png!
        rail_h = 1.24
        for sgn_r in (-1.0, 1.0):
            rr = right * (sgn_r * 0.94)
            ab.add_beam(pa + rr + ez * rail_h, pb + rr + ez * rail_h, 0.065, 0.055, M_WHITE)
            ab.add_beam(pa + rr + ez * 0.62, pb + rr + ez * 0.62, 0.045, 0.040, M_STEEL)
            ab.add_beam(pa + rr + ez * 0.16, pb + rr + ez * 0.16, 0.045, 0.045, M_STEEL)
            n_pick = max(3, int(dlen / 2.2))
            for kp in range(n_pick + 1):
                f_p = kp / n_pick
                pp = pa.lerp(pb, f_p) + rr
                ab.add_beam(pp, pp + ez * rail_h, 0.035, 0.035, M_WHITE)
        # Rectangular architectural concrete piers cleanly placed at exact road-free fractions!
        for fp in pier_fracs:
            ux_p = u_a + (u_b - u_a) * fp
            vx_p = v_a + (v_b - v_a) * fp
            yp_top = y_a + (y_b - y_a) * fp - 0.72
            yp_g = terrain_h(*main_wxz(ux_p, vx_p))
            pb_p = fr.uv_pt(ux_p, vx_p, yp_g - 2.2)
            pt_p = fr.uv_pt(ux_p, vx_p, yp_top)
            ab.add_beam(pb_p, pt_p, 1.35, 0.65, M_CONC_LT)
            ab.add_beam(pt_p - right * 0.88, pt_p + right * 0.88, 0.72, 0.56, M_CONC_LT)

    y_road_under = max(terrain_h(*main_wxz(624.5, -141.0)), terrain_h(*main_wxz(624.5, -150.0)))
    y_br_hi = y_road_under + 6.15
    # Main straight OSM bridge span (u=624.5, v=-101.0 -> -188.5), piers strictly off live carriageways!
    add_skybridge_span(624.5, -101.0, y_br_hi, 624.0, -188.5, y_br_hi, width=3.8, pier_fracs=(0.04, 0.25, 0.37, 0.72, 0.96))
    # South staircase/ramp grounded cleanly all the way down to Tor 1 West plaza (u=624.5, v=-101 -> v=-132.0)!
    y_tor_land = terrain_h(*main_wxz(624.5, -132.0)) + 0.08
    add_skybridge_span(624.5, -101.0, y_br_hi, 624.5, -132.0, y_tor_land, width=3.2, pier_fracs=(0.45, 0.85))
    # North curved descent ramp into Parkplatz Nord 1 matching exact OSM BRIDGE FOOTWAY!
    y_n_land = terrain_h(*main_wxz(605.6, -205.3)) + 0.25
    add_skybridge_span(624.0, -188.5, y_br_hi, 616.5, -201.0, (y_br_hi + y_n_land) * 0.52, width=3.6, pier_fracs=(0.5,))
    add_skybridge_span(616.5, -201.0, (y_br_hi + y_n_land) * 0.52, 605.6, -205.3, y_n_land, width=3.6, pier_fracs=(0.85,))
    # Sleek vertical pedestrian bridge lamps along the main skybridge deck (12_sv!)
    for vb_l in (-114.0, -136.0, -158.0, -180.0):
        pl = fr.uv_pt(622.6, vb_l, y_br_hi)
        ab.add_cyl(pl, pl + ez * 4.2, 0.055, 0.042, 6, M_STEEL)
        ab.add_beam(pl + ez * 4.2, pl + ez * 4.2 + eu * 0.85, 0.24, 0.10, M_DARK)
        ab.add_beam(pl + ez * 4.14 + eu * 0.30, pl + ez * 4.14 + eu * 0.80, 0.18, 0.04, M_LED_WHT)

    # ==========================================================================
    # 5. WHITE 3-STORY OFFICE ANNEX (EXACT OSM FOOTPRINT u=758..808, v=-107..-76)
    #    & LANDSCAPED OVAL RETENTION POND (u=716, v=-100) — ZERO ALPHA-CARD TREES!
    # ==========================================================================
    y_min_a, y_max_a, y_avg_a = min_max_terrain_uv(758.0, 808.0, -107.0, -76.0)
    add_uv_box(ab, fr, 758.0, 808.0, -107.0, -76.0, y_min_a - 3.0, y_avg_a + 9.6, M_WHITE, M_ROOF_F, 6.0)
    # Exact OSM south entrance vestibule (u=781..787, v=-76..-70)
    add_uv_box(ab, fr, 781.0, 787.0, -76.0, -70.0, y_min_a - 2.5, y_avg_a + 4.2, M_WHITE, M_DARK, 3.0)
    add_uv_box(ab, fr, 781.4, 786.6, -70.1, -69.9, y_avg_a + 0.2, y_avg_a + 3.4, M_GLASS, M_DARK, 3.0)
    for fl in range(3):
        fy0 = y_avg_a + 0.9 + fl * 3.0
        add_uv_box(ab, fr, 757.8, 808.2, -107.2, -75.8, fy0, fy0 + 1.65, M_GLASS, M_DARK, 4.0)
    add_uv_box(ab, fr, 757.7, 808.3, -107.3, -75.7, y_avg_a + 9.2, y_avg_a + 10.1, M_DARK, M_STEEL, 4.0)
    add_uv_box(ab, fr, 774.0, 796.0, -98.0, -84.0, y_avg_a + 9.6, y_avg_a + 12.1, M_STEEL, M_DARK, 4.0)

    # Oval stormwater retention pond (levelled cleanly above max rim elevation -> ZERO Pac-Man terrain clip!)
    _, y_pond_max, _ = min_max_terrain_uv(694.0, 738.0, -114.0, -86.0)
    y_pond = y_pond_max + 0.16
    n_p = 20
    rx_p, rz_p = 21.0, 13.0
    p_ctr = fr.uv_pt(716.0, -100.0, y_pond)
    p_ring, b_ring, g_ring = [], [], []
    for k in range(n_p):
        a = 2.0 * math.pi * k / n_p
        ca, sa = math.cos(a), math.sin(a)
        p_ring.append(fr.uv_pt(716.0 + ca * rx_p, -100.0 + sa * rz_p, y_pond))
        b_ring.append(fr.uv_pt(716.0 + ca * (rx_p + 2.6), -100.0 + sa * (rz_p + 2.2), y_pond + 0.24))
        g_ring.append(fr.uv_ground(716.0 + ca * (rx_p + 6.5), -100.0 + sa * (rz_p + 5.5), -0.60))
    for k in range(n_p):
        kn = (k + 1) % n_p
        ab.add_tri(p_ctr, p_ring[kn], p_ring[k], [(0.5, 0.5), (1, 0), (0, 1)], M_WATER)
        ab.add_quad(p_ring[k], p_ring[kn], b_ring[kn], b_ring[k], [(0, 0), (2, 0), (2, 1), (0, 1)], M_GRASS)
        ab.add_quad(b_ring[k], b_ring[kn], g_ring[kn], g_ring[k], [(0, 0), (2, 0), (2, 1), (0, 1)], M_GRASS)
    # Zero baked geometric trees around pond — live DriveSim Poly Haven trees provide foliage!

    # ==========================================================================
    # 6. TALL STREETLAMPS ALONG DR.-RUDOLF-LEIDING-PLATZ & NORDSTRASSE (11_sv & 12_sv!)
    # ==========================================================================
    for ul, vl, d_arm in [
        (654.2, -108.0, -eu), (656.8, -126.0, -eu), (661.5, -144.0, -eu), (668.5, -162.0, -eu),
        (638.5, -108.0,  eu), (642.5, -126.0,  eu), (646.5, -155.0,  eu),
        (615.0, -56.0,  -ev), (634.0, -56.0,  -ev), (658.0, -56.0,  -ev), (682.0, -56.0, -ev), (715.0, -56.0, -ev),
    ]:
        add_streetlamp(ab, fr.uv_ground(ul, vl), height=8.8, arm_dir=d_arm)
    for uk in range(360, 960, 48):
        if 610 <= uk <= 725:
            continue
        add_streetlamp(ab, fr.uv_ground(float(uk), -36.0), height=9.2, arm_dir=-ev)

    return export_modular_glb(ab, mats, "VW_Werk_Tor1_Verwaltung", "vw_werk_tor1_verwaltung", image_fmt="JPEG", jpeg_q=76)


if __name__ == "__main__":
    build_tor1_verwaltung_v2()
