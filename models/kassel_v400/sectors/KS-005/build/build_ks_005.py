#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-005 -- Altmarkt / Bruederkirche / Martinskirche (Kassel Mitte, Tier 1 Hero)
Cycle 1 Builder: 5 sub-block GLBs (<= 3.45 MiB each):
  1. ks005_martinskirche.glb            -- bespoke twin-towered Gothic Martinskirche with green copper
                                           octagonal spires, lanterns, buttressed nave, choir apse, sacristy
                                           + Martinsplatz cobble paving, curbs, furniture, native trees + 15 LoD2 blocks.
  2. ks005_kolping_west.glb             -- bespoke Regionalhaus Adolph Kolping (3-piece modern office block,
                                           ribbon windows, penthouse + rooftop sign) + 24 west Altstadt blocks.
  3. ks005_bruederkirche_north.glb      -- bespoke Bruederkirche (Gothic hall church + south aisle annex,
                                           steep slate roof, ridge turret with copper lantern) + Kapitelsaal
                                           + 30 north blocks (hotel, retail).
  4. ks005_altmarkt_markthalle.glb      -- bespoke Markthalle (reconstructed Weserrenaissance Marstall hall),
                                           Haus am Altmarkt (xaBk/xaBn) with Renaissance portal, Soez-2 block (xazH),
                                           Altmarkt plaza paving + fountain + hedges, Markthalle forecourt,
                                           tram rails + catenary masts/wires, NVV stop (2 glass shelters + 3 pylons)
                                           + 21 center blocks.
  5. ks005_rp_hansa_east.glb            -- bespoke Regierungsprasidium wing + twin slate towers (xae5/xae2),
                                           curved concrete-and-glass Hansa-Haus complex (Hansa + xadP),
                                           Fuldabruecke approach edge, furniture, native trees + 30 east blocks.

Strictly ASCII / English (zero Cyrillic). Run via drivesim-run blender.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

SECTOR_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-005"
BUILD_DIR = os.path.join(SECTOR_DIR, "build")
EXPORTS_DIR = os.path.join(SECTOR_DIR, "exports")
LANDMARKS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
MODELS_ROOT = "/home/user/Projects/drivesim/driving-simulator.blend/models"
for _p in (
    os.path.join(MODELS_ROOT, "baunatal_redzone_v300"),
    os.path.join(MODELS_ROOT, "baunatal_redzone_v300", "mapkit"),
    os.path.join(MODELS_ROOT, "baunatal_v300"),
    os.path.join(MODELS_ROOT, "kassel_v400", "tools"),
):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

from PIL import Image, ImageDraw
from mapkit import MapScene
from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
from mapkit import furniture_de
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh

SECTOR_ID = "KS-005"
BBOX = (6900.0, 7300.0, -7280.0, -6910.0)
TILES = ksh._tiles_for_bbox(6900.0, 7300.0, -7280.0, -6910.0, pad_m=120.0)
SUPERSEDES = ["kassel_markthalle_bruederkirche", "kassel_martinskirche_druselturm"]

HERO_IDS = {
    "way/100608564",                      # Martinskirche
    "Building_DEHE06180000xars",          # Bruederkirche
    "Building_DEHE06180000xarv",          # Kapitelsaal
    "Building_DEHE06180000xaEc",          # Markthalle
    "Building_DEHE06180000xae5",          # RP main wing
    "Building_DEHE06180000xae2",          # RP SW tower
    "Building_DEHE06180000xayG",          # Regionalhaus Adolph Kolping
    "way/844767661",                      # Hansa-Haus
    "Building_DEHE06180000xadP",          # Hansa complex east mass
    "Building_DEHE06180000xaBk",          # Haus am Altmarkt
    "Building_DEHE06180000xaBn",
    "Building_DEHE06180000xazH",          # Soez 2 block (bespoke)
    "Building_DEHE06180000xaqh",          # Finanzamt Kassel I west pavilion
    "Building_DEHE06180000xaqb",          # Finanzamt Kassel I curved west wing
    "Building_DEHE06180000xaB3",          # Hotel Renthof (NE corner block C)
}

SIGN_KEY_MAP = {
    "SignMartinskircheDE": "ShopSign_ks005_martinskirche",
    "SignKolpingDE": "ShopSign_ks005_kolping",
    "SignBruederkircheDE": "ShopSign_ks005_bruederkirche",
    "SignKapitelsaalDE": "ShopSign_ks005_kapitelsaal",
    "SignMarkthalleDE": "ShopSign_ks005_markthalle",
    "SignAltmarktDE": "ShopSign_ks005_altmarkt",
    "SignSoezDE": "ShopSign_ks005_soez",
    "SignRpDE": "ShopSign_ks005_rp",
    "SignHansaDE": "ShopSign_ks005_hansa",
    "SignNvvDE": "ShopSign_ks005_nvv",
    "SignHotelDE": "ShopSign_ks005_hotel",
    "SignCafeDE": "ShopSign_ks005_cafe",
    "SignFinanzamtDE": "ShopSign_ks005_finanzamt",
}


def rmat(name):
    return SIGN_KEY_MAP.get(name, name)


# ==============================================================================
# Geometry & texture helpers
# ==============================================================================

def _flip_for_normal(scene, p0, p1, p2, p3, expected_n):
    a = scene.to_local(*p0)
    b = scene.to_local(*p1)
    c = scene.to_local(*p2)
    if expected_n is None:
        return (p0, p1, p2, p3), False
    en = (expected_n[0], -expected_n[2], expected_n[1])
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
        return (p0, p3, p2, p1), True
    return (p0, p1, p2, p3), False


def add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=2.0, smooth=False, expected_n=None, uv_rect=None):
    mat = rmat(mat)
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


def add_tri_world(scene, p0, p1, p2, mat, expected_n, uv_scale=2.0, uv=None):
    mat = rmat(mat)
    a = scene.to_local(*p0)
    b = scene.to_local(*p1)
    c = scene.to_local(*p2)
    en = (expected_n[0], -expected_n[2], expected_n[1])
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    flip = (nx * en[0] + ny * en[1] + nz * en[2] < 0.0)
    if uv is not None:
        uvs = [uv[0], uv[2], uv[1]] if flip else [uv[0], uv[1], uv[2]]
    else:
        uvs = [(0.0, 0.0), (uv_scale, 0.0), (uv_scale * 0.6, uv_scale * 0.7)]
        if flip:
            uvs = [uvs[0], uvs[2], uvs[1]]
    ia = scene.mesh.add_vert(*a)
    ib = scene.mesh.add_vert(*b)
    ic = scene.mesh.add_vert(*c)
    if flip:
        scene.mesh.add_face([ia, ic, ib], mat, uvs=uvs)
    else:
        scene.mesh.add_face([ia, ib, ic], mat, uvs=uvs)


def add_box_world(scene, wx0, wx1, wy0, wy1, wz0, wz1, mat, uv_scale=2.0, skip_bottom=True):
    mat = rmat(mat)
    if wx1 < wx0:
        wx0, wx1 = wx1, wx0
    if wy1 < wy0:
        wy0, wy1 = wy1, wy0
    if wz1 < wz0:
        wz0, wz1 = wz1, wz0
    lx0, lx1 = wx0 - scene.anchor_x, wx1 - scene.anchor_x
    ly0, ly1 = -(wz0 - scene.anchor_z), -(wz1 - scene.anchor_z)
    lz0, lz1 = wy0 - scene.anchor_y, wy1 - scene.anchor_y
    scene.mesh.add_box_world((min(lx0, lx1), min(ly0, ly1), lz0), (max(lx0, lx1), max(ly0, ly1), lz1), mat,
                             uv_scale=1.0 / max(0.1, uv_scale), skip_bottom=skip_bottom)


def add_oriented_box(scene, cx, cz, yaw_deg, u0, u1, wy0, wy1, v0, v1, mat, uv_scale=2.0, skip_bottom=False):
    mat = rmat(mat)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def pt(u, v, y):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)

    c000 = pt(u0, v0, wy0); c100 = pt(u1, v0, wy0); c110 = pt(u1, v1, wy0); c010 = pt(u0, v1, wy0)
    c001 = pt(u0, v0, wy1); c101 = pt(u1, v0, wy1); c111 = pt(u1, v1, wy1); c011 = pt(u0, v1, wy1)
    add_quad_world(scene, c001, c101, c111, c011, mat, uv_scale, expected_n=(0, 1, 0))
    if not skip_bottom:
        add_quad_world(scene, c000, c010, c110, c100, mat, uv_scale, expected_n=(0, -1, 0))
    add_quad_world(scene, c000, c100, c101, c001, mat, uv_scale, expected_n=(vu, 0, vv))
    add_quad_world(scene, c110, c010, c011, c111, mat, uv_scale, expected_n=(-vu, 0, -vv))
    add_quad_world(scene, c010, c000, c001, c011, mat, uv_scale, expected_n=(-cu, 0, -su))
    add_quad_world(scene, c100, c110, c111, c101, mat, uv_scale, expected_n=(cu, 0, su))


def add_cyl_world(scene, wx, wz, y0, y1, r, mat, segs=12, uv_scale=2.0, cap_top=True, cap_bottom=False):
    mat = rmat(mat)
    cx = wx - scene.anchor_x
    cy = -(wz - scene.anchor_z)
    z0 = y0 - scene.anchor_y
    z1 = y1 - scene.anchor_y
    scene.mesh.add_cylinder_world(cx, cy, z0, z1, r, mat, segs=segs, cap_top=cap_top, cap_bottom=cap_bottom,
                                  uv_scale=1.0 / max(0.1, float(uv_scale)))


def add_cone_world(scene, wx, wz, y0, y1, r0, r1, mat, segs=12, uv_scale=2.0, cap_top=True):
    mat = rmat(mat)
    for k in range(segs):
        a0 = 2.0 * math.pi * k / segs
        a1 = 2.0 * math.pi * (k + 1) / segs
        am = 0.5 * (a0 + a1)
        p0 = (wx + r0 * math.cos(a0), y0, wz + r0 * math.sin(a0))
        p1 = (wx + r0 * math.cos(a1), y0, wz + r0 * math.sin(a1))
        p2 = (wx + r1 * math.cos(a1), y1, wz + r1 * math.sin(a1))
        p3 = (wx + r1 * math.cos(a0), y1, wz + r1 * math.sin(a0))
        add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=uv_scale,
                       expected_n=(math.cos(am), 0.1 * (r0 - r1), math.sin(am)), smooth=True)
    if cap_top and r1 > 0.05:
        c_local = scene.to_local(wx, y1, wz)
        for k in range(segs):
            a0 = 2.0 * math.pi * k / segs
            a1 = 2.0 * math.pi * (k + 1) / segs
            v0 = scene.to_local(wx + r1 * math.cos(a0), y1, wz + r1 * math.sin(a0))
            v1 = scene.to_local(wx + r1 * math.cos(a1), y1, wz + r1 * math.sin(a1))
            i0 = scene.mesh.add_vert(*c_local)
            i1 = scene.mesh.add_vert(*v1)
            i2 = scene.mesh.add_vert(*v0)
            scene.mesh.add_face([i0, i1, i2], mat, uvs=[(0.5, 0.5), (1.0, 0.5), (0.5, 1.0)])


def poly_signed_area(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        a += x0 * z1 - x1 * z0
    return 0.5 * a


def ensure_ccw(pts):
    pts = [(float(p[0]), float(p[1])) for p in pts]
    if poly_signed_area(pts) < 0.0:
        return list(reversed(pts))
    return pts


def clean_poly(poly):
    pts = [(float(p[0]), float(p[1])) for p in poly]
    if len(pts) > 3 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 0.25:
        pts = pts[:-1]
    ded = []
    for p in pts:
        if not ded or math.hypot(p[0] - ded[-1][0], p[1] - ded[-1][1]) > 0.08:
            ded.append(p)
    if len(ded) > 2 and math.hypot(ded[0][0] - ded[-1][0], ded[0][1] - ded[-1][1]) < 0.08:
        ded = ded[:-1]
    return ensure_ccw(ded)


def extrude_poly_walls(scene, poly_xz, y_bot, y_top, mat, uv_scale=3.0, smooth=False):
    poly = ensure_ccw(poly_xz)
    n = len(poly)
    for i in range(n):
        p0 = poly[i]
        p1 = poly[(i + 1) % n]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 0.05:
            continue
        nx, nz = dz / L, -dx / L
        add_quad_world(scene,
                       (p0[0], y_bot, p0[1]), (p1[0], y_bot, p1[1]),
                       (p1[0], y_top, p1[1]), (p0[0], y_top, p0[1]),
                       mat, uv_scale=uv_scale, smooth=smooth, expected_n=(nx, 0.0, nz))


def triangulate_ccw(poly_xz):
    pts = ensure_ccw(poly_xz)
    n0 = len(pts)
    if n0 < 3:
        return []
    if n0 == 3:
        return [(0, 1, 2)]
    idx = list(range(n0))
    tris = []
    guard = 0

    def cross2(o, u, v):
        return (u[0] - o[0]) * (v[1] - o[1]) - (u[1] - o[1]) * (v[0] - o[0])

    while len(idx) > 3 and guard < n0 * n0 + 20:
        guard += 1
        m = len(idx)
        ear_found = False
        for i in range(m):
            ia, ib, ic = idx[(i - 1) % m], idx[i], idx[(i + 1) % m]
            a, b, c = pts[ia], pts[ib], pts[ic]
            if cross2(a, b, c) <= 1e-7:
                continue
            contains = False
            for j in idx:
                if j in (ia, ib, ic):
                    continue
                p = pts[j]
                if cross2(a, b, p) >= -1e-9 and cross2(b, c, p) >= -1e-9 and cross2(c, a, p) >= -1e-9:
                    contains = True
                    break
            if not contains:
                tris.append((ia, ib, ic))
                idx.pop(i)
                ear_found = True
                break
        if not ear_found:
            break
    if len(idx) == 3:
        tris.append((idx[0], idx[1], idx[2]))
    elif len(idx) > 3:
        for i in range(1, len(idx) - 1):
            tris.append((idx[0], idx[i], idx[i + 1]))
    return tris


def cap_poly_roof(scene, poly_xz, y, mat, uv_scale=4.0):
    poly = ensure_ccw(poly_xz)
    mat = rmat(mat)
    for ia, ib, ic in triangulate_ccw(poly):
        pa, pb, pc = poly[ia], poly[ib], poly[ic]
        a_l = scene.to_local(pa[0], y, pa[1])
        b_l = scene.to_local(pb[0], y, pb[1])
        c_l = scene.to_local(pc[0], y, pc[1])
        e1 = (b_l[0] - a_l[0], b_l[1] - a_l[1], b_l[2] - a_l[2])
        e2 = (c_l[0] - a_l[0], c_l[1] - a_l[1], c_l[2] - a_l[2])
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        if ny >= 0:
            idxs = [scene.mesh.add_vert(*a_l), scene.mesh.add_vert(*b_l), scene.mesh.add_vert(*c_l)]
        else:
            idxs = [scene.mesh.add_vert(*a_l), scene.mesh.add_vert(*c_l), scene.mesh.add_vert(*b_l)]
        uv = [(p[0] / max(0.1, uv_scale), p[1] / max(0.1, uv_scale)) for p in (pa, pb, pc)]
        if ny < 0:
            uv = [uv[0], uv[2], uv[1]]
        scene.mesh.add_face(idxs, mat, uvs=uv)


def offset_ring(poly, d):
    out = []
    n = len(poly)
    for i in range(n):
        p_prev = poly[(i - 1) % n]
        p_cur = poly[i]
        p_next = poly[(i + 1) % n]
        e1x, e1z = p_cur[0] - p_prev[0], p_cur[1] - p_prev[1]
        e2x, e2z = p_next[0] - p_cur[0], p_next[1] - p_cur[1]
        l1 = math.hypot(e1x, e1z) or 1.0
        l2 = math.hypot(e2x, e2z) or 1.0
        n1x, n1z = e1z / l1, -e1x / l1
        n2x, n2z = e2z / l2, -e2x / l2
        nx, nz = n1x + n2x, n1z + n2z
        nl = math.hypot(nx, nz) or 1.0
        nx, nz = nx / nl, nz / nl
        dot = max(0.35, nx * n1x + nz * n1z)
        out.append((p_cur[0] + nx * d / dot, p_cur[1] + nz * d / dot))
    return out


def point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        if (z0 > z) != (z1 > z) and x < (x1 - x0) * (z - z0) / (z1 - z0) + x0:
            inside = not inside
    return inside


def make_sign_tex(scene, name, text, bg_rgb, fg_rgb, sub_text=None, sub_rgb=None, w=512, h=128):
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"ks005_{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    im = Image.new("RGB", (w, h), bg_rgb)
    dr = ImageDraw.Draw(im)
    dr.rectangle([3, 3, w - 4, h - 4], outline=fg_rgb, width=3)
    fsize = 62 if len(text) <= 9 else (46 if len(text) <= 15 else (52 if (len(text) <= 23 and w >= 900) else 36))
    if sub_text:
        _draw_centered(dr, (12, 4, w - 12, int(h * 0.72)), text, _load_font(fsize), fg_rgb)
        _draw_centered(dr, (12, int(h * 0.68), w - 12, h - 6), sub_text, _load_font(24), sub_rgb or fg_rgb)
    else:
        _draw_centered(dr, (12, 6, w - 12, h - 8), text, _load_font(fsize), fg_rgb)
    _save_baseline_jpeg(im, path, quality=88)
    return full


def register_custom_materials(scene):
    mb = scene.mat_bank
    mb.register_solid_mat("TravertineCreamDE", (0.85, 0.80, 0.69), roughness=0.80, metallic=0.0, spec=0.22)
    mb.register_solid_mat("SandstoneWarmDE", (0.71, 0.61, 0.46), roughness=0.86, metallic=0.0, spec=0.18)
    mb.register_solid_mat("SandstoneLightDE", (0.79, 0.71, 0.57), roughness=0.84, metallic=0.0, spec=0.19)
    mb.register_solid_mat("SandstoneDarkDE", (0.46, 0.39, 0.30), roughness=0.88, metallic=0.0, spec=0.16)
    mb.register_solid_mat("StoneCorniceLightDE", (0.83, 0.79, 0.70), roughness=0.82, metallic=0.0, spec=0.20)
    mb.register_solid_mat("SlateDarkDE", (0.17, 0.19, 0.22), roughness=0.78, metallic=0.05, spec=0.24)
    mb.register_solid_mat("CopperGreenDE", (0.16, 0.42, 0.33), roughness=0.62, metallic=0.28, spec=0.30)
    mb.register_solid_mat("GoldInciseDE", (0.82, 0.66, 0.22), roughness=0.42, metallic=0.70, spec=0.36)
    mb.register_solid_mat("RoofDarkMembraneDE", (0.13, 0.14, 0.16), roughness=0.82, metallic=0.04, spec=0.20)
    mb.register_solid_mat("GalvSteelDE", (0.62, 0.65, 0.68), roughness=0.40, metallic=0.72, spec=0.36)
    mb.register_solid_mat("DarkBronzeDE", (0.20, 0.17, 0.13), roughness=0.48, metallic=0.55, spec=0.36)
    mb.register_solid_mat("CatenaryWireDE", (0.14, 0.15, 0.16), roughness=0.52, metallic=0.58, spec=0.32)
    mb.register_solid_mat("KvgRedDE", (0.72, 0.10, 0.10), roughness=0.55, metallic=0.10, spec=0.28)
    mb.register_solid_mat("TactileYellowDE", (0.86, 0.66, 0.05), roughness=0.76, metallic=0.0, spec=0.20)
    mb.register_solid_mat("BenchWoodDE", (0.36, 0.22, 0.11), roughness=0.72, metallic=0.0, spec=0.22)
    mb.register_solid_mat("BollardSteelDE", (0.18, 0.20, 0.23), roughness=0.40, metallic=0.62, spec=0.36)
    mb.register_solid_mat("WhitePaintDE", (0.88, 0.88, 0.86), roughness=0.65, metallic=0.0, spec=0.24)
    mb.register_solid_mat("ConcreteGreyDE", (0.55, 0.56, 0.57), roughness=0.82, metallic=0.0, spec=0.22)
    mb.register_solid_mat("WaterBasinDE", (0.16, 0.52, 0.72), roughness=0.10, metallic=0.0, spec=0.55)
    mb.register_solid_mat("WaterZisselDE", (0.12, 0.44, 0.68), roughness=0.08, metallic=0.0, spec=0.62)
    mb.register_solid_mat("ZisselBronzeDE", (0.15, 0.25, 0.19), roughness=0.42, metallic=0.62, spec=0.40)
    mb.register_solid_mat("HansaTravertineDE", (0.88, 0.83, 0.73), roughness=0.78, metallic=0.0, spec=0.22)
    mb.register_solid_mat("HansaTravertineWarmDE", (0.82, 0.76, 0.64), roughness=0.80, metallic=0.0, spec=0.20)
    mb.register_solid_mat("FS_DRIVABLE_TramCobbleBed", (0.35, 0.35, 0.37), roughness=0.84, metallic=0.0, spec=0.20)
    mb.register_solid_mat("FS_DRIVABLE_TramRail", (0.54, 0.56, 0.60), roughness=0.34, metallic=0.78, spec=0.40)
    mb.register_solid_mat("UmbrellaCreamDE", (0.86, 0.80, 0.66), roughness=0.82, metallic=0.0, spec=0.18)
    mb.register_solid_mat("UmbrellaGreenDE", (0.17, 0.42, 0.25), roughness=0.82, metallic=0.0, spec=0.18)

    make_sign_tex(scene, "SignMartinskircheDE", "MARTINSKIRCHE", (58, 48, 36), (232, 220, 192), w=512, h=100)
    make_sign_tex(scene, "SignKolpingDE", "KOLPING", (32, 54, 104), (248, 246, 240), "REGIONALHAUS", (216, 224, 240), w=512, h=128)
    make_sign_tex(scene, "SignBruederkircheDE", "BRUEDERKIRCHE", (54, 48, 40), (230, 218, 190), w=512, h=96)
    make_sign_tex(scene, "SignKapitelsaalDE", "KAPITELSAAL", (62, 54, 44), (226, 214, 188), w=512, h=96)
    make_sign_tex(scene, "SignMarkthalleDE", "MARKTHALLE", (72, 30, 26), (244, 232, 204), "KASSEL", (220, 198, 160), w=512, h=128)
    make_sign_tex(scene, "SignAltmarktDE", "ALTMARKT", (40, 66, 46), (240, 232, 210), "KASSEL MITTE", (214, 208, 190), w=512, h=128)
    make_sign_tex(scene, "SignSoezDE", "SOEZ 2", (150, 36, 30), (250, 248, 240), w=512, h=110)
    make_sign_tex(scene, "SignRpDE", "REGIERUNGSPRAESIDIUM", (44, 42, 38), (240, 232, 210), "KASSEL", (216, 202, 172), w=1024, h=120)
    make_sign_tex(scene, "SignHansaDE", "HANSA-HAUS", (88, 84, 74), (248, 246, 236), "KASSEL", (224, 216, 196), w=512, h=128)
    make_sign_tex(scene, "SignNvvDE", "Altmarkt", (18, 56, 136), (250, 250, 250), "NVV KVG", (250, 214, 40), w=512, h=128)
    make_sign_tex(scene, "SignHotelDE", "HOTEL RENTHOF", (58, 44, 30), (242, 232, 206), "KASSEL MITTE", (214, 198, 166), w=512, h=128)
    make_sign_tex(scene, "SignFinanzamtDE", "FINANZAMT KASSEL I", (46, 52, 60), (244, 242, 234), "AN DER FULDABRUECKE", (214, 208, 192), w=1024, h=120)
    make_sign_tex(scene, "SignCafeDE", "CAFE AM ALTMARKT", (96, 30, 26), (248, 240, 224), w=512, h=110)


def add_shop_fascia(scene, wx, wy, wz, nx, nz, width, height, sign_mat, depth=0.18):
    sign_mat = rmat(sign_mat)
    nlen = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nlen, nz / nlen
    tx, tz = -nz, nx
    hw = width * 0.5
    p_fl_b = (wx - tx * hw + nx * depth * 0.5, wy - height * 0.5, wz - tz * hw + nz * depth * 0.5)
    p_fr_b = (wx + tx * hw + nx * depth * 0.5, wy - height * 0.5, wz + tz * hw + nz * depth * 0.5)
    p_fr_t = (wx + tx * hw + nx * depth * 0.5, wy + height * 0.5, wz + tz * hw + nz * depth * 0.5)
    p_fl_t = (wx - tx * hw + nx * depth * 0.5, wy + height * 0.5, wz - tz * hw + nz * depth * 0.5)
    add_quad_world(scene, p_fl_b, p_fr_b, p_fr_t, p_fl_t, sign_mat, expected_n=(nx, 0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    p_bl_b = (wx - tx * hw - nx * depth * 0.5, wy - height * 0.5, wz - tz * hw - nz * depth * 0.5)
    p_br_b = (wx + tx * hw - nx * depth * 0.5, wy - height * 0.5, wz + tz * hw - nz * depth * 0.5)
    p_br_t = (wx + tx * hw - nx * depth * 0.5, wy + height * 0.5, wz + tz * hw - nz * depth * 0.5)
    p_bl_t = (wx - tx * hw - nx * depth * 0.5, wy + height * 0.5, wz - tz * hw - nz * depth * 0.5)
    add_quad_world(scene, p_br_b, p_bl_b, p_bl_t, p_br_t, "DarkMetalFrameDE", expected_n=(-nx, 0, -nz))
    add_quad_world(scene, p_fl_t, p_fr_t, p_br_t, p_bl_t, "DarkMetalFrameDE", expected_n=(0, 1, 0))
    add_quad_world(scene, p_fl_b, p_fr_b, p_br_b, p_bl_b, "DarkMetalFrameDE", expected_n=(0, -1, 0))
    add_quad_world(scene, p_fl_b, p_fl_t, p_bl_t, p_bl_b, "DarkMetalFrameDE", expected_n=(-tx, 0, -tz))
    add_quad_world(scene, p_fr_b, p_fr_t, p_br_t, p_br_b, "DarkMetalFrameDE", expected_n=(tx, 0, tz))


def safe_spot(scene, wx, wz, pad=0.65, max_r=18.0):
    fsb = scene.fsb
    if not fsb.has_asphalt_pad(wx, wz, pad=pad) and not scene.is_asphalt(wx, wz):
        return wx, wz
    for r in (0.8, 1.5, 2.4, 3.5, 4.8, 6.2, 7.8, 9.5, 11.5, 14.0, max_r):
        for k in range(16):
            a = 2 * math.pi * k / 16.0
            tx = wx + r * math.cos(a)
            tz = wz + r * math.sin(a)
            if not fsb.has_asphalt_pad(tx, tz, pad=pad) and not scene.is_asphalt(tx, tz):
                return tx, tz
    return wx, wz


def sanitize_collisions(scene):
    """Ensure no collision box samples GM_ASPHALT under mapkit's 3x3 (-0.42..0.42) check."""
    cleaned = []
    for box in scene.collision_boxes:
        cx, cz, L, W, yaw = box["cx"], box["cz"], box["length"], box["width"], box["yawDeg"]
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        ok = False
        # small props (bollards/pylons < 0.5 m): keep intact if their own centre & corners are off asphalt
        if min(L, W) < 0.5:
            hit_s = False
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    if scene.is_asphalt(cx + su * L * ca - sv * W * sa, cz + su * L * sa + sv * W * ca):
                        hit_s = True
            if not hit_s:
                cleaned.append(dict(box))
                ok = True
            else:
                print(f"  [warn] dropping small collision box on asphalt: {box.get('id')}")
            continue
        for sc_f in (1.0, 0.95, 0.90, 0.84, 0.78, 0.72, 0.66, 0.58, 0.50):
            Ls, Ws = L * sc_f, W * sc_f
            if Ls < 0.30 or Ws < 0.30:
                break
            hit = False
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    wx = cx + su * Ls * ca - sv * Ws * sa
                    wz = cz + su * Ls * sa + sv * Ws * ca
                    if scene.is_asphalt(wx, wz):
                        hit = True
                        break
                if hit:
                    break
            if not hit:
                nb = dict(box)
                nb["length"] = round(Ls, 2)
                nb["width"] = round(Ws, 2)
                rx = 0.5 * Ls * abs(ca) + 0.5 * Ws * abs(sa)
                rz = 0.5 * Ls * abs(sa) + 0.5 * Ws * abs(ca)
                nb["aabb"] = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]
                cleaned.append(nb)
                ok = True
                break
        if not ok:
            print(f"  [warn] dropping collision box on asphalt: {box.get('id')}")
    scene.collision_boxes = cleaned


# ==============================================================================
# Extra architecture helpers
# ==============================================================================

def orect_corners(cx, cz, L, W, yaw_deg):
    """CCW rectangle corners in world XZ: local u along (cos,sin), v along (-sin,cos)."""
    r = math.radians(yaw_deg)
    ca, sa = math.cos(r), math.sin(r)
    ux, uz = ca, sa
    vx, vz = -sa, ca
    p0 = (cx - ux * L * 0.5 - vx * W * 0.5, cz - uz * L * 0.5 - vz * W * 0.5)
    p1 = (p0[0] + ux * L, p0[1] + uz * L)
    p2 = (p1[0] + vx * W, p1[1] + vz * W)
    p3 = (p2[0] - ux * L, p2[1] - uz * L)
    return [p0, p1, p2, p3]


def add_gable_roof(scene, cx, cz, L, W, yaw_deg, y_eave, y_ridge, roof_mat, gable_mat=None, overhang=0.4, uv_scale=3.2):
    r = math.radians(yaw_deg)
    ca, sa = math.cos(r), math.sin(r)
    ux, uz = ca, sa
    vx, vz = -sa, ca

    def P(su, sv, y):
        return (cx + ux * su + vx * sv, y, cz + uz * su + vz * sv)

    hL = L * 0.5 + overhang
    hW = W * 0.5 + overhang
    A = P(hL, -hW, y_eave)
    B = P(-hL, -hW, y_eave)
    C = P(-hL, hW, y_eave)
    D = P(hL, hW, y_eave)
    R1 = P(hL, 0.0, y_ridge)
    R2 = P(-hL, 0.0, y_ridge)
    add_quad_world(scene, B, A, R1, R2, roof_mat, uv_scale, expected_n=(-vx, 0.85, -vz))
    add_quad_world(scene, D, C, R2, R1, roof_mat, uv_scale, expected_n=(vx, 0.85, vz))
    gm = gable_mat or roof_mat
    add_tri_world(scene, A, D, R1, gm, (ux, 0.0, uz), uv_scale=uv_scale)
    add_tri_world(scene, C, B, R2, gm, (-ux, 0.0, -uz), uv_scale=uv_scale)


def add_oriented_prism(scene, cx, cz, L, W, yaw_deg, y0, y1, mat, uv_scale=3.0, cap=True, cap_mat=None):
    c = orect_corners(cx, cz, L, W, yaw_deg)
    extrude_poly_walls(scene, c, y0, y1, mat, uv_scale=uv_scale)
    if cap:
        add_quad_world(scene, (c[0][0], y1, c[0][1]), (c[1][0], y1, c[1][1]),
                       (c[2][0], y1, c[2][1]), (c[3][0], y1, c[3][1]),
                       cap_mat or mat, uv_scale=uv_scale, expected_n=(0, 1, 0))


def add_window_wall_bays(scene, wx0, wz0, wx1, wz1, y_floor, wall_h, bays, wall_mat, frame_mat="WhiteFrameDE",
                         recess=0.16, win_h_frac=0.62, win_w_frac=0.44, uv_pane=(0.08, 0.50, 0.42, 0.98)):
    """Crisp 3D recessed windows + stone sill/lintel along a CCW polygon edge (outward normal auto)."""
    dx, dz = wx1 - wx0, wz1 - wz0
    L = math.hypot(dx, dz)
    if L < 1.6 or bays < 1:
        return
    ux, uz = dx / L, dz / L
    nx, nz = uz, -ux
    for b in range(bays):
        t = (b + 0.5) / bays
        cxp = wx0 + ux * L * t
        czp = wz0 + uz * L * t
        bw = min(2.2, (L / bays) * win_w_frac)
        bh = wall_h * win_h_frac
        yb = y_floor + wall_h * (0.5 - win_h_frac * 0.5)
        yt = yb + bh
        tx, tz = ux * bw * 0.5, uz * bw * 0.5
        for y_f0, y_f1, mat_f in ((yb - 0.16, yb, "StoneCorniceLightDE"), (yt, yt + 0.20, "StoneCorniceLightDE")):
            add_quad_world(scene,
                           (cxp - tx + nx * 0.08, y_f0, czp - tz + nz * 0.08),
                           (cxp + tx + nx * 0.08, y_f0, czp + tz + nz * 0.08),
                           (cxp + tx + nx * 0.08, y_f1, czp + tz + nz * 0.08),
                           (cxp - tx + nx * 0.08, y_f1, czp - tz + nz * 0.08),
                           mat_f, uv_scale=1.5, expected_n=(nx, 0, nz))
        add_quad_world(scene,
                       (cxp - tx * 0.88 - nx * recess, yb, czp - tz * 0.88 - nz * recess),
                       (cxp + tx * 0.88 - nx * recess, yb, czp + tz * 0.88 - nz * recess),
                       (cxp + tx * 0.88 - nx * recess, yt, czp + tz * 0.88 - nz * recess),
                       (cxp - tx * 0.88 - nx * recess, yt, czp - tz * 0.88 - nz * recess),
                       "THA7WindowAtlasDE", uv_scale=2.4, expected_n=(nx, 0, nz), uv_rect=uv_pane)
        for sgn in (-1.0, 1.0):
            if sgn < 0:
                px_s, pz_s = cxp - tx * 0.88, czp - tz * 0.88
                ex, ez = cxp - tx * 1.02, czp - tz * 1.02
            else:
                px_s, pz_s = cxp + tx * 0.88, czp + tz * 0.88
                ex, ez = cxp + tx * 1.02, czp + tz * 1.02
            add_quad_world(scene,
                           (px_s, yb, pz_s), (ex, yb, ez), (ex, yt, ez), (px_s, yt, pz_s),
                           wall_mat, uv_scale=1.5, expected_n=(nx * (-sgn) * -1.0, 0, nz * (-sgn) * -1.0))
        # mullion cross
        add_quad_world(scene,
                       (cxp - nx * (recess + 0.03), yb, czp - nz * (recess + 0.03)),
                       (cxp - nx * (recess + 0.03), yt, czp - nz * (recess + 0.03)),
                       (cxp + 0.05 * ux - nx * (recess + 0.03), yt, czp + 0.05 * uz - nz * (recess + 0.03)),
                       (cxp + 0.05 * ux - nx * (recess + 0.03), yb, czp + 0.05 * uz - nz * (recess + 0.03)),
                       frame_mat, uv_scale=1.2, expected_n=(nx, 0, nz))


def add_oriented_window_rows(scene, cx, cz, L, W, yaw_deg, rows, wall_mat, bay_target=4.8, min_edge=3.6,
                             max_bays=12, skip_sides=(), **kw):
    """rows: list of (y_floor, row_h). skip_sides: indices 0..3 of rect edges (0:-v long, 1:+u short, 2:+v long, 3:-u short)."""
    c = orect_corners(cx, cz, L, W, yaw_deg)
    for i in range(4):
        if i in skip_sides:
            continue
        p0 = c[i]
        p1 = c[(i + 1) % 4]
        Lf = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if Lf < min_edge:
            continue
        bays = max(1, min(max_bays, int(round(Lf / bay_target))))
        for (y0, rh) in rows:
            add_window_wall_bays(scene, p0[0], p0[1], p1[0], p1[1], y0, rh, bays, wall_mat, **kw)


def add_poly_window_rows(scene, poly, rows, wall_mat, bay_target=5.0, min_edge=4.0, max_bays=10, **kw):
    poly = ensure_ccw(poly)
    n = len(poly)
    for i in range(n):
        p0 = poly[i]
        p1 = poly[(i + 1) % n]
        Lf = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if Lf < min_edge:
            continue
        bays = max(1, min(max_bays, int(round(Lf / bay_target))))
        for (y0, rh) in rows:
            add_window_wall_bays(scene, p0[0], p0[1], p1[0], p1[1], y0, rh, bays, wall_mat, **kw)


def add_ribbon_glass_edges(scene, poly, bands, offset=0.10, uv_pane=(0.10, 0.52, 0.90, 0.96), min_edge=2.6, mullion_mat="DarkMetalFrameDE"):
    """Horizontal ribbon glazing bands on every CCW polygon edge: bands = [(yb0, yb1), ...]."""
    poly = ensure_ccw(poly)
    n = len(poly)
    for i in range(n):
        p0 = poly[i]
        p1 = poly[(i + 1) % n]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < min_edge:
            continue
        nx, nz = dz / L, -dx / L
        ox, oz = p0[0] + nx * offset, p0[1] + nz * offset
        qx, qz = p1[0] + nx * offset, p1[1] + nz * offset
        for (y0, y1) in bands:
            add_quad_world(scene, (ox, y0, oz), (qx, y0, qz), (qx, y1, qz), (ox, y1, oz),
                           "THA7WindowAtlasDE", expected_n=(nx, 0, nz), uv_rect=uv_pane)
            # thin top/bottom spandrel trim
            for yy in (y0 - 0.10, y1):
                add_quad_world(scene, (ox + nx * 0.04, yy, oz + nz * 0.04), (qx + nx * 0.04, yy, qz + nz * 0.04),
                               (qx + nx * 0.04, yy + 0.10, qz + nz * 0.04), (ox + nx * 0.04, yy + 0.10, oz + nz * 0.04),
                               mullion_mat, uv_scale=1.4, expected_n=(nx, 0, nz))


def add_gothic_window(scene, wx, y0, wz, nx, nz, width, height, frame_mat="StoneCorniceLightDE", recess=0.16,
                      uv_pane=(0.08, 0.52, 0.42, 0.98)):
    """Pointed-arch Gothic lancet window with stone jambs, sill & gabled stone hood on facade plane (wx,wz) normal (nx,nz)."""
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx
    hw = width * 0.5
    xb, zb = wx - nx * recess, wz - nz * recess
    y1 = y0 + height * 0.66
    y_apex = y0 + height

    def G(su, sv, y):
        return (xb + tx * su + nx * sv, y, zb + tz * su + nz * sv)

    add_quad_world(scene, G(-hw, 0, y0), G(hw, 0, y0), G(hw, 0, y1), G(-hw, 0, y1),
                   "THA7WindowAtlasDE", expected_n=(nx, 0, nz), uv_rect=uv_pane)
    add_tri_world(scene, G(-hw, 0, y1), G(hw, 0, y1), G(0, 0, y_apex),
                  "THA7WindowAtlasDE", (nx, 0, nz), uv=[(0.08, 0.72), (0.42, 0.72), (0.25, 0.98)])
    # stone jambs proud of facade
    for sgn in (-1.0, 1.0):
        px = wx + tx * (hw * sgn + 0.22 * sgn) + nx * 0.03
        pz = wz + tz * (hw * sgn + 0.22 * sgn) + nz * 0.03
        add_quad_world(scene,
                       (px - tx * 0.22, y0 - 0.18, pz - tz * 0.22), (px + tx * 0.22, y0 - 0.18, pz + tz * 0.22),
                       (px + tx * 0.22, y1 + 0.05, pz + tz * 0.22), (px - tx * 0.22, y1 + 0.05, pz - tz * 0.22),
                       frame_mat, uv_scale=1.4, expected_n=(nx, 0, nz))
    # sill
    add_quad_world(scene,
                   (wx + tx * (hw + 0.42) + nx * 0.06, y0 - 0.30, wz + tz * (hw + 0.42) + nz * 0.06),
                   (wx - tx * (hw + 0.42) + nx * 0.06, y0 - 0.30, wz - tz * (hw + 0.42) + nz * 0.06),
                   (wx - tx * (hw + 0.42) + nx * 0.06, y0 - 0.06, wz - tz * (hw + 0.42) + nz * 0.06),
                   (wx + tx * (hw + 0.42) + nx * 0.06, y0 - 0.06, wz + tz * (hw + 0.42) + nz * 0.06),
                   frame_mat, uv_scale=1.4, expected_n=(nx, 0, nz))
    # pointed hood strips
    for sgn in (-1.0, 1.0):
        ax = wx + tx * (hw + 0.30) * sgn + nx * 0.07
        az = wz + tz * (hw + 0.30) * sgn + nz * 0.07
        add_quad_world(scene,
                       (ax, y1, az),
                       (ax - tx * 0.26 * sgn, y1, az - tz * 0.26 * sgn),
                       (wx - tx * 0.26 * sgn + nx * 0.07, y_apex + 0.34, wz - tz * 0.26 * sgn + nz * 0.07),
                       (wx + nx * 0.07, y_apex + 0.30, wz + nz * 0.07),
                       frame_mat, uv_scale=1.4, expected_n=(nx, 0, nz))


def add_buttress(scene, wx, wz, nx, nz, y0, y1, width=0.85, depth=0.75, mat="SandstoneLightDE", cap=True):
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    yaw = math.degrees(math.atan2(nz, nx))
    add_oriented_box(scene, wx + nx * depth * 0.40, wz + nz * depth * 0.40, yaw,
                     -depth * 0.52, depth * 0.52, y0, y1 - (0.9 if cap else 0.0), -width * 0.5, width * 0.5,
                     mat, 2.2, skip_bottom=True)
    if cap:
        add_oriented_box(scene, wx + nx * depth * 0.30, wz + nz * depth * 0.30, yaw,
                         -depth * 0.34, depth * 0.34, y1 - 0.9, y1 + 0.18, -width * 0.32, width * 0.32,
                         "StoneCorniceLightDE", 2.0, skip_bottom=True)


def add_clock_face(scene, wx, wy, wz, nx, nz, r=1.15):
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx
    en = (nx, 0.0, nz)
    en_l = (en[0], -en[2], en[1])
    cm = scene.to_local(wx + nx * 0.16, wy, wz + nz * 0.16)
    ic = scene.mesh.add_vert(*cm)
    for k in range(10):
        a0 = 2 * math.pi * k / 10.0
        a1 = 2 * math.pi * (k + 1) / 10.0
        p0 = (wx + tx * r * math.cos(a0) + nx * 0.16, wy + r * math.sin(a0), wz + tz * r * math.cos(a0) + nz * 0.16)
        p1 = (wx + tx * r * math.cos(a1) + nx * 0.16, wy + r * math.sin(a1), wz + tz * r * math.cos(a1) + nz * 0.16)
        a = scene.to_local(*p0)
        b = scene.to_local(*p1)
        e1 = (a[0] - cm[0], a[1] - cm[1], a[2] - cm[2])
        e2 = (b[0] - cm[0], b[1] - cm[1], b[2] - cm[2])
        nxv = e1[1] * e2[2] - e1[2] * e2[1]
        nyv = e1[2] * e2[0] - e1[0] * e2[2]
        nzv = e1[0] * e2[1] - e1[1] * e2[0]
        ia = scene.mesh.add_vert(*a)
        ib = scene.mesh.add_vert(*b)
        if nxv * en_l[0] + nyv * en_l[1] + nzv * en_l[2] >= 0:
            scene.mesh.add_face([ia, ib, ic], "DarkBronzeDE", uvs=[(0, 0), (1, 0), (0.5, 0.8)])
        else:
            scene.mesh.add_face([ia, ic, ib], "DarkBronzeDE", uvs=[(0, 0), (0.5, 0.8), (1, 0)])
    # gold hands
    add_quad_world(scene, (wx + nx * 0.20 - tz * 0.06, wy + r * 0.62, wz + nz * 0.20 + tx * 0.06),
                   (wx + nx * 0.20 + tz * 0.06, wy + r * 0.62, wz + nz * 0.20 - tx * 0.06),
                   (wx + nx * 0.20 + tz * 0.06, wy - r * 0.10, wz + nz * 0.20 - tx * 0.06),
                   (wx + nx * 0.20 - tz * 0.06, wy - r * 0.10, wz + nz * 0.20 + tx * 0.06),
                   "GoldInciseDE", uv_scale=0.5, expected_n=(nx, 0, nz))
    add_quad_world(scene, (wx + nx * 0.22 - tz * 0.05, wy - r * 0.62, wz + nz * 0.22 + tx * 0.05),
                   (wx + nx * 0.22 + tz * 0.05, wy + r * 0.45, wz + nz * 0.22 - tx * 0.05),
                   (wx + nx * 0.24 + tz * 0.05, wy + r * 0.45, wz + nz * 0.24 - tx * 0.05),
                   (wx + nx * 0.24 - tz * 0.05, wy - r * 0.62, wz + nz * 0.24 + tx * 0.05),
                   "GoldInciseDE", uv_scale=0.5, expected_n=(nx, 0, nz))


def add_fountain(scene, wx, wz, r=2.0, rim_h=0.55):
    """Zisselbrunnen Altmarkt: stepped circular ashlar basin, blue water liner, molded rim, central ashlar
    pedestal, bronze herring ('Zisselhaering') sculpture + two bronze water-spout heads, silver-bronze plaques."""
    gy = float(scene.ground_y(wx, wz))
    segs = 24
    # outer stepped ashlar plinth ring (2 broad steps)
    add_cyl_world(scene, wx, wz, gy - 0.9, gy + 0.12, r + 0.62, "StoneCorniceLightDE", segs=segs, uv_scale=2.2, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 0.12, gy + 0.24, r + 0.34, "SandstoneLightDE", segs=segs, uv_scale=2.0, cap_top=True)
    # outer basin wall (ashlar blocks) + molded top coping ring + inner lip
    add_cyl_world(scene, wx, wz, gy - 0.9, gy + rim_h - 0.10, r, "SandstoneLightDE", segs=segs, uv_scale=2.0, cap_top=False)
    add_cyl_world(scene, wx, wz, gy + rim_h - 0.10, gy + rim_h + 0.09, r + 0.10, "StoneCorniceLightDE", segs=segs, uv_scale=1.9, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + rim_h + 0.09, gy + rim_h + 0.20, r - 0.04, "SandstoneWarmDE", segs=segs, uv_scale=1.8, cap_top=False)
    # inner basin liner wall + blue water surface (recessed below rim)
    add_cyl_world(scene, wx, wz, gy + 0.05, gy + rim_h - 0.06, r - 0.26, "SandstoneWarmDE", segs=segs, cap_top=False)
    add_cyl_world(scene, wx, wz, gy + 0.02, gy + rim_h - 0.22, r - 0.24, "WaterZisselDE", segs=segs, cap_top=True, uv_scale=1.2)
    # circular ashlar ring course inlay on outer basin face (carved relief band) + bronze plaques
    add_cyl_world(scene, wx, wz, gy + 0.26, gy + 0.55, r + 0.025, "StoneCorniceLightDE", segs=segs, cap_top=False)
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0
        px_ = wx + (r + 0.04) * math.cos(ang)
        pz_ = wz + (r + 0.04) * math.sin(ang)
        add_scroll_disc(scene, px_, gy + 0.86, pz_, math.cos(ang), math.sin(ang), 0.20, thick=0.05,
                        mat="DarkBronzeDE", segs=7)
    # central octagonal ashlar pedestal + bronze upper bowl
    add_cyl_world(scene, wx, wz, gy + 0.02, gy + rim_h + 1.05, 0.46, "SandstoneLightDE", segs=8, uv_scale=1.8)
    add_cyl_world(scene, wx, wz, gy + rim_h + 1.05, gy + rim_h + 1.24, 0.62, "StoneCorniceLightDE", segs=8, cap_top=True)
    add_cone_world(scene, wx, wz, gy + rim_h + 1.24, gy + rim_h + 1.72, 0.50, 0.96, "ZisselBronzeDE", segs=12, uv_scale=1.5, cap_top=False)
    add_cyl_world(scene, wx, wz, gy + rim_h + 1.70, gy + rim_h + 1.76, 0.98, "ZisselBronzeDE", segs=12, cap_top=False)
    add_cyl_world(scene, wx, wz, gy + rim_h + 1.70, gy + rim_h + 1.75, 0.88, "WaterZisselDE", segs=12, cap_top=True)
    # bronze herring (Zisselhaering) sculpture on a stem above the upper bowl
    y_h = gy + rim_h + 1.75
    add_cyl_world(scene, wx, wz, y_h, y_h + 0.78, 0.11, "ZisselBronzeDE", segs=8)
    add_cone_world(scene, wx, wz, y_h + 0.62, y_h + 2.05, 0.32, 0.05, "ZisselBronzeDE", segs=8, uv_scale=1.4, cap_top=True)
    add_oriented_box(scene, wx, wz, 32.0, -0.62, 0.62, y_h + 1.15, y_h + 1.58, -0.20, 0.20, "ZisselBronzeDE", 1.4, skip_bottom=True)
    add_tri_world(scene, (wx + 0.55, y_h + 1.48, wz - 0.36), (wx + 0.55, y_h + 1.25, wz + 0.36),
                  (wx + 1.22, y_h + 1.98, wz), "ZisselBronzeDE", (0.2, 0.3, 0.9), uv_scale=1.2)
    add_tri_world(scene, (wx + 0.55, y_h + 1.25, wz + 0.36), (wx + 0.55, y_h + 1.48, wz - 0.36),
                  (wx + 1.16, y_h + 0.98, wz), "ZisselBronzeDE", (0.2, -0.3, -0.9), uv_scale=1.2)
    # two spouting bronze heads on the pedestal shoulders
    for sgn in (-0.62, 0.62):
        add_cyl_world(scene, wx + sgn, wz - 0.10, gy + rim_h + 1.30, gy + rim_h + 1.66, 0.16, "ZisselBronzeDE", segs=8)
        add_cone_world(scene, wx + sgn, wz - 0.34, gy + rim_h + 1.42, gy + rim_h + 1.48, 0.12, 0.05, "ZisselBronzeDE", segs=6, cap_top=False)
    # blue water jet arcs from the herring and spout heads
    for (jx, jy0, jy1, jz) in ((wx - 0.10, y_h + 0.95, y_h + 1.5, wz - 0.18), (wx - 0.55, gy + rim_h + 1.48, gy + rim_h + 1.02, wz - 0.32),
                               (wx + 0.55, gy + rim_h + 1.48, gy + rim_h + 1.02, wz - 0.32)):
        for sx in (-0.045, 0.045):
            add_quad_world(scene, (jx + sx, jy0, jz), (jx + sx * 0.6, jy1, jz - 0.18),
                           (jx + sx * 0.6, jy1, jz + 0.02), (jx + sx, jy0, jz + 0.20),
                           "WaterZisselDE", uv_scale=1.2, expected_n=(0.3, 0.2, 0.9))


def poly_area2(poly):
    n = len(poly)
    return 0.5 * sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))


def is_convex_ccw(poly):
    n = len(poly)
    if n < 3 or poly_area2(poly) <= 0.0:
        return False
    for i in range(n):
        a, b, c = poly[i], poly[(i + 1) % n], poly[(i + 2) % n]
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if cr < -1e-6:
            return False
    return True


def clip_poly_ccw(subject, clip):
    """Sutherland-Hodgman clip of subject polygon against CCW convex clip polygon."""
    out = list(subject)
    n = len(clip)
    for i in range(n):
        a = clip[i]
        b = clip[(i + 1) % n]
        ex, ez = b[0] - a[0], b[1] - a[1]
        inp = out
        out = []
        if not inp:
            break

        def inside(p):
            return ex * (p[1] - a[1]) - ez * (p[0] - a[0]) >= -1e-9

        def inter(p, q):
            dx, dz = q[0] - p[0], q[1] - p[1]
            den = ex * dz - ez * dx
            if abs(den) < 1e-12:
                return q
            t = (ex * (a[1] - p[1]) - ez * (a[0] - p[0])) / den
            return (p[0] + dx * t, p[1] + dz * t)

        prev = inp[-1]
        prev_in = inside(prev)
        for cur in inp:
            cur_in = inside(cur)
            if cur_in:
                if not prev_in:
                    out.append(inter(prev, cur))
                out.append(cur)
            elif prev_in:
                out.append(inter(prev, cur))
            prev, prev_in = cur, cur_in
    return out


def add_poly_paving(scene, poly, mats=("cobble_blue_de", "granite_de", "block_warm_de"), cell=2.8, lift=0.030, seed=1, min_edge_frac=0.22):
    """Edge-conforming paving over a polygon: convex polygons get exact clipped cells, others fall back to dense cells."""
    poly = ensure_ccw(poly)
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    nx = max(1, int(math.ceil((x1 - x0) / cell)))
    nz = max(1, int(math.ceil((z1 - z0) / cell)))
    dx = (x1 - x0) / nx
    dz = (z1 - z0) / nz
    fsb = scene.fsb
    convex = is_convex_ccw(poly)
    for ix in range(nx):
        for iz in range(nz):
            xa = x0 + ix * dx
            xb = xa + dx
            za = z0 + iz * dz
            zb = za + dz
            ctr = (0.5 * (xa + xb), 0.5 * (za + zb))
            corners = [(xa, za), (xb, za), (xb, zb), (xa, zb)]
            if not (point_in_poly(ctr[0], ctr[1], poly) or any(point_in_poly(px, pz, poly) for (px, pz) in corners)):
                continue
            if scene.is_asphalt(ctr[0], ctr[1]):
                continue
            if convex:
                tail = clip_poly_ccw(corners, poly)
            else:
                if all(point_in_poly(px, pz, poly) for (px, pz) in corners):
                    tail = corners
                else:
                    tail = []
            if len(tail) < 3 or abs(poly_area2(tail)) < dx * dz * min_edge_frac:
                continue
            ccx = sum(p[0] for p in tail) / len(tail)
            ccz = sum(p[1] for p in tail) / len(tail)
            bad = scene.is_asphalt(ccx, ccz)
            if not bad:
                for (px, pz) in tail:
                    if scene.is_asphalt(px, pz):
                        bad = True
                        break
            if bad:
                continue
            m = mats[(ix + iz * 2 + seed) % len(mats)]
            cy_c = float(fsb.hgt_at(ccx, ccz)) + lift
            if len(tail) == 4:
                q = [(px, float(fsb.hgt_at(px, pz)) + lift, pz) for (px, pz) in tail]
                add_quad_world(scene, q[0], q[1], q[2], q[3], m, uv_scale=3.0, expected_n=(0, 1, 0))
            else:
                for k in range(len(tail)):
                    pa = tail[k]
                    pb = tail[(k + 1) % len(tail)]
                    ya = float(fsb.hgt_at(pa[0], pa[1])) + lift
                    yb = float(fsb.hgt_at(pb[0], pb[1])) + lift
                    add_tri_world(scene, (ccx, cy_c, ccz), (pa[0], ya, pa[1]), (pb[0], yb, pb[1]), m, (0, 1, 0),
                                  uv=[(ccx / 3.0, ccz / 3.0), (pa[0] / 3.0, pa[1] / 3.0), (pb[0] / 3.0, pb[1] / 3.0)])


def add_rect_paving_safe(scene, ox, oz, ux, uz, t0, t1, o0, o1, cell=1.5, lift=0.030,
                         mats=("cobble_blue_de", "granite_de", "block_warm_de"), seed=1, skip_rect=None, depth=2):
    """Paving over a frame rectangle (origin + unit axis (ux,uz); t along axis, o along normal (-uz,ux)).
    Auto-clips against GM_ASPHALT and optional skip_rect=(cx,cz,L,W,yaw_deg) via recursive subdivision."""
    nl = math.hypot(ux, uz) or 1.0
    ux, uz = ux / nl, uz / nl
    nx_ = -uz
    nz_ = ux
    fsb = scene.fsb
    nt = max(1, int(math.ceil(abs(t1 - t0) / cell)))
    no = max(1, int(math.ceil(abs(o1 - o0) / cell)))
    dt = (t1 - t0) / nt
    do = (o1 - o0) / no
    if skip_rect is not None:
        scx, scz, sL, sW, syaw = skip_rect
        sr = math.radians(syaw)
        sca, ssa = math.cos(sr), math.sin(sr)

        def in_skip(x, z):
            rx, rz = x - scx, z - scz
            su = rx * sca + rz * ssa
            sv = -rx * ssa + rz * sca
            return abs(su) <= sL * 0.5 + 0.35 and abs(sv) <= sW * 0.5 + 0.35
    else:
        def in_skip(x, z):
            return False

    def W(t, o):
        return (ox + ux * t + nx_ * o, oz + uz * t + nz_ * o)

    stats = [0]

    def emit(t0_, t1_, o0_, o1_, dep, m):
        wpts = [W(t0_, o0_), W(t1_, o0_), W(t1_, o1_), W(t0_, o1_)]
        cxw, czw = W(0.5 * (t0_ + t1_), 0.5 * (o0_ + o1_))
        if scene.is_asphalt(cxw, czw) or in_skip(cxw, czw):
            return
        ok = all((not scene.is_asphalt(x, z)) and (not in_skip(x, z)) for (x, z) in wpts)
        if not ok:
            if dep > 0:
                tm = 0.5 * (t0_ + t1_)
                om = 0.5 * (o0_ + o1_)
                emit(t0_, tm, o0_, om, dep - 1, m)
                emit(tm, t1_, o0_, om, dep - 1, m)
                emit(t0_, tm, om, o1_, dep - 1, m)
                emit(tm, t1_, om, o1_, dep - 1, m)
            return
        q = [(x, float(fsb.hgt_at(x, z)) + lift, z) for (x, z) in wpts]
        add_quad_world(scene, q[0], q[1], q[2], q[3], m, uv_scale=3.0, expected_n=(0, 1, 0))
        stats[0] += 1

    for it in range(nt):
        for io in range(no):
            ta, tb = t0 + it * dt, t0 + (it + 1) * dt
            oa, ob = o0 + io * do, o0 + (io + 1) * do
            m = mats[(it + io * 2 + seed) % len(mats)]
            emit(ta, tb, oa, ob, depth, m)
    return stats[0]


def add_round_arch_window(scene, wx, y0, wz, nx, nz, width, height, frame_mat="SandstoneLightDE",
                          glass_uv=(0.08, 0.50, 0.42, 0.98), recess=0.12, arch_segs=6,
                          mullion=True, glass_mat="THA7WindowAtlasDE", ring_w=0.24):
    """True semicircular-headed Renaissance window: fan-arch glass, stone voussoir ring, jambs, sill, cross mullion."""
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx
    r = width * 0.5
    y_spring = y0 + height - r
    if y_spring < y0 + 0.3:
        y_spring = y0 + max(0.3, height * 0.55)
        r = min(r, y0 + height - y_spring)
    bx, bz = wx - nx * recess, wz - nz * recess
    nxo = (nx, 0.0, nz)

    def G(su, sv, y):
        return (bx + tx * su + nx * sv, y, bz + tz * su + nz * sv)

    def P(su, sv, y):
        return (wx + tx * su + nx * sv, y, wz + tz * su + nz * sv)

    add_quad_world(scene, G(-r, 0, y0), G(r, 0, y0), G(r, 0, y_spring), G(-r, 0, y_spring),
                   glass_mat, expected_n=nxo, uv_rect=glass_uv)
    apex_uv = (0.25, (glass_uv[3] - glass_uv[1]) + glass_uv[1] + 0.0)
    for k in range(arch_segs):
        a0 = math.pi * k / arch_segs
        a1 = math.pi * (k + 1) / arch_segs
        s0, dy0 = r * math.cos(a0), r * math.sin(a0)
        s1, dy1 = r * math.cos(a1), r * math.sin(a1)
        add_tri_world(scene, G(0, 0, y_spring), G(s0, 0, y_spring + dy0), G(s1, 0, y_spring + dy1), glass_mat, nxo,
                      uv=[(0.25, glass_uv[1] + 0.20 * (glass_uv[3] - glass_uv[1])),
                          ((0.5 + 0.5 * math.cos(a0)) * (glass_uv[2] - glass_uv[0]) + glass_uv[0], glass_uv[3]),
                          ((0.5 + 0.5 * math.cos(a1)) * (glass_uv[2] - glass_uv[0]) + glass_uv[0], glass_uv[3])])
    # voussoir ring band (proud 0.05 from wall plane)
    ro = r + ring_w
    for k in range(arch_segs):
        a0 = math.pi * k / arch_segs
        a1 = math.pi * (k + 1) / arch_segs
        pi0 = (r * math.cos(a0), 0.05, y_spring + r * math.sin(a0))
        pi1 = (r * math.cos(a1), 0.05, y_spring + r * math.sin(a1))
        po0 = (ro * math.cos(a0), 0.05, y_spring + ro * math.sin(a0))
        po1 = (ro * math.cos(a1), 0.05, y_spring + ro * math.sin(a1))
        add_quad_world(scene, P(pi0[0], pi0[1], pi0[2]), P(pi1[0], pi1[1], pi1[2]),
                       P(po1[0], po1[1], po1[2]), P(po0[0], po0[1], po0[2]), frame_mat, uv_scale=1.5, expected_n=nxo)
        # inner soffit reveal strip
        add_quad_world(scene, G(pi0[0], 0, pi0[2]), G(pi1[0], 0, pi1[2]), P(pi1[0], pi1[1], pi1[2]), P(pi0[0], pi0[1], pi0[2]),
                       frame_mat, uv_scale=1.5, expected_n=(nx * 0.3, -1.0, nz * 0.3))
    # jambs
    for sgn in (-1.0, 1.0):
        s_in, s_out = sgn * r, sgn * ro
        add_quad_world(scene, P(s_in, 0.05, y_spring), P(s_out, 0.05, y_spring),
                       P(s_out, 0.05, y0 - 0.18), P(s_in, 0.05, y0 - 0.18), frame_mat, uv_scale=1.5, expected_n=nxo)
        add_quad_world(scene, G(s_in, 0, y0 - 0.10), G(s_in, 0, y_spring), P(s_in, 0.05, y_spring), P(s_in, 0.05, y0 - 0.10),
                       frame_mat, uv_scale=1.5, expected_n=(-sgn * tx, 0.0, -sgn * tz))
    # sill / impost blocks
    add_quad_world(scene, P(-(ro + 0.16), 0.09, y0 - 0.07), P(ro + 0.16, 0.09, y0 - 0.07),
                   P(ro + 0.16, 0.09, y0 + 0.10), P(-(ro + 0.16), 0.09, y0 + 0.10), frame_mat, uv_scale=1.6, expected_n=nxo)
    # keystone
    add_quad_world(scene, P(-0.16, 0.09, y_spring + r - 0.04), P(0.16, 0.09, y_spring + r - 0.04),
                   P(0.11, 0.09, y_spring + ro + 0.16), P(-0.11, 0.09, y_spring + ro + 0.16), frame_mat, uv_scale=1.6, expected_n=nxo)
    if mullion:
        ym = y0 + (y_spring - y0) * 0.55
        add_quad_world(scene, G(-0.055, 0, y0), G(0.055, 0, y0), G(0.055, 0, y_spring + r * 0.82), G(-0.055, 0, y_spring + r * 0.82),
                       frame_mat, uv_scale=1.2, expected_n=nxo)
        add_quad_world(scene, G(-r, 0, y0 + (y_spring - y0) * 0.62 - 0.055), G(-r, 0, y0 + (y_spring - y0) * 0.62 + 0.055),
                       G(r, 0, y0 + (y_spring - y0) * 0.62 + 0.055), G(r, 0, y0 + (y_spring - y0) * 0.62 - 0.055),
                       frame_mat, uv_scale=1.2, expected_n=nxo)


def add_scroll_disc(scene, wx, wy, wz, nx, nz, r, thick=0.26, mat="SandstoneLightDE", segs=7):
    """Short scroll drum protruding along outward normal (nx,nz): front cap + side ribs."""
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx
    en = (nx, 0.0, nz)
    cx_f, cy_f, cz_f = wx + nx * thick, wy, wz + nz * thick
    centre = scene.to_local(cx_f, cy_f, cz_f)
    ring_b, ring_f = [], []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        px = tx * r * math.cos(a) + nx * 0.0
        pz = tz * r * math.cos(a)
        py = r * math.sin(a)
        ring_b.append((wx + px, wy + py, wz + pz))
        ring_f.append((cx_f + px, wy + py, cz_f + pz))
    ic = scene.mesh.add_vert(*centre)
    for k in range(segs):
        k2 = (k + 1) % segs
        # front cap fan
        a = scene.to_local(*ring_f[k])
        b = scene.to_local(*ring_f[k2])
        e1 = (a[0] - centre[0], a[1] - centre[1], a[2] - centre[2])
        e2 = (b[0] - centre[0], b[1] - centre[1], b[2] - centre[2])
        nvx = e1[1] * e2[2] - e1[2] * e2[1]
        nvy = e1[2] * e2[0] - e1[0] * e2[2]
        nvz = e1[0] * e2[1] - e1[1] * e2[0]
        en_l = (en[0], -en[2], en[1])
        ia = scene.mesh.add_vert(*a)
        ib = scene.mesh.add_vert(*b)
        if nvx * en_l[0] + nvy * en_l[1] + nvz * en_l[2] >= 0.0:
            scene.mesh.add_face([ia, ib, ic], mat, uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 0.5)])
        else:
            scene.mesh.add_face([ia, ic, ib], mat, uvs=[(0.0, 0.0), (0.5, 0.5), (1.0, 0.0)])
        # side rib
        add_quad_world(scene, ring_b[k], ring_b[k2], ring_f[k2], ring_f[k], mat, uv_scale=1.5,
                       expected_n=(tx * math.cos(2 * math.pi * (k + 0.5) / segs), 0.3 * math.sin(2 * math.pi * (k + 0.5) / segs),
                                   tz * math.cos(2 * math.pi * (k + 0.5) / segs)))


def add_volute_gable(scene, midx, midz, ox, oz, tx, tz, half_w, y_eave, y_peak, mat="SandstoneLightDE",
                     trim_mat="StoneCorniceLightDE", depth=0.42, segs=5, volute_mat="SandstoneWarmDE"):
    """Sculpted Weserrenaissance curved volute gable: concave quarter-circle cove tiers, scroll drums,
    coping cap, central pedestal + obelisk, corner finials."""
    nl = math.hypot(ox, oz) or 1.0
    ox, oz = ox / nl, oz / nl
    rise = y_peak - y_eave
    hw = half_w
    tiers = [
        (hw, 0.0, hw * 0.60, 0.205 * rise),
        (hw * 0.585, 0.205 * rise, hw * 0.345, 0.43 * rise),
        (hw * 0.33, 0.43 * rise, hw * 0.185, 0.655 * rise),
        (hw * 0.175, 0.655 * rise, hw * 0.085, 0.865 * rise),
    ]

    def W(s, yrel, off):
        return (midx + tx * s + ox * off, y_eave + yrel, midz + tz * s + oz * off)

    nxo = (ox, 0.0, oz)
    for side in (-1.0, 1.0):
        prev_pt = None
        for (s_out, y_out, s_in, y_in) in tiers:
            pts = []
            for j in range(segs + 1):
                th = (math.pi * 0.5) * j / segs
                sv = s_in + (s_out - s_in) * math.cos(th)
                yv = y_out + (y_in - y_out) * math.sin(th)
                pts.append((sv * side, yv))
            if prev_pt is not None:
                pts = [prev_pt] + pts
            for j in range(len(pts) - 1):
                p0, p1 = pts[j], pts[j + 1]
                add_quad_world(scene, W(p0[0], p0[1], 0.16), W(p1[0], p1[1], 0.16),
                               W(p1[0], p1[1], 0.16 - depth), W(p0[0], p0[1], 0.16 - depth), mat, uv_scale=2.6, expected_n=nxo)
                # coping top strip
                add_quad_world(scene, W(p0[0], p0[1], 0.16), W(p1[0], p1[1], 0.16),
                               W(p1[0], p1[1], 0.16 - depth), W(p0[0], p0[1], 0.16 - depth), trim_mat, uv_scale=2.2,
                               expected_n=(ox * 0.35, 1.0, oz * 0.35))
                # dark underside rebate for crisp cove relief shadow
                add_quad_world(scene, W(p0[0], p0[1] - 0.07, 0.17), W(p1[0], p1[1] - 0.07, 0.17),
                               W(p1[0], p1[1] - 0.07, 0.17 - depth * 0.78), W(p0[0], p0[1] - 0.07, 0.17 - depth * 0.78),
                               "DarkMetalFrameDE", uv_scale=1.8, expected_n=nxo)
            # lead-in to next tier ledge (horizontal)
            next_out = None
            ti = tiers.index((s_out, y_out, s_in, y_in))
            if ti + 1 < len(tiers):
                ns_out, ny_out = tiers[ti + 1][0], tiers[ti + 1][1]
            else:
                ns_out, ny_out = hw * 0.085, 0.865 * rise
            add_quad_world(scene, W(s_in * side, y_in, 0.16), W(ns_out * side, ny_out, 0.16),
                           W(ns_out * side, ny_out, 0.16 - depth), W(s_in * side, y_in, 0.16 - depth), mat, uv_scale=2.6, expected_n=nxo)
            add_quad_world(scene, W(s_in * side, y_in, 0.16), W(ns_out * side, ny_out, 0.16),
                           W(ns_out * side, ny_out, 0.16 - depth), W(s_in * side, y_in, 0.16 - depth), trim_mat, uv_scale=2.2,
                           expected_n=(ox * 0.35, 1.0, oz * 0.35))
            # scroll drum at tier inner shoulder + outer foot
            sr = max(0.34, min(0.72, (s_out - s_in) * 0.30))
            add_scroll_disc(scene, midx + tx * (s_in * side), y_eave + y_in + 0.02, midz + tz * (s_in * side),
                            ox, oz, sr * 1.06, thick=0.44, mat=volute_mat, segs=9)
            add_cyl_world(scene, midx + tx * (s_in * side) + ox * 0.63, midz + tz * (s_in * side) + oz * 0.63,
                          y_eave + y_in + 0.02, y_eave + y_in + 0.02 + 0.32, sr * 0.40, "DarkMetalFrameDE", segs=10, cap_top=True)
            if ti == 0:
                add_scroll_disc(scene, midx + tx * (s_out * 0.92 * side), y_eave + 0.62, midz + tz * (s_out * 0.92 * side),
                                ox, oz, sr * 0.95, thick=0.42, mat=volute_mat, segs=9)
            prev_pt = (s_in * side, y_in)
    # central pedestal + obelisk finial
    pw = max(1.5, hw * 0.14)
    y_ped0 = y_eave + 0.80 * rise
    y_ped1 = y_eave + 0.93 * rise
    yaw_slab = math.degrees(math.atan2(oz, ox))
    add_box_world(scene, midx - tx * pw + ox * 0.02, midx + tx * pw + ox * 0.02, y_eave + 0.855 * rise - 0.1, y_ped1 + 0.25,
                  midz - tz * pw + oz * 0.02, midz + tz * pw + oz * 0.02, trim_mat, 2.2, skip_bottom=True)
    add_box_world(scene, midx - tx * (pw * 0.92) + ox * 0.25, midx + tx * (pw * 0.92) + ox * 0.25, y_ped0, y_ped1,
                  midz - tz * (pw * 0.92) + oz * 0.25, midz + tz * (pw * 0.92) + oz * 0.25, mat, 2.4, skip_bottom=True)
    oxc, ozc = midx + ox * 0.25, midz + oz * 0.25
    add_cyl_world(scene, oxc, ozc, y_ped1 + 0.2, y_peak + 1.1, 0.55, mat, segs=8)
    add_cone_world(scene, oxc, ozc, y_peak + 1.1, y_peak + 3.4, 0.60, 0.05, volute_mat, segs=8, uv_scale=2.0)
    add_cyl_world(scene, oxc, ozc, y_peak - 0.05, y_peak + 0.42, 0.24, "GoldInciseDE", segs=8)
    # crisp dark slate hood caps over lower gable shoulders + stone sills
    for sgn in (-1.0, 1.0):
        hx_ = midx + tx * (hw * 0.66 * sgn) + ox * 0.14
        hz_ = midz + tz * (hw * 0.66 * sgn) + oz * 0.14
        y_e0 = y_eave + 0.15 * rise
        yaw_g_ = math.degrees(math.atan2(oz, ox))
        add_oriented_box(scene, hx_, hz_, yaw_g_, -0.54, 0.54, y_e0, y_e0 + 0.20, -0.30, 0.44, "SlateDarkDE", 2.0, skip_bottom=True)
        add_tri_world(scene, (hx_ - tx * 0.54 + ox * 0.44, y_e0 + 0.20, hz_ - tz * 0.54 + oz * 0.44),
                      (hx_ + tx * 0.54 + ox * 0.44, y_e0 + 0.20, hz_ + tz * 0.54 + oz * 0.44),
                      (hx_ + ox * 0.44, y_e0 + 0.78, hz_ + oz * 0.44),
                      "SlateDarkDE", nxo, uv_scale=2.0)
        add_quad_world(scene, (hx_ - tx * 0.56 + ox * 0.44, y_e0 + 0.20, hz_ - tz * 0.56 + oz * 0.44),
                       (hx_ + tx * 0.56 + ox * 0.44, y_e0 + 0.20, hz_ + tz * 0.56 + oz * 0.44),
                       (hx_ + tx * 0.56 + ox * 0.44, y_e0 + 0.12, hz_ + tz * 0.56 + oz * 0.44),
                       (hx_ - tx * 0.56 + ox * 0.44, y_e0 + 0.12, hz_ - tz * 0.56 + oz * 0.44),
                       "StoneCorniceLightDE", uv_scale=1.8, expected_n=nxo)
    # corner pedestals + ball/obelisk finials
    for sgn in (-1.0, 1.0):
        cx_ = midx + tx * ((hw - 0.55) * sgn) + ox * 0.06
        cz_ = midz + tz * ((hw - 0.55) * sgn) + oz * 0.06
        add_box_world(scene, cx_ - 0.45, cx_ + 0.45, y_eave - 0.1, y_eave + 1.55, cz_ - 0.45, cz_ + 0.45, mat, 2.2, skip_bottom=True)
        add_box_world(scene, cx_ - 0.55, cx_ + 0.55, y_eave + 1.55, y_eave + 1.82, cz_ - 0.55, cz_ + 0.55, trim_mat, 2.0, skip_bottom=True)
        add_cyl_world(scene, cx_, cz_, y_eave + 1.82, y_eave + 2.35, 0.34, trim_mat, segs=8)
        add_cone_world(scene, cx_, cz_, y_eave + 2.35, y_eave + 4.35, 0.36, 0.04, "CopperGreenDE", segs=8, uv_scale=2.0)


def add_hip_roof(scene, cx, cz, L, W, yaw_deg, y_eave, y_ridge, mat, overhang=0.35, uv_scale=3.4):
    r = math.radians(yaw_deg)
    ca, sa = math.cos(r), math.sin(r)
    ux, uz = ca, sa
    vx, vz = -sa, ca
    hL = L * 0.5 + overhang
    hW = W * 0.5 + overhang
    rL = max(0.05, L * 0.5 - W * 0.5)

    def P(su, sv, y):
        return (cx + ux * su + vx * sv, y, cz + uz * su + vz * sv)

    A = P(hL, -hW, y_eave)
    B = P(-hL, -hW, y_eave)
    C = P(-hL, hW, y_eave)
    D = P(hL, hW, y_eave)
    R1 = P(rL, 0.0, y_ridge)
    R2 = P(-rL, 0.0, y_ridge)
    add_quad_world(scene, B, A, R1, R2, mat, uv_scale, expected_n=(-vx, 0.85, -vz))
    add_quad_world(scene, D, C, R2, R1, mat, uv_scale, expected_n=(vx, 0.85, vz))
    add_tri_world(scene, A, D, R1, mat, (ux, 0.35, uz), uv_scale=uv_scale)
    add_tri_world(scene, C, B, R2, mat, (-ux, 0.35, -uz), uv_scale=uv_scale)


def add_tram_platform(scene, ax, az, ux, uz, t0, t1, o0, o1, h=0.24, seg_len=2.6,
                      mat_top="block_warm_de", mat_side="granite_de", tactile_edge="hi"):
    """Raised sloped tram platform deck following terrain (non-asphalt verified) with side plinth skirts and yellow tactile strip."""
    nl = math.hypot(ux, uz) or 1.0
    ux, uz = ux / nl, uz / nl
    nx_, nz_ = -uz, ux
    fsb = scene.fsb

    def W(t, o, dy=0.0):
        x = ax + ux * t + nx_ * o
        z = az + uz * t + nz_ * o
        return (x, float(fsb.hgt_at(x, z)) + h + dy, z)

    def Wb(t, o, dy=0.0):
        x = ax + ux * t + nx_ * o
        z = az + uz * t + nz_ * o
        return (x, float(fsb.hgt_at(x, z)) + h + dy, z)

    nseg = max(1, int(math.ceil((t1 - t0) / seg_len)))
    dt = (t1 - t0) / nseg
    o_min, o_max = min(o0, o1), max(o0, o1)
    for k in range(nseg):
        ta = t0 + k * dt
        tb = ta + dt
        # deck top
        add_quad_world(scene, W(ta, o_min), W(tb, o_min), W(tb, o_max), W(ta, o_max),
                       mat_top, uv_scale=2.4, expected_n=(0, 1, 0))
        # side skirts (outer edges + end caps) going down into ground
        edges = [
            ((ta, o_min), (tb, o_min), (nx_ * -1.0, nz_ * -1.0)),
            ((ta, o_max), (tb, o_max), (nx_ * 1.0, nz_ * 1.0)),
            ((ta, o_min), (ta, o_max), (-ux, -uz)),
            ((tb, o_min), (tb, o_max), (ux, uz)),
        ]
        for (a_, b_, (enx, enz)) in edges:
            pa = W(a_[0], a_[1]); pb = W(b_[0], b_[1])
            ya = float(fsb.hgt_at(pa[0], pa[2])) - 0.45
            yb = float(fsb.hgt_at(pb[0], pb[2])) - 0.45
            # ensure skirt below deck bottom
            ya = min(ya, pa[1] - 0.55)
            yb = min(yb, pb[1] - 0.55)
            add_quad_world(scene, (pa[0], ya, pa[2]), (pb[0], yb, pb[2]), pb, pa, mat_side, uv_scale=2.0,
                           expected_n=(enx, 0.0, enz))
        # yellow tactile guidance strip along track edge
        if tactile_edge == "hi":
            oa, ob = o_max - 0.58, o_max - 0.10
        else:
            oa, ob = o_min + 0.10, o_min + 0.58
        add_quad_world(scene, W(ta, oa, 0.012), W(tb, oa, 0.012), W(tb, ob, 0.012), W(ta, ob, 0.012),
                       "TactileYellowDE", uv_scale=1.6, expected_n=(0, 1, 0))
    return {"t0": t0, "t1": t1, "o0": o0, "o1": o1}


def add_cafe_set(scene, wx, wz, yaw_deg, umb_mat="UmbrellaCreamDE", seats=2, with_umbrella=True):
    """Outdoor cafe table + bistro chairs + parasol umbrella; grounded on local terrain."""
    gy = float(scene.ground_y(wx, wz))
    # table pedestal + round top
    add_cyl_world(scene, wx, wz, gy - 0.35, gy + 0.72, 0.05, "DarkMetalFrameDE", segs=6, cap_top=False)
    add_cyl_world(scene, wx, wz, gy + 0.72, gy + 0.765, 0.42, "BenchWoodDE", segs=10, cap_top=True)
    r = math.radians(yaw_deg)
    for si in range(seats):
        ang = r + math.pi * si + (0.15 if si == 0 else -0.15)
        ca_, sa_ = math.cos(ang), math.sin(ang)
        sx_, sz_ = wx + ca_ * 0.86, wz + sa_ * 0.86
        yaw_c = math.degrees(ang)
        gyc = float(scene.ground_y(sx_, sz_))
        add_oriented_box(scene, sx_, sz_, yaw_c, -0.22, 0.22, gyc - 0.25, gyc + 0.42, -0.20, 0.20, "DarkMetalFrameDE", 1.5, skip_bottom=True)
        add_oriented_box(scene, sx_, sz_, yaw_c, -0.21, 0.21, gyc + 0.42, gyc + 0.47, -0.21, 0.21, "BenchWoodDE", 1.6, skip_bottom=True)
        add_oriented_box(scene, sx_ + ca_ * 0.20, sz_ + sa_ * 0.20, yaw_c, -0.21, 0.21, gyc + 0.47, gyc + 0.90, -0.035, 0.035,
                         "BenchWoodDE", 1.6, skip_bottom=True)
    if with_umbrella:
        add_cyl_world(scene, wx, wz, gy + 0.72, gy + 2.30, 0.035, "GalvSteelDE", segs=6, cap_top=False)
        add_cone_world(scene, wx, wz, gy + 2.12, gy + 2.56, 1.42, 0.10, umb_mat, segs=8, uv_scale=2.2, cap_top=False)
        add_cyl_world(scene, wx, wz, gy + 2.54, gy + 2.70, 0.05, "GalvSteelDE", segs=6)
    return True


def add_market_stall(scene, wx, wz, yaw_deg, w=3.0, d=2.2, col_a="KvgRedDE", col_b="WhitePaintDE", idx=1):
    """Timber market stall with striped gabled canopy, grounded independently per post."""
    r = math.radians(yaw_deg)
    ca, sa = math.cos(r), math.sin(r)
    vu, vv = -sa, ca

    def P(su, sv):
        return (wx + ca * su + vu * sv, wz + sa * su + vv * sv)

    corners = [P(-w * 0.5, -d * 0.5), P(w * 0.5, -d * 0.5), P(w * 0.5, d * 0.5), P(-w * 0.5, d * 0.5)]
    gys = [float(scene.ground_y(x, z)) for (x, z) in corners]
    gy_hi = max(gys)
    gy_lo = min(gys)
    # 4 posts
    for (su, sv), gy_c in zip([(-w * 0.5 + 0.12, -d * 0.5 + 0.12), (w * 0.5 - 0.12, -d * 0.5 + 0.12),
                               (w * 0.5 - 0.12, d * 0.5 - 0.12), (-w * 0.5 + 0.12, d * 0.5 - 0.12)], gys):
        px, pz = P(su, sv)
        add_oriented_box(scene, px, pz, yaw_deg, -0.07, 0.07, gy_c - 0.35, gy_hi + 2.32, -0.07, 0.07, "BenchWoodDE", 1.6, skip_bottom=True)
    # counter panels: front (-v), two sides
    y_c_top = gy_lo + 1.02
    add_oriented_box(scene, *P(0.0, -d * 0.5 + 0.04), yaw_deg, -w * 0.5 + 0.05, w * 0.5 - 0.05, gy_lo - 0.25, y_c_top, -0.06, 0.08,
                     "BenchWoodDE", 1.8, skip_bottom=True)
    add_oriented_box(scene, *P(0.0, -d * 0.5 + 0.10), yaw_deg, -w * 0.5 + 0.02, w * 0.5 - 0.02, y_c_top, y_c_top + 0.06, -0.28, 0.12,
                     "BenchWoodDE", 1.8, skip_bottom=True)
    for sgn in (-1.0, 1.0):
        add_oriented_box(scene, *P(sgn * (w * 0.5 - 0.06), 0.0), yaw_deg, -0.05, 0.05, gy_lo - 0.25, y_c_top, -d * 0.5 + 0.05, d * 0.5 - 0.05,
                         "BenchWoodDE", 1.8, skip_bottom=True)
    # striped gabled roof along u
    y_e = gy_hi + 2.30
    y_r = gy_hi + 3.16
    hw_r = w * 0.5 + 0.22
    hd_r = d * 0.5 + 0.28
    nst = 6
    for k in range(nst):
        u0 = -hw_r + 2 * hw_r * k / nst
        u1 = -hw_r + 2 * hw_r * (k + 1) / nst
        m = col_a if (k % 2 == 0) else col_b
        A = (wx + ca * u0 - vu * hd_r, y_e, wz + sa * u0 - vv * hd_r)
        B = (wx + ca * u1 - vu * hd_r, y_e, wz + sa * u1 - vv * hd_r)
        R1 = (wx + ca * u0, y_r, wz + sa * u0)
        R2 = (wx + ca * u1, y_r, wz + sa * u1)
        add_quad_world(scene, A, B, R2, R1, m, uv_scale=2.0, expected_n=(-vu, 0.85, -vv))
        C = (wx + ca * u0 + vu * hd_r, y_e, wz + sa * u0 + vv * hd_r)
        D = (wx + ca * u1 + vu * hd_r, y_e, wz + sa * u1 + vv * hd_r)
        add_quad_world(scene, D, C, R1, R2, m, uv_scale=2.0, expected_n=(vu, 0.85, vv))
        # underside shade quad
        add_quad_world(scene, C, D, R2, R1, "WhitePaintDE", uv_scale=2.0, expected_n=(0, -1, 0))
        add_quad_world(scene, B, A, R1, R2, "WhitePaintDE", uv_scale=2.0, expected_n=(0, -1, 0))
    # gable ends (triangles)
    for sgn in (-1.0, 1.0):
        ux_ = sgn * hw_r
        gA = (wx + ca * ux_ - vu * hd_r, y_e, wz + sa * ux_ - vv * hd_r)
        gB = (wx + ca * ux_ + vu * hd_r, y_e, wz + sa * ux_ + vv * hd_r)
        gR = (wx + ca * ux_, y_r, wz + sa * ux_)
        add_tri_world(scene, gA, gB, gR, col_b, (ca * sgn, 0.0, sa * sgn), uv_scale=1.8)
    # hanging sign board over front counter
    add_oriented_box(scene, *P(0.0, -d * 0.5 - 0.12), yaw_deg, -1.0, 1.0, y_e - 0.30, y_e - 0.06, -0.03, 0.03, "DarkMetalFrameDE", 1.6, skip_bottom=True)
    scene.register_collision_box(f"{scene.name}_market_stall_{idx:02d}", "market_stall", wx, wz, w, d, yaw_deg, gy_lo, 3.2)
    return True


def add_gothic_portal(scene, wx, wz, nx, nz, base_y, hw=1.7, door_h=4.1, apex_h=7.4, wall_mat="SandstoneDarkDE",
                      stone_mat="SandstoneLightDE", trim_mat="StoneCorniceLightDE", steps=3, with_wimperg=True, yaw_steps_axis=None):
    """Multi-order recessed pointed Gothic portal: 3 stepped stone arch orders, dark bronze double door,
    trumeau, tympanum, steps, optional gabled wimperg with flanking pinnacles."""
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx
    nxo = (nx, 0.0, nz)

    def P(s, d, y):
        return (wx + tx * s + nx * d, y, wz + tz * s + nz * d)

    # steps descending outward
    nstep = max(1, int(steps))
    for k in range(nstep):
        d_near = 0.30 + k * 0.34
        d_far = d_near + 0.34
        y_top = base_y - 0.14 * k
        y_bot = base_y - 0.14 * (k + 1) - 0.7
        hw_s = hw + 0.75 + 0.12 * k
        add_box_oriented_portal(scene, P, -hw_s, hw_s, d_near, d_far, y_bot, y_top, trim_mat if k == nstep - 1 else stone_mat, yaw=math.degrees(math.atan2(tz, tx)))
    # door assembly (recessed -0.45)
    d_door = -0.42
    add_quad_world(scene, P(-hw * 0.72, d_door, base_y + 0.05), P(hw * 0.72, d_door, base_y + 0.05),
                   P(hw * 0.72, d_door, base_y + door_h), P(-hw * 0.72, d_door, base_y + door_h), "DarkBronzeDE",
                   uv_scale=1.8, expected_n=nxo)
    # door seam + iron bands
    add_quad_world(scene, P(-0.05, d_door + 0.03, base_y + 0.05), P(0.05, d_door + 0.03, base_y + 0.05),
                   P(0.05, d_door + 0.03, base_y + door_h), P(-0.05, d_door + 0.03, base_y + door_h), "DarkMetalFrameDE",
                   uv_scale=1.2, expected_n=nxo)
    for yy in (base_y + door_h * 0.32, base_y + door_h * 0.68):
        add_quad_world(scene, P(-hw * 0.70, d_door + 0.035, yy - 0.08), P(hw * 0.70, d_door + 0.035, yy - 0.08),
                       P(hw * 0.70, d_door + 0.035, yy + 0.08), P(-hw * 0.70, d_door + 0.035, yy + 0.08),
                       "DarkMetalFrameDE", uv_scale=1.4, expected_n=nxo)
    # trumeau + tympanum (inner order)
    add_quad_world(scene, P(-0.17, d_door + 0.06, base_y + 0.05), P(0.17, d_door + 0.06, base_y + 0.05),
                   P(0.17, d_door + 0.06, base_y + door_h + 0.1), P(-0.17, d_door + 0.06, base_y + door_h + 0.1), stone_mat,
                   uv_scale=1.6, expected_n=nxo)
    # tympanum panel above door
    add_tri_world(scene, P(-hw * 0.86, d_door - 0.02, base_y + door_h + 0.12), P(hw * 0.86, d_door - 0.02, base_y + door_h + 0.12),
                  P(0, d_door - 0.02, base_y + apex_h - 0.65), stone_mat, nxo, uv_scale=1.8)
    # three stepped arch orders (outer widest & proud, inner recessed)
    orders = [
        (hw, hw + 0.42, base_y + 0.0, base_y + 0.0, base_y + apex_h, base_y + apex_h + 0.72, 0.16, trim_mat),
        (hw + 0.42, hw + 0.86, base_y + 0.0, base_y + 0.0, base_y + apex_h + 0.72, base_y + apex_h + 1.38, 0.20, stone_mat),
        (hw + 0.86, hw + 1.34, base_y + 0.0, base_y + 0.0, base_y + apex_h + 1.38, base_y + apex_h + 1.98, 0.24, stone_mat),
    ]
    segs = 4
    for (hi, ho, ysi, yso, yai, yao, d_p, m) in orders:
        def curve(hwv, ys, ya):
            pts = []
            for k in range(segs + 1):
                t = (math.pi * 0.5) * k / segs
                pts.append((-hwv * (math.cos(t) ** 0.82), ys + (ya - ys) * math.sin(t)))
            return pts + [(-s, y) for (s, y) in reversed(pts[:-1])]
        ci = curve(hi, ysi, yai)
        co = curve(ho, yso, yao)
        for k in range(len(ci) - 1):
            add_quad_world(scene, P(ci[k][0], d_p, ci[k][1]), P(ci[k + 1][0], d_p, ci[k + 1][1]),
                           P(co[k + 1][0], d_p, co[k + 1][1]), P(co[k][0], d_p, co[k][1]), m, uv_scale=1.5, expected_n=nxo)
        # jamb strips from base to springing (y_spr = where arch curve begins = ys + (ya-ys)*sin(0)= ys? curve start at t=0 gives y=ys, s=-hw)
        for sgn in (-1.0, 1.0):
            si, so = sgn * hi, sgn * ho
            add_quad_world(scene, P(si, d_p, base_y), P(so, d_p, base_y), P(so, d_p, yso), P(si, d_p, ysi), m, uv_scale=1.5, expected_n=nxo)
            # inner return toward wall (soffit)
            d_prev = d_p - 0.16
            add_quad_world(scene, P(si, d_prev, base_y), P(si, d_p, base_y), P(si, d_p, ysi), P(si, d_prev, ysi),
                           m, uv_scale=1.4, expected_n=(-tx * sgn * 1.0, 0.0, -tz * sgn * 1.0))
        # top coping hood along outer curve
        for k in range(len(co) - 1):
            add_quad_world(scene, P(co[k][0], d_p, co[k][1]), P(co[k + 1][0], d_p, co[k + 1][1]),
                           P(co[k + 1][0], d_p + 0.10, co[k + 1][1] + 0.12), P(co[k][0], d_p + 0.10, co[k][1] + 0.12),
                           trim_mat, uv_scale=1.5, expected_n=nxo)
    # keystone cross / sexfoil medallion
    add_clock_face(scene, wx + nx * 0.30, base_y + apex_h + 1.55, wz + nz * 0.30, nx, nz, r=0.42)
    if with_wimperg:
        # gabled wimperg above portal
        gw = hw + 1.45
        yw0 = base_y + apex_h + 1.95
        yw1 = base_y + apex_h + 4.9
        add_tri_world(scene, P(-gw, 0.18, yw0), P(gw, 0.18, yw0), P(0, 0.18, yw1), stone_mat, nxo, uv_scale=2.0)
        # gable coping bands
        for sgn in (-1.0, 1.0):
            add_quad_world(scene, P(sgn * gw, 0.18, yw0), P(0, 0.18, yw1), P(0, 0.36, yw1 + 0.18), P(sgn * (gw + 0.2), 0.36, yw0 + 0.1),
                           trim_mat, uv_scale=1.8, expected_n=nxo)
            # flanking pinnacles
            px_, pz_ = wx + tx * (sgn * (gw - 0.35)) + nx * 0.48, wz + tz * (sgn * (gw - 0.35)) + nz * 0.48
            add_box_world(scene, px_ - 0.30, px_ + 0.30, base_y, yw0 + 0.5, pz_ - 0.30, pz_ + 0.30, stone_mat, 1.8, skip_bottom=True)
            add_cone_world(scene, px_, pz_, yw0 + 0.5, yw0 + 2.75, 0.36, 0.04, stone_mat, segs=4, uv_scale=1.6)
        # cross finial on wimperg apex
        ax_, az_ = wx + nx * 0.34, wz + nz * 0.34
        add_box_world(scene, ax_ - 0.075, ax_ + 0.075, yw1 + 0.1, yw1 + 1.5, az_ - 0.075, az_ + 0.075, trim_mat, 1.2, skip_bottom=True)
        add_box_world(scene, ax_ - 0.45, ax_ + 0.45, yw1 + 0.86, yw1 + 1.04, az_ - 0.06, az_ + 0.06, trim_mat, 1.2, skip_bottom=True)


def add_box_oriented_portal(scene, P, s0, s1, d0, d1, y0, y1, mat, yaw):
    """Axis frame box defined in portal coords P(s,d,y) (s along facade tangent, d along outward normal)."""
    # corners
    corners = [P(s0, d0, y0), P(s1, d0, y0), P(s1, d1, y0), P(s0, d1, y0)]
    xs = [p[0] for p in corners]; zs = [p[2] for p in corners]
    cx, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs))
    # We can build directly via add_quad_world 6 faces
    a, b, c, d = corners
    A = (a[0], y1, a[2]); B = (b[0], y1, b[2]); C = (c[0], y1, c[2]); D = (d[0], y1, d[2])
    add_quad_world(scene, A, B, C, D, mat, uv_scale=2.0, expected_n=(0, 1, 0))
    for (p0, p1, n) in ((a, b, (0, -1, 0)), (b, c, (1, 0, 0)), (c, d, (0, 1, 0)), (d, a, (-1, 0, 0))):
        # compute outward normal from center
        mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[2] + p1[2])
        en = (mx - cx, 0.0, mz - cz)
        add_quad_world(scene, (p0[0], y0, p0[2]), (p1[0], y0, p1[2]), (p1[0], y1, p1[2]), (p0[0], y1, p0[2]), mat, uv_scale=2.0, expected_n=en)


def add_tower_blind_arcade(scene, fx, fz, nx, nz, y0, y1, width, n_arches=3, mat_dark="SandstoneDarkDE",
                           mat_light="SandstoneLightDE", trim_mat="StoneCorniceLightDE"):
    """Row of pointed blind arches with colonnettes on a tower shaft face."""
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx
    nxo = (nx, 0.0, nz)
    bay = width / float(n_arches)

    def P(s, d, y):
        return (fx + tx * s + nx * d, y, fz + tz * s + nz * d)

    h_tot = y1 - y0
    y_spr = y0 + h_tot * 0.60
    y_ap = y0 + h_tot * 0.97
    for k in range(n_arches):
        c = -width * 0.5 + (k + 0.5) * bay
        aw = bay * 0.29
        # stepped stone surround + deeply recessed dark lancet panel (rect + pointed top) for crisp arcade shadow
        add_quad_world(scene, P(c - aw - 0.24, 0.015, y0 + 0.42), P(c + aw + 0.24, 0.015, y0 + 0.42), P(c + aw + 0.24, 0.015, y_spr + 0.16), P(c - aw - 0.24, 0.015, y_spr + 0.16),
                       mat_light, uv_scale=1.8, expected_n=nxo)
        add_tri_world(scene, P(c - aw - 0.24, 0.015, y_spr + 0.16), P(c + aw + 0.24, 0.015, y_spr + 0.16), P(c, 0.015, y_ap + 0.24), mat_light, nxo, uv_scale=1.8)
        add_quad_world(scene, P(c - aw, -0.09, y0 + 0.5), P(c + aw, -0.09, y0 + 0.5), P(c + aw, -0.09, y_spr), P(c - aw, -0.09, y_spr),
                       "DarkMetalFrameDE", uv_scale=2.2, expected_n=nxo)
        add_tri_world(scene, P(c - aw, -0.09, y_spr), P(c + aw, -0.09, y_spr), P(c, -0.09, y_ap), "DarkMetalFrameDE", nxo, uv_scale=2.2)
        add_quad_world(scene, P(c - aw, 0.02, y0 + 0.5), P(c - aw, -0.09, y0 + 0.5), P(c - aw, -0.09, y_spr), P(c - aw, 0.02, y_spr),
                       mat_dark, uv_scale=1.6, expected_n=(tx, 0.0, tz))
        add_quad_world(scene, P(c + aw, 0.02, y0 + 0.5), P(c + aw, -0.09, y0 + 0.5), P(c + aw, -0.09, y_spr), P(c + aw, 0.02, y_spr),
                       mat_dark, uv_scale=1.6, expected_n=(-tx, 0.0, -tz))
        # colonnettes either side + cap
        for sgn in (-1.0, 1.0):
            sc_ = c + sgn * (aw + 0.14)
            add_quad_world(scene, P(sc_ - 0.13, 0.17, y0), P(sc_ + 0.13, 0.17, y0), P(sc_ + 0.13, 0.17, y_spr), P(sc_ - 0.13, 0.17, y_spr),
                           mat_light, uv_scale=1.8, expected_n=nxo)
            add_quad_world(scene, P(sc_ - 0.20, 0.19, y_spr), P(sc_ + 0.20, 0.19, y_spr), P(sc_ + 0.20, 0.19, y_spr + 0.24),
                           P(sc_ - 0.20, 0.19, y_spr + 0.24), trim_mat, uv_scale=1.6, expected_n=nxo)
            # pointed hood strip
            for q in range(2):
                sA0 = sc_ - sgn * 0.08; yA0 = y_spr + 0.25
                sA1 = c + sgn * (aw * 0.45); yA1 = y_spr + (y_ap - y_spr) * 0.80 + 0.25
                sB0 = c; yB0 = y_ap + 0.32
                if q == 0:
                    add_quad_world(scene, P(sA0, 0.12, yA0), P(sA0 - 0.18, 0.12, yA0), P(sA1 - 0.16, 0.12, yA1), P(sA1, 0.12, yA1),
                                   mat_light, uv_scale=1.6, expected_n=nxo)
                else:
                    add_quad_world(scene, P(sA1, 0.12, yA1), P(sA1 - sgn * 0.16, 0.12, yA1), P(sB0 - sgn * 0.12, 0.12, yB0), P(sB0, 0.12, yB0),
                                   mat_light, uv_scale=1.6, expected_n=nxo)
        # sill ledge
        add_quad_world(scene, P(c - aw - 0.22, 0.09, y0 + 0.38), P(c + aw + 0.22, 0.09, y0 + 0.38),
                       P(c + aw + 0.22, 0.09, y0 + 0.52), P(c - aw - 0.22, 0.09, y0 + 0.52), trim_mat, uv_scale=1.6, expected_n=nxo)


def roundrect_uv_pts(u0, u1, v0, v1, r_sw, r_se, r_ne, r_nw, seg=6):
    """CCW rounded-rectangle outline in (u,v) frame."""
    pts = []

    def arc(cx, cy, r, a0, a1):
        for k in range(seg + 1):
            a = a0 + (a1 - a0) * k / float(seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))

    arc(u0 + r_sw, v0 + r_sw, r_sw, math.pi, 1.5 * math.pi)
    arc(u1 - r_se, v0 + r_se, r_se, 1.5 * math.pi, 2.0 * math.pi)
    arc(u1 - r_ne, v1 - r_ne, r_ne, 0.0, 0.5 * math.pi)
    arc(u0 + r_nw, v1 - r_nw, r_nw, 0.5 * math.pi, math.pi)
    return pts


def add_wire_between(scene, p0, p1, y0, y1, thick=0.026):
    dxw, dzw = p1[0] - p0[0], p1[1] - p0[1]
    Lw = math.hypot(dxw, dzw) or 1.0
    vxw, vzw = -dzw / Lw * thick, dxw / Lw * thick
    add_quad_world(scene, (p0[0], y0 - thick, p0[1]), (p1[0], y1 - thick, p1[1]),
                   (p1[0], y1 + thick, p1[1]), (p0[0], y0 + thick, p0[1]),
                   "CatenaryWireDE", uv_scale=2.0, expected_n=(vxw, 0, vzw))
    add_quad_world(scene, (p0[0], y0 - thick, p0[1]), (p0[0], y0 + thick, p0[1]),
                   (p1[0], y1 + thick, p1[1]), (p1[0], y1 - thick, p1[1]),
                   "CatenaryWireDE", uv_scale=2.0, expected_n=(dxw / Lw, 0, dzw / Lw))




def add_hedge_safe(scene, pts, height=1.05, width=0.80, seed=1, style="privet_trimmed"):
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 0.3:
            continue
        dx, dz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        n = max(1, int(L / 0.5))
        for j in range(n + 1):
            t = j / float(n)
            x = a[0] + dx * L * t
            z = a[1] + dz * L * t
            for o in (-0.45, 0.0, 0.45):
                if scene.is_asphalt(x - dz * o, z + dx * o):
                    return False
    try:
        scene.add_hedge(pts, height=height, width=width, style=style, seed=seed)
        return True
    except Exception as exc:
        print("  [warn] hedge skipped:", exc)
        return False


def add_flat_roof_hvac(scene, minx, maxx, minz, maxz, y_roof, seed=1, n_units=3):
    rng = random.Random(seed)
    w, d = maxx - minx, maxz - minz
    if w < 3.0 or d < 3.0:
        return
    for k in range(n_units):
        px = minx + w * rng.uniform(0.22, 0.78)
        pz = minz + d * rng.uniform(0.22, 0.78)
        add_box_world(scene, px - 1.15, px + 1.15, y_roof, y_roof + 1.25, pz - 0.80, pz + 0.80, "GalvSteelDE", 2.0, skip_bottom=True)
        add_box_world(scene, px - 0.88, px + 0.88, y_roof + 1.25, y_roof + 1.38, pz - 0.58, pz + 0.58, "DarkMetalFrameDE", 1.5, skip_bottom=True)


def add_simple_lamp(scene, wx, wz, height=7.2, mat_pole="GalvSteelDE"):
    wx, wz = safe_spot(scene, wx, wz, pad=0.55)
    if not scene.register_lamp(wx, wz, min_dedup_m=11.0):
        return
    gy = float(scene.ground_y(wx, wz))
    add_cyl_world(scene, wx, wz, gy - 0.45, gy + height, 0.085, mat_pole, segs=8)
    add_box_world(scene, wx, wx + 1.25, gy + height - 0.06, gy + height + 0.06, wz - 0.06, wz + 0.06, mat_pole, 1.5)
    add_box_world(scene, wx + 1.05, wx + 1.65, gy + height - 0.14, gy + height + 0.02, wz - 0.16, wz + 0.16, "DarkMetalFrameDE", 1.5)
    add_box_world(scene, wx + 1.12, wx + 1.58, gy + height - 0.18, gy + height - 0.14, wz - 0.12, wz + 0.12, "WhitePaintDE", 1.5)


def add_stvo_safe(scene, wx, wz, yaw=0.0, code="Z205", height=2.25):
    from mapkit.props import STVO_ATLAS_UV
    wx, wz = safe_spot(scene, wx, wz, pad=0.75, max_r=10.0)
    if scene.is_asphalt(wx, wz):
        return
    gy = float(scene.ground_y(wx, wz))
    add_cyl_world(scene, wx, wz, gy - 0.45, gy + height + 0.08, 0.032, "GalvSteelDE", segs=8)
    pw, ph = (0.76, 0.68) if code in ("Z205", "Z101", "H") else (0.66, 0.66)
    yc = gy + height - 0.40
    r = math.radians(yaw)
    nx, nz = math.cos(r), math.sin(r)
    tx, tz = -nz, nx
    u0, v0, u1, v1 = STVO_ATLAS_UV[code]
    d = 0.04
    fl = (wx - tx * pw * 0.5 + nx * d, yc - ph * 0.5, wz - tz * pw * 0.5 + nz * d)
    fr = (wx + tx * pw * 0.5 + nx * d, yc - ph * 0.5, wz + tz * pw * 0.5 + nz * d)
    tr = (wx + tx * pw * 0.5 + nx * d, yc + ph * 0.5, wz + tz * pw * 0.5 + nz * d)
    tl = (wx - tx * pw * 0.5 + nx * d, yc + ph * 0.5, wz - tz * pw * 0.5 + nz * d)
    pts, flipped = _flip_for_normal(scene, fl, fr, tr, tl, (nx, 0, nz))
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if flipped:
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*scene.to_local(*p)) for p in pts]
    scene.mesh.add_face(idxs, "StvoSignsAtlasDE", uvs=uvs)
    bl = (wx - tx * pw * 0.5 - nx * 0.01, yc - ph * 0.5, wz - tz * pw * 0.5 - nz * 0.01)
    br = (wx + tx * pw * 0.5 - nx * 0.01, yc - ph * 0.5, wz + tz * pw * 0.5 - nz * 0.01)
    tr2 = (wx + tx * pw * 0.5 - nx * 0.01, yc + ph * 0.5, wz + tz * pw * 0.5 - nz * 0.01)
    tl2 = (wx - tx * pw * 0.5 - nx * 0.01, yc + ph * 0.5, wz - tz * pw * 0.5 - nz * 0.01)
    add_quad_world(scene, bl, br, tr2, tl2, "DarkMetalFrameDE", uv_scale=1.0, expected_n=(-nx, 0, -nz))


# ==============================================================================
# Regular LoD2 / OSM building helpers
# ==============================================================================

def _bbox_of(b):
    xs = [p[0] for p in b["polygon_world"]]
    zs = [p[1] for p in b["polygon_world"]]
    return (min(xs), max(xs), min(zs), max(zs))


def get_unique_non_hero(gt):
    raw = []
    for b in gt["buildings"]:
        if b["id"] in HERO_IDS:
            continue
        if b["building_type"] in ("parking", "boat", "roof"):
            continue
        if b["area_m2"] < 20.0 or b["height_m"] < 4.0:
            continue
        if b["id"] == "way/389028549":
            continue
        cx, cz = b["cx"], b["cz"]
        if cx < 6918.0 and cz < -7245.0:
            continue
        raw.append(b)
    raw.sort(key=lambda b: (0 if b.get("name") else 1, -b["area_m2"] * b["height_m"], b["id"]))
    kept = []
    for b in raw:
        bx0, bx1, bz0, bz1 = _bbox_of(b)
        dup = False
        for k in kept:
            kx0, kx1, kz0, kz1 = _bbox_of(k)
            ix = max(0.0, min(bx1, kx1) - max(bx0, kx0))
            iz = max(0.0, min(bz1, kz1) - max(bz0, kz0))
            m = min((bx1 - bx0) * (bz1 - bz0), (kx1 - kx0) * (kz1 - kz0))
            if m > 1e-3 and (ix * iz) / m > 0.35:
                dup = True
                break
        if not dup:
            kept.append(b)
    return kept


def blk_of(x, z):
    if x < 7015.0:
        if z < -7135.0:
            return "A"
        if z < -7020.0:
            return "B"
        return "C"
    if z >= -7005.0:
        return "C"
    if z >= -7035.0 and x >= 7180.0:
        return "C"
    if x < 7180.0 and z >= -7135.0:
        return "D"
    if x < 7180.0:
        return "E"
    if z < -7235.0 and x < 7200.0:
        return "D"
    return "E"


SHOP_OVERRIDES = {
    # building id -> (sign_text, awning_color RGB or None)
    "way/249444428": ("CAFE AM ALTMARKT", (128, 30, 28)),
    "Building_DEHE06180000xaBd": ("LDS", (156, 34, 34)),
    "Building_DEHE06180000xaBg": ("KASSEL MITTE", (28, 68, 128)),
    "Building_DEHE06180000xaBN": ("ALTSTADT LADEN", (34, 96, 54)),
    "Building_DEHE06180000xaBX": ("DIE FREIHEIT 12", (168, 112, 28)),
    "Building_DEHE061800018vSL": ("KURT-SCHUMACHER-STR.", (28, 68, 128)),
    "Building_DEHE06180000xaAh": ("TAPETEN GRISEL", (152, 34, 34)),
    "Building_DEHE06180000xaC1": ("TAPETEN GRISEL", (152, 34, 34)),
    "Building_DEHE06180000xadW": ("AL MUKHTAR", (34, 96, 54)),
    "Building_DEHE06180000xanc": ("KOCABAY", (152, 34, 34)),
    "Building_DEHE06180000xas8": ("STRICKZIMMER", (168, 112, 28)),
    "Building_DEHE06180000xazW": ("FRISEUR AM MARTINSPLATZ", (28, 68, 128)),
    "Building_DEHE06180000xajU": ("MINI MARKET", (34, 96, 54)),
    "Building_DEHE061800018vS9": ("STICKROESCHEN", (152, 34, 34)),
    "Building_DEHE06180000xaxR": ("BETHKE", (28, 68, 128)),
    "Building_DEHE06180000xaxO": ("ABBEYROAD", (128, 30, 28)),
    "Building_DEHE06180000xaxY": ("REFORMHAUS LUDWIG", (34, 96, 54)),
    "Building_DEHE06180000xay1": ("CERAMICA BAEDER", (152, 34, 34)),
    "Building_DEHE06180000xadI": ("ASIA MARKT KHAN", (168, 112, 28)),
    "Building_DEHE06180000xays": ("RUNDBOGEN", (28, 68, 128)),
    "Building_DEHE06180000xayp": ("RUNDBOGEN", (28, 68, 128)),
    "Building_DEHE06180000xazT": ("HAIR SALON FAHIME", (156, 34, 34)),
}


def add_safe_lod2(scene, b, bbox, idx=0, detail="std", max_bays_long=6, extra_shop=None, roof_props=False):
    """Compact-fenestration LoD2/OSM building matched to LoD2 height + OSM metadata (asphalt-safe).
    Cycle 2: deduplicated canonical faces (no 4x alias duplicates), full-height windows, shopfronts + awnings."""
    corners_raw, met = kbk.oriented_rect_from_poly(b["polygon_world"])
    cx, cz, L, W = met["cx"], met["cz"], met["length"], met["width"]
    rad = met["yaw_rad"]
    ca, sa = math.cos(rad), math.sin(rad)
    interior_asp = False
    for a in range(5):
        for bb in range(5):
            su = (a / 4.0 - 0.5) * 0.85 * L
            sv = (bb / 4.0 - 0.5) * 0.85 * W
            if scene.is_asphalt(cx + su * ca - sv * sa, cz + su * sa + sv * ca):
                interior_asp = True
                break
        if interior_asp:
            break
    shrunk = None
    if not interior_asp:
        corners = kbk.shrink_rect_clear_of_asphalt(scene, corners_raw, bbox, margin_m=0.8)
        if corners is not None:
            shrunk = clean_poly(corners)
    if shrunk is None or len(shrunk) < 3:
        poly = clean_poly(b["polygon_world"])
        if len(poly) < 3:
            return None

        def poly_touches_asphalt(pl):
            n = len(pl)
            for i in range(n):
                a = pl[i]
                b2 = pl[(i + 1) % n]
                Ls = math.hypot(b2[0] - a[0], b2[1] - a[1]) or 1.0
                ux, uz = (b2[0] - a[0]) / Ls, (b2[1] - a[1]) / Ls
                nx, nz = uz, -ux
                for t in (0.0, 0.25, 0.5, 0.75):
                    px_e = a[0] + (b2[0] - a[0]) * t
                    pz_e = a[1] + (b2[1] - a[1]) * t
                    if scene.is_asphalt(px_e, pz_e):
                        return True
                    for o in (0.0, 0.45):
                        if scene.is_asphalt(px_e + nx * o, pz_e + nz * o):
                            return True
            return False

        pcx = sum(p[0] for p in poly) / len(poly)
        pcz = sum(p[1] for p in poly) / len(poly)
        base = list(poly)
        for sc_f in (1.0, 0.97, 0.94, 0.90, 0.86, 0.82, 0.78, 0.72, 0.66, 0.58, 0.50, 0.42):
            cand = clean_poly([(pcx + (u[0] - pcx) * sc_f, pcz + (u[1] - pcz) * sc_f) for u in base])
            if len(cand) >= 3 and not poly_touches_asphalt(cand):
                shrunk = cand
                break
        if shrunk is None:
            shrunk = clean_poly([(pcx + (u[0] - pcx) * 0.40, pcz + (u[1] - pcz) * 0.40) for u in base])
            if len(shrunk) < 3:
                return None

    w_mat, r_type, r_mat, w_sty = kbk.pick_kassel_materials(b, idx)
    h_total = float(b.get("height_m") or 10.0)
    roof_allow = 2.6 if r_type in ("gable", "hip") else 0.4
    wall_h = max(3.2, h_total - roof_allow)
    floors = max(1, min(12, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.85, wall_h / floors))
    bname = kbk._ascii_clean(b.get("name") or b.get("id") or f"b_{idx}", 28).replace(" ", "_")
    bh = scene.add_building(shrunk, floors=floors, floor_h=floor_h, roof=r_type,
                            roof_mat=r_mat, wall_mat=w_mat, plinth_h=0.65,
                            mask=False, collider=True, name=f"b_{idx:03d}_{bname}")
    try:
        # canonical face keys only (str(i) for each unique edge) -- avoids 4x alias duplicates!
        faces = [str(i) for i in range(bh.n_edges)]
        longest_face = max(faces, key=lambda fk: bh.faces[fk]["L"]) if faces else None
        has_shop = bool(b.get("shop_name")) or b.get("building_type") in ("commercial", "retail", "mixed")
        lite = (detail == "lite")
        for fk in faces:
            fr = bh.faces[fk]
            Lf = float(fr["L"])
            if Lf < (4.6 if lite else 3.4):
                continue
            # Skip window bays on any facade edge whose outward frames/sills would touch GM_ASPHALT
            f0x, f0z = fr["p0"]
            fux, fuz = fr["ux"], fr["uz"]
            fnx, fnz = fr["nx"], fr["nz"]
            edge_asp = False
            for tt in (0.0, 0.12, 0.3, 0.5, 0.7, 0.88, 1.0):
                for oo in (0.0, 0.14):
                    if scene.is_asphalt(f0x + fux * Lf * tt + fnx * oo, f0z + fuz * Lf * tt + fnz * oo):
                        edge_asp = True
                        break
                if edge_asp:
                    break
            if edge_asp:
                continue
            is_prim = (fk == longest_face)
            if lite:
                bays = max(1, min(4, int(round(Lf / 5.2))))
                win_floors = min(floors, 4)
            else:
                bays = max(1, min(max_bays_long if is_prim else 4, int(round(Lf / (3.6 if is_prim else 4.4)))))
                win_floors = min(floors, 9)  # full-height facade fenestration
            did_shop = False
            shop_spec = SHOP_OVERRIDES.get(b.get("id"))
            if extra_shop is not None:
                shop_spec = extra_shop
            want_shop = is_prim and (has_shop or shop_spec is not None) and floors >= 1 and Lf >= 5.6
            if want_shop and not edge_asp:
                if shop_spec is not None:
                    s_txt, s_col = shop_spec
                else:
                    s_txt = kbk._ascii_clean(b.get("shop_name") or b.get("name") or "", 22)
                    s_col = [(152, 34, 34), (28, 68, 128), (34, 96, 54), (168, 112, 28), None][idx % 5]
                if s_col is not None or s_txt:
                    try:
                        bh.add_shopfront(fk, ground_h=min(floor_h + 0.45, 3.55), sign_text=s_txt or None, awning_color=s_col)
                        did_shop = True
                    except Exception:
                        did_shop = False
            kbk._emit_compact_facade_windows(scene, bh, fk, floors=win_floors, bays=bays, with_shop_ground=did_shop)
    except Exception as exc:
        print(f"  [warn] compact windows failed for {b.get('id')}: {exc}")
    if roof_props:
        try:
            add_regular_roof_details(scene, bh, idx)
        except Exception as exc:
            print(f"  [warn] roof details failed for {b.get('id')}: {exc}")
    return bh


def add_regular_roof_details(scene, bh, idx=0):
    """Gable/hip dormers with slate caps + slim rooftop TV antenna mast for Altmarkt-facing regular roofs."""
    rng = random.Random(9000 + idx * 37)
    y_e = float(bh.eave_y)
    y_r = y_e + float(bh.roof_h)
    if getattr(bh, "roof", "") not in ("gable", "hip"):
        # flat roofs: slim steel antenna mast + small roof hatch box
        c0 = bh.footprint.mean(axis=0)
        py_ = y_e + 0.55
        add_cyl_world(scene, float(c0[0]) + 1.4, float(c0[1]) + 0.9, py_, py_ + 2.7, 0.035, "GalvSteelDE", segs=5, cap_top=True)
        for k in range(3):
            yy = py_ + 1.55 + k * 0.34
            add_oriented_box(scene, float(c0[0]) + 1.4, float(c0[1]) + 0.9, rng.uniform(0, 180), -0.42 + k * 0.06, 0.42 - k * 0.06,
                             yy, yy + 0.03, -0.015, 0.015, "GalvSteelDE", 1.0, skip_bottom=True)
        return
    f0 = bh.faces["0"]
    f1 = bh.faces["1"]
    long_pair = (("0", "2"), ("1", "3")) if f0["L"] >= f1["L"] else (("1", "3"), ("0", "2"))
    # small gable dormers on the two long roof slopes
    if bh.roof == "gable":
        ridge_along_0 = f0["L"] >= f1["L"]
        for fk in long_pair[0]:
            fr = bh.faces[fk]
            Lf = fr["L"]
            if Lf < 6.5:
                continue
            nd = 2 if Lf < 15.0 else 3
            for k in range(nd):
                t = (k + 0.5) / nd
                # roof plane height at half slope: eave + 0.45 * rise
                bx = fr["p0"][0] + fr["ux"] * Lf * t + fr["nx"] * 0.35
                bz = fr["p0"][1] + fr["uz"] * Lf * t + fr["nz"] * 0.35
                y_d0 = y_e + 0.42 * (y_r - y_e) - 0.55
                y_d1 = y_d0 + 1.65
                if y_d1 > y_r - 0.35:
                    continue
                yaw_f = math.degrees(math.atan2(fr["uz"], fr["ux"]))
                add_oriented_box(scene, bx, bz, yaw_f, -0.72, 0.72, y_d0, y_d1, -0.85, 0.35, "SlateDarkDE", 2.0, skip_bottom=True)
                # tiny gable hood
                add_oriented_box(scene, bx, bz, yaw_f, -0.86, 0.86, y_d1, y_d1 + 0.16, -0.95, 0.08, "StoneCorniceLightDE", 1.8, skip_bottom=True)
                nx_, nz_ = fr["nx"], fr["nz"]
                add_gothic_window(scene, bx + nx_ * 0.40, y_d0 + 0.30, bz + nz_ * 0.40, nx_, nz_, 0.85, 1.05,
                                  frame_mat="SandstoneLightDE", recess=0.05)
    # slim rooftop antenna / chimney on every gable/hip roof
    c = bh.footprint.mean(axis=0)
    off_x, off_z = rng.uniform(-2.0, 2.0), rng.uniform(-1.2, 1.2)
    y_top = y_r - 0.55
    ax_, az_ = float(c[0]) + off_x, float(c[1]) + off_z
    if rng.random() < 0.5:
        # brick chimney stack with stone cap
        add_box_world(scene, ax_ - 0.42, ax_ + 0.42, y_top, y_r + 1.1, az_ - 0.42, az_ + 0.42, "SandstoneWarmDE", 2.0, skip_bottom=True)
        add_box_world(scene, ax_ - 0.52, ax_ + 0.52, y_r + 1.1, y_r + 1.28, az_ - 0.52, az_ + 0.52, "StoneCorniceLightDE", 1.8, skip_bottom=True)
    else:
        # galvanized TV antenna mast w/ crossbars + guy stay
        add_cyl_world(scene, ax_, az_, y_top, y_r + 2.5, 0.035, "GalvSteelDE", segs=5, cap_top=True)
        for k in range(4):
            yy = y_r + 0.95 + k * 0.33
            ang_t = math.radians(rng.uniform(0, 180))
            dx_, dz_ = math.cos(ang_t) * 0.52, math.sin(ang_t) * 0.52
            add_quad_world(scene, (ax_ - dx_, yy, az_ - dz_), (ax_ + dx_, yy, az_ + dz_),
                           (ax_ + dx_, yy + 0.035, az_ + dz_), (ax_ - dx_, yy + 0.035, az_ - dz_),
                           "GalvSteelDE", uv_scale=1.0, expected_n=(dz_, 0.5, -dx_))


def emit_compact_row_windows(scene, p0, p1, y_base, y_top, floors, bays, frame_mat="WhiteFrameDE",
                             shop=False, shop_sign=None, shop_col=None, win_w_frac=0.50, win_h_frac=0.52,
                             margin_frac=0.07, skip_ground=False, glass_uv=(0.10, 0.08, 0.40, 0.94)):
    """Very lean facade fenestration on polygon edge p0->p1 (CCW, outward normal auto):
    frame + glass + projecting sill quads per window, with optional ground-floor shopfront glass + awning + sign."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 2.5 or bays < 1:
        return
    ux, uz = dx / L, dz / L
    nx, nz = uz, -ux
    fl_h = (y_top - y_base) / max(1, floors)
    margin = max(0.35, L * margin_frac)
    span = max(0.6, L - 2.0 * margin)
    bay_w = span / bays
    ww = min(1.55, bay_w * win_w_frac)
    wh = min(1.72, fl_h * win_h_frac)
    nxo = (nx, 0.0, nz)
    start_fl = 1 if (shop or skip_ground) else 0
    for fl in range(start_fl, floors):
        cy = y_base + fl * fl_h + fl_h * 0.55
        y0 = max(y_base + 0.4, cy - wh * 0.5)
        y1 = min(y_top - 0.3, cy + wh * 0.5)
        if y1 - y0 < 0.45:
            continue
        for b in range(bays):
            cu = margin + (b + 0.5) * bay_w
            cxp = p0[0] + ux * cu
            czp = p0[1] + uz * cu
            tx, tz = ux * ww * 0.5, uz * ww * 0.5
            add_quad_world(scene,
                           (cxp - tx * 1.12 + nx * 0.025, y0 - 0.07, czp - tz * 1.12 + nz * 0.025),
                           (cxp + tx * 1.12 + nx * 0.025, y0 - 0.07, czp + tz * 1.12 + nz * 0.025),
                           (cxp + tx * 1.12 + nx * 0.025, y1 + 0.07, czp + tz * 1.12 + nz * 0.025),
                           (cxp - tx * 1.12 + nx * 0.025, y1 + 0.07, czp - tz * 1.12 + nz * 0.025),
                           frame_mat, uv_scale=2.0, expected_n=nxo)
            add_quad_world(scene,
                           (cxp - tx + nx * 0.045, y0, czp - tz + nz * 0.045),
                           (cxp + tx + nx * 0.045, y0, czp + tz + nz * 0.045),
                           (cxp + tx + nx * 0.045, y1, czp + tz + nz * 0.045),
                           (cxp - tx + nx * 0.045, y1, czp - tz + nz * 0.045),
                           "THA7WindowAtlasDE", uv_scale=1.7, expected_n=nxo, uv_rect=glass_uv)
            add_quad_world(scene,
                           (cxp - tx * 1.16 + nx * 0.02, y0 - 0.07, czp - tz * 1.16 + nz * 0.02),
                           (cxp + tx * 1.16 + nx * 0.02, y0 - 0.07, czp + tz * 1.16 + nz * 0.02),
                           (cxp + tx * 1.16 + nx * 0.10, y0 - 0.07, czp + tz * 1.16 + nz * 0.10),
                           (cxp - tx * 1.16 + nx * 0.10, y0 - 0.07, czp - tz * 1.16 + nz * 0.10),
                           frame_mat, uv_scale=2.0, expected_n=(nx * 0.3, 1.0, nz * 0.3))
    if shop:
        gh = min(fl_h + 0.35, 3.55)
        su0, su1 = margin * 0.7, L - margin * 0.7
        ya, yb = y_base + 0.08, y_base + gh - 0.55
        add_quad_world(scene,
                       (p0[0] + ux * su0 + nx * 0.06, ya, p0[1] + uz * su0 + nz * 0.06),
                       (p0[0] + ux * su1 + nx * 0.06, ya, p0[1] + uz * su1 + nz * 0.06),
                       (p0[0] + ux * su1 + nx * 0.06, yb, p0[1] + uz * su1 + nz * 0.06),
                       (p0[0] + ux * su0 + nx * 0.06, yb, p0[1] + uz * su0 + nz * 0.06),
                       "THA7WindowAtlasDE", uv_scale=2.2, expected_n=nxo, uv_rect=(0.06, 0.04, 0.94, 0.46))
        n_m = max(2, int(round((su1 - su0) / 2.2)))
        for k in range(n_m + 1):
            um = su0 + (su1 - su0) * k / n_m
            add_quad_world(scene,
                           (p0[0] + ux * (um - 0.05) + nx * 0.085, ya, p0[1] + uz * (um - 0.05) + nz * 0.085),
                           (p0[0] + ux * (um + 0.05) + nx * 0.085, ya, p0[1] + uz * (um + 0.05) + nz * 0.085),
                           (p0[0] + ux * (um + 0.05) + nx * 0.085, yb + 0.05, p0[1] + uz * (um + 0.05) + nz * 0.085),
                           (p0[0] + ux * (um - 0.05) + nx * 0.085, yb + 0.05, p0[1] + uz * (um - 0.05) + nz * 0.085),
                           "DarkMetalFrameDE", uv_scale=1.2, expected_n=nxo)
        add_quad_world(scene,
                       (p0[0] + ux * su0 + nx * 0.09, yb, p0[1] + uz * su0 + nz * 0.09),
                       (p0[0] + ux * su1 + nx * 0.09, yb, p0[1] + uz * su1 + nz * 0.09),
                       (p0[0] + ux * su1 + nx * 0.09, yb + 0.12, p0[1] + uz * su1 + nz * 0.09),
                       (p0[0] + ux * su0 + nx * 0.09, yb + 0.12, p0[1] + uz * su0 + nz * 0.09),
                       "DarkMetalFrameDE", uv_scale=1.2, expected_n=nxo)
        if shop_col is not None:
            aw_y = yb + 0.18
            mx0, mz0 = p0[0] + ux * (su0 + 0.2), p0[1] + uz * (su0 + 0.2)
            mx1, mz1 = p0[0] + ux * (su1 - 0.2), p0[1] + uz * (su1 - 0.2)
            aw_mat = shop_col if isinstance(shop_col, str) else "KvgRedDE"
            add_quad_world(scene, (mx0 + nx * 0.10, aw_y, mz0 + nz * 0.10), (mx1 + nx * 0.10, aw_y, mz1 + nz * 0.10),
                           (mx1 + nx * 1.0, aw_y - 0.42, mz1 + nz * 1.0), (mx0 + nx * 1.0, aw_y - 0.42, mz0 + nz * 1.0),
                           aw_mat, uv_scale=1.8, expected_n=(nx * 0.5, 1.0, nz * 0.5))
            add_quad_world(scene, (mx0 + nx * 1.0, aw_y - 0.42, mz0 + nz * 1.0), (mx1 + nx * 1.0, aw_y - 0.42, mz1 + nz * 1.0),
                           (mx1 + nx * 1.0, aw_y - 0.58, mz1 + nz * 1.0), (mx0 + nx * 1.0, aw_y - 0.58, mz0 + nz * 1.0),
                           aw_mat, uv_scale=1.8, expected_n=(nx, 0.0, nz))
        if shop_sign:
            s_mat = rmat(scene.mat_bank.make_shop_sign_tex(shop_sign, bg_rgb=(28, 34, 42), fg_rgb=(244, 242, 236)))
            fy0 = yb + 0.16
            fy1 = fy0 + 0.62
            add_quad_world(scene,
                           (p0[0] + ux * (su0 + 0.25) + nx * 0.11, fy0, p0[1] + uz * (su0 + 0.25) + nz * 0.11),
                           (p0[0] + ux * (su1 - 0.25) + nx * 0.11, fy0, p0[1] + uz * (su1 - 0.25) + nz * 0.11),
                           (p0[0] + ux * (su1 - 0.25) + nx * 0.11, fy1, p0[1] + uz * (su1 - 0.25) + nz * 0.11),
                           (p0[0] + ux * (su0 + 0.25) + nx * 0.11, fy1, p0[1] + uz * (su0 + 0.25) + nz * 0.11),
                           s_mat, uv_rect=(0.0, 0.0, 1.0, 1.0), expected_n=nxo)


# ==============================================================================
# Shared street furniture & native tree placement
# ==============================================================================

def place_props(scene, blk, props, trees, plaza_centers, seed_base=0, lamp_h=7.4):
    """props: list of (kind, x, z). trees: list of (x, z)."""
    # native trees
    count = 0
    for i, (tx, tz) in enumerate(trees):
        tx, tz = safe_spot(scene, tx, tz, pad=0.9, max_r=3.5)
        if scene.is_asphalt(tx, tz):
            continue
        if not (BBOX[0] + 2.5 <= tx <= BBOX[1] - 2.5 and BBOX[2] + 2.5 <= tz <= BBOX[3] - 2.5):
            continue
        sp = ("linden", "oak", "linden", "birch")[i % 4]
        sc = 0.92 + 0.04 * ((i * 3 + seed_base) % 5)
        count += 1
        scene.register_tree(f"ks005_{blk.lower()}_tree_{count:02d}", tx, tz, species=sp, scale=sc,
                            yaw_deg=(i * 53.0 + seed_base * 17.0) % 360.0, y_offset=-0.05)

    def face_yaw(px, pz):
        if not plaza_centers:
            return 0.0
        cx, cz = min(plaza_centers, key=lambda c: math.hypot(c[0] - px, c[1] - pz))
        return math.degrees(math.atan2(-(cx - px), cz - pz))

    pi = 0
    for kind, px, pz in props:
        pi += 1
        try:
            if kind == "bench":
                px2, pz2 = safe_spot(scene, px, pz, pad=1.15, max_r=6.0)
                if scene.is_asphalt(px2, pz2):
                    continue
                furniture_de.add_german_park_bench(scene, pos_xz=(px2, pz2), yaw=face_yaw(px2, pz2), length=1.80)
            elif kind == "planter":
                px2, pz2 = safe_spot(scene, px, pz, pad=0.95, max_r=6.0)
                if scene.is_asphalt(px2, pz2):
                    continue
                furniture_de.add_hex_concrete_planter(scene, pos_xz=(px2, pz2), yaw=(pi * 37.0) % 360.0,
                                                      with_shrub=True, seed=seed_base * 31 + pi)
            elif kind == "post":
                px2, pz2 = safe_spot(scene, px, pz, pad=0.6, max_r=4.0)
                if scene.is_asphalt(px2, pz2):
                    continue
                furniture_de.add_deutsche_post_box(scene, pos_xz=(px2, pz2), yaw=face_yaw(px2, pz2))
            elif kind == "recycling":
                px2, pz2 = safe_spot(scene, px, pz, pad=2.0, max_r=8.0)
                if scene.is_asphalt(px2, pz2):
                    continue
                furniture_de.add_glass_recycling_bank(scene, pos_xz=(px2, pz2), yaw=(pi * 53.0) % 180.0)
            elif kind == "lamp":
                add_simple_lamp(scene, px, pz, height=lamp_h)
            elif kind == "bollard":
                px2, pz2 = safe_spot(scene, px, pz, pad=0.45, max_r=4.0)
                if scene.is_asphalt(px2, pz2):
                    continue
                furniture_de.add_stvo_bollard(scene, pos_xz=(px2, pz2), yaw=0.0, style="drop_post")
            elif kind == "sign":
                code = ("Z205", "H", "Z274-30", "Z215")[pi % 4]
                add_stvo_safe(scene, px, pz, yaw=face_yaw(px, pz), code=code, height=2.30)
            elif kind == "cafe":
                px2, pz2 = safe_spot(scene, px, pz, pad=1.05, max_r=5.0)
                if scene.is_asphalt(px2, pz2):
                    continue
                add_cafe_set(scene, px2, pz2, yaw_deg=face_yaw(px2, pz2),
                             umb_mat="UmbrellaCreamDE" if (pi % 2 == 0) else "UmbrellaGreenDE", seats=2, with_umbrella=True)
            elif kind == "stall":
                px2, pz2 = safe_spot(scene, px, pz, pad=1.7, max_r=6.0)
                if scene.is_asphalt(px2, pz2):
                    continue
                add_market_stall(scene, px2, pz2, yaw_deg=face_yaw(px2, pz2) + 15.0, w=3.0, d=2.2,
                                 col_a="KvgRedDE" if (pi % 2 == 0) else "UmbrellaGreenDE", col_b="WhitePaintDE", idx=pi)
        except Exception as exc:
            print(f"  [warn] {kind} at ({px:.1f},{pz:.1f}) skipped: {exc}")
    return count


def add_tram_track(scene, pts, lift_bed=0.012, lift_rail=0.030, bed_w=2.6, gauge_half=0.72):
    fsb = scene.fsb
    bx0, bx1, bz0, bz1 = BBOX

    def clamp_pt(x, z):
        return (max(bx0 + 1.0, min(bx1 - 1.0, x)), max(bz0 + 1.0, min(bz1 - 1.0, z)))

    pts = [clamp_pt(x, z) for x, z in pts]
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx_1, bz_1 = pts[i + 1]
        L = math.hypot(bx_1 - ax, bz_1 - az)
        if L < 0.4:
            continue
        nseg = max(1, int(math.ceil(L / 2.6)))
        ux, uz = (bx_1 - ax) / L, (bz_1 - az) / L
        vx, vz = -uz, ux

        def P(px, pz, off, lift):
            x = px + vx * off
            z = pz + vz * off
            ry = float(fsb.surface_y(x, z, mode="road"))
            gy = float(fsb.hgt_at(x, z))
            return (x, max(ry, gy) + lift, z)

        for k in range(nseg):
            t0 = k / float(nseg)
            t1 = (k + 1) / float(nseg)
            x0 = ax + (bx_1 - ax) * t0
            z0 = az + (bz_1 - az) * t0
            x1 = ax + (bx_1 - ax) * t1
            z1 = az + (bz_1 - az) * t1
            b0 = P(x0, z0, -bed_w * 0.5, lift_bed)
            b1 = P(x1, z1, -bed_w * 0.5, lift_bed)
            b2 = P(x1, z1, bed_w * 0.5, lift_bed)
            b3 = P(x0, z0, bed_w * 0.5, lift_bed)
            add_quad_world(scene, b0, b1, b2, b3, "FS_DRIVABLE_TramCobbleBed", uv_scale=2.5, expected_n=(0, 1, 0))
            for r_off in (-gauge_half, gauge_half):
                r0 = P(x0, z0, r_off - 0.055, lift_rail)
                r1 = P(x1, z1, r_off - 0.055, lift_rail)
                r2 = P(x1, z1, r_off + 0.055, lift_rail)
                r3 = P(x0, z0, r_off + 0.055, lift_rail)
                add_quad_world(scene, r0, r1, r2, r3, "FS_DRIVABLE_TramRail", uv_scale=1.0, expected_n=(0, 1, 0))


def nearest_on_polyline(px, pz, poly):
    best = None
    bd = 1e18
    for i in range(len(poly) - 1):
        ax, az = poly[i]
        bx, bz = poly[i + 1]
        dx, dz = bx - ax, bz - az
        L2 = dx * dx + dz * dz or 1e-6
        t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / L2))
        qx, qz = ax + dx * t, az + dz * t
        d = math.hypot(px - qx, pz - qz)
        if d < bd:
            bd = d
            best = (qx, qz)
    return best


def add_catenary_mast(scene, mx, mz, target_pts, height=8.6, second_pts=None):
    fsb = scene.fsb
    gy = float(fsb.surface_y(mx, mz, mode="max_ground")) + 0.02
    # concrete footing plinth + steel pole with slight taper collar
    add_cyl_world(scene, mx, mz, gy - 0.35, gy + 0.52, 0.24, "ConcreteGreyDE", segs=8)
    add_cyl_world(scene, mx, mz, gy + 0.30, gy + 0.62, 0.30, "DarkMetalFrameDE", segs=8)
    add_cyl_world(scene, mx, mz, gy - 0.85, gy + height, 0.115, "GalvSteelDE", segs=10)
    add_cyl_world(scene, mx, mz, gy + height - 0.10, gy + height + 0.16, 0.14, "DarkMetalFrameDE", segs=8)

    def build_arm(tpts, y_drop_rail):
        tq = nearest_on_polyline(mx, mz, tpts)
        dx_a, dz_a = tq[0] - mx, tq[1] - mz
        la = math.hypot(dx_a, dz_a) or 1.0
        dx_a, dz_a = dx_a / la, dz_a / la
        arm_len = min(4.9, la)
        # KVG green/red band accent on pole
        yaw_a = math.degrees(math.atan2(dz_a, dx_a))
        # main horizontal cantilever tube
        add_oriented_box(scene, 0.5 * (mx + mx + dx_a * arm_len), 0.5 * (mz + mz + dz_a * arm_len), yaw_a,
                         -arm_len * 0.5, arm_len * 0.5, gy + height - 1.04, gy + height - 0.92, -0.055, 0.055,
                         "GalvSteelDE", 1.5, skip_bottom=True)
        # curved/raked upper stay from pole upper bracket down to arm tip (diagonal tension rod)
        pA = (mx + dx_a * 0.35, gy + height + 0.35, mz + dz_a * 0.35)
        pB = (mx + dx_a * (arm_len - 0.55), gy + height - 0.88, mz + dz_a * (arm_len - 0.55))
        # quad ribbon along diagonal
        side_x, side_z = -dz_a * 0.045, dx_a * 0.045
        add_quad_world(scene, (pA[0] - side_x, pA[1], pA[2] - side_z), (pA[0] + side_x, pA[1], pA[2] + side_z),
                       (pB[0] + side_x, pB[1], pB[2] + side_z), (pB[0] - side_x, pB[1], pB[2] - side_z),
                       "GalvSteelDE", uv_scale=1.5, expected_n=(dx_a * 0.2, 0.9, dz_a * 0.2))
        add_quad_world(scene, (pA[0] - side_x, pA[1] - 0.06, pA[2] - side_z), (pA[0] + side_x, pA[1] - 0.06, pA[2] + side_z),
                       (pB[0] + side_x, pB[1] - 0.06, pB[2] + side_z), (pB[0] - side_x, pB[1] - 0.06, pB[2] - side_z),
                       "GalvSteelDE", uv_scale=1.5, expected_n=(0, -1, 0))
        # connector bracket at pole top
        add_box_world(scene, mx - 0.16, mx + 0.16, gy + height - 0.55, gy + height + 0.42, mz - 0.16, mz + 0.16,
                      "DarkMetalFrameDE", 1.8, skip_bottom=True)
        # insulator strings at pole & near arm tip
        for (tt, yy) in ((0.30, height - 0.25), (arm_len - 0.45, height - 0.25)):
            ix_, iz_ = mx + dx_a * tt, mz + dz_a * tt
            add_cyl_world(scene, ix_, iz_, gy + yy - 0.22, gy + yy + 0.22, 0.085, "WhitePaintDE", segs=8)
            add_cyl_world(scene, ix_, iz_, gy + yy - 0.32, gy + yy - 0.22, 0.11, "DarkMetalFrameDE", segs=8)
        # registration arm (short steady arm clamping contact wire) + vertical dropper
        x1m, z1m = mx + dx_a * arm_len, mz + dz_a * arm_len
        add_cyl_world(scene, x1m, z1m, gy + y_drop_rail, gy + height - 1.0, 0.042, "CatenaryWireDE", segs=6, cap_top=False)
        add_oriented_box(scene, mx + dx_a * (arm_len - 0.9), mz + dz_a * (arm_len - 0.9), yaw_a,
                         0.0, 1.0, gy + height - 0.96, gy + height - 0.88, -0.03, 0.03, "GalvSteelDE", 1.4, skip_bottom=True)
        return (x1m, z1m)

    tip = build_arm(target_pts, 5.80)
    if second_pts is not None:
        build_arm(second_pts, 5.80)
    return (mx, mz)


def add_cross_span(scene, m1, m2, height=8.05):
    """Overhead cross-span wire between opposite catenary masts with droppers."""
    fsb = scene.fsb
    y1 = float(fsb.surface_y(m1[0], m1[1], mode="max_ground")) + height
    y2 = float(fsb.surface_y(m2[0], m2[1], mode="max_ground")) + height
    add_wire_between(scene, m1, m2, y1, y2, thick=0.028)


def add_wire_polyline(scene, pts, h_above=5.86):
    fsb = scene.fsb
    bx0, bx1, bz0, bz1 = BBOX

    def clamp_pt(x, z):
        return (max(bx0 + 1.0, min(bx1 - 1.0, x)), max(bz0 + 1.0, min(bz1 - 1.0, z)))

    pts = [clamp_pt(x, z) for x, z in pts]
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx_1, bz_1 = pts[i + 1]
        ya = float(fsb.surface_y(ax, az, mode="max_ground")) + h_above
        yb = float(fsb.surface_y(bx_1, bz_1, mode="max_ground")) + h_above
        dxw, dzw = bx_1 - ax, bz_1 - az
        Lw = math.hypot(dxw, dzw) or 1.0
        vxw, vzw = -dzw / Lw * 0.032, dxw / Lw * 0.032
        add_quad_world(scene, (ax, ya - 0.032, az), (bx_1, yb - 0.032, bz_1),
                       (bx_1, yb + 0.032, bz_1), (ax, ya + 0.032, az),
                       "CatenaryWireDE", uv_scale=2.0, expected_n=(vxw, 0, vzw))
        add_quad_world(scene, (ax, ya - 0.032, az), (ax, ya + 0.032, az),
                       (bx_1, yb + 0.032, bz_1), (bx_1, yb - 0.032, bz_1),
                       "CatenaryWireDE", uv_scale=2.0, expected_n=(0, 0, 1))


# ==============================================================================
# GLB 1: Martinskirche, Martinsplatz & SW Blocks
# ==============================================================================

def build_martinskirche(gt, non_hero):
    scene = MapScene("ks005_martinskirche", tiles=TILES, anchor_xz=(6935.0, -7200.0), radius=260.0)
    register_custom_materials(scene)
    fsb = scene.fsb

    # ---- Bespoke Martinskirche (Gothic hall church, twin west towers, green copper spires) ----
    # West front datum ~156.9m (N tower), east choir ~153.4m; buried plinths below 151.0m.
    y_sk = 150.9
    y_w = 157.2          # nave wall plinth top
    y_eave = 170.4       # nave eaves
    y_ridge = 181.6      # nave steep slate roof ridge
    cx_n, cz_n = 6941.0, -7222.7
    L_n, W_n = 45.2, 13.0

    # 1. Nave body
    add_oriented_prism(scene, cx_n, cz_n, L_n, W_n, 0.0, y_sk, y_w, "SandstoneDarkDE", uv_scale=3.0, cap=False)
    add_oriented_prism(scene, cx_n, cz_n, L_n, W_n, 0.0, y_w, y_eave - 1.5, "SandstoneWarmDE", uv_scale=3.0, cap=False)
    add_oriented_prism(scene, cx_n, cz_n, L_n, W_n, 0.0, y_eave - 1.5, y_eave, "SandstoneLightDE", uv_scale=2.8, cap=False)
    # Cornice band
    add_oriented_prism(scene, cx_n, cz_n, L_n + 0.5, W_n + 0.5, 0.0, y_eave - 0.35, y_eave + 0.30, "StoneCorniceLightDE", uv_scale=2.4, cap=False)
    # Steep slate gable roof
    add_gable_roof(scene, cx_n, cz_n, L_n, W_n, 0.0, y_eave + 0.15, y_ridge, "SlateDarkDE", gable_mat="SandstoneWarmDE", overhang=0.45, uv_scale=3.4)
    # ridge cresting / roof dormers (small stone gabled dormers along both slopes)
    for dxd in (-14.0, -7.0, 0.0, 7.0, 13.0):
        for sgn in (-1.0, 1.0):
            dz_s = cz_n + sgn * (W_n * 0.25)
            add_box_world(scene, cx_n + dxd - 0.8, cx_n + dxd + 0.8, y_eave + 2.6, y_eave + 4.6, dz_s - 0.7, dz_s + 0.7, "SlateDarkDE", 2.0)
            add_tri_world(scene, (cx_n + dxd - 0.95, y_eave + 4.6, dz_s + sgn * 0.75),
                          (cx_n + dxd + 0.95, y_eave + 4.6, dz_s + sgn * 0.75),
                          (cx_n + dxd, y_eave + 5.5, dz_s + sgn * 0.75),
                          "StoneCorniceLightDE", (0.0, 0.3, sgn), uv_scale=1.6)
    # Roof ridge metal finials
    for dxf in (-16.0, -8.0, 0.0, 8.0, 16.0):
        add_cyl_world(scene, cx_n + dxf, cz_n, y_ridge - 0.2, y_ridge + 1.1, 0.07, "CopperGreenDE", segs=6)

    # 2. Buttresses & tall pointed Gothic windows on nave N/S walls
    for sgn in (-1.0, 1.0):
        wz_wall = cz_n + sgn * (W_n * 0.5)
        nz_dir = sgn
        # deep stepped buttresses (two-stage clasping profile)
        for bx in (6920.5, 6927.5, 6934.5, 6941.5, 6948.5, 6955.5, 6960.0):
            add_buttress(scene, bx, wz_wall, 0.0, nz_dir, y_sk + 0.8, y_eave + 0.25, width=1.02, depth=1.12)
            add_buttress(scene, bx, wz_wall + nz_dir * 0.55, 0.0, nz_dir, y_sk + 0.8, y_w + 13.4, width=0.62, depth=0.86)
        # tall late-Gothic twin-light tracery lancets + upper clere-story lancet
        for bx in (6924.0, 6931.0, 6938.0, 6945.0, 6952.0, 6958.0):
            wx_t = wz_wall + nz_dir * 0.03
            add_gothic_window(scene, bx - 0.80, y_w + 1.55, wx_t, 0.0, nz_dir, 1.34, 8.1)
            add_gothic_window(scene, bx + 0.80, y_w + 1.55, wx_t, 0.0, nz_dir, 1.34, 8.1)
            # central stone tracery mullion
            add_quad_world(scene, (bx - 0.115, y_w + 1.65, wx_t + nz_dir * 0.05), (bx + 0.115, y_w + 1.65, wx_t + nz_dir * 0.05),
                           (bx + 0.115, y_w + 9.0, wx_t + nz_dir * 0.05), (bx - 0.115, y_w + 9.0, wx_t + nz_dir * 0.05),
                           "StoneCorniceLightDE", uv_scale=1.2, expected_n=(0.0, 0.0, nz_dir))
            add_gothic_window(scene, bx, y_w + 10.2, wx_t, 0.0, nz_dir, 1.85, 2.85)
    # slate ridge cresting + metal fleurons along nave ridge
    add_box_world(scene, cx_n - L_n * 0.5 + 0.6, cx_n + L_n * 0.5 - 0.6, y_ridge - 0.08, y_ridge + 0.30, cz_n - 0.13, cz_n + 0.13,
                  "SlateDarkDE", 2.4, skip_bottom=True)

    # 3. Choir box (east of nave) + polygonal apse + conical slate roof
    cx_c, cz_c = 6965.4, -7222.6
    add_oriented_prism(scene, cx_c, cz_c, 7.6, 11.4, 0.0, y_sk, y_eave - 1.2, "SandstoneWarmDE", uv_scale=3.0, cap=False)
    add_oriented_prism(scene, cx_c, cz_c, 7.9, 11.7, 0.0, y_eave - 1.2, y_eave + 0.1, "SandstoneLightDE", uv_scale=2.8, cap=False)
    # Choir roof (lower gable aligned N-S)
    add_gable_roof(scene, cx_c, cz_c, 7.8, 11.6, 90.0, y_eave + 0.1, y_ridge - 4.5, "SlateDarkDE", gable_mat="SandstoneWarmDE", overhang=0.4, uv_scale=3.2)
    # polygonal apse (5/8 octagon, center 6969.2,-7222.5, r=4.3)
    ap_cx, ap_cz, ap_r = 6968.6, -7222.5, 4.3
    ap_segs = 8
    y_ap_eave = y_eave - 2.2
    for k in range(ap_segs):
        a0 = 2 * math.pi * k / ap_segs
        a1 = 2 * math.pi * (k + 1) / ap_segs
        x0, z0 = ap_cx + ap_r * math.cos(a0), ap_cz + ap_r * math.sin(a0)
        x1, z1 = ap_cx + ap_r * math.cos(a1), ap_cz + ap_r * math.sin(a1)
        am = 0.5 * (a0 + a1)
        add_quad_world(scene, (x0, y_sk, z0), (x1, y_sk, z1), (x1, y_ap_eave, z1), (x0, y_ap_eave, z0),
                       "SandstoneWarmDE", uv_scale=2.8, expected_n=(math.cos(am), 0.0, math.sin(am)))
        # apse conical slate roof
        add_tri_world(scene, (x0, y_ap_eave, z0), (x1, y_ap_eave, z1), (ap_cx, y_ap_eave + 8.6, ap_cz),
                      "SlateDarkDE", (math.cos(am), 0.6, math.sin(am)), uv_scale=3.0)
        # tall apse lancet window
        wmx, wmz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        add_gothic_window(scene, wmx, y_w + 4.0, wmz, math.cos(am), math.sin(am), 1.5, 6.4)
        # apse buttress
        add_buttress(scene, wmx, wmz, math.cos(am), math.sin(am), y_sk + 0.8, y_ap_eave - 0.3, width=0.55, depth=0.55)

    # 4. South sacristy (14x4.2) with sloping slate roof
    add_oriented_prism(scene, 6940.0, -7231.2, 13.6, 4.2, 0.0, y_sk, y_w + 1.8, "SandstoneDarkDE", uv_scale=2.8, cap=False)
    add_oriented_prism(scene, 6940.0, -7231.2, 13.6, 4.2, 0.0, y_w + 1.8, y_w + 6.6, "SandstoneWarmDE", uv_scale=2.8, cap=False)
    add_gable_roof(scene, 6940.0, -7231.2, 13.6, 4.4, 0.0, y_w + 6.6, y_w + 10.2, "SlateDarkDE", gable_mat="SandstoneWarmDE", overhang=0.3, uv_scale=3.0)
    for bx in (6935.0, 6940.0, 6945.0):
        add_gothic_window(scene, bx, y_w + 2.0, -7233.3, 0.0, -1.0, 1.7, 4.3)

    # 5. Twin West Towers (N tower 6912.0,-7215.5 and S tower 6912.0,-7230.0; 8.4x8.4 each)
    y_tw_base = 155.4
    y_tw_top = 188.6
    y_tw_corn = 190.2
    for (tw_x, tw_z, tag) in ((6912.0, -7215.3, "n"), (6912.0, -7229.9, "s")):
        # shaft lower sandstone block
        add_box_world(scene, tw_x - 4.2, tw_x + 4.2, y_sk, y_tw_base + 6.0, tw_z - 4.2, tw_z + 4.2, "SandstoneDarkDE", 3.0, skip_bottom=True)
        add_box_world(scene, tw_x - 4.2, tw_x + 4.2, y_tw_base + 6.0, y_tw_top, tw_z - 4.2, tw_z + 4.2, "SandstoneWarmDE", 3.0, skip_bottom=True)
        # vertical corner buttresses / clasping pilasters
        for sx in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                add_box_world(scene, tw_x + sx * 4.2 - 0.65, tw_x + sx * 4.2 + 0.65, y_sk, y_tw_top - 3.0,
                              tw_z + sz * 4.2 - 0.65, tw_z + sz * 4.2 + 0.65, "SandstoneLightDE", 2.4, skip_bottom=True)
        # string courses
        for y_sc in (y_tw_base + 6.2, y_tw_base + 16.2, y_tw_base + 26.2, y_tw_top - 2.2):
            add_box_world(scene, tw_x - 4.42, tw_x + 4.42, y_sc - 0.24, y_sc + 0.24, tw_z - 4.42, tw_z + 4.42,
                          "StoneCorniceLightDE", 2.2, skip_bottom=True)
        # two-tier pointed blind arcade bands (colonnettes + dark arched recesses) on shaft faces
        for (fx_, fz_, fnx, fnz) in (
            (tw_x, tw_z + 4.2, 0.0, 1.0), (tw_x, tw_z - 4.2, 0.0, -1.0),
            (tw_x + 4.2, tw_z, 1.0, 0.0), (tw_x - 4.2, tw_z, -1.0, 0.0),
        ):
            add_tower_blind_arcade(scene, fx_, fz_, fnx, fnz, y_tw_base + 0.9, y_tw_top - 15.5, 6.4, n_arches=3,
                                   mat_dark="SandstoneDarkDE", mat_light="SandstoneLightDE", trim_mat="StoneCorniceLightDE")
        # four faces: pointed Gothic windows (upper) + bell openings in belfry stage
        faces = [
            ((tw_x - 4.2, tw_z + 4.2), (tw_x + 4.2, tw_z + 4.2), (0, 1)),    # S
            ((tw_x + 4.2, tw_z - 4.2), (tw_x - 4.2, tw_z - 4.2), (0, -1)),   # N
            ((tw_x + 4.2, tw_z + 4.2), (tw_x + 4.2, tw_z - 4.2), (1, 0)),    # E
            ((tw_x - 4.2, tw_z - 4.2), (tw_x - 4.2, tw_z + 4.2), (-1, 0)),   # W
        ]
        for (a0, a1, (nx, nz)) in faces:
            mx, mz = 0.5 * (a0[0] + a1[0]), 0.5 * (a0[1] + a1[1])
            # lower tall window, mid window, upper twin belfry openings (dark louvre glass)
            add_gothic_window(scene, mx, y_tw_base + 11.4, mz, nx, nz, 2.1, 7.4)
            add_gothic_window(scene, mx, y_tw_base + 19.6, mz, nx, nz, 1.95, 6.0)
            for off in (-1.15, 1.15):
                tx_, tz_ = -nz, nx
                add_gothic_window(scene, mx + tx_ * off, y_tw_base + 27.6, mz + tz_ * off, nx, nz, 1.15, 4.8,
                                  uv_pane=(0.55, 0.04, 0.94, 0.46))
        # projecting cornice + parapet
        add_box_world(scene, tw_x - 4.75, tw_x + 4.75, y_tw_corn - 0.8, y_tw_corn, tw_z - 4.75, tw_z + 4.75, "StoneCorniceLightDE", 2.5, skip_bottom=True)
        add_box_world(scene, tw_x - 4.35, tw_x + 4.35, y_tw_corn, y_tw_corn + 1.9, tw_z - 4.35, tw_z + 4.35, "SandstoneLightDE", 2.4, skip_bottom=True)
        # 4 corner pinnacles at tower top
        for sx in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                px, pz = tw_x + sx * 4.0, tw_z + sz * 4.0
                add_cyl_world(scene, px, pz, y_tw_corn + 1.4, y_tw_corn + 4.2, 0.50, "StoneCorniceLightDE", segs=6)
                add_cone_world(scene, px, pz, y_tw_corn + 4.2, y_tw_corn + 7.4, 0.55, 0.05, "CopperGreenDE", segs=6, uv_scale=2.0)
        # Octagonal belfry lantern (y 191.0 -> 195.2) with arched openings
        y_l0 = y_tw_corn + 1.6
        y_l1 = y_l0 + 4.4
        add_cone_world(scene, tw_x, tw_z, y_l0, y_l1, 3.35, 3.20, "SandstoneLightDE", segs=8, uv_scale=2.4, cap_top=True)
        for ang_d in (0, 45, 90, 135, 180, 225, 270, 315):
            ar = math.radians(ang_d)
            outx, outz = math.cos(ar), math.sin(ar)
            tx_, tz_ = -outz, outx
            bx_p = tw_x + outx * 3.24
            bz_p = tw_z + outz * 3.24
            add_quad_world(scene,
                           (bx_p - tx_ * 0.55, y_l0 + 1.0, bz_p - tz_ * 0.55),
                           (bx_p + tx_ * 0.55, y_l0 + 1.0, bz_p + tz_ * 0.55),
                           (bx_p + tx_ * 0.55, y_l1 - 0.6, bz_p + tz_ * 0.55),
                           (bx_p - tx_ * 0.55, y_l1 - 0.6, bz_p - tz_ * 0.55),
                           "THA7WindowAtlasDE", uv_scale=2.0, expected_n=(outx, 0, outz), uv_rect=(0.10, 0.50, 0.40, 0.96))
        # lantern cornice ring
        add_cone_world(scene, tw_x, tw_z, y_l1, y_l1 + 0.45, 3.65, 3.75, "StoneCorniceLightDE", segs=8, uv_scale=2.0, cap_top=True)
        # Tall octagonal green copper spire (y 195.65 -> 207.5, ~12m) + collar rings + finial + cross
        y_sp0 = y_l1 + 0.45
        y_sp1 = y_sp0 + 11.6
        add_cone_world(scene, tw_x, tw_z, y_sp0, y_sp0 + 2.4, 3.40, 2.95, "CopperGreenDE", segs=8, uv_scale=2.2, cap_top=False)
        add_cone_world(scene, tw_x, tw_z, y_sp0 + 2.4, y_sp0 + 7.4, 2.95, 1.15, "CopperGreenDE", segs=8, uv_scale=2.2, cap_top=False)
        add_cone_world(scene, tw_x, tw_z, y_sp0 + 7.4, y_sp1, 1.15, 0.06, "CopperGreenDE", segs=8, uv_scale=2.0, cap_top=True)
        # decorative collar rings
        for yy, rr in ((y_sp0 + 0.5, 3.50), (y_sp0 + 2.4, 3.02), (y_sp0 + 4.6, 2.25), (y_sp0 + 7.4, 1.22)):
            add_cone_world(scene, tw_x, tw_z, yy, yy + 0.26, rr + 0.06, rr + 0.02, "CopperGreenDE", segs=8, uv_scale=1.8, cap_top=False)
        # finial ball + cross
        add_cyl_world(scene, tw_x, tw_z, y_sp1 - 0.1, y_sp1 + 0.9, 0.16, "CopperGreenDE", segs=8)
        add_cyl_world(scene, tw_x, tw_z, y_sp1 + 0.9, y_sp1 + 3.2, 0.06, "GoldInciseDE", segs=6)
        add_box_world(scene, tw_x - 0.55, tw_x + 0.55, y_sp1 + 2.15, y_sp1 + 2.38, tw_z - 0.07, tw_z + 0.07, "GoldInciseDE", 1.0, skip_bottom=True)
        # small lancet clocks/louvres on W faces
        add_clock_face(scene, tw_x - 4.2, y_tw_base + 17.0, tw_z, -1.0, 0.0, r=1.05)

    # west link between towers (8.4 x 6.8) - lower gable narthex with main portal
    cx_l, cz_l = 6915.4, -7222.6
    add_oriented_prism(scene, cx_l, cz_l, 8.0, 6.9, 0.0, y_sk, y_w + 4.0, "SandstoneDarkDE", uv_scale=3.0, cap=False)
    add_oriented_prism(scene, cx_l, cz_l, 8.0, 6.9, 0.0, y_w + 4.0, y_w + 15.0, "SandstoneWarmDE", uv_scale=3.0, cap=False)
    add_gable_roof(scene, cx_l, cz_l, 8.0, 7.0, 90.0, y_w + 15.0, y_w + 20.0, "SlateDarkDE", gable_mat="SandstoneWarmDE", overhang=0.3, uv_scale=3.0)
    # Main west portal: multi-order recessed pointed Gothic portal with trumeau, tympanum, steps & wimperg
    add_gothic_portal(scene, 6911.30, -7222.6, -1.0, 0.0, base_y=y_w + 0.10, hw=1.42, door_h=3.75, apex_h=6.1,
                      stone_mat="SandstoneLightDE", trim_mat="StoneCorniceLightDE", steps=3, with_wimperg=True)
    # Rose window high in gable field above the wimperg apex (clear vertical spacing: wimperg apex ~ y_w+12.2, rose center y_w+15.65, fascia y_w+18.45)
    add_clock_face(scene, 6911.35, y_w + 15.65, -7222.6, -1.0, 0.0, r=1.12)
    add_box_world(scene, 6911.14, 6911.34, y_w + 14.12, y_w + 14.38, -7224.1, -7221.1, "StoneCorniceLightDE", 1.8, skip_bottom=True)
    add_box_world(scene, 6911.14, 6911.34, y_w + 16.92, y_w + 17.18, -7224.1, -7221.1, "StoneCorniceLightDE", 1.8, skip_bottom=True)
    add_shop_fascia(scene, 6910.95, y_w + 18.45, -7222.6, -1.0, 0.0, 4.6, 0.56, "SignMartinskircheDE", depth=0.12)

    # ground skirt strip around church to eliminate any gaps on sloped terrain (extra buried plinth)
    # Collision boxes (asphalt-free, conservative)
    scene.register_collision_box("martinskirche_nave", "building", cx_n, cz_n, L_n, W_n, 0.0, y_sk, 31.0,
                                 footprint_xz=orect_corners(cx_n, cz_n, L_n, W_n, 0.0))
    scene.register_collision_box("martinskirche_choir", "building", cx_c, cz_c, 7.6, 11.4, 0.0, y_sk, 27.0,
                                 footprint_xz=orect_corners(cx_c, cz_c, 7.6, 11.4, 0.0))
    scene.register_collision_box("martinskirche_apse", "building", ap_cx, ap_cz, 8.0, 8.0, 0.0, y_sk, 24.0)
    scene.register_collision_box("martinskirche_sacristy", "building", 6940.0, -7231.2, 13.6, 4.2, 0.0, y_sk, 14.0,
                                 footprint_xz=orect_corners(6940.0, -7231.2, 13.6, 4.2, 0.0))
    scene.register_collision_box("martinskirche_tower_n", "building", 6912.0, -7215.3, 8.6, 8.6, 0.0, y_sk, 56.0,
                                 footprint_xz=orect_corners(6912.0, -7215.3, 8.6, 8.6, 0.0))
    scene.register_collision_box("martinskirche_tower_s", "building", 6912.0, -7229.9, 8.6, 8.6, 0.0, y_sk, 56.0,
                                 footprint_xz=orect_corners(6912.0, -7229.9, 8.6, 8.6, 0.0))
    scene.register_collision_box("martinskirche_link", "building", cx_l, cz_l, 8.0, 6.9, 0.0, y_sk, 26.0,
                                 footprint_xz=orect_corners(cx_l, cz_l, 8.0, 6.9, 0.0))

    # ---- Martinsplatz cobble paving + curbs ----
    martins_poly = [(6906.0, -7188.5), (6934.0, -7184.0), (6940.0, -7171.5), (6912.0, -7169.5), (6903.0, -7181.0)]
    add_poly_paving(scene, martins_poly, mats=("cobble_blue_de", "granite_de", "block_warm_de"), cell=2.2, lift=0.030, seed=3)
    # secondary apron north of church toward Martinsplatz
    apron_poly = [(6906.0, -7202.0), (6906.0, -7190.5), (6936.0, -7186.5), (6936.0, -7198.0)]
    add_poly_paving(scene, apron_poly, mats=("cobble_cool_de", "granite_de"), cell=2.2, lift=0.028, seed=5)
    # forecourt apron between twin towers and portal (stops at portal steps)
    fore_poly = [(6906.2, -7227.8), (6906.2, -7217.4), (6910.6, -7219.4), (6910.6, -7225.8)]
    add_poly_paving(scene, fore_poly, mats=("cobble_blue_de", "granite_de"), cell=1.6, lift=0.030, seed=6)
    for pts in (
        [(6905.0, -7190.0), (6925.0, -7186.0), (6940.0, -7172.0)],
    ):
        try:
            scene.add_curb_ribbon(pts, curb_h=0.12, width=0.19, skirt_depth=0.32, style="granite_de", guard_asphalt=True)
        except Exception as exc:
            print("  [warn] curb skipped:", exc)

    # ---- Props & native trees (validated lists) ----
    props_A = [
        ("bench", 6910, -7180), ("bench", 6925, -7178), ("bench", 6907, -7207), ("bench", 6930, -7175), ("bench", 6941, -7178),
        ("planter", 6909, -7184), ("planter", 6935, -7176), ("planter", 6906, -7202), ("planter", 6915, -7182), ("planter", 6928, -7182), ("planter", 6936, -7184),
        ("post", 6912, -7182), ("recycling", 6909, -7204),
        ("lamp", 6902, -7178), ("lamp", 6932, -7182), ("lamp", 6950, -7172),
        ("bollard", 6904, -7192), ("bollard", 6908, -7188), ("bollard", 6922, -7182), ("bollard", 6930, -7178), ("bollard", 6938, -7171), ("bollard", 6910, -7174),
        ("sign", 6905, -7189), ("sign", 6928, -7186), ("sign", 6939, -7172),
    ]
    trees_A = [(6920, -7188), (6915, -7175), (6925, -7183), (6938, -7180), (6945, -7255), (6952, -7165),
               (6925, -7165), (6942, -7198), (6995, -7160)]
    place_props(scene, "A", props_A, trees_A, [(6922.0, -7180.0), (6930.0, -7176.0)], seed_base=1)
    # hedge along Martinsplatz north rim
    add_hedge_safe(scene, [(6909.5, -7188.8), (6924.0, -7186.2), (6935.5, -7181.5)], height=1.0, width=0.75, seed=11)

    # ---- Regular LoD2 buildings in Block A ----
    regs = [b for b in non_hero if blk_of(b["cx"], b["cz"]) == "A"]
    for bi, b in enumerate(regs):
        add_safe_lod2(scene, b, gt["bbox"], idx=bi + 1)
    sanitize_collisions(scene)

    out_glb = os.path.join(LANDMARKS_DIR, "ks005_martinskirche.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks005_martinskirche_manifest.json")
    ok, rep = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB1 martinskirche] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} errors={rep['errors'][:5]}")
    return {"scene": scene, "rep": rep, "glb": out_glb, "id": "ks005_martinskirche", "name": "KS-005 Martinskirche & Martinsplatz"}


# ==============================================================================
# GLB 2: Regionalhaus Adolph Kolping & West Altstadt Blocks
# ==============================================================================

def build_kolping_west(gt, non_hero):
    scene = MapScene("ks005_kolping_west", tiles=TILES, anchor_xz=(6950.0, -7070.0), radius=260.0)
    register_custom_materials(scene)

    # Regionalhaus Adolph Kolping: 3-piece moden office complex, h=23.1m, terrain 153.9..156.3
    # Deep plinth to 151.8m
    y_sk = 151.6
    y_top = 172.8      # 153.9 + 18.9? LoD2 roof_z=176.79; wait: h 23.1 from gz 153.69 -> 176.8.
    # Use four-fifths as main wall + recessed penthouse to match 23.1m height above low side
    y_cor = 172.6
    y_pent = 176.6
    pieces = [
        (6956.0, -7112.0, 47.96, 16.96, -65.09, 1),
        (6968.0, -7121.0, 28.07, 15.02, 15.08, 2),
        (6950.0, -7094.0, 20.03, 13.01, -54.96, 3),
    ]
    for (pcx, pcz, pL, pW, pyaw, pidx) in pieces:
        Ls, Ws = pL * 0.97, pW * 0.97
        add_oriented_prism(scene, pcx, pcz, Ls, Ws, pyaw, y_sk, 155.4, "plinth_dark_de", uv_scale=3.2, cap=False)
        add_oriented_prism(scene, pcx, pcz, Ls, Ws, pyaw, 155.4, y_cor - 0.8, "TravertineCreamDE", uv_scale=3.2, cap=False)
        add_oriented_prism(scene, pcx, pcz, Ls + 0.3, Ws + 0.3, pyaw, y_cor - 0.8, y_cor, "StoneCorniceLightDE", uv_scale=2.4, cap=True)
        # recessed penthouse/attic slab on top (setback 2.2m)
        add_oriented_prism(scene, pcx, pcz, Ls - 5.0, Ws - 5.0, pyaw, y_cor, y_pent, "plaster_grey_de", uv_scale=3.2, cap=True, cap_mat="RoofDarkMembraneDE")
        # ribbon glazing bands (6 floors) on all 4 edges
        c = orect_corners(pcx, pcz, Ls + 0.12, Ws + 0.12, pyaw)
        bands = [(156.6, 158.7), (159.6, 161.7), (162.6, 164.7), (165.6, 167.7), (168.6, 170.5)]
        add_ribbon_glass_edges(scene, c, bands, offset=0.05, uv_pane=(0.08, 0.50, 0.92, 0.96))
        # ground floor shop band + vertical concrete piers every ~5m on long edges
        c_pier = orect_corners(pcx, pcz, Ls + 0.30, Ws + 0.30, pyaw)
        for ei in range(4):
            p0, p1 = c_pier[ei], c_pier[(ei + 1) % 4]
            Le = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            if Le < 8.0:
                continue
            nbay = max(2, int(round(Le / 6.5)))
            ux, uz = (p1[0] - p0[0]) / Le, (p1[1] - p0[1]) / Le
            nx, nz = uz, -ux
            yaw_e = math.degrees(math.atan2(uz, ux))
            for k in range(nbay + 1):
                t = k / float(nbay)
                add_oriented_box(scene, p0[0] + ux * Le * t + nx * 0.20, p0[1] + uz * Le * t + nz * 0.20,
                                 yaw_e, -0.28, 0.28, 155.4, y_cor - 0.8, -0.22, 0.22, "TravertineCreamDE", 2.0, skip_bottom=True)
        # ground floor glazed shopfront segments
        add_ribbon_glass_edges(scene, c, [(156.2, 159.2)], offset=0.10, uv_pane=(0.06, 0.04, 0.94, 0.46))
        # rooftop AC units on penthouse
        add_flat_roof_hvac(scene, pcx - Ls * 0.30, pcx + Ls * 0.30, pcz - Ws * 0.30, pcz + Ws * 0.30, y_pent + 0.05, seed=5000 + pidx, n_units=2)

    # blue corporate sign on SE-facing main wing edge (Wing 2 face facing SE toward Altstadt street)
    # Face along rect 2 edge toward +u: find edge midpoint of second piece facing east/south
    c2 = orect_corners(6968.0, -7121.0, 28.07 * 0.97, 15.02 * 0.97, 15.08)
    mid = (0.5 * (c2[1][0] + c2[2][0]), 0.5 * (c2[1][1] + c2[2][1]))
    ex, ez = c2[1][0] - c2[0][0], c2[1][1] - c2[0][1]
    el = math.hypot(ex, ez) or 1.0
    nx, nz = ez / el, -ex / el
    # ensure face outward (away from centroid 6968,-7121)
    if (mid[0] - 6968.0) * nx + (mid[1] + 7121.0) * nz < 0:
        nx, nz = -nx, -nz
    add_shop_fascia(scene, mid[0] + nx * 0.35, y_cor - 2.2, mid[1] + nz * 0.35, nx, nz, 8.5, 1.35, "SignKolpingDE", depth=0.20)

    scene.register_collision_box("kolping_w1", "building", 6956.0, -7112.0, 46.5, 16.4, -65.09, y_sk, 23.0)
    scene.register_collision_box("kolping_w2", "building", 6968.0, -7121.0, 27.2, 14.6, 15.08, y_sk, 23.0)
    scene.register_collision_box("kolping_w3", "building", 6950.0, -7094.0, 19.4, 12.6, -54.96, y_sk, 23.0)

    # Curb B
    try:
        scene.add_curb_ribbon([(6975.0, -7050.0), (6990.0, -7075.0)], curb_h=0.12, width=0.19, skirt_depth=0.32, style="granite_de", guard_asphalt=True)
    except Exception as exc:
        print("  [warn] curb B skipped:", exc)

    props_B = [
        ("bench", 6968, -7045), ("planter", 6970, -7048), ("planter", 7008, -7116), ("planter", 6985, -7068),
        ("lamp", 6980, -7060), ("bollard", 6978, -7052), ("sign", 6976, -7051),
    ]
    trees_B = [(6990, -7085), (7010, -7120), (6975, -7050), (6950, -7045), (6965, -7080), (6915, -7120),
               (6985, -7010), (6980, -7140)]
    place_props(scene, "B", props_B, trees_B, [(6975.0, -7050.0), (6990.0, -7065.0)], seed_base=2)

    regs = [b for b in non_hero if blk_of(b["cx"], b["cz"]) == "B"]
    for bi, b in enumerate(regs):
        add_safe_lod2(scene, b, gt["bbox"], idx=bi + 20)
    sanitize_collisions(scene)

    out_glb = os.path.join(LANDMARKS_DIR, "ks005_kolping_west.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks005_kolping_west_manifest.json")
    ok, rep = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB2 kolping] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} errors={rep['errors'][:5]}")
    return {"scene": scene, "rep": rep, "glb": out_glb, "id": "ks005_kolping_west", "name": "KS-005 Regionalhaus Adolph Kolping & West Altstadt"}


# ==============================================================================
# GLB 3: Bruederkirche, Kapitelsaal & North Blocks
# ==============================================================================

def build_bruederkirche_north(gt, non_hero):
    scene = MapScene("ks005_bruederkirche_north", tiles=TILES, anchor_xz=(7135.0, -6990.0), radius=260.0)
    register_custom_materials(scene)

    y_sk = 139.6
    y_bk = 143.0
    y_eave = 155.8
    y_ridge = 168.4

    # ---- Bruederkirche: SW-NE nave 44.5 x 10.9 at yaw -25.4 (center 7158.9,-6972.2), SW annex 23 x 7.8 yaw 154.5 ----
    cx_b, cz_b, Lb, Wb, yawb = 7158.9, -6972.2, 43.6, 10.6, -25.4
    add_oriented_prism(scene, cx_b, cz_b, Lb, Wb, yawb, y_sk, y_bk, "SandstoneDarkDE", uv_scale=3.0, cap=False)
    add_oriented_prism(scene, cx_b, cz_b, Lb, Wb, yawb, y_bk, y_eave - 1.2, "SandstoneWarmDE", uv_scale=3.0, cap=False)
    add_oriented_prism(scene, cx_b, cz_b, Lb, Wb, yawb, y_eave - 1.2, y_eave, "SandstoneLightDE", uv_scale=2.8, cap=False)
    add_oriented_prism(scene, cx_b, cz_b, Lb + 0.5, Wb + 0.5, yawb, y_eave - 0.3, y_eave + 0.32, "StoneCorniceLightDE", uv_scale=2.4, cap=False)
    # steep slate gable roof with copper ridge cresting
    add_gable_roof(scene, cx_b, cz_b, Lb, Wb, yawb, y_eave + 0.15, y_ridge, "SlateDarkDE", gable_mat="SandstoneWarmDE", overhang=0.42, uv_scale=3.4)
    # eaves copper gutters
    for sgn in (-1.0, 1.0):
        r = math.radians(yawb)
        vx, vz = -math.sin(r), math.cos(r)
        add_box_world(scene, cx_b - Lb * 0.5, cx_b + Lb * 0.5, y_eave + 0.05, y_eave + 0.22,
                      cz_b + sgn * (Wb * 0.5 + 0.42) - 0.12, cz_b + sgn * (Wb * 0.5 + 0.42) + 0.12, "CopperGreenDE", 2.0)

    # buttresses + tall Gothic windows on both long nave walls (edges 0 and 2 of oriented rect)
    c_b = orect_corners(cx_b, cz_b, Lb, Wb, yawb)
    for ei in (0, 2):
        p0, p1 = c_b[ei], c_b[(ei + 1) % 4]
        Le = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        ux, uz = (p1[0] - p0[0]) / Le, (p1[1] - p0[1]) / Le
        nx, nz = uz, -ux
        for k in range(8):
            t = (k + 0.0) / 7.0
            bx = p0[0] + ux * Le * (0.03 + 0.94 * t)
            bz = p0[1] + uz * Le * (0.03 + 0.94 * t)
            add_buttress(scene, bx, bz, nx, nz, y_sk + 0.6, y_eave + 0.2, width=0.88, depth=0.90)
            add_buttress(scene, bx + nx * 0.45, bz + nz * 0.45, nx, nz, y_sk + 0.6, y_bk + 12.5, width=0.55, depth=0.72)
            if k < 7:
                t2 = (k + 0.5) / 7.0
                wx_ = p0[0] + ux * Le * t2
                wz_ = p0[1] + uz * Le * t2
                tx_ = -nz; tz_ = nx
                # tall twin-light Gothic hall lancets with central mullion + oculus
                add_gothic_window(scene, wx_ - 0.70 * tx_ * (1 if k % 2 == 0 else -1) * (1 if True else 1), y_bk + 2.9, wz_ - 0.70 * tz_, nx, nz, 1.25, 6.8)
                add_gothic_window(scene, wx_ + 0.70 * tx_, y_bk + 2.9, wz_ + 0.70 * tz_, nx, nz, 1.25, 6.8)
                add_quad_world(scene, (wx_ - 0.10 * tx_ + nx * 0.06, y_bk + 3.0, wz_ - 0.10 * tz_ + nz * 0.06),
                               (wx_ + 0.10 * tx_ + nx * 0.06, y_bk + 3.0, wz_ + 0.10 * tz_ + nz * 0.06),
                               (wx_ + 0.10 * tx_ + nx * 0.06, y_bk + 9.0, wz_ + 0.10 * tz_ + nz * 0.06),
                               (wx_ - 0.10 * tx_ + nx * 0.06, y_bk + 9.0, wz_ - 0.10 * tz_ + nz * 0.06),
                               "StoneCorniceLightDE", uv_scale=1.2, expected_n=(nx, 0.0, nz))
        # gable end windows
    # --- Choir: narrower stepped polygonal apse extension beyond NE end (u 22.8..25.6) ---
    r_b = math.radians(yawb)
    ux_b, uz_b = math.cos(r_b), math.sin(r_b)
    vx_b, vz_b = -uz_b, ux_b

    def WB(u, v):
        return (cx_b + ux_b * u + vx_b * v, cz_b + uz_b * u + vz_b * v)

    y_ap_eave = y_eave - 1.4
    ap_pts = [WB(22.8, -5.0), WB(24.9, -3.4), WB(25.65, 0.0), WB(24.9, 3.4), WB(22.8, 5.0)]
    extrude_poly_walls(scene, ap_pts, y_sk, y_bk, "SandstoneDarkDE", uv_scale=3.0)
    extrude_poly_walls(scene, ap_pts, y_bk, y_ap_eave - 0.8, "SandstoneWarmDE", uv_scale=3.0)
    extrude_poly_walls(scene, ap_pts, y_ap_eave - 0.8, y_ap_eave, "SandstoneLightDE", uv_scale=2.8)
    # hipped apse roof converging as a smooth curved 5-facet slate cone (3 subdivided courses + rolled copper apex)
    ap_cen = WB(24.1, 0.0)
    y_ap_top = y_ridge - 3.6
    ap_heights = [y_ap_eave, y_ap_eave + 0.46 * (y_ap_top - y_ap_eave), y_ap_eave + 0.79 * (y_ap_top - y_ap_eave), y_ap_top]
    ap_fracs = [1.0, 0.62, 0.27, 0.0]
    for k in range(len(ap_pts)):
        pA = ap_pts[k]
        pB = ap_pts[(k + 1) % len(ap_pts)]
        nx_k = (pB[1] - pA[1])
        nz_k = -(pB[0] - pA[0])
        Lk = math.hypot(nx_k, nz_k) or 1.0
        for ci in range(len(ap_heights) - 1):
            f0, f1 = ap_fracs[ci], ap_fracs[ci + 1]
            ya, yb = ap_heights[ci], ap_heights[ci + 1]
            ax, az = ap_cen[0] + (pA[0] - ap_cen[0]) * f0, ap_cen[1] + (pA[1] - ap_cen[1]) * f0
            bx, bz = ap_cen[0] + (pB[0] - ap_cen[0]) * f0, ap_cen[1] + (pB[1] - ap_cen[1]) * f0
            cx_, cz_ = ap_cen[0] + (pB[0] - ap_cen[0]) * f1, ap_cen[1] + (pB[1] - ap_cen[1]) * f1
            dx_, dz_ = ap_cen[0] + (pA[0] - ap_cen[0]) * f1, ap_cen[1] + (pA[1] - ap_cen[1]) * f1
            if f1 <= 0.001:
                add_tri_world(scene, (ax, ya, az), (bx, ya, bz), (ap_cen[0], yb, ap_cen[1]),
                              "SlateDarkDE", (nx_k / Lk, 0.75, nz_k / Lk), uv_scale=3.0)
            else:
                add_quad_world(scene, (ax, ya, az), (bx, ya, bz), (cx_, yb, cz_), (dx_, yb, dz_),
                               "SlateDarkDE", uv_scale=3.0, smooth=True, expected_n=(nx_k / Lk, 0.65, nz_k / Lk))
        # short copper ridge cap at each facet arris base
        add_box_world(scene, pA[0] - 0.09, pA[0] + 0.09, y_ap_eave + 0.08, y_ap_eave + 0.42, pA[1] - 0.09, pA[1] + 0.09,
                      "CopperGreenDE", 1.8, skip_bottom=True)
    add_cone_world(scene, ap_cen[0], ap_cen[1], y_ap_top - 0.25, y_ap_top + 0.75, 0.52, 0.05, "CopperGreenDE", segs=8,
                   uv_scale=1.8, cap_top=True)
    add_cyl_world(scene, ap_cen[0], ap_cen[1], y_ap_top + 0.55, y_ap_top + 1.55, 0.055, "GoldInciseDE", segs=6)
    # apse facade lancets + buttresses
    for k in range(1, len(ap_pts) - 1):
        mxk, mzk = 0.5 * (ap_pts[k][0] + ap_pts[k + 1][0]), 0.5 * (ap_pts[k][1] + ap_pts[k + 1][1])
        dxk, dzk = ap_pts[k + 1][0] - ap_pts[k][0], ap_pts[k + 1][1] - ap_pts[k][1]
        Lk = math.hypot(dxk, dzk) or 1.0
        nxk, nzk = dzk / Lk, -dxk / Lk
        if (mxk - ap_cen[0]) * nxk + (mzk - ap_cen[1]) * nzk < 0:
            nxk, nzk = -nxk, -nzk
        add_gothic_window(scene, mxk, y_bk + 2.8, mzk, nxk, nzk, 1.55, 6.2)
        if k in (1, 3):
            add_buttress(scene, mxk, mzk, nxk, nzk, y_sk + 0.6, y_ap_eave + 0.1, width=0.62, depth=0.62)
    # --- East choir gable wall (visible above apse junction) & West gable with deep portal ---
    for (ei, sgn) in ((3, 1.0), (1, -1.0)):
        p0, p1 = c_b[ei], c_b[(ei + 1) % 4]
        mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        ox, oz = (ux_b, uz_b) if sgn > 0 else (-ux_b, -uz_b)
        if sgn > 0:
            # east gable above apse roof: oculus + small upper lancet
            add_gothic_window(scene, mx + ox * 0.05, y_bk + 13.6, mz + oz * 0.05, ox, oz, 1.8, 4.6)
            add_clock_face(scene, mx + ox * 0.05, y_ridge - 2.9, mz + oz * 0.05, ox, oz, r=1.05)
        else:
            # west gable: oculus + gable lancet above portal
            add_gothic_window(scene, mx, y_bk + 13.0, mz, ox, oz, 1.9, 5.4)
            add_clock_face(scene, mx, y_ridge - 3.4, mz, ox, oz, r=1.05)

    # Second south aisle (u -22.6..+2.0, v -13.6..-5.6): distinct lower parallel roof ridge + its own buttresses & lancets
    ax_a, az_a = WB(-10.3, -9.6)
    La, Wa, yawa = 24.4, 7.8, -25.4
    cx_a, cz_a = ax_a, az_a
    add_oriented_prism(scene, cx_a, cz_a, La, Wa, yawa, y_sk, y_bk + 1.8, "SandstoneDarkDE", uv_scale=3.0, cap=False)
    add_oriented_prism(scene, cx_a, cz_a, La, Wa, yawa, y_bk + 1.8, y_eave - 4.8, "SandstoneWarmDE", uv_scale=3.0, cap=False)
    add_gable_roof(scene, cx_a, cz_a, La, Wa, yawa, y_eave - 4.8, y_eave + 0.2, "SlateDarkDE", gable_mat="SandstoneWarmDE", overhang=0.38, uv_scale=3.0)
    c_a = orect_corners(cx_a, cz_a, La, Wa, yawa)
    for ei in (0, 2):
        p0, p1 = c_a[ei], c_a[(ei + 1) % 4]
        Le = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        ux, uz = (p1[0] - p0[0]) / Le, (p1[1] - p0[1]) / Le
        nx, nz = uz, -ux
        for k in range(6):
            t = (k + 0.5) / 6.0
            wx_ = p0[0] + ux * Le * t
            wz_ = p0[1] + uz * Le * t
            add_buttress(scene, p0[0] + ux * Le * (k / 5.0) * 0.96, p0[1] + uz * Le * (k / 5.0) * 0.96, nx, nz, y_sk + 0.5, y_eave - 4.6,
                         width=0.68, depth=0.68)
            add_gothic_window(scene, wx_, y_bk + 2.6, wz_, nx, nz, 1.75, 5.2)
    # seam collar / aisle arcade roof flashing where south aisle meets nave wall (copper gutter strip)
    seam_a = WB(-10.3, -5.7)
    add_oriented_box(scene, seam_a[0], seam_a[1], yawa, -La * 0.5, La * 0.5, y_eave - 4.9, y_eave - 4.55, -0.20, 0.20,
                     "CopperGreenDE", 2.0, skip_bottom=True)
    # SW transept/vestry link on south aisle west end (step wing)
    cx_v, cz_v = WB(-23.55, -9.6)
    add_oriented_prism(scene, cx_v, cz_v, 4.6, 7.2, yawa, y_sk, y_bk + 1.5, "SandstoneDarkDE", uv_scale=2.8, cap=False)
    add_oriented_prism(scene, cx_v, cz_v, 4.6, 7.2, yawa, y_bk + 1.5, y_bk + 8.6, "SandstoneWarmDE", uv_scale=2.8, cap=False)
    add_gable_roof(scene, cx_v, cz_v, 4.6, 7.2, yawa, y_bk + 8.6, y_bk + 12.2, "SlateDarkDE", gable_mat="SandstoneWarmDE", overhang=0.3, uv_scale=2.8)

    # Ridge turret / Dachreiter: slate base -> open arched sandstone lantern -> seamless welded copper spire w/ gold finial
    add_box_world(scene, cx_b - 1.50, cx_b + 1.50, y_ridge - 3.0, y_ridge + 4.62, cz_b - 1.50, cz_b + 1.50, "SlateDarkDE", 2.4)
    for ang_d in (0, 90, 180, 270):
        ar = math.radians(ang_d)
        outx, outz = math.cos(ar), math.sin(ar)
        add_clock_face(scene, cx_b + outx * 1.50, y_ridge + 2.6, cz_b + outz * 1.50, outx, outz, r=0.78)
    # open sandstone lantern box directly overlapping base top (no extra cornice hop)
    y_l0, y_l1 = y_ridge + 4.55, y_ridge + 8.0
    add_box_world(scene, cx_b - 1.42, cx_b + 1.42, y_l0, y_l1, cz_b - 1.42, cz_b + 1.42, "SandstoneLightDE", 2.4, skip_bottom=True)
    for ang_d in (0, 90, 180, 270):
        ar = math.radians(ang_d)
        outx, outz = math.cos(ar), math.sin(ar)
        tx_, tz_ = -outz, outx
        bx_p, bz_p = cx_b + outx * 1.46, cz_b + outz * 1.46
        add_quad_world(scene, (bx_p - tx_ * 0.52, y_l0 + 0.55, bz_p - tz_ * 0.52), (bx_p + tx_ * 0.52, y_l0 + 0.55, bz_p + tz_ * 0.52),
                       (bx_p + tx_ * 0.52, y_l1 - 1.25, bz_p + tz_ * 0.52), (bx_p - tx_ * 0.52, y_l1 - 1.25, bz_p - tz_ * 0.52),
                       "THA7WindowAtlasDE", expected_n=(outx, 0, outz), uv_rect=(0.55, 0.04, 0.94, 0.46))
        for k2 in range(4):
            a0 = math.pi * k2 / 4.0
            a1 = math.pi * (k2 + 1) / 4.0
            s0, h0 = 0.52 * math.cos(a0), 0.52 * math.sin(a0)
            s1, h1 = 0.52 * math.cos(a1), 0.52 * math.sin(a1)
            add_tri_world(scene, (bx_p, y_l1 - 1.25, bz_p),
                          (bx_p + tx_ * s0, y_l1 - 1.25 + h0, bz_p + tz_ * s0),
                          (bx_p + tx_ * s1, y_l1 - 1.25 + h1, bz_p + tz_ * s1),
                          "THA7WindowAtlasDE", (outx, 0.0, outz),
                          uv=[(0.75, 0.10), (0.55 + 0.4 * (1 - math.cos(a0)) / 2.0, 0.46), (0.55 + 0.4 * (1 - math.cos(a1)) / 2.0, 0.46)])
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_box_world(scene, cx_b + sx * 1.42 - 0.20, cx_b + sx * 1.42 + 0.20, y_l0, y_l1 + 0.25,
                          cz_b + sz * 1.42 - 0.20, cz_b + sz * 1.42 + 0.20, "SandstoneWarmDE", 2.0, skip_bottom=True)
    # single welded spire component: every consecutive cone shares exact ring radii/heights (segs=8) starting inside lantern top
    y_sp = y_l1 - 0.12
    spire_rings = [
        (y_sp, 2.06, "SandstoneLightDE"), (y_l1 + 0.46, 1.94, "StoneCorniceLightDE"),
        (y_l1 + 0.55, 1.78, "CopperGreenDE"), (y_l1 + 1.45, 1.50, "CopperGreenDE"),
        (y_l1 + 1.75, 1.64, "CopperGreenDE"), (y_l1 + 2.05, 1.50, "CopperGreenDE"),
        (y_l1 + 3.35, 0.88, "CopperGreenDE"), (y_l1 + 3.62, 0.98, "CopperGreenDE"),
        (y_l1 + 3.88, 0.88, "CopperGreenDE"), (y_l1 + 5.7, 0.40, "CopperGreenDE"),
        (y_l1 + 7.7, 0.30, "CopperGreenDE"), (y_l1 + 8.0, 0.44, "GoldInciseDE"),
        (y_l1 + 8.35, 0.50, "GoldInciseDE"), (y_l1 + 8.7, 0.36, "GoldInciseDE"),
        (y_l1 + 8.95, 0.16, "GoldInciseDE"), (y_l1 + 11.9, 0.055, "GoldInciseDE")
    ]
    for i_r in range(len(spire_rings) - 1):
        y0r, r0r, mr = spire_rings[i_r]
        y1r, r1r, mr1 = spire_rings[i_r + 1]
        add_cone_world(scene, cx_b, cz_b, y0r, y1r, r0r, r1r, mr, segs=8, uv_scale=2.0, cap_top=(i_r == len(spire_rings) - 2))
    add_cone_world(scene, cx_b, cz_b, y_l1 + 11.85, y_l1 + 12.35, 0.075, 0.045, "GoldInciseDE", segs=8, uv_scale=1.8, cap_top=True)

    # West portal: multi-order recessed pointed Gothic portal with steps & wimperg (facing SW along -u)
    r_b = math.radians(yawb)
    ux_b, uz_b = math.cos(r_b), math.sin(r_b)
    wx_p = cx_b - ux_b * (Lb * 0.5 + 0.04)
    wz_p = cz_b - uz_b * (Lb * 0.5 + 0.04)
    nx_p, nz_p = -ux_b, -uz_b
    add_gothic_portal(scene, wx_p, wz_p, nx_p, nz_p, base_y=y_bk + 0.15, hw=1.38, door_h=3.6, apex_h=6.2,
                      stone_mat="SandstoneLightDE", trim_mat="StoneCorniceLightDE", steps=3, with_wimperg=True)
    add_shop_fascia(scene, wx_p + nx_p * 0.12, y_bk + 10.4, wz_p + nz_p * 0.12, nx_p, nz_p, 4.0, 0.58, "SignBruederkircheDE", depth=0.12)

    # ---- Kapitelsaal (xarv): pitched-roof historic hall 13.6 x 8.0 yaw -123.5 at (7169.1,-6989.6) ----
    cxk, czk, Lk, Wk, yawk = 7169.1, -6989.6, 13.8, 8.25, -123.5
    add_oriented_prism(scene, cxk, czk, Lk, Wk, yawk, y_sk, 143.2, "SandstoneDarkDE", uv_scale=3.0, cap=False)
    add_oriented_prism(scene, cxk, czk, Lk, Wk, yawk, 143.2, 152.7, "SandstoneWarmDE", uv_scale=3.0, cap=False)
    add_oriented_prism(scene, cxk, czk, Lk + 0.4, Wk + 0.4, yawk, 152.7, 153.25, "StoneCorniceLightDE", uv_scale=2.4, cap=False)
    add_gable_roof(scene, cxk, czk, Lk, Wk, yawk, 153.2, 159.2, "SlateDarkDE", gable_mat="SandstoneWarmDE", overhang=0.40, uv_scale=3.0)
    c_k = orect_corners(cxk, czk, Lk, Wk, yawk)
    for ei in (0, 2):
        p0, p1 = c_k[ei], c_k[(ei + 1) % 4]
        Le = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        ux, uz = (p1[0] - p0[0]) / Le, (p1[1] - p0[1]) / Le
        nx, nz = uz, -ux
        for k in range(5):
            tx_b = p0[0] + ux * Le * (k / 4.0) * 0.95
            tz_b = p0[1] + uz * Le * (k / 4.0) * 0.95
            add_buttress(scene, tx_b, tz_b, nx, nz, y_sk + 0.5, 152.7, width=0.62, depth=0.68)
            if k < 4:
                wx_ = p0[0] + ux * Le * ((k + 0.5) / 4.0)
                wz_ = p0[1] + uz * Le * ((k + 0.5) / 4.0)
                # upper small pointed lancet + lower tall pointed window with stone surround
                add_gothic_window(scene, wx_, 147.6, wz_, nx, nz, 1.85, 4.7, frame_mat="SandstoneLightDE")
                add_gothic_window(scene, wx_, 143.9, wz_, nx, nz, 1.55, 2.9, frame_mat="SandstoneLightDE",
                                  uv_pane=(0.55, 0.04, 0.94, 0.46))
        # string course moulding
        yaw_e = math.degrees(math.atan2(uz, ux))
        add_oriented_box(scene, 0.5 * (p0[0] + p1[0]) + nx * 0.10, 0.5 * (p0[1] + p1[1]) + nz * 0.10, yaw_e,
                         -Le * 0.5, Le * 0.5, 147.1, 147.42, -0.08, 0.10, "StoneCorniceLightDE", 2.4, skip_bottom=True)
    # gable end lancets + oculus
    for ei, sgn in ((1, 1.0), (3, -1.0)):
        p0, p1 = c_k[ei], c_k[(ei + 1) % 4]
        mx_e, mz_e = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        ux, uz = (p1[0] - p0[0]) / (math.hypot(p1[0] - p0[0], p1[1] - p0[1]) or 1.0), (p1[1] - p0[1]) / (math.hypot(p1[0] - p0[0], p1[1] - p0[1]) or 1.0)
        nx, nz = uz, -ux
        add_gothic_window(scene, mx_e, 147.9, mz_e, nx, nz, 1.8, 4.6, frame_mat="SandstoneLightDE")
        add_clock_face(scene, mx_e, 156.2, mz_e, nx, nz, r=0.78)
    # carved portal on -v long edge near SW end (u=2.0) with steps
    ck_r = math.radians(yawk)
    ck_ca, ck_sa = math.cos(ck_r), math.sin(ck_r)
    ckvx, ckvz = -ck_sa, ck_ca
    por_wx = cxk + ck_ca * 2.0 + ckvx * (-Wk * 0.5 - 0.04)
    por_wz = czk + ck_sa * 2.0 + ckvz * (-Wk * 0.5 - 0.04)
    add_gothic_portal(scene, por_wx, por_wz, -ckvx, -ckvz, base_y=143.2, hw=0.92, door_h=2.65, apex_h=4.0,
                      stone_mat="SandstoneLightDE", trim_mat="StoneCorniceLightDE", steps=2, with_wimperg=True)
    # decorated slate ridge fleche / bell-cote instead of plain corner cylinder: slender octagonal fleche at ridge center
    add_box_world(scene, cxk - 0.85, cxk + 0.85, 158.1, 160.4, czk - 0.85, czk + 0.85, "SandstoneLightDE", 2.0, skip_bottom=True)
    for ang_d in (0, 90, 180, 270):
        ar = math.radians(ang_d)
        outx, outz = math.cos(ar), math.sin(ar)
        tx_, tz_ = -outz, outx
        add_quad_world(scene, (cxk + outx * 0.87 - tx_ * 0.30, 159.0, czk + outz * 0.87 - tz_ * 0.30),
                       (cxk + outx * 0.87 + tx_ * 0.30, 159.0, czk + outz * 0.87 + tz_ * 0.30),
                       (cxk + outx * 0.87 + tx_ * 0.30, 160.05, czk + outz * 0.87 + tz_ * 0.30),
                       (cxk + outx * 0.87 - tx_ * 0.30, 160.05, czk + outz * 0.87 - tz_ * 0.30),
                       "THA7WindowAtlasDE", expected_n=(outx, 0.0, outz), uv_rect=(0.55, 0.04, 0.94, 0.46))
    add_cone_world(scene, cxk, czk, 160.3, 161.3, 1.12, 0.92, "SlateDarkDE", segs=8, uv_scale=2.0, cap_top=False)
    add_cone_world(scene, cxk, czk, 161.3, 164.8, 0.92, 0.04, "SlateDarkDE", segs=8, uv_scale=2.0, cap_top=True)
    add_cyl_world(scene, cxk, czk, 164.7, 166.0, 0.06, "GoldInciseDE", segs=6)
    # separate corner chimney stack (sandstone) with capped flue
    chx, chz = cxk + ck_ca * 4.9 + ckvx * 1.4, czk + ck_sa * 4.9 + ckvz * 1.4
    add_box_world(scene, chx - 0.48, chx + 0.48, 153.5, 158.8, chz - 0.48, chz + 0.48, "SandstoneWarmDE", 2.2, skip_bottom=True)
    add_box_world(scene, chx - 0.62, chx + 0.62, 158.8, 159.15, chz - 0.62, chz + 0.62, "StoneCorniceLightDE", 2.0, skip_bottom=True)
    # sign facing SW toward Bruederkirche
    add_shop_fascia(scene, cxk - 5.2, 147.4, czk + 3.4, -0.72, -0.69, 3.0, 0.5, "SignKapitelsaalDE", depth=0.12)

    scene.register_collision_box("bruederkirche_nave", "building", cx_b, cz_b, Lb, Wb, yawb, y_sk, 32.0,
                                 footprint_xz=orect_corners(cx_b, cz_b, Lb, Wb, yawb))
    scene.register_collision_box("bruederkirche_annex", "building", cx_a, cz_a, La, Wa, yawa, y_sk, 24.0,
                                 footprint_xz=orect_corners(cx_a, cz_a, La, Wa, yawa))
    scene.register_collision_box("bruederkirche_apse", "building", ap_cen[0], ap_cen[1], 6.0, 9.6, yawb, y_sk, 23.0,
                                 footprint_xz=ap_pts)
    scene.register_collision_box("bruederkirche_vestry", "building", cx_v, cz_v, 4.6, 7.2, yawa, y_sk, 16.0,
                                 footprint_xz=orect_corners(cx_v, cz_v, 4.6, 7.2, yawa))
    scene.register_collision_box("kapitelsaal", "building", cxk, czk, Lk, Wk, yawk, y_sk, 18.0,
                                 footprint_xz=orect_corners(cxk, czk, Lk, Wk, yawk))

    # Curb C
    try:
        scene.add_curb_ribbon([(7045.0, -7072.0), (7055.0, -7068.0)], curb_h=0.12, width=0.19, skirt_depth=0.32, style="granite_de", guard_asphalt=True)
    except Exception as exc:
        print("  [warn] curb C skipped:", exc)

    props_C = [
        ("bench", 6945, -7003), ("bench", 6948, -7000), ("bench", 7252, -7022),
        ("planter", 6950, -7002), ("planter", 7182, -6986), ("planter", 7250, -7024), ("planter", 7255, -7018),
        ("lamp", 6950, -7010), ("lamp", 7184, -6986), ("lamp", 7245, -7025), ("lamp", 7258, -7020),
    ]
    # ---- Hotel Renthof (xaB3, 16-pt footprint, h=21.25) bespoke: sandstone/plaster hotel with steep hipped slate roof,
    #      ornate entrance canopy, tall windows, rooftop dormers, HOTEL RENTHOF fascia facing Renthof street ----
    b_h = next(b for b in gt["buildings"] if b["id"] == "Building_DEHE06180000xaB3")
    p_h = clean_poly(b_h["polygon_world"])
    y_hb_sk = 137.6
    y_hb_pl = 140.8
    y_hb_eave = 157.6
    y_hb_ridge = 161.9
    extrude_poly_walls(scene, p_h, y_hb_sk, y_hb_pl, "SandstoneDarkDE", uv_scale=3.2)
    extrude_poly_walls(scene, p_h, y_hb_pl, 143.2, "SandstoneWarmDE", uv_scale=3.2)
    extrude_poly_walls(scene, p_h, 143.2, y_hb_eave - 1.2, "TravertineCreamDE", uv_scale=3.2)
    extrude_poly_walls(scene, offset_ring(p_h, 0.28), y_hb_eave - 1.2, y_hb_eave - 0.5, "SandstoneLightDE", uv_scale=2.8)
    extrude_poly_walls(scene, offset_ring(p_h, 0.55), y_hb_eave - 0.5, y_hb_eave + 0.22, "StoneCorniceLightDE", uv_scale=2.4)
    cap_poly_roof(scene, p_h, y_hb_eave + 0.22, "SlateDarkDE", uv_scale=3.6)
    # hipped/mansard slate roof inset rings rising to long ridge
    p_roof1 = offset_ring(p_h, -1.45)
    extrude_poly_walls(scene, p_roof1, y_hb_eave + 0.22, y_hb_eave + 2.35, "SlateDarkDE", uv_scale=3.2)
    cap_poly_roof(scene, p_roof1, y_hb_eave + 2.35, "SlateDarkDE", uv_scale=3.8)
    p_roof2 = offset_ring(p_h, -3.4)
    extrude_poly_walls(scene, p_roof2, y_hb_eave + 2.35, y_hb_eave + 3.85, "SlateDarkDE", uv_scale=3.2)
    cap_poly_roof(scene, p_roof2, y_hb_eave + 3.85, "SlateDarkDE", uv_scale=3.8)
    # leanto/mansard dormers around upper floor facing NE (Renthof) & SW (Brüderkirche)
    for (dx_d, dz_d, dnx, dnz) in ((7180.4, -6943.1, 0.45, 0.89), (7161.1, -6938.9, 0.02, 1.0),
                                   (7188.9, -6964.3, 0.87, -0.50), (7147.5, -6948.9, -0.90, 0.44)):
        for soff in (-5.0, 5.0):
            txd, tzd = -dnz, dnx
            px_d, pz_d = dx_d + txd * soff - dnx * 1.45, dz_d + tzd * soff - dnz * 1.45
            yaw_d = math.degrees(math.atan2(dnz, dnx))
            add_oriented_box(scene, px_d, pz_d, yaw_d, -0.95, 0.95, y_hb_eave + 1.0, y_hb_eave + 3.6, -1.0, 1.0,
                             "TravertineCreamDE", 2.2, skip_bottom=True)
            add_oriented_box(scene, px_d, pz_d, yaw_d, -1.12, 1.12, y_hb_eave + 3.6, y_hb_eave + 3.86, -1.16, 1.16,
                             "SlateDarkDE", 2.0, skip_bottom=True)
            add_gothic_window(scene, px_d + dnx * 1.02, y_hb_eave + 1.35, pz_d + dnz * 1.02, dnx, dnz, 1.15, 1.9)
    # tall full-height facade windows on all long edges + ground floor shopfront glazing
    n_h = len(p_h)
    for i in range(n_h):
        p0, p1 = p_h[i], p_h[(i + 1) % n_h]
        Le = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if Le < 4.2:
            continue
        bays = max(1, min(7, int(round(Le / 3.6))))
        shop_i = (i in (1, 4, 6, 11, 14))
        emit_compact_row_windows(scene, p0, p1, 143.4, y_hb_eave - 1.3, floors=5, bays=bays, frame_mat="WhiteFrameDE",
                                 shop=shop_i, shop_col="KvgRedDE" if (i in (1, 14)) else None, skip_ground=False)
    # string courses between floors
    for yy in (143.2, 146.6, 150.1, 153.6):
        extrude_poly_walls(scene, offset_ring(p_h, 0.12), yy - 0.14, yy + 0.14, "StoneCorniceLightDE", uv_scale=2.4)
    # front entrance canopy & HOTEL RENTHOF fascia on e14 (Renthof-facing, mid 7188.9,-6964.3, normal 0.87,-0.50)
    ent_x, ent_z = 7188.0, -6964.7
    nx_e, nz_e = 0.87, -0.50
    tx_e, tz_e = 0.50, 0.87
    add_shop_fascia(scene, ent_x + nx_e * 0.28, 145.4, ent_z + nz_e * 0.28, nx_e, nz_e, 8.2, 1.05, "SignHotelDE", depth=0.20)
    # projecting glass-and-bronze entrance canopy on 2 posts
    for sgn in (-1.0, 1.0):
        cx_p = ent_x + tx_e * sgn * 2.3 + nx_e * 1.55
        cz_p = ent_z + tz_e * sgn * 2.3 + nz_e * 1.55
        gy_p = float(scene.ground_y(cx_p, cz_p))
        add_cyl_world(scene, cx_p, cz_p, gy_p - 0.4, gy_p + 2.85, 0.065, "DarkBronzeDE", segs=8)
    add_oriented_box(scene, ent_x + nx_e * 0.95, ent_z + nz_e * 0.95, math.degrees(math.atan2(nz_e, nx_e)),
                     -2.7, 2.7, 146.0, 146.30, -1.75, 0.15, "DarkBronzeDE", 2.0, skip_bottom=True)
    add_oriented_box(scene, ent_x + nx_e * 0.95, ent_z + nz_e * 0.95, math.degrees(math.atan2(nz_e, nx_e)),
                     -2.45, 2.45, 145.95, 146.02, -1.5, -0.15, "THA7WindowAtlasDE", 2.0, skip_bottom=True)
    scene.register_collision_box("hotel_renthof", "building", b_h["cx"], b_h["cz"], 44.0, 30.0, -115.7, y_hb_sk, 25.5,
                                 footprint_xz=p_h)

    trees_C = [(6960, -7000), (6940, -7005), (6970, -7005), (7140, -6950), (7186, -6982), (7180, -6988), (7254, -7020),
               (6975, -6992), (6928, -6990), (7198, -6995)]
    place_props(scene, "C", props_C, trees_C, [(6955.0, -7004.0), (7175.0, -6984.0)], seed_base=3)
    add_hedge_safe(scene, [(7158.0, -6966.0), (7166.0, -6962.0), (7174.0, -6958.5)], height=1.05, width=0.75, seed=13)

    regs = [b for b in non_hero if blk_of(b["cx"], b["cz"]) == "C"]
    for bi, b in enumerate(regs):
        add_safe_lod2(scene, b, gt["bbox"], idx=bi + 45, detail="std", max_bays_long=5)
    sanitize_collisions(scene)

    out_glb = os.path.join(LANDMARKS_DIR, "ks005_bruederkirche_north.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks005_bruederkirche_north_manifest.json")
    ok, rep = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB3 bruederkirche] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} errors={rep['errors'][:5]}")
    return {"scene": scene, "rep": rep, "glb": out_glb, "id": "ks005_bruederkirche_north", "name": "KS-005 Bruederkirche, Kapitelsaal & North Blocks"}


# ==============================================================================
# GLB 4: Markthalle, Altmarkt, Tram Corridor, NVV Stop & Center Blocks
# ==============================================================================

def build_altmarkt_markthalle(gt, non_hero):
    scene = MapScene("ks005_altmarkt_markthalle", tiles=TILES, anchor_xz=(7120.0, -7060.0), radius=260.0)
    register_custom_materials(scene)
    fsb = scene.fsb

    # ---- 1. Markthalle (reconstructed Weserrenaissance Marstall, h=17.3) ----
    # Fitted oriented rect: center (7072.6,-7042.3), L=51.0, W=36.5, yaw=19.1 (0 asphalt hits w/ 0.3 pad)
    mx_c, mz_c = 7072.6, -7042.3
    ML, MW, myaw = 51.0, 36.5, 19.1
    y_m_sk = 144.8
    y_m_pl = 148.4
    y_m_eave = 161.4
    y_m_ridge = 173.2
    add_oriented_prism(scene, mx_c, mz_c, ML, MW, myaw, y_m_sk, y_m_pl, "SandstoneDarkDE", uv_scale=3.2, cap=False)
    add_oriented_prism(scene, mx_c, mz_c, ML, MW, myaw, y_m_pl, 151.2, "SandstoneWarmDE", uv_scale=3.2, cap=False)
    add_oriented_prism(scene, mx_c, mz_c, ML, MW, myaw, 151.2, y_m_eave - 1.4, "SandstoneWarmDE", uv_scale=3.2, cap=False)
    add_oriented_prism(scene, mx_c, mz_c, ML + 0.55, MW + 0.55, myaw, y_m_eave - 1.4, y_m_eave - 0.6, "SandstoneLightDE", uv_scale=3.0, cap=False)
    add_oriented_prism(scene, mx_c, mz_c, ML + 0.95, MW + 0.95, myaw, y_m_eave - 0.6, y_m_eave + 0.25, "StoneCorniceLightDE", uv_scale=2.6, cap=False)
    # steep slate gable roof, ridge running along LONG axis
    add_gable_roof(scene, mx_c, mz_c, ML, MW, myaw, y_m_eave + 0.12, y_m_ridge, "roof_slate_de", gable_mat="SandstoneLightDE", overhang=0.55, uv_scale=3.4)
    # roof cresting / ridge rail with finials
    add_oriented_box(scene, mx_c, mz_c, myaw, -ML * 0.5 + 1.0, ML * 0.5 - 1.0, y_m_ridge - 0.05, y_m_ridge + 0.24, -0.12, 0.12,
                     "SlateDarkDE", 2.4, skip_bottom=True)

    c_m = orect_corners(mx_c, mz_c, ML, MW, myaw)
    for ei in range(4):
        p0, p1 = c_m[ei], c_m[(ei + 1) % 4]
        Le = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        ux, uz = (p1[0] - p0[0]) / Le, (p1[1] - p0[1]) / Le
        nx, nz = uz, -ux
        yaw_e = math.degrees(math.atan2(uz, ux))
        is_long = (ei in (0, 2))
        nb = 9 if is_long else 6
        for k in range(nb):
            t = (k + 0.5) / nb
            wx_ = p0[0] + ux * Le * t
            wz_ = p0[1] + uz * Le * t
            # Upper hall: tall semicircular-arched Renaissance windows with stone voussoir ring & cross mullion
            add_round_arch_window(scene, wx_, 152.55, wz_, nx, nz, 2.05 if is_long else 1.9, 6.35,
                                  frame_mat="SandstoneLightDE", recess=0.14, arch_segs=5,
                                  glass_uv=(0.08, 0.50, 0.42, 0.98), ring_w=0.22)
            # Ground floor: wide round-arched market arcade / glazed openings
            arc_col = (0.08, 0.04, 0.42, 0.46) if (k % 2 == 0) else (0.55, 0.52, 0.92, 0.96)
            add_round_arch_window(scene, wx_, 148.75, wz_, nx, nz, 2.05 if is_long else 1.85, 3.85,
                                  frame_mat="SandstoneLightDE", recess=0.16, arch_segs=5,
                                  glass_uv=arc_col, mullion=False, ring_w=0.24)
        # sandstone pilasters between bays (full height) + capital blocks
        for k in range(nb + 1):
            t = k / float(nb)
            add_oriented_box(scene, p0[0] + ux * Le * t + nx * 0.16, p0[1] + uz * Le * t + nz * 0.16, yaw_e,
                             -0.38, 0.38, y_m_pl, y_m_eave - 0.8, -0.20, 0.16, "SandstoneLightDE", 2.2, skip_bottom=True)
            add_oriented_box(scene, p0[0] + ux * Le * t + nx * 0.17, p0[1] + uz * Le * t + nz * 0.17, yaw_e,
                             -0.48, 0.48, 152.1, 152.45, -0.25, 0.18, "StoneCorniceLightDE", 2.0, skip_bottom=True)
            add_oriented_box(scene, p0[0] + ux * Le * t + nx * 0.17, p0[1] + uz * Le * t + nz * 0.17, yaw_e,
                             -0.48, 0.48, 150.85, 151.2, -0.25, 0.18, "StoneCorniceLightDE", 2.0, skip_bottom=True)
        # horizontal string courses / friezes
        for yy in (150.95, 152.20):
            add_oriented_box(scene, 0.5 * (p0[0] + p1[0]) + nx * 0.14, 0.5 * (p0[1] + p1[1]) + nz * 0.14, yaw_e,
                             -Le * 0.5, Le * 0.5, yy - 0.16, yy + 0.16, -0.10, 0.10, "StoneCorniceLightDE", 2.4, skip_bottom=True)
        # attic cornice brackets under eaves
        for k in range(nb * 2 + 1):
            t = k / float(nb * 2)
            add_oriented_box(scene, p0[0] + ux * Le * t + nx * 0.26, p0[1] + uz * Le * t + nz * 0.26, yaw_e,
                             -0.13, 0.13, y_m_eave - 1.15, y_m_eave - 0.75, -0.25, 0.08, "SandstoneLightDE", 1.8, skip_bottom=True)

    # ---- Sculpted curved volute gables on both short ends (edges 1 and 3) ----
    for (ei, sgn) in ((1, 1.0), (3, -1.0)):
        midx = 0.5 * (c_m[ei][0] + c_m[(ei + 1) % 4][0])
        midz = 0.5 * (c_m[ei][1] + c_m[(ei + 1) % 4][1])
        r_m = math.radians(myaw)
        ox, oz = (math.cos(r_m), math.sin(r_m)) if sgn > 0 else (-math.cos(r_m), -math.sin(r_m))
        tx_, tz_ = -oz, ox
        add_volute_gable(scene, midx, midz, ox, oz, tx_, tz_, MW * 0.5 + 0.18, y_m_eave + 0.25, y_m_ridge - 0.55,
                         mat="SandstoneLightDE", trim_mat="StoneCorniceLightDE", depth=0.46, segs=5, volute_mat="SandstoneWarmDE")
        # tall painted gable round-arch window in center of gable
        add_round_arch_window(scene, midx + ox * 0.19, y_m_eave + 2.1, midz + oz * 0.19, ox, oz, 2.3, 5.6,
                              frame_mat="SandstoneWarmDE", recess=0.14, arch_segs=5, glass_uv=(0.08, 0.50, 0.42, 0.98))
        # oculus above
        add_clock_face(scene, midx + ox * 0.20, y_m_eave + 9.3, midz + oz * 0.20, ox, oz, r=0.72)

    # roof dormers + lucarnes on both slopes with little gable caps
    r_m = math.radians(myaw)
    ux_m, uz_m = math.cos(r_m), math.sin(r_m)
    vx_m, vz_m = -uz_m, ux_m
    for k in range(7):
        su = (k - 3) * 6.2
        for sgn in (-1.0, 1.0):
            dxp = mx_c + ux_m * su + vx_m * sgn * (MW * 0.25)
            dzp = mz_c + uz_m * su + vz_m * sgn * (MW * 0.25)
            add_oriented_box(scene, dxp, dzp, myaw, -1.12, 1.12, y_m_eave + 2.95, y_m_eave + 5.35, -1.2, 1.2, "SandstoneLightDE", 2.2)
            # crisp dark slate gable roof hood (2 raking slopes + triangular gable face w/ stone coping)
            pA = (dxp - ux_m * 1.36 + vx_m * sgn * 1.36, y_m_eave + 5.35, dzp - uz_m * 1.36 + vz_m * sgn * 1.36)
            pB = (dxp + ux_m * 1.36 + vx_m * sgn * 1.36, y_m_eave + 5.35, dzp + uz_m * 1.36 + vz_m * sgn * 1.36)
            pC = (dxp + vx_m * sgn * 0.02, y_m_eave + 6.75, dzp + vz_m * sgn * 0.02)
            pR = (dxp - vx_m * sgn * 1.12, y_m_eave + 5.35, dzp - vz_m * sgn * 1.12)
            pE = (dxp + ux_m * 1.12 + vx_m * sgn * 1.12, y_m_eave + 5.35, dzp + uz_m * 1.12 + vz_m * sgn * 1.12)
            pF = (dxp - ux_m * 1.12 + vx_m * sgn * 1.12, y_m_eave + 5.35, dzp - uz_m * 1.12 + vz_m * sgn * 1.12)
            pG = (dxp + vx_m * sgn * 0.02, y_m_eave + 6.75, dzp + vz_m * sgn * 0.02)
            # ridge cap strip (dark slate) + gable face + two raking slopes
            add_oriented_box(scene, dxp + vx_m * sgn * 0.10, dzp + vz_m * sgn * 0.10, math.degrees(math.atan2(uz_m, ux_m)),
                             -1.42, 1.42, y_m_eave + 6.75, y_m_eave + 6.93, -0.14, 0.14, "SlateDarkDE", 2.0, skip_bottom=True)
            add_quad_world(scene, pA, pB, pC, pG, "SlateDarkDE", uv_scale=2.2, expected_n=(vx_m * sgn, 0.4, vz_m * sgn))
            add_tri_world(scene, pF, pE, pC, "SlateDarkDE", (0.1 * ux_m, 0.9, 0.1 * uz_m), uv_scale=2.2)
            add_tri_world(scene, pA, pR, pC, "SlateDarkDE", (0.3 * sgn * vx_m - ux_m, 0.8, 0.3 * sgn * vz_m - uz_m), uv_scale=2.0)
            add_tri_world(scene, pR, pB, pC, "SlateDarkDE", (0.3 * sgn * vx_m + ux_m, 0.8, 0.3 * sgn * vz_m + uz_m), uv_scale=2.0)
            add_gothic_window(scene, dxp + vx_m * sgn * 1.24, y_m_eave + 3.15, dzp + vz_m * sgn * 1.24, vx_m * sgn, vz_m * sgn, 1.25, 1.95,
                              frame_mat="SandstoneWarmDE", recess=0.08)

    # ---- Ridgeline clock cupola (octagonal sandstone base + open arched clock stage + copper dome + lantern/finial) ----
    y_c0 = y_m_ridge - 3.4
    # octagonal sandstone drum with 4 clock faces
    add_cyl_world(scene, mx_c, mz_c, y_c0, y_m_ridge + 2.35, 2.15, "SandstoneLightDE", segs=8, uv_scale=2.4)
    # base corbel flare
    add_cone_world(scene, mx_c, mz_c, y_c0 + 0.2, y_c0 + 1.15, 2.85, 2.15, "SandstoneWarmDE", segs=8, uv_scale=2.2, cap_top=False)
    # string course rings
    add_cyl_world(scene, mx_c, mz_c, y_m_ridge + 0.05, y_m_ridge + 0.42, 2.38, "StoneCorniceLightDE", segs=8)
    add_cyl_world(scene, mx_c, mz_c, y_m_ridge + 2.25, y_m_ridge + 2.68, 2.52, "StoneCorniceLightDE", segs=8)
    # four gold-rimmed clock faces on cardinal sides
    for ang_d in (0, 90, 180, 270):
        ar = math.radians(ang_d)
        outx, outz = math.cos(ar), math.sin(ar)
        add_clock_face(scene, mx_c + outx * 2.15, y_m_ridge + 1.35, mz_c + outz * 2.15, outx, outz, r=1.18)
    # smaller octagonal open lantern stage above cupola cornice
    y_lan0 = y_m_ridge + 2.65
    add_cyl_world(scene, mx_c, mz_c, y_lan0, y_lan0 + 1.55, 1.28, "SandstoneWarmDE", segs=8, uv_scale=2.2)
    for ang_d in (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5):
        ar = math.radians(ang_d)
        outx, outz = math.cos(ar), math.sin(ar)
        tx_, tz_ = -outz, outx
        bx_p, bz_p = mx_c + outx * 1.30, mz_c + outz * 1.30
        add_quad_world(scene, (bx_p - tx_ * 0.30, y_lan0 + 0.25, bz_p - tz_ * 0.30),
                       (bx_p + tx_ * 0.30, y_lan0 + 0.25, bz_p + tz_ * 0.30),
                       (bx_p + tx_ * 0.30, y_lan0 + 1.30, bz_p + tz_ * 0.30),
                       (bx_p - tx_ * 0.30, y_lan0 + 1.30, bz_p - tz_ * 0.30),
                       "THA7WindowAtlasDE", expected_n=(outx, 0, outz), uv_rect=(0.55, 0.04, 0.94, 0.46))
    add_cyl_world(scene, mx_c, mz_c, y_lan0 + 1.52, y_lan0 + 1.85, 1.52, "StoneCorniceLightDE", segs=8)
    # copper belfry dome -> curved bell roof -> tall finial
    add_cone_world(scene, mx_c, mz_c, y_lan0 + 1.85, y_lan0 + 2.75, 1.42, 1.18, "CopperGreenDE", segs=8, uv_scale=2.2, cap_top=False)
    add_cone_world(scene, mx_c, mz_c, y_lan0 + 2.75, y_lan0 + 4.35, 1.18, 0.62, "CopperGreenDE", segs=8, uv_scale=2.2, cap_top=False)
    add_cone_world(scene, mx_c, mz_c, y_lan0 + 4.35, y_lan0 + 6.4, 0.62, 0.06, "CopperGreenDE", segs=8, uv_scale=2.2, cap_top=True)
    add_cyl_world(scene, mx_c, mz_c, y_lan0 + 4.2, y_lan0 + 6.75, 0.22, "GoldInciseDE", segs=8)
    add_cyl_world(scene, mx_c, mz_c, y_lan0 + 6.5, y_lan0 + 8.6, 0.06, "GoldInciseDE", segs=6)
    # big MARKTHALLE fascia facing SE toward Altmarkt (edge 2 = +v long side)
    p0m, p1m = c_m[2], c_m[3]
    mmx, mmz = 0.5 * (p0m[0] + p1m[0]), 0.5 * (p0m[1] + p1m[1])
    ex_, ez_ = p1m[0] - p0m[0], p1m[1] - p0m[1]
    el_ = math.hypot(ex_, ez_) or 1.0
    nxm, nzm = ez_ / el_, -ex_ / el_
    if (mmx - mx_c) * nxm + (mmz - mz_c) * nzm < 0:
        nxm, nzm = -nxm, -nzm
    add_shop_fascia(scene, mmx + nxm * 0.30, y_m_eave - 1.85, mmz + nzm * 0.30, nxm, nzm, 11.0, 1.25, "SignMarkthalleDE", depth=0.22)
    scene.register_collision_box("markthalle", "building", mx_c, mz_c, ML, MW, myaw, y_m_sk, 28.5,
                                 footprint_xz=orect_corners(mx_c, mz_c, ML, MW, myaw))

    # ---- 2. Haus am Altmarkt (xaBk/xaBn) with rich carved Renaissance portal ----
    y_bk_sk = 142.4
    y_bk_pl = 145.0
    y_bk_eave = 163.0
    add_oriented_prism(scene, 7122.5, -7056.0, 11.7, 9.7, -15.0, y_bk_sk, y_bk_pl, "SandstoneDarkDE", uv_scale=3.0, cap=False)
    add_oriented_prism(scene, 7122.5, -7056.0, 11.7, 9.7, -15.0, y_bk_pl, y_bk_eave - 0.6, "plaster_warm_de", uv_scale=3.0, cap=False)
    add_oriented_prism(scene, 7122.5, -7056.0, 12.0, 10.0, -15.0, y_bk_eave - 0.6, y_bk_eave, "StoneCorniceLightDE", uv_scale=2.4, cap=True, cap_mat="roof_metal_de")
    add_oriented_window_rows(scene, 7122.5, -7056.0, 11.7, 9.7, -15.0, [(146.0, 3.3), (149.6, 3.3), (153.2, 3.3), (156.8, 3.3), (160.0, 2.6)],
                            "plaster_warm_de", bay_target=3.4, recess=0.15, win_h_frac=0.64, win_w_frac=0.46)
    add_ribbon_glass_edges(scene, orect_corners(7122.5, -7056.0, 11.8, 9.8, -15.0), [(146.2, 149.4)], offset=0.08, uv_pane=(0.06, 0.04, 0.94, 0.46))
    # Renaissance portal (Die Freiheit 12): carved 2-order pilasters, entablature block, volute scrolls, segmental pediment & obelisk finial
    pr_x, pr_z = 7123.15, -7051.18
    pr_nx, pr_nz = 0.26, 0.97
    pr_tx, pr_tz = pr_nx * 0 + 0.97, -0.26
    def PR(s, d, y):
        return (pr_x + pr_tx * s + pr_nx * d, y, pr_z + pr_tz * s + pr_nz * d)
    # steps
    for k in range(2):
        add_box_oriented_portal(scene, PR, -2.45, 2.45, 0.15 + k * 0.34, 0.49 + k * 0.34, 145.05 - 0.18 * (k + 1) - 0.6,
                                145.05 - 0.18 * k, "StoneCorniceLightDE" if k == 1 else "SandstoneLightDE", yaw=75.0)
    # bronze door + frame recessed
    add_quad_world(scene, PR(-1.05, 0.10, 145.2), PR(1.05, 0.10, 145.2), PR(1.05, 0.10, 149.15), PR(-1.05, 0.10, 149.15),
                   "DarkBronzeDE", expected_n=(pr_nx, 0.0, pr_nz), uv_scale=2.0)
    add_quad_world(scene, PR(-0.04, 0.13, 145.2), PR(0.04, 0.13, 145.2), PR(0.04, 0.13, 149.15), PR(-0.04, 0.13, 149.15),
                   "DarkMetalFrameDE", expected_n=(pr_nx, 0.0, pr_nz), uv_scale=1.2)
    # flanking paired pilasters on pedestals + carved panels
    for sgn in (-1.0, 1.0):
        for off in (1.32, 1.72):
            px_, pz_ = pr_x + pr_tx * off * sgn, pr_z + pr_tz * off * sgn
            add_box_world(scene, px_ - 0.15, px_ + 0.15, 145.0, 149.75, pz_ - 0.15, pz_ + 0.15, "SandstoneLightDE", 2.0, skip_bottom=True)
            add_box_world(scene, px_ - 0.21, px_ + 0.21, 149.75, 150.05, pz_ - 0.21, pz_ + 0.21, "StoneCorniceLightDE", 1.8, skip_bottom=True)
            add_box_world(scene, px_ - 0.21, px_ + 0.21, 145.0, 145.38, pz_ - 0.21, pz_ + 0.21, "StoneCorniceLightDE", 1.8, skip_bottom=True)
    # door lintel + entablature block with inscription panel + scroll volutes
    add_box_oriented_portal(scene, PR, -2.35, 2.35, 0.05, 0.30, 149.15, 149.72, "SandstoneLightDE", yaw=75.0)
    add_box_oriented_portal(scene, PR, -2.75, 2.75, 0.02, 0.46, 149.72, 150.22, "StoneCorniceLightDE", yaw=75.0)
    add_box_oriented_portal(scene, PR, -2.55, 2.55, 0.06, 0.36, 150.22, 151.35, "SandstoneWarmDE", yaw=75.0)
    add_quad_world(scene, PR(-1.95, 0.40, 150.42), PR(1.95, 0.40, 150.42), PR(1.95, 0.40, 151.12), PR(-1.95, 0.40, 151.12),
                   "DarkBronzeDE", expected_n=(pr_nx, 0.0, pr_nz), uv_scale=1.5)
    add_box_oriented_portal(scene, PR, -2.95, 2.95, 0.0, 0.52, 151.35, 151.78, "StoneCorniceLightDE", yaw=75.0)
    # segmental pediment + volute scrolls + obelisk
    for sgn in (-1.0, 1.0):
        add_scroll_disc(scene, *PR(sgn * 2.05, 0.12, 150.55), pr_nx, pr_nz, 0.50, thick=0.22, mat="SandstoneWarmDE", segs=7)
        add_tri_world(scene, PR(0.0, 0.24, 152.95), PR(sgn * 2.95, 0.24, 151.78), PR(sgn * 1.55, 0.24, 151.78),
                      "SandstoneLightDE", (pr_nx, 0.0, pr_nz), uv_scale=2.0)
    add_box_oriented_portal(scene, PR, -0.52, 0.52, 0.0, 0.46, 151.78, 153.65, "SandstoneWarmDE", yaw=75.0)
    add_box_oriented_portal(scene, PR, -0.66, 0.66, 0.0, 0.52, 153.65, 154.08, "StoneCorniceLightDE", yaw=75.0)
    ox_p = pr_x + pr_nx * 0.25; oz_p = pr_z + pr_nz * 0.25
    add_cyl_world(scene, ox_p, oz_p, 154.05, 155.75, 0.36, "SandstoneLightDE", segs=6)
    add_cone_world(scene, ox_p, oz_p, 155.75, 157.9, 0.36, 0.05, "CopperGreenDE", segs=6, uv_scale=2.0)
    add_shop_fascia(scene, pr_x + pr_nx * 0.25, 151.0, pr_z + pr_nz * 0.25, pr_nx, pr_nz, 3.2, 0.48, "SignAltmarktDE", depth=0.14)

    add_oriented_prism(scene, 7136.0, -7060.0, 14.7, 5.7, -175.0, y_bk_sk, y_bk_pl, "SandstoneDarkDE", uv_scale=3.0, cap=False)
    add_oriented_prism(scene, 7136.0, -7060.0, 14.7, 5.7, -175.0, y_bk_pl, y_bk_eave - 0.6, "plaster_cream_de", uv_scale=3.0, cap=False)
    add_oriented_prism(scene, 7136.0, -7060.0, 15.0, 6.0, -175.0, y_bk_eave - 0.6, y_bk_eave, "StoneCorniceLightDE", uv_scale=2.4, cap=True, cap_mat="roof_slate_de")
    add_oriented_window_rows(scene, 7136.0, -7060.0, 14.7, 5.7, -175.0, [(146.0, 3.3), (149.6, 3.3), (153.2, 3.3), (156.8, 3.3), (160.0, 2.6)],
                            "plaster_cream_de", bay_target=3.4, recess=0.15, win_h_frac=0.64, win_w_frac=0.46)
    add_ribbon_glass_edges(scene, orect_corners(7136.0, -7060.0, 14.8, 5.8, -175.0), [(146.2, 149.4)], offset=0.08, uv_pane=(0.06, 0.04, 0.94, 0.46))
    scene.register_collision_box("haus_altmarkt_a", "building", 7122.5, -7056.0, 11.7, 9.7, -15.0, y_bk_sk, 18.5)
    scene.register_collision_box("haus_altmarkt_b", "building", 7136.0, -7060.0, 14.7, 5.7, -175.0, y_bk_sk, 18.5)

    # ---- 3. Soez 2 block (xazH 15-pt footprint, h 19.3) ----
    p_sz = clean_poly([p for p in next(b for b in gt["buildings"] if b["id"] == "Building_DEHE06180000xazH")["polygon_world"]])
    y_sz_sk = 143.2
    y_sz_eave = 161.0
    extrude_poly_walls(scene, p_sz, y_sz_sk, 144.2, "plinth_dark_de", uv_scale=3.0)
    extrude_poly_walls(scene, p_sz, 144.2, y_sz_eave - 0.6, "plaster_cream_de", uv_scale=3.0)
    extrude_poly_walls(scene, offset_ring(p_sz, 0.28), y_sz_eave - 0.6, y_sz_eave, "StoneCorniceLightDE", uv_scale=2.4)
    cap_poly_roof(scene, p_sz, y_sz_eave, "roof_slate_de", uv_scale=3.6)
    add_poly_window_rows(scene, p_sz, [(146.6, 3.3), (150.2, 3.3), (153.8, 3.3), (157.3, 3.3)],
                         "plaster_cream_de", bay_target=3.6, min_edge=4.0, recess=0.16, win_h_frac=0.64, win_w_frac=0.46)
    add_ribbon_glass_edges(scene, p_sz, [(146.8, 150.0)], offset=0.10, uv_pane=(0.06, 0.04, 0.94, 0.46), min_edge=4.0)
    add_flat_roof_hvac(scene, 7136.0, 7152.0, -7110.0, -7092.0, y_sz_eave + 0.05, seed=5041, n_units=2)
    p_ea, p_eb = p_sz[5], p_sz[6]
    smx, smz = 0.5 * (p_ea[0] + p_eb[0]), 0.5 * (p_ea[1] + p_eb[1])
    sex, sez = p_eb[0] - p_ea[0], p_eb[1] - p_ea[1]
    sel = math.hypot(sex, sez) or 1.0
    snx, snz = sez / sel, -sex / sel
    if (smx - 7144.4) * snx + (smz + 7099.5) * snz < 0:
        snx, snz = -snx, -snz
    add_shop_fascia(scene, smx + snx * 0.32, 146.9, smz + snz * 0.32, snx, snz, 4.4, 1.05, "SignSoezDE", depth=0.18)
    scene.register_collision_box("soez2_block", "building", 7144.4, -7099.5, 24.0, 20.0, -16.0, y_sz_sk, 19.0, footprint_xz=p_sz)

    # ---- 4. Altmarkt plaza paving (edge-clipped, expanded to building fronts) + Die Freiheit + Markthalle apron ----
    alt_poly = [(7148.6, -7078.8), (7149.8, -7069.2), (7157.0, -7068.7), (7166.5, -7069.4), (7193.5, -7069.8),
                (7190.0, -7078.5), (7182.0, -7086.0), (7175.8, -7091.3), (7153.0, -7092.6), (7150.0, -7086.3)]
    add_poly_paving(scene, alt_poly, mats=("granite_de", "cobble_blue_de", "block_warm_de"), cell=1.6, lift=0.032, seed=7)
    # Die Freiheit cobbled street spine between Markthalle forecourt/Haus am Altmarkt and Altmarkt
    die_poly = [(7101.0, -7081.0), (7126.0, -7081.0), (7126.5, -7071.5), (7117.0, -7064.0), (7100.5, -7065.0)]
    add_poly_paving(scene, die_poly, mats=("cobble_blue_de", "cobble_cool_de", "granite_de"), cell=1.9, lift=0.028, seed=8)
    # Markthalle SE sidewalk apron + wide forecourt plaza (auto-clipped vs asphalt strip)
    c0m = (7054.5, -7067.9)
    c1m = (7102.7, -7051.2)
    exm, ezm = c1m[0] - c0m[0], c1m[1] - c0m[1]
    Lm = math.hypot(exm, ezm) or 1.0
    uxm, uzm = exm / Lm, ezm / Lm
    add_rect_paving_safe(scene, c0m[0], c0m[1], uxm, uzm, 0.02, 0.40, 0.55, 3.45, cell=1.4, lift=0.030,
                         mats=("cobble_blue_de", "granite_de"), seed=9)
    add_rect_paving_safe(scene, c0m[0], c0m[1], uxm, uzm, 0.45, 0.73, 0.55, 14.2, cell=1.5, lift=0.030,
                         mats=("cobble_blue_de", "granite_de", "block_warm_de"), seed=11)
    add_rect_paving_safe(scene, c0m[0], c0m[1], uxm, uzm, 0.77, 0.97, 0.55, 2.55, cell=1.4, lift=0.030,
                         mats=("cobble_blue_de", "granite_de"), seed=12)
    add_rect_paving_safe(scene, c0m[0], c0m[1], uxm, uzm, 0.08, 0.42, 3.55, 8.4, cell=1.5, lift=0.028,
                         mats=("cobble_blue_de", "granite_de"), seed=13)

    # Altmarkt furniture: Zisselbrunnen (OSM way/421511630 at 7167.5,-7080.69) proud in the plaza,
    # info stele along Die Freiheit edge, clipped hedges along S & NE rims (clear sightlines from CAM05 east to fountain)
    add_fountain(scene, 7167.5, -7080.69, r=3.0, rim_h=0.55)
    gy_st = float(scene.ground_y(7151.0, -7069.8))
    add_box_world(scene, 7150.55, 7151.45, gy_st - 0.5, gy_st + 2.35, -7070.15, -7069.35, "DarkBronzeDE", 2.0)
    add_box_world(scene, 7150.35, 7151.65, gy_st + 2.35, gy_st + 2.55, -7070.35, -7069.15, "GalvSteelDE", 2.0)
    add_quad_world(scene, (7150.50, gy_st + 0.9, -7069.33), (7151.50, gy_st + 0.9, -7069.33),
                   (7151.50, gy_st + 2.25, -7069.33), (7150.50, gy_st + 2.25, -7069.33),
                   "SignAltmarktDE", uv_scale=1.0, expected_n=(0, 0, 1), uv_rect=(0.0, 0.0, 1.0, 1.0))
    add_hedge_safe(scene, [(7155.0, -7090.8), (7160.0, -7090.5), (7164.0, -7090.8)], height=0.95, width=0.68, seed=21)
    add_hedge_safe(scene, [(7170.8, -7068.3), (7175.0, -7064.6), (7179.2, -7060.6)], height=0.95, width=0.66, seed=22)

    # ---- 5. Tram corridor rails + refined catenary masts/wires/cross-spans ----
    track_pts = [(7083.5, -7189.9), (7111.1, -7169.3), (7126.6, -7157.4), (7137.3, -7149.1), (7147.8, -7140.7),
                 (7156.0, -7133.8), (7164.1, -7126.7), (7167.6, -7123.7), (7183.0, -7108.6), (7197.5, -7094.1),
                 (7202.7, -7089.8), (7214.6, -7077.4), (7237.0, -7056.4), (7285.6, -7018.5)]
    add_tram_track(scene, track_pts, bed_w=2.75, gauge_half=0.72)
    second_track = [(7195.5, -7092.2), (7200.5, -7086.8), (7204.1, -7083.1), (7212.3, -7074.5), (7223.2, -7063.8), (7283.6, -7015.9)]
    add_tram_track(scene, second_track, bed_w=2.75, gauge_half=0.72)
    # Catenary masts: validated off-asphalt incl. two flanking the new Altmarkt tram platforms
    masts = [(7114.9, -7168.2), (7129.4, -7157.4), (7143.0, -7145.7), (7157.6, -7134.9), (7171.2, -7123.2),
             (7184.9, -7111.5), (7198.5, -7099.8)]
    for (mx, mz) in masts:
        add_catenary_mast(scene, mx, mz, track_pts, height=8.6, second_pts=second_track if mz > -7110 else None)
    # extra masts on platform edges
    for (mx, mz) in ((7165.26, -7117.07), (7178.26, -7104.61), (7192.05, -7092.99)):
        add_catenary_mast(scene, mx, mz, track_pts, height=8.6, second_pts=second_track)
    add_wire_polyline(scene, track_pts, h_above=5.86)
    add_wire_polyline(scene, second_track, h_above=5.86)
    # overhead cross-span wires linking opposite poles
    for (m1, m2) in (((7171.2, -7123.2), (7170.67, -7111.88)), ((7184.9, -7111.5), (7185.11, -7098.04)),
                     ((7157.6, -7134.9), (7160.57, -7121.57))):
        add_cross_span(scene, m1, m2, height=8.10)

    # ---- 6. Altmarkt tram stop: raised platforms w/ yellow tactile edges, 2 glass shelters, NVV pylons, sign mast ----
    p_ax, p_az = 7164.1, -7126.7
    p_ux, p_uz = 0.722, 0.692
    add_tram_platform(scene, p_ax, p_az, p_ux, p_uz, 0.0, 38.0, -4.3, -1.35, h=0.24, seg_len=2.6,
                      mat_top="block_warm_de", mat_side="granite_de", tactile_edge="hi")
    add_tram_platform(scene, p_ax, p_az, p_ux, p_uz, 0.0, 36.0, 4.3, 6.6, h=0.24, seg_len=2.6,
                      mat_top="block_warm_de", mat_side="granite_de", tactile_edge="lo")
    # yellow tactile warning bars at platform ends / crossing approach
    for (t0_, t1_, o0_, o1_) in ((1.0, 2.6, -4.05, -1.6), (0.6, 2.2, 4.5, 6.4)):
        pts_t = [(p_ax + p_ux * t0_ - p_uz * o0_, p_az + p_uz * t0_ + p_ux * o0_),
                 (p_ax + p_ux * t1_ - p_uz * o0_, p_az + p_uz * t1_ + p_ux * o0_),
                 (p_ax + p_ux * t1_ - p_uz * o1_, p_az + p_uz * t1_ + p_ux * o1_),
                 (p_ax + p_ux * t0_ - p_uz * o1_, p_az + p_uz * t0_ + p_ux * o1_)]
        q_t = [(px_, float(fsb.hgt_at(px_, pz_)) + 0.24 + 0.014, pz_) for (px_, pz_) in pts_t]
        add_quad_world(scene, q_t[0], q_t[1], q_t[2], q_t[3], "TactileYellowDE", uv_scale=1.4, expected_n=(0, 1, 0))
    # Two glass shelters placed on the raised platforms (yaw 43.8 = along track)
    def w_to(t, o):
        return (p_ax + p_ux * t - p_uz * o, p_az + p_uz * t + p_ux * o)
    # yaw convention in mapkit props: local +X -> world (cos(yaw), -sin(yaw)); local +Y (glass back) -> (-sin(yaw), -cos(yaw))
    # platform west (offsets -4.3..-1.35): goal yaw = -43.8 (local +X along +track, local +Y toward outer/west side)
    # platform east (offsets +4.3..+6.6): goal yaw = 136.2 (back wall toward east outer side, open front faces track)
    for (t_, o_, syaw) in ((11.5, -2.85, -43.8), (18.7, 5.45, 136.2)):
        sx, sz = w_to(t_, o_)
        try:
            scene.add_bus_shelter((sx, sz), yaw=syaw, bays=2, style="de_glass_dark")
        except Exception as exc:
            print("  [warn] shelter skipped:", exc)
    # NVV stop pylons moved cleanly onto platforms so their colliders survive
    for (t_, o_, pyaw) in ((2.0, -3.15, 130.0), (22.0, 5.55, 220.0), (33.0, -3.10, 130.0), (27.5, 5.55, 220.0)):
        px_, pz_ = w_to(t_, o_)
        try:
            furniture_de.add_nvv_stop_pylon(scene, pos_xz=(px_, pz_), yaw=pyaw)
        except Exception as exc:
            print("  [warn] pylon skipped:", exc)
    # NVV blue stop sign on lamp mast near south platform end
    lx_, lz_ = w_to(-2.5, -3.6)
    add_simple_lamp(scene, lx_, lz_, height=7.6)
    add_shop_fascia(scene, lx_ + 0.04, 6.9, lz_ - 0.04, 0.64, -0.77, 2.2, 0.55, "SignNvvDE", depth=0.10)

    # ---- 7. Props & trees in Block D (Altmarkt cafe terraces, market stalls, benches, planters) ----
    props_D = [
        # Altmarkt rim furniture kept clear of the CAM05 -> Zisselbrunnen east sightline
        ("bench", 7145.0, -7074.0), ("bench", 7163.0, -7077.0), ("bench", 7158.5, -7088.0), ("bench", 7132.0, -7081.0),
        ("planter", 7147.0, -7070.5), ("planter", 7164.6, -7087.5), ("planter", 7110.0, -7067.0),
        ("post", 7164.4, -7086.0),
        # Markthalle forecourt strolling props
        ("bench", 7045, -7066), ("bench", 7042, -7062), ("bench", 7112, -7062), ("bench", 7114, -7066),
        ("planter", 7052, -7070), ("planter", 7042, -7065), ("planter", 7118, -7060), ("planter", 7058, -7072),
        ("post", 7056, -7074),
        ("lamp", 7055, -7070), ("lamp", 7040, -7074), ("lamp", 7108, -7068), ("lamp", 7118, -7020),
        ("lamp", 7146.2, -7069.5), ("lamp", 7166.5, -7093.0), ("lamp", 7175.5, -7072.5), ("lamp", 7120.0, -7072.0),
        ("bollard", 7044, -7070), ("bollard", 7114, -7063), ("bollard", 7118, -7058), ("bollard", 7144, -7074),
        ("bollard", 7156, -7074), ("bollard", 7161, -7089), ("bollard", 7166, -7092),
        ("sign", 7046, -7071), ("sign", 7112, -7064), ("sign", 7153, -7071), ("sign", 7164, -7093),
        # outdoor cafe terraces (umbrella tables) under 18vSL cafe frontage & Die Freiheit
        ("cafe", 7152.0, -7069.8), ("cafe", 7156.4, -7069.6), ("cafe", 7162.0, -7074.0),
        ("cafe", 7120.0, -7069.0), ("cafe", 7111.0, -7056.5), ("cafe", 7089.0, -7063.0),
        # market stalls along Markthalle apron and south Altmarkt rim
        ("stall", 7084.0, -7066.0), ("stall", 7115.0, -7056.0), ("stall", 7159.5, -7097.8),
        # tram platform benches
        ("bench", 7176.2, -7119.1), ("bench", 7176.0, -7107.4),
    ]
    trees_D = [(7050, -7072), (7040, -7068), (7110, -7065), (7115, -7025), (7152, -7070), (7140, -7075),
               (7160, -7095), (7148.0, -7077.5), (7165, -7100), (7176, -7115),
               (7160, -7128), (7165, -7120), (7085, -7075), (7112, -7058), (7122, -7062), (7132, -7068),
               (7100, -7088), (7084, -7066), (7040, -7055),
               (7172.0, -7070.8), (7164.0, -7089.0), (7174.5, -7064.0)]
    place_props(scene, "D", props_D, trees_D, [(7167.5, -7080.7), (7160.0, -7076.0), (7112.0, -7062.0), (7044.0, -7064.0)], seed_base=4)

    # ---- 8. Regular LoD2 buildings in Block D (std full-height windows + shopfronts/awnings) ----
    regs = [b for b in non_hero if blk_of(b["cx"], b["cz"]) == "D"]
    for bi, b in enumerate(regs):
        near_alt = math.hypot(b["cx"] - 7160.0, b["cz"] + 7080.0) < 92.0
        add_safe_lod2(scene, b, gt["bbox"], idx=bi + 75, detail="std", max_bays_long=4, roof_props=near_alt)
    sanitize_collisions(scene)

    out_glb = os.path.join(LANDMARKS_DIR, "ks005_altmarkt_markthalle.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks005_altmarkt_markthalle_manifest.json")
    ok, rep = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB4 altmarkt] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} errors={rep['errors'][:5]}")
    return {"scene": scene, "rep": rep, "glb": out_glb, "id": "ks005_altmarkt_markthalle", "name": "KS-005 Markthalle, Altmarkt & Tram Corridor"}


# ==============================================================================
# GLB 5: Regierungsprasidium, Hansa-Haus Complex & East Blocks
# ==============================================================================

def build_rp_hansa_east(gt, non_hero):
    scene = MapScene("ks005_rp_hansa_east", tiles=TILES, anchor_xz=(7180.0, -7160.0), radius=280.0)
    register_custom_materials(scene)
    fsb = scene.fsb

    # ---- 1. Regierungsprasidium main wing (xae5 7-pt poly, h=36.56, gz 140.4) ----
    p5 = clean_poly([p for p in next(b for b in gt["buildings"] if b["id"] == "Building_DEHE06180000xae5")["polygon_world"]])
    y_rp_sk = 138.6
    y_rp_pl = 144.6
    y_rp_eave = 168.0
    extrude_poly_walls(scene, p5, y_rp_sk, y_rp_pl, "SandstoneDarkDE", uv_scale=3.2)
    extrude_poly_walls(scene, p5, y_rp_pl, y_rp_eave - 1.2, "SandstoneWarmDE", uv_scale=3.2)
    extrude_poly_walls(scene, offset_ring(p5, 0.30), y_rp_eave - 1.2, y_rp_eave - 0.5, "SandstoneLightDE", uv_scale=3.0)
    extrude_poly_walls(scene, offset_ring(p5, 0.65), y_rp_eave - 0.5, y_rp_eave + 0.25, "StoneCorniceLightDE", uv_scale=2.6)
    # slate hipped roof: flared low skirt + main pitched body + raised continuous ridge
    poly_roof_base = offset_ring(p5, 0.25)
    extrude_poly_walls(scene, poly_roof_base, y_rp_eave + 0.25, y_rp_eave + 1.5, "SlateDarkDE", uv_scale=3.2)
    cap_poly_roof(scene, p5, y_rp_eave + 0.25, "SlateDarkDE", uv_scale=4.0)
    rp_c = orect_corners(7216.0, -7138.4, 47.0, 8.5, -50.6)
    extrude_poly_walls(scene, rp_c, y_rp_eave + 1.5, y_rp_eave + 4.9, "SlateDarkDE", uv_scale=3.2)
    cap_poly_roof(scene, rp_c, y_rp_eave + 4.9, "SlateDarkDE", uv_scale=4.0)
    # continuous ridge cresting rail
    add_oriented_box(scene, 7216.0, -7138.4, -50.6, -22.0, 22.0, y_rp_eave + 4.82, y_rp_eave + 5.18, -0.18, 0.18,
                     "SlateDarkDE", 2.4, skip_bottom=True)
    for k in range(5):
        su_ = (k - 2) * 9.5
        r_rp = math.radians(-50.6)
        cx_cr = 7216.0 + math.cos(r_rp) * su_
        cz_cr = -7138.4 + math.sin(r_rp) * su_
        add_cone_world(scene, cx_cr, cz_cr, y_rp_eave + 5.15, y_rp_eave + 6.65, 0.26, 0.03, "CopperGreenDE", segs=6, uv_scale=1.8)
    # window rows along polygon edges (6 full storeys)
    add_poly_window_rows(scene, p5, [(146.4, 3.5), (150.6, 3.5), (154.8, 3.5), (159.0, 3.5), (163.0, 4.0)],
                         "SandstoneWarmDE", bay_target=3.4, min_edge=5.0, recess=0.20, win_h_frac=0.66, win_w_frac=0.42)
    # roof dormers along wing
    r_rp = math.radians(-50.6)
    ux_r, uz_r = math.cos(r_rp), math.sin(r_rp)
    vx_r, vz_r = -uz_r, ux_r
    for k in range(9):
        su = (k - 4) * 4.8
        for sgn in (-1.0, 1.0):
            dxp = 7216.0 + ux_r * su + vx_r * sgn * 4.6
            dzp = -7138.4 + uz_r * su + vz_r * sgn * 4.6
            add_oriented_box(scene, dxp, dzp, -50.6, -0.95, 0.95, y_rp_eave + 0.9, y_rp_eave + 3.9, -1.1, 1.1, "SandstoneLightDE", 2.2)
            add_oriented_box(scene, dxp, dzp, -50.6, -1.1, 1.1, y_rp_eave + 3.9, y_rp_eave + 4.15, -1.25, 1.25, "SlateDarkDE", 2.0)
            add_gothic_window(scene, dxp + vx_r * sgn * 1.12, y_rp_eave + 1.3, dzp + vz_r * sgn * 1.12, vx_r * sgn, vz_r * sgn, 1.15, 2.1)
    # facade pilasters every ~3.4m along long edges + quoins
    n_p5 = len(p5)
    for i in range(n_p5):
        p0, p1 = p5[i], p5[(i + 1) % n_p5]
        Le = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if Le < 6.0:
            continue
        ux, uz = (p1[0] - p0[0]) / Le, (p1[1] - p0[1]) / Le
        nx, nz = uz, -ux
        yaw_e = math.degrees(math.atan2(uz, ux))
        nb = max(2, int(round(Le / 3.4)))
        for k in range(nb + 1):
            t = k / float(nb)
            add_oriented_box(scene, p0[0] + ux * Le * t + nx * 0.14, p0[1] + uz * Le * t + nz * 0.14, yaw_e,
                             -0.22, 0.22, y_rp_pl, y_rp_eave - 0.8, -0.16, 0.10, "SandstoneLightDE", 2.0, skip_bottom=True)
        # belt courses between storeys
        for yy in (148.6, 152.8, 157.0, 161.4):
            add_oriented_box(scene, 0.5 * (p0[0] + p1[0]) + nx * 0.10, 0.5 * (p0[1] + p1[1]) + nz * 0.10, yaw_e,
                             -Le * 0.5, Le * 0.5, yy - 0.13, yy + 0.13, -0.08, 0.12, "SandstoneLightDE", 2.4, skip_bottom=True)

    # ---- Projecting sandstone entrance portico on the Altmarkt-facing short end (edge e1, mid 7198.75,-7117.3) ----
    pt_a = (7192.9, -7122.1)
    pt_b = (7204.6, -7112.5)
    pL = math.hypot(pt_b[0] - pt_a[0], pt_b[1] - pt_a[1])
    ptx, ptz = (pt_b[0] - pt_a[0]) / pL, (pt_b[1] - pt_a[1]) / pL
    pnx, pnz = -0.634, 0.773
    pmx, pmz = 0.5 * (pt_a[0] + pt_b[0]), 0.5 * (pt_a[1] + pt_b[1])

    def PP(s, d, y):
        return (pmx + ptx * s + pnx * d, y, pmz + ptz * s + pnz * d)

    # broad steps descending from plinth (144.6) to street (~143.15): 4 treads
    for k in range(4):
        d_n = 1.55 + k * 0.68
        d_f = d_n + 0.68
        y_t = 144.55 - 0.36 * k
        add_box_oriented_portal(scene, PP, -5.1 - 0.10 * k, 5.1 + 0.10 * k, d_n, d_f, y_t - 0.5, y_t,
                                "StoneCorniceLightDE" if k == 0 else "SandstoneLightDE", yaw=0.0)
    # stylobate landing slab (top 144.6) from d=0..1.6, s -4.9..4.9
    add_box_oriented_portal(scene, PP, -4.95, 4.95, 0.0, 1.65, 143.3, 144.62, "SandstoneDarkDE", yaw=0.0)
    add_box_oriented_portal(scene, PP, -5.05, 5.05, 0.0, 1.75, 144.55, 144.74, "StoneCorniceLightDE", yaw=0.0)
    # 4 monumental front columns + 2 back wall pilasters
    for s_c in (-3.85, -1.28, 1.28, 3.85):
        cx_c, cz_c = PP(s_c, 2.95, 144.7)[0], PP(s_c, 2.95, 144.7)[2]
        add_box_world(scene, cx_c - 0.48, cx_c + 0.48, 144.6, 145.25, cz_c - 0.48, cz_c + 0.48, "StoneCorniceLightDE", 2.0, skip_bottom=True)
        add_cyl_world(scene, cx_c, cz_c, 145.25, 155.35, 0.37, "SandstoneLightDE", segs=12)
        add_cyl_world(scene, cx_c, cz_c, 145.25, 145.72, 0.44, "StoneCorniceLightDE", segs=12)
        add_box_world(scene, cx_c - 0.48, cx_c + 0.48, 155.35, 155.95, cz_c - 0.48, cz_c + 0.48, "StoneCorniceLightDE", 2.0, skip_bottom=True)
    for s_p in (-4.75, 4.75):
        px_ = pmx + ptx * s_p + pnx * 0.30
        pz_ = pmz + ptz * s_p + pnz * 0.30
        add_oriented_box(scene, px_, pz_, math.degrees(math.atan2(ptz, ptx)), -0.40, 0.40, 144.7, 155.35, -0.22, 0.30,
                         "SandstoneLightDE", 2.0, skip_bottom=True)
    # entablature: architrave + frieze block + cornice slab
    add_box_oriented_portal(scene, PP, -4.95, 4.95, 0.0, 3.75, 155.95, 156.55, "SandstoneLightDE", yaw=0.0)
    add_box_oriented_portal(scene, PP, -4.85, 4.85, 0.0, 3.65, 156.55, 158.05, "SandstoneWarmDE", yaw=0.0)
    add_box_oriented_portal(scene, PP, -5.35, 5.35, 0.0, 4.15, 158.05, 158.85, "StoneCorniceLightDE", yaw=0.0)
    # RE GIERUNGSPRAESIDIUM frieze sign centered on front face of entablature
    add_shop_fascia(scene, pmx + pnx * 3.68, 157.28, pmz + pnz * 3.68, pnx, pnz, 9.2, 1.32, "SignRpDE", depth=0.14)
    # pediment: front triangle + two sloping roof slabs + tympanum recess
    y_ped0, y_ped1 = 158.85, 162.95
    add_tri_world(scene, PP(-5.35, 4.0, y_ped0), PP(5.35, 4.0, y_ped0), PP(0.0, 4.0, y_ped1),
                  "SandstoneLightDE", (pnx, 0.0, pnz), uv_scale=3.0)
    add_tri_world(scene, PP(-3.6, 4.05, y_ped0), PP(3.6, 4.05, y_ped0), PP(0.0, 4.05, y_ped1 - 1.25),
                  "SandstoneDarkDE", (pnx, 0.0, pnz), uv_scale=2.4)
    for sgn in (-1.0, 1.0):
        pA = PP(sgn * 5.35, 4.0, y_ped0)
        pB = PP(0.0, 4.0, y_ped1)
        pC = PP(0.0, 0.25, y_ped1)
        pD = PP(sgn * 5.35, 0.25, y_ped0)
        add_quad_world(scene, pA, pB, pC, pD, "SlateDarkDE", uv_scale=3.0, expected_n=(pnx * 0.4 + sgn * ptx * 0.2, 1.0, pnz * 0.4 + sgn * ptz * 0.2))
        # raking cornice
        add_box_world(scene, pB[0] - (pB[0]-pA[0]) * 0.0 - 0.18, pB[0] + 0.18, y_ped1 - 0.12, y_ped1 + 0.22, pB[2] - 0.18, pB[2] + 0.18,
                      "StoneCorniceLightDE", 1.6, skip_bottom=True)
    # small acroterion + gold urn at pediment apex
    ax_p, az_p = PP(0.0, 1.8, y_ped1 + 0.2)[0], PP(0.0, 1.8, y_ped1 + 0.2)[2]
    add_box_world(scene, ax_p - 0.34, ax_p + 0.34, y_ped1, y_ped1 + 0.62, az_p - 0.34, az_p + 0.34, "StoneCorniceLightDE", 1.8, skip_bottom=True)
    add_cone_world(scene, ax_p, az_p, y_ped1 + 0.62, y_ped1 + 1.85, 0.28, 0.04, "GoldInciseDE", segs=6, uv_scale=1.8)
    # bronze double entrance doors recessed under portico + lanterns
    add_quad_world(scene, PP(-1.65, 0.08, 144.75), PP(1.65, 0.08, 144.75), PP(1.65, 0.08, 150.2), PP(-1.65, 0.08, 150.2),
                   "DarkBronzeDE", expected_n=(pnx, 0.0, pnz), uv_scale=2.2)
    add_quad_world(scene, PP(-0.05, 0.10, 144.75), PP(0.05, 0.10, 144.75), PP(0.05, 0.10, 150.2), PP(-0.05, 0.10, 150.2),
                   "DarkMetalFrameDE", expected_n=(pnx, 0.0, pnz), uv_scale=1.4)
    add_quad_world(scene, PP(-1.85, 0.12, 150.2), PP(1.85, 0.12, 150.2), PP(1.85, 0.12, 150.7), PP(-1.85, 0.12, 150.7),
                   "StoneCorniceLightDE", expected_n=(pnx, 0.0, pnz), uv_scale=1.8)
    for s_l in (-2.4, 2.4):
        lx_, lz_ = PP(s_l, 2.2, 148.8)[0], PP(s_l, 2.2, 148.8)[2]
        add_cyl_world(scene, lx_, lz_, 148.8, 149.35, 0.16, "DarkBronzeDE", segs=8)
        add_cyl_world(scene, lx_, lz_, 149.35, 149.95, 0.22, "WhitePaintDE", segs=8)
    # portico collision
    scene.register_collision_box("rp_portico", "building", pmx + pnx * 2.0, pmz + pnz * 2.0, 10.6, 4.4,
                                 math.degrees(math.atan2(pnz, pnx)), 143.0, 20.0)

    # ---- RP SW corner tower (xae2 17-pt footprint, h=33.88 -> roof_z 176.96) ----
    p2 = clean_poly([p for p in next(b for b in gt["buildings"] if b["id"] == "Building_DEHE06180000xae2")["polygon_world"]])
    y_t_sk = 140.6
    y_t_pl = 143.6
    y_t_shaft = 173.5
    extrude_poly_walls(scene, p2, y_t_sk, y_t_pl, "SandstoneDarkDE", uv_scale=3.0)
    extrude_poly_walls(scene, p2, y_t_pl, y_t_shaft - 4.0, "SandstoneWarmDE", uv_scale=3.0)
    extrude_poly_walls(scene, p2, y_t_shaft - 4.0, y_t_shaft, "SandstoneLightDE", uv_scale=3.0)
    extrude_poly_walls(scene, offset_ring(p2, 0.35), y_t_shaft, y_t_shaft + 0.45, "StoneCorniceLightDE", uv_scale=2.4)
    tcx, tcz = 7205.3, -7123.6
    tc2 = orect_corners(tcx, tcz, 13.4, 10.4, -140.8)
    extrude_poly_walls(scene, tc2, y_t_shaft + 1.2, y_t_shaft + 2.4, "SlateDarkDE", uv_scale=3.2)
    tc3 = orect_corners(tcx, tcz, 9.6, 6.8, -140.8)
    extrude_poly_walls(scene, tc3, y_t_shaft + 2.4, y_t_shaft + 7.0, "SlateDarkDE", uv_scale=3.2)
    cap_poly_roof(scene, tc3, y_t_shaft + 7.0, "SlateDarkDE", uv_scale=4.0)
    tc4 = orect_corners(tcx, tcz, 4.8, 3.2, -140.8)
    extrude_poly_walls(scene, tc4, y_t_shaft + 7.0, y_t_shaft + 9.6, "SlateDarkDE", uv_scale=3.2)
    cap_poly_roof(scene, tc4, y_t_shaft + 9.6, "SlateDarkDE", uv_scale=4.0)
    add_cyl_world(scene, tcx, tcz, y_t_shaft + 9.5, y_t_shaft + 11.0, 0.25, "CopperGreenDE", segs=6)
    add_cone_world(scene, tcx, tcz, y_t_shaft + 11.0, y_t_shaft + 14.2, 0.30, 0.04, "CopperGreenDE", segs=6, uv_scale=2.0)
    t_pts = [(tcx + 6.5, tcz - 1.0), (tcx + 1.0, tcz + 5.0), (tcx - 6.5, tcz + 1.0), (tcx - 1.0, tcz - 5.0)]
    for i in range(4):
        a, b2 = t_pts[i], t_pts[(i + 1) % 4]
        Le = math.hypot(b2[0] - a[0], b2[1] - a[1])
        ux, uz = (b2[0] - a[0]) / Le, (b2[1] - a[1]) / Le
        nx, nz = uz, -ux
        if (0.5 * (a[0] + b2[0]) - tcx) * nx + (0.5 * (a[1] + b2[1]) - tcz) * nz < 0:
            nx, nz = -nx, -nz
        for (yy, rh) in ((146.0, 3.6), (150.4, 3.6), (154.8, 3.6), (159.2, 3.6), (164.0, 4.2)):
            add_window_wall_bays(scene, a[0], a[1], b2[0], b2[1], yy, rh, 2, "SandstoneWarmDE", recess=0.20,
                                 win_h_frac=0.66, win_w_frac=0.40)
        add_clock_face(scene, 0.5 * (a[0] + b2[0]), 171.4, 0.5 * (a[1] + b2[1]), nx, nz, r=1.35)

    # ---- RP NE secondary tower silhouette (square sandstone shaft rising at NE end ~7233.6,-7159.6) ----
    ntx, ntz = 7233.6, -7159.6
    nL, nW, nyaw = 5.8, 6.2, -50.6
    n_sk, n_pl, n_shaft, n_band = 138.9, 142.0, 175.8, 178.0
    add_oriented_prism(scene, ntx, ntz, nL, nW, nyaw, n_sk, n_pl, "SandstoneDarkDE", uv_scale=3.0, cap=False)
    add_oriented_prism(scene, ntx, ntz, nL, nW, nyaw, n_pl, n_shaft - 3.2, "SandstoneWarmDE", uv_scale=3.0, cap=False)
    add_oriented_prism(scene, ntx, ntz, nL, nW, nyaw, n_shaft - 3.2, n_shaft, "SandstoneLightDE", uv_scale=2.8, cap=False)
    add_oriented_prism(scene, ntx, ntz, nL + 0.55, nW + 0.55, nyaw, n_shaft, n_shaft + 0.55, "StoneCorniceLightDE", uv_scale=2.4, cap=False)
    add_oriented_prism(scene, ntx, ntz, nL, nW, nyaw, n_shaft + 0.55, n_band, "SandstoneLightDE", uv_scale=2.8, cap=False)
    add_oriented_prism(scene, ntx, ntz, nL + 0.75, nW + 0.75, nyaw, n_band, n_band + 0.55, "StoneCorniceLightDE", uv_scale=2.4, cap=True, cap_mat="SlateDarkDE")
    # slate stepped pyramid spire
    ny0 = n_band + 0.55
    add_hip_roof(scene, ntx, ntz, nL + 0.3, nW + 0.3, nyaw, ny0, ny0 + 6.4, "SlateDarkDE", overhang=0.22, uv_scale=3.4)
    add_hip_roof(scene, ntx, ntz, nL * 0.56, nW * 0.56, nyaw, ny0 + 4.4, ny0 + 9.6, "SlateDarkDE", overhang=0.12, uv_scale=3.0)
    add_cyl_world(scene, ntx, ntz, ny0 + 9.2, ny0 + 10.6, 0.22, "CopperGreenDE", segs=8)
    add_cone_world(scene, ntx, ntz, ny0 + 10.6, ny0 + 14.4, 0.30, 0.04, "CopperGreenDE", segs=8, uv_scale=2.0)
    add_cyl_world(scene, ntx, ntz, ny0 + 12.4, ny0 + 13.1, 0.26, "GoldInciseDE", segs=8)
    # NE tower windows + clocks on 4 faces
    c_nt = orect_corners(ntx, ntz, nL, nW, nyaw)
    for ei in range(4):
        p0, p1 = c_nt[ei], c_nt[(ei + 1) % 4]
        Le = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) or 1.0
        ux, uz = (p1[0] - p0[0]) / Le, (p1[1] - p0[1]) / Le
        nx, nz = uz, -ux
        for (yy, rh) in ((146.2, 3.6), (150.6, 3.6), (155.0, 3.6), (159.4, 3.6), (164.2, 4.1), (169.0, 3.6)):
            add_window_wall_bays(scene, p0[0], p0[1], p1[0], p1[1], yy, rh, 2, "SandstoneWarmDE", recess=0.2,
                                 win_h_frac=0.66, win_w_frac=0.40)
        mx_f, mz_f = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        add_clock_face(scene, mx_f, 174.2, mz_f, nx, nz, r=1.05)
        # corner pilasters
        add_oriented_box(scene, p0[0] + nx * 0.10, p0[1] + nz * 0.10, math.degrees(math.atan2(uz, ux)), -0.28, 0.28,
                         n_pl, n_shaft, -0.12, 0.14, "SandstoneLightDE", 2.0, skip_bottom=True)
    scene.register_collision_box("rp_ne_tower", "building", ntx, ntz, nL, nW, nyaw, n_sk, 40.0)

    scene.register_collision_box("rp_main_wing", "building", 7216.0, -7138.4, 54.0, 14.6, -50.6, y_rp_sk, 36.0, footprint_xz=p5)
    scene.register_collision_box("rp_sw_tower", "building", 7205.3, -7123.6, 13.4, 10.4, -140.8, y_t_sk, 33.5, footprint_xz=p2)

    # ---- 2. Seamless curved Hansa-Haus / xadP office ribbon (single unified floorplate, zero wing seams) ----
    ox_h, oz_h = 7130.0, -7195.0
    yaw_h = 37.7
    rh = math.radians(yaw_h)
    hux, huz = math.cos(rh), math.sin(rh)
    hvx, hvz = -huz, hux

    def HH(u, v):
        return (ox_h + hux * u + hvx * v, oz_h + huz * u + hvz * v)

    outer_uv = roundrect_uv_pts(-58.2, 59.2, -17.3, 16.6, 12.0, 5.5, 6.5, 4.5, seg=5)
    outer_w = [HH(u, v) for (u, v) in outer_uv]
    core_uv = roundrect_uv_pts(-15.5, 55.2, -15.6, 15.2, 4.5, 4.0, 4.0, 2.5, seg=4)
    core_w = [HH(u, v) for (u, v) in core_uv]
    y_h_sk = 141.0
    y_h_pl = 143.2
    y_h_eave = 165.6
    y_h_core = 170.0
    # base continuous plinth + main ribbon body + continuous cornice + flat roof membrane
    extrude_poly_walls(scene, outer_w, y_h_sk, y_h_pl, "plinth_dark_de", uv_scale=3.2)
    extrude_poly_walls(scene, outer_w, y_h_pl, y_h_eave - 0.9, "HansaTravertineDE", uv_scale=3.4)
    extrude_poly_walls(scene, outer_w, y_h_eave - 0.9, y_h_eave - 0.35, "HansaTravertineWarmDE", uv_scale=3.0)
    extrude_poly_walls(scene, offset_ring(outer_w, 0.28), y_h_eave - 0.35, y_h_eave, "StoneCorniceLightDE", uv_scale=2.8)
    cap_poly_roof(scene, outer_w, y_h_eave, "RoofDarkMembraneDE", uv_scale=4.0)
    # continuous horizontal ribbon glazing bands (ground retail + 5 office floors) on every edge of the curved outline
    add_ribbon_glass_edges(scene, outer_w, [(143.9, 146.6)], offset=0.12, uv_pane=(0.06, 0.04, 0.94, 0.46),
                           min_edge=1.2, mullion_mat="DarkMetalFrameDE")
    add_ribbon_glass_edges(scene, outer_w, [(147.8, 150.3), (151.3, 153.8), (154.8, 157.3), (158.3, 160.8), (161.8, 164.2)],
                           offset=0.12, uv_pane=(0.08, 0.50, 0.92, 0.96), min_edge=1.2, mullion_mat="DarkMetalFrameDE")
    # vertical concrete fins & ground-floor retail mullions along the curved perimeter
    n_ow = len(outer_w)
    acc_u = 0.0
    for i in range(n_ow):
        p0, p1 = outer_w[i], outer_w[(i + 1) % n_ow]
        Le = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if Le < 0.4:
            continue
        ux, uz = (p1[0] - p0[0]) / Le, (p1[1] - p0[1]) / Le
        nx, nz = uz, -ux
        yaw_e = math.degrees(math.atan2(uz, ux))
        npier = max(1, int(round(Le / 7.2)))
        for k in range(npier):
            t = (k + 0.5) / npier if Le < 3.0 else k / float(npier)
            if Le < 3.0 and k > 0:
                break
            px_, pz_ = p0[0] + ux * Le * t + nx * 0.14, p0[1] + uz * Le * t + nz * 0.14
            add_oriented_box(scene, px_, pz_, yaw_e, -0.22, 0.22, y_h_pl, y_h_eave - 0.5, -0.17, 0.13,
                             "HansaTravertineWarmDE", 2.2, skip_bottom=True)
        # horizontal spandrel string shadow line at slab edges (lean single strip per floor)
        for yy in (147.0, 150.6, 154.1, 157.6, 161.1):
            add_quad_world(scene, (p0[0] + nx * 0.15, yy - 0.18, p0[1] + nz * 0.15),
                           (p1[0] + nx * 0.15, yy - 0.18, p1[1] + nz * 0.15),
                           (p1[0] + nx * 0.15, yy + 0.18, p1[1] + nz * 0.15),
                           (p0[0] + nx * 0.15, yy + 0.18, p0[1] + nz * 0.15),
                           "HansaTravertineWarmDE", uv_scale=3.0, expected_n=(nx, 0.0, nz))
    # ground-floor retail entrances along SE tram-facing straight edge (v=-17.3, u 0..34): dark frames + glass doors + canopy
    se_p0 = HH(2.0, -17.3)
    se_p1 = HH(34.0, -17.3)
    se_nx, se_nz = (hvx * -1.0, hvz * -1.0)  # outward normal (0.612, -0.791) toward Altmarkt/tram
    se_mx, se_mz = 0.5 * (se_p0[0] + se_p1[0]), 0.5 * (se_p0[1] + se_p1[1])
    # entrance canopy over retail corner at u=14
    entp = HH(14.0, -17.3)
    add_oriented_box(scene, entp[0] + se_nx * 0.55, entp[1] + se_nz * 0.55, yaw_h + 180.0,
                     -3.2, 3.2, 146.7, 147.05, -0.85, 0.85, "DarkMetalFrameDE", 2.0, skip_bottom=True)
    add_oriented_box(scene, entp[0] + se_nx * 0.55, entp[1] + se_nz * 0.55, yaw_h + 180.0,
                     -2.95, 2.95, 146.65, 146.72, -0.65, 0.65, "THA7WindowAtlasDE", 2.0, skip_bottom=True)
    # individual glazed retail doors + dark anthracite portal frames + canopies + signs across SE frontage (u 2..34)
    retail_bays = [(4.0, (36, 44, 52), "HANSA APOTHEKE", (188, 36, 32)),
                   (11.0, (48, 38, 30), "CAFE HANSA", (128, 42, 28)),
                   (18.0, (28, 44, 40), "BUCHHANDLUNG", (30, 86, 58)),
                   (25.0, (40, 38, 58), "OPTIK KASSEL", (34, 54, 116)),
                   (31.0, (52, 34, 34), "HANSA PASSAGE", (168, 112, 28))]
    for (ub, bg_rgb, stxt, acol) in retail_bays:
        bp = HH(ub, -17.3)
        bx_, bz_ = bp[0] + se_nx * 0.24, bp[1] + se_nz * 0.24
        yaw_b = yaw_h + 180.0
        # recessed dark portal surround
        add_oriented_box(scene, bx_, bz_, yaw_b, -2.05, 2.05, 143.55, 147.10, -0.10, 0.16, "DarkMetalFrameDE", 2.0, skip_bottom=True)
        # glazed double doors + sidelights
        add_oriented_box(scene, bx_ + se_nx * 0.09, bz_ + se_nz * 0.09, yaw_b, -1.72, 1.72, 143.85, 146.55, -0.04, 0.05,
                         "THA7WindowAtlasDE", 1.8, skip_bottom=True)
        # central transom + door split
        add_oriented_box(scene, bx_ + se_nx * 0.14, bz_ + se_nz * 0.14, yaw_b, -0.06, 0.06, 143.85, 146.55, -0.05, 0.05,
                         "DarkMetalFrameDE", 1.4, skip_bottom=True)
        add_oriented_box(scene, bx_ + se_nx * 0.14, bz_ + se_nz * 0.14, yaw_b, -1.72, 1.72, 145.35, 145.47, -0.05, 0.05,
                         "DarkMetalFrameDE", 1.4, skip_bottom=True)
        # shallow fabric awning in bay accent color (kept <= 0.9 m proud: tram asphalt begins 1.5 m out)
        add_oriented_box(scene, bx_ + se_nx * 0.34, bz_ + se_nz * 0.34, yaw_b, -1.95, 1.95, 146.75, 146.90, -0.46, 0.0,
                         "KvgRedDE" if acol[0] > 120 else ("UmbrellaGreenDE" if acol[1] > acol[0] else "UmbrellaCreamDE"), 2.2, skip_bottom=True)
        add_oriented_box(scene, bx_ + se_nx * 0.84, bz_ + se_nz * 0.84, yaw_b, -1.95, 1.95, 146.06, 146.24, -0.06, 0.06,
                         "DarkMetalFrameDE", 1.8, skip_bottom=True)
        # PIL shop sign fascia above each entrance (tangent = hux,huz along SE facade)
        s_key = scene.mat_bank.make_shop_sign_tex(stxt, bg_rgb=bg_rgb, fg_rgb=(246, 242, 232))
        add_quad_world(scene, (bx_ - hux * 1.62 + se_nx * 0.14, 147.95, bz_ - huz * 1.62 + se_nz * 0.14),
                       (bx_ + hux * 1.62 + se_nx * 0.14, 147.95, bz_ + huz * 1.62 + se_nz * 0.14),
                       (bx_ + hux * 1.62 + se_nx * 0.14, 148.75, bz_ + huz * 1.62 + se_nz * 0.14),
                       (bx_ - hux * 1.62 + se_nx * 0.14, 148.75, bz_ - huz * 1.62 + se_nz * 0.14),
                       s_key, uv_rect=(0.0, 0.0, 1.0, 1.0), expected_n=(se_nx, 0.0, se_nz))
    # HANSA-HAUS main fascia on the curved SE arc facing tram/Altmarkt
    hf = HH(18.0, -17.3)
    add_shop_fascia(scene, hf[0] + se_nx * 0.32, 150.25, hf[1] + se_nz * 0.32, se_nx, se_nz, 10.2, 1.18, "SignHansaDE", depth=0.24)
    # secondary entrance fascia on SW arc facing Martinsplatz
    sw_m = HH(-53.0, 0.0)
    add_shop_fascia(scene, sw_m[0] - hux * 0.32, 152.2, sw_m[1] - huz * 0.32, -hux, -huz, 6.4, 0.95, "SignHansaDE", depth=0.20)

    # Central taller 27.8m mass (xadP core) seamlessly rising out of the unified base floorplate
    extrude_poly_walls(scene, core_w, y_h_eave - 0.15, y_h_core - 0.75, "HansaTravertineDE", uv_scale=3.4)
    extrude_poly_walls(scene, core_w, y_h_core - 0.75, y_h_core - 0.25, "HansaTravertineWarmDE", uv_scale=3.2)
    extrude_poly_walls(scene, offset_ring(core_w, 0.26), y_h_core - 0.25, y_h_core + 0.20, "StoneCorniceLightDE", uv_scale=2.6)
    cap_poly_roof(scene, core_w, y_h_core + 0.10, "RoofDarkMembraneDE", uv_scale=4.0)
    # upper-floor ribbon glazing + concrete fins on taller core
    add_ribbon_glass_edges(scene, core_w, [(166.2, 168.5)], offset=0.11, uv_pane=(0.08, 0.50, 0.92, 0.96), min_edge=2.5,
                           mullion_mat="DarkMetalFrameDE")
    add_ribbon_glass_edges(scene, core_w, [(168.9, 169.65)], offset=0.11, uv_pane=(0.08, 0.50, 0.92, 0.96), min_edge=2.5,
                           mullion_mat="DarkMetalFrameDE")
    n_cw = len(core_w)
    for i in range(n_cw):
        p0, p1 = core_w[i], core_w[(i + 1) % n_cw]
        Le = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if Le < 1.0:
            continue
        ux, uz = (p1[0] - p0[0]) / Le, (p1[1] - p0[1]) / Le
        nx, nz = uz, -ux
        yaw_e = math.degrees(math.atan2(uz, ux))
        npier = max(1, int(round(Le / 6.0)))
        for k in range(npier + 1):
            t = k / float(npier)
            px_, pz_ = p0[0] + ux * Le * t + nx * 0.15, p0[1] + uz * Le * t + nz * 0.15
            add_oriented_box(scene, px_, pz_, yaw_e, -0.24, 0.24, y_h_eave, y_h_core - 0.4, -0.18, 0.12,
                             "HansaTravertineWarmDE", 2.2, skip_bottom=True)
    # roof HVAC + stair penthouse on lower membrane & upper core roofs
    c_xs = [p[0] for p in core_w]; c_zs = [p[1] for p in core_w]
    add_flat_roof_hvac(scene, min(c_xs) + 5.0, max(c_xs) - 5.0, min(c_zs) + 5.5, max(c_zs) - 5.5, y_h_core + 0.14, seed=5051, n_units=4)
    # glazed stair/lift penthouse atop core
    p_house = HH(40.0, 6.0)
    add_oriented_box(scene, p_house[0], p_house[1], yaw_h, -4.5, 4.5, y_h_core + 0.05, y_h_core + 2.65, -3.2, 3.2,
                     "HansaTravertineDE", 2.6, skip_bottom=True)
    add_oriented_box(scene, p_house[0], p_house[1], yaw_h, -4.7, 4.7, y_h_core + 2.65, y_h_core + 2.92, -3.4, 3.4,
                     "StoneCorniceLightDE", 2.2, skip_bottom=True)
    # lower-roof HVAC clusters
    la_p = HH(-36.0, 0.0)
    add_flat_roof_hvac(scene, la_p[0] - 7.0, la_p[0] + 7.0, la_p[1] - 7.0, la_p[1] + 7.0, y_h_eave + 0.05, seed=5052, n_units=2)
    sb_p = HH(-36.0, -10.0)
    add_box_world(scene, sb_p[0] - 2.4, sb_p[0] + 2.4, y_h_eave, y_h_eave + 2.3, sb_p[1] - 2.4, sb_p[1] + 2.4, "HansaTravertineWarmDE", 2.4, skip_bottom=True)
    # single collision box covering unified outer footprint
    ccol = HH(0.5, -0.35)
    scene.register_collision_box("hansa_xadp_unified", "building", ccol[0], ccol[1], 112.0, 31.0, yaw_h, y_h_sk, 28.5,
                                 footprint_xz=outer_w)

    # ---- 3. Curb E + furniture + trees ----
    try:
        scene.add_curb_ribbon([(7258.0, -7228.0), (7272.0, -7246.0)], curb_h=0.12, width=0.19, skirt_depth=0.32, style="granite_de", guard_asphalt=True)
    except Exception as exc:
        print("  [warn] curb E skipped:", exc)
    props_E = [
        ("bench", 7240, -7130), ("bench", 7242, -7202), ("bench", 7248, -7204), ("bench", 7258, -7222), ("bench", 7264, -7228), ("bench", 7240, -7198),
        ("planter", 7242, -7134), ("post", 7244, -7202),
        ("lamp", 7252, -7206), ("lamp", 7248, -7134), ("lamp", 7240, -7190),
        ("bollard", 7250, -7208), ("bollard", 7262, -7226), ("bollard", 7244, -7132),
        ("sign", 7257, -7227), ("sign", 7271, -7245),
    ]
    trees_E = [(7245, -7200), (7260, -7225), (7275, -7245), (7230, -7265), (7240, -7208), (7237, -7134),
               (7242, -7128), (7248, -7210), (7255, -7220), (7265, -7232), (7270, -7238), (7235, -7195),
               (7180, -7130), (7190, -7120), (7200, -7160), (7210, -7170), (7225, -7190), (7260, -7195),
               (7270, -7215), (7230, -7245), (7210, -7250)]
    place_props(scene, "E", props_E, trees_E, [(7245.0, -7202.0), (7245.0, -7132.0)], seed_base=5)
    add_hedge_safe(scene, [(7243.0, -7202.0), (7258.0, -7220.0), (7271.0, -7240.0)], height=1.05, width=0.75, seed=25)

    # ---- 3b. Finanzamt Kassel I west wings (xaqh + xaqb clipped to sector boundary x<=7299.4) ----
    # Built to fill the visible east Altmarkt backdrop (real Finanzamt Kassel I spans x 7247.7..7364.1).
    lod_raw = json.load(open(os.path.join(SECTOR_DIR, "refs", "lod2_ground_truth.json")))
    lod_by_id = {bb["id"]: bb for bb in lod_raw.get("buildings", [])}

    def clip_poly_xmax(poly, xm=7299.4):
        out = []
        n_ = len(poly)
        for i_ in range(n_):
            a_ = poly[i_]
            b_ = poly[(i_ + 1) % n_]
            ina_ = a_[0] <= xm
            inb_ = b_[0] <= xm
            if ina_:
                out.append((float(a_[0]), float(a_[1])))
            if ina_ != inb_:
                t_ = (xm - a_[0]) / (b_[0] - a_[0])
                out.append((xm, float(a_[1] + (b_[1] - a_[1]) * t_)))
        return clean_poly(out)

    # xaqh: angular 2-storey sandstone-fin civic pavilion (h 21.5 from gz 141.52 -> eave 162.5 + flat parapet)
    p_fh = clean_poly(clip_poly_xmax(lod_by_id["Building_DEHE06180000xaqh"]["convex_hull_world"], 7299.4))
    y_fh_sk, y_fh_pl, y_fh_eave, y_fh_top = 140.6, 142.4, 162.2, 163.0
    extrude_poly_walls(scene, p_fh, y_fh_sk, y_fh_pl, "SandstoneDarkDE", uv_scale=3.2)
    extrude_poly_walls(scene, p_fh, y_fh_pl, y_fh_eave - 3.0, "TravertineCreamDE", uv_scale=3.2)
    extrude_poly_walls(scene, p_fh, y_fh_eave - 3.0, y_fh_eave - 0.3, "HansaTravertineWarmDE", uv_scale=3.0)
    extrude_poly_walls(scene, offset_ring(p_fh, 0.26), y_fh_eave - 0.3, y_fh_eave + 0.35, "StoneCorniceLightDE", uv_scale=2.6)
    cap_poly_roof(scene, p_fh, y_fh_eave + 0.35, "RoofDarkMembraneDE", uv_scale=4.0)
    # vertical sandstone fins + window bands along all edges facing west/south/north; full-height glazed curtain bays
    add_poly_window_rows(scene, p_fh, [(146.2, 3.6), (151.4, 3.7), (156.8, 3.7)], "TravertineCreamDE",
                         bay_target=4.1, min_edge=4.0, max_bays=12, recess=0.22, win_h_frac=0.68, win_w_frac=0.52)
    n_fh = len(p_fh)
    for i_ in range(n_fh):
        p0_, p1_ = p_fh[i_], p_fh[(i_ + 1) % n_fh]
        Le_ = math.hypot(p1_[0] - p0_[0], p1_[1] - p0_[1])
        if Le_ < 1.5:
            continue
        ux_, uz_ = (p1_[0] - p0_[0]) / Le_, (p1_[1] - p0_[1]) / Le_
        nx_, nz_ = uz_, -ux_
        if (0.5 * (p0_[0] + p1_[0]) - 7265.0) * nx_ + (0.5 * (p0_[1] + p1_[1]) + 7070.0) * nz_ < 0:
            nx_, nz_ = -nx_, -nz_
        yaw_e_ = math.degrees(math.atan2(uz_, ux_))
        nb_ = max(2, int(round(Le_ / 4.1)))
        for k_ in range(nb_ + 1):
            t_ = k_ / float(nb_)
            add_oriented_box(scene, p0_[0] + ux_ * Le_ * t_ + nx_ * 0.18, p0_[1] + uz_ * Le_ * t_ + nz_ * 0.18, yaw_e_,
                             -0.26, 0.26, y_fh_pl, y_fh_eave - 0.3, -0.18, 0.14, "SandstoneWarmDE", 2.2, skip_bottom=True)
        for yy_ in (145.4, 150.4, 155.6, 160.7):
            add_oriented_box(scene, 0.5 * (p0_[0] + p1_[0]) + nx_ * 0.12, 0.5 * (p0_[1] + p1_[1]) + nz_ * 0.12, yaw_e_,
                             -Le_ * 0.5, Le_ * 0.5, yy_ - 0.16, yy_ + 0.16, -0.09, 0.12, "StoneCorniceLightDE", 2.4, skip_bottom=True)
    # ground floor glazed public entrance band on SW facade facing Altmarkt square
    add_poly_window_rows(scene, p_fh, [(143.1, 2.6)], "TravertineCreamDE", bay_target=3.0, min_edge=3.4, max_bays=14,
                         recess=0.10, win_h_frac=0.78, win_w_frac=0.66, uv_pane=(0.06, 0.04, 0.94, 0.46))
    # flat-roof parapet penthouse + HVAC plant
    add_flat_roof_hvac(scene, 7262.0, 7292.0, -7072.0, -7056.0, y_fh_top + 0.05, seed=5071, n_units=2)
    # crisp FINANZAMT fascia on the Altmarkt-facing SW edge
    fh_mid = (7260.5, -7074.6)
    add_shop_fascia(scene, fh_mid[0] - 0.35, 149.6, fh_mid[1] - 5.4, -0.66, -0.75, 5.4, 0.82, "SignFinanzamtDE", depth=0.16)
    scene.register_collision_box("finanzamt_west_xaqh", "building", 7274.0, -7065.5, 46.0, 30.0, 35.0, y_fh_sk, 21.5,
                                 footprint_xz=p_fh)

    # xaqb: curved 4-storey sandstone/limestone office ribbon clipped at sector boundary (h 26.0 from gz 141.95)
    p_fb = clean_poly(clip_poly_xmax(lod_by_id["Building_DEHE06180000xaqb"]["convex_hull_world"], 7299.4))
    y_fb_pl, y_fb_eave = 142.4, 166.4
    extrude_poly_walls(scene, p_fb, 140.2, y_fb_pl, "SandstoneDarkDE", uv_scale=3.2)
    extrude_poly_walls(scene, p_fb, y_fb_pl, y_fb_eave - 3.2, "TravertineCreamDE", uv_scale=3.3)
    extrude_poly_walls(scene, p_fb, y_fb_eave - 3.2, y_fb_eave - 0.35, "HansaTravertineWarmDE", uv_scale=3.1)
    extrude_poly_walls(scene, offset_ring(p_fb, 0.30), y_fb_eave - 0.35, y_fb_eave + 0.25, "StoneCorniceLightDE", uv_scale=2.6)
    cap_poly_roof(scene, p_fb, y_fb_eave + 0.25, "RoofDarkMembraneDE", uv_scale=4.0)
    # continuous ribbon glazing bands (ground entrance + 5 floors) on every visible edge
    add_ribbon_glass_edges(scene, p_fb, [(143.4, 146.4)], offset=0.12, uv_pane=(0.06, 0.04, 0.94, 0.46), min_edge=3.0)
    add_ribbon_glass_edges(scene, p_fb, [(148.0, 150.6), (151.6, 154.2), (155.2, 157.8), (158.8, 161.4), (162.3, 164.9)],
                           offset=0.12, uv_pane=(0.08, 0.50, 0.92, 0.96), min_edge=3.0)
    n_fb = len(p_fb)
    for i_ in range(n_fb):
        p0_, p1_ = p_fb[i_], p_fb[(i_ + 1) % n_fb]
        Le_ = math.hypot(p1_[0] - p0_[0], p1_[1] - p0_[1])
        if Le_ < 1.4:
            continue
        ux_, uz_ = (p1_[0] - p0_[0]) / Le_, (p1_[1] - p0_[1]) / Le_
        nx_, nz_ = uz_, -ux_
        if (0.5 * (p0_[0] + p1_[0]) - 7282.0) * nx_ + (0.5 * (p0_[1] + p1_[1]) + 7100.0) * nz_ < 0:
            nx_, nz_ = -nx_, -nz_
        yaw_e_ = math.degrees(math.atan2(uz_, ux_))
        nb_ = max(2, int(round(Le_ / 5.0)))
        for k_ in range(nb_ + 1):
            t_ = k_ / float(nb_)
            add_oriented_box(scene, p0_[0] + ux_ * Le_ * t_ + nx_ * 0.16, p0_[1] + uz_ * Le_ * t_ + nz_ * 0.16, yaw_e_,
                             -0.24, 0.24, y_fb_pl, y_fb_eave - 0.4, -0.17, 0.13, "HansaTravertineWarmDE", 2.2, skip_bottom=True)
    add_flat_roof_hvac(scene, 7270.0, 7294.0, -7110.0, -7088.0, y_fb_eave + 0.30, seed=5072, n_units=3)
    scene.register_collision_box("finanzamt_curved_xaqb", "building", 7280.0, -7104.0, 44.0, 58.0, 32.0, 140.2, 26.0,
                                 footprint_xz=p_fb)

    # ---- 4. Regular LoD2 buildings in Block E (std full-height windows + shopfronts) ----
    regs = [b for b in non_hero if blk_of(b["cx"], b["cz"]) == "E"]
    for bi, b in enumerate(regs):
        add_safe_lod2(scene, b, gt["bbox"], idx=bi + 100, detail="std", max_bays_long=5)
    sanitize_collisions(scene)

    out_glb = os.path.join(LANDMARKS_DIR, "ks005_rp_hansa_east.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks005_rp_hansa_east_manifest.json")
    ok, rep = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB5 rp_hansa] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} errors={rep['errors'][:5]}")
    return {"scene": scene, "rep": rep, "glb": out_glb, "id": "ks005_rp_hansa_east", "name": "KS-005 Regierungsprasidium, Hansa-Haus & East Blocks"}


# ==============================================================================
# Main
# ==============================================================================

def main():
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    os.makedirs(LANDMARKS_DIR, exist_ok=True)
    gt = kbk.load_sector_gt(SECTOR_ID)
    non_hero = get_unique_non_hero(gt)
    print(f"[KS-005] non-hero regular buildings: {len(non_hero)}", flush=True)

    results = []
    print("\n=== GLB 1: Martinskirche ===", flush=True)
    results.append(build_martinskirche(gt, non_hero))
    print("\n=== GLB 2: Kolping West ===", flush=True)
    results.append(build_kolping_west(gt, non_hero))
    print("\n=== GLB 3: Bruederkirche North ===", flush=True)
    results.append(build_bruederkirche_north(gt, non_hero))
    print("\n=== GLB 4: Altmarkt & Markthalle ===", flush=True)
    results.append(build_altmarkt_markthalle(gt, non_hero))
    print("\n=== GLB 5: RP, Hansa & East ===", flush=True)
    results.append(build_rp_hansa_east(gt, non_hero))

    scene_specs = []
    for r in results:
        scene_specs.append({
            "scene": r["scene"],
            "id": r["id"],
            "name": r["name"],
            "glb": r["glb"],
            "report": r["rep"],
        })
    reg = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=SUPERSEDES)
    print("\n=== KS-005 REGISTRATION ===")
    print("registered OK:", reg.get("registered", reg.get("ok", "?")))
    print("entries count:", len(reg.get("entries", [])), "supersedes:", SUPERSEDES)
    for e in reg.get("entries", []):
        if "tree_" not in str(e.get("glb", "")) and "_tree_" not in str(e.get("id", "")):
            print(f"  {e['id']}: glb={e['glb']} masks={len(e.get('masks', []))}")
    print("All mapkit builds ok:", all(r["rep"].get("passed", False) for r in results))


if __name__ == "__main__":
    main()
