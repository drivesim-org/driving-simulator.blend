#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-094 Cycle 5 helpers:
  1. Varied grass / soil / forest-floor / creek-shingle ground patches + dense alpha-MASK shrub understory
     along forest edges, Geilebach corridor, and yard boundaries.
  2. Crisp window frames / mullions / sills + warm Hessian retail facades with street-facing shopfronts.
  3. Paved parking layby pads (asphalt/cobble + granite edge stones) + bay lines under parked cars.
  4. Stone Geilebach bridge parapets + culvert wing walls + creek rock bed/boulders (no opaque water).
  5. Coherent closed yards with gates (de-duplicated against hedges) + extra yard sets + extra forest props.
  6. Extra smooth hillside sidewalk ribbons + e1a Erlenloch North density fill.
"""
from __future__ import annotations

import math
import random

import numpy as np

from mapkit import furniture_de


# ---------------------------------------------------------------------------
# Materials + texture budget control
# ---------------------------------------------------------------------------

def register_c5_mats(scene):
    """Register Cycle 5 solid/PBR mats and cap PBR texture dims at 256px for headroom."""
    mb = scene.mat_bank
    # Cap PBR diffuse/normal/rough maps at 256px -> frees 0.3-0.8 MiB per block for rich detail geometry.
    try:
        for _k, spec in list(mb._tex_specs.items()):
            if isinstance(spec, dict) and int(spec.get("max_dim", 512)) > 256:
                spec["max_dim"] = 256
    except Exception as e:
        print("c5 tex cap warn:", e)

    # Muted varied ground PBR materials (256px, baseline SOF0)
    try:
        mb._tex_specs["C5MeadowDryDE"] = {
            "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg", "rough": None,
            "tint": (0.82, 0.99, 0.56), "roughness": 0.95, "metallic": 0.0,
            "nor_strength": 0.45, "max_dim": 256,
        }
        mb._tex_specs["C5ForestFloorDE"] = {
            "diff": "concrete_layers_02_diff.jpg", "nor": "concrete_layers_02_nor.jpg", "rough": None,
            "tint": (0.74, 0.88, 0.50), "roughness": 0.95, "metallic": 0.0,
            "nor_strength": 0.65, "max_dim": 256,
        }
        mb._tex_specs["C5CreekShingleDE"] = {
            "diff": "cobblestone_05_diff.jpg", "nor": "cobblestone_05_nor.jpg", "rough": None,
            "tint": (0.72, 0.68, 0.56), "roughness": 0.88, "metallic": 0.0,
            "nor_strength": 0.85, "max_dim": 256,
        }
    except Exception as e:
        print("c5 pbr mat warn:", e)

    # Cycle 6: brighten wall plaster + plinth tints so shade sides read warm, not charcoal
    try:
        for _k, _tint in (("plaster_cream_de", (1.27, 1.21, 1.06)), ("plaster_warm_de", (1.20, 1.07, 0.93)),
                          ("plaster_grey_de", (0.88, 0.86, 0.82)), ("plinth_dark_de", (0.76, 0.73, 0.68))):
            if _k in mb._tex_specs:
                mb._tex_specs[_k]["tint"] = _tint
        mb._tex_specs["C5MeadowSiennaDE"] = {
            "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg", "rough": None,
            "tint": (0.86, 0.93, 0.55), "roughness": 0.95, "metallic": 0.0,
            "nor_strength": 0.45, "max_dim": 256,
        }
        mb._tex_specs["C5MeadowMossDE"] = {
            "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg", "rough": None,
            "tint": (0.70, 0.90, 0.50), "roughness": 0.95, "metallic": 0.0,
            "nor_strength": 0.45, "max_dim": 256,
        }
    except Exception as e:
        print("c6 tint warn:", e)

    # Solid-color materials (zero embedded texture bytes)
    for name, rgb, rough, metal, spec in [
        ("PlasterPeachDE", (0.86, 0.72, 0.58), 0.84, 0.0, 0.22),
        ("GrassMeadowOliveDE", (0.32, 0.36, 0.19), 0.94, 0.0, 0.14),
        ("GrassMeadowDeepDE", (0.25, 0.30, 0.16), 0.94, 0.0, 0.12),
        ("GardenBankSoilDE", (0.27, 0.21, 0.14), 0.94, 0.0, 0.12),
        ("LaybyPavingDE", (0.21, 0.22, 0.24), 0.90, 0.0, 0.22),
        ("CobbleLaybyDE", (0.22, 0.23, 0.25), 0.90, 0.0, 0.20),
        ("LaybyEdgeStoneDE", (0.47, 0.46, 0.42), 0.88, 0.0, 0.20),
        ("BridgeStoneWallDE", (0.46, 0.43, 0.37), 0.92, 0.0, 0.16),
        ("BridgeStoneDarkDE", (0.31, 0.29, 0.25), 0.93, 0.0, 0.14),
        ("CreekRockDE", (0.39, 0.37, 0.33), 0.93, 0.0, 0.16),
        ("CreekRockDarkDE", (0.22, 0.22, 0.21), 0.94, 0.0, 0.14),
        ("CreekBedSiltDE", (0.19, 0.17, 0.14), 0.95, 0.0, 0.12),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Low-level geometry helpers
# ---------------------------------------------------------------------------

def _pt_off_asph(scene, x, z, pad=0.55):
    if scene.is_asphalt(x, z):
        return False
    for r in (pad, pad * 0.5):
        for k in range(8):
            a = k * math.pi * 0.25
            if scene.is_asphalt(x + r * math.cos(a), z + r * math.sin(a)):
                return False
    return True


def _surf_y(scene, x, z):
    try:
        return float(scene.fsb.surface_y(x, z, mode="max_ground"))
    except Exception:
        return float(scene.fsb.hgt_at(x, z))


def _pt_in_poly(px, pz, poly):
    n = len(poly)
    if n < 3:
        return False
    if poly[0][0] == poly[-1][0] and poly[0][1] == poly[-1][1]:
        n -= 1
    inside = False
    j = n - 1
    for i in range(n):
        xi, zi = float(poly[i][0]), float(poly[i][1])
        xj, zj = float(poly[j][0]), float(poly[j][1])
        if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / (zj - zi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _near_building(px, pz, bld_polys, dist=2.2):
    if not bld_polys:
        return False
    for bx0, bx1, bz0, bz1, poly in bld_polys:
        if bx0 - dist <= px <= bx1 + dist and bz0 - dist <= pz <= bz1 + dist:
            if _pt_in_poly(px, pz, poly):
                return True
            for j in range(len(poly)):
                if math.hypot(px - float(poly[j][0]), pz - float(poly[j][1])) < dist:
                    return True
    return False


def _emit_up_tri(scene, p0, p1, p2, mat, uv_s=0.35):
    """Emit an upward-facing world triangle with planar UVs."""
    la = scene.to_local(*p0)
    lb = scene.to_local(*p1)
    lc = scene.to_local(*p2)
    e1x, e1y = lb[0] - la[0], lb[1] - la[1]
    e2x, e2y = lc[0] - la[0], lc[1] - la[1]
    if e1x * e2y - e1y * e2x < 0.0:
        lb, lc = lc, lb
    iv = scene.mesh.add_vert
    idx = [iv(*la), iv(*lb), iv(*lc)]
    uvs = [(la[0] * uv_s, la[1] * uv_s), (lb[0] * uv_s, lb[1] * uv_s), (lc[0] * uv_s, lc[1] * uv_s)]
    scene.mesh.add_face(idx, mat, uvs=uvs, smooth=False)


# ---------------------------------------------------------------------------
# 1. Varied ground patches + dense shrub/brush understory
# ---------------------------------------------------------------------------

GROUND_PATCH_MATS = [
    "C5MeadowDryDE", "C5MeadowDryDE", "C5ForestFloorDE", "C5ForestFloorDE",
    "GrassMeadowOliveDE", "GrassMeadowOliveDE", "GrassMeadowDeepDE", "GardenBankSoilDE",
]


def add_ground_patch_c5(scene, cx, cz, radius, seed=1, mat=None, bld_polys=None, segs=12):
    """Irregular terrain-conforming ground-cover patch (>9m span, flush +0.036m, 0 road hits)."""
    rng = random.Random(seed)
    if radius < 4.8:
        radius = 4.8
    # Verify every ring point + midpoints + center off asphalt
    if not _pt_off_asph(scene, cx, cz, pad=1.1):
        return False
    if _near_building(cx, cz, bld_polys, dist=1.6):
        return False
    rot = rng.uniform(0.0, math.tau)
    outer = []
    for k in range(segs):
        ang = rot + k * math.tau / segs
        r = radius * rng.uniform(0.88, 1.14)
        x, z = cx + r * math.cos(ang), cz + r * math.sin(ang)
        if not _pt_off_asph(scene, x, z, pad=0.95):
            return False
        if _near_building(x, z, bld_polys, dist=1.2):
            return False
        outer.append((x, z))
    inner = []
    for k in range(segs):
        ang = rot + (k + 0.32) * math.tau / segs
        r = radius * rng.uniform(0.50, 0.62)
        x, z = cx + r * math.cos(ang), cz + r * math.sin(ang)
        if scene.is_asphalt(x, z):
            return False
        inner.append((x, z))

    m = mat if mat else rng.choice(GROUND_PATCH_MATS)
    lift = 0.036
    cy = _surf_y(scene, cx, cz) + lift + 0.01
    c_l = scene.to_local(cx, cy, cz)
    o_y = [_surf_y(scene, x, z) + lift for (x, z) in outer]
    i_y = [_surf_y(scene, x, z) + lift for (x, z) in inner]
    # Emit via _emit_up_tri (each call adds verts; ~22 tris per patch)
    for k in range(segs):
        j = (k + 1) % segs
        p_c = (cx, cy, cz)
        p_i0 = (inner[k][0], i_y[k], inner[k][1])
        p_i1 = (inner[j][0], i_y[j], inner[j][1])
        p_o0 = (outer[k][0], o_y[k], outer[k][1])
        p_o1 = (outer[j][0], o_y[j], outer[j][1])
        _emit_up_tri(scene, p_c, p_i0, p_i1, m)
        _emit_up_tri(scene, p_i0, p_o0, p_o1, m)
        _emit_up_tri(scene, p_i0, p_o1, p_i1, m)
    return True


def add_ground_patches_c5(scene, rect, bld_polys, count=28, seed=1, min_sep=7.0):
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    placed = []
    n_ok = 0
    tries = 0
    while n_ok < count and tries < count * 60:
        tries += 1
        wx = rng.uniform(x0 + 9.0, x1 - 9.0)
        wz = rng.uniform(z0 + 9.0, z1 - 9.0)
        if any(math.hypot(wx - p[0], wz - p[1]) < min_sep for p in placed):
            continue
        rad = rng.uniform(5.0, 7.6)
        try:
            if add_ground_patch_c5(scene, wx, wz, rad, seed=seed * 7 + n_ok * 31, bld_polys=bld_polys):
                placed.append((wx, wz))
                n_ok += 1
        except Exception as e:
            print("ground patch warn:", e)
    return n_ok


def add_shrub_cluster_c5(scene, wx, wz, seed=1, height=1.45, spread=0.78):
    """Multi-card alpha-MASK shrub/brush cluster buried into terrain (0 levitation)."""
    rng = random.Random(seed)
    gy = _surf_y(scene, wx, wz)
    n_cards = rng.randint(5, 7)
    for k in range(n_cards):
        ang = rng.uniform(0.0, math.tau)
        ox = rng.uniform(-spread, spread) * 0.72
        oz = rng.uniform(-spread, spread) * 0.72
        h = height * rng.uniform(0.70, 1.18)
        half_u = 0.54 * rng.uniform(0.82, 1.28)
        half_v = h * 0.5 + 0.16
        cy = gy + h * 0.5 - 0.20
        c_loc = scene.to_local(wx + ox, cy, wz + oz)
        yaw_u = ang
        tilt = rng.uniform(-0.24, 0.24)
        u_vec = (math.cos(yaw_u), math.sin(yaw_u), tilt)
        v_vec = (-math.sin(yaw_u) * 0.22, math.cos(yaw_u) * 0.22, 0.94)
        mat_c = "BotanicalLeafMaskDE" if (k % 3 != 0) else "BotanicalLeafDarkDE"
        scene.add_foliage_card(c_loc, u_vec, v_vec, half_u, half_v, mat_name=mat_c)


def add_understory_scatter_c5(scene, rect, bld_polys, count=48, seed=1, min_bld_dist=6.5, min_sep=3.8):
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    placed = []
    n_ok = 0
    tries = 0
    while n_ok < count and tries < count * 40:
        tries += 1
        wx = rng.uniform(x0 + 4.0, x1 - 4.0)
        wz = rng.uniform(z0 + 4.0, z1 - 4.0)
        if not _pt_off_asph(scene, wx, wz, pad=1.35):
            continue
        if _near_building(wx, wz, bld_polys, dist=min_bld_dist):
            continue
        if any(math.hypot(wx - p[0], wz - p[1]) < min_sep for p in placed):
            continue
        try:
            add_shrub_cluster_c5(scene, wx, wz, seed=seed * 3 + n_ok * 17,
                                 height=rng.uniform(1.05, 1.75), spread=rng.uniform(0.62, 0.92))
            placed.append((wx, wz))
            n_ok += 1
        except Exception:
            continue
    return n_ok


def add_shrub_line_c5(scene, pts, bld_polys, side=0, spacing=3.1, lat_off=2.7, jitter=1.15,
                      seed=1, height=1.55):
    """Dense brush/shrub understory along a polyline (both sides if side==0 or only one side)."""
    rng = random.Random(seed)
    n_ok = 0
    sides = (-1.0, 1.0) if side == 0 else (float(side),)
    for si, sgn in enumerate(sides):
        acc = 0.0
        for i in range(len(pts) - 1):
            ax, az = float(pts[i][0]), float(pts[i][1])
            bx, bz = float(pts[i + 1][0]), float(pts[i + 1][1])
            dx, dz = bx - ax, bz - az
            L = math.hypot(dx, dz)
            if L < 0.5:
                continue
            ux, uz = dx / L, dz / L
            nx, nz = -uz * sgn, ux * sgn
            d = acc
            while d <= L:
                px = ax + ux * d + nx * (lat_off + rng.uniform(-jitter, jitter))
                pz = az + uz * d + nz * (lat_off + rng.uniform(-jitter, jitter))
                d += spacing * rng.uniform(0.8, 1.3)
                if not _pt_off_asph(scene, px, pz, pad=1.25):
                    continue
                if _near_building(px, pz, bld_polys, dist=2.4):
                    continue
                try:
                    add_shrub_cluster_c5(scene, px, pz, seed=seed * 11 + si * 97 + n_ok * 23,
                                         height=height * rng.uniform(0.78, 1.22),
                                         spread=rng.uniform(0.64, 0.95))
                    n_ok += 1
                except Exception:
                    pass
            acc = (acc - L) % max(0.1, spacing)


# ---------------------------------------------------------------------------
# 3. Paved parking layby pads + grounded parked cars
# ---------------------------------------------------------------------------

def add_parking_pad_c5(scene, wx, wz, heading_deg, pad_len=5.45, pad_wid=2.65,
                       pad_mat="LaybyPavingDE", kerb_mat="LaybyEdgeStoneDE"):
    """Terrain-conforming paved layby pad under a parked car: bevel-style granite edge kerb + paved top."""
    import ks094_c3_helpers as c3
    rad = math.radians(heading_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def l2w(u, v):
        return (wx + u * ca + v * sa, wz - u * sa + v * ca)

    # All sample points strictly off asphalt (with margin) and within sector bounds
    hl, hw = pad_len * 0.5, pad_wid * 0.5
    for u in (-hl, -hl * 0.5, 0.0, hl * 0.5, hl):
        for v in (-hw, 0.0, hw):
            qx, qz = l2w(u, v)
            if not (1505.0 <= qx <= 2595.0 and -10695.0 <= qz <= -9555.0):
                return False
            if scene.is_asphalt(qx, qz):
                return False
            # extra margin around rim
            if abs(u) > hl * 0.7 and scene.is_asphalt(qx + sa * 0.25 * (1 if v >= 0 else -1),
                                                      qz + ca * 0.25 * (1 if v >= 0 else -1)):
                return False

    # Sample terrain grid 3 x 2 for pad top
    us = [-hl, 0.0, hl]
    vs = [-hw, 0.0, hw]
    gy = [[_surf_y(scene, *l2w(u, v)) for v in vs] for u in us]
    ymax = max(max(row) for row in gy)
    ymin = min(min(row) for row in gy)
    if ymax - ymin > 0.85:
        return False
    # Pad top follows terrain at +0.035..0.045 above max_ground, clamped range
    for iu in range(2):
        for iv in range(2):
            qpts = []
            for (du, dv) in ((us[iu], vs[iv]), (us[iu + 1], vs[iv]), (us[iu + 1], vs[iv + 1]), (us[iu], vs[iv + 1])):
                gx, gz = l2w(du, dv)
                gyv = max(_surf_y(scene, gx, gz), ymax - 0.045) + 0.036
                qpts.append((gx, gyv, gz))
            c3.emit_up_quad(scene, qpts, pad_mat, uv_rect=(0.0, 0.0, 1.6, 0.85))

    # Low granite-paver edge kerb around pad perimeter (4 sides, 4-vert strips)
    perim = [(-hl, -hw, hl, -hw), (hl, -hw, hl, hw), (hl, hw, -hl, hw), (-hl, hw, -hl, -hw)]
    for (u0, v0, u1, v1) in perim:
        gx0, gz0 = l2w(u0, v0)
        gx1, gz1 = l2w(u1, v1)
        y0 = _surf_y(scene, gx0, gz0)
        y1 = _surf_y(scene, gx1, gz1)
        dx, dz = gx1 - gx0, gz1 - gz0
        Lp = math.hypot(dx, dz) or 1.0
        # outward normal from pad center
        mx, mz = 0.5 * (gx0 + gx1) - wx, 0.5 * (gz0 + gz1) - wz
        ml = math.hypot(mx, mz) or 1.0
        onx, onz = mx / ml, mz / ml
        h_c = 0.085
        c3.emit_wquad(scene, [(gx0, y0 - 0.16, gz0), (gx1, y1 - 0.16, gz1),
                              (gx1, y1 + h_c, gz1), (gx0, y0 + h_c, gz0)],
                      kerb_mat, nx_ref=onx, nz_ref=onz)
        # top strip (0.14m wide)
        ix0, iz0 = gx0 - onx * 0.14, gz0 - onz * 0.14
        ix1, iz1 = gx1 - onx * 0.14, gz1 - onz * 0.14
        c3.emit_up_quad(scene, [(gx0, y0 + h_c, gz0), (gx1, y1 + h_c, gz1),
                                (ix1, y1 + h_c, iz1), (ix0, y0 + h_c, iz0)], kerb_mat)
    # Return top-surface level function for car seating
    return {"ymax": ymax, "top_y": max(ymax, _surf_y(scene, wx, wz)) + 0.038}


def add_parked_car_pad_c5(scene, wx, wz, heading_deg, style="sedan", color=(166, 170, 174),
                          pad_mat=None, bay_lines=True):
    """Cycle 5: paved layby pad + bay lines + grounded car (wheel_sink=0, road_hits=0)."""
    import ks094_c3_helpers as c3
    import ks094_c4_helpers as c4
    rad = math.radians(float(heading_deg))
    c, s = math.cos(rad), math.sin(rad)
    L, W = (4.95, 1.92) if style == "van" else ((4.62, 1.80) if style == "wagon" else (4.46, 1.78))
    # 1) Try full pad; shrink slightly if rim near asphalt
    pad_info = None
    for (pl, pw) in ((5.55, 2.75), (5.25, 2.55), (4.95, 2.35)):
        v0, f0, cp0 = len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles)
        info = add_parking_pad_c5(scene, wx, wz, heading_deg, pad_len=pl, pad_wid=pw,
                                  pad_mat=pad_mat or ("cobble_cool_de" if False else "LaybyPavingDE"))
        if info:
            # Ensure pad verts off asphalt
            if c3._check_new_verts_off_asphalt_c3(scene, v0, f0, cp0):
                pad_info = (info, pl, pw)
                break
        c3._rollback_c3(scene, v0, f0, cp0)
    y_base = pad_info[0]["top_y"] + 0.002 if pad_info else None

    # 2) Bay line quads flush on the pad top (not on asphalt)
    if bay_lines:
        try:
            if pad_info:
                info, pl, pw = pad_info
                cy = info["top_y"] + 0.006
                # end ticks + two side stripes (thin 0.10m quads)
                def emit_bar(u0, v0, u1, v1):
                    pts = []
                    for (u, v) in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)):
                        gx, gz = wx + u * c + v * s, wz - u * s + v * c
                        yy = max(_surf_y(scene, gx, gz), info["ymax"] - 0.05) + 0.042
                        pts.append((gx, yy, gz))
                    c3.emit_up_quad(scene, pts, "RM_BayWhiteDE")
                hl_b, hw_b = min(L * 0.5 + 0.25, pl * 0.5 - 0.22), min(W * 0.5 + 0.28, pw * 0.5 - 0.18)
                emit_bar(-hl_b, -hw_b, -hl_b + 0.10, hw_b)
                emit_bar(hl_b - 0.10, -hw_b, hl_b, hw_b)
                emit_bar(-hl_b, hw_b - 0.10, hl_b, hw_b)
                emit_bar(-hl_b, -hw_b, hl_b, -hw_b + 0.10)
        except Exception as e:
            print("c5 bay line warn:", e)

    # 3) Grounded car
    ys = []
    for u in (-L * 0.42, 0.0, L * 0.42):
        for v in (-W * 0.40, 0.0, W * 0.40):
            qx, qz = wx + u * c + v * s, wz - u * s + v * c
            if scene.is_asphalt(qx, qz):
                scene._c4_car_reason = "rim_asphalt"
                return False
            ys.append(_surf_y(scene, qx, qz))
    if y_base is None:
        if max(ys) - min(ys) > 0.095:
            scene._c4_car_reason = "slope"
            return False
        y_base = min(ys) - 0.002
    else:
        if max(ys) - min(ys) > 0.85:
            scene._c4_car_reason = "slope"
            return False

    # 4) Conflict check: only reject existing vertices that protrude ABOVE pad surface +0.16m
    ax_, ay_, az_ = scene.anchor_x, scene.anchor_y, scene.anchor_z
    pad_top_y = (pad_info[0]["top_y"] if pad_info else y_base)
    for v in scene.mesh.verts[::2]:
        vx, vz = v[0] + ax_, -v[1] + az_
        if abs(vx - wx) > L * 0.5 + 0.35 or abs(vz - wz) > L * 0.5 + 0.35:
            continue
        vy = v[2] + ay_
        if vy < pad_top_y + 0.16:
            continue
        du = (vx - wx) * c - (vz - wz) * s
        dv = (vx - wx) * s + (vz - wz) * c
        if abs(du) < L * 0.5 + 0.08 and abs(dv) < W * 0.5 + 0.06:
            scene._c4_car_reason = "vert_overlap"
            return False

    v0, f0, cp0 = len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles)
    try:
        scene.add_parked_car((wx, wz), float(heading_deg), style=style, color=color, base_y_override=y_base)
        cb = scene.collision_boxes.pop()
        scene.register_collision_box(cb["id"], "vehicle", cb["cx"], cb["cz"], cb["length"], cb["width"],
                                     -float(heading_deg), cb["baseY"], cb["height"])
    except Exception as e:
        print("c5 parked car warn:", e)
        c3._rollback_c3(scene, v0, f0, cp0)
        return False
    if not c3._check_new_verts_off_asphalt_c3(scene, v0, f0, cp0):
        c3._rollback_c3(scene, v0, f0, cp0)
        if scene.collision_boxes and scene.collision_boxes[-1].get("kind") == "vehicle":
            scene.collision_boxes.pop()
        if scene.prop_anchors and str(scene.prop_anchors[-1].get("kind", "")).startswith("car_"):
            scene.prop_anchors.pop()
        scene._c4_car_reason = "car_asph"
        return False
    return True


# ---------------------------------------------------------------------------
# 4. Geilebach creek rock bed + stone bridge parapets
# ---------------------------------------------------------------------------

def add_creek_shingle_strip_c5(scene, pts, width=2.1, mat="C5CreekShingleDE", rect=None):
    """Continuous terrain-conforming shingle/silt creek-bed ribbon along a polyline (no water plane)."""
    import ks094_c3_helpers as c3
    n_ok = 0
    # resample polyline every 1.8m
    dense = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        ns = max(1, int(math.ceil(L / 1.8)))
        for k in range(ns):
            t = k / float(ns)
            p = (ax + (bx - ax) * t, az + (bz - az) * t)
            if rect is not None and not (rect[0] + 0.8 <= p[0] <= rect[1] - 0.8 and rect[2] + 0.8 <= p[1] <= rect[3] - 0.8):
                continue
            dense.append(p)
    if len(pts) >= 2:
        last = pts[-1]
        if rect is None or (rect[0] + 0.8 <= last[0] <= rect[1] - 0.8 and rect[2] + 0.8 <= last[1] <= rect[3] - 0.8):
            dense.append(tuple(last))
    if len(dense) < 2:
        return 0
    for i in range(len(dense) - 1):
        a, b = dense[i], dense[i + 1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.2:
            continue
        nx, nz = -dz / L, dx / L
        prof_a = [(-0.5, 0.0, "CreekBedSiltDE"), (-0.28, 0.38, mat), (0.0, 0.5, mat), (0.28, 0.38, mat), (0.5, 0.0, "CreekBedSiltDE")]
        # Simple 3-strip ribbon: left silt, center shingle, right silt
        def quad(p0, p1, w0, w1, matc, uvs=((0, 0), (1, 0), (1, 1), (0, 1))):
            x0, z0 = a[0] + nx * w0, a[1] + nz * w0
            x1, z1 = a[0] + nx * w1, a[1] + nz * w1
            x2, z2 = b[0] + nx * w1, b[1] + nz * w1
            x3, z3 = b[0] + nx * w0, b[1] + nz * w0
            for (qx, qz) in ((x0, z0), (x1, z1), (x2, z2), (x3, z3)):
                if scene.is_asphalt(qx, qz) or not _pt_off_asph(scene, qx, qz, pad=0.35):
                    return False
            y0 = _surf_y(scene, x0, z0) + 0.042
            y1 = _surf_y(scene, x1, z1) + 0.046
            y2 = _surf_y(scene, x2, z2) + 0.046
            y3 = _surf_y(scene, x3, z3) + 0.042
            c3.emit_up_quad(scene, [(x0, y0, z0), (x1, y1, z1), (x2, y2, z2), (x3, y3, z3)], matc, uv_rect=(0, 0, 1.2, 1.0))
            return True
        hw = width * 0.5
        if quad(0, 0, -hw * 0.72, hw * 0.72, mat):
            n_ok += 1
        quad(0, 0, -hw, -hw * 0.70, "CreekBedSiltDE")
        quad(0, 0, hw * 0.70, hw, "CreekBedSiltDE")
    return n_ok


def add_creek_rocks_c5(scene, pts, rect, seed=1, count=22, spread=2.3):
    """Scatter low-poly boulders along the creek corridor (buried, 0 levitation)."""
    import ks094_c3_helpers as c3
    rng = random.Random(seed)
    n_ok = 0
    tries = 0
    while n_ok < count and tries < count * 12:
        tries += 1
        seg_i = rng.randrange(max(1, len(pts) - 1))
        t = rng.uniform(0.0, 1.0)
        cx = pts[seg_i][0] + (pts[seg_i + 1][0] - pts[seg_i][0]) * t + rng.uniform(-spread, spread)
        cz = pts[seg_i][1] + (pts[seg_i + 1][1] - pts[seg_i][1]) * t + rng.uniform(-spread, spread)
        if rect is not None and not (rect[0] + 2.0 <= cx <= rect[1] - 2.0 and rect[2] + 2.0 <= cz <= rect[3] - 2.0):
            continue
        if not _pt_off_asph(scene, cx, cz, pad=1.2):
            continue
        gy = _surf_y(scene, cx, cz)
        sx = rng.uniform(0.45, 1.15)
        sz = rng.uniform(0.38, 0.95)
        dh = rng.uniform(0.22, 0.62)
        mat = rng.choice(("CreekRockDE", "CreekRockDarkDE", "CreekRockDE"))
        c3.add_box8(scene, cx, cz, gy - 0.28, gy + dh, sx, sz, mat,
                    yaw=rng.uniform(0.0, math.pi), skip_bottom=False)
        n_ok += 1
    return n_ok


def add_stone_parapet_run_c5(scene, pts_xz, side_mat="BridgeStoneWallDE", cap_mat="ConcreteLightDE",
                             pier_mat="SandstoneBuffDE", height=0.88, thick=0.42):
    """Emit a continuous terrain-following stone bridge parapet along polyline pts_xz (world x,z)."""
    import ks094_c3_helpers as c3
    if len(pts_xz) < 2:
        return 0
    n_seg = 0
    # per-station terrain heights
    gys = [_surf_y(scene, p[0], p[1]) for p in pts_xz]
    for i in range(len(pts_xz) - 1):
        a, b = pts_xz[i], pts_xz[i + 1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.4:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        ht = thick * 0.5
        ga, gb = gys[i], gys[i + 1]
        # bottom buried well below local ground -> never levitates; top follows ground smoothly
        ya_bot = min(ga, gb) - 0.55
        yb_bot = min(ga, gb) - 0.55
        ya_top = ga + height
        yb_top = gb + height
        # four corners of each cross-section
        def q(a_in, b_in, a_top, b_top, mat, nxr, nzr, force_up=False):
            c3.emit_wquad(scene, [a_in, b_in, b_top, a_top], mat, nx_ref=nxr, nz_ref=nzr, force_up=force_up)

        # stone body outer face, inner face
        a_out_b = (a[0] + nx * ht, ya_bot, a[1] + nz * ht)
        b_out_b = (b[0] + nx * ht, yb_bot, b[1] + nz * ht)
        a_out_t = (a[0] + nx * (ht - 0.02), ya_top, a[1] + nz * (ht - 0.02))
        b_out_t = (b[0] + nx * (ht - 0.02), yb_top, b[1] + nz * (ht - 0.02))
        q(a_out_b, b_out_b, a_out_t, b_out_t, side_mat, nx, nz)

        a_in_b = (a[0] - nx * ht, ya_bot, a[1] - nz * ht)
        b_in_b = (b[0] - nx * ht, yb_bot, b[1] - nz * ht)
        a_in_t = (a[0] - nx * (ht - 0.02), ya_top, a[1] - nz * (ht - 0.02))
        b_in_t = (b[0] - nx * (ht - 0.02), yb_top, b[1] - nz * (ht - 0.02))
        q(a_in_b, b_in_b, a_in_t, b_in_t, side_mat, -nx, -nz)

        # coping cap strip (slightly overhanging)
        ch = 0.13
        ct = ht + 0.07
        c3.emit_up_quad(scene, [
            (a[0] + nx * ct, ya_top, a[1] + nz * ct),
            (b[0] + nx * ct, yb_top, b[1] + nz * ct),
            (b[0] - nx * ct, yb_top, b[1] - nz * ct),
            (a[0] - nx * ct, ya_top, a[1] - nz * ct),
        ], cap_mat)
        q((a[0] + nx * ct, ya_top, a[1] + nz * ct), (b[0] + nx * ct, yb_top, b[1] + nz * ct),
          (b[0] + nx * ct, yb_top + ch, b[1] + nz * ct), (a[0] + nx * ct, ya_top + ch, a[1] + nz * ct),
          cap_mat, nx, nz)
        q((a[0] - nx * ct, ya_top, a[1] - nz * ct), (b[0] - nx * ct, yb_top, b[1] - nz * ct),
          (b[0] - nx * ct, yb_top + ch, b[1] - nz * ct), (a[0] - nx * ct, ya_top + ch, a[1] - nz * ct),
          cap_mat, -nx, -nz)
        # top of coping cap
        c3.emit_up_quad(scene, [
            (a[0] + nx * ct, ya_top + ch, a[1] + nz * ct),
            (b[0] + nx * ct, yb_top + ch, b[1] + nz * ct),
            (b[0] - nx * ct, yb_top + ch, b[1] - nz * ct),
            (a[0] - nx * ct, ya_top + ch, a[1] - nz * ct),
        ], cap_mat)
        # end caps (start / final)
        if i == 0:
            q((a[0] + nx * ct, ya_bot, a[1] + nz * ct), (a[0] - nx * ct, ya_bot, a[1] - nz * ct),
              (a[0] - nx * ct, ya_top + ch, a[1] - nz * ct), (a[0] + nx * ct, ya_top + ch, a[1] + nz * ct),
              side_mat, -ux, -uz)
        if i == len(pts_xz) - 2:
            q((b[0] + nx * ct, yb_bot, b[1] + nz * ct), (b[0] - nx * ct, yb_bot, b[1] - nz * ct),
              (b[0] - nx * ct, yb_top + ch, b[1] - nz * ct), (b[0] + nx * ct, yb_top + ch, b[1] + nz * ct),
              side_mat, ux, uz)
        # stone pier every 2 segments
        if i % 2 == 0:
            gp = ga
            c3.add_box8(scene, a[0], a[1], gp - 0.45, ya_top + 0.24, thick + 0.26, thick + 0.26,
                        pier_mat, yaw=math.atan2(uz, ux), skip_bottom=False)
            c3.add_box8(scene, a[0], a[1], ya_top + 0.24, ya_top + 0.34, thick + 0.36, thick + 0.36,
                        cap_mat, yaw=math.atan2(uz, ux), skip_bottom=True)
        n_seg += 1
    return n_seg


def add_geilebach_bridge_c5(scene, k, rect):
    """Geilebach stone bridge parapets + rocky creek bed + valley brush for w1b/w2a."""
    stats = {"parapet_segs": 0, "creek_tris": 0, "rocks": 0, "brush": 0}
    x0, x1, z0, z1 = rect
    # Wolfhager Strasse segments
    # West approach (x 1839..1878) in w1b; East approach (1878..1928) in w2a
    def inside(pt, margin=1.0):
        return x0 + margin <= pt[0] <= x1 - margin and z0 + margin <= pt[1] <= z1 - margin

    # 1) Straight stone parapet walls along both edges of the Wolfhager road approaches
    road_segs = [((1881.0, -9781.2), (1839.0, -9793.2)),
                 ((1877.8, -9782.1), (1927.8, -9768.6))]
    for (A, B) in road_segs:
        dx, dz = B[0] - A[0], B[1] - A[1]
        L = math.hypot(dx, dz)
        if L < 4.0:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        n_st = max(2, int(L / 2.25))
        for side in (1.0, -1.0):
            run = []
            for i in range(n_st + 1):
                t = i / float(n_st)
                cx = A[0] + dx * t
                cz = A[1] + dz * t
                if not inside((cx, cz), 1.6):
                    if len(run) >= 2:
                        stats["parapet_segs"] += add_stone_parapet_run_c5(scene, run)
                    run = []
                    continue
                # find asphalt edge on this side
                d = 0.0
                while d < 7.5 and scene.is_asphalt(cx + nx * side * d, cz + nz * side * d):
                    d += 0.12
                if d < 2.5 or d > 5.2:
                    if len(run) >= 2:
                        stats["parapet_segs"] += add_stone_parapet_run_c5(scene, run)
                    run = []
                    continue
                off = d + 0.42
                px = cx + nx * side * off
                pz = cz + nz * side * off
                # verify wall thickness clears asphalt
                ok = True
                for lat in (-0.34, 0.0, 0.34):
                    for al in (-0.5, 0.0, 0.5):
                        qx = px + nx * lat + ux * al
                        qz = pz + nz * lat + uz * al
                        if not inside((qx, qz), 0.8) or scene.is_asphalt(qx, qz):
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    if len(run) >= 2:
                        stats["parapet_segs"] += add_stone_parapet_run_c5(scene, run)
                    run = []
                    continue
                run.append((px, pz))
            if len(run) >= 2:
                stats["parapet_segs"] += add_stone_parapet_run_c5(scene, run)

    # 2) Creek shingle bed + boulders along GM_GRAVEL corridor (no opaque water over live COVER_WATER)
    creek_main = [(1812.0, -9826.0), (1828.0, -9818.0), (1845.0, -9810.0), (1862.0, -9802.0),
                  (1878.0, -9795.0), (1892.0, -9788.0), (1902.0, -9782.0)]
    if k == "w1b":
        creek_pts = [p for p in creek_main if p[0] <= 1877.0]
        # continue slightly past bridge under road approach visually
        creek_pts.extend([(1876.5, -9795.8)])
    else:
        creek_pts = [p for p in creek_main if p[0] >= 1878.0]
        # extend NE into valley floor away from Wolfhager asphalt (checked off-asphalt inside helper)
        creek_pts.extend([(1912.0, -9774.0), (1920.0, -9766.0), (1935.0, -9758.0)])
    # filter pairs that don't enter asphalt
    safe_pts = [creek_pts[0]]
    for p in creek_pts[1:]:
        prev = safe_pts[-1]
        ok = True
        for t in (0.25, 0.5, 0.75, 1.0):
            qx = prev[0] + (p[0] - prev[0]) * t
            qz = prev[1] + (p[1] - prev[1]) * t
            if scene.is_asphalt(qx, qz) or not _pt_off_asph(scene, qx, qz, pad=0.9):
                ok = False
                break
        if ok and inside(p, 1.2):
            safe_pts.append(p)
    if len(safe_pts) >= 2:
        stats["creek_tris"] = add_creek_shingle_strip_c5(scene, safe_pts, width=2.35, rect=rect)
        stats["rocks"] = add_creek_rocks_c5(scene, safe_pts, rect, seed=771 if k == "w1b" else 787, count=26, spread=2.6)
        # dense brush along both creek banks
        stats["brush"] = add_shrub_line_c5(scene, safe_pts, None, side=0, spacing=2.6, lat_off=3.1,
                                           jitter=1.1, seed=611 if k == "w1b" else 617, height=1.65)
    return stats


# ---------------------------------------------------------------------------
# 2. Crisp windows + warm Hessian retail facade upgrades
# ---------------------------------------------------------------------------

def add_crisp_window_c5(scene, fr, uc, wy0, ww, wh, frame_mat="WhiteFrameDE", style="casement",
                        with_sill=True, shutter_mat=None):
    """Proud-framed window with wide crisp main frame, THA7 glass, mullion, transom and sill."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def quad(u_a, u_b, y_a, y_b, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        la = scene.to_local(p0x + ux * u_a + nx * d, y_a, p0z + uz * u_a + nz * d)
        lb = scene.to_local(p0x + ux * u_b + nx * d, y_a, p0z + uz * u_b + nz * d)
        lc = scene.to_local(p0x + ux * u_b + nx * d, y_b, p0z + uz * u_b + nz * d)
        ld = scene.to_local(p0x + ux * u_a + nx * d, y_b, p0z + uz * u_a + nz * d)
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        pts = (la, lb, lc, ld) if (cnx * nx + cny * (-nz) >= 0.0) else (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    fw = 0.125
    # Wide backing frame (white PVC frame border)
    quad(u0 - fw, u1 + fw, y0 - fw, y1 + fw, 0.045, frame_mat)
    # Glass pane slightly proud of backing
    quad(u0, u1, y0, y1, 0.060, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    # Inner casement frame bars (proud) so glass reads recessed with real relief
    bar = 0.065
    quad(u0, u0 + bar, y0, y1, 0.086, frame_mat)
    quad(u1 - bar, u1, y0, y1, 0.086, frame_mat)
    quad(u0, u1, y1 - bar, y1, 0.086, frame_mat)
    quad(u0, u1, y0, y0 + bar, 0.086, frame_mat)
    if style != "simple":
        quad(uc - 0.032, uc + 0.032, y0 + bar, y1 - bar, 0.078, frame_mat)
        if wh > 1.25:
            ym = y0 + wh * 0.52
            quad(u0 + bar, u1 - bar, ym - 0.026, ym + 0.026, 0.078, frame_mat)
    if style == "shuttered" and shutter_mat:
        sw = min(ww * 0.44, 0.52)
        quad(u0 - sw - 0.03, u0 - 0.03, y0, y1, 0.072, shutter_mat)
        quad(u1 + 0.03, u1 + sw + 0.03, y0, y1, 0.072, shutter_mat)
    if with_sill:
        quad(u0 - 0.15, u1 + 0.15, y0 - 0.145, y0 - 0.065, 0.155, frame_mat)
        # thin stone/concrete lintel accent above window
        quad(u0 - 0.12, u1 + 0.12, y1 + 0.125, y1 + 0.185, 0.105, "SandstoneBuffDE")


def _face_street_score(scene, fr):
    """Score how directly a facade faces nearby live asphalt road."""
    L = fr["L"]
    if L < 4.0:
        return -1
    sc = 0
    for frac in (0.22, 0.5, 0.78):
        u = L * frac
        for dep in (1.3, 2.2, 3.2, 4.6, 6.5, 9.0):
            px = fr["p0"][0] + fr["ux"] * u + fr["nx"] * dep
            pz = fr["p0"][1] + fr["uz"] * u + fr["nz"] * dep
            if scene.is_asphalt(px, pz):
                sc += 10 - min(6, int(dep))
                break
    return sc


def _face_margin_ok(scene, fr, margin):
    L = fr["L"]
    for frac in (0.08, 0.25, 0.5, 0.75, 0.92):
        u = L * frac
        for dep in (0.35, 0.7, margin):
            wx = fr["p0"][0] + fr["ux"] * u + fr["nx"] * dep
            wz = fr["p0"][1] + fr["uz"] * u + fr["nz"] * dep
            if scene.is_asphalt(wx, wz):
                return False
    return True


def upgrade_retail_building_c5(scene, bh, bld, main_face_idx, shop_text, awning_mat,
                               blade_text=None, blade_side=1, awning_depth=0.92,
                               shutter_mats=None, floors_override=None):
    """Cycle 5 retail upgrade: shopfront + colored awning + crisp framed upper windows + blade sign."""
    import ks094_c3_helpers as c3
    import ks094_c4_helpers as c4
    floors = floors_override or bh.floors
    fl_h = bh.floor_h
    fr = bh.faces[str(main_face_idx)]
    L = fr["L"]
    # Choose awning depth that stays strictly off asphalt
    aw_d = awning_depth
    for cand_d in (awning_depth, 0.78, 0.62):
        if _face_margin_ok(scene, fr, cand_d + 0.12):
            aw_d = cand_d
            break
    else:
        aw_d = 0.0
    try:
        bh.add_shopfront(str(main_face_idx), ground_h=min(3.25, fl_h * 1.02), sign_text=shop_text,
                         awning_color=None, frame_mat="DarkMetalFrameDE", margin_ratio=0.075)
    except Exception as e:
        print("c5 retail shopfront warn:", e)
        return False
    bh.flush_faces()
    if aw_d > 0.0:
        u0 = max(0.28, L * 0.075)
        u1 = min(L - 0.28, L * 0.925)
        y_aw = bh.plinth_top_y + min(2.46, min(3.25, fl_h * 1.02) - 0.52)
        try:
            c4.add_colored_awning(scene, fr, u0, u1, y_aw, depth=aw_d, drop=0.34, valance=0.13, mat=awning_mat)
        except Exception as e:
            print("c5 awning warn:", e)

    # Upper windows on main face + dense windows on all other faces
    u_off = min(0.90, L * 0.085)
    usable = max(0.9, L - 2.0 * u_off)
    nb = max(2, min(4, int(round(usable / 3.1))))
    bw = usable / float(nb)
    ww = min(1.32, bw * 0.48)
    wh = min(1.40, fl_h - 1.00)
    if wh >= 0.75:
        for fl in range(1, floors):
            fl_y0 = bh.plinth_top_y + fl * fl_h
            wy0 = fl_y0 + 0.86
            if wy0 + wh > bh.eave_y - 0.18:
                wy0 = max(fl_y0 + 0.28, bh.eave_y - 0.18 - wh)
            for b in range(nb):
                uc = u_off + bw * (b + 0.5)
                sm = None
                sty = "casement"
                if shutter_mats and ((b + fl) % 2 == 0):
                    sty = "shuttered"
                    sm = shutter_mats[(b + fl) % len(shutter_mats)]
                add_crisp_window_c5(scene, fr, uc, wy0, ww, wh, "WhiteFrameDE", style=sty,
                                    with_sill=(fl == 1), shutter_mat=sm)
    for ei in range(bh.n_edges):
        if ei == int(main_face_idx):
            continue
        fr2 = bh.faces[str(ei)]
        L2 = fr2["L"]
        if L2 < 3.2:
            continue
        uo2 = min(0.88, L2 * 0.09)
        us2 = max(0.8, L2 - 2.0 * uo2)
        nb2 = max(1, min(3, int(round(us2 / 3.3))))
        bw2 = us2 / float(nb2)
        ww2 = min(1.26, bw2 * 0.46)
        for fl in range(floors):
            fl_y0 = bh.plinth_top_y + fl * fl_h
            wy02 = fl_y0 + 0.86
            if wy02 + wh > bh.eave_y - 0.18:
                wy02 = max(fl_y0 + 0.28, bh.eave_y - 0.18 - wh)
            for b in range(nb2):
                uc2 = uo2 + bw2 * (b + 0.5)
                add_crisp_window_c5(scene, fr2, uc2, wy02, ww2, wh, "WhiteFrameDE",
                                    style="casement" if fl == 0 else "simple",
                                    with_sill=(fl == 0))
    # Blade sign
    if blade_text and _face_margin_ok(scene, fr, 1.1):
        try:
            u = min(1.6, fr["L"] * 0.16)
            px = fr["p0"][0] + fr["ux"] * u + fr["nx"] * 0.10
            pz = fr["p0"][1] + fr["uz"] * u + fr["nz"] * 0.10
            yaw_out = math.atan2(fr["nz"] * blade_side, fr["nx"] * blade_side)
            b_ok = True
            for dd in (0.2, 0.6, 1.0, 1.45, 1.95):
                for lat in (-0.45, 0.0, 0.45):
                    qx = px + math.cos(yaw_out) * dd - math.sin(yaw_out) * lat
                    qz = pz + math.sin(yaw_out) * dd + math.cos(yaw_out) * lat
                    if scene.is_asphalt(qx, qz):
                        b_ok = False
                        break
                if not b_ok:
                    break
            if b_ok:
                c3.add_blade_sign(scene, px, bh.plinth_top_y + min(3.15, fl_h + 0.2), pz, yaw_out,
                                  blade_text, bg_rgb=(26, 42, 52), fg_rgb=(246, 244, 236), out_len=0.98)
        except Exception as e:
            print("c5 blade sign warn:", e)
    return True


# ---------------------------------------------------------------------------
# 5. Coherent closed yards with gates + extra yard sets + understory per block
# ---------------------------------------------------------------------------

def _seg_min_dist_point(a, b, p):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dz * dz
    if L2 < 1e-6:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / L2))
    return math.hypot(p[0] - (a[0] + dx * t), p[1] - (a[1] + dz * t))


def _runs_parallel_close(h_seg, f_seg, max_dist=5.5, min_cos=0.72):
    """True if a hedge segment and fence segment run nearly parallel within max_dist."""
    ha, hb = h_seg
    fa, fb = f_seg
    hd = (hb[0] - ha[0], hb[1] - ha[1])
    fd = (fb[0] - fa[0], fb[1] - fa[1])
    hl = math.hypot(*hd) or 1.0
    fl = math.hypot(*fd) or 1.0
    cosang = abs((hd[0] * fd[0] + hd[1] * fd[1]) / (hl * fl))
    if cosang < min_cos:
        return False
    hm = ((ha[0] + hb[0]) * 0.5, (ha[1] + hb[1]) * 0.5)
    fm = ((fa[0] + fb[0]) * 0.5, (fa[1] + fb[1]) * 0.5)
    d1 = _seg_min_dist_point(ha, hb, fm)
    d2 = _seg_min_dist_point(fa, fb, hm)
    return min(d1, d2) <= max_dist


def dedupe_hedges_fences_c5(hedges, fences):
    """Drop fences parallel/close to hedges or to earlier fences (no 1.5m parallel rows)."""
    kept_f = []
    kept_h = []
    for h in hedges:
        seg = (h[0], h[1])
        if any(_runs_parallel_close((kh[0], kh[1]), seg, max_dist=6.5, min_cos=0.70) for kh in kept_h):
            continue
        kept_h.append(h)
    for f in fences:
        seg = (f[0], f[1])
        bad = False
        for h in kept_h:
            if _runs_parallel_close((h[0], h[1]), seg, max_dist=6.0, min_cos=0.68):
                bad = True
                break
        if not bad:
            for kf in kept_f:
                if _runs_parallel_close((kf[0], kf[1]), seg, max_dist=4.0, min_cos=0.72):
                    bad = True
                    break
        if not bad:
            kept_f.append(f)
    return kept_h, kept_f


def add_c3_block_details_c5(scene, key, rect, bld_polys, streets_osm, bbox):
    """Cycle 5 replacement for c3.add_c3_block_details with hedge/fence de-duplication + e2 parent runs."""
    import ks094_c3_helpers as c3
    stats = {"hedges": 0, "fences": 0, "chunks": 0, "zebra_quads": 0}
    stats["chunks"] = c3.add_steep_curb_chunks(scene, streets_osm, rect, bld_polys, max_chunks=4, chunk_len=7.0, bbox=bbox)
    hedges = list(c3.C3_HEDGE_RUNS.get(key, []))
    fences = list(c3.C3_FENCE_RUNS.get(key, []))
    # Also apply "e2" parent runs into e2n/e2s if inside rect
    x0r, x1r, z0r, z1r = rect
    if key in ("e2n", "e2s"):
        for h in c3.C3_HEDGE_RUNS.get("e2", []):
            if x0r + 5 <= h[0][0] <= x1r - 5 and z0r + 5 <= h[0][1] <= z1r - 5:
                hedges.append(h)
        for f in c3.C3_FENCE_RUNS.get("e2", []):
            if x0r + 5 <= f[0][0] <= x1r - 5 and z0r + 5 <= f[0][1] <= z1r - 5:
                fences.append(f)
    kept_h, kept_f = dedupe_hedges_fences_c5(hedges, fences)
    placed_segs = []
    for (a, b, hgt, wd, sd) in kept_h:
        if c3.add_compact_hedge(scene, [a, b], height=hgt, width=wd, seed=sd):
            stats["hedges"] += 1
            placed_segs.append((a, b, "hedge"))
    for (a, b, style, hgt) in kept_f:
        if c3.add_garden_fence(scene, [a, b], style=style, height=hgt, seed=int(a[0] * 3 + b[1])):
            stats["fences"] += 1
            placed_segs.append((a, b, style))
    for (zx, zz, rdg, hs, wd) in c3.C3_ZEBRAS.get(key, []):
        stats["zebra_quads"] += c3.add_rm_zebra_conf(scene, zx, zz, rdg, hs, width=wd, subdiv=4)
    scene._c5_placed_fence_segs = placed_segs
    return stats


def auto_hedges_fences_c5(scene, streets_osm, rect, bld_polys, seed=900, max_hedges=3, max_fences=2):
    """Auto hedges/fences avoiding duplicate parallel runs close to already placed hedges/fences."""
    import ks094_c3_helpers as c3
    import ks094_c4_helpers as c4
    existing = list(getattr(scene, "_c5_placed_fence_segs", []))
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    n_h = 0
    n_f = 0
    cand_streets = []
    for st in streets_osm:
        hw = (st.get("highway") or "").lower()
        if hw not in ("residential", "unclassified", "service"):
            continue
        pts = [(float(p[0]), float(p[1])) for p in (st.get("geometry_world") or []) if len(p) >= 2]
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            if not (x0 + 8.0 <= a[0] <= x1 - 8.0 and z0 + 8.0 <= a[1] <= z1 - 8.0):
                continue
            if not (x0 + 8.0 <= b[0] <= x1 - 8.0 and z0 + 8.0 <= b[1] <= z1 - 8.0):
                continue
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 12.0:
                continue
            cand_streets.append((a, b, L))
    rng.shuffle(cand_streets)
    for a, b, L in cand_streets:
        if n_h >= max_hedges and n_f >= max_fences:
            break
        dx, dz = b[0] - a[0], b[1] - a[1]
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        for t_start in (0.18, 0.42, 0.62):
            if n_h >= max_hedges and n_f >= max_fences:
                break
            run_l = min(13.0, L * 0.50)
            p0x = a[0] + dx * t_start
            p0z = a[1] + dz * t_start
            p1x = p0x + ux * run_l
            p1z = p0z + uz * run_l
            for side in (1.0, -1.0):
                mx, mz = 0.5 * (p0x + p1x), 0.5 * (p0z + p1z)
                if not scene.is_asphalt(mx, mz):
                    continue
                d = 0.0
                while d < 7.5 and scene.is_asphalt(mx + nx * side * d, mz + nz * side * d):
                    d += 0.15
                if d >= 7.0:
                    continue
                off = d + 1.75
                qa = (p0x + nx * side * off, p0z + nz * side * off)
                qb = (p1x + nx * side * off, p1z + nz * side * off)
                if not (x0 + 3.5 <= qa[0] <= x1 - 3.5 and x0 + 3.5 <= qb[0] <= x1 - 3.5 and
                        z0 + 3.5 <= qa[1] <= z1 - 3.5 and z0 + 3.5 <= qb[1] <= z1 - 3.5):
                    continue
                if any(_runs_parallel_close((ex[0], ex[1]), (qa, qb), max_dist=7.0, min_cos=0.55) for ex in existing):
                    continue
                near_b = False
                for bx0, bx1, bz0, bz1, poly in bld_polys:
                    for t in (0.0, 0.5, 1.0):
                        sx_ = qa[0] + (qb[0] - qa[0]) * t
                        sz_ = qa[1] + (qb[1] - qa[1]) * t
                        if bx0 - 1.2 <= sx_ <= bx1 + 1.2 and bz0 - 1.2 <= sz_ <= bz1 + 1.2:
                            near_b = True
                            break
                    if near_b:
                        break
                if near_b:
                    continue
                # Prefer hedge over fence when close to existing fence/hedge
                if n_f < max_fences and n_h >= max_hedges and rng.random() < 0.75:
                    style = rng.choice(("wood", "picket", "chainlink"))
                    hgt = 1.18 if style == "chainlink" else 1.02
                    if c4.add_garden_fence_c4(scene, [qa, qb], style=style, height=hgt, seed=seed + n_f * 13):
                        existing.append((qa, qb, style))
                        n_f += 1
                        break
                elif n_h < max_hedges:
                    if c3.add_compact_hedge(scene, [qa, qb], height=rng.uniform(1.02, 1.14), width=0.78,
                                            seed=seed + 100 + n_h * 11):
                        existing.append((qa, qb, "hedge"))
                        n_h += 1
                        break
                elif n_f < max_fences:
                    style = rng.choice(("wood", "picket", "chainlink"))
                    hgt = 1.18 if style == "chainlink" else 1.02
                    if c4.add_garden_fence_c4(scene, [qa, qb], style=style, height=hgt, seed=seed + n_f * 13):
                        existing.append((qa, qb, style))
                        n_f += 1
                        break
    scene._c5_placed_fence_segs = existing
    return {"auto_hedges": n_h, "auto_fences": n_f}


def add_closed_yard_c5(scene, wx, wz, yaw, w=7.4, d=5.6, style="wood", seed=1):
    """Coherent 3-sided enclosed garden yard with corner posts, pickets/rails, closed front gate & planted bed."""
    import ks094_c3_helpers as c3
    ca, sa = math.cos(yaw), math.sin(yaw)

    def l2w(u, v):
        return (wx + u * ca - v * sa, wz + u * sa + v * ca)

    # Verify cleared perimeter
    corners = [l2w(-w * 0.5, -d * 0.5), l2w(w * 0.5, -d * 0.5), l2w(w * 0.5, d * 0.5), l2w(-w * 0.5, d * 0.5)]
    perim_pts = list(corners)
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        for t in (0.25, 0.5, 0.75):
            perim_pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    perim_pts.append((wx, wz))
    for p in perim_pts:
        if not _pt_off_asph(scene, p[0], p[1], pad=0.55):
            return False
    ys = [_surf_y(scene, p[0], p[1]) for p in perim_pts]
    if max(ys) - min(ys) > 1.65:
        return False

    hgt = 1.06 if style == "wood" else 1.00
    post_mat = "TimberLightDE"
    rail_mat = "TimberLightDE"
    gate_half = 0.62  # 1.24m gate centered on front (-v) edge

    def build_panel(a, b, with_slats=True):
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.4:
            return
        ux, uz = dx / L, dz / L
        n_posts = max(2, int(round(L / 2.0)))
        for i in range(n_posts + 1):
            t = i / float(n_posts)
            px, pz = a[0] + dx * t, a[1] + dz * t
            gy = _surf_y(scene, px, pz)
            pw = 0.15 if i in (0, n_posts) else 0.10
            c3.add_box8(scene, px, pz, gy - 0.35, gy + hgt + (0.12 if i in (0, n_posts) else 0.0),
                        pw, pw, post_mat, yaw=math.atan2(uz, ux), skip_bottom=False)
        for lv in (0.42, 0.86):
            g0 = _surf_y(scene, a[0], a[1]) + lv
            g1 = _surf_y(scene, b[0], b[1]) + lv
            c3.add_beam(scene, (a[0], g0, a[1]), (b[0], g1, b[1]), 0.04, 0.08, rail_mat)
        if with_slats:
            ns = max(2, int(round(L / 0.34)))
            for k in range(1, ns):
                tt = k / float(ns)
                px = a[0] + dx * tt
                pz = a[1] + dz * tt
                gy = _surf_y(scene, px, pz)
                c3.add_box8(scene, px, pz, gy + 0.16, gy + hgt - 0.03, 0.07, 0.024, rail_mat,
                            yaw=math.atan2(uz, ux), skip_bottom=False)

    # Back + two side panels
    build_panel(corners[2], corners[3], with_slats=(style == "picket"))
    build_panel(corners[3], corners[0], with_slats=(style == "picket"))
    build_panel(corners[1], corners[2], with_slats=(style == "picket"))
    # Front (-v) edge: left panel, gate posts + closed gate leaf, right panel
    f_l = corners[0]
    f_r = corners[1]
    fm = ((f_l[0] + f_r[0]) * 0.5, (f_l[1] + f_r[1]) * 0.5)
    fdx, fdz = f_r[0] - f_l[0], f_r[1] - f_l[1]
    fL = math.hypot(fdx, fdz) or 1.0
    fux, fuz = fdx / fL, fdz / fL
    g_a = (fm[0] - fux * gate_half, fm[1] - fuz * gate_half)
    g_b = (fm[0] + fux * gate_half, fm[1] + fuz * gate_half)
    build_panel(f_l, g_a, with_slats=(style == "picket"))
    build_panel(g_b, f_r, with_slats=(style == "picket"))
    # Gate posts + closed gate leaf
    ga_y = _surf_y(scene, g_a[0], g_a[1])
    gb_y = _surf_y(scene, g_b[0], g_b[1])
    for gp, gy in ((g_a, ga_y), (g_b, gb_y)):
        c3.add_box8(scene, gp[0], gp[1], gy - 0.35, gy + hgt + 0.22, 0.17, 0.17, post_mat,
                    yaw=math.atan2(fuz, fux), skip_bottom=False)
        c3.add_box8(scene, gp[0], gp[1], gy + hgt + 0.22, gy + hgt + 0.30, 0.23, 0.23, post_mat,
                    yaw=math.atan2(fuz, fux), skip_bottom=True)
    for lv in (0.26, 0.66, 1.02):
        c3.add_beam(scene, (g_a[0], ga_y + lv, g_a[1]), (g_b[0], gb_y + lv, g_b[1]), 0.045, 0.075, rail_mat)
    c3.add_beam(scene, (g_a[0], ga_y + 0.28, g_a[1]), (g_b[0], gb_y + 0.98, g_b[1]), 0.035, 0.055, rail_mat)
    # Inside yard: small stone patio + raised bed + shrub
    px, pz = l2w(0.4, 0.4)
    gy_p = _surf_y(scene, px, pz)
    c3.add_box8(scene, px, pz, gy_p - 0.20, gy_p + 0.055, 2.0, 1.5, "PatioSlabDE",
                yaw=yaw, skip_bottom=False)
    bx, bz = l2w(-w * 0.24, d * 0.24)
    gy_b = _surf_y(scene, bx, bz)
    c3.add_box8(scene, bx, bz, gy_b - 0.22, gy_b + 0.32, 1.7, 0.85, "ShedWoodDE",
                yaw=yaw, skip_bottom=False)
    c3.add_box8(scene, bx, bz, gy_b + 0.27, gy_b + 0.325, 1.52, 0.68, "GardenSoilDE",
                yaw=yaw, skip_bottom=False)
    try:
        add_shrub_cluster_c5(scene, l2w(w * 0.24, d * 0.20)[0], l2w(w * 0.24, d * 0.20)[1],
                             seed=seed + 51, height=1.15, spread=0.55)
    except Exception:
        pass
    return True


def add_extra_yards_c5(scene, rect, bld_polys, count=2, seed=1, min_sep=20.0):
    """Add extra backyard sets/closed yards on clear flat pockets using vectorized vert-clearance checks."""
    import ks094_c4_helpers as c4
    import ks094_c3_helpers as c3
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    # vectorized snapshot of existing ground-level verts
    ax_, ay_, az_ = scene.anchor_x, scene.anchor_y, scene.anchor_z
    va = np.array(scene.mesh.verts, dtype=np.float64) if scene.mesh.verts else np.zeros((0, 3))
    vwx = va[:, 0] + ax_ if len(va) else np.zeros(0)
    vwz = -va[:, 1] + az_ if len(va) else np.zeros(0)
    placed = []
    n_ok = 0
    tries = 0
    while n_ok < count and tries < count * 120:
        tries += 1
        wx = rng.uniform(x0 + 8.0, x1 - 8.0)
        wz = rng.uniform(max(z0 + 8.0, -10040.0), z1 - 8.0)
        if any(math.hypot(wx - p[0], wz - p[1]) < min_sep for p in placed):
            continue
        # clear of existing scene geometry (all vertices within 3.6m, except low ground)
        if len(vwx):
            near = ((vwx - wx) ** 2 + (vwz - wz) ** 2) < (3.6 ** 2)
            if int(near.sum()) > 15:
                continue
        # off asphalt & buildings
        ok = True
        for rad in (1.6, 3.2, 4.2):
            for k in range(10):
                ang = k * math.tau / 10.0
                px, pz = wx + rad * math.cos(ang), wz + rad * math.sin(ang)
                if scene.is_asphalt(px, pz) or _near_building(px, pz, bld_polys, dist=2.4):
                    ok = False
                    break
            if not ok:
                break
        if not ok or not _pt_off_asph(scene, wx, wz, pad=3.4):
            continue
        ys = [_surf_y(scene, wx + dx, wz + dz) for dx, dz in ((0, 0), (2.8, 2.2), (-2.8, 2.2), (2.8, -2.2), (-2.8, -2.2))]
        if max(ys) - min(ys) > 2.0:
            continue
        yaw = rng.uniform(0.0, math.tau)
        if n_ok % 2 == 0:
            # closed coherent yard with gate
            v0, f0, cp0 = len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles)
            style = "wood" if (tries % 3 != 0) else "picket"
            try:
                ok_y = add_closed_yard_c5(scene, wx, wz, yaw, w=7.4, d=5.6, style=style, seed=seed + n_ok * 13)
            except Exception as e:
                print("closed yard warn:", e)
                ok_y = False
            if ok_y and c3._check_new_verts_off_asphalt_c3(scene, v0, f0, cp0):
                placed.append((wx, wz))
                n_ok += 1
                continue
            c3._rollback_c3(scene, v0, f0, cp0)
            continue
        # else: backyard shed/patio set from Cycle 4 builder
        v0, f0, cp0 = len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles)
        try:
            c4.build_yard_set(scene, wx, wz, yaw, seed=seed + n_ok * 17, style=("raised" if n_ok % 2 == 0 else "laundry"))
        except Exception as e:
            print("yard set c5 warn:", e)
            c3._rollback_c3(scene, v0, f0, cp0)
            continue
        if c3._check_new_verts_off_asphalt_c3(scene, v0, f0, cp0):
            placed.append((wx, wz))
            n_ok += 1
        else:
            c3._rollback_c3(scene, v0, f0, cp0)
    return n_ok


# ---------------------------------------------------------------------------
# 6. Extra trees for e1a Erlenloch North + trail props + dense forest fill
# ---------------------------------------------------------------------------

def add_extra_trees_e1n(scene, bld_polys, existing_xz, count=12, seed=911):
    rng = random.Random(seed)
    species_cycle = ["oak", "birch", "linden", "broadleaf", "conifer", "spruce"]
    placed = list(existing_xz)
    n_ok = 0
    tries = 0
    base_id = f"{scene.name}_c5tree"
    while n_ok < count and tries < count * 60:
        tries += 1
        wx = rng.uniform(2358.0, 2592.0)
        wz = rng.uniform(-10694.0, -10426.0)
        if not _pt_off_asph(scene, wx, wz, pad=2.2):
            continue
        if _near_building(wx, wz, bld_polys, dist=5.5):
            continue
        if any(math.hypot(wx - p[0], wz - p[1]) < 6.8 for p in placed):
            continue
        # slope check
        ys = [_surf_y(scene, wx + dx, wz + dz) for dx, dz in ((0, 0), (2.0, 0), (-2.0, 0), (0, 2.0), (0, -2.0))]
        if max(ys) - min(ys) > 3.2:
            continue
        sp = species_cycle[n_ok % len(species_cycle)]
        try:
            scene.register_tree(f"{base_id}_{n_ok:02d}", wx, wz, species=sp,
                                scale=round(rng.uniform(0.84, 1.12), 3),
                                yaw_deg=round(rng.uniform(0, 360), 1), y_offset=-0.08)
        except Exception:
            continue
        placed.append((wx, wz))
        n_ok += 1
    return n_ok


def add_extra_ribbons_c5(scene, k, rect, bld_polys, bbox):
    """Extend smooth hillside sidewalk ribbons to remaining blocks."""
    import ks094_c4_helpers as c4
    x0, x1, z0, z1 = rect
    ribbon_extra = {
        "w1": [([(1698.4, -9574.1), (1650.0, -9572.6), (1595.8, -9571.1)], 1, 1.70, 1.8),
               ([(1698.4, -9574.1), (1650.0, -9572.6), (1595.8, -9571.1)], -1, 1.70, 1.8)],
        "w2b": [([(1968.8, -9618.8), (2002.3, -9624.2), (2036.8, -9626.5), (2052.7, -9628.2)], 1, 1.70, 1.8),
                ([(2041.0, -9697.3), (2013.9, -9719.8), (1975.6, -9745.5), (1964.3, -9751.8)], -1, 1.70, 1.8)],
        "w3b": [([(2277.6, -9732.2), (2291.4, -9745.9), (2314.7, -9727.8)], 1, 1.70, 1.8),
                ([(2277.6, -9732.2), (2291.4, -9745.9), (2331.6, -9786.0), (2341.4, -9795.2)], -1, 1.70, 1.8),
                ([(2277.6, -9732.2), (2242.7, -9751.5)], 1, 1.68, 1.8)],
        "e2n": [([(2573.8, -10006.0), (2562.5, -10019.9), (2550.9, -10028.9), (2518.9, -10046.4)], 1, 1.70, 1.8),
                ([(2573.8, -10006.0), (2562.5, -10019.9), (2550.9, -10028.9), (2518.9, -10046.4)], -1, 1.70, 1.8),
                ([(2564.1, -9958.5), (2481.7, -9982.4)], 1, 1.68, 1.9)],
        "e3s": [([(2527.9, -9577.6), (2542.6, -9602.7)], 1, 1.70, 1.7),
                ([(2542.6, -9602.7), (2551.1, -9613.1), (2567.5, -9632.8)], 1, 1.70, 1.7)],
        "e1n": [([(2530.1, -10443.1), (2535.2, -10442.4), (2547.2, -10441.7), (2574.4, -10440.1)], 1, 1.70, 1.6),
                ([(2548.3, -10451.4), (2547.2, -10441.7)], 1, 1.70, 1.5)],
        "w2a": [([(1936.0, -9733.7), (1942.0, -9735.3), (1964.3, -9751.8)], 1, 1.70, 1.8)],
    }.get(k, [])
    st_tot = 0
    for cpts, side, width, step in ribbon_extra:
        pts_in = [p for p in cpts if x0 + 2.0 <= p[0] <= x1 - 2.0 and z0 + 2.0 <= p[1] <= z1 - 2.0]
        if len(pts_in) >= 2:
            try:
                st_tot += c4.add_grade_sidewalk_ribbon(scene, pts_in, side=side, width=width, curb_h=0.12, curb_w=0.18,
                                                       bbox=bbox, bld_polys=bld_polys, min_run_m=5.5, step_m=step)
            except Exception as e:
                print("c5 ribbon warn:", k, e)
    return st_tot


def add_e1n_trail_extra_c5(scene, bld_polys):
    """Extra trail signposts, benches, barriers and board in e1a Erlenloch North."""
    import ks094_c3_helpers as c3
    import ks094_c4_helpers as c4
    n_ok = 0
    sign_jobs = [
        ((2515.0, -10615.0), 0.8, ("ERLENLOCH", "WALDPFAD")),
        ((2420.0, -10492.0), 2.1, ("SANDWEG", "FIRNSKUPPEN")),
        ((2555.0, -10490.0), 0.2, ("ERLENLOCH", "1.2 KM")),
    ]
    for pos, yaw, labels in sign_jobs:
        for ox, oz in ((0, 0), (2.5, 1.5), (-2.0, 2.0), (1.5, -2.5), (0, 4.0)):
            px, pz = pos[0] + ox, pos[1] + oz
            if 2356.0 <= px <= 2594.0 and -10694.0 <= pz <= -10426.0 and _pt_off_asph(scene, px, pz, pad=1.2) \
                    and not _near_building(px, pz, bld_polys, dist=3.5):
                try:
                    c4.add_trail_signpost(scene, px, pz, labels=labels, yaw=yaw)
                    n_ok += 1
                    break
                except Exception as e:
                    print("e1n signpost warn:", e)
    bench_jobs = [(2500.0, -10558.0, 0.7), (2455.0, -10595.0, 1.9), (2535.0, -10470.0, 2.6), (2400.0, -10540.0, 0.3)]
    for bx, bz, yaw in bench_jobs:
        for ox, oz in ((0, 0), (2.0, 1.5), (-2.0, 1.5), (1.5, -2.0), (-1.5, -2.0)):
            px, pz = bx + ox, bz + oz
            if 2356.0 <= px <= 2594.0 and -10694.0 <= pz <= -10426.0 and _pt_off_asph(scene, px, pz, pad=1.6) \
                    and not _near_building(px, pz, bld_polys, dist=3.5):
                try:
                    c3.add_timber_bench(scene, px, pz, yaw=yaw, length=1.75)
                    n_ok += 1
                    break
                except Exception as e:
                    print("e1n bench warn:", e)
    for a, b in [((2400.0, -10545.0), (2404.0, -10547.0)), ((2505.0, -10622.0), (2508.5, -10622.0)),
                 ((2432.0, -10505.0), (2435.0, -10507.0))]:
        if _pt_off_asph(scene, a[0], a[1], pad=1.0) and _pt_off_asph(scene, b[0], b[1], pad=1.0):
            try:
                c4.add_trail_barrier(scene, a, b, style="timber")
                n_ok += 1
            except Exception as e:
                print("e1n barrier warn:", e)
    return n_ok


def apply_c5_block_upgrades(scene, k, rect, bld_polys, streets_osm, streets_segs, bbox, car_list=None):
    """Cycle 5 per-block pass: Geilebach bridge, ground patches, understory, closed yards/gates, extra yards & trees."""
    global bld_polys_global
    bld_polys_global = bld_polys
    stats = {"ribbons": 0, "ground": 0, "understory": 0, "brush": 0, "yards": 0,
             "parapet": 0, "creek": 0, "rocks": 0, "trees": 0, "trail": 0}
    x0, x1, z0, z1 = rect

    # 1) Extra grade-following sidewalk ribbons are placed earlier (before parked cars) via main().

    # 2) Geilebach bridge & creek corridor
    if k in ("w1b", "w2a"):
        br = add_geilebach_bridge_c5(scene, k, rect)
        stats["parapet"] = br.get("parapet_segs", 0)
        stats["creek"] = br.get("creek_tris", 0)
        stats["rocks"] = br.get("rocks", 0)
        stats["brush"] += br.get("brush", 0)

    # 3) Varied ground-cover patches (avoid asphalt + buildings)
    patch_cfg = {
        "w1": (22, (x0 + 8.0, x1 - 8.0, z0 + 10.0, -9740.0)),
        "w1b": (26, (x0 + 8.0, x1 - 8.0, z0 + 10.0, -9740.0)),
        "w2a": (24, (x0 + 8.0, x1 - 8.0, z0 + 10.0, -9740.0)),
        "w2b": (10, (x0 + 8.0, x1 - 8.0, z0 + 12.0, -9790.0)),
        "w3": (1, (x0 + 8.0, x1 - 8.0, z0 + 12.0, -9790.0)),
        "w3b": (22, (x0 + 8.0, x1 - 8.0, z0 + 12.0, -9790.0)),
        "e1n": (115, (x0 + 8.0, x1 - 8.0, z0 + 8.0, z1 - 26.0)),
        "e1": (7, (x0 + 8.0, x1 - 8.0, z0 + 8.0, -10120.0)),
        "e2n": (18, (x0 + 8.0, x1 - 8.0, z0 + 8.0, z1 - 8.0)),
        "e2s": (22, (x0 + 8.0, x1 - 8.0, z0 + 8.0, z1 - 8.0)),
        "e3n": (18, (x0 + 8.0, x1 - 8.0, z0 + 8.0, z1 - 8.0)),
        "e3s": (20, (x0 + 8.0, x1 - 8.0, z0 + 8.0, z1 - 8.0)),
    }.get(k)
    if patch_cfg is not None:
        cnt, prect = patch_cfg
        stats["ground"] = add_ground_patches_c5(scene, prect, bld_polys, count=cnt,
                                                seed=1100 + len(k) * 31 + int(x0) % 53, min_sep=7.2)

    # 4) Dense shrub/brush understory scatter (+ edge brush lines along valley / meadow borders)
    us_cfg = {
        "w1": 22, "w1b": 22, "w2a": 22, "w2b": 14, "w3": 2, "w3b": 18,
        "e1n": 240, "e1": 6, "e2n": 16, "e2s": 26, "e3n": 10, "e3s": 26,
    }.get(k, 20)
    stats["understory"] = add_understory_scatter_c5(
        scene, (x0 + 5.0, x1 - 5.0, z0 + 5.0, z1 - 5.0), bld_polys, count=us_cfg,
        seed=1400 + len(k) * 37 + int(x0) % 41, min_bld_dist=6.0, min_sep=3.8)

    # Edge brush lines along selected forest/valley/meadow edges
    edge_lines = {
        "w1": [([(1600.0, -10060.0), (1700.0, -10020.0), (1712.0, -9900.0)], 0)],
        "w1b": [([(1740.0, -9920.0), (1790.0, -9880.0), (1860.0, -9850.0)], 0),
                ([(1728.0, -9760.0), (1810.0, -9782.0), (1868.0, -9802.0)], 0)],
        "w2a": [([(1890.0, -9840.0), (1930.0, -9810.0), (1950.0, -9780.0)], 0),
                ([(1884.0, -9805.0), (1920.0, -9790.0)], 0)],
        "e1n": [([(2370.0, -10500.0), (2400.0, -10520.0), (2420.0, -10545.0), (2475.0, -10540.0), (2540.0, -10535.0), (2570.0, -10500.0)], 0),
                ([(2380.0, -10580.0), (2400.0, -10630.0), (2420.0, -10688.0)], 0),
                ([(2450.0, -10460.0), (2520.0, -10465.0), (2570.0, -10460.0)], 0),
                ([(2500.0, -10510.0), (2500.0, -10650.0)], 0),
                ([(2368.0, -10620.0), (2430.0, -10610.0), (2490.0, -10605.0), (2570.0, -10610.0)], 0),
                ([(2370.0, -10555.0), (2440.0, -10575.0), (2520.0, -10590.0), (2585.0, -10560.0)], 0),
                ([(2375.0, -10470.0), (2420.0, -10495.0), (2480.0, -10480.0), (2560.0, -10475.0)], 0),
                ([(2372.0, -10688.0), (2440.0, -10650.0), (2520.0, -10655.0), (2588.0, -10680.0)], 0),
                ([(2545.0, -10450.0), (2555.0, -10520.0), (2545.0, -10590.0), (2560.0, -10640.0)], 0),
                ([(2400.0, -10440.0), (2410.0, -10520.0), (2420.0, -10595.0), (2405.0, -10660.0)], 0),
                ([(2465.0, -10435.0), (2470.0, -10510.0), (2455.0, -10580.0), (2475.0, -10630.0)], 0)],
        "e1": [([(2360.0, -10380.0), (2440.0, -10350.0), (2540.0, -10320.0)], 0),
               ([(2380.0, -10210.0), (2470.0, -10230.0), (2560.0, -10210.0)], 0)],
        "e3s": [([(2360.0, -9580.0), (2450.0, -9575.0), (2540.0, -9582.0)], 0)],
        "e3n": [([(2360.0, -9750.0), (2430.0, -9720.0), (2520.0, -9690.0)], 0)],
        "w2b": [([(1975.0, -9650.0), (2025.0, -9700.0), (2050.0, -9740.0)], 0),
                ([(2010.0, -9840.0), (2040.0, -9900.0), (2065.0, -9950.0)], 0)],
        "w3b": [([(2245.0, -9800.0), (2275.0, -9860.0), (2300.0, -9920.0)], 0),
                ([(2250.0, -9680.0), (2295.0, -9620.0)], 0)],
        "e2n": [([(2365.0, -9995.0), (2430.0, -9985.0), (2505.0, -9970.0)], 0),
                ([(2520.0, -10050.0), (2535.0, -10025.0)], 0)],
        "e2s": [([(2370.0, -9860.0), (2440.0, -9895.0), (2530.0, -9900.0)], 0),
                ([(2480.0, -9940.0), (2540.0, -9938.0)], 0)],
    }.get(k, [])
    for pts, side in edge_lines:
        try:
            stats["brush"] += add_shrub_line_c5(scene, pts, bld_polys, side=side, spacing=2.9,
                                                lat_off=3.0, jitter=1.3,
                                                seed=1750 + len(k) * 19 + int(pts[0][0]), height=1.55)
        except Exception as e:
            print("c5 brush line warn:", k, e)

    # 5) Extra closed yards / backyard sets on blocks with flat yards
    yard_c5 = {"w3b": 3, "e2n": 3, "e2s": 5, "e3s": 5, "e3n": 3, "w3": 1, "w2b": 2, 
               "w2a": 1, "w1": 2, "w1b": 2, "e1": 1}.get(k, 0)
    if yard_c5 > 0:
        stats["yards"] = add_extra_yards_c5(scene, rect, bld_polys, count=yard_c5,
                                            seed=2100 + len(k) * 29 + int(x0) % 61, min_sep=19.0)

    # 5b) Dense meadow/valley pockets directly visible from SV comparison cameras (sv02/03/04/06)
    pocket_cfg = {
        "w3": ([(2125.0, -9950.0), (2160.0, -9915.0), (2195.0, -9880.0), (2210.0, -9840.0)],
               (2095.0, 2215.0, -9990.0, -9840.0), 0, 4),
        "w1b": ([(1748.0, -9945.0), (1790.0, -9905.0), (1835.0, -9865.0), (1868.0, -9838.0)],
                (1738.0, 1868.0, -9965.0, -9810.0), 4, 14),
        "w2b": ([(1980.0, -9880.0), (2020.0, -9855.0), (2065.0, -9860.0)],
                (1972.0, 2078.0, -9950.0, -9785.0), 2, 6),
        "w3b": ([(2242.0, -9920.0), (2280.0, -9890.0), (2320.0, -9900.0)],
                (2232.0, 2348.0, -9960.0, -9840.0), 2, 6),
        "w2a": ([(1878.0, -9790.0), (1895.0, -9775.0), (1905.0, -9762.0)],
                (1840.0, 1910.0, -9808.0, -9752.0), 4, 12),
    }.get(k)
    if pocket_cfg is not None:
        p_pts, p_rect, p_gcnt, p_scnt = pocket_cfg
        try:
            stats["ground"] += add_ground_patches_c5(scene, p_rect, bld_polys, count=p_gcnt,
                                                     seed=3100 + len(k) * 23 + int(x0) % 47, min_sep=6.4)
            stats["understory"] += add_understory_scatter_c5(
                scene, p_rect, bld_polys, count=p_scnt, seed=3300 + len(k) * 17 + int(x0) % 43,
                min_bld_dist=4.5, min_sep=3.2)
            stats["brush"] += add_shrub_line_c5(scene, p_pts, bld_polys, side=0, spacing=3.0,
                                                lat_off=3.8, jitter=2.6, seed=3500 + len(k) * 29,
                                                height=1.65)
        except Exception as e:
            print("c5 pocket warn:", k, e)

    # 4c) Cycle 13: explicit small dappled meadow patches under sv02 canopy + mid-ground sv04 shrubs
    if k == "w3":
        sv02_spots = [(2176.8, -9911.3, 1.85), (2171.4, -9916.5, 1.75), (2166.3, -9922.0, 1.90),
                      (2183.4, -9913.8, 1.75), (2172.8, -9906.2, 1.80), (2161.8, -9928.4, 1.85),
                      (2178.4, -9917.6, 1.70), (2168.0, -9909.6, 1.75), (2174.0, -9923.8, 1.80),
                      (2163.2, -9916.4, 1.72), (2169.5, -9931.5, 1.80), (2179.0, -9905.0, 1.65)]
        n_p = 0
        for (sx, sz, rb) in sv02_spots:
            if not _pt_off_asph(scene, sx, sz, pad=0.9) or (bld_polys and _near_building(sx, sz, bld_polys, dist=1.6)):
                continue
            try:
                segs = 12
                pts = []
                okp = True
                for ii in range(segs):
                    ang = 2.0 * math.pi * ii / segs
                    rr = rb * (1.0 + 0.06 * math.sin(ii * 2.3 + sx * 0.1))
                    ox, oz = sx + rr * math.cos(ang), sz + rr * math.sin(ang)
                    if not _pt_off_asph(scene, ox, oz, pad=0.55):
                        okp = False
                        break
                    pts.append((ox, oz))
                if not okp:
                    continue
                # strict terrain-hugging guard: small spread only (<=0.16m) so disc follows slope
                ys = [float(scene.fsb.hgt_at(sx, sz))] + [float(scene.fsb.hgt_at(ox, oz)) for (ox, oz) in pts]
                if max(ys) - min(ys) > 0.16:
                    continue
                cy = float(scene.fsb.surface_y(sx, sz, mode="max_ground")) + 0.030
                rw = [(ox, float(scene.fsb.surface_y(ox, oz, mode="max_ground")) + 0.030, oz) for (ox, oz) in pts]
                mat = ["C5MeadowSiennaDE", "C5MeadowDryDE", "C5MeadowMossDE", "C5ForestFloorDE"][n_p % 4]
                for ii in range(segs):
                    jj = (ii + 1) % segs
                    _emit_up_tri(scene, (sx, cy, sz), rw[ii], rw[jj], mat)
                n_p += 1
            except Exception as e:
                print("c14 sv02 patch warn:", e)
        stats["ground"] += n_p
        # sv04 mid-ground shrub clusters
        sv04_shrubs = [(2062.0, -9832.0, 1.55, 0.86), (2072.0, -9838.5, 1.12, 0.68), (2054.0, -9843.0, 1.75, 0.95),
                       (2079.0, -9847.0, 1.00, 0.62), (2068.0, -9853.0, 1.48, 0.84), (2050.0, -9855.0, 1.22, 0.72),
                       (2085.0, -9838.0, 1.65, 0.90), (2058.0, -9862.0, 1.08, 0.64), (2074.0, -9861.0, 1.38, 0.80),
                       (2046.0, -9849.0, 0.96, 0.60)]
        n_s = 0
        for (bx, bz, bh_s, bs_s) in sv04_shrubs:
            if not _pt_off_asph(scene, bx, bz, pad=1.8) or (bld_polys and _near_building(bx, bz, bld_polys, dist=3.0)):
                continue
            try:
                _shrub_cluster_c5(scene, bx, bz, seed=7400 + n_s * 31, height=bh_s, spread=bs_s, n_extra=1 if n_s % 2 == 0 else 0)
                n_s += 1
            except Exception as e:
                print("c14 sv04 shrub warn:", e)
        stats["brush"] += n_s
        # Cycle 15 final polish: 3 low rocks + 1 low shrub framing sv02 foreground; +2 sv04 shrubs
        try:
            import ks094_c3_helpers as c3
            for (rx, rz, rsz) in ((2174.3, -9907.3, 0.62), (2179.5, -9911.2, 0.48), (2181.2, -9910.4, 0.42)):
                if not _pt_off_asph(scene, rx, rz, pad=1.0) or (bld_polys and _near_building(rx, rz, bld_polys, dist=1.4)):
                    continue
                gy = float(scene.fsb.hgt_at(rx, rz))
                c3.add_box8(scene, rx, rz, gy - 0.22, gy + rsz * 0.50, rsz * 1.30, rsz * 0.95,
                            "CreekRockDE" if rsz > 0.5 else "CreekRockDarkDE", yaw=0.6 + rx * 0.1, skip_bottom=False)
            for (bx, bz, bh, bs) in ((2176.0, -9908.0, 0.86, 0.56), (2056.5, -9831.4, 1.30, 0.74), (2076.0, -9829.0, 1.15, 0.66)):
                if not _pt_off_asph(scene, bx, bz, pad=1.8) or (bld_polys and _near_building(bx, bz, bld_polys, dist=2.8)):
                    continue
                _shrub_cluster_c5(scene, bx, bz, seed=7900 + int(bx * 3), height=bh, spread=bs, n_extra=0)
                stats["brush"] += 1
        except Exception as e:
            print("c15 polish warn:", e)

    # 5a) Cycle 6: dense sienna/olive/forest ground patches directly inside SV02/03/04/06 frusta
    sv_cfg = {
        "w3": [(2135.6, -9942.6, 29.18, 4), (2150.0, -9918.0, 29.18, 2), (2181.3, -9903.4, 329.35, 6), (2120.3, -9850.8, 345.26, 7), (2120.0, -9832.0, 345.0, 4)],
        "w1b": [(1788.5, -9905.1, 49.62, 14), (1835.0, -9865.0, 40.0, 6), (1852.0, -9770.0, 29.18, 6)],
        "w2a": [(1888.0, -9782.0, 29.18, 6), (1875.0, -9760.0, 29.18, 4)],
        "w2b": [(2066.3, -9812.1, 356.67, 12), (2025.0, -9855.0, 350.0, 7)],
        "w3b": [(2210.0, -9900.0, 335.0, 6)],
    }.get(k, [])
    for ci, (cx0, cz0, hdg, npt) in enumerate(sv_cfg):
        hr = math.radians(hdg)
        rng = random.Random(6100 + ci * 37 + int(cx0) % 31)
        placed_sv = []
        n_ok = 0
        tries = 0
        while n_ok < npt and tries < npt * 45:
            tries += 1
            dist = rng.uniform(4.0, 46.0)
            ang = hr + rng.uniform(-0.60, 0.60)
            wx = cx0 + math.sin(ang) * dist
            wz = cz0 - math.cos(ang) * dist
            if not (x0 + 7.0 <= wx <= x1 - 7.0 and z0 + 7.0 <= wz <= z1 - 7.0):
                continue
            if any(math.hypot(wx - p[0], wz - p[1]) < 4.2 for p in placed_sv):
                continue
            if not _pt_off_asph(scene, wx, wz, pad=0.9) or (bld_polys and _near_building(wx, wz, bld_polys, dist=1.8)):
                continue
            r_base = rng.uniform(3.0, 4.1)
            segs = 16
            angs = [2.0 * math.pi * i / segs + rng.uniform(-0.09, 0.09) for i in range(segs)]
            radii = [r_base * rng.uniform(0.94, 1.10) for _ in range(segs)]
            pts = [(wx + radii[i] * math.cos(angs[i]), wz + radii[i] * math.sin(angs[i])) for i in range(segs)]
            ok = True
            for (ox, oz) in pts:
                if not (1502.0 <= ox <= 2598.0 and -10698.0 <= oz <= -9552.0) or not _pt_off_asph(scene, ox, oz, pad=0.8):
                    ok = False
                    break
                if bld_polys and _near_building(ox, oz, bld_polys, dist=1.5):
                    ok = False
                    break
            if not ok:
                continue
            try:
                _ys = [float(scene.fsb.hgt_at(wx, wz))] + [float(scene.fsb.hgt_at(ox, oz)) for (ox, oz) in pts]
                if max(_ys) - min(_ys) > (0.30 if r_base > 4.2 else 0.42):
                    continue
            except Exception:
                continue
            mat = ["C5MeadowSiennaDE", "C5MeadowMossDE", "C5MeadowDryDE", "C5ForestFloorDE", "C5MeadowMossDE"][rng.randint(0, 4)]
            cy = float(scene.fsb.surface_y(wx, wz, mode="max_ground")) + 0.044
            ring_w = [(ox, float(scene.fsb.surface_y(ox, oz, mode="max_ground")) + 0.044, oz) for (ox, oz) in pts]
            for ii in range(segs):
                jj = (ii + 1) % segs
                _emit_up_tri(scene, (wx, cy, wz), ring_w[ii], ring_w[jj], mat)
            placed_sv.append((wx, wz))
            n_ok += 1
        stats["ground"] += n_ok

    # 6) e1a Erlenloch North: extra native trees + trail furniture
    if k == "e1n":
        existing_xz = [(te["x"], te["z"]) for te in scene.tree_instances]
        existing_xz.extend([(0.5 * (b[0] + b[1]), 0.5 * (b[2] + b[3])) for b in bld_polys])
        stats["trees"] = add_extra_trees_e1n(scene, bld_polys, existing_xz, count=14, seed=2311)
        stats["trail"] = add_e1n_trail_extra_c5(scene, bld_polys)

    # 6b) Cycle 11: dense mixed native trees along the far valley rim in w3 (sv03/sv04 skyline)
    if k == "w3":
        rim_pts = [
            (2091.0, -9895.0, "oak", 0.96), (2108.0, -9903.0, "birch", 0.92), (2127.0, -9904.0, "oak", 0.94),
            (2083.0, -9907.0, "conifer", 0.90), (2105.0, -9917.0, "oak", 0.98), (2129.0, -9919.0, "birch", 0.90),
            (2074.0, -9920.0, "oak", 0.95), (2101.0, -9932.0, "birch", 0.92), (2130.0, -9934.0, "conifer", 0.88),
            (2047.0, -9861.0, "oak", 0.94), (2065.0, -9865.0, "birch", 0.90), (2084.0, -9863.0, "oak", 0.96),
            (2041.0, -9875.0, "conifer", 0.88), (2064.0, -9880.0, "oak", 0.97), (2088.0, -9878.0, "birch", 0.91),
            (2111.0, -9864.0, "oak", 0.93), (2125.0, -9861.0, "birch", 0.88), (2109.0, -9885.0, "oak", 0.95),
            (2096.0, -9866.0, "birch", 0.89), (2088.0, -9890.0, "oak", 0.94), (2075.0, -9873.0, "conifer", 0.87),
            (2106.1, -9879.5, "oak", 0.90), (2115.3, -9887.0, "birch", 0.86), (2105.4, -9890.3, "oak", 0.92),
            (2121.8, -9897.7, "conifer", 0.85), (2057.0, -9842.6, "oak", 0.90), (2064.4, -9852.3, "birch", 0.86),
            (2078.4, -9855.4, "oak", 0.91), (2068.9, -9862.5, "conifer", 0.85),
        ]
        used = [(float(te["x"]), float(te["z"])) for te in scene.tree_instances]
        n_t = 0
        for (tx, tz, sp, scv) in rim_pts:
            if not (x0 + 3.0 <= tx <= x1 - 3.0 and z0 + 3.0 <= tz <= z1 - 3.0):
                continue
            if not _pt_off_asph(scene, tx, tz, pad=2.2) or (bld_polys and _near_building(tx, tz, bld_polys, dist=4.0)):
                continue
            if any(math.hypot(tx - ux, tz - uz) < 4.6 for ux, uz in used):
                continue
            try:
                scene.add_tree((tx, tz), species=sp, scale=scv, yaw_deg=(tx * 7 + tz * 3) % 360)
                used.append((tx, tz))
                n_t += 1
            except Exception as e:
                print("c11 rim tree warn:", e)
        stats["trees"] += n_t

    return stats


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

def _pt_off_asph(scene, wx, wz, pad=0.7):
    if scene.is_asphalt(wx, wz):
        return False
    for r in (pad, pad * 0.55):
        for k in range(8):
            ang = k * math.pi / 4.0
            if scene.is_asphalt(wx + r * math.cos(ang), wz + r * math.sin(ang)):
                return False
    return True


def _near_building(wx, wz, bld_polys, dist=4.0):
    if not bld_polys:
        return False
    for bx0, bx1, bz0, bz1, poly in bld_polys:
        if bx0 - dist <= wx <= bx1 + dist and bz0 - dist <= wz <= bz1 + dist:
            if _in_poly(wx, wz, poly):
                return True
            for j in range(len(poly)):
                if math.hypot(wx - poly[j][0], wz - poly[j][1]) < dist:
                    return True
    return False


def _in_poly(px, pz, poly):
    inside = False
    n = len(poly) - (1 if poly[0] == poly[-1] else 0)
    if n < 3:
        return False
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / (zj - zi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _dist_seg_point(a, b, p):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dz * dz
    if L2 < 1e-9:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / L2))
    return math.hypot(p[0] - (a[0] + dx * t), p[1] - (a[1] + dz * t))


def _seg_dist(a, b, c, d):
    best = 99.0
    for i in range(5):
        t = i / 4.0
        p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        for j in range(5):
            u = j / 4.0
            q = (c[0] + (d[0] - c[0]) * u, c[1] + (d[1] - c[1]) * u)
            best = min(best, math.hypot(p[0] - q[0], p[1] - q[1]))
    return best


def _emit_up_tri(scene, p0, p1, p2, mat):
    """Upward-facing world triangle."""
    l0 = scene.to_local(*p0)
    l1 = scene.to_local(*p1)
    l2 = scene.to_local(*p2)
    e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
    e2 = (l2[0] - l0[0], l2[1] - l0[1], l2[2] - l0[2])
    # local Y is north (-z world), local Z is up -> xy cross = up
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nz < 0.0:
        l1, l2 = l2, l1
    idxs = [scene.mesh.add_vert(*l0), scene.mesh.add_vert(*l1), scene.mesh.add_vert(*l2)]
    scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], smooth=False)


def _emit_up_quad(scene, pts4, mat):
    import ks094_c3_helpers as c3
    c3.emit_up_quad(scene, pts4, mat)


# ---------------------------------------------------------------------------
# C3 run de-duplication (no parallel hedge + fence 0.2-4.5m apart)
# ---------------------------------------------------------------------------

def dedup_c3_runs():
    """Remove C3 hedge runs running parallel (< 4.5m) to a C3 fence run on the same block."""
    import ks094_c3_helpers as c3
    if getattr(c3, "_c5_dedup_done", False):
        return
    dropped = 0
    for k in list(c3.C3_HEDGE_RUNS.keys()):
        hs = c3.C3_HEDGE_RUNS.get(k, [])
        fs = c3.C3_FENCE_RUNS.get(k, [])
        kept_h = []
        for h in hs:
            clash = False
            for f in fs:
                if _seg_dist(h[0], h[1], f[0], f[1]) < 4.5:
                    clash = True
                    break
            if not clash:
                kept_h.append(h)
            else:
                dropped += 1
        c3.C3_HEDGE_RUNS[k] = kept_h
    c3._c5_dedup_done = True
    print(f"  [c5] dropped {dropped} parallel C3 hedge runs adjacent to fences")


# ---------------------------------------------------------------------------
# Paved parking layby pads + parked cars
# ---------------------------------------------------------------------------

def _pad_clear(scene, wx, wz, yaw, hw_l, hw_w, margin=0.28):
    ca, sa = math.cos(yaw), math.sin(yaw)
    for su in (-1.0, -0.5, 0.0, 0.5, 1.0):
        for sv in (-1.0, -0.5, 0.0, 0.5, 1.0):
            lu = su * (hw_l + margin)
            lv = sv * (hw_w + margin)
            px = wx + lu * ca - lv * sa
            pz = wz + lu * sa + lv * ca
            if not (1504.0 <= px <= 2596.0 and -10696.0 <= pz <= -9554.0):
                return False
            if scene.is_asphalt(px, pz):
                return False
    return True


def add_layby_pad_c5(scene, wx, wz, yaw, hw_l=2.78, hw_w=1.36, mat="CobbleLaybyDE", mat_edge="LaybyEdgeStoneDE"):
    """Terrain-conforming paved layby pad (2x2 grid + buried skirt + perimeter granite kerb stones)."""
    import ks094_c3_helpers as c3
    ca, sa = math.cos(yaw), math.sin(yaw)

    def l2w(lu, lv):
        return (wx + lu * ca - lv * sa, wz + lu * sa + lv * ca)

    # check pad footprint strictly off asphalt
    if not _pad_clear(scene, wx, wz, yaw, hw_l, hw_w, margin=0.12):
        return False
    # 2x2 subdivided terrain-conforming top
    xs = (-hw_l, 0.0, hw_l)
    zs = (-hw_w, 0.0, hw_w)
    grid = []
    for iz, lv in enumerate(zs):
        row = []
        for lu in xs:
            gx, gz = l2w(lu, lv)
            gy = float(scene.fsb.surface_y(gx, gz, mode="max_ground"))
            row.append(gy)
        grid.append(row)
    y_med = sorted(grid[1] + [grid[0][0], grid[2][2]])[2]
    for ix in range(2):
        for iz in range(2):
            pts = []
            for (kx, kz) in ((ix, iz), (ix + 1, iz), (ix + 1, iz + 1), (ix, iz + 1)):
                gx, gz = l2w(xs[kx], zs[kz])
                pts.append((gx, grid[kz][kx] + 0.024, gz))
            _emit_up_quad(scene, pts, mat)

    # perimeter edge kerb stones (low 0.075m bevel stone border + buried skirt)
    perim = [
        (l2w(-hw_l, -hw_w), l2w(hw_l, -hw_w), -sa, ca),
        (l2w(hw_l, -hw_w), l2w(hw_l, hw_w), ca, sa),
        (l2w(hw_l, hw_w), l2w(-hw_l, hw_w), sa, -ca),
        (l2w(-hw_l, hw_w), l2w(-hw_l, -hw_w), -ca, -sa),
    ]
    n_seg = 4
    for a, b, nx, nz in perim:
        dx, dz = b[0] - a[0], b[1] - a[1]
        for si in range(n_seg):
            t0, t1 = si / float(n_seg), (si + 1) / float(n_seg)
            p0 = (a[0] + dx * t0, a[1] + dz * t0)
            p1 = (a[0] + dx * t1, a[1] + dz * t1)
            g0 = float(scene.fsb.surface_y(p0[0], p0[1], mode="max_ground")) + 0.024
            g1 = float(scene.fsb.surface_y(p1[0], p1[1], mode="max_ground")) + 0.024
            # outer vertical face (buried -0.25) and top strip (0.075 tall, 0.14 wide)
            ox0, oz0 = -nx * 0.14, -nz * 0.14
            c3.emit_wquad(scene, [(p0[0], g0 - 0.25, p0[1]), (p1[0], g1 - 0.25, p1[1]),
                                  (p1[0], g1 + 0.065, p1[1]), (p0[0], g0 + 0.065, p0[1])],
                          mat_edge, nx_ref=-nx, nz_ref=-nz)
            c3.emit_up_quad(scene, [(p0[0], g0 + 0.065, p0[1]), (p1[0], g1 + 0.065, p1[1]),
                                    (p1[0] + ox0, g1 + 0.065, p1[1] + oz0), (p0[0] + ox0, g0 + 0.065, p0[1] + oz0)],
                            mat_edge)
    return True


def add_car_on_layby_c5(scene, wx, wz, heading_deg, style, col, add_car_fn):
    """Ensure paved layby pad + bay lines, then seat the parked car on it (zero sink, zero road hits).
    Retries small lateral/longitudinal nudges if an existing prop/ribbon vertex overlaps the first spot."""
    import ks094_c4_helpers as c4
    hdg = float(heading_deg)
    rad = math.radians(hdg)
    c, s = math.cos(rad), math.sin(rad)
    # Try original spot, then small lateral & longitudinal nudges
    trials = [(0.0, 0.0)]
    for dl in (0.5, 1.0, 1.6, 2.2, -0.5, -1.0, -1.6, -2.2):
        trials.append((dl, 0.0))
    for dn in (0.45, -0.45, 0.85, -0.85):
        trials.append((0.0, dn))
        trials.append((0.8, dn))
        trials.append((-0.8, dn))
    best = None
    for dl, dn in trials:
        px = wx + dl * c + dn * s
        pz = wz - dl * s + dn * c
        # quick asphalt clearance check (rim pad 0.35m, body half 2.45 x 1.15)
        clr = True
        for u in (-2.55, 0.0, 2.55):
            for v in (-1.25, 0.0, 1.25):
                qx = px + u * c + v * s
                qz = pz - u * s + v * c
                if scene.is_asphalt(qx, qz):
                    clr = False
                    break
            if not clr:
                break
        if not clr:
            continue
        scene._c4_car_reason = "?"
        ok_car = add_car_fn(scene, px, pz, hdg, style=style, color=col)
        if ok_car:
            best = (px, pz)
            break
    if best is None:
        return False, 0
    px, pz = best
    # Paved pad under the car (ground-conforming; never neon lawn)
    yaw = math.radians(-hdg)
    pad_ok = add_layby_pad_c5(scene, px, pz, yaw, hw_l=2.78, hw_w=1.36)
    q_bay = c4.add_parking_bay_markings(scene, px, pz, -hdg, bays=1, bay_len=4.85, depth=2.05,
                                        require_asphalt=False, lift=0.034 if pad_ok else 0.018)
    return True, q_bay


# ---------------------------------------------------------------------------
# Ground-cover patches + dense shrub understory
# ---------------------------------------------------------------------------

def add_ground_patches_c5(scene, rect, bld_polys, count=24, seed=1100, min_sep=7.0):
    """Irregular terrain-conforming ground-cover patches (varied grass / dry meadow / forest floor)."""
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    mats = ["C5MeadowMossDE", "C5MeadowMossDE", "C5MeadowDryDE", "C5MeadowDryDE",
            "C5MeadowSiennaDE", "C5MeadowSiennaDE", "C5ForestFloorDE", "GrassMeadowOliveDE", "GrassMeadowDeepDE"]
    placed = []
    n_ok = 0
    tries = 0
    while n_ok < count and tries < count * 60:
        tries += 1
        wx = rng.uniform(max(x0 + 9.0, 1508.0), min(x1 - 9.0, 2592.0))
        wz = rng.uniform(max(z0 + 9.0, -10692.0), min(z1 - 9.0, -9558.0))
        # stay out of dense residential core unless edge zone
        if any(math.hypot(wx - p[0], wz - p[1]) < min_sep for p in placed):
            continue
        mat = mats[rng.randint(0, len(mats) - 1)]
        if mat == "C5CreekShingleDE":
            # creek banks only (west valley low area / e1n edge)
            if not (wx < 1930.0 or wz < -10380.0):
                mat = "C5ForestFloorDE"
        r_base = rng.uniform(3.4, 4.4) if mat != "C5CreekShingleDE" else rng.uniform(3.8, 4.4)
        segs = 14
        angs = [2.0 * math.pi * i / segs + rng.uniform(-0.10, 0.10) for i in range(segs)]
        # ensure opposite radii span > 8m so levitation uses 10th-percentile gap
        radii = [r_base * rng.uniform(0.94, 1.14) for _ in range(segs)]
        pts = [(wx + radii[i] * math.cos(angs[i]), wz + radii[i] * math.sin(angs[i])) for i in range(segs)]
        # clearance checks: all outer & mid vertices off asphalt, away from buildings
        ok = True
        for (ox, oz) in pts:
            if not (1502.0 <= ox <= 2598.0 and -10698.0 <= oz <= -9552.0):
                ok = False
                break
            if not _pt_off_asph(scene, ox, oz, pad=0.85):
                ok = False
                break
            if bld_polys and _near_building(ox, oz, bld_polys, dist=1.6):
                ok = False
                break
        if not ok:
            continue
        # mid ring check off asphalt too (avoid covering roads)
        for i in range(segs):
            mx_ = wx + radii[i] * 0.55 * math.cos(angs[i])
            mz_ = wz + radii[i] * 0.55 * math.sin(angs[i])
            if scene.is_asphalt(mx_, mz_) or (bld_polys and _near_building(mx_, mz_, bld_polys, dist=0.6)):
                ok = False
                break
        if not ok:
            continue
        # build center + outer ring fan at terrain + 0.042 (10th pct gap <= 0.05)
        try:
            _ys = [float(scene.fsb.hgt_at(wx, wz))] + [float(scene.fsb.hgt_at(ox, oz)) for (ox, oz) in pts]
            if max(_ys) - min(_ys) > 0.42:
                continue
            cy = float(scene.fsb.surface_y(wx, wz, mode="max_ground")) + 0.044
            c_w = (wx, cy, wz)
            ring_w = [(ox, float(scene.fsb.surface_y(ox, oz, mode="max_ground")) + 0.044, oz) for (ox, oz) in pts]
            for i in range(segs):
                j = (i + 1) % segs
                _emit_up_tri(scene, c_w, ring_w[i], ring_w[j], mat)
            placed.append((wx, wz))
            n_ok += 1
        except Exception as e:
            print("ground patch warn:", e)
    return n_ok


def _shrub_cluster_c5(scene, wx, wz, seed=1, height=1.45, spread=0.78, n_extra=0):
    """Multi-card dense understory shrub/lush brush cluster grounded below terrain (alpha-MASK)."""
    rng = random.Random(seed)
    gy = float(scene.fsb.hgt_at(wx, wz))
    n_cards = rng.randint(5, 7) + n_extra
    for k in range(n_cards):
        ang = rng.uniform(0, math.tau)
        ox = rng.uniform(-spread, spread) * 0.75
        oz = rng.uniform(-spread, spread) * 0.75
        h = height * rng.uniform(0.62, 1.22)
        half_u = 0.66 * rng.uniform(0.82, 1.28)
        half_v = h * 0.5 + 0.18
        cy = gy + h * 0.5 - 0.20
        c_loc = scene.to_local(wx + ox, cy, wz + oz)
        yaw_u = ang
        tilt = rng.uniform(-0.28, 0.28)
        u_vec = (math.cos(yaw_u), math.sin(yaw_u), tilt * 0.4)
        v_vec = (-math.sin(yaw_u) * 0.24, math.cos(yaw_u) * 0.24, 0.95)
        mat_c = "BotanicalLeafMaskDE" if (k % 3 != 0) else "BotanicalLeafDarkDE"
        scene.add_foliage_card(c_loc, u_vec, v_vec, half_u, half_v, mat_name=mat_c)
    # one low horizontal-ish ground-seal card to hide the base seam
    c_loc = scene.to_local(wx, gy + 0.24, wz)
    yaw_h = rng.uniform(0, math.tau)
    scene.add_foliage_card(c_loc, (math.cos(yaw_h), math.sin(yaw_h), 0.08),
                           (-math.sin(yaw_h), math.cos(yaw_h), 0.08),
                           0.88, 0.72, mat_name="BotanicalLeafDarkDE")


def add_understory_scatter_c5(scene, rect, bld_polys, count=30, seed=1400, min_bld_dist=6.0, min_sep=3.8):
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    placed = []
    n_ok = 0
    tries = 0
    while n_ok < count and tries < count * 80:
        tries += 1
        wx = rng.uniform(max(x0, 1506.0), min(x1, 2594.0))
        wz = rng.uniform(max(z0, -10694.0), min(z1, -9556.0))
        if not _pt_off_asph(scene, wx, wz, pad=1.90):
            continue
        if bld_polys and _near_building(wx, wz, bld_polys, dist=min_bld_dist):
            continue
        if any(math.hypot(wx - p[0], wz - p[1]) < min_sep for p in placed):
            continue
        # avoid roads/houses: simple slope check
        try:
            gy0 = float(scene.fsb.hgt_at(wx, wz))
            gy1 = float(scene.fsb.hgt_at(wx + 1.2, wz + 0.8))
            if abs(gy0 - gy1) > 1.6:
                continue
        except Exception:
            continue
        try:
            h = rng.uniform(1.05, 1.72)
            _shrub_cluster_c5(scene, wx, wz, seed=seed * 3 + n_ok * 23, height=h,
                              spread=rng.uniform(0.62, 0.88), n_extra=1 if (n_ok % 3 == 0) else 0)
            placed.append((wx, wz))
            n_ok += 1
        except Exception as e:
            print("c5 shrub warn:", e)
            continue
    return n_ok


def add_shrub_line_c5(scene, pts, bld_polys, side=0, spacing=2.9, lat_off=3.2, jitter=1.3,
                      seed=1750, height=1.5):
    """Dense brush/shrub understory line following a polyline (forest edge / valve bank / yard edge)."""
    rng = random.Random(seed)
    n_ok = 0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 2.0:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        n_st = max(1, int(round(L / spacing)))
        for si in range(n_st + 1):
            t = si / float(max(1, n_st))
            bx = a[0] + dx * t
            bz = a[1] + dz * t
            for attempt in range(4):
                lat = side * lat_off + rng.uniform(-jitter, jitter)
                along = rng.uniform(-1.1, 1.1)
                wx = bx + nx * lat + ux * along
                wz = bz + nz * lat + uz * along
                if not (1504.0 <= wx <= 2596.0 and -10696.0 <= wz <= -9554.0):
                    continue
                if not _pt_off_asph(scene, wx, wz, pad=1.85):
                    continue
                if bld_polys and _near_building(wx, wz, bld_polys, dist=3.2):
                    continue
                try:
                    _shrub_cluster_c5(scene, wx, wz, seed=seed + i * 97 + si * 13 + attempt * 7,
                                      height=rng.uniform(0.95, height), spread=rng.uniform(0.68, 0.95),
                                      n_extra=1 if (si % 2 == 0) else 0)
                    n_ok += 1
                    break
                except Exception:
                    continue
    return n_ok


# ---------------------------------------------------------------------------
# Geilebach bridge stone parapets + natural creek rock bed / boulders
# ---------------------------------------------------------------------------

def add_geilebach_bridge_c5(scene, k, rect):
    """Stone masonry parapets + culvert wing walls + creek shingle bed + boulders at the Geilebach bridge."""
    import ks094_c3_helpers as c3
    import ks094_c4_helpers as c4
    stats = {"parapet_segs": 0, "creek_tris": 0, "rocks": 0, "brush": 0}
    # Bridge geometry: Wolfhager Strasse bridge/culvert over Geilebach near (1868, -9786)..(1892, -9779)
    # Road tangent (WSW->ENE): u = (0.955, 0.297), outward normal north-west side n = (-0.297, 0.955)?
    # We place parapets along both edge offsets of the road at the low bank crossing.
    # Road centerline points around crossing:
    c_pts = [(1860.0, -9788.0), (1866.0, -9786.2), (1872.0, -9784.4), (1878.0, -9782.6),
             (1884.0, -9780.8), (1890.0, -9779.0)]
    # keep only inside current block
    x0, x1, z0, z1 = rect
    c_in = [p for p in c_pts if x0 <= p[0] <= x1 and z0 <= p[1] <= z1]
    if len(c_in) < 2:
        return stats

    # For each side of the road, find asphalt edge & place stone parapet wall just outside asphalt edge
    # (parapet thickness 0.42m, height 0.86m, solid dressed stone blocks with segmented piers/coping).
    for side in (-1.0, 1.0):
        run = []
        for i, p in enumerate(c_in):
            a = c_in[max(0, i - 1)]
            b = c_in[min(len(c_in) - 1, i + 1)]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz) or 1.0
            ux, uz = dx / L, dz / L
            nx, nz = -uz * side, ux * side
            # find asphalt edge distance
            d = 0.0
            while d < 7.5 and scene.is_asphalt(p[0] + nx * d, p[1] + nz * d):
                d += 0.10
            if d < 2.0 or d >= 7.3:
                continue
            off = d + 0.95  # stone wall inner face 0.95m off asphalt edge (curb/sidewalk clear)
            run.append((p[0], p[1], nx, nz, off, ux, uz))
        # filter to runs of at least 2 consecutive stations
        if len(run) < 2:
            continue
        # build wall between consecutive stations
        for i in range(len(run) - 1):
            p0, p1 = run[i], run[i + 1]
            if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 10.5:
                continue
            a = (p0[0] + p0[2] * p0[4], p0[1] + p0[3] * p0[4])
            b = (p1[0] + p1[2] * p1[4], p1[1] + p1[3] * p1[4])
            # Verify every point clear of asphalt
            seg_ok = True
            for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                qx = a[0] + (b[0] - a[0]) * t
                qz = a[1] + (b[1] - a[1]) * t
                for dd in (-0.30, 0.0, 0.30):
                    if scene.is_asphalt(qx + p0[2] * dd, qz + p0[3] * dd):
                        seg_ok = False
                        break
                if not seg_ok:
                    break
            if not seg_ok:
                continue
            ga = float(scene.fsb.surface_y(a[0], a[1], mode="max_ground"))
            gb = float(scene.fsb.surface_y(b[0], b[1], mode="max_ground"))
            # thinner if on steep slope to avoid levitation
            if abs(ga - gb) > 1.15:
                continue
            h_wall = 0.88
            th = 0.46
            y_bot = min(ga, gb) - 0.42
            y_top = max(ga, gb) + h_wall
            # body wall: two long faces + top + ends as quads
            nx, nz = p0[2], p0[3]
            a_in0 = (a[0] - nx * th * 0.5, a[1] - nz * th * 0.5)
            a_out0 = (a[0] + nx * th * 0.5, a[1] + nz * th * 0.5)
            a_in1 = (b[0] - nx * th * 0.5, b[1] - nz * th * 0.5)
            a_out1 = (b[0] + nx * th * 0.5, b[1] + nz * th * 0.5)
            # road-facing face
            c3.emit_wquad(scene, [(a_in0[0], y_bot, a_in0[1]), (a_in1[0], y_bot, a_in1[1]),
                                  (a_in1[0], y_top - 0.12, a_in1[1]), (a_in0[0], y_top - 0.12, a_in0[1])],
                          "BridgeStoneWallDE", nx_ref=-nx, nz_ref=-nz)
            # field-facing face
            c3.emit_wquad(scene, [(a_out0[0], y_bot, a_out0[1]), (a_out1[0], y_bot, a_out1[1]),
                                  (a_out1[0], y_top - 0.12, a_out1[1]), (a_out0[0], y_top - 0.12, a_out0[1])],
                          "BridgeStoneWallDE", nx_ref=nx, nz_ref=nz)
            # stone coping slab on top (slightly wider)
            ca = th * 0.5 + 0.07
            a_c0 = (a[0] - nx * ca, a[1] - nz * ca)
            a_c1 = (a[0] + nx * ca, a[1] + nz * ca)
            b_c0 = (b[0] - nx * ca, b[1] - nz * ca)
            b_c1 = (b[0] + nx * ca, b[1] + nz * ca)
            c3.emit_up_quad(scene, [(a_c0[0], y_top, a_c0[1]), (b_c0[0], y_top, b_c0[1]),
                                    (b_c1[0], y_top, b_c1[1]), (a_c1[0], y_top, a_c1[1])],
                            "BridgeStoneDarkDE")
            c3.emit_wquad(scene, [(a_c0[0], y_top - 0.12, a_c0[1]), (b_c0[0], y_top - 0.12, b_c0[1]),
                                  (b_c0[0], y_top, b_c0[1]), (a_c0[0], y_top, a_c0[1])],
                          "BridgeStoneDarkDE", nx_ref=-nx, nz_ref=-nz)
            c3.emit_wquad(scene, [(a_c1[0], y_top - 0.12, a_c1[1]), (b_c1[0], y_top - 0.12, b_c1[1]),
                                  (b_c1[0], y_top, b_c1[1]), (a_c1[0], y_top, a_c1[1])],
                          "BridgeStoneDarkDE", nx_ref=nx, nz_ref=nz)
            # end piers (squat dressed stone masonry pillars every station) - skip if corner touches asphalt
            for pt in (a, b):
                c_ok = True
                for ddx in (-0.42, 0.0, 0.42):
                    for ddz in (-0.42, 0.0, 0.42):
                        if scene.is_asphalt(pt[0] + ddx, pt[1] + ddz):
                            c_ok = False
                            break
                    if not c_ok:
                        break
                if not c_ok:
                    continue
                gy_p = float(scene.fsb.surface_y(pt[0], pt[1], mode="max_ground"))
                c3.add_box8(scene, pt[0], pt[1], gy_p - 0.45, gy_p + h_wall + 0.14, th + 0.20, th + 0.20,
                            "BridgeStoneDarkDE", yaw=math.atan2(p0[6], p0[5]), skip_bottom=False)
                c3.add_box8(scene, pt[0], pt[1], gy_p + h_wall + 0.14, gy_p + h_wall + 0.23, th + 0.30, th + 0.30,
                            "SandstoneBuffDE", yaw=math.atan2(p0[6], p0[5]), skip_bottom=False)
            # concrete culvert arch abutment block under bridge on field side (dark stone)
            mid_x = 0.5 * (a[0] + b[0]) + nx * (th * 0.5 + 0.55)
            mid_z = 0.5 * (a[1] + b[1]) + nz * (th * 0.5 + 0.55)
            if _pt_off_asph(scene, mid_x, mid_z, pad=0.55):
                gm = float(scene.fsb.surface_y(mid_x, mid_z, mode="max_ground"))
                c3.add_box8(scene, mid_x, mid_z, gm - 0.5, gm + 0.48, 1.15, 0.56, "BridgeStoneDarkDE",
                            yaw=math.atan2(p0[6], p0[5]), skip_bottom=False)
            stats["parapet_segs"] += 1

    # Natural creek gravel/shingle bed strip + bank boulders along the Geilebach corridor near the bridge
    # (purely visual terrain-conforming ground strips & rocks; zero opaque water so live water/ground shows through)
    creek_pts = [(1836.0, -9799.0), (1848.0, -9795.5), (1860.0, -9791.8), (1874.0, -9790.0),
                 (1888.0, -9789.2), (1900.0, -9786.4), (1912.0, -9782.6)]
    creek_in = [p for p in creek_pts if x0 - 1.0 <= p[0] <= x1 + 1.0 and z0 - 1.0 <= p[1] <= z1 + 1.0]
    rng = random.Random(5150 + len(k) * 3)
    # creek shingle quads across channel width 3.0..4.2m (terrain-conforming, +0.022 above ground, off asphalt)
    for i in range(len(creek_pts) - 1):
        a, b = creek_pts[i], creek_pts[i + 1]
        if not (x0 + 1.0 <= a[0] <= x1 - 1.0 and z0 + 1.0 <= a[1] <= z1 - 1.0
                and x0 + 1.0 <= b[0] <= x1 - 1.0 and z0 + 1.0 <= b[1] <= z1 - 1.0):
            continue
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 1.0:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        n_sub = max(1, int(round(L / 3.2)))
        for si in range(n_sub):
            t0, t1 = si / float(n_sub), (si + 1) / float(n_sub)
            p0 = (a[0] + dx * t0, a[1] + dz * t0)
            p1 = (a[0] + dx * t1, a[1] + dz * t1)
            # skip segments where any strip point overlaps asphalt (keeps road_hits == 0)
            strip_ok = True
            for lat in (-2.2, -1.1, 0.0, 1.1, 2.2):
                for pt in (p0, p1):
                    if not (1504.0 <= pt[0] + nx * lat <= 2596.0 and -10696.0 <= pt[1] + nz * lat <= -9554.0):
                        strip_ok = False
                        break
                    if scene.is_asphalt(pt[0] + nx * lat, pt[1] + nz * lat):
                        strip_ok = False
                        break
                if not strip_ok:
                    break
            if not strip_ok:
                continue
            # two lateral quads (left half & right half) conforming to terrain
            for (l0, l1) in ((-2.25, 0.0), (0.0, 2.25)):
                q = []
                for pt, lat in ((p0, l0), (p1, l0), (p1, l1), (p0, l1)):
                    qx, qz = pt[0] + nx * lat, pt[1] + nz * lat
                    gy = float(scene.fsb.surface_y(qx, qz, mode="max_ground")) + 0.024
                    q.append((qx, gy, qz))
                if max(v[1] for v in q) - min(v[1] for v in q) > 0.85:
                    continue
                _emit_up_quad(scene, q, "C5CreekShingleDE")
                stats["creek_tris"] += 2
            # bank boulders & stone blocks along both banks
            for side in (-1.0, 1.0):
                for _ in range(2):
                    lat = side * rng.uniform(1.8, 3.3)
                    tt = rng.uniform(t0, t1)
                    rx_ = a[0] + dx * tt + nx * lat
                    rz_ = a[1] + dz * tt + nz * lat
                    if not (1506.0 <= rx_ <= 2594.0 and -10694.0 <= rz_ <= -9556.0) or not _pt_off_asph(scene, rx_, rz_, pad=0.9):
                        continue
                    if bld_polys_global and _near_building(rx_, rz_, bld_polys_global, dist=1.2):
                        continue
                    gy = float(scene.fsb.hgt_at(rx_, rz_))
                    r_sz = rng.uniform(0.38, 0.78)
                    mat_r = "CreekRockDE" if rng.random() < 0.6 else "BridgeStoneDarkDE"
                    # low faceted rock (octagonal prism box-like boulder, grounded into terrain)
                    c3.add_box8(scene, rx_, rz_, gy - 0.28, gy + r_sz * 0.55, r_sz * 1.35, r_sz * 0.98,
                                mat_r, yaw=rng.uniform(0, math.tau), skip_bottom=False)
                    stats["rocks"] += 1
            # low brush/shrubs overhanging the creek banks (outside asphalt)
            if (i + si) % 2 == 0:
                for side in (-1.0, 1.0):
                    lat = side * rng.uniform(2.6, 4.4)
                    bx_ = 0.5 * (p0[0] + p1[0]) + nx * lat
                    bz_ = 0.5 * (p0[1] + p1[1]) + nz * lat
                    if _pt_off_asph(scene, bx_, bz_, pad=1.85) and not _near_building(bx_, bz_, bld_polys_global, dist=2.4):
                        try:
                            _shrub_cluster_c5(scene, bx_, bz_, seed=5200 + i * 31 + si * 7 + int(side * 3),
                                              height=rng.uniform(1.05, 1.6), spread=0.85, n_extra=1)
                            stats["brush"] += 1
                        except Exception:
                            pass
    return stats


bld_polys_global = []


# ---------------------------------------------------------------------------
# Coherent closed yards with gates + extra yard sets
# ---------------------------------------------------------------------------

def coherent_yards_c5(scene, k, rect, bld_polys, streets_osm, seed=900):
    """Place coherent yard enclosures (gate + corner posts, no parallel hedge/fence) along residential lanes.
    Also closes extra front/side yard perimeters with a single fence line per yard (max 3 per block)."""
    import ks094_c3_helpers as c3
    import ks094_c4_helpers as c4
    x0, x1, z0, z1 = rect
    rng = random.Random(seed + 53)
    # existing C3 runs on this block (fences & hedges) to avoid parallel duplicates
    c3_runs = []
    for h in c3.C3_HEDGE_RUNS.get(k, []):
        c3_runs.append((h[0], h[1]))
    for f in c3.C3_FENCE_RUNS.get(k, []):
        c3_runs.append((f[0], f[1]))
    cand_streets = []
    for st in streets_osm:
        hw = (st.get("highway") or "").lower()
        if hw not in ("residential", "unclassified", "service"):
            continue
        pts = [(float(p[0]), float(p[1])) for p in (st.get("geometry_world") or []) if len(p) >= 2]
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            if not (x0 + 7.0 <= a[0] <= x1 - 7.0 and z0 + 7.0 <= a[1] <= z1 - 7.0):
                continue
            if not (x0 + 7.0 <= b[0] <= x1 - 7.0 and z0 + 7.0 <= b[1] <= z1 - 7.0):
                continue
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 10.0:
                continue
            cand_streets.append((a, b, L))
    rng.shuffle(cand_streets)
    n_f = 0
    n_h = 0
    placed_corner = []
    max_yards = 2
    for a, b, L in cand_streets:
        if n_f + n_h >= max_yards:
            break
        dx, dz = b[0] - a[0], b[1] - a[1]
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        for t_start in (0.16, 0.42, 0.66):
            if n_f + n_h >= max_yards:
                break
            run_l = min(12.0, L * 0.48)
            p0x, p0z = a[0] + dx * t_start, a[1] + dz * t_start
            p1x, p1z = p0x + ux * run_l, p0z + uz * run_l
            for side in (1.0, -1.0):
                mx, mz = 0.5 * (p0x + p1x), 0.5 * (p0z + p1z)
                if not scene.is_asphalt(mx, mz):
                    continue
                d = 0.0
                while d < 8.0 and scene.is_asphalt(mx + nx * side * d, mz + nz * side * d):
                    d += 0.15
                if d >= 7.5:
                    continue
                off = d + 1.9
                qa = (p0x + nx * side * off, p0z + nz * side * off)
                qb = (p1x + nx * side * off, p1z + nz * side * off)
                if not (x0 + 3.5 <= qa[0] <= x1 - 3.5 and x0 + 3.5 <= qb[0] <= x1 - 3.5
                        and z0 + 3.5 <= qa[1] <= z1 - 3.5 and z0 + 3.5 <= qb[1] <= z1 - 3.5):
                    continue
                if _near_building(qa[0], qa[1], bld_polys, dist=1.8) or _near_building(qb[0], qb[1], bld_polys, dist=1.8):
                    continue
                # avoid parallel to any existing C3 run or previously placed run (< 5.0m)
                too_close = False
                for (ra, rb) in c3_runs:
                    if _seg_dist(qa, qb, ra, rb) < 5.2:
                        too_close = True
                        break
                if too_close:
                    continue
                if any(math.hypot(qa[0] - p[0], qa[1] - p[1]) < 12.0 or math.hypot(qb[0] - p[0], qb[1] - p[1]) < 12.0
                       for p in placed_corner):
                    continue
                style = rng.choice(("wood", "picket", "chainlink", "wood"))
                hgt = 1.18 if style == "chainlink" else 1.04
                ok = c4.add_garden_fence_c4(scene, [qa, qb], style=style, height=hgt, seed=seed + n_f * 17 + 3)
                if ok:
                    stats_f = True
                    n_f += 1
                    # corner return post/segment enclosing yard on one end (with gate built into main run)
                    rx, rz = qb[0] + nx * side * 4.2, qb[1] + nz * side * 4.2
                    if not scene.is_asphalt(rx, rz) and not _near_building(rx, rz, bld_polys, dist=1.5):
                        # short return run (no gate collision)
                        c3.add_box8(scene, qb[0], qb[1], float(scene.fsb.hgt_at(qb[0], qb[1])) - 0.35,
                                    float(scene.fsb.hgt_at(qb[0], qb[1])) + hgt + 0.18, 0.14, 0.14,
                                    "TimberLightDE", yaw=math.atan2(uz, ux))
                    placed_corner.append(qb)
                    c3_runs.append((qa, qb))
                    break
                elif n_h < max_yards - n_f:
                    if c3.add_compact_hedge(scene, [qa, qb], height=rng.uniform(1.04, 1.15), width=0.78,
                                            seed=seed + 100 + n_h * 11):
                        n_h += 1
                        placed_corner.append(qb)
                        c3_runs.append((qa, qb))
                        break
    return {"fences": n_f, "hedges": n_h}


def add_extra_yards_c5(scene, rect, bld_polys, count=3, seed=2100, min_sep=19.0):
    """Add lived-in backyard sets (shed + patio + path + beds/laundry) on flat yards."""
    import ks094_c3_helpers as c3
    import ks094_c4_helpers as c4
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    placed = []
    n_sets = 0
    tries = 0
    # register some candidate anchors away from roads/buildings
    while n_sets < count and tries < 420:
        tries += 1
        wx = rng.uniform(x0 + 7.0, x1 - 7.0)
        wz = rng.uniform(max(z0 + 7.0, -10040.0), z1 - 7.0)
        if wz < -10040.0:
            continue
        if any(math.hypot(wx - p[0], wz - p[1]) < min_sep for p in placed):
            continue
        if not c4._yard_spot_clear(scene, wx, wz, r=3.2, bld_polys=bld_polys, min_road=3.0):
            continue
        # avoid existing scene vertices (trees/props): quick check of ground-level foliage/boxes
        yaw = rng.uniform(0.0, math.tau)
        style = "laundry" if (n_sets % 2 == 1) else "raised"
        v0, f0, cp0 = len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles)
        try:
            c4.build_yard_set(scene, wx, wz, yaw, seed=seed + n_sets * 19, style=style)
        except Exception as e:
            print("c5 yard warn:", e)
            c3._rollback_c3(scene, v0, f0, cp0)
            continue
        if c3._check_new_verts_off_asphalt_c3(scene, v0, f0, cp0):
            placed.append((wx, wz))
            n_sets += 1
        else:
            c3._rollback_c3(scene, v0, f0, cp0)
    return n_sets


# ---------------------------------------------------------------------------
# Extra e1a Erlenloch North native trees + extra ribbons
# ---------------------------------------------------------------------------

def add_extra_trees_e1n(scene, bld_polys, existing_xz, count=14, seed=2311):
    import ks094_c3_helpers as c3
    rng = random.Random(seed)
    used = list(existing_xz)
    for te in scene.tree_instances:
        used.append((float(te["x"]), float(te["z"])))
    species_cycle = ["oak", "birch", "oak", "conifer", "birch", "oak", "birch", "conifer"]
    n_ok = 0
    tries = 0
    while n_ok < count and tries < count * 60:
        tries += 1
        wx = rng.uniform(2362.0, 2588.0)
        wz = rng.uniform(-10688.0, -10430.0)
        if not _pt_off_asph(scene, wx, wz, pad=2.4):
            continue
        if bld_polys and _near_building(wx, wz, bld_polys, dist=9.5):
            continue
        if any(math.hypot(wx - ux, wz - uz) < 7.2 for ux, uz in used):
            continue
        try:
            ys = [float(scene.fsb.hgt_at(wx + dx, wz + dz)) for dx, dz in ((0, 0), (1.8, 0), (-1.8, 0), (0, 1.8), (0, -1.8))]
            if max(ys) - min(ys) > 2.6:
                continue
        except Exception:
            continue
        sp = species_cycle[(n_ok + seed) % len(species_cycle)]
        scv = round(rng.uniform(0.82, 1.05), 2)
        try:
            scene.add_tree((wx, wz), species=sp, scale=scv, yaw_deg=(wx * 11 + wz * 3 + n_ok * 29) % 360)
            used.append((wx, wz))
            n_ok += 1
        except Exception as e:
            print("c5 e1n tree warn:", e)
    return n_ok


def add_extra_ribbons_c5(scene, k, rect, bld_polys, bbox):
    """Extend smooth grade-following hillside sidewalk ribbons to remaining blocks/sides."""
    import ks094_c4_helpers as c4
    x0, x1, z0, z1 = rect
    ribbon_extra = {
        "w1": [
            ([(1688.4, -9676.9), (1698.4, -9574.1)], 1, 1.70, 1.9),
            ([(1698.4, -9574.1), (1650.0, -9572.6), (1595.8, -9571.1)], 1, 1.70, 1.9),
            ([(1698.4, -9574.1), (1650.0, -9572.6), (1595.8, -9571.1)], -1, 1.70, 2.2),
            ([(1706.2, -9866.7), (1690.9, -9884.5), (1648.1, -9945.9)], 1, 1.70, 2.1),
            ([(1678.4, -9843.8), (1705.2, -9841.8)], 1, 1.68, 1.7),
        ],
        "w2b": [
            ([(1968.8, -9618.8), (2002.3, -9624.2), (2036.8, -9626.5), (2052.7, -9628.2)], 1, 1.70, 1.8),
            ([(2041.0, -9697.3), (2013.9, -9719.8), (1975.6, -9745.5), (1964.3, -9751.8)], -1, 1.70, 1.8),
        ],
        "w3b": [
            ([(2277.6, -9732.2), (2291.4, -9745.9), (2314.7, -9727.8)], 1, 1.70, 1.8),
            ([(2277.6, -9732.2), (2291.4, -9745.9), (2331.6, -9786.0), (2341.4, -9795.2)], -1, 1.70, 1.8),
            ([(2277.6, -9732.2), (2242.7, -9751.5)], 1, 1.68, 1.8),
        ],
        "e2n": [
            ([(2573.8, -10006.0), (2562.5, -10019.9), (2550.9, -10028.9), (2518.9, -10046.4)], 1, 1.70, 1.8),
            ([(2573.8, -10006.0), (2562.5, -10019.9), (2550.9, -10028.9), (2518.9, -10046.4)], -1, 1.70, 1.8),
            ([(2564.1, -9958.5), (2481.7, -9982.4)], 1, 1.68, 1.9),
        ],
        "e2s": [
            ([(2396.3, -9841.7), (2372.5, -9826.4), (2358.0, -9812.0)], 1, 1.68, 1.6),
            ([(2548.0, -9862.0), (2560.0, -9858.0)], 1, 1.68, 1.6),
        ],
        "e3n": [
            ([(2551.1, -9613.1), (2567.5, -9632.8), (2578.3, -9641.7)], 1, 1.70, 1.8),
            ([(2578.3, -9641.7), (2568.6, -9647.5), (2533.2, -9691.1), (2522.2, -9708.6),
              (2515.7, -9715.7), (2479.6, -9736.7), (2420.8, -9783.1)], 1, 1.70, 2.0),
        ],
        "e3s": [
            ([(2578.3, -9641.7), (2568.6, -9647.5)], 1, 1.70, 1.6),
            ([(2527.9, -9577.6), (2503.3, -9579.1), (2486.7, -9576.9)], 1, 1.70, 1.7),
            ([(2527.9, -9577.6), (2542.6, -9602.7)], 1, 1.70, 1.7),
            ([(2551.1, -9613.1), (2567.5, -9632.8), (2578.3, -9641.7)], -1, 1.70, 1.8),
            ([(2542.6, -9602.7), (2551.1, -9613.1)], 1, 1.70, 1.7),
        ],
        "e1n": [
            ([(2530.1, -10443.1), (2535.2, -10442.4), (2547.2, -10441.7), (2574.4, -10440.1)], 1, 1.70, 1.5),
            ([(2547.2, -10441.7), (2548.3, -10451.4)], -1, 1.65, 1.5),
            ([(2496.8, -10443.1), (2530.1, -10443.1)], -1, 1.65, 1.6),
        ],
        "w2a": [
            ([(1936.0, -9733.7), (1942.0, -9735.3), (1964.3, -9751.8)], 1, 1.70, 1.8),
            ([(1910.0, -9795.0), (1936.0, -9780.0), (1955.0, -9760.0)], 1, 1.68, 1.8),
        ],
    }.get(k, [])
    st_tot = 0
    for cpts, side, width, step in ribbon_extra:
        pts_in = [p for p in cpts if x0 + 2.0 <= p[0] <= x1 - 2.0 and z0 + 2.0 <= p[1] <= z1 - 2.0]
        if len(pts_in) >= 2:
            try:
                st_tot += c4.add_grade_sidewalk_ribbon(scene, pts_in, side=side, width=width, curb_h=0.12, curb_w=0.18,
                                                       bbox=bbox, bld_polys=bld_polys, min_run_m=5.0, step_m=step)
            except Exception as e:
                print("c5 ribbon warn:", k, e)
    return st_tot
