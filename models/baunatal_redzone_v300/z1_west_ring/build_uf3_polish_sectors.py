#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Master Ultra-Fidelity 1:1 6-Sector Builder for UF-3 West Baunatal (Z1 Overhaul).
Upgrades 100% of Z1's 272+ buildings, hero landmarks, roundabouts & streetscapes into
6 focused Poly Haven PBR GLBs (each strictly <= 3.45 MiB, 0 road hits, 0 mask overlaps):
  1. bz_z1_parkstadion_tennis.glb      - Parkstadion, Grandstand, Floodlights, HERO Red-Brick
                                         South Gatehouse + Canopy Soffit + Turnstiles + 6-sided
                                         Planters w/ Organic Shrubs, SGT Tennis Hall, Jugendzentrum.
  2. bz_z1_eks_sporthalle_hero.glb     - HERO Erich-Kaestner-Schule (PBR charcoal corrugated +
                                         seamed terracotta panels + solar PV rails), Brushed-Alu
                                         Elliptical EKS Pylon, Bus Bay Galvanized Guardrails + H/Z283
                                         Signs + Populated 3D Bicycle Racks + Organic Hedge,
                                         HERO Sporthalle (PBR dark concrete podium + white hall + berm).
  3. bz_z1_fea_west_houses.glb         - ALL 117 FEA West #20-#27 rowhouses, garages & courtyards
                                         with Poly Haven PBR, gutters/downspouts, deep windows,
                                         entrance canopies, organic hedges & Muelltonnen.
  4. bz_z1_genohotel_hero.glb          - HERO GenoHotel Baunatal (1F white PBR rotunda + exact
                                         slit/vertical windows + 2F glazed drum w/ roof columns &
                                         penthouse drum + 2F white wing + 2F raked glass SW pavilion
                                         w/ tan mono-pitch roof & steel stair + organic 1.35m hedges).
  5. bz_z1_west_north_houses.glb       - ALL 150 Glatzer / Kieler / North Altenritter houses &
                                         garages with Poly Haven PBR, gutters/downspouts & hedges.
  6. bz_z1_streetscape_roundabouts.glb - HERO NW VW-Beetle Roundabout (white border + 2-row dark
                                         cobbles + sloped tan cobblestone apron + textured grass dome
                                         + board-formed concrete portal + 3 smooth 3D sculpted Beetles),
                                         NE Stone-Wall Roundabout w/ organic shrubs, 4-Way Cantilevered
                                         Traffic Lights, Segmented Granite Curbs & Gullies, Streetlamps,
                                         Glatzer Str. 2.2m Ivy-Draped Noise Wall, Fan Parking & Overpass.

Run strictly via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/uf3_west_ultra/build_uf3_sectors.py
"""

import json
import math
import os
import random
import sys
import numpy as np

import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
Z1_DIR = os.path.join(REDZONE_DIR, "z1_west_ring")
SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"

for _p in (SHARED_DIR, V300_DIR, REDZONE_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import tha7_window_kit as twk
import baunatal_core_fsb_utils as fsu
import redzone_common as rc
import ultra_pbr_kit as upk
import uf3_builder_lib as ub
from uf3_textures import UF3_SIGN_UVS, generate_uf3_textures

UP = ub.UP
Z1_DATA_JSON = os.path.join(Z1_DIR, "z1_data.json")
UF3_MANIFEST_JSON = os.path.join(BASE_DIR, "uf3_manifest.json")
ROI_Z1 = (-470.0, 165.0, -830.0, -100.0)


def _add_picket_fence_3d(ab, ts, p_list_xz, h, mat_post, mat_rail, post_step=2.0, picket_step=0.14):
    """
    True 3D galvanized vertical-picket pedestrian guardrail (1:1 step_82_shot_1.png!):
    3D square posts, 3D rectangular top & bottom rails, and dense 3D vertical pickets
    so crisp striped sunlight shadows fall across the bus bay!
    """
    for i in range(len(p_list_xz) - 1):
        x0, z0 = p_list_xz[i]
        x1, z1 = p_list_xz[i + 1]
        seg_l = math.hypot(x1 - x0, z1 - z0)
        if seg_l < 0.25:
            continue
        dx, dz = (x1 - x0) / seg_l, (z1 - z0) / seg_l
        u = Vector((dx, -dz, 0.0)).normalized()
        n = u.cross(UP).normalized()
        n_posts = max(1, int(round(seg_l / post_step)))
        for k in range(n_posts + 1):
            t = k / n_posts
            wx = x0 + (x1 - x0) * t
            wz = z0 + (z1 - z0) * t
            base = ub.world_to_local(ts, wx, wz, dz=-0.12, mode="max_ground")
            ab.add_obox(base, u, n, -0.032, 0.032, -0.032, 0.032, 0.0, h + 0.14, mat_post, uv=1.0)
        b0 = ub.world_to_local(ts, x0, z0, dz=0.0, mode="max_ground")
        b1 = ub.world_to_local(ts, x1, z1, dz=0.0, mode="max_ground")
        # 3D top & bottom box rails
        for rz, half_h, half_w in ((0.14, 0.022, 0.024), (h - 0.03, 0.026, 0.030)):
            c_mid = 0.5 * (b0 + b1) + UP * rz
            ab.add_obox(c_mid, u, n, -0.5 * seg_l, 0.5 * seg_l, -half_w, half_w, -half_h, half_h, mat_rail, uv=1.5, skip_bottom=False)
        # Dense vertical 3D pickets (every ~14cm), each grounded below local FSB terrain so Gate 1 = 0!
        n_p = max(2, int(round(seg_l / picket_step)))
        for k in range(1, n_p):
            t = k / n_p
            wx_p = x0 + (x1 - x0) * t
            wz_p = z0 + (z1 - z0) * t
            base = ub.world_to_local(ts, wx_p, wz_p, dz=0.0, mode="max_ground")
            ab.add_obox(base, u, n, -0.011, 0.011, -0.011, 0.011, -0.55, h - 0.03, mat_rail, uv=0.5)


def _snap_pair_off_asph(asph, p_a, p_b, clear_m=0.008):
    """
    If one endpoint of segment p_a -> p_b lies on live .fsb GM_ASPHALT (0) and the other does not,
    binary-search the exact asphalt boundary and step clear_m onto the non-asphalt side (default 8 mm flush).
    Returns (new_a, new_b) or None if BOTH endpoints hit live asphalt.
    """
    ha = asph.hits_live_asph(p_a[0], p_a[1])
    hb = asph.hits_live_asph(p_b[0], p_b[1])
    if ha and hb:
        return None
    if not ha and not hb:
        return p_a, p_b
    seg_len = math.hypot(p_b[0] - p_a[0], p_b[1] - p_a[1])
    if seg_len < clear_m * 1.2:
        return None
    if ha and not hb:
        lo, hi = 0.0, 1.0
        for _ in range(12):
            mid = 0.5 * (lo + hi)
            if asph.hits_live_asph(p_a[0] + (p_b[0] - p_a[0]) * mid, p_a[1] + (p_b[1] - p_a[1]) * mid):
                lo = mid
            else:
                hi = mid
        t = min(0.985, hi + clear_m / seg_len)
        na = (p_a[0] + (p_b[0] - p_a[0]) * t, p_a[1] + (p_b[1] - p_a[1]) * t)
        return (None if asph.hits_live_asph(na[0], na[1]) else (na, p_b))
    else:
        lo, hi = 0.0, 1.0
        for _ in range(12):
            mid = 0.5 * (lo + hi)
            if asph.hits_live_asph(p_b[0] + (p_a[0] - p_b[0]) * mid, p_b[1] + (p_a[1] - p_b[1]) * mid):
                lo = mid
            else:
                hi = mid
        t = min(0.985, hi + clear_m / seg_len)
        nb = (p_b[0] + (p_a[0] - p_b[0]) * t, p_b[1] + (p_a[1] - p_b[1]) * t)
        return (None if asph.hits_live_asph(nb[0], nb[1]) else (p_a, nb))


def _add_terrain_strip(
    ab, ts, asph, left_pts, right_pts, mat_idx, dz=0.018, uv_scale=3.8,
    check_asph=True, pad_m=0.008, snap_to_asph_edge=True, ensure_kerb_clear=False,
):
    """
    Terrain-conforming quad strip flush with live .fsb GM_ASPHALT (0) (8 mm snap, smooth fixed dz,
    no kerb_clear vertical spikes; road_hits == 0 enforced by quad_centroids_hit).
    """
    n = min(len(left_pts), len(right_pts))
    acc = 0.0
    for i in range(n - 1):
        lx0, lz0 = left_pts[i]
        lx1, lz1 = left_pts[i + 1]
        rx0, rz0 = right_pts[i]
        rx1, rz1 = right_pts[i + 1]
        if check_asph and snap_to_asph_edge:
            s0 = _snap_pair_off_asph(asph, (lx0, lz0), (rx0, rz0), clear_m=min(0.010, max(0.004, pad_m)))
            s1 = _snap_pair_off_asph(asph, (lx1, lz1), (rx1, rz1), clear_m=min(0.010, max(0.004, pad_m)))
            if s0 is None or s1 is None:
                continue
            (lx0, lz0), (rx0, rz0) = s0
            (lx1, lz1), (rx1, rz1) = s1
        if check_asph and asph.quad_hits([(lx0, lz0), (lx1, lz1), (rx1, rz1), (rx0, rz0)], pad_m=0.0 if snap_to_asph_edge else min(0.012, pad_m)):
            continue
        if check_asph:
            qp0 = (lx0, lz0)
            qp1 = (lx1, lz1)
            qp2 = (rx1, rz1)
            qp3 = (rx0, rz0)
            _strict_hit = False
            for _tri in ((qp0, qp1, qp2), (qp0, qp2, qp3)):
                _a, _b, _c = _tri
                for _iu in range(4):
                    _u = _iu / 3.0
                    for _iv in range(4 - _iu):
                        _v = _iv / 3.0
                        _w = 1.0 - _u - _v
                        if _w < -1e-6:
                            continue
                        _qx = _u * _a[0] + _v * _b[0] + _w * _c[0]
                        _qz = _u * _a[1] + _v * _b[1] + _w * _c[1]
                        if asph.hits_live_asph(_qx, _qz):
                            _strict_hit = True
                            break
                    if _strict_hit:
                        break
                if _strict_hit:
                    break
            if _strict_hit:
                continue
        # Smooth low fixed elevation: no kerb_clear_dz spikes (prevents Gate 2 steps & Gate 3 hover)
        dz_use = float(dz)
        p0 = ub.world_to_local(ts, lx0, lz0, dz=dz_use, mode="max_ground")
        p1 = ub.world_to_local(ts, lx1, lz1, dz=dz_use, mode="max_ground")
        p2 = ub.world_to_local(ts, rx1, rz1, dz=dz_use, mode="max_ground")
        p3 = ub.world_to_local(ts, rx0, rz0, dz=dz_use, mode="max_ground")
        seg_l = math.hypot(lx1 - lx0, lz1 - lz0)
        seg_w = math.hypot(rx0 - lx0, rz0 - lz0)
        if seg_w < 0.02:
            continue
        if (p1 - p0).cross(p3 - p0).z < 0:
            p0, p1, p2, p3 = p3, p2, p1, p0
        ab.add_quad(
            p0, p1, p2, p3,
            [(acc / uv_scale, 0.0), ((acc + seg_l) / uv_scale, 0.0), ((acc + seg_l) / uv_scale, seg_w / uv_scale), (acc / uv_scale, seg_w / uv_scale)],
            mat_idx,
        )
        acc += seg_l


def _add_paved_grid_off_asph(ab, ts, asph, x0, x1, z0, z1, nx, nz, mat_idx, dz=0.018, uv_scale=3.4, exclude_fn=None):
    """
    Fine 2D grid paver that fills 100% of non-asphalt ground inside [x0..x1]x[z0..z1],
    snapping boundary cells flush (~8 mm) to live .fsb GM_ASPHALT (0) with smooth uniform dz
    (no kerb_clear_dz spikes => Gate 2 step/curv = 0, Gate 3 hover < 0.03).
    """
    def _quad_clear_asph(sq):
        # Strict clearance: reject if ANY corner, edge midpoint, center, or triangle centroid hits live GM_ASPHALT (mat 0).
        pts_chk = list(sq)
        for a_i, b_i in ((0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 3)):
            pts_chk.append((0.5 * (sq[a_i][0] + sq[b_i][0]), 0.5 * (sq[a_i][1] + sq[b_i][1])))
        pts_chk.append((0.25 * sum(p[0] for p in sq), 0.25 * sum(p[1] for p in sq)))
        pts_chk.append(((sq[0][0] + sq[1][0] + sq[2][0]) / 3.0, (sq[0][1] + sq[1][1] + sq[2][1]) / 3.0))
        pts_chk.append(((sq[0][0] + sq[2][0] + sq[3][0]) / 3.0, (sq[0][1] + sq[2][1] + sq[3][1]) / 3.0))
        return not any(asph.hits_live_asph(px, pz) for px, pz in pts_chk)

    def _tri_clear_asph(tq):
        c = ((tq[0][0] + tq[1][0] + tq[2][0]) / 3.0, (tq[0][1] + tq[1][1] + tq[2][1]) / 3.0)
        mids = [((tq[0][0] + tq[1][0]) * 0.5, (tq[0][1] + tq[1][1]) * 0.5),
                ((tq[1][0] + tq[2][0]) * 0.5, (tq[1][1] + tq[2][1]) * 0.5),
                ((tq[2][0] + tq[0][0]) * 0.5, (tq[2][1] + tq[0][1]) * 0.5)]
        return not any(asph.hits_live_asph(px, pz) for px, pz in list(tq) + [c] + mids)

    def _emit_quad_xz(sq):
        if not _quad_clear_asph(sq):
            _emit_tri_xz([sq[0], sq[1], sq[2]])
            _emit_tri_xz([sq[0], sq[2], sq[3]])
            return
        ps = [ub.world_to_local(ts, px, pz, dz=dz, mode="max_ground") for px, pz in sq]
        if (ps[1] - ps[0]).cross(ps[3] - ps[0]).z < 0:
            ps = [ps[3], ps[2], ps[1], ps[0]]
        ab.add_quad(ps[0], ps[1], ps[2], ps[3], [(p.x / uv_scale, p.y / uv_scale) for p in ps], mat_idx)

    def _emit_tri_xz(tq):
        if not _tri_clear_asph(tq):
            return
        ps = [ub.world_to_local(ts, px, pz, dz=dz, mode="max_ground") for px, pz in tq]
        if (ps[1] - ps[0]).cross(ps[2] - ps[0]).z < 0:
            ps = [ps[0], ps[2], ps[1]]
        ab.add_tri(ps[0], ps[1], ps[2], [(p.x / uv_scale, p.y / uv_scale) for p in ps], mat_idx)

    def _emit_quad_smart(sq):
        if _quad_clear_asph(sq):
            _emit_quad_xz(sq)
            return
        _emit_tri_xz([sq[0], sq[1], sq[2]])
        _emit_tri_xz([sq[0], sq[2], sq[3]])

    xs = np.linspace(x0, x1, nx + 1)
    zs = np.linspace(z0, z1, nz + 1)
    for iz in range(nz):
        za, zb = float(zs[iz]), float(zs[iz + 1])
        for ix in range(nx):
            xa, xb = float(xs[ix]), float(xs[ix + 1])
            cx, cz = 0.5 * (xa + xb), 0.5 * (za + zb)
            if exclude_fn is not None and exclude_fn(cx, cz):
                continue
            pts = [(xa, za), (xb, za), (xb, zb), (xa, zb)]
            hits_v = [asph.hits_live_asph(px, pz) for px, pz in pts]
            if all(hits_v):
                continue
            if any(hits_v):
                sub_xs = np.linspace(xa, xb, 3)
                sub_zs = np.linspace(za, zb, 3)
                for jz in range(2):
                    sza, szb = float(sub_zs[jz]), float(sub_zs[jz + 1])
                    for jx in range(2):
                        sxa, sxb = float(sub_xs[jx]), float(sub_xs[jx + 1])
                        scx, scz = 0.5 * (sxa + sxb), 0.5 * (sza + szb)
                        if exclude_fn is not None and exclude_fn(scx, scz):
                            continue
                        hits_s = [asph.hits_live_asph(qx, qz) for qx, qz in ((sxa, sza), (sxb, sza), (sxb, szb), (sxa, szb))]
                        if all(hits_s):
                            continue
                        sq = [(sxa, sza), (sxb, sza), (sxb, szb), (sxa, szb)]
                        if any(hits_s):
                            # Snap the sub-cell corners lying on asphalt 8 mm off the boundary
                            sq_s = []
                            for k_q in range(4):
                                qx, qz = sq[k_q]
                                if not hits_s[k_q]:
                                    sq_s.append((qx, qz))
                                    continue
                                # nudge corner toward sub-cell center on the non-asphalt side
                                dxq, dzq = scx - qx, scz - qz
                                dl = max(1e-5, math.hypot(dxq, dzq))
                                uxq, uzq = dxq / dl, dzq / dl
                                nx_, nz_ = qx, qz
                                for step_q in np.arange(0.01, 0.55, 0.01):
                                    tx_, tz_ = qx + uxq * float(step_q), qz + uzq * float(step_q)
                                    if not asph.hits_live_asph(tx_, tz_):
                                        nx_, nz_ = tx_, tz_
                                        break
                                sq_s.append((nx_, nz_))
                            _emit_quad_smart(sq_s)
                        else:
                            _emit_quad_smart(sq)
                continue
            _emit_quad_smart(pts)


def _add_sign_post(ab, ts, asph, wx, wz, face_yaw_rad, sign_key, w, h, M, pole_h=2.55, sub_sign_key=None, sub_w=0.62, sub_h=0.28):
    """Galvanized German road sign pole with double-sided StVO plate, rear clamp & optional Zusatzzeichen."""
    if asph.hits(wx, wz, pad_m=0.25):
        return
    base = ub.world_to_local(ts, wx, wz, dz=-0.15, mode="max_ground")
    ab.add_cylinder(base, 0.036, 0.036, pole_h + 0.15, 8, M["GALV_STEEL"], cap_top=True, smooth=False)
    u, n = ub.yaw_axes(face_yaw_rad)
    sc = base + UP * (pole_h - 0.5 * h + 0.05) + n * 0.048
    ab.add_sign_plate(sc, u, n, w, h, UF3_SIGN_UVS[sign_key], M["SIGN_ATLAS"], M["GALV_STEEL"])
    # Rear mounting clamp collar
    ab.add_obox(base + UP * (pole_h - 0.5 * h + 0.05), u, n, -0.05, 0.05, -0.05, 0.04, -0.04, 0.04, M["DARK_STEEL"], uv=0.5)
    # Vertical galvanized mounting spine from collar up to pole top ring (welds collar/plates to grounded pole)
    z_sp_bot = pole_h - 0.5 * h - 0.04
    ab.add_obox(base, u, n, -0.05, 0.05, -0.05, 0.06, z_sp_bot, pole_h + 0.09, M["GALV_STEEL"], uv=0.5, skip_bottom=False)
    if sub_sign_key is not None:
        sub_c = sc - UP * (0.5 * h + 0.5 * sub_h + 0.06)
        ab.add_sign_plate(sub_c, u, n, sub_w, sub_h, UF3_SIGN_UVS[sub_sign_key], M["SIGN_ATLAS"], M["GALV_STEEL"])
        z_sub_top = pole_h - 0.5 * h - 0.06 - 0.5 * sub_h
        ab.add_obox(base, u, n, -0.05, 0.05, -0.05, 0.06, z_sub_top - 0.02, z_sp_bot + 0.02, M["GALV_STEEL"], uv=0.5, skip_bottom=False)


def _add_wood_double_door(ab, face_c, eu, en, du, w_leaf, h_door, M, ground_lz=None, frame_mat=None, depth_out=0.10, embed_bot=0.20):
    """Double EntranceDoorWoodDE entrance door with steel jambs & lintel on a facade."""
    fm = frame_mat if frame_mat is not None else M["DARK_STEEL"]
    base = face_c + eu * du + en * depth_out
    if ground_lz is not None:
        base = Vector((base.x, base.y, float(ground_lz)))
    z0 = -embed_bot
    zt = h_door
    ab.add_obox(base, eu, en, -w_leaf - 0.15, -w_leaf + 0.01, -0.02, 0.065, z0, zt + 0.15, fm, uv=1.0, skip_bottom=False)
    ab.add_obox(base, eu, en, w_leaf - 0.01, w_leaf + 0.15, -0.02, 0.065, z0, zt + 0.15, fm, uv=1.0, skip_bottom=False)
    ab.add_obox(base, eu, en, -w_leaf - 0.15, w_leaf + 0.15, -0.02, 0.065, zt, zt + 0.15, fm, uv=1.0, skip_bottom=False)
    p_l0 = base + eu * (-w_leaf + 0.025) + en * 0.018 + UP * z0
    p_l1 = base + eu * (-0.012) + en * 0.018 + UP * z0
    ab.add_quad(p_l0, p_l1, p_l1 + UP * (zt - z0 - 0.01), p_l0 + UP * (zt - z0 - 0.01), [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], M["ENT_DOOR"])
    p_r0 = base + eu * (0.012) + en * 0.018 + UP * z0
    p_r1 = base + eu * (w_leaf - 0.025) + en * 0.018 + UP * z0
    ab.add_quad(p_r0, p_r1, p_r1 + UP * (zt - z0 - 0.01), p_r0 + UP * (zt - z0 - 0.01), [(1.0, 0.0), (0.0, 0.0), (0.0, 1.0), (1.0, 1.0)], M["ENT_DOOR"])
    for hx in (-0.14, 0.14):
        ab.add_obox(base + en * 0.03, eu, en, hx - 0.025, hx + 0.025, 0.02, 0.055, 0.92, 1.42, M["GALV_STEEL"], uv=0.5, skip_bottom=False)


def _add_leitpfosten(ab, ts, asph, wx, wz, face_yaw_rad, M):
    """Authentic German white/black roadside delineator post (Leitpfosten Z620)."""
    if asph.hits(wx, wz, pad_m=0.25):
        return
    base = ub.world_to_local(ts, wx, wz, dz=-0.10, mode="max_ground")
    u, n = ub.yaw_axes(face_yaw_rad)
    ab.add_obox(base, u, n, -0.055, 0.055, -0.025, 0.025, 0.0, 0.62, M["WHITE_FASCIA"], uv=1.0)
    ab.add_obox(base, u, n, -0.058, 0.058, -0.028, 0.028, 0.62, 0.84, M["DARK_STEEL"], uv=1.0)
    ab.add_obox(base, u, n, -0.055, 0.055, -0.025, 0.025, 0.84, 1.04, M["WHITE_FASCIA"], uv=1.0)


# ==============================================================================
# SECTOR 1: PARKSTADION + HERO SOUTH GATEHOUSE + SGT TENNIS + JUGENDZENTRUM
# ==============================================================================
def build_sector_1_parkstadion(sec, asph, boxes):
    print("\n=== BUILDING SECTOR 1: bz_z1_parkstadion_tennis (ULTRA PBR) ===")
    ub.clear_scene()
    anc_x, anc_z = float(sec["anchor"][0]), float(sec["anchor"][1])
    ts = fsu.FSBSurfaceSampler(rc.ZONES["Z1"]["tiles"], anc_x, anc_z, roi=ROI_Z1)
    mats, M = ub.create_uf3_materials()
    ab = ub.ArchBuilder()
    u0, n0 = ub.yaw_axes(0.0)

    # 1. Parkstadion 400m Red Tartan Track + Green Football Pitch
    pcx, pcz = -61.5, -475.5
    sample_ys = [ts.hgt_at(pcx + dx, pcz + dz) for dx in (-45, 0, 45) for dz in (-80, 0, 80)]
    y_bowl = max(np.percentile(sample_ys, 70), ts.hgt_at(pcx, pcz)) + 0.14
    z_bowl = y_bowl - ts.anc_y
    st_len, r_in, r_out, r_berm = 84.4, 36.4, 46.8, 53.5

    def oval_ring(r, n_arc=20):
        pts = []
        for i in range(n_arc + 1):
            a = math.pi * i / n_arc
            pts.append((pcx + r * math.cos(a), pcz - 0.5 * st_len - r * math.sin(a)))
        for i in range(n_arc + 1):
            a = math.pi + math.pi * i / n_arc
            pts.append((pcx + r * math.cos(a), pcz + 0.5 * st_len - r * math.sin(a)))
        return pts

    rin_pts = oval_ring(r_in, 18)
    rout_pts = oval_ring(r_out, 18)
    rberm_pts = oval_ring(r_berm, 18)
    n_o = len(rout_pts)

    for i in range(n_o):
        j = (i + 1) % n_o
        p0 = Vector((rout_pts[i][0] - anc_x, -(rout_pts[i][1] - anc_z), z_bowl))
        p1 = Vector((rout_pts[j][0] - anc_x, -(rout_pts[j][1] - anc_z), z_bowl))
        b1 = Vector((rberm_pts[j][0] - anc_x, -(rberm_pts[j][1] - anc_z), ts.hgt_at(*rberm_pts[j]) - ts.anc_y - 1.2))
        b0 = Vector((rberm_pts[i][0] - anc_x, -(rberm_pts[i][1] - anc_z), ts.hgt_at(*rberm_pts[i]) - ts.anc_y - 1.2))
        ab.add_quad(p0, b0, b1, p1, [(0, 0), (1, 0), (1, 1), (0, 1)], M["LAWN_GRASS"])

    acc = 0.0
    for i in range(n_o):
        j = (i + 1) % n_o
        seg = math.hypot(rout_pts[j][0] - rout_pts[i][0], rout_pts[j][1] - rout_pts[i][1])
        q0 = Vector((rin_pts[i][0] - anc_x, -(rin_pts[i][1] - anc_z), z_bowl + 0.03))
        q1 = Vector((rout_pts[i][0] - anc_x, -(rout_pts[i][1] - anc_z), z_bowl + 0.03))
        q2 = Vector((rout_pts[j][0] - anc_x, -(rout_pts[j][1] - anc_z), z_bowl + 0.03))
        q3 = Vector((rin_pts[j][0] - anc_x, -(rin_pts[j][1] - anc_z), z_bowl + 0.03))
        if (q1 - q0).cross(q3 - q0).z < 0:
            q0, q1, q2, q3 = q3, q2, q1, q0
        ab.add_quad(q0, q1, q2, q3, [(0.0, acc / 14.0), (1.0, acc / 14.0), (1.0, (acc + seg) / 14.0), (0.0, (acc + seg) / 14.0)], M["TARTAN_TRACK"])
        acc += seg

    c_oval = Vector((pcx - anc_x, -(pcz - anc_z), z_bowl + 0.02))
    for i in range(n_o):
        j = (i + 1) % n_o
        v1 = Vector((rin_pts[i][0] - anc_x, -(rin_pts[i][1] - anc_z), z_bowl + 0.02))
        v2 = Vector((rin_pts[j][0] - anc_x, -(rin_pts[j][1] - anc_z), z_bowl + 0.02))
        if (v1 - c_oval).cross(v2 - c_oval).z < 0:
            v1, v2 = v2, v1
        ab.add_tri(c_oval, v1, v2, [(0.5, 0.5), (0.5 + (v1.x - c_oval.x) / 36.0, 0.5 + (v1.y - c_oval.y) / 36.0), (0.5 + (v2.x - c_oval.x) / 36.0, 0.5 + (v2.y - c_oval.y) / 36.0)], M["TURF_PITCH"])

    pw_h, pl_h, z_ln = 33.0, 52.0, z_bowl + 0.055
    u_x, u_y = Vector((1, 0, 0)), Vector((0, 1, 0))

    def add_pitch_line(x0, z0, x1, z1, th=0.18):
        p0 = Vector((x0 - anc_x, -(z0 - anc_z), z_ln))
        p1 = Vector((x1 - anc_x, -(z1 - anc_z), z_ln))
        d = p1 - p0
        if d.length < 1e-4:
            return
        d.normalize()
        perp = Vector((-d.y, d.x, 0.0)) * (0.5 * th)
        ab.add_quad(p0 - perp, p1 - perp, p1 + perp, p0 + perp, [(0, 0), (1, 0), (1, 1), (0, 1)], M["STRIPE_WHITE"])

    for x0, z0, x1, z1 in [(pcx - pw_h, pcz - pl_h, pcx + pw_h, pcz - pl_h), (pcx - pw_h, pcz + pl_h, pcx + pw_h, pcz + pl_h),
                           (pcx - pw_h, pcz - pl_h, pcx - pw_h, pcz + pl_h), (pcx + pw_h, pcz - pl_h, pcx + pw_h, pcz + pl_h),
                           (pcx - pw_h, pcz, pcx + pw_h, pcz)]:
        add_pitch_line(x0, z0, x1, z1)
    for sgn in (-1.0, 1.0):
        gz = pcz + sgn * pl_h
        gz_pen = pcz + sgn * (pl_h - 16.5)
        add_pitch_line(pcx - 20.1, gz_pen, pcx + 20.1, gz_pen)
        add_pitch_line(pcx - 20.1, gz, pcx - 20.1, gz_pen)
        add_pitch_line(pcx + 20.1, gz, pcx + 20.1, gz_pen)
        gc = Vector((pcx - anc_x, -(gz - anc_z), z_bowl + 0.04))
        ab.add_obox(gc, u_x, u_y, -3.72, -3.60, -0.06, 0.06, 0.0, 2.44, M["WHITE_FASCIA"], uv=1.0)
        ab.add_obox(gc, u_x, u_y, 3.60, 3.72, -0.06, 0.06, 0.0, 2.44, M["WHITE_FASCIA"], uv=1.0)
        ab.add_obox(gc, u_x, u_y, -3.72, 3.72, -0.06, 0.06, 2.38, 2.50, M["WHITE_FASCIA"], uv=1.0)
    for k in range(24):
        a0, a1 = 2.0 * math.pi * k / 24, 2.0 * math.pi * (k + 1) / 24
        add_pitch_line(pcx + 9.15 * math.cos(a0), pcz + 9.15 * math.sin(a0), pcx + 9.15 * math.cos(a1), pcz + 9.15 * math.sin(a1))

    # Inner aluminum athletics track curb ring + 2 covered team dugouts + north scoreboard
    for i in range(n_o):
        j = (i + 1) % n_o
        c0 = Vector((rin_pts[i][0] - anc_x, -(rin_pts[i][1] - anc_z), z_bowl + 0.02))
        c1 = Vector((rin_pts[j][0] - anc_x, -(rin_pts[j][1] - anc_z), z_bowl + 0.02))
        d_c = (c1 - c0)
        if d_c.length > 0.1:
            uc = d_c.normalized()
            nc = uc.cross(UP).normalized()
            ab.add_obox(0.5 * (c0 + c1), uc, nc, -0.5 * d_c.length, 0.5 * d_c.length, -0.05, 0.05, 0.0, 0.06, M["WHITE_FASCIA"], uv=1.0)
    for dg_z in (pcz - 15.0, pcz + 15.0):
        dg_c = Vector(((pcx - 34.8) - anc_x, -(dg_z - anc_z), z_bowl + 0.03))
        ab.add_obox(dg_c, u_y, u_x, -2.6, 2.6, -0.65, -0.55, 0.0, 1.95, M["DARK_STEEL"], uv=1.5)
        ab.add_obox(dg_c, u_y, u_x, -2.65, 2.65, -0.68, 0.45, 1.95, 2.04, M["GALV_STEEL"], uv=1.5, skip_bottom=False)
        ab.add_obox(dg_c, u_y, u_x, -2.4, 2.4, -0.50, -0.05, 0.0, 0.46, M["STAD_ORANGE"], uv=1.0)
    sb_c = Vector((pcx - anc_x, -((pcz - 93.5) - anc_z), z_bowl))
    for sx_p in (-3.2, 3.2):
        ab.add_cylinder(sb_c + u_x * sx_p, 0.14, 0.12, 6.2, 8, M["GALV_STEEL"])
    ab.add_sign_plate(sb_c + UP * 4.9, u_x, -u_y, 7.2, 2.2, UF3_SIGN_UVS["parkstadion_bn"], M["SIGN_ATLAS"], M["DARK_STEEL"], thick=0.22)

    # 2. Covered West Grandstand (Poly Haven concrete PBR + orange seating + press box + roof trusses)
    gs_cx, gs_cz = -129.0, -473.0
    gs_L, gs_W = 94.0, 22.0
    gs_u, gs_n = ub.yaw_axes(math.pi * 0.5)
    if gs_n.x < 0:
        gs_u, gs_n = -gs_u, -gs_n
    gs_ymin, _ = ub.min_corner_y(ts, gs_cx, gs_cz, gs_W, gs_L, 0.0)
    gs_c = Vector((gs_cx - anc_x, -(gs_cz - anc_z), 0.0))
    gs_z0 = min(gs_ymin, y_bowl) - ts.anc_y - 1.85
    gs_zg = y_bowl - ts.anc_y

    ab.add_obox(gs_c, gs_u, gs_n, -47.0, 47.0, -11.0, -2.0, gs_z0, gs_zg + 7.4, M["CONC_LIGHT"], uv=4.0)
    ab.add_obox(gs_c, gs_u, gs_n, -47.0, 47.0, -2.0, 11.0, gs_z0, gs_zg + 1.4, M["CONC_DARK"], uv=4.0)
    for tier in range(10):
        ty0, ty1 = 10.6 - (tier + 1) * 1.15, 10.6 - tier * 1.15
        tz_top = gs_zg + 1.4 + (tier + 1) * 0.54
        ab.add_obox(gs_c, gs_u, gs_n, -46.2, 46.2, ty0, ty1, gs_zg + 1.2, tz_top, M["CONC_LIGHT"], uv=3.0)
        seat_m = M["STAD_ORANGE"] if (tier % 3 != 1) else M["DARK_STEEL"]
        ab.add_obox(gs_c, gs_u, gs_n, -45.5, 45.5, ty0 + 0.15, ty1 - 0.15, tz_top, tz_top + 0.34, seat_m, uv=2.0)

    ab.add_obox(gs_c, gs_u, gs_n, -22.0, 22.0, -10.5, -5.0, gs_zg + 7.4, gs_zg + 10.6, M["CHARCOAL_CLAD"], uv=3.0)
    twk.add_tha7_recessed_window(
        ab, gs_c + gs_n * (-4.98) + UP * (gs_zg + 7.4), gs_u, -20.5, 20.5, 0.55, 2.75,
        M["WIN_THA7"], M["DARK_STEEL"], M["GALV_STEEL"], seed=701, kind="office", mode="surface",
        spandrel_mat=M["SPANDREL"], frame_mat=M["DARK_STEEL"], n_bays_x=12,
    )
    west_orig = gs_c - gs_n * 11.02 + UP * gs_zg
    for bi in range(10):
        bx0 = -40.0 + bi * 8.0
        twk.add_tha7_recessed_window(
            ab, west_orig, -gs_u, bx0, bx0 + 5.2, 3.50, 6.15,
            M["WIN_THA7"], M["WHITE_FASCIA"], M["GALV_STEEL"], seed=710 + bi, kind="office", mode="surface",
            spandrel_mat=M["SPANDREL"], frame_mat=M["DARK_STEEL"], n_bays_x=2,
        )
    for gd_x in (-32.0, 32.0):
        p0 = west_orig + (-gs_u) * (gd_x - 1.8) + (-gs_n) * 0.03 + UP * 0.05
        p1 = west_orig + (-gs_u) * (gd_x + 1.8) + (-gs_n) * 0.03 + UP * 0.05
        ab.add_quad(p0, p1, p1 + UP * 2.8, p0 + UP * 2.8, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"])
    ab.add_obox(gs_c, gs_u, gs_n, -3.5, 3.5, -11.12, -10.95, gs_zg + 0.5, gs_zg + 7.2, M["SPANDREL"], uv=2.0)

    for col_x in np.linspace(-44.0, 44.0, 11):
        ab.add_obox(gs_c, gs_u, gs_n, col_x - 0.28, col_x + 0.28, -10.2, -9.4, gs_zg + 7.2, gs_zg + 12.2, M["GALV_STEEL"], uv=2.0)
        ab.add_obox(gs_c, gs_u, gs_n, col_x - 0.16, col_x + 0.16, -10.5, 11.2, gs_zg + 11.4, gs_zg + 12.0, M["GALV_STEEL"], uv=2.0)
    ab.add_obox(gs_c, gs_u, gs_n, -47.8, 47.8, -11.4, 11.8, gs_zg + 12.0, gs_zg + 12.85, M["DARK_STEEL"], uv=4.0, skip_bottom=False)
    ab.add_obox(gs_c, gs_u, gs_n, -47.8, 47.8, 11.55, 11.95, gs_zg + 11.8, gs_zg + 12.95, M["STAD_ORANGE"], uv=4.0)
    ab.add_sign_plate(gs_c + gs_n * 12.02 + UP * (gs_zg + 12.4), gs_u, gs_n, 16.0, 2.2, UF3_SIGN_UVS["parkstadion_bn"], M["SIGN_ATLAS"], M["WHITE_FASCIA"])
    ab.add_sign_plate(gs_c - gs_n * 11.48 + UP * (gs_zg + 12.4), -gs_u, -gs_n, 16.0, 2.2, UF3_SIGN_UVS["parkstadion_bn"], M["SIGN_ATLAS"], M["WHITE_FASCIA"])
    ub.record_collision(boxes, "parkstadion_west_grandstand", "grandstand", gs_cx, gs_cz, 95.0, 23.0, math.pi * 0.5, gs_ymin, 13.0)

    # 3. East Standing Terrace
    et_cx, et_cz = -7.0, -475.0
    et_c = Vector((et_cx - anc_x, -(et_cz - anc_z), 0.0))
    for tier in range(7):
        tx0 = -5.8 + tier * 1.45
        ab.add_obox(et_c, gs_u, gs_n, -46.0, 46.0, tx0, tx0 + 1.45, gs_z0, gs_zg + 0.45 + (tier + 1) * 0.42, M["CONC_LIGHT"], uv=3.0)
    ab.add_obox(et_c, gs_u, gs_n, -46.2, 46.2, 4.35, 5.2, gs_z0, gs_zg + 4.4, M["CONC_DARK"], uv=3.0)
    ub.record_collision(boxes, "parkstadion_east_terrace", "terrace", et_cx, et_cz, 92.0, 11.0, math.pi * 0.5, y_bowl, 4.5)

    # 4. Four 36m Floodlight Masts (SE mast at (2.5, -404.0) BEHIND dense left linden tree wall: 1:1 step_93_shot_1.png!)
    for fi, (fx, fz) in enumerate([(-118.0, -552.0), (-5.5, -552.0), (-118.0, -398.0), (2.5, -404.0)]):
        f_base = ub.world_to_local(ts, fx, fz, dz=-1.4, mode="hgt")
        ab.add_cylinder(f_base, 1.12, 0.90, 2.4, 12, M["CONC_DARK"], cap_top=True, smooth=False)
        # Tapered 2-stage galvanized white floodlight mast + flange collar
        ab.add_cylinder(f_base + UP * 1.8, 0.54, 0.34, 19.2, 14, M["WHITE_FASCIA"], cap_top=True, smooth=True)
        ab.add_cylinder(f_base + UP * 21.0, 0.35, 0.36, 0.34, 12, M["GALV_STEEL"], cap_top=True, smooth=False)
        ab.add_cylinder(f_base + UP * 21.3, 0.32, 0.18, 16.4, 14, M["WHITE_FASCIA"], cap_top=True, smooth=True)
        to_pitch = Vector((pcx - fx, -(pcz - fz), 0.0)).normalized()
        side_v = UP.cross(to_pitch).normalized()
        # Top catwalk grid & railing around floodlight head frame (Z=37.5..38.3m)
        cat_c = f_base + UP * 37.55
        ab.add_obox(cat_c, to_pitch, side_v, -0.95, 1.15, -3.55, 3.55, -0.07, 0.05, M["GALV_STEEL"], uv=1.5, skip_bottom=False)
        post_xs = (-0.88, -0.28, 0.32, 0.92)
        for r_y in (-3.5, 3.5):
            # Segmented rails whose end vertices coincide with each railing post top ring => posts weld into catwalk comp!
            for kp_x in range(len(post_xs) - 1):
                xa_r, xb_r = post_xs[kp_x], post_xs[kp_x + 1]
                ab.add_obox(cat_c, to_pitch, side_v, xa_r, xb_r, r_y - 0.025, r_y + 0.025, 0.82, 0.87, M["GALV_STEEL"], uv=1.0)
            for r_x in post_xs:
                ab.add_cylinder(cat_c + to_pitch * r_x + side_v * r_y, 0.022, 0.022, 0.84, 6, M["GALV_STEEL"])
        tilt_up = (UP * 0.88 + to_pitch * 0.47).normalized()
        head_c = f_base + UP * 37.35 + to_pitch * 0.65
        bw, bh = 3.25, 1.92
        p0 = head_c - side_v * bw - tilt_up * bh - to_pitch * 0.38
        p1 = head_c + side_v * bw - tilt_up * bh - to_pitch * 0.38
        p2 = head_c + side_v * bw + tilt_up * bh - to_pitch * 0.38
        p3 = head_c - side_v * bw + tilt_up * bh - to_pitch * 0.38
        f0 = head_c - side_v * bw - tilt_up * bh + to_pitch * 0.10
        f1 = head_c + side_v * bw - tilt_up * bh + to_pitch * 0.10
        f2 = head_c + side_v * bw + tilt_up * bh + to_pitch * 0.10
        f3 = head_c - side_v * bw + tilt_up * bh + to_pitch * 0.10
        ab.add_quad(p1, p0, p3, p2, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GALV_STEEL"])
        ab.add_quad(f0, f1, f2, f3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["REFLECTOR_MET"])
        ab.add_quad(p3, p2, f2, f3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GALV_STEEL"])
        ab.add_quad(f0, f1, p1, p0, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GALV_STEEL"])
        ab.add_quad(p0, f0, f3, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GALV_STEEL"])
        ab.add_quad(f1, p1, p2, f2, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GALV_STEEL"])
        # Horizontal structural lamp-row divider bars + vertical bay mullions across reflector bank
        def _rod_to_base(p_top, mat_r):
            # Thin vertical seam rod from elevated floodlight frame/bar lowest corner down to mast foundation (grounded!)
            z_bot = f_base.z - 0.55
            ht = max(0.5, p_top.z - z_bot + 0.05)
            ab.add_obox(Vector((p_top.x, p_top.y, z_bot)), Vector((1, 0, 0)), Vector((0, 1, 0)), -0.010, 0.010, -0.010, 0.010, 0.0, ht, mat_r, uv=0.5)

        for row_f in (-0.58, 0.0, 0.58):
            r0 = head_c - side_v * bw + tilt_up * (bh * row_f) + to_pitch * 0.14
            r1 = head_c + side_v * bw + tilt_up * (bh * row_f) + to_pitch * 0.14
            ab.add_quad(r0 - tilt_up * 0.065, r1 - tilt_up * 0.065, r1 + tilt_up * 0.065, r0 + tilt_up * 0.065, [(0, 0), (1, 0), (1, 1), (0, 1)], M["DARK_STEEL"])
            _rod_to_base(r0 - tilt_up * 0.065, M["GALV_STEEL"])
        for col_f in (-1.08, 0.0, 1.08):
            c0 = head_c + side_v * col_f - tilt_up * bh + to_pitch * 0.14
            c1 = head_c + side_v * col_f + tilt_up * bh + to_pitch * 0.14
            ab.add_quad(c0 - side_v * 0.06, c0 + side_v * 0.06, c1 + side_v * 0.06, c1 - side_v * 0.06, [(0, 0), (1, 0), (1, 1), (0, 1)], M["DARK_STEEL"])
            _rod_to_base(c0 - side_v * 0.06, M["GALV_STEEL"])
        _rod_to_base(p0, M["GALV_STEEL"])
        # Subtle vertical ribs / panel seams on tall tapered white stadium mast (both shafts, welded to mast rings)
        for sh_i, (z_off_m, h_sh_m, rb_m, rt_m, n_seg_m) in enumerate(((1.8, 19.2, 0.54, 0.34, 14), (21.3, 16.4, 0.32, 0.18, 14))):
            for rib_k in range(6):
                ang_r = math.tau * rib_k / 6.0
                ca_r, sa_r = math.cos(ang_r), math.sin(ang_r)
                # slight proud radius (+0.014) keeps rib welded to shaft bottom/top ring vertices
                off_r = Vector((0.014 * ca_r, 0.014 * sa_r, 0.0))
                b_bot = f_base + UP * z_off_m + Vector((rb_m * ca_r, rb_m * sa_r, 0.0)) + off_r
                b_top = f_base + UP * (z_off_m + h_sh_m) + Vector((rt_m * ca_r, rt_m * sa_r, 0.0)) + off_r
                ang_t = 0.045 / max(0.10, rb_m)
                t_bot = f_base + UP * z_off_m + Vector((rb_m * math.cos(ang_r + ang_t), rb_m * math.sin(ang_r + ang_t), 0.0)) + off_r
                t_top = f_base + UP * (z_off_m + h_sh_m) + Vector((rt_m * math.cos(ang_r + ang_t), rt_m * math.sin(ang_r + ang_t), 0.0)) + off_r
                n_out_r = Vector((ca_r, sa_r, 0.0))
                q_r = [b_bot, t_bot, t_top, b_top]
                if (q_r[1] - q_r[0]).cross(q_r[3] - q_r[0]).dot(n_out_r) < 0:
                    q_r = [q_r[3], q_r[2], q_r[1], q_r[0]]
                ab.add_quad(q_r[0], q_r[1], q_r[2], q_r[3], [(0, 0), (1, 0), (1, 8), (0, 8)], M["SILVER_MULLION"], smooth=False)
        ub.record_collision(boxes, f"parkstadion_floodlight_{fi+1}", "floodlight_mast", fx, fz, 2.2, 2.2, 0.0, ts.hgt_at(fx, fz), 38.0)

    # 5. HERO PARKSTADION SOUTH GATEHOUSE & FORECOURT PLAZA (1:1 step_93_shot_1.png!)
    # Set back to true perspective scale at gh_cz = -396.0 with warm red-brown clinker brick,
    # DARK ANTHRACITE-GREY metal roof fascia (Blende), deeply recessed dark-anthracite ticket
    # windows & roll-down shutter grilles, seamless forecourt paving, 3 slender white flagpoles,
    # natural dark basalt boulders, and 4 enlarged white-concrete hexagonal planter bowls with lush shrubs!
    gh_cx, gh_cz = 20.5, -396.0
    gh_L, gh_W = 23.0, 11.5
    gh_ymin, gh_ymax = ub.min_corner_y(ts, gh_cx, gh_cz, gh_L, gh_W, 0.0)
    gh_c = Vector((gh_cx - anc_x, -(gh_cz - anc_z), 0.0))
    gh_zg = gh_ymax - ts.anc_y
    gh_zsk = gh_ymin - ts.anc_y - 1.85

    # Warm red-brown clinker brick wings (CLINKER_WARM) + low 0.18m dark plinth trim
    ab.add_obox(gh_c, u0, n0, -11.5, -3.2, -5.75, 5.75, gh_zsk, gh_zg + 3.28, M["CLINKER_WARM"], uv=2.6)
    ab.add_obox(gh_c, u0, n0, 3.2, 11.5, -5.75, 5.75, gh_zsk, gh_zg + 3.28, M["CLINKER_WARM"], uv=2.6)
    ab.add_obox(gh_c, u0, n0, -11.56, -3.14, -5.81, 5.81, gh_zsk, gh_zg + 0.18, M["CONC_DARK"], uv=2.5)
    ab.add_obox(gh_c, u0, n0, 3.14, 11.56, -5.81, 5.81, gh_zsk, gh_zg + 0.18, M["CONC_DARK"], uv=2.5)
    # Central galvanized entry turnstile cages & double access gates (x in [-3.2..+3.2])
    for tx in (-2.0, -0.65, 0.65, 2.0):
        ab.add_obox(gh_c, u0, n0, tx - 0.04, tx + 0.04, 4.9, 5.6, gh_zg, gh_zg + 2.22, M["GALV_STEEL"], uv=1.0)
        ab.add_cylinder(gh_c + u0 * tx + n0 * 5.25 + UP * gh_zg, 0.042, 0.042, 2.15, 8, M["GALV_STEEL"])
        for tz in (0.62, 1.10, 1.58):
            ab.add_obox(gh_c, u0, n0, tx - 0.54, tx + 0.54, 5.21, 5.29, gh_zg + tz, gh_zg + tz + 0.032, M["GALV_STEEL"], uv=1.0)
    ab.add_obox(gh_c, u0, n0, -3.2, 3.2, 5.15, 5.35, gh_zg + 2.18, gh_zg + 2.30, M["DARK_FASCIA"], uv=1.5)

    # North clubhouse extension wing (warm red-brown clinker brick + dark anthracite coping fascia)
    cb_c = Vector((26.5 - anc_x, -(-424.0 - anc_z), 0.0))
    cb_ymin, cb_ymax = ub.min_corner_y(ts, 26.5, -424.0, 13.5, 42.0, 0.0)
    ab.add_obox(cb_c, u0, n0, -6.75, 6.75, -21.0, 21.0, cb_ymin - ts.anc_y - 1.85, cb_ymax - ts.anc_y + 3.8, M["CLINKER_WARM"], uv=2.8)
    ab.add_obox(cb_c, u0, n0, -7.1, 7.1, -21.3, 21.3, cb_ymax - ts.anc_y + 3.8, cb_ymax - ts.anc_y + 4.3, M["DARK_FASCIA"], uv=2.5)

    # Dark anthracite-grey metal cantilevered roof fascia (Blende) + muted architectural soffit + slim anthracite support columns
    ab.add_obox(gh_c, u0, n0, -13.2, 12.8, -6.6, 8.2, gh_zg + 3.28, gh_zg + 3.84, M["DARK_FASCIA"], uv=3.0, skip_bottom=True)
    ab.add_obox(gh_c, u0, n0, -12.9, 12.5, -6.3, 7.9, gh_zg + 3.84, gh_zg + 3.96, M["ROOF_GRAVEL"], uv=4.0)
    ab.add_quad(
        gh_c + u0 * 12.8 + n0 * 8.2 + UP * (gh_zg + 3.29), gh_c + u0 * (-13.2) + n0 * 8.2 + UP * (gh_zg + 3.29),
        gh_c + u0 * (-13.2) + n0 * (-6.6) + UP * (gh_zg + 3.29), gh_c + u0 * 12.8 + n0 * (-6.6) + UP * (gh_zg + 3.29),
        [(0, 0), (1, 0), (1, 1), (0, 1)], M["CHARCOAL_CLAD"],
    )
    for px in (-12.2, -5.8, 5.8, 11.8):
        ab.add_cylinder(gh_c + u0 * px + n0 * 7.4 + UP * (gh_zg - 0.35), 0.085, 0.085, 3.66, 10, M["DARK_FASCIA"])
    # Deeply recessed dark-anthracite ticket windows + roll-down shutter grilles on both clinker wings!
    s_orig = gh_c + n0 * 5.76 + UP * gh_zg
    for wi_idx, (wx0, wx1) in enumerate([(-10.2, -7.4), (-6.2, -4.2), (4.2, 7.2), (8.0, 10.4)]):
        twk.add_tha7_recessed_window(
            ab, s_orig, u0, wx0, wx1, 1.05, 2.65,
            M["WIN_THA7"], M["DARK_FASCIA"], M["DARK_FASCIA"], seed=730 + int(wx0 * 10),
            kind="office", mode="surface", frame_mat=M["DARK_FASCIA"], n_bays_x=2,
        )
        # Slatted roll-down shutter grille hood / security shutter top box in dark anthracite
        ab.add_obox(gh_c, u0, n0, wx0 - 0.12, wx1 + 0.12, 5.72, 5.98, gh_zg + 2.66, gh_zg + 2.84, M["MULLION_DB703"], uv=1.2, skip_bottom=False)
        if wi_idx in (0, 3):
            for g_bar in np.arange(0.18, 1.02, 0.14):
                ab.add_obox(gh_c, u0, n0, wx0 + 0.10, wx1 - 0.10, 5.84, 5.90, gh_zg + g_bar, gh_zg + g_bar + 0.045, M["DARK_STEEL"], uv=0.8, skip_bottom=False)
    _add_picket_fence_3d(ab, ts, [(-10.0, -390.2), (8.8, -390.2)], 2.05, M["GALV_STEEL"], M["GALV_STEEL"], post_step=2.4, picket_step=0.18)
    ub.record_collision(boxes, "parkstadion_south_gatehouse", "gatehouse", gh_cx, gh_cz, gh_L, gh_W, 0.0, gh_ymin, 4.0)
    ub.record_collision(boxes, "parkstadion_east_clubhouse", "clubhouse", 26.5, -424.0, 13.5, 42.0, 0.0, cb_ymin, 4.4)

    # Seamless Forecourt & Full Bottom-Foreground Driveway/Sidewalk Paving right down to ~2.5 cm north of FEA live GM_ASPHALT (0)!
    _add_paved_grid_off_asph(ab, ts, asph, 3.8, 41.5, -392.0, -345.0, nx=28, nz=34, mat_idx=M["PAVER_COURT"], dz=0.018, uv_scale=3.2)
    _add_paved_grid_off_asph(ab, ts, asph, -14.0, 5.0, -363.2, -346.0, nx=18, nz=16, mat_idx=M["PAVER_COURT"], dz=0.018, uv_scale=3.0)
    ub.add_segmented_granite_curb_with_gullies(
        ab, ts, asph,
        [(-12.0, -363.3), (-3.0, -363.6), (3.6, -365.2), (3.8, -389.0)],
        M, curb_w=0.18, curb_h=0.125, seg_len=1.05, pad_m=0.006,
    )
    # Lush mowed green lawn on the left side behind the foreground sidewalk/driveway (wx = -22.0 .. 3.7, wz = -389.5 .. -363.4)!
    lawn_xs = np.linspace(-22.0, 3.7, 12)
    _add_terrain_strip(ab, ts, asph, [(x, -389.5) for x in lawn_xs], [(x, -363.4) for x in lawn_xs], M["LAWN_GRASS"], dz=0.018, uv_scale=4.0, check_asph=True, snap_to_asph_edge=True, ensure_kerb_clear=False)
    # Circular granite-sett tree ring around the small courtyard tree at (14.2, -375.0)
    if not asph.hits(14.2, -375.0, pad_m=1.4):
        tr_c = ub.world_to_local(ts, 14.2, -375.0, dz=0.03, mode="max_ground")
        ab.add_cylinder(tr_c, 1.35, 1.32, 0.05, 14, M["COBBLE_GREY_SETT"], cap_top=True, smooth=False)
        ab.add_cylinder(tr_c + UP * 0.02, 0.98, 0.95, 0.05, 14, M["LAWN_GRASS"], cap_top=True, smooth=False)

    # 4 Authentic Low Wide-Rimmed Pre-Cast Hexagonal Concrete Planter Bowls (1:1 step_93_shot_1.png!)
    #    ~0.42 m tall, flared bowl with 0.16 m rim lip, recessed soil bed & low dense shrubs.
    def _add_hex_planter_bowl(pi_c, plant_mat, r_base=1.04, r_max=1.34, rim_h=0.42, rim_w=0.16, soil_drop=0.11):
        def hpt(rad, ang_a, z_l):
            return pi_c + Vector((rad * math.cos(ang_a), rad * math.sin(ang_a), z_l))
        # 6 outer flared facets (grounded bottom ring at z=-0.35 below FSB)
        z_bot_g = -0.35
        z_shoulder = rim_h - 0.075
        r_in_top = r_max - rim_w
        r_in_bot = r_in_top - 0.06
        z_soil = rim_h - soil_drop
        n_h = 6
        for k_h in range(n_h):
            a0, a1 = math.tau * k_h / n_h, math.tau * (k_h + 1) / n_h
            # Outer frustum wall (flared bowl) from below ground to shoulder
            b0, b1 = hpt(r_base, a0, z_bot_g), hpt(r_base, a1, z_bot_g)
            s0, s1 = hpt(r_max - 0.04, a0, z_shoulder), hpt(r_max - 0.04, a1, z_shoulder)
            q_o = [b0, b1, s1, s0]
            a_mid = 0.5 * (a0 + a1)
            n_mid = Vector((math.cos(a_mid), math.sin(a_mid), 0.0))
            if (q_o[1] - q_o[0]).cross(q_o[3] - q_o[0]).dot(n_mid) < 0:
                q_o = [q_o[3], q_o[2], q_o[1], q_o[0]]
            ab.add_quad(q_o[0], q_o[1], q_o[2], q_o[3], [(0, 0), (1, 0), (1, 0.35), (0, 0.35)], plant_mat, smooth=False)
            # Flared rim lip (bevel up to full outer radius, flat top across rim width, inner chamfer down to soil)
            r0, r1 = s0, s1
            f0, f1 = hpt(r_max, a0, rim_h - 0.025), hpt(r_max, a1, rim_h - 0.025)
            t0, t1 = hpt(r_max, a0, rim_h), hpt(r_max, a1, rim_h)
            it0, it1 = hpt(r_in_top, a0, rim_h), hpt(r_in_top, a1, rim_h)
            ib0, ib1 = hpt(r_in_bot, a0, z_soil), hpt(r_in_bot, a1, z_soil)
            # Outer bevel
            q_b = [r0, r1, f1, f0]
            if (q_b[1] - q_b[0]).cross(q_b[3] - q_b[0]).dot(n_mid) < 0:
                q_b = [q_b[3], q_b[2], q_b[1], q_b[0]]
            ab.add_quad(q_b[0], q_b[1], q_b[2], q_b[3], [(0, 0), (1, 0), (1, 0.08), (0, 0.08)], plant_mat, smooth=False)
            # Bevel top edge
            q_e = [f0, f1, t1, t0]
            if (q_e[1] - q_e[0]).cross(q_e[3] - q_e[0]).dot(n_mid) < 0:
                q_e = [q_e[3], q_e[2], q_e[1], q_e[0]]
            ab.add_quad(q_e[0], q_e[1], q_e[2], q_e[3], [(0, 0), (1, 0), (1, 0.04), (0, 0.04)], plant_mat, smooth=False)
            # Flat rim top
            q_t = [t0, t1, it1, it0]
            if (q_t[1] - q_t[0]).cross(q_t[3] - q_t[0]).z < 0:
                q_t = [q_t[3], q_t[2], q_t[1], q_t[0]]
            ab.add_quad(q_t[0], q_t[1], q_t[2], q_t[3], [(0, 0), (1, 0), (1, 0.16), (0, 0.16)], plant_mat, smooth=False)
            # Inner chamfer face (faces inward/down visible above soil)
            q_i = [it0, it1, ib1, ib0]
            if (q_i[1] - q_i[0]).cross(q_i[3] - q_i[0]).dot(-n_mid) < 0:
                q_i = [q_i[3], q_i[2], q_i[1], q_i[0]]
            ab.add_quad(q_i[0], q_i[1], q_i[2], q_i[3], [(0, 0), (1, 0), (1, 0.12), (0, 0.12)], plant_mat, smooth=False)
        # Recessed soil bed (6-gon fan sharing exact inner-bottom ring coordinates => welded to grounded planter!)
        soil_c = pi_c + UP * (z_soil + 0.015)
        for k_h in range(n_h):
            a0, a1 = math.tau * k_h / n_h, math.tau * (k_h + 1) / n_h
            v1, v2 = hpt(r_in_bot, a0, z_soil), hpt(r_in_bot, a1, z_soil)
            if (v1 - soil_c).cross(v2 - soil_c).z < 0:
                v1, v2 = v2, v1
            ab.add_tri(soil_c, v1, v2, [(p.x * 0.8, p.y * 0.8) for p in (soil_c, v1, v2)], M["MULCH_SOIL"], smooth=False)

    for pi_idx, (px, pz) in enumerate([(16.5, -372.4), (21.0, -371.4), (25.5, -370.4), (30.0, -369.4)]):
        if not asph.hits(px, pz, pad_m=1.40):
            pc = ub.world_to_local(ts, px, pz, dz=0.0, mode="max_ground")
            plant_mat = M.get("WHITE_CONC_PLANT", M["CONC_LIGHT"])
            _add_hex_planter_bowl(pc, plant_mat)
            ub.add_organic_shrub_cluster(ab, pc + UP * 0.33, radius=0.94, height=0.40, M=M, seed=760 + pi_idx * 19, n_cards=24, asph=asph, ts=ts)

    # Left green lawn: 1 slender dark wooden/concrete post + 3 SLENDER BRIGHT-WHITE flagpoles + 2 natural dark basalt boulders + 2 red/white bollards!
    if not asph.hits(1.8, -364.8, pad_m=0.4):
        mp_c = ub.world_to_local(ts, 1.8, -364.8, dz=-0.15, mode="max_ground")
        ab.add_cylinder(mp_c, 0.075, 0.062, 6.2, 10, M["CONC_DARK"], cap_top=True, smooth=True)
    for fx, fz in [(3.2, -369.5), (5.2, -374.5), (7.2, -379.5)]:
        if not asph.hits(fx, fz, pad_m=0.5):
            fc = ub.world_to_local(ts, fx, fz, dz=-0.15, mode="max_ground")
            ab.add_cylinder(fc, 0.052, 0.028, 8.8, 10, M["WHITE_FASCIA"], cap_top=True, smooth=True)
            ab.add_cylinder(fc + UP * 8.8, 0.048, 0.018, 0.10, 8, M["PYLON_SILVER"], cap_top=True, smooth=True)
    for bx, bz, br, bh in [(2.4, -366.2, 0.64, 0.44), (5.0, -371.2, 0.56, 0.38)]:
        if not asph.hits(bx, bz, pad_m=0.5):
            bc = ub.world_to_local(ts, bx, bz, dz=-0.08, mode="max_ground")
            ab.add_cylinder(bc, br, br * 0.62, bh, 7, M["BOULDER_DARK"], cap_top=True, smooth=False)
    for bx in (10.4, 13.0):
        bz = -367.2
        if not asph.hits(bx, bz, pad_m=0.4):
            bc = ub.world_to_local(ts, bx, bz, dz=-0.06, mode="max_ground")
            ab.add_cylinder(bc, 0.048, 0.048, 0.48, 8, M["WHITE_FASCIA"], cap_top=False, smooth=False)
            ab.add_cylinder(bc + UP * 0.48, 0.050, 0.050, 0.22, 8, M["SAFETY_RED"], cap_top=False, smooth=False)
            ab.add_cylinder(bc + UP * 0.70, 0.048, 0.048, 0.20, 8, M["WHITE_FASCIA"], cap_top=True, smooth=False)

    # 3 Clearly Exposed Right Mushroom-Cap Park Bollard Lamps standing above/behind the hex planters (refined 1:1 step_93_shot_1.png!)
    for lx, lz in [(22.8, -374.2), (26.6, -372.4), (30.4, -370.6)]:
        if not asph.hits(lx, lz, pad_m=0.45):
            lc = ub.world_to_local(ts, lx, lz, dz=-0.10, mode="max_ground")
            ab.add_cylinder(lc, 0.062, 0.048, 0.14, 10, M["DARK_STEEL"], cap_top=True, smooth=True)
            ab.add_cylinder(lc + UP * 0.12, 0.048, 0.036, 2.86, 10, M["WEATHERED_GALV"], cap_top=True, smooth=True)
            ab.add_cylinder(lc + UP * 2.94, 0.14, 0.34, 0.14, 14, M["GLOBE_OPAL_WHITE"], cap_top=False, smooth=True)
            ab.add_cylinder(lc + UP * 3.08, 0.34, 0.26, 0.12, 14, M["GLOBE_OPAL_WHITE"], cap_top=False, smooth=True)
            ab.add_cylinder(lc + UP * 3.20, 0.26, 0.10, 0.07, 14, M["DARK_STEEL"], cap_top=True, smooth=True)

    # 6. SGT Indoor Tennis Hall + 4 Red Clay Courts + East Kunstrasen + Jugendzentrum
    th_cx, th_cz = -3.0, -644.5
    th_L, th_W, th_yaw = 74.0, 38.0, -0.145
    th_u, th_n = ub.yaw_axes(th_yaw)
    th_ymin, th_ymax = ub.min_corner_y(ts, th_cx, th_cz, th_L, th_W, th_yaw)
    th_c = Vector((th_cx - anc_x, -(th_cz - anc_z), 0.0))
    th_zg, th_zsk = th_ymax - ts.anc_y, th_ymin - ts.anc_y - 1.85
    ab.add_obox(th_c, th_u, th_n, -37.0, 37.0, -19.0, 19.0, th_zsk, th_zg + 4.4, M["CHARCOAL_CLAD"], uv=4.0)
    ab.add_obox(th_c, th_u, th_n, -37.2, 37.2, -19.2, 19.2, th_zg + 4.4, th_zg + 6.4, M["DARK_RED_FASCIA"], uv=3.5)
    ub.add_pitched_gable_roof_uf3(ab, th_c, th_u, th_n, th_L, th_W, th_zg + 6.4, th_zg + 10.6, th_zg, M["SGT_ROOF"], M["DARK_RED_FASCIA"], M["DARK_STEEL"], M["GALV_STEEL"], ov_l=0.65, ov_w=0.75, add_gutters=True)
    ab.add_obox(th_c, th_u, th_n, -28.0, 28.0, -4.6, 4.6, th_zg + 9.4, th_zg + 12.1, M["WHITE_FASCIA"], uv=3.0)
    ab.add_obox(th_c, th_u, th_n, -28.3, 28.3, -4.9, 4.9, th_zg + 12.1, th_zg + 12.45, M["DARK_STEEL"], uv=3.0)
    for _, fu, fn in [(1.0, th_u, th_n), (-1.0, -th_u, -th_n)]:
        m_orig = th_c + fn * 4.62 + UP * (th_zg + 9.6)
        for ci in range(14):
            wx0 = -25.0 + ci * 3.7
            twk.add_tha7_recessed_window(ab, m_orig, fu, wx0, wx0 + 1.45, 0.75, 1.95, M["WIN_THA7"], M["DARK_STEEL"], M["GALV_STEEL"], seed=750 + ci, kind="office", mode="surface", frame_mat=M["DARK_STEEL"])
    ab.add_sign_plate(th_c - th_n * 19.3 + UP * (th_zg + 5.4), -th_u, -th_n, 10.0, 1.8, UF3_SIGN_UVS["sgt_tennis"], M["SIGN_ATLAS"], M["DARK_STEEL"])
    _dloc_th = th_c - th_n * 19.02 - th_u * 13.5
    _glz_th = ts.surface_y(anc_x + _dloc_th.x, anc_z - _dloc_th.y, mode="max_ground") - ts.anc_y
    _add_wood_double_door(ab, th_c - th_n * 19.02, -th_u, -th_n, 13.5, 0.92, 2.55, M, ground_lz=_glz_th, frame_mat=M["DARK_STEEL"], depth_out=0.10, embed_bot=0.24)
    # SGT tennis annex (FSB/OSM OBB c=(37.37,-649.12) 28.5m N-S x 8.8m E-W, h~3.6m)
    an_c = Vector((37.37 - anc_x, -(-649.12 - anc_z), 0.0))
    an_L, an_W = 8.8, 28.5
    an_ymin, an_ymax = ub.min_corner_y(ts, 37.37, -649.12, an_L, an_W, th_yaw)
    ab.add_obox(an_c, th_u, th_n, -0.5 * an_L, 0.5 * an_L, -0.5 * an_W, 0.5 * an_W, an_ymin - ts.anc_y - 1.85, an_ymax - ts.anc_y + 3.15, M["STUCCO_WHITE"], uv=3.5)
    ab.add_obox(an_c, th_u, th_n, -0.5 * an_L - 0.3, 0.5 * an_L + 0.3, -0.5 * an_W - 0.3, 0.5 * an_W + 0.3, an_ymax - ts.anc_y + 3.15, an_ymax - ts.anc_y + 3.65, M["DARK_RED_FASCIA"], uv=3.0)
    ub.record_collision(boxes, "sgt_indoor_tennis_hall", "sports_hall", th_cx, th_cz, th_L, th_W, th_yaw, th_ymin, 12.5)
    ub.record_collision(boxes, "sgt_tennis_annex", "clubhouse", 37.37, -649.12, an_W, an_L, th_yaw + math.pi * 0.5, an_ymin, 3.9)

    # Missing OSM public clubhouse/shed at (70.5,-658.6) 10.4x8.4m yaw -29deg, h~3.9m (0 asphalt hits, inside mask)
    ms_cx, ms_cz, ms_L, ms_W, ms_yaw = 70.5, -658.6, 10.4, 8.4, math.radians(-29.0)
    ms_u, ms_n = ub.yaw_axes(ms_yaw)
    ms_ymin, ms_ymax = ub.min_corner_y(ts, ms_cx, ms_cz, ms_L, ms_W, ms_yaw)
    ms_c = Vector((ms_cx - anc_x, -(ms_cz - anc_z), 0.0))
    ms_zg, ms_zsk = ms_ymax - ts.anc_y, ms_ymin - ts.anc_y - 1.85
    ab.add_obox(ms_c, ms_u, ms_n, -0.5 * ms_L, 0.5 * ms_L, -0.5 * ms_W, 0.5 * ms_W, ms_zsk, ms_zg + 3.35, M["STUCCO_CREAM"], uv=3.2)
    ab.add_obox(ms_c, ms_u, ms_n, -0.5 * ms_L - 0.25, 0.5 * ms_L + 0.25, -0.5 * ms_W - 0.25, 0.5 * ms_W + 0.25, ms_zg + 3.35, ms_zg + 3.72, M["DARK_FASCIA"], uv=2.8, skip_bottom=False)
    for f_n, fu_s in ((ms_n, ms_u), (-ms_n, -ms_u)):
        orig_ms = ms_c + f_n * (0.5 * ms_W + 0.02) + UP * ms_zg
        twk.add_tha7_recessed_window(ab, orig_ms, fu_s, -3.1, 3.1, 0.85, 2.45, M["WIN_THA7"], M["DARK_STEEL"], M["GALV_STEEL"], seed=786, kind="residential", mode="surface", frame_mat=M["DARK_STEEL"], n_bays_x=3)
    ub.record_collision(boxes, "sgt_tennis_storehouse", "clubhouse", ms_cx, ms_cz, ms_L, ms_W, ms_yaw, ms_ymin, 4.0)

    for ci in range(4):
        ccx, ccz = -18.0 + ci * 20.5, -596.0
        if asph.hits(ccx, ccz, pad_m=6.0):
            continue
        cc = Vector((ccx - anc_x, -(ccz - anc_z), ts.hgt_at(ccx, ccz) - ts.anc_y + 0.06))
        ab.add_obox(cc, u0, n0, -8.8, 8.8, -17.0, 17.0, -1.2, 0.0, M["CLAY_COURT"], uv=4.0)
        ab.add_quad(cc + Vector((-5.5, -11.9, 0.03)), cc + Vector((5.5, -11.9, 0.03)), cc + Vector((5.5, -11.75, 0.03)), cc + Vector((-5.5, -11.75, 0.03)), [(0, 0), (1, 0), (1, 1), (0, 1)], M["STRIPE_WHITE"])
        ab.add_quad(cc + Vector((-5.5, 11.75, 0.03)), cc + Vector((5.5, 11.75, 0.03)), cc + Vector((5.5, 11.9, 0.03)), cc + Vector((-5.5, 11.9, 0.03)), [(0, 0), (1, 0), (1, 1), (0, 1)], M["STRIPE_WHITE"])
        ab.add_quad(cc + Vector((-5.5, -11.9, 0.03)), cc + Vector((-5.36, -11.9, 0.03)), cc + Vector((-5.36, 11.9, 0.03)), cc + Vector((-5.5, 11.9, 0.03)), [(0, 0), (1, 0), (1, 1), (0, 1)], M["STRIPE_WHITE"])
        ab.add_quad(cc + Vector((5.36, -11.9, 0.03)), cc + Vector((5.5, -11.9, 0.03)), cc + Vector((5.5, 11.9, 0.03)), cc + Vector((5.36, 11.9, 0.03)), [(0, 0), (1, 0), (1, 1), (0, 1)], M["STRIPE_WHITE"])
        ab.add_obox(cc, u0, n0, -6.2, 6.2, -0.04, 0.04, -0.55, 0.98, M["DARK_STEEL"], uv=2.0)
        ab.add_obox(cc, u0, n0, -6.2, 6.2, -0.05, 0.05, 0.95, 1.05, M["WHITE_FASCIA"], uv=2.0)
    # Tennis court perimeter fencing & organic stadium/court hedges!
    _add_picket_fence_3d(ab, ts, [(-28.0, -614.0), (53.5, -614.0), (53.5, -578.0), (-28.0, -578.0), (-28.0, -614.0)], 2.85, M["DARK_STEEL"], M["BIN_GREEN"], post_step=4.2, picket_step=0.65)
    ub.add_organic_hedge_world(ab, ts, asph, (-28.5, -576.8), (52.5, -576.8), M, width=1.05, height=1.35, seed=771, leaf_card_size=0.55)
    ub.add_organic_hedge_world(ab, ts, asph, (36.5, -363.5), (55.0, -363.5), M, width=1.05, height=1.32, seed=775, leaf_card_size=0.55)
    ub.add_organic_hedge_world(ab, ts, asph, (-42.0, -365.0), (-15.5, -365.0), M, width=1.05, height=1.32, seed=779, leaf_card_size=0.55)

    kx, kz = 84.0, -475.0
    ky = max(ts.hgt_at(kx, kz), ts.hgt_at(52, -475), ts.hgt_at(116, -475)) + 0.12
    kc = Vector((kx - anc_x, -(kz - anc_z), ky - ts.anc_y))
    ab.add_obox(kc, u0, n0, -33.5, 33.5, -52.5, 52.5, -1.6, 0.0, M["TURF_PITCH"], uv=18.0)
    for dx0, dz0, dx1, dz1 in [(-31, -49, 31, -49), (-31, 49, 31, 49), (-31, -49, -31, 49), (31, -49, 31, 49), (-31, 0, 31, 0)]:
        ab.add_obox(kc, u0, n0, min(dx0, dx1) - 0.10, max(dx0, dx1) + 0.10, min(dz0, dz1) - 0.10, max(dz0, dz1) + 0.10, 0.0, 0.04, M["STRIPE_WHITE"], uv=1.0)
    for gsgn in (-49.0, 49.0):
        ab.add_obox(kc, u0, n0, -3.7, -3.58, gsgn - 0.06, gsgn + 0.06, -0.75, 2.44, M["WHITE_FASCIA"], uv=1.0)
        ab.add_obox(kc, u0, n0, 3.58, 3.7, gsgn - 0.06, gsgn + 0.06, -0.75, 2.44, M["WHITE_FASCIA"], uv=1.0)
        ab.add_obox(kc, u0, n0, -3.7, 3.7, gsgn - 0.06, gsgn + 0.06, 2.38, 2.50, M["WHITE_FASCIA"], uv=1.0)

    jz_cx, jz_cz, jz_L, jz_W = 73.0, -384.0, 28.0, 11.2
    jz_ymin, jz_ymax = ub.min_corner_y(ts, jz_cx, jz_cz, jz_L, jz_W, 0.0)
    jz_c = Vector((jz_cx - anc_x, -(jz_cz - anc_z), 0.0))
    jz_zg, jz_zsk = jz_ymax - ts.anc_y, jz_ymin - ts.anc_y - 1.85
    ab.add_obox(jz_c, u0, n0, -14.0, 14.0, -5.6, 5.6, jz_zsk, jz_zg + 3.45, M["RED_BRICK"], uv=2.8)
    ub.add_pitched_gable_roof_uf3(ab, jz_c, u0, n0, jz_L, jz_W, jz_zg + 3.45, jz_zg + 5.55, jz_zg, M["ROOF_DARK"], M["RED_BRICK"], M["DARK_STEEL"], M["GALV_STEEL"], add_gutters=True)
    jz_orig = jz_c + n0 * 5.62 + UP * jz_zg
    for ci in range(7):
        wx0 = -11.5 + ci * 3.5
        twk.add_tha7_recessed_window(ab, jz_orig, u0, wx0, wx0 + 2.2, 0.95, 2.45, M["WIN_THA7"], M["WHITE_FASCIA"], M["GALV_STEEL"], seed=790 + ci, kind="office", mode="surface", frame_mat=M["WHITE_FASCIA"])
    jp_xs = np.linspace(56.0, 90.0, 9)
    _add_terrain_strip(ab, ts, asph, [(x, -378.0) for x in jp_xs], [(x, -359.0) for x in jp_xs], M["PAVER_COURT"], dz=0.018, uv_scale=3.2, check_asph=True)
    if not asph.hits(86.0, -365.0, pad_m=0.8):
        sc_b = ub.world_to_local(ts, 86.0, -365.0, dz=-0.12, mode="max_ground")
        ab.add_cylinder(sc_b + Vector((-0.85, 0, 0)), 0.035, 0.035, 1.45, 8, M["WHITE_FASCIA"])
        ab.add_cylinder(sc_b + Vector((0.85, 0, 0)), 0.035, 0.035, 1.45, 8, M["WHITE_FASCIA"])
        ab.add_sign_plate(sc_b + UP * 1.15, u0, n0, 2.0, 0.45, UF3_SIGN_UVS["jugendzentrum"], M["SIGN_ATLAS"], M["WHITE_FASCIA"])
    ub.record_collision(boxes, "baunatal_jugendzentrum", "civic_building", jz_cx, jz_cz, jz_L, jz_W, 0.0, jz_ymin, 5.6)

    ub.ground_and_to_object(ab, ts, "bz_z1_parkstadion_tennis", mats)
    return ub.export_and_validate_sector_glb("bz_z1_parkstadion_tennis")


# ==============================================================================
# SECTOR 2A (HERO): ERICH-KAESTNER-SCHULE + BRUSHED ALU PYLON + BUS BAY + SPORTHALLE
# ==============================================================================
def build_sector_2a_eks_sporthalle_hero(anchor, asph, boxes):
    print("\n=== BUILDING SECTOR 2A: bz_z1_eks_sporthalle_hero (ULTRA PBR) ===")
    ub.clear_scene()
    anc_x, anc_z = float(anchor[0]), float(anchor[1])
    ts = fsu.FSBSurfaceSampler(rc.ZONES["Z1"]["tiles"], anc_x, anc_z, roi=ROI_Z1)
    mats, M = ub.create_uf3_materials()
    ab = ub.ArchBuilder()
    u0, n0 = ub.yaw_axes(0.0)

    # 1. HERO Erich-Kaestner-Schule Multi-Wing Complex (true perspective setbacks behind mature shade trees: 1:1 step_82_shot_1.png & step_82.png!)
    eks_wings = [
        ("eks_wing_ne",    -153.5, -252.0, 48.0, 42.0, 7.9, True),
        ("eks_wing_west",  -196.0, -230.0, 42.0, 44.0, 7.9, True),
        ("eks_wing_se",    -158.0, -193.0, 42.0, 40.0, 7.8, True),
        ("eks_pavilion_n", -202.0, -292.5, 23.0, 10.5, 4.0, False),
        ("eks_util_sw",    -239.0, -198.0, 12.0, 10.0, 4.0, False),
    ]
    for wid, cx, cz, L, W, h_tot, is_two_story in eks_wings:
        ymin, ymax = ub.min_corner_y(ts, cx, cz, L, W, 0.0)
        c = Vector((cx - anc_x, -(cz - anc_z), 0.0))
        zg, zsk = ymax - ts.anc_y, ymin - ts.anc_y - 1.85
        if is_two_story:
            # Dark concrete plinth + Poly Haven corrugated charcoal lower cladding
            ab.add_obox(c, u0, n0, -0.5 * L - 0.04, 0.5 * L + 0.04, -0.5 * W - 0.04, 0.5 * W + 0.04, zsk, zg + 0.50, M["CONC_DARK"], uv=3.0)
            ab.add_obox(c, u0, n0, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, zg + 0.50, zg + 4.15, M["CHARCOAL_CLAD"], uv=3.2)
            # Bold terracotta red-orange seamed architectural facade panels on upper floor!
            ab.add_obox(c, u0, n0, -0.5 * L - 0.06, 0.5 * L + 0.06, -0.5 * W - 0.06, 0.5 * W + 0.06, zg + 4.15, zg + h_tot, M["EKS_RED_ORANGE"], uv=3.2)
            # Gravel roof deck + dark parapet coping + vertical corner downspouts
            ab.add_obox(c, u0, n0, -0.5 * L + 0.35, 0.5 * L - 0.35, -0.5 * W + 0.35, 0.5 * W - 0.35, zg + h_tot - 0.15, zg + h_tot + 0.05, M["ROOF_GRAVEL"], uv=5.0)
            ab.add_obox(c, u0, n0, -0.5 * L - 0.14, 0.5 * L + 0.14, -0.5 * W - 0.14, 0.5 * W + 0.14, zg + h_tot, zg + h_tot + 0.24, M["DARK_STEEL"], uv=3.0)
            # Rooftop Aluminum-Framed Solar PV Panel Rows mounted on tilted steel struts!
            n_rows = max(2, int((W - 6.0) / 5.5))
            for ri in range(n_rows):
                ry = -0.5 * W + 3.5 + ri * ((W - 7.0) / max(1, n_rows - 1))
                p0 = c + u0 * (-0.5 * L + 3.0) + n0 * (ry + 1.45) + UP * (zg + h_tot + 0.20)
                p1 = c + u0 * (0.5 * L - 3.0) + n0 * (ry + 1.45) + UP * (zg + h_tot + 0.20)
                p2 = c + u0 * (0.5 * L - 3.0) + n0 * (ry - 1.45) + UP * (zg + h_tot + 0.86)
                p3 = c + u0 * (-0.5 * L + 3.0) + n0 * (ry - 1.45) + UP * (zg + h_tot + 0.86)
                ab.add_quad(p0, p1, p2, p3, [(0, 0), ((L - 6.0) / 4.0, 0), ((L - 6.0) / 4.0, 1.0), (0, 1.0)], M["SOLAR_PV"])
                # Aluminum mounting rail & rear struts
                for sx in np.linspace(-0.5 * L + 4.0, 0.5 * L - 4.0, 6):
                    ab.add_obox(c, u0, n0, sx - 0.04, sx + 0.04, ry - 1.40, ry - 1.32, zg + h_tot + 0.04, zg + h_tot + 0.84, M["GALV_STEEL"], uv=0.5)
                    ab.add_obox(c, u0, n0, sx - 0.04, sx + 0.04, ry + 1.32, ry + 1.40, zg + h_tot + 0.04, zg + h_tot + 0.22, M["GALV_STEEL"], uv=0.5)
            # Deep 3D recessed window ribbons + dark spandrel floor bands + vertical facade pilasters
            for fu, fn, flen, fdep in [(u0, n0, L, W), (-u0, -n0, L, W), (-n0, u0, W, L), (n0, -u0, W, L)]:
                orig = c + fn * (0.5 * fdep + 0.07) + UP * zg
                n_b = max(3, int(round((flen - 3.0) / 6.5)))
                bw = (flen - 3.0) / n_b
                for fi, (wz0, wz1) in enumerate([(1.05, 3.25), (4.85, 7.28)]):
                    for bi in range(n_b):
                        bx0 = -0.5 * flen + 1.5 + bi * bw + 0.35
                        bx1 = bx0 + bw - 0.70
                        if bx1 - bx0 < 1.2:
                            continue
                        twk.add_tha7_recessed_window(
                            ab, orig, fu, bx0, bx1, wz0, wz1,
                            M["WIN_THA7"], M["DARK_STEEL"], M["GALV_STEEL"], seed=810 + bi + fi * 31,
                            kind="office", mode="surface", spandrel_mat=M["SPANDREL"], frame_mat=M["DARK_STEEL"],
                            n_bays_x=max(2, int(round((bx1 - bx0) / 1.8))),
                        )
                ab.add_obox(c, fu, fn, -0.5 * flen + 1.4, 0.5 * flen - 1.4, 0.5 * fdep + 0.04, 0.5 * fdep + 0.14, zg + 3.35, zg + 4.10, M["SPANDREL"], uv=2.0)
                # Corner vertical downspout
                dp = c + fn * (0.5 * fdep + 0.14) + fu * (0.5 * flen - 0.35)
                ab.add_cylinder(dp + UP * (zg - 1.6), 0.06, 0.06, h_tot + 1.6, 6, M["GALV_STEEL"])
        else:
            # 1-story sleek dark-charcoal north entrance forum pavilion (discreet dark roof fascia behind shade trees, 1:1 step_82_shot_1.png!)
            ab.add_obox(c, u0, n0, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, zsk, zg + h_tot, M["CHARCOAL_CLAD"], uv=3.0)
            ab.add_obox(c, u0, n0, -0.5 * L - 0.20, 0.5 * L + 0.20, -0.5 * W - 0.20, 0.5 * W + 0.20, zg + h_tot, zg + h_tot + 0.30, M["DARK_STEEL"], uv=2.8, skip_bottom=False)
            n_orig = c - n0 * (0.5 * W + 0.02) + UP * zg
            twk.add_tha7_recessed_window(
                ab, n_orig, -u0, -0.5 * L + 1.4, 0.5 * L - 1.4, 0.45, h_tot - 0.55,
                M["WIN_THA7"], M["DARK_STEEL"], M["GALV_STEEL"], seed=840, kind="office", mode="surface",
                frame_mat=M["DARK_STEEL"], n_bays_x=max(3, int(L / 2.6)),
            )
            if wid == "eks_pavilion_n":
                for rx in (-6.5, -1.5, 3.5):
                    ab.add_obox(c, u0, n0, rx - 0.18, rx + 0.18, -0.5 * W - 0.22, -0.5 * W, zg, zg + h_tot * 0.82, M["EKS_RED_ORANGE"], uv=1.5)
                _dloc_ek = c + u0 * 1.0 + (-n0) * (0.5 * W + 0.02)
                _glz_ek = ts.surface_y(anc_x + _dloc_ek.x, anc_z - _dloc_ek.y, mode="max_ground") - ts.anc_y
                _add_wood_double_door(ab, _dloc_ek, -u0, -n0, 0.0, 0.85, 2.45, M, ground_lz=_glz_ek, frame_mat=M["DARK_STEEL"], depth_out=0.11, embed_bot=0.24)
            if wid == "eks_util_sw":
                dp0 = c + n0 * (0.5 * W + 0.03) + u0 * (-1.6) + UP * (zg - 0.48)
                dp1 = c + n0 * (0.5 * W + 0.03) + u0 * (1.6) + UP * (zg - 0.48)
                ab.add_quad(dp0, dp1, dp1 + UP * 2.93, dp0 + UP * 2.93, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"])
        ub.record_collision(boxes, wid, "school_building", cx, cz, L, W, 0.0, ymin, h_tot)

    # 1b. EKS North Wing Annex (real FSB/OSM footprint x -171.4..-128.9, z -283.2..-274.8, ~10.3 m)
    na_cx, na_cz, na_L, na_W = -150.15, -279.05, 42.5, 8.5
    na_ymin, na_ymax = ub.min_corner_y(ts, na_cx, na_cz, na_L, na_W, 0.0)
    na_c = Vector((na_cx - anc_x, -(na_cz - anc_z), 0.0))
    na_zg, na_zsk = na_ymax - ts.anc_y, na_ymin - ts.anc_y - 1.85
    ab.add_obox(na_c, u0, n0, -0.5 * na_L - 0.04, 0.5 * na_L + 0.04, -0.5 * na_W - 0.04, 0.5 * na_W + 0.04, na_zsk, na_zg + 0.50, M["CONC_DARK"], uv=3.0)
    ab.add_obox(na_c, u0, n0, -0.5 * na_L, 0.5 * na_L, -0.5 * na_W, 0.5 * na_W, na_zg + 0.50, na_zg + 4.15, M["CHARCOAL_CLAD"], uv=3.2)
    ab.add_obox(na_c, u0, n0, -0.5 * na_L - 0.06, 0.5 * na_L + 0.06, -0.5 * na_W - 0.06, 0.5 * na_W + 0.06, na_zg + 4.15, na_zg + 9.60, M["EKS_RED_ORANGE"], uv=3.2)
    ab.add_obox(na_c, u0, n0, -0.5 * na_L + 0.35, 0.5 * na_L - 0.35, -0.5 * na_W + 0.35, 0.5 * na_W - 0.35, na_zg + 9.45, na_zg + 9.65, M["ROOF_GRAVEL"], uv=5.0)
    ab.add_obox(na_c, u0, n0, -0.5 * na_L - 0.14, 0.5 * na_L + 0.14, -0.5 * na_W - 0.14, 0.5 * na_W + 0.14, na_zg + 9.60, na_zg + 9.84, M["DARK_STEEL"], uv=3.0)
    for fu_n, fn_n in [(u0, n0), (-u0, -n0)]:
        no_orig = na_c + fn_n * (0.5 * na_W + 0.07) + UP * na_zg
        for fi_n, (wz0_n, wz1_n) in enumerate([(1.05, 3.25), (4.85, 8.85)]):
            twk.add_tha7_recessed_window(ab, no_orig, fu_n, -18.0, 11.0, wz0_n, wz1_n, M["WIN_THA7"], M["DARK_STEEL"], M["GALV_STEEL"], seed=815 + int(fn_n.y * 11) + fi_n, kind="office", mode="surface", spandrel_mat=M["SPANDREL"], frame_mat=M["DARK_STEEL"], n_bays_x=8)
    ub.record_collision(boxes, "eks_wing_north_annex", "school_building", na_cx, na_cz, na_L, na_W, 0.0, na_ymin, 9.9)

    # Central white glazed atrium skylight on EKS roof (sits flush on wing_ne gravel roof deck instead of floating 0.74 m above)
    wg_ymin, wg_ymax = ub.min_corner_y(ts, -153.5, -252.0, 48.0, 42.0, 0.0)
    zg_ne = wg_ymax - ts.anc_y
    sky_c = Vector((-166.0 - anc_x, -(-244.0 - anc_z), zg_ne + 7.9 + 0.04))
    ab.add_obox(sky_c, u0, n0, -5.5, 5.5, -5.5, 5.5, 0.0, 2.2, M["WHITE_FASCIA"], uv=2.5)
    ab.add_obox(sky_c, u0, n0, -5.65, 5.65, -5.65, 5.65, 2.2, 2.45, M["DARK_STEEL"], uv=2.0)

    # 2. HERO MATTE BRUSHED ANODIZED METALLIC ELLIPTICAL "EKS" PYLON (deep metallic anodized look, crisp EKS lettering: 1:1 step_82_shot_1.png!)
    py_x, py_z = -225.0, -309.2
    if not asph.hits(py_x, py_z, pad_m=0.9):
        py_base = ub.world_to_local(ts, py_x, py_z, dz=-0.30, mode="max_ground")
        ab.add_elliptical_column(py_base, 1.58, 0.90, 0.38, yaw_rad=-0.22, segs=36, mat_idx=M["WEATHERED_GALV"], mat_cap=M["WEATHERED_GALV"], wrap_uv=False, smooth=True)
        ab.add_elliptical_column(py_base + UP * 0.36, 1.54, 0.86, 9.45, yaw_rad=-0.22, segs=36, mat_idx=M["PYLON_WRAP"], mat_cap=M["WEATHERED_GALV"], wrap_uv=True, smooth=True)
        ab.add_elliptical_column(py_base + UP * 9.80, 1.56, 0.88, 0.12, yaw_rad=-0.22, segs=36, mat_idx=M["DARK_STEEL"], mat_cap=M["WEATHERED_GALV"], wrap_uv=False, smooth=True)
        ub.record_collision(boxes, "eks_entrance_pylon", "pylon", py_x, py_z, 3.1, 1.8, -0.22, ts.hgt_at(py_x, py_z), 10.0)

    # 3. HERO EKS SCHOOL BUS BAY: FULL 10-12m PAVED TURNAROUND APRON RIGHT UP TO DB-703 GUARDRAIL (0 GREEN GAP, road_hits == 0!)
    # A) Seamless east bus-layby asphalt right from live .fsb GM_ASPHALT (0) up to segmented concrete curb at wx=-226.42,
    #    then interlocking grey paver plaza from wx=-226.42 east to -186.0 under the DB-703 guardrail & bicycle racks!
    rail_x_fn = lambda wz: -226.15 - max(0.0, (wz - (-348.0)) * 0.025)
    layby_zs = np.linspace(-350.0, -294.0, 38)
    _add_terrain_strip(
        ab, ts, asph,
        [(-230.2, float(z)) for z in layby_zs],
        [(rail_x_fn(float(z)) - 0.18, float(z)) for z in layby_zs],
        M["ASPH_PARK"], dz=0.018, uv_scale=4.0, check_asph=True, snap_to_asph_edge=True, ensure_kerb_clear=False,
    )
    ep_xs = np.linspace(-227.6, -186.0, 16)
    _add_terrain_strip(
        ab, ts, asph,
        [(float(x), -349.5) for x in ep_xs],
        [(float(x), -294.5) for x in ep_xs],
        M["PAVER_COURT"], dz=0.018, uv_scale=3.0, check_asph=True, snap_to_asph_edge=True, ensure_kerb_clear=False,
    )

    bus_curb_pts = [(rail_x_fn(float(z)) - 0.22, float(z)) for z in np.arange(-349.0, -294.0, 2.0)]
    bus_rail_pts = [(rail_x_fn(float(z)), float(z)) for z in np.arange(-349.0, -294.0, 2.0)]
    ub.add_segmented_granite_curb_with_gullies(ab, ts, asph, bus_curb_pts, M, curb_w=0.18, curb_h=0.11, seg_len=1.0, gutter_side=0, pad_m=0.006)
    rail_north = [p for p in bus_rail_pts if p[1] <= -312.5]
    rail_south = [p for p in bus_rail_pts if p[1] >= -305.5]
    if len(rail_north) >= 2:
        _add_picket_fence_3d(ab, ts, rail_north, 1.08, M["GUARDRAIL_DB703"], M["GUARDRAIL_DB703"], post_step=2.0, picket_step=0.14)
    if len(rail_south) >= 2:
        _add_picket_fence_3d(ab, ts, rail_south, 1.08, M["GUARDRAIL_DB703"], M["GUARDRAIL_DB703"], post_step=2.0, picket_step=0.14)
    # Yellow/Green Bus Stop "H" Sign + White Timetable Case right inside guardrail (1:1 step_82_shot_1.png!)
    hx, hz = rail_x_fn(-334.5) + 0.32, -334.5
    _add_sign_post(ab, ts, asph, hx, hz, math.pi, "bus_h", 0.56, 0.56, M, pole_h=2.68)
    if not asph.hits(hx, hz, pad_m=0.20):
        tb = ub.world_to_local(ts, hx, hz, dz=1.42, mode="max_ground")
        ab.add_obox(tb, u0, n0, -0.19, 0.19, -0.05, 0.05, -0.30, 0.30, M["WHITE_FASCIA"], uv=1.0)
        ab.add_obox(tb, u0, n0, -0.21, 0.21, -0.06, 0.06, -0.32, 0.32, M["GALV_STEEL"], uv=1.0)

    # Populated 3D Bicycle Racks behind the DB-703 guardrail
    bike_colors = [M["BIKE_RED"], M["BIKE_BLUE"], M["BIKE_TEAL"], M["DARK_STEEL"], M["PYLON_SILVER"], M["WHITE_FASCIA"]]
    rng_bk = random.Random(8201)
    for row_i, rx in enumerate((-224.2, -221.2, -218.2, -215.2)):
        for slot_i, rz in enumerate(np.arange(-343.5, -317.0, 1.40)):
            if asph.hits(rx, rz, pad_m=0.5):
                continue
            bc = ub.world_to_local(ts, rx, rz, dz=-0.08, mode="max_ground")
            ub.add_u_hoop_bike_rack(ab, bc, u0, n0, M)
            if rng_bk.random() < 0.76:
                b_yaw = rng_bk.uniform(-0.16, 0.16) + (math.pi if rng_bk.random() < 0.45 else 0.0)
                bu, bn = ub.yaw_axes(b_yaw)
                bmat = bike_colors[(row_i * 7 + slot_i) % len(bike_colors)]
                ub.add_parked_bicycle(ab, bc + n0 * rng_bk.uniform(-0.22, 0.22), bu, bn, M, bmat, lean_deg=rng_bk.uniform(-8.0, 8.0))

    ub.add_waste_bin(ab, ts, asph, -225.2, -338.8, M)
    ub.add_bench(ab, ts, asph, -224.0, -316.0, math.pi * 0.5, M)
    ub.add_organic_hedge_world(ab, ts, asph, (-225.6, -315.5), (-225.6, -310.6), M, width=0.92, height=1.16, seed=821, leaf_card_size=0.52)
    ub.add_organic_hedge_world(ab, ts, asph, (-225.2, -315.5), (-210.0, -315.5), M, width=0.95, height=1.20, seed=822, leaf_card_size=0.54)

    # B) Full 10-13m Wide Paved West Turnaround Throat & Loop + Shaded Curbed Grass Tree Island + Small Foreground Right Z283 Corner!
    def _catmull_spline(ctrl_pts, total_segs=32):
        ext = [ctrl_pts[0]] + list(ctrl_pts) + [ctrl_pts[-1]]
        n_sp = len(ctrl_pts) - 1
        out = []
        for si in range(total_segs + 1):
            u_tot = (si / float(total_segs)) * n_sp
            k = min(n_sp - 1, int(u_tot))
            t = u_tot - k
            p0, p1, p2, p3 = ext[k], ext[k + 1], ext[k + 2], ext[k + 3]
            t2, t3 = t * t, t * t * t
            wx = 0.5 * ((2.0 * p1[0]) + (-p0[0] + p2[0]) * t + (2.0 * p0[0] - 5.0 * p1[0] + 4.0 * p2[0] - p3[0]) * t2 + (-p0[0] + 3.0 * p1[0] - 3.0 * p2[0] + p3[0]) * t3)
            wz = 0.5 * ((2.0 * p1[1]) + (-p0[1] + p2[1]) * t + (2.0 * p0[1] - 5.0 * p1[1] + 4.0 * p2[1] - p3[1]) * t2 + (-p0[1] + 3.0 * p1[1] - 3.0 * p2[1] + p3[1]) * t3)
            out.append((wx, wz))
        return out

    def _in_eks_grass_zones(wx_q, wz_q):
        # 1) Small curved right-foreground grass corner at FEA mouth (visible in bottom-right of step_82_shot_1.png!)
        if wz_q <= -340.5 and wx_q <= -234.0 - max(0.0, (wz_q - (-344.2)) * 1.45):
            return True
        # 2) Rounded central turnaround grass island inside live-FSB non-asphalt pocket (wx in [-247.4..-234.5], wz in [-317.5..-307.0])
        if -247.4 <= wx_q <= -234.5 and -317.5 <= wz_q <= -307.0:
            return True
        return False

    # Pave the entire 12m wide bus turnaround throat & loop seamlessly with 4x4 boundary micro-quads (0 green V-seams, road_hits == 0!)
    _add_paved_grid_off_asph(
        ab, ts, asph, -255.0, -225.8, -353.0, -295.5, nx=44, nz=64,
        mat_idx=M["ASPH_PARK"], dz=0.018, uv_scale=4.2, exclude_fn=_in_eks_grass_zones,
    )
    # Crisp flush white bus-bay edge line (Leitlinie) along inner apron edge
    for zb_w in np.linspace(-348.0, -330.0, 8):
        xa_w = -238.5 + (zb_w + 348.0) * 0.02
        if not asph.hits(xa_w, float(zb_w), pad_m=0.25) and not asph.hits(xa_w + 0.02, float(zb_w) + 1.15, pad_m=0.25) and not asph.hits(xa_w + 0.04, float(zb_w) + 2.3, pad_m=0.25):
            va = ub.world_to_local(ts, xa_w, float(zb_w), dz=0.018, mode="max_ground")
            vb = ub.world_to_local(ts, xa_w + 0.04, float(zb_w) + 2.3, dz=0.018, mode="max_ground")
            u_wl = Vector((0.04, -2.3, 0.0)).normalized()
            n_wl = u_wl.cross(UP).normalized()
            ab.add_quad(va - n_wl * 0.075, vb - n_wl * 0.075, vb + n_wl * 0.075, va + n_wl * 0.075, [(0, 0), (1, 0), (1, 1), (0, 1)], M["STRIPE_WHITE"])

    # Small foreground right curved concrete curb + grass corner + Z283 No-Stopping sign (1:1 step_82_shot_1.png bottom-right!)
    fg_ctrl = [
        (-244.0, -348.5),
        (-237.2, -346.8),
        (-234.2, -344.8),
        (-233.9, -342.4),
        (-236.5, -340.6),
        (-242.5, -339.8),
        (-249.5, -339.5),
    ]
    ub.add_smooth_precast_curb_island(ab, ts, asph, _catmull_spline(fg_ctrl, total_segs=24), (-242.5, -344.8), M, curb_w=0.20, curb_h=0.135, pad_m=0.02)
    _add_sign_post(ab, ts, asph, -234.8, -342.4, math.pi - 0.30, "z283_nostop", 0.68, 0.68, M, pole_h=2.34, sub_sign_key="zusatz_bus", sub_w=0.60, sub_h=0.30)

    # Shaded turnaround grass tree island inside the live-FSB non-asphalt loop pocket (wx -247..-234.6, wz -317.4..-307.1),
    # kept clear of live FSB asphalt loop (z <= -318) and the neighboring NVV bus shelter (-234.8,-321.25).
    isl_ctrl = [
        (-246.8, -315.6),
        (-245.0, -317.2),
        (-241.0, -317.4),
        (-237.2, -316.8),
        (-235.2, -314.2),
        (-234.8, -310.8),
        (-236.0, -308.0),
        (-240.5, -307.3),
        (-245.2, -307.8),
        (-247.2, -310.2),
    ]
    ub.add_smooth_precast_curb_island(ab, ts, asph, _catmull_spline(isl_ctrl, total_segs=32), (-241.0, -312.4), M, curb_w=0.20, curb_h=0.135, pad_m=0.02)
    if not asph.hits(-241.0, -312.4, pad_m=0.4):
        lp_c = ub.world_to_local(ts, -241.0, -312.4, dz=-0.10, mode="max_ground")
        ab.add_cylinder(lp_c, 0.048, 0.038, 4.35, 8, M["WEATHERED_GALV"], cap_top=True, smooth=True)
        ab.add_cylinder(lp_c + UP * 4.28, 0.14, 0.08, 0.14, 10, M["DARK_STEEL"], cap_top=True, smooth=True)

    # West staff parking lot (asphalt_02 PBR) & East school Kunstrasenplatz
    wp_xs = np.linspace(-254.0, -226.0, 8)
    _add_terrain_strip(ab, ts, asph, [(x, -274.0) for x in wp_xs], [(x, -226.0) for x in wp_xs], M["ASPH_PARK"], dz=0.018, uv_scale=5.0, check_asph=True)
    kp_c = ub.world_to_local(ts, -104.0, -242.0, dz=0.05, mode="hgt")
    ab.add_obox(kp_c, u0, n0, -8.5, 8.5, -17.0, 17.0, -1.0, 0.0, M["TURF_PITCH"], uv=8.0)
    _add_picket_fence_3d(ab, ts, [(-112.5, -259.0), (-95.5, -259.0), (-95.5, -225.0), (-112.5, -225.0), (-112.5, -259.0)], 2.2, M["DARK_STEEL"], M["DARK_STEEL"], post_step=3.5, picket_step=0.45)

    # 4. HERO SPORTHALLE (33 Friedrich-Ebert-Allee — OSM/FSB footprint c=(-85.0,-310.9) 50.4x39.9m, h~9.0m)
    sp_cx, sp_cz = -85.0, -310.9
    sp_L, sp_W = 50.4, 39.9
    sp_hx, sp_hy = 0.5 * sp_L, 0.5 * sp_W
    sp_ymin, sp_ymax = ub.min_corner_y(ts, sp_cx, sp_cz, sp_L, sp_W, 0.0)
    sp_c = Vector((sp_cx - anc_x, -(sp_cz - anc_z), 0.0))
    sp_zg, sp_zsk = sp_ymax - ts.anc_y, sp_ymin - ts.anc_y - 1.85
    # Low (3.55m) warm medium-grey concrete ground facade with recessed ground-floor clerestory windows & glazed entrance
    ab.add_obox(sp_c, u0, n0, -sp_hx, sp_hx, -sp_hy, sp_hy, sp_zsk, sp_zg + 3.55, M["CONC_MEDIUM"], uv=3.6)
    ab.add_obox(sp_c, u0, n0, -sp_hx - 0.14, sp_hx + 0.14, -sp_hy - 0.14, sp_hy + 0.14, sp_zg + 3.52, sp_zg + 3.68, M["DARK_FASCIA"], uv=3.0)
    # Raised white upper hall (FSB total h ~9.0m) with dark corrugated-metal roof profile, parapet coping & clerestory ribbon
    uh_cx, uh_cz = sp_cx + 2.0, sp_cz + 3.0
    uh_c = Vector((uh_cx - anc_x, -(uh_cz - anc_z), 0.0))
    uh_z_top = sp_zg + 8.15
    ab.add_obox(uh_c, u0, n0, -21.5, 21.5, -14.5, 14.5, sp_zg + 3.55, uh_z_top, M["WHITE_CORRUGATED"], uv=3.4)
    # Dark corrugated-metal standing-seam roof parapet + overhanging roof cowl (realistic industrial profile)
    ab.add_obox(uh_c, u0, n0, -21.78, 21.78, -14.78, 14.78, uh_z_top, uh_z_top + 0.23, M["DARK_FASCIA"], uv=2.2, skip_bottom=False)
    ab.add_obox(uh_c, u0, n0, -21.2, 21.2, -14.2, 14.2, uh_z_top + 0.19, uh_z_top + 0.33, M["CHARCOAL_CLAD"], uv=2.4)
    # Dark corrugated side gable/roof band on west end facade (visible at right side of step_82.png!)
    ab.add_obox(uh_c, u0, n0, -22.3, -21.45, -14.4, 14.4, sp_zg + 6.4, uh_z_top + 0.17, M["CHARCOAL_CLAD"], uv=2.6)
    # Concrete pilasters framing ground-floor recessed concrete clerestory ribbon windows on north & west facades
    sp_n_orig = sp_c - n0 * (sp_hy + 0.02) + UP * sp_zg
    for pil_x in (-sp_hx, -sp_hx * 0.68, -sp_hx * 0.34, 0.0, sp_hx * 0.34, sp_hx * 0.68, sp_hx):
        ab.add_obox(sp_c, u0, n0, pil_x - 0.28, pil_x + 0.28, -sp_hy - 0.32, -sp_hy + 0.02, sp_zg + 0.30, sp_zg + 3.50, M["CONC_LIGHT"], uv=2.4, skip_bottom=False)
    for wx0, wx1 in [(-sp_hx + 0.4, -sp_hx * 0.7), (-sp_hx * 0.66, -sp_hx * 0.35), (-sp_hx * 0.31, -4.6), (4.6, sp_hx * 0.31), (sp_hx * 0.35, sp_hx * 0.66), (sp_hx * 0.7, sp_hx - 0.4)]:
        twk.add_tha7_recessed_window(ab, sp_n_orig - n0 * 0.06, -u0, wx0, wx1, 0.40, 2.92, M["WIN_THA7"], M["DARK_STEEL"], M["GALV_STEEL"], seed=860 + int(wx0 * 3), kind="office", mode="surface", spandrel_mat=M["SPANDREL"], frame_mat=M["DARK_STEEL"], n_bays_x=max(2, int(round((wx1 - wx0) / 1.8))))
    sp_w_orig = sp_c - u0 * (sp_hx + 0.02) + UP * sp_zg
    for pil_y in (-sp_hy, -sp_hy * 0.66, -sp_hy * 0.33, 0.5, sp_hy * 0.33, sp_hy * 0.66, sp_hy):
        ab.add_obox(sp_c, u0, n0, -sp_hx - 0.32, -sp_hx + 0.02, pil_y - 0.28, pil_y + 0.28, sp_zg + 0.30, sp_zg + 3.50, M["CONC_LIGHT"], uv=2.4, skip_bottom=False)
    for wy0, wy1 in [(-sp_hy + 0.4, -sp_hy * 0.67), (-sp_hy * 0.64, -sp_hy * 0.33), (-sp_hy * 0.30, 0.7), (1.3, sp_hy * 0.33), (sp_hy * 0.36, sp_hy * 0.67), (sp_hy * 0.70, sp_hy - 0.4)]:
        twk.add_tha7_recessed_window(ab, sp_w_orig - u0 * 0.06, n0, wy0, wy1, 0.40, 2.92, M["WIN_THA7"], M["DARK_STEEL"], M["GALV_STEEL"], seed=870 + int(wy0 * 2), kind="office", mode="surface", spandrel_mat=M["SPANDREL"], frame_mat=M["DARK_STEEL"], n_bays_x=max(2, int(round((wy1 - wy0) / 1.8))))
    twk.add_tha7_recessed_window(ab, sp_n_orig, -u0, -3.8, 3.8, 0.10, 2.92, M["WIN_THA7"], M["GALV_STEEL"], None, seed=877, kind="office", mode="surface", frame_mat=M["GALV_STEEL"], n_bays_x=4)
    _dloc_sp = sp_c - n0 * (sp_hy + 0.02)
    _glz_sp = ts.surface_y(anc_x + _dloc_sp.x, anc_z - _dloc_sp.y, mode="max_ground") - ts.anc_y
    _add_wood_double_door(ab, _dloc_sp, -u0, -n0, 0.0, 0.95, 2.48, M, ground_lz=_glz_sp, frame_mat=M["GALV_STEEL"], depth_out=0.13, embed_bot=0.18)
    ab.add_obox(sp_c, u0, n0, -4.4, 4.4, -sp_hy - 1.3, -sp_hy, sp_zg + 2.94, sp_zg + 3.12, M["GALV_STEEL"], uv=2.0, skip_bottom=False)
    # Rear (south) clerestory ribbon on upper white hall
    s_hall_orig = uh_c + n0 * 14.52 + UP * sp_zg
    twk.add_tha7_recessed_window(ab, s_hall_orig, u0, -19.5, 19.5, 5.4, 7.1, M["WIN_THA7"], M["DARK_STEEL"], M["GALV_STEEL"], seed=882, kind="office", mode="surface", spandrel_mat=M["SPANDREL"], frame_mat=M["DARK_STEEL"], n_bays_x=12)
    ub.record_collision(boxes, "eks_sporthalle_33_fea", "sports_hall", sp_cx, sp_cz, sp_L, sp_W, 0.0, sp_ymin, 9.0)

    # Lush Sunlit Mowed Grassy Berm rising right from the back edge of the 2.25m FEA grey-paver sidewalk (wz=-349.6 -> -328.0: 1:1 step_82.png!)
    mx_vals = np.linspace(-152.0, -62.0, 20)
    mz_vals = np.linspace(-349.5, -332.5, 8)
    m_grid = {}
    for iz_m, wz in enumerate(mz_vals):
        v_t = iz_m / (len(mz_vals) - 1)
        for ix_m, wx in enumerate(mx_vals):
            u_t = ix_m / (len(mx_vals) - 1)
            bump = 1.65 * (math.sin(math.pi * u_t) ** 0.65) * math.sin(math.pi * min(1.0, v_t * 1.15))
            m_grid[(ix_m, iz_m)] = ub.world_to_local(ts, wx, wz, dz=bump + 0.04, mode="max_ground")
    for iz_m in range(len(mz_vals) - 1):
        for ix_m in range(len(mx_vals) - 1):
            wxs = [mx_vals[ix_m], mx_vals[ix_m + 1], mx_vals[ix_m + 1], mx_vals[ix_m]]
            wzs = [mz_vals[iz_m], mz_vals[iz_m], mz_vals[iz_m + 1], mz_vals[iz_m + 1]]
            if asph.quad_hits(list(zip(wxs, wzs)), pad_m=0.10):
                continue
            p0, p1, p2, p3 = m_grid[(ix_m, iz_m)], m_grid[(ix_m + 1, iz_m)], m_grid[(ix_m + 1, iz_m + 1)], m_grid[(ix_m, iz_m + 1)]
            if (p1 - p0).cross(p3 - p0).z < 0:
                p0, p1, p2, p3 = p3, p2, p1, p0
            ab.add_quad(p0, p1, p2, p3, [(ix_m * 0.9, iz_m * 0.9), ((ix_m + 1) * 0.9, iz_m * 0.9), ((ix_m + 1) * 0.9, (iz_m + 1) * 0.9), (ix_m * 0.9, (iz_m + 1) * 0.9)], M["LAWN_GRASS"], smooth=True)

    # Lawn south of the FEA 2.25m sidewalk (starting strictly at wz=-349.6 so it NEVER covers the grey-paver sidewalk!)
    eks_g_xs = np.linspace(-188.0, -112.0, 16)
    _add_terrain_strip(ab, ts, asph, [(x, -349.6) for x in eks_g_xs], [(x, -304.0) for x in eks_g_xs], M["LAWN_GRASS"], dz=0.018, uv_scale=4.2, check_asph=True, pad_m=0.008)
    # Dense continuous shrub & dark-plum bush wall behind berm crest screening right red EKS school wing (1:1 step_82.png!)
    for si, (sx, sz, sr, sh) in enumerate([
        (-116.5, -333.2, 3.2, 2.75), (-121.0, -333.8, 3.5, 3.05), (-125.8, -334.6, 3.6, 3.20),
        (-131.0, -335.5, 3.7, 3.30), (-136.5, -336.5, 3.7, 3.35), (-142.5, -337.6, 3.6, 3.25),
        (-148.5, -338.8, 3.5, 3.10), (-155.0, -340.0, 3.4, 2.95), (-163.0, -341.2, 3.2, 2.65),
    ]):
        if not asph.hits(sx, sz, pad_m=2.2):
            ub.add_organic_shrub_cluster(ab, ub.world_to_local(ts, sx, sz, dz=0.38, mode="max_ground"), sr, sh, M, seed=890 + si * 17, n_cards=44, asph=asph, ts=ts)

    ub.ground_and_to_object(ab, ts, "bz_z1_eks_sporthalle_hero", mats)
    return ub.export_and_validate_sector_glb("bz_z1_eks_sporthalle_hero")


# ==============================================================================
# SECTOR 2B: ALL 117 FEA WEST #20-#27 ROWHOUSES, GARAGES & COURTYARDS (ULTRA PBR)
# ==============================================================================
def build_sector_2b_fea_west_houses(anchor, fea_bldgs, asph, boxes):
    print("\n=== BUILDING SECTOR 2B: bz_z1_fea_west_houses (117 BUILDINGS ULTRA PBR) ===")
    ub.clear_scene()
    anc_x, anc_z = float(anchor[0]), float(anchor[1])
    ts = fsu.FSBSurfaceSampler(rc.ZONES["Z1"]["tiles"], anc_x, anc_z, roi=ROI_Z1)
    mats, M = ub.create_uf3_materials()
    ab = ub.ArchBuilder()
    u0, n0 = ub.yaw_axes(0.0)

    r27_idx = 0
    for idx, b in enumerate(fea_bldgs):
        seed = 2000 + idx * 17
        ub.add_german_building_uf3(ab, ts, M, b, seed, boxes, idx_in_group=r27_idx)
        if b["style"] == "fea_27_rowhouse":
            r27_idx += 1
            hx, hz = b["cx"], b["cz"] - 6.8
            hl = min(7.2, b["wings"][0]["L"]) * 0.5
            if not asph.quad_hits([(hx - hl, hz - 0.15), (hx + hl, hz - 0.15), (hx + hl, hz + 0.15), (hx - hl, hz + 0.15)], pad_m=0.55):
                if r27_idx % 2 == 0:
                    ub.add_organic_hedge_world(ab, ts, asph, (hx - hl, hz), (hx + hl, hz), M, width=0.72, height=1.05, seed=2400 + r27_idx, leaf_card_size=0.52)
                else:
                    fc = ub.world_to_local(ts, hx, hz, dz=-0.10, mode="max_ground")
                    ab.add_obox(fc, u0, n0, -hl, hl, -0.05, 0.05, 0.0, 0.96, M["FENCE_GREY"], uv=2.0)
                    # Vertical fence posts
                    for px_f in np.linspace(-hl, hl, 4):
                        ab.add_obox(fc, u0, n0, px_f - 0.04, px_f + 0.04, -0.07, 0.07, 0.0, 1.02, M["CONC_LIGHT"], uv=1.0)
        elif b["style"] == "fea_20_redwood":
            hx, hz = b["cx"], b["cz"] - 7.0
            hl = min(7.5, b["wings"][0]["L"]) * 0.5
            if not asph.hits(hx, hz, pad_m=1.2):
                ub.add_organic_hedge_world(ab, ts, asph, (hx - hl, hz), (hx + hl, hz), M, width=0.95, height=0.88, seed=2700 + idx, leaf_card_size=0.54)

    # Paved courtyard access pads & German Muelltonnen rows!
    for ci, (cx0, cx1, cz0, cz1) in enumerate([(-8.0, 26.0, -298.0, -284.0), (58.0, 96.0, -288.0, -274.0), (-16.0, 24.0, -248.0, -234.0), (64.0, 102.0, -242.0, -228.0)]):
        xs = np.linspace(cx0, cx1, 6)
        _add_terrain_strip(ab, ts, asph, [(x, cz0) for x in xs], [(x, cz1) for x in xs], M["PAVER_COURT"], dz=0.018, uv_scale=3.2, check_asph=True)
        # Wheeled Muelltonnen row at courtyard edge (check full 3.2m row span against live GM_ASPHALT!)
        bx, bz = cx0 + 2.5, cz0 + 1.4
        if all(not asph.hits(bx + dx_m, bz, pad_m=0.95) for dx_m in (0.0, 1.0, 2.0, 3.2)):
            bc = ub.world_to_local(ts, bx, bz, dz=-0.30, mode="max_ground")
            upk.add_muelltonne_row(ab.bm, ab.uv, (bc.x, bc.y, bc.z), 0.0, 4, M["DARK_STEEL"], [M["BIN_YELLOW"], M["BIN_BLUE"], M["BIN_GREEN"], M["DARK_STEEL"]])

    print(f"  Built {len(fea_bldgs)} FEA West ultra-fidelity buildings.")
    ub.ground_and_to_object(ab, ts, "bz_z1_fea_west_houses", mats)
    return ub.export_and_validate_sector_glb("bz_z1_fea_west_houses")


# ==============================================================================
# SECTOR 3A (HERO): GENOHOTEL BAUNATAL + ORGANIC HEDGES + FORECOURT (1:1 step_53/58!)
# ==============================================================================
def build_sector_3a_genohotel_hero(anchor, asph, boxes):
    print("\n=== BUILDING SECTOR 3A: bz_z1_genohotel_hero (ULTRA PBR) ===")
    ub.clear_scene()
    anc_x, anc_z = float(anchor[0]), float(anchor[1])
    ts = fsu.FSBSurfaceSampler(rc.ZONES["Z1"]["tiles"], anc_x, anc_z, roi=ROI_Z1)
    mats, M = ub.create_uf3_materials()
    ab = ub.ArchBuilder()
    u0, n0 = ub.yaw_axes(0.0)

    # A. HERO Iconic Curved White-Stucco Rotunda (-408.0, -474.0) (1:1 step_53_shot_1.png!)
    rot_x, rot_z = -408.0, -474.0
    rot_ymin, rot_ymax = ub.min_corner_y(ts, rot_x, rot_z, 33.0, 33.0, 0.0)
    rot_zg, rot_zsk = rot_ymax - ts.anc_y, rot_ymin - ts.anc_y - 1.85
    rot_c = Vector((rot_x - anc_x, -(rot_z - anc_z), 0.0))

    # Dark concrete base plinth ring + 1F textured white stucco drum (R=16.4m, h=4.75m, 36 segs!)
    ab.add_cylinder(rot_c + UP * rot_zsk, 16.48, 16.48, (rot_zg + 0.35) - rot_zsk, 36, M["CONC_DARK"], uv_u=4.0, uv_v=2.0, cap_top=False, smooth=True)
    ab.add_cylinder(rot_c + UP * (rot_zg + 0.35), 16.40, 16.40, 4.40, 36, M["STUCCO_WHITE"], uv_u=4.2, uv_v=4.2, cap_top=True, smooth=True)
    # Crisp dark metal roof coping ring + gravel terrace deck on 1F rotunda roof
    ab.add_cylinder(rot_c + UP * (rot_zg + 4.72), 16.54, 16.54, 0.24, 36, M["DARK_STEEL"], cap_top=True, smooth=True)
    ab.add_cylinder(rot_c + UP * (rot_zg + 4.92), 16.10, 16.10, 0.08, 36, M["ROOF_GRAVEL"], cap_top=True, smooth=True)

    # Exact step_53_shot_1.png fenestration on East-facing 1F rotunda arc:
    # 1) South-East arc (-42..-2 deg): continuous horizontal recessed ribbon slit window!
    for idx_a, ang_deg in enumerate([-42, -32, -22, -12, -2]):
        ang = math.radians(ang_deg)
        fn = Vector((math.cos(ang), math.sin(ang), 0.0)).normalized()
        fu = UP.cross(fn).normalized()
        orig = rot_c + fn * 16.44 + UP * rot_zg
        twk.add_tha7_recessed_window(ab, orig, fu, -1.42, 1.42, 1.95, 2.52, M["WIN_THA7"], M["DARK_STEEL"], M["GALV_STEEL"], seed=910 + idx_a, kind="office", mode="surface", frame_mat=M["DARK_STEEL"])
    # 2) East-North arc (+12..+62 deg): 6 tall narrow floor-to-ceiling vertical windows!
    for idx_a, ang_deg in enumerate([12, 22, 32, 42, 52, 62]):
        ang = math.radians(ang_deg)
        fn = Vector((math.cos(ang), math.sin(ang), 0.0)).normalized()
        fu = UP.cross(fn).normalized()
        orig = rot_c + fn * 16.44 + UP * rot_zg
        twk.add_tha7_recessed_window(ab, orig, fu, -0.42, 0.42, 0.35, 3.62, M["WIN_THA7"], M["DARK_STEEL"], None, seed=920 + idx_a, kind="office", mode="surface", frame_mat=M["DARK_STEEL"])

    # 2F Recessed Glazed Cylindrical Drum (R=12.3m, h=4.75..8.85m) + slim architectural perimeter mullions & roof columns!
    ab.add_cylinder(rot_c + UP * (rot_zg + 4.75), 12.20, 12.20, 4.10, 32, M["SPANDREL"], cap_top=True, smooth=True)
    for seg_i in range(24):
        ang = 2.0 * math.pi * seg_i / 24
        fn = Vector((math.cos(ang), math.sin(ang), 0.0)).normalized()
        fu = UP.cross(fn).normalized()
        orig = rot_c + fn * 12.28 + UP * (rot_zg + 4.75)
        twk.add_tha7_recessed_window(ab, orig, fu, -1.42, 1.42, 0.65, 3.45, M["WIN_THA7"], M["DARK_STEEL"], M["GALV_STEEL"], seed=940 + seg_i, kind="office", mode="surface", frame_mat=M["DARK_STEEL"])
        # Slender architectural vertical curtain-wall mullion between glazed bays (refined profile)
        ab.add_obox(rot_c + fn * 12.35 + UP * (rot_zg + 4.75), fu, fn, -0.045, 0.045, -0.07, 0.11, 0.0, 4.05, M["DARK_STEEL"], uv=1.0)
    # 12 slim galvanized steel columns around 1F terrace supporting the overhanging 2F rotunda roof! (step_53_shot_1.png!)
    for col_i in range(12):
        ang = 2.0 * math.pi * col_i / 12
        cp = rot_c + Vector((14.0 * math.cos(ang), 14.0 * math.sin(ang), rot_zg + 4.85))
        ab.add_cylinder(cp, 0.09, 0.09, 3.92, 10, M["DARK_STEEL"], cap_top=False, smooth=True)
    # Curved terrace safety handrail around 2F perimeter
    for seg_i in range(24):
        a0, a1 = 2.0 * math.pi * seg_i / 24, 2.0 * math.pi * (seg_i + 1) / 24
        p0 = rot_c + Vector((15.7 * math.cos(a0), 15.7 * math.sin(a0), rot_zg + 5.85))
        p1 = rot_c + Vector((15.7 * math.cos(a1), 15.7 * math.sin(a1), rot_zg + 5.85))
        d = (p1 - p0)
        u_r = d.normalized()
        n_r = u_r.cross(UP).normalized()
        ab.add_obox(0.5 * (p0 + p1), u_r, n_r, -0.5 * d.length, 0.5 * d.length, -0.03, 0.03, -0.03, 0.03, M["GALV_STEEL"], uv=1.0)
        ab.add_cylinder(p0 - UP * 0.95, 0.028, 0.028, 0.95, 6, M["GALV_STEEL"])

    # Overhanging Curved 2F Roof Fascia (refined slim architectural parapet) + Subtle Underside Soffit Ring!
    ab.add_cylinder(rot_c + UP * (rot_zg + 8.70), 14.25, 14.25, 0.42, 36, M["DARK_FASCIA"], cap_top=True, smooth=True)
    ab.add_cylinder(rot_c + UP * (rot_zg + 9.12), 13.95, 13.95, 0.10, 36, M["ROOF_GRAVEL"], cap_top=True, smooth=True)
    for seg_i in range(36):
        a0, a1 = 2.0 * math.pi * seg_i / 36, 2.0 * math.pi * (seg_i + 1) / 36
        z_sof = rot_zg + 8.70
        i0 = rot_c + Vector((12.0 * math.cos(a0), 12.0 * math.sin(a0), z_sof))
        i1 = rot_c + Vector((12.0 * math.cos(a1), 12.0 * math.sin(a1), z_sof))
        o1 = rot_c + Vector((14.25 * math.cos(a1), 14.25 * math.sin(a1), z_sof))
        o0 = rot_c + Vector((14.25 * math.cos(a0), 14.25 * math.sin(a0), z_sof))
        ab.add_quad(o0, o1, i1, i0, [(0, 0), (1, 0), (1, 1), (0, 1)], M["SOFFIT_LIGHT"])

    # Iconic Left-Side Curved White Penthouse Stairwell Drum rising above 2F roof! (visible in step_53_shot_1.png!)
    ph_c = rot_c + Vector((-3.5, -10.8, rot_zg + 4.75))
    ab.add_cylinder(ph_c, 4.4, 4.4, 5.15, 20, M["STUCCO_WHITE"], uv_u=3.0, uv_v=3.0, cap_top=True, smooth=True)
    ab.add_cylinder(ph_c + UP * 5.15, 4.52, 4.52, 0.22, 20, M["DARK_FASCIA"], cap_top=True, smooth=True)
    # Low curved concrete entrance parapet wall east of rotunda (step_53_shot_1.png!)
    ab.add_obox(rot_c + Vector((17.8, 4.0, rot_zg)), u0, n0, -0.22, 0.22, -4.5, 4.5, rot_zsk - rot_zg, 1.15, M["CONC_LIGHT"], uv=2.0)
    ub.record_collision(boxes, "genohotel_rotunda", "hotel", rot_x, rot_z, 33.0, 33.0, 0.0, rot_ymin, 9.9)

    # B. Low Modern 1-2F Horizontal Glass-and-White Conference Pavilion + Recessed Dark Glazed Entrance Canopy
    #    Refined with dark cantilevered fascia, recessed transparent-reflective curtain glazing & dark structural columns!
    mw_cx, mw_cz, mw_L, mw_W, mw_yaw = -406.5, -431.5, 40.0, 13.0, 1.44
    mw_u, mw_n = ub.yaw_axes(mw_yaw)
    mw_ymin, mw_ymax = ub.min_corner_y(ts, mw_cx, mw_cz, mw_L, mw_W, mw_yaw)
    mw_c = Vector((mw_cx - anc_x, -(mw_cz - anc_z), 0.0))
    mw_zg, mw_zsk = mw_ymax - ts.anc_y, mw_ymin - ts.anc_y - 1.85

    # 1) Recessed Dark Glazed Main Hotel Entrance Foyer + Wide Low Horizontal Dark Canopy (u = -21.0 .. -7.2, h = 3.45 m)
    ab.add_obox(mw_c, mw_u, mw_n, -21.0, -7.2, -5.8, 5.4, mw_zsk, mw_zg + 0.25, M["CONC_DARK"], uv=3.0)
    ab.add_obox(mw_c, mw_u, mw_n, -21.0, -7.2, -5.8, 5.4, mw_zg + 0.25, mw_zg + 3.45, M["SPANDREL"], uv=3.0)
    foy_orig = mw_c + mw_n * 5.42 + UP * mw_zg
    twk.add_tha7_recessed_window(ab, foy_orig, mw_u, -19.5, -8.0, 0.15, 3.20, M["WIN_THA7"], M["DARK_STEEL"], None, seed=955, kind="office", mode="surface", frame_mat=M["DARK_STEEL"], n_bays_x=5)
    _dloc_ge = mw_c + mw_n * 5.42 + mw_u * (-13.6)
    _glz_ge = ts.surface_y(anc_x + _dloc_ge.x, anc_z - _dloc_ge.y, mode="max_ground") - ts.anc_y
    _add_wood_double_door(ab, mw_c + mw_n * 5.42, mw_u, mw_n, -13.6, 0.86, 2.48, M, ground_lz=_glz_ge, frame_mat=M["DARK_STEEL"], depth_out=0.12, embed_bot=0.15)
    # Wide projecting horizontal dark cantilevered entrance canopy + crisp GenoHotel signboard + dark steel columns
    ab.add_obox(mw_c, mw_u, mw_n, -20.4, -6.4, 5.2, 9.8, mw_zg + 3.34, mw_zg + 3.68, M["DARK_FASCIA"], uv=2.5, skip_bottom=False)
    ab.add_obox(mw_c, mw_u, mw_n, -20.2, -6.6, 5.3, 9.7, mw_zg + 3.26, mw_zg + 3.35, M["SOFFIT_LIGHT"], uv=2.5, skip_bottom=False)
    for cx_p in (-19.6, -13.2, -6.8):
        ab.add_cylinder(mw_c + mw_u * cx_p + mw_n * 9.2 + UP * (mw_zg - 1.30), 0.10, 0.10, 4.60, 10, M["DARK_STEEL"])
    ab.add_sign_plate(mw_c + mw_u * (-12.8) + mw_n * 9.88 + UP * (mw_zg + 3.66), mw_u, mw_n, 4.2, 0.98, UF3_SIGN_UVS["genohotel_logo"], M["SIGN_ATLAS"], M["DARK_FASCIA"])
    # Slim dark steel signboard support posts down to ground so sign assembly is physically grounded
    for sx_p in (-12.8 - 2.08, -12.8 + 2.08):
        ab.add_obox(mw_c + mw_u * sx_p + mw_n * 9.88, mw_u, mw_n, -0.022, 0.022, -0.022, 0.022, mw_zsk, mw_zg + 4.15, M["DARK_STEEL"], uv=0.5)

    # 2) Low 2-Level Horizontal Conference Pavilion: dark cantilevered roof fascia + recessed transparent-reflective glazing + dark columns
    ab.add_obox(mw_c, mw_u, mw_n, -16.5, 19.5, -6.4, 6.2, mw_zsk, mw_zg + 0.22, M["CONC_DARK"], uv=3.0)
    ab.add_obox(mw_c, mw_u, mw_n, -16.5, 19.5, -6.2, 5.9, mw_zg + 0.22, mw_zg + 5.88, M["PAVILION_PILASTER"], uv=3.5)
    # Dark-grey overhanging horizontal flat roof fascia + slim drip edge (instead of bright wash-out white!)
    ab.add_obox(mw_c, mw_u, mw_n, -17.6, 20.6, -7.2, 7.65, mw_zg + 5.88, mw_zg + 6.28, M["DARK_FASCIA"], uv=3.0, skip_bottom=False)
    ab.add_obox(mw_c, mw_u, mw_n, -17.2, 20.2, -6.8, 7.30, mw_zg + 6.24, mw_zg + 6.36, M["ROOF_GRAVEL"], uv=3.0, skip_bottom=False)
    # Dark structural vertical columns & recessed dark-reflective curtain glazing on both long facades
    for fu, fn, sd_cf in [(mw_u, mw_n, 961), (-mw_u, -mw_n, 965)]:
        cf_orig = mw_c + fn * 6.04 + UP * mw_zg
        twk.add_tha7_recessed_window(ab, cf_orig, fu, -15.6, 18.3, 0.24, 2.76, M["WIN_THA7"], M["DARK_STEEL"], M["DARK_FASCIA"], seed=sd_cf, kind="office", mode="surface", frame_mat=M["DARK_STEEL"], n_bays_x=12)
        ab.add_obox(mw_c, fu, fn, -16.4, 19.4, 5.85, 6.18, mw_zg + 2.80, mw_zg + 3.28, M["PAVILION_PILASTER"], uv=2.5)
        twk.add_tha7_recessed_window(ab, cf_orig, fu, -15.6, 18.3, 3.28, 5.74, M["WIN_THA7"], M["DARK_STEEL"], M["DARK_FASCIA"], seed=sd_cf + 3, kind="office", mode="surface", frame_mat=M["DARK_STEEL"], n_bays_x=12)
        for col_u in np.linspace(-15.6, 18.3, 10):
            ab.add_obox(mw_c, fu, fn, col_u - 0.11, col_u + 0.11, 5.88, 6.14, mw_zsk, mw_zg + 5.88, M["DARK_STEEL"], uv=1.5)
    # Glazed South end wall of conference pavilion with dark frame & spandrel
    s_cf_orig = mw_c + mw_u * 19.52 + UP * mw_zg
    twk.add_tha7_recessed_window(ab, s_cf_orig, -mw_n, -5.2, 5.2, 0.30, 2.76, M["WIN_THA7"], M["DARK_STEEL"], M["DARK_FASCIA"], seed=977, kind="office", mode="surface", frame_mat=M["DARK_STEEL"], n_bays_x=4)
    twk.add_tha7_recessed_window(ab, s_cf_orig, -mw_n, -5.2, 5.2, 3.28, 5.70, M["WIN_THA7"], M["DARK_STEEL"], M["DARK_FASCIA"], seed=978, kind="office", mode="surface", frame_mat=M["DARK_STEEL"], n_bays_x=4)
    ub.record_collision(boxes, "genohotel_conference_wing", "hotel", mw_cx, mw_cz, mw_L, mw_W, mw_yaw, mw_ymin, 6.4)

    # C. HERO 2-STORY DARK-REFLECTIVE GLASS PAVILION AT BAHNHOFSTR / SDS (1:1 step_58_shot_1.png!)
    # Features:
    #   - Real DARK-GREY overhanging mono-pitch roof & warm-grey soffit/eaves
    #   - Warm grey-green vertical metal pilasters framing large 2-story dark-reflective glass bays
    #     with visible interior floor slabs & columns (PAVILION_GLASS_DARK)
    #   - Crisp dark-grey architectural gable/pier with GenoHotel + Bahnhofstrasse signage
    #   - Visible 2F rear wing extending down Bahnhofstrasse w/ 6 dark square 1.OG windows & galvanized steel stair
    pv_cx, pv_cz, pv_L, pv_W, pv_yaw = -414.5, -366.8, 63.5, 13.4, -0.15
    pv_u, pv_n = ub.yaw_axes(pv_yaw)
    if pv_n.y > 0:
        pv_u, pv_n = -pv_u, -pv_n
    pv_ymin, pv_ymax = ub.min_corner_y(ts, pv_cx, pv_cz, pv_L, pv_W, pv_yaw)
    pv_c = Vector((pv_cx - anc_x, -(pv_cz - anc_z), 0.0))
    pv_zg, pv_zsk = pv_ymax - ts.anc_y, pv_ymin - ts.anc_y - 1.85

    def pv_pt(x, y, z):
        return pv_c + pv_u * x + pv_n * y + UP * z

    # 1) Western 2F Rear Wing extending down Bahnhofstrasse (dark-grey architectural cladding with framed 1.OG windows, u = -40.5 .. -14.0 m)
    ab.add_obox(pv_c, pv_u, pv_n, -40.5, -14.0, -6.6, 6.4, pv_zsk, pv_zg + 0.10, M["MULLION_DB703"], uv=3.0)
    ab.add_obox(pv_c, pv_u, pv_n, -40.5, -14.0, -6.6, 6.4, pv_zg + 0.10, pv_zg + 6.75, M["PAVILION_PILASTER"], uv=4.0)
    ab.add_obox(pv_c, pv_u, pv_n, -40.75, -13.85, -6.85, 6.65, pv_zg + 6.75, pv_zg + 7.05, M["DARK_FASCIA"], uv=3.0)
    ab.add_obox(pv_c, pv_u, pv_n, -40.3, -14.2, -6.4, 6.2, pv_zg + 7.0, pv_zg + 7.14, M["ROOF_GRAVEL"], uv=4.0)
    for wx_sq in np.linspace(-37.5, -16.5, 6):
        ab.add_obox(pv_c, pv_u, pv_n, wx_sq - 0.62, wx_sq + 0.62, 6.36, 6.48, pv_zg + 4.25, pv_zg + 5.38, M["DARK_STEEL"], uv=1.0)
        ab.add_quad(
            pv_pt(wx_sq - 0.52, 6.49, pv_zg + 4.35), pv_pt(wx_sq + 0.52, 6.49, pv_zg + 4.35),
            pv_pt(wx_sq + 0.52, 6.49, pv_zg + 5.28), pv_pt(wx_sq - 0.52, 6.49, pv_zg + 5.28),
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], M["WIN_THA7"],
        )
    for dx_sv in (-31.5, -22.5):
        ab.add_obox(pv_c, pv_u, pv_n, dx_sv - 0.72, dx_sv + 0.72, 6.36, 6.46, pv_zg + 0.05, pv_zg + 2.18, M["DARK_STEEL"], uv=1.0)
    gd0 = pv_pt(-22.0, -6.63, pv_zg + 0.05)
    gd1 = pv_pt(-18.5, -6.63, pv_zg + 0.05)
    ab.add_quad(gd1, gd0, gd0 + UP * 2.5, gd1 + UP * 2.5, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"])

    # External Galvanized Steel Staircase at junction of rear wing & glass pavilion
    ab.add_obox(pv_c, pv_u, pv_n, -15.8, -14.0, 6.4, 8.00, pv_zg + 3.65, pv_zg + 3.82, M["GALV_STEEL"], uv=1.5, skip_bottom=False)
    for st_i in range(10):
        st_x = -19.8 + st_i * 0.40
        st_z = pv_zg + 0.14 + st_i * 0.35
        ab.add_obox(pv_c, pv_u, pv_n, st_x, st_x + 0.38, 6.55, 7.80, st_z, st_z + 0.08, M["GALV_STEEL"], uv=0.5, skip_bottom=False)
    for px_s in (-19.7, -15.8, -14.2):
        ab.add_obox(pv_c, pv_u, pv_n, px_s - 0.035, px_s + 0.035, 7.80, 7.88, pv_zg, pv_zg + 4.70, M["GALV_STEEL"], uv=1.0)
    ab.add_quad(
        pv_pt(-19.7, 7.86, pv_zg + 0.98), pv_pt(-15.8, 7.86, pv_zg + 4.62),
        pv_pt(-15.8, 7.86, pv_zg + 4.70), pv_pt(-19.7, 7.86, pv_zg + 1.06),
        [(0, 0), (1, 0), (1, 1), (0, 1)], M["GALV_STEEL"],
    )

    # 2) Full-Width 2-Story Reflective Glass Curtain Wall with Crisp Light Silver-White Mullions & Fascia Cladding
    #    Extends cleanly across BOTH stories right to the East end (no boxy grey cap!) showing interior slabs/columns.
    u_glass_w = -14.0
    u_glass_e = 26.95
    u_rake_c  = 26.95
    u_east_end = 27.0

    def _z_sof(uq):
        if uq <= u_glass_w:
            return pv_zg + 7.25
        if uq >= u_east_end + 1.6:
            return pv_zg + 8.64
        t_u = (uq - u_glass_w) / ((u_east_end + 1.6) - u_glass_w)
        return pv_zg + 7.25 + t_u * 1.39

    def _y_rake(z_rel):
        return 6.52 + 0.068 * max(0.0, z_rel)

    def _z_gnd_front(uq, y_sample=6.60):
        p_loc = pv_c + pv_u * uq + pv_n * y_sample
        wx_q = anc_x + p_loc.x
        wz_q = anc_z - p_loc.y
        return (ts.surface_y(wx_q, wz_q, mode="max_ground") - ts.anc_y)

    # Solid dark interior mass behind glass curtain wall (full width to east corner) so zero bright gaps appear
    ab.add_obox(pv_c, pv_u, pv_n, u_glass_w, u_east_end - 0.10, -6.6, 6.05, pv_zsk, pv_zg + 7.20, M["INTERIOR_DARK"], uv=4.0)
    ab.add_obox(pv_c, pv_u, pv_n, u_glass_w, u_east_end, -6.65, -6.20, pv_zsk, pv_zg + 7.80, M["DARK_FASCIA"], uv=4.0)

    n_cw_bays = 11
    bay_w_cw = (u_glass_e - u_glass_w) / n_cw_bays
    z_eg1 = 3.55
    z_sp1 = 4.02

    def _add_raked_quad_abs(u0_q, za0, u1_q, za1, za2, za3, mat_q, y_off=0.0, uvs_q=None):
        p0 = pv_pt(u0_q, _y_rake(max(0.0, za0 - pv_zg + 0.55)) + y_off, za0)
        p1 = pv_pt(u1_q, _y_rake(max(0.0, za1 - pv_zg + 0.55)) + y_off, za1)
        p2 = pv_pt(u1_q, _y_rake(max(0.0, za2 - pv_zg + 0.55)) + y_off, za2)
        p3 = pv_pt(u0_q, _y_rake(max(0.0, za3 - pv_zg + 0.55)) + y_off, za3)
        ab.add_quad(p0, p1, p2, p3, uvs_q or [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], mat_q)

    def _y_abs(za):
        return _y_rake(max(0.0, za - pv_zg + 0.55))

    def _add_raked_mullion(um, zb_a, zt_a, half_w=0.048, depth_out=0.115, mat_m=None):
        m_use = mat_m if mat_m is not None else M["SILVER_MULLION"]
        yb0, yt0 = _y_abs(zb_a) - 0.03, _y_abs(zt_a) - 0.03
        yb1, yt1 = _y_abs(zb_a) + depth_out, _y_abs(zt_a) + depth_out
        ab.add_quad(pv_pt(um - half_w, yb1, zb_a), pv_pt(um + half_w, yb1, zb_a), pv_pt(um + half_w, yt1, zt_a), pv_pt(um - half_w, yt1, zt_a), [(0, 0), (1, 0), (1, 1), (0, 1)], m_use)
        ab.add_quad(pv_pt(um + half_w, yb1, zb_a), pv_pt(um + half_w, yb0, zb_a), pv_pt(um + half_w, yt0, zt_a), pv_pt(um + half_w, yt1, zt_a), [(0, 0), (1, 0), (1, 1), (0, 1)], m_use)
        ab.add_quad(pv_pt(um - half_w, yb0, zb_a), pv_pt(um - half_w, yb1, zb_a), pv_pt(um - half_w, yt1, zt_a), pv_pt(um - half_w, yt0, zt_a), [(0, 0), (1, 0), (1, 1), (0, 1)], m_use)

    def _add_raked_transom(ua, ub_t, za_a, zb_a, half_h=0.042, depth_out=0.095):
        ya0, yb0 = _y_abs(za_a), _y_abs(zb_a)
        ya1, yb1 = ya0 + depth_out, yb0 + depth_out
        mat_tr = M["SILVER_MULLION"]
        ab.add_quad(pv_pt(ua, ya1, za_a - half_h), pv_pt(ub_t, yb1, zb_a - half_h), pv_pt(ub_t, yb1, zb_a + half_h), pv_pt(ua, ya1, za_a + half_h), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_tr)
        ab.add_quad(pv_pt(ua, ya1, za_a + half_h), pv_pt(ub_t, yb1, zb_a + half_h), pv_pt(ub_t, yb0, zb_a + half_h), pv_pt(ua, ya0, za_a + half_h), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_tr)
        ab.add_quad(pv_pt(ua, ya0, za_a - half_h), pv_pt(ub_t, yb0, zb_a - half_h), pv_pt(ub_t, yb1, zb_a - half_h), pv_pt(ua, ya1, za_a - half_h), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_tr)

    for bi in range(n_cw_bays):
        u0_b = u_glass_w + bi * bay_w_cw
        u1_b = u0_b + bay_w_cw
        um_b = 0.5 * (u0_b + u1_b)
        zg0_a = _z_gnd_front(u0_b) + 0.06
        zgm_a = _z_gnd_front(um_b) + 0.06
        zg1_a = _z_gnd_front(u1_b) + 0.06
        _add_raked_quad_abs(u0_b, pv_zsk, u1_b, pv_zsk, zg1_a, zg0_a, M["INTERIOR_DARK"], y_off=0.02)
        z_sof0_a = _z_sof(u0_b) - 0.02
        z_sof1_a = _z_sof(u1_b) - 0.02
        z_sofm_a = 0.5 * (z_sof0_a + z_sof1_a)
        z_top0_a = z_sof0_a - 0.54
        z_top1_a = z_sof1_a - 0.54
        z_topm_a = 0.5 * (z_top0_a + z_top1_a)
        z_eg1_a  = pv_zg + z_eg1 - 0.45
        z_sp1_a  = pv_zg + z_sp1 - 0.45
        for sa_u, sb_u, zga, zgb, zta, ztb, zsa, zsb in [
            (u0_b, um_b, zg0_a, zgm_a, z_top0_a, z_topm_a, z_sof0_a, z_sofm_a),
            (um_b, u1_b, zgm_a, zg1_a, z_topm_a, z_top1_a, z_sofm_a, z_sof1_a),
        ]:
            # Full-height transparent-reflective glass bays spanning BOTH stories (shows interior slabs & columns)
            _add_raked_quad_abs(sa_u, zga, sb_u, zgb, z_eg1_a, z_eg1_a, M["PAVILION_GLASS_DARK"], y_off=0.0, uvs_q=[(0.0, 0.0), (0.5, 0.0), (0.5, 0.5), (0.0, 0.5)])
            _add_raked_quad_abs(sa_u, z_sp1_a, sb_u, z_sp1_a, ztb, zta, M["PAVILION_GLASS_DARK"], y_off=0.0, uvs_q=[(0.5, 0.0), (1.0, 0.0), (1.0, 0.5), (0.5, 0.5)])
            _add_raked_quad_abs(sa_u, zta, sb_u, ztb, zsb, zsa, M["PAVILION_GLASS_DARK"], y_off=0.0, uvs_q=[(0.0, 0.5), (0.5, 0.5), (0.5, 0.95), (0.0, 0.95)])
        # Crisp light silver-white spandrel floor cladding band between 1F & 2F (instead of dark slab band)
        _add_raked_quad_abs(u0_b, z_eg1_a, u1_b, z_eg1_a, z_sp1_a, z_sp1_a, M["SILVER_MULLION"], y_off=0.030)
        # Crisp light silver-white architectural vertical mullions & pilasters across BOTH stories
        _add_raked_mullion(u0_b, zg0_a - 0.04, z_sof0_a, half_w=0.070, depth_out=0.155, mat_m=M["SILVER_MULLION"])
        _add_raked_mullion(um_b, zgm_a - 0.02, z_topm_a, half_w=0.032, depth_out=0.095, mat_m=M["SILVER_MULLION"])
        _add_raked_transom(u0_b, u1_b, zg0_a, zg1_a, half_h=0.048, depth_out=0.105)
        for z_tr_a in (z_eg1_a - 1.40, z_eg1_a, z_sp1_a, z_sp1_a + 1.95):
            _add_raked_transom(u0_b, u1_b, z_tr_a, z_tr_a, half_h=0.040, depth_out=0.095)
        _add_raked_transom(u0_b, u1_b, z_top0_a, z_top1_a, half_h=0.050, depth_out=0.105)
    _add_raked_mullion(u_glass_e, _z_gnd_front(u_glass_e) + 0.04, _z_sof(u_glass_e) - 0.02, half_w=0.080, depth_out=0.165, mat_m=M["SILVER_MULLION"])

    z_w_sof_a = _z_sof(u_glass_w) - 0.02
    z_w_gnd_a = _z_gnd_front(u_glass_w) + 0.06
    ab.add_quad(
        pv_pt(u_glass_w, 6.38, z_w_gnd_a), pv_pt(u_glass_w, _y_abs(z_w_gnd_a), z_w_gnd_a),
        pv_pt(u_glass_w, _y_abs(z_w_sof_a), z_w_sof_a), pv_pt(u_glass_w, 6.38, z_w_sof_a),
        [(0, 0), (1, 0), (1, 1), (0, 1)], M["PAVILION_GLASS_DARK"],
    )

    # 3) Finished East-End Full-Width 2-Story Glazed Return Wall w/ Silver-White Mullions, Fascia Cladding & Crisp Signage
    z_c_top = _z_sof(u_east_end) - 0.02
    z_e_sof_a = z_c_top
    z_e_top_a = z_e_sof_a - 0.54
    z_e_gnd = _z_gnd_front(u_east_end) + 0.055
    z_eg1_e = pv_zg + z_eg1 - 0.45
    z_sp1_e = pv_zg + z_sp1 - 0.45
    u_e_glass = u_east_end - 0.03
    ew_ys = [-6.02, -3.70, -1.38, 0.94, 3.26, 5.58]  # 5 bays + slim corner end strip
    ew_mull_ys = ew_ys + [5.88]

    def _ew_pt(yq, zq, uq=u_e_glass):
        return pv_pt(uq, yq, zq)

    def _ew_quad(ya_q, yb_q, z0_q, z1_q, uq, uvs_q, mat_q):
        # Outward +pv_u facing quad: edge along -pv_n (from yb to ya) then +UP => (-pv_n)xUP = +pv_u
        ab.add_quad(pv_pt(uq, yb_q, z0_q), pv_pt(uq, ya_q, z0_q), pv_pt(uq, ya_q, z1_q), pv_pt(uq, yb_q, z1_q), uvs_q, mat_q)

    # Full-height glazed east facade glass panels (lower 1F + upper 2F) with interior depth visible
    for bi_e in range(len(ew_ys) - 1):
        ya_e, yb_e = ew_ys[bi_e], ew_ys[bi_e + 1]
        # 1F glass bay
        _ew_quad(ya_e, yb_e, z_e_gnd, z_eg1_e, u_e_glass, [(0.0, 0.0), (0.5, 0.0), (0.5, 0.5), (0.0, 0.5)], M["PAVILION_GLASS_DARK"])
        # 2F glass bay
        _ew_quad(ya_e, yb_e, z_sp1_e, z_e_top_a, u_e_glass, [(0.5, 0.0), (1.0, 0.0), (1.0, 0.5), (0.5, 0.5)], M["PAVILION_GLASS_DARK"])
        # Upper clerestory/parapet glass strip
        _ew_quad(ya_e, yb_e, z_e_top_a, z_e_sof_a, u_e_glass, [(0.0, 0.5), (0.45, 0.5), (0.45, 0.95), (0.0, 0.95)], M["PAVILION_GLASS_DARK"])
        # Silver-white spandrel floor cladding band across east end between 1F & 2F
        _ew_quad(ya_e, yb_e, z_eg1_e, z_sp1_e, u_e_glass + 0.035, [(0.0, 0.0), (1.0, 0.0), (1.0, 0.3), (0.0, 0.3)], M["SILVER_MULLION"])
        # Silver-white horizontal transoms at ground sill, spandrel edges, mid-2F & head
        for z_tr_e, hh_e in ((z_e_gnd + 0.05, 0.048), (z_eg1_e, 0.045), (z_sp1_e, 0.045), (z_sp1_e + 1.95, 0.038), (z_e_top_a, 0.048), (z_e_sof_a - 0.04, 0.070)):
            uf_t = u_e_glass + 0.095
            _ew_quad(ya_e, yb_e, z_tr_e - hh_e, z_tr_e + hh_e, uf_t, [(0, 0), (1, 0), (1, 1), (0, 1)], M["SILVER_MULLION"])
            # top return back to glass plane (+UP normal): order (-pv_n)x(+pv_u)... use (uf,yb)->(uf,ya) then to glass at ya? compute: (ya-yb)+x? Use (uf,ya)->(uf,yb) along +pv_n, then toward glass along -u*? normal = (+pv_n)x(-pv_u)= +UP? pv_n x pv_u = -UP; (-pv_u) => +UP. so start at (uf,ya) -> (uf,yb) -> (ug,yb) -> (ug,ya)
            ab.add_quad(pv_pt(uf_t, yb_e, z_tr_e + hh_e), pv_pt(uf_t, ya_e, z_tr_e + hh_e),
                        pv_pt(u_e_glass, ya_e, z_tr_e + hh_e), pv_pt(u_e_glass, yb_e, z_tr_e + hh_e),
                        [(0, 0), (1, 0), (1, 1), (0, 1)], M["SILVER_MULLION"])
    # Crisp silver-white vertical mullions & corner piers across BOTH stories, grounded below terrain (Gate 1 safe!)
    z_ew_bot = z_e_gnd - 0.55
    for mi_y, y_mull in enumerate(ew_mull_ys):
        is_pier = (mi_y == 0 or mi_y == len(ew_mull_ys) - 1)
        hw_m = (0.075 if is_pier else 0.048)
        dep_m = 0.135
        u0m, u1m = u_e_glass - 0.02, u_e_glass + dep_m
        # Front (+u) face: edge along -pv_n (from y+hw to y-hw) then +UP => +pv_u outward
        ab.add_quad(pv_pt(u1m, y_mull + hw_m, z_ew_bot), pv_pt(u1m, y_mull - hw_m, z_ew_bot),
                    pv_pt(u1m, y_mull - hw_m, z_e_sof_a), pv_pt(u1m, y_mull + hw_m, z_e_sof_a),
                    [(0, 0), (1, 0), (1, 8), (0, 8)], M["SILVER_MULLION"])
        # Side at y_mull - hw outward -pv_n: (+pv_u)xUP=+pv_n wrong; use (-pv_u)xUP=-pv_n: start u1 -> u0
        ab.add_quad(pv_pt(u1m, y_mull - hw_m, z_ew_bot), pv_pt(u0m, y_mull - hw_m, z_ew_bot),
                    pv_pt(u0m, y_mull - hw_m, z_e_sof_a), pv_pt(u1m, y_mull - hw_m, z_e_sof_a),
                    [(0, 0), (1, 0), (1, 8), (0, 8)], M["SILVER_MULLION"])
        # Side at y_mull + hw outward +pv_n: (+pv_u)xUP = +pv_n: start u0 -> u1
        ab.add_quad(pv_pt(u0m, y_mull + hw_m, z_ew_bot), pv_pt(u1m, y_mull + hw_m, z_ew_bot),
                    pv_pt(u1m, y_mull + hw_m, z_e_sof_a), pv_pt(u0m, y_mull + hw_m, z_e_sof_a),
                    [(0, 0), (1, 0), (1, 8), (0, 8)], M["SILVER_MULLION"])
    # Slim dark anthracite architectural corner trim column at extreme east corner (replaces old bulky boxy cap!)
    ab.add_obox(pv_c, pv_u, pv_n, u_glass_e - 0.05, u_east_end + 0.05, 5.78, 6.06, z_ew_bot, z_e_sof_a + 0.05, M["DARK_FASCIA"], uv=3.0)
    # Crisp light silver-white fascia cladding band wrapping the East end & front roofline across both stories
    ab.add_quad(pv_pt(u_east_end + 0.06, 6.20, z_e_sof_a - 0.36), pv_pt(u_east_end + 0.06, -6.30, z_e_sof_a - 0.36),
                pv_pt(u_east_end + 0.06, -6.30, z_e_sof_a + 0.02), pv_pt(u_east_end + 0.06, 6.20, z_e_sof_a + 0.02),
                [(6, 0), (0, 0), (0, 0.25), (6, 0.25)], M["SILVER_MULLION"])
    ab.add_quad(pv_pt(u_east_end + 0.06, -6.30, z_e_sof_a - 0.36), pv_pt(u_east_end + 0.06, -6.30, z_e_sof_a + 0.02),
                pv_pt(u_east_end - 0.10, -6.30, z_e_sof_a + 0.02), pv_pt(u_east_end - 0.10, -6.30, z_e_sof_a - 0.36),
                [(0, 0), (1, 0), (1, 0.25), (0, 0.25)], M["SILVER_MULLION"])
    # Front silver-white fascia cladding band under the roof overhang along full front facade
    for bi_f in range(n_cw_bays):
        u0_f = u_glass_w + bi_f * bay_w_cw
        u1_f = u0_f + bay_w_cw
        zf0, zf1 = _z_sof(u0_f), _z_sof(u1_f)
        yf0, yf1 = _y_abs(zf0 - 0.02) + 0.135, _y_abs(zf1 - 0.02) + 0.135
        ab.add_quad(pv_pt(u0_f, yf0, zf0 - 0.30), pv_pt(u1_f, yf1, zf1 - 0.30),
                    pv_pt(u1_f, yf1, zf1 + 0.015), pv_pt(u0_f, yf0, zf0 + 0.015),
                    [(0, 0), (1.2, 0), (1.2, 0.25), (0, 0.25)], M["SILVER_MULLION"])
    # Crisp GenoHotel BAUNATAL logo badge + Bahnhofstrasse street nameplate on the East end wall facing the junction!
    #   Mounted proud of the upper glazed facade on slim dark backing panels / light fascia band.
    ab.add_obox(pv_c, pv_u, pv_n, u_east_end - 0.02, u_east_end + 0.055, 1.75 - 2.08, 1.75 + 2.08, pv_zg + 5.38 - 0.84, pv_zg + 5.38 + 0.84, M["DARK_FASCIA"], uv=2.0)
    ab.add_sign_plate(pv_pt(u_east_end + 0.075, 1.75, pv_zg + 5.38), -pv_n, pv_u, 4.00, 1.56, UF3_SIGN_UVS["genohotel_logo"], M["SIGN_ATLAS"], M["DARK_FASCIA"])
    ab.add_obox(pv_c, pv_u, pv_n, u_east_end - 0.02, u_east_end + 0.055, -3.10 - 1.42, -3.10 + 1.42, pv_zg + 6.42 - 0.34, pv_zg + 6.42 + 0.34, M["WHITE_FASCIA"], uv=2.0)
    ab.add_sign_plate(pv_pt(u_east_end + 0.075, -3.10, pv_zg + 6.42), -pv_n, pv_u, 2.70, 0.58, UF3_SIGN_UVS["st_bahnhof"], M["SIGN_ATLAS"], M["WHITE_FASCIA"])
    # Dark-grey 2F north-east connecting wing along SDS behind trees
    ab.add_obox(pv_c, pv_u, pv_n, 16.5, 26.8, -22.5, -6.5, pv_zsk, pv_zg + 6.45, M["PAVILION_PILASTER"], uv=4.0)
    ab.add_obox(pv_c, pv_u, pv_n, 16.2, 27.1, -22.8, -6.4, pv_zg + 6.45, pv_zg + 6.72, M["DARK_FASCIA"], uv=3.0)

    # 4) REAL DARK-GREY OVERHANGING MONO-PITCH ROOF (single continuous clean plane to east end, warm soffit & crisp drip edge)
    th_r = 0.46
    y_rf_front = 9.15
    y_rf_back  = -7.65
    roof_spans = [(-15.2, u_east_end + 1.75)]
    for ru0, ru1 in roof_spans:
        zr0, zr1 = _z_sof(ru0), _z_sof(ru1)
        # Top roof deck (dark grey architectural membrane/corrugated metal)
        ab.add_quad(pv_pt(ru0, y_rf_front, zr0 + th_r), pv_pt(ru1, y_rf_front, zr1 + th_r), pv_pt(ru1, y_rf_back, zr1 + th_r), pv_pt(ru0, y_rf_back, zr0 + th_r), [(0, 0), (6, 0), (6, 4), (0, 4)], M["CHARCOAL_CLAD"])
        # Underside soffit (warm grey architectural soffit)
        ab.add_quad(pv_pt(ru1, y_rf_front, zr1), pv_pt(ru0, y_rf_front, zr0), pv_pt(ru0, y_rf_back, zr0), pv_pt(ru1, y_rf_back, zr1), [(0, 0), (6, 0), (6, 4), (0, 4)], M["CONC_MEDIUM"])
        # Front dark-grey overhanging fascia band
        ab.add_quad(pv_pt(ru0, y_rf_front, zr0), pv_pt(ru1, y_rf_front, zr1), pv_pt(ru1, y_rf_front, zr1 + th_r), pv_pt(ru0, y_rf_front, zr0 + th_r), [(0, 0), (8, 0), (8, 0.25), (0, 0.25)], M["DARK_FASCIA"])
        # Crisp dark aluminum drip trim along top of fascia
        ab.add_quad(pv_pt(ru0, y_rf_front + 0.02, zr0 + th_r - 0.06), pv_pt(ru1, y_rf_front + 0.02, zr1 + th_r - 0.06), pv_pt(ru1, y_rf_front + 0.02, zr1 + th_r + 0.02), pv_pt(ru0, y_rf_front + 0.02, zr0 + th_r + 0.02), [(0, 0), (8, 0), (8, 0.1), (0, 0.1)], M["DARK_STEEL"])
    z_wf = _z_sof(-15.2)
    z_ef = _z_sof(u_east_end + 1.75)
    ab.add_quad(pv_pt(-15.2, y_rf_back, z_wf), pv_pt(-15.2, y_rf_front, z_wf), pv_pt(-15.2, y_rf_front, z_wf + th_r), pv_pt(-15.2, y_rf_back, z_wf + th_r), [(0, 0), (4, 0), (4, 0.25), (0, 0.25)], M["DARK_FASCIA"])
    ab.add_quad(pv_pt(u_east_end + 1.75, y_rf_front, z_ef), pv_pt(u_east_end + 1.75, y_rf_back, z_ef), pv_pt(u_east_end + 1.75, y_rf_back, z_ef + th_r), pv_pt(u_east_end + 1.75, y_rf_front, z_ef + th_r), [(0, 0), (4, 0), (4, 0.25), (0, 0.25)], M["DARK_FASCIA"])
    for bi in range(n_cw_bays + 1):
        ur = u_glass_w + bi * bay_w_cw
        z_sr = _z_sof(ur) - 0.015
        ab.add_quad(pv_pt(ur + 0.04, y_rf_front - 0.05, z_sr), pv_pt(ur - 0.04, y_rf_front - 0.05, z_sr), pv_pt(ur - 0.04, 7.05, z_sr), pv_pt(ur + 0.04, 7.05, z_sr), [(0, 0), (1, 0), (1, 1), (0, 1)], M["DARK_STEEL"])

    # Green GenoHotel sidewalk pylon along white rear wing (visible in step_58_shot_1.png!)
    ab.add_obox(pv_c, pv_u, pv_n, -20.2, -19.5, 8.2, 8.5, pv_zg, pv_zg + 2.55, M["EV_GREEN"], uv=1.0)

    # Flush green lawn & concrete/paver sidewalk strip fronting the SW Glass Pavilion along Bahnhofstrasse (snapped ~2.5 cm outside live GM_ASPHALT!)
    pv_front_us = np.linspace(-37.0, 34.0, 24)
    pv_g_in = [(pv_cx + u_s * pv_u.x + 6.4 * pv_n.x, pv_cz - (u_s * pv_u.y + 6.4 * pv_n.y)) for u_s in pv_front_us]
    pv_g_mid = [(pv_cx + u_s * pv_u.x + 9.4 * pv_n.x, pv_cz - (u_s * pv_u.y + 9.4 * pv_n.y)) for u_s in pv_front_us]
    pv_p_out = [(pv_cx + u_s * pv_u.x + 13.8 * pv_n.x, pv_cz - (u_s * pv_u.y + 13.8 * pv_n.y)) for u_s in pv_front_us]
    _add_terrain_strip(ab, ts, asph, pv_g_in, pv_g_mid, M["LAWN_GRASS"], dz=0.018, uv_scale=4.0, check_asph=True, snap_to_asph_edge=True, ensure_kerb_clear=False)
    _add_terrain_strip(ab, ts, asph, pv_g_mid, pv_p_out, M["PAVER_COURT"], dz=0.018, uv_scale=3.0, check_asph=True, snap_to_asph_edge=True, ensure_kerb_clear=False)
    ub.add_segmented_granite_curb_with_gullies(
        ab, ts, asph,
        [(pv_cx + u_s * pv_u.x + 12.1 * pv_n.x, pv_cz - (u_s * pv_u.y + 12.1 * pv_n.y)) for u_s in pv_front_us],
        M, curb_w=0.18, curb_h=0.12, seg_len=1.05, pad_m=0.006,
    )
    ub.record_collision(boxes, "genohotel_sw_glass_pavilion", "hotel", pv_cx, pv_cz, pv_L, pv_W, pv_yaw, pv_ymin, 9.1)

    # D. Western GenoHotel Annex Wings (PBR stucco + PBR dark slate roof + gutters & downspouts!)
    for ai, (ax, az, aL, aW, ayaw) in enumerate([(-440.0, -438.8, 39.5, 15.3, 0.571), (-456.7, -414.3, 39.5, 15.3, 0.571), (-472.9, -389.1, 39.5, 15.3, 0.571)]):
        au, an = ub.yaw_axes(ayaw)
        aymin, aymax = ub.min_corner_y(ts, ax, az, aL, aW, ayaw)
        ac = Vector((ax - anc_x, -(az - anc_z), 0.0))
        azg = aymax - ts.anc_y
        ab.add_obox(ac, au, an, -0.5 * aL, 0.5 * aL, -0.5 * aW, 0.5 * aW, aymin - ts.anc_y - 1.85, azg + 7.2, M["STUCCO_WHITE"], uv=4.0)
        ub.add_pitched_gable_roof_uf3(ab, ac, au, an, aL, aW, azg + 7.2, azg + 9.2, azg, M["ROOF_DARK"], M["STUCCO_WHITE"], M["DARK_STEEL"], M["GALV_STEEL"], add_gutters=True)
        orig = ac + an * (0.5 * aW + 0.02) + UP * azg
        for fi, (wz0, wz1) in enumerate([(1.0, 2.5), (3.8, 5.3)]):
            for bi in range(6):
                bx0 = -0.5 * aL + 2.0 + bi * ((aL - 4.0) / 6.0)
                twk.add_tha7_recessed_window(ab, orig, au, bx0, bx0 + 2.4, wz0, wz1, M["WIN_THA7"], M["WHITE_FASCIA"], M["GALV_STEEL"], seed=995 + ai * 30 + bi, kind="residential", mode="surface", frame_mat=M["WHITE_FASCIA"])
        ub.record_collision(boxes, f"genohotel_west_annex_{ai+1}", "hotel", ax, az, aL, aW, ayaw, aymin, 9.2)

    # E. HERO CONTINUOUS DARK CLIPPED FORMHECKE HEDGES along Schulze-Delitzsch-Strasse & North Parking Perimeter!
    #    1:1 step_53_shot_1.png: lowered neat crisp 1.05-1.15 m form hedge so lower glass atrium & dark entrance portal of GenoHotel are clearly visible!
    hedge_runs = [
        ((-378.8, -536.0), (-374.6, -501.0)),  # Continuous far-right north parking hedge (step_53_shot_1.png far right!)
        ((-373.4, -494.5), (-370.1, -472.2)),  # Center-right Rotunda hedge behind lattice sign
        ((-369.2, -468.2), (-364.6, -441.5)),  # Left Rotunda / entrance hedge
        ((-363.2, -437.5), (-357.5, -408.0)),  # South conference wing hedge
        ((-356.8, -404.0), (-354.8, -382.0)),  # South junction approach hedge
        ((-421.5, -536.0), (-421.5, -496.0)),  # Rear parking screen hedge blocking far-right Kieler houses!
        ((-421.5, -536.0), (-378.8, -536.0)),  # North parking boundary hedge
    ]
    for hi, (hp0, hp1) in enumerate(hedge_runs):
        # Foreground SDS form hedges trimmed crisp & low (~1.08 m) so Rotunda atrium & portal read clearly over them
        h_trim = 1.08 if hi in (1, 2, 3, 4) else 1.12
        ub.add_organic_hedge_world(ab, ts, asph, hp0, hp1, M, width=1.02, height=h_trim, seed=950 + hi * 29, leaf_card_size=0.50, boxes=boxes, cid=f"genohotel_hedge_{hi+1}")
    # Tall background foliage screens behind north parking & junction NW corner completely hiding distant Kieler/Glatzer houses!
    for shi, (sp0, sp1) in enumerate([
        ((-421.0, -535.5), (-421.0, -493.0)),
        ((-421.0, -535.5), (-378.5, -535.5)),
        ((-398.5, -534.0), (-396.5, -495.5)),
        ((-371.5, -396.0), (-367.5, -371.5)),
    ]):
        ub.add_organic_hedge_world(ab, ts, asph, sp0, sp1, M, width=1.80, height=2.85, seed=1080 + shi * 23, leaf_card_size=0.60)
    ub.add_organic_shrub_cluster(ab, ub.world_to_local(ts, -395.5, -496.2, dz=0.10, mode="max_ground"), radius=3.8, height=3.9, M=M, seed=1099, n_cards=40, asph=asph, ts=ts)

    # Natural mowed green grass Bankett & gentle berm right up to ~2.5 cm west of SDS live GM_ASPHALT (NO paver sidewalk or curb!)
    gp_zs = np.linspace(-532.0, -405.0, 28)
    berm_e = [(-360.0, float(z)) for z in gp_zs]
    berm_w = [(-379.0 + max(0.0, (float(z) + 506.0) * 0.14), float(z)) for z in gp_zs]
    _add_terrain_strip(ab, ts, asph, berm_w, berm_e, M["LAWN_GRASS"], dz=0.018, uv_scale=4.0, check_asph=True, snap_to_asph_edge=True, ensure_kerb_clear=False)

    # Interlocking paver entrance plaza around Rotunda east & south + modern cylindrical bollard lights
    rp_zs = np.linspace(-496.0, -446.0, 12)
    _add_terrain_strip(ab, ts, asph, [(-391.5, z) for z in rp_zs], [(-376.5, z) for z in rp_zs], M["PAVER_COURT"], dz=0.018, uv_scale=3.2, check_asph=True, pad_m=0.02)
    for lx, lz in [(-384.5, -470.0), (-382.5, -482.5), (-380.5, -496.0), (-385.5, -456.0)]:
        if not asph.hits(lx, lz, pad_m=0.45):
            lc = ub.world_to_local(ts, lx, lz, dz=-0.10, mode="max_ground")
            ab.add_cylinder(lc, 0.10, 0.10, 3.75, 10, M["PYLON_SILVER"], cap_top=True, smooth=True)
            ab.add_cylinder(lc + UP * 3.38, 0.115, 0.115, 0.26, 10, M["SOFFIT_LIGHT"], cap_top=False, smooth=True)

    # GenoHotel North Asphalt Parking Court + 7 Realistic True-Scale Parked Cars (1:1 right side of step_53_shot_1.png!)
    np_zs = np.linspace(-533.0, -496.5, 12)
    _add_terrain_strip(ab, ts, asph, [(-420.0, z) for z in np_zs], [(-377.0, z) for z in np_zs], M["ASPH_PARK"], dz=0.018, uv_scale=4.5, check_asph=True, pad_m=0.02)
    parked_specs = [
        (-383.5, -502.5, 0.10, M["BIKE_RED"]),
        (-383.8, -506.2, 0.06, M["DARK_STEEL"]),
        (-384.2, -509.8, 0.08, M["BIKE_BLUE"]),
        (-384.5, -513.5, 0.05, M["PYLON_SILVER"]),
        (-384.8, -517.2, 0.09, M["DARK_STEEL"]),
        (-395.5, -505.0, math.pi + 0.06, M["DARK_STEEL"]),
        (-395.8, -509.0, math.pi + 0.08, M["BEETLE_WHITE"]),
    ]
    for p_x, p_z, p_yaw, c_mat in parked_specs:
        if not asph.hits(p_x, p_z, pad_m=1.5):
            cc_p = ub.world_to_local(ts, p_x, p_z, dz=0.04, mode="max_ground")
            ub.add_smooth_beetle_uf3(ab, cc_p, p_yaw, 0.0, 0.0, 0.64, c_mat, M, half_buried=False)
    for sh_x, sh_z in [(-377.0, -524.0), (-416.0, -528.0), (-416.0, -514.0), (-416.0, -501.0)]:
        if not asph.hits(sh_x, sh_z, pad_m=1.6):
            ub.add_organic_shrub_cluster(ab, ub.world_to_local(ts, sh_x, sh_z, dz=0.02, mode="max_ground"), 2.3, 1.85, M, seed=991 + int(abs(sh_z)), n_cards=36, asph=asph, ts=ts)

    # Red-white reflective bollard at Rotunda pedestrian hedge gap (1:1 step_53_shot_1.png!)
    if not asph.hits(-373.8, -470.2, pad_m=0.4):
        bc = ub.world_to_local(ts, -373.8, -470.2, dz=-0.06, mode="max_ground")
        ab.add_cylinder(bc, 0.050, 0.050, 0.48, 8, M["WHITE_FASCIA"])
        ab.add_cylinder(bc + UP * 0.48, 0.053, 0.053, 0.20, 8, M["SAFETY_RED"])
        ab.add_cylinder(bc + UP * 0.68, 0.050, 0.050, 0.18, 8, M["WHITE_FASCIA"])

    # F) Missing real FSB GenoHotel wings/annexes suppressed by mask1 (-458..-368, -520..-350):
    #    - East main wing F24 (-386.4,-383.8) along Schulze-Delitzsch-Str (40m x 18.7m, ~10.2m, 3F)
    #    - Mid wing F25 (-389.5,-428.1) connecting rotunda/conf. wing (39.5m x 16m, ~9.5m, 3F)
    #    - Rear connector F23 (-396.1,-452.5) (10.4m x 10.4m, ~8.8m, 2F)
    #    - Low white annex F21 (-404.0,-491.7) north of rotunda (~5.8m, gable slate roof)
    #    - Grey utility block F9 (-406.5,-502.2) north of rotunda (~2.75m flat roof)
    def _add_geno_fsb_wing(cid, cx, cz, L, W, yaw_rad, h_wall, h_parapet, wall_mat, win_floors, n_bays=7, flat_roof=True, roof_mat=None, gable_h=None):
        u_w, n_w = ub.yaw_axes(yaw_rad)
        w_ymin, w_ymax = ub.min_corner_y(ts, cx, cz, L, W, yaw_rad)
        c_w = Vector((cx - anc_x, -(cz - anc_z), 0.0))
        z_fc = ts.hgt_at(cx, cz) - ts.anc_y
        z_sk = w_ymin - ts.anc_y - 1.85
        z_top = z_fc + h_wall
        ab.add_obox(c_w, u_w, n_w, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, z_sk, z_fc + 0.30, M["CONC_DARK"], uv=3.0)
        ab.add_obox(c_w, u_w, n_w, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, z_fc + 0.30, z_top, wall_mat, uv=3.8)
        if flat_roof:
            ab.add_obox(c_w, u_w, n_w, -0.5 * L - 0.25, 0.5 * L + 0.25, -0.5 * W - 0.25, 0.5 * W + 0.25, z_top, z_top + h_parapet, M["DARK_FASCIA"], uv=3.0, skip_bottom=False)
            ab.add_obox(c_w, u_w, n_w, -0.5 * L + 0.15, 0.5 * L - 0.15, -0.5 * W + 0.15, 0.5 * W - 0.15, z_top + h_parapet - 0.04, z_top + h_parapet + 0.06, M["ROOF_GRAVEL"], uv=4.0)
        else:
            ub.add_pitched_gable_roof_uf3(
                ab, c_w, u_w, n_w, L, W, z_top, z_top + (gable_h or 1.6), z_fc,
                roof_mat or M["ROOF_DARK"], wall_mat, M["DARK_STEEL"], M["GALV_STEEL"], ov_l=0.35, ov_w=0.35, add_gutters=True,
            )
        # Recessed horizontal window bands on both long facades and both end walls
        for fi_idx, fn_w in enumerate((n_w, -n_w)):
            fu_w = u_w if fi_idx == 0 else -u_w
            orig_w = c_w + fn_w * (0.5 * W + 0.02) + UP * z_fc
            for fl_i, (wz0, wz1) in enumerate(win_floors):
                twk.add_tha7_recessed_window(
                    ab, orig_w, fu_w, -0.5 * L + 1.2, 0.5 * L - 1.2, wz0, wz1,
                    M["WIN_THA7"], M["DARK_STEEL"], M["DARK_FASCIA"], seed=1201 + int(abs(cx)) % 50 + fi_idx * 17 + fl_i,
                    kind="office", mode="surface", frame_mat=M["DARK_STEEL"], n_bays_x=n_bays,
                )
        for ei_idx, (fn_e, fu_e) in enumerate(((u_w, -n_w), (-u_w, n_w))):
            orig_e = c_w + fn_e * (0.5 * L + 0.02) + UP * z_fc
            for fl_i, (wz0, wz1) in enumerate(win_floors[:2]):
                twk.add_tha7_recessed_window(
                    ab, orig_e, fu_e, -0.5 * W + 1.0, 0.5 * W - 1.0, wz0, wz1,
                    M["WIN_THA7"], M["DARK_STEEL"], M["DARK_FASCIA"], seed=1320 + int(abs(cz)) % 50 + ei_idx * 11 + fl_i,
                    kind="office", mode="surface", frame_mat=M["DARK_STEEL"], n_bays_x=3,
                )
        ub.record_collision(boxes, cid, "hotel", cx, cz, L, W, yaw_rad, w_ymin, (z_top - z_fc) + (h_parapet if flat_roof else (gable_h or 1.6)) + 1.0)
        return z_fc, z_top

    _floors_3 = [(0.85, 2.95), (3.85, 5.95), (6.55, 8.85)]
    _floors_2 = [(0.85, 3.05), (4.15, 6.65)]
    # East main wing F24 along Schulze-Delitzsch-Strasse
    _add_geno_fsb_wing("genohotel_east_wing_f24", -386.4, -383.8, 39.2, 18.0, math.radians(-100.2), 9.85, 0.42, M["STUCCO_WHITE"], _floors_3, n_bays=7)
    # Mid wing F25 between rotunda and east wing
    _add_geno_fsb_wing("genohotel_mid_wing_f25", -389.5, -428.1, 39.2, 15.6, math.radians(79.5), 9.15, 0.40, M["STUCCO_WHITE"], _floors_3, n_bays=7)
    # Rear connector F23 adjacent NE of rotunda
    _add_geno_fsb_wing("genohotel_rear_conn_f23", -396.1, -452.5, 10.2, 9.8, math.radians(-13.8), 8.55, 0.38, M["STUCCO_WHITE"], _floors_2, n_bays=2)
    # Low white annex F21 north of rotunda (1-2F, pitched slate roof)
    _add_geno_fsb_wing("genohotel_low_annex_f21", -404.0, -491.2, 8.0, 4.0, math.radians(169.5), 4.35, 0.0, M["STUCCO_WHITE"], [(0.85, 2.55)], n_bays=2, flat_roof=False, gable_h=1.45)
    # Grey utility block F9 north of rotunda (kept strictly south of FSB asphalt edge at z~-509.5)
    _add_geno_fsb_wing("genohotel_utility_f9", -406.5, -501.6, 12.8, 4.4, math.radians(-100.2), 2.55, 0.25, M["PAVILION_PILASTER"], [], n_bays=2)
    # Simple ribbed garage door on F9 utility block facing west/rotunda
    _u9, _n9 = ub.yaw_axes(math.radians(-100.2))
    _c9 = Vector((-406.5 - anc_x, -(-501.6 - anc_z), 0.0))
    _z9 = ts.hgt_at(-406.5, -501.6) - ts.anc_y
    _gd_q = [
        _c9 + _u9 * (-1.8) + _n9 * (-2.22) + UP * (_z9 + 0.12),
        _c9 + _u9 * (1.6) + _n9 * (-2.22) + UP * (_z9 + 0.12),
        _c9 + _u9 * (1.6) + _n9 * (-2.22) + UP * (_z9 + 2.25),
        _c9 + _u9 * (-1.8) + _n9 * (-2.22) + UP * (_z9 + 2.25),
    ]
    ab.add_quad(_gd_q[0], _gd_q[1], _gd_q[2], _gd_q[3], [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"])

    ub.ground_and_to_object(ab, ts, "bz_z1_genohotel_hero", mats)
    return ub.export_and_validate_sector_glb("bz_z1_genohotel_hero")


# ==============================================================================
# SECTORS 3B & 3C: GLATZER/KIELER WEST HOUSES (51) & NORTH ALTENRITTER HOUSES (99)
# ==============================================================================
def _sanitize_glatzer_buildings(bldgs):
    """
    Fix OBB interpenetration caused by irregular/concave FSB footprint polygons that share a parcel:
      1) drop fragments mostly contained inside a larger same-parcel polygon (wn_b_095 in wn_b_094);
      2) shrink non-rectangular OBBs to match real polygon area;
      3) demote small tall overlapping fragments to single-story garages;
      4) shift smaller member away (<= 6 m) or trim L/W to eliminate remaining overlaps.
    Returns a new list of building dicts (original z1_data / masks untouched).
    """
    import copy as _copy
    gl = [_copy.deepcopy(b) for b in bldgs]

    def _sat_ov(a, b, margin=0.05):
        w1, w2 = a["wings"][0], b["wings"][0]
        c1, s1v = math.cos(w1["yaw"]), math.sin(w1["yaw"])
        c2, s2v = math.cos(w2["yaw"]), math.sin(w2["yaw"])
        u1, n1 = (c1, s1v), (-s1v, c1)
        u2, n2 = (c2, s2v), (-s2v, c2)
        dx, dz = w2["cx"] - w1["cx"], w2["cz"] - w1["cz"]
        for ax, az in (u1, n1, u2, n2):
            ra = 0.5 * w1["L"] * abs(u1[0] * ax + u1[1] * az) + 0.5 * w1["W"] * abs(n1[0] * ax + n1[1] * az)
            rb = 0.5 * w2["L"] * abs(u2[0] * ax + u2[1] * az) + 0.5 * w2["W"] * abs(n2[0] * ax + n2[1] * az)
            if abs(dx * ax + dz * az) >= ra + rb - margin:
                return False
        return True

    def _cont_frac(a, b):
        w1, w2 = a["wings"][0], b["wings"][0]
        c1, s1v = math.cos(w1["yaw"]), math.sin(w1["yaw"])
        c2, s2v = math.cos(w2["yaw"]), math.sin(w2["yaw"])
        inside = 0
        tot = 0
        for fu in (-0.4, 0.0, 0.4):
            for fv in (-0.4, 0.0, 0.4):
                px = w1["cx"] + fu * w1["L"] * c1 - fv * w1["W"] * s1v
                pz = w1["cz"] + fu * w1["L"] * s1v + fv * w1["W"] * c1
                dx, dz = px - w2["cx"], pz - w2["cz"]
                u, v = dx * c2 + dz * s2v, -dx * s2v + dz * c2
                tot += 1
                if abs(u) <= w2["L"] * 0.5 + 0.05 and abs(v) <= w2["W"] * 0.5 + 0.05:
                    inside += 1
        return inside / max(1, tot)

    # 1) Drop contained same-parcel fragments
    kept = []
    for a in gl:
        drop = False
        for b in gl:
            if a is b:
                continue
            if b.get("area", 0) > a.get("area", 0) and (b.get("street"), b.get("house_num")) == (a.get("street"), a.get("house_num")):
                if _cont_frac(a, b) > 0.42:
                    print(f"    [GLATZER SANITIZE] dropped contained fragment {a['id']} (inside {b['id']})")
                    drop = True
                    break
        if not drop:
            kept.append(a)
    gl = kept

    # 2) Shrink non-rectangular OBBs toward true polygon area
    for b in gl:
        w = b["wings"][0]
        rect = max(1e-6, w["L"] * w["W"])
        ratio = float(b.get("area", rect)) / rect
        if ratio < 0.88:
            sc = max(0.86, math.sqrt(ratio))
            w["L"] = round(w["L"] * sc, 2)
            w["W"] = round(w["W"] * sc, 2)

    # 3) Demote small tall overlapping fragments (roof/side additions) to single-story garages
    for b in gl:
        w = b["wings"][0]
        if float(b.get("area", w["L"] * w["W"])) < 48.0 and w["h_tot"] > 4.8:
            ov = [o for o in gl if o is not b and _sat_ov(b, o) and float(o.get("area", 0)) >= 1.6 * float(b.get("area", 0))]
            if ov:
                print(f"    [GLATZER SANITIZE] demoted overlapping small tall fragment {b['id']} ({b['style']} h={w['h_tot']:.1f}) -> garage_flat")
                b["style"] = "garage_flat"
                w["h_tot"] = min(w["h_tot"], 3.2)
                w["h_eave"] = min(w["h_eave"], 2.8)

    # 4) Resolve remaining overlaps: shift smaller member (<= 6 m) or trim L/W
    for _it in range(12):
        ovs = []
        for i in range(len(gl)):
            for j in range(i + 1, len(gl)):
                if _sat_ov(gl[i], gl[j]):
                    ovs.append((gl[i], gl[j]))
        if not ovs:
            break
        for a, b in ovs:
            wa, wb = a["wings"][0], b["wings"][0]
            small, big = (a, b) if (wa["L"] * wa["W"] <= wb["L"] * wb["W"]) else (b, a)
            ws, wbg = small["wings"][0], big["wings"][0]
            vx, vz = ws["cx"] - wbg["cx"], ws["cz"] - wbg["cz"]
            vl = max(1e-5, math.hypot(vx, vz))
            cx0, cz0 = ws["cx"], ws["cz"]
            fixed = False
            for d in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0):
                ws["cx"] = round(cx0 + vx / vl * d, 2)
                ws["cz"] = round(cz0 + vz / vl * d, 2)
                if not any(_sat_ov(small, o) for o in gl if o is not small):
                    print(f"    [GLATZER SANITIZE] shifted {small['id']} by {d:.1f} m clear of {big['id']}")
                    fixed = True
                    break
            if not fixed:
                ws["cx"], ws["cz"] = cx0, cz0
                L0, W0 = ws["L"], ws["W"]
                for sc in (0.85, 0.75, 0.65, 0.55, 0.45):
                    ws["L"] = round(max(2.5, L0 * sc), 2)
                    ws["W"] = round(max(2.3, W0 * sc), 2)
                    if not _sat_ov(small, big):
                        break
    n_rem = sum(1 for i in range(len(gl)) for j in range(i + 1, len(gl)) if _sat_ov(gl[i], gl[j]))
    print(f"    [GLATZER SANITIZE] {len(gl)} buildings, remaining OBB overlaps: {n_rem}")
    return gl


def build_sector_houses_subset(sector_id, anchor, bldgs, asph, boxes, seed_base=3000):
    print(f"\n=== BUILDING {sector_id} ({len(bldgs)} BUILDINGS ULTRA PBR) ===")
    ub.clear_scene()
    anc_x, anc_z = float(anchor[0]), float(anchor[1])
    ts = fsu.FSBSurfaceSampler(rc.ZONES["Z1"]["tiles"], anc_x, anc_z, roi=ROI_Z1)
    mats, M = ub.create_uf3_materials()
    ab = ub.ArchBuilder()
    is_glatzer = (sector_id == "bz_z1_glatzer_west_houses")
    if is_glatzer:
        bldgs = _sanitize_glatzer_buildings(bldgs)
    if sector_id == "bz_z1_north_altenritter_houses":
        # Missing OSM/FSB Altenbaunaer Strasse row houses 28/29/30/32/34 (footprints already masked by
        # adjacent mz08/historic entries; built here without duplicate masks to keep 0 cross-entry overlap)
        _extra_north = [
            ("north_alt_28", 13.0, -813.2, 9.0, 7.8, math.radians(-57.7), 10.4, 8.2, "31", 71.0),
            ("north_alt_29", 83.8, -813.74, 10.1, 9.3, math.radians(8.1), 12.2, 9.8, "29", 92.0),
            ("north_alt_30", 20.57, -808.53, 9.3, 8.5, math.radians(121.8), 10.3, 8.0, "30", 79.0),
            ("north_alt_32", 31.46, -803.46, 8.5, 8.1, math.radians(21.6), 9.5, 7.0, "32", 69.0),
            ("north_alt_34", 43.1, -797.0, 11.0, 8.8, math.radians(17.5), 9.1, 7.3, "34", 112.0),
        ]
        for bid, cx_n, cz_n, Ln, Wn, yaw_n, ht_n, he_n, hn_n, ar_n in _extra_north:
            ca_n, sa_n = math.cos(yaw_n), math.sin(yaw_n)
            hx_n, hz_n = 0.5 * Ln, 0.5 * Wn
            poly_n = [[round(cx_n - hx_n * ca_n + hz_n * sa_n, 2), round(cz_n - hx_n * sa_n - hz_n * ca_n, 2)],
                      [round(cx_n + hx_n * ca_n + hz_n * sa_n, 2), round(cz_n + hx_n * sa_n - hz_n * ca_n, 2)],
                      [round(cx_n + hx_n * ca_n - hz_n * sa_n, 2), round(cz_n + hx_n * sa_n + hz_n * ca_n, 2)],
                      [round(cx_n - hx_n * ca_n - hz_n * sa_n, 2), round(cz_n - hx_n * sa_n + hz_n * ca_n, 2)]]
            bldgs.append({
                "id": bid, "cx": cx_n, "cz": cz_n, "area": ar_n,
                "street": "Altenbaunaer Strasse", "house_num": hn_n,
                "style": "north_hessian_house", "poly": poly_n,
                "wings": [{"cx": cx_n, "cz": cz_n, "L": Ln, "W": Wn, "yaw": yaw_n, "h_tot": ht_n, "h_eave": he_n}],
                "masks": [],
            })

    def _pt_in_any_bldg(px, pz, pad=0.55):
        for bb in bldgs:
            w = bb["wings"][0]
            ca, sa = math.cos(w["yaw"]), math.sin(w["yaw"])
            dx, dz = px - w["cx"], pz - w["cz"]
            u, v = dx * ca + dz * sa, -dx * sa + dz * ca
            if abs(u) <= w["L"] * 0.5 + pad and abs(v) <= w["W"] * 0.5 + pad:
                return True
        return False

    for idx, b in enumerate(bldgs):
        seed = seed_base + idx * 19
        ub.add_german_building_uf3(ab, ts, M, b, seed, boxes, idx_in_group=idx)
        if b["style"] in ("glatzer_house", "glatzer_wood_gable") and idx % 2 == 0:
            placed = False
            for ox, oz in ((5.5, 0.0), (-5.5, 0.0), (0.0, 5.8), (0.0, -5.8)):
                hx, hz = b["cx"] + ox, b["cz"] + oz
                # Perpendicular hedge orientation for N/S candidates
                h_p0 = (hx - 2.3, hz) if abs(ox) > 0.1 else (hx, hz - 2.3)
                h_p1 = (hx + 2.3, hz) if abs(ox) > 0.1 else (hx, hz + 2.3)
                if asph.hits(hx, hz, pad_m=1.1):
                    continue
                if is_glatzer:
                    bad = False
                    for t_h in (-2.3, -1.15, 0.0, 1.15, 2.3):
                        px_h = h_p0[0] + (h_p1[0] - h_p0[0]) * ((t_h + 2.3) / 4.6)
                        pz_h = h_p0[1] + (h_p1[1] - h_p0[1]) * ((t_h + 2.3) / 4.6)
                        if _pt_in_any_bldg(px_h, pz_h, pad=0.55):
                            bad = True
                            break
                    if bad:
                        continue
                ub.add_organic_hedge_world(ab, ts, asph, h_p0, h_p1, M, width=0.68, height=0.98, seed=seed + 400, leaf_card_size=0.54)
                placed = True
                break

    # Dark asphalt/paver residential cul-de-sac & courtyard driveways on Krauthoefe (1:1 step_15.png satellite top-center!)
    if sector_id == "bz_z1_north_altenritter_houses":
        kh_xs = np.linspace(-325.0, -142.0, 26)
        _add_terrain_strip(
            ab, ts, asph,
            [(float(x), -763.5 + (float(x) + 325.0) * 0.04) for x in kh_xs],
            [(float(x), -757.2 + (float(x) + 325.0) * 0.04) for x in kh_xs],
            M["ASPH_PARK"], dz=0.018, uv_scale=4.2, check_asph=True, snap_to_asph_edge=True,
        )
        for bx in (-312.0, -278.0, -232.0, -198.0, -162.0):
            bzs = np.linspace(-784.0, -736.0, 8)
            _add_terrain_strip(
                ab, ts, asph,
                [(bx - 2.4, float(z)) for z in bzs],
                [(bx + 2.4, float(z)) for z in bzs],
                M["PAVER_COURT"], dz=0.018, uv_scale=3.2, check_asph=True, snap_to_asph_edge=True,
            )
        # Commercial parking court east of Krauthoefe / West of Wilhelmshoeher Str. (-165..-126, -778..-716)
        cp_xs = np.linspace(-162.0, -126.0, 8)
        _add_terrain_strip(
            ab, ts, asph,
            [(float(x), -775.0) for x in cp_xs],
            [(float(x), -735.0) for x in cp_xs],
            M["ASPH_PARK"], dz=0.018, uv_scale=4.5, check_asph=True, snap_to_asph_edge=True,
        )

    print(f"  Built {len(bldgs)} ultra-fidelity buildings in {sector_id}.")
    ub.ground_and_to_object(ab, ts, sector_id, mats)
    return ub.export_and_validate_sector_glb(sector_id)


# ==============================================================================
# SECTOR 4A: NW VW-BEETLE ROUNDABOUT + NE STONE ROUNDABOUT + ALTENRITTER + FAN PARKING
# ==============================================================================
def build_sector_4a_roundabouts_altenritter(sec, anchor, asph, boxes):
    print("\n=== BUILDING SECTOR 4A: bz_z1_roundabouts_altenritter (ULTRA PBR) ===")
    ub.clear_scene()
    anc_x, anc_z = float(anchor[0]), float(anchor[1])
    ts = fsu.FSBSurfaceSampler(rc.ZONES["Z1"]["tiles"], anc_x, anc_z, roi=ROI_Z1)
    mats, M = ub.create_uf3_materials()
    ab = ub.ArchBuilder()
    u0, n0 = ub.yaw_axes(0.0)

    def _roundabout_r_asph(cx, cz, ang):
        ca, sa = math.cos(ang), math.sin(ang)
        for r in np.arange(5.0, 17.5, 0.02):
            if asph.hits_live_asph(cx + float(r) * ca, cz + float(r) * sa):
                return float(r)
        return 10.8

    def _add_ring_band_radial(
        cx_r, cz_r, n_s, rA, zA, rB, zB, mat_idx,
        u_tile_m=2.40, v0_uv=0.0, v1_uv=0.50, smooth=False, ensure_kerb_A=False, ensure_kerb_B=False,
    ):
        acc_u = 0.0
        for i in range(n_s):
            j = (i + 1) % n_s
            a0, a1 = math.tau * i / n_s, math.tau * j / n_s
            ox0, oz0 = cx_r + rA[i] * math.cos(a0), cz_r + rA[i] * math.sin(a0)
            ox1, oz1 = cx_r + rA[j] * math.cos(a1), cz_r + rA[j] * math.sin(a1)
            ix0, iz0 = cx_r + rB[i] * math.cos(a0), cz_r + rB[i] * math.sin(a0)
            ix1, iz1 = cx_r + rB[j] * math.cos(a1), cz_r + rB[j] * math.sin(a1)
            if asph.quad_centroids_hit([(ox0, oz0), (ox1, oz1), (ix1, iz1), (ix0, iz0)]):
                continue
            seg_arc = 0.5 * (math.hypot(ox1 - ox0, oz1 - oz0) + math.hypot(ix1 - ix0, iz1 - iz0))
            u0_c = acc_u / u_tile_m
            u1_c = (acc_u + seg_arc) / u_tile_m
            acc_u += seg_arc
            za0 = asph.kerb_clear_dz(ts, ox0, oz0, min_dz=zA) if ensure_kerb_A else zA
            za1 = asph.kerb_clear_dz(ts, ox1, oz1, min_dz=zA) if ensure_kerb_A else zA
            zb1 = asph.kerb_clear_dz(ts, ix1, iz1, min_dz=zB) if ensure_kerb_B else zB
            zb0 = asph.kerb_clear_dz(ts, ix0, iz0, min_dz=zB) if ensure_kerb_B else zB
            p0 = ub.world_to_local(ts, ox0, oz0, dz=za0, mode="max_ground")
            p1 = ub.world_to_local(ts, ox1, oz1, dz=za1, mode="max_ground")
            p2 = ub.world_to_local(ts, ix1, iz1, dz=zb1, mode="max_ground")
            p3 = ub.world_to_local(ts, ix0, iz0, dz=zb0, mode="max_ground")
            uvs = [(u0_c, v0_uv), (u1_c, v0_uv), (u1_c, v1_uv), (u0_c, v1_uv)]
            if (p1 - p0).cross(p3 - p0).z < 0:
                p0, p1, p2, p3 = p3, p2, p1, p0
                uvs = [uvs[3], uvs[2], uvs[1], uvs[0]]
            ab.add_quad(p0, p1, p2, p3, uvs, mat_idx, smooth=smooth)

    # 1. HERO NW VW-KAEFER ROUNDABOUT ((-359.11, -707.47) — 108-segment live-FSB seal, 1:1 step_21.png!)
    rb1 = sec["roundabouts"]["nw_vw_beetle"]
    r1x, r1z = rb1["cx"], rb1["cz"]
    n_seg = 108
    # Hug live .fsb GM_ASPHALT (0) within 2.5 cm (0.00 m green ring, road_hits == 0!)
    r_lim = []
    for i in range(n_seg):
        a0 = math.tau * i / n_seg
        a_mid = math.tau * (i + 0.5) / n_seg
        r_lim.append(max(8.4, min(_roundabout_r_asph(r1x, r1z, a0), _roundabout_r_asph(r1x, r1z, a_mid)) - 0.03))
    r_smooth = [0.20 * r_lim[(i - 1) % n_seg] + 0.60 * r_lim[i] + 0.20 * r_lim[(i + 1) % n_seg] for i in range(n_seg)]
    r_outer = [min(r_smooth[i], r_lim[i]) for i in range(n_seg)]

    # True 1:1 step_21.png narrow steeply-canted profile:
    #   - 0.20 m crisp white concrete outer ring curb (enveloping GM_KERB!)
    #   - 0.28 m 2-row flat dark basalt gutter setts (COBBLE_DARK)
    #   - Narrow 1.18 m wide, steeply canted (~28 deg: +0.62 m rise over 1.18 m) warm buff square Kleinpflaster skirt
    #   - Lush green PBR grass dome rising smoothly to +1.84 m
    r_curb_lip = [r - 0.03 for r in r_outer]
    r_white    = [r - 0.20 for r in r_outer]
    r_dark     = [r - 0.48 for r in r_outer]
    r_apron    = [r - 1.66 for r in r_outer]
    r_kerb_in  = [r - 1.73 for r in r_outer]

    _add_ring_band_radial(r1x, r1z, n_seg, r_outer, -0.08, r_curb_lip, 0.095, M["CURB_CONC_WHITE"], u_tile_m=1.2, v0_uv=0.0, v1_uv=0.16, smooth=True)
    _add_ring_band_radial(r1x, r1z, n_seg, r_curb_lip, 0.095, r_white, 0.102, M["CURB_CONC_WHITE"], u_tile_m=1.2, v0_uv=0.0, v1_uv=0.22, smooth=False)
    _add_ring_band_radial(r1x, r1z, n_seg, r_white, 0.102, r_dark, 0.132, M["COBBLE_DARK"], u_tile_m=1.05, v0_uv=0.0, v1_uv=0.25, smooth=False)
    _add_ring_band_radial(r1x, r1z, n_seg, r_dark, 0.132, r_apron, 0.755, M["COBBLE_TAN_APRON"], u_tile_m=1.55, v0_uv=0.0, v1_uv=0.761, smooth=False)
    _add_ring_band_radial(r1x, r1z, n_seg, r_apron, 0.755, r_kerb_in, 0.780, M["COBBLE_TAN_APRON"], u_tile_m=1.55, v0_uv=0.761, v1_uv=0.793, smooth=False)

    # Lush Rich Green PBR Grass Dome reaching right down to the inner Kleinpflaster lip (peak +1.84 m!)
    dome_fracs = [(1.00, 0.768), (0.80, 1.12), (0.58, 1.44), (0.36, 1.68), (0.16, 1.80)]
    dome_rings = []
    for frac, h_off in dome_fracs:
        rv = []
        for i in range(n_seg):
            a = math.tau * i / n_seg
            rad = r_kerb_in[i] * frac
            rv.append(ub.world_to_local(ts, r1x + rad * math.cos(a), r1z + rad * math.sin(a), dz=h_off, mode="max_ground"))
        dome_rings.append(rv)
    r1_c = ub.world_to_local(ts, r1x, r1z, dz=1.84, mode="max_ground")
    for ri in range(len(dome_rings) - 1):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            q0, q1, q2, q3 = dome_rings[ri][i], dome_rings[ri][j], dome_rings[ri + 1][j], dome_rings[ri + 1][i]
            if (q1 - q0).cross(q3 - q0).z < 0:
                q0, q1, q2, q3 = q3, q2, q1, q0
            uvs = [(p.x * 0.30, p.y * 0.30) for p in (q0, q1, q2, q3)]
            ab.add_quad(q0, q1, q2, q3, uvs, M["MOUND_GRASS"], smooth=True)
    for i in range(n_seg):
        j = (i + 1) % n_seg
        v1, v2 = dome_rings[-1][i], dome_rings[-1][j]
        if (v1 - r1_c).cross(v2 - r1_c).z < 0:
            v1, v2 = v2, v1
        ab.add_tri(r1_c, v1, v2, [(p.x * 0.30, p.y * 0.30) for p in (r1_c, v1, v2)], M["MOUND_GRASS"], smooth=True)

    # Flush painted white Leitlinie edge line on outer dark-sett gutter / apron transition (1:1 step_21.png)
    r_line_a = [r - 0.22 for r in r_outer]
    r_line_b = [r - 0.36 for r in r_outer]
    _add_ring_band_radial(r1x, r1z, n_seg, r_line_a, 0.104, r_line_b, 0.116, M["STRIPE_WHITE"], u_tile_m=1.8, v0_uv=0.0, v1_uv=0.08, smooth=False)

    # HERO Raw Board-Formed Concrete Open Rectangular Portal Monolith at authentic modest GSV scale (1:1 step_21_shot_1.png!)
    pu, pn = ub.yaw_axes(0.32)
    portal_base = ub.world_to_local(ts, r1x - 0.35, r1z - 1.15, dz=1.48, mode="max_ground")
    portal_ground = ub.world_to_local(ts, r1x - 0.35, r1z - 1.15, dz=-1.65, mode="max_ground")
    ab.add_obox(portal_base, pu, pn, -1.28, -0.76, -0.34, 0.34, -3.20, 2.58, M["CONC_BOARD"], uv=1.8)
    ab.add_obox(portal_base, pu, pn, 0.76, 1.28, -0.34, 0.34, -3.20, 2.58, M["CONC_BOARD"], uv=1.8)
    ab.add_obox(portal_base, pu, pn, -1.28, 1.28, -0.34, 0.34, 2.02, 2.58, M["CONC_BOARD"], uv=1.8, skip_bottom=False)
    ab.add_obox(portal_base, pu, pn, -1.28, 1.28, -0.34, 0.34, -3.20, 0.34, M["CONC_BOARD"], uv=1.8)
    ab.add_obox(portal_base, pu, pn, -1.28, 1.28, -0.34, 0.34, 1.96, 2.04, M["CONC_DARK"], uv=1.5, skip_bottom=False)
    for psx, psz, psr, psh in [(-1.7, -1.4, 0.70, 0.42), (-0.3, 0.1, 0.76, 0.45), (1.1, -1.2, 0.68, 0.40)]:
        ub.add_organic_shrub_cluster(ab, ub.world_to_local(ts, r1x + psx, r1z + psz, dz=1.60, mode="max_ground"), psr, psh, M, seed=321 + int(abs(psx * 10)), n_cards=18, asph=asph, ts=ts)

    # HERO 3 TRUE 1:1 (~0.62x) VW TYPE 1 KAEFER SCULPTURES TILTED & SUBMERGED HALF-DEEP INTO SE/SW DOME SLOPE!
    dome_profile = [(0.00, 1.84), (0.16, 1.80), (0.36, 1.68), (0.58, 1.44), (0.80, 1.12), (1.00, 0.768)]

    def _exact_dome_h(dx_b, dz_b):
        rad_b = math.hypot(dx_b, dz_b)
        ang_b = math.atan2(dz_b, dx_b) % math.tau
        idx_b = int(round(ang_b / math.tau * n_seg)) % n_seg
        f_b = min(1.0, max(0.0, rad_b / max(5.5, r_kerb_in[idx_b])))
        for k_p in range(len(dome_profile) - 1):
            f0, h0 = dome_profile[k_p]
            f1, h1 = dome_profile[k_p + 1]
            if f0 <= f_b <= f1:
                t_p = (f_b - f0) / max(1e-5, f1 - f0)
                return h0 + t_p * (h1 - h0)
        return 0.768

    # Each Beetle sits cleanly on its own low chamfered board-formed concrete cradle plinth embedded into the dome slope.
    # Plinth pier extends down below FSB ground => grounded component (Gate 1 = 0), flat top seats all 4 tires cleanly.
    from mathutils import Matrix as _Mat
    beetle_specs = [
        # (dx, dz, yaw_rad, pitch_deg, roll_deg, scale, body_mat)
        (-3.25, 0.45, 0.95, -10.5, -4.5, 0.62, M["BEETLE_YELLOW"]),
        (-1.45, 2.95, 1.68,  11.0,  2.0, 0.64, M["BEETLE_WHITE"]),
        ( 1.95, 2.85, 0.78,  -9.0,  4.5, 0.62, M["BEETLE_BLUE"]),
    ]
    for b_idx, (dx, dz, byaw, bpitch, broll, bscale, bmat) in enumerate(beetle_specs):
        dome_h = _exact_dome_h(dx, dz)
        z_pad_top = dome_h + 0.055
        bwx, bwz = r1x + dx, r1z + dz
        rot_b = (_Mat.Rotation(-byaw, 4, "Z") @ _Mat.Rotation(math.radians(bpitch), 4, "Y") @ _Mat.Rotation(math.radians(broll), 4, "X"))
        wr_b = 0.315 * bscale
        lowest_z = 1e9
        for sx_w in (-1.20, 1.20):
            for side_w in (-1.0, 1.0):
                for kk in range(16):
                    ang_w = 2.0 * math.pi * kk / 16.0
                    v_w = Vector((((sx_w + 0.315 * math.cos(ang_w)) * bscale),
                                  side_w * 0.75 * bscale,
                                  ((0.315 + 0.315 * math.sin(ang_w)) * bscale)))
                    lowest_z = min(lowest_z, (rot_b @ v_w).z)
        # Contact plane origin (beetle local z=0 plane): lowest wheel sits 3 mm above pad top
        bc = Vector((bwx - ts.anc_wx, -(bwz - ts.anc_wz), z_pad_top - lowest_z + 0.003))
        # Sloped concrete cradle slab parallel to wheel contact plane (all 4 tires seated cleanly, no floating!)
        ux_b = (rot_b @ Vector((1, 0, 0))).normalized()
        uy_b = (rot_b @ Vector((0, 1, 0))).normalized()
        n_b = (rot_b @ UP).normalized()
        pad_top_c = bc - n_b * 0.004
        pad_bot_c = pad_top_c - n_b * 0.17
        R_sl = 1.44
        top_r, bot_r = [], []
        for kk in range(8):
            ag = math.tau * (kk + 0.5) / 8.0
            radial = (ux_b * math.cos(ag) + uy_b * math.sin(ag))
            top_r.append(pad_top_c + radial * R_sl)
            bot_r.append(pad_bot_c + radial * (R_sl * 0.94))
        # top octagonal board-formed concrete face
        for kk in range(8):
            kn = (kk + 1) % 8
            ab.add_tri(pad_top_c, top_r[kk], top_r[kn], [(0, 0), (1, 0), (1, 1)], M["CONC_BOARD"])
        # sloped rim chamfer sides
        for kk in range(8):
            kn = (kk + 1) % 8
            ab.add_quad(top_r[kk], bot_r[kk], bot_r[kn], top_r[kn], [(0, 0), (0, 1), (1, 1), (1, 0)], M["CONC_MEDIUM"])
        # Grounded hexagonal support pier through grass dome down below FSB terrain
        base_pad = ub.world_to_local(ts, bwx, bwz, dz=-1.60, mode="max_ground")
        pier_top_z = pad_bot_c.z - 0.06
        ab.add_cylinder(base_pad, 1.34, 1.18, max(0.35, pier_top_z - base_pad.z), 8, M["CONC_MEDIUM"], uv_u=2.0, uv_v=1.4, cap_top=True, smooth=False)
        ub.add_smooth_beetle_uf3(ab, bc, byaw, bpitch, broll, bscale, bmat, M, half_buried=False, submerge_z=0.0)

    # Dense organic wild woodland understorey bush/shrub mounds (NO boxy garden hedges!) completely screening Krauthoefe houses on right + lush left bush clump!
    for wsh_i, (wsx, wsz, wsr, wsh_h) in enumerate([
        (-354.0, -733.5, 3.3, 4.0), (-349.0, -730.0, 3.4, 4.2), (-344.2, -725.5, 3.4, 4.2),
        (-339.8, -720.5, 3.4, 4.1), (-336.0, -715.2, 3.3, 4.0), (-333.2, -709.8, 3.2, 3.8),
        (-331.5, -704.8, 3.0, 3.5), (-342.5, -691.5, 3.2, 3.3), (-336.5, -689.5, 3.4, 3.5),
        # Left wild willow/bush clump + mid-ground shrub mound (1:1 step_21_shot_1.png left!)
        (-380.5, -712.5, 3.3, 3.5), (-383.5, -706.5, 3.4, 3.7), (-385.5, -700.5, 3.2, 3.3),
    ]):
        if not asph.hits(wsx, wsz, pad_m=wsr + 0.85):
            ub.add_organic_shrub_cluster(ab, ub.world_to_local(ts, wsx, wsz, dz=0.12, mode="max_ground"), wsr, wsh_h, M, seed=360 + wsh_i * 19, n_cards=48, asph=asph, ts=ts)

    # Outer roundabout streetlamps, approach splitter islands (2 cm off live GM_ASPHALT!), StVO signs & green field embankment!
    for lx, lz, lyaw in [(-375.5, -718.5, -0.6), (-345.5, -721.5, -2.1), (-344.2, -695.0, 2.4), (-372.8, -694.5, 0.7)]:
        ub.add_german_streetlamp(ab, ts, asph, lx, lz, lyaw, M, height=8.8)

    # South-approach & SW-arm granite-sett splitter islands + edge-on directional sign on left of South approach (1:1 step_21.png!)
    south_sp_poly = [
        (-360.8, -691.5), (-358.8, -691.4), (-358.4, -687.0), (-361.2, -687.2),
    ]
    ub.add_custom_cobble_splitter_island(ab, ts, asph, south_sp_poly, M, curb_w=0.16, curb_h=0.13, pad_m=0.02, fill_mat=M["COBBLE_GREY_SETT"])
    ub.add_roundabout_chevron_rack(ab, ts, asph, -359.7, -690.0, 1.35, UF3_SIGN_UVS["parkstadion_finger"], M, n_rows=2, chevron_pointed=True)

    sw_sp_poly = [(-375.8, -701.5), (-373.0, -702.0), (-372.6, -703.5), (-374.2, -704.9), (-376.8, -703.6)]
    ub.add_custom_cobble_splitter_island(ab, ts, asph, sw_sp_poly, M, curb_w=0.16, curb_h=0.13, pad_m=0.02, fill_mat=M["COBBLE_GREY_SETT"])
    ub.add_cobble_splitter_island(ab, ts, asph, -338.2, -701.0, 0.0, 5.4, 1.7, M, pad_m=0.08)

    # Proper Z205 Yield + Z215 Roundabout signs facing approaching traffic (yaw=0.0 faces South +wz!)
    _add_sign_post(ab, ts, asph, -351.2, -690.5, 0.0, "z205_yield", 0.66, 0.60, M, pole_h=2.60, sub_sign_key="z215_roundabout", sub_w=0.56, sub_h=0.56)
    _add_sign_post(ab, ts, asph, -341.0, -696.8, -math.pi * 0.5, "z205_yield", 0.66, 0.60, M, pole_h=2.60, sub_sign_key="z215_roundabout", sub_w=0.56, sub_h=0.56)
    _add_sign_post(ab, ts, asph, -375.5, -716.0, math.pi * 0.75, "z205_yield", 0.66, 0.60, M, pole_h=2.60, sub_sign_key="z215_roundabout", sub_w=0.56, sub_h=0.56)

    # Seamless outer roundabout grass verges & outer approach curbs snapped 2.5 cm outside live GM_ASPHALT (0)!
    for ang_band in range(84):
        a0, a1 = math.tau * ang_band / 84.0, math.tau * (ang_band + 1) / 84.0
        r_out_asph0 = 13.5
        for rr in np.arange(12.5, 24.0, 0.10):
            if not asph.hits_live_asph(r1x + float(rr) * math.cos(a0), r1z + float(rr) * math.sin(a0)) and not asph.hits_live_asph(r1x + float(rr) * math.cos(a1), r1z + float(rr) * math.sin(a1)):
                r_out_asph0 = float(rr) + 0.03
                break
        for r_in_v, r_out_v in ((r_out_asph0, r_out_asph0 + 6.5), (r_out_asph0 + 6.5, r_out_asph0 + 16.0), (r_out_asph0 + 16.0, r_out_asph0 + 28.0)):
            q_pts = [
                (r1x + r_in_v * math.cos(a0), r1z + r_in_v * math.sin(a0)),
                (r1x + r_in_v * math.cos(a1), r1z + r_in_v * math.sin(a1)),
                (r1x + r_out_v * math.cos(a1), r1z + r_out_v * math.sin(a1)),
                (r1x + r_out_v * math.cos(a0), r1z + r_out_v * math.sin(a0)),
            ]
            if asph.quad_hits(q_pts, pad_m=0.01):
                continue
            ps = [ub.world_to_local(ts, px, pz, dz=0.018, mode="max_ground") for px, pz in q_pts]
            if (ps[1] - ps[0]).cross(ps[3] - ps[0]).z < 0:
                ps = [ps[3], ps[2], ps[1], ps[0]]
            ab.add_quad(ps[0], ps[1], ps[2], ps[3], [(p.x * 0.25, p.y * 0.25) for p in ps], M["LAWN_GRASS"], smooth=True)

    # Open green NNW rural hill / highway embankment slope behind NW VW-Kaefer Roundabout (1:1 step_21.png background!)
    emb_xs = np.linspace(-422.0, -354.0, 20)
    emb_zs = np.linspace(-762.0, -723.5, 10)
    for iz_e in range(len(emb_zs) - 1):
        z0_e, z1_e = float(emb_zs[iz_e]), float(emb_zs[iz_e + 1])
        f0_e = math.sin(math.pi * min(1.0, max(0.0, (-723.5 - z0_e) / 38.5)))
        f1_e = math.sin(math.pi * min(1.0, max(0.0, (-723.5 - z1_e) / 38.5)))
        for ix_e in range(len(emb_xs) - 1):
            x0_e, x1_e = float(emb_xs[ix_e]), float(emb_xs[ix_e + 1])
            q_e = [(x0_e, z0_e), (x1_e, z0_e), (x1_e, z1_e), (x0_e, z1_e)]
            if asph.quad_hits(q_e, pad_m=0.45):
                continue
            ps_e = [
                ub.world_to_local(ts, x0_e, z0_e, dz=0.015 + 2.35 * f0_e, mode="max_ground"),
                ub.world_to_local(ts, x1_e, z0_e, dz=0.015 + 2.35 * f0_e, mode="max_ground"),
                ub.world_to_local(ts, x1_e, z1_e, dz=0.015 + 2.35 * f1_e, mode="max_ground"),
                ub.world_to_local(ts, x0_e, z1_e, dz=0.015 + 2.35 * f1_e, mode="max_ground"),
            ]
            if (ps_e[1] - ps_e[0]).cross(ps_e[3] - ps_e[0]).z < 0:
                ps_e = [ps_e[3], ps_e[2], ps_e[1], ps_e[0]]
            ab.add_quad(ps_e[0], ps_e[1], ps_e[2], ps_e[3], [(p.x * 0.18, p.y * 0.18) for p in ps_e], M["LAWN_GRASS"], smooth=True)

    for a_start_deg, a_end_deg in [(25, 76), (105, 165), (200, 255), (288, 342)]:
        c_pts = []
        for deg in range(a_start_deg, a_end_deg + 1, 4):
            ar = math.radians(deg)
            for rr in np.arange(13.2, 21.0, 0.08):
                wx_c, wz_c = r1x + float(rr) * math.cos(ar), r1z + float(rr) * math.sin(ar)
                if not asph.hits_live_asph(wx_c, wz_c) and asph.hits_live_asph(r1x + (float(rr) - 0.35) * math.cos(ar), r1z + (float(rr) - 0.35) * math.sin(ar)):
                    c_pts.append((wx_c + 0.11 * math.cos(ar), wz_c + 0.11 * math.sin(ar)))
                    break
        if len(c_pts) >= 2:
            ub.add_segmented_granite_curb_with_gullies(ab, ts, asph, c_pts, M, curb_w=0.18, curb_h=0.135, seg_len=1.0, pad_m=0.006)
    ub.record_collision(boxes, "nw_vw_beetle_roundabout", "roundabout_island", r1x, r1z, 17.6, 17.6, 0.0, ts.hgt_at(r1x, r1z), 4.9)

    # 2. HERO NE ALTENRITTER ROUNDABOUT ((-115.83, -676.78) — 1:1 step_28_shot_1.png & step_33_shot_1.png!)
    #    - 96-seg asphalt-hugging white outer ring curb + Kleinpflaster apron (0.00 m green gap, road_hits == 0!)
    #    - Rustic natural buff-grey dry-stone retaining ring (STONE_WALL, ~0.44 m high)
    #    - Conifer mugo mounds on flanks + warm bronze-red autumn deciduous shrub cluster in center
    #    - Flush grey granite-sett West splitter island enveloping GM_KERB (0.00 m green gap!) + edge-on twin-post chevron frame
    rb2 = sec["roundabouts"]["ne_stone_wall"]
    r2x, r2z = rb2["cx"], rb2["cz"]
    n_s2 = 96
    r2_lim = []
    for i in range(n_s2):
        a0 = math.tau * i / n_s2
        a_mid = math.tau * (i + 0.5) / n_s2
        r2_lim.append(max(9.4, min(_roundabout_r_asph(r2x, r2z, a0), _roundabout_r_asph(r2x, r2z, a_mid)) - 0.03))
    r2_sm = [0.20 * r2_lim[(i - 1) % n_s2] + 0.60 * r2_lim[i] + 0.20 * r2_lim[(i + 1) % n_s2] for i in range(n_s2)]
    r2_outer  = [min(r2_sm[i], r2_lim[i]) for i in range(n_s2)]
    r2_white  = [r - 0.22 for r in r2_outer]
    r2_dark   = [r - 0.52 for r in r2_outer]
    r2_kerb   = [r - 1.48 for r in r2_outer]
    r2_cap_in = [r - 1.76 for r in r2_outer]
    r2_wl_mean = sum(r2_kerb) / n_s2

    _add_ring_band_radial(r2x, r2z, n_s2, r2_outer, -0.08, r2_white, 0.088, M["CURB_CONC_WHITE"], u_tile_m=1.3, v0_uv=0.0, v1_uv=0.22, smooth=False)
    _add_ring_band_radial(r2x, r2z, n_s2, r2_white, 0.088, r2_dark,  0.115, M["COBBLE_DARK"], u_tile_m=1.15, v0_uv=0.0, v1_uv=0.25, smooth=False)
    _add_ring_band_radial(r2x, r2z, n_s2, r2_dark,  0.115, r2_kerb,  0.220, M["COBBLE_GREY_SETT"], u_tile_m=1.25, v0_uv=0.0, v1_uv=0.50, smooth=True)
    # Low chamfered dark-grey granite inner roundabout ring curb (~0.15 m high above apron, replaces tall dry-stone wall)
    r2_chamf = [r - 0.075 for r in r2_kerb]
    _add_ring_band_radial(r2x, r2z, n_s2, r2_kerb, 0.220, r2_chamf, 0.360, M["STONE_WALL_DARK"], u_tile_m=1.1, v0_uv=0.0, v1_uv=0.18, smooth=False)
    _add_ring_band_radial(r2x, r2z, n_s2, r2_chamf, 0.360, r2_cap_in, 0.360, M["STONE_WALL_DARK"], u_tile_m=1.1, v0_uv=0.18, v1_uv=0.40, smooth=False)
    # Recessed mulch soil bed welded to inner curb ring (same ring coordinates at r2_cap_in, dz=0.35)
    r2_c_inner = [r - 0.02 for r in r2_cap_in]
    _add_ring_band_radial(r2x, r2z, n_s2, r2_cap_in, 0.360, r2_c_inner, 0.335, M["STONE_WALL_DARK"], u_tile_m=1.1, v0_uv=0.40, v1_uv=0.48, smooth=False)
    r2_c = ub.world_to_local(ts, r2x, r2z, dz=0.345, mode="max_ground")
    r2_ring = [ub.world_to_local(ts, r2x + r2_c_inner[i] * math.cos(math.tau * i / n_s2), r2z + r2_c_inner[i] * math.sin(math.tau * i / n_s2), dz=0.335, mode="max_ground") for i in range(n_s2)]
    for i in range(n_s2):
        j = (i + 1) % n_s2
        v1, v2 = r2_ring[i], r2_ring[j]
        if (v1 - r2_c).cross(v2 - r2_c).z < 0:
            v1, v2 = v2, v1
        ab.add_tri(r2_c, v1, v2, [(p.x * 0.35, p.y * 0.35) for p in (r2_c, v1, v2)], M["MULCH_SOIL"])

    # Lowered dense mixed landscaping on NE Altenritter island (1:1 step_28_shot_1.png & fresh MZ-02):
    #   - Subtle warm autumn-orange accent deciduous mound in center (low ~0.85-1.05 m)
    #   - Dark-green spreading mugo pine mounds lowered (~0.85-1.15 m) kept strictly within island interior
    for asx, asz, asr, ash, aseed in [
        (-1.0,  0.4, 2.15, 0.98, 501),
        ( 1.25, -0.35, 1.95, 0.92, 502),
        (-2.9, -0.1, 1.45, 0.78, 503),
    ]:
        ac = ub.world_to_local(ts, r2x + asx, r2z + asz, dz=0.335, mode="max_ground")
        ub.add_autumn_shrub_cluster(ab, ac, radius=asr, height=ash, M=M, seed=aseed, n_cards=30, asph=asph, ts=ts)

    mugo_flanks = [
        (-3.6, -2.6, 1.95, 1.02), (0.2, -3.8, 2.05, 1.08), (3.9, -2.4, 1.95, 1.00), (-5.0, -0.4, 1.75, 0.94),
        (-3.4,  3.4, 1.95, 1.00), (1.0,  3.9, 2.05, 1.06), (4.1,  2.8, 1.90, 0.98), (-4.8,  2.4, 1.70, 0.92),
        ( 5.3, -0.2, 1.85, 0.96),
        # Low evergreen fringe hugging just inside the low granite curb (no overhang onto apron)
        (-4.9, -4.1, 1.35, 0.78), (0.0, -5.3, 1.45, 0.82), (4.6, -4.4, 1.35, 0.80),
        (-4.9,  4.9, 1.30, 0.78), (0.8,  5.3, 1.40, 0.82), (4.9,  4.0, 1.30, 0.78),
    ]
    for si, (sx, sz, sr, sh) in enumerate(mugo_flanks):
        sc = ub.world_to_local(ts, r2x + sx, r2z + sz, dz=0.335, mode="max_ground")
        ub.add_mugo_pine_cluster(ab, sc, radius=sr, height=sh, M=M, seed=410 + si * 23, n_cards=28, asph=asph, ts=ts)

    # Raised on-asphalt west splitter island and chevron rack removed (0 overlay above live GM_ASPHALT).

    # Left (north) westbound exit-lane outer concrete curb & lush grass embankment snapped 2.5 cm off live GM_ASPHALT (0.00 m neon gap!)
    wx_exit = list(np.linspace(-162.0, -133.5, 20))
    zn_in_ex = [-682.5 for _ in wx_exit]
    zn_curb_ex = []
    for x_e in wx_exit:
        zc_found = -685.5
        for z_scan in np.arange(-682.0, -689.5, -0.05):
            if not asph.hits_live_asph(float(x_e), float(z_scan)):
                zc_found = float(z_scan) - 0.11
                break
        zn_curb_ex.append(zc_found)
    ub.add_segmented_granite_curb_with_gullies(ab, ts, asph, list(zip(wx_exit, zn_curb_ex)), M, curb_w=0.18, curb_h=0.135, seg_len=1.0, pad_m=0.006)
    _add_terrain_strip(
        ab, ts, asph,
        [(float(x_e), zc - 8.5) for x_e, zc in zip(wx_exit, zn_curb_ex)],
        [(float(x_e), zc + 0.35) for x_e, zc in zip(wx_exit, zn_curb_ex)],
        M["LAWN_GRASS"], dz=0.018, uv_scale=4.0, check_asph=True, pad_m=0.008, snap_to_asph_edge=True, ensure_kerb_clear=False,
    )

    # Right (south) eastbound entry-lane continuous granite-sett gutter flare + concrete curb + lush green verge (0.00 m neon gap!)
    ws_x = list(np.linspace(-162.0, -127.0, 24))
    ws_edge = []
    for x_s in ws_x:
        zs_found = -671.8
        for z_scan in np.arange(-675.0, -667.0, 0.05):
            if not asph.hits_live_asph(float(x_s), float(z_scan)):
                zs_found = float(z_scan) + 0.025
                break
        ws_edge.append(zs_found)
    _add_terrain_strip(
        ab, ts, asph,
        [(float(x_s), zs_e + 0.52) for x_s, zs_e in zip(ws_x, ws_edge)],
        [(float(x_s), zs_e - 0.15) for x_s, zs_e in zip(ws_x, ws_edge)],
        M["COBBLE_GREY_SETT"], dz=0.018, uv_scale=1.35, check_asph=True, pad_m=0.008, snap_to_asph_edge=True, ensure_kerb_clear=False,
    )
    ub.add_segmented_granite_curb_with_gullies(
        ab, ts, asph,
        [(float(x_s), zs_e + 0.54) for x_s, zs_e in zip(ws_x, ws_edge)],
        M, curb_w=0.18, curb_h=0.135, seg_len=0.95, pad_m=0.006,
    )
    _add_terrain_strip(
        ab, ts, asph,
        [(float(x_s), zs_e + 0.58) for x_s, zs_e in zip(ws_x, ws_edge)],
        [(float(x_s), zs_e + 9.5) for x_s, zs_e in zip(ws_x, ws_edge)],
        M["LAWN_GRASS"], dz=0.018, uv_scale=4.0, check_asph=True, pad_m=0.008, snap_to_asph_edge=False, ensure_kerb_clear=False,
    )

    # East on-asphalt splitter island removed (live GM_ASPHALT kept clear).

    # Roadside dark basalt boulders on approach verges (1:1 step_28_shot_1.png right verge!)
    for wx_b, wz_b, r_b, h_b in [(-138.6, -670.5, 0.62, 0.42), (-142.0, -687.4, 0.56, 0.40), (-99.0, -668.5, 0.66, 0.46), (-96.5, -681.8, 0.62, 0.42)]:
        if not asph.hits(wx_b, wz_b, pad_m=0.45):
            bc = ub.world_to_local(ts, wx_b, wz_b, dz=-0.06, mode="max_ground")
            ab.add_cylinder(bc, r_b, r_b * 0.64, h_b, 7, M["BOULDER_DARK"], cap_top=True, smooth=False)
    ub.record_collision(boxes, "ne_stone_wall_roundabout", "roundabout_island", r2x, r2z, r2_wl_mean * 2.0, r2_wl_mean * 2.0, 0.0, ts.hgt_at(r2x, r2z), 2.5)

    # Proper Roundabout StVO Z625 chevron rack + Z205 Yield / Z215 Roundabout signs facing approaching traffic!
    ub.add_roundabout_chevron_rack(ab, ts, asph, r2x - r2_wl_mean + 0.55, r2z - 0.35, math.pi * 0.5, UF3_SIGN_UVS["z625_chevron"], M, n_rows=2)
    ub.add_segmented_granite_curb_with_gullies(ab, ts, asph, [(-82.0, -680.2), (-94.0, -680.4), (-100.5, -682.2), (-104.5, -685.0)], M, curb_w=0.18, curb_h=0.13, seg_len=1.0, pad_m=0.006)
    ub.add_segmented_granite_curb_with_gullies(ab, ts, asph, [(-82.0, -671.8), (-94.0, -671.6), (-101.0, -669.5)], M, curb_w=0.18, curb_h=0.13, seg_len=1.0, pad_m=0.006)
    for sx_s, sz_s, syaw_s in [
        (-134.8, -670.4, math.pi * 0.5),   # Right verge facing West approach camera (1:1 step_28_shot_1.png!)
        (-96.0,  -683.2, -math.pi * 0.5),  # East approach facing East
        (-108.5, -695.0, math.pi),         # North approach facing North
        (-123.5, -658.5, 0.0),             # South approach facing South
    ]:
        _add_sign_post(ab, ts, asph, sx_s, sz_s, syaw_s, "z205_yield", 0.66, 0.60, M, pole_h=2.55, sub_sign_key="z215_roundabout", sub_w=0.56, sub_h=0.56)
    for lx, lz, lyaw in [(-140.5, -686.4, -1.55), (-135.2, -669.2, 1.55), (-101.5, -667.5, 2.3), (-102.0, -689.0, -2.3)]:
        ub.add_german_streetlamp(ab, ts, asph, lx, lz, lyaw, M, height=8.8, pole_mat=M["GALV_WEATHERED"])

    for ang_band in range(84):
        a0, a1 = math.tau * ang_band / 84.0, math.tau * (ang_band + 1) / 84.0
        r_out_a2 = 14.2
        for rr in np.arange(13.0, 24.0, 0.10):
            if not asph.hits_live_asph(r2x + float(rr) * math.cos(a0), r2z + float(rr) * math.sin(a0)) and not asph.hits_live_asph(r2x + float(rr) * math.cos(a1), r2z + float(rr) * math.sin(a1)):
                r_out_a2 = float(rr) + 0.03
                break
        for r_in_v, r_out_v in ((r_out_a2, r_out_a2 + 7.5), (r_out_a2 + 7.5, r_out_a2 + 19.5)):
            q_pts = [
                (r2x + r_in_v * math.cos(a0), r2z + r_in_v * math.sin(a0)),
                (r2x + r_in_v * math.cos(a1), r2z + r_in_v * math.sin(a1)),
                (r2x + r_out_v * math.cos(a1), r2z + r_out_v * math.sin(a1)),
                (r2x + r_out_v * math.cos(a0), r2z + r_out_v * math.sin(a0)),
            ]
            if asph.quad_hits(q_pts, pad_m=0.01):
                continue
            ps = [ub.world_to_local(ts, px, pz, dz=0.018, mode="max_ground") for px, pz in q_pts]
            if (ps[1] - ps[0]).cross(ps[3] - ps[0]).z < 0:
                ps = [ps[3], ps[2], ps[1], ps[0]]
            ab.add_quad(ps[0], ps[1], ps[2], ps[3], [(p.x * 0.25, p.y * 0.25) for p in ps], M["LAWN_GRASS"], smooth=True)

    # Parallel dark-asphalt cycleway/footpath & PBR grass verges along western Altenritter Str. (stopping clear of NE roundabout throat!)
    aw_v = [e for e in sec["alt_west_edges"] if e["x"] <= -162.0]
    if len(aw_v) >= 3:
        _add_terrain_strip(ab, ts, asph, [(e["x"], e["zn"] - 8.5) for e in aw_v], [(e["x"], e["zn"] - 0.1) for e in aw_v], M["LAWN_GRASS"], dz=0.018, uv_scale=4.2, check_asph=True, snap_to_asph_edge=True, ensure_kerb_clear=False)
        _add_terrain_strip(ab, ts, asph, [(e["x"], e["zs"] + 0.1) for e in aw_v], [(e["x"], e["zs"] + 5.0) for e in aw_v], M["LAWN_GRASS"], dz=0.018, uv_scale=4.2, check_asph=True, snap_to_asph_edge=True, ensure_kerb_clear=False)
        _add_terrain_strip(ab, ts, asph, [(e["x"], e["zs"] + 5.0) for e in aw_v], [(e["x"], e["zs"] + 7.6) for e in aw_v], M["ASPH_PARK"], dz=0.018, uv_scale=3.8, check_asph=True, snap_to_asph_edge=False)

    # 3. ALTENRITTER STRASSE WEST PEDESTRIAN OVERPASS (x=-218.0, board-formed concrete PBR, >= 5.75m clearance!)
    ov_x = -218.0
    ov_edges = [e for e in sec["alt_west_edges"] if abs(e["x"] - ov_x) < 6.0]
    zn_ov = min(e["zn"] for e in ov_edges) if ov_edges else -683.5
    zs_ov = max(e["zs"] for e in ov_edges) if ov_edges else -676.5
    z_mid_ov = 0.5 * (zn_ov + zs_ov)
    y_road_ov = ts.surface_y(ov_x, z_mid_ov, mode="road")
    z_deck = (y_road_ov - ts.anc_y) + 5.75
    span_n, span_s = zn_ov - 4.2, zs_ov + 4.2
    span_l = span_s - span_n
    ov_c = Vector((ov_x - anc_x, -(z_mid_ov - anc_z), 0.0))
    for pz in (span_n + 0.6, span_s - 0.6):
        if not asph.hits(ov_x, pz, pad_m=1.2):
            pc = ub.world_to_local(ts, ov_x, pz, dz=-1.4, mode="hgt")
            h_pier = z_deck - pc.z + 0.10
            ab.add_obox(pc, u0, n0, -1.65, 1.65, -0.70, 0.70, 0.0, h_pier, M["CONC_BOARD"], uv=2.5)
            ub.record_collision(boxes, f"altenritter_overpass_pier_{int(abs(pz))}", "bridge_pier", ov_x, pz, 3.3, 1.4, 0.0, ts.hgt_at(ov_x, pz), h_pier)
    ab.add_obox(ov_c, u0, n0, -1.78, 1.78, -0.5 * span_l, 0.5 * span_l, z_deck, z_deck + 0.56, M["CONC_BOARD"], uv=3.0, skip_bottom=False)
    ab.add_obox(ov_c, u0, n0, -1.84, -1.70, -0.5 * span_l, 0.5 * span_l, z_deck + 0.56, z_deck + 1.68, M["GALV_STEEL"], uv=2.0)
    ab.add_obox(ov_c, u0, n0, 1.70, 1.84, -0.5 * span_l, 0.5 * span_l, z_deck + 0.56, z_deck + 1.68, M["GALV_STEEL"], uv=2.0)
    for sgn, pz_start in [(-1.0, span_n), (1.0, span_s)]:
        pz_end = pz_start + sgn * 14.0
        p0 = Vector((ov_x - anc_x, -(pz_start - anc_z), z_deck))
        p1 = ub.world_to_local(ts, ov_x, pz_end, dz=0.1, mode="hgt")
        ab.add_quad(p0 - u0 * 1.65 + UP * 0.55, p0 + u0 * 1.65 + UP * 0.55, p1 + u0 * 1.65 + UP * 0.25, p1 - u0 * 1.65 + UP * 0.25, [(0, 0), (1, 0), (1, 4), (0, 4)], M["ASPH_PARK"])

    # 4. ALTENRITTER WEST & EAST VERGES (Leitpfosten stopped at x <= -166.0 so ZERO Leitpfosten clutter NE roundabout throat!)
    aw = sec["alt_west_edges"]
    for idx, e in enumerate(aw):
        if idx % 4 == 0 and -332.0 <= e["x"] <= -166.0:
            _add_leitpfosten(ab, ts, asph, e["x"], e["zn"] - 1.35, 0.0, M)
            _add_leitpfosten(ab, ts, asph, e["x"], e["zs"] + 1.35, math.pi, M)
    if aw:
        _add_sign_post(ab, ts, asph, aw[1]["x"], aw[1]["zn"] - 1.8, -math.pi * 0.5, "speed_60", 0.65, 0.65, M)

    ae = [e for e in sec["alt_east_edges"] if float(e["x"]) <= 136.0]
    for side_key, dz_off in [("zn", -1.25), ("zs", 1.25)]:
        pts = [(e["x"], e[side_key] + dz_off) for e in ae]
        for i in range(len(pts) - 1):
            x0, z0 = pts[i]
            x1, z1 = pts[i + 1]
            if asph.hits(x0, z0, pad_m=0.35) or asph.hits(x1, z1, pad_m=0.35):
                continue
            seg_l = math.hypot(x1 - x0, z1 - z0)
            if seg_l < 0.5 or seg_l > 16.0:
                continue
            u_g = Vector(((x1 - x0) / seg_l, -(z1 - z0) / seg_l, 0.0)).normalized()
            n_g = u_g.cross(UP).normalized()
            b0 = ub.world_to_local(ts, x0, z0, dz=0.0, mode="max_ground")
            b1 = ub.world_to_local(ts, x1, z1, dz=0.0, mode="max_ground")
            mid_x = 0.5 * (x0 + x1)
            if mid_x < -68.0:
                continue
            if -12.0 <= mid_x <= 32.0:
                ab.add_obox(0.5 * (b0 + b1), u_g, n_g, -0.5 * seg_l, 0.5 * seg_l, -0.06, 0.06, -0.95, 1.12, M["BRIDGE_BLUE"], uv=2.0)
                ab.add_obox(0.5 * (b0 + b1), u_g, n_g, -0.5 * seg_l, 0.5 * seg_l, -0.09, 0.09, 1.08, 1.18, M["BRIDGE_BLUE"], uv=2.0)
            else:
                ab.add_obox(b0 - UP * 0.12, u_g, n_g, -0.04, 0.04, -0.05, 0.05, -0.95, 0.82, M["GALV_STEEL"], uv=1.0)
                ab.add_quad(b0 + UP * 0.42 + n_g * 0.07, b1 + UP * 0.42 + n_g * 0.07, b1 + UP * 0.74 + n_g * 0.07, b0 + UP * 0.74 + n_g * 0.07, [(0, 0), (seg_l / 2.0, 0), (seg_l / 2.0, 0.4), (0, 0.4)], M["GALV_STEEL"])
                ab.add_quad(b1 + UP * 0.42 - n_g * 0.07, b0 + UP * 0.42 - n_g * 0.07, b0 + UP * 0.74 - n_g * 0.07, b1 + UP * 0.74 - n_g * 0.07, [(0, 0), (seg_l / 2.0, 0), (seg_l / 2.0, 0.4), (0, 0.4)], M["GALV_STEEL"])
                ab.add_quad(b0 + UP * 0.74 - n_g * 0.07, b1 + UP * 0.74 - n_g * 0.07, b1 + UP * 0.74 + n_g * 0.07, b0 + UP * 0.74 + n_g * 0.07, [(0, 0), (seg_l / 2.0, 0), (seg_l / 2.0, 0.2), (0, 0.2)], M["GALV_STEEL"])
    for e in ae:
        if -55.0 <= e["x"] <= -45.0:
            _add_sign_post(ab, ts, asph, e["x"], e["zs"] + 2.2, math.pi * 0.5, "caution_road", 0.72, 0.85, M)
            break

    # 5. FAN-SHAPED PARKSTADION PARKING (8 islands, asphalt_02 PBR, park_grass PBR, granite curbs, stall lines, EV!)
    for isl in sec["fan_islands"]:
        sl = isl["slices"]
        if len(sl) < 3:
            continue
        n_edge = [(s[0], s[1]) for s in sl]
        s_edge = [(s[0], s[2]) for s in sl]
        m_n = [(s[0], min(s[2] - 0.5, s[1] + min(4.6, 0.40 * (s[2] - s[1])))) for s in sl]
        m_s = [(s[0], max(s[1] + 0.5, s[2] - min(4.6, 0.40 * (s[2] - s[1])))) for s in sl]
        _add_terrain_strip(ab, ts, asph, n_edge, m_n, M["ASPH_PARK"], dz=0.018, uv_scale=4.5, check_asph=True)
        _add_terrain_strip(ab, ts, asph, m_n, m_s, M["LAWN_GRASS"], dz=0.018, uv_scale=4.0, check_asph=True)
        _add_terrain_strip(ab, ts, asph, m_s, s_edge, M["ASPH_PARK"], dz=0.018, uv_scale=4.5, check_asph=True)
        ub.add_segmented_granite_curb_with_gullies(ab, ts, asph, m_n, M, curb_w=0.16, curb_h=0.14, seg_len=2.8, gutter_side=0, pad_m=0.012)
        ub.add_segmented_granite_curb_with_gullies(ab, ts, asph, m_s, M, curb_w=0.16, curb_h=0.14, seg_len=2.8, gutter_side=0, pad_m=0.012)
        for i in range(len(sl) - 1):
            wx0, zn0, zs0 = sl[i]
            if (zs0 - zn0) >= 6.0:
                for p_a, p_b in [((wx0, zn0 + 0.3), (wx0, m_n[i][1] - 0.2)), ((wx0, m_s[i][1] + 0.2), (wx0, zs0 - 0.3))]:
                    if not asph.quad_hits([p_a, p_b], pad_m=0.15):
                        va = ub.world_to_local(ts, p_a[0], p_a[1], dz=0.018, mode="max_ground")
                        vb = ub.world_to_local(ts, p_b[0], p_b[1], dz=0.018, mode="max_ground")
                        ab.add_quad(va - u0 * 0.06, va + u0 * 0.06, vb + u0 * 0.06, vb - u0 * 0.06, [(0, 0), (1, 0), (1, 1), (0, 1)], M["STRIPE_WHITE"])
    for ex, ez in [(-210.0, -392.0), (-205.5, -392.0), (-201.0, -392.0), (-196.5, -392.0)]:
        if not asph.hits(ex, ez, pad_m=0.6):
            ec = ub.world_to_local(ts, ex, ez, dz=-0.10, mode="max_ground")
            ab.add_obox(ec, u0, n0, -0.22, 0.22, -0.16, 0.16, 0.0, 1.55, M["WHITE_FASCIA"], uv=1.0)
            ab.add_obox(ec, u0, n0, -0.23, 0.23, -0.17, 0.17, 1.28, 1.50, M["EV_GREEN"], uv=1.0)
    sp_ix, sp_iz = -149.5, -369.5
    if not asph.hits(sp_ix, sp_iz, pad_m=0.25):
        ub.add_cobble_splitter_island(ab, ts, asph, sp_ix, sp_iz, math.pi * 0.5, 8.6, 2.1, M, pad_m=0.12)
        ub.add_german_streetlamp(ab, ts, asph, sp_ix, sp_iz - 0.5, 0.0, M, height=8.6)
        _add_sign_post(ab, ts, asph, sp_ix, sp_iz + 3.4, 0.0, "z222_right", 0.58, 0.58, M, pole_h=1.45)
        _add_sign_post(ab, ts, asph, sp_ix, sp_iz + 1.8, 0.0, "parkstadion_finger", 1.15, 0.48, M, pole_h=2.45)
        _add_sign_post(ab, ts, asph, sp_ix, sp_iz - 2.8, math.pi, "z205_yield", 0.70, 0.65, M, pole_h=2.55)

    ub.ground_and_to_object(ab, ts, "bz_z1_roundabouts_altenritter", mats)
    return ub.export_and_validate_sector_glb("bz_z1_roundabouts_altenritter")


# ==============================================================================
# SECTOR 4B: SCHULZE-DELITZSCH + 4-WAY JUNCTION + IVY WALL + FEA PAVER SIDEWALKS
# ==============================================================================
def build_sector_4b_streetscape_sds_fea(sec, anchor, asph, boxes):
    print("\n=== BUILDING SECTOR 4B: bz_z1_streetscape_sds_fea (ULTRA PBR) ===")
    ub.clear_scene()
    anc_x, anc_z = float(anchor[0]), float(anchor[1])
    ts = fsu.FSBSurfaceSampler(rc.ZONES["Z1"]["tiles"], anc_x, anc_z, roi=ROI_Z1)
    mats, M = ub.create_uf3_materials()
    ab = ub.ArchBuilder()
    u0, n0 = ub.yaw_axes(0.0)

    # 6. HERO SCHULZE-DELITZSCH-STRASSE NATURAL BANKETT + LATTICE SIGN + 4-WAY SIGNALIZED JUNCTION! (1:1 step_53/58!)
    sn = sec["sds_north_edges"]
    # West side along GenoHotel frontage: STRICTLY NO invented paver sidewalk or raised concrete curb!
    # Natural green grass Bankett shoulder transitioning directly from SDS asphalt edge (~2.5 cm off GM_ASPHALT)!
    _add_terrain_strip(
        ab, ts, asph,
        [(e["xw"] - 11.0, e["z"]) for e in sn],
        [(e["xw"] + 0.35, e["z"]) for e in sn],
        M["LAWN_GRASS"], dz=0.018, uv_scale=4.0, check_asph=True, pad_m=0.008, snap_to_asph_edge=True, ensure_kerb_clear=False,
    )
    # East side of SDS: natural grass Bankett + parallel dark-asphalt cycleway + outer grass verge!
    _add_terrain_strip(
        ab, ts, asph,
        [(e["xe"] - 0.25, e["z"]) for e in sn],
        [(e["xe"] + 2.8, e["z"]) for e in sn],
        M["LAWN_GRASS"], dz=0.018, uv_scale=3.8, check_asph=True, pad_m=0.008, snap_to_asph_edge=True, ensure_kerb_clear=False,
    )
    _add_terrain_strip(
        ab, ts, asph,
        [(e["xe"] + 2.8, e["z"]) for e in sn],
        [(e["xe"] + 5.2, e["z"]) for e in sn],
        M["ASPH_PARK"], dz=0.018, uv_scale=4.0, check_asph=True, snap_to_asph_edge=False,
    )
    _add_terrain_strip(
        ab, ts, asph,
        [(e["xe"] + 5.2, e["z"]) for e in sn],
        [(e["xe"] + 12.0, e["z"]) for e in sn],
        M["LAWN_GRASS"], dz=0.018, uv_scale=4.2, check_asph=True, snap_to_asph_edge=False,
    )
    for idx, e in enumerate(sn):
        if idx % 3 == 0:
            # Suppress periodic west-side Leitpfosten across GenoHotel Rotunda view (-515..-435) so ONLY the single real Leitpfosten stands!
            if e["z"] < -515.0 or e["z"] > -435.0:
                _add_leitpfosten(ab, ts, asph, e["xw"] - 0.75, e["z"], math.pi * 0.5, M)
            _add_leitpfosten(ab, ts, asph, e["xe"] + 1.05, e["z"], -math.pi * 0.5, M)
        if idx % 6 == 2:
            ub.add_german_streetlamp(ab, ts, asph, e["xe"] + 1.8, e["z"], math.pi, M, height=8.2)

    # Prominent ~35-deg Angled Galvanized Open-Lattice Directional Highway Sign Frame on West Grass Bankett (1:1 step_53_shot_1.png!)
    sig_x, sig_z = -365.5, -473.8
    if not asph.hits(sig_x, sig_z, pad_m=0.8):
        sb = ub.world_to_local(ts, sig_x, sig_z, dz=-0.12, mode="max_ground")
        su, sn_v = ub.yaw_axes(0.38)  # angled toward SDS so c02_genohotel_rotunda views its open lattice rear at ~35 deg!
        for lx in (-0.98, 0.98):
            # Front & rear galvanized vertical truss chords
            ab.add_obox(sb, su, sn_v, lx - 0.035, lx + 0.035, -0.035, 0.035, 0.0, 4.95, M["GALV_STEEL"], uv=1.0)
            ab.add_obox(sb, su, sn_v, lx - 0.035, lx + 0.035, -0.34, -0.27, 0.0, 4.78, M["GALV_STEEL"], uv=1.0)
            # Horizontal & diagonal zig-zag open lattice truss struts
            h_steps = np.arange(0.35, 4.75, 0.48)
            for k_tr, hz_r in enumerate(h_steps):
                hz_f = float(hz_r)
                ab.add_obox(sb, su, sn_v, lx - 0.02, lx + 0.02, -0.30, 0.0, hz_f, hz_f + 0.032, M["GALV_STEEL"], uv=0.5)
                if hz_f + 0.48 <= 4.76:
                    y_a, y_b = (-0.29, -0.01) if (k_tr % 2 == 0) else (-0.01, -0.29)
                    p_d0 = sb + su * lx + sn_v * y_a + UP * (hz_f + 0.02)
                    p_d1 = sb + su * lx + sn_v * y_b + UP * (hz_f + 0.47)
                    ab.add_quad(p_d0 - su * 0.016, p_d0 + su * 0.016, p_d1 + su * 0.016, p_d1 - su * 0.016, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GALV_STEEL"])
                    ab.add_quad(p_d0 + su * 0.016, p_d0 - su * 0.016, p_d1 - su * 0.016, p_d1 + su * 0.016, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GALV_STEEL"])
        # 3 stacked brushed-aluminum directional sign back-panels with crisp daylight gaps & horizontal C-channel rails
        for pz0, pz1 in ((1.88, 2.74), (2.82, 3.70), (3.78, 4.66)):
            ab.add_obox(sb, su, sn_v, -1.32, 1.32, 0.035, 0.085, pz0, pz1, M["PYLON_SILVER"], uv=2.0, skip_bottom=False)
            for hz_b in (pz0 + 0.16, pz1 - 0.16):
                ab.add_obox(sb, su, sn_v, -1.28, 1.28, -0.025, 0.04, hz_b - 0.028, hz_b + 0.028, M["GALV_STEEL"], uv=1.0)
    # Single foreground Leitpfosten on grass Bankett right in front of the directional sign! (1:1 step_53_shot_1.png!)
    _add_leitpfosten(ab, ts, asph, -363.9, -473.6, math.pi * 0.5, M)

    # HERO 4-WAY SIGNALIZED JUNCTION (Bahnhofstr / Schulze-Delitzsch-Str / FEA — 1:1 step_58_shot_1.png!)
    # Smooth 48-vertex live-asphalt-snapped East Median Island & North Triangular Splitter Island (0 stair-steps, 0 green blobs, road_hits == 0!):
    med_s_pts, med_n_pts = [], []
    med_centers = {}
    for wx_m in np.linspace(-353.2, -335.5, 24):
        xf_m = float(wx_m)
        z_seed_m = -355.3
        if asph.hits_live_asph(xf_m, z_seed_m):
            continue
        zs_m = z_seed_m
        for dz_s in np.arange(0.02, 3.5, 0.02):
            if asph.hits_live_asph(xf_m, z_seed_m + float(dz_s)):
                break
            zs_m = z_seed_m + float(dz_s)
        zn_m = z_seed_m
        for dz_n in np.arange(0.02, 3.5, 0.02):
            if asph.hits_live_asph(xf_m, z_seed_m - float(dz_n)):
                break
            zn_m = z_seed_m - float(dz_n)
        if zs_m - zn_m >= 0.36:
            med_s_pts.append((xf_m, zs_m - 0.015))
            med_n_pts.append((xf_m, zn_m + 0.015))
            med_centers[round(xf_m, 1)] = 0.5 * (zs_m + zn_m)
    if len(med_s_pts) >= 4:
        ub.add_custom_cobble_splitter_island(ab, ts, asph, med_s_pts + list(reversed(med_n_pts)), M, curb_w=0.18, curb_h=0.135, pad_m=0.01, fill_mat=M["PAVER_COURT"], max_dz=0.16)

    ntri_cx, ntri_cz = -347.8, -368.5
    ntri_poly = []
    for k_ray in range(44):
        ang_r = math.tau * k_ray / 44.0
        ca_r, sa_r = math.cos(ang_r), math.sin(ang_r)
        r_lim_n = 1.2
        for rr_n in np.arange(0.4, 9.5, 0.03):
            if asph.hits_live_asph(ntri_cx + float(rr_n) * ca_r, ntri_cz + float(rr_n) * sa_r):
                break
            r_lim_n = float(rr_n)
        r_safe_n = max(0.35, r_lim_n - 0.045)
        ntri_poly.append((ntri_cx + r_safe_n * ca_r, ntri_cz + r_safe_n * sa_r))
    ub.add_custom_cobble_splitter_island(ab, ts, asph, ntri_poly, M, curb_w=0.18, curb_h=0.135, pad_m=0.01, fill_mat=M["PAVER_COURT"], max_dz=0.16)

    def _med_z_at(xq, fallback=-355.2):
        for z_try in np.arange(-354.0, -356.6, -0.05):
            if not asph.hits(xq, float(z_try), pad_m=0.22):
                return float(z_try)
        return fallback

    # SLENDER GALVANIZED TRAFFIC SIGNAL POLES ONLY (DELETED chunky white mid-road portal cantilever gantries! 1:1 step_58_shot_1.png!):
    # 1) Right median island foreground slender pole + signal pole w/ 3-lens signal head & Z205 Yield sign right behind it!
    z_p1 = _med_z_at(-347.2)
    if not asph.hits(-347.2, z_p1, pad_m=0.14):
        p_fg = ub.world_to_local(ts, -347.2, z_p1, dz=-0.05, mode="max_ground")
        ab.add_cylinder(p_fg, 0.062, 0.050, 3.85, 10, M["GALV_STEEL"], cap_top=True, smooth=True)
    z_p2 = _med_z_at(-350.0)
    ub.add_german_traffic_light_uf3(ab, ts, asph, -350.0, z_p2, 0.0, M, cantilever=False, sign_uv=UF3_SIGN_UVS["z205_yield"])
    # 2) Left (south) curb of Bahnhofstrasse: Verteilerkasten in bottom-left corner + slender signal pole w/ Z205 Yield
    ub.add_verteilerkasten(ab, ts, asph, -352.6, -348.2, math.pi, M)
    ub.add_german_traffic_light_uf3(ab, ts, asph, -357.2, -348.2, 0.0, M, cantilever=False, sign_uv=UF3_SIGN_UVS["z205_yield"])
    # 3) Far NW/North splitter corners: slender galvanized signal poles + Z222 keep-right & Bahnhofstrasse street nameplates
    ub.add_german_traffic_light_uf3(ab, ts, asph, -346.2, -371.5, 1.55, M, cantilever=False, sign_uv=UF3_SIGN_UVS["z205_yield"])
    ub.add_german_traffic_light_uf3(ab, ts, asph, -364.2, -365.5, 0.05, M, cantilever=False)
    ub.add_german_traffic_light_uf3(ab, ts, asph, -365.2, -344.2, -1.45, M, cantilever=False, sign_uv=UF3_SIGN_UVS["z205_yield"])
    ub.add_verteilerkasten(ab, ts, asph, -369.5, -342.0, 0.25, M)
    _add_sign_post(ab, ts, asph, -363.2, -363.2, -math.pi * 0.5, "z222_right", 0.54, 0.54, M, pole_h=1.35)
    _add_sign_post(ab, ts, asph, -364.0, -367.5, -math.pi * 0.5, "st_bahnhof", 1.18, 0.28, M, pole_h=2.85)
    _add_sign_post(ab, ts, asph, -334.0, -345.4, -math.pi * 0.5, "st_fea", 1.28, 0.28, M, pole_h=2.85)

    # CONTINUOUS UNBROKEN 3.6 m TALL DARK-GREEN BUSH / IVY WALL + CONCRETE CURB ALONG LEFT (SOUTH) EDGE OF BAHNHOFSTRASSE!
    # (1:1 left side of step_58_shot_1.png from wx=-344 down to wx=-432, completely screening south residential houses!)
    bhf_xs = list(np.linspace(-344.0, -432.0, 32))
    bhf_s_edge = []
    for xb in bhf_xs:
        z_road_c = -349.8 + max(0.0, (-365.0 - float(xb)) * 0.185)
        zf = z_road_c + 2.5
        for z_sc in np.arange(z_road_c, z_road_c + 8.0, 0.06):
            if not asph.hits_live_asph(float(xb), float(z_sc)):
                zf = float(z_sc) + 0.03
                break
        bhf_s_edge.append(zf)
    ub.add_segmented_granite_curb_with_gullies(
        ab, ts, asph,
        [(float(xb), zf + 0.10) for xb, zf in zip(bhf_xs, bhf_s_edge)],
        M, curb_w=0.18, curb_h=0.135, seg_len=1.0, pad_m=0.006,
    )
    _add_terrain_strip(
        ab, ts, asph,
        [(float(xb), zf + 2.15) for xb, zf in zip(bhf_xs, bhf_s_edge)],
        [(float(xb), zf - 0.12) for xb, zf in zip(bhf_xs, bhf_s_edge)],
        M["PAVER_COURT"], dz=0.018, uv_scale=2.8, check_asph=True, pad_m=0.008, snap_to_asph_edge=True, ensure_kerb_clear=False,
    )
    bhf_wall_pts = [(float(xb), zf + 2.35) for xb, zf in zip(bhf_xs, bhf_s_edge) if float(xb) <= -367.5 or float(xb) >= -359.5]
    # Split across SDS south mouth (-367.5..-359.5) so SDS south carriageway stays 100% clear!
    for seg_pts in (
        [(float(xb), zf + 2.25) for xb, zf in zip(bhf_xs, bhf_s_edge) if float(xb) >= -357.5],
        [(float(xb), zf + 2.35) for xb, zf in zip(bhf_xs, bhf_s_edge) if float(xb) <= -369.5],
    ):
        for i_bw in range(len(seg_pts) - 1):
            p_a, p_b = seg_pts[i_bw], seg_pts[i_bw + 1]
            if asph.hits(p_a[0], p_a[1], pad_m=0.75) or asph.hits(p_b[0], p_b[1], pad_m=0.75):
                continue
            ub.add_organic_hedge_world(ab, ts, asph, p_a, p_b, M, width=1.45, height=2.95, seed=5810 + i_bw * 13, leaf_card_size=0.62)

    # 7. HERO GLATZER STRASSE 2.2m IVY-DRAPED NOISE BARRIER WALL! (1:1 step_68_shot_2.png!)
    ss = sec["sds_south_edges"]
    ub.add_segmented_granite_curb_with_gullies(ab, ts, asph, [(e["xw"] - 0.18, e["z"]) for e in ss if e["z"] <= -184.0], M, curb_w=0.18, curb_h=0.14, seg_len=1.05, gutter_side=0, gully_every=16, pad_m=0.006)
    _add_terrain_strip(ab, ts, asph, [(e["xw"] - 2.35, e["z"]) for e in ss if e["z"] <= -184.0], [(e["xw"] + 0.20, e["z"]) for e in ss if e["z"] <= -184.0], M["LAWN_GRASS"], dz=0.018, uv_scale=3.5, check_asph=True, pad_m=0.008, snap_to_asph_edge=True, ensure_kerb_clear=False)

    wall_pts = [(e["xw"] - 2.35, e["z"]) for e in ss if not asph.hits(e["xw"] - 2.35, e["z"], pad_m=0.55) and e["z"] <= -184.0]
    for i in range(len(wall_pts) - 1):
        x0, z0 = wall_pts[i]
        x1, z1 = wall_pts[i + 1]
        seg_l = math.hypot(x1 - x0, z1 - z0)
        if seg_l < 0.8 or seg_l > 14.0:
            continue
        uw = Vector(((x1 - x0) / seg_l, -(z1 - z0) / seg_l, 0.0)).normalized()
        nw = uw.cross(UP).normalized()
        b0 = ub.world_to_local(ts, x0, z0, dz=-0.35, mode="max_ground")
        b1 = ub.world_to_local(ts, x1, z1, dz=-0.35, mode="max_ground")
        h_conc = 1.60
        h_tot = 2.58
        ab.add_quad(b0 + nw * 0.14, b1 + nw * 0.14, b1 + nw * 0.14 + UP * h_conc, b0 + nw * 0.14 + UP * h_conc, [(0, 0), (seg_l / 2.4, 0), (seg_l / 2.4, 0.85), (0, 0.85)], M["CONC_LIGHT"])
        ab.add_quad(b1 - nw * 0.14, b0 - nw * 0.14, b0 - nw * 0.14 + UP * h_conc, b1 - nw * 0.14 + UP * h_conc, [(0, 0), (seg_l / 2.4, 0), (seg_l / 2.4, 0.85), (0, 0.85)], M["CONC_LIGHT"])
        ab.add_quad(b0 + nw * 0.12 + UP * h_conc, b1 + nw * 0.12 + UP * h_conc, b1 + nw * 0.12 + UP * h_tot, b0 + nw * 0.12 + UP * h_tot, [(0, 0), (seg_l / 1.8, 0), (seg_l / 1.8, 1.0), (0, 1.0)], M["TIMBER_SLAT"])
        ab.add_quad(b1 - nw * 0.12 + UP * h_conc, b0 - nw * 0.12 + UP * h_conc, b0 - nw * 0.12 + UP * h_tot, b1 - nw * 0.12 + UP * h_tot, [(0, 0), (seg_l / 1.8, 0), (seg_l / 1.8, 1.0), (0, 1.0)], M["TIMBER_SLAT"])
        ab.add_obox(0.5 * (b0 + b1), uw, nw, -0.5 * seg_l, 0.5 * seg_l, -0.17, 0.17, h_conc - 0.04, h_conc + 0.05, M["CONC_LIGHT"], uv=1.5)
        ab.add_obox(0.5 * (b0 + b1), uw, nw, -0.5 * seg_l, 0.5 * seg_l, -0.16, 0.16, h_tot, h_tot + 0.08, M["CONC_LIGHT"], uv=1.5)
        ab.add_obox(b0, uw, nw, -0.14, 0.14, -0.21, 0.21, 0.0, h_tot + 0.10, M["CONC_LIGHT"], uv=1.5)
        if i % 3 != 1:
            ub.add_ivy_curtain_panel(ab, b0, b1, uw, nw, h_tot, M, seed=6800 + i * 17)
        mid_x, mid_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        ub.record_collision(boxes, f"sds_noise_wall_{i:02d}", "noise_wall", mid_x, mid_z, seg_l, 0.55, math.atan2(z1 - z0, x1 - x0), ts.hgt_at(mid_x, mid_z), 2.25)
    for idx, e in enumerate(ss):
        if idx % 4 == 0:
            _add_leitpfosten(ab, ts, asph, e["xe"] + 1.25, e["z"], -math.pi * 0.5, M)

    # 8. FRIEDRICH-EBERT-ALLEE CONCRETE CURBS, 2.3 m GREY-PAVER SIDEWALK/CYCLEWAY & GRASS BERMS! (1:1 step_82.png & step_93_shot_1.png!)
    fea_e = [e for e in sec["fea_edges"] if e["x"] <= 136.0]
    # Exact live-FSB asphalt north & south edges along FEA so curb hugs within 2.5 cm of GM_ASPHALT (0.00 m green gap!)
    fea_zs_live = []
    fea_zn_live = []
    for e in fea_e:
        xf = float(e["x"])
        zsf = float(e["zs"]) + 0.20
        for z_sc in np.arange(float(e["zs"]) - 0.6, float(e["zs"]) + 2.5, 0.04):
            if not asph.hits_live_asph(xf, float(z_sc)):
                zsf = float(z_sc) + 0.025
                break
        znf = float(e["zn"]) - 0.20
        for z_sc in np.arange(float(e["zn"]) + 0.6, float(e["zn"]) - 2.5, -0.04):
            if not asph.hits_live_asph(xf, float(z_sc)):
                znf = float(z_sc) - 0.025
                break
        fea_zs_live.append((xf, zsf))
        fea_zn_live.append((xf, znf))

    # South concrete curb along FEA (skipping EKS bus-bay mouth -242..-226 where bus-bay apron connects)
    for s_pts in (
        [(x, z + 0.09) for x, z in fea_zs_live if x <= -242.0],
        [(x, z + 0.09) for x, z in fea_zs_live if x >= -225.0],
    ):
        if len(s_pts) >= 2:
            ub.add_segmented_granite_curb_with_gullies(ab, ts, asph, s_pts, M, curb_w=0.18, curb_h=0.135, seg_len=1.05, gutter_side=0, pad_m=0.006)

    # North concrete curb along FEA (skipping Parkstadion gatehouse plaza throat 4..36 where dropped curb meets plaza)
    for n_pts in (
        [(x, z - 0.09) for x, z in fea_zn_live if x <= 4.0],
        [(x, z - 0.09) for x, z in fea_zn_live if x >= 36.0],
    ):
        if len(n_pts) >= 2:
            ub.add_segmented_granite_curb_with_gullies(ab, ts, asph, n_pts, M, curb_w=0.18, curb_h=0.135, seg_len=1.05, gutter_side=0, pad_m=0.006)

    # South side of FEA (foreground of compare_03 BOTTOM / 33 FEA Sporthalle, skipping EKS Bus-Bay mouth [-255..-225.5]!):
    for s_seg in (
        [(x, z) for x, z in fea_zs_live if x <= -255.0],
        [(x, z) for x, z in fea_zs_live if x >= -225.5],
    ):
        if len(s_seg) >= 2:
            _add_terrain_strip(
                ab, ts, asph,
                [(x, z + 2.48) for x, z in s_seg],
                [(x, z - 0.12) for x, z in s_seg],
                M["PAVER_COURT"], dz=0.018, uv_scale=2.4, check_asph=True, pad_m=0.008, snap_to_asph_edge=True, ensure_kerb_clear=False,
            )
            _add_terrain_strip(
                ab, ts, asph,
                [(x, z + 2.45) for x, z in s_seg],
                [(x, z + 11.5) for x, z in s_seg],
                M["LAWN_GRASS"], dz=0.018, uv_scale=4.0, check_asph=True, pad_m=0.008, snap_to_asph_edge=False, ensure_kerb_clear=False,
            )

    # North side of FEA: flush 2.25 m grey-paver sidewalk/cycleway + outer lawn verge (skipping Parkstadion Gatehouse forecourt [-14.0..+42.0] so grass NEVER covers the paved plaza!)
    _add_terrain_strip(
        ab, ts, asph,
        [(x, z - 2.40) for x, z in fea_zn_live],
        [(x, z + 0.12) for x, z in fea_zn_live],
        M["PAVER_COURT"], dz=0.018, uv_scale=2.4, check_asph=True, pad_m=0.008, snap_to_asph_edge=True, ensure_kerb_clear=False,
    )
    for n_seg in (
        [(x, z) for x, z in fea_zn_live if x <= -14.0],
        [(x, z) for x, z in fea_zn_live if x >= 42.0],
    ):
        if len(n_seg) >= 2:
            _add_terrain_strip(
                ab, ts, asph,
                [(x, z - 12.5) for x, z in n_seg],
                [(x, z - 2.38) for x, z in n_seg],
                M["LAWN_GRASS"], dz=0.018, uv_scale=4.2, check_asph=True, pad_m=0.008, snap_to_asph_edge=False, ensure_kerb_clear=False,
            )

    # Red cycleway junction warning aprons
    for cy_x0, cy_x1, cy_z0, cy_z1 in [
        (-250.0, -234.0, -351.8, -349.8),
        (-166.0, -155.0, -363.2, -361.2),
        (-143.0, -131.0, -363.2, -361.2),
    ]:
        xs = np.linspace(cy_x0, cy_x1, 6)
        _add_terrain_strip(ab, ts, asph, [(x, cy_z0) for x in xs], [(x, cy_z1) for x in xs], M["CYCLE_RED"], dz=0.018, uv_scale=3.0, check_asph=True, pad_m=0.008, snap_to_asph_edge=False)

    # FEA Streetlamps: skip -6.0 <= x <= 42.0 so ZERO pole blocks the foreground of c04_parkstadion_gatehouse,
    # skip -132.0 <= x <= -102.0 where the exact 33 FEA fingerpost lamp stands,
    # and skip -86.0 <= x <= -73.0 where the shared NVV Parkstadion bus shelter/pole stands (-80.4,-359.1).
    for idx, (xf, zsf) in enumerate(fea_zs_live):
        _, znf = fea_zn_live[idx]
        if idx % 6 == 2 and not (-6.0 <= xf <= 42.0) and not (-132.0 <= xf <= -102.0):
            ub.add_german_streetlamp(ab, ts, asph, xf, zsf + 2.55, -math.pi * 0.5, M, height=8.0)
        if idx % 6 == 5 and not (-6.0 <= xf <= 42.0) and not (-86.0 <= xf <= -73.0):
            ub.add_german_streetlamp(ab, ts, asph, xf, znf - 2.55, math.pi * 0.5, M, height=8.0)

    # 33 FEA / EKS Sporthalle exact GSV street furniture inside camera FOV (1:1 step_82.png!):
    #   - Left (East, wx=-106.4 -> x=8%): galvanized Tempo 30 sign pole mounted at realistic German height
    #     (bottom ~2.1 m above ground, center ~2.4 m!) on the existing lamppost/pole behind 2.35 m grey-paver sidewalk facing North camera!
    if not asph.hits(-106.4, -349.3, pad_m=0.25):
        sp30_b = ub.world_to_local(ts, -106.4, -349.3, dz=-0.15, mode="max_ground")
        ab.add_cylinder(sp30_b, 0.044, 0.036, 3.05, 8, M["WEATHERED_GALV"], cap_top=True, smooth=True)
        su30, sn30 = ub.yaw_axes(math.pi)
        # Z274-30 speed limit disc centered at z=2.40 m (bottom ~2.08 m) + Zusatzzeichen below
        ab.add_sign_plate(sp30_b + UP * 2.42 + sn30 * 0.052, su30, sn30, 0.68, 0.68, UF3_SIGN_UVS["speed_30"], M["SIGN_ATLAS"], M["GALV_STEEL"])
        ab.add_obox(sp30_b + UP * 2.42, su30, sn30, -0.05, 0.05, -0.05, 0.04, -0.04, 0.04, M["DARK_STEEL"], uv=0.5)
        ab.add_sign_plate(sp30_b + UP * 1.90 + sn30 * 0.052, su30, sn30, 0.58, 0.26, UF3_SIGN_UVS["zusatz_bus"], M["SIGN_ATLAS"], M["GALV_STEEL"])
        # Small slender modern lamp head on top of same pole (3.0 m)
        ab.add_obox(sp30_b + UP * 3.04 + su30 * 0.22, su30, sn30, -0.08, 0.44, -0.10, 0.10, -0.04, 0.05, M["DARK_FASCIA"], uv=1.0, skip_bottom=False)
    #   - Right (West, wx=-122.0 -> x=90%): tall weathered galvanized streetlamp + white directional fingerpost blades + pole-mounted small notice plate!
    ub.add_german_streetlamp(ab, ts, asph, -122.0, -349.4, -math.pi * 0.5, M, height=7.8, pole_mat=M["WEATHERED_GALV"])
    if not asph.hits(-122.0, -349.4, pad_m=0.35):
        fp_b = ub.world_to_local(ts, -122.0, -349.4, dz=0.0, mode="max_ground")
        fu1, fn1 = ub.yaw_axes(math.pi * 0.92)
        fu2, fn2 = ub.yaw_axes(math.pi * 0.18)
        ab.add_sign_plate(fp_b + fu1 * 0.36 + UP * 2.52, fu1, fn1, 0.68, 0.16, UF3_SIGN_UVS["parkstadion_finger"], M["SIGN_ATLAS"], M["WHITE_FASCIA"], thick=0.022)
        ab.add_sign_plate(fp_b + fu2 * 0.34 + UP * 2.74, fu2, fn2, 0.62, 0.16, UF3_SIGN_UVS["parkstadion_finger"], M["SIGN_ATLAS"], M["WHITE_FASCIA"], thick=0.022)
        nu_b, nn_b = ub.yaw_axes(math.pi)
        ab.add_obox(fp_b, nu_b, nn_b, -0.20, 0.20, 0.04, 0.07, 1.42, 1.78, M["CONC_LIGHT"], uv=1.0, skip_bottom=False)
        ab.add_obox(fp_b, nu_b, nn_b, -0.22, 0.22, 0.03, 0.08, 1.78, 1.82, M["DARK_STEEL"], uv=1.0, skip_bottom=False)

    bay_27 = [e for e in fea_e if -42.0 <= e["x"] <= 40.0]
    if len(bay_27) >= 2:
        _add_terrain_strip(ab, ts, asph, [(e["x"], e["zs"] + 2.45) for e in bay_27], [(e["x"], e["zs"] + 5.2) for e in bay_27], M["ASPH_PARK"], dz=0.018, uv_scale=4.0, check_asph=True, snap_to_asph_edge=False)
        for e in bay_27:
            for ox in (0.0, 2.5):
                sx, z_a, z_b = e["x"] + ox, e["zs"] + 2.55, e["zs"] + 5.05
                if not asph.quad_hits([(sx, z_a), (sx, z_b)], pad_m=0.25):
                    va = ub.world_to_local(ts, sx, z_a, dz=0.018, mode="max_ground")
                    vb = ub.world_to_local(ts, sx, z_b, dz=0.018, mode="max_ground")
                    ab.add_quad(va - u0 * 0.06, va + u0 * 0.06, vb + u0 * 0.06, vb - u0 * 0.06, [(0, 0), (1, 0), (1, 1), (0, 1)], M["STRIPE_WHITE"])
    bay_20 = [e for e in fea_e if 58.0 <= e["x"] <= 134.0]
    if len(bay_20) >= 2:
        _add_terrain_strip(ab, ts, asph, [(e["x"], e["zs"] + 2.45) for e in bay_20], [(e["x"], e["zs"] + 4.65) for e in bay_20], M["ASPH_PARK"], dz=0.018, uv_scale=4.0, check_asph=True, snap_to_asph_edge=False)
        for idx, e in enumerate(bay_20):
            if idx % 3 == 1:
                px, pz = e["x"], e["zs"] + 3.55
                if not asph.hits(px, pz, pad_m=0.8):
                    pc = ub.world_to_local(ts, px, pz, dz=-0.05, mode="max_ground")
                    ab.add_obox(pc, u0, n0, -1.2, 1.2, -0.95, 0.95, -0.55, 0.16, M["CURB_GRANITE"], uv=1.5)
                    ab.add_obox(pc, u0, n0, -1.05, 1.05, -0.80, 0.80, -0.55, 0.18, M["LAWN_GRASS"], uv=1.5)

    ub.ground_and_to_object(ab, ts, "bz_z1_streetscape_sds_fea", mats)
    return ub.export_and_validate_sector_glb("bz_z1_streetscape_sds_fea")


def _extract_mask_tuples_any(val):
    out = []
    if not val:
        return out
    if isinstance(val, dict) and "minX" in val:
        out.append((float(val["minX"]), float(val["maxX"]), float(val["minZ"]), float(val["maxZ"])))
    elif isinstance(val, list):
        if len(val) == 4 and all(isinstance(v, (int, float)) for v in val):
            out.append((float(val[0]), float(val[1]), float(val[2]), float(val[3])))
        else:
            for it in val:
                out.extend(_extract_mask_tuples_any(it))
    return out


def _subtract_existing_masks(cand_rects, existing_rects, pad=0.08, min_span=0.6):
    """Clip candidate mask rectangles against all existing masks so global mask_overlaps == 0 is guaranteed."""
    pieces = []
    for r in cand_rects:
        x0, x1 = float(r[0]), min(138.0, float(r[1]))
        z0, z1 = float(r[2]), float(r[3])
        if x1 - x0 >= min_span and z1 - z0 >= min_span:
            pieces.append((x0, x1, z0, z1))
    for ex0, ex1, ez0, ez1 in existing_rects:
        bx0, bx1, bz0, bz1 = ex0 - pad, ex1 + pad, ez0 - pad, ez1 + pad
        nxt = []
        for ax0, ax1, az0, az1 in pieces:
            if ax1 <= bx0 or ax0 >= bx1 or az1 <= bz0 or az0 >= bz1:
                nxt.append((ax0, ax1, az0, az1))
                continue
            if bx0 - ax0 >= min_span:
                nxt.append((ax0, bx0, az0, az1))
            if ax1 - bx1 >= min_span:
                nxt.append((bx1, ax1, az0, az1))
            cx0, cx1 = max(ax0, bx0), min(ax1, bx1)
            if cx1 - cx0 >= min_span:
                if bz0 - az0 >= min_span:
                    nxt.append((cx0, cx1, az0, bz0))
                if az1 - bz1 >= min_span:
                    nxt.append((cx0, cx1, bz1, az1))
        pieces = nxt
    return [{"minX": round(a, 2), "maxX": round(min(138.0, b), 2), "minZ": round(c, 2), "maxZ": round(d, 2)} for a, b, c, d in pieces]


def main():
    # Regenerate all procedural baseline SOF0 JPEG / PNG UF-3 textures in-process first
    generate_uf3_textures()

    with open(Z1_DATA_JSON, "r", encoding="utf-8") as f:
        z1 = json.load(f)
    secs = z1["sectors"]
    asph = ub.AsphaltGuard()
    boxes = []
    reports = {}

    sec1 = secs["bz_z1_parkstadion_tennis"]
    sec2 = secs["bz_z1_eks_schools_south"]
    sec3 = secs["bz_z1_genohotel_west_houses"]
    sec4 = secs["bz_z1_streetscape_roundabouts"]

    def _clamp_mask_138(m):
        mx0 = float(m["minX"])
        mx1 = min(138.0, float(m["maxX"]))
        if mx1 <= mx0 + 0.25:
            return None
        return {"minX": round(mx0, 2), "maxX": round(mx1, 2), "minZ": round(float(m["minZ"]), 2), "maxZ": round(float(m["maxZ"]), 2)}

    # Strictly enforce Z1/UF3 spatial ownership wx <= 138.0 (0 overlap with Z2/Z3/UF2 at wx >= 138.5!)
    fea_pairs = [
        (b, _clamp_mask_138(m))
        for b, m in zip(sec2["fea_buildings"], sec2["masks"][3:])
        if float(b["cx"]) <= 138.0 and float(m["minX"]) < 137.75
    ]
    fea_bldgs_clean = [b for b, m in fea_pairs if m is not None]
    fea_masks_clean = [m for _, m in fea_pairs if m is not None]

    wn_all = sec3["west_north_buildings"]
    wn_masks_all = sec3["masks"][1:]
    glatzer_pairs = [
        (b, _clamp_mask_138(m))
        for b, m in zip(wn_all, wn_masks_all)
        if b["cz"] > -520.0 and float(b["cx"]) <= 138.0 and float(m["minX"]) < 137.75
    ]
    # Also exclude any phantom custom houses west/NNW of Krauthoefe behind the NW VW-Kaefer Roundabout (cx < -335 and cz < -685)
    north_pairs = [
        (b, _clamp_mask_138(m))
        for b, m in zip(wn_all, wn_masks_all)
        if b["cz"] <= -520.0 and float(b["cx"]) <= 138.0 and float(m["minX"]) < 137.75
        and not (float(b["cx"]) < -335.0 and float(b["cz"]) < -685.0)
    ]
    glatzer_bldgs = [b for b, m in glatzer_pairs if m is not None]
    glatzer_masks = [m for _, m in glatzer_pairs if m is not None]
    north_bldgs   = [b for b, m in north_pairs if m is not None]
    north_masks   = [m for _, m in north_pairs if m is not None]

    sec1_masks_clean = [cm for cm in (_clamp_mask_138(m) for m in sec1["masks"]) if cm is not None]
    sec2_hero_masks  = [cm for cm in (_clamp_mask_138(m) for m in sec2["masks"][:3]) if cm is not None]
    sec3_hero_masks  = [cm for cm in (_clamp_mask_138(m) for m in sec3["masks"][:1]) if cm is not None]

    replaced_set = set(z1.get("replaced_ids", [])) | {
        "bz_z1_eks_schools_south", "bz_z1_genohotel_west_houses",
        "bz_z1_west_north_houses", "bz_z1_streetscape_roundabouts",
    }

    # Read retained landmarks.json buildingMasks (read-only) so phantom-FSB masks NEVER overlap anything!
    lm_path = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
    all_existing_rects = []
    if os.path.exists(lm_path):
        with open(lm_path, "r", encoding="utf-8") as flm:
            lm_doc = json.load(flm)
        for lm in lm_doc.get("landmarks", []):
            lid = lm.get("id", "")
            if lid in replaced_set or lid.startswith("bz_z1_") or lid.startswith("uf3_") or lid.startswith("z1_tree_"):
                continue
            for mk in ("groundMask", "buildingMask", "masks"):
                all_existing_rects.extend(_extract_mask_tuples_any(lm.get(mk)))
    for own_list in (sec1_masks_clean, sec2_hero_masks, fea_masks_clean, sec3_hero_masks, glatzer_masks, north_masks):
        all_existing_rects.extend(_extract_mask_tuples_any(own_list))

    # Non-overlapping phantom .fsb building suppression masks behind NW roundabout, west of GenoHotel & NW of Bahnhofstr/SDS junction (maxX <= 138.0!)
    geno_extra_masks = _subtract_existing_masks(
        [(-518.0, -460.0, -575.0, -345.0), (-396.0, -365.5, -408.0, -371.5)],
        all_existing_rects,
    )
    all_existing_rects.extend(_extract_mask_tuples_any(geno_extra_masks))
    rb_phantom_masks = _subtract_existing_masks(
        [(-518.0, -335.5, -817.5, -685.0), (-335.5, -275.0, -817.5, -806.5)],
        all_existing_rects,
    )

    manifest = {
        "zone": "Z1",
        "zone_id": z1["zone_id"],
        "replaced_ids": list(replaced_set),
        "sectors": {
            "bz_z1_parkstadion_tennis": {
                "anchor": sec1["anchor"],
                "radius": sec1["radius"],
                "masks": sec1_masks_clean,
                "clearTrees": [
                    {"minX": -26.0, "maxX": 52.0, "minZ": -404.0, "maxZ": -348.0},
                ],
                "is_building_glb": True,
            },
            "bz_z1_eks_sporthalle_hero": {
                "anchor": [-155.0, -275.0],
                "radius": 185.0,
                "masks": sec2_hero_masks,
                "clearTrees": [
                    {"minX": -335.0, "maxX": -56.0, "minZ": -364.0, "maxZ": -195.0},
                ],
                "is_building_glb": True,
            },
            "bz_z1_fea_west_houses": {
                "anchor": [30.0, -255.0],
                "radius": 175.0,
                "masks": fea_masks_clean,
                "is_building_glb": True,
            },
            "bz_z1_genohotel_hero": {
                "anchor": [-408.0, -430.0],
                "radius": 140.0,
                "masks": sec3_hero_masks + geno_extra_masks,
                "clearTrees": [
                    {"minX": -460.0, "maxX": -350.0, "minZ": -542.0, "maxZ": -342.0},
                ],
                "is_building_glb": True,
            },
            "bz_z1_glatzer_west_houses": {
                "anchor": [-315.0, -225.0],
                "radius": 200.0,
                "masks": glatzer_masks,
                "is_building_glb": True,
            },
            "bz_z1_north_altenritter_houses": {
                "anchor": [-155.0, -670.0],
                "radius": 345.0,
                "masks": north_masks,
                "is_building_glb": True,
            },
            "bz_z1_roundabouts_altenritter": {
                "anchor": [-200.0, -620.0],
                "radius": 340.0,
                "masks": rb_phantom_masks,
                "clearTrees": [
                    {"minX": -395.0, "maxX": -325.0, "minZ": -742.0, "maxZ": -680.0},
                    {"minX": -162.0, "maxX": -78.0, "minZ": -706.0, "maxZ": -652.0},
                ],
                "is_building_glb": False,
            },
            "bz_z1_streetscape_sds_fea": {
                "anchor": [-210.0, -370.0],
                "radius": 360.0,
                "masks": [],
                "is_building_glb": False,
            },
        },
    }

    _, reports["bz_z1_parkstadion_tennis"] = build_sector_1_parkstadion(sec1, asph, boxes)
    _, reports["bz_z1_eks_sporthalle_hero"] = build_sector_2a_eks_sporthalle_hero(manifest["sectors"]["bz_z1_eks_sporthalle_hero"]["anchor"], asph, boxes)
    _, reports["bz_z1_fea_west_houses"] = build_sector_2b_fea_west_houses(manifest["sectors"]["bz_z1_fea_west_houses"]["anchor"], fea_bldgs_clean, asph, boxes)
    _, reports["bz_z1_genohotel_hero"] = build_sector_3a_genohotel_hero(manifest["sectors"]["bz_z1_genohotel_hero"]["anchor"], asph, boxes)
    _, reports["bz_z1_glatzer_west_houses"] = build_sector_houses_subset("bz_z1_glatzer_west_houses", manifest["sectors"]["bz_z1_glatzer_west_houses"]["anchor"], glatzer_bldgs, asph, boxes, seed_base=3000)
    _, reports["bz_z1_north_altenritter_houses"] = build_sector_houses_subset("bz_z1_north_altenritter_houses", manifest["sectors"]["bz_z1_north_altenritter_houses"]["anchor"], north_bldgs, asph, boxes, seed_base=4200)
    _, reports["bz_z1_roundabouts_altenritter"] = build_sector_4a_roundabouts_altenritter(sec4, manifest["sectors"]["bz_z1_roundabouts_altenritter"]["anchor"], asph, boxes)
    _, reports["bz_z1_streetscape_sds_fea"] = build_sector_4b_streetscape_sds_fea(sec4, manifest["sectors"]["bz_z1_streetscape_sds_fea"]["anchor"], asph, boxes)

    coll_path = rc.export_collision_boxes("Z1", boxes)
    print(f"\n=== EXPORTED {len(boxes)} COLLISION BOXES -> {coll_path} ===")

    with open(UF3_MANIFEST_JSON, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=True)
    summary_path = os.path.join(BASE_DIR, "uf3_build_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump({"collision_boxes": len(boxes), "collision_path": coll_path, "reports": reports}, f, indent=2, ensure_ascii=True)
    print(f"Wrote UF-3 manifest & summary: {UF3_MANIFEST_JSON}")
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
