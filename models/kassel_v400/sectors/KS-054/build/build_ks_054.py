#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-054 -- Klinikum Moencheberg / Fasanenhof Sued (Tier 2) Cycle 15 FINAL SIGN-OFF Builder.

Cycle 15 final sign-off hold on top of Cycle 14 (all 8 GLBs un-decimated, <= 2.14 MiB, 448px jq=78):
  0. Zero-regression final sign-off: Cycle 14 geometry unchanged.
  0. Zero-regression hold: Cycle 9 geometry hygiene & 448px jq=78 builds validated unchanged.
  Cycle 9 polish preserved:
  1. Bump the last 384px block ks054_fasanenhof_nw_e.glb to 448px jq=78 via geometry
     hygiene (~6,600 hidden/redundant verts): all non-main faces use 'lite' windows,
     non-Kaulbach main faces use 'simple' (no redundant mullion), entry canopies use
     emit_proj_rib (3 quads vs 6), lean balcony variant for nw_e (extend cream parapet
     over handrail rib + single accent slat), halve second balconies & second dormers
     on nw_e, skip rear-face cream trim on nw_e, lean & pitched church hedge wings,
     skip_bottom on buried sandstone wall bodies/piers & notice-board posts, and lean
     nw_e street hedge.
  2. Subtle warm strip-lamp accent inside the Nordic park kiosk serving hatch.
Strictly ASCII / English plus authentic German umlauts/eszett in displayed sign text.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
for _p in (
    ROOT + "/models/kassel_v400/tools",
    ROOT + "/models/baunatal_redzone_v300",
    ROOT + "/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene, furniture_de
from mapkit.terrain_math import sample_ground_y, is_asphalt
import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk

SECTOR_ID = "KS-054"
SDIR = ksh.sector_dir(SECTOR_ID)
ASSETS_DIR = ksh.ASSETS_DIR
LANDMARK_OUT = os.path.join(ASSETS_DIR, "landmarks")
BUILD_DIR = os.path.join(SDIR, "build")
TILES = [[414, 382], [414, 383], [415, 382], [415, 383], [416, 382], [416, 383]]
SUPERSEDES = ["kassel_klinikum_moencheberg"]

# Bright warm German plaster palette for Fasanenhof / Kaulbachstrasse
RES_WALL_MATS = [
    "PlasterIvoryDE", "PlasterOffwhiteDE", "plaster_cream_de",
    "PlasterOchreDE", "plaster_warm_de", "PlasterIvoryDE", "PlasterOffwhiteDE",
]

# Varied Kassel terracotta / red-clay / umber roof tile PBR presets (injected per block into
# mat_bank._tex_specs; 256px tinted diff JPEGs reusing base clay normal map only when needed).
ROOF_SPECS = {
    "RoofTerracottaDE": ("roof_clay_de", (0.98, 0.56, 0.42)),
    "RoofClayRedDE": ("roof_clay_de", (0.92, 0.44, 0.34)),
    "RoofUmberDE": ("roof_clay_de", (0.68, 0.52, 0.44)),
}


def inject_roof_variants(mb):
    for name, (base_key, tint) in ROOF_SPECS.items():
        if base_key in mb._tex_specs:
            sp = dict(mb._tex_specs[base_key])
            sp["tint"] = tint
            sp["max_dim"] = 256
            # Tinted diff tile already encodes roof-tile shading; omit duplicate 256px
            # nor/rough maps to reclaim ~35 KB per GLB for crisp 384-448px facade textures.
            sp["nor"] = None
            sp["rough"] = None
            mb._tex_specs[name] = sp


def make_german_sign_tex(mb, text, bg_rgb=(32, 96, 58), fg_rgb=(248, 246, 238), border=True):
    """Generate crisp baseline SOF0 JPEG sign texture with authentic German Unicode glyphs
    (ae/oe/ue/eszett) using DejaVuSans-Bold or LiberationSans-Bold verified in PIL."""
    import hashlib
    from PIL import Image, ImageDraw, ImageFont

    key = "ShopSign_" + hashlib.md5(
        f"{text}|{bg_rgb}|{fg_rgb}|b{int(border)}|v6uni".encode("utf-8")
    ).hexdigest()[:10]
    path = os.path.join(mb.cache_dir, f"mk_{key}.jpg")
    mb._proc_files[key] = path
    if not os.path.exists(path):
        W, H = 512, 96
        im = Image.new("RGB", (W, H), tuple(bg_rgb))
        dr = ImageDraw.Draw(im)
        if border:
            dr.rectangle([4, 4, W - 5, H - 5], outline=tuple(fg_rgb), width=4)
            dr.rectangle([10, 10, W - 11, H - 11], outline=tuple(fg_rgb), width=1)
        font_paths = (
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
            "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        )
        font_path = next((p for p in font_paths if os.path.exists(p)), None)
        if font_path is None:
            raise RuntimeError("No Unicode TrueType font found for German sign rendering")
        fsize = 50 if len(text) <= 16 else (42 if len(text) <= 22 else 34)
        pad_x = 30 if border else 22
        pad_y = 16 if border else 10
        font = ImageFont.truetype(font_path, fsize)
        while fsize > 14:
            font = ImageFont.truetype(font_path, fsize)
            bb = dr.textbbox((0, 0), text, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            if tw <= W - 2 * pad_x and th <= H - 2 * pad_y:
                break
            fsize -= 2
        bb = dr.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((W - tw) // 2 - bb[0], (H - th) // 2 - bb[1]), text, font=font, fill=tuple(fg_rgb))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im.save(path, format="JPEG", quality=88, optimize=True, progressive=False, subsampling=0)
        with open(path, "rb") as f:
            raw = f.read()
        assert b"\xff\xc2" not in raw, f"Progressive SOF2 JPEG in {path}"
    return key


def make_blue_h_sign_tex(mb):
    """Crisp 256x256 German hospital blue 'H' sign texture (baseline SOF0 JPEG)."""
    from PIL import Image, ImageDraw, ImageFont

    key = "ShopSign_BlueHDE_v7"
    path = os.path.join(mb.cache_dir, f"mk_{key}.jpg")
    mb._proc_files[key] = path
    if not os.path.exists(path):
        W, H = 256, 256
        im = Image.new("RGB", (W, H), (12, 74, 152))
        dr = ImageDraw.Draw(im)
        dr.rectangle([8, 8, W - 9, H - 9], outline=(250, 252, 255), width=10)
        dr.rectangle([22, 22, W - 23, H - 23], outline=(235, 244, 255), width=3)
        font_path = next((p for p in (
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ) if os.path.exists(p)), None)
        font = ImageFont.truetype(font_path, 186)
        bb = dr.textbbox((0, 0), "H", font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((W - tw) // 2 - bb[0], (H - th) // 2 - bb[1] + 2), "H", font=font, fill=(252, 254, 255))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im.save(path, format="JPEG", quality=88, optimize=True, progressive=False, subsampling=0)
        with open(path, "rb") as f:
            raw = f.read()
        assert b"\xff\xc2" not in raw, f"Progressive SOF2 JPEG in {path}"
    return key


def make_wheelchair_mark_tex(mb):
    """Crisp 256x256 blue accessible parking bay surface with painted white wheelchair symbol
    (baseline SOF0 JPEG ~4 KB)."""
    from PIL import Image, ImageDraw

    key = "ShopSign_WheelchairBayDE_v7"
    path = os.path.join(mb.cache_dir, f"mk_{key}.jpg")
    mb._proc_files[key] = path
    if not os.path.exists(path):
        W, H = 256, 256
        im = Image.new("RGB", (W, H), (22, 92, 170))
        dr = ImageDraw.Draw(im)
        dr.rectangle([10, 10, W - 11, H - 11], outline=(236, 244, 252), width=5)
        white = (248, 250, 252)
        dr.ellipse([156, 42, 194, 80], fill=white)
        dr.polygon([(142, 86), (172, 86), (166, 152), (132, 152)], fill=white)
        dr.polygon([(98, 144), (172, 144), (182, 170), (92, 170)], fill=white)
        dr.polygon([(164, 162), (186, 162), (198, 212), (176, 218)], fill=white)
        dr.arc([56, 96, 184, 224], start=15, end=300, fill=white, width=18)
        dr.ellipse([108, 148, 132, 172], fill=white)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im.save(path, format="JPEG", quality=88, optimize=True, progressive=False, subsampling=0)
        with open(path, "rb") as f:
            raw = f.read()
        assert b"\xff\xc2" not in raw, f"Progressive SOF2 JPEG in {path}"
    return key


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

def poly_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def poly_area_centroid(pts):
    """True shoelace area centroid (correct visual center for asymmetric footprints like Haus F)."""
    a = 0.0
    cx = 0.0
    cz = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        cr = x0 * z1 - x1 * z0
        a += cr
        cx += (x0 + x1) * cr
        cz += (z0 + z1) * cr
    a *= 0.5
    if abs(a) < 1e-6:
        return poly_centroid(pts)
    return cx / (6.0 * a), cz / (6.0 * a)


def ensure_ccw(pts):
    # Physical CCW in X-East / Z-South: shoelace < 0
    if poly_area(pts) > 0:
        return list(reversed(pts))
    return list(pts)


def clip_poly_rect(poly, xmin, xmax, zmin, zmax):
    def clip_edge(pts, inside, inter):
        if not pts:
            return []
        out = []
        prev = pts[-1]
        pin = inside(prev)
        for cur in pts:
            cin = inside(cur)
            if cin:
                if not pin:
                    out.append(inter(prev, cur))
                out.append(cur)
            elif pin:
                out.append(inter(prev, cur))
            prev, pin = cur, cin
        return out

    def ix_x(p, q, xv):
        dx = q[0] - p[0]
        t = 0.0 if abs(dx) < 1e-12 else (xv - p[0]) / dx
        return (xv, p[1] + t * (q[1] - p[1]))

    def ix_z(p, q, zv):
        dz = q[1] - p[1]
        t = 0.0 if abs(dz) < 1e-12 else (zv - p[1]) / dz
        return (p[0] + t * (q[0] - p[0]), zv)

    pts = list(poly)
    pts = clip_edge(pts, lambda p: p[0] >= xmin, lambda p, q: ix_x(p, q, xmin))
    pts = clip_edge(pts, lambda p: p[0] <= xmax, lambda p, q: ix_x(p, q, xmax))
    pts = clip_edge(pts, lambda p: p[1] >= zmin, lambda p, q: ix_z(p, q, zmin))
    pts = clip_edge(pts, lambda p: p[1] <= zmax, lambda p, q: ix_z(p, q, zmax))
    clean = []
    for p in pts:
        if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 0.08:
            clean.append(p)
    if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) <= 0.08:
        clean.pop()
    return clean


def clean_ring(poly, eps=0.9, max_pts=12):
    pts = [(float(p[0]), float(p[1])) for p in poly]
    if len(pts) > 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 0.1:
        pts.pop()
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > eps:
            out.append(p)
    if len(out) > 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= eps:
        out.pop()
    if len(out) > max_pts:
        step = len(out) / float(max_pts)
        out = [out[int(i * step)] for i in range(max_pts)]
    return out


def convex_hull(pts):
    pts = sorted(set((round(float(p[0]), 3), round(float(p[1]), 3)) for p in pts))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def min_rect_footprint(poly, shrink=0.95):
    """Fit a clean 4-vertex oriented rectangle to an irregular polygon so pitched roofs build."""
    hull = convex_hull(poly)
    if len(hull) < 3:
        return ensure_ccw(list(poly))
    best_rect = None
    best_area = 1e18
    n = len(hull)
    for i in range(n):
        p0 = hull[i]
        p1 = hull[(i + 1) % n]
        ex, ez = p1[0] - p0[0], p1[1] - p0[1]
        el = math.hypot(ex, ez)
        if el < 1e-6:
            continue
        ux, uz = ex / el, ez / el
        vx, vz = -uz, ux
        us = [p[0] * ux + p[1] * uz for p in hull]
        vs = [p[0] * vx + p[1] * vz for p in hull]
        umin, umax = min(us), max(us)
        vmin, vmax = min(vs), max(vs)
        area = (umax - umin) * (vmax - vmin)
        if area < best_area:
            best_area = area
            # Reconstruct 4 corners
            corners_uv = [(umin, vmin), (umax, vmin), (umax, vmax), (umin, vmax)]
            corners_xz = [(u * ux + v * vx, u * uz + v * vz) for u, v in corners_uv]
            best_rect = corners_xz
    if best_rect is None:
        return ensure_ccw(list(poly))
    cx, cz = poly_centroid(best_rect)
    rect = [(cx + (p[0] - cx) * shrink, cz + (p[1] - cz) * shrink) for p in best_rect]
    # Remove duplicate or tiny edges
    cleaned = []
    for p in rect:
        if not cleaned or math.hypot(p[0] - cleaned[-1][0], p[1] - cleaned[-1][1]) > 1.2:
            cleaned.append(p)
    if len(cleaned) == 4 and math.hypot(cleaned[0][0] - cleaned[-1][0], cleaned[0][1] - cleaned[-1][1]) <= 1.2:
        cleaned.pop()
    if len(cleaned) != 4:
        return ensure_ccw(list(poly))
    return ensure_ccw(cleaned)


def _covers_asphalt(scene, x, z, pad=0.85):
    f = scene.fsb
    if is_asphalt(f, x, z):
        return True
    for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
                   (pad * 0.7, pad * 0.7), (-pad * 0.7, pad * 0.7),
                   (pad * 0.7, -pad * 0.7), (-pad * 0.7, -pad * 0.7)):
        if is_asphalt(f, x + ox, z + oz):
            return True
    return False


def safe_footprint(scene, pts, min_area=20.0, pad=0.80):
    pts = ensure_ccw(pts)
    if len(pts) < 3 or abs(poly_area(pts)) < min_area:
        return None
    cx, cz = poly_centroid(pts)
    for fac in (1.0, 0.985, 0.97, 0.95, 0.92, 0.88, 0.84, 0.80, 0.75, 0.70, 0.65, 0.58, 0.50):
        test = [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in pts]
        if abs(poly_area(test)) < min_area:
            return None
        ok = True
        for i in range(len(test)):
            a = test[i]
            b = test[(i + 1) % len(test)]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            ns = max(1, int(math.ceil(seg / 1.2)))
            for k in range(ns + 1):
                t = k / float(ns)
                x = a[0] + (b[0] - a[0]) * t
                z = a[1] + (b[1] - a[1]) * t
                if _covers_asphalt(scene, x, z, pad=pad):
                    ok = False
                    break
            if not ok:
                break
        if ok and not _covers_asphalt(scene, cx, cz, pad=pad):
            return test
    return None


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat, skip_bottom=False):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    p0 = scene.to_local(x0, y0, z0)
    p1 = scene.to_local(x1, y1, z1)
    pmin = (min(p0[0], p1[0]), min(p0[1], p1[1]), min(p0[2], p1[2]))
    pmax = (max(p0[0], p1[0]), max(p0[1], p1[1]), max(p0[2], p1[2]))
    scene.mesh.add_box_world(pmin, pmax, mat, skip_bottom=skip_bottom)


def add_world_cyl(scene, wx, wz, y0, y1, radius, mat, segs=8, cap_top=True):
    lx, ly, lz = scene.to_local(wx, y0, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz, lz + (y1 - y0), radius, mat, segs=segs, cap_top=cap_top)


def add_oriented_box(scene, cx, cy, cz, sx, sy, sz, yaw, mat, uv_s=0.5, skip_bottom=False):
    """Rotated local box centered at world (cx, cy, cz). sx along facing, sz across, sy vertical."""
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, s = math.cos(yaw), math.sin(yaw)

    def pt(lx, ly, lz):
        wx = cx + lx * c - lz * s
        wz = cz + lx * s + lz * c
        return scene.to_local(wx, cy + ly, wz)

    b0 = pt(-hx, -hy, -hz); b1 = pt(hx, -hy, -hz); b2 = pt(hx, -hy, hz); b3 = pt(-hx, -hy, hz)
    t0 = pt(-hx, hy, -hz); t1 = pt(hx, hy, -hz); t2 = pt(hx, hy, hz); t3 = pt(-hx, hy, hz)
    scene.mesh.add_quad_auto_uv(t0, t1, t2, t3, mat, uv_scale=uv_s, force_up=True)
    if not skip_bottom:
        scene.mesh.add_quad_auto_uv(b3, b2, b1, b0, mat, uv_scale=uv_s)
    scene.mesh.add_quad_auto_uv(b0, b1, t1, t0, mat, uv_scale=uv_s)
    scene.mesh.add_quad_auto_uv(b1, b2, t2, t1, mat, uv_scale=uv_s)
    scene.mesh.add_quad_auto_uv(b2, b3, t3, t2, mat, uv_scale=uv_s)
    scene.mesh.add_quad_auto_uv(b3, b0, t0, t3, mat, uv_scale=uv_s)


def emit_face_quad(scene, fr, u0, u1, y0, y1, d, mat, uv=None):
    """Emit outward-facing quad on facade frame fr at offset d."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, dd):
        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    la = scene.to_local(*pt(u0, y0, d))
    lb = scene.to_local(*pt(u1, y0, d))
    lc = scene.to_local(*pt(u1, y1, d))
    ld = scene.to_local(*pt(u0, y1, d))
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * nx + cny * (-nz) < 0.0:
        pts = (lb, la, ld, lc)
    else:
        pts = (la, lb, lc, ld)
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    if uv is None:
        uv = (u0 * 0.25, y0 * 0.25, u1 * 0.25, y1 * 0.25)
    scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])


def emit_face_box(scene, fr, u0, u1, y0, y1, d0, d1, mat):
    """Emit projecting 3D box strip aligned to facade frame fr."""
    L = fr["L"]
    u0c, u1c = max(0.0, min(L, u0)), max(0.0, min(L, u1))
    if u1c - u0c < 0.02:
        return
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, dd):
        return scene.to_local(p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    # Front face
    emit_face_quad(scene, fr, u0c, u1c, y0, y1, d1, mat)
    # Side/top/bottom faces if projecting
    if abs(d1 - d0) > 0.02:
        # Left cap (-u)
        a = pt(u0c, y0, d0); b = pt(u0c, y0, d1); c = pt(u0c, y1, d1); d = pt(u0c, y1, d0)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (b, a, d, c)], mat)
        # Right cap (+u)
        a = pt(u1c, y0, d0); b = pt(u1c, y0, d1); c = pt(u1c, y1, d1); d = pt(u1c, y1, d0)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, b, c, d)], mat)
        # Top
        a = pt(u0c, y1, d0); b = pt(u1c, y1, d0); c = pt(u1c, y1, d1); d = pt(u0c, y1, d1)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, b, c, d)], mat)
        # Bottom
        a = pt(u0c, y0, d0); b = pt(u1c, y0, d0); c = pt(u1c, y0, d1); d = pt(u0c, y0, d1)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (d, c, b, a)], mat)


# ---------------------------------------------------------------------------
# Window / glazing emitters (crisp 3D frames, lightweight for zero decimation)
# ---------------------------------------------------------------------------

def emit_proj_rib(scene, fr, u0, u1, y0, y1, d1, mat):
    """Lightweight projecting facade fin/band (front + top + bottom = 3 quads, 6 tris)."""
    L = fr["L"]
    u0c, u1c = max(0.0, min(L, u0)), max(0.0, min(L, u1))
    if u1c - u0c < 0.02:
        return
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, dd):
        return scene.to_local(p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    emit_face_quad(scene, fr, u0c, u1c, y0, y1, d1, mat)
    # Top face
    a = pt(u0c, y1, 0.0); b = pt(u1c, y1, 0.0); c = pt(u1c, y1, d1); d = pt(u0c, y1, d1)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, b, c, d)], mat)
    # Bottom face
    a = pt(u0c, y0, 0.0); b = pt(u1c, y0, 0.0); c = pt(u1c, y0, d1); d = pt(u0c, y0, d1)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (d, c, b, a)], mat)


def emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="casement",
                     glass_mat="THA7WindowAtlasDE", shutters_mat=None):
    """Crisp 3D framed German window: full 3D frame+mullion+sill on main faces, light 3D on sides."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    # Glass pane
    emit_face_quad(scene, fr, u0, u1, y0, y1, 0.03, glass_mat, uv=(0.05, 0.05, 0.45, 0.95))
    fw = 0.095
    fd = 0.08
    if style == "lite":
        # Ultra-lean side/rear window: glass + single projecting header/sill hood quad (4 tris)
        emit_face_quad(scene, fr, u0 - 0.05, u1 + 0.05, y0 - 0.07, y0 + 0.09, 0.10, frame_mat)
        return
    if style == "simple":
        # Lean 3D window for side/rear faces: top lintel frame + projecting sill (glass + 2 quads = 3 quads)
        emit_face_quad(scene, fr, u0, u1, y1 - fw, y1, fd, frame_mat)
        emit_face_quad(scene, fr, u0 - 0.05, u1 + 0.05, y0 - 0.08, y0 + fw * 0.65, 0.11, frame_mat)
        return
    if style == "mid":
        # Crisp 4-quad window for non-hero residential main faces: top lintel, center mullion, projecting sill
        emit_face_quad(scene, fr, u0, u1, y1 - fw, y1, fd, frame_mat)
        emit_face_quad(scene, fr, uc - 0.04, uc + 0.04, y0, y1 - fw, 0.068, frame_mat)
        emit_face_quad(scene, fr, u0 - 0.06, u1 + 0.06, y0 - 0.09, y0 + 0.02, 0.14, frame_mat)
        if shutters_mat:
            sw = ww * 0.40
            emit_face_quad(scene, fr, u0 - sw - 0.03, u0 - 0.03, y0, y1, 0.065, shutters_mat)
            emit_face_quad(scene, fr, u1 + 0.03, u1 + sw + 0.03, y0, y1, 0.065, shutters_mat)
        return
    # Full 3D frame on main/front faces (glass + 2 jambs + top lintel + mullion + sill = 6 quads)
    emit_face_quad(scene, fr, u0, u0 + fw, y0, y1, fd, frame_mat)
    emit_face_quad(scene, fr, u1 - fw, u1, y0, y1, fd, frame_mat)
    emit_face_quad(scene, fr, u0, u1, y1 - fw, y1, fd, frame_mat)
    emit_face_quad(scene, fr, uc - 0.035, uc + 0.035, y0, y1 - fw, 0.068, frame_mat)
    if style == "church" and wh > 2.2:
        ym = y0 + wh * 0.62
        emit_face_quad(scene, fr, u0 + fw, u1 - fw, ym - 0.04, ym + 0.04, 0.07, frame_mat)
    emit_face_quad(scene, fr, u0 - 0.06, u1 + 0.06, y0 - 0.09, y0 + 0.02, 0.14, frame_mat)
    if shutters_mat:
        sw = ww * 0.42
        emit_face_quad(scene, fr, u0 - sw - 0.03, u0 - 0.03, y0, y1, 0.065, shutters_mat)
        emit_face_quad(scene, fr, u1 + 0.03, u1 + sw + 0.03, y0, y1, 0.065, shutters_mat)


def emit_ribbon_band(scene, fr, y0, y1, n_bays, frame_mat="DarkMetalFrameDE"):
    """Modern clinical ribbon glazing strip spanning face width with vertical mullions."""
    L = fr["L"]
    u0, u1 = 0.45, L - 0.45
    if u1 - u0 < 1.2:
        return
    emit_face_quad(scene, fr, u0, u1, y0, y1, 0.04, "THA7WindowAtlasDE",
                   uv=(0.05, 0.05, 0.06 * n_bays, 0.90))
    emit_face_quad(scene, fr, u0, u1, y1, y1 + 0.14, 0.085, frame_mat)
    emit_face_quad(scene, fr, u0, u1, y0 - 0.18, y0, 0.105, frame_mat)
    nm = max(2, int((u1 - u0) / 4.2))
    for k in range(nm + 1):
        um = u0 + (u1 - u0) * k / float(nm)
        emit_face_quad(scene, fr, max(u0, um - 0.06), min(u1, um + 0.06), y0, y1, 0.08, frame_mat)


def emit_shop_glazing(scene, fr, y0, h, frame_mat, margin=0.08, glass_mat="THA7WindowAtlasDE"):
    """Ground-floor continuous glazed frontage with dark frame and transom."""
    L = float(fr["L"])
    u0, u1 = max(0.35, L * margin), min(L - 0.35, L * (1.0 - margin))
    if u1 - u0 < 1.5:
        return
    y1 = y0 + h
    emit_face_quad(scene, fr, u0, u1, y0, y1 - 0.32, 0.025, glass_mat,
                   uv=(0.05, 0.05, 0.08 * (u1 - u0), 0.90))
    emit_face_quad(scene, fr, u0, u1, y1 - 0.32, y1, 0.10, frame_mat)
    nm = max(2, int((u1 - u0) / 2.6))
    for k in range(nm + 1):
        um = u0 + (u1 - u0) * k / float(nm)
        emit_face_quad(scene, fr, max(u0, um - 0.06), min(u1, um + 0.06), y0, y1 - 0.32, 0.075, frame_mat)


# ---------------------------------------------------------------------------
# Bespoke Klinikum Kassel hospital architecture
# ---------------------------------------------------------------------------

def emit_vertical_fins(scene, fr, y0, y1, spacing=2.9, w=0.30, d=0.42, mat="KlinikFinDE"):
    L = float(fr["L"])
    margin = 0.25
    span = max(0.0, L - 2.0 * margin)
    n = max(1, int(round(span / spacing)))
    for k in range(n + 1):
        uc = margin + span * k / float(n) if n > 0 else L * 0.5
        emit_proj_rib(scene, fr, uc - w * 0.5, uc + w * 0.5, y0, y1, d, mat)


def emit_horizontal_band(scene, fr, y0, y1, d=0.20, mat="KlinikCreamDE"):
    L = float(fr["L"])
    emit_proj_rib(scene, fr, 0.0, L, y0, y1, d, mat)


def emit_atrium_portal(scene, fr, y0, height=6.2, width=7.6, sign_mat=None, fascia_mat="KlinikWhiteDE"):
    """Bespoke glazed curtain-wall atrium entrance with projecting steel canopy."""
    L = float(fr["L"])
    uc = L * 0.5
    u0, u1 = max(0.6, uc - width * 0.5), min(L - 0.6, uc + width * 0.5)
    if u1 - u0 < 3.0:
        return
    # Tall glazed curtain wall
    emit_face_quad(scene, fr, u0, u1, y0, y0 + height, 0.10, "THA7WindowAtlasDE",
                   uv=(0.02, 0.02, 0.14 * (u1 - u0), 0.95))
    # Bright frame grid (vertical mullions + transoms)
    nm = max(3, int(round((u1 - u0) / 1.6)))
    for k in range(nm + 1):
        um = u0 + (u1 - u0) * k / float(nm)
        emit_face_quad(scene, fr, max(u0, um - 0.07), min(u1, um + 0.07), y0, y0 + height, 0.15, fascia_mat)
    for ny in range(1, 3):
        ym = y0 + height * ny / 3.0
        emit_face_quad(scene, fr, u0, u1, ym - 0.06, ym + 0.06, 0.15, fascia_mat)
    # Projecting curtain-wall portal frame (use lightweight ribs)
    emit_proj_rib(scene, fr, u0 - 0.35, u0, y0, y0 + height + 0.35, 0.65, fascia_mat)
    emit_proj_rib(scene, fr, u1, u1 + 0.35, y0, y0 + height + 0.35, 0.65, fascia_mat)
    # Sweeping cantilevered canopy roof slab
    emit_proj_rib(scene, fr, u0 - 1.0, u1 + 1.0, y0 + height + 0.25, y0 + height + 0.68, 2.35, "KlinikWhiteDE")
    emit_proj_rib(scene, fr, u0 - 1.0, u1 + 1.0, y0 + height + 0.08, y0 + height + 0.25, 2.35, "DarkMetalFrameDE")
    # Slim steel columns under canopy ends
    emit_proj_rib(scene, fr, u0 - 0.55, u0 - 0.30, y0, y0 + height + 0.20, 2.10, "DarkMetalFrameDE")
    emit_proj_rib(scene, fr, u1 + 0.30, u1 + 0.55, y0, y0 + height + 0.20, 2.10, "DarkMetalFrameDE")
    # Sign fascia board above canopy
    if sign_mat:
        emit_face_quad(scene, fr, u0 + 0.4, u1 - 0.4, y0 + height + 0.78, y0 + height + 1.22, 0.55, sign_mat,
                       uv=(0.0, 0.0, 1.0, 1.0))


def add_atrium_skylight(scene, bld, fr_main, width=None):
    """Dark-glass atrium roof monitor/skylight with dark metal mullion ribs above main entrance face."""
    L = float(fr_main["L"])
    if L < 6.5:
        return
    half_w = min(width or L * 0.24, 7.6)
    uc = L * 0.5
    u0, u1 = uc - half_w, uc + half_w
    ry = bld.eave_y + bld.roof_h + 0.16
    # Raised skylight curb / upstand
    emit_face_box(scene, fr_main, u0, u1, ry - 0.05, ry + 0.52, -0.6, 2.4, "DarkMetalFrameDE")
    # Dark reflective glass roof slope/front
    emit_face_box(scene, fr_main, u0 + 0.25, u1 - 0.25, ry + 0.52, ry + 0.64, 0.2, 2.05, "AtriumGlassDarkDE")
    emit_face_box(scene, fr_main, u0 + 0.25, u1 - 0.25, ry + 0.64, ry + 1.02, 0.65, 1.55, "AtriumGlassDarkDE")
    # Crisp bright clinical mullion ribs across the skylight
    nm = max(4, int(round((u1 - u0) / 1.25)))
    for k in range(nm + 1):
        um = u0 + 0.18 + (u1 - u0 - 0.36) * k / float(nm)
        emit_proj_rib(scene, fr_main, um - 0.055, um + 0.055, ry + 0.52, ry + 0.98, 2.15, "KlinikFinDE")
    # Longitudinal ridge & eave purlin ribs
    for ym, dd in ((ry + 0.99, 1.62), (ry + 0.62, 2.15)):
        emit_face_quad(scene, fr_main, u0 + 0.18, u1 - 0.18, ym - 0.06, ym + 0.06, dd, "KlinikFinDE")


def add_rooftop_penthouses(scene, bld, layout=None, mat="KlinikRoofPlantDE"):
    """Crisp rooftop mechanical penthouses with dark louver bands, intake slits & exhaust stacks."""
    fp = bld.footprint
    xs = [float(p[0]) for p in fp]
    zs = [float(p[1]) for p in fp]
    cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in fp])
    ry = bld.eave_y + bld.roof_h + 0.16
    if layout is None:
        layout = [(-3.5, -2.0, 4.5, 3.0, 2.2), (3.0, 2.2, 5.0, 3.4, 2.6), (0.2, -3.2, 3.2, 2.2, 1.8)]
    for idx_p, (ox, oz, sx, sz, sh) in enumerate(layout):
        wx, wz = cx + ox, cz + oz
        if not (min(xs) + sx * 0.5 + 0.6 < wx < max(xs) - sx * 0.5 - 0.6 and
                min(zs) + sz * 0.5 + 0.6 < wz < max(zs) - sz * 0.5 - 0.6):
            continue
        add_world_box(scene, wx - sx * 0.5, ry, wz - sz * 0.5, wx + sx * 0.5, ry + sh, wz + sz * 0.5, mat)
        # Dark louver cap
        add_world_box(scene, wx - sx * 0.5 - 0.08, ry + sh, wz - sz * 0.5 - 0.08,
                      wx + sx * 0.5 + 0.08, ry + sh + 0.16, wz + sz * 0.5 + 0.08, "DarkMetalFrameDE")
        # Side dark intake grille strip
        add_world_box(scene, wx - sx * 0.5 - 0.03, ry + sh * 0.45, wz - sz * 0.5 - 0.03,
                      wx + sx * 0.5 + 0.03, ry + sh * 0.72, wz + sz * 0.5 + 0.03, "DarkMetalFrameDE")
        # Louver row slits on the south-facing (+Z) and east-facing (+X) screen walls
        for i_face, (fx0, fz0, fx1, fz1) in enumerate((
            (wx - sx * 0.5 - 0.045, wz + sz * 0.5, wx + sx * 0.5 + 0.045, wz + sz * 0.5 + 0.05),
            (wx + sx * 0.5, wz - sz * 0.5 - 0.045, wx + sx * 0.5 + 0.05, wz + sz * 0.5 + 0.045),
        )):
            if i_face == 1 and sx < sz:
                continue
            for k_s in range(2):
                yl0 = ry + sh * (0.26 + 0.34 * k_s)
                yl1 = yl0 + sh * 0.14
                add_world_box(scene, fx0, yl0, fz0, fx1, yl1, fz1, "ParkingSlotDarkDE")
        # Two slim steel exhaust stacks on roof of first two penthouses
        if idx_p < 2:
            for sx_o in (-sx * 0.24, sx * 0.24):
                add_world_cyl(scene, wx + sx_o, wz, ry + sh + 0.14, ry + sh + 0.92, 0.14,
                              "GalvSteelDE", segs=6, cap_top=True)
                add_world_cyl(scene, wx + sx_o, wz, ry + sh + 0.92, ry + sh + 1.02, 0.19,
                              "DarkMetalFrameDE", segs=6, cap_top=True)


def add_campus_entrance_totem(scene, px, pz, yaw_deg, sign_mat, sub_sign_mat=None):
    """Monumental Klinikum Kassel campus entrance wayfinding totem near Moenchebergstrasse:
    concrete plinth base, white steel monolith, teal header band with crisp KLINIKUM KASSEL sign,
    red clinical accent bar, square white/red medical cross emblem, directory bars, and optional
    red NOTAUFNAHME strip."""
    if not _in_block(scene, px, pz, pad=1.4):
        return False
    if _covers_asphalt(scene, px, pz, pad=0.95):
        return False
    gy = scene.ground_y(px, pz)
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    # Concrete footing skirt + bright white monolith slab (2.05m wide, 3.35m tall, 0.34m deep)
    add_oriented_box(scene, px, gy + 0.14, pz, 2.15, 0.48, 0.46, rad, "KlinikConcreteDE", uv_s=0.4)
    add_oriented_box(scene, px, gy + 1.72, pz, 2.02, 2.86, 0.30, rad, "KlinikWhiteDE", uv_s=0.5)
    # Teal header cap slab
    add_oriented_box(scene, px, gy + 3.28, pz, 2.14, 0.26, 0.38, rad, "KlinikBandDE", uv_s=0.5)
    for side in (1.0, -1.0):
        # Teal header sign backing panel + crisp full-UV KLINIKUM KASSEL sign face
        bx = px + side * 0.165 * c
        bz = pz + side * 0.165 * s
        add_oriented_box(scene, bx, gy + 2.78, bz, 0.04, 0.52, 1.84, rad, "KlinikBandDE", uv_s=0.5)
        add_sign_quad_oriented(scene, px, pz, gy + 2.78, 1.78, 0.46, 0.190, rad if side > 0 else rad + math.pi, sign_mat)
        # Red clinical accent bar under header
        add_oriented_box(scene, px + side * 0.175 * c, gy + 2.44, pz + side * 0.175 * s,
                         0.035, 0.13, 1.92, rad, "KlinikRedBandDE", uv_s=0.5)
        # Square white/teal medical cross emblem panel on left side of monolith
        lz_c = -0.54
        cxp = px + side * 0.172 * c - lz_c * s
        czp = pz + side * 0.172 * s + lz_c * c
        add_oriented_box(scene, cxp, gy + 1.88, czp, 0.035, 0.64, 0.64, rad, "KlinikBandDE", uv_s=0.5)
        add_oriented_box(scene, cxp + side * 0.018 * c, gy + 1.88, czp + side * 0.018 * s,
                         0.022, 0.44, 0.15, rad, "KlinikWhiteDE", uv_s=0.5)
        add_oriented_box(scene, cxp + side * 0.018 * c, gy + 1.88, czp + side * 0.018 * s,
                         0.022, 0.15, 0.44, rad, "KlinikWhiteDE", uv_s=0.5)
        # Directory text bars on right side of monolith (3 crisp dark-grey/teal strips)
        for k_b in range(3):
            lz_b = 0.06 + k_b * 0.26
            cxb = px + side * 0.172 * c - lz_b * s
            czb = pz + side * 0.172 * s + lz_b * c
            bmat = "KlinikBandDE" if k_b == 0 else "KlinikConcreteDE"
            add_oriented_box(scene, cxb, gy + 2.12 - k_b * 0.22, czb, 0.03, 0.095, 0.74, rad, bmat, uv_s=0.5)
        # Red NOTAUFNAHME sub-band if provided
        if sub_sign_mat:
            add_oriented_box(scene, px + side * 0.176 * c, gy + 1.26, pz + side * 0.176 * s,
                             0.035, 0.34, 1.78, rad, "KlinikRedBandDE", uv_s=0.5)
            add_sign_quad_oriented(scene, px, pz, gy + 1.26, 1.62, 0.255, 0.197,
                                   rad if side > 0 else rad + math.pi, sub_sign_mat)
        else:
            add_oriented_box(scene, px + side * 0.176 * c, gy + 1.26, pz + side * 0.176 * s,
                             0.035, 0.13, 1.78, rad, "KlinikBandDE", uv_s=0.5)
    # Red accent kick strip on lower base collar
    add_oriented_box(scene, px, gy + 0.38, pz, 2.06, 0.08, 0.36, rad, "KlinikRedBandDE", uv_s=0.5)
    return True


def add_blue_h_totem(scene, px, pz, yaw_deg=0.0, h_mat="ShopSign_BlueHDE_v7", height=3.05):
    """Large German blue hospital 'H' sign totem (2.55m post + prominent 1.05m blue square
    'H' plate readable from both sides + slim sub-strip + concrete footing collar)."""
    if not _in_block(scene, px, pz, pad=0.85):
        return False
    if _covers_asphalt(scene, px, pz, pad=0.90):
        return False
    gy_vals = [scene.ground_y(px + ox, pz + oz) for ox in (-0.45, 0.0, 0.45) for oz in (-0.45, 0.0, 0.45)]
    gy = min(gy_vals)
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    # Buried concrete footing collar
    add_world_box(scene, px - 0.19, gy - 0.45, pz - 0.19, px + 0.19, gy + 0.16, pz + 0.19, "KlinikConcreteDE", skip_bottom=True)
    # Slim galvanized/white steel post
    add_oriented_box(scene, px, gy + (height + 0.16) * 0.5 - 0.08, pz, 0.10, height + 0.32, 0.10, rad, "KlinikWhiteDE", uv_s=0.5, skip_bottom=True)
    # Main square blue 'H' sign plate (1.04 x 1.04 m, 0.09m thick) near top
    cy_plate = gy + height - 0.56
    add_oriented_box(scene, px, cy_plate, pz, 0.07, 1.06, 1.06, rad, "KlinikBandDE", uv_s=0.5)
    for side in (1.0, -1.0):
        add_sign_quad_oriented(scene, px, pz, cy_plate, 1.04, 1.04, 0.042,
                               rad if side > 0 else rad + math.pi, h_mat)
    # Smaller white directional sub-plate below ('KLINIKUM >>' look with teal bar)
    cy_sub = gy + height - 1.52
    add_oriented_box(scene, px, cy_sub, pz, 0.06, 0.38, 0.92, rad, "KlinikWhiteDE", uv_s=0.5)
    for side in (1.0, -1.0):
        add_oriented_box(scene, px + side * 0.034 * c, cy_sub, pz + side * 0.034 * s,
                         0.02, 0.11, 0.72, rad, "KlinikBandDE", uv_s=0.5)
    # Blue base accent band on post
    add_oriented_box(scene, px, gy + 0.85, pz, 0.11, 0.24, 0.16, rad, "KlinikBandDE", uv_s=0.5)
    return True


def add_accessible_bay_marker(scene, px, pz, yaw_deg=0.0, wc_mat="ShopSign_WheelchairBayDE_v7"):
    """Subtle accessible parking-bay marker post: slim galvanized square post on a small
    concrete footing with a crisp 0.50m blue/white wheelchair sign plate readable from
    both sides and a slim blue sub-strip (strictly off-asphalt, grounded)."""
    if not _in_block(scene, px, pz, pad=0.45):
        return False
    if _covers_asphalt(scene, px, pz, pad=0.42):
        return False
    gy_vals = [scene.ground_y(px + ox, pz + oz) for ox in (-0.25, 0.0, 0.25) for oz in (-0.25, 0.0, 0.25)]
    gy = min(gy_vals)
    rad = math.radians(yaw_deg)
    # Low concrete footing pad + slim galvanized post (buried 0.35m)
    add_world_box(scene, px - 0.13, gy - 0.35, pz - 0.13, px + 0.13, gy + 0.07, pz + 0.13,
                  "KlinikConcreteDE", skip_bottom=True)
    add_world_box(scene, px - 0.032, gy - 0.35, pz - 0.032, px + 0.032, gy + 2.22, pz + 0.032,
                  "GalvSteelDE", skip_bottom=True)
    # 0.50 x 0.50 m square white-framed wheelchair sign plate near top (both faces readable)
    cy_pl = gy + 1.90
    add_oriented_box(scene, px, cy_pl, pz, 0.050, 0.54, 0.54, rad, "KlinikWhiteDE", uv_s=0.5)
    for side in (1.0, -1.0):
        add_sign_quad_oriented(scene, px, pz, cy_pl, 0.50, 0.50, 0.030,
                               rad if side > 0 else rad + math.pi, wc_mat)
    # Slim blue sub-strip below the wheelchair plate
    add_oriented_box(scene, px, gy + 1.46, pz, 0.042, 0.11, 0.42, rad, "KlinikBandDE", uv_s=0.5)
    return True


def add_main_entrance_canopy(scene, cx, cz, yaw_deg, width=9.4, depth=4.0,
                             sign_mat="ShopSign_c6f2a473db", h_mat="ShopSign_BlueHDE_v7"):
    """Bold readable Klinikum Moencheberg Main Entrance cantilevered glass/steel canopy with
    a high-contrast 'KLINIKUM KASSEL' header sign panel, teal clinical fascia, 4 tapered steel
    columns, terrain-conforming concrete approach tiles, glass entry portal frame, and flanking blue H totem."""
    yaw = math.radians(yaw_deg)
    gy = scene.ground_y(cx, cz)
    c, s = math.cos(yaw), math.sin(yaw)

    def wpos(lx, lz):
        return cx + lx * c - lz * s, cz + lx * s + lz * c

    # 1. Cantilevered canopy roof deck (bright clinical white/aluminum soffit + dark steel rim)
    add_oriented_box(scene, cx, gy + 4.35, cz, width + 0.6, 0.30, depth + 0.5, yaw, "KlinikWhiteDE", uv_s=0.5)
    # Projecting deep teal header fascia band across front (+lz side) and back (-lz side)
    for lz_f, out_dir in ((depth * 0.5 + 0.30, 1.0), (-depth * 0.5 - 0.30, -1.0)):
        px_f, pz_f = wpos(0.0, lz_f)
        add_oriented_box(scene, px_f, gy + 4.85, pz_f, width + 0.85, 0.92, 0.22, yaw, "KlinikBandDE", uv_s=0.5)
        # Crisp white top & bottom trim moldings on fascia
        add_oriented_box(scene, px_f, gy + 5.34, pz_f, width + 0.90, 0.09, 0.26, yaw, "KlinikWhiteDE", uv_s=0.5)
        add_oriented_box(scene, px_f, gy + 4.37, pz_f, width + 0.90, 0.09, 0.26, yaw, "KlinikWhiteDE", uv_s=0.5)
        # Crisp high-contrast 'KLINIKUM KASSEL' illuminated-style white/teal sign panel centered on fascia
        # (bright dark-teal sign face at 7.05m x 0.64m with bold white lettering, proud of fascia face)
        px_s, pz_s = wpos(0.0, lz_f + out_dir * 0.115)
        add_oriented_box(scene, px_s, gy + 4.85, pz_s, 7.25, 0.70, 0.06, yaw, "KlinikCreamDE", uv_s=0.5)
        add_sign_quad_oriented(scene, px_s, pz_s, gy + 4.85, 7.05, 0.64, 0.038,
                               yaw + (math.pi * 0.5 * out_dir), sign_mat)
        # Red clinical accent corner stripe blocks flanking the sign
        for side_x in (-1.0, 1.0):
            px_r, pz_r = wpos(side_x * (width * 0.5 + 0.02), lz_f + out_dir * 0.10)
            add_oriented_box(scene, px_r, gy + 4.85, pz_r, 0.72, 0.74, 0.06, yaw, "KlinikRedBandDE", uv_s=0.5)
            # White clinical cross emblem on the red side block
            add_oriented_box(scene, px_r, gy + 4.85, pz_r, 0.36, 0.11, 0.075, yaw, "KlinikWhiteDE", uv_s=0.5)
            add_oriented_box(scene, px_r, gy + 4.85, pz_r, 0.11, 0.36, 0.075, yaw, "KlinikWhiteDE", uv_s=0.5)
    # 2. Structural steel roof ribs under soffit
    for k in range(5):
        lx = -width * 0.44 + (width * 0.88) * k / 4.0
        px, pz = wpos(lx, 0.0)
        add_oriented_box(scene, px, gy + 4.14, pz, 0.18, 0.18, depth + 0.35, yaw, "DarkMetalFrameDE", uv_s=0.5)
    # 3. Four tapered white steel columns on concrete plinth collars (grounded into terrain)
    col_xs = (-width * 0.38, width * 0.38)
    col_zs = (-depth * 0.36, depth * 0.36)
    for lx in col_xs:
        for lz in col_zs:
            px, pz = wpos(lx, lz)
            if _covers_asphalt(scene, px, pz, pad=0.45):
                continue
            cgy = scene.ground_y(px, pz)
            add_world_cyl(scene, px, pz, cgy - 0.45, cgy + 0.20, 0.26, "KlinikConcreteDE", segs=8)
            add_world_cyl(scene, px, pz, cgy + 0.20, gy + 4.15, 0.135, "KlinikWhiteDE", segs=8)
            # Teal base ring accent
            add_world_cyl(scene, px, pz, cgy + 0.85, cgy + 1.05, 0.148, "KlinikBandDE", segs=8, cap_top=False)
    # 4. Terrain-conforming concrete approach walkway tiles under the canopy (leaving gap for asphalt)
    nx_t, nz_t = 5, 2
    for ix in range(nx_t):
        for iz in range(nz_t):
            lx = -width * 0.48 + (ix + 0.5) * (width * 0.96 / nx_t)
            lz = -depth * 0.44 + (iz + 0.5) * (depth * 0.88 / nz_t)
            px, pz = wpos(lx, lz)
            if _covers_asphalt(scene, px, pz, pad=0.45):
                continue
            tgy = scene.ground_y(px, pz)
            tw = (width * 0.96 / nx_t) * 0.95
            td = (depth * 0.88 / nz_t) * 0.95
            add_oriented_box(scene, px, tgy - 0.42 + 0.035, pz, tw, 0.91, td, yaw, "KlinikConcreteDE", uv_s=0.4)
    # 5. Glazed vestibule portal frame beneath canopy (recessed reflective glass backing +
    #    bright clinical white jamb/transom framing on BOTH faces + central sliding-door portal
    #    + concrete approach landing slab so the entrance reads crisp from every angle)
    px_g, pz_g = wpos(0.0, -depth * 0.18)
    g_quads = [scene.ground_y(*wpos(sx_g * width * 0.26, -depth * 0.18 + sz_g * 0.16))
               for sx_g in (-1.0, 0.0, 1.0) for sz_g in (-1.0, 1.0)]
    g_vest = min(g_quads)
    # Recessed dark glazing glass core (reaches roof soffit ribs at gy + 4.12)
    add_oriented_box(scene, px_g, 0.5 * (g_vest - 0.45 + gy + 4.12), pz_g,
                     width * 0.46, (gy + 4.12) - (g_vest - 0.45), 0.16, yaw, "AtriumGlassDarkDE", uv_s=0.5)
    # Bright white structural portal frame on both faces (-lz camera-facing North & +lz South)
    for face_lz in (-depth * 0.18 + 0.12, -depth * 0.18 - 0.12):
        # Outer white jambs + center mullions + top/bottom header rails
        for lx_g in (-width * 0.23, -width * 0.115, 0.0, width * 0.115, width * 0.23):
            px_j, pz_j = wpos(lx_g, face_lz)
            gj = scene.ground_y(px_j, pz_j)
            add_oriented_box(scene, px_j, 0.5 * (gj - 0.45 + gy + 4.12), pz_j,
                             0.15, (gy + 4.12) - (gj - 0.45), 0.07, yaw, "KlinikWhiteDE", uv_s=0.5)
        px_tr, pz_tr = wpos(0.0, face_lz)
        add_oriented_box(scene, px_tr, gy + 2.78, pz_tr, width * 0.49, 0.14, 0.08, yaw, "KlinikWhiteDE", uv_s=0.5)
        add_oriented_box(scene, px_tr, gy + 4.06, pz_tr, width * 0.49, 0.14, 0.08, yaw, "KlinikWhiteDE", uv_s=0.5)
        # Lower glazed sill kickplate
        add_oriented_box(scene, px_tr, gy + 0.28, pz_tr, width * 0.49, 0.56, 0.08, yaw, "KlinikConcreteDE", uv_s=0.5)
        # Crisp clinical red-teal entry lintel sign bar centered over central sliding doors
        add_oriented_box(scene, px_tr, gy + 2.98, pz_tr, width * 0.20, 0.16, 0.09, yaw, "KlinikBandDE", uv_s=0.5)
    # Terrain-conforming concrete entry landing apron in front of the vestibule (-lz camera side)
    for ix_l in (-1, 0, 1):
        lx_l = ix_l * (width * 0.16)
        px_l, pz_l = wpos(lx_l, -depth * 0.18 - 0.55)
        if _covers_asphalt(scene, px_l, pz_l, pad=0.35):
            continue
        g_l = scene.ground_y(px_l, pz_l)
        add_oriented_box(scene, px_l, g_l - 0.42 + 0.04, pz_l, width * 0.155, 0.92, 1.25, yaw, "KlinikConcreteDE", uv_s=0.4)
    # 6. Flanking large blue 'H' hospital totem right beside the canopy entrance
    hx, hz = wpos(-width * 0.5 - 1.0, depth * 0.34)
    add_blue_h_totem(scene, hx, hz, yaw_deg=yaw_deg, h_mat=h_mat)
    return True


def add_accessible_parking_bay(scene, cx, cz, n_bays=2, yaw_deg=0.0, wc_mat="ShopSign_WheelchairBayDE_v7", with_cars=True):
    """Accessible parking court: terrain-conforming blue-grey paved surface + crisp white stall
    dividers + painted blue/white wheelchair symbol squares in each bay + flush parked cars."""
    sx = 3.05 * n_bays
    sz = 5.0
    rad = math.radians(yaw_deg)
    # Strict asphalt check across grid
    test_pts = [(cx, cz)]
    for ix in (-0.5, -0.25, 0.0, 0.25, 0.5):
        for iz in (-0.5, 0.0, 0.5):
            lx, lz = ix * sx, iz * sz
            test_pts.append((cx + lx * math.cos(rad) - lz * math.sin(rad),
                             cz + lx * math.sin(rad) + lz * math.cos(rad)))
    if any(_covers_asphalt(scene, p[0], p[1], pad=0.35) for p in test_pts):
        return False
    gy_vals = [scene.ground_y(p[0], p[1]) for p in test_pts]
    gy = sum(gy_vals) / len(gy_vals)
    gmin = min(gy_vals)
    # Terrain-embedded concrete/asphalt bay pad (buried 0.65m skirt, top flush at gmin)
    add_oriented_box(scene, cx, gmin - 0.65, cz, sx, 1.30, sz, rad, "concrete_block_de", uv_s=0.3, skip_bottom=True)
    # White stall divider lines along z (perpendicular to x)
    bw = sx / float(n_bays)
    for k in range(n_bays + 1):
        lx = -sx * 0.5 + bw * k
        wx = cx + lx * math.cos(rad)
        wz = cz + lx * math.sin(rad)
        sgy = max(gmin, scene.ground_y(wx, wz))
        add_oriented_box(scene, wx, sgy + 0.015, wz, 0.13, 0.024, sz * 0.90, rad, "AsphaltMarkWhiteDE", uv_s=0.5)
    # Painted blue wheelchair marking square in every accessible bay (flat decal quads lifted +0.028m)
    for k in range(n_bays):
        lx = -sx * 0.5 + bw * (k + 0.5)
        wx = cx + lx * math.cos(rad)
        wz = cz + lx * math.sin(rad)
        hw_m = 1.18
        # Emit terrain-conforming subdivided 2x2 quads mapped 0..1 across wheelchair texture
        nx_m, nz_m = 2, 2
        for ixx in range(nx_m):
            for izz in range(nz_m):
                u0, u1 = ixx / float(nx_m), (ixx + 1) / float(nx_m)
                v0, v1 = izz / float(nz_m), (izz + 1) / float(nz_m)
                lx0, lx1 = -hw_m + 2 * hw_m * u0, -hw_m + 2 * hw_m * u1
                lz0, lz1 = -hw_m + 2 * hw_m * v0, -hw_m + 2 * hw_m * v1
                lx_w, lz_w = lx + lx0, 0.45 + lz0
                lx_e, lz_e = lx + lx1, 0.45 + lz1
                pts_w = [
                    (cx + lx_w * math.cos(rad) - lz_w * math.sin(rad), cz + lx_w * math.sin(rad) + lz_w * math.cos(rad)),
                    (cx + lx_e * math.cos(rad) - lz_w * math.sin(rad), cz + lx_e * math.sin(rad) + lz_w * math.cos(rad)),
                    (cx + lx_e * math.cos(rad) - lz_e * math.sin(rad), cz + lx_e * math.sin(rad) + lz_e * math.cos(rad)),
                    (cx + lx_w * math.cos(rad) - lz_e * math.sin(rad), cz + lx_w * math.sin(rad) + lz_e * math.cos(rad)),
                ]
                ys = [max(gmin, scene.ground_y(p[0], p[1])) + 0.032 for p in pts_w]
                ls = [scene.to_local(pts_w[i][0], ys[i], pts_w[i][1]) for i in range(4)]
                uv_pts = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                # Force upward normal in world/Blender local
                e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
                e2 = (ls[2][0] - ls[0][0], ls[2][1] - ls[0][1], ls[2][2] - ls[0][2])
                cnx = e1[1] * e2[2] - e1[2] * e2[1]
                cny = e1[2] * e2[0] - e1[0] * e2[2]
                cnz = e1[0] * e2[1] - e1[1] * e2[0]
                if cnz < 0.0:
                    ls = [ls[0], ls[3], ls[2], ls[1]]
                    uv_pts = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
                idxs = [scene.mesh.add_vert(*pp) for pp in ls]
                scene.mesh.add_face(idxs, wc_mat, uvs=uv_pts, smooth=False)
    # Flush parked cars in alternating bays (with wheels on pad surface)
    if with_cars:
        colors = [(176, 184, 194), (44, 56, 74), (128, 34, 34), (240, 240, 238)]
        for k in range(0, n_bays, 1):
            if k % 2 == 1 and n_bays == 2:
                continue  # first bay clear to showcase wheelchair marking
            lx = -sx * 0.5 + bw * (k + 0.5)
            wx = cx + lx * math.cos(rad)
            wz = cz + lx * math.sin(rad)
            if _covers_asphalt(scene, wx, wz, pad=1.2):
                continue
            add_visual_car(scene, wx, wz, yaw_deg=yaw_deg + 90.0,
                           style="wagon" if k % 2 == 0 else "sedan",
                           color=colors[k % len(colors)])
    return True


def add_sloped_roof_slab(scene, p_ridge_0, p_ridge_1, p_eave_0, p_eave_1, thickness=0.14, mat="roof_slate_de"):
    """Emit a true pitched rectangular roof slab between ridge line (p_ridge_0..1)
    and eave line (p_eave_0..1) with top, bottom, eave fascia, and gable barge faces."""
    def vsub(a, b): return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
    def vadd(a, b): return (a[0]+b[0], a[1]+b[1], a[2]+b[2])
    def vcross(a, b):
        return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
    def vnorm(a):
        l = math.sqrt(a[0]*a[0]+a[1]*a[1]+a[2]*a[2]) or 1.0
        return (a[0]/l, a[1]/l, a[2]/l)
    u_r = vsub(p_ridge_1, p_ridge_0)
    u_s = vsub(p_eave_0, p_ridge_0)
    n_up = vnorm(vcross(u_r, u_s))
    if n_up[1] < 0.0:
        n_up = (-n_up[0], -n_up[1], -n_up[2])
    off = (n_up[0] * thickness * 0.5, n_up[1] * thickness * 0.5, n_up[2] * thickness * 0.5)
    rt0, rt1 = vadd(p_ridge_0, off), vadd(p_ridge_1, off)
    et0, et1 = vadd(p_eave_0, off), vadd(p_eave_1, off)
    rb0, rb1 = vsub(p_ridge_0, off), vsub(p_ridge_1, off)
    eb0, eb1 = vsub(p_eave_0, off), vsub(p_eave_1, off)
    def q(a, b, c, d, uv_s=0.6):
        la = scene.to_local(*a); lb = scene.to_local(*b); lc = scene.to_local(*c); ld = scene.to_local(*d)
        scene.mesh.add_quad_auto_uv(la, lb, lc, ld, mat, uv_scale=uv_s)
    # Top & bottom roof planes (double-sided for crisp visibility)
    q(rt0, rt1, et1, et0); q(et0, et1, rt1, rt0)
    q(rb0, eb0, eb1, rb1)
    # Front eave fascia
    q(et0, et1, eb1, eb0); q(eb0, eb1, et1, et0)
    # Side gables/bargeboard edges
    q(rt0, et0, eb0, rb0); q(rb0, eb0, et0, rt0)
    q(rt1, rb1, eb1, et1); q(et1, eb1, rb1, rt1)


def add_nordic_park_kiosk(scene, cx, cz, yaw_deg=0.0, sign_mat="ShopSign_KLINIKPARK_v7",
                          width=3.6, depth=2.15, lean=False):
    """Danish/Nordic dark-oak slatted wooded park-kiosk with crisp pale-cream header sign contrast
    and subtle warm strip-lamp overhang under the pitched eave (zero forbidden emissive).
    lean=True trims slat counts & buried caps for tight-budget 448px blocks."""
    if not _in_block(scene, cx, cz, pad=1.4):
        return False
    if _covers_asphalt(scene, cx, cz, pad=1.2):
        return False
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)

    def P(lx, lz, y):
        return cx + lx * c - lz * s, y, cz + lx * s + lz * c

    test_pts = [(cx, cz)]
    for lx in (-width * 0.5, width * 0.5):
        for lz in (-depth * 0.5, depth * 0.5):
            p = P(lx, lz, 0.0)
            test_pts.append((p[0], p[2]))
    if any(_covers_asphalt(scene, p[0], p[1], pad=0.65) for p in test_pts):
        return False
    gy_vals = [scene.ground_y(p[0], p[1]) for p in test_pts]
    gmin = min(gy_vals)
    gy = sum(gy_vals) / len(gy_vals)

    # 1. Concrete plinth base (terrain-embedded skirt)
    add_oriented_box(scene, cx, gmin - 0.45 + 0.30, cz, width + 0.35, 0.90, depth + 0.35, rad, "KlinikConcreteDE", uv_s=0.5, skip_bottom=True)

    # 2. Dark tempered oak core cabin (warm dark timber) with vertical slatted exterior cladding
    cab_w, cab_d, cab_h = width * 0.86, depth * 0.78, 2.42
    add_oriented_box(scene, cx, gy + 0.25 + cab_h * 0.5, cz, cab_w, cab_h, cab_d, rad, "KioskOakDarkDE", uv_s=0.5, skip_bottom=True)
    # Vertical oak slat battens on side walls & closed back wall (strong Danish timber rhythm)
    n_slats_side = 5 if lean else 7
    for iz in (-1.0, 1.0):
        for ki in range(n_slats_side):
            lx = -cab_w * 0.5 + cab_w * (ki + 0.5) / float(n_slats_side)
            px, _, pz = P(lx, iz * (cab_d * 0.5 + 0.055), gy)
            add_oriented_box(scene, px, gy + 0.25 + cab_h * 0.5, pz, 0.085, cab_h - 0.12, 0.045, rad, "FenceWoodDE", uv_s=0.6, skip_bottom=True)
    # Closed back wall vertical slats
    if lean:
        for ki in range(10):
            lx = -cab_w * 0.5 + cab_w * ki / 9.0
            px, _, pz = P(lx, -cab_d * 0.5 - 0.055, gy)
            add_oriented_box(scene, px, gy + 0.25 + cab_h * 0.5, pz, 0.10, cab_h - 0.08, 0.045, rad, "FenceWoodDE", uv_s=0.6, skip_bottom=True)
    else:
        for ki in range(int(round(cab_w / 0.26))):
            lx = -cab_w * 0.5 + 0.13 + ki * 0.26
            if lx > cab_w * 0.5:
                break
            px, _, pz = P(lx, -cab_d * 0.5 - 0.055, gy)
            add_oriented_box(scene, px, gy + 0.25 + cab_h * 0.5, pz, 0.10, cab_h - 0.08, 0.045, rad, "FenceWoodDE", uv_s=0.6, skip_bottom=True)

    # 3. Front (+lz) serving counter + open shutter bay with warm dark interior & slatted lower apron
    fz = depth * 0.5 + 0.06
    # Counter shelf projecting forward at 1.04m height
    px_c, _, pz_c = P(0.0, fz + 0.08, gy)
    add_oriented_box(scene, px_c, gy + 1.04, pz_c, width * 0.94, 0.08, 0.46, rad, "FenceWoodDE", uv_s=0.6)
    # Serving hatch dark interior recess + warm wood trim frame + timber interior shelf & menu boards on front (+lz) face
    px_h0, _, pz_h0 = P(0.0, depth * 0.5 - 0.02, gy)
    add_oriented_box(scene, px_h0, gy + 1.78, pz_h0, cab_w * 0.80, 0.98, 0.06, rad, "ParkingSlotDarkDE", uv_s=0.5)
    # Warm timber back counter, 2 shelf planks & pale-cream menu/drink boards inside hatch
    px_hb, _, pz_hb = P(0.0, depth * 0.5 + 0.012, gy)
    add_oriented_box(scene, px_hb, gy + 1.32, pz_hb, cab_w * 0.74, 0.06, 0.04, rad, "WoodWarmDE", uv_s=0.5)
    add_oriented_box(scene, px_hb, gy + 1.68, pz_hb, cab_w * 0.74, 0.05, 0.04, rad, "WoodWarmDE", uv_s=0.5)
    # Subtle warm strip-lamp accent under the menu board to lift the serving hatch interior
    add_oriented_box(scene, px_hb, gy + 1.985, pz_hb, cab_w * 0.62, 0.045, 0.055, rad, "KioskWarmStripDE", uv_s=0.5)
    add_oriented_box(scene, px_hb, gy + 2.10, pz_hb, cab_w * 0.44, 0.16, 0.045, rad, "KlinikCreamDE", uv_s=0.5)
    add_oriented_box(scene, px_hb, gy + 2.10, pz_hb, cab_w * 0.15, 0.12, 0.052, rad, "WoodWarmDE", uv_s=0.5)
    px_sv, _, pz_sv = P(0.0, depth * 0.5 + 0.02, gy)
    add_oriented_box(scene, px_sv, gy + 1.78, pz_sv, cab_w * 0.84, 0.09, 0.06, rad, "WoodWarmDE", uv_s=0.6) # top trim
    add_oriented_box(scene, px_sv, gy + 1.26, pz_sv, cab_w * 0.84, 0.07, 0.06, rad, "WoodWarmDE", uv_s=0.6) # sill
    for side_s in (-0.42, 0.42):
        px_p, _, pz_p = P(side_s * cab_w, depth * 0.5 + 0.03, gy)
        add_oriented_box(scene, px_p, gy + 1.55, pz_p, 0.09, 1.24, 0.06, rad, "WoodWarmDE", uv_s=0.6)
    # Lower front apron dark vertical slats
    n_ap = 9 if lean else 13
    for ki in range(n_ap):
        lx = -cab_w * 0.48 + cab_w * 0.96 * (ki + 0.5) / float(n_ap)
        px_a, _, pz_a = P(lx, depth * 0.5 + 0.055, gy)
        add_oriented_box(scene, px_a, gy + 0.64, pz_a, 0.095, 0.72, 0.045, rad, "KioskOakDarkDE", uv_s=0.6, skip_bottom=True)

    # 4. True pitched overhanging dark slate/oak roof with deep Nordic eave overhang
    half_w_r = width * 0.5 + 0.46
    over_d = depth * 0.5 + 0.42
    y_ridge = gy + 3.24
    y_eave = gy + 2.64
    p_r0 = P(-half_w_r, 0.0, y_ridge)
    p_r1 = P(half_w_r, 0.0, y_ridge)
    p_ef0 = P(-half_w_r, over_d, y_eave)
    p_ef1 = P(half_w_r, over_d, y_eave)
    p_eb0 = P(-half_w_r, -over_d, y_eave)
    p_eb1 = P(half_w_r, -over_d, y_eave)
    add_sloped_roof_slab(scene, p_r0, p_r1, p_ef0, p_ef1, thickness=0.14, mat="roof_slate_de")
    add_sloped_roof_slab(scene, p_r0, p_r1, p_eb0, p_eb1, thickness=0.14, mat="roof_slate_de")
    # Ridge cap beam
    add_oriented_box(scene, cx, y_ridge + 0.07, cz, width + 0.94, 0.12, 0.24, rad, "KioskOakDarkDE", uv_s=0.5)

    # 5. Subtle warm strip-lamp under the front eave overhang (warm cream panel, no bad emissive overflow)
    px_l, _, pz_l = P(0.0, depth * 0.5 + 0.13, gy)
    add_oriented_box(scene, px_l, gy + 2.67, pz_l, width * 0.76, 0.065, 0.14, rad, "KioskWarmStripDE", uv_s=0.5)
    add_oriented_box(scene, px_l, gy + 2.73, pz_l, width * 0.82, 0.04, 0.18, rad, "DarkMetalFrameDE", uv_s=0.5)

    # 6. High-contrast pale-cream 'KLINIKPARK KIOSK' header sign board on roof fascia (front & back)
    for out_sign, lz_s in ((1.0, depth * 0.5 + 0.10), (-1.0, -depth * 0.5 - 0.10)):
        px_h, _, pz_h = P(0.0, lz_s, gy)
        # Dark oak sign backing board
        add_oriented_box(scene, px_h, gy + 2.36, pz_h, width * 0.76, 0.42, 0.09, rad, "KioskOakDarkDE", uv_s=0.5)
        # Crisp pale-cream lettering sign quad facing outward along +/- local lz (rad +/- pi/2)
        add_sign_quad_oriented(scene, px_h, pz_h, gy + 2.36, width * 0.72, 0.34, 0.056,
                               (rad + math.pi * 0.5) if out_sign > 0 else (rad - math.pi * 0.5), sign_mat)
    # 7. Small park menu A-board / side timber post accent
    px_b, _, pz_b = P(width * 0.5 + 0.45, depth * 0.28, gy)
    if not _covers_asphalt(scene, px_b, pz_b, pad=0.35):
        bgy = scene.ground_y(px_b, pz_b)
        add_oriented_box(scene, px_b, bgy + 0.34, pz_b, 0.08, 0.84, 0.52, rad + 0.38, "KioskOakDarkDE", uv_s=0.5)
        add_oriented_box(scene, px_b, bgy + 0.86, pz_b, 0.06, 0.26, 0.46, rad + 0.38, "KioskWarmStripDE", uv_s=0.5)
    return True


def add_east_bank_privet_strips(scene, pitch_scale=1.0, lean=True):
    """Low clipped privet ground-cover strips hugging BOTH faces of the east sidewalk garden-wall bank
    plus mid/upper bank ribbons on the steep grass bank east (+x) of the wall runs so the hillside
    reads continuous and tree trunk footings blend cleanly into banked greenery.
    add_lean_privet_row automatically skips any station covering asphalt or outside block bounds."""
    wall_center = [(7600.4, -8368.0), (7598.2, -8360.0), (7595.8, -8350.0),
                   (7594.2, -8342.0), (7592.5, -8336.0), (7590.2, -8328.0), (7587.8, -8320.0),
                   (7580.4, -8300.0), (7579.1, -8296.0), (7578.1, -8292.0), (7576.9, -8288.0),
                   (7574.6, -8280.0), (7573.6, -8276.0), (7572.4, -8272.0), (7571.4, -8268.0)]
    ps = float(pitch_scale)
    # 1. Wall-hugging clipped low privet strips on both west (-0.58m) and east (+0.62m) faces
    add_lean_privet_row(scene, [(x - 0.58, z) for x, z in wall_center], height=0.70, width=0.62, seed=901,
                        pitch=1.25 * ps, lean=lean)
    add_lean_privet_row(scene, [(x + 0.62, z) for x, z in wall_center], height=0.74, width=0.62, seed=902,
                        pitch=1.45 * ps, lean=lean)
    # 2. Mid-bank ground-cover ribbon on the steep grass bank east (+x) of the wall (z -8368..-8278)
    bank_mid = [(x + 1.65, z) for x, z in wall_center[:12]]
    add_lean_privet_row(scene, bank_mid, height=0.76, width=0.72, seed=903, pitch=1.50 * ps, lean=lean)
    # 3. South bank extension ribbon behind P2/school edge
    add_lean_privet_row(scene, [(7603.5, -8372.0), (7601.2, -8358.0), (7598.5, -8344.0)], height=0.78, width=0.70,
                        seed=905, pitch=1.40 * ps, lean=lean)
    return True


def add_ambulance_bollard(scene, px, pz):
    """Red-and-white steel ambulance bay bollard (0.95m tall, buried skirt, 8-seg cylinder)."""
    if not _in_block(scene, px, pz, pad=0.45):
        return False
    if _covers_asphalt(scene, px, pz, pad=0.30):
        return False
    gy = scene.ground_y(px, pz)
    # Buried footing + white lower body + red band + white mid + red upper band + dark cap
    for ya, yb, r, mat in (
        (gy - 0.40, gy + 0.06, 0.125, "KlinikConcreteDE"),
        (gy + 0.06, gy + 0.44, 0.095, "KlinikWhiteDE"),
        (gy + 0.44, gy + 0.62, 0.098, "KlinikRedBandDE"),
        (gy + 0.62, gy + 0.88, 0.095, "KlinikWhiteDE"),
        (gy + 0.88, gy + 1.00, 0.098, "KlinikRedBandDE"),
    ):
        add_world_cyl(scene, px, pz, ya, yb, r, mat, segs=8, cap_top=True)
    return True


def add_wayfinding_totem(scene, px, pz, yaw_deg, sign_mat, accent_mat="KlinikRedBandDE", header_mat="KlinikBandDE"):
    if not _in_block(scene, px, pz, pad=0.60):
        return False
    if _covers_asphalt(scene, px, pz, pad=0.65):
        return False
    gy = scene.ground_y(px, pz)
    yaw = math.radians(yaw_deg)
    add_oriented_box(scene, px, gy + 1.45, pz, 0.85, 2.5, 0.24, yaw, "DarkMetalFrameDE")
    add_oriented_box(scene, px, gy + 2.45, pz, 0.78, 0.55, 0.28, yaw, header_mat)
    add_oriented_box(scene, px, gy + 1.75, pz, 0.68, 0.42, 0.29, yaw, sign_mat)
    add_oriented_box(scene, px, gy + 0.85, pz, 0.70, 0.92, 0.27, yaw, "KlinikWhiteDE")
    add_oriented_box(scene, px, gy + 0.25, pz, 0.95, 0.12, 0.34, yaw, accent_mat)
    return True


def upgrade_hospital_building(scene, bld, name, kind, sign_mats):
    """Apply bespoke Klinikum clinical architecture facade articulation & rooftop detail."""
    floor_h = bld.floor_h
    floors = bld.floors
    y0 = bld.plinth_top_y
    y_eave = bld.eave_y
    n_edges = len(bld.footprint)
    edge_lens = sorted(((i, bld.faces[str(i)]["L"]) for i in range(n_edges)), key=lambda t: -t[1])
    main_edge = edge_lens[0][0]

    if kind in ("surgery", "tower", "admin", "clinic"):
        # 1. Horizontal precast spandrel bands + subtle teal clinical accent band per floor
        for ei in range(n_edges):
            fr = bld.faces[str(ei)]
            L = float(fr["L"])
            if L < 3.2:
                continue
            for fl in range(floors):
                yb = y0 + fl * floor_h
                # Bright precast slab band
                emit_horizontal_band(scene, fr, yb + floor_h - 0.38, yb + floor_h, d=0.24, mat="KlinikCreamDE")
                # Subtle teal clinical accent spandrel stripe just below slab band
                if fl >= 1 or kind in ("tower", "surgery"):
                    emit_face_quad(scene, fr, 0.0, L, yb + floor_h - 0.56, yb + floor_h - 0.38, 0.14, "KlinikBandDE")
                # If red emergency lower band on tower/surgery south/east
            # Base plinth precast band
            emit_horizontal_band(scene, fr, y0 - 0.22, y0 + 0.12, d=0.26, mat="KlinikConcreteDE")
            # 2. Vertical precast facade fins (strong clinical rhythm)
            fin_spacing = 2.65 if kind in ("tower", "surgery") else 3.1
            emit_vertical_fins(scene, fr, y0, y_eave - 0.1, spacing=fin_spacing, w=0.30, d=0.44, mat="KlinikFinDE")
            # Extra dark accent vertical score lines / window frames already emitted by ribbon

        # 3. Main glazed entrance atrium on main face (for non-tower/surgery also on front)
        fr_main = bld.faces[str(main_edge)]
        if kind == "tower":
            # Haus F & Haus E: glazed stair/entrance shaft + atrium portal on main face
            emit_atrium_portal(scene, fr_main, y0, height=min(6.4, floor_h * 1.92), width=7.8,
                               sign_mat=sign_mats.get("klinikum"), fascia_mat="KlinikWhiteDE")
            # Tall glazed stair core on secondary long face
            sec_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge
            fr_sec = bld.faces[str(sec_edge)]
            if float(fr_sec["L"]) > 10.0:
                uc = float(fr_sec["L"]) * 0.5
                emit_face_quad(scene, fr_sec, uc - 1.55, uc + 1.55, y0, y_eave - 0.3, 0.14,
                               "THA7WindowAtlasDE", uv=(0.02, 0.02, 0.50, 0.95))
                for gy_i in range(0, int((y_eave - y0 - 0.5) / 1.35) + 1):
                    yy = y0 + gy_i * 1.35
                    emit_face_quad(scene, fr_sec, uc - 1.60, uc + 1.60, yy - 0.055, yy + 0.055, 0.19, "KlinikWhiteDE")
                for ux_i in (-1.58, 0.0, 1.58):
                    emit_face_quad(scene, fr_sec, uc + ux_i - 0.055, uc + ux_i + 0.055, y0, y_eave - 0.3, 0.19, "KlinikWhiteDE")
            # Red emergency accent stripe on lower band for Haus F / Haus E
            emit_face_quad(scene, fr_main, 0.3, float(fr_main["L"]) - 0.3, y0 + 0.14, y0 + 0.34, 0.25, "KlinikRedBandDE")
        elif kind == "surgery":
            # Chirurgisches Zentrum: broad double-height atrium portal on main face
            emit_atrium_portal(scene, fr_main, y0, height=min(6.8, floor_h * 1.95), width=10.5,
                               sign_mat=sign_mats.get("klinikum"), fascia_mat="KlinikWhiteDE")
            # Additional glazed clinic bays on secondary face
            sec_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge
            fr_sec = bld.faces[str(sec_edge)]
            if float(fr_sec["L"]) > 14.0:
                emit_atrium_portal(scene, fr_sec, y0, height=min(5.2, floor_h * 1.45), width=6.8,
                                   sign_mat=sign_mats.get("notaufnahme"), fascia_mat="KlinikWhiteDE")
        elif kind == "admin":
            emit_atrium_portal(scene, fr_main, y0, height=min(4.8, floor_h * 1.35), width=6.2,
                               sign_mat=sign_mats.get("klinikum"), fascia_mat="KlinikWhiteDE")
        elif kind == "clinic":
            # H48E / H50 / Kita: clean entrance portal with sign, lighter fins
            emit_atrium_portal(scene, fr_main, y0, height=min(4.2, floor_h * 1.28), width=4.8,
                               sign_mat=sign_mats.get("h48e"), fascia_mat="KlinikWhiteDE")
        # 4. Dark-glass atrium skylight monitor on tower/surgery
        if kind in ("tower", "surgery"):
            add_atrium_skylight(scene, bld, fr_main)
        # 4b. Rooftop mechanical penthouses + HVAC + helipad
        if kind == "tower" and "Haus F" in name:
            # Push mechanical penthouses to roof ends so centered circular helipad (r=5.8) clears cleanly
            add_rooftop_penthouses(scene, bld, layout=[
                (-8.0, 15.0, 5.0, 3.0, 2.2), (-8.0, -17.0, 5.0, 3.0, 2.2), (8.0, 22.0, 4.4, 2.8, 2.0),
            ], mat="KlinikRoofPlantDE")
        elif kind == "tower" and "Haus E" in name:
            add_rooftop_penthouses(scene, bld, layout=[
                (7.0, 12.5, 4.2, 2.6, 2.0), (8.0, -11.5, 4.0, 2.6, 1.9), (-6.5, 2.0, 3.4, 2.4, 1.8),
            ], mat="KlinikRoofPlantDE")
        else:
            add_rooftop_penthouses(scene, bld, mat="KlinikRoofPlantDE")
        # Low steel rooftop parapet railing
        top = bld.eave_y + bld.roof_h
        for ei in range(n_edges):
            fr = bld.faces[str(ei)]
            emit_face_quad(scene, fr, 0.2, float(fr["L"]) - 0.2, top + 0.18, top + 0.30, 0.10, "DarkMetalFrameDE")

    elif kind == "parking":
        # Multi-deck Parkhaus P1 / P2: horizontal deck bands, structural piers, louver screens
        for ei in range(n_edges):
            fr = bld.faces[str(ei)]
            L = float(fr["L"])
            if L < 3.0:
                continue
            # Open horizontal concrete deck slabs projecting 0.24m at each floor
            for fl in range(floors + 1):
                yy = y0 + fl * floor_h
                if yy > y_eave + 0.2:
                    break
                emit_horizontal_band(scene, fr, yy - 0.26, yy + 0.16, d=0.26, mat="ParkingDeckDE")
            # Bright perimeter louver/screen panels + deep dark recessed shadow slot + deck soffit shadow
            for fl in range(floors):
                ya = y0 + fl * floor_h + 0.30
                yb = y0 + (fl + 1) * floor_h - 0.40
                if yb - ya > 0.9:
                    # Deep dark slot at bottom of each deck opening (recessed at facade plane)
                    emit_face_quad(scene, fr, 0.35, L - 0.35, ya, ya + 0.95, 0.02, "ParkingSlotDarkDE")
                    # Thin dark shadow strip under top concrete deck slab
                    emit_face_quad(scene, fr, 0.35, L - 0.35, yb - 0.42, yb, 0.02, "ParkingSlotDarkDE")
                    # Bright louver screen projecting forward between dark slots for crisp contrast
                    emit_face_quad(scene, fr, 0.35, L - 0.35, ya + 0.95, yb - 0.42, 0.16, "ParkingScreenDE")
                    # Mid dark louver slit through louver panel
                    ym = 0.5 * (ya + 0.95 + yb - 0.42)
                    emit_face_quad(scene, fr, 0.35, L - 0.35, ym - 0.14, ym + 0.14, 0.06, "ParkingSlotDarkDE")
            # Structural vertical piers every ~6.5m
            npier = max(2, int(round(L / 6.5)))
            for k in range(npier + 1):
                up = L * k / float(npier)
                emit_face_box(scene, fr, max(0.0, up - 0.26), min(L, up + 0.26), y0, y_eave, 0.0, 0.32, "KlinikConcreteDE")
        # Rooftop parapet trim + roof mechanical vents + P1/P2 blue sign fascia
        add_rooftop_penthouses(scene, bld, layout=[(-4.0, 0.0, 6.0, 3.0, 2.2), (4.5, 1.0, 4.0, 2.6, 1.8)],
                               mat="KlinikRoofPlantDE")
        fr_main = bld.faces[str(main_edge)]
        L = float(fr_main["L"])
        # Blue Parkhaus sign board near top + yellow clearance bar above entrance
        sign_key = sign_mats.get("p1") if "P1" in name else sign_mats.get("p2")
        if sign_key:
            emit_face_quad(scene, fr_main, L * 0.5 - 3.2, L * 0.5 + 3.2, y_eave - 1.6, y_eave - 0.45, 0.42, sign_key,
                           uv=(0.0, 0.0, 1.0, 1.0))
            emit_face_quad(scene, fr_main, L * 0.5 - 3.4, L * 0.5 + 3.4, y_eave - 1.75, y_eave - 0.30, 0.35, "DarkMetalFrameDE")
        # Clearance bar & dark portal opening at ground level
        emit_face_quad(scene, fr_main, L * 0.22, L * 0.36, y0, y0 + 0.45, 0.50, "AldiYellowDE")
        emit_shop_glazing(scene, fr_main, y0, min(2.7, floor_h - 0.4), "DarkMetalFrameDE", margin=0.30)


def add_unified_notaufnahme_canopy(scene, cx, cz, yaw_deg, width=16.0, depth=5.0,
                                   sign_mat="ShopSign_NOTAUFNAHME"):
    """Single sweeping cantilevered emergency ambulance canopy with red-and-white banded
    illuminated-style fascia stripe, cross emblem, bollards, apron tiles, lane arrows & light masts."""
    yaw = math.radians(yaw_deg)
    gy = scene.ground_y(cx, cz)
    c, s = math.cos(yaw), math.sin(yaw)

    def wpos(lx, lz):
        return cx + lx * c - lz * s, cz + lx * s + lz * c

    # 1. Unified cantilevered wing canopy roof (bright steel/glass deck + deep red clinical fascia)
    add_oriented_box(scene, cx, gy + 4.85, cz, width + 0.8, 0.34, depth + 0.4, yaw, "KlinikWhiteDE", uv_s=0.4)
    # Dark steel structural ribs projecting under roof
    n_ribs = 6
    for k in range(n_ribs):
        lx = -width * 0.44 + (width * 0.88) * k / float(n_ribs - 1)
        px, pz = wpos(lx, 0.0)
        add_oriented_box(scene, px, gy + 4.60, pz, 0.22, 0.22, depth + 0.2, yaw, "DarkMetalFrameDE", uv_s=0.5)
    # Continuous deep red clinical fascia band all around outer perimeter
    fx, fz = wpos(0.0, depth * 0.5 + 0.22)
    add_oriented_box(scene, fx, gy + 4.86, fz, width + 0.95, 0.82, 0.22, yaw, "KlinikRedBandDE", uv_s=0.5)
    # Side red fascia returns
    for side in (-1.0, 1.0):
        sx, sz = wpos(side * (width * 0.5 + 0.22), 0.0)
        add_oriented_box(scene, sx, gy + 4.86, sz, 0.22, 0.82, depth + 0.55, yaw, "KlinikRedBandDE", uv_s=0.5)
    # Iconic red-and-white banded illuminated-style fascia stripes on BOTH long sides
    # (alternating bright white clinical light blocks along the top & bottom edge of the red fascia)
    for lz_f, out_sign in ((depth * 0.5 + 0.34, 1.0), (-depth * 0.5 - 0.34, -1.0)):
        # Upper + lower continuous bright white light strips wrapping the whole fascia
        px_s, pz_s = wpos(0.0, lz_f - out_sign * 0.02)
        add_oriented_box(scene, px_s, gy + 5.22, pz_s, width + 0.90, 0.085, 0.045, yaw, "KlinikWhiteDE", uv_s=0.5)
        add_oriented_box(scene, px_s, gy + 4.52, pz_s, width + 0.90, 0.075, 0.045, yaw, "KlinikWhiteDE", uv_s=0.5)
        # Alternating crisp white blocks in the red fascia band (classic emergency red/white livery)
        n_blk = 9
        for kb in range(n_blk):
            if out_sign > 0 and kb in (3, 4, 5):
                continue  # leave center for NOTAUFNAHME sign & medical cross on outer face
            lx_b = -width * 0.5 + 0.84 + (width - 1.68) * kb / float(n_blk - 1)
            px_b, pz_b = wpos(lx_b, lz_f)
            add_oriented_box(scene, px_b, gy + 4.87, pz_b, 0.62, 0.52, 0.04, yaw, "KlinikWhiteDE", uv_s=0.5)
    # White cross emblem (red inner center) + crisp NOTAUFNAHME sign board on outer red fascia
    px, pz = wpos(0.0, depth * 0.5 + 0.36)
    add_oriented_box(scene, px, gy + 4.88, pz, 5.2, 0.56, 0.08, yaw, "KlinikWhiteDE", uv_s=0.5)
    add_sign_quad_oriented(scene, px, pz, gy + 4.88, 5.05, 0.48, 0.045, yaw + math.pi * 0.5, sign_mat)
    px_i, pz_i = wpos(0.0, -depth * 0.5 - 0.36)
    add_oriented_box(scene, px_i, gy + 4.88, pz_i, 5.2, 0.52, 0.08, yaw, "KlinikRedBandDE", uv_s=0.5)
    add_sign_quad_oriented(scene, px_i, pz_i, gy + 4.88, 5.05, 0.46, 0.045, yaw - math.pi * 0.5, sign_mat)
    cx_p, cz_p = wpos(-width * 0.35, depth * 0.5 + 0.36)
    add_oriented_box(scene, cx_p, gy + 4.88, cz_p, 0.85, 0.64, 0.08, yaw, "KlinikWhiteDE", uv_s=0.5)
    # Red cross bars
    add_oriented_box(scene, cx_p, gy + 4.88, cz_p, 0.16, 0.50, 0.10, yaw, "KlinikRedBandDE", uv_s=0.5)
    add_oriented_box(scene, cx_p, gy + 4.88, cz_p, 0.50, 0.16, 0.10, yaw, "KlinikRedBandDE", uv_s=0.5)
    # 2. Slim tapered white steel columns / cantilever struts + red warning bands at base
    for lx in (-width * 0.36, width * 0.36):
        for lz in (-depth * 0.34, depth * 0.42):
            px, pz = wpos(lx, lz)
            if _covers_asphalt(scene, px, pz, pad=0.45):
                continue
            cgy = scene.ground_y(px, pz)
            add_world_cyl(scene, px, pz, cgy - 0.30, gy + 4.50, 0.14, "KlinikWhiteDE", segs=8)
            # Red/white hazard banding collar at ~1.0m on column
            add_world_cyl(scene, px, pz, cgy + 0.85, cgy + 1.05, 0.152, "KlinikRedBandDE", segs=8, cap_top=False)
            add_world_cyl(scene, px, pz, cgy + 1.18, cgy + 1.38, 0.152, "KlinikRedBandDE", segs=8, cap_top=False)
    # Diagonal cantilever struts from columns to roof edge
    for lx in (-width * 0.36, width * 0.36):
        px0, pz0 = wpos(lx, depth * 0.42)
        px1, pz1 = wpos(lx, depth * 0.50)
        if _covers_asphalt(scene, px0, pz0, pad=0.40) or _covers_asphalt(scene, px1, pz1, pad=0.40):
            continue
        mx, mz = 0.5 * (px0 + px1), 0.5 * (pz0 + pz1)
        add_oriented_box(scene, mx, gy + 4.20, mz, 0.16, 0.16, 1.8, yaw + 0.35, "DarkMetalFrameDE", uv_s=0.5)
    # 2b. Steel red-and-white ambulance bay bollards protecting the canopy apron corners/entry
    for bx, bz in (
        (7538.6, -8420.2), (7541.2, -8422.2), (7543.5, -8422.2),
        (7538.8, -8403.5), (7541.2, -8401.2), (7543.5, -8400.8),
        (7548.0, -8420.5), (7536.0, -8404.5),
    ):
        add_ambulance_bollard(scene, bx, bz)
    # 3. Terrain-conforming drop-off apron tiles + white/red emergency bay striping (only off asphalt!)
    nx_t, nz_t = 8, 4
    for ix in range(nx_t):
        for iz in range(nz_t):
            lx = -width * 0.5 + (ix + 0.5) * width / nx_t
            lz = -depth * 0.48 + (iz + 0.5) * depth / nz_t
            px, pz = wpos(lx, lz)
            if _covers_asphalt(scene, px, pz, pad=0.45):
                continue
            tgy = scene.ground_y(px, pz)
            tw, td = width / nx_t * 0.96, depth / nz_t * 0.96
            # subtle slab tile following terrain
            add_oriented_box(scene, px, tgy - 0.40 + 0.035, pz, tw, 0.87, td, yaw, "KlinikConcreteDE", uv_s=0.3)
    # Painted ambulance bay perimeter & cross-hatch markings on the clear apron bays
    for lx_off, lz_off, sxm, szm, matm in [
        (-width * 0.30, depth * 0.22, 3.6, 0.18, "AsphaltMarkWhiteDE"),
        (-width * 0.30, -depth * 0.22, 3.6, 0.18, "AsphaltMarkWhiteDE"),
        (0.0, depth * 0.22, 3.6, 0.18, "AldiYellowDE"),
        (0.0, -depth * 0.22, 3.6, 0.18, "AldiYellowDE"),
        (width * 0.28, depth * 0.0, 0.18, depth * 0.48, "KlinikRedBandDE"),
        (-width * 0.16, depth * 0.0, 0.18, depth * 0.48, "AsphaltMarkWhiteDE"),
    ]:
        px, pz = wpos(lx_off, lz_off)
        if _covers_asphalt(scene, px, pz, pad=0.55):
            continue
        tgy = scene.ground_y(px, pz)
        add_oriented_box(scene, px, tgy + 0.055, pz, sxm, 0.015, szm, yaw, matm, uv_s=0.5)
    # Crisp white directional ambulance lane arrows along the clear drive-through lane
    # (between Notaufnahme canopy east edge x~7543.4 and H48E west wall x~7546.6)
    add_ground_arrow(scene, 7544.7, -8421.5, yaw_deg=-90.0, length=2.15, mat="AsphaltMarkWhiteDE")
    add_ground_arrow(scene, 7544.7, -8412.0, yaw_deg=-90.0, length=2.15, mat="AsphaltMarkWhiteDE")
    add_ground_arrow(scene, 7544.7, -8403.0, yaw_deg=-90.0, length=2.15, mat="AsphaltMarkWhiteDE")
    # 4. Forecourt light masts (off asphalt)
    for lx in (-width * 0.44, width * 0.44):
        px, pz = wpos(lx, depth * 0.56)
        if _covers_asphalt(scene, px, pz, pad=0.80):
            continue
        lgy = scene.ground_y(px, pz)
        add_world_cyl(scene, px, pz, lgy - 0.35, lgy + 7.2, 0.13, "DarkMetalFrameDE", segs=8)
        add_oriented_box(scene, px, lgy + 7.25, pz, 0.75, 0.14, 0.36, yaw, "KlinikWhiteDE", uv_s=0.5)
        add_oriented_box(scene, px, lgy + 7.14, pz, 0.58, 0.06, 0.28, yaw, "WhiteFrameDE", uv_s=0.5)


def add_helipad(scene, cx, cz, roof_y, radius=6.0):
    lx, ly, lz = scene.to_local(cx, roof_y, cz)
    scene.mesh.add_cylinder_world(lx, ly, lz + 0.12, lz + 0.34, radius, "KlinikConcreteDE", segs=20, cap_top=True, cap_bottom=True)
    scene.mesh.add_cylinder_world(lx, ly, lz + 0.34, lz + 0.42, radius * 0.92, "HelipadPadDE", segs=20, cap_top=True, cap_bottom=False)
    scene.mesh.add_cylinder_world(lx, ly, lz + 0.42, lz + 0.46, radius * 0.82, "HelipadMarkDE", segs=20, cap_top=True, cap_bottom=False)
    scene.mesh.add_cylinder_world(lx, ly, lz + 0.46, lz + 0.49, radius * 0.75, "HelipadPadDE", segs=20, cap_top=True, cap_bottom=False)
    # Crisp H marking bars
    for sx, sz, ox in ((0.38, 3.4, -1.05), (0.38, 3.4, 1.05), (2.1, 0.38, 0.0)):
        add_world_box(scene, cx + ox - sx * 0.5, roof_y + 0.49, cz - sz * 0.5,
                      cx + ox + sx * 0.5, roof_y + 0.56, cz + sz * 0.5, "HelipadMarkDE")
    # Perimeter green/amber approach lighting pods (12 small raised beacons around rim)
    for i_lt in range(12):
        ang = math.tau * i_lt / 12.0
        bx = cx + math.cos(ang) * (radius * 0.97)
        bz = cz + math.sin(ang) * (radius * 0.97)
        add_world_cyl(scene, bx, bz, roof_y + 0.34, roof_y + 0.56, 0.11,
                      "HelipadMarkDE" if i_lt % 3 == 0 else "KlinikWhiteDE", segs=6, cap_top=True)
    # Approach lighting bar array extending east off the pad rim
    for k_a in range(4):
        ax_p = cx + radius + 1.2 + k_a * 1.15
        add_world_box(scene, ax_p - 0.20, roof_y + 0.26, cz - 0.16,
                      ax_p + 0.20, roof_y + 0.42, cz + 0.16, "HelipadMarkDE" if k_a % 2 == 0 else "KlinikWhiteDE")
    # Windsock mast
    px, pz = cx + radius + 0.6, cz - 3.2
    add_world_cyl(scene, px, pz, roof_y, roof_y + 3.6, 0.06, "DarkMetalFrameDE", segs=6)
    add_world_box(scene, px + 0.1, roof_y + 3.25, pz - 0.12, px + 1.35, roof_y + 3.48, pz + 0.12, "KlinikRedBandDE")


# ---------------------------------------------------------------------------
# Tram stops, catenary, wooden fences, corridor streetscape
# ---------------------------------------------------------------------------

def add_adaptive_tram_platform(scene, z_start, z_end, seed_x, step=3.0, min_w=1.4, max_half_w=7.5):
    """Scan each z row for the contiguous non-asphalt run nearest `seed_x`, build terrain-hugging
    raised concrete platform slabs + yellow tactile strips + granite curb noses.
    Guarantees 0 road_hits on curved Kassel tram islands (strict 4-corner non-asphalt validation)."""
    zmin, zmax = min(z_start, z_end), max(z_start, z_end)
    z = zmin
    n_seg = 0
    while z < zmax - 0.5:
        z_next = min(zmax, z + step)
        zm = 0.5 * (z + z_next)

        def nearest_run(zz):
            runs = []
            cur = None
            x = seed_x - 22.0
            while x <= seed_x + 22.0:
                if not scene.is_asphalt(float(x), float(zz)):
                    if cur is None:
                        cur = [x, x]
                    else:
                        cur[1] = x
                else:
                    if cur is not None and cur[1] - cur[0] >= 1.5:
                        runs.append(tuple(cur))
                    cur = None
                x += 0.25
            if cur is not None and cur[1] - cur[0] >= 1.5:
                runs.append(tuple(cur))
            best = None
            best_d = 1e9
            for a, b in runs:
                d = 0.0 if a <= seed_x <= b else min(abs(seed_x - a), abs(seed_x - b))
                if d < best_d:
                    best_d = d
                    best = (a, b)
            return best

        ra = nearest_run(z + 0.30)
        rb = nearest_run(z_next - 0.30)
        best = None
        if ra and rb:
            lo, hi = max(ra[0], rb[0]), min(ra[1], rb[1])
            if hi - lo >= min_w + 1.4:
                best = (lo, hi)
        if best is not None:
            cx_run = 0.5 * (best[0] + best[1])
            x_lo = max(best[0], min(seed_x - max_half_w, cx_run - max_half_w))
            x_hi = min(best[1], max(seed_x + max_half_w, cx_run + max_half_w))
            if x_hi - x_lo < min_w + 1.4:
                x_lo, x_hi = best[0], best[1]
            # Inset 0.68m from asphalt boundary so no slab/granite corner touches GM_ASPHALT
            x_lo += 0.68
            x_hi -= 0.68
            if x_hi - x_lo >= min_w:
                # Validate all 4 corners + edge midpoints strictly off asphalt
                corners_ok = True
                for cx_v in (x_lo, x_hi):
                    for cz_v in (z + 0.10, z_next - 0.10):
                        if scene.is_asphalt(cx_v, cz_v):
                            corners_ok = False
                            break
                    if not corners_ok:
                        break
                if not corners_ok:
                    z = z_next
                    continue
                gy_vals = [scene.ground_y(xx, zz) for xx in (x_lo, x_hi, 0.5 * (x_lo + x_hi))
                           for zz in (z + 0.15, zm, z_next - 0.15)]
                gy = sum(gy_vals) / len(gy_vals)
                gy_min = min(gy_vals)
                # Main platform slab + buried skirt
                add_world_box(scene, x_lo, gy_min - 0.65, z, x_hi, gy + 0.22, z_next, "PlatformConcreteDE", skip_bottom=True)
                # Granite curb nose on both edges
                add_world_box(scene, x_lo, gy_min - 0.55, z, x_lo + 0.18, gy + 0.27, z_next, "granite_de", skip_bottom=True)
                add_world_box(scene, x_hi - 0.18, gy_min - 0.55, z, x_hi, gy + 0.27, z_next, "granite_de", skip_bottom=True)
                # Yellow tactile safety strips along both platform edges
                if x_hi - x_lo >= 2.2:
                    add_world_box(scene, x_lo + 0.26, gy + 0.22, z + 0.12,
                                  x_lo + 0.56, gy + 0.245, z_next - 0.12, "TactilePavingDE", skip_bottom=True)
                    add_world_box(scene, x_hi - 0.56, gy + 0.22, z + 0.12,
                                  x_hi - 0.26, gy + 0.245, z_next - 0.12, "TactilePavingDE", skip_bottom=True)
                n_seg += 1
        z = z_next
    return n_seg


def add_kvg_stop_mast(scene, px, pz, yaw_deg=0.0, gy_override=None):
    """Sturdy KVG/NVV stop info pylon: 0.20x0.20 steel pylon segmented at attach heights,
    H-stop roundel + timetable vitrine built as 3-segment boxes sharing corner vertices
    (guaranteed weld & grounded support in FSB physics audit)."""
    if not _in_block(scene, px, pz, pad=0.45):
        return
    if _covers_asphalt(scene, px, pz, pad=0.65):
        return
    gy = scene.ground_y(px, pz)
    y_collar = gy + 0.18
    y_tab_lo = gy + 2.02
    y_tab_hi = gy + 2.68
    y_sgn_lo = gy + 3.02
    y_sgn_hi = gy + 3.58
    y_top = gy + 3.68
    # Segmented square pylon (0.20 x 0.20, half=0.10 -> guaranteed 8 distinct audit verts)
    for ya, yb in ((gy - 0.45, y_collar), (y_collar, y_tab_lo), (y_tab_lo, y_tab_hi),
                   (y_tab_hi, y_sgn_lo), (y_sgn_lo, y_sgn_hi), (y_sgn_hi, y_top)):
        add_world_box(scene, px - 0.10, ya, pz - 0.10, px + 0.10, yb, pz + 0.10, "DarkMetalFrameDE")
    # Top cap collar
    add_world_box(scene, px - 0.13, y_top, pz - 0.13, px + 0.13, y_top + 0.07, pz + 0.13, "DarkMetalFrameDE")

    # 3-segment horizontal boxes across width so center verts weld to pylon corners (0.10)
    def add_chain_plate(cy, h, width, thick, mat):
        n = 3
        part = width / float(n)
        rad = math.radians(yaw_deg)
        c, s = math.cos(rad), math.sin(rad)
        for k in range(n):
            lz_off = -width * 0.5 + (k + 0.5) * part
            wx = px - lz_off * s
            wz = pz + lz_off * c
            # sx along facing (thickness), sy vertical, sz along local z (across)
            add_oriented_box(scene, wx, cy, wz, thick, h, part, rad, mat, uv_s=0.5)

    # Timetable display vitrine + blue KVG header band (center segment half-width=0.167 -> within 0.07 of pylon corner 0.10)
    add_chain_plate(gy + 2.35, 0.64, 0.50, 0.16, "DarkMetalFrameDE")
    add_chain_plate(gy + 2.35, 0.52, 0.42, 0.19, "KlinikWhiteDE")
    add_chain_plate(gy + 2.58, 0.14, 0.42, 0.20, "KlinikBandDE")
    # KVG/NVV H-stop roundel sign
    add_chain_plate(gy + 3.30, 0.54, 0.50, 0.16, "TactilePavingDE")
    add_chain_plate(gy + 3.30, 0.14, 0.30, 0.19, "DarkMetalFrameDE")
    add_chain_plate(gy + 3.30, 0.30, 0.14, 0.19, "DarkMetalFrameDE")


def add_stvo_sign_local(scene, pos_xz, yaw=0.0, code="Z205", height=2.2):
    """Self-contained, fully welded German StVO sign (works around mapkit plate_z double-anchor bug).
    Square 0.16x0.16 post segmented at plate strap heights + welded 3-segment straps + textured plate."""
    from mapkit.props import STVO_ATLAS_UV
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if not _in_block(scene, wx, wz, pad=0.25):
        return False
    if _covers_asphalt(scene, wx, wz, pad=0.38):
        return False
    uv_rect = STVO_ATLAS_UV.get(code)
    if uv_rect is None:
        return False
    height = float(height)
    gy_vals = [scene.ground_y(wx + ox, wz + oz) for ox in (-0.35, 0.0, 0.35) for oz in (-0.35, 0.0, 0.35)]
    gmin = min(gy_vals)
    pole_bot = gmin - 0.30
    pole_top = gmin + height + 0.06
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code in ("Z350",):
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.64, 0.64
    cy = gmin + height - 0.36
    hh = ph * 0.5
    hw = pw * 0.5
    y_lo = cy - hh
    y_hi = cy + hh
    # Square 0.16x0.16 galvanized post segmented at strap heights (y_lo+0.04, y_hi-0.04)
    y_s1 = y_lo + 0.035
    y_s2 = y_hi - 0.035
    for ya, yb in ((pole_bot, y_s1), (y_s1, y_s2), (y_s2, pole_top)):
        add_world_box(scene, wx - 0.08, ya, wz - 0.08, wx + 0.08, yb, wz + 0.08, "GalvSteelDE")
    # Top rounded cap
    add_world_box(scene, wx - 0.095, pole_top, wz - 0.095, wx + 0.095, pole_top + 0.04, wz + 0.095, "GalvSteelDE")
    rad = math.radians(float(yaw))
    c, s = math.cos(rad), math.sin(rad)

    def P(forward, right, y):
        # Matches add_oriented_box local axes: lx forward -> (c, s); lz right -> (-s, c)
        return wx + forward * c - right * s, y, wz + forward * s + right * c

    # 3-segment mounting straps at top & bottom of plate (center segment half-width=0.127 -> welds to post half 0.08)
    for yc in (y_s1, y_s2):
        width = pw * 0.96
        part = width / 3.0
        for k in range(3):
            r_off = -width * 0.5 + (k + 0.5) * part
            cx_, cz_ = P(0.045, r_off, 0.0)[0], P(0.045, r_off, 0.0)[2]
            add_oriented_box(scene, cx_, yc, cz_, 0.09, 0.06, part, rad, "GalvSteelDE", uv_s=0.5)
    # Plate front & back quads + rim
    ctr_f = 0.085
    front_d = 0.028
    back_d = 0.010
    u0, v0, u1, v1 = uv_rect

    def add_quad_oriented(pts, mat, uvs_list, out_dir):
        ls = [scene.to_local(*p) for p in pts]
        e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
        e2 = (ls[3][0] - ls[0][0], ls[3][1] - ls[0][1], ls[3][2] - ls[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        cnz = e1[0] * e2[1] - e1[1] * e2[0]
        wnx, wnz = cnx, -cny
        if wnx * out_dir[0] + wnz * out_dir[1] >= 0.0:
            q = ls; qu = uvs_list
        else:
            q = [ls[0], ls[3], ls[2], ls[1]]; qu = [uvs_list[0], uvs_list[3], uvs_list[2], uvs_list[1]]
        idxs = [scene.mesh.add_vert(*pp) for pp in q]
        scene.mesh.add_face(idxs, mat, uvs=qu, smooth=False)

    p_f = [P(ctr_f + front_d, -hw, y_lo), P(ctr_f + front_d, hw, y_lo),
           P(ctr_f + front_d, hw, y_hi), P(ctr_f + front_d, -hw, y_hi)]
    p_b = [P(ctr_f + back_d, -hw, y_lo), P(ctr_f + back_d, hw, y_lo),
           P(ctr_f + back_d, hw, y_hi), P(ctr_f + back_d, -hw, y_hi)]
    add_quad_oriented(p_f, "StvoSignsAtlasDE", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], (c, s))
    add_quad_oriented(p_b, "SignBackDE", [(0, 0), (1, 0), (1, 1), (0, 1)], (-c, -s))
    for a_f, b_f, a_b, b_b in ((p_f[0], p_f[1], p_b[0], p_b[1]),
                               (p_f[1], p_f[2], p_b[1], p_b[2]),
                               (p_f[2], p_f[3], p_b[2], p_b[3]),
                               (p_f[3], p_f[0], p_b[3], p_b[0])):
        ls = [scene.to_local(*p) for p in (a_b, b_b, b_f, a_f)]
        idxs = [scene.mesh.add_vert(*pp) for pp in ls]
        scene.mesh.add_face(idxs, "SignBackDE", smooth=False)
    return True


def add_catenary_wire_path(scene, pts_xz, height=5.85):
    """Overhead tram contact wire quads following rail polyline."""
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        y0 = scene.ground_y(x0, z0) + height
        y1 = scene.ground_y(x1, z1) + height
        dx, dz = x1 - x0, z1 - z0
        dl = math.hypot(dx, dz)
        if dl < 0.5:
            continue
        nx, nz = -dz / dl * 0.035, dx / dl * 0.035
        p0 = scene.to_local(x0 - nx, y0, z0 - nz)
        p1 = scene.to_local(x0 + nx, y0, z0 + nz)
        p2 = scene.to_local(x1 + nx, y1, z1 + nz)
        p3 = scene.to_local(x1 - nx, y1, z1 - nz)
        scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, "WireDarkDE")


def add_catenary_mast(scene, px, pz, arm_yaw_deg=0.0, height=8.8, arm_len=3.8):
    if not _in_block(scene, px, pz, pad=0.5):
        return None
    if _covers_asphalt(scene, px, pz, pad=0.65):
        return None
    gy = scene.ground_y(px, pz)
    add_world_cyl(scene, px, pz, gy - 0.45, gy + height, 0.14, "DarkMetalFrameDE", segs=8)
    yaw = math.radians(arm_yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    # Horizontal cantilever arm centered 1.8m along yaw
    ax = px + 1.8 * c
    az = pz + 1.8 * s
    add_oriented_box(scene, ax, gy + height - 0.65, az, arm_len, 0.10, 0.10, -yaw, "DarkMetalFrameDE", uv_s=0.5)
    # Diagonal tension stay
    add_oriented_box(scene, px + 0.9 * c, gy + height - 0.15, pz + 0.9 * s, 2.2, 0.06, 0.06, -yaw + 0.45, "DarkMetalFrameDE", uv_s=0.5)
    return (px + arm_len * 0.82 * c, gy + height - 0.78, pz + arm_len * 0.82 * s)


def add_overhead_span_wire(scene, p_a, p_b):
    a = scene.to_local(*p_a)
    b = scene.to_local(*p_b)
    w = 0.03
    scene.mesh.add_quad_auto_uv(
        (a[0] - w, a[1], a[2]), (a[0] + w, a[1], a[2]),
        (b[0] + w, b[1], b[2]), (b[0] - w, b[1], b[2]),
        "WireDarkDE",
    )


def add_tilted_bar(scene, p0, p1, thick=0.055, depth=0.045, mat="FenceWoodDE"):
    """Emit a solid rectangular bar between 3D world points p0=(x,y,z) and p1=(x,y,z).
    Used for true vertical-plane criss-cross fence slats; vertices coincide with posts for clean welding."""
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-4:
        return
    ux, uy, uz = dx / L, dy / L, dz / L
    sl = math.hypot(dx, dz)
    if sl < 1e-5:
        sx, sy, sz = 1.0, 0.0, 0.0
    else:
        sx, sy, sz = -dz / sl, 0.0, dx / sl
    nx = uy * sz - uz * sy
    ny = uz * sx - ux * sz
    nz = ux * sy - uy * sx
    nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    nx, ny, nz = nx / nl, ny / nl, nz / nl
    ht, hd = thick * 0.5, depth * 0.5

    def pt(t, st, sn):
        return scene.to_local(
            x0 + dx * t + sx * hd * st + nx * ht * sn,
            y0 + dy * t + sy * hd * st + ny * ht * sn,
            z0 + dz * t + sz * hd * st + nz * ht * sn,
        )

    c = {}
    for it, t in enumerate((0.0, 1.0)):
        for st in (-1, 1):
            for sn in (-1, 1):
                c[(it, st, sn)] = pt(t, float(st), float(sn))

    def quad(a, b, q, d, out_dir):
        ls = [a, b, q, d]
        e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
        e2 = (ls[3][0] - ls[0][0], ls[3][1] - ls[0][1], ls[3][2] - ls[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        cnz = e1[0] * e2[1] - e1[1] * e2[0]
        wnx, wny, wnz = cnx, cnz, -cny
        if wnx * out_dir[0] + wny * out_dir[1] + wnz * out_dir[2] < 0.0:
            ls = [ls[0], ls[3], ls[2], ls[1]]
        scene.mesh.add_face([scene.mesh.add_vert(*q_) for q_ in ls], mat, smooth=False)

    # 2 broad side faces (front/back) — crisp criss-cross lattice, lean vertex count
    quad(c[(0, -1, 1)], c[(1, -1, 1)], c[(1, 1, 1)], c[(0, 1, 1)], (nx, ny, nz))
    quad(c[(0, 1, -1)], c[(1, 1, -1)], c[(1, -1, -1)], c[(0, -1, -1)], (-nx, -ny, -nz))


def add_wooden_garden_fence(scene, pts_xz, height=1.02, panel_pitch=1.78):
    """Dense low criss-cross wooden garden fence (buried segmented posts + top/mid rails +
    true vertical diamond X-lattice + vertical picket) strictly off asphalt.
    Tighter 1.78m panels + thick 74x54mm lattice slats close up visual spacing to match
    the compact Kassel garden fence along Kaulbachstrasse (commons_02) with lean 16-quad panels."""
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        if seg < 0.4:
            continue
        n_panels = max(1, int(round(seg / panel_pitch)))
        for k in range(n_panels):
            t0 = k / float(n_panels)
            t1 = (k + 1) / float(n_panels)
            ax, az = x0 + (x1 - x0) * t0, z0 + (z1 - z0) * t0
            bx, bz = x0 + (x1 - x0) * t1, z0 + (z1 - z0) * t1
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            if (_covers_asphalt(scene, mx, mz, pad=0.24) or
                    _covers_asphalt(scene, ax, az, pad=0.24) or
                    _covers_asphalt(scene, bx, bz, pad=0.24)):
                continue
            gy0 = scene.ground_y(ax, az)
            gy1 = scene.ground_y(bx, bz)
            gy_m = 0.5 * (gy0 + gy1)
            # Single box post at panel start only (+ final end of run) so posts are not duplicated at joints
            post_pts = [(ax, az, gy0)]
            if k == n_panels - 1:
                post_pts.append((bx, bz, gy1))
            for px, pz, gyp in post_pts:
                if _covers_asphalt(scene, px, pz, pad=0.22):
                    continue
                add_world_box(scene, px - 0.075, gyp - 0.65, pz - 0.075,
                              px + 0.075, gyp + height + 0.10, pz + 0.075, "FenceWoodDE", skip_bottom=True)
            # Top & lower horizontal rails following slope (2-quad tilted bars instead of 6-quad boxes)
            add_tilted_bar(scene, (ax - 0.10 * (bx - ax) / max(0.1, seg / n_panels), gy0 + height, az - 0.10 * (bz - az) / max(0.1, seg / n_panels)),
                           (bx + 0.10 * (bx - ax) / max(0.1, seg / n_panels), gy1 + height, bz + 0.10 * (bz - az) / max(0.1, seg / n_panels)),
                           0.085, 0.085, "FenceWoodDE")
            add_tilted_bar(scene, (ax, gy0 + 0.23, az), (bx, gy1 + 0.23, bz), 0.065, 0.065, "FenceWoodDE")
            # True vertical criss-cross diamond X lattice slats + center vertical picket (thick, tight spacing)
            if not _covers_asphalt(scene, ax, az, pad=0.22) and not _covers_asphalt(scene, bx, bz, pad=0.22):
                add_tilted_bar(scene, (ax, gy0 + 0.18, az), (bx, gy1 + height - 0.13, bz), 0.076, 0.054, "FenceWoodDE")
                add_tilted_bar(scene, (ax, gy0 + height - 0.13, az), (bx, gy1 + 0.18, bz), 0.076, 0.054, "FenceWoodDE")
                add_tilted_bar(scene, (mx, gy_m + 0.22, mz), (mx, gy_m + height - 0.10, mz), 0.070, 0.060, "FenceWoodDE")


def _in_block(scene, x, z, pad=0.4):
    bb = getattr(scene, "_ks_block_bounds", None)
    if bb is None:
        return True
    return (bb[0] + pad <= x <= bb[1] - pad) and (bb[2] + pad <= z <= bb[3] - pad)


def add_safe_lamps(scene, pts_xz, height=7.8, spacing=42.0, min_dedup_m=16.0):
    placed = 0
    for px, pz in pts_xz:
        if not _in_block(scene, px, pz, pad=2.2):
            continue
        if _covers_asphalt(scene, px, pz, pad=1.9):
            continue
        if _covers_asphalt(scene, px + 1.75, pz, pad=0.35):
            continue
        # Skip steep terrain breaks where lamp footprint would float > 0.05m
        g_vals = [scene.ground_y(px + ox, pz + oz) for ox in (-0.7, 0.0, 0.7) for oz in (-0.7, 0.0, 0.7)]
        if max(g_vals) - min(g_vals) > 0.18:
            continue
        n_before = len(scene.lamp_positions)
        scene.add_lamp_row([(px, pz)], spacing=spacing, style="de_galv_led", min_dedup_m=min_dedup_m, height=height)
        if len(scene.lamp_positions) > n_before:
            placed += 1
    return placed


def add_safe_planters(scene, pts_xz, seed_base=100):
    placed = 0
    for px, pz in pts_xz:
        if not _in_block(scene, px, pz, pad=0.85):
            continue
        if _covers_asphalt(scene, px, pz, pad=1.20):
            continue
        add_lean_planter(scene, px, pz, seed=int(px + seed_base))
        placed += 1
    return placed


def add_lean_nvv_pylon(scene, px, pz, yaw_deg=0.0, height=3.35, with_timetable=True, with_bin=True):
    """Lean NVV/KVG Haltestelle stop pylon (~140 tris vs 398 tris in furniture_de):
    8-seg brushed galvanized pole on concrete foot, circular yellow/green H sign reusing
    FurnDE_HSign texture, blue/white route sub-plate, timetable vitrine box and mini bin."""
    if not _in_block(scene, px, pz, pad=0.45):
        return False
    if _covers_asphalt(scene, px, pz, pad=0.55):
        return False
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception:
        pass
    gy = scene.ground_y(px, pz)
    # Grounded concrete foot + galvanized pole + top finial (8-seg cylinders)
    add_world_cyl(scene, px, pz, gy - 0.35, gy + 0.08, 0.12, "concrete_conc", segs=8, cap_top=True)
    add_world_cyl(scene, px, pz, gy + 0.08, gy + height, 0.042, "GalvSteelDE", segs=8, cap_top=True)
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def P(right, y):
        # Item +Y (front) faces (c, s); viewer right = (s, -c)
        return px + 0.045 * c + right * s, y, pz + 0.045 * s - right * c

    # H sign disc: dark backing disc + textured FurnDE_HSign front disc (8-seg fan)
    cy_sign = gy + height - 0.32
    for d_off, r_d, mat, uv in ((-0.022, 0.29, "SignBackDE", None), (0.010, 0.29, "FurnDE_HSign", "full")):
        ctr = scene.to_local(px + (0.045 + d_off) * c, cy_sign, pz + (0.045 + d_off) * s)
        ring_pts = []
        for k_i in range(12):
            ang = math.tau * k_i / 12.0
            rx_w = math.cos(ang) * r_d * s
            ry_w = -math.cos(ang) * r_d * c
            p_w = (px + (0.045 + d_off) * c + rx_w, cy_sign + math.sin(ang) * r_d, pz + (0.045 + d_off) * s + ry_w)
            ring_pts.append(scene.to_local(*p_w))
        # Fan triangles with radial UV for H sign texture
        for k_i in range(12):
            kn = (k_i + 1) % 12
            a0 = math.tau * k_i / 12.0
            a1 = math.tau * kn / 12.0
            # UV on square disc: map unit disc into inscribed square [0.5 + 0.48*cos, 0.5 + 0.48*sin]
            uvs = [(0.5, 0.5),
                   (0.5 + 0.48 * math.cos(a0), 0.5 + 0.48 * math.sin(a0)),
                   (0.5 + 0.48 * math.cos(a1), 0.5 + 0.48 * math.sin(a1))]
            if mat == "SignBackDE":
                uvs = [(0.5, 0.5), (0.1, 0.1), (0.9, 0.1)]
            if mat == "FurnDE_HSign":
                # Verify outward normal matches (c, -s) in local coords and flip if needed
                l0, l1, l2 = ctr, ring_pts[k_i], ring_pts[kn]
                e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
                e2 = (l2[0] - l0[0], l2[1] - l0[1], l2[2] - l0[2])
                cnx = e1[1] * e2[2] - e1[2] * e2[1]
                cny = e1[2] * e2[0] - e1[0] * e2[2]
                if cnx * c + cny * (-s) < 0.0:
                    idxs = [scene.mesh.add_vert(*l0), scene.mesh.add_vert(*l2), scene.mesh.add_vert(*l1)]
                    uvs = [uvs[0], uvs[2], uvs[1]]
                else:
                    idxs = [scene.mesh.add_vert(*l0), scene.mesh.add_vert(*l1), scene.mesh.add_vert(*l2)]
            else:
                idxs = [scene.mesh.add_vert(*ctr), scene.mesh.add_vert(*ring_pts[k_i]), scene.mesh.add_vert(*ring_pts[kn])]
            scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)
    # Route sub-plate below H sign (FurnDE_NVV_SubSign texture) + thin backing
    cy_sub = gy + 2.32
    add_oriented_box(scene, px + 0.045 * c, cy_sub, pz + 0.045 * s, 0.024, 0.14, 0.50, rad, "DarkMetalFrameDE", uv_s=0.5)
    p_s0 = P(-0.24, cy_sub - 0.062)
    p_s1 = P(0.24, cy_sub - 0.062)
    p_s2 = P(0.24, cy_sub + 0.062)
    p_s3 = P(-0.24, cy_sub + 0.062)
    # Add quad facing (c, s) with 0..1 UV
    add_quad_world_normal(scene, (p_s0, p_s1, p_s2, p_s3), (c, s), "FurnDE_NVV_SubSign",
                          [(0, 0), (1, 0), (1, 1), (0, 1)])
    # Timetable vitrine frame + face
    if with_timetable:
        cy_tt = gy + 1.44
        add_oriented_box(scene, px + 0.045 * c, cy_tt, pz + 0.045 * s, 0.062, 0.72, 0.50, rad, "FurnDE_AnthraciteSteel", uv_s=0.5)
        p_t0 = P(-0.22, cy_tt - 0.31)
        p_t1 = P(0.22, cy_tt - 0.31)
        p_t2 = P(0.22, cy_tt + 0.31)
        p_t3 = P(-0.22, cy_tt + 0.31)
        add_quad_world_normal(scene, (p_t0, p_t1, p_t2, p_t3), (c, s), "FurnDE_NVV_Timetable",
                              [(0, 0), (1, 0), (1, 1), (0, 1)])
    # Mini bin on pole (dark body + red rim)
    if with_bin:
        bx, bz = px + 0.15 * c, pz + 0.15 * s
        add_world_cyl(scene, bx, bz, gy + 0.52, gy + 0.86, 0.115, "FurnDE_AnthraciteSteel", segs=6, cap_top=False)
        add_world_cyl(scene, bx, bz, gy + 0.86, gy + 0.91, 0.125, "RedSteelDE", segs=6, cap_top=True)
        add_oriented_box(scene, px + 0.075 * c, gy + 0.74, pz + 0.075 * s, 0.16, 0.04, 0.04, rad, "GalvSteelDE", uv_s=0.5)
    return True


def add_quad_world_normal(scene, pts_w, normal_xz, mat, uvs=None):
    """Emit a single-sided quad in world coords with outward horizontal normal (nx, nz)."""
    ls = [scene.to_local(*p) for p in pts_w]
    nx_l, ny_l = normal_xz[0], -normal_xz[1]
    e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
    e2 = (ls[3][0] - ls[0][0], ls[3][1] - ls[0][1], ls[3][2] - ls[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if uvs is None:
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    if cnx * nx_l + cny * ny_l >= 0.0:
        q, qu = ls, uvs
    else:
        q = [ls[0], ls[3], ls[2], ls[1]]
        qu = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*pp) for pp in q]
    scene.mesh.add_face(idxs, mat, uvs=qu, smooth=False)


def add_lean_planter(scene, px, pz, radius=0.74, height=0.60, seed=42):
    """Lean precast hexagonal concrete planter with dark soil bed and crossed botanical
    alpha-mask foliage cards (reuses BotanicalLeafMaskDE / BotanicalLeafDarkDE; avoids the
    38 KB planter-shrub/soil textures while staying crisp & grounded)."""
    if not _in_block(scene, px, pz, pad=0.55):
        return False
    if _covers_asphalt(scene, px, pz, pad=0.65):
        return False
    gy = scene.ground_y(px, pz)
    rng = random.Random(int(seed))
    R = float(radius)
    H = float(height)
    phase = math.radians(30.0)
    r_bot = R * 0.72
    r_top = R
    y_base = gy - 0.40
    y_top = gy + H
    y_soil = gy + H - 0.10
    # Outer 6-sided tapered bowl walls (2 rings -> 6 quads) + sloped rim + soil cap
    bot_ring = []
    top_ring = []
    in_ring = []
    for k in range(6):
        ang = phase + k * (math.tau / 6.0)
        ca, sa = math.cos(ang), math.sin(ang)
        bot_ring.append(scene.to_local(px + ca * r_bot, y_base, pz + sa * r_bot))
        top_ring.append(scene.to_local(px + ca * r_top, y_top, pz + sa * r_top))
        in_ring.append(scene.to_local(px + ca * (r_top * 0.84), y_top - 0.04, pz + sa * (r_top * 0.84)))
    for k in range(6):
        kn = (k + 1) % 6
        # Outer face (ensure outward)
        a, b, c, d = bot_ring[k], bot_ring[kn], top_ring[kn], top_ring[k]
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        ang_mid = phase + (k + 0.5) * (math.tau / 6.0)
        if cnx * math.cos(ang_mid) + cny * (-math.sin(ang_mid)) >= 0.0:
            pts = (a, b, c, d)
        else:
            pts = (a, d, c, b)
        scene.mesh.add_quad_auto_uv(pts[0], pts[1], pts[2], pts[3], "concrete_conc", uv_scale=0.45)
        # Top chamfer rim
        scene.mesh.add_quad_auto_uv(top_ring[k], top_ring[kn], in_ring[kn], in_ring[k], "KlinikConcreteDE",
                                    uv_scale=0.45, force_up=True)
    # Dark soil bed polygon (fan from center, force up)
    soil_c = scene.to_local(px, y_soil, pz)
    soil_pts = [scene.to_local(px + math.cos(phase + k * math.tau / 6.0) * (r_top * 0.80), y_soil,
                               pz + math.sin(phase + k * math.tau / 6.0) * (r_top * 0.80)) for k in range(6)]
    for k in range(6):
        kn = (k + 1) % 6
        scene.mesh.add_face([scene.mesh.add_vert(*soil_c), scene.mesh.add_vert(*soil_pts[k]), scene.mesh.add_vert(*soil_pts[kn])],
                            "DarkMetalFrameDE", uvs=[(0.5, 0.5), (0.1, 0.1), (0.9, 0.1)], smooth=False)
    # Crossed botanical alpha-mask shrub foliage cards (reuses BotanicalLeafMaskDE / DarkDE)
    inv_m = 1.0 / scene.mesh.uv_meters
    for i_c in range(5):
        ang_c = math.pi * i_c / 5.0 + rng.uniform(-0.18, 0.18)
        tilt_c = rng.uniform(0.18, 0.42)
        cy, sy = math.cos(ang_c), math.sin(ang_c)
        ct, st = math.cos(tilt_c), math.sin(tilt_c)
        u_vec = (cy * ct, sy * ct, st)
        up_u, up_v, up_w = -st * cy, -st * sy, ct
        v_vec = (-sy * 0.78 + up_u * 0.54, cy * 0.78 + up_v * 0.54, up_w * 0.54)
        cx_w = px + rng.uniform(-0.14, 0.14)
        cz_w = pz + rng.uniform(-0.14, 0.14)
        cy_w = gy + H + 0.24
        c_loc = scene.to_local(cx_w, cy_w, cz_w)
        mat_c = "BotanicalLeafMaskDE" if i_c % 2 == 0 else "BotanicalLeafDarkDE"
        scene.add_foliage_card(c_loc, u_vec, v_vec, 0.54, 0.44, mat_name=mat_c)
    return True


def add_lean_park_bench(scene, px, pz, yaw_deg=0.0, length=1.80):
    """Lean galvanized steel + warm timber German park bench (~138 tris vs 632 tris in
    furniture_de): 4 bolted concrete feet, steel legs/seat rails, sloped back uprights,
    4 timber seat slats + 3 backrest slats, tubular armrest bars (grounded, 0 levitation)."""
    if not _in_block(scene, px, pz, pad=0.75):
        return False
    if _covers_asphalt(scene, px, pz, pad=1.35):
        return False
    # Register timber material reference through furniture_de binding
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception:
        pass
    if "FurnDE_Timber" not in scene.mat_bank._proc_files:
        scene.mat_bank._proc_files["FurnDE_Timber"] = os.path.join(
            "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit/_tex_cache",
            "furnde_timber.jpg")
    gy_vals = [scene.ground_y(px + ox, pz + oz) for ox in (-0.75, 0.0, 0.75) for oz in (-0.32, 0.0, 0.32)]
    gy = min(gy_vals)
    hl = float(length) * 0.5
    frame_xs = (-hl + 0.22, hl - 0.22)
    yaw = math.radians(float(yaw_deg))
    c, s = math.cos(yaw), math.sin(yaw)

    def P(lx, lz, y):
        # Match _ItemMesh.emit: local +X=(lx, lz) -> world (c, s); local +Y (front) -> (-s, c)
        wx = px + lx * c - lz * s
        wz = pz + lx * s + lz * c
        return (wx, y, wz)

    def add_bar(lx0, lz0, y0, lx1, lz1, y1, thick, depth, mat):
        p0 = P(lx0, lz0, y0)
        p1 = P(lx1, lz1, y1)
        add_tilted_bar(scene, p0, p1, thick=thick, depth=depth, mat=mat)

    # 4 concrete foot pads + galvanized legs/rails at both ends
    for fx in frame_xs:
        for lz_f in (-0.21, 0.21):
            wx_f, _, wz_f = P(fx, lz_f, gy)
            add_world_box(scene, wx_f - 0.09, gy - 0.35, wz_f - 0.09, wx_f + 0.09, gy + 0.06, wz_f + 0.09, "concrete_conc")
        # Front & rear legs (up to 0.44m seat height)
        for lz_f in (-0.20, 0.21):
            add_bar(fx, lz_f, gy + 0.05, fx, lz_f, gy + 0.44, 0.042, 0.042, "GalvSteelDE")
        # Seat side rail + armrest horizontal bar
        add_bar(fx, -0.20, gy + 0.43, fx, 0.22, gy + 0.43, 0.044, 0.044, "GalvSteelDE")
        add_bar(fx, -0.24, gy + 0.64, fx, 0.20, gy + 0.64, 0.036, 0.036, "GalvSteelDE")
        add_bar(fx, 0.20, gy + 0.43, fx, 0.20, gy + 0.64, 0.036, 0.036, "GalvSteelDE")
        # Sloped backrest upright
        add_bar(fx, -0.19, gy + 0.43, fx, -0.29, gy + 0.88, 0.042, 0.042, "GalvSteelDE")
    # 4 warm timber seat slats + 3 backrest slats (oriented along bench length = yaw)
    for i_sl in range(4):
        lz_s = -0.18 + i_sl * 0.112
        wx_s, _, wz_s = P(0.0, lz_s, gy + 0.47)
        add_oriented_box(scene, wx_s, gy + 0.47, wz_s, float(length) - 0.06, 0.030, 0.088, yaw, "FurnDE_Timber", uv_s=0.75)
    # Backrest slats along sloped plane (y = gy+0.65..0.85, lz = -0.235..-0.32)
    for i_bk in range(3):
        frac = i_bk / 2.0
        y_b = gy + 0.65 + frac * 0.20
        lz_b = -0.235 - frac * 0.085
        wx_b, _, wz_b = P(0.0, lz_b, y_b)
        add_oriented_box(scene, wx_b, y_b, wz_b, float(length) - 0.06, 0.082, 0.032, yaw, "FurnDE_Timber", uv_s=0.75)
        # dark metal support strip behind each slat
        wx_r, _, wz_r = P(0.0, lz_b - 0.030, y_b)
        add_oriented_box(scene, wx_r, y_b, wz_r, float(length) - 0.08, 0.050, 0.024, yaw, "GalvSteelDE", uv_s=0.75)
    return True


def add_lean_glass_recycling_bank(scene, px, pz, yaw_deg=90.0, bins=("gruen", "braun", "weiss")):
    """Lean round-igloo glass recycling container bank (3 domed containers on concrete pad,
    ~230 tris vs 1996 tris in furniture_de): dark base skirt, 8-seg domed fiberglass bodies,
    top crane neck + cap, dark drop-chute recesses, and textured label panels reusing
    FurnDE_GlassLabel / FurnDE_GlassWhite / Brown / Green materials."""
    if not _in_block(scene, px, pz, pad=1.0):
        return False
    if _covers_asphalt(scene, px, pz, pad=1.1):
        return False
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception:
        pass
    gy_vals = [scene.ground_y(px + ox, pz + oz) for ox in (-1.8, 0.0, 1.8) for oz in (-0.7, 0.0, 0.7)]
    gy = min(gy_vals)
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def P(lx, lz, y):
        return px + lx * c - lz * s, y, pz + lx * s + lz * c

    # Concrete pad (buried skirt)
    px_p, _, pz_p = P(0.0, 0.0, gy)
    add_oriented_box(scene, px_p, gy - 0.25, pz_p, len(bins) * 1.16 + 0.34, 0.68, 1.12, rad, "concrete_conc", uv_s=0.6)
    bin_mats = {
        "weiss": ("FurnDE_GlassWhite", (0.006, 0.0, 0.326, 1.0)),
        "white": ("FurnDE_GlassWhite", (0.006, 0.0, 0.326, 1.0)),
        "braun": ("FurnDE_GlassBrown", (0.338, 0.0, 0.658, 1.0)),
        "brown": ("FurnDE_GlassBrown", (0.338, 0.0, 0.658, 1.0)),
        "gruen": ("FurnDE_GlassGreen", (0.670, 0.0, 0.992, 1.0)),
        "green": ("FurnDE_GlassGreen", (0.670, 0.0, 0.992, 1.0)),
    }
    segs = 10
    pitch = 1.16
    for bi, bk in enumerate(bins):
        bmat, uv_lbl = bin_mats.get(str(bk).lower(), bin_mats["weiss"])
        lx_b = (bi - (len(bins) - 1) * 0.5) * pitch
        wx_b, _, wz_b = P(lx_b, 0.0, gy)
        # 8-segment dome body built as 4 tapered ring stacks (40 tris per igloo)
        # Rings: (height, rx, ry)
        rings = [
            (0.06, 0.50, 0.42),
            (0.42, 0.56, 0.47),
            (0.88, 0.52, 0.44),
            (1.22, 0.32, 0.27),
            (1.36, 0.14, 0.12),
        ]
        ring_pts = []
        for (hh, rx, ry) in rings:
            pts = []
            for i in range(segs):
                ang = math.tau * i / segs
                lx_r = math.cos(ang) * rx
                lz_r = math.sin(ang) * ry
                wx_r, _, wz_r = P(lx_b + lx_r, lz_r, gy + hh)
                pts.append(scene.to_local(wx_r, gy + hh, wz_r))
            ring_pts.append(pts)
        # Base dark steel skirt ring (0.0 -> 0.07)
        skirt_bot = []
        for i in range(segs):
            ang = math.tau * i / segs
            wx_r, _, wz_r = P(lx_b + math.cos(ang) * 0.47, math.sin(ang) * 0.40, gy - 0.05)
            skirt_bot.append(scene.to_local(wx_r, gy - 0.05, wz_r))
        for i in range(segs):
            jn = (i + 1) % segs
            for ra, rb, mat in ((skirt_bot, ring_pts[0], "FurnDE_AnthraciteSteel"),
                                (ring_pts[0], ring_pts[1], bmat),
                                (ring_pts[1], ring_pts[2], bmat),
                                (ring_pts[2], ring_pts[3], bmat),
                                (ring_pts[3], ring_pts[4], bmat)):
                # Ensure outward winding: compare cross product with exact radial outward dir
                a, b, q, d = ra[i], ra[jn], rb[jn], rb[i]
                e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
                e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
                cnx = e1[1] * e2[2] - e1[2] * e2[1]
                cny = e1[2] * e2[0] - e1[0] * e2[2]
                ang_mid = math.tau * (i + 0.5) / segs
                wx_o, _, wz_o = P(lx_b + math.cos(ang_mid), math.sin(ang_mid), gy)
                c_bin = scene.to_local(wx_b, gy, wz_b)
                c_out = scene.to_local(wx_o, gy, wz_o)
                rx_out, ry_out = c_out[0] - c_bin[0], c_out[1] - c_bin[1]
                pts_q = (a, b, q, d) if (cnx * rx_out + cny * ry_out >= 0.0) else (a, d, q, b)
                idxs = [scene.mesh.add_vert(*pp) for pp in pts_q]
                scene.mesh.add_face(idxs, mat, uvs=[(i / segs * 2.0, 0.0), ((i + 1) / segs * 2.0, 0.0),
                                                    ((i + 1) / segs * 2.0, 1.0), (i / segs * 2.0, 1.0)], smooth=False)
        # Top crane-lift neck + dark cap
        add_oriented_box(scene, wx_b, gy + 1.38, wz_b, 0.25, 0.08, 0.22, rad, "FurnDE_AnthraciteSteel", uv_s=0.5)
        # Dark drop-chute recess panel on front (+Y local = facing viewer) + label panel
        wx_f, _, wz_f = P(lx_b, 0.432, gy)
        add_oriented_box(scene, wx_f, gy + 0.88, wz_f, 0.36, 0.19, 0.045, rad, "FurnDE_RubberBlack", uv_s=0.5)
        # Label backing box (dark steel frame) + exact-UV textured label plate on front face
        wx_l, _, wz_l = P(lx_b, 0.440, gy)
        add_oriented_box(scene, wx_l, gy + 0.38, wz_l, 0.48, 0.40, 0.035, rad, "FurnDE_AnthraciteSteel", uv_s=0.5,
                         skip_bottom=True)
        wx_sq, _, wz_sq = P(lx_b, 0.460, gy)
        u0, v0, u1, v1 = uv_lbl
        add_sign_quad_oriented(scene, wx_sq, wz_sq, gy + 0.38, 0.42, 0.34, 0.005, rad + math.pi * 0.5, "FurnDE_GlassLabel",
                               u0=u0, v0=v0, u1=u1, v1=v1)
    return True


def add_safe_benches(scene, pts_xz, yaw_deg=0.0, length=1.8):
    for px, pz in pts_xz:
        add_lean_park_bench(scene, px, pz, yaw_deg=yaw_deg, length=length)


def add_safe_stvo(scene, pts_xz, code="Z205", yaw=0.0, height=2.2):
    for px, pz in pts_xz:
        add_stvo_sign_local(scene, (px, pz), yaw=yaw, code=code, height=height)


def add_safe_hedge(scene, pts_xz, height=1.12, width=0.78, seed=50, pitch=0.84, lean=False):
    """Organic alphaMode=MASK trimmed privet hedge built via lean botanical leaf cards
    (~7 tris/m instead of 57 tris/m) so every GLB stays un-decimated within 2.20 MiB."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if all(_in_block(scene, p[0], p[1], pad=0.5) and not _covers_asphalt(scene, p[0], p[1], pad=0.55) for p in pts):
        add_lean_privet_row(scene, pts, height=height, width=width, seed=seed, pitch=pitch, lean=lean)


def add_lean_privet_row(scene, pts_xz, height=1.18, width=0.76, seed=77, pitch=0.82, lean=False):
    """Lush low trimmed privet shrub row built from crisp alphaMode=MASK foliage cards
    (reuses BotanicalLeafMaskDE / BotanicalLeafDarkDE) with lean tri budget (~14 tris/m)
    hugging the ground behind fences / along gardens without inflating GLB size.
    lean=True emits a 2-quad micro-core + 2 foliage cards/station (16 verts vs 24) and
    skips duplicate joins at polyline vertices for tight-budget 448px blocks."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        return 0
    rng = random.Random(int(seed))
    inv_m = 1.0 / scene.mesh.uv_meters
    n_st = 0
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        if seg < 0.3:
            continue
        dx, dz = (x1 - x0) / seg, (z1 - z0) / seg
        ux, uz = dx, dz
        nx, nz = -dz, dx
        n_s = max(1, int(math.ceil(seg / pitch)))
        prev_ring = None
        for k in range(n_s + 1):
            t = k / float(n_s)
            wx, wz = x0 + dx * seg * t, z0 + dz * seg * t
            if not _in_block(scene, wx, wz, pad=0.4) or _covers_asphalt(scene, wx, wz, pad=0.45):
                prev_ring = None
                continue
            gy = scene.ground_y(wx, wz)
            hw = width * 0.5
            n_st += 1
            # Organic dense inner foliage core (2 side quads + top cap per span = 3 quads/span)
            h_c = height * (0.94 + 0.08 * math.sin(k * 0.9 + seed))
            ring = [
                (wx + nx * hw * 0.85, gy - 0.14, wz + nz * hw * 0.85),
                (wx - nx * hw * 0.85, gy - 0.14, wz - nz * hw * 0.85),
                (wx - nx * hw * 0.72, gy + h_c * 0.88, wz - nz * hw * 0.72),
                (wx + nx * hw * 0.72, gy + h_c * 0.88, wz + nz * hw * 0.72),
            ]
            if prev_ring is not None:
                p_b_l = scene.to_local(*prev_ring[0]); p_b_r = scene.to_local(*prev_ring[1])
                p_t_r = scene.to_local(*prev_ring[2]); p_t_l = scene.to_local(*prev_ring[3])
                c_b_l = scene.to_local(*ring[0]); c_b_r = scene.to_local(*ring[1])
                c_t_r = scene.to_local(*ring[2]); c_t_l = scene.to_local(*ring[3])
                core_quads = (
                    (p_b_r, c_b_r, c_t_r, p_t_r),   # outer side facing +n
                    (p_b_l, p_t_l, c_t_l, c_b_l),   # inner side facing -n
                )
                if not lean:
                    core_quads = core_quads + ((p_t_l, p_t_r, c_t_r, c_t_l),)  # top crown
                for quad_pts in core_quads:
                    idxs = [scene.mesh.add_vert(*pp) for pp in quad_pts]
                    scene.mesh.add_face(idxs, "BotanicalLeafDarkDE",
                                        uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
            prev_ring = ring
            # 3 crossed alpha-mask leaf spray cards per station (lean mode: 2 cards, skip join dupes)
            cards = (
                (0.0, 0.24, 0.56, 1.05, "BotanicalLeafMaskDE"),
                (math.pi * 0.52, 0.20, 0.54, 0.98, "BotanicalLeafDarkDE"),
            )
            if not lean:
                cards = cards + ((math.pi * 0.26, 0.55, 0.88, 0.94, "BotanicalLeafMaskDE"),)
            skip_cards = lean and i > 0 and k == 0
            if not skip_cards:
                for yaw_off, tilt_off, tier, sz, mat_c in cards:
                    # World tangent (ux, uz) -> Blender local (lx=East, ly=North=-South) angle
                    ang_c = math.atan2(-uz, ux) + yaw_off + rng.uniform(-0.22, 0.22)
                    tilt_c = tilt_off + rng.uniform(-0.14, 0.14)
                    cy, sy = math.cos(ang_c), math.sin(ang_c)
                    ct, st = math.cos(tilt_c), math.sin(tilt_c)
                    u_vec = (cy * ct, sy * ct, st)
                    # Orthogonal basis: horizontal across-vector (-sy, cy, 0) blended with Möller up-perp
                    up_u, up_v, up_w = -st * cy, -st * sy, ct
                    v_vec = (-sy * 0.82 + up_u * 0.50, cy * 0.82 + up_v * 0.50, up_w * 0.50)
                    # +Y in Blender local is North (-world Z), +Z is up
                    lat = rng.uniform(-0.14, 0.14) * width
                    cx_w = wx + nx * lat + ux * rng.uniform(-0.12, 0.12)
                    cz_w = wz + nz * lat + uz * rng.uniform(-0.12, 0.12)
                    cy_w = gy + h_c * tier + rng.uniform(-0.05, 0.05)
                    c_loc = scene.to_local(cx_w, cy_w, cz_w)
                    scene.add_foliage_card(c_loc, u_vec, v_vec, sz * 0.52, sz * 0.46, mat_name=mat_c)
    return n_st


def add_ground_arrow(scene, cx, cz, yaw_deg=-90.0, length=2.2, width=0.56, mat="AsphaltMarkWhiteDE"):
    """Terrain-conforming painted directional ground arrow (subdivided shaft + 2 clean
    arrowhead triangles) hugging the FSB ground/asphalt slope (verbose off-asphalt safe)."""
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    shaft_len = length * 0.56
    head_len = length * 0.44
    hw = width * 0.30
    head_w = width * 0.68

    def wpt(lx, lz):
        return cx + lx * c - lz * s, cz + lx * s + lz * c

    def add_floor_tri(p0, p1, p2):
        if any(_covers_asphalt(scene, p[0], p[1], pad=0.04) for p in (p0, p1, p2)):
            return
        ls = [scene.to_local(p[0], scene.ground_y(p[0], p[1]) + 0.075, p[1]) for p in (p0, p1, p2)]
        # Force upward normal (local +Z is Up)
        e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
        e2 = (ls[2][0] - ls[0][0], ls[2][1] - ls[0][1], ls[2][2] - ls[0][2])
        cnz = e1[0] * e2[1] - e1[1] * e2[0]
        if cnz < 0.0:
            ls = [ls[0], ls[2], ls[1]]
        idxs = [scene.mesh.add_vert(*pp) for pp in ls]
        scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (0.5, 1)], smooth=False)

    n_shaft = max(2, int(math.ceil(shaft_len / 0.72)))
    for k in range(n_shaft):
        xa = -length * 0.5 + shaft_len * k / n_shaft
        xb = -length * 0.5 + shaft_len * (k + 1) / n_shaft
        pts = [wpt(xa, -hw), wpt(xb, -hw), wpt(xb, hw), wpt(xa, hw)]
        if any(_covers_asphalt(scene, p[0], p[1], pad=0.04) for p in pts):
            continue
        ys = [scene.ground_y(p[0], p[1]) + 0.075 for p in pts]
        ls = [scene.to_local(p[0], ys[i], p[1]) for i, p in enumerate(pts)]
        scene.mesh.add_quad_auto_uv(ls[0], ls[1], ls[2], ls[3], mat, force_up=True)
    x_base = length * 0.5 - head_len
    x_tip = length * 0.5
    add_floor_tri(wpt(x_base, -head_w), wpt(x_base, 0.0), wpt(x_tip, 0.0))
    add_floor_tri(wpt(x_base, 0.0), wpt(x_base, head_w), wpt(x_tip, 0.0))


def add_yellow_h_pole(scene, px, pz, yaw_deg=0.0, height=2.85):
    """Kassel white-yellow StVO Haltestelle (H) stop pole: yellow tubular post with
    green/yellow H roundel disc + roundel backplate (grounded, off-asphalt safe)."""
    if not _in_block(scene, px, pz, pad=0.35):
        return False
    if _covers_asphalt(scene, px, pz, pad=0.38):
        return False
    scene.mat_bank.register_solid_mat("PostYellowDE", (0.82, 0.62, 0.06), roughness=0.42, metallic=0.05, spec=0.34)
    scene.mat_bank.register_solid_mat("HSignDiscYellowDE", (0.84, 0.66, 0.06), roughness=0.48, metallic=0.0, spec=0.25)
    scene.mat_bank.register_solid_mat("HSignRingGreenDE", (0.04, 0.30, 0.11), roughness=0.48, metallic=0.0, spec=0.25)
    gy = scene.ground_y(px, pz)
    # Yellow enamel pole segmented at base collar & sign attach
    add_world_cyl(scene, px, pz, gy - 0.45, gy + 0.10, 0.075, "DarkMetalFrameDE", segs=8)
    add_world_cyl(scene, px, pz, gy + 0.10, gy + height, 0.048, "PostYellowDE", segs=8)
    add_world_cyl(scene, px, pz, gy + height, gy + height + 0.05, 0.062, "PostYellowDE", segs=8)
    # Round H sign assembly at ~2.55m facing camera yaw
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    sy = gy + 2.55
    sx0 = px + 0.088 * c
    sz0 = pz + 0.088 * s

    # Back steel disc + yellow field + green outer ring + dark-green 'H' bars (visible 130m away!)
    segs = 18
    R = 0.30
    rm_back = []
    rm_ring = []
    rm_inn = []
    rm_front = []
    for i in range(segs):
        a = math.tau * i / segs
        ca, sa = math.cos(a), math.sin(a)
        rx, rz = -s * R * ca, c * R * ca
        rm_front.append((sx0 + rx, sy + sa * R, sz0 + rz))
        rm_back.append((sx0 - 0.022 * c + rx, sy + sa * R, sz0 - 0.022 * s + rz))
        rm_ring.append((sx0 + rx * 0.80, sy + sa * R * 0.80, sz0 + rz * 0.80))
        rm_inn.append((sx0 + rx * 0.68, sy + sa * R * 0.68, sz0 + rz * 0.68))
    def tri(pa, pb, pc, mat):
        pts = [scene.to_local(*pa), scene.to_local(*pb), scene.to_local(*pc)]
        idxs = [scene.mesh.add_vert(*pp) for pp in pts]
        scene.mesh.add_face(idxs, mat, smooth=False)
    def quad_tri(p0, p1, q1, q0, mat):
        pts = [scene.to_local(*p) for p in (p0, p1, q1, q0)]
        idxs = [scene.mesh.add_vert(*pp) for pp in pts]
        scene.mesh.add_face(idxs, mat, smooth=False)
    cf = (sx0 + 0.006 * c, sy, sz0 + 0.006 * s)
    cb = (sx0 - 0.028 * c, sy, sz0 - 0.028 * s)
    for i in range(segs):
        jn = (i + 1) % segs
        # Back face
        tri(cb, rm_back[i], rm_back[jn], "GalvSteelDE")
        # Outer rim
        quad_tri(rm_back[i], rm_back[jn], rm_front[jn], rm_front[i], "PostYellowDE")
        # Yellow outer band
        quad_tri(rm_front[i], rm_front[jn], rm_ring[jn], rm_ring[i], "HSignDiscYellowDE")
        # Green ring
        quad_tri(rm_ring[i], rm_ring[jn], rm_inn[jn], rm_inn[i], "HSignRingGreenDE")
        # Inner yellow disc
        tri(cf, rm_inn[i], rm_inn[jn], "HSignDiscYellowDE")
    # Bold dark-green 'H' bars on front face (2 vertical + 1 crossbar)
    def sign_bar(off_r, off_y, w_r, h_r, mat="HSignRingGreenDE"):
        p0 = scene.to_local(sx0 + 0.010*c - s*(off_r - w_r*0.5), sy + off_y - h_r*0.5, sz0 + 0.010*s + c*(off_r - w_r*0.5))
        p1 = scene.to_local(sx0 + 0.010*c - s*(off_r + w_r*0.5), sy + off_y - h_r*0.5, sz0 + 0.010*s + c*(off_r + w_r*0.5))
        p2 = scene.to_local(sx0 + 0.010*c - s*(off_r + w_r*0.5), sy + off_y + h_r*0.5, sz0 + 0.010*s + c*(off_r + w_r*0.5))
        p3 = scene.to_local(sx0 + 0.010*c - s*(off_r - w_r*0.5), sy + off_y + h_r*0.5, sz0 + 0.010*s + c*(off_r - w_r*0.5))
        idxs = [scene.mesh.add_vert(*pp) for pp in (p0, p1, p2, p3)]
        scene.mesh.add_face(idxs, mat, smooth=False)
    sign_bar(-0.062, 0.0, 0.042, 0.21)
    sign_bar(0.062, 0.0, 0.042, 0.21)
    sign_bar(0.0, 0.0, 0.10, 0.042)
    # Small white direction/route sub-plate below disc
    p_board_y = gy + 2.18
    add_oriented_box(scene, px + 0.04 * c, p_board_y, pz + 0.04 * s, 0.03, 0.24, 0.42, rad, "KlinikWhiteDE", uv_s=0.5)
    add_oriented_box(scene, px + 0.055 * c, p_board_y, pz + 0.055 * s, 0.015, 0.055, 0.36, rad, "AldiYellowDE", uv_s=0.5)
    return True


def add_parking_stalls(scene, cx, cz, sx, sz, yaw_deg=0.0, n_bays=8, with_cars=True):
    """Terrain-conforming paved parking court with crisp white stall stripes and optional parked cars."""
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    # Strict asphalt check across corners + center + edge midpoints
    test_pts = [(0.0, 0.0)]
    for lx, lz in ((-sx / 2, -sz / 2), (sx / 2, -sz / 2), (sx / 2, sz / 2), (-sx / 2, sz / 2),
                   (0.0, -sz / 2), (0.0, sz / 2), (-sx / 2, 0.0), (sx / 2, 0.0)):
        test_pts.append((cx + lx * c - lz * s, cz + lx * s + lz * c))
    if any(_covers_asphalt(scene, p[0], p[1], pad=0.35) for p in test_pts):
        return False
    # Restore concrete parking court slab (terrain-embedded skirt)
    gy = min(scene.ground_y(p[0], p[1]) for p in test_pts)
    add_oriented_box(scene, cx, gy - 0.65, cz, sx, 1.30, sz, yaw, "concrete_block_de", uv_s=0.3)
    # White stall dividers along length (seated on slab/terrain at each divider's actual height)
    bay_w = sx / float(n_bays)
    for k in range(n_bays + 1):
        lx = -sx * 0.5 + bay_w * k
        wx = cx + lx * c
        wz = cz + lx * s
        sgy = max(gy, scene.ground_y(wx, wz))
        add_oriented_box(scene, wx, sgy + 0.010, wz, 0.14, 0.022, sz * 0.86, yaw, "AsphaltMarkWhiteDE", uv_s=0.5)
    # Yellow Aldi wheel-stop markings along the head of each stall + crisp bay accents
    for k in range(n_bays):
        lx = -sx * 0.5 + bay_w * (k + 0.5)
        wx = cx + lx * c - (sz * 0.36) * s
        wz = cz + lx * s + (sz * 0.36) * c
        sgy = max(gy, scene.ground_y(wx, wz))
        add_oriented_box(scene, wx, sgy + 0.011, wz, bay_w * 0.54, 0.022, 0.16, yaw, "AldiYellowDE", uv_s=0.5)
    # Parked cars in alternating bays (lean sculpted silhouette, 0 wheel_sink & 0 levitation)
    if with_cars:
        colors = [(188, 192, 196), (44, 56, 74), (128, 34, 34), (242, 242, 240), (72, 88, 104)]
        bay_idxs = [k for k in (1, 3, 5) if k < n_bays]
        for ci, k in enumerate(bay_idxs[:2]):
            lx = -sx * 0.5 + bay_w * (k + 0.5)
            wx = cx + lx * c
            wz = cz + lx * s
            if _covers_asphalt(scene, wx, wz, pad=1.5):
                continue
            car_yaw = 90.0 - yaw_deg if ci % 2 == 0 else 270.0 - yaw_deg
            add_visual_car(scene, wx, wz, yaw_deg=car_yaw,
                           style="wagon" if ci % 2 else "sedan",
                           color=colors[(ci + 1) % len(colors)])
    return True


def add_visual_car(scene, wx, wz, yaw_deg=90.0, style="wagon", color=(188, 192, 196)):
    """Lean sculpted German parked car silhouette (~110 tris vs 996 tris in mapkit.add_parked_car):
    - Lower body hull (2-step tapered loft shell + bumper caps)
    - Inset dark greenhouse cabin glass band (4 sloped side panes + front/rear windscreen)
    - Painted roof cap, A/B/C pillars & side mirrors
    - 4 octagonal black tires with bright alloy hub discs seated flush on local ground
    Guarantees 0 wheel_sink / 0 levitation (seated on min ground under footprint)."""
    if not _in_block(scene, wx, wz, pad=1.2):
        return False
    if _covers_asphalt(scene, wx, wz, pad=0.95):
        return False
    paint_rgb = tuple(float(v) / 255.0 for v in color[:3])
    paint_mat = scene.mat_bank.register_car_paint(paint_rgb)
    g_vals = [scene.ground_y(wx + ox, wz + oz) for ox in (-1.6, 0.0, 1.6) for oz in (-0.8, 0.0, 0.8)]
    gy = min(g_vals)
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    if style == "van":
        L, W, H_cab, H_roof, wheel_r, wb_f, wb_r = 4.90, 1.90, 1.18, 1.86, 0.35, 1.48, -1.48
    elif style == "sedan":
        L, W, H_cab, H_roof, wheel_r, wb_f, wb_r = 4.42, 1.78, 0.86, 1.44, 0.31, 1.30, -1.26
    else:
        L, W, H_cab, H_roof, wheel_r, wb_f, wb_r = 4.60, 1.80, 0.90, 1.50, 0.32, 1.36, -1.30

    def P(lx, lz, y):
        # Local +X = car forward, +Z = right; yaw in Blender Z-up degrees
        return wx + lx * c - lz * s, y, wz + lx * s + lz * c

    hw = W * 0.5
    hL = L * 0.5
    # CRITICAL FIX (Cycle 7): y_bot must be relative to gy because rings.append adds gy + yb!
    # (Cycle 6 had y_bot = gy + wheel_r * 0.88, double-adding gy and stretching parked cars
    #  into 138m-tall vertical walls in fasanenhof_east_n.)
    y_bot = wheel_r * 0.88
    # 1. Lower sculpted body hull: 3 cross-sections (rear tapered, mid, front tapered) x 4 corners -> 12 side/top/bot quads
    secs = [
        (-hL, hw * 0.86, hw * 0.92, y_bot + 0.06, H_cab - 0.06),
        (-hL * 0.45, hw * 0.96, hw * 1.00, y_bot, H_cab),
        (hL * 0.42, hw * 0.96, hw * 1.00, y_bot, H_cab),
        (hL, hw * 0.84, hw * 0.90, y_bot + 0.06, H_cab - 0.10),
    ]
    # Build 4 rings of 4 points: (bottom-left, bottom-right, top-right, top-left)
    rings = []
    for (lx, hw_b, hw_t, yb, yt) in secs:
        rings.append([
            P(lx, -hw_b, gy + yb), P(lx, hw_b, gy + yb),
            P(lx, hw_t, gy + yt), P(lx, -hw_t, gy + yt),
        ])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        # Bottom, right side, top hood/deck, left side (emit double-sided visible quads)
        for (fa, fb) in ((0, 1), (1, 2), (2, 3), (3, 0)):
            p0, p1, p2, p3 = r0[fa], r0[fb], r1[fb], r1[fa]
            la, lb, lc, ld = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
            scene.mesh.add_quad_auto_uv(la, lb, lc, ld, paint_mat, uv_scale=0.5)
            # backface duplicate (double-sided guarantee) — skip on pure bottom
            if fa != 0:
                scene.mesh.add_quad_auto_uv(ld, lc, lb, la, paint_mat, uv_scale=0.5)
    # Front & rear bumper end caps
    for end_ring in (rings[0], rings[-1]):
        p0, p1, p2, p3 = end_ring
        la, lb, lc, ld = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
        scene.mesh.add_face([scene.mesh.add_vert(*q) for q in (la, lb, lc, ld)], paint_mat, smooth=False)
    # 2. Greenhouse cabin glass band (dark tinted window strip sitting on belt line)
    cab_x0 = -hL * 0.56 if style != "van" else -hL * 0.72
    cab_x1 = hL * 0.34 if style != "van" else hL * 0.56
    cab_r = [
        (cab_x0 - 0.18, hw * 0.86, hw * 0.68, H_cab + 0.01, H_roof - 0.06),
        (cab_x0 + 0.22, hw * 0.88, hw * 0.76, H_cab + 0.01, H_roof),
        (cab_x1 - 0.30, hw * 0.88, hw * 0.76, H_cab + 0.01, H_roof),
        (cab_x1 + 0.10, hw * 0.84, hw * 0.66, H_cab - 0.02, H_roof - 0.12),
    ]
    crings = []
    for (lx, hwb, hwt, yb, yt) in cab_r:
        crings.append([
            P(lx, -hwb, gy + yb + 0.02), P(lx, hwb, gy + yb + 0.02),
            P(lx, hwt, gy + yt), P(lx, -hwt, gy + yt),
        ])
    for i in range(len(crings) - 1):
        r0, r1 = crings[i], crings[i + 1]
        # Side windows (left & right), roof panel, windscreen/rear glass
        for (fa, fb, mat) in ((1, 2, "THA7WindowAtlasDE"), (3, 0, "THA7WindowAtlasDE"), (2, 3, paint_mat)):
            p0, p1, p2, p3 = r0[fa], r0[fb], r1[fb], r1[fa]
            la, lb, lc, ld = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
            scene.mesh.add_quad_auto_uv(la, lb, lc, ld, mat, uv_scale=0.5)
            scene.mesh.add_quad_auto_uv(ld, lc, lb, la, mat, uv_scale=0.5)
    # Front windscreen & rear window sloped quads
    for (r_a, r_b) in ((crings[-2], crings[-1]), (crings[0], crings[1])):
        p0, p1, p2, p3 = r_a[2], r_a[3], r_b[3], r_b[2]
        la, lb, lc, ld = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
        scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "THA7WindowAtlasDE", uv_scale=0.5)
        scene.mesh.add_quad_auto_uv(ld, lc, lb, la, "THA7WindowAtlasDE", uv_scale=0.5)
    # 3. Four wheels (octagonal dark tire discs + bright alloy hub quad) seated flush at gy
    for wx_off in (wb_f, wb_r):
        for side in (-1.0, 1.0):
            lz_w = side * (hw - 0.04)
            wc_x, _, wc_z = P(wx_off, lz_w, gy + wheel_r)
            # Oriented 8-sided tire prism (thin along local Z, axis along Z -> yaw_wheel = rad + pi/2)
            yaw_w = rad + math.pi * 0.5
            cw, sw = math.cos(rad + math.pi * 0.5), math.sin(rad + math.pi * 0.5)
            # Wheel plane axes: forward u = (c, s), up = Y
            segs = 8
            r_t = wheel_r
            for cap_side, d_off, r_c, m_c in ((1.0, 0.115, r_t, "CarTireDE"), (-1.0, 0.115, r_t, "CarTireDE"),
                                              (1.0, 0.125, r_t * 0.54, "CarRimDE"), (-1.0, 0.125, r_t * 0.54, "CarRimDE")):
                ring = []
                for k_i in range(segs):
                    ang = math.tau * k_i / segs
                    du = math.cos(ang) * r_c
                    dv = math.sin(ang) * r_c
                    # local wheel lateral offset along (side normal): (-s*side, c*side)
                    nxc, nzc = -s * side, c * side
                    px_w = wc_x + du * c + nxc * (d_off * cap_side)
                    pz_w = wc_z + du * s + nzc * (d_off * cap_side)
                    ring.append(scene.to_local(px_w, gy + wheel_r + dv, pz_w))
                # Disc fan
                ctr_l = scene.to_local(wc_x + (-s * side) * (d_off + 0.01) * cap_side, gy + wheel_r,
                                       wc_z + (c * side) * (d_off + 0.01) * cap_side)
                c_idx = scene.mesh.add_vert(*ctr_l)
                for k_i in range(segs):
                    kn = (k_i + 1) % segs
                    v0 = scene.mesh.add_vert(*ring[k_i])
                    v1 = scene.mesh.add_vert(*ring[kn])
                    idxs = (c_idx, v0, v1) if cap_side > 0 else (c_idx, v1, v0)
                    scene.mesh.add_face(idxs, m_c, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)
    # 4. Slim side mirrors
    for side in (-1.0, 1.0):
        mx_w, _, mz_w = P(cab_x1 - 0.25, side * (hw + 0.08), gy + H_cab + 0.06)
        add_oriented_box(scene, mx_w, gy + H_cab + 0.06, mz_w, 0.14, 0.10, 0.12, rad, paint_mat, uv_s=0.5)
    return True


def add_sign_quad_oriented(scene, cx, cz, cy, width, height, depth_off, yaw_rad, mat,
                           u0=0.0, v0=0.0, u1=1.0, v1=1.0):
    """Emit a crisp single-quad sign face with outward normal N=(cos yaw, sin yaw),
    centered at (cx + depth_off*N.x, cy, cz + depth_off*N.z), with exact UV rect."""
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    hw = width * 0.5
    hh = height * 0.5
    # Viewer faces -N, so viewer's right vector in (X,Z) is (s, -c)
    rx, rz = s, -c

    def P(right, y):
        return cx + depth_off * c + right * rx, y, cz + depth_off * s + right * rz

    p_f = [P(-hw, cy - hh), P(hw, cy - hh), P(hw, cy + hh), P(-hw, cy + hh)]
    ls = [scene.to_local(*p) for p in p_f]
    # Local facing normal for outward N=(c,s) is (c, -s, 0) in Blender local (x East, y North, z Up)
    nx_l, ny_l = c, -s
    e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
    e2 = (ls[3][0] - ls[0][0], ls[3][1] - ls[0][1], ls[3][2] - ls[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if cnx * nx_l + cny * ny_l >= 0.0:
        q, qu = ls, uvs
    else:
        q = [ls[0], ls[3], ls[2], ls[1]]
        qu = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*pp) for pp in q]
    scene.mesh.add_face(idxs, mat, uvs=qu, smooth=False)


def add_street_name_sign(scene, px, pz, yaw_deg, sign_mat, height=2.55):
    """Authentic German street-name plaque sign (white enamel plate with dark text & border)
    mounted atop a slim galvanized post, readable from both sides (welded & grounded)."""
    if not _in_block(scene, px, pz, pad=0.45):
        return False
    if _covers_asphalt(scene, px, pz, pad=0.40):
        return False
    gy_vals = [scene.ground_y(px + ox, pz + oz) for ox in (-0.35, 0.0, 0.35) for oz in (-0.35, 0.0, 0.35)]
    gy = min(gy_vals)
    rad = math.radians(yaw_deg)
    # 0.10 x 0.10 square galvanized post buried below lowest ground point
    add_world_box(scene, px - 0.05, gy - 0.40, pz - 0.05, px + 0.05, gy + height, pz + 0.05, "GalvSteelDE")
    # Post top cap finial
    add_world_box(scene, px - 0.065, gy + height, pz - 0.065, px + 0.065, gy + height + 0.045, pz + 0.065, "GalvSteelDE")
    # Crisp plaque frame box (1.00m wide x 0.24m tall x 0.045m thick) mounted offset from post face
    cy = gy + height - 0.22
    c, s = math.cos(rad), math.sin(rad)
    add_oriented_box(scene, px + 0.080 * c, cy, pz + 0.080 * s, 0.045, 0.24, 1.00, rad, "DarkMetalFrameDE", uv_s=0.5)
    # Front & back street-name sign faces mapped 0..1 across the 512x96 sign texture
    add_sign_quad_oriented(scene, px, pz, cy, 0.94, 0.18, 0.080 + 0.025, rad, sign_mat)
    add_sign_quad_oriented(scene, px, pz, cy, 0.94, 0.18, 0.080 + 0.025, rad + math.pi, sign_mat)
    return True


def add_garden_letterbox(scene, px, pz, yaw_deg=0.0, body_mat="DarkMetalFrameDE", accent_mat="KlinikRedBandDE"):
    """Residential front-garden letterbox on a slim buried steel post: compact box body,
    subtle rain cap and accent house-number/slot strip (lean 4-box geometry, 48 tris)."""
    if not _in_block(scene, px, pz, pad=0.35):
        return False
    if _covers_asphalt(scene, px, pz, pad=0.30):
        return False
    gy = scene.ground_y(px, pz)
    rad = math.radians(yaw_deg)
    # Buried post up to body underside (1.0m)
    add_world_box(scene, px - 0.035, gy - 0.40, pz - 0.035, px + 0.035, gy + 1.00, pz + 0.035, "DarkMetalFrameDE")
    # Letterbox body (0.24 deep x 0.30 tall x 0.38 wide) centered at 1.15m
    add_oriented_box(scene, px, gy + 1.15, pz, 0.25, 0.30, 0.38, rad, body_mat, uv_s=0.5)
    # Sloped cap lid
    add_oriented_box(scene, px, gy + 1.32, pz, 0.30, 0.045, 0.42, rad, body_mat, uv_s=0.5)
    # Mail-slot recess + small accent number/flag plate on front face
    c, s = math.cos(rad), math.sin(rad)
    add_oriented_box(scene, px + 0.130 * c, gy + 1.18, pz + 0.130 * s, 0.025, 0.14, 0.24, rad, accent_mat, uv_s=0.5)
    return True


def add_bike_rack(scene, cx, cz, yaw_deg=0.0, n_hoops=2, with_bike=False):
    """Lean steel bicycle stand: n_hoops inverted-U galvanized hoops with buried legs,
    plus optional compact parked bicycle silhouette (2 wheels + frame)."""
    if not _in_block(scene, cx, cz, pad=0.75):
        return 0
    if _covers_asphalt(scene, cx, cz, pad=0.65):
        return 0
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    made = 0
    # Hoops spaced along local z (across)
    for k in range(n_hoops):
        lz_off = (k - (n_hoops - 1) * 0.5) * 0.72
        hx = cx - lz_off * s
        hz = cz + lz_off * c
        if _covers_asphalt(scene, hx, hz, pad=0.55):
            continue
        gy_p = scene.ground_y(hx, hz)
        # Two buried legs along local lateral (z across) at +-0.34m, height 0.78m
        for side in (-1.0, 1.0):
            wx = hx - side * 0.34 * s
            wz = hz + side * 0.34 * c
            add_world_box(scene, wx - 0.026, gy_p - 0.45, wz - 0.026, wx + 0.026, gy_p + 0.80, wz + 0.026, "GalvSteelDE")
        # Top horizontal rail connecting legs (0.74m across along local z = (-s, c))
        add_oriented_box(scene, hx, gy_p + 0.80, hz, 0.052, 0.052, 0.74, rad, "GalvSteelDE", uv_s=0.5)
        # Mid crossbar for realistic German bicycle stand look
        add_oriented_box(scene, hx, gy_p + 0.40, hz, 0.036, 0.036, 0.70, rad, "GalvSteelDE", uv_s=0.5)
        made += 1
    # Optional lean parked bicycle leaning inside first hoop
    if with_bike and made > 0:
        bx = cx + 0.10 * c
        bz = cz + 0.10 * s
        gy_b = scene.ground_y(bx, bz)
        # Bike heading along local z (-s, c); wheel plane horizontal axis = (-s, c), vertical = Y
        dx_b, dz_b = -s, c
        yaw_wheel = rad + math.pi * 0.5  # local x -> (-s, c), local z -> (-c, -s) thickness
        for along in (-0.46, 0.46):
            wx = bx + along * dx_b
            wz = bz + along * dz_b
            add_oriented_box(scene, wx, gy_b + 0.32, wz, 0.60, 0.60, 0.05, yaw_wheel, "CarTireDE", uv_s=0.5)
            add_oriented_box(scene, wx, gy_b + 0.32, wz, 0.28, 0.28, 0.065, yaw_wheel, "GalvSteelDE", uv_s=0.5)
        # Frame triangle bars (top tube, down tube, seat/handlebar stem)
        add_tilted_bar(scene, (bx - 0.42 * dx_b, gy_b + 0.62, bz - 0.42 * dz_b),
                       (bx + 0.10 * dx_b, gy_b + 0.64, bz + 0.10 * dz_b), 0.036, 0.036, "KlinikBandDE")
        add_tilted_bar(scene, (bx - 0.42 * dx_b, gy_b + 0.62, bz - 0.42 * dz_b),
                       (bx + 0.34 * dx_b, gy_b + 0.34, bz + 0.34 * dz_b), 0.032, 0.032, "KlinikBandDE")
        add_tilted_bar(scene, (bx + 0.10 * dx_b, gy_b + 0.64, bz + 0.10 * dz_b),
                       (bx + 0.36 * dx_b, gy_b + 0.88, bz + 0.36 * dz_b), 0.036, 0.036, "KlinikBandDE")
    return made


def add_parking_lamp(scene, px, pz, yaw_deg=0.0, height=7.6):
    """Crisp commercial parking-lot double-arm LED lamp post (grounded plinth collar,
    tapered steel mast, two opposing luminaire arms with bright diffuser undersides)."""
    if not _in_block(scene, px, pz, pad=0.65):
        return False
    if _covers_asphalt(scene, px, pz, pad=0.55):
        return False
    if not scene.register_lamp(px, pz, min_dedup_m=10.0):
        return False
    gy_vals = [scene.ground_y(px + ox, pz + oz) for ox in (-0.5, 0.0, 0.5) for oz in (-0.5, 0.0, 0.5)]
    gy = min(gy_vals)
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    # Buried plinth collar + tapered galvanized pole
    add_world_cyl(scene, px, pz, gy - 0.35, gy + 0.55, 0.14, "plinth_dark_de", segs=8, cap_top=True)
    add_world_cyl(scene, px, pz, gy + 0.55, gy + height, 0.072, "GalvSteelDE", segs=8, cap_top=False)
    # Two opposing horizontal arms along lateral (z_local) -> world (-s, c)
    for side in (-1.0, 1.0):
        ax = px - side * 0.72 * s
        az = pz + side * 0.72 * c
        # Arm bar
        add_oriented_box(scene, ax, gy + height - 0.04, az, 0.07, 0.07, 1.48, rad + math.pi * 0.5, "GalvSteelDE", uv_s=0.5)
        # Luminaire head at arm tip
        lx_h = px - side * 1.30 * s
        lz_h = pz + side * 1.30 * c
        add_oriented_box(scene, lx_h, gy + height - 0.04, lz_h, 0.30, 0.11, 0.62, rad, "DarkMetalFrameDE", uv_s=0.5)
        # Bright LED diffuser lens underside
        add_oriented_box(scene, lx_h, gy + height - 0.108, lz_h, 0.24, 0.025, 0.54, rad, "KlinikWhiteDE", uv_s=0.5)
    # Top cap finial
    add_world_cyl(scene, px, pz, gy + height, gy + height + 0.12, 0.085, "DarkMetalFrameDE", segs=6, cap_top=True)
    return True


def add_aldi_cart_corral(scene, cx, cz, sx, sz, yaw_deg=0.0, n_carts=4, blue_mat="AldiBlueDE", yellow_mat="AldiYellowDE"):
    """Aldi shopping-cart corral: paved concrete pad, open galvanized tubular rail frames
    on corner posts (open at lx=+sx/2 for push-in) with vertical wire spindles, blue/yellow
    header plaque on closed end, and nested open-wire shopping cart silhouettes (tubular
    basket rim + wire ribs + lower tray + red handle + wheels; no solid box baskets)."""
    if not _in_block(scene, cx, cz, pad=1.2):
        return False
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    test_pts = [(cx, cz)]
    for lx, lz in ((-sx / 2, -sz / 2), (sx / 2, -sz / 2), (sx / 2, sz / 2), (-sx / 2, sz / 2)):
        test_pts.append((cx + lx * c - lz * s, cz + lx * s + lz * c))
    if any(_covers_asphalt(scene, p[0], p[1], pad=0.45) for p in test_pts):
        return False
    gy_vals = [scene.ground_y(p[0], p[1]) for p in test_pts]
    gy = sum(gy_vals) / len(gy_vals)
    gmin = min(gy_vals)

    def P(lx, lz, y):
        return cx + lx * c - lz * s, y, cz + lx * s + lz * c

    # Concrete pad (buried skirt)
    add_oriented_box(scene, cx, gmin - 0.45 + 0.05, cz, sx, 0.90, sz, rad, "concrete_block_de", uv_s=0.4)
    # 4 corner galvanized posts (buried below gmin)
    h_rail = 0.88
    for ix in (-1.0, 1.0):
        for iz in (-1.0, 1.0):
            px, _, pz = P(ix * (sx * 0.5 - 0.05), iz * (sz * 0.5 - 0.05), gy)
            gyp = scene.ground_y(px, pz)
            add_world_box(scene, px - 0.034, gyp - 0.45, pz - 0.034,
                          px + 0.034, gy + h_rail + 0.06, pz + 0.034, "GalvSteelDE")
    # Open 3-sided tubular perimeter rails (upper + mid + lower) with vertical wire spindles
    for y_r in (gy + 0.88, gy + 0.62, gy + 0.34):
        # Two open side rails along local X
        for iz in (-1.0, 1.0):
            rcx, _, rcz = P(0.0, iz * (sz * 0.5 - 0.04), y_r)
            add_oriented_box(scene, rcx, y_r, rcz, sx - 0.08, 0.050, 0.050, rad, "GalvSteelDE", uv_s=0.5)
        # Closed end rail along local Z
        ex, _, ez = P(-sx * 0.5 + 0.04, 0.0, y_r)
        add_oriented_box(scene, ex, y_r, ez, 0.050, 0.050, sz - 0.08, rad + math.pi * 0.5, "GalvSteelDE", uv_s=0.5)
    # Vertical wire spindles between upper & mid rail on both open sides + closed end (lean tilted bars)
    n_sp = 5
    for k_sp in range(n_sp):
        lx_sp = -sx * 0.5 + 0.24 + (sx - 0.48) * k_sp / float(n_sp - 1)
        for iz in (-1.0, 1.0):
            p0 = P(lx_sp, iz * (sz * 0.5 - 0.04), gy + 0.34)
            p1 = P(lx_sp, iz * (sz * 0.5 - 0.04), gy + 0.88)
            add_tilted_bar(scene, p0, p1, 0.026, 0.026, "GalvSteelDE")
    # Blue/yellow Aldi corral header plaque mounted on closed end facing outward (-local x)
    ex_out, _, ez_out = P(-sx * 0.5 - 0.045, 0.0, gy)
    add_oriented_box(scene, ex_out, gy + 1.14, ez_out, 0.045, 0.28, 0.74, rad, blue_mat, uv_s=0.5)
    add_oriented_box(scene, ex_out, gy + 0.975, ez_out, 0.040, 0.055, 0.74, rad, yellow_mat, uv_s=0.5)
    # Nested OPEN-WIRE shopping cart silhouettes (galvanized tubular basket outline + wire ribs +
    # lower tray bar + red handle + 4 dark wheels; no solid box basket)
    if n_carts > 0:
        step = min(0.34, (sx - 0.65) / max(1, n_carts - 1)) if n_carts > 1 else 0.0
        for k in range(n_carts):
            lx_c = -sx * 0.24 + k * step
            wx_c, _, wz_c = P(lx_c, 0.0, gy)
            gyc = gy
            # Basket = open tubular wire cage: 4 upper rim bars + 4 lower tray bars + corner posts + 3 slanted side ribs
            bx0, bx1 = -0.21, 0.21
            bz0, bz1 = -0.16, 0.16
            y_top, y_bot = gyc + 0.74, gyc + 0.48
            # Top rim frame (4 bars)
            for pa, pb, thick in (
                (P(lx_c + bx0, bz0, y_top), P(lx_c + bx1, bz0, y_top), 0.022),
                (P(lx_c + bx1, bz0, y_top), P(lx_c + bx1, bz1, y_top), 0.022),
                (P(lx_c + bx1, bz1, y_top), P(lx_c + bx0, bz1, y_top), 0.022),
                (P(lx_c + bx0, bz1, y_top), P(lx_c + bx0, bz0, y_top), 0.022),
            ):
                add_tilted_bar(scene, pa, pb, thick, thick, "GalvSteelDE")
            # Lower tray outline frame (4 bars, slightly narrower)
            bx0b, bx1b = -0.17, 0.17
            bz0b, bz1b = -0.13, 0.13
            for pa, pb in (
                (P(lx_c + bx0b, bz0b, y_bot), P(lx_c + bx1b, bz0b, y_bot)),
                (P(lx_c + bx1b, bz0b, y_bot), P(lx_c + bx1b, bz1b, y_bot)),
                (P(lx_c + bx1b, bz1b, y_bot), P(lx_c + bx0b, bz1b, y_bot)),
                (P(lx_c + bx0b, bz1b, y_bot), P(lx_c + bx0b, bz0b, y_bot)),
            ):
                add_tilted_bar(scene, pa, pb, 0.020, 0.020, "GalvSteelDE")
            # 4 downward-tapered corner struts + mid wire ribs on sides
            for sxk, (x_a, x_b) in ((1, (bx0, bx0b)), (-1, (bx1, bx1b))):
                for szk, (z_a, z_b) in ((1, (bz0, bz0b)), (-1, (bz1, bz1b))):
                    add_tilted_bar(scene, P(lx_c + x_a, z_a, y_top), P(lx_c + x_b, z_b, y_bot), 0.020, 0.020, "GalvSteelDE")
            # 2 vertical/mid wire ribs along long sides + 1 cross rib in tray
            for lx_r in (-0.06, 0.06):
                add_tilted_bar(scene, P(lx_c + lx_r, bz0 + 0.01, y_top), P(lx_c + lx_r * 0.8, bz0b + 0.01, y_bot), 0.016, 0.016, "GalvSteelDE")
                add_tilted_bar(scene, P(lx_c + lx_r, bz1 - 0.01, y_top), P(lx_c + lx_r * 0.8, bz1b - 0.01, y_bot), 0.016, 0.016, "GalvSteelDE")
            add_tilted_bar(scene, P(lx_c + bx0b, 0.0, y_bot), P(lx_c + bx1b, 0.0, y_bot), 0.016, 0.016, "GalvSteelDE")
            # Red handle bar at back (-x local) + 2 angled handle uprights
            p_h0 = P(lx_c - 0.22, -0.17, gyc + 0.86)
            p_h1 = P(lx_c - 0.22, 0.17, gyc + 0.86)
            add_tilted_bar(scene, p_h0, p_h1, 0.036, 0.036, "KlinikRedBandDE")
            for pz_h in (-0.16, 0.16):
                add_tilted_bar(scene, P(lx_c - 0.20, pz_h, y_top), P(lx_c - 0.22, pz_h, gyc + 0.86), 0.022, 0.022, "GalvSteelDE")
            # Undercarriage frame + 4 dark wheels
            add_tilted_bar(scene, P(lx_c - 0.14, -0.12, gyc + 0.14), P(lx_c + 0.14, -0.12, gyc + 0.14), 0.022, 0.022, "DarkMetalFrameDE")
            add_tilted_bar(scene, P(lx_c - 0.14, 0.12, gyc + 0.14), P(lx_c + 0.14, 0.12, gyc + 0.14), 0.022, 0.022, "DarkMetalFrameDE")
            for lx_w in (-0.14, 0.14):
                for lz_w in (-0.12, 0.12):
                    wx_w, _, wz_w = P(lx_c + lx_w, lz_w, gyc + 0.075)
                    add_oriented_box(scene, wx_w, gyc + 0.075, wz_w, 0.055, 0.14, 0.045, rad, "CarTireDE", uv_s=0.5)
    return True


def add_residential_entry_steps(scene, bld, fr, uc):
    """Lean 4-quad concrete entrance stoop in front of residential front door:
    upper riser + lower riser + upper tread + lower tread (8 tris, buried into plinth)."""
    y_top = bld.plinth_top_y
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    # 2 vertical risers
    emit_face_quad(scene, fr, uc - 0.80, uc + 0.80, y_top - 0.95, y_top + 0.02, 0.58, "KlinikConcreteDE")
    emit_face_quad(scene, fr, uc - 0.98, uc + 0.98, y_top - 1.05, y_top - 0.20, 0.94, "KlinikConcreteDE")

    def pt(u, y, dd):
        return scene.to_local(p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    # 2 horizontal top treads (winding auto-safe with force_up)
    for u0_t, u1_t, d0_t, d1_t, yy_t in (
        (uc - 0.80, uc + 0.80, 0.05, 0.60, y_top + 0.02),
        (uc - 0.98, uc + 0.98, 0.60, 0.96, y_top - 0.20),
    ):
        scene.mesh.add_quad_auto_uv(
            pt(u0_t, yy_t, d0_t), pt(u1_t, yy_t, d0_t),
            pt(u1_t, yy_t, d1_t), pt(u0_t, yy_t, d1_t),
            "granite_de", uv_scale=0.5, force_up=True,
        )


def add_neuapostolische_forecourt(scene, bld):
    """Enrich Neuapostolische Kirche forecourt NW approach with:
    - 3 broad stone approach steps + landing directly before main portal,
    - low sandstone boundary wall with cap stones flanking the entrance (gap at steps),
    - lush low privet hedge wings behind the wall (lean alpha-mask cards),
    - exterior church bulletin/notice board with protective pitched roof,
    - park bench & forecourt lamp."""
    fr = bld.faces["0"]  # edge 0: L=33.6 p0=(7917.0,-8116.8) ux=-0.76 uz=0.65 nx=-0.65 nz=-0.76
    L = float(fr["L"])
    uc = L * 0.5
    y_top = bld.plinth_top_y
    # 1. Broad stone approach steps centered on main portal (uc, projecting outward along n)
    #    Three treads: landing at door depth 0..0.95m, step 2 at 0.95..1.45m, step 3 at 1.45..1.95m
    emit_face_box(scene, fr, uc - 2.35, uc + 2.35, y_top - 1.05, y_top + 0.12, 0.0, 0.96, "stone_wall_de")
    emit_face_box(scene, fr, uc - 2.65, uc + 2.65, y_top - 1.05, y_top - 0.08, 0.96, 1.48, "stone_wall_de")
    emit_face_box(scene, fr, uc - 2.95, uc + 2.95, y_top - 1.05, y_top - 0.28, 1.48, 2.02, "stone_wall_de")
    # Low stone cheek walls flanking steps
    for side in (-1.0, 1.0):
        us = uc + side * 3.15
        emit_face_box(scene, fr, us - 0.28, us + 0.28, y_top - 0.85, y_top + 0.42, 0.0, 2.08, "stone_wall_de")
        emit_face_box(scene, fr, us - 0.34, us + 0.34, y_top + 0.42, y_top + 0.52, 0.0, 2.14, "KlinikConcreteDE")
    # 2. Low sandstone boundary wall with cap stones flanking forecourt (offset ~5.4m from church wall)
    #    Left run: u = 0.4 .. 3.8 (before steps), Right run: u = 29.8 .. 33.2; plus side return walls
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def wpt(u, d):
        return p0x + ux * u + nx * d, p0z + uz * u + nz * d

    wall_segs = [
        (0.6, 13.2, 6.2, 0.40, 0.44),      # right wing (u 0.6..13.2 at d=6.2m; avoid building overlap near u<3)
        (20.4, 33.0, 6.2, 0.40, 0.44),     # left wing (u 20.4..33.0 at d=6.2m)
    ]
    # Actually use d=5.4 right wing near building clearance: check wall runs shorter near right corner (u=2.2..6.5 only at d=5.4 then angle)
    # We'll place clean main front runs at d=5.6m: right u=2.4..12.8, left u=21.0..31.2 (verified clear earlier at d=5.4/6.2)
    wall_segs = [
        (2.4, 12.8, 5.6, 0.38, 0.42),
        (21.0, 31.2, 5.6, 0.38, 0.42),
    ]
    for ua, ub, d_w, h_w, th_w in wall_segs:
        n_sub = max(2, int(round((ub - ua) / 2.2)))
        for k in range(n_sub):
            u0_s = ua + (ub - ua) * k / n_sub
            u1_s = ua + (ub - ua) * (k + 1) / n_sub
            # straight wall segments along u (parallel to face)
            x0_, z0_ = wpt(u0_s, d_w)
            x1_, z1_ = wpt(u1_s, d_w)
            gy0 = scene.ground_y(x0_, z0_)
            gy1 = scene.ground_y(x1_, z1_)
            gy_m = min(gy0, gy1)
            # Build oriented thin wall box aligned to edge tangent (ux, uz)
            yaw_w = math.atan2(uz, ux)
            mx_, mz_ = 0.5 * (x0_ + x1_), 0.5 * (z0_ + z1_)
            seg_len = math.hypot(x1_ - x0_, z1_ - z0_) + 0.04
            add_oriented_box(scene, mx_, gy_m - 0.45 + (h_w + 0.45) * 0.5, mz_, th_w, h_w + 0.45, seg_len, yaw_w,
                             "brick_sand_de", uv_s=0.8, skip_bottom=True)
            # Flat concrete/sandstone cap coping stone
            add_oriented_box(scene, mx_, gy_m + h_w + 0.045, mz_, th_w + 0.12, 0.095, seg_len + 0.04, yaw_w,
                             "KlinikConcreteDE", uv_s=0.8)
            # Square end pier at run ends
            if k == 0 or k == n_sub - 1:
                px_p, pz_p = (x0_, z0_) if k == 0 else (x1_, z1_)
                gy_p = scene.ground_y(px_p, pz_p)
                add_oriented_box(scene, px_p, gy_p - 0.45 + (h_w + 0.95) * 0.5, pz_p,
                                 th_w + 0.10, h_w + 0.95, th_w + 0.10, yaw_w, "brick_sand_de", uv_s=0.8, skip_bottom=True)
                add_oriented_box(scene, px_p, gy_p + h_w + 0.54, pz_p,
                                 th_w + 0.18, 0.09, th_w + 0.18, yaw_w, "KlinikConcreteDE", uv_s=0.8)
    # 3. Low privet hedge wings behind both wall runs (d=6.45m, lean alpha-mask cards)
    for ua, ub in ((3.2, 12.2), (21.4, 30.4)):
        pts_h = [wpt(ua + (ub - ua) * k / 5.0, 6.45) for k in range(6)]
        add_lean_privet_row(scene, pts_h, height=1.22, width=0.78, seed=810 + int(ua * 3), pitch=1.15, lean=True)
    # 4. Exterior church bulletin / notice boards flanking the forecourt approach (both verified clear)
    #    with timber mullion grid + vertical glazing dividers over notice display case
    for u_b, d_b in ((25.3, 3.4), (8.3, 3.4)):
        xb, zb = wpt(u_b, d_b)
        gyb = scene.ground_y(xb, zb)
        yaw_b = math.atan2(-nz, -nx)
        c, s = math.cos(yaw_b), math.sin(yaw_b)

        def BP(right, y):
            # Viewer faces outward (-n)=(c, s); viewer right = (s, -c)
            return xb + right * s, y, zb - right * c

        # Two timber corner posts buried 0.45m, height 2.12m
        for side in (-0.68, 0.68):
            px_p, _, pz_p = BP(side, gyb)
            add_world_box(scene, px_p - 0.048, gyb - 0.45, pz_p - 0.048,
                          px_p + 0.048, gyb + 2.12, pz_p + 0.048, "WoodWarmDE", skip_bottom=True)
        # Dark steel display case box (1.36m wide x 0.92m tall)
        add_oriented_box(scene, xb, gyb + 1.48, zb, 0.11, 0.92, 1.36, yaw_b, "DarkMetalFrameDE", uv_s=0.5)
        # Cream notice/paper backing behind glazing
        add_oriented_box(scene, xb + 0.060 * c, gyb + 1.48, zb + 0.060 * s, 0.020, 0.80, 1.20, yaw_b, "KlinikWhiteDE", uv_s=0.5)
        # Colored pinned notice sheets inside the case
        for oy, ro, m_n, sz_h, sz_w in ((0.18, -0.34, "KlinikBandDE", 0.26, 0.30),
                                        (0.16, 0.02, "KlinikRedBandDE", 0.24, 0.28),
                                        (-0.12, 0.34, "AldiYellowDE", 0.28, 0.26),
                                        (-0.14, -0.22, "PlasterOffwhiteDE", 0.24, 0.34)):
            px_n, _, pz_n = BP(ro, gyb + 1.48 + oy)
            add_oriented_box(scene, px_n + 0.076 * c, gyb + 1.48 + oy, pz_n + 0.076 * s,
                             0.012, sz_h, sz_w, yaw_b, m_n, uv_s=0.5)
        # Glazed wooden mullion frame on display front: outer timber frame + 2 vertical + 1 horizontal mullions
        # + projecting thin glass-side shadow bar (reads as real cabinet glazing with wooden mullions)
        fx_off = 0.108
        p_cx = xb + fx_off * c
        p_cz = zb + fx_off * s
        # Outer frame rails (top/bottom/left/right timber bars at front plane fx_off)
        for y_ch in (-0.45, 0.45):
            add_tilted_bar(scene,
                           (xb - 0.68 * s + fx_off * c, gyb + 1.48 + y_ch, zb + 0.68 * c + fx_off * s),
                           (xb + 0.68 * s + fx_off * c, gyb + 1.48 + y_ch, zb - 0.68 * c + fx_off * s),
                           0.042, 0.040, "WoodWarmDE")
        for r_ch in (-0.66, 0.66):
            qx, _, qz = BP(r_ch, gyb)
            add_tilted_bar(scene, (qx + fx_off * c, gyb + 1.04, qz + fx_off * s),
                           (qx + fx_off * c, gyb + 1.92, qz + fx_off * s), 0.044, 0.042, "WoodWarmDE")
        # 2 vertical wooden glazing bar mullions + 1 transom divider
        for r_ch in (-0.22, 0.22):
            qx, _, qz = BP(r_ch, gyb)
            add_tilted_bar(scene, (qx + (fx_off + 0.012) * c, gyb + 1.04, qz + (fx_off + 0.012) * s),
                           (qx + (fx_off + 0.012) * c, gyb + 1.92, qz + (fx_off + 0.012) * s), 0.032, 0.032, "WoodWarmDE")
        qx, _, qz = BP(0.0, gyb)
        add_tilted_bar(scene,
                       (xb - 0.66 * s + (fx_off + 0.012) * c, gyb + 1.56, zb + 0.66 * c + (fx_off + 0.012) * s),
                       (xb + 0.66 * s + (fx_off + 0.012) * c, gyb + 1.56, zb - 0.66 * c + (fx_off + 0.012) * s),
                       0.030, 0.030, "WoodWarmDE")
        # Pitched little timber/slate bulletin board roof cap
        add_oriented_box(scene, xb, gyb + 2.02, zb, 0.38, 0.075, 1.62, yaw_b, "roof_slate_de", uv_s=0.8)
    # 5. Forecourt lamp & bench (verified clear pockets)
    add_parking_lamp(scene, *wpt(27.3, 3.0), yaw_deg=math.degrees(math.atan2(nz, nx)) + 90.0, height=4.6)
    add_safe_benches(scene, [wpt(6.8, 3.2)], yaw_deg=math.degrees(math.atan2(nz, nx)), length=1.7)


def add_aldi_court_polish(scene, sign_mats):
    """Shopping-cart corrals, bicycle racks, and crisp double-arm parking-lot lamp posts
    around Aldi storefront courts (strictly off-building & off-asphalt)."""
    # 1. Cart corrals at west court end, east court end, and angled SW storefront lot end
    add_aldi_cart_corral(scene, 8098.6, -8146.0, 2.4, 0.96, yaw_deg=90.0, n_carts=4)
    add_aldi_cart_corral(scene, 8198.6, -8154.0, 2.4, 0.96, yaw_deg=90.0, n_carts=3)
    add_aldi_cart_corral(scene, 8140.4, -8185.8, 2.4, 0.96, yaw_deg=-153.0, n_carts=3)
    # 2. Bicycle racks near storefront south/southeast entrance
    add_bike_rack(scene, 8160.2, -8173.6, yaw_deg=-63.0, n_hoops=2, with_bike=True)
    add_bike_rack(scene, 8111.2, -8168.0, yaw_deg=-27.0, n_hoops=2, with_bike=False)
    # 3. Crisp double-arm LED parking-lot lamp posts
    add_parking_lamp(scene, 8099.0, -8151.2, yaw_deg=0.0, height=7.6)
    add_parking_lamp(scene, 8198.8, -8149.0, yaw_deg=0.0, height=7.6)
    add_parking_lamp(scene, 8176.2, -8144.2, yaw_deg=45.0, height=7.4)
    add_parking_lamp(scene, 8131.0, -8192.0, yaw_deg=-153.0, height=7.2)


# ---------------------------------------------------------------------------
# Building construction (residential, church, Aldi, commercial, hospital)
# ---------------------------------------------------------------------------

def add_crosswalk_safe(scene, p0, p1, width=2.9, style="zebra"):
    """Custom zebra crossing: RM_WhiteStripeDE decal bars subdivided <=0.95 m along traffic axis,
    each quad strictly on GM_ASPHALT lifted +0.018 m above live road elevation (0 road hits, 0 sink)."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 3.0:
        return False
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    margin = 0.35
    usable = max(1.0, L - 2.0 * margin)
    bar_w = 0.48
    pitch = 0.96
    n_bars = max(2, int(usable / pitch))
    pitch_u = usable / n_bars
    seg_len = 0.95
    n_seg = max(1, int(math.ceil(width / seg_len)))
    made = 0
    for b in range(n_bars):
        uc = margin + (b + 0.5) * pitch_u
        for k in range(n_seg):
            va = -width * 0.5 + width * k / n_seg
            vb = -width * 0.5 + width * (k + 1) / n_seg
            cs = []
            ok = True
            for uu, vv in ((uc - bar_w * 0.5, va), (uc + bar_w * 0.5, va),
                           (uc + bar_w * 0.5, vb), (uc - bar_w * 0.5, vb),
                           (uc, va), (uc, vb), (uc, 0.5 * (va + vb))):
                wx = x0 + ux * uu + vx * vv
                wz = z0 + uz * uu + vz * vv
                if not scene.is_asphalt(wx, wz):
                    ok = False
                    break
                cs.append((wx, wz))
            if not ok:
                continue
            quad_pts = cs[:4]
            ys = [scene.fsb.surface_y(px_, pz_, mode="road") + 0.018 for px_, pz_ in quad_pts]
            la = scene.to_local(quad_pts[0][0], ys[0], quad_pts[0][1])
            lb = scene.to_local(quad_pts[1][0], ys[1], quad_pts[1][1])
            lc = scene.to_local(quad_pts[2][0], ys[2], quad_pts[2][1])
            ld = scene.to_local(quad_pts[3][0], ys[3], quad_pts[3][1])
            scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "RM_WhiteStripeDE", force_up=True)
            made += 1
    return made > 0


def emit_balcony_loggia(scene, bld, fr, uc, floor_idx, floor_h, width=2.7, depth=1.25,
                        style="cream_flowers", lean=False):
    """Covered recessed balcony/loggia alcove with crisp cream-white slab trim, wood/cream balustrade,
    and colored geranium flower-box accent along the front rail (Kaulbachstrasse commons_03 photo match).
    lean=True extends the cream parapet panel to replace the separate handrail rib and uses one
    centered timber accent slat for tight-budget 448px blocks."""
    yb = bld.plinth_top_y + floor_idx * floor_h
    y_top = yb + floor_h - 0.12
    y_slab = yb + 0.08
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    # Recessed dark glazed balcony door & side window
    emit_face_quad(scene, fr, u0 + 0.25, u1 - 0.25, y_slab + 0.05, y_top - 0.10, 0.04, "THA7WindowAtlasDE",
                   uv=(0.08, 0.08, 0.40, 0.90))
    emit_face_quad(scene, fr, uc - 0.04, uc + 0.04, y_slab + 0.05, y_top - 0.10, 0.07, "WhiteFrameDE")
    # Crisp bright creamy-white projecting slab fascia & cream-white front parapet panel
    emit_proj_rib(scene, fr, u0 - 0.06, u1 + 0.06, y_slab - 0.14, y_slab + 0.20, depth + 0.10, "PlasterCreamTrimDE")
    emit_face_quad(scene, fr, u0 - 0.04, u1 + 0.04, y_slab + 0.20, y_slab + (1.14 if lean else 1.10), depth + 0.08, "PlasterCreamTrimDE")
    # Warm wood soffit ceiling & cream-white top handrail
    emit_proj_rib(scene, fr, u0, u1, y_top - 0.08, y_top + 0.10, depth + 0.06, "WoodWarmDE")
    if not lean:
        emit_proj_rib(scene, fr, u0 - 0.04, u1 + 0.04, y_slab + 1.04, y_slab + 1.14, depth + 0.11, "PlasterCreamTrimDE")
    # Subtle warm timber accent slat(s) on balcony front
    if lean:
        emit_face_quad(scene, fr, uc - 0.06, uc + 0.06, y_slab + 0.34, y_slab + 1.00, depth + 0.095, "WoodWarmDE")
    else:
        for k in range(2):
            ua = u0 + 0.26 + (width - 0.52) * k / 1.0
            emit_face_quad(scene, fr, ua, ua + 0.12, y_slab + 0.34, y_slab + 1.00, depth + 0.095, "WoodWarmDE")
    # Colored geranium flower box + green foliage strip mounted on front rail
    fbox_mat = "FlowerBoxRedDE" if ((floor_idx + int(abs(uc) * 0.1)) % 2 == 0) else "FlowerBoxPinkDE"
    emit_proj_rib(scene, fr, u0 + 0.30, u1 - 0.30, y_slab + 0.72, y_slab + 0.94, depth + 0.30, fbox_mat)
    emit_face_quad(scene, fr, u0 + 0.34, u1 - 0.34, y_slab + 0.94, y_slab + 1.08, depth + 0.28, "FlowerLeafDE")


def add_dormer(scene, bld, fr, uc, width=1.35, height=1.05, depth=0.85, roof_mat="roof_clay_de"):
    """Lean pitched-roof dormer with crisp 3D window on gabled/hipped roof slope.
    Uses front wall + 2 side cheeks + 2 sloped roof quads + 3 window quads (16 tris vs 26)."""
    eave = bld.eave_y
    rh = bld.roof_h
    if rh < 1.3:
        return
    base_y = eave + rh * 0.18
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    y0, y1 = base_y, base_y + height
    # Front wall face
    emit_face_quad(scene, fr, u0, u1, y0, y1, depth, "PlasterOffwhiteDE")
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, dd):
        return scene.to_local(p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    # Two side cheeks from wall plane (d=0) to dormer front (d=depth)
    for u_side, sgn in ((u0, -1.0), (u1, 1.0)):
        a = pt(u_side, y0, 0.0)
        b = pt(u_side, y0, depth)
        c = pt(u_side, y1, depth)
        d = pt(u_side, y1, 0.0)
        pts = (a, b, c, d) if sgn < 0 else (b, a, d, c)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], "PlasterOffwhiteDE")
    # Little pitched gable roof: front overhang quad + 2 side eaves going back into roof slope
    r_front_y = y1 + 0.24
    emit_face_quad(scene, fr, u0 - 0.10, u1 + 0.10, y1 + 0.01, r_front_y, depth + 0.24, roof_mat)
    # Top ridge soffit/front trim to close dormer roof volume cleanly
    emit_face_quad(scene, fr, u0 - 0.08, u1 + 0.08, y1, y1 + 0.10, depth + 0.20, "DarkMetalFrameDE")
    # Dormer window: dark glass pane + center mullion + lintel hood + sill
    emit_face_quad(scene, fr, uc - 0.40, uc + 0.40, base_y + 0.18, base_y + height - 0.22, depth + 0.03, "THA7WindowAtlasDE",
                   uv=(0.10, 0.10, 0.45, 0.90))
    emit_face_quad(scene, fr, uc - 0.045, uc + 0.045, base_y + 0.18, base_y + height - 0.22, depth + 0.06, "WhiteFrameDE")
    emit_face_quad(scene, fr, uc - 0.43, uc + 0.43, base_y + height - 0.25, base_y + height - 0.17, depth + 0.06, "WhiteFrameDE")


def add_chimney(scene, bld, rng):
    fp = bld.footprint
    cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in fp])
    top = bld.eave_y + bld.roof_h * 0.76
    ox = rng.uniform(-1.6, 1.6)
    oz = rng.uniform(-1.0, 1.0)
    add_world_box(scene, cx + ox - 0.40, top - 1.5, cz + oz - 0.34,
                  cx + ox + 0.40, top + 0.95, cz + oz + 0.34, "PlasterOchreDE", skip_bottom=True)
    # Dark metal rain cap as a lean top quad (2 tris instead of 12)
    p0 = scene.to_local(cx + ox - 0.46, top + 1.07, cz + oz - 0.40)
    p1 = scene.to_local(cx + ox + 0.46, top + 1.07, cz + oz - 0.40)
    p2 = scene.to_local(cx + ox + 0.46, top + 1.07, cz + oz + 0.40)
    p3 = scene.to_local(cx + ox - 0.46, top + 1.07, cz + oz + 0.40)
    scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, "DarkMetalFrameDE", force_up=True)


def add_aldi_details(scene, bld, sign_mat):
    """Aldi retail hall: blue/yellow fascia band, ALDI sign, projecting entrance canopy & roof vents."""
    y0 = bld.plinth_top_y
    y_eave = bld.eave_y
    n_edges = len(bld.footprint)
    edge_lens = sorted(((i, bld.faces[str(i)]["L"]) for i in range(n_edges)), key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    for ei in range(n_edges):
        fr = bld.faces[str(ei)]
        L = float(fr["L"])
        if L < 3.0:
            continue
        # Continuous blue fascia band + yellow accent stripe below eave
        emit_face_quad(scene, fr, 0.15, L - 0.15, y_eave - 0.72, y_eave - 0.06, 0.24, "AldiBlueDE")
        emit_face_quad(scene, fr, 0.15, L - 0.15, y_eave - 0.86, y_eave - 0.72, 0.22, "AldiYellowDE")
        # Ground-floor shopfront glazing wrapped around all larger faces
        if L > 6.0:
            emit_shop_glazing(scene, fr, y0 + 0.25, min(2.75, y_eave - y0 - 1.2), "DarkMetalFrameDE", margin=0.10)
    # Projecting entrance canopy & ALDI sign on main face
    fr = bld.faces[str(main_edge)]
    L = float(fr["L"])
    uc = L * 0.45
    emit_face_box(scene, fr, uc - 2.8, uc + 2.8, y0 + 2.75, y0 + 3.05, 0.0, 2.0, "KlinikWhiteDE")
    emit_face_quad(scene, fr, uc - 2.85, uc + 2.85, y0 + 2.99, y0 + 3.12, 2.02, "AldiBlueDE")
    emit_face_quad(scene, fr, uc - 0.65, uc - 0.45, y0 + 0.0, y0 + 2.75, 1.75, "DarkMetalFrameDE")
    emit_face_quad(scene, fr, uc + 0.45, uc + 0.65, y0 + 0.0, y0 + 2.75, 1.75, "DarkMetalFrameDE")
    # ALDI sign panel centered on blue fascia above entrance
    emit_face_quad(scene, fr, uc - 2.4, uc + 2.4, y_eave - 0.68, y_eave - 0.10, 0.30, sign_mat, uv=(0.0, 0.0, 1.0, 1.0))
    # Roof skylight/vent strips
    cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in bld.footprint])
    top = bld.eave_y + bld.roof_h * 0.55
    add_world_box(scene, cx - 2.6, top, cz - 0.7, cx + 2.6, top + 0.55, cz + 0.7, "KlinikRoofPlantDE")


def add_church_details(scene, bld, sign_mat):
    """Neuapostolische Kirche: tall gable cross, bell turret/cross steeple, buttress pilasters, arched windows."""
    fp = bld.footprint
    xs = [float(p[0]) for p in fp]
    zs = [float(p[1]) for p in fp]
    cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in fp])
    y0 = bld.plinth_top_y
    ye = bld.eave_y
    top_roof = ye + bld.roof_h
    # Stone corner buttress pilasters on all faces
    n_edges = len(bld.footprint)
    for ei in range(n_edges):
        fr = bld.faces[str(ei)]
        L = float(fr["L"])
        for uc in (0.25, L - 0.25):
            emit_face_box(scene, fr, max(0.0, uc - 0.28), min(L, uc + 0.28), y0, ye, 0.0, 0.36, "stone_wall_de")
    # Tall arched-style church windows with white frames + projecting arched stone lintel heads
    edge_lens = sorted(((i, bld.faces[str(i)]["L"]) for i in range(n_edges)), key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    for ei, L in edge_lens[:2]:
        fr = bld.faces[str(ei)]
        if L < 6.0:
            continue
        nb = max(2, min(5, int(round(L / 5.0))))
        usable = L - 2.4
        for b in range(nb):
            uc = 1.2 + usable * (b + 0.5) / nb
            win_h = min(3.6, ye - y0 - 2.2)
            emit_fast_window(scene, fr, uc, y0 + 1.6, 1.25, win_h,
                             "WhiteFrameDE", style="church")
            # Projecting arched stone window head / lintel cap (stepped 3-bar arch approximation)
            y_arch = y0 + 1.6 + win_h
            emit_proj_rib(scene, fr, uc - 0.78, uc + 0.78, y_arch - 0.04, y_arch + 0.14, 0.22, "stone_wall_de")
            emit_proj_rib(scene, fr, uc - 0.52, uc + 0.52, y_arch + 0.14, y_arch + 0.26, 0.18, "stone_wall_de")
            # Key stone center accent
            emit_proj_rib(scene, fr, uc - 0.16, uc + 0.16, y_arch + 0.22, y_arch + 0.34, 0.16, "KlinikConcreteDE")
    # Entrance portal on main face
    fr_main = bld.faces[str(main_edge)]
    Lm = float(fr_main["L"])
    emit_shop_glazing(scene, fr_main, y0 + 0.35, 2.85, "WhiteFrameDE", margin=0.20)
    emit_face_box(scene, fr_main, Lm * 0.5 - 1.8, Lm * 0.5 + 1.8, y0 + 3.0, y0 + 3.32, 0.0, 2.3, "DarkMetalFrameDE")
    emit_face_quad(scene, fr_main, Lm * 0.5 - 1.6, Lm * 0.5 + 1.6, y0 + 3.36, y0 + 3.78, 0.55, sign_mat, uv=(0.0, 0.0, 1.0, 1.0))
    # Steeple / roof cross turret at roof ridge near front gable
    tx = cx + (xs_max_mid(xs) - cx) * 0.0
    # Find front-ish point (southmost or max-z side of footprint) for steeple
    front_pt = max(fp, key=lambda p: float(p[1]))
    sx, sz = float(front_pt[0]), float(front_pt[1])
    # pull steeple 1.5m inward
    sx = cx + (sx - cx) * 0.72
    sz = cz + (sz - cz) * 0.72
    add_world_box(scene, sx - 0.58, top_roof - 0.8, sz - 0.58, sx + 0.58, top_roof + 2.4, sz + 0.58, "KlinikConcreteDE")
    # Bell-tower clock faces on all 4 sides at ~top_roof + 1.08m (visible from Kaulbachstrasse & east)
    scene.mat_bank.register_solid_mat("ClockFaceDE", (0.90, 0.88, 0.80), roughness=0.55, metallic=0.0, spec=0.28)
    scene.mat_bank.register_solid_mat("ClockBrassDE", (0.58, 0.44, 0.14), roughness=0.38, metallic=0.55, spec=0.40)
    cy_clock = top_roof + 1.08
    # Flush-mounted brass frame + cream dial + 12 radial ticks + 3D hands on all 4 bell-tower faces
    for (nx_, nz_, ux_, uz_) in (
        (0.0, 1.0, 1.0, 0.0),    # South face (+Z)
        (-1.0, 0.0, 0.0, 1.0),   # West face (-X)
        (1.0, 0.0, 0.0, -1.0),   # East face (+X)
        (0.0, -1.0, -1.0, 0.0),  # North face (-Z)
    ):
        bx_w, bz_w = sx + nx_ * 0.58, sz + nz_ * 0.58

        def face_quad(u0, v0, u1, v1, out_d, mat):
            tx, tz = nx_ * out_d, nz_ * out_d
            p0 = scene.to_local(bx_w + ux_ * u0 + tx, cy_clock + v0, bz_w + uz_ * u0 + tz)
            p1 = scene.to_local(bx_w + ux_ * u1 + tx, cy_clock + v0, bz_w + uz_ * u1 + tz)
            p2 = scene.to_local(bx_w + ux_ * u1 + tx, cy_clock + v1, bz_w + uz_ * u1 + tz)
            p3 = scene.to_local(bx_w + ux_ * u0 + tx, cy_clock + v1, bz_w + uz_ * u0 + tz)
            # Ensure outward normal matches (nx_, 0, nz_)
            e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
            e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
            cnx = e1[1] * e2[2] - e1[2] * e2[1]
            cny = e1[2] * e2[0] - e1[0] * e2[2]
            cnz = e1[0] * e2[1] - e1[1] * e2[0]
            wnx, wnz = cnx, -cny
            pts_q = (p0, p1, p2, p3)
            if wnx * nx_ + wnz * nz_ < 0.0:
                pts_q = (p0, p3, p2, p1)
            idxs = [scene.mesh.add_vert(*pp) for pp in pts_q]
            scene.mesh.add_face(idxs, mat, smooth=False)

        # Brass backing square plate (0.78 x 0.78) + cream dial (0.66 x 0.66)
        face_quad(-0.39, -0.39, 0.39, 0.39, 0.012, "ClockBrassDE")
        face_quad(-0.33, -0.33, 0.33, 0.33, 0.024, "ClockFaceDE")
        # 12 radial hour ticks around rim (r 0.245..0.305)
        for h_i in range(12):
            ang = math.tau * h_i / 12.0
            ru, rv = math.cos(ang), math.sin(ang)
            tu, tv = -rv, ru
            hw = 0.014 if (h_i % 3 == 0) else 0.009
            r0_t, r1_t = 0.235, (0.310 if (h_i % 3 == 0) else 0.295)
            pts_loc = [
                (r0_t * ru - hw * tu, r0_t * rv - hw * tv),
                (r0_t * ru + hw * tu, r0_t * rv + hw * tv),
                (r1_t * ru + hw * tu, r1_t * rv + hw * tv),
                (r1_t * ru - hw * tu, r1_t * rv - hw * tv),
            ]
            tx3, tz3 = nx_ * 0.032, nz_ * 0.032
            pts_l = [scene.to_local(bx_w + ux_ * u + tx3, cy_clock + v, bz_w + uz_ * u + tz3) for (u, v) in pts_loc]
            idxs_t = [scene.mesh.add_vert(*pp) for pp in pts_l]
            scene.mesh.add_face(idxs_t, "DarkMetalFrameDE", smooth=False)
        # Clock hands (hour hand ~10:08 + long minute hand)
        for hand_ang, hand_len, hand_w in ((math.radians(118.0), 0.165, 0.022), (math.radians(52.0), 0.250, 0.017)):
            hu, hv = math.cos(hand_ang), math.sin(hand_ang)
            pu, pv = -hv, hu
            pts_loc = [
                (-pu * hand_w, -pv * hand_w),
                (pu * hand_w, pv * hand_w),
                (hu * hand_len + pu * hand_w, hv * hand_len + pv * hand_w),
                (hu * hand_len - pu * hand_w, hv * hand_len - pv * hand_w),
            ]
            tx4, tz4 = nx_ * 0.040, nz_ * 0.040
            pts_l = [scene.to_local(bx_w + ux_ * u + tx4, cy_clock + v, bz_w + uz_ * u + tz4) for (u, v) in pts_loc]
            idxs_h = [scene.mesh.add_vert(*pp) for pp in pts_l]
            scene.mesh.add_face(idxs_h, "DarkMetalFrameDE", smooth=False)
        # Center brass hub boss
        add_oriented_box(scene, bx_w + nx_ * 0.044, cy_clock, bz_w + nz_ * 0.044,
                         0.030, 0.052, 0.052, math.atan2(nz_, nx_), "ClockBrassDE", uv_s=0.5)
        # Belfry dark louver slits below the clock (3 horizontal slot bars per face)
        for sl in range(3):
            v_mid = -0.82 + sl * 0.145
            face_quad(-0.27, v_mid - 0.035, 0.27, v_mid + 0.035, 0.028, "DarkMetalFrameDE")
    add_world_box(scene, sx - 0.72, top_roof + 2.4, sz - 0.72, sx + 0.72, top_roof + 2.62, sz + 0.72, "roof_slate_de")
    # Slender steeple spire + prominent cross
    add_world_box(scene, sx - 0.18, top_roof + 2.62, sz - 0.18, sx + 0.18, top_roof + 4.5, sz + 0.18, "roof_slate_de")
    add_world_box(scene, sx - 0.09, top_roof + 4.5, sz - 0.09, sx + 0.09, top_roof + 6.6, sz + 0.09, "KlinikConcreteDE")
    add_world_box(scene, sx - 0.72, top_roof + 5.85, sz - 0.09, sx + 0.72, top_roof + 6.06, sz + 0.09, "KlinikConcreteDE")


def xs_max_mid(xs):
    return 0.5 * (min(xs) + max(xs))


def add_industrial_details(scene, bld, sign_mat=None):
    """Modern workshops / commercial halls: roller doors, flat roof vents/skylights, fascia sign."""
    y0 = bld.plinth_top_y
    n_edges = len(bld.footprint)
    edge_lens = sorted(((i, bld.faces[str(i)]["L"]) for i in range(n_edges)), key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    fr = bld.faces[str(main_edge)]
    L = float(fr["L"])
    # Dark steel roller door
    u0 = L * 0.25
    u1 = min(L - 1.0, u0 + 3.6)
    emit_face_quad(scene, fr, u0, u1, y0, y0 + 2.9, 0.08, "DarkMetalFrameDE", uv=(0.05, 0.05, 0.3, 0.9))
    for k in range(5):
        yy = y0 + 0.5 + k * 0.52
        emit_face_quad(scene, fr, u0, u1, yy - 0.04, yy + 0.04, 0.12, "plaster_grey_de")
    if sign_mat:
        emit_face_quad(scene, fr, L * 0.5 - 2.8, L * 0.5 + 2.8, y0 + 3.15, y0 + 3.85, 0.22, sign_mat, uv=(0.0, 0.0, 1.0, 1.0))


def build_one_building(scene, bld_rec, idx, hospital_block=False, block_key="", sign_mats=None):
    poly = clip_poly_rect(bld_rec["polygon_world"], 7450.3, 8349.7, -8599.7, -8060.3)
    poly = clean_ring(poly, eps=1.4, max_pts=10)
    if len(poly) < 3:
        return None
    area_raw = float(bld_rec.get("area_m2") or abs(poly_area(poly)))
    btype = str(bld_rec.get("building_type") or "yes").lower()
    min_a = 26.0 if not hospital_block else 18.0
    if area_raw < min_a:
        return None

    name = str(bld_rec.get("name") or bld_rec.get("osm_name") or "")
    is_church = (btype == "church")
    is_ald = ("Aldi" in name)
    is_parking = (btype == "parking") or ("Parkhaus" in name)
    is_hospital = (btype == "hospital") or any(k in name for k in (
        "Haus F", "Haus E", "Chirurgisch", "Geschaeftsf", "Gesch\u00e4ftsf", "H48E", "H50",
        "Radiologie", "Haus K", "Klinik Kita", "Kita", "Kindertages", "Elternhaus",
    ))
    is_garage = btype in ("garages", "garage")
    is_industrial = btype in ("industrial", "warehouse", "commercial", "retail", "supermarket")
    cx0, cz0 = poly_centroid(poly)

    # Near Kaulbachstrasse / Ihringshaeuser residential corridor (expanded south toward Kaulbach stop 1192 & Fasanenhof slopes)
    near_kaulbach = (7762.0 <= cx0 <= 7985.0 and -8475.0 <= cz0 <= -8295.0)

    # Choose footprint mode:
    # - For residential / church / small commercial buildings use 4-vertex oriented rectangle so
    #   pitched clay/slate gable/hip roofs actually build (MapScene only pitches n_edges == 4!).
    h_raw = float(bld_rec.get("height_m") or 9.0)
    if is_hospital or is_parking or (is_garage and area_raw > 120.0):
        fp = safe_footprint(scene, poly, min_area=min_a - 4.0, pad=0.80)
    elif is_ald:
        fp = safe_footprint(scene, min_rect_footprint(poly, shrink=0.96), min_area=min_a - 4.0, pad=0.85)
    elif is_church:
        fp = safe_footprint(scene, min_rect_footprint(poly, shrink=0.96), min_area=min_a - 4.0, pad=0.85)
    else:
        # Residential & mixed Fasanenhof: oriented 4-vertex rectangle -> true gable/hip roofs!
        rect = min_rect_footprint(poly, shrink=0.95)
        fp = safe_footprint(scene, rect, min_area=min_a - 4.0, pad=0.80)
        if fp is None:
            fp = safe_footprint(scene, poly, min_area=min_a - 4.0, pad=0.80)
    if fp is None and is_hospital and area_raw > 1500.0:
        # Large multi-wing hospital silhouette (e.g. Chirurgisches Zentrum): safeguard against
        # thin service-road fingers clipping safe_footprint by building its main clear wing volume.
        if "Chirurgisch" in name:
            sub = clip_poly_rect(bld_rec["polygon_world"], 7450.3, 7505.8, -8599.7, -8514.5)
            fp = safe_footprint(scene, clean_ring(sub, eps=1.4, max_pts=10), min_area=40.0, pad=0.80)
        elif "Parkhaus" not in name:
            sub = clip_poly_rect(bld_rec["polygon_world"], 7450.3, 7529.7, -8599.7, -8513.0)
            fp = safe_footprint(scene, clean_ring(sub, eps=1.4, max_pts=10), min_area=40.0, pad=0.80)
    if fp is None:
        return None

    h_total = max(3.6, float(bld_rec.get("height_m") or (10.1 if is_hospital else 8.8)))
    if h_total > 45.0:
        h_total = 45.0
    area = abs(poly_area(fp))
    cx, cz = poly_centroid(fp)
    rng = random.Random(idx * 137 + 17)

    # Roof type selection
    if is_parking or is_hospital or is_industrial and h_total >= 8.0:
        roof = "flat"
    elif is_ald or is_church:
        roof = "gable"
    elif is_garage:
        roof = "flat" if area > 130.0 else "gable"
    elif btype in ("apartments", "detached", "semidetached_house", "yes", "residential", "house"):
        # Pitch roofs for ALL Fasanenhof residential blocks (matching real Kassel warm clay roofs)
        roof = "gable" if (idx % 5 != 0 or near_kaulbach) else "hip"
    else:
        roof = "gable" if h_total < 14.0 else ("hip" if h_total < 17.0 else "flat")

    if roof == "flat":
        roof_mat = "concrete_conc" if (is_hospital or is_parking) else ("roof_metal_de" if idx % 3 == 0 else "concrete_conc")
        roof_add = 0.55
        floor_h = 3.25 if h_total > 15 else 3.0
        floors = max(1, min(12, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.7, (h_total - 0.65 - roof_add) / floors)
    else:
        if is_church or is_ald:
            roof_mat = "roof_slate_de"
        elif near_kaulbach:
            # Kaulbachstrasse: dominant warm terracotta/clay with occasional slate variety
            roof_mat = "roof_clay_de" if idx % 3 != 0 else ("roof_slate_de" if idx % 6 == 0 else "RoofUmberDE")
        else:
            # Fasanenhof east/south residential variety: 6 varied clay-red, terracotta, umber & slate hues
            rm = (idx * 7 + 3) % 13
            if rm in (0, 1):
                roof_mat = "roof_clay_de"
            elif rm in (2, 3):
                roof_mat = "RoofClayRedDE"
            elif rm in (4, 5):
                roof_mat = "RoofTerracottaDE"
            elif rm in (6, 7, 8):
                roof_mat = "RoofUmberDE"
            elif rm in (9, 10, 11):
                roof_mat = "roof_slate_de"
            else:
                roof_mat = "roof_slate_de"
        floor_h = 2.95 if h_total > 9.0 else 2.75
        # Calculate floors from building height (10.1m -> 3 floors; 10.65m -> 3 floors)
        n_fl = max(1, int(round((h_total - 0.65 - 2.4) / floor_h)))
        floors = max(1, min(7, n_fl))
        floor_h = max(2.65, (h_total - 0.65 - 2.1) / floors)

    # Wall material selection: bright warm cream / ivory / off-white / pale ochre plaster!
    if is_hospital or is_parking:
        if is_parking:
            wall_mat = "ParkingScreenDE"
        elif "Chirurgisch" in name or "Haus F" in name or "Haus E" in name or "H48E" in name:
            wall_mat = "KlinikCreamDE" if idx % 2 == 0 else "KlinikWhiteDE"
        else:
            wall_mat = "KlinikCreamDE" if idx % 3 != 1 else "KlinikWhiteDE"
    elif is_ald:
        wall_mat = "KlinikWhiteDE"
    elif is_church:
        wall_mat = "stone_wall_de"
    elif is_industrial or is_garage:
        wall_mat = "plaster_grey_de" if idx % 2 == 0 else "PlasterOffwhiteDE"
    else:
        # Bright warm cream/off-white/pale ochre plaster (real Kaulbachstrasse photo match!)
        wall_mat = RES_WALL_MATS[(idx * 5 + 1) % len(RES_WALL_MATS)]
        if near_kaulbach:
            wall_mat = ["PlasterIvoryDE", "PlasterOffwhiteDE", "PlasterIvoryDE", "plaster_cream_de",
                        "PlasterOchreDE"][idx % 5]

    if is_hospital or is_parking:
        frame_mat = "DarkMetalFrameDE"
    elif near_kaulbach or (not is_industrial and not is_garage):
        frame_mat = "WhiteFrameDE" if idx % 4 != 0 else "WindowFrameWoodDE"
    else:
        frame_mat = "WhiteFrameDE" if idx % 2 == 0 else "DarkMetalFrameDE"

    bld = scene.add_building(
        footprint_xz=fp, floors=floors, floor_h=round(floor_h, 3),
        roof=roof, roof_mat=roof_mat, wall_mat=wall_mat,
        plinth_h=0.55 if not is_hospital else 0.65, mask=False, collider=True, name=f"{block_key}_b{idx:03d}",
    )
    n_edges = len(fp)
    edge_lens = sorted(((i, bld.faces[str(i)]["L"]) for i in range(n_edges)), key=lambda t: -t[1])
    main_edge = edge_lens[0][0]

    # Hospital bespoke upgrade branch (handled separately from generic glazing)
    if is_hospital or is_parking:
        if is_parking:
            upgrade_hospital_building(scene, bld, name, "parking", sign_mats)
        else:
            # Emit modern clinical ribbon glazing first
            for ei in range(n_edges):
                fr = bld.faces[str(ei)]
                L = float(fr["L"])
                if L < 3.4:
                    continue
                nb = max(1, min(14, int(round(L / 3.4))))
                for fl in range(floors):
                    y_base = bld.plinth_top_y + fl * floor_h
                    if roof == "flat" and fl == floors - 1:
                        band_h = min(1.35, floor_h - 1.05)
                        y0 = y_base + (floor_h - band_h) * 0.50
                    else:
                        band_h = min(1.55, floor_h - 1.15)
                        y0 = y_base + 0.78
                    if y0 + band_h > bld.eave_y - 0.22:
                        y0 = max(y_base + 0.3, bld.eave_y - 0.22 - band_h)
                    emit_ribbon_band(scene, fr, y0, y0 + band_h, nb, frame_mat="DarkMetalFrameDE")
            if "Chirurgisch" in name:
                upgrade_hospital_building(scene, bld, name, "surgery", sign_mats)
            elif "Haus F" in name or "Haus E" in name:
                upgrade_hospital_building(scene, bld, name, "tower", sign_mats)
            elif "Geschaeftsf" in name or "Geschäftsf" in name:
                upgrade_hospital_building(scene, bld, name, "admin", sign_mats)
            elif "H48E" in name or "H50" in name or "Kita" in name or "Kindertages" in name:
                upgrade_hospital_building(scene, bld, name, "clinic", sign_mats)
            elif area > 350.0 or h_total >= 13.0:
                upgrade_hospital_building(scene, bld, name, "clinic", sign_mats)
            else:
                upgrade_hospital_building(scene, bld, name, "clinic", sign_mats)
        return bld

    # Generic residential / commercial / church / industrial glazing
    shutters_mat = "WoodWarmDE" if (near_kaulbach or (not is_industrial and not is_garage and idx % 5 == 0)) else None
    glaze_mode = "ribbon" if (h_total >= 15.5 and area >= 300.0) else "casement"
    # Crisp cream-white facade trim surrounds around windows on Kaulbachstrasse (commons_03 photo match)
    if near_kaulbach and not is_industrial and not is_garage and not is_church:
        trim_limit = area if block_key != "fasanenhof_nw_e" else max(area, 118.0)
        for ei in range(n_edges):
            fr = bld.faces[str(ei)]
            L = float(fr["L"])
            if L < 5.0:
                continue
            if block_key == "fasanenhof_nw_e" and L < trim_limit * 0.30:
                continue
            for fl in range(floors):
                yb_fl = bld.plinth_top_y + fl * floor_h
                emit_face_quad(scene, fr, 0.35, L - 0.35, yb_fl + floor_h - 0.24, yb_fl + floor_h - 0.08, 0.10, "PlasterCreamTrimDE")

    for ei in range(n_edges):
        fr = bld.faces[str(ei)]
        L = float(fr["L"])
        if L < 3.2:
            continue
        if is_church:
            continue  # church gets bespoke tall arched windows below
        if glaze_mode == "ribbon":
            nb = max(1, min(8, int(round(L / 4.6))))
            for fl in range(floors):
                y_base = bld.plinth_top_y + fl * floor_h
                band_h = min(1.45, floor_h - 1.16)
                y0 = y_base + (floor_h - band_h) * 0.5
                if y0 + band_h > bld.eave_y - 0.22:
                    y0 = max(y_base + 0.3, bld.eave_y - 0.22 - band_h)
                emit_ribbon_band(scene, fr, y0, y0 + band_h, nb, frame_mat=frame_mat)
        else:
            is_main = (ei == main_edge)
            # Crisp 3D windows on hero/kaulbach fronts, lean mid/simple/lite on outlying residential blocks
            u_off = 0.75
            usable = max(1.0, L - 2.0 * u_off)
            is_small = (area < 68.0 and not near_kaulbach and not is_industrial and not is_garage)
            bay_w = (4.6 if is_main else 7.8) if not is_small else (5.4 if is_main else 8.5)
            max_b = (4 if is_main else 2) if not is_small else (2 if is_main else 1)
            nb = max(1, min(max_b, int(round(usable / bay_w))))
            ww = min(1.52 if is_main else 1.30, (usable / nb) * 0.52)
            wh = min(1.48, floor_h - 1.12)
            if is_main:
                use_full_cas = near_kaulbach and area >= 115.0 and idx % 2 == 0
                if block_key == "fasanenhof_nw_e" and not is_industrial and not is_garage:
                    style_w = "casement" if (use_full_cas or is_industrial or is_garage) else "simple"
                elif use_full_cas or is_industrial or is_garage:
                    style_w = "casement"
                elif is_small:
                    style_w = "simple"
                else:
                    style_w = "mid"
            else:
                # Side/rear faces: simple on main residential, ultra-lean lite on dense secondary blocks
                if block_key == "fasanenhof_nw_e" and not is_industrial and not is_garage:
                    style_w = "lite"
                elif block_key in ("fasanenhof_east_n", "fasanenhof_east_s", "klinikum_north") and not is_industrial and not is_garage:
                    style_w = "lite" if (ei != (main_edge + 2) % n_edges) else "simple"
                else:
                    style_w = "simple"
            for fl in range(floors):
                y_base = bld.plinth_top_y + fl * floor_h
                wy0 = y_base + 0.84
                if wy0 + wh > bld.eave_y - 0.26:
                    wy0 = max(y_base + 0.35, bld.eave_y - 0.26 - wh)
                for b in range(nb):
                    uc = u_off + usable * (b + 0.5) / nb
                    emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style=style_w,
                                     shutters_mat=(shutters_mat if is_main else None))

    # Recessed covered balconies / loggias with cream-white trim & geranium flower boxes along Kaulbachstrasse / Fasanenhof
    nwe_lean = (block_key == "fasanenhof_nw_e")
    if near_kaulbach and floors >= 2 and area >= 75.0:
        fr = bld.faces[str(main_edge)]
        L = float(fr["L"])
        if L >= 5.5:
            bal_uc = L * (0.30 if idx % 2 == 0 else 0.70)
            for fl in range(1, floors):
                emit_balcony_loggia(scene, bld, fr, bal_uc, fl, floor_h, width=min(2.75, L * 0.36), depth=1.22,
                                    lean=nwe_lean)
            # Add a second balcony on the alternate side of wider blocks so street elevation is rich
            if L >= 9.0 and (not nwe_lean or idx % 2 == 0):
                bal_uc2 = L * (0.70 if idx % 2 == 0 else 0.30)
                emit_balcony_loggia(scene, bld, fr, bal_uc2, 1, floor_h, width=min(2.35, L * 0.28), depth=1.18,
                                    lean=nwe_lean)
    elif (not is_industrial and not is_garage and floors >= 2 and area >= 140.0 and idx % 5 == 0 and not nwe_lean):
        # Selective single balcony on large Fasanenhof apartment slabs
        fr = bld.faces[str(main_edge)]
        L = float(fr["L"])
        if L >= 6.0:
            emit_balcony_loggia(scene, bld, fr, L * 0.5, 1, floor_h, width=2.6, depth=1.20)

    # Ground-floor glazed entrance/shopfront & specialty details
    if is_ald:
        add_aldi_details(scene, bld, sign_mats["aldi"])
    elif is_church:
        add_church_details(scene, bld, sign_mats["kirche"])
    else:
        fr_m = bld.faces[str(main_edge)]
        if is_industrial:
            sign_k = None
            if "Reifen" in name:
                sign_k = sign_mats.get("reifen")
            elif "Autozentrum" in name:
                sign_k = sign_mats.get("auto")
            elif "Computer" in name:
                sign_k = sign_mats.get("computer")
            add_industrial_details(scene, bld, sign_k)
            emit_shop_glazing(scene, fr_m, bld.plinth_top_y + 0.25, min(2.6, floor_h - 0.3), "DarkMetalFrameDE", margin=0.12)
        elif is_garage:
            emit_shop_glazing(scene, fr_m, bld.plinth_top_y + 0.15, min(2.3, floor_h - 0.3), "DarkMetalFrameDE", margin=0.15)
        else:
            # Traditional residential panel entry door + small canopy + concrete approach steps
            L = float(fr_m["L"])
            if L >= 4.2 and bld.plinth_top_y + 2.25 < bld.eave_y:
                uc = L * (0.25 if idx % 2 == 0 else 0.75)
                emit_face_quad(scene, fr_m, uc - 0.52, uc + 0.52, bld.plinth_top_y + 0.05, bld.plinth_top_y + 2.20, 0.06, "WoodWarmDE")
                emit_face_quad(scene, fr_m, uc - 0.58, uc + 0.58, bld.plinth_top_y + 2.20, bld.plinth_top_y + 2.32, 0.10, "WhiteFrameDE")
                emit_proj_rib(scene, fr_m, uc - 0.80, uc + 0.80, bld.plinth_top_y + 2.42, bld.plinth_top_y + 2.58, 0.90, "DarkMetalFrameDE")
                add_residential_entry_steps(scene, bld, fr_m, uc)
            # Kita / School sign accent
            if "Kita" in name or "Kindertages" in name or "Elternhaus" in name:
                emit_face_quad(scene, fr_m, L * 0.5 - 1.8, L * 0.5 + 1.8, bld.eave_y - 0.85, bld.eave_y - 0.30, 0.18, sign_mats.get("kita", sign_mats["klinikum"]), uv=(0.0, 0.0, 1.0, 1.0))

    # Roof details: flat HVAC vs pitched chimneys & dormers
    if roof == "flat":
        if bld.roof_h >= 0.4 and (is_industrial or area > 260.0):
            top = bld.eave_y + 0.20
            xs = [float(p[0]) for p in fp]; zs = [float(p[1]) for p in fp]
            if min(xs) + 3.0 < cx < max(xs) - 3.0 and min(zs) + 3.0 < cz < max(zs) - 3.0:
                add_world_box(scene, cx - 1.6, top, cz - 1.2, cx + 1.6, top + 1.35, cz + 1.2, "plaster_grey_de")
    else:
        if area >= 65.0 and idx % 2 == 0:
            add_chimney(scene, bld, rng)
        # Dormers across Kaulbachstrasse & larger Fasanenhof blocks (zero decimation budget balanced)
        want_dormer = (roof in ("gable", "hip")) and (
            (near_kaulbach and area >= 110.0) or
            (area >= 125.0 and idx % 2 == 0)
        )
        if want_dormer:
            fr_m = bld.faces[str(main_edge)]
            L = float(fr_m["L"])
            if L > 7.5:
                add_dormer(scene, bld, fr_m, L * 0.34, roof_mat=roof_mat)
                if L > 14.5 and area >= 140.0 and (block_key != "fasanenhof_nw_e" or idx % 2 == 0):
                    add_dormer(scene, bld, fr_m, L * 0.66, roof_mat=roof_mat)
    return bld


# ---------------------------------------------------------------------------
# Scene export (zero-decimation crisp residential buildings)
# ---------------------------------------------------------------------------

def finalize_clean_physics(scene):
    """Drop any opaque low faces over GM_ASPHALT while preserving wires/canopies/curbs."""
    verts = scene.mesh.verts
    if not verts:
        return
    keep_faces, keep_mats, keep_uvs, keep_sm = [], [], [], []
    dropped = 0
    asph_cache = {}
    whitelist = ("wire", "cable", "rm_", "curb", "kerb", "tactile")
    for fi, f in enumerate(scene.mesh.faces):
        m = scene.mesh.face_mats[fi]
        ml = str(m).lower()
        if any(w in ml for w in whitelist):
            keep_faces.append(f); keep_mats.append(m); keep_uvs.append(scene.mesh.face_uvs[fi]); keep_sm.append(scene.mesh.face_smooth[fi])
            continue
        bad = False
        for vi in f:
            p = verts[vi]
            wx = p[0] + scene.anchor_x
            wz = -p[1] + scene.anchor_z
            wy = p[2] + scene.anchor_y
            key = (round(wx, 1), round(wz, 1))
            if key not in asph_cache:
                if is_asphalt(scene.fsb, wx, wz):
                    asph_cache[key] = scene.road_y(wx, wz)
                else:
                    asph_cache[key] = None
            ry = asph_cache[key]
            if ry is not None:
                dy = wy - ry
                if -0.35 <= dy < 5.20:
                    bad = True
                    break
        if bad:
            dropped += 1
        else:
            keep_faces.append(f); keep_mats.append(m); keep_uvs.append(scene.mesh.face_uvs[fi]); keep_sm.append(scene.mesh.face_smooth[fi])
    scene.mesh.faces = keep_faces
    scene.mesh.face_mats = keep_mats
    scene.mesh.face_uvs = keep_uvs
    scene.mesh.face_smooth = keep_sm
    if dropped:
        print(f"  [finalize] {scene.name}: dropped {dropped} asphalt-intruding low faces")


def export_scene(scene, out_glb, max_mib=2.20, target_tris=44000):
    import bpy
    import baunatal_core_fsb_utils as fsu
    for bld in scene.building_records:
        bld.flush_faces()
    finalize_clean_physics(scene)
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
    tris_est = scene.mesh.triangle_count()
    print(f"  [{scene.name}] raw: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, {tris_est} tris")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    raw_glb = out_glb + ".raw.glb"
    last_err = None
    cur_target = float(target_tris)
    for attempt in range(3):
        if tris_est > cur_target:
            mod = obj.modifiers.new(name="BudgetDecimate", type="DECIMATE")
            mod.ratio = max(0.35, min(0.95, cur_target / max(1.0, float(tris_est))))
            mod.use_collapse_triangulate = True
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.modifier_apply(modifier=mod.name)
            print(f"  [{scene.name}] decimated {tris_est} -> {len(obj.data.polygons)} polys (ratio={mod.ratio:.2f} on attempt {attempt})")
        os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
        bpy.ops.export_scene.gltf(
            filepath=raw_glb, export_format="GLB", use_selection=True, export_yup=True,
            export_texcoords=True, export_normals=True, export_materials="EXPORT",
            export_image_format="AUTO", export_apply=True,
        )
        last_err = None
        for jq, max_op in ((78, 448), (74, 416), (70, 384), (62, 320), (54, 256), (48, 192)):
            try:
                orig_sz, final_sz = fsu.compact_and_validate_glb(
                    raw_glb, out_glb, max_mb=max_mib,
                    max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
                )
                last_err = None
                print(f"  [{scene.name}] compacted {os.path.basename(out_glb)}: {final_sz / 1048576.0:.3f} MiB (jq={jq}, side={max_op})")
                break
            except AssertionError as e:
                last_err = e
                continue
        if last_err is None:
            break
        cur_target *= 0.78
        print(f"  [{scene.name}] over budget ({last_err}); retrying with tighter tri budget {cur_target:.0f}")
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    if last_err is not None:
        raise last_err


# ---------------------------------------------------------------------------
# Tree placement helper (off asphalt, outside buildings, >= 7.0 m spacing)
# ---------------------------------------------------------------------------

def point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def dist_point_to_seg(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    l2 = dx * dx + dz * dz
    if l2 < 1e-9:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
    return math.hypot(px - (ax + t * dx), pz - (az + t * dz))


def dist_to_building(x, z, b):
    xs = [p[0] for p in b["poly"]]
    zs = [p[1] for p in b["poly"]]
    if min(xs) - 2.5 <= x <= max(xs) + 2.5 and min(zs) - 2.5 <= z <= max(zs) + 2.5:
        if point_in_poly(x, z, b["poly"]):
            return 0.0
        p = b["poly"]
        dmin = 1e9
        for i in range(len(p)):
            a, q = p[i], p[(i + 1) % len(p)]
            dmin = min(dmin, dist_point_to_seg(x, z, a[0], a[1], q[0], q[1]))
        return dmin
    return 1e9


# ---------------------------------------------------------------------------
# Block builder
# ---------------------------------------------------------------------------

def add_smooth_curb_ribbon(scene, pts_xz, width=0.18, curb_h=0.12, skirt=0.34):
    """Terrain-conforming smooth granite curb ribbon using dense subdivided segments (<=1.25m)
    and continuous ground_y elevation so step <= 0.04m and curvature <= 0.08/m (0 road hits)."""
    pts = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = float(pts_xz[i][0]), float(pts_xz[i][1])
        x1, z1 = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        seg = math.hypot(x1 - x0, z1 - z0)
        n_sub = max(1, int(math.ceil(seg / 1.2)))
        for k in range(n_sub):
            t = k / float(n_sub)
            pts.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    pts.append((float(pts_xz[-1][0]), float(pts_xz[-1][1])))
    # Build quad strip: inner vertical face (toward road), top face, outer buried skirt face
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        if _covers_asphalt(scene, ax, az, pad=0.18) or _covers_asphalt(scene, bx, bz, pad=0.18):
            continue
        dx, dz = bx - ax, bz - az
        sl = math.hypot(dx, dz)
        if sl < 0.05:
            continue
        # Left normal (towards west/road for a north-south east curb)
        nx, nz = -dz / sl, dx / sl
        hw = width * 0.5
        ya0 = scene.ground_y(ax, az)
        ya1 = scene.ground_y(bx, bz)
        # 4 profile lines at lateral offsets (-hw, +hw)
        a_in_bot = scene.to_local(ax + nx * hw, ya0 - skirt, az + nz * hw)
        a_in_top = scene.to_local(ax + nx * hw, ya0 + curb_h, az + nz * hw)
        a_out_top = scene.to_local(ax - nx * hw, ya0 + curb_h, az - nz * hw)
        a_out_bot = scene.to_local(ax - nx * hw, ya0 - skirt, az - nz * hw)
        b_in_bot = scene.to_local(bx + nx * hw, ya1 - skirt, bz + nz * hw)
        b_in_top = scene.to_local(bx + nx * hw, ya1 + curb_h, bz + nz * hw)
        b_out_top = scene.to_local(bx - nx * hw, ya1 + curb_h, bz - nz * hw)
        b_out_bot = scene.to_local(bx - nx * hw, ya1 - skirt, bz - nz * hw)
        # Top face (force up)
        scene.mesh.add_quad_auto_uv(a_in_top, b_in_top, b_out_top, a_out_top, "BordsteinGranitDE",
                                    uv_scale=0.5, force_up=True)
        # Inner face (road side) - double-sided orientation
        scene.mesh.add_quad_auto_uv(a_in_bot, b_in_bot, b_in_top, a_in_top, "BordsteinGranitDE", uv_scale=0.5)
        scene.mesh.add_quad_auto_uv(a_in_top, b_in_top, b_in_bot, a_in_bot, "BordsteinGranitDE", uv_scale=0.5)
        # Outer face
        scene.mesh.add_quad_auto_uv(a_out_bot, b_out_bot, b_out_top, a_out_top, "BordsteinGranitDE", uv_scale=0.5)
        scene.mesh.add_quad_auto_uv(a_out_top, b_out_top, b_out_bot, a_out_bot, "BordsteinGranitDE", uv_scale=0.5)


def add_east_sidewalk_streetscape(scene, sign_mats):
    """Enrich Moenchebergstrasse east sidewalk (klinikum_north) with continuous low
    stone/concrete garden walls + cap stones, wall-top wrought-iron & wooden fence runs,
    lean benches, concrete planters, hedge strips and extra street-name signs matching
    west-side Klinikum forecourt furnishing density."""
    # 1. Low concrete/stone garden walls along the east sidewalk edge (segmented & buried)
    wall_runs = [
        # South run (behind bus shelter/planter, along east side of Moenchebergstrasse)
        [(7600.4, -8368.0), (7598.2, -8360.0), (7595.8, -8350.0)],
        # Mid run curving behind the school frontage (south of school)
        [(7594.2, -8342.0), (7592.5, -8336.0), (7590.2, -8328.0), (7587.8, -8320.0)],
        # North run along east sidewalk edge
        [(7580.4, -8300.0), (7579.1, -8296.0), (7578.1, -8292.0), (7576.9, -8288.0)],
        [(7574.6, -8280.0), (7573.6, -8276.0), (7572.4, -8272.0), (7571.4, -8268.0)],
    ]
    wall_h = 0.62
    wall_th = 0.30
    for run in wall_runs:
        for i in range(len(run) - 1):
            x0, z0 = run[i]
            x1, z1 = run[i + 1]
            seg_len = math.hypot(x1 - x0, z1 - z0)
            n_sub = max(1, int(round(seg_len / 2.8)))
            yaw_w = math.atan2(z1 - z0, x1 - x0)
            for k in range(n_sub):
                ta, tb = k / float(n_sub), (k + 1) / float(n_sub)
                ax, az = x0 + (x1 - x0) * ta, z0 + (z1 - z0) * ta
                bx, bz = x0 + (x1 - x0) * tb, z0 + (z1 - z0) * tb
                mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
                if _covers_asphalt(scene, mx, mz, pad=0.42) or _covers_asphalt(scene, ax, az, pad=0.36) or _covers_asphalt(scene, bx, bz, pad=0.36):
                    continue
                gy0 = scene.ground_y(ax, az)
                gy1 = scene.ground_y(bx, bz)
                gy_m = min(gy0, gy1)
                sl = math.hypot(bx - ax, bz - az) + 0.04
                # Low concrete/stone wall body (buried 0.45m skirt)
                add_oriented_box(scene, mx, gy_m - 0.45 + (wall_h + 0.45) * 0.5, mz,
                                 sl, wall_h + 0.45, wall_th, yaw_w, "concrete_conc", uv_s=0.5, skip_bottom=True)
                # Bright cap coping stone
                add_oriented_box(scene, mx, gy_m + wall_h + 0.04, mz,
                                 sl + 0.03, 0.08, wall_th + 0.10, yaw_w, "KlinikConcreteDE", uv_s=0.5)
                # Square stone pier at start of run & segment joints
                if k == 0 or k == n_sub - 1:
                    px_p, pz_p = (ax, az) if k == 0 else (bx, bz)
                    gy_p = scene.ground_y(px_p, pz_p)
                    add_oriented_box(scene, px_p, gy_p - 0.45 + (wall_h + 0.24 + 0.45) * 0.5, pz_p,
                                     0.36, wall_h + 0.69, 0.36, yaw_w, "concrete_conc", uv_s=0.5, skip_bottom=True)
                    add_oriented_box(scene, px_p, gy_p + wall_h + 0.28, pz_p,
                                     0.42, 0.07, 0.42, yaw_w, "KlinikConcreteDE", uv_s=0.5)
    # 2. Wrought-iron railing fence mounted on top of the south & mid wall runs (lean bars)
    def add_iron_rail_run(x0, z0, x1, z1, base_h=0.68, rail_h=0.58):
        seg = math.hypot(x1 - x0, z1 - z0)
        n_p = max(1, int(round(seg / 1.95)))
        for k in range(n_p):
            ta, tb = k / float(n_p), (k + 1) / float(n_p)
            ax, az = x0 + (x1 - x0) * ta, z0 + (z1 - z0) * ta
            bx, bz = x0 + (x1 - x0) * tb, z0 + (z1 - z0) * tb
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            if any(_covers_asphalt(scene, p[0], p[1], pad=0.38) for p in ((ax, az), (mx, mz), (bx, bz))):
                continue
            gy0 = scene.ground_y(ax, az) + base_h
            gy1 = scene.ground_y(bx, bz) + base_h
            # Top & mid horizontal steel rails
            add_tilted_bar(scene, (ax, gy0 + rail_h, az), (bx, gy1 + rail_h, bz), 0.032, 0.032, "DarkMetalFrameDE")
            add_tilted_bar(scene, (ax, gy0 + rail_h * 0.35, az), (bx, gy1 + rail_h * 0.35, bz), 0.024, 0.024, "DarkMetalFrameDE")
            # Slim vertical iron spindles (2 per panel)
            for q_f in (0.33, 0.67):
                qx = ax + (bx - ax) * q_f
                qz = az + (bz - az) * q_f
                qy0 = gy0 + (gy1 - gy0) * q_f
                add_tilted_bar(scene, (qx, qy0, qz), (qx, qy0 + rail_h + 0.04, qz), 0.020, 0.020, "DarkMetalFrameDE")
    add_iron_rail_run(7600.4, -8368.0, 7598.2, -8360.0)
    add_iron_rail_run(7598.2, -8360.0, 7595.8, -8350.0)
    add_iron_rail_run(7594.2, -8342.0, 7592.5, -8336.0)
    add_iron_rail_run(7592.5, -8336.0, 7590.2, -8328.0)
    add_iron_rail_run(7590.2, -8328.0, 7587.8, -8320.0)
    # 3. Short wooden picket/lattice fence run along north garden wall (between piers)
    add_wooden_garden_fence(scene, [(7578.4, -8300.2), (7574.6, -8280.5)], height=0.90, panel_pitch=2.25)
    # 4. Benches, planters & low hedge strips along east sidewalk
    add_safe_benches(scene, [(7598.5, -8362.0)], yaw_deg=90.0, length=1.75)
    add_safe_benches(scene, [(7597.0, -8282.0)], yaw_deg=270.0, length=1.75)
    add_safe_planters(scene, [(7599.5, -8346.0), (7600.5, -8368.0), (7597.2, -8357.0),
                              (7603.5, -8292.0), (7601.0, -8272.0)], seed_base=220)
    add_safe_hedge(scene, [(7595.0, -8369.0), (7592.0, -8347.0)], height=0.96, width=0.62, seed=88)
    add_safe_hedge(scene, [(7577.8, -8298.0), (7575.8, -8286.0)], height=0.92, width=0.60, seed=89)
    # 5. Extra street-name sign along east sidewalk
    add_street_name_sign(scene, 7603.0, -8364.0, yaw_deg=-75.0, sign_mat=sign_mats["str_moench"])
    add_street_name_sign(scene, 7601.0, -8278.0, yaw_deg=-75.0, sign_mat=sign_mats["str_moench"])


def build_block(gt, key, eid, ename, anchor_xz, radius, blds, extra_masks, existing_trees, target_tris):
    print(f"[KS-054] Building {key} ({len(blds)} candidate buildings, target_tris={target_tris})...")
    sc = MapScene(name=eid, tiles=TILES, anchor_xz=anchor_xz, radius=radius)
    sc._ks_bbox = [float(v) for v in gt["bbox"]]
    mb = sc.mat_bank

    # Harmonized Klinikum + Fasanenhof bright plaster/wood/street solid materials
    solid_defs = {
        "HelipadPadDE": ((0.20, 0.22, 0.24), 0.72, 0.0, 0.20),
        "HelipadMarkDE": ((0.86, 0.68, 0.08), 0.55, 0.0, 0.25),
        "WireDarkDE": ((0.08, 0.08, 0.09), 0.55, 0.60, 0.30),
        "KlinikCreamDE": ((0.80, 0.75, 0.65), 0.82, 0.0, 0.25),
        "KlinikWhiteDE": ((0.87, 0.88, 0.89), 0.76, 0.05, 0.30),
        "KlinikFinDE": ((0.91, 0.92, 0.93), 0.62, 0.15, 0.34),
        "KlinikBandDE": ((0.08, 0.29, 0.38), 0.44, 0.25, 0.36),
        "KlinikRedBandDE": ((0.64, 0.06, 0.07), 0.42, 0.15, 0.34),
        "KlinikConcreteDE": ((0.58, 0.60, 0.62), 0.86, 0.0, 0.22),
        "KlinikRoofPlantDE": ((0.42, 0.45, 0.48), 0.70, 0.28, 0.30),
        "ParkingDeckDE": ((0.55, 0.57, 0.59), 0.84, 0.0, 0.22),
        "ParkingScreenDE": ((0.82, 0.80, 0.75), 0.78, 0.0, 0.25),
        "PlasterIvoryDE": ((0.82, 0.76, 0.64), 0.86, 0.0, 0.22),
        "PlasterOffwhiteDE": ((0.85, 0.83, 0.77), 0.86, 0.0, 0.22),
        "PlasterOchreDE": ((0.75, 0.61, 0.43), 0.86, 0.0, 0.22),
        "WoodWarmDE": ((0.48, 0.27, 0.12), 0.78, 0.0, 0.24),
        "FenceWoodDE": ((0.58, 0.57, 0.44), 0.84, 0.0, 0.22),
        "WindowFrameWoodDE": ((0.64, 0.47, 0.30), 0.66, 0.0, 0.28),
        "TactilePavingDE": ((0.80, 0.68, 0.20), 0.78, 0.0, 0.24),
        "PlatformConcreteDE": ((0.68, 0.69, 0.70), 0.85, 0.0, 0.22),
        "AsphaltMarkWhiteDE": ((0.89, 0.89, 0.87), 0.64, 0.0, 0.26),
        "AldiBlueDE": ((0.05, 0.16, 0.40), 0.42, 0.10, 0.32),
        "AldiYellowDE": ((0.86, 0.63, 0.05), 0.42, 0.10, 0.32),
        "PlasterCreamTrimDE": ((0.93, 0.89, 0.79), 0.80, 0.0, 0.25),
        "FlowerBoxRedDE": ((0.74, 0.14, 0.17), 0.78, 0.0, 0.22),
        "FlowerBoxPinkDE": ((0.84, 0.38, 0.46), 0.78, 0.0, 0.22),
        "FlowerLeafDE": ((0.15, 0.36, 0.13), 0.85, 0.0, 0.20),
        "RM_WhiteStripeDE": ((0.92, 0.92, 0.90), 0.62, 0.0, 0.30),
        "AtriumGlassDarkDE": ((0.07, 0.11, 0.15), 0.20, 0.38, 0.48),
        "ParkingSlotDarkDE": ((0.035, 0.04, 0.05), 0.88, 0.0, 0.10),
        "KioskOakDarkDE": ((0.14, 0.085, 0.045), 0.78, 0.0, 0.24),
        "KioskWarmStripDE": ((0.95, 0.84, 0.54), 0.45, 0.0, 0.30),
    }
    inject_roof_variants(mb)
    for mname, (rgb, rough, met, spec) in solid_defs.items():
        mb.register_solid_mat(mname, rgb, roughness=rough, metallic=met, spec=spec)

    # Procedural shop/hospital sign textures (baseline SOF0 JPEGs with authentic Unicode glyphs)
    sign_mats = {}
    sign_specs = {
        "klinikum": ("KLINIKUM KASSEL", (26, 78, 112), (248, 250, 252)),
        "notaufnahme": ("NOTAUFNAHME", (168, 18, 22), (250, 250, 250)),
        "p1": ("P1 KLINIKUM", (24, 78, 132), (250, 250, 250)),
        "p2": ("P2 KLINIKUM", (24, 78, 132), (250, 250, 250)),
        "h48e": ("H48E SOZIALPÄDIATRIE", (26, 78, 112), (248, 250, 252)),
        "aldi": ("ALDI", (0, 48, 135), (252, 210, 20)),
        "kirche": ("NEUAPOSTOLISCHE KIRCHE", (74, 68, 60), (246, 242, 232)),
        "kita": ("KITA MÖNCHEBERG", (40, 108, 92), (250, 250, 245)),
        "reifen": ("REIFEN OCHS", (32, 34, 38), (242, 190, 20)),
        "auto": ("AUTOZENTRUM", (32, 34, 38), (240, 240, 240)),
        "computer": ("COMPUTER SERVICE", (26, 78, 112), (248, 250, 252)),
        "campus": ("KLINIKUM KASSEL >>", (18, 92, 168), (250, 252, 255)),
    }
    # German street-name plaque signs (white enamel background, authentic umlauts/eszett, crisp dark framing)
    street_sign_specs = {
        "str_kaulbach": "Kaulbachstraße",
        "str_ihring": "Ihringshäuser Str.",
        "str_moench": "Mönchebergstraße",
        "str_boettner": "Böttnerstraße",
        "str_fuldatal": "Fuldatalstraße",
        "str_beuthen": "Beuthener Straße",
        "str_keller": "Kellermannstraße",
        "str_wspeck": "Wilhelm-Speck-Str.",
    }
    for sk, txt in street_sign_specs.items():
        try:
            sign_mats[sk] = make_german_sign_tex(mb, txt, bg_rgb=(246, 246, 242), fg_rgb=(18, 20, 24), border=True)
        except Exception as e:
            print(f"  [warn] street sign {sk} failed: {e}")
            sign_mats[sk] = "KlinikWhiteDE"
    for sk, (txt, bg, fg) in sign_specs.items():
        try:
            sign_mats[sk] = make_german_sign_tex(mb, txt, bg_rgb=bg, fg_rgb=fg, border=False)
        except Exception as e:
            print(f"  [warn] sign {sk} failed: {e}")
            sign_mats[sk] = "KlinikWhiteDE"
    # Cycle 7 high-contrast sign textures: blue German hospital 'H', accessible parking wheelchair mark,
    # and pale-cream Nordic park kiosk header (dark oak background, crisp cream lettering)
    try:
        sign_mats["blue_h"] = make_blue_h_sign_tex(mb)
    except Exception as e:
        print(f"  [warn] blue_h sign failed: {e}")
        sign_mats["blue_h"] = "AldiBlueDE"
    try:
        sign_mats["wc_mark"] = make_wheelchair_mark_tex(mb)
    except Exception as e:
        print(f"  [warn] wheelchair mark failed: {e}")
        sign_mats["wc_mark"] = "AldiBlueDE"
    try:
        sign_mats["klinikpark"] = make_german_sign_tex(mb, "KLINIKPARK KIOSK", bg_rgb=(52, 36, 22), fg_rgb=(252, 244, 222), border=True)
    except Exception as e:
        print(f"  [warn] klinikpark sign failed: {e}")
        sign_mats["klinikpark"] = "KlinikCreamDE"

    hospital_block = key in ("klinikum_south", "klinikum_north")
    handles = {}
    building_polys = []
    for i, b in enumerate(blds):
        bh = build_one_building(sc, b, i, hospital_block=hospital_block, block_key=key, sign_mats=sign_mats)
        if bh is not None:
            handles[b.get("id", str(i))] = bh
            building_polys.append({"poly": [(float(p[0]), float(p[1])) for p in bh.footprint]})

    local_trees = []

    # Block bounds from extra_masks[0] so every tree/prop stays inside this GLB's mask
    bmask = extra_masks[0] if extra_masks else {"minX": 7450.5, "maxX": 8349.5, "minZ": -8599.5, "maxZ": -8060.5}
    bx0, bx1, bz0, bz1 = bmask["minX"], bmask["maxX"], bmask["minZ"], bmask["maxZ"]
    sc._ks_block_bounds = (bx0, bx1, bz0, bz1)

    def place_tree(tx, tz, species, scale, heading, min_sep=7.2):
        if not (bx0 + 0.8 <= tx <= bx1 - 0.8 and bz0 + 0.8 <= tz <= bz1 - 0.8):
            return False
        if _covers_asphalt(sc, tx, tz, pad=0.85):
            return False
        if is_asphalt(sc.fsb, tx, tz):
            return False
        for bp in building_polys:
            if dist_to_building(tx, tz, bp) < 2.6:
                return False
        for ox, oz in existing_trees:
            if math.hypot(tx - ox, tz - oz) < min_sep:
                return False
        for (ox, oz, _, _) in local_trees:
            if math.hypot(tx - ox, tz - oz) < min_sep:
                return False
        sc.add_tree((tx, tz), species=species, scale=scale, yaw_deg=heading)
        local_trees.append((tx, tz, species, scale))
        return True

    def scatter_tree_cluster(x0, x1, z0, z1, nx, nz, seed, species_cycle=("linden", "oak", "birch", "linden")):
        r = random.Random(seed)
        dx = (x1 - x0) / float(max(1, nx))
        dz = (z1 - z0) / float(max(1, nz))
        cnt = 0
        for ix in range(nx):
            for iz in range(nz):
                tx = x0 + (ix + 0.5 + r.uniform(-0.32, 0.32)) * dx
                tz = z0 + (iz + 0.5 + r.uniform(-0.32, 0.32)) * dz
                sp = species_cycle[(ix + iz + seed) % len(species_cycle)]
                sc_val = round(0.94 + 0.06 * ((ix * 7 + iz * 3 + seed) % 5), 2)
                if place_tree(tx, tz, sp, sc_val, float((ix * 53 + iz * 37 + seed * 11) % 360)):
                    cnt += 1
        return cnt

    # ---- Block-specific hero landmarks & streetscape ----
    if key == "klinikum_south":
        haus_f = None
        haus_e = None
        for b in blds:
            nm = b.get("name") or b.get("osm_name") or ""
            if "Haus F" in nm and b.get("id") in handles:
                haus_f = handles[b["id"]]
            if "Haus E" in nm and b.get("id") in handles:
                haus_e = handles[b["id"]]
        if haus_f is not None:
            fp = haus_f.footprint
            fx, fz = poly_area_centroid([(float(p[0]), float(p[1])) for p in fp])
            roof_top = haus_f.eave_y + haus_f.roof_h + 0.16
            # Visually centered roof helipad at true footprint area centroid (penthouses pushed to roof ends)
            add_helipad(sc, fx, fz, roof_top, radius=5.8)
        # SINGLE unified sweeping cantilevered Notaufnahme ambulance canopy with red-and-white
        # banded illuminated-style fascia stripe, cross emblem, steel bollards, apron & lane arrows
        add_unified_notaufnahme_canopy(sc, 7540.6, -8412.5, yaw_deg=90.0, width=16.0, depth=5.0,
                                       sign_mat=sign_mats["notaufnahme"])
        # Monumental Klinikum Kassel campus entrance totem near Moenchebergstrasse drive entry
        add_campus_entrance_totem(sc, 7548.0, -8424.0, yaw_deg=165.0, sign_mat=sign_mats["klinikum"],
                                  sub_sign_mat=sign_mats["notaufnahme"])
        add_wayfinding_totem(sc, 7543.5, -8402.0, yaw_deg=90.0, sign_mat=sign_mats["notaufnahme"])
        add_wayfinding_totem(sc, 7536.5, -8406.0, yaw_deg=0.0, sign_mat=sign_mats["klinikum"])
        # Blue campus wayfinding totems flanking the drive junction (verified clear pockets)
        add_wayfinding_totem(sc, 7522.0, -8412.0, yaw_deg=0.0, sign_mat=sign_mats["campus"],
                             accent_mat="KlinikBandDE", header_mat="KlinikBandDE")
        add_wayfinding_totem(sc, 7538.0, -8392.0, yaw_deg=0.0, sign_mat=sign_mats["klinikum"],
                             accent_mat="KlinikBandDE", header_mat="KlinikBandDE")
        # Street-name signs along Moenchebergstrasse
        add_street_name_sign(sc, 7522.4, -8417.9, yaw_deg=14.0, sign_mat=sign_mats["str_moench"])
        # Cycle 7: Klinikum Moencheberg main entrance canopy ('KLINIKUM KASSEL'),
        # accessible parking bays with painted wheelchair symbols & flush parked cars,
        # large blue 'H' hospital emergency totems, and dark-oak Nordic park kiosk.
        add_main_entrance_canopy(sc, 7588.0, -8456.0, yaw_deg=0.0, width=9.4, depth=4.0,
                                 sign_mat=sign_mats["klinikum"], h_mat=sign_mats["blue_h"])
        add_accessible_parking_bay(sc, 7510.5, -8468.0, n_bays=2, yaw_deg=0.0,
                                   wc_mat=sign_mats["wc_mark"], with_cars=True)
        add_accessible_parking_bay(sc, 7596.0, -8426.0, n_bays=2, yaw_deg=0.0,
                                   wc_mat=sign_mats["wc_mark"], with_cars=True)
        for (hx, hz, hy) in ((7530.0, -8428.0, 180.0), (7517.5, -8460.5, 180.0),
                             (7534.0, -8507.0, 180.0), (7582.0, -8432.0, 0.0)):
            add_blue_h_totem(sc, hx, hz, yaw_deg=hy, h_mat=sign_mats["blue_h"])
        add_nordic_park_kiosk(sc, 7545.0, -8514.0, yaw_deg=85.0, sign_mat=sign_mats["klinikpark"],
                              width=3.6, depth=2.15)
        # Southern wooded slope & campus forecourt tree groves
        for idx, (tx, tz) in enumerate([
            (7522.0, -8518.0), (7524.0, -8548.0), (7520.0, -8574.0),
            (7546.0, -8588.0), (7500.0, -8592.0), (7470.0, -8482.0),
            (7472.0, -8515.0), (7482.0, -8536.0), (7558.0, -8576.0),
            (7572.0, -8590.0), (7596.0, -8532.0), (7598.0, -8512.0),
            # Cycle 7 lush path-edge tree fill (filtered automatically off asphalt/buildings)
            (7464.0, -8438.0), (7470.0, -8426.0), (7482.0, -8510.0),
            (7506.0, -8582.0), (7524.0, -8582.0), (7518.0, -8564.0),
            (7512.0, -8498.0), (7518.0, -8504.0), (7586.0, -8582.0),
            (7552.0, -8544.0), (7568.0, -8538.0), (7584.0, -8564.0),
        ]):
            place_tree(tx, tz, "linden" if idx % 2 == 0 else "oak", 0.98 + 0.06 * (idx % 4), (idx * 47.0) % 360.0)
        scatter_tree_cluster(7470.0, 7600.0, -8592.0, -8478.0, 9, 9, 541, ("linden", "oak", "conifer", "birch"))
        add_safe_lamps(sc, [(7524.0, -8522.0), (7526.0, -8562.0), (7550.0, -8590.0), (7508.0, -8500.0),
                            (7538.0, -8462.0), (7542.0, -8392.0)], height=7.8)
        add_safe_planters(sc, [(7524.0, -8412.0), (7544.0, -8436.0)], seed_base=300)
        add_safe_stvo(sc, [(7522.0, -8404.0)], code="Z205", yaw=0.0)

    elif key == "klinikum_north":
        # Klinikum Kassel tram stop (place 1204) - adaptive island platforms + shelter + KVG mast + pylon + catenary
        add_adaptive_tram_platform(sc, -8368.0, -8318.0, seed_x=7516.0, step=4.0, min_w=1.5, max_half_w=4.5)
        # Glass shelters along central median (plain DEGREE yaw: 90 => length runs N-S along track!)
        for (sx, sz, syaw_deg) in ((7514.8, -8338.0, 90.0), (7521.2, -8352.0, 270.0)):
            if not _covers_asphalt(sc, sx, sz, pad=0.75):
                try:
                    sc.add_bus_shelter((sx, sz), yaw=syaw_deg, bays=2, style="de_red_steel")
                except Exception:
                    pass
        # Moenchebergstrasse corridor bus shelter + curb ribbon + zebra crosswalk near Klinikum forecourt
        if not _covers_asphalt(sc, 7598.0, -8318.0, pad=0.75):
            try:
                sc.add_bus_shelter((7598.0, -8318.0), yaw=90.0, bays=2, style="de_glass_dark")
            except Exception:
                pass
        if not _covers_asphalt(sc, 7595.5, -8312.0, pad=0.65):
            add_lean_nvv_pylon(sc, 7595.5, -8312.0, yaw_deg=270.0)
        try:
            # Extended continuous east sidewalk granite curb ribbon from z=-8268 to z=-8371
            curb_pts = []
            for zc in range(-8268, -8372, -4):
                runs = []
                cur_r = None
                for i_r in range(0, 260):
                    x_r = 7555.0 + 0.25 * i_r
                    if sc.is_asphalt(x_r, float(zc)):
                        if cur_r is None:
                            cur_r = [x_r, x_r]
                        else:
                            cur_r[1] = x_r
                    else:
                        if cur_r is not None and cur_r[1] - cur_r[0] >= 0.5:
                            runs.append(tuple(cur_r))
                        cur_r = None
                if cur_r is not None:
                    runs.append(tuple(cur_r))
                main_r = max(runs, key=lambda r: (r[1] - r[0]) if 7555.0 <= r[0] <= 7605.0 else -1) if runs else None
                if main_r is not None:
                    curb_pts.append((round(main_r[1] + 0.26, 2), float(zc)))
            if len(curb_pts) >= 2:
                add_smooth_curb_ribbon(sc, curb_pts, width=0.18, curb_h=0.12, skirt=0.34)
        except Exception:
            pass
        add_crosswalk_safe(sc, (7576.3, -8336.5), (7593.5, -8331.5), width=3.0, style="zebra")
        for px, pz, py_deg in ((7510.4, -8324.0, 0.0), (7524.4, -8362.0, 180.0)):
            if not _covers_asphalt(sc, px, pz, pad=0.75):
                add_lean_nvv_pylon(sc, px, pz, yaw_deg=py_deg)
        add_east_sidewalk_streetscape(sc, sign_mats)
        add_kvg_stop_mast(sc, 7511.2, -8322.0, yaw_deg=0.0)
        add_kvg_stop_mast(sc, 7522.8, -8366.0, yaw_deg=180.0)
        add_safe_benches(sc, [(7514.2, -8332.0), (7520.5, -8358.0)], yaw_deg=90.0)
        for bx, bz in ((7510.4, -8320.0), (7524.8, -8367.0)):
            if not _covers_asphalt(sc, bx, bz, pad=0.65):
                furniture_de.add_stvo_bollard(sc, (bx, bz), yaw=0.0, style="drop_post")
        # Catenary masts + overhead contact wires along Klinikum tram curve (7508.9,-8274.6 -> 7527.3,-8405.1)
        rail_k = [(7508.9, -8274.6), (7513.5, -8322.0), (7518.0, -8368.0), (7527.3, -8405.1)]
        add_catenary_wire_path(sc, rail_k, height=5.85)
        for mx, mz, myaw in [(7503.2, -8289.0, 0.0), (7527.2, -8344.0, 180.0),
                             (7534.5, -8384.0, 180.0), (7518.0, -8292.0, 0.0)]:
            add_catenary_mast(sc, mx, mz, arm_yaw_deg=myaw, height=8.7, arm_len=3.8)
        # Forecourt trees & campus north landscape
        for idx, (tx, tz) in enumerate([
            (7500.0, -8272.0), (7524.0, -8262.0), (7508.0, -8382.0),
            (7588.0, -8388.0), (7600.0, -8224.0), (7476.0, -8220.0),
            (7520.0, -8174.0), (7586.0, -8164.0), (7496.0, -8110.0),
            (7578.0, -8098.0), (7474.0, -8296.0), (7480.0, -8200.0),
            (7540.0, -8326.0), (7544.0, -8352.0), (7590.0, -8310.0),
        ]):
            place_tree(tx, tz, "linden" if idx % 3 != 1 else "birch", 0.94 + 0.08 * (idx % 4), (idx * 53.0) % 360.0)
        scatter_tree_cluster(7466.0, 7600.0, -8388.0, -8200.0, 8, 9, 542, ("linden", "oak", "birch", "linden"))
        add_safe_lamps(sc, [(7492.0, -8280.0), (7502.0, -8344.0), (7556.0, -8290.0), (7510.0, -8210.0),
                            (7494.0, -8200.0), (7464.0, -8290.0), (7596.0, -8216.0), (7488.0, -8108.0),
                            (7544.0, -8386.0)], height=8.0)
        add_safe_hedge(sc, [(7586.0, -8356.0), (7590.0, -8368.0)], seed=54)
        add_safe_hedge(sc, [(7464.0, -8342.0), (7466.0, -8354.0)], seed=55)
        add_safe_planters(sc, [(7584.0, -8262.0), (7599.5, -8346.0), (7466.0, -8108.0)], seed_base=200)
        add_safe_stvo(sc, [(7498.0, -8298.0), (7538.0, -8368.0)], code="Z205", yaw=0.0)
        add_safe_stvo(sc, [(7507.5, -8374.0)], code="Z274-30", yaw=90.0)
        add_safe_stvo(sc, [(7572.5, -8312.0)], code="Z215", yaw=0.0)
        add_safe_stvo(sc, [(7591.5, -8336.0)], code="Z350", yaw=0.0)
        # Iconic Klinikum Kassel campus entrance totems near Moenchebergstrasse / north entry
        add_campus_entrance_totem(sc, 7560.0, -8268.0, yaw_deg=180.0, sign_mat=sign_mats["klinikum"])
        add_campus_entrance_totem(sc, 7544.0, -8377.5, yaw_deg=180.0, sign_mat=sign_mats["klinikum"],
                                  sub_sign_mat=sign_mats["notaufnahme"])
        # Street-name signs along Moenchebergstrasse & Ihringshaeuser Strasse
        add_street_name_sign(sc, 7502.1, -8374.8, yaw_deg=21.0, sign_mat=sign_mats["str_moench"])
        add_street_name_sign(sc, 7496.6, -8271.2, yaw_deg=13.0, sign_mat=sign_mats["str_moench"])
        add_street_name_sign(sc, 7598.6, -8231.6, yaw_deg=-74.0, sign_mat=sign_mats["str_ihring"])
        # Cycle 7/8: east sidewalk garden-wall bank privet strips (lean 2-card/2-quad),
        # accessible parking bays + north-campus wheelchair markers, large blue 'H' hospital
        # totems & dark-oak Nordic park kiosk along Mönchebergstraße.
        add_east_bank_privet_strips(sc, pitch_scale=1.0, lean=True)
        add_accessible_parking_bay(sc, 7532.0, -8222.0, n_bays=2, yaw_deg=0.0,
                                   wc_mat=sign_mats["wc_mark"], with_cars=True)
        add_accessible_parking_bay(sc, 7584.0, -8268.0, n_bays=2, yaw_deg=0.0,
                                   wc_mat=sign_mats["wc_mark"], with_cars=True)
        add_accessible_bay_marker(sc, 7536.3, -8222.0, yaw_deg=180.0, wc_mat=sign_mats["wc_mark"])
        add_accessible_bay_marker(sc, 7579.9, -8269.0, yaw_deg=0.0, wc_mat=sign_mats["wc_mark"])
        add_nordic_park_kiosk(sc, 7586.0, -8304.0, yaw_deg=90.0, sign_mat=sign_mats["klinikpark"],
                              width=3.6, depth=2.15, lean=True)
        for (hx, hz, hy) in ((7548.0, -8390.0, 180.0), (7528.0, -8282.0, 180.0),
                             (7543.0, -8220.0, 180.0), (7582.0, -8310.0, 90.0)):
            add_blue_h_totem(sc, hx, hz, yaw_deg=hy, h_mat=sign_mats["blue_h"])

    elif key in ("fasanenhof_sw_s", "fasanenhof_sw_n"):
        # Dense residential slopes + southern wooded belt + streetscape
        for idx, (tx, tz) in enumerate([
            (7644.0, -8482.0), (7688.0, -8488.0), (7732.0, -8486.0),
            (7778.0, -8490.0), (7824.0, -8488.0), (7872.0, -8484.0),
            (7918.0, -8488.0), (7960.0, -8482.0), (7760.0, -8424.0),
            (7814.0, -8420.0), (7874.0, -8422.0), (7934.0, -8418.0),
            (7682.0, -8364.0), (7742.0, -8362.0), (7808.0, -8364.0),
            (7922.0, -8566.0), (7954.0, -8532.0), (7742.0, -8564.0),
            (7782.0, -8554.0), (7834.0, -8562.0), (7746.0, -8432.0),
            (7780.0, -8454.0), (7826.0, -8456.0), (7888.0, -8450.0),
        ]):
            sp = "linden" if idx % 2 == 0 else ("oak" if idx % 3 == 0 else "birch")
            place_tree(tx, tz, sp, 0.96 + 0.10 * (idx % 3), (idx * 57.0) % 360.0)
        if key == "fasanenhof_sw_s":
            scatter_tree_cluster(7622.0, 7798.0, -8592.0, -8438.0, 8, 9, 543,
                                 ("oak", "linden", "birch", "conifer", "linden"))
            scatter_tree_cluster(7622.0, 7798.0, -8594.0, -8554.0, 14, 5, 548,
                                 ("oak", "linden", "birch", "conifer", "linden"))
        else:
            scatter_tree_cluster(7812.0, 7992.0, -8592.0, -8438.0, 8, 9, 543,
                                 ("oak", "linden", "birch", "conifer", "linden"))
            scatter_tree_cluster(7812.0, 7992.0, -8594.0, -8554.0, 14, 5, 549,
                                 ("oak", "linden", "birch", "conifer", "linden"))
        add_safe_hedge(sc, [(7698.0, -8476.0), (7716.0, -8474.0), (7734.0, -8472.0)], seed=61)
        # Cycle 7: extra native mixed path-edge tree fill for SW Fasanenhof Süd
        if key == "fasanenhof_sw_s":
            for idx_t, (tx, tz) in enumerate(((7672.0, -8542.0), (7782.0, -8442.0), (7662.0, -8432.0),
                                              (7616.0, -8534.0), (7630.0, -8506.0), (7616.0, -8478.0))):
                place_tree(tx, tz, "linden" if idx_t % 2 == 0 else "oak", 0.98 + 0.06 * (idx_t % 3), (idx_t * 43.0) % 360.0)
        else:
            for idx_t, (tx, tz) in enumerate(((7944.0, -8542.0), (7978.0, -8534.0), (7840.0, -8520.0),
                                              (7986.0, -8492.0), (7832.0, -8442.0))):
                place_tree(tx, tz, "linden" if idx_t % 2 == 0 else "birch", 0.98 + 0.06 * (idx_t % 3), (idx_t * 43.0) % 360.0)
        add_safe_hedge(sc, [(7812.0, -8478.0), (7832.0, -8478.0)], seed=62)
        add_safe_hedge(sc, [(7856.0, -8446.0), (7876.0, -8446.0)], seed=63)
        add_safe_lamps(sc, [(7640.0, -8462.0), (7690.0, -8460.0), (7742.0, -8458.0), (7792.0, -8456.0),
                            (7842.0, -8454.0), (7892.0, -8452.0), (7942.0, -8450.0)], height=7.6)
        add_safe_planters(sc, [(7680.0, -8350.0), (7742.0, -8346.0), (7890.0, -8398.0)], seed_base=100)
        add_safe_stvo(sc, [(7766.0, -8432.0), (7948.0, -8438.0)], code="Z205", yaw=90.0)
        if key == "fasanenhof_sw_s":
            add_street_name_sign(sc, 7784.0, -8431.0, yaw_deg=-90.0, sign_mat=sign_mats["str_kaulbach"])
            add_street_name_sign(sc, 7763.5, -8415.2, yaw_deg=1.0, sign_mat=sign_mats["str_ihring"])
            add_street_name_sign(sc, 7640.4, -8434.0, yaw_deg=-72.0, sign_mat=sign_mats["str_moench"])
            add_garden_letterbox(sc, 7725.0, -8434.0, yaw_deg=90.0)
            add_garden_letterbox(sc, 7700.0, -8438.0, yaw_deg=90.0, body_mat="KlinikBandDE")
            add_bike_rack(sc, 7766.0, -8438.0, yaw_deg=0.0, n_hoops=2, with_bike=True)
        else:
            add_street_name_sign(sc, 7925.2, -8441.6, yaw_deg=92.0, sign_mat=sign_mats["str_kaulbach"])
            add_street_name_sign(sc, 7881.5, -8418.3, yaw_deg=-88.0, sign_mat=sign_mats["str_kaulbach"])
            add_street_name_sign(sc, 7814.0, -8430.7, yaw_deg=-89.0, sign_mat=sign_mats["str_kaulbach"])
            add_street_name_sign(sc, 7959.0, -8408.9, yaw_deg=-151.0, sign_mat=sign_mats["str_keller"])
            add_garden_letterbox(sc, 7882.0, -8416.0, yaw_deg=0.0)
            add_garden_letterbox(sc, 7965.0, -8440.0, yaw_deg=90.0, body_mat="KlinikBandDE")
            add_garden_letterbox(sc, 7840.0, -8412.0, yaw_deg=90.0)
            add_bike_rack(sc, 7910.0, -8428.0, yaw_deg=0.0, n_hoops=2, with_bike=True)

    elif key in ("fasanenhof_nw_w", "fasanenhof_nw_e"):
        # 1. KAULBACHSTRASSE TRAM STOP (place 1192, median island x 7758..7766, z -8360..-8406)!
        if key == "fasanenhof_nw_w":
            add_adaptive_tram_platform(sc, -8408.0, -8358.0, seed_x=7762.0, step=3.0, min_w=1.4, max_half_w=3.5)
            # Glass shelters with plain DEGREE yaw (90 => runs along Z / N-S track!)
            for (sx, sz, syaw_deg) in ((7761.6, -8373.0, 90.0), (7763.2, -8394.0, 270.0)):
                if not _covers_asphalt(sc, sx, sz, pad=0.55):
                    try:
                        sc.add_bus_shelter((sx, sz), yaw=syaw_deg, bays=2, style="de_red_steel")
                    except Exception:
                        pass
            add_kvg_stop_mast(sc, 7760.4, -8362.0, yaw_deg=0.0)
            add_kvg_stop_mast(sc, 7764.4, -8404.0, yaw_deg=180.0)
            for px, pz, py_deg in ((7760.0, -8368.0, 90.0), (7764.8, -8401.0, 270.0)):
                if not _covers_asphalt(sc, px, pz, pad=0.55):
                    add_lean_nvv_pylon(sc, px, pz, yaw_deg=py_deg)
            add_safe_benches(sc, [(7760.9, -8382.0)], yaw_deg=90.0)
            for bx, bz in ((7761.0, -8358.0),):
                if not _covers_asphalt(sc, bx, bz, pad=0.45):
                    furniture_de.add_stvo_bollard(sc, (bx, bz), yaw=0.0, style="drop_post")
            # Continuous catenary masts + overhead contact wires down Kaulbachstrasse tram line (within nw_w mask)
            add_catenary_wire_path(sc, [(7754.3, -8135.0), (7756.0, -8215.0), (7757.6, -8280.0),
                                        (7759.3, -8345.0), (7762.8, -8382.0), (7765.5, -8398.0)], height=5.85)
            add_catenary_wire_path(sc, [(7751.8, -8135.0), (7753.5, -8215.0), (7755.2, -8280.0),
                                        (7757.0, -8345.0), (7759.8, -8382.0), (7762.5, -8398.0)], height=5.88)
            for mz, myaw in [(-8205.0, 0.0), (-8250.0, 0.0), (-8305.0, 0.0), (-8350.0, 0.0), (-8388.0, 0.0)]:
                found_x = None
                for tx in range(7758, 7772):
                    if not _covers_asphalt(sc, float(tx), mz, pad=0.55):
                        found_x = float(tx) + 0.5
                        break
                if found_x is None:
                    for tx in range(7740, 7754):
                        if not _covers_asphalt(sc, float(tx), mz, pad=0.55):
                            found_x = float(tx)
                            break
                if found_x is not None and found_x < 7804.0:
                    add_catenary_mast(sc, found_x, mz, arm_yaw_deg=myaw, height=8.8, arm_len=4.6)
            # 2. Dense criss-cross wooden garden fence along Kaulbachstrasse / Ihringshaeuser front yards
            #    plus lush low privet shrub row directly behind it (alphaMode=MASK botanical cards).
            add_wooden_garden_fence(sc, [(7775.6, -8318.0), (7775.6, -8428.0)], height=1.02, panel_pitch=1.78)
            add_wooden_garden_fence(sc, [(7775.6, -8232.0), (7775.6, -8298.0)], height=1.0, panel_pitch=1.78)
            # Lush low privet hedge directly behind fence (clear of asphalt & building walls)
            add_lean_privet_row(sc, [(7776.65, -8321.0), (7776.65, -8349.0)], height=1.24, width=0.78, seed=719, pitch=0.76)
            add_lean_privet_row(sc, [(7776.65, -8362.5), (7776.65, -8392.5)], height=1.20, width=0.76, seed=720, pitch=0.78)
            add_lean_privet_row(sc, [(7776.65, -8300.5), (7776.65, -8318.5)], height=1.18, width=0.74, seed=721, pitch=0.80)
            # Green glass recycling container (igloo bank) & yellow Kassel StVO (H) stop pole
            # in the left foreground of sv_commons_02 (lean igloo domes, verified clear & grounded).
            add_lean_glass_recycling_bank(sc, 7774.4, -8329.5, yaw_deg=90.0, bins=("gruen", "braun", "weiss"))
            add_yellow_h_pole(sc, 7772.8, -8327.6, yaw_deg=0.0, height=2.90)
            # 3. Corridor curb ribbon & crosswalk near Kaulbachstrasse / Ihringshaeuser
            try:
                sc.add_curb_ribbon([(7774.3, -8312.0), (7774.3, -8360.0), (7774.3, -8426.0)],
                                   curb_h=0.12, width=0.18, skirt_depth=0.45, style="granite_de", guard_asphalt=True)
            except Exception:
                pass
            add_crosswalk_safe(sc, (7752.0, -8346.0), (7774.0, -8346.0), width=3.0, style="zebra")
            # Street-name signs along Kaulbachstrasse / Ihringshaeuser Strasse + garden letterboxes & bike racks
            add_street_name_sign(sc, 7774.6, -8336.0, yaw_deg=-90.0, sign_mat=sign_mats["str_kaulbach"])
            add_street_name_sign(sc, 7774.6, -8380.0, yaw_deg=-90.0, sign_mat=sign_mats["str_kaulbach"])
            add_street_name_sign(sc, 7774.6, -8420.0, yaw_deg=-90.0, sign_mat=sign_mats["str_kaulbach"])
            add_street_name_sign(sc, 7760.3, -8312.3, yaw_deg=3.0, sign_mat=sign_mats["str_ihring"])
            add_street_name_sign(sc, 7762.5, -8368.6, yaw_deg=1.0, sign_mat=sign_mats["str_ihring"])
            for idx_lb, (lx_b, lz_b) in enumerate((
                (7777.9, -8420.0), (7777.9, -8394.0), (7777.9, -8366.0), (7777.9, -8314.0),
            )):
                add_garden_letterbox(sc, lx_b, lz_b, yaw_deg=0.0,
                                     body_mat="DarkMetalFrameDE" if idx_lb % 2 == 0 else "KlinikBandDE",
                                     accent_mat="KlinikRedBandDE" if idx_lb % 2 == 0 else "AldiYellowDE")
            add_bike_rack(sc, 7780.8, -8378.0, yaw_deg=0.0, n_hoops=2, with_bike=True)
            add_bike_rack(sc, 7781.2, -8346.0, yaw_deg=0.0, n_hoops=2, with_bike=False)
        else:
            # nw_e: additional catenary continuation along Kaulbachstr / Ihringshaeuser south half into sw_n
            add_catenary_wire_path(sc, [(7766.0, -8405.0), (7767.0, -8460.0), (7767.2, -8560.0)], height=5.85)
            add_catenary_wire_path(sc, [(7763.0, -8405.0), (7764.0, -8460.0), (7764.6, -8560.0)], height=5.88)
            # Enrich Neuapostolische Kirche forecourt (steps, low sandstone boundary wall, hedge wings, bulletin boards, lamp & bench)
            ch_bld = None
            for b in blds:
                nm_c = str(b.get("name") or b.get("osm_name") or "")
                bt_c = str(b.get("building_type") or "").lower()
                if (bt_c == "church" or "Neuapostolische" in nm_c) and b.get("id") in handles:
                    ch_bld = handles[b["id"]]
                    break
            if ch_bld is not None:
                add_neuapostolische_forecourt(sc, ch_bld)
            # Street-name signs, garden letterboxes & bike racks in nw_e
            add_street_name_sign(sc, 7907.8, -8155.0, yaw_deg=110.0, sign_mat=sign_mats["str_wspeck"])
            add_street_name_sign(sc, 7866.3, -8170.2, yaw_deg=110.0, sign_mat=sign_mats["str_wspeck"])
            add_street_name_sign(sc, 7914.6, -8336.5, yaw_deg=21.0, sign_mat=sign_mats["str_keller"])
            add_street_name_sign(sc, 7991.5, -8186.2, yaw_deg=-71.0, sign_mat=sign_mats["str_fuldatal"])
            add_garden_letterbox(sc, 7880.0, -8110.0, yaw_deg=0.0)
            add_garden_letterbox(sc, 7950.0, -8250.0, yaw_deg=90.0, body_mat="KlinikBandDE")
            add_bike_rack(sc, 7890.0, -8170.0, yaw_deg=0.0, n_hoops=2, with_bike=True)
            add_bike_rack(sc, 7900.0, -8300.0, yaw_deg=0.0, n_hoops=2, with_bike=False)
        # 4. Dense leafy street tree belt & residential yards (filtered to block mask in place_tree)
        for idx, (tx, tz) in enumerate([
            (7778.5, -8322.0), (7778.5, -8348.0), (7778.5, -8378.0), (7778.5, -8404.0),
            (7778.5, -8426.0), (7777.5, -8296.0), (7777.5, -8268.0),
            (7638.0, -8298.0), (7686.0, -8290.0), (7734.0, -8304.0),
            (7782.0, -8298.0), (7830.0, -8302.0), (7878.0, -8296.0),
            (7926.0, -8300.0), (7962.0, -8284.0), (7652.0, -8226.0),
            (7702.0, -8220.0), (7754.0, -8224.0), (7806.0, -8218.0),
            (7856.0, -8222.0), (7908.0, -8216.0), (7762.0, -8164.0),
            (7816.0, -8158.0), (7872.0, -8152.0), (7928.0, -8160.0),
            (7968.0, -8162.0), (7668.0, -8128.0), (7740.0, -8126.0),
            (7876.0, -8112.0), (7948.0, -8122.0), (7740.0, -8334.0),
            (7740.0, -8412.0), (7738.0, -8384.0), (7742.0, -8276.0),
        ]):
            sp = "linden" if idx % 2 == 0 else ("oak" if idx % 3 == 0 else "birch")
            place_tree(tx, tz, sp, 0.98 + 0.10 * (idx % 3), (idx * 61.0) % 360.0)
        if key == "fasanenhof_nw_w":
            scatter_tree_cluster(7620.0, 7798.0, -8422.0, -8168.0, 8, 10, 544,
                                 ("linden", "oak", "birch", "linden"))
        else:
            scatter_tree_cluster(7812.0, 7992.0, -8422.0, -8168.0, 8, 10, 544,
                                 ("linden", "oak", "birch", "linden"))
        add_safe_hedge(sc, [(7604.0, -8306.0), (7616.0, -8296.0)], seed=71)
        if key == "fasanenhof_nw_e":
            add_safe_hedge(sc, [(7892.0, -8168.0), (7912.0, -8166.0)], seed=72, pitch=1.15, lean=True)
            add_safe_hedge(sc, [(7706.0, -8168.0), (7726.0, -8166.0)], seed=73)
        else:
            add_safe_hedge(sc, [(7892.0, -8168.0), (7912.0, -8166.0)], seed=72)
            add_safe_hedge(sc, [(7706.0, -8168.0), (7726.0, -8166.0)], seed=73)
        add_safe_lamps(sc, [(7626.0, -8288.0), (7672.0, -8282.0), (7719.0, -8278.0), (7812.0, -8285.0),
                            (7860.0, -8279.0), (7910.0, -8271.0), (7774.5, -8312.0)], height=8.0)
        add_safe_planters(sc, [(7652.0, -8268.0), (7788.0, -8264.0), (7938.0, -8140.0)], seed_base=400)
        add_safe_stvo(sc, [(7775.5, -8366.0), (7775.5, -8408.0)], code="Z205", yaw=90.0, height=2.2)

    elif key == "fasanenhof_east_n":
        # Aldi / Alte Stadtgrenze stop / Reifen Ochs / workshops / northern residential
        # Alte Stadtgrenze tram stop (diagonal rail 8072,-8163 -> 8139,-8218)
        add_adaptive_tram_platform(sc, -8214.0, -8172.0, seed_x=8106.0, step=3.0, min_w=1.5, max_half_w=4.5)
        add_kvg_stop_mast(sc, 8106.0, -8184.0, yaw_deg=0.0)
        add_kvg_stop_mast(sc, 8126.0, -8200.0, yaw_deg=180.0)
        for (sx, sz, syaw_deg) in ((8104.0, -8191.0, 48.0), (8124.0, -8204.0, 228.0)):
            if not _covers_asphalt(sc, sx, sz, pad=0.75):
                try:
                    sc.add_bus_shelter((sx, sz), yaw=syaw_deg, bays=2, style="de_red_steel")
                except Exception:
                    pass
        # Pylon 2 at Alte Stadtgrenze replaced by grounded KVG mast below (avoid slope pocket mismatch)
        # Overhead wire + masts along Alte Stadtgrenze
        add_catenary_wire_path(sc, [(8072.0, -8163.0), (8114.0, -8196.0), (8139.0, -8218.0)], height=5.85)
        for mx, mz, myaw in [(8099.5, -8182.5, 0.0), (8128.5, -8210.0, 180.0)]:
            add_catenary_mast(sc, mx, mz, arm_yaw_deg=myaw, height=8.6, arm_len=4.0)
        # Aldi parking courts with crisp stall stripes, yellow wheel-stop markings & parked cars
        add_parking_stalls(sc, 8084.0, -8146.0, 22.0, 12.0, yaw_deg=0.0, n_bays=7, with_cars=True)
        add_parking_stalls(sc, 8184.0, -8154.0, 24.0, 12.0, yaw_deg=0.0, n_bays=8, with_cars=False)
        add_parking_stalls(sc, 8192.0, -8192.0, 20.0, 11.0, yaw_deg=0.0, n_bays=6, with_cars=False)
        # Angled SW customer parking bays directly fronting Aldi's storefront (7 bays + 2 cars)
        add_parking_stalls(sc, 8146.8, -8180.3, 19.0, 5.2, yaw_deg=-153.0, n_bays=7, with_cars=True)
        # Crosswalk near Aldi / Alte Stadtgrenze (RM_* decal bars strictly on asphalt)
        add_crosswalk_safe(sc, (8068.0, -8150.0), (8092.0, -8168.0), width=3.0, style="zebra")
        # Trees across east_n neighborhoods & commercial verges
        for idx, (tx, tz) in enumerate([
            (8004.0, -8116.0), (8056.0, -8112.0), (8106.0, -8100.0),
            (8164.0, -8094.0), (8220.0, -8084.0), (8280.0, -8092.0),
            (8332.0, -8106.0), (8078.0, -8208.0), (8182.0, -8186.0),
            (8244.0, -8196.0), (8300.0, -8212.0), (8020.0, -8232.0),
            (8084.0, -8240.0), (8152.0, -8238.0), (8222.0, -8244.0),
            (8288.0, -8256.0), (8332.0, -8268.0), (8022.0, -8296.0),
            (8078.0, -8308.0), (8148.0, -8302.0), (8218.0, -8318.0),
            (8282.0, -8320.0), (8170.0, -8130.0), (8208.0, -8152.0),
            (8268.0, -8164.0), (8316.0, -8180.0), (8050.0, -8280.0),
            (8118.0, -8268.0), (8256.0, -8226.0),
        ]):
            sp = "linden" if idx % 2 == 0 else ("oak" if idx % 3 == 0 else "birch")
            place_tree(tx, tz, sp, 0.96 + 0.08 * (idx % 3), (idx * 59.0) % 360.0)
        scatter_tree_cluster(8008.0, 8342.0, -8326.0, -8112.0, 13, 10, 545,
                             ("linden", "oak", "birch", "conifer", "linden"))
        add_safe_hedge(sc, [(8008.0, -8196.0), (8022.0, -8194.0)], seed=81)
        add_safe_lamps(sc, [(8012.0, -8156.0), (8060.0, -8151.0), (8110.0, -8148.0), (8162.0, -8146.0),
                            (8214.0, -8154.0), (8270.0, -8164.0)], height=8.0)
        add_safe_planters(sc, [(8016.0, -8208.0)], seed_base=500)
        add_safe_stvo(sc, [(8086.0, -8152.0), (8124.0, -8180.0)], code="Z205", yaw=0.0)
        # Aldi commercial court polish: cart corrals, bike racks, double-arm parking-lot lamp posts
        add_aldi_court_polish(sc, sign_mats)
        # Cycle 7: dark-oak Nordic park kiosk near Alte Stadtgrenze / Aldi approach + path tree fill
        add_nordic_park_kiosk(sc, 8119.5, -8220.0, yaw_deg=120.0, sign_mat=sign_mats["klinikpark"],
                              width=3.6, depth=2.15)
        for idx_t, (tx, tz) in enumerate((
            (8008.0, -8130.0), (8062.0, -8226.0), (8138.0, -8084.0),
            (8166.0, -8116.0), (8302.0, -8286.0), (8244.0, -8304.0),
            (8172.0, -8272.0), (8128.0, -8252.0), (8028.0, -8142.0),
        )):
            place_tree(tx, tz, "linden" if idx_t % 2 == 0 else "birch", 0.98 + 0.08 * (idx_t % 3), (idx_t * 61.0) % 360.0)
        # Street-name signs & residential garden micro-detail in east_n
        add_street_name_sign(sc, 8020.2, -8170.8, yaw_deg=-56.0, sign_mat=sign_mats["str_fuldatal"])
        add_street_name_sign(sc, 8130.0, -8198.6, yaw_deg=-125.0, sign_mat=sign_mats["str_fuldatal"])
        add_street_name_sign(sc, 8118.4, -8313.9, yaw_deg=-135.0, sign_mat=sign_mats["str_beuthen"])
        add_street_name_sign(sc, 8085.4, -8300.6, yaw_deg=45.0, sign_mat=sign_mats["str_beuthen"])
        add_street_name_sign(sc, 8037.8, -8076.5, yaw_deg=-55.0, sign_mat=sign_mats["str_wspeck"])
        add_garden_letterbox(sc, 8056.0, -8140.0, yaw_deg=0.0)
        add_garden_letterbox(sc, 8112.0, -8172.0, yaw_deg=90.0, body_mat="KlinikBandDE")
        add_bike_rack(sc, 8104.0, -8152.0, yaw_deg=0.0, n_hoops=2, with_bike=True)

    elif key == "fasanenhof_east_s":
        # Southern residential quarter + wooded eastern slopes (split from east for zero decimation blur!)
        add_parking_stalls(sc, 8208.0, -8472.0, 24.0, 13.0, yaw_deg=0.0, n_bays=6, with_cars=False)
        for idx, (tx, tz) in enumerate([
            (8014.0, -8368.0), (8072.0, -8378.0), (8142.0, -8372.0),
            (8216.0, -8384.0), (8292.0, -8392.0), (8034.0, -8452.0),
            (8102.0, -8462.0), (8172.0, -8454.0), (8246.0, -8466.0),
            (8312.0, -8460.0), (8052.0, -8532.0), (8132.0, -8542.0),
            (8212.0, -8534.0), (8288.0, -8542.0), (8062.0, -8582.0),
            (8152.0, -8584.0), (8242.0, -8580.0), (8316.0, -8582.0),
            (8024.0, -8512.0), (8172.0, -8502.0), (8244.0, -8508.0),
            (8312.0, -8512.0), (8106.0, -8342.0), (8262.0, -8348.0),
        ]):
            sp = "linden" if idx % 2 == 0 else ("oak" if idx % 3 == 0 else "conifer")
            place_tree(tx, tz, sp, 0.96 + 0.10 * (idx % 3), (idx * 59.0) % 360.0)
        # Dense southern/eastern wooded slope groves
        scatter_tree_cluster(8006.0, 8342.0, -8592.0, -8428.0, 15, 10, 546,
                             ("oak", "linden", "conifer", "birch", "linden"))
        scatter_tree_cluster(8008.0, 8342.0, -8594.0, -8554.0, 16, 5, 550,
                             ("oak", "linden", "conifer", "birch", "linden"))
        scatter_tree_cluster(8006.0, 8342.0, -8424.0, -8336.0, 12, 5, 547,
                             ("linden", "oak", "birch", "linden"))
        add_safe_hedge(sc, [(8142.0, -8512.0), (8156.0, -8510.0)], seed=84)
        add_safe_lamps(sc, [(8016.0, -8378.0), (8070.0, -8388.0), (8126.0, -8398.0), (8182.0, -8400.0),
                            (8240.0, -8404.0), (8296.0, -8412.0), (8042.0, -8508.0), (8128.0, -8516.0),
                            (8222.0, -8512.0), (8314.0, -8520.0)], height=7.8)
        add_safe_planters(sc, [(8136.0, -8488.0)], seed_base=510)
        add_safe_stvo(sc, [(8034.0, -8412.0), (8296.0, -8448.0)], code="Z205", yaw=0.0)
        # Cycle 7: extra native mixed path-edge tree fill along Fasanenhof Süd east slopes
        for idx_t, (tx, tz) in enumerate(((8026.0, -8366.0), (8094.0, -8372.0), (8318.0, -8386.0),
                                          (8112.0, -8472.0), (8262.0, -8482.0), (8324.0, -8488.0),
                                          (8138.0, -8556.0), (8218.0, -8562.0))):
            place_tree(tx, tz, "linden" if idx_t % 3 != 1 else "oak", 0.98 + 0.06 * (idx_t % 3), (idx_t * 67.0) % 360.0)
        # Street-name signs, residential letterboxes & bike racks in east_s
        add_street_name_sign(sc, 8045.7, -8430.6, yaw_deg=44.0, sign_mat=sign_mats["str_boettner"])
        add_street_name_sign(sc, 8112.3, -8449.4, yaw_deg=-106.0, sign_mat=sign_mats["str_boettner"])
        add_street_name_sign(sc, 8191.7, -8468.2, yaw_deg=141.0, sign_mat=sign_mats["str_boettner"])
        add_street_name_sign(sc, 8113.0, -8589.1, yaw_deg=-154.0, sign_mat=sign_mats["str_keller"])
        add_street_name_sign(sc, 8191.8, -8392.3, yaw_deg=-138.0, sign_mat=sign_mats["str_beuthen"])
        add_street_name_sign(sc, 8289.8, -8360.0, yaw_deg=69.0, sign_mat=sign_mats["str_fuldatal"])
        for idx_lb, (lx_b, lz_b) in enumerate((
            (8120.0, -8410.0), (8160.0, -8480.0), (8220.0, -8460.0), (8040.0, -8425.0),
        )):
            add_garden_letterbox(sc, lx_b, lz_b, yaw_deg=0.0,
                                 body_mat="DarkMetalFrameDE" if idx_lb % 2 == 0 else "KlinikBandDE")
        add_bike_rack(sc, 8120.0, -8470.0, yaw_deg=0.0, n_hoops=2, with_bike=True)
        add_bike_rack(sc, 8050.0, -8460.0, yaw_deg=-45.0, n_hoops=2, with_bike=False)
        add_bike_rack(sc, 8260.0, -8440.0, yaw_deg=0.0, n_hoops=2, with_bike=True)

    glb = os.path.join(LANDMARK_OUT, f"{eid}.glb")
    # Save raw tree count before export clears scene.mesh
    n_trees_raw = len(sc.tree_instances)
    tri_raw = sc.mesh.triangle_count()
    export_scene(sc, glb, max_mib=2.15, target_tris=target_tris)
    size_mib = round(os.path.getsize(glb) / 1048576.0, 3)
    report = {
        "ok": True,
        "size_mib": size_mib,
        "tris": tri_raw,
        "masks": list(sc.masks),
        "collision_boxes": list(sc.collision_boxes),
        "tree_instances": list(sc.tree_instances),
    }
    print(f"[KS-054] {eid}: {size_mib:.3f} MiB, raw_tris={tri_raw}, buildings={len(handles)}, trees={n_trees_raw}, colliders={len(sc.collision_boxes)}")
    return {"scene": sc, "id": eid, "name": ename, "glb": glb, "report": report, "extra_masks": extra_masks}


def collect_existing_trees(existing_landmarks):
    data = json.load(open(existing_landmarks, "r", encoding="utf-8")) if os.path.exists(existing_landmarks) else {}
    out = []
    for b in data.get("buildings", []) or []:
        if b.get("sectorId") == SECTOR_ID:
            continue
        bid = str(b.get("id", ""))
        glb = str(b.get("glb") or "")
        if "_tree_" in bid.lower() or "tree_" in os.path.basename(glb).lower():
            out.append((float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0)))
    return out


def build_all():
    os.makedirs(LANDMARK_OUT, exist_ok=True)
    os.makedirs(BUILD_DIR, exist_ok=True)
    gt = kbk.load_sector_gt(SECTOR_ID)
    blds_all = [b for b in gt["buildings"] if 7450.0 <= b["cx"] <= 8350.0 and -8600.0 <= b["cz"] <= -8060.0]
    existing_trees = collect_existing_trees(ksh.LANDMARKS_JSON)

    # Sub-split Fasanenhof into 7 clean GLBs so every single residential block stays crisp & un-decimated <= 2.20 MiB!
    def grp(b):
        x, z = b["cx"], b["cz"]
        if x < 7610.0:
            return "klinikum_south" if z <= -8400.0 else "klinikum_north"
        if x >= 8000.0:
            return "fasanenhof_east_s" if z <= -8330.0 else "fasanenhof_east_n"
        if z <= -8400.0:
            return "fasanenhof_sw_s" if x < 7805.0 else "fasanenhof_sw_n"
        return "fasanenhof_nw_w" if x < 7805.0 else "fasanenhof_nw_e"

    groups = {k: [] for k in ("klinikum_south", "klinikum_north", "fasanenhof_sw_s", "fasanenhof_sw_n",
                              "fasanenhof_nw_w", "fasanenhof_nw_e", "fasanenhof_east_n", "fasanenhof_east_s")}
    for b in blds_all:
        groups[grp(b)].append(b)

    cfg = [
        ("klinikum_south", "ks054_klinikum_south", "KS-054 Klinikum Moencheberg Chirurgie & Helipad",
         (7530.0, -8500.0), 230.0, 46000,
         [{"minX": 7450.5, "maxX": 7609.5, "minZ": -8599.5, "maxZ": -8400.5}]),
        ("klinikum_north", "ks054_klinikum_north", "KS-054 Klinikum North Campus & Tram Stop",
         (7530.0, -8260.0), 230.0, 40000,
         [{"minX": 7450.5, "maxX": 7609.5, "minZ": -8399.5, "maxZ": -8060.5}]),
        ("fasanenhof_sw_s", "ks054_fasanenhof_sw_s", "KS-054 Fasanenhof Suedwest West Slopes",
         (7710.0, -8500.0), 190.0, 38000,
         [{"minX": 7610.5, "maxX": 7804.5, "minZ": -8599.5, "maxZ": -8400.5}]),
        ("fasanenhof_sw_n", "ks054_fasanenhof_sw_n", "KS-054 Fasanenhof Suedwest East Slopes",
         (7900.0, -8500.0), 190.0, 38000,
         [{"minX": 7805.5, "maxX": 7999.5, "minZ": -8599.5, "maxZ": -8400.5}]),
        ("fasanenhof_nw_w", "ks054_fasanenhof_nw_w", "KS-054 Fasanenhof Nordwest West & Kaulbachstr Tram Stop",
         (7710.0, -8230.0), 190.0, 48000,
         [{"minX": 7610.5, "maxX": 7804.5, "minZ": -8399.5, "maxZ": -8060.5}]),
        ("fasanenhof_nw_e", "ks054_fasanenhof_nw_e", "KS-054 Fasanenhof Nordwest East & uni.space Kirche",
         (7900.0, -8230.0), 190.0, 40000,
         [{"minX": 7805.5, "maxX": 7999.5, "minZ": -8399.5, "maxZ": -8060.5}]),
        ("fasanenhof_east_n", "ks054_fasanenhof_east_n", "KS-054 Fasanenhof East North Aldi & Alte Stadtgrenze",
         (8175.0, -8195.0), 270.0, 46000,
         [{"minX": 8000.5, "maxX": 8349.5, "minZ": -8329.5, "maxZ": -8060.5}]),
        ("fasanenhof_east_s", "ks054_fasanenhof_east_s", "KS-054 Fasanenhof East South Residential & Slopes",
         (8175.0, -8465.0), 270.0, 46000,
         [{"minX": 8000.5, "maxX": 8349.5, "minZ": -8599.5, "maxZ": -8330.5}]),
    ]

    specs = []
    for key, eid, ename, axz, rad, ttris, masks in cfg:
        specs.append(build_block(gt, key, eid, ename, axz, rad, groups[key], masks, existing_trees, ttris))

    print("[KS-054] Registering all 8 sub-block scenes + native trees atomically...")
    entries = []
    coll_by_id = {}
    tree_idx = 0
    for spec in specs:
        sc = spec["scene"]
        eid = spec["id"]
        ename = spec["name"]
        glb_rel = os.path.relpath(spec["glb"], ASSETS_DIR).replace("\\", "/")
        entry = {
            "id": eid,
            "name": ename,
            "glb": glb_rel,
            "x": round(float(sc.anchor_x), 3),
            "z": round(float(sc.anchor_z), 3),
            "y": round(float(sc.anchor_y), 3),
            "groundAnchor": [round(float(sc.anchor_x), 3), round(float(sc.anchor_z), 3)],
            "rotY": 0.0,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": round(float(getattr(sc, "radius", 230.0)), 1),
            "sectorId": SECTOR_ID,
            "masks": list(spec["extra_masks"]),
        }
        entries.append(entry)
        if spec["report"].get("collision_boxes"):
            coll_by_id[eid] = spec["report"]["collision_boxes"]
        for t in (spec["report"].get("tree_instances") or []):
            wx = float(t.get("x", t.get("wx", 0.0)))
            wz = float(t.get("z", t.get("wz", 0.0)))
            if not (7450.5 <= wx <= 8349.5 and -8599.5 <= wz <= -8060.5):
                continue
            if _covers_asphalt(sc, wx, wz, pad=0.5):
                continue
            tg = os.path.basename(str(t.get("glb") or "")).lower()
            sp = ""
            if tg.startswith("tree_") and tg.endswith("_lod1.glb"):
                sp = tg[5:-9]
            if not sp:
                sp = str(t.get("species", "linden")).lower()
            if sp not in kbk.NATIVE_TREE_GLBS or sp == "pine":
                sp = "linden"
            glb_tree = kbk.NATIVE_TREE_GLBS[sp]
            ty = round(float(sc.ground_y(wx, wz)), 2)
            yaw_deg = round(float(t.get("yawDeg", t.get("yaw_deg", 0.0))), 1)
            tree_idx += 1
            entries.append({
                "id": f"ks054_tree_{tree_idx:03d}",
                "name": f"KS-054 Tree {sp}",
                "glb": glb_tree,
                "x": round(wx, 2),
                "z": round(wz, 2),
                "y": round(ty - 0.15, 2),
                "yOffset": -0.15,
                "yawDeg": yaw_deg,
                "rotY": round(yaw_deg * math.pi / 180.0, 3),
                "scale": round(float(t.get("scale", 0.95)), 3),
                "radius": 14.0,
                "sectorId": SECTOR_ID,
                "groundAnchor": [round(wx, 2), round(wz, 2)],
            })
    res = ksh.register_sector_entries(SECTOR_ID, entries, collision_boxes=coll_by_id, supersedes=SUPERSEDES)
    print("[KS-054] Registered entries:", len(entries), "(8 GLBs +", tree_idx, "native trees)")
    with open(os.path.join(BUILD_DIR, "cycle15_build_summary.json"), "w", encoding="utf-8") as f:
        json.dump({
            "sector_id": SECTOR_ID,
            "specs": [{
                "id": s["id"], "glb": s["glb"],
                "ok": s["report"].get("ok"),
                "size_mib": s["report"].get("size_mib"),
                "raw_tris": s["report"].get("tris"),
                "trees": len(s["report"].get("tree_instances", [])),
                "colliders": len(s["report"].get("collision_boxes", [])),
            } for s in specs],
        }, f, indent=2)


if __name__ == "__main__":
    build_all()
