#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-006 -- Friedrichsplatz / Museum Fridericianum / Staatstheater (Kassel Mitte, Tier 1 Hero)
Cycle 1 Builder: 5 sub-block GLBs (<= 3.45 MiB each):
  1. ks006_friedrichsplatz_promenade.glb        -- terrain-conformed Friedrichsplatz gravel/granite promenade,
                                                   Karlsaue terraced steps, SW Obere Koenigsstrasse tram rails &
                                                   catenary, benches, bollards, planters, StVO signs, native trees.
  2. ks006_fridericianum_zwehrenturm.glb        -- bespoke Museum Fridericianum (pale neoclassical shell, curved
                                                   rotunda, hexastyle columned portico + pediment, pi-shaped wings)
                                                   + bespoke Zwehrenturm stone tower with clock belfry & patina dome
                                                   + south-west LoD2 perimeter blocks.
  3. ks006_staatstheater_documentahalle.glb     -- bespoke Staatstheater Kassel (monumental SW portico, glazed
                                                   bays, tall stage fly-tower) + bespoke Documenta-Halle (curved glass
                                                   exhibition hall + concrete roof band) + center LoD2 blocks.
  4. ks006_ottoneum_south_east.glb              -- bespoke Ottoneum (Naturkundemuseum) with steep slate hip roof
                                                   & sandstone gable portico + Kulturhaus Dock 4 + SE/East LoD2 blocks.
  5. ks006_obere_koenigsstr_nord.glb            -- bespoke AOK office block + St. Elisabeth Kirche brick tower & spire
                                                   + NW/North perimeter blocks along Obere Koenigsstrasse/Frankfurter Str.

Strictly ASCII / English (zero Cyrillic). Run via drivesim-run blender.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

SECTOR_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-006"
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

from PIL import Image, ImageDraw, ImageFont
from mapkit import MapScene
from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
from mapkit import furniture_de
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh

SECTOR_ID = "KS-006"
TILES = ksh._tiles_for_bbox(6500.0, 6900.0, -6910.0, -6520.0, pad_m=120.0)
SECTOR_BBOX = (6500.0, 6900.0, -6910.0, -6520.0)
SUPERSEDES = ["kassel_friedrichsplatz_fridericianum", "kassel_staatstheater_documentahalle"]

SIGN_KEY_MAP = {
    "SignFridericianumDE": "ShopSign_ks006_fridericianum",
    "SignFridericianumFriezeDE": "ShopSign_ks006_frid_frieze",
    "SignStaatstheaterDE": "ShopSign_ks006_staatstheater",
    "SignDocumentaDE": "ShopSign_ks006_documenta",
    "SignOttoneumDE": "ShopSign_ks006_ottoneum",
    "SignAOKDE": "ShopSign_ks006_aok",
    "SignNVVDE": "ShopSign_ks006_nvv",
}

SERIF_FONT_CANDIDATES = (
    "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSerif-Bold.ttf",
)
SANS_FONT_CANDIDATES = (
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSansCondensed-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)


def _sign_font(size, serif=False):
    # Resolve real TrueType fonts present on this image (/usr/share/fonts/TTF) instead of PIL's tiny bitmap fallback
    cands = SERIF_FONT_CANDIDATES if serif else (SANS_FONT_CANDIDATES + SERIF_FONT_CANDIDATES)
    for fp in cands:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size=size)
            except Exception:
                pass
    return _load_font(size)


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


def add_box_world(scene, wx0, wx1, wy0, wy1, wz0, wz1, mat, uv_scale=2.0, skip_bottom=True):
    mat = rmat(mat)
    if wx1 < wx0:
        wx0, wx1 = wx1, wx0
    if wy1 < wy0:
        wy0, wy1 = wy1, wy0
    if wz1 < wz0:
        wz0, wz1 = wz1, wz0
    lx0, lx1 = wx0 - scene.anchor_x, wx1 - scene.anchor_x
    ly0, ly1 = -(wz1 - scene.anchor_z), -(wz0 - scene.anchor_z)
    lz0, lz1 = wy0 - scene.anchor_y, wy1 - scene.anchor_y
    scene.mesh.add_box_world((lx0, ly0, lz0), (lx1, ly1, lz1), mat, uv_scale=1.0 / max(0.1, float(uv_scale)), skip_bottom=skip_bottom)


def add_oriented_box(scene, cx, cz, yaw_deg, u0, u1, wy0, wy1, v0, v1, mat, uv_scale=2.0, skip_bottom=False):
    """Oriented box at (cx, cz), rotated yaw_deg in world XZ (u along (cos,sin), v along (-sin,cos))."""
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
    scene.mesh.add_cylinder_world(cx, cy, z0, z1, r, mat, segs=segs, cap_top=cap_top, cap_bottom=cap_bottom, uv_scale=1.0 / max(0.1, float(uv_scale)))


def add_cone_world(scene, wx, wz, y0, y1, r0, r1, mat, segs=12, uv_scale=2.0, cap_top=True):
    """Tapered cylinder/frustum/cone with outward normals."""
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


def add_dome_world(scene, wx, wz, y0, y_peak, r_base, mat, segs=20, rings=6, smooth=True):
    """Curved bell/hemispherical dome with outward normals."""
    mat = rmat(mat)
    for ri in range(rings):
        t0 = ri / rings
        t1 = (ri + 1) / rings
        # Bell/egg profile
        r0 = r_base * math.cos(t0 * math.pi * 0.48)
        r1 = r_base * math.cos(t1 * math.pi * 0.48)
        yy0 = y0 + (y_peak - y0) * math.sin(t0 * math.pi * 0.5)
        yy1 = y0 + (y_peak - y0) * math.sin(t1 * math.pi * 0.5)
        for k in range(segs):
            a0 = 2.0 * math.pi * k / segs
            a1 = 2.0 * math.pi * (k + 1) / segs
            am = 0.5 * (a0 + a1)
            p0 = (wx + r0 * math.cos(a0), yy0, wz + r0 * math.sin(a0))
            p1 = (wx + r0 * math.cos(a1), yy0, wz + r0 * math.sin(a1))
            p2 = (wx + r1 * math.cos(a1), yy1, wz + r1 * math.sin(a1))
            p3 = (wx + r1 * math.cos(a0), yy1, wz + r1 * math.sin(a0))
            add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=2.2, smooth=smooth,
                           expected_n=(math.cos(am), 0.7, math.sin(am)))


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


def simplify_poly(pts, max_pts=18, eps=1.2):
    """Keep polygon vertices, sparsifying very dense curves gently."""
    pts = ensure_ccw(pts)
    if len(pts) <= max_pts:
        return pts
    step = len(pts) / float(max_pts)
    out = [pts[int(round(i * step)) % len(pts)] for i in range(max_pts)]
    # Dedupe consecutive
    ded = []
    for p in out:
        if not ded or math.hypot(p[0] - ded[-1][0], p[1] - ded[-1][1]) > 0.5:
            ded.append(p)
    return ensure_ccw(ded) if len(ded) >= 3 else pts


def extrude_poly_walls(scene, poly_xz, y_bot, y_top, mat, uv_scale=3.0, smooth=False, skip_edges=None):
    """Extrude CCW polygon walls outward with buried skirt (y_bot -> y_top).
    skip_edges: optional set of edge indices (in the CCW-normalized polygon) to omit."""
    poly = ensure_ccw(poly_xz)
    n = len(poly)
    for i in range(n):
        if skip_edges and i in skip_edges:
            continue
        p0 = poly[i]
        p1 = poly[(i + 1) % n]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 0.05:
            continue
        # For CCW polygon in XZ (area>0), outward normal is (dz/L, -dx/L)
        nx, nz = dz / L, -dx / L
        add_quad_world(scene,
                       (p0[0], y_bot, p0[1]), (p1[0], y_bot, p1[1]),
                       (p1[0], y_top, p1[1]), (p0[0], y_top, p0[1]),
                       mat, uv_scale=uv_scale, smooth=smooth, expected_n=(nx, 0.0, nz))


def extrude_poly_edge(scene, p0, p1, y_bot, y_top, mat, uv_scale=3.0, n_out=None):
    """Extrude one wall edge p0->p1 between y_bot and y_top with outward normal (dz, -dx) (or explicit n_out)."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 0.05:
        return
    nx, nz = (dz / L, -dx / L) if n_out is None else n_out
    add_quad_world(scene,
                   (p0[0], y_bot, p0[1]), (p1[0], y_bot, p1[1]),
                   (p1[0], y_top, p1[1]), (p0[0], y_top, p0[1]),
                   mat, uv_scale=uv_scale, expected_n=(nx, 0.0, nz))


def add_tri_world(scene, p0, p1, p2, mat, expected_n, uv_scale=2.0):
    """Outward-oriented world triangle with simple planar UVs."""
    a = scene.to_local(*p0); b = scene.to_local(*p1); c = scene.to_local(*p2)
    en = (expected_n[0], -expected_n[2], expected_n[1])
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2]); e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]; ny = e1[2] * e2[0] - e1[0] * e2[2]; nz = e1[0] * e2[1] - e1[1] * e2[0]
    pts_l = [a, b, c] if (nx * en[0] + ny * en[1] + nz * en[2] >= 0) else [a, c, b]
    idxs = [scene.mesh.add_vert(*q) for q in pts_l]
    scene.mesh.add_face(idxs, rmat(mat), uvs=[(0.0, 0.0), (uv_scale, 0.0), (uv_scale * 0.5, uv_scale * 0.5)])


class Frame:
    """Local facade frame: origin O=(x,z), tangent U (along facade), outward normal N=(nx,nz) in world XZ."""

    def __init__(self, ox, oz, ux, uz, nx=None, nz=None):
        ul = math.hypot(ux, uz) or 1.0
        self.ox, self.oz = float(ox), float(oz)
        self.ux, self.uz = ux / ul, uz / ul
        if nx is None or nz is None:
            self.nx, self.nz = self.uz, -self.ux
        else:
            # perpendicularize N against U, preserving the given outward orientation
            nx, nz = float(nx), float(nz)
            d = nx * self.ux + nz * self.uz
            nx -= d * self.ux
            nz -= d * self.uz
            nl = math.hypot(nx, nz) or 1.0
            self.nx, self.nz = nx / nl, nz / nl
        self.yaw = math.degrees(math.atan2(self.uz, self.ux))
        # projection scalar of the frame's -v axis on world X (used by oriented boxes)
        self.v_proj = -self.uz * self.nx + self.ux * self.nz

    def pt(self, u, o, y):
        return (self.ox + self.ux * u + self.nx * o, y, self.oz + self.uz * u + self.nz * o)

    def box(self, scene, u0, u1, y0, y1, o0, o1, mat, uv_scale=2.0, skip_bottom=True):
        cx = self.ox + self.ux * 0.5 * (u0 + u1) + self.nx * 0.5 * (o0 + o1)
        cz = self.oz + self.uz * 0.5 * (u0 + u1) + self.nz * 0.5 * (o0 + o1)
        if u1 < u0:
            u0, u1 = u1, u0
        if y1 < y0:
            y0, y1 = y1, y0
        if o1 < o0:
            o0, o1 = o1, o0
        if self.v_proj >= 0:
            v0, v1 = o0, o1
        else:
            v0, v1 = -o1, -o0
        add_oriented_box(scene, cx, cz, self.yaw, 0.5 * (u0 - u1), 0.5 * (u1 - u0), y0, y1, v0, v1, mat, uv_scale, skip_bottom=skip_bottom)

    def cyl(self, scene, u, o, y0, y1, r, mat, segs=12, uv_scale=2.0, cap_top=True, cap_bottom=False):
        px, _, pz = self.pt(u, o, 0.0)
        add_cyl_world(scene, px, pz, y0, y1, r, mat, segs=segs, uv_scale=uv_scale, cap_top=cap_top, cap_bottom=cap_bottom)

    def quad(self, scene, u0, u1, y0, y1, o, mat, uv_scale=2.0, uv_rect=None):
        add_quad_world(scene, self.pt(u0, o, y0), self.pt(u1, o, y0), self.pt(u1, o, y1), self.pt(u0, o, y1),
                       mat, uv_scale=uv_scale, expected_n=(self.nx, 0.0, self.nz), uv_rect=uv_rect)

    def prism(self, scene, u0, u1, o0, o1, y_base, y_top, mat, uv_scale=2.5):
        """Triangular prism (gable/pediment) spanning u0..u1, depth o0..o1, apex centered above y_base at y_top."""
        um = 0.5 * (u0 + u1)
        # Front (outer) & back triangles
        add_tri_world(scene, self.pt(u0, o1, y_base), self.pt(u1, o1, y_base), self.pt(um, o1, y_top),
                      mat, (self.nx, 0.0, self.nz), uv_scale)
        add_tri_world(scene, self.pt(u0, o0, y_base), self.pt(u1, o0, y_base), self.pt(um, o0, y_top),
                      mat, (-self.nx, 0.0, -self.nz), uv_scale)
        # Two raking roof slopes
        ax, az = self.ux, self.uz
        add_quad_world(scene, self.pt(u0, o0, y_base), self.pt(u0, o1, y_base), self.pt(um, o1, y_top), self.pt(um, o0, y_top),
                       mat, uv_scale=uv_scale, expected_n=(-ax * 0.6, 0.8, -az * 0.6))
        add_quad_world(scene, self.pt(u1, o0, y_base), self.pt(u1, o1, y_base), self.pt(um, o1, y_top), self.pt(um, o0, y_top),
                       mat, uv_scale=uv_scale, expected_n=(ax * 0.6, 0.8, az * 0.6))

    def balustrade(self, scene, u0, u1, y0, y1, o, spacing=1.25, mat="TravertineLightDE", rail_mat="StoneCorniceLightDE", thick=0.16, skip_bottom=True):
        """Stone balustrade: top rail + bottom plinth + rows of little turned balusters along the frame."""
        L = u1 - u0
        if L < 1.0:
            return
        self.box(scene, u0, u1, y1 - 0.14, y1, o - thick * 0.5, o + thick * 0.5, rail_mat, 2.0, skip_bottom)
        self.box(scene, u0, u1, y0, y0 + 0.16, o - thick * 0.5, o + thick * 0.5, rail_mat, 2.0, skip_bottom)
        n_b = max(2, int(round(L / spacing)))
        for k in range(n_b):
            uc = u0 + (k + 0.5) * L / n_b
            self.box(scene, uc - 0.085, uc + 0.085, y0 + 0.16, y1 - 0.14, o - 0.085, o + 0.085, mat, 1.5, skip_bottom)

    def urn(self, scene, u, o, y0, scale=1.0, mat="TravertineLightDE"):
        """Classical stone finial urn (pedestal + turned body + cap)."""
        s = scale
        self.box(scene, u - 0.30 * s, u + 0.30 * s, y0, y0 + 0.28 * s, o - 0.30 * s, o + 0.30 * s, mat, 1.5, True)
        self.cyl(scene, u, o, y0 + 0.28 * s, y0 + 0.50 * s, 0.15 * s, mat, segs=8, uv_scale=1.5)
        px, _, pz = self.pt(u, o, 0.0)
        add_cone_world(scene, px, pz, y0 + 0.50 * s, y0 + 0.78 * s, 0.16 * s, 0.27 * s, mat, segs=8, uv_scale=1.5, cap_top=False)
        add_cone_world(scene, px, pz, y0 + 0.78 * s, y0 + 1.06 * s, 0.27 * s, 0.07 * s, mat, segs=8, uv_scale=1.5)
        self.cyl(scene, u, o, y0 + 1.06 * s, y0 + 1.24 * s, 0.085 * s, mat, segs=6, uv_scale=1.5)

    def disc(self, scene, uc, yc, o, r, mat, segs=10, r_in=0.0):
        """Flat circular disc (r_in=0) or annulus (r_in>0) on the facade plane at depth o, facing +N."""
        for k in range(segs):
            a0 = 2.0 * math.pi * k / segs
            a1 = 2.0 * math.pi * (k + 1) / segs
            p0 = self.pt(uc + r * math.cos(a0), o, yc + r * math.sin(a0))
            p1 = self.pt(uc + r * math.cos(a1), o, yc + r * math.sin(a1))
            if r_in > 0.01:
                p2 = self.pt(uc + r_in * math.cos(a1), o, yc + r_in * math.sin(a1))
                p3 = self.pt(uc + r_in * math.cos(a0), o, yc + r_in * math.sin(a0))
                add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=1.2, expected_n=(self.nx, 0.0, self.nz))
            else:
                pc = self.pt(uc, o, yc)
                add_tri_world(scene, p0, p1, pc, mat, (self.nx, 0.0, self.nz), 1.2)

    def bevel_disc(self, scene, uc, yc, o, r_back, r_front, depth, mat, segs=10):
        """Conical bevel ring facing +N: back circle radius r_back at depth o -> front circle r_front at o+depth."""
        for k in range(segs):
            a0 = 2.0 * math.pi * k / segs
            a1 = 2.0 * math.pi * (k + 1) / segs
            b0 = self.pt(uc + r_back * math.cos(a0), o, yc + r_back * math.sin(a0))
            b1 = self.pt(uc + r_back * math.cos(a1), o, yc + r_back * math.sin(a1))
            f1 = self.pt(uc + r_front * math.cos(a1), o + depth, yc + r_front * math.sin(a1))
            f0 = self.pt(uc + r_front * math.cos(a0), o + depth, yc + r_front * math.sin(a0))
            am = 0.5 * (a0 + a1)
            add_quad_world(scene, b0, b1, f1, f0, mat, uv_scale=1.4,
                           expected_n=(self.nx * 0.7 + math.cos(am) * 0.5 * self.ux, 0.3, self.nz * 0.7 + math.cos(am) * 0.5 * self.uz))

    def statue(self, scene, u, o, y0, height=3.0, facing_scale=1.0, mat="TravertineLightDE", plinth_h=0.65, variant=0):
        """Sculpted classical standing figure on a stone plinth: layered drapery skirt with folds,
        torso, chest/shoulder bar, cloak slab, hanging & raised arms, attribute, neck, head and wreath."""
        h = float(height)
        s = h / 3.0
        # Plinth + base step
        self.box(scene, u - 0.50 * s, u + 0.50 * s, y0, y0 + plinth_h * s, o - 0.50 * s, o + 0.50 * s, mat, 1.6, True)
        yy = y0 + plinth_h * s
        self.box(scene, u - 0.42 * s, u + 0.42 * s, yy, yy + 0.09 * s, o - 0.42 * s, o + 0.42 * s, "StoneCorniceLightDE", 1.5, True)
        yy += 0.09 * s
        px, _, pz = self.pt(u, o, 0.0)
        # Long drapery skirt (tapered, 8-seg) + vertical fold ridges on the front
        add_cone_world(scene, px, pz, yy, yy + 1.08 * s, 0.47 * s, 0.32 * s, mat, segs=8, uv_scale=1.6, cap_top=False)
        for fu in (-0.23, 0.0, 0.23):
            self.box(scene, u + fu * s - 0.055 * s, u + fu * s + 0.055 * s, yy + 0.08 * s, yy + 0.98 * s,
                     o + 0.34 * s, o + 0.40 * s, mat, 1.4, True)
        # Diagonal sash / himation drape across the skirt
        self.box(scene, u - 0.34 * s, u + 0.20 * s, yy + 0.55 * s, yy + 0.78 * s, o + 0.36 * s, o + 0.44 * s, "StoneCorniceLightDE", 1.4, True)
        # Torso (slightly tapered) + chest/shoulder bar
        add_cone_world(scene, px, pz, yy + 1.08 * s, yy + 1.78 * s, 0.31 * s, 0.36 * s, mat, segs=8, uv_scale=1.6, cap_top=False)
        self.box(scene, u - 0.50 * s * facing_scale, u + 0.50 * s * facing_scale, yy + 1.70 * s, yy + 1.96 * s,
                 o - 0.25 * s, o + 0.25 * s, mat, 1.5, True)
        # Cloak slab hanging over one shoulder (variant flips side): two-tone drapery + beveled shoulder fold
        cs = -1.0 if variant % 2 == 0 else 1.0
        self.box(scene, u + cs * 0.16 * s, u + cs * 0.52 * s, yy + 0.95 * s, yy + 1.90 * s, o + 0.16 * s, o + 0.30 * s, "TravertineCreamDE", 1.4, True)
        # raised darker fold ridge down the cloak front
        self.box(scene, u + cs * 0.22 * s, u + cs * 0.46 * s, yy + 1.02 * s, yy + 1.64 * s, o + 0.28 * s, o + 0.36 * s, mat, 1.4, True)
        # beveled shoulder drape: slanted quad from outer cloak top back to the shoulder bar
        add_quad_world(scene,
                       self.pt(u + cs * 0.16 * s, o + 0.30 * s, yy + 1.90 * s),
                       self.pt(u + cs * 0.52 * s, o + 0.16 * s, yy + 1.66 * s),
                       self.pt(u + cs * 0.52 * s, o + 0.16 * s, yy + 1.80 * s),
                       self.pt(u + cs * 0.16 * s, o + 0.30 * s, yy + 2.00 * s),
                       mat, uv_scale=1.4, expected_n=(self.nx, 0.45, self.nz))
        # lower hem chamfer block
        self.box(scene, u + cs * 0.18 * s, u + cs * 0.50 * s, yy + 0.88 * s, yy + 0.98 * s, o + 0.20 * s, o + 0.34 * s, mat, 1.4, True)
        # Hanging arm (opposite side to cloak): upper arm + bent forearm
        hs = -cs
        self.box(scene, u + hs * 0.58 * s - 0.12 * s, u + hs * 0.58 * s + 0.12 * s, yy + 1.30 * s, yy + 1.82 * s, o - 0.16 * s, o + 0.16 * s, mat, 1.4, True)
        self.box(scene, u + hs * 0.60 * s - 0.11 * s, u + hs * 0.60 * s + 0.11 * s, yy + 0.92 * s, yy + 1.34 * s, o + 0.02 * s, o + 0.30 * s, mat, 1.4, True)
        # Raised / gesturing arm (cloak side variants)
        if variant % 3 == 0:
            # arm extended outward holding a scroll/rod
            self.box(scene, u + cs * 0.52 * s - 0.11 * s, u + cs * 0.52 * s + 0.11 * s, yy + 1.42 * s, yy + 1.90 * s, o - 0.12 * s, o + 0.18 * s, mat, 1.4, True)
            self.box(scene, u + cs * 0.60 * s - 0.11 * s, u + cs * 0.60 * s + 0.11 * s, yy + 1.86 * s, yy + 2.30 * s, o + 0.02 * s, o + 0.28 * s, mat, 1.4, True)
            self.box(scene, u + cs * 0.62 * s - 0.055 * s, u + cs * 0.62 * s + 0.055 * s, yy + 1.65 * s, yy + 2.62 * s, o + 0.14 * s, o + 0.26 * s, "StoneCorniceLightDE", 1.3, True)
        elif variant % 3 == 1:
            # arm raised high with wreath/attribute
            self.box(scene, u + cs * 0.56 * s - 0.11 * s, u + cs * 0.56 * s + 0.11 * s, yy + 1.62 * s, yy + 2.02 * s, o - 0.10 * s, o + 0.20 * s, mat, 1.4, True)
            self.box(scene, u + cs * 0.66 * s - 0.10 * s, u + cs * 0.66 * s + 0.10 * s, yy + 2.00 * s, yy + 2.48 * s, o + 0.04 * s, o + 0.26 * s, mat, 1.4, True)
            # beveled patina-bronze wreath ring with stone hub
            self.disc(scene, u + cs * 0.68 * s, yy + 2.58 * s, o + 0.205 * s, 0.185 * s, "CopperPatinaDE", segs=8, r_in=0.09 * s)
            self.bevel_disc(scene, u + cs * 0.68 * s, yy + 2.58 * s, o + 0.205 * s, 0.185 * s, 0.155 * s, 0.045 * s, "CopperPatinaDE", segs=8)
            self.disc(scene, u + cs * 0.68 * s, yy + 2.58 * s, o + 0.255 * s, 0.075 * s, "StoneCorniceLightDE", segs=8, r_in=0.0)
        else:
            # hand resting at hip
            self.box(scene, u + cs * 0.62 * s - 0.11 * s, u + cs * 0.62 * s + 0.11 * s, yy + 1.44 * s, yy + 1.92 * s, o - 0.12 * s, o + 0.16 * s, mat, 1.4, True)
            self.box(scene, u + cs * 0.40 * s - 0.10 * s, u + cs * 0.40 * s + 0.10 * s, yy + 1.08 * s, yy + 1.48 * s, o + 0.12 * s, o + 0.34 * s, mat, 1.4, True)
        # Neck + head + laurel/wreath cap ring
        self.cyl(scene, u, o, yy + 1.96 * s, yy + 2.14 * s, 0.125 * s, mat, segs=8, uv_scale=1.4, cap_top=False)
        self.cyl(scene, u, o, yy + 2.14 * s, yy + 2.52 * s, 0.185 * s, mat, segs=8, uv_scale=1.4)
        # laurel/wreath cap ring: antique patina accent on alternate figures for street-distance contrast
        cap_mat = "CopperPatinaDE" if (variant % 2 == 1) else "StoneCorniceLightDE"
        self.box(scene, u - 0.20 * s, u + 0.20 * s, yy + 2.44 * s, yy + 2.53 * s, o - 0.20 * s, o + 0.20 * s, cap_mat, 1.3, True)
        # patina sash clasp at chest on patina-accented variants
        if variant % 3 == 0:
            self.disc(scene, u + cs * 0.02 * s, yy + 1.82 * s, o + 0.255 * s, 0.15 * s, "CopperPatinaDE", segs=8, r_in=0.065 * s)

    def arch_window(self, scene, uc, w, y_bot, y_sill, y_spring, y_top, shutter_y=None, o=0.0,
                    wall_mat="TravertineCreamDE", glass_mat="THA7WindowAtlasDE", frame_mat="WhiteFrameDE",
                    trim_mat="TravertineLightDE", recess=0.28, segs=9, mullions=2, transoms=2,
                    keystone=True, radial=True, radial_hub=0.45, arch_trim=True, sill_mat=None, trim_back=True,
                    simple_frame=False):
        """Projecting stone-surround neoclassical arched window with dark reflective glazing:
        glass sits just proud of the wall plane while the stone surround, arch voussoirs, sill & keystone
        project outward by `recess` metres, creating crisp readable depth and dark glass panes."""
        db = o + 0.015              # glass plane
        df = o + 0.015 + recess     # outer face of stone surround / reveal
        if y_bot > y_sill + 0.25:
            # Basement light-well vent: dark recessed grille with horizontal stone louvre bars
            self.quad(scene, uc - w * 0.42, uc + w * 0.42, y_sill, y_bot - 0.25, db, "BronzeGlazingDE", 1.5)
            n_bars = max(2, int(round((y_bot - 0.25 - y_sill) / 0.26)))
            for kb_ in range(n_bars):
                yb = y_sill + 0.10 + kb_ * 0.26
                if yb < y_bot - 0.32:
                    self.box(scene, uc - w * 0.45, uc + w * 0.45, yb, yb + 0.07, db, db + 0.14, "StoneCorniceLightDE", 1.5, True)
            # Vent top lintel
            self.box(scene, uc - w * 0.50, uc + w * 0.50, y_bot - 0.25, y_bot, o - 0.02, df + 0.02, trim_mat, 2.0, True)
        r = 0.5 * w
        # Rectangular sash dark glass
        self.quad(scene, uc - r, uc + r, y_bot, y_spring, db, glass_mat, 2.4, uv_rect=(0.06, 0.52, 0.44, 0.96))
        # Semicircular fanlight dark glass (triangle fan)
        for k in range(segs):
            a0 = math.pi * k / segs
            a1 = math.pi * (k + 1) / segs
            p0 = self.pt(uc - r * math.cos(a0), db, y_spring + r * math.sin(a0))
            p1 = self.pt(uc - r * math.cos(a1), db, y_spring + r * math.sin(a1))
            pc = self.pt(uc, db, y_spring)
            add_tri_world(scene, p0, p1, pc, glass_mat, (self.nx, 0.0, self.nz), 2.2)
        # Reveal jambs from outer surround face df back to glass db (facing inward)
        for sgn in (-1.0, 1.0):
            ue = uc + sgn * r
            add_quad_world(scene, self.pt(ue, df, y_bot), self.pt(ue, db, y_bot),
                           self.pt(ue, db, y_spring), self.pt(ue, df, y_spring),
                           wall_mat, uv_scale=1.6, expected_n=(-sgn * self.ux, 0.0, -sgn * self.uz))
        # Arch intrados reveal segments
        for k in range(segs):
            a0 = math.pi * k / segs
            a1 = math.pi * (k + 1) / segs
            am = 0.5 * (a0 + a1)
            pa0 = self.pt(uc - r * math.cos(a0), df, y_spring + r * math.sin(a0))
            pa1 = self.pt(uc - r * math.cos(a1), df, y_spring + r * math.sin(a1))
            pb1 = self.pt(uc - r * math.cos(a1), db, y_spring + r * math.sin(a1))
            pb0 = self.pt(uc - r * math.cos(a0), db, y_spring + r * math.sin(a0))
            rad_u = -math.cos(am)
            inwx = -rad_u * self.ux
            inwz = -rad_u * self.uz
            add_quad_world(scene, pa0, pa1, pb1, pb0, wall_mat, uv_scale=1.6, expected_n=(inwx, -math.sin(am), inwz))
        # Bottom reveal sill
        add_quad_world(scene, self.pt(uc - r, df, y_bot), self.pt(uc + r, df, y_bot),
                       self.pt(uc + r, db, y_bot), self.pt(uc - r, db, y_bot),
                       wall_mat, uv_scale=1.6, expected_n=(0.0, 1.0, 0.0))
        # Projecting stone sill
        sm = sill_mat or trim_mat
        self.box(scene, uc - r - 0.16, uc + r + 0.16, y_bot - 0.15, y_bot + 0.02, o - 0.02, df + 0.10, sm, 2.0, True)
        # Rectangular sash frame bars (3D boxes)
        fw = 0.075
        fd0, fd1 = db + 0.015, db + 0.10
        if simple_frame:
            # Compact flat frame rim (front-facing quads, zero side faces) for rear/secondary facades
            fo = fd1 - 0.01
            self.quad(scene, uc - r, uc - r + fw, y_bot, y_spring, fo, frame_mat, 1.5)
            self.quad(scene, uc + r - fw, uc + r, y_bot, y_spring, fo, frame_mat, 1.5)
            self.quad(scene, uc - r, uc + r, y_bot, y_bot + fw, fo, frame_mat, 1.5)
            self.quad(scene, uc - r, uc + r, y_spring - fw, y_spring + 0.04, fo, frame_mat, 1.5)
            for km in range(1, mullions):
                um = uc - r + w * km / float(mullions)
                self.quad(scene, um - 0.032, um + 0.032, y_bot, y_spring, fo, frame_mat, 1.5)
            for kt in range(1, transoms + 1):
                yt = y_bot + (y_spring - y_bot) * kt / float(transoms + 1)
                self.quad(scene, uc - r, uc + r, yt - 0.030, yt + 0.030, fo, frame_mat, 1.5)
            for k in range(segs):
                a0 = math.pi * k / segs
                a1 = math.pi * (k + 1) / segs
                r_in = r - 0.085
                q0 = self.pt(uc - r * math.cos(a0), fo, y_spring + r * math.sin(a0))
                q1 = self.pt(uc - r * math.cos(a1), fo, y_spring + r * math.sin(a1))
                q2 = self.pt(uc - r_in * math.cos(a1), fo, y_spring + r_in * math.sin(a1))
                q3 = self.pt(uc - r_in * math.cos(a0), fo, y_spring + r_in * math.sin(a0))
                add_quad_world(scene, q0, q1, q2, q3, frame_mat, uv_scale=1.5, expected_n=(self.nx, 0.0, self.nz))
        else:
            self.box(scene, uc - r, uc - r + fw, y_bot, y_spring, fd0, fd1, frame_mat, 1.5, True)
            self.box(scene, uc + r - fw, uc + r, y_bot, y_spring, fd0, fd1, frame_mat, 1.5, True)
            self.box(scene, uc - r, uc + r, y_bot, y_bot + fw, fd0, fd1, frame_mat, 1.5, True)
            self.box(scene, uc - r, uc + r, y_spring - fw, y_spring + 0.04, fd0, fd1, frame_mat, 1.5, True)
            for km in range(1, mullions):
                um = uc - r + w * km / float(mullions)
                self.box(scene, um - 0.032, um + 0.032, y_bot, y_spring, fd0 + 0.01, fd1 - 0.02, frame_mat, 1.5, True)
            for kt in range(1, transoms + 1):
                yt = y_bot + (y_spring - y_bot) * kt / float(transoms + 1)
                self.box(scene, uc - r, uc + r, yt - 0.030, yt + 0.030, fd0 + 0.01, fd1 - 0.02, frame_mat, 1.5, True)
            # Arch fanlight frame: outer arch rim ring (front & inner) + radial spokes + hub arc
            for k in range(segs):
                a0 = math.pi * k / segs
                a1 = math.pi * (k + 1) / segs
                r_in = r - 0.085
                q0 = self.pt(uc - r * math.cos(a0), fd0, y_spring + r * math.sin(a0))
                q1 = self.pt(uc - r * math.cos(a1), fd0, y_spring + r * math.sin(a1))
                q2 = self.pt(uc - r_in * math.cos(a1), fd0, y_spring + r_in * math.sin(a1))
                q3 = self.pt(uc - r_in * math.cos(a0), fd0, y_spring + r_in * math.sin(a0))
                add_quad_world(scene, q0, q1, q2, q3, frame_mat, uv_scale=1.5, expected_n=(self.nx, 0.0, self.nz))
        if radial:
            n_spokes = max(3, mullions + 1)
            for ks in range(1, n_spokes):
                ang = math.pi * ks / float(n_spokes)
                ce, se = -math.cos(ang), math.sin(ang)
                w_half = 0.034
                pL_in = self.pt(uc + ce * radial_hub + (-se) * w_half, fd0 + 0.02, y_spring + se * radial_hub + ce * w_half)
                pR_in = self.pt(uc + ce * radial_hub - (-se) * w_half, fd0 + 0.02, y_spring + se * radial_hub - ce * w_half)
                pL_out = self.pt(uc + ce * (r - 0.075) + (-se) * w_half, fd0 + 0.02, y_spring + se * (r - 0.075) + ce * w_half)
                pR_out = self.pt(uc + ce * (r - 0.075) - (-se) * w_half, fd0 + 0.02, y_spring + se * (r - 0.075) - ce * w_half)
                add_quad_world(scene, pL_in, pR_in, pR_out, pL_out, frame_mat, uv_scale=1.5, expected_n=(self.nx, 0.0, self.nz))
            for k in range(2):
                a0 = math.pi * k / 2.0
                a1 = math.pi * (k + 1) / 2.0
                q0 = self.pt(uc - radial_hub * math.cos(a0), fd0 + 0.02, y_spring + radial_hub * math.sin(a0))
                q1 = self.pt(uc - radial_hub * math.cos(a1), fd0 + 0.02, y_spring + radial_hub * math.sin(a1))
                q2 = self.pt(uc, fd0 + 0.02, y_spring)
                add_tri_world(scene, q0, q1, q2, frame_mat, (self.nx, 0.0, self.nz), 1.5)
        # Stone arch surround: projecting voussoir band around the arch (front face at df + 0.06)
        if arch_trim:
            r_o = r + 0.24
            dof = df + 0.04
            for k in range(segs):
                a0 = math.pi * k / segs
                a1 = math.pi * (k + 1) / segs
                p0 = self.pt(uc - r_o * math.cos(a0), dof, y_spring + r_o * math.sin(a0))
                p1 = self.pt(uc - r_o * math.cos(a1), dof, y_spring + r_o * math.sin(a1))
                p2 = self.pt(uc - r * math.cos(a1), dof, y_spring + r * math.sin(a1))
                p3 = self.pt(uc - r * math.cos(a0), dof, y_spring + r * math.sin(a0))
                add_quad_world(scene, p0, p1, p2, p3, trim_mat, uv_scale=2.0, expected_n=(self.nx, 0.0, self.nz))
                if trim_back:
                    p0b = self.pt(uc - r_o * math.cos(a0), o - 0.02, y_spring + r_o * math.sin(a0))
                    p1b = self.pt(uc - r_o * math.cos(a1), o - 0.02, y_spring + r_o * math.sin(a1))
                    am = 0.5 * (a0 + a1)
                    outwx = -math.cos(am) * self.ux
                    outwz = -math.cos(am) * self.uz
                    add_quad_world(scene, p0, p1, p1b, p0b, trim_mat, uv_scale=2.0, expected_n=(outwx, math.sin(am) * 0.6, outwz))
                # inner soffit of projecting band down to glass plane (gives 3D thickness)
                pb0 = self.pt(uc - r * math.cos(a0), db, y_spring + r * math.sin(a0))
                pb1 = self.pt(uc - r * math.cos(a1), db, y_spring + r * math.sin(a1))
                add_quad_world(scene, p3, p2, pb1, pb0, trim_mat, uv_scale=1.8, expected_n=(-self.nx * 0.0, 0.0, 0.0)) if False else None
            for sgn in (-1.0, 1.0):
                self.box(scene, uc + sgn * (r + 0.04) - 0.22, uc + sgn * (r + 0.04) + 0.22, y_spring - 0.20, y_spring + 0.06, o - 0.02, dof + 0.04, trim_mat, 2.0, True)
        if keystone:
            kw = max(0.26, w * 0.16)
            self.box(scene, uc - kw * 0.5, uc + kw * 0.5, y_spring + r - 0.05, y_spring + r + 0.46, o - 0.02, df + 0.12, trim_mat, 2.0, True)

    def window_grid(self, scene, u0, u1, bays, y_floors, w, y_bot, y_sill, y_spring, y_top, **kw):
        """Uniformly spaced arched windows along [u0,u1]."""
        L = u1 - u0
        for kb in range(bays):
            uc = u0 + (kb + 0.5) * L / bays
            self.arch_window(scene, uc, w, y_bot, y_sill, y_spring, y_top, **kw)

    def plain_window(self, scene, uc, w, y_bot, y_top, wall_mat="TravertineCreamDE", glass_mat="THA7WindowAtlasDE",
                     frame_mat="WhiteFrameDE", trim_mat="TravertineLightDE", recess=0.28, mullions=2, transoms=2,
                     o=0.0, pediment=True, sill=True, simple_frame=False):
        """Projecting stone-surround rectangular neoclassical casement window with dark reflective glass."""
        r = 0.5 * w
        db = o + 0.015
        df = o + 0.015 + recess
        self.quad(scene, uc - r, uc + r, y_bot, y_top, db, glass_mat, 2.4, uv_rect=(0.06, 0.50, 0.44, 0.98))
        for sgn in (-1.0, 1.0):
            ue = uc + sgn * r
            add_quad_world(scene, self.pt(ue, df, y_bot), self.pt(ue, db, y_bot),
                           self.pt(ue, db, y_top), self.pt(ue, df, y_top),
                           wall_mat, uv_scale=1.6, expected_n=(-sgn * self.ux, 0.0, -sgn * self.uz))
        add_quad_world(scene, self.pt(uc - r, df, y_top), self.pt(uc + r, df, y_top),
                       self.pt(uc + r, db, y_top), self.pt(uc - r, db, y_top),
                       wall_mat, uv_scale=1.6, expected_n=(0.0, -1.0, 0.0))
        add_quad_world(scene, self.pt(uc - r, df, y_bot), self.pt(uc + r, df, y_bot),
                       self.pt(uc + r, db, y_bot), self.pt(uc - r, db, y_bot),
                       wall_mat, uv_scale=1.6, expected_n=(0.0, 1.0, 0.0))
        fw = 0.075
        fd0, fd1 = db + 0.015, db + 0.10
        if simple_frame:
            fo = fd1 - 0.01
            self.quad(scene, uc - r, uc - r + fw, y_bot, y_top, fo, frame_mat, 1.5)
            self.quad(scene, uc + r - fw, uc + r, y_bot, y_top, fo, frame_mat, 1.5)
            self.quad(scene, uc - r, uc + r, y_bot, y_bot + fw, fo, frame_mat, 1.5)
            self.quad(scene, uc - r, uc + r, y_top - fw, y_top, fo, frame_mat, 1.5)
            for km in range(1, mullions):
                um = uc - r + w * km / float(mullions)
                self.quad(scene, um - 0.030, um + 0.030, y_bot, y_top, fo, frame_mat, 1.5)
            for kt in range(1, transoms + 1):
                yt = y_bot + (y_top - y_bot) * kt / float(transoms + 1)
                self.quad(scene, uc - r, uc + r, yt - 0.026, yt + 0.026, fo, frame_mat, 1.5)
        else:
            self.box(scene, uc - r, uc - r + fw, y_bot, y_top, fd0, fd1, frame_mat, 1.5, True)
            self.box(scene, uc + r - fw, uc + r, y_bot, y_top, fd0, fd1, frame_mat, 1.5, True)
            self.box(scene, uc - r, uc + r, y_bot, y_bot + fw, fd0, fd1, frame_mat, 1.5, True)
            self.box(scene, uc - r, uc + r, y_top - fw, y_top, fd0, fd1, frame_mat, 1.5, True)
            for km in range(1, mullions):
                um = uc - r + w * km / float(mullions)
                self.box(scene, um - 0.030, um + 0.030, y_bot, y_top, fd0 + 0.01, fd1 - 0.02, frame_mat, 1.5, True)
            for kt in range(1, transoms + 1):
                yt = y_bot + (y_top - y_bot) * kt / float(transoms + 1)
                self.box(scene, uc - r, uc + r, yt - 0.026, yt + 0.026, fd0 + 0.01, fd1 - 0.02, frame_mat, 1.5, True)
        # Projecting stone surround (jambs + lintel + optional hood + sill), outer face at df + 0.04
        self.box(scene, uc - r - 0.24, uc - r, y_bot, y_top + 0.05, o - 0.02, df + 0.03, trim_mat, 2.0, True)
        self.box(scene, uc + r, uc + r + 0.24, y_bot, y_top + 0.05, o - 0.02, df + 0.03, trim_mat, 2.0, True)
        self.box(scene, uc - r - 0.30, uc + r + 0.30, y_top, y_top + 0.24, o - 0.02, df + 0.08, trim_mat, 2.0, True)
        if pediment:
            self.box(scene, uc - r - 0.42, uc + r + 0.42, y_top + 0.24, y_top + 0.36, o - 0.02, df + 0.18, trim_mat, 2.0, True)
        if sill:
            self.box(scene, uc - r - 0.18, uc + r + 0.18, y_bot - 0.15, y_bot + 0.02, o - 0.02, df + 0.12, trim_mat, 2.0, True)

    def steps(self, scene, u_half, o0, n_steps, tread=0.52, rise=0.22, y_top=161.3, mat_top="TravertineLightDE", mat_riser="TravertineCreamDE", skirt_bot=154.5, cheek=True):
        """Broad stone entrance steps projecting outward from o0 along +N, descending at `rise` per tread."""
        for k in range(n_steps):
            oa = o0 + k * tread
            ob = oa + tread
            yt = y_top - k * rise
            cx = self.ox + self.ux * 0.0 + self.nx * 0.5 * (oa + ob)
            cz = self.oz + self.uz * 0.0 + self.nz * 0.5 * (oa + ob)
            # top tread + front riser (riser faces +N, i.e. expected_n = +N)
            add_quad_world(scene, self.pt(-u_half, oa, yt), self.pt(u_half, oa, yt),
                           self.pt(u_half, ob, yt), self.pt(-u_half, ob, yt),
                           mat_top, uv_scale=2.2, expected_n=(0.0, 1.0, 0.0))
            add_quad_world(scene, self.pt(-u_half, ob, skirt_bot), self.pt(u_half, ob, skirt_bot),
                           self.pt(u_half, ob, yt), self.pt(-u_half, ob, yt),
                           mat_riser, uv_scale=2.2, expected_n=(self.nx, 0.0, self.nz))
            # side skirts (visible from flanking plaza)
            for sgn in (-1.0, 1.0):
                us = sgn * u_half
                add_quad_world(scene, self.pt(us, oa, skirt_bot), self.pt(us, ob, skirt_bot),
                               self.pt(us, ob, yt), self.pt(us, oa, yt),
                               mat_riser, uv_scale=2.2, expected_n=(sgn * self.ux, 0.0, sgn * self.uz))
        if cheek:
            for sgn in (-1.0, 1.0):
                uc = sgn * (u_half + 0.28)
                self.box(scene, uc - 0.30, uc + 0.30, skirt_bot, y_top - 1.05, o0 - 0.4, o0 + n_steps * tread + 0.45, mat_riser, 2.2, skip_bottom=True)
                self.box(scene, uc - 0.36, uc + 0.36, y_top - 1.05, y_top - 0.85, o0 - 0.4, o0 + n_steps * tread + 0.5, mat_top, 2.2, skip_bottom=True)


def triangulate_ccw(poly_xz):
    """Ear-clipping triangulation for simple CCW 2D polygon -> list of (i0,i1,i2) vertex index triples."""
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
    """Horizontal triangulated cap over a CCW polygon using ear clipping (supports concave polygons)."""
    poly = ensure_ccw(poly_xz)
    cx = sum(p[0] for p in poly) / len(poly)
    cz = sum(p[1] for p in poly) / len(poly)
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


def _draw_spaced_centered(dr, box, text, font, fill, tracking=0):
    """Draw text with extra inter-character tracking (pixels), centered inside box."""
    x0, y0, x1, y1 = box
    widths = []
    for ch in text:
        bb = dr.textbbox((0, 0), ch, font=font)
        widths.append(bb[2] - bb[0])
    total = sum(widths) + tracking * max(0, len(text) - 1)
    # measure overall vertical extents using full string bbox
    bb_all = dr.textbbox((0, 0), text, font=font)
    th = bb_all[3] - bb_all[1]
    cx = (x0 + x1 - total) // 2
    cy = (y0 + y1 - th) // 2 - bb_all[1]
    for ch, wch in zip(text, widths):
        dr.text((cx, cy), ch, font=font, fill=fill)
        cx += wch + tracking


def make_sign_tex(scene, name, text, bg_rgb, fg_rgb, sub_text=None, sub_rgb=None, w=512, h=128,
                  serif=False, tracking=0, border=True, sub_font_size=24, main_font_size=None):
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"ks006_{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    im = Image.new("RGB", (w, h), bg_rgb)
    dr = ImageDraw.Draw(im)
    if border:
        dr.rectangle([3, 3, w - 4, h - 4], outline=fg_rgb, width=3)
    fsize = main_font_size or (62 if len(text) <= 9 else (48 if len(text) <= 15 else 36))
    def _fits(txt, fs, track, box_w):
        fnt_ = _sign_font(fs, serif=serif)
        tot = 0
        for ch_ in txt:
            bb_ = dr.textbbox((0, 0), ch_, font=fnt_)
            tot += (bb_[2] - bb_[0])
        tot += track * max(0, len(txt) - 1)
        return tot <= box_w
    # auto-fit main text width inside available horizontal padding (accounts for real TrueType glyph advances)
    while fsize > 16 and not _fits(text, fsize, tracking, w - 48):
        fsize -= 2
    font_main = _sign_font(fsize, serif=serif)
    if sub_text:
        sfsize = sub_font_size
        while sfsize > 12 and not _fits(sub_text, sfsize, 0, w - 48):
            sfsize -= 2
        _draw_spaced_centered(dr, (16, 4, w - 16, int(h * 0.70)), text, font_main, fg_rgb, tracking=tracking)
        _draw_spaced_centered(dr, (16, int(h * 0.68), w - 16, h - 4), sub_text, _sign_font(sfsize, serif=serif), sub_rgb or fg_rgb, tracking=0)
    else:
        _draw_spaced_centered(dr, (16, 6, w - 16, h - 8), text, font_main, fg_rgb, tracking=tracking)
    _save_baseline_jpeg(im, path, quality=88)
    return full


def register_custom_materials(scene):
    mb = scene.mat_bank
    # Authentic Kassel shell-limestone / travertine & neoclassical stucco PBR (Poly Haven textures, small tint shift)
    try:
        if "travertine_shell_de" not in mb._tex_specs:
            mb._tex_specs["travertine_shell_de"] = {
                "diff": "painted_plaster_wall_diff.jpg",
                "nor": "painted_plaster_wall_nor.jpg",
                "rough": "painted_plaster_wall_rough.jpg",
                "tint": (1.22, 1.16, 0.99),
                "roughness": 0.86,
                "metallic": 0.0,
                "nor_strength": 0.30,
                "max_dim": 512,
            }
        if "frid_stucco_de" not in mb._tex_specs:
            mb._tex_specs["frid_stucco_de"] = {
                "diff": "painted_plaster_wall_diff.jpg",
                "nor": "painted_plaster_wall_nor.jpg",
                "rough": "painted_plaster_wall_rough.jpg",
                "tint": (1.42, 1.34, 1.12),
                "roughness": 0.88,
                "metallic": 0.0,
                "nor_strength": 0.38,
                "max_dim": 512,
            }
        if "theater_limestone_de" not in mb._tex_specs:
            mb._tex_specs["theater_limestone_de"] = {
                "diff": "painted_plaster_wall_diff.jpg",
                "nor": "painted_plaster_wall_nor.jpg",
                "rough": "painted_plaster_wall_rough.jpg",
                "tint": (1.10, 1.07, 1.01),
                "roughness": 0.88,
                "metallic": 0.0,
                "nor_strength": 0.36,
                "max_dim": 512,
            }
        if "roof_slate_dark_de" not in mb._tex_specs:
            mb._tex_specs["roof_slate_dark_de"] = {
                "diff": "roof_slates_02_diff.jpg",
                "nor": "roof_slates_02_nor.jpg",
                "rough": None,
                "tint": (0.36, 0.37, 0.43),
                "roughness": 0.62,
                "metallic": 0.06,
                "nor_strength": 0.85,
                "max_dim": 512,
            }
        if "plaza_granite_light_de" not in mb._tex_specs:
            mb._tex_specs["plaza_granite_light_de"] = {
                "diff": "granite_tile_02_diff.jpg",
                "nor": "granite_tile_02_nor.jpg",
                "rough": "granite_tile_02_rough.jpg",
                "tint": (1.18, 1.14, 1.05),
                "roughness": 0.78,
                "metallic": 0.02,
                "nor_strength": 0.70,
                "max_dim": 512,
            }
        if "plaza_granite_dark_de" not in mb._tex_specs:
            mb._tex_specs["plaza_granite_dark_de"] = {
                "diff": "granite_tile_02_diff.jpg",
                "nor": "granite_tile_02_nor.jpg",
                "rough": "granite_tile_02_rough.jpg",
                "tint": (0.80, 0.82, 0.87),
                "roughness": 0.80,
                "metallic": 0.02,
                "nor_strength": 0.72,
                "max_dim": 512,
            }
        if "plaza_warm_slab_de" not in mb._tex_specs:
            mb._tex_specs["plaza_warm_slab_de"] = {
                "diff": "precast_stone_paving_diff.jpg",
                "nor": "precast_stone_paving_nor.jpg",
                "rough": None,
                "tint": (1.06, 1.00, 0.90),
                "roughness": 0.84,
                "metallic": 0.0,
                "nor_strength": 0.72,
                "max_dim": 512,
            }
        if "doc_concrete_pbr_de" not in mb._tex_specs:
            mb._tex_specs["doc_concrete_pbr_de"] = {
                "diff": "painted_plaster_wall_diff.jpg",
                "nor": "painted_plaster_wall_nor.jpg",
                "rough": "painted_plaster_wall_rough.jpg",
                "tint": (1.26, 1.25, 1.23),
                "roughness": 0.84,
                "metallic": 0.0,
                "nor_strength": 0.26,
                "max_dim": 512,
            }
    except Exception as exc:
        print(f"  [warn] PBR spec registration: {exc}")
    mb.register_solid_mat("TravertineCreamDE", (0.85, 0.80, 0.69), roughness=0.80, metallic=0.0, spec=0.22)
    mb.register_solid_mat("TravertineLightDE", (0.91, 0.87, 0.78), roughness=0.78, metallic=0.0, spec=0.24)
    mb.register_solid_mat("SandstoneWarmDE", (0.73, 0.63, 0.48), roughness=0.86, metallic=0.0, spec=0.18)
    mb.register_solid_mat("StoneCorniceLightDE", (0.83, 0.79, 0.70), roughness=0.82, metallic=0.0, spec=0.20)
    mb.register_solid_mat("CopperPatinaDE", (0.16, 0.34, 0.27), roughness=0.68, metallic=0.25, spec=0.28)
    mb.register_solid_mat("RoofDarkMembraneDE", (0.13, 0.14, 0.16), roughness=0.82, metallic=0.04, spec=0.20)
    mb.register_solid_mat("TheaterConcreteDE", (0.76, 0.75, 0.71), roughness=0.84, metallic=0.0, spec=0.20)
    mb.register_solid_mat("DocConcreteDE", (0.80, 0.79, 0.76), roughness=0.82, metallic=0.0, spec=0.22)
    mb.register_solid_mat("GalvSteelDE", (0.62, 0.65, 0.68), roughness=0.40, metallic=0.72, spec=0.36)
    mb.register_solid_mat("DarkBronzeDE", (0.20, 0.17, 0.13), roughness=0.48, metallic=0.55, spec=0.36)
    mb.register_solid_mat("CatenaryWireDE", (0.14, 0.15, 0.16), roughness=0.52, metallic=0.58, spec=0.32)
    mb.register_solid_mat("TactileYellowDE", (0.86, 0.66, 0.05), roughness=0.76, metallic=0.0, spec=0.20)
    mb.register_solid_mat("BenchWoodDE", (0.36, 0.22, 0.11), roughness=0.72, metallic=0.0, spec=0.22)
    mb.register_solid_mat("DownlightWarmDE", (1.00, 0.88, 0.62), roughness=0.50, metallic=0.10, spec=0.30)
    mb.register_solid_mat("GlassDarkDE", (0.13, 0.17, 0.23), roughness=0.34, metallic=0.22, spec=0.18)
    mb.register_solid_mat("GlassSheenLightDE", (0.30, 0.38, 0.46), roughness=0.32, metallic=0.25, spec=0.18)
    mb.register_solid_mat("GlassWarmLitDE", (0.50, 0.40, 0.27), roughness=0.34, metallic=0.15, spec=0.18)
    mb.register_solid_mat("GlassBlindDE", (0.36, 0.35, 0.33), roughness=0.36, metallic=0.10, spec=0.16)
    mb.register_solid_mat("GlassCoolBlueDE", (0.23, 0.28, 0.345), roughness=0.32, metallic=0.26, spec=0.18)
    mb.register_solid_mat("FlowerRedDE", (0.78, 0.16, 0.14), roughness=0.86, metallic=0.0, spec=0.12)
    mb.register_solid_mat("FlowerYellowDE", (0.88, 0.74, 0.18), roughness=0.86, metallic=0.0, spec=0.12)
    mb.register_solid_mat("FlowerWhiteDE", (0.90, 0.88, 0.82), roughness=0.86, metallic=0.0, spec=0.12)
    mb.register_solid_mat("FlowerPurpleDE", (0.45, 0.24, 0.62), roughness=0.86, metallic=0.0, spec=0.12)
    mb.register_solid_mat("ParterreGreenDE", (0.22, 0.34, 0.15), roughness=0.88, metallic=0.0, spec=0.10)
    mb.register_solid_mat("ParterreSoilDE", (0.20, 0.15, 0.11), roughness=0.92, metallic=0.0, spec=0.08)
    mb.register_solid_mat("BollardSteelDE", (0.18, 0.20, 0.23), roughness=0.40, metallic=0.62, spec=0.36)
    mb.register_solid_mat("WhitePaintDE", (0.88, 0.88, 0.86), roughness=0.65, metallic=0.0, spec=0.24)
    mb.register_solid_mat("BasaltBandDE", (0.20, 0.20, 0.22), roughness=0.82, metallic=0.0, spec=0.18)
    mb.register_solid_mat("BronzeGlazingDE", (0.17, 0.14, 0.10), roughness=0.42, metallic=0.55, spec=0.38)
    mb.register_solid_mat("FS_DRIVABLE_PlazaGranite", (0.72, 0.69, 0.63), roughness=0.80, metallic=0.0, spec=0.22)
    mb.register_solid_mat("FS_DRIVABLE_TramCobbleBed", (0.35, 0.35, 0.37), roughness=0.84, metallic=0.0, spec=0.20)
    mb.register_solid_mat("FS_DRIVABLE_TramRail", (0.54, 0.56, 0.60), roughness=0.34, metallic=0.78, spec=0.40)

    make_sign_tex(scene, "SignFridericianumDE", "FRIDERICIANUM", (232, 224, 206), (58, 52, 44), w=512, h=96, serif=True, tracking=4)
    make_sign_tex(scene, "SignFridericianumFriezeDE", "MUSEVM FRIDERICIANVM", (229, 219, 196), (56, 48, 38),
                  w=1024, h=128, serif=True, tracking=8, border=False, main_font_size=68)
    make_sign_tex(scene, "SignStaatstheaterDE", "STAATSTHEATER", (42, 44, 48), (238, 232, 220), "KASSEL", (212, 200, 172), w=512, h=128, main_font_size=54, sub_font_size=26)
    make_sign_tex(scene, "SignDocumentaDE", "documenta", (34, 36, 40), (246, 244, 238), "HALLE KASSEL", (206, 204, 198), w=512, h=128, main_font_size=56, sub_font_size=24)
    make_sign_tex(scene, "SignOttoneumDE", "OTTONEUM", (62, 52, 40), (236, 222, 190), "NATURKUNDEMUSEUM", (218, 206, 176), w=512, h=128, serif=True, main_font_size=56, sub_font_size=20)
    make_sign_tex(scene, "SignAOKDE", "AOK", (22, 98, 150), (252, 252, 250), "KASSEL", (226, 240, 250), w=512, h=128, main_font_size=72, sub_font_size=26)
    make_sign_tex(scene, "SignNVVDE", "Friedrichsplatz", (18, 56, 136), (250, 250, 250), "NVV KVG", (250, 214, 40), w=512, h=128, main_font_size=44, sub_font_size=24)


def add_shop_fascia(scene, wx, wy, wz, nx, nz, width, height, sign_mat, depth=0.18):
    sign_mat = rmat(sign_mat)
    nlen = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nlen, nz / nlen
    # viewer-left -> viewer-right tangent when looking at the facade from outside: t = (nz, -nx)
    tx, tz = nz, -nx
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
        for sc_f in (1.0, 0.94, 0.88, 0.82, 0.76, 0.70, 0.64, 0.56, 0.48):
            Ls, Ws = L * sc_f, W * sc_f
            if Ls < 1.5 or Ws < 1.5:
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
                # update aabb
                rx = 0.5 * Ls * abs(ca) + 0.5 * Ws * abs(sa)
                rz = 0.5 * Ls * abs(sa) + 0.5 * Ws * abs(ca)
                nb["aabb"] = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]
                cleaned.append(nb)
                ok = True
                break
        if not ok:
            print(f"  [warn] dropping collision box on asphalt: {box.get('id')}")
    scene.collision_boxes = cleaned


def _bbox_of(b):
    xs = [p[0] for p in b["polygon_world"]]
    zs = [p[1] for p in b["polygon_world"]]
    return (min(xs), max(xs), min(zs), max(zs))


def get_unique_non_hero(gt):
    """Return deduplicated matched LoD2/OSM non-hero buildings across the whole sector."""
    bespoke = {
        "Fridericianum", "Zwehrenturm", "(1:Staatstheater)", "Naturkundemuseum",
        "documenta-Halle", "AOK", "(1:St. Elisabeth)", "Kulturhaus Dock 4",
    }
    dup_heroes = {"Staatstheater Kassel"}
    hero_boxes = [
        (6630, 6736, -6883, -6787),   # Fridericianum + Zwehrenturm
        (6752, 6798, -6798, -6762),   # Ottoneum
        (6742, 6864, -6759, -6675),   # Staatstheater main
        (6740, 6886, -6680, -6630),   # Documenta-Halle
        (6600, 6660, -6642, -6571),   # AOK
        (6573, 6617, -6651, -6608),   # St. Elisabeth
        (6672, 6755, -6920, -6849),   # Kulturhaus Dock 4
    ]

    def inside_hero(b):
        bx0, bx1, bz0, bz1 = _bbox_of(b)
        for hx0, hx1, hz0, hz1 in hero_boxes:
            if bx0 >= hx0 - 12.0 and bx1 <= hx1 + 12.0 and bz0 >= hz0 - 12.0 and bz1 <= hz1 + 12.0:
                return True
        return False

    raw = [
        b for b in gt["buildings"]
        if b["area_m2"] >= 18.0 and b["name"] not in bespoke and b["name"] not in dup_heroes
        and b["building_type"] != "roof"
    ]
    raw = [b for b in raw if not inside_hero(b)]
    kept = []
    for b in sorted(raw, key=lambda x: -x["area_m2"]):
        bx0, bx1, bz0, bz1 = _bbox_of(b)
        dup = False
        for k in kept:
            kx0, kx1, kz0, kz1 = _bbox_of(k)
            if bx0 >= kx0 - 0.6 and bx1 <= kx1 + 0.6 and bz0 >= kz0 - 0.6 and bz1 <= kz1 + 0.6:
                dup = True
                break
            ix = max(0.0, min(bx1, kx1) - max(bx0, kx0))
            iz = max(0.0, min(bz1, kz1) - max(bz0, kz0))
            m = min((bx1 - bx0) * (bz1 - bz0), (kx1 - kx0) * (kz1 - kz0))
            if m > 1e-3 and (ix * iz) / m > 0.56:
                dup = True
                break
        if not dup:
            kept.append(b)
    return kept


def _grp_of(b):
    x, z = b["cx"], b["cz"]
    if x < 6575 and -6760 <= z < -6670:
        return "glb2_frid"
    if x < 6675 and z < -6760 and not (x >= 6650 and z > -6810):
        return "glb2_frid"
    if (z < -6825 and x >= 6770) or (x >= 6845 and z < -6750):
        return "glb4_se"
    if x < 6680 and z >= -6760:
        return "glb5_nw"
    return "glb3_center"


def add_safe_lod2(scene, b, bbox, idx=0):
    """Use kbk.add_lod2_building unless the oriented bounding rect contains an interior asphalt pocket;
    in that case build directly from the exact concave OSM footprint so zero vertices invade GM_ASPHALT."""
    corners, met = kbk.oriented_rect_from_poly(b["polygon_world"])
    cx, cz, L, W = met["cx"], met["cz"], met["length"], met["width"]
    yaw_deg = math.degrees(met["yaw_rad"])
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    interior_asp = False
    for a in range(5):
        for bb in range(5):
            su = (a / 4.0 - 0.5) * 0.85
            sv = (bb / 4.0 - 0.5) * 0.85
            wx = cx + su * L * ca - sv * W * sa
            wz = cz + su * L * sa + sv * W * ca
            if scene.is_asphalt(wx, wz):
                interior_asp = True
                break
        if interior_asp:
            break
    if not interior_asp or float(b.get('area_m2') or 0) > 700.0:
        return kbk.add_lod2_building(scene, b, bbox, idx=idx)

    # Exact concave OSM polygon fallback
    poly = ensure_ccw(b["polygon_world"])
    if len(poly) > 3 and math.hypot(poly[0][0] - poly[-1][0], poly[0][1] - poly[-1][1]) < 0.2:
        poly = poly[:-1]
    poly = ensure_ccw(poly)
    pcx = sum(p[0] for p in poly) / len(poly)
    pcz = sum(p[1] for p in poly) / len(poly)
    shrunk = []
    for p in poly:
        px, pz = p[0], p[1]
        if scene.is_asphalt(px, pz):
            for t in (0.02, 0.05, 0.09, 0.14):
                qx = px + (pcx - px) * t
                qz = pz + (pcz - pz) * t
                if not scene.is_asphalt(qx, qz):
                    px, pz = qx, qz
                    break
        shrunk.append((px, pz))
    # Global shrink toward centroid until every vertex + edge sample + interior grid point is off asphalt
    def poly_touches_asphalt(pl):
        n = len(pl)
        for i in range(n):
            a = pl[i]; b = pl[(i + 1) % n]
            for t in (0.0, 0.25, 0.5, 0.75):
                px_e = a[0] + (b[0] - a[0]) * t
                pz_e = a[1] + (b[1] - a[1]) * t
                if scene.is_asphalt(px_e, pz_e):
                    return True
                for ox, oz in ((0.35, 0), (-0.35, 0), (0, 0.35), (0, -0.35)):
                    if scene.is_asphalt(px_e + ox, pz_e + oz):
                        return True
        cxp = sum(u[0] for u in pl) / n
        czp = sum(u[1] for u in pl) / n
        if scene.is_asphalt(cxp, czp):
            return True
        for u in pl:
            if scene.is_asphalt(0.5 * (u[0] + cxp), 0.5 * (u[1] + czp)):
                return True
        return False
    base_poly = list(shrunk)
    for sc_f in (1.0, 0.95, 0.90, 0.85, 0.80, 0.75, 0.70, 0.64, 0.58, 0.52, 0.46, 0.40):
        cand = [(pcx + (u[0] - pcx) * sc_f, pcz + (u[1] - pcz) * sc_f) for u in base_poly]
        if not poly_touches_asphalt(cand):
            shrunk = cand
            break
    else:
        shrunk = [(pcx + (u[0] - pcx) * 0.40, pcz + (u[1] - pcz) * 0.40) for u in base_poly]
    w_mat, r_type, r_mat, w_sty = kbk.pick_kassel_materials(b, idx)
    h_total = float(b.get("height_m") or 10.0)
    roof_allow = 2.6 if r_type in ("gable", "hip") else 0.4
    wall_h = max(3.2, h_total - roof_allow)
    floors = max(1, min(14, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.85, wall_h / floors))
    bname = kbk._ascii_clean(b.get("name") or b.get("id") or f"b_{idx}", 28).replace(" ", "_")
    bh = scene.add_building(
        shrunk, floors=floors, floor_h=floor_h, roof=r_type,
        roof_mat=r_mat, wall_mat=w_mat, plinth_h=0.65,
        mask=False, collider=True, name=f"b_{idx:03d}_{bname}",
    )
    for fk in list(bh.faces.keys()):
        try:
            Lf = float(bh.faces[fk]["L"])
            fr = bh.faces[fk]
        except Exception:
            continue
        if Lf < 6.0:
            continue
        mx = fr["p0"][0] + fr["ux"] * Lf * 0.5 + fr["nx"] * 0.4
        mz = fr["p0"][1] + fr["uz"] * Lf * 0.5 + fr["nz"] * 0.4
        if scene.is_asphalt(mx, mz):
            continue
        bays = max(1, min(4, int(round(Lf / 7.5))))
        bh.add_window_grid(fk, floors=floors, bays=bays, style=w_sty, recess=0.10)
    return bh


def add_window_wall_bays(scene, wx0, wz0, wx1, wz1, y_floor, wall_h, bays, wall_mat, frame_mat="WhiteFrameDE",
                         recess=0.18, win_h_frac=0.66, win_w_frac=0.48):
    """Add crisp 3D recessed windows + surrounding stone lintel/sill along a facade edge (outward normal auto)."""
    dx, dz = wx1 - wx0, wz1 - wz0
    L = math.hypot(dx, dz)
    if L < 2.0 or bays < 1:
        return
    ux, uz = dx / L, dz / L
    nx, nz = uz, -ux
    # verify outward via polygon? caller passes right normal (CCW polygon edge -> (dz,-dx))
    for b in range(bays):
        t = (b + 0.5) / bays
        cxp = wx0 + ux * L * t
        czp = wz0 + uz * L * t
        bw = min(2.4, (L / bays) * win_w_frac)
        bh = wall_h * win_h_frac
        yb = y_floor + wall_h * (0.5 - win_h_frac * 0.5)
        yt = yb + bh
        tx, tz = ux * bw * 0.5, uz * bw * 0.5
        # Stone sill + lintel frames
        for y_f0, y_f1, mat_f in ((yb - 0.18, yb, "StoneCorniceLightDE"), (yt, yt + 0.22, "StoneCorniceLightDE")):
            add_quad_world(scene,
                           (cxp - tx + nx * 0.08, y_f0, czp - tz + nz * 0.08),
                           (cxp + tx + nx * 0.08, y_f0, czp + tz + nz * 0.08),
                           (cxp + tx + nx * 0.08, y_f1, czp + tz + nz * 0.08),
                           (cxp - tx + nx * 0.08, y_f1, czp - tz + nz * 0.08),
                           mat_f, uv_scale=1.5, expected_n=(nx, 0, nz))
        # Recessed glass pane (THA7)
        add_quad_world(scene,
                       (cxp - tx * 0.88 - nx * recess, yb, czp - tz * 0.88 - nz * recess),
                       (cxp + tx * 0.88 - nx * recess, yb, czp + tz * 0.88 - nz * recess),
                       (cxp + tx * 0.88 - nx * recess, yt, czp + tz * 0.88 - nz * recess),
                       (cxp - tx * 0.88 - nx * recess, yt, czp - tz * 0.88 - nz * recess),
                       "THA7WindowAtlasDE", uv_scale=2.4, expected_n=(nx, 0, nz), uv_rect=(0.08, 0.50, 0.42, 0.98))
        # Left/right jamb reveal + top/bottom reveal (4 recessed wall faces)
        for sgn in (-1.0, 1.0):
            if sgn < 0:
                px_s, pz_s = cxp - tx * 0.88, czp - tz * 0.88
                ex, ez = cxp - tx * 1.02, czp - tz * 1.02
            else:
                px_s, pz_s = cxp + tx * 0.88, czp + tz * 0.88
                ex, ez = cxp + tx * 1.02, czp + tz * 1.02
            add_quad_world(scene,
                           (px_s, yb, pz_s), (ex, yb, ez), (ex, yt, ez), (px_s, yt, pz_s),
                           "TravertineCreamDE", uv_scale=1.5, expected_n=(-nx * (-sgn), 0, -nz * (-sgn)))
        # Mullion cross (thin vertical + horizontal frame)
        add_quad_world(scene,
                       (cxp - nx * (recess + 0.03), yb, czp - nz * (recess + 0.03)),
                       (cxp - nx * (recess + 0.03), yt, czp - nz * (recess + 0.03)),
                       (cxp + 0.05 * ux - nx * (recess + 0.03), yt, czp + 0.05 * uz - nz * (recess + 0.03)),
                       (cxp + 0.05 * ux - nx * (recess + 0.03), yb, czp + 0.05 * uz - nz * (recess + 0.03)),
                       frame_mat, uv_scale=1.2, expected_n=(nx, 0, nz))


def add_flat_roof_hvac(scene, minx, maxx, minz, maxz, y_roof, seed=1, n_units=3):
    rng = random.Random(seed)
    w, d = maxx - minx, maxz - minz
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


def add_park_bench_custom(scene, wx, wz, yaw_deg=0.0, length=1.85):
    # Ensure full 1.85m x 0.55m bench footprint + arm clearance is off asphalt
    r = math.radians(yaw_deg)
    ca, sa = math.cos(r), math.sin(r)
    needed_pad = max(1.15, length * 0.55)
    wx, wz = safe_spot(scene, wx, wz, pad=needed_pad, max_r=14.0)
    # Verify all 4 corners off asphalt; skip if still touching
    for su in (-length * 0.52, length * 0.52):
        for sv in (-0.35, 0.35):
            px = wx + su * ca - sv * sa
            pz = wz + su * sa + sv * ca
            if scene.is_asphalt(px, pz):
                return
    gy = float(scene.ground_y(wx, wz))
    add_oriented_box(scene, wx, wz, yaw_deg, -length * 0.5, length * 0.5, gy + 0.40, gy + 0.47, -0.24, 0.24, "BenchWoodDE", 1.5)
    nx, nz = -sa, ca
    add_oriented_box(scene, wx - nx * 0.22, wz - nz * 0.22, yaw_deg, -length * 0.5, length * 0.5, gy + 0.52, gy + 0.94, -0.04, 0.04, "BenchWoodDE", 1.5)
    for su in (-0.36, 0.36):
        add_cyl_world(scene, wx + su * length * ca, wz + su * length * sa, gy - 0.35, gy + 0.42, 0.04, "DarkMetalFrameDE", segs=6)


def add_bollard_custom(scene, wx, wz, height=0.95):
    wx, wz = safe_spot(scene, wx, wz, pad=0.65, max_r=10.0)
    if scene.is_asphalt(wx, wz):
        return
    gy = float(scene.ground_y(wx, wz))
    add_cyl_world(scene, wx, wz, gy - 0.30, gy + height, 0.075, "BollardSteelDE", segs=8)
    add_cyl_world(scene, wx, wz, gy + height - 0.12, gy + height - 0.04, 0.082, "WhitePaintDE", segs=8, cap_top=True)


def add_stvo_safe(scene, wx, wz, yaw=0.0, code="Z205", height=2.25):
    """Clean grounded StVO sign post (avoids mapkit clamp elevation offset)."""
    from mapkit.props import STVO_ATLAS_UV
    wx, wz = safe_spot(scene, wx, wz, pad=0.75, max_r=10.0)
    if scene.is_asphalt(wx, wz):
        return
    gy = float(scene.ground_y(wx, wz))
    add_cyl_world(scene, wx, wz, gy - 0.45, gy + height + 0.08, 0.032, "GalvSteelDE", segs=8)
    pw, ph = (0.76, 0.68) if code in ("Z205", "Z101") else (0.66, 0.66)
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
    # Front atlas face
    pts, flipped = _flip_for_normal(scene, fl, fr, tr, tl, (nx, 0, nz))
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if flipped:
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*scene.to_local(*p)) for p in pts]
    scene.mesh.add_face(idxs, "StvoSignsAtlasDE", uvs=uvs)
    # Back metal face
    bl = (wx - tx * pw * 0.5 - nx * 0.01, yc - ph * 0.5, wz - tz * pw * 0.5 - nz * 0.01)
    br = (wx + tx * pw * 0.5 - nx * 0.01, yc - ph * 0.5, wz + tz * pw * 0.5 - nz * 0.01)
    tr2 = (wx + tx * pw * 0.5 - nx * 0.01, yc + ph * 0.5, wz + tz * pw * 0.5 - nz * 0.01)
    tl2 = (wx - tx * pw * 0.5 - nx * 0.01, yc + ph * 0.5, wz - tz * pw * 0.5 - nz * 0.01)
    add_quad_world(scene, bl, br, tr2, tl2, "DarkMetalFrameDE", uv_scale=1.0, expected_n=(-nx, 0, -nz))


# ==============================================================================
# GLB 1: Friedrichsplatz Promenade, Karlsaue Steps, SW Tram & Catenary, Trees
# ==============================================================================

def build_plaza_promenade():
    scene = MapScene("ks006_friedrichsplatz_promenade", tiles=TILES, anchor_xz=(6700.0, -6790.0), radius=260.0)
    register_custom_materials(scene)
    fsb = scene.fsb
    rng = random.Random(6001)

    # Exclusion boxes around hero buildings & blocks so plaza paving never clips into walls
    keepouts = [
        (6630, 6726, -6880, -6788),   # Fridericianum
        (6718, 6735, -6837, -6824),   # Zwehrenturm
        (6752, 6797, -6798, -6762),   # Ottoneum
        (6742, 6863, -6758, -6676),   # Staatstheater
        (6741, 6885, -6680, -6631),   # Documenta-Halle
        (6672, 6755, -6920, -6849),   # Kulturhaus Dock 4
    ]

    def in_keepout(x, z, pad=0.8):
        for kx0, kx1, kz0, kz1 in keepouts:
            if kx0 - pad <= x <= kx1 + pad and kz0 - pad <= z <= kz1 + pad:
                return True
        return False

    # 1. Terrain-conformed Friedrichsplatz promenade paving
    # Extent covers Friedrichsplatz between Fridericianum, Ottoneum, Staatstheater, Documenta-Halle
    x0, x1 = 6702.0, 6852.0
    z0, z1 = -6868.0, -6752.0
    nx, nz = 34, 26
    dx = (x1 - x0) / nx
    dz = (z1 - z0) / nz

    def elev_pt(x, z, lift=0.032):
        if scene.is_asphalt(x, z):
            ry = float(fsb.surface_y(x, z, mode="road"))
            gy = float(fsb.hgt_at(x, z))
            return max(ry, gy) + min(lift, 0.026), True
        return float(fsb.hgt_at(x, z)) + lift, False

    # Build per-cell grid quads with alternating granite / basalt border bands
    for ix in range(nx):
        for iz in range(nz):
            xa = x0 + ix * dx
            xb = xa + dx
            za = z0 + iz * dz
            zb = za + dz
            cx, cz = 0.5 * (xa + xb), 0.5 * (za + zb)
            if in_keepout(cx, cz, pad=0.6):
                continue
            p00 = (xa, za); p10 = (xb, za); p11 = (xb, zb); p01 = (xa, zb)
            e00, a00 = elev_pt(*p00)
            e10, a10 = elev_pt(*p10)
            e11, a11 = elev_pt(*p11)
            e01, a01 = elev_pt(*p01)
            any_asp = a00 or a10 or a11 or a01
            if any_asp:
                # Clamp all 4 corners to <= road_y + 0.028 and use drivable material FS_DRIVABLE_PlazaGranite
                pts_fix = []
                for (px, pz) in (p00, p10, p11, p01):
                    ry = float(fsb.surface_y(px, pz, mode="road"))
                    if scene.is_asphalt(px, pz):
                        pts_fix.append((px, ry + 0.024, pz))
                    else:
                        pts_fix.append((px, max(float(fsb.hgt_at(px, pz)) + 0.024, ry + 0.024), pz))
                q00, q10, q11, q01 = pts_fix
                mat_use = "FS_DRIVABLE_PlazaGranite"
            else:
                # Formal geometric paving bands: basalt outer frame & cross-axis, warm light granite field
                border = (ix <= 1 or ix >= nx - 2 or iz <= 1 or iz >= nz - 2)
                axis_inlay = (abs(cx - 6778.0) < 5.5) or (abs(cz + 6812.0) < 4.5)
                inner_frame = (ix in (2, nx - 3) or iz in (2, nz -3))
                if border:
                    mat_use = "cobble_blue_de"
                elif axis_inlay:
                    # warm axis bands with fine alternating slab tones
                    mat_use = "block_warm_de" if (ix + iz) % 2 == 0 else "plaza_warm_slab_de"
                elif inner_frame:
                    mat_use = "block_warm_de" if (ix + iz) % 2 == 0 else "plaza_warm_slab_de"
                elif (ix - iz) % 9 == 0 or (ix + iz) % 11 == 0:
                    mat_use = "concrete_block_de"
                else:
                    # subtle 2x2 slab-block tonal checker across the granite field
                    tone = (((ix // 2) + (iz // 2)) % 2)
                    row_tone = (iz % 3 == 0)
                    if tone == 0:
                        mat_use = "plaza_granite_light_de" if row_tone else "granite_de"
                    else:
                        mat_use = "plaza_granite_dark_de" if row_tone else "granite_de"
                q00 = (xa, e00, za)
                q10 = (xb, e10, za)
                q11 = (xb, e11, zb)
                q01 = (xa, e01, zb)
            add_quad_world(scene, q00, q10, q11, q01, mat_use, uv_scale=4.0, expected_n=(0, 1, 0), smooth=True)

    # Secondary east/south plaza apron connecting toward Karlsaue steps (x 6750..6822, z -6882..-6866)
    for ix in range(18):
        xa = 6750.0 + ix * 4.0
        xb = xa + 4.0
        for iz in range(4):
            za = -6886.0 + iz * 4.0
            zb = za + 4.0
            cx, cz = 0.5 * (xa + xb), 0.5 * (za + zb)
            if in_keepout(cx, cz, pad=0.4):
                continue
            corners = [(xa, za), (xb, za), (xb, zb), (xa, zb)]
            els = []
            any_asp = False
            for px, pz in corners:
                e, a = elev_pt(px, pz, lift=0.034)
                els.append((px, e, pz))
                any_asp = any_asp or a
            mat_e = "FS_DRIVABLE_PlazaGranite" if any_asp else ("cobble_cool_de" if iz == 0 else ("plaza_granite_light_de" if (ix + iz) % 2 == 0 else "granite_de"))
            if any_asp:
                for j, (px, pz) in enumerate(corners):
                    ry = float(fsb.surface_y(px, pz, mode="road"))
                    els[j] = (px, ry + 0.024, pz)
            add_quad_world(scene, els[0], els[1], els[2], els[3], mat_e, uv_scale=4.0, expected_n=(0, 1, 0), smooth=True)

    # 2. Karlsaue terraced grand stair along south rim (x 6804..6842, z -6860 -> -6880)
    # 6 wide stone stairs conforming to live terrain, grounded with side skirts; skip any cell touching asphalt
    stair_x0, stair_x1 = 6804.0, 6842.0
    for si in range(6):
        za = -6860.0 - si * 2.6
        zb = za - 2.6
        xs_s = [stair_x0 + (stair_x1 - stair_x0) * k / 4.0 for k in range(5)]
        ya_vals = [float(fsb.hgt_at(x, za)) for x in xs_s]
        yb_vals = [float(fsb.hgt_at(x, zb)) for x in xs_s]
        for k in range(4):
            xa, xb = xs_s[k], xs_s[k + 1]
            corners_chk = [(xa, za), (xb, za), (xa, zb), (xb, zb), (0.5 * (xa + xb), 0.5 * (za + zb))]
            if any(scene.is_asphalt(cx_c, cz_c) for cx_c, cz_c in corners_chk):
                continue
            p0 = (xa, max(ya_vals[k], yb_vals[k]) + 0.09, za)
            p1 = (xb, max(ya_vals[k + 1], yb_vals[k + 1]) + 0.09, za)
            p2 = (xb, max(ya_vals[k + 1], yb_vals[k + 1]) + 0.05, zb)
            p3 = (xa, max(ya_vals[k], yb_vals[k]) + 0.05, zb)
            add_quad_world(scene, p0, p1, p2, p3, "TravertineLightDE", uv_scale=2.5, expected_n=(0, 1, 0), smooth=True)
            # Concrete riser face going down 1.6m into terrain (buried, no gap on slope)
            add_quad_world(scene,
                           (xa, p3[1] - 1.6, zb), (xb, p2[1] - 1.6, zb),
                           (xb, p2[1], zb), (xa, p3[1], zb),
                           "concrete_conc", uv_scale=2.5, expected_n=(0, 0, -1))
        # Side cheek walls (stone balustrades) only if both ends off asphalt
        for sgn_x, px in ((0, stair_x0), (1, stair_x1)):
            chk = [(px, za), (px, zb), (px - 0.35, za), (px + 0.35, za), (px - 0.35, zb), (px + 0.35, zb)]
            if any(scene.is_asphalt(cx_c, cz_c) for cx_c, cz_c in chk):
                continue
            y_top_a = float(fsb.hgt_at(px, za)) + 0.35
            y_top_b = float(fsb.hgt_at(px, zb)) + 0.35
            y_bot = min(float(fsb.hgt_at(px, za)), float(fsb.hgt_at(px, zb))) - 1.5
            nx_side = -1.0 if sgn_x == 0 else 1.0
            add_quad_world(scene, (px + nx_side * 0.35, y_bot, za), (px + nx_side * 0.35, y_bot, zb),
                           (px + nx_side * 0.35, y_top_b, zb), (px + nx_side * 0.35, y_top_a, za),
                           "TravertineCreamDE", uv_scale=2.5, expected_n=(nx_side, 0, 0))
            add_quad_world(scene, (px - 0.35, y_top_a, za), (px + 0.35, y_top_a, za),
                           (px + 0.35, y_top_b, zb), (px - 0.35, y_top_b, zb),
                           "TravertineLightDE", uv_scale=2.0, expected_n=(0, 1, 0))

    # 3. SW Obere Koenigsstrasse tram rails & cobble beds along OSM geometry clipped to sector bbox
    tram_lines = [
        [(6508.0, -6866.7), (6536.11, -6894.13), (6556.0, -6909.5)],
        [(6551.0, -6909.5), (6503.58, -6867.1), (6500.5, -6864.0)],
    ]
    bx0, bx1, bz0, bz1 = SECTOR_BBOX

    def clamp_pts(pts):
        out = []
        for x, z in pts:
            out.append((max(bx0 + 0.8, min(bx1 - 0.8, x)), max(bz0 + 0.8, min(bz1 - 0.8, z))))
        return out

    for ti, raw_pts in enumerate(tram_lines):
        pts = clamp_pts(raw_pts)
        for i in range(len(pts) - 1):
            ax, az = pts[i]
            bx_1, bz_1 = pts[i + 1]
            dx_t, dz_t = bx_1 - ax, bz_1 - az
            L = math.hypot(dx_t, dz_t)
            if L < 0.5:
                continue
            ux_s, uz_s = dx_t / L, dz_t / L
            vx_s, vz_s = -uz_s, ux_s

            def pt_road(px, pz, off, lift):
                x = px + vx_s * off
                z = pz + vz_s * off
                if fsb.has_asphalt_pad(x, z, pad=0.05):
                    ry = float(fsb.surface_y(x, z, mode="road"))
                else:
                    ry = float(fsb.surface_y(x, z, mode="max_ground"))
                return (x, ry + lift, z)

            # Cobble bed strip 2.2m wide at +0.012
            b0 = pt_road(ax, az, -1.1, 0.012)
            b1 = pt_road(bx_1, bz_1, -1.1, 0.012)
            b2 = pt_road(bx_1, bz_1, 1.1, 0.012)
            b3 = pt_road(ax, az, 1.1, 0.012)
            add_quad_world(scene, b0, b1, b2, b3, "FS_DRIVABLE_TramCobbleBed", uv_scale=2.5, expected_n=(0, 1, 0))
            # Twin steel rails gauge 1.435m (offset +-0.72m), width 0.11m, lift +0.030
            for r_off in (-0.72, 0.72):
                r0 = pt_road(ax, az, r_off - 0.055, 0.030)
                r1 = pt_road(bx_1, bz_1, r_off - 0.055, 0.030)
                r2 = pt_road(bx_1, bz_1, r_off + 0.055, 0.030)
                r3 = pt_road(ax, az, r_off + 0.055, 0.030)
                add_quad_world(scene, r0, r1, r2, r3, "FS_DRIVABLE_TramRail", uv_scale=1.0, expected_n=(0, 1, 0))

    # Catenary masts along SW tram corridor (safe off asphalt) + overhead contact wires
    mast_spots = [
        (6518.0, -6882.0), (6532.0, -6896.0),
        (6496.0, -6858.0), (6556.0, -6890.0),
    ]
    masts = []
    for mx, mz in mast_spots:
        mx, mz = safe_spot(scene, mx, mz, pad=0.85, max_r=6.0)
        if not (bx0 + 1.5 <= mx <= bx1 - 1.5 and bz0 + 1.5 <= mz <= bz1 - 1.5):
            continue
        gy = float(fsb.surface_y(mx, mz, mode="max_ground")) + 0.02
        add_cyl_world(scene, mx, mz, gy - 0.7, gy + 8.3, 0.11, "GalvSteelDE", segs=10)
        add_cyl_world(scene, mx, mz, gy, gy + 0.45, 0.19, "DarkMetalFrameDE", segs=10)
        # Arm toward track centerline (toward (6530,-6888))
        dx_a, dz_a = 6530.0 - mx, -6888.0 - mz
        la = math.hypot(dx_a, dz_a) or 1.0
        dx_a, dz_a = dx_a / la, dz_a / la
        arm_len = min(4.6, la)
        x1m, z1m = mx + dx_a * arm_len, mz + dz_a * arm_len
        # Curved-style cantilever bracket: upper arm + diagonal tie rod + ceramic insulator
        yaw_a = math.degrees(math.atan2(dz_a, dx_a))
        add_oriented_box(scene, 0.5 * (mx + x1m), 0.5 * (mz + z1m), yaw_a, -arm_len * 0.5, arm_len * 0.5,
                         gy + 7.25, gy + 7.37, -0.055, 0.055, "GalvSteelDE", 1.5, skip_bottom=True)
        # Angled tie rod from mast top (+8.2m) down to arm tip (+7.35m)
        add_quad_world(scene,
                       (mx, gy + 8.2, mz), (mx + 0.045 * dx_a, gy + 8.2, mz + 0.045 * dz_a),
                       (x1m + 0.045 * dx_a, gy + 7.36, mz + 0.045 * dz_a), (x1m, gy + 7.36, z1m),
                       "CatenaryWireDE", uv_scale=1.5, expected_n=(-dz_a, 0.5, dx_a))
        add_quad_world(scene,
                       (mx, gy + 8.2, mz), (x1m, gy + 7.36, z1m),
                       (x1m + 0.045 * dx_a, gy + 7.36, mz + 0.045 * dz_a), (mx + 0.045 * dx_a, gy + 8.2, mz + 0.045 * dz_a),
                       "CatenaryWireDE", uv_scale=1.5, expected_n=(dz_a, 0.5, -dx_a))
        # Insulator stack + hanger drop to contact wire
        add_oriented_box(scene, x1m, z1m, yaw_a, -0.16, 0.16, gy + 5.86, gy + 6.22, -0.075, 0.075, "WhitePaintDE", 1.5, skip_bottom=True)
        add_cyl_world(scene, x1m, z1m, gy + 5.78, gy + 6.24, 0.04, "CatenaryWireDE", segs=6, cap_top=False)
        masts.append((mx, mz, gy + 5.80))

    # Span wires connecting adjacent masts
    for i in range(len(masts) - 1):
        ax_s, az_s, ay_s = masts[i]
        bx_s, bz_s, by_s = masts[i + 1]
        add_quad_world(scene,
                       (ax_s, ay_s + 2.25, az_s), (ax_s + 0.03, ay_s + 2.25, az_s),
                       (bx_s + 0.03, by_s + 2.25, bz_s), (bx_s, by_s + 2.25, bz_s),
                       "CatenaryWireDE", uv_scale=2.0, expected_n=(0, 0, 1))
        add_quad_world(scene,
                       (ax_s, ay_s + 2.25, az_s), (bx_s, by_s + 2.25, bz_s),
                       (bx_s + 0.03, by_s + 2.25, bz_s), (ax_s + 0.03, ay_s + 2.25, az_s),
                       "CatenaryWireDE", uv_scale=2.0, expected_n=(0, 0, -1))

    # SW Friedrichsplatz tram platform: tactile yellow strip + glass tram shelter (verified clear of GM_ASPHALT)
    sh_x, sh_z, sh_yaw = 6532.0, -6884.0, 45.0
    if not scene.is_asphalt(sh_x, sh_z) and not fsb.has_asphalt_pad(sh_x, sh_z, pad=2.2):
        try:
            scene.add_bus_shelter((sh_x, sh_z), yaw=sh_yaw, bays=2, style="de_glass_dark")
        except Exception as exc:
            print(f"  [warn] tram shelter skipped: {exc}")
    # Tactile tactile guidance strip along platform edge (parallel to track at 2.4m offset toward plaza)
    for k in range(8):
        t0 = k / 8.0
        t1 = (k + 1) / 8.0
        tx0, tz0 = 6518.0 + t0 * 22.0, -6872.0 + t0 * 22.0
        tx1, tz1 = 6518.0 + t1 * 22.0, -6872.0 + t1 * 22.0
        # offset perpendicular toward NW (plaza side): (-0.707, +0.707) in wz? track runs (+1,+1) SE, so perp NW = (+0.707, -0.707)
        ox_p, oz_p = 0.707 * 1.6, -0.707 * 1.6
        pts_tac = [(tx0 + ox_p, tz0 + oz_p), (tx1 + ox_p, tz1 + oz_p),
                   (tx1 + ox_p + 0.707 * 0.42, tz1 + oz_p + 0.707 * 0.42),
                   (tx0 + ox_p + 0.707 * 0.42, tz0 + oz_p + 0.707 * 0.42)]
        if all(not scene.is_asphalt(px, pz) and not fsb.has_asphalt_pad(px, pz, pad=0.1) for px, pz in pts_tac):
            q = [(px, float(fsb.hgt_at(px, pz)) + 0.045, pz) for px, pz in pts_tac]
            add_quad_world(scene, q[0], q[1], q[2], q[3], "TactileYellowDE", uv_scale=1.2, expected_n=(0, 1, 0))

    # Contact wires from masts along tram track direction (height +5.80 > 5.20 clearance)
    wire_polylines = [
        [(6508.0, -6866.7), (6536.11, -6894.13), (6555.5, -6909.0)],
        [(6550.0, -6909.0), (6503.58, -6867.1), (6500.8, -6864.2)],
    ]
    for wpts in wire_polylines:
        wpts = clamp_pts(wpts)
        for i in range(len(wpts) - 1):
            ax, az = wpts[i]; bx_1, bz_1 = wpts[i + 1]
            ya = float(fsb.surface_y(ax, az, mode="max_ground")) + 5.85
            yb = float(fsb.surface_y(bx_1, bz_1, mode="max_ground")) + 5.85
            dxw, dzw = bx_1 - ax, bz_1 - az
            Lw = math.hypot(dxw, dzw) or 1.0
            vxw, vzw = -dzw / Lw * 0.032, dxw / Lw * 0.032
            # Vertical ribbon (double-sided)
            add_quad_world(scene, (ax, ya - 0.032, az), (bx_1, yb - 0.032, bz_1),
                           (bx_1, yb + 0.032, bz_1), (ax, ya + 0.032, az),
                           "CatenaryWireDE", uv_scale=2.0, expected_n=(vxw, 0, vzw))
            add_quad_world(scene, (ax, ya - 0.032, az), (ax, ya + 0.032, az),
                           (bx_1, yb + 0.032, bz_1), (bx_1, yb - 0.032, bz_1),
                           "CatenaryWireDE", uv_scale=2.0, expected_n=(0, 0, 1))

    # 4. Street Furniture: NVV stop pylons, benches, bollards, hex planters, lamps, StVO signs
    pylons = [(6536.5, -6890.5, 135.0), (6504.0, -6861.0, 315.0)]
    for px, pz, pyaw in pylons:
        px, pz = safe_spot(scene, px, pz, pad=0.7)
        try:
            furniture_de.add_nvv_stop_pylon(scene, pos_xz=(px, pz), yaw=pyaw)
        except Exception as exc:
            print(f"  [warn] nvv pylon skipped: {exc}")

    bench_spots = [
        (6724.0, -6845.5, 45.0), (6732.0, -6853.5, 45.0),
        (6738.0, -6796.0, 115.0), (6742.0, -6788.0, 115.0),
        (6768.0, -6802.0, 20.0), (6782.0, -6805.0, 20.0),
        (6804.0, -6822.0, 290.0), (6812.0, -6802.0, 250.0),
        (6830.0, -6784.0, 215.0), (6826.0, -6768.0, 190.0),
        (6732.0, -6776.0, 60.0), (6724.0, -6768.0, 60.0),
        (6776.0, -6868.0, 0.0), (6788.0, -6868.0, 0.0),
    ]
    for bx, bz, byaw in bench_spots:
        add_park_bench_custom(scene, bx, bz, yaw_deg=byaw)

    bollard_spots = [
        (6722.0, -6844.0), (6726.0, -6848.0), (6730.0, -6852.0),
        (6744.0, -6800.0), (6742.0, -6794.0), (6750.0, -6796.0),
        (6822.0, -6774.0), (6826.0, -6770.0), (6830.0, -6766.0),
        (6800.0, -6820.0), (6804.0, -6824.0), (6808.0, -6828.0),
    ]
    for bx, bz in bollard_spots:
        add_bollard_custom(scene, bx, bz, height=0.95)

    planter_spots = [
        (6738.0, -6840.0, 0.0, 11), (6746.0, -6782.0, 45.0, 12),
        (6802.0, -6810.0, 90.0, 13), (6818.0, -6776.0, 135.0, 14),
        (6734.0, -6770.0, 180.0, 15), (6796.0, -6864.0, 225.0, 16),
    ]
    for px, pz, pyaw, sd in planter_spots:
        px, pz = safe_spot(scene, px, pz, pad=0.85)
        try:
            furniture_de.add_hex_concrete_planter(scene, pos_xz=(px, pz), yaw=pyaw, with_shrub=True, seed=sd)
        except Exception as exc:
            print(f"  [warn] planter skipped: {exc}")

    # 4b. Friedrichsplatz Park Parterre Lawns, Outdoor Documenta Art & Cafe Terraces (all asphalt/building-safe)
    def _is_clear_spot(wx, wz, rad=1.0):
        if scene.is_asphalt(wx, wz) or fsb.has_asphalt_pad(wx, wz, pad=0.15):
            return False
        for dx, dz in ((0, 0), (rad, 0), (-rad, 0), (0, rad), (0, -rad),
                       (rad * 0.70, rad * 0.70), (-rad * 0.70, rad * 0.70),
                       (rad * 0.70, -rad * 0.70), (-rad * 0.70, -rad * 0.70)):
            px, pz = wx + dx, wz + dz
            if scene.is_asphalt(px, pz) or fsb.has_asphalt_pad(px, pz, pad=0.15):
                return False
            if in_keepout(px, pz, pad=0.6):
                return False
        return True

    def _add_lawn_rect(x0, x1, z0, z1, nx_l=4, nz_l=3, lift=0.045):
        # Verify full grid clear of asphalt & keepouts before adding embankment lawn
        xs_l = [x0 + (x1 - x0) * i / nx_l for i in range(nx_l + 1)]
        zs_l = [z0 + (z1 - z0) * j / nz_l for j in range(nz_l + 1)]
        for px in xs_l:
            for pz in zs_l:
                if scene.is_asphalt(px, pz) or fsb.has_asphalt_pad(px, pz, pad=0.12) or in_keepout(px, pz, pad=0.5):
                    return False
        # Low granite kerb border + sloped green turf cap
        for i in range(nx_l):
            for j in range(nz_l):
                xa, xb = xs_l[i], xs_l[i + 1]; za, zb = zs_l[j], zs_l[j + 1]
                q00 = (xa, float(fsb.hgt_at(xa, za)) + lift, za)
                q10 = (xb, float(fsb.hgt_at(xb, za)) + lift, za)
                q11 = (xb, float(fsb.hgt_at(xb, zb)) + lift, zb)
                q01 = (xa, float(fsb.hgt_at(xa, zb)) + lift, zb)
                add_quad_world(scene, q00, q10, q11, q01, "grass", uv_scale=3.0, expected_n=(0, 1, 0), smooth=True)
        # Stone edging strips around perimeter
        for seg in (
            ((x0, z0), (x1, z0), (x1, z0 + 0.26), (x0, z0 + 0.26)),
            ((x0, z1 - 0.26), (x1, z1 - 0.26), (x1, z1), (x0, z1)),
            ((x0, z0), (x0 + 0.26, z0), (x0 + 0.26, z1), (x0, z1)),
            ((x1 - 0.26, z0), (x1, z0), (x1, z1), (x1 - 0.26, z1)),
        ):
            p0, p1, p2, p3 = seg
            q0 = (p0[0], float(fsb.hgt_at(*p0)) + lift + 0.06, p0[1])
            q1 = (p1[0], float(fsb.hgt_at(*p1)) + lift + 0.06, p1[1])
            q2 = (p2[0], float(fsb.hgt_at(*p2)) + lift + 0.06, p2[1])
            q3 = (p3[0], float(fsb.hgt_at(*p3)) + lift + 0.06, p3[1])
            add_quad_world(scene, q0, q1, q2, q3, "granite_de", uv_scale=1.8, expected_n=(0, 1, 0))
        return True

    # Verified clear parterre meadows (south transit lawn & Documenta-Halle forecourt lawn)
    lawn_added = 0
    for (lx0, lx1, lz0, lz1) in (
        (6518.0, 6544.0, -6888.0, -6876.0),   # SW Friedrichsplatz tram platform green buffer
        (6752.0, 6770.0, -6674.0, -6662.0),   # Documenta-Halle SW forecourt green island
        (6734.0, 6748.0, -6868.0, -6858.0),   # South rim parterre strip
    ):
        if _add_lawn_rect(lx0, lx1, lz0, lz1):
            lawn_added += 1

    # 4b-3. Formal flower parterres inside the verified clear lawns (raised stone kerb, clipped green border, color bands)
    def _add_flower_parterre(bx0, bx1, bz0, bz1, kind=0):
        # inset bed slightly inside lawn
        x0b, x1b = bx0 + 0.95, bx1 - 0.95
        z0b, z1b = bz0 + 0.95, bz1 - 0.95
        if x1b - x0b < 2.0 or z1b - z0b < 2.0:
            return
        # stone kerb (4 sides)
        k_h = 0.14
        def _gbox(xa, xb, za, zb, y0off, y1off, mat, uv=1.8):
            cxm, czm = 0.5 * (xa + xb), 0.5 * (za + zb)
            gy_ = float(fsb.hgt_at(cxm, czm))
            add_box_world(scene, xa, xb, gy_ + y0off, gy_ + y1off, za, zb, mat, uv)
        for (sx0, sx1, sz0, sz1) in (
            (x0b, x1b, z0b, z0b + 0.22), (x0b, x1b, z1b - 0.22, z1b),
            (x0b, x0b + 0.22, z0b, z1b), (x1b - 0.22, x1b, z0b, z1b),
        ):
            _gbox(sx0, sx1, sz0, sz1, -0.10, k_h, "granite_de", 1.6)
        # dark soil bed
        _gbox(x0b + 0.22, x1b - 0.22, z0b + 0.22, z1b - 0.22, -0.08, 0.10, "ParterreSoilDE", 2.0)
        # clipped low box hedge border (green band just inside kerb)
        hb = 0.42
        for (sx0, sx1, sz0, sz1) in (
            (x0b + 0.24, x1b - 0.24, z0b + 0.24, z0b + 0.24 + hb), (x0b + 0.24, x1b - 0.24, z1b - 0.24 - hb, z1b - 0.24),
            (x0b + 0.24, x0b + 0.24 + hb, z0b + 0.24 + hb, z1b - 0.24 - hb), (x1b - 0.24 - hb, x1b - 0.24, z0b + 0.24 + hb, z1b - 0.24 - hb),
        ):
            _gbox(sx0, sx1, sz0, sz1, 0.06, 0.46, "ParterreGreenDE", 1.6)
        # inner flower field
        ix0, ix1 = x0b + 0.24 + hb + 0.10, x1b - 0.24 - hb - 0.10
        iz0, iz1 = z0b + 0.24 + hb + 0.10, z1b - 0.24 - hb - 0.10
        cols_seq = [
            ("FlowerRedDE", "FlowerYellowDE", "FlowerWhiteDE"),
            ("FlowerPurpleDE", "FlowerWhiteDE", "FlowerRedDE"),
            ("FlowerYellowDE", "FlowerPurpleDE", "FlowerWhiteDE"),
        ][kind % 3]
        if kind % 2 == 0:
            # longitudinal striped bands (3 colors)
            n_bands = 3
            for kb_ in range(n_bands):
                za_ = iz0 + (iz1 - iz0) * kb_ / n_bands
                zb_ = iz0 + (iz1 - iz0) * (kb_ + 1) / n_bands
                col_ = cols_seq[kb_ % len(cols_seq)]
                # split along x into ~1.6m tufts for varied heights
                nx_t = max(2, int(round((ix1 - ix0) / 1.5)))
                for kx_ in range(nx_t):
                    xa_ = ix0 + (ix1 - ix0) * kx_ / nx_t
                    xb_ = ix0 + (ix1 - ix0) * (kx_ + 1) / nx_t
                    _gbox(xa_ + 0.05, xb_ - 0.05, za_ + 0.12, zb_ - 0.12, 0.08, 0.26, "ParterreGreenDE", 1.6)
                    h_f = 0.44 + 0.05 * ((kx_ + kb_) % 2)
                    _gbox(xa_ + 0.16, xb_ - 0.16, za_ + 0.24, zb_ - 0.24, 0.24, h_f, col_, 1.5)
        else:
            # checkerboard carpet pattern (2x2 or 3x2 tiles alternating two colors with white accent dots)
            nx_t = max(2, int(round((ix1 - ix0) / 1.9)))
            nz_t = max(2, int(round((iz1 - iz0) / 1.7)))
            for kx_ in range(nx_t):
                xa_ = ix0 + (ix1 - ix0) * kx_ / nx_t
                xb_ = ix0 + (ix1 - ix0) * (kx_ + 1) / nx_t
                for kz_ in range(nz_t):
                    za_ = iz0 + (iz1 - iz0) * kz_ / nz_t
                    zb_ = iz0 + (iz1 - iz0) * (kz_ + 1) / nz_t
                    col_ = cols_seq[(kx_ + kz_) % 2]
                    _gbox(xa_ + 0.05, xb_ - 0.05, za_ + 0.05, zb_ - 0.05, 0.08, 0.27, "ParterreGreenDE", 1.6)
                    _gbox(xa_ + 0.18, xb_ - 0.18, za_ + 0.18, zb_ - 0.18, 0.24, 0.46, col_, 1.5)
                    # central white blossom accent
                    xm_ = 0.5 * (xa_ + xb_); zm_ = 0.5 * (za_ + zb_)
                    _gbox(xm_ - 0.28, xm_ + 0.28, zm_ - 0.26, zm_ + 0.26, 0.42, 0.58, "FlowerWhiteDE", 1.4)

    _add_flower_parterre(6734.0, 6748.0, -6868.0, -6858.0, kind=0)   # south rim twin striped beds
    _add_flower_parterre(6752.0, 6770.0, -6674.0, -6662.0, kind=1)   # Documenta forecourt checker carpet
    _add_flower_parterre(6518.0, 6544.0, -6888.0, -6876.0, kind=0)   # SW tram buffer long striped parterre

    # Extra pair of freestanding low flower planters on verified clear central apron spots
    for (fx_p, fz_p, fkind) in ((6758.0, -6826.0, 1), (6804.0, -6816.0, 2), (6762.0, -6792.0, 0)):
        if _is_clear_spot(fx_p, fz_p, rad=1.8):
            _add_flower_parterre(fx_p - 1.9, fx_p + 1.9, fz_p - 1.5, fz_p + 1.5, kind=fkind)

    # Outdoor Documenta art installations: iconic steel Rahmenbau (Haus-Rucker-Co 1977) + monumental steel pickaxe
    # 1. Rahmenbau open steel walkway frame at (6804, -6800) -- verified clear off GM_ASPHALT
    rb_x, rb_z = 6804.0, -6800.0
    if _is_clear_spot(rb_x, rb_z, rad=2.4):
        gy_r = float(fsb.hgt_at(rb_x, rb_z))
        # Open cubic structural steel portal frame (3 bays) with narrow elevated walkway
        rb_len = 5.6; rb_w = 2.2; rb_h = 3.8
        for ix in (-0.5, 0.0, 0.5):
            for iz in (-0.5, 0.5):
                px_r = rb_x + ix * rb_len
                pz_r = rb_z + iz * rb_w
                add_box_world(scene, px_r - 0.09, px_r + 0.09, gy_r - 0.5, gy_r + rb_h, pz_r - 0.09, pz_r + 0.09, "BollardSteelDE", 1.5)
        # Top longitudinal & transverse steel beams
        for iz in (-0.5, 0.5):
            add_oriented_box(scene, rb_x, rb_z + iz * rb_w, 0.0, -rb_len * 0.52, rb_len * 0.52, gy_r + rb_h - 0.08, gy_r + rb_h + 0.08,
                             -0.07, 0.07, "BollardSteelDE", 1.5)
        for ix in (-0.5, 0.0, 0.5):
            add_oriented_box(scene, rb_x + ix * rb_len, rb_z, 0.0, -rb_w * 0.52, rb_w * 0.52, gy_r + rb_h - 0.08, gy_r + rb_h + 0.08,
                             -0.07, 0.07, "BollardSteelDE", 1.5)
        # Elevated timber/steel walkway deck + side rails
        add_box_world(scene, rb_x - rb_len * 0.48, rb_x + rb_len * 0.48, gy_r + 1.55, gy_r + 1.68,
                      rb_z - rb_w * 0.34, rb_z + rb_w * 0.34, "BenchWoodDE", 1.8)
        for iz in (-0.34, 0.34):
            add_box_world(scene, rb_x - rb_len * 0.48, rb_x + rb_len * 0.48, gy_r + 2.35, gy_r + 2.43,
                          rb_z + iz * rb_w - 0.04, rb_z + iz * rb_w + 0.04, "BollardSteelDE", 1.5)

    # 2. Monumental Kasco steel pickaxe art sculpture (Friedrichsplatz post-war art motif) at (6836, -6844)
    for pk_x, pk_z, pk_yaw in ((6834.0, -6843.0, 24.0),):
        if _is_clear_spot(pk_x, pk_z, rad=1.8):
            gy_p = float(fsb.hgt_at(pk_x, pk_z))
            add_oriented_box(scene, pk_x, pk_z, pk_yaw, -0.20, 0.20, gy_p - 0.3, gy_p + 3.2, 0.15, 0.42, "DarkBronzeDE", 1.8)
            add_oriented_box(scene, pk_x, pk_z, pk_yaw, -0.95, 0.95, gy_p + 2.7, gy_p + 3.15, -0.38, 0.38, "DarkBronzeDE", 1.8)
            add_box_world(scene, pk_x - 0.85, pk_x + 0.85, gy_p, gy_p + 0.55, pk_z - 0.85, pk_z + 0.85, "concrete_conc", 2.0)

    # 3. Cafe terrace umbrellas + bistro tables at verified clear spots (6800,-6794) & (6792,-6798)
    for ux_c, uz_c, ucol in ((6800.0, -6794.0, "WhitePaintDE"), (6792.0, -6798.0, "WhitePaintDE"), (6805.0, -6790.0, "TravertineLightDE")):
        if _is_clear_spot(ux_c, uz_c, rad=1.6):
            gy_u = float(fsb.hgt_at(ux_c, uz_c))
            add_cyl_world(scene, ux_c, uz_c, gy_u - 0.25, gy_u + 2.35, 0.045, "GalvSteelDE", segs=6)
            add_cone_world(scene, ux_c, uz_c, gy_u + 2.15, gy_u + 2.62, 1.45, 0.06, ucol, segs=8, uv_scale=1.8)
            add_cyl_world(scene, ux_c, uz_c, gy_u - 0.15, gy_u + 0.75, 0.42, "WhitePaintDE", segs=8)
            add_cyl_world(scene, ux_c, uz_c, gy_u + 0.74, gy_u + 0.79, 0.46, "BenchWoodDE", segs=8)

    # 4. Plaza drinking fountain at (6772, -6866) if clear
    for fx_d, fz_d in ((6772.0, -6866.0), (6788.0, -6872.0), (6824.0, -6828.0)):
        if _is_clear_spot(fx_d, fz_d, rad=1.1):
            gy_f = float(fsb.hgt_at(fx_d, fz_d))
            add_cyl_world(scene, fx_d, fz_d, gy_f - 0.25, gy_f + 0.52, 0.72, "granite_de", segs=12)
            add_cyl_world(scene, fx_d, fz_d, gy_f + 0.52, gy_f + 0.62, 0.24, "GalvSteelDE", segs=10)
            add_cyl_world(scene, fx_d, fz_d, gy_f + 0.62, gy_f + 1.15, 0.055, "DarkBronzeDE", segs=8)
            add_box_world(scene, fx_d - 0.14, fx_d + 0.14, gy_f + 1.12, gy_f + 1.19, fz_d - 0.14, fz_d + 0.14, "DarkBronzeDE", 1.2)
            break

    # Plaza street lamps around Friedrichsplatz perimeter (deduped, off asphalt)
    lamp_spots = [
        (6724.0, -6852.0), (6742.0, -6804.0), (6752.0, -6768.0),
        (6784.0, -6808.0), (6812.0, -6832.0), (6836.0, -6812.0),
        (6838.0, -6778.0), (6812.0, -6762.0), (6776.0, -6864.0),
        (6752.0, -6876.0), (6528.0, -6884.0), (6548.0, -6902.0),
    ]
    for lx, lz in lamp_spots:
        add_simple_lamp(scene, lx, lz, height=7.4)

    # StVO signs near tram crossings / plaza approaches
    add_stvo_safe(scene, 6512.0, -6880.0, yaw=135.0, code="H", height=2.45)
    add_stvo_safe(scene, 6546.0, -6896.0, yaw=315.0, code="H", height=2.45)
    add_stvo_safe(scene, 6740.0, -6804.0, yaw=180.0, code="Z205", height=2.25)
    add_stvo_safe(scene, 6812.0, -6772.0, yaw=240.0, code="Z274-30", height=2.2)
    add_stvo_safe(scene, 6734.0, -6776.0, yaw=30.0, code="Z215", height=2.25)
    add_stvo_safe(scene, 6804.0, -6824.0, yaw=300.0, code="Z205", height=2.25)

    # 4b-2. Cycle 3 plaza polish: dark basalt inlaid band network, parterre kerbs, forecourt furniture
    def _band_clear(x0, x1, z0, z1):
        for px in (x0, 0.5 * (x0 + x1), x1):
            for pz in (z0, 0.5 * (z0 + z1), z1):
                if scene.is_asphalt(px, pz) or fsb.has_asphalt_pad(px, pz, pad=0.10) or in_keepout(px, pz, pad=0.35):
                    return False
        return True

    def _add_ground_band(x0, x1, z0, z1, mat="BasaltBandDE", seg=2.4, lift=0.046):
        if x1 < x0: x0, x1 = x1, x0
        if z1 < z0: z0, z1 = z1, z0
        nxs = max(1, int(round((x1 - x0) / seg)))
        nzs = max(1, int(round((z1 - z0) / seg)))
        for ix in range(nxs):
            xa = x0 + (x1 - x0) * ix / nxs; xb = x0 + (x1 - x0) * (ix + 1) / nxs
            for iz in range(nzs):
                za = z0 + (z1 - z0) * iz / nzs; zb = z0 + (z1 - z0) * (iz + 1) / nzs
                if not _band_clear(xa, xb, za, zb):
                    continue
                q = [(xa, float(fsb.hgt_at(xa, za)) + lift, za), (xb, float(fsb.hgt_at(xb, za)) + lift, za),
                     (xb, float(fsb.hgt_at(xb, zb)) + lift, zb), (xa, float(fsb.hgt_at(xa, zb)) + lift, zb)]
                add_quad_world(scene, q[0], q[1], q[2], q[3], mat, uv_scale=1.7, expected_n=(0, 1, 0), smooth=True)

    # Outer basalt frame around central Friedrichsplatz apron (x 6744..6812, z -6840..-6786), 1.1 m wide
    for (bx0, bx1, bz0, bz1) in (
        (6744.0, 6812.0, -6840.6, -6839.5), (6744.0, 6812.0, -6786.5, -6785.4),
        (6744.0, 6745.1, -6840.6, -6785.4), (6810.9, 6812.0, -6840.6, -6785.4),
        (6744.0, 6812.0, -6813.6, -6812.5), (6744.0, 6812.0, -6805.6, -6804.5),
        (6777.3, 6778.6, -6840.6, -6785.4),
        (6761.0, 6762.1, -6828.0, -6798.0), (6794.0, 6795.1, -6828.0, -6798.0),
        (6761.0, 6795.1, -6828.0, -6826.9), (6761.0, 6795.1, -6799.1, -6798.0),
    ):
        _add_ground_band(bx0, bx1, bz0, bz1, "BasaltBandDE", seg=2.6, lift=0.047)

    # Fine basalt joint strips subdividing the central granite apron slabs (0.18m wide)
    for xj in (6755.5, 6767.0, 6785.0, 6796.5, 6803.0):
        _add_ground_band(xj, xj + 0.18, -6840.0, -6786.0, "BasaltBandDE", seg=3.0, lift=0.049)
    for zj in (-6833.0, -6820.5, -6809.0, -6793.0):
        _add_ground_band(6744.0, 6812.0, zj, zj + 0.18, "BasaltBandDE", seg=3.0, lift=0.049)

    # Parterre kerb bands around the south-rim and Documenta forecourt lawns
    for (bx0, bx1, bz0, bz1) in (
        (6733.4, 6748.6, -6868.6, -6857.4),
        (6751.4, 6770.6, -6674.6, -6661.4),
    ):
        for (sx0, sx1, sz0, sz1) in (
            (bx0, bx1, bz0, bz0 + 0.34), (bx0, bx1, bz1 - 0.34, bz1),
            (bx0, bx0 + 0.34, bz0, bz1), (bx1 - 0.34, bx1, bz0, bz1),
        ):
            _add_ground_band(sx0, sx1, sz0, sz1, "BasaltBandDE", seg=3.0, lift=0.052)

    # Forecourt furniture cluster near Fridericianum steps (bollards + benches on terrace clear of asphalt)
    for bx, bz in ((6648.0, -6808.0), (6652.0, -6802.0), (6656.0, -6808.0), (6662.0, -6800.0),
                   (6666.0, -6808.0), (6672.0, -6802.0), (6678.0, -6808.0)):
        add_bollard_custom(scene, bx, bz, height=0.92)
    for bx, bz, byaw in ((6650.0, -6814.0, 315.0), (6660.0, -6818.0, 315.0), (6642.0, -6802.0, 315.0)):
        add_park_bench_custom(scene, bx, bz, yaw_deg=byaw)

    # 5. Native Trees (manifest entries only, >= 8.5m apart, off asphalt & outside buildings)
    tree_candidates = [
        # Friedrichsplatz formal tree grove (double rows flanking east/south plaza)
        (6728.0, -6862.0, "linden", 0.90), (6744.0, -6860.0, "linden", 0.88),
        (6818.0, -6818.0, "linden", 0.92), (6828.0, -6796.0, "linden", 0.88),
        (6824.0, -6774.0, "oak", 0.85), (6812.0, -6758.0, "linden", 0.86),
        (6746.0, -6834.0, "linden", 0.84), (6738.0, -6820.0, "oak", 0.82),
        (6744.0, -6764.0, "birch", 0.84), (6792.0, -6802.0, "linden", 0.85),
        # Ottoneum garden area (NW / SE flanks)
        (6750.0, -6784.0, "oak", 0.86), (6752.0, -6770.0, "linden", 0.84),
        (6802.0, -6772.0, "linden", 0.86), (6808.0, -6804.0, "oak", 0.84),
        # Fridericianum terrace edges
        (6712.0, -6868.0, "linden", 0.90), (6704.0, -6852.0, "linden", 0.86),
        (6714.0, -6796.0, "linden", 0.88), (6698.0, -6788.0, "oak", 0.84),
        # Karlsaue rim & steps flanking trees
        (6746.0, -6886.0, "oak", 0.90), (6752.0, -6874.0, "linden", 0.86),
        (6812.0, -6880.0, "linden", 0.88), (6822.0, -6868.0, "oak", 0.86),
        (6836.0, -6856.0, "birch", 0.84), (6844.0, -6844.0, "linden", 0.88),
        # East / Documenta-Halle & Du-Ry-Strasse flank
        (6848.0, -6684.0, "linden", 0.86), (6858.0, -6696.0, "oak", 0.84),
        (6810.0, -6676.0, "linden", 0.82),
        # North / Frankfurter Strasse & Obere Koenigstrasse street trees
        (6660.0, -6776.0, "linden", 0.88), (6674.0, -6786.0, "linden", 0.86),
        (6656.0, -6758.0, "birch", 0.84), (6670.0, -6768.0, "linden", 0.85),
        (6688.0, -6744.0, "oak", 0.84), (6702.0, -6740.0, "linden", 0.86),
        (6734.0, -6738.0, "linden", 0.85), (6748.0, -6746.0, "birch", 0.82),
        # Along Obere Koenigstrasse north-west edge
        (6552.0, -6706.0, "linden", 0.86), (6544.0, -6672.0, "linden", 0.84),
        (6564.0, -6654.0, "oak", 0.85), (6576.0, -6642.0, "linden", 0.84),
    ]
    placed_trees = []
    for tx, tz, sp, sc in tree_candidates:
        tx, tz = safe_spot(scene, tx, tz, pad=1.2, max_r=7.0)
        if not (SECTOR_BBOX[0] + 2 <= tx <= SECTOR_BBOX[1] - 2 and SECTOR_BBOX[2] + 2 <= tz <= SECTOR_BBOX[3] - 2):
            continue
        if in_keepout(tx, tz, pad=1.5):
            continue
        if any(math.hypot(tx - px, tz - pz) < 8.8 for px, pz in placed_trees):
            continue
        placed_trees.append((tx, tz))
        scene.register_tree(f"ks006_tree_{len(placed_trees):02d}", tx, tz, species=sp, scale=sc, yaw_deg=(len(placed_trees) * 47.0) % 360.0, y_offset=-0.05)

    out_glb = os.path.join(LANDMARKS_DIR, "ks006_friedrichsplatz_promenade.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks006_friedrichsplatz_promenade_manifest.json")
    ok, rep = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB1 promenade] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} trees={len(scene.tree_instances)} errors={rep['errors'][:5]}")
    return {"scene": scene, "rep": rep, "glb": out_glb, "id": "ks006_friedrichsplatz_promenade", "name": "KS-006 Friedrichsplatz Promenade & Karlsaue Steps"}


# ==============================================================================
# Bespoke Hero: Museum Fridericianum + Zwehrenturm -> GLB 2
# ==============================================================================

def offset_ring_poly(poly, d):
    """Miter-offset a CCW polygon ring outward (d>0) or inward (d<0)."""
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


def _add_hip_roof_rect(F, scene, u0, u1, n0, n1, y_eave, y_ridge, mat="roof_slate_de", hip_inset=None, uv_scale=3.2, cap_mat="RoofDarkMembraneDE", cap_w=0.55):
    """Convex rectangular hipped roof in facade frame F (u along facade, n outward).
    If (u1-u0) >= (n1-n0): ridge along u; else ridge along n."""
    du, dn = u1 - u0, n1 - n0
    if du >= dn:
        ins = hip_inset if hip_inset is not None else dn * 0.5
        ins = min(ins, du * 0.45)
        um0, um1 = u0 + ins, u1 - ins
        nm = 0.5 * (n0 + n1)
        A = (um0, nm); B = (um1, nm)
        # slope +n side (edge n1)
        add_quad_world(scene, F.pt(u0, n1, y_eave), F.pt(u1, n1, y_eave), F.pt(B[0], B[1], y_ridge), F.pt(A[0], A[1], y_ridge),
                       mat, uv_scale=uv_scale, expected_n=(F.nx, 0.9, F.nz))
        # slope -n side (edge n0)
        add_quad_world(scene, F.pt(u0, n0, y_eave), F.pt(u1, n0, y_eave), F.pt(B[0], B[1], y_ridge), F.pt(A[0], A[1], y_ridge),
                       mat, uv_scale=uv_scale, expected_n=(-F.nx, 0.9, -F.nz))
        # hip ends
        add_tri_world(scene, F.pt(u0, n0, y_eave), F.pt(u0, n1, y_eave), F.pt(A[0], A[1], y_ridge), mat,
                      (-F.ux * 0.8, 0.7, -F.uz * 0.8), uv_scale)
        add_tri_world(scene, F.pt(u1, n0, y_eave), F.pt(u1, n1, y_eave), F.pt(B[0], B[1], y_ridge), mat,
                      (F.ux * 0.8, 0.7, F.uz * 0.8), uv_scale)
        # ridge cap
        rc = cap_w * 0.5
        add_quad_world(scene, F.pt(A[0], nm - rc, y_ridge + 0.02), F.pt(B[0], nm - rc, y_ridge + 0.02),
                       F.pt(B[0], nm + rc, y_ridge + 0.02), F.pt(A[0], nm + rc, y_ridge + 0.02),
                       cap_mat, uv_scale=2.5, expected_n=(0, 1, 0))
        return (um0, um1, nm)
    else:
        ins = hip_inset if hip_inset is not None else du * 0.5
        ins = min(ins, dn * 0.45)
        nm0, nm1 = n0 + ins, n1 - ins
        um = 0.5 * (u0 + u1)
        A = (um, nm0); B = (um, nm1)
        add_quad_world(scene, F.pt(u0, n0, y_eave), F.pt(u0, n1, y_eave), F.pt(B[0], B[1], y_ridge), F.pt(A[0], A[1], y_ridge),
                       mat, uv_scale=uv_scale, expected_n=(-F.ux, 0.9, -F.uz))
        add_quad_world(scene, F.pt(u1, n0, y_eave), F.pt(u1, n1, y_eave), F.pt(B[0], B[1], y_ridge), F.pt(A[0], A[1], y_ridge),
                       mat, uv_scale=uv_scale, expected_n=(F.ux, 0.9, F.uz))
        add_tri_world(scene, F.pt(u0, n0, y_eave), F.pt(u1, n0, y_eave), F.pt(A[0], A[1], y_ridge), mat,
                      (-F.nx * 0.8, 0.7, -F.nz * 0.8), uv_scale)
        add_tri_world(scene, F.pt(u0, n1, y_eave), F.pt(u1, n1, y_eave), F.pt(B[0], B[1], y_ridge), mat,
                      (F.nx * 0.8, 0.7, F.nz * 0.8), uv_scale)
        rc = cap_w * 0.5
        add_quad_world(scene, F.pt(um - rc, nm0, y_ridge + 0.02), F.pt(um + rc, nm0, y_ridge + 0.02),
                       F.pt(um + rc, nm1, y_ridge + 0.02), F.pt(um - rc, nm1, y_ridge + 0.02),
                       cap_mat, uv_scale=2.5, expected_n=(0, 1, 0))
        return (um, nm0, nm1)


def build_fridericianum_zwehrenturm(gt):
    scene = MapScene("ks006_fridericianum_zwehrenturm", tiles=TILES, anchor_xz=(6685.0, -6825.0), radius=260.0)
    register_custom_materials(scene)

    # Locate OSM Fridericianum polygon
    fr_b = next(b for b in gt["buildings"] if b["name"] == "Fridericianum" and b.get("area_m2", 0) > 1000)
    fr_poly = ensure_ccw(fr_b["polygon_world"])
    if len(fr_poly) > 3 and math.hypot(fr_poly[0][0] - fr_poly[-1][0], fr_poly[0][1] - fr_poly[-1][1]) < 0.3:
        fr_poly = fr_poly[:-1]
    fr_poly = ensure_ccw(fr_poly)
    n_fr = len(fr_poly)

    # Fridericianum facade frame: O = v17, U along main SW facade (v17->v11), N outward SW
    O17 = fr_poly[17]
    F = Frame(O17[0], O17[1], 0.702, 0.712, nx=-0.712, nz=0.702)
    cx_fr = sum(p[0] for p in fr_poly) / n_fr
    cz_fr = sum(p[1] for p in fr_poly) / n_fr

    # Vertical datum (m ASL): terrace ~160.6, plinth top 161.9, eave 173.8, cornice 175.0, attic rail 176.7, roof ridge ~180.05
    y_skirt = 154.6
    y_plinth = 161.9
    y_eave = 173.8
    y_cornice = 174.85
    y_attic = 175.95
    y_roof_base = y_attic - 0.05
    y_ridge = 180.08
    WALL_STUCCO = "frid_stucco_de"
    TRIM = "TravertineLightDE"
    FRAME_WHITE = "WhiteFrameDE"

    # 1. Main neoclassical shell following exact OSM footprint: warm sandstone plinth + cream-ochre stucco above
    extrude_poly_walls(scene, fr_poly, y_skirt, y_plinth, "SandstoneWarmDE", uv_scale=3.4)
    extrude_poly_walls(scene, fr_poly, y_plinth, y_eave, WALL_STUCCO, uv_scale=3.2)

    def offset_ring(poly, d):
        out = []
        nn = len(poly)
        for i in range(nn):
            p_prev = poly[(i - 1) % nn]
            p_cur = poly[i]
            p_next = poly[(i + 1) % nn]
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

    # 2. Stepped stone entablature / cornice + continuous stone attic balustrade ring around the whole footprint
    poly_cornice = offset_ring(fr_poly, 0.42)
    extrude_poly_walls(scene, poly_cornice, y_eave, y_cornice, TRIM, uv_scale=3.0)
    extrude_poly_walls(scene, fr_poly, y_cornice, y_attic, WALL_STUCCO, uv_scale=3.0)
    # Architrave + frieze string bands below cornice
    extrude_poly_walls(scene, offset_ring(fr_poly, 0.14), y_eave - 0.50, y_eave, TRIM, uv_scale=3.0)
    extrude_poly_walls(scene, offset_ring(fr_poly, 0.11), y_plinth - 0.26, y_plinth + 0.24, "StoneCorniceLightDE", uv_scale=2.6)
    extrude_poly_walls(scene, offset_ring(fr_poly, 0.30), y_eave - 0.14, y_eave + 0.02, TRIM, uv_scale=3.0)
    # Continuous attic balustrade: projecting top rail around footprint at y_attic (using offset ring)
    rail_lo = offset_ring(fr_poly, 0.36)
    extrude_poly_walls(scene, rail_lo, y_attic - 0.16, y_attic, "StoneCorniceLightDE", uv_scale=2.6)
    cap_poly_roof(scene, fr_poly, y_attic - 0.18, "RoofDarkMembraneDE", uv_scale=4.0)
    cap_poly_roof(scene, rail_lo, y_attic, "StoneCorniceLightDE", uv_scale=3.0)

    # 3. Roofscape: hipped slate roofs over wings, front bar & rotunda drum (ridge ~180.05m ASL matching LoD2 180.07)
    # Long front bar (full 83m facade + 19.4m depth)
    ridge_front = _add_hip_roof_rect(F, scene, -0.35, 83.0, -19.4, 0.35, y_roof_base, y_ridge, mat="roof_slate_dark_de", hip_inset=7.2)
    # West wing rear block
    _add_hip_roof_rect(F, scene, -0.35, 16.3, -43.9, -19.4, y_roof_base - 0.02, y_ridge - 0.55, mat="roof_slate_dark_de", hip_inset=5.0)
    # East wing rear block
    _add_hip_roof_rect(F, scene, 66.7, 83.2, -43.9, -19.4, y_roof_base - 0.02, y_ridge - 0.55, mat="roof_slate_dark_de", hip_inset=5.0)
    # Roof dormers on the front slope (facing SW) & wing slopes
    def dormer_front(u_pos, y_base=None, w=1.52, h=2.02):
        if y_base is None:
            y_base = y_roof_base + 0.72
        # dormer front wall seated on the front roof slope (eave n=0.35 -> ridge n=-9.2)
        nd = 0.35 - (y_base - y_roof_base) / (y_ridge - y_roof_base) * (0.35 + 9.2)
        o0 = nd + 0.62
        F.box(scene, u_pos - w, u_pos + w, y_base, y_base + h, o0 - 1.15, o0, TRIM, 2.0, True)
        # stone cheek pilasters + projecting lintel frame around the dormer window
        for sgn_d in (-1.0, 1.0):
            F.box(scene, u_pos + sgn_d * w - 0.13, u_pos + sgn_d * w + 0.13, y_base, y_base + h + 0.10, o0 - 0.08, o0 + 0.13, "StoneCorniceLightDE", 1.9, True)
        F.box(scene, u_pos - w - 0.16, u_pos + w + 0.16, y_base + h, y_base + h + 0.19, o0 - 0.10, o0 + 0.17, "StoneCorniceLightDE", 1.9, True)
        # two-pane dormer casement glazing with visible muntin + sill
        F.quad(scene, u_pos - w * 0.68, u_pos + w * 0.68, y_base + 0.14, y_base + h - 0.10, o0 + 0.012, "THA7WindowAtlasDE", 2.0, uv_rect=(0.08, 0.52, 0.40, 0.96))
        F.box(scene, u_pos - 0.045, u_pos + 0.045, y_base + 0.14, y_base + h - 0.10, o0 + 0.015, o0 + 0.075, FRAME_WHITE, 1.5, True)
        F.box(scene, u_pos - w * 0.68 - 0.06, u_pos + w * 0.68 + 0.06, y_base + 0.14, y_base + 0.22, o0 + 0.015, o0 + 0.085, FRAME_WHITE, 1.5, True)
        F.box(scene, u_pos - w * 0.80, u_pos + w * 0.80, y_base + 0.02, y_base + 0.14, o0 - 0.04, o0 + 0.16, "StoneCorniceLightDE", 1.9, True)
        # pedimented slate dormer roof with tiny stone finial
        F.prism(scene, u_pos - w * 1.28, u_pos + w * 1.28, o0 - 0.62, o0 + 0.24, y_base + h + 0.19, y_base + h + 0.86, "roof_slate_dark_de", 2.2)
        F.box(scene, u_pos - 0.075, u_pos + 0.075, y_base + h + 0.84, y_base + h + 1.24, o0 - 0.05, o0 + 0.05, "StoneCorniceLightDE", 1.5, True)
    for du_pos in (5.2, 11.4, 21.0, 27.4, 56.2, 62.6, 72.6, 78.6):
        dormer_front(du_pos)
    # Sandstone chimney stacks with stone caps along ridges
    for cu, cn in ((7.9, -19.4), (7.9, -30.0), (31.0, -9.0), (41.65, -9.0), (52.0, -9.0), (74.8, -19.4), (74.8, -31.0), (19.0, -9.0), (64.0, -9.0)):
        px_, _, pz_ = F.pt(cu, cn, 0.0)
        y0 = y_ridge - 0.5 if abs(cn + 9.5) < 2 else y_ridge - 0.85
        add_oriented_box(scene, px_, pz_, F.yaw, -0.48, 0.48, y0, y0 + 2.1, -0.48, 0.48, "SandstoneWarmDE", 2.2, skip_bottom=True)
        add_oriented_box(scene, px_, pz_, F.yaw, -0.62, 0.62, y0 + 2.1, y0 + 2.42, -0.62, 0.62, TRIM, 2.2, skip_bottom=True)

    # 4. Front facade ornament: giant-order pilasters, arched main-floor windows, attic windows (e16, e14, e12)
    y_arch_sill = 161.75
    y_arch_bot = 163.2
    y_arch_spring = 167.55
    y_upper_bot = 170.95
    y_upper_top = 173.05
    bay_w_win = 2.55
    bay_w_win_port = 2.15

    def front_pilasters(fr_frame, u_start, u_end, nb, y_top=y_eave - 0.5, skip_idx=()):
        for k in range(nb + 1):
            if k in skip_idx:
                continue
            u = u_start + (u_end - u_start) * k / float(nb)
            u0p = max(u_start - 0.15, u - 0.46)
            u1p = min(u_end + 0.15, u + 0.46)
            # shaft + base + capital
            fr_frame.box(scene, u0p + 0.05, u1p - 0.05, y_plinth + 0.30, y_top - 0.55, -0.05, 0.26, TRIM, 2.4, True)
            fr_frame.box(scene, u0p, u1p, y_plinth, y_plinth + 0.30, -0.08, 0.34, "StoneCorniceLightDE", 2.4, True)
            fr_frame.box(scene, u0p - 0.05, u1p + 0.05, y_top - 0.55, y_top, -0.08, 0.36, "StoneCorniceLightDE", 2.4, True)

    # Edge 16 (west wing front, u 0..29.3): 5 bays
    uA, uB = 0.0, 29.3
    front_pilasters(F, uA, uB, 5)
    for kb in range(5):
        uc = uA + (kb + 0.5) * (uB - uA) / 5.0
        F.arch_window(scene, uc, bay_w_win, y_arch_bot, y_arch_sill, y_arch_spring, y_arch_spring + bay_w_win * 0.5,
                      wall_mat=WALL_STUCCO, frame_mat=FRAME_WHITE, trim_mat=TRIM, recess=0.30, mullions=2, transoms=1, segs=6)
        F.plain_window(scene, uc, bay_w_win * 0.88, y_upper_bot, y_upper_top, wall_mat=WALL_STUCCO, frame_mat=FRAME_WHITE, trim_mat=TRIM, recess=0.26, mullions=1, transoms=1)
    # Edge 12 (east wing front, u 54.0..78.1): 5 bays; skip tiny e11 angled wedge
    uA, uB = 54.0, 78.1
    front_pilasters(F, uA, uB, 5)
    for kb in range(5):
        uc = uA + (kb + 0.5) * (uB - uA) / 5.0
        F.arch_window(scene, uc, bay_w_win, y_arch_bot, y_arch_sill, y_arch_spring, y_arch_spring + bay_w_win * 0.5,
                      wall_mat=WALL_STUCCO, frame_mat=FRAME_WHITE, trim_mat=TRIM, recess=0.30, mullions=2, transoms=1, segs=6)
        F.plain_window(scene, uc, bay_w_win * 0.88, y_upper_bot, y_upper_top, wall_mat=WALL_STUCCO, frame_mat=FRAME_WHITE, trim_mat=TRIM, recess=0.26, mullions=1, transoms=1)
    # Edge 14 (portico block front at n=4.5, u 29.3..54.0): 5 bays behind colonnade
    Fp = Frame(F.pt(29.3, 4.5, 0.0)[0], F.pt(29.3, 4.5, 0.0)[2], F.ux, F.uz, nx=F.nx, nz=F.nz)
    uA, uB = 0.0, 24.7
    front_pilasters(Fp, uA, uB, 5)
    for kb in range(5):
        uc = uA + (kb + 0.5) * (uB - uA) / 5.0
        if kb == 2:
            # Central grand entrance portal: recessed dark bronze/glass doorway with stone surround
            Fp.box(scene, uc - 1.75, uc + 1.75, y_plinth, y_arch_bot + 6.4, -0.32, 0.10, "BronzeGlazingDE", 2.4, True)
            Fp.box(scene, uc - 2.15, uc + 2.15, y_arch_bot + 6.4, y_arch_bot + 6.85, -0.05, 0.34, TRIM, 2.4, True)
            for sgn in (-1.0, 1.0):
                Fp.box(scene, uc + sgn * 2.0 - 0.22, uc + sgn * 2.0 + 0.22, y_plinth, y_arch_bot + 6.4, -0.05, 0.30, "StoneCorniceLightDE", 2.4, True)
            for kd in (-1.15, -0.38, 0.38, 1.15):
                Fp.box(scene, uc + kd - 0.055, uc + kd + 0.055, y_plinth + 0.1, y_arch_bot + 6.3, -0.24, -0.10, "DarkBronzeDE", 1.8, True)
            for yd in (y_plinth + 2.9, y_plinth + 4.9):
                Fp.box(scene, uc - 1.70, uc + 1.70, yd - 0.06, yd + 0.06, -0.24, -0.10, "DarkBronzeDE", 1.8, True)
        else:
            Fp.arch_window(scene, uc, bay_w_win_port, y_arch_bot, y_arch_sill, y_arch_spring, y_arch_spring + bay_w_win_port * 0.5,
                           wall_mat=WALL_STUCCO, frame_mat=FRAME_WHITE, trim_mat=TRIM, recess=0.28, mullions=2, transoms=1, segs=6)
        Fp.plain_window(scene, uc, bay_w_win_port * 0.88, y_upper_bot, y_upper_top, wall_mat=WALL_STUCCO, frame_mat=FRAME_WHITE, trim_mat=TRIM, recess=0.24, mullions=1, transoms=1)

    # Portico side returns e15 (u=29.3, n 0..4.5, facing NW) and e13 (u=54.0, n 0..4.5, facing SE): fluted giant pilaster
    # Explicit side-return pilasters (projecting stone block along the 4.5m return)
    for side_u in (29.3, 54.0):
        for nn_ in (0.55, 2.25, 3.95):
            F.box(scene, side_u - 0.55, side_u + 0.55, y_plinth, y_eave - 0.5, nn_ - 0.26, nn_ + 0.26, TRIM, 2.4, True)

    # 5. Rotunda drum + wing/end facades: concentric pilasters & arched windows around the curved arc (edges 24..33)
    for i in range(24, 34):
        p0 = fr_poly[i]
        p1 = fr_poly[(i + 1) % n_fr]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 2.2:
            continue
        Fe = Frame(p0[0], p0[1], dx, dz)
        um = 0.5 * L
        Fe.arch_window(scene, um, min(2.05, L * 0.62), y_arch_bot, y_arch_sill, y_arch_spring, y_arch_spring + min(2.05, L * 0.62) * 0.5,
                       wall_mat=WALL_STUCCO, frame_mat=FRAME_WHITE, trim_mat=TRIM, recess=0.28, mullions=1, transoms=1, segs=4, radial=True, trim_back=False, sill_mat=TRIM, simple_frame=True)
        Fe.plain_window(scene, um, min(1.75, L * 0.55), y_upper_bot, y_upper_top, wall_mat=WALL_STUCCO, frame_mat=FRAME_WHITE, trim_mat=TRIM, recess=0.24, mullions=1, transoms=1, pediment=False, simple_frame=True)
        for t_p in (0.0, 1.0):
            Fe.box(scene, t_p * L - 0.32, t_p * L + 0.32, y_plinth, y_eave - 0.5, -0.05, 0.24, TRIM, 2.2, True)

    # Wing end walls e18 (NW, 40.6m) and e10 (SE, 43.8m) + rear walls: classical pilasters + arched/plain windows
    for ei in (18, 10, 19, 20, 3, 4, 2, 21):
        p0 = fr_poly[ei]
        p1 = fr_poly[(ei + 1) % n_fr]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 5.0:
            continue
        Fe = Frame(p0[0], p0[1], dx, dz)
        nb = max(2, min(6, int(round(L / 6.8))))
        front_end = ei in (18, 10)
        for kb in range(nb):
            uc = (kb + 0.5) * L / nb
            if front_end:
                Fe.arch_window(scene, uc, 2.3 if L > 20 else 1.9, y_arch_bot, y_arch_sill, y_arch_spring, y_arch_spring + (2.3 if L > 20 else 1.9) * 0.5,
                               wall_mat=WALL_STUCCO, frame_mat=FRAME_WHITE, trim_mat=TRIM, recess=0.28, mullions=1, transoms=1, segs=5, trim_back=False, sill_mat=TRIM)
            else:
                Fe.plain_window(scene, uc, 2.15, y_arch_bot, y_arch_spring + 0.6, wall_mat=WALL_STUCCO, frame_mat=FRAME_WHITE, trim_mat=TRIM, recess=0.26, mullions=1, transoms=2, pediment=False, simple_frame=True)
            Fe.plain_window(scene, uc, 2.0, y_upper_bot, y_upper_top, wall_mat=WALL_STUCCO, frame_mat=FRAME_WHITE, trim_mat=TRIM, recess=0.24, mullions=1, transoms=1, pediment=front_end, simple_frame=not front_end)
        for k in range(nb + 1):
            u = L * k / float(nb)
            Fe.box(scene, max(0.0, u - 0.42), min(L, u + 0.42), y_plinth, y_eave - 0.5, -0.05, 0.22, TRIM, 2.2, True)

    # 6. Iconic hexastyle Ionic portico centered on facade (u 31.50 .. 51.80, projecting to n = 7.75)
    # Ground at portico face ~160.5-160.8; portico stylobate/platform sits at y_plinth = 161.9
    col_o = 7.75
    col_ys = y_plinth  # 161.9
    col_ye = 172.75   # top of shaft
    col_us = [41.65 + s * d for d in (-10.15, -6.09, -2.03, 2.03, 6.09, 10.15) for s in (1.0,)]
    # Portico stylobate plinth + back platform spanning wall to columns
    F.box(scene, 30.35, 52.95, 159.6, y_plinth, 4.45, 8.75, "TravertineCreamDE", 2.6, False)
    F.box(scene, 30.15, 53.15, y_plinth - 0.36, y_plinth - 0.16, 4.42, 8.90, "StoneCorniceLightDE", 2.6, True)
    for uc in col_us:
        # stepped square Attic base (2 tiers) + torus ring
        F.box(scene, uc - 1.00, uc + 1.00, col_ys, col_ys + 0.30, col_o - 1.00, col_o + 1.00, "TravertineCreamDE", 2.4, True)
        F.cyl(scene, uc, col_o, col_ys + 0.30, col_ys + 0.58, 0.84, TRIM, segs=14, uv_scale=2.0)
        F.box(scene, uc - 0.80, uc + 0.80, col_ys + 0.58, col_ys + 0.72, col_o - 0.80, col_o + 0.80, "StoneCorniceLightDE", 2.4, True)
        # smooth monumental shaft (fluted look implied by PBR stone shading)
        F.cyl(scene, uc, col_o, col_ys + 0.72, col_ye - 1.05, 0.66, TRIM, segs=16, uv_scale=2.2)
        # Ionic capital: necking astragal ring, echinus cone, corner volute blocks on front face, projecting abacus
        F.cyl(scene, uc, col_o, col_ye - 1.05, col_ye - 0.86, 0.70, "StoneCorniceLightDE", segs=14, uv_scale=1.8)
        epx, _, epz = F.pt(uc, col_o, 0.0)[0], 0.0, F.pt(uc, col_o, 0.0)[2]
        add_cone_world(scene, epx, epz, col_ye - 0.86, col_ye - 0.50, 0.64, 0.92, TRIM, segs=14, uv_scale=1.8, cap_top=False)
        # two scrolled volute blocks flanking the echinus (front & back)
        for sv in (-0.74, 0.74):
            F.box(scene, uc + sv - 0.22, uc + sv + 0.22, col_ye - 1.02, col_ye - 0.48, col_o - 0.55, col_o + 0.86, "StoneCorniceLightDE", 1.8, True)
            F.box(scene, uc + sv - 0.16, uc + sv + 0.16, col_ye - 0.98, col_ye - 0.52, col_o - 0.86, col_o - 0.55, "StoneCorniceLightDE", 1.8, True)
            # Deep beveled Ionic volute scroll on the SW front face: recessed backing + conical scroll rim + inner bevel + patina eye
            yv_ = col_ye - 0.75
            F.disc(scene, uc + sv, yv_, col_o + 0.870, 0.300, "TravertineCreamDE", segs=10, r_in=0.0)
            F.bevel_disc(scene, uc + sv, yv_, col_o + 0.872, 0.298, 0.240, 0.085, TRIM, segs=10)
            F.disc(scene, uc + sv, yv_, col_o + 0.959, 0.242, "StoneCorniceLightDE", segs=10, r_in=0.150)
            F.bevel_disc(scene, uc + sv, yv_, col_o + 0.959, 0.152, 0.085, 0.055, "TravertineCreamDE", segs=10)
            # patina-bronze eye boss + raised stone hub for street-distance legibility
            F.disc(scene, uc + sv, yv_, col_o + 1.016, 0.086, "CopperPatinaDE", segs=8, r_in=0.0)
            F.disc(scene, uc + sv, yv_, col_o + 1.026, 0.040, "StoneCorniceLightDE", segs=8, r_in=0.0)
        F.box(scene, uc - 0.92, uc + 0.92, col_ye - 0.50, col_ye, col_o - 0.88, col_o + 0.88, TRIM, 2.4, True)
    # Portico ceiling (soffit) and coffered beam above columns
    F.box(scene, 30.95, 52.35, col_ye - 0.22, col_ye, 4.48, col_o + 0.95, "TravertineCreamDE", 3.0, False)
    # Entablature: architrave (3 fasciae) + frieze + projecting cornice
    y_ent0 = col_ye  # 172.75
    F.box(scene, 30.85, 52.45, y_ent0, y_ent0 + 0.52, 4.38, col_o + 1.02, TRIM, 3.0, True)          # architrave lower
    F.box(scene, 30.72, 52.58, y_ent0 + 0.52, y_ent0 + 0.86, 4.28, col_o + 1.14, "StoneCorniceLightDE", 3.0, True)  # architrave upper
    y_frieze0 = y_ent0 + 0.86   # 173.61
    y_frieze1 = y_ent0 + 2.12   # 174.87
    F.box(scene, 30.78, 52.52, y_frieze0, y_frieze1, 4.34, col_o + 1.08, TRIM, 3.0, True)           # frieze band
    # Inscription "MUSEVM FRIDERICIANVM" centred on frieze face (front plane o = col_o + 1.08 = 8.83)
    u_ins_c = 41.65
    o_face = col_o + 1.092
    y_ins_c = 0.5 * (y_frieze0 + y_frieze1)
    ins_w, ins_h = 17.6, 1.14
    add_quad_world(scene,
                   F.pt(u_ins_c - ins_w * 0.5, o_face, y_ins_c - ins_h * 0.5),
                   F.pt(u_ins_c + ins_w * 0.5, o_face, y_ins_c - ins_h * 0.5),
                   F.pt(u_ins_c + ins_w * 0.5, o_face, y_ins_c + ins_h * 0.5),
                   F.pt(u_ins_c - ins_w * 0.5, o_face, y_ins_c + ins_h * 0.5),
                   "SignFridericianumFriezeDE", expected_n=(F.nx, 0.0, F.nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Cornice bed molding + big projecting cornice with dentils
    y_cor0 = y_frieze1           # 174.87
    F.box(scene, 30.60, 52.70, y_cor0, y_cor0 + 0.22, 4.10, col_o + 1.28, "StoneCorniceLightDE", 3.0, True)
    F.box(scene, 30.30, 53.00, y_cor0 + 0.22, y_cor0 + 0.72, 3.75, col_o + 1.62, TRIM, 3.0, True)
    # Dentil row under projecting cornice
    for kd in range(16):
        ud = 31.2 + kd * 1.34
        F.box(scene, ud - 0.15, ud + 0.15, y_cor0 - 0.02, y_cor0 + 0.20, col_o + 1.16, col_o + 1.36, "StoneCorniceLightDE", 1.6, True)
    # 7. Sculpted triangular pediment (base y=175.59, apex y=179.55) with recessed tympanum & raking cornices
    y_ped0 = y_cor0 + 0.72    # 175.59
    y_ped_apex = 179.50
    ped_u0, ped_u1 = 28.85, 54.45
    F.prism(scene, ped_u0, ped_u1, 4.25, col_o + 1.45, y_ped0, y_ped_apex, TRIM, 3.0)
    # Recessed tympanum face (inset triangle in TravertineCreamDE) + relief emblem boss
    um_ped = 0.5 * (ped_u0 + ped_u1)
    def ped_slope_y(u_):
        half = 0.5 * (ped_u1 - ped_u0)
        return y_ped0 + (y_ped_apex - y_ped0) * max(0.0, 1.0 - abs(u_ - um_ped) / half)
    tin = 0.95
    pA = F.pt(ped_u0 + tin, col_o + 1.462, y_ped0 + 0.02)
    pB = F.pt(ped_u1 - tin, col_o + 1.462, y_ped0 + 0.02)
    pC = F.pt(um_ped, col_o + 1.462, y_ped_apex - tin * (y_ped_apex - y_ped0) / (0.5 * (ped_u1 - ped_u0)) - 0.12)
    add_tri_world(scene, pA, pB, pC, "TravertineCreamDE", (F.nx, 0.0, F.nz), 4.0)
    # Tympanum circular shield boss with beveled stone rim & patina-bronze relief ring
    bx, _, bz = F.pt(um_ped, col_o + 1.52, 0.0)
    add_cyl_world(scene, bx, bz, y_ped0 + 0.90, y_ped0 + 1.12, 0.55, TRIM, segs=12, uv_scale=1.5)
    F.disc(scene, um_ped, y_ped0 + 1.24, col_o + 1.470, 0.90, "TravertineCreamDE", segs=14, r_in=0.66)
    F.disc(scene, um_ped, y_ped0 + 1.24, col_o + 1.484, 0.70, "CopperPatinaDE", segs=14, r_in=0.54)
    F.bevel_disc(scene, um_ped, y_ped0 + 1.24, col_o + 1.484, 0.56, 0.42, 0.10, TRIM, segs=14)
    F.disc(scene, um_ped, y_ped0 + 1.24, col_o + 1.592, 0.42, "StoneCorniceLightDE", segs=14, r_in=0.0)
    # 8. Six classical standing statue silhouettes above the portico pediment slopes + apex ornament
    statue_us = (30.55, 33.85, 37.15, 46.15, 49.45, 52.75)
    for idx_s, su in enumerate(statue_us):
        ys_ = ped_slope_y(su) - 0.06
        # statue plinths rest directly on the raking pediment cornice line
        F.statue(scene, su, col_o + 1.22, ys_, height=2.95, facing_scale=1.0, mat=TRIM, plinth_h=0.44, variant=idx_s)
    # Apex finial urn
    F.urn(scene, um_ped, col_o + 1.10, ped_slope_y(um_ped) - 0.06, scale=1.15, mat=TRIM)
    # Corner acroteria urns on portico cornice ends
    for uu in (29.6, 53.7):
        F.urn(scene, uu, col_o + 1.15, y_ped0, scale=0.95, mat=TRIM)

    # 9. Entrance staircase descending from portico stylobate (161.74) to plaza (~160.35), all clear of GM_ASPHALT
    F.steps(scene, 10.35, 8.72, 6, tread=0.52, rise=0.235, y_top=y_plinth - 0.16, mat_top=TRIM, mat_riser="TravertineCreamDE", skirt_bot=154.6, cheek=True)
    # Flanking pedestal walls + urns at foot of steps
    for su_ch in (-10.95, 10.95):
        F.box(scene, su_ch - 0.42, su_ch + 0.42, 154.6, 162.25, 8.55, 9.55, "TravertineCreamDE", 2.4, False)
        F.box(scene, su_ch - 0.50, su_ch + 0.50, 162.25, 162.50, 8.47, 9.63, TRIM, 2.4, True)

    # 10. Rooftop balustrade detailing along front edges e16 / e14 / e12 + statues & urns
    y_bal_top = y_attic + 1.06
    F.balustrade(scene, 1.0, 28.4, y_attic - 0.04, y_bal_top, 0.30, spacing=2.0, mat=TRIM)
    F.balustrade(scene, 54.9, 77.6, y_attic - 0.04, y_bal_top, 0.30, spacing=2.0, mat=TRIM)
    # Corner & axial finial urns on the balustrade
    for uu in (1.2, 14.65, 28.2, 55.1, 68.6, 77.4):
        F.urn(scene, uu, 0.30, y_bal_top, scale=0.88, mat=TRIM)
    # Balustrade on wing ends e18 (NW) and e10 (SE)
    for ei in (18, 10):
        p0 = fr_poly[ei]; p1 = fr_poly[(ei + 1) % n_fr]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        Fe = Frame(p0[0], p0[1], dx, dz)
        Fe.balustrade(scene, 1.0, L - 1.0, y_attic - 0.04, y_attic + 1.06, 0.30, spacing=1.95, mat=TRIM)
        Fe.urn(scene, 1.1, 0.30, y_attic + 1.06, scale=0.85, mat=TRIM)
        Fe.urn(scene, L - 1.1, 0.30, y_attic + 1.06, scale=0.85, mat=TRIM)

    # Legacy lettering sign kept high on rotunda-facing front centre (subtle) -- omitted; frieze inscription is the primary sign.
    # Fridericianum collision + mask (whole footprint + projecting portico & steps)
    fr_xs = [p[0] for p in fr_poly]; fr_zs = [p[1] for p in fr_poly]
    scene.register_collision_box("fridericianum", "building", cx_fr, cz_fr,
                                 max(fr_xs) - min(fr_xs), max(fr_zs) - min(fr_zs), 0.0, 154.6, 26.0, footprint_xz=fr_poly)
    p_cx, _, p_cz = F.pt(41.65, 6.6, 0.0)
    scene.register_collision_box("fridericianum_portico", "structure", p_cx, p_cz, 24.4, 5.2, F.yaw, 154.6, 27.5)

    # 11. Bespoke Zwehrenturm (medieval stone tower, exact OSM footprint x 6720.0..6732.9, z -6834.9..-6826.2)
    zw_x0, zw_x1 = 6720.0, 6732.9
    zw_z0, zw_z1 = -6834.9, -6826.2
    zw_cx, zw_cz = 0.5 * (zw_x0 + zw_x1), 0.5 * (zw_z0 + zw_z1)
    y_zw_base = 153.8
    y_zw_stone = 162.2
    y_zw_shaft_top = 183.0
    y_zw_cornice = 184.35
    # Shaft: rough warm sandstone masonry base (3 visible tiers via banding) + pale shell limestone upper shaft
    add_box_world(scene, zw_x0, zw_x1, y_zw_base, y_zw_stone, zw_z0, zw_z1, "SandstoneWarmDE", 3.6)
    add_box_world(scene, zw_x0 + 0.03, zw_x1 - 0.03, y_zw_stone, y_zw_shaft_top, zw_z0 + 0.03, zw_z1 - 0.03, WALL_STUCCO, 3.2)
    # Stone string courses / medieval bands
    for y_sc in (162.3, 168.8, 175.2, 180.6):
        add_box_world(scene, zw_x0 - 0.20, zw_x1 + 0.20, y_sc - 0.20, y_sc + 0.20, zw_z0 - 0.20, zw_z1 + 0.20, "StoneCorniceLightDE", 2.4)
    # Stone corner quoins (alternating blocks on all 4 corners)
    for sx in (zw_x0, zw_x1):
        for sz in (zw_z0, zw_z1):
            for kq in range(10):
                yq = y_zw_stone + 0.9 + kq * 2.05
                if yq > y_zw_shaft_top - 0.6:
                    break
                ext = 0.55 if kq % 2 == 0 else 0.38
                add_box_world(scene, sx - ext, sx + ext, yq, yq + 0.72, sz - ext, sz + ext, "SandstoneWarmDE", 2.4, skip_bottom=True)
    # Projecting corbel table + cornice below belfry
    for kc in range(11):
        t = (kc + 0.5) / 11.0
        for (ax0, az0, ax1, az1) in (
            (zw_x0, zw_z1, zw_x1, zw_z1), (zw_x1, zw_z0, zw_x0, zw_z0),
            (zw_x1, zw_z1, zw_x1, zw_z0), (zw_x0, zw_z0, zw_x0, zw_z1),
        ):
            px = ax0 + (ax1 - ax0) * t
            pz = az0 + (az1 - az0) * t
            add_box_world(scene, px - 0.24, px + 0.24, y_zw_shaft_top - 0.55, y_zw_shaft_top, pz - 0.24, pz + 0.24, "StoneCorniceLightDE", 2.0, skip_bottom=True)
    add_box_world(scene, zw_x0 - 0.55, zw_x1 + 0.55, y_zw_shaft_top - 0.02, y_zw_cornice, zw_z0 - 0.55, zw_z1 + 0.55, "StoneCorniceLightDE", 2.6)
    add_box_world(scene, zw_x0 - 0.72, zw_x1 + 0.72, y_zw_cornice - 0.18, y_zw_cornice + 0.28, zw_z0 - 0.72, zw_z1 + 0.72, TRIM, 2.6)
    # Attic balustrade band around base of belfry (blank parapet with pilaster strips)
    for yb_ in (y_zw_cornice + 0.28, y_zw_cornice + 1.30):
        add_box_world(scene, zw_x0 - 0.30, zw_x1 + 0.30, yb_ - 0.08, yb_ + 0.08, zw_z0 - 0.30, zw_z1 + 0.30, TRIM, 2.4, skip_bottom=True)

    # Arched twin windows at 2 lower levels + clock discs near top on all 4 faces
    # Use outward-normal-correct frames built from the CCW rectangle corners
    zw_rect = [(zw_x0, zw_z0), (zw_x1, zw_z0), (zw_x1, zw_z1), (zw_x0, zw_z1)]
    # CCW check: area? (zw_x0,zw_z0)->(zw_x1,zw_z0)->... with z0<z1: shoelace positive? compute directly
    if poly_signed_area(zw_rect) < 0:
        zw_rect = list(reversed(zw_rect))
    for i in range(4):
        p0 = zw_rect[i]; p1 = zw_rect[(i + 1) % 4]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        Le = math.hypot(dx, dz)
        Fz = Frame(p0[0], p0[1], dx, dz)
        for lvl_y in (164.2, 171.0):
            for uc_ in (Le * 0.30, Le * 0.70):
                Fz.arch_window(scene, uc_, 1.25, lvl_y, lvl_y - 0.1, lvl_y + 2.05, lvl_y + 2.67,
                               wall_mat=WALL_STUCCO, frame_mat=FRAME_WHITE, trim_mat="SandstoneWarmDE", recess=0.30,
                               mullions=1, transoms=1, segs=6, radial=True, radial_hub=0.22)
        # Clock face at y 181.3: stone rim ring + dark bronze dial + pale gold chapter ring + hands
        mcx, _, mcz = Fz.pt(Le * 0.5, 0.22, 0.0)
        y_clk = 181.35
        r_clk = 1.42
        for seg in range(16):
            aa0 = 2 * math.pi * seg / 16.0
            aa1 = 2 * math.pi * (seg + 1) / 16.0
            pa0 = Fz.pt(Le * 0.5 + r_clk * math.cos(aa0), 0.24, y_clk + r_clk * math.sin(aa0))
            pa1 = Fz.pt(Le * 0.5 + r_clk * math.cos(aa1), 0.24, y_clk + r_clk * math.sin(aa1))
            pm = Fz.pt(Le * 0.5, 0.30, y_clk)
            add_tri_world(scene, pa0, pa1, pm, "StoneCorniceLightDE", (Fz.nx, 0, Fz.nz), 1.5)
            r_clk2 = 1.12
            pb0 = Fz.pt(Le * 0.5 + r_clk2 * math.cos(aa0), 0.315, y_clk + r_clk2 * math.sin(aa0))
            pb1 = Fz.pt(Le * 0.5 + r_clk2 * math.cos(aa1), 0.315, y_clk + r_clk2 * math.sin(aa1))
            add_tri_world(scene, pb0, pb1, pm, "DarkBronzeDE", (Fz.nx, 0, Fz.nz), 1.5)
        # clock hands (pale gold bars)
        Fz.box(scene, Le * 0.5 - 0.06, Le * 0.5 + 0.06, y_clk - 0.05, y_clk + 0.78, 0.30, 0.36, "TactileYellowDE", 1.2, True)
        Fz.box(scene, Le * 0.5 - 0.05, Le * 0.5 + 0.56, y_clk - 0.05, y_clk + 0.05, 0.30, 0.36, "TactileYellowDE", 1.2, True)

    # Octagonal belfry lantern (y 184.6 -> 187.5) with arched louvre openings on 8 faces
    y_bel0 = y_zw_cornice + 0.28
    y_bel1 = y_bel0 + 3.05
    add_cone_world(scene, zw_cx, zw_cz, y_bel0, y_bel1, 4.35, 4.20, WALL_STUCCO, segs=8, uv_scale=2.6, cap_top=False)
    for ang_i in range(8):
        ang = 2 * math.pi * ang_i / 8.0
        outx, outz = math.cos(ang), math.sin(ang)
        tx, tz = -outz, outx
        r8 = 4.30
        bx_p = zw_cx + outx * r8
        bz_p = zw_cz + outz * r8
        # stone arch surround + dark recessed louvre panel + slats
        add_quad_world(scene, (bx_p - tx * 0.72, y_bel0 + 0.55, bz_p - tz * 0.72), (bx_p + tx * 0.72, y_bel0 + 0.55, bz_p + tz * 0.72),
                       (bx_p + tx * 0.72, y_bel0 + 2.35, bz_p + tz * 0.72), (bx_p - tx * 0.72, y_bel0 + 2.35, bz_p - tz * 0.72),
                       "DarkBronzeDE", uv_scale=1.6, expected_n=(outx, 0, outz))
        for ks in range(4):
            ys_ = y_bel0 + 0.78 + ks * 0.40
            add_quad_world(scene, (bx_p - tx * 0.66 + outx * 0.05, ys_, bz_p - tz * 0.66 + outz * 0.05),
                           (bx_p + tx * 0.66 + outx * 0.05, ys_, bz_p + tz * 0.66 + outz * 0.05),
                           (bx_p + tx * 0.66 + outx * 0.05, ys_ + 0.12, bz_p + tz * 0.66 + outz * 0.05),
                           (bx_p - tx * 0.66 + outx * 0.05, ys_ + 0.12, bz_p - tz * 0.66 + outz * 0.05),
                           "StoneCorniceLightDE", uv_scale=1.5, expected_n=(outx, 0, outz))
    add_cone_world(scene, zw_cx, zw_cz, y_bel1, y_bel1 + 0.42, 4.95, 4.55, "StoneCorniceLightDE", segs=8, uv_scale=2.4)
    # 4 stone corner pinnacles with patina caps
    for cpx, cpz in ((zw_x0 - 0.22, zw_z0 - 0.22), (zw_x1 + 0.22, zw_z0 - 0.22),
                     (zw_x0 - 0.22, zw_z1 + 0.22), (zw_x1 + 0.22, zw_z1 + 0.22)):
        add_cyl_world(scene, cpx, cpz, y_bel0, y_bel0 + 2.55, 0.42, "StoneCorniceLightDE", segs=8)
        add_cone_world(scene, cpx, cpz, y_bel0 + 2.55, y_bel0 + 4.35, 0.46, 0.04, "CopperPatinaDE", segs=8, uv_scale=2.0)
    # Patina copper dome (peak ~189.9) + lantern + finial
    y_dome0 = y_bel1 + 0.42
    add_dome_world(scene, zw_cx, zw_cz, y_dome0, 189.55, 4.55, "CopperPatinaDE", segs=16, rings=6)
    # Dome ribs (8 stone/copper ribs)
    for kr in range(8):
        ang = 2 * math.pi * kr / 8.0
        rx, rz = math.cos(ang), math.sin(ang)
        for ri in range(4):
            t0 = ri / 4.0; t1 = (ri + 1) / 4.0
            r0 = 4.56 * math.cos(t0 * math.pi * 0.48); r1 = 4.56 * math.cos(t1 * math.pi * 0.48)
            y0 = y_dome0 + (189.55 - y_dome0) * math.sin(t0 * math.pi * 0.5)
            y1 = y_dome0 + (189.55 - y_dome0) * math.sin(t1 * math.pi * 0.5)
            tx, tz = -rz, rx
            w = 0.11
            add_quad_world(scene,
                           (zw_cx + rx * r0 - tx * w, y0, zw_cz + rz * r0 - tz * w),
                           (zw_cx + rx * r0 + tx * w, y0, zw_cz + rz * r0 + tz * w),
                           (zw_cx + rx * r1 + tx * w, y1, zw_cz + rz * r1 + tz * w),
                           (zw_cx + rx * r1 - tx * w, y1, zw_cz + rz * r1 - tz * w),
                           "CopperPatinaDE", uv_scale=1.6, expected_n=(rx, 0.5, rz))
    add_cyl_world(scene, zw_cx, zw_cz, 189.55, 190.45, 0.78, "CopperPatinaDE", segs=8)
    add_cone_world(scene, zw_cx, zw_cz, 190.45, 191.75, 0.72, 0.06, "CopperPatinaDE", segs=8)
    add_cyl_world(scene, zw_cx, zw_cz, 191.75, 192.45, 0.055, "DarkBronzeDE", segs=6)

    zw_poly = [(zw_x0, zw_z0), (zw_x1, zw_z0), (zw_x1, zw_z1), (zw_x0, zw_z1)]
    scene.register_collision_box("zwehrenturm", "building", zw_cx, zw_cz, 13.1, 8.9, 0.0, 153.8, 39.0, footprint_xz=zw_poly)

    # 12. Matched south-west LoD2 buildings (group glb2_frid)
    sw_blds = [b for b in get_unique_non_hero(gt) if _grp_of(b) == "glb2_frid"]
    for bi, b in enumerate(sw_blds):
        bh = add_safe_lod2(scene, b, gt["bbox"], idx=bi + 10)
        if bh is None:
            continue
    sanitize_collisions(scene)

    out_glb = os.path.join(LANDMARKS_DIR, "ks006_fridericianum_zwehrenturm.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks006_fridericianum_zwehrenturm_manifest.json")
    ok, rep = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB2 fridericianum] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} errors={rep['errors'][:5]}")
    return {"scene": scene, "rep": rep, "glb": out_glb, "id": "ks006_fridericianum_zwehrenturm", "name": "KS-006 Museum Fridericianum & Zwehrenturm"}


# ==============================================================================
# Bespoke Hero: Staatstheater Kassel + Documenta-Halle -> GLB 3
# ==============================================================================

def build_staatstheater_documentahalle(gt):
    scene = MapScene("ks006_staatstheater_documentahalle", tiles=TILES, anchor_xz=(6810.0, -6705.0), radius=260.0)
    register_custom_materials(scene)
    mb = scene.mat_bank
    mb.register_solid_mat("FoyerWarmGlassDE", (0.56, 0.40, 0.22), roughness=0.38, metallic=0.18, spec=0.34)
    mb.register_solid_mat("TheaterDarkTrimDE", (0.24, 0.23, 0.21), roughness=0.62, metallic=0.12, spec=0.26)

    # ------------------------------------------------------------------
    # 1. Bespoke Staatstheater Kassel (travertine/limestone-clad mid-century complex)
    # ------------------------------------------------------------------
    st_b = next(b for b in gt["buildings"] if b["name"] == "(1:Staatstheater)")
    st_poly = ensure_ccw(st_b["polygon_world"])
    if len(st_poly) > 3 and math.hypot(st_poly[0][0] - st_poly[-1][0], st_poly[0][1] - st_poly[-1][1]) < 0.3:
        st_poly = st_poly[:-1]
    st_poly = ensure_ccw(st_poly)
    n_st = len(st_poly)
    st_cx = sum(p[0] for p in st_poly) / n_st
    st_cz = sum(p[1] for p in st_poly) / n_st

    WALL_ST = "theater_limestone_de"
    TRIM_ST = "TravertineLightDE"
    y_st_skirt = 148.2
    y_st_podium = 155.2
    y_st_eave = 173.4
    y_st_band = 174.15

    extrude_poly_walls(scene, st_poly, y_st_skirt, y_st_eave, WALL_ST, uv_scale=3.6)
    # Subtle projecting horizontal limestone string courses around all facades
    for y_sc, th in ((158.7, 0.28), (163.4, 0.30), (168.3, 0.30), (171.6, 0.42)):
        n_edge = n_st
        # build as thin outward-offset bands per edge to keep it light
        for i in range(n_edge):
            p0 = st_poly[i]; p1 = st_poly[(i + 1) % n_edge]
            dx, dz = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dz)
            if L < 0.8:
                continue
            nx, nz = dz / L, -dx / L
            Fe = Frame(p0[0], p0[1], dx, dz)
            Fe.box(scene, 0.0, L, y_sc - th * 0.5, y_sc + th * 0.5, -0.05, 0.18, TRIM_ST if y_sc > 170 else "TravertineCreamDE", 2.6, True)
    # Roof parapet & flat roof deck
    for i in range(n_st):
        p0 = st_poly[i]; p1 = st_poly[(i + 1) % n_st]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 0.8:
            continue
        Fe = Frame(p0[0], p0[1], dx, dz)
        Fe.box(scene, 0.0, L, y_st_eave, y_st_band, 0.0, 0.32, TRIM_ST, 3.0, True)
        Fe.box(scene, 0.0, L, y_st_eave, y_st_band + 0.10, 0.0, 0.08, "TheaterDarkTrimDE", 3.0, False) if False else None
    cap_poly_roof(scene, st_poly, y_st_eave + 0.02, "RoofDarkMembraneDE", uv_scale=4.0)

    # Main SW entrance front = protruding portico block: polygon chain (6788.9,-6744.0) -> (6842.0,-6753.6)
    Fm = Frame(6788.9, -6744.0, 6842.0 - 6788.9, -6753.6 + 6744.0, nx=-0.178, nz=-0.983)
    Lm = math.hypot(6842.0 - 6788.9, -6753.6 + 6744.0)  # ~54.0

    # Massive podium terrace in front of the entrance block (top at y_st_podium = 155.2), buried to skirt
    Fm.box(scene, -0.4, Lm + 0.4, y_st_skirt, y_st_podium, -0.25, 3.55, WALL_ST, 3.2, False)
    Fm.box(scene, -0.55, Lm + 0.55, y_st_podium - 0.26, y_st_podium, 3.45, 3.72, TRIM_ST, 2.6, True)
    # Podium retaining buttresses (limestone piers) along the terrace edge
    for ub in (2.0, 12.4, 13.6, 40.4, 41.6, 52.0):
        Fm.box(scene, ub - 0.5, ub + 0.5, y_st_skirt, y_st_podium + 0.15, 2.95, 3.86, TRIM_ST, 2.4, False)

    # Recessed glazed foyer wall spanning behind the colonnade (u 1.2 .. Lm-1.2)
    g0 = 156.3
    g1 = 170.3
    # Warm interior glazed lower foyer + dark reflective upper foyer
    split_y = 163.4
    Fm.quad(scene, 1.2, Lm - 1.2, g0, split_y, 0.16, "FoyerWarmGlassDE", 2.6)
    Fm.quad(scene, 1.2, Lm - 1.2, split_y, g1, 0.16, "THA7WindowAtlasDE", 3.0, uv_rect=(0.05, 0.50, 0.45, 0.98))
    # Storey spandrel bands inside glazing (bronze) + transom at foyer floor lines
    for hy in (g0 + 0.02, 158.6, 160.9, split_y, 166.8, g1 - 0.06):
        Fm.box(scene, 1.2, Lm - 1.2, hy - 0.11, hy + 0.11, 0.02, 0.30, "BronzeGlazingDE", 2.0, True)
    # Dense vertical bronze mullions every ~1.18 m
    n_mul = int(round((Lm - 2.4) / 1.18))
    for k in range(n_mul + 1):
        um = 1.2 + (Lm - 2.4) * k / float(n_mul)
        Fm.box(scene, um - 0.06, um + 0.06, g0, g1, 0.04, 0.32, "BronzeGlazingDE", 1.6, True)
    # Warm interior lobby glow panels visible between mullions on ground foyer (deeper warm tone rows)
    for k in range(n_mul):
        um = 1.2 + (Lm - 2.4) * (k + 0.5) / float(n_mul)
        if k % 2 == 0:
            Fm.box(scene, um - 0.36, um + 0.36, 157.0, 162.8, 0.10, 0.24, "FoyerWarmGlassDE", 1.8, True)
    # Entrance doors: 3 dark bronze portals with stone frames at centre bays
    for ud in (Lm * 0.5 - 5.4, Lm * 0.5, Lm * 0.5 + 5.4):
        Fm.box(scene, ud - 1.35, ud + 1.35, y_st_podium, 159.9, 0.10, 0.42, "BronzeGlazingDE", 2.0, True)
        for sx_ in (-1.35, 1.35):
            Fm.box(scene, ud + sx_ - 0.20, ud + sx_ + 0.20, y_st_podium, 160.25, 0.02, 0.48, TRIM_ST, 2.2, True)
        Fm.box(scene, ud - 1.55, ud + 1.55, 159.9, 160.32, 0.02, 0.50, TRIM_ST, 2.2, True)
        Fm.box(scene, ud - 0.05, ud + 0.05, y_st_podium + 0.05, 159.85, 0.30, 0.46, "BronzeGlazingDE", 1.6, True)

    # Giant order colonnade: 7 bays of limestone piers each with a true engaged round half-column
    n_col = 8
    col_o = 2.85
    col_y0 = y_st_podium
    col_y1 = 170.15
    col_us = []
    for k in range(n_col):
        uc = (k + 0.5) * Lm / float(n_col)
        col_us.append(uc)
        # Stepped square limestone plinth base (wider than the pier) + recessed square pier core
        Fm.box(scene, uc - 1.08, uc + 1.08, col_y0, col_y0 + 0.42, col_o - 1.08, col_o + 1.08, TRIM_ST, 2.6, True)
        Fm.box(scene, uc - 0.96, uc + 0.96, col_y0 + 0.42, col_y0 + 0.78, col_o - 0.96, col_o + 0.96, "StoneCorniceLightDE", 2.4, True)
        Fm.box(scene, uc - 0.78, uc + 0.78, col_y0 + 0.78, col_y1 - 0.80, col_o - 0.78, col_o + 0.78, TRIM_ST, 2.8, True)
        # Engaged fluted-implied round shell-limestone column half-shaft projecting from the pier front
        oval = col_o + 0.78
        Fm.cyl(scene, uc, oval, col_y0 + 0.78, col_y0 + 0.96, 0.60, TRIM_ST, segs=14, uv_scale=2.0)
        Fm.cyl(scene, uc, oval, col_y0 + 0.96, col_y1 - 1.02, 0.53, TRIM_ST, segs=14, uv_scale=2.2)
        # Subtle dark flute-implied vertical shadow strips as thin recess lines between column lobes
        # (3 slender bronze-bronze glazing vertical shadow ribs curving around the shaft front)
        for a_fl in (-0.52, 0.0, 0.52):
            fx = 0.53 * math.sin(a_fl)
            fo = 0.53 * math.cos(a_fl)
            Fm.box(scene, uc + fx - 0.045, uc + fx + 0.045, col_y0 + 1.05, col_y1 - 1.12, oval + fo - 0.03, oval + fo + 0.035, "TheaterDarkTrimDE", 1.6, True)
        # Ionic-ish molded capital: necking astragal ring, flaring echinus cone, square abacus
        Fm.cyl(scene, uc, oval, col_y1 - 1.02, col_y1 - 0.86, 0.58, "StoneCorniceLightDE", segs=14, uv_scale=1.8)
        cpx, _, cpz = Fm.pt(uc, oval, 0.0)
        add_cone_world(scene, cpx, cpz, col_y1 - 0.86, col_y1 - 0.44, 0.54, 0.80, TRIM_ST, segs=14, uv_scale=1.8, cap_top=False)
        # corner volute drums flanking the echinus on the front
        for sv_c in (-0.62, 0.62):
            Fm.box(scene, uc + sv_c - 0.16, uc + sv_c + 0.16, col_y1 - 0.88, col_y1 - 0.44, oval - 0.20, oval + 0.58, "StoneCorniceLightDE", 1.8, True)
        Fm.box(scene, uc - 0.94, uc + 0.94, col_y1 - 0.44, col_y1 - 0.30, col_o - 0.94, col_o + 0.94, "StoneCorniceLightDE", 2.4, True)
        Fm.box(scene, uc - 1.10, uc + 1.10, col_y1 - 0.30, col_y1, col_o - 1.10, col_o + 1.10, TRIM_ST, 2.4, True)
    # Portico roof / entablature beam above columns + deep cantilevered entrance canopy (pale concrete)
    y_beam0 = col_y1        # 170.15
    y_beam1 = col_y1 + 1.15 # 171.30
    Fm.box(scene, -0.5, Lm + 0.5, y_beam0, y_beam1, 0.30, col_o + 1.22, TRIM_ST, 3.2, True)
    # Fascia band on beam (pale) and shadow reveal strip
    Fm.box(scene, -0.62, Lm + 0.62, y_beam1, y_beam1 + 0.85, 0.10, col_o + 1.62, TRIM_ST, 3.2, True)
    Fm.box(scene, -0.66, Lm + 0.66, y_beam1 + 0.85, y_beam1 + 1.02, 0.02, col_o + 1.78, "StoneCorniceLightDE", 3.2, True)
    # Soffit underside: timber/stone beam soffit with a rhythm of recessed dark coffers + warm downlights
    Fm.box(scene, -0.35, Lm + 0.35, y_beam0 - 0.13, y_beam0, 0.75, col_o + 0.72, TRIM_ST, 3.0, False)
    # Outer coffer beam frame (slightly proud below soffit plane)
    Fm.box(scene, -0.30, Lm + 0.30, y_beam0 - 0.22, y_beam0 - 0.13, 0.68, 0.88, TRIM_ST, 2.4, True)
    Fm.box(scene, -0.30, Lm + 0.30, y_beam0 - 0.22, y_beam0 - 0.13, col_o + 0.56, col_o + 0.78, TRIM_ST, 2.4, True)
    # Coffer grid: 7 bays (between columns) x 2 rows of recessed dark panels with warm downlights
    n_cb = 7
    bay_w_c = Lm / float(n_cb)
    for kc in range(n_cb):
        uc0 = kc * bay_w_c
        um_c = uc0 + 0.5 * bay_w_c
        # transverse ribs at bay boundaries
        Fm.box(scene, uc0 - 0.11, uc0 + 0.11, y_beam0 - 0.24, y_beam0 - 0.13, 0.72, col_o + 0.72, TRIM_ST, 2.4, True)
        # central longitudinal rib
        Fm.box(scene, uc0 + 0.14, uc0 + bay_w_c - 0.14, y_beam0 - 0.21, y_beam0 - 0.115, 1.76, 2.04, TRIM_ST, 2.4, True)
        for (oa_c, ob_c) in ((0.98, 1.70), (2.10, col_o + 0.48)):
            # dark recessed coffer field
            add_quad_world(scene, Fm.pt(uc0 + 0.22, oa_c, y_beam0 - 0.155), Fm.pt(uc0 + bay_w_c - 0.22, oa_c, y_beam0 - 0.155),
                           Fm.pt(uc0 + bay_w_c - 0.22, ob_c, y_beam0 - 0.155), Fm.pt(uc0 + 0.22, ob_c, y_beam0 - 0.155),
                           "TheaterDarkTrimDE", uv_scale=2.0, expected_n=(0.0, -1.0, 0.0))
            # warm downlight fitting at coffer centre
            om_c = 0.5 * (oa_c + ob_c)
            if kc % 2 == 0 or oa_c > 2.0:
                add_quad_world(scene, Fm.pt(um_c - 0.24, om_c - 0.16, y_beam0 - 0.19), Fm.pt(um_c + 0.24, om_c - 0.16, y_beam0 - 0.19),
                               Fm.pt(um_c + 0.24, om_c + 0.16, y_beam0 - 0.19), Fm.pt(um_c - 0.24, om_c + 0.16, y_beam0 - 0.19),
                               "FoyerWarmGlassDE", uv_scale=1.5, expected_n=(0.0, -1.0, 0.0))
                add_quad_world(scene, Fm.pt(um_c - 0.11, om_c - 0.07, y_beam0 - 0.20), Fm.pt(um_c + 0.11, om_c - 0.07, y_beam0 - 0.20),
                               Fm.pt(um_c + 0.11, om_c + 0.07, y_beam0 - 0.20), Fm.pt(um_c - 0.11, om_c + 0.07, y_beam0 - 0.20),
                               "DownlightWarmDE", uv_scale=1.2, expected_n=(0.0, -1.0, 0.0))
    Fm.box(scene, Lm - 0.11, Lm + 0.11, y_beam0 - 0.24, y_beam0 - 0.13, 0.72, col_o + 0.72, TRIM_ST, 2.4, True)
    # "STAATSTHEATER KASSEL" sign centred on the canopy fascia facing SW
    sp = Fm.pt(Lm * 0.5, col_o + 1.66, y_beam1 + 0.44)
    add_shop_fascia(scene, sp[0], sp[1], sp[2], Fm.nx, Fm.nz, 15.5, 0.96, "SignStaatstheaterDE", depth=0.14)

    # Grand entrance staircase: broad central flight (u 14.2..39.8, 25.6m wide) descending 8 risers from podium 155.2 to ~153.44
    n_step = 8
    st_u0, st_u1 = 14.2, 39.8
    st_o0 = 3.55
    for k in range(n_step):
        oa = st_o0 + k * 0.62
        ob = oa + 0.62
        yt = y_st_podium - k * 0.22
        add_quad_world(scene, Fm.pt(st_u0, oa, yt), Fm.pt(st_u1, oa, yt), Fm.pt(st_u1, ob, yt), Fm.pt(st_u0, ob, yt),
                       TRIM_ST, uv_scale=2.4, expected_n=(0, 1, 0))
        add_quad_world(scene, Fm.pt(st_u0, ob, y_st_skirt), Fm.pt(st_u1, ob, y_st_skirt), Fm.pt(st_u1, ob, yt), Fm.pt(st_u0, ob, yt),
                       "TravertineCreamDE", uv_scale=2.4, expected_n=(Fm.nx, 0, Fm.nz))
    # Podium terrace edge balustrade: stone plinth, turned balusters, limestone top rail + newel posts/urns + slim bronze handrail
    for (bu0, bu1) in ((0.35, st_u0 - 0.95), (st_u1 + 0.95, 45.1), (51.5, Lm - 0.35)):
        if bu1 - bu0 < 1.6:
            continue
        Fm.balustrade(scene, bu0, bu1, y_st_podium, y_st_podium + 1.04, 3.66, spacing=1.32, mat=TRIM_ST, rail_mat="StoneCorniceLightDE", thick=0.20, skip_bottom=True)
        # bronze handrail on short balusters above the rail
        Fm.box(scene, bu0 + 0.25, bu1 - 0.25, y_st_podium + 1.46, y_st_podium + 1.53, 3.60, 3.72, "BronzeGlazingDE", 1.4, True)
        for ubp in (bu0, bu1):
            Fm.box(scene, ubp - 0.28, ubp + 0.28, y_st_podium, y_st_podium + 1.34, 3.44, 3.90, TRIM_ST, 2.4, True)
            Fm.box(scene, ubp - 0.34, ubp + 0.34, y_st_podium + 1.34, y_st_podium + 1.48, 3.40, 3.94, "StoneCorniceLightDE", 2.2, True)
            Fm.urn(scene, ubp, 3.66, y_st_podium + 1.48, scale=0.72, mat=TRIM_ST)
        # intermediate newel posts every ~7m
        n_np = max(1, int(round((bu1 - bu0) / 7.0)) - 1)
        for kn in range(1, n_np + 1):
            unp = bu0 + (bu1 - bu0) * kn / float(n_np + 1)
            Fm.box(scene, unp - 0.20, unp + 0.20, y_st_podium, y_st_podium + 1.20, 3.48, 3.84, TRIM_ST, 2.2, True)
            Fm.box(scene, unp - 0.25, unp + 0.25, y_st_podium + 1.20, y_st_podium + 1.32, 3.46, 3.86, "StoneCorniceLightDE", 2.0, True)
    # Stair cheek walls with sloped limestone capping
    for su in (st_u0 - 0.45, st_u1 + 0.45):
        Fm.box(scene, su - 0.42, su + 0.42, y_st_skirt, y_st_podium + 0.55, st_o0 - 0.2, st_o0 + n_step * 0.62 + 0.35, TRIM_ST, 2.6, False)
        Fm.box(scene, su - 0.50, su + 0.50, y_st_podium + 0.55, y_st_podium + 0.72, st_o0 - 0.28, st_o0 + n_step * 0.62 + 0.42, "StoneCorniceLightDE", 2.4, False)
        # bronze handrail on cheek wall
        Fm.box(scene, su - 0.045, su + 0.045, y_st_podium + 1.42, y_st_podium + 1.50, st_o0 + 0.1, st_o0 + n_step * 0.62, "BronzeGlazingDE", 1.4, True)
    # East secondary exit stair descending to lower plaza level near e5/e6 (u offset 44..50)
    for k in range(6):
        oa = 3.55 + k * 0.62
        ob = oa + 0.62
        yt = 153.9 - k * 0.22
        add_quad_world(scene, Fm.pt(45.6, oa, yt), Fm.pt(51.0, oa, yt), Fm.pt(51.0, ob, yt), Fm.pt(45.6, ob, yt),
                       TRIM_ST, uv_scale=2.4, expected_n=(0, 1, 0))
        add_quad_world(scene, Fm.pt(45.6, ob, y_st_skirt), Fm.pt(51.0, ob, y_st_skirt), Fm.pt(51.0, ob, yt), Fm.pt(45.6, ob, yt),
                       "TravertineCreamDE", uv_scale=2.4, expected_n=(Fm.nx, 0, Fm.nz))

    # Windows & vertical limestone fin bays on all other long facades (west wing facade e0 + flank + rear + east wing)
    for i in range(n_st):
        p0 = st_poly[i]; p1 = st_poly[(i + 1) % n_st]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 8.0:
            continue
        Fe = Frame(p0[0], p0[1], dx, dz)
        # identify whether edge is part of the main protruding entrance block (vertices 1..6) - skip window grid there because colonnade/glazing covers it
        if i in (1, 2, 3, 4, 5):
            # east/west side returns of entrance block are short (3-9m) - add narrow vertical glazed slot
            if L > 6.0:
                Fe.plain_window(scene, L * 0.5, 2.0, 160.5, 169.5, wall_mat=WALL_ST, frame_mat="BronzeGlazingDE", trim_mat=TRIM_ST, recess=0.34, mullions=1, transoms=2, pediment=False)
            continue
        nb = max(2, min(12, int(round(L / 5.4))))
        for kb in range(nb):
            uc = (kb + 0.5) * L / nb
            # three tiers: lower plinth-level windows, main hall tall windows, attic band windows
            if L > 25:
                Fe.plain_window(scene, uc, 2.55, 157.0, 162.4, wall_mat=WALL_ST, frame_mat="BronzeGlazingDE", trim_mat=TRIM_ST, recess=0.34, mullions=2, transoms=2, pediment=False)
                Fe.plain_window(scene, uc, 2.55, 163.9, 169.4, wall_mat=WALL_ST, frame_mat="BronzeGlazingDE", trim_mat=TRIM_ST, recess=0.34, mullions=2, transoms=2, pediment=False)
                Fe.plain_window(scene, uc, 2.3, 170.2, 172.4, wall_mat=WALL_ST, frame_mat="BronzeGlazingDE", trim_mat=TRIM_ST, recess=0.30, mullions=2, transoms=0, pediment=False)
            else:
                Fe.plain_window(scene, uc, 2.3, 159.0, 163.6, wall_mat=WALL_ST, frame_mat="BronzeGlazingDE", trim_mat=TRIM_ST, recess=0.32, mullions=2, transoms=1, pediment=False)
                Fe.plain_window(scene, uc, 2.3, 165.2, 169.6, wall_mat=WALL_ST, frame_mat="BronzeGlazingDE", trim_mat=TRIM_ST, recess=0.32, mullions=2, transoms=1, pediment=False)
        # 1950s modernist vertical limestone fin bays between window bays (projecting 0.58m with shadow blade & cap)
        for k in range(nb + 1):
            u = L * k / float(nb)
            u0f = max(-0.32, u - 0.30)
            u1f = min(L + 0.32, u + 0.30)
            Fe.box(scene, u0f, u1f, 155.4, y_st_eave - 0.40, -0.04, 0.58, TRIM_ST, 2.6, True)
            # slim dark shadow reveal on the fin's rear edge (inlet shadow line)
            Fe.box(scene, max(-0.30, u - 0.045), min(L + 0.30, u + 0.045), 155.4, y_st_eave - 0.40, 0.56, 0.62, "TheaterDarkTrimDE", 1.6, True)
            # projecting pale fin cap under the eave
            Fe.box(scene, u0f - 0.05, u1f + 0.05, y_st_eave - 0.45, y_st_eave - 0.30, 0.0, 0.68, "StoneCorniceLightDE", 2.4, True)
        # low stone plinth band + continuous sill string under the lowest window tier
        Fe.box(scene, 0.0, L, 155.4, 155.75, 0.0, 0.26, "TravertineCreamDE", 2.6, True)

    # Tall stage fly-tower volume rising to 186.6m ASL (center-east around 6808,-6716, rotated -10 deg)
    ft_cx, ft_cz = 6806.0, -6716.0
    ft_yaw = -10.0
    add_oriented_box(scene, ft_cx, ft_cz, ft_yaw, -17.5, 17.5, 148.2, 174.4, -13.0, 13.0, WALL_ST, 4.0)
    add_oriented_box(scene, ft_cx, ft_cz, ft_yaw, -17.5, 17.5, 174.4, 185.2, -13.0, 13.0, WALL_ST, 4.0)
    # Deep vertical limestone louver ribs on all four fly-tower faces (12 ribs/face projecting 0.74m)
    # + dark recessed acoustic louver panels and horizontal bronze blade louvers between ribs
    LOUV_PROJ = 0.74
    for k in range(12):
        u = -16.5 + k * 3.0
        for sgn in (-1.0, 1.0):
            if sgn > 0:
                v0_, v1_ = 13.0 - 0.06, 13.0 + LOUV_PROJ
            else:
                v0_, v1_ = -13.0 - LOUV_PROJ, -13.0 + 0.06
            add_oriented_box(scene, ft_cx, ft_cz, ft_yaw, u - 0.34, u + 0.34, 174.5, 185.05, v0_, v1_, TRIM_ST, 2.4, skip_bottom=True)
    for k in range(8):
        v = -12.2 + k * 3.5
        for sgn in (-1.0, 1.0):
            if sgn > 0:
                v0_, v1_ = 17.5 - 0.06, 17.5 + LOUV_PROJ
            else:
                v0_, v1_ = -17.5 - LOUV_PROJ, -17.5 + 0.06
            add_oriented_box(scene, ft_cx, ft_cz, ft_yaw, v0_, v1_, 174.5, 185.05, v - 0.34, v + 0.34, TRIM_ST, 2.4, skip_bottom=True)
    # Deep dark louver recess boxes + horizontal louver blades on the two prominent upper faces (+u east face & +v/-v long faces)
    for k in range(11):
        u_mid = -15.0 + k * 3.0
        for sgn in (-1.0, 1.0):
            if sgn > 0:
                vb0, vb1 = 13.04, 13.16
            else:
                vb0, vb1 = -13.16, -13.04
            # dark shadowed louver backing panel between ribs
            add_oriented_box(scene, ft_cx, ft_cz, ft_yaw, u_mid - 1.28, u_mid + 1.28, 175.4, 184.4, vb0, vb1, "TheaterDarkTrimDE", 2.0, skip_bottom=True)
            # 5 projecting horizontal blade louvers per bay
            for kb_ in range(5):
                yb_ = 176.0 + kb_ * 1.85
                if sgn > 0:
                    pb0, pb1 = 13.12, 13.12 + 0.58
                else:
                    pb0, pb1 = -13.12 - 0.58, -13.12
                add_oriented_box(scene, ft_cx, ft_cz, ft_yaw, u_mid - 1.26, u_mid + 1.26, yb_, yb_ + 0.22, pb0, pb1, "StoneCorniceLightDE", 2.0, skip_bottom=True)
    # Fly-tower crowning cornice + roof cap + stage grid steelwork
    add_oriented_box(scene, ft_cx, ft_cz, ft_yaw, -18.1, 18.1, 185.2, 186.05, -13.6, 13.6, TRIM_ST, 3.5)
    add_oriented_box(scene, ft_cx, ft_cz, ft_yaw, -17.2, 17.2, 186.05, 186.45, -12.7, 12.7, "RoofDarkMembraneDE", 3.5)
    add_oriented_box(scene, ft_cx, ft_cz, ft_yaw, -16.2, 16.2, 186.45, 186.62, -11.7, 11.7, "RoofDarkMembraneDE", 3.5) if False else None
    add_flat_roof_hvac(scene, ft_cx - 9.0, ft_cx + 9.0, ft_cz - 7.0, ft_cz + 7.0, 186.45, seed=6021, n_units=2)

    # Small side entrance canopy + bronze doors on west wing front edge 0 (u along 45m)
    Fw = Frame(6744.8, -6730.0, 6788.9 - 6744.8, -6744.0 + 6730.0)
    Lw = math.hypot(6788.9 - 6744.8, -6744.0 + 6730.0)
    Fw.box(scene, Lw * 0.5 - 4.2, Lw * 0.5 + 4.2, 157.6, 158.0, 0.0, 2.2, TRIM_ST, 2.8, False)
    for sx_ in (-3.8, 3.8):
        Fw.box(scene, Lw * 0.5 + sx_ - 0.18, Lw * 0.5 + sx_ + 0.18, 156.6, 158.0, 0.0, 2.18, "BronzeGlazingDE", 1.8, True)

    scene.register_collision_box("staatstheater", "building", st_cx, st_cz,
                                 max(p[0] for p in st_poly) - min(p[0] for p in st_poly),
                                 max(p[1] for p in st_poly) - min(p[1] for p in st_poly), 0.0, 148.2, 38.4, footprint_xz=st_poly)

    # ------------------------------------------------------------------
    # 2. Bespoke Documenta-Halle (1992 curved concrete & glass exhibition hall)
    # ------------------------------------------------------------------
    dh_b = next(b for b in gt["buildings"] if b["name"] == "documenta-Halle" and b.get("area_m2", 0) > 1000)
    dh_poly = ensure_ccw(dh_b["polygon_world"])
    if len(dh_poly) > 3 and math.hypot(dh_poly[0][0] - dh_poly[-1][0], dh_poly[0][1] - dh_poly[-1][1]) < 0.3:
        dh_poly = dh_poly[:-1]
    dh_poly = ensure_ccw(dh_poly)
    n_dh = len(dh_poly)
    dh_cx = sum(p[0] for p in dh_poly) / n_dh
    dh_cz = sum(p[1] for p in dh_poly) / n_dh

    CONC = "doc_concrete_pbr_de"
    y_dh_skirt = 144.6
    y_dh_floor = 153.4
    y_dh_mid = 163.2
    y_dh_eave = 166.3
    # Concrete shell with buried skirt
    extrude_poly_walls(scene, dh_poly, y_dh_skirt, y_dh_eave, CONC, uv_scale=3.8)
    # Projecting pale concrete eave slab & parapet
    dh_roof_out = []
    for i in range(n_dh):
        p_prev = dh_poly[(i - 1) % n_dh]; p_cur = dh_poly[i]; p_next = dh_poly[(i + 1) % n_dh]
        e1x, e1z = p_cur[0] - p_prev[0], p_cur[1] - p_prev[1]
        e2x, e2z = p_next[0] - p_cur[0], p_next[1] - p_cur[1]
        l1 = math.hypot(e1x, e1z) or 1.0; l2 = math.hypot(e2x, e2z) or 1.0
        n1x, n1z = e1z / l1, -e1x / l1; n2x, n2z = e2z / l2, -e2x / l2
        nx, nz = n1x + n2x, n1z + n2z
        nl = math.hypot(nx, nz) or 1.0
        nx, nz = nx / nl, nz / nl
        dot = max(0.35, nx * n1x + nz * n1z)
        dh_roof_out.append((p_cur[0] + nx * 0.95 / dot, p_cur[1] + nz * 0.95 / dot))
    extrude_poly_walls(scene, dh_roof_out, y_dh_eave, y_dh_eave + 0.62, "DocConcreteDE", uv_scale=3.5)
    cap_poly_roof(scene, dh_roof_out, y_dh_eave + 0.62, "RoofDarkMembraneDE", uv_scale=4.0)
    # Thin shadow reveal strip just below roof slab (dark recess line all around)
    extrude_poly_walls(scene, dh_poly, y_dh_eave - 0.16, y_dh_eave, "TheaterDarkTrimDE", uv_scale=3.5)

    # Wrap-around curved glass curtain wall along the Friedrichsplatz-facing NW/SW arc
    for i in range(n_dh):
        p0 = dh_poly[i]; p1 = dh_poly[(i + 1) % n_dh]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 2.0:
            continue
        nx, nz = dz / L, -dx / L
        emx, emz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        pvx, pvz = 6755.0 - emx, -6805.0 - emz
        pvl = math.hypot(pvx, pvz) or 1.0
        dot_plaza = (pvx * nx + pvz * nz) / pvl
        Fe = Frame(p0[0], p0[1], dx, dz)
        if (dot_plaza > 0.55 and L > 2.5):
            # Glass base follows rising terrain on the west arc (per-edge base elevation), top just under eave
            g_mid = 0.5 * (float(scene.fsb.hgt_at(p0[0], p0[1])) + float(scene.fsb.hgt_at(p1[0], p1[1])))
            g0y = max(y_dh_floor + 0.35, min(158.2, g_mid + 0.55))
            g1y = y_dh_eave - 0.34
            if g0y > g1y - 3.0:
                g0y = g1y - 3.0
            # Deep shadow reveal behind glass edges (reads as recessed glazing channel)
            Fe.quad(scene, 0.0, L, g0y - 0.34, g0y, 0.02, "TheaterDarkTrimDE", 2.5)
            # Tall glass curtain band: individual glazed panels between mullions with varied
            # THA7 atlas quadrants/insets, subtle warm-lit interior bays, sky-sheen panes and blind strips.
            # Warm-lit bays kept sparse (no checkerboard read at distance).
            n_mul = max(2, int(round(L / 1.12)))
            span_g = g1y - g0y
            trans_y = [g0y, g0y + span_g * 0.24, g0y + span_g * 0.50, g0y + span_g * 0.76, g1y]
            # THA7 2x2 pane atlas: 4 quadrants + 4 slightly inset quadrants for subtle panel-to-panel variation
            uv_quads = ((0.03, 0.52, 0.47, 0.97), (0.53, 0.52, 0.97, 0.97), (0.03, 0.03, 0.47, 0.47), (0.53, 0.03, 0.97, 0.47),
                        (0.07, 0.55, 0.43, 0.93), (0.57, 0.55, 0.93, 0.93), (0.07, 0.07, 0.43, 0.43), (0.57, 0.07, 0.93, 0.43))
            for kp in range(n_mul):
                ua_p = kp * L / float(n_mul)
                ub_p = (kp + 1) * L / float(n_mul)
                edge_seed = 7 + (i * 13)
                hsh = (kp * 37 + edge_seed * 17 + (kp // 3) * 11) % 100
                hsh2 = (kp * 53 + edge_seed * 29) % 100
                # upper two storeys: reflective THA7 panes with rare sheen/warm accents and per-panel quadrant variation
                for row_i in (2, 3):
                    ya_p, yb_p = trans_y[row_i] + 0.03, trans_y[row_i + 1] - 0.03
                    if row_i == 3 and hsh % 23 == 0:
                        Fe.quad(scene, ua_p + 0.05, ub_p - 0.05, ya_p, yb_p, 0.12, "GlassSheenLightDE", 2.0)
                    elif row_i == 3 and hsh % 31 == 0:
                        Fe.quad(scene, ua_p + 0.05, ub_p - 0.05, ya_p, yb_p, 0.12, "GlassWarmLitDE", 2.0)
                    elif row_i == 2 and hsh % 17 == 0:
                        Fe.quad(scene, ua_p + 0.05, ub_p - 0.05, ya_p, yb_p, 0.12, "GlassDarkDE", 2.0)
                    elif row_i == 3 and hsh % 41 == 0:
                        Fe.quad(scene, ua_p + 0.05, ub_p - 0.05, ya_p, yb_p, 0.12, "GlassWarmLitDE", 2.0)
                        Fe.quad(scene, ua_p + 0.05, ub_p - 0.05, yb_p - (yb_p - ya_p) * 0.30, yb_p, 0.125, "GlassBlindDE", 2.0)
                    else:
                        Fe.quad(scene, ua_p + 0.05, ub_p - 0.05, ya_p, yb_p, 0.12, "THA7WindowAtlasDE", 2.0,
                                uv_rect=uv_quads[(kp * 3 + row_i * 5 + edge_seed) % 8])
                # main storey (row 1): mostly dark reflective THA7 panes; sparse warm-lit gallery bays + blind strips
                ya_p, yb_p = trans_y[1] + 0.03, trans_y[2] - 0.03
                if hsh % 11 == 0:
                    Fe.quad(scene, ua_p + 0.05, ub_p - 0.05, ya_p, yb_p, 0.12, "GlassWarmLitDE", 2.0)
                    Fe.quad(scene, ua_p + 0.05, ub_p - 0.05, yb_p - (yb_p - ya_p) * 0.34, yb_p, 0.125, "GlassBlindDE", 2.0)
                elif hsh % 19 == 0:
                    Fe.quad(scene, ua_p + 0.05, ub_p - 0.05, ya_p, yb_p, 0.12, "GlassSheenLightDE", 2.0)
                elif hsh % 13 == 0:
                    Fe.quad(scene, ua_p + 0.05, ub_p - 0.05, ya_p, yb_p, 0.12, "GlassDarkDE", 2.0)
                else:
                    Fe.quad(scene, ua_p + 0.05, ub_p - 0.05, ya_p, yb_p, 0.12, "THA7WindowAtlasDE", 2.0,
                            uv_rect=uv_quads[(kp * 3 + edge_seed) % 8])
                # ground storey (row 0): subdued warm lobby bays / dark panes / atlas
                ya_p, yb_p = trans_y[0] + 0.03, trans_y[1] - 0.03
                if hsh2 % 5 == 0:
                    Fe.quad(scene, ua_p + 0.05, ub_p - 0.05, ya_p, yb_p, 0.12, "GlassWarmLitDE", 2.0)
                elif hsh2 % 7 == 0:
                    Fe.quad(scene, ua_p + 0.05, ub_p - 0.05, ya_p, yb_p, 0.12, "GlassDarkDE", 2.0)
                elif hsh2 % 13 == 0:
                    Fe.quad(scene, ua_p + 0.05, ub_p - 0.05, ya_p, yb_p, 0.12, "GlassSheenLightDE", 2.0)
                else:
                    Fe.quad(scene, ua_p + 0.05, ub_p - 0.05, ya_p, yb_p, 0.12, "THA7WindowAtlasDE", 2.0,
                            uv_rect=uv_quads[(kp * 3 + 2 + edge_seed) % 8])
            # Fine vertical dark-steel mullions at ~1.12m cadence, projecting 0.22m for crisp shadow lines
            for k in range(n_mul + 1):
                t = k / float(n_mul)
                u_pos = t * L
                Fe.box(scene, max(-0.03, u_pos - 0.038), min(L + 0.03, u_pos + 0.038), g0y, g1y, 0.06, 0.32, "BronzeGlazingDE", 1.5, True)
            # Horizontal transoms (dark steel) at storey lines
            span = g1y - g0y
            hy_list = [g0y + span * 0.24, g0y + span * 0.50, g0y + span * 0.76, g1y - 0.04]
            for hy in hy_list:
                Fe.box(scene, 0.0, L, hy - 0.065, hy + 0.065, 0.06, 0.26, "BronzeGlazingDE", 1.6, True)
            # Pale concrete base apron band at the foot of the glass
            Fe.box(scene, -0.02, L + 0.02, g0y - 0.72, g0y - 0.32, 0.0, 0.26, "DocConcreteDE", 2.8, True)
            # Slim pale concrete canopy overhang lip running along the glass top edge
            Fe.box(scene, -0.08, L + 0.08, y_dh_eave - 0.26, y_dh_eave + 0.30, 0.0, 1.35, "DocConcreteDE", 3.0, True)
            # Top fascia white reveal under canopy (bright aluminum flashing)
            Fe.box(scene, 0.0, L, y_dh_eave - 0.40, y_dh_eave - 0.24, 0.16, 0.44, "WhitePaintDE", 2.0, True)
            # Main entrance portal centred on north-facing edge 15 (u along edge)
            if abs(nz + 1.0) < 0.08 and 6790.0 <= emx <= 6810.0:
                u_mid = 0.5 * L
                # deep recessed dark bronze glass doorway with stone/concrete surround
                Fe.box(scene, u_mid - 4.6, u_mid + 4.6, g0y, g0y + 4.1, 0.05, 0.32, "BronzeGlazingDE", 2.4, True)
                for sx_ in (-4.6, 4.6):
                    Fe.box(scene, u_mid + sx_ - 0.28, u_mid + sx_ + 0.28, g0y, g0y + 4.4, 0.0, 0.46, "DocConcreteDE", 2.4, True)
                Fe.box(scene, u_mid - 4.9, u_mid + 4.9, g0y + 4.1, g0y + 4.46, 0.0, 0.50, "DocConcreteDE", 2.4, True)
                for kd_ in (-2.3, -0.78, 0.78, 2.3):
                    Fe.box(scene, u_mid + kd_ - 0.055, u_mid + kd_ + 0.055, g0y + 0.05, g0y + 4.05, 0.22, 0.40, "BronzeGlazingDE", 1.6, True)
                # Flat entrance canopy projecting 2.8m over the doorway
                Fe.box(scene, u_mid - 5.4, u_mid + 5.4, g0y + 4.46, g0y + 4.78, 0.10, 2.85, "DocConcreteDE", 3.0, True)
                # "documenta HALLE KASSEL" sign on canopy front edge, aligned to entrance axis
                Fe.box(scene, u_mid - 4.9, u_mid + 4.9, g0y + 4.78, g0y + 5.52, 2.50, 2.72, "BronzeGlazingDE", 2.4, True)
                spx, spy, spz = Fe.pt(u_mid, 2.78, g0y + 5.15)
                add_shop_fascia(scene, spx, spy, spz, Fe.nx, Fe.nz, 9.6, 0.72, "SignDocumentaDE", depth=0.12)
        elif L > 6.0:
            # Rear/south facades: recessed ribbon window bands framed by concrete fins
            nb = max(2, min(9, int(round(L / 4.6))))
            for kb in range(nb):
                uc = (kb + 0.5) * L / nb
                Fe.plain_window(scene, uc, 3.0, 155.3, 158.8, wall_mat=CONC, frame_mat="BronzeGlazingDE", trim_mat="DocConcreteDE", recess=0.30, mullions=3, transoms=1, pediment=False, sill=True, simple_frame=True)
                Fe.plain_window(scene, uc, 3.0, 160.2, 163.7, wall_mat=CONC, frame_mat="BronzeGlazingDE", trim_mat="DocConcreteDE", recess=0.30, mullions=3, transoms=1, pediment=False, sill=True, simple_frame=True)
            for k in range(nb + 1):
                u = L * k / float(nb)
                Fe.box(scene, max(-0.25, u - 0.26), min(L + 0.25, u + 0.26), y_dh_skirt, y_dh_eave - 0.1, -0.04, 0.20, "DocConcreteDE", 2.6, True)

    # Tall street-visible roof monitor / clerestory skylight band aligned inside the real roof + HVAC
    m_x0, m_x1, m_z0, m_z1 = 6772.0, 6850.0, -6657.8, -6644.2
    ym0 = y_dh_eave + 0.62
    # concrete plinth curb
    add_box_world(scene, m_x0 - 0.28, m_x1 + 0.28, ym0, ym0 + 0.46, m_z0 - 0.28, m_z1 + 0.28, "DocConcreteDE", 3.0)
    # glazed clerestory band
    add_box_world(scene, m_x0, m_x1, ym0 + 0.46, ym0 + 3.05, m_z0, m_z1, "THA7WindowAtlasDE", 2.2)
    # vertical concrete fins & dark mullions on both long faces (north/plaza z0 face and south z1 face)
    for k in range(17):
        xm = m_x0 + (m_x1 - m_x0) * k / 16.0
        add_box_world(scene, xm - 0.11, xm + 0.11, ym0 + 0.40, ym0 + 3.12, m_z0 - 0.10, m_z0 + 0.10, "DocConcreteDE", 2.0)
        add_box_world(scene, xm - 0.11, xm + 0.11, ym0 + 0.40, ym0 + 3.12, m_z1 - 0.10, m_z1 + 0.10, "DocConcreteDE", 2.0)
    # horizontal transom band across the glazing
    add_box_world(scene, m_x0 - 0.05, m_x1 + 0.05, ym0 + 1.68, ym0 + 1.86, m_z0 - 0.09, m_z0 + 0.09, "BronzeGlazingDE", 2.0)
    add_box_world(scene, m_x0 - 0.05, m_x1 + 0.05, ym0 + 1.68, ym0 + 1.86, m_z1 - 0.09, m_z1 + 0.09, "BronzeGlazingDE", 2.0)
    # projecting pale concrete capping slab + dark roof membrane top
    add_box_world(scene, m_x0 - 0.42, m_x1 + 0.42, ym0 + 3.05, ym0 + 3.48, m_z0 - 0.42, m_z1 + 0.42, "DocConcreteDE", 3.0)
    add_box_world(scene, m_x0 - 0.10, m_x1 + 0.10, ym0 + 3.48, ym0 + 3.62, m_z0 - 0.10, m_z1 + 0.10, "RoofDarkMembraneDE", 3.0)
    add_flat_roof_hvac(scene, 6792.0, 6838.0, -6651.0, -6640.5, ym0 + 0.10, seed=6031, n_units=2)

    # Asphalt-safe OBB for Documenta-Halle
    scene.register_collision_box("documentahalle", "building", 6814.36, -6651.19,
                                 141.5, 24.0, -8.5, 144.6, 24.5, footprint_xz=dh_poly)

    # ------------------------------------------------------------------
    # 3. Matched center LoD2 blocks (group glb3_center)
    # ------------------------------------------------------------------
    extra_blds = [b for b in get_unique_non_hero(gt) if _grp_of(b) == "glb3_center"]
    for bi, b in enumerate(extra_blds):
        bh = add_safe_lod2(scene, b, gt["bbox"], idx=bi + 30)
        if bh is None:
            continue
    sanitize_collisions(scene)

    out_glb = os.path.join(LANDMARKS_DIR, "ks006_staatstheater_documentahalle.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks006_staatstheater_documentahalle_manifest.json")
    ok, rep = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB3 theater_doc] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} errors={rep['errors'][:5]}")
    return {"scene": scene, "rep": rep, "glb": out_glb, "id": "ks006_staatstheater_documentahalle", "name": "KS-006 Staatstheater Kassel & Documenta-Halle"}


# ==============================================================================
# Bespoke Hero: Ottoneum + Kulturhaus Dock 4 + SE/East blocks -> GLB 4
# ==============================================================================

def build_ottoneum_south_east(gt):
    scene = MapScene("ks006_ottoneum_south_east", tiles=TILES, anchor_xz=(6785.0, -6845.0), radius=240.0)
    register_custom_materials(scene)

    # 1. Bespoke Ottoneum (Naturkundemuseum) using exact 16-pt OSM footprint
    ott_b = next(b for b in gt["buildings"] if b["name"] == "Naturkundemuseum" and b.get("area_m2", 0) > 800)
    ott_poly = ensure_ccw(ott_b["polygon_world"])
    if len(ott_poly) > 3 and math.hypot(ott_poly[0][0] - ott_poly[-1][0], ott_poly[0][1] - ott_poly[-1][1]) < 0.3:
        ott_poly = ott_poly[:-1]
    ott_poly = ensure_ccw(ott_poly)
    n_ott = len(ott_poly)
    oxs = [p[0] for p in ott_poly]; ozs = [p[1] for p in ott_poly]
    ocx, ocz = sum(oxs) / n_ott, sum(ozs) / n_ott
    WALL_O = "frid_stucco_de"
    TRIM_O = "TravertineLightDE"
    SAND_O = "SandstoneWarmDE"
    y_skirt = 152.4
    y_plinth = 155.9
    y_gfloor = 158.6
    y_eave = 168.9
    y_cornice = 169.7
    y_roof_base = 169.55
    y_ridge = 174.10

    # Podium (warm sandstone ashlar) + main shell (pale warm stucco)
    extrude_poly_walls(scene, ott_poly, y_skirt, y_plinth, SAND_O, uv_scale=3.2)
    extrude_poly_walls(scene, ott_poly, y_plinth, y_eave, WALL_O, uv_scale=3.0)
    # Rusticated ground-floor band up to y_gfloor + string courses + projecting cornice
    extrude_poly_walls(scene, offset_ring_poly(ott_poly, 0.07), y_plinth, y_gfloor, "travertine_shell_de", uv_scale=2.8)
    extrude_poly_walls(scene, offset_ring_poly(ott_poly, 0.12), y_gfloor - 0.22, y_gfloor + 0.10, TRIM_O, uv_scale=2.6)
    extrude_poly_walls(scene, offset_ring_poly(ott_poly, 0.14), y_eave - 0.62, y_eave, TRIM_O, uv_scale=2.8)
    extrude_poly_walls(scene, offset_ring_poly(ott_poly, 0.48), y_eave, y_cornice, TRIM_O, uv_scale=3.0)
    extrude_poly_walls(scene, offset_ring_poly(ott_poly, 0.20), y_cornice - 0.02, y_cornice + 0.24, "StoneCorniceLightDE", uv_scale=3.0)

    # Steep slate hipped roof: ridge parallel to the building long axis (WNW->ESE), slopes to full mitered eave ring
    rdir = (0.990, 0.139)
    rdl = math.hypot(*rdir); rdir = (rdir[0] / rdl, rdir[1] / rdl)
    rmid = (6771.4, -6780.4)
    half_ridge = 8.1
    ra = (rmid[0] - rdir[0] * half_ridge, rmid[1] - rdir[1] * half_ridge)
    rb = (rmid[0] + rdir[0] * half_ridge, rmid[1] + rdir[1] * half_ridge)
    ring_eave = offset_ring_poly(ott_poly, 0.34)
    for i in range(n_ott):
        a = ring_eave[i]; b2 = ring_eave[(i + 1) % n_ott]
        dx, dz = b2[0] - a[0], b2[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.4:
            continue
        nx, nz = dz / L, -dx / L
        ta = (a[0] - rmid[0]) * rdir[0] + (a[1] - rmid[1]) * rdir[1]
        tb = (b2[0] - rmid[0]) * rdir[0] + (b2[1] - rmid[1]) * rdir[1]
        ta = max(-half_ridge, min(half_ridge, ta))
        tb = max(-half_ridge, min(half_ridge, tb))
        pa = (rmid[0] + rdir[0] * ta, rmid[1] + rdir[1] * ta)
        pb = (rmid[0] + rdir[0] * tb, rmid[1] + rdir[1] * tb)
        if abs(tb - ta) < 0.35:
            pm = (rmid[0] + rdir[0] * 0.5 * (ta + tb), rmid[1] + rdir[1] * 0.5 * (ta + tb))
            add_tri_world(scene, (a[0], y_roof_base, a[1]), (b2[0], y_roof_base, b2[1]), (pm[0], y_ridge, pm[1]),
                          "roof_slate_dark_de", (nx, 0.9, nz), 3.2)
        else:
            add_quad_world(scene, (a[0], y_roof_base, a[1]), (b2[0], y_roof_base, b2[1]),
                           (pb[0], y_ridge, pb[1]), (pa[0], y_ridge, pa[1]),
                           "roof_slate_dark_de", uv_scale=3.2, expected_n=(nx, 0.9, nz))
    # Ridge cap (oriented box along ridge)
    add_oriented_box(scene, rmid[0], rmid[1], math.degrees(math.atan2(rdir[1], rdir[0])),
                     -half_ridge - 0.1, half_ridge + 0.1, y_ridge - 0.02, y_ridge + 0.16, -0.26, 0.26, "RoofDarkMembraneDE", 2.4, skip_bottom=True)

    # Roof dormers on the north (plaza) & south long slopes, seated on the steep slate
    y_d0 = y_roof_base + 0.85
    def dormer_at(px_, pz_, yaw_):
        add_oriented_box(scene, px_, pz_, yaw_, -0.92, 0.92, y_d0, y_d0 + 1.75, -0.85, 0.85, "TravertineLightDE", 2.0, skip_bottom=True)
        add_oriented_box(scene, px_, pz_, yaw_, -1.05, 1.05, y_d0 + 1.75, y_d0 + 2.15, -1.0, 1.0, "roof_slate_dark_de", 2.0, skip_bottom=True)
        add_oriented_box(scene, px_, pz_, yaw_, -0.55, 0.55, y_d0 + 0.25, y_d0 + 1.50, 0.85, 0.90, "THA7WindowAtlasDE", 1.8, skip_bottom=True)
        add_oriented_box(scene, px_, pz_, yaw_, -0.55, 0.55, y_d0 + 0.25, y_d0 + 1.50, -0.90, -0.85, "THA7WindowAtlasDE", 1.8, skip_bottom=True)
    e14a = ott_poly[14]; e14b = ott_poly[(14 + 1) % n_ott]
    yaw14 = math.degrees(math.atan2(e14b[1] - e14a[1], e14b[0] - e14a[0]))
    for t_ in (0.22, 0.40, 0.60, 0.78):
        # north (plaza) slope rises southward (+z) from the e14 eave to the ridge at z ~ -6780.4
        px_ = e14a[0] + (e14b[0] - e14a[0]) * t_ + 2.2
        pz_ = e14a[1] + (e14b[1] - e14a[1]) * t_ + 3.6
        dormer_at(px_, pz_, yaw14)
    # south slope dormers (back long side from 6762.4,-6764.3 -> 6795.0,-6773.6); slope rises northward (-z)
    sA = (6762.4, -6764.3); sB = (6795.0, -6773.6)
    yaws = math.degrees(math.atan2(sB[1] - sA[1], sB[0] - sA[0]))
    for t_ in (0.28, 0.55, 0.80):
        px_ = sA[0] + (sB[0] - sA[0]) * t_ - 1.2
        pz_ = sA[1] + (sB[1] - sA[1]) * t_ - 3.4
        dormer_at(px_, pz_, yaws)

    # Ridge cupola / lantern + finial (ridge ~174.08; lantern rises above)
    lcx, lcz = rmid[0], rmid[1]
    y_lan0 = y_ridge - 0.85
    add_box_world(scene, lcx - 1.85, lcx + 1.85, y_lan0, y_lan0 + 1.45, lcz - 1.85, lcz + 1.85, WALL_O, 2.4, skip_bottom=True)
    for nx_t, nz_t in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        tx_p = lcx + nx_t * 1.88; tz_p = lcz + nz_t * 1.88
        txx, tzz = -nz_t, nx_t
        add_quad_world(scene, (tx_p - txx * 0.82, y_lan0 + 0.24, tz_p - tzz * 0.82),
                       (tx_p + txx * 0.82, y_lan0 + 0.24, tz_p + tzz * 0.82),
                       (tx_p + txx * 0.82, y_lan0 + 1.12, tz_p + tzz * 0.82),
                       (tx_p - txx * 0.82, y_lan0 + 1.12, tz_p - tzz * 0.82),
                       "THA7WindowAtlasDE", 1.8, expected_n=(nx_t, 0, nz_t))
    add_cone_world(scene, lcx, lcz, y_lan0 + 1.45, y_lan0 + 2.55, 2.25, 0.10, "roof_slate_dark_de", segs=8, uv_scale=2.2)
    add_cyl_world(scene, lcx, lcz, y_lan0 + 2.55, y_lan0 + 3.45, 0.06, "DarkBronzeDE", segs=6)
    # Small stone chimneys on ridge ends
    for t_ in (-0.72, 0.72):
        px_ = rmid[0] + rdir[0] * half_ridge * t_
        pz_ = rmid[1] + rdir[1] * half_ridge * t_
        add_box_world(scene, px_ - 0.42, px_ + 0.42, y_ridge - 1.1, y_ridge + 0.95, pz_ - 0.42, pz_ + 0.42, SAND_O, 2.2, skip_bottom=True)
        add_box_world(scene, px_ - 0.54, px_ + 0.54, y_ridge + 0.95, y_ridge + 1.20, pz_ - 0.54, pz_ + 0.54, TRIM_O, 2.2, skip_bottom=True)

    # Facade ornament: arched main-floor windows + upper rectangular windows + stone pilasters on all 16 edges
    def is_main_face(i):
        # NW (Friedrichsplatz) long face e8 + adjacent, and SW long face e14, and long sides e2 (south-east)
        return i in (2, 8, 14)
    for i in range(n_ott):
        p0 = ott_poly[i]; p1 = ott_poly[(i + 1) % n_ott]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 3.6:
            continue
        Fe = Frame(p0[0], p0[1], dx, dz)
        nb = max(2, min(8, int(round(L / 4.4))))
        for kb in range(nb):
            uc = (kb + 0.5) * L / nb
            # Ground-floor small basement arch windows
            Fe.arch_window(scene, uc, 1.35, y_gfloor - 1.75, y_plinth + 0.15, y_gfloor - 0.92, y_gfloor - 0.42,
                           wall_mat="travertine_shell_de", frame_mat="WhiteFrameDE", trim_mat=SAND_O, recess=0.14,
                           mullions=1, transoms=0, segs=4, radial=False, keystone=False, arch_trim=False, sill_mat=SAND_O, trim_back=False,
                           simple_frame=not is_main_face(i))
            # Tall arched piano nobile window
            w_main = 2.75 if is_main_face(i) else 2.35
            Fe.arch_window(scene, uc, w_main, y_gfloor + 0.95, y_gfloor + 0.72, y_gfloor + 4.55, y_gfloor + 4.55 + w_main * 0.5,
                           wall_mat=WALL_O, frame_mat="WhiteFrameDE", trim_mat=TRIM_O, recess=0.17,
                           mullions=2, transoms=2, segs=6, radial=True, radial_hub=0.38, trim_back=False, sill_mat=TRIM_O,
                           simple_frame=not is_main_face(i))
            # Upper storey rectangular windows
            Fe.plain_window(scene, uc, w_main * 0.78, y_gfloor + 7.15, y_eave - 0.85, wall_mat=WALL_O, frame_mat="WhiteFrameDE",
                            trim_mat=TRIM_O, recess=0.15, mullions=1, transoms=1, pediment=False, simple_frame=not is_main_face(i))
        # stone pilaster strips between bays
        for k in range(nb + 1):
            u = L * k / float(nb)
            Fe.box(scene, max(-0.25, u - 0.33), min(L + 0.25, u + 0.33), y_gfloor, y_eave - 0.62, -0.04, 0.20, TRIM_O, 2.2, True)

    # Central projecting sandstone gable portico on NW / Friedrichsplatz-facing long facade (e8 line)
    e8a = (6759.3, -6771.2); e8b = (6755.9, -6786.3)
    Fp = Frame(e8a[0], e8a[1], e8b[0] - e8a[0], e8b[1] - e8a[1], nx=-0.97, nz=0.23)
    Lo = math.hypot(e8b[0] - e8a[0], e8b[1] - e8a[1])  # 15.5m
    p_u0, p_u1 = 0.5 * Lo - 4.4, 0.5 * Lo + 4.4
    port_o0, port_o1 = 0.0, 1.95
    port_y0 = y_plinth + 0.05
    port_y1 = y_gfloor + 5.95
    # Portico platform + steps
    Fp.box(scene, p_u0 - 0.5, p_u1 + 0.5, y_skirt, port_y0 + 1.15, port_o0 - 0.1, port_o1 + 1.55, SAND_O, 2.8, False)
    Fp.box(scene, p_u0 - 0.62, p_u1 + 0.62, port_y0 + 0.95, port_y0 + 1.18, port_o0 - 0.1, port_o1 + 1.68, TRIM_O, 2.4, True)
    Fp.steps(scene, (p_u1 - p_u0) * 0.5 + 0.32, port_o1 + 1.62, 3, tread=0.48, rise=0.21, y_top=port_y0 + 0.96, mat_top=TRIM_O, mat_riser=SAND_O, skirt_bot=y_skirt, cheek=False)
    # 4 monumental thick sandstone columns with stepped bases, torus moldings and capitals
    col_us_p = [p_u0 + 0.95, p_u0 + 3.05, p_u1 - 3.05, p_u1 - 0.95]
    col_o_p = port_o1 - 0.35
    cy0 = port_y0 + 1.18
    cy1 = port_y1
    for uc in col_us_p:
        Fp.box(scene, uc - 0.80, uc + 0.80, cy0, cy0 + 0.34, col_o_p - 0.80, col_o_p + 0.80, SAND_O, 2.2, True)
        Fp.cyl(scene, uc, col_o_p, cy0 + 0.34, cy0 + 0.62, 0.66, TRIM_O, segs=14, uv_scale=2.0)
        Fp.box(scene, uc - 0.62, uc + 0.62, cy0 + 0.62, cy0 + 0.74, col_o_p - 0.62, col_o_p + 0.62, "StoneCorniceLightDE", 2.0, True)
        Fp.cyl(scene, uc, col_o_p, cy0 + 0.74, cy1 - 0.86, 0.56, SAND_O, segs=16, uv_scale=2.2)
        # subtle vertical fluting shadow ribs around the shaft front
        for a_fl in (-0.55, 0.0, 0.55):
            fx = 0.56 * math.sin(a_fl) + 0.01 * (1 if a_fl >= 0 else -1) * (1 if a_fl != 0 else 0)
            f_o = 0.56 * math.cos(a_fl)
            Fp.box(scene, uc + fx - 0.035, uc + fx + 0.035, cy0 + 0.86, cy1 - 0.96, col_o_p + f_o - 0.02, col_o_p + f_o + 0.035, "SandstoneWarmDE", 1.5, True)
        Fp.cyl(scene, uc, col_o_p, cy1 - 0.86, cy1 - 0.66, 0.66, "StoneCorniceLightDE", segs=14, uv_scale=1.8)
        epx, _, epz = Fp.pt(uc, col_o_p, 0.0)[0], 0.0, Fp.pt(uc, col_o_p, 0.0)[2]
        add_cone_world(scene, epx, epz, cy1 - 0.66, cy1 - 0.34, 0.60, 0.80, TRIM_O, segs=14, uv_scale=1.8, cap_top=False)
        Fp.box(scene, uc - 0.82, uc + 0.82, cy1 - 0.34, cy1, col_o_p - 0.82, col_o_p + 0.82, TRIM_O, 2.2, True)
    # Portico entablature + bold triangular pediment
    Fp.box(scene, p_u0 - 0.45, p_u1 + 0.45, cy1, cy1 + 0.42, port_o0 - 0.35, col_o_p + 0.78, TRIM_O, 2.8, True)
    Fp.box(scene, p_u0 - 0.55, p_u1 + 0.55, cy1 + 0.42, cy1 + 1.42, port_o0 - 0.45, col_o_p + 0.95, "StoneCorniceLightDE", 2.8, True)
    Fp.box(scene, p_u0 - 0.85, p_u1 + 0.85, cy1 + 1.42, cy1 + 1.74, port_o0 - 0.70, col_o_p + 1.26, TRIM_O, 2.8, True)
    Fp.prism(scene, p_u0 - 0.55, p_u1 + 0.55, port_o0 - 0.45, col_o_p + 1.02, cy1 + 1.74, cy1 + 4.35, SAND_O, 2.8)
    # Recessed tympanum + circular oculus emblem
    um_p = 0.5 * (p_u0 + p_u1)
    pA = Fp.pt(p_u0 + 0.6, col_o_p + 1.04, cy1 + 1.82)
    pB = Fp.pt(p_u1 - 0.6, col_o_p + 1.04, cy1 + 1.82)
    pC = Fp.pt(um_p, col_o_p + 1.04, cy1 + 4.02)
    add_tri_world(scene, pA, pB, pC, "TravertineCreamDE", (Fp.nx, 0.0, Fp.nz), 3.4)
    # sandstone corner acroteria urns
    Fp.urn(scene, p_u0 - 0.35, col_o_p + 0.8, cy1 + 1.74, scale=0.85, mat=SAND_O)
    Fp.urn(scene, p_u1 + 0.35, col_o_p + 0.8, cy1 + 1.74, scale=0.85, mat=SAND_O)
    Fp.urn(scene, um_p, col_o_p + 0.8, cy1 + 4.15, scale=1.0, mat=SAND_O)
    # "OTTONEUM" sign tightened on the frieze band outer face (architrave to cornice)
    # Three projecting bronze letters backing plate + crisp sign quad seated flush on the frieze
    Fp.box(scene, um_p - 3.1, um_p + 3.1, cy1 + 0.56, cy1 + 1.30, col_o_p + 0.93, col_o_p + 1.00, "StoneCorniceLightDE", 2.0, True)
    spx, spy, spz = Fp.pt(um_p, col_o_p + 1.006, cy1 + 0.93)
    add_shop_fascia(scene, spx, spy, spz, Fp.nx, Fp.nz, 5.85, 0.62, "SignOttoneumDE", depth=0.09)

    # Collision/mask
    scene.register_collision_box("ottoneum", "building", ocx, ocz, max(oxs) - min(oxs), max(ozs) - min(ozs), 0.0, 152.4, 22.0, footprint_xz=ott_poly)

    # 2. Kulturhaus Dock 4 (clean single low-rise cultural center at south Karlsaue rim 6728,-6874)
    kd_poly = [(6730.0, -6892.0), (6750.0, -6884.0), (6740.0, -6854.0), (6722.0, -6860.0)]
    b_kd = scene.add_building(
        kd_poly, floors=3, floor_h=3.2, roof="flat",
        roof_mat="RoofDarkMembraneDE", wall_mat="brick_sand_de",
        plinth_h=0.8, mask=False, collider=True, name="kulturhaus_dock4",
    )
    for fk in list(b_kd.faces.keys()):
        try:
            L = float(b_kd.faces[fk].get("L", 0.0))
        except Exception:
            continue
        if L >= 5.0:
            b_kd.add_window_grid(fk, floors=3, bays=max(2, int(round(L / 4.0))), style="casement_de", recess=0.14, frame_mat="DarkMetalFrameDE")
    b_kd.flush_faces()
    add_flat_roof_hvac(scene, 6726.0, 6744.0, -6884.0, -6864.0, b_kd.eave_y, seed=6041, n_units=1)

    # 3. Matched south-east / east LoD2 blocks (group glb4_se)
    kept = [b for b in get_unique_non_hero(gt) if _grp_of(b) == "glb4_se"]
    for bi, b in enumerate(kept):
        bh = add_safe_lod2(scene, b, gt["bbox"], idx=bi + 50)
        if bh is None:
            continue
    sanitize_collisions(scene)

    out_glb = os.path.join(LANDMARKS_DIR, "ks006_ottoneum_south_east.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks006_ottoneum_south_east_manifest.json")
    ok, rep = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB4 ottoneum_se] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} errors={rep['errors'][:5]}")
    return {"scene": scene, "rep": rep, "glb": out_glb, "id": "ks006_ottoneum_south_east", "name": "KS-006 Ottoneum, Kulturhaus Dock 4 & SE Blocks"}


# ==============================================================================
# Bespoke Hero: AOK + St. Elisabeth Kirche + NW/North perimeter -> GLB 5
# ==============================================================================

def build_obere_koenigsstr_nord(gt):
    scene = MapScene("ks006_obere_koenigsstr_nord", tiles=TILES, anchor_xz=(6585.0, -6640.0), radius=300.0)
    register_custom_materials(scene)

    # 1. Bespoke AOK Kassel (modern pale travertine & ribbon-glazed office block)
    aok_b = next(b for b in gt["buildings"] if b["name"] == "AOK" and b["area_m2"] > 1000)
    aok_poly = ensure_ccw(aok_b["polygon_world"])
    if len(aok_poly) > 3 and math.hypot(aok_poly[0][0] - aok_poly[-1][0], aok_poly[0][1] - aok_poly[-1][1]) < 0.3:
        aok_poly = aok_poly[:-1]
    aok_poly = ensure_ccw(aok_poly)
    Y_AOK_BASE = 157.5
    Y_AOK_PLINTH = 158.55
    Y_AOK_EAVE = 180.85
    FLOOR_H_AOK = 3.15
    # PBR travertine shell-limestone wall shell (envelope 1.6m buried to live terrain) + dark flat roof
    extrude_poly_walls(scene, aok_poly, Y_AOK_BASE - 1.6, Y_AOK_PLINTH, "SandstoneWarmDE", uv_scale=3.0)
    extrude_poly_walls(scene, aok_poly, Y_AOK_PLINTH, Y_AOK_EAVE, "travertine_shell_de", uv_scale=3.2)
    # Steel-blue reflective ribbon glazing band + dark spandrel strips alternating per floor (all 6 upper storeys)
    aok_poly_r = offset_ring_poly(aok_poly, 0.10)
    extrude_poly_walls(scene, aok_poly_r, Y_AOK_PLINTH - 0.25, Y_AOK_PLINTH + 0.22, "StoneCorniceLightDE", uv_scale=3.0)
    extrude_poly_walls(scene, offset_ring_poly(aok_poly, 0.22), Y_AOK_EAVE, Y_AOK_EAVE + 0.42, "TravertineLightDE", uv_scale=3.0)
    cap_poly_roof(scene, aok_poly_r, Y_AOK_EAVE + 0.02, "RoofDarkMembraneDE", uv_scale=4.0)
    aok_n = len(aok_poly)
    aok_face_info = []
    for i in range(aok_n):
        p0 = aok_poly[i]; p1 = aok_poly[(i + 1) % aok_n]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 4.0:
            continue
        Fe = Frame(p0[0], p0[1], dx, dz)
        aok_face_info.append((L, i, Fe))
        # horizontal pale travertine spandrel bands projecting 0.24m between floors + base & attic bands
        for flr in range(0, 7):
            y_sp = Y_AOK_PLINTH + flr * FLOOR_H_AOK
            if flr == 0:
                continue
            th = 0.30 if flr < 6 else 0.42
            Fe.box(scene, -0.05, L + 0.05, y_sp - th, y_sp + th, -0.05, 0.30, "TravertineLightDE", 3.0, True)
        # continuous recessed dark-bronze ribbon window glazing per floor with slim vertical bronze mullions
        nb_a = max(2, min(11, int(round(L / 5.2))))
        bay_w_a = L / float(nb_a)
        for flr in range(0, 6):
            yg0 = Y_AOK_PLINTH + flr * FLOOR_H_AOK + 0.48
            yg1 = Y_AOK_PLINTH + (flr + 1) * FLOOR_H_AOK - 0.36
            if flr == 0:
                # ground floor: taller lobby glazing with entrance
                yg0 = Y_AOK_PLINTH + 0.42
                yg1 = Y_AOK_PLINTH + 3.0
            # dark spandrel shadow strip above/below glass (recessed reveal read)
            Fe.box(scene, 0.25, L - 0.25, yg0 - 0.14, yg0, 0.0, 0.14, "BronzeGlazingDE", 2.0, True)
            Fe.box(scene, 0.25, L - 0.25, yg1, yg1 + 0.14, 0.0, 0.14, "BronzeGlazingDE", 2.0, True)
            # glazed ribbon panels per bay with varied THA7 quadrants / warm interior panels
            for kb in range(nb_a):
                u0b = 0.25 + kb * (L - 0.50) / float(nb_a)
                u1b = 0.25 + (kb + 1) * (L - 0.50) / float(nb_a)
                hs = (kb * 31 + flr * 17 + i * 7) % 100
                v_mat = "THA7WindowAtlasDE"
                v_quad = hs % 4
                v_rect = ((0.05, 0.50, 0.45, 0.98), (0.53, 0.50, 0.95, 0.98),
                          (0.07, 0.54, 0.43, 0.94), (0.57, 0.54, 0.93, 0.94))[v_quad]
                if hs % 19 == 0:
                    v_mat = "GlassWarmLitDE"
                    v_rect = (0.05, 0.50, 0.45, 0.98)
                elif hs % 7 == 0:
                    v_mat = "GlassDarkDE"
                    v_rect = (0.05, 0.50, 0.45, 0.98)
                elif hs % 23 == 0:
                    v_mat = "GlassSheenLightDE"
                    v_rect = (0.05, 0.50, 0.45, 0.98)
                elif hs % 9 == 0:
                    v_mat = "GlassCoolBlueDE"
                    v_rect = (0.05, 0.50, 0.45, 0.98)
                Fe.quad(scene, u0b + 0.03, u1b - 0.03, yg0 + 0.02, yg1 - 0.02, 0.115, v_mat, 2.2, uv_rect=v_rect)
                # slim vertical bronze mullion at bay boundary
            for km in range(nb_a + 1):
                um = 0.25 + km * (L - 0.50) / float(nb_a)
                Fe.box(scene, max(0.02, um - 0.055), min(L - 0.02, um + 0.055), yg0, yg1, 0.0, 0.30, "BronzeGlazingDE", 1.6, True)
                # recessed dark shadow reveal flanking each mullion (adds crisp vertical depth to glazing bays)
                if 0.18 <= um <= L - 0.18:
                    Fe.quad(scene, um - 0.165, um - 0.055, yg0 + 0.03, yg1 - 0.03, 0.119, "GlassDarkDE", 2.0,
                            uv_rect=(0.05, 0.50, 0.45, 0.98))
                    Fe.quad(scene, um + 0.055, um + 0.165, yg0 + 0.03, yg1 - 0.03, 0.119, "GlassDarkDE", 2.0,
                            uv_rect=(0.05, 0.50, 0.45, 0.98))
            # thin central transom per floor
            ytm = 0.5 * (yg0 + yg1)
            Fe.box(scene, 0.25, L - 0.25, ytm - 0.035, ytm + 0.035, 0.08, 0.22, "BronzeGlazingDE", 1.5, True)
        # vertical projecting corner piers + light pilaster strips
        for t_end in (0.0, L):
            u0c = max(-0.20, t_end - 0.40)
            u1c = min(L + 0.20, t_end + 0.40)
            Fe.box(scene, u0c, u1c, Y_AOK_PLINTH - 0.3, Y_AOK_EAVE + 0.30, -0.10, 0.40, "TravertineLightDE", 2.8, True)
        # subtle intermediate pilaster every ~15m
        n_pil = max(1, int(round(L / 15.0)))
        for kp in range(1, n_pil):
            up = L * kp / float(n_pil)
            Fe.box(scene, up - 0.22, up + 0.22, Y_AOK_PLINTH + 0.2, Y_AOK_EAVE - 0.1, -0.04, 0.26, "TravertineCreamDE", 2.4, True)
    # Main entrance portal on the Friedrichsplatz-facing facade (plaza-visible edge, normal roughly toward plaza centre)
    aok_cx_ = sum(ax0 for ax0, _ in aok_poly) / aok_n
    aok_cz_ = sum(az0 for _, az0 in aok_poly) / aok_n
    _plvx, _plvz = 6700.0 - aok_cx_, -6760.0 - aok_cz_
    _plvl = math.hypot(_plvx, _plvz) or 1.0
    _plvx, _plvz = _plvx / _plvl, _plvz / _plvl
    _facing = []
    for (L_, i_, FF_) in aok_face_info:
        _dotp = FF_.nx * _plvx + FF_.nz * _plvz
        if _dotp > 0.55:
            _facing.append((L_, i_, FF_))
    if _facing:
        _facing.sort(key=lambda t: -t[0])
        longest_L, longest_i, Fe_long = _facing[0]
    else:
        aok_face_info.sort(key=lambda t: -t[0])
        longest_L, longest_i, Fe_long = aok_face_info[0]
    # street-side secondary facade = longest of the remaining edges
    _others = [t_ for t_ in sorted(aok_face_info, key=lambda tt: -tt[0]) if t_[1] != longest_i]
    uc_ent = longest_L * 0.5
    y_ent0 = Y_AOK_PLINTH
    Fe_long.box(scene, uc_ent - 4.2, uc_ent + 4.2, y_ent0, y_ent0 + 3.35, 0.0, 0.46, "TravertineLightDE", 2.8, True)
    Fe_long.box(scene, uc_ent - 3.7, uc_ent + 3.7, y_ent0 + 0.08, y_ent0 + 2.95, 0.20, 0.52, "BronzeGlazingDE", 2.2, True)
    for kd_ in (-1.85, 0.0, 1.85):
        Fe_long.box(scene, uc_ent + kd_ - 0.06, uc_ent + kd_ + 0.06, y_ent0 + 0.10, y_ent0 + 2.92, 0.44, 0.60, "GalvSteelDE", 1.6, True)
    Fe_long.box(scene, uc_ent - 4.0, uc_ent + 4.0, y_ent0 + 2.95, y_ent0 + 3.15, 0.44, 0.62, "GalvSteelDE", 1.6, True)
    # enlarged entrance canopy slab projecting 2.9m with deep travertine fascia band
    Fe_long.box(scene, uc_ent - 5.9, uc_ent + 5.9, y_ent0 + 3.30, y_ent0 + 3.78, 0.05, 2.95, "TravertineLightDE", 2.8, True)
    Fe_long.box(scene, uc_ent - 5.9, uc_ent + 5.9, y_ent0 + 3.24, y_ent0 + 3.32, 0.45, 2.85, "BronzeGlazingDE", 2.0, False)
    # slim steel canopy tie-rods back to the facade + recessed warm soffit strip
    for uc_r in (-5.3, 5.3):
        Fe_long.box(scene, uc_ent + uc_r - 0.06, uc_ent + uc_r + 0.06, y_ent0 + 3.78, y_ent0 + 4.55, 0.10, 0.24, "DarkMetalFrameDE", 1.6, True)
    Fe_long.box(scene, uc_ent - 5.2, uc_ent + 5.2, y_ent0 + 3.22, y_ent0 + 3.26, 0.60, 2.70, "GlassWarmLitDE", 2.2, True)
    # enlarged blue AOK sign on canopy fascia front edge
    spx_a, spy_a, spz_a = Fe_long.pt(uc_ent, 2.985, y_ent0 + 3.56)
    add_shop_fascia(scene, spx_a, spy_a, spz_a, Fe_long.nx, Fe_long.nz, 9.4, 1.34, "SignAOKDE", depth=0.18)
    # Rooftop AOK lettering on dark steel frame above the main facade parapet
    amx_r, _, amz_r = Fe_long.pt(uc_ent, 0.42, 0.0)
    Fe_long.box(scene, uc_ent - 4.75, uc_ent + 4.75, Y_AOK_EAVE + 0.86, Y_AOK_EAVE + 2.42, 0.26, 0.42, "DarkMetalFrameDE", 2.0, True)
    add_shop_fascia(scene, amx_r, Y_AOK_EAVE + 1.64, amz_r, Fe_long.nx, Fe_long.nz, 9.0, 1.56, "SignAOKDE", depth=0.26)
    for sx_a in (-4.5, -2.25, 0.0, 2.25, 4.5):
        gx_, _, gz_ = Fe_long.pt(uc_ent + sx_a, 0.16, 0.0)
        add_cyl_world(scene, gx_, gz_, Y_AOK_EAVE + 0.30, Y_AOK_EAVE + 2.48, 0.075, "DarkMetalFrameDE", segs=6)
    # Secondary AOK facade sign on the longest remaining (street-facing) facade
    if _others:
        LLs, iis, FFs = _others[0]
        spx_s, spy_s, spz_s = FFs.pt(LLs * 0.5, 0.34, Y_AOK_EAVE + 1.30)
        add_shop_fascia(scene, spx_s, spy_s, spz_s, FFs.nx, FFs.nz, min(8.4, LLs * 0.42), 1.30, "SignAOKDE", depth=0.18)
        # secondary entrance canopy on that facade too (keeps street side active)
        FFs.box(scene, LLs * 0.5 - 4.6, LLs * 0.5 + 4.6, Y_AOK_PLINTH + 3.30, Y_AOK_PLINTH + 3.72, 0.05, 2.35, "TravertineLightDE", 2.8, True)
        FFs.box(scene, LLs * 0.5 - 3.35, LLs * 0.5 + 3.35, Y_AOK_PLINTH + 0.08, Y_AOK_PLINTH + 2.95, 0.20, 0.50, "BronzeGlazingDE", 2.2, True)
        for kd2_ in (-1.7, 0.0, 1.7):
            FFs.box(scene, LLs * 0.5 + kd2_ - 0.055, LLs * 0.5 + kd2_ + 0.055, Y_AOK_PLINTH + 0.10, Y_AOK_PLINTH + 2.92, 0.44, 0.58, "GalvSteelDE", 1.6, True)
    # Explicit AOK collision + mask (exact footprint)
    axs = [p[0] for p in aok_poly]; azs = [p[1] for p in aok_poly]
    scene.register_collision_box("aok_kassel", "building", sum(axs) / aok_n, sum(azs) / aok_n,
                                 max(axs) - min(axs), max(azs) - min(azs), 0.0, Y_AOK_BASE - 1.0, 22.0, footprint_xz=aok_poly)
    # Rooftop HVAC plant + screened stair bulkhead
    add_flat_roof_hvac(scene, min(axs) + 2.0, max(axs) - 2.0, min(azs) + 2.0, max(azs) - 2.0, Y_AOK_EAVE + 0.46, seed=6051, n_units=4)
    add_box_world(scene, sum(axs) / aok_n - 2.2, sum(axs) / aok_n + 2.2, Y_AOK_EAVE + 0.46, Y_AOK_EAVE + 3.1,
                  sum(azs) / aok_n - 1.8, sum(azs) / aok_n + 1.8, "TravertineCreamDE", 3.0)
    add_box_world(scene, sum(axs) / aok_n - 2.5, sum(axs) / aok_n + 2.5, Y_AOK_EAVE + 3.1, Y_AOK_EAVE + 3.32,
                  sum(azs) / aok_n - 2.1, sum(azs) / aok_n + 2.1, "TravertineLightDE", 3.0)

    # 2. Bespoke St. Elisabeth Kirche (Neo-Gothic red-brick church + tall bell tower & slate spire to 202m ASL)
    el_b = next(b for b in gt["buildings"] if b["name"] == "(1:St. Elisabeth)")
    el_poly = ensure_ccw(el_b["polygon_world"])
    if len(el_poly) > 3 and math.hypot(el_poly[0][0] - el_poly[-1][0], el_poly[0][1] - el_poly[-1][1]) < 0.3:
        el_poly = el_poly[:-1]
    el_poly = ensure_ccw(el_poly)
    b_el = scene.add_building(
        el_poly, floors=3, floor_h=5.2, roof="gable",
        roof_mat="roof_slate_de", wall_mat="brick_red_de",
        plinth_h=1.0, mask=False, collider=True, name="st_elisabeth_nave",
    )
    for fk in list(b_el.faces.keys()):
        try:
            L = float(b_el.faces[fk].get("L", 0.0))
            fr_e = b_el.faces[fk]
        except Exception:
            continue
        if L >= 5.0:
            nb = max(3, min(8, int(round(L / 4.2))))
            # lancet windows: lower + upper (clerestory) on nave faces
            b_el.add_window_grid(fk, floors=3, bays=nb, style="arched", recess=0.24, frame_mat="SandstoneWarmDE")
            ux_e, uz_e = fr_e["ux"], fr_e["uz"]
            nx_e, nz_e = fr_e["nx"], fr_e["nz"]
            yaw_e = math.degrees(math.atan2(uz_e, ux_e))
            vs_proj = -uz_e * nx_e + ux_e * nz_e
            for k_bt in range(nb + 1):
                tb = k_bt / float(nb)
                bx_p = fr_e["p0"][0] + ux_e * L * tb + nx_e * 0.42
                bz_p = fr_e["p0"][1] + uz_e * L * tb + nz_e * 0.42
                # brick buttress with stepped sandstone plinth, sloped stone weatherings and gablet cap
                add_oriented_box(scene, bx_p, bz_p, yaw_e, -0.34, 0.34, b_el.plinth_top_y, b_el.eave_y - 0.25,
                                 -0.16 if vs_proj > 0 else -0.52, 0.52 if vs_proj > 0 else 0.16, "brick_red_de", 2.5, skip_bottom=True)
                add_oriented_box(scene, bx_p, bz_p, yaw_e, -0.42, 0.42, b_el.plinth_top_y, b_el.plinth_top_y + 1.05,
                                 -0.12 if vs_proj > 0 else -0.68, 0.68 if vs_proj > 0 else 0.12, "SandstoneWarmDE", 2.5, skip_bottom=True)
                add_oriented_box(scene, bx_p, bz_p, yaw_e, -0.40, 0.40, b_el.eave_y - 0.25, b_el.eave_y + 0.25,
                                 -0.12 if vs_proj > 0 else -0.60, 0.60 if vs_proj > 0 else 0.12, "SandstoneWarmDE", 2.5)
                # sandstone mid-height string-course block on each buttress
                add_oriented_box(scene, bx_p, bz_p, yaw_e, -0.38, 0.38, b_el.plinth_top_y + 5.15, b_el.plinth_top_y + 5.45,
                                 -0.14 if vs_proj > 0 else -0.60, 0.60 if vs_proj > 0 else 0.14, "SandstoneWarmDE", 2.3, skip_bottom=True)
    b_el.flush_faces()
    # Sandstone plinth string course + eaves band around nave
    el_ring_lo = offset_ring_poly(el_poly, 0.06)
    extrude_poly_walls(scene, el_ring_lo, b_el.plinth_top_y - 0.18, b_el.plinth_top_y + 0.16, "SandstoneWarmDE", uv_scale=2.8)
    extrude_poly_walls(scene, offset_ring_poly(el_poly, 0.12), b_el.eave_y - 0.22, b_el.eave_y + 0.12, "SandstoneWarmDE", uv_scale=2.8)
    # Gable-end stone portal on SE facing nave end (toward Friedrichsplatz) + gable stone cross & rose oculus
    # Pick nave polygon edge facing SE/SW plaza route (longest edge not on tower corner)
    best_e = None
    for i in range(len(el_poly)):
        p0e = el_poly[i]; p1e = el_poly[(i + 1) % len(el_poly)]
        dxe, dze = p1e[0] - p0e[0], p1e[1] - p0e[1]
        Le = math.hypot(dxe, dze)
        if Le < 5.0:
            continue
        Fe_el = Frame(p0e[0], p0e[1], dxe, dze)
        midx, midz = 0.5 * (p0e[0] + p1e[0]), 0.5 * (p0e[1] + p1e[1])
        # score: facing plaza direction (NE/E towards 6620,-6655)
        dot_n = (Fe_el.nx * (6625.0 - midx) + Fe_el.nz * (-6665.0 - midz))
        if best_e is None or dot_n > best_e[0]:
            best_e = (dot_n, i, Le, Fe_el)
    if best_e is not None:
        _, i_be, L_be, Fe_be = best_e
        um_be = 0.5 * L_be
        yg_ = b_el.plinth_top_y
        #砂岩 pointed-arch portal surround (projecting voussoir blocks) + dark timber double door
        Fe_be.box(scene, um_be - 1.55, um_be + 1.55, yg_ + 0.02, yg_ + 3.6, 0.0, 0.38, "SandstoneWarmDE", 2.6, True)
        Fe_be.box(scene, um_be - 1.15, um_be + 1.15, yg_ + 0.05, yg_ + 3.05, 0.22, 0.46, "DarkBronzeDE", 2.2, True)
        # pointed arch head formed by tilted stone blocks + dark tympanum
        Fe_be.box(scene, um_be - 1.85, um_be - 1.25, yg_ + 3.35, yg_ + 4.15, 0.0, 0.44, "SandstoneWarmDE", 2.4, True)
        Fe_be.box(scene, um_be + 1.25, um_be + 1.85, yg_ + 3.35, yg_ + 4.15, 0.0, 0.44, "SandstoneWarmDE", 2.4, True)
        Fe_be.box(scene, um_be - 1.55, um_be + 1.55, yg_ + 4.05, yg_ + 4.55, 0.0, 0.46, "SandstoneWarmDE", 2.4, True)
        Fe_be.box(scene, um_be - 0.75, um_be + 0.75, yg_ + 4.42, yg_ + 5.05, 0.0, 0.48, "SandstoneWarmDE", 2.4, True)
        Fe_be.box(scene, um_be - 0.30, um_be + 0.30, yg_ + 4.95, yg_ + 5.60, 0.0, 0.50, "SandstoneWarmDE", 2.4, True)
        Fe_be.box(scene, um_be - 0.035, um_be + 0.035, yg_ + 0.06, yg_ + 3.02, 0.42, 0.50, "DarkBronzeDE", 1.5, True)
        # sandstone gable crosses on the two gable ends (apex at eave_y + roof rise ~2.6?)
        gable_h = 3.1
        for g_i, g_edge in ((i_be, Fe_be),):
            apx, _, apz = g_edge.pt(um_be, 0.22, 0.0)
            y_apx = b_el.eave_y + gable_h
            add_box_world(scene, apx - 0.14, apx + 0.14, y_apx - 0.20, y_apx + 3.4, apz - 0.14, apz + 0.14, "SandstoneWarmDE", 2.2)
            add_box_world(scene, apx - 0.14, apx + 0.14, y_apx + 2.45, y_apx + 2.85, apz - 0.14, apz + 0.14, "SandstoneWarmDE", 2.2)
            add_box_world(scene, apx - 0.95, apx + 0.95, y_apx + 2.48, y_apx + 2.82, apz - 0.14, apz + 0.14, "SandstoneWarmDE", 2.2)
            # circular rose oculus in the gable field
            add_cyl_world(scene, apx - Fe_be.ux * 0.0, apz, y_apx - 1.65, y_apx - 0.45, 0.72, "DarkBronzeDE", segs=10)
            add_cyl_world(scene, apx, apz, y_apx - 1.72, y_apx - 1.58, 0.88, "SandstoneWarmDE", segs=10)

    # Tall brick bell tower + octagonal slate spire at SE corner (6607.5, -6639.0), top ~202.2m ASL
    tw_cx, tw_cz = 6607.5, -6639.5
    tw_half = 3.5
    y_tw_base = 160.0
    y_tw_belfry = 188.2
    y_tw_mid = 174.6
    add_box_world(scene, tw_cx - tw_half, tw_cx + tw_half, y_tw_base, y_tw_belfry, tw_cz - tw_half, tw_cz + tw_half, "brick_red_de", 3.2)
    # Horizontal sandstone string courses dividing the brick shaft into stages
    for y_sc_t, th_t in ((164.4, 0.24), (170.2, 0.26), (y_tw_mid, 0.34), (180.2, 0.34), (y_tw_belfry - 1.2, 0.30)):
        add_box_world(scene, tw_cx - tw_half - 0.16, tw_cx + tw_half + 0.16, y_sc_t - th_t * 0.5, y_sc_t + th_t * 0.5,
                      tw_cz - tw_half - 0.16, tw_cz + tw_half + 0.16, "SandstoneWarmDE", 2.6)
    # Brick corner buttresses with stepped sandstone weatherings (lower & mid stages)
    for sx in (-1, 1):
        for sz in (-1, 1):
            bx_t = tw_cx + sx * tw_half
            bz_t = tw_cz + sz * tw_half
            add_box_world(scene, bx_t - 0.62, bx_t + 0.62, y_tw_base, 173.0,
                          bz_t - 0.62, bz_t + 0.62, "brick_red_de", 2.6)
            add_box_world(scene, bx_t - 0.72, bx_t + 0.72, y_tw_base, y_tw_base + 5.2,
                          bz_t - 0.72, bz_t + 0.72, "SandstoneWarmDE", 2.6)
            # sloped stone weathering offsets at 3 heights
            for (yw, hw_, ext) in ((165.2, 0.5, 0.12), (170.6, 0.55, 0.06), (173.0, 0.65, -0.02)):
                add_box_world(scene, bx_t - 0.62 - ext, bx_t + 0.62 + ext, yw, yw + hw_,
                              bz_t - 0.62 - ext, bz_t + 0.62 + ext, "SandstoneWarmDE", 2.5)
            # upper corner pinnacle buttress strips to belfry
            add_box_world(scene, bx_t - 0.52, bx_t + 0.52, 173.0, y_tw_belfry + 0.25,
                          bz_t - 0.52, bz_t + 0.52, "SandstoneWarmDE", 2.5)
    # Stone cornice + belfry paired lancet openings on 4 faces
    add_box_world(scene, tw_cx - tw_half - 0.55, tw_cx + tw_half + 0.55, y_tw_belfry - 0.5, y_tw_belfry + 0.3,
                  tw_cz - tw_half - 0.55, tw_cz + tw_half + 0.55, "SandstoneWarmDE", 2.5)
    add_box_world(scene, tw_cx - tw_half - 0.85, tw_cx + tw_half + 0.85, y_tw_belfry + 0.30, y_tw_belfry + 0.62,
                  tw_cz - tw_half - 0.85, tw_cz + tw_half + 0.85, "StoneCorniceLightDE", 2.5)
    # Tower window bays on all 4 faces (pointed lancet pairs w/ sandstone surrounds at 3 stages + belfry)
    for ang_i, (a0, a1) in enumerate([
        ((tw_cx - tw_half, tw_cz + tw_half), (tw_cx + tw_half, tw_cz + tw_half)),
        ((tw_cx + tw_half, tw_cz - tw_half), (tw_cx - tw_half, tw_cz - tw_half)),
        ((tw_cx + tw_half, tw_cz + tw_half), (tw_cx + tw_half, tw_cz - tw_half)),
        ((tw_cx - tw_half, tw_cz - tw_half), (tw_cx - tw_half, tw_cz + tw_half)),
    ]):
        # stage 1 (lower, 163.6..170.6) & stage 2 (174.8..181.2)
        add_window_wall_bays(scene, a0[0], a0[1], a1[0], a1[1], 164.1, 6.3, 2, "brick_red_de", frame_mat="SandstoneWarmDE", recess=0.34, win_h_frac=0.62, win_w_frac=0.30)
        if ang_i != 0:
            add_window_wall_bays(scene, a0[0], a0[1], a1[0], a1[1], 172.4, 6.0, 2, "brick_red_de", frame_mat="SandstoneWarmDE", recess=0.34, win_h_frac=0.62, win_w_frac=0.30)
        # Deep shadowed dark-stone belfry openings with pointed stone heads + louver slats
        add_window_wall_bays(scene, a0[0], a0[1], a1[0], a1[1], 180.1, 7.2, 2, "brick_red_de", frame_mat="SandstoneWarmDE", recess=0.44, win_h_frac=0.72, win_w_frac=0.34)
        d_xe, d_ze = a1[0] - a0[0], a1[1] - a0[1]
        L_e = math.hypot(d_xe, d_ze) or 1.0
        uxe, uze = d_xe / L_e, d_ze / L_e
        nxe, nze = uze, -uxe
        if nxe * (0.5 * (a0[0] + a1[0]) - tw_cx) + nze * (0.5 * (a0[1] + a1[1]) - tw_cz) < 0:
            nxe, nze = -nxe, -nze
        for k_lv in range(2):
            mx_e = 0.5 * (a0[0] + a1[0]) + nxe * 0.06
            mz_e = 0.5 * (a0[1] + a1[1]) + nze * 0.06
            lu0 = -0.48 + k_lv * 1.04
            for sl in range(4):
                sy_l = 181.4 + sl * 0.66
                pL = (mx_e + uxe * lu0 + nxe * 0.08, sy_l, mz_e + uze * lu0 + nze * 0.08)
                pR = (mx_e + uxe * (lu0 + 0.78) + nxe * 0.08, sy_l, mz_e + uze * (lu0 + 0.78) + nze * 0.08)
                add_quad_world(scene, (pL[0], sy_l + 0.16, pL[2]), (pR[0], sy_l + 0.16, pR[2]),
                               (pR[0], sy_l + 0.16, pR[2]), (pL[0], sy_l, pL[2]),
                               "DarkBronzeDE", uv_scale=1.5, expected_n=(nxe, 0.0, nze)) if False else None
                add_box_world(scene, min(pL[0], pR[0]) - (0.0 if abs(nxe) < 0.5 else 0.05), max(pL[0], pR[0]) + (0.0 if abs(nxe) < 0.5 else 0.05),
                              sy_l, sy_l + 0.16, min(pL[2], pR[2]) - (0.05 if abs(nxe) < 0.5 else 0.0), max(pL[2], pR[2]) + (0.05 if abs(nxe) < 0.5 else 0.0),
                              "DarkBronzeDE", 1.5) if False else None
                add_quad_world(scene, (pL[0], sy_l, pL[2]), (pR[0], sy_l, pR[2]),
                               (pR[0], sy_l + 0.16, pR[2]), (pL[0], sy_l + 0.16, pL[2]),
                               "DarkBronzeDE", uv_scale=1.5, expected_n=(nxe, 0.0, nze))
            # pointed sandstone gablet above each belfry opening
            gx_ = mx_e + uxe * (lu0 + 0.39) + nxe * 0.10
            gz_ = mz_e + uze * (lu0 + 0.39) + nze * 0.10
            add_box_world(scene, gx_ - (0.66 if abs(nxe) < 0.5 else 0.12), gx_ + (0.66 if abs(nxe) < 0.5 else 0.12),
                          188.0, 188.55, gz_ - (0.12 if abs(nxe) < 0.5 else 0.66), gz_ + (0.12 if abs(nxe) < 0.5 else 0.66),
                          "SandstoneWarmDE", 2.0)
            add_box_world(scene, gx_ - (0.34 if abs(nxe) < 0.5 else 0.12), gx_ + (0.34 if abs(nxe) < 0.5 else 0.12),
                          188.55, 189.35, gz_ - (0.12 if abs(nxe) < 0.5 else 0.34), gz_ + (0.12 if abs(nxe) < 0.5 else 0.34),
                          "SandstoneWarmDE", 2.0)
    # 4 corner turrets with sandstone shafts, mini slate spires & finial balls
    for sx in (-1, 1):
        for sz in (-1, 1):
            px_c = tw_cx + sx * (tw_half + 0.28)
            pz_c = tw_cz + sz * (tw_half + 0.28)
            add_cyl_world(scene, px_c, pz_c, y_tw_belfry + 0.2, y_tw_belfry + 1.4, 0.72, "SandstoneWarmDE", segs=8)
            add_cyl_world(scene, px_c, pz_c, y_tw_belfry + 1.4, y_tw_belfry + 4.2, 0.52, "SandstoneWarmDE", segs=8)
            add_cone_world(scene, px_c, pz_c, y_tw_belfry + 4.2, y_tw_belfry + 8.6, 0.62, 0.06, "roof_slate_de", segs=8)
            add_cyl_world(scene, px_c, pz_c, y_tw_belfry + 8.6, y_tw_belfry + 9.6, 0.045, "DarkBronzeDE", segs=6)
    # Octagonal brick belfry drum with 8 tall louvered openings + octagonal slate spire to 202.4m ASL + cross finial
    add_cyl_world(scene, tw_cx, tw_cz, y_tw_belfry + 0.3, y_tw_belfry + 3.0, 2.90, "brick_red_de", segs=8)
    add_cyl_world(scene, tw_cx, tw_cz, y_tw_belfry + 2.95, y_tw_belfry + 3.35, 3.25, "SandstoneWarmDE", segs=8)
    for kd_ in range(8):
        ang_d = math.radians(22.5 + 45.0 * kd_)
        ddx, ddz = math.cos(ang_d), math.sin(ang_d)
        pxx = tw_cx + ddx * 2.72; pzz = tw_cz + ddz * 2.72
        add_quad_world(scene, (pxx - (-ddz) * 0.55, y_tw_belfry + 0.9, pzz - ddx * 0.55),
                       (pxx + (-ddz) * 0.55, y_tw_belfry + 0.9, pzz + ddx * 0.55),
                       (pxx + (-ddz) * 0.55, y_tw_belfry + 2.5, pzz + ddx * 0.55),
                       (pxx - (-ddz) * 0.55, y_tw_belfry + 2.5, pzz - ddx * 0.55),
                       "DarkBronzeDE", uv_scale=1.5, expected_n=(ddx, 0.0, ddz))
    add_cone_world(scene, tw_cx, tw_cz, y_tw_belfry + 3.35, 202.2, 3.12, 0.06, "roof_slate_de", segs=8, uv_scale=2.5)
    add_cyl_world(scene, tw_cx, tw_cz, 202.2, 203.3, 0.07, "DarkBronzeDE", segs=6)
    add_box_world(scene, tw_cx - 0.055, tw_cx + 0.055, 203.1, 204.3, tw_cz - 0.055, tw_cz + 0.055, "DarkBronzeDE", 1.5)
    add_box_world(scene, tw_cx - 0.44, tw_cx + 0.44, 203.72, 203.84, tw_cz - 0.055, tw_cz + 0.055, "DarkBronzeDE", 1.5)
    # Explicit tower collision + mask
    tw_poly = [(tw_cx - tw_half, tw_cz - tw_half), (tw_cx + tw_half, tw_cz - tw_half),
               (tw_cx + tw_half, tw_cz + tw_half), (tw_cx - tw_half, tw_cz + tw_half)]
    scene.register_collision_box("st_elisabeth_tower", "building", tw_cx, tw_cz, 7.6, 7.6, 0.0, 160.0, 44.5, footprint_xz=tw_poly)

    # 3. Matched north-west / north perimeter LoD2 blocks (group glb5_nw)
    kept = [b for b in get_unique_non_hero(gt) if _grp_of(b) == "glb5_nw"]
    for bi, b in enumerate(kept):
        bh = add_safe_lod2(scene, b, gt["bbox"], idx=bi + 70)
        if bh is None:
            continue
    sanitize_collisions(scene)

    out_glb = os.path.join(LANDMARKS_DIR, "ks006_obere_koenigsstr_nord.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks006_obere_koenigsstr_nord_manifest.json")
    ok, rep = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB5 nw_nord] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} errors={rep['errors'][:5]}")
    return {"scene": scene, "rep": rep, "glb": out_glb, "id": "ks006_obere_koenigsstr_nord", "name": "KS-006 AOK, St. Elisabeth & North-West Perimeter"}


# ==============================================================================
# Main
# ==============================================================================

def main():
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    os.makedirs(LANDMARKS_DIR, exist_ok=True)
    gt = kbk.load_sector_gt(SECTOR_ID)

    results = []
    print("\n=== GLB 1: Friedrichsplatz Promenade ===", flush=True)
    results.append(build_plaza_promenade())
    print("\n=== GLB 2: Fridericianum & Zwehrenturm ===", flush=True)
    results.append(build_fridericianum_zwehrenturm(gt))
    print("\n=== GLB 3: Staatstheater & Documenta-Halle ===", flush=True)
    results.append(build_staatstheater_documentahalle(gt))
    print("\n=== GLB 4: Ottoneum & SE Blocks ===", flush=True)
    results.append(build_ottoneum_south_east(gt))
    print("\n=== GLB 5: AOK, St. Elisabeth & NW Blocks ===", flush=True)
    results.append(build_obere_koenigsstr_nord(gt))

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
    print("\n=== KS-006 REGISTRATION ===")
    print("registered OK:", reg.get("registered", reg.get("ok", "?")))
    print("entries count:", len(reg.get("entries", [])), "supersedes:", SUPERSEDES)
    for e in reg.get("entries", []):
        if "tree_" not in str(e.get("glb", "")) and "_tree_" not in str(e.get("id", "")):
            print(f"  {e['id']}: glb={e['glb']} masks={len(e.get('masks', []))}")
    print("All mapkit builds ok:", all(r["rep"].get("passed", False) for r in results))


if __name__ == "__main__":
    main()
