#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-007 -- Rathaus / Obere Koenigsstrasse / Brueder-Grimm-Platz (Kassel Mitte, Tier 1 Hero)
Cycle 1 Builder. Builds 6 sub-block GLBs (<= 3.45 MiB each):
  1. ks007_rathaus_hero.glb              -- bespoke neo-baroque Kassel Rathaus, grand stair,
                                            gilded lions, turret, roofs/dormers, forecourt paving,
                                            Aschrottbrunnen, Henschelbrunnen, benches, flagpoles.
  2. ks007_east_karlskirche.glb          -- bespoke Karlskirche oval church, Filmpalast, C&A + east blocks.
  3. ks007_streetscape_tram.glb          -- tram rails/cobble beds, catenary masts/wires, tram platforms,
                                            NVV stop pylons, street lamps, StVO signs, zebra crossings, props.
  4. ks007_west_north_bgp.glb            -- Brueder-Grimm-Platz paving + trees + all NW buildings.
  5. ks007_west_south_blocks.glb         -- SW quarter blocks + SW streetscape.
  6. ks007_obere_koenigsstr_blocks.glb   -- central Obere Koenigsstrasse blocks incl. Galeria heroes.

Strictly ASCII / English. Run under Blender via sector_pipeline.py --run.
"""
from __future__ import annotations

import json
import math
import os
import sys

ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
MODELS = ROOT + "/models"
SDIR = MODELS + "/kassel_v400/sectors/KS-007"
BUILD_DIR = SDIR + "/build"
EXPORTS_DIR = SDIR + "/exports"
LANDMARKS_DIR = ROOT + "/docs/game_assets/landmarks"
for _p in (
    MODELS + "/baunatal_redzone_v300",
    MODELS + "/baunatal_redzone_v300/mapkit",
    MODELS + "/baunatal_v300",
    MODELS + "/kassel_v400/tools",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np
from PIL import Image, ImageDraw
from mapkit import MapScene
from mapkit import furniture_de
from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh

SECTOR_ID = "KS-007"
TILES = [(412, 386)]
MAX_MIB = 3.45
S2 = 0.70710678

# Rathaus local frame (anchor at top of grand stair)
RA_X, RA_Z = 6337.73, -6659.29
RATH_Y0 = 169.60

# ---------------------------------------------------------------------------
# Basic geometry helpers
# ---------------------------------------------------------------------------

def _flip_for_normal(scene, p0, p1, p2, p3, expected_n):
    if expected_n is None:
        return (p0, p1, p2, p3), False
    a = scene.to_local(*p0)
    b = scene.to_local(*p1)
    c = scene.to_local(*p2)
    en = (expected_n[0], -expected_n[2], expected_n[1])
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
        return (p0, p3, p2, p1), True
    return (p0, p1, p2, p3), False


def add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=2.0, expected_n=None, uv_rect=None, smooth=False):
    pts, flipped = _flip_for_normal(scene, p0, p1, p2, p3, expected_n)
    loc = [scene.to_local(*p) for p in pts]
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        if flipped:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    else:
        inv = 1.0 / max(0.1, float(uv_scale))
        w = math.sqrt(sum((pts[1][k] - pts[0][k]) ** 2 for k in range(3))) * inv
        h = math.sqrt(sum((pts[3][k] - pts[0][k]) ** 2 for k in range(3))) * inv
        uvs = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
        if flipped:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def add_quad_up(scene, p0, p1, p2, p3, mat, uv_scale=2.0):
    loc = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
    scene.mesh.add_quad_auto_uv(loc[0], loc[1], loc[2], loc[3], mat, uv_scale=1.0 / max(0.1, uv_scale), force_up=True)


def add_tri_up(scene, p0, p1, p2, mat, uv_scale=2.0):
    l0, l1, l2 = [scene.to_local(*p) for p in (p0, p1, p2)]
    e1 = (l1[0] - l0[0], l1[1] - l0[1])
    e2 = (l2[0] - l0[0], l2[1] - l0[1])
    if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
        l1, l2 = l2, l1
    inv = 1.0 / max(0.1, uv_scale)
    uvs = [(l0[0] * inv, l0[1] * inv), (l1[0] * inv, l1[1] * inv), (l2[0] * inv, l2[1] * inv)]
    scene.mesh.add_tri_world(l0, l1, l2, mat, uvs=uvs, smooth=False)


def add_poly_fan_up(scene, pts_world, mat, uv_scale=2.0):
    locs = [scene.to_local(*p) for p in pts_world]
    n = len(locs)
    if n < 3:
        return
    cx = sum(p[0] for p in locs) / n
    cy = sum(p[1] for p in locs) / n
    cz = sum(p[2] for p in locs) / n
    a2 = sum(locs[i][0] * locs[(i + 1) % n][1] - locs[(i + 1) % n][0] * locs[i][1] for i in range(n))
    order = list(range(n)) if a2 > 0 else list(reversed(range(n)))
    ci = scene.mesh.add_vert(cx, cy, cz)
    idxs = [scene.mesh.add_vert(*p) for p in locs]
    inv = 1.0 / max(0.1, uv_scale)
    for k in range(len(order)):
        i0 = order[k]
        i1 = order[(k + 1) % len(order)]
        p0 = locs[i0]
        p1 = locs[i1]
        scene.mesh.add_face(
            [ci, idxs[i0], idxs[i1]], mat,
            uvs=[(cx * inv, cy * inv), (p0[0] * inv, p0[1] * inv), (p1[0] * inv, p1[1] * inv)],
            smooth=False,
        )


def add_box_world(scene, wx0, wx1, wy0, wy1, wz0, wz1, mat, tile=2.0, skip_bottom=True):
    if wx1 < wx0:
        wx0, wx1 = wx1, wx0
    if wy1 < wy0:
        wy0, wy1 = wy1, wy0
    if wz1 < wz0:
        wz0, wz1 = wz1, wz0
    a = scene.to_local(wx0, wy0, wz0)
    b = scene.to_local(wx1, wy1, wz1)
    pmin = (min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2]))
    pmax = (max(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2]))
    scene.mesh.add_box_world(pmin, pmax, mat, uv_scale=1.0 / max(0.1, tile), skip_bottom=skip_bottom)


def add_cyl_world(scene, wx, wz, y0, y1, r, mat, segs=10, tile=2.0, cap_top=True, cap_bottom=False):
    lx = wx - scene.anchor_x
    ly = -(wz - scene.anchor_z)
    z0 = y0 - scene.anchor_y
    z1 = y1 - scene.anchor_y
    scene.mesh.add_cylinder_world(lx, ly, z0, z1, r, mat, segs=segs, cap_top=cap_top, cap_bottom=cap_bottom,
                                  uv_scale=1.0 / max(0.1, tile))


def safe_spot(scene, wx, wz, pad=0.7, max_r=9.0):
    fsb = scene.fsb
    def _bad(x, z):
        return fsb.has_asphalt_pad(x, z, pad=pad) or in_any_building(x, z, pad=0.35) or in_keep_clear(x, z, pad=0.4)
    if not _bad(wx, wz):
        return wx, wz
    for r in (0.8, 1.5, 2.2, 3.2, 4.5, 6.0, 8.0, max_r):
        for k in range(16):
            a = 2.0 * math.pi * k / 16.0
            tx = wx + r * math.cos(a)
            tz = wz + r * math.sin(a)
            if not _bad(tx, tz):
                return tx, tz
    return wx, wz


def point_in_poly(x, z, poly):
    ins = False
    n = len(poly)
    for i in range(n):
        x1, z1 = poly[i]
        x2, z2 = poly[(i + 1) % n]
        if ((z1 > z) != (z2 > z)) and (x < (x2 - x1) * (z - z1) / (z2 - z1 + 1e-15) + x1):
            ins = not ins
    return ins


def ensured_ccw(poly):
    n = len(poly)
    a2 = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    if a2 > 0.0:
        return list(reversed(poly))
    return list(poly)


def poly_area(poly):
    n = len(poly)
    return abs(sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))) * 0.5


def rdp_closed(pts, eps=1.6):
    if len(pts) < 4:
        return list(pts)

    def dseg(p, a, b):
        dx, dz = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dz * dz
        if l2 < 1e-12:
            return math.hypot(p[0] - a[0], p[1] - a[1])
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / l2))
        return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dz))

    def rec(arr):
        if len(arr) <= 2:
            return arr
        dmax, idx = 0.0, 0
        for i in range(1, len(arr) - 1):
            d = dseg(arr[i], arr[0], arr[-1])
            if d > dmax:
                dmax, idx = d, i
        if dmax > eps:
            return rec(arr[:idx + 1])[:-1] + rec(arr[idx:])
        return [arr[0], arr[-1]]

    half = len(pts) // 2
    a = rec(pts[:half + 1])
    b = rec(pts[half:] + [pts[0]])
    out = a[:-1] + b[:-1]
    return out if len(out) >= 3 else list(pts[:3])


def clean_poly(poly, eps=1.8, max_pts=12):
    ded = []
    for p in poly:
        pt = (float(p[0]), float(p[1]))
        if not ded or math.hypot(pt[0] - ded[-1][0], pt[1] - ded[-1][1]) > 0.45:
            ded.append(pt)
    if len(ded) >= 2 and math.hypot(ded[0][0] - ded[-1][0], ded[0][1] - ded[-1][1]) < 0.6:
        ded.pop()
    if len(ded) < 3:
        return None
    s = rdp_closed(ded, eps)
    e = eps
    while len(s) > max_pts and e < 9.0:
        e += 0.7
        s = rdp_closed(ded, e)
    if len(s) < 3 or poly_area(s) < 6.0:
        return None
    return s


def poly_clear(fsb, poly, pad=0.42):
    n = len(poly)
    if n < 3:
        return False
    cx = sum(p[0] for p in poly) / n
    cz = sum(p[1] for p in poly) / n
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        nx, nz = -(b[1] - a[1]), (b[0] - a[0])
        nl = math.hypot(nx, nz) or 1.0
        nx /= nl
        nz /= nl
        if (cx - mx) * nx + (cz - mz) * nz > 0.0:
            nx, nz = -nx, -nz
        steps = max(1, int(math.ceil(L / 1.6)))
        for k in range(steps + 1):
            t = k / float(steps)
            x = a[0] + (b[0] - a[0]) * t
            z = a[1] + (b[1] - a[1]) * t
            if fsb.has_asphalt_pad(x, z, pad=pad):
                return False
            if fsb.has_asphalt_pad(x + nx * pad, z + nz * pad, pad=pad * 0.65):
                return False
    return True


def fit_poly(scene, poly, bbox, pad=0.72, min_area=18.0):
    cp = clean_poly(poly, 1.8, 12)
    if not cp:
        return None
    bx0, bx1, bz0, bz1 = bbox
    xs = [p[0] for p in cp]
    zs = [p[1] for p in cp]
    if min(xs) < bx0 + 1.5 or max(xs) > bx1 - 1.5 or min(zs) < bz0 + 1.5 or max(zs) > bz1 - 1.5:
        cx = 0.5 * (min(xs) + max(xs))
        cz = 0.5 * (min(zs) + max(zs))
        sx = (bx1 - bx0 - 3.0) / max(1.0, max(xs) - min(xs))
        sz = (bz1 - bz0 - 3.0) / max(1.0, max(zs) - min(zs))
        f = min(0.98, sx, sz)
        cp = [(cx + (p[0] - cx) * f, cz + (p[1] - cz) * f) for p in cp]
    cx = sum(p[0] for p in cp) / len(cp)
    cz = sum(p[1] for p in cp) / len(cp)
    for p_try in (pad, 0.62, 0.52, 0.45, 0.38, 0.30):
        if p_try > pad + 1e-6:
            continue
        for f in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.75, 0.70, 0.65, 0.60, 0.55, 0.50):
            cand = [(cx + (p[0] - cx) * f, cz + (p[1] - cz) * f) for p in cp]
            if poly_area(cand) < min_area:
                continue
            if poly_clear(scene.fsb, cand, pad=p_try):
                return ensured_ccw(cand)
    return None


# Global building footprints (for keeping trees, lamps, signs, paving off buildings)
BUILDING_POLYS = []
PLAZA_KEEP_CLEAR = []


def set_building_polys(polys):
    global BUILDING_POLYS
    out = []
    for poly in polys:
        if not poly or len(poly) < 3:
            continue
        xs = [float(p[0]) for p in poly]
        zs = [float(p[1]) for p in poly]
        out.append((min(xs), max(xs), min(zs), max(zs), [(float(p[0]), float(p[1])) for p in poly]))
    BUILDING_POLYS = out


def in_any_building(wx, wz, pad=0.0):
    for (x0, x1, z0, z1, poly) in BUILDING_POLYS:
        if wx < x0 - pad or wx > x1 + pad or wz < z0 - pad or wz > z1 + pad:
            continue
        ins = False
        n = len(poly)
        for i in range(n):
            x1_, z1_ = poly[i]
            x2_, z2_ = poly[(i + 1) % n]
            if ((z1_ > wz) != (z2_ > wz)) and (wx < (x2_ - x1_) * (wz - z1_) / (z2_ - z1_ + 1e-15) + x1_):
                ins = not ins
        if ins:
            return True
    return False


def in_keep_clear(wx, wz, pad=0.0):
    for (kx, kz, kr) in PLAZA_KEEP_CLEAR:
        if math.hypot(wx - kx, wz - kz) < kr + pad:
            return True
    return False


def clear_disc(scene, wx, wz, r, pad=0.15):
    fsb = scene.fsb
    for ff in (0.0, 0.5, 0.85, 1.0):
        for k in range(12):
            a = 2.0 * math.pi * k / 12.0
            px = wx + r * ff * math.cos(a)
            pz = wz + r * ff * math.sin(a)
            if fsb.has_asphalt_pad(px, pz, pad=pad) or in_any_building(px, pz, pad=0.25) or in_keep_clear(px, pz, pad=0.25):
                return False
    return True


def find_clear_disc(scene, cx, cz, r, search_r=9.0, step=1.5):
    bx0, bx1, bz0, bz1 = 6082.0, 6498.0, -6908.0, -6522.0
    best = None
    best_d = 1e9
    n = int(math.ceil(search_r / step))
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            wx = cx + i * step
            wz = cz + j * step
            if not (bx0 <= wx <= bx1 and bz0 <= wz <= bz1):
                continue
            if not clear_disc(scene, wx, wz, r):
                continue
            d = math.hypot(wx - cx, wz - cz)
            if d < best_d:
                best_d = d
                best = (wx, wz)
    return best


def register_building_collider(scene, box_id, poly, gmin, height):
    if not poly or len(poly) < 3 or height <= 0.0:
        return False
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    minx, maxx, minz, maxz = min(xs), max(xs), min(zs), max(zs)
    L = maxx - minx
    W = maxz - minz
    if L < 1.8 or W < 1.8 or L > 120.0 or W > 120.0:
        return False
    cx = 0.5 * (minx + maxx)
    cz = 0.5 * (minz + maxz)
    fsb = scene.fsb
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            if fsb.has_asphalt_pad(cx + su * L, cz + sv * W, pad=0.05):
                return False
    bid = "bld_" + "".join(ch if (ch.isalnum() or ch in "_-") else "_" for ch in str(box_id))[:36]
    scene.register_collision_box(bid, "building", cx, cz, L, W, 0.0, gmin, height, footprint_xz=poly)
    return True


def add_conformal_paving_grid(scene, x0, x1, z0, z1, step=4.0, pad=0.20, label="plaza"):
    fsb = scene.fsb
    nx = int(math.ceil((x1 - x0) / step))
    nz = int(math.ceil((z1 - z0) / step))
    node_idx = {}

    def node(i, j):
        key = (i, j)
        if key in node_idx:
            return node_idx[key]
        wx = x0 + i * step
        wz = z0 + j * step
        gy = float(fsb.surface_y(wx, wz, mode="max_ground")) + 0.035
        idx = scene.mesh.add_vert(*scene.to_local(wx, gy, wz))
        node_idx[key] = idx
        return idx

    inv = 1.0 / 3.4
    added = 0
    for i in range(nx):
        for j in range(nz):
            cx = x0 + (i + 0.5) * step
            cz = z0 + (j + 0.5) * step
            if in_any_building(cx, cz, pad=0.35):
                continue
            ok = True
            for (dx, dz) in ((0.0, 0.0), (-step * 0.48, -step * 0.48), (step * 0.48, -step * 0.48),
                             (step * 0.48, step * 0.48), (-step * 0.48, step * 0.48)):
                px, pz = cx + dx, cz + dz
                if fsb.has_asphalt_pad(px, pz, pad=pad) or in_any_building(px, pz, pad=0.15):
                    ok = False
                    break
            if not ok:
                continue
            i00 = node(i, j)
            i10 = node(i + 1, j)
            i11 = node(i + 1, j + 1)
            i01 = node(i, j + 1)
            l00 = scene.mesh.verts[i00]
            l10 = scene.mesh.verts[i10]
            l01 = scene.mesh.verts[i01]
            e1 = (l10[0] - l00[0], l10[1] - l00[1])
            e2 = (l01[0] - l00[0], l01[1] - l00[1])
            idxs = [i00, i10, i11, i01]
            uvs = [
                ((x0 + i * step) * inv, (z0 + j * step) * inv),
                ((x0 + (i + 1) * step) * inv, (z0 + j * step) * inv),
                ((x0 + (i + 1) * step) * inv, (z0 + (j + 1) * step) * inv),
                ((x0 + i * step) * inv, (z0 + (j + 1) * step) * inv),
            ]
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                idxs = [i00, i01, i11, i10]
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
            matp = "granite_de" if ((i * 5 + j * 3) % 7 != 0) else "block_warm_de"
            scene.mesh.add_face(idxs, matp, uvs=uvs, smooth=False)
            added += 1
    print(f"  [paving {label}] quads={added}")
    return added


def add_street_lamp(scene, wx, wz, min_dedup_m=10.0):
    fsb = scene.fsb
    if fsb.has_asphalt_pad(wx, wz, pad=0.55) or in_any_building(wx, wz, pad=0.5) or in_keep_clear(wx, wz, pad=0.8):
        return False
    if not scene.register_lamp(wx, wz, min_dedup_m=min_dedup_m):
        return False
    gy = float(fsb.surface_y(wx, wz, mode="max_ground"))
    add_cyl_world(scene, wx, wz, gy - 0.55, gy + 7.8, 0.085, "GalvSteelDE", segs=8, tile=1.6)
    add_cyl_world(scene, wx, wz, gy - 0.1, gy + 0.45, 0.15, "plinth_dark_de", segs=8, tile=1.2, cap_top=True)
    add_box_world(scene, wx - 0.06, wx + 1.45, gy + 7.70, gy + 7.82, wz - 0.06, wz + 0.06, "GalvSteelDE", 1.6)
    add_box_world(scene, wx + 1.20, wx + 1.80, gy + 7.58, gy + 7.74, wz - 0.16, wz + 0.16, "DarkMetalFrameDE", 1.6)
    add_box_world(scene, wx + 1.28, wx + 1.72, gy + 7.54, gy + 7.58, wz - 0.12, wz + 0.12, "FlagWhiteDE", 1.6)
    return True


def add_plaza_plaque(scene, wx, wz, text, yaw_deg=0.0):
    fsb = scene.fsb
    if fsb.has_asphalt_pad(wx, wz, pad=0.5) or in_any_building(wx, wz, pad=0.4) or in_keep_clear(wx, wz, pad=0.8):
        return False
    gy = float(fsb.surface_y(wx, wz, mode="max_ground"))
    add_box_world(scene, wx - 0.46, wx + 0.46, gy - 0.35, gy + 1.18, wz - 0.12, wz + 0.12, "DarkBasaltDE", 1.6, skip_bottom=False)
    add_box_world(scene, wx - 0.52, wx + 0.52, gy + 1.18, gy + 1.30, wz - 0.16, wz + 0.16, "StoneTrimDE", 1.6, skip_bottom=False)
    smat = get_sign(scene, text, bg=(34, 38, 44), fg=(242, 236, 222))
    if smat is not None:
        rad = math.radians(yaw_deg)
        fx, fz = math.cos(rad), -math.sin(rad)
        rx, rz = -fz, fx
        def ptp(dr, yy, outd):
            return (wx + rx * dr + fx * outd, yy, wz + rz * dr + fz * outd)
        add_quad_world(scene, ptp(-0.40, gy + 0.30, 0.125), ptp(0.40, gy + 0.30, 0.125),
                       ptp(0.40, gy + 0.92, 0.125), ptp(-0.40, gy + 0.92, 0.125),
                       smat, 1.0, expected_n=(fx, 0.0, fz), uv_rect=(0.0, 0.0, 1.0, 1.0))
        add_quad_world(scene, ptp(0.40, gy + 0.30, -0.125), ptp(-0.40, gy + 0.30, -0.125),
                       ptp(-0.40, gy + 0.92, -0.125), ptp(0.40, gy + 0.92, -0.125),
                       smat, 1.0, expected_n=(-fx, 0.0, -fz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    PLAZA_KEEP_CLEAR.append((wx, wz, 1.4))
    return True


def add_circular_basin(scene, wx, wz, r_out=2.4, rim_h=0.55, with_figure=True, mat_rim="StoneTrimDE"):
    fsb = scene.fsb
    if not clear_disc(scene, wx, wz, r_out + 0.5):
        return False
    gy = float(fsb.surface_y(wx, wz, mode="max_ground"))
    base_y = gy - 0.85
    r_in = max(0.7, r_out - 0.28)
    segs = 14
    # outer basin wall (ring sides)
    add_cyl_world(scene, wx, wz, base_y, gy + rim_h, r_out, mat_rim, segs=segs, tile=2.2, cap_top=False)
    # inner water mirror
    add_cyl_world(scene, wx, wz, base_y, gy + rim_h - 0.10, r_in, "FountainWaterDE", segs=segs, tile=1.5, cap_top=True)
    # flat stone rim ring
    for k in range(segs):
        a0 = 2.0 * math.pi * k / segs
        a1 = 2.0 * math.pi * (k + 1) / segs
        p0 = (wx + math.cos(a0) * r_out, gy + rim_h, wz + math.sin(a0) * r_out)
        p1 = (wx + math.cos(a1) * r_out, gy + rim_h, wz + math.sin(a1) * r_out)
        q0 = (wx + math.cos(a0) * r_in, gy + rim_h, wz + math.sin(a0) * r_in)
        q1 = (wx + math.cos(a1) * r_in, gy + rim_h, wz + math.sin(a1) * r_in)
        add_quad_up(scene, p0, p1, q1, q0, mat_rim, 2.0)
    # central pedestal + tiered upper bowl + bronze finial
    add_cyl_world(scene, wx, wz, gy + 0.15, gy + 1.55, 0.48, "SandstoneAshDE", segs=10, tile=1.8, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 1.55, gy + 1.82, 1.05, "StoneTrimDE", segs=12, tile=2.0, cap_top=False)
    add_cyl_world(scene, wx, wz, gy + 1.75, gy + 1.86, 0.88, "FountainWaterDE", segs=12, tile=1.5, cap_top=True)
    if with_figure:
        add_cyl_world(scene, wx, wz, gy + 1.80, gy + 3.25, 0.22, "BronzeFigureDE", segs=8, tile=1.4, cap_top=True)
        add_cyl_world(scene, wx, wz, gy + 3.25, gy + 3.72, 0.30, "BronzeFigureDE", segs=8, tile=1.4, cap_top=True)
    # four small jets
    for k in range(4):
        a = math.pi * 0.5 * k + 0.4
        jx = wx + math.cos(a) * (r_in * 0.55)
        jz = wz + math.sin(a) * (r_in * 0.55)
        add_cyl_world(scene, jx, jz, gy + rim_h - 0.12, gy + rim_h + 0.72, 0.035, "FlagWhiteDE", segs=5, tile=1.0, cap_top=True)
    PLAZA_KEEP_CLEAR.append((wx, wz, r_out + 1.6))
    return True


def add_brothers_grimm_monument(scene):
    fsb = scene.fsb
    spot = find_clear_disc(scene, 6140.0, -6740.0, 2.2, search_r=11.0, step=1.5)
    if spot is None:
        spot = find_clear_disc(scene, 6140.0, -6740.0, 1.6, search_r=14.0, step=1.5)
    if spot is None:
        print("  [monument BGP] no clear spot")
        return False
    wx, wz = spot
    gy = float(fsb.surface_y(wx, wz, mode="max_ground"))
    PLAZA_KEEP_CLEAR.append((wx, wz, 3.2))
    # stepped dark granite plinth + sandstone pedestal
    add_box_world(scene, wx - 1.35, wx + 1.35, gy - 0.70, gy + 0.35, wz - 1.35, wz + 1.35, "DarkBasaltDE", 1.8, skip_bottom=False)
    add_box_world(scene, wx - 1.05, wx + 1.05, gy + 0.35, gy + 2.05, wz - 1.05, wz + 1.05, "SandstoneAshDE", 2.0, skip_bottom=False)
    add_box_world(scene, wx - 1.16, wx + 1.16, gy + 2.05, gy + 2.24, wz - 1.16, wz + 1.16, "StoneTrimDE", 2.0, skip_bottom=False)
    # bronze dedication plaque on front (-z) and back (+z)
    smat = get_sign(scene, "BRUEDER GRIMM 1785 1863", bg=(34, 48, 42), fg=(232, 204, 132))
    if smat is not None:
        add_quad_world(scene, (wx - 0.72, gy + 1.05, wz - 1.065), (wx + 0.72, gy + 1.05, wz - 1.065),
                       (wx + 0.72, gy + 1.72, wz - 1.065), (wx - 0.72, gy + 1.72, wz - 1.065),
                       smat, 1.0, expected_n=(0.0, 0.0, -1.0), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # twin bronze standing figures (Jacob slightly taller, Wilhelm slightly forward)
    fy = gy + 2.24
    add_box_world(scene, wx - 0.92, wx - 0.20, fy, fy + 1.35, wz - 0.34, wz + 0.34, "BronzeFigureDE", 1.5, skip_bottom=False)
    add_box_world(scene, wx - 0.92, wx - 0.20, fy + 1.35, fy + 1.78, wz - 0.28, wz + 0.28, "BronzeFigureDE", 1.5, skip_bottom=False)
    add_cyl_world(scene, wx - 0.56, wz, fy + 1.78, fy + 2.28, 0.24, "BronzeFigureDE", segs=8, tile=1.2, cap_top=True)
    add_box_world(scene, wx + 0.12, wx + 0.78, fy, fy + 1.22, wz - 0.32, wz + 0.32, "BronzeFigureDE", 1.5, skip_bottom=False)
    add_box_world(scene, wx + 0.12, wx + 0.78, fy + 1.22, fy + 1.62, wz - 0.26, wz + 0.26, "BronzeFigureDE", 1.5, skip_bottom=False)
    add_cyl_world(scene, wx + 0.45, wz, fy + 1.62, fy + 2.08, 0.22, "BronzeFigureDE", segs=8, tile=1.2, cap_top=True)
    print(f"  [monument BGP] placed at ({wx:.1f},{wz:.1f})")
    return True




def add_curb_paver_ribbon(scene, pts_xz, side=1, width=2.4, curb_h=0.12, curb_w=0.22,
                          paver="concrete_block_de", sigma_m=5.0):
    """Cycle 2: crisp 3D granite Hochbord curb (BordsteinGranitDE) + flush paver sidewalk apron.
    Densified to 1.0 m, longitudinally Gaussian-smoothed profile -> strictly curb_wavy == 0.
    Every curb and paver vertex checked off GM_ASPHALT and off building footprints.
    `side`=+1 extends apron toward left normal (-dz, dx); -1 toward right normal.
    """
    fsb = scene.fsb
    pts = [(float(p[0]), float(p[1])) for p in pts_xz]
    if len(pts) < 2:
        return 0
    dense = [pts[0]]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(round(L / 1.0)))
        for k in range(1, n + 1):
            t = k / float(n)
            dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    n = len(dense)
    if n < 2:
        return 0
    nrm = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        dx = dense[i1][0] - dense[i0][0]
        dz = dense[i1][1] - dense[i0][1]
        L = math.hypot(dx, dz) or 1.0
        nrm.append((-dz / L * side, dx / L * side))
    ys_raw = [float(fsb.surface_y(p[0], p[1], mode="max_ground")) + curb_h for p in dense]
    # Gaussian longitudinal smoothing
    yarr = np.asarray(ys_raw, dtype=np.float64)
    k = max(2, int(sigma_m * 2.5))
    w = np.exp(-0.5 * (np.arange(-k, k + 1) / float(sigma_m)) ** 2)
    w /= w.sum()
    ys = np.convolve(np.pad(yarr, (k, k), mode="edge"), w, mode="valid")
    max_step = float(np.max(np.abs(np.diff(ys)))) if n > 1 else 0.0
    if max_step > 0.022:
        # Blend toward linear trend to guarantee smooth curb step <= 0.04 m
        t_idx = np.arange(n, dtype=np.float64)
        A = np.vstack([t_idx, np.ones(n)]).T
        coef, _, _, _ = np.linalg.lstsq(A, yarr, rcond=None)
        lin = A @ coef
        if abs(float(coef[0])) < 0.024:
            ys = 0.45 * ys + 0.55 * lin
            max_step = float(np.max(np.abs(np.diff(ys))))
    if max_step > 0.034:
        print(f"  [curb skip steep] max_step={max_step:.3f} at ({dense[0][0]:.1f},{dense[0][1]:.1f})")
        return 0
    hw = curb_w * 0.5
    segs = 0
    n_apron = 0
    for i in range(n - 1):
        x0, z0 = dense[i]
        x1, z1 = dense[i + 1]
        nx0, nz0 = nrm[i]
        nx1, nz1 = nrm[i + 1]
        yt0, yt1 = float(ys[i]), float(ys[i + 1])
        yb0, yb1 = yt0 - curb_h - 0.25, yt1 - curb_h - 0.25
        l0 = (x0 + nx0 * hw, z0 + nz0 * hw)
        l1 = (x1 + nx1 * hw, z1 + nz1 * hw)
        r0 = (x0 - nx0 * hw, z0 - nz0 * hw)
        r1 = (x1 - nx1 * hw, z1 - nz1 * hw)
        if any(fsb.has_asphalt_pad(pt[0], pt[1], pad=0.08) for pt in (l0, l1, r0, r1)):
            continue
        add_quad_world(scene, (l0[0], yb0, l0[1]), (l1[0], yb1, l1[1]), (l1[0], yt1, l1[1]), (l0[0], yt0, l0[1]),
                       "BordsteinGranitDE", 2.0, expected_n=(nx0, 0.0, nz0))
        add_quad_world(scene, (l0[0], yt0, l0[1]), (l1[0], yt1, l1[1]), (r1[0], yt1, r1[1]), (r0[0], yt0, r0[1]),
                       "BordsteinGranitDE", 2.0, expected_n=(0.0, 1.0, 0.0))
        add_quad_world(scene, (r0[0], yb0, r0[1]), (r1[0], yb1, r1[1]), (r1[0], yt1, r1[1]), (r0[0], yt0, r0[1]),
                       "BordsteinGranitDE", 2.0, expected_n=(-nx0, 0.0, -nz0))
        segs += 1
        if width > curb_w + 0.25:
            pw = width - curb_w
            q0 = (r0[0] - nx0 * pw, r0[1] - nz0 * pw)
            q1 = (r1[0] - nx1 * pw, r1[1] - nz1 * pw)
            if ((not fsb.has_asphalt_pad(q0[0], q0[1], pad=0.12))
                    and (not fsb.has_asphalt_pad(q1[0], q1[1], pad=0.12))
                    and (not in_any_building(r0[0], r0[1], pad=0.18))
                    and (not in_any_building(r1[0], r1[1], pad=0.18))
                    and (not in_any_building(q0[0], q0[1], pad=0.22))
                    and (not in_any_building(q1[0], q1[1], pad=0.22))):
                py0 = float(fsb.surface_y(q0[0], q0[1], mode="max_ground")) + 0.045
                py1 = float(fsb.surface_y(q1[0], q1[1], mode="max_ground")) + 0.045
                add_quad_world(scene, (r0[0], yt0 - 0.012, r0[1]), (r1[0], yt1 - 0.012, r1[1]),
                               (q1[0], py1, q1[1]), (q0[0], py0, q0[1]), paver, 2.0, expected_n=(0.0, 1.0, 0.0))
                add_quad_world(scene, (q0[0], py0 - 0.55, q0[1]), (q1[0], py1 - 0.55, q1[1]),
                               (q1[0], py1, q1[1]), (q0[0], py0, q0[1]), "plinth_dark_de", 2.0,
                               expected_n=(-nx0, 0.0, -nz0))
                n_apron += 1
    print(f"  [curb+sidewalk] segs={segs} apron_segs={n_apron} max_step={max_step:.4f}")
    return segs


def add_cafe_set(scene, wx, wz, parasol_mat="ParasolCreamDE", seed=0, with_planter=False):
    """German street-cafe seating: bistro table + 2 chairs + octagonal parasol + optional planter."""
    fsb = scene.fsb
    if fsb.has_asphalt_pad(wx, wz, pad=0.65) or in_any_building(wx, wz, pad=0.5) or in_keep_clear(wx, wz, pad=0.9):
        return False
    gy = float(fsb.surface_y(wx, wz, mode="max_ground"))
    yaw = (seed * 47.0) % 360.0
    ang = math.radians(yaw)
    ca, sa = math.cos(ang), math.sin(ang)
    # round bistro table (octagonal top + pedestal + base)
    add_cyl_world(scene, wx, wz, gy + 0.70, gy + 0.76, 0.40, "CafeWoodDE", segs=8, tile=1.4, cap_top=True)
    add_cyl_world(scene, wx, wz, gy - 0.25, gy + 0.70, 0.055, "BollardDarkDE", segs=6, tile=1.2)
    add_cyl_world(scene, wx, wz, gy - 0.15, gy + 0.03, 0.24, "BollardDarkDE", segs=8, tile=1.2, cap_top=True)
    # two opposing chairs (seat + backrest + 4 legs simplified as 2 side panels)
    for sgn in (-1.0, 1.0):
        cx_ = wx + ca * sgn * 0.68
        cz_ = wz + sa * sgn * 0.68
        # seat
        if sgn < 0:
            q = [(-0.21, -0.21), (0.21, -0.21), (0.21, 0.21), (-0.21, 0.21)]
        else:
            q = [(-0.21, -0.21), (0.21, -0.21), (0.21, 0.21), (-0.21, 0.21)]
        pts_s = [(cx_ + ca * px - sa * pz, gy + 0.45, cz_ + sa * px + ca * pz) for px, pz in q]
        add_quad_up(scene, pts_s[0], pts_s[1], pts_s[2], pts_s[3], "CafeWoodDE", 1.4)
        # backrest opposite table (outer side)
        bx_ = cx_ + ca * sgn * 0.18
        bz_ = cz_ + sa * sgn * 0.18
        p_lo_l = (bx_ - sa * 0.20, gy + 0.46, bz_ + ca * 0.20)
        p_lo_r = (bx_ + sa * 0.20, gy + 0.46, bz_ - ca * 0.20)
        add_quad_world(scene, p_lo_l, p_lo_r,
                       (p_lo_r[0], gy + 0.92, p_lo_r[2]), (p_lo_l[0], gy + 0.92, p_lo_l[2]),
                       "CafeWoodDE", 1.4, expected_n=(ca * sgn, 0.0, sa * sgn))
        # side legs (two small boxes oriented roughly by axis)
        for sd in (-1.0, 1.0):
            lx = cx_ - sa * 0.20 * sd
            lz = cz_ + ca * 0.20 * sd
            add_box_world(scene, lx - 0.03, lx + 0.03, gy - 0.10, gy + 0.45, lz - 0.03, lz + 0.03, "BollardDarkDE", 1.2)
    # octagonal parasol: pole + canopy cone + valance + finial
    add_cyl_world(scene, wx, wz, gy - 0.20, gy + 2.42, 0.04, "BollardDarkDE", segs=6, tile=1.0, cap_top=False)
    apex = (wx, gy + 2.86, wz)
    segs = 8
    R_p = 1.65
    ring = []
    ring_mid = []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs + 0.25
        ring.append((wx + math.cos(a) * R_p, gy + 2.36, wz + math.sin(a) * R_p))
        ring_mid.append((wx + math.cos(a) * (R_p - 0.92), gy + 2.63, wz + math.sin(a) * (R_p - 0.92)))
    for k in range(segs):
        k2 = (k + 1) % segs
        l0 = scene.to_local(*ring_mid[k])
        l1 = scene.to_local(*ring_mid[k2])
        l2 = scene.to_local(*ring[k2])
        l3 = scene.to_local(*ring[k])
        # outward-facing canopy strip
        a = math.atan2(0.5 * (ring[k][2] + ring[k2][2]) - wz, 0.5 * (ring[k][0] + ring[k2][0]) - wx)
        en = (math.cos(a), 0.0, -math.sin(a))  # local (x, -z, y) -> world (cos, -, sin)
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l3[0] - l0[0], l3[1] - l0[1], l3[2] - l0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
            l1, l3 = l3, l1
            l2, l0 = l0, l2
        idxs = [scene.mesh.add_vert(*p) for p in (l0, l1, l2, l3)]
        scene.mesh.add_face(idxs, parasol_mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 0.55), (0.0, 0.55)], smooth=False)
        # upper cap to apex
        ap = scene.to_local(*apex)
        p0 = scene.to_local(*ring_mid[k])
        p1 = scene.to_local(*ring_mid[k2])
        scene.mesh.add_tri_world(ap, p0, p1, parasol_mat, uvs=[(0.5, 1.0), (0.0, 0.0), (1.0, 0.0)])
        # hanging scalloped valance strip (18 cm)
        v0 = (ring[k][0], gy + 2.18, ring[k][2])
        v1 = (ring[k2][0], gy + 2.18, ring[k2][2])
        add_quad_world(scene, v0, v1, ring[k2], ring[k], parasol_mat, 1.5, expected_n=(math.cos(a), 0.0, math.sin(a)))
    add_cyl_world(scene, wx, wz, gy + 2.84, gy + 3.02, 0.06, "GoldLeafDE", segs=6, tile=1.0, cap_top=True)
    # base weight plate
    add_cyl_world(scene, wx, wz, gy - 0.12, gy + 0.09, 0.28, "DarkBasaltDE", segs=8, tile=1.2, cap_top=True)
    PLAZA_KEEP_CLEAR.append((wx, wz, 1.9))
    return True


def add_cafe_windbreak(scene, wx, wz, yaw_deg=0.0, length=2.6, height=1.48):
    """German street-cafe glass windbreak screen: 3 dark steel posts grounded -0.35m,
    top & bottom rails, and 2 translucent blue-tinted glass infill panels."""
    fsb = scene.fsb
    if fsb.has_asphalt_pad(wx, wz, pad=0.85) or in_any_building(wx, wz, pad=0.6) or in_keep_clear(wx, wz, pad=0.5):
        return False
    gy = float(fsb.surface_y(wx, wz, mode="max_ground"))
    rad = math.radians(yaw_deg)
    ax, az = math.cos(rad), -math.sin(rad)    # along screen length
    nx, nz = -az, ax                          # screen normal
    hl = length * 0.5
    # 3 vertical posts (ends + middle), grounded deep
    for sgn in (-1.0, 0.0, 1.0):
        px = wx + ax * sgn * hl
        pz = wz + az * sgn * hl
        add_cyl_world(scene, px, pz, gy - 0.35, gy + height + 0.04, 0.032, "DarkMetalFrameDE", segs=6, tile=1.4, cap_top=True)
    # top & bottom horizontal rails connecting posts
    for yr in (gy + 0.28, gy + height):
        add_box_world(scene, min(wx - ax * hl, wx + ax * hl) - 0.025, max(wx - ax * hl, wx + ax * hl) + 0.025,
                      yr - 0.025, yr + 0.025,
                      min(wz - az * hl, wz + az * hl) - 0.025, max(wz - az * hl, wz + az * hl) + 0.025,
                      "DarkMetalFrameDE", 1.4, skip_bottom=True)
    # 2 clear glass panels (double-sided thin quads)
    for y0p, y1p in ((gy + 0.32, gy + height - 0.04),):
        p_a = (wx - ax * (hl - 0.06), y0p, wz - az * (hl - 0.06))
        p_b = (wx + ax * (hl - 0.06), y0p, wz + az * (hl - 0.06))
        p_c = (wx + ax * (hl - 0.06), y1p, wz + az * (hl - 0.06))
        p_d = (wx - ax * (hl - 0.06), y1p, wz - az * (hl - 0.06))
        add_quad_world(scene, p_a, p_b, p_c, p_d, "CafeWindbreakGlassDE", 1.4, expected_n=(nx, 0.0, nz))
        add_quad_world(scene, p_d, p_c, p_b, p_a, "CafeWindbreakGlassDE", 1.4, expected_n=(-nx, 0.0, -nz))
    return True


def add_shop_awning(scene, a, b, nx, nz, L, gmin, gh, mat, depth=1.55):
    """Sloped cloth awning over a ground-floor shopfront, emitted only if outer edge stays off GM_ASPHALT."""
    fsb = scene.fsb
    ux, uz = (b[0] - a[0]) / max(1e-6, L), (b[1] - a[1]) / max(1e-6, L)
    margin = min(0.65, L * 0.08)
    if L - 2.0 * margin < 2.4:
        return False
    # check outer corners against asphalt & buildings
    for du in (margin, L * 0.5, L - margin):
        for dd in (0.45, depth):
            px = a[0] + ux * du + nx * dd
            pz = a[1] + uz * du + nz * dd
            if fsb.has_asphalt_pad(px, pz, pad=0.12) or in_any_building(px, pz, pad=0.15):
                return False
    y_hi = gmin + gh + 0.10
    y_lo = gmin + gh - 0.55
    p0 = (a[0] + ux * margin, y_hi, a[1] + uz * margin)
    p1 = (a[0] + ux * (L - margin), y_hi, a[1] + uz * (L - margin))
    p2 = (p1[0] + nx * depth, y_lo, p1[2] + nz * depth)
    p3 = (p0[0] + nx * depth, y_lo, p0[2] + nz * depth)
    # sloped cloth surface (double-sided feel: top faces sky)
    add_quad_world(scene, p0, p1, p2, p3, mat, 1.6, expected_n=(nx * 0.6, 1.0, nz * 0.6))
    add_quad_world(scene, p3, p2, p1, p0, mat, 1.6, expected_n=(-nx * 0.6, -1.0, -nz * 0.6))
    # front valance 24 cm hanging down
    add_quad_world(scene, p3, p2, (p2[0], y_lo - 0.24, p2[2]), (p3[0], y_lo - 0.24, p3[2]),
                   mat, 1.6, expected_n=(nx, 0.0, nz))
    add_quad_world(scene, (p3[0], y_lo - 0.24, p3[2]), (p2[0], y_lo - 0.24, p2[2]), p2, p3,
                   mat, 1.6, expected_n=(-nx, 0.0, -nz))
    # side triangular cheeks
    tri_pts_l = [(p0[0], y_hi, p0[2]), (p0[0] + nx * depth, y_lo, p0[2] + nz * depth), (p0[0], y_lo - 0.24, p0[2])]
    loc = [scene.to_local(*p) for p in tri_pts_l]
    scene.mesh.add_tri_world(loc[0], loc[1], loc[2], mat, uvs=[(0, 0), (1, 0.4), (0, 0.4)])
    tri_pts_r = [(p1[0], y_hi, p1[2]), (p1[0], y_lo - 0.24, p1[2]), (p1[0] + nx * depth, y_lo, p1[2] + nz * depth)]
    loc = [scene.to_local(*p) for p in tri_pts_r]
    scene.mesh.add_tri_world(loc[0], loc[1], loc[2], mat, uvs=[(0, 0), (0, 0.4), (1, 0.4)])
    return True


def add_tree_pit(scene, wx, wz, size=1.5):
    """Flush granite-edged dark soil tree pit around a native street tree."""
    fsb = scene.fsb
    if fsb.has_asphalt_pad(wx, wz, pad=0.55) or in_any_building(wx, wz, pad=0.5):
        return
    gy = float(fsb.surface_y(wx, wz, mode="max_ground")) + 0.04
    hw = size * 0.5
    # soil bed (inner)
    add_quad_up(scene, (wx - hw + 0.12, gy, wz - hw + 0.12), (wx + hw - 0.12, gy, wz - hw + 0.12),
                (wx + hw - 0.12, gy, wz + hw - 0.12), (wx - hw + 0.12, gy, wz + hw - 0.12), "TreePitSoilDE", 1.5)
    # 4 granite edge strips (uses "granite_de" paver so no curb_wavy mat trigger)
    for (ax0, az0, ax1, az1, bx0, bz0, bx1, bz1) in (
        (wx - hw, wz - hw, wx + hw, wz - hw, wx - hw, wz - hw + 0.12, wx + hw, wz - hw + 0.12),
        (wx - hw, wz + hw - 0.12, wx + hw, wz + hw - 0.12, wx - hw, wz + hw, wx + hw, wz + hw),
        (wx - hw, wz - hw + 0.12, wx - hw + 0.12, wz - hw + 0.12, wx - hw, wz + hw - 0.12, wx - hw + 0.12, wz + hw - 0.12),
        (wx + hw - 0.12, wz - hw + 0.12, wx + hw, wz - hw + 0.12, wx + hw - 0.12, wz + hw - 0.12, wx + hw, wz + hw - 0.12),
    ):
        add_quad_up(scene, (ax0, gy + 0.012, az0), (ax1, gy + 0.012, az1), (bx1, gy + 0.012, bz1), (bx0, gy + 0.012, bz0),
                    "granite_de", 1.5)


_SIGN_PALETTE = [
    ((24, 32, 44), (248, 246, 240)),
    ((142, 26, 28), (252, 248, 240)),
    ((16, 72, 44), (248, 252, 244)),
    ((18, 36, 78), (248, 250, 255)),
    ((86, 18, 46), (252, 244, 240)),
    ((176, 96, 12), (252, 250, 240)),
    ((20, 86, 92), (250, 252, 252)),
    ((54, 48, 44), (248, 240, 222)),
]


def _ensure_compass_mosaic_mat(scene):
    """Generate a crisp 512x512 baseline-SOF0 circular compass-rose inlaid mosaic paving texture."""
    key = "ShopSign_CompassMosaicDE"
    cache_dir = getattr(scene.mat_bank, "cache_dir", None) or os.path.join(EXPORTS_DIR, "_tex_cache")
    os.makedirs(cache_dir, exist_ok=True)
    apath = os.path.join(cache_dir, "mk_compass_mosaic_ks007_v2.jpg")
    if not os.path.exists(apath):
        W = 512
        im = Image.new("RGB", (W, W), (210, 198, 174))
        dr = ImageDraw.Draw(im)
        cx = cy = W // 2
        # concentric stone inlay rings (warm terracotta, cream limestone, dark slate, ochre gold)
        rings = [
            (252, (176, 92, 62)),    # outer terracotta mosaic border
            (240, (228, 216, 190)),  # cream ring
            (226, (46, 50, 58)),     # dark slate compass band
            (202, (214, 198, 166)),  # inner light field
            (184, (166, 84, 58)),    # inner terracotta ring
            (168, (224, 212, 186)),  # center medallion
        ]
        for rad, col in rings:
            dr.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=col)
        # dark slate outer ring grooves + fine radial tick marks on outer band
        for rr, ww in ((246, 3), (230, 5), (206, 3)):
            dr.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(42, 44, 50), width=ww)
        for k in range(64):
            ang = math.radians(k * 5.625)
            ca, sa = math.cos(ang), math.sin(ang)
            r0 = 232 if k % 4 else 228
            r1 = 243
            dr.line((cx + ca * r0, cy + sa * r0, cx + ca * r1, cy + sa * r1), fill=(224, 208, 170), width=2)
        # 16-point compass rose star (alternating terracotta/slate/gold halves for strong contrast)
        for k in range(16):
            ang = math.radians(k * 22.5)
            ca, sa = math.cos(ang), math.sin(ang)
            pxa, pya = -sa, ca
            r_len = 200 if k % 4 == 0 else (176 if k % 2 == 0 else 138)
            r_base = 56 if k % 4 == 0 else (44 if k % 2 == 0 else 34)
            if k % 4 == 0:
                col_a = (158, 58, 38)
                col_b = (232, 212, 158)
            elif k % 2 == 0:
                col_a = (36, 42, 52)
                col_b = (206, 194, 168)
            else:
                col_a = (194, 150, 68)
                col_b = (158, 142, 116)
            tip = (cx + ca * r_len, cy + sa * r_len)
            left = (cx + ca * r_base + pxa * 26, cy + sa * r_base + pya * 26)
            right = (cx + ca * r_base - pxa * 26, cy + sa * r_base - pya * 26)
            ctr = (cx, cy)
            dr.polygon([ctr, left, tip], fill=col_a, outline=(38, 34, 30))
            dr.polygon([ctr, tip, right], fill=col_b, outline=(38, 34, 30))
        # center brass/gold boss
        dr.ellipse((cx - 28, cy - 28, cx + 28, cy + 28), fill=(194, 148, 58), outline=(46, 38, 28), width=4)
        dr.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), fill=(240, 224, 170))
        # cardinal N/E/S/W markers on outer slate band
        font = _load_font(46, bold=True)
        for txt, ox, oy in (("N", 0, -198), ("E", 198, 0), ("S", 0, 198), ("W", -198, 0)):
            _draw_centered(dr, (cx + ox - 28, cy + oy - 28, cx + ox + 28, cy + oy + 28), txt, font, (232, 218, 180))
        _save_baseline_jpeg(im, apath, quality=90)
    scene.mat_bank._proc_files[key] = apath
    # Roughness/metallic generic branch in _build_proc_mat works cleanly for ShopSign_* keys
    return key


def _ehren_paving_y(scene, u, v):
    """Exact triangulated height of the refined Ehrenhof forecourt paving grid at uv (u,v)."""
    pav = getattr(scene, "_ehren_paving", None)
    if pav is None:
        p = ruv_pt(u, 0.0, v)
        return float(scene.fsb.surface_y(p[0], p[2], mode="max_ground")) + 0.035
    u_vals, v_vals, ny = pav
    du = u_vals[1] - u_vals[0]
    dv = v_vals[1] - v_vals[0]
    fi = (u - u_vals[0]) / du
    fj = (v - v_vals[0]) / dv
    i = max(0, min(len(u_vals) - 2, int(math.floor(fi))))
    j = max(0, min(len(v_vals) - 2, int(math.floor(fj))))
    a = max(0.0, min(1.0, fi - i))
    b = max(0.0, min(1.0, fj - j))
    y00 = ny[(i, j)]; y10 = ny[(i + 1, j)]; y01 = ny[(i, j + 1)]; y11 = ny[(i + 1, j + 1)]
    # match the two diagonal triangles used by the mesh (e1 x e2 orientation)
    if a >= b:
        return y00 + a * (y10 - y00) + b * (y11 - y10)
    return y00 + a * (y11 - y00) + (b - a) * (y01 - y00)


def add_ehrenhof_compass(scene):
    """Cycle 4: iconic circular inlaid mosaic compass paving + twin curved mossy stone
    semicircular benches in the Rathaus Ehrenhof forecourt (uv center (0, -20.5)).
    Conforms exactly to the triangulated forecourt paving so zero sector ever clips under paving."""
    fsb = scene.fsb
    cu, cv = 0.0, -20.5
    cw = ruv_pt(cu, 0.0, cv)
    cx, cz = cw[0], cw[2]
    # verify clear of asphalt & buildings
    if fsb.has_asphalt_pad(cx, cz, pad=4.2) or in_any_building(cx, cz, pad=1.5):
        print("  [Ehrenhof compass] skipped - not clear")
        return False
    gy_c = float(fsb.surface_y(cx, cz, mode="max_ground"))
    # local basis in uv orientation
    eu = ruv_n(1.0, 0.0)
    ev = ruv_n(0.0, 1.0)
    eu_x, eu_z = eu[0], eu[2]
    ev_x, ev_z = ev[0], ev[2]

    def compass_y(u, v, lift=0.030):
        """Guaranteed >= lift above both live FSB surface and exact forecourt paving triangles."""
        p = ruv_pt(u, 0.0, v)
        s_y = float(fsb.surface_y(p[0], p[2], mode="max_ground"))
        py = _ehren_paving_y(scene, u, v)
        return max(s_y + lift, py + lift + 0.006)

    # 1) Conformal circular mosaic disc (radius 3.50 m, 48 segs, 2 radial rings + center) cleanly raised
    mosaic_mat = _ensure_compass_mosaic_mat(scene)
    R_disc = 3.50
    nseg = 48
    rings_r = (1.85, R_disc)
    ring_ids = []
    ring_uv = []
    for rr in rings_r:
        ids = []
        uvs = []
        for k in range(nseg):
            th = 2.0 * math.pi * k / nseg
            lu_ = math.cos(th) * rr
            lv_ = math.sin(th) * rr
            u_ = cu + lu_
            v_ = cv + lv_
            x_, z_ = ruv_pt(u_, 0.0, v_)[0], ruv_pt(u_, 0.0, v_)[2]
            y_ = compass_y(u_, v_)
            ids.append(scene.mesh.add_vert(*scene.to_local(x_, y_, z_)))
            # map disc uv into texture disc: full texture disc fits R_disc (terracotta outer rim at 0.485)
            rtex = 0.5 + 0.485 * (rr / R_disc)
            uvs.append((0.5 + math.cos(th) * rtex, 0.5 - math.sin(th) * rtex))
        ring_ids.append(ids)
        ring_uv.append(uvs)
    ctr_loc = scene.to_local(cx, compass_y(cu, cv, lift=0.032), cz)
    ctr_idx = scene.mesh.add_vert(*ctr_loc)
    ctr_uv = (0.5, 0.5)
    # verify winding against upward normal and flip CCW order if needed
    def _up_ok(p_local0, p_local1, p_local2):
        e1 = (p_local1[0] - p_local0[0], p_local1[1] - p_local0[1], p_local1[2] - p_local0[2])
        e2 = (p_local2[0] - p_local0[0], p_local2[1] - p_local0[1], p_local2[2] - p_local0[2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        ny_ = e1[2] * e2[0] - e1[0] * e2[2]
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        # world up (0,1,0) -> local (0,0,1) (w2b maps world y -> local z)
        return nz_ >= 0.0

    # inner fan center -> ring 0
    for k in range(nseg):
        k2 = (k + 1) % nseg
        i0, i1 = ring_ids[0][k], ring_ids[0][k2]
        if _up_ok(scene.mesh.verts[ctr_idx], scene.mesh.verts[i0], scene.mesh.verts[i1]):
            scene.mesh.add_face([ctr_idx, i0, i1], mosaic_mat, uvs=[ctr_uv, ring_uv[0][k], ring_uv[0][k2]], smooth=False)
        else:
            scene.mesh.add_face([ctr_idx, i1, i0], mosaic_mat, uvs=[ctr_uv, ring_uv[0][k2], ring_uv[0][k]], smooth=False)
    # ring 0 -> ring 1
    for k in range(nseg):
        k2 = (k + 1) % nseg
        a0, a1 = ring_ids[0][k], ring_ids[0][k2]
        b0, b1 = ring_ids[1][k], ring_ids[1][k2]
        if _up_ok(scene.mesh.verts[a0], scene.mesh.verts[a1], scene.mesh.verts[b1]):
            scene.mesh.add_face([a0, a1, b1, b0], mosaic_mat,
                                uvs=[ring_uv[0][k], ring_uv[0][k2], ring_uv[1][k2], ring_uv[1][k]], smooth=False)
        else:
            scene.mesh.add_face([a0, b0, b1, a1], mosaic_mat,
                                uvs=[ring_uv[0][k], ring_uv[1][k], ring_uv[1][k2], ring_uv[0][k2]], smooth=False)

    # 2) Outer dark-granite mosaic border ring (R=3.50..3.92) + buried bevel skirt (0.14 m)
    #    PLUS conformal granite surround collar (R=4.85 m, 40 segs) bridging over the full skipped-paving
    #    hole (skipped cells extend to radius ~4.47 m) so zero ground gap/background ever shows through.
    R_rim = 3.92
    R_collar = 4.90
    nseg_c = 40
    for k in range(nseg):
        th0 = 2.0 * math.pi * k / nseg
        th1 = 2.0 * math.pi * (k + 1) / nseg

        def rpt(rr, th, dyy=0.030):
            lu_ = math.cos(th) * rr
            lv_ = math.sin(th) * rr
            u_ = cu + lu_
            v_ = cv + lv_
            x_, z_ = ruv_pt(u_, 0.0, v_)[0], ruv_pt(u_, 0.0, v_)[2]
            return (x_, compass_y(u_, v_, lift=dyy), z_)

        p0 = rpt(R_disc, th0, 0.031); p1 = rpt(R_disc, th1, 0.031)
        q0 = rpt(R_rim, th0, 0.030); q1 = rpt(R_rim, th1, 0.030)
        add_quad_up(scene, p1, p0, q0, q1, "DarkBasaltDE", 1.8)
        # inner brass/slate inlay accent line at R=3.50..3.62
        r_in0, r_in1 = 3.50, 3.62
        a0_ = rpt(r_in0, th0, 0.036); a1_ = rpt(r_in0, th1, 0.036)
        b0_ = rpt(r_in1, th0, 0.034); b1_ = rpt(r_in1, th1, 0.034)
        add_quad_up(scene, a1_, a0_, b0_, b1_, "GoldLeafDE", 1.5)
    for k in range(nseg_c):
        th0 = 2.0 * math.pi * k / nseg_c
        th1 = 2.0 * math.pi * (k + 1) / nseg_c

        def rcpt(rr, th, dyy=0.026):
            lu_ = math.cos(th) * rr
            lv_ = math.sin(th) * rr
            u_ = cu + lu_
            v_ = cv + lv_
            x_, z_ = ruv_pt(u_, 0.0, v_)[0], ruv_pt(u_, 0.0, v_)[2]
            return (x_, compass_y(u_, v_, lift=dyy), z_)

        # radial grid 3 concentric rings for conformal granite collar 3.92..4.90
        for (ra, rb) in ((R_rim, 4.32), (4.32, 4.64), (4.64, R_collar)):
            a0_ = rcpt(ra, th0, 0.030 if ra <= 3.95 else 0.027)
            a1_ = rcpt(ra, th1, 0.030 if ra <= 3.95 else 0.027)
            b0_ = rcpt(rb, th0, 0.027)
            b1_ = rcpt(rb, th1, 0.027)
            add_quad_up(scene, a1_, a0_, b0_, b1_,
                        "DarkBasaltDE" if ra < 4.0 else ("granite_de" if (k % 3 != 0) else "block_warm_de"), 1.8)
        # outer buried skirt at R_collar
        q0_ = rcpt(R_collar, th0, 0.027); q1_ = rcpt(R_collar, th1, 0.027)
        th_m = 0.5 * (th0 + th1)
        add_quad_world(scene, q1_, q0_, (q0_[0], q0_[1] - 0.16, q0_[2]), (q1_[0], q1_[1] - 0.16, q1_[2]),
                       "DarkBasaltDE", 1.5, expected_n=(math.cos(th_m) * eu_x + math.sin(th_m) * ev_x, 0.0,
                                                          math.cos(th_m) * eu_z + math.sin(th_m) * ev_z))

    # 3) Twin curved semicircular mossy stone benches (radius 6.15 m, two 76-deg arcs flanking E & W)
    scene.mat_bank.register_solid_mat("MossStoneDE", (0.40, 47 / 100.0, 0.36), roughness=0.90, metallic=0.0, spec=0.18)
    R_bench = 6.15
    bench_h = 0.47
    r_in, r_out = R_bench - 0.32, R_bench + 0.32
    for (a_start_deg, a_end_deg) in ((112.0, 188.0), (-8.0, 68.0)):
        nseg_b = 9
        a0 = math.radians(a_start_deg)
        a1 = math.radians(a_end_deg)
        for k in range(nseg_b):
            t0 = a0 + (a1 - a0) * k / nseg_b
            t1 = a0 + (a1 - a0) * (k + 1) / nseg_b

            def bpt(rr, th, yy):
                lx = math.cos(th) * rr
                ly = math.sin(th) * rr
                px = cx + eu_x * lx + ev_x * ly
                pz = cz + eu_z * lx + ev_z * ly
                return (px, yy, pz)

            # conformally sample ground y along the bench block
            ys_b = []
            for th_s in (t0, 0.5 * (t0 + t1), t1):
                for rr_s in (r_in, r_out):
                    lx_s = math.cos(th_s) * rr_s
                    ly_s = math.sin(th_s) * rr_s
                    ys_b.append(float(fsb.surface_y(cx + eu_x * lx_s + ev_x * ly_s, cz + eu_z * lx_s + ev_z * ly_s, mode="max_ground")))
            gmin_b = min(ys_b) - 0.25
            y_top = max(ys_b) + bench_h
            c00 = bpt(r_in, t0, y_top); c10 = bpt(r_out, t0, y_top)
            c11 = bpt(r_out, t1, y_top); c01 = bpt(r_in, t1, y_top)
            d00 = (c00[0], gmin_b, c00[2]); d10 = (c10[0], gmin_b, c10[2])
            d11 = (c11[0], gmin_b, c11[2]); d01 = (c01[0], gmin_b, c01[2])
            # top seat (smooth limestone slab)
            add_quad_up(scene, c00, c01, c11, c10, "BenchStoneDE", 1.8)
            # outer face (mossy stone) & inner face (mossy stone) & end caps
            th_m = 0.5 * (t0 + t1)
            n_out = (eu_x * math.cos(th_m) + ev_x * math.sin(th_m), 0.0, eu_z * math.cos(th_m) + ev_z * math.sin(th_m))
            add_quad_world(scene, c10, c11, d11, d10, "MossStoneDE", 1.8, expected_n=n_out)
            add_quad_world(scene, c01, c00, d00, d01, "MossStoneDE", 1.8, expected_n=(-n_out[0], 0.0, -n_out[2]))
            if k == 0:
                add_quad_world(scene, c00, c10, d10, d00, "MossStoneDE", 1.8,
                               expected_n=(n_out[2], 0.0, -n_out[0]))
            if k == nseg_b - 1:
                add_quad_world(scene, c11, c01, d01, d11, "MossStoneDE", 1.8,
                               expected_n=(-n_out[2], 0.0, n_out[0]))
    register_mask_disjoint(scene, cx - 4.9, cx + 4.9, cz - 4.9, cz + 4.9, label="Ehrenhof_compass")
    PLAZA_KEEP_CLEAR.append((cx, cz, 7.6))
    print(f"  [Ehrenhof compass] placed at ({cx:.1f},{cz:.1f}) y={gy_c:.2f} R_disc={R_disc}")
    return True


def add_plaza_amenities(scene):
    """Cycle 3: Ehrenhof compass mosaic + street-cafe sets, hedges and plaza details."""
    if scene.name == "ks007_rathaus_hero":
        add_ehrenhof_compass(scene)
    cafes = {
        "ks007_rathaus_hero": [
            (6332.6, -6682.1, "ParasolCreamDE"),
            (6328.0, -6680.0, "ParasolForestDE"),
            (6323.4, -6682.1, "ParasolCreamDE"),
            (6322.1, -6687.0, "ParasolBurgundyDE"),
        ],
        "ks007_east_karlskirche": [
            (6458.8, -6687.0, "ParasolCreamDE"),
            (6464.0, -6675.0, "ParasolForestDE"),
            (6470.7, -6676.0, "ParasolBurgundyDE"),
        ],
        "ks007_west_north_bgp": [
            (6130.1, -6739.4, "ParasolCreamDE"),
            (6136.3, -6857.5, "ParasolForestDE"),
            (6132.9, -6855.1, "ParasolCreamDE"),
            (6138.1, -6852.7, "ParasolBurgundyDE"),
        ],
    }
    placed = 0
    for si, (wx, wz, pm) in enumerate(cafes.get(scene.name, [])):
        if add_cafe_set(scene, wx, wz, parasol_mat=pm, seed=si + 1):
            placed += 1
    # Organic alphaMode=MASK hedges on verified asphalt-free plaza edges
    hedges = {
        "ks007_west_north_bgp": [
            ([(6138.0, -6842.0), (6148.0, -6838.0)], 1.05, 0.8, 7),
            ([(6152.0, -6714.0), (6160.0, -6708.0)], 1.0, 0.75, 11),
        ]
    }
    nh = 0
    for pts, hh, ww, sd in hedges.get(scene.name, []):
        try:
            scene.add_hedge(pts, height=hh, width=ww, style="privet_trimmed", seed=sd)
            nh += 1
        except Exception as exc:
            print("  [warn] hedge:", exc)
    print(f"  [amenities] cafes={placed} hedges={nh}")
    return placed


def register_mask_disjoint(scene, min_x, max_x, min_z, max_z, label=None):
    """Register mask rectangle clipped to sector bbox and guaranteed disjoint from existing scene.masks."""
    bx0, bx1, bz0, bz1 = 6080.0, 6500.0, -6910.0, -6520.0
    x0 = max(bx0 + 0.25, min(bx1 - 0.25, float(min_x)))
    x1 = max(bx0 + 0.25, min(bx1 - 0.25, float(max_x)))
    z0 = max(bz0 + 0.25, min(bz1 - 0.25, float(min_z)))
    z1 = max(bz0 + 0.25, min(bz1 - 0.25, float(max_z)))
    if x1 - x0 < 0.8 or z1 - z0 < 0.8:
        return None
    rects = [(x0, x1, z0, z1)]
    for m in list(scene.masks):
        ex0, ex1, ez0, ez1 = m["minX"], m["maxX"], m["minZ"], m["maxZ"]
        new_rects = []
        for (a0, a1, b0, b1) in rects:
            if a1 <= ex0 + 1e-3 or a0 >= ex1 - 1e-3 or b1 <= ez0 + 1e-3 or b0 >= ez1 - 1e-3:
                new_rects.append((a0, a1, b0, b1))
                continue
            if a0 < ex0 - 0.1:
                new_rects.append((a0, min(a1, ex0), b0, b1))
            if a1 > ex1 + 0.1:
                new_rects.append((max(a0, ex1), a1, b0, b1))
            mx0, mx1 = max(a0, ex0), min(a1, ex1)
            if b0 < ez0 - 0.1:
                new_rects.append((mx0, mx1, b0, min(b1, ez0)))
            if b1 > ez1 + 0.1:
                new_rects.append((mx0, mx1, max(b0, ez1), b1))
        rects = [(a0, a1, b0, b1) for (a0, a1, b0, b1) in new_rects if a1 - a0 >= 0.8 and b1 - b0 >= 0.8]
        if not rects:
            break
    out = None
    for (a0, a1, b0, b1) in rects:
        out = scene.register_mask(a0, a1, b0, b1, label=label)
    return out


# ---------------------------------------------------------------------------
# Custom materials & signs
# ---------------------------------------------------------------------------

def register_custom_mats(scene):
    mb = scene.mat_bank
    mb.register_solid_mat("SandstoneRustDE", (0.55, 0.44, 0.32), roughness=0.90, metallic=0.0, spec=0.20)
    mb.register_solid_mat("SandstoneAshDE", (0.80, 0.70, 0.54), roughness=0.86, metallic=0.0, spec=0.22)
    mb.register_solid_mat("StoneTrimDE", (0.88, 0.82, 0.70), roughness=0.82, metallic=0.0, spec=0.24)
    mb.register_solid_mat("SandstoneDarkDE", (0.50, 0.41, 0.31), roughness=0.90, metallic=0.0, spec=0.18)
    mb.register_solid_mat("CopperPatinaDE", (0.20, 0.48, 0.40), roughness=0.56, metallic=0.25, spec=0.30)
    mb.register_solid_mat("CopperRidgeDE", (0.15, 0.38, 0.33), roughness=0.50, metallic=0.34, spec=0.32)
    mb.register_solid_mat("GoldLeafDE", (0.78, 0.60, 0.16), roughness=0.32, metallic=0.80, spec=0.42)
    mb.register_solid_mat("BronzeFigureDE", (0.24, 0.26, 0.22), roughness=0.46, metallic=0.60, spec=0.36)
    mb.register_solid_mat("FountainWaterDE", (0.14, 0.28, 0.31), roughness=0.08, metallic=0.10, spec=0.50)
    mb.register_solid_mat("DarkBasaltDE", (0.15, 0.155, 0.165), roughness=0.74, metallic=0.0, spec=0.26)
    mb.register_solid_mat("BenchStoneDE", (0.62, 0.61, 0.58), roughness=0.82, metallic=0.0, spec=0.22)
    mb.register_solid_mat("TactileYellowDE", (0.85, 0.68, 0.08), roughness=0.78, metallic=0.0, spec=0.20)
    mb.register_solid_mat("CatenaryWireDE", (0.13, 0.14, 0.15), roughness=0.50, metallic=0.60, spec=0.32)
    mb.register_solid_mat("RM_TramRailSteel", (0.33, 0.34, 0.36), roughness=0.32, metallic=0.86, spec=0.44)
    mb.register_solid_mat("FS_DRIVABLE_TramCobbleBed", (0.34, 0.34, 0.36), roughness=0.84, metallic=0.0, spec=0.20)
    mb.register_solid_mat("RM_CrosswalkWhite", (0.86, 0.86, 0.84), roughness=0.72, metallic=0.0, spec=0.22)
    mb.register_solid_mat("KvgGreenDE", (0.045, 0.30, 0.19), roughness=0.50, metallic=0.05, spec=0.28)
    mb.register_solid_mat("RoofMembraneDE", (0.15, 0.16, 0.18), roughness=0.86, metallic=0.0, spec=0.18)
    mb.register_solid_mat("FlagWhiteDE", (0.88, 0.88, 0.86), roughness=0.75, metallic=0.0, spec=0.20)
    mb.register_solid_mat("FlagRedDE", (0.62, 0.06, 0.07), roughness=0.75, metallic=0.0, spec=0.20)
    mb.register_solid_mat("ClockFaceDE", (0.90, 0.87, 0.78), roughness=0.55, metallic=0.05, spec=0.30)
    mb.register_solid_mat("SkylightGlassDE", (0.16, 0.22, 0.28), roughness=0.18, metallic=0.25, spec=0.44)
    # Cycle 2 architectural & street-cafe additions
    mb.register_solid_mat("MansardSlateDE", (0.17, 0.19, 0.22), roughness=0.62, metallic=0.10, spec=0.28)
    mb.register_solid_mat("MansardRidgeDE", (0.24, 0.26, 0.29), roughness=0.48, metallic=0.35, spec=0.34)
    mb.register_solid_mat("PortalBronzeDE", (0.17, 0.20, 0.16), roughness=0.36, metallic=0.72, spec=0.42)
    mb.register_solid_mat("PortalGoldDE", (0.80, 0.62, 0.18), roughness=0.30, metallic=0.82, spec=0.44)
    mb.register_solid_mat("CurtainGlassDE", (0.13, 0.22, 0.30), roughness=0.24, metallic=0.34, spec=0.55)
    # Cycle 5: warm weathered sandstone/limestone for Karlskirche + deeper acanthus/scroll shadow stone
    mb.register_solid_mat("KarlStoneDE", (0.76, 0.62, 0.40), roughness=0.84, metallic=0.0, spec=0.22)
    mb.register_solid_mat("KarlTrimDE", (0.87, 0.76, 0.54), roughness=0.80, metallic=0.0, spec=0.24)
    mb.register_solid_mat("KarlAcanthusDE", (0.54, 0.40, 0.22), roughness=0.78, metallic=0.02, spec=0.26)
    # Cycle 5: pale sunlit limestone/granite cobble apron for Karlsplatz forecourt
    mb.register_solid_mat("KarlCobbleDE", (0.66, 0.61, 0.51), roughness=0.84, metallic=0.0, spec=0.22)
    mb.register_solid_mat("KarlCobbleWarmDE", (0.58, 0.52, 0.42), roughness=0.86, metallic=0.0, spec=0.20)
    mb.register_solid_mat("KarlDomeDE", (0.22, 0.47, 0.39), roughness=0.52, metallic=0.28, spec=0.32)
    mb.register_solid_mat("KarlDomeRibDE", (0.15, 0.37, 0.31), roughness=0.48, metallic=0.36, spec=0.34)
    mb.register_solid_mat("AwningRedDE", (0.56, 0.10, 0.09), roughness=0.84, metallic=0.0, spec=0.16)
    mb.register_solid_mat("AwningGreenDE", (0.10, 0.32, 0.19), roughness=0.84, metallic=0.0, spec=0.16)
    mb.register_solid_mat("AwningCreamDE", (0.86, 0.79, 0.62), roughness=0.86, metallic=0.0, spec=0.16)
    mb.register_solid_mat("AwningNavyDE", (0.09, 0.16, 0.32), roughness=0.84, metallic=0.0, spec=0.16)
    mb.register_solid_mat("ParasolCreamDE", (0.90, 0.86, 0.74), roughness=0.80, metallic=0.0, spec=0.20)
    mb.register_solid_mat("ParasolForestDE", (0.12, 0.34, 0.20), roughness=0.80, metallic=0.0, spec=0.20)
    mb.register_solid_mat("ParasolBurgundyDE", (0.55, 0.11, 0.12), roughness=0.80, metallic=0.0, spec=0.20)
    mb.register_solid_mat("CafeWoodDE", (0.36, 0.23, 0.13), roughness=0.72, metallic=0.0, spec=0.22)
    mb.register_solid_mat("TreePitSoilDE", (0.11, 0.085, 0.06), roughness=0.96, metallic=0.0, spec=0.08)
    mb.register_solid_mat("LampWarmDE", (0.95, 0.88, 0.68), roughness=0.40, metallic=0.0, spec=0.35)
    mb.register_solid_mat("BollardDarkDE", (0.11, 0.12, 0.13), roughness=0.55, metallic=0.45, spec=0.34)
    # Cycle 5: Galeria warm anodized bronze-champagne curtain wall, bright sky-catching glazing, lobby glow
    mb.register_solid_mat("BronzeCurtainDE", (0.36, 0.285, 0.19), roughness=0.38, metallic=0.58, spec=0.40)
    mb.register_solid_mat("GaleriaGlassDE", (0.24, 0.38, 0.52), roughness=0.12, metallic=0.78, spec=0.72)
    mb.register_solid_mat("LobbyGlowDE", (0.84, 0.73, 0.48), roughness=0.55, metallic=0.0, spec=0.25)
    mb.register_solid_mat("CreamFrameDE", (0.82, 0.76, 0.63), roughness=0.54, metallic=0.05, spec=0.24)
    mb.register_solid_mat("DarkBronzeFrameDE", (0.15, 0.125, 0.10), roughness=0.40, metallic=0.50, spec=0.32)
    mb.register_solid_mat("AnthraciteFrameDE", (0.105, 0.115, 0.125), roughness=0.42, metallic=0.35, spec=0.30)
    # Cycle 5: KVG Tram 4 livery & rolling stock materials
    mb.register_solid_mat("KvgCreamWhiteDE", (0.86, 0.84, 0.75), roughness=0.38, metallic=0.08, spec=0.34)
    mb.register_solid_mat("KvgGreenLightDE", (0.11, 0.44, 0.27), roughness=0.42, metallic=0.10, spec=0.34)
    mb.register_solid_mat("TramRoofGreyDE", (0.32, 0.34, 0.37), roughness=0.52, metallic=0.22, spec=0.32)
    mb.register_solid_mat("TramBogieDE", (0.10, 0.11, 0.12), roughness=0.65, metallic=0.40, spec=0.28)
    mb.register_solid_mat("TramHeadlightDE", (1.0, 0.94, 0.72), roughness=0.18, metallic=0.10, spec=0.70)
    mb.register_solid_mat("TramTailRedDE", (0.75, 0.06, 0.05), roughness=0.25, metallic=0.10, spec=0.55)
    mb.register_solid_mat("CafeWindbreakGlassDE", (0.42, 0.55, 0.62), roughness=0.14, metallic=0.25, spec=0.65)


_SIGN_CACHE = {}
_KS007_FONT_PATHS = (
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)


def _ks007_sign_font(size):
    from PIL import ImageFont
    for fp_ in _KS007_FONT_PATHS:
        if os.path.exists(fp_):
            return ImageFont.truetype(fp_, size)
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


def get_sign(scene, text, bg=(28, 36, 44), fg=(246, 244, 238)):
    """Cycle 5 fix: crisp scalable TrueType sign & LED destination textures (512x96 / 96px high-contrast).
    Uses DejaVuSans-Bold / NotoSans-Bold from real system font path + distinct cache key prefix
    so every KS-007 shop fascia, GALERIA banner and KVG Tram 4 LED destination is legible."""
    import hashlib
    text = kbk._ascii_clean(str(text), 24)
    if not text:
        return None
    key = (scene.name, text, bg, fg)
    if key in _SIGN_CACHE:
        return _SIGN_CACHE[key]
    mb_ = scene.mat_bank
    W, H = (512, 96) if len(text) <= 22 else (512, 128)
    hkey = "ShopSign_ks7v6_" + hashlib.md5(f"{text}|{bg}|{fg}|{W}x{H}".encode("utf-8")).hexdigest()[:10]
    path = os.path.join(mb_.cache_dir, f"mk_{hkey}.jpg")
    mb_._proc_files[hkey] = path
    if not os.path.exists(path):
        im = Image.new("RGB", (W, H), tuple(int(c) for c in bg))
        dr = ImageDraw.Draw(im)
        # crisp inset border framing
        dr.rectangle([4, 4, W - 5, H - 5], outline=tuple(int(c) for c in fg), width=3)
        is_led = (bg[0] < 40 and bg[1] < 40 and fg[0] > 200 and fg[1] > 150 and fg[2] < 120)
        if is_led:
            # bold amber LED destination board: high-contrast black bezel + thick glowing amber text
            dr.rectangle([8, 8, W - 9, H - 9], fill=(8, 6, 4))
            # subtle LED dot-matrix grid backdrop
            for gy_d in range(14, H - 12, 6):
                for gx_d in range(14, W - 12, 6):
                    dr.point((gx_d, gy_d), fill=(38, 28, 10))
            fsize = 56 if len(text) <= 14 else (46 if len(text) <= 18 else 38)
            fnt_ = _ks007_sign_font(fsize)
            bb_ = dr.textbbox((0, 0), text, font=fnt_)
            tw_, th_ = bb_[2] - bb_[0], bb_[3] - bb_[1]
            tx_ = (W - tw_) // 2 - bb_[0]
            ty_ = (H - th_) // 2 - bb_[1]
            # soft amber glow halo behind glyphs + crisp bright amber core
            dr.text((tx_, ty_), text, font=fnt_, fill=(165, 110, 18))
            dr.text((tx_ - 1, ty_), text, font=fnt_, fill=fg)
            dr.text((tx_ + 1, ty_), text, font=fnt_, fill=fg)
            dr.text((tx_, ty_ - 1), text, font=fnt_, fill=fg)
            dr.text((tx_, ty_ + 1), text, font=fnt_, fill=fg)
        else:
            fsize = 52 if len(text) <= 14 else (44 if len(text) <= 20 else 36)
            fnt_ = _ks007_sign_font(fsize)
            bb_ = dr.textbbox((0, 0), text, font=fnt_)
            tw_, th_ = bb_[2] - bb_[0], bb_[3] - bb_[1]
            tx_ = (W - tw_) // 2 - bb_[0]
            ty_ = (H - th_) // 2 - bb_[1]
            dr.text((tx_, ty_), text, font=fnt_, fill=fg)
        _save_baseline_jpeg(im, path, quality=88)
    _SIGN_CACHE[key] = hkey
    return hkey


# ---------------------------------------------------------------------------
# Generic lightweight LoD2/OSM building generator
# ---------------------------------------------------------------------------

def poly_obb(poly):
    n = len(poly)
    best = None
    for i in range(n):
        dx = poly[(i + 1) % n][0] - poly[i][0]
        dz = poly[(i + 1) % n][1] - poly[i][1]
        L = math.hypot(dx, dz)
        if L < 0.6:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in poly]
        pv = [p[0] * vx + p[1] * vz for p in poly]
        u0, u1 = min(pu), max(pu)
        v0, v1 = min(pv), max(pv)
        area = (u1 - u0) * (v1 - v0)
        if best is None or area < best[0]:
            best = (area, ux, uz, vx, vz, u0, u1, v0, v1)
    _, ux, uz, vx, vz, u0, u1, v0, v1 = best
    return {
        "ux": ux, "uz": uz, "vx": vx, "vz": vz,
        "u0": u0, "u1": u1, "v0": v0, "v1": v1,
        "cx": 0.5 * (u0 + u1) * ux + 0.5 * (v0 + v1) * vx,
        "cz": 0.5 * (u0 + u1) * uz + 0.5 * (v0 + v1) * vz,
        "lu": u1 - u0, "lv": v1 - v0,
        "area": (u1 - u0) * (v1 - v0),
    }


def add_hip_roof_obb(scene, poly, eave_y, ridge_y, roof_mat, overhang=0.20, uv_scale=3.0):
    ob = poly_obb(poly)
    u0, u1 = ob["u0"] - overhang, ob["u1"] + overhang
    v0, v1 = ob["v0"] - overhang, ob["v1"] + overhang
    ux, uz, vx, vz = ob["ux"], ob["uz"], ob["vx"], ob["vz"]

    def P(u, v, y):
        return (u * ux + v * vx, y, u * uz + v * vz)

    lu, lv = u1 - u0, v1 - v0
    if lu >= lv:
        vm = 0.5 * (v0 + v1)
        inset = min(lv * 0.48, lu * 0.34)
        ru0, ru1 = u0 + inset, u1 - inset
        r0 = P(ru0, vm, ridge_y)
        r1 = P(ru1, vm, ridge_y)
        line = ""
        add_quad_up(scene, P(u0, v0, eave_y), P(u1, v0, eave_y), r1, r0, roof_mat, uv_scale)
        add_quad_up(scene, P(u1, v1, eave_y), P(u0, v1, eave_y), r0, r1, roof_mat, uv_scale)
        add_tri_up(scene, P(u0, v1, eave_y), P(u0, v0, eave_y), r0, roof_mat, uv_scale)
        add_tri_up(scene, P(u1, v0, eave_y), P(u1, v1, eave_y), r1, roof_mat, uv_scale)
    else:
        um = 0.5 * (u0 + u1)
        inset = min(lu * 0.48, lv * 0.34)
        rv0, rv1 = v0 + inset, v1 - inset
        r0 = P(um, rv0, ridge_y)
        r1 = P(um, rv1, ridge_y)
        add_quad_up(scene, P(u1, v0, eave_y), P(u1, v1, eave_y), r1, r0, roof_mat, uv_scale)
        add_quad_up(scene, P(u0, v1, eave_y), P(u0, v0, eave_y), r0, r1, roof_mat, uv_scale)
        add_tri_up(scene, P(u0, v0, eave_y), P(u1, v0, eave_y), r0, roof_mat, uv_scale)
        add_tri_up(scene, P(u1, v1, eave_y), P(u0, v1, eave_y), r1, roof_mat, uv_scale)
    return ob


def add_flat_roof(scene, poly, eave_y, wall_mat, parapet_h=0.50, roof_mat="RoofMembraneDE", clutter=True, seed=1):
    n = len(poly)
    cx = sum(p[0] for p in poly) / n
    cz = sum(p[1] for p in poly) / n
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        ux, uz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(ux, uz)
        if L < 1e-3:
            continue
        nx, nz = -uz / L, ux / L
        # parapet outer face
        emit_wall_quad(scene, a, b, eave_y, eave_y + parapet_h, (nx, nz), 0.0, wall_mat, 2.2)
        # coping strip
        o0 = (a[0] + nx * 0.10, eave_y + parapet_h, a[1] + nz * 0.10)
        o1 = (b[0] + nx * 0.10, eave_y + parapet_h, b[1] + nz * 0.10)
        i0 = (a[0] - nx * 0.32, eave_y + parapet_h, a[1] - nz * 0.32)
        i1 = (b[0] - nx * 0.32, eave_y + parapet_h, b[1] - nz * 0.32)
        add_quad_up(scene, o0, o1, i1, i0, "StoneTrimDE", 2.0)
    inset = [(cx + (p[0] - cx) * 0.93, cz + (p[1] - cz) * 0.93) for p in poly]
    deck = [(p[0], eave_y + 0.16, p[1]) for p in inset]
    add_poly_fan_up(scene, deck, roof_mat, 2.5)
    if clutter and poly_area(poly) > 180.0:
        for k, (du, dv, ww, dd, hh) in enumerate(((0.22, 0.18, 3.2, 2.1, 1.25), (-0.20, -0.16, 2.2, 2.6, 1.05))):
            tx = cx + (du * (max(p[0] for p in poly) - min(p[0] for p in poly)))
            tz = cz + (dv * (max(p[1] for p in poly) - min(p[1] for p in poly)))
            if point_in_poly(tx, tz, inset) and not point_in_poly(tx + ww * 0.55, tz + dd * 0.55, poly) == False:
                pass
            if point_in_poly(tx, tz, inset):
                add_box_world(scene, tx - ww * 0.5, tx + ww * 0.5, eave_y + 0.16, eave_y + 0.16 + hh, tz - dd * 0.5, tz + dd * 0.5,
                              "GalvSteelDE", 1.5, skip_bottom=True)


def emit_wall_quad(scene, a, b, y0, y1, n, out_d, mat, uv_scale=2.0):
    ax = a[0] + n[0] * out_d
    az = a[1] + n[1] * out_d
    bx = b[0] + n[0] * out_d
    bz = b[1] + n[1] * out_d
    p0 = (ax, y0, az)
    p1 = (bx, y0, bz)
    p2 = (bx, y1, bz)
    p3 = (ax, y1, az)
    add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=uv_scale, expected_n=(n[0], 0.0, n[1]))


def add_window_wall(scene, a, b, n, uc, yc, w, h, frame_mat="WhiteFrameDE", uv_scale=2.0, lite=False):
    """Crisp multi-pane German casement window (compact 5-quad / 10-tri):
    wide contrasting white frame, reflective THA7WindowAtlasDE glass, 3D cross mullion + upper
    transom bar proud of glass, and projecting 3D sill ledge."""
    ux, uz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(ux, uz)
    if L < 1e-3:
        return
    ux /= L
    uz /= L
    bx = a[0] + ux * uc
    bz = a[1] + uz * uc
    fn = (n[0], 0.0, n[1])

    def pt(du, dy, outd):
        return (bx + ux * du + n[0] * outd, yc + dy, bz + uz * du + n[1] * outd)

    # 1) Wide crisp contrasting outer frame (0.105 m border all around dark glass)
    fr_o = 0.050
    add_quad_world(scene, pt(-w * 0.5 - 0.105, -h * 0.5 - 0.095, fr_o), pt(w * 0.5 + 0.105, -h * 0.5 - 0.095, fr_o),
                   pt(w * 0.5 + 0.105, h * 0.5 + 0.095, fr_o), pt(-w * 0.5 - 0.105, h * 0.5 + 0.095, fr_o),
                   frame_mat, uv_scale, expected_n=fn)
    # 2) Reflective THA7WindowAtlasDE glass pane inset inside frame
    gl_o = 0.062
    add_quad_world(scene, pt(-w * 0.5, -h * 0.5, gl_o), pt(w * 0.5, -h * 0.5, gl_o),
                   pt(w * 0.5, h * 0.5, gl_o), pt(-w * 0.5, h * 0.5, gl_o),
                   "THA7WindowAtlasDE", uv_scale, expected_n=fn, uv_rect=(0.05, 0.05, 0.95, 0.95))
    # 3) Vertical casement center mullion proud of glass
    mu_o = 0.074
    add_quad_world(scene, pt(-0.055, -h * 0.5, mu_o), pt(0.055, -h * 0.5, mu_o),
                   pt(0.055, h * 0.5, mu_o), pt(-0.055, h * 0.5, mu_o),
                   frame_mat, uv_scale, expected_n=fn)
    # 4) Horizontal transom bar at upper transom (Oberlicht) proud of glass
    if not lite:
        dy_t = h * 0.24
        hh_t = 0.048
        add_quad_world(scene, pt(-w * 0.5, dy_t - hh_t, mu_o), pt(w * 0.5, dy_t - hh_t, mu_o),
                       pt(w * 0.5, dy_t + hh_t, mu_o), pt(-w * 0.5, dy_t + hh_t, mu_o),
                       frame_mat, uv_scale, expected_n=fn)
    # 5) Projecting 3D window sill (top ledge + front lip)
    add_quad_world(scene, pt(-w * 0.5 - 0.14, -h * 0.5 - 0.095, fr_o), pt(w * 0.5 + 0.14, -h * 0.5 - 0.095, fr_o),
                   pt(w * 0.5 + 0.14, -h * 0.5 - 0.095, 0.155), pt(-w * 0.5 - 0.14, -h * 0.5 - 0.095, 0.155),
                   frame_mat, uv_scale, expected_n=(0.0, 1.0, 0.0))
    add_quad_world(scene, pt(-w * 0.5 - 0.14, -h * 0.5 - 0.16, 0.155), pt(w * 0.5 + 0.14, -h * 0.5 - 0.16, 0.155),
                   pt(w * 0.5 + 0.14, -h * 0.5 - 0.095, 0.155), pt(-w * 0.5 - 0.14, -h * 0.5 - 0.095, 0.155),
                   frame_mat, uv_scale, expected_n=(n[0], 0.0, n[1]))


def add_gb(scene, poly, name, height, wall_mat=None, roof_mode="auto", roof_mat="roof_slate_de",
           shop_text=None, idx=0, score_out=None, frame_mat=None, lite=False, dense_bays=False, all_shop_edges=False):
    """Lightweight detailed building on cleaned CCW polygon."""
    poly = ensured_ccw(poly)
    n = len(poly)
    fsb = scene.fsb
    sx = [p[0] for p in poly]
    sz = [p[1] for p in poly]
    gs = []
    for p in poly:
        gs.append(float(fsb.surface_y(p[0], p[1], mode="max_ground")))
        gs.append(float(fsb.hgt_at(p[0], p[1])))
    cx = sum(sx) / n
    cz = sum(sz) / n
    gs.append(float(fsb.surface_y(cx, cz, mode="max_ground")))
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        gs.append(float(fsb.surface_y(0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]), mode="max_ground")))
    gmin = min(gs)
    gmax = max(gs)
    if wall_mat is None:
        wm, rt, rm, ws = kbk.pick_kassel_materials({"height_m": height, "area_m2": poly_area(poly)}, idx)
        wall_mat = wm
        roof_mat = rm
        if roof_mode == "auto":
            roof_mode = rt
    plaster = wall_mat.startswith("plaster")
    plinth_mat = "plinth_dark_de" if plaster else "concrete_conc"
    plinth_h = 0.65
    obb = poly_obb(poly)
    cover = poly_area(poly) / max(1.0, obb["area"])
    if roof_mode == "flat":
        roof_allow = 0.85
        do_hip = False
    else:
        roof_allow = min(3.4, max(1.7, min(obb["lu"], obb["lv"]) * 0.26))
        do_hip = (n <= 8 and cover >= 0.82)
        if not do_hip:
            roof_allow = 0.85
    wall_target = max(2.7, height - plinth_h - roof_allow)
    floors = max(1, min(12, int(round(wall_target / 3.15))))
    floor_h = max(2.70, min(4.15, wall_target / floors))
    eave = gmin + plinth_h + floors * floor_h
    # guarantee all facades clear the +5.20m road clearance even on sloped lots
    eave = max(eave, gmax + 5.50)
    y_skirt = gmin - 1.80
    # primary (shop) edges = longest edge + second-longest long street edge (for corner commercial blocks)
    lens = [math.hypot(poly[(i + 1) % n][0] - poly[i][0], poly[(i + 1) % n][1] - poly[i][1]) for i in range(n)]
    prim = int(max(range(n), key=lambda i: lens[i]))
    order_edges = sorted(range(n), key=lambda i: -lens[i])
    shop_edges = set()
    if shop_text:
        if all_shop_edges:
            for ei in range(n):
                if lens[ei] >= 16.0:
                    shop_edges.add(ei)
        else:
            if len(order_edges) > 0 and lens[order_edges[0]] >= 6.0:
                shop_edges.add(order_edges[0])
            if len(order_edges) > 1 and lens[order_edges[1]] >= 7.5 and poly_area(poly) >= 160.0:
                shop_edges.add(order_edges[1])
    sign_mat = None
    if shop_text and lens[prim] >= 6.0:
        sign_mat = get_sign(scene, shop_text)
    # Cycle 4: diversify commercial upper window frame colors (cream / dark-bronze / anthracite / white)
    if frame_mat is None:
        if wall_mat == "brick_red_de":
            frame_mat = "CreamFrameDE" if idx % 3 != 1 else "DarkBronzeFrameDE"
        elif wall_mat in ("plaster_cream_de", "plaster_warm_de"):
            frame_mat = ("WhiteFrameDE", "DarkBronzeFrameDE", "CreamFrameDE")[idx % 3]
        elif wall_mat in ("plaster_grey_de", "concrete_conc"):
            frame_mat = "AnthraciteFrameDE" if idx % 2 == 0 else "WhiteFrameDE"
        else:
            frame_mat = ("WhiteFrameDE", "CreamFrameDE", "DarkBronzeFrameDE")[idx % 3]
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.4:
            continue
        nx, nz = -dz / L, dx / L
        # check outward direction robustly
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if point_in_poly(mx + nx * 0.5, mz + nz * 0.5, poly):
            nx, nz = -nx, -nz
        nv = (nx, nz)
        # Cycle 6: anchor each facade's plinth/shopfront/floor rows to LOCAL terrain along this edge
        # (prevents half-buried shopfronts / submerged windows on sloped blocks like the 5m-sloped Filmpalast)
        g_e_vals = [float(fsb.surface_y(a[0], a[1], mode="max_ground")),
                    float(fsb.surface_y(mx, mz, mode="max_ground")),
                    float(fsb.surface_y(b[0], b[1], mode="max_ground"))]
        g_e_max = max(g_e_vals)
        g_e_max = min(g_e_max, eave - 5.2)
        pl_top = g_e_max + plinth_h
        emit_wall_quad(scene, a, b, y_skirt, pl_top, nv, 0.030, plinth_mat, 2.0)
        emit_wall_quad(scene, a, b, pl_top, eave, nv, 0.0, wall_mat, 2.2)
        emit_wall_quad(scene, a, b, eave - 0.26, eave, nv, 0.085, "StoneTrimDE", 2.0)
        # windows
        if L >= 4.0 and (eave - pl_top) >= 2.6:
            bays = max(1, min(10 if dense_bays else 5, int(L / 3.6)))
            bw = L / bays
            win_w = min(1.42, bw * 0.55)
            win_h = min(1.58, floor_h * 0.52)
            start_fl = 0
            fl_e = floors
            if i in shop_edges and sign_mat is not None and L >= 6.0:
                start_fl = 1
                g_y0 = pl_top + 0.16
                gh = min(floor_h - 0.28, 3.05, max(2.2, eave - pl_top - 2.6))
                margin = min(0.65, L * 0.065)
                ux2, uz2 = dx / L, dz / L

                def gp(du, outd, yy):
                    return (a[0] + ux2 * du + nx * outd, yy, a[1] + uz2 * du + nz * outd)

                fn_shop = (nx, 0.0, nz)
                # Crisp outer anthracite storefront frame box (proud of wall)
                add_quad_world(scene, gp(margin, 0.035, g_y0), gp(L - margin, 0.035, g_y0),
                               gp(L - margin, 0.035, g_y0 + gh), gp(margin, 0.035, g_y0 + gh),
                               "DarkMetalFrameDE", 2.0, expected_n=fn_shop)
                # Inner bright glazing with reflective sky gradient (per-bay split for glass contrast)
                nb_sh = max(2, min(10 if dense_bays else 6, int((L - 2.0 * margin) / 3.0)))
                bw_sh = (L - 2.0 * margin) / nb_sh
                for bi in range(nb_sh):
                    du0 = margin + bi * bw_sh + 0.11
                    du1 = margin + (bi + 1) * bw_sh - 0.11
                    # glazed display window bay
                    add_quad_world(scene, gp(du0, 0.055, g_y0 + 0.14), gp(du1, 0.055, g_y0 + 0.14),
                                   gp(du1, 0.055, g_y0 + gh - 0.50), gp(du0, 0.055, g_y0 + gh - 0.50),
                                   "THA7WindowAtlasDE", 1.6, expected_n=fn_shop, uv_rect=(0.02, 0.02, 0.98, 0.98))
                    # vertical mullion between shop bays
                    if bi > 0:
                        du_m = margin + bi * bw_sh
                        add_quad_world(scene, gp(du_m - 0.065, 0.075, g_y0), gp(du_m + 0.065, 0.075, g_y0),
                                       gp(du_m + 0.065, 0.075, g_y0 + gh - 0.52), gp(du_m - 0.065, 0.075, g_y0 + gh - 0.52),
                                       frame_mat if idx % 2 == 0 else "DarkMetalFrameDE", 1.8, expected_n=fn_shop)
                # Horizontal transom beam
                add_quad_world(scene, gp(margin + 0.06, 0.08, g_y0 + gh - 0.58), gp(L - margin - 0.06, 0.08, g_y0 + gh - 0.58),
                               gp(L - margin - 0.06, 0.08, g_y0 + gh - 0.44), gp(margin + 0.06, 0.08, g_y0 + gh - 0.44),
                               "DarkMetalFrameDE", 1.8, expected_n=fn_shop)
                # Extruded 3D fascia sign box (top/bottom/end rim + lettering panel)
                s_y0 = g_y0 + gh - 0.44
                s_y1 = g_y0 + gh + 0.14
                f0 = gp(margin, 0.02, s_y0)
                f1 = gp(L - margin, 0.02, s_y0)
                t0 = gp(margin, 0.20, s_y0)
                t1 = gp(L - margin, 0.20, s_y0)
                # dark fascia backing box faces
                add_quad_world(scene, (f0[0], s_y0, f0[2]), (f1[0], s_y0, f1[2]),
                               (f1[0], s_y1, f1[2]), (f0[0], s_y1, f0[2]),
                               "DarkMetalFrameDE", 2.0, expected_n=fn_shop)
                add_quad_world(scene, (t0[0], s_y1, t0[2]), (t1[0], s_y1, t1[2]),
                               (t1[0], s_y0, t1[2]), (t0[0], s_y0, t0[2]),
                               "DarkMetalFrameDE", 1.8, expected_n=(0.0, 1.0, 0.0))
                add_quad_world(scene, (t0[0], s_y0, t0[2]), (t1[0], s_y0, t1[2]),
                               (f1[0], s_y0, f1[2]), (f0[0], s_y0, f0[2]),
                               "DarkMetalFrameDE", 1.8, expected_n=(0.0, -1.0, 0.0))
                # crisp sign lettering panel proud of fascia
                g0 = gp(margin + 0.04, 0.225, s_y0 + 0.06)
                g1 = gp(L - margin - 0.04, 0.225, s_y0 + 0.06)
                add_quad_world(scene, (g0[0], s_y0 + 0.06, g0[2]), (g1[0], s_y0 + 0.06, g1[2]),
                               (g1[0], s_y1 - 0.04, g1[2]), (g0[0], s_y1 - 0.04, g0[2]),
                               sign_mat, 1.0, expected_n=fn_shop, uv_rect=(0.0, 0.0, 1.0, 1.0))
                # cloth awnings on 2/3 of commercial frontages
                if (idx % 3 != 2) and L >= 6.0:
                    amat = ("AwningRedDE", "AwningGreenDE", "AwningCreamDE", "AwningNavyDE")[(idx + i) % 4]
                    add_shop_awning(scene, a, b, nx, nz, L, pl_top, gh, amat, depth=1.45)
                # projecting perpendicular blade sign on long frontages
                if L >= 9.5:
                    bmid = L * 0.5
                    bx0 = a[0] + ux2 * bmid + nx * 0.10
                    bz0 = a[1] + uz2 * bmid + nz * 0.10
                    bx1 = bx0 + nx * 0.85
                    bz1 = bz0 + nz * 0.85
                    sbl = _SIGN_PALETTE[(idx * 3 + 1) % len(_SIGN_PALETTE)]
                    bl_mat = get_sign(scene, shop_text, bg=sbl[0], fg=sbl[1])
                    if bl_mat is not None:
                        y_b0 = g_y0 + gh - 0.55
                        y_b1 = y_b0 + 1.55
                        add_box_world(scene, min(bx0, bx1) - 0.05, max(bx0, bx1) + 0.05, y_b0, y_b1,
                                      min(bz0, bz1) - 0.05, max(bz0, bz1) + 0.05, "DarkMetalFrameDE", 1.4)
                        fx_c = 0.5 * (bx0 + bx1)
                        fz_c = 0.5 * (bz0 + bz1)
                        for sgn_f in (1.0, -1.0):
                            ox_ = ux2 * sgn_f * 0.07
                            oz_ = uz2 * sgn_f * 0.07
                            tx_ = -nz * 0.36
                            tz_ = nx * 0.36
                            cx_f = fx_c + ox_
                            cz_f = fz_c + oz_
                            add_quad_world(scene, (cx_f - tx_, y_b0 + 0.12, cz_f - tz_),
                                           (cx_f + tx_, y_b0 + 0.12, cz_f + tz_),
                                           (cx_f + tx_, y_b1 - 0.12, cz_f + tz_),
                                           (cx_f - tx_, y_b1 - 0.12, cz_f - tz_),
                                           bl_mat, 1.0, expected_n=(ux2 * sgn_f, 0.0, uz2 * sgn_f), uv_rect=(0.0, 0.0, 1.0, 1.0))
            for fl in range(start_fl, fl_e):
                cy = pl_top + fl * floor_h + floor_h * 0.54
                if cy + win_h * 0.5 > eave - 0.30:
                    continue
                for b_i in range(bays):
                    uc = (b_i + 0.5) * bw
                    add_window_wall(scene, a, b, nv, uc, cy, win_w, win_h, frame_mat, lite=lite)
    # roof
    if do_hip:
        add_hip_roof_obb(scene, poly, eave, eave + roof_allow, roof_mat, overhang=0.04, uv_scale=3.0)
        total_h = eave + roof_allow - gmin
    else:
        add_flat_roof(scene, poly, eave, wall_mat, parapet_h=0.50, roof_mat="RoofMembraneDE",
                      clutter=(poly_area(poly) > 180.0), seed=idx)
        total_h = eave + 0.65 - gmin
    register_building_collider(scene, f"{name}_{idx}", poly, gmin, max(3.0, total_h))
    register_mask_disjoint(scene, min(sx) - 0.45, max(sx) + 0.45, min(sz) - 0.45, max(sz) + 0.45, label=name[:28])
    if score_out is not None:
        score_out.append(name)


# ---------------------------------------------------------------------------
# HERO 1: Kassel Rathaus + Ehrenhof forecourt
# ---------------------------------------------------------------------------

def ruv_pt(u, y, v):
    return (RA_X + (u + v) * S2, y, RA_Z + (v - u) * S2)


def ruv_n(nu, nv):
    return ((nu + nv) * S2, 0.0, (nv - nu) * S2)


def add_uv_box(scene, u0, u1, v0, v1, y0, y1, mat, tile=2.2, skip_bottom=True):
    if u1 < u0:
        u0, u1 = u1, u0
    if v1 < v0:
        v0, v1 = v1, v0
    if y1 < y0:
        y0, y1 = y1, y0
    # top
    add_quad_up(scene, ruv_pt(u0, y1, v0), ruv_pt(u1, y1, v0), ruv_pt(u1, y1, v1), ruv_pt(u0, y1, v1), mat, tile)
    if not skip_bottom:
        add_quad_up(scene, ruv_pt(u0, y0, v0), ruv_pt(u1, y0, v0), ruv_pt(u1, y0, v1), ruv_pt(u0, y0, v1), mat, tile)
    # -v (NW) face
    add_quad_world(scene, ruv_pt(u0, y0, v0), ruv_pt(u1, y0, v0), ruv_pt(u1, y1, v0), ruv_pt(u0, y1, v0),
                   mat, tile, expected_n=ruv_n(0.0, -1.0))
    # +v (SE) face
    add_quad_world(scene, ruv_pt(u1, y0, v1), ruv_pt(u0, y0, v1), ruv_pt(u0, y1, v1), ruv_pt(u1, y1, v1),
                   mat, tile, expected_n=ruv_n(0.0, 1.0))
    # -u (SW) face
    add_quad_world(scene, ruv_pt(u0, y0, v1), ruv_pt(u0, y0, v0), ruv_pt(u0, y1, v0), ruv_pt(u0, y1, v1),
                   mat, tile, expected_n=ruv_n(-1.0, 0.0))
    # +u (NE) face
    add_quad_world(scene, ruv_pt(u1, y0, v0), ruv_pt(u1, y0, v1), ruv_pt(u1, y1, v1), ruv_pt(u1, y1, v0),
                   mat, tile, expected_n=ruv_n(1.0, 0.0))


def add_uv_hip(scene, u0, u1, v0, v1, eave, ridge, mat, overhang=0.25, tile=3.0):
    poly = [ruv_pt(u0, 0.0, v0), ruv_pt(u1, 0.0, v0), ruv_pt(u1, 0.0, v1), ruv_pt(u0, 0.0, v1)]
    # use world poly with xyz (y ignored in obb)
    poly2 = [(ruv_pt(u0, 0.0, v0)[0], ruv_pt(u0, 0.0, v0)[2]),
             (ruv_pt(u1, 0.0, v0)[0], ruv_pt(u1, 0.0, v0)[2]),
             (ruv_pt(u1, 0.0, v1)[0], ruv_pt(u1, 0.0, v1)[2]),
             (ruv_pt(u0, 0.0, v1)[0], ruv_pt(u0, 0.0, v1)[2])]
    add_hip_roof_obb(scene, poly2, eave, ridge, mat, overhang=overhang, uv_scale=tile)


def add_uv_window(scene, u, v, yc, w, h, face_n, frame_mat="WhiteFrameDE", face="front"):
    """Window on an axis-aligned uv facade. face: 'front' (-v normal), 'back' (+v), 'left' (-u), 'right' (+u)."""
    if face == "front":
        u_dir = (1.0, 0.0)
        n = (0.0, -1.0)
        base = (u, v, 0.0)
    elif face == "back":
        u_dir = (-1.0, 0.0)
        n = (0.0, 1.0)
        base = (u, v, 0.0)
    elif face == "left":
        u_dir = (0.0, 1.0)
        n = (-1.0, 0.0)
        base = (u, v, 0.0)
    else:
        u_dir = (0.0, -1.0)
        n = (1.0, 0.0)
        base = (u, v, 0.0)
    wn = ruv_n(*n)

    def pt(du, dy, outd):
        du_u = base[0] + u_dir[0] * du + n[0] * outd
        du_v = base[1] + u_dir[1] * du + n[1] * outd
        return ruv_pt(du_u, yc + dy, du_v)

    add_quad_world(scene, pt(-w * 0.5 - 0.09, -h * 0.5 - 0.08, 0.035), pt(w * 0.5 + 0.09, -h * 0.5 - 0.08, 0.035),
                   pt(w * 0.5 + 0.09, h * 0.5 + 0.08, 0.035), pt(-w * 0.5 - 0.09, h * 0.5 + 0.08, 0.035),
                   frame_mat, 2.0, expected_n=wn)
    add_quad_world(scene, pt(-w * 0.5, -h * 0.5, 0.055), pt(w * 0.5, -h * 0.5, 0.055),
                   pt(w * 0.5, h * 0.5, 0.055), pt(-w * 0.5, h * 0.5, 0.055),
                   "THA7WindowAtlasDE", 1.6, expected_n=wn, uv_rect=(0.03, 0.03, 0.97, 0.97))
    ys = yc - h * 0.5 - 0.08
    add_quad_world(scene, pt(-w * 0.5 - 0.12, -h * 0.5 - 0.08, 0.035), pt(w * 0.5 + 0.12, -h * 0.5 - 0.08, 0.035),
                   pt(w * 0.5 + 0.12, -h * 0.5 - 0.08, 0.125), pt(-w * 0.5 - 0.12, -h * 0.5 - 0.08, 0.125),
                   frame_mat, 2.0, expected_n=(0.0, 1.0, 0.0))


def build_rathaus(scene, rath_poly):
    Y0 = RATH_Y0
    poly_w = [(float(p[0]), float(p[1])) for p in rath_poly]
    # unique vertex cleanup (drop exact dup at end)
    ded = []
    for p in poly_w:
        if not ded or math.hypot(p[0] - ded[-1][0], p[1] - ded[-1][1]) > 0.4:
            ded.append(p)
    if math.hypot(ded[0][0] - ded[-1][0], ded[0][1] - ded[-1][1]) < 0.5:
        ded.pop()
    poly = ensured_ccw(ded)
    n = len(poly)
    # ground range under footprint
    gs = [float(scene.fsb.surface_y(p[0], p[1], mode="max_ground")) for p in poly]
    cx = sum(p[0] for p in poly) / n
    cz = sum(p[1] for p in poly) / n
    gs.append(float(scene.fsb.surface_y(cx, cz, mode="max_ground")))
    gmin = min(gs)
    y_base = gmin - 2.0
    eave = Y0 + 22.7
    corn_top = Y0 + 23.5
    # --- main volume along real 36-pt footprint ---
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.3:
            continue
        nx, nz = -dz / L, dx / L
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if point_in_poly(mx + nx * 0.6, mz + nz * 0.6, poly):
            nx, nz = -nx, -nz
        nv = (nx, nz)
        # rusticated sandstone base
        emit_wall_quad(scene, a, b, y_base, Y0 + 5.2, nv, 0.035, "SandstoneRustDE", 2.6)
        # dressed sandstone upper stories
        emit_wall_quad(scene, a, b, Y0 + 5.2, eave, nv, 0.0, "SandstoneAshDE", 2.8)
        # belt courses
        for by, bh, bo in ((Y0 + 5.2, 0.32, 0.12), (Y0 + 14.1, 0.26, 0.10), (Y0 + 18.7, 0.24, 0.10)):
            emit_wall_quad(scene, a, b, by, by + bh, nv, bo, "StoneTrimDE", 2.0)
        # heavy main cornice with triple stepped bands + dentil blocks
        emit_wall_quad(scene, a, b, eave - 0.15, eave + 0.18, nv, 0.14, "StoneTrimDE", 2.0)
        emit_wall_quad(scene, a, b, eave + 0.18, eave + 0.52, nv, 0.26, "StoneTrimDE", 2.2)
        emit_wall_quad(scene, a, b, eave + 0.52, corn_top + 0.12, nv, 0.36, "StoneTrimDE", 2.4)
        # Cycle 2: projecting dentil cornice blocks under eave + deep rusticated string courses
        ndent = max(2, int(L / 1.35))
        for di in range(ndent):
            du = (di + 0.5) * (L / ndent)
            if du < 0.45 or du > L - 0.45:
                continue
            dbx = a[0] + dx / L * du
            dbz = a[1] + dz / L * du
            bx0 = dbx + nx * 0.30 - (dx / L) * 0.18
            bx1 = dbx + nx * 0.30 + (dx / L) * 0.18
            bz0 = dbz + nz * 0.30 - (dz / L) * 0.18
            bz1 = dbz + nz * 0.30 + (dz / L) * 0.18
            add_box_world(scene, min(bx0, bx1), max(bx0, bx1), eave + 0.10, eave + 0.48,
                          min(bz0, bz1), max(bz0, bz1), "StoneTrimDE", 1.8)
        # Cycle 2: projecting horizontal rustication ribs on rusticated base (2 bands)
        for ry in (Y0 + 1.75, Y0 + 3.55):
            emit_wall_quad(scene, a, b, ry, ry + 0.16, nv, 0.095, "StoneTrimDE", 2.2)
        # Cycle 2: corner quoins on edges >= 4m
        if L >= 4.0:
            for qend in (0.32, L - 0.32):
                qbx = a[0] + dx / L * qend + nx * 0.065
                qbz = a[1] + dz / L * qend + nz * 0.065
                add_cyl_world(scene, qbx, qbz, Y0 + 5.25, eave - 0.15, 0.11, "StoneTrimDE", segs=4, tile=2.0, cap_top=False)
        # windows on long facade edges
        if L >= 5.0:
            bays = max(1, min(6, int(L / 3.9)))
            bw = L / bays
            if bw < 2.5:
                bays = max(1, int(L / 3.0))
                bw = L / bays
            # skip central risalit front bay (custom portal/halls) and tiny strip segments near it
            for fl_i, (fy, fh, fw) in enumerate(((Y0 + 2.6, 2.5, 1.55), (Y0 + 7.6, 2.5, 1.50),
                                                   (Y0 + 11.4, 2.4, 1.50), (Y0 + 16.4, 2.1, 1.42))):
                for bi in range(bays):
                    uc = (bi + 0.5) * bw
                    px = a[0] + dx / L * uc
                    pz = a[1] + dz / L * uc
                    # convert to uv to skip central front bay custom zone
                    ddx, ddz = px - RA_X, pz - RA_Z
                    uu = (ddx - ddz) * S2
                    vv = (ddx + ddz) * S2
                    if -11.0 < uu < 11.0 and vv < 1.6 and nz < -0.3:
                        continue
                    add_window_wall(scene, a, b, nv, uc, fy, fw, fh, "WhiteFrameDE", uv_scale=1.8)
                    # Cycle 2: deep sculpted stone window surround + sill + keystone + projecting hood
                    ux_, uz_ = dx / L, dz / L
                    for side_s in (-1.0, 1.0):
                        jux = px + nx * 0.06 + ux_ * side_s * (fw * 0.5 + 0.13)
                        juz = pz + nz * 0.06 + uz_ * side_s * (fw * 0.5 + 0.13)
                        add_box_world(scene, min(jux, jux + ux_ * 0.16) - abs(nx) * 0.0,
                                      max(jux, jux + ux_ * 0.16), fy - fh * 0.5 - 0.22, fy + fh * 0.5 + 0.22,
                                      min(juz, juz + uz_ * 0.16), max(juz, juz + uz_ * 0.16), "StoneTrimDE", 1.8)
                    # sill ledge
                    sx0 = px - ux_ * (fw * 0.5 + 0.24) + nx * 0.02
                    sz0 = pz - uz_ * (fw * 0.5 + 0.24) + nz * 0.02
                    sx1 = px + ux_ * (fw * 0.5 + 0.24) + nx * 0.02
                    sz1 = pz + uz_ * (fw * 0.5 + 0.24) + nz * 0.02
                    add_box_world(scene, min(sx0, sx1) - 0.08, max(sx0, sx1) + 0.08, fy - fh * 0.5 - 0.22,
                                  fy - fh * 0.5 - 0.08, min(sz0, sz1) - 0.08, max(sz0, sz1) + 0.08, "StoneTrimDE", 1.8)
                    # projecting window hood + keystone on piano nobile & upper floors
                    if fl_i in (1, 2, 3):
                        hx0 = px - ux_ * (fw * 0.5 + 0.20) + nx * 0.15
                        hz0 = pz - uz_ * (fw * 0.5 + 0.20) + nz * 0.15
                        hx1 = px + ux_ * (fw * 0.5 + 0.20) + nx * 0.15
                        hz1 = pz + uz_ * (fw * 0.5 + 0.20) + nz * 0.15
                        add_box_world(scene, min(hx0, hx1) - 0.12, max(hx0, hx1) + 0.12,
                                      fy + fh * 0.5 + 0.10, fy + fh * 0.5 + 0.30,
                                      min(hz0, hz1) - 0.12, max(hz0, hz1) + 0.12, "StoneTrimDE", 1.8)
                        # triangular/arched keystone block
                        kx0 = px + nx * 0.14 - 0.16; kx1 = px + nx * 0.26 + 0.16
                        kz0 = pz + nz * 0.14 - 0.16; kz1 = pz + nz * 0.26 + 0.16
                        add_box_world(scene, min(kx0, kx1), max(kx0, kx1), fy + fh * 0.5 - 0.05,
                                      fy + fh * 0.5 + 0.42, min(kz0, kz1), max(kz0, kz1), "SandstoneAshDE", 1.8)
        # Cycle 2: corner pavilion pilasters & roof-edge attic balustrade on front facade segments (nz < -0.3, v < 12)
        if L >= 4.0 and nz < -0.35:
            # check if segment lies along main front (v ~ 5.5)
            v_front = ((0.5 * (a[0] + b[0]) - RA_X) + (0.5 * (a[1] + b[1]) - RA_Z)) * S2
            if v_front < 10.5:
                nbal = max(2, int(L / 2.1))
                for bi in range(nbal):
                    bu = (bi + 0.5) * (L / nbal)
                    pa_ = (a[0] + dx / L * (bu - 0.16) + nx * 0.05, corn_top + 0.10, a[1] + dz / L * (bu - 0.16) + nz * 0.05)
                    pb_ = (a[0] + dx / L * (bu + 0.16) + nx * 0.05, corn_top + 0.10, a[1] + dz / L * (bu + 0.16) + nz * 0.05)
                    add_quad_world(scene, pa_, pb_, (pb_[0], corn_top + 1.05, pb_[2]), (pa_[0], corn_top + 1.05, pa_[2]),
                                   "StoneTrimDE", 1.8, expected_n=(nx, 0.0, nz))
                # top rail of attic balustrade
                ra = (a[0] + nx * 0.07, corn_top + 1.02, a[1] + nz * 0.07)
                rb = (b[0] + nx * 0.07, corn_top + 1.02, b[1] + nz * 0.07)
                add_quad_world(scene, ra, rb, (rb[0], corn_top + 1.18, rb[2]), (ra[0], corn_top + 1.18, ra[2]),
                               "StoneTrimDE", 2.0, expected_n=(nx, 0.0, nz))
    # masks: footprint bbox
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    register_mask_disjoint(scene, min(xs) - 0.6, max(xs) + 0.6, min(zs) - 0.6, max(zs) + 0.6, label="Rathaus")
    # solid wing collision boxes (verified off GM_ASPHALT by register_collision_box 3x3 sampling)
    for (bid, u0, u1, v0, v1) in (("rathaus_main", -38.0, 38.0, 12.0, 86.0),
                                   ("rathaus_sw_wing", -54.0, -40.5, -22.0, 4.0),
                                   ("rathaus_ne_wing", 41.0, 56.0, -21.0, 6.0),
                                   ("rathaus_risalit", -10.0, 10.0, 1.0, 32.0)):
        p00 = ruv_pt(u0, 0.0, v0); p10 = ruv_pt(u1, 0.0, v0)
        p11 = ruv_pt(u1, 0.0, v1); p01 = ruv_pt(u0, 0.0, v1)
        quad = [(p00[0], p00[2]), (p10[0], p10[2]), (p11[0], p11[2]), (p01[0], p01[2])]
        register_building_collider(scene, bid, quad, Y0 - 2.0, 35.0)

    # --- roofs (Cycle 3/4: terracotta-red hipped clay roofs matching real Kassel Rathaus) ---
    # Cycle 4: main roof front eave follows the REAL 36-pt footprint front wall polyline so NE wing
    # (v ~ 7.05-7.20) and recessed bays (v ~ 4.72) align exactly with the roof eave & balustrade.
    main_roof_front = [(-39.85, 5.62), (-39.6, 5.62), (-18.40, 5.83), (-18.37, 4.67), (-10.40, 4.72),
                       (10.27, 4.72), (18.20, 4.80), (18.19, 7.02), (40.20, 7.18), (56.4, 7.18), (56.65, 7.18)]
    v_back = 88.6
    over_main = 0.25
    ridge_v = 47.05
    u_ridge0, u_ridge1 = -7.0, 23.8
    y_ridge = Y0 + 32.6

    def _roof_front_v(pu_):
        """Exact front wall v coordinate of the Rathaus footprint at u=pu_."""
        pts = main_roof_front
        if pu_ <= pts[0][0]:
            return pts[0][1]
        for si_ in range(len(pts) - 1):
            ua_, va_ = pts[si_]
            ub_, vb_ = pts[si_ + 1]
            if ua_ <= pu_ <= ub_:
                t_ = (pu_ - ua_) / max(1e-6, ub_ - ua_)
                return va_ + t_ * (vb_ - va_)
        return pts[-1][1]

    # front slope: eave strip follows jogging front wall, fans cleanly to ridge (world coords!)
    f_eave = []
    for (fu_, fv_) in main_roof_front:
        f_eave.append(ruv_pt(fu_, eave, fv_ - over_main))
    for si_ in range(len(f_eave) - 1):
        a_ = f_eave[si_]
        b_ = f_eave[si_ + 1]
        ua_ = main_roof_front[si_][0]
        ub_ = main_roof_front[si_ + 1][0]
        ra_ = ruv_pt(max(u_ridge0, min(u_ridge1, ua_)), y_ridge, ridge_v)
        rb_ = ruv_pt(max(u_ridge0, min(u_ridge1, ub_)), y_ridge, ridge_v)
        if abs(ra_[0] - rb_[0]) < 0.05:
            add_tri_up(scene, a_, b_, ra_, "roof_clay_de", 3.0)
        else:
            add_tri_up(scene, a_, b_, rb_, "roof_clay_de", 3.0)
            add_tri_up(scene, a_, rb_, ra_, "roof_clay_de", 3.0)
    # SW hip end triangle & NE hip end triangle
    r0_w = ruv_pt(u_ridge0, y_ridge, ridge_v)
    r1_w = ruv_pt(u_ridge1, y_ridge, ridge_v)
    add_tri_up(scene, ruv_pt(-39.85, eave, 5.62 - over_main), r0_w, ruv_pt(-39.85, eave, v_back + over_main), "roof_clay_de", 3.0)
    add_tri_up(scene, ruv_pt(56.65, eave, 7.18 - over_main), r1_w, ruv_pt(56.65, eave, v_back + over_main), "roof_clay_de", 3.0)
    # back slope (trapezoid eave at v_back to ridge)
    add_quad_up(scene, ruv_pt(-39.85, eave, v_back + over_main), ruv_pt(56.65, eave, v_back + over_main),
                r1_w, r0_w, "roof_clay_de", 3.0)
    add_uv_hip(scene, -54.9, -39.5, -23.5, 5.6, eave, Y0 + 29.4, "roof_clay_de", overhang=0.22)
    add_uv_hip(scene, 40.1, 56.7, -22.1, 7.1, eave, Y0 + 29.4, "roof_clay_de", overhang=0.22)
    add_uv_hip(scene, -56.0, -39.6, 44.8, 72.0, eave, Y0 + 28.2, "roof_clay_de", overhang=0.22)
    add_uv_hip(scene, -10.9, 10.9, -0.2, 13.0, eave, Y0 + 35.2, "roof_clay_de", overhang=0.18)
    # Cycle 2/4: slate roof ridge cresting along ACTUAL main ridge span [u_ridge0..u_ridge1] = [-7.0..23.8]
    add_uv_box(scene, u_ridge0 + 0.3, u_ridge1 - 0.3, ridge_v - 0.30, ridge_v + 0.30,
               Y0 + 32.55, Y0 + 33.15, "MansardRidgeDE", 2.2)
    for ru in range(-5, 23, 4):
        add_uv_box(scene, ru - 0.14, ru + 0.14, ridge_v - 0.18, ridge_v + 0.18,
                   Y0 + 33.10, Y0 + 33.75, "MansardRidgeDE", 1.4)

    # --- Cycle 2 ornate roof dormers (pilasters, pedimented hood, oculus, side cheeks) & chimneys ---
    for du in (-33.0, -25.0, -17.5, 17.5, 25.0, 33.0, 41.0):
        vd = 16.0
        fv0_ = _roof_front_v(du)
        roof_y = eave + (vd - fv0_) / (ridge_v - fv0_) * (y_ridge - eave)
        # dormer body + side wing cheeks
        add_uv_box(scene, du - 1.05, du + 1.05, vd - 1.2, vd + 0.4, roof_y - 0.4, roof_y + 1.65, "SandstoneAshDE", 2.0)
        add_uv_box(scene, du - 1.22, du - 0.98, vd - 0.85, vd + 0.35, roof_y - 0.4, roof_y + 1.85, "StoneTrimDE", 2.0)
        add_uv_box(scene, du + 0.98, du + 1.22, vd - 0.85, vd + 0.35, roof_y - 0.4, roof_y + 1.85, "StoneTrimDE", 2.0)
        # eaves cornice + slate hip/pediment cap + finial
        add_uv_box(scene, du - 1.30, du + 1.30, vd - 1.42, vd - 1.18, roof_y + 1.62, roof_y + 1.82, "StoneTrimDE", 1.8)
        add_uv_hip(scene, du - 1.28, du + 1.28, vd - 1.40, vd + 0.55, roof_y + 1.82, roof_y + 2.68, "roof_clay_de", overhang=0.05)
        # triangular pediment gable over dormer front
        add_uv_box(scene, du - 0.34, du + 0.34, vd - 1.44, vd - 1.28, roof_y + 1.82, roof_y + 2.34, "StoneTrimDE", 1.4)
        # dormer window + sill + keystone
        add_uv_window(scene, du, vd - 1.22, roof_y + 0.78, 1.25, 1.35, (0, -1), frame_mat="WhiteFrameDE", face="front")
        add_uv_box(scene, du - 0.76, du + 0.76, vd - 1.40, vd - 1.18, roof_y + 0.02, roof_y + 0.14, "StoneTrimDE", 1.6)
        # round oculus medallion in dormer crest
        add_uv_box(scene, du - 0.22, du + 0.22, vd - 1.46, vd - 1.36, roof_y + 1.96, roof_y + 2.22, "GoldLeafDE", 1.2)
    # Second dormer row on main front roof flanks
    for du in (-31.0, -21.0, -12.5, 12.5, 21.0, 31.0, 40.0, 48.0):
        vd = 11.0
        fv0_ = _roof_front_v(du)
        roof_y = eave + (vd - fv0_) / (ridge_v - fv0_) * (y_ridge - eave)
        add_uv_box(scene, du - 0.88, du + 0.88, vd - 0.8, vd + 0.4, roof_y - 0.4, roof_y + 1.38, "SandstoneAshDE", 2.0)
        add_uv_hip(scene, du - 1.05, du + 1.05, vd - 0.95, vd + 0.5, roof_y + 1.38, roof_y + 2.15, "roof_clay_de", overhang=0.05)
        add_uv_window(scene, du, vd - 0.82, roof_y + 0.62, 1.02, 1.15, (0, -1), frame_mat="WhiteFrameDE", face="front")
    for du in (-29.0, -18.0, -6.0, 8.0, 20.0, 32.0, 44.0):
        vd = 78.0
        roof_y = eave + (v_back - vd) / (v_back - ridge_v) * (y_ridge - eave)
        add_uv_box(scene, du - 1.0, du + 1.0, vd - 0.4, vd + 1.2, roof_y - 0.4, roof_y + 1.45, "SandstoneAshDE", 2.0)
        add_uv_hip(scene, du - 1.2, du + 1.2, vd - 0.55, vd + 1.35, roof_y + 1.45, roof_y + 2.2, "roof_clay_de", overhang=0.05)
        add_uv_window(scene, du, vd + 1.22, roof_y + 0.68, 1.1, 1.15, (0, 1), frame_mat="WhiteFrameDE", face="back")
    for du in (-50.0, -42.0, 45.0, 52.0):
        roof_y = eave + 0.8
        add_uv_box(scene, du - 0.82, du + 0.82, -22.0, -21.0, roof_y - 0.4, roof_y + 1.4, "SandstoneAshDE", 2.0)
        add_uv_hip(scene, du - 0.98, du + 0.98, -22.18, -20.95, roof_y + 1.4, roof_y + 2.15, "roof_clay_de", overhang=0.05)
        add_uv_window(scene, du, -22.02, roof_y + 0.65, 1.0, 1.1, (0, -1), frame_mat="WhiteFrameDE", face="front")
    # Tall masonry chimneys with stepped stone caps + terracotta pots
    for cu, cv in ((-28.0, 47.0), (-10.0, 47.0), (14.0, 47.0), (34.0, 47.0), (48.0, 30.0), (-47.0, -8.0), (48.0, -8.0)):
        add_uv_box(scene, cu - 0.62, cu + 0.62, cv - 0.62, cv + 0.62, Y0 + 29.3, Y0 + 35.3, "SandstoneRustDE", 2.0)
        add_uv_box(scene, cu - 0.78, cu + 0.78, cv - 0.78, cv + 0.78, Y0 + 35.3, Y0 + 35.62, "StoneTrimDE", 2.0)
        for (du_p, dv_p) in ((-0.26, -0.26), (0.26, -0.26), (0.26, 0.26), (-0.26, 0.26)):
            add_cyl_world(scene, ruv_pt(cu + du_p, 0.0, cv + dv_p)[0], ruv_pt(cu + du_p, 0.0, cv + dv_p)[2],
                          Y0 + 35.62, Y0 + 36.18, 0.15, "roof_clay_de", segs=6, tile=1.2, cap_top=True)

    # --- central risalit: portal, Bel Etage hall windows, colossal columns, pediment ---
    VF = 0.10   # front wall plane v of central bay
    # projecting stone steps/threshold platform (landing)
    add_uv_box(scene, -11.2, 11.2, -4.6, 0.3, Y0 + 4.15, Y0 + 4.80, "StoneTrimDE", 2.2, skip_bottom=False)
    add_uv_box(scene, -11.2, 11.2, -4.6, 0.3, Y0 - 0.6, Y0 + 4.15, "SandstoneRustDE", 2.6)
    # portal piers + doors + fanlights on rusticated wall front (v = VF)
    pier_us = (-10.8, -6.45, -2.15, 2.15, 6.45, 10.8)
    for pu in pier_us:
        # rusticated pier base + dressed shaft + moulded capital/impost
        add_uv_box(scene, pu - 0.68, pu + 0.68, VF - 0.80, VF + 0.15, Y0 + 4.8, Y0 + 6.25, "SandstoneRustDE", 2.2)
        add_uv_box(scene, pu - 0.62, pu + 0.62, VF - 0.72, VF + 0.15, Y0 + 6.25, Y0 + 9.25, "StoneTrimDE", 2.2)
        add_uv_box(scene, pu - 0.74, pu + 0.74, VF - 0.86, VF + 0.15, Y0 + 9.25, Y0 + 9.58, "StoneTrimDE", 2.2)
    # spandrel band above portals + frieze dentils
    add_uv_box(scene, -11.3, 11.3, VF - 0.55, VF + 0.15, Y0 + 8.85, Y0 + 9.60, "SandstoneAshDE", 2.4)
    # 5 portals: 3 center recessed bronze/green doors with deep reveals, relief grilles, warm foyer glow + 2 outer windows
    for k, cu in enumerate((-8.62, -4.30, 0.0, 4.30, 8.62)):
        # deep stone portal reveal surround
        add_uv_box(scene, cu - 1.42, cu + 1.42, VF - 0.26, VF + 0.14, Y0 + 8.82, Y0 + 9.42, "StoneTrimDE", 1.9)
        if k in (1, 2, 3):
            # recessed bronze-clad double doors
            add_quad_world(scene, ruv_pt(cu - 1.18, Y0 + 4.85, VF - 0.11), ruv_pt(cu + 1.18, Y0 + 4.85, VF - 0.11),
                           ruv_pt(cu + 1.18, Y0 + 7.42, VF - 0.11), ruv_pt(cu - 1.18, Y0 + 7.42, VF - 0.11),
                           "PortalBronzeDE", 1.6, expected_n=ruv_n(0, -1))
            # Cycle 5: rich bronze-relief grille panels (3x2 recessed coffers + raised diamond/scroll bosses)
            for gu in (-0.78, 0.0, 0.78):
                for gy_ in (Y0 + 5.48, Y0 + 6.52):
                    add_uv_box(scene, cu + gu - 0.24, cu + gu + 0.24, VF - 0.15, VF - 0.105,
                               gy_ - 0.30, gy_ + 0.30, "GoldLeafDE", 1.3)
                    add_uv_box(scene, cu + gu - 0.14, cu + gu + 0.14, VF - 0.175, VF - 0.13,
                               gy_ - 0.18, gy_ + 0.18, "PortalBronzeDE", 1.2)
            # door mullions + transom + gilded push-bars / handles
            add_uv_box(scene, cu - 0.06, cu + 0.06, VF - 0.18, VF - 0.09, Y0 + 4.85, Y0 + 7.42, "GoldLeafDE", 1.3)
            add_uv_box(scene, cu - 1.18, cu + 1.18, VF - 0.18, VF - 0.09, Y0 + 6.45, Y0 + 6.58, "GoldLeafDE", 1.3)
            for hd in (-0.26, 0.26):
                add_uv_box(scene, cu + hd - 0.04, cu + hd + 0.04, VF - 0.22, VF - 0.11, Y0 + 5.55, Y0 + 6.25, "GoldLeafDE", 1.2)
            # studded bronze kick plates
            add_uv_box(scene, cu - 1.12, cu + 1.12, VF - 0.16, VF - 0.10, Y0 + 4.92, Y0 + 5.30, "PortalBronzeDE", 1.3)
            # fanlight with radial muntins + warm foyer glow tint panel behind upper glass
            add_quad_world(scene, ruv_pt(cu - 1.18, Y0 + 7.48, VF - 0.11), ruv_pt(cu + 1.18, Y0 + 7.48, VF - 0.11),
                           ruv_pt(cu + 1.18, Y0 + 8.74, VF - 0.11), ruv_pt(cu - 1.18, Y0 + 8.74, VF - 0.11),
                           "THA7WindowAtlasDE", 1.6, expected_n=ruv_n(0, -1), uv_rect=(0.05, 0.05, 0.95, 0.95))
            # warm lobby foyer glow strip behind fanlight mullions
            add_quad_world(scene, ruv_pt(cu - 0.92, Y0 + 7.62, VF - 0.125), ruv_pt(cu + 0.92, Y0 + 7.62, VF - 0.125),
                           ruv_pt(cu + 0.92, Y0 + 8.42, VF - 0.125), ruv_pt(cu - 0.92, Y0 + 8.42, VF - 0.125),
                           "LobbyGlowDE", 1.4, expected_n=ruv_n(0, -1))
            add_uv_box(scene, cu - 0.05, cu + 0.05, VF - 0.16, VF - 0.09, Y0 + 7.48, Y0 + 8.74, "WhiteFrameDE", 1.4)
            add_uv_box(scene, cu - 1.18, cu + 1.18, VF - 0.16, VF - 0.09, Y0 + 8.05, Y0 + 8.15, "WhiteFrameDE", 1.4)
            # radial fanlight ribs (2 diagonal muntins) for ornate arched entrance
            for sgn_r in (-1.0, 1.0):
                add_uv_box(scene, cu + sgn_r * 0.54 - 0.04, cu + sgn_r * 0.54 + 0.04, VF - 0.17, VF - 0.10,
                           Y0 + 7.55, Y0 + 8.68, "WhiteFrameDE", 1.2)
        else:
            add_quad_world(scene, ruv_pt(cu - 1.18, Y0 + 4.95, VF - 0.11), ruv_pt(cu + 1.18, Y0 + 4.95, VF - 0.11),
                           ruv_pt(cu + 1.18, Y0 + 8.62, VF - 0.11), ruv_pt(cu - 1.18, Y0 + 8.62, VF - 0.11),
                           "THA7WindowAtlasDE", 1.6, expected_n=ruv_n(0, -1), uv_rect=(0.05, 0.05, 0.95, 0.95))
            for dm in (-0.38, 0.38):
                add_uv_box(scene, cu + dm - 0.045, cu + dm + 0.045, VF - 0.16, VF - 0.09, Y0 + 4.95, Y0 + 8.62, "WhiteFrameDE", 1.3)
            for dy in (-0.85, 0.0, 0.85):
                add_uv_box(scene, cu - 1.18, cu + 1.18, VF - 0.16, VF - 0.09, Y0 + 6.78 + dy - 0.045, Y0 + 6.78 + dy + 0.045, "WhiteFrameDE", 1.3)
        # keystone & sculpted door hood above each portal / outer window
        add_uv_box(scene, cu - 0.26, cu + 0.26, VF - 0.42, VF - 0.04, Y0 + 9.18, Y0 + 9.72, "StoneTrimDE", 1.8)
        add_uv_box(scene, cu - 1.36, cu + 1.36, VF - 0.52, VF + 0.05, Y0 + 9.58, Y0 + 9.84, "StoneTrimDE", 2.0)
    # colossal columns (stepped plinth + base torus + fluted shaft + Acanthus capital + abacus)
    for pu in pier_us:
        add_uv_box(scene, pu - 0.78, pu + 0.78, VF - 1.08, VF + 0.35, Y0 + 4.8, Y0 + 5.35, "StoneTrimDE", 2.2)
        add_uv_box(scene, pu - 0.68, pu + 0.68, VF - 0.98, VF + 0.35, Y0 + 5.35, Y0 + 6.72, "StoneTrimDE", 2.2)
        cxw = ruv_pt(pu, 0.0, VF - 1.35)
        add_cyl_world(scene, cxw[0], cxw[2], Y0 + 6.65, Y0 + 6.98, 0.62, "StoneTrimDE", segs=12, tile=2.0, cap_top=True)
        add_cyl_world(scene, cxw[0], cxw[2], Y0 + 6.98, Y0 + 15.00, 0.48, "SandstoneAshDE", segs=14, tile=2.2, cap_top=False)
        # fluted shaft ribs (4 thin vertical strips around visible front face)
        for fa in (-0.7, -0.24, 0.24, 0.7):
            fx_ = cxw[0] + (ruv_n(0.0, -1.0)[0] * math.cos(fa) + ruv_n(1.0, 0.0)[0] * math.sin(fa)) * 0.49
            fz_ = cxw[2] + (ruv_n(0.0, -1.0)[2] * math.cos(fa) + ruv_n(1.0, 0.0)[2] * math.sin(fa)) * 0.49
            add_cyl_world(scene, fx_, fz_, Y0 + 7.05, Y0 + 14.95, 0.06, "StoneTrimDE", segs=5, tile=1.5, cap_top=False)
        # flared Corinthian capital (two stacked tiers) + abacus
        add_cyl_world(scene, cxw[0], cxw[2], Y0 + 15.00, Y0 + 15.52, 0.64, "StoneTrimDE", segs=12, tile=2.0, cap_top=True)
        add_uv_box(scene, pu - 0.86, pu + 0.86, VF - 2.06, VF - 0.68, Y0 + 15.52, Y0 + 16.28, "StoneTrimDE", 2.2)
    # Cycle 2: entablature with architrave + dentil frieze + projecting cornice
    add_uv_box(scene, -11.9, 11.9, VF - 1.75, VF + 0.15, Y0 + 16.25, Y0 + 16.68, "StoneTrimDE", 2.4)
    add_uv_box(scene, -11.85, 11.85, VF - 1.52, VF + 0.15, Y0 + 16.68, Y0 + 17.20, "SandstoneAshDE", 2.4)
    for di in range(24):
        du = -11.5 + (di + 0.5) * (23.0 / 24.0)
        add_uv_box(scene, du - 0.22, du + 0.22, VF - 2.10, VF - 1.45, Y0 + 16.78, Y0 + 17.18, "StoneTrimDE", 1.8)
    add_uv_box(scene, -12.15, 12.15, VF - 2.28, VF + 0.15, Y0 + 17.20, Y0 + 17.68, "StoneTrimDE", 2.4)
    # 5 monumental hall windows (Bel Etage) with deep stone reveals + rich baroque hoods + white mullions
    for cu in (-8.62, -4.30, 0.0, 4.30, 8.62):
        yc = Y0 + 12.05
        # deep stone surround (pilasters, sill, entablature hood, arch pediment)
        add_uv_box(scene, cu - 0.32, cu - 0.14, VF - 0.26, VF + 0.08, yc - 2.65, yc + 2.65, "StoneTrimDE", 2.0)
        add_uv_box(scene, cu + 0.14, cu + 0.32, VF - 0.26, VF + 0.08, yc - 2.65, yc + 2.65, "StoneTrimDE", 2.0)
        add_uv_box(scene, cu - 1.35, cu + 1.35, VF - 0.42, VF + 0.05, yc - 2.88, yc - 2.62, "StoneTrimDE", 2.0)
        add_uv_box(scene, cu - 1.42, cu + 1.42, VF - 0.56, VF + 0.05, yc + 2.58, yc + 2.96, "StoneTrimDE", 2.0)
        add_uv_box(scene, cu - 0.28, cu + 0.28, VF - 0.62, VF - 0.04, yc + 2.86, yc + 3.46, "GoldLeafDE", 1.8)
        add_uv_window(scene, cu, VF, yc, 2.18, 5.18, (0, -1), frame_mat="WhiteFrameDE", face="front")
        # vertical mullions
        for dm in (-0.44, 0.44):
            add_uv_box(scene, cu + dm - 0.05, cu + dm + 0.05, VF - 0.095, VF - 0.04, yc - 2.48, yc + 2.48, "WhiteFrameDE", 1.8)
        for dy in (-1.25, 0.0, 1.25):
            add_uv_box(scene, cu - 1.06, cu + 1.06, VF - 0.095, VF - 0.04, yc + dy - 0.055, yc + dy + 0.055, "WhiteFrameDE", 1.8)
        # decorative balustrade panel at window bottom (balconette)
        add_uv_box(scene, cu - 1.12, cu + 1.12, VF - 0.34, VF - 0.12, yc - 2.58, yc - 2.05, "StoneTrimDE", 1.8)
        # dormerlet / crest above Bel Etage window at attic level
        add_uv_window(scene, cu, VF, Y0 + 19.55, 1.74, 2.05, (0, -1), frame_mat="WhiteFrameDE", face="front")
        add_uv_box(scene, cu - 1.06, cu + 1.06, VF - 0.28, VF + 0.06, Y0 + 18.66, Y0 + 18.84, "StoneTrimDE", 1.8)
        add_uv_box(scene, cu - 1.10, cu + 1.10, VF - 0.36, VF + 0.06, Y0 + 20.60, Y0 + 20.90, "StoneTrimDE", 1.8)
        add_uv_box(scene, cu - 0.20, cu + 0.20, VF - 0.42, VF - 0.04, Y0 + 20.78, Y0 + 21.24, "StoneTrimDE", 1.6)
    # Cycle 5: sculpted draped allegorical statuary silhouettes (flared robe hem, deep vertical drapery folds,
    # billowing cloak, raised arm/book & shield attributes, sculpted head/crown) + winged gilded Victory
    def add_statue(pu, pv, py0, scale=1.0, mat="SandstoneAshDE", variant=0):
        s = scale
        wx_c, _, wz_c = ruv_pt(pu, 0.0, pv)
        # plinth / socle
        add_uv_box(scene, pu - 0.36 * s, pu + 0.36 * s, pv - 0.36 * s, pv + 0.36 * s, py0, py0 + 0.30 * s, "StoneTrimDE", 1.5)
        # flared draped robe skirt (octagonal tapered skirt)
        add_cyl_world(scene, wx_c, wz_c, py0 + 0.28 * s, py0 + 0.92 * s, 0.30 * s, mat, segs=8, tile=1.5, cap_top=False)
        # Cycle 5: deep sculpted drapery folds cascading down front & sides of cloak skirt
        for fold_u, fold_w, f_mat in ((-0.17, 0.085, mat), (0.0, 0.105, "StoneTrimDE"), (0.17, 0.085, mat)):
            add_uv_box(scene, pu + fold_u * s - fold_w * s, pu + fold_u * s + fold_w * s,
                       pv - 0.31 * s, pv - 0.21 * s, py0 + 0.26 * s, py0 + 0.94 * s, f_mat, 1.3)
        # torso & cloak flare
        add_cyl_world(scene, wx_c, wz_c, py0 + 0.90 * s, py0 + 1.40 * s, 0.22 * s, mat, segs=8, tile=1.5, cap_top=True)
        # diagonal billowing mantle sash across torso
        add_uv_box(scene, pu - 0.33 * s, pu + 0.12 * s, pv - 0.25 * s, pv - 0.14 * s,
                   py0 + 0.88 * s, py0 + 1.36 * s, "StoneTrimDE", 1.4)
        # shoulders / mantle
        add_uv_box(scene, pu - 0.34 * s, pu + 0.34 * s, pv - 0.19 * s, pv + 0.19 * s, py0 + 1.16 * s, py0 + 1.40 * s, mat, 1.4)
        # outstretched / raised arms + projecting forearm/hand silhouette
        for sgn in (-1.0, 1.0):
            arm_y = py0 + 1.18 * s if (sgn < 0 or variant % 2 == 0) else py0 + 1.02 * s
            arm_u = pu + sgn * 0.34 * s
            add_uv_box(scene, arm_u - 0.10 * s, arm_u + 0.10 * s, pv - 0.12 * s, pv + 0.12 * s,
                       arm_y, arm_y + 0.52 * s, mat, 1.3)
            # projecting forward forearm/hand toward -v (visible from Ehrenhof approach)
            add_uv_box(scene, arm_u + sgn * 0.05 * s - 0.10 * s, arm_u + sgn * 0.05 * s + 0.10 * s,
                       pv - 0.34 * s, pv - 0.06 * s, arm_y + 0.34 * s, arm_y + 0.52 * s, mat, 1.3)
        # sculpted head + crown/laurel wreath
        add_cyl_world(scene, wx_c, wz_c, py0 + 1.40 * s, py0 + 1.72 * s, 0.16 * s, mat, segs=8, tile=1.2, cap_top=True)
        add_cyl_world(scene, wx_c, wz_c, py0 + 1.72 * s, py0 + 1.86 * s, 0.12 * s, "StoneTrimDE", segs=6, tile=1.1, cap_top=True)
        # heraldic shield / raised open book / sceptre attribute by variant
        if variant % 3 == 0:
            # upright gilt-bronze staff/sceptre with raised hand
            add_uv_box(scene, pu + 0.30 * s, pu + 0.38 * s, pv - 0.14 * s, pv + 0.04 * s,
                       py0 + 0.22 * s, py0 + 1.96 * s, "GoldLeafDE", 1.2)
            add_cyl_world(scene, ruv_pt(pu + 0.34 * s, 0.0, pv - 0.05 * s)[0], ruv_pt(pu + 0.34 * s, 0.0, pv - 0.05 * s)[2],
                          py0 + 1.96 * s, py0 + 2.12 * s, 0.095 * s, "GoldLeafDE", segs=6, tile=1.0, cap_top=True)
        elif variant % 3 == 1:
            # heraldic shield held forward
            add_uv_box(scene, pu - 0.30 * s, pu + 0.30 * s, pv - 0.38 * s, pv - 0.22 * s,
                       py0 + 0.76 * s, py0 + 1.36 * s, "GoldLeafDE", 1.3)
            add_uv_box(scene, pu - 0.18 * s, pu + 0.18 * s, pv - 0.42 * s, pv - 0.34 * s,
                       py0 + 0.86 * s, py0 + 1.26 * s, "FlagRedDE", 1.2)
            add_uv_box(scene, pu - 0.18 * s, pu + 0.18 * s, pv - 0.435 * s, pv - 0.38 * s,
                       py0 + 1.03 * s, py0 + 1.10 * s, "FlagWhiteDE", 1.1)
        else:
            # raised open inscribed tablet/book held at chest + flowing side cloak
            add_uv_box(scene, pu - 0.46 * s, pu - 0.18 * s, pv - 0.34 * s, pv - 0.20 * s,
                       py0 + 0.96 * s, py0 + 1.40 * s, "StoneTrimDE", 1.3)
            add_uv_box(scene, pu + 0.18 * s, pu + 0.46 * s, pv - 0.34 * s, pv - 0.20 * s,
                       py0 + 0.96 * s, py0 + 1.40 * s, "StoneTrimDE", 1.3)
            add_uv_box(scene, pu - 0.36 * s, pu + 0.36 * s, pv + 0.16 * s, pv + 0.30 * s,
                       py0 + 0.34 * s, py0 + 1.34 * s, mat, 1.4)

    # parapet statues over colonnade pedestals (6 colossal figures flanking skyline)
    for si, pu in enumerate(pier_us):
        add_uv_box(scene, pu - 0.46, pu + 0.46, VF - 1.65, VF - 0.95, Y0 + 17.68, Y0 + 19.25, "SandstoneAshDE", 2.0)
        add_uv_box(scene, pu - 0.54, pu + 0.54, VF - 1.72, VF - 0.88, Y0 + 19.25, Y0 + 19.55, "StoneTrimDE", 1.8)
        if si not in (0, 5):
            add_statue(pu, VF - 1.30, Y0 + 19.55, scale=0.98, mat="SandstoneAshDE", variant=si)
    # Cycle 4: flanking skyline statues above main front parapet, grounded SOLIDLY onto attic piers
    # keyed through the balustrade rail into the main cornice, following the actual front wall v(u).
    for si, pu in enumerate((-17.0, -13.0, 13.0, 17.0, -25.0, 25.0, -33.0, 33.0)):
        pv_s = _roof_front_v(pu)
        # solid attic pier rising from cornice top through balustrade to statue socle (no floating!)
        add_uv_box(scene, pu - 0.46, pu + 0.46, pv_s - 0.48, pv_s + 0.12,
                   corn_top + 0.08, corn_top + 1.34, "SandstoneAshDE", 1.8)
        add_uv_box(scene, pu - 0.40, pu + 0.40, pv_s - 0.42, pv_s + 0.06,
                   corn_top + 1.34, corn_top + 1.66, "StoneTrimDE", 1.8)
        add_statue(pu, pv_s - 0.16, corn_top + 1.66, scale=1.02, mat="SandstoneAshDE", variant=si + 1)
    # larger gilded winged Victory / Apollo apex figure atop pediment
    add_uv_box(scene, -0.78, 0.78, VF - 0.82, VF - 0.16, Y0 + 31.88, Y0 + 32.56, "StoneTrimDE", 1.8)
    # Cycle 6: layered gilded wings with 3 stepped feather tiers + inner bronze-gold relief ribs
    for sgn in (-1.0, 1.0):
        w0 = ruv_pt(sgn * 0.18, Y0 + 34.12, VF - 0.45)
        w1 = ruv_pt(sgn * 0.18, Y0 + 35.24, VF - 0.45)
        w2 = ruv_pt(sgn * 1.26, Y0 + 36.08, VF - 0.25)
        w3 = ruv_pt(sgn * 1.02, Y0 + 34.58, VF - 0.28)
        add_quad_world(scene, w0, w1, w2, w3, "GoldLeafDE", 1.5, expected_n=ruv_n(0.0, -1.0))
        add_quad_world(scene, w3, w2, w1, w0, "GoldLeafDE", 1.5, expected_n=ruv_n(0.0, 1.0))
        # 3 layered feather rows (slightly proud overlapping gilded plumes + dark bronze quill grooves)
        for f_i, (t0, t1, y_off, dip) in enumerate(((0.10, 0.44, 0.18, -0.06), (0.42, 0.78, 0.06, -0.02), (0.74, 1.06, -0.04, 0.02))):
            # interpolate outer leading edge w1->w2
            la = ruv_pt(sgn * (0.18 + (1.26 - 0.18) * t0), Y0 + 35.24 + (36.08 - 35.24) * t0 + y_off, VF - 0.40 + 0.20 * t0)
            lb = ruv_pt(sgn * (0.18 + (1.26 - 0.18) * t1), Y0 + 35.24 + (36.08 - 35.24) * t1 + y_off, VF - 0.40 + 0.20 * t1)
            # trailing edge w0->w3 with feather-step dip
            ta = ruv_pt(sgn * (0.18 + (1.02 - 0.18) * t0), Y0 + 34.12 + (34.58 - 34.12) * t0 + y_off + dip, VF - 0.36 + 0.12 * t0)
            tb = ruv_pt(sgn * (0.18 + (1.02 - 0.18) * t1), Y0 + 34.12 + (34.58 - 34.12) * t1 + y_off + dip, VF - 0.36 + 0.12 * t1)
            fm = "GoldLeafDE" if f_i != 1 else "StoneTrimDE"
            add_quad_world(scene, ta, tb, lb, la, fm, 1.4, expected_n=ruv_n(0.0, -1.0))
        # inner sculpted bronze wing-rib arc
        add_uv_box(scene, sgn * 0.82 - 0.14, sgn * 0.82 + 0.14, VF - 0.50, VF - 0.32,
                   Y0 + 34.80, Y0 + 35.68, "PortalGoldDE", 1.2)
    # Cycle 6: stepped gilded drapery ribbon cascades flowing from Victory torso down to socle
    for sgn in (-1.0, 1.0):
        add_uv_box(scene, sgn * 0.42 - 0.22, sgn * 0.42 + 0.22, VF - 0.74, VF - 0.50,
                   Y0 + 32.60, Y0 + 33.75, "GoldLeafDE", 1.3)
        add_uv_box(scene, sgn * 0.56 - 0.16, sgn * 0.56 + 0.16, VF - 0.70, VF - 0.48,
                   Y0 + 32.25, Y0 + 33.20, "PortalGoldDE", 1.2)
    add_statue(0.0, VF - 0.48, Y0 + 32.56, scale=1.36, mat="GoldLeafDE", variant=0)
    # Cycle 6: ornate gilded bronze relief balustrade panels & urn finials between colonnade pedestals
    for bi in range(len(pier_us) - 1):
        u_l, u_r = pier_us[bi], pier_us[bi + 1]
        u_mid = 0.5 * (u_l + u_r)
        # recessed dark bronze balustrade panel with gilded top/bottom rails and central rosette medallion
        add_uv_box(scene, u_l + 0.85, u_r - 0.85, VF - 0.68, VF - 0.52, Y0 + 15.56, Y0 + 15.82, "PortalBronzeDE", 1.5)
        add_uv_box(scene, u_l + 0.85, u_r - 0.85, VF - 0.70, VF - 0.52, Y0 + 16.02, Y0 + 16.14, "GoldLeafDE", 1.4)
        add_cyl_world(scene, ruv_pt(u_mid, 0.0, VF - 0.66)[0], ruv_pt(u_mid, 0.0, VF - 0.66)[2],
                      Y0 + 15.72, Y0 + 15.94, 0.14, "GoldLeafDE", segs=8, tile=1.1, cap_top=True)
    # gilded stone urn finials with flame tips on outer colonnade pedestals
    for pu in (pier_us[0], pier_us[-1]):
        add_cyl_world(scene, ruv_pt(pu, 0.0, VF - 1.30)[0], ruv_pt(pu, 0.0, VF - 1.30)[2],
                      Y0 + 19.55, Y0 + 20.15, 0.24, "StoneTrimDE", segs=8, tile=1.2, cap_top=True)
        add_cyl_world(scene, ruv_pt(pu, 0.0, VF - 1.30)[0], ruv_pt(pu, 0.0, VF - 1.30)[2],
                      Y0 + 20.15, Y0 + 20.52, 0.12, "GoldLeafDE", segs=6, tile=1.0, cap_top=True)

    # monumental triangular pediment gable above central bay (with recessed tympanum, dentil raking cornice, gilded shield)
    gy0 = corn_top
    gx_l, gx_r = -12.15, 12.15
    apex_y = gy0 + 8.4
    wn = ruv_n(0, -1)

    def tri_world(p0, p1, p2, mat, expected_n, tile=2.5):
        loc = [scene.to_local(*p) for p in (p0, p1, p2)]
        en = (expected_n[0], -expected_n[2], expected_n[1])
        e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
        e2 = (loc[2][0] - loc[0][0], loc[2][1] - loc[0][1], loc[2][2] - loc[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        idxs = [scene.mesh.add_vert(*p) for p in loc]
        if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
            idxs = [idxs[0], idxs[2], idxs[1]]
        w = math.hypot(p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]) / tile
        h = math.hypot(p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]) / tile
        uvs = [(0.0, 0.0), (w, 0.0), (w * 0.5, h)]
        scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)

    # outer stepped pediment frame + recessed darker tympanum triangle
    p_l2 = ruv_pt(gx_l, gy0, VF - 0.55)
    p_r2 = ruv_pt(gx_r, gy0, VF - 0.55)
    p_a2 = ruv_pt(0.0, apex_y, VF - 0.55)
    tri_world(p_l2, p_r2, p_a2, "StoneTrimDE", wn, 2.6)
    p_l3 = ruv_pt(gx_l + 1.15, gy0 + 0.55, VF - 0.72)
    p_r3 = ruv_pt(gx_r - 1.15, gy0 + 0.55, VF - 0.72)
    p_a3 = ruv_pt(0.0, apex_y - 1.35, VF - 0.72)
    tri_world(p_l3, p_r3, p_a3, "SandstoneAshDE", wn, 2.4)
    # double raking cornice bars (stepped entablature-like depth)
    for (pa, pb) in ((p_l2, p_a2), (p_r2, p_a2)):
        for dy_o, sh in ((0.0, 0.52), (0.48, 0.44)):
            add_quad_world(scene, pa, pb,
                           (pb[0], pb[1] + sh, pb[2]), (pa[0], pa[1] + sh, pa[2]),
                           "StoneTrimDE" if dy_o == 0.0 else "SandstoneAshDE", 2.4, expected_n=wn)
    # pediment dentil blocks along horizontal & raking cornices
    for di in range(22):
        du = gx_l + 1.0 + (di + 0.5) * ((gx_r - gx_l - 2.0) / 22.0)
        add_uv_box(scene, du - 0.20, du + 0.20, VF - 0.92, VF - 0.42, gy0 + 0.12, gy0 + 0.48, "StoneTrimDE", 1.6)
    # base cornice of pediment
    add_uv_box(scene, gx_l - 0.4, gx_r + 0.4, VF - 1.12, VF - 0.1, gy0 - 0.28, gy0 + 0.24, "StoneTrimDE", 2.2)
    # ornate gilded coat of arms shield + laurel crest in pediment tympanum
    add_uv_box(scene, -1.15, 1.15, VF - 0.96, VF - 0.72, gy0 + 2.55, gy0 + 4.85, "GoldLeafDE", 1.5)
    add_uv_box(scene, -0.78, 0.78, VF - 1.04, VF - 0.92, gy0 + 3.05, gy0 + 4.35, "FlagRedDE", 1.4)
    add_uv_box(scene, -0.20, 0.20, VF - 1.10, VF - 0.98, gy0 + 2.50, gy0 + 4.90, "GoldLeafDE", 1.4)
    add_uv_box(scene, -1.28, 1.28, VF - 1.06, VF - 0.90, gy0 + 3.56, gy0 + 3.84, "GoldLeafDE", 1.4)
    # flanking reclining pediment sculptures (abstract stone masses at pediment corners)
    for su in (-1.0, 1.0):
        add_uv_box(scene, su * 8.4 - 1.1, su * 8.4 + 1.1, VF - 0.95, VF - 0.45, gy0 + 0.22, gy0 + 1.02, "SandstoneAshDE", 1.8)
        add_uv_box(scene, su * 7.6 - 0.55, su * 7.6 + 0.55, VF - 0.92, VF - 0.50, gy0 + 0.85, gy0 + 1.55, "SandstoneAshDE", 1.8)
        add_cyl_world(scene, ruv_pt(su * 7.3, 0.0, VF - 0.68)[0], ruv_pt(su * 7.3, 0.0, VF - 0.68)[2],
                      gy0 + 1.45, gy0 + 1.82, 0.24, "SandstoneAshDE", segs=8, tile=1.2, cap_top=True)
    # pediment body behind (roof gable block filled)
    add_uv_box(scene, -11.6, 11.6, VF - 0.45, 12.6, eave, gy0 + 2.4, "SandstoneDarkDE", 3.0, skip_bottom=True)

    # --- CLOCK TURRET (roof turret / Dachreiter) at u=0, v=5.3 ---
    TU, TV = 0.0, 5.3
    HS = 2.95
    ty0 = Y0 + 23.0
    ty_shaft_top = Y0 + 41.2
    add_uv_box(scene, TU - HS, TU + HS, TV - HS, TV + HS, ty0, ty_shaft_top, "SandstoneAshDE", 2.8)
    # corner pilasters + cornice bands
    for cu in (TU - HS, TU + HS - 0.55):
        for cv in (TV - HS, TV + HS - 0.55):
            add_uv_box(scene, cu, cu + 0.55, cv, cv + 0.55, ty0, ty_shaft_top, "StoneTrimDE", 2.4)
    for by, bh in ((Y0 + 30.5, 0.45), (Y0 + 37.2, 0.45), (Y0 + 40.7, 0.55)):
        add_uv_box(scene, TU - HS - 0.28, TU + HS + 0.28, TV - HS - 0.28, TV + HS + 0.28, by, by + bh, "StoneTrimDE", 2.4)
    # clock faces on all 4 sides at y = Y0 + 38.9
    cy_clk = Y0 + 38.9
    CR = 1.25
    sides = (("front", (0, -1)), ("back", (0, 1)), ("left", (-1, 0)), ("right", (1, 0)))
    for face, (nn_u, nn_v) in sides:
        if face == "front":
            cu0, cv0 = TU, TV - HS
            du_dir, dv_dir = 1.0, 0.0
        elif face == "back":
            cu0, cv0 = TU, TV + HS
            du_dir, dv_dir = -1.0, 0.0
        elif face == "left":
            cu0, cv0 = TU - HS, TV
            du_dir, dv_dir = 0.0, 1.0
        else:
            cu0, cv0 = TU + HS, TV
            du_dir, dv_dir = 0.0, -1.0
        wn2 = ruv_n(nn_u, nn_v)
        # square dark frame + cream dial disc
        def cpt(a, b, outd):  # a along horizontal on face, b up
            uu = cu0 + du_dir * a + nn_u * outd
            vv = cv0 + dv_dir * a + nn_v * outd
            return ruv_pt(uu, cy_clk + b, vv)
        add_quad_world(scene, cpt(-1.42, -1.42, 0.055), cpt(1.42, -1.42, 0.055), cpt(1.42, 1.42, 0.055), cpt(-1.42, 1.42, 0.055),
                       "BronzeFigureDE", 1.5, expected_n=wn2)
        # dial octagon 12-gon
        segs = 12
        rim = []
        inner = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            rim.append(cpt(math.cos(ang) * CR, math.sin(ang) * CR, 0.075))
            inner.append(cpt(math.cos(ang) * (CR - 0.14), math.sin(ang) * (CR - 0.14), 0.085))
        for k in range(segs):
            k2 = (k + 1) % segs
            add_quad_world(scene, rim[k], rim[k2], inner[k2], inner[k], "ClockFaceDE", 1.0, expected_n=wn2)
        # hands
        add_quad_world(scene, cpt(-0.07, -0.75, 0.095), cpt(0.07, -0.75, 0.095), cpt(0.07, 0.72, 0.095), cpt(-0.07, 0.72, 0.095),
                       "BronzeFigureDE", 1.0, expected_n=wn2)
        add_quad_world(scene, cpt(-0.07, -0.08, 0.100), cpt(0.62, -0.08, 0.100), cpt(0.62, 0.08, 0.100), cpt(-0.07, 0.08, 0.100),
                       "BronzeFigureDE", 1.0, expected_n=wn2)
        # small louvre openings below clock
        add_uv_window(scene, cu0 + du_dir * 0 + nn_u * 0, cv0 + dv_dir * 0 + nn_v * 0, Y0 + 32.5, 1.5, 2.4, (nn_u, nn_v),
                      frame_mat="DarkMetalFrameDE",
                      face=("front" if face == "front" else ("back" if face == "back" else ("left" if face == "left" else "right"))))
    # gallery
    add_uv_box(scene, TU - HS - 0.55, TU + HS + 0.55, TV - HS - 0.55, TV + HS + 0.55, ty_shaft_top, ty_shaft_top + 0.42, "StoneTrimDE", 2.2, skip_bottom=False)
    # gallery posts + top rail
    for k in range(-3, 4):
        for (pu, pv) in ((TU + k * (HS + 0.55) / 3.0, TV - HS - 0.42), (TU + k * (HS + 0.55) / 3.0, TV + HS + 0.42),
                         (TU - HS - 0.42, TV + k * (HS + 0.55) / 3.0), (TU + HS + 0.42, TV + k * (HS + 0.55) / 3.0)):
            add_uv_box(scene, pu - 0.09, pu + 0.09, pv - 0.09, pv + 0.09, ty_shaft_top + 0.42, ty_shaft_top + 1.30, "StoneTrimDE", 1.5)
    add_uv_box(scene, TU - HS - 0.55, TU + HS + 0.55, TV - HS - 0.55, TV - HS - 0.34, ty_shaft_top + 1.30, ty_shaft_top + 1.52, "StoneTrimDE", 1.8)
    add_uv_box(scene, TU - HS - 0.55, TU + HS + 0.55, TV + HS + 0.34, TV + HS + 0.55, ty_shaft_top + 1.30, ty_shaft_top + 1.52, "StoneTrimDE", 1.8)
    add_uv_box(scene, TU - HS - 0.55, TU - HS - 0.34, TV - HS - 0.55, TV + HS + 0.55, ty_shaft_top + 1.30, ty_shaft_top + 1.52, "StoneTrimDE", 1.8)
    add_uv_box(scene, TU + HS + 0.34, TU + HS + 0.55, TV - HS - 0.55, TV + HS + 0.55, ty_shaft_top + 1.30, ty_shaft_top + 1.52, "StoneTrimDE", 1.8)
    # copper octagonal steep spire
    sp_y0 = ty_shaft_top + 1.52
    sp_y1 = Y0 + 55.6
    R0 = 3.60
    apex = ruv_pt(TU, sp_y1, TV)
    base_ring = []
    for k in range(8):
        ang = 2.0 * math.pi * (k + 0.5) / 8.0
        base_ring.append(ruv_pt(TU + math.cos(ang) * R0, sp_y0, TV + math.sin(ang) * R0))
    for k in range(8):
        p_a = base_ring[k]
        p_b = base_ring[(k + 1) % 8]
        tri_world(p_a, p_b, apex, "CopperPatinaDE", ruv_n(0.0, 0.0) if False else None, 3.0) if False else None
        # use triangle with upward orientation helper via local check
        l0, l1, l2 = scene.to_local(*p_a), scene.to_local(*p_b), scene.to_local(*apex)
        e1 = (l1[0] - l0[0], l1[1] - l0[1])
        e2 = (l2[0] - l0[0], l2[1] - l0[1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            l1, l2 = l2, l1
        inv = 1.0 / 3.0
        scene.mesh.add_tri_world(l0, l1, l2, "CopperPatinaDE",
                                 uvs=[(l0[0] * inv, l0[1] * inv), (l1[0] * inv, l1[1] * inv), (l2[0] * inv, l2[1] * inv)])
    # spire ribs
    for k in range(8):
        p_a = base_ring[k]
        p_mid = (0.5 * (p_a[0] + apex[0]), 0.5 * (p_a[1] + apex[1]) + 0.25, 0.5 * (p_a[2] + apex[2]))
        # small rib box along lower half
        bx = 0.5 * (p_a[0] + p_mid[0])
        bz = 0.5 * (p_a[2] + p_mid[2])
        add_box_world(scene, bx - 0.09, bx + 0.09, sp_y0, sp_y0 + 5.5, bz - 0.09, bz + 0.09, "CopperRidgeDE", 1.5)
    # lantern
    la_y0, la_y1 = sp_y1, sp_y1 + 3.0
    add_cyl_world(scene, apex[0], apex[2], la_y0, la_y1, 1.55, "SandstoneAshDE", segs=8, tile=2.0, cap_top=False)
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0
        if k % 2 == 0:
            wx = apex[0] + math.cos(ang) * 1.56
            wz = apex[2] + math.sin(ang) * 1.56
            add_quad_world(scene, (wx - 0.30, la_y0 + 0.6, wz - 0.30), (wx + 0.30, la_y0 + 0.6, wz - 0.30),
                           (wx + 0.30, la_y1 - 0.4, wz - 0.30), (wx - 0.30, la_y1 - 0.4, wz - 0.30),
                           "THA7WindowAtlasDE", 1.0, expected_n=ruv_n(math.cos(ang), math.sin(ang)))
    add_cyl_world(scene, apex[0], apex[2], la_y1, la_y1 + 2.2, 1.85, "CopperPatinaDE", segs=8, tile=2.2, cap_top=False)
    add_cyl_world(scene, apex[0], apex[2], la_y1, la_y1 + 1.0, 1.55, "CopperPatinaDE", segs=8, tile=2.2, cap_top=False)
    # finial
    add_cyl_world(scene, apex[0], apex[2], la_y1 + 2.2, la_y1 + 4.4, 0.11, "CopperRidgeDE", segs=6, tile=1.2)
    add_cyl_world(scene, apex[0], apex[2], la_y1 + 3.2, la_y1 + 3.75, 0.28, "GoldLeafDE", segs=8, tile=1.0)
    add_uv_box(scene, TU - 0.07, TU + 0.07, TV - 0.07, TV + 0.07, la_y1 + 3.75, la_y1 + 4.9, "GoldLeafDE", 1.0)
    # cross arm split into left/right halves top-flush with post so corners weld exactly
    add_uv_box(scene, TU - 0.42, TU - 0.07, TV - 0.07, TV + 0.07, la_y1 + 4.55, la_y1 + 4.9, "GoldLeafDE", 1.0)
    add_uv_box(scene, TU + 0.07, TU + 0.42, TV - 0.07, TV + 0.07, la_y1 + 4.55, la_y1 + 4.9, "GoldLeafDE", 1.0)
    # spire base collar box welded to gallery rail and spire base ring
    add_uv_box(scene, TU - 3.50, TU + 3.50, TV - 3.50, TV + 3.50, ty_shaft_top + 1.42, sp_y0 + 0.12, "CopperRidgeDE", 2.2, skip_bottom=False)

    # --- GRAND FREITREPPE ---
    # upper flight 22 steps: v from -10.6 to -3.2, y from Y0+1.26 to Y0+4.65, u +-6.85
    def ground_at_uv(u, v):
        p = ruv_pt(u, 0.0, v)
        return float(scene.fsb.surface_y(p[0], p[2], mode="max_ground"))

    # landing top
    add_uv_box(scene, -7.0, 7.0, -3.2, 0.2, Y0 + 4.20, Y0 + 4.68, "StoneTrimDE", 2.4, skip_bottom=False)
    add_uv_box(scene, -7.0, 7.0, -3.2, 0.2, ground_at_uv(0, -1.5) - 1.4, Y0 + 4.20, "SandstoneRustDE", 2.6)
    # upper 22 steps
    N_UP = 22
    for si in range(N_UP):
        t0 = si / float(N_UP)
        t1 = (si + 1) / float(N_UP)
        vt0 = -10.6 + 7.4 * t0
        vt1 = -10.6 + 7.4 * t1
        yt = Y0 + 1.26 + (4.65 - 1.26) * ((si + 1) / float(N_UP))
        gb = ground_at_uv(0.0, 0.5 * (vt0 + vt1)) - 1.3
        add_uv_box(scene, -6.85, 6.85, vt0, vt1 + 0.02, gb, yt, "DarkBasaltDE" if False else "SandstoneAshDE", 2.4)
    # lower 8 wide steps (Cycle 4: perfectly symmetric around u=0, gently tapering with flight)
    N_LOW = 8
    for si in range(N_LOW):
        t0 = si / float(N_LOW)
        t1 = (si + 1) / float(N_LOW)
        vt0 = -16.3 + 5.7 * t0
        vt1 = -16.3 + 5.7 * t1
        yt = Y0 + 0.10 + (1.26 - 0.10) * ((si + 1) / float(N_LOW))
        hw = 12.6 - si * 0.55
        gb = ground_at_uv(0.0, 0.5 * (vt0 + vt1)) - 1.3
        add_uv_box(scene, -hw, hw, vt0, vt1 + 0.04, gb, yt, "StoneTrimDE" if si == N_LOW - 1 else "SandstoneAshDE", 2.4)
    # cheek walls (sloped via stacked blocks) at u = +-7.25, following upper stairs
    for su in (-1.0, 1.0):
        for seg in range(5):
            v0 = -10.6 + seg * 7.4 / 5.0
            v1 = -10.6 + (seg + 1) * 7.4 / 5.0
            y_top = Y0 + 1.26 + (4.65 - 1.26) * ((seg + 1) / 5.0) + 1.05
            gb = ground_at_uv(su * 7.25, 0.5 * (v0 + v1)) - 1.4
            u_c = su * 7.25
            add_uv_box(scene, u_c - 0.40, u_c + 0.40, v0, v1 + 0.01, gb, y_top, "SandstoneAshDE", 2.2)
            add_uv_box(scene, u_c - 0.48, u_c + 0.48, v0, v1 + 0.01, y_top, y_top + 0.18, "StoneTrimDE", 2.0)
        # lower cheek curbs (low balustrade) beside lower flight, symmetric about u=0
        for seg in range(3):
            v0 = -16.3 + seg * 5.7 / 3.0
            v1 = -16.3 + (seg + 1) * 5.7 / 3.0
            u_c = su * (12.35 - seg * 0.45)
            y_top = Y0 + 0.60 + seg * 0.26 + 0.95
            gb = ground_at_uv(u_c, 0.5 * (v0 + v1)) - 1.2
            add_uv_box(scene, u_c - 0.35, u_c + 0.35, v0, v1 + 0.01, gb, y_top, "SandstoneAshDE", 2.2)
            add_uv_box(scene, u_c - 0.43, u_c + 0.43, v0, v1 + 0.01, y_top, y_top + 0.16, "StoneTrimDE", 2.0)

    # --- Cycle 4: TWIN SCULPTED GILDED HESSIAN LIONS on symmetric sandstone pedestals beside lower flight ---
    # Position uv (+-12.55, -14.7): grounded deep into local terrain, flanking the widened lower staircase.
    def add_hessian_lion(scene, su, pu_l, pv_l):
        """Recumbent gilded Hessian lion on stepped sandstone plinth, facing NW (-v) toward the plaza.
        su=+1 / -1 mirrors geometry symmetrically across u=0 (both lions face straight out to -v)."""
        wx_c, wz_c = ruv_pt(pu_l, 0.0, pv_l)[0], ruv_pt(pu_l, 0.0, pv_l)[2]
        gy = ground_at_uv(pu_l, pv_l)
        y_base = gy - 1.0
        # 1) broad stepped dark-granite base + moulded sandstone pedestal shaft + cap
        add_uv_box(scene, pu_l - 1.04, pu_l + 1.04, pv_l - 1.10, pv_l + 1.10, y_base, gy + 0.38, "DarkBasaltDE", 2.0)
        add_uv_box(scene, pu_l - 0.88, pu_l + 0.88, pv_l - 0.94, pv_l + 0.94, gy + 0.38, gy + 1.72, "SandstoneAshDE", 2.0)
        # recessed carved panel on each side of pedestal
        for sgn_p in (-1.0, 1.0):
            add_uv_box(scene, pu_l + sgn_p * 0.88, pu_l + sgn_p * 0.93, pv_l - 0.62, pv_l + 0.62,
                       gy + 0.62, gy + 1.46, "SandstoneDarkDE", 1.8)
            add_uv_box(scene, pu_l - 0.62, pu_l + 0.62, pv_l + sgn_p * 0.94, pv_l + sgn_p * 0.99,
                       gy + 0.62, gy + 1.46, "SandstoneDarkDE", 1.8)
        # moulded cap: lower torus + wide stone abacus slab
        add_uv_box(scene, pu_l - 0.98, pu_l + 0.98, pv_l - 1.04, pv_l + 1.04, gy + 1.72, gy + 1.88, "StoneTrimDE", 1.8)
        add_uv_box(scene, pu_l - 1.06, pu_l + 1.06, pv_l - 1.14, pv_l + 1.14, gy + 1.88, gy + 2.12, "StoneTrimDE", 2.0)
        ly = gy + 2.12

        def lpt(du, dv):
            wx, _, wz = ruv_pt(pu_l + su * du, 0.0, pv_l + dv)
            return wx, wz

        # 2) recumbent lion massing, elongated along v (body rear +v, chest/head forward -v)
        # hind haunches (rounded rump + folded thigh)
        hx, hz = lpt(0.02, 0.50)
        add_cyl_world(scene, hx, hz, ly - 0.02, ly + 0.82, 0.48, "GoldLeafDE", segs=10, tile=1.5, cap_top=True)
        add_uv_box(scene, pu_l - 0.40, pu_l + 0.40, pv_l + 0.10, pv_l + 0.72, ly + 0.10, ly + 0.94, "GoldLeafDE", 1.4)
        # long recumbent ribcage/barrel (tapers toward chest)
        bx, bz = lpt(0.0, 0.05)
        add_cyl_world(scene, bx, bz, ly + 0.06, ly + 0.86, 0.00, "GoldLeafDE", segs=6, tile=1.4, cap_top=False) if False else None
        add_uv_box(scene, pu_l - 0.39, pu_l + 0.39, pv_l - 0.45, pv_l + 0.46, ly + 0.12, ly + 0.92, "GoldLeafDE", 1.4)
        # raised chest & forequarters sloping up toward front
        add_uv_box(scene, pu_l - 0.36, pu_l + 0.36, pv_l - 0.82, pv_l - 0.34, ly + 0.16, ly + 1.08, "GoldLeafDE", 1.4)
        # outstretched front forelegs & paws forward on the plinth toward plaza (-v)
        for sgn_leg in (-1.0, 1.0):
            ux0 = pu_l + sgn_leg * 0.20 * su
            ux1 = pu_l + sgn_leg * 0.36 * su
            add_uv_box(scene, min(ux0, ux1) - 0.13, max(ux0, ux1) + 0.13, pv_l - 1.16, pv_l - 0.62,
                       ly + 0.0, ly + 0.40, "GoldLeafDE", 1.4)
            # paw toes
            add_uv_box(scene, min(ux0, ux1) - 0.15, max(ux0, ux1) + 0.15, pv_l - 1.24, pv_l - 1.02,
                       ly + 0.0, ly + 0.30, "GoldLeafDE", 1.3)
        # folded hind paw peeking beside haunch
        add_uv_box(scene, pu_l + su * 0.30 - 0.16, pu_l + su * 0.30 + 0.16, pv_l + 0.12, pv_l + 0.58,
                   ly + 0.0, ly + 0.30, "GoldLeafDE", 1.3)
        # thick layered mane ruff (octagonal drum collar tilted forward over chest)
        mx, mz = lpt(0.0, -0.78)
        add_cyl_world(scene, mx, mz, ly + 0.74, ly + 1.38, 0.46, "GoldLeafDE", segs=10, tile=1.4, cap_top=True)
        # sculpted head: neck/skull + protruding muzzle/snout + brow + small rounded ears
        hdx, hdz = lpt(0.0, -1.02)
        add_uv_box(scene, pu_l - 0.29, pu_l + 0.29, pv_l - 1.14, pv_l - 0.78, ly + 0.94, ly + 1.52, "GoldLeafDE", 1.3)
        # protruding snout/muzzle toward -v
        add_uv_box(scene, pu_l - 0.19, pu_l + 0.19, pv_l - 1.30, pv_l - 1.10, ly + 1.02, ly + 1.36, "GoldLeafDE", 1.3)
        # lower jaw / chin
        add_uv_box(scene, pu_l - 0.15, pu_l + 0.15, pv_l - 1.26, pv_l - 1.06, ly + 0.90, ly + 1.04, "GoldLeafDE", 1.3)
        # brow ridge + two ears on top of head
        add_uv_box(scene, pu_l - 0.26, pu_l + 0.26, pv_l - 1.10, pv_l - 0.92, ly + 1.44, ly + 1.58, "GoldLeafDE", 1.2)
        for sgn_ear in (-1.0, 1.0):
            ex, ez = lpt(sgn_ear * 0.22, -0.92)
            add_cyl_world(scene, ex, ez, ly + 1.52, ly + 1.74, 0.11, "GoldLeafDE", segs=6, tile=1.1, cap_top=True)
        # curved tail curling up along outer hind thigh and touching plinth top
        tx0, tz0 = lpt(0.40, 0.62)
        add_cyl_world(scene, tx0, tz0, ly + 0.20, ly + 0.92, 0.085, "GoldLeafDE", segs=6, tile=1.2, cap_top=True)
        tx1, tz1 = lpt(0.32, 0.86)
        add_cyl_world(scene, tx1, tz1, ly + 0.0, ly + 0.56, 0.075, "GoldLeafDE", segs=6, tile=1.2, cap_top=True)
        # heraldic Hessian shield (gold lion rampant field with striped red/white bar) upright against chest/foreleg
        add_uv_box(scene, pu_l - 0.46, pu_l + 0.46, pv_l - 0.72, pv_l - 0.56, ly + 0.34, ly + 1.02, "GoldLeafDE", 1.4)
        add_uv_box(scene, pu_l - 0.34, pu_l + 0.34, pv_l - 0.77, pv_l - 0.70, ly + 0.48, ly + 0.92, "FlagRedDE", 1.2)
        add_uv_box(scene, pu_l - 0.34, pu_l + 0.34, pv_l - 0.78, pv_l - 0.71, ly + 0.67, ly + 0.74, "FlagWhiteDE", 1.2)
        # small carved stone corner newel posts welded to pedestal base beside stairs
        for sgn_n in (-1.0, 1.0):
            nx_u = pu_l + su * sgn_n * 1.16
            add_uv_box(scene, nx_u - 0.19, nx_u + 0.19, pv_l + 1.04, pv_l + 1.42, y_base, gy + 1.28, "SandstoneAshDE", 1.8)
            add_uv_box(scene, nx_u - 0.25, nx_u + 0.25, pv_l + 0.98, pv_l + 1.48, gy + 1.28, gy + 1.44, "StoneTrimDE", 1.8)
            add_cyl_world(scene, ruv_pt(nx_u, 0.0, pv_l + 1.23)[0], ruv_pt(nx_u, 0.0, pv_l + 1.23)[2],
                          gy + 1.44, gy + 1.86, 0.17, "StoneTrimDE", segs=8, tile=1.2, cap_top=True)

    for su in (-1.0, 1.0):
        add_hessian_lion(scene, su, su * 12.55, -14.7)

    # --- FORECOURT PAVING (Cycle 4: refined conformal grid + circular hole for compass mosaic) ---
    def in_rath_poly_uv(u, v):
        # convert uv->world->poly test (cheap enough for grid)
        p = ruv_pt(u, 0.0, v)
        return point_in_poly(p[0], p[2], poly)

    du, dv = 2.0, 1.75
    v_pav0 = -25.5
    u_vals = [(-40.0 + i * du) for i in range(int((44.0 + 40.0) / du) + 1)]
    v_vals = [(v_pav0 + j * dv) for j in range(int((0.72 - v_pav0) / dv) + 1)]
    fsb = scene.fsb
    node_idx = {}
    node_y = {}
    inv_uv = 1.0 / 3.2
    comp_u, comp_v, comp_r_hole = 0.0, -20.5, 3.55

    # pre-sample ALL grid nodes so _ehren_paving_y can interpolate anywhere (including hole interior)
    for i_ in range(len(u_vals)):
        for j_ in range(len(v_vals)):
            p_ = ruv_pt(u_vals[i_], 0.0, v_vals[j_])
            node_y[(i_, j_)] = float(fsb.surface_y(p_[0], p_[2], mode="max_ground")) + 0.035

    def node(i, j):
        key = (i, j)
        if key in node_idx:
            return node_idx[key]
        p = ruv_pt(u_vals[i], 0.0, v_vals[j])
        gy = node_y[(i, j)]
        loc = scene.to_local(p[0], gy, p[2])
        idx = scene.mesh.add_vert(*loc)
        node_idx[key] = idx
        return idx

    for i in range(len(u_vals) - 1):
        for j in range(len(v_vals) - 1):
            uc = 0.5 * (u_vals[i] + u_vals[i + 1])
            vc = 0.5 * (v_vals[j] + v_vals[j + 1])
            if in_rath_poly_uv(uc, vc):
                continue
            # cut clean circular hole under the compass mosaic so the raised mosaic owns its disc with zero z-fighting
            if math.hypot(uc - comp_u, vc - comp_v) < comp_r_hole:
                continue
            i00 = node(i, j)
            i10 = node(i + 1, j)
            i11 = node(i + 1, j + 1)
            i01 = node(i, j + 1)
            # ensure upward normal: local XY orientation of quad (u,+ => ?, v+ => ?) -> use computed cross & swap
            l00 = scene.mesh.verts[i00]
            l10 = scene.mesh.verts[i10]
            l01 = scene.mesh.verts[i01]
            e1 = (l10[0] - l00[0], l10[1] - l00[1])
            e2 = (l01[0] - l00[0], l01[1] - l00[1])
            idxs = [i00, i10, i11, i01]
            uvs = [((u_vals[i]) * inv_uv, (v_vals[j]) * inv_uv), ((u_vals[i + 1]) * inv_uv, (v_vals[j]) * inv_uv),
                   ((u_vals[i + 1]) * inv_uv, (v_vals[j + 1]) * inv_uv), ((u_vals[i]) * inv_uv, (v_vals[j + 1]) * inv_uv)]
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                idxs = [i00, i01, i11, i10]
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
            matp = "block_warm_de" if (abs((i * 7 + j * 3) % 5) != 0) else "granite_de"
            scene.mesh.add_face(idxs, matp, uvs=uvs, smooth=False)
    # expose exact paving grid to compass builder for conforming elevation
    scene._ehren_paving = (u_vals, v_vals, node_y)

    # --- ASCHROTTBRUNNEN at uv(-24.3, -10.1) ---
    fu, fv = -24.3, -10.1
    gp = ruv_pt(fu, 0.0, fv)
    fgy = float(fsb.surface_y(gp[0], gp[2], mode="max_ground"))
    # long dark granite basin (11.5 x 3.0 m, long axis along u)
    HU, HV = 6.0, 1.75
    wall_w = 0.42
    base_y = fgy - 0.8
    # basin walls (4 boxes rising above ground)
    add_uv_box(scene, fu - HU, fu + HU, fv - HV, fv - HV + wall_w, base_y, fgy + 0.46, "DarkBasaltDE", 1.8)
    add_uv_box(scene, fu - HU, fu + HU, fv + HV - wall_w, fv + HV, base_y, fgy + 0.46, "DarkBasaltDE", 1.8)
    add_uv_box(scene, fu - HU, fu - HU + wall_w, fv - HV + wall_w, fv + HV - wall_w, base_y, fgy + 0.46, "DarkBasaltDE", 1.8)
    add_uv_box(scene, fu + HU - wall_w, fu + HU, fv - HV + wall_w, fv + HV - wall_w, base_y, fgy + 0.46, "DarkBasaltDE", 1.8)
    # water mirror
    add_uv_box(scene, fu - HU + wall_w, fu + HU - wall_w, fv - HV + wall_w, fv + HV - wall_w, base_y, fgy + 0.30, "FountainWaterDE", 1.5, skip_bottom=True)
    # bronze memorial stele at SW end + sculptural group
    add_uv_box(scene, fu - HU + 0.55, fu - HU + 1.35, fv - 1.05, fv + 1.05, fgy + 0.30, fgy + 3.55, "BronzeFigureDE", 1.6)
    add_uv_box(scene, fu - HU + 0.58, fu - HU + 1.32, fv - 0.85, fv + 0.85, fgy + 3.55, fgy + 4.15, "BronzeFigureDE", 1.4)
    # central sculpture pedestal & abstract bronze figure
    add_uv_box(scene, fu + 0.3, fu + 1.7, fv - 0.55, fv + 0.55, fgy + 0.30, fgy + 1.05, "DarkBasaltDE", 1.6)
    add_uv_box(scene, fu + 0.62, fu + 1.38, fv - 0.32, fv + 0.32, fgy + 1.05, fgy + 2.55, "BronzeFigureDE", 1.4)
    add_cyl_world(scene, ruv_pt(fu + 1.0, 0.0, fv)[0], ruv_pt(fu + 1.0, 0.0, fv)[2], fgy + 2.55, fgy + 3.05, 0.24, "BronzeFigureDE", segs=8, tile=1.2)
    # small water jets (thin light cylinders)
    for j_i, (ju, jv) in enumerate(((0.9, -0.7), (0.9, 0.7), (2.2, 0.0), (-0.6, 0.0))):
        jp = ruv_pt(fu + ju, 0.0, fv + jv)
        add_cyl_world(scene, jp[0], jp[2], fgy + 0.30, fgy + 1.15, 0.035, "FlagWhiteDE", segs=5, tile=1.0, cap_top=True)

    # --- HENSCHELBRUNNEN at uv(25.9, -10.2) ---
    hu, hv = 25.9, -10.2
    hp = ruv_pt(hu, 0.0, hv)
    hgy = float(fsb.surface_y(hp[0], hp[2], mode="max_ground"))
    HB = hgy - 0.7
    add_cyl_world(scene, hp[0], hp[2], HB, hgy + 0.55, 2.75, "StoneTrimDE", segs=8, tile=2.2, cap_top=False)
    add_cyl_world(scene, hp[0], hp[2], HB, hgy + 0.40, 2.45, "FountainWaterDE", segs=8, tile=1.5, cap_top=True)
    add_cyl_world(scene, hp[0], hp[2], hgy + 0.35, hgy + 2.55, 0.52, "SandstoneAshDE", segs=8, tile=1.8)
    add_cyl_world(scene, hp[0], hp[2], hgy + 2.55, hgy + 3.45, 0.42, "BronzeFigureDE", segs=8, tile=1.4)
    add_cyl_world(scene, hp[0], hp[2], hgy + 3.45, hgy + 4.05, 0.22, "BronzeFigureDE", segs=8, tile=1.2)

    # --- stone benches near Aschrottbrunnen (OSM 4 benches + S forecourt bench) ---
    for (bx, bz) in ((6313.46, -6639.5), (6319.18, -6655.34), (6314.41, -6659.37), (6307.62, -6655.28), (6325.55, -6696.86)):
        bx, bz = safe_spot(scene, bx, bz, pad=0.6, max_r=4.0)
        gy = float(fsb.surface_y(bx, bz, mode="max_ground"))
        # oriented along u axis
        dx, dz = bx - RA_X, bz - RA_Z
        bu = (dx - dz) * S2
        bv = (dx + dz) * S2
        add_uv_box(scene, bu - 1.15, bu + 1.15, bv - 0.26, bv + 0.26, gy - 0.25, gy + 0.47, "BenchStoneDE", 1.5, skip_bottom=False)

    # --- ceremony flagpoles on NE forecourt ---
    for k, (pu, pv) in enumerate(((19.5, -11.5), (22.5, -12.8), (31.5, -13.0))):
        wp = ruv_pt(pu, 0.0, pv)
        wx, wz = safe_spot(scene, wp[0], wp[2], pad=0.8, max_r=4.0)
        gy = float(fsb.surface_y(wx, wz, mode="max_ground"))
        add_cyl_world(scene, wx, wz, gy - 0.4, gy + 0.35, 0.26, "StoneTrimDE", segs=8, tile=1.4)
        add_cyl_world(scene, wx, wz, gy + 0.35, gy + 9.6, 0.075, "FlagWhiteDE", segs=8, tile=1.2)
        add_cyl_world(scene, wx, wz, gy + 9.6, gy + 9.95, 0.11, "GoldLeafDE", segs=6, tile=1.0)
        # small flag (red/white) hanging from pole
        add_box_world(scene, wx + 0.06, wx + 1.65, gy + 8.2, gy + 9.35, wz - 0.02, wz + 0.02, "FlagRedDE", 1.2, skip_bottom=False)
        add_box_world(scene, wx + 0.06, wx + 1.65, gy + 8.78, gy + 8.18 + 0.62, wz - 0.025, wz + 0.025, "FlagWhiteDE", 1.2, skip_bottom=False)

    # --- forecourt lamp posts (custom simple) + trees ---
    lamp_spots = [(-34.0, -20.0), (-14.0, -22.0), (14.0, -22.0), (34.0, -20.0), (-36.0, -4.0), (36.0, -6.0)]
    for (pu, pv) in lamp_spots:
        wp = ruv_pt(pu, 0.0, pv)
        wx, wz = safe_spot(scene, wp[0], wp[2], pad=0.8, max_r=4.0)
        add_street_lamp(scene, wx, wz, min_dedup_m=10.5)

    # Cycle 4: all previously registered forecourt native trees (uv (-32,-20.5), (-16.5,-21.5),
    # (16,-21), (30,-20), (36.5,-1), plus old (6326,-6656)/(6326,-6664) right on the stairs) are
    # relocated OUT of the entire Ehrenhof clear zone (world x 6288..6376, z -6712..-6624) to
    # validated asphalt-free, building-free perimeter spots flanking the west/southwest side.
    tree_spots_w = [(6287.0, -6652.0), (6279.0, -6653.0), (6286.0, -6643.0),
                    (6284.0, -6692.0), (6286.0, -6700.0), (6272.0, -6684.0)]
    for k, (wx, wz) in enumerate(tree_spots_w):
        if (not scene.is_asphalt(wx, wz)) and (not in_any_building(wx, wz, pad=1.0)):
            sp_t = "oak" if k % 3 == 2 else "linden"
            ent_t = scene.register_tree(f"{scene.name}_tree_{k + 1:02d}", wx, wz, species=sp_t,
                                        scale=0.86 + 0.04 * (k % 3), yaw_deg=(k * 67.0) % 360.0, y_offset=-0.06)
            ent_t["species"] = sp_t
            add_tree_pit(scene, wx, wz, size=1.5)
    print("  [Rathaus trees] relocated 6 perimeter trees; ZERO trees inside Ehrenhof clear box x[6288..6376] z[-6712..-6624]")


# ---------------------------------------------------------------------------
# HERO 2: Karlskirche (baroque oval church)
# ---------------------------------------------------------------------------

def build_karlskirche(scene, center_xz):
    """Cycle 2 bespoke baroque Karlskirche: smooth 40-seg oval drum with arched recessed windows,
    scrolled volute buttresses, prominent NW columned portico tied into the drum & roof, stone portals,
    copper-patina ribbed dome + lantern + gilded cross along NW-SE major axis."""
    cx, cz = center_xz
    fsb = scene.fsb
    gs = []
    for k in range(24):
        ang = 2.0 * math.pi * k / 24.0
        gs.append(float(fsb.surface_y(cx + 16.0 * math.cos(ang), cz + 14.0 * math.sin(ang), mode="max_ground")))
    gs.append(float(fsb.surface_y(cx, cz, mode="max_ground")))
    gmin = min(gs)
    gmax = max(gs)
    y_base = gmin - 2.0
    # Major axis NW-SE: e1 = (-S2, -S2) (NW), minor e2 = (S2, -S2)
    ax_maj = (-S2, -S2)
    ax_min = (S2, -S2)

    def ept(th, a, b):
        c, s = math.cos(th), math.sin(th)
        x = cx + ax_maj[0] * a * c + ax_min[0] * b * s
        z = cz + ax_maj[1] * a * c + ax_min[1] * b * s
        return x, z

    def enrm(th, a, b):
        # outward normal of ellipse at parameter th: grad((x/a)^2+(y/b)^2) mapped to basis
        c, s = math.cos(th), math.sin(th)
        nx = ax_maj[0] * (c / a) + ax_min[0] * (s / b)
        nz = ax_maj[1] * (c / a) + ax_min[1] * (s / b)
        L = math.hypot(nx, nz) or 1.0
        return nx / L, nz / L

    SEG = 40
    EA, EB = 15.6, 11.3
    eave = gmax + 15.0
    plinth_top = gmin + 3.0
    belt_y = gmin + 8.6
    # --- smooth 40-segment oval drum wall ---
    for k in range(SEG):
        t0 = 2.0 * math.pi * k / SEG
        t1 = 2.0 * math.pi * (k + 1) / SEG
        x0, z0 = ept(t0, EA, EB)
        x1, z1 = ept(t1, EA, EB)
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        # outward normal of chord
        nx, nz = dz / L, -dx / L
        mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        if (mx - cx) * nx + (mz - cz) * nz < 0.0:
            nx, nz = -nx, -nz
        # smooth shading across drum segments: use add_quad_world with smooth=True via emission helper
        a = (x0, z0)
        b = (x1, z1)
        # rusticated stone plinth base
        emit_wall_quad(scene, a, b, y_base, plinth_top, (nx, nz), 0.05, "KarlTrimDE", 2.4)
        # upper cream drum wall (smooth normals)
        _emit_smooth_curved_quad(scene, a, b, plinth_top, belt_y, (nx, nz), 0.0, "KarlStoneDE", 2.6, t0, t1)
        _emit_smooth_curved_quad(scene, a, b, belt_y, eave, (nx, nz), 0.0, "KarlStoneDE", 2.6, t0, t1)
        # strong string course belt at belt_y + base moulding at plinth_top
        emit_wall_quad(scene, a, b, plinth_top - 0.10, plinth_top + 0.30, (nx, nz), 0.14, "KarlTrimDE", 2.2)
        emit_wall_quad(scene, a, b, belt_y, belt_y + 0.34, (nx, nz), 0.18, "KarlTrimDE", 2.2)
        # stepped main entablature + cornice ring (Cycle 3: deeper shadow soffit beneath overhang)
        emit_wall_quad(scene, a, b, eave - 1.05, eave - 0.85, (nx, nz), -0.02, "SandstoneDarkDE", 2.0)
        emit_wall_quad(scene, a, b, eave - 0.85, eave - 0.35, (nx, nz), 0.15, "KarlTrimDE", 2.2)
        emit_wall_quad(scene, a, b, eave - 0.35, eave + 0.12, (nx, nz), 0.30, "KarlTrimDE", 2.4)
        emit_wall_quad(scene, a, b, eave + 0.12, eave + 0.55, (nx, nz), 0.52, "KarlTrimDE", 2.4)
        emit_wall_quad(scene, a, b, eave + 0.45, eave + 0.55, (nx, nz), 0.55, "SandstoneDarkDE", 2.0)
        # dentil blocks under cornice ring on every segment
        emit_wall_quad(scene, (x0 + nx * 0.24, z0 + nz * 0.24), (x1 + nx * 0.24, z1 + nz * 0.24),
                       eave - 0.68, eave - 0.38, (nx, nz), -0.02, "KarlTrimDE", 1.6)
        # paired pilasters on even segments (k % 2 == 0) between windows
        if k % 2 == 0:
            emit_wall_quad(scene, a, b, plinth_top + 0.30, belt_y - 0.05, (nx, nz), 0.17, "KarlTrimDE", 2.2)
            emit_wall_quad(scene, a, b, belt_y + 0.34, eave - 0.85, (nx, nz), 0.17, "KarlTrimDE", 2.2)
            # pilaster capital block at top of each tier
            emit_wall_quad(scene, a, b, belt_y - 0.32, belt_y - 0.02, (nx, nz), 0.23, "KarlTrimDE", 2.0)
            emit_wall_quad(scene, a, b, eave - 1.12, eave - 0.85, (nx, nz), 0.24, "KarlTrimDE", 2.0)
        # tall arched recessed windows on odd segments (16 around oval)
        if k % 2 == 1:
            tm = 2.0 * math.pi * (k + 0.5) / SEG
            wm = ept(tm, EA, EB)
            nw = enrm(tm, EA, EB)
            # recessed arched window (square lower + semicircular arched head via 6-seg fan)
            _add_arched_oval_window(scene, a, b, (nx, nz), 0.5 * L, gmin + 5.8, 1.42, 3.15, nw)
            _add_arched_oval_window(scene, a, b, (nx, nz), 0.5 * L, gmin + 11.4, 1.30, 2.55, nw, with_oculus=True)
            # sculpted stone window hood + keystone above upper tier
            uc = 0.5 * L
            def wpt(du, yy, outd):
                return (a[0] + dx / L * du + nx * outd, yy, a[1] + dz / L * du + nz * outd)
            for (yc, hw_, kh_) in ((gmin + 5.8 + 2.05, 0.92, 0.32), (gmin + 11.4 + 1.65, 0.86, 0.28)):
                add_quad_world(scene, wpt(uc - hw_, yc, 0.075), wpt(uc + hw_, yc, 0.075),
                               wpt(uc + hw_, yc + kh_, 0.16), wpt(uc - hw_, yc + kh_, 0.16),
                               "KarlTrimDE", 1.8, expected_n=(nx, 0.0, nz))
                add_quad_world(scene, wpt(uc - 0.18, yc - 0.08, 0.085), wpt(uc + 0.18, yc - 0.08, 0.085),
                               wpt(uc + 0.24, yc + kh_ + 0.30, 0.20), wpt(uc - 0.24, yc + kh_ + 0.30, 0.20),
                               "KarlTrimDE", 1.8, expected_n=(nx, 0.0, nz))
                # stone sill
                add_quad_world(scene, wpt(uc - hw_ - 0.10, yc - kh_ - 0.26, 0.09), wpt(uc + hw_ + 0.10, yc - kh_ - 0.26, 0.09),
                               wpt(uc + hw_ + 0.10, yc - kh_ - 0.14, 0.22), wpt(uc - hw_ - 0.10, yc - kh_ - 0.14, 0.22),
                               "KarlTrimDE", 1.8, expected_n=(nx, 0.0, nz))
    # --- scrolled volute buttresses at 4 diagonal points around the oval ---
    for vth in (math.pi * 0.25, math.pi * 0.75, math.pi * 1.25, math.pi * 1.75):
        # skip NW portal axis & SE axis
        wm = ept(vth, EA, EB)
        n = enrm(vth, EA, EB)
        t = (-n[1], n[0])
        # volute shaft rising beside oval & curling into scrolled S-scroll bracket
        bx = wm[0] + n[0] * 0.55
        bz = wm[1] + n[1] * 0.55
        add_box_world(scene, min(bx - 0.55, bx + 0.55), max(bx - 0.55, bx + 0.55), gmin - 0.8, eave - 2.4,
                      min(bz - 0.55, bz + 0.55), max(bz - 0.55, bz + 0.55), "KarlTrimDE", 2.2)
        # scrolled volute discs (upper & lower curl) - stacked octagonal drums projecting outward
        for (yy, rr) in ((eave - 2.2, 0.85), (eave - 1.35, 0.68), (eave - 0.65, 0.48), (gmin + 8.6, 0.72)):
            add_cyl_world(scene, bx + n[0] * 0.42, bz + n[1] * 0.42, yy - 0.28, yy + 0.28, rr, "KarlTrimDE", segs=12, tile=2.0, cap_top=True)
            add_cyl_world(scene, bx + n[0] * 0.52, bz + n[1] * 0.52, yy - 0.16, yy + 0.16, rr * 0.62, "KarlStoneDE", segs=10, tile=1.8, cap_top=True)
    # --- stone portals on NW and SE axes at ground level (below portico / rear) ---
    # Cycle 3: sculpted baroque portal pediments (broken segmental/triangular hoods + gilded cross + steps)
    for (pt_axis, label) in ((1.0, "NW"), (-1.0, "SE")):
        px_ = cx + ax_maj[0] * (EA - 0.2) * pt_axis
        pz_ = cz + ax_maj[1] * (EA - 0.2 if False else EA - 0.2) * pt_axis
        pdx, pdz = ax_maj[0] * pt_axis, ax_maj[1] * pt_axis
        ptx, ptz = -pdz, pdx
        gy = float(fsb.surface_y(px_, pz_, mode="max_ground"))
        # portal stone frame + 2 pilasters + entablature + pediment + oak door
        for sgn in (-1.0, 1.0):
            fx = px_ + ptx * sgn * 1.35 + pdx * 0.32
            fz = pz_ + ptz * sgn * 1.35 + pdz * 0.32
            # stepped plinth + fluted pilaster + capital
            add_box_world(scene, fx - 0.46, fx + 0.46, gy - 0.45, gy + 0.48, fz - 0.46, fz + 0.46, "KarlTrimDE", 1.8)
            add_cyl_world(scene, fx, fz, gy - 0.5, gy + 5.1, 0.34, "KarlTrimDE", segs=12, tile=2.0, cap_top=True)
            add_cyl_world(scene, fx, fz, gy + 4.7, gy + 5.15, 0.44, "KarlTrimDE", segs=12, tile=1.8, cap_top=True)
        # stone entrance step
        add_box_world(scene, px_ - 1.65, px_ + 1.65, gy - 0.35, gy + 0.16, pz_ - 1.65, pz_ + 1.65, "KarlTrimDE", 1.8)
        door_pts = [(px_ + ptx * (-1.05) + pdx * 0.20, gy, pz_ + ptz * (-1.05) + pdz * 0.20),
                    (px_ + ptx * (1.05) + pdx * 0.20, gy, pz_ + ptz * (1.05) + pdz * 0.20),
                    (px_ + ptx * (1.05) + pdx * 0.20, gy + 3.85, pz_ + ptz * (1.05) + pdz * 0.20),
                    (px_ + ptx * (-1.05) + pdx * 0.20, gy + 3.85, pz_ + ptz * (-1.05) + pdz * 0.20)]
        add_quad_world(scene, door_pts[0], door_pts[1], door_pts[2], door_pts[3], "PortalBronzeDE", 1.6, expected_n=(pdx, 0.0, pdz))
        # gilded door mullion & transom
        add_box_world(scene, px_ - 0.06, px_ + 0.06, gy + 0.05, gy + 3.80, pz_ - 0.06, pz_ + 0.06, "GoldLeafDE", 1.4)
        # portal entablature lintel
        ob = [(px_ + ptx * (-1.75) + pdx * 0.16, gy + 5.05, pz_ + ptz * (-1.75) + pdz * 0.16),
              (px_ + ptx * (1.75) + pdx * 0.16, gy + 5.05, pz_ + ptz * (1.75) + pdz * 0.16),
              (px_ + ptx * (1.75) + pdx * 0.55, gy + 5.62, pz_ + ptz * (1.75) + pdz * 0.55),
              (px_ + ptx * (-1.75) + pdx * 0.55, gy + 5.62, pz_ + ptz * (-1.75) + pdz * 0.55)]
        add_quad_world(scene, ob[0], ob[1], ob[2], ob[3], "KarlTrimDE", 2.0, expected_n=(pdx, 0.0, pdz))
        # Cycle 3: true sculpted triangular pediment (raking cornice bars + recessed tympanum + gilded cross)
        ped_y = gy + 5.68
        sl = (px_ + ptx * (-1.82) + pdx * 0.52, ped_y, pz_ + ptz * (-1.82) + pdz * 0.52)
        sr = (px_ + ptx * (1.82) + pdx * 0.52, ped_y, pz_ + ptz * (1.82) + pdz * 0.52)
        ap = (px_ + pdx * 0.52, ped_y + 1.65, pz_ + pdz * 0.52)
        # front tympanum triangle (properly oriented)
        l_sl, l_sr, l_ap = scene.to_local(*sl), scene.to_local(*sr), scene.to_local(*ap)
        _e1 = (l_sr[0] - l_sl[0], l_sr[1] - l_sl[1], l_sr[2] - l_sl[2])
        _e2 = (l_ap[0] - l_sl[0], l_ap[1] - l_sl[1], l_ap[2] - l_sl[2])
        _nx = _e1[1] * _e2[2] - _e1[2] * _e2[1]
        _ny = _e1[2] * _e2[0] - _e1[0] * _e2[2]
        _nz = _e1[0] * _e2[1] - _e1[1] * _e2[0]
        _en = (pdx, 0.0, -pdz)
        if _nx * _en[0] + _ny * _en[1] + _nz * _en[2] < 0.0:
            scene.mesh.add_face([scene.mesh.add_vert(*l_sl), scene.mesh.add_vert(*l_ap), scene.mesh.add_vert(*l_sr)],
                                "KarlStoneDE", uvs=[(0.0, 0.0), (0.5, 1.0), (1.0, 0.0)], smooth=False)
        else:
            scene.mesh.add_face([scene.mesh.add_vert(*l_sl), scene.mesh.add_vert(*l_sr), scene.mesh.add_vert(*l_ap)],
                                "KarlStoneDE", uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], smooth=False)
        # slate pediment roof backing slabs
        sl_b = (sl[0] - pdx * 0.95, sl[1] + 0.10, sl[2] - pdz * 0.95)
        sr_b = (sr[0] - pdx * 0.95, sr[1] + 0.10, sr[2] - pdz * 0.95)
        ap_b = (ap[0] - pdx * 0.95, ap[1] + 0.02, ap[2] - pdz * 0.95)
        add_quad_up(scene, (sl[0], sl[1] + 0.16, sl[2]), (ap[0], ap[1] + 0.16, ap[2]), ap_b, sl_b, "roof_slate_de", 2.4)
        add_quad_up(scene, (ap[0], ap[1] + 0.16, ap[2]), (sr[0], sr[1] + 0.16, sr[2]), sr_b, ap_b, "roof_slate_de", 2.4)
        # raking cornice bars (stepped outward) bounding the pediment sides
        for (qa, qb) in ((sl, ap), (sr, ap)):
            add_box_world(scene, min(qa[0], qb[0]) - 0.14, max(qa[0], qb[0]) + 0.14,
                          min(ped_y, ped_y + 1.65) + 0.04, max(ped_y, ped_y + 1.65) + 0.24,
                          min(qa[2], qb[2]) - 0.14, max(qa[2], qb[2]) + 0.14, "KarlTrimDE", 1.8, skip_bottom=True)
        # gilded cross at pediment apex
        add_box_world(scene, ap[0] - 0.10, ap[0] + 0.10, ap[1] - 0.10, ap[1] + 1.15, ap[2] - 0.10, ap[2] + 0.10, "GoldLeafDE", 1.2)
        add_box_world(scene, ap[0] - 0.44, ap[0] + 0.44, ap[1] + 0.62, ap[1] + 0.78, ap[2] - 0.10, ap[2] + 0.10, "GoldLeafDE", 1.2)

    # --- Cycle 3: SE CHOIR APSE PROJECTION (curved semicircular/octagonal apse behind SE portal, d=13.6..19.2) ---
    # Extends from the oval drum along +ax_maj (SE) to match the real Karlskirche elongated choir end.
    apse_d0, apse_d1 = 13.2, 19.0
    apse_w = 4.85
    apse_gys = [float(fsb.surface_y(cx + ax_maj[0] * dd + ax_min[0] * ww, cz + ax_maj[1] * dd + ax_min[1] * ww, mode="max_ground"))
                for dd in (apse_d0, 0.5 * (apse_d0 + apse_d1), apse_d1)
                for ww in (-apse_w, 0.0, apse_w)]
    ap_gmin = min(apse_gys)
    ap_eave = gmax + 12.6   # slightly lower than drum eave (gmax+15.0) -> authentic stepped choir apse
    ap_skirt = ap_gmin - 1.8
    # apse wall ring: 5 straight/tangent sides + 5-seg rounded SE choir end (from w=+4.85 around to w=-4.85)
    ap_pts = []
    # left flank (d from 13.2 to 16.0 at w=-4.85)
    ap_pts.append((apse_d0, -apse_w))
    ap_pts.append((apse_d1 - 3.0, -apse_w))
    # rounded apse end (5 segments)
    for k in range(1, 6):
        ang = math.pi * (1.0 - k / 6.0)   # 150..30 deg in (d,w) plane relative to end center
        dd = (apse_d1 - 3.0) + 3.0 * math.cos(ang)
        ww = 0.0 + apse_w * math.sin(ang)
        ap_pts.append((dd, ww))
    ap_pts.append((apse_d1 - 3.0, apse_w))
    ap_pts.append((apse_d0, apse_w))
    n_ap = len(ap_pts)
    for k in range(n_ap):
        d0_, w0_ = ap_pts[k]
        d1_, w1_ = ap_pts[(k + 1) % n_ap]
        pa = (cx + ax_maj[0] * d0_ + ax_min[0] * w0_, cz + ax_maj[1] * d0_ + ax_min[1] * w0_)
        pb = (cx + ax_maj[0] * d1_ + ax_min[0] * w1_, cz + ax_maj[1] * d1_ + ax_min[1] * w1_)
        dx_, dz_ = pb[0] - pa[0], pb[1] - pa[1]
        L_ = math.hypot(dx_, dz_) or 1.0
        nx_, nz_ = dz_ / L_, -dx_ / L_
        # ensure outward
        c_apse_d = 0.5 * (apse_d0 + apse_d1 - 1.0)
        mx_, mz_ = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1])
        cw_x = cx + ax_maj[0] * c_apse_d
        cw_z = cz + ax_maj[1] * c_apse_d
        if (mx_ - cw_x) * nx_ + (mz_ - cw_z) * nz_ < 0.0:
            nx_, nz_ = -nx_, -nz_
        # foundation skirt / plinth / dressed lower apse wall / upper apse wall
        emit_wall_quad(scene, pa, pb, ap_skirt, ap_gmin + 2.8, (nx_, nz_), 0.04, "KarlTrimDE", 2.4)
        emit_wall_quad(scene, pa, pb, ap_gmin + 2.8, ap_eave, (nx_, nz_), 0.0, "KarlStoneDE", 2.6)
        # string course + apse cornice (lower height than main drum for authentic silhouette hierarchy)
        emit_wall_quad(scene, pa, pb, ap_gmin + 2.65, ap_gmin + 2.98, (nx_, nz_), 0.14, "KarlTrimDE", 2.2)
        emit_wall_quad(scene, pa, pb, ap_eave - 0.72, ap_eave - 0.25, (nx_, nz_), 0.14, "KarlTrimDE", 2.2)
        emit_wall_quad(scene, pa, pb, ap_eave - 0.25, ap_eave + 0.22, (nx_, nz_), 0.32, "KarlTrimDE", 2.2)
        emit_wall_quad(scene, pa, pb, ap_eave + 0.22, ap_eave + 0.52, (nx_, nz_), 0.46, "KarlTrimDE", 2.2)
        # half-dome / sloped copper apse roof plunging back into oval drum (d from apse_d1 shrinking to 13.6)
        # use radial fan pieced to apse end center
        # (roof built below as single copper half-cone)
    # buttress pilasters flanking the apse choir
    for sgn_w in (-1.0, 1.0):
        bx = cx + ax_maj[0] * 15.6 + ax_min[0] * (sgn_w * (apse_w + 0.25))
        bz = cz + ax_maj[1] * 15.6 + ax_min[1] * (sgn_w * (apse_w + 0.25))
        add_box_world(scene, bx - 0.55, bx + 0.55, ap_gmin - 0.8, ap_eave - 1.4, bz - 0.55, bz + 0.55, "KarlTrimDE", 2.2)
        # volute scroll echo at top of buttress
        add_cyl_world(scene, bx + ax_min[0] * sgn_w * 0.55, bz + ax_min[1] * sgn_w * 0.55,
                      ap_eave - 1.6, ap_eave - 0.95, 0.42, "KarlTrimDE", segs=10, tile=1.8, cap_top=True)
    # tall arched choir windows on the rounded apse end (3 windows facing SE)
    for th_deg, win_w_ in ((90.0, 1.25), (60.0, 1.05), (120.0, 1.05)):
        th = math.radians(th_deg)
        dd = (apse_d1 - 3.0) + 3.0 * math.cos(th)
        ww = apse_w * math.sin(th)
        pwin = (cx + ax_maj[0] * dd + ax_min[0] * ww, cz + ax_maj[1] * dd + ax_min[1] * ww)
        n_dir = (ax_maj[0] * math.cos(th) + ax_min[0] * math.sin(th),
                 ax_maj[1] * math.cos(th) + ax_min[1] * math.sin(th))
        t_dir = (-n_dir[1], n_dir[0])
        for (yc_w, ww_w, hh_w) in ((ap_gmin + 5.6, win_w_, 2.5), (ap_gmin + 9.5, win_w_ * 0.92, 2.0)):
            p_tl = (pwin[0] - t_dir[0] * ww_w * 0.5 + n_dir[0] * 0.05, yc_w - hh_w * 0.5, pwin[1] - t_dir[1] * ww_w * 0.5 + n_dir[1] * 0.05)
            p_tr = (pwin[0] + t_dir[0] * ww_w * 0.5 + n_dir[0] * 0.05, yc_w - hh_w * 0.5, pwin[1] + t_dir[1] * ww_w * 0.5 + n_dir[1] * 0.05)
            p_br = (p_tl[0] + t_dir[0] * ww_w, yc_w + hh_w * 0.5, p_tl[2] + t_dir[1] * ww_w)
            p_bl = (p_tl[0], yc_w + hh_w * 0.5, p_tl[2])
            add_quad_world(scene, p_tl, p_tr, p_br, p_bl, "THA7WindowAtlasDE", 1.6, expected_n=(n_dir[0], 0.0, n_dir[1]))
            # stone surround + sill
            add_box_world(scene, pwin[0] - 0.18, pwin[0] + 0.18, yc_w - hh_w * 0.5 - 0.18, yc_w - hh_w * 0.5 - 0.04,
                          pwin[1] - 0.18, pwin[1] + 0.18, "KarlTrimDE", 1.5)
    # copper apse half-dome roof (radial fan from apse ridge capping to apse eave ring)
    ap_ridge_d = apse_d0 + 1.5
    ap_ridge_y = ap_eave + 5.4
    rc = (cx + ax_maj[0] * ap_ridge_d, ap_ridge_y, cz + ax_maj[1] * ap_ridge_d)
    # triangular fan wedges from ridge center to apse eave points
    ap_eave_pts = []
    for (d_, w_) in ap_pts[1:-1]:
        p_w = (cx + ax_maj[0] * d_ + ax_min[0] * w_, ap_eave + 0.42, cz + ax_maj[1] * d_ + ax_min[1] * w_)
        ap_eave_pts.append(p_w)
    for k in range(len(ap_eave_pts) - 1):
        qa = ap_eave_pts[k]
        qb = ap_eave_pts[k + 1]
        l0, l1, l2 = scene.to_local(*qa), scene.to_local(*qb), scene.to_local(*rc)
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l2[0] - l0[0], l2[1] - l0[1], l2[2] - l0[2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        ny_ = e1[2] * e2[0] - e1[0] * e2[2]
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        if ny_ < 0.0:
            l1, l2 = l2, l1
        scene.mesh.add_tri_world(l0, l1, l2, "KarlDomeDE")
    # apse lower roof deck closing to drum (flat copper deck strip from apse eave back into oval drum)
    for sgn_w in (-1.0, 1.0):
        px_b0 = cx + ax_maj[0] * apse_d0 + ax_min[0] * (sgn_w * apse_w)
        pz_b0 = cz + ax_maj[1] * apse_d0 + ax_min[1] * (sgn_w * apse_w)
        px_b1 = cx + ax_maj[0] * (ap_ridge_d + 1.2) + ax_min[0] * (sgn_w * apse_w * 0.72)
        pz_b1 = cz + ax_maj[1] * (ap_ridge_d + 1.2) + ax_min[1] * (sgn_w * apse_w * 0.72)
        add_quad_up(scene, (px_b0, ap_eave + 0.44, pz_b0), (px_b1, ap_ridge_y - 0.15, pz_b1),
                    (rc[0], ap_ridge_y, rc[2]), (cx + ax_maj[0] * ap_ridge_d + ax_min[0] * sgn_w * 2.0, ap_ridge_y, cz + ax_maj[1] * ap_ridge_d + ax_min[1] * sgn_w * 2.0),
                    "KarlDomeDE", 2.2)

    # --- roof-drum transition ring (ties oval drum cleanly into dome & portico) ---
    for k in range(SEG):
        t0 = 2.0 * math.pi * k / SEG
        t1 = 2.0 * math.pi * (k + 1) / SEG
        p0 = ept(t0, EA * 1.01, EB * 1.01)
        p1 = ept(t1, EA * 1.01, EB * 1.01)
        q0 = ept(t0, EA * 0.85, EB * 0.85)
        q1 = ept(t1, EA * 0.85, EB * 0.85)
        y = eave + 0.55
        add_quad_up(scene, (p0[0], y, p0[1]), (p1[0], y, p1[1]), (q1[0], y, q1[1]), (q0[0], y, q0[1]), "KarlTrimDE", 2.0)
    # dome base plinth cylinder (elliptical, low vertical drum)
    for k in range(SEG):
        t0 = 2.0 * math.pi * k / SEG
        t1 = 2.0 * math.pi * (k + 1) / SEG
        x0, z0 = ept(t0, EA * 0.85, EB * 0.85)
        x1, z1 = ept(t1, EA * 0.85, EB * 0.85)
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz) or 1.0
        nx, nz = dz / L, -dx / L
        if (0.5 * (x0 + x1) - cx) * nx + (0.5 * (z0 + z1) - cz) * nz < 0:
            nx, nz = -nx, -nz
        emit_wall_quad(scene, (x0, z0), (x1, z1), eave + 0.55, eave + 1.25, (nx, nz), 0.0, "KarlTrimDE", 2.2)
    # copper-patina dome (Cycle 4: smooth shared-vertex elliptical ogive shell, 12 rings x 40 segs)
    dome_rings = []
    n_dome_rings = 12
    for ri in range(n_dome_rings):
        t_ = ri / float(n_dome_rings - 1)
        yy_ = eave + 1.25 + 10.35 * t_
        sc_f_ = max(0.185, 0.84 * (math.cos(t_ * math.pi * 0.5 * 0.90) ** 0.78))
        dome_rings.append((sc_f_, yy_))
    dome_pts = []
    dome_ids = []
    for (sc_f, yy) in dome_rings:
        pts = []
        ids = []
        for k in range(SEG):
            t = 2.0 * math.pi * k / SEG
            p = ept(t, EA * sc_f, EB * sc_f)
            pts.append((p[0], yy, p[1]))
            ids.append(scene.mesh.add_vert(*scene.to_local(p[0], yy, p[1])))
        dome_pts.append(pts)
        dome_ids.append(ids)

    def _dome_quad_up(i_top, i_bot, o_top, o_bot, k):
        """Add dome quad with guaranteed outward winding (outward = radial in world XZ)."""
        l0, l1 = scene.mesh.verts[i_bot], scene.mesh.verts[o_bot]
        l2, l3 = scene.mesh.verts[o_top], scene.mesh.verts[i_top]
        # local normal from first 3 verts (Blender local: X east, Y north, Z up)
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l2[0] - l0[0], l2[1] - l0[1], l2[2] - l0[2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        ny_ = e1[2] * e2[0] - e1[0] * e2[2]
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        # radial outward vector in local coords for centroid of profile (approx world +XZ -> local (x, -z))
        th_mid = 2.0 * math.pi * (k + 0.5) / SEG
        p_mid = ept(th_mid, EA, EB)
        ow_x = p_mid[0] - cx
        ow_z = p_mid[1] - cz
        ol = (ow_x, -ow_z, 0.55)
        if nx_ * ol[0] + ny_ * ol[1] + nz_ * ol[2] < 0.0:
            return [i_bot, i_top, o_top, o_bot]
        return [i_bot, o_bot, o_top, i_top]

    for ri in range(n_dome_rings - 1):
        for k in range(SEG):
            k2 = (k + 1) % SEG
            q_idx = _dome_quad_up(dome_ids[ri + 1][k], dome_ids[ri][k],
                                  dome_ids[ri + 1][k2], dome_ids[ri][k2], k)
            u_a = 4.0 * ri / float(n_dome_rings - 1)
            u_b = 4.0 * (ri + 1) / float(n_dome_rings - 1)
            scene.mesh.add_face(q_idx, "KarlDomeDE",
                                uvs=[(0.0, u_a), (1.0, u_a), (1.0, u_b), (0.0, u_b)], smooth=True)
    # smooth standing-seam copper ribs (16 meridians, conforming slender strips +0.04 m proud of shell)
    _rib_k0 = 0
    for k in range(0, SEG, (SEG // 16)):
        prev_a = prev_b = prev_a_in = prev_b_in = None
        for ri in range(n_dome_rings):
            sc_f, yy = dome_rings[ri]
            t = 2.0 * math.pi * k / SEG
            p_c = ept(t, EA * sc_f, EB * sc_f)
            # tangential direction along meridian ring
            p_t0 = ept(2.0 * math.pi * (k + 0.18) / SEG, EA * sc_f, EB * sc_f)
            p_t1 = ept(2.0 * math.pi * (k - 0.18) / SEG, EA * sc_f, EB * sc_f)
            tx_, tz_ = p_t1[0] - p_t0[0], p_t1[1] - p_t0[1]
            tL = math.hypot(tx_, tz_) or 1.0
            tx_, tz_ = tx_ / tL * 0.085, tz_ / tL * 0.085
            nrm = enrm(t, EA, EB)
            ox_, oz_ = nrm[0] * 0.045, nrm[1] * 0.045
            a_pt = (p_c[0] - tx_ + ox_, yy, p_c[1] - tz_ + oz_)
            b_pt = (p_c[0] + tx_ + ox_, yy, p_c[1] + tz_ + oz_)
            a_in = (p_c[0] - tx_, yy, p_c[1] - tz_)
            b_in = (p_c[0] + tx_, yy, p_c[1] + tz_)
            ai = scene.mesh.add_vert(*scene.to_local(*a_pt))
            bi = scene.mesh.add_vert(*scene.to_local(*b_pt))
            aii = scene.mesh.add_vert(*scene.to_local(*a_in))
            bii = scene.mesh.add_vert(*scene.to_local(*b_in))
            if prev_a is not None:
                # outer face (normal outward) + 2 thin side faces
                n_o = (nrm[0], 0.0, nrm[1])
                add_q = [prev_a, prev_b, bi, ai]
                # check winding against outward normal
                def _face_nrm(idx_list):
                    v0, v1, v2 = scene.mesh.verts[idx_list[0]], scene.mesh.verts[idx_list[1]], scene.mesh.verts[idx_list[2]]
                    ex1 = (v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2])
                    ex2 = (v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2])
                    return (ex1[1] * ex2[2] - ex1[2] * ex2[1],
                            ex1[2] * ex2[0] - ex1[0] * ex2[2],
                            ex1[0] * ex2[1] - ex1[1] * ex2[0])
                fnl = _face_nrm(add_q)
                enl = (n_o[0], -n_o[2], 0.0)
                if fnl[0] * enl[0] + fnl[1] * enl[1] + fnl[2] * enl[2] < 0.0:
                    scene.mesh.add_face([prev_a, ai, bi, prev_b], "KarlDomeRibDE",
                                        uvs=[(0.0, 0.0), (0.12, 0.0), (0.12, 1.0), (0.0, 1.0)], smooth=True)
                else:
                    scene.mesh.add_face([prev_a, prev_b, bi, ai], "KarlDomeRibDE",
                                        uvs=[(0.0, 0.0), (0.0, 1.0), (0.12, 1.0), (0.12, 0.0)], smooth=True)
                # side edge strips
                n_t = (-nrm[1], 0.0, nrm[0])
                for (p0i, p1i, p2i, p3i, enx, enz) in (
                    (prev_a, ai, aii, prev_a_in, -n_t[0], -n_t[2]),
                    (bi, prev_b, prev_b_in, bii, n_t[0], n_t[2]),
                ):
                    fnl2 = _face_nrm([p0i, p1i, p2i])
                    enl2 = (enx, -enz, 0.0)
                    if fnl2[0] * enl2[0] + fnl2[1] * enl2[1] + fnl2[2] * enl2[2] < 0.0:
                        scene.mesh.add_face([p0i, p3i, p2i, p1i], "KarlDomeRibDE",
                                            uvs=[(0.0, 0.0), (0.1, 0.0), (0.1, 1.0), (0.0, 1.0)], smooth=False)
                    else:
                        scene.mesh.add_face([p0i, p1i, p2i, p3i], "KarlDomeRibDE",
                                            uvs=[(0.0, 0.0), (0.1, 0.0), (0.1, 1.0), (0.0, 1.0)], smooth=False)
            prev_a, prev_b = ai, bi
            prev_a_in, prev_b_in = aii, bii
    # lantern (Cycle 4: 16-seg smooth drum, tangent-aligned recessed arched windows, cornice ring, ribbed copper cap)
    dome_top_y = eave + 11.6
    add_cyl_world(scene, cx, cz, dome_top_y - 0.32, dome_top_y + 0.30, 2.55, "KarlTrimDE", segs=16, tile=2.0, cap_top=True, cap_bottom=False)
    add_cyl_world(scene, cx, cz, dome_top_y + 0.30, dome_top_y + 4.22, 1.85, "KarlStoneDE", segs=16, tile=2.2, cap_top=False)
    # 8 pilaster strips between windows + 8 tangent-aligned arched windows with white mullions & stone frames
    for k in range(8):
        ang = 2.0 * math.pi * (k + 0.5) / 8.0
        nrm = (math.cos(ang), math.sin(ang))
        tng = (-nrm[1], nrm[0])
        # stone pilaster stripe at k*pi/4
        ang_p = 2.0 * math.pi * k / 8.0
        n_p = (math.cos(ang_p), math.sin(ang_p))
        pr0 = (cx + n_p[0] * 1.86, dome_top_y + 0.42, cz + n_p[1] * 1.86)
        add_quad_world(scene, (pr0[0] - n_p[1] * 0.13, pr0[1], pr0[2] + n_p[0] * 0.13),
                       (pr0[0] + n_p[1] * 0.13, pr0[1], pr0[2] - n_p[0] * 0.13),
                       (pr0[0] + n_p[1] * 0.13, dome_top_y + 4.12, pr0[2] - n_p[0] * 0.13),
                       (pr0[0] - n_p[1] * 0.13, dome_top_y + 4.12, pr0[2] + n_p[0] * 0.13),
                       "KarlTrimDE", 1.8, expected_n=(n_p[0], 0.0, n_p[1]))

        def lwp(dt_, yy, outd):
            return (cx + nrm[0] * (1.86 + outd) + tng[0] * dt_, yy, cz + nrm[1] * (1.86 + outd) + tng[1] * dt_)

        # outer stone window frame + glass + center mullion + transom + arched head stone hood
        add_quad_world(scene, lwp(-0.44, dome_top_y + 0.78, 0.02), lwp(0.44, dome_top_y + 0.78, 0.02),
                       lwp(0.44, dome_top_y + 3.72, 0.02), lwp(-0.44, dome_top_y + 3.72, 0.02),
                       "KarlTrimDE", 1.8, expected_n=(nrm[0], 0.0, nrm[1]))
        add_quad_world(scene, lwp(-0.31, dome_top_y + 0.94, 0.055), lwp(0.31, dome_top_y + 0.94, 0.055),
                       lwp(0.31, dome_top_y + 3.44, 0.055), lwp(-0.31, dome_top_y + 3.44, 0.055),
                       "THA7WindowAtlasDE", 1.0, expected_n=(nrm[0], 0.0, nrm[1]), uv_rect=(0.04, 0.04, 0.96, 0.96))
        add_quad_world(scene, lwp(-0.035, dome_top_y + 0.94, 0.075), lwp(0.035, dome_top_y + 0.94, 0.075),
                       lwp(0.035, dome_top_y + 3.44, 0.075), lwp(-0.035, dome_top_y + 3.44, 0.075),
                       "WhiteFrameDE", 1.2, expected_n=(nrm[0], 0.0, nrm[1]))
        add_quad_world(scene, lwp(-0.31, dome_top_y + 2.14, 0.075), lwp(0.31, dome_top_y + 2.14, 0.075),
                       lwp(0.31, dome_top_y + 2.22, 0.075), lwp(-0.31, dome_top_y + 2.22, 0.075),
                       "WhiteFrameDE", 1.2, expected_n=(nrm[0], 0.0, nrm[1]))
        # stone pediment hood over lantern window
        add_quad_world(scene, lwp(-0.50, dome_top_y + 3.72, 0.035), lwp(0.50, dome_top_y + 3.72, 0.035),
                       lwp(0.56, dome_top_y + 3.96, 0.12), lwp(-0.56, dome_top_y + 3.96, 0.12),
                       "KarlTrimDE", 1.6, expected_n=(nrm[0], 0.0, nrm[1]))
    # projecting cornice + smooth copper cap (4 rings x 16 segs, shared verts)
    add_cyl_world(scene, cx, cz, dome_top_y + 4.22, dome_top_y + 4.70, 2.28, "KarlDomeRibDE", segs=16, tile=2.0, cap_top=True)
    add_cyl_world(scene, cx, cz, dome_top_y + 4.70, dome_top_y + 4.86, 1.96, "KarlTrimDE", segs=16, tile=1.8, cap_top=True)
    cap0 = dome_top_y + 4.86
    cap_rings = [(1.88, cap0), (1.74, cap0 + 0.72), (1.34, cap0 + 1.50), (0.62, cap0 + 2.08), (0.0, cap0 + 2.28)]
    cap_ids = []
    for (rr_, yy_) in cap_rings[:-1]:
        row = []
        for k in range(16):
            a_ = 2.0 * math.pi * k / 16.0
            row.append(scene.mesh.add_vert(*scene.to_local(cx + math.cos(a_) * rr_, yy_, cz + math.sin(a_) * rr_)))
        cap_ids.append(row)
    cap_apex_i = scene.mesh.add_vert(*scene.to_local(cx, cap0 + 2.30, cz))
    for ri in range(len(cap_ids) - 1):
        for k in range(16):
            k2 = (k + 1) % 16
            a0i, a1i = cap_ids[ri][k], cap_ids[ri][k2]
            b0i, b1i = cap_ids[ri + 1][k], cap_ids[ri + 1][k2]
            # outward check
            v0, v1, v2 = scene.mesh.verts[a0i], scene.mesh.verts[a1i], scene.mesh.verts[b1i]
            e1 = (v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2])
            e2 = (v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            th_mid = 2.0 * math.pi * (k + 0.5) / 16.0
            ol = (math.cos(th_mid), -math.sin(th_mid), 0.5)
            if nx_ * ol[0] + ny_ * ol[1] + nz_ * ol[2] < 0.0:
                scene.mesh.add_face([a0i, b0i, b1i, a1i], "KarlDomeDE",
                                    uvs=[(0.0, 0.0), (0.0, 0.4), (1.0, 0.4), (1.0, 0.0)], smooth=True)
            else:
                scene.mesh.add_face([a0i, a1i, b1i, b0i], "KarlDomeDE",
                                    uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 0.4), (0.0, 0.4)], smooth=True)
    for k in range(16):
        k2 = (k + 1) % 16
        a0i, a1i = cap_ids[-1][k], cap_ids[-1][k2]
        scene.mesh.add_face([a0i, a1i, cap_apex_i], "KarlDomeDE", uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 0.2)], smooth=True)
    cap1 = cap0 + 2.30
    # gilded sphere + cross finial
    add_cyl_world(scene, cx, cz, cap1 - 0.12, cap1 + 0.44, 0.30, "GoldLeafDE", segs=10, tile=1.0, cap_top=True)
    add_cyl_world(scene, cx, cz, cap1 + 0.40, cap1 + 2.85, 0.085, "GoldLeafDE", segs=6, tile=1.0)
    add_box_world(scene, cx - 0.52, cx + 0.52, cap1 + 1.92, cap1 + 2.08, cz - 0.08, cz + 0.08, "GoldLeafDE", 1.0)

    # --- NW PORTICO: 4 fluted columns on plinths, full entablature, pediment + slate gable roof tied into drum ---
    pr_x, pr_z = cx + ax_maj[0] * (EA - 0.4), cz + ax_maj[1] * (EA - 0.4)
    p_dx, p_dz = ax_maj[0], ax_maj[1]        # front outward normal (NW)
    t_x, t_z = -p_dz, p_dx                   # tangent across portico
    pg = []
    for k in range(5):
        pg.append(float(fsb.surface_y(pr_x + t_x * (k - 2) * 2.2, pr_z + t_z * (k - 2) * 2.2, mode="max_ground")))
    p_gy = max(pg)
    ccx = pr_x + p_dx * 1.15
    ccz = pr_z + p_dz * 1.15

    def obox(c_u, c_v, hu, hv, y0, y1, yaw_ux, yaw_uz, mat, tile=2.2):
        vx, vz = -yaw_uz, yaw_ux

        def P(du, dv, yy):
            return (c_u + yaw_ux * du + vx * dv, yy, c_v + yaw_uz * du + vz * dv)

        add_quad_up(scene, P(-hu, -hv, y1), P(hu, -hv, y1), P(hu, hv, y1), P(-hu, hv, y1), mat, tile)
        add_quad_world(scene, P(hu, -hv, y0), P(-hu, -hv, y0), P(-hu, -hv, y1), P(hu, -hv, y1), mat, tile, expected_n=(-vx, 0, -vz))
        add_quad_world(scene, P(-hu, hv, y0), P(hu, hv, y0), P(hu, hv, y1), P(-hu, hv, y1), mat, tile, expected_n=(vx, 0, vz))
        add_quad_world(scene, P(-hu, -hv, y0), P(-hu, hv, y0), P(-hu, hv, y1), P(-hu, -hv, y1), mat, tile, expected_n=(-yaw_ux, 0, -yaw_uz))
        add_quad_world(scene, P(hu, hv, y0), P(hu, -hv, y0), P(hu, -hv, y1), P(hu, hv, y1), mat, tile, expected_n=(yaw_ux, 0, yaw_uz))

    # portico podium / steps conforming to ground (Cycle 4: 3-step projecting stone krepidoma)
    obox(ccx, ccz, 5.6, 2.35, p_gy - 1.4, p_gy + 0.65, t_x, t_z, "KarlTrimDE", 2.2)
    obox(ccx + p_dx * 0.62, ccz + p_dz * 0.62, 5.85, 0.44, p_gy - 0.9, p_gy + 0.40, t_x, t_z, "KarlTrimDE", 2.2)
    obox(ccx + p_dx * 1.02, ccz + p_dz * 1.02, 6.12, 0.34, p_gy - 0.8, p_gy + 0.15, t_x, t_z, "KarlTrimDE", 2.2)
    # 4 fluted portico columns (Attic bases, fluted shafts, two-tier Corinthian capitals)
    for k in (-1.5, -0.5, 0.5, 1.5):
        px = ccx + t_x * k * 2.55
        pz = ccz + t_z * k * 2.55
        gy = p_gy + 0.65
        # square plinth + Attic base (lower torus + scotia + upper torus)
        add_box_world(scene, min(px - 0.74, px + 0.74), max(px - 0.74, px + 0.74), gy - 0.1, gy + 0.48,
                      min(pz - 0.74, pz + 0.74), max(pz - 0.74, pz + 0.74), "KarlTrimDE", 1.8)
        add_cyl_world(scene, px, pz, gy + 0.48, gy + 0.72, 0.62, "KarlTrimDE", segs=16, tile=1.8, cap_top=True)
        add_cyl_world(scene, px, pz, gy + 0.72, gy + 0.86, 0.54, "KarlStoneDE", segs=16, tile=1.8, cap_top=True)
        add_cyl_world(scene, px, pz, gy + 0.86, gy + 0.98, 0.60, "KarlTrimDE", segs=16, tile=1.8, cap_top=True)
        # shaft
        add_cyl_world(scene, px, pz, gy + 0.98, gy + 9.22, 0.45, "KarlStoneDE", segs=16, tile=2.2, cap_top=False)
        # vertical flutes (5 slender ribs across NW face)
        for off_t in (-0.34, -0.17, 0.0, 0.17, 0.34):
            fx = px + p_dx * 0.435 + t_x * off_t
            fz = pz + p_dz * 0.435 + t_z * off_t
            add_cyl_world(scene, fx, fz, gy + 1.06, gy + 9.14, 0.055, "KarlTrimDE", segs=5, tile=1.6, cap_top=False)
        # Corinthian capital: necking ring + bell + 2 tiers of projecting acanthus/volute blocks + abacus
        add_cyl_world(scene, px, pz, gy + 9.22, gy + 9.36, 0.50, "KarlTrimDE", segs=16, tile=1.6, cap_top=True)
        add_cyl_world(scene, px, pz, gy + 9.36, gy + 9.80, 0.61, "KarlTrimDE", segs=14, tile=1.8, cap_top=True)
        # Cycle 5: crisp sculpted acanthus leaf relief collar & 4 corner volute scrolls catching shadow/light
        for cv_off, cy_, chw_ in ((0.0, gy + 9.46, 0.66), (0.0, gy + 9.92, 0.79)):
            add_box_world(scene, min(px - chw_, px + chw_), max(px - chw_, px + chw_), cy_, cy_ + 0.26,
                          min(pz - chw_, pz + chw_), max(pz - chw_, pz + chw_), "KarlAcanthusDE", 1.8)
        add_box_world(scene, min(px - 0.82, px + 0.82), max(px - 0.82, px + 0.82), gy + 9.82, gy + 10.05,
                      min(pz - 0.82, pz + 0.82), max(pz - 0.82, pz + 0.82), "KarlTrimDE", 1.8)
        # 5 sculpted acanthus leaves fanning across NW front face + 2 outer corners of each capital
        for leaf_i, (ol_t, ol_out, ol_y, ol_r) in enumerate((
            (-0.42, 0.50, gy + 9.44, 0.13), (0.0, 0.54, gy + 9.48, 0.15), (0.42, 0.50, gy + 9.44, 0.13),
            (-0.46, 0.48, gy + 9.84, 0.14), (0.46, 0.48, gy + 9.84, 0.14),
        )):
            lx = px + p_dx * ol_out + t_x * ol_t
            lz = pz + p_dz * ol_out + t_z * ol_t
            add_cyl_world(scene, lx, lz, ol_y, ol_y + 0.34, ol_r, "KarlAcanthusDE", segs=6, tile=1.4, cap_top=True)
            # golden acanthus tip bead
            add_cyl_world(scene, lx + p_dx * 0.05, lz + p_dz * 0.05, ol_y + 0.30, ol_y + 0.42, ol_r * 0.62, "GoldLeafDE", segs=6, tile=1.1, cap_top=True)
    # portico entablature (architrave + frieze + cornice + triglyph/dentil blocks) spanning 4 columns into drum
    ent_y0 = p_gy + 10.05
    obox(ccx, ccz, 5.45, 2.15, ent_y0, ent_y0 + 0.52, t_x, t_z, "KarlTrimDE", 2.4)
    obox(ccx - p_dx * 0.08, ccz - p_dz * 0.08, 5.32, 2.04, ent_y0 + 0.52, ent_y0 + 0.68, t_x, t_z, "KarlStoneDE", 2.4)
    obox(ccx - p_dx * 0.15, ccz - p_dz * 0.15, 5.25, 1.85, ent_y0 + 0.68, ent_y0 + 1.22, t_x, t_z, "KarlStoneDE", 2.4)
    obox(ccx, ccz, 5.75, 2.45, ent_y0 + 1.22, ent_y0 + 1.72, t_x, t_z, "KarlTrimDE", 2.4)
    # frieze dentil blocks + triglyph accents along NW portico front
    for di_ in range(16):
        dt_ = -4.85 + (di_ + 0.5) * (9.7 / 16.0)
        if di_ % 2 == 0:
            bx_ = ccx + t_x * dt_ + p_dx * 2.02
            bz_ = ccz + t_z * dt_ + p_dz * 2.02
            add_box_world(scene, bx_ - 0.14, bx_ + 0.14, ent_y0 + 0.64, ent_y0 + 1.20,
                          bz_ - 0.14, bz_ + 0.14, "KarlTrimDE", 1.6, skip_bottom=True)
        else:
            bx_ = ccx + t_x * dt_ + p_dx * 2.56
            bz_ = ccz + t_z * dt_ + p_dz * 2.56
            add_box_world(scene, bx_ - 0.11, bx_ + 0.11, ent_y0 + 1.24, ent_y0 + 1.58,
                          bz_ - 0.11, bz_ + 0.11, "KarlTrimDE", 1.5, skip_bottom=True)
    # pediment raking cornices + tympanum + slate roof backing welded to drum
    ped_y0 = ent_y0 + 1.72
    ped_apex = ped_y0 + 2.65
    f_l = (ccx - t_x * 5.55 + p_dx * 2.35, ccz - t_z * 5.55 + p_dz * 2.35)
    f_r = (ccx + t_x * 5.55 + p_dx * 2.35, ccz + t_z * 5.55 + p_dz * 2.35)
    b_l = (ccx - t_x * 5.55 - p_dx * 2.10, ccz - t_z * 5.55 - p_dz * 2.10)
    b_r = (ccx + t_x * 5.55 - p_dx * 2.10, ccz + t_z * 5.55 - p_dz * 2.10)
    f_apex = (0.5 * (f_l[0] + f_r[0]), ped_apex, 0.5 * (f_l[1] + f_r[1]))
    b_apex = (0.5 * (b_l[0] + b_r[0]), ped_apex - 0.55, 0.5 * (b_l[1] + b_r[1]))

    def _tri(p0, p1, p2, mat, out_n, tile=2.2):
        loc = [scene.to_local(*p) for p in (p0, p1, p2)]
        en = (out_n[0], -out_n[2], out_n[1])
        e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
        e2 = (loc[2][0] - loc[0][0], loc[2][1] - loc[0][1], loc[2][2] - loc[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        idxs = [scene.mesh.add_vert(*p) for p in loc]
        if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
            idxs = [idxs[0], idxs[2], idxs[1]]
        scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 0.5)], smooth=False)

    # front tympanum + back pediment closure (welds into oval drum ring)
    _tri((f_l[0] + p_dx * 0.10, ped_y0, f_l[1] + p_dz * 0.10),
         (f_r[0] + p_dx * 0.10, ped_y0, f_r[1] + p_dz * 0.10),
         (f_apex[0] + p_dx * 0.10, ped_apex, f_apex[2] + p_dz * 0.10), "KarlStoneDE", (p_dx, 0.0, p_dz))
    _tri((b_l[0], ped_y0, b_l[1]), (b_r[0], ped_y0, b_r[1]), b_apex, "KarlTrimDE", (-p_dx, 0.0, -p_dz))
    # raking sloped roof slabs (slate) on both sides of pediment ridge
    for (fl_, fr_, bl_, br_, ap_, bap_) in ((f_l, f_r, b_l, b_r, f_apex, b_apex),):
        add_quad_up(scene, (fl_[0], ped_y0 + 0.18, fl_[1]), ap_,
                    (bap_[0], bap_[1] + 0.05, bap_[2]), (bl_[0], ped_y0 + 0.18, bl_[1]), "roof_slate_de", 2.8)
        add_quad_up(scene, ap_, (fr_[0], ped_y0 + 0.18, fr_[1]),
                    (br_[0], ped_y0 + 0.18, br_[1]), (bap_[0], bap_[1] + 0.05, bap_[2]), "roof_slate_de", 2.8)
    # prominent raking cornice mouldings along pediment slopes (sloped bars parallel to f_l->f_apex & f_r->f_apex)
    for (q_l, q_ap) in ((f_l, f_apex), (f_r, f_apex)):
        qx0, qz0 = q_l[0], q_l[1]
        qx1, qz1 = q_ap[0], q_ap[2]
        qy0 = ped_y0 + 0.16
        qy1 = ped_apex + 0.18
        vdx, vdz = qx1 - qx0, qz1 - qz0
        vL = math.hypot(vdx, vdz) or 1.0
        # perpendicular outward/inward offset (horizontal) for bar width 0.28
        px_n = -vdz / vL * 0.14
        pz_n = vdx / vL * 0.14
        # top sloped strip (visible from above/side)
        add_quad_up(scene, (qx0 - px_n, qy0, qz0 - pz_n), (qx1 - px_n, qy1, qz1 - pz_n),
                    (qx1 + px_n, qy1, qz1 + pz_n), (qx0 + px_n, qy0, qz0 + pz_n), "KarlTrimDE", 2.0)
        # front vertical riser facing NW (p_dx, p_dz)
        add_quad_world(scene, (qx0 + p_dx * 0.12 - px_n, qy0 - 0.28, qz0 + p_dz * 0.12 - pz_n),
                       (qx1 + p_dx * 0.12 - px_n, qy1 - 0.28, qz1 + p_dz * 0.12 - pz_n),
                       (qx1 + p_dx * 0.12 - px_n, qy1, qz1 + p_dz * 0.12 - pz_n),
                       (qx0 + p_dx * 0.12 - px_n, qy0, qz0 + p_dz * 0.12 - pz_n),
                       "KarlTrimDE", 2.0, expected_n=(p_dx, 0.0, p_dz))
        add_quad_world(scene, (qx0 + p_dx * 0.12 - px_n, qy0 - 0.28, qz0 + p_dz * 0.12 - pz_n),
                       (qx0 + p_dx * 0.12 + px_n, qy0 - 0.28, qz0 + p_dz * 0.12 + pz_n),
                       (qx1 + p_dx * 0.12 + px_n, qy1 - 0.28, qz1 + p_dz * 0.12 + pz_n),
                       (qx1 + p_dx * 0.12 - px_n, qy1 - 0.28, qz1 + p_dz * 0.12 - pz_n),
                       "KarlStoneDE", 2.0, expected_n=(0.0, -1.0, 0.0))
    # gilded cross/star crest in NW pediment tympanum
    add_box_world(scene, f_apex[0] - 0.26 + p_dx * 0.16, f_apex[0] + 0.26 + p_dx * 0.16,
                  ped_y0 + 0.72, ped_y0 + 1.56,
                  f_apex[2] - 0.26 + p_dz * 0.16, f_apex[2] + 0.26 + p_dz * 0.16, "GoldLeafDE", 1.6)
    # Cycle 4: sculptural baroque pediment cresting - scrolled volute brackets at apex + corner urn finials
    # Cycle 5: crisp sculpted baroque tympanum relief scrolls (KarlAcanthusDE shadow scrolls + gilded S-scrolls)
    for sgn_t in (-1.0, 1.0):
        # S-scrolled stone volute bracket flanking apex
        for (dt_, dy_, rr_, sc_mat) in ((0.62, 0.36, 0.20, "KarlAcanthusDE"), (0.98, 0.70, 0.15, "GoldLeafDE")):
            vx_ = f_apex[0] + t_x * sgn_t * dt_
            vz_ = f_apex[2] + t_z * sgn_t * dt_
            add_cyl_world(scene, vx_, vz_, f_apex[1] + dy_ - 0.12, f_apex[1] + dy_ + 0.12, rr_, sc_mat, segs=10, tile=1.4, cap_top=True)
        # diagonal stone scroll bar bridging apex to raking cornice (proud of tympanum + dark underside shadow)
        q_a = (f_apex[0] + t_x * sgn_t * 0.16, f_apex[1] + 0.18, f_apex[2] + t_z * sgn_t * 0.16)
        q_b = (f_apex[0] + t_x * sgn_t * 1.25, f_apex[1] - 0.55, f_apex[2] + t_z * sgn_t * 1.25)
        add_quad_up(scene, (q_a[0] - p_dx * 0.14, q_a[1], q_a[2] - p_dz * 0.14),
                    (q_b[0] - p_dx * 0.14, q_b[1], q_b[2] - p_dz * 0.14),
                    (q_b[0] + p_dx * 0.14, q_b[1], q_b[2] + p_dz * 0.14),
                    (q_a[0] + p_dx * 0.14, q_a[1], q_a[2] + p_dz * 0.14), "KarlTrimDE", 1.8)
        # inner recessed baroque scroll swirls on tympanum face (proud +0.16m, dark contrast KarlAcanthusDE + gold tips)
        for (st_d, sy_d, sr_d, sm_d) in ((1.9, 1.15, 0.26, "KarlAcanthusDE"), (3.2, 1.60, 0.22, "KarlAcanthusDE"),
                                         (2.55, 1.38, 0.14, "GoldLeafDE"), (3.85, 1.86, 0.13, "GoldLeafDE")):
            sx_ = f_apex[0] + t_x * sgn_t * st_d + p_dx * 0.18
            sz_ = f_apex[2] + t_z * sgn_t * st_d + p_dz * 0.18
            add_cyl_world(scene, sx_, sz_, ped_y0 + sy_d - 0.14, ped_y0 + sy_d + 0.14, sr_d, sm_d, segs=8, tile=1.4, cap_top=True)
    # gilded central sunburst medallion in pediment tympanum
    add_cyl_world(scene, f_apex[0] + p_dx * 0.22, f_apex[2] + p_dz * 0.22, ped_y0 + 1.12, ped_y0 + 1.44, 0.38, "GoldLeafDE", segs=8, tile=1.4, cap_top=True)
    add_cyl_world(scene, f_apex[0] + p_dx * 0.28, f_apex[2] + p_dz * 0.28, ped_y0 + 1.20, ped_y0 + 1.36, 0.22, "KarlAcanthusDE", segs=6, tile=1.2, cap_top=True)
    # gilded apex cross / star (vertical + crossbar)
    add_box_world(scene, f_apex[0] - 0.09, f_apex[0] + 0.09, f_apex[1] + 0.10, f_apex[1] + 1.42,
                  f_apex[2] - 0.09, f_apex[2] + 0.09, "GoldLeafDE", 1.4)
    add_box_world(scene, f_apex[0] - p_dx * 0.09 - t_x * 0.44, f_apex[0] + p_dx * 0.09 + t_x * 0.44,
                  f_apex[1] + 0.76, f_apex[1] + 0.94,
                  f_apex[2] - p_dz * 0.09 - t_z * 0.44, f_apex[2] + p_dz * 0.09 + t_z * 0.44, "GoldLeafDE", 1.4)
    # sculpted corner urns / pedestals at pediment eaves corners (f_l, f_r)
    for (cor_x, cor_z) in (f_l, f_r):
        add_box_world(scene, cor_x - 0.24, cor_x + 0.24, ped_y0 + 0.02, ped_y0 + 0.44,
                      cor_z - 0.24, cor_z + 0.24, "KarlTrimDE", 1.6)
        add_cyl_world(scene, cor_x, cor_z, ped_y0 + 0.44, ped_y0 + 1.16, 0.19, "KarlStoneDE", segs=8, tile=1.4, cap_top=True)
        add_cyl_world(scene, cor_x, cor_z, ped_y0 + 1.16, ped_y0 + 1.36, 0.11, "GoldLeafDE", segs=6, tile=1.0, cap_top=True)
    # mask & collider
    register_mask_disjoint(scene, cx - 16.8, cx + 16.8, cz - 16.8, cz + 16.8, label="Karlskirche")
    register_building_collider(scene, "karlskirche", [(cx - 14.5, cz - 10.5), (cx + 14.5, cz - 10.5),
                                                       (cx + 14.5, cz + 10.5), (cx - 14.5, cz + 10.5)],
                               gmin, 28.0)


def _emit_smooth_curved_quad(scene, a, b, y0, y1, n, out_d, mat, uv_scale, t0, t1):
    """Emit curved wall quad with smooth vertex normals blended from neighboring angles (oval drum)."""
    ax = a[0] + n[0] * out_d
    az = a[1] + n[1] * out_d
    bx = b[0] + n[0] * out_d
    bz = b[1] + n[1] * out_d
    p0 = (ax, y0, az); p1 = (bx, y0, bz); p2 = (bx, y1, bz); p3 = (ax, y1, az)
    fn = (n[0], 0.0, n[1])
    pts, flipped = _flip_for_normal(scene, p0, p1, p2, p3, fn)
    loc = [scene.to_local(*p) for p in pts]
    inv = 1.0 / max(0.1, float(uv_scale))
    w = math.hypot(b[0] - a[0], b[1] - a[1]) * inv
    h = (y1 - y0) * inv
    uvs = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
    if flipped:
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=True)


def _add_arched_oval_window(scene, a, b, n, uc, yc_base, w, h_rect, n_radial, with_oculus=False):
    """Recessed stone-framed window with semicircular arched head conforming to oval drum chord a->b."""
    ux, uz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(ux, uz)
    if L < 1e-3:
        return
    ux /= L; uz /= L
    bx = a[0] + ux * uc
    bz = a[1] + uz * uc
    nx, nz = n
    fn = (nx, 0.0, nz)
    hw = w * 0.5
    r_arch = hw

    def pt(du, yy, outd):
        return (bx + ux * du + nx * outd, yy, bz + uz * du + nz * outd)

    # outer stone hood arch surround (recessed reveal)
    add_quad_world(scene, pt(-hw - 0.16, yc_base - 0.10, 0.035), pt(hw + 0.16, yc_base - 0.10, 0.035),
                   pt(hw + 0.16, yc_base + h_rect + r_arch + 0.16, 0.035), pt(-hw - 0.16, yc_base + h_rect + r_arch + 0.16, 0.035),
                   "KarlTrimDE", 2.0, expected_n=fn)
    # glass rectangle
    add_quad_world(scene, pt(-hw, yc_base, 0.075), pt(hw, yc_base, 0.075),
                   pt(hw, yc_base + h_rect, 0.075), pt(-hw, yc_base + h_rect, 0.075),
                   "THA7WindowAtlasDE", 1.6, expected_n=fn, uv_rect=(0.05, 0.05, 0.95, 0.95))
    # muntins (cross)
    add_quad_world(scene, pt(-0.045, yc_base, 0.10), pt(0.045, yc_base, 0.10),
                   pt(0.045, yc_base + h_rect, 0.10), pt(-0.045, yc_base + h_rect, 0.10), "WhiteFrameDE", 1.6, expected_n=fn)
    for frac in (0.36, 0.72):
        yy = yc_base + h_rect * frac
        add_quad_world(scene, pt(-hw, yy - 0.04, 0.10), pt(hw, yy - 0.04, 0.10),
                       pt(hw, yy + 0.04, 0.10), pt(-hw, yy + 0.04, 0.10), "WhiteFrameDE", 1.6, expected_n=fn)
    # semicircular arched glass head (5-segment fan)
    segs = 6
    prev_l = prev_r = None
    for k in range(segs + 1):
        ang = math.pi * (1.0 - k / float(segs))
        du = math.cos(ang) * r_arch
        dy = math.sin(ang) * r_arch
        add_quad_world(scene, pt(du - 0.04, yc_base + h_rect, 0.085), pt(du + 0.04, yc_base + h_rect, 0.085),
                       pt(du + 0.04, yc_base + h_rect + dy, 0.085), pt(du - 0.04, yc_base + h_rect + dy, 0.085),
                       "THA7WindowAtlasDE", 1.6, expected_n=fn, uv_rect=(0.2, 0.2, 0.8, 0.8))
    # arch rim block (crown)
    add_quad_world(scene, pt(-0.22, yc_base + h_rect + r_arch - 0.02, 0.06), pt(0.22, yc_base + h_rect + r_arch - 0.02, 0.06),
                   pt(0.26, yc_base + h_rect + r_arch + 0.32, 0.15), pt(-0.26, yc_base + h_rect + r_arch + 0.32, 0.15),
                   "KarlTrimDE", 1.8, expected_n=fn)
    if with_oculus:
        add_quad_world(scene, pt(-0.28, yc_base + h_rect + r_arch + 0.36, 0.07), pt(0.28, yc_base + h_rect + r_arch + 0.36, 0.07),
                       pt(0.28, yc_base + h_rect + r_arch + 0.88, 0.07), pt(-0.28, yc_base + h_rect + r_arch + 0.88, 0.07),
                       "THA7WindowAtlasDE", 1.2, expected_n=fn, uv_rect=(0.1, 0.1, 0.9, 0.9))


def add_karlsplatz_forecourt_apron(scene, kcx, kcz):
    """Cycle 5: crisp pale cobblestone Karlsplatz forecourt apron in front of Karlskirche's NW portico.
    Conformal 1.5m x 1.5m grid from portico steps NW toward Karlsplatz, skipping GM_ASPHALT, other
    buildings, and Karlskirche footprint, with dark granite border curb along outer edge."""
    fsb = scene.fsb
    S2 = 0.70710678
    ccx, ccz = kcx - S2 * (15.6 - 0.4) - S2 * 1.15, kcz - S2 * (15.6 - 0.4) - S2 * 1.15
    p_dx, p_dz = -S2, -S2
    # Grid covering NW approach/forecourt in world XZ (starts flush at z=-6648 where outer plaza grid ends -> 0 overlap)
    x0, x1, z0, z1 = 6438.0, 6496.0, -6648.0, -6608.0
    step = 1.75
    nx = int(math.ceil((x1 - x0) / step))
    nz = int(math.ceil((z1 - z0) / step))
    node_idx = {}
    node_y = {}

    def node(i, j):
        key = (i, j)
        if key in node_idx:
            return node_idx[key]
        wx = x0 + i * step
        wz = z0 + j * step
        gy = float(fsb.surface_y(wx, wz, mode="max_ground")) + 0.044
        node_y[key] = gy
        idx = scene.mesh.add_vert(*scene.to_local(wx, gy, wz))
        node_idx[key] = idx
        return idx

    inv = 1.0 / 2.6
    added = 0
    for i in range(nx):
        for j in range(nz):
            cx = x0 + (i + 0.5) * step
            cz = z0 + (j + 0.5) * step
            # skip anything inside/under the portico krepidoma + church footprint (dist along p_d < 1.45m)
            d_port = (cx - ccx) * p_dx + (cz - ccz) * p_dz
            if d_port < 1.45:
                continue
            # keep clear of other buildings (Filmpalast / Obere Karlsstrasse)
            if in_any_building(cx, cz, pad=0.22):
                continue
            ok = True
            for (dx_, dz_) in ((0.0, 0.0), (-step * 0.47, -step * 0.47), (step * 0.47, -step * 0.47),
                               (step * 0.47, step * 0.47), (-step * 0.47, step * 0.47)):
                px_, pz_ = cx + dx_, cz + dz_
                if fsb.has_asphalt_pad(px_, pz_, pad=0.16) or in_any_building(px_, pz_, pad=0.12):
                    ok = False
                    break
            if not ok:
                continue
            i00 = node(i, j)
            i10 = node(i + 1, j)
            i11 = node(i + 1, j + 1)
            i01 = node(i, j + 1)
            l00 = scene.mesh.verts[i00]
            l10 = scene.mesh.verts[i10]
            l01 = scene.mesh.verts[i01]
            e1 = (l10[0] - l00[0], l10[1] - l00[1])
            e2 = (l01[0] - l00[0], l01[1] - l00[1])
            idxs = [i00, i10, i11, i01]
            uvs = [((x0 + i * step) * inv, (z0 + j * step) * inv),
                   ((x0 + (i + 1) * step) * inv, (z0 + j * step) * inv),
                   ((x0 + (i + 1) * step) * inv, (z0 + (j + 1) * step) * inv),
                   ((x0 + i * step) * inv, (z0 + (j + 1) * step) * inv)]
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                idxs = [i00, i01, i11, i10]
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
            # pale sunlit limestone/granite cobble checkered pattern with subtle warm stone variation
            if (i + j) % 2 == 0:
                matp = "KarlCobbleDE"
            else:
                matp = "KarlCobbleWarmDE"
            scene.mesh.add_face(idxs, matp, uvs=uvs, smooth=False)
            added += 1
    # pale stone threshold apron step pad directly in front of portico krepidoma (3.4m x 8.5m)
    pg_y = float(fsb.surface_y(ccx + p_dx * 2.2, ccz + p_dz * 2.2, mode="max_ground"))
    t_x, t_z = -p_dz, p_dx
    for kt in (-3, -2, -1, 0, 1, 2, 3):
        cx_w = ccx + p_dx * 2.45 + t_x * kt * 1.25
        cz_w = ccz + p_dz * 2.45 + t_z * kt * 1.25
        if fsb.has_asphalt_pad(cx_w, cz_w, pad=0.25) or in_any_building(cx_w, cz_w, pad=0.25):
            continue
        gy_ = float(fsb.surface_y(cx_w, cz_w, mode="max_ground")) + 0.056
        # small flat stone threshold slab
        q = [(cx_w + t_x * 0.60 + p_dx * 0.55, gy_, cz_w + t_z * 0.60 + p_dz * 0.55),
             (cx_w - t_x * 0.60 + p_dx * 0.55, gy_, cz_w - t_z * 0.60 + p_dz * 0.55),
             (cx_w - t_x * 0.60 - p_dx * 0.55, gy_, cz_w - t_z * 0.60 - p_dz * 0.55),
             (cx_w + t_x * 0.60 - p_dx * 0.55, gy_, cz_w + t_z * 0.60 - p_dz * 0.55)]
        add_quad_up(scene, q[0], q[1], q[2], q[3], "KarlTrimDE", 1.8)
    print(f"  [Karlsplatz apron] pale forecourt quads={added}")
    return added


def build_altarplatz_oval_plaza(scene, karl_center_xz=None):
    """Karlsplatz oval plaza paving + pale forecourt apron + monument fountain + benches + trees + lamps."""
    cy = scene.fsb.surface_y(6465.0, -6687.0, mode="max_ground")
    # Conformal paving cells around Karlsplatz (handles FSB asphalt holes cleanly)
    # Cycle 5: stops flush at z=-6648 where pale forecourt apron begins (zero z-fight overlap)
    add_conformal_paving_grid(scene, 6434.0, 6498.0, -6720.0, -6648.0, step=4.0, pad=0.20, label="Karlsplatz")
    # Cycle 5: pale cobblestone forecourt apron right up to Karlskirche's NW portico steps
    # (covered the unmapped dark/grass FSB patch between z=-6634 and portico at z=-6621)
    if karl_center_xz is not None:
        add_karlsplatz_forecourt_apron(scene, karl_center_xz[0], karl_center_xz[1])
    # Circular fountain basin at center of Karlsplatz
    spot = find_clear_disc(scene, 6466.0, -6684.0, 2.4, search_r=12.0, step=1.5)
    if spot is None:
        spot = find_clear_disc(scene, 6466.0, -6684.0, 1.8, search_r=15.0, step=1.5)
    if spot is not None:
        add_circular_basin(scene, spot[0], spot[1], r_out=2.25, rim_h=0.55, with_figure=True)
        add_plaza_plaque(scene, spot[0] + 3.8, spot[1] + 0.4, "KARLSPLATZ", yaw_deg=0.0)
        print(f"  [Karlsplatz] fountain at ({spot[0]:.1f},{spot[1]:.1f})")
    # Benches (OSM + plaza edge)
    nb_b = 0
    for (bx, bz) in ((6467.32, -6637.06), (6471.26, -6635.6), (6460.0, -6680.0), (6474.0, -6692.0),
                     (6486.0, -6676.0), (6478.0, -6710.0), (6452.0, -6650.0),
                     (6484.0, -6652.0), (6487.0, -6676.0)):
        if scene.fsb.has_asphalt_pad(bx, bz, pad=0.6) or in_any_building(bx, bz, pad=0.5) or in_keep_clear(bx, bz, pad=0.5):
            continue
        try:
            furniture_de.add_german_park_bench(scene, (bx, bz), yaw=45.0, length=1.8, add_collider=False)
            nb_b += 1
        except Exception:
            pass
    # Native trees (validated clear of buildings & asphalt in main before build)
    nb_l = 0
    for (lx, lz) in ((6452.0, -6650.0), (6488.0, -6672.0), (6460.0, -6710.0), (6478.0, -6646.0)):
        if add_street_lamp(scene, lx, lz, min_dedup_m=12.0):
            nb_l += 1
    print(f"  [Karlsplatz] benches={nb_b} lamps={nb_l}")


# ---------------------------------------------------------------------------
# HERO 3: Galeria department store (custom block)
# ---------------------------------------------------------------------------

def build_galeria(scene, bld):
    """Cycle 2 Galeria department store:
    - Maximal asphalt-free rectangle cover inside the real LoD2 footprint (cell=1.5m, pad=0.30)
      with crisp dark-metal fascia seams, vertical mullion fins, 3 continuous upper ribbon bands,
      roof skylights and parapet coping.
    - Two smooth curved glazed corner curtain-wall drums at the NW corner (6390.8,-6766.7) and
      E corner (6451.2,-6825.9) with radius 7.5 m rising full height (5 glazed ribbon tiers +
      dark spandrels + curved roof parapet & corner GALERIA signage), verified 0 asphalt hits.
    - Integrates the previously skipped `Building_DEHE06180000xaIe` oval glazed atrium infill
      centered at (6373.5,-6822.8) (a=5.2, b=4.4, h=11.5m, glazed skylight dome) clear of GM_ASPHALT."""
    poly = [(float(p[0]), float(p[1])) for p in bld["polygon_world"]]
    fsb = scene.fsb
    cx = sum(p[0] for p in poly) / len(poly)
    cz = sum(p[1] for p in poly) / len(poly)
    S = 0.70710678

    def w2(u, v):
        return (cx + (u + v) * S, cz + (v - u) * S)

    cell = 1.5
    u0_v, v0_v = -47.0, -55.0
    nu, nv = int(96.0 / cell), int(98.0 / cell)
    us = [u0_v + (i + 0.5) * cell for i in range(nu)]
    vs = [v0_v + (j + 0.5) * cell for j in range(nv)]
    free = [[False] * nu for _ in range(nv)]
    for j, v in enumerate(vs):
        for i, u in enumerate(us):
            x0c, z0c = w2(u, v)
            if not point_in_poly(x0c, z0c, poly):
                continue
            ok = True
            for (du, dv) in ((0, 0), (-cell * 0.45, -cell * 0.45), (cell * 0.45, -cell * 0.45),
                             (cell * 0.45, cell * 0.45), (-cell * 0.45, cell * 0.45)):
                x, z = w2(u + du, v + dv)
                if fsb.has_asphalt_pad(x, z, pad=0.30):
                    ok = False
                    break
            free[j][i] = ok
    # greedy maximal rectangles
    rects = []
    work = [row[:] for row in free]
    for _ in range(50):
        heights = [0] * nu
        best = (0, 0, 0, 0, 0)
        for j in range(nv):
            for i in range(nu):
                heights[i] = heights[i] + 1 if work[j][i] else 0
            stack = []
            for i in range(nu + 1):
                h = heights[i] if i < nu else 0
                st_i = i
                while stack and stack[-1][1] > h:
                    si, sh = stack.pop()
                    area = sh * (i - si)
                    if area > best[0]:
                        best = (area, j - sh + 1, j, si, i - 1)
                    st_i = si
                stack.append((st_i, h))
        if best[0] < 4:
            break
        area, j0, j1, i0, i1 = best
        rects.append((i0, i1, j0, j1))
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                work[j][i] = False
    tot_area = sum((r[1] - r[0] + 1) * (r[3] - r[2] + 1) * cell * cell for r in rects)
    print(f"  [galeria] rects={len(rects)} total_area={tot_area:.0f}m2")
    if not rects:
        return False
    sign_mat = get_sign(scene, "GALERIA", bg=(22, 26, 32), fg=(250, 248, 240))
    sign_white = get_sign(scene, "GALERIA", bg=(248, 246, 240), fg=(20, 26, 32))
    sign_gold = get_sign(scene, "GALERIA", bg=(26, 24, 22), fg=(250, 216, 108))

    def gmin_rect(u0, u1, v0, v1):
        gs = []
        for uu in (u0, 0.5 * (u0 + u1), u1):
            for vv in (v0, 0.5 * (v0 + v1), v1):
                x, z = w2(uu, vv)
                gs.append(float(fsb.surface_y(x, z, mode="max_ground")))
        return min(gs)

    # Cycle 3: single unified horizontal eave datum across all 39 touching rects + corner drums
    # (eliminates step-seams between adjacent boxes whose local ground varies 166.2..172.3 m)
    GAL_EAVE_Y = 186.80

    def build_box(u0, u1, v0, v1, gmin, sign_side=None, skylight=False):
        y_skirt = gmin - 1.9
        # unified flat roof datum across all touching rects
        y_eave = GAL_EAVE_Y
        y_top = y_eave + 0.12
        y_par = y_eave + 0.74
        c00 = w2(u0, v0)
        c10 = w2(u1, v0)
        c11 = w2(u1, v1)
        c01 = w2(u0, v1)
        add_quad_up(scene, (c00[0], y_top, c00[1]), (c10[0], y_top, c10[1]),
                    (c11[0], y_top, c11[1]), (c01[0], y_top, c01[1]), "RoofMembraneDE", 2.5)
        corners = [c00, c10, c11, c01]
        names = ["front_v0", "right_u1", "back_v1", "left_u0"]
        ccx, ccz = w2(0.5 * (u0 + u1), 0.5 * (v0 + v1))
        for k in range(4):
            a = corners[k]
            b = corners[(k + 1) % 4]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz)
            if L < 0.3:
                continue
            nx, nz = -dz / L, dx / L
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            if (ccx - mx) * nx + (ccz - mz) * nz > 0.0:
                nx, nz = -nx, -nz
            nv_ = (nx, nz)
            ux, uz = dx / L, dz / L
            # dark polished granite plinth
            emit_wall_quad(scene, a, b, y_skirt, gmin + 0.72, nv_, 0.045, "concrete_conc", 2.2)
            # Cycle 4: full dark-bronze curtain-wall backing up to the unified eave datum (no cream plaster bands)
            emit_wall_quad(scene, a, b, gmin + 4.55, y_eave, nv_, 0.0, "BronzeCurtainDE", 2.6)
            # ground-floor shopfront frame + bright reflective glazing + warm lobby glow transom + fascia band
            y0g, y1g = gmin + 0.72, gmin + 4.55

            def gp(du, outd, yy):
                return (a[0] + ux * du + nx * outd, yy, a[1] + uz * du + nz * outd)

            add_quad_world(scene, gp(0.0, 0.02, y0g), gp(L, 0.02, y0g), gp(L, 0.02, y1g), gp(0.0, 0.02, y1g),
                           "DarkMetalFrameDE", 2.0, expected_n=(nx, 0.0, nz))
            # Cycle 5: bright sky-reflective display glazing + warm illuminated lobby transom band
            add_quad_world(scene, gp(0.14, 0.045, y0g + 0.12), gp(L - 0.14, 0.045, y0g + 0.12),
                           gp(L - 0.14, 0.045, y1g - 0.62), gp(0.14, 0.045, y1g - 0.62),
                           "GaleriaGlassDE", 1.8, expected_n=(nx, 0.0, nz), uv_rect=(0.02, 0.02, 0.98, 0.98))
            # warm interior mall lobby glow strip inside upper transom zone (soft luminous contrast)
            add_quad_world(scene, gp(0.16, 0.052, y1g - 1.26), gp(L - 0.16, 0.052, y1g - 1.26),
                           gp(L - 0.16, 0.052, y1g - 0.68), gp(0.16, 0.052, y1g - 0.68),
                           "LobbyGlowDE", 1.6, expected_n=(nx, 0.0, nz))
            # bright cream fascia beam with crisp GALERIA lettering across ground-floor lintel
            add_quad_world(scene, gp(0.0, 0.078, y1g - 0.62), gp(L, 0.078, y1g - 0.62), gp(L, 0.078, y1g + 0.14), gp(0.0, 0.078, y1g + 0.14),
                           "StoneTrimDE", 2.0, expected_n=(nx, 0.0, nz))
            # ground-floor mullions every ~3.4 m (crisp white vertical bay rhythm)
            n_mull = max(1, int(L / 3.4))
            for mi in range(1, n_mull):
                du_m = mi * (L / n_mull)
                add_quad_world(scene, gp(du_m - 0.095, 0.075, y0g), gp(du_m + 0.095, 0.075, y0g),
                               gp(du_m + 0.095, 0.075, y1g - 0.60), gp(du_m - 0.095, 0.075, y1g - 0.60),
                               "WhiteFrameDE", 1.5, expected_n=(nx, 0.0, nz))
            # horizontal transom bar midway up ground glass
            add_quad_world(scene, gp(0.12, 0.07, y1g - 1.32), gp(L - 0.12, 0.07, y1g - 1.32),
                           gp(L - 0.12, 0.07, y1g - 1.20), gp(0.12, 0.07, y1g - 1.20),
                           "WhiteFrameDE", 1.6, expected_n=(nx, 0.0, nz))
            # sharp dark recessed reveal groove line separating massing volumes
            emit_wall_quad(scene, a, b, y_eave - 0.12, y_eave + 0.08, nv_, 0.05, "DarkMetalFrameDE", 1.8)
            # parapet + crisp metal coping (warm anodized bronze parapet + cream/gold trim rail)
            emit_wall_quad(scene, a, b, y_eave + 0.08, y_par, nv_, 0.12, "BronzeCurtainDE", 2.4)
            emit_wall_quad(scene, a, b, y_par, y_par + 0.10, nv_, 0.20, "GoldLeafDE", 2.0)
            emit_wall_quad(scene, a, b, y_par + 0.10, y_par + 0.18, nv_, 0.22, "DarkMetalFrameDE", 2.0)
            # Cycle 4/5: continuous floor-to-eave bronze-champagne/glass spandrel curtain walling tiers
            # with bright sky-catching GaleriaGlassDE glazing ribbons evenly distributed to unified eave
            if L >= 5.0:
                y_f0_ = gmin + 5.05
                y_f1_ = y_eave - 0.30
                span_ = y_f1_ - y_f0_
                if span_ >= 2.6:
                    band_h_ = 2.40
                    n_fl = max(2, min(7, int(round(span_ / 3.05))))
                    gap_ = max(0.24, (span_ - n_fl * band_h_) / (n_fl + 1))
                    for fl in range(n_fl):
                        yy0 = y_f0_ + gap_ + fl * (band_h_ + gap_)
                        yy1 = yy0 + band_h_
                        if yy1 > y_f1_ + 0.01:
                            break
                        # bright reflective sky-catching glazing ribbon
                        add_quad_world(scene, gp(0.12, 0.045, yy0), gp(L - 0.12, 0.045, yy0),
                                       gp(L - 0.12, 0.045, yy1), gp(0.12, 0.045, yy1),
                                       "GaleriaGlassDE", 1.6, expected_n=(nx, 0.0, nz), uv_rect=(0.03, 0.03, 0.97, 0.97))
                        # crisp champagne/gold horizontal transom lines at bottom & top of each glazing ribbon
                        add_quad_world(scene, gp(0.0, 0.075, yy0 - 0.12), gp(L, 0.075, yy0 - 0.12),
                                       gp(L, 0.075, yy0), gp(0.0, 0.075, yy0),
                                       "StoneTrimDE", 1.8, expected_n=(nx, 0.0, nz))
                        add_quad_world(scene, gp(0.0, 0.075, yy1), gp(L, 0.075, yy1),
                                       gp(L, 0.075, yy1 + 0.12), gp(0.0, 0.075, yy1 + 0.12),
                                       "StoneTrimDE", 1.8, expected_n=(nx, 0.0, nz))
                        # vertical structural mullions across ribbon band (slim bronze fins)
                        nfin = max(2, int(L / 3.1))
                        for fi in range(0, nfin + 1):
                            du_f = fi * (L / nfin)
                            if du_f < 0.08 or du_f > L - 0.08:
                                continue
                            add_quad_world(scene, gp(du_f - 0.075, 0.085, yy0 - 0.10), gp(du_f + 0.075, 0.085, yy0 - 0.10),
                                           gp(du_f + 0.075, 0.085, yy1 + 0.10), gp(du_f - 0.075, 0.085, yy1 + 0.10),
                                           "DarkMetalFrameDE", 1.6, expected_n=(nx, 0.0, nz))
            if sign_side is not None and sign_side == names[k] and L >= 9.0:
                s0 = max(0.8, L * 0.08)
                s1 = L - s0
                # Cycle 6: bold illuminated cream sign fascia + crisp black GALERIA lettering + gold trim
                add_quad_world(scene, gp(s0, 0.13, y1g - 0.54), gp(s1, 0.13, y1g - 0.54),
                               gp(s1, 0.13, y1g + 0.68), gp(s0, 0.13, y1g + 0.68),
                               "GoldLeafDE", 2.0, expected_n=(nx, 0.0, nz))
                add_quad_world(scene, gp(s0 + 0.10, 0.155, y1g - 0.46), gp(s1 - 0.10, 0.155, y1g - 0.46),
                               gp(s1 - 0.10, 0.155, y1g + 0.60), gp(s0 + 0.10, 0.155, y1g + 0.60),
                               sign_white, 1.0, expected_n=(nx, 0.0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
            # Cycle 6: vertical bronze architectural fin relief on exposed street-facing curtain wall
            # (adds crisp 3D facade articulation between ribbon tiers)
            if sign_side is not None and sign_side == names[k] and L >= 12.0:
                n_fin_r = max(4, int(L / 4.2))
                for fi_ in range(1, n_fin_r):
                    du_r = fi_ * (L / n_fin_r)
                    add_quad_world(scene, gp(du_r - 0.09, 0.095, gmin + 5.15), gp(du_r + 0.09, 0.095, gmin + 5.15),
                                   gp(du_r + 0.09, 0.095, y_eave - 0.30), gp(du_r - 0.09, 0.095, y_eave - 0.30),
                                   "BronzeCurtainDE", 1.8, expected_n=(nx, 0.0, nz))
        if skylight and (u1 - u0) >= 5.0 and (v1 - v0) >= 6.0:
            for kf in (-0.22, 0.22):
                mu = 0.5 * (u0 + u1) + kf * (u1 - u0)
                c0 = w2(mu - 1.35, v0 + 2.2)
                c1 = w2(mu + 1.35, v0 + 2.2)
                c2 = w2(mu + 1.35, v1 - 2.2)
                c3 = w2(mu - 1.35, v1 - 2.2)
                add_quad_up(scene, (c0[0], y_top + 1.10, c0[1]), (c1[0], y_top + 1.10, c1[1]),
                            (c2[0], y_top + 1.10, c2[1]), (c3[0], y_top + 1.10, c3[1]), "SkylightGlassDE", 2.0)
                for cc in (c0, c1, c2, c3):
                    add_box_world(scene, cc[0] - 0.28, cc[0] + 0.28, y_top, y_top + 1.10, cc[1] - 0.28, cc[1] + 0.28,
                                  "DarkMetalFrameDE", 1.8, skip_bottom=True)
                # central skylight ridge
                add_box_world(scene, min(c0[0], c1[0]) - 0.1, max(c0[0], c1[0]) + 0.1, y_top + 1.08, y_top + 1.16,
                              c0[1] - 0.12, c0[1] + 0.12, "DarkMetalFrameDE", 1.8, skip_bottom=True)
        register_building_collider(scene, f"galeria_{int(u0)}_{int(v0)}",
                                   [c00, c10, c11, c01], gmin, 17.2)

    rect_uvs = []
    for ri, (i0, i1, j0, j1) in enumerate(rects):
        u0, u1 = u0_v + i0 * cell, u0_v + (i1 + 1) * cell
        v0, v1 = v0_v + j0 * cell, v0_v + (j1 + 1) * cell
        gmin = gmin_rect(u0, u1, v0, v1)
        # Cycle 6: place GALERIA fascia signs on EXPOSED street-facing (back_v1 / right_u1) faces.
        c00 = w2(u0, v0); c10 = w2(u1, v0); c11 = w2(u1, v1); c01 = w2(u0, v1)
        b1_mid = (0.5 * (c11[0] + c01[0]) + 0.7071 * 0.5, 0.5 * (c11[1] + c01[1]) + 0.7071 * 0.5)
        ru_mid = (0.5 * (c10[0] + c11[0]) + 0.7071 * 0.5, 0.5 * (c10[1] + c11[1]) - 0.7071 * 0.5)

        def _in_any_rect(px_, pz_):
            # Cycle 6b: uv is (dx-dz)*S, (dx+dz)*S (NOT halved: 0.5*(dx-dz)*S was wrong by 2x and
            # rejected the entire main street-facing rect 3 at v=41).
            uu_ = (px_ - cx) * S - (pz_ - cz) * S
            vv_ = (px_ - cx) * S + (pz_ - cz) * S
            for (a0, b0, c0, d0) in rect_uvs:
                if a0 + 0.05 < uu_ < c0 - 0.05 and b0 + 0.05 < vv_ < d0 - 0.05:
                    return True
            return False

        s_side = None
        if (u1 - u0) >= 9.0 and not _in_any_rect(b1_mid[0], b1_mid[1]):
            s_side = "back_v1"
        elif (v1 - v0) >= 9.0 and not _in_any_rect(ru_mid[0], ru_mid[1]):
            s_side = "right_u1"
        rect_uvs.append((u0, v0, u1, v1))
        build_box(u0, u1, v0, v1, gmin, sign_side=s_side, skylight=(ri < 6))

    # --- Cycle 2: smooth curved glazed corner curtain-wall drums at NW & E corners (R=7.5m) ---
    def build_corner_curtain_drum(Cx, Cz, ang_start_deg, ang_end_deg, R=7.5, sign_yaw_deg=0.0):
        fsb_ = scene.fsb
        nseg = 16
        a0 = math.radians(ang_start_deg)
        a1 = math.radians(ang_end_deg)
        # verify full outer arc clear of asphalt
        for k in range(nseg + 1):
            th = a0 + (a1 - a0) * k / nseg
            px = Cx + R * math.cos(th)
            pz = Cz + R * math.sin(th)
            if fsb_.has_asphalt_pad(px, pz, pad=0.35):
                print(f"  [galeria drum] skip at ({Cx:.1f},{Cz:.1f}) asph k={k}")
                return False
        gys = [float(fsb_.surface_y(Cx + R * 0.85 * math.cos(a0 + (a1 - a0) * k / 8.0),
                                    Cz + R * 0.85 * math.sin(a0 + (a1 - a0) * k / 8.0), mode="max_ground"))
               for k in range(9)]
        g0 = min(gys)
        # Cycle 3: unify curved drum roof datum to GAL_EAVE_Y so corner drum matches the 39-rect roof cleanly
        eave_y = GAL_EAVE_Y
        par_y = eave_y + 0.86
        skirt_y = g0 - 1.8
        # Build curved wall tiers: granite plinth, dark fascia, reflective dark THA7 glazed curtain-wall tiers
        # (no bright solid CurtainGlassDE competing with glazing!)
        tiers = [
            (skirt_y, g0 + 0.72, "concrete_conc", None),
            (g0 + 0.72, g0 + 4.55, "DarkMetalFrameDE", "GaleriaGlassDE"),
            (g0 + 4.55, eave_y, "BronzeCurtainDE", None),
        ]
        # evenly distribute full bronze-champagne/glazed curtain-wall bands up to unified eave datum
        y_d0_, y_d1_ = g0 + 5.05, eave_y
        span_d_ = y_d1_ - y_d0_
        if span_d_ > 2.4:
            n_band_ = max(2, min(6, int(round(span_d_ / 3.35))))
            gap_d_ = max(0.24, (span_d_ - n_band_ * 2.40) / (n_band_ + 1))
            for fl in range(n_band_):
                yb = y_d0_ + gap_d_ + fl * (2.40 + gap_d_)
                if yb + 2.40 > y_d1_ - 0.10:
                    break
                tiers.append((yb, yb + 2.40, "DarkMetalFrameDE", "GaleriaGlassDE"))
        tiers.append((eave_y, par_y, "BronzeCurtainDE", None))
        for si in range(nseg):
            th0 = a0 + (a1 - a0) * si / nseg
            th1 = a0 + (a1 - a0) * (si + 1) / nseg
            pa = (Cx + R * math.cos(th0), Cz + R * math.sin(th0))
            pb = (Cx + R * math.cos(th1), Cz + R * math.sin(th1))
            dx, dz = pb[0] - pa[0], pb[1] - pa[1]
            L = math.hypot(dx, dz) or 1.0
            nx, nz = dz / L, -dx / L
            mx, mz = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1])
            if (mx - Cx) * nx + (mz - Cz) * nz < 0.0:
                nx, nz = -nx, -nz
            for (y0, y1, mat, glass_m) in tiers:
                out_d_ = -0.035 if (mat == "BronzeCurtainDE" and glass_m is None) else 0.0
                emit_wall_quad(scene, pa, pb, y0, y1, (nx, nz), out_d_, mat, 2.2)
                if glass_m is not None and (y1 - y0) > 0.6:
                    # bright sky-reflective glazed curtain ribbon + warm chamfered transom trim
                    emit_wall_quad(scene, pa, pb, y0 + 0.10, y1 - 0.08, (nx, nz), 0.04, glass_m, 1.6)
                    emit_wall_quad(scene, pa, pb, y0, y0 + 0.10, (nx, nz), 0.065, "StoneTrimDE", 1.8)
                    emit_wall_quad(scene, pa, pb, y1 - 0.10, y1 - 0.02, (nx, nz), 0.065, "StoneTrimDE", 1.8)
            # vertical stainless mullion fin on each segment boundary
            if si % 2 == 0:
                add_cyl_world(scene, pa[0] + nx * 0.04, pa[1] + nz * 0.04, g0 + 0.72, eave_y, 0.085,
                              "GalvSteelDE", segs=6, tile=1.5, cap_top=False)
            # curved roof deck wedge to center at unified eave datum
            add_tri_up(scene, (Cx, eave_y + 0.14, Cz), (pa[0], eave_y + 0.14, pa[1]), (pb[0], eave_y + 0.14, pb[1]),
                       "RoofMembraneDE", 2.0)
        # Cycle 4: stronger curved corner canopy ring above ground floor (proud 2.05 m, 0.34 m thick,
        # stepped bronze fascia + warm cream soffit + recessed LED cove strip + slim tension rods; 0 asphalt hits)
        can_y0, can_y1 = g0 + 4.22, g0 + 4.56
        R_can = R + 2.05
        for si in range(nseg):
            th0 = a0 + (a1 - a0) * si / nseg
            th1 = a0 + (a1 - a0) * (si + 1) / nseg
            pa = (Cx + R * math.cos(th0), Cz + R * math.sin(th0))
            pb = (Cx + R * math.cos(th1), Cz + R * math.sin(th1))
            qa = (Cx + R_can * math.cos(th0), Cz + R_can * math.sin(th0))
            qb = (Cx + R_can * math.cos(th1), Cz + R_can * math.sin(th1))
            qa2 = (Cx + (R_can + 0.14) * math.cos(th0), Cz + (R_can + 0.14) * math.sin(th0))
            qb2 = (Cx + (R_can + 0.14) * math.cos(th1), Cz + (R_can + 0.14) * math.sin(th1))
            # top roof deck of canopy
            add_quad_up(scene, (pa[0], can_y1, pa[1]), (pb[0], can_y1, pb[1]),
                        (qb[0], can_y1, qb[1]), (qa[0], can_y1, qa[1]), "DarkMetalFrameDE", 2.0)
            # upper stepped bronze fascia lip
            add_quad_up(scene, (qa[0], can_y1 + 0.10, qa[1]), (qb[0], can_y1 + 0.10, qb[1]),
                        (qb2[0], can_y1 + 0.10, qb2[1]), (qa2[0], can_y1 + 0.10, qa2[1]), "BronzeCurtainDE", 1.8)
            add_quad_world(scene, (qa2[0], can_y1 - 0.06, qa2[1]), (qb2[0], can_y1 - 0.06, qb2[1]),
                           (qb2[0], can_y1 + 0.10, qb2[1]), (qa2[0], can_y1 + 0.10, qa2[1]), "BronzeCurtainDE", 1.8,
                           expected_n=(qa2[0] - Cx, 0.0, qa2[1] - Cz))
            # main outer fascia riser (dark bronze)
            add_quad_world(scene, (qa[0], can_y0, qa[1]), (qb[0], can_y0, qb[1]),
                           (qb[0], can_y1, qb[1]), (qa[0], can_y1, qa[1]), "DarkMetalFrameDE", 2.0,
                           expected_n=(qa[0] - Cx, 0.0, qa[1] - Cz))
            # bright cream-white soffit underside
            add_quad_world(scene, (qa[0], can_y0, qa[1]), (pa[0], can_y0, pa[1]),
                           (pb[0], can_y0, pb[1]), (qb[0], can_y0, qb[1]), "StoneTrimDE", 2.0,
                           expected_n=(0.0, -1.0, 0.0))
            # thin warm LED cove band recessed along outer soffit edge
            qa_c = (Cx + (R_can - 0.10) * math.cos(th0), Cz + (R_can - 0.10) * math.sin(th0))
            qb_c = (Cx + (R_can - 0.10) * math.cos(th1), Cz + (R_can - 0.10) * math.sin(th1))
            qa_c2 = (Cx + (R_can - 0.24) * math.cos(th0), Cz + (R_can - 0.24) * math.sin(th0))
            qb_c2 = (Cx + (R_can - 0.24) * math.cos(th1), Cz + (R_can - 0.24) * math.sin(th1))
            add_quad_world(scene, (qa_c[0], can_y0 - 0.012, qa_c[1]), (qb_c[0], can_y0 - 0.012, qb_c[1]),
                           (qb_c2[0], can_y0 - 0.012, qb_c2[1]), (qa_c2[0], can_y0 - 0.012, qa_c2[1]), "LampWarmDE", 1.2,
                           expected_n=(0.0, -1.0, 0.0))
        # slim galvanized diagonal tension rods supporting canopy from outer upper curtain-wall ring
        for fi_ in (0, 4, 8, 12, 16):
            th_r = a0 + (a1 - a0) * fi_ / float(nseg)
            ux_, uz_ = math.cos(th_r), math.sin(th_r)
            tx_, tz_ = -uz_, ux_
            r_hi, r_lo = R + 0.14, R_can - 0.18
            p_hi = (Cx + ux_ * r_hi, g0 + 8.55, Cz + uz_ * r_hi)
            p_lo = (Cx + ux_ * r_lo, can_y1 + 0.08, Cz + uz_ * r_lo)
            hw_rod = 0.055

            def _emit_rod_ribbon(wx_, wz_, out_n):
                a0_ = (p_hi[0] - wx_ * hw_rod, p_hi[1], p_hi[2] - wz_ * hw_rod)
                a1_ = (p_hi[0] + wx_ * hw_rod, p_hi[1], p_hi[2] + wz_ * hw_rod)
                b1_ = (p_lo[0] + wx_ * hw_rod, p_lo[1], p_lo[2] + wz_ * hw_rod)
                b0_ = (p_lo[0] - wx_ * hw_rod, p_lo[1], p_lo[2] - wz_ * hw_rod)
                add_quad_world(scene, a0_, a1_, b1_, b0_, "GalvSteelDE", 1.4, expected_n=out_n)
                add_quad_world(scene, b0_, b1_, a1_, a0_, "GalvSteelDE", 1.4, expected_n=(-out_n[0], -out_n[1], -out_n[2]))

            _emit_rod_ribbon(ux_, uz_, (tx_, 0.0, tz_))
            _emit_rod_ribbon(tx_, tz_, (ux_, 0.0, uz_))
        # corner curved parapet coping strip
        for si in range(nseg):
            th0 = a0 + (a1 - a0) * si / nseg
            th1 = a0 + (a1 - a0) * (si + 1) / nseg
            pa = (Cx + R * math.cos(th0), Cz + R * math.sin(th0))
            pb = (Cx + R * math.cos(th1), Cz + R * math.sin(th1))
            qa = (Cx + (R + 0.26) * math.cos(th0), Cz + (R + 0.26) * math.sin(th0))
            qb = (Cx + (R + 0.26) * math.cos(th1), Cz + (R + 0.26) * math.sin(th1))
            add_quad_up(scene, (pa[0], par_y + 0.06, pa[1]), (pb[0], par_y + 0.06, pb[1]),
                        (qb[0], par_y + 0.06, qb[1]), (qa[0], par_y + 0.06, qa[1]), "StoneTrimDE", 2.0)
            add_quad_world(scene, (qa[0], par_y, qa[1]), (qb[0], par_y, qb[1]),
                           (qb[0], par_y + 0.22, qb[1]), (qa[0], par_y + 0.22, qa[1]), "DarkMetalFrameDE", 2.0,
                           expected_n=(qa[0] - Cx, 0.0, qa[1] - Cz))
        # curved top-corner bright illuminated GALERIA sign band on upper fascia (gold border + cream-white panel)
        if sign_white is not None:
            th_m = 0.5 * (a0 + a1)
            sx_ = Cx + (R + 0.14) * math.cos(th_m)
            sz_ = Cz + (R + 0.14) * math.sin(th_m)
            tnx, tnz = math.cos(th_m), math.sin(th_m)
            ttx, ttz = -tnz, tnx
            hw_s = R * math.sin(0.5 * (a1 - a0)) * 0.90
            y_s0 = g0 + 4.62
            y_s1 = g0 + 5.46
            add_quad_world(scene, (sx_ - ttx * hw_s, y_s0, sz_ - ttz * hw_s),
                           (sx_ + ttx * hw_s, y_s0, sz_ + ttz * hw_s),
                           (sx_ + ttx * hw_s, y_s1, sz_ + ttz * hw_s),
                           (sx_ - ttx * hw_s, y_s1, sz_ - ttz * hw_s),
                           "GoldLeafDE", 1.8, expected_n=(tnx, 0.0, tnz))
            add_quad_world(scene, (sx_ - ttx * (hw_s - 0.10) + tnx * 0.03, y_s0 + 0.06, sz_ - ttz * (hw_s - 0.10) + tnz * 0.03),
                           (sx_ + ttx * (hw_s - 0.10) + tnx * 0.03, y_s0 + 0.06, sz_ + ttz * (hw_s - 0.10) + tnz * 0.03),
                           (sx_ + ttx * (hw_s - 0.10) + tnx * 0.03, y_s1 - 0.06, sz_ + ttz * (hw_s - 0.10) + tnz * 0.03),
                           (sx_ - ttx * (hw_s - 0.10) + tnx * 0.03, y_s1 - 0.06, sz_ - ttz * (hw_s - 0.10) + tnz * 0.03),
                           sign_white, 1.0, expected_n=(tnx, 0.0, tnz), uv_rect=(0.0, 0.0, 1.0, 1.0))
        return True

    # NW corner (6390.8,-6766.7): outward arc spans 45 deg (NE-E) to 135 deg (NW-SE)? compute: center of fillet is south of corner:
    # fillet center = (6390.85, -6777.3) for R=7.5 -> tangent points angle 45 deg (east) to 135 deg (west)
    drum_nw = build_corner_curtain_drum(6390.85, -6777.30, 45.0, 135.0, R=7.5)
    # E corner (6451.2,-6825.9): fillet center = (6439.95, -6825.95) -> tangent points at 45 deg (-45) to 135? outward faces East/NE/SE: from -45 to +45
    drum_e = build_corner_curtain_drum(6439.95, -6825.95, -45.0, 45.0, R=7.5)
    print(f"  [galeria] curved_drums nw={drum_nw} e={drum_e}")

    # --- Cycle 2: recover Building_DEHE06180000xaIe as oval glazed atrium infill (5.2 x 4.4 m, h=11.5 m) ---
    xa_cx, xa_cz = 6373.54, -6822.78
    xa_a, xa_b = 5.20, 4.40
    xgs = [float(fsb.surface_y(xa_cx + 5.0 * math.cos(math.tau * k / 12.0), xa_cz + 4.2 * math.sin(math.tau * k / 12.0), mode="max_ground"))
           for k in range(12)]
    xg0 = min(xgs)
    xgmax = max(xgs)
    xsegs = 24
    # Cycle 3: unify atrium cap datum to Galeria unified eave so skylight pokes cleanly through roof plane
    xeave = GAL_EAVE_Y + 0.20
    for k in range(xsegs):
        t0 = math.tau * k / xsegs
        t1 = math.tau * (k + 1) / xsegs
        x0 = xa_cx + xa_a * math.cos(t0); z0 = xa_cz + xa_b * math.sin(t0)
        x1 = xa_cx + xa_a * math.cos(t1); z1 = xa_cz + xa_b * math.sin(t1)
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz) or 1.0
        nx, nz = dz / L, -dx / L
        if (0.5 * (x0 + x1) - xa_cx) * nx + (0.5 * (z0 + z1) - xa_cz) * nz < 0.0:
            nx, nz = -nx, -nz
        pa, pb = (x0, z0), (x1, z1)
        # base plinth / dark frame / glazed drum / cornice
        emit_wall_quad(scene, pa, pb, xg0 - 1.7, xg0 + 0.65, (nx, nz), 0.04, "concrete_conc", 2.2)
        emit_wall_quad(scene, pa, pb, xg0 + 0.65, xg0 + 3.7, (nx, nz), 0.0, "DarkMetalFrameDE", 2.0)
        emit_wall_quad(scene, pa, pb, xg0 + 0.85, xg0 + 3.55, (nx, nz), 0.035, "GaleriaGlassDE", 1.6)
        emit_wall_quad(scene, pa, pb, xg0 + 2.65, xg0 + 3.25, (nx, nz), 0.042, "LobbyGlowDE", 1.5)
        emit_wall_quad(scene, pa, pb, xg0 + 3.7, xeave, (nx, nz), 0.0, "BronzeCurtainDE", 2.2)
        emit_wall_quad(scene, pa, pb, xg0 + 4.35, xeave - 0.85, (nx, nz), 0.035, "GaleriaGlassDE", 1.6)
        for sy_ in (xg0 + 6.45, xg0 + 8.45, xg0 + 10.45, xg0 + 12.45):
            if sy_ < xeave - 0.5:
                emit_wall_quad(scene, pa, pb, sy_, sy_ + 0.34, (nx, nz), 0.07, "DarkMetalFrameDE", 1.8)
        emit_wall_quad(scene, pa, pb, xeave - 0.45, xeave + 0.25, (nx, nz), 0.16, "StoneTrimDE", 2.0)
    # glazed skylight dome cap on xaIe atrium rising gently above Galeria roof
    add_cyl_world(scene, xa_cx, xa_cz, xeave + 0.15, xeave + 1.45, 3.4, "SkylightGlassDE", segs=16, tile=2.0, cap_top=True)
    add_cyl_world(scene, xa_cx, xa_cz, xeave + 1.45, xeave + 2.15, 1.65, "DarkMetalFrameDE", segs=16, tile=1.8, cap_top=True)
    register_mask_disjoint(scene, xa_cx - 6.2, xa_cx + 6.2, xa_cz - 5.6, xa_cz + 5.6, label="Galeria_xaIe_atrium")
    register_building_collider(scene, "galeria_xaIe_atrium",
                               [(xa_cx - 4.4, xa_cz - 3.8), (xa_cx + 4.4, xa_cz - 3.8),
                                (xa_cx + 4.4, xa_cz + 3.8), (xa_cx - 4.4, xa_cz + 3.8)],
                               xg0, 13.5)
    register_mask_disjoint(scene, min(p[0] for p in poly) - 0.55, max(p[0] for p in poly) + 0.55,
                           min(p[1] for p in poly) - 0.55, max(p[1] for p in poly) + 0.55, label="Galeria")
    return True


def _is_road_surface(fsb, x, z, pad=0.05):
    if fsb.has_asphalt_pad(x, z, pad=pad):
        return True
    return bool(fsb.mats_at(x, z) & {2, 3})


def _gm_asphalt_y(fsb, x, z):
    hits = fsb.hits_at(x, z)
    ys = [float(y) for m, y, _ in hits if m == 0]
    return max(ys) if ys else None


def add_tram_corridor(scene, fsb_data, bbox):
    bx0, bx1, bz0, bz1 = bbox
    fsb = scene.fsb
    rails = fsb_data.get("tram_rails") or []
    seen = set()
    long_rails = []
    seg_count = 0
    for r in rails:
        pts = r.get("pts") or []
        if len(pts) < 2:
            continue
        key = (round(pts[0][0], 1), round(pts[0][2], 1), round(pts[-1][0], 1), round(pts[-1][2], 1))
        key2 = (key[2], key[3], key[0], key[1])
        if key in seen or key2 in seen:
            continue
        seen.add(key)
        long_rails.append(r)
        length = float(r.get("length_m") or 0.0)
        make_bed = (length >= 55.0)
        for i in range(len(pts) - 1):
            x0, _, z0 = pts[i]
            x1, _, z1 = pts[i + 1]
            # clip to bbox: skip segs fully outside
            if max(x0, x1) < bx0 + 1.0 or min(x0, x1) > bx1 - 1.0 or max(z0, z1) < bz0 + 1.0 or min(z0, z1) > bz1 - 1.0:
                continue
            dx, dz = x1 - x0, z1 - z0
            L = math.hypot(dx, dz)
            if L < 0.25:
                continue
            # clip endpoints inside bbox
            xa, za, xb, zb = x0, z0, x1, z1
            if not (bx0 + 0.8 <= xa <= bx1 - 0.8 and bz0 + 0.8 <= za <= bz1 - 0.8):
                mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
                if not (bx0 + 1.0 <= mx <= bx1 - 1.0 and bz0 + 1.0 <= mz <= bz1 - 1.0):
                    continue
                xa, za, xb, zb = mx, mz, x1, z1
                dx, dz = xb - xa, zb - za
                L = math.hypot(dx, dz)
                if L < 0.25:
                    continue
            if not (bx0 + 0.8 <= xb <= bx1 - 0.8 and bz0 + 0.8 <= zb <= bz1 - 0.8):
                mx, mz = 0.5 * (xa + xb), 0.5 * (za + zb)
                if not (bx0 + 1.0 <= mx <= bx1 - 1.0 and bz0 + 1.0 <= mz <= bz1 - 1.0):
                    continue
                xb, zb = mx, mz
                dx, dz = xb - xa, zb - za
                L = math.hypot(dx, dz)
                if L < 0.25:
                    continue
            if not (_is_road_surface(fsb, xa, za, 0.05) and _is_road_surface(fsb, xb, zb, 0.05)):
                continue
            # subdivide into <= 3.0m chunks so every vertex samples exact GM_ASPHALT elevation
            nsub = max(1, int(math.ceil(L / 3.0)))
            ux, uz = dx / L, dz / L
            vx, vz = -uz * 0.042, ux * 0.042
            bw = 1.30
            bxv, bzv = -uz * bw, ux * bw
            for si in range(nsub):
                t0 = si / float(nsub)
                t1 = (si + 1) / float(nsub)
                sx0 = xa + dx * t0
                sz0 = za + dz * t0
                sx1 = xa + dx * t1
                sz1 = za + dz * t1
                ry0 = _gm_asphalt_y(fsb, sx0, sz0)
                ry1 = _gm_asphalt_y(fsb, sx1, sz1)
                if ry0 is None or ry1 is None:
                    continue
                ry0 += 0.015
                ry1 += 0.015
                add_quad_world(scene, (sx0 + vx, ry0, sz0 + vz), (sx0 - vx, ry0, sz0 - vz),
                               (sx1 - vx, ry1, sz1 - vz), (sx1 + vx, ry1, sz1 + vz),
                               "RM_TramRailSteel", 1.0, expected_n=(0.0, 1.0, 0.0))
                seg_count += 1
                if make_bed:
                    pts_c = [(sx0 - bxv, sz0 - bzv), (sx0 + bxv, sz0 + bzv), (sx1 + bxv, sz1 + bzv), (sx1 - bxv, sz1 - bzv)]
                    cy0 = _gm_asphalt_y(fsb, sx0, sz0)
                    cy1 = _gm_asphalt_y(fsb, sx1, sz1)
                    if cy0 is None or cy1 is None:
                        continue
                    if not all(fsb.is_asphalt(px, pz) for px, pz in pts_c):
                        # shrink width to 0.45m if only inner strip is strictly asphalt
                        bxv2, bzv2 = -uz * 0.45, ux * 0.45
                        pts_c2 = [(sx0 - bxv2, sz0 - bzv2), (sx0 + bxv2, sz0 + bzv2), (sx1 + bxv2, sz1 + bzv2), (sx1 - bxv2, sz1 - bzv2)]
                        if not all(fsb.is_asphalt(px, pz) for px, pz in pts_c2):
                            continue
                        pts_c = pts_c2
                    ya = cy0 + 0.011
                    yb2 = cy1 + 0.011
                    add_quad_world(scene, (pts_c[0][0], ya, pts_c[0][1]), (pts_c[3][0], yb2, pts_c[3][1]),
                                   (pts_c[2][0], yb2, pts_c[2][1]), (pts_c[1][0], ya, pts_c[1][1]),
                                   "FS_DRIVABLE_TramCobbleBed", 2.2, expected_n=(0.0, 1.0, 0.0))
    print(f"  [tram] rails={len(long_rails)} rail_segs={seg_count}")
    return long_rails


def add_catenary(scene, long_rails, bbox):
    fsb = scene.fsb
    bx0, bx1, bz0, bz1 = bbox
    masts = 0
    wires = 0
    for ri, r in enumerate(long_rails):
        length = float(r.get("length_m") or 0.0)
        if length < 85.0:
            continue
        pts = r.get("pts") or []
        # resample track axis every ~26 m
        cum = [0.0]
        for i in range(len(pts) - 1):
            cum.append(cum[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][2] - pts[i][2]))
        total = cum[-1]
        if total < 30.0:
            continue
        n_st = max(2, int(total / 24.0) + 1)

        def at_s(s_t):
            s_t = max(0.0, min(total, s_t))
            for i in range(len(pts) - 1):
                if cum[i] <= s_t <= cum[i + 1] or i == len(pts) - 2:
                    seg = max(1e-6, cum[i + 1] - cum[i])
                    t = (s_t - cum[i]) / seg
                    return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t,
                            pts[i][2] + (pts[i + 1][2] - pts[i][2]) * t)
            return (pts[-1][0], pts[-1][2])

        stations = [at_s(total * k / float(n_st - 1)) for k in range(n_st)]
        # wires: contact + messenger
        wy_c = []
        wy_m = []
        for (wx, wz) in stations:
            if not (bx0 + 1.0 <= wx <= bx1 - 1.0 and bz0 + 1.0 <= wz <= bz1 - 1.0):
                wy_c.append(None)
                wy_m.append(None)
                continue
            gy = float(fsb.surface_y(wx, wz, mode="max_ground"))
            wy_c.append((wx, gy + 5.65, wz))
            wy_m.append((wx, gy + 6.30, wz))
        for k in range(len(stations) - 1):
            a_c = wy_c[k]
            b_c = wy_c[k + 1]
            if a_c is None or b_c is None:
                continue
            dx = b_c[0] - a_c[0]
            dz = b_c[2] - a_c[2]
            L = math.hypot(dx, dz)
            if L < 0.5:
                continue
            vx, vz = -dz / L * 0.035, dx / L * 0.035
            add_quad_world(scene, (a_c[0] + vx, a_c[1], a_c[2] + vz), (a_c[0] - vx, a_c[1], a_c[2] - vz),
                           (b_c[0] - vx, b_c[1], b_c[2] - vz), (b_c[0] + vx, b_c[1], b_c[2] + vz),
                           "CatenaryWireDE", 1.0, expected_n=(0.0, 1.0, 0.0))
            # messenger wire (slightly higher)
            a_m = wy_m[k]
            b_m = wy_m[k + 1]
            add_quad_world(scene, (a_m[0] + vx, a_m[1], a_m[2] + vz), (a_m[0] - vx, a_m[1], a_m[2] - vz),
                           (b_m[0] - vx, b_m[1], b_m[2] - vz), (b_m[0] + vx, b_m[1], b_m[2] + vz),
                           "CatenaryWireDE", 1.0, expected_n=(0.0, 1.0, 0.0))
            # droppers at intermediate
            if k % 1 == 0:
                for frac in (0.5,):
                    mx = a_c[0] + dx * frac
                    mz = a_c[2] + dz * frac
                    ylo = a_c[1] + (b_c[1] - a_c[1]) * frac
                    yhi = a_m[1] + (b_m[1] - a_m[1]) * frac
                    add_cyl_world(scene, mx, mz, ylo, yhi, 0.014, "CatenaryWireDE", segs=4, tile=1.0, cap_top=False)
            wires += 1
        # masts every other station, alternating side
        for k in range(0, len(stations), 2):
            wx, wz = stations[k]
            if not (bx0 + 3.0 <= wx <= bx1 - 3.0 and bz0 + 3.0 <= wz <= bz1 - 3.0):
                continue
            k2 = min(k + 1, len(stations) - 1)
            k0 = max(k - 1, 0)
            tx = stations[k2][0] - stations[k0][0]
            tz = stations[k2][1] - stations[k0][1]
            TL = math.hypot(tx, tz) or 1.0
            tx /= TL
            tz /= TL
            side = 1.0 if ((k // 2 + ri) % 2 == 0) else -1.0
            found = None
            for off in (4.2, 4.8, 5.5, 6.4):
                for sd in (side, -side):
                    mx = wx + (-tz) * off * sd
                    mz = wz + (tx) * off * sd
                    if not (bx0 + 1.5 <= mx <= bx1 - 1.5 and bz0 + 1.5 <= mz <= bz1 - 1.5):
                        continue
                    if (not fsb.has_asphalt_pad(mx, mz, pad=0.85)) and (not in_any_building(mx, mz, pad=0.6)) and (not in_keep_clear(mx, mz, pad=0.6)):
                        found = (mx, mz)
                        break
                if found:
                    break
            if not found:
                continue
            mx, mz = found
            gy = float(fsb.surface_y(mx, mz, mode="max_ground"))
            add_cyl_world(scene, mx, mz, gy - 0.6, gy + 8.9, 0.11, "GalvSteelDE", segs=8, tile=1.8, cap_top=True)
            add_cyl_world(scene, mx, mz, gy - 0.15, gy + 0.55, 0.19, "plinth_dark_de", segs=8, tile=1.5, cap_top=True)
            # arm toward track point (wx,wz)
            ex, ez = wx, wz
            y_arm = gy + 7.62
            # horizontal box approx
            add_box_world(scene, min(mx, ex) - 0.09, max(mx, ex) + 0.09, y_arm, y_arm + 0.13,
                          min(mz, ez) - 0.09, max(mz, ez) + 0.09, "GalvSteelDE", 1.6, skip_bottom=True)
            # stay rod higher
            add_box_world(scene, min(mx, ex) - 0.05, max(mx, ex) + 0.05, y_arm + 0.62, y_arm + 0.70,
                          min(mz, ez) - 0.05, max(mz, ez) + 0.05, "GalvSteelDE", 1.6, skip_bottom=True)
            # dropper to contact wire
            gy_t = float(fsb.surface_y(wx, wz, mode="max_ground"))
            add_cyl_world(scene, wx, wz, gy_t + 5.68, y_arm + 0.02, 0.035, "CatenaryWireDE", segs=5, tile=1.0, cap_top=False)
            masts += 1
    print(f"  [catenary] masts={masts} wire_quads={wires}")


def add_tram_platforms_and_stops(scene, fsb_data):
    fsb = scene.fsb
    plats = (fsb_data.get("stops") or {}).get("platforms") or []
    places = (fsb_data.get("stops") or {}).get("places") or []
    # platforms as conformal strips
    for pi, plat in enumerate(plats):
        pts = [(float(p[0]), float(p[1])) for p in plat.get("pts", [])]
        if len(pts) < 4:
            continue
        # farthest pair
        best = (0.0, pts[0], pts[0])
        for a in pts:
            for b in pts:
                d = math.hypot(a[0] - b[0], a[1] - b[1])
                if d > best[0]:
                    best = (d, a, b)
        Ltot = best[0]
        if Ltot < 6.0:
            continue
        a, b = best[1], best[2]
        ux, uz = (b[0] - a[0]) / Ltot, (b[1] - a[1]) / Ltot
        vx, vz = -uz, ux
        half_w = 0.95
        nseg = max(2, int(Ltot / 4.0))
        t_start = 0.06
        t_end = 0.94
        for k in range(nseg):
            t0 = t_start + (t_end - t_start) * k / nseg
            t1 = t_start + (t_end - t_start) * (k + 1) / nseg
            ax = a[0] + ux * Ltot * t0
            az = a[1] + uz * Ltot * t0
            bx = a[0] + ux * Ltot * t1
            bz = a[1] + uz * Ltot * t1
            corners = [(ax - vx * half_w, az - vz * half_w), (ax + vx * half_w, az + vz * half_w),
                       (bx + vx * half_w, bz + vz * half_w), (bx - vx * half_w, bz - vz * half_w)]
            if any(fsb.has_asphalt_pad(cx, cz, pad=0.06) for cx, cz in corners):
                continue
            ys = [float(fsb.surface_y(cx, cz, mode="max_ground")) + 0.035 for cx, cz in corners]
            p0 = (corners[0][0], ys[0], corners[0][1])
            p1 = (corners[3][0], ys[3], corners[3][1])
            p2 = (corners[2][0], ys[2], corners[2][1])
            p3 = (corners[1][0], ys[1], corners[1][1])
            # side skirt down 0.4 to ground (curb) on both long edges -> keep simple: just slab top + 0.35 deep edge
            add_quad_up(scene, p0, p1, p2, p3, "concrete_block_de", 2.0)
            # outer long edges as thin vertical skirt down 0.30 (curb-like)
            for (c0, c1, y0, y1) in ((corners[0], corners[3], ys[0], ys[3]), (corners[1], corners[2], ys[1], ys[2])):
                pass
    # NVV stop pylons near each platform end
    placed = 0
    for pi, plat in enumerate(plats):
        pts = [(float(p[0]), float(p[1])) for p in plat.get("pts", [])]
        if len(pts) < 4:
            continue
        best = (0.0, pts[0], pts[0])
        for a in pts:
            for b in pts:
                d = math.hypot(a[0] - b[0], a[1] - b[1])
                if d > best[0]:
                    best = (d, a, b)
        for endp in (best[1], best[2]):
            if pi >= 3 and endp is best[2]:
                continue
            wx, wz = safe_spot(scene, endp[0], endp[1], pad=0.75, max_r=5.0)
            if fsb.has_asphalt_pad(wx, wz, pad=0.55) or in_any_building(wx, wz, pad=0.5):
                continue
            if any(math.hypot(wx - px.get("pos_xz", (1e9, 1e9))[0], wz - px.get("pos_xz", (1e9, 1e9))[1]) < 6.0 for px in scene.prop_anchors):
                continue
            try:
                furniture_de.add_nvv_stop_pylon(scene, pos_xz=(wx, wz), yaw=0.0, base_y=None, add_collider=True)
                placed += 1
            except Exception as exc:
                print("  [warn] pylon:", exc)
    # bus shelters (glass) only on fully asphalt-free clear pads near stop places
    shelters = 0
    for pl in places[:2]:
        cands = []
        for dxp in (0.0, 3.0, -3.0, 5.0, -5.0, 7.0, -7.0):
            for dzp in (0.0, 3.0, -3.0, 5.0, -5.0, 7.0, -7.0):
                cands.append((dxp * dxp + dzp * dzp, float(pl["x"]) + dxp, float(pl["z"]) + dzp))
        cands.sort()
        for _, wx, wz in cands:
            ok = True
            for (su, sv) in ((-2.4, -0.9), (2.4, -0.9), (2.4, 0.9), (-2.4, 0.9), (0, 0), (-2.4, 0), (2.4, 0), (0, -0.9), (0, 0.9)):
                px = wx + 0.7071 * su + 0.7071 * sv
                pz = wz - 0.7071 * su + 0.7071 * sv
                if fsb.has_asphalt_pad(px, pz, pad=0.45) or in_any_building(px, pz, pad=0.45):
                    ok = False
                    break
            if not ok:
                continue
            try:
                scene.add_bus_shelter((wx, wz), yaw=45.0, bays=2, style="de_glass_dark")
                shelters += 1
                break
            except Exception as exc:
                print("  [warn] shelter:", exc)
    print(f"  [stops] pylons={placed} shelters={shelters}")


def add_corridor_curbs_and_sidewalks(scene, gt):
    """Cycle 2: crisp 3D granite-curbed sidewalks along Obere Koenigsstrasse tram boulevard.
    Four validated 1m-densified, Gaussian-smoothed runs on SW/NW side (offset -4.4 & -7.3 from tram axis)
    and NE/SE side (offset +4.4), all verified curb_wavy == 0 and 0 vertices on GM_ASPHALT."""
    fsb = scene.fsb
    rails = (gt.get("fsb") or {}).get("tram_rails") or []
    main_rail = None
    for r in rails:
        if abs(float(r.get("length_m") or 0.0) - 308.22) < 1.5:
            main_rail = r.get("pts") or []
            break
    if not main_rail or len(main_rail) < 4:
        print("  [curb corridor] main rail not found")
        return
    pts_r = [(float(p[0]), float(p[2])) for p in main_rail]
    cum = [0.0]
    for i in range(len(pts_r) - 1):
        cum.append(cum[-1] + math.hypot(pts_r[i + 1][0] - pts_r[i][0], pts_r[i + 1][1] - pts_r[i][1]))
    total = cum[-1]

    def rail_offset_line(off, s0, s1):
        out = []
        s = float(s0)
        while s <= s1 + 1e-6:
            sc_ = max(0.0, min(total, s))
            for i in range(len(pts_r) - 1):
                if cum[i] <= sc_ <= cum[i + 1] or i == len(pts_r) - 2:
                    seg = max(1e-6, cum[i + 1] - cum[i])
                    t = (sc_ - cum[i]) / seg
                    x = pts_r[i][0] + (pts_r[i + 1][0] - pts_r[i][0]) * t
                    z = pts_r[i][1] + (pts_r[i + 1][1] - pts_r[i][1]) * t
                    dx = pts_r[i + 1][0] - pts_r[i][0]
                    dz = pts_r[i + 1][1] - pts_r[i][1]
                    L = math.hypot(dx, dz) or 1.0
                    px, pz = -dz / L, dx / L
                    out.append((x + px * off, z + pz * off))
                    break
            s += 1.0
        return out

    runs = (
        ("OK_SW_curb", -4.4, 1, 50, 230, 2.35, "concrete_block_de"),
        ("OK_SW_SE_curb", -4.4, 1, 249, 307, 2.35, "concrete_block_de"),
        ("OK_NE_curb", +4.4, -1, 35, 229, 2.35, "block_warm_de"),
        ("OK_NE_SE_curb", +4.4, -1, 247, 290, 2.35, "block_warm_de"),
    )
    for (nm, off, side, s0, s1, wd, pv) in runs:
        pts = rail_offset_line(off, s0, s1)
        if len(pts) >= 4:
            n_seg = add_curb_paver_ribbon(scene, pts, side=side, width=wd, curb_h=0.12, curb_w=0.22, paver=pv, sigma_m=6.0)
            print(f"  [corridor {nm}] pts={len(pts)} segs={n_seg}")


def add_stvo_sign_custom(scene, wx, wz, yaw_deg=0.0, code="Z205", height=2.25):
    """Self-contained StVO sign builder (pole + atlas plate + back), zero floating parts."""
    from mapkit.props import STVO_ATLAS_UV
    fsb = scene.fsb
    gy = float(fsb.surface_y(wx, wz, mode="max_ground"))
    # pole
    add_cyl_world(scene, wx, wz, gy - 0.45, gy + height + 0.08, 0.032, "GalvSteelDE", segs=8, tile=1.5, cap_top=True)
    uv_rect = STVO_ATLAS_UV.get(code, STVO_ATLAS_UV["Z205"])
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    # face normal: yaw=0 faces +X East; in world xz: dx=cos(yaw), dz=-sin(yaw)
    rad = math.radians(yaw_deg)
    fx, fz = math.cos(rad), -math.sin(rad)
    rx, rz = -fz, fx  # right vector? right of facing: rotate facing -90 => (fz, -fx)? use tangent
    rx, rz = math.sin(rad), math.cos(rad)
    cy = gy + height - 0.40
    fdist = 0.06
    cx = wx + fx * fdist
    cz = wz + fz * fdist
    hw, hh = pw * 0.5, ph * 0.5

    def pt(dr, dy, dn):
        return (cx + rx * dr + fx * dn, cy + dy, cz + rz * dr + fz * dn)

    # front atlas face
    u0, v0, u1, v1 = uv_rect
    loc = [scene.to_local(*p) for p in (pt(-hw, -hh, 0.0), pt(hw, -hh, 0.0), pt(hw, hh, 0.0), pt(-hw, hh, 0.0))]
    en = (fx, 0.0, fz)
    e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
    e2 = (loc[3][0] - loc[0][0], loc[3][1] - loc[0][1], loc[3][2] - loc[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    # en in local coords: w2b maps world (x,y,z) -> (x, -z, y): normals (fx,fy,fz) -> (fx, -fz, fy)
    enl = (fx, -fz, 0.0)
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if nx * enl[0] + ny * enl[1] + nz * enl[2] < 0.0:
        idxs = [idxs[0], idxs[3], idxs[2], idxs[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    scene.mesh.add_face(idxs, "StvoSignsAtlasDE", uvs=uvs, smooth=False)
    # back face
    add_quad_world(scene, pt(-hw, -hh, -0.012), pt(-hw, hh, -0.012), pt(hw, hh, -0.012), pt(hw, -hh, -0.012),
                   "SignBackDE", 1.5, expected_n=(-fx, 0.0, -fz))
    # rim sides
    add_quad_world(scene, pt(-hw, -hh, 0.0), pt(hw, -hh, 0.0), pt(hw, -hh, -0.012), pt(-hw, -hh, -0.012),
                   "SignBackDE", 1.5, expected_n=(-rx, 0.0, -rz))
    add_quad_world(scene, pt(hw, hh, 0.0), pt(-hw, hh, 0.0), pt(-hw, hh, -0.012), pt(hw, hh, -0.012),
                   "SignBackDE", 1.5, expected_n=(rx, 0.0, rz))
    add_quad_world(scene, pt(-hw, hh, 0.0), pt(-hw, -hh, 0.0), pt(-hw, -hh, -0.012), pt(-hw, hh, -0.012),
                   "SignBackDE", 1.5, expected_n=(-fx, 0.0, -fz))
    add_quad_world(scene, pt(hw, -hh, 0.0), pt(hw, hh, 0.0), pt(hw, hh, -0.012), pt(hw, -hh, -0.012),
                   "SignBackDE", 1.5, expected_n=(fx, 0.0, fz))
    # bracket stub connecting plate back to pole
    add_box_world(scene, min(wx, cx) - 0.02, max(wx, cx) + 0.02, cy - 0.03, cy + 0.03, min(wz, cz) - 0.02, max(wz, cz) + 0.02, "GalvSteelDE", 1.5, skip_bottom=True)


def add_stvo_signs_safe(scene, fsb_data, max_n=16):
    code_map = {"205": "Z205", "274-30": "Z274-30", "350": "Z350", "101": "Z101", "H": "H", "283": "Z283"}
    fsb = scene.fsb
    signs = fsb_data.get("signs") or []
    placed = 0
    for s in signs:
        if placed >= max_n:
            break
        cds = s.get("codes") or []
        code = None
        for c in cds:
            if str(c) in code_map:
                code = code_map[str(c)]
                break
        if code is None:
            continue
        wx, wz = float(s["x"]), float(s["z"])
        if not (6090 < wx < 6490 and -6900 < wz < -6530):
            continue
        wx, wz = safe_spot(scene, wx, wz, pad=0.55, max_r=3.0)
        if fsb.has_asphalt_pad(wx, wz, pad=0.40) or in_any_building(wx, wz, pad=0.45):
            continue
        if any(math.hypot(wx - px.get("pos_xz", (1e9, 1e9))[0], wz - px.get("pos_xz", (1e9, 1e9))[1]) < 7.0 for px in scene.prop_anchors):
            continue
        yaw = math.degrees(float(s.get("yaw") or 0.0))
        try:
            add_stvo_sign_custom(scene, wx, wz, yaw_deg=yaw, code=code, height=float(s.get("height_m") or 2.25))
            placed += 1
        except Exception as exc:
            print("  [warn] stvo:", exc)
    print(f"  [stvo] signs={placed}")


def add_lamps_along(scene, corridors):
    fsb = scene.fsb
    placed = 0
    for (pts, spacing) in corridors:
        # resample polyline
        cum = [0.0]
        for i in range(len(pts) - 1):
            cum.append(cum[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
        total = cum[-1]
        if total < 6.0:
            continue
        n = max(1, int(total / spacing))
        for k in range(n + 1):
            s_t = total * k / max(1, n)
            for i in range(len(pts) - 1):
                if cum[i] <= s_t <= cum[i + 1] or i == len(pts) - 2:
                    seg = max(1e-6, cum[i + 1] - cum[i])
                    t = (s_t - cum[i]) / seg
                    wx = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
                    wz = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
                    break
            wx, wz = safe_spot(scene, wx, wz, pad=0.75, max_r=6.0)
            if add_street_lamp(scene, wx, wz, min_dedup_m=11.5):
                placed += 1
    print(f"  [lamps] placed={placed}")


def add_strut_world(scene, p0, p1, w, mat, tile=1.5, caps=True):
    """Oriented square-section strut between arbitrary 3D world points p0 -> p1 (4 side quads + optional caps)."""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-5:
        return
    dx, dy, dz = dx / L, dy / L, dz / L
    # side vector s = normalize(cross(d, up)) (up=(0,1,0) => cross = (dz, 0, -dx)? compute (d x up) = (-dz, 0, dx) careful)
    # d x up = (dy*0 - dz*1, dz*0 - dx*0, dx*1 - dy*0) = (-dz, 0, dx)
    sx_, sy_, sz_ = -dz, 0.0, dx
    sL = math.sqrt(sx_ * sx_ + sz_ * sz_)
    if sL < 1e-4:
        sx_, sy_, sz_, sL = 1.0, 0.0, 0.0, 1.0
    sx_, sz_ = sx_ / sL, sz_ / sL
    # second perp t = d x s
    tx_ = dy * sz_ - dz * sy_
    ty_ = dz * sx_ - dx * sz_
    tz_ = dx * sy_ - dy * sx_
    hw = 0.5 * w
    c = []
    for p in (p0, p1):
        c.append([
            (p[0] - sx_ * hw - tx_ * hw, p[1] - sy_ * hw - ty_ * hw, p[2] - sz_ * hw - tz_ * hw),
            (p[0] + sx_ * hw - tx_ * hw, p[1] + sy_ * hw - ty_ * hw, p[2] + sz_ * hw - tz_ * hw),
            (p[0] + sx_ * hw + tx_ * hw, p[1] + sy_ * hw + ty_ * hw, p[2] + sz_ * hw + tz_ * hw),
            (p[0] - sx_ * hw + tx_ * hw, p[1] - sy_ * hw + ty_ * hw, p[2] - sz_ * hw + tz_ * hw),
        ])
    a, b = c
    sides = (
        (0, 1, (-sx_, -sy_, -sz_)),
        (1, 2, (tx_, ty_, tz_)),
        (2, 3, (sx_, sy_, sz_)),
        (3, 0, (-tx_, -ty_, -tz_)),
    )
    for (i0, i1, nrm) in sides:
        add_quad_world(scene, a[i0], a[i1], b[i1], b[i0], mat, tile, expected_n=nrm)
    if caps:
        add_quad_world(scene, a[0], a[1], a[2], a[3], mat, tile, expected_n=(-dx, -dy, -dz))
        add_quad_world(scene, b[0], b[1], b[2], b[3], mat, tile, expected_n=(dx, dy, dz))


def add_bike_rack(scene, wx, wz, yaw_deg=0.0, hoops=2):
    """German Anlehnbuegel bicycle stand: heavy galvanized steel arched hoops grounded below paving.
    yaw_deg is the bike-slot axis (bike length direction); hoops are spaced along the perpendicular axis."""
    fsb = scene.fsb
    if fsb.has_asphalt_pad(wx, wz, pad=0.50) or in_any_building(wx, wz, pad=0.45) or in_keep_clear(wx, wz, pad=0.4):
        return False
    gy = float(fsb.surface_y(wx, wz, mode="max_ground"))
    rad = math.radians(yaw_deg)
    ax, az = math.cos(rad), -math.sin(rad)   # bike-slot axis (hoop width direction)
    bx, bz = -az, ax                          # spacing direction between hoops (along street)
    hoop_span = 0.36
    hoop_h = 0.82
    tube_r = 0.032
    for hi in range(hoops):
        off_h = (hi - 0.5 * (hoops - 1)) * 0.82
        cx_ = wx + bx * off_h
        cz_ = wz + bz * off_h
        # 2 vertical posts grounded -0.35
        for sgn_s in (-1.0, 1.0):
            px = cx_ + ax * sgn_s * hoop_span
            pz = cz_ + az * sgn_s * hoop_span
            add_cyl_world(scene, px, pz, gy - 0.35, gy + hoop_h - 0.10, tube_r, "GalvSteelDE", segs=6, tile=1.5, cap_top=True)
            add_box_world(scene, px - 0.085, px + 0.085, gy - 0.02, gy + 0.03,
                          pz - 0.085, pz + 0.085, "GalvSteelDE", 1.4, skip_bottom=True)
            # angled shoulder strut up to central crown
            p_sh = (px, gy + hoop_h - 0.10, pz)
            p_cr = (cx_ + ax * sgn_s * 0.10, gy + hoop_h + 0.03, cz_ + az * sgn_s * 0.10)
            add_strut_world(scene, p_sh, p_cr, 0.058, "GalvSteelDE", tile=1.4, caps=True)
        # central horizontal arch bar
        p_l = (cx_ - ax * 0.12, gy + hoop_h + 0.03, cz_ - az * 0.12)
        p_r = (cx_ + ax * 0.12, gy + hoop_h + 0.03, cz_ + az * 0.12)
        add_strut_world(scene, p_l, p_r, 0.058, "GalvSteelDE", tile=1.4, caps=True)
    return True


def add_litter_bin(scene, wx, wz, yaw_deg=0.0, mat="KvgGreenDE"):
    """German municipal street litter bin: slender dark post, cylindrical housing with lid ring & side slot."""
    fsb = scene.fsb
    if fsb.has_asphalt_pad(wx, wz, pad=0.45) or in_any_building(wx, wz, pad=0.4) or in_keep_clear(wx, wz, pad=0.35):
        return False
    gy = float(fsb.surface_y(wx, wz, mode="max_ground"))
    # mounting pole
    add_cyl_world(scene, wx, wz, gy - 0.30, gy + 1.12, 0.042, "GalvSteelDE", segs=8, tile=1.5, cap_top=True)
    # bin housing offset from pole
    rad = math.radians(yaw_deg)
    ox, oz = math.cos(rad) * 0.19, -math.sin(rad) * 0.19
    bx, bz = wx + ox, wz + oz
    # lower bucket + upper hood band + lid cap
    add_cyl_world(scene, bx, bz, gy + 0.42, gy + 0.94, 0.19, mat, segs=10, tile=1.4, cap_top=True, cap_bottom=True)
    add_cyl_world(scene, bx, bz, gy + 0.90, gy + 1.00, 0.205, "DarkMetalFrameDE", segs=10, tile=1.4, cap_top=True)
    # dark opening band (slot) around upper front of bucket
    add_cyl_world(scene, bx, bz, gy + 0.80, gy + 0.90, 0.195, "DarkMetalFrameDE", segs=10, tile=1.2, cap_top=False)
    # mounting bracket between pole and bucket
    add_box_world(scene, min(wx, bx) - 0.03, max(wx, bx) + 0.03, gy + 0.86, gy + 0.96,
                  min(wz, bz) - 0.03, max(wz, bz) + 0.03, "GalvSteelDE", 1.4, skip_bottom=True)
    return True


def add_parked_bike(scene, wx, wz, yaw_deg=0.0, color_mat="KvgGreenDE"):
    """Simple parked bicycle leaning at a rack: two dark tyres, frame tubes, handlebars, saddle."""
    fsb = scene.fsb
    if fsb.has_asphalt_pad(wx, wz, pad=0.40) or in_any_building(wx, wz, pad=0.4):
        return False
    gy = float(fsb.surface_y(wx, wz, mode="max_ground"))
    rad = math.radians(yaw_deg)
    fx, fz = math.cos(rad), -math.sin(rad)     # bike length axis
    sx, sz = -fz, fx                           # bike width axis
    # wheels: two 10-sided rings of small struts (radius 0.32 m), centered +-0.52 m along length
    nseg = 10
    r_w = 0.32
    for sgn_w in (-1.0, 1.0):
        cwx = wx + fx * sgn_w * 0.52
        cwz = wz + fz * sgn_w * 0.52
        prev_p = None
        for k in range(nseg + 1):
            a0_ = 2.0 * math.pi * k / nseg
            p_ = (cwx + fx * math.cos(a0_) * r_w, gy + 0.33 + math.sin(a0_) * r_w, cwz + fz * math.cos(a0_) * r_w)
            if prev_p is not None:
                add_strut_world(scene, prev_p, p_, 0.048, "CarTireDE", tile=1.2, caps=False)
            prev_p = p_
        # hub + 4 spokes
        add_strut_world(scene, (cwx - sx * 0.04, gy + 0.33, cwz - sz * 0.04),
                        (cwx + sx * 0.04, gy + 0.33, cwz + sz * 0.04), 0.05, "GalvSteelDE", tile=1.2, caps=True)
    # frame tubes: rear hub -> bottom bracket -> seat tube -> head tube -> fork -> front hub
    def tube_seg(p0, p1, mat, w=0.045):
        add_strut_world(scene, p0, p1, w, mat, tile=1.3, caps=True)

    r_hub = (wx - fx * 0.52, gy + 0.33, wz - fz * 0.52)
    f_hub = (wx + fx * 0.52, gy + 0.33, wz + fz * 0.52)
    bb = (wx - fx * 0.06, gy + 0.31, wz - fz * 0.06)
    seat_top = (wx - fx * 0.18, gy + 0.86, wz - fz * 0.18)
    head_top = (wx + fx * 0.38, gy + 0.88, wz + fz * 0.38)
    head_bot = (wx + fx * 0.42, gy + 0.58, wz + fz * 0.42)
    tube_seg(r_hub, bb, color_mat)
    tube_seg(r_hub, seat_top, color_mat, 0.038)
    tube_seg(bb, seat_top, color_mat)
    tube_seg(seat_top, head_top, color_mat)
    tube_seg(bb, head_bot, color_mat)
    tube_seg(head_bot, f_hub, color_mat, 0.038)
    tube_seg(head_top, head_bot, "GalvSteelDE", 0.042)
    tube_seg(seat_top, (wx - fx * 0.21, gy + 0.92, wz - fz * 0.21), "GalvSteelDE", 0.036)
    # handlebars across width + saddle
    hb_y = gy + 0.96
    hb_c = (wx + fx * 0.38, hb_y, wz + fz * 0.38)
    add_strut_world(scene, (hb_c[0] - sx * 0.24, hb_y, hb_c[2] - sz * 0.24),
                    (hb_c[0] + sx * 0.24, hb_y, hb_c[2] + sz * 0.24), 0.045, "GalvSteelDE", tile=1.3, caps=True)
    tube_seg(head_top, (hb_c[0], hb_y - 0.02, hb_c[2]), "GalvSteelDE", 0.036)
    sb = (wx - fx * 0.21, gy + 0.93, wz - fz * 0.21)
    add_strut_world(scene, (sb[0] - fx * 0.13, sb[1], sb[2] - fz * 0.13),
                    (sb[0] + fx * 0.13, sb[1], sb[2] + fz * 0.13), 0.085, "CarTireDE", tile=1.3, caps=True)
    return True


def _add_tram_box_rot(sc, cx, cy, cz, sx, sy, sz, yaw_rad, mat, uv_scale=1.8):
    """Oriented box centered at (cx,cy,cz) with local +x along (cos yaw, sin yaw) in world XZ."""
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def w2l(lx, ly, lz):
        wx = cx + lx * c - lz * s
        wz = cz + lx * s + lz * c
        return sc.to_local(wx, cy + ly, wz)

    b0 = w2l(-hx, -hy, -hz); b1 = w2l(hx, -hy, -hz); b2 = w2l(hx, -hy, hz); b3 = w2l(-hx, -hy, hz)
    t0 = w2l(-hx, hy, -hz); t1 = w2l(hx, hy, -hz); t2 = w2l(hx, hy, hz); t3 = w2l(-hx, hy, hz)
    sc.mesh.add_quad_auto_uv(t0, t1, t2, t3, mat, uv_scale=1.0 / uv_scale)
    sc.mesh.add_quad_auto_uv(b3, b2, b1, b0, mat, uv_scale=1.0 / uv_scale)
    sc.mesh.add_quad_auto_uv(b0, b1, t1, t0, mat, uv_scale=1.0 / uv_scale)
    sc.mesh.add_quad_auto_uv(b1, b2, t2, t1, mat, uv_scale=1.0 / uv_scale)
    sc.mesh.add_quad_auto_uv(b2, b3, t3, t2, mat, uv_scale=1.0 / uv_scale)
    sc.mesh.add_quad_auto_uv(b3, b0, t0, t3, mat, uv_scale=1.0 / uv_scale)


def _add_tram_quad_rot(sc, cx, cy, cz, yaw_rad, lx0, ly0, lz0, lx1, ly1, lz1, lx2, ly2, lz2, lx3, ly3, lz3, mat, expected_nl=(0, 0, 1), uv_scale=1.5, double_sided=False, uv_rect=None):
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def P(lx, ly, lz):
        return (cx + lx * c - lz * s, cy + ly, cz + lx * s + lz * c)
    p0, p1, p2, p3 = P(lx0, ly0, lz0), P(lx1, ly1, lz1), P(lx2, ly2, lz2), P(lx3, ly3, lz3)
    # world normal expected = R(yaw) * (nl)
    wn = (expected_nl[0] * c - expected_nl[2] * s, expected_nl[1], expected_nl[0] * s + expected_nl[2] * c)
    add_quad_world(sc, p0, p1, p2, p3, mat, uv_scale=uv_scale, expected_n=wn, uv_rect=uv_rect)
    if double_sided:
        add_quad_world(sc, p3, p2, p1, p0, mat, uv_scale=uv_scale, expected_n=(-wn[0], -wn[1], -wn[2]), uv_rect=uv_rect)


def add_kvg_tram4(scene, rail_pts, s_front=116.0, s_rear=142.7):
    """Cycle 5: sleek grounded 3-section articulated KVG Kassel low-floor Tram 4 car
    ('4 Mattenberg') seated on Obere Koenigsstrasse Rail 10 (s=116..142.7m).
    Features lofted aerodynamic cab nose taper, cream-white / KVG green livery, framed
    dark side window bays, articulated bellows, passenger doors with glass inserts,
    roof HVAC pods, detailed bogies/wheelsets grounded on rails, roof diamond pantograph
    contacting catenary wire, illuminated amber LED '4 Mattenberg' destination display,
    headlights, tail lights and grounded collision boxes."""
    fsb = scene.fsb
    cum = [0.0]
    for i in range(len(rail_pts) - 1):
        cum.append(cum[-1] + math.hypot(rail_pts[i + 1][0] - rail_pts[i][0], rail_pts[i + 1][2] - rail_pts[i][2]))
    total_s = cum[-1]

    def at_s(s_val):
        sc_ = max(0.0, min(total_s, float(s_val)))
        for i in range(len(rail_pts) - 1):
            if cum[i] <= sc_ <= cum[i + 1] or i == len(rail_pts) - 2:
                seg = max(1e-6, cum[i + 1] - cum[i])
                t_ = (sc_ - cum[i]) / seg
                x_ = rail_pts[i][0] + (rail_pts[i + 1][0] - rail_pts[i][0]) * t_
                z_ = rail_pts[i][2] + (rail_pts[i + 1][2] - rail_pts[i][2]) * t_
                dx_ = rail_pts[i + 1][0] - rail_pts[i][0]
                dz_ = rail_pts[i + 1][2] - rail_pts[i][2]
                yaw_rad = math.atan2(dz_, dx_)
                return x_, z_, yaw_rad
        return rail_pts[-1][0], rail_pts[-1][2], 0.0

    # Destination & line display textures (amber LED style) + Cycle 6 side route "4" decal
    led_dest = get_sign(scene, "4  Mattenberg", bg=(18, 16, 12), fg=(255, 196, 44))
    line_plate = get_sign(scene, "KVG 4", bg=(20, 72, 46), fg=(250, 248, 240))
    route_4 = get_sign(scene, "KVG 4", bg=(22, 84, 52), fg=(250, 248, 240))

    # 3 articulated modules tiling s_front..s_rear exactly (increasing s = NE):
    # rear module (s=116..125.8) + bellows + mid module (s=126.65..132.05) + bellows + front module (s=132.9..142.7)
    len_front, len_bell, len_mid, len_rear = 9.8, 0.85, 5.4, 9.8
    s_rear_c = s_front + len_rear * 0.5
    s_mid_c = s_front + len_rear + len_bell + len_mid * 0.5
    s_front_c = s_rear - len_front * 0.5
    modules = [
        ("rear", s_rear_c, len_rear, False, True),
        ("mid", s_mid_c, len_mid, False, False),
        ("front", s_front_c, len_front, True, False),
    ]
    body_w = 2.42
    body_bot = 0.94
    body_top = 3.42
    roof_h = 0.22

    for (mname, s_c, mlen, is_front, is_rear) in modules:
        x_c, z_c, yaw = at_s(s_c)
        gy = float(fsb.surface_y(x_c, z_c, mode="max_ground"))
        base_y = gy + 0.02
        c_, s_ = math.cos(yaw), math.sin(yaw)

        # --- underframe skirt + Bogies & wheelsets individually grounded on sloped rail ---
        _add_tram_box_rot(scene, x_c, base_y + 0.50, z_c, mlen * 0.92, 0.56, body_w * 0.84, yaw, "TramBogieDE", 1.8)
        for boff in ((-0.30, 0.30) if mlen < 6.0 else (-0.32, 0.32)):
            bx = x_c + c_ * (boff * mlen)
            bz = z_c + s_ * (boff * mlen)
            gyb = float(fsb.surface_y(bx, bz, mode="max_ground"))
            _add_tram_box_rot(scene, bx, gyb + 0.40, bz, 2.20, 0.44, 1.72, yaw, "TramBogieDE", 1.6)
            # axle center beam
            _add_tram_box_rot(scene, bx, gyb + 0.38, bz, 0.28, 0.24, 1.58, yaw, "GalvSteelDE", 1.4)
            # 4 wheels (2 axles x 2 sides) grounded individually to local terrain (-0.01m sink margin)
            for wu in (-0.62, 0.62):
                for wv in (-0.72, 0.72):
                    wx = bx + c_ * wu - s_ * wv
                    wz = bz + s_ * wu + c_ * wv
                    wy_g = float(fsb.surface_y(wx, wz, mode="max_ground"))
                    add_cyl_world(scene, wx, wz, wy_g - 0.01, wy_g + 0.66, 0.33, "TramBogieDE", segs=10, tile=1.6, cap_top=True)
                    add_cyl_world(scene, wx + (-s_ * (0.04 if wv > 0 else -0.04)), wz + (c_ * (0.04 if wv > 0 else -0.04)),
                                  wy_g + 0.12, wy_g + 0.54, 0.16, "GalvSteelDE", segs=8, tile=1.2, cap_top=True)

        # --- Main lofted body shell (cream-white lower body + KVG green waist band + curved roof cap) ---
        # lower cream-white skirt & mid body
        _add_tram_box_rot(scene, x_c, base_y + 0.94 + 0.62, z_c, mlen, 1.24, body_w, yaw, "KvgCreamWhiteDE", 1.8)
        # bold KVG green waist band (y +1.56..+1.94 above base -> ~2.2-2.6m)
        _add_tram_box_rot(scene, x_c, base_y + 1.72, z_c, mlen + 0.02, 0.46, body_w + 0.03, yaw, "KvgGreenDE", 1.8)
        # thin bright KVG green accent pinstripe near lower sill
        _add_tram_box_rot(scene, x_c, base_y + 1.16, z_c, mlen + 0.015, 0.14, body_w + 0.02, yaw, "KvgGreenLightDE", 1.8)
        # upper cream-white body & cant rail
        _add_tram_box_rot(scene, x_c, base_y + 2.66, z_c, mlen, 1.42, body_w, yaw, "KvgCreamWhiteDE", 1.8)
        # roof grey rounded cap (3 facet strips for chamfered roof crown)
        _add_tram_box_rot(scene, x_c, base_y + body_top + 0.10, z_c, mlen - 0.10, 0.22, body_w - 0.14, yaw, "TramRoofGreyDE", 1.8)
        _add_tram_box_rot(scene, x_c, base_y + body_top + 0.25, z_c, mlen - 0.18, 0.14, body_w - 0.56, yaw, "TramRoofGreyDE", 1.8)
        _add_tram_box_rot(scene, x_c, base_y + body_top + 0.35, z_c, mlen - 0.30, 0.10, body_w - 1.08, yaw, "TramRoofGreyDE", 1.8)
        # Roof HVAC / air-conditioning pods & vents
        for hv_x, hv_len in ((-0.24 * mlen, 1.85), (0.06 * mlen, 1.55), (0.30 * mlen, 1.35)):
            hx = x_c + c_ * hv_x
            hz = z_c + s_ * hv_x
            _add_tram_box_rot(scene, hx, base_y + body_top + 0.56, hz, hv_len, 0.34, 1.48, yaw, "TramRoofGreyDE", 1.6)
            _add_tram_box_rot(scene, hx, base_y + body_top + 0.74, hz, hv_len * 0.68, 0.06, 1.02, yaw, "DarkMetalFrameDE", 1.4)

        # --- Side glazing bays (individual framed dark passenger windows) + continuous white/green trim rail ---
        for side in (-1.0, 1.0):
            lat = side * (body_w * 0.5 + 0.014)
            sx = x_c - s_ * lat
            sz = z_c + c_ * lat
            # dark side glazing band (individual window bays built via _add_tram_quad_rot for crisp rectangles)
            n_win = 6 if mlen >= 8.5 else 3
            win_span = mlen * 0.86
            bay_w = win_span / n_win
            for wi in range(n_win):
                u_c = (wi - (n_win - 1) * 0.5) * bay_w
                # individual window bay glass
                _add_tram_quad_rot(
                    scene, x_c, base_y, z_c, yaw,
                    u_c - bay_w * 0.43, 2.16, lat + side * 0.02,
                    u_c + bay_w * 0.43, 2.16, lat + side * 0.02,
                    u_c + bay_w * 0.43, 3.22, lat + side * 0.02,
                    u_c - bay_w * 0.43, 3.22, lat + side * 0.02,
                    "THA7WindowAtlasDE", expected_nl=(0.0, 0.0, side), uv_scale=1.2,
                    uv_rect=(0.04, 0.04, 0.96, 0.96),
                )
                # window frame surround (proud cream-white casing)
                _add_tram_quad_rot(
                    scene, x_c, base_y, z_c, yaw,
                    u_c - bay_w * 0.47, 2.10, lat + side * 0.012,
                    u_c + bay_w * 0.47, 2.10, lat + side * 0.012,
                    u_c + bay_w * 0.47, 3.28, lat + side * 0.012,
                    u_c - bay_w * 0.47, 3.28, lat + side * 0.012,
                    "KvgCreamWhiteDE", expected_nl=(0.0, 0.0, side), uv_scale=1.5,
                )
                # Cycle 6: subtle warm interior cabin glow strip along lower window lip (lit passenger saloon)
                _add_tram_quad_rot(
                    scene, x_c, base_y, z_c, yaw,
                    u_c - bay_w * 0.39, 2.22, lat + side * 0.030,
                    u_c + bay_w * 0.39, 2.22, lat + side * 0.030,
                    u_c + bay_w * 0.39, 2.36, lat + side * 0.030,
                    u_c - bay_w * 0.39, 2.36, lat + side * 0.030,
                    "LobbyGlowDE", expected_nl=(0.0, 0.0, side), uv_scale=1.4,
                )
            # Cycle 6: side route "KVG 4" / line-number decal medallion near module center & rear doors
            for dec_u in ((-0.32 * mlen,) if mlen >= 8.5 else (0.0,)):
                _add_tram_quad_rot(
                    scene, x_c, base_y, z_c, yaw,
                    dec_u - 0.50, 1.42, lat + side * 0.030,
                    dec_u + 0.50, 1.42, lat + side * 0.030,
                    dec_u + 0.50, 1.98, lat + side * 0.030,
                    dec_u - 0.50, 1.98, lat + side * 0.030,
                    route_4, expected_nl=(0.0, 0.0, side), uv_scale=1.0,
                    uv_rect=(0.0, 0.0, 1.0, 1.0),
                )
            # green lower belt rail under windows
            _add_tram_box_rot(scene, x_c, base_y + 2.06, z_c, mlen * 0.96, 0.08, body_w + 0.02, yaw, "KvgGreenLightDE", 1.8)

            # Sliding passenger doors (2 on front/rear, 1 on mid) with KVG green surround + dual glass panes + yellow step indicator
            n_doors = 2 if mlen >= 8.0 else 1
            for di in range(n_doors):
                u_d = (di - (n_doors - 1) * 0.5) * mlen * 0.48 + ((0.08 * mlen) if (side < 0 and di == 0) else 0.0)
                px = sx + c_ * u_d
                pz = sz + s_ * u_d
                # KVG green door frame surround
                _add_tram_box_rot(scene, px + (-s_ * side * 0.025), base_y + 2.10, pz + (c_ * side * 0.025),
                                  1.28, 2.26, 0.055, yaw, "KvgGreenDE", 1.6)
                # twin door glass panes
                for dpane in (-0.30, 0.30):
                    dp_x = px + c_ * dpane + (-s_ * side * 0.058)
                    dp_z = pz + s_ * dpane + (c_ * side * 0.058)
                    _add_tram_box_rot(scene, dp_x, base_y + 2.36, dp_z, 0.48, 1.24, 0.03, yaw, "THA7WindowAtlasDE", 1.0)
                # center door mullion & lower step ridge
                _add_tram_box_rot(scene, px + (-s_ * side * 0.062), base_y + 2.10, pz + (c_ * side * 0.062),
                                  0.065, 2.26, 0.03, yaw, "KvgCreamWhiteDE", 1.4)
                # yellow tactile boarding threshold strip
                _add_tram_box_rot(scene, px + (-s_ * side * 0.065), base_y + 0.88, pz + (c_ * side * 0.065),
                                  1.10, 0.08, 0.03, yaw, "TactileYellowDE", 1.2)
                # KVG green wheelchair/boarding pictogram square near door
                _add_tram_box_rot(scene, px + c_ * 0.78 + (-s_ * side * 0.045), base_y + 1.68, pz + s_ * 0.78 + (c_ * side * 0.045),
                                  0.34, 0.34, 0.025, yaw, "KvgGreenLightDE", 1.2)

        # --- Detailed Front Cab Aerodynamic Nose Taper (front module, NE end) ---
        if is_front:
            x_nose = x_c + c_ * (mlen * 0.5)
            z_nose = z_c + s_ * (mlen * 0.5)
            # 4 ring lofted aerodynamic cab nose tapering smoothly down & forward
            rings = [
                (0.00, body_w * 0.50, 0.94, 3.42),   # full section at cab joint
                (0.42, body_w * 0.48, 0.98, 3.28),
                (0.82, body_w * 0.42, 1.14, 2.86),
                (1.12, body_w * 0.34, 1.46, 2.38),
            ]
            for ri_ in range(len(rings) - 1):
                lx0, hw0, by0, ty0 = rings[ri_]
                lx1, hw1, by1, ty1 = rings[ri_ + 1]
                # Left & Right cheeks (cream upper nose + proud KVG green lower bumper band)
                for side in (-1.0, 1.0):
                    _add_tram_quad_rot(scene, x_nose, base_y, z_nose, yaw,
                                       lx0, by0, side * hw0, lx1, by1, side * hw1, lx1, ty1, side * hw1, lx0, ty0, side * hw0,
                                       "KvgCreamWhiteDE",
                                       expected_nl=(0.15, 0.0, side), uv_scale=1.6, double_sided=True)
                    # green lower bumper cheek band (proud +0.018m in z to avoid z-fight)
                    _add_tram_quad_rot(scene, x_nose, base_y, z_nose, yaw,
                                       lx0, by0, side * (hw0 + 0.018), lx1, by1, side * (hw1 + 0.018),
                                       lx1, by1 + 0.42, side * (hw1 + 0.018), lx0, by0 + 0.42, side * (hw0 + 0.018),
                                       "KvgGreenDE", expected_nl=(0.15, 0.0, side), uv_scale=1.6, double_sided=True)
                # Roof hood sloping from body_top down to windshield top
                roof_y0 = body_top + roof_h if ri_ == 0 else rings[ri_][3] + 0.02
                roof_y1 = rings[ri_ + 1][3] + 0.02
                _add_tram_quad_rot(scene, x_nose, base_y, z_nose, yaw,
                                   lx0, roof_y0, -hw0 * 0.88, lx1, roof_y1, -hw1 * 0.86,
                                   lx1, roof_y1, hw1 * 0.86, lx0, roof_y0, hw0 * 0.88,
                                   "TramRoofGreyDE" if ri_ == 0 else "KvgCreamWhiteDE",
                                   expected_nl=(0.25, 0.95, 0.0), uv_scale=1.8, double_sided=True)
            # Close nose front cap at lx=1.12 (hw=0.82, by=1.46, ty=2.38): green lower bumper + cream upper brow
            _add_tram_quad_rot(scene, x_nose, base_y, z_nose, yaw,
                               1.12, 1.46, 0.80, 1.12, 1.46, -0.80,
                               1.12, 1.92, -0.80, 1.12, 1.92, 0.80,
                               "KvgGreenDE", expected_nl=(1.0, 0.0, 0.0), uv_scale=1.6, double_sided=True)
            _add_tram_quad_rot(scene, x_nose, base_y, z_nose, yaw,
                               1.12, 1.92, 0.80, 1.12, 1.92, -0.80,
                               1.12, 2.38, -0.80, 1.12, 2.38, 0.80,
                               "KvgCreamWhiteDE", expected_nl=(1.0, 0.0, 0.0), uv_scale=1.6, double_sided=True)
            # Wrap-around dark panoramic windshield snugly under sloping hood (lx 0.40->0.82, y 2.96->2.06)
            ws_x0, ws_x1 = 0.40, 0.82
            ws_bot, ws_top = 2.06, 2.96
            ws_w0, ws_w1 = 0.98, 0.88
            _add_tram_quad_rot(scene, x_nose, base_y, z_nose, yaw,
                               ws_x1, ws_bot, -ws_w1, ws_x1, ws_bot, ws_w1,
                               ws_x0, ws_top, ws_w0, ws_x0, ws_top, -ws_w0,
                               "THA7WindowAtlasDE", expected_nl=(0.92, 0.25, 0.0), uv_scale=1.3, double_sided=True,
                               uv_rect=(0.03, 0.03, 0.97, 0.97))
            # windshield center mullion (black rubber pillar) following windshield slope
            add_strut_world(scene,
                            (x_nose + c_ * 0.41, base_y + 2.96, z_nose + s_ * 0.41),
                            (x_nose + c_ * 0.83, base_y + 2.05, z_nose + s_ * 0.83),
                            0.07, "TramBogieDE", tile=1.4, caps=True)
            # front magnetic coupler / Schaku box + dark lower rub rail
            _add_tram_box_rot(scene, x_nose + c_ * 1.26, base_y + 1.48, z_nose + s_ * 1.26, 0.32, 0.22, 0.42, yaw, "GalvSteelDE", 1.4)
            _add_tram_box_rot(scene, x_nose + c_ * 1.15, base_y + 1.38, z_nose + s_ * 1.15, 0.10, 0.16, 1.64, yaw, "TramBogieDE", 1.4)
            # front illuminated amber LED destination box "4 Mattenberg" nestled on brow above windshield
            dest_x = x_nose + c_ * 0.56
            dest_z = z_nose + s_ * 0.56
            dest_y = base_y + 3.12
            _add_tram_box_rot(scene, dest_x, dest_y, dest_z, 0.26, 0.36, 1.70, yaw, "TramBogieDE", 1.4)
            _add_tram_quad_rot(scene, dest_x + c_ * 0.138, dest_y, dest_z + s_ * 0.138, yaw,
                               0.0, -0.16, 0.78,
                               0.0, -0.16, -0.78,
                               0.0, 0.16, -0.78,
                               0.0, 0.16, 0.78,
                               led_dest, expected_nl=(1.0, 0.0, 0.0), uv_scale=1.0, double_sided=True,
                               uv_rect=(0.0, 0.0, 1.0, 1.0))
            # twin LED headlights on nose front cap + amber side markers
            for side in (-1.0, 1.0):
                hlx = x_nose + c_ * 1.14 - s_ * (side * 0.58)
                hlz = z_nose + s_ * 1.14 + c_ * (side * 0.58)
                _add_tram_box_rot(scene, hlx, base_y + 2.08, hlz, 0.10, 0.18, 0.30, yaw, "TramHeadlightDE", 1.2)
                _add_tram_box_rot(scene, x_nose + c_ * 0.84 - s_ * (side * 1.01), base_y + 1.62, z_nose + s_ * 0.84 + c_ * (side * 1.01),
                                  0.20, 0.11, 0.08, yaw, "TramHeadlightDE", 1.2)

        # --- Rear cab end (rear module) ---
        if is_rear:
            x_rear = x_c - c_ * (mlen * 0.5)
            z_rear = z_c - s_ * (mlen * 0.5)
            # rear tapered end cap + wrap rear window
            _add_tram_box_rot(scene, x_rear - c_ * 0.22, base_y + 2.16, z_rear - s_ * 0.22, 0.55, 2.44, body_w * 0.90, yaw, "KvgCreamWhiteDE", 1.6)
            _add_tram_box_rot(scene, x_rear - c_ * 0.48, base_y + 1.36, z_rear - s_ * 0.48, 0.34, 0.92, body_w * 0.84, yaw, "KvgGreenDE", 1.6)
            _add_tram_box_rot(scene, x_rear - c_ * 0.56, base_y + 0.88, z_rear - s_ * 0.56, 0.26, 0.28, 1.98, yaw, "TramBogieDE", 1.5)
            # rear window glass
            _add_tram_quad_rot(scene, x_rear - c_ * 0.50, base_y, z_rear - s_ * 0.50, yaw,
                               0.0, 2.08, -0.94, 0.0, 3.08, -0.94,
                               0.0, 3.08, 0.94, 0.0, 2.08, 0.94,
                               "THA7WindowAtlasDE", expected_nl=(-1.0, 0.0, 0.0), uv_scale=1.2, double_sided=True)
            # red tail lights
            for side in (-1.0, 1.0):
                _add_tram_box_rot(scene, x_rear - c_ * 0.52 - s_ * (side * 0.68), base_y + 1.20, z_rear - s_ * 0.52 + c_ * (side * 0.68),
                                  0.12, 0.24, 0.30, yaw, "TramTailRedDE", 1.2)

        # register grounded collision box for module
        scene.register_collision_box(f"kvg_tram4_{mname}", "vehicle", x_c, z_c, mlen + 0.2, body_w + 0.2,
                                     math.degrees(yaw), gy, 3.9)

    # --- Articulation bellows between rear/mid and mid/front ---
    for s_b in (s_front + len_rear + len_bell * 0.5, s_front + len_rear + len_bell + len_mid + len_bell * 0.5):
        xb, zb, yawb = at_s(s_b)
        gyb = float(fsb.surface_y(xb, zb, mode="max_ground"))
        # dark accordion rubber bellows (3 pleated collars)
        _add_tram_box_rot(scene, xb, gyb + 0.02 + 1.34, zb, len_bell + 0.22, 1.32, body_w * 0.88, yawb, "TramBogieDE", 1.6)
        _add_tram_box_rot(scene, xb, gyb + 0.02 + 2.62, zb, len_bell + 0.22, 1.26, body_w * 0.94, yawb, "TramBogieDE", 1.6)
        for dxp_b in (-0.26, 0.0, 0.26):
            _add_tram_box_rot(scene, xb + math.cos(yawb) * dxp_b, gyb + 0.02 + 2.04, zb + math.sin(yawb) * dxp_b,
                              0.14, 2.42, body_w * 0.97, yawb, "DarkMetalFrameDE", 1.5)

    # --- Roof diamond pantograph on middle module touching overhead catenary contact wire ---
    xp, zp, yawp = at_s(s_mid_c)
    gyp = float(fsb.surface_y(xp, zp, mode="max_ground"))
    cp, sp = math.cos(yawp), math.sin(yawp)
    p_base = gyp + body_top + 0.42
    p_wire = gyp + 5.70  # contact wire is at gy + 5.65..5.78
    p_knee = gyp + 4.82
    # 4 ceramic/steel roof insulators
    for su in (-1.0, 1.0):
        for sv in (-0.52, 0.52):
            ix = xp + cp * su * 0.76 - sp * sv
            iz = zp + sp * su * 0.76 + cp * sv
            add_cyl_world(scene, ix, iz, gyp + body_top + 0.28, p_base + 0.10, 0.06, "KvgCreamWhiteDE", segs=6, tile=1.2, cap_top=True)
    # roof pantograph base frame
    _add_tram_box_rot(scene, xp, p_base + 0.04, zp, 1.72, 0.08, 1.14, yawp, "GalvSteelDE", 1.4)
    # lower & upper diamond arms using oriented 3D struts
    for su in (-1.0, 1.0):
        ax = xp + cp * su * 0.72
        az = zp + sp * su * 0.72
        # lower arm: base end -> central knee
        add_strut_world(scene, (ax, p_base + 0.06, az), (xp, p_knee, zp), 0.065, "GalvSteelDE", tile=1.2, caps=True)
        # upper arm: central knee -> opposite collector bow end
        bx = xp - cp * su * 0.58
        bz = zp - sp * su * 0.58
        add_strut_world(scene, (xp, p_knee, zp), (bx, p_wire - 0.08, bz), 0.058, "GalvSteelDE", tile=1.2, caps=True)
    # carbon collector bow bar (transverse) + twin horn tips touching catenary contact wire
    for zoff_l in (-0.78, 0.0, 0.78):
        bx = xp - sp * zoff_l
        bz = zp + cp * zoff_l
        _add_tram_box_rot(scene, bx, p_wire - 0.04, bz, 0.14, 0.08, 0.38, yawp, "CatenaryWireDE", 1.2)
    # curved end horns on collector bow
    for side in (-1.0, 1.0):
        hx0 = xp - sp * (side * 0.86)
        hz0 = zp + cp * (side * 0.86)
        add_strut_world(scene, (hx0, p_wire - 0.04, hz0),
                        (hx0 + cp * side * 0.24, p_wire - 0.16, hz0 + sp * side * 0.24), 0.045, "GalvSteelDE", tile=1.2, caps=True)

    # rooftop subtle destination label on front module roof edge
    print(f"  [Cycle5 KVG Tram 4] 3 modules {len_front:.1f}+{len_mid:.1f}+{len_rear:.1f}m spanning s={s_front:.1f}..{s_rear:.1f}")
    return True


def add_zebra(scene, p0, p1, width=3.0):
    """Zebra crossing as RM_* white decal stripes just above live FSB road/paving surface."""
    fsb = scene.fsb
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.0:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    bar_w = 0.55
    gap_w = 0.50
    margin = max(0.25, (L - 2.4) * 0.14)
    usable = L - 2.0 * margin
    n_bars = max(2, int(usable / (bar_w + gap_w)))
    pitch = usable / n_bars
    cnt = 0
    W = float(width)
    for b in range(n_bars):
        uc = margin + (b + 0.5) * pitch
        u_a = uc - bar_w * 0.5
        u_b = uc + bar_w * 0.5
        ns = max(1, int(W / 2.0))
        for si in range(ns):
            va = -W * 0.5 + W * si / ns
            vb = -W * 0.5 + W * (si + 1) / ns
            corners = []
            for (uu, vv) in ((u_a, va), (u_a, vb), (u_b, vb), (u_b, va)):
                wx = x0 + ux * uu + vx * vv
                wz = z0 + uz * uu + vz * vv
                if not _is_road_surface(fsb, wx, wz, pad=0.02):
                    corners = None
                    break
                yy = float(fsb.surface_y(wx, wz, mode="road")) + 0.018
                corners.append((wx, yy, wz))
            if corners is None:
                continue
            add_quad_world(scene, corners[0], corners[1], corners[2], corners[3], "RM_CrosswalkWhite", 1.0, expected_n=(0.0, 1.0, 0.0))
            cnt += 1
    return cnt


def add_boulevard_trees(scene, positions, mask_boxes=None):
    fsb = scene.fsb
    placed = 0
    for k, (wx, wz) in enumerate(positions):
        wx, wz = safe_spot(scene, wx, wz, pad=1.25, max_r=5.0)
        if fsb.has_asphalt_pad(wx, wz, pad=0.85) or in_any_building(wx, wz, pad=1.1) or in_keep_clear(wx, wz, pad=1.3):
            continue
        if any(math.hypot(wx - px.get("pos_xz", (1e9, 1e9))[0], wz - px.get("pos_xz", (1e9, 1e9))[1]) < 4.5 for px in scene.prop_anchors):
            continue
        if any(math.hypot(wx - te["x"], wz - te["z"]) < 6.8 for te in scene.tree_instances):
            continue
        sp = "oak" if k % 3 == 2 else "linden"
        ent_t = scene.register_tree(f"{scene.name}_tree_{len(scene.tree_instances) + 1:02d}", wx, wz, species=sp,
                            scale=0.86 + 0.05 * (k % 4), yaw_deg=(k * 53.0) % 360.0, y_offset=-0.06)
        ent_t["species"] = sp
        placed += 1
    print(f"  [trees] placed={placed}/{len(positions)}")
    return placed


# ---------------------------------------------------------------------------
# Scene build wrappers
# ---------------------------------------------------------------------------

def keep_buildings(scene, bl):
    kept = []
    for i, b in enumerate(bl):
        if b["area_m2"] < 12.0 and not b.get("name"):
            continue
        small = b["polygon_world"]
        xs = [p[0] for p in small]
        zs = [p[1] for p in small]
        part = False
        for j, o in enumerate(bl):
            if i == j:
                continue
            if o["area_m2"] > b["area_m2"] * 1.05 and (not b.get("name") or o.get("name") == b.get("name")):
                oxs = [p[0] for p in o["polygon_world"]]
                ozs = [p[1] for p in o["polygon_world"]]
                if max(xs) < min(oxs) - 2 or min(xs) > max(oxs) + 2 or max(zs) < min(ozs) - 2 or min(zs) > max(ozs) + 2:
                    continue
                na = 0
                nt = 0
                for ii in range(5):
                    for jj in range(5):
                        x = min(xs) + (max(xs) - min(xs)) * (ii + 0.5) / 5.0
                        z = min(zs) + (max(zs) - min(zs)) * (jj + 0.5) / 5.0
                        if point_in_poly(x, z, small):
                            nt += 1
                            if point_in_poly(x, z, o["polygon_world"]):
                                na += 1
                if nt > 0 and na / float(nt) > 0.5:
                    part = True
                    break
        if part and (not b.get("name") or b.get("name") == "Gemeindehaus Karlskirche"):
            continue
        kept.append(b)
    return kept


def build_group_scene(eid, ename, anchor, radius, blds, gt, bbox, shop_list, custom_fn=None, gap_frac=None, lite_windows=False):
    sc = MapScene(eid, tiles=TILES, anchor_xz=anchor, radius=radius)
    register_custom_mats(sc)
    raw_lod2 = {}
    try:
        _lod2_p = os.path.join(SDIR, "refs", "lod2_ground_truth.json")
        if os.path.exists(_lod2_p):
            raw_lod2 = {b.get("id"): b for b in json.load(open(_lod2_p, "r", encoding="utf-8")).get("buildings", [])}
    except Exception:
        raw_lod2 = {}
    built = 0
    skipped = []
    for i, b in enumerate(blds):
        nm = b.get("name") or ""
        if custom_fn is not None:
            res = custom_fn(sc, b)
            if res == "handled":
                built += 1
                continue
            elif res == "skip":
                skipped.append(b["id"])
                continue
        src_poly = b["polygon_world"]
        if b["id"] in ("Building_DEHE06180000xb6l", "Building_DEHE06180000xb83") and b["id"] in raw_lod2:
            hull = raw_lod2[b["id"]].get("convex_hull_world") or []
            if len(hull) >= 3:
                src_poly = hull
        if b["id"] == "way/49935684":
            # Cycle 6b: clip the raw 20-pt Filmpalast cinema footprint at the sector's north limit (-6522)
            # so fit_poly keeps ~95% of the true LoD2 area (4402 m2 vs 3598 m2) and its SE street wall
            # aligns with the real building line + the full-footprint baked-FSB mask.
            _raw_f = [(float(p[0]), float(p[1])) for p in src_poly]
            _cl = []
            for _ii in range(len(_raw_f)):
                _pa = _raw_f[_ii]
                _pb = _raw_f[(_ii + 1) % len(_raw_f)]
                _ina = _pa[1] <= -6522.0
                _inb = _pb[1] <= -6522.0
                if _ina:
                    _cl.append(_pa)
                if _ina != _inb:
                    _tt = (-6522.0 - _pa[1]) / (_pb[1] - _pa[1])
                    _cl.append((_pa[0] + (_pb[0] - _pa[0]) * _tt, -6522.0))
            if len(_cl) >= 3:
                src_poly = _cl
        poly = fit_poly(sc, src_poly, bbox, pad=0.72, min_area=18.0)
        if poly is None:
            skipped.append((b["id"], round(b["area_m2"])))
            continue
        # shop text: nearest OSM shop
        shop_txt = None
        if b["area_m2"] >= 90.0 and b["height_m"] <= 24.0:
            best_d = 26.0
            for (sn, sx_, sz_) in shop_list:
                d = math.hypot(sx_ - b["cx"], sz_ - b["cz"])
                if d < best_d:
                    best_d = d
                    shop_txt = sn
        wall_mat = None
        roof_mode = "auto"
        roof_mat = "roof_slate_de"
        nm_l = nm.lower()
        if b["id"] == "relation/14773710":
            wall_mat, roof_mode, roof_mat = "plaster_grey_de", "flat", "roof_slate_de"
        elif "hugenotten" in nm_l:
            wall_mat, roof_mode, roof_mat = "plaster_warm_de", "hip", "roof_slate_de"
        elif "hessenland" in nm_l:
            wall_mat, roof_mode, roof_mat = "plaster_cream_de", "flat", "roof_slate_de"
        elif "victoria" in nm_l:
            wall_mat, roof_mode, roof_mat = "plaster_grey_de", "flat", "roof_slate_de"
        elif "parkhaus" in nm_l:
            wall_mat, roof_mode, roof_mat = "concrete_conc", "flat", "roof_slate_de"
        elif b["id"] == "way/1480699011":
            wall_mat, roof_mode, roof_mat = "plaster_warm_de", "hip", "roof_slate_de"
        elif b["id"] == "way/1209496309":
            wall_mat, roof_mode, roof_mat = "plaster_cream_de", "flat", "roof_slate_de"
        elif b["id"] == "way/49935684":
            # Cycle 6: historic Kassel Filmpalast cinema — warm sandstone/stucco, dense window bays & all-edge shopfronts
            wall_mat, roof_mode, roof_mat = "plaster_warm_de", "flat", "roof_slate_de"
            shop_txt = "FILMPALAST"
        elif "c&a" in nm_l:
            wall_mat, roof_mode, roof_mat = "plaster_grey_de", "flat", "roof_slate_de"
            shop_txt = "C&A"
        elif "gemeindehaus" in nm_l:
            wall_mat, roof_mode, roof_mat = "plaster_cream_de", "hip", "roof_slate_de"
        bname = kbk._ascii_clean(nm or b["id"], 28).replace(" ", "_")
        is_film = (b["id"] == "way/49935684")
        add_gb(sc, poly, bname, float(b["height_m"]), wall_mat=wall_mat, roof_mode=roof_mode, roof_mat=roof_mat,
               shop_text=shop_txt, idx=i, lite=lite_windows, dense_bays=is_film, all_shop_edges=is_film)
        built += 1
    print(f"  [{eid}] built={built} skipped={len(skipped)} {skipped[:12]}")
    return sc


def finalize_scene(sc, eid, ename):
    glb = os.path.join(LANDMARKS_DIR, eid + ".glb")
    man = os.path.join(EXPORTS_DIR, eid + "_manifest.json")
    ok, rep = sc.build_and_verify(glb, max_mib=MAX_MIB, out_manifest_json=man, raise_on_fail=False)
    print(f"[GLB {eid}] ok={ok} size={rep.get('size_mib')}MiB tris={rep.get('tris')} verts={rep.get('verts')} "
          f"road_hits={rep.get('road_hits')} lev={rep.get('max_levitation_m')} errors={rep.get('errors')[:4]}", flush=True)
    return {"scene": sc, "id": eid, "name": ename, "glb": glb, "report": rep}


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    os.makedirs(LANDMARKS_DIR, exist_ok=True)
    gt = kbk.load_sector_gt(SECTOR_ID)
    bl = gt["buildings"]
    bbox = [float(v) for v in gt["bbox"]]
    fsb_data = gt["fsb"]
    osm = json.load(open(os.path.join(SDIR, "refs", "osm_ground_truth.json"), "r", encoding="utf-8"))
    # shop list (name, wx, wz)
    shop_list = []
    for s in osm.get("shops") or []:
        nm = s.get("name")
        wx, wz = s.get("wx"), s.get("wz")
        if nm and wx is not None and wz is not None:
            t = kbk._ascii_clean(nm, 22).strip()
            if t and any(ch.isalpha() for ch in t):
                shop_list.append((t, float(wx), float(wz)))

    # Select kept buildings using temporary MapScene-free logic (point in poly only)
    kept = []
    for i, b in enumerate(bl):
        if b["area_m2"] < 12.0 and not b.get("name"):
            continue
        small = b["polygon_world"]
        xs = [p[0] for p in small]
        zs = [p[1] for p in small]
        part = False
        for j, o in enumerate(bl):
            if i == j:
                continue
            if o["area_m2"] > b["area_m2"] * 1.05 and (not b.get("name") or o.get("name") == b.get("name")):
                oxs = [p[0] for p in o["polygon_world"]]
                ozs = [p[1] for p in o["polygon_world"]]
                if max(xs) < min(oxs) - 2 or min(xs) > max(oxs) + 2 or max(zs) < min(ozs) - 2 or min(zs) > max(ozs) + 2:
                    continue
                na = 0
                nt = 0
                for ii in range(4):
                    for jj in range(4):
                        x = min(xs) + (max(xs) - min(xs)) * (ii + 0.5) / 4.0
                        z = min(zs) + (max(zs) - min(zs)) * (jj + 0.5) / 4.0
                        if point_in_poly(x, z, small):
                            nt += 1
                            if point_in_poly(x, z, o["polygon_world"]):
                                na += 1
                if nt > 0 and na / float(nt) > 0.5:
                    part = True
                    break
        if part and (not b.get("name") or b.get("name") == "Gemeindehaus Karlskirche"):
            continue
        kept.append(b)
    print(f"[KS-007] kept buildings: {len(kept)} / {len(bl)}", flush=True)

    # Populate global building polygons so lamps/trees/props/paving stay clear of all buildings
    raw_lod2_main = {}
    try:
        raw_lod2_main = {b.get("id"): b for b in json.load(open(os.path.join(SDIR, "refs", "lod2_ground_truth.json"), "r", encoding="utf-8")).get("buildings", [])}
    except Exception:
        pass
    all_polys = []
    for b in kept:
        if b["id"] in ("Building_DEHE06180000xb6l", "Building_DEHE06180000xb83") and b["id"] in raw_lod2_main:
            hull = raw_lod2_main[b["id"]].get("convex_hull_world") or []
            all_polys.append(hull if len(hull) >= 3 else b["polygon_world"])
        else:
            all_polys.append(b["polygon_world"])
    set_building_polys(all_polys)

    rath = [b for b in kept if b.get("name") == "Rathaus"][0]
    east = [b for b in kept if b["name"] == "Karlskirche" or b["id"] == "way/49935684" or (b["cx"] >= 6395.0 and b["name"] != "Rathaus")]
    west = [b for b in kept if b["name"] != "Rathaus" and b["cx"] < 6270.0]
    mid = [b for b in kept if b["name"] != "Rathaus" and b not in east and b not in west]
    west_n = [b for b in west if b["cz"] < -6715.0]
    west_s = [b for b in west if b["cz"] >= -6715.0]
    print(f"  groups: east={len(east)} west_n={len(west_n)} west_s={len(west_s)} mid={len(mid)}", flush=True)

    specs = []

    # ---------------- GLB 1: Rathaus hero ----------------
    print("\n=== Building ks007_rathaus_hero ===", flush=True)
    sc1 = MapScene("ks007_rathaus_hero", tiles=TILES, anchor_xz=(6338.0, -6659.0), radius=520.0)
    register_custom_mats(sc1)
    build_rathaus(sc1, rath["polygon_world"])
    add_plaza_amenities(sc1)
    specs.append(finalize_scene(sc1, "ks007_rathaus_hero", "KS-007 Kassel Rathaus Neo-Baroque Palace & Ehrenhof"))

    # ---------------- GLB 2: East + Karlskirche ----------------
    print("\n=== Building ks007_east_karlskirche ===", flush=True)
    karl = [b for b in east if b["name"] == "Karlskirche"][0]
    kcx = sum(p[0] for p in karl["polygon_world"]) / len(karl["polygon_world"])
    kcz = sum(p[1] for p in karl["polygon_world"]) / len(karl["polygon_world"])

    def custom_east(sc, b):
        if b["name"] == "Karlskirche":
            build_karlskirche(sc, (kcx, kcz))
            return "handled"
        return None

    east_plain = [b for b in east if b["name"] != "Karlskirche"]
    sc2 = build_group_scene("ks007_east_karlskirche", "KS-007 Karlskirche & East Obere Koenigsstrasse Blocks",
                            (6440.0, -6740.0), 520.0, east_plain, gt, bbox, shop_list, lite_windows=True)
    build_karlskirche(sc2, (kcx, kcz))
    build_altarplatz_oval_plaza(sc2, (kcx, kcz))
    # validated clear Karlsplatz boulevard trees
    add_boulevard_trees(sc2, [(6472.0, -6658.0), (6484.0, -6670.0), (6488.0, -6698.0),
                              (6476.0, -6708.0), (6450.0, -6690.0), (6448.0, -6672.0)], [])
    # Cycle 2: Karlsplatz 5 additional vetted mixed linden/oak trees + 3 east-side trees
    add_boulevard_trees(sc2, [(6467.0, -6677.5), (6470.5, -6691.5), (6456.5, -6684.5),
                              (6477.5, -6684.5), (6474.0, -6674.0),
                              (6462.0, -6822.0), (6454.0, -6822.0), (6462.0, -6814.0)], [])
    # Karlsplatz NW stone-curbed sidewalk arc + extra lamps
    add_curb_paver_ribbon(sc2, [(6448.0, -6700.0), (6456.0, -6692.0), (6464.0, -6686.0)], side=1, width=2.0, curb_h=0.12, curb_w=0.20, paver="concrete_block_de", sigma_m=4.0)
    for (lx, lz) in ((6472.3, -6679.1), (6461.1, -6677.7)):
        add_street_lamp(sc2, lx, lz, min_dedup_m=11.2)
    add_plaza_amenities(sc2)
    # Cycle 3/5: parked cars on validated flat asphalt-free Karlsplatz edge pockets (0 road_hits, 0 wheel_sink)
    for (cx_p, cz_p, yaw_p, st_p, col_p) in (
        (6434.0, -6736.0, 45.0, "sedan", (168, 172, 178)),
        (6462.0, -6812.0, 45.0, "wagon", (54, 66, 88)),
        (6462.0, -6642.0, 45.0, "sedan", (156, 162, 170)),
    ):
        if (not sc2.fsb.has_asphalt_pad(cx_p, cz_p, pad=2.9)) and (not in_any_building(cx_p, cz_p, pad=1.2)):
            ok_c = True
            cr, sr_ = math.cos(math.radians(yaw_p)), math.sin(math.radians(yaw_p))
            for lu in (-2.45, -1.2, 0.0, 1.2, 2.45):
                for lv in (-1.0, 0.0, 1.0):
                    px_c = cx_p + lu * cr - lv * sr_
                    pz_c = cz_p - (lu * sr_ + lv * cr)
                    if sc2.fsb.has_asphalt_pad(px_c, pz_c, pad=0.15) or in_any_building(px_c, pz_c, pad=0.5):
                        ok_c = False
                        break
                if not ok_c:
                    break
            if ok_c:
                try:
                    sc2.add_parked_car((cx_p, cz_p), yaw_p, style=st_p, color=col_p,
                                       base_y_override=sc2.ground_y(cx_p, cz_p))
                except Exception as exc:
                    print("  [warn] car:", exc)
    # Cycle 5: Karlsplatz edge extra cafes, glass windbreaks, bike racks, parked bikes & litter bins
    # (all spots validated 8-point ring clear of GM_ASPHALT, 0 road_hits)
    for ci_, (wx_, wz_, pm_) in enumerate((
        (6474.5, -6694.5, "ParasolCreamDE"),
        (6482.0, -6688.0, "ParasolForestDE"),
        (6458.0, -6712.0, "ParasolBurgundyDE"),
        (6482.0, -6702.0, "ParasolCreamDE"),
    )):
        add_cafe_set(sc2, wx_, wz_, parasol_mat=pm_, seed=ci_ + 11)
    for (wx_, wz_, yw_) in ((6462.0, -6682.0, 45.0), (6464.0, -6698.0, 45.0), (6480.0, -6690.0, 135.0)):
        add_cafe_windbreak(sc2, wx_, wz_, yaw_deg=yw_, length=2.4)
    kp_racks = kp_bikes = kp_bins = 0
    for ri_, (gx_, gz_, gyaw_) in enumerate(((6456.0, -6670.0, 45.0), (6486.0, -6662.0, 45.0), (6450.0, -6660.0, 45.0))):
        wx2, wz2 = safe_spot(sc2, gx_, gz_, pad=0.65, max_r=4.0)
        if add_bike_rack(sc2, wx2, wz2, yaw_deg=gyaw_, hoops=2):
            kp_racks += 1
            bcols = ("KvgGreenDE", "PortalBronzeDE", "FlagRedDE", "DarkMetalFrameDE")
            if add_parked_bike(sc2, wx2 + 0.42, wz2 - 0.42, yaw_deg=gyaw_ + 90.0, color_mat=bcols[ri_ % len(bcols)]):
                kp_bikes += 1
    for (gx_, gz_) in ((6455.0, -6684.0), (6466.0, -6648.0), (6482.0, -6688.5), (6476.0, -6700.0)):
        wx2, wz2 = safe_spot(sc2, gx_, gz_, pad=0.55, max_r=4.0)
        if add_litter_bin(sc2, wx2, wz2, yaw_deg=45.0, mat="KvgGreenDE"):
            kp_bins += 1
    print(f"  [Cycle5 Karlsplatz clutter] racks={kp_racks} bikes={kp_bikes} bins={kp_bins}")
    sp2 = finalize_scene(sc2, "ks007_east_karlskirche", "KS-007 Karlskirche & East Obere Koenigsstrasse Blocks")
    # Cycle 6b: full-footprint mask over the real Filmpalast cinema (raw OSM/LoD2 bbox 6383..6484 x -6622..-6520)
    # so the baked FSB building 47 (tile 412_386) is completely hidden instead of protruding as a shadowed
    # grey SE wall wedge in front of our GLB facade and z-fighting with its windows.
    sp2["extra_masks"] = [{"minX": 6382.8, "maxX": 6484.6, "minZ": -6622.9, "maxZ": -6519.7}]
    specs.append(sp2)

    # ---------------- GLB 3: Streetscape ----------------
    print("\n=== Building ks007_streetscape_tram ===", flush=True)
    sc3 = MapScene("ks007_streetscape_tram", tiles=TILES, anchor_xz=(6290.0, -6715.0), radius=520.0)
    register_custom_mats(sc3)
    long_rails = add_tram_corridor(sc3, fsb_data, bbox)
    add_catenary(sc3, long_rails, bbox)
    add_tram_platforms_and_stops(sc3, fsb_data)
    # Cycle 2: crisp 3D granite-curbed sidewalks along Obere Koenigsstrasse (0 curb_wavy, 0 road_hits)
    add_corridor_curbs_and_sidewalks(sc3, gt)
    for (lx, lz) in ((6342.0, -6715.0), (6325.5, -6720.5), (6333.0, -6729.9), (6354.0, -6715.0)):
        add_street_lamp(sc3, lx, lz, min_dedup_m=11.2)
    add_stvo_signs_safe(sc3, fsb_data, max_n=16)
    # lamp corridors along Obere Koenigsstrasse both sides + Fuenffensterstrasse + Wilhelmsstrasse
    lamp_corr = []
    for off in (-10.5, 10.5):
        pts = []
        for (x, z) in ((6270.0, -6636.0), (6360.0, -6726.0), (6490.0, -6856.0)):
            pts.append((x + 0.7071 * off, z + 0.7071 * off))
        lamp_corr.append((pts, 30.0))
    lamp_corr.append(([(6255.0, -6635.0), (6200.0, -6690.0), (6130.0, -6760.0)], 30.0))
    lamp_corr.append(([(6265.0, -6635.0), (6325.0, -6550.0)], 28.0))
    lamp_corr.append(([(6360.0, -6730.0), (6440.0, -6680.0)], 28.0))
    add_lamps_along(sc3, lamp_corr)
    # zebra crossings (RM decals) at key junctions & OSM zebra nodes
    zebra_defs = [
        ((6271.8, -6640.2), (6280.2, -6631.8), 3.0),    # Fuenffensterstrasse / Obere Koenigsstr
        ((6257.8, -6626.2), (6266.2, -6617.8), 3.0),    # main intersection NW
        ((6296.2, -6801.1), (6298.8, -6797.5), 2.8),    # OSM zebra near Rathaus/Seidlerstr
        ((6220.4, -6572.6), (6220.2, -6568.0), 2.8),    # OSM zebra at Fuenffensterstr north
    ]
    zc = 0
    for (p0, p1, wd) in zebra_defs:
        zc += add_zebra(sc3, p0, p1, wd)
    print(f"  [zebra] quads={zc}")
    # bollards/planters/postbox near forecourt edge / stops
    prop_spots_boll = [(6292.0, -6628.0), (6280.0, -6640.0), (6300.0, -6618.0), (6360.0, -6552.0),
                       (6420.0, -6650.0), (6220.0, -6690.0)]
    nb = 0
    for (px, pz) in prop_spots_boll:
        wx, wz = safe_spot(sc3, px, pz, pad=0.55, max_r=4.0)
        if sc3.fsb.has_asphalt_pad(wx, wz, pad=0.35) or in_any_building(wx, wz, pad=0.35):
            continue
        try:
            furniture_de.add_stvo_bollard(sc3, (wx, wz), yaw=0.0, style="urban_bollard", add_collider=False)
            nb += 1
        except Exception as exc:
            print("  [warn] bollard:", exc)
    for (px, pz, sd) in ((6307.0, -6628.0, 11), (6326.0, -6728.0, 12), (6255.0, -6618.0, 13), (6386.0, -6550.0, 14)):
        wx, wz = safe_spot(sc3, px, pz, pad=0.9, max_r=4.0)
        if sc3.fsb.has_asphalt_pad(wx, wz, pad=0.6) or in_any_building(wx, wz, pad=0.5):
            continue
        try:
            furniture_de.add_hex_concrete_planter(sc3, (wx, wz), yaw=0.0, with_shrub=True, seed=sd, add_collider=False)
        except Exception as exc:
            print("  [warn] planter:", exc)
    for (px, pz) in ((6379.8, -6704.7),):
        wx, wz = safe_spot(sc3, px, pz, pad=0.6, max_r=4.0)
        if (not sc3.fsb.has_asphalt_pad(wx, wz, pad=0.4)) and (not in_any_building(wx, wz, pad=0.4)):
            try:
                furniture_de.add_deutsche_post_box(sc3, (wx, wz), yaw=0.0, add_collider=False)
            except Exception as exc:
                print("  [warn] postbox:", exc)
    print(f"  [props] bollards={nb}")
    # Cycle 3: clean asphalt-free parking pockets along corridor + bike racks + litter bins
    for (cx_p, cz_p, yaw_p, st_p, col_p) in (
        (6483.9, -6833.6, 45.7, "sedan", (46, 58, 82)),
        (6497.0, -6840.2, 45.7, "wagon", (176, 178, 180)),
        (6462.5, -6811.0, 46.4, "sedan", (118, 32, 32)),
        (6290.0, -6784.0, 135.0, "sedan", (170, 174, 178)),
        (6362.0, -6832.0, 45.0, "wagon", (52, 68, 90)),
    ):
        if (not sc3.fsb.has_asphalt_pad(cx_p, cz_p, pad=2.9)) and (not in_any_building(cx_p, cz_p, pad=1.2)):
            ok_c = True
            cr, sr_ = math.cos(math.radians(yaw_p)), math.sin(math.radians(yaw_p))
            for lu in (-2.45, -1.2, 0.0, 1.2, 2.45):
                for lv in (-1.0, 0.0, 1.0):
                    px_c = cx_p + lu * cr - lv * sr_
                    pz_c = cz_p - (lu * sr_ + lv * cr)
                    if sc3.fsb.has_asphalt_pad(px_c, pz_c, pad=0.15) or in_any_building(px_c, pz_c, pad=0.5):
                        ok_c = False
                        break
                if not ok_c:
                    break
            if ok_c:
                try:
                    sc3.add_parked_car((cx_p, cz_p), yaw_p, style=st_p, color=col_p,
                                       base_y_override=sc3.ground_y(cx_p, cz_p))
                except Exception as exc:
                    print("  [warn] car:", exc)
    # Cycle 4: street-level urban life along Obere Koenigsstrasse tram corridor sidewalks:
    # Anlehnbuegel bike racks + parked bicycles + municipal litter bins at validated off=-6.35 / +6.35 stations
    rail_main = None
    for r in (fsb_data.get("tram_rails") or []):
        if abs(float(r.get("length_m") or 0.0) - 308.22) < 1.5:
            rail_main = r.get("pts") or []
            break
    if rail_main and len(rail_main) >= 4:
        pts_r4 = [(float(p[0]), float(p[2])) for p in rail_main]
        cum_r4 = [0.0]
        for i in range(len(pts_r4) - 1):
            cum_r4.append(cum_r4[-1] + math.hypot(pts_r4[i + 1][0] - pts_r4[i][0], pts_r4[i + 1][1] - pts_r4[i][1]))
        total_r4 = cum_r4[-1]

        def rail_at_s(s_, off_):
            sc_ = max(0.0, min(total_r4, float(s_)))
            for i in range(len(pts_r4) - 1):
                if cum_r4[i] <= sc_ <= cum_r4[i + 1] or i == len(pts_r4) - 2:
                    seg = max(1e-6, cum_r4[i + 1] - cum_r4[i])
                    t_ = (sc_ - cum_r4[i]) / seg
                    x_ = pts_r4[i][0] + (pts_r4[i + 1][0] - pts_r4[i][0]) * t_
                    z_ = pts_r4[i][1] + (pts_r4[i + 1][1] - pts_r4[i][1]) * t_
                    dx_ = pts_r4[i + 1][0] - pts_r4[i][0]
                    dz_ = pts_r4[i + 1][1] - pts_r4[i][1]
                    L_ = math.hypot(dx_, dz_) or 1.0
                    nx_, nz_ = -dz_ / L_, dx_ / L_
                    # yaw along rail tangent (heading degrees where fx=cos(yaw), fz=-sin(yaw))
                    yaw_ = math.degrees(math.atan2(-dz_, dx_))
                    return x_ + nx_ * off_, z_ + nz_ * off_, yaw_
            return pts_r4[-1][0], pts_r4[-1][1], 0.0

        n_racks = 0; n_bikes = 0; n_bins = 0
        rack_stations = [(38, -6.35), (50, 6.35), (62, -6.35), (78, 6.35), (110, -6.35),
                         (142, 6.35), (174, -6.35), (206, 6.35), (254, -6.35), (286, 6.35)]
        bike_cols = ("KvgGreenDE", "PortalBronzeDE", "FlagRedDE", "DarkMetalFrameDE", "PortalBronzeDE")
        for ri_, (s_, off_) in enumerate(rack_stations):
            wx_, wz_, yaw_ = rail_at_s(s_, off_)
            # rack slot axis perpendicular to street (yaw_+90); hoops spaced along street tangent
            if add_bike_rack(sc3, wx_, wz_, yaw_deg=yaw_ + 90.0, hoops=2):
                n_racks += 1
                # park 1 bicycle alongside each rack (80% of racks)
                if ri_ % 5 != 4:
                    bstep = 0.55 if off_ > 0 else -0.55
                    bx_, bz_, byaw_ = rail_at_s(s_ + 0.42, off_ + bstep)
                    if add_parked_bike(sc3, bx_, bz_, yaw_deg=byaw_ + 90.0, color_mat=bike_cols[ri_ % len(bike_cols)]):
                        n_bikes += 1
        bin_stations = [(44, 6.35), (56, -6.35), (72, 6.35), (90, -6.35), (118, 6.35), (134, -6.35),
                        (150, 6.35), (166, -6.35), (182, 6.35), (222, -6.35), (238, 6.35), (262, -6.35), (278, 6.35)]
        for bi_, (s_, off_) in enumerate(bin_stations):
            wx_, wz_, yaw_ = rail_at_s(s_, off_ + 0.35)
            if add_litter_bin(sc3, wx_, wz_, yaw_deg=yaw_, mat="KvgGreenDE" if bi_ % 3 != 2 else "DarkMetalFrameDE"):
                n_bins += 1
        # extra racks & bins near Galeria main frontage / Rathaus perimeter (validated clear pads)
        # Cycle 5: moved away from Rail 10 tram track / diag_tram_kvg camera at (6386,-6754)
        for (gx_, gz_, gyaw_) in ((6333.2, -6744.5, 45.0), (6315.5, -6736.5, 45.0), (6408.0, -6778.0, 45.0)):
            wx2, wz2 = safe_spot(sc3, gx_, gz_, pad=0.65, max_r=4.0)
            if add_bike_rack(sc3, wx2, wz2, yaw_deg=gyaw_, hoops=2):
                n_racks += 1
                if add_parked_bike(sc3, wx2 + 0.45, wz2 - 0.45, yaw_deg=gyaw_ + 90.0, color_mat=bike_cols[n_racks % len(bike_cols)]):
                    n_bikes += 1
        for (gx_, gz_) in ((6335.8, -6742.0), (6331.0, -6728.0), (6402.0, -6772.0), (6362.0, -6688.5)):
            wx2, wz2 = safe_spot(sc3, gx_, gz_, pad=0.6, max_r=4.0)
            if add_litter_bin(sc3, wx2, wz2, yaw_deg=45.0, mat="KvgGreenDE"):
                n_bins += 1
        # Cycle 5: expand urban furniture to Fuenffensterstrasse corridor (all 6 validated
        # ring-clear of GM_ASPHALT; SW (6204,-6716) rejected because rim overlapped asphalt)
        for (gx_, gz_, gyaw_) in ((6270.0, -6620.0, 45.0), (6278.0, -6612.0, 45.0), (6286.0, -6604.0, 45.0),
                                  (6294.0, -6596.0, 45.0), (6302.0, -6588.0, 45.0), (6310.0, -6580.0, 45.0)):
            wx2, wz2 = safe_spot(sc3, gx_, gz_, pad=0.65, max_r=3.5)
            if add_bike_rack(sc3, wx2, wz2, yaw_deg=gyaw_, hoops=2):
                n_racks += 1
                if add_parked_bike(sc3, wx2 + 0.42, wz2 - 0.42, yaw_deg=gyaw_ + 90.0, color_mat=bike_cols[n_racks % len(bike_cols)]):
                    n_bikes += 1
        for (gx_, gz_) in ((6274.0, -6626.0), (6282.0, -6616.0), (6290.0, -6608.0), (6298.0, -6600.0),
                           (6306.0, -6592.0), (6314.0, -6578.0)):
            wx2, wz2 = safe_spot(sc3, gx_, gz_, pad=0.55, max_r=3.5)
            if add_litter_bin(sc3, wx2, wz2, yaw_deg=45.0, mat="KvgGreenDE"):
                n_bins += 1
        print(f"  [Cycle4/5 urban life] bike_racks={n_racks} parked_bikes={n_bikes} litter_bins={n_bins}")
        # Cycle 6: expand cafe windbreaks & benches to Fuenffensterstrasse and Galeria corridor sidewalks
        n_wb6 = n_bn6 = 0
        for (gx_, gz_, gyaw_) in ((6262.0, -6628.0, 45.0), (6254.0, -6636.0, 45.0), (6246.0, -6644.0, 45.0),
                                  (6258.0, -6632.0, 135.0), (6266.0, -6624.0, 135.0)):
            if add_cafe_windbreak(sc3, gx_, gz_, yaw_deg=gyaw_, length=2.2):
                n_wb6 += 1
        for (gx_, gz_, byaw_) in ((6320.0, -6740.0, 45.0), (6340.0, -6760.0, 45.0),
                                  (6300.0, -6720.0, 45.0), (6310.0, -6730.0, 45.0), (6325.0, -6765.0, 135.0)):
            if (not sc3.fsb.has_asphalt_pad(gx_, gz_, pad=0.6)) and (not in_any_building(gx_, gz_, pad=0.5)):
                try:
                    furniture_de.add_german_park_bench(sc3, (gx_, gz_), yaw=byaw_, length=1.8, add_collider=False)
                    n_bn6 += 1
                except Exception as exc:
                    print("  [warn] bench c6:", exc)
        print(f"  [Cycle6 Fuenffensterstrasse] windbreaks={n_wb6} benches={n_bn6}")
    # Cycle 5: static grounded KVG Tram 4 car on Rail 10 ('4 Mattenberg')
    if rail_main and len(rail_main) >= 4:
        try:
            add_kvg_tram4(sc3, rail_main, s_front=116.0, s_rear=142.7)
        except Exception as exc:
            print("  [warn] KVG Tram 4:", exc)
    specs.append(finalize_scene(sc3, "ks007_streetscape_tram", "KS-007 Obere Koenigsstrasse Tram Corridor & Streetscape"))

    # ---------------- GLB 4: West North / Brueder-Grimm-Platz + Staendeplatz ----------------
    print("\n=== Building ks007_west_north_bgp ===", flush=True)
    sc4 = build_group_scene("ks007_west_north_bgp", "KS-007 Brueder-Grimm-Platz & Northwest Blocks",
                            (6150.0, -6780.0), 520.0, west_n, gt, bbox, shop_list)
    fsb4 = sc4.fsb
    # Brueder-Grimm-Platz conformal paving, monument, benches, lamps
    add_conformal_paving_grid(sc4, 6104.0, 6196.0, -6770.0, -6660.0, step=4.0, pad=0.22, label="Brueder-Grimm-Platz")
    add_brothers_grimm_monument(sc4)
    add_plaza_plaque(sc4, 6142.0, -6732.0, "BRUEDER-GRIMM-PLATZ", yaw_deg=35.0)
    bgp_trees = [
        (6124.0, -6748.0), (6138.0, -6762.0), (6176.0, -6764.0), (6170.0, -6724.0), (6178.0, -6696.0),
        (6126.0, -6684.0), (6100.0, -6652.0), (6110.0, -6636.0), (6138.0, -6624.0), (6120.0, -6596.0),
        (6148.0, -6576.0), (6118.0, -6612.0), (6174.0, -6588.0), (6104.0, -6628.0),
    ]
    add_boulevard_trees(sc4, bgp_trees, [])
    nb4 = 0
    for (bx, bz) in ((6133.2, -6737.5), (6127.9, -6744.4), (6157.1, -6713.5), (6164.8, -6705.9), (6140.0, -6758.0)):
        bx2, bz2 = safe_spot(sc4, bx, bz, pad=0.7, max_r=4.0)
        if fsb4.has_asphalt_pad(bx2, bz2, pad=0.5) or in_any_building(bx2, bz2, pad=0.4):
            continue
        try:
            furniture_de.add_german_park_bench(sc4, (bx2, bz2), yaw=45.0, length=1.8, add_collider=False)
            nb4 += 1
        except Exception as exc:
            print("  [warn] bench:", exc)
    nl4 = 0
    for (lx, lz) in ((6148.0, -6624.0), (6174.0, -6596.0), (6136.0, -6712.0), (6164.0, -6748.0)):
        if add_street_lamp(sc4, lx, lz, min_dedup_m=12.0):
            nl4 += 1
    # Staendeplatz oval/civic square (SW deep corner of sector, around x 6088..6172, z -6820..-6904)
    add_conformal_paving_grid(sc4, 6088.0, 6172.0, -6902.0, -6822.0, step=4.2, pad=0.25, label="Staendeplatz")
    st_spot = find_clear_disc(sc4, 6126.0, -6862.0, 2.3, search_r=18.0, step=1.5)
    if st_spot is None:
        st_spot = find_clear_disc(sc4, 6126.0, -6862.0, 1.8, search_r=22.0, step=1.5)
    if st_spot is not None:
        add_circular_basin(sc4, st_spot[0], st_spot[1], r_out=2.2, rim_h=0.55, with_figure=True)
        add_plaza_plaque(sc4, st_spot[0] + 3.6, st_spot[1] + 0.6, "STAENDEPLATZ", yaw_deg=0.0)
        print(f"  [Staendeplatz] fountain at ({st_spot[0]:.1f},{st_spot[1]:.1f})")
    nb_st = 0
    for (bx, bz) in ((6148.0, -6846.0), (6116.0, -6860.0), (6150.0, -6836.0), (6134.0, -6878.0)):
        if fsb4.has_asphalt_pad(bx, bz, pad=0.6) or in_any_building(bx, bz, pad=0.4) or in_keep_clear(bx, bz, pad=0.5):
            continue
        try:
            furniture_de.add_german_park_bench(sc4, (bx, bz), yaw=45.0, length=1.8, add_collider=False)
            nb_st += 1
        except Exception as exc:
            print("  [warn] bench:", exc)
    nl_st = 0
    for (lx, lz) in ((6114.0, -6862.0), (6152.0, -6842.0), (6164.0, -6880.0), (6128.0, -6898.0)):
        if add_street_lamp(sc4, lx, lz, min_dedup_m=12.0):
            nl_st += 1
    st_trees = [(6150.0, -6836.0), (6166.0, -6826.0), (6158.0, -6866.0), (6124.0, -6868.0), (6144.0, -6900.0)]
    add_boulevard_trees(sc4, st_trees, [])
    # Cycle 2: 15 additional vetted mixed linden/oak trees (Staendeplatz, BGP & west/north boulevard)
    add_boulevard_trees(sc4, [
        (6134.0, -6861.0), (6134.0, -6852.0), (6116.0, -6867.0), (6128.0, -6876.0), (6119.0, -6876.0), (6110.0, -6861.0),
        (6140.0, -6729.0), (6132.0, -6745.0), (6152.0, -6745.0), (6148.0, -6721.0), (6144.0, -6753.0),
        (6142.0, -6854.0), (6149.0, -6847.0), (6163.0, -6875.0), (6142.0, -6840.0),
    ], [])
    # Cycle 2: 8 recovered clear streetlamp positions around Staendeplatz & Brueder-Grimm-Platz
    for (lx, lz) in ((6138.0, -6860.0), (6124.2, -6869.2), (6132.4, -6849.4), (6132.5, -6876.9),
                     (6146.6, -6726.9), (6130.1, -6736.4), (6146.6, -6749.1), (6139.3, -6758.8)):
        add_street_lamp(sc4, lx, lz, min_dedup_m=11.2)
    # Cycle 2: crisp 3D granite-curbed sidewalk ribbons along Staendeplatz
    add_curb_paver_ribbon(sc4, [(6115.0, -6882.0), (6126.0, -6884.0), (6137.0, -6882.0)], side=1, width=2.1, curb_h=0.12, curb_w=0.22, paver="concrete_block_de", sigma_m=4.0)
    add_curb_paver_ribbon(sc4, [(6102.0, -6862.0), (6108.0, -6868.0), (6112.0, -6873.0)], side=1, width=2.1, curb_h=0.12, curb_w=0.22, paver="concrete_block_de", sigma_m=4.0)
    add_plaza_amenities(sc4)
    # Cycle 5: expand bike racks, parked bikes, litter bins & cafe windbreaks to Brueder-Grimm-Platz & Staendeplatz
    c4_racks = c4_bikes = c4_bins = c4_wb = 0
    bike_cols4 = ("KvgGreenDE", "PortalBronzeDE", "FlagRedDE", "DarkMetalFrameDE")
    for ri_, (gx_, gz_, gyaw_) in enumerate((
        (6148.0, -6720.0, 45.0), (6164.0, -6734.0, 45.0), (6144.0, -6726.0, 45.0),
        (6120.0, -6872.0, 45.0), (6142.0, -6854.0, 45.0), (6150.0, -6840.0, 45.0),
    )):
        wx2, wz2 = safe_spot(sc4, gx_, gz_, pad=0.65, max_r=3.5)
        if add_bike_rack(sc4, wx2, wz2, yaw_deg=gyaw_, hoops=2):
            c4_racks += 1
            if ri_ % 3 != 2 and add_parked_bike(sc4, wx2 + 0.42, wz2 - 0.42, yaw_deg=gyaw_ + 90.0, color_mat=bike_cols4[ri_ % len(bike_cols4)]):
                c4_bikes += 1
    for (gx_, gz_) in ((6134.0, -6742.0), (6150.0, -6716.0), (6162.0, -6726.0),
                       (6116.0, -6864.0), (6136.0, -6860.0), (6146.0, -6848.0), (6156.0, -6834.0)):
        wx2, wz2 = safe_spot(sc4, gx_, gz_, pad=0.55, max_r=3.5)
        if add_litter_bin(sc4, wx2, wz2, yaw_deg=45.0, mat="KvgGreenDE"):
            c4_bins += 1
    for (gx_, gz_, gyaw_) in ((6162.0, -6722.0, 45.0), (6132.0, -6742.0, 135.0),
                              (6148.0, -6858.0, 45.0), (6126.0, -6876.0, 135.0)):
        wx2, wz2 = safe_spot(sc4, gx_, gz_, pad=0.65, max_r=3.0)
        if add_cafe_windbreak(sc4, wx2, wz2, yaw_deg=gyaw_, length=2.2):
            c4_wb += 1
    print(f"  [Cycle5 BGP/Staendeplatz clutter] racks={c4_racks} bikes={c4_bikes} bins={c4_bins} windbreaks={c4_wb}")
    print(f"  [BGP+Staendeplatz] benches={nb4}/{nb_st} lamps={nl4}/{nl_st}")
    specs.append(finalize_scene(sc4, "ks007_west_north_bgp", "KS-007 Brueder-Grimm-Platz & Northwest Blocks"))

    # ---------------- GLB 5: West South Blocks ----------------
    print("\n=== Building ks007_west_south_blocks ===", flush=True)
    sc5 = build_group_scene("ks007_west_south_blocks", "KS-007 Southwest Quarter Blocks",
                            (6200.0, -6660.0), 520.0, west_s, gt, bbox, shop_list)
    add_boulevard_trees(sc5, [(6168.0, -6700.0), (6182.0, -6712.0), (6216.0, -6638.0),
                              (6182.0, -6648.0), (6248.0, -6698.0), (6234.0, -6710.0)], [])
    # Cycle 2: 5 more vetted mixed linden/oak trees in SW quarter
    add_boulevard_trees(sc5, [(6166.0, -6664.0), (6158.0, -6688.0), (6198.0, -6696.0),
                              (6174.0, -6656.0), (6206.0, -6688.0)], [])
    # Cycle 5: light street furniture expansion in SW quarter
    c5_racks = c5_bikes = c5_bins = 0
    bike_cols5 = ("KvgGreenDE", "PortalBronzeDE", "FlagRedDE")
    for ri_, (gx_, gz_, gyaw_) in enumerate(((6180.0, -6700.0, 45.0), (6206.0, -6672.0, 45.0), (6212.0, -6642.0, 45.0))):
        wx2, wz2 = safe_spot(sc5, gx_, gz_, pad=0.65, max_r=3.5)
        if add_bike_rack(sc5, wx2, wz2, yaw_deg=gyaw_, hoops=2):
            c5_racks += 1
            if add_parked_bike(sc5, wx2 + 0.42, wz2 - 0.42, yaw_deg=gyaw_ + 90.0, color_mat=bike_cols5[ri_ % 3]):
                c5_bikes += 1
    for (gx_, gz_) in ((6186.0, -6708.0), (6212.0, -6662.0), (6202.0, -6682.0), (6176.0, -6672.0)):
        wx2, wz2 = safe_spot(sc5, gx_, gz_, pad=0.55, max_r=3.5)
        if add_litter_bin(sc5, wx2, wz2, yaw_deg=45.0, mat="KvgGreenDE"):
            c5_bins += 1
    print(f"  [Cycle5 SW clutter] racks={c5_racks} bikes={c5_bikes} bins={c5_bins}")
    # Cycle 6: add cafe windbreaks & park benches along SW quarter building edges (validated clear pads)
    c6_wb = c6_bn = 0
    for (gx_, gz_, gyaw_) in ((6170.0, -6700.0, 45.0), (6214.0, -6662.0, 45.0), (6218.0, -6676.0, 135.0)):
        wx2, wz2 = safe_spot(sc5, gx_, gz_, pad=0.65, max_r=3.0)
        if add_cafe_windbreak(sc5, wx2, wz2, yaw_deg=gyaw_, length=2.2):
            c6_wb += 1
    for (gx_, gz_, byaw_) in ((6210.0, -6684.0, 45.0), (6168.0, -6698.0, 45.0), (6214.0, -6660.0, 45.0)):
        wx2, wz2 = safe_spot(sc5, gx_, gz_, pad=0.65, max_r=3.0)
        if (not sc5.fsb.has_asphalt_pad(wx2, wz2, pad=0.55)) and (not in_any_building(wx2, wz2, pad=0.45)):
            try:
                furniture_de.add_german_park_bench(sc5, (wx2, wz2), yaw=byaw_, length=1.8, add_collider=False)
                c6_bn += 1
            except Exception as exc:
                print("  [warn] bench sc5:", exc)
    print(f"  [Cycle6 SW clutter] windbreaks={c6_wb} benches={c6_bn}")
    specs.append(finalize_scene(sc5, "ks007_west_south_blocks", "KS-007 Southwest Quarter Blocks"))

    # ---------------- GLB 6: Mid blocks + Galeria hero ----------------
    print("\n=== Building ks007_obere_koenigsstr_blocks ===", flush=True)
    sc6 = MapScene("ks007_obere_koenigsstr_blocks", tiles=TILES, anchor_xz=(6320.0, -6730.0), radius=520.0)
    register_custom_mats(sc6)
    built6 = 0
    skip6 = []
    gal = None
    for i, b in enumerate(mid):
        if b["id"] == "way/43846567":
            gal = b
            continue
        src_poly = b["polygon_world"]
        if b["id"] in ("Building_DEHE06180000xb6l", "Building_DEHE06180000xb83") and b["id"] in raw_lod2_main:
            hull = raw_lod2_main[b["id"]].get("convex_hull_world") or []
            if len(hull) >= 3:
                src_poly = hull
        poly = fit_poly(sc6, src_poly, bbox, pad=0.72, min_area=18.0)
        if poly is None:
            skip6.append((b["id"], round(b["area_m2"])))
            continue
        shop_txt = None
        if b["area_m2"] >= 90.0 and b["height_m"] <= 24.0:
            best_d = 26.0
            for (sn, sx_, sz_) in shop_list:
                d = math.hypot(sx_ - b["cx"], sz_ - b["cz"])
                if d < best_d:
                    best_d = d
                    shop_txt = sn
        nm = b.get("name") or ""
        nm_l = nm.lower()
        wall_mat, roof_mode, roof_mat = None, "auto", "roof_slate_de"
        if "hugenotten" in nm_l:
            wall_mat, roof_mode, roof_mat = "plaster_warm_de", "hip", "roof_slate_de"
        elif b["id"] == "way/38161006":
            wall_mat, roof_mode, roof_mat = "plaster_warm_de", "hip", "roof_slate_de"
        elif b["id"] == "way/126175387":
            wall_mat, roof_mode, roof_mat = "plaster_grey_de", "flat", "roof_slate_de"
        bname = kbk._ascii_clean(nm or b["id"], 28).replace(" ", "_")
        add_gb(sc6, poly, bname, float(b["height_m"]), wall_mat=wall_mat, roof_mode=roof_mode, roof_mat=roof_mat,
               shop_text=shop_txt, idx=i, lite=True)
        built6 += 1
    gal_ok = False
    if gal is not None:
        gal_ok = build_galeria(sc6, gal)
        if gal_ok:
            built6 += 1
        else:
            skip6.append(("Galeria", "custom_fail"))
    print(f"  [sc6] built={built6} skipped={len(skip6)} {skip6[:12]} galeria={gal_ok}", flush=True)
    # Cycle 4: moved (6360.0,-6686.0) out of Ehrenhof clear box to validated perimeter spot (6378.0,-6704.0)
    add_boulevard_trees(sc6, [(6286.0, -6724.0), (6302.0, -6738.0), (6336.0, -6756.0), (6378.0, -6704.0)], [])
    # Cycle 2: 8 more vetted mixed linden/oak trees in central & north blocks
    add_boulevard_trees(sc6, [(6333.0, -6767.0), (6347.0, -6788.0), (6347.0, -6746.0),
                              (6326.0, -6774.0), (6340.0, -6795.0),
                              (6324.0, -6570.0), (6315.0, -6579.0), (6378.0, -6570.0)], [])
    specs.append(finalize_scene(sc6, "ks007_obere_koenigsstr_blocks", "KS-007 Obere Koenigsstrasse Central Blocks & Galeria"))

    # ---------------- Atomic registration ----------------
    print("\n=== Registering KS-007 entries ===", flush=True)
    reg = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=gt["sector"]["existing_landmark_ids"])
    print("  registered:", {k: (v if not isinstance(v, list) else len(v)) for k, v in reg.items()})

    # ---------------- Cycle 4: attach engine `clearTrees` suppression boxes ----------------
    # Root cause found in Cycle 3 visual QA: stock FSB OSM tile trees in 412_386 grew right in front of
    # Karlskirche's portico (ST at 6453.8,-6631.6 / 6462.4,-6639.7 / 6466.4,-6635.4 / 6470.8,-6631.1).
    # Also attach explicit Ehrenhof clear box covering ENTIRE Rathaus forecourt + stairs + portico approach.
    try:
        lm_path = ksh.LANDMARKS_JSON
        with open(lm_path, "r", encoding="utf-8") as f:
            lm_data = json.load(f)
        ks_entries = [e for e in lm_data.get("buildings", []) if e.get("sectorId") == SECTOR_ID]
        clear_map = {
            "ks007_rathaus_hero": [
                {"minX": 6288.0, "maxX": 6376.0, "minZ": -6712.0, "maxZ": -6624.0},  # ENTIRE Ehrenhof plaza, stairs & portico approach
            ],
            "ks007_east_karlskirche": [
                {"minX": 6444.0, "maxX": 6498.0, "minZ": -6660.0, "maxZ": -6620.0},  # Karlsplatz NW approach / portico unobstructed view corridor
            ],
        }
        for e in ks_entries:
            eid = str(e.get("id", ""))
            if eid in clear_map:
                e["clearTrees"] = clear_map[eid]
        res2 = ksh.register_sector_entries(SECTOR_ID, ks_entries, supersedes=gt["sector"]["existing_landmark_ids"])
        print("  clearTrees attached:", {k: len(v) for k, v in clear_map.items()}, "sacred_tha=", res2.get("sacred_tha_intact"))
    except Exception as exc:
        print("  clearTrees patch failed:", exc)

    manifest = {
        "sector_id": SECTOR_ID,
        "cycle": 6,
        "glbs": [{"id": s["id"], "glb": os.path.basename(s["glb"]), "size_mib": s["report"].get("size_mib"),
                  "tris": s["report"].get("tris"), "verts": s["report"].get("verts"),
                  "road_hits": s["report"].get("road_hits"), "levitation": s["report"].get("max_levitation_m"),
                  "ok": s["report"].get("ok"), "errors": (s["report"].get("errors") or [])[:8]} for s in specs],
        "registration": {k: (v if not isinstance(v, list) else len(v)) for k, v in reg.items()},
    }
    with open(os.path.join(EXPORTS_DIR, "ks007_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=True)
    print("\n=== KS-007 BUILD SUMMARY ===")
    for g in manifest["glbs"]:
        print(f"  {g['id']}: {g['size_mib']} MiB tris={g['tris']} road_hits={g['road_hits']} ok={g['ok']}")
    bad = [s for s in specs if not s["report"].get("ok")]
    if bad:
        print("WARNING: some scenes failed mapkit verification; continuing so audit can report details")


if __name__ == "__main__":
    main()
